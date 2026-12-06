# 本机验收记录

历史验收日期：2026-11-30。以下数据均来自 artifacts 原始报告，不代表每次后续运行都重新完成了这些验收。未配置专用测试数据库时，MySQL 集成用例会跳过；此时应分别报告通过数与跳过数。

- 自动化测试：48 项；失败 0；错误 0；跳过 0。
- MySQL：独立 3307 实例，包含事务回滚和并发确认测试。
- 真实 DeepSeek 验收：passed；资料问答、结构化计划与只读统计工具。
- 界面：API 与 Streamlit 健康检查通过，六个业务页签完成 AppTest 渲染检查。
- 第二十五课练习：导入 9 条，另一进程只读仍为 9 条；PDF 片段 2 条且页码保留。
- 依赖：pip check 通过。Docker 镜像构建与容器启动未验证；后续静态配置检查不能替代实际构建运行。

## 检索开发集

版本：learnmate-retrieval-v1.1；题数：36。
真实本地 BGE，按来源标注；冷启动独立计时。

| 方法 | 来源 Recall@3 | 来源 MRR@3 | 无答案误召回率 |
| --- | --- | --- | --- |
| vector | 1.000 | 0.929 | 0.875 |
| keyword | 1.000 | 0.946 | 0.750 |
| hybrid | 1.000 | 0.911 | 1.000 |

这是少量资料上的自建开发集。高来源召回不等于回答准确，混合检索在本次结果中未体现全面优势；无答案误召回仍明显，不能宣称已经解决幻觉。人工未审查项仍是 null。

## 原始文件

- artifacts/tests.xml
- artifacts/acceptance.json
- artifacts/live_acceptance.json
- artifacts/retrieval_bge.json
- artifacts/ui_smoke.json

真实模型验收中的计划草案保留为待确认，没有自动执行计划保存或其他模型提出的写入。
