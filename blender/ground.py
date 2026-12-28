"""Ground of the park: every path, road, lawn, lake and pitch as real geometry with crisp edges."""
import math, numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
import layout as L
WATER = -.38
def seg_dist(P, poly, close=True):
    """Distance from points P (n,2) to a polyline, a block at a time."""
    q = np.asarray(poly, float); a = q if close else q[:-1]; b = np.roll(q, -1, 0) if close else q[1:]; d = b - a; l = np.maximum((d ** 2).sum(1), 1e-9); out = np.full(len(P), 1e9)
    for s in range(0, len(P), 20000):
        p = P[s:s + 20000, None]; t = np.clip(((p - a) * d).sum(2) / l, 0, 1)[:, :, None]; out[s:s + 20000] = np.sqrt((((p - a - d * t) ** 2).sum(2)).min(1))
    return out
def within(P, poly):
    q = np.asarray(poly, float); r = np.zeros(len(P), bool); x, y = P[:, 0], P[:, 1]
    for (ax, ay), (bx, by) in zip(q, np.roll(q, -1, 0)):
        if ay == by: continue
        c = (ay > y) != (by > y); r ^= c & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
    return r
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
GARDEN = (-126.3, 128.7)
FLAT = [p for _, t, p in L.pitches] + L.TRACK
def _bank(P, dc):
    """0 where a path crosses the ditch on solid ground, 1 elsewhere."""
    r = np.ones(len(P)); i = np.nonzero(dc < 3.5)[0]
    if len(i): d = np.min([seg_dist(P[i], p, False) - w / 2 for _, _, p, w in L.paths], axis=0); r[i] = smooth(.5, 2.0, d)
    return r
SURF = [None]
def settle_on(V, T, z, drop):
    """From now on height() answers with the ground as it was really built, so nothing hovers or sinks."""
    from mathutils.bvhtree import BVHTree
    SURF[0] = BVHTree.FromPolygons([(float(V[i][0]), float(V[i][1]), float(z[i] + d)) for t, d in zip(T, drop) for i in t], [(3 * k, 3 * k + 1, 3 * k + 2) for k in range(len(T))], epsilon=1e-4)
def height(P):
    r = land(P)
    if SURF[0] is None: return r
    d = Vector((0, 0, -1)); ray = SURF[0].ray_cast
    for i, (x, y) in enumerate(np.asarray(P, float).reshape(-1, 2)):
        h = ray(Vector((x, y, 50.)), d, 100.)[0]
        if h is not None: r[i] = h.z
    return r
def land(P):
    """Height of the land in metres; the site is almost level."""
    P = np.asarray(P, float).reshape(-1, 2); x, y = P[:, 0], P[:, 1]; dl = np.where(within(P, L.LAKE), 0, seg_dist(P, L.LAKE))
    north = smooth(40, 110, y) * (1 - smooth(380, 430, y)) * smooth(-190, -160, x) * (1 - smooth(110, 150, x))
    z = north * (.30 * np.sin(x * .045 + 1.3) * np.sin(y * .052) + .16 * np.sin(x * .11 + y * .07) + .15) * smooth(1.5, 14, dl)
    gx, gy = x - GARDEN[0], y - GARDEN[1]; d = np.maximum(np.abs(gx * .867 + gy * .498) / 12.2, np.abs(gy * .867 - gx * .498) / 11.2); z = z * smooth(1.05, 1.8, d) - .42 * (1 - smooth(.86, 1.12, d))
    dc = np.minimum(seg_dist(P, L.CANAL[0], False), seg_dist(P, L.CANAL[1], False)); z = z - .75 * (1 - smooth(.9, 3.4, dc)) * _bank(P, dc); du = seg_dist(P, L.UPPER); z = z + .75 * (1 - smooth(1, 9, np.where(within(P, L.UPPER), 0, du)))
    return z
def strip(p, w):
    """Polyline widened to w, as one piece per stretch plus round joints."""
    out = []
    for (ax, ay), (bx, by) in zip(p, p[1:]):
        dx, dy = bx - ax, by - ay; l = math.hypot(dx, dy)
        if l < .02: continue
        nx, ny = -dy / l * w / 2, dx / l * w / 2; out.append([(ax + nx, ay + ny), (ax - nx, ay - ny), (bx - nx, by - ny), (bx + nx, by + ny)])
    for (ax, ay), (bx, by), (cx, cy) in zip(p, p[1:], p[2:]):
        a, b = math.atan2(by - ay, bx - ax), math.atan2(cy - by, cx - bx)
        if abs(math.remainder(a - b, 2 * math.pi)) > .06: out.append([(bx + math.cos(k * math.pi / 5 + a) * w / 2, by + math.sin(k * math.pi / 5 + a) * w / 2) for k in range(10)])
    return out
def subdivide(p, step, close=True):
    out = []
    for a, b in zip(p, p[1:] + (p[:1] if close else [])): n = max(1, int(math.dist(a, b) / step)); out += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    return out if close else out + [p[-1]]
def rounded(p, times=2):
    """Smooths the map's corners into natural curves."""
    for _ in range(times): p = [q for a, b in zip(p, p[1:] + p[:1]) for q in ((a[0] * .75 + b[0] * .25, a[1] * .75 + b[1] * .25), (a[0] * .25 + b[0] * .75, a[1] * .25 + b[1] * .75))]
    return p
def curve(p, times=2):
    for _ in range(times):
        if len(p) < 3: return p
        p = [p[0]] + [q for a, b in zip(p, p[1:]) for q in ((a[0] * .75 + b[0] * .25, a[1] * .75 + b[1] * .25), (a[0] * .25 + b[0] * .75, a[1] * .25 + b[1] * .75))][1:-1] + [p[-1]]
    return p
LAKE = rounded(L.LAKE); ISLES = [rounded(i) for i in L.ISLES]; UPPER = rounded(L.UPPER, 1)
L.LAKE = LAKE; L.UPPER = UPPER

def _crescent():
    a = [q for q in LAKE if q[1] > 338 and -53.3 < q[0] < -17.4]; a = sorted(a); c = (-36., 312.); return a + [(c[0] + (x - c[0]) * 1.27, c[1] + (y - c[1]) * 1.27) for x, y in a[::-1]]
CRESCENT = _crescent()
OVAL = (-6.5, -243.6, 40.5)          # centre and half length of the straights, read off the satellite view
MOUND = (-99.5, -99.)
def oval(r, n=40): cx, cy, h = OVAL; return [(cx + r * math.cos(a), cy + h + r * math.sin(a)) for a in np.linspace(0, math.pi, n)] + [(cx + r * math.cos(a), cy - h + r * math.sin(a)) for a in np.linspace(math.pi, 2 * math.pi, n)]
CLASS = ['grass', 'path', 'concrete', 'pavers', 'kerb', 'asphalt', 'turf', 'blue', 'clay', 'court', 'water', 'rubber', 'sand', 'courtgreen', 'void']
LOW = {'asphalt': -.13}
def shapes():
    """(priority, class, polygon) for everything drawn on the ground."""
    S = []; add = lambda pr, c, *ps: S.extend((pr, c, p) for p in ps)
    for i, t, p, w in L.roads:
        q = curve(p, 1); add(20, 'kerb', *strip(q, w + .36)); add(30, 'asphalt', *strip(q, w))
    for p in L.parking: add(20, 'kerb', *strip(p + p[:1], .36)); add(30, 'asphalt', p)
    for i, t, p, w in L.paths:
        s = t.get('surface', ''); c = 'concrete' if s.startswith('concrete') or t.get('footway') == 'sidewalk' or s == '' and not L.inside(L.PARK, *L.centre(p)) else 'pavers' if s in ('paving_stones', 'paved') else 'path'
        add(16 if c != 'path' else 15, c, *strip(curve(p) if c == 'path' else p, w))
    for i, t, p in L.stairs: add(16, 'concrete', *strip(p, 2.4))
    for i, t, p in L.plazas: add(17, 'pavers' if t.get('surface') != 'asphalt' else 'path', p)
    add(17, 'concrete', CRESCENT); add(18, 'pavers', [(GARDEN[0] + 3 * math.cos(a), GARDEN[1] + 3 * math.sin(a)) for a in np.linspace(0, 6.283, 9)[:-1]])
    for i, t, p in L.pitches:
        s, sp, k = t.get('surface', ''), t.get('sport', ''), t.get('leisure')
        if i in (31969862, 444209253, 1079337164): continue
        if k == 'track': add(24, 'blue', p)
        elif k == 'playground': add(24, 'rubber', p)
        elif sp == 'tennis': add(26, 'court', p)
        elif i == 1026251064: add(24, 'blue', p)
        elif s == 'sand': add(25, 'sand', p)
        elif s == 'artificial_turf': add(23, 'turf', p)
    for i in (1389925347, 1389925348, 1389925349, 1389925350, 1389925351): add(25, 'courtgreen', L.closed(L.BY[i][1]))
    add(24, 'blue', oval(46.2), [(29, -320), (39.7, -320), (39.7, -166), (29, -166)]); add(25, 'turf', oval(36.2)); add(24.5, 'blue', [(-59.4, -198), (-55.2, -198), (-55.2, -282), (-59.4, -282)])
    add(24, 'clay', *strip(L.closed(L.BY[1079337153][1]) + L.closed(L.BY[1079337153][1])[:1], .1))
    f = [q for q in L.closed(L.BY[255867440][1])]; add(23.5, 'clay', *strip(f + f[:1], 3.4))
    c = MOUND; add(24, 'clay', [(c[0] + 14.4, c[1] + 14.4)] + [(c[0] + max(-99, min(14.4, 29 * math.cos(a))), c[1] + min(14.4, 29 * math.sin(a))) for a in np.linspace(math.radians(150), math.radians(300), 24)]); add(25, 'turf', [(c[0] + 11, c[1] + 11), (c[0] - 13.5, c[1] + 13.5), (c[0] - 13.5, c[1] - 13.5), (c[0] + 11, c[1] - 13.5)]); add(26, 'clay', [(c[0] + 2.7 * math.cos(a), c[1] + 2.7 * math.sin(a)) for a in np.linspace(0, 6.28, 18)[:-1]], [(c[0] + 17 + 4 * math.cos(a), c[1] + 17 + 4 * math.sin(a)) for a in np.linspace(0, 6.28, 18)[:-1]])
    add(50, 'void', L.closed(L.BY[30594195][1]))                # the centre has its own floor, with pools sunk into it
    add(40, 'water', LAKE, UPPER); add(41, 'grass', *ISLES)
    return S
def inner(p, d):
    """Shape moved inwards by d."""
    q = np.asarray(subdivide(p, 3.), float); a = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(q, np.roll(q, -1, 0))); t = np.roll(q, -1, 0) - np.roll(q, 1, 0); n = np.column_stack([-t[:, 1], t[:, 0]]) / np.linalg.norm(t, axis=1)[:, None] * (1 if a > 0 else -1); r = q + n * d; return [tuple(v) for v in r[seg_dist(r, p) > d * .93]]

def make():
    """Returns points, triangles, class index per triangle."""
    S = shapes(); x0, x1, y0, y1 = L.X0, L.X1, L.Y0, L.Y1; V, F, O = [], [], []
    def clip(p):                                      # keep inside the modelled rectangle
        for ax, lim, sg in ((0, x0, 1), (0, x1, -1), (1, y0, 1), (1, y1, -1)):
            out = []
            for a, b in zip(p, p[1:] + p[:1]):
                ia, ib = (a[ax] - lim) * sg >= 0, (b[ax] - lim) * sg >= 0
                if ia: out.append(a)
                if ia != ib: t = (lim - a[ax]) / (b[ax] - a[ax]); out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            p = out
            if len(p) < 3: return None
        return p
    for pr, c, p in [(0, 'grass', [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])] + S:
        p = clip([tuple(q) for q in p])
        if p and sum(u[0] * w[1] - w[0] * u[1] for u, w in zip(p, p[1:] + p[:1])) < 0: p = p[::-1]
        if p: b = len(V); V += p; F.append(list(range(b, b + len(p)))); O.append((pr, CLASS.index(c)))
    G = np.random.default_rng(2)
    for step, (a, b, c, d) in ((14., (x0, x1, y0, y1)), (4., (-200, 130, 40, 430)), (2., (-120, 45, 175, 370))):
        gx, gy = np.meshgrid(np.arange(a + step / 2, b, step), np.arange(c + step / 2, d, step)); q = np.column_stack([gx.ravel(), gy.ravel()]) + G.uniform(-step * .22, step * .22, (gx.size, 2)); V += [tuple(v) for v in q]
    v, _, f, _, _, _ = delaunay_2d_cdt([Vector(q) for q in V], [], F, 0, .012, False)
    P = np.array([tuple(q) for q in v]); T = np.array(list(f)); a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]; u, w = b - a, c - a; area = (u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]) / 2; k = np.abs(area) > 1e-5; T, area = T[k], area[k]; T[area < 0] = T[area < 0][:, ::-1]
    # which shape does each triangle belong to?  the highest one that covers its middle
    M = P[T].mean(1); n = 8.; cx, cy = ((M[:, 0] - x0) / n).astype(int), ((M[:, 1] - y0) / n).astype(int); W = int((x1 - x0) / n) + 1; key = cy * W + cx; order = np.argsort(key, kind='stable'); ks = key[order]; cl = np.zeros(len(T), int)
    for i in sorted(range(len(F)), key=lambda i: O[i][0]):
        q = np.array([V[j] for j in F[i]]); lo, hi = q.min(0), q.max(0); r0, r1 = int((lo[1] - y0) / n), int((hi[1] - y0) / n); c0, c1 = int((lo[0] - x0) / n), int((hi[0] - x0) / n)
        idx = np.concatenate([order[np.searchsorted(ks, r * W + c0):np.searchsorted(ks, r * W + c1, 'right')] for r in range(r0, r1 + 1)])
        if len(idx): cl[idx[within(M[idx], q)]] = O[i][1]
    return P, T, cl
