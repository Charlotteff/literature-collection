"""两个检索脚本共用的留痕与导出函数。"""

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

TRACE_FIELDS = ("query", "source", "retrieved_at", "api_query")


def object_or_empty(value):
    return value if isinstance(value, dict) else {}


def with_search_metadata(records, query, source, api_query):
    retrieved_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    return [
        {"query": query, "source": source, "retrieved_at": retrieved_at, "api_query": api_query, **record}
        for record in records
    ]


def is_https_endpoint(url):
    try:
        endpoint = urlsplit(url)
        return endpoint.scheme == "https" and bool(endpoint.hostname) and endpoint.username is None
    except ValueError:
        return False


def write_results(project_dir, stem, records, fields, output_format):
    output_dir = project_dir / "outputs"
    output_dir.mkdir(exist_ok=True)
    path = output_dir / f"{stem}.{output_format}"
    with TemporaryDirectory(dir=output_dir) as staging_dir:
        pending = Path(staging_dir) / path.name
        if output_format == "json":
            with pending.open("w", encoding="utf-8") as file:
                json.dump(records, file, ensure_ascii=False, indent=2)
                file.write("\n")
        else:
            with pending.open("w", encoding="utf-8-sig", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=(*TRACE_FIELDS, *fields))
                writer.writeheader()
                for record in records:
                    row = {key: " | ".join(value) if isinstance(value, list) else value
                           for key, value in record.items()}
                    writer.writerow(row)
        pending.replace(path)
    return path
