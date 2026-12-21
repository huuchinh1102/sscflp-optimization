from __future__ import annotations

import time

from .models import CFLPInstance, CFLPSolution
from .verifier import compute_objective


def _make_solution(instance, open_fac, assign, t0, name) -> CFLPSolution:
    elapsed = time.perf_counter() - t0
    if any(a < 0 for a in assign):
        return CFLPSolution(open_fac, assign, float("inf"), elapsed, name, "INFEASIBLE")
    obj = compute_objective(instance, open_fac, assign)
    return CFLPSolution(open_fac, assign, obj, elapsed, name, "FEASIBLE")


def greedy1(instance: CFLPInstance, by_ratio: bool = True, pull_back: bool = True) -> CFLPSolution:
    """Open facilities one by one, each time the one with the lowest
    (f_i + service cost) / demand served over the still unassigned customers.
    by_ratio=False sorts customers by c_ij instead of c_ij / d_j,
    pull_back=False skips moving assigned customers to the new facility
    (the two earlier versions, see scripts/greedy1_versions.py)."""
    t0 = time.perf_counter()
    m, n = instance.m, instance.n
    d, c, f, s = instance.demands, instance.costs, instance.fixed_costs, instance.capacities

    open_fac = [False] * m
    assign = [-1] * n
    load = [0.0] * m
    unassigned = set(range(n))

    while unassigned:
        best = None  # (ratio, i, customers)
        for i in range(m):
            if open_fac[i]:
                continue
            # cheapest per unit of demand first, keep the prefix with the best ratio
            if by_ratio:
                key = lambda j: c[i][j] / max(d[j], 1e-9)
            else:
                key = lambda j: c[i][j]
            cost, served, taken = f[i], 0.0, []
            best_i = None
            for j in sorted(unassigned, key=key):
                if served + d[j] > s[i]:
                    continue
                cost += c[i][j]
                served += d[j]
                taken.append(j)
                ratio = cost / served if served > 0 else float("inf")
                if best_i is None or ratio < best_i[0]:
                    best_i = (ratio, len(taken))
            if best_i and (best is None or best_i[0] < best[0]):
                best = (best_i[0], i, taken[: best_i[1]])

        if best is None:
            break
        _, i, customers = best
        open_fac[i] = True
        for j in customers:
            assign[j] = i
            load[i] += d[j]
            unassigned.discard(j)
        # already assigned customers move to i if it is cheaper and i still has room
        if pull_back:
            for j in range(n):
                k = assign[j]
                if k >= 0 and k != i and c[i][j] < c[k][j] and load[i] + d[j] <= s[i]:
                    assign[j] = i
                    load[k] -= d[j]
                    load[i] += d[j]

    # leftovers (no closed facility can take them): try slack of open ones
    for j in sorted(unassigned, key=lambda j: -d[j]):
        cands = [i for i in range(m) if open_fac[i] and load[i] + d[j] <= s[i]]
        if cands:
            i = min(cands, key=lambda i: c[i][j])
            assign[j] = i
            load[i] += d[j]

    return _make_solution(instance, open_fac, assign, t0, "greedy1")


def greedy2(instance: CFLPInstance) -> CFLPSolution:
    """Hard customers (big demand) first, each goes to the facility with the
    smallest extra cost: c_ij if already open, f_i + c_ij if not."""
    t0 = time.perf_counter()
    m, n = instance.m, instance.n
    d, c, f, s = instance.demands, instance.costs, instance.fixed_costs, instance.capacities

    open_fac = [False] * m
    assign = [-1] * n
    load = [0.0] * m

    for j in sorted(range(n), key=lambda j: -d[j]):
        best_i, best_cost = -1, float("inf")
        for i in range(m):
            if load[i] + d[j] > s[i]:
                continue
            extra = c[i][j] if open_fac[i] else f[i] + c[i][j]
            if extra < best_cost:
                best_i, best_cost = i, extra
        if best_i < 0:
            break  # nobody can take j -> infeasible
        open_fac[best_i] = True
        assign[j] = best_i
        load[best_i] += d[j]

    return _make_solution(instance, open_fac, assign, t0, "greedy2")
