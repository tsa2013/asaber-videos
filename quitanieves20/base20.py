# Utilidades "gráficos 2.0" para el vídeo de los quitanieves: materiales, mallas, nieve (malla, puntos y volumen).
import bpy,math,os,sys,numpy as np
from mathutils import Vector as V, Matrix, Quaternion
bpy.utils.expose_bundled_modules()
import openvdb as vdb
a=lambda n,d: sys.argv[sys.argv.index(n)+1] if n in sys.argv else d
TEX=a('--tex','/root/w/tex')+'/'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
def hexc(h,al=1):
    h=h.lstrip('#'); c=[int(h[i:i+2],16)/255 for i in (0,2,4)]; return tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c)+(al,)
# ---------------------------------------------------------------- nodos
class M:
    def __init__(s,n):
        s.m=bpy.data.materials.new(n); s.m.use_nodes=True; s.nt=s.m.node_tree; s.N=s.nt.nodes; s.b=next((x for x in s.N if x.type=='BSDF_PRINCIPLED'),None)
        if not s.b: s.b=s.N.new('ShaderNodeBsdfPrincipled'); o=s.N.new('ShaderNodeOutputMaterial'); s.L(s.b.outputs[0],o.inputs[0])
        s.out=next(x for x in s.N if x.type=='OUTPUT_MATERIAL')
    def L(s,x,y): s.nt.links.new(x,y)
    def set(s,inp,v):
        if hasattr(v,'links') or isinstance(v,bpy.types.NodeSocket): s.L(v,inp)
        else: inp.default_value=v
    def co(s,k='Object'): return s.N.new('ShaderNodeTexCoord').outputs[k]
    def geo(s,k): return s.N.new('ShaderNodeNewGeometry').outputs[k]
    def sep(s,v,i): n=s.N.new('ShaderNodeSeparateXYZ'); s.L(v,n.inputs[0]); return n.outputs[i]
    def ma(s,op,x,y=0.,z=0.,cl=False):
        n=s.N.new('ShaderNodeMath'); n.operation=op; n.use_clamp=cl
        for i,q in enumerate((x,y,z)): s.set(n.inputs[i],q)
        return n.outputs[0]
    def ruido(s,co,esc,det=6,dist=0.,rug=.5):
        n=s.N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=esc; n.inputs['Detail'].default_value=det; n.inputs['Distortion'].default_value=dist; n.inputs['Roughness'].default_value=rug; s.L(co,n.inputs['Vector']); return n.outputs[0]
    def rampa(s,f,x,y,ca=(0,0,0,1),cb=(1,1,1,1)):
        r=s.N.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position=x; e[1].position=y; e[0].color=ca; e[1].color=cb; s.L(f,r.inputs[0]); return r.outputs[0]
    def mix(s,f,A,B,modo='MIX'):
        m=s.N.new('ShaderNodeMix'); m.data_type='RGBA'; m.blend_type=modo; s.set(m.inputs[0],f); s.set(m.inputs[6],A); s.set(m.inputs[7],B); return m.outputs[2]
    def bump(s,h,fu,di,nor=None):
        b=s.N.new('ShaderNodeBump'); b.inputs['Strength'].default_value=fu; b.inputs['Distance'].default_value=di; s.L(h,b.inputs['Height'])
        if nor: s.L(nor,b.inputs['Normal'])
        return b.outputs[0]
    def cav(s,dist=.06,lo=.35,hi=.95):
        ao=s.N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value=dist; ao.samples=6; ao.only_local=True; return s.rampa(ao.outputs['AO'],lo,hi)
    def img(s,f,co,tam,col=False,box=False):
        t=s.N.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(TEX+f,check_existing=True)
        if box: t.projection='BOX'; t.projection_blend=.2
        if not col: t.image.colorspace_settings.name='Non-Color'
        mp=s.N.new('ShaderNodeMapping'); s.L(co,mp.inputs[0]); mp.inputs['Scale'].default_value=(1/tam,)*3; s.L(mp.outputs[0],t.inputs[0]); return t.outputs[0]
    def nmap(s,c,f=1.): n=s.N.new('ShaderNodeNormalMap'); n.inputs['Strength'].default_value=f; s.L(c,n.inputs['Color']); return n.outputs[0]
    def attr(s,n,k='Fac'): x=s.N.new('ShaderNodeAttribute'); x.attribute_name=n; return x.outputs[k]
    def col(s,c): s.set(s.b.inputs['Base Color'],c)
    def rug(s,c): s.set(s.b.inputs['Roughness'],c)
    def nor(s,c): s.L(c,s.b.inputs['Normal'])
def capa_nieve(m,base,rug,fuerza=1.,suciedad=True,zlo=.4,zhi=2.1):
    """Ensucia por abajo (sal y agua sucia) y cuaja nieve en lo que mira hacia arriba."""
    p=m.geo('Position'); z=m.sep(p,2); n=m.ruido(p,2.2,8,.4,.6); nf=m.ruido(p,17,6)
    if suciedad:
        g=m.ma('SUBTRACT',1,m.ma('DIVIDE',m.ma('SUBTRACT',z,zlo),zhi-zlo,cl=True)); g=m.ma('MULTIPLY',g,m.ma('ADD',n,.28),cl=True); g=m.ma('MULTIPLY',g,m.ma('ADD',nf,.45),cl=True)
        base=m.mix(g,base,hexc('#6F6D6B')); rug=m.mix(g,rug,(.85,)*3+(1,))
    nz=m.sep(m.geo('Normal'),2); s=m.ma('ADD',nz,m.ma('MULTIPLY',m.ma('SUBTRACT',nf,.5),.9)); s=m.ma('ADD',s,m.ma('MULTIPLY',m.ma('SUBTRACT',n,.5),1.0)); k=m.rampa(s,.80/fuerza,min(.99,.90/fuerza))
    return m.mix(k,base,(.86,.90,.96,1)),m.mix(k,rug,(.8,)*3+(1,)),k,nf
def pintura(n,color,rug=.32,desgaste=.0,nieve=1.,metal='#8F9298'):
    m=M(n); base=hexc(color); r=(rug,)*3+(1,); p=m.co(); v=m.ruido(p,1.3,5); base=m.mix(m.ma('MULTIPLY',v,.35),base,m.mix(1.,base,(.62,.55,.52,1),'MULTIPLY'))
    if desgaste:
        ge=m.geo('Normal'); be=m.N.new('ShaderNodeBevel'); be.samples=6; be.inputs['Radius'].default_value=.02; dt=m.N.new('ShaderNodeVectorMath'); dt.operation='DOT_PRODUCT'; m.L(ge,dt.inputs[0]); m.L(be.outputs[0],dt.inputs[1])
        q=m.ma('ADD',m.ma('SUBTRACT',1.,dt.outputs['Value']),m.ruido(p,9,9,.8)); q=m.rampa(q,.72-desgaste,.74-desgaste); base=m.mix(q,base,m.mix(m.rampa(m.ruido(p,14,7),.45,.6),hexc(metal),hexc('#5A3320'))); r=m.mix(q,r,(.45,)*3+(1,)); m.L(m.ma('MULTIPLY',m.nt.nodes.new('ShaderNodeRGBToBW').outputs[0] if False else q,.8),m.b.inputs['Metallic'])
    base=m.mix(.7,base,m.cav(.05),'MULTIPLY'); base,r,k,nf=capa_nieve(m,base,r,nieve); m.col(base); m.rug(r); m.b.inputs['Coat Weight'].default_value=.25; m.b.inputs['Coat Roughness'].default_value=.15
    m.nor(m.bump(k,.8,.02,m.bump(nf,.06,.002))); return m.m
def liso(n,color,rug=.5,met=0.,nieve=1.,bump=.0,suc=True):
    m=M(n); b,r,k,nf=capa_nieve(m,m.mix(.75,hexc(color),m.cav(.05),'MULTIPLY'),(rug,)*3+(1,),nieve,suc); m.col(b); m.rug(r); m.b.inputs['Metallic'].default_value=met; m.nor(m.bump(k,.6,.015,m.bump(m.ruido(m.co(),60,5),.12+bump,.002))); return m.m
def acero_pulido(n,color='#B9BDC4'):
    m=M(n); p=m.co(); mp=m.N.new('ShaderNodeMapping'); m.L(p,mp.inputs[0]); mp.inputs['Scale'].default_value=(90,3,90); ra=m.ruido(mp.outputs[0],1.,6); f=m.ruido(p,5,8,.6)
    m.b.inputs['Metallic'].default_value=1; ox=m.rampa(f,.56,.72); m.col(m.mix(.6,m.mix(ox,hexc(color),hexc('#6B4630')),m.cav(.04),'MULTIPLY')); m.rug(m.mix(ox,m.rampa(ra,.2,.8,(.18,.18,.18,1),(.42,.42,.42,1)),(.7,.7,.7,1))); m.nor(m.bump(ra,.25,.002)); return m.m
def emis(n,c,f):
    m=M(n); m.col((0,0,0,1)); m.b.inputs['Emission Color'].default_value=c if len(c)==4 else hexc(c); m.b.inputs['Emission Strength'].default_value=f; return m.m
def cristal(n='cristal'):
    m=M(n); m.col((.012,.016,.02,1)); m.rug(.04); m.b.inputs['Specular IOR Level'].default_value=.8; p=m.geo('Position'); k=m.rampa(m.ruido(p,6,9,.3,.6),.64,.78); m.col(m.mix(k,(.012,.016,.02,1),(.5,.54,.58,1))); m.rug(m.mix(k,(.04,)*3+(1,),(.7,)*3+(1,))); return m.m
# ---------------------------------------------------------------- mallas
def enlaza(o,padre=None):
    sc.collection.objects.link(o)
    if padre: o.parent=padre
    return o
def malla(n,v,f,mat,padre=None,suave=True,bisel=0,seg=3):
    me=bpy.data.meshes.new(n); me.from_pydata([tuple(map(float,x)) for x in v],[],[tuple(map(int,x)) for x in f]); me.update()
    if mat: me.materials.append(mat)
    o=enlaza(bpy.data.objects.new(n,me),padre)
    if suave:
        for p in me.polygons: p.use_smooth=True
    if bisel: b=o.modifiers.new('b','BEVEL'); b.width=bisel; b.segments=seg; b.limit_method='ANGLE'; b.angle_limit=math.radians(35); b.harden_normals=True
    elif suave:
        w=o.modifiers.new('w','WEIGHTED_NORMAL'); w.keep_sharp=True
    return o
def caja(n,c,t,mat,padre=None,bisel=.02,rot=None):
    x,y,z=[q/2 for q in t]; v=[(sx*x,sy*y,sz*z) for sx in(-1,1) for sy in(-1,1) for sz in(-1,1)]; f=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    o=malla(n,v,f,mat,padre,True,min(bisel,min(t)*.35)); o.location=c
    if rot: o.rotation_euler=rot
    return o
def perfil(n,pts,y0,y1,mat,padre=None,bisel=.03,estrecha=None,seg=3):
    """Extruye en Y un perfil dibujado en XZ. estrecha(z)=factor de anchura."""
    k=len(pts); e=estrecha or (lambda z:1.); v=[(x,y0*e(z),z) for x,z in pts]+[(x,y1*e(z),z) for x,z in pts]; f=[tuple(range(k)),tuple(range(2*k-1,k-1,-1))]+[(i,i+k,(i+1)%k+k,(i+1)%k) for i in range(k)]
    ar=sum(pts[i][0]*pts[(i+1)%k][1]-pts[(i+1)%k][0]*pts[i][1] for i in range(k))
    if (ar>0)==(y1>y0): f=[tuple(reversed(q)) for q in f]
    o=malla(n,v,f,mat,padre,True,bisel,seg); return o
def cil(n,p,q,r,mat,padre=None,lados=24,r2=None,bisel=.0):
    p,q=V(p),V(q); d=q-p; r2=r if r2 is None else r2; v=[];f=[]
    for z,rr in((0,r),(d.length,r2)): v+=[(rr*math.cos(2*math.pi*i/lados),rr*math.sin(2*math.pi*i/lados),z) for i in range(lados)]
    f=[(i,(i+1)%lados,(i+1)%lados+lados,i+lados) for i in range(lados)]+[tuple(range(lados-1,-1,-1)),tuple(range(lados,2*lados))]
    o=malla(n,v,f,mat,padre,True,bisel or min(r,r2,.02)*.4+.0005,2); o.location=p; o.rotation_mode='QUATERNION'; o.rotation_quaternion=d.to_track_quat('Z','Y'); return o
def tubo(n,pts,r,mat,padre=None,res=6,cierra=False):
    c=bpy.data.curves.new(n,'CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=res; s=c.splines.new('POLY'); s.points.add(len(pts)-1); s.use_cyclic_u=cierra; s.use_smooth=True
    for q,p in zip(s.points,pts): q.co=(*map(float,p),1)
    if mat: c.materials.append(mat)
    return enlaza(bpy.data.objects.new(n,c),padre)
def torno(n,pr,mat,padre=None,lados=96):
    """Revolución alrededor de Y de un perfil (radio, y)."""
    k=len(pr); v=[(r*math.cos(2*math.pi*i/lados),y,r*math.sin(2*math.pi*i/lados)) for i in range(lados) for r,y in pr]; f=[(i*k+j,i*k+j+1,((i+1)%lados)*k+j+1,((i+1)%lados)*k+j) for i in range(lados) for j in range(k-1)]
    o=malla(n,v,f,mat,padre,True); return o
def vacio(n,loc=(0,0,0),padre=None): o=bpy.data.objects.new(n,None); o.location=loc; return enlaza(o,padre)
# ---------------------------------------------------------------- ruido periódico (tesela LX x LY)
def tesela(nx,ny,dx,escala,sem,exp=1.8,lo=0.):
    r=np.random.default_rng(sem); F=np.fft.rfft2(r.normal(0,1,(nx,ny))); kx=np.fft.fftfreq(nx,dx)[:,None]; ky=np.fft.rfftfreq(ny,dx)[None]; k=np.sqrt(kx**2+ky**2); k0=1/escala
    F*=1/(1+(k/k0)**2)**(exp/1.); z=np.fft.irfft2(F,(nx,ny)); z-=z.mean(); return (z/z.std()).astype('f4')
def muestrea(T,x,y,dx):
    nx,ny=T.shape; u=(x/dx)%nx; w=(y/dx)%ny; i=np.floor(u).astype(int); j=np.floor(w).astype(int); fu=u-i; fw=w-j; i%=nx; j%=ny; i2=(i+1)%nx; j2=(j+1)%ny
    return (T[i,j]*(1-fu)+T[i2,j]*fu)*(1-fw)+(T[i,j2]*(1-fu)+T[i2,j2]*fu)*fw
class Rejilla:
    """Malla de alturas con topología fija que se rehace en cada fotograma."""
    def __init__(s,n,x,y,mat):
        s.x,s.y=np.meshgrid(x,y,indexing='ij'); a_,b_=s.x.shape; i=np.arange(a_*b_).reshape(a_,b_); q=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4)
        me=bpy.data.meshes.new(n); me.vertices.add(a_*b_); me.loops.add(q.size); me.polygons.add(len(q)); me.loops.foreach_set('vertex_index',q.ravel().astype('i4')); me.polygons.foreach_set('loop_start',np.arange(0,q.size,4,dtype='i4')); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth',np.ones(len(q),bool)); me.materials.append(mat); s.me=me; s.o=enlaza(bpy.data.objects.new(n,me)); s.at={}
    def pon(s,X,Z,**at):
        s.me.vertices.foreach_set('co',np.stack([X,s.y,Z],-1).astype('f4').ravel())
        for k,v in at.items():
            if k not in s.at: s.me.attributes.new(k,'FLOAT','POINT'); s.at[k]=1
            s.me.attributes[k].data.foreach_set('value',v.astype('f4').ravel())
        s.me.update()
class Puntos:
    def __init__(s,n,mat): s.n=n; s.mat=mat; s.o=None
    def pon(s,P,R,VEL):
        if s.o: d=s.o.data; bpy.data.objects.remove(s.o); bpy.data.pointclouds.remove(d)
        pc=bpy.data.pointclouds.new(s.n); pc.resize(len(P)); at=pc.attributes
        (at.get('position') or at.new('position','FLOAT_VECTOR','POINT')).data.foreach_set('vector',P.astype('f4').ravel()); (at.get('radius') or at.new('radius','FLOAT','POINT')).data.foreach_set('value',R.astype('f4'))
        at.new('velocity','FLOAT_VECTOR','POINT').data.foreach_set('vector',VEL.astype('f4').ravel()); pc.materials.append(s.mat); s.o=enlaza(bpy.data.objects.new(s.n,pc))
def difumina(g,sig):
    if sig<.4: return g
    for ax in range(3):
        r=int(3*sig)+1; k=np.exp(-.5*(np.arange(-r,r+1)/sig)**2); k/=k.sum(); n=g.shape[ax]+2*r; G=np.fft.rfft(g,n,axis=ax); K=np.fft.rfft(k,n); sh=[1,1,1]; sh[ax]=-1; q=np.fft.irfft(G*K.reshape(sh),n,axis=ax); g=np.take(q,np.arange(r,r+g.shape[ax]),axis=ax)
    return g.astype('f4')
class Humo:
    """Nube de nieve en polvo: partículas borrosas acumuladas en un volumen OpenVDB."""
    def __init__(s,n,o,t,vox,mat): s.n,s.org,s.t,s.vox,s.mat=n,np.array(o,'f4'),[int(math.ceil(q/vox)) for q in t],vox,mat; s.o=None
    def pon(s,P,sig,w,f,grupos=5):
        G=np.zeros(s.t,'f4'); q=np.quantile(sig,np.linspace(0,1,grupos+1))
        for i in range(grupos):
            m=(sig>=q[i])&(sig<=q[i+1]); g=np.zeros(s.t,'f4'); I=((P[m]-s.org)/s.vox).astype(int); ok=((I>=0)&(I<np.array(s.t))).all(1); I=I[ok]; np.add.at(g,(I[:,0],I[:,1],I[:,2]),w[m][ok]/s.vox**3); G+=difumina(g,sig[m].mean()/s.vox)
        G[G<.004*max(G.max(),1e-9)]=0; b=vdb.FloatGrid(); b.copyFromArray(G); b.name='density'; b.gridClass=vdb.GridClass.FOG_VOLUME; T=vdb.createLinearTransform(voxelSize=s.vox); T.postTranslate(tuple(float(x) for x in s.org)); b.transform=T
        fn=f'/tmp/{s.n}_{os.getpid()}_{f}.vdb'; vdb.write(fn,grids=[b])
        if s.o: d=s.o.data; bpy.data.objects.remove(s.o); bpy.data.volumes.remove(d); os.path.exists(s.fn) and os.remove(s.fn)
        vo=bpy.data.volumes.new(s.n); vo.filepath=fn; vo.materials.append(s.mat); s.fn=fn; s.o=enlaza(bpy.data.objects.new(s.n,vo)); return float(G.max())
def mat_humo(n,dens,col=(.95,.97,1,1),an=.45):
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree
    for x in list(nt.nodes):
        if x.type!='OUTPUT_MATERIAL': nt.nodes.remove(x)
    out=next((x for x in nt.nodes),None) or nt.nodes.new('ShaderNodeOutputMaterial'); at=nt.nodes.new('ShaderNodeAttribute'); at.attribute_name='density'; mu=nt.nodes.new('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=dens; s=nt.nodes.new('ShaderNodeVolumeScatter'); s.inputs['Color'].default_value=col; s.inputs['Anisotropy'].default_value=an
    nt.links.new(at.outputs['Fac'],mu.inputs[0]); nt.links.new(mu.outputs[0],s.inputs['Density']); em=nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value=(.80,.88,1,1); me=nt.nodes.new('ShaderNodeMath'); me.operation='MULTIPLY'; me.inputs[1].default_value=dens*.20; nt.links.new(at.outputs['Fac'],me.inputs[0]); nt.links.new(me.outputs[0],em.inputs[1]); ad=nt.nodes.new('ShaderNodeAddShader'); nt.links.new(s.outputs[0],ad.inputs[0]); nt.links.new(em.outputs[0],ad.inputs[1]); nt.links.new(ad.outputs[0],out.inputs['Volume']); return m
def mat_nieve(n,tam=2.,suelta=False,obj=True,caja=False):
    m=M(n); p=m.co() if obj else m.geo('Position'); m.b.inputs['Subsurface Weight'].default_value=.35 if not suelta else .15; m.b.inputs['Subsurface Radius'].default_value=(.05,.07,.10); m.b.inputs['Subsurface Scale'].default_value=.5; m.b.inputs['Specular IOR Level'].default_value=.35
    if suelta: m.col((.90,.93,.97,1)); m.rug(.75); return m
    d=m.img('snow_02_diff.jpg',p,tam,True,caja); g=m.N.new('ShaderNodeGamma'); bw=m.N.new('ShaderNodeRGBToBW'); m.L(d,bw.inputs[0]); m.L(bw.outputs[0],g.inputs[0]); g.inputs[1].default_value=.38; m.col(m.mix(.80,g.outputs[0],(.89,.94,1.,1))); m.rug(.72)
    m.nor(m.bump(m.img('snow_02_disp.jpg',p,tam,False,caja),.9,.05,m.nmap(m.img('snow_02_nor_gl.jpg',p,tam,False,caja),1.3 if not caja else .25))); return m
def lineal(idb):
    for ly in idb.animation_data.action.layers:
        for st in ly.strips:
            for bg in st.channelbags:
                for fc in bg.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation='LINEAR'
suave=lambda x: np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
