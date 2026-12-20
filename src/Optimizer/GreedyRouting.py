import heapq
import random


def greedy_route(rows, cols, points, capacity, order, alpha=0.0, noise=0.0, rng=None):
    """
    Routes the nets in the given order, sharing one usage counter per undirected edge.
    Returns a list (one entry per net) of edges [u, v], or None if some net cannot connect.
    """
    def nbrs(u):
        i, j = divmod(u, cols)
        if i > 0:        yield u - cols
        if i < rows - 1: yield u + cols
        if j > 0:        yield u - 1
        if j < cols - 1: yield u + 1

    def key(u, v):
        return (u, v) if u < v else (v, u)

    used = {}                                   # undirected edge -> nets using it
    solution = [None] * len(points)

    for k in order:
        root = points[k][0]
        terms = set(points[k])
        tree = {root}
        edges = []
        pending = terms - tree

        while pending:
            # Multi-source Dijkstra from the whole current tree
            dist = {c: 0.0 for c in tree}
            prev = {}
            heap = [(0.0, c) for c in tree]
            heapq.heapify(heap)
            target = None

            while heap:
                d, u = heapq.heappop(heap)
                if d > dist[u]:
                    continue
                if u in pending:
                    target = u
                    break
                for w in nbrs(u):
                    if w in tree:
                        continue
                    e = key(u, w)
                    cap = capacity[u][w]
                    cnt = used.get(e, 0)
                    if cnt >= cap:              # boundary full (also covers cap = 0)
                        continue
                    cost = 1.0 + alpha * cnt / cap
                    if noise and rng:
                        cost += rng.random() * noise
                    nd = d + cost
                    if nd < dist.get(w, float("inf")):
                        dist[w] = nd
                        prev[w] = u
                        heapq.heappush(heap, (nd, w))

            if target is None:                  # unreachable with remaining capacity
                return None

            # Walk back to the tree, committing the path
            v = target
            while v not in tree:
                u = prev[v]
                used[key(u, v)] = used.get(key(u, v), 0) + 1
                edges.append([u, v])
                tree.add(v)
                v = u
            pending = terms - tree              # terminals on the path are now connected

        solution[k] = edges

    return solution


def best_greedy_route(rows, cols, points, capacity, tries=200, seed=0):
    """Tries several net orders and congestion weights. Returns (length, solution) or None."""
    rng = random.Random(seed)
    n = len(points)

    def hpwl(k):
        rs = [v // cols for v in points[k]]
        cs = [v % cols for v in points[k]]
        return (max(rs) - min(rs)) + (max(cs) - min(cs))

    orders = [
        sorted(range(n), key=hpwl),                              # short nets first
        sorted(range(n), key=hpwl, reverse=True),                # long nets first
        sorted(range(n), key=lambda k: -len(set(points[k]))),    # most terminals first
    ]
    for _ in range(tries):
        o = list(range(n))
        rng.shuffle(o)
        orders.append(o)

    best = None
    for idx, order in enumerate(orders):
        for alpha in (0.0, 0.5, 2.0):
            noisy = idx >= 3                                     # noise only on random orders
            sol = greedy_route(rows, cols, points, capacity, order,
                               alpha=alpha, noise=0.3 if noisy else 0.0, rng=rng)
            if sol is None:
                continue
            length = sum(len(e) for e in sol)
            if best is None or length < best[0]:
                best = (length, sol)
    return best