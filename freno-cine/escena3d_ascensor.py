# Escena 3D (Blender por script, Cycles CPU) del Short "el freno del ascensor" (estilo "invento desde cero").
# Look de cómic: colores planos y vivos + contorno negro (casco invertido con Solidify), fondo azul de marca.
# Todo genérico e inventado: postes de madera, plataforma, polea, muñeco de bloques de la marca.
# Uso: bvenv/bin/python escena3d_ascensor.py <salida> <plano> <n_fotogramas> [--desde 0] [--hasta N] [--paso 1]
#      [--pct 100] [--samples 16]
import bpy, math, sys, os, random
from mathutils import Vector, Euler

A = sys.argv
def arg(n, d=None): return A[A.index(n) + 1] if n in A else d
OUT, PLANO, NF = A[1], A[2], int(A[3])
os.makedirs(OUT, exist_ok=True)

def hexc(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1,)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(arg('--samples', 16)); sc.cycles.use_denoising = True
sc.cycles.max_bounces = 3; sc.cycles.diffuse_bounces = 1; sc.cycles.glossy_bounces = 1
sc.cycles.transmission_bounces = 0; sc.cycles.transparent_max_bounces = 6
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.resolution_percentage = int(arg('--pct', 100))
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.compression = 15
sc.view_settings.view_transform = 'Standard'
sc.render.film_transparent = False

# ---------------------------------------------------------------- materiales
_m = {}
def mat(color, rough=0.85, nombre=None):
    k = nombre or color
    if k in _m: return _m[k]
    m = bpy.data.materials.new(k); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = hexc(color); b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = 0.15
    _m[k] = m; return m

def mat_contorno():
    m = bpy.data.materials.new('contorno'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    o = nt.nodes.new('ShaderNodeOutputMaterial'); mx = nt.nodes.new('ShaderNodeMixShader')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = hexc('#141414'); em.inputs['Strength'].default_value = 1.0
    g = nt.nodes.new('ShaderNodeNewGeometry')
    nt.links.new(g.outputs['Backfacing'], mx.inputs[0])
    # cara de delante del casco (vista por detrás) = transparente; cara del fondo = negra -> solo se ve el borde
    nt.links.new(em.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
    # solo lo ven los rayos de cámara: para la luz y las sombras el contorno no existe
    lp = nt.nodes.new('ShaderNodeLightPath'); mx2 = nt.nodes.new('ShaderNodeMixShader')
    tr2 = nt.nodes.new('ShaderNodeBsdfTransparent')
    nt.links.new(lp.outputs['Is Camera Ray'], mx2.inputs[0])
    nt.links.new(tr2.outputs[0], mx2.inputs[1]); nt.links.new(mx.outputs[0], mx2.inputs[2])
    nt.links.new(mx2.outputs[0], o.inputs['Surface']); return m
CONT = mat_contorno()

def contorno(o, grosor=0.035):
    o.data.materials.append(CONT)
    s = o.modifiers.new('cont', 'SOLIDIFY'); s.thickness = grosor; s.offset = 1.0
    s.use_flip_normals = True; s.material_offset = len(o.data.materials) - 1; s.use_rim = False
    return o

def _fin(o, m, nombre, cont=0.035, liso=False):
    o.name = nombre; o.data.materials.clear(); o.data.materials.append(m)
    if liso: bpy.ops.object.shade_smooth()
    if cont: contorno(o, cont)
    return o

def caja(size, loc, m, nombre='caja', cont=0.035, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object
    o.scale = size; bpy.ops.object.transform_apply(scale=True)
    if bevel:
        b = o.modifiers.new('bv', 'BEVEL'); b.width = bevel; b.segments = 2
    return _fin(o, m, nombre, cont)

def cil(r, d, loc, m, rot=(0, 0, 0), v=40, nombre='cil', cont=0.035):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, location=loc, rotation=rot, vertices=v)
    return _fin(bpy.context.object, m, nombre, cont, liso=True)

def esfera(r, loc, m, nombre='esf', cont=0.03):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=32, ring_count=16)
    return _fin(bpy.context.object, m, nombre, cont, liso=True)

def vacio(nombre, loc=(0, 0, 0)):
    o = bpy.data.objects.new(nombre, None); sc.collection.objects.link(o); o.location = loc; return o

def hijo(o, p):
    mw = o.matrix_world.copy(); o.parent = p; o.matrix_parent_inverse = p.matrix_world.inverted(); return o

def entre(o, p1, p2, r=None):
    """Coloca un cilindro unitario (depth=1, eje Z) entre dos puntos."""
    p1, p2 = Vector(p1), Vector(p2); d = p2 - p1; L = max(d.length, 1e-4)
    o.location = (p1 + p2) / 2
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    o.scale = (1, 1, L)

# ---------------------------------------------------------------- colores
AZUL, AMAR = '#2340FF', '#FFD23F'
PARED = '#7FA0FF'; SUELO1, SUELO2 = '#F2E3C6', '#E7C99A'
MADERA, MADERA2 = '#C77B3A', '#A55E26'; HIERRO = '#4A4F5C'; CUERDA = '#E8C46A'
ROJO = '#FF4B4B'; PIEL = '#F2B58E'; PANT = '#2B2F45'

# ---------------------------------------------------------------- mundo y luz
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = hexc('#FFFFFF')
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.55
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(48), math.radians(-18), math.radians(-28)))
sun = bpy.context.object; sun.data.energy = 3.2; sun.data.angle = math.radians(2)

# suelo de baldosas grandes y pared azul
m = bpy.data.materials.new('suelo'); m.use_nodes = True; nt = m.node_tree
b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.9
ch = nt.nodes.new('ShaderNodeTexChecker'); ch.inputs['Scale'].default_value = 1.0
ch.inputs['Color1'].default_value = hexc(SUELO1); ch.inputs['Color2'].default_value = hexc(SUELO2)
tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.5, 0.5, 0.5)
nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs[0], ch.inputs['Vector'])
nt.links.new(ch.outputs['Color'], b.inputs['Base Color'])
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0)); suelo = bpy.context.object; suelo.data.materials.append(m)
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 4.0, 0), rotation=(math.pi / 2, 0, 0))
pared = bpy.context.object; pared.data.materials.append(mat(PARED, nombre='pared'))
caja((60, 0.25, 0.5), (0, 3.9, 0.25), mat('#5B7CF0', nombre='zocalo'), 'zocalo', cont=0.03)

# ---------------------------------------------------------------- estructura
PX = 1.1          # postes en x = ±PX (cara interior en ±(PX-0.13))
TOPZ = 7.4
postes = []
for s in (-1, 1):
    p = caja((0.26, 0.32, TOPZ), (s * PX, 0, TOPZ / 2), mat(MADERA, nombre='madera'), f'poste{s}', bevel=0.02)
    postes.append(p)
post_piv = vacio('postes_piv', (0, 0, 0))
for p in postes: hijo(p, post_piv)

# cremalleras (dientes de sierra) en las caras interiores
dientes = []
paso = 0.26
for s in (-1, 1):
    z = 0.6
    while z < TOPZ - 0.4:
        bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.13, depth=0.3, location=(s * (PX - 0.13 - 0.06), 0, z),
                                        rotation=(math.pi / 2, 0, 0))
        d = bpy.context.object
        d.rotation_euler = (math.pi / 2, 0, 0 if s < 0 else math.pi)
        d.scale = (1, 0.9, 1)
        _fin(d, mat('#9AA3B5', 0.5, nombre='acero'), f'diente', cont=0.018)
        dientes.append((d, z, s)); z += paso

# soporte de la polea en la pared + polea
brazo = caja((0.22, 4.0, 0.22), (0, 2.0, 8.05), mat(MADERA2, nombre='madera2'), 'brazo')
viga = caja((2.9, 0.34, 0.3), (0, 0, TOPZ + 0.15), mat(MADERA2, nombre='madera2'), 'viga', bevel=0.02)
polea = cil(0.42, 0.16, (0, 0, 7.95), mat(HIERRO, 0.4, nombre='hierro'), rot=(math.pi / 2, 0, 0), nombre='polea')
eje = cil(0.08, 0.5, (0, 0, 7.95), mat(AMAR, nombre='amar'), rot=(math.pi / 2, 0, 0), nombre='eje', cont=0.02)
radios = []
for i in range(4):
    r = caja((0.7, 0.18, 0.06), (0, 0, 7.95), mat(AMAR, nombre='amar'), 'radio', cont=0.015)
    r.rotation_euler = (0, i * math.pi / 4, 0); radios.append(r)
polea_piv = vacio('polea_piv', (0, 0, 7.95))
for o in [polea, eje] + radios: hijo(o, polea_piv)

# torno en el suelo (a la derecha) donde acaba la cuerda
torno = vacio('torno', (2.7, -0.4, 0))
for o in (caja((0.9, 0.7, 0.9), (2.7, -0.4, 0.45), mat(MADERA2, nombre='madera2'), 'torno_caja', bevel=0.03),
          cil(0.3, 0.8, (2.7, -0.4, 1.1), mat(CUERDA, nombre='cuerda'), rot=(math.pi / 2, 0, 0), nombre='tambor')):
    hijo(o, torno)

# ---------------------------------------------------------------- plataforma (todo cuelga de 'plat')
plat = vacio('plat', (0, 0, 0))
pz = []
pz.append(caja((1.7, 1.5, 0.14), (0, 0, 0.07), mat(MADERA, nombre='madera'), 'tablero', bevel=0.02))
for s in (-1, 1):   # montantes del bastidor y travesaño superior
    pz.append(caja((0.12, 0.16, 2.3), (s * 0.78, 0, 1.25), mat(MADERA2, nombre='madera2'), 'montante'))
pz.append(caja((1.7, 0.18, 0.16), (0, 0, 2.42), mat(MADERA2, nombre='madera2'), 'travesano'))
for s in (-1, 1):   # barandilla baja
    pz.append(caja((1.7, 0.06, 0.06), (0, s * 0.72, 0.62), mat(AMAR, nombre='amar'), 'baranda', cont=0.02))
pz.append(caja((0.36, 0.2, 0.12), (0, 0, 2.56), mat(HIERRO, nombre='hierro'), 'anclaje', cont=0.02))
# muelle (ballesta) sobre el travesaño
mu = caja((1.3, 0.12, 0.07), (0, 0, 2.66), mat(ROJO, 0.5, nombre='rojo'), 'muelle', cont=0.02)
pz.append(mu)
for o in pz: hijo(o, plat)
# ganchos (trinquetes): giran sobre un pivote en cada extremo del travesaño
ganchos = []
for s in (-1, 1):
    g = vacio(f'gpiv{s}', (s * 0.72, 0, 2.42)); hijo(g, plat)
    gb = caja((0.5, 0.16, 0.14), (s * 0.72 + s * 0.2, -0.05, 2.42), mat(ROJO, 0.5, nombre='rojo'), 'gancho', cont=0.022)
    hijo(gb, g); ganchos.append((g, s))

# muñeco de bloques (gorra amarilla, camiseta azul de marca)
mun = vacio('mun', (0, 0.15, 0.14)); hijo(mun, plat)
mp_ = []
for s in (-1, 1):
    mp_.append(caja((0.17, 0.2, 0.72), (s * 0.12, 0.15, 0.14 + 0.36), mat(PANT, nombre='pant'), 'pierna', cont=0.025))
mp_.append(caja((0.5, 0.3, 0.62), (0, 0.15, 0.14 + 1.03), mat(AZUL, nombre='azul'), 'cuerpo', cont=0.03, bevel=0.03))
mp_.append(esfera(0.22, (0, 0.15, 0.14 + 1.56), mat(PIEL, nombre='piel'), 'cabeza'))
mp_.append(cil(0.235, 0.12, (0, 0.15, 0.14 + 1.72), mat(AMAR, nombre='amar'), nombre='gorra', cont=0.025))
mp_.append(caja((0.3, 0.2, 0.04), (0, 0.15 - 0.22, 0.14 + 1.68), mat(AMAR, nombre='amar'), 'visera', cont=0.02))
for s in (-1, 1):
    mp_.append(esfera(0.035, (s * 0.08, 0.15 - 0.2, 0.14 + 1.6), mat('#111111', nombre='ojo'), 'ojo', cont=0))
brazos = []
for s in (-1, 1):
    bp = vacio(f'hombro{s}', (s * 0.31, 0.15, 0.14 + 1.36)); hijo(bp, mun)
    br = caja((0.13, 0.16, 0.6), (s * 0.31, 0.15, 0.14 + 1.08), mat(AZUL, nombre='azul'), 'brazo', cont=0.025)
    mano = esfera(0.08, (s * 0.31, 0.15, 0.14 + 0.74), mat(PIEL, nombre='piel'), 'mano', cont=0.02)
    hijo(br, bp); hijo(mano, bp); brazos.append((bp, s))
for o in mp_: hijo(o, mun)

# cabina de 1857 (aparece al final alrededor de la plataforma)
cab = vacio('cab', (0, 0, 0)); hijo(cab, plat)
cz = []
cz.append(caja((1.66, 0.08, 2.3), (0, 0.72, 1.29), mat('#B3262E', nombre='granate'), 'cab_fondo'))
for s in (-1, 1):
    cz.append(caja((0.08, 1.46, 2.3), (s * 0.79, 0, 1.29), mat('#B3262E', nombre='granate'), 'cab_lado'))
    cz.append(caja((0.55, 0.08, 2.3), (s * 0.56, -0.72, 1.29), mat('#B3262E', nombre='granate'), 'cab_frente'))
cz.append(caja((1.76, 1.56, 0.12), (0, 0, 2.5), mat('#D9A93A', nombre='oro'), 'cab_techo'))
cz.append(caja((0.6, 0.04, 0.9), (0, -0.74, 1.95), mat('#BFE3FF', 0.2, nombre='vidrio'), 'cab_ventana', cont=0.02))
for o in cz: hijo(o, cab)

# cuerda: tramo de la plataforma a la polea (2 trozos para poder romperla) y tramo de la polea al torno
def cuerda(n):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.045, depth=1, vertices=12)
    return _fin(bpy.context.object, mat(CUERDA, nombre='cuerda'), n, cont=0.018, liso=True)
c_baja, c_alta, c_torno = cuerda('c_baja'), cuerda('c_alta'), cuerda('c_torno')

# público (Nueva York 1854) - muñecos genéricos de colores
publico = []
random.seed(4)
CAMIS = ['#FF6B6B', '#2FD27A', '#FFA41C', '#9B5CFF', '#20C3D0', '#F45FA8']
for i in range(14):
    x = -3.4 + (i % 7) * 1.15 + random.uniform(-0.2, 0.2); y = -3.2 - (i // 7) * 1.0 + random.uniform(-0.1, 0.1)
    p = vacio(f'pub{i}', (x, y, 0)); e = 0.85 + random.uniform(-0.06, 0.08)
    c = CAMIS[i % len(CAMIS)]
    obs = [caja((0.42 * e, 0.28 * e, 0.6 * e), (x, y, 0.72 * e + 0.3 * e), mat(c, nombre=c), 'pc', cont=0.025),
           caja((0.32 * e, 0.22 * e, 0.42 * e), (x, y, 0.21 * e), mat(PANT, nombre='pant'), 'pp', cont=0.025),
           esfera(0.2 * e, (x, y, 1.55 * e), mat(PIEL, nombre='piel'), 'pcab', cont=0.025),
           cil(0.16 * e, 0.32 * e, (x, y, 1.82 * e), mat('#2B2B2B', nombre='chistera'), nombre='chist', cont=0.02)]
    for o in obs: hijo(o, p)
    publico.append(p)

# cámara
cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam)
sc.camera = cam; cam_d.lens = 35; cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 36
mira = vacio('mira')
tr = cam.constraints.new('TRACK_TO'); tr.target = mira; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'

# ---------------------------------------------------------------- utilidades de animación
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def eback(x, s=1.9):
    x = clamp(x); x -= 1; return x * x * ((s + 1) * x + s) + 1
def lerp(a, b, x): return a + (b - a) * x
def vlerp(a, b, x): return tuple(lerp(a[i], b[i], x) for i in range(3))
def ver(o, si):
    for c in [o] + list(o.children_recursive):
        c.hide_render = not si

def escala(o, k):
    k = max(k, 1e-3); o.scale = (k, k, k)

def pon_camara(loc, objetivo, lente=35):
    cam.location = loc; mira.location = objetivo; cam_d.lens = lente

def estado(h=0.0, sway=0.0, rota=None, ganchos_ab=0.0, tension=0.0, polea_ang=0.0):
    """h = altura de la plataforma; rota = z de la rotura de la cuerda (None = entera)."""
    plat.location = (0, 0, h); plat.rotation_euler = (0, sway, 0)
    for g, s in ganchos:
        # recogido: apuntando hacia arriba (90º); abierto: horizontal, se clava en los dientes
        g.rotation_euler = (0, -s * lerp(math.radians(80), math.radians(-12), ganchos_ab), 0)
    mu.scale = (1, 1, 1 + 0.6 * tension)
    polea_piv.rotation_euler = (0, polea_ang, 0)
    top = Vector((0, 0, 7.95 - 0.42)) ; anc = plat.matrix_world @ Vector((0, 0, 2.62))
    bpy.context.view_layer.update(); anc = plat.matrix_world @ Vector((0, 0, 2.62))
    salida = Vector((0.42, 0, 7.95)); tor = Vector((2.7, -0.4, 1.4))
    entre(c_torno, salida, tor)
    if rota is None:
        mid = (anc + top) / 2
        entre(c_baja, anc, mid); entre(c_alta, mid, top)
    else:
        zr, caida, recoge = rota
        # trozo bajo: cuelga flojo de la plataforma; trozo alto: sube hacia la polea
        lb = max(0.05, zr - anc.z) * (1 - 0.5 * recoge)
        entre(c_baja, anc, anc + Vector((0.25 * recoge, 0, lb * (1 - 0.4 * caida))))
        la = max(0.05, top.z - zr) * (1 - 0.85 * recoge)
        entre(c_alta, top - Vector((0, 0, la)), top)

def chispa_shake(T, amp):
    return (amp * math.sin(T * 83), 0, amp * math.cos(T * 61))

ALL_DIENTES = [d for d, _, _ in dientes]

def dientes_vis(k):
    """k 0-1: aparecen de abajo arriba."""
    for d, z, s in dientes:
        u = clamp((k * (TOPZ + 1) - z) / 0.8)
        d.hide_render = u <= 0.001
        d.scale = (eback(u) * 1.0 + 1e-3, 0.9 * eback(u) + 1e-3, eback(u) + 1e-3)

# ---------------------------------------------------------------- planos
FPS = 30
def plano(nombre, f):
    T = f / FPS; x = f / max(1, NF - 1)
    ver(post_piv, True); dientes_vis(1.0); ver(torno, True); ver(polea_piv, True); ver(plat, True)
    ver(cab, False); ver(mun, False); [ver(p, False) for p in publico]
    for o in (brazo, viga, c_baja, c_alta, c_torno): o.hide_render = False
    for bp, s in brazos: bp.rotation_euler = (0, 0, 0)
    escala(plat, 1); escala(post_piv, 1); escala(polea_piv, 1); escala(mun, 1); escala(cab, 1)
    mun.location = (0, 0.15, 0.14)

    if nombre == 'gancho':
        # flash del final: hombre arriba, cámara baja que sube; al final cortan la cuerda (cliffhanger)
        ver(mun, True); [ver(p, True) for p in publico]
        k = ease(x)
        pon_camara(vlerp((2.4, -9.5, 1.2), (1.4, -7.2, 2.0), k), (0, 0, lerp(4.6, 5.6, k)), 30)
        corte = 0.86
        if x < corte:
            estado(h=4.6, tension=0.0)
            brazos[0][0].rotation_euler = (0, math.radians(-150), 0); brazos[1][0].rotation_euler = (0, math.radians(150), 0)
        else:
            u = (x - corte) / (1 - corte)
            estado(h=4.6 - 0.18 * eout(u * 2), rota=(6.6, u, eout(u)), ganchos_ab=eout(u * 2.5))
            brazos[0][0].rotation_euler = (0, math.radians(-150), 0); brazos[1][0].rotation_euler = (0, math.radians(150), 0)

    elif nombre == 'simple':
        # de la nada: plataforma, polea y cuerda aparecen; luego la plataforma sube balanceándose
        ver(post_piv, False); viga.hide_render = True
        dientes_vis(0);
        for g, s in ganchos: ver(g, False)
        escala(plat, eback(x / 0.18)); escala(polea_piv, eback((x - 0.15) / 0.18))
        cu = x > 0.3
        for o in (c_baja, c_alta, c_torno): o.hide_render = not cu
        ver(torno, x > 0.25); escala(torno, eback((x - 0.25) / 0.15))
        sube = ease((x - 0.42) / 0.58)
        sw = math.radians(9) * math.sin(T * 5.0) * sube
        pon_camara(vlerp((0, -11.5, 3.8), (0, -12.5, 4.2), x), (0.4, 0, 3.9), 33)
        estado(h=lerp(0.0, 2.6, sube), sway=sw, tension=0.2, polea_ang=-sube * 4)

    elif nombre == 'railes':
        for g, s in ganchos: ver(g, False)
        dientes_vis(0)
        k = eback(x / 0.45, 1.3)
        post_piv.scale = (1, 1, max(k, 1e-3))
        viga.hide_render = x < 0.4
        sw = math.radians(9) * math.sin((T + 3.66) * 5.0) * (1 - ease(x / 0.6))
        pon_camara(vlerp((0, -12.5, 4.2), (-1.2, -11.8, 4.4), x), (0.3, 0, 3.9), 33)
        estado(h=lerp(2.6, 3.6, ease(x)), sway=sw, tension=0.2, polea_ang=-4 - x * 2)

    elif nombre == 'cae':
        for g, s in ganchos: ver(g, False)
        dientes_vis(0)
        rt = 0.3
        if x < rt:
            estado(h=3.6, tension=0.2); dz = (0, 0, 0)
        else:
            u = (x - rt) / (1 - rt); tc = 0.5   # tc: momento del golpe
            if u < tc:
                h = 3.6 - 3.6 * (u / tc) ** 2
            else:
                v = (u - tc) / (1 - tc); h = 0.25 * abs(math.sin(v * math.pi * 2)) * (1 - v) ** 2
            estado(h=max(0, h), rota=(6.4, u, eout(u * 1.5)), sway=math.radians(6) * (u > tc) * math.sin(u * 30) * (1 - u))
        sh = 0.12 * max(0, 1 - abs(x - (rt + 0.5 * (1 - rt))) / 0.08) if x > rt else 0
        pon_camara(vlerp((-1.2, -11.8, 4.4), (-0.6, -10.6, 3.6), x), (0.3 + sh * math.sin(T * 90), 0, 3.4 + sh), 33)

    elif nombre == 'dientes':
        for g, s in ganchos: ver(g, False)
        dientes_vis(ease(x / 0.85))
        estado(h=3.0, tension=0.2)
        pon_camara(vlerp((-3.6, -8.6, 3.0), (-2.6, -6.4, 4.4), ease(x)), (-0.6, 0, lerp(3.2, 4.6, x)), 32)

    elif nombre == 'ganchos':
        # primer plano del gancho derecho: la cuerda tensa lo mantiene recogido
        k = eback(x / 0.3)
        for g, s in ganchos: ver(g, True); escala(g, k)
        estado(h=3.0, tension=0.25 + 0.08 * math.sin(T * 6), ganchos_ab=0.0)
        pon_camara(vlerp((-0.2, -3.6, 5.2), (0.0, -3.0, 5.5), ease(x)), (0.75, 0, 5.45), 30)

    elif nombre == 'freno':
        rt = 0.18; ct = 0.42
        if x < rt:
            estado(h=3.0, tension=0.3); sh = 0
        else:
            u = (x - rt)
            caida = min(0.32, 4.0 * (u ** 2) * 6)
            ab = eout((x - rt) / 0.12)
            estado(h=3.0 - caida, rota=(6.2, clamp(u * 3), eout(u * 3)), ganchos_ab=ab, tension=0.0)
            sh = 0.08 * max(0, 1 - abs(x - ct) / 0.1)
        k = ease((x - 0.55) / 0.45)
        pon_camara(vlerp((0.0, -3.0, 5.5), (2.6, -8.0, 4.8), k), (lerp(0.75, 0.2, k) + sh * math.sin(T * 90), 0, lerp(5.3, 4.2, k) + sh), lerp(30, 32, k))

    elif nombre == 'quieta':
        ver(mun, True); escala(mun, eback(x / 0.35))
        estado(h=2.68, rota=(6.2, 1, 1), ganchos_ab=1.0)
        a = math.radians(150) * eback((x - 0.25) / 0.3)
        brazos[0][0].rotation_euler = (0, -a, 0); brazos[1][0].rotation_euler = (0, a, 0)
        pon_camara(vlerp((2.6, -8.0, 4.8), (2.2, -9.6, 4.4), x), (0.2, 0, 4.0), 32)

    elif nombre == 'expo':
        ver(mun, True); estado(h=4.6, tension=0.0)
        a = math.radians(150); brazos[0][0].rotation_euler = (0, -a, 0); brazos[1][0].rotation_euler = (0, a, 0)
        for i, p in enumerate(publico):
            ver(p, True); escala(p, eback((x - i * 0.03) / 0.2))
            p.location.z = 0.12 * abs(math.sin(T * 7 + i))   # aplauden / saltan
        pon_camara(vlerp((3.2, -12.8, 2.2), (2.0, -13.6, 2.8), x), (0, -1.0, 3.8), 30)

    elif nombre == 'cabina':
        ver(mun, True); ver(cab, True)
        for g, s in ganchos: ver(g, True)
        k = eback((x - 0.08) / 0.35)
        cab.scale = (1, 1, max(1e-3, k))
        mun.location = (0, 0.0, 0.14)
        estado(h=lerp(1.2, 3.8, ease((x - 0.45) / 0.55)), tension=0.2, polea_ang=-ease((x - 0.45) / 0.55) * 4)
        pon_camara(vlerp((1.8, -8.6, 2.8), (1.0, -10.6, 4.2), x), (0, 0, lerp(2.4, 4.6, ease(x))), 32)

    elif nombre == 'cta':
        ver(mun, True); ver(cab, True)
        mun.location = (0, 0.0, 0.14)
        estado(h=lerp(3.8, 5.6, ease(x)), tension=0.2, polea_ang=-4 - x * 3)
        pon_camara(vlerp((1.0, -10.6, 4.2), (0.6, -13.0, 4.6), ease(x)), (0, 0, lerp(4.6, 5.2, x)), 32)

desde, hasta, pasoF = int(arg('--desde', 0)), int(arg('--hasta', NF)), int(arg('--paso', 1))
for f in range(desde, min(hasta, NF), pasoF):
    plano(PLANO, f)
    bpy.context.view_layer.update()
    sc.render.filepath = os.path.join(OUT, f'{PLANO}_{f:04d}.png')
    bpy.ops.render.render(write_still=True)
    print('ok', PLANO, f, flush=True)
