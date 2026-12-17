from __future__ import annotations

import math
import time

from ortools.linear_solver import pywraplp

from .models import CFLPInstance, CFLPSolution

_STATUS_MAP = {
    pywraplp.Solver.OPTIMAL: "OPTIMAL",
    pywraplp.Solver.FEASIBLE: "FEASIBLE",
    pywraplp.Solver.INFEASIBLE: "INFEASIBLE",
    pywraplp.Solver.UNBOUNDED: "UNBOUNDED",
    pywraplp.Solver.ABNORMAL: "ABNORMAL",
    pywraplp.Solver.NOT_SOLVED: "NOT_SOLVED",
}


def solve_milp(
    instance: CFLPInstance,
    solver_name: str = "SCIP",
    time_limit: float | None = 60.0,
) -> CFLPSolution:
    """Solve SSCFLP exactly using OR-Tools MILP solver."""
    solver = pywraplp.Solver.CreateSolver(solver_name)
    if solver is None:
        raise RuntimeError(f"OR-Tools solver '{solver_name}' is not available.")

    if time_limit is not None:
        solver.SetTimeLimit(int(time_limit * 1000))

    m, n = instance.m, instance.n
    y = [solver.BoolVar(f"y_{i}") for i in range(m)]
    x = [[solver.BoolVar(f"x_{i}_{j}") for j in range(n)] for i in range(m)]

    # Each customer is served by exactly one facility
    for j in range(n):
        solver.Add(sum(x[i][j] for i in range(m)) == 1)

    # Capacity limit for each facility (skip if uncapacitated)
    for i in range(m):
        cap = instance.capacities[i]
        if not math.isinf(cap):
            solver.Add(
                sum(instance.demands[j] * x[i][j] for j in range(n)) <= cap * y[i]
            )

    # Linking constraints x_ij <= y_i tighten the LP relaxation
    for i in range(m):
        for j in range(n):
            solver.Add(x[i][j] <= y[i])

    obj = solver.Objective()
    for i in range(m):
        obj.SetCoefficient(y[i], instance.fixed_costs[i])
        for j in range(n):
            obj.SetCoefficient(x[i][j], instance.costs[i][j])
    obj.SetMinimization()

    t0 = time.perf_counter()
    raw_status = solver.Solve()
    elapsed = time.perf_counter() - t0
    status = _STATUS_MAP.get(raw_status, f"UNKNOWN({raw_status})")

    if raw_status not in (pywraplp.Solver.OPTIMAL, pywraplp.Solver.FEASIBLE):
        return CFLPSolution(
            open_facilities=[],
            assignment=[],
            objective=float("inf"),
            solve_time=elapsed,
            algorithm=f"MILP({solver_name})",
            status=status,
        )

    open_facilities = [y[i].solution_value() > 0.5 for i in range(m)]
    assignment = [
        max(range(m), key=lambda i: x[i][j].solution_value()) for j in range(n)
    ]

    return CFLPSolution(
        open_facilities=open_facilities,
        assignment=assignment,
        objective=solver.Objective().Value(),
        solve_time=elapsed,
        algorithm=f"MILP({solver_name})",
        status=status,
    )
