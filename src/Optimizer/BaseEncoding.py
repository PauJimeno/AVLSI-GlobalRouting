from z3 import *

class BaseEncoding:
    def __init__(self, n, m, graph, net_points, capacity):
        self.rows = n
        self.cols = m
        self.edges = graph
        self.points = net_points
        self.capacity = capacity
        self.n_nets = len(net_points)
        self.n_nodes = n*m

        # Net lengths (n*m by default)
        self.net_lengths = [n*m for _ in range(self.n_nets)]

        # Top, down, left, right neighbours relative to (0,0)
        self.adj = [(0,1), (1,0), (0,-1), (-1,0)]

    # Builds the boolean p_{kuv} variable, where if p_{kuv} = True means edge (u,v) is part of the k-th net
    def edge_variable(self):
        p = [{} for _ in range(self.n_nets)]

        for u, v in self.edges:
            for k in range(self.n_nets):
                p[k][(u, v)] = Bool(f'P{k}_{u}_{v}')

        return p

    def node_variable(self):
        return [[Bool(f'Y{k}_{v}') for v in range(self.n_nodes)] for k in range(self.n_nets)]

    def distance_variable(self):
        var = []
        for k in range(self.n_nets):
            n_bits = self.net_lengths[k].bit_length() # Number of bits needed to represent the net length
            var.append([BitVec(f'D{k}_{v}', n_bits) for v in range(self.n_nodes)])

        return var

    def exactly_one_parent(self, y, p):
        const = []
        for k in range(self.n_nets):
            for i in range(self.rows):
                for j in range(self.cols):
                    v = i * self.cols + j
                    neighs = []
                    for u in self.neighbours(v):
                            neighs.append(p[k][(u, v)])
                    # If the cell is not a root
                    if self.points[k][0] != v:
                        # If node v is part of the net k it can only have one predecessor
                        const.append(Implies(y[k][v], Sum(neighs) == 1))
                        # A node that is not part of any net cant have any predecessor
                        const.append(Implies(Not(y[k][v]), Not(Or(neighs))))
                    else:
                        # A root node of a net can't have any predecessors
                        const.append(Not(Or(neighs)))

        return const

    def propagate_depth(self, p, y, d):
        const = []
        for u, v in self.edges:
            for k in range(self.n_nets):
                const.append(Implies(p[k][(u, v)], And(y[k][v], (d[k][v] == d[k][u] + 1))))

        return const

    def edge_capacity(self, p):
        const = []
        for u, v in self.edges:
            if u < v:
                net_edges = []
                for k in range(self.n_nets):
                    net_edges.append(p[k][(u, v)])
                    net_edges.append(p[k][(v, u)])
                const.append(Sum(net_edges) <= self.capacity[u][v])

        return const

    def set_roots(self, d):
        const = []
        for k in range(self.n_nets):
            v = self.points[k][0]  # Take the first node of the net as the root
            const.append(d[k][v] == 0)  # Roots have distance 0 to the root

        return const

    def set_terminals(self, y):
        const = []
        for k in range(self.n_nets):
            for v in self.points[k]:
                const.append(y[k][v])  # Terminals must be part of its net

        return const

    def link_nodes(self, p, y):
        # Forces an active edge to have its nodes also active
        const = []
        for u, v in self.edges:
            for k in range(self.n_nets):
                const.append(Implies(p[k][(u, v)], And(y[k][u], y[k][v])))
        return const

    def no_leafs(self, y, p):
        # A node that is not a terminal must have a child, else it would be a stray leaf
        const = []
        for k in range(self.n_nets):
            for u in range(self.n_nodes):
                if u not in self.points[k]:
                    child = [p[k][(u,v)] for v in self.neighbours(u)]
                    const.append(Implies(y[k][u], Sum(child)>=1))

        return const

    def distance_lower_bound(self, y):
        const = []
        for k in range(self.n_nets):
            lb = self.steiner_length(k)
            const.append(Sum([y[k][u] for u in range(self.n_nodes)])-1>=lb)

        return const

    def distance_upper_bound(self, y, net_ub):
        const = []
        for k in range(self.n_nets):
            ub = net_ub[k]
            const.append(Sum([y[k][u] for u in range(self.n_nodes)])-1<=ub)

        return const

    def routing_length(self, y):
        # Number of edges and an n node tree (n-1) * K (K = #nets)
        return Sum([y[k][u] for u in range(self.n_nodes) for k in range(self.n_nets)]) - self.n_nets

    def update_net_length(self, net_length):
        self.net_lengths = net_length

    def neighbours(self, idx):
        neigh_pos = []

        # Compute valid neighbours of idx
        i = idx // self.cols
        j = idx % self.cols

        for pos_i, pos_j in self.adj:
            neigh_i = i + pos_i
            neigh_j = j + pos_j
            if 0 <= neigh_i < self.rows and 0 <= neigh_j < self.cols:  # Neighbor is inside the grid
                u = neigh_i * self.cols + neigh_j
                neigh_pos.append(u)

        return neigh_pos

    def steiner_length(self, net):
        ts = self.points[net]  # dedupe terminals
        k = len(ts)
        if k <= 1:
            return 0
        n = self.rows * self.cols

        def dist(a, b):
            return abs(a // self.cols - b // self.cols) + abs(a % self.cols - b % self.cols)

        INF = float("inf")
        dp = [[INF] * n for _ in range(1 << k)]
        for i, t in enumerate(ts):
            for v in range(n):
                dp[1 << i][v] = dist(t, v)
        for S in range(1, 1 << k):
            if S & (S - 1) == 0:
                continue
            for v in range(n):
                T = (S - 1) & S
                while T:
                    dp[S][v] = min(dp[S][v], dp[T][v] + dp[S ^ T][v])
                    T = (T - 1) & S
            # relax along paths
            new = [min(dp[S][u] + dist(u, v) for u in range(n)) for v in range(n)]
            dp[S] = new
        return dp[(1 << k) - 1][ts[0]]
