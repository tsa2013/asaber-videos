# Escena realista de la Luna en Blender (Cycles CPU): huellas en el regolito y la Tierra en el cielo.
# Uso: venv/bin/python escena_luna.py <salida_dir> [--frames a-b] [--pct 100] [--samples 32] [--save]
import sys, math, os, time
import numpy as np
import bpy

OUT = sys.argv[1]
def arg(n, d=None):
    return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
FR = arg('--frames', '1-240'); F0, F1 = map(int, FR.split('-'))
PCT = int(arg('--pct', '100')); SAMPLES = int(arg('--samples', '32'))
TEX = os.environ.get('TEX_DIR', '/tmp/luna/tex/')
rng = np.random.default_rng(7)

# ------------------------------------------------------------------ terreno (alturas en numpy)
def eje(lo, hi, d0, g, a, b):
    """coordenadas densas (paso d0) en [a,b] que crecen (paso d0+g*dist) hacia lo/hi"""
    c = list(np.arange(a, b, d0))
    x = b
    while x < hi:
        c.append(x); x += d0 + g * (x - b)
    x = a - d0
    izq = []
    while x > lo:
        izq.append(x); x -= d0 + g * (a - x)
    return np.array(sorted(izq) + c)

xs = eje(-160, 160, 0.004, 0.006, -1.2, 1.2)
ys = eje(-6, 420, 0.004, 0.006, -0.4, 3.2)
print('malla', len(xs), 'x', len(ys), '=', len(xs) * len(ys) / 1e6, 'M vértices', flush=True)
X, Y = np.meshgrid(xs, ys)          # forma (ny, nx)

def hash2(ix, iy, s):
    v = np.sin(ix * 127.1 + iy * 311.7 + s * 74.7) * 43758.5453
    return v - np.floor(v)

def vnoise(X, Y, c, s):
    gx, gy = X / c, Y / c
    ix, iy = np.floor(gx), np.floor(gy)
    fx, fy = gx - ix, gy - iy
    ux, uy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = hash2(ix, iy, s); b = hash2(ix + 1, iy, s); c2 = hash2(ix, iy + 1, s); d = hash2(ix + 1, iy + 1, s)
    return (a + (b - a) * ux + (c2 - a) * uy + (a - b - c2 + d) * ux * uy) * 2 - 1

t0 = time.time()
Z = np.zeros_like(X)
# ondulación general + colinas lejanas que forman el horizonte
for c, amp, s in [(40, 1.2, 1), (14, 0.35, 2), (5, 0.12, 3), (1.8, 0.04, 4), (0.6, 0.012, 5), (0.2, 0.004, 6), (0.07, 0.0015, 7)]:
    Z += amp * vnoise(X, Y, c, s)
lejos = np.clip((Y - 90) / 200, 0, 1) ** 1.5
Z += lejos * (6 + 7 * vnoise(X, Y, 70, 11) + 3 * vnoise(X, Y, 25, 12))
Z -= (X ** 2 + Y ** 2) / (2 * 1737400)   # curvatura de la Luna
print('ruido', round(time.time() - t0, 1), 's', flush=True)

def ventana(cx, cy, r):
    i0, i1 = np.searchsorted(xs, cx - r), np.searchsorted(xs, cx + r)
    j0, j1 = np.searchsorted(ys, cy - r), np.searchsorted(ys, cy + r)
    return slice(j0, j1), slice(i0, i1)

# cráteres: muchos pequeños cerca, pocos grandes lejos
crs = []
for _ in range(650):
    r = 0.06 * (1 - rng.random()) ** -0.9
    r = min(r, 18)
    cx = rng.uniform(-60, 60); cy = rng.uniform(-3, 260)
    if abs(cx - 0.1 - 0.6 * math.sin(cy / 25)) < r + 0.5 and cy < 70: continue   # que no tapen el rastro de huellas
    crs.append((cx, cy, r, rng.uniform(0.25, 1.0) ** 2))
for _ in range(90):   # cráteres diminutos alrededor de la cámara
    r = rng.uniform(0.03, 0.25); cx = rng.uniform(-3, 3); cy = rng.uniform(0.5, 8)
    if abs(cx - 0.1) < 0.35 and cy < 6: continue
    crs.append((cx, cy, r, rng.uniform(0.15, 0.7)))
for cx, cy, r, fr in crs:
    sy, sx = ventana(cx, cy, r * 2.2)
    rho = np.hypot(X[sy, sx] - cx, Y[sy, sx] - cy) / r
    d = 0.2 * r * fr
    cuenco = -d * np.clip(1 - rho ** 2, 0, 1) ** 1.6
    borde = 0.05 * r * fr * np.exp(-((rho - 1.0) / 0.35) ** 2) * np.clip((rho - 0.5) / 0.4, 0, 1)
    Z[sy, sx] += cuenco + borde
print('cráteres', len(crs), round(time.time() - t0, 1), 's', flush=True)

# huellas: rastro de un astronauta que se aleja hacia el horizonte
def camino(y): return 0.1 + 0.6 * math.sin(y / 25) - 0.4 * math.sin(y / 9)
huellas = []
y = 0.55; lado = 1
while y < 75:
    dx = (camino(y + 0.01) - camino(y)) / 0.01
    ang = math.atan(dx)
    nx, ny = math.cos(ang), -math.sin(ang)   # normal al camino
    off = 0.11 * lado + rng.normal(0, 0.012)
    huellas.append((camino(y) + nx * off, y + ny * off, ang + rng.normal(0, 0.06), rng.uniform(0.85, 1.0)))
    y += 0.78 + rng.normal(0, 0.05); lado = -lado
L2 = 0.165
for k, (cx, cy, ang, prof) in enumerate(huellas):
    sy, sx = ventana(cx, cy, 0.3)
    dx, dy = X[sy, sx] - cx, Y[sy, sx] - cy
    s_ = dx * math.sin(ang) + dy * math.cos(ang)    # a lo largo de la bota (+ = puntera)
    t = dx * math.cos(ang) - dy * math.sin(ang)     # a lo ancho
    u = np.clip(s_ / L2, -1, 1)
    w = 0.058 + 0.016 * np.exp(-((u - 0.45) / 0.35) ** 2) - 0.006 * np.exp(-((u + 0.15) / 0.2) ** 2)
    w = w * np.sqrt(np.clip(1 - np.clip((np.abs(u) - 0.55) / 0.45, 0, 1) ** 2, 0.0, 1))
    ruido = 0.004 * vnoise(dx * 1.0, dy * 1.0, 0.012, 40 + k) + 0.002 * vnoise(dx, dy, 0.005, 80 + k)
    dist = np.maximum(np.abs(t) - w, np.abs(s_) - L2) + ruido
    dentro = 1 / (1 + np.exp(dist / 0.0065))
    dib = np.tanh(3 * np.sin(2 * np.pi * (s_ + 0.5 * np.abs(t)) / 0.027))
    marca = np.clip(0.6 + 0.8 * vnoise(dx, dy, 0.05, 120 + k), 0, 1)     # zonas donde el dibujo no se marcó bien
    pend = 0.004 * u                                                     # la punta se hunde algo más
    h = (-0.014 * prof - pend) * dentro + 0.0032 * dib * marca * dentro * np.clip(-dist / 0.01, 0, 1)
    h += 0.0055 * np.exp(-((dist - 0.010) / 0.010) ** 2) * (1 + 0.6 * vnoise(dx, dy, 0.02, 160 + k))
    h += 0.004 * np.exp(-((s_ - L2 - 0.035) / 0.035) ** 2) * np.exp(-(t / 0.07) ** 2)
    Z[sy, sx] += h
# terrones sueltos alrededor de las huellas cercanas
for (cx, cy, ang, prof) in huellas[:8]:
    for _ in range(25):
        a2 = rng.uniform(0, 6.3); rr = rng.uniform(0.09, 0.22)
        bx, by = cx + rr * math.cos(a2), cy + rr * 1.4 * math.sin(a2); br = rng.uniform(0.004, 0.012)
        sy, sx = ventana(bx, by, br * 3)
        Z[sy, sx] += br * 0.6 * np.exp(-(((X[sy, sx] - bx) ** 2 + (Y[sy, sx] - by) ** 2) / br ** 2))
print('huellas', len(huellas), round(time.time() - t0, 1), 's', flush=True)

def altura(px, py):
    i = np.clip(np.searchsorted(xs, px) - 1, 0, len(xs) - 2); j = np.clip(np.searchsorted(ys, py) - 1, 0, len(ys) - 2)
    fx = (px - xs[i]) / (xs[i + 1] - xs[i]); fy = (py - ys[j]) / (ys[j + 1] - ys[j])
    return (Z[j, i] * (1 - fx) * (1 - fy) + Z[j, i + 1] * fx * (1 - fy) + Z[j + 1, i] * (1 - fx) * fy + Z[j + 1, i + 1] * fx * fy)

# ------------------------------------------------------------------ Blender
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

ny, nx = X.shape
verts = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).astype(np.float32)
ii = np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None, :]
quads = np.stack([ii, ii + 1, ii + nx + 1, ii + nx], -1).reshape(-1, 4).astype(np.int32)
me = bpy.data.meshes.new('suelo')
me.vertices.add(len(verts)); me.vertices.foreach_set('co', verts.ravel())
me.loops.add(quads.size); me.loops.foreach_set('vertex_index', quads.ravel())
me.polygons.add(len(quads))
me.polygons.foreach_set('loop_start', np.arange(0, quads.size, 4, dtype=np.int32))
me.polygons.foreach_set('use_smooth', np.ones(len(quads), bool))
me.update(); me.validate()
suelo = bpy.data.objects.new('suelo', me); sc.collection.objects.link(suelo)
del verts, quads, ii
print('malla creada', round(time.time() - t0, 1), 's', flush=True)

def nodo(nt, tipo, **kw):
    n = nt.nodes.new(tipo)
    for k, v in kw.items():
        if k in n.inputs: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n

def mat_regolito(nombre, base=0.16, oscuro=0.09):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree; L = nt.links
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value = 1.0
    tc = nodo(nt, 'ShaderNodeTexCoord')
    n1 = nodo(nt, 'ShaderNodeTexNoise', **{'Scale': 0.35, 'Detail': 6.0, 'Roughness': 0.6})
    n2 = nodo(nt, 'ShaderNodeTexNoise', **{'Scale': 9.0, 'Detail': 4.0})
    L.new(tc.outputs['Object'], n1.inputs['Vector']); L.new(tc.outputs['Object'], n2.inputs['Vector'])
    mx = nodo(nt, 'ShaderNodeMath', operation='MULTIPLY'); L.new(n1.outputs['Fac'], mx.inputs[0]); L.new(n2.outputs['Fac'], mx.inputs[1])
    ramp = nodo(nt, 'ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.12; ramp.color_ramp.elements[0].color = (oscuro, oscuro, oscuro * 0.97, 1)
    ramp.color_ramp.elements[1].position = 0.45; ramp.color_ramp.elements[1].color = (base, base * 0.99, base * 0.95, 1)
    L.new(mx.outputs[0], ramp.inputs['Fac']); L.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    # grano fino del polvo
    g1 = nodo(nt, 'ShaderNodeTexNoise', **{'Scale': 450.0, 'Detail': 2.0})
    g2 = nodo(nt, 'ShaderNodeTexVoronoi', **{'Scale': 230.0})
    L.new(tc.outputs['Object'], g1.inputs['Vector']); L.new(tc.outputs['Object'], g2.inputs['Vector'])
    ad = nodo(nt, 'ShaderNodeMath', operation='ADD'); L.new(g1.outputs['Fac'], ad.inputs[0]); L.new(g2.outputs['Distance'], ad.inputs[1])
    bump = nodo(nt, 'ShaderNodeBump', **{'Strength': 0.25, 'Distance': 0.0015})
    L.new(ad.outputs[0], bump.inputs['Height']); L.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return m
suelo.data.materials.append(mat_regolito('regolito'))

# rocas sueltas y medio enterradas
mat_roca = mat_regolito('roca', base=0.13, oscuro=0.06)
variantes = []
for k in range(6):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=1)
    o = bpy.context.object; o.name = f'rocaV{k}'
    tx = bpy.data.textures.new(f'tx{k}', 'VORONOI'); tx.noise_scale = 0.6 + 0.2 * k
    dm = o.modifiers.new('d', 'DISPLACE'); dm.texture = tx; dm.strength = 0.18; dm.mid_level = 0.6
    tx2 = bpy.data.textures.new(f'tc{k}', 'CLOUDS'); tx2.noise_scale = 0.25
    dm2 = o.modifiers.new('d2', 'DISPLACE'); dm2.texture = tx2; dm2.strength = 0.08
    bpy.ops.object.modifier_apply(modifier='d'); bpy.ops.object.modifier_apply(modifier='d2')
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat_roca); o.hide_render = True; o.hide_viewport = True
    variantes.append(o.data)
rocas = []
for _ in range(1600):
    cerca = rng.random() < 0.8
    if cerca:
        px, py = rng.uniform(-2.5, 2.5), rng.uniform(-0.2, 12); r = 0.004 * (1 - rng.random()) ** -0.75
        r = min(r, 0.09)
        if abs(px - camino(py)) < 0.22 and py < 12 and r > 0.006: continue
    else:
        px, py = rng.uniform(-40, 40), rng.uniform(4, 150); r = 0.05 * (1 - rng.random()) ** -0.8; r = min(r, 1.5)
    rocas.append((px, py, r))
for k, (px, py, r) in enumerate(rocas):
    o = bpy.data.objects.new(f'roca{k}', variantes[k % 6]); sc.collection.objects.link(o)
    o.scale = (r * rng.uniform(0.8, 1.3), r * rng.uniform(0.8, 1.3), r * rng.uniform(0.6, 0.9))
    o.rotation_euler = (rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0, 6.3))
    o.location = (px, py, float(altura(np.array([px]), np.array([py]))[0]) - r * rng.uniform(0.1, 0.45))

# ------------------------------------------------------------------ la Tierra
DIST = 3000.0
el, az = math.radians(17.5), math.radians(-7)
cen = (DIST * math.sin(az), DIST * math.cos(az) * math.cos(el), DIST * math.sin(el) + 1.5)
R = DIST * math.tan(math.radians(8.3))
bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=R, location=cen)
tierra = bpy.context.object; bpy.ops.object.shade_smooth()
tierra.rotation_euler = (math.radians(24), math.radians(-12), 0)   # norte inclinado hacia la cámara
m = bpy.data.materials.new('tierra'); m.use_nodes = True; nt = m.node_tree; L = nt.links
b = nt.nodes['Principled BSDF']
img = nodo(nt, 'ShaderNodeTexImage'); img.image = bpy.data.images.load(TEX + 'earth_atmos_2048.jpg')
nub = nodo(nt, 'ShaderNodeTexImage'); nub.image = bpy.data.images.load(TEX + 'nubes.png')
spec = nodo(nt, 'ShaderNodeTexImage'); spec.image = bpy.data.images.load(TEX + 'earth_specular_2048.jpg'); spec.image.colorspace_settings.name = 'Non-Color'
nub.image.colorspace_settings.name = 'Non-Color'
mixc = nodo(nt, 'ShaderNodeMix', data_type='RGBA')
L.new(nub.outputs['Color'], mixc.inputs['Factor']); L.new(img.outputs['Color'], mixc.inputs[6]); mixc.inputs[7].default_value = (0.9, 0.9, 0.92, 1)
L.new(mixc.outputs[2], b.inputs['Base Color'])
# coordenadas lon/lat a partir de la normal del objeto (Europa y África miran a la cámara)
tco = nodo(nt, 'ShaderNodeTexCoord'); sep = nodo(nt, 'ShaderNodeSeparateXYZ'); nrm = nodo(nt, 'ShaderNodeVectorMath', operation='NORMALIZE')
L.new(tco.outputs['Object'], nrm.inputs[0]); L.new(nrm.outputs[0], sep.inputs[0])
at = nodo(nt, 'ShaderNodeMath', operation='ARCTAN2'); L.new(sep.outputs['Y'], at.inputs[0]); L.new(sep.outputs['X'], at.inputs[1])
uu = nodo(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); uu.inputs[1].default_value = 1 / (2 * math.pi); uu.inputs[2].default_value = 0.5 + 0.27
L.new(at.outputs[0], uu.inputs[0])
asn = nodo(nt, 'ShaderNodeMath', operation='ARCSINE'); L.new(sep.outputs['Z'], asn.inputs[0])
vv = nodo(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD'); vv.inputs[1].default_value = 1 / math.pi; vv.inputs[2].default_value = 0.5
L.new(asn.outputs[0], vv.inputs[0])
cmb = nodo(nt, 'ShaderNodeCombineXYZ'); L.new(uu.outputs[0], cmb.inputs['X']); L.new(vv.outputs[0], cmb.inputs['Y'])
for im_ in (img, nub, spec):
    im_.extension = 'REPEAT'; L.new(cmb.outputs[0], im_.inputs['Vector'])
rr = nodo(nt, 'ShaderNodeMapRange', **{'From Min': 0.0, 'From Max': 1.0, 'To Min': 0.95, 'To Max': 0.35})
L.new(spec.outputs['Color'], rr.inputs['Value']); L.new(rr.outputs['Result'], b.inputs['Roughness'])
# halo de atmósfera azul
lw = nodo(nt, 'ShaderNodeLayerWeight', **{'Blend': 0.25})
ram = nodo(nt, 'ShaderNodeValToRGB'); ram.color_ramp.elements[0].position = 0.55; ram.color_ramp.elements[0].color = (0, 0, 0, 1)
ram.color_ramp.elements[1].color = (0.25, 0.5, 1.0, 1)
L.new(lw.outputs['Facing'], ram.inputs['Fac'])
lp = nodo(nt, 'ShaderNodeLightPath')
em = nodo(nt, 'ShaderNodeEmission', **{'Strength': 0.0})
L.new(ram.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 0.0
# la atmósfera solo brilla en la cara iluminada: usamos el sombreado difuso como máscara
s2r = None
b.inputs['Coat Weight'].default_value = 0.0
tierra.data.materials.append(m)
# capa de atmósfera: esfera algo mayor, dispersión volumétrica fina
bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=R * 1.018, location=cen)
atm = bpy.context.object; bpy.ops.object.shade_smooth()
ma = bpy.data.materials.new('atm'); ma.use_nodes = True; nt = ma.node_tree; L = nt.links
nt.nodes.remove(nt.nodes['Principled BSDF'])
vol = nodo(nt, 'ShaderNodeVolumeScatter', **{'Density': 0.0016, 'Color': (0.35, 0.6, 1.0, 1)})
L.new(vol.outputs[0], nt.nodes['Material Output'].inputs['Volume'])
atm.data.materials.append(ma)

# ------------------------------------------------------------------ luz y cielo
sun = bpy.data.lights.new('sol', 'SUN'); sun.energy = 7.0; sun.angle = math.radians(0.53)
so = bpy.data.objects.new('sol', sun); sc.collection.objects.link(so)
d = np.array([0.62, 0.70, -0.36]); d /= np.linalg.norm(d)
so.rotation_euler = d_to = (0, 0, 0)
so.rotation_mode = 'QUATERNION'
from mathutils import Vector
so.rotation_quaternion = Vector(-d).to_track_quat('Z', 'Y')   # el -Z del sol apunta en la dirección de la luz

w = bpy.data.worlds.new('cielo'); sc.world = w; w.use_nodes = True; nt = w.node_tree; L = nt.links
bg = nt.nodes['Background']; bg.inputs['Strength'].default_value = 1.0
tc = nodo(nt, 'ShaderNodeTexCoord')
vo = nodo(nt, 'ShaderNodeTexVoronoi', **{'Scale': 260.0})
L.new(tc.outputs['Generated'], vo.inputs['Vector'])
st = nodo(nt, 'ShaderNodeMapRange', **{'From Min': 0.0, 'From Max': 0.035, 'To Min': 1.0, 'To Max': 0.0})
L.new(vo.outputs['Distance'], st.inputs['Value'])
pw = nodo(nt, 'ShaderNodeMath', operation='POWER'); pw.inputs[1].default_value = 6
L.new(st.outputs['Result'], pw.inputs[0])
br = nodo(nt, 'ShaderNodeMath', operation='MULTIPLY'); L.new(pw.outputs[0], br.inputs[0]); L.new(vo.outputs['Color'], br.inputs[1])
k2 = nodo(nt, 'ShaderNodeMath', operation='MULTIPLY'); k2.inputs[1].default_value = 0.6; L.new(br.outputs[0], k2.inputs[0])
amb = nodo(nt, 'ShaderNodeMath', operation='ADD'); amb.inputs[1].default_value = 0.0025; L.new(k2.outputs[0], amb.inputs[0])
L.new(amb.outputs[0], bg.inputs['Strength'])
bg.inputs['Color'].default_value = (0.85, 0.9, 1.0, 1)
# las estrellas solo se ven directamente, no iluminan el suelo
lp = nodo(nt, 'ShaderNodeLightPath'); bl = nodo(nt, 'ShaderNodeBackground'); bl.inputs['Strength'].default_value = 0.004
bl.inputs['Color'].default_value = (0.6, 0.7, 1.0, 1)
mx = nodo(nt, 'ShaderNodeMixShader'); L.new(lp.outputs['Is Camera Ray'], mx.inputs['Fac'])
L.new(bl.outputs[0], mx.inputs[1]); L.new(bg.outputs[0], mx.inputs[2])
L.new(mx.outputs[0], nt.nodes['World Output'].inputs['Surface'])

# ------------------------------------------------------------------ cámara
cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.lens = 24; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36 * 16 / 9 * 0.62
cd.clip_start = 0.02; cd.clip_end = 10000
cd.dof.use_dof = True
h0 = float(altura(np.array([0.05]), np.array([0.0]))[0])
KEYS = [  # frame, x, y, z(sobre el suelo), inclinación (90 = horizontal), giro, enfoque, f
    (1,   0.16, 0.02, 0.24, 46, -5, 0.50, 5.6),
    (96,  0.13, 0.20, 0.27, 47, -2, 0.42, 5.6),
    (196, 0.02,  0.30, 1.50, 86, 2, 25.0, 8.0),
    (240, 0.00,  0.40, 1.56, 87.5, 3, 30.0, 8.0),
]
for f, x, y, z, inc, giro, foc, fs in KEYS:
    sc.frame_set(f)
    cam.location = (x, y, h0 + z); cam.rotation_euler = (math.radians(inc), 0, math.radians(giro))
    cd.dof.focus_distance = foc; cd.dof.aperture_fstop = fs
    cam.keyframe_insert('location'); cam.keyframe_insert('rotation_euler')
    cd.dof.keyframe_insert('focus_distance'); cd.dof.keyframe_insert('aperture_fstop')
# ------------------------------------------------------------------ render
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = SAMPLES; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.01
sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1; sc.cycles.transmission_bounces = 0
sc.cycles.volume_bounces = 1
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.render.resolution_percentage = PCT
sc.render.fps = 24
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception: pass
sc.view_settings.exposure = 0.0
sc.render.image_settings.file_format = 'PNG'
sc.render.filepath = os.path.join(OUT, 'f_')
sc.frame_start, sc.frame_end = F0, F1
if '--save' in sys.argv:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'luna.blend'))
print('escena lista', round(time.time() - t0, 1), 's', flush=True)
for f in range(F0, F1 + 1, int(arg('--step', '1'))):
    sc.frame_set(f); sc.render.filepath = os.path.join(OUT, f'f_{f:04d}.png')
    t1 = time.time(); bpy.ops.render.render(write_still=True)
    print('frame', f, round(time.time() - t1, 1), 's', flush=True)
