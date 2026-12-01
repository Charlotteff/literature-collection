"""Web of Science 基础测试。所有 HTTP 响应均为模拟。"""

import csv
import json
from datetime import date
from unittest.mock import Mock, call

import pytest
import requests

import my_wos_search as wos

MOCK_URL = "https://wos.example.invalid/documents"
MOCK_KEY = "mock-key-for-tests"


def mock_response(status=200, payload=None, retry_after=None):
    response = Mock(status_code=status, headers={})
    response.json.return_value = payload
    if retry_after is not None:
        response.headers["Retry-After"] = retry_after
    return response


def test_query_keywords_and_year():
    assert wos.build_query("large") == 'TS=("large")'
    assert wos.build_query(' "large"  language\tmodel ', 2023) == (
        f'TS=("large") AND TS=("language") AND TS=("model") AND PY=2023-{date.today().year}'
    )
    assert wos.build_query("C++ data-driven") == 'TS=("C++") AND TS=("data-driven")'


@pytest.mark.parametrize("query,year", [(" ", None), ('""', None), ("test", 0), ("test", 9999)])
def test_invalid_query(query, year):
    with pytest.raises(ValueError):
        wos.build_query(query, year)


@pytest.mark.parametrize("doi", ["10.1000/DEMO", [None, "", "10.1000/DEMO"]])
def test_parse_hit(doi):
    hit = {
        "title": "模拟文献",
        "source": {"publishYear": "2024", "sourceTitle": "模拟期刊"},
        "identifiers": {"doi": doi},
        "names": {"authors": [{"displayName": "模拟作者"}]},
        "links": {"record": "https://example.invalid/record"},
        "citations": [{"db": "MEDLINE", "count": 9}, {"db": "WOS", "count": 0}],
    }
    assert wos.parse_hit(hit) == {
        "title": "模拟文献",
        "year": 2024,
        "journal": "模拟期刊",
        "doi": "10.1000/demo",
        "citation_count": 0,
        "authors": ["模拟作者"],
        "url": "https://example.invalid/record",
    }


def test_missing_fields_and_absent_wos_count():
    hit = {"source": None, "identifiers": {"doi": []}, "citations": [{"db": "MEDLINE", "count": 9}]}
    assert wos.parse_hit(hit) == dict.fromkeys(wos.FIELDS)
    assert wos.parse_hit({}) == dict.fromkeys(wos.FIELDS)


def test_pagination_stops_at_last_full_page(monkeypatch):
    mock_get = Mock(side_effect=[mock_response(payload={
        "metadata": {"total": 50}, "hits": [{"title": "模拟文献"}] * 25
    }) for _ in range(2)])
    sleep = Mock()
    monkeypatch.setattr(wos.requests.Session, "get", mock_get)
    monkeypatch.setattr(wos.time, "sleep", sleep)

    records = wos.search_documents(MOCK_URL, MOCK_KEY, "查询", pages=3)

    assert len(records) == 50
    sleep.assert_called_once_with(1.1)
    expected = {"q": "查询", "db": "WOS", "limit": 25, "sortField": "RS+D"}
    assert mock_get.call_args_list == [
        call(MOCK_URL, params={**expected, "page": page},
             headers={"X-ApiKey": MOCK_KEY, "Accept": "application/json"},
             timeout=(5, 25), allow_redirects=False)
        for page in (1, 2)
    ]


@pytest.mark.parametrize("response", [
    mock_response(payload={"hits": []}),
    mock_response(status=404, payload={"error": {"details": "There is no record found in the Web of Science database."}}),
])
def test_empty_page_stops(monkeypatch, response):
    mock_get = Mock(return_value=response)
    monkeypatch.setattr(wos.requests.Session, "get", mock_get)

    assert wos.search_documents(MOCK_URL, MOCK_KEY, "查询", pages=3) == []
    assert mock_get.call_count == 1


@pytest.mark.parametrize("status", [401, 403, 429, 503])
def test_request_error_without_key_leak(status):
    session = Mock()
    session.get.return_value = mock_response(status, {"error": MOCK_KEY})

    with pytest.raises(wos.SearchError, match=f"HTTP {status}") as error:
        wos.request_page(session, MOCK_URL, MOCK_KEY, "查询", 1)

    assert MOCK_KEY not in str(error.value)
    assert session.get.call_count == 1


def test_rate_limit_retry_is_bounded(monkeypatch):
    session = Mock()
    session.get.side_effect = [mock_response(429, retry_after="2"), mock_response(429, retry_after="60")]
    sleep = Mock()
    monkeypatch.setattr(wos.time, "sleep", sleep)

    with pytest.raises(wos.SearchError, match="60 秒"):
        wos.request_page(session, MOCK_URL, MOCK_KEY, "查询", 1)
    sleep.assert_called_once_with(2)
    assert session.get.call_count == 2


def test_timeout_is_reported_without_raw_exception():
    session = Mock()
    session.get.side_effect = requests.Timeout(MOCK_KEY)

    with pytest.raises(wos.SearchError, match="超时") as error:
        wos.request_page(session, MOCK_URL, MOCK_KEY, "查询", 1)
    assert MOCK_KEY not in str(error.value)


def test_cli_reads_project_env_and_exports_both_formats(monkeypatch, tmp_path, capsys):
    project = tmp_path / "project"
    project.mkdir()
    (project / ".env").write_text(f"WOS_API_URL={MOCK_URL}\nWOS_API_KEY=from-dotenv\n", encoding="utf-8")
    monkeypatch.setattr(wos, "PROJECT_DIR", project)
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("WOS_API_URL", raising=False)
    monkeypatch.setenv("WOS_API_KEY", MOCK_KEY)
    records = [{**dict.fromkeys(wos.FIELDS), "title": "模拟文献", "year": 2024, "citation_count": 0}]
    search = Mock(return_value=records)
    monkeypatch.setattr(wos, "search_documents", search)

    assert wos.main(["sample", "--format", "json"]) == 0
    assert wos.main(["sample", "--format", "csv"]) == 0
    assert search.call_args_list == [call(MOCK_URL, MOCK_KEY, 'TS=("sample")', 1)] * 2
    assert MOCK_KEY not in capsys.readouterr().out

    outputs = project / "outputs"
    result, = json.loads((outputs / "my_wos.json").read_text(encoding="utf-8"))
    assert {key: result[key] for key in wos.FIELDS} == records[0]
    assert result["query"] == "sample"
    assert result["source"] == "web_of_science"
    assert result["api_query"] == 'TS=("sample")'
    assert result["retrieved_at"].endswith("+00:00")
    with (outputs / "my_wos.csv").open(encoding="utf-8-sig", newline="") as file:
        row, = list(csv.DictReader(file))
        assert row["citation_count"] == "0"
        assert row["journal"] == ""
        assert row["query"] == "sample"


def test_explicit_query_groups_synonyms_before_year_filter():
    query = 'TS=("government guidance fund*" OR "government guided fund*")'
    assert wos.build_query("一级市场股权投资政府引导基金", 2020, query) == (
        f"({query}) AND PY=2020-{date.today().year}"
    )
