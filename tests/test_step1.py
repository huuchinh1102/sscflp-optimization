"""Step 1 verification: OR-Library parsing, instance validation, and solution verifier tests."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile

# Allow running directly as `python tests/test_step1.py`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.models import CFLPInstance, CFLPSolution
from src.parser import parse_capopt, parse_orlib_cflp
from src.verifier import (
    check_sscflp_necessary_feasibility,
    compute_objective,
    validate_instance,
    verify_solution,
)


def _build_trivial_feasible_solution(instance: CFLPInstance) -> CFLPSolution:
    """Construct a simple valid SSCFLP solution (first-fit decreasing) for verifier testing."""
    remaining = list(instance.capacities)
    open_fac = [False] * instance.m
    assignment = [-1] * instance.n

    customer_order = sorted(range(instance.n), key=lambda j: instance.demands[j], reverse=True)
    for j in customer_order:
        d_j = instance.demands[j]
        candidates = [i for i in range(instance.m) if remaining[i] >= d_j]
        assert candidates, f"No facility can fit customer {j} with demand {d_j}"
        best_i = min(candidates, key=lambda i: instance.costs[i][j])
        assignment[j] = best_i
        open_fac[best_i] = True
        remaining[best_i] -= d_j

    obj = compute_objective(instance, open_fac, assignment)
    return CFLPSolution(
        open_facilities=open_fac,
        assignment=assignment,
        objective=obj,
        algorithm="trivial_test",
        status="FEASIBLE",
    )


def test_orlib_instances(data_dir: Path) -> None:
    """Parse and validate all downloaded OR-Library instances and print summary table."""
    capopt_path = data_dir / "capopt.txt"
    assert capopt_path.exists(), f"Missing {capopt_path}"
    optima = parse_capopt(capopt_path)
    assert len(optima) >= 37, f"Expected >= 37 capopt entries, got {len(optima)}"

    instance_files = sorted(
        p for p in data_dir.glob("cap*.txt") if p.name.lower() != "capopt.txt"
    )
    expected_feasible = {
        *(f"cap6{k}" for k in range(1, 5)),
        *(f"cap9{k}" for k in range(1, 5)),
        *(f"cap12{k}" for k in range(1, 5)),
        "capa",
    }
    assert len(instance_files) >= 14, f"Expected >= 14 instance files, got {len(instance_files)}"

    header = (
        f"{'Instance':<8} | {'m':>3} | {'n':>4} | {'Total Dem':>10} | "
        f"{'Max Dem':>8} | {'Cap (min..max)':<15} | {'Cap/Dem':>7} | "
        f"{'Multi-Src Opt':>14} | {'Struct':<6} | {'SSCFLP Feas'}"
    )
    print(header)
    print("-" * len(header))

    for path in instance_files:
        stem = path.stem.lower()
        cap_override = 8000.0 if stem == "capa" else None
        inst = parse_orlib_cflp(path, capacity_override=cap_override)

        struct_errors = validate_instance(inst)
        assert not struct_errors, f"Structural errors in {inst.name}: {struct_errors}"

        feasible, reasons = check_sscflp_necessary_feasibility(inst)
        if stem == "cap41":
            assert not feasible, "Expected cap41 to fail SSCFLP necessary feasibility."
        elif stem in expected_feasible:
            assert feasible, f"Expected {inst.name} to be SSCFLP-feasible, got {reasons}"

        cap_dem = inst.total_capacity / inst.total_demand
        cap_range = f"{min(inst.capacities):.0f}..{max(inst.capacities):.0f}"
        opt_key = "capa_cap8000" if stem == "capa" else stem
        opt_val = optima.get(opt_key)
        opt_str = f"{opt_val:,.3f}" if opt_val is not None else "N/A"
        feas_str = "YES" if feasible else f"NO ({len(reasons)} cust > cap)"

        print(
            f"{inst.name:<8} | {inst.m:>3} | {inst.n:>4} | {inst.total_demand:>10,.1f} | "
            f"{inst.max_demand:>8,.1f} | {cap_range:<15} | {cap_dem:>7.2f} | "
            f"{opt_str:>14} | {'OK':<6} | {feas_str}"
        )

    # Verify a valid solution constructed on cap61 (SSCFLP-feasible)
    cap61 = parse_orlib_cflp(data_dir / "cap61.txt")
    sol_61 = _build_trivial_feasible_solution(cap61)
    ok, errs, recomp = verify_solution(cap61, sol_61)
    assert ok, f"Trivial cap61 solution failed verification: {errs}"
    assert recomp >= optima["cap61"] - 1e-6, (
        f"SSCFLP feasible objective ({recomp}) cannot be below multi-source opt ({optima['cap61']})."
    )
    print(
        f"\n[PASS] cap61 trivial feasible solution verified "
        f"(obj={recomp:,.3f} >= multi-src opt {optima['cap61']:,.3f})."
    )


def test_verifier_unit_cases() -> None:
    """Run synthetic positive and negative tests on verify_solution, feasibility, and parser edge cases."""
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
    assert validate_instance(inst) == []
    feas, reasons = check_sscflp_necessary_feasibility(inst)
    assert feas and not reasons

    # Infeasible synthetic instance (demand 12 > max capacity 10)
    infeas_inst = CFLPInstance(
        name="synthetic_infeas",
        m=2,
        n=2,
        capacities=[10.0, 10.0],
        fixed_costs=[50.0, 50.0],
        demands=[5.0, 12.0],
        costs=[[1.0, 2.0], [3.0, 4.0]],
    )
    assert validate_instance(infeas_inst) == []
    feas_bad, reasons_bad = check_sscflp_necessary_feasibility(infeas_inst)
    assert not feas_bad and any("exceeds every facility's capacity" in r for r in reasons_bad)

    # Valid solution: facility 0 serves {0, 1} (load=9 <= 10), facility 1 serves {2} (load=6 <= 10)
    # Obj = 100 + 120 + (10 + 20 + 12) = 262.0
    valid_sol = CFLPSolution(
        open_facilities=[True, True],
        assignment=[0, 0, 1],
        objective=262.0,
    )
    ok, errs, recomp = verify_solution(inst, valid_sol)
    assert ok and not errs and abs(recomp - 262.0) < 1e-9

    # Invalid 1: customer assigned to closed facility
    closed_sol = CFLPSolution(
        open_facilities=[True, False],
        assignment=[0, 0, 1],
        objective=142.0,
    )
    ok, errs, _ = verify_solution(inst, closed_sol)
    assert not ok and any("closed facility" in e for e in errs)

    # Invalid 2: capacity exceeded (facility 0 serves all 3: load=15 > 10)
    cap_sol = CFLPSolution(
        open_facilities=[True, False],
        assignment=[0, 0, 0],
        objective=160.0,
    )
    ok, errs, _ = verify_solution(inst, cap_sol)
    assert not ok and any("exceeds allowed capacity" in e for e in errs)

    # Invalid 3: out-of-range facility index
    idx_sol = CFLPSolution(
        open_facilities=[True, True],
        assignment=[0, 2, 1],
        objective=262.0,
    )
    ok, errs, _ = verify_solution(inst, idx_sol)
    assert not ok and any("out-of-range" in e for e in errs)

    # Invalid 4: mismatched objective
    obj_sol = CFLPSolution(
        open_facilities=[True, True],
        assignment=[0, 0, 1],
        objective=999.0,
    )
    ok, errs, _ = verify_solution(inst, obj_sol)
    assert not ok and any("Objective mismatch" in e for e in errs)

    # Parser test for "capacity" literal token
    sample_text = "1 1\ncapacity 50.0\n10\n25.0\n"
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_file = Path(tmp_dir) / "cap_literal.txt"
        tmp_file.write_text(sample_text, encoding="utf-8")

        inst_inf = parse_orlib_cflp(tmp_file)
        assert inst_inf.capacities == [float("inf")]
        assert validate_instance(inst_inf) == []

        inst_override = parse_orlib_cflp(tmp_file, capacity_override=8000.0)
        assert inst_override.capacities == [8000.0]
        assert validate_instance(inst_override) == []

    print("[PASS] All synthetic verifier, feasibility, and parser edge-case unit tests passed.")


def main() -> int:
    data_dir = PROJECT_ROOT / "data"
    test_orlib_instances(data_dir)
    test_verifier_unit_cases()
    print("\nAll Step 1 checks passed!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
