"""Where the geese live: safe spots on the lawns and the water, and which spots have a clear line between them."""
import math, random, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import layout as L, ground as G, pieces as P, heroes
LAND = [(-42, 224, 6), (32.5, 180, 4), (-61.5, 296, 4), (-40, 40, 7), (22, 325, 4)]; WATER = [(-14, 288, 4), (12, 186, 3), (-16, 331, 3), (-50, 312, 3)]; GAP = 1.1
def flocks(plants):
    R = random.Random(8); V, F = [], []
    for o in P.COLL.objects:
        b = np.array(o.bound_box); c = b.mean(0)
        if o.name[:2] in ('s_', 'd_') and max(b[:, 0]) > -130 and min(b[:, 0]) < 110 and max(b[:, 1]) > -50 and min(b[:, 1]) < 400 and np.ptp(b[:, 0]) < 400: k = len(V); V += [v.co[:] for v in o.data.vertices]; F += [tuple(k + i for i in p.vertices) for p in o.data.polygons]
    T = BVHTree.FromPolygons(V, F); PL = np.array([(p[1], p[2]) for p in plants]); LILY = np.array([p[0] == 'lily' for p in plants]); LOWB = np.array([3.6 if p[0][:3] in ('fir', 'ced', 'atl', 'seq', 'pin', 'wil') else 1.2 for p in plants]); down = Vector((0, 0, -1)); decks = [p for p, *_ in heroes.DECKS]; PATHS = []; at = None; cx = cy = 0
    def good(x, y, wet):
        nonlocal PATHS, at
        if at != (cx, cy): at = (cx, cy); PATHS = [(p, w) for _, _, p, w in L.paths if G.seg_dist(np.array([at]), p, False)[0] < 25]
        q = np.array([(x, y)]); d = np.hypot(PL[:, 0] - x, PL[:, 1] - y)
        if wet:
            if not G.within(q, G.LAKE)[0] or min(G.seg_dist(q, i)[0] for i in [G.LAKE] + G.ISLES) < 1.6 or any(G.within(q, i)[0] for i in G.ISLES) or min(G.seg_dist(q, p, False)[0] for p in decks) < 2.6 or d[~LILY].min() < .9: return False
        elif G.within(q, G.LAKE)[0] or G.seg_dist(q, G.LAKE)[0] < 1.6 or any(G.seg_dist(q, p, False)[0] < w / 2 + .4 for p, w in PATHS) or (d < LOWB).any(): return False
        g = G.WATER if wet else float(G.height([(x, y)])[0])
        for a, b in ((0, 0), (.3, 0), (-.3, 0), (0, .3), (0, -.3)):
            h = T.ray_cast(Vector((x + a, y + b, g + 1.3)), down, 1.22)
            if h[0] is not None and h[0].z > g + .10: return False
        return True
    def line(a, b, wet):
        n = max(2, int(math.dist(a, b) / .35)); z = (G.WATER if wet else max(a[2], b[2])) + .3; u, v = Vector((a[0], a[1], z)), Vector((b[0], b[1], z)); return T.ray_cast(u, (v - u).normalized(), (v - u).length)[0] is None and all(good(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, wet) for i in range(1, n))
    out = []
    for wet, S in ((0, LAND), (1, WATER)):
        for cx, cy, n in S:
            N = []; r = 13 if wet else 9
            for _ in range(900):
                if len(N) >= n * 5: break
                a, d = R.uniform(0, 6.283), r * math.sqrt(R.random()); x, y = cx + d * math.cos(a), cy + d * math.sin(a)
                if all(math.dist(q[:2], (x, y)) > GAP for q in N) and good(x, y, wet): N.append((round(x, 2), round(y, 2), G.WATER if wet else round(float(G.height([(x, y)])[0]), 2)))
            K = [[] for _ in N]
            for i in range(len(N)):
                for j in range(i):
                    if math.dist(N[i], N[j]) < (11 if wet else 6.5) and line(N[i], N[j], wet): K[i].append(j); K[j].append(i)
            seen, st = {0}, [0]                                      # keep the spots that can all reach each other
            comps = []; left = set(range(len(N)))
            while left:
                st = [left.pop()]; c = set(st)
                while st:
                    for j in K[st.pop()]:
                        if j not in c: c.add(j); st.append(j)
                left -= c; comps.append(c)
            c = sorted(max(comps, key=len)); new = {k: i for i, k in enumerate(c)}; out.append(dict(water=wet, n=min(n, len(c) // 2), spots=[N[k] for k in c], links=[[new[j] for j in K[k]] for k in c]))
            print('geese', 'water' if wet else 'lawn', (cx, cy), out[-1]['n'], 'birds', len(c), 'spots', sum(map(len, out[-1]['links'])) // 2, 'lines')
    return out
