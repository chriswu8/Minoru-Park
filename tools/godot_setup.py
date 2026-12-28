"""Godot import settings for the park: compressed pictures with smaller copies for distance.  Run before --import."""
import glob, os
R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'game')
def tex(p, normal=0, hq='false', mip='true', mode=2):
    open(p + '.import', 'w').write(f'[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[params]\n\ncompress/mode={mode}\ncompress/high_quality={hq}\ncompress/hdr_compression=1\ncompress/normal_map={normal}\nmipmaps/generate={mip}\nmipmaps/limit=-1\ndetect_3d/compress_to=0\nprocess/hdr_clamp_exposure=false\n')
def once(p, *a, **k):
    if not os.path.exists(p + '.import') or f'mipmaps/generate={k.get("mip", "true")}' not in open(p + '.import').read() or f'compress/mode={k.get("mode", 2)}' not in open(p + '.import').read(): tex(p, *a, **k)
for f in glob.glob(R + '/assets/tex/*.jpg'): once(f, 1 if f.endswith('_nor.jpg') else 2)
for n in ('leaves', 'far'): once(f'{R}/assets/{n}.png', 2, 'true')
once(R + '/world/site.exr', 2, mip='false', mode=0); [once(f, 2, 'true', mip='false') for f in glob.glob(R + '/assets/skies/*.exr')]
if os.path.exists(R + '/assets/map.png'): once(R + '/assets/map.png', 2, mode=0)
for f, anim in ((R + '/world/park.glb', 'false'), (R + '/assets/trees.glb', 'false'), *((f'{R}/assets/{n}.glb', 'true') for n in ('person', 'active', 'casual')), (R + '/assets/goose.glb', 'true')):
    p = f + '.import'
    if not os.path.exists(p) or 'generate_lods=false' not in open(p).read(): open(p, 'w').write(f'[remap]\n\nimporter="scene"\nimporter_version=1\ntype="PackedScene"\n\n[params]\n\nmeshes/ensure_tangents=true\nmeshes/generate_lods=false\nmeshes/create_shadow_meshes=true\nmeshes/light_baking=0\nmeshes/force_disable_compression=true\nskins/use_named_skins=true\nanimation/import={anim}\nanimation/fps=30\nmaterials/extract=0\n')
