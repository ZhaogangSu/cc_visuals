import sys,os
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.abspath(os.path.join(HERE,'..','..'));sys.path.insert(0,os.path.join(ROOT,'lib'))
from s23 import *
from s23 import _mat
from look23 import look as light23
from foam23 import *
from p23_tub import tub,surf,drain_center
from p23_scale import scale,bend
import numpy as np
from mathutils import Quaternion

CUT0,CUT=46,133
begin(270);light23('day');hide(['沫子','沫子皮','浴室_蒸汽','水面']);S.cycles.transparent_max_bounces=max(24,S.cycles.transparent_max_bounces);S.cycles.transmission_bounces=max(10,S.cycles.transmission_bounces)

for n in('窗_主光','窗_缸逆光'):O(n).data.energy*=.0035
O('窗_束光').data.energy=0;O('屋_冷补').data.energy=0;O('光口_浴').data.energy=0;O('绿瓶_透光').data.energy=0
for n in('浴_壁灯0','浴_壁灯1'):O(n).data.energy=.05
S.world.node_tree.nodes['日'].inputs['Strength'].default_value=.0015;O('太阳').data.energy=.25;S.view_settings.exposure=1.9
def until(o,end):
    for f,h in((-60,False),(end,True)):
        o.hide_render=o.hide_viewport=h;o.keyframe_insert('hide_render',frame=f);o.keyframe_insert('hide_viewport',frame=f)
    for c in fcurves(o):
        if c.data_path.startswith('hide'):
            for k in c.keyframe_points:k.interpolation='CONSTANT'
def low(name,at,to,w,h,e,col):
    d=D.lights.new(name,'AREA');d.shape='RECTANGLE';d.size,d.size_y=w,h;d.energy=e;d.color=col;o=link(D.objects.new(name,d));o.location=at;o.rotation_euler=(V(to)-V(at)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;return o
X0=5.0;Y0=2.2035
tub(level=None,drain=(5.045,2.465),hair=False,chips=[(5.105,2.224,0,.3),(5.395,2.193,2,-.2)]);bpy.context.view_layer.update();C=drain_center();WL=C.z+.0088;VA,VD=.0095,.0150
class NT:
    def __init__(s,t):s.t=t;s.N=t.nodes.new;s.L=t.links.new
    def m(s,op,*a):
        q=s.N('ShaderNodeMath');q.operation=op
        for i,x in enumerate(a):
            if isinstance(x,(int,float)):q.inputs[i].default_value=x
            else:s.L(x,q.inputs[i])
        return q.outputs[0]
    def r(s,v,a,b,c=0.,d=1.,smooth=True):
        q=s.N('ShaderNodeMapRange')
        if smooth:q.interpolation_type='SMOOTHSTEP'
        s.L(v,q.inputs[0])
        for i,x in enumerate((a,b,c,d)):q.inputs[i+1].default_value=x
        return q.outputs[0]
    def noise(s,vec,sc,det=2,rough=.5,dist=0.,out=0,w=None):
        q=s.N('ShaderNodeTexNoise')
        if w is not None:q.noise_dimensions='4D';s.L(w,q.inputs['W'])
        q.inputs['Scale'].default_value=sc;q.inputs['Detail'].default_value=det;q.inputs['Roughness'].default_value=rough;q.inputs['Distortion'].default_value=dist;s.L(vec,q.inputs['Vector']);return q.outputs[out]
    def vor(s,vec,sc,feat='F1'):
        q=s.N('ShaderNodeTexVoronoi');q.feature=feat;q.inputs['Scale'].default_value=sc;s.L(vec,q.inputs['Vector']);return q.outputs['Distance']
    def xyz(s,x,y,z):
        q=s.N('ShaderNodeCombineXYZ')
        for i,v in enumerate((x,y,z)):
            if isinstance(v,(int,float)):q.inputs[i].default_value=v
            else:s.L(v,q.inputs[i])
        return q.outputs[0]
    def sep(s,v):q=s.N('ShaderNodeSeparateXYZ');s.L(v,q.inputs[0]);return q.outputs
    def mix(s,f,a,b):
        q=s.N('ShaderNodeMix');q.data_type='RGBA'
        for i,x in((0,f),(6,a),(7,b)):
            if isinstance(x,(int,float)):q.inputs[i].default_value=x
            elif isinstance(x,tuple):q.inputs[i].default_value=(*x,1)
            else:s.L(x,q.inputs[i])
        return q.outputs[2]
    def vmad(s,a,b,c):
        q=s.N('ShaderNodeVectorMath');q.operation='MULTIPLY_ADD';s.L(a,q.inputs[0]);q.inputs[1].default_value=b
        if isinstance(c,tuple):q.inputs[2].default_value=c
        else:s.L(c,q.inputs[2])
        return q.outputs[0]
def gn(o,name):
    g=D.node_groups.new(name,'GeometryNodeTree')
    for io in('INPUT','OUTPUT'):g.interface.new_socket('Geometry',in_out=io,socket_type='NodeSocketGeometry')
    n=NT(g);n.i=n.N('NodeGroupInput').outputs[0];n.o=n.N('NodeGroupOutput').inputs[0];o.modifiers.new(name,'NODES').node_group=g;n.frame=n.N('GeometryNodeInputSceneTime').outputs['Frame']
    def at(k,ty='FLOAT'):q=n.N('GeometryNodeInputNamedAttribute');q.data_type=ty;q.inputs[0].default_value=k;return q.outputs[0]
    n.at=at;return n

prof=[];y=2.180
while y<2.44:
    h_=surf(X0,y)
    if h_:prof.append((y,h_[0].z))
    y+=.0002
ys=np.array([p[0] for p in prof]);zs=np.array([p[1] for p in prof]);arc=np.concatenate([[0],np.cumsum(np.hypot(np.diff(ys),np.diff(zs)))]);AL=lambda y:float(np.interp(y,ys,arc))
def way(s):
    y,z=float(np.interp(s,arc,ys)),float(np.interp(s,arc,zs));a,b=np.interp([s-.003,s+.003],arc,ys),np.interp([s-.003,s+.003],arc,zs);n=Vector((0,-(b[1]-b[0]),a[1]-a[0])).normalized();return y,z,n
def rim(y):return float(np.interp(y,ys,zs))
foot=float(np.interp(-WL,-zs,arc));edge=AL(2.232)

wm,wt,_,_=_mat('池水23');n=NT(wt);rf=n.N('ShaderNodeBsdfRefraction');rf.inputs['IOR'].default_value=1.333;rf.inputs['Roughness'].default_value=0;rf.inputs[0].default_value=(.93,.965,.955,1);mk=n.N('ShaderNodeBsdfDiffuse');mk.inputs[0].default_value=(.55,.62,.60,1);gl=n.N('ShaderNodeBsdfGlossy');gl.inputs['Roughness'].default_value=0;gl.inputs[0].default_value=(1,1,1,1);tr=n.N('ShaderNodeBsdfTransparent');tr.inputs[0].default_value=(.94,.97,.96,1);fr=n.N('ShaderNodeFresnel');fr.inputs[0].default_value=1.333;ps=n.N('ShaderNodeNewGeometry').outputs['Position']
def mxs(f,a,b):
    q=n.N('ShaderNodeMixShader');n.L(f,q.inputs[0]) if hasattr(f,'links') else setattr(q.inputs[0],'default_value',f);n.L(a,q.inputs[1]);n.L(b,q.inputs[2]);return q.outputs[0]
soap=n.r(n.noise(ps,45,4,.6,.8),.40,.72,.0,.075);TR=link(D.objects.new('血丝跟随',None));TR.empty_display_size=.003;tq=n.N('ShaderNodeTexCoord');tq.object=TR;td=n.N('ShaderNodeVectorMath');td.operation='LENGTH';n.L(tq.outputs['Object'],td.inputs[0]);sw=n.noise(n.vmad(n.noise(ps,60,2,out=1),(.016,.016,0),ps),120,3,.55);FA=n.N('ShaderNodeValue');skey(FA.outputs[0],[(CUT,1),(170,.8),(226,0)]);bl=n.m('MULTIPLY',n.m('MULTIPLY',n.r(sw,.50,.68,0,.55),n.r(td.outputs['Value'],.006,.021,1,0)),FA.outputs[0]);n.L(n.mix(bl,(.55,.62,.60),(.42,.030,.022)),mk.inputs[0]);soap=n.m('MAXIMUM',soap,bl);n.L(mxs(n.N('ShaderNodeLightPath').outputs['Is Shadow Ray'],mxs(fr.outputs[0],mxs(soap,rf.outputs[0],mk.outputs[0]),gl.outputs[0]),tr.outputs[0]),n.N('ShaderNodeOutputMaterial').inputs[0])
def lines(a,b,c,w,fine,coarse):
    out=[a];x=a
    while x<b:x+=fine if abs(x-c)<w else min(coarse,fine+(abs(x-c)-w)*.12);out.append(min(x,b))
    return out
WK=link(D.objects.new('鳞在水里',None));WK.empty_display_size=.003
LX=lines(4.42,5.62,C.x-.005,.062,.0006,.012);LY=lines(2.335,2.79,C.y-.022,.068,.0006,.010);nx=len(LX);me=D.meshes.new('水23');me.from_pydata([(x,y,0) for y in LY for x in LX],[],[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(len(LY)-1) for i in range(nx-1)]);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.materials.append(wm);wo=link(D.objects.new('水23',me));wo.location=(0,0,WL)
FY=float(np.interp(foot,arc,ys));RG=((X0-.006,FY+.012,142,1.),(X0+.004,FY+.032,156,.5),(X0+.012,FY+.050,169,.45),(C.x+.010,C.y+.004,240,.35))
def surface(n,pos):
    """render script"""
    x,y,_=n.sep(pos)[:3];dx=n.m('SUBTRACT',x,C.x);dy=n.m('SUBTRACT',y,C.y);r2=n.m('ADD',n.m('MULTIPLY',dx,dx),n.m('MULTIPLY',dy,dy));r=n.m('SQRT',r2);th=n.m('ARCTAN2',dy,dx);ph=n.m('MULTIPLY',n.frame,.52)
    aa=n.m('MULTIPLY',VA*VA,n.m('ADD',1.,n.m('MULTIPLY',.22,n.m('SINE',n.m('SUBTRACT',n.m('MULTIPLY',th,2.),ph)))));h=n.m('DIVIDE',n.m('MULTIPLY',aa,-VD),n.m('ADD',r2,aa))
    arm=n.m('SINE',n.m('ADD',n.m('MULTIPLY',th,3.),n.m('SUBTRACT',n.m('MULTIPLY',n.m('LOGARITHM',n.m('ADD',r,.004),2.718),6.5),ph)));h=n.m('ADD',h,n.m('MULTIPLY',arm,n.m('MULTIPLY',.00030,n.m('EXPONENT',n.m('MULTIPLY',r,-38.)))))
    w=n.m('MULTIPLY',n.frame,.05);h=n.m('ADD',h,n.m('MULTIPLY',n.m('SUBTRACT',n.noise(pos,38,2,w=w),.5),.0009));h=n.m('ADD',h,n.m('MULTIPLY',n.m('SUBTRACT',n.noise(pos,130,1,w=w),.5),.00022))
    def dist(a,b):u=n.m('SUBTRACT',x,a);v=n.m('SUBTRACT',y,b);return n.m('SQRT',n.m('ADD',n.m('MULTIPLY',u,u),n.m('MULTIPLY',v,v)))
    for a,b,f,s in RG:
        tau=n.m('MAXIMUM',n.m('SUBTRACT',n.frame,f),0.);q=n.m('SUBTRACT',dist(a,b),n.m('MULTIPLY',tau,.0042));pk=n.m('MULTIPLY',n.m('COSINE',n.m('MULTIPLY',q,640.)),n.m('EXPONENT',n.m('MULTIPLY',n.m('MULTIPLY',q,q),-26000.)));h=n.m('ADD',h,n.m('MULTIPLY',pk,n.m('MULTIPLY',.00055*s,n.m('MULTIPLY',n.r(tau,0,3),n.m('EXPONENT',n.m('MULTIPLY',tau,-.06))))))
    for a,b,f,am in((X0-.007,FY+.002,130,.00038),(X0+.050,FY+.002,136,.00020)):
        q=dist(a,b);h=n.m('ADD',h,n.m('MULTIPLY',n.m('SINE',n.m('SUBTRACT',n.m('MULTIPLY',q,850.),n.m('MULTIPLY',n.frame,1.5))),n.m('MULTIPLY',n.r(n.frame,f,f+8,0,am),n.m('EXPONENT',n.m('MULTIPLY',q,-40.)))))
    ob=n.N('GeometryNodeObjectInfo');ob.transform_space='ORIGINAL';ob.inputs[0].default_value=WK;ql=n.sep(ob.outputs['Location']);on=n.m('MULTIPLY',n.r(n.frame,141,146),n.r(n.frame,244,256,1,0));q=dist(ql[0],ql[1]);h=n.m('ADD',h,n.m('MULTIPLY',on,n.m('MULTIPLY',.00075,n.m('EXPONENT',n.m('MULTIPLY',n.m('ABSOLUTE',n.m('SUBTRACT',q,.0062)),-520.)))))
    return n.m('ADD',h,n.m('MULTIPLY',on,n.m('MULTIPLY',n.m('SINE',n.m('SUBTRACT',n.m('MULTIPLY',q,1500.),n.m('MULTIPLY',n.frame,1.1))),n.m('MULTIPLY',.00013,n.m('EXPONENT',n.m('MULTIPLY',q,-75.))))))
n=gn(wo,'水面');sp=n.N('GeometryNodeSetPosition');n.L(n.i,sp.inputs[0]);n.L(n.xyz(0.,0.,surface(n,n.N('GeometryNodeInputPosition').outputs[0])),sp.inputs['Offset']);n.L(sp.outputs[0],n.o)

R=rnd(5);N_=130;me=D.meshes.new('浮沫');me.from_pydata([(0,0,0)]*N_,[],[]);SP=dict(ph=[R.random() for _ in range(N_)],th=[R.uniform(0,6.283) for _ in range(N_)],r0=[R.uniform(.05,.12) for _ in range(N_)],q=[min(.0011,.00016+R.expovariate(1)*.00017) for _ in range(N_)])
for k,v in SP.items():me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',v)
po=link(D.objects.new('浮沫',me));po.location=(0,0,WL);n=gn(po,'浮沫');u=n.m('FRACT',n.m('ADD',n.at('ph'),n.m('MULTIPLY',n.frame,1/230)));r=n.m('ADD',n.m('MULTIPLY',n.at('r0'),n.m('POWER',n.m('SUBTRACT',1.,u),.60)),.006);a=n.m('ADD',n.at('th'),n.m('DIVIDE',.30,n.m('ADD',r,.010)));px=n.m('ADD',n.m('MULTIPLY',r,n.m('COSINE',a)),C.x);py=n.m('ADD',n.m('MULTIPLY',r,n.m('SINE',a)),C.y);flat=n.xyz(px,py,0.);sp=n.N('GeometryNodeSetPosition');n.L(n.i,sp.inputs[0]);n.L(n.xyz(px,py,surface(n,flat)),sp.inputs['Position']);de=n.N('GeometryNodeDeleteGeometry');n.L(sp.outputs[0],de.inputs[0]);n.L(n.m('LESS_THAN',py,FY+.012),de.inputs[1])
mp_=n.N('GeometryNodeMeshToPoints');n.L(de.outputs[0],mp_.inputs[0]);ic=n.N('GeometryNodeMeshIcoSphere');ic.inputs[0].default_value=1;ic.inputs[1].default_value=4;ss=n.N('GeometryNodeSetShadeSmooth');n.L(ic.outputs[0],ss.inputs[0]);sm_=n.N('GeometryNodeSetMaterial');sm_.inputs['Material'].default_value=mat_film();n.L(ss.outputs[0],sm_.inputs[0]);io=n.N('GeometryNodeInstanceOnPoints');n.L(mp_.outputs[0],io.inputs[0]);n.L(sm_.outputs[0],io.inputs['Instance']);q=n.m('MULTIPLY',n.at('q'),n.m('MULTIPLY',n.r(u,0,.05),n.r(u,.93,1,1,0)));n.L(n.xyz(q,q,n.m('MULTIPLY',q,.9)),io.inputs['Scale']);n.L(io.outputs[0],n.o)

DX=.0005;sv=np.concatenate([np.arange(0,edge+.03,.0005),np.arange(edge+.03,foot+.006,.0016)]);xs=np.arange(4.915,5.095,DX);vs=[];nr=[];TT=[];HH=[]
for s_ in sv:
    s_=float(s_);y,z,nn=way(s_);dn=max(0,s_-edge)
    for x in xs:
        x=float(x);nz1=noise.noise((x*62,s_*62,1.7));nz2=noise.noise((x*210,s_*210,4.2));lane=noise.noise((x*46+3.3,min(dn,.12)*3,8.8))+.62*math.exp(-((x-4.992-.004*math.sin(dn*22))/.010)**2);side=max(0,abs(y-2.207)-.011) if dn==0 else .010
        t=56+(5.10-x)/.0036+side/.0011*.55+(nz1*13+nz2*3.2)*(1 if dn<.03 else .35)+dn/.026+max(0,.16-lane)*min(1,dn/.02)*330
        if y<2.189 and dn==0:t+=(2.189-y)/.0004
        vs.append((x,y,z));nr.append(tuple(nn));TT.append(t);HH.append(.00115 if dn==0 else max(.00060,.00115-dn*.02))
nxs=len(xs);me=D.meshes.new('水膜');me.from_pydata(vs,[],[(j*nxs+i,j*nxs+i+1,(j+1)*nxs+i+1,(j+1)*nxs+i) for j in range(len(sv)-1) for i in range(nxs-1)]);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.attributes.new('nr','FLOAT_VECTOR','POINT').data.foreach_set('vector',[q for v in nr for q in v]);me.attributes.new('T','FLOAT','POINT').data.foreach_set('value',TT);me.attributes.new('H','FLOAT','POINT').data.foreach_set('value',HH)
WET=mat_water('wet23')
me.materials.append(WET);fo=link(D.objects.new('水膜',me));n=gn(fo,'水膜');d=n.m('SUBTRACT',n.frame,n.at('T'));H=n.at('H');up=n.m('POWER',n.m('MINIMUM',n.m('MAXIMUM',n.m('DIVIDE',d,3.2),0.),1.),.5);bul=n.m('ADD',.78,n.m('MULTIPLY',.75,n.m('EXPONENT',n.m('MULTIPLY',n.m('MAXIMUM',n.m('SUBTRACT',d,1.5),0.),-.16))));pos=n.N('GeometryNodeInputPosition').outputs[0]
mv=n.N('ShaderNodeVectorMath');n.L(pos,mv.inputs[0]);n.L(n.xyz(n.m('MULTIPLY',n.frame,.0034),n.m('MULTIPLY',n.frame,-.0010),n.m('MULTIPLY',n.frame,.0030)),mv.inputs[1]);rp=n.m('ADD',n.m('MULTIPLY',n.m('SUBTRACT',n.noise(mv.outputs[0],115,2,.55),.5),.75),n.m('MULTIPLY',n.m('SUBTRACT',n.noise(mv.outputs[0],320,1),.5),.22))
h=n.m('MULTIPLY',n.m('MULTIPLY',H,up),n.m('ADD',bul,n.m('MULTIPLY',rp,n.r(d,2,14))));h=n.m('SUBTRACT',h,n.m('MULTIPLY',.00035,n.m('SUBTRACT',1.,up)));sc_=n.N('ShaderNodeVectorMath');sc_.operation='SCALE';n.L(n.at('nr','FLOAT_VECTOR'),sc_.inputs[0]);n.L(h,sc_.inputs['Scale']);sp=n.N('GeometryNodeSetPosition');n.L(n.i,sp.inputs[0]);n.L(sc_.outputs[0],sp.inputs['Offset']);n.L(sp.outputs[0],n.o)
def arrive(x,y):
    j=int(round((x-4.915)/DX));k=int(round(AL(y)/.0005));return TT[k*nxs+j] if 0<=j<nxs and 0<=k<len(sv) else 999

def sit(name,P_,mat,cube=False):
    me=D.meshes.new(name);me.from_pydata([p[0] for p in P_],[],[])
    for k,i in(('r',1),('T',2),('f',3)):me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',[p[i] for p in P_])
    o=link(D.objects.new(name,me));n=gn(o,name);n.L(n.i,(mp_:=n.N('GeometryNodeMeshToPoints')).inputs[0])
    if cube:ic=n.N('GeometryNodeMeshCube');ic.inputs[0].default_value=(1.7,1.5,1.3);src=ic.outputs[0]
    else:ic=n.N('GeometryNodeMeshIcoSphere');ic.inputs[0].default_value=1;ic.inputs[1].default_value=4;ss=n.N('GeometryNodeSetShadeSmooth');n.L(ic.outputs[0],ss.inputs[0]);src=ss.outputs[0]
    sm_=n.N('GeometryNodeSetMaterial');sm_.inputs['Material'].default_value=mat;n.L(src,sm_.inputs[0]);io=n.N('GeometryNodeInstanceOnPoints');n.L(mp_.outputs[0],io.inputs[0]);n.L(sm_.outputs[0],io.inputs['Instance']);left=n.m('SUBTRACT',n.at('T'),n.frame);q=n.m('MULTIPLY',n.at('r'),n.r(left,-7. if cube else -1.5,.5));n.L(n.xyz(q,q,n.m('MULTIPLY',q,n.at('f'))),io.inputs['Scale'])
    if cube:n.L(n.xyz(n.m('MULTIPLY',n.at('f'),7.),n.m('MULTIPLY',n.at('f'),13.),n.m('MULTIPLY',n.at('f'),29.)),io.inputs['Rotation'])
    n.L(io.outputs[0],n.o);return o
R=rnd(8);Q=[];K_=[]
while len(Q)<210:
    big=len(Q)<16;x=X0+R.gauss(0,.045);y=R.uniform(2.186,2.236);q=R.uniform(.0014,.0027) if big else min(.0012,.00016+R.expovariate(1)*.00028)
    if math.hypot(x-X0,y-Y0)<.0088+q or any(math.hypot(x-a[0][0],y-a[0][1])<(q+a[1])*1.02 for a in Q):continue
    f=R.uniform(.52,.72);Q.append(((x,y,rim(y)-q*f*.30),q,arrive(x,y)+2,f))
sit('水珠',Q,WET)
for i in range(15):
    a=R.uniform(0,6.283);d=R.uniform(.0088,.020);x,y=X0+d*math.cos(a),Y0+d*math.sin(a)*.8;q=R.uniform(.00013,.00034);K_.append(((x,y,rim(y)+q*.7),q,arrive(x,y)+3,R.uniform(.3,1)))
salt=mat_water('盐',(.96,.97,.97),1.54);sit('盐粒',K_,salt,True)

S0=AL(Y0);REST=(9,-2,72)
A_=[(1,0,0,*REST),(80,0,0,*REST),(88,.0001,0,10,-3,72),(95,-.0002,.0002,7,-1,73),(101,0,.0001,12,-4,76),(107,-.0004,.0004,8,-1,74),(112,-.0003,.0003,13,-5,79),(116,-.0008,.0010,11,-9,84),(120,-.0025,.0050,8,-8,98),(124,-.0048,.0130,5,3,118),(128,-.0070,.0262,3,6,130),(132,-.0078,.0480,2,5,138),(133,-.0076,foot-S0-.150,3,2,143),(137,-.0070,foot-S0-.045,6,-3,142),(141,-.0062,foot-S0-.010,10,-4,140),(145,-.005,foot-S0+.008,12,0,138)]
NA=next(i for i,k in enumerate(A_) if k[0]==CUT)
E_=lambda a:Vector([math.radians(q) for q in a])
def on_wall(f):
    A=A_[:NA] if f<CUT else A_[NA:]
    p=catmull([(k[0],Vector((k[1],k[2],0))) for k in A],f);e=catmull([(k[0],E_(k[3:])) for k in A],f);y,z,nn=way(S0+p.y);j=sm((f-82)/12)*(1-sm((f-118)/5));e=e+Vector((.018*j*math.sin(f*1.9),.022*j*math.sin(f*2.6+1),.015*j*math.sin(f*1.3)));q=Vector((0,0,1)).rotation_difference(nn)@Euler(e,'XYZ').to_quaternion();c=Vector((X0+p.x,y,z));up=0
    for k in range(16):
        t=k*math.pi/8;g=q@Vector((.0069*math.cos(t),.0061*math.sin(t),.0009));up=max(up,-(g.dot(nn)))
    return c+nn*(up+.00015),q

B_=[(140,X0-.0062,FY+.004,.0008,-20,-3,140),(144,X0-.004,FY+.013,.0016,-75,0,132),(149,X0-.001,FY+.020,.0030,-170,4,126),(155,X0+.002,FY+.029,.0012,-290,2,120),(159,X0+.004,FY+.035,.0004,-352,-5,114),(163,X0+.007,FY+.041,.0014,-420,-3,107),(167,X0+.010,FY+.047,.0032,-560,4,98),(171,X0+.012,FY+.052,.0010,-690,3,88),(176,X0+.0135,FY+.057,.0004,-728,-3,74),(180,X0+.015,FY+.061,.0004,-718,1,60)]
F1,F2=178,238;p0=catmull([(k[0],Vector(k[1:4])) for k in B_],F1);r0=math.hypot(p0.x-C.x,p0.y-C.y);a0=math.atan2(p0.y-C.y,p0.x-C.x);rad=lambda f:r0+(.0112-r0)*min(1,max(0,(f-F1)/(F2-F1)))**1.05
wt_=[0]+[min(1.,.00016/(rad(f)**2+.00012))*(.25+.75*sm((f-F1)/14)) for f in range(F1+1,F2+1)];turns=(.42-a0)%(2*math.pi)+2*math.pi*(1 if (.42-a0)%(2*math.pi)>2.6 else 2);cum=np.cumsum(wt_);cum=cum/cum[-1]*turns
def in_water(f):
    if f<=F1:p=catmull([(k[0],Vector(k[1:4])) for k in B_],f);e=catmull([(k[0],E_(k[4:])) for k in B_],f);return Vector((p.x,p.y,WL+p.z)),Euler(e,'XYZ').to_quaternion()
    g=min(f,F2);r=rad(g);a=a0+float(cum[g-F1]);sl=math.atan(2*VD*VA*VA*r/(r*r+VA*VA)**2)*.8;nn=Vector((-math.cos(a)*math.sin(sl),-math.sin(a)*math.sin(sl),math.cos(sl)));q=Vector((0,0,1)).rotation_difference(nn)@Euler((.06*math.sin(f*.31),.07*math.sin(f*.23+1),math.radians(66)+(a-a0)*1.3),'XYZ').to_quaternion();z=max(-VD*VA*VA/(r*r+VA*VA)+.0006,-.0062)
    return Vector((C.x+r*math.cos(a),C.y+r*math.sin(a),WL+z)),q
QC=(math.cos(.42+math.pi/4),math.sin(.42+math.pi/4));pc,qc=in_water(F2);bar=Vector((C.x+.0105*math.cos(.42),C.y+.0105*math.sin(.42),C.z+.0004));edgeon=Quaternion((QC[0],QC[1],0),math.radians(82))@qc
def taken(f):
    """render script"""
    t=sm((f-F2)/5);sh=sm((f-F2-2)/4)*(1-sm((f-256)/3));q=qc.slerp(Quaternion((QC[0],QC[1],0),math.radians(9+7*sh*math.sin(f*2.3)))@Quaternion((-QC[1],QC[0],0),math.radians(5*sh*math.sin(f*1.7+1)))@qc,t);p=pc.lerp(bar+Vector((.0005*math.sin(f*1.9)*sh,.0004*math.sin(f*2.7)*sh,0)),t)
    if f>=253:u=sm((f-253)/8);q=q.slerp(edgeon,u);k=max(0,f-257);p=p.lerp(Vector((C.x+.0135*QC[0],C.y+.0135*QC[1],C.z-.001)),u)-Vector((0,0,.00055*k*k+.0009*k))
    return p,q
g0=on_wall(1);fs=scale(tuple(g0[0]),tuple(g0[1].to_euler('XYZ')),curl=.30,lift=.42,wet=.7,res=1.);fs.rotation_mode='QUATERNION';SL=[];prev=None
for f in range(0,272):
    g=max(1,f)
    if g<=140:p,q=on_wall(g)
    elif g<146:a,b=on_wall(g),in_water(g);w=sm((g-140)/5);p,q=a[0].lerp(b[0],w),a[1].slerp(b[1],w)
    elif g<=F2:p,q=in_water(g)
    else:p,q=taken(g)
    if 141<=g<=F1:
        up=0
        for k in range(16):
            e=p+q@Vector((.0070*math.cos(k*math.pi/8),.0062*math.sin(k*math.pi/8),.0009));h_=surf(e.x,e.y)
            if h_ and math.hypot(e.x-C.x,e.y-C.y)>.045:up=max(up,h_[0].z+.0002-e.z)
        p=p+Vector((0,0,up))
    if prev and prev.dot(q)<0:q.negate()
    prev=q;fs.location=p;fs.rotation_quaternion=q;fs.keyframe_insert('location',frame=f);fs.keyframe_insert('rotation_quaternion',frame=f);SL.append(p.copy())
    if f in(CUT-1,CUT):
        o_=SL[CUT-1]+(SL[CUT-1]-SL[CUT-2])*.45 if f==CUT-1 else p;fs.location=o_;h_=CUT-(.55 if f==CUT-1 else .45);fs.keyframe_insert('location',frame=h_);fs.keyframe_insert('rotation_quaternion',frame=h_)
interp(fs)
for f in range(CUT,232):q=SL[max(CUT,f-9)];TR.location=(q.x,q.y,WL);TR.keyframe_insert('location',frame=f)
interp(TR)
for f in range(CUT,268):WK.location=(SL[f].x,SL[f].y,WL);WK.keyframe_insert('location',frame=f)
interp(WK)
for f,c_,l_,w_ in((1,.30,.42,.03),(80,.31,.43,.03),(89,.33,.58,-.05),(95,.30,.36,.08),(101,.33,.55,-.12),(106,.30,.30,.12),(111,.40,.66,-.10),(116,.50,.62,.12),(124,.18,.12,.14),(144,.05,0,-.16),(152,.30,.1,.22),(162,-.05,0,-.20),(174,.16,0,.08),(205,.20,0,-.04),(236,.24,0,.05),(243,.60,.1,-.15),(251,.75,.15,.18),(257,1.15,.2,.25),(270,1.2,.2,.25)):bend(fs,f,curl=c_,lift=l_,twist=w_)
for q in [fs]+list(fs.children_recursive):until(q,266)

G=60;W_=.034;vs=[]
for j in range(G):
    for i in range(G):p,nn=surf(X0-.006+(i/(G-1)-.5)*W_,Y0+.004+(j/(G-1)-.5)*W_);vs.append(tuple(p+nn*.00005))
me=D.meshes.new('血水');me.from_pydata(vs,[],[(j*G+i,j*G+i+1,(j+1)*G+i+1,(j+1)*G+i) for j in range(G-1) for i in range(G-1)]);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));m,t,_,_=_mat('血水');n=NT(t);ge=n.N('ShaderNodeNewGeometry').outputs['Position'];go=n.N('ShaderNodeValue');skey(go.outputs[0],[(1,0),(86,0),(130,1)],'LINEAR');fade=n.N('ShaderNodeValue');skey(fade.outputs[0],[(1,1),(100,.9),(131,0)])
dv=n.N('ShaderNodeVectorMath');n.L(ge,dv.inputs[0]);n.L(n.xyz(n.m('MULTIPLY',go.outputs[0],.020),n.m('MULTIPLY',go.outputs[0],-.012),0.),dv.inputs[1]);x,y,_=n.sep(dv.outputs[0])[:3];wv=n.noise(n.vmad(n.noise(dv.outputs[0],90,2,out=1),(.008,.008,0),dv.outputs[0]),190,3,.55);sp_=n.m('ADD',.0062,n.m('MULTIPLY',go.outputs[0],.0060));u=n.m('SUBTRACT',x,X0-.0045);v=n.m('SUBTRACT',y,Y0-.0045);dd=n.m('ADD',n.m('SQRT',n.m('ADD',n.m('MULTIPLY',u,u),n.m('MULTIPLY',v,v))),n.m('MULTIPLY',n.m('SUBTRACT',wv,.5),.012));q=n.m('DIVIDE',dd,sp_);al=n.m('MULTIPLY',n.m('ADD',n.r(q,.35,1.,.30,0),n.m('MULTIPLY',n.r(q,.84,.95),n.r(q,.95,1.02,.32,0))),n.m('MULTIPLY',fade.outputs[0],n.r(wv,.38,.6,.35,1.)))
b=n.N('ShaderNodeBsdfPrincipled');b.inputs['Base Color'].default_value=(.23,.018,.012,1);b.inputs['Roughness'].default_value=.18;tr=n.N('ShaderNodeBsdfTransparent');n.L(mxs(al,tr.outputs[0],b.outputs[0]),n.N('ShaderNodeOutputMaterial').inputs[0]);me.materials.append(m);bo=link(D.objects.new('血水',me));until(bo,CUT)

R=rnd(19);px0,py0,PW,PH=X0+.0145,2.1770,.050,.036;nu,nv_=150,108
def paper(u,v):
    x=px0+u*PW+(.0016*noise.noise((v*7,1.,2.))+.0007*noise.noise((v*31,4.,2.))+.0003*noise.noise((v*90,4.,7.)))*(1-u)**3;y=py0+v*PH+(.0014*noise.noise((u*6,9.,2.))+.0006*noise.noise((u*34,5.,2.)))*v**4;a=math.radians(-14);cx,cy=px0+PW/2,py0+PH/2;x,y=cx+(x-cx)*math.cos(a)-(y-cy)*math.sin(a),cy+(x-cx)*math.sin(a)+(y-cy)*math.cos(a)
    y=max(2.1665,y);p,nn=surf(x,y);cr=.0011*max(0,1-abs(u*.8+v*.5-.62)/.035)**1.5+.0008*max(0,1-abs(v-.35*u-.42)/.03)**1.5+.0007*max(0,noise.noise((u*5,v*5,3.)))+.0030*max(0,(u+v-1.55)/.45)**2+.00012*noise.noise((u*60,v*60,1.));return p+nn*(.00022+cr)
vs=[tuple(paper(i/(nu-1),j/(nv_-1))) for j in range(nv_) for i in range(nu)];me=D.meshes.new('鱼纸');me.from_pydata(vs,[],[(j*nu+i,j*nu+i+1,(j+1)*nu+i+1,(j+1)*nu+i) for j in range(nv_-1) for i in range(nu-1)]);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));pap=link(D.objects.new('鱼纸',me));q=pap.modifiers.new('t','SOLIDIFY');q.thickness=.00011;q.offset=1
m,t,_,_=_mat('湿纸');n=NT(t);ge=n.N('ShaderNodeNewGeometry').outputs['Position'];fb=n.noise(ge,900,5,.7);wt_n=n.r(n.noise(ge,70,4,.6),.36,.62);col=n.mix(wt_n,(.52,.45,.34),(.30,.245,.17));col=n.mix(n.r(fb,.56,.72,0,.35),col,(.20,.15,.09));vb=n.r(n.noise(ge,48,3,.6,.5),.60,.74,0,.55);col=n.mix(vb,col,(.24,.035,.022));b=n.N('ShaderNodeBsdfPrincipled');n.L(col,b.inputs['Base Color']);n.L(n.r(wt_n,0,1,.62,.24),b.inputs['Roughness']);bu=n.N('ShaderNodeBump');bu.inputs['Strength'].default_value=.4;bu.inputs['Distance'].default_value=.00008;n.L(fb,bu.inputs['Height']);n.L(bu.outputs[0],b.inputs['Normal']);tl=n.N('ShaderNodeBsdfTranslucent');n.L(col,tl.inputs[0]);n.L(mxs(.28,b.outputs[0],tl.outputs[0]),n.N('ShaderNodeOutputMaterial').inputs[0]);me.materials.append(m)
ink,t,_,_=_mat('蓝戳');n=NT(t);ge=n.N('ShaderNodeNewGeometry').outputs['Position'];b=n.N('ShaderNodeBsdfDiffuse');b.inputs[0].default_value=(.020,.045,.16,1);tr=n.N('ShaderNodeBsdfTransparent');n.L(mxs(n.r(n.noise(ge,600,4,.7),.38,.60,.30,.92),tr.outputs[0],b.outputs[0]),n.N('ShaderNodeOutputMaterial').inputs[0])
import bmesh
st=glyphs('鮮魚',size=.0165,depth=0,bevel=0,fnt=font('Kessler'),name='戳',res=3)
for o_ in list(st):
    bm=bmesh.new();bm.from_mesh(o_.data);bmesh.ops.triangulate(bm,faces=bm.faces[:])
    for _ in range(4):bmesh.ops.subdivide_edges(bm,edges=[e for e in bm.edges if e.calc_length()>.0010],cuts=1);bmesh.ops.triangulate(bm,faces=bm.faces[:])
    kill=[]
    for v in bm.verts:
        u,w=(v.co.x+o_.location.x)/PW+.44,(v.co.y+o_.location.y)/PH+.53
        if not(.004<u<.996 and .004<w<.996):kill.append(v)
        else:e=1e-3;p=paper(u,w);g=(paper(u+e,w)-paper(u-e,w)).cross(paper(u,w+e)-paper(u,w-e)).normalized();v.co=p+g*.00016
    bmesh.ops.delete(bm,geom=kill,context='VERTS');bm.to_mesh(o_.data);bm.free();o_.data.materials.clear();o_.data.materials.append(ink);o_.parent=None;o_.matrix_world=Matrix()
D.objects.remove(st.root)
ice,t,_,_=_mat('碎冰');n=NT(t);ob=n.N('ShaderNodeTexCoord').outputs['Object'];b=n.N('ShaderNodeBsdfPrincipled');I=b.inputs;I['IOR'].default_value=1.31;I['Transmission Weight'].default_value=1;I['Base Color'].default_value=(.97,.99,1,1);n.L(n.r(n.noise(ob,420,4,.65),.45,.70,.015,.38),I['Roughness']);bu=n.N('ShaderNodeBump');bu.inputs['Strength'].default_value=.35;bu.inputs['Distance'].default_value=.0002;n.L(n.noise(ob,520,3),bu.inputs['Height']);n.L(bu.outputs[0],I['Normal']);tr=n.N('ShaderNodeBsdfTransparent');tr.inputs[0].default_value=(.90,.94,.96,1);n.L(mxs(n.N('ShaderNodeLightPath').outputs['Is Shadow Ray'],b.outputs[0],tr.outputs[0]),n.N('ShaderNodeOutputMaterial').inputs[0])
IC=[(X0-.0125,2.2115,.0021),(X0-.0165,2.2065,.0014),(X0+.0125,2.2165,.0024)]+[(R.uniform(X0-.055,X0+.075),R.uniform(2.182,2.222),R.uniform(.0012,.0044)) for _ in range(17)]
for i,(x,y,q) in enumerate(IC):
    if i>2 and math.hypot(x-X0,y-Y0)<.021:continue
    bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=4,radius=1);cut=[(Vector((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1))).normalized(),R.uniform(.50,.86)) for _ in range(9)];sd=R.uniform(0,50)
    for v in bm.verts:
        w=v.co.copy()
        for nn,d in cut:
            k=w.dot(nn)-d
            if k>0:w-=nn*k*.93
        v.co=w*(1+.07*noise.noise(w*1.7+Vector((sd,0,0))))
    me=D.meshes.new('冰');bm.to_mesh(me);bm.free();me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.materials.append(ice);o_=link(D.objects.new('冰%d'%i,me));inp=px0-.002<x<px0+PW and py0<y<py0+PH;p,nn=surf(x,y);T_=arrive(x,y);T_=min(T_,400);o_.rotation_euler=(R.uniform(0,6),R.uniform(0,6),R.uniform(0,6));mv=Vector((-.010,.012,0))
    for f,g,k in((1,1.06,0),(T_-1,.94,0),(T_+16,.62,.35),(T_+34,.12,1)):y_=min(2.234,y+mv.y*k);pp,nn=surf(x+mv.x*k,y_);o_.location=pp+nn*(q*g*.50+(.0012 if inp and k<.1 else 0));o_.scale=(q*g,q*g*.86,q*g*.74);o_.keyframe_insert('location',frame=f);o_.keyframe_insert('scale',frame=f)
    if T_<120:until(o_,int(T_)+34)

for k,(x,y,r) in enumerate(((4.955,2.535,.026),(5.135,2.52,.022))):p=foam_raft((x,y,WL),r,seed=60+k,bubble=.0013);drift(p,(.012,-.010),seed=k+20,bob=.0002)

KA=low('主光A',(4.755,2.545,.692),(X0,Y0,.609),.045,.075,.32,(.80,.90,1.));KS_=low('主光A_鳞',(4.80,2.60,.702),(X0,Y0,.609),.045,.075,2.6,(.84,.92,1.));cl=D.collections.new('只照鳞');[cl.objects.link(q) for q in fs.children_recursive if q.type=='MESH'];KS_.light_linking.receiver_collection=cl;until(KS_,CUT)
KBS=[low('主光B%d'%i,(4.90+a_*.030,2.735+a_*.012,.300+b_*.038),(C.x+a_*.030,C.y-.01,WL+b_*.038),.044,.056,.125,(.80,.90,1.)) for i,(a_,b_) in enumerate(((-1,-1),(1,-1),(-1,1),(1,1)))]
until(KA,CUT)
for q in KBS:
    for f,e in((1,.125),(CUT0-1,.125),(CUT0,0),(CUT-1,0),(CUT,.125)):q.data.energy=e;q.data.keyframe_insert('energy',frame=f)
    interp(q.data,'CONSTANT')
q=O('窗_主光').data
for f,e in((1,1.0),(CUT0,.10)):q.energy=e;q.keyframe_insert('energy',frame=f)
interp(q,'CONSTANT')
import look
look.haze(.004,box=((4.0,1.75,.05),(6.0,3.05,1.3)))
def soft(f,w,lo,hi):
    s_=Vector();t=0
    for d in range(-w,w+1):k=1-abs(d)/(w+1);s_+=SL[max(lo,min(hi,f+d))]*k;t+=k
    return s_/t

def shot(CP,f0,f1,aim,**k):
    K=[]
    for f in list(range(f0,f1,6))+[f1]:t,fc=aim(f);K.append(dict(f=f,at=tuple(catmull(CP,f)),to=tuple(t),focus=tuple(fc),mm=100,roll=k['r0']+(k['r1']-k['r0'])*(f-f0)/(f1-f0)))
    return camera(K,hand=.08,fstop=k['fs'],seed=8,breath=False)
c0=Vector((X0,Y0,.6064))
camA=shot([(CUT0,Vector((X0-.0150,2.1478,.6200))),(84,Vector((X0-.0050,2.1455,.6212))),(114,Vector((X0+.0035,2.1462,.6228))),(132,Vector((X0+.0060,2.1530,.6330)))],CUT0,CUT-1,lambda f:(c0.lerp(soft(f,6,1,CUT-1),sm((f-112)/16)*.8)+Vector((0,0,.0008)),SL[f]+Vector((0,-.001,.001))),r0=-1.2,r1=.6,fs=56)
hub=Vector((C.x,C.y-.004,WL-.002))
def aimB(f):a=soft(f,13,139,250);w=sm((f-168)/92);return a.lerp(hub,.10+.90*w),(SL[max(139,f)] if f<250 else SL[250]).lerp(hub,sm((f-250)/10))
camB=shot([(133,Vector((5.078,2.352,.262))),(165,Vector((5.074,2.352,.246))),(205,Vector((5.064,2.354,.226))),(240,Vector((5.052,2.358,.212))),(270,Vector((5.040,2.360,.203)))],CUT,270,aimB,r0=1.5,r1=-1,fs=30)
camO=camera([dict(f=1,at=(4.965,2.085,1.075),to=(5.022,2.318,.40),focus=(X0,Y0,.607),mm=38,roll=2.0),dict(f=CUT0-1,at=(4.980,2.095,1.005),to=(5.016,2.300,.42),focus=(X0,Y0,.607),mm=38,roll=1.2)],hand=.10,fstop=8,seed=4,breath=False)
for nm,f,c in(('O',1,camO),('A',CUT0,camA),('B',CUT,camB)):S.timeline_markers.new(nm,frame=f).camera=c
S.camera=camO
