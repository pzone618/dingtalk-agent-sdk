# 钉钉 FSI 语言学习 Coach

基于钉钉 A1 旗舰版打造的 AI 外语学习助手，以 **FSI(Foreign Service Institute)教学法** 为核心，
通过对话与句型操练(drill)帮助你学习外语。底层是一个可扩展的钉钉 Agent 框架。
![产品使用示例](static/resource/demo2.png)

## 概述

本项目在钉钉上交付一个 FSI 语言学习教练，利用了以下技术：

- **OpenAI Agent SDK** 提供 AI 推理与工具调用能力
- **钉钉流式 API** 实现实时消息处理（文字 / 语音）
- **FSI 教学法** audio-lingual：对话呈现 → 模仿记忆 → 句型操练 → 纠错与发音提示
- **SQLite 持久化** 记住每位学习者的目标语言、水平与学习进度
- 语言无关架构：目标语言按学习者档案配置，教学内容由 LLM 按 FSI 方法实时生成

## 主要特性

- **FSI Coach Agent**：以 FSI 方法授课，按学习者档案动态生成指令与练习
- **多语言**：目标语言由学习者档案决定，prompt 按语言参数化
- **语音学习**：用户语音消息经钉钉 ASR 转文本输入；回复为朗读友好的纯文本，由钉钉 A1 客户端朗读发音
- **学习进度持久化**：SQLAlchemy + SQLite 存储学习者档案与交互记录
- **钉钉流客户端**：健壮的连接重试与健康监控机制
- **可扩展架构**：易于新增 Agent、工具或接入 MCP-Server

## 架构

系统由以下几个关键组件组成：

- **流客户端管理器**(`app/dingtalk/stream_client.py`)：管理与钉钉流式 API 的 WebSocket 连接
- **消息处理器**(`app/dingtalk/callback_handler.py`)：解析消息、构造 `MessageContext`、路由到 Agent
- **Agent 管理器**(`app/agent/agent_manager.py`)：加载学习者档案、运行 FSI Coach、持久化交互
- **FSI Coach Agent**(`app/agent/fsi_coach_agent.py`)：FSI 教学法核心 + 档案/进度工具
- **持久化层**(`app/db/`)：`Learner`(档案/进度) 与 `InteractionLog`(交互记录) 两张表

## 前提条件

- Python 3.10+（推荐使用 [uv](https://docs.astral.sh/uv/) 管理依赖与解释器，uv 可自动安装所需 Python）
- 钉钉 A1 旗舰版 + 开发者账号及相应权限
  - 获取AI 助理的 Client_ID, Client_Secret
    ![client](static/resource/client-info.png)
  - 开通基础接口的调用权限
    ![api2](static/resource/api-member.png)
    ![api1](static/resource/api1.png)
  - 语音学习依赖钉钉 A1 客户端的语音输入(ASR)与朗读(TTS)能力
- LLM调用的 api-key (默认使用百炼的qwen-max 服务， 可配置)

## 安装

1. 克隆仓库：
   ```bash
   git clone git@github.com:darrenyao/dingtalk-agent-client.git
   cd DingtalkAgentClient
   ```

2. 安装依赖（使用 uv，按 `uv.lock` 复现环境）：
   ```bash
   uv sync
   ```
   > 国内网络可指定镜像源：`UV_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple uv sync`

3. 创建包含配置的 `.env` 文件（可参考 `.env.example`）：
   ```
   # 钉钉 API 配置
   DINGTALK_CLIENT_ID=your_client_id
   DINGTALK_CLIENT_SECRET=your_client_secret

   # LLM API 配置
   LLM_API_KEY=your_llm_api_key
   LLM_API_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1  # 或您的自定义端点
   LLM_API_MODEL=qwen-max  # 或您首选的模型

   # FSI Coach 配置
   DATABASE_URL=sqlite:///data/fsi_coach.db   # 学习进度数据库
   FSI_DEFAULT_TARGET_LANGUAGE=                # 留空则由 Coach 引导用户选择
   FSI_NATIVE_LANGUAGE=中文                     # 用于讲解/翻译的母语
   ```


## 运行应用

使用以下命令启动应用：

```bash
uv run python main.py
```

系统将：
1. 初始化数据库（建表，幂等）
2. 连接到钉钉的流式 API
3. 监听传入消息（文字 / 语音）
4. 加载学习者档案，由 FSI Coach 处理消息并持久化本轮交互

## FSI Coach 工作原理

`app/agent/fsi_coach_agent.py` 按 FSI audio-lingual 教学法授课：

1. **建档/引导**：首次对话时若未设目标语言，Coach 会引导用户选择并通过 `set_learner_profile` 工具保存
2. **对话呈现 → 模仿记忆 → 句型操练 → 纠错**：每轮只推进一小步，像真人教练一来一回
3. **进度记录**：每完成一个环节，调用 `record_progress` 记录 FSI 阶段并累加练习轮数
4. **朗读友好**：目标语言例句单独成行、纯文本输出，便于钉钉客户端朗读发音

学习者档案与交互记录存储在 SQLite（`Learner` / `InteractionLog`），因此跨会话记住进度。

## 学习进度数据

- 默认数据库文件位于 `data/fsi_coach.db`（由 `DATABASE_URL` 配置，运行时自动建表）。
- `data/` 目录已在 `.gitignore` 中忽略，不会进入版本库。

## 参考：员工 Agent 示例

仓库保留 `app/agent/employee_agent.py` 作为「集成 MCP-Server + 动态指令」的参考模板，
演示如何创建与钉钉组织 API 集成、使用 MCP-tool 查询员工信息的 Agent。当前默认未启用。

## Docker 部署

您也可以使用 Docker 运行应用：

```bash
docker-compose up -d
```

## 扩展框架

创建新的 Agent：

1. 在 `app/agent` 目录中创建新的 Agent 文件
2. 定义 Agent 的指令和工具
3. 将 Agent 注册到 AgentManager
4. 更新消息处理以将适当的请求路由到您的 Agent

