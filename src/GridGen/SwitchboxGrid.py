import random
from GridGen.InstanceGenerator import InstanceGenerator

class SwitchboxGrid(InstanceGenerator):
    def __init__(self, n, m, capacity, inst_id, n_nets, p_empty=0.0, pin_capacity=1):
        super().__init__(n, m, capacity, n_nets, inst_id)
        self.p_empty = p_empty
        self.rows, self.cols = n + 2, m + 2 # add the pin ring
        self.build_capacity()

        def ring(u):
            i, j = divmod(u, self.cols)
            return i in (0, self.rows - 1) or j in (0, self.cols - 1)

        for u in range(self.rows * self.cols):
            for w in self.neighbours(u):
                if ring(u) and ring(w):              # along the ring: no wiring
                    self.cap[u][w] = 0
                elif ring(u) or ring(w):             # pin -> interior
                    self.cap[u][w] = min(capacity, pin_capacity)

    def pins(self):
        R, C = self.rows, self.cols
        top    = [j for j in range(1, C - 1)]
        bottom = [(R - 1) * C + j for j in range(1, C - 1)]
        left   = [i * C for i in range(1, R - 1)]
        right  = [i * C + C - 1 for i in range(1, R - 1)]
        return top + bottom + left + right           # corners excluded

    def build_instance(self):
        candidates = self.pins()
        random.shuffle(candidates)
        candidates = candidates[round(self.p_empty * len(candidates)):]   # drop empty pins
        if len(candidates) < 2 * self.n_nets:
            raise ValueError("Not enough pins: every net needs at least 2")

        base, rem = divmod(len(candidates), self.n_nets)
        start = 0
        for k in range(self.n_nets):
            size = base + (1 if k < rem else 0)
            self.points[k] = candidates[start:start + size]
            start += size