from z3 import *

ROWS = 5
COLS = 4

N_NETS = 5
# PDF Instance
POINTS = {
    0: [[0,1], [4,2]], # Green
    1: [[0,1], [4,1]], # Purple
    2: [[0,2], [2,3], [4,0]], # Red
    3: [[1,0], [1,3], [3,3]], # Blue
    4: [[2,0], [3,2]], # Yellow
}

EDGE_CAPACITY = 2

n_edges = 2*ROWS*COLS - COLS - ROWS
n_nodes = ROWS*COLS

NEIGH = [(0,1),(1,0),(0,-1),(-1,0)]

def edge_variable(edges):
    p = [{} for _ in range(N_NETS)]

    for u, v in edges:
        for k in range(N_NETS):
            p[k][(u, v)] = Bool(f'P{k}_{u}_{v}')

    return p

def exactly_one_parent(y, p):
    const = []
    for k in range(N_NETS):
        for i in range(ROWS):
            for j in range(COLS):
                v = i * COLS + j
                neighs = []
                for pos_i, pos_j in NEIGH:
                    neigh_i = i + pos_i
                    neigh_j = j + pos_j
                    if 0 <= neigh_i < ROWS and 0 <= neigh_j < COLS: # Neighbor is inside the grid
                        u = neigh_i * COLS + neigh_j
                        neighs.append(p[k][(u,v)])
                if POINTS[k][0][0] != i or POINTS[k][0][1] != j: # If the cell is not a
                    const.append(Implies(y[k][v], PbEq([(q, 1) for q in neighs], 1))) # If node v is part of the net k it can only have one predecessor
                    const.append(Implies(Not(y[k][v]), PbEq([(q, 1) for q in neighs], 0))) # A node that is not part of any net cant have any predecessor
                else:
                    const.append(Sum(neighs) == 0) # A root node of a net can't have any predecessors
    return const

def propagate_depth(p, y, d, edges):
    const = []
    for u, v in edges:
        for k in range(N_NETS):
            const.append(Implies(p[k][(u,v)], And(y[k][v], (d[k][v] == d[k][u]+1))))
    return const

def edge_capacity(p, edges):
    const =  []
    for u, v in edges:
        net_edges = []
        for k in range(N_NETS):
            net_edges.append(p[k][(u,v)])
        const.append(PbLe([(q, 1) for q in net_edges], EDGE_CAPACITY)) # TODO: Make edge cost unique for each cell

    return const

def set_roots(y, d):
    const = []
    for k in range(N_NETS):
        i, j = POINTS[k][0] # Take the first node of the net as the root
        v = i * COLS + j
        const.append(d[k][v]==0) # Roots have distance 0 to the root

    return const

def set_terminals(y):
    const = []
    for k in range(N_NETS):
        for i, j in POINTS[k]:
            v = i * COLS + j
            const.append(y[k][v]) # Roots must be part of its net
    return const

def link_nodes(p, y, edges):
    # Forces an active edge to have its nodes also active
    const = []
    for u, v in edges:
        for k in range(N_NETS):
            const.append(Implies(p[k][(u,v)], And(y[k][u], y[k][v])))
    return const

def routing_length(p, edges):
    routing = []
    for e in edges:
        for k in range(N_NETS):
            routing.append(p[k][e])
    return Sum(routing)

def compute_edges():
    edges = []
    for i in range(ROWS-1, -1, -1):
        for j in range(COLS):
            idx = i * COLS + j
            i_1, j_1 = i - 1, j + 1
            if i_1 >= 0:  # Top neighbour
                idx_1 = i_1 * COLS + j
                edges.append((idx, idx_1))
                edges.append((idx_1, idx))
            if j_1 < COLS:  # Right neighbour
                idx_1 = i * COLS + j_1
                edges.append((idx, idx_1))
                edges.append((idx_1, idx))

    return edges

# Variables

# Ykv = Indicates if cell v is part of net k
y = [[Bool(f'Y{k}_{v}') for v in range(n_nodes)] for k in range(N_NETS)]

# Pkuv
edges = compute_edges()
p = edge_variable(edges)

# Dkv
d = [[BitVec(f'D{k}_{v}', n_nodes.bit_length()) for v in range(n_nodes)] for k in range(N_NETS)]

# Constraints
solver = Optimize()

solver.add(
    exactly_one_parent(y, p) +
    propagate_depth(p, y, d, edges) +
    edge_capacity(p, edges) +
    set_roots(y, d) +
    set_terminals(y) +
    link_nodes(p, y, edges)
)

# Optimization function
solver.minimize(routing_length(p, edges))

# Solve
grid = [[[] for _ in range(COLS)] for _ in range(ROWS)]

if solver.check() == sat:
    model = solver.model()
    for k in range(N_NETS):
        for i in range(ROWS - 1, -1, -1):
            for j in range(COLS):
                v = i * COLS + j
                if is_true(model.eval(y[k][v], model_completion=True)):
                    grid[i][j].append(k)

    print('solution found')
else:
    print('Oh ma gawd somebody call da police')



