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
        n_bits = self.n_nodes.bit_length() # Number of bits needed to represent the number of nodes
        return [[BitVec(f'D{k}_{v}', n_bits) for v in range(self.n_nodes)] for k in range(self.n_nets)]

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
                const.append(Sum(net_edges) <= self.capacity)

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
            for u in range(self.rows*self.cols):
                if u not in self.points[k]:
                    child = [p[k][(u,v)] for v in self.neighbours(u)]
                    const.append(Implies(y[k][u], Sum(child)>=1))

        return const


    def routing_length(self, p):
        routing = []
        for e in self.edges:
            for k in range(self.n_nets):
                routing.append(p[k][e])
        return Sum(routing)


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