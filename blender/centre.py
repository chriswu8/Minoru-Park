"""Inside the Minoru Centre for Active Living: lobby and bistro, two 25 m pools, leisure and hot pools, fitness centre, studio and seniors lounge.
The features are the ones the centre lists on its website; how the rooms are arranged is imagined, because no plan was used."""
import math, random, numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
import ground as G, pieces as P
from pieces import add, box, beam, tube, lathe, flat, placed, loose, words, indoor
PI = math.pi; R = random.Random(7); F, W = .03, -.07              # floor, and the surface of every pool
FOLK, LAMPS, POOLS, GREENS = [], [], [], []
DOOR = (-77., -270.7, 2.3, 3.0)                                    # x, middle y, half width, height
NORTH, SOUTH, EAST, WEST = 0., PI, -PI / 2, PI / 2                 # which way somebody faces
def ring(x, y, r, n=28, ry=None): return [(x + r * math.cos(2 * PI * k / n), y + (ry or r) * math.sin(2 * PI * k / n)) for k in range(n)]
def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
LAP, TEACH = rect(-161, -273, -136, -255.4), rect(-161, -251, -136, -237.8)
LEISURE = G.rounded([(-133, -261), (-125, -263), (-117, -261), (-116, -252), (-119, -245), (-117, -238), (-122, -235), (-130, -236), (-133.5, -242), (-131, -250)], 2)
FAMILY, ADULT, PLUNGE = G.rounded(rect(-132, -276.5, -122, -268.5), 2), ring(-118.2, -271.4, 2.1), ring(-118.2, -282.3, 1.5)
def person(act, x, y, face=0., z=F, **k): FOLK.append(dict(act=act, x=round(x, 2), y=round(y, 2), z=round(z, 3), face=round(face, 3), **k))
def slab(poly, holes, z, mat):
    """Flat floor with openings."""
    loops = [[Vector((x, y, 0)) for x, y in q] for q in [poly] + holes]; pts = [v for l in loops for v in l]; T = []
    for a, b, c in tessellate_polygon(loops): u, v = pts[b] - pts[a], pts[c] - pts[a]; T.append((a, b, c) if u.x * v.y - u.y * v.x > 0 else (a, c, b))
    add(mat, [(p.x, p.y, z) for p in pts], T)
def pool(q, deep, name, lanes=0):
    """A tank with a sloping floor, tiled rim and clear water; you float on the surface, so it carries you."""
    q = P.ccw(q); bottom = deep if callable(deep) else lambda x, y: -deep; n = len(q)
    add('pooltile', [(*a, F) for a in q] + [(*a, bottom(*a)) for a in q], [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)])
    pts = [(x, y) for x, y in q]; flat(pts, bottom, 'pooltile') if not lanes else [add('pooltile', [(x0, q[0][1], bottom(x0, 0)), (x1, q[0][1], bottom(x1, 0)), (x1, q[2][1], bottom(x1, 0)), (x0, q[2][1], bottom(x0, 0))], [(0, 1, 2, 3)]) for x0, x1 in zip(np.linspace(q[0][0], q[1][0], 9), np.linspace(q[0][0], q[1][0], 9)[1:])]
    flat(q, W, 'poolwater', solid=True); c = np.mean(q, axis=0); out = [tuple(np.array(a) + (np.array(a) - c) / np.linalg.norm(np.array(a) - c) * .32) for a in q]
    if len(q) == 4: x0, y0, x1, y1 = *np.min(q, axis=0), *np.max(q, axis=0); out = [(a + (.32 if a == x1 else -.32), b + (.32 if b == y1 else -.32)) for a, b in q]
    add('poolrim', [(*a, F + .006) for a in q] + [(*a, F + .006) for a in out], [(k, n + k, n + (k + 1) % n, (k + 1) % n) for k in range(n)]); POOLS.append([[round(a, 2), round(b, 2)] for a, b in q])
def chute(path, r, mat, n=9):
    """Open slide: the lower half of a pipe, with an inside and an outside."""
    p = [Vector(v) for v in path]; V, F = [], []
    for i, c in enumerate(p):
        d = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized(); s = Vector((-d.y, d.x, 0)).normalized(); u = d.cross(s) if d.cross(s).z > 0 else s.cross(d)
        for k in (r, r + .04): V += [tuple(c + s * k * math.cos(PI + PI * j / (n - 1)) + u * (k * math.sin(PI + PI * j / (n - 1)) + r)) for j in range(n)]
    m = 2 * n
    for i in range(len(p) - 1):
        for j in range(n - 1): a, b = i * m + j, (i + 1) * m + j; F += [(a, a + 1, b + 1, b), (a + n, b + n, b + n + 1, a + n + 1)]
        for j in (0, n - 1): a, b = i * m + j, (i + 1) * m + j; F.append((a, b, b + n, a + n) if j == 0 else (a, a + n, b + n, b))
    twice = [f[::-1] for f in F]; add(mat, V, F + twice, smooth=False)
def lane_pool(q, lanes, deep, sign):
    pool(q, deep, sign, lanes); x0, y0, x1, y1 = *q[0], *q[2]; w = (y1 - y0) / lanes
    with loose():
        for k in range(1, lanes):                                 # floating ropes
            y = y0 + k * w
            for i, x in enumerate(np.arange(x0, x1 - .01, .5)): box((x, y - .05, W - .06), (x + .5, y + .05, W + .04), 'red' if x < x0 + 4.9 or x > x1 - 5.1 else ('royal', 'white')[i // 2 % 2])
        for k in range(lanes):                                    # black lines along the bottom, with a T at each end
            y = y0 + (k + .5) * w; X = np.linspace(x0 + 1.5, x1 - 1.5, 9); add('lanemark', [(x, y + s * .13, deep(x, y) + .012) for x in X for s in (-1, 1)], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(8)]); [add('lanemark', [(x - .13, y - .5, deep(x, y) + .014), (x + .13, y - .5, deep(x, y) + .014), (x + .13, y + .5, deep(x, y) + .014), (x - .13, y + .5, deep(x, y) + .014)], [(0, 1, 2, 3)]) for x in (x0 + 1.6, x1 - 1.6)]
            for x, s in ((x0, 1), (x1, -1)): add('lanemark', [(x + s * .012, y - .12, -1.), (x + s * .012, y + .12, -1.), (x + s * .012, y + .12, W - .05), (x + s * .012, y - .12, W - .05)], [(0, 1, 2, 3)[::s]])
    for k in range(lanes): y = y0 + (k + .5) * w; box((x0 - .75, y - .27, F), (x0 - .12, y + .27, .55), 'white'); box((x0 - .78, y - .29, .55), (x0 - .08, y + .29, .61), 'royal'); words(str(k + 1), (x0 - .735, y, .22), (0, -1, 0), .2, 'royal')
def part(a, b, top, mat='render_white', gaps=(), t=.14, z0=F - .05):
    """Inside wall from a to b up to the roof, with openings given as (from, to, height) in metres along it."""
    l = math.dist(a, b); d = ((b[0] - a[0]) / l, (b[1] - a[1]) / l); n = (-d[1] * t / 2, d[0] * t / 2); cuts = sorted({0., l, *[g for q in gaps for g in q[:2]], *np.arange(2, l, 2.5)}); at = lambda s: (a[0] + d[0] * s, a[1] + d[1] * s)
    for s, e in zip(cuts, cuts[1:]):
        if e - s < .01: continue
        g = next((q for q in gaps if q[0] <= (s + e) / 2 <= q[1]), None); lo = g[2] if g else z0; p, q = at(s), at(e); V = [(x + k * n[0], y + k * n[1], z) for k in (1, -1) for (x, y), zz in ((p, top(*p)), (q, top(*q))) for z in (lo, zz)]
        add(mat, V, [(2, 0, 1, 3), (4, 6, 7, 5), (0, 4, 5, 1), (6, 2, 3, 7), (0, 2, 6, 4), (1, 5, 7, 3)])
    if mat == 'clear':
        for s in cuts:
            if not any(q[0] < s < q[1] for q in gaps): x, y = at(s); beam((x, y, z0), (x, y, top(x, y)), .07, .18, 'darkmetal', solid=False)
def table(x, y, chairs=4, r=.42, sit=0):
    lathe([(0, .72), (r, .72), (r, .75), (0, .75)], (x, y, F), 'wood', 20); tube([(x, y, F), (x, y, F + .72)], .035, 'darkmetal'); lathe([(.24, 0), (.24, .03), (0, .04)], (x, y, F), 'darkmetal', 14); a0 = R.random() * PI
    for k in range(chairs):
        a = a0 + 2 * PI * k / chairs; cx, cy = x + math.cos(a) * (r + .42), y + math.sin(a) * (r + .42); face = a + PI / 2; chair(cx, cy, face, ('teal', 'orange', 'lime')[int(x) % 3])
        if k < sit: person('sit', cx, cy, face, wear='street')
def chair(x, y, face, mat='teal'):
    with placed(face, x, y, F): box((-.22, -.22, .41), (.22, .22, .45), mat); box((-.21, -.25, .52), (.21, -.21, .84), mat); [beam((a * .19, b * .19, 0), (a * .19, b * .19, .42), .025, .025, 'steel') for a in (-1, 1) for b in (-1, 1)]; [beam((a * .19, -.22, .42), (a * .19, -.23, .82), .025, .025, 'steel') for a in (-1, 1)]
def sofa(x, y, face, w=2., mat='teal'):
    with placed(face, x, y, F): box((-w / 2, -.38, 0), (w / 2, .40, .43), mat); box((-w / 2, -.52, 0), (w / 2, -.30, .86), mat); [box((s * w / 2 - .1, -.5, 0), (s * w / 2 + .1, .4, .62), mat) for s in (-1, 1)]
def sign(s, x, y, z, along, h, mat='white', back='royal', hung=True):
    """Board with raised letters on the side you read, hung from the roof on two rods."""
    a = np.array(along, float); n = (a[1], -a[0]); l = len(s) * h * .82 / 2 + .25; p, q = (x - a[0] * l, y - a[1] * l), (x + a[0] * l, y + a[1] * l); add(back, [(u + n[0] * k, v + n[1] * k, zz) for k in (-.04, .04) for u, v in (p, q) for zz in (z - .14, z + h + .14)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 2, 6, 4), (1, 5, 7, 3), (0, 4, 5, 1), (2, 3, 7, 6)], solid=False); words(s, (x + n[0] * .03, y + n[1] * .03, z), along, h, mat)
    if hung: [beam((x + a[0] * l * k, y + a[1] * l * k, z + h + .1), (x + a[0] * l * k, y + a[1] * l * k, TOP[0](x + a[0] * l * k, y + a[1] * l * k) + .1), .025, .025, 'darkmetal', solid=False) for k in (-.8, .8)]

# ------------------------------------------------------------------ rooms
def pools(top):
    deep = lambda x, y: -1.2 - 2.3 * max(0, min(1, (-142 - x) / 11)); lane_pool(LAP, 8, deep, 'LAP POOL'); lane_pool(TEACH, 6, lambda x, y: -1.2 - .3 * (x + 161) / 25, 'TEACH POOL')
    pool(LEISURE, lambda x, y: -.16 - 1.0 * max(0, min(1, (-238 - y) / 14)), 'LEISURE POOL'); pool(FAMILY, 1.05, 'FAMILY HOT POOL'); pool(ADULT, 1.05, 'ADULT HOT POOL'); pool(PLUNGE, 1.2, 'POLAR PLUNGE')
    for x0, y0, x1, y1 in ((-131.6, -276.1, -122.4, -275.7), (-131.6, -269.3, -122.4, -268.9)): box((x0, y0, -1.05), (x1, y1, -.5), 'pooltile')          # benches under water
    # climbing wall, diving board and drop slide along the deep west end of the lap pool
    V = [(-162.0, -262, F), (-162.0, -258.4, F), (-160.9, -258.4, 5.0), (-160.9, -262, 5.0), (-162.3, -262, F), (-162.3, -258.4, F), (-162.3, -258.4, 5.0), (-162.3, -262, 5.0)]; add('render_grey', V, [(0, 1, 2, 3), (5, 4, 7, 6), (1, 5, 6, 2), (4, 0, 3, 7), (3, 2, 6, 7)])
    with loose():
        for k in range(46): v = R.random(); y = R.uniform(-261.8, -258.6); z = .4 + 4.4 * v; x = -162 + 1.1 * (z - F) / 4.97; lathe([(0, -.05), (.09, 0), (.05, .06), (0, .07)], (x + .02, y, z), R.choice(('orange', 'lime', 'yellow', 'pink', 'sky')), 7)
    box((-163.4, -266.35, F), (-162.2, -265.65, .95), 'steel'); box((-163.5, -266.25, .95), (-159.4, -265.75, 1.02), 'sky'); [tube([(-163.3, y, F), (-163.3, y, 1.9), (-161.6, y, 1.9), (-161.6, y, .95)], .025, 'steel') for y in (-266.37, -265.63)]
    for k in range(4): box((-164.0 + .15 * k, -266.3, F), (-163.4, -265.7, .22 * (k + 1)), 'steel')
    chute([(-162.6, -271, 2.45), (-161.7, -271, 2.15), (-160.9, -271, 1.72), (-160.2, -271, 1.5), (-159.6, -271, 1.46)], .40, 'lime'); box((-164.6, -271.7, 2.35), (-162.6, -270.3, 2.45), 'steel'); [tube([(x, y, F), (x, y, 3.4)], .04, 'steel') for x in (-164.5, -162.7) for y in (-271.6, -270.4)]; [tube([(-164.5, y, 3.4), (-162.7, y, 3.4)], .025, 'steel') for y in (-271.6, -270.4)]; [beam((-163.8, -270.2 + .26 * (9 - k), .02 + .26 * k), (-162.9, -270.2 + .26 * (9 - k), .02 + .26 * k), .25, .05, 'steel') for k in range(1, 10)]; [beam((x, -267.8, F), (x, -270.3, 2.4), .05, .14, 'steel') for x in (-163.8, -162.9)]
    # leisure pool: spray posts, a tipping bucket, a small double slide and the island of the river run
    lathe([(0, -1.2), (2.0, -1.2), (2.0, F), (1.85, F + .04), (0, F + .04)], (-124.5, -254.6, 0), 'pooltile', 26); lathe([(.32, 0), (.28, 1.3), (.9, 1.7), (1.0, 1.75), (0, 1.8)], (-124.5, -254.6, F), 'lime', 18)
    tube([(-120.4, -240.6, -.3), (-120.4, -240.6, 4.0), (-121.6, -240.6, 4.0)], .09, 'royal'); lathe([(0, 0), (.36, .02), (.5, .85), (.46, .85), (.34, .06), (0, .06)], (-122.0, -240.6, 2.95), 'red', 18); beam((-122.6, -240.6, 3.55), (-121.4, -240.6, 3.55), .06, .06, 'royal'); beam((-121.55, -240.6, 3.5), (-121.55, -240.6, 4.05), .06, .06, 'royal'); SPRAY.append([-122.0, -240.6, .1, 1, .8])
    for x, y, m in ((-127.5, -238.6, 'orange'), (-129.8, -241.2, 'sky')): tube([(x, y, -.6), (x, y, 1.9), (x + .3, y, 2.2), (x + .7, y, 2.05)], .06, m); lathe([(0, 0), (.22, .02), (.05, .12), (0, .14)], (x + .75, y, 1.9), m, 12); SPRAY.append([x + .75, y, .05, 1, .3])
    for s in (0, .75): chute([(-134.2, -245.2 + s, 1.36), (-133.6, -245.2 + s, 1.25), (-132.8, -245.2 + s, .62), (-132.0, -245.2 + s, .06), (-131.4, -245.2 + s, -.03)], .34, ('yellow', 'orange')[s > 0])
    box((-135.3, -245.6, F), (-134.2, -244.1, 1.35), 'sky'); [box((-135.3, -244.1 + .28 * k, F), (-134.2, -243.82 + .28 * k, 1.35 - .22 * (k + 1)), 'sky') for k in range(5)]
    SPRAY.append([-126.8, -272.5, W, 1, 1.4])
    # steam room and two saunas
    top2 = lambda x, y: 2.6
    for k, (n, m) in enumerate((('STEAM', 'pooltile'), ('QUIET SAUNA', 'spruce'), ('SOCIAL SAUNA', 'spruce'))):
        x = -133 + 6 * k; part((x, -288.6), (x + 6, -288.6), top2, 'clear', [(2.4, 3.6, 2.1)]); part((x, -293.6), (x, -288.6), top2, m); part((x + 6, -293.6), (x + 6, -288.6), top2, m, t=.12); box((x, -293.8, 2.6), (x + 6.05, -288.42, 2.75), m); [box((x + .1, -293.7, F), (x + 5.9, -292.9 + .75 * j, .9 - .45 * j), m) for j in (0, 1)]; sign(n, x + 3, -288.42, 2.33, (-1, 0, 0), .16, 'white', 'darkmetal', hung=False); person('sit', x + 1.2, -292.6, NORTH, z=.45 + F, wear='swim'); person('sit', x + 4.4, -292.6, NORTH, z=.45 + F, wear='swim')
    # guards, benches, hooks for the rings, and a seating stand
    for x, y, f in ((-148.5, -253.2, SOUTH), (-134.8, -235, 2.2), (-134.3, -279.5, .5), (-114.8, -243, WEST)):
        with placed(f, x, y, 0): box((-.32, -.3, 1.32), (.32, .3, 1.37), 'white'); box((-.32, -.34, 1.37), (.32, -.29, 1.95), 'white'); [beam((a * .42, b * .5, F), (a * .3, b * .28, 1.34), .05, .05, 'white') for a in (-1, 1) for b in (-1, 1)]; [beam((-.36, .42 - .03 * j, .35 + .32 * j), (.36, .42 - .03 * j, .35 + .32 * j), .05, .04, 'white') for j in range(3)]
        person('sit', x, y, f, z=1.37 - .47, wear='guard')
    for j in range(4): box((-147.5, -289.4 - 1. * j, F), (-135, -288.4 - 1. * j, .42 * (j + 1)), 'concrete'); box((-147.5, -288.9 - 1. * j, .42 * (j + 1)), (-135, -288.45 - 1. * j, .42 * (j + 1) + .05), 'spruce')
    for x, j in ((-146, 0), (-144.9, 0), (-141, 1), (-138.2, 2), (-137, 2), (-143.5, 3)): person('sit', x, -288.68 - j, NORTH, z=.42 * (j + 1) + .05 - .47, wear='street')
    for x, y, a in ((-164.4, -247, 0), (-164.4, -242, 0)): box((x - .22, y - 1.1, .42), (x + .22, y + 1.1, .48), 'glulam'); [box((x - .18, y + s, F), (x + .18, y + s + .08, .42), 'steel') for s in (-.95, .87)]
    sign('LAP POOL  28 C', -156.5, -275.95, 2.6, (-1, 0, 0), .4); sign('TEACH POOL  30 C', -148.5, -231.68, 2.6, (1, 0, 0), .4)
    # people in the water: some swim lengths, others stay near one spot
    for k in range(7):
        for j in range(1 + (k in (1, 2, 5))): y = -273 + 2.2 * (k + .5); person('swim', -150, y + .5, wear='swim', x0=-160, x1=-137, v=round(1.05 + .09 * k + .05 * j, 2), at=round(R.random() * 40, 1))
    for k in (0, 1, 5): person('swim', -150, -251 + 2.2 * (k + .5) + .5, wear='swim', x0=-160, x1=-137, v=round(.95 + .08 * k, 2), at=round(R.random() * 40, 1))
    for x, y in ((-157, -245.4), (-154, -243.0), (-151, -245.5), (-148, -243.1), (-145, -245.4), (-142, -243.0)): person('stand_water', x, y, NORTH, z=-1.24, wear='swim')      # aqua exercise class
    person('stand', -149.5, -236.9, SOUTH, wear='guard')
    for x, y, f in ((-125, -259.6, 1), (-119.5, -255, 2.6), (-128.4, -251, 4.4), (-121.6, -248.4, .4)): person('stand_water', x, y, f, z=-1.1, wear='swim')
    person('tread', -157.4, -256.6, 2.2, z=W, wear='swim')
    for x, y, f in ((-130.4, -275.9, NORTH), (-127.6, -275.9, NORTH), (-124, -275.9, NORTH), (-129, -269.1, SOUTH), (-125.4, -269.1, SOUTH)): person('sit', x, y, f, z=-.97, wear='swim')
    for a in (.5, 2.4, 4.4): person('sit', -118.2 + 1.55 * math.cos(a), -271.4 + 1.55 * math.sin(a), a + PI / 2, z=-.95, wear='swim'); 
    lathe([(1.3, -1.05), (1.3, -.48), (2.12, -.48)], (-118.2, -271.4, 0), 'pooltile', 28)
    person('stand', -160.2, -266, EAST, z=1.02, wear='swim'); person('stand', -121.9, -238.2, SOUTH, z=-.13, wear='swim'); person('stand', -135.1, -263.5, WEST, wear='swim')
def lobby(top):
    box((-93.6, -272.5, F), (-92.7, -264.5, 1.08), 'spruce'); box((-93.8, -272.7, 1.08), (-92.5, -264.3, 1.14), 'white'); box((-93.2, -272.5, F), (-92.65, -264.5, .12), 'darkmetal'); words('RECEPTION', (-92.68, -268.5, .5), (0, 1, 0), .32, 'white')
    for y in (-270.6, -266.4): person('stand', -94.4, y, EAST, wear='guard'); box((-93.4, y + .5, 1.14), (-93.3, y + 1.0, 1.5), 'black')
    # bistro
    box((-107.5, -262.9 + .9, F), (-99, -262.9 + 1.7, 1.05), 'orange'); box((-107.7, -262.1, 1.05), (-98.8, -261.05, 1.1), 'wood'); box((-107.5, -262.8, F), (-103.5, -262.4, 2.2), 'steel'); box((-102.8, -262.95, .9), (-99.2, -262.4, 1.6), 'darkmetal'); sign('MINORU BISTRO', -103.2, -262.75, 2.75, (-1, 0, 0), .42, 'white', 'orange'); person('stand', -101.5, -262.25 + .02, NORTH, wear='guard'); lathe([(0, 0), (.1, 0), (.1, .32), (0, .34)], (-105, -261.6, 1.1), 'steel', 10); box((-102.6, -261.8, 1.1), (-101.6, -261.3, 1.45), 'clear')
    for x, y, n in ((-104.5, -257.2, 2), (-100.6, -254.4, 3), (-96.2, -257.4, 1), (-92, -253.6, 2), (-87.6, -257, 0), (-84, -252.8, 2)): table(x, y, 4, sit=n)
    for x, y in ((-99.9, -260), (-98.7, -260)): person('stand', x, y, SOUTH, wear='street')
    # waiting corner, planters, lockers of trophies
    sofa(-83, -291.6, NORTH, 2.6, 'teal'); sofa(-79.4, -291.2, NORTH, 2.6, 'orange'); sofa(-79.2, -286, WEST, 2.4, 'lime'); person('sit', -83.4, -291.45, NORTH, wear='street', z=F - .03); person('sit', -79.4, -286.4, WEST, wear='street', z=F - .03); lathe([(0, .38), (.55, .38), (.55, .42), (0, .42)], (-82.2, -288.8, F), 'wood', 22); tube([(-82.2, -288.8, F), (-82.2, -288.8, .4)], .05, 'darkmetal')
    box((-97.8, -292.5, F), (-97.3, -283, .5), 'glulam'); box((-97.75, -292.4, .5), (-97.35, -283.1, 2.2), 'clear'); [lathe([(.09, 0), (.03, .08), (.03, .16), (.11, .34), (.10, .34), (0, .2)], (-97.55, y, .5), 'yellow', 12) for y in np.arange(-291.8, -283.2, 1.3)]
    sign('POOLS + CHANGE ROOMS', -97.86, -276, 2.75, (0, 1, 0), .34); sign('FITNESS CENTRE', -89, -294.85, 3.0, (-1, 0, 0), .42); sign('SENIORS CENTRE', -110.8, -246.2, 3.1, (1, 0, 0), .3, 'white', 'teal')
    for x, y in ((-97.2, -281), (-97.2, -264.6), (-79, -276), (-79, -262), (-94, -248.6), (-107.4, -249)): lathe([(0, 0), (.30, 0), (.40, .62), (.34, .62), (.32, .5), (0, .5)], (x, y, F), 'white', 20); GREENS.append((x, y, .5))
    # change rooms: lockers and doors along the passage
    for s, y in ((1, -278.), (-1, -274.)):
        part((-113, y), (-98, y), top, 'pooltile')
        for k, x in enumerate(np.arange(-112.4, -98.9, 1.)):
            if k in (4, 9): box((x + .02, y - .09 * -s, F), (x + .98, y + .13 * s, 2.1), 'royal' if k == 4 else 'teal'); lathe([(0, 0), (.03, 0), (.03, .1), (0, .1)], (x + .85, y + .16 * s, 1.), 'steel', 8); continue
            box((x + .02, y + .05 * s, F), (x + .98, y + .45 * s, 1.95), ('sky', 'royal', 'teal')[k % 3]); box((x + .48, y + .44 * s, F + .05), (x + .52, y + .465 * s, 1.9), 'darkmetal', solid=False); box((x + .02, y + .44 * s, .98), (x + .98, y + .465 * s, 1.0), 'darkmetal', solid=False)
    person('walk', -100, -276, wear='swim', x0=-119, x1=-99, v=1.05, at=3., path='x'); person('walk', -86, -262, wear='street', x0=-98, x1=-79, v=1.2, at=9., path='x')
def gym(top):
    edge = lambda y: -82.3 - 6.2 * (-311.2 - y) / 34.8; turn = EAST + math.atan2(6.2, 34.8)
    for k in range(10):                                            # treadmills look out over the track
        y = -314.2 - 2.35 * k; x = edge(y) - 2.5
        with placed(turn, x, y, F): box((-.40, -.95, 0), (.40, .85, .13), 'darkmetal'); box((-.27, -.92, .13), (.27, .70, .16), 'tyre'); [beam((s * .37, .72, .1), (s * .37, .88, 1.22), .07, .09, 'darkmetal') for s in (-1, 1)]; [beam((s * .37, .84, 1.02), (s * .37, .25, 1.0), .05, .05, 'steel') for s in (-1, 1)]; box((-.42, .80, 1.18), (.42, .96, 1.42), 'black'); box((-.2, .785, 1.24), (.2, .80, 1.38), 'screen', solid=False)
        if k not in (2, 6): v = (1.5, 3.4, 0, 2.9, 1.3, 3.8, 0, 1.6, 3.1, 2.2)[k]; person('walk', x, y, turn, z=F + .165, wear='gym', v=v, still=1)
    for k in range(8):                                             # exercise bikes behind them
        y = -315.4 - 2.4 * k; x = edge(y) - 6.2
        with placed(turn, x, y, F): box((-.06, -.7, 0), (.06, .72, .09), 'darkmetal'); box((-.28, -.72, 0), (.28, -.62, .06), 'darkmetal'); box((-.28, .62, 0), (.28, .72, .06), 'darkmetal'); beam((0, -.12, .05), (0, -.19, .84), .08, .07, 'darkmetal'); box((-.11, -.33, .82), (.11, -.02, .88), 'black'); beam((0, .1, .08), (0, .1, .42), .10, .12, 'red'); box((-.05, .1, .15), (.05, .52, .55), 'red'); beam((0, .46, .1), (0, .50, 1.12), .07, .08, 'darkmetal'); beam((-.24, .46, 1.08), (.24, .46, 1.08), .04, .04, 'black'); box((-.13, .50, 1.12), (.13, .55, 1.32), 'black')
        if k not in (1, 5): person('bike', x, y, turn, wear='gym', rate=round(R.uniform(.9, 1.5), 2))
    for k in range(4):                                             # rowing machines
        x, y = -99.6 + 2.0 * k, -300.6
        with placed(NORTH, x, y, F): box((-.05, -1.0, .26), (.05, .62, .32), 'steel'); box((-.2, -1.05, 0), (.2, -.98, .28), 'darkmetal'); box((-.2, .55, 0), (.2, .62, .28), 'darkmetal'); box((-.16, .60, .05), (.16, .98, .62), 'black'); [box((s * .13 - .06, .36, .13), (s * .13 + .06, .50, .30), 'darkmetal') for s in (-1, 1)]
        if k != 2: person('row', x, y, NORTH, wear='gym', rate=round(R.uniform(.42, .55), 2))
    # free weights: racks, dumbbells, benches, two squat racks
    for x in (-103.6,):
        for h in (.35, .75, 1.12): box((x - .25, -335, F + h), (x + .25, -325, F + h + .05), 'darkmetal')
        [box((x - .22, y - .04, F), (x + .22, y + .04, 1.2), 'darkmetal') for y in (-335, -331.6, -328.3, -325)]
        with loose():
            for h in (.40, .80, 1.17):
                for y in np.arange(-334.6, -325.2, .55): tube([(x - .17, y, F + h + .10), (x + .17, y, F + h + .10)], .02, 'steel', 6); [tube([(x + s * .16, y, F + h + .10), (x + s * .07, y, F + h + .10)], .085, 'black', 8) for s in (-1, 1)]
    for y in (-333, -329.5, -326): box((-101.1, y - .16, .40), (-99.7, y + .16, .50), 'black'); [box((x, y - .2, F), (x + .08, y + .2, .42), 'steel') for x in (-101.0, -99.9)]
    for k, y in enumerate((-321, -317.2)):
        x = -102.6
        [box((x + a - .04, y + b - .04, F), (x + a + .04, y + b + .04, 2.35), 'red') for a in (-.6, .6) for b in (-.7, .7)]; [box((x - .64, y + b - .04, 2.3), (x + .64, y + b + .04, 2.38), 'red') for b in (-.7, .7)]; box((x - 1., y - 1.2, F), (x + 1.4, y + 1.2, F + .02), 'tyre')
        person('squat', x + .1, y, EAST, wear='gym', z=F + .02, hold='bar', rate=.8 + .2 * k)
    person('curl', -98.6, -332.2, WEST, wear='gym', hold='bells'); person('press', -98.4, -328.6, WEST, wear='gym', hold='bells'); person('curl', -98.4, -324.8, WEST, wear='gym', hold='bells', rate=.8)
    # cable and circuit stations down the middle
    for k in range(2):
        x, y = -96.2, -314.0 - 3.6 * k
        [box((x + s * 1.1 - .12, y - .2, F), (x + s * 1.1 + .12, y + .2, 2.3), 'darkmetal') for s in (-1, 1)]; box((x - 1.2, y - .08, 2.2), (x + 1.2, y + .08, 2.32), 'darkmetal'); [box((x + s * 1.1 - .09, y - .24, .2), (x + s * 1.1 + .09, y + .24, 1.1), 'steel') for s in (-1, 1)]
    for x, y in ((-90, -300.4), (-86.4, -302.6), (-82.6, -300.2), (-79.4, -304)): box((x - .35, y - .95, F), (x + .35, y + .95, F + .015), R.choice(('teal', 'purple', 'lime')))
    person('yoga', -90, -300.4, EAST, wear='gym', z=F + .015); person('yoga', -82.6, -300.2, EAST, wear='gym', z=F + .015, rate=1.1); [lathe([(0, 0), (.2, .06), (.32, .32), (.2, .58), (0, .64)], (x, -297.0, F), m, 16) for x, m in ((-81, 'sky'), (-80, 'orange'), (-79, 'purple'))]
    person('stand', -88.6, -306.6, NORTH, wear='guard')
def studio(top):
    M = ('purple', 'teal', 'sky', 'pink')
    for i in range(4):
        for j in range(3): x, y = -122.6 + 4.2 * i, -326.5 + 4.6 * j; box((x - .35, y - .95, F), (x + .35, y + .95, F + .015), M[(i + j) % 4]); (i, j) != (1, 0) and person('yoga', x, y, NORTH, wear='gym', z=F + .015, step=round(.004 * ((i * 3 + j) % 4), 3), rate=1.)
    box((-117.1, -311.6, F), (-116.2, -309.5, F + .015), 'orange'); person('yoga', -116.6, -310.6, SOUTH, wear='guard', z=F + .015, rate=1.); box((-126, -295.28, .3), (-107, -295.15, 2.4), 'mirror'); sign('STUDIO', -104.3, -310, 2.75, (0, 1, 0), .34)
def seniors(top):
    x = -149.6; box((x - .4, -224, F), (x + .5, -217, 1.3), 'stone'); box((x - .4, -222.6, 1.3), (x + .4, -218.4, 4.6), 'stone'); box((x + .5, -221.8, .35), (x + .52, -219.2, 1.05), 'black'); [lathe([(.16, 0), (.12, .2), (0, .5)], (x + .62, y, .38), 'fire', 7, solid=False) for y in (-221.2, -220.8, -220.3, -219.9)]; box((x + .5, -222, .3), (x + .8, -219, .38), 'stone')
    for y, f in ((-224.4, NORTH), (-216.6, SOUTH)): sofa(-145.4, y, f, 2.6, 'brown'); [person('sit', -145.4 + d, y + (.12 if f == NORTH else -.12), f, wear='street', z=F - .03) for d in ((-.6, .6) if f == NORTH else (.3,))]
    sofa(-141.2, -220.5, WEST, 3.0, 'teal'); person('sit', -141.35, -219.8, WEST, wear='street', z=F - .03); box((-146, -221.3, F), (-144.4, -219.7, .4), 'wood'); sign('FIRESIDE LOUNGE', -141, -231.3, 2.9, (-1, 0, 0), .3, 'white', 'teal')
    for x, y, n in ((-134.5, -226, 4), (-134.5, -217.5, 3), (-128, -221.8, 4), (-121.5, -226.4, 2), (-121.5, -217.4, 4), (-115.4, -221.6, 0)): table(x, y, 4, .55, n)
    box((-106.5, -222.6, .55), (-103.8, -217.6, .82), 'greenmetal'); [box((a, b, F), (a + .16, b + .16, .56), 'wood') for a in (-106.4, -104.06) for b in (-222.5, -217.86)]; [box(q[0], q[1], 'wood') for q in (((-106.7, -222.8, .72), (-106.45, -217.4, .9)), ((-103.85, -222.8, .72), (-103.6, -217.4, .9)), ((-106.7, -222.8, .72), (-103.6, -222.55, .9)), ((-106.7, -217.65, .72), (-103.6, -217.4, .9)))]; person('stand', -107.6, -219.4, EAST, wear='street'); person('stand', -102.7, -221.2, WEST, wear='street')
    with loose(): [lathe([(0, 0), (.022, .01), (.03, .03), (.022, .05), (0, .06)], (-105.2 + R.uniform(-1, 1), -220 + R.uniform(-2, 2), .82), R.choice(('red', 'yellow', 'white', 'royal')), 8) for _ in range(9)]
    for x in np.arange(-136, -112, 4.): box((x, -212.1, F), (x + 2.2, -211.7, .8), 'wood'); [box((x + .1 + .26 * j, -212.05, .8), (x + .3 + .26 * j, -211.8, 1.05 + .04 * (j % 3)), ('red', 'teal', 'yellow', 'royal')[j % 4]) for j in range(8)]

SPRAY, TOP = [], [None]
def build(q, z):
    """q: outline of the building, z: height of the roof above a spot."""
    top = lambda x, y: z(x, y) - .46; inner = G.inner(q, .25); isin = lambda x, y: G.within(np.array([(x, y)]), np.array(q))[0]
    TOP[0] = top
    with indoor():
        # floors
        hall = [(-165.35, -231.5), (-165.35, -276.1), (-149.05, -276.55), (-149.35, -294.35), (-113, -295), (-113, -231.5)]; slab(q, [P.ccw(p)[::-1] for p in (LAP, TEACH, LEISURE, FAMILY, ADULT, PLUNGE)], F, 'floortile')
        wing = [(-104.5, -295), (-73.4, -291.35), (-74.45, -311.55), (-82.35, -311.15), (-88.55, -345.9), (-104.5, -343.3)]; flat(wing, F + .004, 'gymfloor'); flat([(-126.4, -295), (-104.5, -295), (-104.5, -343.3), (-130.6, -338.9), (-130.1, -334.3)], F + .004, 'floorwood'); flat([(-150.8, -231.5), (-108.8, -231.5), (-94.45, -231.5), (-94.25, -209), (-150.3, -211.9)], F + .004, 'floorwood')
        # inside walls
        part((-113, -295), (-113, -231.5), top, 'clear', [(17, 21, 2.7), (43.6, 47, 2.7)]); part((-98, -295), (-98, -263), top, 'render_white', [(17, 21, 2.7)]); part((-113, -263), (-98, -263), top); part((-165.3, -231.5), (-108.7, -231.5), top, 'render_white', [(52.6, 56.2, 2.7)])
        part((-126.2, -295.1), (-73.6, -295.1), top, 'render_white', [(34, 40.5, 2.9)]); part((-104.5, -344), (-104.5, -295.1), top, 'clear', [(32, 36, 2.7)])
        pools(top); lobby(top); gym(top); studio(top); seniors(top)
        # timber beams under the roof, with lamps beneath them
        with loose():
            for x in np.arange(-162.5, -75, 5.):
                run = []; ys = np.arange(-346, -208.4, 1.25)
                for y in list(ys) + [None]:
                    if y is not None and isin(x, y) and isin(x + .15, y) and isin(x - .15, y): run.append(y); continue
                    if len(run) > 2:
                        [beam((x, a, z(x, a) - .69), (x, b, z(x, b) - .69), .22, .5, 'spruce') for a, b in zip(run, run[1:])]
                        for y2 in run[2:-1:5]: h = z(x, y2) - .93; box((x - .11, y2 - 1.0, h - .10), (x + .11, y2 + 1.0, h + .02), 'lamp')
                    run = []
        for x, y in ((-155, -266), (-142, -266), (-155, -244), (-142, -244), (-141, -285), (-125, -249), (-125, -282), (-120, -266), (-103, -254), (-88, -254), (-88, -270), (-88, -287), (-105.5, -276), (-110.8, -240), (-96, -304), (-82, -302), (-96, -320), (-91, -334), (-116, -304), (-116, -322), (-116, -335), (-141, -221), (-125, -221), (-104, -221)): LAMPS.append([x, y, round(z(x, y) - 1.6, 2)])
def extra():
    return dict(pools=POOLS, folk=FOLK, lamps=LAMPS, centre=dict(rooms=[[-166, -295.2, -73, -231.4], [-131.5, -346.2, -73, -295.0], [-151.5, -231.6, -94, -208.5]], floor=F, water=W))
