"""Command-line entry points for the research queue (used by the research cron)."""

from __future__ import annotations

import shutil
from pathlib import Path

import yaml

from app import queue_mutate, research_registry

REPO = Path(__file__).resolve().parents[2]
QUEUE = REPO / "research" / "queue.yaml"
FORSKNING = REPO / "research" / "FORSKNING.md"


def _copy(tmp_path: Path) -> Path:
    target = tmp_path / "queue.yaml"
    shutil.copyfile(QUEUE, target)
    return target


def test_check_passes_on_the_repository_queue(capsys) -> None:
    assert research_registry.main(["--check", str(QUEUE), "--forskning", str(FORSKNING)]) == 0
    assert capsys.readouterr().out.startswith("OK:")


def test_check_fails_on_a_broken_file(tmp_path: Path, capsys) -> None:
    broken = tmp_path / "queue.yaml"
    broken.write_text("items: [not, a, valid, queue\n", encoding="utf-8")
    assert research_registry.main(["--check", str(broken)]) == 1
    assert "FAIL" in capsys.readouterr().err


def test_next_id_add_and_set_status_round_trip(tmp_path: Path, capsys) -> None:
    path = _copy(tmp_path)
    assert queue_mutate.main(["--path", str(path), "next-id"]) == 0
    new_id = int(capsys.readouterr().out.strip())
    added = queue_mutate.main(
        [
            "--path",
            str(path),
            "add",
            "--title",
            "CLI test item",
            "--area",
            "3b",
            "--risk",
            "offline_analysis",
            "--added",
            "2026-W51",
            "--note",
            "added by a test",
        ]
    )
    assert added == 0 and f"id={new_id}" in capsys.readouterr().out
    assert (
        queue_mutate.main(
            ["--path", str(path), "set-status", "--id", str(new_id), "--status", "parked", "--note", "done testing"]
        )
        == 0
    )
    items = {item["id"]: item for item in yaml.safe_load(path.read_text(encoding="utf-8"))["items"]}
    assert items[new_id]["status"] == "parked" and items[new_id]["history"][-1]["note"] == "done testing"
    assert research_registry.main(["--check", str(path)]) == 0


def test_set_status_on_an_unknown_id_fails(tmp_path: Path, capsys) -> None:
    path = _copy(tmp_path)
    before = path.read_text(encoding="utf-8")
    assert (
        queue_mutate.main(["--path", str(path), "set-status", "--id", "9999", "--status", "done", "--note", "x"]) == 1
    )
    assert "FAIL" in capsys.readouterr().err and path.read_text(encoding="utf-8") == before
