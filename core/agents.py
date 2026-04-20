from typing import Dict, List
from datetime import datetime
import random
import os
import openai
from dotenv import load_dotenv

# 加载 .env 文件中的环境变量
load_dotenv()

# __新增依赖导入__： 在文件顶部添加了 `import openai` 和 `import os`，
# 为后续调用大模型做好准备


# 从 core.engine.py 导入 Order 类
from core.engine import Order, OrderBook


# 在 agents.py 文件中，实现了多智能体框架 (MAS)。
# 定义了一个 BaseAgent 基类和四个具体的智能体子类：RetailAgent、InstitutionalAgent、ValueAgent 和 AggressiveAgent。
# 每个智能体具有不同的初始资金和风险偏好参数。
# BaseAgent 类包含提交订单、更新资产和预留 LLM 接口的方法。
# 测试用例验证了不同智能体的订单提交和资产更新功能。
class BaseAgent:
    def __init__(self, agent_id: int, agent_type: str, initial_balance: float):
        self.agent_id = agent_id
        self.agent_type = agent_type
        self.balance = initial_balance
        self.portfolio: Dict[str, int] = {
            "STOCK": 1000
        }  # 持仓字典，键为股票代码，值为持仓数量
        self.memory: List[Dict] = []  # 用于记录该智能体历史决策的列表

    def submit_order(self, price: float, quantity: int, direction: str) -> Order:
        """生成 Order 对象"""
        order_id = f"{self.agent_id}_{datetime.now().timestamp()}"
        return Order(order_id, self.agent_id, direction, price, quantity)

    def update_assets(self, trade_info: Dict):
        """根据撮合结果更新现金和持仓"""
        if trade_info["buyer"] == self.agent_id:
            self.balance -= trade_info["price"] * trade_info["quantity"]
            stock_code = "STOCK"  # 假设所有订单都是针对同一支股票
            self.portfolio[stock_code] = (
                self.portfolio.get(stock_code, 0) + trade_info["quantity"]
            )
        elif trade_info["seller"] == self.agent_id:
            self.balance += trade_info["price"] * trade_info["quantity"]
            stock_code = "STOCK"
            self.portfolio[stock_code] = (
                self.portfolio.get(stock_code, 0) - trade_info["quantity"]
            )

        # 处理负持仓的情况
        if self.portfolio[stock_code] < 0:
            self.portfolio[stock_code] = 0

    def decide(self):
        """预留 LLM 接口，目前使用随机下单逻辑作为占位符"""
        # 未来将通过 LLM 注入决策
        if random.random() < 0.5:
            return self.submit_order(100, 1, "buy")
        else:
            return self.submit_order(100, 1, "sell")

    # 该方法会根据智能体类型（散户/机构/价值/激进）构建专属提示词（prompt），
    # 包含： • 智能体角色设定（如"散户：风险偏好高，资金有限..." • 当前资金余额和持仓情况 • 最新股价 • 传入的财经新闻（如"央行宣布全面降准50个基点..."）
    # 调用阿里云 Qwen 大模型
    # （通过兼容 OpenAI 格式的接口 [](https://dashscope.aliyuncs.com/compatible-mode/v1%EF%BC%89)[https://dashscope.aliyuncs.com/compatible-mode/v1）](https://dashscope.aliyuncs.com/compatible-mode/v1%EF%BC%89)
    # 强制要求模型返回标准 JSON 格式：`{"action": "BUY"/"SELL"/"HOLD", "quantity": 整数, "reason": "中文理由"}`
    # 自动解析 JSON 并调用 `submit_order()` 下单，同时将完整决策记录存入 `self.memory`

    def make_decision(self, current_price: float, news: str):
        """
        使用大模型进行决策
        :param current_price: 当前股价
        :param news: 财经新闻
        :return: 决策结果字典
        """
        # 构建角色设定描述
        role_descriptions = {
            "retail": "你是一名散户投资者，风险偏好高，资金有限，关注短期市场波动和利好消息",
            "institutional": "你是一名机构投资者，风险偏好低，资金雄厚，关注长期价值和宏观经济政策",
            "value": "你是一名价值投资者，风险偏好中等，关注公司基本面和长期投资价值",
            "aggressive": "你是一名激进型投资者，风险偏好高，资金适中，偏好高频交易和短期套利机会",
        }

        role_description = role_descriptions.get(
            self.agent_type, "你是一名投资者，根据市场情况做出投资决策"
        )

        # 构建 prompt
        prompt = f"""你是一名专业的金融投资顾问，请根据以下信息为{self.agent_type}投资者做出投资决策：

角色设定：{role_description}
当前资金余额：{self.balance}元
当前持仓：{self.portfolio}
最新股价：{current_price}元
财经新闻：{news}

请严格按照以下JSON格式返回你的决策结果，不要包含任何其他文字、解释或标记：
{{"action": "BUY" or "SELL" or "HOLD", "quantity": 整数, "price": 浮点数, "reason": "简短的中文理由"}}

注意：
- action 只能是 "BUY"、"SELL" 或 "HOLD"
- quantity 必须是正整数（BUY时）或非负整数（SELL时），HOLD时可为0
- price 必须是浮点数，表示委托价格（BUY时≤当前价，SELL时≥当前价）
- reason 必须是简短的中文理由，不超过50个字符
- 严格只返回JSON对象，不要有任何额外文本"""

        # 添加特定角色的强化指令
        if self.agent_type == "retail":
            # 散户：极度情绪化，看到负面新闻必须大幅折价抛售（市价的 90%）
            prompt += "\n\n特别强调：作为散户投资者，你极度情绪化！当遇到负面新闻（如财务造假、市场恐慌）时，必须立即以市价的90%大幅折价抛售股票，体现散户的非理性行为。"

        if self.agent_type == "value":
            # 价值投资者：'别人恐慌我贪婪'，看到暴雷新闻导致暴跌时，必须挂低价抄底买入
            prompt += "\n\n特别强调：作为价值投资者，你奉行'别人恐慌我贪婪'的原则！当遇到负面新闻导致市场暴跌时，必须立即以低于市价的折扣价（如85%-90%）挂单抄底买入，体现价值投资者的逆向思维。"

        try:
            # 配置 Qwen API
            client = openai.OpenAI(
                api_key=os.getenv("QWEN_API_KEY"),
                base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
            )

            # 调用大模型
            response = client.chat.completions.create(
                model="qwen-max",  # 使用 Qwen 最强模型
                messages=[
                    {
                        "role": "system",
                        "content": "你是一个专业的金融投资顾问，只返回严格的JSON格式决策结果",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
                max_tokens=200,
            )

            # 解析响应
            content = response.choices[0].message.content.strip()

            # 提取JSON部分（如果响应中包含额外文本）
            import json
            import re

            # 尝试多种JSON提取和 parsing 策略
            decision = None
            parsing_errors = []

            # Strategy 1: Try to extract JSON object with regex
            try:
                json_match = re.search(r"\{.*?\}", content, re.DOTALL)
                if json_match:
                    json_str = json_match.group(0)
                    decision = json.loads(json_str)
            except json.JSONDecodeError as e:
                parsing_errors.append(f"Regex extraction failed: {e}")

            # Strategy 2: Try to extract JSON array (in case model returns array)
            if decision is None:
                try:
                    json_match = re.search(r"\[.*?\]", content, re.DOTALL)
                    if json_match:
                        json_str = json_match.group(0)
                        parsed = json.loads(json_str)
                        if isinstance(parsed, list) and len(parsed) > 0:
                            decision = parsed[0]  # Take first item
                except json.JSONDecodeError as e:
                    parsing_errors.append(f"Array extraction failed: {e}")

            # Strategy 3: Try to parse entire content
            if decision is None:
                try:
                    decision = json.loads(content)
                except json.JSONDecodeError as e:
                    parsing_errors.append(f"Full content parsing failed: {e}")

            # Strategy 4: Try to fix common JSON issues (missing quotes, trailing commas)
            if decision is None:
                try:
                    # Remove trailing commas and fix common issues
                    fixed_content = content
                    # Remove trailing commas before }
                    fixed_content = re.sub(r",\s*}", "}", fixed_content)
                    # Remove trailing commas before ]
                    fixed_content = re.sub(r",\s*]", "]", fixed_content)
                    # Ensure double quotes for keys
                    fixed_content = re.sub(r"(\w+):", r'"\1":', fixed_content)
                    # Try parsing the fixed content
                    decision = json.loads(fixed_content)
                except json.JSONDecodeError as e:
                    parsing_errors.append(f"Fixed content parsing failed: {e}")

            # If still no decision, raise a specific error
            if decision is None:
                error_msg = "JSON parsing failed with all strategies: " + "; ".join(
                    parsing_errors
                )
                print(f"⚠️  JSON解析失败: {error_msg}")
                raise ValueError(error_msg)

            # 验证决策格式
            if (
                not isinstance(decision, dict)
                or "action" not in decision
                or "quantity" not in decision
                or "price" not in decision
                or "reason" not in decision
            ):
                raise ValueError("Invalid decision format")

            # 执行订单
            if decision["action"] == "BUY":
                order = self.submit_order(
                    decision["price"], decision["quantity"], "buy"
                )
            elif decision["action"] == "SELL":
                # 确保不卖出超过持仓量
                stock_code = "STOCK"
                available_quantity = self.portfolio.get(stock_code, 0)
                sell_quantity = min(decision["quantity"], available_quantity)
                if sell_quantity > 0:
                    order = self.submit_order(decision["price"], sell_quantity, "sell")
                else:
                    order = None
                    decision["action"] = "HOLD"
                    decision["reason"] = "持仓不足，无法卖出"
            else:  # HOLD
                order = None

            # 存储决策到memory
            decision_record = {
                "timestamp": datetime.now().isoformat(),
                "current_price": current_price,
                "news": news,
                "decision": decision,
            }
            self.memory.append(decision_record)

            return decision

        except Exception as e:
            # 如果API调用失败，返回默认决策
            print(f"LLM API调用失败: {e}")
            # 默认决策：根据资金和持仓简单判断
            if (
                self.balance > current_price * 10
                and self.portfolio.get("STOCK", 0) == 0
            ):
                decision = {
                    "action": "BUY",
                    "quantity": 10,
                    "reason": "资金充足，空仓买入",
                }
            elif self.portfolio.get("STOCK", 0) > 0:
                decision = {
                    "action": "HOLD",
                    "quantity": 0,
                    "reason": "持有仓位，暂不操作",
                }
            else:
                decision = {
                    "action": "HOLD",
                    "quantity": 0,
                    "reason": "资金不足，暂不操作",
                }

            # 存储默认决策
            decision_record = {
                "timestamp": datetime.now().isoformat(),
                "current_price": current_price,
                "news": news,
                "decision": decision,
            }
            self.memory.append(decision_record)

            return decision


class RetailAgent(BaseAgent):
    def __init__(self, agent_id: int):
        super().__init__(agent_id, "retail", 50000)
        # 配置高风险偏好参数
        self.risk_preference = "high"


class InstitutionalAgent(BaseAgent):
    def __init__(self, agent_id: int):
        super().__init__(agent_id, "institutional", 150000)
        # 策略稳健，配置低风险偏好参数
        self.risk_preference = "low"


class ValueAgent(BaseAgent):
    def __init__(self, agent_id: int):
        super().__init__(agent_id, "value", 100000)
        # 关注基本面，资金适中
        self.risk_preference = "medium"


class AggressiveAgent(BaseAgent):
    def __init__(self, agent_id: int):
        super().__init__(agent_id, "aggressive", 100000)
        # 偏好高频交易，初始资金适中
        self.risk_preference = "high"


# 测试用例
# - 在文件末尾添加了专门的 LLM 决策测试
# - 模拟真实财经新闻："央行宣布全面降准50个基点释放长期资金"
# - 分别调用散户和机构投资者的 `make_decision()` 方法
# - 在终端打印出两者不同的投资决策和理由（体现不同角色的差异化判断）

if __name__ == "__main__":
    # 创建不同类型的智能体
    retail_agent = RetailAgent(1)
    institutional_agent = InstitutionalAgent(2)
    value_agent = ValueAgent(3)
    aggressive_agent = AggressiveAgent(4)

    # 提交订单
    print("Retail Agent Order:", retail_agent.decide())
    print("Institutional Agent Order:", institutional_agent.decide())
    print("Value Agent Order:", value_agent.decide())
    print("Aggressive Agent Order:", aggressive_agent.decide())

    # 创建订单簿
    order_book = OrderBook()

    # 将订单加入订单簿
    order_book.add_order(retail_agent.decide())
    order_book.add_order(institutional_agent.decide())
    order_book.add_order(value_agent.decide())
    order_book.add_order(aggressive_agent.decide())

    # 撮合订单并更新资产
    while True:
        trade_info = order_book.match_order()
        if not trade_info:
            break
        print("撮合结果:", trade_info)

        # 更新买家和卖家的资产
        for agent in [retail_agent, institutional_agent, value_agent, aggressive_agent]:
            if (
                agent.agent_id == trade_info["buyer"]
                or agent.agent_id == trade_info["seller"]
            ):
                agent.update_assets(trade_info)

        # 打印更新后的资产
        print("Retail Agent Portfolio:", retail_agent.portfolio)
        print("Retail Agent Balance:", retail_agent.balance)
        print("Institutional Agent Portfolio:", institutional_agent.portfolio)
        print("Institutional Agent Balance:", institutional_agent.balance)
        print("Value Agent Portfolio:", value_agent.portfolio)
        print("Value Agent Balance:", value_agent.balance)
        print("Aggressive Agent Portfolio:", aggressive_agent.portfolio)
        print("Aggressive Agent Balance:", aggressive_agent.balance)

    # LLM 决策测试用例
    print("\n" + "=" * 50)
    print("LLM 决策测试用例")
    print("=" * 50)

    # 模拟财经新闻
    news = "央行宣布全面降准50个基点释放长期资金"

    # 测试散户和机构投资者的决策
    print(f"\n财经新闻: {news}")
    print(f"当前股价: 100.0 元")

    # 测试散户投资者
    retail_decision = retail_agent.make_decision(100.0, news)
    print(f"\n散户投资者决策:")
    print(f"  动作: {retail_decision['action']}")
    print(f"  数量: {retail_decision['quantity']}")
    print(f"  理由: {retail_decision['reason']}")

    # 测试机构投资者
    institutional_decision = institutional_agent.make_decision(100.0, news)
    print(f"\n机构投资者决策:")
    print(f"  动作: {institutional_decision['action']}")
    print(f"  数量: {institutional_decision['quantity']}")
    print(f"  理由: {institutional_decision['reason']}")

    print("\n" + "=" * 50)
    print("LLM 决策测试完成")
    print("=" * 50)
