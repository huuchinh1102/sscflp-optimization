from __future__ import annotations

import argparse
import csv
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import (
    check_sscflp_necessary_feasibility,
    greedy1,
    greedy2,
    local_search,
    parse_capopt,
    parse_orlib_cflp,
    solve_milp,
    verify_solution,
)

ALGOS = ["MILP", "G1", "G1+LS", "G2", "G2+LS"]

# all 40 OR-Library files: cap41..cap134 (37 files) + capa, capb, capc
SMALL = [f"cap{g}{v}" for g in range(4, 14) for v in (1, 2, 3, 4) if not (g == 5 and v > 1)]
# groups: capacity 15000 (tight) and 58268 (= total demand, so capacity never binds)
GROUPS = {
    "s=15000": [f"cap{g}{v}" for g in (6, 9, 12) for v in (1, 2, 3, 4)],
    "s=58268": [f"cap{g}{v}" for g in (7, 10, 13) for v in (1, 2, 3, 4)],
}
SMALL_REPEATS = 3  # time = median of 3 runs
LARGE_REPEATS = 1  # capa/b/c take minutes per run


def run_one(inst, time_limit: float) -> dict:
    g1, g2 = greedy1(inst), greedy2(inst)
    sols = {
        "MILP": solve_milp(inst, time_limit=time_limit),
        "G1": g1,
        "G1+LS": local_search(inst, g1),  # time already includes greedy
        "G2": g2,
        "G2+LS": local_search(inst, g2),
    }
    for name, sol in sols.items():
        if sol.status not in ("OPTIMAL", "FEASIBLE"):
            continue  # e.g. MILP found nothing within the time limit
        ok, errs, _ = verify_solution(inst, sol)
        if not ok:
            raise RuntimeError(f"{inst.name} {name} invalid: {errs[:3]}")
    return sols


def run_repeated(inst, repeats: int, time_limit: float) -> tuple[dict, dict]:
    # all algorithms are deterministic, so only the time changes between runs
    runs = [run_one(inst, time_limit) for _ in range(repeats)]
    times = {a: statistics.median(r[a].solve_time for r in runs) for a in ALGOS}
    return runs[0], times


def load_instances(only: str | None) -> list[tuple[str, object, float]]:
    """(name, instance, capopt lower bound) for every feasible configuration."""
    optima = parse_capopt(ROOT / "data" / "capopt.txt")
    out = []
    if only in (None, "small"):
        for name in GROUPS["s=15000"] + GROUPS["s=58268"]:
            out.append((name, parse_orlib_cflp(ROOT / "data" / f"{name}.txt"), optima[name]))
    if only in (None, "large"):
        for big in ("capa", "capb", "capc"):
            caps = sorted(int(k.split("_cap")[1]) for k in optima if k.startswith(f"{big}_cap"))
            for cap in caps:
                inst = parse_orlib_cflp(ROOT / "data" / f"{big}.txt", capacity_override=cap)
                out.append((f"{big}_{cap}", inst, optima[f"{big}_cap{cap}"]))
    return out


def report_infeasible() -> list[dict]:
    rows = []
    print("Infeasible for single source:")
    for name in SMALL:
        inst = parse_orlib_cflp(ROOT / "data" / f"{name}.txt")
        ok, reasons = check_sscflp_necessary_feasibility(inst)
        if not ok:
            print(f"  {name:<7} {reasons[0]}" + (f" (+{len(reasons) - 1} more)" if len(reasons) > 1 else ""))
            rows.append({"instance": name, "capacity": inst.capacities[0], "reasons": " | ".join(reasons)})
    print(f"  {len(rows)} files\n")
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["small", "large"], help="run only one part")
    ap.add_argument("--time-limit", type=float, default=60.0, help="MILP time limit (s)")
    args = ap.parse_args()

    infeasible = report_infeasible()

    rows = []
    for name, inst, lb in load_instances(args.only):
        large = inst.n > 100
        sols, times = run_repeated(inst, LARGE_REPEATS if large else SMALL_REPEATS, args.time_limit)
        milp = sols["MILP"]
        # gap is measured against the proven optimum when MILP has one,
        # otherwise against the multi-source optimum from capopt (a lower bound)
        if milp.status == "OPTIMAL":
            ref, ref_name = milp.objective, "MILP"
        else:
            ref, ref_name = lb, "capopt"
        for algo in ALGOS:
            s = sols[algo]
            gap = 100 * (s.objective - ref) / ref
            rows.append({
                "instance": name,
                "m": inst.m,
                "n": inst.n,
                "algorithm": algo,
                "status": s.status,
                "objective": round(s.objective, 3),  # 2 decimals turned x.325 into .32 / .33
                "gap_pct": round(gap, 2) + 0.0,  # +0.0 avoids "-0.00"
                "gap_ref": ref_name,
                "open": sum(s.open_facilities),
                "time_s": round(times[algo], 4),
                "_gap": gap,
            })
        print(f"done {name:<11} MILP {milp.status:<8} {times['MILP']:.2f}s", flush=True)

    print_tables(rows)

    out = ROOT / "results" / "benchmark.csv"
    out.parent.mkdir(exist_ok=True)
    with out.open("w", newline="") as f:
        fields = [k for k in rows[0] if not k.startswith("_")]
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    with (ROOT / "results" / "infeasible.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["instance", "capacity", "reasons"])
        w.writeheader()
        w.writerows(infeasible)
    print(f"\nsaved results/benchmark.csv, results/infeasible.csv")


def print_tables(rows: list[dict]) -> None:
    names = list(dict.fromkeys(r["instance"] for r in rows))
    print()
    head = f"{'inst':<11}{'MILP':>9}{'ref':>7}{'T_MILP':>8}" + "".join(f"{a:>9}" for a in ALGOS) + "   (gap %)"
    print(head)
    print("-" * len(head))
    for name in names:
        r = {x["algorithm"]: x for x in rows if x["instance"] == name}
        line = f"{name:<11}{r['MILP']['status'][:8]:>9}{r['MILP']['gap_ref']:>7}{r['MILP']['time_s']:>8.2f}"
        line += "".join(f"{r[a]['gap_pct']:>9.2f}" for a in ALGOS)
        print(line)

    groups = dict(GROUPS)
    groups["capa/b/c"] = [n for n in names if n.startswith(("capa", "capb", "capc"))]
    print()
    for g, members in groups.items():
        sel = [x for x in rows if x["instance"] in members]
        if not sel:
            continue
        gaps = "".join(f"{statistics.mean(x['_gap'] for x in sel if x['algorithm'] == a):>9.2f}" for a in ALGOS)
        ts = "".join(f"{statistics.mean(x['time_s'] for x in sel if x['algorithm'] == a):>9.3f}" for a in ALGOS)
        print(f"{g:<10} avg gap {gaps}")
        print(f"{'':<10} avg time{ts}")


if __name__ == "__main__":
    main()
