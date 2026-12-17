from __future__ import annotations

import time

from .models import CFLPInstance, CFLPSolution

EPS = 1e-9


class LocalSearch:
    def __init__(self, instance: CFLPInstance, start: CFLPSolution):
        self.inst = instance
        self.open = list(start.open_facilities)
        self.assign = list(start.assignment)
        self.load = [0.0] * instance.m
        self.count = [0] * instance.m
        for j, i in enumerate(self.assign):
            self.load[i] += instance.demands[j]
            self.count[i] += 1
        # facilities open but without customers are wasted money, close them now
        self.obj = start.objective
        for i in range(instance.m):
            if self.open[i] and self.count[i] == 0:
                self.open[i] = False
                self.obj -= instance.fixed_costs[i]

    def delta(self, moves: list[tuple[int, int]]) -> float:
        """Cost change of moving each customer j to facility k, (j, k) in moves.
        c_kj - c_ij per customer, + f_k if k was closed, - f_i if i ends up empty."""
        c, f = self.inst.costs, self.inst.fixed_costs
        total = 0.0
        lost = {}
        opened = set()
        for j, k in moves:
            i = self.assign[j]
            total += c[k][j] - c[i][j]
            lost[i] = lost.get(i, 0) + 1
            if not self.open[k]:
                opened.add(k)
        gained = {k for _, k in moves}
        for k in opened:
            total += f[k]
        for i, n_lost in lost.items():
            if n_lost == self.count[i] and i not in gained:
                total -= f[i]
        return total

    def apply(self, moves: list[tuple[int, int]], delta: float) -> None:
        d = self.inst.demands
        for j, k in moves:
            i = self.assign[j]
            self.assign[j] = k
            self.load[i] -= d[j]
            self.load[k] += d[j]
            self.count[i] -= 1
            self.count[k] += 1
            self.open[k] = True
        for i in range(self.inst.m):
            if self.open[i] and self.count[i] == 0:
                self.open[i] = False
        self.obj += delta

    def fits(self, k: int, j: int, extra: float = 0.0) -> bool:
        return self.load[k] + extra + self.inst.demands[j] <= self.inst.capacities[k] + EPS

    def relocate(self, customers: list[int], targets: list[int]):
        """Send customers (big demand first) to the cheapest target with room.
        Returns the move list, or None if someone does not fit."""
        c, d = self.inst.costs, self.inst.demands
        added = {k: 0.0 for k in targets}
        moves = []
        for j in sorted(customers, key=lambda j: -d[j]):
            room = [k for k in targets if self.fits(k, j, added[k])]
            if not room:
                return None
            k = min(room, key=lambda k: c[k][j])
            added[k] += d[j]
            moves.append((j, k))
        return moves

    def customers_of(self, i: int) -> list[int]:
        return [j for j in range(self.inst.n) if self.assign[j] == i]

    # each neighbourhood returns the best (delta, moves) it can find, or None

    def best_reassign(self):
        best = None
        for j in range(self.inst.n):
            i = self.assign[j]
            for k in range(self.inst.m):
                if k == i or not self.open[k] or not self.fits(k, j):
                    continue
                mv = [(j, k)]
                dl = self.delta(mv)
                if best is None or dl < best[0]:
                    best = (dl, mv)
        return best

    def best_close(self):
        best = None
        opened = [k for k in range(self.inst.m) if self.open[k]]
        for i in opened:
            mv = self.relocate(self.customers_of(i), [k for k in opened if k != i])
            if mv is None:
                continue
            dl = self.delta(mv)
            if best is None or dl < best[0]:
                best = (dl, mv)
        return best

    def best_open(self):
        c, d = self.inst.costs, self.inst.demands
        best = None
        for k in range(self.inst.m):
            if self.open[k]:
                continue
            # pull customers that are cheaper at k, biggest saving first
            gain = [j for j in range(self.inst.n) if c[k][j] < c[self.assign[j]][j]]
            gain.sort(key=lambda j: c[k][j] - c[self.assign[j]][j])
            mv, added = [], 0.0
            for j in gain:
                if self.fits(k, j, added):
                    mv.append((j, k))
                    added += d[j]
            if not mv:
                continue
            dl = self.delta(mv)
            if best is None or dl < best[0]:
                best = (dl, mv)
        return best

    def best_swap(self):
        best = None
        opened = [k for k in range(self.inst.m) if self.open[k]]
        closed = [k for k in range(self.inst.m) if not self.open[k]]
        for i in opened:
            custs = self.customers_of(i)
            others = [k for k in opened if k != i]
            for k in closed:
                mv = self.relocate(custs, others + [k])
                if mv is None or all(t != k for _, t in mv):
                    continue  # k unused -> this is just a close move
                dl = self.delta(mv)
                if best is None or dl < best[0]:
                    best = (dl, mv)
        return best

    def run(self, on_move=None) -> None:
        neighbourhoods = [
            ("reassign", self.best_reassign),
            ("close", self.best_close),
            ("open", self.best_open),
            ("swap", self.best_swap),
        ]
        improved = True
        while improved:
            improved = False
            for name, search in neighbourhoods:
                found = search()
                if found and found[0] < -EPS:
                    self.apply(found[1], found[0])
                    if on_move:
                        on_move(name, found[0], self)
                    improved = True
                    break  # go back to the cheapest neighbourhood


def local_search(instance: CFLPInstance, start: CFLPSolution, on_move=None) -> CFLPSolution:
    if start.status == "INFEASIBLE":
        return start
    t0 = time.perf_counter()
    ls = LocalSearch(instance, start)
    ls.run(on_move)
    return CFLPSolution(
        open_facilities=ls.open,
        assignment=ls.assign,
        objective=ls.obj,
        solve_time=start.solve_time + time.perf_counter() - t0,
        algorithm=f"{start.algorithm}+LS",
        status="FEASIBLE",
    )
