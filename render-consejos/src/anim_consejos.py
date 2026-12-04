# Planos ANIMADOS de los Shorts "Consejos que nadie pidió" (v2, 4-12-2026, tras el feedback de Tono: más calidad,
# más movimiento y el fuego del motor alineado con la tobera). Render Cycles a 1080x1920 sin reescalar.
# La animación es procedural: para cada fotograma se recolocan las piezas en Python y se renderiza.
# Uso: python anim_consejos.py <carpeta_salida> <plano> <dur_segundos> [--frames a-b] [--samples 8] [--pct 100]
import bpy, bmesh, math, sys, os, random
from mathutils import Vector, Euler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base_consejos as BC
from base_consejos import (reset, mat, luzmat, damero, caja, cil, esfera, texto, grupo, cielo, sol, area, cocina, calle,
                           playa, soporte, hexc, arg)

ARG = sys.argv
OUT = ARG[1]; os.makedirs(OUT, exist_ok=True)
PLANO = ARG[2]; DUR = float(ARG[3]); FPS = 30
NF = int(math.ceil(DUR * FPS))
fr = arg('--frames', f'0-{NF - 1}')
LISTA = [int(v) for v in fr.split(',')] if ',' in fr else list(range(int(fr.split('-')[0]), int(fr.split('-')[1]) + 1))

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def ein(x): x = clamp(x); return x ** 3
def eback(x):
    x = clamp(x); c = 1.70158; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def rebote(x):
    x = clamp(x)
    if x < 1 / 2.75: return 7.5625 * x * x
    if x < 2 / 2.75: x -= 1.5 / 2.75; return 7.5625 * x * x + 0.75
    if x < 2.5 / 2.75: x -= 2.25 / 2.75; return 7.5625 * x * x + 0.9375
    x -= 2.625 / 2.75; return 7.5625 * x * x + 0.984375

def empty(nombre, loc=(0, 0, 0), parent=None):
    """Empty en coordenadas de MUNDO; si hay padre, se emparenta conservando su sitio."""
    e = bpy.data.objects.new(nombre, None); bpy.context.scene.collection.objects.link(e); e.location = loc
    if parent: hijo(e, parent)
    return e
def hijo(o, p):
    bpy.context.view_layer.update()
    o.parent = p; o.matrix_parent_inverse = p.matrix_world.inverted(); return o

def glowmat(color, fuerza, alpha, nombre):
    """Emisión semitransparente (para llamas y humo luminoso)."""
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    o = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = alpha
    e.inputs['Color'].default_value = hexc(color); e.inputs['Strength'].default_value = fuerza
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs['Surface'])
    return m

FLAMAP = []   # nodos Mapping de las llamas: se desplazan cada fotograma para que la turbulencia "corra"
def fuego_mat(color, fuerza, alpha, nombre, borde=1.6, ruido=0.6):
    """Gas incandescente: opaco en el centro y transparente en los bordes (Layer Weight), con turbulencia de ruido."""
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree; L = nt.links.new
    for n in list(nt.nodes): nt.nodes.remove(n)
    o = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mx = nt.nodes.new('ShaderNodeMixShader')
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; L(lw.outputs['Facing'], inv.inputs[1])
    pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = borde; L(inv.outputs[0], pw.inputs[0])
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); L(tc.outputs['Object'], mp.inputs['Vector'])
    mp.inputs['Scale'].default_value = (2.5, 2.5, 0.9); FLAMAP.append(mp)
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.2; nz.inputs['Detail'].default_value = 4; L(mp.outputs[0], nz.inputs['Vector'])
    rm = nt.nodes.new('ShaderNodeMapRange'); rm.inputs['From Min'].default_value = 0.3; rm.inputs['From Max'].default_value = 0.7
    rm.inputs['To Min'].default_value = 1 - ruido; rm.inputs['To Max'].default_value = 1.0; L(nz.outputs['Fac'], rm.inputs['Value'])
    fa = nt.nodes.new('ShaderNodeMath'); fa.operation = 'MULTIPLY'; L(pw.outputs[0], fa.inputs[0]); L(rm.outputs[0], fa.inputs[1])
    fb = nt.nodes.new('ShaderNodeMath'); fb.operation = 'MULTIPLY'; fb.inputs[1].default_value = alpha; L(fa.outputs[0], fb.inputs[0])
    st = nt.nodes.new('ShaderNodeMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = fuerza; L(rm.outputs[0], st.inputs[0])
    e.inputs['Color'].default_value = hexc(color); L(st.outputs[0], e.inputs['Strength'])
    L(fb.outputs[0], mx.inputs['Fac']); L(tr.outputs[0], mx.inputs[1]); L(e.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs['Surface'])
    return m

def pluma(r, L, m, nombre):
    """Llama alargada: elipsoide suave que empieza en la tobera (z=0) y se afila hacia -Z."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(0, 0, 0), segments=48, ring_count=32)
    o = bpy.context.object; o.name = nombre; o.data.materials.append(m); bpy.ops.object.shade_smooth()
    me = o.data
    for v in me.vertices:   # forma de gota: ancho en la boca, punta al final
        z = v.co.z; k = (1 - z) / 2           # 0 en la boca (z=1), 1 en la punta (z=-1)
        v.co.x *= 1 + 0.25 * (1 - k); v.co.y *= 1 + 0.25 * (1 - k)
    o.scale = (r, r, L / 2); o.location = (0, 0, -L / 2 + 0.15)
    return o

# ------------------------------------------------------------------ muñeco articulado
PIEL, PIEL_T = '#F2C29B', '#3A2E2A'
class Muneco:
    """Muñeco de bloques con pivotes: raíz (en los pies), cadera, piernas, hombros, cuello. Mira a -Y con ang=0."""
    def __init__(self, x, y, ang=0.0, tiznado=False, sostiene=None, cara='sonrisa', esc=1.0, pelo_quemado=False, arena=False):
        piel = mat(PIEL_T if tiznado else PIEL, 0.7)
        cami = mat('#1A1F45' if tiznado else '#2340FF', 0.7)
        panta = mat('#2B2F3A', 0.8); zap = mat('#5A5A5A' if tiznado else '#F4F4F4', 0.6)
        if arena: piel = mat('#D9B77A', 0.9); cami = mat('#7C86C8', 0.9)
        self.raiz = empty('raiz', (0, 0, 0))   # se construye en el origen y al final se coloca
        self.cuerpo = empty('cuerpo', (0, 0, 0), self.raiz)          # para botes y temblores
        self.piernas = []
        for s in (-1, 1):
            p = empty('cadera', (s * 0.15, 0, 0.86), self.cuerpo)
            hijo(caja((0.24, 0.26, 0.78), (s * 0.15, 0, 0.47), panta, bevel=0.02), p)
            hijo(caja((0.26, 0.34, 0.12), (s * 0.15, -0.04, 0.06), zap, bevel=0.03), p)
            self.piernas.append(p)
        self.torso = empty('torso', (0, 0, 0.86), self.cuerpo)
        hijo(caja((0.64, 0.36, 0.7), (0, 0, 1.2), cami, bevel=0.03), self.torso)
        self.brazos = []
        self.objeto = None
        for s in (1, -1):
            h = empty('hombro', (s * 0.44, 0, 1.5), self.torso)
            hijo(caja((0.2, 0.22, 0.66), (s * 0.44, 0, 1.2), cami, bevel=0.02), h)
            hijo(caja((0.18, 0.2, 0.16), (s * 0.44, 0, 0.82), piel, bevel=0.02), h)
            if s == 1 and sostiene:
                if sostiene == 'pan':
                    self.objeto = hijo(caja((0.05, 0.3, 0.32), (s * 0.44 - 0.05, -0.12, 0.85), mat('#E8B86A', 0.9), bevel=0.04), h)
                elif sostiene == 'barra':
                    self.objeto = hijo(cil(0.07, 0.9, (s * 0.44, -0.1, 0.9), mat('#D8963E', 0.8), rot=(0.3, 0, 0), v=12), h)
                elif sostiene == 'pala':
                    a = hijo(cil(0.025, 0.7, (s * 0.44, -0.12, 0.6), mat('#E23B3B', 0.5), v=8), h)
                    hijo(caja((0.2, 0.04, 0.22), (s * 0.44, -0.12, 0.2), mat('#E23B3B', 0.5), bevel=0.02), h)
                    self.objeto = a
            self.brazos.append(h)
        self.cuello = empty('cuello', (0, 0, 1.56), self.torso)
        hz = 1.82
        hijo(caja((0.52, 0.5, 0.52), (0, 0, hz), piel, bevel=0.03), self.cuello)
        ojo = mat('#15151A', 0.3); self.ojos = []
        for s in (-1, 1):
            if cara == 'aturdido':
                for r in (0.6, -0.6): hijo(caja((0.1, 0.02, 0.025), (s * 0.12, -0.255, hz + 0.05), mat('#FFFFFF', 0.4), rot=(0, r, 0)), self.cuello)
            else:
                o = hijo(caja((0.075, 0.02, 0.1), (s * 0.12, -0.255, hz + 0.05), ojo), self.cuello); self.ojos.append(o)
                hijo(caja((0.03, 0.021, 0.035), (s * 0.12 + 0.015, -0.262, hz + 0.075), mat('#FFFFFF', 0.3)), self.cuello)
        if cara == 'sonrisa':
            hijo(caja((0.2, 0.02, 0.035), (0, -0.255, hz - 0.12), mat('#8A3B2E', 0.6)), self.cuello)
            for s in (-1, 1): hijo(caja((0.04, 0.02, 0.035), (s * 0.11, -0.255, hz - 0.095), mat('#8A3B2E', 0.6)), self.cuello)
        else:
            hijo(caja((0.12, 0.02, 0.12), (0, -0.255, hz - 0.12), mat('#5A1E18', 0.6)), self.cuello)
        if not tiznado:
            for s in (-1, 1): hijo(caja((0.07, 0.015, 0.045), (s * 0.19, -0.256, hz - 0.06), mat('#F28B8B', 0.8)), self.cuello)
        self.gorra = None; self.humo = []
        if pelo_quemado:
            rnd = random.Random(3); negro = mat('#1B1A1A', 0.9)
            for i in range(26):
                px, py = rnd.uniform(-0.26, 0.26), rnd.uniform(-0.24, 0.24)
                hijo(caja((0.09, 0.09, rnd.uniform(0.18, 0.4)), (px, py, hz + 0.32), negro,
                          rot=(rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6), 0)), self.cuello)
            hm = mat('#5A5656', 1.0)
            for i in range(4): self.humo.append(esfera(0.1, (0, 0, -50), hm))
        else:
            self.gorra = empty('gorra', (0, 0, hz + 0.3), self.cuello)
            gor = mat('#FFD23F', 0.6)
            hijo(caja((0.56, 0.54, 0.16), (0, 0.0, hz + 0.31), gor, bevel=0.03), self.gorra)
            hijo(caja((0.5, 0.3, 0.04), (0, -0.38, hz + 0.25), gor, bevel=0.015), self.gorra)
            if arena: hijo(caja((0.58, 0.56, 0.05), (0, 0, hz + 0.41), mat('#D9B77A', 1.0)), self.gorra)
        self.base = (x, y, ang)
        self.raiz.location = (x, y, 0); self.raiz.rotation_euler = (0, 0, ang); self.raiz.scale = (esc, esc, esc)

    def pose(self, brazo_d=0.0, brazo_i=0.0, pierna=(0.0, 0.0), cabeza=(0.0, 0.0, 0.0), bote=0.0, inclina=0.0, lado_d=0.0, lado_i=0.0):
        self.brazos[0].rotation_euler = (-brazo_d, lado_d, 0); self.brazos[1].rotation_euler = (-brazo_i, -lado_i, 0)
        self.piernas[0].rotation_euler = (-pierna[0], 0, 0); self.piernas[1].rotation_euler = (-pierna[1], 0, 0)
        self.cuello.rotation_euler = cabeza
        self.cuerpo.location = (0, 0, bote); self.torso.rotation_euler = (inclina, 0, 0)

    def andar(self, t, vel=2.0, amp=0.55, extra_d=0.0):
        p = math.sin(2 * math.pi * vel * t)
        self.pose(brazo_d=-amp * 0.8 * p + extra_d, brazo_i=amp * 0.8 * p, pierna=(amp * p, -amp * p),
                  bote=0.05 * abs(math.cos(2 * math.pi * vel * t)), cabeza=(0, 0, 0.05 * p))

    def parpadeo(self, t, cada=1.7):
        k = 0.15 if (t % cada) < 0.1 else 1.0
        for o in self.ojos: o.scale = (1, 1, k)

    def humea(self, t):
        for i, h in enumerate(self.humo):
            ph = (t * 0.7 + i / len(self.humo)) % 1
            p = self.raiz.matrix_world @ Vector((0.05 * math.sin(i * 2 + t * 3), 0, 2.4 + ph * 1.4))
            h.location = p; s = 0.08 + ph * 0.3; h.scale = (s, s, s)

# ------------------------------------------------------------------ motor con llama parentada a la tobera
def motor2(loc, rot, esc=0.95):
    g = BC.motor((0, 0, 0), esc=1.0)
    raiz = empty('motor_raiz', (0, 0, 0)); g.parent = raiz
    llama = empty('llama', (0, 0, 0.02), raiz)   # boca de la tobera: z=0 local; la llama crece hacia -Z
    capas = [pluma(0.62, 3.6, fuego_mat('#FF9A3C', 6, 0.75, 'l_ext', borde=2.2, ruido=0.7), 'l_ext'),
             pluma(0.48, 2.9, fuego_mat('#FF4FD8', 12, 0.9, 'l_med', borde=1.4, ruido=0.5), 'l_med'),
             pluma(0.30, 1.6, fuego_mat('#FFE9B0', 18, 1.0, 'l_nuc', borde=0.8, ruido=0.25), 'l_nuc')]
    for c in capas: c.parent = llama
    diam = [esfera(0.2, (0, 0, -0.55 - 0.5 * k), fuego_mat('#FFF6E8', 15, 0.9, f'diam{k}', borde=1.2, ruido=0.2), esc=(1, 1, 1.6)) for k in range(4)]
    for d in diam: d.parent = llama
    bpy.ops.object.light_add(type='POINT', location=(0, 0, -1.2)); luz = bpy.context.object
    luz.data.color = (1, 0.55, 0.75); luz.data.shadow_soft_size = 0.8; luz.parent = llama
    raiz.location = loc; raiz.rotation_euler = rot; raiz.scale = (esc, esc, esc)
    return raiz, llama, luz

# ------------------------------------------------------------------ excavadora con rueda giratoria
def excavadora2(loc, ang=0.0, e=1.0):
    acero = mat('#C9CDD3', 0.5, 0.4); gris = mat('#6E747E', 0.6, 0.4); amar = mat('#E8B93C', 0.5, 0.2); negro = mat('#202226', 0.8)
    raiz = empty('exc', (0, 0, 0))
    ob = []
    for x in (-12, 12):
        for y in (-12, 0, 12): ob.append(caja((7, 10, 4), (x, y, 2), negro, bevel=0.6))
    ob.append(caja((34, 34, 5), (0, 0, 6.5), gris)); ob.append(cil(14, 3, (0, 0, 10), acero, v=48))
    ob.append(caja((22, 26, 14), (0, 2, 18), acero)); ob.append(caja((6, 6, 4), (-8, -12, 27), amar))
    ob.append(caja((3, 3, 40), (0, 6, 45), gris, rot=(-0.12, 0, 0))); ob.append(caja((3, 3, 26), (0, 18, 34), gris, rot=(0.5, 0, 0)))
    bl = 70; ab = math.radians(18)
    cy = -8 - bl / 2 * math.cos(ab); cz = 14 + bl / 2 * math.sin(ab)
    ob.append(caja((6, bl, 6), (0, cy, cz), acero, rot=(-ab, 0, 0)))
    wy = -8 - bl * math.cos(ab); wz = 14 + bl * math.sin(ab)
    rueda = empty('rueda', (-5, wy, wz), raiz)
    hijo(cil(10.5, 3.5, (-5, wy, wz), amar, rot=(0, math.pi / 2, 0), v=48), rueda)
    for k in range(18):
        a = k / 18 * 2 * math.pi
        hijo(caja((4.4, 3.2, 3.0), (-5, wy + 11 * math.cos(a), wz + 11 * math.sin(a)), gris, rot=(a, 0, 0), bevel=0.3), rueda)
    top = Vector((0, 6 - 20 * math.sin(0.12), 45 + 20 * math.cos(0.12)))
    for dst in (Vector((0, wy + 6, wz + 4)), Vector((0, cy, cz + 3)), Vector((0, 68, 30))):
        d = dst - top; c = cil(0.35, d.length, top + d / 2, negro, v=8); c.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); ob.append(c)
    ob.append(caja((5, 60, 5), (0, 40, 22), acero, rot=(0.2, 0, 0))); ob.append(caja((10, 10, 8), (0, 68, 26), gris))
    for o in ob: o.parent = raiz
    raiz.location = loc; raiz.rotation_euler = (0, 0, ang); raiz.scale = (e, e, e)
    return raiz, rueda

def cam(loc, mira, lente=30):
    bpy.ops.object.camera_add(location=loc); c = bpy.context.object; c.data.lens = lente; c.data.clip_end = 3000
    bpy.context.scene.camera = c; apunta(c, loc, mira); return c
def apunta(c, loc, mira, sacude=0.0, t=0.0):
    c.location = loc; d = Vector(mira) - Vector(loc); e = d.to_track_quat('-Z', 'Y').to_euler()
    if sacude: e.x += sacude * math.sin(t * 61); e.y += sacude * 0.6 * math.sin(t * 47); e.z += sacude * math.cos(t * 53)
    c.rotation_euler = e
def lerp(a, b, k): return tuple(x + (y - x) * k for x, y in zip(a, b))

def particulas(n, colores, seed=1, tam=(0.06, 0.18)):
    rnd = random.Random(seed); ps = []
    for i in range(n):
        s = rnd.uniform(*tam); ps.append((caja((s, s, s), (0, 0, -100), mat(rnd.choice(colores), 0.8)), rnd))
    return ps

# ------------------------------------------------------------------ montaje de cada plano: devuelve f(t) que coloca todo
def plano_k_cocina():
    reset(); cielo('#FFF4E0', 0.6); cocina(); area((0, -4, 4), (0, 2, 1), e=900, size=6)
    m = Muneco(-3.2, 1.6, ang=math.pi / 2, sostiene='pan')
    c = cam((0.6, -5.2, 2.0), (-0.4, 2.2, 1.35), 32)
    def f(t):
        k = ease(t / 1.6)
        m.raiz.location = (-3.4 + 2.4 * k, 1.6, 0)
        if t < 1.6: m.raiz.rotation_euler = (0, 0, math.pi / 2); m.andar(t, extra_d=0.5)
        else:
            kk = ease((t - 1.6) / 0.35); m.raiz.rotation_euler = (0, 0, math.pi / 2 + (0.35 - math.pi / 2) * kk)
            m.pose(brazo_d=0.5 + 0.6 * eback((t - 1.7) / 0.4), brazo_i=0.1 * math.sin(t * 4), cabeza=(0, 0, 0.1 * math.sin(t * 3)))
        m.parpadeo(t)
        apunta(c, lerp((0.6, -5.4, 2.0), (0.2, -4.4, 1.9), ease(t / DUR)), (-0.6, 2.2, 1.35))
    return f

def plano_k_motor():
    reset(); cielo('#FFF4E0', 0.6); cocina(); area((0, -4, 4), (0, 2, 1), e=1000, size=6); soporte()
    mr, ll, luz = motor2((1.9, 1.6, 1.25), (0, math.radians(90), 0)); ll.scale = (1, 1, 0.001); luz.data.energy = 0
    m = Muneco(-1.0, 1.4, ang=0.35, sostiene='pan')
    c = cam((0.9, -4.6, 1.9), (0.9, 1.6, 1.3), 20)
    def f(t):
        k = rebote(t / 0.55); mr.location = (1.9, 1.6, 1.25 + 6 * (1 - k))
        sq = 1 + 0.12 * math.sin(clamp((t - 0.2) / 0.4) * math.pi) * (t > 0.2)
        mr.scale = (0.95 * sq, 0.95, 0.95 / sq)
        mira = ease((t - 0.3) / 0.3)
        m.raiz.rotation_euler = (0, 0, 0.35 - 0.9 * mira)
        salto = 0.25 * math.sin(clamp((t - 0.45) / 0.35) * math.pi)
        m.pose(brazo_d=0.9 + 1.2 * mira, brazo_i=1.6 * mira, bote=salto, cabeza=(-0.15 * mira, 0, 0))
        m.parpadeo(t + 0.5)
        apunta(c, (0.9, -4.6, 1.9), (0.9, 1.6, 1.3), sacude=0.012 * (1 - clamp((t - 0.45) / 0.4)) * (t > 0.4), t=t)
    return f

def plano_k_fuego():
    reset(); cielo('#FFF4E0', 0.3); cocina(); area((0, -4, 4), (0, 2, 1), e=350, size=6); soporte()
    mr, ll, luz = motor2((1.9, 1.6, 1.25), (0, math.radians(90), 0))
    m = Muneco(-1.9, 0.7, ang=0.55, cara='susto')
    # tostadora y pan que salen volando
    tos = empty('tos', (0.3, 2.65, 1.12))
    for o in bpy.data.objects:
        if o.type == 'MESH' and (Vector(o.location) - Vector((0.3, 2.65, 1.2))).length < 0.32 and o.location.z > 1.0: hijo(o, tos)
    ps = particulas(40, ['#FFD23F', '#FF8A2A', '#FFFFFF', '#E8B86A'], seed=5, tam=(0.04, 0.1))
    c = cam((0.7, -4.6, 1.9), (0.6, 1.6, 1.3), 20)
    rnd = random.Random(2)
    def f(t):
        g = eout(t / 0.25); fl = 1 + 0.07 * math.sin(t * 71) + 0.05 * math.sin(t * 113)
        ll.scale = (fl * (0.9 + 0.1 * g), fl * (0.9 + 0.1 * g), max(0.001, g * (1 + 0.08 * math.sin(t * 37))))
        luz.data.energy = 1500 * g * fl
        for mp in FLAMAP: mp.inputs['Location'].default_value = (0.3 * math.sin(t * 7), 0, t * 9)
        kt = clamp((t - 0.35) / 1.2)
        tos.location = (0.3 - 6 * kt, 2.65 - 1.5 * kt, 1.12 + 3 * kt - 4 * kt * kt); tos.rotation_euler = (kt * 9, kt * 5, kt * 3)
        # muñeco: se echa hacia atrás, brazos arriba agitándose, la gorra sale volando
        a = ease((t - 0.2) / 0.3)
        m.pose(brazo_d=2.7 * a + 0.3 * math.sin(t * 25), brazo_i=2.7 * a + 0.3 * math.cos(t * 23), inclina=0.25 * a,
               pierna=(0.15 * math.sin(t * 30), -0.15 * math.sin(t * 30)), bote=0.04 * abs(math.sin(t * 20)))
        if m.gorra:
            kg = clamp((t - 0.45) / 1.0)
            m.gorra.location = (-0.6 * kg, 0.3 * kg, 2.12 + 2.6 * kg - 1.8 * kg * kg); m.gorra.rotation_euler = (kg * 6, kg * 3, kg * 8)
        for i, (p, r) in enumerate(ps):
            ph = (t * 1.4 + i / len(ps)) % 1
            p.location = (-0.2 - 3.5 * ph + 0.3 * math.sin(i), 1.6 + (i % 7 - 3) * 0.25 * ph, 1.25 + (i % 5 - 2) * 0.3 * ph + 0.6 * ph)
        apunta(c, (0.7, -4.6, 1.9), (0.6, 1.6, 1.3), sacude=0.018 * g, t=t)
    return f

def plano_k_ruina():
    reset(); cielo('#FFE2B0', 0.5); cocina(ruina=True); area((0, -4, 4), (0, 2, 1), e=1100, size=6); soporte()
    BC.motor((1.9, 1.6, 1.25), rot=(0, math.radians(90), 0.12), esc=0.95)
    m = Muneco(-0.6, 0.6, ang=0.15, tiznado=True, cara='aturdido', pelo_quemado=True)
    c = cam((0.3, -5.6, 2.0), (-0.3, 2.0, 1.4), 32)
    def f(t):
        m.humea(t)
        cae = ein((t - 0.75) / 0.45)   # se cae de espaldas, tieso
        m.raiz.rotation_euler = (cae * 1.45, 0, 0.15)
        m.pose(brazo_d=0.05 * math.sin(t * 9), brazo_i=-0.05 * math.sin(t * 9), cabeza=(0, 0.12 * math.sin(t * 5), 0))
        apunta(c, (0.3, -5.6, 2.0), (-0.3, 2.0, 1.4), sacude=0.01 * (t > 1.2) * (1 - clamp((t - 1.2) / 0.3)), t=t)
    return f

def plano_a_calle():
    reset(); cielo('#A9DBFF', 1.0); sol((55, 0, -40), 4); calle()
    m = Muneco(-5.6, -1.5, ang=math.pi, sostiene='barra')
    c = cam((-2.6, -5.2, 1.7), (-7.0, 5.0, 2.4), 26)
    def f(t):
        k = t / DUR
        m.raiz.location = (-5.6, -1.5 + 3.4 * k, 0)
        if t < DUR - 0.8: m.raiz.rotation_euler = (0, 0, math.pi); m.andar(t, extra_d=0.4)
        else:
            kk = ease((t - (DUR - 0.8)) / 0.3); m.raiz.rotation_euler = (0, 0, math.pi + (-0.7 - math.pi) * kk)
            m.pose(brazo_d=0.4 + 1.6 * eback((t - (DUR - 0.6)) / 0.3), brazo_i=0.0)
        m.parpadeo(t)
        apunta(c, lerp((-2.6, -5.6, 1.7), (-2.9, -3.2, 1.75), ease(k)), lerp((-6.0, 3.0, 2.0), (-7.0, 5.0, 2.4), ease(k)))
    return f

def plano_a_avion():
    reset(); cielo('#A9DBFF', 1.0); sol((55, 0, -40), 4); calle()
    av = BC.avion((0, 70, 6.8), ang=0.18)
    m = Muneco(-1.0, -2.0, ang=-0.2, cara='susto', esc=1.6)
    c = cam((-6.0, -26.0, 16.0), (0, 22, 3), 26)
    def f(t):
        k = eout(t / DUR); av.location = (0, 62 - 22 * k, 6.8); av.rotation_euler = (0, 0, 0.18 * (1 - 0.5 * k))
        sal = 0.5 * math.sin(clamp((t - 0.4) / 0.45) * math.pi)
        a = ease((t - 0.35) / 0.2)
        m.pose(brazo_d=2.5 * a + 0.2 * math.sin(t * 20) * a, brazo_i=2.5 * a + 0.2 * math.cos(t * 20) * a, bote=sal,
               pierna=(0.5 * sal, 0.5 * sal))
        m.raiz.rotation_euler = (0, 0, -0.2 + 0.4 * ease((t - 0.2) / 0.3))
        apunta(c, lerp((-6.0, -26.0, 16.0), (-5.0, -22.0, 14.0), ease(t / DUR)), (0, 22, 3))
    return f

def plano_a_boom():
    reset(); cielo('#A9DBFF', 1.0); sol((55, 0, -40), 4); calle()
    av = BC.avion((0, 40, 6.8), ang=0.09)
    m = Muneco(-1.0, -2.0, ang=-0.2, cara='susto', esc=1.6, sostiene='barra')
    ps = particulas(60, ['#E23B3B', '#FFFFFF', '#F6B5A8', '#FCE1A8', '#D8963E', '#8C8A86'], seed=8, tam=(0.2, 0.7))
    c = cam((-5.0, -22.0, 14.0), (0, 22, 3), 26)
    def f(t):
        # el avión acelera, levanta el morro y despega por encima de la cámara
        k = ein(t / DUR)
        av.location = (0, 40 - 70 * k, 6.8 + 26 * k * k); av.rotation_euler = (0.35 * ease(t / DUR), 0, 0.09)
        # chorro: el muñeco sale volando hacia atrás dando vueltas
        kb = clamp((t - 0.5) / 1.6)
        m.raiz.location = (-1.0 - 1.5 * kb, -2.0 - 16 * kb, 6 * kb - 5 * kb * kb)
        m.raiz.rotation_euler = (kb * 9, kb * 3, -0.2)
        m.pose(brazo_d=2.6 + 0.4 * math.sin(t * 30), brazo_i=2.6 + 0.4 * math.cos(t * 30), pierna=(0.6 * math.sin(t * 25), -0.6 * math.sin(t * 25)))
        for i, (p, r) in enumerate(ps):
            ph = (t * 0.9 + i / len(ps)) % 1
            p.location = (-9 + (i % 9) * 2.2 + 2 * math.sin(i), 25 - 50 * ph, 1 + (i % 6) * 1.5 + 6 * ph)
            p.rotation_euler = (ph * 8 + i, ph * 5, i)
        apunta(c, (-5.0, -22.0, 14.0), (0, 22, 3 + 10 * k), sacude=0.02 * clamp(t / 0.4), t=t)
    return f

def plano_a_ruina():
    reset(); cielo('#D6D2C8', 1.4); sol((55, 0, -40), 4.5); calle(ruina=True)
    m = Muneco(-1.8, 3.0, ang=-0.2, tiznado=True, cara='aturdido', pelo_quemado=True, sostiene='barra')
    c = cam((-1.0, -2.0, 1.9), (-1.9, 3.0, 1.4), 30)
    def f(t):
        m.humea(t)
        tose = abs(math.sin(clamp((t - 0.5) / 0.6) * math.pi * 3)) * (0.5 < t < 1.1)
        m.pose(brazo_d=0.4, brazo_i=0.6 * tose, inclina=0.2 * tose, cabeza=(0.15 * tose, 0.1 * math.sin(t * 5), 0))
        if m.objeto: m.objeto.rotation_euler = (0.3 + 0.8 * ease((t - 0.2) / 0.5), 0, 0)   # la barra se dobla
        apunta(c, lerp((-1.0, -2.2, 1.9), (-1.2, -1.2, 1.8), ease(t / DUR)), (-1.9, 3.0, 1.45))
    return f

def plano_b_playa():
    reset(); sol((50, 0, 20), 4.5); playa()
    m = Muneco(-0.6, 0.2, ang=0.4, sostiene='pala')
    ps = particulas(14, ['#E3C68C', '#C9A66B'], seed=3, tam=(0.05, 0.1))
    c = cam((1.0, -5.5, 1.9), (0.2, 3.0, 1.0), 30)
    def f(t):
        ph = (t * 1.6) % 1; cav = math.sin(ph * 2 * math.pi)
        m.pose(brazo_d=1.0 + 0.8 * cav, brazo_i=0.6 + 0.3 * cav, inclina=0.25 + 0.12 * cav, pierna=(0.1, -0.1), bote=-0.04 * abs(cav))
        m.parpadeo(t)
        for i, (p, r) in enumerate(ps):
            q = (ph + i * 0.03) % 1
            p.location = (-0.2 + 1.2 * q + 0.05 * i, 0.4 - 0.4 * q, 0.1 + 1.2 * q - 1.3 * q * q) if ph > 0.5 else (0, 0, -100)
        apunta(c, lerp((1.0, -5.6, 1.9), (0.8, -4.6, 1.8), ease(t / DUR)), (0.0, 3.0, 1.0))
    return f

def plano_b_bagger():
    reset(); sol((50, 0, 20), 4.5); playa()
    ex, ru = excavadora2((45, 230, 0), ang=math.radians(-35), e=1.9)
    m = Muneco(-0.8, 0.2, ang=0.4, cara='susto', sostiene='pala')
    c = cam((0.5, -6.0, 1.0), (20, 160, 52), 20)
    def f(t):
        ru.rotation_euler = (t * 1.2, 0, 0)
        k = ease(t / 0.9)
        apunta(c, (0.5, -6.0, 1.0), lerp((-0.6, 3.0, 1.6), (20, 160, 52), k))
        a = ease((t - 0.6) / 0.4)
        m.pose(brazo_d=1.0 + 1.0 * a, brazo_i=1.8 * a, cabeza=(-0.5 * a, 0, 0), bote=0.2 * math.sin(clamp((t - 0.7) / 0.3) * math.pi))
        m.parpadeo(t)
    return f

def plano_b_rueda():
    reset(); sol((50, 0, 20), 4.5); playa()
    ex, ru = excavadora2((45, 230, 0), ang=math.radians(-35), e=1.9)
    c = cam((-8.0, 50.0, 22.0), (-44, 119.4, 67.6), 30)
    def f(t):
        ru.rotation_euler = (t * 1.0, 0, 0)
        apunta(c, lerp((-8.0, 50.0, 22.0), (-12.0, 60.0, 30.0), ease(t / DUR)), (-44, 119.4, 67.6))
    return f

def plano_b_lento():
    reset(); sol((50, 0, 20), 4.5); playa()
    ex, ru = excavadora2((45, 230, 0), ang=math.radians(-35), e=1.9)
    m = Muneco(-0.8, 0.2, ang=0.4, sostiene='pala')
    c = cam((0.5, -6.0, 1.0), (20, 160, 52), 20)
    def f(t):
        ru.rotation_euler = (t * 1.2, 0, 0); ex.location = (45 - 0.1 * t, 230 - 0.15 * t, 0)
        # mira el reloj, bosteza y se queda dormido de pie
        a = ease((t - 0.3) / 0.4); b = ease((t - 2.4) / 0.6)
        m.pose(brazo_d=1.0 * (1 - b), brazo_i=1.7 * a * (1 - b), lado_i=0.6 * a * (1 - b), cabeza=(0.35 * a * (1 - b) + 0.45 * b, 0, 0.1 * b * math.sin(t * 2)),
               inclina=0.08 * b)
        for o in m.ojos: o.scale = (1, 1, 1 - 0.85 * b)
        apunta(c, (0.5, -6.0, 1.0), lerp((20, 160, 52), (8, 90, 28), ease(t / DUR)))
    return f

def plano_b_boom():
    reset(); sol((50, 0, 20), 4.5); playa()
    ex, ru = excavadora2((45, 230, 0), ang=math.radians(-35), e=1.9)
    m = Muneco(-0.8, 0.2, ang=0.4, cara='susto', sostiene='pala')
    ps = particulas(90, ['#E3C68C', '#C9A66B', '#F1D9A3'], seed=9, tam=(0.06, 0.3))
    c = cam((0.5, -6.0, 1.0), (14, 120, 36), 20)
    def f(t):
        ru.rotation_euler = (t * 3.0, 0, 0); ex.location = (45 - 3 * t, 230 - 6 * t, 0)
        kr = clamp((t - 0.6) / 1.6)
        m.raiz.location = (-0.8 - 5 * kr, 0.2 - 0.8 * kr, 0)
        if t > 0.6:
            m.raiz.rotation_euler = (0, 0, -math.pi / 2 + 0.3); m.andar(t, vel=3.5, amp=0.9)
            m.brazos[0].rotation_euler = (-2.7, 0, 0); m.brazos[1].rotation_euler = (-2.7, 0, 0)
        else: m.pose(brazo_d=2.4 * ease(t / 0.3), brazo_i=2.4 * ease(t / 0.3), bote=0.15 * math.sin(clamp(t / 0.4) * math.pi))
        for i, (p, r) in enumerate(ps):
            ph = (t * 0.8 + i / len(ps)) % 1
            p.location = (6 - 14 * ph + (i % 5) * 0.4, 2 + (i % 13) * 1.3, 0.2 + (i % 7) * 0.45 + 1.5 * math.sin(ph * 3))
            p.rotation_euler = (ph * 9, ph * 4, i)
        apunta(c, (0.5, -6.0, 1.0), (14, 120, 36), sacude=0.018, t=t)
    return f

def plano_b_ruina():
    reset(); sol((50, 0, 20), 4.5); playa(crater=True)
    m = Muneco(0.5, 8.0, ang=0.2, cara='aturdido', sostiene='pala', arena=True, esc=1.3)
    c = cam((2.5, 0.0, 7.0), (-1.0, 40, -12), 22)
    def f(t):
        caida = ease((t - 0.3) / 0.6)
        m.pose(brazo_d=1.7 * (1 - caida) + 0.1, brazo_i=0.1, cabeza=(0.3 * caida, 0, 0))
        if m.objeto: pass
        apunta(c, lerp((2.5, 0.0, 7.0), (2.3, 1.2, 7.3), ease(t / DUR)), (-1.0, 40, -12))
    return f

PLANOS = {k[6:]: v for k, v in globals().items() if k.startswith('plano_')}

if __name__ == '__main__':
    pon = PLANOS[PLANO]()
    sc = bpy.context.scene
    sc.render.resolution_percentage = int(arg('--pct', 100)); sc.cycles.samples = int(arg('--samples', 8))
    for fi in LISTA:
        pon(fi / FPS)
        bpy.context.view_layer.update()
        sc.render.filepath = OUT + f'{PLANO}_{fi:04d}.png'
        bpy.ops.render.render(write_still=True); print('fotograma', PLANO, fi, flush=True)
