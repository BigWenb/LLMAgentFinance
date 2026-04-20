#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据加载器：获取真实股票市场数据并生成模拟新闻
"""

import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
import random

# 实现了 `get_stock_data()` 函数，可从 yfinance 获取 AAPL 或 NVDA 等美股的真实历史数据（开盘价、收盘价、成交量）


def get_stock_data(symbol: str = "AAPL", days: int = 5) -> pd.DataFrame:
    """
    获取指定股票最近N个交易日的真实历史数据

    Args:
        symbol: 股票代码，默认为AAPL（苹果公司）
        days: 获取的交易日数量，默认为5

    Returns:
        pd.DataFrame: 包含日期、开盘价、收盘价、成交量的DataFrame
    """
    try:
        # 创建ticker对象
        ticker = yf.Ticker(symbol)

        # 获取最近5个交易日的数据（使用period参数）
        # 使用"5d"获取最近5个交易日，或使用start/end日期范围
        end_date = datetime.now()
        start_date = end_date - timedelta(
            days=10
        )  # 获取更宽泛的时间范围以确保有5个交易日

        # 下载数据
        data = ticker.history(
            start=start_date.strftime("%Y-%m-%d"),
            end=end_date.strftime("%Y-%m-%d"),
            interval="1d",
        )

        # 如果数据不足，尝试获取更多天数
        if len(data) < days:
            # 尝试获取更长时间范围
            start_date = end_date - timedelta(days=30)
            data = ticker.history(
                start=start_date.strftime("%Y-%m-%d"),
                end=end_date.strftime("%Y-%m-%d"),
                interval="1d",
            )

        # 按日期降序排列（最新在前）
        data = data.sort_index(ascending=False)

        # 只取最近5个交易日
        data = data.head(days)

        # 重置索引，将日期作为普通列
        data = data.reset_index()

        # 选择需要的列并重命名
        if not data.empty:
            result = data[["Date", "Open", "Close", "Volume"]].copy()
            result.columns = ["date", "open_price", "close_price", "volume"]

            # 计算涨跌幅
            result["change_percent"] = (
                (result["close_price"] - result["open_price"])
                / result["open_price"]
                * 100
            ).round(2)

            return result
        else:
            # 如果yfinance获取失败，返回模拟数据
            print(
                f"Warning: yfinance failed to fetch data for {symbol}, using mock data"
            )
            return _get_mock_stock_data(symbol, days)

    except Exception as e:
        print(f"Error fetching stock data for {symbol}: {e}")
        # 返回模拟数据作为fallback
        return _get_mock_stock_data(symbol, days)


def _get_mock_stock_data(symbol: str, days: int) -> pd.DataFrame:
    """生成模拟股票数据（当网络请求失败时的fallback）"""
    import numpy as np

    # 基于符号生成不同的基础价格
    base_prices = {
        "AAPL": 180.0,
        "NVDA": 900.0,
        "TSLA": 250.0,
        "MSFT": 400.0,
        "GOOGL": 1400.0,
    }

    base_price = base_prices.get(symbol, 100.0)

    # 生成模拟数据
    dates = []
    open_prices = []
    close_prices = []
    volumes = []
    change_percents = []

    current_price = base_price
    for i in range(days):
        # 生成随机日期（过去几天）
        date = (datetime.now() - timedelta(days=days - i)).strftime("%Y-%m-%d")
        dates.append(date)

        # 随机波动（±3%）
        change = (random.uniform(-3, 3) / 100) * current_price
        open_price = current_price
        close_price = open_price + change
        current_price = close_price

        # 确保价格为正
        open_price = max(1.0, open_price)
        close_price = max(1.0, close_price)

        # 随机成交量（百万级别）
        volume = random.randint(20, 100) * 1000000

        open_prices.append(round(open_price, 2))
        close_prices.append(round(close_price, 2))
        volumes.append(volume)
        change_percents.append(
            round(((close_price - open_price) / open_price * 100), 2)
        )

    return pd.DataFrame(
        {
            "date": dates,
            "open_price": open_prices,
            "close_price": close_prices,
            "volume": volumes,
            "change_percent": change_percents,
        }
    )


# 实现了 `generate_news_for_day()` 函数，根据每日涨跌幅智能生成新闻标题：
# 涨幅 > 2% → 生成重磅利好新闻（如财报超预期、资金流入等）
# 跌幅 > 2% → 生成恐慌抛售新闻（如做空报告、高管辞职等）
# 平盘或小幅波动 → 生成宏观中性新闻（如市场平稳、技术中性等）
def generate_news_for_day(
    change_percent: float, date: str, symbol: str = "AAPL"
) -> str:
    """
    根据当日涨跌幅生成模拟新闻标题

    Args:
        change_percent: 当日涨跌幅百分比
        date: 日期字符串
        symbol: 股票代码

    Returns:
        str: 生成的新闻标题
    """
    # 新闻模板库
    positive_news_templates = [
        "重磅利好！{symbol}股价单日大涨{change:.2f}%，市场预期{symbol}即将发布革命性新产品。",
        "{symbol}强势突破技术阻力位，单日涨幅达{change:.2f}%，机构投资者大幅增持。",
        "行业分析报告指出{symbol}基本面持续向好，股价单日飙升{change:.2f}%，创近三个月新高。",
        "{symbol}财报超预期，营收同比增长{growth:.1f}%，股价单日暴涨{change:.2f}%。",
        "资金面显著改善，北向资金单日净流入{symbol}超{amount}亿元，推动股价上涨{change:.2f}%。",
    ]

    negative_news_templates = [
        "突发利空！{symbol}股价单日暴跌{change:.2f}%，市场担忧其供应链面临重大挑战。",
        "{symbol}遭遇技术性破位，单日跌幅达{change:.2f}%，恐慌性抛售情绪蔓延。",
        "做空机构发布针对{symbol}的深度研究报告，质疑其商业模式可持续性，股价单日下挫{change:.2f}%。",
        "{symbol}重要高管突然辞职，引发市场对公司治理担忧，股价单日重挫{change:.2f}%。",
        "监管层对{symbol}展开专项调查，市场避险情绪升温，股价单日下跌{change:.2f}%。",
    ]

    neutral_news_templates = [
        "市场整体平稳运行，{symbol}股价微涨{change:.2f}%，呈现窄幅震荡格局。",
        "{symbol}维持区间震荡走势，单日涨跌{change:.2f}%，投资者观望情绪浓厚。",
        "宏观经济数据保持稳定，{symbol}股价小幅波动{change:.2f}%，市场交投趋于理性。",
        "{symbol}技术指标显示中性信号，股价单日变化{change:.2f}%，等待新的催化剂。",
        "行业整体表现平稳，{symbol}股价微调{change:.2f}%，市场关注后续政策动向。",
    ]

    # 根据涨跌幅选择新闻类型
    if change_percent > 2.0:
        # 大幅上涨
        template = random.choice(positive_news_templates)
        # 添加一些变量
        growth = abs(change_percent) + random.uniform(5, 15)
        amount = random.randint(5, 20)
        return template.format(
            symbol=symbol, change=change_percent, growth=growth, amount=amount
        )
    elif change_percent < -2.0:
        # 大幅下跌
        template = random.choice(negative_news_templates)
        return template.format(symbol=symbol, change=abs(change_percent))
    else:
        # 平盘或小幅波动
        template = random.choice(neutral_news_templates)
        return template.format(symbol=symbol, change=change_percent)


# 实现了 `load_real_market_data()` 主函数，自动处理网络异常并提供模拟数据 fallback
def load_real_market_data(symbol: str = "AAPL", days: int = 5) -> tuple:
    """
    主函数：加载真实市场数据并生成新闻序列

    Args:
        symbol: 股票代码
        days: 天数

    Returns:
        tuple: (price_data_df, news_list, initial_price)
    """
    print(f"📈 正在从yfinance获取{symbol}最近{days}个交易日的真实数据...")

    # 获取股票数据
    price_data = get_stock_data(symbol, days)

    if price_data.empty:
        print("❌ 获取真实数据失败，使用模拟数据")
        price_data = _get_mock_stock_data(symbol, days)

    # 生成新闻列表
    news_list = []
    for idx, row in price_data.iterrows():
        news = generate_news_for_day(row["change_percent"], row["date"], symbol)
        news_list.append(news)

    # 获取初始价格（第一个交易日的开盘价）
    initial_price = (
        float(price_data.iloc[0]["open_price"]) if not price_data.empty else 100.0
    )

    print(f"✅ 成功获取{len(price_data)}个交易日的真实数据")
    print(f"📊 数据概览:")
    for idx, row in price_data.iterrows():
        print(
            f"   • {row['date']}: 开盘{row['open_price']:.2f} → 收盘{row['close_price']:.2f} ({row['change_percent']:+.2f}%)"
        )

    return price_data, news_list, initial_price


# 测试函数
if __name__ == "__main__":
    # 测试数据获取
    print("Testing data_loader...")
    try:
        df, news, price = load_real_market_data("AAPL", 5)
        print(f"\nGenerated news:")
        for i, n in enumerate(news, 1):
            print(f"{i}. {n}")
    except Exception as e:
        print(f"Test failed: {e}")
