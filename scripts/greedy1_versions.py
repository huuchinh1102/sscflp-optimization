# Compares the three versions of greedy1 tried during development:
#   v1: sort customers by c_ij, no pull back
#   v2: sort by c_ij / d_j, no pull back
#   v3: sort by c_ij / d_j + pull assigned customers to the new facility (final)
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import greedy1, parse_orlib_cflp, solve_milp, verify_solution

INSTANCES = [f"cap{k}{s}" for k in (6, 9, 12) for s in (1, 2, 3, 4)]
VERSIONS = {
    "v1": dict(by_ratio=False, pull_back=False),
    "v2": dict(by_ratio=True, pull_back=False),
    "v3": dict(by_ratio=True, pull_back=True),
}


def main() -> None:
    print(f"{'inst':<8}" + "".join(f"{v:>9}" for v in VERSIONS) + "   (gap % vs MILP)")
    gaps = {v: [] for v in VERSIONS}
    for name in INSTANCES:
        inst = parse_orlib_cflp(ROOT / "data" / f"{name}.txt")
        best = solve_milp(inst).objective
        line = f"{name:<8}"
        for v, opts in VERSIONS.items():
            sol = greedy1(inst, **opts)
            ok, errs, _ = verify_solution(inst, sol)
            if not ok:
                raise RuntimeError(f"{name} {v} invalid: {errs[:3]}")
            gap = 100 * (sol.objective - best) / best
            gaps[v].append(gap)
            line += f"{gap:>9.2f}"
        print(line)
    print(f"{'avg':<8}" + "".join(f"{sum(g) / len(g):>9.2f}" for g in gaps.values()))


if __name__ == "__main__":
    main()
