import random
import math

from GridGen.InstanceGenerator import InstanceGenerator

class ChannelGrid(InstanceGenerator):
    def __init__(self, n, m, capacity, inst_id, n_nets, p_empty):
        super().__init__(n, m, capacity, n_nets, inst_id)
        self.p_empty = p_empty # Percentage of empty pins
        # Channel pints where net terminals will be spawned
        self.candidates = [i for i in range(m)] + [i for i in range(m*n+m, m*n+2*m)]
        random.shuffle(self.candidates)
        self.rows += 2 # Account for the upper and lower pin rows

        # Set edge capacity to 0 for pin rows
        self.build_capacity()
        for i in (0, self.rows - 1):  # top and bottom pin rows
            for j in range(self.cols - 1):
                u = i * self.cols + j
                self.cap[u][u + 1] = self.cap[u + 1][u] = 0

    def build_instance(self):
        # Number of pins that will be empty
        empty_pins = math.ceil(2*self.cols*self.p_empty)

        # Remove as many pins as empty pins from the list of candidate positions
        for i in range(empty_pins):
            self.candidates.pop(i)

        n = len(self.candidates)
        base, remainder = divmod(n, self.n_nets)
        start = 0

        for k in range(self.n_nets):
            size = base + (1 if k < remainder else 0)
            self.points[k] = self.candidates[start:start + size]
            start += size
