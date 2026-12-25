"""render script"""
import sys,os;R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))));sys.path.insert(0,R+'/lib');import s09;from s09 import *
from s09 import _curves
import mad_detail as MD
from props09 import tablet as TB,hero_window as HW
N=690;begin(N);RND=random.Random(905);LANE=-1.75;STOP=-14.7;GREEN=556;GO=589

CK=[(0,-92),(70,-67),(150,-40.5),(215,-22.6),(262,-15.9),(292,STOP)]
def cary(f):
    if f<=292:return spline(CK,f)
    t=max(0.,(f-GO)/30);return STOP+.5*1.9*t*t*min(1,.35+t*.45)
hearse(N,cary);SIG=[(0,0),(GREEN,1)];signal(SIG)

for b in list(D.lights)+list(O)+[m.node_tree for m in D.materials if m.node_tree]:
    if not b.animation_data:continue
    for d in list(b.animation_data.drivers):
        if not any(v.targets[0].data_path=='["signal"]' for v in d.driver.variables if v.name=='s'):continue
        ex,pa,ix=d.driver.expression,d.data_path,d.array_index;arr=pa=='color' and hasattr(b,'matrix_world')
        b.driver_remove(pa,ix) if arr else b.driver_remove(pa)
        own,at=(b.path_resolve(pa.rsplit('.',1)[0]),pa.rsplit('.',1)[1]) if '.' in pa else (b,pa)
        k_=11. if b.name=='信号灯_76_西北_G' else 1. if b.name=='信号灯_76_西北_R' else 1.
        for f,v_ in SIG:
            v_=eval(ex,{'s':float(v_)})*k_
            if arr:getattr(own,at)[ix]=v_;own.keyframe_insert(at,index=ix,frame=f)
            else:setattr(own,at,float(v_));own.keyframe_insert(at,frame=f)
        for fc in _curves(b.animation_data.action):
            for k in fc.keyframe_points:k.interpolation='CONSTANT'

CP=[(0,(11.0,21.,95.4)),(200,(10.6,17,94.6)),(330,(10.0,12,93.2)),(555,(8.6,6,89.5)),(690,(8.2,5,88.5))]
CL=[(0,(-3.,-13.5,0)),(110,(-2.6,-11.5,0)),(215,(-2.,-9.6,0)),(310,(-1.9,-8.3,0)),(420,(-1.9,-9.9,0)),(540,(-2.1,-11.9,.5)),(600,(-2.,-11.7,.5)),(690,(-1.7,-9.,.5))]
CU=[(0,121),(150,112),(300,101),(560,82),(690,74)]
CH=[(0,46),(110,42),(215,34),(310,31),(420,27),(540,23.4),(566,23.4),(620,26.),(690,30)]
def campose(f):
    p=spline(CP,f);l=spline(CL,f);a=math.radians(spline(CU,f));t=f/FPS
    n=lambda k,h:sum(noise.noise(V((t*h*m+66+k*31.7,k*3.1,m)))/m for m in(1,2.1,4.3))
    d=(l-p).normalized();r=d.cross(V((math.cos(a),math.sin(a),0))).normalized();u=r.cross(d);w=spline(CH,f)/50
    q=Matrix((r,u,-d)).transposed().to_quaternion()@Quaternion((0,0,1),math.radians(n(1,.35)*.4))@Quaternion((1,0,0),math.radians(n(2,.45)*.32*w))@Quaternion((0,1,0),math.radians(n(3,.4)*.32*w))
    return p+V((n(4,.4),n(5,.37),n(6,.5)))*.02,q,(l-p).length*20.25/spline(CH,f)
dotv=lambda f:V((LANE,cary(f),1.))
cd=D.cameras.new('CAM');CAM=O.new('CAM',cd);S.collection.objects.link(CAM);S.camera=CAM;cd.sensor_width=36;cd.clip_start,cd.clip_end=.01,3000;cd.dof.use_dof=True;cd.dof.aperture_ratio=1.33;CAM.rotation_mode='QUATERNION';_q=None
for f in range(0,N+2):
    p,q,ln=campose(f)
    if _q and _q.dot(q)<0:q=-q
    _q=q;CAM.location=p;CAM.rotation_quaternion=q;cd.lens=ln;cd.dof.focus_distance=(dotv(f)-p).length;cd.dof.aperture_fstop=ln/10.
    CAM.keyframe_insert('location',frame=f);CAM.keyframe_insert('rotation_quaternion',frame=f);cd.keyframe_insert('lens',frame=f);cd.dof.keyframe_insert('focus_distance',frame=f);cd.dof.keyframe_insert('aperture_fstop',frame=f)
lin(CAM);lin(cd)

class G:
    def __init__(s,nt):s.t=nt;s.L=nt.links.new
    def n(s,ty,inp={},**k):
        x=s.t.nodes.new(ty)
        for a,v in k.items():setattr(x,a,v)
        for a,v in inp.items():
            if hasattr(v,'is_output'):s.L(v,x.inputs[a])
            else:x.inputs[a].default_value=v
        return x
    def m(s,op,a,b=0.,c=0.,clamp=False):return s.n('ShaderNodeMath',{0:a,1:b,2:c},operation=op,use_clamp=clamp).outputs[0]
    def rng(s,v,a,b,c=0.,d=1.):return s.n('ShaderNodeMapRange',{0:v,1:a,2:b,3:c,4:d},interpolation_type='SMOOTHSTEP').outputs[0]
    def key(s,K):
        """render script"""
        o=s.n('ShaderNodeValue').outputs[0]
        for f,v in K:o.default_value=v;o.keyframe_insert('default_value',frame=f)
        return o
def shader(name):
    m=D.materials.new(name);m.use_nodes=True;m.node_tree.nodes.clear();return m,G(m.node_tree),m.node_tree.nodes.new('ShaderNodeOutputMaterial')
def glow(g,o,c,e):
    """render script"""
    a=g.n('ShaderNodeAddShader',{0:g.n('ShaderNodeEmission',{0:(*c,1),1:e}).outputs[0],1:g.n('ShaderNodeBsdfTransparent').outputs[0]});g.L(a.outputs[0],o.inputs[0])
def only_cam(o):
    for k in('visible_shadow','visible_diffuse','visible_glossy','visible_transmission'):setattr(o,k,False)
def mesh(name,v,fc,m,uv=None):
    me=D.meshes.new(name);me.from_pydata(v,[],fc);me.materials.append(m);m.cycles.emission_sampling='NONE';o=O.new(name,me);S.collection.objects.link(o);only_cam(o)
    if uv:
        l=me.uv_layers.new()
        for p in me.polygons:
            for i in p.loop_indices:l.data[i].uv=uv[me.loops[i].vertex_index]
    return o

K_=.05;LOCK=228
def carx(f):return LANE+noise.noise(V((f*.02,1.5,0)))*.05
def dotw(f):return V((carx(f),cary(f)-.73,1.87))
def ahead(f):
    """render script"""
    k=1-sm(f,50,LOCK);h=1-sm(f,172,LOCK);return V((spline([(0,-9.),(110,-5.5),(200,-3.)],f)-LANE,spline([(0,-21.),(110,-20.5),(200,-21.)],f)-cary(f)+.73,0))*h,math.radians(-17)*k,1-.46*k
def glassM(f):
    p=CAM_P[f];of,ro,sc=ahead(f);d=dotw(f);A=Matrix.Translation(d+of)@Matrix.Rotation(ro,4,'Z')@Matrix.Diagonal((sc,sc,1,1))@Matrix.Translation(-d)
    return Matrix.Translation(p)@Matrix.Diagonal((K_,)*3+(1,))@Matrix.Translation(-p)@A
CAM_P={f:campose(f)[0] for f in range(0,N+2)}
def ride(o,fn):
    o.rotation_mode='QUATERNION'
    for f in range(0,N+2):
        l,q,s_=fn(f).decompose();o.location,o.rotation_quaternion,o.scale=l,q,s_
        for k in('location','rotation_quaternion','scale'):o.keyframe_insert(k,frame=f)
    lin(o)
def quad(x0,x1,y0,y1,z=.3):
    i=len(v);v.extend([(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)]);fc.append((i,i+1,i+2,i+3))
MF=[(0,.55),(30,.8),(LOCK,1.),(312,1.),(420,.0)]
def mask(g,co):
    """render script"""
    s_=g.n('ShaderNodeSeparateXYZ',{0:co});y0=g.key([]) if False else g.n('ShaderNodeValue').outputs[0]
    for f in range(0,N+2,3):y0.default_value=cary(f);y0.keyframe_insert('default_value',frame=f)
    gx=g.key([(0,36.),(90,38.),(LOCK,150.)]);gy=g.key([(0,24.),(90,26.),(LOCK,120.)]);R_=5.
    ax=g.m('SUBTRACT',g.m('ABSOLUTE',g.m('SUBTRACT',s_.outputs[0],4.)),g.m('SUBTRACT',gx,R_));ay=g.m('SUBTRACT',g.m('ABSOLUTE',g.m('SUBTRACT',g.m('SUBTRACT',s_.outputs[1],y0),6.)),g.m('SUBTRACT',gy,R_))
    q=g.m('SQRT',g.m('ADD',g.m('POWER',g.m('MAXIMUM',ax,0.),2.),g.m('POWER',g.m('MAXIMUM',ay,0.),2.)));return g.m('ADD',g.m('SUBTRACT',q,R_),g.m('MINIMUM',g.m('MAXIMUM',ax,ay),0.))
v,fc=[],[];quad(-300,300,-400,300,.3);m,g,o_=shader('倒影_屏幕');dd=mask(g,g.n('ShaderNodeTexCoord').outputs['Object'])
rim=g.m('MULTIPLY',g.rng(g.m('ABSOLUTE',g.m('ADD',dd,.35)),.0,.45,1.,0.),g.key([(0,1.),(90,1.),(LOCK,0.)]))
glow(g,o_,(.22,.36,.62),g.m('MULTIPLY',g.key(MF),g.m('ADD',g.m('MULTIPLY',g.rng(dd,-.5,0.,1.,0.),g.key([(0,.016),(90,.013),(LOCK,.0015)])),g.m('MULTIPLY',rim,.07))));PANEL=mesh('倒影_屏幕',v,fc,m)
ride(PANEL,glassM)

RF=TB.reflection(CAM,path=dotw,frames=N,campos=lambda f:CAM_P[min(f,N+1)],k=K_,drift=ahead,half=((0,36.,24.),(90,38.,26.),(LOCK,150.,120.)),power=((0,.50),(LOCK,.42),(312,.36),(430,0.)),dot_power=((0,.62),(300,.62),(400,.48),(512,0.)),labels=.55,dot_size=3.3)
for n in RF['map'].data.materials[0].node_tree.nodes:
    if n.type=='EMISSION':[RF['map'].data.materials[0].node_tree.links.remove(l) for l in list(n.inputs[1].links)];n.inputs[1].default_value=0.
RF['map'].hide_render=True
v,fc=[],[]
def ring(x0,x1,y0,y1,w,q_):
    P=[(cx+q_*math.cos(math.radians(a0+j*10)),cy+q_*math.sin(math.radians(a0+j*10)),cx+(q_-w)*math.cos(math.radians(a0+j*10)),cy+(q_-w)*math.sin(math.radians(a0+j*10))) for cx,cy,a0 in((x1-q_,y1-q_,0),(x0+q_,y1-q_,90),(x0+q_,y0+q_,180),(x1-q_,y0+q_,270)) for j in range(10)]
    i=len(v);n=len(P)
    for a,b,c,d in P:v.extend([(a,b,.3),(c,d,.3)])
    for j in range(n):a,b=i+2*j,i+2*((j+1)%n);fc.append((a,b,b+1,a+1))
for k in range(-4,4):
    h0=9. if k in(-4,3) else 5.;h1=9. if k+1 in(-4,3) else 5.
    for x0,x1 in((8.2,118),(-118,-8.2)):ring(x0,x1,k*80.3+h0,(k+1)*80.3-h1,.17,2.6)
m,g,o_=shader('倒影_路边线');dd=mask(g,g.n('ShaderNodeTexCoord').outputs['Object']);glow(g,o_,(.36,.54,.86),g.m('MULTIPLY',g.m('MULTIPLY',g.key([(0,.30),(LOCK,.26),(312,.23),(430,0.)]),1.),g.rng(dd,-1.2,0.,1.,0.)));LINES=mesh('倒影_路边线',v,fc,m);ride(LINES,glassM)
import text3d as T3
m,g,o_=shader('倒影_路名');glow(g,o_,(.50,.64,.86),g.key([(0,.0),(60,.16),(LOCK,.20),(312,.17),(420,0.)]))
NAMES=[]
for t_,x,y,a in(('麦迪逊大道',5.6,10.,90),('麦迪逊大道',5.6,-60.,90),('东76街',-24.,-.6,0),('东76街',15.,-.6,0),('东75街',15.,-80.9,0)):
    c=D.curves.new('路名','FONT');c.body=t_;c.font=T3.font('NotoSansSC-Regular.otf');c.size=1.45;c.space_character=1.12;q=O.new('路名',c);S.collection.objects.link(q);bpy.context.view_layer.update();me=D.meshes.new_from_object(q.evaluated_get(bpy.context.evaluated_depsgraph_get()));O.remove(q);D.curves.remove(c)
    me.materials.clear();me.materials.append(m);m.cycles.emission_sampling='NONE';me.transform(Matrix.Translation((x,y,.3))@Matrix.Rotation(math.radians(a),4,'Z'));q=O.new('倒影_路名',me);S.collection.objects.link(q);only_cam(q);ride(q,glassM);NAMES.append(q)

for o,dim in((LINES,.40),(RF['dot'],.30),(PANEL,.42)):
    q=o.copy();q.data=o.data.copy();S.collection.objects.link(q);q.name=o.name+'_重影';q.animation_data.action=o.animation_data.action.copy();q.animation_data.action_slot=q.animation_data.action.slots[0]
    for fc in _curves(q.animation_data.action):
        if fc.data_path=='location' and fc.array_index<2:
            for k in fc.keyframe_points:k.co.y+=(.017,-.011)[fc.array_index]
    m=o.data.materials[0].copy();q.data.materials[0]=m
    for n in [n for n in m.node_tree.nodes if n.type=='EMISSION']:
        l=n.inputs[1].links[0].from_socket;x=m.node_tree.nodes.new('ShaderNodeMath');x.operation='MULTIPLY';x.inputs[1].default_value=dim;m.node_tree.links.new(l,x.inputs[0]);m.node_tree.links.new(x.outputs[0],n.inputs[1])

MD.no_people()
for o in O:
    if '_man' in o.name:o.hide_render=True
    if o.name.startswith('停车_') and abs(o.location.x)<60 and -76<o.location.y<70:o.hide_render=True
    if o.name.startswith(('信号灯_76_东南_','信号灯_75_东南_')):o.hide_render=True

BR=[(0,0.),(196,0.),(203,.72),(292,1.),(GO-9,1.),(GO-4,0.),(690,0.)]
W0,W1,W2=586,598,612;WSG=-1
def dress_car():
    s09.lamps(head=1.,drl=.3,tail=1.,brake=BR,plate=1.,salt=.35,wet=.4,frost=.3,tint=.08,gain=dict(head=4.,tail=3.5,brake=8.))
    HB=O['HEARSE_BODY'];RT=O['灵车_根'];bpy.context.view_layer.update();iv=RT.matrix_world.inverted();dg=bpy.context.evaluated_depsgraph_get()
    for o in O['HEARSE_ROOT'].children_recursive:
        if o.type=='LIGHT' and o.name.startswith('HF_beam_'):o.data.color=(1,.80,.54)
    def drop(o):
        """render script"""
        e=o.evaluated_get(dg);M=iv@o.matrix_world;Mi=M.inverted()
        def h(x,y):
            p=Mi@V((x,y,3));ok,c,*_=e.ray_cast(p,((Mi@V((x,y,0)))-p).normalized());return (M@c).z if ok else None
        return h

    sn=O['灵车_顶雪'];sn.data=sn.data.copy();h=drop(O['BODY_shell'])
    for q in sn.data.vertices:
        z=h(q.co.x,q.co.y)
        if z is not None:q.co.z=z+.008+max(0.,q.co.z-z)*.45
    m,g,o_=shader('车顶新雪');ob=g.n('ShaderNodeTexCoord').outputs['Object'];u=g.n('ShaderNodeSeparateXYZ',{0:ob}).outputs;a=g.n('ShaderNodeTexNoise',{0:ob,2:1.9,3:8.,4:.62}).outputs[0]
    ed=g.m('ADD',g.m('MAXIMUM',g.m('SUBTRACT',g.m('ABSOLUTE',u[0]),.56),g.m('SUBTRACT',g.m('ABSOLUTE',g.m('SUBTRACT',u[1],1.86)),1.56)),g.m('MULTIPLY',g.m('SUBTRACT',a,.5),.22))
    cov=g.key([(0,.62),(292,.60),(440,.52),(575,.43),(690,.43)]);al=g.m('MULTIPLY',g.m('MULTIPLY',g.rng(g.m('SUBTRACT',a,cov),-.03,.07),g.rng(ed,-.03,.05,1.,0.)),.92)
    bp=g.n('ShaderNodeBump',{'Height':a,'Strength':.6,'Distance':.04}).outputs[0];pb=g.n('ShaderNodeBsdfPrincipled',{'Base Color':(.70,.73,.78,1),'Roughness':.75,'Normal':bp}).outputs[0];g.L(g.n('ShaderNodeMixShader',{0:al,1:g.n('ShaderNodeBsdfTransparent').outputs[0],2:pb}).outputs[0],o_.inputs[0]);sn.data.materials.clear();sn.data.materials.append(m)

    for sx in(-1,1):
        l=D.lights.new('帘边灯','AREA');l.shape='RECTANGLE';l.size=1.7;l.size_y=.03;l.energy=5.;l.color=(1,.72,.46);o=O.new('帘边灯',l);S.collection.objects.link(o);o.visible_camera=False
        o.matrix_world=RT.matrix_world@Matrix.Translation((sx*.765,2.42,1.60))@(V((-sx*.35,0,-1))).to_track_quat('-Z','X').to_matrix().to_4x4();w_=o.matrix_world.copy();o.parent=HB;o.matrix_parent_inverse=HB.matrix_world.inverted();o.matrix_world=w_

    WS=O['GLASS_WS'];h=drop(WS);PV=[];nx,ny=72,44;v,fc,id_=[],[],{}
    for n,sg in(('WIPER_L',WSG),('WIPER_R',-WSG)):
        w=O[n];w.rotation_mode='XYZ';M=(iv@w.matrix_world).inverted();bl=O[n+'_blade'];P=sorted((M@(iv@bl.matrix_world@q.co) for q in bl.data.vertices),key=lambda q:q.xy.length);e_=P[-1];PV.append((M,sg,P[0].xy.length,e_.xy.length,math.atan2(e_.y,e_.x)))
    for j in range(ny+1):
        for i in range(nx+1):
            x=-.72+1.44*i/nx;y=-1.05+.80*j/ny;z=h(x,y)
            if z is not None:id_[i,j]=len(v);v.append((x,y,z+.007))
    for j in range(ny):
        for i in range(nx):
            q=[id_.get(k) for k in((i,j),(i+1,j),(i+1,j+1),(i,j+1))]
            if None not in q:fc.append(q)
    m,g,o_=shader('风挡薄雪');ob=g.n('ShaderNodeTexCoord').outputs['Object'];nn=g.n('ShaderNodeTexNoise',{0:ob,2:7.,3:6.}).outputs[0];A=g.key([(0,-.2),(W0-1,-.2)]+[(f,1.01*sm(f,W0,W1)) for f in range(W0,W1+1)]);cl=0.
    for k in(0,1):
        at=lambda n:g.n('ShaderNodeAttribute',attribute_name=n+str(k)).outputs['Fac'];an,ra=at('an'),at('ra');cl=g.m('MAXIMUM',cl,g.m('MULTIPLY',g.m('MULTIPLY',g.rng(ra,.0,.04),g.rng(ra,1.02,.99)),g.m('MULTIPLY',g.m('LESS_THAN',an,A),g.m('GREATER_THAN',an,-.12))))
    al=g.m('MULTIPLY',g.rng(nn,g.key([(0,.95),(292,.80),(585,.34)]),g.key([(0,1.05),(292,.95),(585,.52)])),g.m('SUBTRACT',.93,g.m('MULTIPLY',cl,.90)))
    g.L(g.n('ShaderNodeMixShader',{0:al,1:g.n('ShaderNodeBsdfTransparent').outputs[0],2:g.n('ShaderNodeBsdfPrincipled',{'Base Color':(.72,.75,.80,1),'Roughness':.8}).outputs[0]}).outputs[0],o_.inputs[0]);f_=mesh('风挡薄雪',v,fc,m)
    for k,(M,sg,r0,r1,a0) in enumerate(PV):
        an,ra=[],[]
        for q in v:
            l=M@V(q);d=(math.atan2(l.y,l.x)-a0)*sg;d=(d+math.pi)%(2*math.pi)-math.pi;an.append(d/math.radians(84));ra.append((l.xy.length-r0)/(r1-r0))
        for n,s_ in(('an',an),('ra',ra)):f_.data.attributes.new(n+str(k),'FLOAT','POINT').data.foreach_set('value',s_)
    f_.matrix_world=RT.matrix_world.copy();f_.parent=HB;f_.matrix_parent_inverse=HB.matrix_world.inverted();f_.visible_diffuse=f_.visible_glossy=True
    for n,sg in(('WIPER_L',WSG),('WIPER_R',-WSG)):
        w=O[n]
        for f in range(W0-1,W2+2):w.rotation_euler[2]=sg*math.radians(84)*(sm(f,W0,W1) if f<=W1 else 1-sm(f,W1,W2));w.keyframe_insert('rotation_euler',index=2,frame=f)
        lin(w)

MD.real_night(-75,52,'top',lit=.07,lamps=1.25,dead=.12,lanes=((LANE,.45),(1.7,.42),(-.4,.12)),mist=(112.,210.));MD.stop_line(-10.2,strength=.8)
for l in D.lights:
    if l.name.startswith('路灯光_'):l.color=(1,.70,.43)
O['套房窗光'].data.energy=18
for i,e in((81,1400),(88,1500),(80,1100)):
    o=O[f'路灯光_{i}'];o.hide_render=False;o.data=o.data.copy();o.data.energy=e;o.data.color=(1,.70,.43)
    for k in('光晕','灯头亮','灯头晕'):
        if f'{k}_{i}' in O:O[f'{k}_{i}'].hide_render=False
for k in'RG':l=O['信号灯_76_西北_'+k].data;l.spot_size=2.4;l.spot_blend=1.
b_=next(n for n in S.world.node_tree.nodes if n.type=='BACKGROUND');b_.inputs[0].default_value=(.022,.030,.046,1);b_.inputs[1].default_value=.55
for o in O:
    if o.type=='LIGHT' and o.name.startswith(('屋顶门灯','棚下灯')):o.hide_render=True
MD.near_snow(((-4.5,-7.5,-17.),(.9,2.,-.7)),2600,follow=CAM,r=(.004,.012),near=.8)
dress_car()

nx,ny=46,130;v,fc,uv=[],[],[]
for j in range(ny+1):
    for i in range(nx+1):
        x=LANE+(i/nx-.5)*2.9;y=STOP-.73+(j/ny-.5)*7.6;v.append((x,y,MD.ground_z(x,y)+.022));uv.append(((i/nx-.5)*2.9,(j/ny-.5)*7.6))
for j in range(ny):
    for i in range(nx):a_=j*(nx+1)+i;fc.append((a_,a_+1,a_+nx+2,a_+nx+1))
m,g,o_=shader('停过车的印子');u=g.n('ShaderNodeSeparateXYZ',{0:g.n('ShaderNodeUVMap').outputs[0]});p3=g.n('ShaderNodeNewGeometry').outputs['Position'];a=g.n('ShaderNodeTexNoise',{0:p3,2:2.4,3:8.,4:.66}).outputs[0];b=g.n('ShaderNodeTexNoise',{0:p3,2:11.,3:5.}).outputs[0];nn=g.m('MULTIPLY',g.m('SUBTRACT',a,.5),.42)
ed=g.m('MAXIMUM',g.m('SUBTRACT',g.m('ABSOLUTE',u.outputs[0]),.93),g.m('SUBTRACT',g.m('ABSOLUTE',u.outputs[1]),3.05));al=g.rng(g.m('ADD',ed,nn),-.05,.08,1.,0.)
hot=g.rng(g.m('ADD',g.n('ShaderNodeVectorMath',{0:g.n('ShaderNodeCombineXYZ',{0:u.outputs[0],1:g.m('MULTIPLY',g.m('SUBTRACT',u.outputs[1],1.9),.7)}).outputs[0]},operation='LENGTH').outputs['Value'],nn),.35,.95,1.,0.)
c=g.n('ShaderNodeMix',{0:hot,6:g.n('ShaderNodeMix',{0:g.rng(b,.35,.65),6:(.10,.098,.095,1),7:(.27,.27,.28,1)},data_type='RGBA').outputs[2],7:(.022,.021,.02,1)},data_type='RGBA').outputs[2]
pb=g.n('ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':g.m('SUBTRACT',.7,g.m('MULTIPLY',hot,.45)),'Normal':g.n('ShaderNodeBump',{'Height':b,'Strength':.5,'Distance':.03}).outputs[0]}).outputs[0];g.L(g.n('ShaderNodeMixShader',{0:al,1:g.n('ShaderNodeBsdfTransparent').outputs[0],2:pb}).outputs[0],o_.inputs[0])
pr=mesh('停过车的印子',v,fc,m,uv);pr.visible_diffuse=pr.visible_glossy=True;step(pr,'hide_render',0,True);step(pr,'hide_render',320,False)

gm=O['真雪街'].data.materials[0];g=G(gm.node_tree);pb=next(n for n in gm.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
p3=g.n('ShaderNodeNewGeometry').outputs['Position'];u=g.n('ShaderNodeSeparateXYZ',{0:p3});X_,Y_=u.outputs[0],u.outputs[1]
a=g.n('ShaderNodeTexNoise',{0:p3,2:.35,3:3.,4:.5}).outputs[0];nn=g.m('MULTIPLY',g.m('SUBTRACT',g.n('ShaderNodeTexNoise',{0:p3,2:2.4,3:5.,4:.55}).outputs[0],.5),.30)
al=g.m('MINIMUM',.985,g.m('ADD',g.key([(0,.80),(290,.82),(575,.955),(690,.96)]),g.m('MULTIPLY',g.m('SUBTRACT',a,.5),.22)))
ex=g.m('ABSOLUTE',g.m('SUBTRACT',X_,LANE));foot=g.rng(g.m('ADD',g.m('MAXIMUM',g.m('SUBTRACT',ex,.93),g.m('SUBTRACT',g.m('ABSOLUTE',g.m('SUBTRACT',Y_,STOP-.73)),3.05)),nn),-.05,.08,1.,0.);foot=g.m('MULTIPLY',foot,g.key([(0,0.),(300,0.),(330,1.),(690,1.)]))
for m in D.materials:
    if m.node_tree and m.node_tree.animation_data:
        for d in m.node_tree.animation_data.drivers:
            if d.driver.expression=='v-2.84':d.driver.expression='v-2.33'
cy=g.n('ShaderNodeValue').outputs[0]
for f in range(0,N+2):cy.default_value=cary(f)-2.33;cy.keyframe_insert('default_value',frame=f)
old=g.m('MULTIPLY',g.m('LESS_THAN',Y_,STOP-3.2),g.key([(292,0.),(575,.45)]))
rut=g.m('MULTIPLY',g.m('MULTIPLY',g.rng(g.m('ADD',g.m('ABSOLUTE',g.m('SUBTRACT',ex,.81)),g.m('MULTIPLY',nn,.16)),.115,.165,1.,0.),g.m('LESS_THAN',Y_,cy)),g.m('SUBTRACT',1.,old))

sx=g.m('ADD',X_,g.m('MULTIPLY',Y_,.05));ln=g.m('SUBTRACT',Y_,g.m('ADD',-7.6,g.m('ADD',g.m('MULTIPLY',X_,.075),g.m('MULTIPLY',g.m('SINE',g.m('MULTIPLY',X_,.55)),.16))));ce=g.m('DIVIDE',sx,.37);fl=g.m('FLOOR',ce);sd=g.m('SUBTRACT',g.m('MULTIPLY',g.m('FLOORED_MODULO',fl,2.),.24),.12)
jt=g.n('ShaderNodeTexWhiteNoise',{'W':fl},noise_dimensions='1D').outputs['Value'];px=g.m('MULTIPLY',g.m('SUBTRACT',g.m('SUBTRACT',ce,fl),g.m('ADD',.42,g.m('MULTIPLY',jt,.16))),.37);py=g.m('ADD',g.m('SUBTRACT',ln,sd),g.m('MULTIPLY',g.m('SUBTRACT',jt,.5),.07))
q=g.m('SQRT',g.m('ADD',g.m('POWER',g.m('ABSOLUTE',g.m('DIVIDE',px,.150)),2.),g.m('POWER',g.m('ABSOLUTE',g.m('DIVIDE',py,.062)),2.)));step_=g.m('MULTIPLY',g.rng(q,1.15,.7,0.,1.),g.m('MULTIPLY',g.rng(g.m('ABSOLUTE',X_),8.2,7.8),g.key([(0,.75),(292,.72),(575,.50)])))
bare=g.m('MAXIMUM',foot,rut);road=g.rng(g.m('ABSOLUTE',X_),8.6,7.0,.62,1.);al=g.m('MULTIPLY',g.m('MULTIPLY',al,road),g.m('SUBTRACT',1.,bare))
bc=pb.inputs['Base Color'];snow=g.n('ShaderNodeMix',{0:step_,6:(.66,.675,.70,1),7:(.20,.215,.25,1)},data_type='RGBA').outputs[2]
bare_c=g.n('ShaderNodeMix',{0:g.m('MULTIPLY',bare,.88),6:bc.links[0].from_socket,7:(.075,.076,.080,1)},data_type='RGBA').outputs[2];g.L(g.n('ShaderNodeMix',{0:al,6:bare_c,7:snow},data_type='RGBA').outputs[2],bc)
ro=pb.inputs['Roughness'];g.L(g.n('ShaderNodeMix',{0:al,2:ro.links[0].from_socket,3:.82},data_type='FLOAT').outputs[0],ro)
no=pb.inputs['Normal'];sf=g.n('ShaderNodeBump',{'Height':g.m('ADD',g.m('ADD',g.m('MULTIPLY',g.n('ShaderNodeTexNoise',{0:p3,2:1.1,3:3.}).outputs[0],.05),g.m('MULTIPLY',step_,-.05)),g.m('MULTIPLY',bare,-.07)),'Strength':.8,'Distance':1.}).outputs[0]
vm=g.n('ShaderNodeMix',{0:al,4:no.links[0].from_socket,5:sf},data_type='VECTOR').outputs[1];g.L(g.n('ShaderNodeVectorMath',{0:vm},operation='NORMALIZE').outputs[0],no)
es=pb.inputs['Emission Strength']
for l in list(es.links):gm.node_tree.links.remove(l)
es.default_value=0.

v,at=[],{'f0':[],'rad':[],'vel':[]}
for i in range(150):
    f0=150+i*3.6
    if f0>689:break
    yy=cary(f0);v.append((LANE+.58,yy-3.85,.36));at['f0'].append(f0);at['rad'].append(RND.uniform(.34,.6));at['vel']+=[RND.uniform(.05,.35),RND.uniform(-.75,-.35),RND.uniform(.35,.7)]
me=D.meshes.new('尾气');me.from_pydata(v,[],[])
for k,ty in(('f0','FLOAT'),('rad','FLOAT'),('vel','FLOAT_VECTOR')):me.attributes.new(k,ty,'POINT').data.foreach_set('value' if ty=='FLOAT' else 'vector',at[k])
o=O.new('尾气',me);S.collection.objects.link(o);ng=D.node_groups.new('尾气','GeometryNodeTree');ng.interface.new_socket('G',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket('G',in_out='OUTPUT',socket_type='NodeSocketGeometry');g=G(ng)
A=lambda n,ty='FLOAT':g.n('GeometryNodeInputNamedAttribute',{0:n},data_type=ty).outputs[0]
t=g.m('MAXIMUM',g.m('DIVIDE',g.m('SUBTRACT',g.n('GeometryNodeInputSceneTime').outputs['Frame'],A('f0')),30.),0.);k=g.m('DIVIDE',g.m('SUBTRACT',1.,g.m('EXPONENT',g.m('MULTIPLY',t,-.7))),.7)
of=g.n('ShaderNodeVectorMath',{0:A('vel','FLOAT_VECTOR'),'Scale':k},operation='SCALE').outputs[0];life=g.rng(t,1.1,2.6,1.,0.);sc=g.m('MULTIPLY',g.m('MULTIPLY',A('rad'),g.m('GREATER_THAN',t,0.)),g.m('MULTIPLY',g.m('ADD',.3,g.m('MULTIPLY',t,.55)),g.m('GREATER_THAN',life,.001)))
m,h,o_=shader('尾气');fa=h.n('ShaderNodeLayerWeight',{0:.5}).outputs['Facing'];lf=h.n('ShaderNodeAttribute',attribute_type='INSTANCER',attribute_name='life').outputs['Fac'];al=h.m('MULTIPLY',h.m('MULTIPLY',h.m('POWER',h.m('SUBTRACT',1.,fa),2.4),.13),lf)
h.L(h.n('ShaderNodeMixShader',{0:al,1:h.n('ShaderNodeBsdfTransparent').outputs[0],2:h.n('ShaderNodeAddShader',{0:h.n('ShaderNodeBsdfDiffuse',{0:(.9,.9,.92,1)}).outputs[0],1:h.n('ShaderNodeBsdfTranslucent',{0:(.6,.6,.62,1)}).outputs[0]}).outputs[0]}).outputs[0],o_.inputs[0])
sp=g.n('GeometryNodeSetPosition',{0:g.n('NodeGroupInput').outputs[0],'Offset':of});st=g.n('GeometryNodeStoreNamedAttribute',{0:sp.outputs[0],'Name':'life','Value':life},data_type='FLOAT',domain='POINT')
ic=g.n('GeometryNodeMeshIcoSphere',{0:1.,1:3});ss_=g.n('GeometryNodeSetShadeSmooth',{0:ic.outputs[0]});mt=g.n('GeometryNodeSetMaterial',{0:ss_.outputs[0],'Material':m});ip=g.n('GeometryNodeInstanceOnPoints',{'Points':st.outputs[0],'Instance':mt.outputs[0],'Scale':sc});g.L(ip.outputs[0],g.n('NodeGroupOutput').inputs[0]);o.modifiers.new('GN','NODES').node_group=ng;o.visible_shadow=False

def to_exposure(ev):
    k=2**(S.view_settings.exposure-ev);S.view_settings.exposure=ev
    def cur(b,path):
        for fc in(_curves(b.animation_data.action) if b.animation_data and b.animation_data.action else []):
            if fc.data_path==path:
                for q in fc.keyframe_points:q.co.y*=k;q.handle_left.y*=k;q.handle_right.y*=k
    for l in D.lights:
        if l.animation_data and any(d.data_path=='energy' for d in l.animation_data.drivers):l.exposure+=math.log2(k)
        else:l.energy*=k;cur(l,'energy')
    for t in [m.node_tree for m in D.materials if m.node_tree]+[S.world.node_tree]:
        for n in list(t.nodes):
            i=n.inputs[1] if n.type in('EMISSION','BACKGROUND') else n.inputs['Emission Strength'] if n.type=='BSDF_PRINCIPLED' else None
            if i is None:continue
            dv=[d for d in(t.animation_data.drivers if t.animation_data else []) if d.data_path==i.path_from_id()+'.default_value']
            if dv:
                for q in dv[0].modifiers:q.coefficients=[c*k for c in q.coefficients]
            elif i.is_linked:x=t.nodes.new('ShaderNodeMath');x.operation='MULTIPLY';x.inputs[1].default_value=k;src=i.links[0].from_socket;t.links.new(src,x.inputs[0]);t.links.new(x.outputs[0],i)
            else:i.default_value*=k;cur(t,i.path_from_id()+'.default_value')
    for n in S.compositing_node_group.nodes:
        if n.type=='MIX' and n.data_type=='RGBA':n.inputs[7].default_value=[c*k for c in n.inputs[7].default_value[:3]]+[1]
        if n.type=='GLARE' and 'Threshold' in n.inputs:n.inputs['Threshold'].default_value*=k
to_exposure(2.25)
for l in D.lights:
    if l.name.startswith('HF_'):l.exposure+=math.log2(.62)
    elif not l.name.startswith(('HR_','信号灯_76')):l.energy*=.70
OLD={m.name for m in D.materials}

HW.build(side='inside',cam=CAM,dist=1.);HW.breath((1,120));HW.lamp([(0,.8),(300,.6),(430,0.)])

for m in [m for m in D.materials if m.name not in OLD and m.node_tree and '玻璃' not in m.name and '灯' not in m.name and '倒影' not in m.name]:
    for b in [n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED']:
        g=G(m.node_tree);i=b.inputs['Base Color'];src=i.links[0].from_socket if i.is_linked else tuple(i.default_value);gr=g.n('ShaderNodeTexNoise',{0:g.n('ShaderNodeMapping',{0:g.n('ShaderNodeTexCoord').outputs['Object'],'Scale':(60.,60.,3.)}).outputs[0],3:6.,4:.65}).outputs[0];k_=g.rng(gr,.3,.7,.05,.13)
        g.L(g.n('ShaderNodeMix',{0:1.,6:src,7:g.n('ShaderNodeCombineColor',{0:k_,1:g.m('MULTIPLY',k_,.92),2:g.m('MULTIPLY',k_,.84)}).outputs[0]},data_type='RGBA',blend_type='MULTIPLY').outputs[2],i)
s09.subs('09-05',CAM)
