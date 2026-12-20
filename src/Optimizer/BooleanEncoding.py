from z3 import *

class BooleanEncoding:
    def __init__(self, n, m, graph, net_points, capacity):
        self.rows = n
        self.cols = m
        self.edges = graph
        self.arc_set = set(graph)
        self.points = net_points
        self.capacity = capacity
        self.n_nets = len(net_points)
        self.n_nodes = n * m

        # Depth bound D_k per net = number of reachability layers.
        # Default is loose (n*m); tighten it with update_net_length().
        self.net_lengths = [n * m for _ in range(self.n_nets)]

        self.adj = [(0, 1), (1, 0), (0, -1), (-1, 0)]

        # Incoming arcs per cell, used by the reachability layers
        self.in_arcs = {v: [] for v in range(self.n_nodes)}
        for u, v in self.edges:
            self.in_arcs[v].append(u)

    # ---------- variables ----------
    def edge_variable(self):
        p = [{} for _ in range(self.n_nets)]
        for u, v in self.edges:
            for k in range(self.n_nets):
                p[k][(u, v)] = Bool(f'P{k}_{u}_{v}')
        return p

    def node_variable(self):
        return [[Bool(f'Y{k}_{v}') for v in range(self.n_nodes)] for k in range(self.n_nets)]

    # ---------- core constraints ----------
    def exactly_one_parent(self, y, p):
        const = []
        for k in range(self.n_nets):
            for v in range(self.n_nodes):
                neighs = [p[k][(u, v)] for u in self.neighbours(v)]
                if not neighs:
                    if self.points[k][0] != v:
                        const.append(Not(y[k][v]))  # an isolated cell can never be in the net
                    continue
                if self.points[k][0] != v:
                    const.append(Implies(y[k][v], PbEq([(q, 1) for q in neighs], 1)))
                    const.append(Implies(Not(y[k][v]), Not(Or(neighs))))
                else:
                    const.append(Not(Or(neighs)))      # root has no parent
        return const

    def edge_capacity(self, p):
        const = []
        for u, v in self.edges:
            if u < v:
                lits = [p[k][(u, v)] for k in range(self.n_nets)] + \
                       [p[k][(v, u)] for k in range(self.n_nets)]
                const.append(PbLe([(q, 1) for q in lits], self.capacity[u][v]))
        return const

    def set_terminals(self, y):
        # Also covers the root, which is points[k][0]
        return [y[k][v] for k in range(self.n_nets) for v in self.points[k]]

    def link_nodes(self, p, y):
        # Essential: an active arc forces y on BOTH ends (prevents phantom roots)
        const = []
        for u, v in self.edges:
            for k in range(self.n_nets):
                const.append(Implies(p[k][(u, v)], And(y[k][u], y[k][v])))
        return const

    # ---------- pure boolean connectivity (replaces d) ----------
    def layered_reachability(self, p, y):
        """
        R[k,v,i] = "v is reached from the root of net k within i steps along true arcs".
        Only the implication R -> support is needed: each terminal's R unrolls into a
        real chain of true arcs back to the root. Uses self.net_lengths[k] as D_k.
        """
        const = []
        for k in range(self.n_nets):
            root, Dk = self.points[k][0], self.net_lengths[k]

            # R exists only for dist(root, v) <= i <= Dk
            r = {}
            for v in range(self.n_nodes):
                if v == root:
                    continue
                for i in range(self.manhattan(root, v), Dk + 1):
                    r[v, i] = Bool(f'R{k}_{v}_{i}')

            def R(v, i):
                if v == root:
                    return BoolVal(True)
                if i < self.manhattan(root, v):
                    return BoolVal(False)
                return r[v, i]

            for v in range(self.n_nodes):
                if v == root:
                    continue
                for i in range(max(1, self.manhattan(root, v)), Dk + 1):
                    support = [R(v, i - 1)]                       # already reached earlier
                    for u in self.in_arcs[v]:
                        if self.manhattan(root, u) <= i - 1:      # u could be reached by i-1
                            support.append(And(p[k][(u, v)], R(u, i - 1)))
                    const.append(Implies(r[v, i], Or(support)))

            # Any cell in the net must reach the root within Dk steps
            for v in range(self.n_nodes):
                if v == root:
                    continue
                # Any cell in the net must reach the root within Dk steps
                const.append(Implies(y[k][v], R(v, Dk)))

        return const

    # ---------- redundant constraints (optional) ----------
    def no_leafs(self, y, p):
        const = []
        for k in range(self.n_nets):
            for u in range(self.n_nodes):
                if u not in self.points[k]:
                    child = [p[k][(u, v)] for v in self.neighbours(u)]
                    if not child:
                        const.append(Not(y[k][u]))
                        continue
                    const.append(Implies(y[k][u], Or(child)))
        return const

    def distance_lower_bound(self, y):
        const = []
        for k in range(self.n_nets):
            lb = self.steiner_length(k)
            const.append(Sum([If(y[k][u], 1, 0) for u in range(self.n_nodes)]) - 1 >= lb)
        return const

    def distance_upper_bound(self, y, net_ub):
        const = []
        for k in range(self.n_nets):
            const.append(Sum([If(y[k][u], 1, 0) for u in range(self.n_nodes)]) - 1 <= net_ub[k])
        return const

    def routing_length(self, y):
        return Sum([If(y[k][u], 1, 0) for u in range(self.n_nodes)
                    for k in range(self.n_nets)]) - self.n_nets

    # ---------- helpers ----------
    def update_net_length(self, net_length):
        self.net_lengths = net_length

    def manhattan(self, a, b):
        return abs(a // self.cols - b // self.cols) + abs(a % self.cols - b % self.cols)

    def neighbours(self, idx):
        i, j = divmod(idx, self.cols)
        res = []
        for di, dj in self.adj:
            ni, nj = i + di, j + dj
            if 0 <= ni < self.rows and 0 <= nj < self.cols:
                w = ni * self.cols + nj
                if (idx, w) in self.arc_set:
                    res.append(w)
        return res

    def steiner_length(self, net):
        ts = sorted(set(self.points[net]))
        k = len(ts)
        if k <= 1:
            return 0
        n = self.n_nodes
        INF = float("inf")
        dp = [[INF] * n for _ in range(1 << k)]
        for i, t in enumerate(ts):
            for v in range(n):
                dp[1 << i][v] = self.manhattan(t, v)
        for S in range(1, 1 << k):
            if S & (S - 1) == 0:
                continue
            for v in range(n):
                T = (S - 1) & S
                while T:
                    dp[S][v] = min(dp[S][v], dp[T][v] + dp[S ^ T][v])
                    T = (T - 1) & S
            dp[S] = [min(dp[S][u] + self.manhattan(u, v) for u in range(n)) for v in range(n)]
        return dp[(1 << k) - 1][ts[0]]