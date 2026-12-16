"""Queue 22 embeddings with a fake client: batching, retries, cache and cosine features."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from em_research import archive as archive_mod
from em_research import embeddings as emb
from tests.helpers import write_timed_archive


class FakeEmbeddings:
    """Deterministic vectors from text length; fails the first call when asked to."""

    def __init__(self, fail_first: bool = False) -> None:
        self.calls: list[list[str]] = []
        self.fail_first = fail_first

    def create(self, *, model: str, input: list[str]):
        if self.fail_first:
            self.fail_first = False
            raise RuntimeError("rate limited")
        self.calls.append(list(input))
        data = [
            SimpleNamespace(index=i, embedding=[float(len(text) % 7 + 1)] + [0.0] * (emb.DIM - 1))
            for i, text in enumerate(input)
        ]
        return SimpleNamespace(data=data, usage=SimpleNamespace(total_tokens=len(input)))


def _client(fail_first: bool = False) -> SimpleNamespace:
    return SimpleNamespace(embeddings=FakeEmbeddings(fail_first))


def test_batches_respect_count_and_character_budgets(monkeypatch) -> None:
    monkeypatch.setattr(emb, "BATCH", 3)
    monkeypatch.setattr(emb, "BATCH_CHARS", 25)
    client = _client()
    vectors, tokens = emb.embed_texts(client, ["a" * 10, "b" * 10, "c" * 10, "d", "e", "f", "  "])
    assert vectors.shape == (7, emb.DIM) and tokens == 7
    assert [len(batch) for batch in client.embeddings.calls] == [2, 3, 2]
    assert client.embeddings.calls[-1][-1] == " "  # blank text is sent as one space


def test_a_transient_error_is_retried(monkeypatch) -> None:
    monkeypatch.setattr(emb.time, "sleep", lambda _s: None)
    vectors, _ = emb.embed_texts(_client(fail_first=True), ["x", "y"])
    assert vectors[:, 0].tolist() == [2.0, 2.0]


def test_cache_round_trip(tmp_path: Path) -> None:
    write_timed_archive(tmp_path / "EARNINGS_RELEASE_2026Q3.jsonl.gz", n=12)
    target = emb.build_cache(tmp_path, "2026Q3", client=_client(), cache_dir=tmp_path / "cache")
    assert emb.build_cache(tmp_path, "2026Q3", client=None, cache_dir=tmp_path / "cache") == target  # cached
    facts, preview = emb.load_cache("2026Q3", tmp_path / "cache")
    assert len(facts) == 12 and len(preview) == 12
    by_ticker = emb.ticker_facts(tmp_path, "2026Q3", facts)
    assert set(by_ticker) == {f"T{i}" for i in range(12)}


def test_cosine_and_features() -> None:
    a, b = np.array([1.0, 0.0]), np.array([0.0, 2.0])
    assert emb.cosine(a, a) == pytest.approx(1.0)
    assert emb.cosine(a, b) == pytest.approx(0.0)
    assert emb.cosine(a, None) is None and emb.cosine(a, np.zeros(2)) is None
    rows = [
        archive_mod.ArchiveRow("e1", "T1", 0.0, 0.0, None, None),
        archive_mod.ArchiveRow("e2", "T2", 0.0, 0.0, None, None),
    ]
    first, second = emb.cos_features(rows, {"e1": a, "e2": a}, {"e1": a}, {"T2": b})
    assert first == [pytest.approx(1.0), None] and second == [None, pytest.approx(0.0)]
    low, high = archive_mod.percentile_ranks([0.3, 0.9])
    assert emb._rank_or_missing([0.3, None, 0.9]) == [low, emb.MISSING, high]
    assert emb._rank_or_missing([None]) == [emb.MISSING]


def test_previous_quarter() -> None:
    assert emb.previous_quarter("2026Q1") == "2025Q4"
    assert emb.previous_quarter("2025Q4") is None
