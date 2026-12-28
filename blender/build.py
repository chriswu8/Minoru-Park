"""Builds Minoru Park (Richmond, BC) from OpenStreetMap data.   blender -b -P build.py -- [game] [blend]
game -> game/world/park.glb + park.json      blend -> minoru-park.blend"""
import os, sys, json, math, random, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
import layout as L, ground as G, pieces as P
from pieces import add, box, flat, walls
T0 = time.time(); HERO = {}
try: import heroes; HERO = heroes.HERO
except ImportError: heroes = None
P.start()

# ------------------------------------------------------------------ ground
V2, T, cl = G.make(); z = G.height(V2)
lake = np.full(len(V2), 1e9); wet = np.zeros(len(V2), bool); isl = np.zeros(len(V2), bool)
for q in G.ISLES: isl |= G.within(V2, q)
wet = (G.within(V2, G.LAKE) & ~isl); shore = np.minimum.reduce([G.seg_dist(V2, q) for q in [G.LAKE] + G.ISLES]); z = np.where(isl, .06 * np.minimum(shore / 2, 1) - .02, z); G.settle_on(V2, T, z, [G.LOW.get(G.CLASS[c], 0) for c in cl]); up = G.within(V2, G.UPPER); us = G.seg_dist(V2, G.UPPER)
wood = np.array([0.] * len(V2)); con = np.array([(t[1], t[2]) for t in L.plant() if t[0][:3] in ('fir', 'ced', 'atl', 'seq', 'pin')])
for i in range(0, len(V2), 5000): wood[i:i + 5000] = np.clip(np.exp(-((V2[i:i + 5000, None] - con) ** 2).sum(2) / 26).sum(1) * 1.5 - .15, 0, 1)
for k, name in enumerate(G.CLASS):
    t = T[cl == k]
    if not len(t) or name == 'void': continue
    zz = z + G.LOW.get(name, 0); mat = name
    if name == 'water': zz = np.where(wet, -.12 - np.minimum(1.5, shore * .55), np.where(up, z - .15 - np.minimum(.6, us * .5), z)); mat = 'bed'
    V = np.column_stack([V2, zz]); add(mat, V, t, col=np.column_stack([np.ones(len(V)), wood if name == 'grass' else 0 * wood, 0 * wood, np.ones(len(V))]), smooth=True, solid=True)
# kerbs: where a low surface meets a higher one, stand a small wall between them
low = np.isin(cl, [G.CLASS.index(n) for n in G.LOW]); E = {}
for f in np.nonzero(low)[0]:
    a, b, c = T[f]
    for e in ((a, b), (b, c), (c, a)): E[e] = f
hi = {}
for f in np.nonzero(~low)[0]:
    a, b, c = T[f]
    for e in ((a, b), (b, c), (c, a)): hi[e] = f
Vk, Fk = [], []
for (a, b), f in E.items():
    if (b, a) in hi: n = len(Vk); Vk += [(*V2[a], z[a] - .13), (*V2[b], z[b] - .13), (*V2[b], z[b]), (*V2[a], z[a])]; Fk.append((n + 1, n, n + 3, n + 2))
add('kerb', Vk, np.array(Fk), solid=True)
flat([(x, y) for x, y in G.grow(G.LAKE, .6)] if hasattr(G, 'grow') else G.LAKE, G.WATER, 'water', solid=False)
flat(G.UPPER, .52, 'water', solid=False)
print('ground', round(time.time() - T0, 1))

# ------------------------------------------------------------------ buildings all around
STY = dict(house='house', semidetached_house='house', terrace='house', garage='house', shed='house', apartments='tower_white', residential='tower_white', retail='shop', commercial='office', office='office', hotel='tower_white', hospital='office', government='office', school='office', parking='render_grey')
LV = dict(house=2, semidetached_house=2, terrace=3, garage=1, shed=1, apartments=4, retail=2, commercial=3, hotel=4, office=4, hospital=5, roof=1, parking=3, public=1, church=2)
R = random.Random(3)
for i, t, p in L.buildings:
    if i in HERO: continue
    k = t['building']; n = float(str(t.get('building:levels', LV.get(k, 2))).split(';')[0]); h = n * 3 + .4; x, y = L.centre(p); s = STY.get(k, 'office'); area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))) / 2; zb = -.2
    if k == 'roof': flat(p, 3.4, 'roofing'); walls(p, 3.1, 3.4, 'render_white'); p = P.ccw(p); add('render_white', [(*a, 3.1) for a in p], [tuple(range(len(p)))[::-1]]); [P.tube([(x + (a - x) * .92, y + (b - y) * .92, -.1), (x + (a - x) * .92, y + (b - y) * .92, 3.2)], .09, 'steel') for a, b in p]; continue
    if k == 'apartments' and n > 8: s = 'tower_brick' if i in (255867321, 255867322, 255867325) else R.choice(('tower_white', 'tower_glass', 'tower_white'))
    walls(p, zb, h, s, bay=3.2 if n > 1 or area > 200 else None)
    if s == 'house' and len(p) < 14:
        c = np.array([x, y]); q = [tuple(c + (np.array(a) - c) * 1.07) for a in p]; r = [tuple(c + (np.array(a) - c) * .22) for a in p]; hh = min(3.2, math.sqrt(area) * .28); m = len(p); q, r = P.ccw(q), P.ccw(r); add('shingle', [(*a, h - .1) for a in q] + [(*a, h + hh) for a in r], [(j, (j + 1) % m, m + (j + 1) % m, m + j) for j in range(m)] + [tuple(range(m, 2 * m))]); add('white', [(*a, h - .1) for a in q], [tuple(range(m))[::-1]])   # and the underside of the eaves
    else:
        flat(p, h - .5, 'roofing'); walls(p, h - .5, h, 'render_grey', out=False)
        if area > 350 and n > 3: a = math.sqrt(area) * .14; box((x - a, y - a * .7, h - .5), (x + a, y + a * .7, h + 2.6), 'render_grey')
if heroes: heroes.build()
print('buildings', round(time.time() - T0, 1))

# ------------------------------------------------------------------ trees
GRASS = lambda x, y: not (G.within(np.array([[x, y]]), G.LAKE)[0] and not any(G.within(np.array([[x, y]]), q)[0] for q in G.ISLES)) and not G.within(np.array([[x, y]]), G.CRESCENT)[0] and min(G.seg_dist(np.array([[x, y]]), p, False)[0] for _, _, p, _ in L.paths) > .9
ROOM = lambda x, y: min(G.seg_dist(np.array([[x, y]]), p, False)[0] - w / 2 for _, _, p, w in L.paths) > .45
trees = [t for t in L.plant() if ROOM(t[1], t[2]) and (not L.inside(L.PARK, t[1], t[2]) or GRASS(t[1], t[2]))]; tz = np.min([G.height([(t[1] + a, t[2] + b) for t in trees]) for a, b in ((0, 0), (.45, 0), (-.45, 0), (0, .45), (0, -.45))], axis=0)
keep = [i for i, t in enumerate(trees) if not any(G.within(np.array([[t[1], t[2]]]), b[2])[0] for b in L.buildings if abs(b[2][0][0] - t[1]) < 120 and abs(b[2][0][1] - t[2]) < 120)]
# a crown must not reach through the glass of the centre
SIZE = json.load(open(os.path.join(P.GAME, 'assets', 'trees.json')))['plants']; MC = L.closed(L.BY[30594195][1])
for i in keep:
    t = trees[i]; r = SIZE.get(t[0] + '_0', {}).get('r')
    if r and abs(t[1] + 115) < 70 and abs(t[2] + 280) < 90: d = G.seg_dist(np.array([(t[1], t[2])]), MC)[0] - .4; trees[i] = (*t[:4], min(t[4], max(.3, d / r)), *t[5:])
plants = [[t[0], t[1], t[2], round(float(tz[i]) - .08, 2), t[3], t[4], t[5]] for i, t in ((i, trees[i]) for i in keep)]
if heroes: plants += heroes.greenery()
parts = P.finish()
import geese; FLOCKS = geese.flocks(plants)
print('trees', len(plants), round(time.time() - T0, 1))
jobs = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['game']
if 'game' in jobs:
    W = os.path.join(P.GAME, 'world'); [o.select_set(True) for o in P.COLL.objects]; bpy.context.view_layer.objects.active = P.COLL.objects[0]
    bpy.ops.export_scene.gltf(filepath=os.path.join(W, 'park.glb'), use_selection=True, export_format='GLB', export_materials='PLACEHOLDER', export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_animations=False, export_yup=True)
    mats = {m: {**P.MATS[m], 'nor': bool(P.MATS[m]['tex'] and os.path.exists(os.path.join(P.TEX, P.MATS[m]['tex'] + '_nor.jpg'))), 'arm': bool(P.MATS[m]['tex'] and os.path.exists(os.path.join(P.TEX, P.MATS[m]['tex'] + '_arm.jpg')))} for m in {m for q in parts.values() for m in q}}
    paths = [[[round(a, 2), round(b, 2)] for a, b in (G.curve(p) if t.get('surface') != 'concrete' else p)] for i, t, p, w in L.paths if sum(L.inside(L.PARK, *q) for q in p) > len(p) / 2] + [[[round(a, 2), round(b, 2)] for a, b in p] for i, t, p in L.decks]
    def outside(p):                             # the walkable stretch: not inside a building or off the edge of the map
        runs, cur = [], []
        for q in p:
            if abs(q[0]) < 388 and not any(L.inside(b, *q) or G.seg_dist(np.array([q]), b)[0] < 2.6 for _, _, b in L.buildings if abs(b[0][0] - q[0]) < 260 and abs(b[0][1] - q[1]) < 260): cur.append(q)
            else: runs.append(cur); cur = []
        return max(runs + [cur], key=len)
    paths = [q for q in map(outside, paths) if len(q) > 1]
    json.dump(dict(parts=parts, materials=mats, plants=plants, paths=paths, park=L.PARK, lake=G.LAKE, isles=G.ISLES, water=G.WATER, geese=FLOCKS, **(heroes.extra() if heroes else {})), open(os.path.join(W, 'park.json'), 'w'), separators=(',', ':')); print('game files', round(time.time() - T0, 1))
    import maps; maps.save(plants, z, V2, T)
if 'blend' in jobs:
    import blendfile; blendfile.finish(plants, parts, FLOCKS, heroes.centre.extra())
