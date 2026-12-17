import json

from BaseOptimizer import BaseOptimizer
from RoutingDrawer import RoutingDrawer

instance_path = 'instances/pdf_instance.json'
solution_path = 'out'

def load_json(path):
    with open(path) as f:
        json_content = json.load(f)
    return json_content


instance = load_json(instance_path)
n = instance['rows']
m = instance['cols']
capacity = instance['edge_capacity']
points = instance['net_points']
instance_id = instance['id']

optimizer = BaseOptimizer(n, m, capacity, points)

if optimizer.solve_routing():
    print(f'Optimal routing found in {optimizer.computing_time}s')
    edges = optimizer.get_model()
    length = sum([len(net) for net in edges])
    print(f'Routing length: {length}')
    drawer = RoutingDrawer(n, m, edges, points)
    drawer.draw(f'{solution_path}/{instance_id}.svg')

else:
    print('Instance is unroutable')