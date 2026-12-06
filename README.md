# LearnMate：个人知识库与学习助手

面向编程自学场景，支持个人资料问答、学习计划、学习记录和受约束的工具调用。完整应用从第二十五课开始整合，原来的课程练习和学习记录工具保留在原目录。

## 首次运行（Windows，离线演示）

准备 Python 3.13，在项目根目录打开 PowerShell。首次创建环境并安装直接依赖：

```powershell
py -3.13 -m venv .venv313
.\.venv313\Scripts\python.exe -m pip install -r requirements-app.txt
if (-not (Test-Path -LiteralPath .env)) { Copy-Item -LiteralPath .env.example -Destination .env }
```

`.env.example` 默认使用以下组合，不需要 MySQL、BGE 模型缓存或模型密钥。已有 `.env` 时不会被上述命令覆盖；要使用演示模式，请核对这三个设置：

```dotenv
LEARNMATE_MODE=demo
LEARNMATE_STORAGE=json
LEARNMATE_EMBEDDING=hash
```

在项目根目录的两个 PowerShell 终端中分别启动 API 和界面：

```powershell
# 终端一
powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1 api
```

```powershell
# 终端二
powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1 ui
```

打开 http://127.0.0.1:8501，在“知识库”页上传 `examples/documents` 中的示例资料，也可以使用下方的命令行导入命令。空白文件被拒绝属于预期行为。

演示问答展示检索原文，计划使用模板，任务助手使用规则路由；hash 向量只用于检查流程，不代表 BGE 的语义检索效果。

## 已配置本机环境的一键启动

双击项目根目录的 `启动LearnMate.cmd`。它会按需启动项目专用 MySQL（3307）、API（8000）和界面（8501），后台窗口隐藏，日志保存在 `.local/`。

- 界面：http://127.0.0.1:8501
- 接口文档：http://127.0.0.1:8000/docs
- 健康检查：http://127.0.0.1:8000/health

也可以从项目根目录，在三个终端分别执行：

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1 mysql
powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1 api
powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1 ui
```

每条命令各占一个终端。本机专用 MySQL 使用 `data/mysql-dev`，没有修改原有的 MySQL 系统服务或数据库。MySQL 启动路径针对当前电脑配置；换电脑时不能直接依赖这个数据目录和安装路径。可以自行准备 MySQL 和专用账号，再在 `.env` 中配置 `DATABASE_URL`；API 和界面可独立启动。

## 当前模式与真实调用

`demo/live` 控制生成模型是否真正调用；`LEARNMATE_STORAGE` 控制业务存储；`LEARNMATE_EMBEDDING` 控制向量模型。这三个设置分开管理。

本机配置保存在已忽略的 `.env`。验收环境使用专用 MySQL 账号、本地 BGE、Chroma 和 DeepSeek；已保存的真实调用结果见 `artifacts/live_acceptance.json`。密钥由使用者在本机配置，不写入代码或 Git。新克隆的仓库不包含原电脑的数据库、账号凭据或模型缓存。

切换 `LEARNMATE_MODE=demo` 可禁用生成 API：问答展示检索原文，学习计划使用演示模板，任务助手使用规则路由。这与真实模型模式明确区分。

需要真实生成时，在本机 `.env` 中设置：

```dotenv
LEARNMATE_MODE=live
LEARNMATE_STORAGE=mysql
LEARNMATE_EMBEDDING=bge
DEEPSEEK_API_KEY=在本机填写自己的密钥
```

还需将 `DATABASE_URL` 配置为可连接的专用 MySQL 地址，并提前准备 `BAAI/bge-small-zh-v1.5` 的本地缓存；模型版本由 `learnmate/config.py` 中的 `REVISION` 固定。代码使用 `local_files_only=True`，不会在首次请求时自动下载缺失模型。准备完成后重启 API。

真实调用会产生服务商费用，并将必要的检索片段和对话历史发送到模型服务。密钥不需要发送到聊天里。真实模型验收记录在 `artifacts/live_acceptance.json`，模拟异常路径在自动化测试中覆盖。

另一个电脑可以复制 `.env.example` 到 `.env` 配置自己的数据库。没有 MySQL 或模型缓存时，可设置 demo + json + hash 运行纯离线版本；hash 是演示特征，不具备 BGE 的语义能力。

## 功能

- 资料：TXT、Markdown、文本型 PDF 上传、来源及页码保留、处理状态、失败重试、更新清理旧片段、删除索引。
- 检索：本地 BGE、Chroma 持久化、余弦距离、BM25+ 字符及英文标识符分词、RRF 融合、来源过滤与上下文预算。
- 问答：引用列表、无证据提示、问题澄清、多轮历史；网络失败不保存半轮对话。
- 学习：计划草案、总时长校验、确认后保存、记录查询与统计、幂等请求。
- Agent：工具白名单、JSON Schema 参数、最多四轮/八次工具、重复调用保护、写操作待确认与取消。
- 工程：MySQL 事务和连接池、结构化输入、错误处理、请求耗时、模型用量、测试与 Compose 配置。

这是个人单空间应用，访问令牌不是多用户账号系统。默认只监听本机，后端使用一个 worker，文档索引更新由同进程锁协调。没有实现多租户权限、扫描 PDF 的 OCR、任意代码执行或分布式任务队列。

## 常用命令

```powershell
# 导入现有示例资料（空白文件会记录失败，不会伪装成功）
.\.venv313\Scripts\python.exe -m learnmate.cli seed

# 检索不调用生成 API
.\.venv313\Scripts\python.exe -m learnmate.cli search "函数没有显式返回值时返回什么？"

# 检查配置，只显示密钥是否存在，不显示内容
.\.venv313\Scripts\python.exe -m learnmate.cli check

# 固定的 36 题检索评测，报告按向量后端写入 retrieval_bge.json 或 retrieval_hash.json
.\.venv313\Scripts\python.exe -m learnmate.cli evaluate

# 测试入口；读取专用 *_test 库配置，未配置时跳过 MySQL 集成用例
# 报告写入 artifacts/tests.xml
.\.venv313\Scripts\python.exe -m scripts.verify

# 本机端到端验收（只接受 demo，避免意外模型费用）
.\.venv313\Scripts\python.exe -m scripts.acceptance
```

这些命令可能更新 `artifacts` 中的报告。该目录已提交的文件是历史验收快照；提交新报告时应同时说明运行日期、模式及未执行项，不能混用不同环境的结果。

Windows 受限执行环境可能阻止 asyncio 创建本机套接字；若遇到这一情况，可在普通 PowerShell 终端重试。

## 评测边界

评测集为小型自建开发集，按来源标注，报告中的 source Recall@3 / MRR@3 不等于片段级召回率或回答准确率。无答案问题也会统计误召回；自动引用编号合法不代表事实正确。人工审查未完成的条目标记为 null。

基线检索存在无答案误召回，不能仅凭高来源召回率宣称系统已解决幻觉。正式问答仍需检查证据是否支持结论，重要知识点应回看原文。开发集上的参数选择也不能作为独立测试集成绩。

## 结构与学习资料

`learnmate/` 是完整应用；`ai_app/` 是课程实验；`tests/` 是回归和集成测试；`evals/` 是固定评测题；`scripts/` 是启动与验收工具；`sql/` 是数据库查询练习；`artifacts/` 保存实际验证结果。

后续课程与实现对应关系见 [课程对应表](docs/lessons25-40.md)；其余说明见 [架构与恢复](docs/architecture.md)、[代码阅读指南](docs/code-guide.md)、[历史验收记录](docs/verification.md) 和 [项目经历参考](docs/resume.md)。

## Docker Compose

准备 Docker 后，按照 `.env.example` 设置 `MYSQL_ROOT_PASSWORD`、`MYSQL_PASSWORD` 和 `DOCKER_DATABASE_URL`。容器数据库主机名是 `mysql`，不能沿用本机的 `127.0.0.1:3307` 连接串；密码含特殊字符时连接串中需要 URL 编码。

```powershell
docker compose up --build -d
docker compose logs -f api
docker compose exec api python -m learnmate.cli seed
```

数据库使用命名卷；应用数据及模型缓存使用挂载目录。不要执行 `docker compose down -v`，除非明确需要删除数据库卷。现有配置已做静态检查；当前环境未找到 Docker 命令，尚未执行镜像构建和容器启动验证。

## 原有 Python 学习记录工具

### 当前内容

- lessons: Python基础练习。
- study_tracker: 学习记录管理工具

### 学习记录工具

支持学习记录录入、时长统计、JSON文件保存和数据校验

### 运行方式

在项目根目录执行： python study_tracker/main.py

首次运行时，如果记录文件不存在，程序从空列表开始。
添加记录后，程序会自动创建记录文件。

### 数据文件说明

个人学习记录不加入Git版本管理。
需要保留这些记录时，应单独备份JSON文件。

### 开发环境

使用 python 3.13。

创建虚拟环境：

```powershell
py -3.13 -m venv .venv313
```
安装依赖：

```powershell
.\.venv313\Scripts\python.exe -m pip install -r requirements.txt
```

运行学习记录工具：

```powershell
.\.venv313\Scripts\python.exe study_tracker/main.py
```
