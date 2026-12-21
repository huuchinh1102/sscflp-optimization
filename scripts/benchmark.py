from __future__ import annotations

import csv
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import greedy1, greedy2, local_search, parse_orlib_cflp, solve_milp, verify_solution

INSTANCES = [f"cap{k}{s}" for k in (6, 9, 12) for s in (1, 2, 3, 4)]
ALGOS = ["MILP", "G1", "G1+LS", "G2", "G2+LS"]
REPEATS = 3  # time = median of 3 runs


def run_one(inst) -> dict:
    g1, g2 = greedy1(inst), greedy2(inst)
    sols = {
        "MILP": solve_milp(inst, time_limit=60.0),
        "G1": g1,
        "G1+LS": local_search(inst, g1),  # time already includes greedy
        "G2": g2,
        "G2+LS": local_search(inst, g2),
    }
    for name, sol in sols.items():
        ok, errs, _ = verify_solution(inst, sol)
        if not ok:
            raise RuntimeError(f"{inst.name} {name} invalid: {errs[:3]}")
    return sols


def run_repeated(inst) -> tuple[dict, dict]:
    # all algorithms are deterministic, so only the time changes between runs
    runs = [run_one(inst) for _ in range(REPEATS)]
    times = {a: statistics.median(r[a].solve_time for r in runs) for a in ALGOS}
    return runs[0], times


def main() -> None:
    rows = []
    raw_gaps = {}
    for name in INSTANCES:
        inst = parse_orlib_cflp(ROOT / "data" / f"{name}.txt")
        sols, times = run_repeated(inst)
        best = sols["MILP"].objective
        for algo in ALGOS:
            s = sols[algo]
            gap = 100 * (s.objective - best) / best
            raw_gaps.setdefault(algo, []).append(gap)
            rows.append({
                "instance": name,
                "algorithm": algo,
                "status": s.status,
                "objective": round(s.objective, 3),  # 2 decimals turned x.325 into .32 / .33
                "gap_pct": round(gap, 2) + 0.0,  # +0.0 avoids "-0.00"
                "time_s": round(times[algo], 4),
            })
        print(f"done {name}", flush=True)

    # table: one row per instance, gap % for heuristics
    print()
    head = f"{'inst':<8}{'MILP obj':>14}{'T_MILP':>8}" + "".join(f"{a:>9}" for a in ALGOS[1:])
    print(head + "   (gap %)")
    print("-" * len(head))
    for name in INSTANCES:
        r = {x["algorithm"]: x for x in rows if x["instance"] == name}
        line = f"{name:<8}{r['MILP']['objective']:>14,.2f}{r['MILP']['time_s']:>8.3f}"
        for a in ALGOS[1:]:
            line += f"{r[a]['gap_pct']:>9.2f}"
        print(line)
    avg = "".join(f"{statistics.mean(raw_gaps[a]):>9.2f}" for a in ALGOS[1:])
    print(f"{'avg':<8}{'':>22}{avg}")
    for a in ALGOS:
        ts = [x["time_s"] for x in rows if x["algorithm"] == a]
        print(f"avg time {a:<6} {sum(ts) / len(ts):.4f}s")

    out = ROOT / "results" / "benchmark.csv"
    out.parent.mkdir(exist_ok=True)
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print(f"\nsaved {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
