
import bpy,math,os,random
import numpy as np
from mathutils import Vector,Matrix,Euler,noise
HERE=os.path.dirname(os.path.abspath(__file__));bpy.ops.wm.read_factory_settings(use_empty=True)
D=bpy.data;S=bpy.context.scene;C=D.collections.new('mirror');S.collection.children.link(C);R=random.Random(34);mm=.001

HX,HY=125.,32.6;N=384
def corner():
    P=[];n=4000
    def q(cx,cy,r,a0,a1):
        for i in range(60):a=math.radians(a0+(a1-a0)*i/59);P.append((cx+r*math.cos(a),cy+r*math.sin(a)))
    top=lambda x:HY-1.7*(x/HX)**2;bot=lambda x:-HY+1.1*(x/HX)**2
    rb,rt=21.,25.
    for i in range(40):x=(HX-rb-1.5)*i/39;P.append((x,bot(x)))
    q(HX-rb-1.8,bot(HX-rb)+rb,rb,-88,-4);q(HX-rt,top(HX-rt)-rt,rt,2,88)
    for i in range(80):x=(HX-rt)*(1-2*(i+.5)/80);P.append((x,top(x)))
    q(-HX+rt,top(HX-rt)-rt,rt,92,178);q(-HX+rb+1.8,bot(HX-rb)+rb,rb,184,268)
    for i in range(40):x=-(HX-rb-1.5)*(1-i/40);P.append((x,bot(x)))
    P=np.array(P);
    for _ in range(3):P=(np.roll(P,1,0)+2*P+np.roll(P,-1,0))/4
    s=np.r_[0,np.cumsum(np.hypot(*(np.roll(P,-1,0)-P).T))];t=np.linspace(0,s[-1],N,endpoint=False);Q=np.r_[P,P[:1]]
    return np.c_[np.interp(t,s,Q[:,0]),np.interp(t,s,Q[:,1])],s[-1]
O,PER=corner();T=np.roll(O,-1,0)-np.roll(O,1,0);T/=np.hypot(*T.T)[:,None];NO=np.c_[T[:,1],-T[:,0]]
O=O-NO*np.array([.07*noise.noise((3*p[0]/40,3*p[1]/40,1.7)) for p in O])[:,None]
def ring(d):return O-NO*d
class M:
    def __init__(s):s.v=[];s.f=[];s.m=[];s.uv=[]
    def loft(s,rings,close=True,mat=0,uv=None,capa=False,capb=False):
        n=len(rings[0]);b=len(s.v);
        for r in rings:s.v+= [tuple(p) for p in r]
        for i in range(len(rings)-1):
            for j in range(n if close else n-1):
                k=(j+1)%n;s.f.append((b+i*n+j,b+i*n+k,b+(i+1)*n+k,b+(i+1)*n+j));s.m.append(mat);s.uv.append(uv(i,j,n) if uv else None)
        for c,i in((capa,0),(capb,len(rings)-1)):
            if c:
                r=rings[i];s.v.append(tuple(np.mean(np.array(r),0)));z=len(s.v)-1
                for j in range(n):s.f.append((z,b+i*n+(j+1)%n,b+i*n+j) if i==0 else (z,b+i*n+j,b+i*n+(j+1)%n));s.m.append(mat);s.uv.append(None)
    def obj(s,name,mats,parent=None,xf=None,sharp=40):
        me=D.meshes.new(name);V=[Vector(p) for p in s.v]
        if xf:V=[xf@p for p in V]
        me.from_pydata([p*mm for p in V],[],s.f);[me.materials.append(m) for m in mats]
        l=me.uv_layers.new(name='UVMap')
        for p,k,u in zip(me.polygons,s.m,s.uv):
            p.material_index=k
            if u:
                for li,c in zip(p.loop_indices,u):l.data[li].uv=c
        import bmesh;bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
        bm.to_mesh(me);bm.free();me.shade_smooth();me.set_sharp_from_angle(angle=math.radians(sharp));o=D.objects.new(name,me);C.objects.link(o);o.parent=parent;return o

IM={k:D.images.load(f'{HERE}/tex/mirror_{k}.jpg') for k in('dirt','silver','shell','grain')}
for i in IM.values():i.colorspace_settings.name='Non-Color';i.pack()
class G:
    def __init__(s,name):
        s.m=D.materials.new(name);s.t=s.m.node_tree;s.t.nodes.clear();s.out=s.n('OutputMaterial');f=s.t.nodes.new('NodeFrame');f.name='LOOK';f.label='look.wear 不要再叠'
    def put(s,i,v):
        if isinstance(v,bpy.types.NodeSocket):s.t.links.new(v,i)
        else:i.default_value=v
    def n(s,k,prop={},**v):
        x=s.t.nodes.new('ShaderNode'+k)
        for a,b in prop.items():setattr(x,a,b)
        for a,b in v.items():s.put(x.inputs[a.replace('_',' ')],b)
        return x
    def ma(s,op,*v):
        x=s.t.nodes.new('ShaderNodeMath');x.operation=op
        for i,a in enumerate(v):s.put(x.inputs[i],a)
        return x.outputs[0]
    def ramp(s,x,a,b,c=0.,d=1.):
        q=s.n('MapRange',dict(interpolation_type='SMOOTHSTEP'))
        for i,v in enumerate((x,a,b,c,d)):s.put(q.inputs[i],v)
        return q.outputs[0]
    def mix(s,f,a,b):
        x=s.t.nodes.new('ShaderNodeMix');x.data_type='RGBA';s.put(x.inputs[0],f);s.put(x.inputs[6],a);s.put(x.inputs[7],b);return x.outputs[2]
    def img(s,k,box=0,**v):
        x=s.n('TexImage',dict(image=IM[k]));
        if box:x.projection='BOX';x.projection_blend=.35
        for a,b in v.items():s.put(x.inputs[a],b)
        return x.outputs[0]
    def grain(s,tile=.058,rot=(0,0,0)):
        c=s.n('TexCoord');mp=s.n('Mapping');s.put(mp.inputs[0],c.outputs['Object']);mp.inputs['Scale'].default_value=(1/tile,)*3;mp.inputs['Rotation'].default_value=rot;return s.img('grain',1,Vector=mp.outputs[0])
    def up(s):
        g=s.n('NewGeometry');z=s.n('SeparateXYZ',Vector=g.outputs['Normal']);return z.outputs[2],g
def plastic(name,col=(.0135,.013,.0125,1),rough=.47,grain=.5,wear=True):
    g=G(name);h=g.grain();z,geo=g.up();no=g.n('TexNoise',Scale=95.,Detail=5.,Roughness=.62);tc=g.n('TexCoord');g.put(no.inputs['Vector'],tc.outputs['Object']);no=no.outputs[0]
    if wear:sp=g.n('SeparateColor',Color=g.img('shell'));pol,gr,sc=sp.outputs[0],sp.outputs[1],sp.outputs[2]
    else:
        e=g.ramp(geo.outputs['Pointiness'],.505,.56);pol,gr,sc=g.ma('MULTIPLY',e,.7),g.ramp(no,.55,.8,0,.5),g.ma('MULTIPLY',g.ramp(no,.68,.72),.3)
    dust=g.ma('MULTIPLY',g.ramp(z,.35,.95),g.ramp(no,.36,.62,.25,1.));valley=g.ramp(h,.62,.30)
    dust=g.ma('MULTIPLY',dust,g.ma('SUBTRACT',1.,g.ma('MULTIPLY',pol,.75)));dust=g.ma('MULTIPLY',dust,g.ma('ADD',.45,g.ma('MULTIPLY',valley,.55)))
    c=g.mix(g.ma('MULTIPLY',dust,.42),col,(.17,.155,.135,1));c=g.mix(g.ma('MULTIPLY',sc,.5),c,(.075,.072,.068,1));c=g.mix(g.ma('MULTIPLY',gr,.35),c,(.024,.021,.018,1))
    r=g.ma('ADD',rough,g.ma('MULTIPLY',g.ma('SUBTRACT',no,.5),.18));r=g.ma('SUBTRACT',r,g.ma('MULTIPLY',pol,.27));r=g.ma('SUBTRACT',r,g.ma('MULTIPLY',gr,.13));r=g.ma('ADD',r,g.ma('MULTIPLY',dust,.35))
    k=g.ma('MULTIPLY',grain,g.ma('SUBTRACT',1.,g.ma('MULTIPLY',pol,.85)))
    b1=g.n('Bump',Distance=.00010,Height=h,Strength=k);b2=g.n('Bump',Distance=.00012,Height=g.ma('SUBTRACT',1.,sc),Strength=.6,Normal=b1.outputs[0]) if wear else b1
    p=g.n('BsdfPrincipled',Base_Color=c,Roughness=r,IOR=1.5,Normal=b2.outputs[0]);g.put(g.out.inputs[0],p.outputs[0]);return g.m
def simple(name,col,rough,metal=0.,bump=0.,scale=300.,**k):
    g=G(name);no=g.n('TexNoise',Scale=scale,Detail=5.,Roughness=.6);tc=g.n('TexCoord');g.put(no.inputs['Vector'],tc.outputs['Object']);z,_=g.up()
    c=g.mix(g.ramp(no.outputs[0],.45,.7,0,.5),col,tuple(x*.45 for x in col[:3])+(1,));c=g.mix(g.ma('MULTIPLY',g.ramp(z,.4,1),.3),c,(.16,.145,.125,1))
    p=g.n('BsdfPrincipled',Base_Color=c,Roughness=g.ma('ADD',rough,g.ma('MULTIPLY',g.ma('SUBTRACT',no.outputs[0],.5),.3)),Metallic=metal)
    if bump:p.inputs['Normal'];g.put(p.inputs['Normal'],g.n('Bump',Distance=.0002,Height=no.outputs[0],Strength=bump).outputs[0])
    g.put(g.out.inputs[0],p.outputs[0]);return g.m
SHELL=plastic('N_镜壳皮纹塑料');PLA=plastic('N_镜座塑料',rough=.42,grain=.18,wear=False);DARK=simple('N_镜缝暗',(.004,.004,.004,1),.8)
STEEL=simple('N_镜螺钉',(.32,.31,.30,1),.38,1.,.2);RUB=simple('N_镜护套胶',(.012,.012,.012,1),.62,0,.3,900.)

g=G('N_镜面');p=g.n('BsdfPrincipled',Base_Color=(.965,.985,.972,1),Roughness=.0,IOR=1.52,Transmission_Weight=1.);g.put(g.out.inputs[0],p.outputs[0]);GLASS=g.m
g=G('N_镜背银玻璃');uv=g.n('UVMap',dict(uv_map='UVMap'));k=g.img('silver',Vector=uv.outputs[0])
s=g.n('BsdfPrincipled',Base_Color=(.90,.905,.89,1),Metallic=1.,Roughness=.0);q=g.n('BsdfPrincipled',Base_Color=(.012,.010,.008,1),Roughness=.6);x=g.n('MixShader');g.put(x.inputs[0],g.ma('MULTIPLY',k,.96));g.put(x.inputs[1],s.outputs[0]);g.put(x.inputs[2],q.outputs[0]);g.put(g.out.inputs[0],x.outputs[0]);SILVER=g.m
g=G('N_镜面脏玻璃膜');sp=g.n('SeparateColor',Color=g.img('dirt'));a,b,c=sp.outputs
def lay(base,sh,f):
    x=g.n('MixShader');g.put(x.inputs[0],f);g.put(x.inputs[1],base);g.put(x.inputs[2],sh);return x.outputs[0]
v=g.n('Value');v.label='脏';v.name='脏';v.outputs[0].default_value=1.;V=v.outputs[0]
L=g.n('BsdfTransparent').outputs[0]
L=lay(L,g.n('BsdfAnisotropic',Color=(.92,.90,.86,1),Roughness=.34).outputs[0],g.ma('MULTIPLY',g.ma('MULTIPLY',a,.115),V))
L=lay(L,g.n('BsdfAnisotropic',Color=(.9,.92,.94,1),Roughness=.42).outputs[0],g.ma('MULTIPLY',g.ma('MULTIPLY',c,.030),V))
L=lay(L,g.n('BsdfDiffuse',Color=(.50,.47,.42,1)).outputs[0],g.ma('MULTIPLY',g.ma('MULTIPLY',b,.20),V));g.put(g.out.inputs[0],L);FILM=g.m

turn=D.objects.new('后视镜_转',None);C.objects.link(turn);turn.empty_display_size=.05;turn.rotation_mode='XYZ'
B0=Vector((0,3.,-24.))
PR=[(6.3,-1.95),(5.75,-1.75),(5.55,-1.2),(5.46,-.4),(5.3,.45),(4.95,1.25),(4.4,1.95),(3.7,2.45),(2.95,2.68),(2.2,2.6),(1.5,2.2),(.9,1.5),(.42,.55),(.14,-.6),(0,-2.),
    (-.05,-4.),(-.10,-7.6),
    (-.06,-7.95),(.10,-8.12),(.42,-8.18),(.60,-8.32),(.62,-8.6),(.46,-8.78),(.12,-8.84),(-.02,-9.0),(.02,-9.3),(.18,-12.),(.5,-15.),(1.1,-18.),(2.3,-21.),(4.2,-23.6),(7.0,-26.0),(10.6,-27.9),(14.6,-29.3),(18.6,-30.2)]
rs=[]
def warp(x,y,z):return .10*noise.noise((x/33,y/21,z/14+4))
for d,z in PR:
    r=ring(d);rs.append([(x,y,z+(warp(x,y,z) if z<-1.5 else .04*noise.noise((x/30,y/30,2)))) for x,y in r])
E=np.array(rs[-1])
hole=[]
for x,y in O:a=math.atan2(y*3.8,x);hole.append((16.*math.cos(a),16.*math.sin(a)+B0.y,-32.3))
for k,z in((.16,-31.),(.36,-31.7),(.58,-32.15),(.80,-32.35),(.94,-32.4)):rs.append([(p[0]*(1-k)+q[0]*k,p[1]*(1-k)+q[1]*k,z) for p,q in zip(E,hole)])
rs.append(hole);rs.append([(x*.94,(y-B0.y)*.94+B0.y,-32.0) for x,y,_ in hole]);rs.append([(x*.92,(y-B0.y)*.92+B0.y,-28.) for x,y,_ in hole])
P0=np.array([np.mean([np.linalg.norm(np.subtract(a,b)) for a,b in zip(rs[i],rs[i+1])]) for i in range(len(rs)-1)]);vv=np.r_[0,np.cumsum(P0)];vv=vv/vv[-1]
print('v 顶/外角',vv[8].round(3),vv[12].round(3));m=M();m.loft(rs,uv=lambda i,j,n:[(j/n,vv[i]),((j+1)/n,vv[i]),((j+1)/n,vv[i+1]),(j/n,vv[i+1])]);m.obj('后视镜_壳',[SHELL],turn,sharp=60)

WE=math.radians(.45);af=1.52*WE;ab=af-WE;ZF=-.15;TH=3.2;OUT=5.15;BE=2.9
zf=lambda y:ZF+math.tan(af)*y;zb=lambda y:ZF-TH+math.tan(ab)*y
gl=M();o0,o1,o2=ring(OUT),ring(OUT+.35),ring(OUT+BE)
gu=lambda x,y:((x+124)/248,(y+31)/62)
def grid(edge,z,mat,flip,name=None,film=False):
    pass
gl.loft([[(x,y,zf(y)-0) for x,y in o2],[(x,y,zf(y)-.10) for x,y in (o2*.88+o1*.12)],[(x,y,zf(y)-.72) for x,y in o1],[(x,y,zf(y)-.95) for x,y in o0],[(x,y,zb(y)) for x,y in o0]])
n0=0
b=len(gl.v);gl.f.append(tuple(range(0,N)));gl.m.append(0);gl.uv.append(None)
bk=4*N;gl.f.append(tuple(range(bk+N-1,bk-1,-1)));gl.m.append(1);gl.uv.append([gu(*o0[j]) for j in range(N-1,-1,-1)])
go=gl.obj('后视镜_镜面',[GLASS,SILVER],turn,sharp=6)
me=go.data
for pl in me.polygons:
    if pl.material_index==1:
        for li in pl.loop_indices:c=me.vertices[me.loops[li].vertex_index].co/mm;me.uv_layers[0].data[li].uv=gu(c.x,c.y)

import bmesh
for s,nm in((0,'后视镜_脏'),):
    bm=bmesh.new();vs=[bm.verts.new((x*mm,y*mm,(zf(y)+.03)*mm)) for x,y in ring(OUT+BE+.02)];bm.faces.new(vs);bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,0),plane_no=(1,0,0));me=D.meshes.new(nm);bm.normal_update();bm.to_mesh(me);bm.free();l=me.uv_layers.new(name='UVMap')
    for pl in me.polygons:
        left=pl.center.x<0
        for li in pl.loop_indices:
            c=me.vertices[me.loops[li].vertex_index].co/mm;u,w=gu(c.x,c.y);l.data[li].uv=((u*2,.5+w*.5) if left else (u*2-1,w*.5))
    me.materials.append(FILM);o=D.objects.new(nm,me);C.objects.link(o);o.parent=turn
    for a in('visible_shadow','visible_diffuse','visible_glossy'):setattr(o,a,False)
go.visible_shadow=False

def rrect(w,h,r,n=8,cx=0,cy=0):
    P=[]
    for sx,sy,a in((1,-1,-90),(1,1,0),(-1,1,90),(-1,-1,180)):
        for i in range(n):t=math.radians(a+90*i/(n-1));P.append((cx+sx*(w/2-r)+r*math.cos(t),cy+sy*(h/2-r)+r*math.sin(t)))
    return P
m=M();yb=-HY
fr=lambda w,h,r,y:[(x,y,z-12.4) for x,z in rrect(w,h,r)]
m.loft([fr(34,8.6,2.2,yb+1.6),fr(34,8.6,2.2,yb-.75),fr(33.3,7.9,1.9,yb-1.15),fr(31.2,5.8,1.4,yb-1.15),fr(30.8,5.4,1.2,yb-.8)]);m.obj('后视镜_槽框',[PLA],turn)
m=M();m.loft([fr(30.9,5.5,1.2,yb-.85),fr(30.7,5.3,1.2,yb+1.)],capb=True);m.obj('后视镜_槽暗',[DARK],turn)
m=M();path=[(yb+1.5,-12.2,26,2.6),(yb-1.5,-12.1,26,2.6),(yb-4.,-11.6,25.4,2.6),(yb-6.5,-10.4,24.4,2.7),(yb-9.,-8.6,23.,2.9),(yb-11.3,-6.5,21.4,3.0),(yb-13.2,-4.6,19.6,2.9)]
rg=[]
def lev(t):
    a=[np.interp(t,range(len(path)),[p[k] for p in path]) for k in range(4)];return a
for i in range(49):
    t=i/8;y,z,w,h=lev(t);y2,z2,_,_=lev(min(6,t+.05));y1,z1,_,_=lev(max(0,t-.05));dy,dz=y2-y1,z2-z1;q=math.hypot(dy,dz);dy/=q;dz/=q
    e=max(0,(t-5.2)/.8);w=w*(1-.30*e**3);h=h*(1-.55*e**3)
    ri=.38*sum(math.exp(-((t-c)/.13)**2) for c in(3.6,4.15,4.7))
    P=[]
    for x,u in rrect(w,h,min(1.15,h*.45),7):uu=u+(ri if u>0 and abs(x)<w/2-2.4 else 0);P.append((x,y-dz*uu*(-1)*(-1),z+0+(-dy)*uu*1.))
    rg.append(P)
m.loft(rg,capa=True,capb=True);m.obj('后视镜_拨杆',[PLA],turn,sharp=50)

NW=Vector((0,.470,-.883)).normalized();TU=Vector((0,.883,.470)).normalized();F0=Vector((0,-115.4,63.));P1=F0+NW*17.
def basis(z,x=Vector((1,0,0)),o=Vector()):
    z=z.normalized();x=(x-z*x.dot(z)).normalized();y=z.cross(x);q=Matrix((x,y,z)).transposed().to_4x4();q.translation=o;return q
circ=lambda r,z,n=48,j=0:[(r*math.cos(2*math.pi*(i)/n),r*math.sin(2*math.pi*i/n),z) for i in range(n)]
W=basis(NW,o=F0)

sh=lambda w,h,r,z,cy=0:[(x,y,z) for x,y in rrect(w,h,r,12,0,cy)]
m=M();m.loft([sh(26,34,8,.9),sh(26.6,34.6,8.2,1.2),sh(26.6,34.6,8.2,4.6),sh(26.2,34.2,8.1,5.3),sh(25,33,7.8,5.75),sh(22.5,29,8,6.1),sh(20.6,24,9,7.2),sh(20.,20.8,9.6,9.)]);
def tc(r,z):
    return [(r*math.cos(a),r*math.sin(a),z) for a in[math.atan2(y,x) for x,y in rrect(20,20,9.6,12)]]
m.loft([tc(10.2,8.9),tc(10.2,14.),tc(10.1,17.),tc(9.8,20.2),tc(9.4,20.9),tc(8.8,21.1),tc(8.3,20.8),tc(8.1,20.)]);m.obj('后视镜_座',[PLA],None,W)

m=M();sx=basis(Vector((1,0,0)),Vector((0,1,0)),Vector((13.0,2,3.2)))
m.loft([circ(2.1,-1),circ(2.1,.35),circ(1.9,.6),circ(1.15,.6)]);m.loft([circ(1.15,.6),circ(1.05,-.6)],capb=True,mat=1);m.obj('后视镜_顶丝',[STEEL,DARK],None,W@sx)

L0=(B0-P1).length if 0 else None
turn.rotation_euler=(math.radians(91.45),0,math.radians(172.7));bpy.context.view_layer.update()
RT=turn.rotation_euler.to_matrix();PB=RT@B0;AL=(PB-P1).length;print('杆长',round(AL,2),'座球',P1[:],'镜背球',PB[:])
m=M();pf=[]
for i in range(1,10):a=math.pi*i/10*.86;pf.append((8.*math.sin(a),-8.*math.cos(a)))
z0=pf[-1][1];pf+=[(4.4,8.0),(3.9,9.5),(3.9,12.5),(4.4,14.),(6.3,16.2),(7.9,18.4),(8.5,20.5),(8.6,22.5)]
z1=AL-30
for i in range(1,12):u=i/12;pf.append((8.6-1.8*u,22.5+(z1-22.5)*u))
pf+=[(6.8,z1),(6.8,AL-19.),(6.5,AL-17.6),(5.2,AL-16.4),(4.4,AL-15.),(4.4,AL-11.),(4.8,AL-9.),(5.6,AL-7.4)]+[0]*9
pf=[p for p in pf[:-9]]+[(9*math.sin(a),AL-9*math.cos(a)) for a in np.linspace(math.radians(42),math.radians(172),10)]
def rib(r,z,i,n=48):
    a=2*math.pi*i/n;k=(.22 if i%(n//2)==0 and 17<z<AL-9 else 0);return ((r+k)*math.cos(a),(r+k)*math.sin(a),z)
m.loft([[rib(r,z,i) for i in range(48)] for r,z in pf],capa=True,capb=True);ao=m.obj('后视镜_球杆',[PLA],None);ao.location=P1*mm
tg=D.objects.new('后视镜_背球心',None);C.objects.link(tg);tg.parent=turn;tg.location=B0*mm;tg.empty_display_size=.01
c=ao.constraints.new('DAMPED_TRACK');c.target=tg;c.track_axis='TRACK_Z'
c=ao.constraints.new('STRETCH_TO');c.target=tg;c.rest_length=AL*mm;c.volume='NO_VOLUME';c.keep_axis='SWING_Y'
ao.constraints.remove(ao.constraints[0]);

ao.data.transform(Matrix.Rotation(math.radians(-90),4,'X'))

m=M();m.loft([[(x,y,z) for x,y,z in circ(q,h)] for q,h in((15.2,-27.),(15.1,-32.6),(14.6,-33.3),(13.4,-33.5),(11.9,-33.0),(11.3,-31.8),(11.6,-28.))]);m.obj('后视镜_球窝',[PLA],turn,Matrix.Translation((0,B0.y,0)))
m=M();m.loft([circ(15.1,-28.5),circ(6,-28.4)],capb=True);m.obj('后视镜_窝暗',[DARK],turn,Matrix.Translation((0,B0.y,0)))

g=G('N_镜座胶玻璃');tcx=g.n('TexCoord');n=g.n('TexVoronoi',Scale=900.);g.put(n.inputs['Vector'],tcx.outputs['Object']);n2=g.n('TexNoise',Scale=240.,Detail=5.);g.put(n2.inputs['Vector'],tcx.outputs['Object'])
bb=g.ramp(n.outputs[0],.30,.18);p=g.n('BsdfPrincipled',Base_Color=(.44,.37,.24,1),Roughness=.28,IOR=1.48);g.put(p.inputs['Normal'],g.n('Bump',Distance=.0003,Height=g.ma('ADD',n2.outputs[0],g.ma('MULTIPLY',bb,.6)),Strength=.7).outputs[0])
x=g.n('MixShader');at=g.n('Attribute',dict(attribute_name='厚'));g.put(x.inputs[0],g.ma('MULTIPLY',at.outputs['Fac'],g.ramp(n2.outputs[0],.25,.6,.35,1.)));g.put(x.inputs[1],g.n('BsdfTransparent').outputs[0]);g.put(x.inputs[2],p.outputs[0]);g.put(g.out.inputs[0],x.outputs[0]);GLUE=g.m
def blob(nm,w,h,r,cx,cy,rot,k0,z,rz=0.):
    n=96;q=[(x,y) for x,y in rrect(w,h,r,24)];m=M();rr=[]
    for i,(s,zz) in enumerate(((.30,z),(.7,z),(.9,z),(1.,z*.8),(1.06,z*.35),(1.10,.02))):
        rr.append([((x*s*(1+k0*(noise.noise((x/7+cx,y/7,3.3))+.5*noise.noise((x/2.6,y/2.6,8)))*(s>.6))),(y*s*(1+k0*(noise.noise((x/7+9,y/7,1.3))+.5*noise.noise((x/2.6,y/2.6,5)))*(s>.6))),zz) for x,y in q])
    m.loft(rr,capa=True);o=m.obj(nm,[GLUE],None,W@Matrix.Translation((cx,cy,0))@Matrix.Rotation(rot,4,'Z'),sharp=80);a=o.data.attributes.new('厚','FLOAT','POINT');V=[.5]*len(o.data.vertices)
    for i,e in enumerate((.55,.6,.8,1.,.7,.0)):
        for j in range(n):V[i*n+j]=e*(1-rz)
    a.data.foreach_set('value',V);return o
blob('后视镜_胶',28.2,36.4,8.5,0,0,.0,.05,1.15)
blob('后视镜_旧胶痕',25.,31.,8.,6.5,-7.5,.22,.10,.10,.55)

def tube(m,pts,r,n=20,mat=0,corr=0.,cap=True):
    P=[Vector(p) for p in pts];rg=[];x=Vector((1,0,0))
    for i,p in enumerate(P):
        t=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized();x=(x-t*x.dot(t)).normalized();y=t.cross(x);rr=r+(corr if (i//2)%2 else 0)
        rg.append([tuple(p+x*(rr*math.cos(2*math.pi*j/n))+y*(rr*math.sin(2*math.pi*j/n))) for j in range(n)])
    m.loft(rg,mat=mat,capa=cap,capb=cap)
def cr(P,n):
    P=[Vector(p) for p in P];Q=[2*P[0]-P[1]]+P+[2*P[-1]-P[-2]];o=[]
    for i in range(len(P)-1):
        a,b,c,d=Q[i:i+4]
        for k in range(40):t=k/40;o.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    o.append(P[-1]);A=np.array(o);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(A,axis=0),axis=1))];t=np.linspace(0,s[-1],n);return [tuple(np.interp(t,s,A[:,k]) for k in range(3)) for _ in [0] for t in [t]] if 0 else list(zip(*[np.interp(t,s,A[:,k]) for k in range(3)]))
AX=(PB-P1).normalized();mid=P1+AX*(AL*.46)
wp=[(17,-22.,58.),(17.5,-30.,47.),(15.5,-44.,34.),tuple(mid+Vector((13.2,0,1.5))),tuple(P1+AX*20+Vector((14.2,-1,3))),(14.,-104.,63.)]
m=M();tube(m,cr(wp,190),2.55,16,0,.55);m.obj('后视镜_护套',[RUB],None,sharp=50)
m=M();q=cr(wp,190);tube(m,cr([(16.,-14.,68.),(17,-22.,58.),(17.3,-25,53.5)],8),4.1,20);m.obj('后视镜_护套头',[RUB],None)

m=M();bz=basis(AX,Vector((1,0,0)),mid);lo=[]
pt=sorted({(round(8.5*math.cos(i*math.pi/36),4),round(8.5*math.sin(i*math.pi/36),4)) for i in range(72)}|{(round(13.2+3.35*math.cos(i*math.pi/18),4),round(1.5+3.35*math.sin(i*math.pi/18),4)) for i in range(36)})
def half(p):
    h=[]
    for q in p:
        while len(h)>1 and (h[-1][0]-h[-2][0])*(q[1]-h[-2][1])-(h[-1][1]-h[-2][1])*(q[0]-h[-2][0])<=0:h.pop()
        h.append(q)
    return h[:-1]
lo=half(pt)+half(pt[::-1])
m.loft([[(x*k,y*k,z) for x,y in lo] for k,z in((1.,-1.3),(1.07,-1.2),(1.07,1.2),(1.,1.3))]);
m.loft([[(x+3,y+9.4,z) for x,y in rrect(4.6,3.6,.6,5)] for z in(-2.,2.)],capa=True,capb=True);m.loft([[(x+3.0+zz*.25,9.4+1.8+zz,z) for x,z in rrect(2.3,.9,.2,4)] for zz in(0,1.5,3)],capb=True);m.obj('后视镜_扎带',[RUB],None,bz)

m=M();U=[(13,16.5,8.5),(22,16.,8.),(36,15.,7.2),(52,14.4,6.6),(60,14.2,6.4)]
def cov(y,w,h):return [(-w/2-1.2,y,.3),(-w/2-.3,y,h*.55),(-w/2+.4,y,h*.8),(-w/2+1.4,y,h*.95),(-w/2+2.6,y,h),(0,y,h+.5),(w/2-2.6,y,h),(w/2-1.4,y,h*.95),(w/2-.4,y,h*.8),(w/2+.3,y,h*.55),(w/2+1.2,y,.3)]
sg=1 if (W.to_3x3()@Vector((0,1,0))).z>0 else -1
rg=[]
for i in range(25):
    y=13+47*i/24;w=np.interp(y,[u[0] for u in U],[u[1] for u in U]);h=np.interp(y,[u[0] for u in U],[u[2] for u in U])-(.55 if i in(8,9) else 0);rg.append([(x,sg*yy,z) for x,yy,z in cov(y,w,h)])
m.loft(rg,close=False);m.obj('后视镜_线束盖',[PLA],None,W)

bpy.context.view_layer.update();n=0
for o in C.objects:
    if o.type=='MESH':n+=len(o.data.polygons);b=[o.matrix_world@v.co for v in o.data.vertices];print(o.name,len(o.data.polygons),[(round(min(p[i] for p in b)*1000,1),round(max(p[i] for p in b)*1000,1)) for i in range(3)])
print('总面数',n);bpy.ops.wm.save_as_mainfile(filepath=HERE+'/mirror.blend',compress=True);print('MB',os.path.getsize(HERE+'/mirror.blend')/1e6)
