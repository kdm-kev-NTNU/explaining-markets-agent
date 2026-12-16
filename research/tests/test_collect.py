"""Weekly research collector (research/collect.py): sources, dedup, window, state. Network mocked."""

from __future__ import annotations

import importlib.util
import io
import json
import time
from pathlib import Path

import pytest

COLLECT = Path(__file__).resolve().parents[1] / "collect.py"


@pytest.fixture
def collect(monkeypatch, tmp_path: Path):
    spec = importlib.util.spec_from_file_location("collect", COLLECT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "STATE", tmp_path / "state.json")
    monkeypatch.setattr(module.time, "sleep", lambda _s: None)
    seeds = tmp_path / "seeds.json"
    seeds.write_text(json.dumps({"seeds": [{"key": "k", "id": "W1"}]}), encoding="utf-8")
    monkeypatch.setattr(module, "SEEDS", seeds)
    return module


def _today(days_ago: int = 0) -> str:
    return time.strftime("%Y-%m-%d", time.gmtime(time.time() - days_ago * 86400))


ARXIV_FEED = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/2612.00001v2</id>
    <title>Earnings Calls and LLM Rankings</title>
    <author><name>A. Author</name></author>
    <published>{today}T00:00:00Z</published>
    <summary>We rank earnings call reactions.</summary>
    <category term="q-fin.ST"/>
  </entry>
</feed>"""


def _work(title: str, doi: str | None, days_ago: int = 1, source: str = "SSRN Electronic Journal") -> dict:
    return {
        "id": f"https://openalex.org/W{abs(hash(title)) % 10**6}",
        "doi": doi,
        "display_name": title,
        "publication_date": _today(days_ago),
        "type": "preprint",
        "authorships": [{"author": {"display_name": "B. Author"}}],
        "primary_location": {"source": {"display_name": source}},
        "abstract_inverted_index": {"Managers": [0], "speak": [1], "late": [2]},
    }


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def _install_network(monkeypatch, collect, openalex_results, fail_openalex: bool = False):
    calls: list[str] = []

    def fake_urlopen(request, timeout):
        url = request.full_url
        calls.append(url)
        if "arxiv.org" in url:
            return _Resp(ARXIV_FEED.replace("{today}", _today()).encode())
        if fail_openalex:
            raise OSError("down")
        return _Resp(json.dumps({"results": openalex_results(url)}).encode())

    monkeypatch.setattr(collect.urllib.request, "urlopen", fake_urlopen)
    return calls


def test_paper_key_prefers_arxiv_then_doi_then_title(collect) -> None:
    assert collect.paper_key("https://doi.org/10.48550/arXiv.2612.00001", None, "x") == "2612.00001"
    assert collect.paper_key(None, "2612.00001v3", "x") == "2612.00001"
    assert collect.paper_key("https://doi.org/10.2139/SSRN.1", None, "x") == "doi:10.2139/ssrn.1"
    assert collect.paper_key(None, None, "  Hello, World! ") == "title:hello world"


def test_openalex_work_is_parsed_with_its_abstract(collect) -> None:
    paper = collect.openalex_paper(_work("NoLBERT Calls It", "https://doi.org/10.2139/ssrn.9"))
    assert paper["id"] == "doi:10.2139/ssrn.9" and paper["summary"] == "Managers speak late"
    assert paper["cats"] == "SSRN Electronic Journal (preprint)" and paper["authors"] == "B. Author"
    assert collect.openalex_paper({"display_name": "", "publication_date": _today()}) is None


def test_sources_are_merged_deduplicated_and_remembered(collect, monkeypatch, capsys) -> None:
    def results(url):
        if "cites" in url:
            return [_work("Earnings Calls and LLM Rankings", "https://doi.org/10.48550/arxiv.2612.00001")]
        return [
            _work("NoLBERT Calls It", "https://doi.org/10.2139/ssrn.9"),
            _work("Old paper", "10.1/old", days_ago=60),
        ]

    calls = _install_network(monkeypatch, collect, results)
    assert collect.main([]) == 0
    out = capsys.readouterr().out
    assert "Nye papers siste 21 dager: 2" in out  # arXiv paper seen twice (arXiv + citation) prints once
    assert out.count("Earnings Calls and LLM Rankings") == 1 and "NoLBERT Calls It" in out
    assert "Old paper" not in out
    assert "Tema: earnings-reaksjon" in out or "siterer-nøkkelartikler" in out
    assert any("cites%3AW1" in url for url in calls)
    assert all("mailto" not in url for url in calls)  # no personal data in requests

    assert collect.main([]) == 0
    assert "Nye papers siste 21 dager: 0" in capsys.readouterr().out


def test_a_failing_source_is_reported(collect, monkeypatch, capsys) -> None:
    _install_network(monkeypatch, collect, lambda url: [], fail_openalex=True)
    assert collect.main(["--sources", "openalex,citations"]) == 0
    out = capsys.readouterr().out
    assert "FEILET-temaer:" in out and "ssrn-nber-llm" in out and "siterer-nøkkelartikler" in out
    assert "Kilder: citations, openalex" in out
