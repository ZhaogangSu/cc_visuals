import sys,os;sys.path[:0]=[os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'),os.path.dirname(os.path.abspath(__file__))];import sc08 as K
import bpy,math,random,look
from mathutils import Vector,Matrix,Euler,noise
try:import kit_road as RD
except Exception as e:RD=None;print('NOTE 没有 road',e)
try:import kit_taxi as TX
except Exception as e:TX=None;print('NOTE 没有 taxi',e)
N=540;K.setup(N);K.S.render.image_settings.media_type='IMAGE';S,O,C=K.S,K.O,K.C;PI=math.pi;rad=math.radians
F=lambda t:1+t*30
def ss(a,b,x):x=min(1,max(0,(x-a)/(b-a)));return x*x*(3-2*x)
def lerp(a,b,u):return a+(b-a)*u
def mat(n,col=(.5,.5,.5),rough=.5,emit=None,es=0,metal=0,**k):
    m=bpy.data.materials.new(n);m.use_nodes=True;b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    if emit:b.inputs['Emission Color'].default_value=(*emit,1);b.inputs['Emission Strength'].default_value=es
    for a,v in k.items():b.inputs[a.replace('_',' ')].default_value=v
    return m
def mesh(n,V,P,m=None,parent=None):
    me=bpy.data.meshes.new(n);me.from_pydata([tuple(v) for v in V],[],P);me.update();o=O.new(n,me);S.collection.objects.link(o)
    if m:me.materials.append(m)
    if parent:o.parent=parent
    return o
def bsdf(m):return next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED')
def key(idb,path,pts,interp='LINEAR'):
    for f,v in pts:setattr(idb,path,v);idb.keyframe_insert(path,frame=f)
    K.fix(idb,interp,path)

YAW=rad(-57);R2=lambda a,x,y:Vector((x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a)))
PH=Vector((.42,2.67))
TY=rad(-47);PT=Vector((-3.40,5.42))
ZR=.075

for o in list(O):
    c=o.users_collection[0].name if o.users_collection else '';p=o.matrix_world.translation
    if c=='灵车占位':K.vis(o,False)
    if c in('街上杂物',) and p.y<-95:K.vis(o,False)
for n in('对向2','对向1'):
    for k in O[n].children_recursive:K.vis(k,False)
def still(n,x,y,rz):
    o=O[n];o.animation_data_clear();o.location=(x,y,.02);o.rotation_euler=(0,0,rz)
still('前车',-2.4,-62,0);still('对向3',3.0,-44,PI)
K.kf(O['前车'],'location',[(1,(-2.4,-42,.02)),(540,(-2.4,-118,.02))])
K.kf(O['对向3'],'location',[(1,(3.2,-150,.02)),(330,(3.2,-62,.02)),(540,(3.2,-40,.02))])

R=K.hearse((PH.x,PH.y,ZR),YAW);K.state(curtain='留缝',phone='无',roses='FULL');K.lamps(屏幕仪表=1.0)
keep=('灵车外壳','外后视镜镜面','玻璃雾气','帘子','后厢侧帘','顶棚','座椅','方向盘','仪表台','CASKET_SHELL','CASKET_LID_HEAD','CASKET_LID_FOOT','ROSES_FULL','HERO_cabin')
for o in R.children_recursive:
    if o.type!='LIGHT' and not any(o.users_collection[0].name.startswith(k) for k in keep):K.vis(o,False)
HR=next(o for o in R.children if o.name.startswith('HEARSE_ROOT'));WH=[o for o in R.children_recursive if o.name.startswith('WHEEL')]
snowm=mat('糊住的雪',(.10,.095,.09),.85)
for o in R.children_recursive:
    if o.type=='MESH':
        for i,m in enumerate(o.data.materials):
            if m and m.name.startswith('H_plate'):o.data.materials[i]=snowm
def hpose(t):
    """render script"""
    if t<=16.3:
        u=min(1,max(0,t/3.0));q=1-(1-u)**2.05;yaw=lerp(rad(-5),YAW,ss(.02,.93,u)*.97+.03*u)
        cg=lerp(Vector((-1.35,13.6)),PH-R2(YAW,0,-.9),q);p=cg+R2(yaw,0,-.9)
        k=max(0,t-2.86);b=math.exp(-1.55*k)*(1-math.exp(-k*9));pit=rad(-1.5)*b*math.cos(k*7.6);rol=rad(2.6)*b*math.cos(k*6.9+.3)
        s=ss(0,.35,t)*(1-ss(2.7,2.95,t));pit+=rad(1.0)*s;rol+=rad(-1.1)*s*u
        return p.x,p.y,yaw,pit,rol,0
    v=t-16.3;d=.62*v*v*(1 if v<1.2 else 1)-(0 if v<1.6 else .62*(v-1.6)**2);yaw=YAW;p=PH.copy();ds=.02;a=0
    while a<d:p+=R2(yaw,0,-1)*ds;yaw+=ds*.155;a+=ds
    return p.x,p.y,yaw,rad(-.5)*ss(0,.5,v)*(1-ss(1,2.2,v)),rad(-.5)*ss(.3,1.4,v),d/.38
for f in range(1,N+1):
    x,y,a,pi_,ro,w=hpose((f-1)/30);R.location=(x,y,ZR+.012*abs(math.sin(ro*9)));R.rotation_euler=(pi_,ro,a)
    R.keyframe_insert('location',frame=f);R.keyframe_insert('rotation_euler',frame=f)
    if f>=468 or f==1:
        for o in WH:o.rotation_euler.x=w;o.keyframe_insert('rotation_euler',index=0,frame=f)
K.fix(R)
for m in bpy.data.materials:
    n=m.name.split('.')[0]
    if n in('H_tail','H_tailbar'):
        e=bsdf(m).inputs['Emission Strength'];hi,lo=(9,1.2) if n=='H_tail' else (26,5)
        for f,v in((1,hi),(F(16.0),hi),(F(16.2),lo),(N,lo)):e.default_value=v;e.keyframe_insert('default_value',frame=f)
for s in(-1,1):
    q=HL=K.light(f'灵车大灯{s}','SPOT',(s*.72,-2.42,.74),520,(1,.93,.82),.05,parent=R);q.rotation_euler=(rad(84),0,PI+0);q.rotation_euler=Vector((s*.03,-1,-.075)).to_track_quat('-Z','Y').to_euler();q.data.spot_size=rad(74);q.data.spot_blend=.8;key(q.data,'energy',[(1,520),(F(15.95),520),(F(16.0),1500),(F(16.22),1500),(F(16.3),520)])
    q=K.light(f'灵车刹车光{s}','POINT',(s*.72,3.95,1.0),0,(1,.03,.02),.12,parent=R);key(q.data,'energy',[(1,16),(F(16.0),16),(F(16.2),2)])
    d=mesh(f'灵车灯芯{s}',[(s*.72+.055*math.cos(i*PI/8),-2.30,.74+.04*math.sin(i*PI/8)) for i in range(16)],[tuple(range(16))],mat('灯芯',emit=(1,.94,.84),es=45),R)

sc_=O['侧帘_右'];Mx=sc_.matrix_basis.copy();c0=sum((Vector(v) for v in sc_.bound_box),Vector())/8;yb=max(v[1] for v in sc_.bound_box);sc_.matrix_basis=Mx@Matrix.Translation((0,yb,0))@Matrix.Diagonal((1,.24,1,1))@Matrix.Translation((0,-yb,0))
BEAT=.45455
q=K.light('歌的光','AREA',(-.30,1.9,1.74),10,(1,.56,.26),.3,parent=R,look=(.05,1.9,1.2));q.data.shape='RECTANGLE';q.data.size=.25;q.data.size_y=1.9;q.visible_camera=False
for f in range(1,N+1):
    t=(f-1)/30;b=(t%BEAT)/BEAT;q.data.energy=11*(.62+.55*math.exp(-3.2*b))*(1-ss(15.56,15.66,t));q.data.keyframe_insert('energy',frame=f)

T=O['出租车'];T.animation_data_clear();tb=O['出租车_车身'];tb.data=tb.data.copy()
import bmesh
gi=[i for i,m in enumerate(tb.data.materials) if m.name.startswith('lambert3SG')]
bm=bmesh.new();bm.from_mesh(tb.data);bm.faces.ensure_lookup_table()
def isglass(p):
    c=p.calc_center_median()
    return p.material_index in gi and c.x>.6 and -.74<c.y<.12 and c.z>1.0 and all(v.co.y<.14 for v in p.verts) and (c.y>-.45 or c.z<1.368+(c.y+.454)*1.26+.012)
ff=[p for p in bm.faces if isglass(p)]
GV={};GP=[]
for p in ff:GP.append([GV.setdefault(v.index,len(GV)) for v in p.verts])
inv={b:a for a,b in GV.items()};bm.verts.ensure_lookup_table();gv=[bm.verts[inv[i]].co.copy() for i in range(len(inv))]
bmesh.ops.delete(bm,geom=ff+[p for p in bm.faces if p.calc_center_median().z>1.60 and p not in set(ff)],context='FACES');bm.to_mesh(tb.data);bm.free()

def prof(z):return .626+(1.471-z)*.545-(1.471-z)**2*.215 if z>1.02 else .824
gm=bpy.data.materials.new('车窗玻璃');gm.use_nodes=True;nt=gm.node_tree;nt.nodes.clear();nn=lambda t:nt.nodes.new(t)
ou=nn('ShaderNodeOutputMaterial');mx=nn('ShaderNodeMixShader');tr=nn('ShaderNodeBsdfTransparent');gl=nn('ShaderNodeBsdfGlossy');fr=nn('ShaderNodeFresnel');tr.inputs[0].default_value=(.74,.82,.78,1);gl.inputs['Roughness'].default_value=.03;fr.inputs['IOR'].default_value=1.55
df=nn('ShaderNodeBsdfDiffuse');df.inputs[0].default_value=(.6,.62,.62,1);m2=nn('ShaderNodeMixShader');nz=nn('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=9;nz.inputs['Detail'].default_value=6;rp=nn('ShaderNodeMapRange');rp.inputs[1].default_value=.42;rp.inputs[2].default_value=.8;rp.inputs[3].default_value=.02;rp.inputs[4].default_value=.16
L=nt.links;L.new(fr.outputs[0],mx.inputs[0]);L.new(tr.outputs[0],mx.inputs[1]);L.new(gl.outputs[0],mx.inputs[2]);L.new(nz.outputs[0],rp.inputs[0]);L.new(rp.outputs[0],m2.inputs[0]);L.new(mx.outputs[0],m2.inputs[1]);L.new(df.outputs[0],m2.inputs[2]);L.new(m2.outputs[0],ou.inputs[0])
G=mesh('出租车_驾驶窗',gv,GP,gm,T);G.data.polygons.foreach_set('use_smooth',[True]*len(GP))

cnt={}
for p in GP:
    for i in range(3):e=tuple(sorted((p[i],p[(i+1)%3])));cnt[e]=cnt.get(e,0)+1
E=[e for e,c in cnt.items() if c==1 and min(gv[e[0]].z,gv[e[1]].z)>1.05 and max(gv[e[0]].y,gv[e[1]].y)<.12 or (c==1 and min(gv[e[0]].z,gv[e[1]].z)>1.40)]
em=mat('玻璃边',(.35,.75,.62),.12,emit=(.35,1,.8),es=.10,Coat_Weight=1.)
V=[];P=[]
for a,b in E:
    for w in(a,b):p=gv[w];V+=[p+Vector((.004,0,-.001)),p+Vector((-.004,0,-.001)),p+Vector((-.004,0,.009)),p+Vector((.004,0,.009))]
    n=len(V)-8;P+=[(n+i,n+(i+1)%4,n+4+(i+1)%4,n+4+i) for i in range(4)]
GE=mesh('出租车_驾驶窗边',V,P,em,T)
rs=random.Random(75)
def dome(V,P,c,nx,r,sag=1.0):
    n=len(V);nx=nx.normalized();a=nx.orthogonal().normalized();b=nx.cross(a);V.append(c+nx*r*.55)
    for ring,(q,h) in enumerate(((.62,.42),(1.0,0.0))):
        for i in range(8):an=i*PI/4;d=a*math.cos(an)+b*math.sin(an);w=c+d*r*q+nx*r*h;w.z-=(r*(sag-1)*.8 if d.z<-.2 else 0);V.append(w)
    for i in range(8):j=(i+1)%8;P.append((n,n+1+i,n+1+j));P.append((n+1+i,n+9+i,n+9+j,n+1+j))
wat=mat('水珠water',(.9,.95,1),.02,Transmission_Weight=1.0,IOR=1.33)
V=[];P=[]
for i in range(300):
    t_=GP[rs.randrange(len(GP))];a,b,c=[gv[k] for k in t_];u,w=rs.random(),rs.random()
    if u+w>1:u,w=1-u,1-w
    nx=(b-a).cross(c-a).normalized();nx=nx if nx.x>0 else -nx;dome(V,P,a+(b-a)*u+(c-a)*w+nx*.0006,nx,min(.0042,.0011+rs.expovariate(1100)),rs.choice((1,1,1.4,2.4)))
GD=mesh('玻璃水珠',V,P,wat,T);GD.data.polygons.foreach_set('use_smooth',[True]*len(P))
V=[];P=[]
for i in range(2600):
    y,z=rs.uniform(-1.25,.75),rs.uniform(.62,1.56);h=tb.ray_cast(Vector((1.6,y,z)),Vector((-1,0,0)),distance=.95)
    if h[0] and h[2].x>.25 and h[1].x>.55:dome(V,P,h[1]+h[2]*.0004,h[2],min(.0052,.0010+rs.expovariate(950)),rs.choice((1,1,1.3,2.2)))
GX=mesh('车门水珠',V,P,wat,T);GX.data.polygons.foreach_set('use_smooth',[True]*len(P))

bd=[e for e,c in cnt.items() if c==1];rub=mat('窗胶条',(.012,.012,.013),.62);V=[];P=[]
for a,b in bd:
    a,b=gv[a],gv[b]
    if (b-a).length<1e-4:continue
    d=(b-a).normalized();n1=d.cross(Vector((1,0,0))).normalized();n2=d.cross(n1);n=len(V);r=.0075
    for w in(a-d*.002,b+d*.002):V+=[w+(n1*math.cos(k*PI/4)+n2*math.sin(k*PI/4))*r+Vector((.002,0,0)) for k in range(8)]
    P+=[(n+k,n+(k+1)%8,n+8+(k+1)%8,n+8+k) for k in range(8)]
mesh('窗框胶条',V,P,rub,T).data.polygons.foreach_set('use_smooth',[True]*len(P))
V=[];P=[]
for i in range(29):
    y=-.745+i*.0318;V+=[Vector((.822,y,1.026)),Vector((.845,y,1.034+.001*math.sin(i))),Vector((.857,y,1.024)),Vector((.856,y,1.004))]
    if i:n=len(V)-8;P+=[(n+k,n+k+1,n+k+5,n+k+4) for k in range(3)]
mesh('刮水胶条',V,P,rub,T)
def winopen(t):return ss(7.9,8.62,t)**.8*(1-(.91*(.75*min(1,max(0,(t-12.6)/1.45))+.25*ss(12.6,14.05,t))+.09*ss(14.42,14.98,t)))+(.012*math.exp(-9*(t-8.6))*math.sin((t-8.6)*40) if 8.6<t<9.1 else 0)
for o in(G,GE,GD):
    o.shape_key_add(name='关');kd=o.shape_key_add(name='开')
    for i,v in enumerate(o.data.vertices):
        z=v.co.z-.455;kd.data[i].co=(prof(z)-.012,v.co.y*.99,z)
    for f in range(236,456):kd.value=winopen((f-1)/30);kd.keyframe_insert('value',frame=f)
def dirty():
    for m in tb.data.materials:
        b=bsdf(m);nt=m.node_tree;L=nt.links
        def nd(t,**k):
            x=nt.nodes.new(t)
            for a,v in k.items():setattr(x,a,v)
            return x
        def mt(op,a,b_=None,c=None,cl=False):
            x=nd('ShaderNodeMath',operation=op,use_clamp=cl)
            for i,v in enumerate((a,b_,c)):
                if v is None:continue
                if hasattr(v,'links'):L.new(v,x.inputs[i])
                else:x.inputs[i].default_value=v
            return x.outputs[0]
        def rg(v,a,b_,c=0,d=1):x=nd('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');L.new(v,x.inputs[0]);[setattr(x.inputs[i+1],'default_value',q) for i,q in enumerate((a,b_,c,d))];return x.outputs[0]
        def mix(f,a,c):
            x=nd('ShaderNodeMix',data_type='RGBA');L.new(f,x.inputs[0]);L.new(a,x.inputs[6]);x.inputs[7].default_value=(*c,1);return x.outputs[2]
        tc=nd('ShaderNodeTexCoord').outputs['Object'];sp=nd('ShaderNodeSeparateXYZ');L.new(tc,sp.inputs[0]);X,Y,Z=sp.outputs
        def ns(sc,st=(1,1,1),det=6,ro=.6,di=0):mp=nd('ShaderNodeMapping');mp.inputs['Scale'].default_value=st;L.new(tc,mp.inputs[0]);n=nd('ShaderNodeTexNoise');[setattr(n.inputs[k],'default_value',v) for k,v in(('Scale',sc),('Detail',det),('Roughness',ro),('Distortion',di))];L.new(mp.outputs[0],n.inputs['Vector']);return n.outputs[0]
        if m.name.startswith('lambert3SG'):
            sa=mt('MULTIPLY',rg(ns(6,(1,1,.2),6,.62,.4),.50,.78),rg(Z,1.0,1.45,.30,.02))
            q=nd('ShaderNodeMix',data_type='RGBA');q.inputs[6].default_value=(.005,.006,.006,1);q.inputs[7].default_value=(.16,.15,.135,1);L.new(sa,q.inputs[0]);L.new(q.outputs[2],b.inputs['Base Color']);L.new(mt('ADD',.035,mt('MULTIPLY',sa,.7)),b.inputs['Roughness'])
            [L.remove(l) for l in list(b.inputs['Normal'].links)];b.inputs['IOR'].default_value=1.9;continue
        if not b.inputs['Base Color'].is_linked:continue
        c=b.inputs['Base Color'].links[0].from_socket;r0=b.inputs['Roughness'].links[0].from_socket if b.inputs['Roughness'].is_linked else None
        paint=m.name.startswith(('initialShadingGroup','lambert7SG','lambert2SG'))
        if paint:
            ax=mt('ABSOLUTE',X);k=mt('MULTIPLY',mt('GREATER_THAN',ax,.70),mt('MULTIPLY',mt('GREATER_THAN',Z,.34),mt('LESS_THAN',Z,.905)));k=mt('MULTIPLY',k,mt('MULTIPLY',mt('GREATER_THAN',Y,-.95),mt('LESS_THAN',Y,1.25)));c=mix(k,c,(.56,.40,.014))
            br=ns(1.6,det=4);c=mix(rg(br,.45,.75,0,.35),c,(.36,.17,.010))
            dk=nd('ShaderNodeMix',data_type='RGBA',blend_type='MULTIPLY');dk.inputs[0].default_value=1;L.new(c,dk.inputs[6]);dk.inputs[7].default_value=(.42,.33,.30,1);c=dk.outputs[2]
            sc=mt('MULTIPLY',rg(ns(30,(1,.05,1.6),2,.5,.3),.70,.735),rg(ns(2.3),.50,.62));c=mix(mt('MULTIPLY',sc,.75),c,(.50,.47,.40))
        gr=mt('SUBTRACT',1.0,rg(Z,.45,1.05));sa=mt('MULTIPLY',rg(ns(5,(1,1,.16),7,.66,.5),.40,.70),mt('ADD',mt('MULTIPLY',gr,.75),.16));c=mix(sa,c,(.40,.385,.36))
        vo=nd('ShaderNodeTexVoronoi');vo.inputs['Scale'].default_value=62;L.new(tc,vo.inputs['Vector']);md=mt('MULTIPLY',rg(vo.outputs['Distance'],.17,.30,1,0),rg(ns(3.4),mt and .50,.66));md=mt('MULTIPLY',md,mt('ADD',mt('MULTIPLY',gr,.8),.12));c=mix(md,c,(.045,.034,.024))
        L.new(c,b.inputs['Base Color']);rr=mt('ADD',mt('MULTIPLY',sa,.55),mt('ADD',.13 if paint else .4,mt('ADD',mt('MULTIPLY',md,.6),mt('MULTIPLY',rg(ns(11,(1,1,.4),5,.6,1.),.35,.7),.16))),cl=True);L.new(rr,b.inputs['Roughness'])
        if paint:b.inputs['Coat Weight'].default_value=.5;b.inputs['Coat Roughness'].default_value=.09
dirty()
mesh('前牌糊雪',[(-.22,-2.735,.40),(.22,-2.735,.40),(.22,-2.735,.60),(-.22,-2.735,.60)],[(0,1,2,3)],snowm,T)

K.light('计程车顶灯','AREA',(.30,-.02,1.46),.40,(1,.62,.28),.10,parent=T,look=(.25,-.05,0))
K.light('计程车仪表','AREA',(.30,-.45,1.33),.10,(1,.60,.24),.05,parent=T,look=(.42,.2,1.05))
TL=[]
for k in T.children_recursive:
    if k.type=='LIGHT':TL.append(k)
hl=next(m for m in O['出租车_灯'].data.materials if m.name.startswith('大灯面'));he=next(x for x in hl.node_tree.nodes if x.type=='EMISSION').inputs['Strength']
flash=[(0,4.0),(3.2,4.0),(4.2,3.0),(5.0,3.0),(5.04,4.2),(5.55,4.2),(5.6,2.6),(5.78,2.6),(5.82,4.4),(6.25,4.4),(6.30,2.6),(6.40,2.6),(6.44,4.4),(7.4,4.0),(11.98,4.0),(12.16,.75),(18,.75)]
for t,k in flash:
    he.default_value=60*k;he.keyframe_insert('default_value',frame=F(t))
    for q in TL:
        if q.name.startswith('出租车_光'):q.data.energy=430*k;q.data.keyframe_insert('energy',frame=F(t))
for q in TL:
    if q.name.startswith('出租车_光'):K.fix(q.data)
tP=[(0,(-1.7,41,0)),(1.5,(-1.8,31.5,0)),(3.0,(-1.9,22.5,0)),(4.2,(-1.9,17.4,0)),(5.0,(-1.9,16.4,0)),(5.6,(-1.75,14.6,0)),(6.2,(-1.35,10.8,0)),(6.65,(-1.95,7.35,0)),(7.0,(-3.12,5.70,0)),(7.12,(PT.x,PT.y,0))]
lP=[(15.55,(PT.x,PT.y,0)),(16.0,(-3.62,5.21,0)),(16.7,(-4.55,4.15,0)),(17.4,(-5.45,2.2,0)),(18.1,(-5.9,-.4,0))]
def tpos(t):
    if t<7.12:return K.spline(tP,t)
    if t<15.55:return Vector((PT.x,PT.y,0))
    return K.spline(lP,t)
def tyaw(t):
    d=lambda q:(lambda v:math.atan2(v.x,-v.y) if v.length>1e-4 else None)(tpos(q+.03)-tpos(q-.03))
    if t<7.12:
        a=d(min(t,6.6)) or 0;return lerp(a,TY,ss(5.95,7.12,t))
    if t<15.55:return TY
    return lerp(TY,d(max(t,15.8)) or TY,ss(15.55,17.0,t))
def tpitch(t):
    k=max(0,t-7.05);return rad(1.4)*(ss(3.0,3.8,t)*(1-ss(4.3,5,t))+1.9*ss(6.3,6.85,t)*(1-ss(7.0,7.1,t)))-(rad(2.3)*math.exp(-2.6*k)*math.sin(k*8.5) if k>0 else 0)+rad(.55)*ss(12.0,12.35,t)*(1-ss(13.3,14.2,t))
def troll(t):
    r=0
    for a,b in((8.80,.7),(9.10,-.8),(9.40,.8),(9.72,1.2)):
        k=t-a
        if k>0:r+=rad(.62)*b*math.exp(-4.2*k)*math.sin(k*17)
    return r*(1-ss(10.38,10.46,t))
for f in range(1,N+1):
    t=(f-1)/30;p=tpos(t);T.location=(p.x,p.y,ZR+.004*noise.noise(Vector((t*9,0,0))));T.rotation_euler=(tpitch(t),rad(.12)*noise.noise(Vector((t*11,3,0)))*(.15 if 10.4<t<12.6 else 1)+troll(t),tyaw(t));T.keyframe_insert('location',frame=f);T.keyframe_insert('rotation_euler',frame=f)
K.fix(T)
bl=mat('转向灯',(.5,.2,.02),.3,emit=(1,.30,.02),es=0);be=bsdf(bl).inputs['Emission Strength'];BL=[]
for x,y,z in((.80,-2.44,.72),(.80,2.60,.84)):
    mesh('转向灯',[(x+.055*math.cos(i*PI/6),y,z+.035*math.sin(i*PI/6)) for i in range(12)],[tuple(range(12))],bl,T);BL.append(K.light('转向灯光','POINT',(x+.04,y*1.05,z),0,(1,.30,.02),.05,parent=T))
for i in range(12):
    t0=15.4+i*.68
    if t0>18:break
    for t,v in((t0-.02,0),(t0+.04,1),(t0+.34,1),(t0+.42,0)):
        be.default_value=40*v;be.keyframe_insert('default_value',frame=F(t))
        for q in BL:q.data.energy=16*v;q.data.keyframe_insert('energy',frame=F(t))

STOP=10.4
def frz(t):return t if t<STOP else STOP+.10*(1-math.exp(-(t-STOP)*1.2))
PF=[(8.80,.34,.80,.02,.23),(9.28,.36,.95,-.14,.26),(9.80,.70,.88,.08,.24)]

def haqi():
    V=[(x,y,z) for x in(0,1.35) for y in(-.34,.95) for z in(-.24,.42)];P=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    m=bpy.data.materials.new('哈气');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();L=nt.links
    def nd(t,**k):
        x=nt.nodes.new(t);[setattr(x,a,v) for a,v in k.items()];return x
    def M(op,a,b=None,c=None,cl=False):
        x=nd('ShaderNodeMath',operation=op,use_clamp=cl)
        for i,v in enumerate((a,b,c)):
            if v is None:continue
            if hasattr(v,'links'):L.new(v,x.inputs[i])
            else:x.inputs[i].default_value=v
        return x.outputs[0]
    A=lambda *v:v[0] if len(v)==1 else M('ADD',v[0],A(*v[1:]));X=lambda *v:v[0] if len(v)==1 else M('MULTIPLY',v[0],X(*v[1:]));Sb=lambda a,b:M('SUBTRACT',a,b);D=lambda a,b:M('DIVIDE',a,b)
    def st(v,a,b):
        x=nd('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');L.new(v,x.inputs['Value']);x.inputs['From Min'].default_value=a;x.inputs['From Max'].default_value=b;return x.outputs[0]
    def xyz(a,b,c):
        x=nd('ShaderNodeCombineXYZ')
        for i,v in enumerate((a,b,c)):
            if hasattr(v,'links'):L.new(v,x.inputs[i])
            else:x.inputs[i].default_value=v
        return x.outputs[0]
    def nz(v,w,sc,de,ro):
        x=nd('ShaderNodeTexNoise',noise_dimensions='4D');L.new(v,x.inputs['Vector']);L.new(w,x.inputs['W']);x.inputs['Scale'].default_value=sc;x.inputs['Detail'].default_value=de;x.inputs['Roughness'].default_value=ro;return x
    sp=nd('ShaderNodeSeparateXYZ');L.new(nd('ShaderNodeTexCoord').outputs['Object'],sp.inputs[0]);x,y,z=sp.outputs
    def val(pts):
        v=nd('ShaderNodeValue')
        for f,q in pts:v.outputs[0].default_value=q;v.outputs[0].keyframe_insert('default_value',frame=f)
        return v.outputs[0]
    tm=val([(f,frz((f-1)/30)) for f in range(int(F(8.7)),int(F(13.2)),1)]);amp=val([(F(8.7),1),(F(10.4),1),(F(11.0),.80),(F(12.0),.34),(F(13.0),0)]);drift=val([(F(8.7),0),(F(10.45),0),(F(13.0),1)])

    big=nd('ShaderNodeSeparateColor');L.new(nz(xyz(Sb(x,X(tm,.55)),y,z),X(tm,.55),3.1,2,.5).outputs['Color'],big.inputs[0])
    w1=X(M('MAXIMUM',x,0),.46);y1=A(y,X(Sb(big.outputs[0],.5),w1));z1=A(z,X(Sb(big.outputs[1],.5),w1));x1=A(x,X(Sb(big.outputs[2],.5),X(w1,.5)))
    age=D(M('LOGARITHM',M('MAXIMUM',Sb(1.0,D(M('MAXIMUM',x1,0),1.42)),.02),2.71828),-2.1);em=Sb(tm,age)
    xo=M('MAXIMUM',Sb(x1,.20),0);yc=A(X(xo,xo,.62),X(drift,.16));zc=A(X(x1,x1,.05),X(drift,.07));wy=A(.024,X(x1,.20));wz=A(.018,X(x1,.17))
    e1=D(Sb(y1,yc),wy);e2=D(Sb(z1,zc),wz);r2=A(X(e1,e1),X(e2,e2));prof=M('EXPONENT',X(r2,-1.25))
    puff=None
    for t0,d,k in((8.80,.19,.85),(9.10,.19,.95),(9.40,.19,1.0),(9.72,.90,1.0)):
        q=X(st(em,t0,t0+.06),Sb(1.0,st(em,t0+d-.05,t0+d+.07)),k);puff=q if puff is None else A(puff,q)

    fl=nz(xyz(X(em,1.5),X(e1,.62),X(e2,.50)),X(tm,.35),2.1,5,.62);fl.inputs['Distortion'].default_value=.9
    rd=Sb(1.0,X(M('ABSOLUTE',Sb(fl.outputs[0],.5)),7.0));fila=M('POWER',M('MAXIMUM',rd,0),1.8)
    f2=nz(xyz(X(em,3.4),X(e1,1.3),X(e2,1.1)),X(tm,.5),2.6,4,.6);holes=st(f2.outputs[0],.36,.62)
    body=A(X(fila,holes,1.0),X(holes,.16));edge=Sb(1.0,st(r2,1.2,3.6));thin=D(1.0,A(1.0,X(M('POWER',X(M('MAXIMUM',x1,0),2.0),1.6),1.0)));far=Sb(1.0,st(x1,.55,1.15))
    dens=X(body,prof,edge,thin,far,st(x,.0,.05),puff,amp,HD)
    pv=nd('ShaderNodeVolumePrincipled');pv.inputs['Color'].default_value=(.97,.975,.985,1);pv.inputs['Anisotropy'].default_value=.55;pv.inputs['Density Attribute'].default_value='';L.new(dens,pv.inputs['Density']);out=nd('ShaderNodeOutputMaterial');L.new(pv.outputs[0],out.inputs['Volume'])
    K.fix(nt)
    o=mesh('哈气',V,P,m,T);o.location=(.50,-.11,1.225);o.rotation_euler=(0,rad(1),rad(-4))
    for f,h in((1,True),(int(F(8.78)),False),(int(F(13.0)),True)):o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
    K.fix(o,'CONSTANT','hide_render')

    m=bpy.data.materials.new('杯热气');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();L=nt.links
    sp=nd('ShaderNodeSeparateXYZ');L.new(nd('ShaderNodeTexCoord').outputs['Object'],sp.inputs[0]);x,y,z=sp.outputs;tm=val([(1,0),(N,(N-1)/30)]);h=M('MAXIMUM',z,0)
    b=nd('ShaderNodeSeparateColor');L.new(nz(xyz(0.,0.,Sb(X(z,1.0),X(tm,.13))),X(tm,.25),9.,1,.5).outputs['Color'],b.inputs[0]);w=A(.0035,X(h,.055))
    e1=D(Sb(A(x,X(Sb(b.outputs[0],.5),h,.55)),X(h,h,.5)),w);e2=D(Sb(A(y,X(Sb(b.outputs[1],.5),h,.55)),X(h,h,.9)),w);r2=A(X(e1,e1),X(e2,e2))
    fl=nz(xyz(X(e1,.6),X(e2,.6),Sb(X(z,14.),X(tm,1.9))),X(tm,.3),1.6,3,.6);dens=X(M('EXPONENT',X(r2,-1.0)),st(fl.outputs[0],.36,.66),Sb(1.0,st(z,.05,.20)),st(z,0.,.006),34.)
    pv=nd('ShaderNodeVolumePrincipled');pv.inputs['Color'].default_value=(.97,.975,.985,1);pv.inputs['Anisotropy'].default_value=.5;pv.inputs['Density Attribute'].default_value='';L.new(dens,pv.inputs['Density']);out=nd('ShaderNodeOutputMaterial');L.new(pv.outputs[0],out.inputs['Volume']);K.fix(nt)
    V=[(x,y,z) for x in(-.05,.07) for y in(-.05,.09) for z in(0,.21)];o=mesh('杯热气',V,P,m,T);o.location=(.69,-.36,1.128)
HD=30.
def breath():
    X0,X1=.45,1.95;V=[Vector((x,y,z)) for x in(X0,X1) for y in(-1.10,.65) for z in(.74,1.90)];P=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    m=bpy.data.materials.new('白气');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();L=nt.links
    def nd(t,**k):
        x=nt.nodes.new(t)
        for a,v in k.items():setattr(x,a,v)
        return x
    def mt(op,a,b=None,c=None):
        x=nd('ShaderNodeMath',operation=op)
        for i,v in enumerate((a,b,c)):
            if v is None:continue
            if hasattr(v,'links'):L.new(v,x.inputs[i])
            else:x.inputs[i].default_value=v
        return x.outputs[0]
    def rg(v,a,b,c=0,d=1):x=nd('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');L.new(v,x.inputs[0]);[setattr(x.inputs[i+1],'default_value',q) for i,q in enumerate((a,b,c,d))];return x.outputs[0]
    tc=nd('ShaderNodeTexCoord').outputs['Object'];tot=None
    for i,(t0,dur,far,sy,cone) in enumerate(PF):
        ax=Vector((1,sy,.04)).normalized();sb=nd('ShaderNodeVectorMath',operation='SUBTRACT');L.new(tc,sb.inputs[0]);sb.inputs[1].default_value=(.52,-.30,1.235)
        dp=nd('ShaderNodeVectorMath',operation='DOT_PRODUCT');L.new(sb.outputs[0],dp.inputs[0]);dp.inputs[1].default_value=ax;x=dp.outputs['Value'];ln=nd('ShaderNodeVectorMath',operation='LENGTH');L.new(sb.outputs[0],ln.inputs[0])
        rho=mt('SQRT',mt('MAXIMUM',mt('SUBTRACT',mt('POWER',ln.outputs['Value'],2),mt('MULTIPLY',x,x)),0))
        head,tail,am,wd=[nd('ShaderNodeValue').outputs[0] for _ in range(4)]
        nz=nd('ShaderNodeTexNoise',noise_dimensions='4D');ad=nd('ShaderNodeVectorMath',operation='SUBTRACT');L.new(tc,ad.inputs[0]);L.new(ad.outputs[0],nz.inputs['Vector'])
        for a,v in(('Scale',6.5),('Detail',7),('Roughness',.60),('Distortion',.9)):nz.inputs[a].default_value=v
        for f in range(262,384):
            t=(f-1)/30;k=max(0,frz(t)-t0);hang=max(0,t-STOP);h=.12+far*(1-math.exp(-4.2*k));tl=far*.88*(1-math.exp(-2.1*max(0,k-dur)))-.05
            for q,v in((head,h),(tail,tl),(am,ss(0,.05,k)*math.exp(-.75*max(0,k-dur))*(1-ss(.35,1.7,hang))),(wd,1+.30*k+.10*hang)):q.default_value=v;q.keyframe_insert('default_value',frame=f)
            ad.inputs[1].default_value=ax*(h*.92)+Vector((0,0,.05*hang));ad.inputs[1].keyframe_insert('default_value',frame=f);nz.inputs['W'].default_value=i*7+k*1.1+hang*.10;nz.inputs['W'].keyframe_insert('default_value',frame=f)
        R_=mt('MULTIPLY',mt('ADD',.055,mt('MULTIPLY',mt('MAXIMUM',x,0),cone)),wd);a=mt('DIVIDE',rho,R_);b=mt('DIVIDE',mt('MAXIMUM',mt('SUBTRACT',x,mt('SUBTRACT',head,.16)),0),.16);c=mt('DIVIDE',mt('MAXIMUM',mt('SUBTRACT',mt('ADD',tail,.14),x),0),.14)
        d=mt('SQRT',mt('ADD',mt('ADD',mt('MULTIPLY',a,a),mt('MULTIPLY',b,b)),mt('MULTIPLY',c,c)));d=mt('ADD',d,mt('MULTIPLY',mt('SUBTRACT',.5,nz.outputs[0]),1.9))
        q=mt('MULTIPLY',mt('MULTIPLY',mt('SUBTRACT',1.0,rg(d,.55,.98)),am),mt('MULTIPLY',rg(x,.15,.31),rg(x,.25,1.02,1.7,.05)));tot=q if tot is None else mt('ADD',tot,q)
    K.fix(nt);vs=nd('ShaderNodeVolumePrincipled');vs.inputs['Color'].default_value=(.98,.98,.98,1);vs.inputs['Anisotropy'].default_value=.45;L.new(mt('MULTIPLY',tot,36.),vs.inputs['Density']);o=nd('ShaderNodeOutputMaterial');L.new(vs.outputs[0],o.inputs['Volume']);o=mesh('白气',V,P,m,T)
    for f,v in((1,True),(F(8.78),False),(F(12.2),True)):o.hide_render=v;o.keyframe_insert('hide_render',frame=f)
    K.fix(o,'CONSTANT','hide_render')
breath()
q=K.light('车里照白气','AREA',(.30,-.22,1.36),0,(1,.62,.28),.3,parent=T,look=(1.3,-.25,1.25));q.visible_camera=False
key(q.data,'energy',[(1,0),(F(7.9),.05),(F(8.6),.5),(F(12.6),.3),(F(15.0),.1),(N,.1)])

HP=Vector((.17,-.25,1.425));GR=mat('香片',(.015,.21,.055),.75,Sheen_Weight=.3);WD=mat('香片杆',(.35,.20,.09),.8);BD=mat('珠子',(.62,.05,.02),.14,Coat_Weight=1.);TH=mat('线',(.75,.7,.6),.7)
def hang(n,at):
    e=O.new(n,None);S.collection.objects.link(e);e.parent=T;e.location=at;e.empty_display_size=.03;return e
A=hang('香片_挂',HP);B1=hang('珠子_挂',HP+Vector((.012,.018,0)))
tree=[(0,.0),(.021,-.030),(.011,-.030),(.034,-.062),(.017,-.062),(.046,-.100),(.008,-.100),(.008,-.120),(-.008,-.120),(-.008,-.100),(-.046,-.100),(-.017,-.062),(-.034,-.062),(-.011,-.030),(-.021,-.030)]
k_=1.18;n_=len(tree);V=[Vector((-.0025,y*k_,z*k_-.062)) for y,z in tree]+[Vector((.0025,y*k_,z*k_-.062)) for y,z in tree]
mesh('松树香片',V,[tuple(range(n_)),tuple(reversed(range(n_,2*n_)))]+[(i,i+n_,(i+1)%n_+n_,(i+1)%n_) for i in range(n_)],GR,A)
mesh('香片线',[(-.001,-.001,0),(.001,.001,0),(.001,.001,-.064),(-.001,-.001,-.064)],[(0,1,2,3)],TH,A)
bm=bmesh.new()
for i in range(26):
    a=PI*2*i/26;bmesh.ops.create_uvsphere(bm,u_segments=10,v_segments=7,radius=.0056,matrix=Matrix.Translation((0,.024*math.sin(a),-.085+.085*math.cos(a)*(1 if math.cos(a)>0 else .9))))
me=bpy.data.meshes.new('珠子');bm.to_mesh(me);bm.free();o=O.new('珠子',me);S.collection.objects.link(o);o.parent=B1;me.materials.append(BD)
KICK=[(5.6,.25,.1),(6.3,.45,.3),(7.0,-1.0,.5),(8.75,.42,.55),(9.25,-.38,.6),(9.78,.45,-.6)]
for e,w,z,ph in((A,8.6,.95,0),(B1,7.7,.85,.7)):
    for f in range(140,520):
        t=(f-1)/30;px=py=pz=0
        for t0,fy,sx_ in KICK:
            k=t-t0
            if k>0:d=math.exp(-z*k*(1 if t<STOP else 1+.9*(t-STOP)));px+=fy*d*math.sin(w*k);py+=sx_*d*math.sin(w*1.07*k+ph);pz+=1.5*sx_*math.exp(-.8*k)*math.sin(4.1*k)
        e.rotation_euler=(max(-1.1,min(1.1,px)),max(-.9,min(.9,py*.8)),pz*.8+.25);e.keyframe_insert('rotation_euler',frame=f)

kc,ke=K.kit('taxi',parent=T) if TX else (None,None)
if kc:
    for n in('出租车_驾驶窗','出租车_驾驶窗边','玻璃水珠','车门水珠','窗框胶条','刮水胶条','白气','松树香片','香片线','珠子'):
        o=O.get(n)
        if o:O.remove(o)
    fr_=[o for o in O if o.name.startswith('转向灯') and o.type=='MESH' and (T.matrix_world.inverted()@o.matrix_world@o.data.vertices[0].co).y<0]
    for o in fr_:O.remove(o)
    TX.remove_old(tb,O['出租车_灯'])
    TX.window([(238,0),(260,1),(379,1),(423,.10),(434,.10),(450,0)])
    haqi()
    for m in bpy.data.materials:
        if m.name.startswith(('TX_paint','TX_trim','TX_seat')):
            b=next((x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'),None);c=b and b.inputs['Base Color']
            if not c:continue
            if c.is_linked:
                q=m.node_tree.nodes.new('ShaderNodeMix');q.data_type='RGBA';q.blend_type='MULTIPLY';q.inputs[0].default_value=1;l=c.links[0].from_socket;m.node_tree.links.new(l,q.inputs[6]);q.inputs[7].default_value=(.30,.23,.20,1);m.node_tree.links.new(q.outputs[2],c)
            else:c.default_value=[v*.28 for v in c.default_value[:3]]+[1]
    TX.headlight([(1,'远'),(361,'近')]);TX.meter('1240')
    TX.sway([(168,.25,.1),(190,.45,.3),(211,1.0,.5),(265,.32,.45),(274,-.3,.45),(283,.32,-.4),(293,.45,.6)],end=470)
    tt=[(1,0)]
    for i in range(12):
        f0=F(15.4+i*.68)
        if f0<N:tt+=[(f0-1,0),(f0+1,1),(f0+10,1),(f0+13,0)]
    TX.turn(tt)

bk=O['交通桶'];src=bk.data;isl={}
VC=[bk.matrix_world@v.co for v in src.vertices]
CEN=[(-1.5,1.9),(1.55,1.6),(1.3,-1.9),(-1.6,-1.7)];AT=[None,(1.95,1.05),(1.3,-1.9),(-.15,-2.75)]
own=[min(range(4),key=lambda i:(VC[p.vertices[0]].x-CEN[i][0])**2+(VC[p.vertices[0]].y-CEN[i][1])**2) for p in src.polygons];BK=[]
for i in range(4):
    vi=sorted({v for p,w in zip(src.polygons,own) if w==i for v in p.vertices});mp={v:j for j,v in enumerate(vi)}
    o=mesh(f'桶{i}',[VC[v]-Vector((*CEN[i],.5)) for v in vi],[[mp[v] for v in p.vertices] for p,w in zip(src.polygons,own) if w==i])
    for m in list(src.materials):o.data.materials.append(m)
    for p,q_ in zip(o.data.polygons,[p for p,w in zip(src.polygons,own) if w==i]):p.material_index=q_.material_index
    o.location=(*(AT[i] or CEN[i]),.60);BK.append(o)
K.vis(bk,False)
hit=None
for f in range(1,95):
    x,y,a,_,_,_=hpose((f-1)/30);d=R2(-a,CEN[0][0]-x,CEN[0][1]-y)
    if abs(d.x)<1.25 and -2.72<d.y<3:hit=f;break
b0=BK[0];p=Vector((*CEN[0],.60));vx=hpose(hit/30);vy=hpose((hit-1)/30);v=Vector((.9,(vx[1]-vy[1])*30*1.45,2.1));rot=Euler((0,0,0)).to_quaternion();om=Vector((9.5,1.5,1.2))
b0.rotation_mode='QUATERNION'
b0.location=p;b0.rotation_quaternion=rot;b0.keyframe_insert('location',frame=hit);b0.keyframe_insert('rotation_quaternion',frame=hit)
from mathutils import Quaternion
for f in range(hit+1,hit+75):
    for _ in range(4):
        dt=1/120;v.z-=9.8*dt;p+=v*dt
        up=(rot@Vector((0,0,1)));low=.12+.24+.24*abs(up.z)
        if p.z<low:
            p.z=low;v.z=abs(v.z)*.32 if abs(v.z)>.5 else 0;fr_=.93 if v.z==0 else .86;v.x*=fr_;v.y*=fr_;om*=.90
        rot=(Quaternion(om.normalized(),om.length*dt)@rot) if om.length>1e-3 else rot;rot.normalize()
        if v.z==0:
            up=rot@Vector((0,0,1));flat=Vector((up.x,up.y,0)).normalized() if (up.x**2+up.y**2)>1e-6 else Vector((0,-1,0));rot=up.rotation_difference(up.lerp(flat,.06).normalized())@rot
    b0.location=p;b0.rotation_quaternion=rot;b0.keyframe_insert('location',frame=f);b0.keyframe_insert('rotation_quaternion',frame=f)
K.fix(b0);print('NOTE 桶',hit,[round(q,2) for q in p])

def slush():
    import numpy as np
    from mathutils.kdtree import KDTree
    TR=[]
    for t in [i*.05 for i in range(361)]:
        x,y,a=hpose(t)[:3];q=tpos(t);b_=tyaw(t)
        for wx,wy in((-.83,-1.36),(.83,-1.36),(-.83,2.84),(.83,2.84)):v=Vector((x,y))+R2(a,wx,wy);TR.append(v)
        for wx,wy in((-.76,-1.45),(.76,-1.45),(-.76,1.45),(.76,1.45)):v=Vector((q.x,q.y))+R2(b_,wx,wy);TR.append(v)
    kd=KDTree(len(TR));[kd.insert((v.x,v.y,0),i) for i,v in enumerate(TR)];kd.balance()
    zx=[(-8.2,.05),(-6,.060),(-5,.077),(-4,.093),(-3,.108),(-2,.113),(-1,.118),(0,.122),(1,.118),(2,.113),(3,.107),(4,.093),(5,.077),(6,.060),(8.2,.05)];xs=[a for a,b in zx];zs=[b for a,b in zx]
    X=np.arange(-8.2,8.2,.05);Y=np.arange(-8.5,17,.05);nx,ny=len(X),len(Y);H=np.zeros((ny,nx));fb=noise.fractal
    lane=np.minimum.reduce([np.abs(X-c) for c in(-2.75,-1.25,1.9,3.5,-5.2,-6.6)])
    for j,y in enumerate(Y):
        for i,x in enumerate(X):
            h=.55*fb(Vector((x*.55,y*.30,1)),1,2,3)+.42*fb(Vector((x*2.6,y*1.8,7)),.9,2.1,3)
            h=h*.085-.004+.030*min(1,lane[i]/.45)-.018
            if h>-.02:
                d=kd.find((x,y,0))[2]
                if d<.26:h-=.055*(1-(d/.26)**3)
                elif d<.40:h+=.016*(1-abs(d-.32)/.08)
                h+=.012*noise.noise(Vector((x*13,y*13,3)))+.006*noise.noise(Vector((x*31,y*31,5)))
            H[j,i]=h
    base=np.interp(X,xs,zs)-.004;V=[(X[i],Y[j],base[i]+H[j,i]) for j in range(ny) for i in range(nx)];ok=H>-.006;F_=[]
    for j in range(ny-1):
        for i in range(nx-1):
            if ok[j,i] or ok[j,i+1] or ok[j+1,i] or ok[j+1,i+1]:n=j*nx+i;F_.append((n,n+1,n+nx+1,n+nx))
    m=mat('雪泥snow',(.3,.3,.3),.55);b=bsdf(m);nt=m.node_tree;L=nt.links;g=nt.nodes.new('ShaderNodeNewGeometry');n1=nt.nodes.new('ShaderNodeTexNoise');n1.inputs['Scale'].default_value=2.2;n1.inputs['Detail'].default_value=9;n1.inputs['Roughness'].default_value=.7;L.new(g.outputs['Position'],n1.inputs['Vector'])
    cr=nt.nodes.new('ShaderNodeValToRGB');e=cr.color_ramp.elements;e[0].position=.34;e[0].color=(.045,.038,.032,1);e[1].position=.68;e[1].color=(.42,.42,.43,1);q=e.new(.50);q.color=(.17,.155,.14,1);L.new(n1.outputs[0],cr.inputs[0]);L.new(cr.outputs[0],b.inputs['Base Color'])
    rr=nt.nodes.new('ShaderNodeMapRange');rr.inputs[1].default_value=.36;rr.inputs[2].default_value=.62;rr.inputs[3].default_value=.10;rr.inputs[4].default_value=.75;L.new(n1.outputs[0],rr.inputs[0]);L.new(rr.outputs[0],b.inputs['Roughness'])
    n2=nt.nodes.new('ShaderNodeTexNoise');n2.inputs['Scale'].default_value=70;n2.inputs['Detail'].default_value=6;L.new(g.outputs['Position'],n2.inputs['Vector']);bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.8;bp.inputs['Distance'].default_value=.012;L.new(n2.outputs[0],bp.inputs['Height']);L.new(bp.outputs[0],b.inputs['Normal'])
    o=mesh('雪泥snow',V,F_,m);o.data.polygons.foreach_set('use_smooth',[True]*len(F_))
    r=random.Random(5);V=[];P=[]
    for _ in range(5200):
        x,y=r.uniform(-7,6.5),r.uniform(-7.5,15);i=int((x+8.2)/.05);j=int((y+8.5)/.05);h=H[j,i]
        if h<-.012 or kd.find((x,y,0))[2]<.2:continue
        sz=min(.055,.006+r.expovariate(110));c=Vector((x,y,base[i]+h+sz*.25));n=len(V);k=[Vector((r.gauss(0,1),r.gauss(0,1),r.gauss(0,1))).normalized()*sz*r.uniform(.6,1.2) for _ in range(6)]
        k=[Vector((1,0,0)),Vector((0,1,0)),Vector((-1,0,0)),Vector((0,-1,0)),Vector((0,0,1)),Vector((0,0,-1))];rt=Euler((r.random()*6,r.random()*6,r.random()*6)).to_matrix()
        V+=[c+rt@Vector((a.x*sz*r.uniform(.5,1.2),a.y*sz*r.uniform(.5,1.1),a.z*sz*r.uniform(.3,.9))) for a in k];P+=[(n+a,n+(a+1)%4,n+4) for a in range(4)]+[(n+(a+1)%4,n+a,n+5) for a in range(4)]
    im=mat('冰碴snow',(.36,.37,.39),.22,Transmission_Weight=.25,IOR=1.31);mesh('冰碴snow',V,P,im);print('NOTE 雪泥',len(F_),len(P))
if RD is None:slush()

road=O['坚尼街路面'];ri=road.matrix_world.inverted()
def gz(x,y):
    h=road.ray_cast(ri@Vector((x,y,5)),Vector((0,0,-1)));return (road.matrix_world@h[1]).z if h[0] else .1
def ribbon(n,pose,wheels,t0,t1,width,step=.045,seed=0):
    V=[];P=[];A=[]
    for wi,(wx,wy) in enumerate(wheels):
        pr=None;t=t0;last=None
        while t<=t1:
            x,y,a=pose(t);c=Vector((x,y))+R2(a,wx,wy)
            if last is None or (c-last).length>step*1.2 or t+step>t1:
                w=width*(1+.18*noise.noise(Vector((c.x*3,c.y*3,wi+seed))));dd=(c-last) if last is not None else R2(a,0,-1);n_=Vector((-dd.y,dd.x)).normalized()*w/2
                if pr and n_.dot(pr[1])<0:n_=-n_
                for s in(-1,-.33,.33,1):q=c+n_*s;V.append((q.x,q.y,gz(q.x,q.y)+(.006 if abs(s)<.5 else .012)));A.append((t*30+1,abs(s)))
                k=len(V)
                if pr:P+=[(k-8+i,k-7+i,k-3+i,k-4+i) for i in range(3)]
                pr=(c,n_);last=c
            t+=step*.35
    o=mesh(n,V,P);at=o.data.attributes.new('印','FLOAT_VECTOR','POINT');at.data.foreach_set('vector',[q for a in A for q in(a[0],a[1],0)]);return o
sm=bpy.data.materials.new('刹车印');sm.use_nodes=True;nt=sm.node_tree;b=bsdf(sm);out=next(x for x in nt.nodes if x.type=='OUTPUT_MATERIAL');nn=lambda t:nt.nodes.new(t);L=nt.links
at=nn('ShaderNodeAttribute');at.attribute_name='印';sx=nn('ShaderNodeSeparateXYZ');L.new(at.outputs['Vector'],sx.inputs[0]);fv=nn('ShaderNodeValue');K_=fv.outputs[0]
for f in(1,N):K_.default_value=f;K_.keyframe_insert('default_value',frame=f)
K.fix(nt)
lt=nn('ShaderNodeMath');lt.operation='LESS_THAN';L.new(sx.outputs[0],lt.inputs[0]);L.new(K_,lt.inputs[1])
nz=nn('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=7;nz.inputs['Detail'].default_value=8;ge=nn('ShaderNodeNewGeometry');L.new(ge.outputs['Position'],nz.inputs['Vector'])
ed=nn('ShaderNodeMath');ed.operation='MULTIPLY_ADD';L.new(sx.outputs[1],ed.inputs[0]);ed.inputs[1].default_value=-.55;ed.inputs[2].default_value=.40;ad=nn('ShaderNodeMath');L.new(ed.outputs[0],ad.inputs[0]);L.new(nz.outputs[0],ad.inputs[1])
mr=nn('ShaderNodeMapRange');mr.inputs[1].default_value=.42;mr.inputs[2].default_value=.62;mr.inputs[4].default_value=.86;L.new(ad.outputs[0],mr.inputs[0]);mu=nn('ShaderNodeMath');mu.operation='MULTIPLY';L.new(mr.outputs[0],mu.inputs[0]);L.new(lt.outputs[0],mu.inputs[1])
b.inputs['Base Color'].default_value=(.022,.022,.025,1);b.inputs['Roughness'].default_value=.16
tr=nn('ShaderNodeBsdfTransparent');mx=nn('ShaderNodeMixShader');L.new(mu.outputs[0],mx.inputs[0]);L.new(tr.outputs[0],mx.inputs[1]);L.new(b.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],out.inputs[0])
wls=[(-.83,-1.36),(.83,-1.36),(-.83,2.84),(.83,2.84)]
rb=[] if RD else [ribbon('刹车印_灵车',lambda t:hpose(t)[:3],wls,0,3.0,.25),ribbon('车辙_出租车',lambda t:(*tpos(t)[:2],tyaw(t)),[(-.76,-1.45),(.76,-1.45),(-.76,1.45),(.76,1.45)],4.4,7.1,.19,seed=5),ribbon('车辙_出租车走',lambda t:(*tpos(t)[:2],tyaw(t)),[(-.76,-1.45),(.76,-1.45),(-.76,1.45),(.76,1.45)],15.6,18,.17,seed=9),ribbon('车辙_灵车走',lambda t:hpose(t)[:3],wls,16.35,18,.20,seed=3)]
for o in rb:o.data.materials.append(sm);o.visible_shadow=False
if RD:
    W4=[(-.76,-1.45),(.76,-1.45),(-.76,1.45),(.76,1.45)]
    tr_=[RD.wheel_track([hpose(i/30)[:3] for i in range(0,540,3)],x,y,w=.245) for x,y in wls]+[RD.wheel_track([(*tpos(i/30)[:2],tyaw(i/30)) for i in range(0,540,3)],x,y,w=.21) for x,y in W4]
    RD.hide_old('canal')
    RD.lay(x=(-8.4,8.4),y=(-9,38),datum=RD.canal_z,tracks=tr_,lanes=(-2.0,2.7),kerbs=((-8.4,-1),(8.4,1)),gaps=[(-6.4,6.4)],fine=[(-1.2,0,3.2)],bury='坚尼街路面',manholes=[(3.3,-1.6)])
    RD.stack((0,0,RD.canal_z(0,0)))
    RD.steam(1,N,wind=(-.93,.40),strength=1.0,at=(0,0,3.06+RD.canal_z(0,0)))
    RD.steam(1,N,wind=(-.93,.40),strength=[(1,.4),(F(3.0),.9),(F(6.4),.9),(F(7.7),0),(F(15.3),0),(F(16.6),.9),(N,1.0)],at=(-.45,.15,.35),r0=.16,rise=.35,speed=1.7,height=1.6,name='steam_leak')

rg=random.Random(804);snm=mat('扬雪',(.86,.9,.96),.7,Subsurface_Weight=.0);ico=[Vector(v).normalized() for v in((0,0,1),(.9,0,-.4),(-.5,.8,-.3),(-.4,-.8,-.4))];cl=[]
for g in range(16):
    V=[];P=[]
    for i in range(60):
        c=Vector((rg.gauss(0,.16),rg.gauss(0,.16),rg.gauss(0,.12)));r=rg.uniform(.004,.013)*(2.0 if rg.random()<.07 else 1);n=len(V);V+=[c+v*r for v in ico];P+=[(n,n+1,n+2),(n,n+2,n+3),(n,n+3,n+1),(n+1,n+3,n+2)]
    cl.append(V);o=mesh(f'扬雪{g}',V,P,snm);f0=2+int(g*4.9);wx,wy=wls[(g*3)%4];x,y,a=hpose((f0-1)/30)[:3];x2,y2,a2=hpose((f0+1)/30)[:3];c=Vector((x,y))+R2(a,wx,wy);vel=(Vector((x2,y2))-Vector((x,y)))*15*1.05
    for f in range(f0,f0+34):
        k=(f-f0)/30;o.location=(c.x+vel.x*k,c.y+vel.y*k,.14+(1.9+.5*rg.random()*0+.35*(g%3))*k-4.9*k*k);q=.35+k*2.6;o.scale=(q,q,q*.8);o.rotation_euler=(k*2,k*3,g);o.keyframe_insert('location',frame=f);o.keyframe_insert('scale',frame=f);o.keyframe_insert('rotation_euler',frame=f)
    K.fix(o)
    for f,v in((1,True),(f0,False),(f0+34,True)):o.hide_render=v;o.keyframe_insert('hide_render',frame=f)
    K.fix(o,'CONSTANT','hide_render')

def leak():
    """render script"""
    B=Vector((-.10,.18,.45));D=Vector((-.93,.40,0)).normalized();Q=Vector((-D.y,D.x,0));LEN=6.2;rs=lambda s:.34+.27*s;hz=lambda s:B.z+.55*s-.030*s*s
    V=[];P=[];n1,n2=12,14
    for i in range(n1+1):
        s=LEN*i/n1;c=B+D*s;c.z=hz(s);r=rs(s)*1.08
        for j in range(n2):a=2*PI*j/n2;q=c+Q*(r*math.cos(a))+Vector((0,0,max(.06-c.z,r*math.sin(a))));V.append(q)
    for i in range(n1):
        for j in range(n2):a,b_=i*n2+j,i*n2+(j+1)%n2;P.append((a,b_,b_+n2,a+n2))
    P+=[tuple(range(n2)),tuple(reversed(range(n1*n2,n1*n2+n2)))]
    m=bpy.data.materials.new('蒸汽_漏');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();L=nt.links
    def nd(t,**k):
        x=nt.nodes.new(t)
        for a,v in k.items():setattr(x,a,v)
        return x
    def mt(op,a,b=0,c=None):
        x=nd('ShaderNodeMath',operation=op)
        for i,v in enumerate((a,b,c)):
            if v is None:continue
            if hasattr(v,'links'):L.new(v,x.inputs[i])
            else:x.inputs[i].default_value=v
        return x.outputs[0]
    g=nd('ShaderNodeNewGeometry');sb=nd('ShaderNodeVectorMath',operation='SUBTRACT');L.new(g.outputs['Position'],sb.inputs[0]);sb.inputs[1].default_value=(B.x,B.y,0)
    def dot(v):x=nd('ShaderNodeVectorMath',operation='DOT_PRODUCT');L.new(sb.outputs[0],x.inputs[0]);x.inputs[1].default_value=v;return x.outputs['Value']
    s=mt('MAXIMUM',dot(D),0);w=dot(Q);z=dot((0,0,1));r=mt('ADD',mt('MULTIPLY',s,.27),.34);dz=mt('SUBTRACT',z,mt('ADD',B.z,mt('SUBTRACT',mt('MULTIPLY',s,.55),mt('MULTIPLY',mt('MULTIPLY',s,s),.030))))
    d=mt('DIVIDE',mt('SQRT',mt('ADD',mt('MULTIPLY',w,w),mt('MULTIPLY',dz,dz))),r)
    mp=nd('ShaderNodeMapping');L.new(g.outputs['Position'],mp.inputs[0]);l=mp.inputs['Location'];n=nd('ShaderNodeTexNoise',noise_dimensions='4D');L.new(mp.outputs[0],n.inputs['Vector'])
    for a,v in(('Scale',1.5),('Detail',5),('Roughness',.6),('Distortion',.45)):n.inputs[a].default_value=v
    for f in(1,N):
        t=(f-1)/30;l.default_value=(-D.x*1.75*t,-D.y*1.75*t,-.85*t);l.keyframe_insert('default_value',frame=f);n.inputs['W'].default_value=.55*t;n.inputs['W'].keyframe_insert('default_value',frame=f)
    fro=nd('ShaderNodeValue').outputs[0];amp=nd('ShaderNodeValue').outputs[0];fro.node.label='前沿'
    for t,v in((0,.5),(2.7,.7),(3.4,1.4),(6.2,6.6),(18,6.6)):fro.default_value=v;fro.keyframe_insert('default_value',frame=F(t))
    for t,v in((0,.45),(3.0,1.0),(6.4,1.0),(7.8,.16),(15.0,.16),(16.4,.85),(18,1.0)):amp.default_value=v;amp.keyframe_insert('default_value',frame=F(t))
    K.fix(nt)
    def rng(v,a,b_,c,e):x=nd('ShaderNodeMapRange');x.interpolation_type='SMOOTHSTEP';L.new(v,x.inputs[0]);[setattr(x.inputs[i+1],'default_value',q) for i,q in enumerate((a,b_,c,e))];return x.outputs[0]
    a=mt('SUBTRACT',mt('ADD',n.outputs[0],.10),mt('MULTIPLY',mt('POWER',d,2),.40));a=rng(a,.40,.60,0,1)
    a=mt('MULTIPLY',a,mt('MULTIPLY',rng(d,.65,1,1,0),rng(mt('SUBTRACT',s,fro),-.9,0,1,0)));a=mt('MULTIPLY',a,mt('DIVIDE',1.0,mt('ADD',1,mt('MULTIPLY',s,.32))));a=mt('MULTIPLY',mt('MULTIPLY',a,rng(s,4.4,LEN,1,0)),mt('MULTIPLY',amp,3.4))
    vs=nd('ShaderNodeVolumePrincipled');vs.inputs['Color'].default_value=(.97,.97,.98,1);vs.inputs['Anisotropy'].default_value=.45;L.new(a,vs.inputs['Density']);o=nd('ShaderNodeOutputMaterial');L.new(vs.outputs[0],o.inputs['Volume']);o=mesh('蒸汽_漏',V,P,m);return o
if RD is None:leak()
for n in('井盖汽-47','井盖汽31'):
    if n in O:K.vis(O[n],False)

EXPO=[(0,0),(6.5,0),(7.7,1.7),(15.3,1.7),(16.4,0),(18,0)]
for t,v in EXPO:S.view_settings.exposure=v;S.view_settings.keyframe_insert('exposure',frame=F(t))
EX=lambda t:next(lerp(a[1],b[1],(t-a[0])/(b[0]-a[0])) for a,b in zip(EXPO,EXPO[1:]) if t<=b[0])
def TW(x,y,z):v=R2(TY,x,y)+PT;return Vector((v.x,v.y,z+ZR))
def HW(x,y,z):v=R2(YAW,x,y)+PH;return Vector((v.x,v.y,z+ZR))
CW=TW(2.44,-1.17,1.115);W0=TW(.80,-.29,1.145);W1=TW(.93,-.28,1.165)
RG=TW(.72,.50,1.235);CR=TW(2.42,-.78,1.12)
pos=[(0,(-1.0,-4.6,.36)),(1.4,(-1.25,-4.8,.36)),(3.0,(-2.3,-4.3,.44)),(4.2,(-3.75,-2.6,.62)),(5.3,(-4.45,-.7,.84)),(6.3,(-4.10,.9,1.02)),(7.2,(-3.05,2.05,1.12)),(7.9,CW+Vector((-.07,-.05,-.01))),(8.8,CW),(9.4,CW+(CW-W0)*.04),(10.4,CW+(CW-W0)*.025),(10.7,CW+(CW-W0)*.03),(11.9,CR),(12.3,CR+Vector((.01,.01,0))),(13.3,CW),(14.9,CW-(CW-W0)*.07),(15.5,CW-(CW-W0)*.05),(16.2,(-2.85,1.15,1.02)),(17.0,(-2.75,-1.35,.70)),(17.6,(-2.35,-3.1,.52)),(18,(-2.10,-3.9,.46))]
aim=[(0,(-1.0,12,1.0)),(1.4,(-.95,6,.95)),(3.0,(-.75,2.0,.95)),(4.2,(-1.0,2.0,1.0)),(5.3,(-1.7,6.0,1.0)),(6.3,(-2.3,8.0,1.0)),(7.2,(-3.2,5.7,1.1)),(7.9,W0),(8.7,W0),(9.3,W1),(10.6,W1),(11.9,RG),(12.35,RG),(13.4,W0),(15.4,W0),(16.2,(-3.2,5.2,1.12)),(17.0,(-1.9,3.2,1.05)),(17.6,(-1.25,2.3,1.0)),(18,(-1.05,2.0,.98))]
lens=[(0,58),(1.6,55),(3,46),(4.2,46),(5.3,52),(6.3,56),(7.2,66),(8.0,82),(8.8,85),(15.2,86),(16.3,50),(17.2,42),(18,42)]
fo=[(0,(-1.2,10,1.0)),(1.5,(-1.2,5,1)),(3.0,(-1.3,1.9,.9)),(4.2,(-1.5,1.9,1.)),(5.3,(-2.3,2.9,1.0)),(6.2,(-2.8,4.4,1.0)),(6.9,(-3.6,5.0,1.0)),(7.3,W0),(10.7,W0),(11.7,RG+(RG-CR)*.55),(12.5,RG+(RG-CR)*.55),(13.3,W0),(15.4,W0),(16.4,(-2.9,5.2,1)),(17.1,(-1.6,1.7,1)),(18,(-1.4,1.6,1))]
cam=K.camera(N,pos,aim,lens,fo,fstop=[(0,2.8),(3,2.8),(7,4),(8.0,5),(15.2,5),(16.4,3.2),(18,2.8)],shake=.0045,rot=.13,seed=4);cam.data.dof.aperture_ratio=1.33
for t0,am in((2.95,.02),(7.05,.008)):K.T.shake_camera(cam,int(F(t0)),am,12)
look.lowkey(key=['出租车_光','灵车','歌的光','车里照白气','计程车','转向灯光','蒸汽光'],fill=.055)
O['蒸汽光.001'].hide_render=True;O['蒸汽光'].data.color=(1,.62,.32)
e_=O['蒸汽光'].data;key(e_,'energy',[(1,e_.energy*1.5),(F(5.8),e_.energy*1.5),(F(7.4),e_.energy*.004),(F(15.4),e_.energy*.004),(F(16.4),e_.energy*1.5)])

gm_=bpy.data.materials.new('眩光glass');gm_.use_nodes=True;nt=gm_.node_tree;nt.nodes.clear();L=nt.links;nn=lambda t:nt.nodes.new(t)
tc=nn('ShaderNodeTexCoord');vl=nn('ShaderNodeVectorMath');vl.operation='LENGTH';L.new(tc.outputs['Object'],vl.inputs[0])
def _m(op,a,b_):
    x=nn('ShaderNodeMath');x.operation=op
    for i,v in enumerate((a,b_)):
        if hasattr(v,'links'):L.new(v,x.inputs[i])
        else:x.inputs[i].default_value=v
    return x.outputs[0]
r_=vl.outputs['Value'];fall=_m('MULTIPLY',_m('DIVIDE',1.0,_m('ADD',.0022,_m('MULTIPLY',r_,r_))),_m('POWER',_m('MAXIMUM',_m('SUBTRACT',1.0,r_),0),2.0))
oi=nn('ShaderNodeObjectInfo');sc_=nn('ShaderNodeSeparateColor');L.new(oi.outputs['Color'],sc_.inputs[0]);em_=nn('ShaderNodeEmission');em_.inputs[0].default_value=(1,.93,.82,1);L.new(_m('MULTIPLY',fall,_m('MULTIPLY',sc_.outputs[0],.030)),em_.inputs[1]);tr=nn('ShaderNodeBsdfTransparent');ad=nn('ShaderNodeAddShader');L.new(em_.outputs[0],ad.inputs[0]);L.new(tr.outputs[0],ad.inputs[1]);ou=nn('ShaderNodeOutputMaterial');L.new(ad.outputs[0],ou.inputs[0])
def glare(par,at,name,fn,f0,f1):
    o=mesh(name,[(math.cos(i*PI/16),math.sin(i*PI/16),0) for i in range(32)],[tuple(range(32))],gm_,par);o.location=at;q=o.constraints.new('TRACK_TO');q.target=cam;q.track_axis='TRACK_Z';q.up_axis='UP_Y';o.visible_diffuse=o.visible_glossy=o.visible_shadow=o.visible_volume_scatter=o.visible_transmission=False
    for f in range(f0,f1,2):o.color=(fn((f-1)/30),1,1,1);o.keyframe_insert('color',frame=f)
def flv(t):
    for a,b in zip(flash,flash[1:]):
        if a[0]<=t<=b[0]:return lerp(a[1],b[1],(t-a[0])/max(1e-6,b[0]-a[0]))
    return flash[-1][1]
def facing(o_,yaw,t):
    c=K.spline(pos,t)-o_;d=R2(yaw,0,-1);return max(0,c.x*d.x+c.y*d.y)/max(.1,c.length)
for sx in(-1,1):
    glare(T,(sx*.74,-2.80,.70),f'眩光_出租车{sx}',lambda t:flv(t)*facing(tpos(t),tyaw(t),t)**5*min(1.0,(K.spline(pos,t)-tpos(t)).length/6)**1.5,1,541)
    glare(R,(sx*.72,-2.45,.74),f'眩光_灵车{sx}',lambda t:.55*(2.4 if 15.98<t<16.26 else 1)*facing(Vector((*hpose(t)[:2],0)),hpose(t)[2],t)**6,1,541)

q=K.light('窗段主光','AREA',(1.36,2.55,1.80),0,(1,.58,.25),.16,parent=T,look=(.95,-.4,1.15));q.visible_camera=False;key(q.data,'energy',[(1,0),(F(6.6),0),(F(7.6),22),(F(15.3),22),(F(16.3),0),(N,0)])
FADE=[(1,1),(F(6.6),1),(F(7.6),.02),(F(15.3),.02),(F(16.4),1),(N,1)]
KEEP=('出租车_光','灵车','歌的光','车里照白气','计程车','转向灯光','蒸汽光','窗段主光')
for d in {o.data for o in S.objects if o.type=='LIGHT' and not any(k in o.name for k in KEEP)}:
    if not (d.animation_data and d.animation_data.action):e0=d.energy;key(d,'energy',[(f,e0*v) for f,v in FADE])

def mirror():
    from mathutils.bvhtree import BVHTree
    src=[o for o in R.children_recursive if o.type=='MESH' and any(o.users_collection[0].name.startswith(k) for k in('CASKET_SHELL','CASKET_LID','CASKET_HANDLES','ROSES_FULL')) and not o.hide_render]
    if not src:print('NOTE 没有棺材可映');return
    S.frame_set(int(F(12.0)));bpy.context.view_layer.update();iT=T.matrix_world.inverted();iR=R.matrix_world.inverted();c=iT@CR;g=iT@RG
    rw=O.get('taxi_rear_window') or tb;h=rw.ray_cast(rw.matrix_world.inverted()@CR,(rw.matrix_world.inverted()@RG-rw.matrix_world.inverted()@CR).normalized());h=(h[0],iT@rw.matrix_world@h[1],(iT@rw.matrix_world).to_3x3()@h[2],h[3]);print('NOTE 玻璃',rw.name,h[0],[round(q,2) for q in h[1]],[round(q,2) for q in h[2]])
    P0=h[1] if h[0] else g;n=h[2].normalized() if h[0] else Vector((.91,0,.41));n=n if n.dot(c-P0)>0 else -n
    v=(P0-c).normalized();ax=Vector((-v.y,v.x,0)).normalized();up=Vector((0,0,1));vf=ax.cross(up)
    ctr=P0+v*1.75;M=Matrix((ax,vf,up)).transposed().to_4x4();M=Matrix.Translation(ctr)@Matrix.Diagonal((1,1,1.7,1))@M@Euler((0,0,rad(-90)+rad(14))).to_matrix().to_4x4()@Matrix.Translation((0,-1.75,-1.32))
    H_=Matrix.Translation(P0)@(Matrix.Identity(3)-2*Matrix([[n[i]*n[j] for j in range(3)] for i in range(3)])).to_4x4()@Matrix.Translation(-P0)
    e=O.new('镜像根',None);S.collection.objects.link(e);e.parent=T
    col=bpy.data.collections.new('镜像');S.collection.children.link(col);rc=bpy.data.collections.new('镜像受光')
    base=H_@M
    for o in src:
        k=O.new('镜_'+o.name,o.data);col.objects.link(k);rc.objects.link(k)
        for i,sl in enumerate(o.material_slots):
            if sl.link=='OBJECT':k.material_slots[i].link='OBJECT';k.material_slots[i].material=sl.material
        k.parent=e;k.matrix_local=base@(iR@o.matrix_world)
        k.visible_camera=k.visible_diffuse=k.visible_shadow=k.visible_transmission=k.visible_volume_scatter=False
        for f,v_ in((1,True),(F(10.5),False),(F(13.4),True)):k.hide_render=v_;k.keyframe_insert('hide_render',frame=f)
        K.fix(k,'CONSTANT','hide_render')
    d=(H_.to_3x3()@ax)
    for t,x in((10.4,-.42),(13.4,.42)):e.location=d*x;e.keyframe_insert('location',frame=F(t))
    K.fix(e)
    p=base@Vector((-1.1,2.3,2.4));q=K.light('镜像灯','AREA',p,0,(1,.72,.44),.4,parent=T,look=base@Vector((0,1.9,1.4)));q.visible_camera=q.visible_glossy=False;q.light_linking.receiver_collection=rc
    key(q.data,'energy',[(1,0),(F(10.4),0),(F(11.0),90),(F(11.98),90),(F(12.3),26),(F(13.3),0),(N,0)])
mirror()

for o in R.children_recursive:
    if o.type in('MESH','CURVE','FONT') and not o.hide_render and not o.name.startswith('灵车外壳') and not (o.animation_data and o.animation_data.action and any('hide_render' in c.data_path for c in K.curves(o))):
        for f,h in((1,False),(int(F(7.75)),True),(int(F(15.45)),False)):o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
        K.fix(o,'CONSTANT','hide_render')

for m in bpy.data.materials:
    if m.name.startswith('S16_slit_glow') and m.node_tree:
        for x in m.node_tree.nodes:
            if x.type=='GROUP' and 'Strength' in x.inputs and not x.inputs['Strength'].is_linked:
                q=x.inputs['Strength'];print('NOTE 底缝光',m.name)
                for f in range(1,int(F(15.6)),6):q.default_value=.85+.25*math.sin(f*.21);q.keyframe_insert('default_value',frame=f)
                q.default_value=0;q.keyframe_insert('default_value',frame=int(F(15.6))+1);K.fix(m.node_tree)
for m in bpy.data.materials:
    if m.node_tree and m.users and any(k in m.name for k in('霓','招牌','灯箱','匾','窗灯','晕','红绿','信号')):
        for x in m.node_tree.nodes:
            k='Emission Strength' if x.type=='BSDF_PRINCIPLED' else 'Strength' if x.type=='EMISSION' else None
            if k and not x.inputs[k].is_linked and not m.node_tree.animation_data:
                q=x.inputs[k];e0=q.default_value*.30
                if e0>0:
                    for f,v in FADE:q.default_value=e0*(v if v==1 else .035);q.keyframe_insert('default_value',frame=f)
for x in S.world.node_tree.nodes:
    if x.type=='BACKGROUND' and not x.inputs[1].is_linked:x.inputs[1].default_value*=.35
look.wear(.9,skip=('TX_','road_','initialShadingGroup','lambert','白气','雪泥','冰碴','刹车印','香片','珠子','胶条','灯'))
if RD:RD.snow(cam,(1,N),density=1.0,wind=(-1.0,.45),seed=804,avoid=[(O['HEARSE'],(-1.0,-2.6,.2),(1.0,3.8,1.75)),(T,(-1.0,-2.7,.2),(.95,2.7,1.55))])
look.haze(.0045,box=((-12,-14,-.2),(12,46,9)))

def S_pt(L,t):return K.spline(L,t)
def cull():
    cd=[]
    for i in range(0,109):
        t=i/6;a=S_pt(pos,t);b=S_pt(aim,t);M=Matrix.Translation(a)@(b-a).to_track_quat('-Z','Y').to_matrix().to_4x4();k=18/S_pt(lens,t);cd.append((M.inverted(),a,k*1.25,k*.5625*1.35))
    bpy.context.view_layer.update();n=q=0;dead=set()
    mov=lambda o:any(x.animation_data and x.animation_data.action for x in [o]+[p for p in par(o)])
    def par(o):
        while o.parent:o=o.parent;yield o
    for o in list(S.objects):
        if o.type not in('MESH','CURVE','FONT','EMPTY') or o.hide_render or mov(o) or (o.type=='EMPTY' and not o.instance_collection) or o.modifiers and any(m.type=='NODES' for m in o.modifiers):continue
        if o.type=='EMPTY':continue
        bb=[o.matrix_world@Vector(v) for v in o.bound_box];ce=sum(bb,Vector())/8;r=max((v-ce).length for v in bb)
        if r>40 or (ce-Vector((-1.5,3,1))).length-r<7:continue
        if any(o.name.startswith(k) for k in('街灯','钠灯','镜')):continue
        see=False
        for iM,_,ax,ay in cd:
            c=iM@ce;d=-c.z
            if d>-r and abs(c.x)<max(d,0)*ax+r*1.15 and abs(c.y)<max(d,0)*ay+r*1.15:see=True;break
        if not see:o.hide_render=o.hide_viewport=True;n+=1;q+=len(o.data.polygons) if o.type=='MESH' else 0
    print('NOTE 藏掉整条都看不见的',n,'件',q,'面')
cull()
K.T.finish(K.S.camera)
