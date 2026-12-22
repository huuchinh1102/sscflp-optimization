# Compares the three versions of greedy1 tried during development, on all 36 configurations:
#   v1: sort customers by c_ij, no pull back
#   v2: sort by c_ij / d_j, no pull back
#   v3: sort by c_ij / d_j + pull assigned customers to the new facility (final)
from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import greedy1, parse_capopt, parse_orlib_cflp, solve_milp, verify_solution

GROUPS = {
    "s=15000": [f"cap{g}{v}" for g in (6, 9, 12) for v in (1, 2, 3, 4)],
    "s=58268": [f"cap{g}{v}" for g in (7, 10, 13) for v in (1, 2, 3, 4)],
    "capa/b/c": ["capa", "capb", "capc"],
}
VERSIONS = {
    "v1": dict(by_ratio=False, pull_back=False),
    "v2": dict(by_ratio=True, pull_back=False),
    "v3": dict(by_ratio=True, pull_back=True),
}


def configs(group, optima):
    """(name, instance, reference cost, reference name)"""
    if group != "capa/b/c":
        for name in GROUPS[group]:
            inst = parse_orlib_cflp(ROOT / "data" / f"{name}.txt")
            yield name, inst, solve_milp(inst).objective, "MILP"  # small: MILP is optimal in < 1 s
        return
    for big in GROUPS[group]:
        caps = sorted(int(k.split("_cap")[1]) for k in optima if k.startswith(f"{big}_cap"))
        for cap in caps:
            inst = parse_orlib_cflp(ROOT / "data" / f"{big}.txt", capacity_override=cap)
            yield f"{big}_{cap}", inst, optima[f"{big}_cap{cap}"], "capopt"  # lower bound


def main() -> None:
    optima = parse_capopt(ROOT / "data" / "capopt.txt")
    rows = []
    print(f"{'inst':<11}" + "".join(f"{v:>9}" for v in VERSIONS) + "   (gap %)")
    for group in GROUPS:
        gaps = {v: [] for v in VERSIONS}
        for name, inst, ref, ref_name in configs(group, optima):
            line = f"{name:<11}"
            for v, opts in VERSIONS.items():
                sol = greedy1(inst, **opts)
                ok, errs, _ = verify_solution(inst, sol)
                if not ok:
                    raise RuntimeError(f"{name} {v} invalid: {errs[:3]}")
                gap = 100 * (sol.objective - ref) / ref
                gaps[v].append(gap)
                rows.append({"group": group, "instance": name, "version": v, "objective": round(sol.objective, 3),
                             "gap_pct": round(gap, 4), "gap_ref": ref_name, "open": sum(sol.open_facilities)})
                line += f"{gap:>9.2f}"
            print(line, flush=True)
        print(f"{'avg ' + group:<11}" + "".join(f"{sum(g) / len(g):>9.2f}" for g in gaps.values()) + "\n")
    out = ROOT / "results" / "greedy1_versions.csv"
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"saved {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
