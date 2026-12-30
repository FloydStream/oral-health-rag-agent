# 智能口腔健康咨询助手设计说明书

版本 v1.0 · 六天课程设计

## 1. 技术选型

| 技术 | 用途 |
|---|---|
| Python | 实现业务函数与安全规则 |
| Streamlit | 单页聊天、引用卡片和预约控件 |
| NumPy / TF-IDF / LSA | 本地训练文本向量，无需下载大型模型，降低课程部署成本 |
| ChromaDB | 本地持久化向量索引和相似度检索 |
| OpenAI 兼容 API | 生成回答，支持时使用 Function Calling |
| unittest | 使用 Python 标准库测试规则、检索和核心流程 |
| Docker Compose | 单容器部署，挂载 index 索引目录 |

不引入微服务、独立后端框架、登录系统或真实预约接口。依赖版本在环境验证后固定。

## 2. 架构

~~~mermaid
flowchart TD
    U[用户] --> UI[Streamlit 页面]
    UI --> S[输入安全规则]
    S -->|风险提示| UI
    S --> A[Agent 意图与工具路由]
    A --> T[症状 / 预约 / 护理工具]
    A --> R[知识检索工具]
    T --> R
    R --> C[ChromaDB]
    C --> R
    R --> L[大模型 API]
    T --> L
    L --> V[输出与引用检查]
    V --> UI
    T --> P[会话内模拟预约]
    P --> UI
~~~

## 3. 目录与职责

~~~text
oral-health-rag-agent/
  app.py                 页面与会话状态
  agent.py               意图识别、调用与执行记录
  tools.py               三个业务工具及检索工具入口
  rag.py                 向量查询、阈值过滤、来源整理
  safety.py              输入和输出安全规则
  llm.py                 模型 API 与工具选择
  answer.py              生成回答、引用和输出安全检查
  build_kb.py            文档清洗、切分、向量化、建库
  data/documents/        公开资料文本
  data/sources.json      文档来源和章节
  data/faq.json          关联来源的 FAQ 数据
  index/                 本地向量索引与 LSA 模型
  tests/                 测试与测试问答集
  docs/                  项目说明文档
  requirements.txt       Python 依赖
  .env.example           配置示例
  .gitignore             排除密钥和运行数据
  .dockerignore          排除无关构建文件
  Dockerfile             应用镜像
  docker-compose.yml     启动及挂载配置
  README.md              使用与部署说明
~~~

## 4. 知识库与 RAG

资料统一整理为 TXT 或 Markdown，保留原始链接、发布机构、标题和章节。按整理后的摘要去重，优先按章节切分，长文本按句合并为约 300 字片段。建库与查询使用同一 Embedding 模型。初始 Top-K 为 5，阈值通过开发集调整。

Chroma 使用余弦距离时，将距离转换为 1 减距离的相似度。每个片段记录文档编号、标题、章节、网址和片段编号。检索过滤后，将问题和证据交给模型。回答中的引用编号须存在于检索结果，来源卡片由程序读取元数据。没有足够相关证据时提示依据不足。

## 5. Agent 与工具

简单意图识别覆盖知识问答、症状、预约、护理和闲聊或越界。若模型支持 Function Calling，注册允许调用的函数及参数，校验后执行，并限制调用次数。规则路由用于基础识别和 API 失败时回退。安全规则优先执行。

| 函数 | 输入 | 输出 |
|---|---|---|
| search_knowledge | 问题、Top-K | 片段、来源、相似度或依据不足 |
| symptom_guidance | 症状描述 | 症状信息、就医提示、证据 |
| appointment_guidance | 项目、日期、时段、确认状态 | 缺失字段或演示预约结果 |
| oral_care | 护理问题 | 相关护理证据 |

预约缺少信息时使用 Streamlit 控件收集，确认后写入 session_state。日期不得早于当天。每次实际工具调用记录名称和状态供页面展示。

## 6. 请求流程

~~~mermaid
sequenceDiagram
    actor U as 用户
    participant A as 页面与Agent
    participant S as 安全规则
    participant R as 检索工具
    participant L as 模型
    U->>A: 提问
    A->>S: 检查输入
    alt 高风险或越界
        S-->>A: 安全提示
    else 普通咨询
        A->>R: 选择工具并检索
        R-->>A: 相关片段和来源
        alt 证据充分
            A->>L: 问题和证据
            L-->>A: 回答草稿
            A->>S: 检查输出与引用
        else 证据不足
            A->>A: 返回依据不足提示
        end
    end
    A-->>U: 回答与实际调用记录
~~~

## 7. 安全与配置

严重牙痛、外伤出血、肿胀伴发热等由关键词和条件规则分流。处理常见否定表达，存在呼吸或吞咽困难时优先急诊提示。诊断、拔牙和长期自行用药请求返回安全模板。输出检查拦截确定性诊断、处方和虚构引用。规则无法覆盖所有情况，演示系统不用于临床决策。

API 地址、模型名和密钥从 .env 或环境变量读取。密钥不提交。模型不可用时提示服务异常，保留安全提示和模拟预约功能。日志仅记录必要的意图、工具名、片段编号和状态。

## 8. 部署与测试

单容器运行 Streamlit，挂载 index 数据目录。首次启动自动训练本地向量模型并建立索引，API 可通过环境变量配置。通过页面访问验证启动。Docker Desktop 镜像存储位置由其自身配置决定。

测试覆盖安全规则正反例、检索及来源、多轮预约、无证据返回和三个核心场景。使用独立测试问题统计 Hit@5，人工检查回答是否相关、有依据且安全。严重安全错误单独判为不通过。

