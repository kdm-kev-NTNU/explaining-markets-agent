"""Event materials → the text the model reads.

The bundle behind ``information_url`` holds the call facts, the earnings
preview and the option-implied statistics. This module formats them into one
prompt section, keeps a long preview within budget without losing its
ranking anchors (scenario grid, catalysts, trading setup), states which inputs
are missing, and turns the option statistics into a short signal.
"""

from __future__ import annotations

import re

FACTS_ID = "earnings-call-facts"
PREVIEW_ID = "earnings-preview"
OPTION_STATS_ID = "option-implied-stats"

PREVIEW_MAX_CHARS = 8000
OTHER_ITEM_MAX_CHARS = 2000

# Per-section budgets for compress_preview. The preview (built with
# Anthropic's earnings-preview skill) has a fixed shape: consensus
# estimates, ranked key metrics, a bull/base/bear scenario grid with an
# estimated stock reaction per scenario, a catalyst checklist, and a
# trading setup with positioning. The scenario grid, the thresholds, and
# the reaction history are the ranking anchors; the consensus table is
# the longest section and mostly restates what the earnings-surprise
# benchmark already scores. Budgets express that value ranking: sections
# are never expanded, only trimmed — and if the trimmed whole still
# exceeds PREVIEW_MAX_CHARS, every budget is scaled down uniformly.
_PREVIEW_SECTION_BUDGETS: tuple[tuple[re.Pattern, int], ...] = (
    (re.compile(r"scenario", re.I), 2200),
    (re.compile(r"catalyst", re.I), 1600),
    (re.compile(r"trading", re.I), 1300),
    (re.compile(r"key metric|metrics to watch", re.I), 1600),
    (re.compile(r"historical|reaction history", re.I), 1000),
    (re.compile(r"operationally|requires", re.I), 800),
    (re.compile(r"consensus|estimate", re.I), 800),
    (re.compile(r"caveat", re.I), 500),
)
_PREVIEW_DEFAULT_BUDGET = 1200
_PREVIEW_INTRO_BUDGET = 400
_PREVIEW_FLOOR_BUDGET = 150
_SECTION_TRIM_MARKER = "\n[section trimmed]"
_PREVIEW_COMPRESSED_MARKER = "\n[preview compressed]"


def _split_preview_sections(text: str) -> tuple[list[str], bool]:
    """Markdown split into an intro chunk plus one chunk per ## header.

    Returns (chunks, had_intro). h1 titles are not section breaks, so they
    stay part of the intro.
    """
    headers = list(re.finditer(r"(?m)^#{2,6}[ \t]+\S.*$", text))
    if not headers:
        return [text], False
    had_intro = headers[0].start() > 0
    chunks = [text[: headers[0].start()]] if had_intro else []
    for i, h in enumerate(headers):
        end = headers[i + 1].start() if i + 1 < len(headers) else len(text)
        chunks.append(text[h.start() : end])
    return chunks, had_intro


def _section_budget(chunk: str) -> int:
    """Budget for one section chunk, matched on its header line."""
    header = chunk.splitlines()[0] if chunk else ""
    for pattern, budget in _PREVIEW_SECTION_BUDGETS:
        if pattern.search(header):
            return budget
    return _PREVIEW_DEFAULT_BUDGET


def _trim_section(chunk: str, budget: int) -> str:
    """Trim one section in place, marking the cut so the model knows."""
    budget = max(len(_SECTION_TRIM_MARKER) + 1, budget)
    if len(chunk) <= budget:
        return chunk
    return chunk[: budget - len(_SECTION_TRIM_MARKER)].rstrip() + _SECTION_TRIM_MARKER


def compress_preview(text: str, budget: int = PREVIEW_MAX_CHARS) -> str:
    """Keep a long preview within `budget` chars without losing its
    highest-value sections.

    Unstructured text (no ## headers) falls back to a plain head-cut.
    Structured previews keep every section header, spending the budget
    where the ranking signal lives (scenario grid > catalysts > trading
    setup > key metrics) instead of cutting the tail — a head-cut on the
    fixed preview shape would delete exactly the scenario and trading
    sections the prompt weighs most.
    """
    if len(text) <= budget:
        return text
    chunks, had_intro = _split_preview_sections(text)
    if len(chunks) < 2:
        return text[:budget].rstrip() + "\n[preview truncated]"
    # Join separators count against the budget, so the joined result
    # respects it exactly.
    budget = max(500, budget - (len(chunks) - 1) * 2)
    sized: list[str] = []
    budgets: list[int] = []
    for i, chunk in enumerate(chunks):
        b = _PREVIEW_INTRO_BUDGET if (had_intro and i == 0) else _section_budget(chunk)
        budgets.append(b)
        sized.append(_trim_section(chunk, b))
    total = sum(len(c) for c in sized)
    if total > budget:
        # Over budget: cut the LEAST valuable sections first (smallest budget
        # = lowest value), preserving the scenario/catalyst/trading budgets
        # as long as the arithmetic allows. A uniform scale-down would dilute
        # exactly the sections the prompt weighs most.
        over = total - budget
        for i in sorted(range(len(budgets)), key=lambda j: budgets[j]):
            actual = len(sized[i])
            if actual <= _PREVIEW_FLOOR_BUDGET:
                continue  # this section holds nothing worth cutting
            take = min(actual - _PREVIEW_FLOOR_BUDGET, over)
            budgets[i] = actual - take
            sized[i] = _trim_section(chunks[i], budgets[i])
            over -= take
            if over <= 0:
                break
        joined = "\n\n".join(sized)
        if len(joined) > budget:
            # Pathological section count: floors alone exceed the budget.
            joined = joined[: max(0, budget - len(_PREVIEW_COMPRESSED_MARKER))].rstrip()
            return joined + _PREVIEW_COMPRESSED_MARKER
    return "\n\n".join(sized)


def _percent(block: object) -> str | None:
    """A `{value, status}` statistic as a percentage, or None if unavailable."""
    if not isinstance(block, dict) or block.get("status") != "ok":
        return None
    value = block.get("value")
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return f"{value * 100:+.1f}" if value < 0 else f"{value * 100:.1f}"


def _format_option_stats(stats: dict) -> str | None:
    volatility = _percent(stats.get("implied_earnings_volatility"))
    if volatility is None:
        return None
    lines = [
        f"- Implied earnings volatility: {volatility}% (the standard deviation of the "
        "stock's move on this release that option prices imply)",
    ]
    move = _percent(stats.get("implied_absolute_earnings_move"))
    if move is not None:
        lines.append(
            f"- Implied absolute move: {move}% (the size of move options price in; "
            "it says nothing about direction)"
        )
    skew = _percent(stats.get("skew_25_delta"))
    if skew is not None:
        lines.append(
            f"- 25-delta skew: {skew} volatility points (call minus put implied "
            "volatility; negative means downside protection is priced richer)"
        )
    else:
        lines.append("- 25-delta skew: unavailable (options too thinly traded)")
    as_of = stats.get("as_of")
    header = "Option-market expectations, measured before the release"
    if isinstance(as_of, str) and as_of:
        header += f" (as of {as_of})"
    return header + ":\n" + "\n".join(lines)


def stat_value(bundle: dict, field: str) -> float | None:
    """Raw numeric value for an option-stats field, None if missing/not-ok."""
    items = bundle.get("items") if isinstance(bundle, dict) else None
    if not isinstance(items, list):
        return None
    for item in items:
        if isinstance(item, dict) and item.get("id") == OPTION_STATS_ID:
            stats = item.get("content")
            if isinstance(stats, dict):
                block = stats.get(field)
                if isinstance(block, dict) and block.get("status") == "ok":
                    v = block.get("value")
                    if isinstance(v, (int, float)) and not isinstance(v, bool):
                        return float(v)
    return None


def option_stats_signal(bundle: dict) -> str:
    """Deterministic one-line summary of the option signal for the prompt."""
    vol = stat_value(bundle, "implied_earnings_volatility")
    move = stat_value(bundle, "implied_absolute_earnings_move")
    skew = stat_value(bundle, "skew_25_delta")
    parts = []
    if vol is not None:
        parts.append(f"implied earnings volatility {vol * 100:.1f}%")
    if move is not None:
        parts.append(f"implied absolute move {move * 100:.1f}%")
    if skew is not None:
        direction = "negatively loaded (market prices richer downside protection)" if skew < 0 else "positively loaded"
        parts.append(f"25-delta skew {skew * 100:+.1f} vol-points — {direction}")
    if not parts:
        return "Option data: unavailable for this event."
    return "Option-market expectations, measured BEFORE the release: " + "; ".join(parts) + "."


_PREVIEW_IMPLIED_MOVE = re.compile(
    r"implied\s+(?:earnings\s+)?move|options?[- ]implied|straddle|options?\s+(?:are\s+)?pric",
    re.I,
)


def materials_coverage(bundle: object) -> str:
    """Deterministic note on which inputs arrived, for the user prompt.

    Missing preview or option stats is said explicitly so the model does not
    fill the gap with a ticker prior. When the preview already quotes an
    option-implied move, the note says not to count that size twice.
    """
    items = bundle.get("items") if isinstance(bundle, dict) else None
    by_id = {
        i.get("id"): i for i in (items if isinstance(items, list) else []) if isinstance(i, dict)
    }
    preview = (by_id.get(PREVIEW_ID) or {}).get("content")
    has_preview = isinstance(preview, str) and bool(preview.strip())
    has_stats = stat_value(bundle if isinstance(bundle, dict) else {}, "implied_earnings_volatility") is not None
    has_facts = bool(_plain_lines((by_id.get(FACTS_ID) or {}).get("content")))

    missing = [
        name
        for name, present in (
            ("pre-release research note", has_preview),
            ("option-market statistics", has_stats),
            ("earnings-call facts", has_facts),
        )
        if not present
    ]
    lines = ["Materials missing: " + ", ".join(missing) + "." if missing else "Materials missing: none."]
    if not has_preview and not has_stats:
        lines.append(
            "No pre-release prior arrived. Rank from the call facts alone and stay near "
            "the middle unless the facts are lopsided. Do not substitute general knowledge "
            "of the company for the missing prior."
        )
    elif has_preview and has_stats and _PREVIEW_IMPLIED_MOVE.search(preview):
        lines.append(
            "The research note already quotes an option-implied move. Use the option "
            "statistics for direction (skew) only; do not count the size of the move again."
        )
    return "\n".join(lines)


def _plain_lines(content: object) -> list[str]:
    """Text lines from arbitrary JSON content.

    A stats object is not a string or a list of strings. Reading it as one
    must not raise and must not drop the rest of the bundle. Objects and
    empty values contribute no lines.
    """
    if isinstance(content, str):
        text = content.strip()
        return [text] if text else []
    if isinstance(content, bool) or content is None:
        return []
    if isinstance(content, (int, float)):
        return [str(content)]
    if isinstance(content, list):
        lines: list[str] = []
        for element in content:
            lines.extend(_plain_lines(element))
        return lines
    return []


_SCENARIO_ROW = re.compile(r"^[\s|*#>\-_]*(bull|base|bear)\b", re.I)
SCENARIO_ROW_MAX_CHARS = 300


def extract_scenario_grid(preview: str) -> list[str]:
    """Bull/base/bear rows from the preview, verbatim, first of each kind.

    Works for markdown table rows and bullet lines. Extracted before
    compression so the grid survives even when the preview is cut.
    """
    rows: dict[str, str] = {}
    for line in preview.splitlines():
        match = _SCENARIO_ROW.match(line)
        if not match:
            continue
        kind = match.group(1).lower()
        if kind in rows:
            continue
        body = line[match.start(1):].replace("**", "").strip().strip("|")
        cells = [c.strip() for c in body.split("|")]
        rows[kind] = " | ".join(c for c in cells if c)[:SCENARIO_ROW_MAX_CHARS]
    return [rows[k] for k in ("bull", "base", "bear") if k in rows]


def format_materials(bundle: object) -> str:
    """Turn the event's bundle into the text the model reads.

    Items are found by `id`, so arrival order does not matter. Unknown text
    items are included; non-text unknowns are skipped. Order is prior first
    (option surface, then preview), then realization (call facts), so the
    model sees the priced distribution before what was said.
    """
    if not isinstance(bundle, dict):
        return ""
    raw_items = bundle.get("items")
    items = [i for i in raw_items if isinstance(i, dict)] if isinstance(raw_items, list) else []
    by_id = {i.get("id"): i for i in items}
    sections: list[str] = []

    stats = (by_id.get(OPTION_STATS_ID) or {}).get("content")
    if isinstance(stats, dict):
        formatted = _format_option_stats(stats)
        if formatted:
            sections.append(formatted)

    preview = (by_id.get(PREVIEW_ID) or {}).get("content")
    if isinstance(preview, str) and preview.strip():
        grid = extract_scenario_grid(preview)
        if grid:
            sections.append(
                "Scenario grid from the research note (extracted verbatim):\n" + "\n".join(grid)
            )
        text = compress_preview(preview)
        sections.append(
            "Research note written BEFORE the release (expectations, not results):\n" + text
        )

    for item in items:
        if item.get("id") in (FACTS_ID, PREVIEW_ID, OPTION_STATS_ID):
            continue
        lines = _plain_lines(item.get("content"))
        if lines:
            label = item.get("id") or item.get("kind") or "item"
            text = "\n".join(lines)[:OTHER_ITEM_MAX_CHARS]
            sections.append(f"Additional material ({label}):\n{text}")

    fact_lines = _plain_lines((by_id.get(FACTS_ID) or {}).get("content"))
    if fact_lines:
        sections.append(
            "Facts from the earnings call:\n"
            + "\n".join(f"{n}. {fact}" for n, fact in enumerate(fact_lines, start=1))
        )

    return "\n\n".join(sections)
