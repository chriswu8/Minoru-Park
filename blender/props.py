"""Park furniture, cars, birds and sports gear, each drawn at the origin and put in place with P.placed()."""
import math, random, numpy as np
import pieces as P
from pieces import add, box, beam, tube, lathe, plate, placed, loose
PI = math.pi; R = random.Random(11)
def bench():
    for i in range(4): box((-.9, -.24 + i * .125, .43), (.9, -.14 + i * .125, .47), 'wood')
    for i in range(3): box((-.9, .25 + i * .03, .56 + i * .125), (.9, .285 + i * .03, .66 + i * .125), 'wood')
    for x in (-.7, .7): box((x - .03, -.22, 0), (x + .03, .26, .43), 'darkmetal'); beam((x, .24, .40), (x, .34, .92), .05, .04, 'darkmetal')
def lounger(mat='orange'):          # the wide wooden-slat chairs by the lake
    for i in range(5): beam((-.24 + i * .12, .42, .98), (-.24 + i * .12, .12, .30), .105, .02, mat); beam((-.24 + i * .12, .14, .31), (-.24 + i * .12, -.38, .38), .105, .02, mat)
    for s in (-1, 1): box((s * .36 - .06, -.42, .54), (s * .36 + .06, .30, .565), mat); beam((s * .33, -.36, 0), (s * .33, -.36, .54), .09, .03, mat); beam((s * .33, .26, 0), (s * .33, .26, .54), .09, .03, mat)
def picnic():
    for i in range(5): box((-.95, -.36 + i * .15, .72), (.95, -.23 + i * .15, .76), 'wood')
    for s in (-1, 1): box((-.95, s * .72 - .14, .42), (.95, s * .72 + .14, .46), 'wood')
    for x in (-.65, .65): beam((x, -.75, 0), (x, .1, .72), .07, .05, 'darkmetal'); beam((x, .75, 0), (x, -.1, .72), .07, .05, 'darkmetal'); beam((x, -.8, .39), (x, .8, .39), .05, .05, 'darkmetal')
def bin_(): lathe([(.27, 0), (.28, .85), (.30, .87), (.24, .98), (.0, 1.0)], (0, 0, 0), 'greenmetal', 12)
def lamp():
    tube([(0, 0, 0), (0, 0, 4.6)], [.075, .05], 'darkmetal', 8); lathe([(.14, 0), (.13, .25), (.07, .3)], (0, 0, 0), 'darkmetal', 8); box((-.10, -.08, 4.55), (.62, .08, 4.62), 'darkmetal'); box((.12, -.06, 4.53), (.58, .06, 4.55), 'lampglass', solid=False)
def mast(h=24.):
    tube([(0, 0, 0), (0, 0, h)], [.22, .11], 'steel', 8); lathe([(.45, 0), (.45, .5), (.0, .5)], (0, 0, 0), 'kerb', 10)
    for k in (0, 1): box((-1.6, -.06, h - .4 - k * .9), (1.6, .06, h - .3 - k * .9), 'steel', solid=False); [box((x - .2, -.22, h - .75 - k * .9), (x + .2, .12, h - .42 - k * .9), 'lampglass', solid=False) for x in (-1.3, -.65, 0, .65, 1.3)]
def goose():
    n, m = 10, 7; V = [(.36 * math.cos(PI * i / (m - 1)) - .02, .135 * math.sin(PI * i / (m - 1)) ** .8 * math.cos(2 * PI * j / n), .33 + .125 * math.sin(PI * i / (m - 1)) ** .8 * math.sin(2 * PI * j / n) + (.05 if i > m - 3 else 0)) for i in range(m) for j in range(n)]; add('brown', V, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)], smooth=True)
    tube([(.26, 0, .37), (.36, 0, .50), (.36, 0, .66), (.40, 0, .74)], [.06, .036, .03, .036], 'black', 7); tube([(.37, 0, .745), (.43, 0, .75), (.52, 0, .72)], [.038, .042, .012], 'black', 7); box((.36, -.045, .705), (.415, .045, .74), 'white'); lathe([(0, 0), (.09, .02), (.10, .1), (0, .14)], (.16, 0, .24), 'cream', 8)
    for s in (-1, 1): tube([(0, s * .05, .22), (.01, s * .05, .02)], .012, 'black', 4); box((-.01, s * .05 - .04, 0), (.09, s * .05 + .04, .015), 'black')
def car(c):
    """Rounded little saloon or SUV built from cross-sections."""
    suv = R.random() < .45; H = 1.68 if suv else 1.44; body = f'car{c}'; Lh = 2.3; X = [-Lh, -Lh * .93, -Lh * .62, -Lh * .30, .18, .42, Lh * .52, Lh * .93, Lh]
    belt = [.70, .84, .92, .93, .93, .92, .84, .72, .60]; wid = [.72, .84, .90, .91, .91, .91, .89, .80, .66]; V, F = [], []
    for x, b, w in zip(X, belt, wid): V += [(x, -w, .24), (x, -w * 1.0, .52), (x, -w * .97, b - .06), (x, -w * .86, b), (x, w * .86, b), (x, w * .97, b - .06), (x, w, .52), (x, w, .24)]
    n = 8
    for i in range(len(X) - 1): F += [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for j in range(n)]
    F += [tuple(range(n))[::-1], tuple(range((len(X) - 1) * n, len(X) * n))]; add(body, V, [f[::-1] for f in F], smooth=True)
    r0, r1, a0, a1 = (-2.1, .95, -1.75, .15) if suv else (-1.75, 1.0, -1.05, .10); W0, W1 = .82, .64; z0, z1 = .90, H; q = [(r0, -W0, z0), (r1, -W0, z0), (r1, W0, z0), (r0, W0, z0), (a0, -W1, z1 - .05), (a1, -W1, z1 - .05), (a1, W1, z1 - .05), (a0, W1, z1 - .05)]; add('glass', q, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], solid=False)
    add(body, [(a0 - .04, -W1 - .02, z1 - .06), (a1 + .06, -W1 - .02, z1 - .06), (a1 + .06, W1 + .02, z1 - .06), (a0 - .04, W1 + .02, z1 - .06), (a0 + .12, -W1 + .1, z1), (a1 - .12, -W1 + .1, z1), (a1 - .12, W1 - .1, z1), (a0 + .12, W1 - .1, z1)], [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], solid=False)
    for s in (-1, 1):
        for x in ((a0 + a1) / 2 - .1, a0 + .02, a1): beam((x if x != a1 else a1, s * (W1 + .01), z1 - .06), (x + (0 if abs(x - (a0 + a1) / 2 + .1) < .01 else (r0 - a0) * .9 if x == a0 + .02 else (r1 - a1) * .92), s * (W0 + .01), z0), .07, .03, body, solid=False)
        for x in (-1.38, 1.40): N = 14; add('tyre', [(x + .33 * math.cos(2 * PI * j / N), s * y, .33 + .33 * math.sin(2 * PI * j / N)) for y in (.70, .93) for j in range(N)], [(j, (j + 1) % N, N + (j + 1) % N, N + j) for j in range(N)] + [tuple(range(N, 2 * N)), tuple(range(2 * N - 1, N - 1, -1))], solid=False); add('steel', [(x + .20 * math.cos(2 * PI * j / 10), s * .94, .33 + .20 * math.sin(2 * PI * j / 10)) for j in range(10)], [tuple(range(10)), tuple(range(10))[::-1]], solid=False)
        box((Lh - .22, s * .62 - .16, .58), (Lh - .02, s * .62 + .16, .70), 'white', solid=False); box((-Lh + .0, s * .66 - .12, .62), (-Lh + .1, s * .66 + .12, .78), 'red', solid=False)
def boulder(mat='boulder', s=1.):
    rng = np.random.default_rng(R.randrange(10 ** 6)); n, m = 8, 5; V = []; k = rng.uniform(.75, 1.2, (m + 1, n)); a, b, c = rng.uniform(.75, 1.25, 3)
    for i in range(m + 1):
        t = PI * i / m
        for j in range(n): q = k[i, j] if 0 < i < m else 1; V.append((math.sin(t) * math.cos(2 * PI * j / n) * .6 * a * q * s, math.sin(t) * math.sin(2 * PI * j / n) * .5 * b * q * s, (math.cos(t) * .42 * c * (.9 + .1 * q) + .12) * s))
    add(mat, V, [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(m) for j in range(n)])
def goal(w=7.32, h=2.44, d=1.9):
    for y in (-w / 2, w / 2): tube([(0, y, 0), (0, y, h)], .06, 'white', 8); tube([(0, y, h), (d * .4, y, h), (d, y, 0)], .025, 'white', 5)
    tube([(0, -w / 2, h), (0, w / 2, h)], .06, 'white', 8)
    with loose(): add('net', [(d * .4, -w / 2, h), (d * .4, w / 2, h), (d, w / 2, 0), (d, -w / 2, 0), (0, -w / 2, 0), (0, -w / 2, h), (0, w / 2, 0), (0, w / 2, h)], [(0, 1, 2, 3), (4, 5, 0, 3), (6, 7, 1, 2), (5, 7, 1, 0)], uv=[(0, 0), (5, 0), (5, 2), (0, 2)] * 4)
def fence(p, h=1.2, mat='mesh', post='darkmetal', gap=3., solid=True):
    import ground as G
    for a, b in zip(p, p[1:]):
        l = math.dist(a, b)
        if l < .1: continue
        n = max(1, round(l / gap)); z = lambda q: float(G.height([q])[0])
        paths = [(q, w) for _, _, q, w in __import__('layout').paths if min(math.dist(q[0], a), math.dist(q[-1], a), math.dist(q[len(q) // 2], a)) < 250]; gate = lambda q: any(G.seg_dist(np.array([q]), r, False)[0] < w / 2 + .5 for r, w in paths); at = lambda t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        cut = [i for i in range(n) if any(gate(at((i + s) / n)) for s in (0, .25, .5, .75, 1))]
        if cut:                                   # leave an opening wherever a path goes through
            runs = []; i = 0
            while i < n:
                if i in cut: i += 1; continue
                j = i
                while j < n and j not in cut: j += 1
                runs.append((at(i / n), at(j / n))); i = j
            for r in runs: _panel(r[0], r[1], h, mat, post, gap, solid)
        else: _panel(a, b, h, mat, post, gap, solid)
def _panel(a, b, h, mat, post, gap, solid):
    import ground as G
    if True:
        l = math.dist(a, b); n = max(1, round(l / gap)); z = lambda q: float(G.height([q])[0])
        for i in range(n + 1): q = (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n); tube([(*q, z(q) - .1), (*q, z(q) + h + .04)], .03 if h < 3 else .045, post, 5, solid=False)
        za, zb = z(a), z(b); beam((*a, za + h), (*b, zb + h), .045, .045, post, solid=False); add(mat, [(*a, za + .04), (*b, zb + .04), (*b, zb + h), (*a, za + h)], [(0, 1, 2, 3)], uv=[(0, 0), (l / 1.1, 0), (l / 1.1, h / 1.1), (0, h / 1.1)], solid=solid)
def line(p, w=.1, mat='line', z=.022, close=False):
    import ground as G
    q = list(p) + (list(p[:1]) if close else []); V, F = [], []
    for (ax, ay), (bx, by) in zip(q, q[1:]):
        l = math.hypot(bx - ax, by - ay)
        if l < .01: continue
        ux, uy = (bx - ax) / l * w / 2, (by - ay) / l * w / 2; n = len(V); V += [(ax - ux - uy, ay - uy + ux, z), (ax - ux + uy, ay - uy - ux, z), (bx + ux + uy, by + uy - ux, z), (bx + ux - uy, by + uy + ux, z)]; F.append((n, n + 1, n + 2, n + 3))
    if V: add(mat, V, F, solid=False)
def arc(cx, cy, r, a0, a1, n=24): return [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in np.linspace(a0, a1, n)]
def soccer(x0, x1, y0, y1, mat='line', goals=True, k=1.):
    """Pitch markings, long way along x or y; k scales the boxes for small pitches."""
    long_x = x1 - x0 > y1 - y0; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; Lh, Wh = ((x1 - x0) / 2, (y1 - y0) / 2) if long_x else ((y1 - y0) / 2, (x1 - x0) / 2)
    with placed(0 if long_x else PI / 2, cx, cy, 0):
        line([(-Lh, -Wh), (Lh, -Wh), (Lh, Wh), (-Lh, Wh)], mat=mat, close=True); line([(0, -Wh), (0, Wh)], mat=mat); line(arc(0, 0, 9.15 * k, 0, 2 * PI, 48), mat=mat); line(arc(0, 0, .12, 0, 2 * PI, 8), .2, mat)
        for s in (-1, 1):
            for d, w in ((16.5, 20.15), (5.5, 9.16)): line([(s * Lh, -w * k), (s * (Lh - d * k), -w * k), (s * (Lh - d * k), w * k), (s * Lh, w * k)], mat=mat)
            q = math.acos(5.5 / 9.15); line([(s * x, y) for x, y in arc(Lh - 11 * k, 0, 9.15 * k, PI - q, PI + q, 14)], mat=mat)
            for t in (-1, 1): line([(s * x, t * y) for x, y in arc(Lh, Wh, 1, PI, 1.5 * PI, 7)], mat=mat)
            if goals:
                with placed(0 if s > 0 else PI, s * Lh, 0, 0): goal(7.32 * (k if k < .8 else 1), 2.44 if k > .8 else 2.)
def tennis(cx, cy):          # long way north-south
    with placed(PI / 2, cx, cy, 0):
        line([(-11.89, -5.49), (11.89, -5.49), (11.89, 5.49), (-11.89, 5.49)], .08, close=True)
        for s in (-1, 1): line([(-11.89, s * 4.12), (11.89, s * 4.12)], .06); line([(s * 6.4, -4.12), (s * 6.4, 4.12)], .06)
        line([(-6.4, 0), (6.4, 0)], .06)
        for s in (-1, 1): tube([(0, s * 6.0, 0), (0, s * 6.0, 1.08)], .045, 'greenmetal', 6)
        add('mesh', [(0, -6, .05), (0, 6, .05), (0, 6, 1.05), (0, 0, .93), (0, -6, 1.05)], [(0, 1, 2, 3, 4)], uv=[(0, 0), (12, 0), (12, 1), (6, .9), (0, 1)]); [beam((0, a * 6, 1.04 if a else .92), (0, b * 6, 1.04 if b else .92), .02, .06, 'white', solid=False) for a, b in ((-1, 0), (0, 1))]
