"""One picture of the whole site for the game: height, where grass grows, woodland, and shade from trees and buildings."""
import os, json, math, numpy as np, bpy
import layout as L, ground as G, pieces as P
STEP = .4; SUN = json.load(open(os.path.join(P.GAME, 'assets', 'skies', 'kloofendal_48d_partly_cloudy_puresky.json')))['dir']
def squeeze(path):
    """Store the picture with lossless ZIP compression; Blender writes it uncompressed."""
    import OpenImageIO as oi
    b = oi.ImageBuf(path); b.read(0, 0, True, oi.FLOAT); b.specmod().attribute('compression', 'zip'); assert b.write(path + '.tmp.exr'), b.geterror(); del b; os.replace(path + '.tmp.exr', path)
def save(plants, z, V2, T):
    nx, ny = int((L.X1 - L.X0) / STEP), int((L.Y1 - L.Y0) / STEP); X, Y = L.X0 + (np.arange(nx) + .5) * STEP, L.Y0 + (np.arange(ny) + .5) * STEP; cls = np.zeros((ny, nx), int); shade = np.ones((ny, nx), np.float32); info = json.load(open(os.path.join(P.GAME, 'assets', 'trees.json')))
    def window(lo, hi): i0, i1 = max(0, int((lo[0] - L.X0) / STEP)), min(nx, int((hi[0] - L.X0) / STEP) + 2); j0, j1 = max(0, int((lo[1] - L.Y0) / STEP)), min(ny, int((hi[1] - L.Y0) / STEP) + 2); return i0, i1, j0, j1
    def paint(A, p, v, grow=0):
        q = np.asarray(p, float); i0, i1, j0, j1 = window(q.min(0), q.max(0))
        if i1 <= i0 or j1 <= j0: return
        gx, gy = np.meshgrid(X[i0:i1], Y[j0:j1]); k = G.within(np.column_stack([gx.ravel(), gy.ravel()]), q).reshape(gx.shape); A[j0:j1, i0:i1][k] = v
    for pr, c, p in sorted(G.shapes(), key=lambda s: s[0]): paint(cls, p, G.CLASS.index(c))
    import heroes
    for p, w, _ in heroes.DECKS:
        for q in G.strip(p, w + .5): paint(cls, q, 99)
    dx, dy = -SUN[0] / SUN[2], -SUN[1] / SUN[2]
    for i, t, p in L.buildings:
        if not L.near(p, 40): continue
        k = t['building']; h = float(str(t.get('building:levels', 2)).split(';')[0]) * 3 + .4; paint(cls, p, 99)
        for s in np.linspace(0, 1, max(3, int(h / 5))): paint(shade, [(x + dx * h * s, y + dy * h * s) for x, y in p], .08)
        for a, b in zip(p, p[1:] + p[:1]): paint(shade, G_ccw([a, b, (b[0] + dx * h, b[1] + dy * h), (a[0] + dx * h, a[1] + dy * h)]), .08)
    for n, x, y, zz, r, s, tint in plants:
        q = info['plants'].get(n + '_0')
        if not q: continue
        h, R = q['h'] * s, q['r'] * s; con = n[:3] in ('fir', 'ced', 'atl', 'seq', 'pin'); lo, hi = (.05, .95) if con else (.38, .92)
        for u in np.linspace(lo, hi, 7):
            rr = R * (1 - u) ** .8 * 1.1 if con else R * math.sqrt(max(.1, 1 - ((u - .62) / .42) ** 2)) * .95; cx, cy = x + dx * h * u, y + dy * h * u; i0, i1, j0, j1 = window((cx - rr, cy - rr), (cx + rr, cy + rr))
            if i1 > i0 and j1 > j0: gx, gy = np.meshgrid(X[i0:i1] - cx, Y[j0:j1] - cy); k = np.clip(1.25 - (gx ** 2 + gy ** 2) / max(rr, .3) ** 2, 0, 1); shade[j0:j1, i0:i1] *= 1 - .42 * k
    H = np.zeros((ny, nx), np.float32); step = 2                       # height, worked out coarsely then smoothed in between
    cx, cy = np.arange(0, nx + step, step), np.arange(0, ny + step, step); gx, gy = np.meshgrid(L.X0 + (cx + .5) * STEP, L.Y0 + (cy + .5) * STEP); h = G.height(np.column_stack([gx.ravel(), gy.ravel()])).reshape(gx.shape); fx, fy = np.arange(nx) / step, np.arange(ny) / step; ix, iy = fx.astype(int), fy.astype(int); tx, ty = (fx - ix)[None], (fy - iy)[:, None]; H = (h[np.ix_(iy, ix)] * (1 - tx) + h[np.ix_(iy, ix + 1)] * tx) * (1 - ty) + (h[np.ix_(iy + 1, ix)] * (1 - tx) + h[np.ix_(iy + 1, ix + 1)] * tx) * ty
    grass = (cls == 0).astype(np.float32); con = np.zeros((ny, nx), np.float32)
    for n, x, y, *_ in plants:
        if n[:3] in ('fir', 'ced', 'atl', 'seq', 'pin'):
            i0, i1, j0, j1 = window((x - 9, y - 9), (x + 9, y + 9))
            if i1 > i0 and j1 > j0: gx, gy = np.meshgrid(X[i0:i1] - x, Y[j0:j1] - y); con[j0:j1, i0:i1] += np.exp(-(gx ** 2 + gy ** 2) / 26)
    con = np.clip(con * 1.5 - .15, 0, 1); A = np.dstack([H, grass, con, shade]).astype(np.float32); im = bpy.data.images.new('site', nx, ny, alpha=True, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; im.pixels.foreach_set(A.ravel()); im.filepath_raw = os.path.join(P.GAME, 'world', 'site.exr'); im.file_format = 'OPEN_EXR'; im.save(); squeeze(im.filepath_raw); print('site map', nx, ny, round(float(shade.mean()), 2))
def G_ccw(p): return P.ccw(p)
