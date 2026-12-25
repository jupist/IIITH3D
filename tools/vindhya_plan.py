"""Vindhya, traced by hand from the floor drawings (automatic tracing took desks for walls and windows for doors).
Metres in the building's own frame, u along the front, v towards the back; upper storeys are moved onto the ground floor's grid by align_blocks.py.
Lines:  H v u0 u1 | doors     wall along u          V u v0 v1 | doors     wall along v          door = centre, or centre/width, with "o" for an opening without a door
        P u,v u,v ...         curved or slanting wall        G u v w      gap in a P wall        C u v [w d]  column
        @A6                   block the next rooms are in    R u v kind name|number              S u0 v0 u1 v1 axis side [well]   staircase to the next floor
Seats:  X u v  this room's furniture is all listed here      K axis sign first step rows | u,u,u u,u  rows of chairs with desks (k: chairs only) facing +/- axis
        Y u v deg  three desks round a point      D u v w d n [deg]  table with n chairs a side      O u v n  round table      F kind u v deg [sx sz]      B u v w d  bookshelf
People's names on the drawings are left out."""
import math
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union

def octa(u0, v0, u1, v1, c, only="nw ne sw se"):          # rectangle with cut corners; n = low v
    k = lambda s: c if s in only.split() else 0
    p = [(u0 + k("nw"), v0), (u1 - k("ne"), v0), (u1, v0 + k("ne")), (u1, v1 - k("se")), (u1 - k("se"), v1), (u0 + k("sw"), v1), (u0, v1 - k("sw")), (u0, v0 + k("nw"))]
    return Polygon([q for i, q in enumerate(p) if q != p[i - 1]]).buffer(0)
def bays(side, at, a, b, w=1.75): return [box(s, min(a, b), s + w, max(a, b)) if side == "u" else box(min(a, b), s, max(a, b), s + w) for s in at]
SHELL = [
    # A row
    octa(-78.1, -41.7, -67.5, -27.8, 1.6), box(-78.7, -36.3, -78, -31.2), box(-67.8, -38.3, -52.2, -33), box(-67.8, -33.2, -61.1, -30), box(-61.4, -33.2, -57.2, -26.2), box(-57.6, -33.2, -54.8, -22.4), box(-55.2, -33.2, -52.2, -26.3),
    octa(-52.6, -40.5, -32, -27, 1.7, "nw ne"), *bays("u", [-49.1, -45.7, -42.2, -38.8], -40.6, -41.2), *bays("u", [-52.5, -49.1, -45.7, -42.2, -38.8, -35.4], -27.1, -26.3), box(-32.3, -39, -28.2, -27.6),
    octa(-28.5, -40.5, -3.9, -27, 1.7, "nw ne"), *bays("u", [-25, -21.5, -18, -14.6, -11.2], -40.6, -41.2), *bays("u", [-28.4, -25, -21.6, -18.1, -9.6], -27.1, -26.3),
    box(-4.3, -38.2, .8, -30.6), box(-4.3, -31, -1.4, -26.7), box(.4, -38.2, 7.8, -26.6), box(7.3, -38.2, 11, -29.2), box(-1.9, -32, .9, -21),
    octa(10.8, -40.4, 31.6, -27, 1.6, "nw ne"), *bays("u", [14.3, 17.7, 21.1, 24.5], -40.5, -41.2), *bays("u", [11, 14.4, 21.1, 24.6, 28], -27.1, -26.3), box(31.4, -38.9, 35.1, -27.8),
    octa(34.9, -40.5, 55.7, -27, 1.6, "nw ne"), *bays("u", [38.3, 41.8, 45.2, 48.6], -40.6, -41.2), *bays("u", [35, 38.3, 41.7, 45.2, 48.6, 52], -27.1, -26.3),
    box(55.4, -38.4, 69.9, -33), box(63, -33.4, 69.9, -29.5), box(59.5, -33.6, 63.4, -26.4), box(56.5, -33.2, 59.9, -20.8), box(55.4, -33.2, 57, -28.3), octa(69.6, -40.5, 80.5, -26.5, 1.6), box(80.3, -37.1, 81.1, -30.1),
    # B row
    octa(-63.7, -22.6, -49.9, -8.5, 1.6, "nw ne se"), octa(-63.7, -12, -52.6, -4.9, 1.6, "sw"), *bays("v", [-19.3, -15.8, -12.3], -63.5, -64.4), *bays("v", [-19.3, -15.8], -50.1, -49), box(-59.9, -5.2, -52.6, -1.4),
    octa(-63.9, -1.6, -52.6, 6, 1.6, "nw"), octa(-63.9, 1.7, -49.9, 15.9, 1.6, "ne sw se"), *bays("v", [3.6, 7, 10.5], -63.7, -64.5), *bays("v", [7, 10.7], -50.1, -49), box(-52.9, -3.8, -40, -1.2),
    octa(-40.3, -9.8, -29.7, 4.1, 1.6), octa(-26.7, -9.8, -12.5, 4.1, 1.6), box(-38, -9.8, -15, 1.2), *bays("u", [-36.8, -33.3, -29.9, -26.5, -23.1, -19.6], -9.7, -10.5), *bays("u", [-34.9, -21.2, -17.8], 4, 4.7), box(-12.8, -3.8, -1.4, -1.2),
    octa(-7.2, -21.2, 5.9, -7, 1.5), *bays("v", [-17.6, -14.2], -7, -7.9), *bays("v", [-17.6, -14.2], 5.7, 6.6), box(-1.9, -7.4, .9, 21.8), octa(-6.9, -1.6, -1.1, 2.2, .9, "sw"), octa(.5, -1.6, 5.9, 2.2, 1.4, "se"), box(.6, -3.8, 11.7, -1.2),
    octa(11.4, -10, 25.5, 3.9, 1.6), octa(28.5, -10, 42.6, 3.9, 1.6), box(13.5, -10, 40, .9), *bays("u", [15.1, 18.4, 21.8, 25.3, 28.7, 32.2, 35.7], -9.9, -10.7), *bays("u", [15.1, 18.4, 32.2, 35.6], 3.8, 4.5), box(42.3, -3.8, 54.8, -1.2),
    octa(51.4, -21.1, 65.3, -6.6, 1.6, "nw ne"), octa(54.4, -8, 65.3, -3.4, 1.6, "se"), *bays("v", [-17.5, -14, -10.6], 51.5, 50.7), *bays("v", [-17.5, -14, -10.6], 65.2, 66), box(54.5, -3.7, 61.1, -1.4),
    octa(54.4, -1.6, 65.3, 6, 1.6, "ne"), octa(51.4, 1.4, 65.3, 15.8, 1.6, "sw se"), *bays("v", [3.5, 6.9, 10.3], 51.5, 50.7), *bays("v", [3.5, 6.9, 10.3], 65.2, 66),
    # C row
    box(-60, 15.6, -54.6, 26.8), octa(-66.4, 19.2, -59.5, 24.6, 1.5, "nw sw"), box(-69, 26.1, -51.6, 36.3), octa(-80.4, 21.7, -68.5, 40.9, 1.7), *bays("v", [25, 28.7, 32.3, 35.9], -80.2, -81),
    octa(-52.1, 21.6, -32.8, 41, 1.7), *bays("u", [-49.1, -45.4, -41.6, -37.9], 21.7, 21), *bays("u", [-49.1, -45.4, -41.6, -37.9], 40.9, 41.6), box(-33.2, 29.4, -29.2, 36.3),
    octa(-29.6, 21.6, -10.6, 41, 1.7), *bays("u", [-26.7, -22.9, -19.1, -15.5], 21.7, 21), *bays("u", [-26.7, -22.9, -19.1, -15.5], 40.9, 41.6), box(-10.9, 26.1, -6.8, 36.4),
    octa(-7.1, 21.4, 8.3, 40.8, 1.7, "sw se"), box(-3.6, 17.8, .9, 21.8), box(8, 27.9, 11.7, 36.2),
    octa(11.3, 21.6, 30.2, 41, 1.7), *bays("u", [14.4, 18, 21.6, 25.3], 21.7, 21), *bays("u", [14.4, 18, 21.6, 25.2], 40.9, 41.6), box(29.9, 28.3, 34.5, 36.2),
    octa(34.1, 21.6, 53.2, 41, 1.7), *bays("u", [37.1, 40.8, 44.5, 48.2], 21.7, 21), *bays("u", [37.1, 40.8, 44.5, 48.2], 40.9, 41.6),
    box(52.9, 26, 70.3, 36), box(56, 15.6, 61.5, 26.4), octa(61, 19.3, 67, 24.8, 1.6, "ne se"), octa(69.9, 21.5, 81.5, 40.4, 1.7), box(81.2, 24.4, 82.1, 37.7)]

# the same on every floor: stair walls, lift shafts, links between the blocks
COMMON = """
V -61.25 -33.2 -26.3
V -57.45 -33.2 -26.3
H -33.2 -55 -52.4 | -53.7/1.1
H -29.6 -55 -52.4
V -55 -33.2 -26.4 | -28
V -32.05 -39 -34.95
V -28.45 -39 -34.95
V -32.05 -33.05 -27
V -28.45 -33.05 -27
H -30.4 -32 -28.45
H -30.8 -4.1 -1.65
V -1.65 -30.8 -26.7 | -29
V .6 -31.9 -26.5
V 7.5 -32.2 -26.5
V 2.7 -31.7 -28.6
V 5.55 -31.7 -28.6
H -31.7 2.7 5.55 | 4.12/1.1
H -28.6 2.7 5.55
H -31 17.9 21.2
V 17.9 -33.1 -26.8
V 21.2 -33.1 -26.8
V 31.5 -39 -35 | -36.9/.1
V 31.5 -33.1 -26.8
V 34.95 -40.5 -35
V 34.95 -33.1 -26.8
V 60.35 -38.4 -34.8
H -34.8 60.35 63.2 | 61.8/1.1
V 63.2 -38.4 -34.8
V 59.7 -33.3 -26.4
V 63.2 -33.4 -26.4
H -1.35 -7 -1.5
H -1.35 .65 6
V .65 -1.35 2.2 | 1.1
V .7 21.4 28.4
H 24.45 -66.4 -59.6
"""
COMMON = COMMON.replace("V 31.5 -39 -35 | -36.9/.1\n", "V 31.5 -39 -35\n")
F0 = """
@A1
V -67.75 -41.7 -29.8 | -36.3/1.5
H -34.9 -78 -67.8 | -69/1.1
R -73 -38 utility Service room|101
R -73 -31.2 utility Service room|
@A2
H -34.85 -67.75 -61.3 | -62/.9
V -61.3 -34.85 -33.2
R -64.5 -32.6 utility Service room|101
R -57 -36 entrance Entrance|
R -53.7 -34.3 lift Lift|
R -53.7 -28 utility Service room|
@A3
V -52.5 -40.5 -26.4 | -36.4 -34/1.4
H -34.95 -52.5 -32.05 | -49.5 -46.5 -44.9 -41.5 -33
V -48.85 -41.2 -34.95
V -45.5 -41.2 -34.95
V -42.1 -41.2 -34.95
V -38.6 -41.2 -34.95
R -50.7 -38 office Office|101
R -47.2 -37.6 office Faculty cabin|103
R -43.8 -37 office Faculty cabin|105
R -40.3 -37 office Faculty cabin|107
R -35 -37 lab Lab|109
H -33.05 -52.5 -35.2 | -49.6 -46.3 -42.9 -39.5
V -48.85 -33.05 -26.2
V -45.5 -33.05 -26.2
V -42.05 -33.05 -26.2
V -38.55 -33.05 -26.2
V -35.2 -33.05 -26.2 | -32.3
H -31.6 -35.2 -32.05 | -34.6
R -50.7 -30.5 office Faculty cabin|102
R -47.1 -30.5 lab Lab|104
R -43.8 -30.5 lab Lab|106
R -40.3 -30.5 lab Lab|108
R -37 -30 lab Lab|110
R -33.5 -29.4 office Faculty cabin|111
R -30.3 -36.5 room Seating Area|
H -34.95 -28.45 -4.1 | -27.6 -22.4 -19 -15.6 -12.2 -8.8 -5
V -24.95 -41.2 -34.95
V -21.5 -41.2 -34.95
V -18.1 -41.2 -34.95
V -14.65 -41.2 -34.95
V -11.2 -41.2 -34.95
V -7.8 -41.2 -34.95
R -26.4 -37 office Faculty cabin|113
R -23.2 -37 office Faculty cabin|114
R -19.8 -37 office Faculty cabin|115
R -16.4 -37 office Faculty cabin|116
R -12.9 -37 office Faculty cabin|118
R -9.5 -37 office Faculty cabin|119
R -6 -37 office Faculty cabin|120
H -31.5 -28.45 -24.9 | -27.7
V -24.9 -33.05 -26.2 | -32.3
H -33.05 -24.9 -14.7 | -15.5
V -14.7 -33.05 -26.2
R -26.7 -29.2 office Faculty cabin|112
R -19.5 -29.7 meeting Conference Room|117
H -31.7 -14.7 -4.1 | -8.5
V -11.2 -31.7 -26.2
V -7.55 -33.05 -31.7
H -33.05 -7.55 -4.1
R -8.2 -29.5 toilet Gents Toilet|
R -6 -32.4 utility Store room|
V -4.1 -39 -26.5 | -34/1.5 -32.4/.75
@A4
V 7.5 -38.2 -32.2 | -34.1
V 10.95 -40.4 -27
S .8 -31.75 7.35 -26.95 v -1 2.85
R -2.9 -28.6 utility Service room|
R 1.5 -35 entrance Entrance|
R 4.12 -30 lift Lift|
R 9.2 -34 utility Service room|104
@A5
V 28.2 -41.2 -34.9 | -36
H -34.9 28.2 31.5
H -37.8 28.2 31.5 | 30.6
R 29.9 -36.4 office Work Room|103
R 23 -34 library IIIT Library|
H -34.85 31.5 34.95 | 33.2/1.3
R 33.2 -36.6 utility AC Room|
S 31.75 -32.8 34.75 -28.15 v -1
V 50.2 -41.2 -36.9
H -36.9 50.2 52.1 | 51.1
V 52.1 -36.9 -33.4
H -33.4 52.1 55.6
V 48.8 -32.9 -31.4
H -31.4 48.8 55.6
V 55.6 -40.5 -26.5 | -32.35/1.2
R 53.6 -35.4 office Librarian|
R 50.6 -32.4 room Desk|
R 42 -34 library IIIT Library|
C 38.4 -35.1
C 41.8 -35.1
C 45.2 -35.1
C 48.6 -35.1
C 38.4 -33
C 41.8 -33
C 45.2 -33
@A6
S 59.9 -32.95 63 -26.85 v -1
R 58 -35.6 entrance Entrance|
R 61.8 -36.4 lift Lift|
H -35.55 63.2 66.5
V 66.5 -35.55 -33.4 | -34.5/1.5
H -33.4 63.2 69.8 | 64.4
V 69.8 -40.5 -35.4
V 69.8 -33.5 -26.5
R 66.5 -31.7 toilet Gents Toilet|
V 56.75 -31.3 -28.4 | -29.9
H -31.3 55.6 56.75
R 56.2 -29.9 utility Storage|
@A7
R 75.3 -33.5 lab Student Workspace|
@B6
H -20.95 56.4 60 | 57.65/1.7
V 56.7 -21 -17.35
H -17.35 51.5 56.7 | 53
R 54.2 -19 meeting Discussion Area|
V 58.6 -21 -15.9 | -18.6
H -15.9 58.6 66
R 61.3 -17.2 toilet Ladies Toilet|
R 58 -10.5 lab Student Workspace|
H -6.95 51.5 56.8 | 55.8
V 56.8 -6.95 -3.5
V 54.6 -6.95 -3.5
R 55.7 -5.2 utility Service room|2
H -3.5 54.4 64 | 57.75/1.7
H -1.5 54.4 64 | 57.75/1.7
V 56.8 -1.5 1.65 | .5
V 58.65 -1.5 1.65 | .5
V 63 -1.5 1.65 | .7
H 1.65 51.4 56.8
H 1.65 58.65 65.3
R 55.6 0 utility Service room|1
R 60.8 0 utility Service room|
R 63.9 .6 utility Service room|
H 4.25 51.6 54.1
H 6.9 51.6 54.1
H 9.35 51.6 54.1
H 11.85 51.5 56.7 | 54.4
V 56.7 11.85 15.6 | 13.9
R 54 13.6 meeting Discussion Area|
R 58 7 lab Student Workspace|
H 15.6 55.8 61.7 | 57.9/1.8
C 59 -13.9
C 59 -10.5
C 56.6 -13.9
C 56.6 -10.5
C 56.6 5
C 59 5
C 56.6 8.5
C 59 8.5
C 59 11.9
@B2
V -57.65 -22.6 -4.95 | -21.9 -15 -9.6 -6
V -55.15 -22.6 1.75 | -21.9 -14.9 -11.4 -9.6 -4.6 -2.4
H -22.5 -57.7 -54.8 | -56.4/2.2o
H -16.6 -63.7 -57.65 | -58.7
H -13.35 -63.7 -57.65 | -58.7
R -60.6 -19.6 lab Workstations|101
R -60.8 -15 lab Common Work Area|101/A
R -60.8 -11 lab Workstations|101/B
H -8.6 -61.4 -57.65
V -61.4 -8.6 -4.9
R -59.5 -7 office Manager Cabin|105
R -62.5 -7.2 utility Store|
H -15.45 -55.15 -49
H -12.05 -55.15 -49
H -10.45 -55.15 -49.8
H -8.6 -55.15 -51
R -52.6 -18.5 utility Service room|102
R -52.6 -13.8 office Tech Support Room|102/A
R -52.6 -11.2 utility Store Room|102/B
R -53.4 -9.6 utility Service room|103
H -3.75 -55.15 -52.6
V -52.75 -8.6 1.75
R -54 -6.3 office Office|106
R -54 -1.2 classroom EERC Lecture Room|104
H 1.75 -55.15 -50
H -5 -62.5 -57.65
H -1.5 -62.5 -57.65
V -57.65 -1.5 15.8 | 1 4.2 14.7
V -55.15 1.75 15.8 | 14.7
H 1.7 -64 -57.65
H 5.1 -64.5 -57.65
R -60.7 .2 office Faculty cabin|107
R -60.7 3.4 office Faculty cabin|108
R -60.7 10 lab PhD Lab|109
R -52.6 8.5 lab M.Tech. CASE Lab|110
H 15.7 -60 -54.6 | -56.4/2.3o
R -58.6 17.5 entrance Reception|
@B3
V -40.15 -3.8 -1.2 | -2.45
R -46.5 -2.5 utility Store room|111
V -36.65 -9.8 4 | -2.2 .3
H -.65 -40.2 -36.65
R -38.4 -4.5 lab Electronics Lab|103
R -38.4 1.7 lab 3D Printing Lab|102
H -4.1 -36.65 -19.4 | -32.4 -29 -25.5 -22.1
V -29.7 -10.4 -4.1
V -26.35 -10.4 -4.1
V -22.9 -10.4 -4.1
V -19.4 -10.4 -4.1
R -33 -6.9 meeting Meeting Room|
R -28 -6.5 meeting Meeting Room|
R -24.6 -6.5 meeting Meeting Room|
R -21.2 -6.5 meeting Meeting Room|
H -7.05 -17.6 -12.5
R -15.5 -8.3 office Cabin|101
R -16 -5 room TTO Outreach|
V -26.3 -1.3 1.2 | 0/1.1
R -31.7 1 lab Workshop|
H .95 -25.8 -14.6 | -23.7o -20.4o -18.2o -15.5o
V -22.9 .95 4
V -19.5 .95 4
V -17.2 .95 4
V -14.6 -.3 4 | .4
H -.3 -14.6 -12.5
R -24.3 2.4 office Cubicle|1
R -21.2 2.4 office Cubicle|2
R -18.4 2.4 office Cubicle|3
R -15.9 2.4 office Cubicle|4
R -13.6 1 utility Store|
V -12.65 -3.8 -1.2 | -2.45/1.5
C -33.2 -1.2
C -29.8 -1.2
C -22.9 -1.2
C -19.5 -1.2
C -16 -1.2
C -16 -3.9
@B4
V -1.85 -21.1 -7 | -20 -15 -13 -8.1
V .8 -21.1 -7 | -20 -15 -13 -8.1
H -13.95 -7.8 -1.85
H -13.95 .8 6.5
H -21 -1.95 .95 | -.5/2.2o
R -4.5 -17.3 lab Numerical Algorithms Lab|101
R -4.5 -10.6 lab Anasaraka Lab|103
R 3.3 -17.3 lab Anasaraka Lab|102
R 3.3 -10.6 lab Anasaraka Lab|104
S -6.1 -1.1 -1.7 1.85 u 1
R 3 .8 toilet Ladies Toilet|
@B5
V 11.55 -3.8 -1.2 | -2.45/1.5
H -4 11.5 25.4 | 13.3
V 22 -10 -4 | -7.58 -4.6/.8
H -6.95 22 25.4
V 25.4 -10 -4
R 16.5 -6.8 lab Cognitive Science Lab|102 A
R 23.7 -8.4 lab Lab 1|101 B
R 23.7 -5.6 lab Lab 2|101 C
H -1.1 11.5 25.4 | 13.3 15.8 19.2 22.6
V 15 -1.1 4.2
V 18.45 -1.1 4.2
V 21.85 -1.1 4.2
R 13.2 1.2 office Faculty cabin|101 A
R 16.7 1.2 lab Lab|102 B
R 20.2 1.2 lab Lab|102 C
R 23.5 .7 lab Lab|102 D
V 25.4 -4 -1.1 | -2.5/1.4
V 28.85 -3.7 -1.3 | -2.5/1.3
H -1.35 25.4 42.6 | 26.9/1.1 30.1 33.5 36.8
V 28.85 -1.35 4
R 27 0 food Pantry|
V 32.3 -1.35 4
R 30.5 1.3 room Room|103
R 37.6 1.3 meeting Video Conference|104
H -3.6 25.4 42.6 | 29.8 36.7 39.9
V 37.35 -10.6 -3.6
V 35.6 -10.6 -7.5
H -7.5 35.6 37.35 | 36.4/.8
H -6.1 39 42.6 | 40.5
V 39 -6.1 -3.6 | -5.2/.8
R 31.5 -6.6 lab Biometrics Lab|105
R 36.5 -9 utility Service room|
R 38.2 -7 room Room|106
R 40.8 -4.9 office Cabin|107
V 42.45 -3.8 -1.2 | -2.45/1.5
@C1
V -68.85 21.6 41 | 33.9/1.1
V -76.7 21.6 26.3 | 23.3
H 26.3 -80.4 -76.7
H 35.9 -80.4 -68.85 | -79.1 -70
R -78.4 24.3 office Cabin|103
R -74.5 30 lab EERC Center|
R -75 38.3 classroom Classroom|
@C2
S -65.1 19.7 -59.95 24.1 u 1
H 26.35 -69 -58.2
H 31.35 -68.85 -58.2 | -59.7/2
V -58.2 26.35 36.3 | 33.6/1.3
R -64 29 lab Material Testing Lab|102
R -63.5 33.6 room Lab Foyer|101
R -56.4 30 entrance Entrance|
V -54.75 26.8 36.3 | 32.08/1.2
H 26.7 -54.8 -51.6
H 31.4 -54.75 -51.9 | -53.9
H 32.75 -54.75 -51.9 | -53.4
R -53.2 29 toilet Gents Toilet|
R -53.2 34.6 room Room|
@C3
V -51.75 21.6 31.4
V -51.95 32.65 41
H 31.35 -51.75 -29.3 | -50.4 -46 -40.7 -32.5
V -49.05 21 31.35
R -50.4 27 toilet Ladies Toilet|
V -45.4 21 31.35 | 24.2
H 25 -49.05 -45.4 | -46.8
R -47.2 23.2 room Room|
R -47.2 28.4 room Room|
V -41.5 21 31.35 | 24.2o 27.4o 29.4
H 25 -45.4 -41.5
H 28.05 -45.4 -41.5
R -43.4 23.3 meeting Room|1
R -43.4 26.5 office Room|2
R -43.4 29.6 office Room|3
R -37.5 26.6 lab Prof. C.R. Rao Centre|
H 32.65 -51.95 -29.5 | -51 -42.3 -38.42 -33.9 -30.3
V -41.5 32.65 41.6
V -37.8 32.65 36.1
H 36.1 -37.8 -33
V -33 32.65 36.3
R -46.6 37 lab Marut Drones Centre|
R -37.4 38.4 lab Marut Drones Centre|
R -35.4 34.4 utility Store room|
R -31.2 34.4 utility AHU Room|
V -33 21.6 31.35
V -29.5 21.6 31.35
R -31.2 30.3 utility Service room|
H 30.85 -29.5 -24.65 | -28.7
V -23.45 27 33.5 | 32.4/1.1
H 27 -29.5 -21 | -24
V -24.65 27 30.85
V -21 21 30.95
H 30.95 -21 -10.7 | -11.6
R -27.2 28.9 office Room|
R -25.5 24.4 lab Inception R&D|
R -16 26.5 lab Marut Drones Centre|
V -29.5 32.65 41
H 33.45 -29.5 -18.2 | -25.3
V -26.65 33.45 38 | 35.9
H 36.55 -29.5 -26.65
H 38.05 -26.65 -23.1 | -25.9 -23.9
V -25.1 38.05 41.6
V -23.1 33.45 41.6 | 35.4
V -18.2 33.45 41.6
R -28.1 35 office Room|
R -27.6 38.6 office Room|
R -24.1 39.5 utility Packing Room|
R -20.6 37 lab Workstations|
H 38.1 -18.2 -13.55 | -16.7/1.2o
V -13.55 33.45 41.6 | 35.6 38.68
H 37.05 -13.55 -10.6
H 33.45 -13.55 -6.95 | -9.9
R -15.8 35.8 meeting Meeting Area|
R -15.9 39.6 room Room|
R -12 35.3 office Room|
R -12 39 office Room|
V -10.75 21.6 31.1
V -10.75 33.45 41
R -8.8 35 office Office|
H 31.1 -10.75 -6.95 | -8.9/1.1
R -8.9 29 lift Lift|
V -6.95 26 41 | 32.25/1.7
@C4
S .95 22 7.85 28.4 v 1 2.3
H 32.1 .7 8.2
R -4 25 room Seating Area|
R -3.6 38 room Desk|
R 1 36 entrance Entrance|
V 8.15 27.9 36.2 | 33/1.2
@C5
P 8.2,31 11.6,31.7 14.1,32.4
P 8.2,35 11.6,34 14.1,33.6
V 11.6 27.8 31.6 | 30.4
R 9.9 29.4 room Visitors|
R 9.9 35.2 room Desk|
H 28.2 11.4 15.4
V 15.4 28.2 30.2
R 13.3 29.9 meeting Discussion Room|102
P 14.1,32.4 14,31.4 14.6,30.1 15.4,29.2 16.3,28.7 17.2,28.5 18.4,28.6 19.4,29.3 20.2,30.5 20.6,31.6
G 14.3 30.6 .95
P 20.6,33.2 20.3,34.7 19.6,36.1 18.6,37 17.2,37.4 15.8,36.9 14.8,35.9 14.2,34.6 14.1,33.6
G 20 35.4 1
G 17.2 37.4 1
R 17.3 32.9 entrance Reception|
V 20.1 21.6 26.5
P 20.1,26.5 21.4,27.5 23.4,30 25.4,31.2 28,31.7 30.2,31.7
G 27.5 31.6 1
R 25.3 26.5 meeting Conference Room|106
P 17.3,28.4 17.2,26.6 17.7,25.7 18.6,25.3 20.1,25.3
G 17.25 27.4 .95
R 18.6 26.9 meeting Discussion Room|104
P 11.4,28.2 14.4,28 15.4,28.2
G 14.5 28.1 .95
R 14.5 24.6 lab Staff Workstations|
P 20.6,33.2 23,32.5 25.6,33 28,33.7 30.2,34
G 22.6 32.6 1.1
R 23.2 36.6 food Lunch Area|118
V 26.75 33.4 41 | 34.9 37.3 39.7
H 35.95 26.75 30.2
H 38.6 26.75 30.2
R 28.4 35 toilet Ladies Toilet|
R 28.4 37.2 toilet Gents Toilet|
R 28.2 39.5 utility Store Room|
V 18.1 37.2 41.6
R 15.2 39 library Library|119
P 11.4,36.9 14,36.9 15,36.2
G 13.2 36.9 .95
R 12.9 35.5 meeting Discussion Room|120
V 30.15 28.3 36.2 | 32.8/1.7
V 34.3 28.3 36.2 | 32.8/1.7
H 31.6 30.15 34.3 | 31.3
H 34.1 30.15 34.3 | 33.2
R 32.2 30 toilet Gents Toilet|
R 32.2 35.1 toilet Ladies Toilet|
P 34.3,31 36.2,31.2 37.6,30.9 39.1,31.3 40.4,30.6 41.6,30.3 42.8,30.2 44,30.3 45.2,30.6 46.4,31.1
G 37.6 30.9 1
G 43.6 30.3 .95
V 39.1 31.3 34.2
V 46.4 31.1 34.4
P 39.1,34.2 40.3,34.8 41.6,35.2 42.8,35.3 44,35.2 45.2,34.9 46.4,34.4
G 42.7 35.3 .95
R 42.7 33 office CEO Cabin|108
R 40.5 26 lab Internal Staff|107
V 46.55 21 29.7 | 28.6
V 47.85 21 34.3 | 26.9 30.6 32.2
H 27.85 47.85 53
H 31.4 47.85 53
H 34.3 47.85 50.2
R 50.4 24.8 office Chairman Cabin|109
R 50.4 29.5 meeting Discussion Room|111
R 50.4 32.8 office Visiting Professor|112
P 34.3,34.5 36.4,34.9 38,34.5
V 38.3 34.5 37.25 | 36
H 37.25 34.2 39.8 | 39.1
V 39.8 37.25 41
P 39.8,37.25 40.3,36.5 42.7,36.8 45.4,36.5
G 42.7 36.8 .95
V 45.4 36.5 41.6
R 36.3 36.2 utility Service room|117
R 36.8 39 utility Service room|116
R 42.6 38.8 lab Workstations|115
P 50.2,34.3 49.8,36.2 48.6,37.6 47,38.2 45.4,38.3
G 49.6 36.3 1
G 46.6 38.2 .95
V 48.9 37.4 41.6
R 47.2 39.6 meeting Discussion Room|114
R 51 38 food Dining|113
V 52.95 25 41 | 26.95 30.4
@C6
H 31.1 53 56.35
V 56.35 26.2 31.1
R 54.7 29 room Ante Room|110
H 33.35 53 55.95
V 55.95 33.35 36 | 34.6
R 54.4 34.7 atm ATM|
R 57.8 33.2 entrance Entrance|
V 58.95 26.2 31.05 | 27.3
H 26.25 58.95 61.6
H 31.05 58.95 70 | 65.6 67.5/.8 69.2/.8
V 62.35 26.2 31.05
V 66.7 26.2 31.05
V 68.35 26.2 31.05
R 60.6 28.6 office Easy Commute|101
R 64.5 28.4 office Easy Commute|102
R 67.5 29 toilet Ladies Toilet|
R 69.2 29 toilet Gents Toilet|
S 61.3 19.65 65.8 24.45 u -1
V 70.1 25 36.1 | 32.8/1.7
@C7
V 71.8 21.5 26 | 24.5
H 26 70 71.8
V 75.1 21.5 25.4
V 78.1 21.5 25.4
H 25.4 75.1 78.1 | 75.9
H 33.75 70 81.5 | 75.4/1.2
R 76.6 23.5 office Manager Cabin|
R 74.5 29.8 room Bank Hall|
R 75.5 37 utility Store room|
"""
F1 = """
@A1
V -67.75 -41.7 -29.8 | -35.6/1.4
V -74.9 -41.5 -38
V -71 -41.5 -38
H -31.45 -78 -67.75 | -74.9 -71.75 -70.4
V -74.3 -31.45 -27.8
V -71.1 -31.45 -27.8
R -73 -35.5 lab LSI Research Lab|
R -73 -39.7 lab PhD Workstations|
R -76 -29.8 office Faculty cabin|
R -72.7 -29.8 office Faculty cabin|
R -69.6 -29.8 office Faculty cabin|
@A2
V -61.5 -38.3 -33.2 | -34.3
H -33.2 -67.75 -61.25 | -66.1 -64.2
V -65.2 -33.2 -30
R -64 -35 room Seating Area|201
R -66.4 -31.6 office Faculty cabin|
R -63.2 -31.6 meeting Meeting Room|
R -57 -36 room Lobby|
S -61 -32.4 -57.65 -26.65 v -1
R -53.7 -34.3 lift Lift|
R -53.7 -28 utility Store|
@A3
V -52.5 -40.5 -26.4 | -34/1.5o
H -37.35 -52.5 -45.7 | -46.4 -49.7
V -45.7 -41.2 -36.75
V -48.9 -37.35 -34.95
H -34.95 -52.5 -32.05 | -51.6 -43.8 -34.8
H -36.75 -45.7 -35.65 | -42.9 -39.6 -38.3
V -42.4 -41.2 -36.75
V -39 -41.2 -36.75
V -35.65 -41.2 -34.95
V -37.5 -36.75 -34.95 | -35.8
R -49 -39 office Office|204
R -50.7 -36.2 meeting Discussion Room|201
R -47.3 -36.2 office Admin|
R -44 -38.6 office Faculty cabin|205
R -40.7 -38.6 office Faculty cabin|206
R -37.3 -38.6 office Faculty cabin|207
R -36.5 -35.8 utility Xerox|208
R -34 -37.5 meeting Conference Room|209
H -34.95 -32.05 -28.45 | -30.2
H -33.1 -52.5 -28.45 | -50 -44 -40.6 -32.8 -30.3
V -47.4 -33.1 -26.2
V -37.2 -33.1 -26.2
R -50 -30 lab Lab|202
R -42.4 -30.2 lab Workstations|203
R -34.6 -30 meeting Meeting Room|210
R -30.2 -36.6 utility Service room|212
R -30.2 -31.8 utility Service room|211
H -37.25 -28.45 -24.95 | -25.6
V -24.95 -41.2 -36.75
H -36.75 -24.95 -14.65 | -22.2 -18.9 -17.5
V -21.55 -41.2 -36.75
V -18.2 -41.2 -36.75
V -14.65 -41.2 -34.95
H -34.95 -28.45 -4.1 | -19.8 -11.8 -7.5
R -26.7 -38.6 office Faculty cabin|214
R -26.8 -36.1 office Admin|
R -23.3 -38.6 office Faculty cabin|215
R -19.9 -38.6 office Faculty cabin|216
R -16.4 -38.6 office Faculty cabin|217
R -9.5 -37.5 lab Workstations|220
H -33.1 -28.45 -11.2 | -25.7 -19.7 -17.2 -12
V -23.2 -33.1 -26.2
V -14.65 -33.1 -26.2
H -31.3 -14.65 -11.2
V -11.2 -33.1 -26.2
R -25.8 -30 lab Workstations|213
R -18.9 -30 lab Workstations|218
R -12.9 -32.2 food Pantry|219
V -9.5 -33.1 -30.9
H -33.1 -9.5 -4.1 | -8.6
H -30.9 -11.2 -4.1 | -10.35
R -7.6 -32 utility Store room|221
R -7.6 -28.9 toilet Gents Toilet|
V -4.1 -39 -26.5 | -34/1.5o
@A4
V 7.5 -38.2 -32.2 | -34/1.1o
V 10.95 -40.4 -27 | -34/1.5o
S .8 -31.75 7.35 -26.95 v -1 2.85
R 1.5 -35 room Lobby|
R 4.12 -30 lift Lift|
R 9.2 -32.6 room Seating Area|
R -2.9 -28.6 utility Store|
@A5
H -36 10.95 13.4 | 12.9/.8
V 13.4 -41.2 -35.1
H -35.1 13.4 14.5
V 14.5 -35.1 -33.2 | -34.15/1.1
H -33.2 10.95 17.9 | 12
R 12.4 -37.8 utility Service room|204
R 14.4 -30 library Reading Room|203
R 23.5 -34.2 library Library|202
V 31.5 -35 -33.1 | -34/1.5
H -34.85 31.5 34.95 | 33.2
R 33.2 -36.6 utility AHU Room|202
V 45.3 -41.2 -26.2 | -34/1.6
V 55.6 -40.5 -26.5 | -34/1.5
R 40 -34 library Reading Room|
R 50.6 -34 library Reading Room|201
C 48.6 -35.1
C 52 -35.1
C 48.6 -33
C 52 -33
@A6
S 59.9 -32.95 63 -26.85 v -1
H -35.05 55.6 60.35 | 59.4
R 57.9 -36.6 utility Xerox Room|
R 58 -33.8 room Lobby|
R 61.8 -36.4 lift Lift|
H -33.35 63.2 69.8 | 64.1 69
V 66.5 -33.35 -29.5
R 64.8 -31.6 toilet Ladies Toilet|
R 68.2 -31.6 toilet Gents Toilet|
V 69.8 -40.5 -26.5 | -34.2/1.5
@A7
R 75.2 -28.6 classroom Classroom CR-1|201
@B6
H -20.95 56.4 60 | 57.65/1.7
V 56.7 -21 -15.8
H -17.35 51.5 56.7 | 55.4/1.2
R 54.2 -19 meeting Discussion Area|
R 58 -11 lab Student Workspace|
H -6.95 51.5 56.8 | 56
V 56.8 -6.95 -3.5
V 54.6 -6.95 -3.5
H -6.95 58.65 65.3
V 58.65 -6.95 -3.5 | -6.1
V 63 -6.95 -3.5 | -6.1
R 55.7 -5.2 utility Store Room|
R 60.8 -5.2 utility Service room|
R 63.9 -5.4 utility Service room|
H -3.5 54.4 64 | 57.75/1.7
H -1.5 58.65 64
V 58.65 -1.5 1.65 | -.7
V 63 -1.5 1.65 | -.5
H 1.65 51.4 65.3 | 57.75/1.7
R 60.8 .2 utility Store|
R 63.9 .6 utility Store|
R 58 8 classroom Teaching Lab|
H 15.6 55.8 61.7 | 57.9/1.8
C 59 -13.9
C 59 -10.5
C 56.6 -10.5
C 56.6 5
C 59 5
C 56.6 8.7
C 59 8.7
C 56.6 12.2
C 59 12.2
@B2
V -57.65 -22.6 -4.95 | -17 -6.3
V -55.15 -22.6 -3.75 | -13.6 -9.6
H -22.5 -57.7 -54.8 | -56.4/2.2o
V -60.45 -22.6 -18
H -18 -60.45 -57.65 | -59.4
H -15.8 -64.4 -57.65
R -59 -20.3 office Cabin|201-A
R -61.7 -17 lab Power Research Center|201
R -60.8 -11 lab CITE Lab|204
H -12.4 -55.15 -49 | -54.2
H -8.6 -55.15 -51 | -54.4
H -3.75 -55.15 -52.6
R -52.6 -17 lab Building Control Lab|202
R -52.8 -10.8 office Faculty cabin|203
R -54 -6.3 room Room|
H -5 -62.5 -57.65
H -1.5 -62.5 -57.65
V -57.65 -5 -1.5 | -3.3
R -58.7 -3.3 utility Store|
H -1.35 -55.15 -52.6
V -57.65 -1.5 15.8 | 3.2 7.6 14.6
V -55.15 -1.35 15.8 | 2.7 14.8
H 4 -64.5 -57.65
H 7.3 -64.5 -60.2
H 10.85 -64.5 -57.65
V -60.2 4 13.8 | 6.5 8.2 12.9
H 13.8 -64 -57.65 | -58.5
V -60.2 13.8 15.8 | 14.8
R -60.8 1.4 lab Building Controls Lab|205
R -62.1 5.6 lab Test Room 2|
R -62.1 9 lab Test Room 1|
R -59 7.5 lab FDD Lab|205
R -62 12.3 meeting Discussion Room|
R -59 12.3 room Room|
R -61.9 14.8 toilet Toilet|
R -59 14.7 food Pantry|208
H 5.55 -55.15 -49.8 | -54
R -52.6 3.6 office Faculty cabin|206
R -52.6 10 lab Building Simulation Lab|207
H 15.7 -60 -54.6 | -56.4/2.3o
@B3
V -40.15 -3.8 -1.2 | -2.45/1.6
V -38.1 -9.8 -3.45
H -3.45 -40.2 -34.65 | -38.75/.8
V -34.65 -9.8 -3.45 | -7 -4.4
H -6.4 -38.1 -34.65
R -39.1 -6.4 utility Service room|
R -36.4 -8 office Cabin|7
R -36.4 -4.9 office Cabin|6
H -1.35 -40.2 -33.2 | -39.4 -33.9
V -33.2 -1.35 4.1
H .5 -33.2 -29.8 | -32.5
R -36.6 .1 meeting Conference Room|
R -31.7 2 office Cabin|5
H .5 -26.6 -22.9 | -23.5
V -22.9 .5 4.1
R -24.6 1.8 office Cabin|4
V -16.2 .5 4.1
H .5 -16.2 -12.5 | -15.6
R -14.6 1.8 office Cabin|3
V -16.2 -9.8 -3.45 | -6.9 -5.4
H -6.15 -16.2 -12.5
H -3.45 -16.2 -12.5
R -14.4 -8 office Cabin|1
R -14.4 -4.8 office Cabin|2
R -24 -3 lab I-HUB Data|
V -12.65 -3.8 -1.2 | -2.45/1.6
C -29.8 -3.6
C -26.4 -3.6
C -23 -3.6
C -19.5 -3.6
C -29.8 -1.2
C -26.4 -1.2
C -23 -1.2
C -19.5 -1.2
@B4
V -1.85 -21.1 -7 | -20.2 -16 -11.5 -8
V .8 -21.1 -7 | -20.2 -7.9
H -17.55 -7.8 -1.85
H -12.6 -7.8 -1.85
V -3.8 -12.6 -10.55
H -10.55 -3.8 -1.85
H -12.6 .8 6.5
H -21 -1.95 .95 | -.5/2.2o
R -4.5 -19 room Room|201
R -4.5 -15 lab Applied Lab|202
R -2.8 -11.6 utility Store|204
R -5 -9.2 office Office|205
R 3.3 -17 lab Applied Lab for CVIT|206
R 3.3 -10 lab Lab|207
S -6.1 -1.1 -1.7 1.85 u 1
R 3 .8 toilet Gents Toilet|
@B5
H -3.65 11.5 42.6 | 13.2 28 29.3 32.8 41.7
V 14 -10 -3.65 | -5
V 22 -10.6 -3.65 | -4.5
V 25.4 -10 -3.65
V 28.7 -10.6 -3.65
V 32.3 -10.6 -3.65
V 35.6 -10.6 -3.65
R 18 -6.8 meeting SERC Video Conference|202
R 23.7 -7 classroom Stage|
R 27 -6 room Seating Area|204
R 30.4 -6.4 office Faculty cabin|206-A
R 34 -6.4 office Faculty cabin|206-B
R 39 -6.4 lab Workstations|206-C
H -1.35 11.5 42.6 | 12.9 24.8 29.4 32.8 36.2 41.7
V 15 -1.35 4.2
R 13.2 1.2 meeting Conference Room|201
R 20 1.2 lab PhD Lab|203
V 32.1 -1.35 4.2
V 35.45 -1.35 4.2
V 38.9 -1.35 4.2
R 30.6 1.4 office Office|205-A
R 33.8 1.2 office Faculty cabin|205-B
R 37.2 1.2 office Faculty cabin|205-C
R 40.6 1 office Office|207
@C1
V -68.85 21.6 41 | 33.9/1.1
R -74.5 39 classroom Classroom|
@C2
S -65.1 19.7 -59.95 24.1 u 1
H 26.35 -69 -58.2
H 31.35 -68.85 -58.2 | -65.8 -63.2 -59.4
V -65 26.35 31.35
V -61.65 26.35 31.35
V -58.2 26.35 31.35 | 27.3
R -66.9 29 toilet Ladies Toilet|
R -63.3 29 toilet Gents Toilet|
R -60 29 lab Advanced Lighting Lab|201
R -62 33.8 room Corridor|
V -54.75 26.8 36.3 | 32.6/1.4
H 26.7 -54.8 -51.6
H 31.4 -54.75 -51.9 | -53.9
R -53.2 29 toilet Gents Toilet|214
R -53.2 34.2 room Seating Area|
@C3
V -51.75 21.6 31.2
V -51.95 32.95 41
H 31.2 -51.75 -29.5 | -49.8 -44.6 -36.8 -32.3
V -49.05 21 31.2
V -41.45 21 31.2
R -50.4 27 toilet Ladies Toilet|213
R -45.2 26.4 lab Workstations|211
R -37.2 26.4 lab Workstations|208
H 32.95 -51.95 -29.5 | -48.3 -42.3 -36.9 -33.9 -30
V -45.4 32.95 41.6
V -39.1 32.95 41.6
V -36.2 32.95 35.65
H 35.65 -36.2 -33
V -33 32.95 36.3
R -48.6 37 lab Workstations|212
R -42.2 37 lab Workstations|210
R -36.6 38 lab Workstations|209
R -34.6 34.3 utility Service room|207
R -31.2 34.6 utility AHU Room|205
V -33 21.6 31.2
V -29.5 21.6 31.2
R -31.2 30.3 utility AHU Room|206
H 31.2 -29.5 -10.75 | -25.4 -22 -16.9 -15.1
V -24.75 21 31.2
V -20.1 21 31.2
V -16 21 31.2
R -27.2 26 lab Workstations|204
R -22.4 26 lab Workstations|
R -18 26 lab Workstations|202-B
R -13.2 26 lab Workstations|202-A
H 32.95 -29.5 -10.75 | -25.4 -13
V -29.5 32.95 41
V -21.1 32.95 41.6 | 36 37.6
H 36.8 -21.1 -17.3
V -17.3 32.95 41.6
R -25.4 37 lab Workstations|203
R -19.2 35 office Cabin|
R -19.2 38.8 office Cabin|
R -14 37 lab Workstations|201
V -10.75 21.6 31.2
V -10.75 32.95 41
V -9.1 26.1 31.2
H 31.2 -10.75 -6.95 | -9.9/1.05
R -9.9 29 lift Lift|
H 32.95 -10.75 -6.95 | -7.9
R -8.8 34.8 meeting Meeting Room|
V -6.95 26 41 | 32.1/1.5
@C4
S .95 22 7.85 28.4 v 1 2.3
H 26.6 -7 -4.3
H 31.2 -7 -4.3
H 32.2 .7 8.2
R -2.9 24.4 food Pantry|
R -5.3 29 food Cafe|
R 1.6 36.5 room Seating Area|
V 8.15 27.9 36.2 | 33.08/1.5
@C5
V 11.55 27.8 36.2 | 32.6/1.9o
P 11.5,27.6 13.4,27.4 14.8,27.9 15.9,29.1 16.3,31 14.6,31.4 12.9,32 11.5,31.3
G 13.4 31.8 .95
R 13.5 29.3 meeting Discussion Room|201
P 11.5,34.3 13.5,34 15,33.4 16.2,33 18.5,33.1 20.8,33.4
G 15.6 33.2 1
P 11.5,35.9 13.2,36.8 14.6,38.4 15.1,41
G 13.2 36.8 .95
R 18 37 lab Lab 1|202
R 13 39 office Cabin|
P 26.6,31.5 25.8,30.2 24.5,29.6 23,29.7 21.6,30.6 20.8,32.2 21,34 22.1,35.2 23.6,35.6 25,35.3 26.2,34.3 26.7,33.3
R 23.6 32.6 meeting Discussion Pod|
P 27.6,33.3 29.4,33 30.2,33.4
P 26.7,33.3 27.6,33.3
G 27.1 33.3 .9
V 23.6 35.6 41.6 | 39.6
H 38.65 23.6 30.2
V 27.2 38.65 41 | 39.6
R 27.3 36.4 utility Service room|
R 25.3 39.6 utility Store|
R 21 26 food Cafe|
V 30.15 28.3 36.2 | 32.3/1.8o
V 34.3 28.3 36.2 | 32.3/1.8o
H 29.7 30.15 34.3 | 32.2
H 34.35 30.15 34.3 | 33.2
R 32.2 35.2 utility Store|207
R 32.2 31.7 room Corridor|
P 34.3,27.6 36.6,27.6 38.2,27.8 39.6,28.4 40.7,29.1
V 40.7 29.1 31.7
P 36.6,27.6 36.6,31.2 38.2,31.5 40.7,31.7
G 37.8 31.4 .95
R 38.6 29.7 room Counter|208
P 40.7,31.7 42,30.9 43.2,30 44.5,29.8 45.9,30.4 47.1,31.7 47.9,31.8 50.6,32.3 53,32.4
G 44.3 29.8 1
R 41 24.6 food Dining Hall|211
P 47.9,31.8 50.4,26.4 53,26.4
G 49.4 32 .95
V 50.65 28.6 32.4
H 28.6 50.65 53
G 51.9 32.35 .95
R 49.4 30.6 toilet Ladies Toilet|
R 51.9 30.6 toilet Gents Toilet|
P 34.3,34 36.6,33.1 39,33.7 41.4,34.4 42.9,35.6 43.9,35.8 45.2,35.4 46.8,34.3 48.6,33.9 51,34.3 53,34.5
G 42.7 35.4 .95
G 45.3 35.3 .95
V 43.9 35.8 41.6
R 39 37.6 meeting Meeting Room|209
R 48.8 37.6 meeting Board Room|210
V 52.95 21.6 41 | 33.4/1.2
@C6
V 55.95 26 32.4
H 32.4 53 55.95 | 54.4
R 54.4 29.4 utility Store|
H 26.25 58.95 61.6
V 58.95 26.2 31.05
H 31.05 58.95 70 | 63.8 65.6
V 64.65 26.2 31.05
R 61.8 28.8 toilet Gents Toilet|
R 67.2 28.8 toilet Ladies Toilet|
S 61.3 19.65 65.8 24.45 u -1
R 61.5 33.5 room Corridor|
V 70.1 21.5 41 | 31.9/1.4 35/1.4
@C7
R 71.2 33.5 classroom Teaching Lab|
"""
F2 = """
@A1
V -67.75 -41.7 -29.8 | -34.4/1.1
H -32.8 -78.7 -67.75 | -68.8
R -73 -37 lab CCNSB Wet Lab|
R -73 -30.5 lab CCNSB Dry Lab|
@A2
V -61.4 -38.3 -33.2 | -34.6
H -33.2 -67.75 -61.25 | -66.8
R -64.5 -35.6 lab Science Lab|301
R -64.5 -31.6 lab Science Lab|302
R -57 -36 room Lobby|
R -53.7 -34.3 lift Lift|
R -53.7 -28 utility Store|
@A3
V -52.5 -40.5 -26.4 | -34/1.4
H -37.6 -52.5 -44.75 | -48.2
V -48.9 -37.6 -34.95 | -36.2
V -47.6 -37.6 -34.95 | -36.2
V -44.75 -41.2 -34.95
H -34.95 -52.5 -48.9
H -34.95 -47.6 -41.5
R -49 -39 office Faculty cabin|303
R -50.7 -36.3 office Faculty cabin|302
R -46.2 -36.3 lab Instrument Room|304
V -41.5 -41.2 -34.95 | -37
V -40.35 -41.2 -34.95 | -37
R -43.1 -37.6 office Faculty cabin|306
R -38.7 -37.6 office Faculty cabin|309
V -36.9 -41.2 -34.95
H -34.95 -40.35 -36.9
H -37.7 -36.9 -35.3 | -36.1
V -35.3 -37.7 -34.95 | -36.2
H -34.95 -35.3 -32.05
R -34 -38.8 office Faculty cabin|310
R -30.2 -36.5 room Open Space|
H -33.05 -52.5 -28.45 | -51.8 -44.6 -36.1 -29.6
V -45.4 -33.05 -26.2
V -35.1 -33.05 -26.2 | -32.2 -28.6
H -30.1 -35.1 -32.05
R -50.9 -32.2 classroom Classroom|301
R -40.2 -30 lab CCPM Lab|305
R -33.5 -31.6 office Office|
R -33.5 -28.4 office Office|
R -30.2 -31.8 utility Service room|312
H -34.95 -28.45 -7.8 | -27.6 -20.9 -17.6 -8.6
V -25 -41.2 -34.95
V -11.2 -41.2 -34.95
V -7.8 -41.2 -34.95
R -26.6 -37 office Faculty cabin|313/A
R -18 -36.4 lab Lab|313
R -9.5 -37.2 office Faculty cabin|313/C
H -37.6 -7.8 -4.1 | -7.2
V -6.6 -37.6 -34.95 | -36
H -34.95 -6.6 -4.1
R -5.9 -39 utility Service room|316
R -5.4 -36.3 office Office|317
H -33.05 -28.45 -14.65 | -25.6 -24.1 -15.5
V -24.9 -33.05 -26.2
H -30.1 -28.45 -24.9 | -25.6
V -14.65 -33.05 -26.2
R -26.8 -31.6 office Faculty cabin|
R -26.8 -28.6 office Faculty cabin|
R -19.6 -32.2 lab Lab|314
H -31.2 -14.65 -11.2
V -11.2 -33.05 -26.2
R -12.9 -32.2 room Open Space|
V -9.5 -33.05 -30.6
H -33.05 -9.5 -4.1 | -8.8
H -30.6 -11.2 -4.1 | -10.35
R -7.6 -31.8 utility Store room|315
R -7.6 -28.7 toilet Gents Toilet|
V -4.1 -39 -26.5 | -34/1.3
@A4
V 10.95 -40.4 -27 | -34/1.5o
R 1.5 -35 room Lobby|
R 4.12 -30 lift Lift|
R -2.9 -28.6 utility Store|
@A5
H -34.95 10.95 34.95 | 11.8 17.1 27.5 30.9 32.2
V 14.45 -41.2 -34.95
H -36.5 14.45 21.1 | 17.1 20.5
V 17.75 -41.2 -36.5
V 21.1 -41.2 -34.95 | -35.7
V 24.65 -41.2 -34.95
H -37.7 21.1 24.65 | 22
V 28.15 -41.2 -34.95
R 12.7 -37 office Faculty cabin|301
R 16 -38.4 office Faculty cabin|303
R 19.4 -38.4 office Faculty cabin|304
R 16.2 -35.7 office Admin|
R 22.9 -36.4 office Faculty cabin|304/B
R 22.9 -39 office Office|
R 26.4 -37.4 meeting Conference Room|308
R 29.8 -37.4 office Faculty cabin|310
H -33.2 10.95 34.95 | 14.9 20.6 23 26.4 29.9 32.3
V 24.65 -33.2 -26.2
V 28.15 -33.2 -26.2
R 14.4 -30 lab Lab|302
R 19.6 -32.1 meeting Discussion Room|305
R 22.9 -30 lab Lab|306
R 26.4 -30 lab Lab|307
R 29.8 -30 lab Lab|309
R 33.2 -36.6 utility Service room|311
H -30.2 31.5 34.95
R 33.2 -31.7 utility Service room|312
H -34.95 34.95 52.1 | 35.8 43.4
V 38.4 -41.2 -34.95
H -36.4 38.4 48.6 | 41.1 44.5 47.9
V 41.75 -41.2 -36.4
V 45.15 -41.2 -36.4
V 48.6 -41.2 -34.95 | -35.8
V 52.1 -41.2 -34.95
H -36.9 52.1 55.6 | 52.9
R 36.7 -37.6 meeting Conference Room|313
R 40 -38.5 office Faculty cabin|316
R 43.4 -38.5 office Faculty cabin|317
R 46.8 -38.5 office Faculty cabin|318
R 40.6 -35.7 office Admin|
R 50.4 -37.6 office Faculty cabin|319
R 53.9 -38.4 office Office|320
R 53.8 -35.9 room Waiting|
H -33.2 34.95 55.6 | 37.3 43.4 46.9 52.7
V 39.8 -33.2 -26.2
V 50.25 -33.2 -26.2
R 37.3 -31.8 lab MS Lab|314
R 45 -32 lab UG / M.Tech. Lab|315
R 52.7 -31 lab Cubicles|321
V 55.6 -40.5 -26.5 | -34.1/1.6o
@A6
R 58 -35.6 room Lobby|
R 61.8 -36.4 lift Lift|
H -35.55 63.2 69.8 | 65.8 67.3
V 66.55 -38.4 -35.55
H -33.55 63.2 69.8 | 65.8 67.3
V 66.55 -33.55 -29.5
R 64.8 -37 office Faculty cabin|301
R 68.2 -37 office Faculty cabin|303
R 64.8 -31.6 office Faculty cabin|302
R 68.2 -31.6 office Faculty cabin|304
V 69.8 -40.5 -26.5 | -34.6/1.1
@A7
V 75.05 -40.5 -26.5 | -34.2/.8 -32.9/.8
H -33.55 75.05 80.6
H -35.6 69.8 75.05 | 74.4
H -31.5 69.8 75.05 | 74.4
R 72.4 -38 office Faculty cabin|301
R 72.4 -34.2 room Passage|
R 72.4 -29.6 lab RCeG|302
R 77.6 -37 lab CEH Lab|303
R 77.6 -30.2 lab CEH Lab|304
@B6
H -20.95 56.4 60 | 57.7/1.7o
V 56.7 -21 -6.95 | -18.1 -16 -7.5
H -17.6 50.7 56.7
H -9.7 50.7 56.7
H -6.95 51.4 56.7
R 54.2 -19.4 meeting Conference Room|302
R 54.2 -13.6 lab Workstations|303
R 54.2 -8.3 lab Workstations|307
V 58.65 -21 -3.4 | -18.2 -9.8 -6.1
H -17.35 58.65 66
V 62 -21 -17.35 | -18.1
V 61.35 -17.35 -6.95 | -14.5 -11 -9.7
H -14.9 58.65 61.35 | 60.6
H -13.9 61.35 66
H -10.4 61.35 66
H -6.95 58.65 65.3
R 60.3 -19.4 office Cubicle|1
R 63.5 -19.4 office Cubicle|2
R 60 -16.1 office Cubicle|3
R 60 -11 office Admin|
R 63.2 -15.6 office Faculty cabin|304
R 63.2 -12.2 office Faculty cabin|305
R 63.2 -8.7 office Faculty cabin|306
R 61.8 -5.2 lab CVEST Lab|308
V 58.65 -3.5 15.7 | -2.5 -.7
H -3.5 58.65 64
H -1.5 58.65 64
R 60 -2.5 utility Service room|
R 62 .6 classroom Lecture Room|309
H 1.65 51.4 56.7
V 56.7 1.65 15.7 | 2.4 9.4 14.8
H 8.85 50.7 56.7
H 12.1 50.7 56.7
R 54.2 5.2 lab Robotics Lab|310
R 54.2 10.5 lab Compilers Lab|311
R 54.2 13.8 meeting Conference Room|312
H 15.6 55.8 61.7 | 57.7/1.8o
@B2
V -57.65 -22.6 -4.95 | -20 -11.4 -7.9
V -55.15 -22.6 -3.75 | -20 -17.9 -9.3 -7.8
H -22.5 -57.7 -54.8 | -56.4/2.2o
H -19.1 -64.4 -57.65 | -58.7
V -60.9 -22.6 -19.1 | -19.9
V -60.2 -19.1 -8.65 | -16.1 -12.8 -11.4
H -16.7 -60.2 -57.65 | -58.4
H -15.65 -64.4 -60.2
H -12.1 -64.4 -60.2
H -8.65 -63.7 -57.65
R -59.3 -21 office Cubicle|1
R -62.2 -21 office Cubicle|2
R -58.9 -17.9 office Cubicle|3
R -62 -17.4 office Faculty cabin|304
R -62 -13.9 office Faculty cabin|305
R -62 -10.4 office Faculty cabin|306
R -58.9 -11.4 office Admin|
R -60.6 -6.8 meeting Conference Room|309
H -19.2 -55.15 -49
H -11.5 -55.15 -49.8
H -8.6 -55.15 -51
H -3.75 -55.15 -52.6
R -52.6 -20.9 lab Workstations|301
R -52.6 -15 lab Workstations|303
R -52.7 -10 lab Workstations|307
R -54 -6.2 office Work Area|308
H -5 -62.5 -57.65
H -1.5 -62.5 -57.65
V -57.65 -5 -1.5 | -3.3
R -58.7 -3.3 utility Service room|
V -57.65 -1.5 15.8 | .6 4.7 13.6
V -61.9 -1.5 1.5 | .7
H 1.5 -64 -57.65
R -62.9 .2 utility Service room|
R -59.8 0 lab Plotter and Scanning Room|310
V -60.2 1.5 12.6 | 4.6 5.9 9.5/.85
H 5.25 -64.5 -60.2
H 9 -64.5 -60.2
H 12.6 -64 -57.65
H 10 -60.2 -57.65 | -58.8
R -62 3.4 office Faculty cabin|312
R -62 7.1 office Faculty cabin|313
R -62 10.8 office Faculty cabin|314
R -58.9 6.5 office Admin|
R -58.9 11.3 office Cubicle|3
R -60.8 14.2 office Cubicles|315
H -1.35 -55.15 -52.6
V -55.15 -1.35 15.8 | .8 3.7 13.5
H 1.8 -55.15 -49.8
H 4.5 -55.15 -49.8 | -52.4
H 12.6 -55.15 -49
R -54 .2 office Faculty cabin|310/A
R -52.6 3.1 lab Workstations|311
R -52.6 8.6 lab Workstations|
R -52.6 14.2 meeting Conference Room|316
H 15.7 -60 -54.6 | -56.4/2.3o
@B3
V -40.15 -3.8 -1.2 | -2.45/1.6o
H -4.9 -40.3 -33.15 | -39.5 -33.8
V -36.6 -10.4 -4.9
V -33.15 -10.4 -3.4
V -38.7 -4.9 -3.4 | -4.15/.75
H -3.4 -38.7 -33.15 | -33.8
V -34.5 -4.9 -3.4
R -38.4 -7.4 toilet Ladies Toilet|
R -34.9 -7.4 toilet Gents Toilet|
R -36.6 -4.15 utility Service room|301
H -5.8 -33.15 -15.9 | -30.5 -27.1 -23.6 -20.2 -18.8
V -29.8 -10.4 -3.4
V -26.35 -10.4 -5.8
V -22.9 -10.4 -5.8
V -19.45 -10.4 -5.8
H -3.4 -29.8 -15.9 | -24.6
V -19.3 -5.8 -3.4 | -5.2/.8
H -4.7 -19.3 -15.9 | -17.7
V -15.9 -9.8 -3.4
H -3.4 -15.9 -12.5 | -15.3
R -31.5 -7.8 utility Service room|304
R -31.5 -4.6 room Waiting|
R -28 -7.8 office Faculty cabin|306
R -24.6 -7.8 office Faculty cabin|307
R -21.2 -7.8 office Faculty cabin|308
R -17.7 -7.8 office Faculty cabin|309
R -27 -4.6 office Admin|
R -17.6 -4 utility Store room|310
R -14.3 -6.5 meeting Conference Room|312
H -1.35 -40.3 -12.5 | -37.4 -32.7 -27.2 -21.3
V -33.3 -1.35 4.1
V -29.85 -1.35 2.4
V -26.55 -1.35 2.4
R -36.8 1.2 lab Workstations|302
R -31.6 1.2 office Cubicles|303
R -28.2 -.1 utility Housekeeping Store|305
R -19.6 0 lab Robotics Lab|311
V -12.65 -3.8 -1.2 | -2.45/1.6o
@B4
V -1.85 -21.1 -7 | -20.2 -8.1
V .8 -21.1 -7 | -20.2 -8.1
H -14.1 -7.8 -1.85
H -14.1 .8 6.5
H -21 -1.95 .95 | -.5/2.2o
R -4.5 -17 office Staff Room|302
R -4.5 -9 classroom Classroom|304
R 3.3 -15.6 classroom Classroom|301
R 3.3 -10.5 room Audio Recording Studio|303
R 3 .8 toilet Ladies Toilet|
@B5
H -3.65 11.4 42.6 | 12.2/.8 13.7 21.3 36.4
V 13.1 -10 -3.65
V 25.1 -10.6 -3.65 | -8.4/1.2 -4.7/1.2
R 12.3 -6 utility Service room|301
R 19 -6.6 lab Lab|302
R 33.5 -6.8 lab Lab|310
H -1.35 11.4 42.6 | 17.5 23.1 27.8 29.5 33 41.6
V 20.7 -1.35 4.2
V 25.35 -1.35 4
V 28.7 -1.35 4
R 16 1 lab Robotics Lab|303
R 23 1 lab Robotics Lab|305
R 27 -.4 food Pantry|306
V 32.1 -1.35 4.2 | -.4
H 1 28.7 32.1 | 29.5
R 30.6 0 office Cubicle|1
R 30.7 2.2 office Cubicle|2
V 38.9 -1.35 4.2
H .1 32.1 38.9 | 32.8 36.2
V 35.55 .1 4.2
R 35.6 -.6 office Admin|
R 33.8 2 office Faculty cabin|308
R 37.2 2 office Faculty cabin|309
R 40.7 1 meeting Conference Room|311
@C1
V -68.85 21.6 41 | 33.3/1.6
H 31.1 -80.4 -76.3
V -76.3 31.1 34.3 | 33.5
H 32.6 -76.3 -71.8 | -74.2
V -71.8 31.1 32.6
H 31.1 -71.8 -68.85
H 34.35 -80.4 -71.6
P -71.6,34.35 -71.6,34.9 -70.4,34.9 -70.4,35.5 -68.85,35.5
G -71 34.9 .95
R -74.6 30.2 classroom Auditorium|302
R -78.3 32.7 lab CEH Lab|
R -72 33.4 room Transit Space|
R -75 37.4 lab ISWOC Lab|301
@C2
H 26.35 -69 -54.6 | -56.2/1.6
H 31.25 -68.85 -60.05 | -67.5 -65.2 -61.8
V -66.45 26.35 31.25
V -63.2 26.35 31.25
V -60.05 26.35 31.25
R -67.6 29 toilet Ladies Toilet|
R -64.8 29 toilet Gents Toilet|
R -61.6 29 utility AHU Room|
R -59 29.4 room Reception|
R -61 33.8 room Seating Area|
R -53.4 29.4 room Seating Lobby|
@C3
V -51.8 21.6 41 | 33/1.5
H 25.3 -52 -32.8 | -47.7 -46.3 -38.5 -34.2
V -47 21 25.3
V -41.85 21 29.25
R -49.4 23.8 lab CEH Lab|304
R -44.5 23.8 lab CEH Lab|305
H 23.5 -41.85 -37.8 | -39
V -37.8 21 25.3 | 24.4
V -36 21 25.3
R -39.9 22.8 toilet Ladies Toilet|
R -36.9 23.8 toilet Gents Toilet|
R -34.5 24 room Room|
H 28.1 -52 -48.4 | -50.9
V -48.4 25.3 29.25
R -50.2 26.8 utility Service room|302
H 29.25 -48.4 -39.1 | -44.6 -41.2
R -45.4 27.3 lab CEH Lab|307
R -40.5 27.4 lab CEH Lab|306
V -39.1 25.3 29.25
V -48.95 28.1 31.4
H 31.4 -52 -45.2 | -50.9 -47.7
V -45.2 29.25 31.4
R -50.5 29.8 food Cafeteria|301
R -47 30.3 office Office|303
V -37.7 25.3 29.3
H 29.3 -37.7 -35.4 | -36.6
V -35.4 29.3 30.85
H 30.85 -37.7 -32.8 | -36.6
V -37.7 30.85 37.3 | 36.4
H 33.95 -37.7 -32.8
R -35 27.4 office Faculty cabin|308
R -35.4 32.4 library Library|309
H 37.35 -37.9 -32.8
R -35.4 35.7 office Faculty cabin|310
V -37.9 37.35 41.6 | 38.3
R -35.6 39 office Office|311
H 36.95 -45.3 -37.7 | -44.5 -38.5
V -41.5 36.95 41.6
R -43.4 39 office Office|313
R -39.8 39 office Office|312
H 34.5 -52 -45.3 | -51
V -45.3 34.5 41.6
R -48.7 37.6 classroom Classroom|314
R -41.4 33.2 room Central Court|
C -42.8 30.9
C -40.1 30.9
C -42.8 35.1
C -40.1 35.1
V -33 21.6 41
V -16.95 21 31.2
H 31.2 -16.95 -10.75 | -16.2
R -13.8 26.4 lab Workstations|
R -23 33.4 food Cafeteria|
C -24.7 31.2
C -21 31.2
C -17.3 34.4
C -24.7 34.4
C -21 34.4
C -13.7 34.4
V -10.75 21.6 31.2
V -10.75 34.3 41
H 34.3 -10.75 -10.7
V -9.1 26.1 31.2
H 31.2 -10.75 -6.95 | -9.9/1.05
R -9.9 29 lift Lift|
V -6.95 26 31.2
V -6.95 34.2 41
@C4
V -1.4 17.8 29.3
H 29.3 -1.4 .7
V .7 29.3 31.15 | 30.2
V -4.4 21.4 26.45 | 23.3 25.3
H 24.2 -7 -4.4
H 26.45 -7 -4.4
R -5.7 22.9 meeting Discussion Room|301
R -5.7 25.3 meeting Discussion Room|302
R -4 28.6 entrance Reception|
H 31.15 -7 8.2 | -4/1.6
H 34.2 -7 8.2 | -4.2 -2.7 1.5 2.9 5.4
V -3.5 34.2 41
H 37.25 -3.5 -.15 | -2.9
V -.15 34.2 41
V 2.25 34.2 41
V 4.75 34.2 41
R -5.2 37.2 meeting Meeting Room|303
R -1.8 35.8 utility Service room|304
R -1.8 38.9 utility Service room|
R 1 37 utility Store Room|305
R 3.5 37 toilet Ladies Toilet|
R 6.3 37 toilet Gents Toilet|
V 8.15 27.9 36.2 | 32.7/1.3
@C5
H 31.7 11.4 30.1 | 15.8/1.6o
V 14.7 21 31.7 | 24.4 27.6 30.8
H 25.3 11.4 14.7
H 28.7 11.4 14.7
R 12.9 23.8 office Cabin|C
R 12.9 27 office Cabin|B
R 12.9 30.2 office Cabin|A
R 23 24 lab CIE Workspace|
H 34.6 11.4 30.1 | 15.8/1.6o 28.9
V 14.5 34.6 41.6 | 35.9 39.2
H 38.1 11.4 14.5
V 25.1 34.6 41.6
R 12.9 36.6 office Cabin|
R 12.9 39.4 office Cabin|
R 20 36.4 lab CIE Workspace|
R 27.5 37.6 utility Service room|
V 30.15 21.6 31.7
V 30.15 34.6 41
V 34.3 21.6 31.6
V 34.3 34.6 41
V 36.95 21 31.6 | 24.4 27.4 30.6
H 25 34.3 36.95
H 28.05 34.3 36.95
H 31.6 34.3 53.2 | 37.7
R 35.7 23.7 office Cabin|C
R 35.7 26.6 office Cabin|B
R 35.7 29.9 office Cabin|A
R 45 24 lab CIE Workspace|302
H 34.6 34.3 53.2 | 38
V 36.95 34.6 41.6 | 35.9 38.8
H 38.1 34.3 36.95
R 35.7 36.4 office Cabin|A
R 35.7 39.4 office Cabin|B
R 45 40.2 lab CIE Workspace|303
V 52.95 21.6 41 | 33/1.2
@C6
H 31.1 53 55.7
V 55.7 26 31.1 | 30.2
R 54.4 28.5 office Faculty cabin|303
H 26.25 58.95 61.6
V 58.95 26.2 31.15
H 31.15 58.95 66.85 | 62 66
V 63 26.2 31.15
V 66.85 26.2 31.15
R 60.9 28.6 toilet Ladies Toilet|
R 64.9 28.6 toilet Gents Toilet|
R 60 33.5 room Corridor|
V 70.1 21.5 41 | 28/1.4 34.8/1.4
@C7
R 71.3 31.2 classroom Lecture Hall|
"""
S0 = '''
@A6
X 75.3 -33.5
K v - -37.1 1 1 | 63.95 65.1 66.25 67.4 68.55
Y 72.6 -38.2 -90
Y 75.6 -38.2 -90
Y 78.5 -38 -90
Y 72.6 -35.4 90
Y 75.6 -35.4 90
Y 78.5 -35.2 90
Y 77.9 -31.7 0
Y 77.9 -28.7 0
D 71 -32.1 1.6 .9 2
D 71 -29.9 1.6 .9 2
O 74.2 -31.2 3
O 74 -28.4 3
X 58 -10.5
D 55.1 -13.9 2 1.4 2
D 55.1 -10.5 2 1.4 2
D 52.6 -15.2 1.5 .8 2
D 52.6 -11.9 1.5 .8 2
O 53 -9.2 3
Y 60.6 -12.2 180
Y 63.1 -12.2 0
Y 60.6 -8.6 180
Y 63.1 -8.6 0
Y 60.6 -5.2 180
Y 63.1 -5.2 0
X 58 7
D 55.1 5 2 1.4 2
D 55.1 8.5 2 1.4 2
D 60.6 5 2 1.4 2
D 60.6 8.5 2 1.4 2
O 52.7 3 2
O 52.7 5.6 2
O 52.7 8.1 2
O 52.7 10.6 2
Y 63.3 3.6 0
Y 63.3 7.2 0
Y 63.3 10.8 0
Y 60.7 13 90
@C1
X -75 38.3
K u + -76.4 1.25 4 | 36.8,37.5 39.1,39.8
D -78.5 38.4 2.2 1 3 90
@A5
k u + 35.65 2.44 6 | -29.5 -28.9 -28.3 -27.7
k u - 37.35 2.44 6 | -29.5 -28.9 -28.3 -27.7
F desk 53 -38.7 90
F chair 53 -39.35 90
B 12.6 -37.6 .6 4.4
B 13.9 -37.6 .6 4.4
B 15.2 -37.6 .6 4.4
B 16.5 -37.6 .6 4.4
B 17.8 -37.6 .6 4.4
B 19.1 -37.6 .6 4.4
B 20.4 -37.6 .6 4.4
B 21.7 -37.6 .6 4.4
B 23.0 -37.6 .6 4.4
B 24.3 -37.6 .6 4.4
B 25.6 -37.6 .6 4.4
B 26.9 -37.6 .6 4.4
B 12.2 -30 .6 4.6
B 13.6 -30 .6 4.6
B 15 -30 .6 4.6
B 16.5 -30 .6 4.6
B 22.4 -30 .6 4.6
B 23.8 -30 .6 4.6
B 25.2 -30 .6 4.6
B 26.7 -30 .6 4.6
B 28.2 -30 .6 4.6
B 29.8 -30 .6 4.6
'''
S1 = '''
@A7
X 75.2 -28.6
K v + -39.3 1.08 10 | 71.75,72.55 74.1,74.85,75.6 77.1,77.9,78.7
F podium 77 -27.6 -90
@B6
X 58 -11
D 55.1 -13.9 2 1.4 2
D 55.1 -10.5 2 1.4 2
D 52.6 -15.2 1.5 .8 2
D 52.6 -11.9 1.5 .8 2
O 53 -9.2 3
Y 60.6 -18.6 180
Y 63.1 -18.6 0
Y 60.6 -15.2 180
Y 63.1 -15.2 0
Y 60.6 -11.8 180
Y 63.1 -11.8 0
Y 60.6 -8.6 180
Y 63.1 -8.6 0
X 58 8
K v - 4.6 1.4 7 | 52.2,52.9,53.6 54.6,55.3,56 59.7,60.4,61.1,61.8 63.1,63.8,64.5
K v - 14.4 1.4 1 | 54.6,55.3,56 59.7,60.4,61.1,61.8
F podium 53.2 2.8 90
F podium 63.6 2.8 90
@C1
X -74.5 39
K v + 23.6 1 1 | -77.9,-77.1 -76.1,-75.3 -72.4,-71.7,-71
K v + 25.3 1.75 8 | -79.1,-78.4,-77.7 -76.6,-75.9,-75.2 -72,-71.3 -70.4,-69.7
F podium -73 39.7 -90
@C7
X 71.2 33.5
K u + 72.3 1.3 6 | 23.7,24.4,25.1 27.1,27.8,28.5,29.2,29.9 32,32.7,33.4,34.1,34.8 36.7,37.4,38.1
F podium 80.3 31 180
'''
S2 = '''
@C7
X 71.3 31.2
k u + 72.4 .98 8 | 23.50,24.12,24.74,25.36,25.98,26.60,27.22,27.84,28.46,29.08,29.70 32.40,33.02,33.64,34.26,34.88,35.50,36.12,36.74,37.36,37.98,38.60
F podium 80.6 31.2 180
@B6
X 62 .6
K v - 3 1.17 10 | 61.3,62,62.7 63.6,64.3
F podium 60 1.2 90
@B4
X 3.3 -15.6
k v + -19.2 1.1 3 | 1.6,2.2,2.8 3.9,4.5,5.1
F podium 4.9 -14.9 -90
X -4.5 -9
k v - -12.2 1.15 4 | -6.2,-5.6,-5 -3.9,-3.3,-2.7
F podium -5.6 -13.4 90
@C3
X -48.7 37.6
k u + -50.6 .95 4 | 36 36.9 37.8 38.7 39.6
F podium -46.2 38.6 180
X -23 33.4
O -27.5 24.3 3
O -27.3 28 3
O -19.3 24.3 3
O -19.5 28 3
O -27.5 35.6 3
O -26 39 3
O -13.6 38.8 3
Y -23.5 25.4 0
Y -23.2 37.9 0
Y -19 38.6 60
Y -14.8 35.8 60
@C1
X -74.6 30.2
K v - 24.5 1.6 4 | -77.7,-77,-76.3,-75.6 -73.6,-72.9,-72.2,-71.5
F podium -74.6 22.7 90
X -75 37.4
K u - -77.8 1.5 5 | 35.8,36.5 38,38.7
@A3
X -50.9 -32.2
K u - -49.9 1.25 4 | -31.4 -30.5 -29.6 -28.7 -27.8
F podium -51.6 -28.6 0
'''
FLOORS = [F0, F1, F2]; SEATS = [S0, S1, S2]
STAIR_A2 = "S -61 -32.4 -57.65 -26.65 v -1\n"
FLOORS[0] += STAIR_A2
ENTRY = [(-1.4, 41, 3.4, 0, 1), (-56.6, 36.4, 2.6, 0, 1), (57.7, 36.1, 2.8, 0, 1), (-56.8, -38.4, 2.4, 0, -1), (1.2, -38.3, 2.4, 0, -1), (58, -38.5, 2.2, 0, -1)]

def shell(): return unary_union(SHELL).buffer(.12, join_style=2).buffer(-.24, join_style=2).buffer(.12, join_style=2).simplify(.04)
def parse(i, T=.14):
    """-> walls (one shape), doors [u, v, width, thickness, axis], rooms, stairs, columns"""
    W, cut, doors, rooms, st, cols, gaps, curved = [], [], [], [], [], [], [], []; blk = ""
    for ln in (COMMON + FLOORS[i]).splitlines():
        if not ln.strip(): continue
        k = ln.split()
        if k[0] in "HV" and len(k[0]) == 1:
            a, _, d = ln[2:].partition("|"); c, p, q = map(float, a.split()); u = k[0] == "H"
            W.append(box(p - T / 2, c - T / 2, q + T / 2, c + T / 2) if u else box(c - T / 2, p - T / 2, c + T / 2, q + T / 2))
            for t in d.split():
                o = t.endswith("o"); t = t.rstrip("o"); s, _, w = t.partition("/"); s = float(s); w = float(w or .95); assert p < s < q, ln
                cut.append(box(s - w / 2, c - .2, s + w / 2, c + .2) if u else box(c - .2, s - w / 2, c + .2, s + w / 2))
                doors.append([round(s if u else c, 2), round(c if u else s, 2), w, T, k[0] == "H" and "u" or "v"] + (["open"] if o else []))
        elif k[0] == "P": curved.append(LineString([tuple(map(float, p.split(","))) for p in k[1:]]).buffer(.06, cap_style=2, join_style=1, quad_segs=2))
        elif k[0] == "G": gaps.append(Point(float(k[1]), float(k[2])).buffer(float(k[3]) / 2 + .02))
        elif k[0] == "C": cols.append([float(k[1]), float(k[2]), *(map(float, k[3:5]) if len(k) > 3 else (.32, .5)), 0])
        elif k[0] == "S": st.append([*map(float, k[1:5]), k[5], int(k[6]), *map(float, k[7:8])])
        elif k[0][0] == "@": blk = k[0][1:]
        elif k[0] == "R":
            n, _, num = ln.split(None, 4)[4].partition("|"); rooms.append([n, (blk + "-" + num.replace(" ", "")) if num else "", float(k[1]), float(k[2]), k[3]])
        else: raise ValueError(ln)
    walls = unary_union([unary_union(W).difference(unary_union(cut)), unary_union(curved).difference(unary_union(gaps))])
    return walls, doors, rooms, st, cols

def seats(i):
    """-> furniture as sets that stand or go together: [kind, u, v, facing, width scale, depth scale], shelves, and a point in each room that is listed in full"""
    sets, shelves, full = [], [], []; at = lambda u, v, a, d: (u + math.cos(a) * d, v + math.sin(a) * d)
    for ln in SEATS[i].splitlines():
        k = ln.split()
        if not k or k[0][0] == "@": continue
        if k[0] in "Kk":
            a, _, g = ln.partition("|"); _, ax, sg, p, st, n = a.split(); f = (0 if ax == "u" else math.pi / 2) + (0 if sg == "+" else math.pi); st = float(st) * 1.0
            for q in range(int(n)):
                for grp in g.split():
                    P = [float(x) for x in grp.split(",")]; c = float(p) + st * q; w = P[-1] - P[0] + .74; m = (P[0] + P[-1]) / 2; uv = (lambda x: (c, x)) if ax == "u" else (lambda x: (x, c))
                    sets.append([["chair", *uv(x), f, 1, 1] for x in P] + ([["cdesk", *at(*uv(m), f, .52), f, round(w / 1.2, 3), 1]] if k[0] == "K" else []))
            continue
        if k[0] == "F": u, v, a = map(float, k[2:5]); sets.append([[k[1], u, v, math.radians(a), *(map(float, k[5:7]) if len(k) > 5 else (1, 1))]]); continue
        x = list(map(float, k[1:]))
        if k[0] == "X": full.append(x)
        elif k[0] == "B": shelves.append(x)
        elif k[0] == "Y": sets.append([t for j in range(3) for b in [math.radians(x[2] + 120 * j)] for t in (["work", *at(x[0], x[1], b, .73), b + math.pi, .98, 1], ["chair", *at(x[0], x[1], b, 1.38), b + math.pi, 1, 1])])
        elif k[0] == "O": sets.append([["rtable", x[0], x[1], 0, 1, 1]] + [["chair", *at(x[0], x[1], b, .74), b + math.pi, 1, 1] for j in range(int(x[2])) for b in [2 * math.pi * j / x[2]]])
        elif k[0] == "D":
            u, v, w, d, n = x[:5]; g = math.radians(x[5]) if len(x) > 5 else 0; T = [["mtable", u, v, g + math.pi / 2, w, d]]
            for j in range(int(n)):
                for e in (-1, 1): c = at(*at(u, v, g, (j - (n - 1) / 2) * w / n), g + math.pi / 2, e * (d / 2 + .3)); T.append(["chair", *c, g - e * math.pi / 2, 1, 1])
            sets.append(T)
        else: raise ValueError(ln)
    return sets, shelves, full
