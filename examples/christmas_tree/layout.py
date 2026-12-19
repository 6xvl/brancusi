"""A decorated Christmas tree, as it stands in a living room or shop. Two looks: real (needle cards) and solid (pointed tiers).

In every photo: a full cone about 3 wide to 5 high, dark inside and lighter at the tips; low branches hang, high ones reach up; baubles in
three colours hang from the branch ENDS, bigger ones lower down; a chain of warm lights winds round it; a star on the very tip;
a bowl stand on splayed legs; presents underneath."""
FOOT = (0, 0, .34)               # the trunk stands in the bowl
TOP, RADIUS, CROWN = 8.1, 2.35, .95      # tip of the tree, reach of the lowest branches, bare trunk below them
STAR = (TOP + .20, .46)          # middle, size
BAUBLES = [('Red', .23, 15), ('Gold', .19, 17), ('Cream', .155, 19)]      # group, radius, how many
GIFTS = [(-1.35, -1.25, 1.05, .85, .62, .30, 'A'), (.75, -1.65, .80, .80, .80, -.25, 'B'), (1.75, -.75, .95, .62, .42, .55, 'C')]      # x, y, w, d, h, turn, paper
COLOURS = 'Bark=5b4331,Red=b3202c,Gold=d8a63a,Cream=efe6d3,Metal=c9a55a,Wire=1f3325,Led=ffd98a,Stand=8c1f28,PaperA=b3202c,PaperB=24533b,PaperC=efe6d3,Ribbon=d8a63a'      # solid look: without Wire, with Needles=2f6b3f
