import random
from GridGen.InstanceGenerator import InstanceGenerator

class AdversarialPlantedGrid(InstanceGenerator):
    def __init__(self, n, m, capacity, inst_id, n_blockers, n_crossers,
                 gap=1, crosser_points=2, max_tries=300):
        super().__init__(n, m, capacity, 0, inst_id)
        self.n_blockers = n_blockers            # None = saturate every non-gap column
        self.n_crossers, self.gap = n_crossers, gap
        self.crosser_points, self.max_tries = crosser_points, max_tries
        self.wall = (n - 1) // 2                # wall between rows `wall` and `wall + 1`
        self.build_capacity()

    def build_instance(self):
        R, C, r, cap = self.rows, self.cols, self.wall, self.capacity
        if cap - 1 > r or cap - 1 > R - 2 - r:
            raise ValueError("Grid too small for this capacity")
        if self.gap >= C:
            raise ValueError("gap must be smaller than the number of columns")
        if self.n_crossers > self.gap * cap:
            raise ValueError(f"At most gap*capacity = {self.gap * cap} crossers fit through the gap")

        # Gap on one side of the grid; crossers live far from it
        gap_cols = list(range(self.gap)) if random.random() < 0.5 else list(range(C - self.gap, C))
        dist = lambda c: min(abs(c - g) for g in gap_cols)
        free_cols = [c for c in range(C) if c not in gap_cols]
        far_dist = max(1, (C - self.gap) // 2)
        far_cols = [c for c in free_cols if dist(c) >= far_dist]
        if not far_cols:
            raise ValueError("No columns far enough from the gap")

        slots = [(c, i) for c in free_cols for i in range(cap)]
        if self.n_blockers is not None:
            random.shuffle(slots)
            slots = slots[:self.n_blockers]

        used, routing, taken = {}, [], set()
        self.points = []

        # Blockers: straight vertical nets that fill the wall crossings
        for c, i in slots:
            edges = []
            for row in range(r - i, r + i + 1):
                u = row * C + c
                used[self.key(u, u + C)] = used.get(self.key(u, u + C), 0) + 1
                edges.append([u, u + C])
            top, bot = (r - i) * C + c, (r + 1 + i) * C + c
            self.points.append([top, bot])
            taken |= {top, bot}
            routing.append(edges)

        # Crossers: terminals on both sides of the wall, far from the gap
        for _ in range(self.n_crossers):
            for _ in range(self.max_tries):
                a = [row * C + c for row in range(0, r + 1) for c in far_cols if row * C + c not in taken]
                b = [row * C + c for row in range(r + 1, R) for c in far_cols if row * C + c not in taken]
                if not a or not b:
                    raise ValueError("Ran out of free terminal cells")
                terms = [random.choice(a), random.choice(b)]
                pool = [x for x in a + b if x not in terms]
                terms += random.sample(pool, min(self.crosser_points - 2, len(pool)))
                res = self.route_tree(terms, used, noise=0.01)
                if res is not None:
                    edges, used = res
                    self.points.append(terms)
                    taken |= set(terms)
                    routing.append(edges)
                    break
            else:
                raise RuntimeError("Could not plant a crosser")

        self.n_nets = len(self.points)
        self.extra['planted_routing'] = routing
        self.extra['planted_length'] = sum(len(e) for e in routing)
        self.extra['gap_cols'] = gap_cols