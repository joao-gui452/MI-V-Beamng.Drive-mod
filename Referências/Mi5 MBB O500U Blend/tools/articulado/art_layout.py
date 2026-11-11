"""Layout of the articulated Millenium V (O 500 UA), shared by gen_art_3d.py and gen_art_jbeam.py.

Coordinates are vehicle/JBeam coordinates (front = -y, right = -x).  The rigid bus spans
y -6.30..6.70 with axles at -3.50 and 3.00.

Proportions follow the articulated Millennium V by LC3D (Arquivo de edicao - Millennium V
Natalino by LC3D.blend, model y -> 2.85 - y): wheels, joint, end frames and doors were measured
there.  The body is still built out of the rigid miV's own panels, so it keeps its textures and
systems:

* front axle      -3.50  (unchanged)
* middle axle      2.08  (rigid rear-axle module moved -0.92)
* pivot            4.40  (LC3D possJoint), end frames 3.73 / 5.10
* rear axle        8.31  (rigid rear module moved +5.31), rear end 12.01 -> 18.3 m
* right doors: front, door 2 -0.45..0.72, door 3 5.25..6.42 (no door behind the rear axle)
* left (BRT) doors: L1 (rigid), L2 5.25..6.46, L3 9.24..10.45

Each section is a list of slabs (zone, src_y0, src_y1, dst_y0, dst_y1, options).  Seams sit on
panel joints (pillar centres) or inside the straight span of a window, so the cut faces match.
Zones split the mesh by loose part:
  R / L   right / left wall (part bbox x < -0.85 / > 0.85), each cut at z = WALL_SPLIT into
          R_lo, R_hi, L_lo, L_hi so the window band can follow the LC3D window pattern while the
          lower wall keeps the wheel arches over the axles.  Zone 'R' or 'L' means both halves.
          The strip WALL_SPLIT..WALL_MID is laid out with _hi, or with _lo inside MID_FROM_LO.
  T       roof and ceiling (bbox z > 2.85)
  C       everything else (floor, seats, interior, underbody)
Options: xmin/xmax/zmin/zmax filter whole (uncut) parts by centroid; drop=[(x0,x1,y0,y1,z0,z1[,maxw])]
removes whole parts whose source bbox centre falls in a box; nocut=True skips long parts.
"""

SHIFT_M = -0.92          # rigid rear axle module -> middle axle
SHIFT_R = 5.31           # rigid rear module -> rear section
PIVOT = 4.40
JOINT_Z = 0.46
PORTAL_F = 3.73          # end frame of the front section (frames clear up to 56 deg)
PORTAL_R = 5.10          # end frame of the rear section
AXLE_F, AXLE_M, AXLE_R = -3.50, 3.00 + SHIFT_M, 3.00 + SHIFT_R
LENGTH_END = 6.70 + SHIFT_R
WALL_SPLIT = 1.50        # window band / lower wall seam (white area between arches and sills)
WALL_MID = 1.65          # top of the strip WALL_SPLIT..WALL_MID (black band; low windows' frames end at 1.64)
# The white livery hump over each arch reaches z 1.52, so the strip goes with the lower wall over the arches
# where window band and lower wall are shifted apart (dst y spans; raised windows above, plain black band).
# Elsewhere it goes with the window band, or with an explicit 'R_mid' / 'L_mid' slab.
MID_FROM_LO = {
    'L': [(0.05, 0.34), (1.62, 4.20), (7.31, 9.24)],   # first: front-arch hump tip in the moved L1 pillar
    'R': [],
}

# rigid right-wall panel joints (glass extents in the build blend)
R_W12 = -3.094           # W1/W2 pillar
R_W23 = -1.7135          # W2/W3 pillar
R_W34 = -0.3195          # W3/W4 pillar
R_STEP = 0.963           # W4 (low) / W5 (raised) pillar
R_W56 = 2.396            # W5/W6 pillar
R_DOOR0, R_DOOR1 = 3.955, 5.125   # rear door (pd2) panel joints
R_JAMB0, R_JAMB1 = 3.91, 5.19     # pd2 door frame (jambs, seals, step well) lies between these
R_STRIP0 = 3.83          # solid strip between the W6 frame and the door
DOOR_W = R_DOOR1 - R_DOOR0
# rigid left wall
L_SMALL_P = (-3.05, -2.76)   # pillar between the two low windows behind the cab (with both corners)
L_W_L2 = 0.713           # wide window / door L2 front jamb
L_L2_END = 1.92          # door L2 rear jamb / first raised window
L2_W = L_L2_END - L_W_L2
L_P45 = 4.835            # pillar between the last two raised windows

DOOR2 = (-0.45, -0.45 + DOOR_W)        # right door 2 (front section)
DOOR3 = (5.25, 5.25 + DOOR_W)          # right door 3 (rear section)
DOORL2 = (5.25, 5.25 + L2_W)           # left door L2 (rear section)
DOORL3 = (9.24, 9.24 + L2_W)           # left door L3 (rear section, behind the rear axle)


def ident(zone, s0, s1, **kw):
    return (zone, s0, s1, s0, s1, kw)


def shift(zone, s0, s1, d, **kw):
    return (zone, s0, s1, s0 + d, s1 + d, kw)


def place(zone, s0, s1, d0, d1=None, **kw):
    return (zone, s0, s1, d0, d0 + (s1 - s0) if d1 is None else d1, kw)


def window(zone, s0, s1, a, d0, d1):
    """A window panel s0..s1 (pillar to pillar) fitted into d0..d1 by removing its middle at a."""
    cut = (s1 - s0) - (d1 - d0)
    return [place(zone, s0, a, d0), place(zone, a + cut, s1, d0 + (a - s0), d1)]


_PD2_STAIRS = (-1.30, -0.30, 3.88, 5.20, 0.40, 1.30)
_L2_WELL = (0.55, 1.30, 0.60, 2.00, 0.40, 1.45)          # floor fittings of the rigid door L2
_L3_SEATS = (0.30, 1.30, DOORL3[0] - SHIFT_R - 0.10, DOORL3[1] - SHIFT_R + 0.10, 0.80, 2.70)

FRONT = [
    # ---- right wall
    # lower: rigid up to door 2, door 2, plain wall and the middle-axle arch
    ident('R_lo', -9, DOOR2[0] - 0.125),
    place('R_lo', R_STRIP0, R_DOOR0, DOOR2[0] - 0.125, DOOR2[0]),
    place('R_lo', R_DOOR0, R_DOOR1, DOOR2[0], DOOR2[1]),
    shift('R_lo', DOOR2[1] - SHIFT_M, 4.80, SHIFT_M),
    # upper: W1, W2, W3 (shortened), strip, door 2, then W2, W3 and the start of W4 (LC3D: 2 windows)
    ident('R_hi', -9, -1.20),
    place('R_hi', R_W34 - 0.625, R_W34, -1.20),
    place('R_hi', R_STRIP0, R_DOOR0, -0.575, DOOR2[0]),
    place('R_hi', R_DOOR0, R_DOOR1, DOOR2[0], DOOR2[1]),
    place('R_hi', R_W12, R_W23, DOOR2[1]),
    place('R_hi', R_W23, R_W34, DOOR2[1] + (R_W23 - R_W12)),
    place('R_hi', R_W34, 0.20, DOOR2[1] + (R_W34 - R_W12)),
    # ---- left wall
    # lower: rigid (L1 door) up to the wide window, plain wall, middle-axle arch
    ident('L_lo', -9, 0.60),
    place('L_lo', -0.68, -0.20, 0.60),
    shift('L_lo', 2.00, 4.80, SHIFT_M),
    # upper: L1, two low windows (wide window split by a pillar), raised windows over the axle
    ident('L_hi', -9, 0.05),
    place('L_hi', L_SMALL_P[0], L_SMALL_P[1], 0.05),
    place('L_hi', L_W_L2 - (1.62 - 0.05 - (L_SMALL_P[1] - L_SMALL_P[0])), L_W_L2, 0.05 + (L_SMALL_P[1] - L_SMALL_P[0]), 1.62),
    shift('L_hi', L_L2_END, 4.80, 1.62 - L_L2_END),
    # ---- roof: the A/C stays whole, plain roof behind it is dropped
    ident('T', -9, 1.73),
    shift('T', 1.73 - SHIFT_M, 4.80, SHIFT_M),
    # ---- interior: turnstile ahead of door 2, low floor, steps up, middle-axle platform, steps down
    ident('C', -9, -1.30),
    place('C', -1.00, -0.15, -1.30, DOOR2[0]),
    place('C', -2.25, -1.60, DOOR2[0], DOOR2[0] + 0.65, xmax=0.55),
    place('C', -2.25, -2.25 + (1.08 - DOOR2[0] - 0.65), DOOR2[0] + 0.65, 1.08, xmax=0.55),
    shift('C', 1.08 - SHIFT_M, 3.05 - SHIFT_M, SHIFT_M, drop=[_PD2_STAIRS]),
]

_RW5 = (R_STEP, R_W56)
REAR = [
    # ---- right wall
    # lower: strip + door 3, plain wall, rear-axle arch, lockers where the rigid had door pd2 (its
    # jambs left out, otherwise they show as a full-height door outline)
    place('R_lo', R_STRIP0, R_DOOR0, DOOR3[0] - (R_DOOR0 - R_STRIP0)),
    place('R_lo', R_DOOR0, R_DOOR1, DOOR3[0], DOOR3[1]),
    shift('R_lo', DOOR3[1] - SHIFT_R, R_JAMB0, SHIFT_R),
    place('R_lo', 1.00, 1.00 + (R_JAMB1 - R_JAMB0), R_JAMB0 + SHIFT_R),
    shift('R_lo', R_JAMB1, 9, SHIFT_R),
    # upper: strip + door 3, W5 (shortened), W6, W5 again (in place of door pd2), W7 + rear
    place('R_hi', R_STRIP0, R_DOOR0, DOOR3[0] - (R_DOOR0 - R_STRIP0)),
    place('R_hi', R_DOOR0, R_DOOR1, DOOR3[0], DOOR3[1]),
    *window('R_hi', _RW5[0], _RW5[1], 1.50, DOOR3[1], R_W56 + SHIFT_R),
    shift('R_hi', R_W56, R_JAMB0, SHIFT_R),
    *window('R_hi', _RW5[0], _RW5[1], 1.40, R_JAMB0 + SHIFT_R, R_JAMB1 + SHIFT_R),
    shift('R_hi', R_JAMB1, 9, SHIFT_R),
    # ---- left wall
    # lower: plain, door L2, plain, rear-axle arch, door L3, rigid rear
    place('L_lo', -0.60, -0.45, PORTAL_R - 0.05, DOORL2[0]),
    place('L_lo', L_W_L2, L_L2_END, DOORL2[0], DOORL2[1]),
    place('L_lo', -0.95, -0.95 + (2.00 + SHIFT_R - DOORL2[1]), DOORL2[1]),
    shift('L_lo', 2.00, DOORL3[0] - SHIFT_R, SHIFT_R),
    place('L_lo', L_W_L2, L_L2_END, DOORL3[0], DOORL3[1]),
    shift('L_lo', DOORL3[1] - SHIFT_R, 9, SHIFT_R),
    # upper: strip, door L2, two raised windows (2nd shortened), door L3, last raised window + rear
    place('L_hi', 1.876, 1.962, PORTAL_R - 0.05, DOORL2[0]),
    place('L_hi', L_W_L2, L_L2_END, DOORL2[0], DOORL2[1]),
    shift('L_hi', L_L2_END, 3.35, DOORL2[1] - L_L2_END),
    *window('L_hi', 3.35, L_P45, 4.00, 3.35 + DOORL2[1] - L_L2_END, DOORL3[0]),
    place('L_mid', 4.00, 4.26, 7.05, 7.31),        # plain black: the window band here carries the rigid's hump
    place('L_hi', L_W_L2, L_L2_END, DOORL3[0], DOORL3[1]),
    place('L_hi', L_P45, 5.30, DOORL3[1]),
    shift('L_hi', DOORL3[1] + (5.30 - L_P45) - SHIFT_R, 9, SHIFT_R),
    # ---- roof: plain roof, a second A/C unit, then the rigid rear roof (vent, hatch, vent)
    place('T', -2.45, -2.05, PORTAL_R - 0.10),
    place('T', -2.05, 1.30, PORTAL_R + 0.30),
    shift('T', PORTAL_R + 0.30 + 3.35 - SHIFT_R, 9, SHIFT_R),
    # ---- interior: low floor at doors 3 and L2, the rigid steps up and the raised rear
    place('C', -2.25, -0.99, PORTAL_R - 0.10, 0.95 + SHIFT_R, xmax=0.55),
    place('C', L_W_L2 - 0.10, L_L2_END + 0.05, DOORL2[0] - 0.10, DOORL2[1] + 0.05, xmin=0.55, nocut=True),
    shift('C', 0.95, 9, SHIFT_R, drop=[_L2_WELL, _L3_SEATS]),
]

# underbody (mi5_chassis): front axle stays, the rigid rear axle (minus differential and
# propeller shaft) becomes the non-driven middle axle, the drive axle and engine go to the rear
_DIFF = (-0.36, 0.36, 2.70, 4.20, 0.30, 1.00, 0.45)   # last value: max part width (keeps the axle beam)
CHASSIS_F = [ident(z, -9, 0.50, long=2.5) for z in 'RLTC'] + \
            [shift(z, 1.30, 4.80, SHIFT_M, long=2.5, drop=[_DIFF]) for z in 'RLTC']
CHASSIS_R = [shift(z, -1.10, 9, SHIFT_R, long=2.5) for z in 'RLTC']
