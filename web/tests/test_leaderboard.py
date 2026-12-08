"""Leaderboard: periodevalg, egen rad, historikk og visning."""

from __future__ import annotations

import httpx
from fastapi.testclient import TestClient

from app.leaderboard import featured_period, find_standing, parse_rank_history
from app.main import app as real_app
from app.sources import Available, Sources, Unavailable

INDEX = {
    "current_period": "2026Q4",
    "periods": [
        {"period": "2026Q3", "status": "ranked", "frozen": True},
        {"period": "2026Q4", "status": "ranked", "frozen": False},
        {"period": "2026Q3-CONTEST", "status": "ranked", "frozen": True},
        {"period": "2026Q4-CONTEST", "status": "ranked", "frozen": False},
    ],
}


def _row(name: str, rank: int, *, baseline: bool = False, score: float = 0.1) -> dict:
    return {
        "public_name": name,
        "rank": rank,
        "rank_common": rank,
        "rank_own": rank + 1,
        "baseline": baseline,
        "submission_id": f"s_{rank}",
        "n_obs": 2669,
        "metrics": {"delta_r_squared_imputed": score, "r_squared_imputed": score + 0.07},
    }


STANDINGS = {
    "period": "2026Q4-CONTEST",
    "frozen": False,
    "generated_at": "2026-11-26T23:54:13+00:00",
    "ranking_metric": "delta_r_squared_imputed",
    "rows": [
        _row("leader", 1, score=0.2),
        _row("GPT baseline", 2, baseline=True),
        _row("Tokenmaxxer", 3, score=0.046),
        _row("GPT baseline 2", 4, baseline=True),
        _row("someone", 5),
    ],
}


def test_featured_period_prefers_current_contest() -> None:
    assert featured_period(INDEX) == "2026Q4-CONTEST"


def test_featured_period_falls_back_to_current() -> None:
    assert featured_period({"current_period": "2027Q1", "periods": []}) == "2027Q1"


def test_find_standing_counts_baselines_separately() -> None:
    s = find_standing(STANDINGS, "tokenmaxxer")
    assert s is not None
    assert s.rank == 3
    assert s.total == 5
    assert s.participants == 3
    assert s.participant_rank == 2  # én baseline foran
    assert s.score == 0.046
    assert s.r_squared == 0.046 + 0.07
    assert s.period == "2026Q4-CONTEST"


def test_find_standing_missing_name() -> None:
    assert find_standing(STANDINGS, "nobody") is None


def _handler(request: httpx.Request) -> httpx.Response:
    assert "authorization" not in request.headers
    if request.url.path.endswith("/index.json"):
        return httpx.Response(200, json=INDEX)
    if request.url.path.endswith("/2026Q4-CONTEST.json"):
        return httpx.Response(200, json=STANDINGS)
    return httpx.Response(404)


def test_fetch_standing_and_home_page_shows_rank() -> None:
    sources = Sources(client=httpx.Client(transport=httpx.MockTransport(_handler)))
    result = sources.fetch_standing()
    assert isinstance(result, Available)
    assert result.value.rank == 3

    with TestClient(real_app) as client:
        client.app.state.sources = sources
        home = client.get("/")
        assert home.status_code == 200
        assert "#3 av 5" in home.text
        assert "Min plassering (Tokenmaxxer)" in home.text


def test_fetch_standing_failure_hides_rank() -> None:
    failing = httpx.MockTransport(lambda r: httpx.Response(403, text="denied"))
    sources = Sources(client=httpx.Client(transport=failing))
    assert isinstance(sources.fetch_standing(), Unavailable)

    with TestClient(real_app) as client:
        client.app.state.sources = sources
        home = client.get("/")
        assert home.status_code == 200
        assert "Min plassering" not in home.text


HISTORY_CSV = """captured_at,period,frozen,rank,total,participant_rank,participants,rank_common,rank_own,ranking_metric,score,r_squared,n_obs,submission_id,public_name,generated_at
2026-12-03T07:18:12+00:00,2026Q4-CONTEST,False,171,373,143,344,171,184,delta_r_squared_imputed,0.0460778585429914,0.11285973202918209,2676,s_30c977de775f,Tokenmaxxer,2026-12-02T23:54:36.805064+00:00
2026-12-05T15:37:47+00:00,2026Q4-CONTEST,False,164,373,137,344,164,179,delta_r_squared_imputed,0.0509933082471814,0.11714139864849915,2719,s_30c977de775f,Tokenmaxxer,2026-12-05T04:07:50.199735+00:00
2026-12-08T17:38:04+00:00,2026Q4-CONTEST,False,164,373,137,344,164,182,delta_r_squared_imputed,0.05243622373536261,0.1184508796233602,2737,s_30c977de775f,Tokenmaxxer,2026-12-08T16:40:46.384794+00:00
2026-12-08T17:38:04+00:00,2026Q4,False,164,392,137,363,164,192,delta_r_squared_imputed,0.0520651960799875,0.11815640511792203,2740,s_30c977de775f,Tokenmaxxer,2026-12-08T16:40:46.384794+00:00
"""


def test_parse_rank_history_filters_period_and_deltas() -> None:
    history = parse_rank_history(HISTORY_CSV, "2026Q4-CONTEST")
    assert len(history.points) == 3
    assert history.latest is not None and history.latest.rank == 164
    assert history.previous is not None and history.previous.rank == 164
    assert history.rank_delta == 0
    assert history.score_delta is not None and history.score_delta > 0
    assert history.sparkline.startswith("M ")


def test_fetch_rank_history_and_forskning_shows_panel(admin_env: None) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/index.json"):
            return httpx.Response(200, json=INDEX)
        if path.endswith("/2026Q4-CONTEST.json"):
            return httpx.Response(200, json=STANDINGS)
        if path.endswith("leaderboard_history.csv"):
            return httpx.Response(200, text=HISTORY_CSV)
        if path.endswith("FORSKNING.md"):
            return httpx.Response(
                200,
                text=(
                    "## Ukentlige funn\n\n### Uke 2026-W50 (10. des 2026)\n\n"
                    "0 beholdt, 0 forkastet.\n"
                ),
            )
        if path.endswith("queue.yaml"):
            return httpx.Response(
                200,
                text="version: 1\nupdated: '2026-12-08'\nrecommended_order: []\nitems: []\n",
            )
        return httpx.Response(404)

    sources = Sources(client=httpx.Client(transport=httpx.MockTransport(handler)))
    history = sources.fetch_rank_history()
    assert isinstance(history, Available)
    assert history.value.period == "2026Q4-CONTEST"
    assert history.value.latest is not None
    assert history.value.latest.rank == 164

    with TestClient(real_app) as client:
        client.app.state.sources = sources
        login = client.post(
            "/admin",
            data={"username": "ADMIN", "password": "FUTURE", "next": "/forskning"},
            follow_redirects=False,
        )
        assert login.status_code == 303
        page = client.get("/forskning")
        assert page.status_code == 200
        assert "Min plassering" in page.text
        assert "#3" in page.text
        assert "#164 / 373" in page.text
        assert "ΔR² siden forrige snapshot" in page.text
