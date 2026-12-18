import json

class InstanceGenerator:
    SAVE_PATH = 'instances'
    def __init__(self, n, m, capacity, n_nets, inst_id):
        self.rows = n
        self.cols = m
        self.capacity = capacity
        self.n_nets = n_nets
        self.inst_id = inst_id
        self.points = [[] for _ in range(n_nets)]

    def save_instance(self):
        path = f'{InstanceGenerator.SAVE_PATH}/{self.inst_id}.json'
        data = {
            'id': self.inst_id,
            'rows': self.rows,
            'cols': self.cols,
            'edge_capacity': self.capacity,
            'net_points': self.points
        }

        with open(f"{path}", 'w') as f:
            json.dump(data, f)

    def build_instance(self):
        raise 'build_instance() method must be implemented'