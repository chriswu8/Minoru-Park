"""Paints the park's own surface pictures (asphalt, turf, brick, windows ...) with numbers only.   blender -b -P make_surfaces.py [-- names]"""
import os, sys, bpy, numpy as np
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'game', 'assets', 'tex'); N = 1024; G = np.random.default_rng(5)
Y, X = np.meshgrid(np.arange(N) / N, np.arange(N) / N, indexing='ij')
ONLY = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def noise(f0, f1=None, slope=1., seed=0):
    """Seamless noise between two spatial frequencies, about -1..1."""
    g = np.random.default_rng(seed + int(f0 * 7)); k = np.fft.fftfreq(N) * N; r = np.hypot(*np.meshgrid(k, k)); f1 = f1 or f0 * 3; a = np.where((r >= f0) & (r <= f1), 1 / np.maximum(r, 1) ** slope, 0); q = np.fft.ifft2(np.fft.fft2(g.normal(size=(N, N))) * a).real; return q / (q.std() * 2.2)
def save(name, rgb, h=None, rough=None, depth=1., linear=False):
    if ONLY and name not in ONLY: return
    def w(n, a, srgb):
        a = np.clip(a, 0, 1)
        if srgb: a = np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)
        im = bpy.data.images.new(n, N, N); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(np.dstack([a, np.ones((N, N))]).astype(np.float32).ravel()); im.filepath_raw = os.path.join(OUT, n + '.jpg'); im.file_format = 'JPEG'; im.save()
    w(name + '_diff', rgb if rgb.ndim == 3 else np.dstack([rgb] * 3), True)
    if h is not None:
        dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * depth, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * depth; n = np.dstack([-dx, -dy, np.ones((N, N))]); n /= np.linalg.norm(n, axis=2, keepdims=True); w(name + '_nor', n * .5 + .5, False)
    if rough is not None: w(name + '_arm', np.dstack([np.ones((N, N)), np.broadcast_to(rough, (N, N)), np.zeros((N, N))]), False)
def col(c, v): return np.asarray(c)[None, None] * np.asarray(v)[:, :, None]
def cells(nx, ny, off=0., seed=0):
    """Rows of rectangles: returns row, column, place inside (0..1) and a random number per rectangle."""
    r = np.floor(Y * ny).astype(int); x = X * nx + (r % 2) * off; c = np.floor(x).astype(int) % nx; return r, c, x % 1, (Y * ny) % 1, np.random.default_rng(seed).random((ny, nx))[r, c]
def edge(u, v, wu, wv): return np.clip(np.minimum(np.minimum(u, 1 - u) / wu, np.minimum(v, 1 - v) / wv), 0, 1)
s1, s2, s3 = noise(180, 500, .2, 1), noise(60, 200, .5, 2), noise(2, 14, 1.2, 3)
def stones(base, vary, warm, seed):
    g = noise(120, 480, 0., seed); k = np.clip(g, -.6, 1.4); return col(base, 1 + vary * k + .10 * s3 + .06 * s2) * (1 + warm * noise(90, 300, 0., seed + 1)[:, :, None] * np.array([1, .3, -.6]))
save('asphalt', stones((.072, .073, .077), .55, .10, 11), s1 + .4 * s2, .86 - .1 * np.clip(s1, 0, 1), 1.6); save('path', stones((.125, .121, .115), .42, .10, 21), s1 + .4 * s2, .88 - .1 * np.clip(s1, 0, 1), 1.4)
# poured concrete with joints every 1.5 m (picture covers 3 m)
r, c, u, v, k = cells(2, 2, 0, 4); e = edge(u, v, .012, .012); save('concrete', col((.40, .385, .355), (1 + .06 * s1 + .10 * s3 + .07 * (k - .5)) * (.45 + .55 * e)), e * 3 + .3 * s1, .82, 1.)
r, c, u, v, k = cells(10, 20, .5, 6); e = edge(u, v, .035, .07); save('pavers', col((.36, .33, .29), (1 + .10 * s1 + .08 * s3 + .28 * (k - .5)) * (.38 + .62 * e)), e * 2 + .3 * s1, .84, 1.2)
# artificial turf: short blades combed one way, dark crumb between
b = noise(150, 500, 0., 31); b2 = np.roll(b, 3, 0) * .5 + b * .5; save('turf', col((.050, .150, .040), 1 + .55 * b2 + .06 * s3) + col((.02, .035, .008), np.clip(b, 0, 2)), b2, .75, 1.6); save('green', col((.045, .125, .055), 1 + .3 * b2 + .05 * s3), b2, .8, 1.)
save('blue', col((.055, .095, .250), 1 + .30 * s1 + .07 * s3), s1, .80, 1.6); save('court', col((.045, .130, .360), 1 + .09 * s1 + .05 * s3), s1, .72, .7); save('courtgreen', col((.045, .140, .085), 1 + .09 * s1 + .05 * s3), s1, .72, .7); save('rubber', col((.36, .13, .05), 1 + .45 * s1 + .06 * s3), s1, .85, 1.4); save('clay', col((.33, .105, .045), 1 + .22 * s1 + .14 * s3), s1 + .5 * s2, .9, 1.2)
def brick(name, c0, spread, seed, mortar=(.42, .39, .34)):      # 1.8 m wide, 24 courses
    r, c, u, v, k = cells(8, 24, .5, seed); e = edge(u, v, .035, .105); t = np.random.default_rng(seed + 1).random((24, 8, 3))[r, c]; body = np.asarray(c0) * (1 + spread * (k[:, :, None] - .5) + .16 * (t - .5)) * (1 + .13 * s1 + .05 * s3)[:, :, None]; m = np.clip(e * 3, 0, 1)[:, :, None]; save(name, body * m + col(mortar, 1 + .1 * s1) * (1 - m), e * 2.2 + .35 * s1, .85, 1.5)
brick('brick_tan', (.42, .25, .135), .30, 41); brick('brick_red', (.27, .10, .065), .45, 43)
r, c, u, v, k = cells(1, 12, 0, 45); lap = v; save('clapboard', col((.80, .80, .77), (1 + .025 * s2 + .02 * s3 + .03 * (k - .5)) * (.55 + .45 * np.clip((1 - v) * 14, 0, 1))), lap * -5, .55, 2.)          # 12 boards in 1.5 m
r, c, u, v, k = cells(14, 12, .5, 47); e = edge(u, v, .05, .10); save('shingle', col((.135, .083, .052), (1 + .9 * (k - .5) + .2 * noise(8, 300, .4, 49) + .12 * s3) * (.35 + .65 * e)), e * 1.6 + (1 - v) * 1.5 + .4 * s1, .9, 1.4)
r, c, u, v, k = cells(5, 1, 0, 51); rib = np.exp(-((np.minimum(u, 1 - u)) / .035) ** 2); [save(n, col(q, 1 + .04 * s3 + .25 * rib - .25 * np.exp(-((u - .07) / .03) ** 2)), rib * 5, .42, 1.6) for n, q in (('seam_teal', (.17, .33, .30)), ('seam_brown', (.125, .070, .045)), ('seam_white', (.66, .67, .67)))]
save('render_white', col((.70, .69, .66), 1 + .05 * s1 + .05 * s3), s1 * .5, .85, .8); save('render_grey', col((.36, .36, .35), 1 + .06 * s1 + .06 * s3), s1 * .5, .85, .8); save('roofing', col((.30, .295, .285), 1 + .25 * s1 + .16 * s3), s1, .92, 1.)
def facade(name, wall, sill, glass_h, frame, balcony, seed, bays=4, floors=4, wall_k=.12):
    """Four window bays by four storeys (12.8 m by 12 m) with curtains, slabs and glass you can tell from the wall."""
    r, c, u, v, k = cells(bays, floors, 0, seed); g = np.random.default_rng(seed + 2); cur = g.random((floors, bays))[r, c]; side = g.random((floors, bays))[r, c]; win = (np.abs(u - .5) < .5 - wall_k) & (v > sill) & (v < sill + glass_h); mull = win & ((np.abs(u - .5) < .012) | (np.abs(np.abs(u - .5) - (.5 - wall_k)) < .014) | (np.abs(v - sill) < .012) | (np.abs(v - sill - glass_h) < .014)); gl = win & ~mull
    curtain = gl & (cur > .45) & (np.abs(u - .5) > .5 - wall_k - (.10 + .22 * side)); sky = .055 + .10 * (v - sill) / glass_h + .05 * (k - .5); A = np.asarray(wall) * (1 + .07 * s1 + .05 * s3)[:, :, None]; A = np.where(gl[:, :, None], np.array([.75, .95, 1.1]) * sky[:, :, None], A); A = np.where(curtain[:, :, None], np.array([.34, .32, .28]) * (1 + .22 * np.sin(u * 190))[:, :, None] * .7, A); A = np.where(mull[:, :, None], np.asarray(frame) * np.ones((N, N, 1)), A)
    slab = (v < .075); A = np.where(slab[:, :, None], np.array([.52, .51, .48]) * (1 + .06 * s1)[:, :, None], A); A *= np.where(~slab & (v > .93), .72, 1.)[:, :, None]
    if balcony: rail = (v < .40) & ~slab & (np.abs(u - .5) < .46); A = np.where(rail[:, :, None], A * .55 + np.asarray(balcony) * .45, A); A = np.where(((np.abs(v - .40) < .010) & (np.abs(u - .5) < .46))[:, :, None], .35, A)
    save(name, A, np.where(gl, 0, 1.) * 2 + slab * 1.5, np.where(gl & ~curtain, .12, .82), 1.)
facade('tower_brick', (.30, .155, .10), .32, .50, (.6, .6, .58), (.62, .61, .57), 61); facade('tower_white', (.60, .59, .56), .16, .72, (.12, .12, .13), (.32, .42, .43), 63, wall_k=.08); facade('tower_glass', (.20, .24, .26), .09, .84, (.16, .17, .18), None, 65, wall_k=.02); facade('office', (.44, .36, .28), .34, .42, (.10, .10, .10), None, 67, wall_k=.02); facade('house', (.52, .49, .43), .34, .42, (.72, .72, .70), None, 69, wall_k=.26); facade('shop', (.42, .40, .37), .10, .66, (.10, .10, .11), None, 71, floors=3, wall_k=.06)
# inside the Centre for Active Living: mosaic (2 m), large floor tiles (3 m) and flecked rubber (2 m)
r, c, u, v, k = cells(20, 20, 0, 71); e = edge(u, v, .07, .07); save('pooltile', col((.52, .74, .80), (1 + .16 * (k - .5) + .02 * s3) * (.72 + .28 * e)), e * 1.2, .35 + .4 * (1 - e), .8)
r, c, u, v, k = cells(5, 5, 0, 73); e = edge(u, v, .008, .008); save('floortile', col((.47, .46, .43), (1 + .07 * (k - .5) + .03 * s1 + .04 * s3) * (.55 + .45 * e)), e * 1.5, .55 + .3 * (1 - e), .8)
f = noise(90, 260, 0., 75); fl = np.clip((f - .95) * 5, 0, 1); save('gymfloor', col((.050, .052, .058), 1 + .2 * s1) + col((.10, .20, .30), fl), s1 * .4, .85, .8)
print('surfaces done')
