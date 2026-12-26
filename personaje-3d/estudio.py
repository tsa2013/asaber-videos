# Plató: suelo-fondo curvo azul, luces de estudio, cámara y ajustes de Cycles.
import bpy,math,numpy as np
from mathutils import Vector
from motor3d import mat,hexc,obj
def area(n,loc,al,tam,w,color=(1,1,1)):
    l=bpy.data.lights.new(n,'AREA'); l.shape='DISK'; l.size=tam; l.energy=w; l.color=color
    o=bpy.data.objects.new(n,l); bpy.context.scene.collection.objects.link(o); o.location=loc
    o.rotation_euler=(Vector(al)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; return o
def monta(pct=100,samples=48):
    sc=bpy.context.scene; sc.render.engine='CYCLES'; c=sc.cycles; c.device='CPU'; c.samples=samples; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'
    c.use_adaptive_sampling=True; c.adaptive_threshold=.03; c.max_bounces=6; c.diffuse_bounces=2; c.glossy_bounces=3; c.transmission_bounces=4; c.transparent_max_bounces=8; c.sample_clamp_indirect=4; c.caustics_reflective=False; c.caustics_refractive=False
    sc.render.resolution_x,sc.render.resolution_y=1080,1920; sc.render.resolution_percentage=pct; sc.render.fps=30; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.compression=30
    sc.view_settings.view_transform='AgX'
    for lk in ('AgX - High Contrast','High Contrast'):
        try: sc.view_settings.look=lk; break
        except Exception: pass
    sc.view_settings.exposure=.0
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=hexc('#8FA6F0'); w.node_tree.nodes['Background'].inputs[1].default_value=.28
    # ciclorama
    pr=[(-7,0),(1.4,0)]+[(1.4+1.6*math.sin(a),1.6-1.6*math.cos(a)) for a in np.linspace(.05,math.pi/2,24)]+[(3.0,9)]
    X=(-9,9); V=[(x,y,z) for y,z in pr for x in X]; F=[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(pr)-1)]
    me=bpy.data.meshes.new('ciclo'); me.from_pydata(V,[],F); m=mat('ciclo','#1E3FE0',.75,0,coat=0); obj('ciclo',me,m,ang=180)
    area('key',(-2.6,-4.2,4.2),(0,-.3,1.0),2.2,330,(1,.95,.88)); area('fill',(3.4,-3.8,2.4),(0,0,1.),2.6,120,(.85,.92,1))
    area('rim1',(-3.0,1.9,3.2),(-.2,-.2,1.2),1.2,190,(.75,.85,1)); area('rim2',(3.0,1.8,3.2),(.2,-.2,1.2),1.2,190,(1,.86,.7)); area('top',(0,-.8,4.6),(0,-.1,1),2.0,130)
    cd=bpy.data.cameras.new('cam'); cam=bpy.data.objects.new('cam',cd); sc.collection.objects.link(cam); sc.camera=cam; cd.sensor_fit='VERTICAL'; cd.sensor_height=36
    return sc
def camara(sc,pos,mira,lente,foco=None):
    c=sc.camera; c.location=pos; c.rotation_euler=(Vector(mira)-Vector(pos)).to_track_quat('-Z','Y').to_euler(); c.data.lens=lente
    if foco: c.data.dof.use_dof=True; c.data.dof.focus_distance=foco; c.data.dof.aperture_fstop=5.6
