import random
from GridGen.InstanceGenerator import InstanceGenerator

class TightPlantedGrid(InstanceGenerator):
    def __init__(self, n, m, capacity, inst_id, n_nets, expected_points,
                 slack=0, noise=1.0, max_points=None, max_tries=100):
        super().__init__(n, m, capacity, n_nets, inst_id)
        if expected_points < 2:
            raise ValueError("expected_points must be >= 2")
        self.p = 1 / (expected_points - 1)
        self.max_points = max_points or 2 * round(expected_points)
        self.slack, self.noise, self.max_tries = slack, noise, max_tries
        self.build_capacity()                   # loose capacity used only while planting

    def build_instance(self):
        n_cells = self.rows * self.cols
        for _ in range(self.max_tries):
            free = list(range(n_cells))
            random.shuffle(free)
            used, routing, points, ok = {}, [], [], True
            for k in range(self.n_nets):
                size = 2
                while size < self.max_points and random.random() >= self.p:
                    size += 1
                if len(free) < size:
                    raise ValueError("Ran out of free cells for distinct terminals")
                terms = [free.pop() for _ in range(size)]
                res = self.route_tree(terms, used, noise=self.noise)
                if res is None:
                    ok = False
                    break
                edges, used = res
                points.append(terms)
                routing.append(edges)
            if ok:
                break
        else:
            raise RuntimeError("Could not plant a routing: lower the number of nets")

        self.points = points
        self.tighten_capacities(routing, self.slack)
        self.extra['planted_routing'] = routing
        self.extra['planted_length'] = sum(len(e) for e in routing)
        self.extra['slack'] = self.slack