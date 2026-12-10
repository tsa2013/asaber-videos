# Rueda fotorrealista (neumático 245/40 R19 + llanta de aleación + disco y pinza) en Blender Cycles,
# para el vídeo "Neumáticos para coches eléctricos" (Tono 10-12-2026: "lo más realista posible").
# Planos: hero, lateral, corte, cavidad, calor, arranque. Formatos: H (1920x1080) y V (1080x1920).
# Luz real de Poly Haven (CC0): HDRI studio_small_09 y rural_asphalt_road, textura clean_asphalt.
# Uso: python modelo_neumatico.py <salida> --shot calor --fmt H [--frames 1-240] [--samples 64] [--pct 100]
import bpy, bmesh, math, sys, os, numpy as np
from mathutils import Vector, Matrix

ARG = sys.argv
def arg(n, d=None): return ARG[ARG.index(n) + 1] if n in ARG else d
OUT = ARG[1]
SHOT = arg('--shot', 'hero'); FMT = arg('--fmt', 'H')
AQUI = os.path.dirname(os.path.abspath(__file__))
TEX = os.environ.get('TEX_DIR', AQUI + '/tex/'); FONTS = os.environ.get('FONT_DIR', AQUI + '/fonts/')
os.makedirs(OUT, exist_ok=True)

# ------------------------------------------------------------------ medidas (245/40 R19, llanta 8,5x19)
WS = 0.245; HS = 0.098; RR = 0.2413; RO = RR + HS
TW = 0.108   # medio ancho de banda de rodadura

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = int(arg('--samples', 64)); sc.cycles.use_denoising = True
try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
sc.cycles.max_bounces = 8; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 4; sc.cycles.transmission_bounces = 6
sc.cycles.transparent_max_bounces = 16
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.01
sc.render.use_persistent_data = True
if FMT == 'H': sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
else: sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.resolution_percentage = int(arg('--pct', 100))
sc.render.fps = 30
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
sc.render.film_transparent = False
sc.view_settings.exposure = float(arg('--expo', -0.35))
for vt, lk in (('AgX', 'AgX - Medium High Contrast'), ('AgX', 'Medium High Contrast'), ('AgX', 'None')):
    try: sc.view_settings.view_transform = vt; sc.view_settings.look = lk; break
    except Exception: pass

def hexc(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1,)

def sk(col, ident): return next(x for x in col if x.identifier == ident)

# ------------------------------------------------------------------ malla rápida con numpy
def malla(nombre, V, F, uv=None, smooth=True, sharp=None):
    """V (n,3), F (m,4) quads o (m,3) tris; uv por vértice (n,2)."""
    me = bpy.data.meshes.new(nombre)
    V = np.asarray(V, np.float32); F = np.asarray(F, np.int32)
    k = F.shape[1]
    me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel())
    me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, k, dtype=np.int32))
    me.update(calc_edges=True)
    if uv is not None:
        LU = np.asarray(uv, np.float32)[F].copy()          # (m,k,2) UV por esquina
        # costura de las piezas cerradas: la última cara va de u≈1 a u=0 y comprimía toda la textura
        # en una franja (raya oscura en el flanco). Se pasa a u+1 (la imagen se repite).
        u = LU[:, :, 0]; salto = (u.max(1) - u.min(1)) > 0.5
        u[salto] = np.where(u[salto] < 0.5, u[salto] + 1.0, u[salto])
        lay = me.uv_layers.new(name='UVMap'); lay.data.foreach_set('uv', LU.ravel())
    me.polygons.foreach_set('use_smooth', np.full(len(F), smooth))
    me.validate(clean_customdata=False)
    ob = bpy.data.objects.new(nombre, me); sc.collection.objects.link(ob)
    return ob

def rejilla(nu, nv, cerrado_u=True, cerrado_v=False, voltear=False):
    """Caras quad de una rejilla nu x nv (índice = i*nv + j)."""
    iu = np.arange(nu if cerrado_u else nu - 1); iv = np.arange(nv if cerrado_v else nv - 1)
    I, J = np.meshgrid(iu, iv, indexing='ij'); I = I.ravel(); J = J.ravel()
    I1 = (I + 1) % nu; J1 = (J + 1) % nv
    a, b, c, d = I * nv + J, I1 * nv + J, I1 * nv + J1, I * nv + J1
    F = np.stack([a, b, c, d], 1)
    return F[:, ::-1] if voltear else F

def suaviza_perfil(ctrl, n, denso=None):
    """Catmull-Rom por puntos de control (x, r) y remuestreo por longitud de arco."""
    P = np.array(ctrl, float); pts = []
    for i in range(len(P) - 1):
        p0 = P[max(i - 1, 0)]; p1 = P[i]; p2 = P[i + 1]; p3 = P[min(i + 2, len(P) - 1)]
        for t in np.linspace(0, 1, 40, endpoint=False):
            t2, t3 = t * t, t * t * t
            pts.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    pts.append(P[-1]); pts = np.array(pts)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    if denso is None: s = np.linspace(0, L[-1], n)
    else:
        w = denso(pts); w = np.interp(np.linspace(0, L[-1], 2000), L, w)
        c = np.concatenate([[0], np.cumsum(w[:-1])]); c = c / c[-1] * L[-1]
        s = np.interp(np.linspace(0, L[-1], n), c, np.linspace(0, L[-1], 2000))
    return np.stack([np.interp(s, L, pts[:, 0]), np.interp(s, L, pts[:, 1])], 1)

# ------------------------------------------------------------------ perfil del neumático (x lateral, r radial)
# media sección exterior: talón exterior -> flanco -> hombro -> banda (x>0), se refleja para x<0
media = [(0.1075, RR + 0.004), (0.1105, RR + 0.012), (0.1175, RR + 0.024), (0.1222, RR + 0.042), (0.1228, RR + 0.058),
         (0.1205, RR + 0.074), (0.1150, RR + 0.086), (0.1080, RO - 0.006), (0.0985, RO - 0.0008), (0.085, RO), (0.0, RO + 0.0015)]
ctrl = [(-x, r) for (x, r) in media] + [(x, r) for (x, r) in media[::-1][1:]]
def dens(p):   # más puntos en la banda de rodadura (dibujo) que en los flancos
    return np.where(np.abs(p[:, 0]) < TW, 3.2, 1.0)
PERF = suaviza_perfil(ctrl, 420, dens)   # (n,2)
NP = len(PERF)
# normal hacia fuera del perfil (en el plano x-r)
dP = np.gradient(PERF, axis=0); T_ = dP / np.linalg.norm(dP, axis=1, keepdims=True)
NRM = np.stack([T_[:, 1], -T_[:, 0]], 1)
NRM *= np.sign(NRM[NP // 2, 1])   # que apunte hacia r+ en la banda
# grosor de la pared: banda 17 mm, flanco 7 mm, talón 14 mm
xa, ra = PERF[:, 0], PERF[:, 1]
GROS = np.where(np.abs(xa) < TW - 0.004, 0.017, 0.0)
side = (ra - RR) / HS
GROS = np.where(np.abs(xa) >= TW - 0.004, 0.007 + 0.009 * np.clip(1 - side / 0.25, 0, 1) + 0.006 * np.clip((side - 0.8) / 0.2, 0, 1), GROS)
GROS = np.convolve(np.pad(GROS, 8, mode='edge'), np.ones(17) / 17, 'valid')
INNER = PERF - NRM * GROS[:, None]

# ------------------------------------------------------------------ dibujo de la banda (profundidad de surcos)
def surcos(th, x):
    """Profundidad (m) del dibujo en (theta, x). Neumático de verano asimétrico genérico."""
    d = np.zeros(np.broadcast(th, x).shape)
    def ranura(cx, w, prof):
        return prof * np.clip((w / 2 - np.abs(x - cx)) / 0.0012 + 0.5, 0, 1)
    for cx, w in ((-0.066, 0.011), (-0.021, 0.013), (0.026, 0.013), (0.070, 0.009)):
        d = np.maximum(d, ranura(cx, w, 0.0072))
    # surcos transversales de hombro (se abren hacia fuera)
    paso = 2 * np.pi / 68
    for lado in (-1, 1):
        u = (th + lado * (x * 0.9) + (0.5 if lado > 0 else 0) * paso) / paso
        fr = np.abs(u - np.round(u)) * paso * RO      # distancia en metros al centro del surco
        dentro = (lado * x > 0.077) & (np.abs(x) < 0.125)
        prof = 0.0065 * np.clip((lado * x - 0.077) / 0.006, 0, 1)
        d = np.maximum(d, np.where(dentro, prof * np.clip((0.0028 - fr) / 0.0008 + 0.5, 0, 1), 0))
    # laminillas en los nervios centrales (inclinadas, de un borde al centro del nervio)
    for cx0, cx1, inc, off in ((-0.059, -0.029, 0.55, 0.0), (-0.013, 0.018, -0.45, 0.33), (0.034, 0.062, 0.5, 0.66)):
        u = (th + inc * x / RO * 3 + off * paso) / (paso)
        fr = np.abs(u - np.round(u)) * paso * RO
        dentro = (x > cx0) & (x < cx1)
        d = np.maximum(d, np.where(dentro, 0.0042 * np.clip((0.0007 - fr) / 0.0004 + 0.5, 0, 1), 0))
    # nervio exterior con muescas cortas (solo en el borde del surco)
    u = (th + 0.25 * paso) / paso; fr = np.abs(u - np.round(u)) * paso * RO
    d = np.maximum(d, np.where((x > 0.0755) & (x < 0.083), 0.004 * np.clip((0.0018 - fr) / 0.0006 + 0.5, 0, 1), 0))
    return d

# ------------------------------------------------------------------ textura del flanco (letras en relieve)
def textura_flanco(path, ancho=12288, alto=1024):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new('L', (ancho, alto), 0); dr = ImageDraw.Draw(im)
    # v = (r - RR) / HS -> fila = (1 - v) * alto (arriba = exterior)
    def fila(v): return int((1 - v) * alto)
    def escribe(txt, u0, v_base, alto_m, fuente, gris=255, esp=0.0):
        r_base = RR + v_base * HS
        px_v = alto_m / HS * alto
        f = ImageFont.truetype(fuente, int(px_v * 1.32))
        # los píxeles en u equivalen a 2*pi*r / ancho metros: estirar para que las letras no salgan aplastadas
        m_por_px_u = 2 * math.pi * r_base / ancho; m_por_px_v = HS / alto
        tmp = Image.new('L', (int(f.getlength(txt) + 40 + esp * len(txt)), int(px_v * 2.2)), 0)
        dt = ImageDraw.Draw(tmp); x = 20
        for ch in txt:
            dt.text((x, 0), ch, font=f, fill=gris); x += f.getlength(ch) + esp
        bb = tmp.getbbox()
        if not bb: return
        tmp = tmp.crop(bb)
        sx = m_por_px_v / m_por_px_u
        tmp = tmp.resize((max(1, int(tmp.width * sx)), tmp.height), Image.LANCZOS)
        y = fila(v_base) - tmp.height
        x0 = int(u0 * ancho) - tmp.width // 2
        for dx in (0, -ancho, ancho):
            im.paste(255, (x0 + dx, y), tmp)
    ANT = FONTS + 'Anton-Regular.ttf'; INT = FONTS + 'Inter-Bold.otf'
    escribe('HL 245/40 R19 101Y XL', 0.0, 0.50, 0.020, ANT, esp=6)
    escribe('A SABER', 0.5, 0.48, 0.026, ANT, esp=10)
    escribe('EV  ·  SILENT', 0.25, 0.50, 0.016, ANT, esp=6)
    escribe('TUBELESS', 0.75, 0.55, 0.010, INT, esp=3)
    escribe('RADIAL', 0.80, 0.55, 0.010, INT, esp=3)
    escribe('MAX LOAD 825 kg', 0.13, 0.30, 0.0075, INT, esp=2)
    escribe('MAX PRESS 350 kPa', 0.62, 0.30, 0.0075, INT, esp=2)
    escribe('DOT 4H1 7X9 4826', 0.37, 0.30, 0.0075, INT, esp=2)
    # aro protector de llanta y línea de centrado
    for v0, v1 in ((0.085, 0.10), (0.205, 0.212)):
        dr.rectangle([0, fila(v1), ancho, fila(v0)], fill=200)
    im.save(path)

# ------------------------------------------------------------------ materiales
def nodos(nombre):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree
    return m, nt, nt.nodes['Principled BSDF']

def mat_goma():
    m, nt, b = nodos('goma'); N = nt.nodes; L = nt.links.new
    b.inputs['Base Color'].default_value = hexc('#0b0b0c')
    b.inputs['Specular IOR Level'].default_value = 0.32
    tc = N.new('ShaderNodeTexCoord'); uvm = N.new('ShaderNodeUVMap'); uvm.uv_map = 'UVMap'
    img = N.new('ShaderNodeTexImage'); img.image = bpy.data.images.load(OUT_TEX); img.interpolation = 'Cubic'
    img.image.colorspace_settings.name = 'Non-Color'
    L(uvm.outputs['UV'], img.inputs['Vector'])
    att = N.new('ShaderNodeAttribute'); att.attribute_name = 'flanco'
    letras = N.new('ShaderNodeMath'); letras.operation = 'MULTIPLY'; L(img.outputs['Color'], letras.inputs[0]); L(att.outputs['Fac'], letras.inputs[1])
    # micro rugosidad de goma
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2200; nz.inputs['Detail'].default_value = 4
    L(tc.outputs['Object'], nz.inputs['Vector'])
    nz2 = N.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 60; L(tc.outputs['Object'], nz2.inputs['Vector'])
    # rugosidad: banda 0,72, flanco 0,5, letras 0,36 (salen más brillantes del molde)
    banda = N.new('ShaderNodeAttribute'); banda.attribute_name = 'banda'
    r1 = N.new('ShaderNodeMix'); r1.data_type = 'FLOAT'; r1.inputs['A'].default_value = 0.5; r1.inputs['B'].default_value = 0.74
    L(banda.outputs['Fac'], r1.inputs['Factor'])
    r2 = N.new('ShaderNodeMix'); r2.data_type = 'FLOAT'; L(r1.outputs['Result'], r2.inputs['A']); r2.inputs['B'].default_value = 0.34
    L(letras.outputs['Value'], r2.inputs['Factor'])
    r3 = N.new('ShaderNodeMath'); r3.operation = 'MULTIPLY_ADD'; L(nz2.outputs['Fac'], r3.inputs[0]); r3.inputs[1].default_value = 0.12
    L(r2.outputs['Result'], r3.inputs[2]); L(r3.outputs['Value'], b.inputs['Roughness'])
    # color: polvo/desgaste más claro en la banda
    c1 = N.new('ShaderNodeMix'); c1.data_type = 'RGBA'; sk(c1.inputs, 'A_Color').default_value = hexc('#0a0a0b'); sk(c1.inputs, 'B_Color').default_value = hexc('#1a1918')
    fb = N.new('ShaderNodeMath'); fb.operation = 'MULTIPLY'; L(banda.outputs['Fac'], fb.inputs[0]); L(nz2.outputs['Fac'], fb.inputs[1])
    L(fb.outputs['Value'], c1.inputs['Factor']); L(sk(c1.outputs, 'Result_Color'), b.inputs['Base Color'])
    # relieve: letras (0,5 mm) + micro textura
    bump = N.new('ShaderNodeBump'); bump.inputs['Distance'].default_value = 0.0006; bump.inputs['Strength'].default_value = 1.0
    L(letras.outputs['Value'], bump.inputs['Height'])
    bump2 = N.new('ShaderNodeBump'); bump2.inputs['Strength'].default_value = 0.08; L(nz.outputs['Fac'], bump2.inputs['Height'])
    L(bump2.outputs['Normal'], bump.inputs['Normal']); L(bump.outputs['Normal'], b.inputs['Normal'])
    # calor (plano "calor"): emisión según el atributo heat
    heat = N.new('ShaderNodeAttribute'); heat.attribute_name = 'heat'
    ramp = N.new('ShaderNodeValToRGB'); cr = ramp.color_ramp
    cr.elements[0].position = 0.0; cr.elements[0].color = (0, 0, 0, 1)
    cr.elements[1].position = 1.0; cr.elements[1].color = hexc('#ffb347')
    e1 = cr.elements.new(0.35); e1.color = hexc('#5a0a04'); e2 = cr.elements.new(0.7); e2.color = hexc('#d0400c')
    L(heat.outputs['Fac'], ramp.inputs['Fac']); L(ramp.outputs['Color'], b.inputs['Emission Color'])
    hs = N.new('ShaderNodeMath'); hs.operation = 'MULTIPLY'; L(heat.outputs['Fac'], hs.inputs[0]); hs.inputs[1].default_value = 2.5
    L(hs.outputs['Value'], b.inputs['Emission Strength'])
    return m

def mat_simple(nombre, color, rough=0.4, metal=0.0, coat=0.0, aniso=0.0, ruido=0.0):
    m, nt, b = nodos(nombre)
    b.inputs['Base Color'].default_value = hexc(color); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.05
    if aniso: b.inputs['Anisotropic'].default_value = aniso
    if ruido:
        N = nt.nodes; tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 400
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = rough * (1 - ruido); mr.inputs['To Max'].default_value = rough * (1 + ruido)
        nt.links.new(nz.outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], b.inputs['Roughness'])
    return m

def mat_corte(nombre, color, rough=0.8, metal=0.0, puntos=None):
    """Material de la cara cortada; puntos=(escala, color) dibuja secciones de cordones (Voronoi)."""
    m, nt, b = nodos(nombre); N = nt.nodes; L = nt.links.new
    b.inputs['Base Color'].default_value = hexc(color); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if puntos:
        tc = N.new('ShaderNodeTexCoord'); vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE' if False else 'F1'
        vo.inputs['Scale'].default_value = puntos[0]; vo.inputs['Randomness'].default_value = 0.05
        L(tc.outputs['Object'], vo.inputs['Vector'])
        st = N.new('ShaderNodeMath'); st.operation = 'LESS_THAN'; st.inputs[1].default_value = 0.33; L(vo.outputs['Distance'], st.inputs[0])
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; sk(mx.inputs, 'A_Color').default_value = hexc(color); sk(mx.inputs, 'B_Color').default_value = hexc(puntos[1])
        L(st.outputs['Value'], mx.inputs['Factor']); L(sk(mx.outputs, 'Result_Color'), b.inputs['Base Color'])
        if len(puntos) > 2:
            mm = N.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = puntos[2]; L(st.outputs['Value'], mm.inputs[0])
            L(mm.outputs['Value'], b.inputs['Metallic'])
    return m

def mat_espuma():
    m, nt, b = nodos('espuma'); N = nt.nodes; L = nt.links.new
    b.inputs['Base Color'].default_value = hexc('#8d949c'); b.inputs['Roughness'].default_value = 0.95
    b.inputs['Subsurface Weight'].default_value = 0.15; b.inputs['Subsurface Radius'].default_value = (0.002, 0.002, 0.002)
    tc = N.new('ShaderNodeTexCoord'); vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 900
    L(tc.outputs['Object'], vo.inputs['Vector'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.6; bump.inputs['Distance'].default_value = 0.0006
    L(vo.outputs['Distance'], bump.inputs['Height']); L(bump.outputs['Normal'], b.inputs['Normal'])
    cm = N.new('ShaderNodeMix'); cm.data_type = 'RGBA'; sk(cm.inputs, 'A_Color').default_value = hexc('#3e444c'); sk(cm.inputs, 'B_Color').default_value = hexc('#6f7882')
    L(vo.outputs['Distance'], cm.inputs['Factor']); L(sk(cm.outputs, 'Result_Color'), b.inputs['Base Color'])
    # aparece rodeando la rueda: alfa = u < revela
    uvm = N.new('ShaderNodeUVMap'); uvm.uv_map = 'UVMap'; sep = N.new('ShaderNodeSeparateXYZ'); L(uvm.outputs['UV'], sep.inputs['Vector'])
    val = N.new('ShaderNodeValue'); val.name = 'revela'; val.outputs[0].default_value = 1.0
    lt = N.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; L(sep.outputs['X'], lt.inputs[0]); L(val.outputs[0], lt.inputs[1])
    L(lt.outputs['Value'], b.inputs['Alpha'])
    return m

def mat_aire():
    """Aire de la cámara que vibra: bandas brillantes que giran alrededor (onda estacionaria de la cavidad)."""
    m = bpy.data.materials.new('aire'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links.new
    for n in list(N): N.remove(n)
    o = N.new('ShaderNodeOutputMaterial'); mix = N.new('ShaderNodeMixShader'); tr = N.new('ShaderNodeBsdfTransparent')
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = hexc('#3FD2FF')
    uvm = N.new('ShaderNodeUVMap'); uvm.uv_map = 'UVMap'; sep = N.new('ShaderNodeSeparateXYZ'); L(uvm.outputs['UV'], sep.inputs['Vector'])
    fase = N.new('ShaderNodeValue'); fase.name = 'fase'; amp = N.new('ShaderNodeValue'); amp.name = 'amp'; amp.outputs[0].default_value = 1.0
    # sin(2*pi*(n*u) - fase): n = 6 bandas alrededor
    a = N.new('ShaderNodeMath'); a.operation = 'MULTIPLY'; a.inputs[1].default_value = 2 * math.pi * 6; L(sep.outputs['X'], a.inputs[0])
    b = N.new('ShaderNodeMath'); b.operation = 'SUBTRACT'; L(a.outputs['Value'], b.inputs[0]); L(fase.outputs[0], b.inputs[1])
    s = N.new('ShaderNodeMath'); s.operation = 'SINE'; L(b.outputs['Value'], s.inputs[0])
    p = N.new('ShaderNodeMath'); p.operation = 'POWER'; s2 = N.new('ShaderNodeMath'); s2.operation = 'ABSOLUTE'; L(s.outputs['Value'], s2.inputs[0])
    L(s2.outputs['Value'], p.inputs[0]); p.inputs[1].default_value = 3.0
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.4
    f = N.new('ShaderNodeMath'); f.operation = 'MULTIPLY_ADD'; L(lw.outputs['Facing'], f.inputs[0]); f.inputs[1].default_value = 0.5; f.inputs[2].default_value = 0.0
    g = N.new('ShaderNodeMath'); g.operation = 'MULTIPLY'; L(p.outputs['Value'], g.inputs[0]); L(f.outputs['Value'], g.inputs[1])
    h = N.new('ShaderNodeMath'); h.operation = 'MULTIPLY'; L(g.outputs['Value'], h.inputs[0]); L(amp.outputs[0], h.inputs[1])
    em.inputs['Strength'].default_value = 2.2
    L(h.outputs['Value'], mix.inputs['Fac']); L(tr.outputs[0], mix.inputs[1]); L(em.outputs[0], mix.inputs[2]); L(mix.outputs[0], o.inputs['Surface'])
    return m

# ------------------------------------------------------------------ construir el neumático
OUT_TEX = os.path.join(OUT, '_flanco.png')
if not os.path.exists(OUT_TEX): textura_flanco(OUT_TEX)
GOMA = mat_goma()

CORTE = SHOT in ('corte', 'cavidad')
TH0, TH1 = (math.radians(58), math.radians(58 + 360 - 95)) if CORTE else (0.0, 2 * math.pi)   # hueco de 95º

def neumatico(nth=3600):
    cerr = not CORTE
    th = np.linspace(TH0, TH1, nth, endpoint=not cerr)   # cerrada: sin repetir 0 y 2pi (cara degenerada = raya)
    TH, J = np.meshgrid(th, np.arange(NP), indexing='ij')
    x = PERF[J, 0]; r = PERF[J, 1]
    banda = (np.abs(x) < 0.125) & (r > RO - 0.02)
    d = np.where(banda, surcos(TH, x), 0.0)
    rr = r - d * NRM[J, 1]; xx = x - d * NRM[J, 0]
    Vo = np.stack([xx, rr * np.sin(TH), rr * np.cos(TH)], -1).reshape(-1, 3)
    # pared interior (forro)
    xi, ri = INNER[J, 0], INNER[J, 1]
    Vi = np.stack([xi, ri * np.sin(TH), ri * np.cos(TH)], -1).reshape(-1, 3)
    n0 = nth * NP
    Fo = rejilla(nth, NP, cerr); Fi = rejilla(nth, NP, cerr, voltear=True) + n0
    # cierre del talón (une exterior e interior en los dos extremos del perfil)
    ii = np.arange(nth if cerr else nth - 1); i1 = (ii + 1) % nth
    Fb = []
    for j, vol in ((0, False), (NP - 1, True)):
        q = np.stack([ii * NP + j, i1 * NP + j, n0 + i1 * NP + j, n0 + ii * NP + j], 1)
        Fb.append(q if vol else q[:, ::-1])
    V = np.concatenate([Vo, Vi]); F = np.concatenate([Fo, Fi] + Fb)
    uv = np.zeros((len(V), 2))
    u = ((TH - TH0) / (2 * math.pi)).ravel()
    uv[:n0, 0] = u; uv[:n0, 1] = np.clip((r - RR) / HS, 0, 1).ravel()
    uv[n0:, 0] = u
    ob = malla('neumatico', V, F, uv)
    me = ob.data
    at = me.attributes.new('flanco', 'FLOAT', 'POINT'); fl = np.zeros(len(V)); fl[:n0] = ((x > 0) & ~banda & (r > RR + 0.004)).ravel()
    at.data.foreach_set('value', fl.astype(np.float32))
    at = me.attributes.new('banda', 'FLOAT', 'POINT'); bd = np.zeros(len(V)); bd[:n0] = banda.ravel()
    at.data.foreach_set('value', bd.astype(np.float32))
    at = me.attributes.new('heat', 'FLOAT', 'POINT')
    me.materials.append(GOMA)
    return ob, dict(TH=TH, x=x, r=r, d=d, n0=n0, nth=nth)

def tira(centro, grosor, idx, th, eps=0.0):
    """Tira 2D (x, r) en el plano de corte theta=th, a lo largo de los índices de perfil idx, con grosor hacia dentro."""
    a = centro[idx]; n = NRM[idx]
    p_out = a + n * np.asarray(grosor[0])[:, None]; p_in = a - n * np.asarray(grosor[1])[:, None]
    # empuje hacia la cámara (normal del plano de corte) para que se vea encima del relleno
    ct, st_ = math.cos(th), math.sin(th)
    def a3(p): return np.stack([p[:, 0], p[:, 1] * st_, p[:, 1] * ct], 1)
    tang = np.array([0, ct, -st_])   # d/dtheta
    sgn = -1 if abs(th - TH0) < 1e-6 else 1
    V = np.concatenate([a3(p_out), a3(p_in)]) + sgn * tang * eps
    k = len(idx); F = np.array([[i, i + 1, k + i + 1, k + i] for i in range(k - 1)])
    if sgn > 0: F = F[:, ::-1]
    return V, F

def caras_corte(info):
    """Tapas de las dos caras del corte con todas las capas (relleno de goma, forro, carcasa, cinturones, capa de nailon, talón)."""
    obs = []
    mats = dict(
        relleno=mat_corte('c_goma', '#141414', 0.85),
        forro=mat_corte('c_forro', '#4a4c50', 0.6),
        carcasa=mat_corte('c_carcasa', '#8a7444', 0.7, puntos=(1800, '#e8d49a')),
        acero=mat_corte('c_acero', '#45474b', 0.4, puntos=(1500, '#d6d9de', 1.0)),
        nailon=mat_corte('c_nailon', '#6e6656', 0.7, puntos=(2000, '#efe6cf')),
        talon=mat_corte('c_talon', '#a8875a', 0.35, metal=1.0),
        apex=mat_corte('c_apex', '#34353a', 0.75))
    banda_idx = np.where(np.abs(PERF[:, 0]) < TW - 0.006)[0]
    todo = np.arange(NP)
    nth = info['nth']
    for k_, th in ((0, TH0), (nth - 1, TH1)):
        # relleno: del forro al exterior real (con surcos) en ese ángulo
        d = info['d'][k_]
        ext = PERF - NRM * d[:, None]
        Vr, Fr = tira(ext, (np.zeros(NP), GROS + (0 * d)), todo, th, 0.0)
        # el borde interior debe ser INNER exacto
        ct, st_ = math.cos(th), math.sin(th)
        Vr[NP:] = np.stack([INNER[:, 0], INNER[:, 1] * st_, INNER[:, 1] * ct], 1)
        Vr[:NP] = np.stack([ext[:, 0], ext[:, 1] * st_, ext[:, 1] * ct], 1)
        o = malla(f'corte_relleno_{k_}', Vr, Fr, smooth=False); o.data.materials.append(mats['relleno']); obs.append(o)
        g = GROS
        capas = [('forro', todo, (-g + 0.0018, g), 0.00015),
                 ('carcasa', todo, (-g + 0.0044, g - 0.0020), 0.0003),
                 ('acero', banda_idx, (-g + 0.0078, g - 0.0060), 0.00045),
                 ('acero', banda_idx, (-g + 0.0100, g - 0.0082), 0.00045),
                 ('nailon', banda_idx, (-g + 0.0120, g - 0.0104), 0.0006)]
        for nombre, idx, (go, gi), eps in capas:
            go_ = go[idx] if isinstance(go, np.ndarray) else go; gi_ = gi[idx] if isinstance(gi, np.ndarray) else gi
            V, F = tira(PERF, (np.broadcast_to(go_, idx.shape), np.broadcast_to(gi_, idx.shape)), idx, th, eps)
            o = malla(f'corte_{nombre}_{k_}_{len(obs)}', V, F, smooth=False); o.data.materials.append(mats[nombre]); obs.append(o)
        # talones: haz de alambres de acero (6x5) + relleno triangular (apex)
        for sx in (-1, 1):
            cx, cr = sx * 0.1005, RR + 0.0105
            sgn = -1 if k_ == 0 else 1
            tang = np.array([0, math.cos(th), -math.sin(th)])
            for i in range(5):
                for j in range(5):
                    px = cx + (i - 2) * 0.0021 + (0.00105 if j % 2 else 0); pr = cr + (j - 2) * 0.0019
                    a = np.linspace(0, 2 * math.pi, 14, endpoint=False)
                    pts = np.stack([px + 0.00098 * np.cos(a), pr + 0.00098 * np.sin(a)], 1)
                    V = np.stack([pts[:, 0], pts[:, 1] * math.sin(th), pts[:, 1] * math.cos(th)], 1) + sgn * tang * 0.0008
                    F = [list(range(14))] if sgn > 0 else [list(range(13, -1, -1))]
                    me = bpy.data.meshes.new('alambre'); me.from_pydata(V.tolist(), [], F); me.update()
                    o = bpy.data.objects.new('alambre', me); sc.collection.objects.link(o); me.materials.append(mats['talon']); obs.append(o)
            sidew_ = (PERF[:, 1] - RR) / HS
            idx = np.where((sidew_ > 0.07) & (sidew_ < 0.42) & (np.sign(PERF[:, 0]) == sx))[0]
            tp = np.clip((sidew_[idx] - 0.07) / 0.35, 0, 1)
            go_ = -GROS[idx] * (0.30 + 0.25 * tp); gi_ = GROS[idx] * (0.30 + 0.25 * tp) + GROS[idx] * 0.40 * (1 - tp)
            go_ = -(GROS[idx] * 0.62) + (GROS[idx] * 0.25) * tp; gi_ = GROS[idx] * 0.62 + 0.0 * tp
            V, F = tira(PERF, (-(GROS[idx] * (0.30 + 0.32 * tp)), GROS[idx] * (0.30 + 0.32 * (1 - tp)) + GROS[idx] * 0.32 * tp - GROS[idx] * 0.32 * tp + GROS[idx] * 0.32 * (1 - tp) * 0 + 0.0), idx, th, 0.0004)
            o = malla(f'apex_{k_}_{sx}', V, F, smooth=False); o.data.materials.append(mats['apex']); obs.append(o)
    return obs

# ------------------------------------------------------------------ llanta de aleación, disco y pinza
def revolucion(nombre, perfil, n=720, th0=None, th1=None):
    """Revolución de un perfil cerrado (x, r). En los planos de corte, solo de th0 a th1 y con tapas."""
    if th0 is None: th0, th1 = (TH0, TH1) if CORTE else (0.0, 2 * math.pi)
    P = np.array(perfil, float); m = len(P)
    full = abs(th1 - th0 - 2 * math.pi) < 1e-6
    th = np.linspace(th0, th1, n, endpoint=not full)
    TH, J = np.meshgrid(th, np.arange(m), indexing='ij')
    V = np.stack([P[J, 0], P[J, 1] * np.sin(TH), P[J, 1] * np.cos(TH)], -1).reshape(-1, 3)
    F = [list(f) for f in rejilla(n, m, full, cerrado_v=True)]
    if not full:
        F.append(list(range(m))[::-1]); F.append([(n - 1) * m + j for j in range(m)])
    me = bpy.data.meshes.new(nombre); me.from_pydata(V.tolist(), [], F); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth', np.array([len(p.vertices) == 4 for p in me.polygons]))
    ob = bpy.data.objects.new(nombre, me); sc.collection.objects.link(ob)
    return ob

def en_hueco(a):
    """¿El ángulo a cae en el hueco del corte?"""
    if not CORTE: return False
    a = a % (2 * math.pi); g0 = TH1 % (2 * math.pi); g1 = TH0
    return a > g0 - 0.12 or a < g1 + 0.12

def caja_curva(nombre, puntos, sec):
    """Barrido de una sección cerrada (k,2: lateral, normal) a lo largo de una polilínea 3D 'puntos' con su normal."""
    P = np.array([p[0] for p in puntos]); NN = np.array([p[1] for p in puntos]); WW = np.array([p[2] for p in puntos])
    S = np.array(sec); k = len(S); n = len(P)
    Ts = np.gradient(P, axis=0); Ts /= np.linalg.norm(Ts, axis=1, keepdims=True)
    B = np.cross(Ts, NN); B /= np.linalg.norm(B, axis=1, keepdims=True)
    V = (P[:, None, :] + B[:, None, :] * S[None, :, 0:1] * WW[:, None, None] + NN[:, None, :] * S[None, :, 1:2]).reshape(-1, 3)
    F = rejilla(n, k, False, cerrado_v=True)
    # tapas
    c0 = len(V); V = np.concatenate([V, P[[0, -1]]])
    tap = [[c0, (j + 1) % k, j] for j in range(k)] + [[c0 + 1, (n - 1) * k + j, (n - 1) * k + (j + 1) % k] for j in range(k)]
    me = bpy.data.meshes.new(nombre); me.from_pydata(V.tolist(), [], [list(f) for f in F] + tap); me.update()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    ob = bpy.data.objects.new(nombre, me); sc.collection.objects.link(ob)
    return ob

def seccion_redondeada(w, h, rad, n=4):
    pts = []
    for cx, cy, a0 in ((w / 2 - rad, h / 2 - rad, 0), (-w / 2 + rad, h / 2 - rad, 90), (-w / 2 + rad, -h / 2 + rad, 180), (w / 2 - rad, -h / 2 + rad, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n); pts.append((cx / (w / 2) * 0.5 + rad * math.cos(a) / w, cy + rad * math.sin(a)))
    return pts   # x normalizado a anchura 1 (se multiplica por W en el barrido)

def llanta():
    obs = []
    PLATA = mat_simple('llanta_cara', '#b4b9c0', rough=0.30, metal=0.9, coat=1.0, ruido=0.2)
    GRAF = mat_simple('llanta_grafito', '#2c3036', rough=0.35, metal=0.7, coat=0.9)
    R = RR
    barril = [(-0.118, R + 0.013), (-0.113, R + 0.017), (-0.108, R + 0.010), (-0.1055, R + 0.001), (-0.08, R - 0.001), (-0.066, R - 0.027),
              (0.030, R - 0.027), (0.046, R - 0.001), (0.1055, R + 0.001), (0.108, R + 0.010), (0.113, R + 0.017), (0.118, R + 0.013),
              (0.116, R + 0.007), (0.108, R + 0.002), (0.104, R - 0.006), (0.050, R - 0.007), (0.034, R - 0.033), (-0.07, R - 0.033),
              (-0.083, R - 0.007), (-0.104, R - 0.006), (-0.108, R + 0.002), (-0.116, R + 0.007)]
    o = revolucion('barril', barril, 900); o.data.materials.append(GRAF); obs.append(o)
    # aro exterior de la cara (donde nacen los radios)
    aro = [(0.088, R - 0.035), (0.112, R - 0.008), (0.104, R - 0.006), (0.084, R - 0.03)]
    o = revolucion('aro_cara', aro, 900); o.data.materials.append(GRAF); obs.append(o)
    # buje
    buje = [(0.045, 0.030), (0.045, 0.088), (0.080, 0.088), (0.086, 0.080), (0.088, 0.045), (0.086, 0.030)]
    o = revolucion('buje', buje, 240); o.data.materials.append(GRAF); obs.append(o)
    # 5 pares de radios (barridos curvos: del buje al aro, con forma de plato)
    sec = seccion_redondeada(1.0, 0.020, 0.004)
    for i in range(5):
        for lado in (-1, 1):
            a0 = 2 * math.pi * i / 5 + lado * math.radians(9.5)
            if en_hueco(a0) or en_hueco(a0 + lado * math.radians(1.5)): continue
            pts = []
            for t in np.linspace(0, 1, 24):
                rad = 0.082 + (R - 0.035 - 0.082) * t
                ang = a0 + lado * math.radians(1.5) * t
                xx = 0.080 + 0.016 * t - 0.012 * math.sin(math.pi * t)
                p = np.array([xx, rad * math.sin(ang), rad * math.cos(ang)])
                nrm = np.array([1.0, 0, 0])
                w = 0.052 - 0.024 * t
                pts.append((p - nrm * 0.013, nrm, w))
            o = caja_curva(f'radio_{i}_{lado}', pts, sec); o.data.materials.append(PLATA); o.data.materials.append(GRAF)
            # lados de los radios en grafito (solo la cara que mira hacia fuera queda pulida)
            me = o.data; nx = np.zeros(len(me.polygons) * 3); me.polygons.foreach_get('normal', nx); nx = nx.reshape(-1, 3)[:, 0]
            me.polygons.foreach_set('material_index', (nx < 0.75).astype(np.int32))
            obs.append(o)
    # tuercas
    CROMO = mat_simple('cromo', '#e6e8eb', rough=0.08, metal=1.0)
    for i in range(5):
        a = 2 * math.pi * (i + 0.5) / 5
        if en_hueco(a): continue
        hexa = [(0.088, 0.0), (0.104, 0.0)]
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.0105, depth=0.016, location=(0.095, 0.056 * math.sin(a), 0.056 * math.cos(a)), rotation=(0, math.pi / 2, 0))
        o = bpy.context.object; o.data.materials.append(CROMO); obs.append(o)
        bv = o.modifiers.new('bv', 'BEVEL'); bv.width = 0.0012; bv.segments = 2
    # tapacubos central
    if not CORTE: bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=0.031, depth=0.006, location=(0.090, 0, 0), rotation=(0, math.pi / 2, 0))
    if not CORTE:
        o = bpy.context.object; o.data.materials.append(mat_simple('tapa', '#15171b', rough=0.25, coat=1.0)); obs.append(o)
        bv = o.modifiers.new('bv', 'BEVEL'); bv.width = 0.002; bv.segments = 3
    for o in obs:
        if o.type == 'MESH' and not o.modifiers:
            o.data.polygons.foreach_set('use_smooth', np.ones(len(o.data.polygons), bool))
    # disco de freno y pinza (detrás de los radios)
    HIERRO = mat_simple('disco', '#5c5f63', rough=0.38, metal=1.0, aniso=0.8, ruido=0.3)
    disco = [(-0.040, 0.105), (-0.040, 0.188), (-0.010, 0.188), (-0.010, 0.105)]
    o = revolucion('disco', disco, 360, 0.0, 2 * math.pi); o.data.materials.append(HIERRO); obs.append(o)
    campana = [(-0.010, 0.07), (-0.010, 0.11), (0.030, 0.11), (0.030, 0.07)]
    o = revolucion('campana', campana, 180, 0.0, 2 * math.pi); o.data.materials.append(mat_simple('campana', '#2a2c30', 0.5, 0.6)); obs.append(o)
    AZ = mat_simple('pinza', '#2340FF', rough=0.22, coat=1.0)
    pts = []
    for t in np.linspace(0, 1, 30):
        ang = math.radians(-128 + 76 * t); rad = 0.172
        p = np.array([-0.025, rad * math.sin(ang), rad * math.cos(ang)]); nrm = np.array([0, math.sin(ang), math.cos(ang)])
        pts.append((p, nrm, 0.085))
    o = caja_curva('pinza', pts, seccion_redondeada(1.0, 0.05, 0.012)); o.data.materials.append(AZ); obs.append(o)
    return obs

def corta(obs, th_a, th_b):
    """Boolean: quita la cuña theta en (th_a, th_b) (hueco del corte) a las piezas sólidas de la llanta."""
    r = 0.6; n = 24
    pts = [(0, 0)] + [(r * math.sin(a), r * math.cos(a)) for a in np.linspace(th_a, th_b, n)]
    V = [(-0.3, y, z) for (y, z) in pts] + [(0.3, y, z) for (y, z) in pts]
    k = len(pts); F = [list(range(k))[::-1], list(range(k, 2 * k))]
    for i in range(k):
        j = (i + 1) % k; F.append([i, j, k + j, k + i])
    me = bpy.data.meshes.new('cuña'); me.from_pydata(V, [], F); me.update()
    cu = bpy.data.objects.new('cuña', me); sc.collection.objects.link(cu)
    def normales(me_):
        bm = bmesh.new(); bm.from_mesh(me_); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me_); bm.free(); me_.update()
    normales(me)
    for o in obs:
        if o.type == 'MESH' and not o.name.startswith(('disco', 'campana', 'pinza')): normales(o.data)
    for o in obs:
        if o.name.startswith(('disco', 'campana', 'pinza')): continue
        m = o.modifiers.new('corte', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = cu; m.solver = 'EXACT' if 'EXACT' in [i.identifier for i in m.bl_rna.properties['solver'].enum_items] else m.solver
    cu.hide_render = True; cu.hide_viewport = True

# ------------------------------------------------------------------ escena
rueda = bpy.data.objects.new('rueda', None); sc.collection.objects.link(rueda)   # vacío padre (gira)
tyre, INFO = neumatico(2000 if SHOT in ('calor', 'arranque') else (3600 if not CORTE else 3000))
partes = [tyre] + llanta()
frenos = [o for o in partes if o.name.startswith(('disco', 'campana', 'pinza'))]
if CORTE:
    partes += caras_corte(INFO)
for o in partes:
    if o in frenos: continue   # la pinza no gira con la rueda
    o.parent = rueda
fijo = bpy.data.objects.new('fijo', None); sc.collection.objects.link(fijo)
for o in frenos: o.parent = fijo
for o in (rueda, fijo): o.location = (0, 0, RO)

ESPUMA = AIRE = None
if SHOT == 'cavidad':
    # espuma pegada al forro bajo la banda (sección rectangular), con caras de corte
    bi = np.where(np.abs(INNER[:, 0]) < 0.082)[0]
    perf_e = INNER[bi]
    top = perf_e; bot = perf_e.copy(); bot[:, 1] -= 0.020
    sec = np.concatenate([top, bot[::-1]])
    nth = 1500; th = np.linspace(TH0, TH1, nth)
    TH, J = np.meshgrid(th, np.arange(len(sec)), indexing='ij')
    V = np.stack([sec[J, 0], sec[J, 1] * np.sin(TH), sec[J, 1] * np.cos(TH)], -1).reshape(-1, 3)
    F = rejilla(nth, len(sec), False, cerrado_v=True, voltear=True)
    uv = np.stack([((TH - TH0) / (TH1 - TH0)).ravel(), np.zeros(TH.size)], 1)
    # tapas
    m_ = len(sec); c = len(V)
    caps = []
    for k_ in (0, nth - 1):
        base = k_ * m_; caps += [[base + j, base + j + 1, base + m_ - 2 - j, base + m_ - 1 - j] for j in range(m_ // 2 - 1)]
    caps = np.array(caps)
    caps[:len(caps) // 2] = caps[:len(caps) // 2][:, ::-1]
    ESPUMA = malla('espuma', V, np.concatenate([F, caps]), uv); ESPUMA.data.materials.append(mat_espuma()); ESPUMA.parent = rueda
    # aire de la cámara: superficie entre forro y llanta
    ai = np.where(np.abs(INNER[:, 0]) < 0.1)[0]
    up = INNER[ai].copy(); up[:, 1] -= 0.004
    dn = np.stack([np.linspace(up[-1, 0], up[0, 0], 40), np.full(40, RR - 0.020)], 1)
    sec = np.concatenate([up, dn]); sec = sec[::2]
    nth = 1200; th = np.linspace(TH0, TH1, nth)
    TH, J = np.meshgrid(th, np.arange(len(sec)), indexing='ij')
    V = np.stack([sec[J, 0] * 0.97, sec[J, 1] * np.sin(TH), sec[J, 1] * np.cos(TH)], -1).reshape(-1, 3)
    uv = np.stack([((TH - TH0) / (2 * math.pi)).ravel(), np.zeros(TH.size)], 1)
    AIRE = malla('aire', V, rejilla(nth, len(sec), False, cerrado_v=True), uv); AIRE.data.materials.append(mat_aire()); AIRE.parent = rueda
    AIRE.visible_shadow = False

# ------------------------------------------------------------------ fondos: estudio o carretera
def mundo_hdri(ruta, fuerza=1.0, visible=True, rot=0.0, fondo=None):
    w = bpy.data.worlds.new('mundo'); sc.world = w; w.use_nodes = True; nt = w.node_tree; N = nt.nodes; L = nt.links.new
    bg = N['Background']; env = N.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(ruta)
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2] = rot
    L(tc.outputs['Generated'], mp.inputs['Vector']); L(mp.outputs['Vector'], env.inputs['Vector'])
    L(env.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = fuerza
    if fondo is not None:
        lp = N.new('ShaderNodeLightPath'); bg2 = N.new('ShaderNodeBackground'); bg2.inputs['Color'].default_value = hexc(fondo)
        mx = N.new('ShaderNodeMixShader'); L(lp.outputs['Is Camera Ray'], mx.inputs['Fac'])
        L(bg.outputs[0], mx.inputs[1]); L(bg2.outputs[0], mx.inputs[2]); L(mx.outputs[0], N['World Output'].inputs['Surface'])

def area(nombre, loc, mira, tam, energia, color='#ffffff', forma='RECTANGLE', tam_y=None):
    l = bpy.data.lights.new(nombre, 'AREA'); l.shape = forma; l.size = tam
    if tam_y: l.size_y = tam_y
    l.energy = energia; l.color = hexc(color)[:3]
    o = bpy.data.objects.new(nombre, l); sc.collection.objects.link(o); o.location = loc
    d = Vector(mira) - Vector(loc); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return o

def estudio():
    mundo_hdri(TEX + 'studio_small_09_2k.hdr', 0.22, fondo='#0b0c10')
    # ciclorama oscuro (suelo que sube en curva hasta la pared del fondo)
    prof = [(y, 0.0) for y in np.linspace(-6, 1.2, 30)] + [(1.2 + 1.4 * math.sin(a), 1.4 - 1.4 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 24)[1:]] + [(2.6, z) for z in np.linspace(1.6, 6, 10)]
    P = np.array(prof); xs = np.linspace(-6, 6, 30)
    X, J = np.meshgrid(xs, np.arange(len(P)), indexing='ij')
    V = np.stack([X, P[J, 0], P[J, 1]], -1).reshape(-1, 3)
    o = malla('ciclorama', V, rejilla(len(xs), len(P), False, voltear=True))
    m, nt, b = nodos('suelo'); N = nt.nodes; L = nt.links.new
    b.inputs['Base Color'].default_value = hexc('#17191e'); b.inputs['Roughness'].default_value = 0.28
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3; L(tc.outputs['Object'], nz.inputs['Vector'])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.2; mr.inputs['To Max'].default_value = 0.42
    L(nz.outputs['Fac'], mr.inputs['Value']); L(mr.outputs['Result'], b.inputs['Roughness'])
    o.data.materials.append(m)
    # luces: caja de luz grande arriba-delante, dos tiras de contraluz y un relleno suave
    area('clave', (1.6, -1.2, 1.9), (0, 0, 0.3), 1.2, 300, '#fff4e8', tam_y=0.8)
    area('contra_izq', (-1.4, 0.9, 0.9), (0, 0, 0.3), 0.25, 260, '#cfe2ff', tam_y=2.2)
    area('contra_der', (1.2, 1.1, 0.7), (0, 0, 0.3), 0.25, 220, '#cfe2ff', tam_y=2.2)
    area('relleno', (0.4, -2.2, 0.5), (0, 0, 0.3), 1.2, 18, '#ffffff')

def carretera(largo=30.0):
    mundo_hdri(TEX + 'rural_asphalt_road_4k.hdr', 1.0, rot=math.radians(arg_rot))
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, largo / 2 - 4, 0)); o = bpy.context.object; o.scale = (8, largo, 1)
    m, nt, b = nodos('asfalto'); N = nt.nodes; L = nt.links.new
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / 2.0, 1 / 2.0, 1)
    L(tc.outputs['Object'], mp.inputs['Vector'])
    def tex(nombre, color=False):
        t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(TEX + nombre)
        if not color: t.image.colorspace_settings.name = 'Non-Color'
        L(mp.outputs['Vector'], t.inputs['Vector']); return t
    dif = tex('clean_asphalt_diff_2k.jpg', True); rou = tex('clean_asphalt_rough_2k.jpg'); nor = tex('clean_asphalt_nor_gl_2k.jpg'); dis = tex('clean_asphalt_disp_2k.jpg')
    L(dif.outputs['Color'], b.inputs['Base Color']); L(rou.outputs['Color'], b.inputs['Roughness'])
    nm = N.new('ShaderNodeNormalMap'); L(nor.outputs['Color'], nm.inputs['Color'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Distance'].default_value = 0.004; bump.inputs['Strength'].default_value = 0.6
    L(dis.outputs['Color'], bump.inputs['Height']); L(nm.outputs['Normal'], bump.inputs['Normal']); L(bump.outputs['Normal'], b.inputs['Normal'])
    # línea blanca del arcén
    sep = N.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sep.inputs['Vector'])
    lin = N.new('ShaderNodeMath'); lin.operation = 'ABSOLUTE'
    sub = N.new('ShaderNodeMath'); sub.operation = 'SUBTRACT'; sub.inputs[1].default_value = (0.75 / 8); L(sep.outputs['X'], sub.inputs[0]); L(sub.outputs['Value'], lin.inputs[0])
    lt = N.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = 0.06 / 8; L(lin.outputs['Value'], lt.inputs[0])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L(lt.outputs['Value'], mx.inputs['Factor']); L(dif.outputs['Color'], sk(mx.inputs, 'A_Color')); sk(mx.inputs, 'B_Color').default_value = hexc('#d9d6cc')
    L(sk(mx.outputs, 'Result_Color'), b.inputs['Base Color'])
    o.data.materials.append(m)
    sol = bpy.data.lights.new('sol', 'SUN'); sol.energy = 3.2; sol.angle = math.radians(1.2); sol.color = hexc('#fff1dc')[:3]
    so = bpy.data.objects.new('sol', sol); sc.collection.objects.link(so); so.rotation_euler = (math.radians(50), 0, math.radians(arg_sol))
    return o

arg_rot = float(arg('--hdri_rot', 0)); arg_sol = float(arg('--sol', 140))

# ------------------------------------------------------------------ cámara
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_width = 36; cam.data.dof.use_dof = True
obj_foco = bpy.data.objects.new('foco', None); sc.collection.objects.link(obj_foco); cam.data.dof.focus_object = obj_foco
def mirar(o, objetivo):
    d = Vector(objetivo) - o.location; o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
def clave_cam(f, pos, objetivo, lente=50, fstop=5.6, foco=None):
    cam.location = pos; mirar(cam, objetivo); cam.data.lens = lente; cam.data.dof.aperture_fstop = fstop
    obj_foco.location = foco or objetivo
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
    cam.data.keyframe_insert('lens', frame=f); cam.data.dof.keyframe_insert('aperture_fstop', frame=f); obj_foco.keyframe_insert('location', frame=f)
def suave(o, data_path=None):
    ad = o.animation_data
    if ad and ad.action:
        try:
            for fc in ad.action.fcurves:
                for k in fc.keyframe_points: k.interpolation = 'BEZIER'; k.easing = 'EASE_IN_OUT'
        except AttributeError:
            pass
def fcurvas(o):
    ad = o.animation_data
    if not ad or not ad.action: return []
    try: return list(ad.action.fcurves)
    except AttributeError:
        out = []
        for lay in ad.action.layers:
            for st in lay.strips:
                for cb in st.channelbags: out += list(cb.fcurves)
        return out
def lineal(*obs):
    for o in obs:
        for fc in fcurvas(o):
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'
def gira(f0, a0, f1, a1, lin=True):
    rueda.rotation_euler = (a0, 0, 0); rueda.keyframe_insert('rotation_euler', frame=f0)
    rueda.rotation_euler = (a1, 0, 0); rueda.keyframe_insert('rotation_euler', frame=f1)
    if lin: lineal(rueda)

C = Vector((0, 0, RO)); V_ = FMT == 'V'
N_FR = dict(hero=360, lateral=360, corte=390, cavidad=360, calor=420, arranque=180)[SHOT]
sc.frame_start, sc.frame_end = 1, N_FR
calor_fn = None

if SHOT == 'hero':
    estudio()
    gira(1, 0.0, N_FR, -math.radians(40))
    if not V_:
        clave_cam(1, (1.45, -0.55, 0.42), C + Vector((0, 0.02, -0.02)), 50, 4.0)
        clave_cam(N_FR, (1.25, 0.35, 0.50), C + Vector((0, -0.02, -0.02)), 55, 4.0)
    else:
        clave_cam(1, (2.05, -0.55, 0.36), C + Vector((0, 0, 0.0)), 42, 4.0)
        clave_cam(N_FR, (1.90, 0.30, 0.48), C + Vector((0, 0, -0.01)), 45, 4.0)
elif SHOT == 'lateral':
    estudio()
    # las letras HL... (u=0) pasan por delante de la cámara: la cámara mira el flanco a la altura de 3/4 del flanco
    gira(1, -math.radians(30), N_FR, math.radians(8))
    foco = Vector((0.125, 0, RO + RR + 0.5 * HS))
    if not V_:
        clave_cam(1, (0.75, -0.25, RO + 0.30), foco, 85, 3.2)
        clave_cam(N_FR, (0.70, -0.12, RO + 0.33), foco, 95, 3.2)
    else:
        clave_cam(1, (0.70, -0.10, RO + 0.30), foco, 70, 3.5)
        clave_cam(N_FR, (0.62, -0.04, RO + 0.33), foco, 80, 3.5)
elif SHOT == 'corte':
    estudio()
    gira(1, 0.0, N_FR, math.radians(3))
    def polar(th, r, x=0.0): return C + Vector((x, r * math.sin(th), r * math.cos(th)))
    def fuera(th): return -Vector((0, math.cos(th), -math.sin(th)))     # desde la cara TH0 hacia el hueco
    def radial(th): return Vector((0, math.sin(th), math.cos(th)))
    thc = TH0 - math.radians(30)
    cara = polar(TH0, RR + HS * 0.5, 0.02)
    talon = polar(TH0, RR + 0.016, 0.100)
    v_cara = (tuple(cara + fuera(TH0) * 0.55 + Vector((0.30, 0, 0)) + radial(TH0) * 0.18), cara, 50, 6.3)
    v_talon = (tuple(talon + fuera(TH0) * 0.26 + Vector((0.13, 0, 0)) + radial(TH0) * 0.04), talon, 70, 5.0)
    clave_cam(1, tuple(polar(thc - 0.25, 1.35, 1.15)), C + Vector((0, 0.03, 0.05)), 40, 8.0)
    clave_cam(40, tuple(polar(thc - 0.22, 1.25, 1.08)), C + Vector((0, 0.03, 0.06)), 41, 8.0)
    clave_cam(125, *v_cara)
    clave_cam(165, *v_talon[:3], foco=talon); clave_cam(228, *v_talon[:3], foco=talon)
    clave_cam(275, *v_cara); clave_cam(325, *v_cara)
    clave_cam(N_FR, tuple(polar(thc - 0.1, 0.95, 0.80)), C + Vector((0, 0.08, 0.12)), 45, 7.0)
elif SHOT == 'cavidad':
    estudio()
    gira(1, 0.0, N_FR, math.radians(3))
    def polar(th, r, x=0.0): return C + Vector((x, r * math.sin(th), r * math.cos(th)))
    thc = TH0 - math.radians(30)
    tgt = polar(TH0 - 0.5, RR * 0.75, 0.0)
    if not V_:
        clave_cam(1, tuple(polar(thc - 0.25, 1.30, 1.05)), tgt, 42, 8.0)
        clave_cam(N_FR, tuple(polar(thc - 0.15, 1.05, 0.85)), tgt, 48, 8.0)
    else:
        clave_cam(1, tuple(polar(thc - 0.25, 1.45, 1.15)), tgt, 44, 8.0)
        clave_cam(N_FR, tuple(polar(thc - 0.15, 1.20, 0.95)), tgt, 48, 8.0)
    nf = AIRE.active_material.node_tree.nodes; fase = nf['fase'].outputs[0]; amp = nf['amp'].outputs[0]
    rev = ESPUMA.active_material.node_tree.nodes['revela'].outputs[0]
    def anima_cavidad(scene, *a):
        f = scene.frame_current + getattr(scene, 'frame_subframe', 0.0); t = (f - 1) / 30
        fase.default_value = t * 2 * math.pi * 1.6
        # 0-5 s ondas fuertes; 5-8,5 s aparece la espuma rodeando la rueda; después las ondas se apagan
        x = min(1, max(0, (t - 5.5) / 3.5)); rev.default_value = x * x * (3 - 2 * x) * 1.0001
        amp.default_value = 1.0 - 0.85 * min(1, max(0, (t - 7.0) / 3.0)) + 0.05 * math.sin(t * 9)
    bpy.app.handlers.frame_change_pre.append(anima_cavidad)
elif SHOT in ('calor', 'arranque'):
    carretera()
    sc.render.motion_blur_shutter = 0.5; sc.render.use_motion_blur = SHOT == 'arranque'
    vel = 2.2 if SHOT == 'calor' else None   # m/s (lento, para ver la deformación)
    if SHOT == 'calor':
        dist = vel * N_FR / 30
        for o in (rueda, fijo):
            o.location = (0, 0, RO - 0.012); o.keyframe_insert('location', frame=1)
            o.location = (0, dist, RO - 0.012); o.keyframe_insert('location', frame=N_FR)
        gira(1, 0.0, N_FR, dist / RO); lineal(rueda, fijo)
        if not V_:
            clave_cam(1, (1.25, 0.0, 0.18), (0, 0.0, RO * 0.55), 50, 4.0)
            clave_cam(N_FR, (1.25, dist, 0.18), (0, dist, RO * 0.55), 50, 4.0)
        else:
            clave_cam(1, (1.35, 0.0, 0.25), (0, 0.0, RO * 0.75), 40, 4.0)
            clave_cam(N_FR, (1.35, dist, 0.25), (0, dist, RO * 0.75), 40, 4.0)
        lineal(cam, obj_foco, cam.data, cam.data.dof if False else cam.data)
    else:
        # arranque: parado 1 s y acelera fuerte (como un eléctrico); la cámara va pegada a la rueda (3/4 delantero bajo)
        for f in range(1, N_FR + 1):
            t = (f - 1) / 30; tt = max(0, t - 1.0); s_ = 0.5 * 3.2 * tt * tt
            for o in (rueda, fijo): o.location = (0, s_, RO - 0.010); o.keyframe_insert('location', frame=f)
            rueda.rotation_euler = (s_ / RO, 0, 0); rueda.keyframe_insert('rotation_euler', frame=f)
            atras = 0.25 * min(1, tt / 3)     # la cámara se queda un poco atrás al acelerar
            clave_cam(f, (0.95, s_ + 1.05 - atras, 0.17), (0, s_ + 0.05, RO * 0.75), 40, 4.0)
        lineal(rueda, fijo, cam, obj_foco)
    # deformación: la goma se aplasta en el contacto y el flanco se abomba; el calor se queda detrás del contacto
    me = tyre.data; n0 = INFO['n0']
    base = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', base); base = base.reshape(-1, 3)
    radio = np.hypot(base[:, 1], base[:, 2]); ang0 = np.arctan2(base[:, 1], base[:, 2])
    heat_at = me.attributes['heat']; prof_s = np.zeros(len(base))
    def deforma(scene, *a):
        f = scene.frame_current + getattr(scene, 'frame_subframe', 0.0)
        phi = rueda.rotation_euler[0]
        # ángulo mundial de cada vértice medido desde abajo (0 = contacto). En el sistema de la rueda: abajo es theta = pi.
        a_w = ang0 - phi
        a_rel = (a_w - math.pi + math.pi) % (2 * math.pi) - math.pi   # 0 en el contacto
        Rc = RO - (0.012 if SHOT == 'calor' else 0.010)
        cosa = np.cos(a_rel)
        lim = np.where(cosa > 0.2, Rc / np.maximum(cosa, 0.2), 9)
        fac = np.clip((lim - RR) / (RO - RR), 0, 1.0)
        comp = np.where((radio > RR + 0.002) & (fac < 1), fac, 1.0)
        ventana = np.exp(-(a_rel / 0.42) ** 2)
        comp = 1 - (1 - comp) * 1.0
        r_new = RR + (radio - RR) * np.where(radio > RR, comp, 1)
        # suaviza la transición (no aplasta más allá del contacto)
        r_new = radio + (r_new - radio) * np.clip(ventana * 1.6, 0, 1)
        bulge = (1 - np.clip((r_new - RR) / np.maximum(radio - RR, 1e-6), 0, 1)) * ventana
        sidew = np.clip((radio - RR) / HS, 0, 1); perfil_b = np.sin(np.pi * np.clip(sidew * 1.1, 0, 1))
        nx = base[:, 0] * (1 + 0.55 * bulge * perfil_b * (np.abs(base[:, 0]) > 0.09))
        ny = base[:, 1] / np.maximum(radio, 1e-6) * r_new; nz = base[:, 2] / np.maximum(radio, 1e-6) * r_new
        me.vertices.foreach_set('co', np.stack([nx, ny, nz], 1).ravel().astype(np.float32))
        if SHOT == 'calor':
            t = (scene.frame_current - 1) / 30
            ramp_ = 0.75 * min(1.0, max(0.0, (t - 7.0) / 3.5))
            despues = np.where(a_rel < 0, -a_rel, 2 * np.pi - a_rel)   # cuánto ha girado desde que salió del contacto
            hh = np.where(a_rel > 0, 1.02 * np.exp(-(a_rel / 0.22) ** 2), np.exp(-despues / 0.9) * 0.9 + 0.12)
            hh = np.maximum(hh, 0.12)
            zona = np.clip((sidew - 0.15) / 0.3, 0, 1) * (1 - np.clip((sidew - 0.98) / 0.02, 0, 1))
            hv = np.clip(hh * zona * ramp_, 0, 1)
            hv[n0:] = 0
            heat_at.data.foreach_set('value', hv.astype(np.float32))
        me.update()
    bpy.app.handlers.frame_change_pre.append(deforma)

# ------------------------------------------------------------------ render
fr = arg('--frames', f'1-{N_FR}'); a_, b_ = [int(x) for x in fr.split('-')]
sub = f'{SHOT}_{FMT}'; os.makedirs(os.path.join(OUT, sub), exist_ok=True)
import time
for f in range(a_, b_ + 1):
    ruta = os.path.join(OUT, sub, f'{f:04d}.png')
    if os.path.exists(ruta): continue
    sc.frame_set(f); sc.render.filepath = ruta
    t0 = time.time(); bpy.ops.render.render(write_still=True)
    print('frame', sub, f, round(time.time() - t0, 1), flush=True)
