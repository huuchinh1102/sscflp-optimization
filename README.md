# SSCFLP – Single-Source Capacitated Facility Location

Project 1 (topic 4). Choose which warehouses to open and assign every store to exactly one open
warehouse, without going over capacity, at minimum total cost. Three approaches are compared on
the OR-Library capacitated warehouse location data:

1. Exact MILP with OR-Tools (SCIP)
2. Two greedy heuristics
3. Local search starting from the greedy solutions

## Model

$$
\min \sum_{i} f_i y_i + \sum_{i}\sum_{j} c_{ij} x_{ij}
$$

$$
\begin{aligned}
\textstyle\sum_{i} x_{ij} &= 1 && \forall j \\
\textstyle\sum_{j} d_j x_{ij} &\le s_i y_i && \forall i \\
x_{ij} &\le y_i && \forall i, j \\
x_{ij}, y_i &\in \{0, 1\}
\end{aligned}
$$

$f_i$ opening cost, $s_i$ capacity, $d_j$ demand, $c_{ij}$ cost of serving customer $j$ from facility $i$.
The $x_{ij} \le y_i$ constraint is redundant given the capacity constraint, but it makes the LP
relaxation tighter so SCIP solves faster.

## Algorithms

- **Greedy 1**: repeatedly open the closed facility with the best ratio
  (opening cost + service cost) / demand served, over the customers not assigned yet.
- **Greedy 2**: customers by decreasing demand; each one goes where the extra cost is smallest:
  $c_{ij}$ if $i$ is already open, $f_i + c_{ij}$ if not.
- **Local search**: 4 moves – reassign one customer, close a facility, open a facility and pull
  customers to it, swap (close $i$, open $k$). Each move is evaluated with a delta instead of
  recomputing the objective, e.g. moving $j$ from $i$ to $k$: $\Delta = c_{kj} - c_{ij}$,
  plus $f_k$ if $k$ was closed, minus $f_i$ if $i$ becomes empty. Stops when no move improves.

## Results

All 40 OR-Library files were run (`python scripts/benchmark.py`). Every solution passes `verify_solution`.

| Group | Files | Size | Note |
|---|---|---|---|
| infeasible | cap41–44, 51, 81–84, 111–114 | – | 13 files, see `results/infeasible.csv` |
| $s_i = 15000$ | cap61–64, 91–94, 121–124 | 16–50 × 50 | 12 files |
| $s_i = 58268$ | cap71–74, 101–104, 131–134 | 16–50 × 50 | 12 files, capacity equals total demand |
| capa/b/c | capa, capb, capc × 4 capacities | 100 × 1000 | 12 configurations, capacities from `capopt.txt` |

Gap reference: the MILP objective when MILP is OPTIMAL, otherwise the `capopt.txt` lower bound
(so on capa/b/c the real gap is at most the number shown). Small files: median of 3 runs; capa/b/c: 1 run.
MILP time limit 60 s.

Average gap (%) and time (s):

| Group | MILP | Greedy 1 | G1 + LS | Greedy 2 | G2 + LS |
|---|---:|---:|---:|---:|---:|
| $s_i = 15000$, gap | 0 (all optimal) | 12.26 | 0.28 | 7.77 | 0.70 |
| $s_i = 15000$, time | 0.169 | 0.003 | 0.015 | 0.0001 | 0.007 |
| $s_i = 58268$, gap | 0 (all optimal) | 12.56 | 0.04 | 2.27 | 0.11 |
| $s_i = 58268$, time | 0.013 | 0.004 | 0.016 | 0.0001 | 0.006 |
| capa/b/c, gap vs LB | 582.64 | 9.04 | 2.44 | 148.84 | 1.63 |
| capa/b/c, time | 61.65 | 0.626 | 3.964 | 0.040 | 31.05 |

capa/b/c per configuration (gap % vs the `capopt` lower bound):

| Config | MILP 60 s | Greedy 1 | G1 + LS | Greedy 2 | G2 + LS |
|---|---:|---:|---:|---:|---:|
| capa_8000 | 841.74 | 9.56 | 3.40 | 111.65 | 0.81 |
| capa_10000 | 882.74 | 6.60 | 2.71 | 103.25 | 1.05 |
| capa_12000 | 919.97 | 12.71 | 5.80 | 106.27 | 3.60 |
| capa_14000 | 955.91 | 13.10 | 3.78 | 119.57 | 0.01 |
| capb_5000 | 450.07 | 7.83 | 1.83 | 160.03 | 3.60 |
| capb_6000 | 462.19 | 8.24 | 3.12 | 163.54 | 2.94 |
| capb_7000 | 469.15 | 6.70 | 1.66 | 157.09 | 1.31 |
| capb_8000 | 474.19 | 7.34 | 3.23 | 172.41 | 1.49 |
| capc_5000 | 380.32 | 8.44 | 2.58 | 171.54 | 1.20 |
| capc_5750 | 383.49 | 8.71 | 0.07 | 180.60 | 2.58 |
| capc_6500 | 385.66 | 9.58 | 0.52 | 176.13 | 0.41 |
| capc_7250 | 386.20 | 9.70 | 0.63 | 164.00 | 0.57 |

MILP with a 600 s limit (`python scripts/milp_long.py`, results in `results/milp_long_600s.csv`):
4 of 12 configurations reach OPTIMAL (capa_14000 in 21 s, capc_7250 159 s, capb_8000 382 s,
capc_6500 408 s), 4 stop with a SCIP gap of 0.22–1.97 %, and 4 (capa_8000, capa_10000, capb_6000,
capb_7000) still have a gap of 24–34 %. Compared with the best local search result, MILP is better
on 8 configurations (by at most 3.14 %) and 27–49 % worse on the other 4. OPTIMAL here means the
gap is within OR-Tools' default relative tolerance of 0.01 %.

What the tables show:
- On the 50-customer files MILP finds the optimum in under 1 s, so it is the best choice there.
  Local search gets close (G1 + LS reaches the optimum on 9/12 files with $s_i = 58268$).
- On 100 × 1000 MILP does not finish in 60 s: SCIP stops with a feasible solution that opens almost
  every facility. Both greedy + local search runs are far better there; G2 + LS is best on 10 of 12.
  With 10 minutes MILP catches up on most configurations, but not all of them.
- Greedy 2 alone is bad on capa/b/c: it opens few facilities (7–11), but they are picked by the
  first customers, mostly by opening cost, so the rest are served from far away. It is still a
  good start for local search. Greedy 1 is the better start on the small files.
- Local search stops at a local optimum: on a small 2×3 test case it stops at 270 while the optimum
  is 262, because escaping needs two customers to swap facilities at the same time.

`scripts/greedy1_versions.py` compares three versions of Greedy 1 on the $s_i = 15000$ files
(sort by $c_{ij}$: 27.61 %, sort by $c_{ij}/d_j$: 13.69 %, plus pulling customers back: 12.26 %).

## Note on the data

The OR-Library files were made for the multi-source version, where a customer's demand can be split.
- 13 files have no single-source solution: in cap41–44, 81–84, 111–114 ($s_i = 5000$) and cap51
  ($s_i = 10000$) customer 34 has demand 12912, larger than every capacity.
- `capopt.txt` gives multi-source optima, so for this problem they are only lower bounds.

## Structure

```text
src/
  models.py        CFLPInstance, CFLPSolution
  parser.py        reads OR-Library files and capopt.txt
  verifier.py      instance checks, objective, solution checker
  milp.py          solve_milp
  greedy.py        greedy1, greedy2
  local_search.py  local_search (4 moves, delta evaluation)
scripts/
  download_data.py
  benchmark.py     runs all 40 files, writes results/benchmark.csv and results/infeasible.csv
  milp_long.py     MILP with a longer time limit on capa/b/c, writes results/milp_long_600s.csv
  greedy1_versions.py  compares the three Greedy 1 versions
tests/
  test_step1.py … test_step4.py
```

## Running

```bash
python -m venv .venv
.venv\Scripts\activate            # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

python scripts/download_data.py --all   # data goes to data/
python tests/test_step4.py              # or any test_stepN.py
python scripts/benchmark.py             # --only small|large, --time-limit 60
python scripts/milp_long.py             # --time-limit 600, --instances capa_8000 ...
```

## References

- J. E. Beasley (1988), "An algorithm for solving large capacitated warehouse location problems",
  European Journal of Operational Research 33(3), 314–325.
- OR-Library, capacitated warehouse location: https://people.brunel.ac.uk/~mastjjb/jeb/orlib/capinfo.html
