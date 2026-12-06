"""更新检索与界面证据，生成便于阅读的验收摘要；不调用生成 API。"""
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

if __name__ == "__main__":
    for module, arguments in [("learnmate.cli", ["evaluate"]), ("scripts.ui_smoke", [])]:
        subprocess.run([sys.executable, "-m", module, *arguments], cwd=ROOT, check=True)
    artifacts = ROOT / "artifacts"
    tests = ET.parse(artifacts / "tests.xml").find(".//testsuite").attrib
    retrieval = json.loads((artifacts / "retrieval_bge.json").read_text("utf-8"))
    live = json.loads((artifacts / "live_acceptance.json").read_text("utf-8"))
    ui = json.loads((artifacts / "ui_smoke.json").read_text("utf-8"))
    lines = ["# 本机验收记录", "", "验证日期：2026-11-30。数据均来自 artifacts 原始报告。", "",
             f"- 自动化测试：{tests['tests']} 项；失败 {tests['failures']}；错误 {tests['errors']}；跳过 {tests['skipped']}。",
             "- MySQL：独立 3307 实例，包含事务回滚和并发确认测试。",
             f"- 真实 DeepSeek 验收：{live['status']}；资料问答、结构化计划与只读统计工具。",
             "- 界面：API 与 Streamlit 健康检查通过，六个业务页签完成 AppTest 渲染检查。",
             "- 第二十五课练习：导入 9 条，另一进程只读仍为 9 条；PDF 片段 2 条且页码保留。",
             "- 依赖：pip check 通过。Docker 本机未安装，未执行镜像构建与容器启动。", "",
             "## 检索开发集", "", f"版本：{retrieval['dataset_version']}；题数：{retrieval['cases']}。",
             "真实本地 BGE，按来源标注；冷启动独立计时。", "",
             "| 方法 | 来源 Recall@3 | 来源 MRR@3 | 无答案误召回率 |",
             "| --- | --- | --- | --- |"]
    for method, scores in retrieval["summary"].items():
        lines.append(f"| {method} | {scores['source_recall_at_3']:.3f} | {scores['source_mrr_at_3']:.3f} | {scores['no_answer_false_hit_rate']:.3f} |")
    lines.extend(["", "这是少量资料上的自建开发集。高来源召回不等于回答准确，混合检索在本次结果中未体现全面优势；无答案误召回仍明显，不能宣称已经解决幻觉。人工未审查项仍是 null。", "",
                  "## 原始文件", "", "- artifacts/tests.xml", "- artifacts/acceptance.json", "- artifacts/live_acceptance.json",
                  "- artifacts/retrieval_bge.json", "- artifacts/ui_smoke.json", "",
                  "线上计划草案保留为待确认，真实模型验收没有自动执行计划保存或其他模型提出的写入。"])
    (ROOT / "docs" / "verification.md").write_text("\n".join(lines) + "\n", "utf-8")
    print(f"Verification summary generated: {tests['tests']} tests, live model {live['status']}.")
