import random

from GridGen.InstanceGenerator import InstanceGenerator

class RandomGrid(InstanceGenerator):
    def __init__(self, n, m, capacity, inst_id, n_nets, expected_points,
                 max_points=None, distinct=True):
        super().__init__(n, m, capacity, n_nets, inst_id)
        if expected_points < 2:
            raise ValueError("expected_points must be >= 2 (every net has 2 terminals)")
        self.expected_points = expected_points
        # Extra terminals ~ geometric with mean (expected_points - 2)
        self.p = 1 / (expected_points - 1)
        self.max_points = max_points or 2 * round(expected_points)   # caps the tail
        self.distinct = distinct
        self.build_capacity()

    def build_instance(self):
        n_cells = self.rows * self.cols
        free = list(range(n_cells))
        random.shuffle(free)

        for k in range(self.n_nets):
            size = 2
            while size < self.max_points and random.random() >= self.p:
                size += 1

            if self.distinct:
                if len(free) < size:
                    raise ValueError("Ran out of free cells for distinct terminals")
                self.points[k] = [free.pop() for _ in range(size)]
            else:
                self.points[k] = random.sample(range(n_cells), size)