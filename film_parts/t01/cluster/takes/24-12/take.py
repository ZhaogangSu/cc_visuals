
import os,sys; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[os.path.dirname(H),os.path.join(H,'..','..','lib'),os.path.join(H,'..','..','parts')]
import bpy,bmesh,math,random,lib24 as K,look,cloche,chip
from mathutils import Vector as V,Matrix,Quaternion,Euler,noise
from mathutils.bvhtree import BVHTree
t=K.Take('24-12',ev=.75,lamps=.5); t.sun(3,9,10,color=(1,.64,.34)); O=bpy.data.objects; COL=bpy.context.scene.collection; rad=math.radians; F=K.F; R=random.Random(12)

def move(names,dx,dy,dz=0):
    for n in names:
        o=O.get(n)
        if o and not o.parent: o.location=o.location+V((dx,dy,dz))
K.show('蛋糕盘','熔岩蛋糕','熔岩蛋糕.001','熔岩蛋糕.002','熔岩蛋糕.003','流出来的浆','芯里的浆','甜品勺',vis=False); move(['菠菜碗','菠菜'],-.28,-.12); move(['ctl_chips','薯片_把手'],.42,.30,-.03)
TH=rad(20); S=V((.30,1.235,K.ground(.30,1.235)[0].z-.0004))
M0=Matrix.Translation(S)@Matrix.Rotation(TH,4,'Z'); W=lambda x,y,z=0:tuple(M0@V((x,y,z)))
g=cloche.build(mist=1.,pivot=90); g.location=S; g.rotation_euler=(0,0,TH)
for o in g.children_recursive:
    if o.name.startswith('珠边'):
        me=o.data; z0=cloche.ZW+.0168
        for v in me.vertices:
            a_=math.atan2(v.co.y,v.co.x); w_=K.smooth(.44,.62,.5+.5*noise.noise(V((math.cos(a_)*3.1,math.sin(a_)*3.1,4.2)))+.10*noise.noise(V((math.cos(a_)*17,math.sin(a_)*17,1)))); v.co.z=min(v.co.z,z0+.0021-(.0019*w_))
ROOT=bpy.data.objects.new('盘内',None); COL.objects.link(ROOT); ROOT.matrix_world=M0; bpy.context.view_layer.update()

iron=K.mat('lid_iron',(.003,.0033,.0036),.85); wetm=K.mat('lid_wetfloor',(.0025,.003,.0035),.34)
def shell(rs,m,name,cuty=-.070,n=128):
    vs=[(r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n),z) for r,z in rs for i in range(n)]; fs=[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(len(rs)-1) for i in range(n)]; fs=[f for f in fs if min(vs[i][1] for i in f)>cuty]
    me=bpy.data.meshes.new(name); me.from_pydata(vs,[],fs); me.materials.append(m); o=bpy.data.objects.new(name,me); COL.objects.link(o); o.parent=ROOT; [setattr(q,'use_smooth',True) for q in me.polygons]; return o
shell([(.117,.0038),(.1175,.018)]+[(.1175*math.cos(a*math.pi/24),.018+.094*math.sin(a*math.pi/24)) for a in range(1,12)]+[(.001,.112)],iron,'盖内黑'); shell([(.1172-.0116*i,.0040) for i in range(10)]+[(.001,.0040)],wetm,'盘内黑')

def nodes(m): return m.node_tree.nodes,m.node_tree.links,m.node_tree.nodes['Principled BSDF']
wall=K.mat('LOOK_miniwall',(.2,.2,.19),.85); N_,L_,p_=nodes(wall); tc=N_.new('ShaderNodeTexCoord'); prev=None
for sc_,det,lo,hi,st_ in((28,9,(.10,.10,.092),(.27,.27,.25),(1,1,1)),(60,6,(.25,.22,.17),(1,1,1),(1,1,.10))):
    mp=N_.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=st_; z=N_.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=sc_; z.inputs['Detail'].default_value=det; rp=N_.new('ShaderNodeValToRGB'); e=rp.color_ramp.elements; e[0].position=.36; e[1].position=.60; e[0].color=(*lo,1); e[1].color=(*hi,1)
    L_.new(tc.outputs['Object'],mp.inputs[0]); L_.new(mp.outputs[0],z.inputs['Vector']); L_.new(z.outputs[0],rp.inputs[0]); o_=rp.outputs[0]
    if prev: mx=N_.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; L_.new(prev,mx.inputs[6]); L_.new(o_,mx.inputs[7]); o_=mx.outputs[2]
    prev=o_
L_.new(prev,p_.inputs['Base Color'])
steel=K.mat('LOOK_ministeel',(.085,.095,.095),.42,.8); rust=K.mat('LOOK_minirust',(.10,.045,.02),.8); hou=K.mat('LOOK_minihousing',(.12,.13,.12),.5)
WY=.052
def bx(n,c_,d_,m): return K.box(n,d_,m,loc=c_,parent=ROOT,bev=.0002)
bx('水泥墙',(0,WY+.002,.032),(.196,.004,.060),wall)
for x in(-.066,-.022,.030,.074): bx('模板缝',(x,WY-.0001,.032),(.0004,.0004,.060),iron)
DX=.016; bx('门框',(DX,WY-.0006,.0172),(.0215,.0014,.0275),rust); bx('门洞',(DX,WY-.0014,.0168),(.0180,.0006,.0255),iron); bx('钢板门',(DX+.0012,WY-.0022,.0168),(.0156,.0012,.0252),steel)
for z in(.009,.0245): bx('门铰',(DX+.0090,WY-.0032,z),(.0018,.0012,.0030),rust)
for z in(.0110,.0168,.0226): bx('门筋',(DX+.0012,WY-.0030,z),(.0150,.0006,.0012),steel)
for x,r_ in((-.036,.0011),(-.0325,.0007),(.052,.0010)):
    cu=bpy.data.curves.new('水管','CURVE'); cu.dimensions='3D'; cu.bevel_depth=r_; sp=cu.splines.new('POLY'); sp.points.add(1); sp.points[0].co=(x,WY-.0016,.004,1); sp.points[1].co=(x,WY-.0016,.062,1); cu.materials.append(rust); o=bpy.data.objects.new('水管',cu); COL.objects.link(o); o.parent=ROOT
def glow(n,col,e):
    m=K.mat(n,col,.4,emit=e); return m,m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
tm,te=glow('LOOK_deeptube',(.70,.97,.86),7); sm,se=glow('LOOK_doorslit',(.80,.97,.92),5)
bx('门缝光',(DX-.0077,WY-.0022,.0168),(.0011,.0005,.0246),sm)
for i in range(5):
    x=(i-2)*.0405; cu=bpy.data.curves.new('深处灯管','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.0008; cu.use_fill_caps=True; sp=cu.splines.new('POLY'); sp.points.add(1); sp.points[0].co=(x-.0193,.040,.0360,1); sp.points[1].co=(x+.0193,.040,.0360,1); cu.materials.append(tm); o=bpy.data.objects.new('深处灯管',cu); COL.objects.link(o); o.parent=ROOT; bx('灯架',(x,.0405,.0378),(.0400,.0022,.0011),hou)
def area(name,loc,aim,sx_,sy_,col=(.66,.93,.95)):
    l=bpy.data.lights.new(name,'AREA'); l.shape='RECTANGLE'; l.size=sx_; l.size_y=sy_; l.color=col; ob=bpy.data.objects.new(name,l); COL.objects.link(ob); ob.parent=ROOT; ob.location=loc; ob.rotation_mode='QUATERNION'; ob.rotation_quaternion=(V(aim)-V(loc)).to_track_quat('-Z','X'); ob.visible_camera=False; ob.visible_glossy=False; return l
spill=area('漏光',(0,-.085,.034),(0,-.34,.004),.19,.005); deep=area('深处光',(0,.0385,.0345),(0,.050,.004),.18,.002)

for o in g.children_recursive:
    if o.name.startswith('盖内水珠'): o.hide_render=True
snd=cloche.lift(g,126,212,10.2)
r=random.Random(12); sq=[(1,0),(126,0),(130,.45),(134,.12),(139,.72),(143,.38),(150,1.0)]+[(f,r.uniform(.94,1.03)) for f in range(158,246,8)]+[(248,1.0),(252,.55),(255,.80),(260,0)]
for f,v in sq:
    te.default_value=7*v; te.keyframe_insert('default_value',frame=f); w_=v*(1-K.smooth(238,254,f)); se.default_value=5*w_; se.keyframe_insert('default_value',frame=f)
    for l,e in((spill,.75),(deep,.030)): l.energy=e*(w_ if l is deep else v); l.keyframe_insert('energy',frame=f)
for d in(spill,deep,te.id_data,se.id_data):
    for fc in K.fcs(d):
        for q in fc.keyframe_points: q.interpolation='LINEAR'

dg=bpy.context.evaluated_depsgraph_get(); trees=[]
for n in('羊绒毯','鹅绒被'):
    e=O[n].evaluated_get(dg); m_=e.to_mesh(); mw=O[n].matrix_world; trees.append(BVHTree.FromPolygons([mw@v.co for v in m_.vertices],[tuple(q.vertices) for q in m_.polygons])); e.to_mesh_clear()
def surf(x,y):
    b=None
    for bt in trees:
        h_,n_,_,_=bt.ray_cast(V((x,y,1.2)),V((0,0,-1)))
        if h_ and (b is None or h_.z>b[0].z): b=(h_,n_ if n_.z>0 else -n_)
    return b
vs=[];fs=[]
for i in range(30000):
    ly=-.255-.72*R.random()**1.15; w_=V(W(R.gauss(0,.10)+.03*(-ly),ly)); h_=surf(w_.x,w_.y)
    if not h_ or (lambda q:(q.x/.215)**2+(q.y/.168)**2<1)(M0.inverted()@h_[0]): continue
    pt,n_=h_; ln=R.uniform(.0012,.0034)*(1.9 if R.random()<.06 else 1); d=(n_*R.uniform(.35,1.0)+V((R.gauss(0,.8),R.gauss(0,.8),0))).normalized(); c_=V((R.gauss(0,1),R.gauss(0,1),R.gauss(-.5,.7))); sd=d.cross(V((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1)))).normalized()*.000022; b=len(vs)
    for k_ in range(5): u=k_/4; q=pt+d*ln*u+c_*ln*.38*u*u; g=sd*(1-.7*u); vs+=[q-g,q+g]
    fs+=[(b+2*k_,b+2*k_+1,b+2*k_+3,b+2*k_+2) for k_ in range(4)]
fz=bpy.data.materials.new('LOOK_fuzz'); fz.use_nodes=True; nt=fz.node_tree; nt.nodes.clear(); ou=nt.nodes.new('ShaderNodeOutputMaterial'); mi=nt.nodes.new('ShaderNodeMixShader'); mi.inputs[0].default_value=.55
for i,(ty,c_) in enumerate((('ShaderNodeBsdfDiffuse',(.42,.38,.33,1)),('ShaderNodeBsdfTranslucent',(.55,.49,.41,1)))): q=nt.nodes.new(ty); q.inputs[0].default_value=c_; nt.links.new(q.outputs[0],mi.inputs[i+1])
nt.links.new(mi.outputs[0],ou.inputs[0]); me=bpy.data.meshes.new('绒毛'); me.from_pydata(vs,[],fs); me.materials.append(fz); COL.objects.link(bpy.data.objects.new('绒毛',me))
crm=[K.mat('crumb_gold',(.50,.27,.08),.6),K.mat('crumb_brown',(.20,.09,.03),.7),K.mat('crumb_pale',(.62,.50,.32),.75)]
bms=[bmesh.new() for _ in crm]
for i in range(110):
    ly=-.27-.62*R.random(); w_=V(W(abs(R.gauss(0,.13))-.03,ly)); h_=surf(w_.x,w_.y)
    if not h_: continue
    bm=bms[i%3]; s_=.0004+R.expovariate(1/.0006); s_=min(s_,.0032); g=bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1)['verts']; e_=Euler((R.uniform(0,6),R.uniform(0,6),R.uniform(0,6))).to_matrix(); sq_=V((1,R.uniform(.5,.9),R.uniform(.3,.7)))
    for v in g: c=v.co.copy(); c*=1+.55*noise.noise(c*1.7+V((i,0,0)))+.3*noise.noise(c*4+V((0,i,0))); v.co=h_[0]+h_[1]*s_*.35+e_@V((c.x*sq_.x,c.y*sq_.y,c.z*sq_.z))*s_
for bm,m in zip(bms,crm): me=bpy.data.meshes.new('碎屑'); bm.to_mesh(me); bm.free(); me.materials.append(m); COL.objects.link(bpy.data.objects.new('碎屑',me))

def drop(o,lx,ly,rz=0,tilt=(0,0),sc=1,sink=.0015):
    """render script"""
    bpy.context.view_layer.update(); P=[]
    for q in [o]+list(o.children_recursive):
        if q.type in('MESH','CURVE'): P+=[q.matrix_world@V(c_) for c_ in q.bound_box]
    c_=V([(min(p_[i] for p_ in P)+max(p_[i] for p_ in P))/2 for i in range(3)]); w_=V(W(lx,ly)); h_=surf(w_.x,w_.y)
    while not h_ or h_[1].z<.8: ly+=.02; w_=V(W(lx,ly)); h_=surf(w_.x,w_.y)
    g_=h_[0]
    M_=Matrix.Translation(g_)@Euler((tilt[0],tilt[1],rz)).to_matrix().to_4x4()@Matrix.Scale(sc,4)@Matrix.Translation(-c_); lo=min((M_@p_).z for p_ in P)
    o.matrix_world=Matrix.Translation((0,0,g_.z-lo-sink))@M_@o.matrix_world; return o
for x,y,rz,sh,sc_ in((.128,-.500,.5,'whole',1),(.205,-.385,2.4,'whole',.93),(.345,-.120,4.2,'whole',1),(.300,.185,1.2,'whole',.9)):
    c_=chip.build(show=sh,crumbs=0,seed=int(x*1000)); drop(c_,x,y,rz=rz,sc=sc_,tilt=(R.uniform(-.12,.12),R.uniform(-.12,.12)))
def nap(lx,ly,rz,sc_,ti=(0,0)):
    q=K.dup('用过的餐巾'); q.hide_render=False; m_=q.modifiers.new('细','SUBSURF'); m_.levels=1; m_.render_levels=2; return drop(q,lx,ly,rz=rz,sc=sc_,tilt=ti,sink=.004)
nap(-.375,.02,.7,1.1); nap(.375,.06,2.3,1.2,(.1,.05))
try:
    lem=K.prop('lemon'); drop(lem,-.300,.150,rz=1.1,tilt=(1.4,.2))
except Exception as e: print('ERR 柠檬',e)
sp_=K.dup('勺B'); K.show(sp_); drop(sp_,.262,-.300,rz=1.15)
for x,y,rz in((.062,-.330,.6),(.098,-.445,2.0)): th=K.dup('百里香枝'); drop(th,x,y,rz=rz,sink=.0005)

k=lambda s_,p_,a_,l:(s_,W(*p_),W(*a_),l,4)
t.cam([k(0,(.072,-.880,.092),(.0,0,.072),62),k(1.8,(.046,-.745,.094),(-.002,0,.064),62),k(3.4,(.020,-.615,.104),(-.001,-.05,.046),62),k(4.5,(.008,-.535,.106),(0,-.10,.030),62),
 k(5.6,(.003,-.465,.086),(0,-.12,.028),62),k(6.7,(0,-.385,.053),(0,-.06,.034),62),k(7.6,(0,-.312,.0385),(0,.02,.0365),62),k(8.4,(0,-.250,.037),(0,.045,.036),62),k(9,(0,-.210,.037),(0,.045,.036),62)],shake=.35)
c=t.camera; c.data.dof.aperture_ratio=1.33
FO=[(0,(.10,-.47,.0)),(.9,(.09,-.44,.0)),(2.5,(0,-.128,.05)),(4.2,(0,-.138,.03)),(5.2,(0,-.140,.010)),(7.2,(0,-.142,.03)),(8.4,(0,.045,.036)),(9,(0,.045,.036))]
for f in range(1,t.n+1):
    pp,q=t.path[f-1]; s_=(f-1)/30; i=max(j for j in range(len(FO)) if FO[j][0]<=s_); a,b=FO[i],FO[min(i+1,len(FO)-1)]; u=K.smooth(a[0],b[0],s_) if b[0]>a[0] else 0; fo=V(W(*a[1])).lerp(V(W(*b[1])),u)
    z=max(.03,(fo-pp).dot(q@V((0,0,-1)))); c.data.dof.focus_distance=z
    c.data.dof.aperture_fstop=max(4,min(9,.10*62**2/(50*z)))
    c.data.dof.keyframe_insert('focus_distance',frame=f); c.data.dof.keyframe_insert('aperture_fstop',frame=f)
vs_=t.sc.view_settings
for f,x in((1,.75),(120,.75),(170,.65),(225,.6),(259,.6),(261,-12),(270,-12)): vs_.exposure=x; vs_.keyframe_insert('exposure',frame=f)
for d in(c,c.data,t.sc):
    for fc in K.fcs(d):
        for q in fc.keyframe_points: q.interpolation='LINEAR'

t.dust(W(-.25,-.9,.01),W(.25,.3,.30),220,.00035,glow=.02); t.steam((.11,1.87,.79),n=6,strength=.55)
kl=bpy.data.lights.new('主光_床头暖','AREA'); kl.shape='DISK'; kl.size=.16; kl.color=(1,.60,.26); kl.energy=9; ko=bpy.data.objects.new('主光_床头暖',kl); COL.objects.link(ko); ko.location=W(-1.05,.75,.62); ko.rotation_mode='QUATERNION'; ko.rotation_quaternion=(V(W(0,-.1,.05))-ko.location).to_track_quat('-Z','Y'); ko.visible_camera=False

flag=K.mat('LOOK_flag',(0,0,0),1)
for y0,y1 in((-1.2,.93),):
    me=bpy.data.meshes.new('遮光板'); me.from_pydata([(-1.35,y0,.3),(-1.35,y1,.3),(-1.35,y1,2.3),(-1.35,y0,2.3)],[],[(0,1,2,3)]); me.materials.append(flag); o=bpy.data.objects.new('遮光板',me); COL.objects.link(o); o.visible_camera=o.visible_glossy=o.visible_diffuse=o.visible_transmission=False

sl=bpy.data.lights.new('太阳_床头','SPOT'); sl.energy=2600; sl.color=(1,.62,.32); sl.shadow_soft_size=.022; sl.spot_size=rad(46); sl.spot_blend=.35; so=bpy.data.objects.new('太阳_床头',sl); COL.objects.link(so); so.location=(-3.05,1.62,1.50); so.rotation_mode='QUATERNION'; so.rotation_quaternion=(V((.05,2.72,.98))-so.location).to_track_quat('-Z','Y'); so.visible_camera=so.visible_glossy=False
for a_,b_ in(((-2.35,1.55,1.31),(-2.35,2.35,1.31)),((-2.35,1.93,.8),(-2.35,1.93,1.8))):
    o=K.box('窗棂影',tuple(max(.022,abs(b_[i]-a_[i])) for i in range(3)),flag,loc=tuple((a_[i]+b_[i])/2 for i in range(3)),bev=0); o.visible_camera=o.visible_glossy=o.visible_diffuse=False
look.wear(1.0,skip=('crumb','lid_','LOOK','steam','dust','羊绒毯','埃及棉'))
look.haze(.010,box=((-3.2,-1.6,.5),(2.4,2.8,2.5)))
look.lowkey(key=('太阳','太阳_床头','漏光','深处光','台灯右','主光'),fill=.1)
K.T.narr('他从头讲给她们听。',36,108)
t.subs(4.4)
K.T.finish(t.camera)
