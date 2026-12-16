"""Materials formatting: every item reaches the prompt, previews stay within budget."""

from __future__ import annotations

from bundles import BUNDLE, FACTS_ITEM, PREVIEW, PREVIEW_ITEM, STATS, STATS_ITEM, make_bundle

from explaining_markets import materials


def test_every_item_reaches_the_prompt_under_its_own_label() -> None:
    text = materials.format_materials(BUNDLE)
    assert "1. Revenue rose 12% year over year." in text
    assert "2. Full-year guidance was raised." in text
    assert "Implied earnings volatility: 8.5%" in text
    assert "Implied absolute move: 6.8%" in text
    assert "25-delta skew: -4.1 volatility points" in text
    assert "as of 2026-10-05T19:36:12Z" in text
    assert "## Consensus Estimates" in text
    # The raw envelope is not pasted in.
    for noise in ("schema_version", "media_type", "generated_at", '"kind"'):
        assert noise not in text


def test_items_are_found_by_id_not_by_position() -> None:
    shuffled = materials.format_materials(make_bundle(STATS_ITEM, PREVIEW_ITEM, FACTS_ITEM))
    assert shuffled == materials.format_materials(BUNDLE)


def test_a_long_preview_never_costs_the_facts_or_the_statistics() -> None:
    """A long preview is truncated in place; option stats and call facts still
    reach the prompt. Prior (stats, preview) comes before realization (facts)."""
    long_preview = {**PREVIEW_ITEM, "content": "# Preview\n" + "x" * 50_000}
    text = materials.format_materials(make_bundle(FACTS_ITEM, long_preview, STATS_ITEM))
    assert "1. Revenue rose 12% year over year." in text
    assert "Implied earnings volatility: 8.5%" in text
    assert "[preview truncated]" in text
    assert text.index("Implied earnings volatility") < text.index("[preview truncated]")
    assert text.index("[preview truncated]") < text.index("Facts from the earnings call")
    kept = materials.PREVIEW_MAX_CHARS - len("# Preview\n")
    assert "x" * kept in text and "x" * (kept + 1) not in text


def _preview_section(title: str, sentinel: str, filler: int) -> str:
    return f"{title}\n{sentinel}\n" + "z" * filler + "\n"


LONG_STRUCTURED_PREVIEW = (
    "# ACME (ACME) — Q3 FY2026 Earnings Preview\nWritten by Claude Code before the release\n\n"
    + _preview_section("## 1. Consensus Estimates", "CONSENSUS_SENTINEL", 3000)
    + _preview_section("## 2. Key Metrics to Watch (ranked)", "KEY_METRICS_SENTINEL", 2000)
    + _preview_section("## 3. Scenario Analysis", "SCENARIO_SENTINEL", 2000)
    + _preview_section("## 4. Catalyst Checklist", "CATALYST_SENTINEL", 1500)
    + _preview_section("## 5. Trading Setup", "TRADING_SENTINEL", 1500)
    + _preview_section("### Caveats", "CAVEATS_SENTINEL", 800)
)


def test_a_long_structured_preview_spends_the_budget_where_the_signal_lives() -> None:
    """Every section header survives compression; the scenario grid and
    catalyst checklist — the ranking anchors — keep (near-)full length
    while the consensus table (which restates what the surprise benchmark
    already scores) is cut hardest, and the budget holds exactly."""
    compressed = materials.compress_preview(LONG_STRUCTURED_PREVIEW)
    assert len(compressed) <= materials.PREVIEW_MAX_CHARS
    for header in (
        "## 1. Consensus Estimates",
        "## 2. Key Metrics to Watch",
        "## 3. Scenario Analysis",
        "## 4. Catalyst Checklist",
        "## 5. Trading Setup",
        "### Caveats",
    ):
        assert header in compressed
    for sentinel in ("SCENARIO_SENTINEL", "CATALYST_SENTINEL", "TRADING_SENTINEL"):
        assert sentinel in compressed
    assert "[section trimmed]" in compressed  # consensus went under the knife
    consensus = compressed[compressed.index("## 1.") : compressed.index("## 2.")]
    scenario = compressed[compressed.index("## 3.") : compressed.index("## 4.")]
    assert len(scenario) > len(consensus)


def test_when_budgets_overflow_low_value_sections_floor_before_high_value_ones() -> None:
    """With every section over its budget, the deficit is shaved off the
    least valuable sections first (caveats before trading setup), so the
    scenario grid keeps its ranking head start."""
    heavy = (
        "# ACME — Q3 FY2026 Earnings Preview\n\n"
        + _preview_section("## 1. Consensus Estimates", "CONSENSUS_SENTINEL", 6000)
        + _preview_section("## 2. Key Metrics to Watch (ranked)", "KEY_METRICS_SENTINEL", 2500)
        + _preview_section("## 3. Scenario Analysis", "SCENARIO_SENTINEL", 2500)
        + _preview_section("## 4. Catalyst Checklist", "CATALYST_SENTINEL", 2500)
        + _preview_section("## 5. Trading Setup", "TRADING_SENTINEL", 2500)
        + _preview_section("### Caveats", "CAVEATS_SENTINEL", 2500)
    )
    compressed = materials.compress_preview(heavy)
    assert len(compressed) <= materials.PREVIEW_MAX_CHARS
    assert "SCENARIO_SENTINEL" in compressed
    assert "TRADING_SENTINEL" in compressed
    caveats = compressed[compressed.index("### Caveats") :]
    trading = compressed[compressed.index("## 5. Trading Setup") : compressed.index("### Caveats")]
    assert len(caveats) < len(trading)


def test_a_preview_within_the_budget_passes_through_unchanged() -> None:
    short = PREVIEW_ITEM["content"]
    assert materials.compress_preview(short) == short


def test_optional_items_may_be_absent() -> None:
    facts_only = materials.format_materials(make_bundle(FACTS_ITEM))
    assert facts_only.startswith("Facts from the earnings call:")
    assert "Option-market" not in facts_only and "Research note" not in facts_only


def test_an_unavailable_skew_is_said_plainly() -> None:
    stats = {**STATS, "skew_25_delta": {"value": None, "status": "illiquid_wings"}}
    text = materials.format_materials(make_bundle(FACTS_ITEM, {**STATS_ITEM, "content": stats}))
    assert "Implied earnings volatility: 8.5%" in text
    assert "25-delta skew: unavailable" in text


def test_statistics_without_a_usable_volatility_are_left_out() -> None:
    for broken in (
        {**STATS, "implied_earnings_volatility": {"value": None, "status": "illiquid_atm"}},
        {**STATS, "implied_earnings_volatility": {"value": "0.08", "status": "ok"}},
        {},
        {"as_of": "2026-10-05T19:36:12Z"},
    ):
        text = materials.format_materials(
            make_bundle(FACTS_ITEM, {**STATS_ITEM, "content": broken})
        )
        assert "Option-market" not in text and "Facts from the earnings call" in text


def test_an_option_stats_object_does_not_reject_the_bundle() -> None:
    """Queue 1: stats content is an object. A str|list[str] read must not drop the rest."""
    text = materials.format_materials(
        make_bundle(
            {**STATS_ITEM, "content": STATS},
            PREVIEW_ITEM,
            {**FACTS_ITEM, "content": "Guidance was raised."},
            {"id": "bullets", "kind": "list", "content": ["keep me", {"rows": [[1]]}, None, True, 3]},
            {"id": "future-table", "kind": "table", "content": {"rows": [[1, 2]]}},
            "not even an object",
        )
    )
    assert "Implied earnings volatility: 8.5%" in text
    assert "Research note written BEFORE the release" in text
    assert "1. Guidance was raised." in text
    assert "Additional material (bullets):\nkeep me\n3" in text
    assert "future-table" not in text
    assert "rows" not in text


def test_scenario_grid_is_extracted_from_tables_and_bullets() -> None:
    """Queue 3: grid rows reach the model even if compression drops the section."""
    table = (
        "## Scenario Analysis\n| Scenario | EPS | Reaction |\n|---|---|---|\n"
        "| **Bear** | $1.05 | -8% |\n| Base | $1.20 | +1% |\n| Bull | $1.35 | +7% |\n"
        "Bull case risk is priced.\n"
    )
    assert materials.extract_scenario_grid(table) == [
        "Bull | $1.35 | +7%",
        "Base | $1.20 | +1%",
        "Bear | $1.05 | -8%",
    ]
    bullets = "- **Bull case:** beat and raise, +6%\n- Basement project delayed\n"
    assert materials.extract_scenario_grid(bullets) == ["Bull case: beat and raise, +6%"]
    assert materials.extract_scenario_grid(PREVIEW) == []

    grid_item = {**PREVIEW_ITEM, "content": PREVIEW + table}
    text = materials.format_materials(make_bundle(grid_item))
    assert text.index("Scenario grid from the research note") < text.index("Research note written")


def test_coverage_names_missing_inputs_and_blocks_a_ticker_prior() -> None:
    """Queue 6: an absent prior is stated, not silently replaced."""
    full = materials.materials_coverage(BUNDLE)
    assert full.startswith("Materials missing: none.")
    facts_only = materials.materials_coverage(make_bundle(FACTS_ITEM))
    assert "pre-release research note" in facts_only
    assert "option-market statistics" in facts_only
    assert "earnings-call facts" not in facts_only
    assert "Do not substitute general knowledge" in facts_only
    assert materials.materials_coverage(None).startswith("Materials missing:")


def test_coverage_warns_against_double_counting_the_implied_move() -> None:
    """Queue 2: preview that quotes the implied move gets a direction-only note."""
    quoting = {**PREVIEW_ITEM, "content": PREVIEW + "\n## Trading Setup\nImplied move ±6.8%.\n"}
    note = materials.materials_coverage(make_bundle(FACTS_ITEM, quoting, STATS_ITEM))
    assert "do not count the size of the move again" in note
    plain = materials.materials_coverage(make_bundle(FACTS_ITEM, PREVIEW_ITEM, STATS_ITEM))
    assert "do not count the size" not in plain


def test_a_kind_this_code_has_never_seen_is_never_an_error() -> None:
    text = materials.format_materials(
        make_bundle(
            FACTS_ITEM,
            {"id": "analyst-note", "kind": "text", "content": "Street is cautious."},
            {"id": "bullets", "kind": "list", "content": ["one", "two"]},
            {"id": "future-table", "kind": "table", "content": {"rows": [[1, 2]]}},
            {"id": "by-reference", "kind": "document", "url": "https://example.test/x.pdf"},
            "not even an object",
        )
    )
    assert "Additional material (analyst-note):\nStreet is cautious." in text
    assert "Additional material (bullets):\none\ntwo" in text
    assert "future-table" not in text and "by-reference" not in text


def test_anything_that_is_not_a_bundle_formats_to_nothing() -> None:
    for odd in (None, [], "text", {"summary": "legacy shape"}, {"items": "nope"}, {"items": []}):
        assert materials.format_materials(odd) == ""
