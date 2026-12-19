from z3 import *
from z3 import UserPropagateBase

from GenericSolver import GenericSolver
from BaseEncoding import BaseEncoding


class BaseOptimizer(GenericSolver):
    def __init__(self, n, m, capacity, points):
        super().__init__(Optimize())
        self.rows = n
        self.cols = m
        self.points = points
        self.capacity = capacity
        self.edges = self.compute_edges(n, m)
        self.n_nets = len(points)
        self.encoding = BaseEncoding(n, m, self.edges, points, capacity)

        # Instantiate the model variables
        self.y = self.encoding.node_variable()
        self.p = self.encoding.edge_variable()
        self.d = self.encoding.distance_variable()

        # Add constraints to the optimizer engine
        self.engine.add(
            self.encoding.exactly_one_parent(self.y, self.p) +
            self.encoding.propagate_depth(self.p, self.y, self.d) +
            self.encoding.edge_capacity(self.p) +
            self.encoding.set_roots(self.d) +
            self.encoding.set_terminals(self.y) +
            self.encoding.link_nodes(self.p, self.y) +
            self.encoding.no_leafs(self.y, self.p) +
            self.encoding.distance_lower_bound(self.y)
        )

        # Optimize through soft constraints
        #for k in range(self.n_nets):
        #    for v in range(n*m):
        #        self.engine.add_soft(Not(self.y[k][v]), 1)

        # Set the objective function (minimize routing distance)
        self.engine.minimize(self.encoding.routing_length(self.y))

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
        solution = [[] for _ in range(self.n_nets)]

        model = self.engine.model()
        for k in range(self.n_nets):
            for u, v in self.edges:
                if is_true(model.eval(self.p[k][(u, v)], model_completion=True)):
                    solution[k].append([u, v])

        return solution