from __future__ import annotations

import math

from .models import CFLPInstance, CFLPSolution


def validate_instance(instance: CFLPInstance) -> list[str]:
    # returns a list of problems, empty means ok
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
    # Only necessary conditions: passing doesn't prove a solution exists.
    # cap41/81/111 fail here: some d_j is bigger than every s_i, which is fine
    # for multi-source but impossible when a customer can't be split.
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
    # checks every constraint and that the reported objective is right
    # returns (ok, errors, recomputed objective)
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
