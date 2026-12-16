"""Core data structures for the Single-Source Capacitated Facility Location Problem (SSCFLP).

Mathematical notation matches Đề 4:
- m = |I|: number of candidate facilities
- n = |J|: number of customers
- s_i: capacity of facility i
- f_i: fixed opening cost of facility i
- d_j: demand of customer j
- c_{ij}: total service cost of assigning customer j to facility i
- y_i in {0, 1}: whether facility i is open
- x_{ij} in {0, 1}: whether customer j is assigned to facility i
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class CFLPInstance:
    """Problem instance for SSCFLP."""

    name: str
    m: int
    n: int
    capacities: list[float]
    fixed_costs: list[float]
    demands: list[float]
    costs: list[list[float]]  # costs[i][j] = c_{ij}, shape m x n

    @property
    def total_demand(self) -> float:
        """Sum of all customer demands sum_j d_j."""
        return sum(self.demands)

    @property
    def total_capacity(self) -> float:
        """Sum of all candidate facility capacities sum_i s_i."""
        return sum(self.capacities)

    @property
    def max_demand(self) -> float:
        """Largest single customer demand max_j d_j (0.0 if n == 0)."""
        return max(self.demands) if self.demands else 0.0


@dataclass
class CFLPSolution:
    """Solution representation for SSCFLP."""

    open_facilities: list[bool] = field(default_factory=list)  # y_i, length m
    assignment: list[int] = field(default_factory=list)  # assignment[j] = i, length n
    objective: float = 0.0
    solve_time: float = 0.0
    algorithm: str = ""
    status: str = ""
