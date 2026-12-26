"""Turns the OpenStreetMap download into plain shapes in metres.  East is +x, north is +y; the origin is the middle of the park."""
import json, math, os, random
HERE = os.path.dirname(os.path.abspath(__file__)); LA0, LO0 = 49.1662, -123.1441; KX, KY = 111320 * math.cos(math.radians(LA0)), 111200
X0, X1, Y0, Y1 = -400., 420., -520., 440.          # ground that is modelled in detail
def m(la, lo): return ((lo - LO0) * KX, (la - LA0) * KY)
RAW = json.load(open(os.path.join(HERE, 'map', 'osm.json'), encoding='utf8'))['elements']
def pts(g): return [m(q['lat'], q['lon']) for q in g if q]
def closed(p): return p[:-1] if len(p) > 3 and p[0] == p[-1] else p
WAYS = [(e['id'], e.get('tags', {}), pts(e['geometry'])) for e in RAW if e['type'] == 'way' and e.get('geometry')]
BY = {i: (t, p) for i, t, p in WAYS}
def centre(p): return sum(a for a, _ in p) / len(p), sum(b for _, b in p) / len(p)
def inside(p, x, y):
    r = False
    for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax: r = not r
    return r
def near(p, a=0): return any(X0 - a < x < X1 + a and Y0 - a < y < Y1 + a for x, y in p)
PARK = closed(BY[584480029][1])
REL = {e['id']: e for e in RAW if e['type'] == 'relation'}
def rel(i, role): return [closed(pts(q['geometry'])) for q in REL[i]['members'] if q['role'] == role and q.get('geometry')]
LAKE, ISLES = rel(1710825, 'outer')[0], rel(1710825, 'inner'); UPPER = closed(BY[1389456531][1])
CANAL = [BY[723556064][1], BY[1389456530][1]]

SKIP = {128132417}
WIDE = dict(footway=2.6, path=2., cycleway=2.4, pedestrian=4., steps=2.4, service=6., residential=8.5, tertiary=9., unclassified=8., secondary=9., secondary_link=5., primary=8., busway=7., living_street=6.)
ROADS = ('service', 'residential', 'tertiary', 'unclassified', 'secondary', 'secondary_link', 'primary', 'busway')
def width(t):
    k = t['highway']
    if t.get('footway') == 'sidewalk': return 2.
    if t.get('service') in ('parking_aisle', 'alley', 'driveway'): return 5.5
    if t.get('lanes') and k in ROADS and k != 'service': return max(3.6, 3.4 * float(t['lanes']) + .6)
    return WIDE.get(k, 3.)
paths, roads, decks, stairs, plazas, crossings = [], [], [], [], [], []
for i, t, p in WAYS:
    k = t.get('highway')
    if not k or k in ('corridor', 'construction') or t.get('indoor') == 'yes' or t.get('tunnel') or float(t.get('layer', 0) or 0) < 0 or not near(p): continue
    if t.get('area') == 'yes': plazas.append((i, t, closed(p))); continue
    if k in ROADS:
        if not t.get('bridge'): roads.append((i, t, p, width(t)))
    elif t.get('footway') == 'crossing': crossings.append((i, t, p))
    elif t.get('bridge'): decks.append((i, t, p))
    elif k == 'steps': stairs.append((i, t, p))
    else: paths.append((i, t, p, width(t)))
parking = [closed(p) for i, t, p in WAYS if t.get('amenity') == 'parking' and 'building' not in t and t.get('parking', 'surface') in ('surface', 'street_side', 'lane') and near(p)]
buildings = []
for i, t, p in WAYS:
    if 'building' in t and len(p) > 3: buildings.append((i, t, closed(p)))
for i, e in REL.items():
    t = e.get('tags', {})
    if 'building' in t:
        for p in rel(i, 'outer'):
            if len(p) > 2: buildings.append((i, t, p))
pitches = [(i, t, closed(p)) for i, t, p in WAYS if t.get('leisure') in ('pitch', 'track', 'playground') and near(p)]
TRACK = [closed(p) for i, t, p in WAYS if i == 31969862]
def node(k, v): return [m(e['lat'], e['lon']) for e in RAW if e['type'] == 'node' and e.get('tags', {}).get(k) == v]
trees = node('natural', 'tree'); benches = node('amenity', 'bench'); lamps = node('highway', 'street_lamp'); masts = node('man_made', 'mast')
fences = [(i, t, p) for i, t, p in WAYS if t.get('barrier') in ('fence', 'hedge') and near(p)]

# ------------------------------------------------------------------ which tree stands where
def px(u, v): return (-36.4 + (u - 500) * .2576, 244.6 - (v - 500) * .2576)          # position read off the 1000-pixel view of the lakes
PURPLE = [px(*q) for q in ((320, 365), (262, 470), (290, 760), (445, 395), (220, 925), (105, 822), (735, 30), (700, 175), (280, 630), (390, 720), (660, 20), (300, 745), (610, 730))]
WILLOW = [px(*q) for q in ((680, 290), (672, 320), (662, 395), (365, 295), (470, 325), (380, 290), (435, 340))]
ORANGE = [px(*q) for q in ((465, 545), (685, 588))]
CLUSTER = [((-36, 120), 130, 48), ((40, 170), 60, 40), ((-60, 385), 70, 40), ((85, 215), 30, 55), ((-150, 60), 60, 40), ((-95, 175), 35, 45)]            # conifer woods: middle, reach east-west, reach north-south
def dist(a, b): return math.hypot(a[0] - b[0], a[1] - b[1])
def conifers(x, y): return max(math.exp(-((x - c[0]) / a) ** 2 - ((y - c[1]) / b) ** 2) for c, a, b in CLUSTER)
def plant():
    R = random.Random(7); out = []; pk = PARK
    for n, (x, y) in enumerate(trees):
        if not (-640 < x < 660 and -760 < y < 520): continue
        inp = inside(pk, x, y); near_ = sorted(dist((x, y), q) for q in trees if abs(q[0] - x) < 14 and abs(q[1] - y) < 14)[1:3]; gap = near_[0] if near_ else 14.; tint = (1., 1., 1.); q = R.random(); c = conifers(x, y) if inp or y > 0 and -200 < x < 130 else 0
        if min(dist((x, y), w) for w in ORANGE) < 5: s, tint = 'cedarw1', (2.6, 1.25, .8)
        elif min(dist((x, y), w) for w in PURPLE) < 6: s = R.choice(('plum1', 'plum2'))
        elif min(dist((x, y), w) for w in WILLOW) < 7: s = R.choice(('willow1', 'willow2'))
        elif any(inside(i, x, y) for i in ISLES): s = R.choice(('atlas1', 'atlas2')) if y < 220 else 'street1'
        elif q < c * .95: s = R.choice(('fir1', 'fir1', 'fir2', 'cedarw1', 'cedarw1', 'cedarw2', 'atlas1', 'sequoia1', 'pine1'))
        elif inp: s = R.choice(('bigleaf1', 'bigleaf2', 'oak1', 'oak2', 'oak2', 'birch1', 'plum1', 'street1')) if gap > 6 else R.choice(('oak2', 'birch1', 'street1', 'cedarw2'))
        else: s = R.choice(('street1', 'street1', 'oak2', 'birch1', 'plum1', 'bigleaf2')) if gap > 5 else R.choice(('street1', 'street1', 'plum1'))
        k = R.uniform(.82, 1.12) * (.85 if gap < 4 else 1); g = R.uniform(.82, 1.18); w = R.uniform(-.09, .09); out.append((s, round(x, 2), round(y, 2), round(R.uniform(0, 6.28), 2), round(k, 2), [round(tint[0] * g * (1 + w), 3), round(tint[1] * g, 3), round(tint[2] * g * (1 - w), 3)]))
    return out
