"""jpcore.py - photo materials, geometry collection, light baking and export (shared library).

How it works
  * Every builder ends in emit(), which files geometry away as numpy arrays (nothing is a Blender object yet).
  * bake() lets Cycles work out the bounced light: big flat faces get a light map, small or curved ones get light per vertex.
  * export() writes one .glb, one light map (.exr) and one .json that the Godot project reads.
"""
import bpy, contextlib, ctypes, glob, json, math, os, random, sys, time
import numpy as np
from mathutils import Matrix, Vector
import kit as K
from kit import at, PI

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, 'game')
ASSETS = os.path.join(GAME, 'assets')
TEX = os.path.join(ASSETS, 'tex')
LAMP = 6.0            # lamps light the room this much more than they visibly glow
LMAX = 8.0            # brightest vertex light that can be stored

# ------------------------------------------------------------------ materials
# name: (texture, size in metres, average linear colour, options)
# options: g=grain follows the long side, s=saturation kept from the photo, r=roughness multiplier, n=normal strength,
#          m=metal, two=seen from both sides, e=glow strength, flat=no photo at all (plain colour with roughness r)
MATS = {
    'hinoki': ('oak_wood_planks', 1.2, (.50, .335, .19), dict(g=1, s=.8, r=.95)),
    'cedar': ('oak_wood_planks', 1.2, (.30, .175, .09), dict(g=1, s=.9)),
    'timber': ('lacquered_cherry_wood', 1.0, (.13, .072, .038), dict(g=1, s=.9)),
    'dark': ('lacquered_cherry_wood', 1.0, (.045, .027, .017), dict(g=1, s=.8)),
    'aged': ('fine_grained_wood', .9, (.105, .078, .055), dict(s=.8)),
    'deck': ('wood_floor_deck', 1.8, (.23, .13, .066), dict(g=1, s=.75, r=.8)),
    'deckdark': ('wood_floor_deck', 1.8, (.10, .058, .034), dict(g=1, s=.7, r=.75)),
    'decklight': ('wood_floor_deck', 1.8, (.44, .29, .165), dict(g=1, s=.55, r=.7)),
    'greywood': ('wood_floor_deck', 1.8, (.24, .215, .18), dict(g=1, s=.25)),
    'ceiling': ('oak_wood_planks', 1.2, (.36, .225, .12), dict(g=1, s=.85)),
    'yakisugi': ('japanese_wooden_wall', 1.82, (.022, .021, .021), dict(s=.6)),
    'yakibrown': ('japanese_wooden_wall', 1.82, (.085, .052, .032), dict(s=.0)),
    'shikkui': ('white_plaster_02', 1.6, (.74, .725, .68), dict(s=.35, n=.5)),
    'juraku': ('yellow_plaster', 2.0, (.44, .34, .205), dict(s=.55, n=.8)),
    'clay': ('clay_plaster', 2.0, (.335, .225, .13), dict(s=.8)),
    'bengara': ('clay_plaster', 2.0, (.34, .085, .045), dict(s=.5)),
    'sage': ('clay_plaster', 2.0, (.235, .26, .19), dict(s=.2)),
    'indigo': ('clay_plaster', 2.0, (.045, .075, .14), dict(s=.2)),
    'greyplaster': ('grey_plaster', 2.0, (.33, .32, .30), dict(s=.4)),
    'concrete': ('brushed_concrete', 2.5, (.36, .35, .335), dict(s=.4)),
    'concretedark': ('brushed_concrete', 2.5, (.12, .12, .12), dict(s=.3)),
    'tatami': ('tatami_mat', 1.8, (.44, .385, .195), dict(s=.9)),
    'washi': (None, 1.0, (.88, .84, .75), dict(two=1, full=1)),
    'lamp': ('white_plaster_02', .6, (.9, .8, .62), dict(s=.2, n=.2, two=1, e=5.5, ec=(1, .76, .50))),
    'lampsoft': ('white_plaster_02', .6, (.9, .8, .62), dict(s=.2, n=.2, two=1, e=2.2, ec=(1, .78, .54))),
    'ember': (None, 1, (.2, .03, .01), dict(e=9, ec=(1, .25, .05), r=.9)),
    'screen': (None, 1, (.02, .02, .02), dict(e=1.5, ec=(.55, .75, 1), r=.2)),
    'fusuma': ('white_plaster_02', 1.3, (.66, .61, .50), dict(s=.4, n=.3)),
    'fusumablue': ('white_plaster_02', 1.3, (.10, .17, .24), dict(s=.2, n=.3)),
    'fusumagreen': ('white_plaster_02', 1.3, (.20, .25, .15), dict(s=.2, n=.3)),
    'gold': ('white_plaster_02', .8, (.80, .53, .16), dict(s=.0, n=.35, m=.75, r=.42)),
    'art_pine': ('art_pine', 0, None, dict(raw=1, r=.6)),
    'art_waves': ('art_waves', 0, None, dict(raw=1, r=.8)),
    'art_crane': ('art_crane', 0, None, dict(raw=1, r=.6)),
    'art_hills': ('art_hills', 0, None, dict(raw=1, r=.8)),
    'art_moon': ('art_moon', 0, None, dict(raw=1, r=.8)),
    'art_enso': ('art_enso', 0, None, dict(raw=1, r=.8)),
    'art_map': ('art_map', 0, None, dict(raw=1, r=.8)),
    'art_stars': ('art_stars', 0, None, dict(raw=1, r=.6)),
    'tile': ('grey_plaster', .7, (.085, .09, .098), dict(s=.25, r=.62, n=.8)),
    'tileblue': ('grey_plaster', .7, (.05, .085, .105), dict(s=.3, r=.45, n=.7)),
    'tilered': ('grey_plaster', .7, (.19, .075, .045), dict(s=.3, r=.7, n=.7)),
    'copper': ('grey_plaster', .9, (.16, .29, .24), dict(s=.3, r=.75, n=.5)),
    'thatch': ('thatch_roof_angled', .54, (.20, .155, .098), dict(s=.0)),
    'thatchcut': ('thatch_roof_angled', .4, (.29, .22, .13), dict(s=.0)),
    'granite': ('gravel_floor_02', .75, (.34, .335, .32), dict(s=.5, n=.35)),
    'granitedark': ('gravel_floor_02', .75, (.085, .087, .09), dict(s=.5, n=.3, r=.6)),
    'oldstone': ('mossy_rock', 2.0, (.25, .245, .20), dict(s=.75)),
    'stonewall': ('japanese_stone_wall', 1.9, (.27, .265, .245), dict(s=.8)),
    'slate': ('slate_floor', 2.29, (.085, .083, .085), dict(s=.35)),
    'paving': ('stone_pathway', 2.2, (.27, .245, .205), dict(s=.45)),
    'cliff': ('rock_face', 3.6, (.235, .215, .185), dict(s=.35, n=1.2)),
    'cavern': ('rock_face', 2.4, (.15, .14, .13), dict(s=.25, n=1.3)),
    'gravel': ('gravel_floor_02', 2.0, (.50, .485, .45), dict(s=.6)),
    'raked': ('raked_gravel', 1.6, (.56, .545, .51), dict(s=.6)),
    'pebbles': ('gravel_floor_02', 5.0, (.17, .17, .165), dict(s=.5, n=1.4)),
    'moss': ('leafy_grass', 1.4, (.070, .112, .020), dict(s=.7, n=1.3)),
    'grass': ('leafy_grass', 2.0, (.105, .135, .040), dict(s=.8)),
    'forest': ('leaves_forest_ground', 1.8, (.10, .078, .045), dict(s=.7)),
    'autumn': ('forest_floor', 2.14, (.19, .115, .055), dict(s=1.1)),
    'sand': ('coast_sand_01', 6.0, (.50, .42, .305), dict(s=.8)),
    'snow': ('snow_02', 3.0, (.82, .84, .87), dict(s=.25, n=.7)),
    'bark': ('japanese_cedar_bark', 1.0, (.115, .078, .055), dict(s=.8)),
    'barkpale': ('sakura_bark', 1.3, (.16, .135, .115), dict(s=.7)),
    'bamboofence': ('bamboo_wall', 2.0, (.34, .265, .14), dict(s=.8)),
    'bamboo': ('sakura_bark', 3.0, (.17, .20, .062), dict(s=.0, n=.15, r=.45)),
    'bamboodry': ('sakura_bark', 3.0, (.42, .315, .15), dict(s=.0, n=.15, r=.5)),
    'linen': ('rough_linen', .5, (.70, .66, .57), dict(s=.0, two=1)),
    'linengrey': ('rough_linen', .5, (.25, .245, .235), dict(s=.0, two=1)),
    'linenindigo': ('rough_linen', .5, (.045, .085, .20), dict(s=.0, two=1)),
    'linenred': ('rough_linen', .5, (.36, .035, .03), dict(s=.0, two=1)),
    'linenochre': ('rough_linen', .5, (.44, .25, .06), dict(s=.0, two=1)),
    'linengreen': ('rough_linen', .5, (.085, .125, .06), dict(s=.0, two=1)),
    'rope': ('rough_linen', .12, (.40, .31, .18), dict(s=.0)),
    'lacquer': (None, 1, (.012, .010, .010), dict(r=.16)),
    'lacquerred': (None, 1, (.30, .018, .012), dict(r=.18)),
    'iron': ('grey_plaster', .4, (.055, .052, .05), dict(s=.2, m=.7, r=.75, n=.8)),
    'steel': (None, 1, (.55, .55, .55), dict(m=1, r=.28)),
    'brass': (None, 1, (.62, .40, .14), dict(m=1, r=.32)),
    'porcelain': (None, 1, (.80, .80, .77), dict(r=.12)),
    'celadon': (None, 1, (.33, .44, .35), dict(r=.16)),
    'ceramicblue': (None, 1, (.035, .075, .22), dict(r=.14)),
    'stoneware': ('clay_plaster', .5, (.15, .095, .06), dict(s=.4, r=.6)),
    'vermilion': (None, 1, (.52, .055, .02), dict(r=.45)),
    'black': (None, 1, (.012, .012, .013), dict(r=.5)),
    'paper': (None, 1, (.72, .67, .55), dict(r=.9)),
    'books1': (None, 1, (.07, .09, .17), dict(r=.8)),
    'books2': (None, 1, (.27, .07, .05), dict(r=.8)),
    'books3': (None, 1, (.33, .26, .15), dict(r=.8)),
    'books4': (None, 1, (.08, .13, .09), dict(r=.8)),
    'pooltile': ('slate_floor', 1.6, (.035, .10, .12), dict(s=.2)),
    'waterfall': (None, 1, (.55, .66, .70), dict(r=.3, two=1)),
    'glass': (None, 1, (.9, .95, .94), dict(glass=1)),
    'water': (None, 1, (.02, .05, .05), dict(water=1)),
    'soot': ('fine_grained_wood', .9, (.03, .023, .018), dict(s=.6)),
}
_avg = {}


def _average(tex):
    """Average linear colour of a photo texture (cached)."""
    if not _avg:
        p = os.path.join(ASSETS, 'averages.json')
        if os.path.exists(p):
            _avg.update(json.load(open(p)))
    if tex not in _avg:
        im = bpy.data.images.load(tex_path(tex, 'diff'))
        im.scale(64, 64)
        a = np.empty(64 * 64 * 4, np.float32)
        im.pixels.foreach_get(a)
        a = a.reshape(-1, 4)[:, :3]
        a = np.where(a < .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
        _avg[tex] = [float(x) for x in a.mean(0)]
        bpy.data.images.remove(im)
        json.dump(_avg, open(os.path.join(ASSETS, 'averages.json'), 'w'), indent=0)
    return _avg[tex]


def tex_path(tex, kind):
    if tex.startswith('scan:'):
        d = os.path.join(ASSETS, 'models', tex[5:].split('/')[0], 'textures')
        base = tex[5:].split('/')[1]
        for s in {'diff': ('_diff_', '_diffuse_'), 'nor': ('_nor_gl_',), 'arm': ('_arm_', '_rough_')}[kind]:
            g = glob.glob(os.path.join(d, base + s + '*'))
            if g:
                return g[0]
        return None
    p = os.path.join(TEX, f'{tex}_{kind}.jpg')
    return p if os.path.exists(p) else None


def mat_info(name):
    """Everything both Blender and Godot need to know about a material."""
    if name.startswith('scan:'):
        tex, size, col, o = name, 0, None, dict(raw=1)
    else:
        tex, size, col, o = MATS[name]
    d = dict(tex=tex, size=size, rough=o.get('r', 1.), normal=o.get('n', 1.), metal=o.get('m', 0.), sat=o.get('s', 1.), two=bool(o.get('two')),
             emit=[c * o['e'] for c in o['ec']] if 'e' in o else [0, 0, 0], glass=bool(o.get('glass')), water=bool(o.get('water')), full=bool(o.get('full')),
             grain=bool(o.get('g')))
    if tex:
        a = np.array(_average(tex))
        if o.get('raw'):
            d['tint'], d['avg'] = [1, 1, 1], a.tolist()
        else:
            grey = a @ [.2126, .7152, .0722]
            mixed = grey + (a - grey) * d['sat']
            d['tint'] = (np.array(col) / np.maximum(mixed, 1e-3)).tolist()
            d['avg'] = list(col)
        d['maps'] = {k: os.path.relpath(tex_path(tex, k), GAME).replace('\\', '/') for k in ('diff', 'nor', 'arm') if tex_path(tex, k)}
    else:
        d['tint'] = d['avg'] = list(col)
        d['maps'] = {}
    return d


def blender_mat(name):
    """Textured material for viewing and rendering the .blend."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    d = mat_info(name)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    T = m.node_tree
    b = next(n for n in T.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Metallic'].default_value = d['metal']
    b.inputs['Roughness'].default_value = min(1, d['rough'])
    b.inputs['Base Color'].default_value = (*d['avg'], 1)
    b.inputs['Emission Color'].default_value = (*d['emit'], 1)
    b.inputs['Emission Strength'].default_value = 1 if max(d['emit']) else 0
    if d['glass'] or d['water']:
        b.inputs['Roughness'].default_value = .02
        b.inputs['Alpha'].default_value = .12 if d['glass'] else .75
        return m
    N, L = T.nodes.new, T.links.new

    def image(kind, data=True):
        n = N('ShaderNodeTexImage')
        n.image = bpy.data.images.load(os.path.join(GAME, d['maps'][kind]), check_existing=True)
        n.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'
        return n
    if 'diff' in d['maps']:
        hs, mx = N('ShaderNodeHueSaturation'), N('ShaderNodeMix')
        hs.inputs['Saturation'].default_value = d['sat']
        mx.data_type, mx.blend_type = 'RGBA', 'MULTIPLY'
        mx.clamp_result = False
        mx.inputs['Factor'].default_value = 1
        L(image('diff', False).outputs[0], hs.inputs['Color'])
        L(hs.outputs[0], mx.inputs[6])
        mx.inputs[7].default_value = (*d['tint'], 1)
        L(mx.outputs[2], b.inputs['Base Color'])
    if 'arm' in d['maps']:
        sp, mu = N('ShaderNodeSeparateColor'), N('ShaderNodeMath')
        mu.operation, mu.use_clamp = 'MULTIPLY', True
        mu.inputs[1].default_value = d['rough']
        L(image('arm').outputs[0], sp.inputs[0])
        L(sp.outputs[1], mu.inputs[0])
        L(mu.outputs[0], b.inputs['Roughness'])
    if 'nor' in d['maps']:
        nm = N('ShaderNodeNormalMap')
        nm.uv_map = 'UVMap'
        nm.inputs['Strength'].default_value = d['normal']
        L(image('nor').outputs[0], nm.inputs['Color'])
        L(nm.outputs[0], b.inputs['Normal'])
    return m


def bake_mat(name, img=None):
    """Plain average-colour version used while baking (fast, and bounce light needs no detail)."""
    n = 'bk_' + name + ('' if img is None else '_lm')
    if n in bpy.data.materials:
        return bpy.data.materials[n]
    d = mat_info(name)
    m = bpy.data.materials.new(n)
    m.use_nodes = True
    T = m.node_tree
    T.nodes.clear()
    N, L = T.nodes.new, T.links.new
    out = N('ShaderNodeOutputMaterial')
    df = N('ShaderNodeBsdfDiffuse')
    df.inputs[0].default_value = (*np.clip(np.array(d['avg']) * (1 - .6 * d['metal']) + .0, 0, .9), 1)
    last = df
    if d['glass'] or d['water']:
        last = N('ShaderNodeBsdfTransparent')
        last.inputs[0].default_value = (.88, .92, .91, 1) if d['glass'] else (.25, .42, .42, 1)
    elif d['full']:                       # paper lets about half the light through
        tr, mx = N('ShaderNodeBsdfTranslucent'), N('ShaderNodeMixShader')
        tr.inputs[0].default_value = (.92, .87, .76, 1)
        mx.inputs[0].default_value = .5
        L(df.outputs[0], mx.inputs[1])
        L(tr.outputs[0], mx.inputs[2])
        last = mx
    elif max(d['emit']):
        em, ad = N('ShaderNodeEmission'), N('ShaderNodeAddShader')
        em.inputs[0].default_value = (*[q * LAMP for q in d['emit']], 1)
        L(df.outputs[0], ad.inputs[0])
        L(em.outputs[0], ad.inputs[1])
        last = ad
    L(last.outputs[0], out.inputs[0])
    if img is not None:
        t = N('ShaderNodeTexImage')
        t.image = img
        uv = N('ShaderNodeUVMap')
        uv.uv_map = 'UV2'
        L(uv.outputs[0], t.inputs[0])
        T.nodes.active = t
    return m


# ------------------------------------------------------------------ collecting geometry
pieces = []
solids = []
movers = {}
_state = [dict(zone='house', mover=None, solid=True, dens=1.)]
rng = random.Random(5)


def reset():
    K.reset()
    pieces.clear(); solids.clear(); movers.clear()
    rng.seed(5)


@contextlib.contextmanager
def using(**kw):
    """Set zone=, mover=, solid=, dens= (light map detail) for everything built inside."""
    _state.append({**_state[-1], **kw})
    yield
    _state.pop()


def mover(name, pivot):
    """Everything built inside moves together in the game; pivot is in local coordinates."""
    p = K._M[-1] @ Vector(pivot)
    movers[name] = dict(pivot=list(p))
    return using(mover=name)


def solid(a, b):
    """Something the player bumps into."""
    s = _state[-1]
    if not s['solid']:
        return
    M = K._M[-1]
    lo, hi = Vector([min(p) for p in zip(a, b)]), Vector([max(p) for p in zip(a, b)])
    c, k = M @ ((lo + hi) / 2), M.to_scale().x
    solids.append(dict(c=[round(x, 4) for x in c], s=[round(x * k, 4) for x in hi - lo], r=round(M.to_euler().z, 5), m=s['mover'], z=s['zone']))


def emit(name, v, f, mat, smooth=False, bevel=0, lm=None, axis=None, normals=None, uv=None, isbox=False):
    V = np.asarray(v, float).reshape(-1, 3)
    if not len(f):
        return
    T = np.array(K._M[-1])
    W = V @ T[:3, :3].T + T[:3, 3]
    if isinstance(f, np.ndarray):
        cnt, idx = np.full(len(f), f.shape[1]), f.ravel().astype(np.int64)
    else:
        cnt, idx = np.array([len(q) for q in f]), np.array([i for q in f for i in q], np.int64)
    start = np.concatenate([[0], np.cumsum(cnt)[:-1]])
    face = np.repeat(np.arange(len(cnt)), cnt)
    nxt = np.roll(idx, -1)
    nxt[start + cnt - 1] = idx[start]
    A, B = W[idx], W[nxt]
    c0 = W[idx[start]][face]
    fn = np.add.reduceat(np.cross(A - c0, B - c0), start)
    ar = np.linalg.norm(fn, axis=1) / 2
    fn = fn / np.maximum(ar * 2, 1e-12)[:, None]
    if normals is not None:
        ln = np.asarray(normals) @ T[:3, :3].T
        ln /= np.linalg.norm(ln, axis=1, keepdims=True)
    elif smooth:
        vn = np.zeros_like(W)
        np.add.at(vn, idx, (fn * ar[:, None])[face])
        vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
        ln = vn[idx]
        hard = np.einsum('ij,ij->i', ln, fn[face]) < .55
        ln[hard] = fn[face][hard]
    else:
        ln = fn[face]
    info = MATS.get(mat)
    if uv is None:
        size = (info[1] or 1.) if info else 1.
        P, FN = W[idx], fn[face]
        if info and info[3].get('g'):
            if axis is None:
                e = V.max(0) - V.min(0)
                axis = np.eye(3)[int(np.argmax(e))]
            a = T[:3, :3] @ np.asarray(axis, float)
            a /= np.linalg.norm(a)
            end = np.abs(FN @ a) > .9
            o = np.array([0., 0, 1]) if abs(a[2]) < .9 else np.array([1., 0, 0])
            aa = np.where(end[:, None], o, a)
            s = np.cross(FN, aa)
            uv = np.column_stack([np.einsum('ij,ij->i', P, aa), np.einsum('ij,ij->i', P, s)]) + [rng.random() * 9, rng.random() * 9]
        else:
            ax = np.argmax(np.abs(FN) * [1, 1, 1.001], axis=1)
            uv = np.where((ax == 2)[:, None], P[:, [0, 1]], np.where((ax == 0)[:, None], P[:, [1, 2]] * [1, 1], P[:, [0, 2]]))
        uv = uv / size
    s = _state[-1]
    if lm is None:
        lm = not smooth and len(cnt) <= 80
    if s['mover']:
        lm = False
    flag = np.full(len(cnt), bool(lm))
    if lm:                                              # only faces with some size deserve light map space
        u = A[start] * 0 + (B - A)[start]
        u /= np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1e-9)
        w = np.cross(fn, u)
        pu, pw = np.einsum('ij,ij->i', A - c0, u[face]), np.einsum('ij,ij->i', A - c0, w[face])
        eu = np.maximum.reduceat(pu, start) - np.minimum.reduceat(pu, start)
        ew = np.maximum.reduceat(pw, start) - np.minimum.reduceat(pw, start)
        flag = (np.maximum(eu, ew) > .28) & (np.minimum(eu, ew) > .016)
    pieces.append(dict(V=W, idx=idx, cnt=cnt, ln=ln, uv=uv, fn=fn, lm=flag, mat=mat, zone=s['zone'], mover=s['mover'], dens=s['dens'], var=rng.random(), isbox=isbox and not s['mover']))


@contextlib.contextmanager
def _nojoin(name, bevel=0):
    yield

K.emit = emit                       # the older toolkit's shapes now feed this collector
K.joined = _nojoin


# chamfered box template: 24 points, 6 big faces, 12 edges, 8 corners
def _template():
    pts, grp = [], []
    for ax in range(3):
        for s in (-1, 1):
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = [0, 0, 0]
                p[ax], p[(ax + 1) % 3], p[(ax + 2) % 3] = s, a, b
                pts.append(tuple(p)); grp.append((ax, s))
    find = lambda ax, p: next(i for i, (q, g) in enumerate(zip(pts, grp)) if g[0] == ax and q == tuple(p))
    F = [tuple(range(i * 4, i * 4 + 4)) for i in range(6)]
    for ax in range(3):
        b, c = (ax + 1) % 3, (ax + 2) % 3
        for sb in (-1, 1):
            for sc in (-1, 1):
                p, q = [0] * 3, [0] * 3
                p[ax], q[ax] = -1, 1
                p[b] = q[b] = sb
                p[c] = q[c] = sc
                F.append((find(b, p), find(b, q), find(c, q), find(c, p)))
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (-1, 1):
                F.append(tuple(find(k, (x, y, z)) for k in range(3)))
    pts, N = np.array(pts, float), np.zeros((24, 3))
    for i, (ax, s) in enumerate(grp):
        N[i, ax] = s
    inset = 1 - np.abs(N)
    q = pts * (1 - .1 * inset)
    out = []
    for f in F:
        n = np.cross(q[f[1]] - q[f[0]], q[f[2]] - q[f[0]])
        out.append(f if n @ q[list(f)].mean(0) > 0 else f[::-1])
    return pts, N, inset, out

_P, _N, _I, _F = _template()
_FI = np.array([i for f in _F for i in f])
_NL = _N[_FI]


def _hexa(c, X, Y, Z, h, mat, ch, axis):
    """Box from centre, unit axes and half sizes with a small chamfer."""
    ch = min(ch, min(h) * .45)
    if ch <= 0:
        v = [Vector(c) + X * a * h[0] + Y * b * h[1] + Z * d * h[2] for d in (-1, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        return emit('b', [tuple(p) for p in v], K.BOXF, mat, axis=axis)
    q = _P * (np.array(h) - _I * ch)
    R = np.array([X, Y, Z])
    emit('b', q @ R + np.array(c), _F, mat, lm=True, axis=axis, normals=_NL @ R, isbox=True)


EX, EY, EZ = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def box(a, b, mat, ch=.004, col=False, axis=None):
    """Box between two corners.  col=True makes it solid."""
    lo, hi = [min(p) for p in zip(a, b)], [max(p) for p in zip(a, b)]
    h = [(q - p) / 2 for p, q in zip(lo, hi)]
    if min(h) < 1e-5:
        return
    if axis is None:
        axis = [EX, EY, EZ][h.index(max(h))]
    _hexa([(p + q) / 2 for p, q in zip(lo, hi)], EX, EY, EZ, h, mat, ch, axis)
    if col:
        solid(lo, hi)

K.box = lambda name, a, b, mat, bevel=.01: box(a, b, mat, .004 if bevel else 0)


def bar(p, q, w, h, mat, ch=.004):
    """Beam between two points; w = width, h = height."""
    p, q = Vector(p), Vector(q)
    d = q - p
    if d.length < 1e-4:
        return
    X = d.normalized()
    up = EZ if abs(X.z) < .99 else EY
    Y = up.cross(X).normalized()
    _hexa((p + q) / 2, X, Y, X.cross(Y), (d.length / 2, w / 2, h / 2), mat, ch, X)

K.bar = lambda name, p, q, w, h, mat, bevel=.005: bar(p, q, w, h, mat)


def quad(a, b, c, d, mat, uv=None, lm=True, axis=None):
    emit('q', [a, b, c, d], [(0, 1, 2, 3)], mat, lm=lm, uv=uv, axis=axis)


def cushion(name, a, b, mat, n=8, e=.28):
    """Soft rounded box: a finely divided cube pushed towards a pillow shape."""
    lo, hi = np.minimum(a, b).astype(float), np.maximum(a, b).astype(float)
    c, h = (lo + hi) / 2, (hi - lo) / 2
    n = max(6, n)
    g = np.sin(np.linspace(-1, 1, n + 1) * PI / 2)
    V, F = [], []
    for ax in range(3):
        for s in (-1, 1):
            S, T = np.meshgrid(g, g)
            P = np.zeros((S.size, 3))
            P[:, ax], P[:, (ax + 1) % 3], P[:, (ax + 2) % 3] = s, S.ravel(), T.ravel()
            i = (np.arange(n)[:, None] * (n + 1) + np.arange(n)[None]).ravel() + len(V) * S.size
            q = np.column_stack([i, i + 1, i + n + 2, i + n + 1])
            V.append(P); F.append(q if s > 0 else q[:, ::-1])
    V, F = np.vstack(V), np.vstack(F)
    k = 2 / max(.12, e)
    V = V / (np.abs(V) ** k).sum(1, keepdims=True) ** (1 / k)
    flat = np.argmin(h)
    r = np.hypot(V[:, (flat + 1) % 3], V[:, (flat + 2) % 3])
    V[:, flat] *= .80 + .2 * np.cos(np.clip(r, 0, 1) * PI / 2) + .02 * np.sin(V[:, (flat + 1) % 3] * 7 + rng.random() * 6) * np.cos(V[:, (flat + 2) % 3] * 5)
    key = np.round(V, 5)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    emit(name, V[first] * h + c, inv.reshape(-1)[F], mat, True)

K.cushion = cushion


def sheet(p, u, v, mat, nu=1, nv=1, uv01=False):
    """Flat grid p + u*s + v*t; more cells give smoother light on moving parts."""
    p, u, v = map(np.array, (p, u, v))
    S, T = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1))
    P = p + S.reshape(-1, 1) * u + T.reshape(-1, 1) * v
    i = (np.arange(nv)[:, None] * (nu + 1) + np.arange(nu)[None]).ravel()
    F = np.column_stack([i, i + 1, i + nu + 2, i + nu + 1])
    emit('s', P, F, mat, uv=np.column_stack([S.ravel(), T.ravel()])[F.ravel()] if uv01 else None, lm=not _state[-1]['mover'])


def art(p, u, v, mat):
    """A picture filling one rectangle (v points up the picture)."""
    sheet(p, u, v, mat, 4, 8, True)


# ------------------------------------------------------------------ photo-scanned props
_scans = {}


def _load_scan(model):
    if model in _scans:
        return _scans[model]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ASSETS, 'models', model, model + '.gltf'))
    out = {}
    for o in [o for o in bpy.data.objects if o not in before]:
        if o.type == 'MESH':
            out[o.name.split('.')[0]] = o
            o.matrix_world = Matrix()
        for c in list(o.users_collection):
            c.objects.unlink(o)
    _scans[model] = out
    return out


_scan_mesh = {}


def scan(model, node=None, tris=1500, z=0., scale=1., sit=True):
    """Place a photo-scanned object at the current position.  tris limits its detail."""
    key = (model, node, tris)
    if key not in _scan_mesh:
        S = _load_scan(model)
        parts = []
        for n, o in S.items():
            if node and node not in n:
                continue
            me = o.data
            me.calc_loop_triangles()
            if len(me.loop_triangles) > tris:
                bpy.context.scene.collection.objects.link(o)
                md = o.modifiers.new('d', 'DECIMATE')
                md.ratio = tris / len(me.loop_triangles)
                bpy.context.view_layer.update()
                me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
                o.modifiers.clear()
                bpy.context.scene.collection.objects.unlink(o)
            V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V)
            cnt = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_total', cnt)
            idx = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', idx)
            UV = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', UV)
            nt = o.data.materials[0].node_tree
            im = next(x.image for x in nt.nodes if x.type == 'TEX_IMAGE' and '_diff' in x.image.filepath)
            base = os.path.basename(im.filepath).split('_diff')[0]
            F = [tuple(q) for q in np.split(idx, np.cumsum(cnt)[:-1])]
            parts.append((V.reshape(-1, 3), F, UV.reshape(-1, 2), f'scan:{model}/{base}'))
        lo = np.min([p[0].min(0) for p in parts], 0)
        hi = np.max([p[0].max(0) for p in parts], 0)
        _scan_mesh[key] = (parts, lo, hi)
    parts, lo, hi = _scan_mesh[key]
    c = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2] if sit else 0])
    with at(0, 0, z, 0, scale):
        for V, F, UV, m in parts:
            emit(model, V - c, F, m, True, lm=False, uv=UV)
    return (hi - lo) * scale


# ------------------------------------------------------------------ flattening, light map layout
def flatten():
    """Join all pieces into big arrays, splitting points where the normal differs."""
    mats = sorted({p['mat'] for p in pieces})
    groups = sorted({(p['zone'], p['mover'] or '') for p in pieces})
    vo, V, idx, cnt, ln, uv, fm, fg, fl, fv, fd, fnn, fp = 0, [], [], [], [], [], [], [], [], [], [], [], []
    for k, p in enumerate(pieces):
        n = len(p['cnt'])
        V.append(p['V']); idx.append(p['idx'] + vo); vo += len(p['V'])
        cnt.append(p['cnt']); ln.append(p['ln']); uv.append(p['uv']); fl.append(p['lm']); fnn.append(p['fn'])
        fm.append(np.full(n, mats.index(p['mat']))); fg.append(np.full(n, groups.index((p['zone'], p['mover'] or ''))))
        fv.append(np.full(n, p['var'])); fd.append(np.full(n, p['dens']))
    c = np.concatenate
    lo_, fo_, boxes = 0, 0, []
    for p in pieces:
        if p['isbox']:
            boxes.append((lo_, fo_))
        lo_ += len(p['idx']); fo_ += len(p['cnt'])
    G = dict(boxes=np.array(boxes, int).reshape(-1, 2), V=c(V), idx=c(idx), cnt=c(cnt), ln=c(ln), uv=c(uv), mat=c(fm), grp=c(fg), lm=c(fl), var=c(fv), dens=c(fd), fn=c(fnn), mats=mats, groups=groups)
    keep = np.ones(len(G['cnt']), bool)
    G['start'] = np.concatenate([[0], np.cumsum(G['cnt'])[:-1]])
    G['face'] = np.repeat(np.arange(len(G['cnt'])), G['cnt'])
    G['full'] = np.array([mat_info(m)['full'] for m in mats])[G['mat']]
    return G


def layout(G, S=4096, top=44.):
    """Give every light mapped face its own rectangle in one square picture."""
    F = np.flatnonzero(G['lm'])
    L = G['lm'][G['face']]
    st, face = G['start'], G['face']
    P = G['V'][G['idx']]
    p0, p1 = P[st], P[st + 1]
    u = p1 - p0
    u /= np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1e-9)
    w = np.cross(G['fn'], u)
    a = np.einsum('ij,ij->i', P - p0[face], u[face])
    b = np.einsum('ij,ij->i', P - p0[face], w[face])
    a0, b0 = np.minimum.reduceat(a, st), np.minimum.reduceat(b, st)
    wa, wb = np.maximum.reduceat(a, st) - a0, np.maximum.reduceat(b, st) - b0
    a, b = a - a0[face], b - b0[face]
    pad, d = 3, top
    while True:
        k = d * G['dens'][F]
        ni = np.minimum(np.ceil(wa[F] * k).astype(int) + 1, S - 8)
        nj = np.minimum(np.ceil(wb[F] * k).astype(int) + 1, S - 8)
        rot = nj > ni
        W, H = np.where(rot, nj, ni), np.where(rot, ni, nj)
        order = np.lexsort((-W, -H))
        X, Y = np.zeros(len(F), int), np.zeros(len(F), int)
        x = y = 2
        sh, ok = 0, True
        for i in order:
            if x + W[i] + pad > S:
                y += sh + pad; x = 2; sh = 0
            if sh == 0:
                sh = H[i]
                if y + sh + pad > S:
                    ok = False
                    break
            X[i], Y[i] = x, y
            x += W[i] + pad
        if ok:
            break
        d *= .94
    pos = np.zeros(len(G['cnt']), int)
    pos[F] = np.arange(len(F))
    f = pos[face]
    s, t = a / np.maximum(wa, 1e-9)[face] * (ni[f] - 1), b / np.maximum(wb, 1e-9)[face] * (nj[f] - 1)
    r = rot[f]
    U = np.column_stack([X[f] + .5 + np.where(r, t, s), Y[f] + .5 + np.where(r, s, t)]) / S
    U[~L] = -1
    G['uv2'] = U
    print(f'light map: {len(F)} faces, {d:.1f} texels per metre, {(y + sh) / S:.0%} full')
    return S


def mesh_from(G, faces, name, mats, material, split=True, origin=None):
    """Blender mesh from a subset of the faces."""
    L = np.zeros(len(G['cnt']), bool)
    L[faces] = True
    LL = L[G['face']]
    idx, ln = G['idx'][LL], G['ln'][LL]
    key = np.column_stack([idx, np.round(ln * 50).astype(np.int64)])
    k1 = key[:, 0] * 2000003 + key[:, 1] * 10007 + key[:, 2] * 101 + key[:, 3]
    _, first, inv = np.unique(k1, return_index=True, return_inverse=True)
    V = G['V'][idx[first]]
    if origin is not None:
        V = V - np.array(origin)
    cnt = G['cnt'][L]
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel())
    me.loops.add(len(inv)); me.loops.foreach_set('vertex_index', inv.ravel())
    me.polygons.add(len(cnt)); me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(cnt)[:-1]]))
    used = np.unique(G['mat'][L])
    for m in used:
        me.materials.append(material(mats[m]))
    me.polygons.foreach_set('material_index', np.searchsorted(used, G['mat'][L]))
    me.update(calc_edges=True)
    for nm, src in (('UVMap', 'uv'), ('UV2', 'uv2')):
        me.uv_layers.new(name=nm).data.foreach_set('uv', G[src][LL].ravel())
    me.polygons.foreach_set('use_smooth', np.ones(len(cnt), bool))
    me.normals_split_custom_set(ln.tolist())
    o = bpy.data.objects.new(name, me)
    if origin is not None:
        o.location = origin
    bpy.context.scene.collection.objects.link(o)
    return o, LL, first, inv


# ------------------------------------------------------------------ noise removal (Open Image Denoise ships with Blender)
def denoise(img):
    d = os.path.join(os.path.dirname(bpy.app.binary_path), 'blender.shared')
    if not os.path.exists(os.path.join(d, 'OpenImageDenoise.dll')):
        d = os.path.dirname(bpy.app.binary_path)
    os.add_dll_directory(d)
    O = ctypes.CDLL(os.path.join(d, 'OpenImageDenoise.dll'))
    vp, cp, sz = ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t
    O.oidnNewDevice.restype = O.oidnNewFilter.restype = vp
    O.oidnNewDevice.argtypes = [ctypes.c_int]
    O.oidnCommitDevice.argtypes = O.oidnReleaseDevice.argtypes = O.oidnCommitFilter.argtypes = O.oidnExecuteFilter.argtypes = O.oidnReleaseFilter.argtypes = [vp]
    O.oidnNewFilter.argtypes = [vp, cp]
    O.oidnSetSharedFilterImage.argtypes = [vp, cp, vp, ctypes.c_int, sz, sz, sz, sz, sz]
    O.oidnSetFilterBool.argtypes = [vp, cp, ctypes.c_bool]
    O.oidnGetDeviceError.argtypes = [vp, ctypes.POINTER(cp)]
    dev = O.oidnNewDevice(1)
    O.oidnCommitDevice(dev)
    h, w = img.shape[:2]
    src = np.ascontiguousarray(img, np.float32)
    msg = cp()
    for kind in (b'RTLightmap', b'RT'):
        out = np.zeros_like(src)
        f = O.oidnNewFilter(dev, kind)
        O.oidnSetSharedFilterImage(f, b'color', src.ctypes.data, 3, w, h, 0, 0, 0)
        O.oidnSetSharedFilterImage(f, b'output', out.ctypes.data, 3, w, h, 0, 0, 0)
        if kind == b'RT':
            O.oidnSetFilterBool(f, b'hdr', True)
        O.oidnCommitFilter(f)
        O.oidnExecuteFilter(f)
        err = O.oidnGetDeviceError(dev, ctypes.byref(msg))
        O.oidnReleaseFilter(f)
        if not err:
            print('denoised with', kind.decode())
            break
        print('denoiser:', kind.decode(), msg.value)
        out = src
    O.oidnReleaseDevice(dev)
    return out


# ------------------------------------------------------------------ sky and sun
def sky_file(name):
    """Sky photo with its sun disc removed (the sun is a separate light); returns path and sun direction (Blender axes)."""
    out = os.path.join(ASSETS, 'skies', name + '_nosun.exr')
    info = os.path.join(ASSETS, 'skies', name + '.json')
    if not os.path.exists(out) or not os.path.exists(info):
        import OpenImageIO as oi
        a = oi.ImageBuf(os.path.join(ASSETS, 'skies', name + '.hdr')).get_pixels(oi.FLOAT)[:, :, :3]
        h, w = a.shape[:2]
        lum = a @ np.array([.2126, .7152, .0722], np.float32)
        top = lum[:h // 2 + 40]
        m = top >= np.quantile(top, .9999)
        y, x = np.nonzero(m)
        el, az = PI / 2 - (y.mean() + .5) / h * PI, (np.median(x) + .5) / w * 2 * PI
        mean = float(np.average(lum, weights=np.repeat(np.sin((np.arange(h) + .5) / h * PI)[:, None], w, 1) * (np.arange(h)[:, None] < h / 2)))
        cap = max(6 * mean, 1.2)
        a = a * np.minimum(1, cap / np.maximum(lum, 1e-6))[:, :, None] / mean
        b = oi.ImageBuf(oi.ImageSpec(w, h, 3, oi.HALF))
        b.set_pixels(oi.ROI(), a.astype(np.float32))
        b.write(out)
        # direction of image column az in Blender's equirectangular mapping
        d = [-math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)]
        json.dump(dict(dir=d, mean=mean), open(info, 'w'))
    return out, json.load(open(info))


def set_world(sky, strength, rot, tint=(1, 1, 1)):
    path, info = sky_file(sky)
    w = bpy.context.scene.world or bpy.data.worlds.new('World')
    bpy.context.scene.world = w
    w.use_nodes = True
    T = w.node_tree
    T.nodes.clear()
    N, L = T.nodes.new, T.links.new
    out, bg, tx, mp, co, mx = N('ShaderNodeOutputWorld'), N('ShaderNodeBackground'), N('ShaderNodeTexEnvironment'), N('ShaderNodeMapping'), N('ShaderNodeTexCoord'), N('ShaderNodeMix')
    tx.image = bpy.data.images.load(path, check_existing=True)
    mp.inputs['Rotation'].default_value[2] = rot
    mx.data_type, mx.blend_type = 'RGBA', 'MULTIPLY'
    mx.inputs[0].default_value = 1
    mx.inputs[7].default_value = (*tint, 1)
    L(co.outputs['Generated'], mp.inputs[0]); L(mp.outputs[0], tx.inputs[0]); L(tx.outputs[0], mx.inputs[6]); L(mx.outputs[2], bg.inputs[0]); L(bg.outputs[0], out.inputs[0])
    bg.inputs[1].default_value = strength
    return bg, info


# ------------------------------------------------------------------ baking
def bake(V, spp=96, size=4096):
    """V = dict(sky, sky_strength, sky_rot, sky_tint, sun_dir (towards the sun), sun, sun_color)."""
    t0 = time.time()
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    c = s.cycles
    c.device, c.use_adaptive_sampling, c.use_denoising = 'CPU', False, False
    c.max_bounces, c.diffuse_bounces, c.transparent_max_bounces = 7, 7, 12
    c.sample_clamp_indirect = 8
    c.caustics_reflective = c.caustics_refractive = False
    G = flatten()
    S = layout(G, size)
    img = bpy.data.images.new('lightmap', S, S, alpha=False, float_buffer=True)
    img.colorspace_settings.name = 'Non-Color'
    parts = []
    for lm in (True, False):
        for full in (False, True):
            f = np.flatnonzero((G['lm'] == lm) & (G['full'] == full))
            if len(f):
                o, LL, first, inv = mesh_from(G, f, f'bake_{lm}_{full}', G['mats'], (lambda m: bake_mat(m, img)) if lm else bake_mat)
                parts.append((o, lm, full, LL, first, inv))
    bg, info = set_world(V['sky'], V['sky_strength'], V.get('sky_rot', 0), V.get('sky_tint', (1, 1, 1)))
    sd = bpy.data.lights.new('Sun', 'SUN')
    sun = bpy.data.objects.new('Sun', sd)
    s.collection.objects.link(sun)
    sun.rotation_euler = Vector(V['sun_dir']).to_track_quat('Z', 'Y').to_euler()
    sd.energy, sd.color, sd.angle = V['sun'] * PI, V['sun_color'], .02
    page = np.zeros((S, S, 3), np.float32)
    light = np.zeros((len(G['idx']), 3), np.float32)
    print(f'ready to bake after {time.time() - t0:.0f} s'); sys.stdout.flush()
    glow = [m for m in bpy.data.materials if m.name.startswith('bk_') and any(n.type == 'EMISSION' for n in m.node_tree.nodes)]
    lamps = [o for o in s.objects if o.type == 'LIGHT' and o is not sun]
    for phase in ('sun', 'sky'):
        if phase == 'sun' and V['sun'] <= 0:
            continue
        sun.hide_render = phase != 'sun'
        bg.inputs[1].default_value = V['sky_strength'] if phase == 'sky' else 0
        for o in lamps:
            o.hide_render = phase == 'sun'
        for m in glow:
            for n in m.node_tree.nodes:
                if n.type == 'EMISSION':
                    n.inputs[1].default_value = 1 if phase == 'sky' else 0
        for o, lm, full, LL, first, inv in parts:
            t = time.time()
            bpy.ops.object.select_all(action='DESELECT')
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
            c.samples = max(16, spp // 2) if phase == 'sun' else spp
            if not lm:
                c.samples = int(c.samples * 2.5)
            flt = {'INDIRECT'} if phase == 'sun' and not full else {'DIRECT', 'INDIRECT'}
            if lm:
                o.data.uv_layers.active = o.data.uv_layers['UV2']
                bpy.ops.object.bake(type='DIFFUSE', pass_filter=flt, margin=3, margin_type='EXTEND', use_clear=True, target='IMAGE_TEXTURES')
                a = np.empty(S * S * 4, np.float32)
                img.pixels.foreach_get(a)
                page += a.reshape(S, S, 4)[:, :, :3]
            else:
                if 'vc' not in o.data.color_attributes:
                    o.data.color_attributes.new('vc', 'FLOAT_COLOR', 'POINT')
                o.data.color_attributes.active_color = o.data.color_attributes['vc']
                bpy.ops.object.bake(type='DIFFUSE', pass_filter=flt, target='VERTEX_COLORS')
                a = np.empty(len(o.data.vertices) * 4, np.float32)
                o.data.color_attributes['vc'].data.foreach_get('color', a)
                light[np.flatnonzero(LL)] += a.reshape(-1, 4)[inv.ravel(), :3]
            print(f'  {phase} {"map" if lm else "points"}{" paper" if full else ""}: {time.time() - t:.0f} s'); sys.stdout.flush()
    for o, *_ in parts:
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    page = np.nan_to_num(page, nan=0, posinf=0)
    empty = page.sum(2) <= 0
    for _ in range(3):                                  # spread light into the unused gaps so edges stay clean
        if not empty.any():
            break
        acc, w = np.zeros_like(page), np.zeros(page.shape[:2], np.float32)
        for ax, sh in ((0, 1), (0, -1), (1, 1), (1, -1)):
            r = np.roll(page, sh, ax)
            ok = (r.sum(2) > 0).astype(np.float32)
            acc += r * ok[:, :, None]; w += ok
        fill = empty & (w > 0)
        page[fill] = acc[fill] / w[fill][:, None]
        empty = page.sum(2) <= 0
    page = denoise(page)
    G['page'], G['light'], G['S'] = np.maximum(page, 0), light, S
    chamfers(G)
    unblot(G)
    G['sky_info'] = info
    print(f'baked in {time.time() - t0:.0f} s')
    return G


# which big face each chamfer strip and corner of the box template can borrow its light from
_OWN = np.repeat(np.arange(6), 4)                                       # template point -> big face
_LOOP0 = np.concatenate([[0], np.cumsum([len(f) for f in _F])])
_SLOT = np.array([list(_F[i // 4]).index(i) + _LOOP0[i // 4] for i in range(24)])      # template point -> its loop in that face


def chamfers(G):
    """Thin edges half buried in a wall come out black, so let every edge copy the light of the big face beside it."""
    B = G['boxes']
    if not len(B):
        return
    lo, fo = B[:, 0], B[:, 1]
    U, S = G['uv2'], G['S']
    ok = G['lm'][fo[:, None] + np.arange(6)]                             # which big faces have light map space

    def look(loop):
        q = np.clip((U[loop] * S).astype(int), 0, S - 1)
        return G['page'][q[..., 1], q[..., 0]].sum(-1)
    for k in range(6, 26):
        P = _F[k]
        slots = _LOOP0[k] + np.arange(len(P))
        best, val = np.full(len(B), -1), np.full(len(B), -1.)
        if len(P) == 4:                                                  # points pair up across the strip: 0-3 and 1-2 (either winding)
            pts = [(_OWN[a], a) for a in P]
            faces = sorted({o for o, _ in pts})
            pair = {0: 3, 3: 0, 1: 2, 2: 1} if _OWN[P[0]] == _OWN[P[1]] else {0: 1, 1: 0, 2: 3, 3: 2}
            cand = {f: [P[i] if _OWN[P[i]] == f else P[pair[i]] for i in range(4)] for f in faces}
        else:
            cand = {_OWN[a]: [a] * 3 for a in P}
        for f, src in cand.items():
            L = lo[:, None] + _SLOT[src]
            v = np.where(ok[:, f], look(L).mean(1), -1)
            m = v > val
            best[m], val[m] = f, v[m]
        for f, src in cand.items():
            m = (best == f) & ok[:, f]
            U[lo[m][:, None] + slots] = U[lo[m][:, None] + _SLOT[src]]
        m = ~ok[:, list(cand)].any(1)                                    # small boxes: share the brightest corner
        if m.any():
            L = lo[m][:, None] + slots
            c = G['light'][L]
            i = c.sum(-1).argmax(1)
            G['light'][L] = np.maximum(c, c[np.arange(len(c)), i][:, None] * .8)


def unblot(G):
    """Paper and cloth: points hidden behind a post or a frame come out black and smear.  Give them their neighbours' light."""
    f = np.flatnonzero(~G['lm'])
    if not len(f):
        return
    _, first, g = np.unique(G['var'][f], return_index=True, return_inverse=True)
    flat = np.ones(len(first), bool)
    np.logical_and.at(flat, g, np.abs((G['fn'][f] * G['fn'][f[first]][g]).sum(1)) > .995)
    gl = np.full(len(G['cnt']), -1)
    gl[f] = np.where(flat[g], g, -1)
    gl = np.repeat(gl, G['cnt'])
    L = np.flatnonzero(gl >= 0)
    L = L[np.argsort(gl[L], kind='stable')]
    lum = G['light'][L].sum(1)
    for q in np.split(np.arange(len(L)), np.flatnonzero(np.diff(gl[L])) + 1):
        if len(q) < 12:
            continue
        good = lum[q] >= np.percentile(lum[q], 62) * .6
        G['light'][L[q[~good]]] = G['light'][L[q[good]]].mean(0) * .85


def clip_rooms(rooms):
    """Cut away every bit of roof that would poke through the inside of a room."""
    def halves(P, a, c, keep_low):
        out = []
        n = len(P)
        for i in range(n):
            p, q = P[i], P[(i + 1) % n]
            dp, dq = (c - p[a], c - q[a]) if keep_low else (p[a] - c, q[a] - c)
            if dp >= 0:
                out.append(p)
            if (dp > 0 > dq) or (dp < 0 < dq):
                out.append(p + (q - p) * (dp / (dp - dq)))
        return out if len(out) > 2 else None
    cut = 0
    for r in rooms:
        x0, y0, x1, y1 = r.m()
        lo, hi = np.array([x0 + .03, y0 + .03, r.z - .3]), np.array([x1 - .03, y1 - .03, r.z + r.h + .06])
        for p in pieces:
            if p['zone'] != 'roof' or (p['V'].max(0) < lo).any() or (p['V'].min(0) > hi).any():
                continue
            st = np.concatenate([[0], np.cumsum(p['cnt'])[:-1]])
            Q = p['V'][p['idx']]
            a, b = np.minimum.reduceat(Q, st), np.maximum.reduceat(Q, st)
            hit = ((b > lo) & (a < hi)).all(1)
            if not hit.any():
                continue
            cut += int(hit.sum())
            full = np.hstack([Q, p['uv'], p['ln']])
            new, own = [], []
            for f in np.flatnonzero(hit):
                rest = list(full[st[f]:st[f] + p['cnt'][f]])
                for ax in range(3):
                    for low, c in ((True, lo[ax]), (False, hi[ax])):
                        if rest is None:
                            break
                        o = halves(rest, ax, c, low)
                        if o:
                            new.append(np.array(o)); own.append(f)
                        rest = halves(rest, ax, c, not low)
            k = ~hit
            kl = np.repeat(k, p['cnt'])
            n0 = len(p['V'])
            add = np.vstack(new) if new else np.zeros((0, 8))
            p['V'] = np.vstack([p['V'], add[:, :3]])
            p['idx'] = np.concatenate([p['idx'][kl], n0 + np.arange(len(add))]).astype(np.int64)
            p['uv'], p['ln'] = np.vstack([p['uv'][kl], add[:, 3:5]]), np.vstack([p['ln'][kl], add[:, 5:8]])
            p['cnt'] = np.concatenate([p['cnt'][k], [len(q) for q in new]]).astype(int)
            p['fn'], p['lm'] = np.vstack([p['fn'][k], p['fn'][own]]), np.concatenate([p['lm'][k], p['lm'][own]])
            p['isbox'] = False
    pieces[:] = [p for p in pieces if len(p['cnt'])]
    print(f'trimmed {cut} roof faces that reached into rooms')


def lift(G, rooms, knee=.4, power=.62):
    """Open up the shadows indoors, the way a photographer balances a dim room against a bright garden."""
    c = np.add.reduceat(G['V'][G['idx']], G['start']) / G['cnt'][:, None] + G['fn'] * .04
    k = np.zeros(len(c), bool)
    for r in rooms:
        k |= (c[:, 0] > r['x0'] - .02) & (c[:, 0] < r['x1'] + .02) & (c[:, 1] > r['y0'] - .02) & (c[:, 1] < r['y1'] + .02) & (c[:, 2] > r['z'] - .05) & (c[:, 2] < r['z'] + r['h'] + .05)

    def f(a):
        l = np.maximum(a @ np.array([.2126, .7152, .0722], np.float32), 1e-5)
        return a * np.where(l < knee, knee * (l / knee) ** power / l, 1)[..., None]
    q = k[G['face']]
    G['light'][q] = f(G['light'][q])
    U = G['uv2'] * G['S']
    lo, hi = np.minimum.reduceat(U, G['start']), np.maximum.reduceat(U, G['start'])
    m = np.zeros(G['page'].shape[:2], bool)
    for i in np.flatnonzero(k & G['lm']):
        m[max(0, int(lo[i, 1]) - 1):int(hi[i, 1]) + 2, max(0, int(lo[i, 0]) - 1):int(hi[i, 0]) + 2] = True
    G['page'][m] = f(G['page'][m])


def sample_light(G, faces_z, rect):
    """Average baked light on upward faces inside a rectangle (used to set the camera exposure of each room)."""
    F = np.flatnonzero(G['lm'] & (G['fn'][:, 2] > .9))
    st = G['start'][F]
    c = np.add.reduceat(G['V'][G['idx']], G['start'])[F] / G['cnt'][F][:, None]
    x0, y0, x1, y1 = rect
    k = (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > y0) & (c[:, 1] < y1) & (np.abs(c[:, 2] - faces_z) < .12)
    if not k.any():
        return None
    U = np.add.reduceat(G['uv2'], G['start'])[F][k] / G['cnt'][F][k][:, None]
    p = np.clip((U * G['S']).astype(int), 0, G['S'] - 1)
    return float(np.median(G['page'][p[:, 1], p[:, 0]] @ np.array([.2126, .7152, .0722])))


def export(G, name, data):
    """Write <name>.glb, <name>_light.exr and <name>.json into the Godot project."""
    import OpenImageIO as oi
    out = os.path.join(GAME, 'worlds')
    os.makedirs(out, exist_ok=True)
    b = oi.ImageBuf(oi.ImageSpec(G['S'], G['S'], 3, oi.HALF))
    b.set_pixels(oi.ROI(), G['page'][::-1].copy())
    b.specmod().attribute('compression', 'zip')
    b.write(os.path.join(out, f'{name}_light.exr'))
    objs = []
    enc = np.sqrt(np.clip(G['light'] / LMAX, 0, 1))
    for gi, (zone, mv) in enumerate(G['groups']):
        f = np.flatnonzero(G['grp'] == gi)
        o, LL, first, inv = mesh_from(G, f, f'm_{mv}' if mv else f'z_{zone}', G['mats'], blender_mat, origin=movers[mv]['pivot'] if mv else None)
        a = o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
        k = np.flatnonzero(LL)
        a.data.foreach_set('color', np.column_stack([enc[k], G['var'][G['face'][k]]]).astype(np.float32).ravel())
        o.data.color_attributes.active_color = a
        o.data.uv_layers.active = o.data.uv_layers['UVMap']
        objs.append(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    kw = dict(filepath=os.path.join(out, f'{name}.glb'), use_selection=True, export_format='GLB', export_materials='PLACEHOLDER', export_normals=True, export_tangents=False,
              export_animations=False, export_skins=False, export_morph=False, export_yup=True)
    props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
    if 'export_vertex_color' in props:
        kw['export_vertex_color'] = 'ACTIVE'
        if 'export_all_vertex_colors' in props:
            kw['export_all_vertex_colors'] = False
    bpy.ops.export_scene.gltf(**{k: v for k, v in kw.items() if k in props})
    used = {m: mat_info(m) for m in G['mats']}
    parts = {o.name: [m.name.split('.')[0] if not m.name.startswith('scan:') else m.name for m in o.data.materials] for o in objs}
    data.update(parts=parts, materials=used, solids=solids, movers={k: v for k, v in movers.items()})
    json.dump(data, open(os.path.join(out, f'{name}.json'), 'w'))
    tri = int((G['cnt'] - 2).sum())
    print(f'exported {name}: {tri} triangles, {len(objs)} objects, {len(used)} materials, {len(solids)} solids')
    return objs
