"""The Canada geese of Minoru Park: body, skeleton and everyday movements.
   blender -b -P make_goose.py [-- --look folder]     -> game/assets/goose.glb (skeleton) and goose.blend (ready-posed models for walking inside Blender)"""
import bpy, math, os, sys, numpy as np
from mathutils import Vector, Matrix, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(os.path.dirname(HERE), 'game', 'assets'); PI = math.pi
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.fps = 30
# the goose faces north (+y) and stands on z = 0; name: (from, to, parent)
J = dict(body=((0, -.05, .36), (0, .16, .38), None), neck1=((0, .20, .42), (0, .27, .55), 'body'), neck2=((0, .27, .55), (0, .28, .68), 'neck1'), neck3=((0, .28, .68), (0, .285, .78), 'neck2'), head=((0, .285, .78), (0, .40, .775), 'neck3'), tail=((0, -.27, .40), (0, -.44, .43), 'body'))
for s, n in ((1, 'R'), (-1, 'L')): J |= {'thigh' + n: ((.062 * s, -.01, .27), (.064 * s, -.025, .15), 'body'), 'shin' + n: ((.064 * s, -.025, .15), (.066 * s, .0, .022), 'thigh' + n), 'foot' + n: ((.066 * s, .0, .022), (.07 * s, .09, .008), 'shin' + n)}
NAMES = list(J); VV, FF, CC, WW = [], [], [], []
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def shell(rings, n, colour, weight):
    """rings: centre, half width, half height, direction."""
    b = len(VV); R = []
    for c, a, h, d in rings:
        d = Vector(d).normalized(); x = Vector((1, 0, 0)); y = d.cross(x).normalized(); R.append((Vector(c), a, h, x, y))
        for k in range(n): t = 2 * PI * k / n; VV.append(tuple(Vector(c) + x * math.cos(t) * a + y * math.sin(t) * h))
    for i in range(len(rings) - 1):
        for k in range(n): FF.append((b + i * n + k, b + i * n + (k + 1) % n, b + (i + 1) * n + (k + 1) % n, b + (i + 1) * n + k))
    FF.append(tuple(range(b, b + n))); FF.append(tuple(range(b + (len(rings) - 1) * n, b + len(rings) * n)))
    for i in range(len(rings)):
        for k in range(n): p = VV[b + i * n + k]; CC.append(colour(p, i / (len(rings) - 1), k / n)); WW.append(weight(p, i / (len(rings) - 1)))
def spline(K, n):
    """Smooth rings through a few key sections: rows of (y, z, half width, half height)."""
    K = np.array(K, float); t = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(K[:, :2], axis=0).T))]); t /= t[-1]; out = []
    for u in np.linspace(0, 1, n):
        i = min(np.searchsorted(t, u, 'right') - 1, len(t) - 2); h = t[i + 1] - t[i]; q = (u - t[i]) / h; m = lambda j: (K[min(j + 1, len(K) - 1)] - K[max(j - 1, 0)]) / (t[min(j + 1, len(K) - 1)] - t[max(j - 1, 0)]); out.append((2 * q ** 3 - 3 * q ** 2 + 1) * K[i] + (q ** 3 - 2 * q ** 2 + q) * h * m(i) + (-2 * q ** 3 + 3 * q ** 2) * K[i + 1] + (q ** 3 - q ** 2) * h * m(i + 1))
    r = []
    for i, k in enumerate(out): d = out[min(i + 1, n - 1)] - out[max(i - 1, 0)]; r.append(((0, k[0], k[1]), max(k[2], .002), max(k[3], .002), (0, d[0], d[1])))
    return r
mix = lambda a, b, t: tuple(x + (y - x) * float(t) for x, y in zip(a, b))
BLACK, BROWN, DARK, TAN, PALE, WHITE = (.010, .009, .009), (.105, .066, .040), (.050, .032, .021), (.235, .170, .115), (.40, .325, .25), (.74, .72, .68)
def scales(y, side, size): r = side * 9 / size; q = y / (.034 * size) + (.5 if int(math.floor(r)) % 2 else 0); f = q - math.floor(q); return float(sm(.70, .92, 1 - f)) * .8
def bodycol(p, t, k):
    x, y, z = p; low = sm(.40, .27, z + .04 * abs(y)); c = mix(BROWN, TAN, scales(y, math.atan2(z - .36, abs(x) + .02) + 3, 1.) * .55); c = mix(c, PALE, low * .55 + sm(.10, .24, y) * .75); c = mix(c, WHITE, sm(-.17, -.27, y) * sm(.43, .385, z)); return mix(c, BLACK, sm(-.375, -.40, y))
def one(n): return lambda p, t: {n: 1.}
def bodyw(p, t): k = float(sm(-.24, -.36, p[1])); return {'tail': k, 'body': 1 - k}
shell(spline([(-.455, .438, .02, .006), (-.40, .425, .055, .016), (-.31, .405, .085, .050), (-.20, .383, .122, .098), (-.06, .363, .146, .128), (.07, .362, .146, .132), (.17, .380, .118, .112), (.235, .410, .080, .078), (.275, .435, .035, .035)], 58), 34, bodycol, bodyw)
# neck, head and bill in one piece
def neckcol(p, t, k):
    x, y, z = p; c = mix(PALE, BLACK, sm(.470, .487, z + .012 * math.sin(k * 40))) if z < .6 else BLACK
    if z > .7 and y > .27: c = mix(c, WHITE, float(sm(.268, .276, y - (z - .79) * .25) * sm(.324, .314, y + (z - .79) * .35) * sm(.812, .802, z) * sm(.752, .764, z)))
    return c
NK = [.42, .55, .68, .765]
def neckw(p, t):
    x, y, z = p
    if z > .74 and y > .3: return {'head': 1.}
    w = {}; q = [float(sm(a - .035, a + .035, z)) for a in NK]; w['body'] = 1 - q[0]; w['neck1'] = q[0] * (1 - q[1]); w['neck2'] = q[1] * (1 - q[2]); w['neck3'] = q[2] * (1 - q[3]); w['head'] = q[3]; return w
shell(spline([(.175, .375, .075, .075), (.215, .425, .062, .062), (.247, .490, .044, .046), (.268, .560, .034, .036), (.278, .640, .029, .031), (.281, .710, .027, .029), (.283, .757, .028, .031), (.297, .790, .033, .037), (.325, .800, .033, .036), (.352, .792, .025, .027), (.372, .780, .017, .019), (.395, .772, .014, .012), (.418, .764, .010, .006), (.424, .762, .004, .003)], 74), 20, neckcol, neckw)
for s in (-1, 1): shell([((s * .029, .328 + d, .808), r, r, (0, 1, 0)) for d, r in ((-.006, .001), (-.0035, .0045), (0, .006), (.0035, .0045), (.006, .001))], 8, lambda *a: (.03, .012, .006), one('head'))
# folded wings lying along the back, dark tips crossing over the tail
def wingcol(p, t, k): x, y, z = p; c = mix(BROWN, TAN, scales(y, z * 9, 1.35)); c = mix(c, DARK, .35 * sm(.44, .47, z)); return mix(c, BLACK, sm(-.24, -.33, y))
for s in (-1, 1):
    K = spline([(.185, .400, .012, .030), (.13, .402, .026, .072), (.02, .404, .030, .088), (-.12, .412, .028, .076), (-.25, .428, .022, .046), (-.36, .444, .014, .022), (-.45, .456, .004, .006)], 40); R = []
    for (c, a, h, d) in K: y = c[1]; w = float(np.interp(y, [-.46, -.36, -.22, -.06, .07, .17, .2], [.012, .040, .088, .126, .128, .104, .09])); R.append(((s * w, y, c[2]), a, h, d))
    shell(R, 18, wingcol, bodyw)
for s, n in ((1, 'R'), (-1, 'L')):
    P = [((.062 * s, -.01, .29), .030), ((.063 * s, -.02, .20), .021), ((.064 * s, -.025, .155), .0125), ((.065 * s, -.015, .09), .0085), ((.066 * s, 0, .022), .0095), ((.066 * s, .004, .010), .009)]
    def legw(p, t, n=n): a, b = float(sm(.135, .165, p[2])), float(sm(.018, .034, p[2])); return {'thigh' + n: a, 'shin' + n: (1 - a) * b, 'foot' + n: (1 - a) * (1 - b)}
    shell([(c, r, r, Vector(P[min(i + 1, 5)][0]) - Vector(P[max(i - 1, 0)][0])) for i, (c, r) in enumerate(P)], 10, lambda p, t, k: mix(BLACK, PALE, sm(.19, .24, p[2])), legw)
    b = len(VV); W = [(0, -.022), (-.012, 0), (-.048, .078), (-.024, .070), (0, .098), (.024, .070), (.048, .078), (.012, 0)]
    for z in (.013, .002): VV.extend((.066 * s + u, .002 + v, z if v < .06 else z * .6) for u, v in W); CC.extend([(.022, .019, .017)] * 8); WW.extend([{'foot' + n: 1.}] * 8)
    FF.append(tuple(range(b, b + 8))[::-1]); FF.append(tuple(range(b + 8, b + 16))); FF.extend((b + i, b + (i + 1) % 8, b + 8 + (i + 1) % 8, b + 8 + i) for i in range(8))
me = bpy.data.meshes.new('Goose'); me.from_pydata(VV, [], FF); import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.shade_smooth()
c = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', np.column_stack([np.clip(CC, 0, 1), np.ones(len(CC))]).astype(np.float32).ravel()); me.color_attributes.active_color = c
m = bpy.data.materials.new('goose'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .72; b.inputs['Specular IOR Level'].default_value = .25; v = m.node_tree.nodes.new('ShaderNodeVertexColor'); v.layer_name = 'Col'; m.node_tree.links.new(v.outputs[0], b.inputs['Base Color']); me.materials.append(m)
body = bpy.data.objects.new('Goose', me); S.collection.objects.link(body)
arm = bpy.data.armatures.new('GooseRig'); rig = bpy.data.objects.new('GooseRig', arm); S.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
for n, (a, b, p) in J.items():
    e = arm.edit_bones.new(n); e.head, e.tail = a, b
    if p: e.parent = arm.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT')
for n in NAMES: body.vertex_groups.new(name=n)
for i, w in enumerate(WW):
    for n, k in w.items():
        if k > .004: body.vertex_groups[n].add([i], float(k), 'REPLACE')
body.parent = rig; q = body.modifiers.new('Rig', 'ARMATURE'); q.object = rig

# ------------------------------------------------------------------ movements, each a loop: phase 0..1 -> turns and body shift
R = lambda ax, d: Matrix.Rotation(math.radians(d), 3, ax); sin = lambda p: math.sin(2 * PI * p); cos = lambda p: math.cos(2 * PI * p)
def neck(rot, *A):
    """Neck and head given as (turn, forward lean) relative to the body."""
    A = [R('Z', y) @ R('X', -l) for y, l in A]; last = Matrix.Identity(3)
    for n, M in zip(('neck1', 'neck2', 'neck3', 'head'), A): rot[n] = last.inverted() @ M; last = M
def legs(rot, a=0, b=0, f=0):
    for n in 'RL': rot['thigh' + n] = R('X', a); rot['shin' + n] = R('X', b); rot['foot' + n] = R('X', f)
def stand(p):
    r = {}; look = 38 * math.tanh(2.2 * sin(p)) ; nod = 3 * sin(3 * p); r['body'] = R('X', 4 + .5 * sin(2 * p)); r['tail'] = R('Z', 9 * sin(9 * p) * max(0, sin(p + .1)) ** 6); neck(r, (look * .2, 2), (look * .45, -3), (look * .7, 0), (look, 4 + nod)); legs(r, -4, 0, 0); return r, (0, 0, 0)
def walk(p):
    r = {}; r['body'] = R('X', 2) @ R('Y', 5.5 * sin(p)) @ R('Z', 4 * cos(p)); r['tail'] = R('Z', -6 * cos(p)); k = 5 * sin(2 * p); neck(r, (-1, 6 + k), (-2, -k), (-3, -2), (-4 * cos(p), 2))
    for n, o in (('R', 0), ('L', .5)):
        q = (p + o) % 1; st = q < .56; a = 27 - 54 * q / .56 if st else -27 + 54 * float(sm(0, 1, (q - .56) / .44)); lift = 0 if st else math.sin(PI * (q - .56) / .44); r['thigh' + n] = R('X', a * .8 + 26 * lift); r['shin' + n] = R('X', a * .2 - 62 * lift); r['foot' + n] = R('X', -a - 2 + 6 * lift)
    return r, (.012 * sin(p), 0, -.012 + .008 * cos(2 * p + .1))
def graze(p):
    r = {}; peck = abs(math.sin(PI * 7 * p)) ** 3; side = 26 * sin(p); up = max(0, sin(p - .25)) ** 14; r['body'] = R('X', -16 + 5 * up); r['tail'] = R('X', 5); neck(r, (side * .4, 78 - 4 * peck - 20 * up), (side * .7, 127 - 6 * peck - 35 * up), (side, 150 - 5 * peck - 45 * up), (side, 42 - 14 * peck - 20 * up)); legs(r, 16, 0, 0); return r, (0, 0, 0)
def sleep(p):
    r = {}; b = sin(p); r['body'] = R('X', 1 + .8 * b); r['tail'] = R('X', 2); neck(r, (38, 40), (115, 92), (158, 112), (172, 8 + .8 * b)); legs(r, 62, -118, 58); return r, (0, 0, -.203 + .003 * b)
def preen(p):
    r = {}; n = 5 * sin(11 * p) * (.6 + .4 * sin(p)); s = 6 * sin(2 * p); r['body'] = R('X', 5) @ R('Y', -4); r['tail'] = R('Z', 6 * sin(6 * p) * max(0, sin(p))); neck(r, (40, -2 + s * .4), (96, 40 + s), (128, 92 + s + n), (150 + s, 36 + 1.6 * n)); legs(r, -5, 0, 0); return r, (.006, 0, 0)
def paddle(r, p, k=1.):
    for n, o in (('R', 0), ('L', .5)): a = sin(p + o); r['thigh' + n] = R('X', -38 + 26 * a * k); r['shin' + n] = R('X', 8 + 16 * cos(p + o) * k); r['foot' + n] = R('X', -30 - 30 * a * k)
def swim(p): r = {}; r['body'] = R('X', 2 + .8 * sin(p)) @ R('Y', 1.4 * sin(p)); r['tail'] = R('X', 4); neck(r, (0, 2 + 2 * sin(2 * p)), (3 * sin(p), -4), (6 * sin(p), -1), (10 * sin(p), 3)); paddle(r, 2 * p); return r, (0, 0, .004 * sin(2 * p))
def dabble(p):          # tail up, reaching for weeds under the water
    r = {}; w = sin(3 * p); r['body'] = R('X', -72 + 3 * w) @ R('Z', 4 * sin(2 * p)); r['tail'] = R('X', -8 + 4 * sin(6 * p)); neck(r, (0, 45), (8 * w, 78), (12 * w, 86), (12 * w, 12)); paddle(r, 4 * p, .8); return r, (0, .03, -.05 + .008 * w)
ACT = dict(stand=(stand, 150, 15), walk=(walk, 24, 12), graze=(graze, 150, 25), sleep=(sleep, 120, 6), preen=(preen, 130, 26), swim=(swim, 90, 12), dabble=(dabble, 120, 15))
PB = rig.pose.bones; LAST = {}
def quats(r): return {n: (arm.bones[n].matrix_local.to_3x3().inverted() @ M @ arm.bones[n].matrix_local.to_3x3()).to_quaternion() for n, M in r.items()}
def pose(Q, loc):
    for n, q in Q.items():
        PB[n].rotation_mode = 'QUATERNION'; o = LAST.get(n); q = -q if o and o.dot(q) < 0 else q; LAST[n] = q.copy(); PB[n].rotation_quaternion = q
    PB['body'].location = arm.bones['body'].matrix_local.to_3x3().inverted() @ Vector(loc)
# ready-posed copies for Blender: every loop, plus short in-between steps out of standing or swimming
def baked(name):
    bpy.context.view_layer.update(); d = bpy.context.evaluated_depsgraph_get(); k = bpy.data.meshes.new_from_object(body.evaluated_get(d), preserve_all_data_layers=False, depsgraph=d); k.name = name; k.use_fake_user = True; k.materials.clear(); k.materials.append(m)
    if not k.color_attributes: k.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.column_stack([np.clip(CC, 0, 1), np.ones(len(CC))]).astype(np.float32).ravel())
    return k
KEEP = set()
for a, (f, n, k) in ACT.items():
    for i in range(k): r, l = f(i / k); pose(quats(r), l); KEEP.add(baked(f'goose {a} {i}'))
for a in ('graze', 'sleep', 'preen', 'dabble'):
    (r0, l0), (r1, l1) = (swim if a == 'dabble' else stand)(0), ACT[a][0](0); q0, q1 = quats(r0), quats(r1)
    for i in range(6): t = float(sm(0, 1, (i + 1) / 7)); pose({n: q0[n].slerp(q1[n], t) for n in q0}, Vector(l0).lerp(Vector(l1), t)); KEEP.add(baked(f'goose to {a} {i}'))
rig.animation_data_create()
for a, (f, n, k) in ACT.items():
    A = bpy.data.actions.new(a); A.use_fake_user = True; rig.animation_data.action = A; LAST.clear(); st = 1 if n < 40 else 2
    for i in range(0, n + 1, st):
        r, l = f(i / n); pose(quats(r), l); PB['body'].keyframe_insert('location', frame=i + 1)
        for q in r: PB[q].keyframe_insert('rotation_quaternion', frame=i + 1)
rig.animation_data.action = bpy.data.actions['stand']; print('triangles', sum(len(p.vertices) - 2 for p in me.polygons), 'posed models', len(KEEP))
for o in S.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'goose.glb'), use_selection=True, export_format='GLB', export_animations=True, export_animation_mode='ACTIONS', export_yup=True, export_force_sampling=True, export_vertex_color='ACTIVE', export_all_vertex_colors=False)
bpy.data.libraries.write(os.path.join(HERE, 'goose.blend'), KEEP, fake_user=True, compress=True)
if '--look' in sys.argv:
    out = sys.argv[-1]; bpy.data.objects.remove(body); w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.6, .75, 1, 1); q = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); q.data.energy = 3.5; q.rotation_euler = (.7, .5, .3); S.collection.objects.link(q)
    bpy.ops.mesh.primitive_plane_add(size=30); g = bpy.context.object; gm = bpy.data.materials.new('g'); gm.use_nodes = True; gm.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (.12, .2, .05, 1); g.data.materials.append(gm)
    c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); S.collection.objects.link(c); S.camera = c; c.data.lens = 50; S.render.engine = 'BLENDER_EEVEE'; S.eevee.taa_render_samples = 24; S.render.resolution_x, S.render.resolution_y = 1600, 900; S.view_settings.view_transform = 'AgX'
    L = ['stand 0', 'sleep 0', 'walk 0', 'walk 3', 'walk 8', 'graze 1', 'graze 5', 'sleep 0', 'preen 3', 'swim 2', 'dabble 3', 'to sleep 3', 'to graze 3', 'to preen 3']
    for i, n in enumerate(L): o = bpy.data.objects.new(n, bpy.data.meshes['goose ' + n]); S.collection.objects.link(o); o.location = ((i % 5) * 1.05 - 2.1, -(i // 5) * 1.25, 0); o.rotation_euler = (0, 0, -PI / 2 + .35)
    c.location = (0, -6.9, 2.6); c.rotation_euler = (Vector((0, -1.1, .3)) - c.location).to_track_quat('-Z', 'Y').to_euler(); S.render.filepath = out + '/goose.png'; bpy.ops.render.render(write_still=True)
