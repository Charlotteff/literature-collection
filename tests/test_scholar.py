"""Google Scholar 基础测试。所有 HTTP 响应均为模拟。"""

import csv
from unittest.mock import Mock

import pytest
import requests

import my_scholar_search as scholar

MOCK_URL = "https://scholar.example.invalid/search.json"
MOCK_KEY = "mock-key-for-tests"
TOPIC = "一级市场股权投资政府引导基金"


def test_parse_official_result_fields():
    hit = {
        "title": "模拟文献",
        "publication_info": {"summary": "Y A - 模拟期刊, 2024 - example.invalid", "authors": [{"name": "Y A"}]},
        "inline_links": {"cited_by": {"total": 12, "cites_id": "3456"}},
        "link": "https://doi.org/10.1000/DEMO",
        "snippet": "模拟检索片段",
    }
    result = scholar.parse_result(hit)
    assert result["year"] == 2024
    assert result["authors"] == ["Y A"]
    assert result["citation_count"] == 12
    assert result["doi"] == "10.1000/demo"
    assert scholar.parse_result({}) == dict.fromkeys(scholar.FIELDS)


def test_scholar_cli_pages_and_exports_trace(monkeypatch, tmp_path):
    first_page = Mock(status_code=200)
    first_page.json.return_value = {"organic_results": [{"title": "模拟文献"}] * 20}
    second_page = Mock(status_code=200)
    second_page.json.return_value = {
        "search_information": {"organic_results_state": "Fully empty"}, "error": "模拟无结果"
    }
    mock_get = Mock(side_effect=[first_page, second_page])
    monkeypatch.setattr(scholar, "PROJECT_DIR", tmp_path)
    monkeypatch.setattr(scholar.requests.Session, "get", mock_get)
    (tmp_path / ".env").write_text(
        f"GOOGLE_SCHOLAR_API_URL={MOCK_URL}\nSerp_API_KEY={MOCK_KEY}\n", encoding="utf-8"
    )
    monkeypatch.delenv("GOOGLE_SCHOLAR_API_URL", raising=False)
    monkeypatch.delenv("Serp_API_KEY", raising=False)

    assert scholar.main(["--query", TOPIC, "--pages", "3", "--from-year", "2015"]) == 0
    params = [request.kwargs["params"] for request in mock_get.call_args_list]
    assert params == [
        {"engine": "google_scholar", "num": 20, "start": start, "q": TOPIC,
         "api_key": MOCK_KEY, "as_ylo": 2015}
        for start in (0, 20)
    ]
    with (tmp_path / "outputs" / "my_scholar.csv").open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 20
    assert rows[0]["source"] == "google_scholar"
    assert rows[0]["query"] == rows[0]["api_query"] == TOPIC
    assert rows[0]["retrieved_at"].endswith("+00:00")


def test_request_failure_hides_the_key():
    session = Mock()
    session.get.side_effect = requests.Timeout(f"api_key={MOCK_KEY}")
    with pytest.raises(scholar.SearchError, match="超时") as error:
        scholar.request_page(session, MOCK_URL, {"api_key": MOCK_KEY})
    assert MOCK_KEY not in str(error.value)
