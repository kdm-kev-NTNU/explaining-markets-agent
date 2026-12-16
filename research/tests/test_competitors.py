"""Competitive landscape: standings parsing, baselines table, card buckets. Network mocked."""

from __future__ import annotations

import io
import json
from pathlib import Path

from em_research import competitors


def _raw(rank: int, name: str, score: float | None, *, baseline: bool = False, card: bool = False) -> dict:
    metrics = {} if score is None else {"delta_r_squared_imputed": score}
    return {
        "rank": rank,
        "public_name": name,
        "metrics": metrics,
        "n_obs": 2800,
        "baseline": baseline,
        "has_model_card": card,
    }


PAYLOAD = {
    "rows": [
        _raw(1, "alpha", 0.21, card=True),
        _raw(2, "beta", 0.20, card=True),
        _raw(3, "Gemini 4 Argon (high) — Summary + Preview", 0.143, baseline=True),
        _raw(4, "gamma", 0.15),
        _raw(5, "Kimi K3 — Summary", 0.066, baseline=True),
        _raw(6, competitors.OURS, 0.056),
        _raw(7, "no score", None),
    ]
}


def test_rows_are_parsed_and_unscored_rows_dropped() -> None:
    rows = competitors.parse_rows(PAYLOAD)
    assert [r.rank for r in rows] == [1, 2, 3, 4, 5, 6]
    ours = rows[-1]
    assert competitors.participant_rank(rows, ours) == 4  # two baselines ranked above us do not count


def test_distribution_reports_our_place_without_other_names() -> None:
    text = "\n".join(competitors.distribution(competitors.parse_rows(PAYLOAD)))
    assert "Deltakere: 4, baselines: 2." in text
    assert "plass 4 av 4 deltakere" in text and "Topp 30 med offentlig modellkort: 2 av 4." in text
    assert "alpha" not in text and "beta" not in text


def test_baseline_names_are_split_into_model_effort_inputs() -> None:
    lines = competitors.baseline_table(competitors.parse_rows(PAYLOAD))
    assert "| 3 | 0.1430 | Gemini 4 Argon | high | Summary + Preview |" in lines
    assert "| 5 | 0.0660 | Kimi K3 | – | Summary |" in lines


def test_cards_are_summarised_by_participant_bucket(tmp_path: Path) -> None:
    cards_csv = tmp_path / "cards.csv"
    cards_csv.write_text(
        "rank,approach,models,learning,architecture,prediction\n"
        "1,Hybrid,GPT-6.x;boosted trees,fine-tuned,ensemble,weighted / learned ensemble\n"
        "2,LLM / GenAI,GPT-6.x,zero-shot / prompted,single-pass,direct LLM score\n"
        "3,LLM / GenAI,Gemini,zero-shot / prompted,single-pass,direct LLM score\n",
        encoding="utf-8",
    )
    rows = competitors.parse_rows(PAYLOAD)
    lines = competitors.summarise_cards(competitors.load_cards(cards_csv), rows)
    assert lines[0].startswith("| Felt | Verdi | topp 10 (n=2)")  # the baseline row (rank 3) is skipped
    assert "| models | GPT-6.x | 100% | – | – | – |" in lines
    assert "| approach | Hybrid | 50% | – | – | – |" in lines


def test_cli_fetches_and_writes_the_report(monkeypatch, tmp_path: Path, capsys) -> None:
    class _Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            self.close()

    seen = {}

    def fake_urlopen(request, timeout):
        seen["url"] = request.full_url
        return _Resp(json.dumps(PAYLOAD).encode())

    monkeypatch.setattr(competitors.urllib.request, "urlopen", fake_urlopen)
    out = tmp_path / "report.md"
    assert competitors.main(["--period", "2026q4", "--write", str(out)]) == 0
    assert seen["url"].endswith("/2026Q4.json")
    assert out.read_text(encoding="utf-8").startswith("# Konkurranselandskap 2026q4")
    capsys.readouterr()
