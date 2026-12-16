"""Parsers for OR-Library Capacitated Warehouse Location (CFLP) datasets."""

from __future__ import annotations

from pathlib import Path

from .models import CFLPInstance


def parse_orlib_cflp(
    file_path: str | Path,
    capacity_override: float | None = None,
) -> CFLPInstance:
    """Parse an OR-Library CFLP data file into a CFLPInstance.

    Format specification (capinfo.html):
    - m, n
    - For each facility i in 0..m-1: capacity_i, fixed_cost_i
      (capacity may be the literal string "capacity" for uncapacitated/scaled files)
    - For each customer j in 0..n-1: demand_j, followed by c_{0,j} .. c_{m-1,j}
    """
    path = Path(file_path)
    tokens = path.read_text(encoding="utf-8").split()
    if len(tokens) < 2:
        raise ValueError(f"File {path} is too short to contain header (m, n).")

    idx = 0
    m = int(tokens[idx])
    n = int(tokens[idx + 1])
    idx += 2

    expected_tokens = 2 + 2 * m + n * (1 + m)
    if len(tokens) != expected_tokens:
        raise ValueError(
            f"Unexpected token count in {path.name}: got {len(tokens)}, "
            f"expected {expected_tokens} for m={m}, n={n}."
        )

    capacities: list[float] = []
    fixed_costs: list[float] = []
    for _ in range(m):
        cap_tok = tokens[idx]
        fc_tok = tokens[idx + 1]
        idx += 2

        if cap_tok.lower() == "capacity":
            cap_val = float(capacity_override) if capacity_override is not None else float("inf")
        else:
            cap_val = float(cap_tok)

        capacities.append(cap_val)
        fixed_costs.append(float(fc_tok))

    demands: list[float] = [0.0] * n
    costs: list[list[float]] = [[0.0] * n for _ in range(m)]

    for j in range(n):
        demands[j] = float(tokens[idx])
        idx += 1
        for i in range(m):
            costs[i][j] = float(tokens[idx])
            idx += 1

    if idx != len(tokens):
        raise ValueError(
            f"Parser did not consume all tokens in {path.name}: consumed {idx} of {len(tokens)}."
        )

    return CFLPInstance(
        name=path.stem,
        m=m,
        n=n,
        capacities=capacities,
        fixed_costs=fixed_costs,
        demands=demands,
        costs=costs,
    )


def parse_capopt(file_path: str | Path) -> dict[str, float]:
    """Parse OR-Library capopt.txt into a mapping of instance_name -> multi-source optimal value.

    Note: OR-Library capopt.txt values correspond to the multi-source CFLP
    (continuous assignment), which serves as a valid lower bound for SSCFLP.
    """
    path = Path(file_path)
    optima: dict[str, float] = {}
    current_group: str | None = None

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line:
            continue

        parts = line.split()
        # Standard entries: "cap41       1040444.375"
        if parts[0].lower().startswith("cap") and len(parts) >= 2:
            name = parts[0].lower()
            current_group = name
            try:
                val = float(parts[1])
            except ValueError:
                continue

            if len(parts) >= 4 and parts[2].lower() == "(capacity":
                cap_label = parts[3].rstrip(")")
                optima[f"{name}_cap{cap_label}"] = val
            else:
                optima[name] = val
        # Continuation lines for capa/capb/capc: "18438046.543 (capacity 10000)"
        elif current_group in {"capa", "capb", "capc"} and len(parts) >= 3 and parts[1].lower() == "(capacity":
            try:
                val = float(parts[0])
            except ValueError:
                continue
            cap_label = parts[2].rstrip(")")
            optima[f"{current_group}_cap{cap_label}"] = val

    return optima
