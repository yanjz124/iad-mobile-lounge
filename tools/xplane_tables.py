"""Shared between the X-Plane exporter, textures and aircraft file."""
FLAT = ('MIRROR', 'L_WHITE', 'L_AMBER', 'L_RED', 'L_CABIN', 'BLACK', 'SAFETY_RED', 'NEEDLE', 'WHITE', 'L_SIGN', 'CREAM'); GLASS_MATS = ('GLASS', 'CABGLASS')
CELLS = {m: ((i % 4+.5)/4, 1-(i//4+.5)/4) for g in (FLAT, GLASS_MATS) for i, m in enumerate(g)}       # one plain color for each cell of a 4 x 4 sheet
# index of the simulator's generic light that follows each lamp; the plugin drives them
LAMP = dict(LT_HEAD=100, LT_BEACON=101, LT_CABIN=102, LT_TURN_L=103, LT_TURN_R=104, LT_BRAKE=105, LT_MARKER=106, LT_MARKER_C=106, LT_FLOOD=106)
BUTTONS = [('Drive direction', 'iadml/direction'), ('Raise body', 'iadml/raise'), ('Lower body', 'iadml/lower'), ('Cab end doors', 'iadml/doors_cab'), ('Rear doors', 'iadml/doors_rear'), ('Canopy', 'iadml/canopy'),
           ('Headlights', 'iadml/headlights'), ('Beacon', 'iadml/beacon'), ('Marker lights', 'iadml/markers'), ('Cabin lights', 'iadml/cabin_lights'), ('Wiper', 'iadml/wiper'), ('Parking brake', 'iadml/parking_brake')]
