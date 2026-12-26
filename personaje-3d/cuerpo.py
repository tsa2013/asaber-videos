# Objetos de Blender del personaje: materiales y vértices a partir de una pose de anim.py
import bpy, math, numpy as np, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial.transform import Rotation as Rot
import personaje as PJ
from motor3d import hexc, mat, obj
A=np.array; nor=lambda v: v/max(1e-9,np.linalg.norm(v))
def minrot(a,b):
    a,b=nor(a),nor(b); v=np.cross(a,b); c=a@b
    if c<-.9999: return Rot.from_rotvec(math.pi*nor(np.cross(a,[.3,.5,.8]))).as_matrix()
    K=A([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+K+K@K/(1+c)
def slerp(R0,R1,u): return R0@Rot.from_rotvec(Rot.from_matrix(R0.T@R1).as_rotvec()*u).as_matrix()
def miembro(S,E,W,d0,R0,L1,L2,n,r):
    """n muestras (posición, rotación) a lo largo de un miembro con el codo redondeado."""
    Qu=minrot(R0@d0,E-S)@R0; Qf=minrot(E-S,W-E)@Qu; L=L1+L2; s=np.linspace(0,L,n); Q=[]
    for q in s: u=min(1,max(0,(q-L1+r)/(2*r))); Q.append(slerp(Qu,Qf,u*u*(3-2*u)))
    Q=np.stack(Q); c=np.zeros((n,3)); c[0]=S
    for k in range(1,n): c[k]=c[k-1]+(Q[k-1]+Q[k])@d0*.5*(s[k]-s[k-1])
    c+=np.linspace(0,1,n)[:,None]*(W-c[-1]); return c,Q,s
class Cuerpo:
    def __init__(s):
        D=s.D={k:(v.astype(float) if v.dtype==np.float32 else v) for k,v in PJ.construye().items()}; s.o={}; M=s.mats()
        for k,m in (('sud','sud'),('pan','pan'),('cab','piel'),('pel','pelo')): s.o[k]=s.nuevo(k,D[k+'_v'],D[k+'_f'],M[m])
        for sg,n in ((1,'L'),(-1,'R')):
            f=D['man_f'] if sg>0 else D['man_f'][:,::-1]; s.o['man'+n]=s.nuevo('man'+n,D['man_v'],f,M['piel2']); s.o['zap'+n]=s.nuevo('zap'+n,D['zap_v'],D['zap_f'],M['zap']); s.o['sue'+n]=s.nuevo('sue'+n,D['sue_v'],D['sue_f'],M['sue'])
        s.atributos(); s.bvh=BVHTree.FromPolygons(D['cab_v'].tolist(),D['cab_f'].tolist()); s.cara_obj(M); s.bones()
    def nuevo(s,n,v,f,m):
        me=bpy.data.meshes.new(n); me.vertices.add(len(v)); me.vertices.foreach_set('co',np.asarray(v,'f4').ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index',np.ascontiguousarray(f).astype('i4').ravel())
        me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,f.size,f.shape[1],dtype='i4')); me.update(calc_edges=True); me.validate(); o=obj(n,me,m,smooth=False); me.shade_smooth()
        at=me.attributes.new('rest','FLOAT_VECTOR','POINT'); at.data.foreach_set('vector',np.asarray(v,'f4').ravel()); return o
    def atr(s,o,n,val):
        at=o.data.attributes.new(n,'FLOAT_VECTOR','POINT'); at.data.foreach_set('vector',np.asarray(val,'f4').ravel())
    def mats(s):
        M={}
        def nodo(m): return m.node_tree, m.node_tree.nodes['Principled BSDF'], m.node_tree.nodes.new, m.node_tree.links.new
        # piel con color por vértice (mofletes, nariz, orejas) y algo de dispersión
        for n in ('piel','piel2'):
            m=M[n]=mat(n,'#E9AE86',.46); nt,b,N,L=nodo(m); a=N('ShaderNodeAttribute'); a.attribute_name='tinte'; L(a.outputs['Vector'],b.inputs['Base Color'])
            b.inputs['Subsurface Weight'].default_value=.22; b.inputs['Subsurface Radius'].default_value=(1,.35,.2); b.inputs['Subsurface Scale'].default_value=.018; b.inputs['Coat Weight'].default_value=.06
        m=M['parpado']=mat('parpado','#EBAF88',.5); m.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value=.15; m.node_tree.nodes['Principled BSDF'].inputs['Subsurface Scale'].default_value=.015
        # tela de sudadera: amarillo de marca, logo en el pecho, canalé y punto
        m=M['sud']=mat('sud','#FFC822',.85); nt,b,N,L=nodo(m); s.tela(nt,b,N,L,220,.35); b.inputs['Sheen Weight'].default_value=.25
        r=N('ShaderNodeAttribute'); r.attribute_name='rest'; sp=N('ShaderNodeSeparateXYZ'); L(r.outputs['Vector'],sp.inputs[0]); mu=N('ShaderNodeMapRange'); mu.inputs['From Min'].default_value=-.075; mu.inputs['From Max'].default_value=.075; L(sp.outputs['X'],mu.inputs['Value'])
        mv=N('ShaderNodeMapRange'); mv.inputs['From Min'].default_value=.905; mv.inputs['From Max'].default_value=1.055; L(sp.outputs['Z'],mv.inputs['Value']); co=N('ShaderNodeCombineXYZ'); L(mu.outputs[0],co.inputs[0]); L(mv.outputs[0],co.inputs[1])
        im=N('ShaderNodeTexImage'); im.image=bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'logo_pecho.png')); im.extension='CLIP'; L(co.outputs[0],im.inputs['Vector']); fr=N('ShaderNodeMath'); fr.operation='LESS_THAN'; fr.inputs[1].default_value=-.03; L(sp.outputs['Y'],fr.inputs[0])
        k=N('ShaderNodeMath'); k.operation='MULTIPLY'; L(im.outputs['Alpha'],k.inputs[0]); L(fr.outputs[0],k.inputs[1]); mx=N('ShaderNodeMix'); mx.data_type='RGBA'; L(k.outputs[0],mx.inputs[0]); mx.inputs[6].default_value=hexc('#FFC61A'); L(im.outputs['Color'],mx.inputs[7]); L(mx.outputs[2],b.inputs['Base Color'])
        m=M['pan']=mat('pan','#1C2549',.8); nt,b,N,L=nodo(m); s.tela(nt,b,N,L,420,.35); b.inputs['Sheen Weight'].default_value=.15
        M['zap']=mat('zap','#F3F4F8',.5,coat=.2); M['sue']=mat('sue','#FF6B35',.55); M['mont']=mat('mont','#14182B',.18,coat=1.); M['ceja']=mat('ceja','#3A2117',.7); M['pest']=mat('pest','#22140F',.6); M['cord']=mat('cord','#F7F7F2',.7)
        m=M['pelo']=mat('pelo','#4A2A1A',.5,coat=.0); nt,b,N,L=nodo(m); a=N('ShaderNodeAttribute'); a.attribute_name='rest'; mp=N('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1,.25,.45); mp.inputs['Rotation'].default_value=(0,.5,0); L(a.outputs['Vector'],mp.inputs[0])
        no=N('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=130; no.inputs['Detail'].default_value=3; L(mp.outputs[0],no.inputs['Vector']); bp=N('ShaderNodeBump'); bp.inputs['Strength'].default_value=.32; bp.inputs['Distance'].default_value=.003; L(no.outputs['Fac'],bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal'])
        cr=N('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position=.3; cr.color_ramp.elements[0].color=hexc('#3A1E12'); cr.color_ramp.elements[1].position=.75; cr.color_ramp.elements[1].color=hexc('#6E4026'); L(no.outputs['Fac'],cr.inputs[0]); L(cr.outputs[0],b.inputs['Base Color'])
        # ojo
        m=M['ojo']=mat('ojo','#FFFFFF',.08,coat=1.); nt,b,N,L=nodo(m); tc=N('ShaderNodeTexCoord'); sp=N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'],sp.inputs[0]); c2=N('ShaderNodeCombineXYZ'); L(sp.outputs['X'],c2.inputs[0]); L(sp.outputs['Z'],c2.inputs[1]); ln=N('ShaderNodeVectorMath'); ln.operation='LENGTH'; L(c2.outputs[0],ln.inputs[0])
        cr=N('ShaderNodeValToRGB'); e=cr.color_ramp; e.elements[0].position=0; e.elements[0].color=hexc('#050608'); e.elements[1].position=1; e.elements[1].color=hexc('#FBFBFD')
        mr=N('ShaderNodeMapRange'); mr.inputs['From Max'].default_value=.0435; L(ln.outputs['Value'],mr.inputs['Value']); L(mr.outputs[0],cr.inputs[0])
        for po,co_ in ((.235,'#050608'),(.255,'#8A5226'),(.40,'#5B3216'),(.465,'#2A160A'),(.495,'#F4F4F8')): q=e.elements.new(po); q.color=hexc(co_)
        L(cr.outputs[0],b.inputs['Base Color'])
        # boca: dientes, lengua e interior según distancia a los labios
        m=M['boca']=mat('boca','#4A0F14',.35); nt,b,N,L=nodo(m); a=N('ShaderNodeAttribute'); a.attribute_name='rest'; L(a.outputs['Vector'],b.inputs['Base Color'])
        M['labio']=mat('labio','#D58A6C',.45); return M
    def tela(s,nt,b,N,L,esc,fu):
        r=N('ShaderNodeAttribute'); r.attribute_name='rest'; no=N('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=esc; no.inputs['Detail'].default_value=2; L(r.outputs['Vector'],no.inputs['Vector']); n2=N('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=17; n2.inputs['Detail'].default_value=1; n2.inputs['Distortion'].default_value=.8; L(r.outputs['Vector'],n2.inputs['Vector'])
        l=N('ShaderNodeAttribute'); l.attribute_name='canale'; sp=N('ShaderNodeSeparateXYZ'); L(l.outputs['Vector'],sp.inputs[0]); at=N('ShaderNodeMath'); at.operation='ARCTAN2'; L(sp.outputs['X'],at.inputs[0]); L(sp.outputs['Y'],at.inputs[1]); mu=N('ShaderNodeMath'); mu.operation='MULTIPLY'; L(at.outputs[0],mu.inputs[0]); L(sp.outputs['Z'],mu.inputs[1]); si=N('ShaderNodeMath'); si.operation='SINE'; L(mu.outputs[0],si.inputs[0])
        s1=N('ShaderNodeMath'); s1.operation='MULTIPLY_ADD'; L(no.outputs['Fac'],s1.inputs[0]); s1.inputs[1].default_value=.35; L(si.outputs[0],s1.inputs[2]); s2=N('ShaderNodeMath'); s2.operation='MULTIPLY_ADD'; L(n2.outputs['Fac'],s2.inputs[0]); s2.inputs[1].default_value=4.; L(s1.outputs[0],s2.inputs[2])
        bp=N('ShaderNodeBump'); bp.inputs['Strength'].default_value=fu; bp.inputs['Distance'].default_value=.003; L(s2.outputs[0],bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal'])
    def atributos(s):
        D=s.D
        def lin(h): return A(hexc(h)[:3])
        base,rojo=lin('#EBAF88'),lin('#E2805F')
        v=D['cab_v']; q=v.copy(); q[:,0]=abs(q[:,0]); g=lambda c,r: np.exp(-(((q-A(c))/A(r))**2).sum(1)); k=np.clip(.55*g((.082,-.11,1.292),(.034,.06,.028))+.55*g((0,-.175,1.325),(.022,.03,.018))+.5*g((.172,.02,1.345),(.02,.05,.05)),0,.75); s.atr(s.o['cab'],'tinte',base+(rojo-base)*k[:,None])
        for n in 'LR': v=D['man_v']; k=np.clip((v[:,0]-.10)/.07,0,1)*.28; s.atr(s.o['man'+n],'tinte',base+(rojo-base)*k[:,None])
        v=D['sud_v']; c=np.zeros_like(v); m=v[:,2]<.766; c[m]=np.stack([v[m,0],v[m,1]*1.17,np.full(m.sum(),64)],1)
        for sg in (1,-1):
            ax=PJ.AD*A([sg,1,1]); w=v-PJ.SH*A([sg,1,1]); t=w@ax; m=(t>PJ.L1+PJ.L2-.047)&(v[:,0]*sg>.2); u=nor(np.cross(ax,[0,1,0])); c[m]=np.stack([w[m]@u,w[m]@A([0,1,0]),np.full(m.sum(),26)],1)
        s.atr(s.o['sud'],'canale',c); s.atr(s.o['pan'],'canale',np.zeros_like(D['pan_v']))
    def ysup(s,x,z):
        h=s.bvh.ray_cast(Vector((x,-.5,z)),Vector((0,1,0))); return h[0].y if h[0] else -.10
    def tubo(s,n,m,k,seg=8): # malla de tubo con k anillos
        F=A([(i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j) for i in range(k-1) for j in range(seg)]+[]); o=s.nuevo(n,np.random.rand(k*seg,3),F,m); return o
    def v_tubo(s,P,r,seg=8,plano=1.,cierra=False):
        P=np.asarray(P,float); r=np.broadcast_to(r,len(P)); T=np.gradient(P,axis=0) if not cierra else np.roll(P,-1,0)-np.roll(P,1,0)
        if cierra: T[0]=T[-1]=P[1]-P[-2]
        T/=np.linalg.norm(T,axis=1)[:,None]; U=np.cross(T,A([0,1,0])); U/=np.maximum(np.linalg.norm(U,axis=1),1e-6)[:,None]; V=np.cross(T,U); a=np.linspace(0,2*np.pi,seg,endpoint=False); return (P[:,None]+r[:,None,None]*(np.cos(a)[None,:,None]*U[:,None]+plano*np.sin(a)[None,:,None]*V[:,None])).reshape(-1,3)
    def cara_obj(s,M):
        # ojos (rígidos) y párpados
        import bmesh
        for sg,n in ((1,'L'),(-1,'R')):
            bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=64,v_segments=40,radius=PJ.RE); me=bpy.data.meshes.new('ojo'); bm.to_mesh(me); bm.free(); o=obj('ojo'+n,me,M['ojo'],smooth=False); me.shade_smooth(); s.o['ojo'+n]=o
            u=np.linspace(0,math.pi,40); w=np.linspace(0,math.pi,24); g=A([[(math.cos(a)*1,-math.sin(a)*math.cos(b),math.sin(a)*math.sin(b)) for b in w] for a in u]); F=A([(i*24+j,(i+1)*24+j,(i+1)*24+j+1,i*24+j+1) for i in range(39) for j in range(23)])
            s.capa=g.reshape(-1,3)
            for q in ('ps','pi'): s.o[q+n]=s.nuevo(q+n,s.capa*.047,F,M['parpado'])
            s.o['pe'+n]=s.tubo('pe'+n,M['pest'],24); s.o['ce'+n]=s.tubo('ce'+n,M['ceja'],14,10)
        # boca: rejilla
        s.nu,s.nv=61,31; F=A([(i*s.nv+j,(i+1)*s.nv+j,(i+1)*s.nv+j+1,i*s.nv+j+1) for i in range(s.nu-1) for j in range(s.nv-1)]); s.o['boca']=s.nuevo('boca',np.random.rand(s.nu*s.nv,3),F,M['boca']); s.o['labio']=s.tubo('labio',M['labio'],81,10)
        # gafas
        zc=1.364; a=np.linspace(0,2*np.pi,65); P=[]
        def arco(sg): return np.stack([sg*(.0575+.0515*np.cos(a)),-.159+.10*np.abs(.0575+.0515*np.cos(a))**1.5*1.9-.0,zc+.0475*np.sin(a)],1)
        s.gaf=[s.v_tubo(arco(1),.0036,cierra=True),s.v_tubo(arco(-1),.0036,cierra=True),s.v_tubo([(x,-.1595-.004*(1-(x/.008)**2),zc+.010+.003*(1-(x/.008)**2)) for x in np.linspace(-.008,.008,9)],.0036)]
        for sg in (1,-1): s.gaf.append(s.v_tubo([(sg*.108,-.124,zc+.008),(sg*.130,-.110,zc+.012),(sg*.146,-.070,zc+.014),(sg*.155,-.02,zc+.014),(sg*.160,.018,zc+.012),(sg*.158,.045,zc-.002),(sg*.150,.062,zc-.025)],.0036))
        s.gk=[65,65,9,7,7]; s.o['gaf']=[s.tubo(f'gaf{i}',M['mont'],k) for i,k in enumerate(s.gk)]
        s.o['cor']=[s.tubo(f'cor{i}',M['cord'],16) for i in range(2)]
        # mapa de profundidad de la cara para boca y cejas
        s.mx=np.linspace(-.13,.13,53); s.mz=np.linspace(1.17,1.52,71); s.Y=A([[s.ysup(x,z) for z in s.mz] for x in s.mx])
        from scipy.ndimage import gaussian_filter; s.Y=gaussian_filter(s.Y,1.0)
        from scipy.interpolate import RegularGridInterpolator; s.fy=RegularGridInterpolator((s.mx,s.mz),s.Y,bounds_error=False,fill_value=None)
    def bones(s): 
        s.dedo_w=s.D['man_w']
    def v_mano(s,cu,sg,ESC=1.10):
        v=s.D['man_v']; T=[(np.eye(3),np.zeros(3))]
        for k,(a,d,l,r) in enumerate(PJ.DED):
            if k<4: ang=cu[3*k:3*k+3]; eje=nor(np.cross(A([0,0,-1.]),d))*-1; eje=nor(np.cross(d,A([0,0,-1.]))); Rb=np.eye(3)
            else:   # pulgar: apertura/cierre alrededor de Z más flexión hacia la palma
                ang=cu[12:15]; Rb=Rot.from_rotvec(math.radians(cu[15])*nor(A([.25,.55,.5]))).as_matrix(); eje=nor(np.cross(d,nor(A([.35,.75,-.55]))))
            R=Rb; p=a.copy()
            for j in range(3):
                R=R@Rot.from_rotvec(math.radians(ang[j])*eje).as_matrix(); o=a+d*sum(l[:j]); T.append((R,p-R@o)); p=p+R@d*l[j]
        R=np.stack([t[0] for t in T]); q=np.stack([t[1] for t in T]); W=s.D['man_w']; V=np.einsum('vb,bij,vj->vi',W,R,v)+W@q; return V*ESC*A([1,sg,1])
    def verts(s,P):
        """dict objeto -> vértices en coordenadas del mundo"""
        D=s.D; V={}
        # sudadera
        ps,Rs=P['col']; o=np.stack([A([0,0,.74+.36*k/(PJ.NS-1)]) for k in range(PJ.NS)]); R=[Rs]; q=[ps-np.einsum('bij,bj->bi',Rs,o)]
        for sg in (1,-1):
            S,E,W,Rh,cu=P['br'][sg]; d0=PJ.AD*A([sg,1,1]); c,Q,sm=miembro(S,E,W,d0,P['Rc'],PJ.L1,PJ.L2,PJ.NA,.055); r0=PJ.SH*A([sg,1,1])+sm[:,None]*d0; R.append(Q); q.append(c-np.einsum('bij,bj->bi',Q,r0))
            V['man'+('L' if sg>0 else 'R')]=s.v_mano(cu,sg)@Rh.T+W
        R=np.concatenate(R); q=np.concatenate(q); W=D['sud_w']; V['sud']=np.einsum('vb,bij,vj->vi',W,R,D['sud_v'],optimize=True)+W@q
        # pantalón
        R=[P['Rp'][None]]; q=[(P['pel']-P['Rp']@A([0,0,PJ.HIP]))[None]]
        for sg in (1,-1):
            H,K,a,Rf,Ry,dob=P['pi'][sg]; d0=A([0,0,-1.]); c,Q,sm=miembro(H,K,a,d0,P['Rp'],PJ.LEG1,PJ.LEG2,PJ.NL,.07); r0=A([sg*PJ.HX,0,PJ.HIP])+sm[:,None]*d0; R.append(Q); q.append(c-np.einsum('bij,bj->bi',Q,r0))
            n='L' if sg>0 else 'R'; pv=A([0,-.118,-.070])
            for k in ('zap','sue'):       # la puntera se dobla cuando el talón sube
                v=D[k+'_v']; u=np.clip((-v[:,1]-.095)/.045,0,1)[:,None]; Rt=Rot.from_euler('x',-dob,degrees=True).as_matrix(); V[k+n]=(v+((v-pv)@Rt.T+pv-v)*u)@Rf.T+a
        R=np.concatenate(R); q=np.concatenate(q); W=D['pan_w']; V['pan']=np.einsum('vb,bij,vj->vi',W,R,D['pan_v'],optimize=True)+W@q
        # cabeza
        Rh=P['Rh']; cu=P['cuello']; Tc=lambda v: (v-PJ.NECK)@Rh.T+cu; F=P['cara']; ab=F['abre']; v=D['cab_v'].copy(); J=np.clip((1.262-v[:,2])/.035,0,1)*np.clip((-v[:,1]+.02)/.08,0,1)*np.clip((v[:,2]-1.165)/.03,0,1); v[:,2]-=J*ab*.013
        w=D['cab_w'][:,None]; V['cab']=Tc(v)*w+((v-A([0,0,1.10]))@P['Rc'].T+P['pecho']([0,0,1.10]))*(1-w); V['pel']=Tc(D['pel_v'])
        # ojos, párpados, pestañas y cejas
        s.rig={}
        for sg,n in ((1,'L'),(-1,'R')):
            e=PJ.EYE*A([sg,1,1]); yw,pt=P['ojo']; Rl=Rot.from_euler('zx',[yw,0],degrees=True).as_matrix()@Rot.from_euler('x',-pt,degrees=True).as_matrix(); s.rig['ojo'+n]=(Tc(e[None])[0],Rh@Rl)
            ar=(33*F['ojos']+.45*pt)*(1-F['parp'])-14*F['parp']; ab_=(-30+.25*pt-3*(F['ojos']-1)*10+6*F['sonrie'])*(1-F['parp'])-15*F['parp']; ti=Rot.from_euler('y',sg*4,degrees=True).as_matrix()
            up=Rot.from_euler('x',-ar,degrees=True).as_matrix(); cp=s.capa*.0470; V['ps'+n]=Tc((cp@up.T)@ti.T+e)                    # media esfera de arriba girada
            lo=Rot.from_euler('x',-ab_,degrees=True).as_matrix(); V['pi'+n]=Tc(((cp*A([1,1,-1]))@lo.T)@ti.T+e)
            u=np.linspace(math.radians(18),math.radians(162),24); V['pe'+n]=Tc((np.stack([np.cos(u),-np.sin(u),0*u],1)*.0477@up.T)@ti.T+e) if False else Tc(s.v_tubo((np.stack([np.cos(u),-np.sin(u),0*u],1)*.0478@up.T)@ti.T+e,.0021*np.sin(np.linspace(.25,math.pi-.25,24))**.5))
            x=np.linspace(.020,.098,14); z=1.437+F['ceja']*.013+.011*np.sin(.75+(x-.02)/.078*2.0)-.004; X=x*sg; yy=s.fy(np.stack([X,z],1))-.004; V['ce'+n]=Tc(s.v_tubo(np.stack([X,yy,z],1),.0085*np.sin(np.linspace(.10,math.pi-.06,14))**.7,10,.55))
        # boca
        w=.023+.023*F['ancho']+.006*F['sonrie']*(1-ab*.4); op=.0022+.043*ab; so=.017*F['sonrie']*(1-.45*min(1,ab)); z0=1.258; u=np.linspace(-1,1,s.nu); k=np.maximum(1-u*u,0); zt=z0+so*u*u*1.1-so*.45+op*.34*k**.75; zb=z0+so*u*u*1.1-so*.45-op*.66*k**.62; vv=np.linspace(0,1,s.nv)
        X=np.repeat(u*w,s.nv); Z=(zt[:,None]+(zb-zt)[:,None]*vv[None]).ravel(); Y=s.fy(np.stack([X,Z],1))-.0022; V['boca']=Tc(np.stack([X,Y,Z],1)); dt=(zt[:,None]-Z.reshape(s.nu,s.nv)).ravel(); db=(Z.reshape(s.nu,s.nv)-zb[:,None]).ravel(); U=np.repeat(u,s.nv)
        inn,di,le=A(hexc('#3A0A10')[:3]),A(hexc('#FFFDF6')[:3]),A(hexc('#D4545A')[:3]); lz=np.clip(1-((U/.62)**2+(db/max(.0135*ab*1.3,1e-4))**2),0,.25)*4; c=inn+(le-inn)*lz[:,None]; te=np.clip((.0098-dt)/.0012,0,1)*np.clip((.90-np.abs(U))/.05,0,1)*min(1,ab*6); c=c+(di-c)*te[:,None]; s.col_boca=c
        cx=np.concatenate([u*w,(u*w)[::-1]]); cz=np.concatenate([zt,zb[::-1]]); ii=np.linspace(0,len(cx)-1,81); cx,cz=np.interp(ii,np.arange(len(cx)),cx),np.interp(ii,np.arange(len(cz)),cz); cx[-1],cz[-1]=cx[0],cz[0]; V['labio']=Tc(s.v_tubo(np.stack([cx,s.fy(np.stack([cx,cz],1))-.0012,cz],1),.0025,10,.8,True))
        for i,g in enumerate(s.gaf): V[('gaf',i)]=Tc(g)
        # cordones de la capucha (cuelgan del pecho)
        Rc=P['Rc']; pe=P['pecho']
        for i,sg in enumerate((1,-1)):
            z=np.linspace(1.128,1.035,16); q=np.stack([sg*(.036+.006*np.sin(np.linspace(0,2,16))),-.088-.035*np.sin(np.linspace(.3,1.5,16)),z],1); 
            q[:,1]=[min(a,s_ -.003) for a,s_ in zip(q[:,1],s.ypecho(sg))]; V[('cor',i)]=(s.v_tubo(q,A([.0036]*13+[.0052]*3))-A([0,0,1.10]))@Rc.T+top(P)
        return V
    def ypecho(s,sg):
        if not hasattr(s,'_yp'):
            b=BVHTree.FromPolygons(s.D['sud_v'].tolist(),s.D['sud_f'].tolist()); s._yp={}
            for g in (1,-1):
                L=[]
                for z in np.linspace(1.128,1.035,16): h=b.ray_cast(Vector((g*.038,-.5,z)),Vector((0,1,0))); L.append(h[0].y if h[0] else -.09)
                s._yp[g]=L
        return s._yp[sg]
    def objeto(s,k): return s.o[k[0]][k[1]] if isinstance(k,tuple) else s.o[k]
def top(P): return P['pecho']([0,0,1.10])
