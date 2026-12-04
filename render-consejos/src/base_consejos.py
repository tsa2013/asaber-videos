# Escenas 3D (Blender por script, Cycles CPU) de los Shorts de humor "Consejos que nadie pidió".
# Todo genérico e inventado: muñeco de bloques propio (gorra amarilla y camiseta azul de la marca), cocina, calle con
# panadería, playa; motor de cohete, avión y excavadora de rueda genéricos, sin logos ni libreas.
# Uso: bvenv/bin/python escena3d_consejos.py <carpeta_salida> <plano1,plano2|todos> [--pct 67] [--samples 16]
import bpy, bmesh, math, sys, os, random
from mathutils import Vector

ARG = sys.argv
def arg(n, d=None): return ARG[ARG.index(n) + 1] if n in ARG else d
OUT = '/tmp/'

def hexc(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1,)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); _mats.clear()
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.cycles.samples = int(arg('--samples', 16)); sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 2
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    sc.render.resolution_percentage = int(arg('--pct', 67))
    sc.render.image_settings.file_format = 'PNG'
    for vt, lk in (('AgX', 'AgX - Punchy'), ('AgX', 'Punchy')):
        try: sc.view_settings.view_transform = vt; sc.view_settings.look = lk; break
        except Exception: pass
    sc.view_settings.exposure = 0.0
    return sc

_mats = {}
def mat(color, rough=0.6, metal=0.0, coat=0.0, emis=None, es=0.0, alpha=1.0, nombre=None):
    key = nombre or (color, rough, metal, coat, emis, es, alpha)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new(str(nombre or color)); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = hexc(color); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if coat: b.inputs['Coat Weight'].default_value = coat
    if alpha < 1: b.inputs['Alpha'].default_value = alpha
    if emis: b.inputs['Emission Color'].default_value = hexc(emis); b.inputs['Emission Strength'].default_value = es
    _mats[key] = m; return m

def luzmat(color, fuerza, nombre):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    o = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission')
    e.inputs['Color'].default_value = hexc(color); e.inputs['Strength'].default_value = fuerza
    nt.links.new(e.outputs[0], o.inputs['Surface']); return m

def damero(c1, c2, escala, nombre, rough=0.5):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough
    ch = nt.nodes.new('ShaderNodeTexChecker'); ch.inputs['Scale'].default_value = escala
    ch.inputs['Color1'].default_value = hexc(c1); ch.inputs['Color2'].default_value = hexc(c2)
    tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], ch.inputs['Vector'])
    nt.links.new(ch.outputs['Color'], b.inputs['Base Color']); return m

def caja(size, loc, m, bevel=0.0, rot=(0, 0, 0), nombre='caja'):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.name = nombre; o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        bv = o.modifiers.new('bv', 'BEVEL'); bv.width = bevel; bv.segments = 2
    o.data.materials.append(m); return o

def cil(r, d, loc, m, rot=(0, 0, 0), v=32, r2=None, nombre='cil', tapa=True):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, location=loc, rotation=rot, vertices=v,
                                            end_fill_type='NGON' if tapa else 'NOTHING')
    else:
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, depth=d, location=loc, rotation=rot, vertices=v,
                                        end_fill_type='NGON' if tapa else 'NOTHING')
    o = bpy.context.object; o.name = nombre; o.data.materials.append(m); return o

def esfera(r, loc, m, esc=(1, 1, 1), nombre='esf'):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=32, ring_count=16)
    o = bpy.context.object; o.scale = esc; o.name = nombre; o.data.materials.append(m)
    bpy.ops.object.shade_smooth(); return o

def texto(s, loc, size, m, rot=(math.pi / 2, 0, 0), extr=0.02):
    bpy.ops.object.text_add(location=loc, rotation=rot)
    o = bpy.context.object; o.data.body = s; o.data.size = size; o.data.align_x = 'CENTER'; o.data.align_y = 'CENTER'
    o.data.extrude = extr
    fnt = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
    if os.path.exists(fnt): o.data.font = bpy.data.fonts.load(fnt)
    o.data.materials.append(m); return o

def grupo(objs, nombre):
    e = bpy.data.objects.new(nombre, None); bpy.context.scene.collection.objects.link(e)
    for o in objs: o.parent = e
    return e

def camara(loc, mira, lente=30):
    bpy.ops.object.camera_add(location=loc)
    c = bpy.context.object; c.data.lens = lente; c.data.clip_end = 2000
    d = Vector(mira) - Vector(loc); c.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = c; return c

def cielo(color='#BFE3FF', fuerza=1.0):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = hexc(color); bg.inputs['Strength'].default_value = fuerza

def sol(rot=(50, 0, 30), e=3.5, color=(1, 0.96, 0.9)):
    bpy.ops.object.light_add(type='SUN', rotation=tuple(math.radians(a) for a in rot))
    l = bpy.context.object; l.data.energy = e; l.data.color = color; l.data.angle = math.radians(8); return l

def area(loc, mira, e=800, size=6, color=(1, 1, 1)):
    bpy.ops.object.light_add(type='AREA', location=loc)
    l = bpy.context.object; l.data.energy = e; l.data.size = size; l.data.color = color
    d = Vector(mira) - Vector(loc); l.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); return l

def render(nombre):
    bpy.context.scene.render.filepath = OUT + nombre + '.png'
    bpy.ops.render.render(write_still=True); print('render', nombre, flush=True)

# ------------------------------------------------------------------ muñeco de bloques propio
PIEL, PIEL_T = '#F2C29B', '#3A2E2A'
def muneco(x, y, ang=0.0, tiznado=False, brazo_d=0.0, brazo_i=0.0, sostiene=None, cara='sonrisa', esc=1.0, pelo_quemado=False,
           arena=False):
    """Muñeco de ~1,8 m que mira hacia -Y (hacia la cámara) cuando ang=0. brazo_*: ángulo hacia delante (rad).
    sostiene: None | 'pan' | 'barra' | 'pala' | 'cubo'."""
    piel = mat(PIEL_T if tiznado else PIEL, 0.7)
    cami = mat('#2340FF' if not tiznado else '#1A1F45', 0.7)
    panta = mat('#2B2F3A', 0.8); zap = mat('#F4F4F4' if not tiznado else '#5A5A5A', 0.6)
    if arena: piel = mat('#D9B77A', 0.9); cami = mat('#7C86C8', 0.9)
    ob = []
    for s in (-1, 1):
        ob.append(caja((0.24, 0.26, 0.78), (s * 0.15, 0, 0.47), panta, bevel=0.02))
        ob.append(caja((0.26, 0.34, 0.12), (s * 0.15, -0.04, 0.06), zap, bevel=0.03))
    ob.append(caja((0.64, 0.36, 0.7), (0, 0, 1.2), cami, bevel=0.03))
    # brazos con pivote en el hombro
    for s, a in ((1, brazo_d), (-1, brazo_i)):
        bpy.ops.object.empty_add(location=(s * 0.44, 0, 1.5)); hp = bpy.context.object
        br = caja((0.2, 0.22, 0.66), (s * 0.44, 0, 1.2), cami, bevel=0.02)
        ma = caja((0.18, 0.2, 0.16), (s * 0.44, 0, 0.82), piel, bevel=0.02)
        br.parent = hp; ma.parent = hp
        br.matrix_parent_inverse = hp.matrix_world.inverted(); ma.matrix_parent_inverse = hp.matrix_world.inverted()
        hp.rotation_euler = (-a, 0, 0); ob.append(hp)
        if s == 1 and sostiene:
            mano = (s * 0.44, -0.66 * math.sin(a) - 0.0, 1.5 - 0.66 * math.cos(a))
            if sostiene == 'pan':
                p = caja((0.05, 0.3, 0.32), (mano[0] - 0.05, mano[1] - 0.12, mano[2] + 0.12), mat('#E8B86A', 0.9), bevel=0.04)
                ob.append(p)
            elif sostiene == 'barra':
                p = cil(0.07, 0.9, (mano[0], mano[1] - 0.1, mano[2] + 0.12), mat('#D8963E', 0.8), rot=(0.4, 0, 0.3), v=12)
                ob.append(p)
            elif sostiene == 'pala':
                p1 = cil(0.025, 0.7, (mano[0], mano[1] - 0.1, mano[2] - 0.2), mat('#E23B3B', 0.5), v=8)
                p2 = caja((0.2, 0.04, 0.22), (mano[0], mano[1] - 0.1, mano[2] - 0.6), mat('#E23B3B', 0.5), bevel=0.02)
                ob += [p1, p2]
    # cabeza
    hz = 1.82
    ob.append(caja((0.52, 0.5, 0.52), (0, 0, hz), piel, bevel=0.03))
    ojo = mat('#15151A', 0.3)
    for s in (-1, 1):
        if cara == 'aturdido':
            ob.append(caja((0.1, 0.02, 0.025), (s * 0.12, -0.255, hz + 0.05), mat('#FFFFFF', 0.4), rot=(0, 0.6, 0)))
            ob.append(caja((0.1, 0.02, 0.025), (s * 0.12, -0.255, hz + 0.05), mat('#FFFFFF', 0.4), rot=(0, -0.6, 0)))
        else:
            ob.append(caja((0.075, 0.02, 0.1), (s * 0.12, -0.255, hz + 0.05), ojo))
            ob.append(caja((0.03, 0.021, 0.035), (s * 0.12 + 0.015, -0.262, hz + 0.075), mat('#FFFFFF', 0.3)))
    if cara == 'sonrisa':
        ob.append(caja((0.2, 0.02, 0.035), (0, -0.255, hz - 0.12), mat('#8A3B2E', 0.6)))
        for s in (-1, 1): ob.append(caja((0.04, 0.02, 0.035), (s * 0.11, -0.255, hz - 0.095), mat('#8A3B2E', 0.6)))
    elif cara in ('susto', 'aturdido'):
        ob.append(caja((0.12, 0.02, 0.12), (0, -0.255, hz - 0.12), mat('#5A1E18', 0.6)))
    if not tiznado:
        for s in (-1, 1): ob.append(caja((0.07, 0.015, 0.045), (s * 0.19, -0.256, hz - 0.06), mat('#F28B8B', 0.8)))
    # gorra amarilla (o pelo quemado)
    if pelo_quemado:
        rnd = random.Random(3); negro = mat('#1B1A1A', 0.9)
        for i in range(26):
            px, py = rnd.uniform(-0.26, 0.26), rnd.uniform(-0.24, 0.24)
            ob.append(caja((0.09, 0.09, rnd.uniform(0.18, 0.4)), (px, py, hz + 0.32), negro,
                           rot=(rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6), 0)))
        humo = mat('#4A4A4A', 1.0)
        for i in range(3): ob.append(esfera(0.12 + 0.05 * i, (0.1 * i - 0.1, 0.05, hz + 0.75 + 0.2 * i), humo))
    else:
        gor = mat('#FFD23F', 0.6)
        ob.append(caja((0.56, 0.54, 0.16), (0, 0.0, hz + 0.31), gor, bevel=0.03))
        ob.append(caja((0.5, 0.3, 0.04), (0, -0.38, hz + 0.25), gor, bevel=0.015))
        if arena: ob.append(caja((0.58, 0.56, 0.05), (0, 0, hz + 0.41), mat('#D9B77A', 1.0)))
    g = grupo(ob, 'muneco'); g.location = (x, y, 0); g.rotation_euler = (0, 0, ang); g.scale = (esc, esc, esc)
    return g

# ------------------------------------------------------------------ motor de cohete genérico (tipo metano)
def motor(loc, rot=(0, 0, 0), esc=1.0, fuego=False):
    acero = mat('#9DA3AD', 0.32, 0.9); oscuro = mat('#3A3D44', 0.5, 0.7); cobre = mat('#B87333', 0.35, 1.0)
    ob = []
    # tobera: cono abierto con espesor (eje Z, la boca abajo)
    t = cil(0.65, 1.6, (0, 0, 0.8), oscuro, r2=0.22, v=48, tapa=False); so = t.modifiers.new('s', 'SOLIDIFY'); so.thickness = 0.03; ob.append(t)
    ob.append(cil(0.22, 0.25, (0, 0, 1.72), acero, v=32))
    ob.append(cil(0.3, 0.55, (0, 0, 2.1), acero, v=32))
    ob.append(esfera(0.33, (0, 0, 2.45), acero, esc=(1, 1, 0.55)))
    # turbobombas y tuberías
    for s in (-1, 1):
        ob.append(cil(0.17, 0.55, (s * 0.45, 0.05, 2.25), acero, v=24))
        ob.append(cil(0.2, 0.18, (s * 0.45, 0.05, 2.6), cobre, v=24))
        bpy.ops.mesh.primitive_torus_add(major_radius=0.32, minor_radius=0.05, location=(s * 0.25, 0.25, 1.9), rotation=(math.pi / 2, 0, 0))
        tt = bpy.context.object; tt.data.materials.append(acero); ob.append(tt)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.62, minor_radius=0.04, location=(0, 0, 0.05)); r = bpy.context.object; r.data.materials.append(acero); ob.append(r)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.36, minor_radius=0.04, location=(0, 0, 1.25)); r = bpy.context.object; r.data.materials.append(acero); ob.append(r)
    if fuego:
        f1 = cil(0.95, 2.6, (0, 0, -1.3), luzmat('#FF6FD0', 16, 'llama1'), r2=0.6, v=32)
        f2 = cil(0.55, 1.6, (0, 0, -0.8), luzmat('#FFFFFF', 30, 'llama2'), r2=0.45, v=32)
        f3 = cil(0.75, 1.2, (0, 0, -3.1), luzmat('#FFB347', 18, 'llama3'), r2=0.6, v=32)
        ob += [f1, f2, f3]
        bpy.ops.object.light_add(type='POINT', location=(0, 0, -2.5)); l = bpy.context.object
        l.data.energy = 60000; l.data.color = (1, 0.6, 0.8); l.data.shadow_soft_size = 1.5; ob.append(l)
    g = grupo(ob, 'motor'); g.location = loc; g.rotation_euler = rot; g.scale = (esc, esc, esc); return g

def soporte():
    m = mat('#55606E', 0.5, 0.6)
    for x in (2.6, 3.8): caja((0.15, 0.9, 1.0), (x, 1.6, 0.5), m)
    caja((1.6, 1.0, 0.12), (3.2, 1.6, 0.06), m)

# ------------------------------------------------------------------ cocina
def cocina(ruina=False):
    pared = mat('#F6E7C8' if not ruina else '#3B3430', 0.85)
    azulejo = damero('#FFFFFF', '#CFE3FF', 6, 'azulejo') if not ruina else mat('#2A2624', 0.9)
    suelo = damero('#E9E2D6', '#C9BBA6', 2, 'suelo') if not ruina else mat('#2C2725', 0.9)
    madera = mat('#C98B52' if not ruina else '#2B2018', 0.6)
    encimera = mat('#F2F2F2' if not ruina else '#3C3C3C', 0.25)
    caja((30, 30, 0.1), (0, 0, -0.05), suelo)
    caja((24, 0.2, 12), (0, 3.2, 6), pared)
    caja((0.2, 10, 12), (-5.0, 0, 6), pared)
    caja((24, 12, 0.2), (0, 0, 6.5), mat('#FFFFFF', 0.9))
    caja((7, 0.05, 1.3), (-0.5, 3.08, 1.6), azulejo)
    # muebles bajos y encimera
    if not ruina:
        caja((7, 0.7, 0.88), (-0.5, 2.7, 0.44), madera, bevel=0.02)
        for i in range(5): caja((0.04, 0.02, 0.3), (-3.5 + 1.4 * i + 0.55, 2.34, 0.62), mat('#888888', 0.3, 1.0))
        caja((7.1, 0.8, 0.07), (-0.5, 2.7, 0.92), encimera, bevel=0.01)
        # muebles altos
        caja((4, 0.45, 0.9), (-2.0, 2.9, 3.1), madera, bevel=0.02)
        # ventana
        caja((1.6, 0.06, 1.2), (2.2, 3.1, 3.0), luzmat('#DDF2FF', 2.5, 'ventana'))
        caja((1.75, 0.08, 0.08), (2.2, 3.06, 3.0), mat('#FFFFFF', 0.4)); caja((0.08, 0.08, 1.3), (2.2, 3.06, 3.0), mat('#FFFFFF', 0.4))
        # tostadora con dos rebanadas
        tos = mat('#E14B4B', 0.25, 0.3, coat=0.8)
        caja((0.5, 0.3, 0.32), (0.3, 2.65, 1.12), tos, bevel=0.06)
        caja((0.06, 0.08, 0.06), (0.58, 2.6, 1.08), mat('#222222', 0.4))
        for s in (-1, 1): caja((0.03, 0.22, 0.2), (0.3 + s * 0.08, 2.65, 1.33), mat('#E8B86A', 0.9), bevel=0.02)
        # tarro, plantas
        cil(0.12, 0.3, (-1.5, 2.7, 1.1), mat('#7FC8A9', 0.3), v=24)
        cil(0.14, 0.22, (-2.6, 2.75, 1.06), mat('#F2A65A', 0.5), v=24)
        esfera(0.22, (-2.6, 2.75, 1.3), mat('#3E9B5B', 0.8))
    else:
        rnd = random.Random(11)
        pal = ['#3B2B22', '#2E2E2E', '#4A3A30', '#252525', '#5A2A22', '#1E1E1E']
        for i in range(70):
            s = rnd.uniform(0.12, 0.5)
            caja((s, s * rnd.uniform(0.6, 1.4), s * rnd.uniform(0.3, 1)), (rnd.uniform(-4.5, 4), rnd.uniform(-1, 3), s * 0.25),
                 mat(rnd.choice(pal), 0.9), rot=(rnd.uniform(0, 1), rnd.uniform(0, 1), rnd.uniform(0, 3)))
        # restos de la encimera y la tostadora chafada
        caja((2.5, 0.7, 0.5), (-2.5, 2.7, 0.25), madera, rot=(0, 0.15, 0))
        caja((1.6, 0.8, 0.07), (-2.2, 2.6, 0.55), encimera, rot=(0, 0.3, 0.1))
        caja((0.6, 0.4, 0.08), (0.4, 1.6, 0.04), mat('#5A1E1E', 0.5), rot=(0, 0, 0.4))
        # agujero quemado en la pared con luz de fuera
        caja((2.4, 0.3, 2.0), (1.6, 3.2, 2.6), luzmat('#FFD9A0', 3.5, 'agujero'))
        for i in range(4):
            esfera(rnd.uniform(0.2, 0.4), (rnd.uniform(-3, 3), rnd.uniform(0.5, 3), rnd.uniform(2.5, 4.5)), mat('#5E5A58', 1.0, alpha=1.0))
    bpy.ops.object.light_add(type='POINT', location=(0, -1, 4.2)); l = bpy.context.object; l.data.energy = 900 if not ruina else 300

# ------------------------------------------------------------------ calle con panadería
FACH = ['#F6B5A8', '#FCE1A8', '#B8E0D2', '#C9C3F0', '#F7D1E4', '#BFD7F5']
def calle(ruina=False):
    asf = mat('#4A4E58', 0.85); acera = mat('#D9D4CC', 0.85)
    caja((60, 400, 0.1), (0, 120, -0.05), asf)
    for s in (-1, 1): caja((4, 400, 0.18), (s * 7, 120, 0.04), acera)
    rnd = random.Random(5)
    raya = mat('#F2F2F2', 0.6)
    for k in range(30): caja((0.2, 3, 0.012), (0, -10 + k * 8, 0.006), raya)
    for s in (-1, 1):
        y = -12
        while y < 160:
            an = rnd.choice([8, 10, 12]); al = rnd.choice([9, 12, 15])
            c = rnd.choice(FACH)
            if ruina:
                for i in range(int(an * 1.4)):
                    q = rnd.uniform(0.6, 2.2)
                    caja((q, q, q * 0.7), (s * rnd.uniform(9.5, 16), y + rnd.uniform(0, an), q * 0.3),
                         mat(rnd.choice([c, '#8C8A86', '#6E6A66', c]), 0.9), rot=(rnd.uniform(0, 1), rnd.uniform(0, 1), rnd.uniform(0, 3)))
                caja((8, an - 0.4, rnd.uniform(1.5, 3.5)), (s * 13, y + an / 2, 0.8), mat('#6E6A66', 0.95))
            else:
                caja((8, an - 0.4, al), (s * 13, y + an / 2, al / 2), mat(c, 0.85))
                caja((8.3, an - 0.2, 0.35), (s * 13, y + an / 2, al), mat('#FFFFFF', 0.7))
                for p in range(int((al - 4) / 3)):
                    for k in range(int((an - 1.6) / 2.4)):
                        caja((0.08, 1.1, 1.4), (s * 8.98, y + 1.4 + k * 2.4 + 0.5, 4.8 + p * 3), mat('#5D7BA8', 0.15))
            y += an
    # panadería (fachada izquierda cerca de cámara)
    if not ruina:
        caja((0.1, 7, 2.6), (-8.95, 6, 1.5), luzmat('#FFE2A8', 1.6, 'escaparate'))
        for i in range(8):
            caja((1.2, 0.85, 0.08), (-8.4, 2.6 + i * 0.88, 3.3), mat('#E23B3B' if i % 2 else '#FFFFFF', 0.7), rot=(0, -0.45, 0))
        t = texto('PANADERÍA', (-8.85, 6, 4.4), 0.95, mat('#7A3E12', 0.5), rot=(math.pi / 2, 0, math.pi / 2), extr=0.05)
        caja((0.12, 6.4, 1.3), (-8.96, 6, 4.4), mat('#FFF4DC', 0.6))
    else:
        # cartel caído
        caja((3.5, 1.0, 0.1), (-4.5, 6, 0.3), mat('#FFF4DC', 0.6), rot=(0.3, 0, 0.5))
        texto('PANADERÍA', (-4.5, 6, 0.42), 0.5, mat('#7A3E12', 0.5), rot=(0.3, 0, 0.5 + math.pi / 2 * 0), extr=0.03)
        rnd2 = random.Random(9)
        for i in range(6):
            cil(0.07, 0.5, (rnd2.uniform(-6, -2), rnd2.uniform(3, 9), 0.1), mat('#D8963E', 0.8), rot=(math.pi / 2, 0, rnd2.uniform(0, 3)), v=10)

# ------------------------------------------------------------------ avión de pasajeros genérico de dos pisos, sin librea
def avion(loc, ang=0.0):
    blanco = mat('#F4F6F9', 0.35, coat=0.6); gris = mat('#B9C0CC', 0.4, 0.4); azul = mat('#2340FF', 0.5)
    vent = mat('#1A2333', 0.1)
    ob = []
    L = 70; R = 3.6
    f = cil(R, L * 0.72, (0, 0, 0), blanco, rot=(math.pi / 2, 0, 0), v=48); f.scale = (1, 1.17, 1); ob.append(f)   # eje Y
    n = esfera(R, (0, -L * 0.36, 0), blanco, esc=(1, 2.2, 1.17)); ob.append(n)
    tc = cil(R, L * 0.25, (0, L * 0.36 + L * 0.125, 0.9), blanco, rot=(-math.pi / 2, 0, 0), r2=0.6, v=48); tc.scale = (1, 1.17, 1); ob.append(tc)
    # ventanillas (dos pisos) y cabina
    for s in (-1, 1):
        for piso in (-0.6, 1.9):
            ob.append(caja((0.05, L * 0.6, 0.35), (s * (R * 0.99 if piso < 0 else R * 0.85), -2, piso), vent))
    ob.append(caja((2.6, 0.6, 0.55), (0, -L * 0.36 - 6.8, 1.6), vent, rot=(0.55, 0, 0)))
    # alas
    for s in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1); w = bpy.context.object
        bm = bmesh.new(); bm.from_mesh(w.data)
        for v in bm.verts:
            x = (v.co.x + 0.5); y = v.co.y; z = v.co.z
            ex = s * (R + x * 36); cuerda = 14 - x * 10
            v.co.x = ex; v.co.y = -2 + x * 16 + y * cuerda; v.co.z = -1.8 + x * 2.2 + z * (0.8 - x * 0.5)
        bm.to_mesh(w.data); bm.free(); w.data.materials.append(blanco); ob.append(w)
        for k, xx in enumerate((11, 22)):
            yy = -2 + (xx - R) / 36 * 16 - 3.5
            ob.append(cil(1.5, 5.5, (s * xx, yy, -3.0 + (xx - R) / 36 * 2.2), gris, rot=(math.pi / 2, 0, 0), v=32))
            ob.append(cil(1.2, 0.2, (s * xx, yy - 2.8, -3.0 + (xx - R) / 36 * 2.2), mat('#2A2E36', 0.4, 0.6), rot=(math.pi / 2, 0, 0), v=32))
        # estabilizador
        bpy.ops.mesh.primitive_cube_add(size=1); hs = bpy.context.object
        bm = bmesh.new(); bm.from_mesh(hs.data)
        for v in bm.verts:
            x = v.co.x + 0.5; v.co.x = s * (1 + x * 13); v.co.y = L * 0.43 + x * 6 + v.co.y * (7 - x * 4); v.co.z = 1.2 + v.co.z * 0.5
        bm.to_mesh(hs.data); bm.free(); hs.data.materials.append(blanco); ob.append(hs)
    # deriva con franja de la marca
    bpy.ops.mesh.primitive_cube_add(size=1); vt = bpy.context.object
    bm = bmesh.new(); bm.from_mesh(vt.data)
    for v in bm.verts:
        z = v.co.z + 0.5; v.co.z = 3 + z * 14; v.co.y = L * 0.4 + z * 8 + v.co.y * (12 - z * 7); v.co.x *= 0.6
    bm.to_mesh(vt.data); bm.free(); vt.data.materials.append(azul); ob.append(vt)
    # tren de aterrizaje
    for (xx, yy) in ((0, -L * 0.33), (-2.5, 2), (2.5, 2), (-5, 4), (5, 4)):
        ob.append(cil(0.25, 3.2, (xx, yy, -4.6), gris, v=12))
        for dx in (-0.45, 0.45): ob.append(cil(0.65, 0.4, (xx + dx, yy, -6.2), mat('#1C1C1C', 0.8), rot=(0, math.pi / 2, 0), v=24))
    g = grupo(ob, 'avion'); g.location = loc; g.rotation_euler = (0, 0, ang); return g

# ------------------------------------------------------------------ playa
def playa(crater=False):
    arena = mat('#F1D9A3', 0.95); mar = mat('#2FA4D9', 0.08, coat=1.0)
    cielo('#9ED8FF', 1.1)
    if not crater:
        caja((400, 400, 0.2), (0, 150, -0.1), arena)
        caja((800, 600, 0.2), (0, 420, -0.12), mar)
    else:
        H, C = 50, 70          # medio lado del hoyo y centro en Y
        caja((400, C - H + 200, 0.2), (0, (C - H - 200) / 2 + 0, -0.1), arena)       # delante
        caja((400, 600, 0.2), (0, C + H + 300, -0.12), mar)                         # detrás: el mar llega al borde
        for sx in (-1, 1): caja((200 - H, 2 * H, 0.2), (sx * (H + (200 - H) / 2), C, -0.1), arena)
        ledge = mat('#E0C08A', 1.0); pared = mat('#9C7A4C', 1.0); prof = 5.0
        for i in range(7):
            h0 = H - i * 6.5; h1 = h0 - 6.5; z = -i * prof
            for sx in (-1, 1):   # paredes verticales del escalón
                caja((0.6, 2 * h0, prof), (sx * h0, C, z - prof / 2), pared)
                caja((2 * h0, 0.6, prof), (0, C + sx * h0, z - prof / 2), pared)
            if i < 6:
                for sx in (-1, 1):   # repisa horizontal
                    caja((h0 - h1, 2 * h0, 0.3), (sx * (h0 + h1) / 2, C, z - prof), ledge)
                    caja((2 * h1, h0 - h1, 0.3), (0, C + sx * (h0 + h1) / 2, z - prof), ledge)
        hb = H - 6 * 6.5
        caja((2 * hb, 2 * hb, 0.3), (0, C, -7 * prof + 0.2), mat('#2B83B5', 0.05, coat=1.0))   # agua en el fondo
        caja((50, 6, 3), (0, C + H - 1, -2.5), mar, rot=(1.1, 0, 0))                            # el mar cayendo por el borde
        rnd = random.Random(4)
        for i in range(0):
            q = rnd.uniform(1.5, 4); x = rnd.uniform(-H - 15, H + 15)
            esfera(q, (x, C - H - rnd.uniform(1, 12), 0), mat('#E3C68C', 1.0), esc=(1.6, 1.6, 0.5))
    # sombrilla y toalla
    if not crater:
        cil(0.05, 2.4, (2.4, 3.0, 1.2), mat('#FFFFFF', 0.4), v=8)
        bpy.ops.mesh.primitive_cone_add(radius1=1.6, radius2=0.05, depth=0.6, location=(2.4, 3.0, 2.5), vertices=12)
        c = bpy.context.object; c.data.materials.append(mat('#E23B3B', 0.6))
        caja((1.0, 1.9, 0.02), (2.2, 1.6, 0.01), damero('#FFD23F', '#2340FF', 3, 'toalla'))
        cil(0.18, 0.28, (-0.9, -0.2, 0.14), mat('#2FB36E', 0.4), v=24, r2=0.22)
        cil(0.35, 0.06, (-0.3, 0.6, 0.0), mat('#C9A66B', 1.0), v=24)   # agujerito
    else:
        cil(0.05, 2.4, (2.0, 9.0, 0.15), mat('#FFFFFF', 0.4), rot=(0, math.pi / 2, 0.3), v=8)
        bpy.ops.mesh.primitive_cone_add(radius1=1.6, radius2=0.05, depth=0.6, location=(3.3, 9.4, 0.4), rotation=(0, -1.3, 0.3), vertices=12)
        c = bpy.context.object; c.data.materials.append(mat('#E23B3B', 0.6))

# ------------------------------------------------------------------ excavadora de rueda de cangilones genérica
def excavadora(loc, ang=0.0, e=1.0):
    acero = mat('#C9CDD3', 0.5, 0.4); gris = mat('#6E747E', 0.6, 0.4); amar = mat('#E8B93C', 0.5, 0.2); negro = mat('#202226', 0.8)
    ob = []
    # orugas
    for x in (-12, 12):
        for y in (-12, 0, 12):
            ob.append(caja((7, 10, 4), (x, y, 2), negro, bevel=0.6))
    ob.append(caja((34, 34, 5), (0, 0, 6.5), gris))
    ob.append(cil(14, 3, (0, 0, 10), acero, v=48))
    ob.append(caja((22, 26, 14), (0, 2, 18), acero))
    ob.append(caja((6, 6, 4), (-8, -12, 27), amar))   # cabina
    # mástiles y cables
    ob.append(caja((3, 3, 40), (0, 6, 45), gris, rot=(-0.12, 0, 0)))
    ob.append(caja((3, 3, 26), (0, 18, 34), gris, rot=(0.5, 0, 0)))
    # pluma delantera con rueda
    bl = 70; ang_b = math.radians(18)
    cy = -8 - bl / 2 * math.cos(ang_b); cz = 14 + bl / 2 * math.sin(ang_b)
    ob.append(caja((6, bl, 6), (0, cy, cz), acero, rot=(-ang_b, 0, 0)))
    for yy, zz in ((cy - 10, cz + 6), (cy + 10, cz + 4)):
        pass
    wy = -8 - bl * math.cos(ang_b); wz = 14 + bl * math.sin(ang_b)
    ob.append(cil(10.5, 3.5, (-5, wy, wz), amar, rot=(0, math.pi / 2, 0), v=48))
    for k in range(18):
        a = k / 18 * 2 * math.pi
        ob.append(caja((4.4, 3.2, 3.0), (-5, wy + 11 * math.cos(a), wz + 11 * math.sin(a)), gris, rot=(a, 0, 0), bevel=0.3))
    # cables tensores desde el mástil a la punta
    top = Vector((0, 6 - 20 * math.sin(0.12), 45 + 20 * math.cos(0.12)))
    for dst in (Vector((0, wy + 6, wz + 4)), Vector((0, cy, cz + 3))):
        d = dst - top; c = cil(0.35, d.length, top + d / 2, negro, v=8)
        c.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); ob.append(c)
    # pluma trasera (contrapeso y cinta)
    ob.append(caja((5, 60, 5), (0, 40, 22), acero, rot=(0.2, 0, 0)))
    ob.append(caja((10, 10, 8), (0, 68, 26), gris))
    d = Vector((0, 68, 30)) - top; c = cil(0.35, d.length, top + d / 2, negro, v=8); c.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); ob.append(c)
    g = grupo(ob, 'excavadora'); g.location = loc; g.rotation_euler = (0, 0, ang); g.scale = (e, e, e); return g

