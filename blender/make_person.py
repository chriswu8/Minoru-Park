"""The walking visitor: clothes modelled as smooth shells, a skeleton, and idle / walk / run cycles.
   blender -b -P make_person.py      -> game/assets/person.glb and person.blend"""
import bpy, math, os, sys, numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(os.path.dirname(HERE), 'game', 'assets'); PI = math.pi
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.fps = 30
A = math.radians(20)                                             # arms rest at this angle from the body
SH, EL = np.array([.185, -.005, 1.425]), .285; d_ = np.array([math.sin(A), 0, -math.cos(A)]); ELB = SH + d_ * EL; WR = ELB + d_ * .255; TIP = WR + d_ * .17
J = dict(hips=((0, 0, .96), (0, 0, 1.09), None), spine=((0, 0, 1.09), (0, .0, 1.27), 'hips'), chest=((0, 0, 1.27), (0, -.01, 1.48), 'spine'), neck=((0, -.01, 1.48), (0, .015, 1.565), 'chest'), head=((0, .015, 1.565), (0, .02, 1.76), 'neck'))
for s, n in ((1, 'R'), (-1, 'L')):
    m = lambda p: (p[0] * s, p[1], p[2]); J |= {'arm' + n: (m(SH), m(ELB), 'chest'), 'fore' + n: (m(ELB), m(WR), 'arm' + n), 'hand' + n: (m(WR), m(TIP), 'fore' + n), 'thigh' + n: ((.092 * s, 0, .93), (.098 * s, .012, .505), 'hips'), 'shin' + n: ((.098 * s, .012, .505), (.10 * s, -.015, .095), 'thigh' + n), 'foot' + n: ((.10 * s, -.015, .095), (.108 * s, .15, .03), 'shin' + n)}

# ------------------------------------------------------------------ shells
def loft(rings, n=28):
    """rings: centre, half width across, half depth, direction the tube runs, optional squareness."""
    V, F = [], []
    for c, a, b, d, *q in rings:
        d = Vector(d).normalized(); x = Vector((1, 0, 0)); x = (x - d * x.dot(d)).normalized(); y = d.cross(x); e = q[0] if q else 1.
        for k in range(n): t = 2 * PI * k / n; u, v = math.cos(t), math.sin(t); u, v = math.copysign(abs(u) ** e, u), math.copysign(abs(v) ** e, v); V.append(Vector(c) + x * u * a + y * v * b)
    m = len(rings)
    for i in range(m - 1): F += [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for k in range(n)]
    F += [tuple(range(n))[::-1], tuple(range((m - 1) * n, m * n))]; return V, F
def ball(c, r, n=20, m=12):
    r = np.broadcast_to(r, 3); V = [(c[0] + r[0] * math.sin(PI * i / m) * math.cos(2 * PI * k / n), c[1] + r[1] * math.sin(PI * i / m) * math.sin(2 * PI * k / n), c[2] + r[2] * math.cos(PI * i / m)) for i in range(m + 1) for k in range(n)]; return V, [(i * n + k, (i + 1) * n + k, (i + 1) * n + (k + 1) % n, i * n + (k + 1) % n) for i in range(m) for k in range(n)]
def shell(name, parts, voxel, smooth, tris, folds=None):
    """Melts several closed shapes into one skin, smooths it, adds folds and trims the triangle count."""
    V, F = [], []
    for v, f in parts: b = len(V); V += [tuple(q) for q in v]; F += [tuple(i + b for i in g) for g in f]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); bpy.context.view_layer.objects.active = o
    m = o.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = voxel; m.use_smooth_shade = True; m = o.modifiers.new('s', 'SMOOTH'); m.iterations = smooth; m.factor = .5; apply(o)
    if folds:
        me = o.data; v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); n = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('normal', n); n = n.reshape(-1, 3); v += n * folds(v)[:, None]; me.vertices.foreach_set('co', v.ravel()); me.update()
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if n > tris: m = o.modifiers.new('d', 'DECIMATE'); m.ratio = tris / n; apply(o)
    for p in o.data.polygons: p.use_smooth = True
    return o
def apply(o):
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me
UP = (0, 0, 1)
def limb(P, R, extra=1): return loft([(p, r[0], r[1], Vector(P[min(i + 1, len(P) - 1)]) - Vector(P[max(i - 1, 0)])) for i, (p, r) in enumerate(zip(P, R))])
def jacket_folds(v):
    x, y, z = v.T; arm = np.clip((np.abs(x) - .22) * 12, 0, 1); al = np.abs(x) * d_[0] - z * d_[2] * -1; s = np.sin(z * 95 + np.sin(x * 21) * 2.2 + y * 25) * .5 + np.sin(z * 53 - x * 31 + y * 40) * .5; e = np.exp(-(((np.abs(x) - ELB[0]) ** 2 + (z - ELB[2]) ** 2) / .007)); return .0022 * s * (1 - arm * .3) + .0045 * e * np.sin((np.abs(x) * .5 - z) * 160) + .0035 * np.exp(-((z - 1.02) / .05) ** 2) * np.sin(z * 170 + x * 9)
def jean_folds(v):
    x, y, z = v.T; k = np.exp(-((z - .50) / .07) ** 2); a = np.exp(-((z - .13) / .07) ** 2); h = np.exp(-((z - .88) / .06) ** 2); return .0045 * k * np.sin(z * 150 + y * 38) + .0065 * a * np.sin(z * 175 + y * 22 + np.sign(x)) + .0035 * h * np.sin(z * 90 + np.abs(x) * 95) + .0012 * np.sin(z * 60 + x * 80 + y * 50)
arm = lambda s, k=1.: limb([tuple(np.array([s, 1, 1]) * p) for p in (SH + [-.05, 0, -.016], SH + d_ * .05, SH + d_ * .15, ELB, ELB + d_ * .12, WR - d_ * .01)], [(.056, .066), (.058, .068), (.060, .063), (.053, .056), (.049, .051), (.041, .043)])
jacket = shell('jacket', [loft([((0, 0, .905), .212, .158, UP), ((0, .0, .96), .208, .154, UP), ((0, 0, 1.05), .184, .137, UP), ((0, 0, 1.17), .172, .122, UP), ((0, -.003, 1.29), .192, .128, UP), ((0, -.008, 1.39), .197, .118, UP), ((0, -.012, 1.455), .150, .093, UP), ((0, -.008, 1.50), .083, .078, UP), ((0, .0, 1.535), .071, .074, UP)]), arm(1), arm(-1), loft([((0, -.095, 1.36), .085, .028, UP), ((0, -.115, 1.42), .115, .048, UP), ((0, -.095, 1.48), .112, .060, UP), ((0, -.055, 1.53), .088, .058, UP), ((0, -.045, 1.55), .06, .04, UP)])], .0085, 5, 7000, jacket_folds)
leg = lambda s: loft([((s * .078, -.005, .95), .080, .108, UP), ((s * .088, -.005, .87), .090, .110, UP), ((s * .096, .0, .76), .086, .098, UP), ((s * .098, .010, .62), .070, .080, UP), ((s * .098, .014, .50), .062, .070, UP), ((s * .100, -.004, .36), .060, .069, UP), ((s * .102, -.014, .22), .055, .063, UP), ((s * .102, -.010, .085), .056, .068, UP)])
jeans = shell('jeans', [leg(1), leg(-1), loft([((0, -.003, .88), .165, .120, UP), ((0, 0, .93), .152, .108, UP), ((0, 0, .985), .125, .090, UP)])], .0085, 4, 4200, jean_folds)
F_ = (0, 1, 0); shoe = lambda s: [loft([((s * .103, -.082, .045), .026, .028, F_), ((s * .103, -.055, .052), .038, .046, F_), ((s * .103, .0, .056), .041, .048, F_), ((s * .107, .06, .046), .046, .037, F_), ((s * .111, .12, .038), .047, .029, F_), ((s * .110, .165, .034), .038, .024, F_), ((s * .108, .190, .032), .022, .016, F_)]), loft([((s * .102, -.022, .05), .040, .050, UP), ((s * .102, -.024, .115), .037, .046, UP)])]
shoes = shell('shoes', shoe(1) + shoe(-1), .006, 3, 1500)
sole = shell('soles', [loft([((s * .103, -.090, .014), .024, .015, F_), ((s * .103, -.05, .014), .040, .015, F_), ((s * .104, .02, .014), .040, .014, F_), ((s * .111, .11, .014), .050, .014, F_), ((s * .110, .17, .016), .040, .014, F_), ((s * .108, .200, .02), .020, .011, F_)]) for s in (1, -1)], .006, 2, 700)
def hand(s):
    q = lambda p: tuple(np.array([s, 1, 1]) * p); P = [limb([q(WR - d_ * .03), q(WR + d_ * .02), q(WR + d_ * .065), q(WR + d_ * .09)], [(.024, .027), (.021, .034), (.017, .040), (.013, .036)])]
    for i, y in enumerate((-.027, -.009, .010, .028)): l = (.072, .082, .078, .062)[i]; b = WR + d_ * .080 + [0, y, 0]; P.append(limb([q(b), q(b + d_ * l * .5 + [-.004, 0, 0]), q(b + d_ * l + [-.018, 0, 0])], [(.0088, .0088), (.008, .008), (.006, .006)]))
    b = WR + d_ * .02 + [0, .026, 0]; P.append(limb([q(b), q(b + d_ * .035 + [-.004, .024, 0]), q(b + d_ * .068 + [-.012, .028, 0])], [(.012, .012), (.010, .010), (.007, .007)])); return P
H = np.array([0, .02, 1.655])
skin = shell('skin', hand(1) + hand(-1), .0042, 3, 1800)
face = shell('face', [ball(H + [0, -.008, .018], (.077, .094, .098)), ball(H + [0, .032, -.052], (.054, .058, .062)), ball(H + [0, .056, -.090], (.026, .024, .018)), loft([(H + [0, .088, .012], .008, .006, UP), (H + [0, .098, -.012], .011, .010, UP), (H + [0, .100, -.026], .015, .012, UP), (H + [0, .092, -.036], .012, .008, UP)]), ball(H + [0, .080, -.056], (.024, .013, .0065)), ball(H + [0, .078, -.067], (.021, .013, .0075)), ball(H + [.079, -.008, -.008], (.010, .020, .032)), ball(H + [-.079, -.008, -.008], (.010, .020, .032)), loft([((0, -.004, 1.47), .058, .060, UP), ((0, .004, 1.53), .053, .056, UP), ((0, .008, 1.585), .054, .060, UP)])], .0048, 4, 3000)
hair = shell('hair', [ball(H + [0, -.016, .012], (.087, .101, .097)), ball(H + [0, -.058, -.035], (.066, .050, .050))], .006, 3, 900, lambda v: .003 * np.sin(v[:, 0] * 240) * np.sin(v[:, 2] * 60))
def clip_front(o, f):
    import bmesh; b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.delete(b, geom=[v for v in b.verts if f(v.co)], context='VERTS'); b.to_mesh(o.data); b.free()
clip_front(hair, lambda c: c.y > H[1] + .035 or (c.z < H[2] - .02 and c.y > H[1] - .012))
def cut(o, z):
    import bmesh; b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1), clear_inner=True); b.to_mesh(o.data); b.free()
cap = shell('cap', [ball(H + [0, -.010, .040], (.093, .109, .092))], .0045, 2, 1400); cut(cap, H[2] + .030)
def solid(name, V, F): me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F); o = bpy.data.objects.new(name, me); S.collection.objects.link(o); [setattr(p, 'use_smooth', True) for p in me.polygons]; return o
br = []; n = 14
for z in (0, -.004):
    for r in range(4):
        for k in range(n): t = -1.15 + 2.3 * k / (n - 1); u = r / 3; br.append((math.sin(t) * (.086 + .004 * u) * (1 - .06 * u), H[1] - .010 + math.cos(t) * (.098 + .072 * u) , H[2] + .042 + z - .016 * u - .012 * u * math.sin(t) ** 2))
brim = solid('brim', br, [(r * n + k, r * n + k + 1, (r + 1) * n + k + 1, (r + 1) * n + k) for r in range(3) for k in range(n - 1)] + [((4 + r) * n + k, (5 + r) * n + k, (5 + r) * n + k + 1, (4 + r) * n + k + 1) for r in range(3) for k in range(n - 1)])
gl = [];  gf = []
for s in (-1, 1):
    b = len(gl); c = H + [s * .036, .083, .010]; gl += [c]; gl += [c + [math.cos(t) * .029, -.020 * (abs(math.cos(t) * .029 + s * .036) / .07) ** 2 * 1.0, math.sin(t) * .021] for t in np.linspace(0, 2 * PI, 17)[:-1]]; gf += [(b, b + 1 + k, b + 1 + (k + 1) % 16) for k in range(16)] + [(b, b + 1 + (k + 1) % 16, b + 1 + k) for k in range(0)]
glasses = solid('glasses', gl, gf)
frame = shell('frame', [limb([tuple(H + [s * .066, .066, .014]), tuple(H + [s * .083, .03, .012]), tuple(H + [s * .085, -.012, .006])], [(.0035, .0035)] * 3) for s in (1, -1)] + [limb([tuple(H + [-.012, .094, .014]), tuple(H + [.012, .094, .014])], [(.003, .003)] * 2)], .0022, 1, 300)
pack = shell('pack', [loft([((0, -.175, 1.03), .115, .048, UP, .7), ((0, -.190, 1.07), .135, .068, UP, .7), ((0, -.192, 1.20), .138, .072, UP, .7), ((0, -.180, 1.33), .130, .064, UP, .7), ((0, -.165, 1.40), .100, .045, UP, .7), ((0, -.160, 1.42), .06, .02, UP, .7)]), loft([((0, -.255, 1.07), .095, .020, UP, .7), ((0, -.262, 1.12), .105, .028, UP, .7), ((0, -.255, 1.20), .100, .020, UP, .7)])], .0075, 4, 1500)
straps = shell('straps', [limb([(s * .085, -.13, 1.40), (s * .098, -.07, 1.478), (s * .102, .01, 1.478), (s * .108, .085, 1.41), (s * .112, .128, 1.31), (s * .128, .122, 1.20), (s * .165, .06, 1.10), (s * .165, -.06, 1.07), (s * .11, -.14, 1.07)], [(.021, .0065)] * 9) for s in (1, -1)], .0045, 2, 1300)
zipper = shell('zip', [limb([(0, .158, .925), (0, .137, 1.05), (0, .129, 1.2), (0, .126, 1.32), (0, .107, 1.40), (0, .093, 1.445)], [(.004, .004)] * 6)], .0025, 1, 260)
MATS = dict(jacket=(.018, .115, .125), jeans=(.035, .055, .105), shoes=(.36, .36, .35), soles=(.70, .70, .68), skin=(.44, .255, .17), face=(.44, .255, .17), hair=(.030, .018, .012), cap=(.05, .05, .055), brim=(.05, .05, .055), glasses=(.008, .008, .01), frame=(.01, .01, .012), pack=(.42, .16, .035), straps=(.03, .03, .032), zip=(.02, .02, .02))
OBJ = [o for o in S.objects]
for o in OBJ:
    m = bpy.data.materials.new(o.name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*MATS[o.name], 1); b.inputs['Roughness'].default_value = dict(glasses=.06, skin=.5, face=.5, hair=.55, soles=.7, frame=.3).get(o.name, .82); m.diffuse_color = (*MATS[o.name], 1)
    if o.name in ('skin', 'face'): b.inputs['Subsurface Weight'].default_value = .12; b.inputs['Subsurface Radius'].default_value = (.02, .008, .004)
    if o.name in ('jacket', 'jeans', 'pack', 'cap'): T = m.node_tree; n = T.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 420; u = T.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .18; u.inputs['Distance'].default_value = .002; c = T.nodes.new('ShaderNodeUVMap'); T.links.new(n.outputs[0], u.inputs['Height']); T.links.new(u.outputs[0], b.inputs['Normal'])
    o.data.materials.clear(); o.data.materials.append(m); uv = o.data.uv_layers.new(name='UVMap'); v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); i = np.empty(len(o.data.loops), int); o.data.loops.foreach_get('vertex_index', i); uv.data.foreach_set('uv', np.column_stack([np.arctan2(v[i, 0], v[i, 1]) * .16 * 3, v[i, 2] * 3]).ravel())

# ------------------------------------------------------------------ skeleton and weights
arm_d = bpy.data.armatures.new('Rig'); rig = bpy.data.objects.new('Rig', arm_d); S.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
for n, (a, b, p) in J.items():
    e = arm_d.edit_bones.new(n); e.head, e.tail = a, b
    if p: e.parent = arm_d.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT'); NAMES = list(J)
RIGID = dict(face=None, hair='head', cap='head', brim='head', glasses='head', frame='head', pack='chest', straps=None, zip=None)
def weights(o):
    v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); W = np.zeros((len(v), len(NAMES)))
    if RIGID.get(o.name): W[:, NAMES.index(RIGID[o.name])] = 1; return W
    for j, n in enumerate(NAMES):
        a, b = np.array(J[n][0]), np.array(J[n][1]); t = np.clip(((v - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1); d = np.linalg.norm(v - a - t[:, None] * (b - a), axis=1); W[:, j] = 1 / (d + .012) ** (4 if o.name == 'jacket' else 7 if o.name != 'skin' else 9)
        s = 1 if n[-1] == 'R' else -1 if n[-1] == 'L' else 0
        if s: W[:, j] *= np.clip(.5 + v[:, 0] * s / .03, 0, 1)
        leg = n[:4] in ('thig', 'shin', 'foot'); ar = n[:3] in ('arm', 'for', 'han')
        if o.name in ('jacket', 'zip', 'straps') and (leg and n[:4] != 'thig' or n in ('head',)): W[:, j] = 0
        if o.name == 'jacket' and leg: W[:, j] *= np.clip((.98 - v[:, 2]) / .12, 0, .30)
        if o.name in ('jeans', 'shoes', 'soles') and not leg and n not in ('hips', 'spine'): W[:, j] = 0
        if o.name in ('shoes', 'soles'): W[:, j] = W[:, j] if n[:4] == 'foot' else 0
        if o.name == 'skin' and n[:4] != 'hand' and n[:4] != 'fore': W[:, j] = 0
        if o.name == 'face' and n not in ('head', 'neck', 'chest'): W[:, j] = 0
        if o.name == 'straps' and ar or o.name == 'zip' and ar: W[:, j] = 0
        if o.name == 'jacket' and ar: W[:, j] *= np.clip((np.abs(v[:, 0]) - .105) / .10, 0, 1)
    if o.name == 'face': h = np.clip((v[:, 2] - 1.55) / .04, 0, 1); W = W / W.sum(1, keepdims=True); W = W * (1 - h[:, None]); W[:, NAMES.index('head')] += h
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9); W[W < .03] = 0; k = np.argsort(-W, 1)[:, 4:]; np.put_along_axis(W, k, 0, 1); return W / np.maximum(W.sum(1, keepdims=True), 1e-9)
for o in OBJ:
    W = weights(o)
    for j, n in enumerate(NAMES):
        i = np.nonzero(W[:, j] > 0)[0]
        if len(i):
            g = o.vertex_groups.new(name=n)
            for q in i: g.add([int(q)], float(W[q, j]), 'REPLACE')
for o in bpy.context.selected_objects: o.select_set(False)
for o in OBJ: o.select_set(True)
bpy.context.view_layer.objects.active = OBJ[0]; bpy.ops.object.join(); body = bpy.context.view_layer.objects.active; body.name = body.data.name = 'Body'; body.parent = rig; m = body.modifiers.new('Rig', 'ARMATURE'); m.object = rig

# ------------------------------------------------------------------ movement
def curve(K, p): return _hermite(K, p % 1)
def _hermite(K, p):
    x = np.array([k for k, _ in K]); y = np.array([v for _, v in K], float); i = min(np.searchsorted(x, p, 'right') - 1, len(x) - 2); n = len(x) - 1; m = lambda j: ((y[(j % n) + 1] - y[(j - 1) % n]) / ((x[(j % n) + 1] - x[j % n]) + (x[(j - 1) % n + 1] - x[(j - 1) % n]))); h = x[i + 1] - x[i]; t = (p - x[i]) / h; return (2 * t ** 3 - 3 * t ** 2 + 1) * y[i] + (t ** 3 - 2 * t ** 2 + t) * h * m(i) + (-2 * t ** 3 + 3 * t ** 2) * y[i + 1] + (t ** 3 - t ** 2) * h * m(i + 1)
R = lambda ax, deg: Matrix.Rotation(math.radians(deg), 3, ax); PB = rig.pose.bones
def pose(rot, bob, f):
    for n, M in rot.items(): B = arm_d.bones[n].matrix_local.to_3x3(); PB[n].rotation_mode = 'QUATERNION'; q = (B.inverted() @ M @ B).to_quaternion(); old = LAST.get(n); q = -q if old and old.dot(q) < 0 else q; LAST[n] = q; PB[n].rotation_quaternion = q; PB[n].keyframe_insert('rotation_quaternion', frame=f)
    B = arm_d.bones['hips'].matrix_local.to_3x3(); PB['hips'].location = B.inverted() @ Vector(bob); PB['hips'].keyframe_insert('location', frame=f)
LAST = {}; DOWN = math.degrees(A) - 7
CY = dict(walk=dict(n=30, thigh=[(0, 24), (.12, 18), (.3, -2), (.5, -20), (.62, -4), (.76, 20), (.9, 28), (1, 24)], knee=[(0, 4), (.12, 15), (.3, 5), (.45, 14), (.6, 54), (.7, 60), (.87, 12), (1, 4)], ankle=[(0, 2), (.09, -8), (.35, 8), (.52, -17), (.66, -4), (.85, 3), (1, 2)], arm=19, elbow=(14, 16), lean=2.5, bob=.021, drop=-.022, yaw=5, sway=.016),
    run=dict(n=21, thigh=[(0, 30), (.15, 12), (.36, -25), (.5, -12), (.7, 32), (.84, 47), (1, 30)], knee=[(0, 16), (.14, 38), (.36, 16), (.52, 76), (.68, 104), (.86, 46), (1, 16)], ankle=[(0, 3), (.14, 16), (.36, -24), (.55, -10), (.8, 2), (1, 3)], arm=36, elbow=(78, 22), lean=10, bob=.040, drop=-.045, yaw=8, sway=.008))
rig.animation_data_create()
def action(name): a = bpy.data.actions.new(name); a.use_fake_user = True; rig.animation_data.action = a; LAST.clear(); return a
for name, c in CY.items():
    action(name)
    for f in range(c['n'] + 1):
        p = f / c['n']; w = 2 * PI * p; rot = {}
        for s, n, o in ((1, 'R', 0), (-1, 'L', .5)):
            q = p + o; rot['thigh' + n] = R('Y', s * -1.5) @ R('X', curve(c['thigh'], q)); rot['shin' + n] = R('X', -curve(c['knee'], q)); rot['foot' + n] = R('X', curve(c['ankle'], q)); sw = math.cos(2 * PI * (q + .5) - .25); rot['arm' + n] = R('X', c['arm'] * sw + (4 if name == 'walk' else 8)) @ R('Y', s * DOWN); rot['fore' + n] = R('Z', s * (6 if name == 'walk' else 22)) @ R('Y', s * DOWN * 0) @ (R('Y', -s * DOWN).inverted() @ R('X', c['elbow'][0] + c['elbow'][1] * (.5 + .5 * sw)) @ R('Y', -s * DOWN)); rot['hand' + n] = R('Y', s * 4)
        y = c['yaw'] * math.cos(w); rot['hips'] = R('Z', -y) @ R('Y', 2.2 * math.sin(w)); rot['spine'] = R('X', -c['lean'] * .5) @ R('Z', y * .8); rot['chest'] = R('X', -c['lean'] * .5) @ R('Z', y * 1.1) @ R('Y', -1.6 * math.sin(w)); rot['neck'] = R('X', c['lean'] * .4) @ R('Z', -y * .4); rot['head'] = R('X', c['lean'] * .5) @ R('Z', -y * .5); pose(rot, (c['sway'] * math.sin(w), 0, c['drop'] + c['bob'] * (-math.cos(2 * w - .5) if name == 'walk' else -math.cos(2 * w - 1.1) * 1.)), f + 1)
action('idle')
for f in range(0, 121, 6):
    w = 2 * PI * f / 120; b = math.sin(w); rot = {}
    for s, n in ((1, 'R'), (-1, 'L')): rot['thigh' + n] = R('Y', s * -2.5) @ R('X', 2 + (3 if s > 0 else 0)); rot['shin' + n] = R('X', -5 - (5 if s > 0 else 0)); rot['foot' + n] = R('X', 3 + (2 if s > 0 else 0)) @ R('Z', -s * 7); rot['arm' + n] = R('X', 2 + b) @ R('Y', s * (DOWN - 1 + .6 * b)); rot['fore' + n] = R('Y', -s * DOWN).inverted() @ R('X', 14 + b) @ R('Y', -s * DOWN); rot['hand' + n] = R('Y', s * 5)
    rot['hips'] = R('Y', 1.2); rot['spine'] = R('Y', -1.) @ R('X', .8 * b); rot['chest'] = R('X', 1.2 * b); rot['neck'] = R('X', -.6 * b); rot['head'] = R('Z', 7 * math.sin(w) * .8) @ R('X', -1.5); pose(rot, (.008, 0, -.008 + .002 * b), f + 1)
rig.animation_data.action = bpy.data.actions['idle']
print('triangles', sum(len(p.vertices) - 2 for p in body.data.polygons))
for o in S.objects: o.select_set(o in (rig, body))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'person.glb'), use_selection=True, export_format='GLB', export_animations=True, export_animation_mode='ACTIONS', export_yup=True, export_force_sampling=True, export_materials='EXPORT')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'person.blend'), compress=True)
if '--look' in sys.argv:
    out = sys.argv[-1]; w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.6, .75, 1, 1); q = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); q.data.energy = 3.5; q.rotation_euler = (.8, .2, .6); S.collection.objects.link(q); bpy.ops.mesh.primitive_plane_add(size=30); c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); S.collection.objects.link(c); S.camera = c; c.data.lens = 60; S.render.engine = 'CYCLES'; S.cycles.samples = 24; S.cycles.use_denoising = False; S.render.resolution_x = 420; S.render.resolution_y = 700; S.view_settings.view_transform = 'AgX'
    for i, (a, f, ang, dist, z) in enumerate((('idle', 1, 205, 4.3, 1.), ('walk', 1, 90, 4.3, .92), ('walk', 9, 90, 4.3, .92), ('walk', 5, 25, 4.3, .92), ('run', 1, 90, 4.3, .92), ('run', 8, 90, 4.3, .92), ('idle', 1, 200, 1.35, 1.6), ('idle', 1, 20, 1.9, 1.3))):
        rig.animation_data.action = bpy.data.actions[a]; S.frame_set(f); t = math.radians(ang + 90 - 180); c.location = (dist * math.cos(t + PI) , dist * math.sin(t + PI), z + .15); c.rotation_euler = (Vector((0, 0, z)) - c.location).to_track_quat('-Z', 'Y').to_euler(); S.render.filepath = f'{out}/p{i}.png'; bpy.ops.render.render(write_still=True)
