# 智能口腔健康咨询助手

项目成员：刘彦希。面向本科课程演示的口腔健康科普与就医指引应用。

## 功能

- 36 篇公开资料的中文摘要及来源链接，108 条关联 FAQ
- 本地 TF-IDF / LSA 文本向量模型，ChromaDB 向量检索
- 知识问答、症状咨询、日常护理、洁牙和正畸模拟预约
- Python 工具路由，配置兼容模型后使用 Function Calling
- 安全关键词规则、来源展示、会话记录及工具调用状态

本项目仅用于健康科普与就医指引，不提供诊断、处方或真实挂号。关键词规则可能漏判复杂情况。

## 本地运行

~~~powershell
Set-Location E:\CodexProjects\oral-health-rag-agent
New-Item -ItemType Directory -Force .tmp | Out-Null
$env:TEMP = (Resolve-Path .tmp).Path
$env:TMP = $env:TEMP
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-cache-dir -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe build_kb.py
.\.venv\Scripts\python.exe -m streamlit run app.py
~~~

在 .env 中配置 LLM_API_KEY、LLM_BASE_URL、LLM_MODEL。基础地址应支持 /chat/completions。密钥不提交到仓库。配置模型后，问题及必要证据会发送至所选模型服务。未配置时使用明确标注的离线资料摘要。

## 知识库

data/sources.json 保存资料名称、机构、链接、章节及中文摘要。data/documents 保存用于解析的文本。摘要不代表原文全文。build_kb.py 清洗去重、切分并训练本地 LSA 模型，向量和来源保存在 index。安装 ChromaDB 时使用 Chroma，否则使用 SQLite 向量存储。更新资料后重新建库。

## Docker

~~~powershell
docker compose up -d --build
~~~

访问 http://localhost:8501 。容器首次启动构建索引。若需避免占用 C 盘，请先在 Docker Desktop 设置中将镜像存储位置配置到 E 盘，再构建镜像。

## 测试与评估

~~~powershell
python build_kb.py
python -m unittest discover -s tests -v
python evaluate.py
~~~

evaluate.py 使用 tests/cases.json 中的 30 条问题统计 Hit@5，并生成 evaluation_report.json。当前本地 SQLite 向量检索实测 27/30，90.0%。此结果来自自建测试集。回答可用率仍需人工审核，真实模型调用需有效 API 配置。

## 项目结构

- app.py：Streamlit 页面和模拟预约
- agent.py、tools.py：意图识别和工具调用
- rag.py、build_kb.py：文本向量化、索引与检索
- safety.py、answer.py：安全规则和回答校验
- llm.py：模型 API 与 Function Calling
- data/：资料、来源和 FAQ
- tests/：测试与评估问题
- docs/：需求说明书、设计说明书和项目计划


## 演示与验收

参见 [验收与演示指南](docs/验收与演示指南.md)，其中包含三类演示场景和回答可用率人工评审方法。

用户验收事项见 [用户验收清单](docs/用户验收清单.md)。

## 日志与原始资料

运行日志保存在 logs/app.log，自动轮转，不记录用户原文或密钥。执行 python demo_log.py 可用虚构问题生成真实调用日志。示例见 docs/运行日志示例.log。

[官方原始资料索引](data/originals/README.md) 包含 4 份 PDF 和 1 个政策转载页面。其他资料保留原始链接和中文摘要。
