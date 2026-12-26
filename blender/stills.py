"""Photographs with Blender's Cycles renderer.   blender -b minoru-park.blend --python stills.py -- <name> [name...]"""
import bpy, math, os, sys
from mathutils import Vector
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import walk_in_blender as W
V = dict(lake=((-36, 350.5, 0), (-26, 318), -.05, 4.2), chapel=((-114.5, 135.6, 0), (-152, 113), .02, 4.), bridge=((8.6, 312.9, 0), (-21, 309.5), -.06, 4.2), library=((207, -281, 0), (232, -262), .03, 4.))
w = W.Walker(); w.detail = 45.; S = bpy.context.scene; S.render.engine = 'CYCLES'; S.cycles.samples = 80; S.cycles.use_denoising = True; S.cycles.transparent_max_bounces = 64; S.render.resolution_x, S.render.resolution_y = 1600, 900; S.render.image_settings.file_format = 'JPEG'; S.render.image_settings.quality = 92; os.makedirs(os.path.join(H, '..', 'docs', 'renders'), exist_ok=True)
for n in sys.argv[sys.argv.index('--') + 1:]:
    p, to, pitch, zoom = V[n]; w.p = Vector((p[0], p[1], .6)); w.settle(); w.yaw = w.face = math.atan2(-(to[0] - p[0]), to[1] - p[1]); w.pitch = pitch; w.zoom = zoom; w.cam = zoom; w.trees_at = w.p.copy(); w.sharpen()
    for o, *_ in w.blocks: o.visible_shadow = True
    w.rig.hide_render = False; w.v = Vector((0, 0, 0)); w.t = .28; w.v = Vector((-math.sin(w.yaw), math.cos(w.yaw), 0)) * 1.4; w.fade = 1; w.now = 'walk'; w.show(.001); S.render.filepath = os.path.join(H, '..', 'docs', 'renders', n + '.jpg'); bpy.ops.render.render(write_still=True); print('still', n)
