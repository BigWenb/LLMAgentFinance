# 📈 LLMAgentFinance - 基于大语言模型与多智能体的证券市场模拟系统

> **一个前沿的金融AI研究平台，融合LLM决策、真实市场数据与可视化监控**

本项目是一个高度专业化的证券市场模拟系统，采用先进的多智能体系统（MAS）架构，结合大语言模型（Qwen）进行智能投资决策，接入真实股票市场数据，并提供Apple风格的Dark Mode可视化监控大屏。系统完整实现了从数据获取、智能体决策、订单撮合到结果可视化的全链条金融模拟。

---

## ✨ 核心特性

- **🧠 大语言模型驱动决策**  
  集成阿里云Qwen大模型API，为不同类型的投资者（散户、机构、价值、激进型）提供差异化、专业化、符合角色设定的投资决策，严格遵循JSON格式输出规范。

- **📊 真实金融数据接入**  
  通过`yfinance`实时获取苹果公司（AAPL）等股票的真实历史价格数据，自动生成符合市场逻辑的财经新闻流，确保模拟环境的真实性与可靠性。

- **⚡ 限价订单簿撮合引擎**  
  实现完整的双向订单簿（Order Book）系统，支持买卖单匹配、价格发现、流动性提供（做市商），并生成详细的交易日志与市场总结。

- **🖥️ 动态可视化大屏**  
  基于Streamlit构建Apple风格Dark Mode金融终端，包含实时价格走势图、智能体多空情绪雷达图、资产排行榜、交易日志流和订单流深度热力图五大核心视图。

- **🔄 智能记忆闭环机制**  
  实现"昨日行情→今日决策→今日执行→明日记忆"的完整闭环，每个智能体自动学习并记忆历史市场表现，提升长期决策质量。

---

## 🏗️ 系统架构

本项目采用标准的MVC三层架构设计，各层职责清晰，模块化程度高：

```
e:\pyProgramma\LLMAgentFinance/
├── .env                    # API密钥配置文件
├── simulation.py           # 主模拟循环入口（The World Loop）
├── core/                   # 核心业务逻辑层
│   ├── __init__.py
│   ├── agents.py           # 多智能体框架：BaseAgent + Retail/Institutional/Value/Aggressive/MarketMaker
│   └── engine.py           # 订单簿引擎：OrderBook + Order + 撮合算法
├── services/               # 服务层
│   ├── __init__.py
│   └── data_loader.py      # 数据服务：yfinance接口 + 新闻生成 + 模拟数据fallback
└── web/                    # 表示层（前端）
    ├── __init__.py
    └── app.py              # Streamlit可视化监控大屏（Apple Dark Mode）
```

- **`core/` 层**：负责核心业务逻辑，包括智能体行为建模、订单簿管理、撮合引擎实现，是整个系统的"大脑"。
- **`services/` 层**：提供外部服务集成，主要处理真实市场数据获取、财经新闻生成、异常情况下的模拟数据fallback机制。
- **`web/` 层**：用户交互界面，基于Streamlit构建高端金融终端，提供实时数据可视化、交互式控制面板和专业级监控视图。

---

## ⚙️ 环境配置与安装

### 1. 克隆项目

```bash
git clone https://github.com/your-username/LLMAgentFinance.git
cd LLMAgentFinance
```

### 2. 配置API密钥

创建 `.env` 文件并配置Qwen大模型API Key：

```bash
echo "QWEN_API_KEY=your_actual_api_key_here" > .env
```

> 🔑 **获取API Key**：访问 [阿里云DashScope](https://dashscope.console.aliyun.com/) 获取免费Qwen API Key（每日有额度限制）

### 3. 安装依赖库

```bash
pip install yfinance streamlit plotly pandas numpy openai python-dotenv
```

> 💡 **推荐使用虚拟环境**：
>
> ```bash
> python -m venv venv
> venv\Scripts\activate  # Windows
> pip install -r requirements.txt
> ```

---

## ▶️ 启动指南

### 启动Streamlit前端监控大屏

```bash
streamlit run web/app.py
```

> 🌐 **访问地址**：打开浏览器访问 `http://localhost:8501`  
> 🚀 **开始模拟**：点击侧边栏的 **"🚀 开始沙盘推演"** 按钮，系统将自动运行5个交易日的深度模拟，并实时展示所有可视化图表。

### 运行命令行模拟（可选）

```bash
python simulation.py
```

---

## 📚 项目亮点

- **学术严谨性**：严格遵循金融学理论，实现真实的订单簿机制、市场微观结构模拟
- **工程专业性**：采用标准MVC架构，代码模块化、可测试、可扩展性强
- **AI前沿性**：将大语言模型深度融入金融决策流程，而非简单调用
- **用户体验**：Apple风格Dark Mode设计，专业金融终端视觉体验
- **鲁棒性保障**：完善的错误处理、数据fallback机制、JSON解析容错策略

> ✨ **本项目完美适合作为计算机科学、人工智能、金融科技方向的优秀毕业设计或研究原型**

---

_© 2026 LLMAgentFinance | 基于大语言模型与多智能体的证券市场模拟系统_
