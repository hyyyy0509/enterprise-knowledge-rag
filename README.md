# 企业知识库 RAG 问答系统

面向应届生学习与作品集的完整 RAG 项目。用户可以上传 PDF、TXT 或 Markdown 企业资料，系统会进行文本切分、向量化和相似度检索，再让大模型严格根据检索资料生成带来源的回答。

## 项目亮点

- 使用 LangChain 完成文档加载、递归文本切分和 RAG 流程组织。
- 使用 Chroma 持久化文本向量，支持 Top-K 语义检索。
- 使用 OpenAI 兼容接口，可接入 OpenAI 或其他兼容平台。
- 使用 FastAPI 提供文档上传、文档列表、健康检查和问答接口。
- 使用 SQLAlchemy 保存文档元数据和问答记录，默认 SQLite，可切换 MySQL。
- 回答中返回原文片段和文件名，便于追溯与检查幻觉。
- 通过依赖替换实现不调用真实模型的 API 自动化测试。
- 提供简单网页、Dockerfile 和示例企业手册，方便演示。

## 系统流程

```text
上传文档
   ↓
PDF/TXT/MD 加载
   ↓
RecursiveCharacterTextSplitter 切分
   ↓
Embedding 模型生成向量
   ↓
Chroma 保存文本、向量和元数据
   ↓
用户问题 → 问题向量 → Top-K 相似片段
   ↓
Prompt 拼接参考资料 → Chat Model 生成回答
   ↓
返回答案 + 来源片段，并将问答记录写入数据库
```

## 目录结构

```text
app/
├── main.py                 # FastAPI 路由和应用入口
├── config.py               # 环境变量配置
├── database.py             # SQLAlchemy 连接与会话
├── models.py               # 文档、聊天记录数据表
├── schemas.py              # API 请求和响应结构
├── rag/
│   ├── document_loader.py  # PDF/TXT/MD 加载
│   ├── prompts.py          # 防幻觉提示词
│   └── service.py          # 切分、入库、检索、生成
└── static/                  # 演示网页
tests/                      # 文档加载和 API 测试
sample_docs/                # 可直接上传的演示资料
```

## 第一次运行

### 1. 创建虚拟环境

Windows PowerShell：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. 安装依赖

```powershell
python -m pip install -r requirements.txt
```

### 3. 配置模型

```powershell
Copy-Item .env.example .env
```

打开 `.env`，填写新生成的百炼 API Key。项目默认使用中国大陆公共访问地址、`qwen-plus` 对话模型和 `text-embedding-v4` 向量模型。不要把 `.env` 提交到 GitHub，也不要把密钥发送到聊天、截图或提交记录中。

```env
LLM_API_KEY=在这里填写新生成的百炼API-Key
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_MODEL=qwen-plus
EMBEDDING_MODEL=text-embedding-v4
```

如果你的百炼控制台要求使用业务空间专属地址，请把 `LLM_BASE_URL` 换成控制台展示的地址。API Key 与地域必须对应。

### 4. 启动服务

```powershell
uvicorn app.main:app --reload
```

浏览器访问：

- 演示页面：<http://127.0.0.1:8000>
- API 文档：<http://127.0.0.1:8000/docs>

上传 `sample_docs/employee_handbook.md`，可提问：

- 员工工作满一年有几天年假？
- 连续请三天年假需要提前多久？
- 超过多少钱的报销需要部门负责人审批？
- 公司有没有提供免费住房？（资料没有答案，应当拒答）

## 运行测试

```powershell
pytest
```

测试使用假的 RAG 服务，不消耗模型额度。它验证了文件类型限制、上传流程、问答返回来源以及没有知识库时的错误处理。

## 切换到 MySQL

先创建数据库：

```sql
CREATE DATABASE enterprise_rag CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

然后修改 `.env`：

```env
DATABASE_URL=mysql+pymysql://用户名:密码@127.0.0.1:3306/enterprise_rag?charset=utf8mb4
```

项目启动时 SQLAlchemy 会自动创建数据表。向量仍保存在 Chroma 中：MySQL 擅长结构化记录，Chroma 负责语义相似度检索，二者职责不同。

## 面试时如何介绍

### 为什么使用 RAG？

通用大模型不了解企业私有资料，而且直接微调成本较高。RAG 在提问时检索相关资料并放入上下文，不需要重新训练模型，知识更新也更方便。

### 为什么要切分文档？

整篇文档可能超过模型上下文，而且整篇向量会丢失局部语义。项目使用递归字符切分器，优先按段落、换行和中文标点切分，并保留少量重叠，避免关键信息在边界处断开。

### `chunk_size=500`、`overlap=80` 是怎么来的？

它们是适合演示资料的初始经验值，不应声称是最优值。更完整的做法是建立评测集，对不同参数下的 Recall@K、答案正确率、延迟和成本进行比较后再选择。

### 如何降低幻觉？

项目通过限定系统提示词、只提供检索上下文、资料不足时要求拒答、返回引用片段等方式降低幻觉。进一步可增加相似度阈值、Reranker和自动化评测。

### 为什么同时使用数据库和向量库？

SQLite/MySQL 保存文档状态、用户和聊天记录等结构化数据；Chroma 保存文本向量并完成相似度搜索。关系型数据库和向量库解决的问题不同。

### 为什么测试时不用真实模型？

真实模型调用存在费用、网络和结果不稳定问题。测试通过 FastAPI 依赖替换注入假的 RAG 服务，使测试快速、可重复，同时检查接口和数据库逻辑。

## 简历描述参考

- 基于 Python、LangChain、FastAPI 与 Chroma 开发企业知识库 RAG 问答系统，实现 PDF/TXT/Markdown 文档加载、递归切分、向量检索和带引用回答。
- 使用 SQLAlchemy 管理文档元数据与会话记录，支持 SQLite/MySQL 配置切换；设计文件校验、异常处理和无知识库时的安全提示。
- 通过依赖注入模拟模型与向量服务，编写文档加载、上传问答和异常场景自动化测试，并使用 Docker 完成容器化部署。

只有在实际完成评测后，才应在简历中增加准确率、Recall@K、延迟等数字。

## 下一步可迭代功能

1. 建立 30–50 条问答评测集并计算 Recall@K。
2. 增加相似度阈值，让低相关问题直接拒答。
3. 增加 BM25 与向量混合检索。
4. 接入 Reranker，比较优化前后的结果。
5. 增加文档删除、用户登录和知识库权限隔离。
