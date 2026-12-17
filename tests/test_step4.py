from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.greedy import greedy1, greedy2
from src.local_search import local_search
from src.milp import solve_milp
from src.models import CFLPInstance
from src.parser import parse_orlib_cflp
from src.verifier import compute_objective, verify_solution

STEMS = [
    "cap61", "cap62", "cap63", "cap64",
    "cap91", "cap92", "cap93", "cap94",
    "cap121", "cap122", "cap123", "cap124",
]


def check_deltas(inst: CFLPInstance, start) -> dict[str, int]:
    used = {"reassign": 0, "close": 0, "open": 0, "swap": 0}

    def on_move(name, delta, ls):
        real = compute_objective(inst, ls.open, ls.assign)
        assert abs(real - ls.obj) < 1e-6, f"{inst.name} {name}: tracked {ls.obj}, real {real}"
        assert delta < 0
        used[name] += 1

    local_search(inst, start, on_move=on_move)
    return used


def test_synthetic() -> None:
    inst = CFLPInstance(
        name="synthetic_2x3", m=2, n=3,
        capacities=[10.0, 10.0], fixed_costs=[100.0, 120.0],
        demands=[4.0, 5.0, 6.0],
        costs=[[10.0, 20.0, 30.0], [15.0, 10.0, 12.0]],
    )
    g = greedy2(inst)
    sol = local_search(inst, g)
    ok, errs, _ = verify_solution(inst, sol)
    assert ok, errs
    # 270 is a local optimum here: reaching 262 needs swapping two customers,
    # which none of the 4 moves does
    assert 262.0 - 1e-6 <= sol.objective <= g.objective + 1e-6, sol.objective
    print(f"[PASS] synthetic_2x3: greedy2 {g.objective:.2f} -> LS {sol.objective:.2f} (optimum 262)")


def test_delta(data_dir: Path) -> None:
    total = {"reassign": 0, "close": 0, "open": 0, "swap": 0}
    for stem in ["cap61", "cap64", "cap94", "cap124"]:
        inst = parse_orlib_cflp(data_dir / f"{stem}.txt")
        for algo in (greedy1, greedy2):
            for name, cnt in check_deltas(inst, algo(inst)).items():
                total[name] += cnt
    print(f"[PASS] delta matches compute_objective after every move, moves used: {total}")


def gap(obj: float, opt: float) -> float:
    return (obj - opt) / opt * 100.0


def test_orlib(data_dir: Path) -> None:
    header = (
        f"{'Instance':<8} | {'MILP':>12} | {'G1':>7} | {'G1+LS':>7} | "
        f"{'G2':>7} | {'G2+LS':>7} | {'Best LS':>12} | {'T_MILP':>6} | {'T_LS':>6}"
    )
    print("\nGap (%) so voi MILP")
    print(header)
    print("-" * len(header))
    sums = [0.0] * 4
    for stem in STEMS:
        inst = parse_orlib_cflp(data_dir / f"{stem}.txt")
        opt = solve_milp(inst, time_limit=60.0)
        assert opt.status == "OPTIMAL"

        gaps, best, t_ls = [], None, 0.0
        for algo in (greedy1, greedy2):
            g = algo(inst)
            s = local_search(inst, g)
            for sol in (g, s):
                ok, errs, _ = verify_solution(inst, sol)
                assert ok, f"{stem} {sol.algorithm}: {errs}"
            assert s.objective <= g.objective + 1e-6, f"{stem}: LS worse than {g.algorithm}"
            assert s.objective >= opt.objective - 1e-6
            gaps += [gap(g.objective, opt.objective), gap(s.objective, opt.objective)]
            best = s if best is None or s.objective < best.objective else best
            t_ls = max(t_ls, s.solve_time)
        sums = [a + b for a, b in zip(sums, gaps)]
        print(
            f"{stem:<8} | {opt.objective:>12,.2f} | " + " | ".join(f"{x:>6.2f}%" for x in gaps)
            + f" | {best.objective:>12,.2f} | {opt.solve_time:>6.3f} | {t_ls:>6.3f}"
        )
    avg = " | ".join(f"{x / len(STEMS):>6.2f}%" for x in sums)
    print(f"{'Average':<8} | {'':>12} | {avg}")


def main() -> int:
    data_dir = PROJECT_ROOT / "data"
    test_synthetic()
    test_delta(data_dir)
    test_orlib(data_dir)
    print("\nAll Step 4 checks passed!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
