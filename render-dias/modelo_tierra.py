# Tierra 3D para el vídeo "Por qué en invierno los días son más cortos" (A Saber, 15-12-2026).
# Texturas reales de la NASA (Blue Marble diciembre + Black Marble 2016, dominio público).
# Uso: python modelo_tierra.py <salida> --shot dic|jun|orbita --fmt H|V --frames a-b --samples N [--res 1.0]
import bpy, math, sys, os, argparse
from mathutils import Vector, Euler, Matrix

ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('--shot', default='dic'); ap.add_argument('--fmt', default='H')
ap.add_argument('--frames', default='1-1'); ap.add_argument('--samples', type=int, default=32)
ap.add_argument('--res', type=float, default=1.0)
A = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
TEX = os.environ.get('TEX_DIR', os.path.dirname(os.path.abspath(__file__)) + '/tex/')
TILT = math.radians(23.44)
NF = dict(dic=300, jun=300, orbita=360)[A.shot]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = A.samples; sc.cycles.use_denoising = True
try: sc.cycles.device = 'CPU'
except Exception: pass
W, H = (1920, 1080) if A.fmt == 'H' else (1080, 1920)
sc.render.resolution_x = int(W * A.res); sc.render.resolution_y = int(H * A.res); sc.render.resolution_percentage = 100
sc.render.fps = 30; sc.frame_start = 1; sc.frame_end = NF
sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = 0.0
sc.render.image_settings.file_format = 'PNG'
sc.cycles.max_bounces = 4

def img(n):
    return bpy.data.images.load(TEX + n)

# ---------------------------------------------------------------- mundo: estrellas
world = bpy.data.worlds.new('W'); sc.world = world; world.use_nodes = True
wn = world.node_tree.nodes; wl = world.node_tree.links; wn.clear()
tc = wn.new('ShaderNodeTexCoord'); vor = wn.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 420
vor.feature = 'F1'; ramp = wn.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (1, 1, 1, 1)
ramp.color_ramp.elements[1].position = 0.035; ramp.color_ramp.elements[1].color = (0, 0, 0, 1)
noi = wn.new('ShaderNodeTexNoise'); noi.inputs['Scale'].default_value = 60
mul = wn.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
gt = wn.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.62
bg = wn.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = 1.4
add = wn.new('ShaderNodeMixRGB'); add.blend_type = 'ADD'; add.inputs['Fac'].default_value = 1
add.inputs['Color1'].default_value = (0.0015, 0.002, 0.008, 1)
out = wn.new('ShaderNodeOutputWorld')
wl.new(tc.outputs['Generated'], vor.inputs['Vector']); wl.new(vor.outputs['Distance'], ramp.inputs['Fac'])
wl.new(tc.outputs['Generated'], noi.inputs['Vector']); wl.new(noi.outputs['Fac'], gt.inputs[0])
wl.new(ramp.outputs['Color'], mul.inputs[0]); wl.new(gt.outputs['Value'], mul.inputs[1])
wl.new(mul.outputs['Value'], add.inputs['Color2']); wl.new(add.outputs['Color'], bg.inputs['Color'])
wl.new(bg.outputs['Background'], out.inputs['Surface'])

# ---------------------------------------------------------------- materiales
def emis(nombre, color, fuerza):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; n = m.node_tree.nodes; n.clear()
    e = n.new('ShaderNodeEmission'); e.inputs['Color'].default_value = color; e.inputs['Strength'].default_value = fuerza
    o = n.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(e.outputs[0], o.inputs[0]); return m

def mat_tierra(sun_dir_fn, luces=6.0, tex='dic.jpg'):
    m = bpy.data.materials.new('Tierra'); m.use_nodes = True; nt = m.node_tree; n = nt.nodes; l = nt.links; n.clear()
    tco = n.new('ShaderNodeTexCoord')
    dia = n.new('ShaderNodeTexImage'); dia.image = img(tex); dia.interpolation = 'Cubic'
    noche = n.new('ShaderNodeTexImage'); noche.image = img('night.jpg'); noche.image.colorspace_settings.name = 'sRGB'
    l.new(tco.outputs['UV'], dia.inputs['Vector']); l.new(tco.outputs['UV'], noche.inputs['Vector'])
    bsdf = n.new('ShaderNodeBsdfPrincipled'); bsdf.inputs['Roughness'].default_value = 0.55
    # océano algo más brillante: azul -> menos rugosidad
    sep = n.new('ShaderNodeSeparateColor'); l.new(dia.outputs['Color'], sep.inputs['Color'])
    sub = n.new('ShaderNodeMath'); sub.operation = 'SUBTRACT'; l.new(sep.outputs['Blue'], sub.inputs[0]); l.new(sep.outputs['Red'], sub.inputs[1])
    mr = n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.02; mr.inputs['From Max'].default_value = 0.12
    mr.inputs['To Min'].default_value = 0.6; mr.inputs['To Max'].default_value = 0.42
    l.new(sub.outputs[0], mr.inputs['Value']); l.new(mr.outputs['Result'], bsdf.inputs['Roughness'])
    bri = n.new('ShaderNodeBrightContrast'); bri.inputs['Bright'].default_value = 0.0; bri.inputs['Contrast'].default_value = 0.0
    l.new(dia.outputs['Color'], bri.inputs['Color'])
    oc = n.new('ShaderNodeMix'); oc.data_type = 'RGBA'; oc.blend_type = 'ADD'; oc.inputs['Factor'].default_value = 1.0
    mro = n.new('ShaderNodeMapRange'); mro.inputs['From Min'].default_value = 0.02; mro.inputs['From Max'].default_value = 0.12
    l.new(sub.outputs[0], mro.inputs['Value'])
    tint = n.new('ShaderNodeMix'); tint.data_type = 'RGBA'; tint.inputs['A'].default_value = (0, 0, 0, 1); tint.inputs['B'].default_value = (0.008, 0.025, 0.07, 1)
    l.new(mro.outputs['Result'], tint.inputs['Factor'])
    l.new(bri.outputs['Color'], oc.inputs['A']); l.new(tint.outputs['Result'], oc.inputs['B']); l.new(oc.outputs['Result'], bsdf.inputs['Base Color'])
    # luces de ciudades solo en el lado de noche: dot(normal, dir_sol)
    geo = n.new('ShaderNodeNewGeometry')
    sd = n.new('ShaderNodeCombineXYZ'); sun_dir_fn(sd)
    dot = n.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
    l.new(geo.outputs['Normal'], dot.inputs[0]); l.new(sd.outputs[0], dot.inputs[1])
    mrn = n.new('ShaderNodeMapRange'); mrn.inputs['From Min'].default_value = 0.05; mrn.inputs['From Max'].default_value = -0.15
    mrn.inputs['To Min'].default_value = 0.0; mrn.inputs['To Max'].default_value = 1.0
    l.new(dot.outputs['Value'], mrn.inputs['Value'])
    gam = n.new('ShaderNodeGamma'); gam.inputs['Gamma'].default_value = 1.6; l.new(noche.outputs['Color'], gam.inputs['Color'])
    em = n.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.72, 0.38, 1)
    mulc = n.new('ShaderNodeMath'); mulc.operation = 'MULTIPLY'; mulc.inputs[1].default_value = luces
    bw = n.new('ShaderNodeRGBToBW'); l.new(gam.outputs['Color'], bw.inputs['Color'])
    mul2 = n.new('ShaderNodeMath'); mul2.operation = 'MULTIPLY'
    l.new(bw.outputs['Val'], mul2.inputs[0]); l.new(mrn.outputs['Result'], mul2.inputs[1])
    l.new(mul2.outputs['Value'], mulc.inputs[0]); l.new(mulc.outputs['Value'], em.inputs['Strength'])
    addsh = n.new('ShaderNodeAddShader'); l.new(bsdf.outputs[0], addsh.inputs[0]); l.new(em.outputs[0], addsh.inputs[1])
    o = n.new('ShaderNodeOutputMaterial'); l.new(addsh.outputs[0], o.inputs[0])
    return m

def mat_atmos(sun_dir_fn):
    m = bpy.data.materials.new('Atmos'); m.use_nodes = True; nt = m.node_tree; n = nt.nodes; l = nt.links; n.clear()
    lw = n.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
    geo = n.new('ShaderNodeNewGeometry'); sd = n.new('ShaderNodeCombineXYZ'); sun_dir_fn(sd)
    dot = n.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
    l.new(geo.outputs['Normal'], dot.inputs[0]); l.new(sd.outputs[0], dot.inputs[1])
    mr = n.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -0.25; mr.inputs['From Max'].default_value = 0.4
    l.new(dot.outputs['Value'], mr.inputs['Value'])
    pw = n.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.2
    l.new(lw.outputs['Facing'], pw.inputs[0])
    mul = n.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; l.new(pw.outputs[0], mul.inputs[0]); l.new(mr.outputs['Result'], mul.inputs[1])
    em = n.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.25, 0.55, 1.0, 1)
    mul2 = n.new('ShaderNodeMath'); mul2.operation = 'MULTIPLY'; mul2.inputs[1].default_value = 3.0
    l.new(mul.outputs[0], mul2.inputs[0]); l.new(mul2.outputs[0], em.inputs['Strength'])
    tr = n.new('ShaderNodeBsdfTransparent'); mix = n.new('ShaderNodeMixShader')
    cl = n.new('ShaderNodeClamp'); l.new(mul.outputs[0], cl.inputs['Value'])
    l.new(cl.outputs[0], mix.inputs['Fac']); l.new(tr.outputs[0], mix.inputs[1]); l.new(em.outputs[0], mix.inputs[2])
    o = n.new('ShaderNodeOutputMaterial'); l.new(mix.outputs[0], o.inputs[0])
    m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
    return m

def esfera(nombre, r, mat, seg=192):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r)
    o = bpy.context.object; o.name = nombre; bpy.ops.object.shade_smooth(); o.data.materials.append(mat); return o

def cilindro(nombre, r, largo, mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=r, depth=largo); o = bpy.context.object; o.name = nombre
    o.data.materials.append(mat); return o

def anillo(nombre, R, r, mat, z=0.0):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=256, minor_segments=12, location=(0, 0, z))
    o = bpy.context.object; o.name = nombre; o.data.materials.append(mat); return o

def tierra_con_eje(sun_dir, con_madrid=True, radio=1.0, luces=6.0):
    """Devuelve (pivote inclinado, objeto que gira). El pivote lleva la inclinación; 'giro' rota sobre el eje propio (Z local)."""
    def sfn(node):
        node.inputs[0].default_value, node.inputs[1].default_value, node.inputs[2].default_value = sun_dir
    piv = bpy.data.objects.new('pivote', None); sc.collection.objects.link(piv)
    giro = bpy.data.objects.new('giro', None); sc.collection.objects.link(giro); giro.parent = piv
    t = esfera('Tierra', radio, mat_tierra(sfn, luces, 'jun.jpg' if A.shot == 'jun' else 'dic.jpg')); t.parent = giro
    # la textura (equirectangular) tiene el meridiano 0 en el centro: girar para ver Europa/África
    a = esfera('Atmos', radio * 1.025, mat_atmos(sfn), seg=96); a.parent = piv
    a.visible_shadow = False
    eje_m = emis('Eje', (1.0, 0.82, 0.25, 1), 6.0)
    e = cilindro('Eje', radio * 0.012, radio * 2.9, eje_m); e.parent = piv
    for s_ in (1, -1):
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=radio * 0.045, depth=radio * 0.12, location=(0, 0, s_ * radio * 1.5))
        c = bpy.context.object; c.data.materials.append(eje_m); c.parent = piv
        if s_ < 0: c.rotation_euler = (math.pi, 0, 0)
    if con_madrid:
        lat = math.radians(40.4); rm = radio * 1.004
        mm = emis('Madrid', (1.0, 0.85, 0.2, 1), 3.0)
        an = anillo('ParaleloMadrid', rm * math.cos(lat), radio * 0.006, mm, z=rm * math.sin(lat)); an.parent = piv
        an.visible_shadow = False
    return piv, giro, t

def sol_lampara(direccion, fuerza=3.2):
    l = bpy.data.lights.new('Sol', 'SUN'); l.energy = fuerza; l.angle = math.radians(0.6)
    o = bpy.data.objects.new('Sol', l); sc.collection.objects.link(o)
    o.rotation_euler = Vector(direccion).to_track_quat('Z', 'Y').to_euler()  # la luz apunta hacia -Z local
    return o

def camara(loc, mira, lente=50):
    cd = bpy.data.cameras.new('Cam'); cd.lens = lente; cd.clip_end = 500
    c = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(c); sc.camera = c
    c.location = loc
    c.rotation_euler = (Vector(mira) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return c

def key(o, prop, f, v):
    setattr(o, prop, v); o.keyframe_insert(prop, frame=f)

def lineal(o):
    if o.animation_data and o.animation_data.action:
        try:
            for fc in o.animation_data.action.fcurves:
                for k in fc.keyframe_points: k.interpolation = 'LINEAR'
        except AttributeError:
            pass

# ---------------------------------------------------------------- planos
if A.shot in ('dic', 'jun'):
    sun = (1.0, 0.0, 0.0)                     # el Sol está en +X
    sol_lampara(sun)
    piv, giro, t = tierra_con_eje(sun)
    s = 1 if A.shot == 'jun' else -1           # junio: polo norte hacia el Sol
    piv.rotation_euler = (0, s * TILT, 0)      # inclinar alrededor de Y hacia +X o -X
    # Europa mirando a la cámara (-Y): el meridiano 0 de la textura queda en -X local tras el UV de Blender
    key(giro, 'rotation_euler', 1, Euler((0, 0, math.radians(-50))))
    key(giro, 'rotation_euler', NF, Euler((0, 0, math.radians(-20))))
    lineal(giro)
    lejos = 6.4 if A.fmt == 'H' else 5.0
    def pos(ang, d, z):
        a_ = math.radians(ang); return Vector((d * math.sin(a_), -d * math.cos(a_), z))
    zc = 3.4 if A.shot == 'dic' else 2.0
    cam = camara(pos(30, lejos, zc), (0, 0, 0.0), lente=40)
    key(cam, 'location', 1, pos(24, lejos, zc + 0.3))
    key(cam, 'location', NF, pos(38, lejos * 0.94, zc - 0.2))
    lineal(cam)
    def mira(scene, *_):
        cam.rotation_euler = (Vector((0, 0, 0.0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.app.handlers.frame_change_pre.append(mira)
elif A.shot == 'orbita':
    # Sol en el origen; la Tierra (escala exagerada) recorre media órbita de junio (-X) a diciembre (+X).
    R = 11.0
    ms = bpy.data.materials.new('SolM'); ms.use_nodes = True; n = ms.node_tree.nodes; n.clear()
    e = n.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (1.0, 0.78, 0.35, 1); e.inputs['Strength'].default_value = 9
    o_ = n.new('ShaderNodeOutputMaterial'); ms.node_tree.links.new(e.outputs[0], o_.inputs[0])
    sol = esfera('SolEsfera', 1.8, ms, seg=96); sol.visible_shadow = False
    lp = bpy.data.lights.new('Punto', 'POINT'); lp.energy = 1.6e4; lp.shadow_soft_size = 2.2
    lo = bpy.data.objects.new('Punto', lp); sc.collection.objects.link(lo)
    orb = anillo('Orbita', R, 0.025, emis('Orb', (0.55, 0.7, 1.0, 1), 1.2))
    holder = bpy.data.objects.new('holder', None); sc.collection.objects.link(holder)
    # dirección del Sol vista desde la Tierra cambia: el material usa una dirección media (no hay luces de ciudad aquí)
    piv, giro, t = tierra_con_eje((0, 0, 0), con_madrid=False, radio=1.8, luces=0.0)
    piv.parent = holder
    piv.rotation_euler = (0, TILT, 0)          # eje fijo en el espacio, inclinado hacia +X
    import numpy as _np
    for f in range(1, NF + 1, 6):
        ang = math.pi + (math.pi) * (f - 1) / (NF - 1)      # de 180° (-X, junio) a 360° (+X, diciembre) pasando por -Y
        holder.location = (R * math.cos(ang), R * math.sin(ang), 0); holder.keyframe_insert('location', frame=f)
    key(giro, 'rotation_euler', 1, Euler((0, 0, 0))); key(giro, 'rotation_euler', NF, Euler((0, 0, math.radians(720)))); lineal(giro)
    if A.fmt == 'H':
        cam = camara((0, -21, 14.5), (0, -2.6, -2.2), lente=30)
    else:
        cam = camara((0, -19, 37.5), (0, -0.5, -0.5), lente=30)
    # halo del Sol: esfera mayor con emisión que se desvanece hacia el borde
    mh = bpy.data.materials.new('Halo'); mh.use_nodes = True; n = mh.node_tree.nodes; l = mh.node_tree.links; n.clear()
    lw = n.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
    inv = n.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; l.new(lw.outputs['Facing'], inv.inputs[1])
    pw = n.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 4.0; l.new(inv.outputs[0], pw.inputs[0])
    em = n.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.55, 0.15, 1); em.inputs['Strength'].default_value = 1.2
    tr = n.new('ShaderNodeBsdfTransparent'); mx = n.new('ShaderNodeMixShader')
    l.new(pw.outputs[0], mx.inputs['Fac']); l.new(tr.outputs[0], mx.inputs[1]); l.new(em.outputs[0], mx.inputs[2])
    o_ = n.new('ShaderNodeOutputMaterial'); l.new(mx.outputs[0], o_.inputs[0])
    hs = esfera('Halo', 3.4, mh, seg=96); hs.visible_shadow = False
    try: hs.visible_diffuse = False; hs.visible_glossy = False
    except Exception: pass

# ---------------------------------------------------------------- render
a, b = [int(x) for x in A.frames.split('-')]
dest = os.path.join(A.out, f'{A.shot}_{A.fmt}'); os.makedirs(dest, exist_ok=True)
for f in range(a, b + 1):
    sc.frame_set(f)
    sc.render.filepath = os.path.join(dest, f'{f:04d}.png')
    bpy.ops.render.render(write_still=True)
    print('frame', f, flush=True)
