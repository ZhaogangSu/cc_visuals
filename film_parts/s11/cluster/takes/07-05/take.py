"""render script"""
import sys,os; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,'..','..','lib')); from kit07 import *; import text3d as T, oranges07, look as LK, chenitems07 as C, phones07
N=600; s=begin(N); oranges07.put_oranges(); link=s.collection.objects.link
T_OFF=18.4; T_POCK=18.75
OFF=15.6
STOVE=.8205; NOTE=Vector((2.742,.462,.8225)); GL=Vector((2.955,.505,.8214)); PH=Vector((2.690,.352,.8290)); BAG=D.objects['那袋橘子']; BAG0=Vector((*BAG.location.xy,.8222)); BAG.location=BAG0+Vector((-.212,.066,0))
T_LAND=5.4; T_SWAP=14.05
R=random.Random(75)
def grid(name,nx,ny,f,m,uv=True,smooth_=True):
    """render script"""
    V=[f(i/nx,j/ny) for j in range(ny+1) for i in range(nx+1)]; Q=[(a,a+1,a+nx+2,a+nx+1) for j in range(ny) for a in range(j*(nx+1),j*(nx+1)+nx)]
    o=meshobj(name,V,Q,m,smooth_); L=o.data.uv_layers.new(name='UVMap')
    for l in o.data.loops: i=l.vertex_index; L.data[l.index].uv=((i%(nx+1))/nx,(i//(nx+1))/ny)
    return o
def skey(o,name,f):
    """render script"""
    if not o.data.shape_keys: o.shape_key_add(name='Basis')
    k=o.shape_key_add(name=name); k.slider_min=-10; k.slider_max=10
    for v,p in zip(o.data.vertices,k.data): p.co=v.co+Vector(f(v.co))
    k.value=0; return k
def bake(o,path_,f,t0,t1,idx=-1):
    """render script"""
    a,b=round(F(t0)),round(F(t1)); key(o,path_,[((q-1)/FPS,f((q-1)/FPS)) for q in range(a,b+1)],idx,'LINEAR')
ease=lambda t,a,b: smooth((t-a)/(b-a))

bulb=D.objects['灯_裸灯泡'].data; I=D.materials['裸灯泡'].node_tree.nodes['Principled BSDF'].inputs; es,ec=I['Emission Strength'],I['Emission Color']
bulb.color=BULB_COLOR; e0=es.default_value; c0=(*BULB_COLOR,1)
stair=D.objects['灯_周二楼梯暖光']; stair.location=(3.0,5.05,2.02); stair.rotation_euler=(radians(-28),0,0); stair.data.size=.45; shaft=lamp('楼梯上头照下来','SPOT',(3.02,6.75,3.30),210,(1,.80,.55),.09,spot=34); shaft.rotation_euler=(Vector((2.98,3.35,0))-shaft.location).to_track_quat('-Z','Y').to_euler(); stair.data.color=(1,.82,.58); stair.visible_camera=False
top=D.objects['灯_楼梯上头'].data
fill=lamp('补_墙上回光','AREA',(2.20,-.25,1.55),.08,(1,.70,.45),.4,(radians(38),0,0)); fill.visible_camera=False; fill.visible_glossy=False
def die(l,e,lag=0.): key(l,'energy',[(0,e),(OFF+lag,e),(OFF+lag+.034,e*.10),(OFF+lag+.1,e*.03),(OFF+lag+.27,0.)],interp='LINEAR')
die(bulb,150); die(fill.data,.08)

bo=D.objects['灯_裸灯泡']; far=[o for o in D.objects if o.type=='MESH' and not o.name.startswith(('方砖','地','楼梯踏板','裸灯泡','工作服')) and (lambda q:sum(v.y for v in q)/8>2.6 and (sum(v.z for v in q)/8<1.75 or o.name.startswith('刷白水管')))([o.matrix_world@Vector(c) for c in o.bound_box])]
dim=bo.copy(); dim.data=bulb.copy(); dim.name='灯泡_照远处'; dim.data.animation_data_clear(); link(dim); key(dim.data,'energy',[(0,30.),(4.9,30.),(6.3,13.),(OFF,13.),(OFF+.034,1.3),(OFF+.27,0.)],interp='LINEAR')
for l,st in ((bo,'EXCLUDE'),(dim,'INCLUDE')):
    c_=D.collections.new('远处_'+st); s.collection.children.link(c_); l.light_linking.receiver_collection=c_
    for o in far: c_.objects.link(o)
    for q in c_.collection_objects: q.light_linking.link_state=st

rim=lamp('灶沿掠光','AREA',(1.72,.16,.955),.9,(1,.62,.30),.10); rim.rotation_euler=(Vector((2.75,.22,.822))-rim.location).to_track_quat('-Z','Y').to_euler(); rim.data.spread=radians(50); rim.visible_camera=False; die(rim.data,.9)
key(es,'default_value',[(0,e0),(OFF,e0),(OFF+.034,e0*.06),(OFF+.13,e0*.02),(OFF+.27,0.)],interp='LINEAR'); ec.default_value=c0; key(ec,'default_value',[(0,c0),(OFF,c0),(OFF+.034,(1,.24,.03,1)),(OFF+.13,(1,.10,.01,1))],interp='LINEAR')
key(stair.data,'energy',[(0,38.),(4.9,38.),(6.3,10.),(OFF-.1,10.),(OFF+.25,0.)]); key(shaft.data,'energy',[(0,210.),(4.9,210.),(6.3,45.),(OFF-.1,45.),(OFF+.25,0.)]); key(top,'energy',[(0,60.),(4.9,60.),(6.3,14.),(OFF-.1,14.),(OFF+.25,0.)])
w=s.world.node_tree.nodes['Background'].inputs['Strength']; w0=w.default_value*.10; w.default_value=w0; key(w,'default_value',[(0,w0),(OFF,w0),(OFF+.2,0.)])
piv=D.objects['灯泡_摆轴']; bake(piv,'rotation_euler',lambda t:radians(1.3)*sin(t*2*pi/BULB_PERIOD)*exp(-t/9)+radians(.25)*sin(t*2*pi/(BULB_PERIOD*1.04)+1),0,16,0); bake(piv,'rotation_euler',lambda t:radians(.7)*sin(t*2*pi/BULB_PERIOD+1.1)*exp(-t/11),0,16,1)
hinge=D.objects['地下室门_门轴']; bake(hinge,'rotation_euler',lambda t:radians(-118+1.2*sin(t*.9)*exp(-t/6)+118*(.82*ease(t,12.6,15.9)/ease(15.52,12.6,15.9)+.18*smooth((t-15.0)/.56)) if t<15.56 else 0),0,15.7,2)
for n in ('水池下的湿地','水池下的湿地.001','水池下的湿地.002'): D.objects[n].hide_render=False

C.footprints(shine=80.)
for n in ('湿印反光','湿印反光_梯'): e_=D.objects[n].data.energy; key(D.objects[n].data,'energy',[(0,e_),(5.6,e_),(6.6,0.)])

bpy.context.view_layer.update()
for o in list(D.objects):
    if o.type=='MESH' and not o.name.startswith(('南墙','墙芯','灶','烟管','封死')) and not (o.parent and o.parent.name in ('那袋橘子',)) and o.name not in ('杯底焦散',):
        q=sum((o.matrix_world@Vector(c) for c in o.bound_box),Vector())/8
        if 1.9<q.x<3.6 and -.05<q.y<.85 and .795<q.z<1.25: o.hide_render=True
with D.libraries.load(os.path.join(HERE,'..','..','sets','props_07-05.blend')) as (a_,b_): b_.collections=['07-05_道具']
pc=b_.collections[0]; s.collection.children.link(pc); ob=lambda n: D.objects['P5_'+n]
for o in list(D.objects):
    if o.name.startswith(('灶面','灶盖','灶圈缝','老锅印','brass_pot_01')): o.hide_render=True
    if o.name.startswith(('南墙','墙芯_南','灶背沿','烟管','封死的烟道')): o.visible_camera=False
skin=ob('灶面')
from mathutils.bvhtree import BVHTree
from mathutils import Quaternion,Matrix
bvh=BVHTree.FromPolygons([v.co for v in skin.data.vertices],[q.vertices[:] for q in skin.data.polygons])
def seat(x,y): p=bvh.ray_cast(Vector((x,y,1)),Vector((0,0,-1)))[0]; return p.z if p else STOVE
def put(names,x,y,rz=0,sc=1.,dz=0.,rx=0,ry=0):
    for n in names: o=ob(n); o.location=(x,y,seat(x,y)+dz); o.rotation_euler=(rx,ry,rz); o.scale=(sc,)*3
put(['metal_jug'],2.11,.60,.7,.92); put(['oil_tin','oil_tin_handle'],3.235,.60,.45); put(['can_rusted'],3.125,.665,3.75,.80); put(['small_oil_can_01'],3.30,.40,2.5,.85); put(['brass_pan_01'],2.335,.235,.75,1.); put(['wooden_spoon'],2.36,.27,-.9,1.,.048,.10,.12)
put(['pot_enamel_01_base','pot_enamel_01_lid'],3.38,.20,.35); ob('flathead_screwdriver').hide_render=True; put(['wooden_cutting_board'],2.10,.30,1.3,.8); put(['yellow_onion'],2.16,.40,1,.9,.03)
crm=[mat('渣_焦',(.012,.009,.007),.7),mat('渣_锈',(.10,.040,.016),.9),mat('渣_灰',(.16,.145,.12),1.)]; cm=[]
for i in range(9):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1)
    for v in bm.verts: v.co*=1+.9*noise.noise(v.co*1.5+Vector((i*9,3,0))); v.co.z*=.55
    me=D.meshes.new('渣'); bm.to_mesh(me); bm.free(); me.materials.append(crm[(0,0,1,0,2,1,0,1,2)[i]]); cm.append(me)
for i in range(520):
    if i%3: c_=R.choice(((2.42,.49),(2.78,.49),(2.78,.20),(3.14,.49),(2.42,.20))); a=R.random()*6.3; q=R.choice((.105,.12,.065))+R.gauss(0,.012); x,y=c_[0]+q*cos(a),c_[1]+q*sin(a)
    else: x,y=R.uniform(2.05,3.4),R.uniform(.05,.72)
    if not (1.98<x<3.42 and .04<y<.715) or (Vector((x,y))-GL.xy).length<.046: continue
    o=D.objects.new('渣',R.choice(cm)); link(o); rr=min(.0030,R.lognormvariate(-7.15,.55)); o.location=(x,y,seat(x,y)+rr*.25); o.scale=(rr,rr*R.uniform(.5,1.2),rr); o.rotation_euler=(R.random(),R.random(),R.random()*6)
wd=mat('火柴梗',(.42,.27,.13),.8); bk=mat('火柴头',(.010,.008,.007),.95)
for x,y,a in ((2.545,.345,2.0),(3.05,.40,1.1),(2.865,.60,.2),(2.90,.36,2.6)):
    z=seat(x,y)+.0024; q=box('火柴',(.040,.0021,.0021),(x,y,z),wd,(0,R.uniform(-.03,.03),a),.0003); box('火柴头',(.007,.0025,.0025),(.021,0,-.0002),bk,(0,.12,.1),.0008,q)

iron=lamp('铁面掠光','AREA',(2.86,1.15,1.01),2.4,(1,.66,.34),.12); iron.rotation_euler=(Vector((2.72,.42,.82))-iron.location).to_track_quat('-Z','Y').to_euler(); iron.visible_camera=False; iron.visible_transmission=False
c_=D.collections.new('只照铁面'); s.collection.children.link(c_); iron.light_linking.receiver_collection=c_
for o in D.objects:
    if o.name.startswith(('P5_灶面','火柴','渣')) and not o.hide_render: c_.objects.link(o)
key(iron.data,'energy',[(0,2.4),(8.2,2.4),(10.4,.35),(OFF,.35),(OFF+.034,.03),(OFF+.27,0.)],interp='LINEAR')
def rag(u,v):
    x=(u-.5)*.20; y=(v-.5)*.15; f_=.012*abs(noise.noise(Vector((x*16+3,y*9,1))))+.010*max(0,noise.noise(Vector((x*30,y*22,5))))+.012*exp(-((x+.3*y)/.018)**2); return (x+.016*noise.noise(Vector((y*20,x*8,2))),y+.014*noise.noise(Vector((x*20,y*8,7))),f_+.0015)
rg=grid('抹布',90,70,rag,mat('脏抹布',(.17,.145,.115),.95,bump=.8,bscale=900)); rg.location=(2.42,.60,seat(2.42,.60)); rg.rotation_euler=(0,0,.5); so=rg.modifiers.new('厚','SOLIDIFY'); so.thickness=.0014

mover=empty('放下'); BAG.parent=mover
key(BAG,'location',[(0,BAG.location.copy()),(16.4,BAG0)],interp='CONSTANT')
for n in D.objects['红塑料袋'].data.materials[0].node_tree.nodes:
    if n.type=='BSDF_GLOSSY': n.inputs['Color'].default_value=(.45,.45,.45,1)
note=None
def hang(t):
    u=min(1,max(0,(t-T_LAND+.34)/.34)); q=1-(1-u)**1.55; return Vector((.05*(1-u)**1.4,.30*(1-q)**1.15,.40*(1-u**1.5)))
bake(mover,'location',hang,5.,T_LAND+.034)
bake(BAG,'rotation_euler',lambda t:radians(9)*(1-ease(t,T_LAND-.35,T_LAND)) if t<T_LAND else radians(2.2)*exp(-(t-T_LAND)*7)*sin((t-T_LAND)*24),5.,6.6,0)
bake(BAG,'rotation_euler',lambda t:radians(-5)*(1-ease(t,T_LAND-.35,T_LAND))+(radians(1.1)*exp(-(t-T_LAND)*6)*sin((t-T_LAND)*19) if t>T_LAND else 0),5.,6.6,1)
def slump(t):
    if t<T_LAND: return -.9
    q=t-T_LAND; return 1-1.9*exp(-q*13)+.42*exp(-q*6.5)*sin(q*27)+.45*(1-exp(-max(0,q-.8)/2.2))
bagm=next((o for o in BAG.children if o.name.startswith('红塑料袋')),None); soft=[o for o in BAG.children if o.name.startswith(('红塑料袋','结'))]
def f(co):
    h=smooth((co.z-.075)/.12); r=Vector((co.x,co.y,0)); d=r.normalized() if r.length>1e-5 else Vector(); n=noise.noise(co*34)
    return d*(.0045*h*(1-h)*4+.0030*n*h)+Vector((0,-.0035*h,-.0125*h+.0035*n*h))
for o in soft:
    kb=o.data.shape_keys.key_blocks if o.data.shape_keys else {}
    if '塌' in kb:
        top_=kb['塌'].slider_max; bake(kb['塌'],'value',lambda t:min(top_,max(0,slump(t))*min(1,top_/1.45)),5.,10.)
        if '提' in kb: bake(kb['提'],'value',lambda t:max(0,-slump(t)),5.,10.)
    else: q=skey(o,'塌',f); bake(q,'value',lambda t:.3*slump(t),5.,10.)

trem=lambda t: (radians(26)*exp(-(t-T_LAND)*2.7)*sin((t-T_LAND)*31) if t>T_LAND else 0)+(radians(8)*exp(-(t-9.4)*2.4)*sin((t-9.4)*24) if t>9.4 else 0)
for n,g in (('干叶',1.),('干叶.001',.55)):
    if n not in D.objects: continue
    leaf=D.objects[n]; q0=leaf.rotation_euler.copy() if leaf.rotation_mode!='QUATERNION' else leaf.rotation_quaternion.to_euler(); leaf.rotation_mode='XYZ'; leaf.rotation_euler=q0
    bake(leaf,'rotation_euler',lambda t:q0.y+g*trem(t),5.,12.,1); bake(leaf,'rotation_euler',lambda t:q0.x+.6*g*trem(t+.02),5.,12.,0)

roll=empty('滚出来的橘子'); one=oranges07.one_orange((0,0,0),(0,0,.6),name='单只橘子'); one.parent=roll; bpy.context.view_layer.update()
om=[one] if one.type=='MESH' else [o for o in one.children_recursive if o.type=='MESH']; wb=[o.matrix_world@v.co for o in om for v in o.data.vertices]; mid=Vector((0,0,0))
Q1=Vector((0,0,1)).rotation_difference(Vector((.30,-.62,.72)).normalized())
A0,A1=Vector((2.425,.622)),Vector((2.598,.462)); LEN=(A1-A0).length; AX=Vector((-(A1-A0).y,(A1-A0).x,0)).normalized(); RB=min((Q1@(v-mid)).z for v in wb); TR=1.15
def gone(t): u=min(1,max(0,(t-T_LAND-.02)/TR)); d=LEN*(1-(1-u)**2.2); q=t-T_LAND-.02-TR; return d+(-.0035*sin(min(1,q/.55)*pi)*exp(-q*2.2) if q>0 else 0)
def orot(t): return (Quaternion(AX,-(LEN-gone(t))/abs(RB))@Q1)
def opos(t): p=A0.lerp(A1,gone(t)/LEN); return Vector((p.x,p.y,seat(p.x,p.y)-RB+.0002))
roll.rotation_mode='QUATERNION'; bake(roll,'location',opos,5.3,7.6); bake(roll,'rotation_quaternion',orot,5.3,7.6)
for q in om: vis(q,T_LAND,16.4,kids=False)

sh_=ob('can_rusted').copy(); sh_.name='袋子的影子'; link(sh_); sh_.scale=(1.75,1.75,1.45); sh_.visible_camera=sh_.visible_glossy=sh_.visible_diffuse=sh_.visible_transmission=False; bake(sh_,'location',lambda t:Vector((2.515,.700,.823)).lerp(Vector((2.345,.665,.823)),ease(t,7.6,9.2)),5.,10.); vis(sh_,T_LAND,16.4)

note=C.note(NOTE,radians(-5),parent=mover); C.flutter([(T_LAND,1.),(9.4,.25)],end=12,lift=False)
bake(note.data.shape_keys.key_blocks['兜风'],'value',lambda t:1-.35*ease(t,T_LAND-.35,T_LAND) if t<T_LAND else .65*exp(-(t-T_LAND)*6.5)*max(0,cos((t-T_LAND)*9.))+.05*exp(-(t-T_LAND)*2)*(1+sin((t-T_LAND)*14)),5.,8.7)
vis(note,T_LAND-.34)

G=C.glass(GL,kick=.0030); kl=D.objects['酒后暖光']; kl.data.size=.06; kl.data.size_y=.024; kl.location=GL+Vector((.01,.058,.020))

C.sip(cut=T_SWAP,off=OFF)
can=ob('can_rusted').copy(); can.name='前景锈罐'; link(can); can.location=(2.962,.112,seat(2.962,.112)); can.rotation_euler=(0,0,3.6); can.scale=(1.25,)*3
c_=D.collections.new('不照前景罐'); s.collection.children.link(c_); c_.objects.link(can); c_.collection_objects[0].light_linking.link_state='EXCLUDE'
for l in (rim,fill): l.light_linking.receiver_collection=c_

for n in ('老铜龙头',):
    m_=D.objects[n].modifiers.new('细','SUBSURF'); m_.render_levels=m_.levels=2; D.objects[n].data.shade_smooth()
drop=D.objects['水滴']; dm=mat('最后一滴',(.75,.82,.88),.10,coat=1,trans=.6); drop.data.materials.clear(); drop.data.materials.append(dm); drop.driver_remove('location'); dz=.9165; T_FALL=16.30
key(drop,'scale',[(0,(.55,.55,.5)),(15.9,(1.,1.,.9)),(16.2,(1.25,1.25,1.25)),(T_FALL,(1.15,1.15,1.6))]); bake(drop,'location',lambda t:dz-.0030*ease(t,15.9,T_FALL)-(4.9*(t-T_FALL)**2 if t>T_FALL else 0),15.6,17,2); vis(drop,14.,16.60)
lc=D.collections.new('只照水滴'); s.collection.children.link(lc); lc.objects.link(drop); lt=D.collections.new('照龙头嘴'); s.collection.children.link(lt); lt.objects.link(D.objects['老铜龙头'])
for n,loc,e,co in (('水滴光',(4.40,3.30,.945),.22,lc),('水滴光2',(4.64,2.98,.935),.10,lc),('龙头光',(4.42,3.34,.90),.03,lt)):
    l=lamp(n,'AREA',loc,0,(.80,.90,1),.07); l.rotation_euler=(Vector((4.508,3.12,.912))-Vector(loc)).to_track_quat('-Z','Y').to_euler(); l.light_linking.receiver_collection=co; l.visible_camera=False; key(l.data,'energy',[(0,0.),(16.01,0.),(16.12,e),(16.55,e),(16.70,0.)],interp='LINEAR'); vis(l,15.95,16.9)

P=phones07.phone('chen',loc=PH,rot=(0,0,radians(7)),origin='center',light=0,on=16.97,slide=(17.72,18.25),off=T_OFF)
lit=[(0,0.),(16.97,0.),(17.05,.55),(17.22,1.),(T_OFF-.08,1.),(T_OFF,0.)]
pl=lamp('屏光','AREA',(0,.010,.006),0,(.66,.80,1),.06); pl.parent=P; pl.rotation_euler=(pi,0,0); pl.data.shape='RECTANGLE'; pl.data.size=.06; pl.data.size_y=.11; pl.visible_camera=False; pl.visible_glossy=False; key(pl.data,'energy',[(t,a*.42) for t,a in lit],interp='LINEAR'); vis(pl,16.95,T_OFF+.05)
pb=lamp('屏光_照橘子','AREA',(PH.x+.003,PH.y+.045,PH.z+.024),0,(.66,.80,1),.085); pb.rotation_euler=(Vector((2.59,.56,.90))-pb.location).to_track_quat('-Z','Y').to_euler(); pb.visible_camera=False; pb.visible_glossy=False; key(pb.data,'energy',[(t,a*.30) for t,a in lit],interp='LINEAR'); vis(pb,16.95,T_OFF+.05)

pr=lamp('屏光_机身边','AREA',(PH.x+.10,PH.y-.17,PH.z+.050),0,(.60,.76,1),.10); pr.rotation_euler=(PH+Vector((.02,-.06,0))-pr.location).to_track_quat('-Z','Y').to_euler(); pr.visible_camera=False; c_=D.collections.new('只照手机'); s.collection.children.link(c_); pr.light_linking.receiver_collection=c_
for o in P.children_recursive:
    if o.type=='MESH': c_.objects.link(o)
key(pr.data,'energy',[(t,a*.020) for t,a in lit],interp='LINEAR'); vis(pr,16.95,T_OFF+.05)

m_=D.materials.new('手机屏_指印'); nt=m_.node_tree; nt.nodes.clear()
def nn(ty,**a):
    n=nt.nodes.new('ShaderNode'+ty)
    for k,v in a.items(): n.inputs[k].default_value=v
    return n
def mt(op,a,b=0.):
    n=nt.nodes.new('ShaderNodeMath'); n.operation=op
    for k,q in enumerate((a,b)):
        if hasattr(q,'is_output'): nt.links.new(q,n.inputs[k])
        else: n.inputs[k].default_value=q
    return n.outputs[0]
tc=nn('TexCoord'); sx=nn('SeparateXYZ'); nt.links.new(tc.outputs['Object'],sx.inputs[0]); X_,Y_=sx.outputs[0],sx.outputs[1]
nz=nn('TexNoise',Scale=70.,Detail=4.); nt.links.new(tc.outputs['Object'],nz.inputs['Vector']); nf=nn('TexNoise',Scale=260.,Detail=2.); nt.links.new(tc.outputs['Object'],nf.inputs['Vector']); tot=0.
for x_,y_,a_,rx_,ry_ in ((.013,.020,.5,.0075,.0105),(-.016,-.012,-.35,.007,.0095),(.020,-.036,.8,.0075,.010),(-.006,.043,.2,.0065,.009),(.004,-.030,-.7,.007,.012)):
    dx,dy=mt('SUBTRACT',X_,x_),mt('SUBTRACT',Y_,y_); u=mt('ADD',mt('MULTIPLY',dx,cos(a_)),mt('MULTIPLY',dy,sin(a_))); v=mt('SUBTRACT',mt('MULTIPLY',dy,cos(a_)),mt('MULTIPLY',dx,sin(a_)))
    r=mt('SQRT',mt('ADD',mt('POWER',mt('DIVIDE',u,rx_),2.),mt('POWER',mt('DIVIDE',v,ry_),2.))); r=mt('ADD',r,mt('MULTIPLY',mt('SUBTRACT',nz.outputs[0],.5),.35)); rid=mt('ADD',.55,mt('MULTIPLY',.45,mt('SINE',mt('MULTIPLY',r,72.)))); tot=mt('ADD',tot,mt('MULTIPLY',mt('MAXIMUM',mt('MINIMUM',mt('MULTIPLY',mt('SUBTRACT',1.,r),3.),1.),0.),rid))
smear=mt('MAXIMUM',mt('MULTIPLY',mt('SUBTRACT',nz.outputs[0],.50),1.6),0.); foul=mt('MINIMUM',mt('ADD',mt('MULTIPLY',tot,.8),mt('MULTIPLY',smear,mt('ADD',.6,nf.outputs[0]))),1.)
bd=mt('SUBTRACT',mt('ADD',mt('MULTIPLY',X_,.80),mt('MULTIPLY',Y_,.60)),.020); band=mt('EXPONENT',mt('MULTIPLY',mt('POWER',mt('DIVIDE',bd,.011),2.),-1.))
tr=nn('BsdfTransparent'); cb=nn('CombineColor'); q=mt('SUBTRACT',1.,mt('MULTIPLY',foul,.42))
for k in range(3): nt.links.new(q,cb.inputs[k])
nt.links.new(cb.outputs[0],tr.inputs[0]); em=nn('Emission',Color=(.55,.70,1.,1)); vv=nn('Value'); vv.name='反光亮'; ad=nn('AddShader'); ou=nn('OutputMaterial')
nt.links.new(mt('MULTIPLY',mt('ADD',mt('MULTIPLY',foul,.020),mt('MULTIPLY',band,mt('ADD',.022,mt('MULTIPLY',foul,.05)))),vv.outputs[0]),em.inputs['Strength']); nt.links.new(tr.outputs[0],ad.inputs[0]); nt.links.new(em.outputs[0],ad.inputs[1]); nt.links.new(ad.outputs[0],ou.inputs[0]); key(vv.outputs[0],'default_value',lit,interp='LINEAR')
fp=grid('屏上指印',1,1,lambda u,v:((u-.5)*.0646,(v-.5)*.1148,0),m_,smooth_=False); fp.parent=P; fp.visible_shadow=False; fp.visible_diffuse=False
bpy.context.view_layer.update(); sc_=next(o for o in P.children_recursive if o.get('件')=='屏'); zz=[P.matrix_world.inverted()@(o.matrix_world@v.co) for o in P.children_recursive if o.type=='MESH' and o!=fp for v in o.data.vertices]; sb=[P.matrix_world.inverted()@(sc_.matrix_world@v.co) for v in sc_.data.vertices]; fp.location=(sum(v.x for v in sb)/len(sb),(min(v.y for v in sb)+max(v.y for v in sb))/2,max(v.z for v in zz if abs(v.x)<.025 and abs(v.y)<.045)+.0002)
for o in P.children_recursive:
    if o.type=='MESH' and not o.hide_render: vis(o,16.2)
for o in D.objects:
    if o.name.startswith(('西装','外套_水池')): o.hide_render=True

CX0,CY0,CW,CH=2.385,.045,.256,.344
def coat(u,v):
    x,y=u*CW,v*CH; e=min(x,y,CW-x,CH-y); q=noise.noise
    f_=.0065+.006*max(0,q(Vector((x*9+.4*y*9,y*4,2.)))+.15)+.010*max(0,1-abs(q(Vector((x*7-y*3,y*5+x*2,7.))))*7)*smooth((.20-x)/.10)+.006*max(0,1-abs(x+.35*y-.265)/.012)*smooth((y-.23)/.05)
    px,py=x-.150,y-.146; c_,s_=cos(radians(4)),sin(radians(4)); a,b=px*c_+py*s_,-px*s_+py*c_; dd=math.hypot(max(0,abs(a)-.030),max(0,abs(b)-.068))
    f_+=.0085*smooth(1-dd/.013)
    f_+=.0022*q(Vector((x*55,y*30,4.)))*smooth(dd/.02)
    return (CX0+x+.004*q(Vector((y*11,1.,0)))*u,CY0+y+.004*q(Vector((x*9,4.,0)))*v,max(.0006,f_*min(1,(e/.010))**.5))
m_=D.materials.new('工作服_屏光帆布'); nt=m_.node_tree; b_=bsdf(m_); tc=nt.nodes.new('ShaderNodeTexCoord')
def tx(f,data=False):
    n=nt.nodes.new('ShaderNodeTexImage'); n.image=D.images.load(os.path.join(HERE,f),check_existing=True); n.extension='EXTEND'; nt.links.new(tc.outputs['UV'],n.inputs[0])
    if data: n.image.colorspace_settings.name='Non-Color'
    return n.outputs[0]
bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Distance'].default_value=.0026; bp.inputs['Strength'].default_value=.8; nt.links.new(tx('coat_hgt.png',True),bp.inputs['Height']); nt.links.new(bp.outputs[0],b_['Normal']); nt.links.new(tx('coat_col.jpg'),b_['Base Color']); b_['Roughness'].default_value=.92; b_['Specular IOR Level'].default_value=.2

sx=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['UV'],sx.inputs[0])
def mt(op,a,b=0.,c=None):
    n=nt.nodes.new('ShaderNodeMath'); n.operation=op
    for k,q in enumerate((a,b,c)):
        if q is None: continue
        if hasattr(q,'is_output'): nt.links.new(q,n.inputs[k])
        else: n.inputs[k].default_value=q
    return n.outputs[0]
mx=mt('MULTIPLY_ADD',sx.outputs[0],CW,-.150); my=mt('MULTIPLY_ADD',sx.outputs[1],CH,-.150); ca_,sa_=cos(radians(4)),sin(radians(4)); la=mt('ADD',mt('MULTIPLY',mx,ca_),mt('MULTIPLY',my,sa_)); lb=mt('SUBTRACT',mt('MULTIPLY',my,ca_),mt('MULTIPLY',mx,sa_))
r2=mt('SQRT',mt('ADD',mt('POWER',mt('MAXIMUM',mt('SUBTRACT',mt('ABSOLUTE',la),.024),0.),2.),mt('POWER',mt('MAXIMUM',mt('SUBTRACT',mt('ABSOLUTE',lb),.050),0.),2.)))
glow=mt('ADD',mt('EXPONENT',mt('MULTIPLY',mt('POWER',mt('DIVIDE',r2,.0085),2.),-1.)),mt('MULTIPLY',mt('EXPONENT',mt('DIVIDE',r2,-.026)),.16)); vn=nt.nodes.new('ShaderNodeValue'); vn.name=vn.label='口袋亮'
nt.links.new(mt('MULTIPLY',mt('MULTIPLY',glow,tx('coat_lit.jpg',True)),vn.outputs[0]),b_['Emission Strength']); b_['Emission Color'].default_value=(.36,.60,1,1)
pk=[(0,0.),(T_POCK,0.),(T_POCK+.10,.25),(T_POCK+.40,1.),(T_POCK+.55,1.),(T_POCK+.70,.35),(T_POCK+.85,0.)]; vn.outputs[0].default_value=0; key(vn.outputs[0],'default_value',[(t,a*.34) for t,a in pk],interp='LINEAR')
wear_=grid('工作服',230,300,coat,m_); wear_.location.z=.8225; vis(wear_,16.4)
for n in ('brass_pan_01','wooden_spoon'): vis(ob(n),0,16.4)
for o in D.objects:
    if o.name.startswith('火柴') and o.parent is None and CX0-.02<o.location.x<CX0+CW+.02 and o.location.y<CY0+CH+.02: vis(o,0,16.4)
ps=lamp('屏光_照衣服','AREA',(2.652,.30,.900),0,(.66,.80,1),.05); ps.rotation_euler=(Vector((2.53,.24,.83))-ps.location).to_track_quat('-Z','Y').to_euler(); ps.visible_camera=False; c_=D.collections.new('只照工作服'); s.collection.children.link(c_); c_.objects.link(wear_); ps.light_linking.receiver_collection=c_; key(ps.data,'energy',[(t,a*.016) for t,a in lit],interp='LINEAR'); vis(ps,16.95,T_OFF+.05)

CA=[(0,(3.05,3.08,0.95)),(0.8,(3.055,2.99,0.88)),(1.6,(3.06,2.86,0.68)),(2.3,(3.06,2.6,0.47)),(2.95,(3.035,2.2,0.41)),(3.5,(3.005,1.76,0.5)),(4.05,(2.955,1.27,0.75)),(4.6,(2.885,0.74,1.075)),(5.1,(2.82,0.32,1.25)),(5.6,(2.775,0.02,1.325)),(6.2,(2.75,-0.1,1.318)),(6.9,(2.743,-0.102,1.288)),(7.6,(2.728,-0.108,1.248)),(8.5,(2.668,-0.14,1.125)),(9.5,(2.645,-0.155,1.03)),(10.4,(2.688,-0.165,0.98)),(11.3,(2.755,-0.155,0.958)),(12.3,(2.785,-0.115,0.948)),(13.0,(2.803,-0.085,0.944)),(13.55,(2.848,-0.062,0.942)),(14.05,(2.958,-0.052,0.94)),(14.35,(3.045,-0.02,0.934)),(14.7,(3.125,0.03,0.924)),(15.1,(3.139,0.044,0.912)),(15.6,(3.146,0.052,0.9)),(16.0,(3.149,0.055,0.896))]
LA=[(0,(3.0,4.96,0.46)),(0.8,(3.0,4.88,0.38)),(1.6,(3.0,4.72,0.27)),(2.3,(3.0,4.3,0.14)),(2.95,(2.975,3.68,0.07)),(3.5,(2.95,3.02,0.04)),(4.05,(2.915,2.33,0.05)),(4.6,(2.86,1.68,0.17)),(5.1,(2.79,1.08,0.47)),(5.6,(2.725,0.66,0.78)),(6.2,(2.72,0.47,0.828)),(6.9,(2.715,0.468,0.828)),(7.6,(2.698,0.482,0.838)),(8.5,(2.585,0.565,0.885)),(9.5,(2.515,0.59,0.912)),(10.4,(2.645,0.56,0.902)),(11.3,(2.79,0.52,0.888)),(12.3,(2.945,0.505,0.874)),(13.0,(2.962,0.505,0.863)),(13.55,(2.96,0.505,0.861)),(14.05,(2.964,0.503,0.861)),(14.35,(2.968,0.5,0.861)),(14.7,(2.966,0.5,0.866)),(15.1,(2.955,0.5,0.893)),(15.6,(2.925,0.5,0.953)),(16.0,(2.922,0.5,0.96))]
LE=[(0,46),(2.3,41),(4.05,38),(5.1,42),(5.6,47),(6.2,58),(6.9,61),(7.6,62),(8.5,57),(9.5,55),(10.4,52),(11.3,52),(12.3,62),(13.0,69),(13.55,73),(14.05,74),(14.35,72),(14.7,66),(15.1,49),(15.6,30),(16.0,29)]
FO=[(0,(3.0,4.95,.55)),(1.33,(3.0,4.88,.40)),(1.86,(3.0,4.6,.19)),(2.4,(3.0,3.95,0)),(2.95,(2.95,3.32,0)),(3.5,(2.97,2.66,0)),(4.05,(2.9,2.05,0)),(4.6,(2.85,1.44,0)),(5.1,(2.66,.60,.86)),(5.7,(2.72,.48,.83)),(7.6,(2.71,.47,.83)),(8.7,(2.59,.49,.93)),(10.,(2.585,.49,.94)),(11.0,(2.74,.485,.86)),(12.0,(2.955,.470,.860)),(13.95,(2.955,.468,.860)),(14.15,(2.972,.462,.860)),(16,(2.972,.462,.860))]
DP=[(0,.12),(5.5,.12),(7.7,.09),(9,.10),(11,.12),(12.3,.08),(14.75,.07),(15.6,.12),(16.9,.08),(20,.08)]
B1,B2=15.95,16.90
def seg(t,A,B,C): return path(A,t) if t<B1 else (path(B,t) if t<B2 else path(C,t))
rng=[(q-1)/FPS for q in range(-1,N+5)]
mk=lambda A,B,C:[(t,seg(t,A,B,C)) for t in rng]
pos=mk(CA,[(15.95,(4.335,2.800,.945)),(16.9,(4.372,2.872,.930))],[(16.9,(2.692,-.150,1.235)),(18.2,(2.686,-.105,1.195)),(20,(2.678,-.055,1.150))])
look=mk(LA,[(15.95,(4.502,3.12,.914)),(16.9,(4.506,3.12,.902))],[(16.9,(2.672,.343,.846)),(T_OFF,(2.6745,.326,.844)),(18.85,(2.618,.262,.838)),(20,(2.592,.246,.836))])
lens=mk(LE,[(15.95,58.),(16.9,62.)],[(16.9,62.),(20,67.)])
foc=mk(FO,[(15.95,(4.508,3.12,.912)),(16.9,(4.508,3.12,.912))],[(16.9,(2.69,.37,.838)),(T_OFF,(2.69,.37,.838)),(18.75,(2.54,.22,.838)),(20,(2.54,.22,.838))])
fst=[(t,min(8.,max(4.,path(DP,t)*l*l/(50*max(.1,(f-p).length)) if not B1<=t<B2 else 6.))) for (t,p),(_,f),(_,l) in zip(pos,foc,lens)]
camera(N,pos,look,lens,fst,foc,hand=.55,seed=5,sway=(.006,.35),bumps=[(T_LAND,.10)])

for d_ in (s.camera,s.camera.data):
    for fc in fcurves(d_):
        for a in (479,507):
            v=fc.evaluate(a+1); u=fc.evaluate(a); n=fc.keyframe_points.insert(a+.5,v); n.interpolation='LINEAR'; n=fc.keyframe_points.insert(a,u); n.interpolation='CONSTANT'
LK.wear(.6,skip=('老铸铁','送货单','蜜橘','红塑料','干橘叶','手机','最后一滴','雪渣','抹布','裸灯泡'))
LK.haze(.0055,box=((-.05,-.6,.0),(4.75,4.19,2.14)),color=(1,.97,.93))
T.narr('昨天，星期二晚上，翁老板的外甥来取这笔钱。',round(F(1.1)),round(F(5.1)))
T.narr('他不会喝酒，出于礼貌，抿了一小口。',round(F(12.0)),round(F(15.2)))
T.finish(s.camera)
