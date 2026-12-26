# Motor de gasolina de 4 cilindros en línea, abierto por delante (corte y=0), por código en Blender.
# Eje del cigüeñal = X, cámara mirando hacia +Y. Orden de encendido 1-3-4-2; el árbol de levas gira a la mitad.
import bpy, bmesh, math, numpy as np
from mathutils import Vector, Matrix, Euler
XC=[-.66,-.22,.22,.66]; OFF=[180,0,360,540]          # desfase de cada cilindro respecto al 2 (grados de cigüeñal)
ZC=.58; RM=.14; LB=.44; ZCAM=1.725; RP=.163; ZHEAD=1.30
def hexc(h,a=1):
    h=h.lstrip('#'); c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(((x+.055)/1.055)**2.4 if x>.04045 else x/12.92 for x in c)+(a,)
def mat(n,color,rough=.5,metal=0.,coat=0.,bump=0.,bscale=60.,var=0.,hl=False):
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=hexc(color); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.12
    if bump or var:
        tc=nt.nodes.new('ShaderNodeTexCoord'); no=nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=bscale; no.inputs['Detail'].default_value=4
        nt.links.new(tc.outputs['Object'],no.inputs['Vector'])
        if bump:
            bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.004
            nt.links.new(no.outputs['Fac'],bp.inputs['Height']); nt.links.new(bp.outputs['Normal'],b.inputs['Normal'])
        if var:
            n2=nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=9; n2.inputs['Detail'].default_value=5
            mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value=.3; mr.inputs['From Max'].default_value=.7
            mr.inputs['To Min'].default_value=max(.03,rough-var); mr.inputs['To Max'].default_value=rough+var
            nt.links.new(tc.outputs['Object'],n2.inputs['Vector']); nt.links.new(n2.outputs['Fac'],mr.inputs['Value']); nt.links.new(mr.outputs['Result'],b.inputs['Roughness'])
    b.inputs['Emission Color'].default_value=hexc('#FF7A12'); b.inputs['Emission Strength'].default_value=0
    m['base']=list(hexc(color)); m['metal']=metal
    return m
def resalta(m,k):
    """k 0..1: la pieza pasa a naranja encendido."""
    b=m.node_tree.nodes['Principled BSDF']; c=m['base']; h=hexc('#FF6A00')
    b.inputs['Base Color'].default_value=tuple(c[i]*(1-k)+h[i]*k for i in range(3))+(1,)
    b.inputs['Metallic'].default_value=m['metal']*(1-.75*k); b.inputs['Emission Strength'].default_value=.75*k
def obj(n,me,m,parent=None,smooth=True,ang=35):
    o=bpy.data.objects.new(n,me); bpy.context.scene.collection.objects.link(o)
    if m: me.materials.append(m)
    if smooth:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(ang))
    if parent: o.parent=parent
    return o
def from_bm(n,bm,m,**k):
    me=bpy.data.meshes.new(n); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); return obj(n,me,m,**k)
def caja(n,x,y,z,m,bv=0,**k):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1)
    for v in bm.verts: v.co=Vector(((x[0]+x[1])/2+v.co.x*(x[1]-x[0]),(y[0]+y[1])/2+v.co.y*(y[1]-y[0]),(z[0]+z[1])/2+v.co.z*(z[1]-z[0])))
    if bv: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bv,segments=3,affect='EDGES',profile=.5)
    return from_bm(n,bm,m,**k)
def torno(n,prof,m,eje='Z',seg=64,**k):
    """prof: [(r,h)] cerrado por los polos si r=0."""
    bm=bmesh.new(); rings=[]
    for r,h in prof:
        if r<1e-6: rings.append([bm.verts.new((0,0,h))])
        else: rings.append([bm.verts.new((r*math.cos(2*math.pi*i/seg),r*math.sin(2*math.pi*i/seg),h)) for i in range(seg)])
    for a,b in zip(rings,rings[1:]):
        for i in range(seg):
            j=(i+1)%seg
            if len(a)==1 and len(b)==1: continue
            f=[a[0],b[i],b[j]] if len(a)==1 else ([a[i],a[j],b[0]] if len(b)==1 else [a[i],a[j],b[j],b[i]])
            bm.faces.new(f)
    if eje=='X': bmesh.ops.transform(bm,matrix=Matrix.Rotation(math.pi/2,4,'Y'),verts=bm.verts)
    return from_bm(n,bm,m,**k)
def placa(n,poly,x0,x1,m,bv=.004,**k):
    """Extruye en X un polígono en el plano (y,z)."""
    bm=bmesh.new(); vs=[bm.verts.new((x0,y,z)) for y,z in poly]; f=bm.faces.new(vs)
    r=bmesh.ops.extrude_face_region(bm,geom=[f]); bmesh.ops.translate(bm,vec=(x1-x0,0,0),verts=[v for v in r['geom'] if isinstance(v,bmesh.types.BMVert)])
    if bv:
        ed=[e for e in bm.edges if abs(e.verts[0].co.x-e.verts[1].co.x)<1e-6]
        bmesh.ops.bevel(bm,geom=ed,offset=bv,segments=2,affect='EDGES')
    return from_bm(n,bm,m,**k)
def cil(n,p0,p1,r,m=None,seg=48,**k):
    p0,p1=Vector(p0),Vector(p1); d=p1-p0
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=seg,radius1=r,radius2=r,depth=d.length)
    bmesh.ops.transform(bm,matrix=Matrix.Translation((p0+p1)/2)@d.to_track_quat('Z','Y').to_matrix().to_4x4(),verts=bm.verts)
    return from_bm(n,bm,m,**k)
def resta(o,cort,cara=None):
    """Resta objetos y pinta con el material 'cara' las caras del corte y=0."""
    bpy.context.view_layer.objects.active=o
    for c in cort:
        md=o.modifiers.new('b','BOOLEAN'); md.operation='DIFFERENCE'; md.solver='EXACT'; md.object=c
        dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear()
        o.data=me; bpy.data.objects.remove(c)
    me=o.data
    while len(me.materials)>1: me.materials.pop(index=len(me.materials)-1)
    me.polygons.foreach_set('material_index',[0]*len(me.polygons))
    if cara:
        me.materials.append(cara)
        for p in me.polygons:
            if p.normal.y<-.99 and abs(p.center.y)<.002: p.material_index=1
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(35)); return o
def une(objs):
    """Une objetos en el primero (mismo material)."""
    bm=bmesh.new()
    for o in objs:
        t=o.data.copy(); t.transform(o.matrix_basis); bm.from_mesh(t); bpy.data.meshes.remove(t)
    o=objs[0]; m=o.data.materials[0]; n=o.name
    for q in objs: bpy.data.objects.remove(q)
    return from_bm(n,bm,m)

def zpin(th):   # th en radianes desde el PMS
    return ZC+RM*math.cos(th)+math.sqrt(LB**2-(RM*math.sin(th))**2)
def ypin(th): return -RM*math.sin(th)     # el cigüeñal gira hacia la cámara al bajar
def levanta(ph,c,w=230):   # alzado de válvula 0..1
    d=(ph-c+360)%720-360; return math.cos(math.pi*d/w)**2 if abs(d)<w/2 else 0.

class Motor:
    def __init__(s):
        M=s.M=dict(
          alu=mat('alu','#9EA6B2',.42,.85,bump=.35,bscale=140,var=.1), corte=mat('corte','#C9D0DE',.5,0,coat=.3),
          acero=mat('acero','#D5D9E0',.2,1.,var=.07), osc=mat('osc','#4A505C',.35,.9,var=.1), camisa=mat('camisa','#C6CCD6',.16,1.),
          tapa=mat('tapa','#1B2C8F',.3,.2,coat=1.,bump=.15,bscale=300), goma=mat('goma','#17181C',.6), laton=mat('laton','#D8A24A',.25,1.),
          base=mat('base','#1A2146',.45,0,coat=.4), aceite=mat('aceite','#C98309',.08,0,coat=1.), muelle=mat('muelle','#C9CED8',.25,1.),
          valA=mat('valA','#7FA9E8',.25,.8), valE=mat('valE','#C98A6A',.3,.8), ceram=mat('ceram','#F6F5EF',.15,0,coat=1.), marca=mat('marca','#FFD23F',.35))
        for k,(c,r,me) in dict(piston=('#D9DDE4',.24,1.),biela=('#B9C0CC',.27,1.),cig=('#C2C8D2',.2,1.),bujia=('#D5D9E0',.2,1.),ceram2=('#F6F5EF',.15,0)).items():
            M['h_'+k]=mat('h_'+k,c,r,me,var=.06 if me else 0)
        s.estatico(); s.moviles()
    def estatico(s):
        M=s.M
        b=caja('bloque',(-.93,.93),(0,.27),(.80,1.29),M['alu'])
        c=[cil('c',(x,0,.7),(x,0,1.4),.173,seg=96) for x in XC]
        for x in XC:                                  # camisas de agua (ranuras junto a cada cilindro)
            for sg in (-1,1):
                if (x,sg) in ((-.66,-1),(.66,1)): c.append(caja('c',(x+sg*.198-.013,x+sg*.198+.013),(-.1,.16),(.95,1.24),None))
        for x in (-.44,0,.44): c.append(caja('c',(x-.013,x+.013),(-.1,.16),(.95,1.24),None))
        resta(b,c,M['corte'])
        for x in XC:
            cam=torno('camisa',[(.1655,.80),(.1755,.80),(.1755,1.29),(.1655,1.29),(.1655,.80)],M['camisa'],seg=128); cam.location.x=x
            k=caja('c',(-1,1),(-1,.0005),(0,2),None); k.location.x=x; resta(cam,[k],M['corte'])
        cr=caja('carter',(-.93,.93),(0,.29),(.30,.80),M['alu']); resta(cr,[caja('c',(-.885,.885),(-.1,.25),(.2,.9),None)]+[cil('c',(-1,0,ZC),(1,0,ZC),.056)],M['corte'])
        for x in (-.44,0,.44):
            p=[(0,.79),(.25,.79),(.25,.36),(.11,.40),(.09,.46),(0,.46)]
            t=placa('apoyo',p,x-.026,x+.026,M['alu'],bv=0); resta(t,[cil('c',(x-.1,0,ZC),(x+.1,0,ZC),.056)],M['corte'])
        for x in (-.907,-.44,0,.44,.907):
            t=torno('casq',[(.05,-.024),(.0575,-.024),(.0575,.024),(.05,.024),(.05,-.024)],M['laton'],eje='X'); t.location=(x,0,ZC)
            k=caja('c',(-1,1),(-1,.0005),(-1,1),None); k.location=(x,0,ZC); resta(t,[k])
        # cárter de aceite
        pa=caja('panaceite',(-.9,.9),(0,.27),(.12,.30),M['osc']); resta(pa,[caja('c',(-.875,.875),(-.1,.245),(.145,.4),None)],M['corte'])
        caja('aceite',(-.874,.874),(.002,.244),(.146,.225),M['aceite'])
        caja('junta',(-.93,.93),(.001,.27),(1.29,1.30),M['laton'])
        for o in [q for q in bpy.data.objects if q.name.startswith('junta')]: resta(o,[cil('c',(x,0,1.2),(x,0,1.4),.173,seg=96) for x in XC])
        # culata
        h=caja('culata',(-.93,.93),(0,.27),(ZHEAD,1.575),M['alu']); c=[]
        for x in XC:
            bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=64,v_segments=32,radius=1)
            bmesh.ops.transform(bm,matrix=Matrix.Translation((x,0,ZHEAD-.002))@Matrix.Diagonal((.166,.166,.066,1)),verts=bm.verts); c.append(from_bm('c',bm,None))
            for sg in (-1,1):
                xx=x+sg*.078
                c.append(cil('c',(xx,0,1.33),(xx,0,1.40),.05)); bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=40,v_segments=20,radius=.05)
                bmesh.ops.translate(bm,vec=(xx,0,1.405),verts=bm.verts); c.append(from_bm('c',bm,None)); c.append(cil('c',(xx,.01,1.41),(xx,.4,1.45),.045))
                c.append(cil('c',(xx,0,1.4),(xx,0,1.7),.013,seg=24))
        resta(h,c,M['corte'])
        for x in XC:
            for sg in (-1,1):
                xx=x+sg*.078
                g=torno('guia',[(.0125,1.47),(.021,1.47),(.021,1.60),(.0125,1.60),(.0125,1.47)],M['laton'],seg=32); g.location.x=xx
        for x in (-.44,0,.44,-.905,.905):
            t=placa('torre',[(0,1.57),(.16,1.57),(.13,1.79),(0,1.79)],x-.024,x+.024,M['alu'],bv=0); resta(t,[cil('c',(x-.1,0,ZCAM),(x+.1,0,ZCAM),.031)],M['corte'])
        # tapa de balancines (mitad trasera)
        pr=[(.27,1.575),(.27,1.80),(.245,1.85),(.19,1.875),(.0,1.875),(.0,1.855),(.185,1.855),(.235,1.835),(.25,1.795),(.25,1.575)]
        o=placa('tapa',pr,-.93,.93,M['tapa'],bv=0)
        caja('tapal',(-.93,-.91),(.0,.26),(1.79,1.86),M['tapa']); caja('tapal',(.91,.93),(0,.26),(1.79,1.86),M['tapa'])
        # peana
        caja('peana',(-1.22,1.22),(-.10,.5),(0,.10),M['base'],bv=.02)
        for x in (-.7,.7): caja('pata',(x-.12,x+.12),(.03,.24),(.095,.125),M['osc'],bv=.004)
        # bujías con su rosca
        ax=Vector((0,-.5,.866)); s.axb=ax
        for i,x in enumerate(XC):
            Mx=Matrix.Translation((x,-.012,1.335))@ax.to_track_quat('Z','Y').to_matrix().to_4x4()
            mm,mc=(M['h_bujia'],M['h_ceram2']) if i==1 else (M['acero'],M['ceram'])
            th=[(.0001,.0),(.004,0),(.004,.012),(.019,.012)]
            for j in range(9): z=.014+j*.0085; th+=[(.0235,z+.002),(.0235,z+.0045),(.0195,z+.0065),(.0195,z+.0085)]
            th+=[(.03,.095),(.03,.102),(.024,.104),(.024,.138),(.021,.142)]
            for o in (torno('buj',th,mm,seg=48),torno('buj',[(.021,.138),(.0215,.15),(.0185,.155)]+[q for j in range(5) for q in ((.0205,.165+j*.021),(.0205,.172+j*.021),(.017,.176+j*.021),(.017,.184+j*.021))]+[(.013,.272),(.009,.275)],mc,seg=48),
                      torno('buj',[(.0085,.272),(.0085,.292),(.012,.294),(.012,.312),(.009,.316),(.0001,.316)],mm,seg=32)): o.matrix_world=Mx
            bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=6,radius1=.040,radius2=.040,depth=.03); bmesh.ops.translate(bm,vec=(0,0,.12),verts=bm.verts)
            bmesh.ops.bevel(bm,geom=bm.edges[:],offset=.003,segments=2,affect='EDGES'); o=from_bm('hex',bm,mm); o.matrix_world=Mx
            o=torno('boss',[(.0245,.03),(.043,.03),(.046,.088),(.043,.094),(.0245,.094),(.0245,.03)],M['alu'],seg=48); o.matrix_world=Mx
            # electrodo de masa
            o=caja('masa',(-.004,.004),(-.013,.004),(-.016,-.011),mm); o.matrix_world=Mx; o=caja('masa',(-.004,.004),(-.017,-.013),(-.016,.014),mm); o.matrix_world=Mx
        s.punta=[Vector((x,-.012,1.335))-ax*.006 for x in XC]
    def moviles(s):
        M=s.M; s.r={}
        # cigüeñal
        P=[]; ejes=[(-1.06,-.735)]+[(XC[i]+.075,XC[i+1]-.075) for i in range(3)]+[(.735,1.02)]
        for a,b in ejes: P.append(cil('cig',(a,0,0),(b,0,0),.0495,M['h_cig'],seg=64))
        for i,x in enumerate(XC):
            sg=1 if i in (1,2) else -1
            P.append(cil('cig',(x-.08,0,sg*RM),(x+.08,0,sg*RM),.048,M['h_cig'],seg=64))
            pol=[(.066*math.cos(a),RM+.066*math.sin(a)) for a in np.linspace(math.radians(5),math.radians(175),18)]
            pol+=[(-.085,.02)]+[(.19*math.cos(a),.19*math.sin(a)) for a in np.linspace(math.radians(200),math.radians(340),28)]+[(.085,.02)]
            pol=[(y*sg,z*sg) for y,z in pol]
            for d in (-1,1): xa=x+d*.052; xb=x+d*.092; P.append(placa('cig',pol,min(xa,xb),max(xa,xb),M['h_cig'],bv=.005))
        s.r['cig']=une(P)
        # volante de inercia con corona dentada
        n=80; pol=[]
        for j in range(n):
            for q,r in ((0,.262),(.3,.278),(.6,.278),(.9,.262)): a=2*math.pi*(j+q)/n; pol.append((r*math.cos(a),r*math.sin(a)))
        v=placa('vol',pol,.985,1.03,M['osc'],bv=0); resta(v,[cil('c',(.9,.15*math.cos(a),.15*math.sin(a)),(1.2,.15*math.cos(a),.15*math.sin(a)),.042) for a in np.arange(6)*math.pi/3])
        w=torno('vol2',[(.0001,1.045),(.085,1.045),(.09,1.04),(.09,1.02)],M['acero'],eje='X'); w2=torno('vol3',[(.215,1.03),(.215,1.036),(.25,1.036),(.25,1.03)],M['acero'],eje='X')
        mk=caja('marcav',(1.028,1.040),(-.014,.014),(.195,.262),M['marca'])
        for o in (v,w,w2,mk): s.r.setdefault('vol',[]).append(o)
        # piñones y correa
        def pin(nm,n,r,m):
            pol=[]
            for j in range(n):
                for q,rr in ((0,r-.009),(.18,r),(.5,r),(.68,r-.009)): a=2*math.pi*(j+q)/n; pol.append((rr*math.cos(a),rr*math.sin(a)))
            o=placa(nm,pol,-1.015,-.955,m,bv=0)
            if n>20: resta(o,[cil('c',(-1.2,.078*math.cos(a),.078*math.sin(a)),(-.8,.078*math.cos(a),.078*math.sin(a)),.028) for a in np.arange(5)*2*math.pi/5])
            return o
        s.r['p1']=pin('p1',18,.07,M['acero']); s.r['p2']=[pin('p2',36,.14,M['osc'])]
        mk=caja('marcac',(-1.022,-1.01),(-.010,.010),(.085,.13),M['marca']); s.r['p2'].append(mk)
        s.correa()
        # pistones, bulones, bielas
        s.r['pis']=[];s.r['bie']=[]
        prof=[(.0001,.066),(.11,.066),(.118,.070),(.158,.070),(RP,.066)]
        for z in (.052,.036,.020): prof+=[(RP,z+.004),(RP-.007,z+.0035),(RP-.007,z-.0035),(RP,z-.004)]
        prof+=[(RP,-.075),(RP-.006,-.085),(.14,-.085),(.14,.0),(.0001,.02)]
        for i,x in enumerate(XC):
            mp,mb=(M['h_piston'],M['h_biela']) if i==1 else (M['acero'],M['osc'])
            p=torno('pis',prof,mp,seg=128); resta(p,[cil('c',(-.3,0,0),(.3,0,0),.030)]); q=cil('bulon',(-.148,0,0),(.148,0,0),.029,M['laton']); s.r['pis'].append((p,q))
            # aros
            for z in (.052,.036,.020): t=torno('aro',[(RP-.006,z-.003),(RP+.0015,z-.003),(RP+.0015,z+.003),(RP-.006,z+.003)],M['osc'],seg=128); s.r['pis'][-1]+=(t,)
            # biela: ojo del bulón en el origen, cabeza en z=-LB
            def ani(cz,ri,ro,hx):
                a=np.linspace(0,2*math.pi,48,endpoint=False); o=placa('bie',[(ro*math.cos(k),cz+ro*math.sin(k)) for k in a],-hx,hx,mb,bv=.004)
                return resta(o,[cil('c',(-.2,0,cz),(.2,0,cz),ri)])
            c1=ani(0,.0295,.052,.036); c2=ani(-LB,.049,.082,.040)
            al=placa('bie',[(-.030,-.03),(.030,-.03),(.052,-LB+.06),(-.052,-LB+.06)],-.026,.026,mb,bv=.004)
            resta(al,[placa('c',[(-.016,-.06),(.016,-.06),(.034,-LB+.085),(-.034,-LB+.085)],sg*.012,sg*.05,None,bv=0) for sg in (-1,1)])
            tor=[cil('bie',(0,sy*.077,-LB-.055),(0,sy*.077,-LB+.055),.015,mb,seg=24) for sy in (-1,1)]
            s.r['bie'].append(une([c1,c2,al]+tor))
        # árbol de levas y válvulas
        P=[cil('lev',(-1.02,0,0),(.94,0,0),.029,M['acero'],seg=48)]; s.r['val']=[]
        for i,x in enumerate(XC):
            for sg,cen,mv in ((-1,450,M['valA']),(1,270,M['valE'])):
                xx=x+sg*.078
                pol=[]
                for a in np.linspace(0,2*math.pi,72,endpoint=False):
                    # en el giro del árbol, el punto que mira abajo con fase ph da el alzado levanta(ph)
                    ph=math.degrees(a)*2; r=.035+.036*levanta(ph,cen); base=-math.pi/2; ang=base-a-math.radians(OFF[i]/2)*1
                    pol.append((r*math.cos(ang),r*math.sin(ang)))
                P.append(placa('lev',pol,xx-.021,xx+.021,M['acero'],bv=.002))
                v=torno('val',[(.0001,0),(.052,0),(.056,.006),(.056,.010),(.03,.026),(.013,.05),(.0108,.075),(.0108,.332),(.0095,.335),(.0001,.335)],mv,seg=48)
                t=torno('plat',[(.0001,.318),(.034,.318),(.036,.314),(.036,.306),(.012,.300)],M['osc'],seg=40)
                s.r['val'].append((v,t,s.muelle(xx),xx,i,cen))
        s.r['lev']=une(P)
        s.llamas()
    def muelle(s,xx):
        n=160; R=.028; r=.0045; vu=7; S=8
        a=np.linspace(0,2*np.pi*vu,n); s.mu=(n,S,R,r,a)
        me=bpy.data.meshes.new('mue'); F=[(i*S+j,i*S+(j+1)%S,(i+1)*S+(j+1)%S,(i+1)*S+j) for i in range(n-1) for j in range(S)]
        me.from_pydata(s.v_muelle(.075).tolist(),[],F); o=obj('mue',me,s.M['muelle'],smooth=False); me.shade_smooth(); o.location=(xx,0,1.578); return o
    def v_muelle(s,h):
        n,S,R,r,a=s.mu; b=np.linspace(0,2*np.pi,S,endpoint=False)
        rr=R+r*np.cos(b)[None]; return np.stack([rr*np.cos(a)[:,None],rr*np.sin(a)[:,None],np.broadcast_to((h*np.linspace(.03,.97,n))[:,None],(n,S))+r*np.sin(b)[None]],-1).reshape(-1,3)
    def correa(s):
        # recorrido: tangentes exteriores entre piñón pequeño (abajo) y grande (arriba)
        r1,r2=.071,.141; d=ZCAM-ZC; al=math.asin((r2-r1)/d); pts=[]
        for a in np.linspace(math.pi-al*-1,2*math.pi-al*1,40): pts.append((r1*math.cos(a),ZC+r1*math.sin(a)))
        for a in np.linspace(-al,math.pi+al,60): pts.append((r2*math.cos(a),ZCAM+r2*math.sin(a)))
        P=np.array(pts+[pts[0]]); L=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; s.LC=L[-1]
        nd=int(round(L[-1]/(2*math.pi*.07/18))); s.nd=nd; N=nd*8
        s.cP,s.cL,s.cN=P,L,N
        F=[]; 
        for i in range(N):
            j=(i+1)%N; 
            for q in range(4): F.append((i*4+q,j*4+q,j*4+(q+1)%4,i*4+(q+1)%4))
        me=bpy.data.meshes.new('correa'); me.from_pydata(s.v_correa(0).tolist(),[],F); s.r['correa']=obj('correa',me,s.M['goma'],ang=30)
    def v_correa(s,desp):
        N=s.cN; u=np.arange(N)/N*s.LC; f=lambda q: np.stack([np.interp(q%s.LC,s.cL,s.cP[:,0]),np.interp(q%s.LC,s.cL,s.cP[:,1])],-1)
        p=f(u+desp); t=f(u+desp+.003)-f(u+desp-.003); t/=np.linalg.norm(t,axis=1)[:,None]; nn=np.stack([t[:,1],-t[:,0]],-1)
        di=np.where((np.arange(N)%8)<4,-.007,0.)[:,None]; a=p+nn*di; b=p+nn*.006; x0,x1=-1.010,-.960
        v=np.empty((N,4,3)); 
        for q,(pp,xx) in enumerate(((a,x0),(b,x0),(b,x1),(a,x1))): v[:,q,0]=xx; v[:,q,1:]=pp
        return v.reshape(-1,3)
    # ---------------- fuego, chispa y gotitas
    def llamas(s):
        m=bpy.data.materials.new('fuego'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); L=nt.links.new; N=nt.nodes.new
        out=N('ShaderNodeOutputMaterial'); mix=N('ShaderNodeMixShader'); em=N('ShaderNodeEmission'); tr=N('ShaderNodeBsdfTransparent'); lw=N('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value=.45
        tc=N('ShaderNodeTexCoord'); no=N('ShaderNodeTexNoise'); no.noise_dimensions='4D'; no.inputs['Scale'].default_value=9; no.inputs['Detail'].default_value=2; no.inputs['Distortion'].default_value=1.8
        cr=N('ShaderNodeValToRGB'); e=cr.color_ramp.elements; e[0].position=.35; e[0].color=hexc('#E82400'); e[1].position=.70; e[1].color=hexc('#FFD24A'); q=cr.color_ramp.elements.new(.5); q.color=hexc('#FF7A08')
        L(tc.outputs['Object'],no.inputs['Vector']); L(no.outputs['Fac'],cr.inputs['Fac']); L(cr.outputs['Color'],em.inputs['Color']); em.inputs["Strength"].default_value=2.3
        oi=N('ShaderNodeObjectInfo'); mu=N('ShaderNodeMath'); mu.operation='MULTIPLY'; iv=N('ShaderNodeMath'); iv.operation='SUBTRACT'; iv.inputs[0].default_value=1.
        L(lw.outputs['Facing'],iv.inputs[1]); L(iv.outputs[0],mu.inputs[0]); L(oi.outputs['Alpha'],mu.inputs[1]); L(mu.outputs[0],mix.inputs['Fac']); L(tr.outputs[0],mix.inputs[1]); L(em.outputs[0],mix.inputs[2]); L(mix.outputs[0],out.inputs['Surface'])
        s.ruido=no.inputs['W']; s.r['fue']=[]
        bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=5,radius=1); me=bpy.data.meshes.new('ll'); bm.to_mesh(me); bm.free(); s.dirs=np.array([v.co[:] for v in me.vertices]); bpy.data.meshes.remove(me)
        for i,x in enumerate(XC):
            bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=5,radius=1); o=from_bm('fuego',bm,m,ang=180); o.location.x=x
            l=bpy.data.lights.new('lf','POINT'); l.color=(1,.5,.15); l.shadow_soft_size=.06; lo=bpy.data.objects.new('lf',l); bpy.context.scene.collection.objects.link(lo); lo.location=(x,-.12,1.26)
            s.r['fue'].append((o,lo))
        mc=bpy.data.materials.new('chispa'); mc.use_nodes=True; nt=mc.node_tree; nt.nodes.clear(); o_=nt.nodes.new('ShaderNodeOutputMaterial'); e_=nt.nodes.new('ShaderNodeEmission'); e_.inputs['Color'].default_value=hexc('#A9D4FF'); e_.inputs['Strength'].default_value=45; nt.links.new(e_.outputs[0],o_.inputs['Surface'])
        n=6; S=5; me=bpy.data.meshes.new('chi'); F=[]; R=14
        for r in range(R):
            for i in range(n-1):
                for j in range(S): b=r*n*S; F.append((b+i*S+j,b+i*S+(j+1)%S,b+(i+1)*S+(j+1)%S,b+(i+1)*S+j))
        me.from_pydata([(0,0,0)]*(R*n*S),[],F); s.chi=(R,n,S); s.r['chi']=obj('chi',me,mc,smooth=False); s.r['chi'].location=s.punta[1]
        l=bpy.data.lights.new('lc','POINT'); l.color=(.6,.8,1); l.shadow_soft_size=.02; s.r['lchi']=bpy.data.objects.new('lc',l); bpy.context.scene.collection.objects.link(s.r['lchi']); s.r['lchi'].location=s.punta[1]+Vector((0,-.05,-.01))
        mg=mat('gota','#5FB4FF',.1,0,coat=1.); mg.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=hexc('#3C9BFF'); mg.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=1.2
        ma=mat('gotag','#FFC02E',.1,0,coat=1.); ma.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=hexc('#FFB000'); ma.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=1.2
        rg=np.random.default_rng(3); s.r['got']=[]
        for j in range(70):
            bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1); o=from_bm('gota',bm,ma if j%3==0 else mg,ang=180)
            s.r['got'].append((o,.14*math.sqrt(rg.random()),rg.random()*2*math.pi,rg.random(),rg.random()*6.28,.0055+.003*rg.random()))
    # ---------------- estado en un instante
    def estado(s,T,th,fuego,chispa,gotas,brillo):
        """Devuelve [(obj, matriz o None, vertices o None, props)] para el instante T con el cigüeñal en th grados (0 = explosión del cilindro 2)."""
        R=[]; t=math.radians(th); rc=Matrix.Translation((0,0,ZC))@Matrix.Rotation(t,4,'X')
        R.append((s.r['cig'],rc,None)); [R.append((o,rc,None)) for o in s.r['vol']]; R.append((s.r['p1'],rc,None))
        rl=Matrix.Translation((0,0,ZCAM))@Matrix.Rotation(t/2,4,'X'); R.append((s.r['lev'],rl,None)); [R.append((o,rl,None)) for o in s.r['p2']]
        R.append((s.r['correa'],None,s.v_correa(-t*.07)))
        for i,x in enumerate(XC):
            a=math.radians(th-OFF[i]); z=zpin(a); mp=Matrix.Translation((x,0,z))
            for o in s.r['pis'][i]: R.append((o,mp,None))
            be=math.atan2(ypin(a),z-(ZC+RM*math.cos(a)))      # la cabeza de la biela sigue la muñequilla
            R.append((s.r['bie'][i],mp@Matrix.Rotation(be,4,'X') ,None))
            f=fuego[i]; o,lo=s.r['fue'][i]; crown=z+.072; top=ZHEAD+.05
            if f[0]>.001:
                c=np.array([0,-.012,min(1.325,top)]); v=c+s.dirs*f[1]*np.array([1,1,.75]); rr=np.hypot(v[:,0],v[:,1]); k=np.minimum(1,.158/np.maximum(rr,1e-6)); v[:,0]*=k; v[:,1]*=k
                dome=ZHEAD+.058*np.sqrt(np.clip(1-(np.hypot(v[:,0],v[:,1])/.166)**2,0,1)); v[:,2]=np.clip(v[:,2],crown,np.maximum(dome,crown+.001))
            else: v=s.dirs*1e-4+np.array([0,.2,1.32])
            R.append((o,None,v))
        for v,p,mu,xx,i,cen in s.r['val']:
            l=.036*levanta((th-OFF[i])%720,cen); mv=Matrix.Translation((xx,0,1.351-l)); R+= [(v,mv,None),(p,mv,None),(mu,None,s.v_muelle(.078-l))]
        # chispa: rayitos que cambian cada fotograma
        Rn,n,S=s.chi; rg=np.random.default_rng(int(T*30)+7); V=np.zeros((Rn,n,S,3))
        if chispa>.01:
            for r in range(Rn):
                d=rg.normal(size=3); d/=np.linalg.norm(d); d[1]-=.5; ln=(.02+.05*rg.random())*chispa; p=np.zeros(3); u=np.cross(d,[.3,.5,.8]); u/=np.linalg.norm(u); w=np.cross(d,u); w/=np.linalg.norm(w)
                for k in range(n):
                    rad=.0022*(1-k/(n-1))+.0003
                    for j in range(S): V[r,k,j]=p+rad*(u*math.cos(6.283*j/S)+w*math.sin(6.283*j/S))
                    p=p+d*ln/n+rg.normal(size=3)*.004
        R.append((s.r['chi'],None,V.reshape(-1,3)))
        z=zpin(t)+.075
        for o,r,a,h,f,ra in s.r['got']:
            p=(XC[1]+r*math.cos(a+T*.5),r*math.sin(a+T*.5)*.9,z+.012+(ZHEAD+.02-z)*(.5+.45*math.sin(f+T*1.3)) if ZHEAD+.02-z>.0 else z)
            R.append((o,Matrix.Translation(p)@Matrix.Scale(max(1e-4,ra*gotas),4),None))
        return R
    def luces(s,T,fuego,chispa,brillo):
        for i,(o,lo) in enumerate(s.r['fue']): o.color=(1,1,1,min(1,fuego[i][0])); lo.data.energy=22*fuego[i][0]
        s.r['lchi'].data.energy=14*chispa; s.ruido.default_value=T*1.6
        for k in ('piston','biela','cig'): resalta(s.M['h_'+k],brillo.get(k,0))
        resalta(s.M['h_bujia'],brillo.get('bujia',0)); resalta(s.M['h_ceram2'],brillo.get('bujia',0)*.55)
