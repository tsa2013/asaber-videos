# Camión quitanieves genérico (sin marca real), cabeza de turbofresa y hoja. Avanza hacia +X; +Y es su izquierda.
from base20 import *
R=.52
def rueda(n,x,y,mats,padre,doble=False):
    e=vacio(n,(x,y,R),padre); g,ll,ac=mats; w=.17
    pr=[(R*.60,-w*.9),(R*.72,-w),(R*.90,-w*.98),(R*.97,-w*.88),(R*.985,-w*.6),(R*.985,w*.6),(R*.97,w*.88),(R*.90,w*.98),(R*.72,w),(R*.60,w*.9)]; torno(n+'g',pr,g,e)
    vt,ft=[],[]                                  # tacos
    for i in range(40):
        for k,(y0,y1) in enumerate(((-w*.93,-w*.38),(-w*.30,w*.30),(w*.38,w*.93))):
            a0=(i+.5*(k%2))*2*math.pi/40; b=len(vt)
            for rr in(R*.96,R*1.012):
                for yy,aa in((y0,a0),(y1,a0+.03*(k-1)),(y1,a0+.105+.03*(k-1)),(y0,a0+.105)): vt.append((rr*math.cos(aa),yy,rr*math.sin(aa)))
            ft+=[(b,b+1,b+2,b+3),(b+7,b+6,b+5,b+4)]+[(b+i_,b+4+i_,b+4+(i_+1)%4,b+(i_+1)%4) for i_ in range(4)]
    malla(n+'t',vt,ft,g,e,False)
    sg=1 if y>0 else -1; h=sg*(.02 if not doble else -.10)
    torno(n+'l',[(R*.62,sg*w*.88),(R*.57,sg*w*.80),(R*.55,h+sg*.02),(R*.40,h),(R*.30,h+sg*.05),(R*.17,h+sg*.06),(R*.16,h+sg*.13),(.0,h+sg*.14)],ll,e)
    for i in range(10): q=i*2*math.pi/10; c=(R*.235*math.cos(q),R*.235*math.sin(q)); cil(n+'p',(c[0],h+sg*.04,c[1]),(c[0],h+sg*.085,c[1]),.016,ac,e,6)
    return e
def materiales(color):
    return dict(pint=pintura('pint',color,.33,nieve=1.05),negro=liso('negro','#121315',.55),plast=liso('plast','#1B1C1F',.62),goma=liso('goma','#0D0D0E',.82,bump=.15),chasis=liso('chasis','#1E2023',.5,.3),llanta=liso('llanta','#A7ABB0',.42,.7),acero=acero_pulido('acero'),gris=liso('gris','#6C7075',.5,.4),cris=cristal(),luz=emis('luz',(1,.93,.80,1),14),ambar=emis('ambar',(1,.42,.03,1),30),rojo=liso('rojo','#B5121B',.35),blanco=liso('blanco','#E9EBEE',.4),amar=liso('amar','#F2B705',.4),foco=emis('foco',(1,.95,.85,1),45))
def franjas(n,c,ancho,alto,mm,padre,eje='y',num=10,rot=0):
    """Panel reflectante rojo y blanco en diagonal, mirando hacia +X."""
    e=vacio(n,c,padre); e.rotation_euler=(0,0,rot); caja(n+'b',(0,0,0),(.012,ancho,alto),mm['blanco'],e,.003); p=ancho/num
    for i in range(num):
        y0=-ancho/2+i*p; v=[(.0075,min(ancho/2,y),z) for y,z in((y0,-alto/2),(y0+p*.5,-alto/2),(y0+p,alto/2),(y0+p*.5,alto/2))]; malla(n+'f',v,[(0,1,2,3)],mm['rojo'],e,False)
    return e
def camion(mm,padre=None,turbo=False):
    cu=vacio('cuerpo',(0,0,0),padre); T='pint'; ru=[]
    # chasis
    for s in(-1,1): caja('larg',(-.45,s*.42,.86),(7.4,.09,.26),mm['chasis'],cu,.01)
    for x in(-3.9,-2.6,-1,.4,3.0): caja('trav',(x,0,.86),(.1,.8,.2),mm['chasis'],cu)
    for x in(2.15,-1.75,-3.1): cil('eje',(x,-1,R),(x,1,R),.09,mm['chasis'],cu); caja('ball',(x,.5,.66),(1.1,.09,.06),mm['chasis'],cu); caja('ball',(x,-.5,.66),(1.1,.09,.06),mm['chasis'],cu)
    for x,d in((2.15,0),(-1.75,1),(-3.1,1)):
        for s in(-1,1):
            ru.append(rueda('r',x,s*1.06,(mm['goma'],mm['llanta'],mm['acero']),padre,d))
            if d: ru.append(rueda('r',x,s*.70,(mm['goma'],mm['llanta'],mm['acero']),padre,1))
    # cabina: caja de sección variable
    est=lambda z:1-.055*max(0,(z-1.9)/1.2)
    pf=[(1.30,1.02),(1.30,3.02),(1.40,3.16),(2.85,3.18),(3.06,3.05),(3.42,1.98),(3.47,1.55),(3.47,1.02)]
    perfil('cab',pf,-1.23,1.23,mm[T],cu,.075,est,5)
    # parabrisas (panel que sigue la inclinación), marco, limpias
    def frente(z): return 3.42-(z-1.98)*(3.42-3.06)/(3.05-1.98)
    def panel(n,z0,z1,w0,w1,off,mat,b=.03,gr=.02):
        v=[]
        for o_ in(off,off-gr): v+=[(frente(z0)+o_,-w0,z0),(frente(z0)+o_,w0,z0),(frente(z1)+o_,w1,z1),(frente(z1)+o_,-w1,z1)]
        return malla(n,v,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],mat,cu,True,b)
    panel('goma_p',1.99,2.99,1.14,1.085,.012,mm['negro'],.06,.03); panel('paraB',2.04,2.94,1.09,1.04,.020,mm['cris'],.05,.012)
    for y0,y1 in((-.75,-.05),(.15,.85)): tubo('limp',[(frente(2.02)+.05,y0,2.02),(frente(2.30)+.045,(y0+y1)/2,2.22),(frente(2.42)+.045,y1,2.40)],.011,mm['negro'],cu); tubo('limp',[(frente(2.10)+.04,(y0+y1)/2-.35,2.12),(frente(2.5)+.04,y1+.02,2.52)],.012,mm['negro'],cu)
    vis=[(3.10,3.02),(3.34,2.90),(3.36,2.93),(3.12,3.10)]; perfil('visera',vis,-1.12,1.12,mm['negro'],cu,.012)
    # calandra
    caja('cal',(3.475,0,1.50),(.05,1.95,.66),mm['negro'],cu,.05)
    for i in range(6): caja('lama',(3.505,0,1.24+.105*i),(.035,1.80,.045),mm['plast'] if i%2 else mm['gris'],cu,.012)
    caja('emb',(3.52,0,1.80),(.02,.9,.05),mm['acero'],cu,.01)
    # parachoques, faros
    caja('pch',(3.47,0,.80),(.24,2.50,.42),mm[T],cu,.06); caja('pch2',(3.50,0,.63),(.20,2.2,.16),mm['negro'],cu,.04)
    for s in(-1,1):
        caja('fa',(3.56,s*.93,.84),(.10,.46,.25),mm['negro'],cu,.05); cil('f1',(3.59,s*1.02,.84),(3.622,s*1.02,.84),.085,mm['luz'],cu); cil('f2',(3.59,s*.82,.84),(3.622,s*.82,.84),.07,mm['cris'],cu)
        caja('int',(3.54,s*1.17,.98),(.08,.10,.07),mm['ambar'],cu,.02)
        # aletas y estribo
        a_=[(2.15+(R+.13)*math.cos(q),R+(R+.13)*math.sin(q)) for q in np.linspace(.15,math.pi-.15,15)]+[(2.15+(R+.19)*math.cos(q),R+(R+.19)*math.sin(q)) for q in np.linspace(math.pi-.15,.15,15)]
        perfil('aleta',a_,min(s*.86,s*1.25),max(s*.86,s*1.25),mm['plast'],cu,.012)
        caja('estr',(3.02,s*1.15,.62),(.42,.22,.08),mm['negro'],cu,.02); caja('estr',(1.45,s*1.17,.55),(.40,.2,.06),mm['acero'],cu,.01)
        # puerta: junta, ventanilla, tirador, moldura
        y=lambda z:s*(1.23*est(z)+.004)
        w=[(3.22,2.02),(2.95,2.86),(1.62,2.88),(1.62,2.02)]; v=[(x,y(z)+s*.006,z) for x,z in w]+[(x,y(z)-s*.02,z) for x,z in w]; fs=[(0,1,2,3),(7,6,5,4)]+[(i,i+4,(i+1)%4+4,(i+1)%4) for i in range(4)]
        if s>0: fs=[tuple(reversed(q)) for q in fs]
        malla('vent',v,fs,mm['cris'],cu,True,.04); tubo('junta',[(x,y(z),z) for x,z in((3.28,1.98),(2.98,2.94),(1.54,2.96),(1.54,1.10),(2.75,1.10),(3.00,1.35),(3.28,1.70))],.007,mm['negro'],cu,3,True)
        caja('tira',(1.72,s*1.25,1.86),(.2,.035,.05),mm['negro'],cu,.01); caja('mold',(2.38,s*1.238,1.62),(1.7,.02,.09),mm['blanco'],cu,.006)
        # espejos
        tubo('bra',[(3.18,s*1.18,2.88),(3.34,s*1.52,2.92),(3.34,s*1.56,2.10),(3.26,s*1.22,2.02)],.018,mm['negro'],cu); caja('esp',(3.33,s*1.58,2.56),(.10,.24,.50),mm['negro'],cu,.05); caja('esp2',(3.33,s*1.58,2.17),(.10,.24,.20),mm['negro'],cu,.04)
        caja('dep',(.55,s*.92,.72),(1.15,.55,.56),mm['acero'] if s>0 else mm['negro'],cu,.09)
        for xx in(-4.05,): caja('falda',(xx,s*.9,.55),(.02,.55,.55),mm['goma'],cu,.005)
        caja('lat',(-1.6,s*1.24,.98),(5.0,.03,.10),mm['blanco'],cu,.01)
    # techo: barra de luces y rotativos
    for s in(-1,1): tubo('sop',[(2.72,s*.95,3.15),(2.72,s*.95,3.36)],.02,mm['negro'],cu)
    cil('barra',(2.72,-1.12,3.36),(2.72,1.12,3.36),.028,mm['acero'],cu); ro=[]
    for s in(-1,1):
        cil('base',(2.72,s*.86,3.38),(2.72,s*.86,3.43),.10,mm['negro'],cu); ro.append(cil('rot',(2.72,s*.86,3.43),(2.72,s*.86,3.60),.082,mm['ambar'],cu,24,.066,.02))
        for y_ in(.28,.55): cil('fo',(2.74,s*y_,3.45),(2.84,s*y_,3.44),.085,mm['negro'],cu,24,.10); cil('fo2',(2.84,s*y_,3.44),(2.852,s*y_,3.44),.088,mm['foco'],cu)
    if not turbo:   # tolva de la sal y esparcidor
        x0,x1=-4.0,.95; pr=[(-1.20,2.62),(-1.20,2.44),(-.52,1.12),(.52,1.12),(1.20,2.44),(1.20,2.62)]; k=len(pr); v=[(x0,y,z) for y,z in pr]+[(x1,y,z) for y,z in pr]
        malla('tolva',v,[(5,4,3,2,1,0),(6,7,8,9,10,11)]+[(i,i+1,i+k+1,i+k) for i in range(k-1)],mm[T],cu,True,.02)
        for x in np.linspace(x0+.05,x1-.05,8):
            for s in(-1,1): tubo('cost',[(x,s*1.215,2.62),(x,s*1.215,2.42),(x,s*.60,1.20),(x,s*.60,1.0)],.032,mm[T],cu,3)
        for s in(-1,1): cil('cor',(x0-.03,s*1.21,2.63),(x1+.03,s*1.21,2.63),.05,mm[T],cu)
        # sal: montón en la tolva
        g=np.linspace(-1,1,24); X,Y=np.meshgrid(np.linspace(x0+.05,x1-.05,60),g,indexing='ij'); rn=np.random.default_rng(2).normal(0,.018,X.shape); Z=2.50+.32*(1-Y**2)+rn+.05*np.sin(X*3.1)*(1-Y**2); i=np.arange(X.size).reshape(X.shape); q=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4); malla('sal',np.stack([X,Y*1.14,Z],-1).reshape(-1,3),q,liso('salm','#DDE1E6',.7),cu)
        cil('salm1',(-3.6,1.32,1.55),(-.2,1.32,1.55),.0001,mm['plast'],cu)
        for s in(-1,1): cil('dsal',(-3.3,s*1.03,1.42),(-.1,s*1.03,1.42),.23,mm['plast'],cu,32,None,.06)
        caja('esp',(-4.35,0,.95),(.5,.7,.5),mm['gris'],cu,.03); cil('disco',(-4.45,0,.46),(-4.45,0,.50),.34,mm['acero'],cu,32); franjas('tr',(-4.03,0,1.3),2.3,.18,mm,cu,rot=math.pi)
    else:           # capó del segundo motor
        caja('capo',(-1.45,0,2.02),(4.9,2.36,1.75),mm[T],cu,.12)
        for x in(-3.2,-2.2,-1.2,-.2):
            for s in(-1,1):
                caja('rej',(x,s*1.18,2.05),(.78,.03,1.15),mm['negro'],cu,.03)
                for z in np.linspace(1.6,2.5,9): caja('rl',(x,s*1.195,z),(.70,.03,.045),mm['plast'],cu,.01,(s*.5,0,0))
        cil('esc',(.65,-.95,2.6),(.65,-.95,3.55),.085,mm['acero'],cu); caja('franja',(-1.45,0,1.12),(4.94,2.40,.12),mm['blanco'],cu,.02)
        for s in(-1,1): franjas('fr',(3.63,s*.30,.80),.55,.16,mm,cu,num=4)
    return cu,ru,ro
ANG=math.radians(32); LH=3.5; XH=4.95; EH=np.array([-math.sin(ANG),-math.cos(ANG),0]); NH=np.array([math.cos(ANG),-math.sin(ANG),0])   # eje a lo largo (de izquierda a derecha) y normal hacia delante
PC=np.array([(.06,.03),(-.06,.14),(-.17,.30),(-.225,.48),(-.215,.68),(-.14,.86),(.0,1.00),(.17,1.08)])       # curva de la hoja (hacia delante, altura)
def curva(n=40):
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(PC,axis=0),axis=1))]; t=np.linspace(0,d[-1],n); c=np.c_[np.interp(t,d,PC[:,0]),np.interp(t,d,PC[:,1])]
    for _ in range(12): c[1:-1]=(c[:-2]+2*c[1:-1]+c[2:])/4
    return c
def alto(s): return 1+.16*np.clip(s/LH+.5,0,1)          # la hoja crece hacia el lado por donde sale la nieve
def en_hoja(s,u,z): s,u,z=np.broadcast_arrays(s,u,z); return np.stack([XH+EH[0]*s+NH[0]*u,EH[1]*s+NH[1]*u,z],-1)
def hoja(mm,padre=None,color='#F7A400'):
    h=vacio('hoja',(0,0,0),padre); C=curva(); S=np.linspace(-LH/2,LH/2,60); esp=.014
    d=np.gradient(C,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]; nn=np.c_[-d[:,1],d[:,0]]
    v=[]; k=len(C)
    for s in S:
        A=np.array([1,alto(s)]); v+=list(en_hoja(s,C[:,0],C[:,1]*A[1]))+list(en_hoja(s,C[:,0]+nn[:,0]*esp,C[:,1]*A[1]+nn[:,1]*esp))
    w=2*k; f=[]
    for i in range(len(S)-1):
        for j in range(k-1): b=i*w; f+=[(b+j,b+j+1,b+w+j+1,b+w+j),(b+k+j,b+w+k+j,b+w+k+j+1,b+k+j+1)]
        f+=[(i*w+k-1,i*w+2*k-1,(i+1)*w+2*k-1,(i+1)*w+k-1),(i*w,(i+1)*w,(i+1)*w+k,i*w+k)]
    for i in(0,len(S)-1):
        for j in range(k-1): b=i*w; f.append((b+j,b+k+j,b+k+j+1,b+j+1) if i==0 else (b+j,b+j+1,b+k+j+1,b+k+j))
    m=M('hojam'); p=m.geo('Position'); z=m.sep(p,2); n1=m.ruido(p,3.4,10,.0,.68); n2=m.ruido(p,24,6)     # pintura con la zona de roce pulida por la nieve
    q=m.ma('ADD',m.ma('MULTIPLY',m.ma('SUBTRACT',.62,z),1.1),m.ma('MULTIPLY',m.ma('SUBTRACT',n1,.5),1.5)); q=m.rampa(m.ma('ADD',q,m.ma('MULTIPLY',m.ma('SUBTRACT',n2,.5),.6)),.40,.46)
    base=m.mix(q,m.mix(m.ma('MULTIPLY',n1,.3),hexc(color),hexc('#9A5A10')),m.mix(m.rampa(m.ruido(p,11,8),.52,.66),hexc('#B4B8BE'),hexc('#6B4229'))); r=m.mix(q,(.34,)*3+(1,),(.30,)*3+(1,)); sn=m.rampa(m.ma('ADD',m.ruido(p,5,9,.5,.65),m.ma('MULTIPLY',n2,.2)),.70,.76); base=m.mix(sn,base,(.86,.90,.96,1)); r=m.mix(sn,r,(.8,)*3+(1,))
    m.col(m.mix(.6,base,m.cav(.05),'MULTIPLY')); m.rug(r); mt=m.ma('MULTIPLY',q,m.ma('SUBTRACT',1,sn)); m.L(mt,m.b.inputs['Metallic']); m.nor(m.bump(sn,.7,.01,m.bump(q,.3,-.002,m.bump(n2,.08,.002))))
    malla('chapa',v,f,m.m,h,True)
    for i in range(5):     # cuchillas de acero atornilladas
        s0=-LH/2+i*LH/5+.01; s1=-LH/2+(i+1)*LH/5-.01; q_=[(s0,.055,.0),(s1,.055,.0),(s1,-.035,.17),(s0,-.035,.17)]; vv=[en_hoja(s,u+.018,z_) for s,u,z_ in q_]+[en_hoja(s,u-.006,z_) for s,u,z_ in q_]; malla('cuch',vv,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mm['acero'],h,True,.004)
        for s in np.linspace(s0+.1,s1-.1,3): cil('tor',en_hoja(s,.005,.115),en_hoja(s,.045,.125),.020,mm['acero'],h,6)
    Cb=np.c_[C[:,0]-.02,C[:,1]]                      # costillas traseras
    for s in np.linspace(-LH/2+.02,LH/2-.02,8):
        pts=[(u-.0,z) for u,z in Cb]+[(u-.12,z) for u,z in Cb[::-1]]; al=alto(s); vv=[en_hoja(s-.01,u,z*al) for u,z in pts]+[en_hoja(s+.01,u,z*al) for u,z in pts]; kk=len(pts); malla('cos',vv,[tuple(range(kk-1,-1,-1)),tuple(range(kk,2*kk))]+[(i,(i+1)%kk,(i+1)%kk+kk,i+kk) for i in range(kk)],mm['pint'],h,False)
    for z in(.32,.80): cil('tv',en_hoja(-LH/2+.02,-.30,z),en_hoja(LH/2-.02,-.30,z),.045,mm['chasis'],h)
    top=[en_hoja(s,C[-1,0]+.01,C[-1,1]*alto(s)+.01) for s in S]; t2=[en_hoja(s,C[-1,0]+.20+.015*math.sin(i*1.7),C[-1,1]*alto(s)-.02) for i,s in enumerate(S)]; n_=len(S); o=malla('faldon',top+t2,[(i,i+1,i+1+n_,i+n_) for i in range(n_-1)],mm['goma'],h); so=o.modifiers.new('s','SOLIDIFY'); so.thickness=.012
    for s in(-LH/2+.03,LH/2-.03): b=en_hoja(s,-.05,1.05*alto(s)); cil('jal',b,b+[0,0,.75],.012,mm['negro'],h); cil('jal2',b+[0,0,.62],b+[0,0,.80],.02,mm['ambar'],h)
    # empuje: placa, triángulo, cilindros y muelles
    caja('placa',(3.68,0,.72),(.08,1.3,.75),mm['chasis'],h,.02); piv=np.array([4.40,0,.42])
    for s in(-1,1): cil('bra',(3.7,s*.5,.42),piv+[0,s*.1,0],.06,mm['pint'],h)
    for s in(-1.0,1.0): e=en_hoja(s,-.32,.40); cil('cil',(3.75,s*-.52,.62),(V((3.75,s*-.52,.62))+V(e))/2,.055,mm['negro'],h); cil('vas',(V((3.75,s*-.52,.62))+V(e))/2,e,.03,mm['acero'],h)
    cil('elev',(3.72,0,1.02),(4.35,0,.55),.045,mm['acero'],h)
    for s in np.linspace(-1.35,1.35,4): A,B=en_hoja(s,-.42,.84),en_hoja(s,-.31,.22); t=np.linspace(0,1,110)[:,None]; ax=(B-A)/np.linalg.norm(B-A); u=np.cross(ax,EH); tubo('mue',A+(B-A)*t+.05*(u*np.cos(t*2*np.pi*9)+EH*np.sin(t*2*np.pi*9)),.011,mm['amar'],h,3)
    for s in(-1,1):
        for x in(0,): tubo('man',[(3.5,s*.25,1.0),(3.9,s*.3,1.15),(4.3,s*.4,.9),(4.45,s*.5,.7)],.016,mm['goma'],h)
    return h
