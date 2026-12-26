"""Trees and shrubs of Minoru Park: leaf pictures, near and middle distance models, and eight-sided pictures for far away.
   blender -b -P make_trees.py -- atlas | plants | far     (writes to game/assets; run plants before far)"""
import os, sys, json, math, random
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, os.path.join(ROOT, 'tools'))
import bpy, numpy as np
from mathutils import Vector
import kit as K, jpcore as C, make_plants as M
from jpcore import emit, PI
OUT = os.path.join(ROOT, 'game', 'assets'); M.ATLAS = os.path.join(OUT, 'leaves.png')
NAMES = ['bigleaf', 'oak', 'birch', 'plum', 'willow', 'fir', 'cedarw', 'atlas', 'pine', 'laurel', 'azaleapink', 'rhodo', 'grass', 'reed', 'bed', 'lily']
CELLS = {n: (i % 4, i // 4) for i, n in enumerate(NAMES)}; M.CELLS = CELLS

# ------------------------------------------------------------------ leaf pictures
def twigs(n, spread, L=.9, sag=0., r=.006, col=(.10, .065, .045), sub=3):
    """A spray with side twigs that branch again, so many small leaves have somewhere to sit."""
    P, D = [], []; G = M.G
    main = np.array([(.03 * math.sin(4 * t), -.47 + L * t, 0) for t in np.linspace(0, 1, 16)]); M.stick(main, np.linspace(r * 1.6, r * .4, 16), col); P += list(main[5:]); D += list(np.gradient(main, axis=0)[5:])
    for i in range(n):
        t = .12 + .84 * i / n; s = 1 if i % 2 else -1; b = main[int(t * 15)]; l = spread * .52 * (1 - .6 * t ** 1.5) * G.uniform(.85, 1.1)
        q = np.array([b + [s * l * u, l * u * .6 - sag * u * u, G.uniform(-.03, .05) * u] for u in np.linspace(0, 1, 9)]); M.stick(q, np.linspace(r * .8, r * .25, 9), col); P += list(q[1:]); D += list(np.gradient(q, axis=0)[1:])
        for j in range(sub):
            e = q[2 + j * 2]; d = q[3 + j * 2] - q[2 + j * 2]; d /= np.linalg.norm(d); w = (1 if j % 2 else -1); d2 = np.array([d[0] * .6 - d[1] * w * .8, d[1] * .6 + d[0] * w * .8, 0]); m = l * .34 * G.uniform(.7, 1.1)
            k = np.array([e + d2 * m * u - [0, sag * .4 * u * u, 0] for u in np.linspace(0, 1, 6)]); M.stick(k, np.linspace(r * .4, r * .15, 6), col); P += list(k[1:]); D += list(np.gradient(k, axis=0)[1:])
    return np.array(P), np.array(D)

def picture(name):
    G = M.G; L, A = M.leaves, M.around
    if name == 'bigleaf': P, D = twigs(9, .95); a, b = A(P, D, 2, .02, 1.); L('maple', a, b, .072, (.115, .205, .040), .38, .6)
    elif name == 'oak': P, D = twigs(10, .92); a, b = A(P, D, 4, .014, .9); L('broad', a, b, .066, (.085, .165, .032), .4, .55)
    elif name == 'birch': P, D = twigs(9, .85, sag=.2, r=.004); a, b = A(P, D, 3, .014, .9); L('oval', a, b - [0, .3, 0], .045, (.16, .265, .055), .38, .55)
    elif name == 'plum': P, D = twigs(10, .9); a, b = A(P, D, 4, .014, .9); L('broad', a, b, .062, (.075, .022, .028), .45, .55)
    elif name == 'willow':
        for x in np.linspace(-.42, .42, 9):
            x += G.normal(0, .025); l = G.uniform(.72, .97); t = np.linspace(0, 1, 40); w = G.uniform(1, 3); q = np.column_stack([x + .018 * np.sin(t * 5 * w + x * 9), -.49 + l * t, G.uniform(-.06, .06) + 0 * t]); M.stick(q, np.linspace(.004, .0012, 40), (.27, .27, .08))
            a, b = A(q[1:], np.gradient(q, axis=0)[1:], 2, .004, .5); L('lance', a, b, .092, (.20, .285, .075), .35, .6)
    elif name in ('fir', 'atlas'):
        P, D = twigs(12, .88, .92, .02 if name == 'fir' else -.05, .008, (.13, .08, .05)); k = 26; i = np.repeat(np.arange(len(P)), k); d = D[i] / np.linalg.norm(D[i], axis=1, keepdims=True); s = np.where(np.arange(len(i)) % 2, 1, -1)[:, None]
        side = np.column_stack([d[:, 1], -d[:, 0], 0 * d[:, 0]]) * s; L('lance', P[i] + G.normal(0, .009, (len(i), 3)), d * .55 + side * G.uniform(.3, 1.2, (len(i), 1)) + G.normal(0, .2, (len(i), 3)), .056 if name == 'fir' else .048, (.050, .105, .040) if name == 'fir' else (.085, .140, .095), .45, .6)
        L('lance', P[i[::4]], d[::4] + side[::4] * .5, .035, (.055, .11, .04) if name == 'fir' else (.09, .14, .09), .4, .6)
    elif name == 'cedarw':
        P, D = twigs(13, .9, .92, .22, .006, (.13, .08, .045)); a, b = A(P, D, 7, .012, .7); L('lance', a, b - [0, .3, 0], .062, (.070, .135, .030), .42, .6)
    elif name == 'pine':
        P, D = twigs(7, .9, .85, r=.009, col=(.15, .09, .05), sub=2); k = 40; i = np.repeat(np.arange(len(P)), k); t = G.uniform(0, 2 * PI, len(i)); d = D[i] / np.linalg.norm(D[i], axis=1, keepdims=True)
        L('needle', P[i] + G.normal(0, .008, (len(i), 3)), d * .7 + np.column_stack([np.cos(t), np.sin(t), G.uniform(-.2, 1, len(t))]), .095, (.075, .150, .050), .4, .6); L('lance', P[i[::4]], d[::4] + G.normal(0, .8, (len(i[::4]), 3)), .085, (.075, .15, .05), .4, .6)
    elif name in ('laurel', 'azaleapink', 'rhodo'):
        P, D = twigs(10, .9); a, b = A(P, D, 4 if name != 'rhodo' else 2, .018, .9); L('oval' if name != 'rhodo' else 'broad', a, b, dict(laurel=.05, azaleapink=.04, rhodo=.12)[name], dict(laurel=(.070, .150, .030), azaleapink=(.08, .16, .035), rhodo=(.055, .12, .035))[name], .4, .55)
        if name != 'laurel':
            a = a[G.random(len(a)) < (.55 if name == 'azaleapink' else .16)] + [0, 0, .06]; s = .034 if name == 'azaleapink' else .06
            for q in range(5): t = 2 * PI * q / 5 + G.uniform(0, .6, len(a)); L('petal', a, np.column_stack([np.cos(t), np.sin(t), .25 + 0 * t]), s, (.74, .17, .26) if name == 'azaleapink' else (.42, .16, .46), .2, .8, .75)
    elif name == 'grass':
        for i in range(210):
            t = np.linspace(0, 1, 7); x = G.uniform(-.42, .42); l = G.uniform(.35, .95); lean = G.normal(0, .38); w = .0052 * (1 - t ** 2.4) + .0003; X = x + lean * l * t ** 1.7 * .6; Y = -.49 + l * t; z = np.full(7, G.uniform(-.1, .1))
            c = (.135, .215, .050) if G.random() > .16 else (.30, .27, .11); tone = np.tile(((.38 + .72 * t) * G.uniform(.7, 1.25))[:, None], (2, 3)) * (1 + G.normal(0, .07, 3)); M.mesh(np.concatenate([np.column_stack([X - w, Y, z]), np.column_stack([X + w, Y, z + .002])]), [(k, k + 7, k + 8, k + 1) for k in range(6)], c, tone)
    elif name == 'reed':
        for i in range(70):
            t = np.linspace(0, 1, 9); x = G.normal(0, .13); l = G.uniform(.5, .97); lean = G.normal(0, .22) + x * .8; w = .008 * (1 - t ** 3) + .0004; X = x + lean * l * t ** 2; Y = -.49 + l * t * (1 - .15 * abs(lean) * t); z = np.full(9, G.uniform(-.1, .1)); tone = np.tile(((.45 + .65 * t) * G.uniform(.7, 1.25))[:, None], (2, 3))
            M.mesh(np.concatenate([np.column_stack([X - w, Y, z]), np.column_stack([X + w, Y, z + .002])]), [(k, k + 9, k + 10, k + 1) for k in range(8)], (.13, .22, .06), tone)
    elif name == 'bed':
        for i in range(60):
            x = G.uniform(-.42, .42); y = G.uniform(-.1, .32); M.stick(np.array([[x * .9, -.48, 0], [x, (y - .48) / 2, 0], [x, y, 0]]), .004, (.09, .2, .05))
            for q in range(9): t = 2 * PI * q / 9; L('petal', [[x, y, .1 + i * .002]], [[math.cos(t), math.sin(t) * .8, .3]], .05, (.62, .025, .02) if x < 0 else (.80, .50, .02), .15, .8, .85)
        a = np.column_stack([G.uniform(-.44, .44, 260), G.uniform(-.48, .1, 260), 0 * np.arange(260)]); L('oval', a, np.column_stack([G.normal(0, .8, 260), G.uniform(.2, 1, 260), 0 * np.arange(260)]), .09, (.07, .17, .035), .4, .6)
    elif name == 'lily': M_picture('lily')
M_picture = M.picture; M.picture = picture

# ------------------------------------------------------------------ models
def quads(cell, P, D, N, size, shade, aspect=1.):
    """Leaf cards lying along D with their face towards N; `shade` is the soft normal used for lighting."""
    P, D, N = (np.asarray(q, float) for q in (P, D, N)); n = len(P); D = D / np.linalg.norm(D, axis=1, keepdims=True); X = np.cross(D, N); X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-6); s = np.broadcast_to(size, n)[:, None]
    cx, cy = CELLS[cell]; e = .004; U = np.array([(cx + e, 3 - cy + e), (cx + 1 - e, 3 - cy + e), (cx + 1 - e, 4 - cy - e), (cx + e, 4 - cy - e)]) / 4
    b = P - D * s * .05; V = np.stack([b - X * s * aspect / 2, b + X * s * aspect / 2, b + X * s * aspect / 2 + D * s, b - X * s * aspect / 2 + D * s], 1); S = np.asarray(shade, float); S = S / np.maximum(np.linalg.norm(S, axis=1, keepdims=True), 1e-6)
    Nn = S[:, None] + (V - V.mean(1, keepdims=True)) / s[:, None] * .45; Nn /= np.linalg.norm(Nn, axis=2, keepdims=True); emit('cards', V.reshape(-1, 3), np.arange(4 * n).reshape(-1, 4), 'foliage', normals=Nn.reshape(-1, 3), uv=np.tile(U, (n, 1)), lm=False)

def shape_crown(T, P, w, h, zt, low=.27):
    """Stretch branches and tips to crown half-width w and height h; the lower trunk (below zt) stays put."""
    c = P[:, :2].mean(0); q = P[:, :2] - c; sw = w / np.percentile(np.hypot(q[:, 0], q[:, 1]), 93); top = P[:, 2].max(); sz = h / top
    def f(A):
        A = np.asarray(A, float); k = np.clip(A[:, 2] / zt, 0, 1); k = (k * k * (3 - 2 * k))[:, None]; m = np.clip(A[:, 2:] / top, 0, 1)
        return np.column_stack([A[:, :2] * (1 + (sw - 1) * k) - c * sw * k * (.35 + .65 * m), A[:, 2] * sz])
    big = max(R[0] for _, R in T); T = [([Vector(p) for p in f(q)], R) for q, R in T]; P = f(P); return [(q, R) for q, R in T if R[0] == big or q[-1].z > low * h], P
def high(P, D, z): k = P[:, 2] > z; return P[k], D[k]

def leafy(cell, h, r, seed, size, n, width=.75, bark='bark', trunk=.27, lod=0, spread=.8, up=.3, droop=0.):
    """Round-headed tree; `width` is crown width over height."""
    G = M.G; T, P, D = M.grow(h, r, 5, seed, spread, up, 0, trunk); T, P = shape_crown(T, P, h * width / 2 - size * .4, h - size * .5, h * trunk * 1.6); P, D = high(P, D, h * .3); M.wood(T, bark, .05 if lod == 0 else .11)
    c = np.array([0, 0, P[:, 2].mean() - h * .08]); i = G.integers(0, len(P), n); q = P[i] + G.normal(0, size * .35, (n, 3)) * [1, 1, .7]; o = (q - c) / [h * width / 2, h * width / 2, h * .4]; d = D[i] * .5 + o * .8 + G.normal(0, .5, (n, 3)) * [1, 1, .7] - [0, 0, droop]
    s = size * G.uniform(.75, 1.25, n); quads(cell, q, d, o + G.normal(0, .75, (n, 3)) + [0, 0, .35], s, o + [0, 0, .3] + G.normal(0, .18, (n, 3)))

def conifer(cell, h, seed, R=.17, base=.1, droop=.25, rise=.1, size=.42, whorls=30, per=6, lod=0, power=.85, gap=.0, bark='bark'):
    """Whorls of real branches, each carrying flat sprays; droop bends the ends down."""
    G = M.G; rng = random.Random(seed); T = [([Vector((.02 * h * .1 * math.sin(3 * t), 0, h * t)) for t in np.linspace(0, .985, 9)], np.linspace(h * .019, .02, 9).tolist())]; P, D, N, S, O = [], [], [], [], []
    for w in range(whorls):
        t = (w / whorls) ** 1.12; z = h * (base + (1 - base) * t) + rng.uniform(-.1, .1); Lw = h * R * (1 - t) ** power + .25
        for k in range(per if t < .85 else 4):
            a = 2 * PI * (k + rng.uniform(-.3, .3)) / per + w * 2.4; L = Lw * rng.uniform(.68, 1.1) * (0 if rng.random() < gap else 1)
            if L < .1: continue
            o = np.array([math.cos(a), math.sin(a), 0]); side = np.array([-math.sin(a), math.cos(a), 0]); f = lambda u: np.array([0, 0, z]) + o * L * u + [0, 0, L * (rise * u - droop * u * u)]
            if lod == 0: T.append(([Vector(f(u)) for u in (0, .35, .7, 1)], [max(.022, L * .017), L * .013, L * .009, .006]))
            us = (.22, .42, .6, .78, .95) if lod == 0 else (.45, .9)
            for j, u in enumerate(us):
                for sgn in ((-1, 1) if j < len(us) - 1 else (0,)):
                    d = o * (.75 if sgn else 1) + side * sgn * .7 + [0, 0, rise - 2 * droop * u - (.12 if sgn else 0)] + G.normal(0, .08, 3); P.append(f(u)); D.append(d); th = rng.uniform(-1.15, 1.15); N.append(np.array([0, 0, 1.]) * math.cos(th) + (side + o * sgn * .5) * math.sin(th)); S.append(o * .8 + [0, 0, .65] + side * sgn * .3); O.append(max(.95, L * size * rng.uniform(.85, 1.2) * (1.25 - .35 * u)) * (1.55 if lod else 1))
    M.wood(T, bark, .02 if lod == 0 else .06); quads(cell, P, D, N, np.array(O), S)
    if lod == 0: quads(cell, [[0, 0, h * .955]] * 3, [[.05, 0, 1], [-.05, .05, 1], [0, -.05, 1]], [[1, 0, 0], [0, 1, 0], [1, 1, 0]], h * .06, [[0, 0, 1]] * 3)

def willow(h, seed, width=1.05, lod=0):
    G = M.G; T, P, D = M.grow(h, .34, 4, seed, .95, .25, 0, .30); T, P = shape_crown(T, P, h * width / 2, h - .5, h * .5, .2); M.wood(T, 'bark', .05 if lod == 0 else .11); P, D = high(P, D, h * .25)
    n = 330 if lod == 0 else 110; s = 1.35 if lod == 0 else 2.2; i = G.integers(0, len(P), n); A = P[i] + G.normal(0, .5, (n, 3)) * [1, 1, .4]; r = np.hypot(A[:, 0], A[:, 1]); out = np.column_stack([A[:, 0], A[:, 1], 0 * r]) / np.maximum(r, .3)[:, None]; R = h * width / 2; Q, DD, SS = [], [], []
    for p, o, ri in zip(A, out, r):
        low = max(.5, h * .5 * (1 - ri / R) + G.uniform(.3, 1.6)); z = p[2]; k = 0
        while z - s * .75 > low and k < 7: Q.append([p[0] + o[0] * .22 * math.sqrt(k), p[1] + o[1] * .22 * math.sqrt(k), z]); DD.append([o[0] * (.25 if k == 0 else .06) + G.normal(0, .05), o[1] * (.25 if k == 0 else .06) + G.normal(0, .05), -1]); SS.append(o * .85 + [0, 0, .55 - .06 * k]); z -= s * .8; k += 1
    a = G.uniform(0, 2 * PI, len(Q)); quads('willow', Q, DD, np.column_stack([np.cos(a), np.sin(a), 0 * a]) * .8 + np.array(SS) * [1, 1, 0], s, SS)
    n = 260 if lod == 0 else 70; i = G.integers(0, len(P), n); o = P[i] - [0, 0, h * .5]; quads('willow', P[i], o / h + G.normal(0, .4, (n, 3)), o / h + G.normal(0, .5, (n, 3)) + [0, 0, .5], s * .9, o / h + [0, 0, .4])

def hedge(cell, r, h, n, size, box=True): M.shrub(cell, r, h, n, size, 1, box)
def flowers(half):
    n = 5; a = M.G.uniform(0, PI, n); P = np.column_stack([M.G.normal(0, .12, (n, 2)), np.zeros(n)]); cx, cy = CELLS['bed']; u0 = cx + (.5 if half else .06); U = np.array([(u0, 3 - cy + .01), (u0 + .44, 3 - cy + .01), (u0 + .44, 4 - cy - .01), (u0, 4 - cy - .01)]) / 4; X = np.column_stack([np.cos(a), np.sin(a), 0 * a]) * .11; Z = np.array([0, 0, .46]); V = np.stack([P - X, P + X, P + X + Z, P - X + Z], 1); emit('tuft', V.reshape(-1, 3), np.arange(4 * n).reshape(-1, 4), 'foliage', normals=np.tile([[0, 0, 1.]], (4 * n, 1)), uv=np.tile(U, (n, 1)), lm=False)
B = dict(bark='bark', pale='barkpale')
TREES = {   # name: function(lod)
    'bigleaf1': lambda q: leafy('bigleaf', 16, .42, 3, 1.25 if q == 0 else 2.5, [2500, 420][q], .82, lod=q), 'bigleaf2': lambda q: leafy('bigleaf', 13, .34, 21, 1.15 if q == 0 else 2.3, [2000, 380][q], .85, lod=q),
    'oak1': lambda q: leafy('oak', 14.5, .4, 5, 1.2 if q == 0 else 2.4, [2500, 420][q], .88, lod=q), 'oak2': lambda q: leafy('oak', 11, .28, 14, 1.05 if q == 0 else 2.1, [1900, 340][q], .8, lod=q),
    'birch1': lambda q: leafy('birch', 13.5, .2, 8, 1.05 if q == 0 else 2.1, [1500, 300][q], .5, 'barkpale', lod=q, droop=.5, spread=.6), 'plum1': lambda q: leafy('plum', 8, .2, 9, .95 if q == 0 else 1.9, [1700, 300][q], .88, lod=q), 'plum2': lambda q: leafy('plum', 9.5, .24, 17, 1. if q == 0 else 2., [1900, 320][q], .8, lod=q),
    'street1': lambda q: leafy('oak', 7, .13, 10, .85 if q == 0 else 1.7, [1000, 200][q], .62, lod=q, trunk=.32), 'willow1': lambda q: willow(12, 4, lod=q), 'willow2': lambda q: willow(9.5, 12, 1.15, lod=q),
    'fir1': lambda q: conifer('fir', 25, 1, .17, .12, .12, .02, .46, [38, 26][q], 6, q, gap=.1), 'fir2': lambda q: conifer('fir', 19, 2, .19, .08, .1, .05, .46, [32, 22][q], 6, q, gap=.06), 'cedarw1': lambda q: conifer('cedarw', 21, 3, .19, .04, .42, .12, .36, [38, 26][q], 6, q), 'cedarw2': lambda q: conifer('cedarw', 15, 4, .21, .03, .4, .14, .38, [30, 20][q], 6, q),
    'atlas1': lambda q: conifer('atlas', 20, 5, .31, .14, .02, .22, .36, [27, 18][q], 6, q, .62, .22), 'atlas2': lambda q: conifer('atlas', 16, 6, .34, .12, .06, .2, .37, [23, 15][q], 6, q, .6, .2), 'sequoia1': lambda q: conifer('cedarw', 17, 7, .17, .01, .0, .55, .5, [36, 22][q], 8, q, .55), 'pine1': lambda q: conifer('pine', 15, 8, .27, .25, -.12, .1, .5, [17, 13][q], 6, q, .6, .2)}
SMALL = {'azaleapink': lambda: M.shrub('azaleapink', .8, .85, 330, .34, 1), 'azalea': lambda: M.shrub('laurel', .85, .8, 330, .34, 2), 'hedge': lambda: hedge('laurel', .5, .8, 300, .28), 'rhodo': lambda: M.shrub('rhodo', 1.2, 1.7, 420, .55, 4), 'laurel': lambda: M.shrub('laurel', 1.1, 1.5, 420, .5, 6),
    'grass': lambda: M.tuft('grass', 3, .30, .16), 'reed': lambda: M.tuft('reed', 6, 1.15, .22), 'bed': lambda: flowers(0), 'bedyellow': lambda: flowers(1), 'lily': M.lily}

def settle(n, tree):
    Q = C.flatten(); Q['uv2'] = np.full((len(Q['idx']), 2), -1.); o, *_ = C.mesh_from(Q, np.arange(len(Q['cnt'])), n, Q['mats'], C.blender_mat); V = Q['V']; W = V[Q['idx']]; h = V[:, 2].max(); rad = np.hypot(W[:, 0], W[:, 1]); R = max(.2, np.percentile(rad, 98)); lf = np.isin(Q['mat'][Q['face']], [i for i, m in enumerate(Q['mats']) if m == 'foliage'])
    k = rad / R; zz = W[:, 2] / h
    if tree:                                   # how open the spot is: outer, upper leaves are bright, the inside of the crown dark
        zb = np.clip((zz * 24).astype(int), 0, 23); edge = np.array([np.percentile(rad[lf & (zb == b)], 92) if (lf & (zb == b)).sum() > 8 else R * .3 for b in range(24)]); k = np.clip(rad / np.maximum(edge[zb], .2), 0, 1); occ = np.where(lf, .26 + .5 * k ** 2 + .26 * zz, .5)
    else: occ = np.where(lf, .38 + .42 * k ** 1.5 + .35 * zz, .55)
    a = o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); a.data.foreach_set('color', np.column_stack([np.clip(occ, .2, 1), np.clip(zz, 0, 1) ** 1.5 * np.where(lf, .4 + .6 * np.clip(rad / R, 0, 1), .3), lf, np.ones(len(zz))]).astype(np.float32).ravel()); o.data.color_attributes.active_color = a; o.data.uv_layers.active = o.data.uv_layers['UVMap']
    return o, dict(h=float(h), r=float(R), tris=int((Q['cnt'] - 2).sum()), mats=Q['mats'])

def plants():
    K.reset(); objs, info = [], {}; C.MATS['barkpale'] = C.MATS.get('barkpale', C.MATS['bark'])
    jobs = [(f'{n}_{q}', (lambda f=f, q=q: f(q)), 1) for n, f in TREES.items() for q in (0, 1)] + [(n, f, 0) for n, f in SMALL.items()]
    for n, f, tree in jobs:
        C.pieces.clear(); C.rng.seed(len(n)); M.G = np.random.default_rng(sum(map(ord, n.split('_')[0]))); f(); o, i = settle(n, tree); objs.append(o); info[n] = i
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'trees.glb'), use_selection=True, export_format='GLB', export_materials='PLACEHOLDER', export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_animations=False, export_yup=True)
    json.dump(dict(plants=info, materials={m: C.mat_info(m) for m in {m for i in info.values() for m in i['mats']}}), open(os.path.join(OUT, 'trees.json'), 'w'), indent=0)
    for i, o in enumerate(objs): o.location = ((i // 2 % 9) * 20, -(i // 18) * 30 - (i % 2) * 200, 0)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'trees.blend'), compress=True); print({n: (i['tris'], round(i['h'], 1), round(i['r'], 1)) for n, i in info.items()}); print('plants done')

TW, TH, COLS, VIEWS = 256, 384, 16, 8
def far():
    """Photographs every near tree from eight sides into one picture sheet."""
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'trees.blend')); s = bpy.context.scene; info = json.load(open(os.path.join(OUT, 'trees.json'))); names = list(TREES); rows = math.ceil(len(names) * VIEWS / COLS)
    s.render.engine = 'CYCLES'; s.cycles.samples = 16; s.cycles.use_denoising = False; s.cycles.transparent_max_bounces = 48; s.cycles.max_bounces = 0; s.render.film_transparent = True; s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'
    s.render.resolution_x, s.render.resolution_y = COLS * TW // 2, rows * TH; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'
    im = bpy.data.images.load(M.ATLAS)
    def mat(leaf, col=None):
        m = bpy.data.materials.new('far'); m.use_nodes = True; T = m.node_tree; T.nodes.clear(); N, L = T.nodes.new, T.links.new; e, o, tr, mx, a, mu = N('ShaderNodeEmission'), N('ShaderNodeOutputMaterial'), N('ShaderNodeBsdfTransparent'), N('ShaderNodeMixShader'), N('ShaderNodeAttribute'), N('ShaderNodeVectorMath'); a.attribute_name = 'Col'; sp = N('ShaderNodeSeparateColor'); L(a.outputs['Color'], sp.inputs[0]); mu.operation = 'SCALE'; L(sp.outputs[0], mu.inputs['Scale'])
        if leaf: t = N('ShaderNodeTexImage'); t.image = im; L(t.outputs[0], mu.inputs[0]); L(t.outputs[1], mx.inputs[0])
        else: mu.inputs[0].default_value = col; mx.inputs[0].default_value = 1
        L(mu.outputs[0], e.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(e.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0]); return m
    lm, wm = mat(True), mat(False, (.115, .085, .062)); wp = mat(False, (.42, .40, .36)); old = list(s.objects); cells = {}
    for o in old: o.hide_render = True
    for i, n in enumerate(names):
        src = bpy.data.objects[n + '_0']; q = info['plants'][n + '_0']; V = np.empty(len(src.data.vertices) * 3); src.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); R = float(np.percentile(np.hypot(V[:, 0], V[:, 1]), 99.7)) * 1.03; H = float(V[:, 2].max()) * 1.01; me = src.data.copy()
        for k, m in enumerate(q['mats']): me.materials[k] = lm if m == 'foliage' else wp if m == 'barkpale' else wm
        for v in range(VIEWS):
            j = i * VIEWS + v; mv = me.copy(); o = bpy.data.objects.new('f', mv); s.collection.objects.link(o); cx, cy = (j % COLS + .5) * TW, (j // COLS) * TH; k = TH * .98 / H; kx = TW * .98 / (2 * R)
            # seen along +y: stretched to fill its tile; laid flat so one overhead camera sees everything
            a = 2 * PI * v / VIEWS; import mathutils as mu_; mv.transform(mu_.Matrix.Translation((cx, -(cy + TH * .99), 0)) @ mu_.Matrix.Diagonal((kx, k, kx * .5, 1)) @ mu_.Matrix.Rotation(-PI / 2, 4, 'X') @ mu_.Matrix.Rotation(a, 4, 'Z'))
        cells[n] = dict(first=i * VIEWS, w=2 * R, h=H)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(cam); s.camera = cam; cam.data.type = 'ORTHO'; cam.data.clip_end = 9999; W, HH = COLS * TW, rows * TH; s.render.pixel_aspect_x = 1; s.render.resolution_x = W; cam.data.ortho_scale = max(W, HH); cam.location = (W / 2, -HH / 2, 2000)
    p = os.path.join(OUT, 'far.png'); s.render.filepath = p; bpy.ops.render.render(write_still=True)
    a = bpy.data.images.load(p); w, h = a.size; A = np.empty(w * h * 4, np.float32); a.pixels.foreach_get(A); A = A.reshape(h, w, 4); al = A[:, :, 3:]; lv = [A[:, :, :3] * al]; wt = [al]
    f = lambda q: (q[::2, ::2] + q[1::2, ::2] + q[::2, 1::2] + q[1::2, 1::2]) / 4
    while len(lv) < 8: lv.append(f(lv[-1])); wt.append(f(wt[-1]))
    c = lv[-1] / np.maximum(wt[-1], 1e-4)
    for q, u in zip(lv[-2::-1], wt[-2::-1]): c = np.repeat(np.repeat(c, 2, 0), 2, 1); k = np.clip(u * 4, 0, 1); c = c * (1 - k) + q / np.maximum(u, 1e-4) * k
    A[:, :, :3] = np.clip(c, 0, 1); a.pixels.foreach_set(A.ravel()); a.save(); info['far'] = dict(cols=COLS, rows=rows, views=VIEWS, cells=cells); json.dump(info, open(os.path.join(OUT, 'trees.json'), 'w'), indent=0); print('far done', w, h)

if __name__ == '__main__':
    for job in sys.argv[sys.argv.index('--') + 1:]: dict(atlas=M.atlas, plants=plants, far=far)[job]()
