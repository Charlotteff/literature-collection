"""通过公开的 arXiv Atom API 检索预印本。"""

import argparse
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree

import requests

from search_io import with_search_metadata, write_results

PROJECT_DIR = Path(__file__).resolve().parent
API_URL = "https://export.arxiv.org/api/query"
MAX_RESULTS = 100
NAMESPACE = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
FIELDS = ("title", "authors", "year", "arxiv_id", "doi", "url", "abstract")


class SearchError(Exception):
    """可以直接显示给用户的检索错误。"""


def parse_feed(content):
    try:
        feed = ElementTree.fromstring(content)
    except ElementTree.ParseError:
        raise SearchError("arXiv 返回的内容不是有效的 Atom XML。") from None
    if feed.tag != f"{{{NAMESPACE['atom']}}}feed":
        raise SearchError("arXiv 返回了非预期的 XML 对象。")

    records = []
    for entry in feed.findall("atom:entry", NAMESPACE):
        url = entry_text(entry, "atom:id")
        url_path = urlsplit(url).path if url else ""
        if url_path.startswith("/api/errors"):
            raise SearchError("arXiv 拒绝了检索式，请检查字段语法和英文引号。")
        published = entry_text(entry, "atom:published")
        authors = [entry_text(author, "atom:name") for author in entry.findall("atom:author", NAMESPACE)]
        doi = entry_text(entry, "arxiv:doi")
        records.append({
            "title": entry_text(entry, "atom:title"),
            "authors": [author for author in authors if author] or None,
            "year": int(published[:4]) if published and published[:4].isdigit() else None,
            "arxiv_id": url_path.removeprefix("/abs/") if url_path.startswith("/abs/") else None,
            "doi": doi.lower() if doi else None,
            "url": url,
            "abstract": entry_text(entry, "atom:summary"),
        })
    return records


def entry_text(entry, key):
    value = entry.findtext(key, namespaces=NAMESPACE)
    return " ".join(value.split()) if value and value.strip() else None


def search_documents(api_query, limit):
    params = {"search_query": api_query, "start": 0, "max_results": limit}
    for attempt in range(4):
        try:
            response = requests.get(
                API_URL, params=params, headers={"Accept": "application/atom+xml"},
                timeout=(5, 30), allow_redirects=False
            )
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError):
            message = "arXiv 连接中断或超时，请检查网络。"
        except requests.exceptions.RequestException:
            raise SearchError("arXiv 请求失败，请检查网络配置。") from None
        else:
            if response.status_code == 200:
                return parse_feed(response.content)
            if response.status_code == 429:
                raise SearchError("arXiv 返回 HTTP 429，请按限流要求稍后再试。")
            if response.status_code not in (500, 502, 503, 504):
                raise SearchError(f"arXiv 检索失败（HTTP {response.status_code}）。")
            message = f"arXiv 服务不可用（HTTP {response.status_code}）。"
        if attempt < 3:
            time.sleep(3 * (2 ** attempt))
    raise SearchError(message)


def main(argv=None, *, output_dir=None):
    parser = argparse.ArgumentParser(description="通过公开 API 检索 arXiv 预印本。")
    parser.add_argument("--query", required=True, help="检索主题")
    parser.add_argument("--arxiv-query", help="实际发送给 arXiv 的字段检索式")
    parser.add_argument("--max-results", type=int, default=5, help=f"最大返回条数（1–{MAX_RESULTS}）")
    args = parser.parse_args(argv)
    query = args.query.strip()
    clean = " ".join(re.sub(r'["“”\\\x00-\x1f\x7f]', " ", query).split())
    if not clean:
        parser.error("请输入检索词。")
    if args.arxiv_query is not None and not args.arxiv_query.strip():
        parser.error("--arxiv-query 不能为空。")
    if not 1 <= args.max_results <= MAX_RESULTS:
        parser.error(f"最大返回条数须在 1 至 {MAX_RESULTS} 之间。")
    api_query = args.arxiv_query.strip() if args.arxiv_query is not None else f'all:"{clean}"'
    try:
        records = search_documents(api_query, args.max_results)
        records = with_search_metadata(records, query, "arxiv", api_query)
        path = write_results(output_dir or PROJECT_DIR / "outputs", "my_arxiv", records, FIELDS, "csv")
    except SearchError as error:
        print(f"检索失败：{error}", file=sys.stderr)
        return 1
    except OSError:
        print("导出失败：无法写入项目的 outputs 目录。", file=sys.stderr)
        return 1
    print(f"本次获取 {len(records)} 条 arXiv 文献。")
    for record in records:
        print(f"{record['title'] or '—'} | {record['year'] or '—'} | {record['arxiv_id'] or '—'}")
    print(f"已导出：{path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
