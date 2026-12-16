#!/usr/bin/env python3
"""Explaining Markets — research-collector (pre-run for ukentlig cron).

Søker etter nye papers relevant for konkurransesystemet, deduper mot
state.json og skriver ut de NYE (tittel, forfattere, dato, abstract-snutt,
lenke, kilde). Stdlib only — ingen deps, trygt i cron-terminal.

Kilder (``--sources``, standard alle):
  arxiv      seks temasøk i arXiv (preprints, mest CS/q-fin)
  openalex   OpenAlex: ledende finans- og regnskapstidsskrifter (JF, JFE, RFS,
             JFQA, Management Science, JAR, TAR, RAST) og SSRN/NBER, begrenset
             til tittel og sammendrag om earnings og språkmodeller i aksjer
  citations  nye arbeider som siterer nøkkelartiklene i seeds.json (OpenAlex)

Duplikater fjernes på tvers av kilder: DOI, deretter arXiv-id, deretter
normalisert tittel. Forespørslene bruker en generisk User-Agent uten
persondata.

Kjør:  python3 research/collect.py [--sources arxiv,openalex,citations]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE = HERE / "state.json"
SEEDS = HERE / "seeds.json"
USER_AGENT = "explaining-markets-research/1.0"
NS = {"a": "http://www.w3.org/2005/Atom"}

# Søketemaer = innsatsområdene i konkurransen. Holdt fokusert for signal/støy.
QUERIES = [
    # (id, arXiv search_query)
    ("earnings-reaksjon", 'abs:"earnings announcement" AND (abs:return OR abs:stock price OR abs:drift)'),
    (
        "llm-finans",
        'abs:"large language model" AND (abs:"asset pricing" OR abs:finance OR abs:"stock return" OR abs:earnings)',
    ),
    ("earnings-calls", 'abs:"earnings call" OR abs:"earnings calls"'),
    ("opsjonsimplisitt", 'abs:"option-implied" AND (abs:earnings OR abs:"announcement" OR abs:skew)'),
    ("pead", 'abs:"post-earnings announcement drift" OR abs:PEAD'),
    ("abnormal-return", 'abs:"abnormal return" AND (abs:prediction OR abs:forecast OR abs:machine)'),
]
MAX_PER_QUERY = 20
WINDOW_DAYS = 21  # ukentlig jobb → 3 ukers vindu som sikkerhetsmargin
API = "https://export.arxiv.org/api/query"


def load_state() -> dict:
    if STATE.exists():
        try:
            return json.loads(STATE.read_text())
        except Exception:
            return {"seen": {}}
    return {"seen": {}}


def save_state(state: dict) -> None:
    STATE.write_text(json.dumps(state, indent=1, ensure_ascii=False))


def arxiv_search(query: str, max_results: int = MAX_PER_QUERY) -> list[dict]:
    params = urllib.parse.urlencode(
        {
            "search_query": query,
            "sortBy": "submittedDate",
            "sortOrder": "descending",
            "max_results": str(max_results),
        }
    )
    url = f"{API}?{params}"
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = resp.read()
            root = ET.fromstring(data)
            out = []
            for entry in root.findall("a:entry", NS):
                arxiv_id = entry.find("a:id", NS).text.strip().split("/abs/")[-1]
                # versjonsløs id for dedup
                base_id = re.sub(r"v\d+$", "", arxiv_id)
                title = re.sub(r"\s+", " ", entry.find("a:title", NS).text.strip())
                authors = ", ".join(a.find("a:name", NS).text for a in entry.findall("a:author", NS))
                published = entry.find("a:published", NS).text[:10]
                summary = re.sub(r"\s+", " ", entry.find("a:summary", NS).text.strip())[:400]
                cats = ", ".join(c.get("term") for c in entry.findall("a:category", NS))
                # Withdrawn?
                low = summary.lower()
                if "withdrawn" in low or "retract" in low:
                    continue
                out.append(
                    {
                        "id": base_id,
                        "title": title,
                        "authors": authors,
                        "published": published,
                        "summary": summary,
                        "cats": cats,
                        "url": f"https://arxiv.org/abs/{base_id}",
                    }
                )
            return out
        except Exception as exc:
            if attempt == 2:
                print(f"FEILET arXiv-søk ({query[:40]}...): {type(exc).__name__}: {exc}")
                return []
            time.sleep(4 * (attempt + 1))  # arXiv vil ha ~3s mellom kall
    return []


# ------------------------------------------------------------------ OpenAlex ---

OPENALEX = "https://api.openalex.org/works"
OPENALEX_PER_QUERY = 25
JOURNAL_ISSNS = (
    "0022-1082",  # Journal of Finance
    "0304-405X",  # Journal of Financial Economics
    "0893-9454",  # Review of Financial Studies
    "0022-1090",  # Journal of Financial and Quantitative Analysis
    "0025-1909",  # Management Science
    "0021-8456",  # Journal of Accounting Research
    "0001-4826",  # The Accounting Review
    "1380-6653",  # Review of Accounting Studies
)
SSRN_NBER = ("S4210172589", "S2809516038")  # SSRN Electronic Journal, NBER working papers
OPENALEX_QUERIES = [
    # (tema, title_and_abstract.search, source filter)
    ("tidsskrift-earnings", "earnings", "primary_location.source.issn:" + "|".join(JOURNAL_ISSNS)),
    (
        "tidsskrift-tekst",
        '"language model" OR textual OR "conference call"',
        "primary_location.source.issn:" + "|".join(JOURNAL_ISSNS),
    ),
    (
        "ssrn-nber-earnings",
        "earnings AND (announcement OR call OR surprise OR drift)",
        "primary_location.source.id:" + "|".join(SSRN_NBER),
    ),
    (
        "ssrn-nber-llm",
        '"language model" AND (stock OR "stock returns" OR "asset pricing" OR earnings)',
        "primary_location.source.id:" + "|".join(SSRN_NBER),
    ),
]
_SELECT = "id,doi,display_name,publication_date,authorships,primary_location,type,abstract_inverted_index,ids"


def _abstract(inverted: object) -> str:
    """Rebuild an abstract from OpenAlex's inverted index."""
    if not isinstance(inverted, dict):
        return ""
    words: dict[int, str] = {}
    for word, positions in inverted.items():
        for pos in positions:
            words[pos] = word
    return " ".join(words[i] for i in sorted(words))


def paper_key(doi: str | None, arxiv_id: str | None, title: str) -> str:
    """Dedup key across sources: arXiv id (also from an arXiv DOI), then DOI, then title."""
    doi = (doi or "").lower().removeprefix("https://doi.org/")
    if doi.startswith("10.48550/arxiv."):
        arxiv_id = arxiv_id or doi.removeprefix("10.48550/arxiv.")
    if arxiv_id:
        return re.sub(r"v\d+$", "", arxiv_id)
    if doi:
        return f"doi:{doi}"
    return "title:" + re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()


def openalex_paper(work: dict) -> dict | None:
    """One OpenAlex work in the collector's paper shape, or None when it has no title or date."""
    title = re.sub(r"\s+", " ", work.get("display_name") or "").strip()
    published = (work.get("publication_date") or "")[:10]
    if not title or not published:
        return None
    source = ((work.get("primary_location") or {}).get("source") or {}).get("display_name") or "ukjent kilde"
    doi = work.get("doi")
    arxiv = None
    if doi and "10.48550/arxiv." in doi.lower():
        arxiv = doi.lower().split("10.48550/arxiv.")[-1]
    authors = ", ".join(((a.get("author") or {}).get("display_name") or "") for a in work.get("authorships") or [])
    summary = re.sub(r"\s+", " ", _abstract(work.get("abstract_inverted_index")))[:400]
    url = doi or work.get("id") or ""
    return {
        "id": paper_key(doi, arxiv, title),
        "title": title,
        "authors": authors,
        "published": published,
        "summary": summary,
        "cats": f"{source} ({work.get('type') or 'ukjent type'})",
        "url": url,
    }


def openalex_search(filters: str, *, search: str | None = None, per_page: int = OPENALEX_PER_QUERY) -> list[dict]:
    """Newest works matching an OpenAlex filter (optionally a title/abstract search)."""
    flt = filters if search is None else f"title_and_abstract.search:{search},{filters}"
    params = urllib.parse.urlencode(
        {"filter": flt, "sort": "publication_date:desc", "per-page": str(per_page), "select": _SELECT}
    )
    for attempt in range(3):
        try:
            req = urllib.request.Request(f"{OPENALEX}?{params}", headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return [p for p in (openalex_paper(w) for w in data.get("results") or []) if p]
        except Exception as exc:
            if attempt == 2:
                print(f"FEILET OpenAlex-søk ({flt[:50]}...): {type(exc).__name__}: {exc}")
                return []
            time.sleep(2 * (attempt + 1))
    return []


def load_seeds(path: Path | None = None) -> list[dict]:
    path = path or SEEDS
    if not path.exists():
        return []
    return [s for s in json.loads(path.read_text(encoding="utf-8")).get("seeds", []) if s.get("id")]


def since_date(now: float, window_days: int = WINDOW_DAYS) -> str:
    return time.strftime("%Y-%m-%d", time.gmtime(now - window_days * 86400))


def collect(sources: set[str], now: float) -> tuple[list[tuple[str, list[dict]]], list[str]]:
    """(tema, papers) per query for the chosen sources, and the temaer whose search failed."""
    results: list[tuple[str, list[dict]]] = []
    failed: list[str] = []
    since = since_date(now)
    if "arxiv" in sources:
        for tema, q in QUERIES:
            papers = arxiv_search(q)
            results.append((tema, papers))
            if not papers:
                failed.append(tema)
            time.sleep(3.1)  # arXiv rate-limit
    if "openalex" in sources:
        for tema, search, flt in OPENALEX_QUERIES:
            papers = openalex_search(f"from_publication_date:{since},{flt}", search=search)
            results.append((tema, papers))
            if not papers:
                failed.append(tema)
    if "citations" in sources:
        seeds = load_seeds()
        if seeds:
            ids = "|".join(s["id"] for s in seeds)
            papers = openalex_search(f"cites:{ids},from_publication_date:{since}", per_page=50)
            results.append(("siterer-nøkkelartikler", papers))
            if not papers:
                failed.append("siterer-nøkkelartikler")
    return results, failed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Weekly research collector.")
    parser.add_argument(
        "--sources",
        default="arxiv,openalex,citations",
        help="Comma-separated: arxiv, openalex, citations (default: all)",
    )
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # titles carry any script
    sources = {s.strip() for s in args.sources.split(",") if s.strip()}
    state = load_state()
    seen: dict = state.setdefault("seen", {})
    now = time.time()
    new_papers: dict[str, dict] = {}  # key -> paper

    results, failed = collect(sources, now)
    for tema, papers in results:
        for p in papers:
            try:
                age_days = (now - time.mktime(time.strptime(p["published"], "%Y-%m-%d"))) / 86400
            except ValueError:
                continue
            if age_days > WINDOW_DAYS:
                continue
            pid = p["id"]
            if pid in seen:
                continue
            if pid not in new_papers:
                p["temaer"] = [tema]
                new_papers[pid] = p
            elif tema not in new_papers[pid]["temaer"]:
                new_papers[pid]["temaer"].append(tema)

    # Skriv ut i cron-vennlig format
    print(f"=== RESEARCH-COLLECT {time.strftime('%Y-%m-%d %H:%M')} ===")
    print(f"Kilder: {', '.join(sorted(sources))}")
    print(f"Nye papers siste {WINDOW_DAYS} dager: {len(new_papers)}")
    print(f"Sete papers totalt: {len(seen)} | Feilede søk: {len(failed)}")
    if failed:
        print("FEILET-temaer: " + ", ".join(failed) + " (kompensér med web-søk)")
    print()
    for _pid, p in sorted(new_papers.items(), key=lambda kv: kv[1]["published"], reverse=True):
        print(f"[{p['published']}] {p['title']}")
        print(f"  Forfattere: {p['authors'][:150]}")
        print(f"  Tema: {'+'.join(p['temaer'])} | Kilde: {p['cats']}")
        print(f"  {p['summary']}")
        print(f"  {p['url']}")
        print()

    # Oppdater state: de utleverte er nå sett
    for pid in new_papers:
        seen[pid] = {"last_seen": time.strftime("%Y-%m-%d")}
    save_state(state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
