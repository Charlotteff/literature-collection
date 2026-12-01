"""统一入口、来源统计和 arXiv 解析的回归测试。"""

import csv
import json
from unittest.mock import Mock

import pytest

import my_arxiv_search as arxiv
import search_all


def test_arxiv_atom_metadata():
    content = """
        <feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
          <entry>
            <id>https://arxiv.org/abs/2501.00001v2</id>
            <title>模拟   论文</title>
            <published>2025-01-01T10:00:00Z</published>
            <summary>模拟摘要</summary>
            <author><name>模拟作者</name></author>
            <arxiv:doi>10.1000/DEMO</arxiv:doi>
          </entry>
        </feed>
    """
    record, = arxiv.parse_feed(content)
    assert record == {
        "title": "模拟 论文", "authors": ["模拟作者"], "year": 2025,
        "arxiv_id": "2501.00001v2", "doi": "10.1000/demo",
        "url": "https://arxiv.org/abs/2501.00001v2", "abstract": "模拟摘要",
    }


def test_arxiv_error_feed():
    with pytest.raises(arxiv.SearchError, match="拒绝"):
        arxiv.parse_feed("""
            <feed xmlns="http://www.w3.org/2005/Atom">
                <entry><id>https://arxiv.org/api/errors#bad_query</id></entry>
            </feed>
        """)


def test_all_distinguishes_empty_skipped_and_failed(tmp_path, monkeypatch):
    monkeypatch.setattr(search_all, "PROJECT_DIR", tmp_path)
    original = tmp_path / "outputs" / "my_scholar.csv"
    original.parent.mkdir()
    original.write_text("prior-run", encoding="utf-8")

    def empty_arxiv(args, *, output_dir):
        assert args == ["--query", "测试", "--max-results", "5"]
        with (output_dir / "my_arxiv.csv").open("w", encoding="utf-8-sig", newline="") as file:
            csv.writer(file).writerow(["title", "abstract"])
        return 0

    scholar = Mock(return_value=0)
    wos = Mock(return_value=1)
    monkeypatch.setattr(search_all.arxiv, "main", empty_arxiv)
    monkeypatch.setattr(search_all.scholar, "main", scholar)
    monkeypatch.setattr(search_all.wos, "main", wos)
    assert search_all.main(["--query", "测试", "--limit", "5"]) == 1
    comparison, = (tmp_path / "outputs").glob("search_*/comparison.json")
    assert original.read_text() == "prior-run"
    stats = json.loads(comparison.read_text())["sources"]
    assert stats["arxiv"]["status"] == "ok"
    assert stats["arxiv"]["rows"] == 0
    assert stats["scholar"]["status"] == "skipped"
    assert stats["wos"]["status"] == "failed"
    wos.assert_called_once_with(["--query", "测试", "--pages", "1"],
                                output_dir=comparison.parent, max_results=5)
