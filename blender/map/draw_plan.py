"""Draws the OpenStreetMap data in the same frame as a satellite view, to compare the two.
python draw_plan.py lat lon zoom width height out.png"""
import json, math, sys, os
from PIL import Image, ImageDraw
la0, lo0, z = map(float, sys.argv[1:4]); w, h = int(sys.argv[4]), int(sys.argv[5])
d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'osm.json'), encoding='utf8'))['elements']
S = 512 * 2 ** z
def M(la, lo): return ((lo + 180) / 360 * S, (1 - math.asinh(math.tan(math.radians(la))) / math.pi) / 2 * S)
cx, cy = M(la0, lo0)
def P(g): x, y = M(g['lat'], g['lon']); return (x - cx + w / 2, y - cy + h / 2)
mpp = 40075016 * math.cos(math.radians(la0)) / S
im = Image.new('RGB', (w, h), (120, 150, 90)); D = ImageDraw.Draw(im)
def poly(g, c, o=None):
    p = [P(q) for q in g if q]
    if len(p) > 2: D.polygon(p, fill=c, outline=o)
def line(g, c, m): D.line([P(q) for q in g], fill=c, width=max(1, round(m / mpp)), joint='curve')
W = [(e, e.get('tags', {}), e['geometry']) for e in d if e['type'] == 'way' and e.get('geometry')]
for e, t, g in W:
    if t.get('amenity') == 'parking' and 'building' not in t: poly(g, (110, 110, 115))
    if t.get('leisure') == 'pitch': poly(g, (60, 130, 60), (255, 255, 255))
    if t.get('leisure') == 'track': poly(g, (60, 90, 170))
    if t.get('leisure') == 'playground': poly(g, (230, 170, 60))
    if t.get('leisure') == 'garden': poly(g, (150, 190, 90))
for e in d:
    if e['type'] == 'relation' and e.get('tags', {}).get('natural') == 'water':
        for r, c in (('outer', (40, 90, 150)), ('inner', (120, 150, 90))):
            for m in e['members']:
                if m['role'] == r: poly(m['geometry'], c)
for e, t, g in W:
    if t.get('natural') == 'water': poly(g, (40, 90, 150))
    if t.get('waterway'): line(g, (40, 90, 190), 3)
for e, t, g in W:
    k = t.get('highway')
    if k in ('footway', 'path', 'cycleway', 'pedestrian', 'steps'):
        if t.get('area') == 'yes': poly(g, (215, 205, 180))
        else: line(g, (160, 90, 40) if t.get('bridge') else (220, 60, 60) if k == 'steps' else (225, 215, 190), 3)
    elif k and k not in ('corridor', 'construction'): line(g, (70, 70, 75), 6 if k == 'service' else 12)
for e, t, g in W:
    if 'building' in t: poly(g, (170, 80, 70), (60, 20, 20))
    if t.get('barrier') == 'hedge': line(g, (20, 80, 30), 1)
for e in d:
    if e['type'] == 'node' and e.get('tags', {}).get('natural') == 'tree':
        x, y = P(e); r = 2.5 / mpp; D.ellipse((x - r, y - r, x + r, y + r), outline=(0, 60, 0), width=2)
im.save(sys.argv[6])
