"""The places people know: lakes, chapel and garden, library, sports centre, arenas, track, courts, fields and car parks."""
import math, random, numpy as np
import layout as L, ground as G, pieces as P, props as K, centre
from pieces import add, box, beam, tube, lathe, flat, walls, plate, placed, loose, words, surface
PI = math.pi; R = random.Random(5); B = {i: (t, p) for i, t, p in L.buildings}
CHAPEL, MCAL, ARENA, LIB, THEATRE, STAND, CLUB, ANNEX = 128135092, 30594195, 30594192, 30590078, 30594144, 263883256, 128135829, 255867327; HERO = {CHAPEL, MCAL, ARENA, LIB, THEATRE, STAND, CLUB, 255867323, 255867326, 1026251063, 1568972686}
ground = lambda x, y: float(G.height([(x, y)])[0]); low = lambda x, y, r=.6: min(ground(x + a, y + b) for a, b in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r))); GREEN = []
def dry(x, y, gap=1.9):
    """The same spot, moved back from the water if it is too near the lake."""
    for _ in range(80):
        q = np.array([(x, y)]); d = G.seg_dist(q, L.LAKE)[0]; wet = G.within(q, L.LAKE)[0]
        if not wet and d > gap: break
        g = np.array([G.seg_dist(q + e, L.LAKE)[0] - d for e in ((.05, 0), (0, .05))]); g = g / (np.linalg.norm(g) + 1e-9) * (-.1 if wet else .1); x, y = x + g[0], y + g[1]
    return x, y
def clear(x, y, gap=.9):
    """Is this spot off every path, with some room to spare?"""
    q = np.array([(x, y)]); return all(G.seg_dist(q, p, False)[0] > w / 2 + gap for _, _, p, w in L.paths if min(abs(p[0][0] - x), abs(p[-1][0] - x)) < 260)
# extra shrubs: [name, x, y, z, turn, size, tint]
def shrub(n, x, y, s=1., z=None, tint=None):
    if z is None and not clear(x, y): return
    GREEN.append([n, round(x, 2), round(y, 2), round((ground(x, y) if z is None else z) - .04, 2), round(R.uniform(0, 6.28), 2), round(s * R.uniform(.88, 1.12), 2), tint or [round(R.uniform(.85, 1.15), 2)] * 3])
def hedge(p, w, h, name='hedge', gap=.75):
    for a, b in zip(p, p[1:]):
        l = math.dist(a, b); n = max(1, round(l / gap)); nx, ny = -(b[1] - a[1]) / l, (b[0] - a[0]) / l; m = max(1, round(w / gap))
        for i in range(n):
            for j in range(m): t = (i + .5) / n; o = ((j + .5) / m - .5) * w; shrub(name, a[0] + (b[0] - a[0]) * t + nx * o, a[1] + (b[1] - a[1]) * t + ny * o, h)
        for i in range(n):
            u, v = ((a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in (i, i + 1))
            if clear((u[0] + v[0]) / 2, (u[1] + v[1]) / 2, w * .4 + .5): beam((*u, ground(*u) + h * .31), (*v, ground(*v) + h * .31), w * .48, h * .62, 'hedgecore')

# ------------------------------------------------------------------ the lakes
def rail(p, z, h=1.05):
    for a, b in zip(p, p[1:]):
        l = math.dist(a, b); n = max(1, round(l / 1.8)); q = lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        for i in range(n + 1): beam((*q(i / n), z), (*q(i / n), z + h), .05, .05, 'darkmetal', solid=False)
        beam((*a, z + h), (*b, z + h), .09, .045, 'wood', solid=False); m = max(1, round(l / .12)); add('darkmetal', [(*q((i + s) / m), z + e) for i in range(m) for s, e in ((.0, .1), (.13, .1), (.13, h - .04), (.0, h - .04))], [(4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3) for i in range(m)] + [(4 * i + 3, 4 * i + 2, 4 * i + 1, 4 * i) for i in range(m)], solid=False); beam((*a, z + .1), (*b, z + .1), .03, .03, 'darkmetal', solid=False)
        WALL.append((a, b, z, h))
DECKS = []; WALL = []                                       # unseen barriers for the game
def side(p, d):
    """Line running beside p at distance d (left is positive), corners mitred."""
    out = []
    for i, q in enumerate(p):
        a = p[max(i - 1, 0)]; b = p[min(i + 1, len(p) - 1)]; u = np.array(q) - a if i else np.array(b) - q; v = np.array(b) - q if i < len(p) - 1 else u; u = u / np.linalg.norm(u); v = v / np.linalg.norm(v); n = np.array([-u[1] - v[1], u[0] + v[0]]); n /= np.linalg.norm(n); k = d / max(.35, float(n @ np.array([-u[1], u[0]]))); out.append((q[0] + n[0] * k, q[1] + n[1] * k))
    return out
def deck(p, w, z=.10, rails=(1, 1), curb=True):
    # always clear of the ground beneath, or grass and planks fight for the same place
    a, b = side(p, w / 2), side(p, -w / 2); q = [tuple(np.array(u) + (np.array(v) - u) * t) for s in (a, p, b) for u, v in zip(s, s[1:]) for t in np.linspace(0, 1, 12)]; top = max(ground(*u) for u in q); print('deck', [round(v) for v in p[0]], 'at', z, 'ground', round(top, 2)); z = max(z, top + .06); DECKS.append((p, w, z))
    for i in range(len(p) - 1):
        q = [b[i], b[i + 1], a[i + 1], a[i]]; l = math.dist(p[i], p[i + 1]); uv = [(0, 0), (w / 2.4, 0)]; m = lambda t: (0, 0); add('deck', [(*v, z) for v in q], [(0, 1, 2, 3)], uv=[(0, 0), (0, l / 2.4), (w / 2.4, l / 2.4), (w / 2.4, 0)]); add('wood', [(*v, z - .22) for v in q], [(3, 2, 1, 0)])
        for u, v in ((b[i], b[i + 1]), (a[i + 1], a[i])): add('wood', [(*u, z - .32), (*v, z - .32), (*v, z), (*u, z)], [(0, 1, 2, 3)])
        for t in np.arange(.5, l, 3.): x, y = p[i][0] + (p[i + 1][0] - p[i][0]) * t / l, p[i][1] + (p[i + 1][1] - p[i][1]) * t / l; [tube([(x + s * (a[i][0] - p[i][0]) * .8, y + s * (a[i][1] - p[i][1]) * .8, -1.9), (x + s * (a[i][0] - p[i][0]) * .8, y + s * (a[i][1] - p[i][1]) * .8, z - .2)], .12, 'wood', 7) for s in (-1, 1)]
    for on, s in zip(rails, (a, b)):
        s2 = side(p, (w / 2 - .06) * (1 if s is a else -1))
        if on: rail(s2, z)
        elif curb: [beam((*u, z + .07), (*v, z + .07), .14, .14, 'wood') for u, v in zip(s2, s2[1:])]
def lakes():
    D = {i: p for i, t, p in L.decks}; c = L.centre(L.LAKE)
    ext = lambda p, a, b: [tuple(np.array(p[0]) + (np.array(p[0]) - p[1]) / math.dist(p[0], p[1]) * a)] + p[1:-1] + [tuple(np.array(p[-1]) + (np.array(p[-1]) - p[-2]) / math.dist(p[-1], p[-2]) * b)]
    deck(ext(D[1389456517], .6, 1.5), 3.2); deck(ext(G.curve(D[1389456520], 1), 1.2, 1.2), 3.0, z=.106, rails=(0, 0)); deck([(-19.5, 309.3), (-14.4, 311.5), (2.9, 312.6), (6., 312.7)], 2.4, z=.112); deck(ext(D[1389456536], .8, -.9), 2.2, z=.124)
    q = [(-25.2, 311.2), (-19.7, 305.2), (-16.6, 309.4), (-17.4, 311.6), (-21.3, 312.8)]; flat(q, .118, 'deck'); walls(q, -.25, .118, 'wood'); rail([q[4], q[0], q[1], q[2]], .10)
    walk, w, top = DECKS[1]                                # chairs along the edge of the long boardwalk, on its planks
    for x, y, a in ((-30.6, 211.5, PI / 2), (-30.7, 209.6, PI / 2 + .15), (-30.8, 206.2, PI / 2 - .1)):
        o = np.array([x, y]); c = min((np.array(u) + (np.array(v) - u) * t for u, v in zip(walk, walk[1:]) for t in np.linspace(0, 1, 30)), key=lambda q: np.linalg.norm(q - o)); d = (o - c) / np.linalg.norm(o - c); x, y = c + d * (w / 2 - .62)
        with placed(a, x, y, top): K.lounger()
    for x, y, a in ((21.5, 172, 2.2), (24.5, 169.5, 2.4), (30, 171.5, 2.0), (-52, 301.5, 0.2), (-23.2, 256.6, 1.9)):
        x, y = dry(x, y)
        with placed(a, x, y, low(x, y)): K.lounger()
    # canal bridges
    for i in (128132417, 128135529): p = ext(D[i], 1.6, 1.6); deck(p, 3., z=.12)
    # paved crescent at the north end: stone edge, seat walls with timber tops, planting
    arc = [q for q in G.CRESCENT[:len(G.CRESCENT) // 2]]; m = (-36., 312.); out = lambda k: [(m[0] + (x - m[0]) * k, m[1] + (y - m[1]) * k) for x, y in arc]
    for u, v in zip(out(1.004), out(1.004)[1:]): beam((*u, .01), (*v, .01), .45, .3, 'granite')
    s = out(1.135); n = 0
    for j, (u, v) in enumerate(zip(s, s[1:])):
        if not clear((u[0] + v[0]) / 2, (u[1] + v[1]) / 2, .7): continue
        beam((*u, .22), (*v, .22), .55, .46, 'granite')
        if j % 3 != 2: beam((*u, .475), (*v, .475), .5, .06, 'wood')
    s = out(1.262)
    for u, v in zip(s, s[1:]):
        if clear((u[0] + v[0]) / 2, (u[1] + v[1]) / 2, .7): beam((*u, .32), (*v, .32), .4, .7, 'granite')
    for u in out(1.31)[1:-1]: [shrub(R.choice(('laurel', 'azalea', 'rhodo')), u[0] + R.uniform(-1, 1), u[1] + R.uniform(0, 2.5), .7) for _ in range(2)]
    # smooth stone rim in the north, white boulders elsewhere
    q = G.subdivide(L.LAKE, .9); K.R.seed(4)
    for u, v in zip(q, q[1:] + q[:1]):
        dk = min(G.seg_dist(np.array([u]), p, False)[0] for p in D.values()); plaza = -1 < u[0] < 2.5 and 248 < u[1] < 267
        if u[1] > 303 or plaza: beam((*u, -.25), (*v, -.25), .35, .64, 'granite')
        elif dk > 2.2 and u[1] < 296 and clear(*u, .75): 
            with placed(R.uniform(0, 6.3), u[0] + R.uniform(-.35, .35), u[1] + R.uniform(-.35, .35), -.12): K.boulder(s=R.uniform(.75, 1.35))
            if R.random() < .4:
                o = np.array(c) - u; o /= np.linalg.norm(o)
                t, x, y = R.uniform(0, 6.3), u[0] - o[0] * .9 * R.random(), u[1] - o[1] * .9 * R.random()
                with placed(t, x, y, min(-.24, ground(x, y) + .08)): K.boulder(s=R.uniform(.4, .8))
    for i in L.ISLES:
        for u in G.subdivide(G.rounded(i), 1.):
            if min(G.seg_dist(np.array([u]), p, False)[0] for p in D.values()) > 1.6 and clear(*u, .75):
                with placed(R.uniform(0, 6.3), *u, -.12): K.boulder(s=R.uniform(.7, 1.2))
    def scatter(poly, n, names, lo=.6, hi=1.1, keep=1.4):
        a = np.array(poly); k = 0
        while k < n:
            x, y = R.uniform(a[:, 0].min(), a[:, 0].max()), R.uniform(a[:, 1].min(), a[:, 1].max()); k += .02
            if L.inside(poly, x, y) and G.seg_dist(np.array([[x, y]]), poly)[0] > .7 and min(G.seg_dist(np.array([[x, y]]), p, False)[0] for p in D.values()) > keep + .6 and clear(x, y, .6) and not L.inside([(-26, 312.5), (-19, 304), (-15, 309), (-17, 313.5)], x, y): shrub(R.choice(names), x, y, R.uniform(lo, hi), z=.05); k += 1
    scatter(G.ISLES[0], 90, ('reed', 'laurel', 'azalea', 'reed', 'rhodo')); scatter(G.ISLES[1], 30, ('azalea', 'laurel', 'reed'), .5, .8)
    # reeds and lily pads along the edges
    for u in G.subdivide(L.LAKE, 1.3):
        o = np.array(c) - u; o /= np.linalg.norm(o)
        if (u[1] < 303) and R.random() < .55 and min(G.seg_dist(np.array([u]), p, False)[0] for p in D.values()) > 2.5: shrub('reed', *(np.array(u) - o * R.uniform(-.8, .9)), R.uniform(.6, 1.05), z=-.25)
    for cx, cy, r, n in ((-41, 306, 7, 90), (-29, 303, 4, 40), (-10, 330, 8, 55), (-4, 252, 3, 24), (-22, 250, 3, 20), (14, 178, 4, 14)):
        for _ in range(n):
            a, d = R.uniform(0, 6.3), r * R.random() ** .6; x, y = cx + d * math.cos(a), cy + d * math.sin(a)
            if L.inside(L.LAKE, x, y) and not any(L.inside(i, x, y) for i in G.ISLES): shrub('lily', x, y, R.uniform(.7, 1.3), z=G.WATER + .05)
    # rocky waterfall behind the path; the stream passes under it and runs out into the lake
    foot = np.array([-52.8, 341.5]); d = np.array([.13, .99]); n = np.array([-d[1], d[0]]); T = [-.5, -.1, .4, 1.7, 5.3, 5.7, 5.9, 7.0, 7.2, 8.6]; Z = [-.42, -.30, .03, .05, .06, .07, .95, 1.0, 1.55, 1.6]
    f = lambda s, w: foot + d * s + n * w
    for a, b in ((0, 4), (4, 10)): V = [(*f(T[i], s * (.75 if a == 0 else 1.1)), Z[i]) for i in range(a, b) for s in (-1, 1)]; add('water', V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2)[::-1] for i in range(b - a - 1)], solid=False)
    for i, k in ((5, 6), (7, 8)):
        V = [(*f(s, w), z) for s, z in ((T[i] - .16, Z[i]), (T[i] - .10, Z[i] + (Z[k] - Z[i]) * .55), (T[i] + .02, Z[k] - .02), (T[i] + .12, Z[k] + .015)) for w in np.linspace(-1.05, 1.05, 12)]; add('falls', V, [(r * 12 + c, r * 12 + c + 1, r * 12 + c + 13, r * 12 + c + 12)[::o] for r in range(3) for c in range(11) for o in (1, -1)], smooth=True, solid=False)
    SPRAY.append([*map(float, f(5.5, 0)), .06, 1])
    for s, w, z, k in [(.1, 1.2, -.3, 1.), (.1, -1.2, -.3, 1.), (1.2, 1.15, -.25, .8), (1.2, -1.15, -.25, .8)] + [(s, sg * (1.5 + R.uniform(0, .35) + max(0, q - 1) * .5), float(np.interp(s, T, Z)) - .35 - .35 * q, 1.5 + R.uniform(0, .5)) for s in np.arange(5.9, 9.4, .75) for sg in (-1, 1) for q in (0, 1, 2)] + [(6.3, w, .1, 1.5) for w in np.linspace(-1, 1, 4)] + [(9.2, w, 1.2 - .3 * abs(w), 2.) for w in np.linspace(-2, 2, 5)]:
        with placed(R.uniform(0, 6), *f(s, w), z): K.boulder(s=k)
    for u in G.subdivide(L.UPPER, 1.1):
        with placed(R.uniform(0, 6), *u, .42): K.boulder(s=R.uniform(.6, 1.1))
    # square plaza
    for x, y, a in ((20.5, 262.5, PI / 2 * 3), (20.5, 256, PI / 2 * 3), (6, 251.5, PI), (13, 251.5, PI)):
        with placed(a, x, y, 0): K.bench()
    box((8, 257, 0), (14, 257.6, .45), 'granite'); box((8, 258.9, 0), (14, 259.5, .45), 'granite')
    for x, y, a in ((27, 324, .4), (36, 325, 1.2), (24, 176, .3), (40, 176, 1.), (-62, 233, .2), (-68, 246, .8)):
        x, y = dry(x, y, 2.4)
        with placed(a, x, y, low(x, y)): K.picnic()

# ------------------------------------------------------------------ chapel
def gothic(x, z, w, h, y, bars=True, door=False, head=True):
    """Pointed window on a wall facing -y at depth y."""
    s = h - w * .85; pts = [(x - w / 2, z), (x + w / 2, z), (x + w / 2, z + s)] + [(x + w / 2 - w * math.sin(a) ** 1.0 * .5 * (a / (PI / 2)) ** .6, z + s + w * .85 * math.sin(a)) for a in (.35, .7, 1.05, 1.35)] + [(x, z + h)] + [(x - w / 2 + w * math.sin(a) * .5 * (a / (PI / 2)) ** .6, z + s + w * .85 * math.sin(a)) for a in (1.35, 1.05, .7, .35)] + [(x - w / 2, z + s)]
    add('black' if door else 'glass', [(a, y - .03, b) for a, b in pts], [tuple(range(len(pts)))], solid=False); n = len(pts); cx, cz = x, z + h * .5
    big = [(a + (a - cx) / (w / 2) * .09, b + (.10 if b > cz else -.09)) for a, b in pts]; add('white', [(a, y - .06, b) for a, b in pts] + [(a, y - .06, b) for a, b in big] + [(a, y, b) for a, b in big], [(i, n + i, n + (i + 1) % n, (i + 1) % n)[::-1] for i in range(n)] + [(n + i, 2 * n + i, 2 * n + (i + 1) % n, n + (i + 1) % n)[::-1] for i in range(n)], solid=False)
    if bars and not door: box((x - .018, y - .05, z), (x + .018, y - .028, z + h - .03), 'white', solid=False); [box((x - w / 2, y - .05, z + s * k), (x + w / 2, y - .028, z + s * k + .03), 'white', solid=False) for k in (.34, .68, 1)]
def gable_wing(x0, x1, y0, y1, z0, eave, ridge, ends=(1, 1)):
    """Clapboard wing with its ridge along y and gables at both ends."""
    m = (x0 + x1) / 2; o = .38; k = (ridge - eave) / (m - x0)
    for y, s, on in ((y0, 1, ends[0]), (y1, -1, ends[1])):
        if not on: continue
        q = [(x0, y, z0), (x1, y, z0), (x1, y, eave), (m, y, ridge), (x0, y, eave)]; add('clapboard', q, [(0, 1, 2, 3, 4) if s > 0 else (4, 3, 2, 1, 0)], uv=None)
    add('clapboard', [(x0, y0, z0), (x0, y1, z0), (x0, y1, eave), (x0, y0, eave)], [(3, 2, 1, 0)]); add('clapboard', [(x1, y0, z0), (x1, y1, z0), (x1, y1, eave), (x1, y0, eave)], [(0, 1, 2, 3)])
    a, b = y0 - o * ends[0], y1 + o * ends[1]
    for s in (-1, 1): e = m + s * (m - x0 + o); ze = eave - o * k; V = [(e, a, ze), (e, b, ze), (m, b, ridge), (m, a, ridge)]; T = .14; add('shingle', [(x, y, z + T) for x, y, z in V], [(3, 2, 1, 0) if s < 0 else (0, 1, 2, 3)]); add('white', V, [(0, 1, 2, 3) if s < 0 else (3, 2, 1, 0)]); [beam((e, y, ze + .02), (m, y, ridge + .02), .06, .30, 'white') for y, on in ((a, ends[0]), (b, ends[1])) if on]; beam((e, a, ze + .05), (e, b, ze + .05), .05, .2, 'white')
def chapel():
    C = np.array([-150.2, 120.8]); z = ground(-148, 114)
    # local frame: +x runs along the front, -y faces the garden
    with placed(PI / 6 + PI / 2, float(C[0] + 0 * .5), float(C[1]), z):
        # after the turn, local x runs from the south corner (x = -12) to the north corner (x = 0); local y runs away from the garden
        with placed(0, 0, 0, 0):
            F = .75; box((-12.0, 0, -.3), (-5.7, 11.2, F), 'granite'); box((-12.0, 4.6, -.3), (-.2, 11.6, F), 'granite')
            gable_wing(-12.05, -5.65, 0, 8.1, F, 4.35, 8.0, (1, 0)); 
            with placed(PI / 2, 0, 0, 0): gable_wing(4.55, 11.65, .15, 12.1, F, 4.35, 8.3)
            for x, h, zz in ((-9.6, 2.7, 1.75), (-8.85, 3.1, 1.75), (-8.1, 2.7, 1.75)): gothic(x, zz, .62, h, 0)
            for x in (-11.2, -6.5): gothic(x, 1.75, .55, 1.9, 0)
            for x, zz in ((-9.22, 4.75), (-8.48, 4.75), (-8.85, 5.35)): add('glass', [(x - .19, -.035, zz + .0), (x, -.035, zz - .24), (x + .19, -.035, zz), (x, -.035, zz + .24)], [(0, 1, 2, 3)], solid=False)
            with placed(-PI / 2, 0, 0, 0):                     # south end, seen from the lawn
                for v, h in ((-8.85, 2.7), (-8.1, 3.1), (-7.35, 2.7)): gothic(v, 1.75, .62, h, -12.12)
                for v in (-10.6, -5.5): gothic(v, 1.75, .55, 1.9, -12.12)
                for v in (-3.6, -1.8): gothic(v, 1.75, .55, 1.9, -12.08)
            with placed(PI / 2, 0, 0, 0):
                for v in (6.3, 8.1, 9.9): gothic(v, 1.75, .55, 1.9, .15)
            for x in (-3.0 + .6, -1.3): gothic(x, 1.75, .55, 1.9, 4.55)
            # tower with a belfry and a flared spire
            a, b = -5.75, -2.75; m = (a + b) / 2; y0, y1 = -.35, 2.65; ym = (y0 + y1) / 2; walls([(a, y0), (b, y0), (b, y1), (a, y1)], -.3, 10.6, 'clapboard'); 
            for q in (a, b):
                for w in (y0, y1): box((q - .1, w - .1, -.3), (q + .1, w + .1, 10.6), 'white')
            for zz in (4.6, 7.5, 10.45): box((a - .2, y0 - .2, zz), (b + .2, y1 + .2, zz + .22), 'white')
            box((a - .34, y0 - .34, 10.62), (b + .34, y1 + .34, 10.84), 'white'); gothic(m, F, 1.15, 2.9, y0, door=True)
            t = [(m + .62 * math.cos(q), y0 - .04, 6.1 + .62 * math.sin(q)) for q in np.linspace(0, 2 * PI, 17)[:-1]]; add('glass', t, [tuple(range(16))], solid=False)
            for q in np.linspace(0, 2 * PI, 9)[:-1]: beam((m, y0 - .06, 6.1), (m + .62 * math.cos(q), y0 - .06, 6.1 + .62 * math.sin(q)), .05, .04, 'white', solid=False)
            r = [(m + .70 * math.cos(q), y0 - .05, 6.1 + .70 * math.sin(q)) for q in np.linspace(0, 2 * PI, 17)]; [beam(u, v, .12, .08, 'white', solid=False) for u, v in zip(r, r[1:])]
            for k in range(4):
                with placed(k * PI / 2, m, ym, 0):
                    box((-.72, -1.54, 7.95), (.72, -1.50, 10.1), 'black', solid=False); [beam((-.68, -1.56, 8.1 + i * .22), (.68, -1.56, 8.1 + i * .22), .10, .03, 'cream', solid=False) for i in range(9)]; [box((s * .78 - .07, -1.6, 7.8), (s * .78 + .07, -1.5, 10.2), 'white', solid=False) for s in (-1, 1)]
            pr = [(2.35, 10.84), (1.75, 11.35), (1.35, 12.2), (.62, 14.9), (.06, 17.3)]
            for (r0, z0), (r1, z1) in zip(pr, pr[1:]): V = [(m + sx * r0, ym + sy * r0, z0) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [(m + sx * r1, ym + sy * r1, z1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; add('shingle', V, [(j, (j + 1) % 4, 4 + (j + 1) % 4, 4 + j) for j in range(4)])
            add('white', [(m + sx * 2.35, ym + sy * 2.35, 10.84) for sx, sy in ((-1, 1), (1, 1), (1, -1), (-1, -1))], [(0, 1, 2, 3)])   # underside of the spire
            tube([(m, ym, 17.2), (m, ym, 18.7)], .03, 'black', 6); beam((m - .45, ym, 18.35), (m + .4, ym, 18.35), .02, .05, 'black'); plate([(m - .45, ym, 18.2), (m - .45, ym, 18.55), (m - .15, ym, 18.35)], 'black', True)
            # front steps with an iron rail
            for i in range(5): box((a - .3, y0 - .35 * (5 - i), -.3), (b + .3, y0, F * (i + 1) / 5 - .02), 'granite')
            for s in (a - .15, b + .15): beam((s, y0 - 1.75, .95), (s, y0 - .05, 1.6), .04, .04, 'black', solid=False); [beam((s, y0 - .05 - i * .4, .0), (s, y0 - .05 - i * .4, 1.6 - i * .15), .03, .03, 'black', solid=False) for i in range(5)]
            tube([(-3.8, 8.6, 7.4), (-3.8, 8.6, 9.2)], .12, 'steel', 8)
    c = L.centre(B[CHAPEL][1])
    for d in np.arange(-6, 6.1, 1.3):
        for (ux, uy), off in (((.5, -.866), 1), ((-.866, -.5), 0)): 
            x, y = (c[0] - .866 * 8.2 + ux * d, c[1] - .5 * 8.2 + uy * d) if off else (c[0] + .5 * 7.8 + ux * d, c[1] - .866 * 7.8 + uy * d); shrub(R.choice(('rhodo', 'azaleapink', 'laurel')), x, y, R.uniform(.7, .95))
def with_urn(x, y, z):
    with loose(): lathe([(.48, 0), (.50, .12), (.28, .2), (.24, .7), (.42, .82), (.50, 1.05), (.45, 1.05), (.34, .92), (0, .92)], (x, y, z), 'granite', 20)
    q = [(x + .5 * math.cos(a), y + .5 * math.sin(a)) for a in np.linspace(0, 2 * PI, 13)]; [WALL.append((u, v, z, 1.1)) for u, v in zip(q, q[1:])]
def garden():
    """Sunken French garden: crossing paths, star beds behind white pickets, clipped hedges and pink azaleas."""
    cx, cy = G.GARDEN; z = ground(cx, cy); W = placed(PI * 29.8 / 180, cx, cy, 0); c, s = math.cos(PI * 29.8 / 180), math.sin(PI * 29.8 / 180); at = lambda u, v: (cx + u * c - v * s, cy + u * s + v * c)
    with_urn(cx, cy, z); shrub('rhodo', cx, cy, .28, z=z + .9)
    for sx, sy in ((-7.7, .9), (-2.8, -7.3), (3.7, 7.4), (8.3, -.8)):
        x, y = cx + sx, cy + sy; ro = lambda i: 2.5 if i % 2 == 0 else 1.8; st = [(x + ro(i) * math.cos(i * PI / 8), y + ro(i) * math.sin(i * PI / 8)) for i in range(16)]; walls(st, z - .1, z + .14, 'wood'); flat(st, z + .13, 'bed')
        for a, b in zip(st, st[1:] + st[:1]):
            for k in np.linspace(0, 1, 8)[:-1]: q = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k); box((q[0] - .018, q[1] - .018, z + .13), (q[0] + .018, q[1] + .018, z + .62), 'white', solid=False)
            for h in (.24, .54): beam((*a, z + h), (*b, z + h), .025, .05, 'white', solid=False)
            WALL.append((a, b, z, .7))
        for _ in range(150):
            a = R.uniform(0, 2 * PI); r = R.random() ** .5 * 1.85; yellow = int(a / (PI / 4)) % 2; shrub('bedyellow' if yellow else 'bed', x + r * math.cos(a), y + r * math.sin(a), .95 - .1 * r, z=z + .12 + .25 * (1 - r / 2.1))
        shrub('laurel', x, y, .55, z=z + .3)
    for a, b, w, h in (((-11.2, 2.2), (-11.2, 9.5), 2.4, 1.05), ((-10.5, 9.8), (-3., 9.8), 2.2, 1.), ((-11.2, -2.2), (-11.2, -10.), 2.6, 1.05), ((-10.5, -10.), (-2.6, -10.), 2.4, 1.05), ((2.6, 9.8), (7.5, 9.8), 2.2, 1.), ((2.6, -10.), (7.5, -10.), 2.2, 1.)): hedge([at(*a), at(*b)], w, h)
    for u in np.arange(-15, 15.1, 1.05):
        if abs(u) > 2.4: shrub('azaleapink', *at(u, -13.), 1.05); shrub('azaleapink', *at(u, -12.2), .9)
    for v in np.arange(-11, 11.1, 1.05):
        if abs(v) > 2.4: shrub('azaleapink', *at(-14.4, v), .9); shrub('azaleapink' if R.random() < .6 else 'rhodo', *at(14.5, v), 1.)
    for u, v, a in ((11.4, 3.4, -PI / 2), (11.4, -3.4, -PI / 2)):
        with placed(a + PI * 29.8 / 180, *at(u, v), low(*at(u, v))): K.bench()

# ------------------------------------------------------------------ the big buildings
def glazed(p, z0, z1, bay=1.6, mat='glass', frame='darkmetal', closed=True):
    """Curtain wall: glass with real mullions."""
    p = P.ccw(p) if closed else p; top = z1 if callable(z1) else (lambda x, y: z1)
    for a, b in zip(p, p[1:] + (p[:1] if closed else [])):
        l = math.dist(a, b)
        if l < .3: continue
        n = max(1, round(l / bay)); nx, ny = (b[1] - a[1]) / l * .05, -(b[0] - a[0]) / l * .05; q = [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]; add(mat, [(x, y, z0) for x, y in q] + [(x, y, top(x, y)) for x, y in q], [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)])
        for x, y in q: beam((x + nx, y + ny, z0), (x + nx, y + ny, top(x, y)), .06, .12, frame, solid=False)
        for h in np.arange(z0 + .1, min(top(*a), top(*b)) - .3, 1.7): beam((a[0] + nx, a[1] + ny, h), (b[0] + nx, b[1] + ny, h), .1, .05, frame, solid=False)
def mcal():
    t, p = B[MCAL]; z = lambda x, y: 7.6 + 1.5 * math.sin((y + 212) * 2 * PI / 46 + (x + 120) * .012) + .9 * math.sin((x + 165) * 2 * PI / 70) + (1.2 if y > -300 else 0) * max(0, min(1, (y + 300) / 12)); q = P.ccw(p); a = G.inner(q, .6); a = q
    grown = side(q + q[:1], -1.7)[:-1]; grown = [tuple(np.clip(np.array(v), np.array(u) - 2.6, np.array(u) + 2.6)) for u, v in zip(q, grown)]; surface(grown, z, 'seam_white', 2.6, under='spruce', thick=.45); x0, ym, hw, hh = centre.DOOR; top = lambda x, y: z(x, y) - .4
    i = next(i for i, (u, v) in enumerate(zip(q, q[1:] + q[:1])) if abs(u[0] - x0) < 1 and abs(v[0] - x0) < 1 and min(u[1], v[1]) < ym < max(u[1], v[1])); u, v = q[i], q[(i + 1) % len(q)]; on = lambda y: (u[0] + (v[0] - u[0]) * (y - u[1]) / (v[1] - u[1]), y); s = 1 if v[1] > u[1] else -1; d0, d1 = on(ym - s * hw), on(ym + s * hw)
    glazed([d1] + q[i + 1:] + q[:i + 1] + [d0], -.1, top, 2.2, 'clear', closed=False); glazed([d0, d1], hh, top, 2.3, 'clear', closed=False); [beam((x, y, -.1), (x, y, hh + .1), .12, .16, 'darkmetal') for x, y in (d0, d1)]; beam((*d0, hh), (*d1, hh), .16, .14, 'darkmetal'); centre.build(q, z); [shrub('laurel', x, y, .62, z=h) for x, y, h in centre.GREENS]
    for u, v in zip(q, q[1:] + q[:1]):                      # timber beams that carry on outside the glass
        l = math.dist(u, v); n = max(1, round(l / 4.4)); nx, ny = (v[1] - u[1]) / l, -(v[0] - u[0]) / l
        for i in range(n):
            x, y = u[0] + (v[0] - u[0]) * (i + .5) / n, u[1] + (v[1] - u[1]) * (i + .5) / n; beam((x - nx * .1, y - ny * .1, z(x, y) - .75), (x + nx * 1.5, y + ny * 1.5, z(x + nx * 1.5, y + ny * 1.5) - .68), .24, .5, 'glulam', solid=False); door = abs(x - x0) < 1 and abs(y - ym) < hw + .3; beam((x + nx * .3, y + ny * .3, hh + .3 if door else -.1), (x + nx * .3, y + ny * .3, z(x, y) - .5), .2, .36, 'glulam')
    words('MINORU CENTRE FOR ACTIVE LIVING', (-73.5, -268, 3.6), (0, 1, 0), .48, 'white'); box((-77.1, -274.5, -.1), (-73.6, -261.5, .025), 'concrete'); box((-77, -274, 3.3), (-73.4, -262, 3.6), 'glulam'); [box((-74, y - .15, 0), (-73.7, y + .15, 3.3), 'glulam') for y in (-273.6, -267.6, -262.5)]
def arenas():
    t, p = B[ARENA]; z = lambda x, y: 5.4 + (1 - min(1, abs(x - 62) / 20)) * 2.2 if x < 81.9 else 6.4 + (1 - min(1, abs(x - 103) / 21)) * 4.6; q = P.ccw(p); walls(q, -.2, 3.0, 'render_white'); walls(q, 3.0, lambda x, y: z(x, y) - .2, 'cream'); surface(side(q + q[:1], -.7)[:-1], z, 'seam_brown', 2.4, under='royal', thick=.35)
    for u, v in zip(q, q[1:] + q[:1]):
        l = math.dist(u, v); n = round(l / 6); nx, ny = (v[1] - u[1]) / max(l, .1) * .1, -(v[0] - u[0]) / max(l, .1) * .1
        for i in range(n): x, y = u[0] + (v[0] - u[0]) * (i + .5) / n, u[1] + (v[1] - u[1]) * (i + .5) / n; beam((x + nx, y + ny, 0), (x + nx, y + ny, z(x, y) - .4), .3, .3, 'royal')
    words('MINORU ARENAS', (92, -248.9, 3.25), (1, 0, 0), .9, 'royal'); glazed([(84, -244.2), (102, -244.3), (102, -244.9), (84, -244.8)], 0, 2.8, 1.5); box((82, -249, 3.0), (104, -244.4, 3.25), 'royal'); [tube([(x, -248.6, 0), (x, -248.6, 3)], .1, 'royal') for x in (83, 90, 97, 103)]
    x0, x1, y0, y1 = 40.9, 52.4, -261.4, -225.4                   # grandstand facing the track
    for i in range(8): box((x0 + i * .85, y0 + .4, -.1), (x1 - .3, y1 - .4, .35 + i * .40), 'kerb'); box((x0 + i * .85 + .05, y0 + 1, .35 + i * .40), (x0 + i * .85 + .4, y1 - 1, .43 + i * .40), 'royal', solid=False)
    zz = lambda x, y: 6.9 + (x - x0) * .05; surface([(x0 - 1.4, y0 - .5), (x1 + .4, y0 - .5), (x1 + .4, y1 + .5), (x0 - 1.4, y1 + .5)], zz, 'seam_brown', 3., under='white', thick=.4); box((x0 - 1.45, y0 - .5, 6.35), (x0 - 1.3, y1 + .5, 6.95), 'royal'); box((x1 - .2, y0, 0), (x1, y1, 7.1), 'cream'); [tube([(x0 + 3.4, y, 1.5), (x0 + 3.4, y, 6.9)], .13, 'royal') for y in np.linspace(y0 + .6, y1 - .6, 6)]; words('MINORU PARK', (x0 - 1.46, (y0 + y1) / 2, 6.45), (0, -1, 0), .36, 'white')
def library():
    t, p = B[LIB]; q = P.ccw(p); C = (246., -250.); H = 8.4
    for u, v in zip(q, q[1:] + q[:1]):                                    # brick, left open behind the entrance columns
        mx, my = (u[0] + v[0]) / 2 - C[0], (u[1] + v[1]) / 2 - C[1]; a = math.atan2(my, mx) % (2 * PI); door = PI * 1.04 < a < PI * 1.51 and math.hypot(mx, my) < 30.5; z0 = 3.7 if door else -.2; l = math.dist(u, v); add('brick_tan', [(*u, z0), (*v, z0), (*v, H), (*u, H)], [(0, 1, 2, 3)])
    flat(q, H - .6, 'roofing'); walls(q, H - .6, H, 'render_white', out=False)
    for u, v in zip(q, q[1:] + q[:1]):                                    # window bands on the long sides
        l = math.dist(u, v)
        if l > 14:
            nx, ny = (v[1] - u[1]) / l, -(v[0] - u[0]) / l; f = lambda s, o: (u[0] + (v[0] - u[0]) * s / l + nx * o, u[1] + (v[1] - u[1]) * s / l + ny * o)
            for z0, z1 in ((.7, 2.9), (5., 6.7)):
                for s in np.arange(1.5, l - 2.6, 3.4): a, b, c, d = f(s, .03), f(s + 2.2, .03), f(s + 2.2, .12), f(s, .12); add('glass', [(*a, z0), (*b, z0), (*b, z1), (*a, z1)], [(0, 1, 2, 3)], solid=False); [beam((*f(s, .05), zz), (*f(s + 2.2, .05), zz), .08, .1, 'white', solid=False) for zz in (z0, z1)]; [beam((*f(s + k, .05), z0), (*f(s + k, .05), z1), .08, .06, 'white', solid=False) for k in (0, 1.1, 2.2)]
            beam((*f(0, .06), 4.1), (*f(l, .06), 4.1), .12, .5, 'cream', solid=False)
    ring = lambda r, a0=PI * .98, a1=PI * 1.56, n=36: [(C[0] + r * math.cos(a), C[1] + r * math.sin(a)) for a in np.linspace(a0, a1, n)]
    def band(r, z0, z1, mat, a0=PI * .98, a1=PI * 1.56, r1=None, n=36): u, v = ring(r, a0, a1, n), ring(r1 or r, a0, a1, n); add(mat, [(*w, z0) for w in u] + [(*w, z1) for w in v], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], smooth=True, uv=None)
    def shelf(r0, r1, z, mat, up, a0=PI * .98, a1=PI * 1.56): u, v = ring(r0, a0, a1), ring(r1, a0, a1); n = 36; add(mat, [(*w, z) for w in u] + [(*w, z) for w in v], [(i, i + 1, n + i + 1, n + i) if up else (n + i, n + i + 1, i + 1, i) for i in range(n - 1)])
    band(29.3, 3.7, 5.9, 'cream'); shelf(22, 29.3, 5.9, 'seam_teal', False); shelf(22, 29.3, 3.7, 'white', True); band(22.4, 5.9, 10.6, 'brick_tan', 0, 2 * PI, n=72); band(22.4, 10.6, 10.9, 'white', 0, 2 * PI, n=72); band(22.8, 10.8, 13.8, 'seam_teal', 0, 2 * PI, 6., 72); band(6., 13.8, 14.2, 'seam_teal', 0, 2 * PI, 5.9); flat([(C[0] + 6 * math.cos(a), C[1] + 6 * math.sin(a)) for a in np.linspace(0, 6.2, 24)], 14.2, 'seam_teal')
    for a in np.arange(PI * 1.02, PI * 1.55, .23):
        for d in (-.035, .035): r = 22.44; u, v = [(C[0] + r * math.cos(a + d + k * .026), C[1] + r * math.sin(a + d + k * .026)) for k in (-1, 1)]; add('glass', [(*u, 7.4), (*v, 7.4), (*v, 8.9), (*u, 8.9)], [(0, 1, 2, 3)], solid=False); beam((*u, 7.35), (*v, 7.35), .14, .1, 'cream', solid=False)
    # the painted band: slanted blocks of colour
    M = ['yellow', 'red', 'sky', 'orange', 'teal', 'yellow', 'sky', 'purple', 'lime', 'red', 'yellow', 'sky', 'teal', 'orange', 'pink', 'royal']; rr = 29.33; A = np.linspace(PI * .985, PI * 1.555, 33); f = lambda a, z: (C[0] + rr * math.cos(a), C[1] + rr * math.sin(a), z)
    for i in range(32): m = M[(i // 2 + (i % 2) * 7) % 16] if not 10 <= i < 23 else ('yellow' if i < 15 else 'sky' if i < 19 else 'yellow'); s0, s1 = (.03, -.03) if (i // 2) % 2 else (-.03, .03); e0, e1 = ((.03, -.03) if ((i + 1) // 2) % 2 else (-.03, .03)); e0, e1 = (0, 0) if i == 31 else (e0, e1); s0, s1 = (0, 0) if i == 0 else (s0, s1); add(m, [f(A[i] + s0, 3.78), f(A[i + 1] + e0, 3.78), f(A[i + 1] + e1, 5.82), f(A[i] + s1, 5.82)], [(0, 1, 2, 3)], solid=False)
    for i in (4, 7, 26, 29): a = (A[i] + A[i + 1]) / 2; [add(('red', 'teal', 'royal', 'orange')[k % 4], [(C[0] + (rr + .02) * math.cos(a), C[1] + (rr + .02) * math.sin(a), 4.05), (C[0] + (rr + .02) * math.cos(a + .008 * (k - 2) + .004), C[1] + (rr + .02) * math.sin(a + .008 * (k - 2) + .004), 5.5 - .12 * abs(k - 2)), (C[0] + (rr + .02) * math.cos(a + .008 * (k - 2) - .006), C[1] + (rr + .02) * math.sin(a + .008 * (k - 2) - .006), 5.0)], [(0, 1, 2), (2, 1, 0)], solid=False) for k in range(5)]
    word = 'LIBRARY / CULTURAL CENTRE'; am = PI * 1.27
    for i, ch in enumerate(word):
        a = am + (i - len(word) / 2 + .5) * .0205
        if ch != ' ': words(ch, (C[0] + (rr - .03) * math.cos(a), C[1] + (rr - .03) * math.sin(a), 4.5), (-math.sin(a), math.cos(a), 0), .56, 'black')
    for i, a in enumerate(np.linspace(PI * 1.08, PI * 1.47, 8)): x, y = C[0] + 28.2 * math.cos(a), C[1] + 28.2 * math.sin(a); lathe([(.42, 0), (.42, .3), (.33, .35), (.30, 2.45), (.42, 2.55), (.42, 2.85)], (x, y, .85), ('teal', 'yellow', 'orange', 'yellow', 'yellow', 'orange', 'yellow', 'teal')[i], 16)
    g = ring(26.75, PI * 1.05, PI * 1.5, 22)
    for u, v in zip(g, g[1:]): add('glass', [(*u, .85), (*v, .85), (*v, 3.7), (*u, 3.7)], [(0, 1, 2, 3)]); beam((*u, .85), (*u, 3.7), .08, .08, 'steel', solid=False); beam((*u, 3.05), (*v, 3.05), .08, .1, 'steel', solid=False)
    u, v = ring(26.6, PI * 1.0, PI * 1.54), ring(29.6, PI * 1.0, PI * 1.54); 
    for i in range(6): r = 29.6 + i * .36; band(r, -.1, .85 - i * .155, 'granite', PI * 1.03, PI * 1.53); shelf(r - .5, r, .85 - i * .155, 'granite', False, PI * 1.03, PI * 1.53)
    for a in (PI * 1.03, PI * 1.53): d = (math.cos(a), math.sin(a)); beam((C[0] + 29.4 * d[0], C[1] + 29.4 * d[1], .47), (C[0] + 31.95 * d[0], C[1] + 31.95 * d[1], .47), .32, 1.0, 'granite')
    band(29.6, -.1, .85, 'granite'); shelf(26, 29.62, .85, 'pavers', False)
    for a in (PI * .985, PI * 1.0, PI * 1.56, PI * 1.58): x, y = C[0] + 31 * math.cos(a), C[1] + 31 * math.sin(a); shrub('laurel', x, y, 1.)
    for a in np.linspace(PI * 1.03, PI * 1.53, 6): d = (math.cos(a), math.sin(a)); beam((C[0] + 29.6 * d[0], C[1] + 29.6 * d[1], 1.75), (C[0] + 31.7 * d[0], C[1] + 31.7 * d[1], .9), .045, .045, 'steel', solid=False); [beam((C[0] + r * d[0], C[1] + r * d[1], 0), (C[0] + r * d[0], C[1] + r * d[1], z), .04, .04, 'steel', solid=False) for r, z in ((29.7, 1.72), (31.65, .92))]
    # fountain
    f = L.closed(L.BY[635479759][1]); walls(f, 0, .55, 'kerb'); i = G.inner(f, .5); i = [(183.3, -262.6), (194.9, -262.4), (195.1, -271.4), (183.4, -271.6)]; flat(i, .42, 'water', solid=False); flat(f, .05, 'court'); [beam((*a, .5), (*b, .5), .5, .2, 'kerb') for a, b in zip(i, i[1:] + i[:1])]; box((187.6, -268.4, 0), (190.6, -265.6, .75), 'granite'); SPRAY.append([189.1, -267., .8])
    # carved pole, kept plain: the real carving belongs to its makers and is not copied here
    x, y = 208., -287.; lathe([(.52, 0), (.50, 3), (.44, 6), (.36, 8.6), (.30, 8.7), (0, 8.75)], (x, y, .35), 'wood', 20); box((x - .9, y - .9, 0), (x + .9, y + .9, .35), 'granite')
    for k, c in enumerate(('red', 'black', 'teal', 'red', 'black')): z = 1.3 + k * 1.6; r = .52 - .018 * z; lathe([(r - .03, 0), (r + .03, .05), (r + .03, .28), (r - .03, .33)], (x, y, z), c, 20)
SPRAY = []
def wall_at(q, dx, dy):
    """The longest wall of plan q (counter-clockwise) facing (dx, dy): its ends, and the point on it at a given x (or y, for walls facing east or west)."""
    e = [(math.dist(u, v), u, v) for u, v in zip(q, q[1:] + q[:1])]; l, u, v = max(w for w in e if ((w[2][1] - w[1][1]) * dx - (w[2][0] - w[1][0]) * dy) / max(w[0], .01) > .8)
    k = 0 if dy else 1; f = lambda t: tuple(u[i] + (v[i] - u[i]) * (t - u[k]) / (v[k] - u[k]) for i in (0, 1)); return min(u[k], v[k]), max(u[k], v[k]), f
def pane(f, a, b, z0, z1, mat): beam((*f(a), (z0 + z1) / 2), (*f(b), (z0 + z1) / 2), .10, z1 - z0, mat, solid=False)
def under_roof(q, z, mat): walls(G.subdivide(P.ccw(q), .4), -.2, lambda x, y: z(x, y) - .1, mat)      # walls that reach the roof above them, gables too
def others():
    t, p = B[THEATRE]; q = P.ccw(p); walls(q, -.2, 8.6, 'render_white'); flat(q, 8.2, 'roofing'); walls(q, 8.2, 8.6, 'render_white', out=False); c = L.centre(q); box((c[0] - 13, c[1] - 8, 8.2), (c[0] + 6, c[1] + 11, 15.5), 'render_grey')
    e = [(-197.6, 122.3), (-198.4, 120.4), (-199.5, 119.2), (-201.8, 119.3), (-203.4, 113.9), (-207.6, 109.5), (-211.7, 106.7), (-216.6, 104.8), (-223.4, 104.4)]
    for a, b in zip(e, e[1:]): l = math.dist(a, b); n = np.array([-(b[1] - a[1]), b[0] - a[0]]) / l; n = n if (np.array(a) + n * 2 - c) @ n > 0 else -n; o = n * .06; add('glass', [(a[0] + o[0], a[1] + o[1], 0), (b[0] + o[0], b[1] + o[1], 0), (b[0] + o[0], b[1] + o[1], 5.6), (a[0] + o[0], a[1] + o[1], 5.6)], [(0, 1, 2, 3), (3, 2, 1, 0)], solid=False); k = max(1, round(l / 1.6)); [beam((a[0] + (b[0] - a[0]) * i / k + o[0] * 2, a[1] + (b[1] - a[1]) * i / k + o[1] * 2, 0), (a[0] + (b[0] - a[0]) * i / k + o[0] * 2, a[1] + (b[1] - a[1]) * i / k + o[1] * 2, 5.6), .09, .09, 'royal', solid=False) for i in range(k + 1)]; beam((a[0] + n[0] * .8, a[1] + n[1] * .8, 5.8), (b[0] + n[0] * .8, b[1] + n[1] * .8, 5.8), 1.8, .5, 'royal', solid=False)
    words('GATEWAY THEATRE', (-205.97, 109.36, 6.05), (.73, .69, 0), .68, 'royal')
    q = P.ccw(B[CLUB][1]); x0, y0 = min(a for a, _ in q), min(b for _, b in q); x1, y1 = max(a for a, _ in q), max(b for _, b in q); m = (y0 + y1) / 2; roof = lambda x, y, m=m: 2.9 + (1 - abs(y - m) / 5.6) * 2.3; surface([(x0 - .8, y0 - .8), (x1 + .8, y0 - .8), (x1 + .8, y1 + .8), (x0 - .8, y1 + .8)], roof, 'shingle', 1.6, under='white', thick=.2); under_roof(q, roof, 'cream')
    for dy in (-1, 1):
        a, b, f = wall_at(q, 0, dy); [pane(f, x, x + 1.8, .9, 2.2, 'glass') for x in np.arange(a + .8, b - 2, 3.2)]
    a, b, f = wall_at(q, 0, -1); u, v = f(a), f(b); words('RICHMOND LAWN BOWLING CLUB', (*f(69), 2.45), (v[0] - u[0], v[1] - u[1], 0), .32, 'greenmetal')
    for i in (255867323, 255867326, 1026251063):
        q = P.ccw(B[i][1]); x0, y0 = min(a for a, _ in q), min(b for _, b in q); x1, y1 = max(a for a, _ in q), max(b for _, b in q); m = (y0 + y1) / 2; w = (y1 - y0) / 2 + .6; roof = lambda x, y, m=m, w=w: 3. + (1 - abs(y - m) / w) * 1.9; surface([(x0 - .6, y0 - .6), (x1 + .6, y0 - .6), (x1 + .6, y1 + .6), (x0 - .6, y1 + .6)], roof, 'seam_brown', 1.6, under='white', thick=.2); under_roof(q, roof, 'brick_tan'); a, b, f = wall_at(q, 1, 0); pane(f, (a + b) / 2 - .5, (a + b) / 2 + .5, 0, 2.1, 'royal'); a, b, f = wall_at(q, 0, -1); pane(f, a + 1, a + 3, 1.4, 2.4, 'glass')

# ------------------------------------------------------------------ sports
def sports():
    cx, cy, h = G.OVAL
    for k in range(9): K.line(G.oval(36.45 + k * 1.22, 48), .05, close=True)
    for r in (0,): [K.line([(cx + 36.5 + .0, y), (cx + 46.2, y)], .05) for y in (cy + h, cy - h)]; [K.line([(cx - 36.5 - 1.22 * k, cy - h + 7 * k * .6), (cx - 36.5 - 1.22 * (k + 1), cy - h + 7 * k * .6)], .05) for k in range(8)]
    K.soccer(cx - 32, cx + 32, cy - 50, cy + 50)
    for i in range(23): y = cy - 50 + i * 100 / 22; K.line([(cx - 29.7, y), (cx + 29.7, y)], .12, 'lineyellow', .016)
    for s in (-1, 1): 
        with placed(0, cx, cy + s * 51.5, 0): [tube([(x, 0, 0), (x, 0, 9)], .07, 'yellow', 8) for x in (-2.8, 2.8)]; tube([(-2.8, 0, 3), (2.8, 0, 3)], .07, 'yellow', 8)
    K.soccer(-184.6, -85.2, -55.6, 9.6); K.line([(-140, -55.6), (-140, 9.6)], .1, 'lineyellow'); K.soccer(-180, -91, -194, -136); K.soccer(-136, -90, -193.5, -160, 'lineyellow', False, .7); K.soccer(-184, -132, -126, -82, 'lineyellow', True, .62)
    m = G.MOUND; home = (m[0] + 13., m[1] + 13.)
    K.line([(home[0] - 66, home[1] - .2), home, (home[0] - .2, home[1] - 66)], .1); [box((home[0] - a - .19, home[1] - b - .19, 0), (home[0] - a + .19, home[1] - b + .19, .07), 'white', solid=False) for a, b in ((0, 0), (27.4, 0), (0, 27.4), (27.4, 27.4))]
    K.fence([(home[0] - 12, home[1] + 4), (home[0] + 3, home[1] + 4), (home[0] + 4, home[1] + 3), (home[0] + 4, home[1] - 12)], 6., gap=3.5); K.fence([(home[0] - 62, home[1] + 4.2), (home[0] - 12, home[1] + 4.2)], 1.3); K.fence([(home[0] + 4.2, home[1] - 62), (home[0] + 4.2, home[1] - 12)], 1.3)
    for a, x, y in ((0, home[0] - 20, home[1] + 5.8), (-PI / 2, home[0] + 5.8, home[1] - 20)):
        with placed(a, x, y, 0): box((-5, .0, 0), (5, .15, 2.3), 'royal'); box((-5, -1.8, 2.3), (5, .2, 2.45), 'royal'); [box((s - .08, -1.7, 0), (s + .08, 0, 2.3), 'royal') for s in (-5, 5)]; box((-4.7, -.55, .42), (4.7, -.15, .48), 'wood'); [box((u - .04, -.5, 0), (u + .04, -.2, .42), 'darkmetal') for u in (-4.4, -1.5, 1.5, 4.4)]
    for i, t, p in L.pitches:
        if t.get('sport') == 'tennis' and L.near(p): K.tennis(*L.centre(p))
    for i, t, p in L.fences:
        if t['barrier'] == 'fence' and L.inside(L.PARK, *L.centre(p)): k = i in (1389925347, 1389925348, 1389925349, 1389925350, 1389925351); tall = i == 570426814; K.fence(p, 3.1 if k else 1.25, 'meshgreen' if k else 'mesh', 'greenmetal' if k else 'darkmetal') if not tall else field_fence(p)
    for x, y in L.masts:
        with placed(R.choice((0, PI / 2)), x, y, low(x, y)): K.mast(26 if L.inside(L.PARK, x, y) else 20)
    for x, y in ((-38, -164), (-36, -163), (-34, -162)):
        tube([(x, y, 0), (x, y, 10)], [.07, .035], 'white', 8)
        with loose(): V = [(x + .05 + i * .28, y + .12 * math.sin(i * 1.3), 9.7 - k * 1.0 - i * .03) for i in range(8) for k in (0, 1)]; add('red', V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(7)] + [(2 * i + 2, 2 * i + 3, 2 * i + 1, 2 * i) for i in range(7)]); add('white', [(a, b + s * .012, c) for s in (-1, 1) for a, b, c in V[4:12]], [(2 * i + o, 2 * i + 1 + o, 2 * i + 3 + o, 2 * i + 2 + o)[::d] for o, d in ((0, 1), (8, -1)) for i in range(3)])
    for x0, y0, x1, y1 in ((28.5, 270.4, 66.8, 308.5), (38, 206.7, 77.5, 246.2)):
        for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))): beam((*a, .02), (*b, .02), .9, .14, 'kerb'); 
        for k in range(1, 8): K.line([(x0 + (x1 - x0) * k / 8, y0 + 2), (x0 + (x1 - x0) * k / 8, y1 - 2)], .03, z=.03)
        for x in (x0 + 8, x0 + 19, x0 + 30):
            with placed(PI, x, y0 - 1.6, low(x, y0 - 1.6)): K.bench()
        hedge([(x0 - 2.2, y0 + 1), (x0 - 2.2, y1 - 1)], 1., 1.05); hedge([(x1 + 2., y0 + 1), (x1 + 2., y1 - 1)], 1., 1.05) if x0 < 30 else None
        for _ in range(9): lathe([(0, 0), (.055, .02), (.065, .065), (.055, .11), (0, .13)], (R.uniform(x0 + 5, x1 - 5), R.uniform(y0 + 25, y1 - 4), .02), R.choice(('black', 'brown', 'royal')), 8, solid=False)
    flat([(-6.3, 0), (-3.7, 0), (-3.7, 22), (-6.3, 22)], ground(-5, 11) + .03, 'green', solid=False); K.line([(-6.6, 1.2), (-3.4, 1.2)], .06, z=.05); K.line([(-6.6, 20.9), (-3.4, 20.9)], .06, z=.05)
    playground()
def field_fence(p):
    """Tall ball-stop nets behind the goals, waist-high fence along the sides, with gaps to walk through."""
    q = P.ccw(L.closed(p)); x0, x1 = min(a for a, _ in q), max(a for a, _ in q); y0, y1 = min(b for _, b in q), max(b for _, b in q)
    for x in (x0, x1): K.fence([(x, y0 + 4), (x, y1 - 4)], 7., 'mesh', gap=6.); 
    for y in (y0, y1): K.fence([(x0, y), ((x0 + x1) / 2 - 3, y)], 1.2); K.fence([((x0 + x1) / 2 + 3, y), (x1, y)], 1.2)
    for s in (-14, 14):
        with placed(PI, (x0 + x1) / 2 + s, y0 + 1.6, 0): box((-4, .0, 0), (4, .12, 2.2), 'greenmetal'); box((-4, -1.5, 2.2), (4, .12, 2.32), 'greenmetal'); box((-3.7, -.5, .42), (3.7, -.1, .48), 'wood'); [box((u - .04, -.45, 0), (u + .04, -.15, .42), 'darkmetal') for u in (-3.4, 0, 3.4)]
def playground():
    c = (31, -142); z = 0
    for i, (x, y, h, m) in enumerate(((28, -138, 1.5, 'orange'), (32.5, -136.5, 2.1, 'teal'), (31, -141.5, 1.5, 'yellow'))):
        box((x - .9, y - .9, h - .08), (x + .9, y + .9, h), 'darkmetal'); [tube([(x + a, y + b, 0), (x + a, y + b, h + 2)], .06, m, 8) for a in (-.9, .9) for b in (-.9, .9)]; V = [(x - 1.2, y - 1.2, h + 1.9), (x + 1.2, y - 1.2, h + 1.9), (x + 1.2, y + 1.2, h + 1.9), (x - 1.2, y + 1.2, h + 1.9), (x, y, h + 2.7)]; add(m, V, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)]); [beam((x + a * .9, y - .9, h + .9), (x + a * .9, y + .9, h + .9), .05, .05, m) for a in (-1, 1)]
    beam((28.9, -138, 1.45), (31.6, -137, 1.75), .9, .08, 'darkmetal'); V = [(28 + 0 + s * .28, -138.9 - t * 3., 1.5 - 1.46 * t ** .8 + e) for t in np.linspace(0, 1, 9) for s, e in ((-1, .22), (-1, 0), (1, 0), (1, .22))]; add('yellow', V, [(4 * i + j, 4 * i + j + 1, 4 * i + j + 5, 4 * i + j + 4)[::d] for i in range(8) for j in range(3) for d in (1, -1)])
    for x in (25.5, 31.5): [beam((x, -149 + s * .9, 0), (x, -149, 2.6), .08, .08, 'royal') for s in (-1, 1)]
    beam((25.5, -149, 2.6), (31.5, -149, 2.6), .09, .09, 'royal'); [([beam((x + s * .22, -149, 2.55), (x + s * .22, -149, .5), .015, .015, 'steel', solid=False) for s in (-1, 1)], box((x - .24, -149.1, .46), (x + .24, -148.9, .5), 'black', solid=False)) for x in (26.6, 27.9, 29.2, 30.4)]
    with placed(0, 35, -155, 0):             # roundabout: a low platform on a drum, handles joined to the middle post
        lathe([(.62, -.05), (.55, .13)], (0, 0, 0), 'darkmetal', 16); lathe([(0, .12), (1.1, .12), (1.16, .155), (1.1, .19), (0, .20)], (0, 0, 0), 'lime', 24); tube([(0, 0, .15), (0, 0, .98)], .055, 'steel', 10)
        for a in np.arange(6) * PI / 3: c, s = math.cos(a), math.sin(a); tube([(c * r, s * r, h) for r, h in ((.02, .82), (.5, .92), (.92, .92), (1.0, .84), (1.02, .17))], .022, 'steel', 6)

# ------------------------------------------------------------------ car parks, lamps, benches
def cars():
    aisles = [(p, i) for i, t, p, w in L.roads if t.get('service') == 'parking_aisle']; V = []; K.R.seed(3); taken = []
    for A in L.parking:
        if not L.near(A) or abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(A, A[1:] + A[:1]))) < 200: continue
        big = L.inside(L.PARK, *L.centre(A)) or G.seg_dist(np.array([L.centre(A)]), L.PARK)[0] < 90
        for p, i in aisles:
            for a, b in zip(p, p[1:]):
                l = math.dist(a, b)
                if l < 6 or not L.inside(A, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2): continue
                d = ((b[0] - a[0]) / l, (b[1] - a[1]) / l); n = (-d[1], d[0])
                for s in (-1, 1):
                    for t in np.arange(2.6, l - 2, 2.65):
                        x, y = a[0] + d[0] * t + n[0] * s * 5.7, a[1] + d[1] * t + n[1] * s * 5.7
                        if not L.inside(A, x + n[0] * s * 2.2, y + n[1] * s * 2.2) or any(abs(x - u) + abs(y - v) < 3.2 for u, v in taken) or any(G.seg_dist(np.array([(x, y)]), q, False)[0] < 4.4 for q, j in aisles if j != i): continue
                        taken.append((x, y)); c0 = [(x + d[0] * k + n[0] * s * e, y + d[1] * k + n[1] * s * e) for k, e in ((-1.32, -2.6), (-1.32, 2.6), (1.32, -2.6), (1.32, 2.6))]; K.line(c0[:2], .09, z=-.108); K.line(c0[2:], .09, z=-.108)
                        if big and R.random() < .62:
                            with placed(math.atan2(n[1] * s, n[0] * s) + (PI if R.random() < .3 else 0), x + R.uniform(-.15, .15), y + R.uniform(-.15, .15), -.13): K.car(R.choice((0, 0, 1, 1, 2, 2, 3, 4, 5, 5)))
    print('parked cars and stalls', len(taken))
def furniture():
    for i, t, p in L.crossings:
        if not L.near(p): continue
        for a, b in zip(p, p[1:]):
            l = math.dist(a, b); d = ((b[0] - a[0]) / max(l, .1), (b[1] - a[1]) / max(l, .1))
            for s in np.arange(.5, l - .4, .95): x, y = a[0] + d[0] * s, a[1] + d[1] * s; K.line([(x - d[1] * 1.3, y + d[0] * 1.3), (x + d[1] * 1.3, y - d[0] * 1.3)], .45, z=-.105)
    for x, y in L.benches:
        if abs(x) > 260 or not L.inside(L.PARK, x, y): continue
        best = min(((G.seg_dist(np.array([(x, y)]), p, False)[0], p) for _, _, p, _ in L.paths), key=lambda q: q[0])[1]; q = min(G.subdivide(best, .5, False), key=lambda q: math.dist(q, (x, y)))
        with placed(math.atan2(q[1] - y, q[0] - x) + PI / 2, x, y, low(x, y)): K.bench()
    k = 0; done = []
    for i, t, p, w in L.paths:
        if not L.inside(L.PARK, *L.centre(p)) or t.get('footway') == 'sidewalk': continue
        q = G.subdivide(p, 1., False)
        for j in range(12, len(q) - 3, 26):
            a, b = q[j], q[j + 1]; l = math.dist(a, b) or 1; o = w / 2 + .7; x, y = a[0] - (b[1] - a[1]) / l * o, a[1] + (b[0] - a[0]) / l * o
            if any(math.dist((x, y), u) < 17 for u in done) or min(G.seg_dist(np.array([(x, y)]), r, False)[0] - v / 2 for _, _, r, v in L.paths) < .35 or L.inside(G.LAKE, x, y) or any(L.inside(b2, x, y) for _, _, b2 in L.buildings if abs(b2[0][0] - x) < 100): continue
            done.append((x, y)); k += 1
            with placed(math.atan2(a[1] - y, a[0] - x), x, y, low(x, y)): K.lamp()
            if k % 2 == 0:
                x2, y2 = x + (b[0] - a[0]) / l * 2.2, y + (b[1] - a[1]) / l * 2.2
                if min(G.seg_dist(np.array([(x2, y2)]), r, False)[0] - v / 2 for _, _, r, v in L.paths) > .45:
                    with placed(math.atan2(a[1] - y, a[0] - x) + PI / 2, x2, y2, low(x2, y2)): K.bench()
                    if k % 4 == 0:
                        with placed(0, x2 + (b[0] - a[0]) / l * 1.5, y2 + (b[1] - a[1]) / l * 1.5, low(x2, y2)): K.bin_()
    print('lamps', k)
    for x, y, a, s in ((-15.5, 392, 0, 'MINORU PARK'), (68, 332, -PI / 2, 'MINORU LAKES'), (-96, -352, 0, 'MINORU PARK'), (-248, 58, PI / 2 * 3, 'MINORU PARK')):
        with placed(a, x, y, low(x, y, 2.)): box((-2.2, -.2, 0), (2.2, .2, 1.15), 'granite'); box((-2.35, -.26, 1.15), (2.35, .26, 1.27), 'wood'); words(s, (0, -.21, .5), (1, 0, 0), .36, 'greenmetal'); [shrub('azaleapink', *P.move([(u, -.9, 0)])[0][:2], .7) for u in (-1.8, -.9, 0, .9, 1.8)]
    x, y = -58, -323; [beam((x + .8 * math.cos(a), y + .8 * math.sin(a), 0), (x + 1.3 * math.cos(a + 1.1), y + 1.3 * math.sin(a + 1.1), 3.4), .12, .12, 'steel') for a in np.linspace(0, 5.6, 10)]; [lathe([(r - .06, 0), (r + .03, .06), (r - .06, .12)], (x, y, h), 'steel', 24) for h, r in ((1.6, .92), (3.3, 1.28))]
    for a in ('rhodo', 'laurel'):               # woodland edge planting
        for _ in range(150):
            i = R.choice(L.trees); x, y = i[0] + R.uniform(-4, 4), i[1] + R.uniform(-4, 4)
            if L.inside(L.PARK, x, y) and L.conifers(x, y) > .45 and not L.inside(G.LAKE, x, y) and min(G.seg_dist(np.array([(x, y)]), r, False)[0] for _, _, r, _ in L.paths) > 2.6 and np.hypot(x - G.GARDEN[0], y - G.GARDEN[1]) > 20 and not any(L.inside(b2, x, y) for _, _, b2 in L.buildings if abs(b2[0][0] - x) < 60) and G.seg_dist(np.array([(x, y)]), L.CANAL[0], False)[0] > 3 and x < 26: shrub(a, x, y, R.uniform(.7, 1.2))
def horizon():
    """Flat city land beyond the map and the North Shore mountains, which close the view to the north."""
    with loose():
        r = [(3000 * math.cos(a), 3000 * math.sin(a)) for a in np.linspace(0, 2 * PI, 49)[:-1]]; hole = [(L.X0, L.Y0), (L.X1, L.Y0), (L.X1, L.Y1), (L.X0, L.Y1)]; V = [(*q, -.4) for q in hole] + [(*q, -.4) for q in r]; o = lambda a: 4 + int(round(a / (2 * PI) * 48)) % 48; cs = [math.atan2(y, x) % (2 * PI) for x, y in hole]; F = []
        for k in range(48): am = (k + .5) / 48 * 2 * PI; h = min(range(4), key=lambda j: abs(math.remainder(cs[j] - am, 2 * PI))); F.append((4 + k, 4 + (k + 1) % 48, h))
        for j in range(4): a, b = cs[j], cs[(j + 1) % 4]; k = next(k for k in range(48) if min(range(4), key=lambda u: abs(math.remainder(cs[u] - (k - .5) / 48 * 2 * PI, 2 * PI))) == j and min(range(4), key=lambda u: abs(math.remainder(cs[u] - (k + .5) / 48 * 2 * PI, 2 * PI))) == (j + 1) % 4); F.append((j, 4 + k, (j + 1) % 4)[::1])
        W = np.array(V); F = [f if np.cross(W[f[1], :2] - W[f[0], :2], W[f[2], :2] - W[f[0], :2]) > 0 else f[::-1] for f in F]; add('grass', V, F, col=np.tile([1, .25, 0, 1], (len(V), 1)))
        g = np.random.default_rng(8)
        for d, h0, seed, mat in ((2900, 330, 1, 'hill'),):
            a = np.linspace(PI * .10, PI * .94, 160); g = np.random.default_rng(seed); n = sum(np.interp(np.linspace(0, k, 160), np.arange(k + 1), g.uniform(-1, 1, k + 1)) * .62 ** i for i, k in enumerate((5, 11, 23, 47, 95))); hh = h0 * (.62 + .30 * n) * np.sin((a - a[0]) / (a[-1] - a[0]) * PI) ** .35; V = [(d * math.cos(u), d * math.sin(u), z) for u, v in zip(a, hh) for z in (-10, max(20, v))]; add(mat, V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2)[::s] for i in range(159) for s in (1, -1)])
def build():
    for f in (lakes, chapel, garden, mcal, arenas, library, others, sports, cars, furniture, horizon): f()
def greenery(): return GREEN
def extra(): return dict(walls=[[*map(lambda v: round(float(v), 2), (*a, *b, z, h))] for a, b, z, h in WALL], spray=SPRAY + centre.SPRAY, **centre.extra(), start=[-36, 350.5, -PI / 2])
