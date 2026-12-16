# Single-Source Capacitated Facility Location Problem (SSCFLP)

![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)
![OR-Tools](https://img.shields.io/badge/Solver-OR--Tools%20(SCIP%2FCBC)-0F9D58)
![License](https://img.shields.io/badge/License-MIT-blue)

A clean, modular Python implementation and empirical benchmark suite for the **Single-Source Capacitated Facility Location Problem (SSCFLP)**, comparing:

1. **Exact MILP** using Google OR-Tools (`SCIP` / `CBC`)
2. **Constructive Greedy Heuristics** (Greedy 1: cost-benefit facility opening; Greedy 2: hardest-customer-first assignment)
3. **Local Search** with four neighborhood moves (**Reassignment**, **Close Facility**, **Open + Reassign**, **Swap**) accelerated by incremental $\Delta$-objective evaluation

Evaluated on standard **OR-Library** capacitated warehouse location benchmarks.

---

## Mathematical Formulation (MILP)

Let:
- $I$: set of candidate facility locations ($|I| = m$)
- $J$: set of customers ($|J| = n$)
- $f_i$: fixed cost to open facility $i \in I$
- $s_i$: capacity of facility $i \in I$
- $d_j$: demand of customer $j \in J$
- $c_{ij}$: service cost of supplying all demand of customer $j$ from facility $i$

Decision variables:
- $y_i \in \{0, 1\}$: $1$ if facility $i$ is opened, $0$ otherwise
- $x_{ij} \in \{0, 1\}$: $1$ if customer $j$ is served by facility $i$, $0$ otherwise

$$
\min \sum_{i \in I} f_i y_i + \sum_{i \in I} \sum_{j \in J} c_{ij} x_{ij}
$$

subject to:

$$
\begin{aligned}
\sum_{i \in I} x_{ij} &= 1 && \forall j \in J && \text{(each customer assigned to exactly one facility)} \\
\sum_{j \in J} d_j x_{ij} &\le s_i y_i && \forall i \in I && \text{(facility capacity limit)} \\
x_{ij} &\le y_i && \forall i \in I, \forall j \in J && \text{(assign only to open facilities)} \\
x_{ij}, y_i &\in \{0, 1\} && \forall i \in I, \forall j \in J
\end{aligned}
$$

---

## Roadmap & Implementation Status

- [x] **Step 1**: Core data models, OR-Library parser, structural & SSCFLP feasibility verifier, and unit tests
- [ ] **Step 2**: Exact MILP solver via OR-Tools (`SCIP` / `CBC`)
- [ ] **Step 3**: Constructive Greedy heuristics (`Greedy 1` & `Greedy 2`)
- [ ] **Step 4**: Local Search (`Reassignment`, `Close`, `Open + Reassign`, `Swap`) with incremental $\Delta$ evaluation
- [ ] **Step 5**: Benchmark runner & comparative report across OR-Library instances

---

## Benchmark Dataset Note (OR-Library)

> [!NOTE]
> **Single-Source vs. Multi-Source CFLP on OR-Library:**
> The OR-Library datasets (`cap41`–`cap134`, `capa`–`capc`) were originally introduced for the **Multi-Source CFLP** ($x_{ij} \in [0, 1]$), where a customer's demand can be split across multiple facilities.
> - Instances with $s_i = 5000$ (`cap41`–`cap44`, `cap81`–`cap84`, `cap111`–`cap114`) are **strictly infeasible for SSCFLP** because customers 10 ($d = 5495$) and 33 ($d = 12912$) exceed every facility's capacity.
> - Instances with $s_i = 15000$ (`cap61`–`cap64`, `cap91`–`cap94`, `cap121`–`cap124`) and `capa`–`capc` (with capacity overrides $\ge \max_j d_j$) satisfy single-source feasibility.
> - Optimal values in `capopt.txt` correspond to the multi-source relaxation and therefore serve as valid **lower bounds** ($Z_{\text{multi}} \le Z_{\text{single}}$) for SSCFLP.

---

## Project Structure

```text
sscflp-optimization/
├── data/                   # Downloaded OR-Library .txt files (gitignored)
│   └── .gitkeep
├── scripts/
│   └── download_data.py    # OR-Library dataset downloader (--all / --force)
├── src/
│   ├── __init__.py
│   ├── models.py           # CFLPInstance & CFLPSolution dataclasses
│   ├── parser.py           # OR-Library & capopt.txt parsers
│   └── verifier.py         # Structural validation, feasibility check & solution verifier
├── tests/
│   └── test_step1.py       # Step 1 verification & unit tests
├── .gitignore
├── LICENSE
├── README.md
└── requirements.txt
```

---

## Quick Start

### 1. Create virtual environment & install dependencies

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Download OR-Library benchmark data

```bash
# Starter suite (cap61-64, cap91-94, cap121-124, capa, cap41, capopt)
python scripts/download_data.py

# Or download the full OR-Library CFLP suite (cap41..cap134, capa..capc, capopt)
python scripts/download_data.py --all
```

### 3. Run Step 1 verification tests

```bash
python tests/test_step1.py
```

---

## References

- J. E. Beasley (1988), *"An algorithm for solving large capacitated warehouse location problems"*, European Journal of Operational Research, 33(3), 314–325.
- OR-Library — Capacitated Warehouse Location: https://people.brunel.ac.uk/~mastjjb/jeb/orlib/capinfo.html
