import json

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

    def save_instance(self):
        path = f'{InstanceGenerator.SAVE_PATH}/{self.inst_id}.json'
        data = {
            'id': self.inst_id,
            'rows': self.rows,
            'cols': self.cols,
            'edge_capacity': self.cap,
            'net_points': self.points,
        }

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

    def build_instance(self):
        raise 'build_instance() method must be implemented'