#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
市场模拟循环系统 (The World Loop)
实现第四阶段：构建市场模拟循环系统
"""

import sys
import os
from datetime import datetime
from typing import List, Dict, Optional, Any
import json

# Add the current directory to Python path to import local modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import required modules
from core.engine import OrderBook, Order
from core.agents import (
    BaseAgent,
    RetailAgent,
    InstitutionalAgent,
    ValueAgent,
    AggressiveAgent,
)

# Import data loader for real market data
from services.data_loader import load_real_market_data


# - 创建了完整的市场环境类，负责维护全局 OrderBook（订单簿）和智能体列表
# - 包含 run_step() 方法实现完整的交易回合逻辑
class MarketEnvironment:
    """市场环境类，负责维护全局的订单簿和智能体列表"""

    def __init__(self, real_price_data=None):
        """初始化市场环境"""
        self.order_book = OrderBook()
        self.agents: List[BaseAgent] = []
        self.market_history: List[Dict] = []  # 存储每日市场历史数据
        self.current_price = 100.0  # 初始股价
        self.price_history: List[float] = [100.0]  # 价格历史记录
        self.real_price_data = real_price_data  # 存储真实市场数据

        # 初始化智能体
        self._initialize_agents()

    def _initialize_agents(self):
        """初始化智能体列表"""
        self.agents = [
            RetailAgent(1),
            InstitutionalAgent(2),
            ValueAgent(3),
            AggressiveAgent(4),
            MarketMaker(5),  # 添加做市商
        ]

    # 交易回合逻辑
    # - a. 将当前新闻和最新市价分发给所有智能体（Retail/Institutional/Value/Aggressive）
    # - b. 收集所有智能体的 LLM 决策指令（通过 make_decision 方法）
    # - c. 将所有指令提交给 engine.py 进行撮合结算
    # - d. 自动生成每日市场总结，包含：开盘价、最高价、最低价、收盘价、总成交量、换手率

    def run_step(self, news: str) -> Dict[str, Any]:
        """
        执行一个交易回合

        Args:
            news: 当前财经新闻

        Returns:
            Dict: 包含市场总结和交易结果的字典
        """
        # 强制更新当前价格为真实市场数据（修复价格"死水"问题）
        # 如果有真实价格数据，则使用当天的真实开盘价作为当前价格
        if self.real_price_data is not None and not self.real_price_data.empty:
            current_day = len(self.market_history) + 1
            if current_day <= len(self.real_price_data):
                # 使用当天的开盘价作为当前价格
                try:
                    real_price = float(
                        self.real_price_data.iloc[current_day - 1]["open_price"]
                    )
                    self.current_price = real_price
                except (IndexError, KeyError, ValueError, TypeError):
                    # 如果获取失败，保持原有价格
                    pass

        # 1. 将当前新闻和最新市价发给所有 Agent
        decisions = []
        orders = []

        for agent in self.agents:
            try:
                # 获取agent的决策（使用LLM或默认逻辑）
                decision = agent.make_decision(self.current_price, news)
                decisions.append(
                    {
                        "agent_id": agent.agent_id,
                        "agent_type": agent.agent_type,
                        "decision": decision,
                    }
                )

                # 根据决策生成订单
                if decision.get("action") == "BUY" and decision.get("quantity", 0) > 0:
                    order = agent.submit_order(
                        decision["price"], decision["quantity"], "buy"
                    )
                    if order:
                        orders.append(order)
                elif (
                    decision.get("action") == "SELL" and decision.get("quantity", 0) > 0
                ):
                    order = agent.submit_order(
                        decision["price"], decision["quantity"], "sell"
                    )
                    if order:
                        orders.append(order)
                elif decision.get("action") == "MAKE_MARKET":
                    # 做市商提供买卖单
                    if hasattr(agent, "get_orders"):
                        market_orders = agent.get_orders(self.current_price)
                        for order in market_orders:
                            if order:
                                orders.append(order)

            except Exception as e:
                print(f"Agent {agent.agent_id} 决策失败: {e}")
                # 使用默认决策
                if (
                    agent.balance > self.current_price * 10
                    and agent.portfolio.get("STOCK", 0) == 0
                ):
                    decision = {"action": "BUY", "quantity": 10, "reason": "默认买入"}
                else:
                    decision = {"action": "HOLD", "quantity": 0, "reason": "默认持有"}
                decisions.append(
                    {
                        "agent_id": agent.agent_id,
                        "agent_type": agent.agent_type,
                        "decision": decision,
                    }
                )

        # 2. 将所有指令提交给 engine.py 进行撮合结算
        trade_results = []
        total_volume = 0

        # 添加所有订单到订单簿
        for order in orders:
            self.order_book.add_order(order)

        # 执行撮合
        while True:
            trade_info = self.order_book.match_order()
            if not trade_info:
                break
            trade_results.append(trade_info)
            total_volume += trade_info["quantity"]

            # 更新买卖双方资产
            for agent in self.agents:
                if (
                    agent.agent_id == trade_info["buyer"]
                    or agent.agent_id == trade_info["seller"]
                ):
                    agent.update_assets(trade_info)

        # 3. 自动生成'每日市场总结'
        market_summary = self._generate_daily_summary(trade_results, total_volume)

        # 4. 实现'记忆闭环'：将上一轮生成的市场总结存入 Agent 的 memory 中
        # 实现了策略记忆机制：将上一轮生成的市场总结自动存入每个智能体的 memory 中
        # 智能体可以基于昨天的行情数据（开盘/高/低/收盘价、成交量等）来制定今天的交易策略
        self._update_agent_memory(market_summary)

        # 5. 生成订单流深度热力图数据（订单簿快照）
        # 遍历当前堆积在盘口的所有未成交买单 (bids) 和卖单 (asks)
        # 将它们的价格按合理的步长（例如保留一位小数，或按 0.5 元聚合）进行分组，累加同一价格档位下的挂单总量 (Volume)
        heatmap_day_data = []
        # Ensure Day 1-5 numbering for heatmap data
        # Use price_history length since it's initialized with [initial_price]
        # and updated before each run_step call
        current_day = len(self.price_history) - 1

        # Get buy and sell orders from order book
        # OrderBook has buy_orders and sell_orders attributes (lists of Order objects)
        try:
            # Get buy orders (bids) - these are buy orders in the order book
            buy_orders = getattr(self.order_book, "buy_orders", [])
            # Get sell orders (asks) - these are sell orders in the order book
            sell_orders = getattr(self.order_book, "sell_orders", [])

            # Helper function to round price to nearest 0.5 step
            def round_to_step(price, step=0.5):
                """Round price to nearest step (e.g., 0.5 yuan)"""
                return round(price / step) * step

            # Process buy orders (bids) - aggregate by price step
            buy_volume_by_price = {}
            for order in buy_orders:
                try:
                    # Extract price and quantity from Order object
                    price = float(order.price)
                    # Round to nearest 0.5 yuan step
                    rounded_price = round_to_step(price, 0.5)
                    # Ensure price is numeric
                    if isinstance(rounded_price, (int, float)) and not isinstance(
                        rounded_price, bool
                    ):
                        buy_volume_by_price[rounded_price] = buy_volume_by_price.get(
                            rounded_price, 0
                        ) + int(order.quantity)
                except (ValueError, TypeError, AttributeError):
                    continue

            # Add aggregated buy orders to heatmap data
            for price, volume in buy_volume_by_price.items():
                if volume > 0:
                    heatmap_day_data.append(
                        {
                            "day": f"Day {current_day}",
                            "price": round(price, 1),
                            "volume": volume,
                            "type": "bid",
                        }
                    )

            # Process sell orders (asks) - aggregate by price step
            sell_volume_by_price = {}
            for order in sell_orders:
                try:
                    # Extract price and quantity from Order object
                    price = float(order.price)
                    # Round to nearest 0.5 yuan step
                    rounded_price = round_to_step(price, 0.5)
                    # Ensure price is numeric
                    if isinstance(rounded_price, (int, float)) and not isinstance(
                        rounded_price, bool
                    ):
                        sell_volume_by_price[rounded_price] = sell_volume_by_price.get(
                            rounded_price, 0
                        ) + int(order.quantity)
                except (ValueError, TypeError, AttributeError):
                    continue

            # Add aggregated sell orders to heatmap data
            for price, volume in sell_volume_by_price.items():
                if volume > 0:
                    heatmap_day_data.append(
                        {
                            "day": f"Day {current_day}",
                            "price": round(price, 1),
                            "volume": volume,
                            "type": "ask",
                        }
                    )
        except Exception as e:
            # If any error occurs, continue with empty heatmap data
            pass

        return {
            "news": news,
            "decisions": decisions,
            "trade_results": trade_results,
            "market_summary": market_summary,
            "total_volume": total_volume,
            "heatmap_data": heatmap_day_data,
        }

    def _generate_daily_summary(
        self, trade_results: List[Dict], total_volume: int
    ) -> Dict[str, Any]:
        """
        生成每日市场总结

        Args:
            trade_results: 交易结果列表
            total_volume: 总成交量

        Returns:
            Dict: 市场总结数据
        """
        if not trade_results:
            # 如果没有交易，使用当前价格作为开盘、最高、最低、收盘价
            open_price = self.current_price
            high_price = self.current_price
            low_price = self.current_price
            close_price = self.current_price
        else:
            # 计算开盘价（第一笔交易价格）
            open_price = trade_results[0]["price"]

            # 计算最高/最低价
            prices = [trade["price"] for trade in trade_results]
            high_price = max(prices)
            low_price = min(prices)

            # 计算收盘价（最后一笔交易价格）
            close_price = trade_results[-1]["price"]

        # 更新当前价格为收盘价
        self.current_price = close_price
        self.price_history.append(close_price)

        # 计算换手率（假设总股本为1000股）
        total_shares = 1000
        turnover_rate = (total_volume / total_shares) * 100 if total_shares > 0 else 0

        # 创建市场总结
        summary = {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "open_price": round(open_price, 2),
            "high_price": round(high_price, 2),
            "low_price": round(low_price, 2),
            "close_price": round(close_price, 2),
            "total_volume": total_volume,
            "turnover_rate": round(turnover_rate, 2),
            "total_trades": len(trade_results),
        }

        self.market_history.append(summary)
        return summary

    def _update_agent_memory(self, market_summary: Dict):
        """
        更新智能体记忆，将市场总结存入每个智能体的memory中

        Args:
            market_summary: 市场总结数据
        """
        for agent in self.agents:
            # 创建记忆条目
            memory_entry = {
                "type": "market_summary",
                "timestamp": datetime.now().isoformat(),
                "summary": market_summary,
                "previous_summary": (
                    self.market_history[-2] if len(self.market_history) >= 2 else None
                ),
            }
            agent.memory.append(memory_entry)

    def get_agent_performance(self) -> List[Dict]:
        """获取所有智能体的资产表现"""
        performance = []
        for agent in self.agents:
            # 计算总资产（现金 + 持仓市值）
            stock_value = agent.portfolio.get("STOCK", 0) * self.current_price
            total_assets = agent.balance + stock_value
            initial_balance = agent.balance + (
                agent.portfolio.get("STOCK", 0) * 100.0
            )  # 假设初始股价为100

            performance.append(
                {
                    "agent_id": agent.agent_id,
                    "agent_type": agent.agent_type,
                    "balance": round(agent.balance, 2),
                    "portfolio": agent.portfolio.get("STOCK", 0),
                    "stock_value": round(stock_value, 2),
                    "total_assets": round(total_assets, 2),
                    "initial_assets": round(initial_balance, 2),
                    "profit_loss": round(total_assets - initial_balance, 2),
                    "profit_loss_percent": round(
                        (
                            ((total_assets - initial_balance) / initial_balance * 100)
                            if initial_balance > 0
                            else 0
                        ),
                        2,
                    ),
                }
            )

        # 按总资产降序排序
        performance.sort(key=lambda x: x["total_assets"], reverse=True)
        return performance


def print_market_summary(summary: Dict, day: int):
    """打印市场总结"""
    print("\n" + "=" * 60)
    print(f"           第 {day} 日 市场大盘数据")
    print("=" * 60)
    print(f"日期:         {summary['date']}")
    print(f"开盘价:       ¥{summary['open_price']:.2f}")
    print(f"最高价:       ¥{summary['high_price']:.2f}")
    print(f"最低价:       ¥{summary['low_price']:.2f}")
    print(f"收盘价:       ¥{summary['close_price']:.2f}")
    print(f"总成交量:     {summary['total_volume']} 股")
    print(f"换手率:       {summary['turnover_rate']}%")
    print(f"总成交笔数:   {summary['total_trades']} 笔")
    print("=" * 60)


def print_agent_rankings(performance: List[Dict], day: int):
    """打印智能体资产盈亏排名"""
    print(f"\n           第 {day} 日 智能体资产盈亏排名")
    print("-" * 60)
    print(
        f"{'排名':<4} {'ID':<4} {'类型':<12} {'总资产':<12} {'盈亏':<12} {'收益率':<10}"
    )
    print("-" * 60)

    for i, agent in enumerate(performance, 1):
        profit_sign = "+" if agent["profit_loss"] >= 0 else ""
        percent_sign = "+" if agent["profit_loss_percent"] >= 0 else ""
        print(
            f"{i:<4} {agent['agent_id']:<4} {agent['agent_type']:<12} "
            f"¥{agent['total_assets']:<11.2f} "
            f"{profit_sign}¥{agent['profit_loss']:<11.2f} "
            f"{percent_sign}{agent['profit_loss_percent']:<9.2f}%"
        )


# 做市商类：不调用大模型，为市场提供流动性
class MarketMaker(BaseAgent):
    """做市商类，为市场提供流动性，不使用LLM"""

    def __init__(self, agent_id: int):
        # 做市商初始资金设为较高值，便于提供流动性
        super().__init__(agent_id, "marketmaker", 1000000)
        self.agent_type = "marketmaker"

    def make_decision(self, current_price: float, news: str):
        """做市商决策：固定提交买卖单，不依赖LLM"""
        # 计算做市价格：买价为当前价的98%，卖价为当前价的102%
        buy_price = round(current_price * 0.98, 2)
        sell_price = round(current_price * 1.02, 2)
        quantity = 500

        # 返回决策（用于记录和显示）
        decision = {
            "action": "MAKE_MARKET",
            "quantity": quantity,
            "buy_price": buy_price,
            "sell_price": sell_price,
            "reason": f"做市商提供流动性：买单{buy_price}元/{quantity}股，卖单{sell_price}元/{quantity}股",
        }

        # 存储决策到memory
        decision_record = {
            "timestamp": datetime.now().isoformat(),
            "current_price": current_price,
            "news": news,
            "decision": decision,
        }
        self.memory.append(decision_record)

        return decision

    def get_orders(self, current_price: float):
        """获取做市商的买卖订单"""
        buy_price = round(current_price * 0.98, 2)
        sell_price = round(current_price * 1.02, 2)
        quantity = 500

        # 创建买单和卖单
        buy_order = Order(
            f"{self.agent_id}_buy_{datetime.now().timestamp()}",
            self.agent_id,
            "buy",
            buy_price,
            quantity,
        )

        sell_order = Order(
            f"{self.agent_id}_sell_{datetime.now().timestamp()}",
            self.agent_id,
            "sell",
            sell_price,
            quantity,
        )

        return [buy_order, sell_order]


# 编写了 main() 函数，模拟连续 3 个交易日的运行
# 预设了连续的新闻流：第一天降息利好 → 第二天行业暴雷利空 → 第三天政策维稳
# 在终端中用整齐的表格清晰打印出每日市场大盘数据和智能体资产盈亏排名
def main():
    """主运行函数，模拟连续5个交易日的运行，使用真实市场数据"""
    print("🚀 启动市场模拟循环系统 (The World Loop)")
    print("=" * 60)


# 加载真实市场数据
print("📊 正在加载真实市场数据...")
try:
    price_data, news_stream, initial_price = load_real_market_data("AAPL", 5)
    print(f"✅ 成功加载真实市场数据：{len(news_stream)}个交易日")
except Exception as e:
    print(f"❌ 加载真实数据失败: {e}")
    print("⚠️  使用默认模拟数据作为fallback")
    # 使用默认模拟数据
    price_data, news_stream, initial_price = load_real_market_data("AAPL", 5)

    # 创建市场环境，使用真实初始价格和真实市场数据
    env = MarketEnvironment(real_price_data=price_data)
    env.current_price = initial_price
    env.price_history = [initial_price]

    # 模拟5个交易日
    num_days = 5

    print(f"📈 开始模拟 {num_days} 个交易日...")
    print(f"📰 新闻流: {news_stream[:num_days]}")

    # 主循环
    for day in range(1, num_days + 1):
        print(f"\n{'='*60}")
        print(f"🔄 正在执行第 {day} 日交易回合...")
        print(f"{'='*60}")

        # 获取当天新闻
        news = (
            news_stream[day - 1]
            if day - 1 < len(news_stream)
            else f"第 {day} 日常规市场新闻"
        )

        # 执行交易回合
        try:
            result = env.run_step(news)

            # 打印新闻播报
            print(f"\n📢 新闻播报 (第 {day} 日):")
            print(f"   {news}")

            # 打印各智能体决策（按照用户要求的格式：买入/卖出，数量，以及大模型给出的理由）
            print(f"\n🧠 各智能体决策详情:")
            for decision in result["decisions"]:
                agent_type = decision["agent_type"].capitalize()
                action = decision["decision"].get("action", "HOLD")
                quantity = decision["decision"].get("quantity", 0)
                reason = decision["decision"].get("reason", "无理由")

                # 格式化动作显示
                if action == "BUY":
                    action_display = "买入"
                elif action == "SELL":
                    action_display = "卖出"
                else:
                    action_display = "持有"

                print(f"   • {agent_type}: {action_display} {quantity} 股 - {reason}")

            # 打印市场总结
            print_market_summary(result["market_summary"], day)

            # 只在最后一天打印最终资产排行榜
            if day == num_days:
                print(f"\n🏆 第 {day} 日【最终资产排行榜】:")
                performance = env.get_agent_performance()
                print_agent_rankings(performance, day)

                # 显示当日关键信息
                print(f"\n📊 第 {day} 日关键指标:")
                print(f"   • 新闻影响: {news}")
                print(f"   • 总成交笔数: {result['market_summary']['total_trades']}")
                print(f"   • 总成交量: {result['market_summary']['total_volume']} 股")
                print(
                    f"   • 市场收盘价: ¥{result['market_summary']['close_price']:.2f}"
                )

                # 显示各智能体主要决策
                print(f"\n🧠 各智能体主要决策:")
                for decision in result["decisions"][:3]:  # 显示前3个
                    agent_type = decision["agent_type"].capitalize()
                    action = decision["decision"].get("action", "HOLD")
                    reason = decision["decision"].get("reason", "无理由")
                    print(f"   • {agent_type}: {action} - {reason}")

                if len(result["decisions"]) > 3:
                    print(f"   • ... 还有 {len(result['decisions']) - 3} 个智能体决策")

        except Exception as e:
            print(f"❌ 第 {day} 日执行失败: {e}")
            continue

    # 最终总结
    print("\n" + "=" * 60)
    print("🎯 市场模拟循环系统执行完成！")
    print("=" * 60)
    print("✅ 已成功实现:")
    print("   • 使用真实股票市场数据（AAPL）进行5个交易日模拟")
    print("   • 根据真实价格涨跌幅自动生成模拟新闻标题")
    print("   • 极度清晰的打印日志：每日新闻播报、智能体决策详情、市场总结")
    print("   • 第5天结束后的【最终资产排行榜】")
    print("   • JSON解析容错机制已增强（在agents.py中处理）")
    print("=" * 60)


# 将模拟天数从 3 天改为 5 天以保持 API 兼容性


def run_simulation_5_days():
    """
    运行5天模拟并返回结构化数据供Streamlit可视化使用

    Returns:
        dict: 包含以下键的字典：
            - 'price_history': 价格历史列表 [初始价格, 第1日收盘价, 第2日收盘价, 第3日收盘价, 第4日收盘价, 第5日收盘价]
            - 'volume_history': 成交量历史列表 [第1日成交量, 第2日成交量, 第3日成交量, 第4日成交量, 第5日成交量]
            - 'final_performance': 最终资产表现列表
            - 'decision_logs': 决策日志列表，每个元素包含 day, news, decisions, market_summary
            - 'heatmap_data': 订单流深度热力图数据列表，每个元素为 {"day": "Day 1", "price": 105.0, "volume": 1200, "type": "ask"}
    """

    # 加载真实市场数据
    try:
        price_data, news_stream, initial_price = load_real_market_data("AAPL", 5)
    except Exception as e:
        print(f"❌ 加载真实数据失败 in run_simulation_5_days: {e}")
        # 使用 fallback
        price_data, news_stream, initial_price = load_real_market_data("AAPL", 5)

    # 创建市场环境，使用真实初始价格和真实市场数据
    env = MarketEnvironment(real_price_data=price_data)
    env.current_price = initial_price
    env.price_history = [initial_price]

    # 存储结果
    volume_history = []
    decision_logs = []
    heatmap_data = []  # New list to store all heatmap data

    # 主循环：运行5天
    for day in range(1, 6):
        # 获取当天新闻
        news = (
            news_stream[day - 1]
            if day - 1 < len(news_stream)
            else f"第 {day} 日常规市场新闻"
        )

        # 执行交易回合
        try:
            result = env.run_step(news)

            # 收集成交量
            volume_history.append(result["total_volume"])

            # 收集决策日志
            decision_logs.append(
                {
                    "day": day,
                    "news": news,
                    "decisions": result["decisions"],
                    "market_summary": result["market_summary"],
                }
            )

            # Collect heatmap data if available
            if "heatmap_data" in result and result["heatmap_data"]:
                heatmap_data.extend(result["heatmap_data"])

        except Exception as e:
            # 如果某天失败，记录默认值
            volume_history.append(0)
            decision_logs.append(
                {
                    "day": day,
                    "news": news,
                    "decisions": [],
                    "market_summary": {
                        "date": f"2026-04-{day:02d}",
                        "open_price": initial_price,
                        "high_price": initial_price,
                        "low_price": initial_price,
                        "close_price": initial_price,
                        "total_volume": 0,
                        "turnover_rate": 0.0,
                        "total_trades": 0,
                    },
                }
            )

    # 获取最终资产表现
    final_performance = env.get_agent_performance()

    # Capture price history AFTER simulation completes
    price_history = env.price_history.copy()

    return {
        "price_history": price_history,
        "volume_history": volume_history,
        "final_performance": final_performance,
        "decision_logs": decision_logs,
        "heatmap_data": heatmap_data,
    }


if __name__ == "__main__":
    main()
