import random
from GridGen.InstanceGenerator import InstanceGenerator

class RandomObstacleGrid(InstanceGenerator):
    def __init__(self, n, m, capacity, inst_id, n_nets, expected_points, obstacle_density,
                 max_points=None, distinct=True):
        super().__init__(n, m, capacity, n_nets, inst_id)
        if expected_points < 2:
            raise ValueError("expected_points must be >= 2")
        self.p = 1 / (expected_points - 1)
        self.max_points = max_points or 2 * round(expected_points)
        self.distinct = distinct
        self.build_capacity()

        n_obs = round(obstacle_density * n * m)
        self.obstacles = sorted(random.sample(range(n * m), n_obs))
        for u in self.obstacles:
            self.zero_cell(u)
        self.extra['obstacles'] = self.obstacles

    def build_instance(self):
        obs = set(self.obstacles)
        comps = [c for c in self.components() if len(c) >= 2 and not (set(c) & obs)]
        if not comps:
            raise ValueError("Obstacle density too high: no free region with 2+ cells")

        used = set()
        for k in range(self.n_nets):
            size = 2
            while size < self.max_points and random.random() >= self.p:
                size += 1

            # Only regions that still have enough unused cells for this net
            avail = [[c for c in comp if c not in used] for comp in comps] if self.distinct \
                    else comps
            ok = [a for a in avail if len(a) >= size]
            if not ok:
                # Shrink the net to the largest region still available
                ok = [a for a in avail if len(a) >= 2]
                if not ok:
                    raise ValueError("Ran out of free cells for distinct terminals")
                size = min(size, max(len(a) for a in ok))
                ok = [a for a in ok if len(a) >= size]

            region = random.choices(ok, weights=[len(a) for a in ok])[0]
            self.points[k] = random.sample(region, size)
            used.update(self.points[k])