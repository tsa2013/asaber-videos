# Turbofresa: planos turbo (chorro de 40 m) y cabezal (tambor y rueda lanzadora de cerca).
from entorno20 import *
CAB=PL=='cabezal'; VEL=1.4; mm=materiales('#F2A300'); cam_=vacio('camion'); cuerpo,ruedas,rot=camion(mm,cam_,True); cielo(150,.9)
# ---- cabeza
rojo=pintura('tambor','#C2160F',.35,.10,.75); amarC=pintura('cabeza','#F2A300',.35,.06,.8); HD=vacio('cabeza',(0,0,0),cam_); XT,ZT,RT,AN=4.62,.66,.52,1.36
nn=22; an_=np.linspace(math.radians(95),math.radians(262),nn); fo=[(XT+.60*math.cos(q),ZT+.60*math.sin(q)) for q in an_]; fo2=[(XT+.63*math.cos(q),ZT+.63*math.sin(q)) for q in an_]     # carcasa: media caña detrás del tambor
v=[(x,y,z) for y in(-AN,AN) for x,z in fo+fo2]; k=2*nn; perfil('carc',fo+fo2[::-1],-AN,AN,amarC,HD,.006)
YC=-.05
for s in(-1,1): # placas laterales con cuchilla
    pl=[(3.95,.10),(3.95,1.02),(4.35,1.30),(5.02,1.34),(5.16,1.10),(5.20,.30),(5.05,.05),(4.2,.03)]; perfil('lateral',pl,s*AN-(.02 if s<0 else 0),s*AN+(.02 if s>0 else 0),amarC,HD,.012); caja('filo',(5.18,s*(AN+.0),.70),(.05,.035,1.0),mm['acero'],HD,.01)
    perfil('cort',[(4.9,1.30),(5.03,1.30),(5.30,2.15),(5.20,2.18)],s*(AN-.02),s*(AN+.02),mm['negro'],HD,.004); franjas('fr',(5.02,s*1.2,1.42),.26,.12,mm,HD,num=3)
caja('techo',(4.55,0,1.30),(.9,2.72,.03),amarC,HD,.01); caja('raspa',(4.55,0,.05),(1.0,2.7,.035),mm['acero'],HD,.01)
for s in(-.7,.7): caja('sop',(3.80,s,.72),(.32,.16,.62),mm['chasis'],HD,.02)
TAM=vacio('tambor',(XT,0,ZT),HD); cil('eje',(0,-AN+.03,0),(0,AN-.03,0),.095,rojo,TAM,24)
for s in(-1,1):         # dos cintas helicoidales a contramano llevan la nieve al centro
    for st in(0,1):
        N_=150; u=np.linspace(0,1,N_); y=s*(.14+u*(AN-.20)); th=st*math.pi+s*u*2*math.pi*1.55; vv=[];ff=[]
        for i in range(N_):
            c,q=math.cos(th[i]),math.sin(th[i]); di=RT*(1.0 if i%4<2 else .95)
            for rr,dy in((RT*.62,-.008),(di,-.008),(di,.008),(RT*.62,.008)): vv.append((rr*c,y[i]+dy+(.05*(rr/RT-.6)),rr*q))
        for i in range(N_-1): b=i*4; ff+=[(b+j,b+(j+1)%4,b+4+(j+1)%4,b+4+j) for j in range(4)]
        malla('cinta',vv,ff,rojo,TAM,False)
        for i in range(8,N_-4,18): c,q=math.cos(th[i]),math.sin(th[i]); cil('radio',(.08*c,y[i],.08*q),(RT*.68*c,y[i],RT*.68*q),.022,rojo,TAM,10)
foco((4.95,.1,1.22),(4.05,-.05,.62),20,120,(1,.95,.88),.05,.6,HD); foco((5.0,.9,1.2),(4.3,.2,.6),9,110,(1,.95,.88),.05,.6,HD)
IMP=vacio('rodete',(4.02,YC,ZT+.02),HD); torno_=torno('aro',[(.56,-.17),(.60,-.17),(.60,.14),(.56,.14)],amarC,HD,64); torno_.location=(4.02,YC,ZT+.02); torno_.rotation_euler=(0,0,math.pi/2)
cil('disco',(-.14,0,0),(-.11,0,0),.545,mm['acero'],IMP,48); cil('cubo',(-.12,0,0),(.10,0,0),.13,rojo,IMP,24)
for i in range(5): q=2*math.pi*i/5; e=vacio('p',(0,0,0),IMP); e.rotation_euler=(q,0,0); caja('pala',(0,0,.33),(.22,.025,.42),rojo,e,.006); caja('pala2',(.09,.03,.33),(.02,.07,.42),mm['acero'],e,.004)
# chimenea: sale del rodete, sube y gira hacia la derecha
def tubo_cuad(n,pts,w,h,mat,padre):
    pts=np.array(pts,float); T=np.gradient(pts,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; vv=[];ff=[]; X=np.array([1.,0,0])
    for i,(p,d) in enumerate(zip(pts,T)): B=np.cross(d,X); B/=np.linalg.norm(B); A=np.cross(B,d); ww=w*(1-.25*i/len(pts)); vv+=[p+A*sx*ww/2+B*sy*h/2 for sx,sy in((-1,-1),(1,-1),(1,1),(-1,1))]
    for i in range(len(pts)-1): b=i*4; ff+=[(b+j,b+(j+1)%4,b+4+(j+1)%4,b+4+j) for j in range(4)]
    o=malla(n,vv,ff,mat,padre,True); m=o.modifiers.new('s','SOLIDIFY'); m.thickness=.02; m=o.modifiers.new('b','BEVEL'); m.width=.02; m.segments=2; m.limit_method='ANGLE'; return o
q=np.linspace(0,1,16); EL=math.radians(47); BO=np.array([4.02,-.62,2.72]); ch=[(4.02,.36,1.05),(4.02,.38,1.35),(4.02,.38,1.65)]+[(4.02,.38-(1-math.cos(z*(math.pi/2-EL+.0)))*1.25-.62*z**2,1.65+1.07*math.sin(z*math.pi/2*.93)) for z in q[1:]]
P_=np.array(ch); tubo_cuad('chim',P_,.42,.34,amarC,HD); BO=P_[-1]; DB=P_[-1]-P_[-3]; DB/=np.linalg.norm(DB); DB=np.array([.03,-math.cos(EL),math.sin(EL)])
cil('gir',(4.02,.38,1.34),(4.02,.38,1.44),.31,mm['negro'],HD,32); cil('hid',(4.25,.30,1.5),(4.22,-.1,2.35),.03,mm['acero'],HD); caja('mot',(3.78,.0,1.45),(.34,.9,.34),amarC,HD,.04)
# ---- nieve honda
DX2=.05; ms=mat_nieve('nieve',2.,caja=True); XF=5.12; ALT=1.38; BORD=.35 if not CAB else .10
TR=tesela(1024,1024,DX2,2.4,31,1.6); TF=tesela(1024,1024,DX2,.22,32,1.2); TG=tesela(1024,1024,DX2,.6,33,1.2)
if CAB: gx=np.r_[np.arange(-10,3,.2),np.arange(3,8.5,.025),np.arange(8.6,14,.1),np.arange(14.3,60,.6)]; gy=np.r_[np.arange(-40,-6,.5),np.arange(-6,-2,.08),np.arange(-2,2.2,.025),np.arange(2.3,8,.1),np.arange(8,50,.7)]
else: gx=np.r_[np.arange(-40,-3,.4),np.arange(-3,9,.045),np.arange(9.1,16,.1),np.arange(16.5,70,.6)]; gy=np.r_[np.arange(-60,-8,.5),np.arange(-8,-2.6,.12),np.arange(-2.6,3,.045),np.arange(3.1,9,.12),np.arange(9,50,.7)]
SU=Rejilla('nieve',gx,gy,ms.m)
def terreno(t):
    X,Y=SU.x,SU.y; wx=X+VEL*t; n1,n2,n3=(muestrea(q,wx,Y+70,DX2) for q in(TR,TF,TG)); hondo=ALT*(1+.07*n1)+.035*n3+.012*n2+np.clip(-Y-6,0,40)*.09+np.clip(Y-8,0,40)*.08
    ba=.10+.03*n1+.018*n2+.03*n3                                             # carril ya limpio
    m=suave((BORD+.10*n1+.03*n3-Y)/(.30)+.5); m=np.maximum(m,.30*suave((Y-5.8+.2*n1)/1.6+.5)); z=ba+(hondo-ba)*m
    fr=XF+.03*n3+.012*np.abs(n2)+.10*(1-np.clip(z/ALT,0,1))+.03*np.sin(Y*7+n1); dentro=suave((AN+.05-np.abs(Y)+.02*n2)/.05+.5); tr=suave((fr-X)/.07+.5)*dentro; res=.012+.012*n2+.01*n3; z=z*(1-tr)+res*tr
    mo=dentro*np.exp(-np.clip(X-fr,0,9)/.5)*(.05+.022*n2+.02*n1); z+=np.where(X>fr,mo,0); SU.pon(wx,z); SU.o.location=(-VEL*t,0,0)
paso=vacio('paso'); AB=abetos(); r_=np.random.default_rng(15)
for i in range(46):
    lad=1 if i%3 else -1; y=(r_.uniform(11,30) if lad>0 else -r_.uniform(16,44)); s=r_.uniform(.8,1.6); o=enlaza(bpy.data.objects.new('ab',AB[i%3]),paso); o.location=(r_.uniform(-45,30),y,.8+abs(y)*.05); o.scale=(s,)*3; o.rotation_euler=(0,0,r_.uniform(0,6))
for k in range(-7,1):
    for j in range(8): cil('poste',(k*8.+2.2,5.0,j*.35),(k*8.+2.2,5.0,(j+1)*.35),.035,mm['rojo'] if j%2 else mm['amar'],paso,12)
# ---- chorro
c3=mat_nieve('suelta',suelta=True,obj=False).m; G1=Puntos('grano',c3); G2=Puntos('copos',c3); G4=Puntos('viruta',c3); hu=mat_humo('polvo',float(a('--dens','1.')))
HM=Humo('chorro',(-9,-48,-.2),(18,50,19),.20,hu) if not CAB else Humo('chorro',(1,-9,-.2),(6,11,8),.08,hu); HL=Humo('local',(3.6,-2.6,-.1),(3.4,5.2,3.),.06,hu); G9=9.8; VIENTO=np.array([-.9,-1.5,0.])
r_=np.random.default_rng(16); NG=int(a('--granos','260000')); BO=np.array(BO)
def familia(n,kd,dv,sem):
    r=np.random.default_rng(sem); fa=r.uniform(0,TT,n); pul=1+.07*np.sin(3*W_*fa)+.05*np.sin(11*W_*fa+1)+.05*np.sin(23*W_*fa+2)+.03*np.sin(41*W_*fa); sp=26.5*pul*r.normal(1,.035,n); d=DB+r.normal(0,dv,(n,3)); d[:,0]+=.02*np.sin(5*W_*fa); return dict(f=fa,v=d*sp[:,None],k=r.uniform(*kd,n),p=BO+np.stack([r.uniform(-.14,.14,n),r.uniform(-.1,.1,n),r.uniform(-.1,.1,n)],-1))
F1=familia(NG,(.16,.75),.030,1); F2=familia(60000,(.35,1.5),.036,2); F1r=np.random.default_rng(3).lognormal(math.log(.010 if not CAB else .006),.5,NG).clip(.003,.03)
def vuela(F,t):
    e=(t-F['f'])%TT; k=F['k']; vt=VIENTO+np.stack([0*k,0*k,-G9/k],-1); q=(1-np.exp(-k*e))/k; return F['p']+vt*e[:,None]+(F['v']-vt)*q[:,None],vt+(F['v']-vt)*np.exp(-k*e)[:,None],e
NV=9000 if not CAB else 42000; Vf=r_.uniform(0,TT,NV); Vy=r_.uniform(-AN+.05,BORD+.15,NV); Vq=r_.uniform(-.9,.9,NV); Vr=r_.lognormal(math.log(.009),.65,NV).clip(.003,.05); Vd=r_.uniform(.5,1.1,NV); Vs=r_.uniform(.35,.8,NV); Vx=r_.normal(0,1,(NV,3)); TV=11 if not CAB else 8; OM=2*math.pi*TV/TT
def viruta(t):      # nieve arrancada: gira con el tambor y va hacia el centro
    e=(t-Vf)%TT; u=e/Vd; m=u<1; q=Vq-OM*e*.55; r=RT*(1.03-.35*u*Vs); y=Vy*(1-.75*suave(u)); P=np.stack([XT+r*np.cos(q),y,ZT+r*np.sin(q)],-1)+Vx*.03*u[:,None]; Ve=np.stack([r*OM*.55*np.sin(q),-Vy*.8,-r*OM*.55*np.cos(q)],-1); return P,Ve,m&(P[:,2]>.03)
NB=9000; Bf=r_.uniform(0,TT,NB); By=r_.uniform(-AN-.05,BORD+.2,NB); Bv=np.stack([r_.uniform(.1,1.5,NB),r_.normal(0,.6,NB),r_.uniform(.2,2.4,NB)],-1); Bz=r_.uniform(.2,1.35,NB)
NC=7000; CO=np.stack([r_.uniform(-14,18,NC),r_.uniform(-16,16,NC),r_.uniform(0,10,NC)],-1); CR=r_.uniform(.0035,.009,NC); CV=np.stack([0*CR-1.6,0*CR-1.2,-10/TT+0*CR],-1)
def particulas(t,f):
    P,Ve,e=vuela(F1,t); m=(P[:,2]>.3)&(e<4.6)&((P[:,1]>-9) if CAB else True); G1.pon(P[m],(F1r*(1+.10*e))[m],Ve[m])
    P,Ve,e=vuela(F2,t); m=(P[:,2]>-.5)&(e<4.8); P=P.copy(); P[:,2]=np.maximum(P[:,2],.5); sg=.07+.34*e**.9; HM.pon(P[m],sg[m],np.exp(-e[m]*.18)*np.clip((4.8-e[m])/1.2,0,1)*(6e-3 if not CAB else 2.2e-3),f)
    P,Ve,m=viruta(t); G4.pon(P[m],Vr[m],Ve[m])
    e=(t-Bf)%TT; m=e<1.3; k=3.5; P=np.stack([XF+.05+0*e,By,Bz],-1)+VIENTO*.5*e[:,None]+Bv*((1-np.exp(-k*e))/k)[:,None]-np.stack([0*e,0*e,.25*e*e],-1); HL.pon(P[m],(.05+.20*e)[m],(np.exp(-e*1.5)*np.clip((1.3-e)/.4,0,1))[m]*3.2e-4,f)
    Q=CO+CV*t; Q[:,0]=-14+(Q[:,0]+14)%32; Q[:,1]=-16+(Q[:,1]+16)%32; Q[:,2]%=10; q=(np.linalg.norm(Q-np.array(cam.location),axis=1)>1.8)&~((np.abs(Q[:,1])<1.5)&(Q[:,0]<5.2)&(Q[:,0]>-4.4)&(Q[:,2]<3.3)); G2.pon(Q[q],CR[q],CV[q])
def mira(c,m): return (V(m)-V(c)).normalized().to_track_quat('-Z','Y').to_euler()
S1=lambda t,n=1,p=0: math.sin(n*W_*t+p)
CAMS={('turbo','H'):(21,3.2,lambda t:((14.6-.5*t/5,8.6-.5*t/5,2.15+.25*t/5),(1.2,-4.6,4.35),(4.8,0,1.2))),('turbo','V'):(20,3.2,lambda t:((11.3-.5*t/5,4.5-.4*t/5,1.9+.25*t/5),(3.3,-1.75,3.2),(4.8,0,1.2))),
 ('cabezal','H'):(33,2.2,lambda t:((8.35+.12*S1(t),2.75+.2*S1(t,1,1.2),1.75+.08*S1(t,1,2)),(4.45,-.05,1.02),(4.9,.4,.8))),('cabezal','V'):(27,2.2,lambda t:((8.6+.12*S1(t),2.5+.2*S1(t,1,1.2),1.9+.08*S1(t,1,2)),(4.4,-.05,1.35),(4.9,.4,.8)))}
lens,fst,CAM=CAMS[PL,FMT]; cam=render(a('--pct','100'),a('--samples','48'),*((1920,1080) if FMT=='H' else (1080,1920)),0,lens,fst)
for s in(-1,1): foco((2.86,s*.42,3.44),(9,s*1.2,0),900,55,(1,.93,.82),.05,.5,cuerpo); foco((3.64,s*1.02,.84),(12,s*1.4,.2),200,50,(1,.94,.84),.05,.5,cuerpo)
ROT=[]
for s in(-1,1): l=bpy.data.lights.new('am','POINT'); l.color=(1,.36,.03); l.shadow_soft_size=.08; o=enlaza(bpy.data.objects.new('am',l),cuerpo); o.location=(2.72,s*.86,3.78); ROT.append((l,s))
BL=((.75,-.25/FPS),(1,0),(1.25,.25/FPS)); fr3=[q for q,_ in BL]
def pon(f):
    t=f/FPS; terreno(t); sc.cycles.seed=f; L_=[SU.o,paso,cam,TAM,IMP]+ruedas
    for o in L_: o.animation_data_clear()
    b=.005*S1(t,31)+.003*S1(t,47,1); cuerpo.location=(0,0,b); HD.location=(0,0,.6*b); clave(paso,'location',fr3,[(-VEL*(t+d),0,0) for _,d in BL]); clave(SU.o,'location',fr3,[(-VEL*(t+d),0,0) for _,d in BL])
    clave(TAM,'rotation_euler',fr3,[(0,-2*math.pi*-TV*(t+d)/TT,0) for _,d in BL]); clave(IMP,'rotation_euler',fr3,[(2*math.pi*(11 if not CAB else 8)*(t+d)/TT,0,0) for _,d in BL])
    for o in ruedas: clave(o,'rotation_euler',fr3,[(0,VEL*(t+d)/R,0) for _,d in BL])
    for q,d in BL: c,m,_=CAM(t+d); cam.location=c; cam.rotation_euler=mira(c,m); cam.keyframe_insert('location',frame=q); cam.keyframe_insert('rotation_euler',frame=q)
    for o in L_: lineal(o)
    c,m,fo_=CAM(t); cam.location=c; d=(V(m)-V(c)).normalized(); cam.data.dof.focus_distance=(V(fo_)-V(c)).dot(d)
    for l,s in ROT: l.energy=40+330*max(0,S1(t,8,s*1.2))**4
    mm['ambar'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=9+26*max(0,S1(t,8))**4
    particulas(t,f); sc.frame_set(1); bpy.context.view_layer.update()
