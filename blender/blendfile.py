"""Turns the built park into minoru-park.blend: trees, light, the visitor and a camera, ready to walk in."""
import bpy, json, math, os, numpy as np
from mathutils import Vector, Matrix, Euler
import pieces as P, ground as G, heroes
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = os.path.join(os.path.dirname(HERE), 'game')
TRUNK = dict(bigleaf=.42, oak=.42, birch=.16, plum=.18, street=.2, willow=.45, fir=.38, cedarw=.5, atlas=.45, sequoia=.75, pine=.3)
def coll(n): c = bpy.data.collections.new(n); bpy.context.scene.collection.children.link(c); return c
def foliage(m, core=False):
    T = m.node_tree; N, K = T.nodes.new, T.links.new; b = next(n for n in T.nodes if n.type == 'BSDF_PRINCIPLED'); o = N('ShaderNodeObjectInfo'); x = N('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; b.inputs['Roughness'].default_value = .65; b.inputs['Specular IOR Level'].default_value = .2; at = N('ShaderNodeAttribute'); at.attribute_name = 'Tint'; bl = N('ShaderNodeMix'); bl.data_type = 'RGBA'; bl.blend_type = 'MULTIPLY'; bl.inputs[0].default_value = 1; K(at.outputs['Color'], bl.inputs[6]); K(o.outputs['Color'], bl.inputs[7]); K(bl.outputs[2], x.inputs[7]); K(x.outputs[2], b.inputs['Base Color'])
    if core: x.inputs[6].default_value = (.012, .028, .008, 1); return
    t = N('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(GAME, 'assets', 'leaves.png'), check_existing=True); K(t.outputs[0], x.inputs[6]); g = N('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = .35; K(t.outputs[1], g.inputs[0]); K(g.outputs[0], b.inputs['Alpha']); m.surface_render_method = 'DITHERED'; m.use_transparent_shadow = True
    # light glowing through the leaves; black (adds nothing) where the picture is cut away
    s = N('ShaderNodeBsdfTranslucent'); a = N('ShaderNodeAddShader'); h = N('ShaderNodeMix'); h.data_type = 'RGBA'; h.inputs[6].default_value = (0, 0, 0, 1); k = N('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = .55; out = next(n for n in T.nodes if n.type == 'OUTPUT_MATERIAL'); K(g.outputs[0], k.inputs[0]); K(k.outputs[0], h.inputs[0]); K(x.outputs[2], h.inputs[7]); K(h.outputs[2], s.inputs[0]); K(b.outputs[0], a.inputs[0]); K(s.outputs[0], a.inputs[1]); K(a.outputs[0], out.inputs[0])
def finish(plants, parts, flocks, inside):
    S = bpy.context.scene; S.name = 'Minoru Park'
    with bpy.data.libraries.load(os.path.join(HERE, 'trees.blend')) as (src, dst): dst.meshes = list(src.meshes)
    for m in dst.meshes: m.use_fake_user = True           # the detailed trees are swapped in near the walker
    for m in bpy.data.materials:
        if m.name in ('foliage', 'leafcore'): foliage(m, m.name == 'leafcore')
    # thousands of separate objects are slow to draw, so planting is merged into blocks; walk_in_blender.py lays full trees over the block you stand in
    CELL = 40.; block, listing = {}, {}
    for n, x, y, z, rot, s, tint in plants:
        tree = n + '_1' in bpy.data.meshes; k = (tree, int(x // CELL), int(y // CELL))
        if not tree and n not in bpy.data.meshes: continue
        block.setdefault(k, []).append((n + '_1' if tree else n, x, y, z, rot, s, tint))
        if tree: listing.setdefault(f'{k[1]},{k[2]}', []).append([n, round(x, 2), round(y, 2), z, rot, s, tint, round(next((v for q, v in TRUNK.items() if n.startswith(q)), .3) * s, 2)])
    A = {}
    def arrays(n):
        if n in A: return A[n]
        me = bpy.data.meshes[n]; g = lambda c, a, w, ty=np.float32: (lambda r: (c.foreach_get(a, r), r)[1])(np.empty(len(c) * w, ty)).reshape(-1, w) if w > 1 else (lambda r: (c.foreach_get(a, r), r)[1])(np.empty(len(c), ty)); A[n] = (g(me.vertices, 'co', 3), g(me.loops, 'vertex_index', 1, np.int32), g(me.polygons, 'loop_total', 1, np.int32), g(me.polygons, 'material_index', 1, np.int32), g(me.uv_layers[0].data, 'uv', 2), g(me.corner_normals, 'vector', 3), [m.name for m in me.materials]); return A[n]
    big, small = coll('Trees'), coll('Shrubs and flowers')
    for (tree, i, j), L in sorted(block.items()):
        V, I, N, M, U, C, T = [], [], [], [], [], [], []; mats = []; base = 0
        for n, x, y, z, rot, s, tint in L:
            v, li, lt, mi, uv, no, mn = arrays(n); c, q = math.cos(rot), math.sin(rot); turn = lambda a: np.column_stack([a[:, 0] * c - a[:, 1] * q, a[:, 0] * q + a[:, 1] * c, a[:, 2]]); [mats.append(m) for m in mn if m not in mats]; V.append(turn(v) * s + (x, y, z)); I.append(li + base); N.append(lt); M.append(np.array([mats.index(m) for m in mn], np.int32)[mi]); U.append(uv); C.append(turn(no)); T.append(np.tile((*tint, 1.), (len(v), 1))); base += len(v)
        V, I, N, M, U, C, T = map(np.concatenate, (V, I, N, M, U, C, T)); nm = f"{'trees' if tree else 'shrubs'} {i},{j}"; me = bpy.data.meshes.new(nm); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(len(I)); me.loops.foreach_set('vertex_index', I); me.polygons.add(len(N)); me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(N)[:-1]]).astype(np.int32)); me.polygons.foreach_set('material_index', M); me.uv_layers.new(name='UVMap').data.foreach_set('uv', U.ravel()); me.attributes.new('Tint', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', T.astype(np.float32).ravel())
        for m in mats: me.materials.append(bpy.data.materials[m])
        me.update(calc_edges=True); me.attributes.new('custom_normal', 'FLOAT_VECTOR', 'CORNER').data.foreach_set('vector', C.astype(np.float32).ravel()); o = bpy.data.objects.new(nm, me); (big if tree else small).objects.link(o)
    for m in dst.meshes: m.attributes.new('Tint', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.ones(len(m.vertices) * 4, np.float32))
    bpy.data.meshes.new('nothing').use_fake_user = True; bpy.data.texts.new('trees.json').write(json.dumps(listing)); bpy.data.texts['trees.json'].use_fake_user = True; bpy.data.texts.new('lake.json').write(json.dumps([list(map(float, q)) for q in G.LAKE])); bpy.data.texts['lake.json'].use_fake_user = True
    # barriers that only the walker feels
    V, F = [], []
    for a, b, z, h in heroes.WALL: k = len(V); V += [(*a, z - .1), (*b, z - .1), (*b, z + h), (*a, z + h)]; F.append((k, k + 1, k + 2, k + 3))
    me = bpy.data.meshes.new('barriers'); me.from_pydata([tuple(map(float, v)) for v in V], [], F); o = bpy.data.objects.new('barriers', me); o.hide_render = True; o.display_type = 'BOUNDS'; coll('Walking').objects.link(o); o.hide_viewport = False; o.hide_set(True); W = bpy.data.collections['Walking']
    # the geese: every posture is a ready-made model, walk_in_blender.py swaps them to bring the birds to life
    with bpy.data.libraries.load(os.path.join(HERE, 'goose.blend')) as (src, dst): dst.meshes = [n for n in src.meshes if n.startswith('goose')]
    for m in dst.meshes: m.use_fake_user = True
    bpy.data.texts.new('geese.json').write(json.dumps(flocks)); bpy.data.texts['geese.json'].use_fake_user = True; gc = coll('Geese'); k = 0
    for f in flocks:
        for i in range(f['n']):
            x, y, z = f['spots'][i * len(f['spots']) // f['n']]; o = bpy.data.objects.new(f'Goose {k}', bpy.data.meshes[('goose swim 3', 'goose dabble 2', 'goose swim 8')[i % 3] if f['water'] else ('goose graze 1', 'goose stand 3', 'goose sleep 0', 'goose graze 8', 'goose preen 4', 'goose walk 2')[i % 6]]); o.location = (x, y, z - .265 if f['water'] else z); o.rotation_euler = (0, 0, k * 2.4); gc.objects.link(o); k += 1
    # people in the Centre for Active Living: one ready pose each here, walk_in_blender.py brings them to life
    M = coll('Models'); M.hide_render = True
    for k in ('active', 'casual'):
        with bpy.data.libraries.load(os.path.join(HERE, k + '.blend')) as (src, dst): dst.objects = ['Rig', 'Body']; dst.actions = list(src.actions); names = list(src.actions)
        for o, n in zip(dst.objects, ('Rig', 'Body')): o.name = f'{n} {k}'; M.objects.link(o)
        for a, n in zip(dst.actions, names): a.name = f'{k} {n}'; a.use_fake_user = True
        for m in dst.objects[1].data.materials: m.name = f'{k} {m.name}'
        dst.objects[0].animation_data_clear(); dst.objects[0].location = (0, 0, -60)
    bpy.data.texts.new('centre.json').write(json.dumps(inside)); bpy.data.texts['centre.json'].use_fake_user = True; coll('People')
    import walk_in_blender; walk_in_blender.Folk().settle()
    lamps = coll('Lamps')
    for i, (x, y, z) in enumerate(inside['lamps']): l = bpy.data.lights.new(f'Lamp {i}', 'POINT'); l.energy = 260; l.color = (1, .95, .87); l.use_shadow = False; l.use_custom_distance = True; l.cutoff_distance = 17; l.shadow_soft_size = .5; o = bpy.data.objects.new(l.name, l); o.location = (x, y, z); lamps.objects.link(o)
    with bpy.data.libraries.load(os.path.join(HERE, 'person.blend')) as (src, dst): dst.objects = ['Rig', 'Body']; dst.actions = list(src.actions)
    for a in dst.actions: a.use_fake_user = True
    for o in dst.objects: W.objects.link(o)
    rig = bpy.data.objects['Rig']; rig.location = (16, 270, .05); rig.rotation_euler = (0, 0, 2.55); rig.animation_data_clear(); rig.pose.apply_pose_from_action(bpy.data.actions['idle'], evaluation_time=1); rig.hide_set(True)
    c = bpy.data.objects.new('Follow camera', bpy.data.cameras.new('Follow camera')); W.objects.link(c); c.data.lens = 28; c.data.clip_start = .08; c.data.clip_end = 4000; S.camera = c; d = Vector((-math.sin(2.55), math.cos(2.55), 0)); c.location = rig.location - d * 3.6 + Vector((0, 0, 1.9)); c.rotation_euler = (d - Vector((0, 0, .09))).to_track_quat('-Z', 'Y').to_euler()
    # a little variation so the lawns are not one flat green
    m = bpy.data.materials.get('grass')
    if m:
        T = m.node_tree; b = next(n for n in T.nodes if n.type == 'BSDF_PRINCIPLED'); l = b.inputs['Base Color'].links[0]; src = l.from_socket; n = T.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = .09; n.inputs['Detail'].default_value = 4; g = T.nodes.new('ShaderNodeTexCoord'); r = T.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .35; r.color_ramp.elements[0].color = (.95, .99, .96, 1); r.color_ramp.elements[1].position = .65; r.color_ramp.elements[1].color = (1.05, 1.01, .91, 1); x = T.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; T.links.new(g.outputs['Object'], n.inputs[0]); T.links.new(n.outputs[0], r.inputs[0]); T.links.new(src, x.inputs[6]); T.links.new(r.outputs[0], x.inputs[7]); T.links.new(x.outputs[2], b.inputs['Base Color'])
        w = T.nodes.new('ShaderNodeVertexColor'); w.layer_name = 'Col'; sp = T.nodes.new('ShaderNodeSeparateColor'); y = T.nodes.new('ShaderNodeMix'); y.data_type = 'RGBA'; y.inputs[7].default_value = (.055, .038, .024, 1); T.links.new(w.outputs[0], sp.inputs[0]); T.links.new(sp.outputs[1], y.inputs[0]); T.links.new(x.outputs[2], y.inputs[6]); T.links.new(y.outputs[2], b.inputs['Base Color'])
    sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); S.collection.objects.link(sun); sun.data.energy = 4.2; sun.data.color = (1, .95, .87); sun.data.angle = .0093; sun.rotation_euler = Vector((.556, -.378, .740)).to_track_quat('Z', 'Y').to_euler()
    w = bpy.data.worlds.new('Sky'); S.world = w; w.use_nodes = True; T = w.node_tree; e = T.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(os.path.join(GAME, 'assets', 'skies', 'kloofendal_48d_partly_cloudy_puresky_nosun.exr'), check_existing=True); T.links.new(e.outputs[0], T.nodes['Background'].inputs[0]); T.nodes['Background'].inputs[1].default_value = .9
    S.render.engine = 'BLENDER_EEVEE'; S.eevee.taa_samples = 4; S.eevee.taa_render_samples = 48; S.eevee.use_raytracing = False; S.view_settings.view_transform = 'AgX'; S.view_settings.look = 'AgX - Medium High Contrast'; S.render.resolution_x, S.render.resolution_y = 1920, 1080; S.cycles.samples = 96; S.cycles.use_denoising = True; S.unit_settings.system = 'METRIC'
    for i in bpy.data.images:
        if i.source == 'FILE' and i.filepath: i.filepath = os.path.abspath(bpy.path.abspath(i.filepath, library=i.library)) if not i.filepath.startswith('//') else os.path.abspath(os.path.join(HERE, i.filepath[2:]))
    out = os.path.join(HERE, 'minoru-park.blend'); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(compress=True); print('blend file', round(os.path.getsize(out) / 1e6), 'MB', len(big.objects), 'blocks of trees', len(small.objects), 'of shrubs')
