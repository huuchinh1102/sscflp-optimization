"""Instance validation and solution verification for SSCFLP (Đề 4)."""

from __future__ import annotations

import math

from .models import CFLPInstance, CFLPSolution


def validate_instance(instance: CFLPInstance) -> list[str]:
    """Validate structural dimensions and numeric validity of an instance.

    Returns a list of human-readable error strings (empty if valid).
    """
    errors: list[str] = []

    if instance.m <= 0:
        errors.append(f"Number of facilities m must be > 0, got {instance.m}.")
    if instance.n <= 0:
        errors.append(f"Number of customers n must be > 0, got {instance.n}.")
    if errors:
        return errors

    if len(instance.capacities) != instance.m:
        errors.append(
            f"capacities length ({len(instance.capacities)}) != m ({instance.m})."
        )
    if len(instance.fixed_costs) != instance.m:
        errors.append(
            f"fixed_costs length ({len(instance.fixed_costs)}) != m ({instance.m})."
        )
    if len(instance.demands) != instance.n:
        errors.append(
            f"demands length ({len(instance.demands)}) != n ({instance.n})."
        )
    if len(instance.costs) != instance.m:
        errors.append(f"costs row count ({len(instance.costs)}) != m ({instance.m}).")
    else:
        for i, row in enumerate(instance.costs):
            if len(row) != instance.n:
                errors.append(
                    f"costs[{i}] length ({len(row)}) != n ({instance.n})."
                )
                break

    if errors:
        return errors

    for i, s_i in enumerate(instance.capacities):
        if math.isnan(s_i) or s_i < 0:
            errors.append(f"Facility {i} has invalid capacity s_{i} = {s_i}.")
    for i, f_i in enumerate(instance.fixed_costs):
        if not math.isfinite(f_i) or f_i < 0:
            errors.append(f"Facility {i} has invalid fixed cost f_{i} = {f_i}.")
    for j, d_j in enumerate(instance.demands):
        if not math.isfinite(d_j) or d_j < 0:
            errors.append(f"Customer {j} has invalid demand d_{j} = {d_j}.")
    for i in range(instance.m):
        for j in range(instance.n):
            c_ij = instance.costs[i][j]
            if not math.isfinite(c_ij) or c_ij < 0:
                errors.append(
                    f"Invalid service cost c[{i}][{j}] = {c_ij} (must be finite and >= 0)."
                )
                break

    return errors


def check_sscflp_necessary_feasibility(instance: CFLPInstance) -> tuple[bool, list[str]]:
    """Check necessary feasibility conditions for Single-Source CFLP (x_ij in {0, 1}).

    Returns (is_potentially_feasible, reasons).
    Note: Some OR-Library files (e.g., cap41, cap81, cap111) are multi-source
    feasible but strictly SSCFLP-infeasible because max(d_j) > max(s_i).
    """
    reasons: list[str] = []

    if instance.total_capacity < instance.total_demand:
        reasons.append(
            f"Total capacity ({instance.total_capacity}) < total demand ({instance.total_demand})."
        )

    for j, d_j in enumerate(instance.demands):
        if not any(s_i >= d_j for s_i in instance.capacities):
            reasons.append(
                f"Customer {j} demand ({d_j}) exceeds every facility's capacity."
            )

    return len(reasons) == 0, reasons


def compute_objective(
    instance: CFLPInstance,
    open_facilities: list[bool],
    assignment: list[int],
) -> float:
    """Compute SSCFLP objective: sum_i f_i * y_i + sum_j c_{assignment[j], j}."""
    fixed_total = sum(
        instance.fixed_costs[i]
        for i, is_open in enumerate(open_facilities)
        if is_open
    )
    service_total = sum(
        instance.costs[assignment[j]][j] for j in range(instance.n)
    )
    return fixed_total + service_total


def verify_solution(
    instance: CFLPInstance,
    solution: CFLPSolution,
    tol: float = 1e-6,
) -> tuple[bool, list[str], float]:
    """Verify all SSCFLP constraints and objective consistency for a candidate solution.

    Returns (is_valid, errors, recomputed_objective).
    """
    errors: list[str] = []

    if len(solution.open_facilities) != instance.m:
        errors.append(
            f"open_facilities length ({len(solution.open_facilities)}) != m ({instance.m})."
        )
    if len(solution.assignment) != instance.n:
        errors.append(
            f"assignment length ({len(solution.assignment)}) != n ({instance.n})."
        )
    if errors:
        return False, errors, float("nan")

    loads = [0.0] * instance.m

    for j, fac in enumerate(solution.assignment):
        if not isinstance(fac, int) or isinstance(fac, bool) or not (0 <= fac < instance.m):
            errors.append(
                f"Customer {j} assigned to out-of-range facility index {fac} (expected 0..{instance.m - 1})."
            )
            continue

        if not solution.open_facilities[fac]:
            errors.append(
                f"Customer {j} assigned to closed facility {fac} (violates x_ij <= y_i)."
            )

        loads[fac] += instance.demands[j]

    for i in range(instance.m):
        allowed = instance.capacities[i] if solution.open_facilities[i] else 0.0
        if loads[i] > allowed + tol:
            errors.append(
                f"Facility {i} load ({loads[i]:.6g}) exceeds allowed capacity ({allowed:.6g})."
            )

    if any(
        not isinstance(fac, int) or isinstance(fac, bool) or not (0 <= fac < instance.m)
        for fac in solution.assignment
    ):
        return False, errors, float("nan")

    recomputed = compute_objective(
        instance, solution.open_facilities, solution.assignment
    )
    scale = max(1.0, abs(recomputed))
    if not math.isfinite(solution.objective) or abs(recomputed - solution.objective) > tol * scale:
        errors.append(
            f"Objective mismatch: reported={solution.objective}, recomputed={recomputed}."
        )

    return len(errors) == 0, errors, recomputed
