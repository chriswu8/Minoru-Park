"""Step 2 of the in-game map: draws shapes.json as game/assets/map.png (ordinary Python with Pillow)."""
import json, os
from PIL import Image, ImageDraw
H = os.path.dirname(os.path.abspath(__file__)); D = json.load(open(H + '/shapes.json')); X0, X1, Y0, Y1, K = -300, 300, -400, 420, 4
C = dict(grass=(121, 158, 92), kerb=(176, 174, 164), asphalt=(120, 122, 124), concrete=(214, 209, 196), pavers=(204, 190, 170), path=(196, 188, 170), court=(66, 116, 170), courtgreen=(70, 124, 96), clay=(186, 104, 70), rubber=(196, 112, 76), turf=(84, 146, 78), blue=(62, 98, 172), sand=(222, 204, 150), water=(82, 138, 170))
im = Image.new('RGB', ((X1 - X0) * K, (Y1 - Y0) * K), (140, 162, 118)); d = ImageDraw.Draw(im); q = lambda p: [((x - X0) * K, (Y1 - y) * K) for x, y in p]
d.polygon(q(D['park']), fill=C['grass'])
for pr, c, p in sorted(D['shapes'], key=lambda s: s[0]):
    if len(p) > 2: d.polygon(q(p), fill=C[c])
for p in D['decks']: d.line(q(p), fill=(150, 104, 66), width=3 * K)
for x, y, n in D['trees']:
    u, v = q([(x, y)])[0]; r = K * (1.6 if n.startswith(('street', 'plum', 'birch')) else 2.4); d.ellipse((u - r, v - r, u + r, v + r), fill=(116, 62, 74) if n.startswith('plum') else (58, 104, 66) if n.startswith(('fir', 'cedar', 'sequoia', 'pine', 'atlas')) else (82, 128, 66))
for p in D['buildings']: d.polygon(q(p), fill=(232, 226, 214), outline=(120, 112, 100))
im.resize((im.width // 2, im.height // 2), Image.LANCZOS).save(os.path.join(H, '..', '..', 'game', 'assets', 'map.png'))
