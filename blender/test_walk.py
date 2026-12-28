"""blender -b minoru-park.blend --python test_walk.py -- share of      walks every park path with the Blender walking code
   blender minoru-park.blend --enable-event-simulate --python test_walk.py -- window <folder>      presses real keys in a window"""
import bpy, sys, os, json, math, time
from mathutils import Vector
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import walk_in_blender as W
A = sys.argv[sys.argv.index('--') + 1:]
def paths(i, of):
    P = json.load(open(os.path.join(H, '..', 'game', 'world', 'park.json')))['paths']; w = W.Walker(); w.sharpen = lambda: None; bad = 0; km = 0
    for k, p in enumerate(P):
        if k % of != i: continue
        w.p = Vector((*p[0], .6)); w.settle(); w.v *= 0
        for g in p[1:]:
            start = w.p.copy(); km += math.dist(g, w.p[:2]) / 1000
            for side in (1, -1):                       # step round an obstacle on one side, then try the other
                w.p = start.copy(); left = 600 + int(math.dist(g, w.p[:2]) / 3.5 * 20 * 2.5); best = 1e9; still = turn = tries = 0
                while left:
                    left -= 1; d = Vector((g[0] - w.p.x, g[1] - w.p.y, 0))
                    if d.length < 1.1: break
                    still = 0 if d.length < best - .02 else still + 1; best = min(best, d.length)
                    if still > 8 and not turn: tries += 1; turn = min(10 + 4 * tries, 40); still = 0; best = 1e9; a = 1.45 * side; n = d.normalized(); aside = Vector((n.x * math.cos(a) - n.y * math.sin(a), n.x * math.sin(a) + n.y * math.cos(a), 0))
                    n = d.normalized()
                    if turn: turn -= 1; n = aside; still = 0; best = 1e9
                    w.push(n * 3.5, False, .05)
                if left: break
            if not left: bad += 1; print(f'FAIL path {k}: stuck at ({w.p.x:.1f}, {w.p.y:.1f}, {w.p.z:.2f}) going to {g}, last {d.length:.1f} m', 'height at goal', w.floor(Vector((*g, 2.5)))); break
    for k in range(i, 24, of):                    # walk at the lake from all round
        a = k * math.pi / 12; c = (-35, 322); w.p = Vector((c[0] + 62 * math.cos(a), c[1] + 40 * math.sin(a), 1)); w.settle()
        if w.p.z < -.5: continue
        for _ in range(260): w.push((Vector((*c, 0)) - Vector((w.p.x, w.p.y, 0))).normalized() * 5.2, False, .05)
        if w.p.z < -.7: bad += 1; print('FAIL in the lake', w.p)
    print(f'RESULT blender walk {i}: {km:.1f} km', 'PASS' if not bad else f'FAIL {bad}')
def window(out):
    W.register(); bpy.app.timers.register(W.begin, first_interval=1.); T = time.time(); st = dict(i=0, bad=[]); win = lambda: bpy.context.window_manager.windows[0]
    key = lambda k, v, **q: win().event_simulate(type=k, value=v, x=win().width // 2, y=win().height // 2, **q)
    draws = [0]; bpy.types.SpaceView3D.draw_handler_add(lambda: draws.__setitem__(0, draws[0] + 1), (), 'WINDOW', 'POST_PIXEL'); seen = {}
    if 'still' in sys.argv: W.Flock.step = lambda *a: None
    def shot(n):
        f = f'{out}/b_{n}.png'; bpy.ops.screen.screenshot(filepath=f); h = hash(open(f, 'rb').read()); print('note', n, 'drawn', draws[0], 'times, camera at', [round(v, 1) for v in bpy.data.objects['Follow camera'].matrix_world.translation]); sys.stdout.flush()
        if h in seen: st['bad'].append(f'picture {n} is the same as {seen[h]}: the view is frozen')
        seen[h] = n
    def tick():
        o = W.MINORU_OT_walk.live
        if not o and st['i'] < 12:
            if time.time() - T > 50: print('FAIL never started'); bpy.ops.wm.quit_blender()
            return .5
        w = o.w if o else None; i = st['i']; st['i'] += 1
        with bpy.context.temp_override(window=win()):
            if i == 0: return 7.                                   # materials settle
            if i == 1: w.p = Vector((-10, 0, .5)); w.settle(); w.yaw = w.face = 0.; w.trees_at = None; st['f'], st['t'] = o.frames, time.time(); st['p'] = w.p.copy(); key('W', 'PRESS'); return 4.
            if i == 2: st['fps'] = (o.frames - st['f']) / (time.time() - st['t']); d = (w.p - st['p']).length; shot('walk'); d > 4 or st['bad'].append(f'walked {d:.1f} m'); w.now in ('walk', 'brisk') or st['bad'].append('no walk pose'); key('LEFT_SHIFT', 'PRESS', shift=True); st['p'] = w.p.copy(); return 2.
            if i == 3: d = (w.p - st['p']).length; d > 6 or st['bad'].append(f'ran {d:.1f} m'); shot('run'); key('LEFT_SHIFT', 'RELEASE'); key('W', 'RELEASE'); return 1.
            if i == 4: st['y'] = w.yaw; o.mid = None; win().event_simulate(type='MOUSEMOVE', value='NOTHING', x=700, y=500); win().event_simulate(type='MOUSEMOVE', value='NOTHING', x=900, y=500); return .5
            if i == 5: abs(w.yaw - st['y']) > .2 or st['bad'].append('mouse does not turn'); key('V', 'PRESS'); key('V', 'RELEASE'); return 1.
            if i == 6: w.first or st['bad'].append('V'); shot('eyes'); key('V', 'PRESS'); key('V', 'RELEASE'); w.p = Vector((-113, 136.4, .3)); w.settle(); w.yaw = w.face = math.atan2(39, -23.4); w.trees_at = None; return 5.
            if i == 7: shot('chapel'); w.p = Vector((9, 313.2, .3)); w.settle(); w.yaw = w.face = math.atan2(29, -4.); return 5.
            if i == 8: shot('bridge'); w.p = Vector((-134.7, -253.2, .3)); w.settle(); w.yaw = w.face = 1.9; w.trees_at = None; return 5.
            if i == 9: shot('pools'); w.p = Vector((-144, -263, .3)); w.settle(); w.push(Vector((0, 0, 0)), False, .02); w.wet or st['bad'].append('does not swim'); w.yaw = w.face = 1.2; key('W', 'PRESS'); return 3.
            if i == 10: shot('swim'); key('W', 'RELEASE'); w.p = Vector((-93, -309, .3)); w.settle(); w.yaw = w.face = math.pi + .35; return 5.
            if i == 11: shot('gym'); key('ESC', 'PRESS'); return 1.
            W.MINORU_OT_walk.live is None or st['bad'].append('Esc does not stop')
        for b in st['bad']: print('FAIL', b)
        print(f"note {st['fps']:.0f} pictures a second"); print('RESULT blender window:', 'FAIL' if st['bad'] else 'PASS'); sys.stdout.flush(); bpy.ops.wm.quit_blender()
    bpy.app.timers.register(tick, first_interval=2.)
window(A[1]) if A[0] == 'window' else paths(int(A[0]), int(A[1]))
