from z3 import *
from z3 import UserPropagateBase
import time

from GenericSolver import GenericSolver
from BaseEncoding import BaseEncoding

class TreePropagator(UserPropagateBase):
    """Forbids cycles among the parent arcs p[k][(u,v)] ("u is the parent of v")."""

    def __init__(self, s, p, n_nets, edges):
        super().__init__(s)
        self.par = [dict() for _ in range(n_nets)]   # par[k][v] = u
        self.lit = {}                                # (k,u,v) -> literal
        self.info = {}                               # literal id -> (k,u,v)
        self.trail = []                              # (k,v) in assignment order
        self.levels = []                             # trail length at each push

        self.add_fixed(self._fixed)
        for k in range(n_nets):
            for (u, v) in edges:
                lit = p[k][(u, v)]
                self.lit[(k, u, v)] = lit
                self.info[lit.get_id()] = (k, u, v)
                self.add(lit)

    def _fixed(self, x, val):
        if not is_true(val):
            return                                   # only true arcs matter
        k, u, v = self.info[x.get_id()]
        par = self.par[k]
        new_arc = self.lit[(k, u, v)]

        # v already has a parent: violates "at most one parent", so conflict now
        if v in par:
            self.conflict(deps=[self.lit[(k, par[v], v)], new_arc])
            return

        # Walk upwards from u. Reaching v means the new arc closes a cycle.
        cycle = [new_arc]
        cur = u
        while cur in par:
            pc = par[cur]
            cycle.append(self.lit[(k, pc, cur)])
            if pc == v:
                self.conflict(deps=cycle)
                return
            cur = pc

        par[v] = u
        self.trail.append((k, v))

    # ---- backtracking ----
    def push(self):
        self.levels.append(len(self.trail))

    def pop(self, n):
        target = self.levels[-n]
        del self.levels[-n:]
        while len(self.trail) > target:
            k, v = self.trail.pop()
            del self.par[k][v]

    def fresh(self, new_ctx):
        return self

class CustomOptimizer(GenericSolver):
    def __init__(self, n, m, capacity, points):
        super().__init__(Solver())
        self.rows = n
        self.cols = m
        self.points = points
        self.capacity = capacity
        self.edges = self.compute_edges(n, m)
        self.n_nets = len(points)
        self.encoding = BaseEncoding(n, m, self.edges, points, capacity)
        self.best = None # Final solution

        # Instantiate the model variables
        self.y = self.encoding.node_variable()
        self.p = self.encoding.edge_variable()

        # Add constraints to the optimizer engine
        self.optimizer.add(
            self.encoding.exactly_one_parent(self.y, self.p) +
            self.encoding.edge_capacity(self.p) +
            self.encoding.set_terminals(self.y) +
            self.encoding.link_nodes(self.p, self.y) +
            self.encoding.no_leafs(self.y, self.p)
        )

        # Link the custom propagator
        self.prop = TreePropagator(self.optimizer, self.p, self.n_nets, self.edges)
        self.total = self.encoding.routing_length(self.y)

    def optimize_routing(self):
        time_before = time.time()
        has_solution = False
        while self.optimizer.check() == sat:
            has_solution = True
            self.best = self.get_model()  # extract before adding constraints
            length = self.optimizer.model().eval(self.total, model_completion=True).as_long()
            self.optimizer.add(self.total < length)  # permanent, no push/pop
        self.computing_time = round(time.time() - time_before, 3)

        return has_solution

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
        return self.best
