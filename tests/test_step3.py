from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.greedy import greedy1, greedy2
from src.milp import solve_milp
from src.models import CFLPInstance
from src.parser import parse_orlib_cflp
from src.verifier import verify_solution

STEMS = [
    "cap61", "cap62", "cap63", "cap64",
    "cap91", "cap92", "cap93", "cap94",
    "cap121", "cap122", "cap123", "cap124",
]


def test_synthetic() -> None:
    inst = CFLPInstance(
        name="synthetic_2x3", m=2, n=3,
        capacities=[10.0, 10.0], fixed_costs=[100.0, 120.0],
        demands=[4.0, 5.0, 6.0],
        costs=[[10.0, 20.0, 30.0], [15.0, 10.0, 12.0]],
    )
    for algo in (greedy1, greedy2):
        sol = algo(inst)
        ok, errs, _ = verify_solution(inst, sol)
        assert ok, f"{sol.algorithm}: {errs}"
        assert sol.objective >= 262.0 - 1e-6  # MILP optimum
        print(f"[PASS] synthetic_2x3 {sol.algorithm}: obj={sol.objective:.2f}")


def test_infeasible() -> None:
    # customer 1 is bigger than any facility
    inst = CFLPInstance(
        name="bad", m=2, n=2, capacities=[5.0, 5.0], fixed_costs=[1.0, 1.0],
        demands=[3.0, 6.0], costs=[[1.0, 1.0], [1.0, 1.0]],
    )
    for algo in (greedy1, greedy2):
        assert algo(inst).status == "INFEASIBLE"
    print("[PASS] greedy reports INFEASIBLE when a customer cannot fit")


def gap(obj: float, opt: float) -> float:
    return (obj - opt) / opt * 100.0


def test_orlib(data_dir: Path) -> None:
    header = (
        f"{'Instance':<8} | {'MILP':>12} | {'Greedy1':>12} | {'Gap1':>7} | {'T1(s)':>6} | "
        f"{'Greedy2':>12} | {'Gap2':>7} | {'T2(s)':>6}"
    )
    print()
    print(header)
    print("-" * len(header))
    gaps1, gaps2 = [], []
    for stem in STEMS:
        inst = parse_orlib_cflp(data_dir / f"{stem}.txt")
        opt = solve_milp(inst, time_limit=60.0)
        assert opt.status == "OPTIMAL"

        row = [f"{stem:<8}", f"{opt.objective:>12,.2f}"]
        for algo, gaps in ((greedy1, gaps1), (greedy2, gaps2)):
            sol = algo(inst)
            ok, errs, _ = verify_solution(inst, sol)
            assert ok, f"{stem} {sol.algorithm} failed verify_solution: {errs}"
            assert sol.objective >= opt.objective - 1e-6
            g = gap(sol.objective, opt.objective)
            gaps.append(g)
            row += [f"{sol.objective:>12,.2f}", f"{g:>6.2f}%", f"{sol.solve_time:>6.3f}"]
        print(" | ".join(row))

    print(f"\nAverage gap: greedy1 {sum(gaps1) / len(gaps1):.2f}%, greedy2 {sum(gaps2) / len(gaps2):.2f}%")


def main() -> int:
    test_synthetic()
    test_infeasible()
    test_orlib(PROJECT_ROOT / "data")
    print("\nAll Step 3 checks passed!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
