import time
from z3 import *

class GenericOptimizer:
    def __init__(self):
        # Solving time
        self.computing_time = 0

        # Solver definition
        self.optimizer = Optimize()

    def solve_routing(self):
        time_before = time.time()
        has_solution = self.optimizer.check() == sat
        self.computing_time = round(time.time() - time_before, 3)

        return has_solution

    def get_model(self):
        raise 'get_model() method must be implemented'