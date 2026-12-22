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
| $s_i = 15000$, time | 0.189 | 0.004 | 0.016 | 0.0001 | 0.007 |
| $s_i = 58268$, gap | 0 (all optimal) | 12.56 | 0.04 | 2.27 | 0.11 |
| $s_i = 58268$, time | 0.015 | 0.004 | 0.017 | 0.0001 | 0.006 |
| capa/b/c, gap | 166.22 | 9.04 | 2.44 | 148.84 | 1.63 |
| capa/b/c, time | 56.646 | 0.120 | 0.771 | 0.0073 | 6.022 |

capa/b/c per configuration. The first five columns are gap % (vs `capopt`, except capa_14000 where
MILP is optimal). MILP is also run with two other time limits (`scripts/milp_long.py`):
"equal time" gives MILP the time of G1 + LS plus G2 + LS (5–9 s) and shows its cost divided by the best
local search cost; "600 s" shows how much MILP is better (−) or worse (+) than the best local search, in %.

| Config | MILP 60 s | Greedy 1 | G1 + LS | Greedy 2 | G2 + LS | MILP equal time | MILP 600 s |
|---|---:|---:|---:|---:|---:|---:|---:|
| capa_8000 | 841.74 | 9.56 | 3.40 | 111.65 | 0.81 | 9.3× | -0.44 |
| capa_10000 | 882.74 | 6.60 | 2.71 | 103.25 | 1.05 | 9.7× | -0.49 |
| capa_12000 | 21.27 | 12.71 | 5.80 | 106.27 | 3.60 | 9.8× | -3.14 |
| capa_14000 | 0.00 | 13.09 | 3.77 | 119.56 | 0.00 | 10.6× | -0.0005 |
| capb_5000 | 57.06 | 7.83 | 1.83 | 160.03 | 3.60 | 5.4× | -1.68 |
| capb_6000 | 49.81 | 8.24 | 3.12 | 163.54 | 2.94 | 5.5× | +45.35 |
| capb_7000 | 50.48 | 6.70 | 1.66 | 157.09 | 1.31 | 5.6× | +48.53 |
| capb_8000 | 29.46 | 7.34 | 3.23 | 172.41 | 1.49 | 5.7× | -1.45 |
| capc_5000 | 13.95 | 8.44 | 2.58 | 171.54 | 1.20 | 4.7× | -0.49 |
| capc_5750 | 25.39 | 8.71 | 0.07 | 180.60 | 2.58 | 4.8× | -0.07 |
| capc_6500 | 11.72 | 9.58 | 0.52 | 176.13 | 0.41 | 4.8× | -0.41 |
| capc_7250 | 10.95 | 9.70 | 0.63 | 164.00 | 0.57 | 4.8× | -0.57 |

What the tables show:
- On the 50-customer files MILP finds the optimum in under 1 s, so it is the best choice there.
  Local search gets close (G1 + LS reaches the optimum on 9/12 files with $s_i = 58268$).
- On 100 × 1000, local search gets within ~2 % of the lower bound in under 10 s; G2 + LS is best on 10 of 12.
  Given the same time, MILP only returns its first solution (98–100 open facilities, 4.7–10.6× more
  expensive). With 60 s it solves 1 configuration and is still worse on 11 of 12. With 600 s it reaches
  OPTIMAL on 4 and beats local search on 10 of 12, but by at most 3.14 %.
- When MILP stops on the time limit, its result depends on how much work it got done, so it changes
  between runs and between machines. Greedy and local search are deterministic.
- Greedy 2 alone is bad on capa/b/c: it opens few facilities (4–11), but they are picked by the
  first customers, mostly by opening cost, so the rest are served from far away. It is still a
  good start for local search. Greedy 1 is the better start on the small files.
- Local search stops at a local optimum: on a small 2×3 test case it stops at 270 while the optimum
  is 262, because escaping needs two customers to swap facilities at the same time.

`scripts/greedy1_versions.py` compares three versions of Greedy 1 on all 36 configurations
(`results/greedy1_versions.csv`). Average gap %:

| Group | sort by $c_{ij}$ | sort by $c_{ij}/d_j$ | + pull customers back (final) |
|---|---:|---:|---:|
| $s_i = 15000$ | 27.61 | 13.69 | 12.26 |
| $s_i = 58268$ | 28.06 | 14.02 | 12.56 |
| capa/b/c | 26.09 | 14.06 | 9.04 |

Timing note: Windows 11 slows down background processes when the screen is off or the window is
covered (power throttling); in one run this made the same local search 4–5× slower. The numbers above
were measured with `python scripts/run_no_throttle.py scripts/benchmark.py`, which turns that off
for the process. The 600 s column is the exception: 10 of its 12 runs were made before this was
found (early morning, screen on, nobody using the machine).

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
  milp_long.py     MILP on capa/b/c with 600 s, or with the local search time (--match-ls)
  run_no_throttle.py  runs another script with Windows power throttling off (for timing)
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
python scripts/milp_long.py             # --time-limit 600, --instances capa_8000 ..., --match-ls
python scripts/run_no_throttle.py scripts/benchmark.py   # same, with Windows throttling off
```

## References

- J. E. Beasley (1988), "An algorithm for solving large capacitated warehouse location problems",
  European Journal of Operational Research 33(3), 314–325.
- OR-Library, capacitated warehouse location: https://people.brunel.ac.uk/~mastjjb/jeb/orlib/capinfo.html
