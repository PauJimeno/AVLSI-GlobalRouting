import time
from z3 import *

class GenericSolver:
    def __init__(self, engine):
        # Solving time
        self.computing_time = 0

        # Solver definition
        self.engine = engine

    def solve_routing(self):
        time_before = time.time()
        has_solution = self.engine.check() == sat
        self.computing_time = round(time.time() - time_before, 3)

        return has_solution

    def get_model(self):
        raise 'get_model() method must be implemented'