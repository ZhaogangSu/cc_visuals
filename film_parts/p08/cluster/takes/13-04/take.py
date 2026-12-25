"""render script"""
import bpy,sys,os,math,random
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.abspath(os.path.join(HERE,'..','..')); sys.path[:0]=[os.path.join(ROOT,'lib'),os.path.join(ROOT,'lib','props')]
import s12kit as K,text3d as T,look,bp_noodles as BN,changle_door as DR,debts as B
from props import redmi as PH
from mathutils import Vector
D=bpy.data; N=600; CUT=24; CUT2=404; S=K.start(N,.25); O=D.objects; pi=math.pi; FL=.49
HIT=[(27,1.1),(33,.6),(58,.9),(63,.7),(84,1.0),(104,1.2),(110,.6),(134,.8),(150,1.1),(156,.6),(192,.9),(226,1.2),(232,.7),(268,1.1),(274,.6),(300,1.2),(306,.8),(334,.9),(366,1.2),(372,.7),(392,1.0),(424,.8),(470,.6),(476,.5),(520,.5),(566,.4)]
g=BN.dress()
for o in O:
    if o.name.startswith(('网_水杯','网_水','纸巾_','碎玻璃_')): o.hide_render=o.hide_viewport=True
O['round_spectacles'].hide_render=O['round_spectacles'].hide_viewport=True
for o in [o for o in O if o.name.startswith('网_药片')]: o.location+=Vector((-.185,.625,0))

DR.fit_1304(HIT); DR.bend([(1,1.),(N,1.)])

ph=PH.place(O['手机'],nits=120)
def nest(e,q,rim=.055):
    import bmesh
    M=e.matrix_world.inverted()@q.matrix_world; I=M.inverted(); hw,hh=[x*.001 for x in e['半']]
    d=lambda p: math.hypot(max(0,abs(p.x)-hw+.009),max(0,abs(p.y)-hh+.009))-.009
    near=lambda v,r:(lambda p:abs(p.z)<.09 and d(p)<r)(M@v.co)
    bm=bmesh.new(); bm.from_mesh(q.data)
    for r in(.075,.03): bmesh.ops.subdivide_edges(bm,edges=[x for x in bm.edges if all(near(v,r) for v in x.verts)],cuts=1,use_grid_fill=True)
    so=next((m for m in q.modifiers if m.type=='SOLIDIFY'),None); up=(I.to_3x3()@Vector((0,0,1)))
    bm.normal_update(); s=1 if sum(v.normal.dot(up) for v in bm.verts if near(v,0))>0 else -1; th=max(0,so.thickness*(1+s*so.offset)/2) if so else 0
    for v in bm.verts:
        p=M@v.co; r=d(p)
        if abs(p.z)>.09 or r>rim: continue
        t=min(1,max(0,r/rim)); t=t*t*(3-2*t); puff=.0045*math.exp(-((r-.014)/.010)**2)
        p.z=(-th-.0004)*(1-t)+p.z*t+puff; v.co=I@p
    bm.to_mesh(q.data); bm.free(); q.data.update(); print('窝：面子厚',round(th,4))
nest(ph,O['被子'])
PH.show(ph,[(1,'dial',316),(482,'miss',316),(504,'off'),(521,'dial',317),(564,'miss',317)],end=N)
C0,nn=PH.point(ph,.5,.46); C1=PH.point(ph,.5,.455)[0]; off=lambda d,x=0,y=0,z=0: tuple(C0+nn*d+Vector((x,y,z)))

Q=Vector((40,-60,5)); W,H=.80,.44; ST=Q+Vector(((.700-.5)*W,0,(.5-.560)*H))
HERO=(2.12,1.30)
cam=K.camera(N,[
 (1,tuple(Q+Vector((.06,-.92,.05))),tuple(Q+Vector((.02,0,.0))),60),
 (10,tuple(Q+Vector((.09,-.62,.02))),tuple(Q+Vector((.07,0,.0))),60),
 (19,tuple(ST+Vector((0,-.13,0))),tuple(ST),60),
 (CUT,tuple(ST+Vector((0,-.024,0))),tuple(ST),60),
 (CUT+1,(2.22,2.66,1.50),(1.985,.1,1.45),62),
 (68,(2.19,2.54,1.48),(2.00,.1,1.47),62),
 (104,(2.17,2.36,1.44),(2.03,.25,1.40),62),
 (138,(2.16,2.14,1.34),(2.09,1.02,.78),61),
 (166,(2.16,1.99,1.20),(*HERO,.50),60),
 (214,(2.17,1.93,1.10),(HERO[0]+.005,HERO[1]+.005,.495),60),
 (238,(2.36,1.80,1.13),(2.98,1.42,.80),62),
 (264,(2.55,1.78,1.27),(3.35,1.98,1.075),60),
 (322,(2.72,1.82,1.17),(3.455,2.035,1.105),67),
 (354,(2.99,2.17,1.195),(3.312,2.325,1.004),72),
 (394,(2.995,2.24,1.185),(3.312,2.332,1.004),74),
 (CUT2,(3.01,2.262,1.183),(3.312,2.334,1.004),74),
 (CUT2+1,(4.43,6.445,1.485),(1.70,6.46,1.15),60),
 (444,(4.08,6.435,1.475),(1.62,6.46,1.13),60),
 (482,(3.30,6.22,1.43),(1.52,6.46,1.11),60),
 (510,(2.60,6.04,1.385),tuple(C0),60),
 (540,tuple(C0+Vector((.50,-.30,.20))),tuple(C0+Vector((-.035,.02,.005))),60),
 (574,off(.25,.09,-.05),tuple(C1),70),
 (N,off(.165),tuple(C1),75)],shake=.2,fstop=5.6,seed=4)
for idb in(cam,cam.data):
    for c in K.curves(idb):
        for q in(CUT,CUT2):
            v=c.evaluate(q+1); c.keyframe_points.insert(q+.5,v).interpolation='CONSTANT'
            for k in c.keyframe_points:
                if q-.1<k.co.x<q+.6: k.interpolation='CONSTANT'
        c.update()
m=D.materials.new('洇湿的表格'); m.use_nodes=True; t=m.node_tree; A=t.nodes.new; L=t.links.new; b=t.nodes['Principled BSDF']
ti=A('ShaderNodeTexImage'); ti.image=D.images.load(os.path.join(HERE,'changle_addr.jpg'),check_existing=True); ti.interpolation='Cubic'
tc=A('ShaderNodeTexCoord'); nz=A('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=9; nz.inputs['Detail'].default_value=9; nz.inputs['Roughness'].default_value=.68; L(tc.outputs['Object'],nz.inputs['Vector'])
fb=A('ShaderNodeTexNoise'); fb.inputs['Scale'].default_value=260; fb.inputs['Detail'].default_value=6; fb.inputs['Distortion'].default_value=2.4; L(tc.outputs['Object'],fb.inputs['Vector'])
def mix(f,a,b_,mode='MIX'):
    n=A('ShaderNodeMix'); n.data_type='RGBA'; n.blend_type=mode
    for i,v in((0,f),(6,a),(7,b_)):
        if hasattr(v,'links'): L(v,n.inputs[i])
        else: n.inputs[i].default_value=v if i==0 else (*v,1)
    return n.outputs[2]
gm=A('ShaderNodeGamma'); gm.inputs[1].default_value=1.6; L(ti.outputs[0],gm.inputs[0])
c=mix(1.,gm.outputs[0],mix(nz.outputs[0],(.80,.62,.40),(.58,.40,.21)),'MULTIPLY'); c=mix(.35,c,fb.outputs[0],'MULTIPLY')
dk=A('ShaderNodeValue'); hs=A('ShaderNodeHueSaturation'); L(dk.outputs[0],hs.inputs['Value']); L(c,hs.inputs['Color']); L(hs.outputs[0],b.inputs['Base Color'])
b.inputs['Roughness'].default_value=.42; sp=b.inputs['Specular IOR Level']
for f,v in((1,1.),(17,1.),(CUT,0.)): dk.outputs[0].default_value=v; dk.outputs[0].keyframe_insert('default_value',frame=f); sp.default_value=.4*v; sp.keyframe_insert('default_value',frame=f)
bp=A('ShaderNodeBump'); bp.inputs['Strength'].default_value=.5; bp.inputs['Distance'].default_value=.004; L(fb.outputs[0],bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal'])
nx,nz_=40,22; V=[(((i/nx)-.5)*W*1.0,.006*math.sin(i*.32+j*.15)*(abs(j/nz_-.5)*2),((j/nz_)-.5)*H) for j in range(nz_+1) for i in range(nx+1)]
sh=K.mesh('表格上的长乐',V,[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(nz_) for i in range(nx)],m,True); sh.location=Q
u=sh.data.uv_layers.new(name='UV')
for q in sh.data.loops: w=sh.data.vertices[q.vertex_index].co; u.data[q.index].uv=(w.x/W+.5,w.z/H+.5)
K.vis(sh,[(1,True),(CUT+1,False)])
def lamp(n,kind,at,to,e,col=(.86,.93,1.),**k):
    l=D.lights.new(n,kind); l.energy=e; l.color=col; o=O.new(n,l); S.collection.objects.link(o); o.location=at; o.rotation_euler=(Vector(to)-Vector(at)).to_track_quat('-Z','Y').to_euler(); [setattr(l,a,v) for a,v in k.items()]; return o
lamp('纸上的灯','AREA',Q+Vector((-.7,-.45,.75)),Q,9,(1.,.80,.55),size=.18)

so=lamp('门外的光','SPOT',(2.30,-3.1,4.75),(2.2,.6,1.2),6500,(.86,.93,1.),spot_size=math.radians(50),shadow_soft_size=.05)
gl=lamp('门玻璃透进来的光','AREA',(2.35,.24,1.95),(3.35,2.05,1.05),10,(.82,.91,1.),shape='RECTANGLE',size=.9,size_y=.5); gl.visible_camera=False
cl=lamp('窗帘缝里的光','AREA',(2.42,8.02,1.95),(1.55,6.45,1.0),28,(.74,.87,1.),shape='RECTANGLE',size=.10,size_y=1.1); cl.visible_camera=False
wl=lamp('茶几侧后的窗光','AREA',(3.95,.95,1.75),(3.3,2.2,1.),0,(.90,.95,1.),shape='RECTANGLE',size=.35,size_y=.9); wl.visible_camera=False
K.key(wl.data,'energy',[(1,0),(200,0),(256,30),(CUT2,30),(CUT2+1,0)],'LINEAR')
sp_=lamp('屏光漫出来','POINT',C0+nn*.11,C0,0,(.30,.78,.85),shadow_soft_size=.045); sp_.visible_camera=sp_.visible_glossy=False
K.key(sp_.data,'energy',[(1,0),(CUT2,0),(CUT2+1,.16),(504,.16),(507,0),(521,0),(524,.16),(574,.16),(N,.05)],'LINEAR')
dl=lamp('门侧的窗光','AREA',(3.70,1.05,2.15),(1.95,.1,1.25),0,(.84,.92,1.),shape='RECTANGLE',size=.5,size_y=.9); dl.visible_camera=False; K.key(dl.data,'energy',[(1,0),(27,0),(48,22),(150,22),(215,6),(240,0)],'LINEAR')
hg=lamp('汞柱上的一线','AREA',(2.95,1.36,1.24),(3.472,2.045,1.12),0,(.90,.96,1.),shape='RECTANGLE',size=.03,size_y=.40); hg.visible_camera=False; K.key(hg.data,'energy',[(1,0),(225,0),(262,1.4),(334,1.4),(352,.3),(CUT2,0)],'LINEAR')

T.speak('他','在老家的人看来，',start=38,dur=58,light=False); T.speak('他','他是那个卷走160万美元，\n丢下老婆孩子跑掉的人。',start=102,dur=138,light=False)

B.litter(15,(1.25,.42,2.95,1.75),FL,HIT,seed=5,avoid=[(*HERO,.17),(1.42,.56,.36)])
FA=[B.slip(2,1.81,.13,(1.81,.72),pi+.12,40,FL,hits=HIT),
    B.flutter(0,(1.95,.125,1.745),HERO,pi+.10,60,106,land=142,hits=HIT,floor=FL),
    B.flutter(4,(2.409,.13,1.80),(2.62,.95),pi-.5,86,112,land=150,via='窗',hits=HIT,floor=FL),
    B.slip(7,2.42,.13,(2.40,.86),pi-.3,134,FL,hits=HIT),
    B.flutter(5,(1.95,.125,1.00),(1.80,1.02),pi+.35,132,158,land=178,hits=HIT,floor=FL),
    B.slip(3,1.75,.13,(1.92,.98),pi-.15,190,FL,hits=HIT)]
print('落地',[(e['k'],e['落地'],e['停住']) for e in FA])

def rattle(t,hz,tau): return sum(a*math.exp(-(t-f)/tau)*math.sin((t-f)/30*2*pi*hz) for f,a in HIT if t>=f)
BN.pressure(g['bp'],[(236,176),(262,158),(330,112),(400,70)],HIT); BN.deflate(g['bp'],232,392); BN.ripple(g['bowl'],HIT,236,436,gain=1.3)
for nm,am in(('血压计',.0006),('袖带',.0015),('竹筷_1',.0008),('竹筷_2',.0010)):
    o=O[nm]; p=o.location.copy()
    for f in range(236,430): o.location=p+Vector((.5*am*rattle(f,10,7),.4*am*rattle(f,8,8),am*abs(rattle(f,11,6)))); o.keyframe_insert('location',frame=f)
def sk(o,name,ks):
    kk=o.data.shape_keys; k=kk.key_blocks[name]
    for f,v in ks: k.value=v; k.keyframe_insert('value',frame=f)
sk(O['坐褥'],'坐过',[(1,1.),(N,.72)])
o=O['里屋门']; o.rotation_euler[2]=-math.radians(72)
for i,o in enumerate([o for o in O if o.name.startswith('花窗帘') and o.type=='MESH' and o.data.shape_keys]):
    a,c_=K.noise(N,100+i,.5),K.noise(N,200+i,1.1); sk(o,'风1',[(f,.45+.14*float(a[f-1])) for f in range(400,N+1,4)]); sk(o,'风2',[(f,.2*float(c_[f-1])) for f in range(400,N+1,4)])

def detail(mat,img,size,k=.55,rough=.25):
    m=D.materials.get(mat); t=m.node_tree; A=t.nodes.new; L=t.links.new; b=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
    tc=A('ShaderNodeTexCoord'); mp=A('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1/size,)*3; L(tc.outputs['Object'],mp.inputs[0]); ti=A('ShaderNodeTexImage'); ti.image=D.images.load(os.path.join(HERE,img),check_existing=True); ti.image.colorspace_settings.name='Non-Color'; ti.projection='BOX'; ti.projection_blend=.2; L(mp.outputs[0],ti.inputs[0])
    P=b.inputs['Base Color']; x=A('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='OVERLAY'; x.inputs[0].default_value=k; L(P.links[0].from_socket,x.inputs[6]); L(ti.outputs[0],x.inputs[7]); L(x.outputs[2],P)
    R=b.inputs['Roughness']; a=A('ShaderNodeMath'); a.operation='MULTIPLY_ADD'; L(ti.outputs[0],a.inputs[0]); a.inputs[1].default_value=rough; q=A('ShaderNodeMath'); q.operation='SUBTRACT'; q.inputs[1].default_value=rough/2
    if R.is_linked: L(R.links[0].from_socket,q.inputs[0])
    else: q.inputs[0].default_value=R.default_value
    L(q.outputs[0],a.inputs[2]); L(a.outputs[0],R)
detail('堂屋地砖','detail_floor.jpg',.27,.6); [detail(n,'detail_wood.jpg',.24) for n in('side_table_01','chinese_sofa','chinese_stool')]; detail(O['被子'].data.materials[0].name,'detail_cloth.jpg',.16,.6)
print('顶门凳',[tuple(round(x,2) for x in O['顶门凳'].matrix_world@Vector(c)) for c in(O['顶门凳'].bound_box[0],O['顶门凳'].bound_box[6])])
K.steam('蛋上最后一点热气',(3.315,2.345,1.004),h=.15,r=.030,density=5,speed=.05,frames=N,seed=7,amount=[(1,0),(300,0),(330,1),(410,1),(430,0)])

bg=S.world.node_tree.nodes.get('Background') or next(n for n in S.world.node_tree.nodes if n.type=='BACKGROUND')
if not bg.inputs[1].is_linked: bg.inputs[1].default_value*=.75
for f in(1,):
    for l_ in('堂屋_窗','里屋_窗光'): O[l_].data.color=(.80,.90,1.)
O['里屋_窗光'].data.energy=12
look.lowkey(key=['纸上的灯','门外的光','CLD_','堂屋_窗','里屋_窗光','屏光','门玻璃','窗帘缝','茶几侧后','门侧','汞柱上'],fill=.12)
for l_ in [o for o in O if o.type=='LIGHT' and o.name.startswith('CLD_缝光')]:
    e=l_.data.energy; K.key(l_.data,'energy',[(1,0),(26,0),(28,e*1.5),(34,e*.8),(40,e)],'LINEAR')
K.key(so.data,'energy',[(1,0),(26,0),(29,2600),(33,1500),(70,5200),(230,6000)],'LINEAR'); K.key(O['堂屋_窗'].data,'energy',[(1,0),(26,0),(60,14),(240,20)],'LINEAR')
K.key(gl.data,'energy',[(1,0),(26,0),(29,8),(200,10),(256,70)],'LINEAR')
look.wear(1.0,skip=('表格','债纸')); look.haze(.012,box=((.02,.13,FL),(4.58,8.18,3.14)))
HP=lambda f:FA[1].children[0]
look.camera(cam,focus=[(1,tuple(Q)),(CUT,tuple(ST)),(CUT+1,(1.95,.12,1.45)),(108,(1.95,.2,1.40)),(140,(*HERO,.5)),(222,(*HERO,.5)),(236,(3.12,1.55,.93)),(256,(3.472,2.045,1.15)),(330,(3.472,2.045,1.11)),(350,(3.310,2.330,1.006)),(CUT2,(3.310,2.330,1.006)),(CUT2+1,(4.1,6.30,1.40)),(420,(4.1,6.30,1.40)),(446,tuple(C0)),(N,tuple(C0))],frames=(1,N),fstop=8)
T.finish(cam)
