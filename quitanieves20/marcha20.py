# Camión con hoja en marcha: planos camion, hoja y arriba.
from entorno20 import *
mm=materiales('#F2650C'); cam_=vacio('camion'); cuerpo,ruedas,rot=camion(mm,cam_); H_=hoja(mm,cam_)
cielo({'camion':150,'hoja':150,'arriba':150}[PL],.9 if PL!='arriba' else .8)
# ---- terreno que pasa: la malla vive en coordenadas del mundo (x+VEL*t) y el objeto retrocede
TA=math.tan(ANG); MED=LH/2*math.cos(ANG)
ms=mat_nieve('nieve'); ma_=M('asf'); p=ma_.co(); c1=ma_.img('asphalt_02_diff.jpg',p,4.,True); c2=ma_.img('asphalt_snow_diff.jpg',p,2.,True); res=ma_.attr('resto'); d1=ma_.img('asphalt_02_disp.jpg',p,4.); d2=ma_.img('asphalt_snow_disp.jpg',p,2.)
k=ma_.rampa(ma_.ma('ADD',res,ma_.ma('MULTIPLY',ma_.ma('SUBTRACT',d2,.5),.9)),.42,.62); lin=ma_.attr('linea'); base=ma_.mix(.45,c1,(.05,.052,.058,1)); base=ma_.mix(ma_.ma('MULTIPLY',lin,.75),base,(.75,.76,.78,1)); base=ma_.mix(ma_.ma('MULTIPLY',res,.45),base,c2); ma_.col(ma_.mix(k,base,(.84,.88,.94,1))); hum=ma_.rampa(ma_.attr('hum'),.35,.6); ma_.rug(ma_.mix(k,ma_.mix(hum,(.62,)*3+(1,),(.16,)*3+(1,)),(.8,)*3+(1,)))
ma_.nor(ma_.bump(k,.8,.012,ma_.bump(d1,.45,.006,ma_.nmap(ma_.img('asphalt_02_nor_gl.jpg',p,4.),.8))))
fino=np.arange(-9,11.01,.05); gx=np.r_[np.arange(-46,-9,.35),fino,np.arange(11.2,60,.35)]; fy=np.arange(-6.,3.01,.05); gy=np.r_[np.arange(-40,-12,.8),np.arange(-12,-6,.2),fy,np.arange(3.2,12,.2),np.arange(12,50,.8)]
if PL=='hoja': gx=np.r_[np.arange(-30,-1,.35),np.arange(-1,2.5,.06),np.arange(2.5,8.5,.028),np.arange(8.6,12,.08),np.arange(12.2,60,.35)]; gy=np.r_[np.arange(-40,-12,.8),np.arange(-12,-4,.2),np.arange(-4,2.6,.032),np.arange(2.7,6,.1),np.arange(6,50,.6)]
SU=Rejilla('nieve',gx,gy,ms.m); AS=Rejilla('asfalto',gx,np.arange(-4.6,6.6,.06),ma_.m)
TR=tesela(800,1600,DX,3.,21,1.6); TRF=tesela(800,1600,DX,.22,22,1.2); TG=tesela(800,1600,DX,.45,23,1.1)
def xh(y): return XH+y*TA           # borde de la hoja en esa y
def terreno(t):
    X,Y=SU.x,SU.y; wx=X+VEL*t; n1,n2,n3=(muestrea(q,wx,Y+40,DX) for q in(TR,TRF,TG))
    z=.26+.022*n1+.009*n2+.010*n3
    z+=np.clip(-Y-3.6,0,2.2)*.42*(1+.12*n1)+np.clip(-Y-7,0,60)*.10+np.clip((-Y-7)*.03,0,.16)*n1                    # talud derecho
    z+=np.clip(Y-7.0,0,1.6)*.38*(1+.12*n1)+np.clip(Y-9,0,60)*.06+np.clip((Y-9)*.02,0,.14)*n1                      # lado izquierdo
    z-=.05*np.exp(-((Y-2.7)/.24)**2)+.05*np.exp(-((Y-4.4)/.24)**2)                                # rodadas viejas del otro carril
    dx=X-xh(Y); lado=np.minimum(MED-Y+.02*n2,Y+MED+.02*n2)                                        # >0 dentro del ancho de la hoja
    limpio=suave(-dx/.10+.5)*suave(lado/.07+.5)
    ola=np.exp(-np.clip(dx-.05,0,9)/.42)*(dx>-.1)*suave(lado/.3+.7)*suave((Y+MED)/-1.2+1.4)
    z+=ola*(.10+.16*suave((MED-Y)/(2*MED)))*(1+.5*n3)
    # caballón: lo que va soltando la hoja en el arcén
    xc=xh(-MED); cab=suave((xc+.3-X)/1.5); perfil_=np.exp(-((Y+MED+.62)/.42)**2)*.42+np.exp(-((Y+MED+1.3)/.6)**2)*.20
    z+=cab*perfil_*(1+.22*n3+.10*n1+.10*n2)*(1-limpio)
    zz=np.where(limpio>.5,-.05,z); bor=np.abs(limpio-.5)<.49; zz=np.where(bor,z*(1-limpio)-.05*limpio,zz); SU.pon(wx,zz); SU.o.location=(-VEL*t,0,0)
    X,Y=AS.x,AS.y; wx=X+VEL*t; a1,a2=muestrea(TRF,wx*1.,Y+17,DX),muestrea(TR,wx,Y*2.+11,DX); rest=.30+.10*a1+.10*a2+.30*np.exp(-((Y-MED)/.16)**2)+.35*np.exp(-((Y+MED)/.2)**2)
    for yy in(-1.05,1.05): rest-=.13*np.exp(-((Y-yy)/.2)**2)*(X<2.2)
    ln=((np.abs(Y-1.62)<.06)&(np.mod(wx,8.)<3.5))|(np.abs(Y+1.72)<.06); AS.pon(wx,0*X,resto=np.clip(rest,0,1),linea=ln.astype(float)*(.75+.2*a1),hum=np.clip(.5+.22*a2,0,1)); AS.o.location=(-VEL*t,0,0)
# ---- abetos, postes de nieve y quitamiedos que pasan
paso=vacio('paso'); AB=abetos(); r_=np.random.default_rng(5); PAS=[]
for i in range(26):
    lad=1 if i%2 else -1; y=(r_.uniform(9.5,26) if lad>0 else -r_.uniform(9.,26)); x=r_.uniform(0,LX); s=r_.uniform(.8,1.5); me=AB[i%3]; rz=r_.uniform(0,6)
    for k in range(-2,3):
        o=enlaza(bpy.data.objects.new('ab',me),paso); o.location=(x+k*LX,y,-.1+abs(y)*.06); o.scale=(s,)*3; o.rotation_euler=(math.pi/2 if me.vertices and False else 0,0,rz); PAS.append(o)
for k in range(-6,9):
    for y in(-3.35,6.7):
        x=k*20/2+3; b=.25
        for j in range(5): cil('poste',(x,y,b+j*.42),(x,y,b+(j+1)*.42),.032,mm['rojo'] if j%2 else mm['amar'],paso,12)
# ---- chorro de nieve
c3=mat_nieve('suelta',suelta=True,obj=False).m; G1=Puntos('grano',c3); G2=Puntos('copos',c3); HM=Humo('polvo',(-13,-11,-.1),(20,16,6.2),.10,mat_humo('polvo',float(a('--dens','1.')))); HM2=None
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1); tm=bpy.context.object; TER=[]
for i in range(6):
    me=tm.data.copy(); q=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',q); q=q.reshape(-1,3); rr=np.random.default_rng(50+i); f_=sum(np.sin(q@rr.normal(0,2.6,3)+rr.uniform(0,6))*.13 for _ in range(6)); q*=(1+f_)[:,None]*rr.uniform(.7,1.15,3); me.vertices.foreach_set('co',q.ravel()); me.materials.clear(); me.materials.append(c3); me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool)); TER.append(me)
bpy.data.objects.remove(tm)
AIRE=np.array([-VEL,0,0]); G9=9.8
def mira(c,m,arriba=None):
    d=(V(m)-V(c)).normalized()
    if arriba is None: return d.to_track_quat('-Z','Y').to_euler()
    x=d.cross(V(arriba)).normalized(); y=x.cross(d); return Matrix((x,y,-d)).transposed().to_euler()
UP=None
class Chorro:
    """Trayectoria: la nieve sube por la curva, se enrolla mientras resbala hacia la derecha y sale despedida."""
    def __init__(s,n,sem,vida,kd,disp,fz=1.):
        r=np.random.default_rng(sem); s.n=n; s.r=r; s.fase=r.uniform(0,TT,n); s.s0=LH/2-LH*r.uniform(0,1,n)**.85; s.s0=-LH/2+LH*r.uniform(0,1,n); s.us=r.normal(4.6,.45,n); s.om=r.uniform(8,13,n); s.rr=r.uniform(.45,1.05,n); s.th=r.uniform(-.5,.4,n); s.kd=r.uniform(*kd,n); s.vida=vida; s.V=np.stack([r.normal(0,disp*.9,n),r.normal(0,disp,n),r.normal(0,disp*.8,n)],-1); s.pul=1+.28*np.sin(2*W_*s.fase+1)+.2*np.sin(5*W_*s.fase)+.14*np.sin(11*W_*s.fase+2); s.fug=r.uniform(0,1,n)
        s.ts=(LH/2+.02-s.s0)/s.us; s.p1,s.v1=s.rollo(s.ts)
        lan=fz*s.pul*r.uniform(.45,1.2,n); s.v1=s.v1*.35+EH*(6.0*lan)[:,None]+np.array([0,0,1.])*(3.9*lan)[:,None]+NH*(2.4*lan)[:,None]+s.V
    def rollo(s,e):
        R_=s.rr*(.20+.24*np.clip((s.s0+s.us*np.clip(e,0,9)+LH/2)/LH,0,1.05)); q=s.th-1.35-s.om*e; pos=s.s0+s.us*e; al=alto(pos); cu,cz=.16+.10*R_,.46*al+.12*(R_-.2); u=cu+R_*np.cos(-q+math.pi)*1.0; z=cz+R_*np.sin(-q+math.pi)*1.12
        z=np.maximum(z,.03); P=en_hoja(pos,u,z); return P,EH*s.us[:,None]+NH*((R_*s.om*np.sin(-q+math.pi))*-1)[:,None]+np.array([0,0,1.])*(R_*s.om*np.cos(-q+math.pi))[:,None]
    def en(s,t):
        e=(t-s.fase)%TT; P,Ve=s.rollo(np.minimum(e,s.ts)); f=e-s.ts; m=f>0; k=s.kd; kk=(1-np.exp(-k*np.maximum(f,0)))/k; vt=AIRE+np.stack([0*k,0*k,-G9/k],-1); P=np.where(m[:,None],s.p1+vt*np.maximum(f,0)[:,None]+(s.v1-vt)*kk[:,None],P); Ve=np.where(m[:,None],vt+(s.v1-vt)*np.exp(-k*np.maximum(f,0))[:,None],Ve); return P,Ve,e,f
NG=int(a('--granos','160000')); C1=Chorro(NG,1,1.6,(1.2,6),.9); C2=Chorro(1500,2,1.5,(.25,.9),.7); C3=Chorro(30000,3,2.6,(1.6,5.),1.3,1.5)
C1r=np.random.default_rng(8).lognormal(math.log(.0062),.5,NG).clip(.002,.022); C2r=np.random.default_rng(9).lognormal(math.log(.026),.45,1500).clip(.01,.085)
OBT=[]
for i in range(1500): o=enlaza(bpy.data.objects.new('ter',TER[i%6])); o.rotation_mode='QUATERNION'; o.hide_render=True; OBT.append(o)
EJ=np.random.default_rng(10).normal(0,1,(1500,3)); EW=np.round(np.random.default_rng(12).uniform(2,9,1500))*W_
def suelo_z(P): return np.where(P[:,1]<-3.6,.26+(-P[:,1]-3.6)*.42,.24)+.35*np.exp(-((P[:,1]+MED+.7)/.5)**2)*(P[:,0]<3.5)
# polvo de las ruedas y nevada
r_=np.random.default_rng(14); NR=5000; Rf=r_.uniform(0,TT,NR); Rx=r_.choice([-3.1,-1.75,2.15],NR,p=[.5,.35,.15]); Ry=r_.choice([-1,1],NR)*r_.uniform(.65,1.3,NR); Rv=np.stack([r_.uniform(-3.2,-.8,NR),r_.normal(0,.8,NR),r_.uniform(.4,1.9,NR)],-1)
NC=9000; CO=np.stack([r_.uniform(-16,24,NC),r_.uniform(-14,14,NC),r_.uniform(0,9,NC)],-1); CR=r_.uniform(.0035,.009,NC); CV=np.stack([-VEL+0*CR,np.round(r_.uniform(-1,1,NC))*0,-9/TT*np.round(r_.uniform(.5,1.49,NC))],-1); CF=r_.uniform(0,6.28,(NC,2))
def particulas(t,f):
    P,Ve,e,fl=C1.en(t); m=(e<C1.ts+C1.vida)&((fl<0)|(P[:,2]>suelo_z(P)))&(e>.02); G1.pon(P[m],C1r[m]*np.clip(1-(fl[m]-1.)/.6,.1,1),Ve[m]/FPS if VELF else Ve[m])
    P,Ve,e,fl=C2.en(t); m=(e<C2.ts+C2.vida)&((fl<0)|(P[:,2]>suelo_z(P)))&(e>.02)
    for i,o in enumerate(OBT):
        o.hide_render=not m[i]
        if m[i]:
            r0=C2r[i]; o.scale=(r0,)*3
            for fr,dt in BL: o.location=P[i]+Ve[i]*dt; o.keyframe_insert('location',frame=fr)
            o.rotation_quaternion=Quaternion(V(EJ[i]).normalized(),EW[i]*t+i)
            lineal(o)
        elif o.animation_data: o.animation_data_clear()
    P,Ve,e,fl=C3.en(t); m=(e<C3.ts+C3.vida)&(e>.03); fl=np.maximum(fl,0); sg=np.where(e<C3.ts,.07,.13+.42*fl); w=np.where(e<C3.ts,.10,1.)*np.exp(-fl*1.15)*np.clip((C3.vida-fl)/.5,0,1)*C3.pul; P=P.copy(); P[:,2]=np.maximum(P[:,2],suelo_z(P)*.8+sg*.3)
    er=(t-Rf)%TT; kr=4.; PR=np.stack([Rx-.45,Ry,.25+0*Rx],-1)+AIRE*er[:,None]+(Rv-AIRE)*((1-np.exp(-kr*er))/kr)[:,None]; mr=er<1.5; wr=.22*np.exp(-er*1.3)*np.clip((1.5-er)/.4,0,1); sr=.10+.38*er
    HM.pon(np.r_[P[m],PR[mr]],np.r_[sg[m],sr[mr]],np.r_[w[m],wr[mr]]*5e-3,f)
    Q=CO+CV*t; Q[:,1]+=.25*np.sin(W_*2*t+CF[:,0]); Q[:,0]=-16+(Q[:,0]+16)%40; Q[:,2]=Q[:,2]%9; d=np.linalg.norm(Q-np.array(cam.location),axis=1); q=(d>1.6)&~((np.abs(Q[:,1])<1.3)&(Q[:,0]<3.6)&(Q[:,0]>-4.4)&(Q[:,2]<3.3)); G2.pon(Q[q],CR[q],np.broadcast_to(CV[q],(q.sum(),3))/(FPS if VELF else 1))
VELF=False
# ---- cámara
S1=lambda t,n=1,p=0: math.sin(n*W_*t+p)
CAMS={('camion','H'):(31,2.4,lambda t:((11.3+.25*S1(t),4.3+.5*S1(t,1,1.2),1.35+.12*S1(t,1,2)),(3.0,-.75,1.45),(5.0,0,1.0))),
 ('camion','V'):(30,2.4,lambda t:((10.6+.25*S1(t),3.0+.45*S1(t,1,1.2),1.55+.12*S1(t,1,2)),(3.4,-.45,1.45),(5.0,0,1.0))),
 ('hoja','H'):(34,1.6,lambda t:((8.0+.12*S1(t),1.75+.16*S1(t,1,1.2),1.02+.06*S1(t,1,2)),(4.9,-.45,.62),(5.3,.6,.6))),
 ('hoja','V'):(28,1.6,lambda t:((8.4+.12*S1(t),1.75+.16*S1(t,1,1.2),1.15+.06*S1(t,1,2)),(4.9,-.3,.85),(5.3,.6,.6))),
 ('arriba','H'):(27,4.,lambda t:((16.5+.4*S1(t),2.6+.6*S1(t,1,1.),11.2+.25*S1(t,1,2)),(1.2,-1.1,0),(4,0,.5))),
 ('arriba','V'):(29,4.,lambda t:((13.6+.4*S1(t),1.4+.6*S1(t,1,1.),11.6+.25*S1(t,1,2)),(1.3,-.9,0),(4,0,.5)))}
lens,fst,CAM=CAMS[PL,FMT]; cam=render(a('--pct','100'),a('--samples','48'),*((1920,1080) if FMT=='H' else (1080,1920)),0,lens,fst)
for s in(-1,1): foco((2.86,s*.42,3.44),(9,s*1.2,0),900,55,(1,.93,.82),.05,.5,cuerpo); foco((3.64,s*1.02,.84),(12,s*1.4,.2),260,50,(1,.94,.84),.05,.5,cuerpo)
ROT=[]
for s in(-1,1): l=bpy.data.lights.new('am','POINT'); l.color=(1,.36,.03); l.shadow_soft_size=.08; o=enlaza(bpy.data.objects.new('am',l),cuerpo); o.location=(2.72,s*.86,3.78); ROT.append((l,s))
BL=((.75,-.25/FPS),(1,0),(1.25,.25/FPS))
def pon(f):
    t=f/FPS; terreno(t); sc.cycles.seed=f
    for o in [SU.o,AS.o,paso,cam]+ruedas: o.animation_data_clear()
    b=.006*S1(t,9)+.004*S1(t,14,1); cuerpo.location=(0,0,b); cuerpo.rotation_euler=(.0035*S1(t,7),.002*S1(t,11,2),0); H_.location=(0,0,.5*b+.004*S1(t,23)); 
    clave(paso,'location',[q for q,_ in BL],[(-VEL*(t+d),0,0) for _,d in BL])
    for o in(SU.o,AS.o): clave(o,'location',[q for q,_ in BL],[(-VEL*(t+d),0,0) for _,d in BL])
    for o in ruedas: clave(o,'rotation_euler',[q for q,_ in BL],[(0,2*math.pi*12.2*(t+d)/TT,0) for _,d in BL])
    for q,d in BL: c,m,_=CAM(t+d); cam.location=c; cam.rotation_euler=mira(c,m,UP); cam.keyframe_insert('location',frame=q); cam.keyframe_insert('rotation_euler',frame=q)
    for o in [SU.o,AS.o,paso,cam]+ruedas: lineal(o)
    c,m,fo=CAM(t); cam.location=c; d=(V(m)-V(c)).normalized(); cam.data.dof.focus_distance=(V(fo)-V(c)).dot(d)
    for l,s in ROT: l.energy=40+330*max(0,S1(t,8,s*1.2))**4
    mm['ambar'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=9+26*max(0,S1(t,8))**4
    particulas(t,f); sc.frame_set(1); bpy.context.view_layer.update()
