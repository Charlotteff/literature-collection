"""通过 Web of Science Starter API 检索文献并整理字段。"""

import argparse
import os
import re
import sys
import time
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from math import ceil
from pathlib import Path

import requests
from dotenv import load_dotenv

from search_io import is_https_endpoint, object_or_empty, with_search_metadata, write_results

PROJECT_DIR = Path(__file__).resolve().parent
PAGE_SIZE = 25
MAX_PAGES = 10
PAGE_DELAY = 1.1
MAX_RETRY_WAIT = 10.0
FIELDS = ("title", "year", "journal", "doi", "citation_count", "authors", "url")


class SearchError(Exception):
    """可以直接显示给用户的检索错误。"""


def build_query(query, from_year=None, wos_query=None):
    # 引号、反斜杠和控制字符作为分隔符，保留 C++、连字符等词内字符。
    words = re.sub(r'["“”\\\x00-\x1f\x7f]', " ", query).split()
    if not words:
        raise ValueError("请输入至少一个检索关键词。")

    if wos_query is None:
        clauses = [f'TS=("{word}")' for word in words]
    elif wos_query.strip():
        clauses = [f"({wos_query.strip()})" if from_year is not None else wos_query.strip()]
    else:
        raise ValueError("--wos-query 不能为空。")
    if from_year is not None:
        current_year = date.today().year
        if not 1000 <= from_year <= current_year:
            raise ValueError(f"起始年份须在 1000 至 {current_year} 之间。")
        clauses.append(f"PY={from_year}-{current_year}")
    return " AND ".join(clauses)


def parse_hit(hit):
    source = object_or_empty(hit.get("source"))
    doi = object_or_empty(hit.get("identifiers")).get("doi")
    if isinstance(doi, list):
        doi = next((value for value in doi if isinstance(value, str) and value.strip()), None)

    citation_count = None
    citations = hit.get("citations")
    if isinstance(citations, list):
        for citation in citations:
            entry = object_or_empty(citation)
            count = entry.get("count")
            if entry.get("db") == "WOS" and type(count) is int and count >= 0:
                citation_count = count
                break

    authors = object_or_empty(hit.get("names")).get("authors")
    authors = [object_or_empty(author).get("displayName") for author in authors] if isinstance(authors, list) else []
    year = source.get("publishYear")
    if isinstance(year, str) and re.fullmatch(r"[0-9]{4}", year.strip()):
        year = int(year)
    return {
        "title": hit.get("title"),
        "year": year if type(year) is int else None,
        "journal": source.get("sourceTitle"),
        "doi": (doi.strip().lower() or None) if isinstance(doi, str) else None,
        "citation_count": citation_count,
        "authors": [name for name in authors if isinstance(name, str) and name.strip()] or None,
        "url": object_or_empty(hit.get("links")).get("record"),
    }


def retry_after_seconds(value):
    if not value:
        return None
    try:
        return max(0, int(value))
    except ValueError:
        try:
            retry_at = parsedate_to_datetime(value)
        except (ValueError, TypeError, OverflowError):
            return None
        if retry_at.tzinfo is None:
            retry_at = retry_at.replace(tzinfo=timezone.utc)
        return max(0, (retry_at - datetime.now(timezone.utc)).total_seconds())


def request_page(session, api_url, api_key, query, page):
    params = {"q": query, "db": "WOS", "limit": PAGE_SIZE, "page": page, "sortField": "RS+D"}
    headers = {"X-ApiKey": api_key, "Accept": "application/json"}

    for attempt in range(2):
        try:
            response = session.get(
                api_url, params=params, headers=headers, timeout=(5, 25), allow_redirects=False
            )
        except requests.exceptions.Timeout:
            raise SearchError("连接或读取响应超时。") from None
        except requests.exceptions.ProxyError:
            raise SearchError("代理连接失败，请检查 VPN 或代理设置。") from None
        except requests.exceptions.RequestException:
            raise SearchError("无法连接 Web of Science，请检查网络、VPN 或代理设置。") from None

        status = response.status_code
        if status == 429:
            delay = retry_after_seconds(response.headers.get("Retry-After"))
            if attempt == 0 and delay is not None and delay <= MAX_RETRY_WAIT:
                time.sleep(max(PAGE_DELAY, delay))
                continue
            if delay is not None:
                raise SearchError(f"HTTP 429：请求频率或额度受限，请至少等待 {ceil(delay)} 秒后再试。")
            raise SearchError("HTTP 429：请求频率或额度受限，请检查剩余额度并稍后重试。")
        if status == 401:
            raise SearchError("HTTP 401：认证失败，请检查 WOS_API_KEY。")
        if status == 403:
            raise SearchError("HTTP 403：API Key 无权访问此资源，请检查订阅和权限。")
        if status == 400:
            raise SearchError("HTTP 400：API 拒绝了检索式或请求参数。")
        if 500 <= status < 600:
            raise SearchError(f"HTTP {status}：Web of Science 服务暂时不可用。")
        if status not in (200, 404):
            raise SearchError(f"HTTP {status}：Web of Science 请求失败，请检查接口配置。")

        try:
            payload = response.json()
        except ValueError:
            if status == 404:
                raise SearchError("HTTP 404：请检查 WOS_API_URL。") from None
            raise SearchError("Web of Science 返回的内容无法解析为 JSON。") from None
        if status == 404:
            details = object_or_empty(object_or_empty(payload).get("error")).get("details")
            if isinstance(details, str) and "no record found in the web of science" in details.lower():
                return {"hits": [], "metadata": {"total": 0}}
            raise SearchError("HTTP 404：请检查 WOS_API_URL。")
        if not isinstance(payload, dict):
            raise SearchError("Web of Science 返回的 JSON 不是预期的对象。")
        return payload


def search_documents(api_url, api_key, query, pages):
    if not 1 <= pages <= MAX_PAGES:
        raise ValueError(f"页数须在 1 至 {MAX_PAGES} 之间。")

    records = []
    with requests.Session() as session:
        for page in range(1, pages + 1):
            if page > 1:
                time.sleep(PAGE_DELAY)
            payload = request_page(session, api_url, api_key, query, page)
            total = object_or_empty(payload.get("metadata")).get("total")
            hits = payload.get("hits", [] if total == 0 else None)
            if not isinstance(hits, list):
                raise SearchError("Web of Science 响应缺少有效的 hits 数组。")
            records.extend(parse_hit(hit) for hit in hits if isinstance(hit, dict))
            if len(hits) < PAGE_SIZE or (type(total) is int and page * PAGE_SIZE >= total):
                break
    return records


def main(argv=None, *, output_dir=None, max_results=None):
    parser = argparse.ArgumentParser(description="检索 Web of Science Core Collection 文献。")
    query_args = parser.add_mutually_exclusive_group(required=True)
    query_args.add_argument("keywords", nargs="?", help="用空格分隔的关键词")
    query_args.add_argument("--query", help="检索主题或用空格分隔的关键词")
    parser.add_argument("--wos-query", help="发给 WoS 的完整高级检索式，原始主题仍会写入 CSV")
    parser.add_argument("--from-year", type=int, help="文献起始年份（含）")
    parser.add_argument("--pages", type=int, default=1, help=f"最多请求几页（1–{MAX_PAGES}，默认 1）")
    parser.add_argument("--format", choices=("json", "csv"), default="csv", help="导出到项目 outputs 目录（默认 CSV）")
    args = parser.parse_args(argv)
    try:
        query = build_query(args.query or args.keywords or "", args.from_year, args.wos_query)
        if not 1 <= args.pages <= MAX_PAGES:
            raise ValueError(f"页数须在 1 至 {MAX_PAGES} 之间。")
    except ValueError as error:
        parser.error(str(error))

    load_dotenv(PROJECT_DIR / ".env")
    api_url = os.getenv("WOS_API_URL", "").strip()
    api_key = os.getenv("WOS_API_KEY", "").strip()
    if not api_key:
        print("缺少 WOS_API_KEY，已跳过检索。请在项目的 .env 中填写。", file=sys.stderr)
        return 0
    try:
        if not is_https_endpoint(api_url):
            raise SearchError("请将 WOS_API_URL 配置为有效的 HTTPS 接口地址。")
        records = search_documents(api_url, api_key, query, args.pages)[:max_results]
    except SearchError as error:
        print(f"检索失败：{error}", file=sys.stderr)
        return 1

    print(f"检索式：{query}")
    print(f"本次获取 {len(records)} 条文献。")
    for record in records:
        fields = (f"{label}：{record[key] if record[key] is not None else '—'}"
                  for key, label in zip(FIELDS[:5], ("标题", "年份", "期刊", "DOI", "被引次数")))
        print(" | ".join(fields))

    records = with_search_metadata(records, args.query or args.keywords, "web_of_science", query)
    try:
        path = write_results(output_dir or PROJECT_DIR / "outputs", "my_wos", records, FIELDS, args.format)
    except OSError:
        print("导出失败：无法写入项目的 outputs 目录。", file=sys.stderr)
        return 1
    print(f"已导出：{path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
