from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.milp import solve_milp
from src.models import CFLPInstance
from src.parser import parse_capopt, parse_orlib_cflp
from src.verifier import verify_solution


def test_synthetic_milp() -> None:
    inst = CFLPInstance(
        name="synthetic_2x3",
        m=2,
        n=3,
        capacities=[10.0, 10.0],
        fixed_costs=[100.0, 120.0],
        demands=[4.0, 5.0, 6.0],
        costs=[
            [10.0, 20.0, 30.0],
            [15.0, 10.0, 12.0],
        ],
    )
    sol = solve_milp(inst, solver_name="SCIP", time_limit=10.0)
    assert sol.status == "OPTIMAL", f"Expected OPTIMAL, got {sol.status}"
    ok, errs, _ = verify_solution(inst, sol)
    assert ok, f"Solution failed verification: {errs}"
    assert abs(sol.objective - 262.0) < 1e-6, f"Expected 262.0, got {sol.objective}"
    print(f"[PASS] synthetic_2x3: obj={sol.objective:.2f}, time={sol.solve_time:.4f}s")


def test_infeasible_cap41(data_dir: Path) -> None:
    inst = parse_orlib_cflp(data_dir / "cap41.txt")
    sol = solve_milp(inst, solver_name="SCIP", time_limit=10.0)
    assert sol.status == "INFEASIBLE", f"Expected INFEASIBLE for cap41, got {sol.status}"
    print(f"[PASS] cap41 correctly reported {sol.status} ({sol.solve_time:.4f}s)")


def test_orlib_feasible_milp(data_dir: Path) -> None:
    optima = parse_capopt(data_dir / "capopt.txt")
    stems = [
        "cap61", "cap62", "cap63", "cap64",
        "cap91", "cap92", "cap93", "cap94",
        "cap121", "cap122", "cap123", "cap124",
    ]

    header = (
        f"{'Instance':<8} | {'m':>2} | {'n':>2} | {'Status':<8} | {'Open':>4} | "
        f"{'SSCFLP Opt':>12} | {'Multi-Src Opt':>13} | {'Gap vs MS':>9} | {'Time(s)':>7}"
    )
    print()
    print(header)
    print("-" * len(header))

    for stem in stems:
        inst = parse_orlib_cflp(data_dir / f"{stem}.txt")
        sol = solve_milp(inst, solver_name="SCIP", time_limit=60.0)
        assert sol.status == "OPTIMAL", f"{stem} did not reach OPTIMAL: {sol.status}"

        ok, errs, _ = verify_solution(inst, sol)
        assert ok, f"{stem} failed verify_solution: {errs}"

        ms_opt = optima[stem]
        assert sol.objective >= ms_opt - 1e-2, (
            f"{stem} SSCFLP ({sol.objective}) < Multi-Src Opt ({ms_opt})"
        )
        gap_pct = (sol.objective - ms_opt) / ms_opt * 100.0
        n_open = sum(sol.open_facilities)

        print(
            f"{stem:<8} | {inst.m:>2} | {inst.n:>2} | {sol.status:<8} | {n_open:>4} | "
            f"{sol.objective:>12,.3f} | {ms_opt:>13,.3f} | {gap_pct:>8.3f}% | {sol.solve_time:>7.3f}"
        )


def main() -> int:
    data_dir = PROJECT_ROOT / "data"
    test_synthetic_milp()
    test_infeasible_cap41(data_dir)
    test_orlib_feasible_milp(data_dir)
    print("\nAll Step 2 checks passed!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
