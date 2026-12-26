# Render de la prueba. Uso: escena.py <salida> --t 0.5,5.0 | --frames a-b  [--pct 100] [--samples 64] [--nomb] [--cam x,y,z,mx,my,mz,f] [--solo]
import bpy,sys,os,math,time,numpy as np
OUT=os.path.abspath(sys.argv[1])   # antes del chdir: la ruta es relativa a donde se lanza
AQ=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,AQ); os.chdir(AQ)
arg=lambda n,d=None: sys.argv[sys.argv.index(n)+1] if n in sys.argv else d
bpy.ops.wm.read_factory_settings(use_empty=True)
import estudio, motor3d as MM, cuerpo, anim
from mathutils import Matrix
os.makedirs(OUT,exist_ok=True)
sc=estudio.monta(int(arg('--pct',100)),int(arg('--samples',64))); mo=MM.Motor() if '--solo' not in sys.argv else None; cu=cuerpo.Cuerpo(); MB='--nomb' not in sys.argv
if '--hilos' in sys.argv: sc.render.threads_mode='FIXED'; sc.render.threads=int(arg('--hilos'))
if MB: sc.render.use_motion_blur=True; sc.render.motion_blur_shutter=.5
def estado(t):
    P=anim.pose(t); V=[(cu.objeto(k),v) for k,v in cu.verts(P).items()]; M=[(cu.o[k],Matrix.Translation(p)@Matrix(R.tolist()).to_4x4()) for k,(p,R) in cu.rig.items()]; f=anim.fuego(t); ch=anim.chispa(t); b=anim.brillo(t)
    if mo:
        for o,m,v in mo.estado(t,float(anim.theta(t)),f,ch,anim.gotas(t),b):
            if m is not None: M.append((o,m))
            if v is not None: V.append((o,v))
    return V,M,f,ch,b,anim.camara(t),cu.col_boca.copy()
def pon(t):
    d=.25/30; E=[estado(t+k) for k in ((-d,0,d) if MB else (0,))]; cen=E[len(E)//2]
    for i,(o,v) in enumerate(cen[0]):
        me=o.data; v=np.asarray(v,'f4')
        if MB:
            if not me.shape_keys:
                o.shape_key_add(name='B'); a=o.shape_key_add(name='a'); b=o.shape_key_add(name='b')
                for k,(x,y,z) in ((a,(1,0,0)),(b,(0,0,1))):
                    k.slider_min=0
                    for fr,val in ((1-.25,x),(1,y),(1.25,z)): k.value=val; k.keyframe_insert('value',frame=fr)
                an=me.shape_keys.animation_data.action
                for ly in an.layers:
                    for st in ly.strips:
                        for bg in st.channelbags:
                            for fc in bg.fcurves:
                                for kp in fc.keyframe_points: kp.interpolation='LINEAR'
            kb=me.shape_keys.key_blocks; kb[0].data.foreach_set('co',v.ravel()); kb[1].data.foreach_set('co',np.asarray(E[0][0][i][1],'f4').ravel()); kb[2].data.foreach_set('co',np.asarray(E[2][0][i][1],'f4').ravel()); me.vertices.foreach_set('co',v.ravel())
        else: me.vertices.foreach_set('co',v.ravel())
        me.update()
    cu.o['boca'].data.attributes['rest'].data.foreach_set('vector',cen[6].astype('f4').ravel())
    cam=sc.camera
    if MB:
        for fr,e in zip((.75,1,1.25),E):
            for o,m in e[1]:
                o.rotation_mode='QUATERNION'; l,q,s=m.decompose()
                if fr>.8 and q.dot(o.rotation_quaternion)<0: q.negate()
                o.location,o.rotation_quaternion,o.scale=l,q,s
                for c in ('location','rotation_quaternion','scale'): o.keyframe_insert(c,frame=fr)
            estudio.camara(sc,*map(tuple,e[5][:2]),e[5][2]); cam.keyframe_insert('location',frame=fr); cam.keyframe_insert('rotation_euler',frame=fr)
    else:
        for o,m in cen[1]: o.matrix_world=m
        estudio.camara(sc,*map(tuple,cen[5][:2]),cen[5][2])
    if mo: mo.luces(t,cen[2],cen[3],cen[4])
    c=arg('--cam')
    if c: c=[float(q) for q in c.split(',')]; cam.animation_data_clear(); estudio.camara(sc,c[:3],c[3:6],c[6])
    sc.frame_set(1)
if '--paso' in sys.argv: a,b=map(int,arg('--frames').split('-')); L=[(f'f{i:04d}',i/30) for i in range(a,b+1,int(arg('--paso')))]
elif '--t' in sys.argv: L=[(f't{float(q):05.2f}',float(q)) for q in arg('--t').split(',')]
else: a,b=map(int,arg('--frames').split('-')); L=[(f'f{i:04d}',i/30) for i in range(a,b+1)]
for n,t in L:
    fn=f'{OUT}/{n}.png'
    if os.path.exists(fn) and '--t' not in sys.argv: continue
    t0=time.time(); pon(t); t1=time.time(); sc.render.filepath=fn; bpy.ops.render.render(write_still=True); print('frame',n,round(t1-t0,1),round(time.time()-t1,1),flush=True)
