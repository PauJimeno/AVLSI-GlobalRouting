import json

from BaseOptimizer import BaseOptimizer
from RoutingDrawer import RoutingDrawer

instance_path = 'instances/random_6_6.json'
solution_path = 'out'

def load_json(path):
    with open(path) as f:
        json_content = json.load(f)
    return json_content


instance = load_json(instance_path)
n = instance['rows']
m = instance['cols']
capacity = {
    int(k): {int(inner_k): v for inner_k, v in inner.items()}
    for k, inner in instance['edge_capacity'].items()
}
points = instance['net_points']
instance_id = instance['id']

optimizer = BaseOptimizer(n, m, capacity, points)


# First find if the instance is routable
if optimizer.solve_routing():
    print(f'Found valid routing in {optimizer.computing_time}s')
    solution = optimizer.get_solver_model()
    length = sum(solution)
    print(f'Routing length: {length}')

    # Optimize the routing
    print('Optimizing the length of the routing')
    optimizer.optimize_routing(solution)
    print(f'Found optimal routing in {optimizer.computing_time}s')
    edges = optimizer.get_model()
    length = sum([len(net) for net in edges])
    print(f'Routing length: {length}')

    # Save instance as SVG image
    drawer = RoutingDrawer(n, m, edges, points)
    drawer.draw(f'{solution_path}/{instance_id}.svg')

else:
    print('Instance is unroutable')