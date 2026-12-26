# Personaje presentador PROVISIONAL de A Saber: mallas por campos de distancia (SDF) + deformación por huesos en numpy.
# Local: mira hacia -Y, arriba +Z, su izquierda +X. Altura ~1,6 m. Se guarda en cache personaje_mallas.npz.
import numpy as np, math, os
from skimage.measure import marching_cubes
from scipy.spatial.transform import Rotation as Rot, Slerp
A=np.array
# ------------------------------------------------ esqueleto en reposo
HIP=.72; KNEE=.405; ANK=.085; HX=.082; SH=A([.150,.0,1.095]); L1,L2=.235,.215; AD=A([math.sin(.87),0,-math.cos(.87)])
NECK=A([0,.012,1.165]); LEG1,LEG2=HIP-KNEE,KNEE-ANK; EYE=A([.057,-.092,1.365]); RE=.0435
def mir(p): return A([-p[0],p[1],p[2]])
# ------------------------------------------------ SDF
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b+(a-b)*h-k*h*(1-h)
def smax(a,b,k): return -smin(-a,-b,k)
def elip(p,c,r):
    r=A(r); q=(p-A(c)); k0=np.linalg.norm(q/r,axis=-1); k1=np.linalg.norm(q/r**2,axis=-1); return k0*(k0-1)/np.maximum(k1,1e-9)
def caps(p,a,b,ra,rb):
    a,b=A(a,float),A(b,float); ba=b-a; h=np.clip(((p-a)@ba)/(ba@ba),0,1); return np.linalg.norm(p-a-h[...,None]*ba,axis=-1)-(ra+(rb-ra)*h)
def rbox(p,c,h,r,R=None):
    q=p-A(c); q=q@R if R is not None else q; q=np.abs(q)-(A(h)-r); return np.linalg.norm(np.maximum(q,0),axis=-1)+np.minimum(q.max(-1),0)-r
def toro(p,c,R,r,n=(0,0,1),sq=1.):
    n=A(n,float)/np.linalg.norm(n); q=p-A(c); h=q@n; w=q-h[...,None]*n; w=w*A([1,sq,1]); return np.hypot(np.linalg.norm(w,axis=-1)-R,h)-r
def malla(f,lo,hi,res):
    lo,hi=A(lo,float),A(hi,float); n=np.ceil((hi-lo)/res).astype(int)+1; ax=[lo[i]+res*np.arange(n[i]) for i in range(3)]; V=np.empty(n,np.float32)
    yz=np.stack(np.meshgrid(ax[1],ax[2],indexing='ij'),-1)
    for i,x in enumerate(ax[0]): V[i]=f(np.concatenate([np.full(yz.shape[:2]+(1,),x),yz],-1))
    v,fa,_,_=marching_cubes(V,0,spacing=(res,)*3); return v+lo,fa[:,::-1]
# ------------------------------------------------ piezas
def d_torso(p):
    t=smin(elip(p,(0,.0,1.00),(.158,.112,.155)),elip(p,(0,-.008,.850),(.152,.120,.140)),.09); t=smin(t,rbox(p,(0,-.004,.785),(.140,.112,.060),.050),.05)
    t=smin(t,caps(p,(-.10,.0,1.075),(.10,.0,1.075),.052,.052),.06); return t
def d_brazo(p,sg):
    S=SH*A([sg,1,1]); D=AD*A([sg,1,1]); return caps(p,S,S+D*(L1+L2-.03),.060,.046)
def f_sudadera(p):
    x,y,z=p[...,0],p[...,1],p[...,2]; t=d_torso(p)
    d=t
    for sg in (-1,1):
        S=SH*A([sg,1,1]); D=AD*A([sg,1,1]); d=smin(d,d_brazo(p,sg),.045)
    # pliegues suaves en codos y cintura
    for sg in (-1,1):
        S=SH*A([sg,1,1]); D=AD*A([sg,1,1]); s=(p-S)@D; near=np.exp(-((s-L1)/.055)**2)*(np.abs(d)<.03)
        d=d+near*.0032*np.sin(s*150+y*40)
        d=smin(d,toro(p,S+D*(L1+L2-.028),.0385,.0135,D),.008)           # puño
    d=d+np.exp(-((z-.80)/.045)**2)*.0028*np.sin(z*115+x*14+2*np.sin(x*16+y*9))
    d=smin(d,toro(p,(0,-.004,.735),.129,.021,sq=1.20),.016)               # elástico de la cintura
    # capucha caída y cuello
    d=smin(d,toro(p,(0,.012,1.150),.078,.026,(0,-.32,1)),.022); d=smin(d,elip(p,(0,.105,1.095),(.105,.050,.085)),.03)
    d=smax(d,-elip(p,(0,-.005,1.21),(.066,.064,.075)),.012)
    # bolsillo
    pk=np.maximum(np.maximum(np.abs(x)-.085-.25*(.84-z)*0,np.abs(z-.822)-.045),0); d=d-.0055*np.clip(1-pk/.006,0,1)*(y<-.03)
    return np.maximum(d,.722-z)
def f_pantalon(p):
    x,y,z=p[...,0],p[...,1],p[...,2]; d=elip(p,(0,.004,.715),(.134,.100,.080))
    for sg in (-1,1):
        l=smin(caps(p,(sg*HX,0,HIP-.04),(sg*HX,0,KNEE),.076,.062),caps(p,(sg*HX,0,KNEE),(sg*HX,.004,ANK+.045),.062,.056),.03)
        l=l+.0016*np.exp(-((z-KNEE)/.05)**2)*np.sin(z*120+y*45+x*30)*(y>-.2)+.0022*np.exp(-((z-.17)/.04)**2)*np.sin(z*130+x*40+y*25)
        l=smin(l,toro(p,(sg*HX,.004,.112),.0515,.0135),.006); d=smin(d,l,.03)
    return np.maximum(d,.098-z)
def f_cabeza(p):
    x,y,z=p[...,0],p[...,1],p[...,2]; q=p.copy(); q[...,0]=np.abs(x)
    d=smin(elip(p,(0,.018,1.395),(.152,.155,.150)),elip(p,(0,-.018,1.288),(.112,.112,.098)),.075)
    d=smin(d,elip(q,(.072,-.082,1.295),(.045,.040,.038)),.035)              # mofletes
    d=smin(d,elip(p,(0,-.106,1.218),(.034,.022,.022)),.04)                  # barbilla
    d=smax(d,-elip(q,EYE+A([0,-.028,.0]),(.049,.036,.046)),.020)            # cuencas
    d=smin(d,elip(p,(0,-.150,1.328),(.0235,.030,.021)),.014); d=smin(d,elip(q,(.016,-.140,1.322),(.012,.014,.011)),.008); d=smin(d,caps(p,(0,-.128,1.375),(0,-.150,1.335),.010,.015),.016)
    o=elip(q,(.158,.022,1.345),(.021,.034,.046)); o=smax(o,-elip(q,(.180,.010,1.348),(.019,.021,.031)),.007); d=smin(d,o,.010)
    n=caps(p,(0,.014,1.09),(0,.016,1.28),.052,.050); return smin(d,n,.028)
def mechones():
    r=np.random.default_rng(5); L=[]
    def lock(pts,r0,r1): L.append((A(pts,float),r0,r1))
    # tupé: desde el nacimiento del pelo hacia arriba y hacia su izquierda
    for i,x in enumerate(np.linspace(-.105,.100,9)):
        y=-.098+.9*x*x*4; h=.075-1.8*(x+.02)**2+.008*r.random(); lock([(x,y,1.478-1.9*x*x),(x+.012,y-.030,1.505+h*.45-1.2*x*x),(x+.045,y-.012,1.525+h-1.5*x*x),(x+.085,y+.040,1.530+h*.75-2.4*x*x)],.027,.010)
    for i,x in enumerate(np.linspace(-.10,.10,7)):
        lock([(x,-.045,1.515-1.5*x*x),(x+.02,-.03,1.560-1.5*x*x),(x+.05,.02,1.575-2*x*x),(x+.075,.065,1.550-2.3*x*x)],.032,.012)
    for x in np.linspace(-.11,.11,6): lock([(x,.03,1.53-2.2*x*x),(x*1.05,.09,1.525-2.2*x*x),(x*1.1,.145,1.47-2*x*x)],.034,.012)
    for x in np.linspace(-.115,.115,7): lock([(x,.12,1.45-1.*x*x),(x*1.02,.165-1.8*x*x,1.38),(x*.95,.150-1.8*x*x,1.27+.6*x*x)],.032,.010)
    for sg in (-1,1):
        for y,z1 in ((-.045,1.385),(-.010,1.395),(.05,1.33),(.085,1.30)): lock([(sg*.128,y,1.475),(sg*.153,y+.012,1.43),(sg*.150,y+.02,z1)],.022,.008)
    return L
_L=mechones()
def f_pelo(p):
    x,y,z=p[...,0],p[...,1],p[...,2]
    sh=elip(p,(0,.020,1.398),(.160,.163,.158)); lin=np.where(y<.0,1.445-1.0*np.minimum(y+.045,0),1.445-1.3*np.maximum(y,0)); lin=np.maximum(lin,1.26); lin=np.where((np.abs(x)>.10)&(y<.02)&(y>-.04),np.minimum(lin,1.40),lin)
    d=smax(sh,(lin-z)*.8,.012)
    for P,r0,r1 in _L:
        if np.abs(p[0,0,0]-P[:,0]).min()>.09: continue
        # curva muestreada
        u=np.linspace(0,1,9); n=len(P); from_=P
        B=sum(math.comb(n-1,k)*(u**k*(1-u)**(n-1-k))[:,None]*from_[k] for k in range(n)); rr=r0+(r1-r0)*u**1.5
        e=np.full(x.shape,9.)
        for k in range(8): e=np.minimum(e,caps(p,B[k],B[k+1],rr[k],rr[k+1]))
        d=smin(d,e,.007)
    return d
# mano izquierda: origen en la muñeca, dedos hacia +X, palma hacia -Z, pulgar hacia -Y (hacia delante con el brazo abajo)
DED=[(A([.080,-.0285,.002]),A([1,-.10,0]),(.036,.026,.022),.0128),(A([.085,-.0045,.004]),A([1,0,0]),(.039,.028,.023),.0130),
     (A([.081,.0185,.002]),A([1,.09,0]),(.035,.026,.022),.0125),(A([.073,.0390,-.002]),A([1,.20,0]),(.028,.021,.019),.0112),
     (A([.030,-.032,-.006]),A([.72,-.68,-.12]),(.030,.028,.024),.0140)]
DED=[(a,d/np.linalg.norm(d),l,r) for a,d,l,r in DED]
def f_mano(p):
    d=rbox(p,(.046,.004,.0),(.044,.040,.0165),.0155); d=smin(d,caps(p,(-.022,.002,0),(.02,.002,0),.0215,.026),.018)
    d=smin(d,elip(p,(.030,-.026,-.008),(.030,.018,.015)),.012)
    for a,dr,l,r in DED: d=smin(d,caps(p,a-dr*.012,a+dr*(sum(l)-r*.6),r*1.04,r*.90),.0065 if a[0]>.05 else .010)
    return d
# zapatilla: origen en el tobillo; punta hacia -Y
def f_zapato(p):
    x,y,z=p[...,0],p[...,1],p[...,2]
    d=smin(elip(p,(0,-.075,-.045),(.048,.105,.042)),caps(p,(0,.012,-.03),(0,.006,.018),.045,.043),.035); d=smin(d,elip(p,(0,.03,-.045),(.041,.042,.042)),.02)
    d=smin(d,caps(p,(0,-.052,.004),(0,-.018,.028),.024,.026),.02); d=smax(d,-elip(p,(0,.006,.045),(.034,.036,.030)),.006); return np.maximum(d,-.066-z)
def f_suela(p):
    x,y,z=p[...,0],p[...,1],p[...,2]; w=.047+.007*np.clip((-y-.03)/.08,0,1); q=np.stack([x/w*.05,(y+.055)],-1); d2=np.linalg.norm(np.stack([q[...,0],np.maximum(np.abs(q[...,1])-.082,0)],-1),axis=-1)-.053
    lev=np.maximum(-y-.12,0)**2*5; zz=z-lev*.4; h=np.abs(zz+.0705)-.0115; return smax(d2,h,.008)
def pesos_cadena(s,cortes,r):
    """pesos de n huesos según posición s con transición suave en los cortes."""
    n=len(cortes)+1; W=np.ones((len(s),n))
    for j,c in enumerate(cortes): u=np.clip((s-c)/(2*r)+.5,0,1); u=u*u*(3-2*u); W[:,j+1:]*=u[:,None]; W[:,:j+1]*=(1-u)[:,None]
    return W/W.sum(1,keepdims=True)
NA=22; NL=26; NS=7
def hat(s,L,n):
    u=np.clip(s/L,0,1)*(n-1); i=np.minimum(u.astype(int),n-2); f=u-i; W=np.zeros((len(s),n)); W[np.arange(len(s)),i]=1-f; W[np.arange(len(s)),i+1]=f; return W
def vecinos(F,n):
    from scipy.sparse import coo_matrix
    e=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]); e=np.concatenate([e,e[:,::-1]]); M=coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(n,n)).tocsr(); M.data[:]=1; return M.multiply(1/np.asarray(M.sum(1))).tocsr()
def construye(cache='personaje_mallas.npz'):
    if os.path.exists(cache): return dict(np.load(cache))
    D={}
    from concurrent.futures import ProcessPoolExecutor
    J=dict(sud=(f_sudadera,(-.56,-.17,.70),(.56,.18,1.21),.0052),pan=(f_pantalon,(-.17,-.13,.08),(.17,.13,.85),.005),cab=(f_cabeza,(-.19,-.19,1.08),(.19,.19,1.56),.0036),
           pel=(f_pelo,(-.20,-.20,1.22),(.24,.21,1.66),.0032),man=(f_mano,(-.085,-.10,-.04),(.20,.07,.04),.0019),zap=(f_zapato,(-.065,-.19,-.08),(.065,.085,.06),.0032),sue=(f_suela,(-.07,-.20,-.09),(.07,.10,-.045),.0026))
    with ProcessPoolExecutor(4) as ex:
        R={k:ex.submit(malla,*v) for k,v in J.items()}; R={k:v.result() for k,v in R.items()}
    for k,(v,f) in R.items():
        if k in ('pel','sud','cab'):
            from scipy.sparse.csgraph import connected_components     # fuera islas sueltas
            M=vecinos(f,len(v)); nc,lab=connected_components(M); g=np.bincount(lab).argmax(); keep=lab==g; ix=np.cumsum(keep)-1; f=ix[f[keep[f].all(1)]]; v=v[keep]
        M=vecinos(f,len(v))
        for _ in range(2): v=v+.5*(M@v-v)
        D[k+'_v'],D[k+'_f']=v.astype('f4'),f.astype('i4')
    # pesos sudadera: NS columna + 2*NA brazos
    v,f=D['sud_v'].astype(float),D['sud_f']; M=vecinos(f,len(v)); W=np.zeros((len(v),NS+2*NA)); t=d_torso(v[None])[0]
    wa=[]
    for sg in (1,-1): a=d_brazo(v[None],sg)[0]; u=np.clip((t-a)/.07+.45,0,1); wa.append((u*u*(3-2*u))*(v[:,0]*sg>.02))
    for _ in range(14): wa=[w+.5*(M@w-w) for w in wa]
    W[:,:NS]=hat(v[:,2]-.74,.36,NS)*(1-wa[0]-wa[1])[:,None]
    for i,sg in enumerate((1,-1)): s=(v-SH*A([sg,1,1]))@(AD*A([sg,1,1])); W[:,NS+i*NA:NS+(i+1)*NA]=hat(s,L1+L2,NA)*wa[i][:,None]
    D['sud_w']=W.astype('f4')
    v,f=D['pan_v'].astype(float),D['pan_f']; M=vecinos(f,len(v)); up=np.clip((v[:,2]-.655)/.09,0,1); up=up*up*(3-2*up); si=np.clip(v[:,0]/.03+.5,0,1); W=np.zeros((len(v),1+2*NL)); W[:,0]=up
    for i,q in enumerate((si,1-si)): W[:,1+i*NL:1+(i+1)*NL]=hat(HIP-v[:,2],HIP-ANK,NL)*(q*(1-up))[:,None]
    for _ in range(4): W=W+.5*(M@W-W)
    D['pan_w']=W.astype('f4')
    v=D['cab_v']; u=np.clip((v[:,2]-1.13)/.085,0,1); D['cab_w']=(u*u*(3-2*u)).astype('f4')
    # mano: palma + 3 falanges x 5
    v=D['man_v'].astype(float); dd=np.stack([caps(v[None],a-d*0,a+d*sum(l),r,r)[0] for a,d,l,r in DED],1); best=dd.argmin(1); W=np.zeros((len(v),16))
    for k,(a,d,l,r) in enumerate(DED):
        m=best==k; s=(v[m]-a)@d; w=pesos_cadena(s,[-.002,l[0],l[0]+l[1]],.007); w[(s<-.012)]=[1,0,0,0]; W[m,0]=w[:,0]; W[np.ix_(m,[1+3*k,2+3*k,3+3*k])]=w[:,1:]
    M=vecinos(D['man_f'],len(v))
    for _ in range(5): W=W+.5*(M@W-W)
    D['man_w']=W.astype('f4')
    np.savez_compressed(cache,**D); return D
if __name__=='__main__':
    import time; t=time.time(); D=construye(); print({k:v.shape for k,v in D.items()},time.time()-t)
