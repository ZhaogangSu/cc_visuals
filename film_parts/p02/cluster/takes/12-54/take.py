
import bpy,sys,os,math,random
from mathutils import Vector,Matrix,Euler,Quaternion
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(HERE,'..','..','lib'));import p02,bench_p02 as Q
D=bpy.data;S=bpy.context.scene;FPS=30;sm=p02.sm;R=random.Random(1214)
T=p02.times('12-54');n=T['frames'];END=n/FPS;p02.setup(n)
EV=T['events'];ORD=[EV['off%d'%i] for i in(1,2,3,4)];LAND=EV['静'];o1,o2,o3,o4=ORD
OFF=ORD[::-1]
LV=[1.,.62,.36,.17,.05]
def noise(t):
    a=LV[0]
    for i in range(4): a+=(LV[i+1]-LV[i])*sm((t-ORD[i])/.3)
    return a*(1-sm((t-LAND+.25)/.25))
def curves(id_):
    ad=id_.animation_data;return [fc for l in ad.action.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves] if ad and ad.action else []
def interp(id_,mode):
    for fc in curves(id_):
        for k in fc.keyframe_points:k.interpolation=mode
def link(o,parent=None):
    S.collection.objects.link(o)
    if parent: o.parent=parent
    return o
def mat(name,col=(.8,.8,.8,1),rough=.5,em=None,es=0.,metal=0.):
    m=D.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=col;b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    if em: b.inputs['Emission Color'].default_value=em;b.inputs['Emission Strength'].default_value=es
    return m

OLD=[]
for o in S.objects:
    if o.type not in('MESH','CURVE') : continue
    c=o.matrix_world@(sum((Vector(b) for b in o.bound_box),Vector())/8)
    if 1.95<c.x<2.85 and 4.55<c.y<6.9 and .87<c.z<1.25: OLD.append(o)
for o in OLD: o.hide_render=o.hide_viewport=True
b3=D.objects['不锈钢案板3'];b3.hide_render=b3.hide_viewport=False;b3.location+=Vector((-.018,.16,-.050));b3.data=b3.data.copy();dk=mat('旧架子',(.05,.052,.05,1),.7,metal=.3)
for i in range(len(b3.data.materials)): b3.data.materials[i]=dk
LOC=Vector((2.75,5.18,.8815));A=Q.load(loc=LOC);BM=[m.name for o in D.collections['BENCH'].objects if hasattr(o.data,'materials') for m in o.data.materials if m]
MW=A.matrix_world.copy();WP=lambda x,y,z=0.:MW@Vector((x,y,z))
b2=D.objects['案板台面'].copy();D.collections['BENCH'].objects.link(b2);b2.location.x+=1.104;b2.rotation_euler.z+=math.radians(.25)
m1=Q.machine();MS=[m1,Q.clone(m1,(.389,.209,0),math.radians(-5)),Q.clone(m1,(.742,.160,0),math.radians(4.5)),Q.clone(m1,(1.112,.212,0),math.radians(-2.5))];m1.root.rotation_euler.z=math.radians(2)
BASE=[212,87,341,53]
for i,m in enumerate(MS[1:]):
    for o in m.get('胶带_')+(m.get('贴纸_') if i!=1 else []): o.hide_render=True
for i,m in enumerate(MS):
    m.one('计数屏_光').data.energy*=2.5
    Q.count(m,[(0,BASE[i]),(OFF[i],BASE[i]+int(16*OFF[i])),(OFF[i]+.10,None)])
    Q.run(m,0,OFF[i],n,seed=i+1,amp=.0004)
    k=m.one('按键_START');z=k.location.copy();nl=k.rotation_euler.to_matrix()@Vector((0,0,1))
    for t,d in((OFF[i]-.16,0),(OFF[i]-.05,.0022),(OFF[i]+.12,.0022),(OFF[i]+.22,0)): k.location=z-nl*d;k.keyframe_insert('location',frame=1+t*FPS)
    q=m.one('进钞沓');s0=q.scale.copy()
    for t,v in((0,1.6 if i==0 else 1.1),(OFF[i],1.1 if i==0 else .3)): q.scale=(s0.x,s0.y,s0.z*v);q.keyframe_insert('scale',frame=1+t*FPS)
    interp(q,'LINEAR')
PEN=next(o for o in D.collections['BENCH'].objects if o.name.startswith('圆珠笔'));PEN.location+=Vector((-.180,.012,.0065))
Q.shake(PEN.name,[(0,.00022),(o1,.00016),(o2,.0001),(o3,.00005),(LAND-.1,0.),(END,0.)],n)

CUPO=D.objects['纸杯'];D.objects['纸杯水面'].hide_render=True;WL=.0838;CUPO.location.x-=.022;cup0=CUPO.location.copy()
rs=sorted((math.hypot(v.co.x,v.co.y),v.co.z) for v in CUPO.data.vertices if abs(v.co.z-WL)<.009);lo=[v for v in CUPO.data.vertices if v.co.z>.02]
prof_={}
for v in lo: z=round(v.co.z,4);prof_[z]=min(prof_.get(z,9),math.hypot(v.co.x,v.co.y))
zz=sorted(prof_);za=max([z for z in zz if z<=WL] or zz[:1]);zb=min([z for z in zz if z>=WL] or zz[-1:]);RW=prof_[za]+(prof_[zb]-prof_[za])*((WL-za)/(zb-za) if zb>za else 0)-.0002
print('PV 杯内半径',round(RW,4),za,zb)

wm=mat('水_杯里',(.010,.012,.011,1),.015);wm.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value=1.333;wm.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.9
NR,NA=56,144
wv=[(0,0,0)]+[(RW*j/NR*math.cos(a),RW*j/NR*math.sin(a),0) for j in range(1,NR+1) for a in[i*math.tau/NA for i in range(NA)]]
wf=[(0,1+i,1+(i+1)%NA) for i in range(NA)]+[(1+j*NA+i,1+(j+1)*NA+i,1+(j+1)*NA+(i+1)%NA,1+j*NA+(i+1)%NA) for j in range(NR-1) for i in range(NA)]
me=D.meshes.new('水_杯里');me.from_pydata(wv,[],wf);me.materials.append(wm)
for p in me.polygons:p.use_smooth=True
WO=link(D.objects.new('水_杯里',me));WO.parent=CUPO;WO.location=(0,0,WL);WO.shape_key_add(name='平')
def J(m,x): return sum(math.cos(m*q-x*math.sin(q)) for q in[(k+.5)*math.pi/24 for k in range(24)])/24
LAY=[(0,.0105,.00020,2.7),(7,.0074,.00022,3.9),(4,.0056,.00017,5.1),(11,.0046,.00015,6.3)]
WK=[]
for i,(m,lam,h,hz) in enumerate(LAY):
    for q in(0,1):
        k=WO.shape_key_add(name='纹%d%d'%(i,q));kk=math.tau/lam*(1 if q==0 else 1.23);m2=m if q==0 else m+3
        cache={}
        for vi,(x,y,_) in enumerate(wv):
            r=math.hypot(x,y);key_=round(r,7)
            if key_ not in cache: cache[key_]=J(m2,kk*r)
            z=cache[key_]*math.cos(m2*math.atan2(y,x)+i+q*1.3)*h*1.9;k.data[vi].co=(x,y,z)
        k.slider_min=-2;k.slider_max=2;WK.append((k,i,hz*(1 if q==0 else 1.37),q))
def ring(i,t): return 1. if t<OFF[i] else math.exp(-(t-OFF[i])/.28)*(1-sm((t-LAND)/.25))
for f in range(1,n+1):
    t=(f-1)/FPS
    for k,i,hz,q in WK: k.value=ring(i,t)*math.sin(math.tau*hz*t+i*1.7+q)*(.8 if q else 1.);k.keyframe_insert('value',frame=f)
for l in me.shape_keys.animation_data.action.layers:
    for st in l.strips:
        for cb in st.channelbags:
            for fc in cb.fcurves:
                for kp in fc.keyframe_points:kp.interpolation='LINEAR'
NC=[p02.fbm(n,13,900+k,2) for k in range(3)]
for f in range(1,n+1):
    a=noise((f-1)/FPS);CUPO.location=cup0+Vector((NC[0][f-1],NC[1][f-1],0))*.0003*a;CUPO.keyframe_insert('location',frame=f)

tb=D.objects['案板台面'].data
for v in tb.vertices:
    if v.co.y<.0121 and v.co.z>-.0121: v.co.y*=.25;v.co.z*=.25
fm=tb.materials[0].copy();fm.name='台面立边';nt=fm.node_tree;pb=nt.nodes['Principled BSDF'];src=pb.inputs['Base Color'].links[0].from_socket
hs=nt.nodes.new('ShaderNodeHueSaturation');hs.inputs['Saturation'].default_value=0;hs.inputs['Value'].default_value=.30;nt.links.new(src,hs.inputs['Color']);nt.links.new(hs.outputs[0],pb.inputs['Base Color']);pb.inputs['Metallic'].default_value=.15
tb.materials.append(fm)
for q in tb.polygons:
    if q.normal.y<-.95: q.material_index=len(tb.materials)-1
def billmat(name,lo,span,sat,e0,e1,plain=0.):
    m=MS[0].one('走钞_0').data.materials[0].copy();m.name=name;nt=m.node_tree;N=nt.nodes;L=nt.links
    N['Math.001'].inputs[0].default_value=span;N['Math.001'].inputs[1].default_value=lo;N['Math.004'].inputs[0].default_value=sat
    pb=N['Principled BSDF'];src=pb.inputs['Base Color'].links[0].from_socket;tc=N['Texture Coordinate'];sx=N.new('ShaderNodeSeparateXYZ');ab=N.new('ShaderNodeMath');ab.operation='ABSOLUTE';lt=N.new('ShaderNodeMath');lt.operation='LESS_THAN';lt.inputs[1].default_value=.35
    L.new(tc.outputs['Normal'],sx.inputs[0]);L.new(sx.outputs[2],ab.inputs[0]);L.new(ab.outputs[0],lt.inputs[0])
    ec=N.new('ShaderNodeMapRange');ec.inputs['To Min'].default_value=e0;ec.inputs['To Max'].default_value=e1;L.new(N['Geometry'].outputs['Random Per Island'],ec.inputs['Value'])
    def mix(f,a,b):
        x=N.new('ShaderNodeMix');x.data_type='RGBA';ci=[i for i in x.inputs if i.type=='RGBA']
        for q,v in((x.inputs[0],f),(ci[0],a),(ci[1],b)):
            if isinstance(v,bpy.types.NodeSocket): L.new(v,q)
            else: q.default_value=v
        return next(o for o in x.outputs if o.type=='RGBA')
    if plain:
        h=N['Hue/Saturation/Value'];h0=h.inputs['Color'].links[0].from_socket;L.new(mix(plain,h0,(.50,.55,.47,1)),h.inputs['Color'])
    L.new(mix(lt.outputs[0],src,ec.outputs[0]),pb.inputs['Base Color']);return m
bm_=billmat('斗里的钞',.16,.75,.38,.10,.62);kb=billmat('成捆的钞',.45,.45,.5,.12,.72,.55);bk=billmat('票背',.62,.1,.55,.6,.7,.86)
def sheaf(name,L,W,T,N,seed,groove=0.,loose=0.,m=None):
    q=random.Random(seed);vs=[];fs=[];uv=[];nx=17;p=T/N;bow=q.uniform(-1,1)*.0012
    for k in range(N):
        big=q.random()<.07;dx=max(-.002,min(.002,q.gauss(0,.0006)))*(1+loose*1.4)+(q.uniform(-.0012,.0012) if big else 0);dy=max(-.0016,min(.0016,q.gauss(0,.00042)))*(1+loose*1.6);rz=q.gauss(0,.003)*(1+3*loose);a1,a2=q.uniform(0,1),q.uniform(0,1);cr=q.random()<.03+.10*(k>N-4);b=len(vs)
        for lev in(1,0):
            for y in(-W/2,W/2):
                for i in range(nx):
                    x=-L/2+L*i/(nx-1);g=math.exp(-(x/.013)**2) if groove else 0;z=(k+lev*.80)*p
                    z=z*(1-groove*g/T)+bow*(x/(L/2))**2*k/N+loose*(a1*max(0,x/(L/2))**2+a2*max(0,-x/(L/2))**2)*.0022*(k/N)
                    if cr and i==nx-1 and y>0: z+=.0012*(1 if k<N-4 else 2.4)
                    X=x+dx-y*rz;Y=y*(1-.045*g*(groove>0))+dy+x*rz;vs.append((X,Y,max(0.,z)))
        v=lambda lev,j,i:b+(0 if lev else 2*nx)+j*nx+i
        for i in range(nx-1):
            fs.append((v(1,0,i),v(1,0,i+1),v(1,1,i+1),v(1,1,i)));u0,u1=i/(nx-1),(i+1)/(nx-1);uv+=[(u0,0),(u1,0),(u1,1),(u0,1)]
            fs.append((v(0,0,i),v(0,0,i+1),v(1,0,i+1),v(1,0,i)));fs.append((v(1,1,i),v(1,1,i+1),v(0,1,i+1),v(0,1,i)));uv+=[(0,0)]*8
        fs.append((v(1,0,0),v(1,1,0),v(0,1,0),v(0,0,0)));fs.append((v(0,0,nx-1),v(0,1,nx-1),v(1,1,nx-1),v(1,0,nx-1)));uv+=[(0,0)]*8
    me_=D.meshes.new(name);me_.from_pydata(vs,[],fs);ul=me_.uv_layers.new(name='UVMap');ul.data.foreach_set('uv',[c for t in uv for c in t]);me_.materials.append(m);return me_
for i_,m in enumerate(MS):
    o=m.one('进钞沓');o.data=sheaf('进钞沓_%d'%i_,.156,.066,.0103,110,40+i_,m=bm_)
    o=m.one('出钞沓');o.data=sheaf('出钞沓_%d'%i_,.156,.066,.0092,27,60+i_,loose=1.,m=bm_)
    for o in m.get('走钞_'):
        for sl in o.material_slots: sl.link='OBJECT';sl.material=bm_
BE=list(D.collections['BENCH'].objects)
for o in BE:
    if o.name.startswith('纸钞捆_'):
        T=max(v.co.z for v in o.data.vertices);k=int(o.name[-2:]);gd=min(.0026,T*.26);o.data=sheaf(o.name+'_页',.156,.066,T,max(100,int(T/.00012)),100+k,groove=gd,m=kb)
        for c in o.children:
            if c.name.startswith('皮筋_捆'): c.scale.z*=(T-gd+.0018)/max(.004,c.dimensions.z);c.scale.y*=(.066*.955+.0022)/.070
for k in('07','08','09'):
    o=D.objects['纸钞捆_'+k];o.hide_render=True
    for c in o.children: c.hide_render=True
o=D.objects['纸钞捆_10'];o.location=(.214,.266,0);o.rotation_euler.z=-1.5
sb=D.objects['散钞_1'];me0=sb.data
def folded(L=.156,W=.066,h=.0017):
    vs=[];fs=[];uv=[];ns=40;nw=6
    for i in range(ns+1):
        q=L*i/ns;a=L*.47;ar=math.pi*h
        if q<a: x,z=q-a/2,.0004
        elif q<a+ar: t=(q-a)/h;x,z=a/2+h*math.sin(t),.0004+h*(1-math.cos(t))
        else: e=q-a-ar;x,z=a/2-e,.0004+2*h+.0016*(e/(L*.5))**2
        for j in range(nw+1): y=W*(j/nw-.5);vs.append((x+(.03*y if q>a else 0),y,z+.0002*math.sin(q*90+y*60)*(q>a+ar)))
    for i in range(ns):
        for j in range(nw): b=i*(nw+1)+j;fs.append((b,b+nw+1,b+nw+2,b+1));uv+=[(i/ns,j/nw),((i+1)/ns,j/nw),((i+1)/ns,(j+1)/nw),(i/ns,(j+1)/nw)]
    m_=D.meshes.new('对折的票子');m_.from_pydata(vs,[],fs);m_.uv_layers.new(name='UVMap').data.foreach_set('uv',[c for t in uv for c in t]);m_.materials.append(bk)
    for q in m_.polygons:q.use_smooth=True
    return m_
sb.data=folded()
curl=me0.copy();curl.materials.clear();curl.materials.append(bk)
for v in curl.vertices:
    e=max(0,(v.co.x+v.co.y*.35-.012)/.066);v.co.z+=.013*e*e;v.co.x-=.006*e*e
for k in('2','3','4'):
    for sl in D.objects['散钞_'+k].material_slots: sl.link='OBJECT';sl.material=bk

def grime(m0,root,seed,tint=None,dark=.75,name=''):
    m=m0.copy();m.name=m0.name.split('.')[0]+name;nt=m.node_tree;N=nt.nodes;L=nt.links;pb=N['Principled BSDF']
    if tint:
        for nn,k in(('Mix',('A','B')),('Mix.002',('B',))):
            for i in N[nn].inputs:
                if i.type=='RGBA' and i.name in k and not i.is_linked: c=i.default_value;i.default_value=(c[0]*tint[0],c[1]*tint[1],c[2]*tint[2],1)
    def M(op,a,b=None,c=None):
        x=N.new('ShaderNodeMath');x.operation=op
        for q,v in zip(x.inputs,(a,b,c)):
            if v is None: continue
            if isinstance(v,bpy.types.NodeSocket): L.new(v,q)
            else: q.default_value=v
        return x.outputs[0]
    tc=N.new('ShaderNodeTexCoord');tc.object=root;sp=N.new('ShaderNodeSeparateXYZ');L.new(tc.outputs['Object'],sp.inputs[0]);Y,Z=sp.outputs[1],sp.outputs[2]
    def nz(sc,de=5):
        x=N.new('ShaderNodeTexNoise');x.noise_dimensions='4D';x.inputs['W'].default_value=seed*3.7;x.inputs['Scale'].default_value=sc;x.inputs['Detail'].default_value=de;L.new(tc.outputs['Object'],x.inputs['Vector']);return x.outputs[0]
    n1,n2=nz(38),nz(300,3)
    def spot(y,z,rad): return M('SUBTRACT',1.,M('MINIMUM',M('DIVIDE',M('SQRT',M('ADD',M('POWER',M('SUBTRACT',Y,y),2.),M('POWER',M('SUBTRACT',Z,z),2.))),rad),1.))
    hand=None
    for y,z,rad,w in((.118,.158,.050,1.),(.012,.040,.045,.8),(.055,.105,.035,.55),(.215,.150,.040,.7)): a=M('MULTIPLY',spot(y,z,rad),w);hand=a if hand is None else M('MAXIMUM',hand,a)
    br=M('MULTIPLY',M('SUBTRACT',n1,.30),2.6);hd=M('MINIMUM',M('MAXIMUM',M('MULTIPLY',M('MULTIPLY',hand,br),1.35),0.),1.)
    sc=None
    for y,z in((.030,.022),(.205,.025),(.170,.135)): a=M('POWER',spot(y,z,.013),.7);sc=a if sc is None else M('MAXIMUM',sc,a)
    low=M('MULTIPLY',M('SUBTRACT',1.,M('MINIMUM',M('DIVIDE',M('MAXIMUM',Z,0.),.030),1.)),M('MULTIPLY',n1,1.5))
    dust=M('MINIMUM',M('MULTIPLY',M('MAXIMUM',sc,low),M('ADD',n2,.25)),.85)
    def mix(f,a,b):
        x=N.new('ShaderNodeMix');x.data_type='RGBA';ci=[i for i in x.inputs if i.type=='RGBA'];L.new(f,x.inputs[0]);L.new(a,ci[0]);ci[1].default_value=b;return next(o for o in x.outputs if o.type=='RGBA')
    c0=pb.inputs['Base Color'].links[0].from_socket;c1=mix(dust,c0,(.075,.066,.050,1));L.new(mix(M('MULTIPLY',hd,dark),c1,(.022,.019,.014,1)),pb.inputs['Base Color'])
    r0=pb.inputs['Roughness'].links[0].from_socket;L.new(M('MULTIPLY',r0,M('SUBTRACT',1.,M('MULTIPLY',hand,.45))),pb.inputs['Roughness'])
    return m
TN=[(1.,.985,.94),(1.12,1.0,.66),(.86,.87,.88),(1.0,.95,.84)]
sd=mat('缝里的灰',(.085,.076,.058,1),.95)
sc_=next(m for m in MS[0].one('螺丝').data.materials)
for nn,k,c in(('Mix','A',(.085,.078,.066,1)),('Mix','B',(.045,.038,.030,1)),('Mix.002','B',(.20,.185,.16,1))):
    for i in sc_.node_tree.nodes[nn].inputs:
        if i.type=='RGBA' and i.name==k and not i.is_linked: i.default_value=c
sc_.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=.55;sc_.node_tree.nodes['Math.007'].inputs[0].default_value=.62
for i_,m in enumerate(MS):
    gm={}
    for b,o in m.parts:
        if o.type!='MESH': continue
        for sl in o.material_slots:
            k=sl.material and sl.material.name.split('.')[0]
            if k in('机壳灰塑料','机壳黑塑料'):
                if k not in gm: gm[k]=grime(sl.material,m.root,i_+1,TN[i_] if k=='机壳灰塑料' else None,.8,'_%d'%(i_+1))
                sl.link='OBJECT';sl.material=gm[k]
            elif '壳缝' in b: sl.link='OBJECT';sl.material=sd
            elif i_==0 and k=='按键灰胶':
                if k not in gm:
                    gm[k]=sl.material.copy();gm[k].name='按键磨白'
                    for nn in('Mix','Mix.002'):
                        for q in gm[k].node_tree.nodes[nn].inputs:
                            if q.type=='RGBA' and not q.is_linked: c=q.default_value;q.default_value=(min(.8,c[0]*1.5),min(.78,c[1]*1.48),min(.72,c[2]*1.38),1)
                sl.link='OBJECT';sl.material=gm[k]
for k in('按键字_ADD','按键字_+','按键字_START'): MS[0].one(k).hide_render=True
wire=mat('电源线',(.018,.018,.019,1),.55)
for i_,(x0,y0,ps) in enumerate(((.02,.170,[(.150,.176,.034),(.172,.186,.022),(.182,.225,.006),(.170,.300,.0035),(.190,.380,.0035),(.150,.47,.0035)]),
                                (.389,.209,[(.145,.150,.034),(.172,.140,.018),(.178,.085,.0036),(.186,.030,.0035),(.205,.060,.0035),(.196,.180,.0035),(.215,.40,.0035)]),
                                (.742,.160,[(.140,.185,.034),(.168,.176,.018),(.182,.120,.0036),(.200,.070,.0035),(.224,.110,.0035),(.205,.24,.0035),(.18,.45,.0035)]),
                                (1.112,.212,[(.140,.150,.034),(.175,.130,.016),(.200,.060,.0036),(.24,.07,.0035),(.25,.20,.0035),(.22,.39,.0035)]))):
    cu=D.curves.new('电源线_%d'%i_,'CURVE');cu.dimensions='3D';cu.bevel_depth=.0032;cu.bevel_resolution=3;sp=cu.splines.new('NURBS');sp.points.add(len(ps)-1);sp.use_endpoint_u=True;sp.order_u=4
    for p,(x,y,z) in zip(sp.points,ps): p.co=(x0+x,y0+y,z,1)
    cu.materials.append(wire);co_=D.objects.new(cu.name,cu);D.collections['BENCH'].objects.link(co_);co_.parent=A

for cm_ in [m for m in CUPO.data.materials if m and 'Math.020' in m.node_tree.nodes]:
    nt=cm_.node_tree;N=nt.nodes;L=nt.links;N['Principled BSDF'].inputs['Subsurface Weight'].default_value=0
    def M(op,a,b=None,c=None):
        x=N.new('ShaderNodeMath');x.operation=op
        for q,v in zip(x.inputs,(a,b,c)):
            if v is None: continue
            if isinstance(v,bpy.types.NodeSocket): L.new(v,q)
            else: q.default_value=v
        return x.outputs[0]
    top=max(v.co.z for v in CUPO.data.vertices);sA=M('MULTIPLY',N['Math.001'].outputs[0],.0425);dp=M('SUBTRACT',top,N['Separate XYZ'].outputs[2])
    u=M('DIVIDE',sA,.0175);u2=M('MULTIPLY',u,u);ov=M('MAXIMUM',M('SUBTRACT',1.,u2),0.)
    cx=N.new('ShaderNodeCombineXYZ');L.new(M('MULTIPLY',sA,M('SUBTRACT',1.,M('MULTIPLY',dp,14.))),cx.inputs[0]);L.new(M('MULTIPLY',dp,.10),cx.inputs[1])
    def nz(v,sc,de): x=N.new('ShaderNodeTexNoise');x.inputs['Scale'].default_value=sc;x.inputs['Detail'].default_value=de;L.new(v,x.inputs['Vector']);return x.outputs[0]
    ob=N['Texture Coordinate'].outputs['Object'];wr=nz(cx.outputs[0],950,3);pt=nz(ob,170,4);fb=nz(ob,1300,2)
    hh=M('ADD',M('MULTIPLY',M('POWER',ov,.62),.0098),M('MULTIPLY',M('SUBTRACT',wr,.5),.0016))
    S1=lambda x,a,b:M('MINIMUM',M('MAXIMUM',M('DIVIDE',M('SUBTRACT',x,a),b-a),0.),1.)
    body=M('MULTIPLY',S1(M('SUBTRACT',hh,dp),0.,.0013),S1(ov,.02,.16));_=0
    ln=M('ADD',.22,M('MULTIPLY',S1(wr,.40,.56),.78));edge=M('ADD',.62,M('MULTIPLY',S1(M('SUBTRACT',hh,dp),.0050,.0010),.38))
    am=M('MULTIPLY',M('MULTIPLY',M('MULTIPLY',body,ln),edge),M('MULTIPLY',M('ADD',.35,M('MULTIPLY',S1(pt,.34,.60),.65)),M('ADD',.6,M('MULTIPLY',fb,.6))))
    L.new(M('MINIMUM',M('MULTIPLY',am,.80),1.),N['Mix.002'].inputs[0])
    for i in N['Mix.002'].inputs:
        if i.type=='RGBA' and not i.is_linked: i.default_value=(.22,.020,.075,1)
def coinmesh(Rm=.01213,T=.0018,nr=84,na=288):
    def H(u,a):
        rim=sm((u-.865)/.035)*(1-.75*max(0,(u-.95)/.05)**2)*.00026
        bead=.00016*max(0,1-((u-.80)/.032)**2)*max(0,math.cos(a*44))**.7
        e=.60*(.42+.58*abs(math.cos(a*3))**.8);fl=sm((e-u)/.10)*.00024*(1-.45*abs(math.cos(a*3))**14*sm((u-.16)/.1));eye=.00012*sm((.15-u)/.04)
        return rim+bead+fl+eye
    vs=[(0,0,T-.00026+H(0,0))];hs_=[1.];fs=[]
    for i in range(1,nr+1):
        u=i/nr
        for j in range(na): a=j*math.tau/na;h=H(u,a);vs.append((Rm*u*math.cos(a),Rm*u*math.sin(a),T-.00026+h));hs_.append(min(1,h/.00022))
    for g_,z in((1.004,T-.00034),(1.004,.00022),(.985,0.)):
        for j in range(na): a=j*math.tau/na;q=Rm*g_*(1-(.010 if j%2 and g_>1 else 0));vs.append((q*math.cos(a),q*math.sin(a),z));hs_.append(.75)
    for j in range(na): fs.append((0,1+j,1+(j+1)%na))
    for i in range(nr+2):
        b=1+i*na
        for j in range(na): k=(j+1)%na;fs.append((b+j,b+na+j,b+na+k,b+k))
    b=1+(nr+2)*na;fs.append(tuple(b+j for j in reversed(range(na))))
    cm=D.meshes.new('硬币_币面');cm.from_pydata(vs,[],fs);at=cm.attributes.new('高','FLOAT','POINT');at.data.foreach_set('value',hs_)
    for q in cm.polygons: q.use_smooth=len(q.vertices)<5
    return cm
km=mat('硬币银',(.4,.4,.4,1),.3,metal=1.);nt=km.node_tree;N=nt.nodes;pb=next(x for x in N if x.type=='BSDF_PRINCIPLED')
at=N.new('ShaderNodeAttribute');at.attribute_name='高';tc=N.new('ShaderNodeTexCoord');nz=N.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=420;nz.inputs['Detail'].default_value=5;nt.links.new(tc.outputs['Object'],nz.inputs['Vector'])
ad=N.new('ShaderNodeMath');ad.operation='MULTIPLY_ADD';ad.inputs[1].default_value=.8;nt.links.new(at.outputs['Fac'],ad.inputs[0]);sc=N.new('ShaderNodeMath');sc.operation='MULTIPLY_ADD';sc.inputs[1].default_value=.7;sc.inputs[2].default_value=-.25;nt.links.new(nz.outputs[0],sc.inputs[0]);nt.links.new(sc.outputs[0],ad.inputs[2])
cr=N.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].color=(.085,.080,.070,1);cr.color_ramp.elements[0].position=.05;cr.color_ramp.elements[1].color=(.50,.50,.485,1);cr.color_ramp.elements[1].position=.85;nt.links.new(ad.outputs[0],cr.inputs[0]);nt.links.new(cr.outputs[0],pb.inputs['Base Color'])
ro=N.new('ShaderNodeMapRange');ro.inputs['To Min'].default_value=.55;ro.inputs['To Max'].default_value=.27;nt.links.new(ad.outputs[0],ro.inputs['Value']);nt.links.new(ro.outputs[0],pb.inputs['Roughness'])
D.objects['硬币'].data=coinmesh();D.objects['硬币'].data.materials.append(km);[setattr(x,'show_render',False) for x in D.objects['硬币'].modifiers]

COIN=D.objects['硬币'];CR=COIN.dimensions.x/2;COIN.rotation_mode='QUATERNION';CN=[p02.fbm(n,8,950+k,2) for k in range(4)];C0=Vector((-.066,.0375));C1=Vector((-.012,.0042))
REST=Quaternion((1,0,0),math.radians(.4))
acc=[0.]
for f in range(1,n): a=noise((f-1)/FPS);acc.append(acc[-1]+a*(.35+.65*max(0,CN[3][f-1]+.4)))
tot=acc[-1];yaw=0.;ph=0.
for f in range(1,n+1):
    t=(f-1)/FPS;a=noise(t);u=acc[f-1]/tot;p=C0.lerp(C1,u);side=Vector((-(C1-C0).y,(C1-C0).x)).normalized()*.003*math.sin(u*7.5)*(1-u)
    yaw+=.055*a*(1+CN[2][f-1]);ph+=2.35*(.6+.4*a);tilt=math.radians(5.2)*a*(.55+.45*CN[0][f-1])
    st=sm((t-LAND+.22)/.22);tilt*=1-st
    ax=Vector((math.cos(ph),math.sin(ph),0));q=Quaternion((1,0,0,0)).slerp(REST,st)@Quaternion((.707,-.707,0),math.radians(4.5)*(1-sm((t-3.2)/2.4)))@Quaternion(ax,tilt)@Quaternion((0,0,1),yaw);nv=q@Vector((0,0,1))
    COIN.location=(p.x+side.x+CN[1][f-1]*.0006*a,p.y+side.y,.0001+CR*(nv.xy.length*(1-.2*st)));COIN.rotation_quaternion=q;COIN.keyframe_insert('location',frame=f);COIN.keyframe_insert('rotation_quaternion',frame=f)
interp(COIN,'LINEAR')

sb=D.objects['散钞_1'];nt_=sb.copy();nt_.data=curl;nt_.animation_data_clear();D.collections['BENCH'].objects.link(nt_);nt_.rotation_mode='XYZ';g=LAND-o4
way=[(0,(.020,.215,.060),(-.5,0,.02)),(.16,(.020,.170,.118),(-1.0,.15,-.05)),(.34,(.035,.140,.128),(-.3,-.35,.05)),(.54,(.062,.105,.092),(.32,.28,-.08)),(.72,(.030,.112,.050),(-.25,-.22,-.16)),(.88,(.046,.098,.022),(.12,.10,-.20)),(1.,(.040,.096,.0062),(.02,0,-.22)),(1.15,(.041,.095,.0056),(.02,0,-.225)),(9,(.041,.095,.0056),(.02,0,-.225))]
nt_.hide_render=True;nt_.keyframe_insert('hide_render',frame=1);nt_.hide_render=False;nt_.keyframe_insert('hide_render',frame=round(1+(o4+.03)*FPS))
for f in range(round(1+o4*FPS),min(n,round(1+(LAND+.5)*FPS))+1):
    u=((f-1)/FPS-o4)/g;nt_.location=p02.path([(a,b) for a,b,_ in way],u);nt_.rotation_euler=Euler(p02.path([(a,c) for a,_,c in way],u));nt_.keyframe_insert('location',frame=f);nt_.keyframe_insert('rotation_euler',frame=f)

cp=lambda t:(lambda q:WP(q.x,q.y,.001))(C0.lerp(C1,acc[max(0,min(n-1,int(t*FPS)))]/tot))
CW=WP(cup0.x,cup0.y,WL)
pos=[(-2,WP(-.388,-.205,.064)),(2.,WP(-.430,-.250,.078)),(5.4,WP(-.630,-.500,.235)),(o1,WP(-.740,-.600,.300)),(o4,WP(-.715,-.578,.292)),(LAND-.1,WP(-.710,-.574,.2905)),(LAND+1.7,WP(-.707,-.571,.2895)),(END+1,WP(-.575,-.450,.237))]
look=[(-2,WP(-.050,.035,.050)),(2.,WP(-.040,.030,.050)),(5.4,WP(.010,.040,.078)),(o1,WP(.035,.032,.090)),(o4,WP(.028,.036,.086)),(LAND-.1,WP(.027,.037,.0855)),(LAND+1.7,WP(.025,.038,.084)),(END+1,WP(-.030,.062,.044))]
CAM=p02.cam(n,pos,look,lens=[(-1,(55,0)),(4,(57,0)),(o1,(57,0)),(o4,(58,0)),(LAND+1.7,(58.3,0)),(END+1,(70,0))],shake=.14,seed=14)
fr=lambda t:1+int(t*FPS)
dm=mat('灰',(.9,.9,.88,1),.9,(.8,.92,1.,1),.35)
dv=[(math.cos(a)*.5,math.sin(a)*.5,.12*math.sin(3*a)) for a in [i*math.tau/6 for i in range(6)]];dme=D.meshes.new('灰');dme.from_pydata(dv,[],[tuple(range(6))]);dme.materials.append(dm)
for i in range(130):
    o=link(D.objects.new('灰%d'%i,dme));o.visible_shadow=False;s_=R.uniform(.0006,.0019);o.scale=(s_,s_*R.uniform(.5,1.6),s_)
    p=Vector((R.uniform(1.9,3.1),R.uniform(4.6,6.6),R.uniform(.95,1.6)));v=Vector((R.uniform(-.018,.018),R.uniform(-.014,.02),R.uniform(-.022,.004)));w=[R.uniform(.3,1.2) for _ in range(3)];h=R.uniform(0,6)
    for f in range(1,n+30,15):
        t=(f-1)/FPS;o.location=p+v*t+Vector((math.sin(t*w[0]+h),math.cos(t*w[1]+h),math.sin(t*w[2])))*.018;o.rotation_euler=(t*w[0]*2+h,t*w[1]*2,0);o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)

KEY=WP(-.50,.55,.60)
K,W=p02.film(CAM,focus=[(1,cp(0)),(fr(3.),cp(3)),(fr(5.8),CW),(fr(LAND+.4),CW),(fr(LAND+3.4),CW.lerp(WP(C1.x,C1.y),.55)),(n,CW.lerp(WP(C1.x,C1.y),.55))],n=n,key=tuple(KEY),power=30,depth=.42,warm=0,wear=0)
K.data.size=.9;K.data.spread=math.radians(150);K.rotation_euler=(K.parent.matrix_world.to_3x3().inverted()@(WP(0,.12)-KEY)).to_track_quat('-Z','Y').to_euler()
FL=[LAND+1.7,LAND+3.9]
def flick(t):
    for j,x in enumerate(FL):
        for a,b,u in((0,.05,.45),(.05,.10,.95),(.10,.16,.6)):
            if x+a<=t<x+b: return u if j==0 else .5+.5*u
    return 1.+.012*math.sin(t*41)*math.sin(t*13)
def sink(t): return 1-.06*sm((t-o1)/.4)-.06*sm((t-o2)/.4)-.07*sm((t-o3)/.4)-.62*sm((t-o4-.05)/.6)
te=D.materials['灯管亮着'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'];TE=te.default_value;KE=K.data.energy
for f in range(1,n+1):
    t=(f-1)/FPS;a=sink(t)*flick(t);K.data.energy=KE*a;K.data.keyframe_insert('energy',frame=f);te.default_value=TE*a;te.keyframe_insert('default_value',frame=f)

EL=WP(-.012+.46,.0085+.62,.50);ed=D.lights.new('边光','AREA');ed.shape='RECTANGLE';ed.size=.9;ed.size_y=.03;ed.color=(.86,.95,.93);eo=link(D.objects.new('边光',ed));eo.location=EL
eo.rotation_euler=(WP(-.05,.04,.02)-EL).to_track_quat('-Z','Y').to_euler();eo.visible_camera=False
rc=D.collections.new('边光_照');[rc.objects.link(o) for o in(CUPO,)];eo.light_linking.receiver_collection=rc;eo.light_linking.blocker_collection=rc
for f in range(1,n+1):
    t=(f-1)/FPS;ed.energy=5.*(.45+.55*sm((t-o1)/(o4-o1)))*flick(t);ed.keyframe_insert('energy',frame=f)
cl=D.lights.new('币光','AREA');cl.shape='RECTANGLE';cl.size=.35;cl.size_y=.03;cl.color=(.90,.96,.94);co=link(D.objects.new('币光',cl));CLP=WP(-.012+.46,.0042+.40,.085);co.location=CLP
co.rotation_euler=(WP(-.02,.01,.002)-CLP).to_track_quat('-Z','Y').to_euler();co.visible_camera=False
r2=D.collections.new('币光_照');r2.objects.link(COIN);co.light_linking.receiver_collection=r2;co.light_linking.blocker_collection=r2
for f in range(1,n+1): t=(f-1)/FPS;cl.energy=(6.-3.8*sm((t-3.)/3.))*flick(t);cl.keyframe_insert('energy',frame=f)
p02.subs('12-54',CAM);S.frame_set(1)
