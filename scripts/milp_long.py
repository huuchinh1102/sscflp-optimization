# MILP on the large instances (capa/b/c) with a longer time limit than the benchmark.
# Shows how far SCIP gets: best solution, its own lower bound, and the gap between them.
# --match-ls gives MILP the same time local search used (G1+LS + G2+LS, from benchmark.csv).
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import parse_capopt, parse_orlib_cflp, solve_milp, verify_solution


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--time-limit", type=float, default=600.0, help="seconds per instance")
    ap.add_argument("--instances", nargs="*", help="e.g. capb_5000 capc_7250 (default: all 12)")
    ap.add_argument("--match-ls", action="store_true", help="time limit = time of G1+LS plus G2+LS")
    args = ap.parse_args()

    optima = parse_capopt(ROOT / "data" / "capopt.txt")
    ls_time: dict[str, float] = {}
    if args.match_ls:
        with (ROOT / "results" / "benchmark.csv").open() as f:
            for r in csv.DictReader(f):
                if r["algorithm"] in ("G1+LS", "G2+LS"):
                    ls_time[r["instance"]] = ls_time.get(r["instance"], 0.0) + float(r["time_s"])
        out = ROOT / "results" / "milp_equal_time.csv"
    else:
        out = ROOT / "results" / f"milp_long_{int(args.time_limit)}s.csv"
    fields = ["instance", "time_limit", "status", "objective", "bound", "milp_gap_pct", "open", "time_s"]
    if not out.exists():
        with out.open("w", newline="") as f:
            csv.DictWriter(f, fieldnames=fields).writeheader()
    print(f"{'inst':<11}{'status':>10}{'objective':>16}{'bound':>16}{'MILP gap %':>11}{'open':>6}{'time':>8}")
    for big in ("capa", "capb", "capc"):
        caps = sorted(int(k.split("_cap")[1]) for k in optima if k.startswith(f"{big}_cap"))
        for cap in caps:
            if args.instances and f"{big}_{cap}" not in args.instances:
                continue
            inst = parse_orlib_cflp(ROOT / "data" / f"{big}.txt", capacity_override=cap)
            limit = round(ls_time[f"{big}_{cap}"], 1) if args.match_ls else args.time_limit
            sol = solve_milp(inst, time_limit=limit)
            if sol.status in ("OPTIMAL", "FEASIBLE"):
                ok, errs, _ = verify_solution(inst, sol)
                if not ok:
                    raise RuntimeError(f"{big}_{cap} invalid: {errs[:3]}")
            # gap SCIP itself can prove: how far the solution may still be from the optimum
            gap = 100 * (sol.objective - sol.bound) / sol.objective if sol.objective < float("inf") else float("nan")
            row = {
                "instance": f"{big}_{cap}",
                "time_limit": limit,
                "status": sol.status,
                "objective": round(sol.objective, 3),
                "bound": round(sol.bound, 3),
                "milp_gap_pct": round(gap, 2),
                "open": sum(sol.open_facilities),
                "time_s": round(sol.solve_time, 1),
            }
            with out.open("a", newline="") as f:  # one row at a time, so a stopped run keeps its results
                csv.DictWriter(f, fieldnames=fields).writerow(row)
            print(f"{row['instance']:<11}{row['status']:>10}{row['objective']:>16,.1f}{row['bound']:>16,.1f}"
                  f"{row['milp_gap_pct']:>11.2f}{row['open']:>6}{row['time_s']:>8.1f}", flush=True)
    print(f"\nsaved {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
