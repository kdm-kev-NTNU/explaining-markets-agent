"""Command-line entry points and the archive API client (network mocked)."""

from __future__ import annotations

import io
import json
import urllib.error
from pathlib import Path

import pytest

from em_research import archive as archive_mod
from em_research import edge_decay, replay_score, winsorize
from tests.helpers import add_baselines, write_timed_archive


class _Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc) -> None:
        self.close()


def test_list_quarters_sends_the_key_and_returns_raw_json(monkeypatch) -> None:
    seen = {}

    def fake_urlopen(request, timeout):
        seen["url"], seen["key"] = request.full_url, request.headers.get("X-api-key")
        return _Response(json.dumps({"files": [{"quarter": "2026Q4"}]}).encode())

    monkeypatch.setattr(archive_mod.urllib.request, "urlopen", fake_urlopen)
    assert archive_mod.list_quarters(api_base="https://api.test/v1/", api_key="k") == {"files": [{"quarter": "2026Q4"}]}
    assert seen == {"url": "https://api.test/v1/archive", "key": "k"}
    monkeypatch.delenv("EM_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="EM_API_KEY"):
        archive_mod.list_quarters()


def test_download_follows_the_signed_url(monkeypatch, tmp_path: Path) -> None:
    def fake_urlopen(request, timeout):
        if isinstance(request, str):
            return _Response(b"gzip-bytes")
        return _Response(
            json.dumps({"url": "https://signed.test/f", "filename": "EARNINGS_RELEASE_2026Q4.jsonl.gz"}).encode()
        )

    monkeypatch.setattr(archive_mod.urllib.request, "urlopen", fake_urlopen)
    target = archive_mod.download_quarter("2026Q4", dest_dir=tmp_path, api_key="k")
    assert target == tmp_path / "EARNINGS_RELEASE_2026Q4.jsonl.gz" and target.read_bytes() == b"gzip-bytes"


def test_download_reports_api_errors(monkeypatch, tmp_path: Path) -> None:
    def denied(request, timeout):
        raise urllib.error.HTTPError("u", 403, "Forbidden", {}, io.BytesIO(b"no access"))

    monkeypatch.setattr(archive_mod.urllib.request, "urlopen", denied)
    with pytest.raises(RuntimeError, match="403"):
        archive_mod.download_quarter("2026Q4", dest_dir=tmp_path, api_key="k")
    monkeypatch.setattr(archive_mod.urllib.request, "urlopen", lambda r, timeout: _Response(b"{}"))
    with pytest.raises(RuntimeError, match="signed url"):
        archive_mod.download_quarter("2026Q4", dest_dir=tmp_path, api_key="k")


def test_archive_cli_summarises_a_local_file(tmp_path: Path, capsys) -> None:
    path = write_timed_archive(tmp_path / "a.jsonl.gz", n=10)
    assert archive_mod.main(["--path", str(path)]) == 0
    out = capsys.readouterr().out
    assert "rows=10" in out and "with_event_datetime=10" in out
    with pytest.raises(SystemExit):
        archive_mod.main([])


def test_winsorize_cli_describes_each_quarter(tmp_path: Path, capsys) -> None:
    path = write_timed_archive(tmp_path / "a.jsonl.gz", n=40)
    assert winsorize.main(["--archive", str(path)]) == 0
    out = capsys.readouterr().out
    assert "quarter=2026Q3 rows=40" in out and "vol_over_move n=40" in out and "skew_25d n=0" in out
    assert winsorize.main([]) == 0


def test_edge_decay_report_and_cli(tmp_path: Path, capsys) -> None:
    for quarter, seed in (("2026Q3", 1), ("2026Q4", 2)):
        add_baselines(write_timed_archive(tmp_path / f"EARNINGS_RELEASE_{quarter}.jsonl.gz", n=150, seed=seed))
    lines, alarms = edge_decay.report(tmp_path, tmp_path / "missing.csv")
    assert any(line.startswith("| test/llm") for line in lines) and set(alarms) == {"test/llm"}
    assert "(ingen leaderboard-historikk)" in lines
    report = tmp_path / "edge.md"
    code = edge_decay.main(
        ["--archive-dir", str(tmp_path), "--leaderboard", str(tmp_path / "x.csv"), "--write", str(report)]
    )
    assert code in (0, 1) and report.read_text(encoding="utf-8").startswith("# Kø 30")
    capsys.readouterr()


def test_edge_decay_summarises_leaderboard_history(tmp_path: Path) -> None:
    csv = tmp_path / "lb.csv"
    csv.write_text(
        "captured_at,period,rank,total,score\n"
        "2026-11-27T00:00:00Z,2026Q4,170,390,0.046\n"
        "2026-12-16T00:00:00Z,2026Q4,162,392,0.056\n",
        encoding="utf-8",
    )
    line = edge_decay.leaderboard_summary(csv)[0]
    assert "0.0460" in line and "0.0560" in line and "rang 170 → 162 av 392" in line


def test_replay_score_cli(tmp_path: Path, capsys) -> None:
    archive = write_timed_archive(tmp_path / "a.jsonl.gz", n=40)
    rows = archive_mod.load_rows(archive)
    run = tmp_path / "live__run1.jsonl"
    with run.open("w", encoding="utf-8") as handle:
        for i, row in enumerate(rows):
            trace = {"ticker": row.ticker, "source": "llm", "p_llm": (i % 10) / 10, "p_final": 0.5}
            handle.write(json.dumps({"event_id": row.event_id, "error": None, "traces": [trace]}) + "\n")
    assert replay_score.main(["--archive", str(archive), str(run), "--n-boot", "50"]) == 0
    assert "Felles events med utfall: 40" in capsys.readouterr().out
