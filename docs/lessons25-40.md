# 后续课程的实现与验收

后续内容按实际项目模块实现，避免每课复制一套不能协作的代码。关键语法和业务边界在源代码中有注释，下面说明对应位置与验证方法。

| 课程 | 已实现内容 | 主要代码 | 如何查看或验证 |
| --- | --- | --- | --- |
| 25 Chroma | 补完未完成练习，修复输入文件名；应用中支持持久化、配置隔离和来源过滤 | ai_app/lesson25_chroma_store.py、learnmate/knowledge.py | 练习先导入，再 --check-only；应用重启后检索 |
| 26 RAG | 问题向量、Top-K、上下文预算、资料引用与多轮问答 | knowledge.py、service.py | /search、/chat；查看 citations |
| 27 证据边界 | 无结果提示、模糊提问澄清、冲突与外部指令边界提示词、引用编号检查 | service.py | 空知识库和无效引用回归测试；事实支持仍需人工核验 |
| 28 混合检索 | BM25+、中英文本特征、RRF、来源筛选、去重 | knowledge.py | /search 的 vector / keyword / hybrid |
| 29 评测 | 固定 36 题、来源 Recall@3 / MRR@3、无答案误召回、人工审查字段 | evals/、cli.py | python -m learnmate.cli evaluate |
| 30 FastAPI | 生命周期、上传、会话、学习业务、工具接口、错误响应 | api.py | /docs；TestClient 接口测试 |
| 31 界面 | 资料问答、知识库、计划、记录、任务、确认六个页面 | ui.py | http://127.0.0.1:8501 |
| 32 MySQL | 六张业务表、Session 事务、连接池、聚合/连接/索引练习、隔离测试库 | storage.py、sql/lesson32_queries.sql | 专用 MySQL 集成测试；/statistics |
| 33 一致性 | indexing/ready/failed/deleting、旧片段清理、失败重试、启动恢复 | service.py | 更新/删除/中断恢复测试 |
| 34 工具注册 | JSON Schema、白名单、服务端参数验证 | agent.py、schemas.py | tool_schemas()；未知工具拒绝测试 |
| 35 Agent | 真实接口工具消息循环、工具结果回传、最大步数 | agent.py | 已实际验证只读统计；循环上限和写入路径使用模拟回归测试 |
| 36 执行约束 | 待确认、取消、幂等写入、行锁、防重复调用 | service.py、storage.py | 并发确认测试，不会重复新增记录 |
| 37 测试 | 原课程测试保留，新增存储/接口/检索/网络/Agent/MySQL 回归 | tests/ | python -m scripts.verify |
| 38 性能 | 客户端复用、并发上限、有限重试、上下文限制、请求耗时、冷启动单列 | llm.py、api.py、cli.py | 报告耗时字段；没有虚构优化百分比 |
| 39 部署 | 本地一键启动、独立 MySQL、环境示例、Dockerfile、Compose、持久化卷 | scripts/、compose.yaml | 本机应用实际验收；Docker 需安装后验证 |
| 40 交付 | README、架构、演示步骤、评测结果及简历措辞 | README、docs/、artifacts/ | 按演示流程实际操作并查看原始报告 |

## 推荐回看顺序

1. 先用界面体验完整流程。
2. 阅读 schemas.py，理解输入与业务约束。
3. 阅读 knowledge.py，沿 parse → replace_document → search → make_context 理解 RAG 前半段。
4. 阅读 service.py 的 chat、plan、confirm，理解业务编排。
5. 阅读 agent.py，理解模型提出调用与服务端实际执行的边界。
6. 阅读 storage.py，对照 MySQL 事务测试看提交、回滚和行锁。

## 五分钟演示

1. 启动 MySQL、API 和界面；健康检查应展示实际存储与向量配置。
2. 导入示例资料；blank.txt 应失败，不能把失败数量写成零。
3. 提问“函数没有显式返回值时返回什么”，展开引用查看来源。
4. 切换来源或检索策略，观察检索候选；演示输出不等于模型生成。
5. 生成 90 分钟计划，在待确认页检查再保存。
6. 输入“记录学习 Python函数 30 分钟”，确认前统计不增加；确认后增加一次。
7. 再次确认同一个动作，记录不会重复增加。
8. 上传同名修改资料，检查旧片段已清理；删除后不再被检索。

## 简历措辞的边界

当前可以描述真实完成的架构和技术实现；不能写“准确率 99%”“延迟降低 80%”或“有效提升学习成绩”等未验证结论。

示例：基于 Python/FastAPI、BGE、Chroma、MySQL 构建个人学习知识库应用；通过 BM25+ 与向量排名融合组织检索证据，保留文件和页码引用；使用 Pydantic、工具白名单、事务和幂等确认约束智能体写入，并建立接口、异常及数据库集成测试。项目角色应按本人实际参与情况填写。

真实 DeepSeek 问答、计划和统计工具调用已有验收记录，但这几次成功调用不是回答准确率证明。Docker 尚未实际构建，验证后才能表述为经过验证的容器化部署。
