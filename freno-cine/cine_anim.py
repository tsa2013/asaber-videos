# Plano "freno" del ascensor en movimiento con las 13 técnicas (ver LEEME). T=0,7 s se rompe la cuerda; T=0,955 s muerde el gancho.
# Uso: python cine_anim.py <carpeta> --frames 0-95 [--paso 1] [--pct 100] [--samples 64] [--nomb] [--tex carpeta]
import bpy,sys,math,random,os,time,numpy as np
AQ=os.path.dirname(os.path.abspath(__file__)); SRC=AQ+'/escena3d_ascensor.py'
OUT=os.path.abspath(sys.argv[1]); os.makedirs(OUT,exist_ok=True); a=lambda n,d: sys.argv[sys.argv.index(n)+1] if n in sys.argv else d
FR,PASO,PCT,SPP,MB=a('--frames','0-95'),int(a('--paso','1')),a('--pct','100'),a('--samples','64'),'--nomb' not in sys.argv; TEX=a('--tex','/tmp/w/tex')+'/'
src=open(SRC).read().split("desde, hasta, pasoF =")[0]
sys.argv=['x','/tmp','freno','101','--pct',PCT,'--samples',SPP]
G={'__name__':'esc'}; exec(compile(src,SRC,'exec'),G); g=lambda k:G[k]
sc=g('sc'); hexc=g('hexc'); V=g('Vector')
g('plano')('freno',50); bpy.context.view_layer.update()
random.seed(3); rnd=random.uniform
for o in list(sc.objects):
    if o.type=='MESH':
        if o.hide_render: bpy.data.objects.remove(o); continue
        for m in list(o.modifiers): o.modifiers.remove(m)
for k in ('suelo','pared','sun','c_baja','c_alta','c_torno'): bpy.data.objects.remove(g(k))
for o in list(sc.objects):
    if o.name.startswith('zocalo'): bpy.data.objects.remove(o)
# ---- materiales
def nuevo(n):
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; return m,nt.nodes,nt.links.new,nt.nodes['Principled BSDF']
def img(N,f,col):
    t=N.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(TEX+f,check_existing=True); t.projection='BOX'; t.projection_blend=.15
    if not col: t.image.colorspace_settings.name='Non-Color'
    return t
def ruido(N,L,co,esc,det=6,dist=0):
    n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=esc; n.inputs['Detail'].default_value=det; n.inputs['Distortion'].default_value=dist
    if co: L(co,n.inputs['Vector'])
    return n.outputs['Fac']
def rampa(N,L,f,a,b,ca=(0,0,0,1),cb=(1,1,1,1)):
    r=N.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position=a; e[1].position=b; e[0].color=ca; e[1].color=cb; L(f,r.inputs[0]); return r.outputs[0]
def mezcla(N,L,f,A,B,modo='MIX'):
    m=N.new('ShaderNodeMix'); m.data_type='RGBA'; m.blend_type=modo
    for s,v in ((0,f),(6,A),(7,B)):
        if hasattr(v,'links'): L(v,m.inputs[s])
        else: m.inputs[s].default_value=v
    return m.outputs[2]
def bump(N,L,h,fu,di,nor=None):
    b=N.new('ShaderNodeBump'); b.inputs['Strength'].default_value=fu; b.inputs['Distance'].default_value=di; L(h,b.inputs['Height'])
    if nor: L(nor,b.inputs['Normal'])
    return b.outputs[0]
def cavidad(N,L,dist=.06):   # oclusión ambiental: mugre en los huecos
    ao=N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value=dist; ao.samples=8; return rampa(N,L,ao.outputs['AO'],.35,.95)
def madera(eje,tinte,i):
    m,N,L,b=nuevo(f'madera_{eje}_{i}'); tc=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); L(tc.outputs['Object'],mp.inputs[0])
    mp.inputs['Rotation'].default_value={'Z':(0,0,0),'X':(0,math.pi/2,0),'Y':(math.pi/2,0,0)}[eje]; mp.inputs['Scale'].default_value=(.62,)*3; mp.inputs['Location'].default_value=(i*.37,i*.21,i*.53)
    d,n,r=(img(N,f'rw_{k}.jpg',k=='diff') for k in ('diff','nor_gl','rough'))
    for t in (d,n,r): L(mp.outputs[0],t.inputs[0])
    c=mezcla(N,L,1.,d.outputs[0],hexc(tinte),'MULTIPLY'); c=mezcla(N,L,.75,c,cavidad(N,L),'MULTIPLY')
    gm=N.new('ShaderNodeGamma'); gm.inputs[1].default_value=.72; L(c,gm.inputs[0]); L(gm.outputs[0],b.inputs['Base Color'])
    L(r.outputs[0],b.inputs['Roughness']); nm=N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value=1.2; L(n.outputs[0],nm.inputs['Color'])
    L(bump(N,L,d.outputs[0],.55,.012,nm.outputs[0]),b.inputs['Normal']); return m
def metal(n,color,pint=None,rug=(.22,.6)):
    m,N,L,b=nuevo(n); co=N.new('ShaderNodeTexCoord').outputs['Object']; b.inputs['Metallic'].default_value=1
    f=ruido(N,L,co,7,8,.6); fi=ruido(N,L,co,60,6); oxi=rampa(N,L,f,.50,.66)
    base=mezcla(N,L,oxi,hexc(color),hexc('#5A3320')); r=mezcla(N,L,oxi,(rug[0],)*3+(1,),(rug[1]+.2,)*3+(1,))
    if pint:   # pintura gastada: se ha ido de los cantos y de manchas
        ge=N.new('ShaderNodeNewGeometry'); be=N.new('ShaderNodeBevel'); be.samples=8; be.inputs['Radius'].default_value=.03; dt=N.new('ShaderNodeVectorMath'); dt.operation='DOT_PRODUCT'; L(ge.outputs['Normal'],dt.inputs[0]); L(be.outputs[0],dt.inputs[1])
        s=N.new('ShaderNodeMath'); s.operation='MULTIPLY_ADD'; s.inputs[1].default_value=-1.1; L(dt.outputs['Value'],s.inputs[0]); s.inputs[2].default_value=1.1; s2=N.new('ShaderNodeMath'); s2.operation='ADD'; L(s.outputs[0],s2.inputs[0]); L(ruido(N,L,co,11,9,.8),s2.inputs[1]); s=s2
        q=rampa(N,L,s.outputs[0],.535,.56); base=mezcla(N,L,q,hexc(pint),base); r=mezcla(N,L,q,(.38,)*3+(1,),r)
        iv=N.new('ShaderNodeInvert'); L(q,iv.inputs['Color']); mt=N.new('ShaderNodeRGBToBW'); L(q,mt.inputs[0]); L(mt.outputs[0],b.inputs['Metallic'])
    base=mezcla(N,L,.8,base,cavidad(N,L,.04),'MULTIPLY'); L(base,b.inputs['Base Color']); L(r,b.inputs['Roughness'])
    L(bump(N,L,fi,.25,.004,bump(N,L,f,.35,.012)),b.inputs['Normal']); return m
MM={'madera':'#E8B488','madera2':'#B98560'}; mats={}
acero=metal('acero_c','#A9ADB3',rug=(.2,.5)); hierro=metal('hierro_c','#6A6C70',rug=(.32,.6)); rojo=metal('rojo_c','#9A9CA0',pint='#B3140F'); amar=metal('amar_c','#A08A60',pint='#D99A1C')
for i,o in enumerate([o for o in sc.objects if o.type=='MESH']):
    if not o.data.materials: continue
    k=o.data.materials[0].name; d=o.dimensions; ej='XYZ'[max(range(3),key=lambda j:d[j])]
    nm=madera(ej,MM[k],i) if k in MM else {'acero':acero,'hierro':hierro,'rojo':rojo,'amar':amar}.get(k)
    if nm: o.data.materials.clear(); o.data.materials.append(nm)
    if o.name.startswith(('c_baja','c_alta','c_torno')): continue
    e=min(d); bv=o.modifiers.new('bv','BEVEL'); bv.width=min(.022,e*.14); bv.segments=4; bv.limit_method='ANGLE'; bv.harden_normals=True
    for p in o.data.polygons: p.use_smooth=True
    if k in MM:   # cantos irregulares: la madera no es una caja perfecta
        su=o.modifiers.new('s','SUBSURF'); su.subdivision_type='SIMPLE'; su.levels=su.render_levels=6 if max(d)>3 else 5
        t=bpy.data.textures.new('t','CLOUDS'); t.noise_scale=.22; t.noise_depth=3; dm=o.modifiers.new('d','DISPLACE'); dm.texture=t; dm.strength=.03; dm.mid_level=.5; dm.texture_coords='LOCAL'
# pernos de hierro que sujetan la cremallera al poste
for z in np.arange(.73,7,.52):
    bpy.ops.mesh.primitive_cylinder_add(radius=.035,depth=.03,vertices=6,location=(1.1,-.17,z),rotation=(math.pi/2,rnd(0,1),0)); o=bpy.context.object; o.data.materials.append(hierro); o.modifiers.new('b','BEVEL').width=.006
bpy.ops.mesh.primitive_cube_add(size=1,location=(1.1-.13-.012,0,3.7)); pl=bpy.context.object; pl.scale=(.03,.31,7); pl.data.materials.append(acero)
m,N,L,b=nuevo('cuerda_c'); co=N.new('ShaderNodeTexCoord').outputs['Object']; n=ruido(N,L,co,90,8,1)
L(mezcla(N,L,n,hexc('#6E4F2A'),hexc('#D9B77C')),b.inputs['Base Color']); b.inputs['Roughness'].default_value=.95; L(bump(N,L,n,.6,.006),b.inputs['Normal'])
b.inputs['Subsurface Weight'].default_value=.12; b.inputs['Subsurface Radius'].default_value=(.02,.012,.006); CU=m
# ---- cielo HDRI + sol suave por la ventana + aire con polvo (luz volumétrica)
w=sc.world; N=w.node_tree.nodes; L=w.node_tree.links.new; bg=N['Background']; e=N.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(TEX+'attic.hdr'); mp=N.new('ShaderNodeMapping'); tc=N.new('ShaderNodeTexCoord')
L(tc.outputs['Generated'],mp.inputs[0]); L(mp.outputs[0],e.inputs[0]); mp.inputs['Rotation'].default_value=(0,0,math.radians(0.)); L(e.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=float('.24')
cam=sc.camera; cd=cam.data
def foco(loc,al,W,ang,col,r=.12,mez=.25):
    l=bpy.data.lights.new('s','SPOT'); l.energy=W; l.spot_size=math.radians(ang); l.spot_blend=mez; l.shadow_soft_size=r; l.color=col; o=bpy.data.objects.new('s',l); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(V(al)-V(loc)).to_track_quat('-Z','Y').to_euler(); return o
foco((-3.6,3.2,9.6),(.75,0,5.1),float('9500'),34,(1,.80,.56),.10)
foco((-3.0,-4.5,6.8),(.8,0,5.2),620,50,(1,.9,.78),.9); foco((4.2,1.6,5.2),(1.1,0,5.2),700,45,(.55,.72,1),.5)
# listones de la ventana: parten el sol en rayos
mk,*_=nuevo('negro')
for i in range(5):
    bpy.ops.mesh.primitive_cube_add(size=1); o=bpy.context.object; d=(V((.75,0,5.1))-V((-3.6,3.2,9.6))).normalized(); o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); o.scale=(.075,1.6,.02); o.location=V((-3.6,3.2,9.6))+d*1.3+(o.rotation_euler.to_matrix()@V((-.36+.18*i,0,0))); o.data.materials.append(mk); o.visible_camera=False
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,5.5)); v=bpy.context.object; v.scale=(9,7.2,9); m=bpy.data.materials.new('aire'); m.use_nodes=True; nt=m.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF']); vs=nt.nodes.new('ShaderNodeVolumeScatter'); vs.inputs['Density'].default_value=float('.03'); vs.inputs['Anisotropy'].default_value=.55; nt.links.new(vs.outputs[0],nt.nodes['Material Output'].inputs['Volume']); v.data.materials.append(m)

# ---------------------------------------------------------------- física y tiempos
TS,G9=.70,9.8; H0,H1=3.0,2.68; TI=TS+math.sqrt(2*(H0-H1)/G9)      # rotura; impacto a los 0,256 s de caída libre
cl=lambda x,a=0.,b=1.: max(a,min(b,x)); eo=lambda x: 1-(1-cl(x))**3; suave=lambda x: cl(x)**2*(3-2*cl(x))
def altura(t):
    if t<TS: return H0+.004*math.sin(t*47)*suave(t/.5)-.012*suave((t-.35)/.3)
    if t<TI: return H0-.012-.5*G9*(t-TS)**2*(H0-.012-H1)/(H0-H1)
    u=t-TI; return H1+.045*abs(math.sin(u*15))*math.exp(-u*6.5)
def gancho(t):   # el muelle lo dispara al perder la tensión
    if t<TS: return .0+.02*suave((t-.35)/.3)
    u=t-TS; return cl(u/.13)**1.6*(1-.10*math.exp(-max(0,u-.13)*9)*math.cos((u-.13)*60)*(u>.13))
def ballesta(t):      # arco de la ballesta: la cuerda tensa la dobla hacia arriba; al romperse, se estira y vibra
    if t<TS: return 1+.06*suave((t-.35)/.3)
    u=t-TS; return math.exp(-u*16)*math.cos(u*70)+(.22*math.exp(-(t-TI)*8)*math.sin((t-TI)*62) if t>TI else 0)
def camara(t):
    k=suave(t/3.2); sh=.030*math.exp(-(t-TI)*8) if t>TI else 0
    p=np.array([.0+.10*k,-3.25+.55*k,5.52-.10*k]); q=np.array([.70+.03*k,0,5.42-.12*k]); return p+sh*np.array([math.sin(t*95),0,math.cos(t*71)]),q+sh*1.4*np.array([math.cos(t*83),0,math.sin(t*105)])
BR=6.02                                   # altura a la que se parte la cuerda
# trozo de abajo: varilla flexible con dos modos de vibración amortiguados; la sacuden la rotura y el golpe del gancho
NN=16; DT=1/960; LON=BR-(H0-.012+2.62)
def simula():
    x=np.zeros(4); x[2]=2.5; x[3]=-34.; H=[x[:2].copy()]; t=TS
    while t<3.6:
        ac=(altura(t+DT)-2*altura(t)+altura(t-DT))/DT**2 if t>TS+2*DT else 0; ac=cl(ac,-60,900)
        q0=1.12; f0=-(11.**2)*(x[0]-q0)-2*.17*11*x[2]+ac*.055; f1=-(34.**2)*x[1]-2*.13*34*x[3]-ac*.16
        x[2]+=f0*DT; x[3]+=f1*DT; x[:2]+=x[2:]*DT; x[0]=cl(x[0],-.5,1.65); H.append(x[:2].copy()); t+=DT
    return np.array(H)
SIM=simula()
def baja(t):
    b=np.array([0,0,altura(t)+2.62]); s=np.linspace(0,1,NN)
    if t<=TS: return b+np.c_[0*s,0*s,s*(BR-b[2])]
    k=min(int((t-TS)/DT),len(SIM)-2); w=(t-TS)/DT-k; q,e=SIM[k]+(SIM[k+1]-SIM[k])*min(w,1)
    an=q*np.clip(s*1.9-.12,0,1)**.8+e*np.sin(s*math.pi*1.5)*s; az=-.55; d=np.c_[np.sin(an)*math.cos(az),np.sin(an)*math.sin(az),np.cos(an)]*LON/(NN-1)
    return b+np.r_[[[0,0,0]],np.cumsum((d[1:]+d[:-1])/2,axis=0)]
def alta(t):       # trozo de arriba: retrocede hacia la polea dando un latigazo
    top=np.array([0,0,7.6]); s=np.linspace(0,1,40)[:,None]
    if t<TS: return top+(np.array([0,0,BR+.012*suave((t-.35)/.3)])-top)*s
    u=t-TS; z=BR+7.0*u+3*u*u; z=min(z,7.75); w=.10*min(1,u/.05)
    return top+np.array([0,0,.3])+(np.array([0,0,z])-top-np.array([0,0,.3]))*s+np.c_[np.sin(s*9-u*40)*s*w,np.cos(s*7-u*33)*s*w*.7,0*s]
def torno_(t):     # tramo al torno: tenso, y luego flojo con una onda que se apaga
    p,q=np.array([.42,.34,7.95]),np.array([2.7,.46,1.4]); s=np.linspace(0,1,160)[:,None]; u=max(0,t-TS); k=1-math.exp(-u*5)
    on=.085*math.exp(-u*1.9)*min(1,u/.06)*np.sin(s*math.pi*5-u*24)*np.sin(math.pi*s)+.035*math.exp(-u*1.1)*min(1,u/.1)*np.sin(s*math.pi*2+u*11)*np.sin(math.pi*s)
    return p+(q-p)*s+np.array([-.93,0,-.32])*(np.sin(math.pi*s)*.13*k*(1-.35*math.exp(-u*3)*math.cos(u*9))+on)
# ---- cuerda: 3 cabos de 9 hilos + pelusa + punta deshilachada; toda la malla con la misma topología en cada instante
def remuestrea(C,n):
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]; from_=np.linspace(0,d[-1],n)
    h=np.array([np.interp(from_,d,C[:,k]) for k in range(3)]).T
    for _ in range(2): h[1:-1]=(h[:-2]+2*h[1:-1]+h[2:])/4
    return h,from_
class Cuerda:
    def __init__(s,nom,n,R=.05,puntas=0,pelusa=60,semilla=1):
        s.n,s.R=n,R; r=np.random.default_rng(semilla); s.np_=puntas; s.ne=pelusa; s.r=r
        s.fi=r.uniform(.88,1,puntas); s.fo=r.uniform(-1,1,(puntas,3)); s.fd=r.uniform(-1,1,(puntas,3)); s.fl=r.uniform(.05,.2,puntas); s.fc=np.c_[r.uniform(-1,1,(puntas,2)),r.uniform(-1.2,.5,puntas)]; s.fq=r.uniform(0,1,puntas); s.fw=r.uniform(14,30,puntas)
        s.ei=r.integers(1,n-1,pelusa); s.ea=r.uniform(0,6.28,pelusa); s.el=r.uniform(.02,.05,pelusa); s.et=r.uniform(-.05,.05,pelusa)
        c=bpy.data.curves.new(nom,'CURVE'); c.dimensions='3D'; c.bevel_depth=1; c.bevel_resolution=2; c.resolution_u=1
        for m_ in [n]*27+[9]*puntas+[5]*pelusa: q=c.splines.new('POLY'); q.points.add(m_-1); q.use_smooth=True
        s.o=bpy.data.objects.new(nom,c); sc.collection.objects.link(s.o); c.materials.append(CU); s.tot=n*27+9*puntas+5*pelusa
    def puntos(s,C,t,rota):      # rota 0..1.. = cuánto se ha abierto la punta (0 antes de romperse)
        n,R=s.n,s.R; C,arc=remuestrea(C,n); T=np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]
        U=np.zeros_like(T); u=np.array([1.,0,0]) if abs(T[0,0])<.9 else np.array([0,1.,0])
        for i in range(n): u=u-T[i]*(u@T[i]); u/=np.linalg.norm(u); U[i]=u
        W=np.cross(T,U); ph=arc*2*math.pi/.24; x=np.linspace(0,1,n); ab=1+np.clip((x-.84)/.16,0,1)**1.6*2.2*rota; P=[]; Rr=[]; c_=lambda v: v[:,None]
        for k in range(3):
            a_=ph+k*2*math.pi/3
            for j in range(9):
                q=ph*2.3+j*2*math.pi/8; r2=0 if j==8 else R*.36
                P.append(C+(U*c_(np.cos(a_))+W*c_(np.sin(a_)))*c_(R*.56*ab)+(U*c_(np.cos(q))+W*c_(np.sin(q)))*c_(r2*ab)); Rr.append(np.full(n,R*(.30 if j==8 else .17)))
        z=np.linspace(0,1,9)[:,None]; pre=suave((t-.12)/.55)
        for i in range(s.np_):       # hilos que van saltando antes de la rotura
            nac=.12+.55*s.fq[i]*1.0; vis=eo((t-nac)/.07) if s.fq[i]<.45 else eo((t-TS)/.05); p=C[int(s.fi[i]*(n-1))]+s.fo[i]*R*.9
            sw=1+.35*math.exp(-max(0,t-max(nac,TS))*4)*math.sin(s.fw[i]*t) ; d=T[-1]+s.fd[i]*(.75+.5*(1-rota)); l=s.fl[i]*max(vis,.002)*(.55+.45*rota)
            P.append(p+d*l*z+s.fc[i]*l*.7*sw*z**2); Rr.append(np.linspace(1,.4,9)*.0022*(vis>0.01))
        z=np.linspace(0,1,5)[:,None]
        for i in range(s.ne):
            j=s.ei[i]; d=U[j]*math.cos(s.ea[i])+W[j]*math.sin(s.ea[i]); P.append(C[j]+d*R*.8+(d*s.el[i]+T[j]*s.et[i])*z); Rr.append(np.full(5,.0011))
        return np.concatenate(P).astype('f4'),np.concatenate(Rr).astype('f4')
    def pon(s,E):                # E = [(puntos,radios)] en -1/4, 0, +1/4 de fotograma
        o=s.o; c=o.data; o.shape_key_clear(); P,R=E[len(E)//2]; i=0; w=np.c_[P,np.ones(len(P),'f4')]
        for sp in c.splines: m=len(sp.points); sp.points.foreach_set('co',w[i:i+m].ravel()); sp.points.foreach_set('radius',R[i:i+m]); i+=m
        if len(E)==3:
            o.shape_key_add(name='B'); ks=[o.shape_key_add(name=x) for x in 'ab']
            for k,(e,vs) in zip(ks,((E[0],(1,0,0)),(E[2],(0,0,1)))):
                k.data.foreach_set('co',e[0].ravel())
                for fr,v in zip((.75,1,1.25),vs): k.value=v; k.keyframe_insert('value',frame=fr)
            lineal(c.shape_keys)
        c.update_tag()
def lineal(idb):
    for ly in idb.animation_data.action.layers:
        for st in ly.strips:
            for bg in st.channelbags:
                for fc in bg.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation='LINEAR'
cb,ca,ct=Cuerda('cb',70,puntas=130,pelusa=60,semilla=1),Cuerda('ca',190,puntas=90,pelusa=120,semilla=2),Cuerda('ct',620,pelusa=900,semilla=3)
# ---------------------------------------------------------------- partículas
def esferas(n,mt,sub=1):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=1); me=bpy.context.object.data; bpy.data.objects.remove(bpy.context.object); me.materials.append(mt); L_=[]
    for _ in range(n): o=bpy.data.objects.new('p',me); sc.collection.objects.link(o); o.rotation_mode='QUATERNION'; o.cycles.use_motion_blur=False; L_.append(o)
    return L_
R=np.random.default_rng(7); HIT=np.array([.985,-.13,2.68+2.62-.25])
gp=[q for q,s in g('ganchos') if s>0][0]; g('plat').location=(0,0,H1); gp.rotation_euler=(0,math.radians(12),0); bpy.context.view_layer.update(); HIT=np.array(gp.matrix_world@V((.335,-.13,-.05)))
mp_,N,L,b=nuevo('polvo'); b.inputs['Base Color'].default_value=(.9,.8,.65,1); b.inputs['Emission Color'].default_value=(1,.75,.45,1); b.inputs['Emission Strength'].default_value=.5
D=esferas(420,mp_); Dp=np.c_[R.uniform(-1.2,2.4,420),R.uniform(-2.2,1.5,420),R.uniform(3.8,6.8,420)]; Dv=R.uniform(-.035,.035,(420,3))+[.03,0,-.02]; Ds=R.uniform(.0015,.0045,420); Df=R.uniform(.5,2,(420,3)); Dh=R.uniform(0,6.28,(420,3))
NP=260; PB=esferas(NP,mp_); Pp=HIT+R.normal(0,.05,(NP,3)); Pv=R.normal(0,1,(NP,3))*[.55,.5,.45]+[-.05,-.25,.05]; Ps=R.uniform(.0012,.0042,NP)      # polvo que suelta el golpe
MC=[]
for i,(c,e) in enumerate((((1,.62,.28,1),75),((1,.42,.10,1),50),((1,.24,.04,1),22),((.9,.10,.01,1),7))):
    m,N,L,b=nuevo(f'chispa{i}'); b.inputs['Emission Color'].default_value=c; b.inputs['Emission Strength'].default_value=e; MC.append(m)
NC=190; CH=[]
for i in range(4): CH.append(esferas(NC,MC[i],2))
u=R.normal(0,1,(NC,3)); u[:,1]=-abs(u[:,1])*.8; u[:,0]-=.35; u[:,2]+=.25; u/=np.linalg.norm(u,axis=1)[:,None]; Cv=u*(R.gamma(2.2,1.05,NC)+.5)[:,None]; Ct=np.where(R.uniform(0,1,NC)<.72,R.uniform(0,.035,NC),np.where(R.uniform(0,1,NC)<.7,.209+R.uniform(0,.03,NC),R.uniform(.03,.2,NC))); Cl=np.minimum(R.exponential(.32,NC)+.12,1.1)*np.where(Ct>.2,.6,1); Cr=R.uniform(.0007,.0017,NC)
K=1.6      # rozamiento del aire (1/s)
def chispa(i,t):
    e=t-TI-Ct[i]
    if e<0 or e>Cl[i]: return None
    f=(1-math.exp(-K*e))/K; vt=np.array([0,0,-G9/K]); p=HIT+vt*e+(Cv[i]-vt)*f; v=vt+(Cv[i]-vt)*math.exp(-K*e); return p,v,e/Cl[i]
ma=[o for o in bpy.data.materials if o.name.startswith('madera_Z')][0]; NA=34; AS=esferas(NA,ma); Av=R.normal(0,1,(NA,3))*[.9,.7,1]+[-.3,-.5,.7]; Aw=R.normal(0,1,(NA,3)); Az=R.uniform(6,22,NA); As=np.c_[R.uniform(.002,.006,(NA,2)),R.uniform(.010,.034,NA)]
pt=bpy.data.lights.new('hit','POINT'); pt.color=(1,.5,.18); pt.shadow_soft_size=.03; po=bpy.data.objects.new('hit',pt); sc.collection.objects.link(po); po.location=HIT+np.array([-.03,-.12,.05])
# ---------------------------------------------------------------- cámara y render
for c_ in list(cam.constraints): cam.constraints.remove(c_)
cd.lens=30; cd.dof.use_dof=True; cd.dof.aperture_fstop=.5
c=sc.cycles; c.max_bounces=6; c.diffuse_bounces=3; c.glossy_bounces=3; c.volume_bounces=0; c.use_adaptive_sampling=True; c.adaptive_threshold=.02; c.sample_clamp_indirect=4; c.sample_clamp_direct=30; c.denoiser='OPENIMAGEDENOISE'
sc.view_settings.view_transform='AgX'
for lk in ('AgX - Medium High Contrast','AgX - High Contrast'):
    try: sc.view_settings.look=lk; break
    except Exception: pass
sc.render.use_motion_blur=MB; sc.render.motion_blur_shutter=.5
plat,mu=g('plat'),g('mu'); GA=g('ganchos')
import bmesh
bm=bmesh.new(); bm.from_mesh(mu.data); bmesh.ops.subdivide_edges(bm,edges=[e for e in bm.edges if abs(e.verts[0].co.x-e.verts[1].co.x)>.5],cuts=24); bm.to_mesh(mu.data); bm.free()
mu.shape_key_add(name='B'); KA=mu.shape_key_add(name='arco'); KA.slider_min=-2; KA.slider_max=2
for q in KA.data: q.co.z+=.13*(1-(q.co.x/.65)**2)
def quat(v): return V(v).to_track_quat('Z','Y')
def pon(f):
    t=f/30; dt=.25/30; ts=(t-dt,t,t+dt) if MB else (t,); sc.cycles.seed=f
    for x in [plat,mu.data.shape_keys,cam]+[q for q,_ in GA]: x.animation_data_clear()
    for i,q in enumerate(ts):
        fr=.75+.25*i if MB else 1; plat.location=(0,0,altura(q)); plat.rotation_euler=(0,0,0); KA.value=ballesta(q)
        for o,s in GA: o.rotation_euler=(0,-s*math.radians(80+(-12-80)*gancho(q)),0)
        p,m=camara(q); cam.location=p; cam.rotation_mode='XYZ'; cam.rotation_euler=(V(m)-V(p)).to_track_quat('-Z','Y').to_euler()
        if MB:
            for o,ch in [(plat,'location'),(KA,'value'),(cam,'location'),(cam,'rotation_euler')]+[(o,'rotation_euler') for o,_ in GA]: o.keyframe_insert(ch,frame=fr)
    if MB:
        for o in [plat,mu.data.shape_keys,cam]+[q for q,_ in GA]: lineal(o)
    ro=lambda q: eo((q-TS)/.10)
    cb.pon([cb.puntos(baja(q),q,ro(q)) for q in ts]); ca.pon([ca.puntos(alta(q),q,ro(q)) for q in ts]); ct.pon([ct.puntos(torno_(q),q,0) for q in ts])
    for i,o in enumerate(D): o.location=Dp[i]+Dv[i]*t*2.2+.02*np.sin(Df[i]*t+Dh[i]); o.scale=(Ds[i],)*3
    e=t-TI
    for i,o in enumerate(PB):
        o.hide_render=e<0
        if e>=0: fa=(1-math.exp(-4.2*e))/4.2; o.location=Pp[i]+Pv[i]*fa+np.array([0,0,-.05*e]); o.scale=(Ps[i]*min(1,e/.04),)*3
    for i in range(NC):
        r=chispa(i,t); lv=-1 if r is None else min(3,int(r[2]*4))
        for k in range(4): CH[k][i].hide_render=k!=lv
        if r: o=CH[lv][i]; v=np.linalg.norm(r[1]); o.location=r[0]; o.rotation_quaternion=quat(r[1]); w=Cr[i]*(1-.55*r[2]); o.scale=(w,w,max(w,v/120*1.0))
    for i,o in enumerate(AS):
        o.hide_render=e<0
        if e>=0: o.location=HIT+Av[i]*e+np.array([0,0,-.5*G9*e*e]); o.rotation_quaternion=V(Aw[i]).normalized().to_track_quat('X','Z') @ __import__('mathutils').Quaternion((0,1,0),Az[i]*e); o.scale=As[i]
    en=0 if e<0 else 26*math.exp(-e*13)+5*math.exp(-e*3.2)+(8*math.exp(-(e-.209)*16) if e>.209 else 0); pt.energy=max(en,1e-4)*(1+.25*math.sin(t*190))
    p,m=camara(t); d=V(m)-V(p); cd.dof.focus_distance=(V(HIT)-V(p)).dot(d.normalized()); sc.frame_set(1); bpy.context.view_layer.update()
x,y=map(int,FR.split('-'))
for f in range(x,y+1,PASO):
    fn=f'{OUT}/f{f:04d}.png'
    if os.path.exists(fn): continue
    t0=time.time(); pon(f); t1=time.time(); sc.render.filepath=fn; bpy.ops.render.render(write_still=True); print('frame',f,round(t1-t0,1),round(time.time()-t1,1),flush=True)
