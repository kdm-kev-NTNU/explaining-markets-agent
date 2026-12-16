"""Queue 22: embeddings of call facts and previews (Jansen ch. 16).

Research-only (the `ml` extra: numpy, openai, python-dotenv). Plan frozen in
stacker_live_plan.md before any embedding was fetched.

- Model text-embedding-3-small, facts joined and previews cut at 30,000 chars.
- Cached per quarter in data/embeddings/<quarter>.npz (gitignored), so each
  text is embedded once.
- 22A: rank(cos(facts, preview)) in the same event; no preview → 0.5.
- 22B: rank(cos(facts now, facts of the same ticker last quarter)); none → 0.5.
"""

from __future__ import annotations

import argparse
import sys
import time
from collections.abc import Mapping, Sequence
from pathlib import Path

import numpy as np

from em_research import archive as archive_mod
from em_research import paths, preview_factors, text_features
from em_research import trial_ledger as ledger
from em_research import validation_hygiene as hygiene

MODEL = "text-embedding-3-small"
DIM = 1536
MAX_CHARS = 30_000
BATCH = 96
BATCH_CHARS = 600_000  # about 150k tokens; the API caps a request at 300k
REPO = paths.REPO
CACHE_DIR = REPO / "data" / "embeddings"
QUARTERS = ("2025Q4", "2026Q1", "2026Q2", "2026Q3", "2026Q4")
FAMILY = "22"
PLAN = "research/plans/stacker_live_plan.md"
MISSING = 0.5


def _client():
    from dotenv import dotenv_values
    from openai import OpenAI

    env = dotenv_values(REPO / "agent" / ".env")
    return OpenAI(api_key=env.get("OPENAI_API_KEY"), base_url=env.get("OPENAI_BASE_URL") or None)


def embed_texts(client, texts: Sequence[str]) -> tuple[np.ndarray, int]:
    """Embed in batches with retries. Returns (n × DIM float32, tokens used)."""
    out = np.zeros((len(texts), DIM), dtype=np.float32)
    tokens = 0
    batches: list[tuple[int, list[str]]] = []
    start, chunk, chars = 0, [], 0
    for i, text in enumerate(texts):
        text = text[:MAX_CHARS] if text.strip() else " "
        if chunk and (len(chunk) >= BATCH or chars + len(text) > BATCH_CHARS):
            batches.append((start, chunk))
            start, chunk, chars = i, [], 0
        chunk.append(text)
        chars += len(text)
    if chunk:
        batches.append((start, chunk))
    for start, chunk in batches:
        for attempt in range(5):
            try:
                response = client.embeddings.create(model=MODEL, input=chunk)
                break
            except Exception as exc:  # rate limit or transient error
                if attempt == 4:
                    raise
                print(f"[retry] batch {start}: {exc}", file=sys.stderr)
                time.sleep(2**attempt)
        for item in response.data:
            out[start + item.index] = np.asarray(item.embedding, dtype=np.float32)
        tokens += response.usage.total_tokens
    return out, tokens


def build_cache(archive_dir: Path, quarter: str, client=None, cache_dir: Path = CACHE_DIR) -> Path:
    target = cache_dir / f"{quarter}.npz"
    if target.exists():
        return target
    path = archive_dir / f"EARNINGS_RELEASE_{quarter}.jsonl.gz"
    facts = text_features.load_facts(path)
    previews = preview_factors.load_previews(path)
    event_ids = sorted(set(facts) | set(previews))
    client = client or _client()
    facts_ids = [e for e in event_ids if e in facts]
    prev_ids = [e for e in event_ids if e in previews]
    facts_vecs, t1 = embed_texts(client, [" ".join(facts[e]) for e in facts_ids])
    prev_vecs, t2 = (
        embed_texts(client, [previews[e] for e in prev_ids]) if prev_ids else (np.zeros((0, DIM), np.float32), 0)
    )
    cache_dir.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        target,
        facts_ids=np.asarray(facts_ids),
        facts=facts_vecs,
        preview_ids=np.asarray(prev_ids),
        preview=prev_vecs,
    )
    print(f"embedded {quarter}: facts={len(facts_ids)} previews={len(prev_ids)} tokens={t1 + t2}")
    return target


def load_cache(quarter: str, cache_dir: Path = CACHE_DIR) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:
    data = np.load(cache_dir / f"{quarter}.npz")
    facts = {str(e): v for e, v in zip(data["facts_ids"], data["facts"])}
    preview = {str(e): v for e, v in zip(data["preview_ids"], data["preview"])}
    return facts, preview


def cosine(a: np.ndarray | None, b: np.ndarray | None) -> float | None:
    if a is None or b is None:
        return None
    na, nb = float(np.linalg.norm(a)), float(np.linalg.norm(b))
    if na == 0 or nb == 0:
        return None
    return float(a @ b) / (na * nb)


def previous_quarter(quarter: str) -> str | None:
    index = QUARTERS.index(quarter)
    return QUARTERS[index - 1] if index > 0 else None


def ticker_facts(archive_dir: Path, quarter: str, facts: Mapping[str, np.ndarray]) -> dict[str, np.ndarray]:
    """ticker → facts embedding (the latest event of that ticker in the quarter)."""
    rows = archive_mod.load_rows(archive_dir / f"EARNINGS_RELEASE_{quarter}.jsonl.gz")
    rows = sorted(rows, key=lambda r: r.event_datetime or "")
    return {r.ticker: facts[r.event_id] for r in rows if r.event_id in facts}


def cos_features(
    rows: Sequence[archive_mod.ArchiveRow],
    facts: Mapping[str, np.ndarray],
    preview: Mapping[str, np.ndarray],
    prior: Mapping[str, np.ndarray],
) -> tuple[list[float | None], list[float | None]]:
    """(cos facts↔preview, cos facts↔same ticker last quarter) per row."""
    a = [cosine(facts.get(r.event_id), preview.get(r.event_id)) for r in rows]
    b = [cosine(facts.get(r.event_id), prior.get(r.ticker)) for r in rows]
    return a, b


def _rank_or_missing(values: Sequence[float | None]) -> list[float]:
    indexed = [(i, float(v)) for i, v in enumerate(values) if v is not None]
    out = [MISSING] * len(values)
    if indexed:
        ranks = archive_mod.percentile_ranks([v for _, v in indexed])
        for (i, _), r in zip(indexed, ranks, strict=True):
            out[i] = r
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Queue 22 embeddings.")
    parser.add_argument("--archive-dir", type=Path, default=REPO / "data" / "archive")
    parser.add_argument("--build", action="store_true", help="Fetch and cache embeddings (costs API tokens)")
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--n-boot", type=int, default=hygiene.DEFAULT_BOOTSTRAP)
    parser.add_argument("--ledger", type=Path, default=ledger.LEDGER_PATH)
    parser.add_argument("--cache-dir", type=Path, default=ledger.PREDICTIONS_DIR)
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if args.build:
        client = _client()
        for quarter in QUARTERS:
            build_cache(args.archive_dir, quarter, client)
    if not args.run:
        return 0
    for quarter in QUARTERS:
        path = args.archive_dir / f"EARNINGS_RELEASE_{quarter}.jsonl.gz"
        rows = archive_mod.load_rows(path)
        y, surprise, rows = archive_mod.with_percentiles(rows)
        facts, preview = load_cache(quarter)
        prev_q = previous_quarter(quarter)
        prior = ticker_facts(args.archive_dir, prev_q, load_cache(prev_q)[0]) if prev_q else {}
        a, b = cos_features(rows, facts, preview, prior)
        preds: dict[str, list[float]] = {}
        if any(v is not None for v in a):
            preds["22A"] = _rank_or_missing(a)
        if any(v is not None for v in b):
            preds["22B"] = _rank_or_missing(b)
        print(
            f"archive={path.name} with_preview_cos={sum(v is not None for v in a)} with_prior_cos={sum(v is not None for v in b)}"
        )
        if not preds:
            continue
        ledger.run_and_record(
            archive_path=path,
            event_ids=[r.event_id for r in rows],
            tickers=[r.ticker for r in rows],
            times=[archive_mod.parse_datetime(r.event_datetime) for r in rows],
            y=y,
            surprise=surprise,
            predictions_by_trial=preds,
            family=FAMILY,
            plan=PLAN,
            n_boot=args.n_boot,
            record=args.record,
            ledger_path=args.ledger,
            cache_dir=args.cache_dir,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
