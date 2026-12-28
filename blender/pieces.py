"""Small modelling kit: collects faces per material, then turns them into Blender objects and game files."""
import os, json, math, numpy as np, bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); GAME = os.path.join(ROOT, 'game'); TEX = os.path.join(GAME, 'assets', 'tex')
def M(tex=None, size=1., tint=(1, 1, 1), sat=1., rough=1., metal=0., bump=1., **k): return dict(tex=tex, size=size, tint=tint, sat=sat, rough=rough, metal=metal, bump=bump, **k)
MATS = {'grass': M('leafy_grass', 2.2, (.62, 1.12, .33), .30, .95, bump=.8), 'path': M('path', 2.4), 'concrete': M('concrete', 3.), 'pavers': M('pavers', 2.), 'kerb': M('brushed_concrete', 2., (1.25, 1.22, 1.15), .4), 'asphalt': M('asphalt', 3.), 'turf': M('turf', 1.5), 'blue': M('blue', 2.), 'clay': M('clay', 2.5), 'court': M('court', 3.), 'courtgreen': M('courtgreen', 3.), 'rubber': M('rubber', 2.), 'sand': M('coast_sand_01', 2.5, (1.2, 1.15, 1.)), 'bed': M('forest_floor', 2., (.45, .42, .40), .4), 'water': M(None, 1, (.03, .05, .04), water=1), 'green': M('green', 1.5),
    'line': M(None, 1, (.80, .80, .78), rough=.7), 'lineyellow': M(None, 1, (.72, .50, .06), rough=.7), 'lineblue': M(None, 1, (.10, .22, .62), rough=.7),
    'brick_tan': M('brick_tan', 1.8), 'brick_red': M('brick_red', 1.8), 'clapboard': M('clapboard', 1.5), 'shingle': M('shingle', 2.2), 'seam_teal': M('seam_teal', 2.), 'seam_brown': M('seam_brown', 2.), 'seam_white': M('seam_white', 2.), 'render_white': M('render_white', 3.), 'render_grey': M('render_grey', 3.), 'roofing': M('roofing', 6.), 'stone': M('stone_pathway', 2.),
    'deck': M('wood_floor_deck', 2.4, (2.1, 1.95, 1.75), .22), 'glulam': M('fine_grained_wood', 1.6, (2.3, 1.75, 1.15), .35, .75), 'wood': M('fine_grained_wood', 1.2, (1.7, 1.35, 1.0), .30), 'bark': M('japanese_cedar_bark', 1.), 'boulder': M('rock_face', 2.6, (3.1, 3.05, 2.95), .12), 'granite': M('brushed_concrete', 1.6, (1.45, 1.45, 1.45), .2),
    **{n: M(n, 12.) for n in ('tower_brick', 'tower_white', 'tower_glass', 'office', 'house', 'shop')},
    'falls': M(None, 1, (.52, .60, .63), rough=.25), 'hedgecore': M(None, 1, (.012, .028, .008), rough=1.), 'white': M(None, 1, (.82, .82, .80), rough=.55), 'black': M(None, 1, (.018, .018, .02), rough=.45), 'steel': M(None, 1, (.52, .53, .55), rough=.35, metal=.9), 'darkmetal': M(None, 1, (.06, .065, .07), rough=.45, metal=.6), 'greenmetal': M(None, 1, (.03, .10, .06), rough=.5), 'orange': M(None, 1, (.85, .22, .03), rough=.5), 'red': M(None, 1, (.55, .03, .03), rough=.5), 'yellow': M(None, 1, (.85, .55, .05), rough=.5), 'teal': M(None, 1, (.04, .42, .36), rough=.5), 'sky': M(None, 1, (.12, .48, .72), rough=.5), 'royal': M(None, 1, (.03, .09, .42), rough=.5), 'lime': M(None, 1, (.35, .58, .10), rough=.5), 'glass': M(None, 1, (.018, .025, .028), rough=.06, metal=.0, mirror=1), 'lampglass': M(None, 1, (.9, .88, .8), rough=.3, glow=.6), 'net': M(None, 1, (.75, .75, .75), net=1), 'mesh': M(None, 1, (.08, .09, .09), net=1), 'meshgreen': M(None, 1, (.02, .09, .05), net=.6), 'purple': M(None, 1, (.22, .06, .30), rough=.5), 'pink': M(None, 1, (.72, .16, .30), rough=.5), 'cream': M(None, 1, (.72, .66, .50), rough=.6), 'brown': M(None, 1, (.10, .05, .03), rough=.7), 'skybox': M(None, 1, (.35, .5, .6)), 'hill': M(None, 1, (.14, .20, .22), rough=1.), 'tyre': M(None, 1, (.012, .012, .013), rough=.8), **{f'car{i}': M(None, 1, c, rough=.22, metal=.25, mirror=.6) for i, c in enumerate(((.62, .63, .64), (.03, .03, .035), (.30, .31, .33), (.03, .07, .20), (.40, .02, .02), (.78, .78, .76)))}, 'skin': M(None, 1, (.45, .27, .18), rough=.55),
    'clear': M(None, 1, (.60, .72, .72), rough=.05, clear=1), 'poolwater': M(None, 1, (.05, .30, .38), water=2), 'pooltile': M('pooltile', 2., rough=.5), 'poolrim': M(None, 1, (.10, .24, .42), rough=.5), 'floortile': M('floortile', 3., rough=.6), 'gymfloor': M('gymfloor', 2.), 'floorwood': M('wood_floor_deck', 2.4, (2.3, 1.80, 1.22), .12, .6), 'spruce': M('wood_floor_deck', 2., (3.2, 2.60, 1.85), .10, .75, bump=.5), 'lanemark': M(None, 1, (.02, .03, .06), rough=.5), 'lamp': M(None, 1, (1., .96, .88), rough=.4, glow=2.2), 'fire': M(None, 1, (1., .32, .04), rough=.5, glow=3.), 'screen': M(None, 1, (.15, .55, .75), rough=.3, glow=.8), 'mirror': M(None, 1, (.75, .78, .80), rough=.04, metal=1., mirror=1)}
Q = {}
INDOOR = [False]
SOLID = [True]
XF = []            # stack of (turn, x, y, z): lets a building be modelled square and then put in place
class placed:
    def __init__(s, turn=0., x=0., y=0., z=0., k=1.): s.t = (turn, x, y, z, k)
    def __enter__(s): XF.append(s.t)
    def __exit__(s, *a): XF.pop()
class loose:
    """Things the walker passes through."""
    def __enter__(s): s.o = SOLID[0]; SOLID[0] = False
    def __exit__(s, *a): SOLID[0] = s.o
class indoor:
    """Things inside a building: kept as separate objects so the sun leaves them alone."""
    def __enter__(s): INDOOR[0] = True
    def __exit__(s, *a): INDOOR[0] = False
def move(V):
    V = np.asarray(V, float).reshape(-1, 3).copy()
    for a, x, y, z, k in reversed(XF): c, s = math.cos(a), math.sin(a); V = np.column_stack([(V[:, 0] * c - V[:, 1] * s) * k + x, (V[:, 0] * s + V[:, 1] * c) * k + y, V[:, 2] * k + z])
    return V
def add(mat, V, F, uv=None, col=None, smooth=False, solid=None):
    """V points, F faces (lists of indices); uv per face corner; col = 4 numbers per point (open, woodland, -, -)."""
    if not isinstance(F, np.ndarray) and len(F) > 1:              # a face and its reverse need their own points, or Blender drops one
        seen = set(); V = np.asarray(V, float).reshape(-1, 3); n = len(V); G2 = []; twin = False
        for f in F:
            k = frozenset(f)
            if k in seen: G2.append(tuple(i + n for i in f)); twin = True
            else: seen.add(k); G2.append(tuple(f))
        if twin: V = np.concatenate([V, V]); F = G2; col = None if col is None else np.concatenate([col, col])
    Q.setdefault((mat, SOLID[0] if solid is None else solid, INDOOR[0]), []).append((move(V), F, uv, col, smooth))
def box(a, b, mat, rot=0., about=None, **k):
    (x0, y0, z0), (x1, y1, z1) = a, b; V = np.array([(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], float)
    if rot: c = np.array(about if about is not None else ((x0 + x1) / 2, (y0 + y1) / 2)); s, q = math.sin(rot), math.cos(rot); d = V[:, :2] - c; V[:, :2] = c + np.column_stack([d[:, 0] * q - d[:, 1] * s, d[:, 0] * s + d[:, 1] * q])
    add(mat, V, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], **k)
def beam(p, q, w, h, mat, **k):
    p, q = Vector(p), Vector(q); d = (q - p).normalized(); s = d.cross(Vector((0, 0, 1))); s = s.normalized() if s.length > 1e-4 else Vector((1, 0, 0)); u = s.cross(d).normalized(); V = [tuple(c + s * a * w / 2 + u * b * h / 2) for c in (p, q) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; add(mat, V, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], **k)
def tube(P, r, mat, n=8, cap=True, **k):
    P = [Vector(p) for p in P]; R = r if hasattr(r, '__len__') else [r] * len(P); V, F = [], []; ref = Vector((.13, .97, .2))
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); a = d.cross(ref).normalized(); b = d.cross(a); V += [tuple(p + (a * math.cos(2 * math.pi * j / n) + b * math.sin(2 * math.pi * j / n)) * R[i]) for j in range(n)]
    for i in range(len(P) - 1): F += [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for j in range(n)]
    if cap: F += [tuple(range(n)), tuple(range(len(V) - 1, len(V) - n - 1, -1))]
    add(mat, V, F, smooth=True, **k)
def lathe(prof, at, mat, n=16, **k):
    V = [(at[0] + r * math.cos(2 * math.pi * j / n), at[1] + r * math.sin(2 * math.pi * j / n), at[2] + z) for r, z in prof for j in range(n)]; add(mat, V, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(prof) - 1) for j in range(n)], smooth=True, **k)
def ccw(p): return list(p) if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, list(p[1:]) + [p[0]])) > 0 else list(p)[::-1]
def flat(p, z, mat, **k):
    p = ccw(p); T = tessellate_polygon([[Vector((x, y, 0)) for x, y in p]]); zz = z if callable(z) else lambda x, y: z; V = [(x, y, zz(x, y)) for x, y in p]; F = []
    for a, b, c in T: s = (p[b][0] - p[a][0]) * (p[c][1] - p[a][1]) - (p[b][1] - p[a][1]) * (p[c][0] - p[a][0]); F.append((a, b, c) if s > 0 else (a, c, b))
    add(mat, V, F, **k)
def walls(p, z0, z1, mat, bay=None, size=12., out=True, **k):
    """Upright walls round a plan; with `bay`, windows are fitted to whole bays."""
    p = ccw(p); p = p if out else p[::-1]
    for a, b in zip(p, p[1:] + p[:1]):
        l = math.dist(a, b)
        if l < .05: continue
        ta = z0 if not callable(z0) else None; za, zb = (z1(*a), z1(*b)) if callable(z1) else (z1, z1); V = [(*a, z0), (*b, z0), (*b, zb), (*a, za)]; uv = None
        if bay: n = max(1, round(l / bay)); uv = [(0, 0), (n / 4, 0), (n / 4, (zb - z0) / size), (0, (za - z0) / size)]
        add(mat, V, [(0, 1, 2, 3)], uv=uv, **k)
def plate(pts, mat, two=False, uv=None, **k): add(mat, pts, [tuple(range(len(pts)))] + ([tuple(range(len(pts)))[::-1]] if two else []), uv=uv, **k)

def words(s, at, along, h, mat, up=(0, 0, 1), depth=.03):
    """Raised lettering: `at` is the middle of the baseline."""
    c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.size = h / .7; c.extrude = depth; c.align_x = 'CENTER'; c.resolution_u = 2; o = bpy.data.objects.new('t', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); a, u = Vector(along).normalized(), Vector(up).normalized(); n = a.cross(u); add(mat, [tuple(Vector(at) + a * v.co.x + u * v.co.y + n * (v.co.z + depth)) for v in me.vertices], [tuple(p.vertices) for p in me.polygons], solid=False); bpy.data.objects.remove(o)
def surface(p, z, mat, step=2., under=None, thick=.25, **k):
    """Curved roof over a plan: z is a function of (x, y)."""
    from mathutils.geometry import delaunay_2d_cdt
    import ground as G
    p = ccw(p); q = G.subdivide(p, step); a = np.array(p); gx, gy = np.meshgrid(np.arange(a[:, 0].min() + step / 2, a[:, 0].max(), step), np.arange(a[:, 1].min() + step / 2, a[:, 1].max(), step)); g = np.column_stack([gx.ravel(), gy.ravel()]); g = g[G.within(g, a) & (G.seg_dist(g, p) > step * .3)]; V = [Vector(v) for v in q] + [Vector(v) for v in g]
    v, _, f, *_ = delaunay_2d_cdt(V, [(i, (i + 1) % len(q)) for i in range(len(q))], [], 0, .001, False); W = np.array([tuple(u) for u in v]); T = np.array(list(f)); T = T[G.within(W[T].mean(1), a)]; u, w = W[T[:, 1]] - W[T[:, 0]], W[T[:, 2]] - W[T[:, 0]]; s = u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0] < 0; T[s] = T[s][:, ::-1]; Z = np.array([z(x, y) for x, y in W])
    add(mat, np.column_stack([W, Z]), T, smooth=True, **k); add(under or mat, np.column_stack([W, Z - thick]), T[:, ::-1], smooth=True, **k)
    for b, c in zip(q, q[1:] + q[:1]): add(under or mat, [(*b, z(*b) - thick), (*c, z(*c) - thick), (*c, z(*c)), (*b, z(*b))], [(0, 1, 2, 3)], **k)
def bmat(name):
    m = bpy.data.materials.get(name)
    if m: return m
    d = MATS[name]; m = bpy.data.materials.new(name); m.use_nodes = True; T = m.node_tree; N, L = T.nodes.new, T.links.new; b = T.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = d['rough'] * .9; b.inputs['Metallic'].default_value = d['metal']; b.inputs['Base Color'].default_value = (*d['tint'], 1); m.diffuse_color = (*[min(1, c) for c in d['tint']], 1)
    if d.get('water'): b.inputs['Roughness'].default_value = .03; b.inputs['Base Color'].default_value = (.012, .022, .016, 1); n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.4; n.inputs['Detail'].default_value = 5; u = N('ShaderNodeBump'); u.inputs['Strength'].default_value = .06; co = N('ShaderNodeTexCoord'); L(co.outputs['Object'], n.inputs[0]); L(n.outputs[0], u.inputs['Height']); L(u.outputs[0], b.inputs['Normal'])
    if d.get('clear'): b.inputs['Alpha'].default_value = .16; m.surface_render_method = 'BLENDED'
    if d.get('water') == 2: b.inputs['Base Color'].default_value = (.05, .32, .40, 1); b.inputs['Alpha'].default_value = .42; m.surface_render_method = 'BLENDED'
    if d.get('net'):
        co, mp, w = N('ShaderNodeUVMap'), N('ShaderNodeVectorMath'), N('ShaderNodeTexChecker'); b.inputs['Alpha'].default_value = .22 if d['net'] == 1 else .55
    if d['tex']:
        t = N('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, d['tex'] + '_diff.jpg'), check_existing=True); h, x = N('ShaderNodeHueSaturation'), N('ShaderNodeMix'); h.inputs['Saturation'].default_value = d['sat']; x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; x.clamp_result = False; L(t.outputs[0], h.inputs['Color']); L(h.outputs[0], x.inputs[6]); x.inputs[7].default_value = (*d['tint'], 1); L(x.outputs[2], b.inputs['Base Color']); p = os.path.join(TEX, d['tex'] + '_nor.jpg')
        if os.path.exists(p): t = N('ShaderNodeTexImage'); t.image = bpy.data.images.load(p, check_existing=True); t.image.colorspace_settings.name = 'Non-Color'; n = N('ShaderNodeNormalMap'); n.inputs[0].default_value = d['bump'] * .8; L(t.outputs[0], n.inputs[1]); L(n.outputs[0], b.inputs['Normal'])
        p = os.path.join(TEX, d['tex'] + '_arm.jpg')
        if os.path.exists(p): t = N('ShaderNodeTexImage'); t.image = bpy.data.images.load(p, check_existing=True); t.image.colorspace_settings.name = 'Non-Color'; s = N('ShaderNodeSeparateColor'); L(t.outputs[0], s.inputs[0]); L(s.outputs[1], b.inputs['Roughness'])
    if d.get('glow'): b.inputs['Emission Color'].default_value = (*d['tint'], 1); b.inputs['Emission Strength'].default_value = d['glow']
    return m

def finish(chunk=80.):
    """Makes one object per 80 m square; solid ones stop the walker.  Returns {object: [materials]}."""
    parts = {}; tris = 0
    for solid, inside in ((True, False), (False, False), (True, True), (False, True)):
        bins = {}
        for (mat, s, i), L in Q.items():
            if s != solid or i != inside: continue
            for V, F, uv, col, sm in L:
                if not len(F): continue
                FA = F if isinstance(F, np.ndarray) else None; big = len(F) > 4000
                if big:
                    T = np.asarray(F); c = V[T].mean(1); key = np.floor(c[:, :2] / chunk).astype(int)
                    for k in np.unique(key, axis=0): sel = T[(key == k).all(1)]; u, inv = np.unique(sel, return_inverse=True); bins.setdefault(tuple(k), []).append((mat, V[u], inv.reshape(sel.shape), None, None if col is None else np.asarray(col)[u], sm))
                else: c = V.mean(0); bins.setdefault((int(c[0] // chunk), int(c[1] // chunk)), []).append((mat, V, F, uv, col, sm))
        for k, L in bins.items():
            names = sorted({q[0] for q in L}); VV, C, idx, cnt, mi, UV, SM = [], [], [], [], [], [], []; base = 0
            for mat, V, F, uv, col, sm in L:
                size = MATS[mat]['size']; VV.append(V); C.append(np.column_stack([np.ones(len(V)), np.zeros((len(V), 2)), np.ones(len(V))]) if col is None else np.asarray(col, float))
                if isinstance(F, np.ndarray) and F.ndim == 2: a = F.ravel(); n = np.full(len(F), F.shape[1])
                else: a = np.concatenate([np.asarray(f, int) for f in F]); n = np.array([len(f) for f in F])
                st = np.concatenate([[0], np.cumsum(n)[:-1]]); p0, p1, p2 = V[a[st]], V[a[st + 1]], V[a[st + 2]]; nn = np.cross(p1 - p0, p2 - p0); nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9); fi = np.repeat(np.arange(len(n)), n)
                if uv is not None: u = np.tile(np.asarray(uv, float), (len(n), 1)) if len(uv) == n[0] and len(a) != len(uv) else np.asarray(uv, float)
                else:                                   # lay the picture on by the way the face points, true to size
                    P = V[a]; q = nn[fi]; up = np.abs(q[:, 2]) > .80; hx = np.column_stack([-q[:, 1], q[:, 0]]); hx /= np.maximum(np.linalg.norm(hx, axis=1, keepdims=True), 1e-9); vs = np.sqrt(np.maximum(1e-4, 1 - q[:, 2] ** 2)); u = np.where(up[:, None], P[:, :2], np.column_stack([(P[:, :2] * hx).sum(1), P[:, 2] / np.maximum(vs, .35)])) / size
                idx.append(a + base); cnt.append(n); mi.append(np.full(len(n), names.index(mat))); UV.append(u); SM.append(np.full(len(n), sm)); base += len(V)
            VV, C, idx, cnt, mi, UV, SM = (np.concatenate(q) for q in (VV, C, idx, cnt, mi, UV, SM)); n = f"{'s' if solid else 'd'}_{k[0]}_{k[1]}".replace('-', 'm') + ('_in' if inside else ''); me = bpy.data.meshes.new(n); me.vertices.add(len(VV)); me.vertices.foreach_set('co', VV.astype(np.float32).ravel()); me.loops.add(len(idx)); me.loops.foreach_set('vertex_index', idx.astype(np.int32)); me.polygons.add(len(cnt)); me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(cnt)[:-1]]).astype(np.int32)); me.polygons.foreach_set('material_index', mi.astype(np.int32)); me.polygons.foreach_set('use_smooth', SM.astype(bool))
            me.uv_layers.new(name='UVMap').data.foreach_set('uv', UV.astype(np.float32).ravel()); me.attributes.new('Col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', C.astype(np.float32).ravel()); me.color_attributes.active_color = me.color_attributes['Col']
            for m in names: me.materials.append(bmat(m))
            me.update(calc_edges=True); me.validate(clean_customdata=False); o = bpy.data.objects.new(n, me); parts[n] = names; tris += int((cnt - 2).sum()); COLL.objects.link(o)
    print('pieces:', len(parts), 'triangles:', tris); return parts
COLL = None
def start():
    global COLL
    bpy.ops.wm.read_factory_settings(use_empty=True); COLL = bpy.data.collections.new('Park'); bpy.context.scene.collection.children.link(COLL); Q.clear()
