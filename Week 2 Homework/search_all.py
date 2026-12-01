"""统一启动课程的三源文献检索，按次保存 CSV 与来源统计。"""

import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from math import ceil
from pathlib import Path

import my_arxiv_search as arxiv
import my_scholar_search as scholar
import my_wos_search as wos

PROJECT_DIR = Path(__file__).resolve().parent
SOURCE_NAMES = ("arxiv", "scholar", "wos")
MAX_RESULTS = arxiv.MAX_RESULTS


def source_list(value):
    sources = tuple(source.strip() for source in value.split(","))
    if any(source not in SOURCE_NAMES for source in sources) or len(set(sources)) != len(sources):
        raise argparse.ArgumentTypeError("来源请从 arxiv,scholar,wos 中选择，每个来源填写一次。")
    return sources


def summarize(path, exit_code):
    if exit_code:
        return {"status": "failed", "rows": None, "citation_count_available": None, "abstracts_available": None}
    if not path.is_file():
        return {"status": "skipped", "rows": None, "citation_count_available": None, "abstracts_available": None}
    with path.open(encoding="utf-8-sig", newline="") as file:
        records = list(csv.DictReader(file))
    return {
        "status": "ok",
        "file": path.name,
        "rows": len(records),
        "citation_count_available": sum(bool(record.get("citation_count", "").strip()) for record in records),
        "abstracts_available": sum(bool(record.get("abstract", "").strip()) for record in records),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="运行三源或指定来源的文献检索。")
    parser.add_argument("--query", required=True, help="检索主题或检索词")
    parser.add_argument("--sources", type=source_list, default=SOURCE_NAMES, help="逗号分隔的来源，默认 arxiv,scholar,wos")
    parser.add_argument("--limit", type=int, default=20, help=f"每个来源最多导出多少条（1–{MAX_RESULTS}）")
    parser.add_argument("--arxiv-query", help="arXiv 实际使用的字段检索式")
    parser.add_argument("--wos-query", help="WoS 实际使用的高级检索式")
    args = parser.parse_args(argv)
    query = args.query.strip()
    if not query:
        parser.error("请输入检索词。")
    if not 1 <= args.limit <= MAX_RESULTS:
        parser.error(f"每源条数须在 1 至 {MAX_RESULTS} 之间。")
    if args.arxiv_query is not None and ("arxiv" not in args.sources or not args.arxiv_query.strip()):
        parser.error("--arxiv-query 需要选择 arxiv 并提供非空的检索式。")
    if args.wos_query is not None and ("wos" not in args.sources or not args.wos_query.strip()):
        parser.error("--wos-query 需要选择 wos 并提供非空的检索式。")

    run = PROJECT_DIR / "outputs" / datetime.now(timezone.utc).strftime("search_%Y%m%dT%H%M%S%fZ")
    common = ["--query", query]
    arxiv_args = common + ["--max-results", str(args.limit)]
    if args.arxiv_query:
        arxiv_args += ["--arxiv-query", args.arxiv_query]
    wos_args = common + ["--pages", str(ceil(args.limit / wos.PAGE_SIZE))]
    if args.wos_query:
        wos_args += ["--wos-query", args.wos_query]
    source_commands = {
        "arxiv": ("my_arxiv.csv", arxiv.main, arxiv_args, {}),
        "scholar": ("my_scholar.csv", scholar.main, common + ["--pages", str(ceil(args.limit / scholar.PAGE_SIZE))],
                    {"max_results": args.limit}),
        "wos": ("my_wos.csv", wos.main, wos_args, {"max_results": args.limit}),
    }

    stats = {}
    try:
        run.mkdir(parents=True)
        for source in args.sources:
            filename, search, arguments, options = source_commands[source]
            try:
                exit_code = search(arguments, output_dir=run, **options)
            except SystemExit as argument_error:
                exit_code = argument_error.code
            stats[source] = summarize(run / filename, exit_code)
        comparison = run / "comparison.json"
        comparison.write_text(
            json.dumps({"query": query, "limit": args.limit, "sources": stats}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    except OSError:
        print("无法创建或写入检索输出目录。", file=sys.stderr)
        return 1
    print(f"查阅检索统计：{comparison}")
    return int(any(source["status"] == "failed" for source in stats.values()))


if __name__ == "__main__":
    sys.exit(main())
