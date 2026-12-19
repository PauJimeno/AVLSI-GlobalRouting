import random

from src.InstanceGenerator import InstanceGenerator

class RandomGrid(InstanceGenerator):
    def __init__(self, n, m, capacity, inst_id, n_nets, expected_points):
        super().__init__(n, m, capacity, n_nets, inst_id)

        self.expected_points = expected_points
        self.p = 1/expected_points # Probability of success (Geometric Distribution)

        self.build_capacity()

    def random_cell(self, n_cand, candidates):
        if n_cand >= self.rows*self.cols:
            raise "Ran out of positions to sample"

        # Sample a random position
        idx = random.randint(n_cand, self.rows*self.cols - 1)

        # Swap selected position and advance 1
        tmp = candidates[idx]
        candidates[idx] = candidates[n_cand]
        candidates[n_cand] = tmp

        return tmp

    def build_instance(self):
        for k in range(self.n_nets):
            candidates = [i for i in range(self.rows*self.cols)]
            n_cand = 0
            # A net has at least 2 points
            self.points[k].append(self.random_cell(n_cand, candidates))
            n_cand += 1
            self.points[k].append(self.random_cell(n_cand, candidates))
            n_cand += 1

            # Add extra points based on a geometric distribution
            while random.random() >= self.p: # Geometric distribution attempts
                self.points[k].append(self.random_cell(n_cand, candidates))
                n_cand += 1
