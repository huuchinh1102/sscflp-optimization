# Same notation as the problem: m facilities, n customers,
# s_i capacity, f_i opening cost, d_j demand, c_ij service cost.

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class CFLPInstance:
    name: str
    m: int
    n: int
    capacities: list[float]
    fixed_costs: list[float]
    demands: list[float]
    costs: list[list[float]]  # costs[i][j] = c_ij

    @property
    def total_demand(self) -> float:
        return sum(self.demands)

    @property
    def total_capacity(self) -> float:
        return sum(self.capacities)

    @property
    def max_demand(self) -> float:
        return max(self.demands) if self.demands else 0.0


@dataclass
class CFLPSolution:
    open_facilities: list[bool] = field(default_factory=list)  # y_i, length m
    assignment: list[int] = field(default_factory=list)  # assignment[j] = i, length n
    objective: float = 0.0
    solve_time: float = 0.0
    algorithm: str = ""
    status: str = ""
    bound: float = float("nan")  # MILP only: best lower bound found by the solver
