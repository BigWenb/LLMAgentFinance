#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Streamlit 可视化监控大屏 - Apple 风格 Dark Mode 金融终端
毕设项目：多智能体金融交易模拟系统
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import sys
import os
import numpy as np

# Add the parent directory (root) to Python path to import simulation.py
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import simulation module
try:
    from simulation import run_simulation_5_days, MarketEnvironment
except ImportError as e:
    st.error(f"无法导入 simulation 模块: {e}")
    st.stop()

# 设置页面配置 - Apple Dark Mode
st.set_page_config(
    page_title="🍎 LLMAgentFinance - 金融交易模拟系统",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "Get Help": "https://docs.streamlit.io",
        "Report a bug": "https://github.com/streamlit/streamlit/issues",
        "About": "# Apple 风格 Dark Mode 金融终端\n\n专为金融交易模拟设计的高端可视化仪表板",
    },
)

# ========== 侧边栏：控制面板 ==========
with st.sidebar:
    st.header("⚙️ 控制面板")
    st.markdown("---")

    # 开始沙盘推演按钮
    if st.button("🚀 开始沙盘推演", use_container_width=True, type="primary"):
        with st.spinner("大模型正在进行多日深度推演，请耐心等待（约 1-2 分钟）..."):
            try:
                # Run the simulation
                simulation_data = run_simulation_5_days()
                st.session_state["simulation_data"] = simulation_data
                st.success("✅ 推演完成！数据已加载到界面。")
            except Exception as e:
                st.error(f"❌ 推演失败: {e}")
                st.session_state["simulation_data"] = None

    st.markdown("---")
    st.caption("💡 提示：点击上方按钮启动多日深度推演，系统将自动运行并显示实时结果。")


# 主看板 - Apple Dark Mode
st.markdown("<div style='padding: 0 24px;'>", unsafe_allow_html=True)

# ========== 第一行：市场关键指标卡片 ==========
st.subheader("📊 市场关键指标")

# 创建指标卡片容器 - 始终显示，即使没有模拟数据
col1, col2, col3, col4 = st.columns(4)

# 当前价格卡片
with col1:
    if (
        "simulation_data" not in st.session_state
        or st.session_state["simulation_data"] is None
        or "price_history" not in st.session_state["simulation_data"]
        or not st.session_state["simulation_data"]["price_history"]
    ):
        # Placeholder for latest price
        st.metric(
            label="💰 最新大盘价",
            value="¥--",
            delta="▲ --%",
        )
    else:
        simulation_data = st.session_state["simulation_data"]
        price_history = simulation_data["price_history"]
        if len(price_history) >= 2:  # Need at least 2 prices to calculate change
            current_price = price_history[-1]
            prev_price = price_history[-2]
            change_percent = (
                ((current_price - prev_price) / prev_price * 100)
                if prev_price != 0
                else 0
            )

            # Format delta string
            if change_percent >= 0:
                delta_str = f"▲ {change_percent:.2f}%"
            else:
                delta_str = f"▼ {abs(change_percent):.2f}%"

            st.metric(
                label="💰 最新大盘价",
                value=f"¥{current_price:.2f}",
                delta=delta_str,
            )
        elif len(price_history) == 1:
            # Only initial price available
            current_price = price_history[0]
            st.metric(
                label="💰 最新大盘价",
                value=f"¥{current_price:.2f}",
                delta="▲ 0.00%",
            )
        else:
            st.metric(
                label="💰 最新大盘价",
                value="¥--",
                delta="▲ --%",
            )

# 单日涨跌幅卡片
with col2:
    if (
        "simulation_data" not in st.session_state
        or st.session_state["simulation_data"] is None
        or "price_history" not in st.session_state["simulation_data"]
        or len(st.session_state["simulation_data"]["price_history"]) < 2
    ):
        st.metric(
            label="📈 单日涨跌幅",
            value="--%",
            delta="▲ --%",
        )
    else:
        simulation_data = st.session_state["simulation_data"]
        price_history = simulation_data["price_history"]
        current_price = price_history[-1]
        prev_price = price_history[-2]
        change_percent = (
            ((current_price - prev_price) / prev_price * 100) if prev_price != 0 else 0
        )

        # Format delta string
        if change_percent >= 0:
            delta_str = f"▲ {change_percent:.2f}%"
        else:
            delta_str = f"▼ {abs(change_percent):.2f}%"

        st.metric(
            label="📈 单日涨跌幅",
            value=f"{change_percent:+.2f}%",
            delta=delta_str,
        )

# 总成交量卡片
with col3:
    if (
        "simulation_data" not in st.session_state
        or st.session_state["simulation_data"] is None
        or "volume_history" not in st.session_state["simulation_data"]
        or not st.session_state["simulation_data"]["volume_history"]
    ):
        st.metric(
            label="📊 总成交量",
            value="--",
            delta="等待数据...",
        )
    else:
        simulation_data = st.session_state["simulation_data"]
        total_volume = sum(simulation_data["volume_history"])
        avg_volume = (
            total_volume / len(simulation_data["volume_history"])
            if simulation_data["volume_history"]
            else 0
        )

        st.metric(
            label="📊 总成交量",
            value=f"{total_volume:,}",
            delta=f"日均: {avg_volume:,.0f} 股",
        )

# 市场情绪指数卡片
with col4:
    if (
        "simulation_data" not in st.session_state
        or st.session_state["simulation_data"] is None
        or "final_performance" not in st.session_state["simulation_data"]
        or not st.session_state["simulation_data"]["final_performance"]
    ):
        st.metric(
            label="💡 市场情绪指数",
            value="--",
            delta="中性",
        )
    else:
        simulation_data = st.session_state["simulation_data"]
        # Calculate market sentiment based on agent performance
        if simulation_data["final_performance"]:
            # Calculate average profit/loss percent across all agents
            profits = [
                agent.get("profit_loss_percent", 0)
                for agent in simulation_data["final_performance"]
            ]
            if profits:
                avg_profit = np.mean(profits)
                # Map to 0-100 scale where 0% = 50, positive = higher, negative = lower
                sentiment_score = max(0, min(100, 50 + avg_profit))

                if sentiment_score > 70:
                    delta_str = "乐观"
                elif sentiment_score > 30:
                    delta_str = "中性"
                else:
                    delta_str = "悲观"

                st.metric(
                    label="💡 市场情绪指数",
                    value=f"{sentiment_score:.1f}",
                    delta=delta_str,
                )
            else:
                st.metric(
                    label="💡 市场情绪指数",
                    value="50.0",
                    delta="中性",
                )
        else:
            st.metric(
                label="💡 市场情绪指数",
                value="50.0",
                delta="中性",
            )

# ========== 第二行：高保真交互图表 ==========
st.subheader("📈 数据可视化分析")

# 创建两列布局
col_left, col_right = st.columns([2, 1])

# 左侧：大盘价格走势折线图
with col_left:
    st.markdown("<h3>🕯️ 大盘价格走势</h3>", unsafe_allow_html=True)

    if (
        "simulation_data" not in st.session_state
        or st.session_state["simulation_data"] is None
        or "price_history" not in st.session_state["simulation_data"]
        or not st.session_state["simulation_data"]["price_history"]
    ):
        # Show placeholder chart
        placeholder_data = pd.DataFrame(
            {"date": ["D1", "D2", "D3", "D4", "D5"], "price": [100, 102, 98, 105, 103]}
        )
        placeholder_fig = px.line(
            placeholder_data,
            x="date",
            y="price",
            markers=True,
            line_shape="spline",
        )
        placeholder_fig.update_layout(
            showlegend=False,
            margin=dict(l=0, r=0, t=0, b=0),
            height=300,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(showgrid=False, showticklabels=True, zeroline=False),
            yaxis=dict(showgrid=True, showticklabels=True, zeroline=False),
            font=dict(size=10),
        )
        placeholder_fig.update_traces(line_color="#3b82f6", marker_size=4)
        st.plotly_chart(
            placeholder_fig,
            use_container_width=True,
            config={"displayModeBar": False},
        )
        st.caption("📊 价格走势图（等待模拟数据）")
    else:
        simulation_data = st.session_state["simulation_data"]
        price_history = simulation_data["price_history"]
        if len(price_history) >= 2:  # Need at least 2 points for a meaningful chart
            # Create time series data - D1 is initial price, D2-D4 are day 1-3 closing prices
            # For 3-day simulation: [initial, day1_close, day2_close, day3_close] -> 4 points
            dates = [f"D{i}" for i in range(1, len(price_history) + 1)]

            price_df = pd.DataFrame({"date": dates, "price": price_history})

            price_fig = px.line(
                price_df,
                x="date",
                y="price",
                markers=True,
                line_shape="spline",
                title="大盘价格走势",
            )
            price_fig.update_layout(
                showlegend=False,
                margin=dict(l=40, r=40, t=40, b=40),
                height=300,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                xaxis=dict(showgrid=True, showticklabels=True, zeroline=False),
                yaxis=dict(showgrid=True, showticklabels=True, zeroline=False),
                font=dict(size=11),
                title_font=dict(size=14, weight="bold"),
                template="plotly_dark",
            )
            price_fig.update_traces(line_color="#3b82f6", marker_size=6, line_width=3)

            st.plotly_chart(
                price_fig,
                use_container_width=True,
                config={"displayModeBar": False},
            )
        else:
            st.warning("暂无足够的价格数据生成走势图")

# 右侧：智能体多空情绪雷达图或柱状图
with col_right:
    st.markdown("<h3>🎯 智能体多空情绪</h3>", unsafe_allow_html=True)

    if (
        "simulation_data" not in st.session_state
        or st.session_state["simulation_data"] is None
        or "final_performance" not in st.session_state["simulation_data"]
        or not st.session_state["simulation_data"]["final_performance"]
    ):
        # Show placeholder radar chart
        placeholder_agents = ["散户", "机构", "价值", "激进"]
        placeholder_scores = [50, 50, 50, 50]

        placeholder_radar_fig = go.Figure()
        placeholder_radar_fig.add_trace(
            go.Scatterpolar(
                r=placeholder_scores + [placeholder_scores[0]],
                theta=placeholder_agents + [placeholder_agents[0]],
                fill="toself",
                name="情绪指数",
                line=dict(color="#3b82f6", width=2),
                fillcolor="rgba(59, 130, 246, 0.15)",
                marker=dict(size=6, color="#3b82f6"),
            )
        )

        placeholder_radar_fig.update_layout(
            polar=dict(
                radialaxis=dict(
                    visible=True,
                    range=[0, 100],
                    tickvals=[0, 25, 50, 75, 100],
                    ticktext=["0%", "25%", "50%", "75%", "100%"],
                    tickfont=dict(size=9),
                    gridcolor="#333",
                    linecolor="#444",
                ),
                angularaxis=dict(
                    tickfont=dict(size=10),
                    gridcolor="#333",
                    linecolor="#444",
                ),
            ),
            showlegend=False,
            template="plotly_dark",
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(size=10),
            title_font=dict(size=12, weight="bold"),
            margin=dict(l=15, r=15, t=30, b=15),
            height=280,
        )

        st.plotly_chart(
            placeholder_radar_fig,
            use_container_width=True,
            config={"displayModeBar": False},
        )
        st.caption("📊 多空情绪分析（等待模拟数据）")
    else:
        simulation_data = st.session_state["simulation_data"]
        # Calculate sentiment scores for different agent types
        agent_types = ["散户", "机构", "价值", "激进"]
        sentiment_scores = []

        # Calculate based on performance metrics
        for agent_type in agent_types:
            # Find agents of this type
            agents_of_type = [
                agent
                for agent in simulation_data["final_performance"]
                if agent.get("agent_type", "").lower() == agent_type.lower()
            ]

            if agents_of_type:
                # Calculate average profit/loss percent
                avg_profit = np.mean(
                    [agent.get("profit_loss_percent", 0) for agent in agents_of_type]
                )
                # Normalize to 0-100 scale
                score = max(
                    0, min(100, (avg_profit + 100) / 2)
                )  # Map -100 to 100 -> 0 to 100
                sentiment_scores.append(score)
            else:
                sentiment_scores.append(50)  # Neutral default

        # Create radar chart
        fig_radar = go.Figure()

        fig_radar.add_trace(
            go.Scatterpolar(
                r=sentiment_scores + [sentiment_scores[0]],  # Close the loop
                theta=agent_types + [agent_types[0]],
                fill="toself",
                name="情绪指数",
                line=dict(color="#3b82f6", width=3),
                fillcolor="rgba(59, 130, 246, 0.2)",
                marker=dict(size=8, color="#3b82f6"),
            )
        )

        fig_radar.update_layout(
            polar=dict(
                radialaxis=dict(
                    visible=True,
                    range=[0, 100],
                    tickvals=[0, 25, 50, 75, 100],
                    ticktext=["0%", "25%", "50%", "75%", "100%"],
                    tickfont=dict(size=10),
                    gridcolor="#333",
                    linecolor="#444",
                ),
                angularaxis=dict(
                    tickfont=dict(size=11),
                    gridcolor="#333",
                    linecolor="#444",
                ),
            ),
            showlegend=False,
            template="plotly_dark",
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(size=11),
            title_font=dict(size=14, weight="bold"),
            margin=dict(l=20, r=20, t=40, b=20),
            height=280,
        )

        st.plotly_chart(fig_radar, use_container_width=True)

# ========== 第三行：标签页 ==========
st.subheader("📋 数据分析视图")

# Create tabs
tab1, tab2, tab3 = st.tabs(
    ["🏆 智能体资产排行榜", "📜 实时交易日志流", "🔥 订单流深度热力图"]
)

# Tab 1: 智能体资产排行榜
with tab1:
    st.markdown("<h3>🏆 智能体资产排行榜</h3>", unsafe_allow_html=True)

    if (
        "simulation_data" not in st.session_state
        or st.session_state["simulation_data"] is None
        or "final_performance" not in st.session_state["simulation_data"]
        or not st.session_state["simulation_data"]["final_performance"]
    ):
        # Show placeholder leaderboard
        placeholder_leaderboard = pd.DataFrame(
            {
                "排名": [1, 2, 3, 4, 5],
                "智能体": ["散户A", "机构B", "价值C", "激进D", "散户E"],
                "类型": ["散户", "机构", "价值", "激进", "散户"],
                "总资产": ["¥105,230", "¥103,890", "¥102,450", "¥101,780", "¥100,230"],
                "收益率": ["+5.23%", "+3.89%", "+2.45%", "+1.78%", "+0.23%"],
            }
        )

        st.dataframe(
            placeholder_leaderboard,
            hide_index=True,
            use_container_width=True,
            column_config={
                "排名": st.column_config.NumberColumn(width="small"),
                "智能体": st.column_config.TextColumn(width="medium"),
                "类型": st.column_config.TextColumn(width="small"),
                "总资产": st.column_config.TextColumn(width="medium"),
                "收益率": st.column_config.TextColumn(width="small"),
            },
        )
        st.caption("📊 智能体资产排行榜（等待模拟数据）")
    else:
        simulation_data = st.session_state["simulation_data"]
        # Sort by profit_loss_percent descending
        sorted_agents = sorted(
            simulation_data["final_performance"],
            key=lambda x: x.get("profit_loss_percent", 0),
            reverse=True,
        )

        # Create leaderboard dataframe
        leaderboard_data = []
        for i, agent in enumerate(sorted_agents[:5]):
            # Use real agent ID and type, create meaningful names
            agent_id = agent.get("agent_id", i + 1)
            agent_type = agent.get("agent_type", "未知").capitalize()

            # Create intelligent agent name based on type and ID
            if agent_type == "Retail":
                agent_name = f"散户-{agent_id}"
            elif agent_type == "Institutional":
                agent_name = f"机构-{agent_id}"
            elif agent_type == "Value":
                agent_name = f"价值-{agent_id}"
            elif agent_type == "Aggressive":
                agent_name = f"激进-{agent_id}"
            elif agent_type == "Marketmaker":
                agent_name = f"做市商-{agent_id}"
            else:
                agent_name = f"智能体-{agent_id}"

            leaderboard_data.append(
                {
                    "排名": i + 1,
                    "智能体": agent_name,
                    "类型": agent_type,
                    "总资产": f"¥{agent.get('total_assets', 100000):,.2f}",
                    "收益率": f"{agent.get('profit_loss_percent', 0):+.2f}%",
                }
            )

        if leaderboard_data:
            leaderboard_df = pd.DataFrame(leaderboard_data)

            # Apply color formatting
            def color_returns(val):
                if isinstance(val, str) and "+" in val:
                    return "color: #4ade80"
                elif isinstance(val, str) and "-" in val:
                    return "color: #f87171"
                else:
                    return ""

            st.dataframe(
                leaderboard_df,
                hide_index=True,
                use_container_width=True,
                column_config={
                    "排名": st.column_config.NumberColumn(width="small"),
                    "智能体": st.column_config.TextColumn(width="medium"),
                    "类型": st.column_config.TextColumn(width="small"),
                    "总资产": st.column_config.TextColumn(width="medium"),
                    "收益率": st.column_config.TextColumn(width="small"),
                },
            )
        else:
            st.info("暂无智能体性能数据")

# Tab 2: 实时交易日志流
with tab2:
    st.markdown("<h3>📜 实时交易日志流</h3>", unsafe_allow_html=True)

    if (
        "simulation_data" not in st.session_state
        or st.session_state["simulation_data"] is None
        or "decision_logs" not in st.session_state["simulation_data"]
        or not st.session_state["simulation_data"]["decision_logs"]
    ):
        # Show placeholder log stream
        st.markdown(
            '<div class="log-time">🕒 等待模拟数据...</div><div class="log-news">请先点击侧边栏的"开始沙盘推演"按钮启动模拟</div>',
            unsafe_allow_html=True,
        )
        st.caption("📝 实时交易日志流（等待模拟数据）")
    else:
        simulation_data = st.session_state["simulation_data"]

        if "decision_logs" in simulation_data and simulation_data["decision_logs"]:
            # Display latest 3 days of logs
            recent_logs = (
                simulation_data["decision_logs"][-3:]
                if len(simulation_data["decision_logs"]) > 3
                else simulation_data["decision_logs"]
            )

            for day_data in reversed(recent_logs):
                day_num = day_data["day"]
                news = day_data["news"]
                decisions = day_data["decisions"]
                summary = day_data["market_summary"]

                # Format timestamp
                now = datetime.now()
                timestamp = now.strftime("%H:%M:%S")

                st.markdown(
                    f'<div class="log-time">🕒 {timestamp} | 第 {day_num} 日</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    f'<div class="log-news">{news}</div>', unsafe_allow_html=True
                )

                st.markdown("<strong>🧠 智能体决策:</strong>", unsafe_allow_html=True)
                for decision in decisions[:5]:  # Show first 5 decisions
                    agent_type = decision["agent_type"].capitalize()
                    action = decision["decision"].get("action", "HOLD")
                    quantity = decision["decision"].get("quantity", 0)
                    reason = decision["decision"].get("reason", "无理由")

                    # Format action with color
                    if action == "BUY":
                        action_display = (
                            f'<span class="decision-buy">买入 {quantity} 股</span>'
                        )
                    elif action == "SELL":
                        action_display = (
                            f'<span class="decision-sell">卖出 {quantity} 股</span>'
                        )
                    else:
                        action_display = f'<span class="decision-hold">持有</span>'

                    st.markdown(
                        f"• {agent_type}: {action_display} - {reason}",
                        unsafe_allow_html=True,
                    )

                # Market summary
                st.markdown(
                    f'<strong>📊 市场总结:</strong> 开盘¥{summary["open_price"]:.2f} | 收盘¥{summary["close_price"]:.2f} | 成交{summary["total_volume"]:,}股',
                    unsafe_allow_html=True,
                )
        else:
            st.markdown(
                '<div class="log-time">🕒 等待模拟数据...</div><div class="log-news">请先点击"开始沙盘推演"启动模拟</div>',
                unsafe_allow_html=True,
            )

# Tab 3: 订单流深度热力图
with tab3:
    st.markdown("<h3>🔥 订单流深度热力图</h3>", unsafe_allow_html=True)

    if (
        "simulation_data" not in st.session_state
        or st.session_state["simulation_data"] is None
        or "heatmap_data" not in st.session_state["simulation_data"]
        or not st.session_state["simulation_data"]["heatmap_data"]
    ):
        # Show placeholder heatmap
        st.info("📊 订单流深度热力图（等待模拟数据）")
        st.caption("💡 点击侧边栏的'开始沙盘推演'按钮启动模拟，生成订单簿深度数据")
    else:
        simulation_data = st.session_state["simulation_data"]
        heatmap_data = simulation_data["heatmap_data"]

        if heatmap_data:
            # Convert to DataFrame
            heatmap_df = pd.DataFrame(heatmap_data)

            # Ensure we have the required columns
            if len(heatmap_df) > 0 and all(
                col in heatmap_df.columns for col in ["day", "price", "volume", "type"]
            ):
                # Create the heatmap using Plotly with minimal, safe configuration
                try:
                    # Use px.density_heatmap with only essential parameters
                    fig = px.density_heatmap(
                        heatmap_df,
                        x="day",
                        y="price",
                        z="volume",
                        histfunc="sum",
                        color_continuous_scale="Sunsetdark",
                        template="plotly_dark",
                        title="订单流深度热力图",
                        height=500,
                    )

                    st.plotly_chart(
                        fig, use_container_width=True, config={"displayModeBar": False}
                    )

                    # Add some explanatory text
                    st.markdown(
                        """
                    <div style='background-color: #1e293b; padding: 12px; border-radius: 8px; margin-top: 16px;'>
                        <h4 style='color: #94a3b8; margin: 0 0 8px 0;'>🔍 图表说明</h4>
                        <p style='color: #94a3b8; font-size: 14px; margin: 0; line-height: 1.5;'>
                            • <strong>横轴 (X)</strong>: 交易日（Day 1 到 Day 5）<br>
                            • <strong>纵轴 (Y)</strong>: 价格档位（按 0.5 元聚合）<br>
                            • <strong>颜色深浅 (Z)</strong>: 同一价格档位的挂单总量<br>
                            • <strong>红色区域</strong>: 高密度挂单区（阻力位/支撑位）<br>
                            • <strong>蓝色区域</strong>: 低密度挂单区
                        </p>
                    </div>
                    """,
                        unsafe_allow_html=True,
                    )

                except Exception as e:
                    st.error(f"❌ 渲染热力图时出错: {e}")
                    st.write("原始数据预览:")
                    st.dataframe(heatmap_df.head(10))
            else:
                st.warning("⚠️ 热力图数据格式不正确，缺少必要列")
        else:
            st.warning("⚠️ 暂无订单流深度数据")

# 底部信息 - Apple Dark Mode
st.markdown("<div style='padding: 0 24px;'>", unsafe_allow_html=True)
st.markdown("---")
st.caption(
    "💡 LLMAgentFinance | 多智能体金融交易模拟系统 | Apple 风格 Dark Mode 金融终端"
)
