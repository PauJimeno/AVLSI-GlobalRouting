import os
import random

import click

from GridGen.InstanceGenerator import InstanceGenerator
from GridGen.RandomGrid import RandomGrid
from GridGen.RandomObstaclesGrid import RandomObstacleGrid
from GridGen.ChannelGrid import ChannelGrid
from GridGen.SwitchboxGrid import SwitchboxGrid
from GridGen.AdversarialPlantedGrid import AdversarialPlantedGrid
from GridGen.TightPlantedGrid import TightPlantedGrid


# ---------------------------------------------------------------- building
def build(kind, rows, cols, capacity, name, nets=0, **p):
    """Creates the generator for one instance family."""
    if kind == 'random':
        return RandomGrid(rows, cols, capacity, name, nets, p['points'],
                          max_points=p.get('max_points'), distinct=p.get('distinct', True))
    if kind == 'obstacles':
        return RandomObstacleGrid(rows, cols, capacity, name, nets, p['points'], p['density'],
                                  max_points=p.get('max_points'), distinct=p.get('distinct', True))
    if kind == 'channel':
        return ChannelGrid(rows, cols, capacity, name, nets, p.get('p_empty', 0.0))
    if kind == 'switchbox':
        return SwitchboxGrid(rows, cols, capacity, name, nets, p.get('p_empty', 0.0),
                             p.get('pin_capacity', 1))
    if kind == 'adversarial':
        return AdversarialPlantedGrid(rows, cols, capacity, name, p.get('blockers'), p['crossers'],
                                      gap=p.get('gap', 1), crosser_points=p.get('crosser_points', 2))
    if kind == 'planted':
        return TightPlantedGrid(rows, cols, capacity, name, nets, p['points'],
                                slack=p.get('slack', 0), noise=p.get('noise', 1.0),
                                max_points=p.get('max_points'))
    raise ValueError(f'Unknown instance kind: {kind}')


def generate(kind, seed, out, **params):
    """Seeds, builds, fills and saves one instance. The seed is set BEFORE construction."""
    random.seed(seed)
    os.makedirs(out, exist_ok=True)
    InstanceGenerator.SAVE_PATH = out
    gen = build(kind, **params)
    gen.build_instance()
    gen.save_instance()
    return gen


# ---------------------------------------------------------------- shared options
def common(f):
    opts = [
        click.option('--name', '-N', required=True, help='Instance id, also the file name (<out>/<name>.json).'),
        click.option('--rows', '-n', default=8, show_default=True, type=click.IntRange(2),
                     help='Rows of the routing area (pin rows/rings are added on top for channel and switchbox).'),
        click.option('--cols', '-m', default=8, show_default=True, type=click.IntRange(2),
                     help='Columns of the routing area.'),
        click.option('--capacity', '-c', default=2, show_default=True, type=click.IntRange(1),
                     help='Capacity of every cell boundary.'),
        click.option('--seed', '-s', default=0, show_default=True, type=int,
                     help='Random seed. The same seed and options give the same instance.'),
        click.option('--out', '-o', default='instances', show_default=True,
                     help='Output directory.'),
    ]
    for o in reversed(opts):
        f = o(f)
    return f


def nets_option(f):
    return click.option('--nets', '-k', default=6, show_default=True, type=click.IntRange(1),
                        help='Number of nets.')(f)


def report(gen):
    print(f'saved {gen.inst_id}: {gen.rows}x{gen.cols}, {len(gen.points)} nets, '
          f'{sum(len(p) for p in gen.points)} terminals')


# ---------------------------------------------------------------- commands
@click.group(help='Generator of global routing instances.')
def main():
    pass


@main.command('random', help='Terminals placed uniformly at random. Each net has 2 terminals plus a geometric number of extra ones, so --points is the mean number of terminals per net.')
@common
@nets_option
@click.option('--points', '-p', default=3.0, show_default=True, type=click.FloatRange(2.0),
              help='Mean number of terminals per net (minimum 2, which gives exactly 2 terminals per net).')
@click.option('--max-points', default=None, type=click.IntRange(2),
              help='Hard cap on terminals per net. Default is twice the mean.')
@click.option('--shared/--distinct', default=False, show_default=True,
              help='Allow different nets to share terminal cells (--shared) or not (--distinct).')
def random_cmd(name, rows, cols, capacity, seed, out, nets, points, max_points, shared):
    report(generate('random', seed, out, rows=rows, cols=cols, capacity=capacity,
                    name=name, nets=nets, points=points,
                    max_points=max_points, distinct=not shared))


@main.command('obstacles', help='Random grid where some cells cannot be crossed. --points is the mean number of terminals per net.')
@common
@nets_option
@click.option('--points', '-p', default=3.0, show_default=True, type=click.FloatRange(2.0),
              help='Mean number of terminals per net (minimum 2).')
@click.option('--density', '-d', default=0.15, show_default=True, type=click.FloatRange(0.0, 0.6),
              help='Fraction of cells that are obstacles.')
@click.option('--max-points', default=None, type=click.IntRange(2),
              help='Hard cap on terminals per net. Default is twice the mean.')
@click.option('--shared/--distinct', default=False, show_default=True,
              help='Allow different nets to share terminal cells.')
def obstacles_cmd(name, rows, cols, capacity, seed, out, nets, points, density, max_points, shared):
    report(generate('obstacles', seed, out, rows=rows, cols=cols, capacity=capacity,
                    name=name, nets=nets, points=points, density=density,
                    max_points=max_points, distinct=not shared))


@main.command('channel', help='Channel routing: pins on the top and bottom rows (added to --rows), capacity 0 along them.')
@common
@nets_option
@click.option('--p-empty', default=0.0, show_default=True, type=click.FloatRange(0.0, 0.9),
              help='Fraction of the pins left unused.')
def channel_cmd(name, rows, cols, capacity, seed, out, nets, p_empty):
    report(generate('channel', seed, out, rows=rows, cols=cols, capacity=capacity,
                    name=name, nets=nets, p_empty=p_empty))


@main.command('switchbox', help='Switchbox routing: pins on all four sides of the area (a ring is added around it).')
@common
@nets_option
@click.option('--p-empty', default=0.0, show_default=True, type=click.FloatRange(0.0, 0.9),
              help='Fraction of the pins left unused.')
@click.option('--pin-capacity', default=1, show_default=True, type=click.IntRange(1),
              help='Capacity of the edge that joins a pin to the interior.')
def switchbox_cmd(name, rows, cols, capacity, seed, out, nets, p_empty, pin_capacity):
    report(generate('switchbox', seed, out, rows=rows, cols=cols, capacity=capacity,
                    name=name, nets=nets, p_empty=p_empty, pin_capacity=pin_capacity))


@main.command('adversarial', help='Wall with a gap. Blockers fill every crossing outside the gap; crossers have terminals far from the gap and must detour. Feasible by construction.')
@common
@click.option('--blockers', '-b', default=None, type=click.IntRange(0),
              help='Number of blocker nets. Default: enough to saturate every non-gap column.')
@click.option('--crossers', '-x', default=3, show_default=True, type=click.IntRange(1),
              help='Nets crossing the wall (at most gap*capacity).')
@click.option('--gap', default=1, show_default=True, type=click.IntRange(1), help='Open columns in the wall.')
@click.option('--crosser-points', default=2, show_default=True, type=click.IntRange(2), help='Terminals per crosser.')
def adversarial_cmd(name, rows, cols, capacity, seed, out, blockers, crossers, gap, crosser_points):
    report(generate('adversarial', seed, out, rows=rows, cols=cols, capacity=capacity, name=name,
                    blockers=blockers, crossers=crossers, gap=gap, crosser_points=crosser_points))


@main.command('planted', help='Plants a routing, then sets each boundary capacity to its planted usage plus --slack. Feasible by construction, very tight.')
@common
@nets_option
@click.option('--points', '-p', default=2.5, show_default=True, type=click.FloatRange(2.0), help='Mean terminals per net.')
@click.option('--max-points', default=None, type=click.IntRange(2), help='Cap on terminals per net.')
@click.option('--slack', default=0, show_default=True, type=click.IntRange(0),
              help='Extra capacity on every boundary. 0 is the hardest.')
@click.option('--noise', default=1.0, show_default=True, type=click.FloatRange(0.0),
              help='Cost noise while planting. Higher gives more winding planted routes.')
def planted_cmd(name, rows, cols, capacity, seed, out, nets, points, max_points, slack, noise):
    report(generate('planted', seed, out, rows=rows, cols=cols, capacity=capacity, name=name,
                    nets=nets, points=points, max_points=max_points, slack=slack, noise=noise))


# ---------------------------------------------------------------- benchmark suite
def suite_specs():
    S = []
    def add(family, label, kind, **p):
        S.append((family, label, kind, p))

    # 1. Sanity: tiny, can be cross-checked by brute force
    for size, k, c in ((4, 3, 1), (5, 4, 1), (5, 5, 2)):
        add('sanity', f'sanity_{size}x{size}_k{k}_c{c}', 'random',
            rows=size, cols=size, capacity=c, nets=k, points=2.5, max_points=4)

    # 2. Load sweep, capacity 1: where does greedy start to fail?
    for k in (4, 6, 8, 10, 12):
        add('load1', f'load_8x8_k{k}_c1', 'random',
            rows=8, cols=8, capacity=1, nets=k, points=2.5, max_points=4)

    # 3. Load sweep, capacity 2
    for k in (8, 12, 16):
        add('load2', f'load_8x8_k{k}_c2', 'random',
            rows=8, cols=8, capacity=2, nets=k, points=2.5, max_points=4)

    # 4. Net size at fixed load
    for pts in (2, 3, 4, 5):
        add('degree', f'degree_8x8_k5_p{pts}', 'random',
            rows=8, cols=8, capacity=2, nets=5, points=pts, max_points=pts + 2)

    # 5. Obstacles
    for d in (0.10, 0.20, 0.30):
        add('obstacles', f'obst_8x8_k6_d{int(d * 100)}', 'obstacles',
            rows=8, cols=8, capacity=2, nets=6, points=2.5, density=d, max_points=4)

    # 6. Channel routing
    for rows, cols, k, pe in ((4, 8, 4, 0.0), (4, 10, 6, 0.1), (6, 10, 5, 0.2)):
        add('channel', f'channel_{rows}x{cols}_k{k}_e{int(pe * 100)}', 'channel',
            rows=rows, cols=cols, capacity=2, nets=k, p_empty=pe)

    # 7. Switchbox routing
    for size, k, pe in ((6, 6, 0.0), (6, 8, 0.0), (8, 8, 0.1)):
        add('switchbox', f'switch_{size}x{size}_k{k}_e{int(pe * 100)}', 'switchbox',
            rows=size, cols=size, capacity=2, nets=k, p_empty=pe)

    # 8. Adversarial wall: forced detours through the gap
    # (size, capacity, crossers, gap, crosser_points)
    for size, cap, x, gap, pts in ((8, 1, 2, 2, 2), (8, 1, 3, 3, 3), (8, 2, 3, 2, 2),
                                   (8, 2, 4, 2, 3), (10, 1, 3, 3, 2), (10, 2, 4, 2, 2)):
        add('adversarial', f'adv_{size}x{size}_c{cap}_x{x}_g{gap}_p{pts}', 'adversarial',
            rows=size, cols=size, capacity=cap, crossers=x, gap=gap, crosser_points=pts)

    # 9. Tight planted: capacity = planted usage (+ slack). Greedy should fail often.
    for size, k, slack in ((6, 6, 0), (6, 6, 1), (8, 8, 0), (8, 8, 1), (8, 12, 0), (10, 10, 0), (10, 14, 0)):
        add('planted', f'planted_{size}x{size}_k{k}_sl{slack}', 'planted',
            rows=size, cols=size, capacity=2, nets=k, points=2.5, max_points=4, slack=slack)
    return S


@main.command('suite', help='Generates the whole benchmark set (every family, several seeds).')
@click.option('--out', '-o', default='instances', show_default=True, help='Output directory.')
@click.option('--seeds', default=3, show_default=True, type=click.IntRange(1),
              help='Instances per configuration.')
@click.option('--only', multiple=True,
              help='Restrict to a family (sanity, load1, load2, degree, obstacles, channel, switchbox, adversarial, planted). Repeatable.')
@click.option('--list', 'list_only', is_flag=True, help='Print the instance names and exit.')
def suite_cmd(out, seeds, only, list_only):
    ok, skipped = 0, []
    for family, label, kind, params in suite_specs():
        if only and family not in only:
            continue
        for seed in range(seeds):
            name = f'{label}_s{seed}'
            if list_only:
                print(name)
                continue
            try:
                generate(kind, seed, out, name=name, **params)
                ok += 1
            except (ValueError, RuntimeError) as e:
                skipped.append((name, str(e)))
    if not list_only:
        print(f'{ok} instances written to {out}/')
        for name, why in skipped:
            print(f'  skipped {name}: {why}')


if __name__ == '__main__':
    main()