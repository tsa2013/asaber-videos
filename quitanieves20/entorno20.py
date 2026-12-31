# Entorno común: cielo, sol, abetos nevados, postes de nieve, ajustes de render y desenfoque.
from base20 import *
def cielo(giro,fuerza,sol=(-.80,-.42,.44),W=2.6,col=(1,.86,.70)):
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; N=w.node_tree.nodes; L=w.node_tree.links.new; bg=next((x for x in N if x.type=='BACKGROUND'),None) or N.new('ShaderNodeBackground'); out=next((x for x in N if x.type=='OUTPUT_WORLD'),None) or N.new('ShaderNodeOutputWorld'); L(bg.outputs[0],out.inputs[0])
    e=N.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(TEX+'cielo.hdr'); mp=N.new('ShaderNodeMapping'); tc=N.new('ShaderNodeTexCoord'); L(tc.outputs['Generated'],mp.inputs[0]); L(mp.outputs[0],e.inputs[0]); mp.inputs['Rotation'].default_value=(0,0,math.radians(giro)); L(e.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=fuerza
    l=bpy.data.lights.new('sol','SUN'); l.energy=W; l.angle=math.radians(2.2); l.color=col; o=enlaza(bpy.data.objects.new('sol',l)); o.rotation_euler=(-V(sol)).to_track_quat('-Z','Y').to_euler(); return o
def abetos():
    ant=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=TEX+'abeto/fir_sapling_medium_1k.gltf'); L_=[]
    for o in [o for o in bpy.data.objects if o not in ant]:
        for m in o.data.materials:
            nt=m.node_tree; b=next(x for x in nt.nodes if x.type=='BSDF_PRINCIPLED')
            if 'nieve' in m: continue
            m['nieve']=1; g=nt.nodes.new('ShaderNodeNewGeometry'); s=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(g.outputs['True Normal'],s.inputs[0]); n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=2.2; tc=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'],n.inputs['Vector'])
            ab=nt.nodes.new('ShaderNodeMath'); ab.operation='ABSOLUTE'; nt.links.new(s.outputs[2],ab.inputs[0]); ad=nt.nodes.new('ShaderNodeMath'); ad.operation='MULTIPLY_ADD'; nt.links.new(ab.outputs[0],ad.inputs[0]); ad.inputs[1].default_value=.75; nt.links.new(n.outputs[0],ad.inputs[2])
            r=nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.72; r.color_ramp.elements[1].position=.90; nt.links.new(ad.outputs[0],r.inputs[0]); mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; nt.links.new(r.outputs[0],mx.inputs[0]); lk=b.inputs['Base Color'].links
            if lk: nt.links.new(lk[0].from_socket,mx.inputs[6])
            mx.inputs[7].default_value=(.84,.89,.96,1); nt.links.new(mx.outputs[2],b.inputs['Base Color'])
        L_.append(o.data); bpy.data.objects.remove(o)
    return L_
def render(PCT,SPP,W,H,f,lens,fstop):
    r=sc.render; r.engine='CYCLES'; r.resolution_x,r.resolution_y,r.resolution_percentage=W,H,int(PCT); r.fps=30; c=sc.cycles; c.samples=int(SPP); c.use_adaptive_sampling=True; c.adaptive_threshold=.025; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.max_bounces=7; c.diffuse_bounces=3; c.glossy_bounces=3; c.transparent_max_bounces=12; c.volume_bounces=1; c.sample_clamp_indirect=4; c.sample_clamp_direct=25
    for k,v in(('volume_step_rate',2.),('volume_max_steps',256),('volume_biased',True)):
        try: setattr(c,k,v)
        except Exception: pass
    sc.view_settings.view_transform='AgX'; sc.view_settings.exposure=.35
    for lk in('AgX - Medium High Contrast','AgX - High Contrast'):
        try: sc.view_settings.look=lk; break
        except Exception: pass
    r.use_motion_blur=True; r.motion_blur_shutter=.5; r.image_settings.file_format='PNG'
    cd=bpy.data.cameras.new('cam'); cam=enlaza(bpy.data.objects.new('cam',cd)); sc.camera=cam; cd.lens=lens; cd.dof.use_dof=True; cd.dof.aperture_fstop=fstop; cd.clip_end=600; return cam
def foco(loc,al,W,ang,col,r=.05,mez=.4,padre=None):
    l=bpy.data.lights.new('s','SPOT'); l.energy=W; l.spot_size=math.radians(ang); l.spot_blend=mez; l.shadow_soft_size=r; l.color=col; o=enlaza(bpy.data.objects.new('s',l),padre); o.location=loc; o.rotation_euler=(V(al)-V(loc)).to_track_quat('-Z','Y').to_euler(); return o
def clave(o,ch,fs,vals):
    for f,v in zip(fs,vals): setattr(o,ch,v); o.keyframe_insert(ch,frame=f)
