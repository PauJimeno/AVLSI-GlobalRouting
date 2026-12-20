from z3 import *
import time

from Optimizer.GenericSolver import GenericSolver
from Optimizer.BaseEncoding import BaseEncoding
from Optimizer.BooleanEncoding import BooleanEncoding


class BaseOptimizer(GenericSolver):
    def __init__(self, n, m, capacity, points, build_solver=True):
        super().__init__()
        self.rows = n
        self.cols = m
        self.points = points
        self.capacity = capacity
        self.edges = [(u, v) for (u, v) in self.compute_edges(n, m) if capacity[u][v] > 0]
        self.n_nets = len(points)
        self.encoding = BooleanEncoding(n, m, self.edges, points, capacity)

        self.y, self.p, self.d = None, None, None
        if build_solver:  # skip the big D = n*m model when greedy gives U
            self.set_variables()
            self.set_bool_constraints(self.solver)

        # Instantiate the model variables
        self.set_variables()

        # Add constraints to the solver engine
        self.set_bool_constraints(self.solver)

    def optimize_routing(self, net_lengths):
        # Update net lengths from found solution
        self.encoding.update_net_length(net_lengths)

        # Set up variables
        self.set_variables()

        # Set up optimizer vars and constraints
        self.set_bool_constraints(self.optimizer)

        # Add upper bound from the found solution net lengths
        self.optimizer.add(
            self.encoding.distance_upper_bound(self.y, net_lengths)
        )

        # Optimize through soft constraints
        for k in range(self.n_nets):
            for v in range(self.rows*self.cols):
                self.optimizer.add_soft(Not(self.y[k][v]), 1)

        time_before = time.time()
        result = self.optimizer.check()
        self.computing_time = round(time.time() - time_before, 3)
        return result  # sat / unknown, so the caller can see timeouts


    def set_constraints(self, engine):
        engine.add(
            self.encoding.exactly_one_parent(self.y, self.p) +
            #self.encoding.propagate_depth(self.p, self.y, self.d) +
            self.encoding.edge_capacity(self.p) +
            #self.encoding.set_roots(self.d) +
            self.encoding.set_terminals(self.y) +
            self.encoding.link_nodes(self.p, self.y) +
            self.encoding.no_leafs(self.y, self.p) +
            self.encoding.distance_lower_bound(self.y)
        )

    def set_bool_constraints(self, engine):
        engine.add(
            self.encoding.exactly_one_parent(self.y, self.p) +
            self.encoding.edge_capacity(self.p) +
            self.encoding.set_terminals(self.y) +
            self.encoding.link_nodes(self.p, self.y) +
            self.encoding.layered_reachability(self.p, self.y) +
            self.encoding.no_leafs(self.y, self.p)
        )

    def set_variables(self):
        self.y = self.encoding.node_variable()
        self.p = self.encoding.edge_variable()
        #self.d = self.encoding.distance_variable()

    @staticmethod
    def compute_edges(n, m):
        edges = []
        for i in range(n - 1, -1, -1): # Rows
            for j in range(m): # Cols
                idx = i * m + j
                i_1, j_1 = i - 1, j + 1
                if i_1 >= 0:  # Top neighbour
                    idx_1 = i_1 * m + j
                    edges.append((idx, idx_1))
                    edges.append((idx_1, idx))
                if j_1 < m:  # Right neighbour
                    idx_1 = i * m + j_1
                    edges.append((idx, idx_1))
                    edges.append((idx_1, idx))

        return edges

    def get_model(self):
        # Solution is represented by the edges of each net
        solution = [[] for _ in range(self.n_nets)]

        model = self.optimizer.model()
        for k in range(self.n_nets):
            for u, v in self.edges:
                if is_true(model.eval(self.p[k][(u, v)], model_completion=True)):
                    solution[k].append([u, v])

        return solution

    def get_solver_model(self):
        # Solution is represented by the length of each net
        solution = [0 for _ in range(self.n_nets)]

        model = self.solver.model()
        for k in range(self.n_nets):
            for u, v in self.edges:
                if is_true(model.eval(self.p[k][(u, v)], model_completion=True)):
                    solution[k]+=1

        return solution
