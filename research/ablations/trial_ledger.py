"""Queue 17: append-only trial ledger and multiple-testing adjustment.

López de Prado, AFML ch. 11. Every archive run of a frozen trial is appended
to results/trials.jsonl, whatever the outcome. The report then adjusts for how
many trials were tried before any result is trusted:

- Holm and Bonferroni adjusted p-values across the trials that have run.
- A deflated probability in the spirit of the Deflated Sharpe Ratio: the
  trial's z-statistic is compared with the expected maximum of N null z's.
- PBO via combinatorially symmetric cross-validation (CSCV) over S
  chronological blocks, computed by the caller and stored as a diagnostic.

Repeated seeds of the same trial are not new trials; the report uses the
latest run per trial id. Standard library only.
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
import subprocess
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from statistics import NormalDist

import validation_hygiene as hygiene

LEDGER_PATH = Path(__file__).resolve().parent / "results" / "trials.jsonl"
# Per-archive prediction cache, so PBO can rank every arm tried on that archive,
# including fitted ones, without re-running them. Derived data: gitignored.
PREDICTIONS_DIR = Path(__file__).resolve().parent / "results" / "predictions"
EULER_GAMMA = 0.5772156649015329
_NORMAL = NormalDist()

# Gate frozen in trial_ledger_plan.md. Applies before any live promotion.
GATE_ALPHA = 0.05
GATE_DEFLATED = 0.95
GATE_PBO = 0.2
GATE_FM_SAME_SIGN = 0.6
DEFAULT_BLOCKS = 8


@dataclass(frozen=True)
class LedgerEntry:
    trial_id: str
    family: str
    arm: str
    n: int
    n_boot: int
    seed: int
    delta_r2_a: float
    delta_r2_b: float
    delta_delta: float
    ci_low: float
    ci_high: float
    p_value: float
    z_stat: float
    p_method: str
    cutoff_assumption: str
    plan: str
    archive: str
    archive_sha256: str
    commit: str
    recorded_at: str
    diagnostics: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class PboResult:
    pbo: float
    n_splits: int
    logits: tuple[float, ...]


def _frozen_arm(trial_id: str) -> str:
    for trial in hygiene.FROZEN_TRIALS:
        if trial.trial_id == trial_id:
            return trial.arm
    raise ValueError(f"trial {trial_id!r} is not in FROZEN_TRIALS; register it before running")


def file_sha256(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 16), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git_commit(cwd: str | Path | None = None) -> str:
    """Short HEAD, suffixed -dirty when the working tree has uncommitted changes."""
    try:
        out = subprocess.run(
            ["git", "describe", "--always", "--dirty", "--abbrev=7"],
            cwd=cwd or Path(__file__).resolve().parent,
            capture_output=True,
            text=True,
            check=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    return out.stdout.strip() or "unknown"


def make_entry(
    result: hygiene.PairedDelta,
    *,
    trial_id: str,
    family: str,
    seed: int,
    plan: str,
    archive: str,
    archive_sha256: str,
    commit: str,
    diagnostics: Mapping[str, float] | None = None,
    recorded_at: str | None = None,
) -> LedgerEntry:
    """Build a ledger entry. Unknown trial ids are refused."""
    arm = _frozen_arm(trial_id)
    return LedgerEntry(
        trial_id=trial_id,
        family=family,
        arm=arm,
        n=result.n,
        n_boot=result.n_boot,
        seed=seed,
        delta_r2_a=result.delta_r2_a,
        delta_r2_b=result.delta_r2_b,
        delta_delta=result.delta_delta,
        ci_low=result.ci_low,
        ci_high=result.ci_high,
        p_value=result.p_value,
        z_stat=result.z_stat,
        p_method=result.p_method,
        cutoff_assumption=result.cutoff_assumption,
        plan=plan,
        archive=archive,
        archive_sha256=archive_sha256,
        commit=commit,
        recorded_at=recorded_at or datetime.now(timezone.utc).isoformat(timespec="seconds"),
        diagnostics={key: float(value) for key, value in (diagnostics or {}).items()},
    )


def append(entry: LedgerEntry, path: str | Path = LEDGER_PATH) -> None:
    """Append one entry. The file is never rewritten."""
    _frozen_arm(entry.trial_id)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(asdict(entry), ensure_ascii=False, sort_keys=True) + "\n")


def read_ledger(path: str | Path = LEDGER_PATH) -> list[LedgerEntry]:
    target = Path(path)
    if not target.exists():
        return []
    entries: list[LedgerEntry] = []
    with target.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                entries.append(LedgerEntry(**json.loads(line)))
    return entries


def latest_by_trial(entries: Sequence[LedgerEntry]) -> list[LedgerEntry]:
    """Latest run per (trial id, archive), in first-run order.

    Seeds are not new trials. The same frozen trial on another archive is an
    out-of-sample check of that trial, not a new trial, and keeps its own row.
    """
    latest: dict[tuple[str, str], LedgerEntry] = {}
    for entry in entries:
        latest[(entry.trial_id, entry.archive)] = entry
    return list(latest.values())


def bonferroni(p_values: Sequence[float], n_tests: int | None = None) -> list[float]:
    m = n_tests if n_tests is not None else len(p_values)
    if m < len(p_values):
        raise ValueError("n_tests cannot be smaller than the number of p-values")
    return [min(1.0, p * m) for p in p_values]


def holm(p_values: Sequence[float]) -> list[float]:
    """Holm step-down adjusted p-values, in input order."""
    m = len(p_values)
    order = sorted(range(m), key=lambda i: p_values[i])
    adjusted = [0.0] * m
    running = 0.0
    for rank, index in enumerate(order):
        value = min(1.0, (m - rank) * p_values[index])
        running = max(running, value)
        adjusted[index] = running
    return adjusted


def expected_max_z(n_trials: int) -> float:
    """Approximate E[max of n iid N(0,1)] (Bailey and López de Prado). 0 for n = 1."""
    if n_trials < 1:
        raise ValueError("n_trials must be positive")
    if n_trials == 1:
        return 0.0
    return (1.0 - EULER_GAMMA) * _NORMAL.inv_cdf(1.0 - 1.0 / n_trials) + EULER_GAMMA * _NORMAL.inv_cdf(
        1.0 - 1.0 / (n_trials * math.e)
    )


def deflated_probability(z_stat: float, n_trials: int, var_trials: float = 1.0) -> float:
    """Φ(z − sqrt(V)·E[max z]). V is the variance of the trials' z under the null.

    V = 1 is the null value. Pass the sample variance of the trials' z when it
    is larger, as López de Prado does with Sharpe ratios.
    """
    if not math.isfinite(z_stat):
        return 1.0 if z_stat > 0 else 0.0
    threshold = math.sqrt(max(var_trials, 0.0)) * expected_max_z(n_trials)
    return _NORMAL.cdf(z_stat - threshold)


def pbo_cscv(matrix: Sequence[Sequence[float]]) -> PboResult:
    """Probability of backtest overfitting by CSCV.

    matrix[s][k] is arm k's performance in chronological block s (higher is
    better). For every split of the S blocks into two halves, the best arm in
    sample is ranked out of sample; PBO is the share of splits where that rank
    falls at or below the median (logit ≤ 0).
    """
    s_blocks = len(matrix)
    if s_blocks < 2 or s_blocks % 2:
        raise ValueError("need an even number of blocks, at least 2")
    n_arms = len(matrix[0])
    if n_arms < 2 or any(len(row) != n_arms for row in matrix):
        raise ValueError("need at least 2 arms and a rectangular matrix")
    logits: list[float] = []
    for chosen in itertools.combinations(range(s_blocks), s_blocks // 2):
        inside = set(chosen)
        outside = [s for s in range(s_blocks) if s not in inside]
        is_perf = [sum(matrix[s][k] for s in inside) / len(inside) for k in range(n_arms)]
        oos_perf = [sum(matrix[s][k] for s in outside) / len(outside) for k in range(n_arms)]
        best = max(range(n_arms), key=lambda k: (is_perf[k], -k))
        # Relative rank of the IS winner among OOS values, ties averaged, in (0, 1).
        below = sum(1 for k in range(n_arms) if oos_perf[k] < oos_perf[best])
        equal = sum(1 for k in range(n_arms) if oos_perf[k] == oos_perf[best])
        rank = below + (equal + 1) / 2.0
        omega = rank / (n_arms + 1)
        logits.append(math.log(omega / (1.0 - omega)))
    pbo = sum(1 for value in logits if value <= 0.0) / len(logits)
    return PboResult(pbo=pbo, n_splits=len(logits), logits=tuple(logits))


def block_matrix(
    order: Sequence[int],
    arms: Mapping[str, Sequence[float]],
    y: Sequence[float],
    surprise: Sequence[float],
    *,
    n_blocks: int = DEFAULT_BLOCKS,
    measure: Callable[[list[float], list[float], list[float]], float] = hygiene.delta_adj_r_squared,
) -> tuple[list[str], list[list[float]]]:
    """Performance per chronological block and arm.

    order lists row indices in time order. Blocks are contiguous and of near
    equal size. The default measure is adjusted ΔR², so a surprise-only arm
    (0 everywhere) can beat a noise arm.
    """
    names = list(arms)
    n = len(order)
    if n < n_blocks * 4:
        raise ValueError("too few rows for the requested number of blocks")
    bounds = [round(i * n / n_blocks) for i in range(n_blocks + 1)]
    matrix: list[list[float]] = []
    for b in range(n_blocks):
        idx = order[bounds[b] : bounds[b + 1]]
        yb = [y[i] for i in idx]
        sb = [surprise[i] for i in idx]
        matrix.append([measure(yb, sb, [arms[name][i] for i in idx]) for name in names])
    return names, matrix


def _archive_stem(archive: str) -> str:
    name = Path(archive).name
    for suffix in (".gz", ".jsonl"):
        if name.endswith(suffix):
            name = name[: -len(suffix)]
    return name


def save_arm(
    archive: str,
    trial_id: str,
    keys: Sequence[str],
    predictions: Sequence[float],
    directory: str | Path = PREDICTIONS_DIR,
) -> Path:
    """Cache one arm's predictions on one archive, keyed by 'event_id:ticker'."""
    _frozen_arm(trial_id)
    if len(keys) != len(predictions):
        raise ValueError("keys and predictions must align")
    target = Path(directory) / _archive_stem(archive) / f"{trial_id}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {key: float(value) for key, value in zip(keys, predictions, strict=True)}
    target.write_text(json.dumps(payload, sort_keys=True), encoding="utf-8")
    return target


def load_arms(
    archive: str,
    keys: Sequence[str],
    directory: str | Path = PREDICTIONS_DIR,
) -> dict[str, list[float]]:
    """Every cached arm for this archive, aligned to keys. Unknown keys get 0.5."""
    folder = Path(directory) / _archive_stem(archive)
    arms: dict[str, list[float]] = {}
    if not folder.exists():
        return arms
    for path in sorted(folder.glob("*.json")):
        cached = json.loads(path.read_text(encoding="utf-8"))
        arms[path.stem] = [float(cached.get(key, 0.5)) for key in keys]
    return arms


def row_keys(event_ids: Sequence[str], tickers: Sequence[str]) -> list[str]:
    return [f"{event_id}:{ticker}" for event_id, ticker in zip(event_ids, tickers, strict=True)]


def family_diagnostics(
    y: Sequence[float],
    surprise: Sequence[float],
    times: Sequence[datetime],
    event_ids: Sequence[str],
    arms: Mapping[str, Sequence[float]],
    trial_ids: Sequence[str],
    *,
    n_blocks: int = DEFAULT_BLOCKS,
) -> dict[str, dict[str, float]]:
    """PBO over every arm in `arms`, plus weekly FM and noise floor per trial.

    `arms` should hold every offline arm tried so far (and a surprise-only
    arm), not just the trial being recorded: PBO is about selection among all
    configurations tried. Returns {trial_id: diagnostics}.
    """
    import fama_macbeth as fm

    if any(moment is None for moment in times):
        raise ValueError("family diagnostics need a timestamp on every row")
    order = sorted(range(len(y)), key=lambda i: (times[i], event_ids[i]))
    _, matrix = block_matrix(order, arms, y, surprise, n_blocks=n_blocks)
    pbo = pbo_cscv(matrix)
    out: dict[str, dict[str, float]] = {}
    for trial_id in trial_ids:
        prediction = list(arms[trial_id])
        _, summary = fm.fama_macbeth(y, surprise, prediction, times, period="week")
        test = hygiene.added_regressor_test(list(y), list(surprise), prediction)
        out[trial_id] = {
            "pbo": pbo.pbo,
            "pbo_arms": float(len(arms)),
            "pbo_blocks": float(len(matrix)),
            "fm_week_periods": float(summary.periods),
            "fm_week_mean_beta": summary.mean_beta_pred,
            "fm_week_nw_t": summary.nw_t_beta_pred,
            "fm_week_mean_delta_adj": summary.mean_delta_adj,
            "fm_week_same_sign": summary.share_same_sign,
            "noise_floor": test.noise_floor,
            "delta_adj": hygiene.delta_adj_r_squared(list(y), list(surprise), prediction),
        }
    return out


def run_and_record(
    *,
    archive_path: str | Path,
    event_ids: Sequence[str],
    tickers: Sequence[str],
    times: Sequence[datetime],
    y: Sequence[float],
    surprise: Sequence[float],
    predictions_by_trial: Mapping[str, Sequence[float]],
    family: str,
    plan: str,
    seed: int = 0,
    n_boot: int = hygiene.DEFAULT_BOOTSTRAP,
    record: bool = False,
    ledger_path: str | Path = LEDGER_PATH,
    cache_dir: str | Path = PREDICTIONS_DIR,
    log: Callable[[str], None] = print,
) -> dict[str, hygiene.PairedDelta]:
    """Score each trial against surprise; with record=True, cache, diagnose and log.

    PBO uses every arm cached for this archive plus a surprise-only arm, so it
    reflects selection among everything tried on these events.
    """
    results: dict[str, hygiene.PairedDelta] = {}
    for trial_id, prediction in predictions_by_trial.items():
        _frozen_arm(trial_id)
        result = hygiene.paired_delta_delta(
            list(y), list(surprise), list(prediction), list(surprise), n_boot=n_boot, seed=seed
        )
        results[trial_id] = result
        log(
            f"trial={trial_id} delta_r2={result.delta_r2_a:.6f} "
            f"ci=[{result.ci_low:.6f}, {result.ci_high:.6f}] p={result.p_value:.6f} "
            f"({result.p_method}) z={result.z_stat:.3f} n={result.n}"
        )
    if not record:
        return results
    archive = Path(archive_path).name
    keys = row_keys(event_ids, tickers)
    for trial_id, prediction in predictions_by_trial.items():
        save_arm(archive, trial_id, keys, prediction, cache_dir)
    arms: dict[str, Sequence[float]] = {"surprise_only": list(surprise)}
    arms.update(load_arms(archive, keys, cache_dir))
    diagnostics = family_diagnostics(y, surprise, times, event_ids, arms, list(predictions_by_trial))
    sha = file_sha256(archive_path)
    commit = git_commit()
    for trial_id, result in results.items():
        entry = make_entry(
            result,
            trial_id=trial_id,
            family=family,
            seed=seed,
            plan=plan,
            archive=archive,
            archive_sha256=sha,
            commit=commit,
            diagnostics=diagnostics[trial_id],
        )
        append(entry, ledger_path)
        extra = " ".join(f"{k}={v:.6f}" for k, v in diagnostics[trial_id].items())
        log(f"recorded={trial_id} {extra}")
    return results


@dataclass(frozen=True)
class ReportRow:
    entry: LedgerEntry
    holm_p: float
    bonferroni_frozen_p: float
    deflated_run: float
    deflated_frozen: float
    gate: str


def report_rows(entries: Sequence[LedgerEntry]) -> list[ReportRow]:
    """Adjusted rows, with Holm and deflation computed inside each archive."""
    by_archive: dict[str, list[LedgerEntry]] = {}
    for entry in latest_by_trial(entries):
        by_archive.setdefault(entry.archive, []).append(entry)
    rows: list[ReportRow] = []
    for group in by_archive.values():
        rows.extend(_report_group(group))
    return rows


def _report_group(latest: Sequence[LedgerEntry]) -> list[ReportRow]:
    if not latest:
        return []
    p_values = [entry.p_value for entry in latest]
    holm_p = holm(p_values)
    bonf = bonferroni(p_values, n_tests=max(len(latest), hygiene.trial_count()))
    z_values = [entry.z_stat for entry in latest if math.isfinite(entry.z_stat)]
    if len(z_values) > 1:
        mean_z = sum(z_values) / len(z_values)
        var_z = max(1.0, sum((z - mean_z) ** 2 for z in z_values) / (len(z_values) - 1))
    else:
        var_z = 1.0
    rows: list[ReportRow] = []
    for entry, adjusted, conservative in zip(latest, holm_p, bonf, strict=True):
        deflated_run = deflated_probability(entry.z_stat, len(latest), var_z)
        deflated_frozen = deflated_probability(entry.z_stat, hygiene.trial_count(), var_z)
        rows.append(
            ReportRow(
                entry=entry,
                holm_p=adjusted,
                bonferroni_frozen_p=conservative,
                deflated_run=deflated_run,
                deflated_frozen=deflated_frozen,
                gate=gate_verdict(entry, adjusted, deflated_run),
            )
        )
    return rows


def gate_verdict(entry: LedgerEntry, holm_p: float, deflated: float) -> str:
    """Return 'pass' or 'fail: <reasons>', with notes. Missing diagnostics fail.

    Notes do not fail the gate. A negative mean FM β₁ is a note because the
    metric ignores the sign of a whole prediction, but a prompt instruction
    built from the hypothesis would then point the wrong way.
    """
    reasons: list[str] = []
    notes: list[str] = []
    if not holm_p < GATE_ALPHA:
        reasons.append(f"holm_p={holm_p:.3f}>={GATE_ALPHA}")
    if not deflated >= GATE_DEFLATED:
        reasons.append(f"deflated={deflated:.3f}<{GATE_DEFLATED}")
    pbo = entry.diagnostics.get("pbo")
    arms = entry.diagnostics.get("pbo_arms", 0.0)
    if pbo is None:
        reasons.append("pbo=missing")
    elif arms >= 3 and not pbo <= GATE_PBO:
        reasons.append(f"pbo={pbo:.2f}>{GATE_PBO}")
    same_sign = entry.diagnostics.get("fm_week_same_sign")
    if same_sign is None:
        reasons.append("fm=missing")
    elif not same_sign >= GATE_FM_SAME_SIGN:
        reasons.append(f"fm_same_sign={same_sign:.2f}<{GATE_FM_SAME_SIGN}")
    mean_beta = entry.diagnostics.get("fm_week_mean_beta")
    if mean_beta is not None and mean_beta < 0:
        notes.append("fm_beta<0: direction opposite to the hypothesis")
    if entry.cutoff_assumption == "unknown":
        notes.append("cutoff=unknown (blocks LLM-based arms only)")
    tail = f" (notes: {'; '.join(notes)})" if notes else ""
    if reasons:
        return "fail: " + "; ".join(reasons) + tail
    return "pass" + tail


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Queue 17 trial ledger report.")
    parser.add_argument("--report", action="store_true", help="Print the adjusted table")
    parser.add_argument("--ledger", type=Path, default=LEDGER_PATH)
    args = parser.parse_args(argv)
    entries = read_ledger(args.ledger)
    print(f"ledger={args.ledger}")
    print(f"runs={len(entries)}")
    print(f"frozen_trials={hygiene.trial_count()}")
    if not args.report:
        return 0
    rows = report_rows(entries)
    print(f"trial_rows={len(rows)}")
    current_archive = None
    for row in rows:
        e = row.entry
        if e.archive != current_archive:
            current_archive = e.archive
            count = sum(1 for r in rows if r.entry.archive == current_archive)
            print(f"archive={current_archive} trials_run={count}")
        pbo = e.diagnostics.get("pbo")
        same = e.diagnostics.get("fm_week_same_sign")
        beta = e.diagnostics.get("fm_week_mean_beta")
        print(
            f"trial={e.trial_id} delta_delta={e.delta_delta:.6f} "
            f"ci=[{e.ci_low:.6f}, {e.ci_high:.6f}] p={e.p_value:.4f} ({e.p_method}) "
            f"z={e.z_stat:.2f} holm_p={row.holm_p:.4f} "
            f"bonferroni_frozen_p={row.bonferroni_frozen_p:.4f} "
            f"deflated_run={row.deflated_run:.3f} deflated_frozen={row.deflated_frozen:.3f} "
            f"pbo={'NA' if pbo is None else f'{pbo:.2f}'} "
            f"fm_week_same_sign={'NA' if same is None else f'{same:.2f}'} "
            f"fm_week_mean_beta={'NA' if beta is None else f'{beta:.3f}'} "
            f"noise_floor={e.diagnostics.get('noise_floor', float('nan')):.6f}"
        )
        print(f"  gate={row.gate}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
