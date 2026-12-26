# Animación del personaje y del motor en función del tiempo (segundos). Todo es función continua de t.
import numpy as np, math, json, re, soundfile as sf
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation as Rot, Slerp
import personaje as PJ
A=np.array
VOZ=json.load(open('build/voz.json')); DUR=VOZ['dur']
def ease(x): x=min(1,max(0,x)); return x*x*x*(x*(6*x-15)+10)
def rampa(t,a,b): return ease((t-a)/(b-a))
def pulso(t,a,b,c,d): return rampa(t,a,b)*(1-rampa(t,c,d))
def claves(K):
    """claves con paradas: ease entre valores consecutivos (t, valor)."""
    T=[k[0] for k in K]; V=[A(k[1],float) for k in K]
    def f(t):
        if t<=T[0]: return V[0]
        for i in range(len(T)-1):
            if t<T[i+1]: return V[i]+(V[i+1]-V[i])*ease((t-T[i])/(T[i+1]-T[i]))
        return V[-1]
    return f
rx=lambda a: Rot.from_euler('x',a,degrees=True).as_matrix(); ry=lambda a: Rot.from_euler('y',a,degrees=True).as_matrix(); rz=lambda a: Rot.from_euler('z',a,degrees=True).as_matrix()
def slerp(R0,R1,u):
    if u<=0: return R0
    if u>=1: return R1
    return R0@Rot.from_rotvec(Rot.from_matrix(R0.T@R1).as_rotvec()*u).as_matrix()
nor=lambda v: v/max(1e-9,np.linalg.norm(v))
# --------------------------------------------- motor: ángulo del cigüeñal (0 = explosión del cilindro 2)
_T=[-1,0,1.5,3.5,5.2,6.2,6.9,9.2,9.6,11.2,11.9,12.9,13.7,15.6,16.4,17.3,18.4,19.4,20.4,23.5]
_H=[-900,-720,-450,-150,-45,-10,-3,9,17,34,70,160,200,330,390,540,860,1290,1800,3500]
theta=PchipInterpolator(_T,_H)
def fuego(t):
    th=float(theta(t)); F=[]
    for i,o in enumerate([180,0,360,540]):
        ph=(th-o)%720
        if i==1 and t<11.35:
            r=.012+.05*rampa(t,6.3,9.2)+.30*rampa(t,9.35,9.62); a=rampa(t,6.25,6.5)*(1-.55*rampa(t,10.2,11.35)); F.append((a,r))
        elif t<3.4 and i==1: F.append((0,0.))
        else:
            a=1-min(1,max(0,(ph-60)/90)) if ph<150 else 0; F.append((a,.02+.3*min(1,ph/18)))
    return F
def chispa(t):
    c=0
    for a,b in ((6.15,6.55),(4.95,5.1)): 
        if a<t<b: c=max(c,.6+.4*math.sin(t*91))
    return c
gotas=lambda t: pulso(t,6.9,7.3,9.3,9.5)
brillo=lambda t: dict(bujia=pulso(t,4.55,4.85,6.9,7.3)*(.8+.2*math.sin(t*9)),piston=pulso(t,11.75,12.05,13.2,13.5),biela=pulso(t,13.6,13.85,15.8,16.1),cig=pulso(t,16.45,16.75,18.6,19.0))
# --------------------------------------------- recorrido del cuerpo
_px=claves([(0.7,.34),(3.0,-.56),(9.95,-.56),(11.35,.24),(13.2,.24),(13.9,.27),(15.75,.27),(16.4,.40),(18.55,.40),(19.6,.30)])
_py=claves([(0.7,-1.12),(3.0,-.62),(9.95,-.62),(10.6,-.70),(11.35,-.63),(13.2,-.63),(13.9,-.66),(18.6,-.66),(19.6,-1.02)])
_yaw=claves([(0.5,-12),(1.2,-52),(2.5,-54),(3.35,52),(9.8,52),(10.3,86),(11.0,80),(11.6,-52),(18.5,-52),(19.4,4)])
_baja=claves([(12.9,0),(13.9,.10),(15.4,.16),(16.5,.27),(18.45,.27),(19.15,0)])
_atras=claves([(12.9,0),(13.8,1),(18.45,1),(19.2,0)])
pos=lambda t: A([float(_px(t)),float(_py(t)),0.])
VENT=[(.62,3.42,'R'),(9.82,11.75,'R'),(13.0,13.9,'L'),(15.7,16.5,'R'),(18.5,19.7,'R')]
def casa(t,sg):
    y=float(_yaw(t)); b=float(_atras(t)); off=A([sg*(.092+.02*b),(-.13 if sg<0 else .16)*b,0.]); return pos(t)+rz(y)@off, y+sg*(9+6*b)
PASO=.42; SW=.36; PASOS={1:[],-1:[]}     # (t_sale,t_llega,p0,y0,p1,y1)
def planifica():
    est={sg:casa(0,sg) for sg in (1,-1)}
    for a,b,pie in VENT:
        sg=-1 if pie=='R' else 1; n=max(2,int(round((b-a)/PASO))); dt=(b-a)/n
        for k in range(n):
            t0=a+k*dt; t1=t0+dt*.90; q=min(b,t1+dt*.55) if k<n-2 else b
            d=casa(q,sg); PASOS[sg].append((t0,t1,est[sg][0],est[sg][1],d[0],d[1])); est[sg]=d; sg=-sg
planifica()
def pie(t,sg):
    """(pos en suelo, yaw, avance 0..1 del vuelo o None)"""
    r=casa(0,sg); s=None
    for t0,t1,p0,y0,p1,y1 in PASOS[sg]:
        if t>=t1: r=(p1,y1)
        elif t>=t0:
            s=(t-t0)/(t1-t0); u=.5*s*s*(3-2*s)+.5*s; u=ease(s)*.5+.5*(s*s*(3-2*s)); return p0+(p1-p0)*u,y0+(y1-y0)*u,s
    return r[0],r[1],None
# --------------------------------------------- miradas (cámara / piezas), con retardo de cabeza
CAMK=[(0.0,(.62,-4.15,1.42),(.16,-.45,1.02),46),(0.9,(.62,-4.15,1.42),(.16,-.45,1.02),46),(3.6,(.42,-4.5,1.45),(-.12,-.1,1.02),46),(4.5,(.42,-3.35,1.55),(-.36,-.2,1.18),46),(9.7,(.40,-3.15,1.55),(-.34,-.2,1.19),46),
      (11.6,(-.62,-3.35,1.40),(-.03,-.2,1.04),46),(13.1,(-.62,-3.35,1.40),(-.03,-.2,1.04),46),(14.2,(-.66,-3.2,1.15),(.05,-.2,.82),46),(15.7,(-.66,-3.2,1.15),(.05,-.2,.82),46),(16.5,(-.66,-3.3,1.05),(.13,-.2,.78),46),(18.3,(-.66,-3.3,1.05),(.13,-.2,.78),46),(19.7,(-.10,-3.75,1.38),(.12,-.75,1.06),46),(23.5,(-.10,-3.75,1.38),(.12,-.75,1.06),46)]
_cp=claves([(k[0],k[1]) for k in CAMK]); _cm=claves([(k[0],k[2]) for k in CAMK])
camara=lambda t:(_cp(t),_cm(t),46)
def zp(t):
    a=math.radians(float(theta(t))); return .58+.14*math.cos(a)+math.sqrt(.44**2-(.14*math.sin(a))**2)
P_BUJ=A([-.22,-.012,1.335])+A([0,-.5,.866])*.185
def P_PIS(t): return A([-.17,-.170,zp(t)-.005])
def P_BIE(t):
    a=math.radians(float(theta(t))); u=.12+.80*rampa(t,14.05,15.7); p0=A([-.22,0,zp(t)]); p1=A([-.22,-.14*math.sin(a),.58+.14*math.cos(a)]); p=p0+(p1-p0)*u; y=min(p[1]-.062,-.165 if p[2]>.80 else -.10)
    return A([p[0]+.028,y-.012,p[2]])
def P_CIG(t):
    k=rampa(t,17.15,17.5)*(1-rampa(t,18.4,18.8)); w=(t-17.15)*2*math.pi*1.25; return A([.0,-.066-.17*k,.585])+k*.085*A([math.cos(w)*.95,0,math.sin(w)])-A([0,0,0])
def objetivo(n,t): return {'cam':_cp(t),'buj':P_BUJ,'cam2':A([-.22,-.15,1.29]),'pis':P_PIS(t),'bie':P_BIE(t),'cig':P_CIG(t),'mot':A([-.1,0,1.15]),'der':A([.8,-1.6,1.3])}[n]
MIRA=[(-1,'cam'),(1.55,'mot'),(2.35,'cam'),(4.0,'buj'),(5.05,'cam'),(5.95,'buj'),(7.05,'cam'),(8.75,'cam2'),(10.05,'der'),(10.6,'cam'),(11.35,'pis'),(12.55,'cam'),(13.35,'bie'),(14.55,'cam'),(15.2,'bie'),(16.1,'cig'),(17.35,'cam'),(23,'cam')]
def base_torso(t):
    y=float(_yaw(t)); b=float(_baja(t)); pL,_,sL=pie(t,1); pR,_,sR=pie(t,-1); fw=rz(y)@A([0,-1,0]); lf=rz(y)@A([1,0,0])
    sw=float(np.clip((pL-pR)@fw/.42,-1,1))*(1-float(_atras(t)))
    vL=math.sin(math.pi*sL) if sL is not None else 0; vR=math.sin(math.pi*sR) if sR is not None else 0
    resp=math.sin(t*1.9)
    p=pos(t)+lf*(.020*(vR-vL)+.010*math.sin(t*.9))+A([0,0,.700+.013*(vL+vR)-b])+fw*(-.05*float(_atras(t)))
    mov=min(1,vL+vR)
    pic=float(_inc(t)); tw=float(_gir(t)); ro=float(_lad(t))
    Rp=rz(y-7*sw)@ry(2.5*(vR-vL)*-1)@rx(pic*.35)
    Rc=rz(y+tw+7*sw)@ry(ro+1.8*(vR-vL))@rx(pic+.8*resp+4.5*mov)
    return p,Rp,Rc,sw,resp
# rx positivo inclina hacia delante (la cara mira a -Y): se comprueba en la revisión
_inc=claves([(0,1),(4.0,2),(4.6,-3),(9.2,-1),(9.55,-9),(10.0,2),(11.3,4),(12.9,8),(14.0,16),(15.4,20),(16.5,26),(18.4,26),(19.1,0)])
_gir=claves([(0,0),(3.4,0),(4.4,22),(9.3,16),(9.9,0),(11.2,0),(11.8,-14),(13,-14),(14,-10),(18.4,-10),(19.1,0)])
_lad=claves([(0,0),(3.6,0),(4.5,-5),(6.7,-5),(7.3,-1),(9.9,0),(12.9,0),(14,5),(18.4,5),(19.1,0)])
FS=120; _N=int((DUR+1)*FS)+2
def _precalcula():
    yh,ph=[],[]
    for i in range(_N):
        t=i/FS; n=[m for tt,m in MIRA if tt<=t][-1]; p,Rp,Rc,_,_=base_torso(t); cab=p+A([0,0,.62-0.0]); d=objetivo(n,t)-cab
        yh.append(float(np.clip(math.degrees(math.atan2(d[0],-d[1])),-74,74))); ph.append(math.degrees(math.atan2(d[2],math.hypot(d[0],d[1]))))
    def filt(x,w):   # muelle críticamente amortiguado
        o=np.empty(len(x)); v=0; q=x[0]
        for i,z in enumerate(x): a=w*w*(z-q)-2*w*v; v+=a/FS; q+=v/FS; o[i]=q
        return o
    return filt(yh,11),filt(ph,11),filt(yh,32),filt(ph,32)
YH,PH,YE,PE=None,None,None,None
def _ini():
    global YH,PH,YE,PE
    if YH is None: YH,PH,YE,PE=_precalcula()
_s=lambda X,t: float(np.interp(t*FS,np.arange(_N),X))
# --------------------------------------------- manos
CUR=dict(relax=[(14,20,12),(20,26,16),(26,30,18),(30,32,20),(10,10,8,0)],punta=[(1,3,2),(72,92,48),(78,94,50),(80,92,50),(18,42,34,46)],
         abierta=[(2,5,4),(2,4,4),(4,6,4),(8,8,6),(-8,2,2,-6)],puno=[(76,92,48),(78,94,50),(80,94,50),(80,92,50),(20,40,38,44)],suave=[(6,12,8),(12,16,10),(18,20,12),(22,24,14),(0,8,6,0)])
CUR={k:np.concatenate([A(q,float) for q in v]) for k,v in CUR.items()}
def Rmano(f,n): X=nor(A(f,float)); n=A(n,float); Z=nor(-(n-X*(n@X))); return np.stack([X,np.cross(Z,X),Z],1)
ESC=1.10; _a,_d,_l,_r=PJ.DED[0]; TIP=(_a+_d*(sum(_l)))*ESC
def tip(sg): return TIP*A([1,sg,1])
def m_reposo(sg):
    def f(t,C):
        p,Rp,Rc,sw,_=C; k=-sg*sw; hb=float(_baja(t)); w=A([sg*(.235),-.055-.13*k,.70+.02*abs(k)+.01]); S=A([0,0,1.05])
        W=p+rz(float(_yaw(t)))@(A([w[0],w[1],w[2]-.70+.045])); fd=rz(float(_yaw(t)))@A([sg*.10,-.22-.45*k-.1,-1.]); return W,Rmano(fd,rz(float(_yaw(t)))@A([-sg*1.,.25,0])),CUR['relax'],A([sg*.45,1.,-.1])
    return f
def m_gesto(sg,w,f_,n_,cur,osc=(0,0,0),fr=1.5,pole=None):
    def f(t,C):
        p,Rp,Rc,_,_=C; o=A(osc,float)*math.sin(t*fr*2*math.pi); R=Rc; W=p+Rc@(A(w,float)*A([sg,1,1])+o*A([sg,1,1])-A([0,0,.74])); return W,Rmano(R@(A(f_,float)*A([sg,1,1])),R@(A(n_,float)*A([sg,1,1]))),CUR[cur],(A(pole,float)*A([sg,1,1]) if pole is not None else A([sg*.7,.5,-.7]))
    return f
def m_senala(sg,P,dire,palma,gap=.012,toque=()):
    def f(t,C):
        q=P(t) if callable(P) else P; d=nor(A(dire,float)); g=gap
        for a in toque: g+=.045*math.exp(-((t-a)/.09)**2)
        R=Rmano(d,palma); return q-d*g-R@tip(sg),R,CUR['punta'],A([sg*.8,.3,-.75])
    return f
def m_volante(sg):
    def f(t,C):
        p,Rp,Rc,_,_=C; a=28*math.sin((t-19.9)*2*math.pi*.62)*rampa(t,19.8,20.2)*(1-rampa(t,21.7,22.2)); c=A([0,-.30,.985]); v=ry(-a)@A([sg*.135,0,0.]); R=Rc
        W=p+R@(c+v+A([0,.075,-.02])-A([0,0,.74])); up=ry(-a)@A([0,-.55,.85]); return W,Rmano(R@nor(A([-sg*.10,-1,.25])),R@(ry(-a)@A([-sg*.55,0,-.8]))),CUR['puno'],A([sg*.9,.2,-.8])
    return f
G=m_gesto; IZQ=[(-9,1,G(1,(.27,-.16,.84),(.25,-.75,.25),(-.35,-.2,.9),'suave',(.0,.0,.012),.8)),(.95,.5,m_reposo(1)),(3.55,.75,m_senala(1,P_BUJ+A([-.026,-.004,0]),(.62,.55,.42),(.45,-.1,-.9),toque=(4.98,5.22))),
   (6.95,.55,G(1,(.27,-.24,.97),(.35,-.75,.55),(-.45,-.5,.65),'abierta',(.012,0,.018),1.1)),(8.72,.5,m_senala(1,A([-.285,-.185,1.285]),(.72,.62,.10),(.2,-.1,-.95),gap=.03)),(9.42,.22,G(1,(.36,-.20,1.17),(.35,-.25,1),(-.2,-1,.1),'abierta',(.004,0,.004),6)),(9.95,.5,m_reposo(1)),
   (12.45,.4,m_reposo(1)),(13.7,.6,G(1,(.17,-.20,.80),(-.35,-.55,-.65),(-.3,.5,-.6),'relax')),(18.45,.5,m_reposo(1)),(19.45,.5,m_volante(1)),(21.95,.45,G(1,(.30,-.22,.90),(.35,-.85,.25),(-.1,-.2,1),'abierta'))]
DER=[(-9,1,G(-1,(.33,-.18,1.24),(.25,-.18,1),(-.15,-1,.12),'abierta',(.035,0,.004),1.7)),(1.0,.45,m_reposo(-1)),(1.35,.5,G(-1,(.47,-.10,1.16),(1,-.25,.35),(.15,-1,.45),'abierta',(.015,.0,.02),.9)),(2.75,.6,m_reposo(-1)),
   (5.6,.5,m_reposo(-1)),(7.05,.55,G(-1,(.24,-.25,.95),(.3,-.8,.5),(-.45,-.5,.65),'abierta',(.012,0,-.018),1.1)),(9.42,.22,G(-1,(.36,-.20,1.15),(.35,-.25,1),(-.2,-1,.1),'abierta',(.004,0,.004),6)),(9.95,.5,m_reposo(-1)),
   (11.05,.7,m_senala(-1,P_PIS,(-.72,.62,-.12),(-.3,-.1,-.9))),(13.4,.5,m_senala(-1,P_BIE,(-.66,.62,-.30),(-.4,-.2,-.9))),(16.0,.5,m_senala(-1,P_CIG,(-.38,.86,-.22),(-.5,-.2,-.85))),(18.45,.6,m_reposo(-1)),(19.45,.5,m_volante(-1)),(21.95,.45,G(-1,(.30,-.22,.90),(.35,-.85,.25),(-.1,-.2,1),'abierta'))]
def mano(t,sg,C):
    L=IZQ if sg>0 else DER; st=None
    for t0,d,f in L:
        if t<t0: break
        u=rampa(t,t0,t0+d) if st is not None else 1; n=f(t,C)
        if u>=1: st=n; continue
        arco=math.sin(math.pi*u)*min(.09,.35*np.linalg.norm(n[0]-st[0])); y=rz(float(_yaw(t)))
        st=(st[0]+(n[0]-st[0])*u+y@A([sg*.5,-.8,0])*arco,slerp(st[1],n[1],u),st[2]+(n[2]-st[2])*u,st[3]+(n[3]-st[3])*u)
    return st
# --------------------------------------------- cara: boca según letras + volumen de la voz
_x,_sr=sf.read('build/voz.wav'); _w=int(.030*_sr); _env=np.sqrt(np.convolve(_x**2,np.ones(_w)/_w,'same')); _env=_env/np.percentile(_env[_env>.01],92)
VIS=dict(a=(1.,.62),e=(.62,.80),i=(.34,.95),o=(.80,.28),u=(.42,.12),m=(0,.5),b=(0,.5),p=(0,.5),f=(.15,.5),v=(.12,.5),l=(.42,.6),r=(.36,.55),s=(.24,.72),z=(.28,.6),c=(.3,.6),t=(.28,.6),d=(.34,.6),n=(.28,.6),j=(.4,.5),g=(.38,.5),q=(.3,.4),y=(.3,.7),x=(.3,.6),h=None)
def _boca():
    N=int((DUR+1)*FS); O=np.zeros(N); W=np.full(N,.55)
    import unicodedata
    for p in VOZ['planos']:
        s=unicodedata.normalize('NFD',p['t'].lower()); s=re.sub(r'[^a-z ,.]','',s); L=[(c,1.35 if c in 'aeiou' else (.8 if c in ' ,.' else .85)) for c in s if c!='h']; tot=sum(w for _,w in L); t=p['a']
        for c,w in L:
            d=(p['b']-p['a'])*w/tot
            if c in VIS and VIS[c]: i0,i1=int(t*FS),int((t+d)*FS)+1; O[i0:i1]=VIS[c][0]; W[i0:i1]=VIS[c][1]
            t+=d
    k=np.hanning(int(.085*FS)|1); k/=k.sum(); O=np.convolve(O,k,'same'); W=np.convolve(W,np.convolve(k,k),'same'); e=np.interp(np.arange(N)/FS,np.arange(len(_env))/_sr,_env); return O*np.clip(e*1.15,0,1.1),W
BO,BW=_boca()
PARP=[.55,2.45,4.02,5.95,8.05,8.78,10.55,12.5,13.4,15.15,16.05,17.4,19.05,20.6,22.1]
def cara(t):
    i=np.arange(len(BO)); o=float(np.interp(t*FS,i,BO)); w=float(np.interp(t*FS,i,BW)); bl=max([math.exp(-((t-p)/.045)**2) for p in PARP]+[0])
    ce=pulso(t,.1,.4,1.2,1.7)*.7+pulso(t,4.6,4.8,5.4,5.8)*.8+pulso(t,9.3,9.45,9.95,10.3)*1.4+pulso(t,12.1,12.3,12.9,13.2)*.6+pulso(t,16.6,16.8,17.6,18.)*.7+pulso(t,19.0,19.3,21.2,21.7)*.9
    so=.45+.45*pulso(t,19.2,19.6,24,25)+.35*(1-rampa(t,1.,1.8))+.2*pulso(t,9.9,10.2,11,11.3)
    if 9.42<t<10.: o=max(o,.55*pulso(t,9.42,9.52,9.7,9.98))
    return dict(abre=min(1.15,o*1.35),ancho=w,parp=bl,ceja=ce,sonrie=so,ojos=1+.28*pulso(t,9.36,9.46,9.8,10.1))
def ik(S,W,l1,l2,pole):
    d=W-S; D=np.linalg.norm(d); m=(l1+l2)*.997
    if D>m: W=S+d/D*m; D=m
    D=max(D,abs(l1-l2)+.02); x=nor(W-S); a=(l1*l1-l2*l2+D*D)/(2*D); h=math.sqrt(max(0,l1*l1-a*a)); q=nor(pole-x*(pole@x)); return S+x*a+q*h,W
def pose(t):
    _ini(); C=base_torso(t); p,Rp,Rc,sw,resp=C; y=float(_yaw(t)); P=dict(t=t,pel=p,Rp=Rp,Rc=Rc)
    # columna
    cen=A([0,0,.74]); n=PJ.NS; q=p+Rp@A([0,0,.04]); Rs=[slerp(Rp,Rc,k/(n-1)) for k in range(n)]; ps=[q]
    for k in range(1,n): ps.append(ps[-1]+(Rs[k-1]+Rs[k])@A([0,0,.18/(n-1)]))
    P['col']=(np.stack(ps),np.stack(Rs)); top=ps[-1]; pecho=lambda r: top+Rc@(A(r,float)-A([0,0,1.10])); P['pecho']=pecho
    C=(top-Rc@A([0,0,.36]),Rp,Rc,sw,resp)
    P['br']={}
    for sg in (1,-1):
        W,R,cu,pole=mano(t,sg,C); S0=pecho(PJ.SH*A([sg,1,1])); up=np.clip((W[2]-S0[2]+.25)/.6,0,1); dl=W-S0; al=np.clip((np.linalg.norm(dl)-.33)/.14,0,1)
        S=S0+Rc@A([sg*-.012,0,.050])*up+nor(dl)*.030*al; E,W=ik(S,W,PJ.L1,PJ.L2,rz(y)@A(pole,float)); P['br'][sg]=(S,E,W,R,cu)
    P['pi']={}
    for sg in (1,-1):
        f,fy,s=pie(t,sg); H=p+Rp@A([sg*PJ.HX,0,.0]); Ry=rz(fy); Lm=(PJ.LEG1+PJ.LEG2)*.992; bola=A([0,-.125,-.079])
        def tob(al,lz): R=Ry@rx(al); return f+A([0,0,PJ.ANK+lz])+Ry@bola-R@bola, R     # al>0 = talón arriba
        def alca(lz,mx=70):
            for al in np.arange(0,mx,1.):
                a,R=tob(al,lz)
                if np.linalg.norm(a-H)<=Lm: return al
            return mx
        if s is None: al=alca(0.); lz=0.
        else:
            lz=.062*math.sin(math.pi*min(1,s*1.05))**1.2; al=34*math.exp(-((s-.10)/.22)**2)-14*math.exp(-((s-.86)/.13)**2)*(1-rampa(s,.93,1.)); al*=min(1,np.linalg.norm(PASOS_len(t,sg))/.25); al=max(al,alca(lz)) if s<.5 else al
        if float(_atras(t))>.3 and sg>0 and s is None: al=max(al,(float(_atras(t))-.3)/.7*float(_baja(t))/.27*42)
        a,R=tob(al,lz); K,a2=ik(H,a,PJ.LEG1,PJ.LEG2,Ry@A([0,-1,.05])); P['pi'][sg]=(H,K,a2,R,Ry,max(0,al) if (s is None or s<.35) else max(0,al)*max(0,1-(s-.35)*4))
    # cabeza
    dy=np.clip((_s(YH,t)-y-math.degrees(0)+180)%360-180,-88,88)*.86; dp=np.clip(_s(PH,t),-45,40)*.8; amp=float(np.interp(t*FS,np.arange(len(BO)),BO))
    Rh=rz(y+dy+1.5*math.sin(t*1.3))@ry(3.0*math.sin(t*.83+1)-dy*.05)@rx(-dp+2.0*math.sin(t*5.1)*min(1,amp*2)+1.2*math.sin(t*2.3)); P['Rh']=Rh; P['cuello']=pecho(PJ.NECK)
    P['cara']=cara(t); cab=P['cuello']+Rh@(A([0,-.09,1.365])-PJ.NECK); n=[m for tt,m in MIRA if tt<=t][-1]
    e=rz(_s(YE,t))@rx(-_s(PE,t))@A([0,-1,0]); l=Rh.T@e; P['ojo']=(float(np.clip(math.degrees(math.atan2(l[0],-l[1])),-32,32)),float(np.clip(math.degrees(math.atan2(l[2],math.hypot(l[0],l[1]))),-24,20)))
    return P
def PASOS_len(t,sg):
    for t0,t1,p0,y0,p1,y1 in PASOS[sg]:
        if t0<=t<t1: return p1-p0
    return A([0,0,0.])
