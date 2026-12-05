"""命令行入口：导入示例、检查配置、检索及生成实际评测报告。"""
import argparse
import asyncio
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from learnmate.config import ROOT, Settings
from learnmate.service import Service


def main():
    parser = argparse.ArgumentParser(description="LearnMate 命令行工具")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("seed", help="导入 examples/documents 中的现有资料")
    search = sub.add_parser("search", help="检索资料，不调用生成模型")
    search.add_argument("question")
    search.add_argument("--strategy", choices=["vector", "keyword", "hybrid"], default="hybrid")
    sub.add_parser("evaluate", help="对三种检索方法运行固定评测集")
    sub.add_parser("check", help="检查配置和数据库连接，不输出密钥")
    args = parser.parse_args()
    settings = Settings.from_env()
    service = Service(settings)
    try:
        service.recover()
        if args.command == "seed":
            for path in sorted((ROOT / "examples" / "documents").rglob("*")):
                if path.is_file() and path.suffix.lower() in (".txt", ".md", ".pdf"):
                    try:
                        source = path.relative_to(ROOT / "examples" / "documents").as_posix().replace("/", "__")
                        result = service.ingest(source, path.read_bytes())
                        print(f"OK {source}: {result['chunk_count']} chunks")
                    except ValueError as error:
                        print(f"SKIP {path.name}: {error}")
        elif args.command == "search":
            print(json.dumps(service.search(args.question, strategy=args.strategy), ensure_ascii=False, indent=2))
        elif args.command == "check":
            print(json.dumps({"mode": settings.mode, "embedding": settings.embedding,
                "database_connected": settings.mode == "live" or settings.storage == "mysql", "api_key_configured": bool(settings.api_key),
                "documents": len(service.store.list("documents"))}, ensure_ascii=False))
        else:
            dataset = json.loads((ROOT / "evals" / "retrieval_cases.json").read_text("utf-8"))
            # 将模型首次加载单独计时，避免把冷启动混进某一种检索策略的均值。
            warmup_start = time.perf_counter()
            service.search(dataset["cases"][0]["question"], 3, "vector")
            warmup_seconds = time.perf_counter() - warmup_start
            rows, summary = [], {}
            for strategy in ("vector", "keyword", "hybrid"):
                recalls, reciprocal, false_hits, durations = [], [], [], []
                for case in dataset["cases"]:
                    start = time.perf_counter()
                    hits = service.search(case["question"], 3, strategy)
                    elapsed = time.perf_counter() - start
                    durations.append(elapsed)
                    expected = set(case["expected_sources"])
                    actual = [h["source"] for h in hits]
                    if expected:
                        recalls.append(len(expected.intersection(actual)) / len(expected))
                        rank = next((i for i, s in enumerate(actual, 1) if s in expected), None)
                        reciprocal.append(1 / rank if rank else 0)
                    else:
                        false_hits.append(bool(actual))
                    rows.append({"case_id": case["id"], "strategy": strategy, "question": case["question"],
                        "expected_sources": sorted(expected), "retrieved_sources": actual,
                        "retrieved_chunk_ids": [h["chunk_id"] for h in hits],
                        "elapsed_seconds": elapsed, "manual_review": {"passed": None, "notes": "待人工审查"}})
                ordered = sorted(durations)
                summary[strategy] = {"source_recall_at_3": sum(recalls) / len(recalls),
                    "source_mrr_at_3": sum(reciprocal) / len(reciprocal),
                    "no_answer_false_hit_rate": sum(false_hits) / len(false_hits),
                    "mean_seconds": sum(durations) / len(durations),
                    "p95_seconds": ordered[min(len(ordered) - 1, int(len(ordered) * .95))]}
            report = {"dataset_version": dataset["version"], "cases": len(dataset["cases"]),
                "model_warmup_seconds": warmup_seconds,
                "mode": settings.mode, "embedding": settings.embedding,
                "note": "按来源标注的检索指标，不是片段级召回率或回答准确率；hash 为演示特征，不是 BGE。",
                "created_at": datetime.now(timezone.utc).isoformat(), "summary": summary, "results": rows}
            output = ROOT / "artifacts" / ("retrieval_" + settings.embedding + ".json")
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(json.dumps(report, ensure_ascii=False, indent=2), "utf-8")
            print(json.dumps(summary, indent=2))
            print(f"Report: {output}")
    finally:
        asyncio.run(service.close())


if __name__ == "__main__":
    main()
