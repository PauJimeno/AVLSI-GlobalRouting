import json
import heapq
import random

class InstanceGenerator:
    SAVE_PATH = 'instances'
    def __init__(self, n, m, capacity, n_nets, inst_id):
        self.rows = n
        self.cols = m
        self.capacity = capacity
        self.n_nets = n_nets
        self.inst_id = inst_id
        self.cap = {}
        self.points = [[] for _ in range(n_nets)]
        self.extra = {} # Extra attributes from some of the instances

    def save_instance(self):
        path = f'{InstanceGenerator.SAVE_PATH}/{self.inst_id}.json'
        data = {
            'id': self.inst_id,
            'rows': self.rows,
            'cols': self.cols,
            'edge_capacity': self.cap,
            'net_points': self.points,
        }

        data.update(self.extra)

        with open(f"{path}", 'w') as f:
            json.dump(data, f)

    def build_capacity(self):
        #c[u][v] = capacity of the boundary between adjacent cells u and v (symmetric).
        self.cap = {u: {} for u in range(self.rows * self.cols)}
        for i in range(self.rows):
            for j in range(self.cols):
                u = i * self.cols + j
                if j + 1 < self.cols:
                    self.cap[u][u + 1] = self.cap[u + 1][u] = self.capacity
                if i + 1 < self.rows:
                    self.cap[u][u + self.cols] = self.cap[u + self.cols][u] = self.capacity

    def neighbours(self, u):
        i, j = divmod(u, self.cols)
        if i > 0:             yield u - self.cols
        if i < self.rows - 1: yield u + self.cols
        if j > 0:             yield u - 1
        if j < self.cols - 1: yield u + 1

    def zero_cell(self, u):
        #Makes cell u impassable (every boundary touching it gets capacity 0)
        for w in self.neighbours(u):
            self.cap[u][w] = self.cap[w][u] = 0

    def components(self):
        # Connected components of the cells, following only edges with capacity > 0
        seen, comps = set(), []
        for s in range(self.rows * self.cols):
            if s in seen:
                continue
            seen.add(s)
            comp, stack = [s], [s]
            while stack:
                u = stack.pop()
                for w in self.neighbours(u):
                    if w not in seen and self.cap[u][w] > 0:
                        seen.add(w)
                        comp.append(w)
                        stack.append(w)
            comps.append(comp)
        return comps

    @staticmethod
    def key(u, v):
        return (u, v) if u < v else (v, u)

    def route_tree(self, terminals, used, noise=0.0):
        """Prim-style Steiner tree: Dijkstra from the whole tree to the nearest pending terminal.
        Respects self.cap. Returns (edges, new_used) or None if a terminal cannot be reached."""
        used = dict(used)
        tree, edges = {terminals[0]}, []
        pending = set(terminals) - tree
        while pending:
            dist, prev = {c: 0.0 for c in tree}, {}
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
                for w in self.neighbours(u):
                    if w in tree or used.get(self.key(u, w), 0) >= self.cap[u][w]:
                        continue
                    nd = d + 1.0 + random.random() * noise
                    if nd < dist.get(w, float("inf")):
                        dist[w], prev[w] = nd, u
                        heapq.heappush(heap, (nd, w))
            if target is None:
                return None
            v = target
            while v not in tree:
                u = prev[v]
                used[self.key(u, v)] = used.get(self.key(u, v), 0) + 1
                edges.append([u, v])
                tree.add(v)
                v = u
            pending = set(terminals) - tree
        return edges, used

    def tighten_capacities(self, planted, slack=0):
        """cap(e) = (nets using e in the planted routing) + slack. slack=0 zeroes every unused boundary."""
        usage = {}
        for net in planted:
            for e in {self.key(u, v) for u, v in net}:
                usage[e] = usage.get(e, 0) + 1
        for u in self.cap:
            for v in self.cap[u]:
                self.cap[u][v] = usage.get(self.key(u, v), 0) + slack

    def build_instance(self):
        raise 'build_instance() method must be implemented'