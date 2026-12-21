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

12 instances (cap61–64: 16×50, cap91–94: 25×50, cap121–124: 50×50). Gap is % above the MILP optimum.

| Instance | MILP optimum | Greedy 1 | G1 + LS | Greedy 2 | G2 + LS |
|---|---:|---:|---:|---:|---:|
| cap61 | 932,615.75 | 17.30 | 0.00 | 2.01 | 0.17 |
| cap62 | 977,799.40 | 24.30 | 0.00 | 9.18 | 0.00 |
| cap63 | 1,014,099.61 | 18.33 | 0.00 | 13.23 | 0.00 |
| cap64 | 1,053,197.44 | 22.93 | 0.58 | 20.48 | 0.58 |
| cap91 | 796,648.44 | 5.03 | 0.11 | 2.11 | 0.31 |
| cap92 | 858,109.33 | 7.22 | 0.00 | 4.26 | 0.07 |
| cap93 | 900,760.11 | 7.17 | 0.91 | 7.12 | 1.60 |
| cap94 | 950,608.43 | 12.52 | 0.35 | 10.12 | 1.47 |
| cap121 | 793,439.56 | 4.62 | 0.11 | 2.52 | 0.62 |
| cap122 | 854,900.45 | 7.32 | 0.00 | 4.65 | 0.07 |
| cap123 | 898,266.08 | 8.29 | 0.69 | 7.42 | 1.75 |
| cap124 | 950,608.43 | 12.01 | 0.67 | 10.12 | 1.74 |
| **average** | | **12.26** | **0.28** | **7.77** | **0.70** |

Average time per instance (median of 3 runs): MILP ~0.8 s, greedy ~0.01 s, greedy + local search ~0.02–0.05 s.
MILP time varies a lot between runs (cap94 took 1.2–3.0 s on the same machine).
Full numbers are in `results/benchmark.csv`.

What the table shows:
- Greedy 2 is better than Greedy 1 on its own, but Greedy 1 gives a better starting point for local search.
- Local search closes almost the whole gap (5 instances reach the optimum) and is ~16× faster than MILP.
- The gap left after local search is a local optimum: e.g. on a small 2×3 test case local search
  stops at 270 while the optimum is 262, because escaping needs two customers to swap facilities
  at the same time, which none of the 4 moves does.

## Note on the data

The OR-Library files were made for the multi-source version, where a customer's demand can be split.
- cap41–44, cap81–84, cap111–114 ($s_i = 5000$) have no single-source solution: two customers
  have demand larger than every capacity. cap41 is only used to check that this is detected.
- `capopt.txt` gives multi-source optima, so for this problem they are only lower bounds.
  That is why the MILP optimum is sometimes a bit higher than the `capopt` value.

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
  benchmark.py     runs everything, writes results/benchmark.csv
tests/
  test_step1.py … test_step4.py
```

## Running

```bash
python -m venv .venv
.venv\Scripts\activate            # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

python scripts/download_data.py   # data goes to data/
python tests/test_step4.py        # or any test_stepN.py
python scripts/benchmark.py
```

## References

- J. E. Beasley (1988), "An algorithm for solving large capacitated warehouse location problems",
  European Journal of Operational Research 33(3), 314–325.
- OR-Library, capacitated warehouse location: https://people.brunel.ac.uk/~mastjjb/jeb/orlib/capinfo.html
