# Global Routing: SMT/MaxSAT model vs. greedy router

Global routing on a grid. Nets (sets of cells of the same colour) must be connected by wires.
Every boundary between two adjacent cells can be crossed by at most `capacity` wires.
The goal is to minimise the total wire length.

This project contains:

- **`gen_grid`**: generates benchmark instances (random, obstacles, channel, switchbox, adversarial, tight planted) and a full benchmark suite.
- **`route_grid`**: solves instances with a multi-start greedy router and/or an exact Boolean model (Z3 `Optimize`), validates every solution, writes a CSV and optionally draws SVGs.

---

## 1. Installation

### Requirements

- Python 3.11
- [pyenv](https://github.com/pyenv/pyenv) (optional, but used below)

### Steps

```bash
# 1. Get the project
git clone <your-repo-url> AVLSI-global-routing-project
cd AVLSI-global-routing-project

# 2. Install and select Python 3.11 with pyenv
pyenv install 3.11
pyenv local 3.11            # writes a .python-version file in this folder
python --version            # should print Python 3.11.x

# 3. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 4. Install the project in editable mode
pip install --upgrade pip
pip install -e .
```

`pip install -e .` installs the dependencies from `requirements.txt` and registers two commands:

| Command      | Entry point              | Purpose                   |
|--------------|--------------------------|---------------------------|
| `gen_grid`   | `base.gen_grid:main`     | Instance generator        |
| `route_grid` | `base.route_grid:main`   | Solver / benchmark runner |

Because the install is editable, changes you make to the source take effect immediately.

### `requirements.txt`

It must contain at least:

```
z3-solver
click
drawsvg~=2.0
```

### Check the installation

```bash
gen_grid --help
route_grid --help
```

### Expected layout

```
.
├── setup.py
├── requirements.txt
└── src/
    ├── base/
    │   ├── gen_grid.py
    │   └── route_grid.py
    ├── GridGen/          # instance generators + RoutingDrawer
    └── Optimizer/        # BaseOptimizer, BooleanEncoding, GreedyRouting
```

Every folder under `src/` needs an `__init__.py`, otherwise `find_packages` won't pick it up.

---

## 2. Quick start

```bash
# 1. Generate one instance
gen_grid random -N demo -n 6 -m 6 -k 5 -s 1 -o instances

# 2. Solve it (greedy + exact, 2 minutes for the exact model) and draw it
route_grid instances/demo.json -t 120 --svg-dir results/svg --csv results/demo.csv
```

Output on the console:

```
instances/demo.json
  greedy=35 (0.38s)  exact=35 [optimal] (2.4s)
```

---

## 3. `gen_grid`: generating instances

`gen_grid` is a command group. Pick a family, or `suite`:

```bash
gen_grid --help             # list the subcommands
gen_grid random --help      # options of one family
```

### Options shared by every family

| Option | Default | Meaning |
|---|---|---|
| `-N, --name` | **required** | Instance id. The file is saved as `<out>/<name>.json`. |
| `-n, --rows` | 8 | Rows of the routing area. |
| `-m, --cols` | 8 | Columns of the routing area. |
| `-c, --capacity` | 2 | Capacity of every cell boundary. |
| `-s, --seed` | 0 | Random seed. Same seed and options give the same instance. |
| `-o, --out` | `instances` | Output folder (created if missing). |
| `-k, --nets` | 6 | Number of nets (not used by `adversarial`). |

### Families

**`random`**: terminals placed uniformly at random.

```bash
gen_grid random -N r1 -n 8 -m 8 -k 6 -c 2 -p 3 --max-points 5
```

| Option | Meaning |
|---|---|
| `-p, --points` | Mean number of terminals per net (minimum 2; `2` gives exactly 2 per net). |
| `--max-points` | Hard cap on terminals per net (default: twice the mean). |
| `--shared / --distinct` | Whether different nets may share terminal cells (default `--distinct`). |

**`obstacles`**: like `random`, but some cells cannot be crossed.

```bash
gen_grid obstacles -N o1 -n 8 -m 8 -k 6 -p 2.5 -d 0.15
```

Adds `-d, --density` (fraction of obstacle cells, 0 to 0.6). Terminals of a net are always in the same free region, but the instance can still be infeasible (for example a narrow corridor), so check it.

**`channel`**: pins on the top and bottom rows, with capacity 0 along the pin rows so wires must use the inner channel.

```bash
gen_grid channel -N ch1 -n 6 -m 10 -k 5 --p-empty 0.2
```

`-n` is the number of **channel** rows. Two pin rows are added, so the saved grid has `n + 2` rows. `--p-empty` is the fraction of unused pins.

**`switchbox`**: pins on all four sides of the area. A ring of pin cells is added, so the saved grid is `(n+2) x (m+2)`.

```bash
gen_grid switchbox -N sw1 -n 8 -m 8 -k 8 --p-empty 0.1 --pin-capacity 1
```

`--pin-capacity` is the capacity of the edge joining a pin to the interior (default 1).

**`adversarial`**: a horizontal wall with a gap. Blockers fill every crossing outside the gap, and crossers have terminals far from the gap, so they are forced to detour. Feasible by construction; the planted routing is stored in the file.

```bash
gen_grid adversarial -N adv1 -n 8 -m 8 -c 2 -x 3 --gap 2 --crosser-points 2
```

| Option | Meaning |
|---|---|
| `-x, --crossers` | Nets crossing the wall. Must satisfy `crossers <= gap * capacity`. |
| `--gap` | Number of open columns in the wall. |
| `-b, --blockers` | Number of blockers (default: saturate every non-gap column). Fewer blockers means fewer nets and an easier instance. |
| `--crosser-points` | Terminals per crosser. |

Without `-b`, the number of nets is `(cols - gap) * capacity + crossers`, which can be large.

**`planted`**: plants a routing, then sets each boundary capacity to its planted usage plus `--slack`. Feasible by construction and tight.

```bash
gen_grid planted -N p1 -n 8 -m 8 -k 8 --slack 0 --noise 1.0
```

`--slack 0` is the hardest case (unused boundaries get capacity 0). `--noise` makes the planted routes more winding.

### The benchmark suite

`suite` generates every family with several seeds:

```bash
gen_grid suite --list                          # print the names, write nothing
gen_grid suite -o instances_suite_initial              # all families, 3 seeds each
gen_grid suite --seeds 2 -o instances_suite_initial
gen_grid suite --seeds 1 --only load1 --only planted
```

Families: `sanity`, `load1`, `load2`, `degree`, `obstacles`, `channel`, `switchbox`, `adversarial`, `planted`.

Files are named `<configuration>_s<seed>.json`, for example `load_8x8_k10_c1_s0.json`. Group results by the part before `_s<seed>` to average over seeds.

Configurations that cannot be generated (for example, too many crossers for the gap) are skipped and listed at the end.

### Instance file format

```json
{
  "id": "demo",
  "rows": 6, "cols": 6,
  "edge_capacity": {"0": {"1": 2, "6": 2}, "1": {"0": 2, "2": 2, "7": 2}, "...": {}},
  "net_points": [[3, 20, 31], [5, 14]]
}
```

- Cells are numbered `i * cols + j` (row-major, row 0 at the top).
- `net_points[k]` lists the terminals of net `k`; the first one is used as the root of the model.
- `edge_capacity[u][v]` is the capacity of the boundary between adjacent cells `u` and `v`. JSON turns the integer keys into strings, and the loaders convert them back. Capacity 0 means the boundary does not exist (obstacle, pin row, ring).
- Planted families also store `planted_routing` and `planted_length` (a valid upper bound). `route_grid` uses `planted_length` as a starting upper bound when it is smaller than the greedy length.

---

## 4. `route_grid`: solving instances

```bash
route_grid PATH [PATH ...] [options]
```

`PATH` is one or more `.json` files and/or folders (every `*.json` inside a folder is solved, sorted by name).

### Options

| Option | Default | Meaning |
|---|---|---|
| `-t, --time-limit` | 60 | Time limit **in seconds** for the exact model, per instance. |
| `-M, --method` | `both` | `greedy`, `exact` or `both`. |
| `--start` | `greedy` | Where the exact model gets its first feasible routing `U`: from the `greedy` router, or from the `solver` itself. |
| `--seed` | 0 | Seed of the greedy router. |
| `--csv` | `results.csv` | Results file. **Rows are appended**. The parent folder must exist. |
| `--svg-dir` | none | If set, saves `<name>_greedy.svg` and `<name>_exact.svg` there. |

### Examples

```bash
# One instance
route_grid instances_suite_initial/channel_6x10_k5_e20_s0.json -t 600

# A whole folder, with SVGs and a dedicated results folder
mkdir -p results
route_grid instances_suite_initial/ -t 1200 --svg-dir results/svg --csv results/results.csv

# Several specific instances
route_grid a.json b.json -t 300

# Greedy only (seconds for the whole suite)
route_grid instances_suite_initial/ -M greedy --csv results/greedy.csv

# Exact model only, finding its own first routing (no greedy help)
route_grid instance.json -M exact --start solver -t 600
```

### What it does

1. **Greedy router**: tries 3 heuristic net orders plus 200 random orders, each with 3 congestion weights, using a Dijkstra search from the whole current tree to the nearest unconnected terminal. It keeps the shortest feasible routing, or reports `fail`.
2. **Exact model**: a Boolean encoding solved with Z3 `Optimize` (MaxSAT-style soft constraints on the cells used).
   - Variables: `y[k][v]` (cell `v` is in net `k`), `p[k][u][v]` (`u` is the parent of `v` in net `k`), and layered reachability variables `R[k][v][i]` ("`v` reaches the root within `i` steps").
   - Constraints: exactly one parent per cell in a net, edge capacity, terminals included, active arcs link their cells, every cell of a net reaches the root (tree, no floating cycles), and no useless leaves.
   - Bounds: the per-net budget `Lmax_k = U - sum_{j != k} LB_j`, where `U` is the length of the known routing and `LB_j` is the Steiner lower bound of net `j` (exact for nets with up to 8 terminals, bounding-box half-perimeter otherwise). It is used as the depth of the reachability layers and as a cap on each net's length. It is sound, so an `optimal` result is a real proof.
3. **Validation**: every routing is checked by an independent validator (edges exist, capacity respected, terminals connected). Any invalid routing, or greedy being shorter than the exact result, sets `valid` to `False`.

### Output columns

| Column | Meaning |
|---|---|
| `instance` | Instance id. |
| `rows, cols, nets, terminals` | Size of the instance (distinct terminals in total). |
| `sum_lb` | Sum of the per-net Steiner lower bounds (empty if the exact model did not run). |
| `greedy_len`, `greedy_time` | Greedy length (`fail` if it found no routing) and time. |
| `exact_status` | See below. |
| `exact_len`, `exact_time` | Best length found by the exact pipeline and total time. |
| `greedy_gap` | `greedy_len - exact_len`. Only meaningful when the status is `optimal`. |
| `valid` | `False` if a solution failed validation or greedy beat the exact result (a bug). |

`exact_status`:

| Status | Meaning |
|---|---|
| `optimal` | The optimum was proven. |
| `timeout` | Time limit reached. `exact_len` is the best known routing, not proven optimal. |
| `infeasible` | The solver proved that no routing exists. |
| `no_solution` | Time ran out before any routing was found. |
| `error` | An exception was raised (printed on the console). |

Reading the numbers:

- The optimum is always in `[sum_lb, exact_len]`. If `greedy_len == sum_lb`, greedy is already provably optimal.
- `greedy = fail` together with `infeasible` means the instance has no solution. `greedy = fail` with a numeric `exact_len` means the exact model succeeded where greedy failed.

### Overnight run

```bash
#!/usr/bin/env bash
OUT=results/overnight
mkdir -p $OUT/svg
SUITE=instances_suite_initial

[ -d $SUITE ] || gen_grid suite --seeds 2 -o $SUITE

# Resumable: skips instances already in the CSV
for f in $SUITE/*.json; do
  name=$(basename "$f" .json)
  grep -q "^$name," $OUT/exact.csv 2>/dev/null && continue
  route_grid "$f" -t 1200 --svg-dir $OUT/svg --csv $OUT/exact.csv >> $OUT/run.log 2>&1
done
```

Worst case, the run takes `number of instances x time limit`. Use `nohup ... &` or `tmux` for long runs.

---

## 5. Notes and troubleshooting

- **The time limit is soft.** It is passed to Z3, which stops the optimisation, but building the model and computing the Steiner bounds are not interrupted. The greedy router has no time limit either (it normally takes about a second).
- **The CSV is appended to.** Rerunning an instance adds another row. Use a fresh `--csv` file per experiment or delete the old one.
- **Large grids with big nets** can make the exact model slow: its size grows with the number of nets times cells times the depth bound `Lmax_k`. Instances where the greedy length is far above `sum_lb` (for example the adversarial family with many blockers) can end as `timeout`.
- **SVG drawing**: each net has a colour and a fixed offset, so wires of different nets run in parallel inside shared cells. If an image appears upside down, check the `origin="top-left"` option of your installed `drawsvg` version (`pip show drawsvg`).
- **`ModuleNotFoundError`** after install: check that every package folder has an `__init__.py` and that the virtual environment is active (`which python`).
- **Command not found** (`gen_grid`, `route_grid`): activate the virtual environment, or reinstall with `pip install -e .`.
- **Reproducibility**: instances depend only on family, options and seed. Greedy depends on `--seed`. Z3 can still show run-to-run timing variation.