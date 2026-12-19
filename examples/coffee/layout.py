"""Korean convenience store coffee machine, standing on a counter at z 0. Front is -y. 1 stud is about 17 cm, as on the register.
From photos: two clear bean hoppers, a wide tilted touch screen that sticks out past the body, a deep cup bay with a spout block,
a slotted drip tray that pokes out, silver sides on a black body, four feet, a pull-out grounds bin below."""
import math
W, D0, D1, H = 1.14, -1.36, 1.46, 3.52        # half width, front, back, top of the body
FLOOR, BAY, ROOF = .86, -.42, 2.16            # cup bay: floor height, back wall, ceiling
SCREEN, LEAN, GLASS = (0, -1.52, 2.93), math.radians(12), (2.10, 1.10)      # middle of the glass, lean, size
BIN = (0, D0 - .012, .46)                     # middle of the grounds bin's front, its size
BIN_SIZE = (1.80, .44)
NOTE, NOTE_SIZE = (.66, BAY, 1.66), (.70, .40)   # painted notice on the bay's back wall
CUP = (0, -1.00, FLOOR + .046)
