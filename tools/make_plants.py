"""Leaf pictures, bark and leaf cards: the plant toolkit used by blender/make_trees.py."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json, math, random
import bpy, numpy as np
from mathutils import Vector, Matrix
import kit as K
import jpcore as C
from jpcore import at, emit, PI
from kit import tube, lathe
ATLAS = os.path.join(C.ASSETS, 'textures', 'leaves.png')
CELLS = dict(maple=(0, 0), maplered=(1, 0), sakura=(2, 0), pine=(3, 0), cedar=(0, 1), bamboo=(1, 1), azalea=(2, 1), broad=(3, 1),
             grass=(0, 2), susuki=(1, 2), tea=(2, 2), twig=(3, 2), snowpine=(0, 3), lily=(1, 3), azaleapink=(2, 3), iris=(3, 3))
G = np.random.default_rng(4)


# ------------------------------------------------------------------ leaf pictures
def flat(name, col):
    """Colour written straight to the picture, varied leaf by leaf, slightly darker towards the back."""
    m = bpy.data.materials.new(name); m.use_nodes = True; T = m.node_tree; T.nodes.clear(); N, L = T.nodes.new, T.links.new
    e, o, a, g, mu, s = N('ShaderNodeEmission'), N('ShaderNodeOutputMaterial'), N('ShaderNodeAttribute'), N('ShaderNodeNewGeometry'), N('ShaderNodeVectorMath'), N('ShaderNodeSeparateXYZ')
    a.attribute_name = 'tone'; mu.operation = 'MULTIPLY'; mu.inputs[0].default_value = col
    L(a.outputs['Color'], mu.inputs[1]); L(mu.outputs[0], e.inputs[0]); L(e.outputs[0], o.inputs[0]); return m

mats = {}
def mesh(V, F, col, tone):
    k = tuple(col)
    if k not in mats: mats[k] = flat(f'c{len(mats)}', col)
    me = bpy.data.meshes.new('l'); me.from_pydata(np.asarray(V).tolist(), [], [tuple(f) for f in F]); me.materials.append(mats[k])
    t = me.attributes.new('tone', 'FLOAT_COLOR', 'POINT'); t.data.foreach_set('color', np.column_stack([tone, np.ones(len(tone))]).ravel().astype(np.float32))
    o = bpy.data.objects.new('l', me); bpy.context.scene.collection.objects.link(o)

def shape(kind):
    """Outline of one leaf, base at the origin, tip at y = 1, as fan triangles with a midrib crease."""
    if kind == 'maple':
        P = []
        tips = [(-128, .42), (-78, .68), (-37, .9), (0, 1.), (37, .9), (78, .68), (128, .42)]
        for i, (a, r) in enumerate(tips):
            a = math.radians(a)
            for da, q in ((-.13, .55), (0, 1), (.13, .55)): P.append((math.sin(a + da) * r * q, math.cos(a + da) * r * q))
            if i < 6: b = math.radians((tips[i + 1][0] + math.degrees(a)) / 2); P.append((math.sin(b) * .25, math.cos(b) * .25))
        P = [(x, y + .1) for x, y in P]; return np.array([(0, .1, 0)] + [(x, y, 0) for x, y in P]), [(0, i + 2, i + 1) for i in range(len(P) - 1)]
    w, tip = dict(oval=(.26, .9), broad=(.23, 1.3), lance=(.065, 1.6), petal=(.36, .6), needle=(.015, 1.))[kind]
    t = np.linspace(0, 1, 8); q = np.sin(PI * t ** (.75 if kind == 'lance' else .85)) ** tip * w
    V = [(0, y, .0) for y in t] + [(-a, y, a * .35) for a, y in zip(q, t)] + [(a, y, a * .35) for a, y in zip(q, t)]
    return np.array(V), [(i, i + 1, i + 9, i + 8) for i in range(7)] + [(i, i + 16, i + 17, i + 1) for i in range(7)]

def leaves(kind, P, D, size, col, var=.3, face=.7, back=.45):
    """Leaves at P pointing along D (both 3D), mostly facing the camera (+z)."""
    P, D = np.asarray(P, float), np.asarray(D, float); n = len(P); V, F = shape(kind); D = D / np.linalg.norm(D, axis=1, keepdims=True)
    N = np.array([0, 0, 1.]) * face + G.normal(0, 1 - face + .12, (n, 3)); X = np.cross(D, N); X /= np.linalg.norm(X, axis=1, keepdims=True); N = np.cross(X, D)
    s = (size * G.uniform(.72, 1.15, n))[:, None, None]
    W = P[:, None] + s * (V[None, :, 0, None] * X[:, None] + V[None, :, 1, None] * D[:, None] + V[None, :, 2, None] * N[:, None])
    z = P[:, 2]; z = (z - z.min()) / max(1e-6, np.ptp(z))
    b = (back + (1 - back) * z) * G.uniform(1 - var, 1 + var, n) * (.8 + .35 * np.abs(N[:, 2]))
    hue = 1 + G.normal(0, .10, (n, 3)) * [1, .5, .8]
    rib = np.ones(len(V)); 
    if kind in ('oval', 'broad', 'lance', 'petal'): rib[:8] = 1.18; rib[8:16] = .92
    if kind == 'maple': rib[0] = 1.2
    tone = b[:, None, None] * hue[:, None] * rib[None, :, None]
    mesh(W.reshape(-1, 3), np.concatenate([np.array([tuple(i % len(V) for i in f) + ((f[0],) if len(f) == 3 else ()) for f in F]) + k * len(V) for k in range(n)]) if len(F[0]) == 4 else [tuple(i + k * len(V) for i in f) for k in range(n) for f in F], col, tone.reshape(-1, 3))

def stick(P, r, col):
    n, s = len(P), 6; P = np.asarray(P, float); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); a = np.cross(d, [0, 0, 1.]); a /= np.linalg.norm(a, axis=1, keepdims=True); b = np.cross(d, a); r = np.broadcast_to(r, n)
    V = np.concatenate([P[i] + r[i] * (np.cos(t := np.arange(s) * 2 * PI / s)[:, None] * a[i] + np.sin(t)[:, None] * b[i]) for i in range(n)])
    mesh(V, [(i * s + k, i * s + (k + 1) % s, (i + 1) * s + (k + 1) % s, (i + 1) * s + k) for i in range(n - 1) for k in range(s)], col, np.full((len(V), 3), .9) + .25 * np.sin(np.arange(len(V)) * 1.05)[:, None] * .4)

def spray(n=7, spread=.8, L=.88, sag=.0, r=.007, col=(.10, .06, .04)):
    """Branching twig from the bottom centre; returns points and directions along it."""
    P, D = [], []
    main = np.array([(.03 * math.sin(4 * t), -.47 + L * t, 0) for t in np.linspace(0, 1, 12)]); stick(main, np.linspace(r * 1.6, r * .4, 12), col)
    for i in range(n):
        t = .16 + .8 * i / n; s = 1 if i % 2 else -1; b = main[int(t * 11)]; l = spread * .5 * (1 - .62 * t) * G.uniform(.85, 1.1)
        q = np.array([b + [s * l * u, l * u * .62 - sag * u * u, G.uniform(-.02, .06) * u] for u in np.linspace(0, 1, 7)]); stick(q, np.linspace(r * .8, r * .25, 7), col)
        P += list(q[1:]); D += list(np.gradient(q, axis=0)[1:])
    return np.array(P + list(main[4:])), np.array(D + list(np.gradient(main, axis=0)[4:]))

def around(P, D, k, off, turn):
    i = np.repeat(np.arange(len(P)), k); d = D[i] / np.linalg.norm(D[i], axis=1, keepdims=True); s = np.where(np.arange(len(i)) % 2, 1, -1)[:, None]; side = np.column_stack([d[:, 1], -d[:, 0], d[:, 2] * 0]) * s
    return P[i] + G.normal(0, off, (len(i), 3)) * [1, 1, 1.6], d + side * turn * G.uniform(.5, 1.3, (len(i), 1)) + G.normal(0, .2, (len(i), 3)) * [1, 1, .5]

def picture(name):
    if name in ('maple', 'maplered'):
        P, D = spray(9, .95); a, b = around(P, D, 3, .035, .9); leaves('maple', a, b, .125, (.15, .30, .045) if name == 'maple' else (.52, .055, .018), .32)
    elif name == 'sakura':
        P, D = spray(8, .9, col=(.09, .055, .05)); a, _ = around(P, D, 5, .042, 1)
        for q in range(5): t = 2 * PI * q / 5 + G.uniform(0, 6, len(a)); leaves('petal', a, np.column_stack([np.cos(t), np.sin(t), .15 + 0 * t]), .052, (.86, .60, .66), .14, .8, .72)
        leaves('needle', np.repeat(a, 3, 0), G.normal(0, 1, (len(a) * 3, 3)), .02, (.6, .12, .2), .2, .5)
    elif name in ('pine', 'snowpine'):
        P, D = spray(9, .9, .8, r=.011, col=(.13, .08, .05)); t = G.uniform(0, 2 * PI, len(P) * 64); i = np.repeat(np.arange(len(P)), 64); d = D[i] / np.linalg.norm(D[i], axis=1, keepdims=True)
        leaves('needle', P[i] + G.normal(0, .008, (len(i), 3)), d * .55 + np.column_stack([np.cos(t), np.sin(t), G.uniform(-.2, 1, len(t))]), .125, (.075, .165, .045), .4, .6)
        if name == 'snowpine': a, b = around(P, D, 9, .024, .5); leaves('petal', a + [0, .012, .13], b, .05, (.86, .89, .95), .06, .9, .85)
    elif name == 'cedar':
        P, D = spray(11, .85, .9, .12, .008, (.12, .07, .04)); a, b = around(P, D, 5, .012, .8); leaves('needle', np.repeat(a, 9, 0) + G.normal(0, .016, (len(a) * 9, 3)), np.repeat(b, 9, 0) + G.normal(0, .55, (len(a) * 9, 3)), .062, (.055, .125, .035), .4, .6)
        leaves('lance', a, b, .11, (.05, .12, .03), .4, .6)
    elif name == 'bamboo':
        P, D = spray(8, .95, .85, .16, .004, (.26, .30, .10)); a, b = around(P, D, 3, .018, .65); leaves('lance', a, b - [0, .35, 0], .27, (.17, .31, .055), .35, .7)
    elif name in ('azalea', 'azaleapink', 'tea'):
        P, D = spray(10, .85, r=.006); a, b = around(P, D, 7, .034, .9); leaves('oval', a, b, .075 if name != 'tea' else .10, (.075, .175, .035) if name != 'tea' else (.09, .215, .035), .35)
        if name == 'azaleapink':
            a = a[G.random(len(a)) < .24] + [0, 0, .08]
            for q in range(5): t = 2 * PI * q / 5 + .3; leaves('petal', a, np.column_stack([np.cos(t) + 0 * a[:, 0], np.sin(t) + 0 * a[:, 0], .2 + 0 * a[:, 0]]), .058, (.72, .12, .30), .15, .8, .8)
    elif name == 'broad':
        P, D = spray(8, .9, r=.009); a, b = around(P, D, 3, .03, .9); leaves('broad', a, b, .165, (.06, .15, .035), .35)
    elif name in ('grass', 'susuki', 'iris'):
        n = dict(grass=130, susuki=90, iris=26)[name]; x = G.normal(0, .07, n); l = G.uniform(.35, .95, n); lean = G.normal(0, .3, n) + x * 1.5
        for i in range(n):
            t = np.linspace(0, 1, 9); w = (.0065 if name != 'iris' else .017) * (1 - t ** 2.2) + .0004; X = x[i] + lean[i] * l[i] * t ** 1.8; Y = -.49 + l[i] * t * (1 - .28 * abs(lean[i]) * t); z = np.full(9, G.uniform(-.1, .1))
            c = dict(grass=(.15, .25, .055), susuki=(.33, .30, .13), iris=(.10, .24, .07))[name]; tone = np.tile(((.45 + .65 * t) * G.uniform(.7, 1.25))[:, None], (2, 3)) * (1 + G.normal(0, .08, 3))
            mesh(np.concatenate([np.column_stack([X - w, Y, z]), np.column_stack([X + w, Y, z + .002])]), [(k, k + 9, k + 10, k + 1) for k in range(8)], c, tone)
            if name == 'susuki' and i % 6 == 0:
                p = np.column_stack([X[-1] + G.normal(0, .010, 160) + np.linspace(0, lean[i] * .13, 160), Y[-1] - .04 + np.linspace(0, .15, 160), z[0] + .1 + 0 * np.arange(160)]); leaves('needle', p, np.column_stack([G.normal(lean[i] * .6, .5, 160), G.uniform(.5, 1, 160), G.normal(0, .3, 160)]), .055, (.78, .68, .52), .2, .7)
            if name == 'iris' and i % 5 == 0:
                for q in range(6): a = 2 * PI * q / 6; leaves('petal', [[X[-1], min(Y[-1], .4), .15]], [[math.cos(a), math.sin(a) - .2, .2]], .10, (.16, .10, .50), .1, .8, .9)
    elif name == 'twig':
        P, D = spray(11, .95, .95, r=.009, col=(.13, .10, .085)); a, b = around(P[::2], D[::2], 2, .0, .8)
        for p, d in zip(a, b): d = d / np.linalg.norm(d); stick(np.array([p, p + d * .06, p + d * .12 + [0, .015, 0]]), [.0035, .0025, .001], (.14, .11, .09))
    elif name == 'lily':
        for cx, cy, r in ((-.2, .18, .26), (.22, .22, .22), (.02, -.22, .25), (-.36, -.24, .1), (.36, -.12, .11)):
            t = np.linspace(.12, 2 * PI - .12, 30); V = np.concatenate([[[cx, cy, 0]], np.column_stack([cx + r * np.cos(t), cy + r * np.sin(t), 0 * t])]); mesh(V, [(0, i, i + 1) for i in range(1, 30)], (.09, .21, .06), np.concatenate([[[1.3] * 3], (.85 + .2 * np.sin(t * 13))[:, None] * np.ones(3)]))
        for q in range(16): a = 2 * PI * q / 8 + (q > 7) * .4; leaves('petal', [[.03, .03, .1 + .01 * q]], [[math.cos(a), math.sin(a), .1]], .13 if q < 8 else .09, (.90, .62, .72), .06, .9, .9)

def atlas():
    K.reset(); s = bpy.context.scene; cell = 1024
    s.render.engine = 'CYCLES'; s.cycles.samples = 24; s.cycles.use_denoising = False; s.render.film_transparent = True; s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'
    s.render.resolution_x = s.render.resolution_y = 4 * cell; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'; s.cycles.max_bounces = 0; s.cycles.transparent_max_bounces = 2
    for n, (cx, cy) in CELLS.items():
        old = set(s.objects); picture(n)
        for o in set(s.objects) - old: o.location, o.scale = (cx + .5, 3.5 - cy - .055, 0), (.87, .87, .87)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(cam); s.camera = cam; cam.location = (2, 2, 5); cam.data.type = 'ORTHO'; cam.data.ortho_scale = 4
    s.render.filepath = ATLAS; bpy.ops.render.render(write_still=True)
    a = bpy.data.images.load(ATLAS); A = np.empty(a.size[0] * a.size[1] * 4, np.float32); a.pixels.foreach_get(A); A = A.reshape(a.size[1], a.size[0], 4)
    # fill the see-through pixels with nearby leaf colour so edges do not turn dark when the picture is shrunk
    lv = [A[:, :, :3] * A[:, :, 3:]]; wt = [A[:, :, 3:]]
    while lv[-1].shape[0] > 4: f = lambda q: (q[::2, ::2] + q[1::2, ::2] + q[::2, 1::2] + q[1::2, 1::2]) / 4; lv.append(f(lv[-1])); wt.append(f(wt[-1]))
    c = lv[-1] / np.maximum(wt[-1], 1e-4)
    for q, w in zip(lv[-2::-1], wt[-2::-1]): c = np.repeat(np.repeat(c, 2, 0), 2, 1); k = np.clip(w * 4, 0, 1); c = c * (1 - k) + q / np.maximum(w, 1e-4) * k
    A[:, :, :3] = np.clip(c, 0, 1); a.pixels.foreach_set(A.ravel()); a.save(); print('atlas done')


# ------------------------------------------------------------------ plants
C.MATS['foliage'] = (None, 1, (.08, .14, .04), dict(r=.7, two=1))

def cards(cell, P, D, size, center=None, k=1, squash=1., up=.0, cross=False):
    """Leaf cards at P growing along D, shaded as if the whole crown were one soft ball round `center`."""
    P, D = np.asarray(P, float), np.asarray(D, float); n = len(P); D = D / np.linalg.norm(D, axis=1, keepdims=True); s = np.broadcast_to(size, n) * G.uniform(.8, 1.2, n)
    cx, cy = CELLS[cell]; e = .004; U = np.array([(cx + e, 4 - cy - 1 + e), (cx + 1 - e, 4 - cy - 1 + e), (cx + 1 - e, 4 - cy - e), (cx + e, 4 - cy - e)]) / 4
    c = P.mean(0) if center is None else np.asarray(center, float); O = P - c; O /= np.maximum(np.linalg.norm(O, axis=1, keepdims=True), 1e-6); O = O * [1, 1, squash] + [0, 0, up]
    for rep in range(2 if cross else 1):
        X = np.cross(D, O + G.normal(0, .5, (n, 3))); X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-6)
        if rep: X = np.cross(D, X)
        q = s[:, None]; b = P - D * q * .06; V = np.stack([b - X * q / 2, b + X * q / 2, b + X * q / 2 + D * q, b - X * q / 2 + D * q], 1)
        Nn = O[:, None] * .9 + (V - V.mean(1, keepdims=True)) / q[:, None] * .5; Nn /= np.linalg.norm(Nn, axis=2, keepdims=True)
        emit('cards', V.reshape(-1, 3), np.arange(4 * n).reshape(-1, 4), 'foliage', normals=Nn.reshape(-1, 3), uv=np.tile(U, (n, 1)), lm=False)

def wood(tubes, mat='bark', thin=.012):
    size = C.MATS[mat][1]
    for P, R in tubes:
        if R[0] < thin: continue
        s = 10 if R[0] > .08 else 6 if R[0] > .03 else 4; n = len(P); V, uv, F = [], [], []; acc = 0; ref = Vector((.3, 1, .1))
        for i, p in enumerate(P):
            d = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized(); a = d.cross(ref).normalized(); b = d.cross(a); acc += (P[i] - P[i - 1]).length if i else 0
            flare = 1 + (.5 * math.exp(-p.z / .25) if R[0] > .08 and i < 4 else 0)
            for k in range(s): t = 2 * PI * k / s; V.append(tuple(p + (a * math.cos(t) + b * math.sin(t)) * R[i] * flare)); 
            uv.append(acc)
        rep = max(1, round(2 * PI * R[0] / size)); L = []
        for i in range(n - 1):
            for k in range(s):
                F.append((i * s + k, (i + 1) * s + k, (i + 1) * s + (k + 1) % s, i * s + (k + 1) % s)); L += [(k / s * rep, uv[i] / size), (k / s * rep, uv[i + 1] / size), ((k + 1) / s * rep, uv[i + 1] / size), ((k + 1) / s * rep, uv[i] / size)]
        emit('wood', V, F, mat, True, uv=np.array(L), lm=False)

def grow(h, r, depth, seed, spread=.75, up=.6, lean=0, trunk=.34):
    rng = random.Random(seed); T, tips = [], []; K._branch(Vector(), Vector((lean, 0, 1)).normalized(), h * trunk, r, depth, rng, T, tips, spread, up); return T, np.array([t[0] for t in tips]), np.array([t[1] for t in tips])

def broadleaf(cell, h, r, seed, size, n=420, depth=4, spread=.8, up=.35, bark='bark', lean=0, flat_=.55, trunk=.3):
    T, P, D = grow(h, r, depth, seed, spread, up, lean, trunk); wood(T, bark); i = G.integers(0, len(P), n); c = P.mean(0) - [0, 0, h * .12]
    d = D[i] * .6 + (P[i] - c) / h * 1.2 + G.normal(0, .45, (n, 3)) * [1, 1, flat_]; cards(cell, P[i] + G.normal(0, size * .22, (n, 3)) * [1, 1, .6], d, size, c, up=.25)

def pine_garden(h, seed, cell='pine', pads=9):
    """Cloud-pruned garden pine: twisting trunk with flat needle pads."""
    r = random.Random(seed); P = [Vector((h * .16 * math.sin(t * 5 + seed) * t ** .5, h * .12 * math.cos(t * 4 + seed) * t ** .5, h * .82 * t)) for t in np.linspace(0, 1, 14)]; T = [(P, np.linspace(h * .035, h * .010, 14).tolist())]; A = []
    for i in range(pads):
        k = 4 + int(9 * i / pads); a = i * 2.4 + seed; l = h * (.42 - .28 * i / pads) * r.uniform(.8, 1.15); e = P[k] + Vector((math.cos(a) * l, math.sin(a) * l, h * .04)); T.append(([P[k], P[k].lerp(e, .5) + Vector((0, 0, -h * .02)), e], [h * .013, h * .009, h * .004])); A.append((e, h * r.uniform(.13, .19) * (1 - .3 * i / pads)))
    A.append((P[-1] + Vector((0, 0, h * .03)), h * .13)); wood(T, 'bark', .004)
    for c, R in A:
        n = int(120 * (R / (h * .16)) ** 2) + 40; q = G.normal(0, 1, (n, 3)); q /= np.linalg.norm(q, axis=1, keepdims=True); q *= G.uniform(.3, 1, (n, 1)) ** .5; p = np.array(c) + q * [R, R, R * .3]
        cards(cell, p, q * [1, 1, .4] + [0, 0, .75], R * .46, np.array(c) - [0, 0, R * .8], up=.5)

def conifer(h, seed, cell='cedar', R=.17, n=300, base=.18, size=.13, bark='bark'):
    wood([([Vector((0, 0, h * t)) for t in np.linspace(0, .97, 8)], np.linspace(h * .021, .02, 8).tolist())], bark); t = G.uniform(0, 1, n) ** 1.25; a = G.uniform(0, 2 * PI, n); r = h * R * (1 - t) ** .8 * G.uniform(.25, 1, n) + .1
    P = np.column_stack([r * np.cos(a), r * np.sin(a), h * (base + (1 - base) * t)]); D = np.column_stack([np.cos(a), np.sin(a), -.18 + .9 * t ** 3]) + G.normal(0, .15, (n, 3)); cards(cell, P - D * h * .03, D, h * size * (1.15 - .75 * t), [0, 0, 0], up=.35)

def shrub(cell, r, h, n, size, seed=0, box=False):
    d = G.normal(0, 1, (n, 3)); d[:, 2] = np.abs(d[:, 2]); d /= np.linalg.norm(d, axis=1, keepdims=True)
    if box: q = d / np.max(np.abs(d), axis=1, keepdims=True); d = q
    P = d * [r, r, h] * (.86 + .1 * np.sin(d[:, :1] * 4 + seed)); cards(cell, P * .93, d * .75 + G.normal(0, .45, (n, 3)) + [0, 0, .2], size, [0, 0, -h * .3], up=.15)
    emit('core', *K._F if False else _dome(r * .84, h * .84, box), 'leafcore', True, lm=False)

def _dome(r, h, box=False):
    V, F = [], []; n, m = 14, 5
    for i in range(m + 1):
        t = PI / 2 * i / m
        for k in range(n):
            a = 2 * PI * k / n; c, s = math.cos(a), math.sin(a); q = 1 / max(abs(c), abs(s)) if box else 1; V.append((r * c * q * (math.cos(t) if not box or i > m - 1 else 1), r * s * q * (math.cos(t) if not box or i > m - 1 else 1), h * (math.sin(t) if not box else min(1, i / (m - 1)))))
    for i in range(m):
        for k in range(n): F.append((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k))
    return V, F
C.MATS['leafcore'] = (None, 1, (.018, .034, .010), dict(r=.95))

def bamboo(seed, n=5, h=9., R=.7):
    r = random.Random(seed)
    for i in range(n):
        x, y, hh, a = r.uniform(-R, R), r.uniform(-R, R), h * r.uniform(.8, 1.12), r.uniform(0, 6.3); lean = r.uniform(.03, .1); q = r.uniform(.038, .055)
        P = [Vector((x + math.cos(a) * lean * hh * t ** 2.4, y + math.sin(a) * lean * hh * t ** 2.4, hh * t)) for t in np.linspace(0, 1, 30)]; V, F, uv = [], [], []; s = 7
        for j, p in enumerate(P):
            for z, w in ((-.012, 1), (0, 1.16), (.012, .97)):
                for k in range(s): t = 2 * PI * k / s; V.append((p.x + math.cos(t) * q * w * (1 - .75 * j / 30), p.y + math.sin(t) * q * w * (1 - .75 * j / 30), p.z + z))
        m = len(P) * 3; F = [(j * s + k, j * s + (k + 1) % s, (j + 1) * s + (k + 1) % s, (j + 1) * s + k) for j in range(m - 1) for k in range(s)]; emit('culm', V, F, 'bamboo', True, lm=False)
        k = 17; t = [r.uniform(.42, 1) for _ in range(k)]; p = np.array([P[int(u * 29)] for u in t]); b = G.uniform(0, 2 * PI, k); d = np.column_stack([np.cos(b), np.sin(b), G.uniform(-.1, .45, k)]); cards('bamboo', p, d, .95, [x, y, h * .6], up=.4)

def tuft(cell, n, size, R): a = G.uniform(0, PI, n); P = np.column_stack([G.normal(0, R, n), G.normal(0, R, n), np.zeros(n)]); _tuft(cell, P, a, size)
def _tuft(cell, P, a, size):
    cx, cy = CELLS[cell]; e = .004; U = np.array([(cx + e, 3 - cy + e), (cx + 1 - e, 3 - cy + e), (cx + 1 - e, 4 - cy - e), (cx + e, 4 - cy - e)]) / 4; n = len(P); s = size * G.uniform(.8, 1.2, n); X = np.column_stack([np.cos(a), np.sin(a), 0 * a]) * s[:, None] / 2; Z = np.array([0, 0, 1.]) * s[:, None]
    V = np.stack([P - X, P + X, P + X + Z, P - X + Z], 1); N = np.tile([[0, 0, 1.]], (4 * n, 1)); emit('tuft', V.reshape(-1, 3), np.arange(4 * n).reshape(-1, 4), 'foliage', normals=N, uv=np.tile(U, (n, 1)), lm=False)

def lily():
    cx, cy = CELLS['lily']; U = np.array([(cx, 3 - cy), (cx + 1, 3 - cy), (cx + 1, 4 - cy), (cx, 4 - cy)]) / 4; emit('lily', [(-.6, -.6, .012), (.6, -.6, .012), (.6, .6, .012), (-.6, .6, .012)], [(0, 1, 2, 3)], 'foliage', uv=U, lm=False)

PLANTS = {
    'maple1': lambda: broadleaf('maple', 5.2, .13, 3, .85, 520), 'maple2': lambda: broadleaf('maple', 4.2, .11, 8, .75, 420, lean=.25), 'maplered1': lambda: broadleaf('maplered', 5.4, .13, 5, .85, 540), 'maplered2': lambda: broadleaf('maplered', 4.0, .11, 11, .75, 420, lean=-.3),
    'sakura1': lambda: broadleaf('sakura', 6.6, .2, 2, .95, 760, spread=.95, up=.2, bark='barkpale'), 'sakura2': lambda: broadleaf('sakura', 5.4, .17, 9, .9, 600, spread=1., up=.12, bark='barkpale', lean=.2), 'broad1': lambda: broadleaf('broad', 7.5, .18, 4, 1.05, 620), 'broad2': lambda: broadleaf('broad', 6., .15, 12, .95, 520),
    'bare1': lambda: broadleaf('twig', 6., .16, 6, 1., 330), 'bare2': lambda: broadleaf('twig', 4.6, .12, 13, .9, 240), 'niwaki1': lambda: pine_garden(3.4, 1), 'niwaki2': lambda: pine_garden(2.5, 4, pads=7), 'niwaki3': lambda: pine_garden(5.2, 2, pads=12), 'niwakisnow': lambda: pine_garden(3.4, 1, 'snowpine'),
    'cedar1': lambda: conifer(15, 1), 'cedar2': lambda: conifer(11, 2, n=240), 'cedarsnow': lambda: conifer(13, 3, 'snowpine', .19, 280), 'cedarfar': lambda: conifer(14, 5, R=.2, n=70, size=.27), 'broadfar': lambda: broadleaf('broad', 8., .2, 7, 2.3, 90, depth=2), 'maplefar': lambda: broadleaf('maplered', 7., .2, 7, 2.2, 90, depth=2), 'snowfar': lambda: conifer(13, 6, 'snowpine', .22, 70, size=.28), 'sakurafar': lambda: broadleaf('sakura', 7., .2, 17, 2.2, 90, depth=2),
    'azalea1': lambda: shrub('azalea', .55, .5, 190, .3), 'azalea2': lambda: shrub('azalea', .9, .7, 360, .34, 2), 'azaleapink': lambda: shrub('azaleapink', .65, .55, 230, .32, 1), 'hedge': lambda: shrub('azalea', .5, .95, 330, .32, 3, True), 'camellia': lambda: shrub('broad', .7, 1.3, 260, .42, 4), 'tea': lambda: shrub('tea', .55, .72, 260, .32, 5),
    'bamboo1': lambda: bamboo(1), 'bamboo2': lambda: bamboo(2, 4, 10.5), 'bamboo3': lambda: bamboo(3, 3, 7.5, .5), 'grass': lambda: tuft('grass', 5, .34, .10), 'susuki': lambda: tuft('susuki', 7, 1.25, .14), 'iris': lambda: tuft('iris', 5, .75, .12), 'lily': lily}
SCANS = {'fern1': ('fern_02', 'fern_02_b', 2400, 1.), 'fern2': ('fern_02', 'fern_02_a', 900, 1.), 'bush1': ('shrub_02', 'shrub_02_a', 4500, .8), 'bush2': ('shrub_02', 'shrub_02_c', 4500, .8), 'herb1': ('shrub_03', 'shrub_03_a', 1200, 1.2), 'herb2': ('shrub_03', 'shrub_03_c', 1000, 1.2)}

def plants():
    K.reset(); objs = []; info = {}
    for n in [*PLANTS, *SCANS]:
        C.pieces.clear(); C.rng.seed(len(n)); globals()['G'] = np.random.default_rng(sum(map(ord, n)))
        if n in PLANTS: PLANTS[n]()
        else: m, node, t, sc = SCANS[n]; C.scan(m, node, t, scale=sc)
        Q = C.flatten(); Q['uv2'] = np.full((len(Q['idx']), 2), -1.); o, LL, *_ = C.mesh_from(Q, np.arange(len(Q['cnt'])), n, Q['mats'], C.blender_mat); V = Q['V']; hgt = V[:, 2].max()
        z = V[Q['idx']][:, 2]; rad = np.hypot(V[Q['idx']][:, 0], V[Q['idx']][:, 1]); R = max(.2, np.percentile(rad, 95)); lf = np.isin(Q['mat'][Q['face']], [i for i, m in enumerate(Q['mats']) if m == 'foliage' or m.startswith('scan')])
        occ = np.where(lf, np.clip(.38 + .42 * (rad / R) ** 1.5 + .35 * (z / hgt), .25, 1), .55); a = o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')      # r = openness, g = how much it sways, b = leaf
        a.data.foreach_set('color', np.column_stack([occ, np.clip(z / hgt, 0, 1) ** 1.5 * np.where(lf, .4 + .6 * rad / R, .3), lf, np.ones(len(z))]).astype(np.float32).ravel()); o.data.color_attributes.active_color = a; o.data.uv_layers.active = o.data.uv_layers['UVMap']; objs.append(o)
        info[n] = dict(h=float(hgt), r=float(R), tris=int((Q['cnt'] - 2).sum()), mats=Q['mats'])
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=os.path.join(C.ASSETS, 'plants.glb'), use_selection=True, export_format='GLB', export_materials='PLACEHOLDER', export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_animations=False, export_yup=True)
    ms = {m for i in info.values() for m in i['mats']}; json.dump(dict(plants=info, materials={m: C.mat_info(m) for m in ms}), open(os.path.join(C.ASSETS, 'plants.json'), 'w'), indent=0)
    for i, o in enumerate(objs): o.location = ((i % 10) * 7, -(i // 10) * 12, 0)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(C.ASSETS, 'plants.blend'), compress=True); print({n: i['tris'] for n, i in info.items()}); print('plants done')

if __name__ == '__main__':
    for job in sys.argv[sys.argv.index('--') + 1:]: globals()[job]()
