from RandomGrid import RandomGrid
from ChannelGrid import ChannelGrid

r = RandomGrid(6, 6, 2, "random_6_6", 7, 3)

r.build_instance()
r.save_instance()

#c = ChannelGrid(3,10, 2, "channel_3_10", 7, 0.1)
#c.build_instance()
#c.save_instance()