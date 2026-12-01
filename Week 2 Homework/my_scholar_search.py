"""通过 SerpApi 检索 Google Scholar 并导出文献元数据。"""

import argparse
import os
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import unquote, urlsplit

import requests
from dotenv import load_dotenv

from search_io import is_https_endpoint, object_or_empty, with_search_metadata, write_results

PROJECT_DIR = Path(__file__).resolve().parent
PAGE_SIZE = 20
MAX_PAGES = 10
FIELDS = ("title", "authors", "year", "publication_summary", "url", "doi", "citation_count", "snippet")


class SearchError(Exception):
    """可以直接显示给用户的检索错误。"""


def parse_result(hit):
    publication = object_or_empty(hit.get("publication_info"))
    summary = publication.get("summary")
    year = None
    if isinstance(summary, str):
        publication_text = summary.partition(" - ")[2] or summary
        match = re.search(r"(?<![0-9])(?:1[0-9]|20)[0-9]{2}(?=年?\s*(?:-|$))", publication_text)
        if match:
            year = int(match.group())
    author_entries = publication.get("authors")
    authors = [object_or_empty(author).get("name") for author in author_entries] if isinstance(author_entries, list) else []
    citations = object_or_empty(object_or_empty(hit.get("inline_links")).get("cited_by"))
    count = citations.get("total")
    link = hit.get("link")
    doi = None
    if isinstance(link, str):
        try:
            url = urlsplit(link)
        except ValueError:
            pass
        else:
            if url.hostname in {"doi.org", "dx.doi.org"} and url.path.startswith("/10."):
                doi = unquote(url.path.lstrip("/")).lower()
    return {
        "title": hit.get("title"),
        "authors": [name for name in authors if isinstance(name, str) and name.strip()] or None,
        "year": year,
        "publication_summary": summary,
        "url": link,
        "doi": doi,
        "citation_count": count if type(count) is int and count >= 0 else None,
        "snippet": hit.get("snippet"),
    }


def request_page(session, url, params):
    try:
        response = session.get(
            url, params=params, headers={"Accept": "application/json"},
            timeout=(5, 30), allow_redirects=False
        )
    except requests.exceptions.Timeout:
        raise SearchError("连接或读取响应超时。") from None
    except requests.exceptions.RequestException:
        raise SearchError("无法连接 SerpApi，请检查网络、VPN 或代理设置。") from None

    status = response.status_code
    if status in (401, 403):
        raise SearchError(f"HTTP {status}：请检查 SerpApi Key 和账号权限。")
    if status == 429:
        raise SearchError("HTTP 429：请检查 SerpApi 速率或账号剩余额度。")
    if status != 200:
        raise SearchError(f"HTTP {status}：SerpApi 检索失败，请检查配置或稍后再试。")
    try:
        result = response.json()
    except ValueError:
        raise SearchError("SerpApi 返回的内容无法解析为 JSON。") from None
    if not isinstance(result, dict):
        raise SearchError("SerpApi 响应格式异常。")
    state = object_or_empty(result.get("search_information")).get("organic_results_state")
    if isinstance(state, str) and state.casefold() == "fully empty":
        return []
    if result.get("error"):
        raise SearchError("SerpApi 未完成检索，请检查账号权限和检索词。")
    hits = result.get("organic_results")
    if not isinstance(hits, list):
        raise SearchError("SerpApi 响应缺少有效的 organic_results 数组。")
    return hits


def search_documents(url, key, query, pages, from_year):
    records = []
    params = {"engine": "google_scholar", "q": query, "num": PAGE_SIZE, "api_key": key}
    if from_year is not None:
        params["as_ylo"] = from_year
    with requests.Session() as session:
        for index in range(pages):
            hits = request_page(session, url, {**params, "start": PAGE_SIZE * index})
            records.extend(parse_result(hit) for hit in hits if isinstance(hit, dict))
            if len(hits) < PAGE_SIZE:
                break
    return records


def main(argv=None, *, output_dir=None, max_results=None):
    parser = argparse.ArgumentParser(description="通过 SerpApi 检索 Google Scholar 文献。")
    parser.add_argument("--query", required=True, help="发送给 Google Scholar 的检索词")
    parser.add_argument("--from-year", type=int, help="文献起始年份（含）")
    parser.add_argument("--pages", type=int, default=1, help=f"最多请求几页（1–{MAX_PAGES}，默认 1）")
    parser.add_argument("--format", choices=("json", "csv"), default="csv", help="导出格式（默认 CSV）")
    args = parser.parse_args(argv)
    query = args.query.strip()
    if not query:
        parser.error("请输入检索词。")
    if not 1 <= args.pages <= MAX_PAGES:
        parser.error(f"页数须在 1 至 {MAX_PAGES} 之间。")
    if args.from_year is not None and not 1000 <= args.from_year <= date.today().year:
        parser.error(f"起始年份须在 1000 至 {date.today().year} 之间。")

    load_dotenv(PROJECT_DIR / ".env")
    key = os.getenv("Serp_API_KEY", "").strip() or os.getenv("GOOGLE_SCHOLAR_API_KEY", "").strip()
    if not key:
        print("缺少 Serp_API_KEY，已跳过检索。请在项目的 .env 中填写。", file=sys.stderr)
        return 0
    url = os.getenv("GOOGLE_SCHOLAR_API_URL", "").strip()
    try:
        if not is_https_endpoint(url):
            raise SearchError("请将 GOOGLE_SCHOLAR_API_URL 配置为有效的 HTTPS 接口地址。")
        records = search_documents(url, key, query, args.pages, args.from_year)
        records = with_search_metadata(records[:max_results], query, "google_scholar", query)
        path = write_results(output_dir or PROJECT_DIR / "outputs", "my_scholar", records, FIELDS, args.format)
    except SearchError as error:
        print(f"检索失败：{error}", file=sys.stderr)
        return 1
    except OSError:
        print("导出失败：无法写入项目的 outputs 目录。", file=sys.stderr)
        return 1

    print(f"本次获取 {len(records)} 条 Google Scholar 文献。")
    print(f"已导出：{path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
