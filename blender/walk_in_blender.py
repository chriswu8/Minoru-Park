"""Walk through Minoru Park inside Blender.  Started by "Walk Minoru Park in Blender.bat"; also in the 3D view sidebar (N), tab Walk.
   W A S D walk, Shift run, Space hop, mouse look, wheel zoom, V through the eyes / from behind, Esc stop."""
import bpy, json, math, random, time
from mathutils import Vector, Euler
from mathutils.bvhtree import BVHTree
UP, DOWN = Vector((0, 0, 1)), Vector((0, 0, -1)); R, STEP, WALK, RUN, WATER = .25, .42, 2.4, 10., -.38

class Flock:
    """The Canada geese: the same habits as in the game, shown by swapping ready-posed models."""
    LOOP = dict(stand=(15, 5.), walk=(12, .8), graze=(25, 5.), sleep=(6, 4.), preen=(26, 4.33), swim=(12, 3.), dabble=(15, 4.)); POSED = ('graze', 'sleep', 'preen', 'dabble')
    NEXT = {0: (('graze', .5, 7, 18), ('stand', .16, 3, 8), ('preen', .16, 6, 13), ('sleep', .18, 25, 60)), 1: (('swim', .55, 3, 9), ('dabble', .45, 4, 9))}
    def __init__(s, floor):
        s.floor = floor; s.R = random.Random(21); s.birds = []; F = json.loads(bpy.data.texts['geese.json'].as_string()); k = 0; M = bpy.data.meshes
        s.mesh = {a: [M[f'goose {a} {i}'] for i in range(n)] for a, (n, _) in s.LOOP.items()}; s.to = {a: [M[f'goose to {a} {i}'] for i in range(6)] for a in s.POSED}
        for f in F:
            taken = set()
            for i in range(f['n']):
                j = i * len(f['spots']) // f['n']; taken.add(j); q = f['spots'][j]; b = dict(o=bpy.data.objects[f'Goose {k}'], f=f, taken=taken, spot=j, last=j, x=q[0], y=q[1], z=q[2], face=k * 2.4, act='swim' if f['water'] else 'stand', turn=0., ph=s.R.random(), v=0., going=False, hurry=False); s.rest(b); b['t'] *= s.R.random(); s.birds.append(b); k += 1
    def rest(s, b):
        x = s.R.random(); b['going'] = b['hurry'] = False
        for a, w, lo, hi in s.NEXT[b['f']['water']]:
            x -= w; b['want'] = a; b['t'] = s.R.uniform(lo, hi)
            if x <= 0: return
    def crowded(s, b, q):
        """Would the way there cross another bird, or the way that bird is going?"""
        for o in s.birds:
            if o is b or o['f'] is not b['f'] or math.dist((o['x'], o['y']), (b['x'], b['y'])) < .75: continue
            t = o['f']['spots'][o['spot']]
            for i in range(9):
                x, y = b['x'] + (q[0] - b['x']) * i / 8, b['y'] + (q[1] - b['y']) * i / 8; dx, dy = t[0] - o['x'], t[1] - o['y']; k = max(0, min(1, ((x - o['x']) * dx + (y - o['y']) * dy) / (dx * dx + dy * dy + 1e-9)))
                if math.hypot(x - o['x'] - dx * k, y - o['y'] - dy * k) < .75: return True
        return False
    def go(s, b, scare=None, squeeze=False):
        S = b['f']['spots']; best = None; x, y = b['x'], b['y']
        for k in b['f']['links'][b['spot']]:
            if k in b['taken'] or not squeeze and s.crowded(b, S[k]): continue
            q = S[k]; l = math.dist(q[:2], (x, y)); w = s.R.random() * 6 - l * .4
            if scare: e = math.dist((x, y), scare) + 1e-6; w = math.dist(q[:2], scare) + 2 * ((q[0] - x) * (x - scare[0]) + (q[1] - y) * (y - scare[1])) / (l + 1e-6) / e
            if best is None or w > best[0]: best = (w, k)
        if not best and scare and not squeeze: return s.go(b, scare, True)        # hemmed in: slip past the others
        if not best: b['t'] = 2.; return
        b['taken'].discard(b['spot']); b['last'] = b['spot']; b['spot'] = best[1]; b['taken'].add(best[1]); b['going'] = True; b['hurry'] = bool(scare); b['want'] = 'swim' if b['f']['water'] else 'walk'
    def step(s, dt, p):
        for b in s.birds:
            d = math.dist((b['x'], b['y']), (p.x, p.y)); wet = b['f']['water']
            if d > 110: continue
            if not b['going']:
                b['t'] -= dt
                if d < (1.8 if b['act'] == 'sleep' else 2.8): s.go(b, (p.x, p.y))
                elif b['t'] < 0: s.go(b) if b['act'] == 'sleep' or s.R.random() < .8 else s.rest(b)
            elif not b['hurry'] and d < 2.4:                       # already strolling: hurry on, or turn back if that way leads to you
                b['hurry'] = True
                if math.dist(b['f']['spots'][b['spot']][:2], (p.x, p.y)) < d and b['last'] not in b['taken']: b['taken'].discard(b['spot']); b['taken'].add(b['last']); b['spot'], b['last'] = b['last'], b['spot']
            # change posture by way of standing (or floating), through the in-between models
            a, w = b['act'], b['want']; me = None; rate = dt / (1. if 'sleep' in (a, w) else .6)
            if a != w and a in s.POSED or a == w and a in s.POSED and b['turn'] < 1:
                b['turn'] += rate if a == w else -rate
                if b['turn'] <= 0: b['act'] = 'swim' if wet else 'stand'; b['turn'] = 0.; b['ph'] = 0.
                elif b['turn'] < 1: me = s.to[a][min(5, int(b['turn'] * 6))]
                else: b['ph'] = 0.
            elif a != w: b['act'] = w; b['ph'] = 0. if w in s.POSED else b['ph']; b['turn'] = .01 if w in s.POSED else 1.
            a = b['act']
            if b['going'] and a in ('walk', 'swim'):
                q = b['f']['spots'][b['spot']]; dx, dy = q[0] - b['x'], q[1] - b['y']; l = math.hypot(dx, dy)
                if l < .05: b['v'] = 0.; s.rest(b)
                else:
                    t = math.remainder(math.atan2(-dx, dy) - b['face'], 2 * math.pi); m = dt * (3.4 if b['hurry'] else 1.9); b['face'] += max(-m, min(m, t)); v = 0. if abs(t) > .35 else (.62 if b['hurry'] else .3) if wet else (1.05 if b['hurry'] else .36); v = min(v, l * 3 + .04)
                    b['v'] += max(-1.4 * dt, min(1.4 * dt, v - b['v'])); k = min(b['v'] * dt, l); b['x'] += dx / l * k; b['y'] += dy / l * k
                    if not wet: b['z'] = s.floor(Vector((b['x'], b['y'], b['z']))) or b['z']
            n, sec = s.LOOP[a]; b['ph'] = (b['ph'] + dt * (max(b['v'], .22) / .42 if a == 'walk' else (1 + 2 * b['v']) / sec if a == 'swim' else 1 / sec)) % 1.; me = me or s.mesh[a][int(b['ph'] * n) % n]; o = b['o']
            if o.data != me: o.data = me
            o.location = (b['x'], b['y'], WATER - .265 if wet else b['z']); o.rotation_euler = (0, 0, b['face'])
# name: metres per full cycle (as in make_person.py), used up to this speed
GAITS = dict(walk=(1.36, 1.8), brisk=(1.72, 2.9), jog=(2.35, 5.5), run=(4.3, 1e9))
def gait(v): return next(n for n, (_, top) in GAITS.items() if v < top)
class Folk:
    """Swimmers, people exercising and sitting in the Centre for Active Living.  Every posture becomes a model the first time it is needed."""
    # frames in the movement, models made from it, seconds it takes
    LOOP = dict(idle=(120, 8, 4.), walk=(30, 15, 1.), brisk=(30, 15, 1.), jog=(30, 15, 1.), run=(30, 15, 1.), sit=(180, 15, 6.), swim=(44, 22, 1.5), tread=(60, 15, 2.), stand_water=(90, 18, 3.), bike=(30, 15, 1.), row=(60, 20, 2.), curl=(90, 22, 3.), squat=(100, 20, 3.3), press=(80, 16, 2.7), yoga=(480, 48, 16.))
    TONES = ((.44, .26, .17), (.60, .38, .27), (.24, .13, .08), (.52, .33, .22)); BRIGHT = ((.05, .12, .36), (.42, .04, .06), (.03, .27, .27), (.55, .22, .03), (.30, .06, .26), (.05, .05, .06), (.52, .50, .46), (.10, .28, .08)); HAIR = ((.02, .015, .012), (.09, .045, .02), (.35, .33, .31), (.22, .12, .04)); CAPS = ((.6, .6, .58), (.05, .14, .45), (.6, .35, .03), (.5, .05, .08))
    def __init__(s):
        D = json.loads(bpy.data.texts['centre.json'].as_string()); s.water = D['centre']['water']; s.pools = D['pools']; R = random.Random(31); s.folk = []; have = {o.name: o for o in bpy.data.collections['People'].objects}
        for i, f in enumerate(D['folk']): s.folk.append(s.one(f'Person {i}', f, R, have))
        s.you = s.one('Swimmer', dict(act='swim', wear='swim', x=0, y=0, z=0, face=0), random.Random(4), have); s.you['o'].hide_viewport = True
    def one(s, name, f, R, have):
        kind = 'casual' if f['wear'] == 'street' else 'active'; c = s.outfit(f['wear'], R); q = dict(f=f, kind=kind, ph=f.get('step', R.random()), at=f.get('at', 0.), rate=f.get('rate', R.uniform(.9, 1.1)), size=R.uniform(.94, 1.03), face=f['face'])
        if name in have: q['o'] = have[name]; return q
        o = q['o'] = bpy.data.objects.new(name, s.model(kind, s.act(q)[0], 0)); bpy.data.collections['People'].objects.link(o); o.scale = (q['size'],) * 3
        for slot in o.material_slots:
            n = slot.material.name.split(' ')[-1]; col = c.get(n)
            if col: k = f"{kind} {n} {' '.join(f'{v:.2f}' for v in col)}"; m = bpy.data.materials.get(k) or s.dye(slot.material, k, col); slot.link = 'OBJECT'; slot.material = m
        return q
    def dye(s, m, name, col): m = m.copy(); m.name = name; next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (*col, 1); return m
    def outfit(s, wear, R):
        t = R.choice(s.TONES); c = dict(skin=t, face=t, hair=R.choice(s.HAIR), top=R.choice(s.BRIGHT), shorts=s.BRIGHT[R.choice((0, 2, 5, 5))], jeans=R.choice(((.035, .055, .105), (.05, .05, .055), (.22, .18, .12))))
        if wear == 'swim': c |= dict(shoes=t, soles=t, shorts=c['top'], hair=R.choice(s.CAPS) if R.random() < .6 else c['hair'])
        if wear == 'guard': c |= dict(top=(.55, .03, .03), shorts=(.04, .05, .09))
        return c
    def model(s, kind, act, i, make=True):
        """The figure in one posture, or None if it is not ready and may not be made now."""
        n = f'{kind} {act} {i}'; me = bpy.data.meshes.get(n)
        if me or not make: return me
        rig, body = bpy.data.objects['Rig ' + kind], bpy.data.objects['Body ' + kind]; N, k, _ = s.LOOP[act]; rig.pose.apply_pose_from_action(bpy.data.actions[f'{kind} {act}'], evaluation_time=1 + N * i / k); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(body.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.name = n; return me
    def act(s, q):
        """Which movement this is, and how many times a second it repeats."""
        f = q['f']; a = f['act']
        if a == 'swim': return a, f.get('v', 1) / 2.1
        if a == 'walk': g = gait(f['v']); return g, f['v'] / GAITS[g][0]
        a = 'idle' if a == 'stand' else a; return a, q['rate'] / s.LOOP[a][2]
    def lap(s, q, dt):
        """There and back along x, keeping to one side each way."""
        f = q['f']; l = f['x1'] - f['x0']; q['at'] = (q['at'] + f['v'] * dt) % (2 * l); out = q['at'] < l; wet = f['act'] == 'swim'; side = .5 if wet else .35
        q['face'] += math.remainder((-1 if out else 1) * math.pi / 2 - q['face'], 2 * math.pi) * (1 - math.exp(-4 * dt)) if dt else (-1 if out else 1) * math.pi / 2 - q['face']; y = f['y'] - (.5 if wet else 0) + (-side if out else side); q['y'] = y if not dt else q['y'] + (y - q['y']) * (1 - math.exp(-6 * dt)); return Vector((f['x0'] + (q['at'] if out else 2 * l - q['at']), q['y'], s.water if wet else f['z']))
    def settle(s):
        for q in s.folk: f = q['f']; q['o'].location = s.lap(q, 0) if 'x0' in f else (f['x'], f['y'], f['z']); q['o'].rotation_euler = (0, 0, q['face'])
    def swimming(s, p): return abs(p.z - s.water) < .06 and any(s.inside(t, p) for t in s.pools)
    def inside(s, t, p):
        r = False
        for (ax, ay), (bx, by) in zip(t, t[1:] + t[:1]):
            if (ay > p.y) != (by > p.y) and p.x < (bx - ax) * (p.y - ay) / (by - ay) + ax: r = not r
        return r
    def step(s, dt, p):
        new = 2                                                     # models made per picture, so that nothing stutters
        for q in s.folk:
            f, o = q['f'], q['o']
            if math.hypot(o.location.x - p.x, o.location.y - p.y) > 45: continue
            a, rate = s.act(q); q['ph'] = (q['ph'] + dt * rate) % 1.; me = s.model(q['kind'], a, int(q['ph'] * s.LOOP[a][1]) % s.LOOP[a][1], False)
            if not me and new: new -= 1; me = s.model(q['kind'], a, int(q['ph'] * s.LOOP[a][1]) % s.LOOP[a][1])
            if me and o.data != me: o.data = me
            if 'x0' in f:
                if 'y' not in q: q['y'] = o.location.y
                o.location = s.lap(q, dt); o.rotation_euler = (0, 0, q['face'])
class Walker:
    """The visitor's movement: no windows or keys in here, so it can be tested on its own."""
    def __init__(s):
        s.p = Vector((16, 270, .1)); s.yaw = 2.55; s.pitch = -.10; s.face = s.yaw; s.vz = 0.; s.v = Vector((0, 0, 0)); s.dry = s.p.copy(); s.on = True; s.zoom = 3.6; s.first = False; s.t = 0.; s.now = 'idle'; s.fade = 1.; s.cam = 3.6; s.trees_at = None; s.near = {}; s.bvh = {}
        s.dg = bpy.context.evaluated_depsgraph_get(); s.obs = {}; ob = bpy.data.objects
        for o in ob:
            if o.name[:2] == 's_': B = o.bound_box; s.obs[o.name] = (o, min(c[0] for c in B), max(c[0] for c in B), min(c[1] for c in B), max(c[1] for c in B))
        s.wall = s._tree(ob['barriers']); s.shore = json.loads(bpy.data.texts['lake.json'].as_string()); s.cells = {tuple(map(int, k.split(','))): v for k, v in json.loads(bpy.data.texts['trees.json'].as_string()).items()}; s.trunks = [(q[1], q[2], q[7], q[0]) for v in s.cells.values() for q in v]; s.full = {}; s.blocks = []
        for o in ob:
            if o.type == 'MESH' and (o.name[:2] in ('s_', 'd_') or o.name[:6] in ('trees ', 'shrubs')): B = o.bound_box; s.blocks.append((o, (B[0][0] + B[6][0]) / 2, (B[0][1] + B[6][1]) / 2, min(60, math.hypot(B[6][0] - B[0][0], B[6][1] - B[0][1]) / 2)))
        s.rig, s.camera = ob['Rig'], ob['Follow camera']; s.settle(); s.flock = Flock(s.floor); s.folk = Folk(); s.tall = 1.62; s.wet = False
    def lake(s, q):
        """Is this spot inside the lake?  Hollows and ditches elsewhere may be just as low, but they are dry."""
        r = False; L = s.shore
        for (ax, ay), (bx, by) in zip(L, L[1:] + L[:1]):
            if (ay > q.y) != (by > q.y) and q.x < (bx - ax) * (q.y - ay) / (by - ay) + ax: r = not r
        return r
    def deep(s, q, z): return z < WATER - .25 and s.lake(q)
    def _tree(s, o): me = o.data; me.calc_loop_triangles(); return BVHTree.FromPolygons([v.co[:] for v in me.vertices], [t.vertices[:] for t in me.loop_triangles], epsilon=1e-4)
    def trees(s, q):
        out = [s.wall]; m = 5.
        for k, (o, x0, x1, y0, y1) in s.obs.items():
            if x0 - m < q.x < x1 + m and y0 - m < q.y < y1 + m:
                if k not in s.bvh: s.bvh[k] = s._tree(o)
                out.append(s.bvh[k])
        return out
    def ray(s, a, d, l):
        best = None
        for t in s.trees(a):
            h = t.ray_cast(a, d, l)
            if h[0] is not None and (best is None or h[3] < best[3]): best = h
        return best
    def floor(s, q, up=STEP, down=6.):
        # a ray that runs exactly down the seam between two triangles can miss both, so look again a hair to the side
        for o in ((0, 0), (.017, .011), (-.013, .019)):
            h = s.ray(q + Vector((*o, up)), DOWN, up + down)
            if h: return h[0].z
        return None
    def settle(s): z = s.floor(s.p, 2.5, 8); s.p.z = z if z is not None else s.p.z; s.dry = s.p.copy()
    def go(s, d, slide=True):
        """One small step; slides along whatever is in the way."""
        for _ in range(3):
            l = d.length
            if l < 1e-5: return
            n = d / l; side = Vector((-n.y, n.x, 0)); hit = None
            for h in (.5, 1.1, 1.6):
                for o in (0, R * .8, -R * .8):
                    r = s.ray(s.p + UP * h + side * o, n, l + R)
                    if r and abs(r[1].z) < .75 and (hit is None or r[3] < hit[3]): hit = r
            if not hit: break
            w = Vector((hit[1].x, hit[1].y, 0)); w = -n if w.length < .01 else w.normalized(); w = -w if w.dot(n) > 0 else w; d = d - w * d.dot(w) + w * max(0, R * .8 - hit[3]) * .3
        else: return
        q = s.p + d
        for x, y, r, _ in s.close:
            e = Vector((q.x - x, q.y - y, 0)); g = r + R
            if e.length < g: q += (e.normalized() if e.length > .001 else Vector((1, 0, 0))) * (g - e.length)
        q.x = max(-392, min(412, q.x)); q.y = max(-512, min(432, q.y)); z = s.floor(q)
        if z is None: return
        if s.deep(q, z):                                               # follow the shore instead of wading in
            if slide:
                for k in (.35, .7, 1.05, 1.4):
                    for g in (k, -k):
                        c, n = math.cos(g), math.sin(g); e = Vector((d.x * c - d.y * n, d.x * n + d.y * c, 0)) * c; x, y = s.p.x, s.p.y; s.go(e, False)
                        if (s.p.x, s.p.y) != (x, y): return
            return
        s.p.x, s.p.y = q.x, q.y
    def step(s, move, run, jump, dt):
        want = Vector((move[0], move[1], 0)); want = want.normalized() * ((2.4 if run else 1.4) if s.wet else RUN if run else WALK) if want.length > .01 else want; c, k = math.cos(s.yaw), math.sin(s.yaw); want = Vector((want.x * c - want.y * k, want.x * k + want.y * c, 0)); s.push(want, jump, dt)
    def push(s, want, jump, dt):
        if s.trees_at is None or (s.p - s.trees_at).length > 4: s.trees_at = s.p.copy(); s.close = [t for t in s.trunks if abs(t[0] - s.p.x) < 8 and abs(t[1] - s.p.y) < 8]; s.sharpen()
        s.v = s.v.lerp(want, 1 - math.exp(-9 * dt)); d = s.v * dt; n = max(1, math.ceil(d.length / .12))
        for _ in range(n): s.go(d / n)
        z = s.floor(s.p); z = -9 if z is None else z
        if jump and s.on and not s.wet: s.vz = 3.5; s.on = False
        if s.on and s.p.z - z < .45: s.p.z = z
        else:
            s.on = False; s.vz -= 10.5 * dt; s.p.z += s.vz * dt
            if s.p.z <= z and s.vz < 0: s.p.z = z; s.vz = 0; s.on = True
        if s.p.z < WATER - .3 and s.lake(s.p) or s.p.z < -8: s.p = s.dry.copy(); s.vz = 0
        elif s.on: s.dry = s.p.copy()
        s.wet = s.on and s.folk.swimming(s.p)                       # the surface of a pool carries you
    detail = 5.
    def sharpen(s):
        """Full trees in the blocks around the walker, simple ones further off."""
        D, C = bpy.data, 40.; want = {k for k in s.cells if max(k[0] * C - s.p.x, s.p.x - (k[0] + 1) * C, k[1] * C - s.p.y, s.p.y - (k[1] + 1) * C) < s.detail}
        if want == set(s.full): return
        # only what stands nearby casts shadows: distant ones cost far more than they show
        for o, x, y, r in s.blocks:
            v = math.hypot(x - s.p.x, y - s.p.y) - r < 60
            if o.visible_shadow != v: o.visible_shadow = v
        nil = D.meshes['nothing']; free = []
        for k in set(s.full) - want: free += s.full.pop(k); D.objects[f'trees {k[0]},{k[1]}'].data = D.meshes[f'trees {k[0]},{k[1]}']
        free += [o for o in D.objects if o.name.startswith('full tree') and o.data == nil]; free = list(dict.fromkeys(free))
        for k in want - set(s.full):
            D.objects[f'trees {k[0]},{k[1]}'].data = nil; s.full[k] = []
            for n, x, y, z, rot, size, tint, _ in s.cells[k]:
                o = free.pop() if free else D.objects.new('full tree', nil)
                if not o.users_collection: D.collections['Trees'].objects.link(o)
                o.data = D.meshes[n + '_0']; o.location = (x, y, z); o.rotation_euler = (0, 0, rot); o.scale = (size,) * 3; o.color = (*tint, 1); s.full[k].append(o)
        for o in free: o.data = nil
    def relax(s):
        """Put the simple trees back, so a file saved afterwards is as it was."""
        for k in s.full: bpy.data.objects[f'trees {k[0]},{k[1]}'].data = bpy.data.meshes[f'trees {k[0]},{k[1]}']
        for o in [o for o in bpy.data.objects if o.name.startswith('full tree')]: bpy.data.objects.remove(o)
        for o, *_ in s.blocks: o.visible_shadow = True
        s.full = {}; s.trees_at = None
    def show(s, dt):
        s.flock.step(dt, s.p); s.folk.step(dt, s.p)
        v = Vector((s.v.x, s.v.y)).length; now = 'idle' if v < .25 else gait(v)
        if v > .3: a = math.atan2(-s.v.x, s.v.y); s.face += math.remainder(a - s.face, 2 * math.pi) * (1 - math.exp(-9 * dt))
        if now != s.now: s.now = now; s.fade = 0.
        N = Folk.LOOP[now][0]; s.t = (s.t + dt * (.25 if now == 'idle' else v / (2.1 if s.wet else GAITS[now][0]))) % 1.; s.fade = min(1, s.fade + dt * 5); rig = s.rig
        # blend from the last pose so changes of pace are smooth
        old = {b.name: (b.rotation_quaternion.copy(), b.location.copy()) for b in rig.pose.bones} if s.fade < 1 else None
        rig.pose.apply_pose_from_action(bpy.data.actions[now], evaluation_time=1 + s.t * N)
        if old:
            k = 1 - math.exp(-14 * dt)
            for b in rig.pose.bones: q, l = old[b.name]; b.rotation_quaternion = q.slerp(b.rotation_quaternion, k); b.location = l.lerp(b.location, k)
        rig.location = s.p; rig.rotation_euler = (0, 0, s.face); body = bpy.data.objects['Body']; body.hide_viewport = s.first or s.wet; you = s.folk.you['o']; you.hide_viewport = s.first or not s.wet; s.tall += ((.35 if s.first else .7) * s.wet + 1.62 * (not s.wet) - s.tall) * (1 - math.exp(-5 * dt)); e = Euler((math.pi / 2 + s.pitch, 0, s.yaw)); b = e.to_matrix(); eye = s.p + UP * s.tall
        if s.wet: a = 'swim' if v > .25 else 'tread'; me = s.folk.model('active', a, int(s.t * s.folk.LOOP[a][1]) % s.folk.LOOP[a][1]); you.data = me; you.location = s.p; you.rotation_euler = (0, 0, s.face)
        if s.first: s.camera.location = eye
        else:
            pivot = eye + Vector((math.cos(s.yaw), math.sin(s.yaw), 0)) * .28; d = (b @ Vector((0, .12, s.zoom))).normalized(); h = s.ray(pivot, d, s.zoom + .25); l = max(.7, h[3] - .25) if h else s.zoom; s.cam = min(l, s.cam + (l - s.cam) * (1 - math.exp(-4 * dt))); s.camera.location = pivot + d * s.cam; s.camera.location.z = max(s.camera.location.z, WATER + .25)
        s.camera.rotation_euler = e

class MINORU_OT_walk(bpy.types.Operator):
    """Walk through the park"""
    bl_idname = 'minoru.walk'; bl_label = 'Walk in the park'
    KEYS = dict(W='f', UP_ARROW='f', S='b', DOWN_ARROW='b', A='l', LEFT_ARROW='l', D='r', RIGHT_ARROW='r')
    live = None
    def invoke(s, c, e):
        s.w = Walker(); MINORU_OT_walk.live = s; s.held = set(); s.run = s.jump = False; s.last = time.perf_counter(); s.frames = 0; s.area = c.area; sp = c.space_data; r3 = sp.region_3d; s.keep = (sp.overlay.show_overlays, sp.show_gizmo, sp.shading.type, r3.view_perspective); sp.overlay.show_overlays = False; sp.show_gizmo = False; sp.shading.type = 'RENDERED'; sp.camera = s.w.camera; r3.view_perspective = 'CAMERA'; r3.view_camera_zoom = 29; r3.view_camera_offset = (0, 0); s.w.rig.hide_set(True); s.fit(c); E = c.scene.eevee; s.eevee = (E.shadow_resolution_scale, c.scene.render.preview_pixel_size); E.shadow_resolution_scale = .25; s.slow = 0.; c.window.cursor_modal_set('NONE'); s.mid = None; s.timer = c.window_manager.event_timer_add(1 / 60, window=c.window); c.window_manager.modal_handler_add(s); c.workspace.status_text_set('WASD walk   Shift run   Space hop   Mouse look   Wheel zoom   V view   Esc stop'); return {'RUNNING_MODAL'}
    def fit(s, c):
        """Give the camera the shape of the window so the picture fills it."""
        r = next(r for r in s.area.regions if r.type == 'WINDOW'); S = c.scene.render; s.res = (S.resolution_x, S.resolution_y); S.resolution_x, S.resolution_y = max(4, r.width), max(4, r.height); s.reg = r
    def modal(s, c, e):
        if e.type == 'ESC' and e.value == 'PRESS': return s.stop(c)
        if e.type in s.KEYS: (s.held.add if e.value != 'RELEASE' else s.held.discard)(s.KEYS[e.type])
        elif e.type in ('LEFT_SHIFT', 'RIGHT_SHIFT'): s.run = e.value != 'RELEASE'
        elif e.type == 'SPACE' and e.value == 'PRESS' and not e.is_repeat: s.jump = True
        elif e.type == 'V' and e.value == 'PRESS' and not e.is_repeat: s.w.first = not s.w.first
        elif e.type == 'WHEELUPMOUSE': s.w.zoom = max(1.6, s.w.zoom - .35)
        elif e.type == 'WHEELDOWNMOUSE': s.w.zoom = min(9, s.w.zoom + .35)
        elif e.type == 'MOUSEMOVE':
            if s.mid: dx, dy = e.mouse_x - s.mid[0], e.mouse_y - s.mid[1]; s.w.yaw -= dx * .0022; s.w.pitch = max(-1.2, min(1.1 if s.w.first else .5, s.w.pitch + dy * .0022))
            s.mid = (e.mouse_x, e.mouse_y); m = (s.reg.x + s.reg.width // 2, s.reg.y + s.reg.height // 2)
            if abs(e.mouse_x - m[0]) > s.reg.width * .3 or abs(e.mouse_y - m[1]) > s.reg.height * .3: c.window.cursor_warp(*m); s.mid = m
        elif e.type == 'WINDOW_DEACTIVATE': s.held.clear(); s.run = False
        elif e.type == 'TIMER':
            t = time.perf_counter(); dt = min(.1, t - s.last)
            if dt < .008: return {'RUNNING_MODAL'}
            s.last = t; s.frames += 1; s.slow = max(0, s.slow + (dt if dt > .045 else -dt))
            if s.slow > 2.5 and c.scene.render.preview_pixel_size == 'AUTO': c.scene.render.preview_pixel_size = '2'       # keep it moving on modest graphics
            s.w.step((('r' in s.held) - ('l' in s.held), ('f' in s.held) - ('b' in s.held)), s.run or e.shift, s.jump, dt); s.jump = False; s.w.show(dt); s.area.tag_redraw()
        return {'RUNNING_MODAL'}
    def stop(s, c):
        sp = s.area.spaces.active; sp.overlay.show_overlays, sp.show_gizmo, sp.shading.type, _ = s.keep; c.scene.render.resolution_x, c.scene.render.resolution_y = s.res; c.scene.eevee.shadow_resolution_scale, c.scene.render.preview_pixel_size = s.eevee; c.window_manager.event_timer_remove(s.timer); c.window.cursor_modal_restore(); c.workspace.status_text_set(None); bpy.data.objects['Body'].hide_viewport = False; bpy.data.objects['Swimmer'].hide_viewport = True; s.w.relax(); MINORU_OT_walk.live = None; return {'FINISHED'}
class MINORU_PT_walk(bpy.types.Panel):
    bl_label = 'Minoru Park'; bl_idname = 'MINORU_PT_walk'; bl_space_type = 'VIEW_3D'; bl_region_type = 'UI'; bl_category = 'Walk'
    def draw(s, c):
        s.layout.operator('minoru.walk', icon='PLAY')
        for t in ('W A S D  walk', 'Shift  run', 'step into a pool to swim', 'Space  hop', 'Mouse  look', 'Wheel  zoom', 'V  change view', 'Esc  stop'): s.layout.label(text=t)
def register():
    for k in (MINORU_OT_walk, MINORU_PT_walk): bpy.utils.register_class(k)
def begin():
    w = bpy.context.window_manager.windows[0]; a = max((a for a in w.screen.areas if a.type == 'VIEW_3D'), key=lambda a: a.width * a.height)
    if not w.screen.show_fullscreen:
        with bpy.context.temp_override(window=w, area=a): bpy.ops.screen.screen_full_area(use_hide_panels=True)
        return .4
    a = next(a for a in w.screen.areas if a.type == 'VIEW_3D'); r = next(r for r in a.regions if r.type == 'WINDOW')
    with bpy.context.temp_override(window=w, area=a, region=r): bpy.ops.minoru.walk('INVOKE_DEFAULT')
if __name__ == '__main__':
    register()
    if not bpy.app.background: bpy.app.timers.register(begin, first_interval=1.)
