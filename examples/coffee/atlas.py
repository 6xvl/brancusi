"""The coffee machine's one texture sheet, laid out by hand: name = (left, top, width, height) in pixels of a SIZE x SIZE sheet.
Plain stuff is one swatch that every part of that material uses again. Labels are whole, upright and sharper."""
SIZE = 1024
AT = dict(steel=(0, 0, 380, 380), plastic=(384, 0, 380, 380), beans=(768, 0, 256, 188), metal=(768, 192, 256, 188),
          logo=(0, 384, 364, 298), plate=(368, 384, 320, 160), notice=(692, 384, 332, 190),
          sleeve=(368, 548, 320, 118), vent=(692, 578, 160, 160), coffee=(856, 578, 160, 160),
          badge=(0, 686, 364, 107), bin=(368, 670, 260, 80), pull=(632, 742, 216, 60), screw=(856, 742, 64, 64), rubber=(928, 742, 92, 64),
          edge=(0, 824, 1024, 18), seam=(0, 846, 1024, 10), paper=(0, 864, 360, 156), gloss=(364, 864, 120, 156))
