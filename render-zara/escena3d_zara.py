# Escenas 3D (Blender por script, Cycles CPU) del vídeo "Cómo funciona Zara por dentro":
#  - r_*: una dependienta pasa la pistola de radiofrecuencia por una barra de ropa y los chips "contestan".
#  - c_*: primer plano de una etiqueta de radiofrecuencia (antena de aluminio + chip, sin pila).
# Uso: bpyenv/bin/python escena3d_zara.py <voz_largo.json> <carpeta_salida> [--cada 2] [--pct 67] [--samples 8] [--frames a,b]
import bpy, math, json, sys, random, os, time
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import guion_zara as G

ARG = sys.argv
def arg(n, d=None): return ARG[ARG.index(n) + 1] if n in ARG else d
INFO = json.load(open(ARG[1])); OUT = ARG[2]
FPS = 30
TRES_D = ['r_diez', 'r_chip_oculto', 'r_sin_ver', 'c_pila', 'c_antena', 'c_ondas', 'c_contesta', 'c_numero']
P = INFO['planos']; dur = {}
for k, p in enumerate(P):
    t0 = 0 if k == 0 else p['a'] - 0.06
    t1 = P[k + 1]['a'] - 0.06 if k + 1 < len(P) else INFO['dur']
    dur[G.PLANOS[k]['e']] = t1 - t0
INI = {}; t = 0.0
for e in TRES_D: INI[e] = t; t += dur[e]
NF = int(t * FPS) + 1
json.dump({'ini': INI, 'dur': {e: dur[e] for e in TRES_D}, 'nf': NF}, open(OUT + '/clip3d.json', 'w'), indent=1)
def F(e, x=0.0): return int((INI[e] + dur[e] * x) * FPS)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(arg('--samples', 8)); sc.cycles.use_denoising = True
sc.cycles.max_bounces = 3; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1; sc.cycles.transmission_bounces = 2
VERT = '--vertical' in ARG
sc.render.resolution_x, sc.render.resolution_y = (1080, 1920) if VERT else (1920, 1080)
sc.render.resolution_percentage = int(arg('--pct', 67))
sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = NF - 1
sc.render.use_persistent_data = True
sc.render.image_settings.file_format = 'PNG'
for vt, lk in (('AgX', 'AgX - Punchy'), ('AgX', 'Punchy')):
    try: sc.view_settings.view_transform = vt; sc.view_settings.look = lk; break
    except Exception: pass

def hexc(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1,)
_M = {}
def mat(nombre, color, rough=0.55, metal=0.0, emis=None, alpha=1.0):
    if nombre in _M: return _M[nombre]
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = hexc(color); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if alpha < 1: b.inputs['Alpha'].default_value = alpha
    if emis:
        b.inputs['Emission Color'].default_value = hexc(emis); b.inputs['Emission Strength'].default_value = 0.0
    _M[nombre] = m; return m
def emis_key(m, pares):
    s = m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    for fr, v in pares: s.default_value = v; s.keyframe_insert('default_value', frame=max(fr, 0))
def put(o, m): o.data.materials.clear(); o.data.materials.append(m); return o
def cubo(loc, size, m, rot=(0, 0, 0), bev=0.06):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot); o = bpy.context.object
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2); bpy.ops.object.transform_apply(scale=True)
    if bev:
        b = o.modifiers.new('b', 'BEVEL'); b.width = min(size) * bev; b.segments = 2
    return put(o, m)
def esfera(loc, r, m, sub=3):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=r, location=loc); o = bpy.context.object
    for p in o.data.polygons: p.use_smooth = True
    return put(o, m)
def cil(loc, r, h, m, v=32, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=h, location=loc, rotation=rot); return put(bpy.context.object, m)
def toro(loc, R, r, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=loc, rotation=rot, major_segments=64, minor_segments=10)
    return put(bpy.context.object, m)
def key(o, attr, val, fr): setattr(o, attr, val); o.keyframe_insert(attr, frame=max(fr, 0))
def vis(o, f0, f1):
    """Visible solo entre f0 y f1."""
    for fr, h in ((0, True), (f0, False), (f1, True)):
        o.hide_render = h; o.keyframe_insert('hide_render', frame=max(fr, 0))
def unir(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True); bpy.context.view_layer.objects.active = o
        for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.ops.object.join(); return bpy.context.object

# ------------------------------------------------------------------ luz de tienda
w = bpy.data.worlds.new('mundo'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = hexc('#DDE3F2'); w.node_tree.nodes['Background'].inputs[1].default_value = 0.55
def area(loc, rot, size, energy, color=(1, 0.97, 0.92)):
    bpy.ops.object.light_add(type='AREA', location=loc, rotation=rot); l = bpy.context.object
    l.data.size = size; l.data.energy = energy; l.data.color = color; return l
area((0, -2, 6), (0, 0, 0), 9, 900)
area((-6, -6, 4), (math.radians(60), 0, math.radians(-40)), 5, 500)
area((7, -5, 3.5), (math.radians(65), 0, math.radians(45)), 4, 300, (0.85, 0.9, 1))

# ------------------------------------------------------------------ la tienda: suelo, pared, barra de ropa y mesa
bpy.ops.mesh.primitive_plane_add(size=60); put(bpy.context.object, mat('suelo', '#E9E4DC', 0.35))
cubo((0, 3.2, 3), (30, 0.2, 6), mat('pared', '#F4F1EC', 0.8), bev=0)
for x in (-6, 0, 6): cubo((x, 3.05, 4.6), (2.6, 0.06, 0.08), mat('foco', '#FFFFFF', 0.3, emis='#FFFFFF'), bev=0)
emis_key(_M['foco'], [(0, 4.0)])
M_metal = mat('metal', '#2A2D34', 0.35, 0.8)
cil((0, 1.4, 1.75), 0.035, 8.6, M_metal, rot=(0, math.radians(90), 0))
for x in (-4.3, 4.3):
    cil((x, 1.4, 0.88), 0.04, 1.76, M_metal); cubo((x, 1.4, 0.03), (0.5, 0.5, 0.05), M_metal, bev=0.1)
ROPA = ['#2E3A5C', '#E8E2D6', '#B3423A', '#7FA8C9', '#1F1F24', '#D9B98C', '#6E8B5E', '#F0E6E0', '#3F5E8C', '#C97B5A', '#8C8FA3', '#EAD7A4']
M_chip = []; PRENDAS = []
for i in range(12):
    x = -3.85 + i * 0.7; c = ROPA[i]
    m = mat('ropa%d' % i, c, 0.85)
    partes = [cubo((x, 1.4, 1.2), (0.12, 0.62, 0.82), m, bev=0.2),
              cubo((x, 1.4 - 0.36, 1.48), (0.1, 0.22, 0.34), m, rot=(math.radians(-25), 0, 0), bev=0.2),
              cubo((x, 1.4 + 0.36, 1.48), (0.1, 0.22, 0.34), m, rot=(math.radians(25), 0, 0), bev=0.2)]
    if i % 3 == 1: partes.append(cubo((x, 1.4, 0.62), (0.12, 0.62, 0.36), m, bev=0.2))   # vestido largo
    unir(partes)
    toro((x, 1.4, 1.72), 0.07, 0.012, M_metal, rot=(0, math.radians(90), 0))
    cubo((x, 1.4, 1.62), (0.02, 0.6, 0.03), M_metal, bev=0)
    # chip: cuadradito en el lado que mira a cámara (el "rayos X" del dibujo)
    mc = mat('chip%d' % i, '#9AA3B5', 0.3, emis='#4DFF9A')
    cubo((x + 0.075, 1.15, 1.45), (0.01, 0.065, 0.065), mc, bev=0)
    M_chip.append(mc); PRENDAS.append(x)
# mesa con pilas de ropa doblada
cubo((5.6, 0.6, 0.42), (1.9, 1.2, 0.84), mat('mesa', '#F7F7F5', 0.4), bev=0.05)
M_pila = []
for j, (dx, dy) in enumerate(((-0.55, -0.2), (0.0, -0.2), (0.55, -0.2), (-0.3, 0.3), (0.3, 0.3))):
    for k in range(5):
        cubo((5.6 + dx, 0.6 + dy, 0.9 + k * 0.1), (0.42, 0.36, 0.09), mat('d%d' % ((j + k) % 12), ROPA[(j * 3 + k) % 12], 0.85), bev=0.15)
    mp = mat('chipp%d' % j, '#9AA3B5', 0.3, emis='#4DFF9A')
    cubo((5.6 + dx, 0.6 + dy - 0.19, 1.05), (0.08, 0.01, 0.08), mp, bev=0)
    M_pila.append(mp)

# ------------------------------------------------------------------ la dependienta (muñeco de bloques) con la pistola
M_piel = mat('piel', '#E9B98F', 0.6)
cuerpo = unir([cubo((0, -0.16, 0.5), (0.26, 0.26, 1.0), mat('pantalon', '#1F2430', 0.7)), cubo((0, 0.16, 0.5), (0.26, 0.26, 1.0), mat('pantalon', '#1F2430', 0.7)),
               cubo((0, 0, 1.42), (0.36, 0.7, 0.86), mat('camiseta', '#151515', 0.7)),
               cubo((0, -0.47, 1.45), (0.2, 0.2, 0.7), mat('camiseta', '#151515', 0.7)),
               cubo((0, 0, 2.12), (0.52, 0.52, 0.52), M_piel), cubo((-0.02, 0, 2.42), (0.58, 0.58, 0.14), mat('pelo', '#4A2E1E', 0.8)),
               cubo((-0.14, 0, 2.12), (0.28, 0.56, 0.42), mat('pelo', '#4A2E1E', 0.8))])
cuerpo.rotation_euler = (0, 0, math.radians(90))   # la cara (x local) mira hacia +y (la barra)
brazo = cubo((0, 0, 0), (0.2, 0.62, 0.2), mat('camiseta', '#151515', 0.7))
M_pant = mat('pant_pistola', '#10131F', 0.2, emis='#5CA8FF')
pistola = unir([cubo((0, 0, 0), (0.12, 0.34, 0.14), mat('negro', '#202228', 0.4), bev=0.2),
                cubo((0, -0.08, -0.14), (0.09, 0.09, 0.22), mat('negro', '#202228', 0.4), bev=0.2),
                cubo((0, 0.2, 0.02), (0.2, 0.06, 0.2), mat('gris', '#5A606C', 0.4), bev=0.2),
                cubo((0, -0.02, 0.075), (0.09, 0.2, 0.01), M_pant, bev=0)])
grupo = bpy.data.objects.new('dependienta', None); sc.collection.objects.link(grupo)
for ob, loc in ((cuerpo, (0, 0, 0)), (brazo, (0.32, 0.34, 1.6)), (pistola, (0.32, 0.72, 1.62))):
    ob.parent = grupo; ob.location = loc
emis_key(M_pant, [(0, 2.5)])
# ondas de lectura: anillos que salen de la pistola hacia la ropa (en el plano x-z, mirando a +y)
M_onda = mat('onda', '#5CA8FF', 0.3, emis='#5CA8FF'); emis_key(M_onda, [(0, 3.0)])
ONDAS = []
for k in range(3):
    a = toro((0, 0, 0), 1.0, 0.015, M_onda, rot=(math.radians(90), 0, 0)); a.parent = grupo; a.location = (0.32, 0.9, 1.64)
    ONDAS.append(a)
def ondas_loop(f0, f1, rmax=0.7, per=18, yfin=1.4):
    for k, a in enumerate(ONDAS):
        f = f0 + k * per // 3
        while f < f1:
            key(a, 'scale', (0.05, 0.05, 0.05), f); key(a, 'location', (0.32, 0.85, 1.64), f)
            key(a, 'scale', (rmax, rmax, rmax), f + per - 1); key(a, 'location', (0.32, 0.85 + yfin, 1.64), f + per - 1)
            f += per
for a in ONDAS: vis(a, F('r_diez', 0.08), F('r_chip_oculto', 0.0))
ondas_loop(F('r_diez', 0.08), F('r_chip_oculto', 0.0))

# recorrido de la dependienta por la barra (r_diez) y lectura de cada prenda
X0, X1 = -4.6, 4.2
key(grupo, 'location', (X0, -0.25, 0), 0); key(grupo, 'location', (X0, -0.25, 0), F('r_diez', 0.05))
key(grupo, 'location', (X1, -0.25, 0), F('r_diez', 0.95))
key(grupo, 'location', (X1, -0.25, 0), F('r_sin_ver', 0.0))
key(grupo, 'location', (-0.4, -1.4, 0), F('r_sin_ver', 0.01))
key(grupo, 'location', (-0.4, -1.4, 0), NF)
def fr_paso(x): return int(F('r_diez', 0.05) + (x - 0.32 - X0) / (X1 - X0) * (F('r_diez', 0.95) - F('r_diez', 0.05)))
for i, (x, mc) in enumerate(zip(PRENDAS, M_chip)):
    f = fr_paso(x)
    emis_key(mc, [(0, 0.0), (f, 0.0), (f + 3, 8.0), (f + 10, 3.0),
                  (F('r_chip_oculto', 0.0), 3.0), (F('r_sin_ver', 0.0), 0.0), (F('r_sin_ver', 0.45) + i, 0.0), (F('r_sin_ver', 0.45) + i + 3, 8.0), (F('r_sin_ver', 0.45) + i + 10, 3.0)])
for j, mp in enumerate(M_pila):
    emis_key(mp, [(0, 0.0), (F('r_sin_ver', 0.5) + j * 2, 0.0), (F('r_sin_ver', 0.5) + j * 2 + 3, 8.0), (F('r_sin_ver', 0.5) + j * 2 + 10, 3.0)])
# r_sin_ver: una onda grande que lo atraviesa todo (desde la pistola, de cara a la barra)
M_gran = mat('onda_g', '#5CA8FF', 0.3, emis='#5CA8FF'); emis_key(M_gran, [(0, 2.5)])
GRAN = []
for k in range(3):
    a = toro((-0.08, -0.5, 1.62), 1.0, 0.03, M_gran, rot=(math.radians(90), 0, 0))
    f0 = F('r_sin_ver', 0.08 + k * 0.17)
    key(a, 'scale', (0.05, 0.05, 0.05), f0); key(a, 'location', (-0.08, -0.5, 1.62), f0)
    key(a, 'scale', (7.0, 7.0, 7.0), f0 + 40); key(a, 'location', (-0.08, 2.6, 1.62), f0 + 40)
    vis(a, f0, f0 + 41); GRAN.append(a)

# r_chip_oculto: la etiqueta de la prenda 5 y la antena que se "transparenta"
XI = PRENDAS[5]
tag = cubo((XI + 0.11, 1.15, 1.55), (0.01, 0.13, 0.22), mat('carton', '#F2EFE6', 0.7), rot=(0, 0, 0), bev=0)
M_alu = mat('alu', '#C9CED6', 0.25, 1.0, emis='#9CC8FF')
inl = []
for k in range(5):
    zz = 1.47 + k * 0.035
    inl.append(cubo((XI + 0.12, 1.15, zz), (0.004, 0.1, 0.008), M_alu, bev=0))
inl.append(cubo((XI + 0.12, 1.15, 1.55), (0.006, 0.018, 0.018), mat('chipnegro', '#101114', 0.3), bev=0))
inlay_tag = unir(inl)
emis_key(M_alu, [(0, 0.0), (F('r_chip_oculto', 0.3), 0.0), (F('r_chip_oculto', 0.5), 3.0)])
vis(inlay_tag, F('r_chip_oculto', 0.25), NF)

# ------------------------------------------------------------------ primer plano: etiqueta de radiofrecuencia gigante (lejos, en x = 100)
CX = 100.0
cubo((CX, 2.0, 0), (60, 0.1, 40), mat('fondo_chip', '#0F1A55', 0.9, emis='#0F1A55'), bev=0)
emis_key(_M['fondo_chip'], [(0, 0.6)])
area((CX - 2, -6, 3), (math.radians(65), 0, math.radians(-15)), 6, 700)
area((CX + 4, -4, -2), (math.radians(110), 0, math.radians(30)), 4, 250, (0.8, 0.88, 1))
cubo((CX, 0.03, 0), (6.4, 0.02, 2.0), mat('pet', '#F1F3F8', 0.35, alpha=0.9), bev=0)       # lámina de plástico
M_ant = mat('antena', '#D3D8E0', 0.4, 0.55, emis='#5CA8FF')
ant = []
for lado in (-1, 1):
    x = CX + lado * 0.35
    for k in range(7):        # meandro de cada brazo
        xx = CX + lado * (0.45 + k * 0.38)
        ant.append(cubo((xx, 0, 0), (0.08, 0.02, 1.3), M_ant, bev=0))
        zz = 0.61 if k % 2 == 0 else -0.61
        ant.append(cubo((xx + lado * 0.19, 0.003, zz), (0.46, 0.014, 0.08), M_ant, bev=0))
    ant.append(cubo((x, 0.003, 0), (0.25, 0.014, 0.08), M_ant, bev=0))
ant.append(cubo((CX, 0.003, -0.32), (0.9, 0.014, 0.07), M_ant, bev=0))     # lazo alrededor del chip
ant.append(cubo((CX - 0.42, 0, -0.14), (0.07, 0.02, 0.4), M_ant, bev=0))
ant.append(cubo((CX + 0.42, 0, -0.14), (0.07, 0.02, 0.4), M_ant, bev=0))
antena = unir(ant)
M_chipg = mat('chip_g', '#15161A', 0.25, emis='#FFC21A')
chip = cubo((CX, -0.02, 0), (0.22, 0.06, 0.22), M_chipg, bev=0.1)
emis_key(M_ant, [(0, 0.0), (F('c_ondas', 0.45), 0.0), (F('c_ondas', 0.7), 2.5), (F('c_ondas', 0.95), 1.2), (F('c_contesta', 0.1), 1.2), (F('c_contesta', 0.4), 0.4)])
emis_key(M_chipg, [(0, 0.0), (F('c_ondas', 0.8), 0.0), (F('c_contesta', 0.1), 6.0), (F('c_contesta', 0.5), 3.0), (F('c_numero', 0.0), 4.0)])
# ondas que llegan desde la izquierda (la pistola) y la respuesta del chip
M_ond2 = mat('onda2', '#5CA8FF', 0.3, emis='#5CA8FF'); emis_key(M_ond2, [(0, 3.5)])
for k in range(3):
    a = toro((CX - 7, -0.3, 0), 1.0, 0.03, M_ond2, rot=(math.radians(90), 0, 0))
    f0 = F('c_ondas', 0.05 + k * 0.22)
    key(a, 'scale', (0.1, 0.1, 0.1), f0); key(a, 'scale', (9, 9, 9), f0 + 45)
    vis(a, f0, f0 + 46)
M_resp = mat('resp', '#FFD23F', 0.3, emis='#FFC21A'); emis_key(M_resp, [(0, 4.0)])
for k in range(3):
    a = toro((CX, -0.3, 0), 1.0, 0.025, M_resp, rot=(math.radians(90), 0, 0))
    f0 = F('c_contesta', 0.15 + k * 0.22)
    key(a, 'scale', (0.1, 0.1, 0.1), f0); key(a, 'scale', (5, 5, 5), f0 + 30)
    vis(a, f0, f0 + 31)

# ------------------------------------------------------------------ cámara: un movimiento por plano
bpy.ops.object.empty_add(location=(0, 0, 0)); mira = bpy.context.object
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam; cam.data.lens = 32
tt = cam.constraints.new('TRACK_TO'); tt.target = mira; tt.track_axis = 'TRACK_NEGATIVE_Z'; tt.up_axis = 'UP_Y'
CAMS = {  # plano: (cámara inicio, cámara fin, mira inicio, mira fin, lente)
 'r_diez':        ((6.6, -2.9, 2.4), (6.0, -3.3, 2.5), (-1.5, 0.9, 1.3), (2.2, 0.9, 1.3), 30),
 'r_chip_oculto': ((XI + 1.6, 0.0, 1.75), (XI + 0.9, 0.55, 1.6), (XI, 1.15, 1.5), (XI, 1.15, 1.52), 40),
 'r_sin_ver':     ((8.5, -6.0, 3.6), (7.6, -5.6, 3.3), (0.6, 1.0, 1.2), (0.9, 1.0, 1.2), 28),
 'c_pila':        ((CX - 3.5, -6.0, 1.6), (CX - 2.5, -6.4, 1.0), (CX, 0, 0), (CX, 0, 0), 35),
 'c_antena':      ((CX + 2.6, -3.2, 0.8), (CX + 0.8, -3.0, 0.5), (CX + 1.8, 0, 0), (CX + 0.4, 0, 0), 35),
 'c_ondas':       ((CX - 2.0, -8.0, 1.2), (CX - 1.5, -7.4, 0.9), (CX - 2.2, 0, 0), (CX - 1.4, 0, 0), 30),
 'c_contesta':    ((CX + 0.6, -3.2, 0.6), (CX + 0.2, -2.6, 0.4), (CX, 0, 0), (CX, 0, 0), 40),
 'c_numero':      ((CX + 1.2, -4.0, 1.2), (CX + 1.8, -5.2, 1.6), (CX, 0, 0), (CX, 0, -0.2), 35),
}
for e in TRES_D:
    c0, c1, m0, m1, lens = CAMS[e]; a, b = F(e), F(e, 1.0) - 1
    if VERT: lens *= float(arg('--lensv', 0.62))
    for fr, c, m in ((a, c0, m0), (b, c1, m1)):
        cam.location = c; cam.keyframe_insert('location', frame=fr)
        mira.location = m; mira.keyframe_insert('location', frame=fr)
        cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=fr)
# dentro de cada plano, movimiento suave; entre planos, corte seco
for ob in (cam, mira, cam.data):
    ad = ob.animation_data
    fcs = ad.action.fcurves if hasattr(ad.action, 'fcurves') else [fc for l in ad.action.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
    for fc in fcs:
        kps = fc.keyframe_points
        for i, kp in enumerate(kps):
            kp.interpolation = 'CONSTANT' if i % 2 == 1 else 'BEZIER'

# ------------------------------------------------------------------ render
cada = int(arg('--cada', 2))
frames = ([int(x) for x in arg('--frames').split(',')] if ',' in arg('--frames') else range(int(arg('--frames').split('-')[0]), int(arg('--frames').split('-')[1]) + 1)) if '--frames' in ARG else range(int(arg('--desde', 0)), NF, cada)
for fr in frames:
    p = f'{OUT}/f{fr:05d}.png'
    if os.path.exists(p) and '--rehacer' not in ARG: continue
    t0 = time.time(); sc.frame_set(fr); sc.render.filepath = p
    bpy.ops.render.render(write_still=True); print('frame', fr, round(time.time() - t0, 1), 's', flush=True)
