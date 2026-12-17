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
        self.neighbours = [(0,1), (1,0), (0,-1), (-1,0)]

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
                    for pos_i, pos_j in self.neighbours:
                        neigh_i = i + pos_i
                        neigh_j = j + pos_j
                        if 0 <= neigh_i < self.rows and 0 <= neigh_j < self.cols:  # Neighbor is inside the grid
                            u = neigh_i * self.cols + neigh_j
                            neighs.append(p[k][(u, v)])
                    # If the cell is not a root
                    if self.points[k][0][0] != i or self.points[k][0][1] != j:
                        # If node v is part of the net k it can only have one predecessor
                        const.append(Implies(y[k][v], PbEq([(q, 1) for q in neighs],1)))
                        # A node that is not part of any net cant have any predecessor
                        const.append(Implies(Not(y[k][v]), PbEq([(q, 1) for q in neighs],0)))
                    else:
                        # A root node of a net can't have any predecessors
                        const.append(Sum(neighs) == 0)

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
            net_edges = []
            for k in range(self.n_nets):
                net_edges.append(p[k][(u, v)])
            # TODO: Make edge cost unique for each cell (MAY NOT BE NECESSARY)
            const.append(PbLe([(q, 1) for q in net_edges], self.capacity))

        return const

    def set_roots(self, d):
        const = []
        for k in range(self.n_nets):
            i, j = self.points[k][0]  # Take the first node of the net as the root
            v = i * self.cols + j
            const.append(d[k][v] == 0)  # Roots have distance 0 to the root

        return const

    def set_terminals(self, y):
        const = []
        for k in range(self.n_nets):
            for i, j in self.points[k]:
                v = i * self.cols + j
                const.append(y[k][v])  # Terminals must be part of its net

        return const

    def link_nodes(self, p, y):
        # Forces an active edge to have its nodes also active
        const = []
        for u, v in self.edges:
            for k in range(self.n_nets):
                const.append(Implies(p[k][(u, v)], And(y[k][u], y[k][v])))
        return const

    def routing_length(self, p):
        routing = []
        for e in self.edges:
            for k in range(self.n_nets):
                routing.append(p[k][e])
        return Sum(routing)