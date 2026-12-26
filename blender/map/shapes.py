"""Step 1 of the in-game map: writes the ground shapes, buildings and trees as plain numbers (Blender's Python)."""
import json, os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(H))
import layout as L, ground as G, heroes
r = lambda p: [[round(float(a), 2), round(float(b), 2)] for a, b in p]
json.dump(dict(shapes=[[pr, c, r(p)] for pr, c, p in G.shapes()], park=r(L.PARK), buildings=[r(p) for i, t, p in L.buildings], decks=[r(p) for i, t, p in L.decks], trees=[[round(q[1], 1), round(q[2], 1), q[0]] for q in L.plant()]), open(H + '/shapes.json', 'w'))
