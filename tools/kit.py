"""kit.py - a small procedural modelling toolkit for Blender 5.x (no add-ons, no downloads).

Every scene in this portfolio is built with these helpers.  The ideas to learn:
  * emit()    turns plain vertex/face lists into an object (everything goes through it)
  * at()      moves/rotates everything built inside a `with` block
  * joined()  merges everything built inside a `with` block into one tidy object
  * stamp()   copies a tiny shape thousands of times into one mesh (roof tiles, pavers, leaves)
  * scatter() instances whole objects with Geometry Nodes (trees, grass, rocks)
"""
import bpy, math, random, os, contextlib
import numpy as np
from mathutils import Vector, Matrix, Euler

# ------------------------------------------------------------------ scene state
_M = [Matrix()]      # transform stack used by at()
_batch = []          # open joined() batches
_col = [None]        # current collection
PI = math.pi


def reset():
    """Empty the file and set shared render defaults."""
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    for ms in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras):
        for m in list(ms):
            ms.remove(m)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    c = s.cycles
    c.device = 'CPU'
    c.samples = 160
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.02
    c.use_denoising = True
    try:
        c.denoiser = 'OPENIMAGEDENOISE'
    except TypeError as e:
        print('denoiser:', e)
    c.max_bounces = 10
    c.transparent_max_bounces = 24
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 6
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    s.render.resolution_x, s.render.resolution_y = 1920, 1080
    random.seed(1)


@contextlib.contextmanager
def group(name):
    """Put everything built inside into a named collection."""
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    old = _col[0]
    _col[0] = c
    yield c
    _col[0] = old


@contextlib.contextmanager
def at(x=0, y=0, z=0, rot=0, scale=1):
    """Build relative to a point; `rot` is degrees around Z."""
    _M.append(_M[-1] @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rot), 4, 'Z')
              @ Matrix.Scale(scale, 4))
    yield
    _M.pop()


@contextlib.contextmanager
def joined(name, bevel=0):
    """Merge everything built inside into one object (multi-material)."""
    b = dict(v=[], f=[], m=[], s=[], mats=[], inv=_M[-1].inverted())
    _batch.append(b)
    yield
    _batch.pop()
    if b['v']:
        _make(name, b['v'], b['f'], b['mats'], b['m'], b['s'], bevel, _M[-1])


def _make(name, v, f, mats, mi, smooth, bevel, M):
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    for m in mats:
        me.materials.append(m)
    if mi is not None:
        me.polygons.foreach_set('material_index', mi)
    me.polygons.foreach_set('use_smooth', smooth if isinstance(smooth, list) else [bool(smooth)] * len(me.polygons))
    me.update()
    o = bpy.data.objects.new(name, me)
    o.matrix_world = M
    (_col[0] or bpy.context.scene.collection).objects.link(o)
    if bevel:
        b = o.modifiers.new('Bevel', 'BEVEL')
        b.width, b.segments, b.limit_method, b.angle_limit = bevel, 2, 'ANGLE', math.radians(40)
        b.harden_normals = True
    return o


def emit(name, v, f, mat, smooth=False, bevel=0):
    """The one place geometry is created."""
    if isinstance(v, np.ndarray):
        v = v.tolist()
    if isinstance(f, np.ndarray):
        f = f.tolist()
    if _batch:
        b = _batch[-1]
        T = b['inv'] @ _M[-1]
        n = len(b['v'])
        b['v'] += [tuple(T @ Vector(p)) for p in v]
        b['f'] += [tuple(i + n for i in q) for q in f]
        if mat not in b['mats']:
            b['mats'].append(mat)
        b['m'] += [b['mats'].index(mat)] * len(f)
        b['s'] += [bool(smooth)] * len(f)
        return None
    return _make(name, v, f, [mat], None, smooth, bevel, _M[-1])


# ------------------------------------------------------------------ primitives
BOXF = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def box(name, a, b, mat, bevel=0.01):
    """Axis-aligned box between two corners."""
    (x0, x1), (y0, y1), (z0, z1) = [sorted(p) for p in zip(a, b)]
    c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, z0))
    v = [(x - c.x, y - c.y, z - c.z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    with at(*c):
        return emit(name, v, BOXF, mat, False, bevel)


def bar(name, p, q, w, h, mat, bevel=0.005):
    """Rectangular beam between any two 3D points (h is the 'up' size)."""
    p, q = Vector(p), Vector(q)
    d = (q - p).normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < .99 else Vector((0, 1, 0))
    s = d.cross(up).normalized() * w / 2
    u = s.cross(d).normalized() * h / 2
    v = [e + a * s + b * u for e in (p, q) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return emit(name, [tuple(x) for x in v], BOXF, mat, False, bevel)


def tube(name, pts, radii, mat, sides=10, cap=True):
    """Round tube through points; radii is a number or a list."""
    pts = [Vector(p) for p in pts]
    if not hasattr(radii, '__len__'):
        radii = [radii] * len(pts)
    v, f = [], []
    ref = Vector((0.13, 1, 0.07)).normalized()
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = d.cross(ref)
        if a.length < .05:
            a = d.cross(Vector((1, 0, 0)))
        a.normalize()
        b = d.cross(a)
        ref = -b if False else ref
        for k in range(sides):
            t = 2 * PI * k / sides
            v.append(tuple(p + (a * math.cos(t) + b * math.sin(t)) * radii[i]))
    for i in range(len(pts) - 1):
        for k in range(sides):
            j = (k + 1) % sides
            f.append((i * sides + k, i * sides + j, (i + 1) * sides + j, (i + 1) * sides + k))
    if cap:
        f += [tuple(reversed(range(sides))), tuple(range(len(v) - sides, len(v)))]
    return emit(name, v, f, mat, True)


def lathe(name, profile, mat, sides=32, smooth=True):
    """Spin (radius, z) pairs around Z - vases, lamps, bowls, columns."""
    v = [(r * math.cos(2 * PI * k / sides), r * math.sin(2 * PI * k / sides), z) for r, z in profile for k in range(sides)]
    f = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k)
         for i in range(len(profile) - 1) for k in range(sides)]
    return emit(name, v, f, mat, smooth)


def cyl(name, x, y, z0, z1, r, mat, sides=24, r2=None):
    r2 = r if r2 is None else r2
    b = min(.012, r * .2)
    with at(x, y, 0):
        return lathe(name, [(0, z0), (r - b, z0), (r, z0 + b), (r2, z1 - b), (r2 - b, z1), (0, z1)], mat, sides, sides > 8)


def cushion(name, a, b, mat, n=8, e=.28):
    """Soft, pillow-like box (superellipsoid)."""
    c = [(p + q) / 2 for p, q in zip(a, b)]
    h = [abs(q - p) / 2 for p, q in zip(a, b)]
    pw = lambda t: math.copysign(abs(t) ** e, t)
    v, f = [], []
    U, V = n * 4, n * 2
    for i in range(V + 1):
        ph = -PI / 2 + PI * i / V
        for k in range(U):
            th = 2 * PI * k / U
            v.append((c[0] + h[0] * pw(math.cos(ph)) * pw(math.cos(th)), c[1] + h[1] * pw(math.cos(ph)) * pw(math.sin(th)),
                      c[2] + h[2] * pw(math.sin(ph))))
    for i in range(V):
        for k in range(U):
            j = (k + 1) % U
            f.append((i * U + k, i * U + j, (i + 1) * U + j, (i + 1) * U + k))
    return emit(name, v, f, mat, True)


def prism(name, outline, z0, z1, mat, bevel=0.01):
    """Extrude a counter-clockwise 2D outline."""
    n = len(outline)
    v = [(x, y, z) for z in (z0, z1) for x, y in outline]
    f = [tuple(reversed(range(n))), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    return emit(name, v, f, mat, False, bevel)


def slab_hole(name, a, b, ha, hb, z0, z1, mat, bevel=0.01):
    """Rectangular slab a-b with a rectangular hole ha-hb."""
    with joined(name, bevel):
        box('s', (a[0], a[1], z0), (b[0], ha[1], z1), mat)
        box('s', (a[0], hb[1], z0), (b[0], b[1], z1), mat)
        box('s', (a[0], ha[1], z0), (ha[0], hb[1], z1), mat)
        box('s', (hb[0], ha[1], z0), (b[0], hb[1], z1), mat)


# ------------------------------------------------------------------ architecture
def glazing(name, p, q, z0, z1, panels, frame, glass, fw=.05, transom=None):
    """Window or glass wall from 2D point p to q, split into panels."""
    p, q = Vector((*p, 0)), Vector((*q, 0))
    d = q - p
    with joined(name + ' frame', .004):
        for i in range(panels + 1):
            c = p + d * i / panels
            n = d.normalized() * fw / 2
            c = c + (n if i == 0 else -n if i == panels else Vector())
            bar('m', c - n + Vector((0, 0, (z0 + z1) / 2)), c + n + Vector((0, 0, (z0 + z1) / 2)), .08, z1 - z0, frame)
        for z in [z0 + fw / 2, z1 - fw / 2] + ([transom] if transom else []):
            bar('r', p + Vector((0, 0, z)), q + Vector((0, 0, z)), .078, fw, frame)
    emit(name + ' glass', [(p.x, p.y, z0), (q.x, q.y, z0), (q.x, q.y, z1), (p.x, p.y, z1)], [(0, 1, 2, 3)], glass)


def wall(name, p, q, z0, z1, t, mat, openings=(), frame=None, glass=None, bevel=.008):
    """Wall from p to q.  openings = (start, end, bottom, top, panels) measured along the wall;
    panels=0 leaves a bare opening, panels>0 fills it with a window."""
    P, Q = Vector((*p, 0)), Vector((*q, 0))
    L = (Q - P).length
    d = (Q - P) / L
    seg = lambda u0, u1, a, b: (u1 - u0 > 1e-3 and b - a > 1e-3) and bar(
        'w', P + d * u0 + Vector((0, 0, (a + b) / 2)), P + d * u1 + Vector((0, 0, (a + b) / 2)), t, b - a, mat)
    with joined(name, bevel):
        u = 0
        for o in sorted(openings):
            seg(u, o[0], z0, z1)
            seg(o[0], o[1], z0, o[2])
            seg(o[0], o[1], o[3], z1)
            u = o[1]
        seg(u, L, z0, z1)
    for i, o in enumerate(openings):
        if len(o) > 4 and o[4]:
            a, b = P + d * o[0], P + d * o[1]
            glazing(f'{name} window {i+1}', a.xy, b.xy, o[2], o[3], o[4], frame, glass)


def railing_glass(name, p, q, z, glass, metal, h=1.05):
    emit(name + ' glass', [(*p, z), (*q, z), (*q, z + h), (*p, z + h)], [(0, 1, 2, 3)], glass)
    bar(name + ' rail', (*p, z + h), (*q, z + h), .04, .04, metal)


def pool(name, a, b, z, depth, tile, water, drop=.06):
    """Open basin plus a water surface."""
    (x0, x1), (y0, y1) = sorted((a[0], b[0])), sorted((a[1], b[1]))
    v = [(x, y, zz) for zz in (z - depth, z) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    emit(name + ' basin', v, [(0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], tile)
    emit(name + ' water', [(x, y, z - drop) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], [(0, 1, 2, 3)], water)


def stairs(name, x, y, z0, z1, width, run, n, mat, rot=0):
    """Solid stairs climbing along local +Y."""
    with at(x, y, 0, rot), joined(name, .008):
        for i in range(n):
            h = z0 + (z1 - z0) * (i + 1) / n
            box('st', (-width / 2, i * run, z0), (width / 2, (i + 1) * run + .02, h), mat)


BARREL = None


def _barrel(r=.09, l=.42, seg=6, lift=.03, flat=1.0):
    v = [(r * (1 - .12 * (1 - j)) * -math.cos(PI * k / seg), j * l, flat * r * math.sin(PI * k / seg) + lift * (1 - j)) for j in (0, 1) for k in range(seg + 1)]
    n = seg + 1
    f = [(k, k + 1, k + 1 + n, k + n) for k in range(seg)] + [tuple(range(n))]
    return np.array(v), f


def slope(name, a, b, c, d, mat, under, pitch=.2, row=.34, flat=1.0, thick=.12):
    """Tiled roof plane.  a->b is the eave, d->c the ridge (c may equal d for a hip triangle)."""
    a, b, c, d = map(Vector, (a, b, c, d))
    u = (b - a).normalized()
    n = u.cross((d + c) / 2 - (a + b) / 2).normalized()
    if n.z < 0:
        n = -n
    w = n.cross(u).normalized()
    if w.z < 0:
        w = -w
    H = (d - a).dot(w)
    L = (b - a).length
    du, cu = (d - a).dot(u), (c - a).dot(u)
    T = []
    for j in range(int(math.ceil(H / row))):
        t = (j + .3) * row / H
        lo, hi = du * t, L + (cu - L) * t
        for i in range(int(L / pitch) + 1):
            x = (i + .5) * pitch
            if lo - pitch * .2 <= x <= hi + pitch * .2:
                o = a + u * x + w * (j * row - .06) + n * .01
                T.append(Matrix((u, w, n)).transposed().to_4x4())
                T[-1].translation = o
    stamp(name + ' tiles', _barrel(pitch * .5, row * 1.25, flat=flat), T, mat, True)
    k = n * -thick
    v = [a, b, c, d, a + k, b + k, c + k, d + k]
    emit(name + ' deck', [tuple(p) for p in v], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], under)


def ridge(name, p, q, mat, r=.13):
    """Row of overlapping cap tiles along a ridge or hip line."""
    p, q = Vector(p), Vector(q)
    d = (q - p).normalized()
    s = d.cross(Vector((0, 0, 1))).normalized()
    n = s.cross(d)
    T = []
    for i in range(int((q - p).length / .36) + 1):
        m = Matrix((s, d, n)).transposed().to_4x4()
        m.translation = p + d * i * .36
        T.append(m)
    stamp(name, _barrel(r, .45), T, mat, True)


def hip_roof(name, x0, y0, x1, y1, z, rise, tile, under, ridge_mat=None, pitch=.2, flat=1.0, gablet=0):
    """Hipped tile roof over a rectangle (ridge along the longer side)."""
    W, D = x1 - x0, y1 - y0
    m = min(W, D) / 2 * (1 - gablet)
    zr = z + rise
    if W >= D:
        r0, r1 = Vector((x0 + m, (y0 + y1) / 2, zr)), Vector((x1 - m, (y0 + y1) / 2, zr))
    else:
        r0, r1 = Vector(((x0 + x1) / 2, y0 + m, zr)), Vector(((x0 + x1) / 2, y1 - m, zr))
    A, B, C, D_ = (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)
    kw = dict(mat=tile, under=under, pitch=pitch, flat=flat)
    if W >= D:
        slope(name + ' S', A, B, r1, r0, **kw); slope(name + ' N', C, D_, r0, r1, **kw)
        slope(name + ' E', B, C, r1, r1, **kw); slope(name + ' W', D_, A, r0, r0, **kw)
        hips = ((A, r0), (D_, r0), (B, r1), (C, r1))
    else:
        slope(name + ' E', B, C, r1, r0, **kw); slope(name + ' W', D_, A, r0, r1, **kw)
        slope(name + ' S', A, B, r0, r0, **kw); slope(name + ' N', C, D_, r1, r1, **kw)
        hips = ((A, r0), (B, r0), (C, r1), (D_, r1))
    up = Vector((0, 0, .05))
    for i, (p, q) in enumerate(hips):
        ridge(f'{name} hip {i}', Vector(p) + up, q + up, ridge_mat or tile)
    ridge(name + ' ridge', r0 + up * 1.5, r1 + up * 1.5, ridge_mat or tile, .15)


# ------------------------------------------------------------------ mass copying
def stamp(name, shape, mats44, mat, smooth=False):
    """Copy a small (verts, faces) shape to many transforms inside ONE mesh."""
    V, F = shape
    if not len(mats44):
        return
    V = np.asarray(V, float)
    A = np.array([np.array(m) for m in mats44])
    P = np.einsum('nij,vj->nvi', A[:, :3, :3], V) + A[:, None, :3, 3]
    k = len(V)
    f = [tuple(i + n * k for i in q) for n in range(len(A)) for q in F]
    return emit(name, P.reshape(-1, 3), f, mat, smooth)


def xf(loc, rot=(0, 0, 0), scale=1):
    s = scale if hasattr(scale, '__len__') else (scale,) * 3
    return Matrix.LocRotScale(Vector(loc), Euler(rot), Vector(s))


CUBE = ([(x - .5, y - .5, z) for z in (0, 1) for x, y in ((0, 0), (1, 0), (1, 1), (0, 1))], BOXF)


@contextlib.contextmanager
def prototypes():
    """Objects built here never render directly; use them with scatter()."""
    _M.append(Matrix())
    with group('Prototypes') as c:
        yield c
    _M.pop()
    bpy.context.view_layer.layer_collection.children['Prototypes'].exclude = True


def scatter(name, protos, P, rot=None, scale=None, seed=0, tilt=.06, index=None):
    """Instance objects on points with Geometry Nodes (cheap even for 50k copies)."""
    protos = [p for p in (protos if isinstance(protos, (list, tuple)) else [protos])]
    P = np.asarray(P, float).reshape(-1, 3)
    n = len(P)
    if n == 0:
        return
    rng = np.random.default_rng(seed)
    if rot is None:
        rot = np.column_stack([rng.normal(0, tilt, n), rng.normal(0, tilt, n), rng.uniform(0, 2 * PI, n)])
    if scale is None:
        scale = (.8, 1.25)
    if isinstance(scale, tuple):
        scale = rng.uniform(*scale, n)
    scale = np.broadcast_to(np.asarray(scale, float), (n,))
    src = bpy.data.collections.new('src ' + name)
    bpy.data.collections['Prototypes'].children.link(src)
    for p in protos:
        src.objects.link(p)
    me = bpy.data.meshes.new(name)
    me.from_pydata(P.tolist(), [], [])
    me.attributes.new('rot', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.asarray(rot, float).ravel())
    me.attributes.new('scl', 'FLOAT', 'POINT').data.foreach_set('value', scale)
    idx = rng.integers(0, len(protos), n) if index is None else index
    me.attributes.new('idx', 'INT', 'POINT').data.foreach_set('value', idx)
    o = bpy.data.objects.new(name, me)
    o.matrix_world = _M[-1]
    (_col[0] or bpy.context.scene.collection).objects.link(o)
    g = bpy.data.node_groups.new('Scatter ' + name, 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = lambda t: g.nodes.new(t)
    gi, go, ins, ci = N('NodeGroupInput'), N('NodeGroupOutput'), N('GeometryNodeInstanceOnPoints'), N('GeometryNodeCollectionInfo')
    ci.inputs['Collection'].default_value = src
    ci.inputs['Separate Children'].default_value = True
    ci.inputs['Reset Children'].default_value = True
    ins.inputs['Pick Instance'].default_value = True
    L = g.links.new
    L(gi.outputs[0], ins.inputs['Points'])
    L(ci.outputs[0], ins.inputs['Instance'])
    for a, ty, sock in (('rot', 'FLOAT_VECTOR', 'Rotation'), ('scl', 'FLOAT', 'Scale'), ('idx', 'INT', 'Instance Index')):
        na = N('GeometryNodeInputNamedAttribute')
        na.data_type = ty
        na.inputs['Name'].default_value = a
        L(na.outputs['Attribute'], ins.inputs[sock])
    L(ins.outputs[0], go.inputs[0])
    for i, nd_ in enumerate((gi, ci, ins, go)):
        nd_.location = (i * 220, 0)
    o.modifiers.new('Scatter', 'NODES').node_group = g
    return o


def points(x0, x1, y0, y1, n, height=None, mask=None, seed=0):
    """Random points in a rectangle, dropped on height(x,y) and filtered by mask(x,y)."""
    r = np.random.default_rng(seed)
    x, y = r.uniform(x0, x1, n), r.uniform(y0, y1, n)
    if mask is not None:
        k = mask(x, y)
        x, y = x[k], y[k]
    z = height(x, y) if height else np.zeros_like(x)
    return np.column_stack([x, y, np.broadcast_to(z, x.shape)])


def outside(*rects):
    """Mask that is True outside every (x0,y0,x1,y1) rectangle."""
    def m(x, y):
        k = np.ones(x.shape, bool)
        for a, b, c, d in rects:
            k &= ~((x > a) & (x < c) & (y > b) & (y < d))
        return k
    return m


# ------------------------------------------------------------------ noise + terrain
def _h(ix, iy, s):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + s * 1442695041) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffff) / 65535.


def vnoise(x, y, s=0):
    x, y = np.asarray(x, float), np.asarray(y, float)
    ix, iy = np.floor(x), np.floor(y)
    fx, fy = x - ix, y - iy
    u, v = fx ** 3 * (fx * (fx * 6 - 15) + 10), fy ** 3 * (fy * (fy * 6 - 15) + 10)
    a, b, c, d = _h(ix, iy, s), _h(ix + 1, iy, s), _h(ix, iy + 1, s), _h(ix + 1, iy + 1, s)
    return (a + (b - a) * u) * (1 - v) + (c + (d - c) * u) * v


def fbm(x, y, o=5, s=0, gain=.5):
    """Fractal noise, roughly 0..1."""
    t = a = 0
    amp = 1.
    x, y = np.asarray(x, float), np.asarray(y, float)
    for i in range(o):
        t = t + amp * vnoise(x, y, s + i * 7)
        a += amp
        amp *= gain
        x, y = (x * .8 - y * .6) * 2.03 + 11.3, (x * .6 + y * .8) * 2.03 - 7.1
    return t / a


def ridged(x, y, o=5, s=0):
    t = a = 0
    amp = 1.
    for i in range(o):
        t = t + amp * (1 - np.abs(2 * vnoise(x, y, s + i * 7) - 1)) ** 2
        a += amp
        amp *= .5
        x, y = (x * .8 - y * .6) * 2.03 + 11.3, (x * .6 + y * .8) * 2.03 - 7.1
    return t / a


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def terrain(name, x0, x1, y0, y1, nx, ny, height, mat, attrs=None):
    """Grid mesh from a vectorised height(x,y).  attrs = {name: rgba or value array function}."""
    X, Y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny))
    Z = height(X, Y)
    i = np.arange((nx - 1) * ny).reshape(ny, nx - 1)[:-1] if False else (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None]).ravel()
    F = np.column_stack([i, i + 1, i + nx + 1, i + nx])
    o = emit(name, np.column_stack([X.ravel(), Y.ravel(), Z.ravel()]), F, mat, True)
    for k, fn in (attrs or {}).items():
        val = np.asarray(fn(X, Y, Z), float).reshape(X.size, -1)
        if val.shape[1] == 1:
            o.data.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', val.ravel())
        else:
            if val.shape[1] == 3:
                val = np.column_stack([val, np.ones(len(val))])
            o.data.attributes.new(k, 'FLOAT_COLOR', 'POINT').data.foreach_set('color', val.ravel())
    return o


# ------------------------------------------------------------------ materials
class Nodes:
    """Tiny helper so node trees read like code."""
    def __init__(self, tree):
        self.t = tree
        self.k = 0

    def __call__(self, typ, inputs=None, out=0, **props):
        n = self.t.nodes.new(typ)
        n.location = (-200 * (self.k % 8) - 300, -260 * (self.k // 8))
        self.k += 1
        for a, v in props.items():
            setattr(n, a, v)
        for a, v in (inputs or {}).items():
            self.set(n.inputs[a], v)
        return n if out is None else n.outputs[out]

    def set(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        else:
            if sock.type == 'RGBA' and len(v) == 3:
                v = (*v, 1)
            sock.default_value = v

    def math(self, op, a, b=0., c=0., clamp=False):
        return self('ShaderNodeMath', {0: a, 1: b, 2: c}, operation=op, use_clamp=clamp)

    def mix(self, f, a, b, blend='MIX'):
        return self('ShaderNodeMix', {0: f, 6: a, 7: b}, out=2, data_type='RGBA', blend_type=blend)

    def noise(self, vec, scale, detail=5, rough=.55, dist=0.):
        return self('ShaderNodeTexNoise', {'Vector': vec, 'Scale': scale, 'Detail': detail, 'Roughness': rough, 'Distortion': dist})

    def ramp(self, f, a, b):
        return self('ShaderNodeMapRange', {0: f, 1: a, 2: b, 3: 0., 4: 1.}, interpolation_type='SMOOTHSTEP')

    def pos(self, coords='world'):
        return self('ShaderNodeNewGeometry', out='Position') if coords == 'world' else self('ShaderNodeTexCoord', out='Object')

    def xyz(self, v):
        n = self('ShaderNodeSeparateXYZ', {0: v}, out=None)
        return n.outputs[0], n.outputs[1], n.outputs[2]

    def vec(self, x, y, z):
        return self('ShaderNodeCombineXYZ', {0: x, 1: y, 2: z})

    def stretch(self, v, s):
        return self('ShaderNodeVectorMath', {0: v, 1: s}, operation='MULTIPLY')

    def bump(self, h, strength, dist=.02):
        return self('ShaderNodeBump', {'Height': h, 'Strength': strength, 'Distance': dist})

    def island(self):
        return self('ShaderNodeNewGeometry', out='Random Per Island')


def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = Nodes(m.node_tree)
    b = m.node_tree.nodes['Principled BSDF']
    return m, n, b


def _view(m, c, r=.5):
    m.diffuse_color = (*c[:3], 1)
    m.roughness = r
    return m


def pbr(name, c1, c2=None, rough=.6, metal=0, scale=2, stretch=(1, 1, 1), bump=0, bump_scale=30, dist=.01, coords='world',
        coat=0, sheen=0, island=0, rvar=.12):
    """General surface: two colours blended by noise, uneven roughness, fine bump."""
    m, n, b = new_mat(name)
    c2 = c2 or tuple(x * .82 for x in c1)
    p = n.stretch(n.pos(coords), stretch)
    f = n.ramp(n.noise(p, scale, 6, .6), .3, .7)
    col = n.mix(f, c1, c2)
    if island:
        col = n.mix(island, col, n('ShaderNodeHueSaturation', {'Color': col, 'Value': n.math('MULTIPLY_ADD', n.island(), 1.3, .35)}))
    n.set(b.inputs['Base Color'], col)
    n.set(b.inputs['Roughness'], n.math('MULTIPLY_ADD', n.noise(p, scale * 3.1, 4), rvar * 2, rough - rvar, clamp=True))
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Sheen Weight'].default_value = sheen
    if bump:
        n.set(b.inputs['Normal'], n.bump(n.noise(p, bump_scale, 6, .6), bump, dist))
    return _view(m, c1, rough)


def wood(name, c1, c2, axis='x', across='y', plank=.14, rough=.45, gap=.03, bump=.25, coat=0):
    """Planks with grain along `axis`; `across` is the direction boards repeat ('xy' = vertical cladding)."""
    m, n, b = new_mat(name)
    X = dict(zip('xyz', n.xyz(n.pos())))
    X['xy'] = n.math('ADD', X['x'], X['y'])
    u = n.math('DIVIDE', X[across], plank)
    i = n.math('FLOOR', u)
    fr = n.math('FRACT', u)
    rnd = n('ShaderNodeTexWhiteNoise', {'W': i}, noise_dimensions='1D')
    g = n.math('ADD', X[axis], n.math('MULTIPLY', rnd, 37.))
    v = n.vec(n.math('MULTIPLY', g, 1.2), n.math('MULTIPLY', X[across], 22.), n.math('MULTIPLY', i, 3.3))
    f = n.noise(v, 1.6, 7, .65, .6)
    col = n.mix(n.ramp(f, .3, .72), c1, c2)
    col = n('ShaderNodeHueSaturation', {'Color': col, 'Value': n.math('MULTIPLY_ADD', rnd, .5, .72)})
    edge = n.math('LESS_THAN', n.math('ABSOLUTE', n.math('SUBTRACT', fr, .5)), .5 - gap)
    col = n.mix(edge, (.012, .008, .005), col)
    n.set(b.inputs['Base Color'], col)
    n.set(b.inputs['Roughness'], n.math('MULTIPLY_ADD', f, .3, rough - .15))
    n.set(b.inputs['Normal'], n.bump(n.math('ADD', n.math('MULTIPLY', f, .25), edge), bump, .006))
    b.inputs['Coat Weight'].default_value = coat
    return _view(m, c1, rough)


def masonry(name, c1, c2, mortar, w=.45, h=.18, gap=.012, rough=.8, bump=.8, floor=False, offset=.5, polish=False):
    """Blocks / bricks / floor tiles from the Brick texture."""
    m, n, b = new_mat(name)
    x, y, z = n.xyz(n.pos())
    v = n.vec(x, y, 0.) if floor else n.vec(n.math('ADD', x, y), z, 0.)
    t = n('ShaderNodeTexBrick', {'Vector': v, 'Color1': c1, 'Color2': c2, 'Mortar': mortar, 'Scale': 1., 'Mortar Size': gap,
                                 'Mortar Smooth': .2, 'Brick Width': w, 'Row Height': h}, out=None, offset=offset)
    ns = n.noise(n.pos(), 6, 7, .65)
    n.set(b.inputs['Base Color'], n.mix(.55, t.outputs[0], n.mix(ns, (.12, .12, .12), (.95, .95, .95)), 'OVERLAY'))
    n.set(b.inputs['Roughness'], n.math('MULTIPLY_ADD', ns, .25, rough - .12))
    hgt = n.math('SUBTRACT', n.math('MULTIPLY', ns, .1 if polish else .7), n.math('MULTIPLY', t.outputs[1], 1.))
    n.set(b.inputs['Normal'], n.bump(hgt, bump, .012 if not polish else .003))
    return _view(m, c1, rough)


def rubble(name, c1, c2, mortar, scale=3.2, bump=1., rough=.85, squash=1.5):
    """Irregular dry-stone wall / crazy paving from Voronoi cells."""
    m, n, b = new_mat(name)
    p = n.stretch(n.pos(), (1, 1, squash))
    p = n('ShaderNodeVectorMath', {0: p, 1: n.stretch(n('ShaderNodeTexNoise', {'Vector': p, 'Scale': 2.}, out=1), (.25, .25, .25))}, operation='ADD')
    e = n('ShaderNodeTexVoronoi', {'Vector': p, 'Scale': scale}, feature='DISTANCE_TO_EDGE')
    c = n('ShaderNodeTexVoronoi', {'Vector': p, 'Scale': scale}, out=1)
    r = n.xyz(c)[0]
    ns = n.noise(p, 9, 7, .65)
    col = n.mix(n.math('MULTIPLY_ADD', ns, .5, n.math('MULTIPLY', r, .6), clamp=True), c1, c2)
    k = n.ramp(e, .01, .07)
    n.set(b.inputs['Base Color'], n.mix(k, mortar, col))
    b.inputs['Roughness'].default_value = rough
    n.set(b.inputs['Normal'], n.bump(n.math('ADD', k, n.math('MULTIPLY', ns, .4)), bump, .03))
    return _view(m, c1, rough)


def metal(name, c, rough=.3):
    return pbr(name, c, c, rough=rough, metal=1, rvar=.06, scale=8)


def glow(name, c, strength):
    m, n, b = new_mat(name)
    b.inputs['Base Color'].default_value = (*c, 1)
    b.inputs['Emission Color'].default_value = (*c, 1)
    b.inputs['Emission Strength'].default_value = strength
    return _view(m, c)


def _facing_mix(m, n, transp, gloss_rough, normal=None, base=.04, power=5.):
    """Fresnel-like mix of see-through and mirror: clean light through windows, no caustic noise."""
    t = m.node_tree
    lw = n('ShaderNodeLayerWeight', {'Blend': .5}, out=1)
    if normal is not None:
        t.links.new(normal, lw.node.inputs['Normal'])
    f = n.math('MULTIPLY_ADD', n.math('POWER', lw, power), 1 - base, base)
    g = n('ShaderNodeBsdfAnisotropic' if hasattr(bpy.types, 'ShaderNodeBsdfAnisotropic') else 'ShaderNodeBsdfGlossy', {'Roughness': gloss_rough})
    if normal is not None:
        t.links.new(normal, g.node.inputs['Normal'])
    mx = n('ShaderNodeMixShader', {0: f, 1: transp, 2: g})
    out = t.nodes['Material Output']
    t.links.new(mx, out.inputs['Surface'])
    return mx


def glass(name='Glass', tint=(.93, .97, .96), base=.06):
    m, n, b = new_mat(name)
    _facing_mix(m, n, n('ShaderNodeBsdfTransparent', {'Color': tint}), .0, base=base)
    m.node_tree.nodes.remove(b)
    return _view(m, tint, .05)


def water(name='Water', tint=(.55, .87, .9), scale=1.5, bump=.12, base=.03):
    """Clear pool water: tinted see-through plus rippled reflections."""
    m, n, b = new_mat(name)
    p = n.pos()
    h = n.math('ADD', n.noise(p, scale, 3, .5, .8), n.math('MULTIPLY', n.noise(p, scale * 3.7, 2, .5), .35))
    nm = n.bump(h, bump, .15)
    _facing_mix(m, n, n('ShaderNodeBsdfTransparent', {'Color': tint}), .015, nm, base=base)
    m.node_tree.nodes.remove(b)
    return _view(m, tint, .05)


def sea(name='Sea', deep=(.004, .035, .06), shallow=None, scale=.35, bump=.5, dist=.4, attr=None, rough=.06):
    """Opaque ocean with two sizes of waves; optional 'shallow' vertex attribute blends to turquoise."""
    m, n, b = new_mat(name)
    p = n.pos()
    h = n.math('ADD', n.noise(n.stretch(p, (1, .55, 1)), scale, 6, .55, .4), n.math('MULTIPLY', n.noise(p, scale * 7, 4, .6), .22))
    c = deep
    if attr:
        a = n('ShaderNodeAttribute', attribute_name=attr, out='Fac')
        c = n.mix(a, deep, shallow)
    n.set(b.inputs['Base Color'], c)
    b.inputs['Roughness'].default_value = rough
    b.inputs['IOR'].default_value = 1.33
    n.set(b.inputs['Normal'], n.bump(h, bump, dist))
    return _view(m, deep, .1)


def leaf(name, c1, c2, trans=.35, rough=.5, var=.5):
    """Foliage: every leaf gets its own tint, light glows through."""
    m, n, b = new_mat(name)
    col = n.mix(n.island(), c1, c2)
    oi = n('ShaderNodeObjectInfo', out='Random')
    col = n('ShaderNodeHueSaturation', {'Color': col, 'Hue': n.math('MULTIPLY_ADD', oi, .03, .485), 'Value': n.math('MULTIPLY_ADD', oi, var, 1 - var / 2)})
    n.set(b.inputs['Base Color'], col)
    b.inputs['Roughness'].default_value = rough
    tr = n('ShaderNodeBsdfTranslucent', {'Color': n.mix(.4, col, (.35, .5, .04))})
    mx = n('ShaderNodeMixShader', {0: trans, 1: b.outputs[0], 2: tr})
    m.node_tree.links.new(mx, m.node_tree.nodes['Material Output'].inputs['Surface'])
    return _view(m, c1)


def ground(name, flat1, flat2, rock1, rock2, lo=.72, hi=.9, scale=1., bump=.6, dist=.08):
    """Terrain: grass/sand on flat areas, rock on steep ones."""
    m, n, b = new_mat(name)
    p = n.pos()
    nz = n.xyz(n('ShaderNodeNewGeometry', out='Normal'))[2]
    big, fine = n.noise(p, .35 * scale, 6), n.noise(p, 5 * scale, 8, .68)
    a = n.mix(n.ramp(n.math('MULTIPLY_ADD', fine, .5, n.math('MULTIPLY', big, .5)), .38, .62), flat1, flat2)
    r = n.mix(n.ramp(n.noise(n.stretch(p, (1, 1, 3.5)), 1.1 * scale, 8, .65), .35, .65), rock1, rock2)
    k = n.ramp(n.math('ADD', nz, n.math('MULTIPLY_ADD', fine, .25, -.125)), lo, hi)
    n.set(b.inputs['Base Color'], n.mix(k, r, a))
    b.inputs['Roughness'].default_value = .9
    n.set(b.inputs['Normal'], n.bump(n.math('ADD', fine, big), bump, dist))
    return _view(m, flat1, .9)


# ------------------------------------------------------------------ plants
def leaves(name, P, D, size, mat, width=.42, fold=.25, seed=0, svar=.35):
    """Folded diamond leaves at positions P pointing along D."""
    r = np.random.default_rng(seed)
    P, D = np.asarray(P, float), np.asarray(D, float)
    n = len(P)
    D = D / np.linalg.norm(D, axis=1, keepdims=True)
    R = np.cross(D, r.normal(size=(n, 3)))
    R /= np.linalg.norm(R, axis=1, keepdims=True) + 1e-9
    U = np.cross(R, D)
    s = (size * r.uniform(1 - svar, 1 + svar, n))[:, None]
    mid = P + D * s * .45
    V = np.stack([P, mid + R * s * width / 2 + U * s * fold * .4, P + D * s, mid - R * s * width / 2 + U * s * fold * .4], 1).reshape(-1, 3)
    i = np.arange(n)[:, None] * 4
    F = np.concatenate([i + [0, 1, 2], i + [0, 2, 3]], 1).reshape(-1, 3)
    return emit(name, V, F, mat, False)


def _branch(p, d, length, r, depth, rng, tubes, tips, spread, up, segs=5):
    pts, rad = [p.copy()], [r]
    for i in range(segs):
        d = (d + Vector((rng.gauss(0, .16), rng.gauss(0, .16), rng.gauss(0, .1) + up * .08))).normalized()
        p = p + d * length / segs
        pts.append(p.copy())
        rad.append(r * (1 - .5 * (i + 1) / segs))
        if depth <= 1:
            tips.append((p.copy(), d.copy()))
    tubes.append((pts, rad))
    if depth > 0:
        k = rng.choice((2, 3, 3)) if depth < 3 else rng.choice((3, 4))
        a0 = rng.uniform(0, 2 * PI)
        for j in range(k):
            a = a0 + 2 * PI * j / k + rng.gauss(0, .3)
            side = d.orthogonal().normalized()
            side.rotate(Matrix.Rotation(a, 3, d))
            nd_ = (d + side * spread * rng.uniform(.7, 1.3)).normalized()
            _branch(p, nd_, length * rng.uniform(.62, .82), r * .55, depth - 1, rng, tubes, tips, spread, up)


def tree(name, bark, leafm, h=7, depth=4, spread=.75, up=.6, nleaf=16000, leafsize=.16, clump=.42, r=.16, seed=1, lean=0, width=.45):
    """Broadleaf tree: recursive branches with leaves clustered on the twigs."""
    rng = random.Random(seed)
    tubes, tips = [], []
    _branch(Vector(), Vector((lean, 0, 1)).normalized(), h * .34, r, depth, rng, tubes, tips, spread, up)
    with joined(name):
        for i, (p, rr) in enumerate(tubes):
            tube('b', p, rr, bark, 9 if rr[0] > .05 else 5, cap=False)
        g = np.random.default_rng(seed)
        T = np.array([t[0] for t in tips])
        k = g.integers(0, len(T), nleaf)
        off = g.normal(0, clump, (nleaf, 3)) * [1, 1, .7]
        D = off + g.normal(0, .4, (nleaf, 3)) + [0, 0, .1]
        leaves('l', T[k] + off, D, leafsize, leafm, width, seed=seed)
    return (_col[0]).objects[-1]


def shrub(name, leafm, r=.5, h=.6, n=1500, size=.1, seed=0, width=.45, flowers=None, nf=60):
    g = np.random.default_rng(seed)
    d = g.normal(size=(n, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    d[:, 2] = np.abs(d[:, 2])
    bump = 1 + .25 * np.sin(d[:, 0] * 5 + seed) * np.cos(d[:, 1] * 6)
    P = d * (g.uniform(.45, 1, n) ** .5 * bump)[:, None] * [r, r, h]
    with joined(name):
        leaves('l', P, d + g.normal(0, .5, (n, 3)), size, leafm, width, seed=seed)
        if flowers:
            k = g.integers(0, n, nf)
            for q in range(4):
                leaves('f', d[k] * [r, r, h] * 1.02 * bump[k][:, None], d[k] + g.normal(0, .8, (nf, 3)), size * .9, flowers, .8, seed=seed + q)
    return _col[0].objects[-1]


def palm(name, bark, leafm, h=8, fronds=22, fl=3.0, seed=1, lean=1.2, r=.16):
    """Coconut palm with real leaflets."""
    rng = random.Random(seed)
    a = rng.uniform(0, 6.28)
    pts, rad = [], []
    for i in range(19):
        t = i / 18
        o = lean * t ** 1.8
        pts.append((math.cos(a) * o, math.sin(a) * o, h * t))
        rad.append(r * (1.5 - .8 * min(1, t * 6) if t < .17 else .75 - .15 * t) * (1.05 if i % 2 else .97))
    top = Vector(pts[-1])
    P, D, S = [], [], []
    with joined(name):
        tube('t', pts, rad, bark, 12)
        for f in range(fronds):
            t = f / fronds
            az = f * 2.4 + rng.uniform(-.2, .2)
            el = 1.25 - 1.75 * t + rng.uniform(-.12, .12)
            L = fl * rng.uniform(.85, 1.1)
            p, line = top.copy(), [top.copy()]
            for s in range(14):
                d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
                p = p + d * L / 14
                el -= .11 + .035 * (s / 14)
                line.append(p.copy())
            tube('r', line, [.028 * (1 - i / 17) for i in range(15)], leafm, 5, cap=False)
            side = Vector((-math.sin(az), math.cos(az), 0))
            for s in range(2, 56):
                u = s / 56 * 14
                i = min(int(u), 13)
                q = line[i].lerp(line[i + 1], u - i)
                fd = (line[i + 1] - line[i]).normalized()
                ll = .85 * math.sin(PI * (.12 + .85 * s / 56)) ** .7 * fl / 3
                for sg in (-1, 1):
                    dd = (side * sg + fd * .65 + Vector((0, 0, -.32 + rng.uniform(-.18, .1)))).normalized()
                    P.append(q); D.append(dd); S.append(ll)
        P, D, S = np.array(P), np.array(D), np.array(S)[:, None]
        n = len(P)
        W = np.cross(D, [0, 0, 1.])
        W /= np.linalg.norm(W, axis=1, keepdims=True) + 1e-9
        dr = np.array([0, 0, -1.]) * S * .16
        V = np.stack([P, P + D * S * .4 + W * .028, P + D * S + dr, P + D * S * .4 - W * .028], 1).reshape(-1, 3)
        ii = np.arange(n)[:, None] * 4
        emit('lf', V, np.concatenate([ii + [0, 1, 2], ii + [0, 2, 3]], 1).reshape(-1, 3), leafm)
        for i in range(5):
            b_ = rng.uniform(0, 6.28)
            with at(top.x + math.cos(b_) * .2, top.y + math.sin(b_) * .2, top.z - .25):
                cushion('c', (-.11, -.11, -.14), (.11, .11, .14), bark, 3, 1)
    return _col[0].objects[-1]


def conifer(name, bark, leafm, h=12, r=2.6, seed=1, whorls=30, snow=None):
    """Spruce: drooping branches carrying dense needle sprays."""
    rng = random.Random(seed)
    P, D = [], []
    with joined(name):
        tube('t', [(0, 0, 0), (0, 0, h * .5), (0, 0, h)], [h * .018, h * .011, .01], bark, 8)
        for w in range(whorls):
            t = w / whorls
            z = h * (.08 + .91 * t)
            L = r * 1.15 * (1 - t) ** 1.15 + .12
            for k in range(rng.randint(6, 8)):
                a = 2 * PI * k / 7 + w * .9 + rng.uniform(-.25, .25)
                l = L * rng.uniform(.8, 1.1)
                sl = -.35 + .6 * t + rng.uniform(-.1, .1)
                d = Vector((math.cos(a), math.sin(a), 0))
                sd = Vector((-d.y, d.x, 0))
                pr = Vector((0, 0, z))
                line = [pr + d * l * u + Vector((0, 0, sl * l * u + .22 * l * u * u)) for u in (0, .35, .7, 1)]
                tube('b', line, [.02 * h / 12 + .004, .014, .008, .003], bark, 4, cap=False)
                m = int(8 + 26 * l)
                for i in range(m):
                    u = rng.uniform(.12, 1)
                    q = pr + d * l * u + Vector((0, 0, sl * l * u + .22 * l * u * u))
                    s = rng.choice((-1, 1))
                    e = (sd * s * rng.uniform(.3, 1) + d * .7).normalized()
                    wd = (1 - u) * l * .42 * rng.uniform(.1, 1)
                    P.append(q + e * wd + Vector((0, 0, -wd * .25)))
                    D.append(e + d * .3 + Vector((0, 0, rng.uniform(-.45, .1))))
        for k in range(40):      # pointed leader at the very top
            P.append(Vector((0, 0, h * rng.uniform(.95, 1.0))))
            D.append(Vector((rng.gauss(0, .3), rng.gauss(0, .3), 1)))
        P, D = np.repeat(np.array(P), 3, 0), np.repeat(np.array(D), 3, 0)
        g = np.random.default_rng(seed)
        leaves('n', P + g.normal(0, .05, P.shape), D + g.normal(0, .35, D.shape), .36 * (h / 12) ** .5, leafm, .3, .2, seed)
        if snow:
            k = g.random(len(P)) < .4
            leaves('s', P[k] + [0, 0, .05], D[k] * [1, 1, .3] + g.normal(0, .15, D[k].shape), .34 * (h / 12) ** .5, snow, .55, .1, seed + 1)
    return _col[0].objects[-1]


def cypress(name, bark, leafm, h=8, r=.7, n=14000, seed=0):
    """Tall Italian cypress."""
    g = np.random.default_rng(seed)
    t = g.uniform(0, 1, n)
    a = g.uniform(0, 2 * PI, n)
    R = r * np.sin(np.clip(t * .93 + .07, 0, 1) ** .55 * PI) ** .7 * (1 + .18 * np.sin(a * 5 + t * 14)) * g.uniform(.7, 1.05, n)
    P = np.column_stack([np.cos(a) * R, np.sin(a) * R, .25 + t * h])
    with joined(name):
        tube('t', [(0, 0, 0), (0, 0, h * .6)], [.12, .04], bark, 8)
        leaves('l', P, np.column_stack([np.cos(a) * .4, np.sin(a) * .4, np.ones(n)]) + g.normal(0, .2, (n, 3)), .24, leafm, .3, seed=seed)
    return _col[0].objects[-1]


def blades(name, mat, n=40, h=.35, r=.12, w=.012, bend=.5, seed=0):
    """Tuft of curved grass blades (also reeds, agave, yucca with other numbers)."""
    rng = random.Random(seed)
    V, F = [], []
    for i in range(n):
        a = rng.uniform(0, 6.28)
        rr = r * rng.random() ** .5
        p = Vector((math.cos(a) * rr, math.sin(a) * rr, 0))
        a2 = a + rng.gauss(0, .7)
        o = Vector((math.cos(a2), math.sin(a2), 0))
        s = Vector((-o.y, o.x, 0)) * w
        H = h * rng.uniform(.6, 1.15)
        b = bend * rng.uniform(.3, 1.3) * H
        k = len(V)
        for u, ww in ((0, 1), (.35, .95), (.7, .65)):
            c = p + o * b * u * u + Vector((0, 0, H * u * (1 - .25 * u * bend)))
            V += [tuple(c - s * ww), tuple(c + s * ww)]
        V.append(tuple(p + o * b + Vector((0, 0, H * (1 - .25 * bend)))))
        F += [(k, k + 1, k + 3, k + 2), (k + 2, k + 3, k + 5, k + 4), (k + 4, k + 5, k + 6)]
    return emit(name, V, F, mat, True)


def bigleaf(name, mat, n=12, h=1.6, l=1.0, w=.38, seed=0):
    """Banana / bird-of-paradise style plant with broad arching leaves."""
    rng = random.Random(seed)
    V, F = [], []
    for i in range(n):
        a = i * 2.4 + rng.uniform(-.3, .3)
        o = Vector((math.cos(a), math.sin(a), 0))
        s = Vector((-o.y, o.x, 0))
        H = h * rng.uniform(.45, 1)
        out = rng.uniform(.15, .45)
        base = o * out * H * .5 + Vector((0, 0, H))
        k = len(V)
        V += [tuple(s * .012), tuple(-s * .012), tuple(base - s * .012), tuple(base + s * .012)]
        F.append((k, k + 1, k + 2, k + 3))
        k = len(V)
        el = rng.uniform(.7, 1.2)
        p = base.copy()
        L = l * rng.uniform(.75, 1.15)
        for j in range(9):
            t = j / 8
            ww = w * math.sin(PI * min(1, .06 + .94 * t)) ** .65 / 2
            up = Vector((-o.x * math.sin(el), -o.y * math.sin(el), math.cos(el)))
            V += [tuple(p - s * ww + up * ww * .35), tuple(p), tuple(p + s * ww + up * ww * .35)]
            p = p + (o * math.cos(el) + Vector((0, 0, math.sin(el)))) * L / 8
            el -= .2
        for j in range(8):
            q = k + j * 3
            F += [(q, q + 1, q + 4, q + 3), (q + 1, q + 2, q + 5, q + 4)]
    return emit(name, V, F, mat, True)


def rock(name, mat, r=.5, seed=0, squash=.65, detail=4, rough=.35):
    """Boulder: icosphere pushed by noise and sliced by random planes."""
    import bmesh
    from mathutils import noise as mn
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1)
    cuts = [(Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, .8))).normalized(), rng.uniform(.62, .9)) for _ in range(11)]
    o = Vector((seed * 3.7, seed * 1.3, 0))
    for v in bm.verts:
        p = v.co.copy()
        for n_, d in cuts:
            e = p.dot(n_) - d
            if e > 0:
                p -= n_ * e * .88
        q = p.normalized()
        p *= 1 + rough * .5 * mn.fractal(q * 1.6 + o, 1, 2, 5) + rough * .1 * mn.fractal(q * 7 + o, 1, 2, 3)
        v.co = Vector((p.x, p.y, p.z * squash)) * r
    bm.verts.ensure_lookup_table()
    V, F = [tuple(v.co) for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    return emit(name, V, F, mat, True)


# ------------------------------------------------------------------ furniture (front faces -Y)
def sofa(w, fabric, base, pillow=None, d=.95):
    with joined('Sofa', .01):
        box('b', (-w / 2, -d / 2, .08), (w / 2, d / 2, .22), base)
        n = max(1, round(w / .85))
        s = (w - .36) / n
        for i in range(n):
            x = -w / 2 + .18 + i * s
            cushion('c', (x, -d / 2, .2), (x + s, d / 2 - .2, .44), fabric)
            cushion('k', (x + .02, d / 2 - .34, .38), (x + s - .02, d / 2 - .1, .84), fabric)
        for x in (-w / 2, w / 2 - .18):
            cushion('a', (x, -d / 2, .1), (x + .18, d / 2, .62), fabric)
        cushion('r', (-w / 2, d / 2 - .18, .1), (w / 2, d / 2, .74), fabric)
        if pillow:
            for x in (-w / 2 + .42, w / 2 - .42):
                cushion('p', (x - .22, -.05, .42), (x + .22, .14, .82), pillow, e=.5)


def armchair(fabric, legs):
    with joined('Armchair', .006):
        cushion('s', (-.36, -.38, .26), (.36, .3, .46), fabric)
        cushion('b', (-.38, .2, .3), (.38, .42, .92), fabric)
        for x in (-.44, .32):
            cushion('a', (x, -.36, .3), (x + .12, .38, .62), fabric)
        for x in (-.34, .34):
            for y in (-.3, .32):
                tube('l', [(x, y, .3), (x * 1.08, y * 1.08, 0)], [.022, .014], legs, 8)


def table(w, d, h, top, legs, t=.04):
    with joined('Table', .005):
        box('t', (-w / 2, -d / 2, h - t), (w / 2, d / 2, h), top)
        for x in (-w / 2 + .07, w / 2 - .07):
            for y in (-d / 2 + .07, d / 2 - .07):
                box('l', (x - .025, y - .025, 0), (x + .025, y + .025, h - t), legs)


def chair(seat, legs):
    with joined('Chair', .004):
        cushion('s', (-.23, -.24, .43), (.23, .22, .5), seat)
        cushion('b', (-.22, .18, .55), (.22, .24, .9), seat)
        for x in (-.2, .2):
            tube('f', [(x, -.2, .44), (x, -.21, 0)], .014, legs, 6)
            tube('r', [(x, .21, .88), (x, .2, .44), (x, .25, 0)], .014, legs, 6)


def dining(n, top, seat, legs, w=2.4):
    table(w, 1.0, .75, top, legs)
    for i in range(n):
        x = -w / 2 + w * (i + .5) / n
        with at(x, .72):
            chair(seat, legs)
        with at(x, -.72, rot=180):
            chair(seat, legs)


def lounger(frame, fabric):
    """Sun lounger, head at +Y."""
    with joined('Sun lounger', .005):
        for x in (-.32, .32):
            bar('r', (x, -1, .27), (x, .95, .27), .05, .06, frame)
            for y in (-.9, .85):
                box('l', (x - .025, y - .025, 0), (x + .025, y + .025, .27), frame)
        cushion('m', (-.33, -1, .28), (.33, .35, .4), fabric, e=.18)
        P = [(-.33, .3, .28), (.33, .3, .28), (.33, .98, .72), (-.33, .98, .72)]
        q = [(x, y - .05, z + .1) for x, y, z in P]
        emit('h', P + q, BOXF, fabric)
        cushion('p', (-.24, .7, .62), (.24, .95, .82), fabric, e=.5)


def umbrella(cloth, pole, r=1.6, h=2.6, sides=8):
    with joined('Parasol'):
        tube('p', [(0, 0, 0), (0, 0, h)], .025, pole, 10)
        cyl('b', 0, 0, 0, .07, .26, pole)
        v = [(0, 0, h)] + [(r * math.cos(2 * PI * k / sides), r * math.sin(2 * PI * k / sides), h - .5) for k in range(sides)]
        v += [(x, y, z - .16) for x, y, z in v[1:]]
        f = [(0, 1 + k, 1 + (k + 1) % sides) for k in range(sides)] + [(1 + k, 1 + sides + k, 1 + sides + (k + 1) % sides, 1 + (k + 1) % sides) for k in range(sides)]
        emit('c', v, f, cloth)


def bed(sheet, throw, frame, w=1.9):
    with joined('Bed', .01):
        box('b', (-w / 2 - .06, -1.05, .1), (w / 2 + .06, 1.08, .28), frame)
        box('h', (-w / 2 - .25, 1.05, 0), (w / 2 + .25, 1.14, 1.15), frame)
        cushion('m', (-w / 2, -1.02, .26), (w / 2, 1.04, .55), sheet, e=.16)
        cushion('d', (-w / 2 - .04, -1.05, .32), (w / 2 + .04, .3, .6), sheet, e=.2)
        cushion('t', (-w / 2 - .06, -1.0, .33), (w / 2 + .06, -.45, .63), throw, e=.2)
        for x in (-w / 4, w / 4):
            cushion('p', (x - .36, .55, .5), (x + .36, .98, .74), sheet, e=.45)


def pendant(z_ceiling, z, shade, cord, r=.2):
    with joined('Pendant lamp'):
        tube('c', [(0, 0, z), (0, 0, z_ceiling)], .006, cord, 5)
        lathe('s', [(.0, z + .02), (r * .5, z), (r * .9, z - r * .35), (r, z - r * .8), (r * .8, z - r * 1.3), (.0, z - r * 1.55)], shade, 24)


def floor_lamp(shade, stand):
    with joined('Floor lamp'):
        cyl('b', 0, 0, 0, .03, .16, stand)
        tube('p', [(0, 0, 0), (0, 0, 1.45)], .012, stand, 8)
        lathe('s', [(.14, 1.75), (.2, 1.4)], shade, 24)


def pot(mat, r=.25, h=.5):
    lathe('Planter', [(0, 0), (r * .72, 0), (r, h * .9), (r * 1.04, h), (r * .9, h), (r * .88, h * .88), (0, h * .88)], mat, 28)


# ------------------------------------------------------------------ light, sky, camera
def _to_dir(az, el):
    a, e = math.radians(az), math.radians(el)
    return Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))


def sun(az, el, power=4, color=(1, .95, .88), angle=.6):
    """Sun shining FROM azimuth az (degrees, 0=+X, 90=+Y) and elevation el."""
    l = bpy.data.lights.new('Sun', 'SUN')
    l.energy, l.color, l.angle = power, color, math.radians(angle)
    o = bpy.data.objects.new('Sun', l)
    o.rotation_euler = _to_dir(az, el).to_track_quat('Z', 'Y').to_euler()
    o.location = _to_dir(az, el) * 40
    (_col[0] or bpy.context.scene.collection).objects.link(o)


def sky(az, el, strength=.12, clouds=.35, cloud_col=(1, 1, 1), cloud_gain=1., air=1., dust=1., cscale=1.1, tint=None, seed=0., cov=.5):
    """Physical sky plus procedural clouds, matched to sun()."""
    w = bpy.data.worlds.new('Sky')
    bpy.context.scene.world = w
    w.use_nodes = True
    n = Nodes(w.node_tree)
    bg = w.node_tree.nodes['Background']
    s = n('ShaderNodeTexSky', sky_type='MULTIPLE_SCATTERING', sun_disc=False, sun_elevation=math.radians(el),
          sun_rotation=math.radians(90 - az), air_density=air, aerosol_density=dust)
    d = n('ShaderNodeTexCoord', out='Generated')
    c = s
    if tint:
        c = n.mix(1., c, tint, 'MULTIPLY')
    if clouds:
        x, y, z = n.xyz(d)
        zz = n.math('MAXIMUM', n.math('ADD', z, .12), .03)
        v = n.vec(n.math('DIVIDE', x, zz), n.math('DIVIDE', y, zz), seed)
        f = n.noise(v, cscale, 9, .58, .3)
        k = n.math('MULTIPLY', n.ramp(f, cov, cov + .2), n.ramp(z, .0, .16))
        shade = n.math('MULTIPLY_ADD', n.ramp(f, cov + .1, cov + .35), -.35, 1.)
        lum = n('ShaderNodeRGBToBW', {0: s})
        cc = n.mix(1., cloud_col, n.math('MULTIPLY', n.math('MULTIPLY', lum, shade), 1.9 * cloud_gain), 'MULTIPLY')
        c = n.mix(n.math('MULTIPLY', k, clouds), c, cc)
    n.set(bg.inputs[0], c)
    bg.inputs[1].default_value = strength


def light(kind, loc, power, color=(1, .78, .5), size=1., target=None, name=None, size_y=None, spot=60):
    l = bpy.data.lights.new(name or kind.title(), kind)
    l.energy, l.color = power, color
    if kind == 'AREA':
        l.size = size
        if size_y:
            l.shape, l.size_y = 'RECTANGLE', size_y
    else:
        l.shadow_soft_size = size * .1
    if kind == 'SPOT':
        l.spot_size, l.spot_blend = math.radians(spot), .6
    o = bpy.data.objects.new(l.name, l)
    M = Matrix.Translation(loc)
    if target:
        M = M @ (Vector(loc) - Vector(target)).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    o.matrix_world = _M[-1] @ M
    o.visible_camera = False
    (_col[0] or bpy.context.scene.collection).objects.link(o)
    return o


def camera(name, loc, target, lens=30, shift_y=0, fstop=None, ortho=None, clip=5000, focus=None):
    c = bpy.data.cameras.new(name)
    c.lens, c.shift_y, c.clip_start, c.clip_end = lens, shift_y, .1, clip
    if ortho:
        c.type, c.ortho_scale = 'ORTHO', ortho
    if fstop:
        c.dof.use_dof, c.dof.aperture_fstop = True, fstop
        c.dof.focus_distance = (Vector(focus or target) - Vector(loc)).length
    o = bpy.data.objects.new(name, c)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    with group('Cameras') as g:
        g.objects.link(o)
    if not bpy.context.scene.camera:
        bpy.context.scene.camera = o
    return o


def haze(name, a, b, density, color=(1, 1, 1), aniso=.3):
    """Bounded box of light fog."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = Nodes(m.node_tree)
    m.node_tree.nodes.remove(m.node_tree.nodes['Principled BSDF'])
    v = n('ShaderNodeVolumeScatter', {'Color': color, 'Density': density, 'Anisotropy': aniso})
    m.node_tree.links.new(v, m.node_tree.nodes['Material Output'].inputs['Volume'])
    o = box(name, a, b, m, 0)
    o.display_type = 'BOUNDS'
    return o


def save(script, exposure=0.):
    """Save <project>.blend beside the script, opened on the camera with material preview."""
    s = bpy.context.scene
    s.view_settings.exposure = exposure
    for scr in bpy.data.screens:
        for ar in scr.areas:
            for sp in ar.spaces:
                if sp.type == 'VIEW_3D':
                    sp.shading.type = 'MATERIAL'
                    sp.clip_end = 5000
                    sp.overlay.show_floor = False
                    sp.region_3d.view_perspective = 'CAMERA'
    d = os.path.dirname(os.path.abspath(script))
    p = os.path.join(d, os.path.basename(d) + '.blend')
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=p, compress=True)
    print('SAVED', p, 'objects', len(bpy.data.objects), 'tris', sum(len(m.loop_triangles) or len(m.polygons) for m in bpy.data.meshes))


# ------------------------------------------------------------------ special builders
def arcade(name, p, q, z0, spring, z1, n, t, mat, pier=.5, seg=16):
    """Row of n round arches from 2D point p to q."""
    P, Q = Vector((*p, 0)), Vector((*q, 0))
    L = (Q - P).length
    d = (Q - P) / L
    s = Vector((-d.y, d.x, 0)) * t / 2
    bay = (L - pier) / n
    r = (bay - pier) / 2
    prof = [(0, z0)]
    for i in range(n):
        c = pier + r + i * bay
        prof += [(c - r, z0)] + [(c - r * math.cos(PI * k / seg), spring + r * math.sin(PI * k / seg)) for k in range(seg + 1)] + [(c + r, z0)]
    prof.append((L, z0))
    V, F = [], []
    for u, z in prof:
        for sg in (-1, 1):
            c = P + d * u + s * sg
            V += [(c.x, c.y, z), (c.x, c.y, z1)]
    for i in range(len(prof) - 1):
        a, b = i * 4, i * 4 + 4
        if prof[i + 1][0] - prof[i][0] > 1e-6:
            F += [(a, b, b + 1, a + 1), (a + 2, a + 3, b + 3, b + 2), (a + 1, b + 1, b + 3, a + 3)]
        F.append((a, a + 2, b + 2, b))
    e = len(V) - 4
    F += [(0, 1, 3, 2), (e, e + 2, e + 3, e + 1)]
    emit(name, V, F, mat)


def thatch(name, x0, y0, x1, y1, z, rise, mat, under, top=0., density=110, seed=0):
    """Shaggy hipped thatch roof; top>0 leaves the peak open for a second tier (fraction kept)."""
    r = np.random.default_rng(seed)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    m = min(x1 - x0, y1 - y0) / 2 * (1 - top)
    lo = [Vector(p) for p in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))]
    hi = [Vector(p) for p in ((x0 + m, y0 + m, z + rise), (x1 - m, y0 + m, z + rise), (x1 - m, y1 - m, z + rise), (x0 + m, y1 - m, z + rise))]
    k = Vector((0, 0, -.28))
    emit(name + ' core', [tuple(p) for p in lo + hi] + [tuple(p + k) for p in lo + hi],
         [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)] + [(9, 8, 12, 13), (10, 9, 13, 14), (11, 10, 14, 15), (8, 11, 15, 12)]
         + [(0, 8, 9, 1), (1, 9, 10, 2), (2, 10, 11, 3), (3, 11, 8, 0)], under)
    V = []
    for i in range(4):
        a, b, c, d = [np.array(p) for p in (lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i])]
        area = np.linalg.norm(np.cross(b - a, d - a))
        n = int(area * density)
        v = np.concatenate([r.uniform(0, 1, n), r.uniform(-.01, .02, n // 6)])
        u = r.uniform(-.01, 1.01, len(v))
        v = np.round(v * 14 + r.normal(0, .18, len(v))) / 14 * .6 + v * .4
        P = (a + (b - a) * u[:, None]) * (1 - v[:, None]) + (d + (c - d) * u[:, None]) * v[:, None]
        w = (d + c - a - b) / 2
        w /= np.linalg.norm(w)
        uu = (b - a) / np.linalg.norm(b - a)
        nn = np.cross(uu, w)
        l = r.uniform(.35, .75, len(v))[:, None]
        dn = -w + uu * r.normal(0, .07, len(v))[:, None]
        h = nn * r.uniform(.02, .1, len(v))[:, None]
        q = uu * r.uniform(.012, .03, len(v))[:, None]
        V.append(np.stack([P - q, P + q, P + dn * l + q * .5 + h, P + dn * l - q * .5 + h], 1))
    V = np.concatenate(V).reshape(-1, 3)
    emit(name + ' straw', V, np.arange(len(V)).reshape(-1, 4), mat)


def ribbed(pts, radii, mat, ribs=14, depth=.16):
    """Ribbed cactus limb with a rounded tip."""
    v, f = [], []
    S = ribs * 4
    for i, p in enumerate(pts):
        a, b = Vector(pts[max(i - 1, 0)]), Vector(pts[min(i + 1, len(pts) - 1)])
        d = (b - a).normalized()
        x = d.cross(Vector((.02, 1, .01))).normalized()
        y = d.cross(x)
        for k in range(S):
            t = 2 * PI * k / S
            r = radii[i] * (1 - depth * (.5 - .5 * math.cos(t * ribs)))
            v.append(tuple(Vector(p) + (x * math.cos(t) + y * math.sin(t)) * r))
    for i in range(len(pts) - 1):
        f += [(i * S + k, i * S + (k + 1) % S, (i + 1) * S + (k + 1) % S, (i + 1) * S + k) for k in range(S)]
    emit('limb', v, f, mat, True)


def saguaro(name, mat, h=5, arms=3, seed=0):
    rng = random.Random(seed)
    cap = lambda r: [r, r, r * .95, r * .8, r * .5, .01]
    with joined(name):
        r = h * .045
        z = [0, h * .3, h * .6, h * .9, h * .95, h * .98, h]
        ribbed([(0, 0, a) for a in z], [r * .85, r] + cap(r)[1:], mat)
        for i in range(arms):
            a = rng.uniform(0, 6.28) if i == 0 else a + rng.uniform(1.8, 2.6)
            z0, up, o, ra = h * rng.uniform(.33, .55), h * rng.uniform(.18, .38), h * .13, r * .68
            c, s = math.cos(a), math.sin(a)
            L = [(0, 0), (o * .55, -.02), (o * .85, .06 * h * .5), (o, .11 * h * .6), (o, up * .7), (o, up * .92), (o, up * .97), (o, up)]
            ribbed([(c * x, s * x, z0 + zz) for x, zz in L], [ra * .8, ra * .9, ra, ra, ra, ra * .8, ra * .5, .01], mat, 11)
    return _col[0].objects[-1]


def lagoon(name, cx, cy, radius, coping, tile, wat, depth=1.4, lip=.55, z=0., n=120):
    """Free-form pool; radius(theta) gives the outline."""
    th = [2 * PI * i / n for i in range(n)]
    R = lambda e: [(cx + (radius(t) + e) * math.cos(t), cy + (radius(t) + e) * math.sin(t)) for t in th]
    ring = lambda A, za, B, zb: ([(*p, za) for p in A] + [(*p, zb) for p in B], [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)])
    with joined(name + ' coping'):
        for A, za, B, zb in ((R(lip), z + .06, R(0), z + .06), (R(lip), z - .5, R(lip), z + .06), (R(0), z + .06, R(0), z - .25)):
            emit('c', *ring(A, za, B, zb), coping)
    with joined(name + ' basin'):
        emit('b', *ring(R(.02), z - .2, R(-.35), z - depth), tile, True)
        emit('f', [(*p, z - depth) for p in R(-.35)], [tuple(range(n))], tile)
    emit(name + ' water', [(*p, z - .08) for p in R(.02)], [tuple(range(n))], wat)


def shuttered(name, x, y, z0, w, h, frame, gl, shut, rot=0, sill=None):
    """Window frame with louvred shutters, placed on a wall face (outside = local -Y)."""
    with at(x, y, 0, rot):
        glazing(name, (-w / 2, 0), (w / 2, 0), z0, z0 + h, 2, frame, gl)
        with joined(name + ' shutters', .003):
            for s in (-1, 1):
                c = s * (w / 2 + w / 4 + .02)
                for dx in (-w / 4 + .03, w / 4 - .03):
                    box('s', (c + dx - .03, -.2, z0), (c + dx + .03, -.16, z0 + h), shut)
                for k in range(int(h / .09)):
                    bar('l', (c - w / 4 + .05, -.18, z0 + .05 + k * .09), (c + w / 4 - .05, -.18, z0 + .05 + k * .09), .03, .07, shut)
        if sill:
            box(name + ' sill', (-w / 2 - .1, -.24, z0 - .09), (w / 2 + .1, .1, z0), sill)


def aerial(mat, color, dist, strength=1.):
    """Cheap atmosphere: fade a material toward `color` with camera distance (no slow volumes)."""
    t = mat.node_tree
    n = Nodes(t)
    out = t.nodes['Material Output'].inputs['Surface']
    src = out.links[0].from_socket
    d = n('ShaderNodeCameraData', out='View Distance')
    f = n.math('SUBTRACT', 1., n.math('EXPONENT', n.math('DIVIDE', d, -dist)))
    e = n('ShaderNodeEmission', {'Color': color, 'Strength': strength})
    t.links.new(n('ShaderNodeMixShader', {0: f, 1: src, 2: e}), out)
    return mat


def steam(name, a, b, density, scale=.8, color=(1, 1, 1), seed=0., soft=.35):
    """Wispy bounded volume that thins toward the top and the sides."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = Nodes(m.node_tree)
    m.node_tree.nodes.remove(m.node_tree.nodes['Principled BSDF'])
    g = n('ShaderNodeTexCoord', out='Generated')
    x, y, z = n.xyz(g)
    edge = lambda v: n.math('MULTIPLY', n.ramp(v, 0., soft), n.ramp(v, 1., 1 - soft))
    f = n.ramp(n.noise(n.vec(*[n.math('ADD', q, seed) for q in n.xyz(n.stretch(n.pos(), (1, 1, .55)))]), scale, 5, .6, .8), .46, .78)
    k = n.math('MULTIPLY', n.math('MULTIPLY', edge(x), edge(y)), n.math('MULTIPLY', n.ramp(z, 1., .0), f))
    v = n('ShaderNodeVolumeScatter', {'Color': color, 'Density': n.math('MULTIPLY', k, density), 'Anisotropy': .2})
    m.node_tree.links.new(v, m.node_tree.nodes['Material Output'].inputs['Volume'])
    o = box(name, a, b, m, 0)
    o.display_type = 'BOUNDS'
    return o


def limb(name, pts, radii, mat, sides=64, sub=12, amp=.12, freq=1.6, seed=0):
    """Gnarled trunk or bough: a smoothed tube with bark ridges displaced along its length."""
    P = np.array(pts, float)
    n = len(P)
    t = np.linspace(0, n - 1, (n - 1) * sub + 1)
    i = np.clip(np.floor(t).astype(int), 0, n - 2)
    f = (t - i)[:, None]
    g = lambda k: P[np.clip(k, 0, n - 1)]
    a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
    C = .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)
    R = np.interp(t, range(n), radii)
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    ref = np.array([.05, 1, .03]) if abs(T[:, 1]).max() < .85 else np.array([1, .05, .03])
    X = np.cross(T, ref); X /= np.linalg.norm(X, axis=1)[:, None]
    Y = np.cross(T, X)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]) / np.mean(R)
    th = np.linspace(0, 2 * PI, sides, endpoint=False)
    TH, S = np.meshgrid(th, s)
    r = ridged(np.cos(TH) * freq * 2 + S * .12 + seed, np.sin(TH) * freq * 2 + S * .17, 5, seed) - .5
    q = fbm(np.cos(TH) + S * .5, np.sin(TH) + S * .4 + seed, 3, seed + 3) - .5
    RR = R[:, None] * (1 + amp * r * 1.6 + amp * q * 1.8)
    V = C[:, None] + (X[:, None] * np.cos(TH)[..., None] + Y[:, None] * np.sin(TH)[..., None]) * RR[..., None]
    m = len(t)
    A = (np.arange(m - 1)[:, None] * sides + np.arange(sides)[None]).ravel()
    B = (np.arange(m - 1)[:, None] * sides + (np.arange(sides)[None] + 1) % sides).ravel()
    return emit(name, V.reshape(-1, 3), np.column_stack([A, B, B + sides, A + sides]), mat, True)


__all__ = [n for n in dir() if not n.startswith("__")]
