import csv
import glob
import json
import os
import time

import click
from z3 import sat

from Optimizer.BaseOptimizer import BaseOptimizer
from Optimizer.GreedyRouting import best_greedy_route
from GridGen.RoutingDrawer import RoutingDrawer


# ------------------------------------------------------------------ helpers
def load_instance(path):
    with open(path) as f:
        d = json.load(f)
    cap = {int(u): {int(v): c for v, c in nb.items()} for u, nb in d['edge_capacity'].items()}
    return d, cap


def norm(net):
    return {tuple(sorted(e)) for e in net}


def edge_count(solution):
    return sum(len(norm(net)) for net in solution)


def validate(cap, points, solution):
    """Independent checker: edges exist, capacity respected, terminals connected."""
    errors, usage = [], {}
    for k, net in enumerate(solution):
        adj = {}
        for u, v in norm(net):
            if cap.get(u, {}).get(v, 0) <= 0:
                errors.append(f'net {k}: edge ({u},{v}) does not exist or has capacity 0')
            usage[(u, v)] = usage.get((u, v), 0) + 1
            adj.setdefault(u, []).append(v)
            adj.setdefault(v, []).append(u)
        terms = set(points[k])
        if len(terms) > 1:
            start = next(iter(terms))
            seen, stack = {start}, [start]
            while stack:
                for w in adj.get(stack.pop(), []):
                    if w not in seen:
                        seen.add(w)
                        stack.append(w)
            if not terms <= seen:
                errors.append(f'net {k}: terminals not connected')
    for (u, v), c in usage.items():
        if c > cap.get(u, {}).get(v, 0):
            errors.append(f'edge ({u},{v}): {c} nets > capacity {cap.get(u, {}).get(v, 0)}')
    return errors


def lower_bounds(enc, points, cols, max_exact=8):
    """Exact Steiner length for small nets, HPWL (still a valid bound) for big ones."""
    lbs = []
    for k, pts in enumerate(points):
        ts = set(pts)
        if len(ts) <= max_exact:
            lbs.append(enc.steiner_length(k))
        else:
            rs = [v // cols for v in ts]
            cs = [v % cols for v in ts]
            lbs.append(max(rs) - min(rs) + max(cs) - min(cs))
    return lbs


# ------------------------------------------------------------------ greedy
def run_greedy(n, m, cap, points, seed):
    t = time.time()
    res = best_greedy_route(n, m, points, cap, seed=seed)
    elapsed = time.time() - t
    if res is None:
        return {'length': None, 'solution': None, 'time': elapsed}
    length, solution = res
    return {'length': length, 'solution': solution, 'time': elapsed}


# ------------------------------------------------------------------ exact
def run_exact(n, m, cap, points, U, U_solution, limit):
    """
    U: length of a known feasible routing (or None -> the solver finds one first).
    Returns dict with status in {optimal, timeout, infeasible, no_solution}.
    """
    t0 = time.time()
    out = {'status': None, 'length': None, 'solution': None, 'time': None, 'sum_lb': None}

    def elapsed():
        return time.time() - t0

    opt = BaseOptimizer(n, m, cap, points, build_solver=(U is None))

    # Phase 0: find a feasible routing with the solver if we don't have one
    if U is None:
        opt.solver.set('timeout', int(limit * 1000))
        if not opt.solve_routing():
            out['status'] = 'no_solution' if elapsed() >= 0.98 * limit else 'infeasible'
            out['time'] = elapsed()
            return out
        U = sum(opt.get_solver_model())            # real edge count (clean trees)
        U_solution = None

    # Bounds: sound per-net budget Lmax_k = U - sum_{j != k} LB_j
    lb = lower_bounds(opt.encoding, points, m)
    out['sum_lb'] = sum(lb)
    lmax = [U - (sum(lb) - lb[k]) for k in range(len(points))]

    remaining = limit - elapsed()
    if remaining <= 0:
        out.update(status='timeout', length=U, solution=U_solution, time=elapsed())
        return out

    # Phase 1: optimise (Lmax is both the depth bound and the per-net cap, both sound)
    opt.optimizer.set('timeout', max(1, int(remaining * 1000)))
    result = opt.optimize_routing(lmax)
    out['time'] = elapsed()

    sol = None
    if result == sat:
        try:
            sol = opt.get_model()
        except Exception:
            sol = None

    if sol is not None and not validate(cap, points, sol):
        length = edge_count(sol)
        if length < U or U_solution is None:
            out['solution'], out['length'] = sol, length
        else:
            out['solution'], out['length'] = U_solution, U
        finished = result == sat and out['time'] < 0.98 * limit
        out['status'] = 'optimal' if finished else 'timeout'
    else:
        out['solution'], out['length'] = U_solution, U
        out['status'] = 'timeout'
    return out


# ------------------------------------------------------------------ one instance
FIELDS = ['instance', 'rows', 'cols', 'nets', 'terminals', 'sum_lb',
          'greedy_len', 'greedy_time', 'exact_status', 'exact_len', 'exact_time',
          'greedy_gap', 'valid']


def solve_instance(path, method, start, limit, seed, svg_dir):
    d, cap = load_instance(path)
    n, m, points, name = d['rows'], d['cols'], d['net_points'], d['id']
    row = {k: '' for k in FIELDS}
    row.update(instance=name, rows=n, cols=m, nets=len(points),
               terminals=sum(len(set(p)) for p in points))
    valid = True

    g = None
    if method in ('greedy', 'both') or start == 'greedy':
        g = run_greedy(n, m, cap, points, seed)
        row['greedy_len'] = g['length'] if g['length'] is not None else 'fail'
        row['greedy_time'] = round(g['time'], 3)
        if g['solution'] is not None:
            errs = validate(cap, points, g['solution'])
            if errs:
                valid = False
                print(f'  greedy solution INVALID: {errs[:3]}')
            elif svg_dir:
                RoutingDrawer(n, m, g['solution'], points).draw(f'{svg_dir}/{name}_greedy.svg')

    if method in ('exact', 'both'):
        U, U_sol = None, None
        if start == 'greedy' and g and g['solution'] is not None and valid:
            U, U_sol = g['length'], g['solution']
        # A planted instance already carries a feasible routing
        if 'planted_length' in d and (U is None or d['planted_length'] < U):
            U, U_sol = d['planted_length'], d['planted_routing']

        e = run_exact(n, m, cap, points, U, U_sol, limit)
        row['exact_status'] = e['status']
        row['exact_time'] = round(e['time'], 3) if e['time'] is not None else ''
        row['sum_lb'] = e['sum_lb'] if e['sum_lb'] is not None else ''
        if e['length'] is not None:
            row['exact_len'] = e['length']
            if e['solution'] is not None:
                errs = validate(cap, points, e['solution'])
                if errs:
                    valid = False
                    print(f'  exact solution INVALID: {errs[:3]}')
                elif svg_dir:
                    RoutingDrawer(n, m, e['solution'], points).draw(f'{svg_dir}/{name}_exact.svg')
            if isinstance(row['greedy_len'], int):
                row['greedy_gap'] = row['greedy_len'] - e['length']
                if row['greedy_gap'] < 0:
                    valid = False
                    print('  WARNING: greedy is shorter than exact. One of them has a bug.')

    row['valid'] = valid
    return row


# ------------------------------------------------------------------ CLI
def collect(paths):
    files = []
    for p in paths:
        if os.path.isdir(p):
            files += sorted(glob.glob(os.path.join(p, '*.json')))
        else:
            files.append(p)
    return files


@click.command(help='Solves routing instances with the greedy router and/or the Boolean exact model.')
@click.argument('paths', nargs=-1, required=True, type=click.Path(exists=True))
@click.option('--time-limit', '-t', default=60.0, show_default=True, type=click.FloatRange(0.1),
              help='Time limit in seconds for the exact model, per instance.')
@click.option('--method', '-M', default='both', show_default=True,
              type=click.Choice(['greedy', 'exact', 'both']),
              help='Which solver(s) to run.')
@click.option('--start', default='greedy', show_default=True,
              type=click.Choice(['greedy', 'solver']),
              help='Where the exact model gets its first feasible routing (the upper bound U).')
@click.option('--seed', default=0, show_default=True, type=int, help='Greedy router seed.')
@click.option('--csv', 'csv_path', default='results.csv', show_default=True,
              help='Results file (rows are appended).')
@click.option('--svg-dir', default=None, help='If set, saves an SVG of each solution there.')
def main(paths, time_limit, method, start, seed, csv_path, svg_dir):
    if svg_dir:
        os.makedirs(svg_dir, exist_ok=True)
    new_file = not os.path.exists(csv_path)
    with open(csv_path, 'a', newline='') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            w.writeheader()
        for path in collect(paths):
            print(f'{path}')
            try:
                row = solve_instance(path, method, start, time_limit, seed, svg_dir)
            except Exception as ex:                       # keep the batch going
                print(f'  ERROR: {type(ex).__name__}: {ex}')
                row = {k: '' for k in FIELDS}
                row.update(instance=os.path.basename(path), exact_status=f'error')
            print(f"  greedy={row['greedy_len']} ({row['greedy_time']}s)  "
                  f"exact={row['exact_len']} [{row['exact_status']}] ({row['exact_time']}s)")
            w.writerow(row)
            f.flush()


if __name__ == '__main__':
    main()