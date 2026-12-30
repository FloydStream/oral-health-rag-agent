# 智能口腔健康咨询助手

本科课程设计，项目成员刘彦希。采用 Streamlit、RAG 和 Python 工具调用，按六天计划开发。

## 当前阶段

第一天基础页面和模型 API 接入。知识库、Agent 和 Docker 将在对应阶段实现。当前页面仅用于连接测试，不提供医疗诊断。

## 本地运行

在项目目录执行 PowerShell 命令。

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
~~~

编辑 .env，填写模型服务提供的 LLM_API_KEY、LLM_BASE_URL 和 LLM_MODEL。API 地址使用兼容聊天补全接口的基础地址。密钥不要提交到 Git。

~~~powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
.\.venv\Scripts\python.exe -m pytest -q
~~~

浏览器默认访问 http://localhost:8501 。没有有效配置时页面会提示，无法验证真实模型调用。

## 文档

- [需求说明书](docs/需求说明书.docx)
- [设计说明书](docs/设计说明书.docx)
- [项目计划](docs/项目计划.xlsx)

