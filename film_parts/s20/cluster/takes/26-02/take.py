"""render script"""
import sys,os; ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..')); sys.path.insert(0,os.path.join(ROOT,'cluster/lib')); import text3d as T, s26 as H, look
import bpy,math,random
from mathutils import Vector,noise,Matrix,Euler
FAST=os.environ.get('PV_FAST')=='1'
FR=540; sc=H.setup(FR); D=bpy.data; R=random.Random(2602); V=Vector
for o in list(D.objects):
    if o.type=='CAMERA': D.objects.remove(o)
def show(*n):
    for x in n: D.objects[x].hide_render=D.objects[x].hide_viewport=False
def N(f,s,k): return noise.noise(V((f*s,k*5.3,.7)))
def jolt(f):
    return 0 if f<216 else (min(1,(f-216)/3))*math.exp(-(f-219)/22 if f>219 else 0)

H.hide('站位','红布盒_主','毯子','豆浆粉袋','餐巾',col=False); H.hide('耳机')
if '坐着的红布盒' in D.objects: D.objects['坐着的红布盒'].hide_render=D.objects['坐着的红布盒'].hide_viewport=True
show('叠好的毯子0','叠好的毯子1','叠好的毯子2','小枕头','窗霜_0','窗霜_1','窗霜_2')
D.objects['豆浆面'].hide_render=D.objects['沫'].hide_render=True
for o in D.objects:
    if o.type=='MESH' and o.name.startswith(('座_','屏','桌板','臂','毯子')) and (o.matrix_world.translation.x<1.0 or o.matrix_world.translation.y>.6 or (o.name.startswith('座_') and o.name[2:4] in('30','36','37'))): o.hide_render=o.hide_viewport=True
CUP=V((2.215,-1.086,.7243)); H.hide('杯圈','行李舱','豆浆粉袋','撕开的','撕下来','撒出来','豆浆漩涡','杯','热气','搅拌棒',col=False)
def bring(name,file=None):
    with D.libraries.load(os.path.join(ROOT,'cluster/props',(file or name)+'.blend'),link=False) as (a,b): b.collections=[c for c in a.collections if c==name]
    c=D.collections[name]; sc.collection.children.link(c); return c
soy=bring('soymilk_tray'); D.objects['cup_shadow_check'].hide_render=True; ct=D.objects['soymilk_tray_ctrl']; ct.location=(2.36,-1.165,.7243); ct.rotation_euler=(0,0,-math.pi/2)
D.objects['soy_cup_runs'].hide_render=True
def putw(n,x,y,rz=0): o=D.objects[n]; o.location=(-(y+1.165),x-2.36,o.location.z); o.rotation_euler.z+=rz
putw('soy_cup_root',CUP.x,CUP.y); putw('soy_sachet_root',2.445,-1.165,-.25); putw('soy_torn_strip_root',2.385,-1.075,.5); putw('soy_napkin_root',2.305,-1.236,.15)
bpy.context.view_layer.update()
import bmesh
for n in ('soy_powder_grains','soy_powder_spill'):
    o=D.objects[n]; bm=bmesh.new(); bm.from_mesh(o.data); W=o.matrix_world
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not(2.152<(W@v.co).x<2.568 and -1.302<(W@v.co).y<-1.026)],context='VERTS'); bm.to_mesh(o.data); bm.free()
for f in range(1,FR+1,2):
    j=jolt(f)
    for k,v in (('tremble',1.1+.4*N(f,.05,4)+7*j),('slosh_x',1.6*j*math.sin(f*.55)+.9*H.ease((f-355)/70)*(1-H.ease((f-450)/90))),('slosh_y',1.2*j*math.sin(f*.47+1)),('steam_drift',.25*N(f,.012,8)+.5*H.ease((f-420)/70)),('swirl',4.0)): ct[k]=float(v); ct.keyframe_insert(f'["{k}"]',frame=f)
ct['steam']=.17
sn=D.materials['soy_steam_LOOK'].node_tree.nodes
for n,i,v in (('Map Range.005',1,.10),('Map Range.005',2,.62),('Math.085',1,.0),('Math.082',1,1.0),('Math.041',0,33.),('Map Range.003',4,17.),('Map Range.006',1,-.10)):
    if n in sn: sn[n].inputs[i].default_value=v
sc.cycles.transparent_max_bounces=max(16,sc.cycles.transparent_max_bounces)

bun=bring('red_bundle_belted','red_bundle'); bun.hide_render=False; BR=D.objects['red_bundle_belted_root']; BR.location=(2.372,-.868,.628); BR.rotation_euler=(math.radians(1.0),math.radians(-1.4),math.radians(-35))
bpy.context.view_layer.update()
for o in [BR,*BR.children_recursive]:
    if o: o.hide_render=o.hide_viewport=False
bpy.context.view_layer.update(); BUCK=BR.matrix_world@V((0,-.108,.098)); KNOT=BR.matrix_world@V((0,0,.215))
for n in D.materials['soy_cup_print_LOOK'].node_tree.nodes:
    if n.type=='BSDF_PRINCIPLED':
        nt=D.materials['soy_cup_print_LOOK'].node_tree; i=n.inputs['Base Color']; mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; mx.inputs[7].default_value=(.50,.42,.33,1)
        if i.is_linked: nt.links.new(i.links[0].from_socket,mx.inputs[6]); nt.links.new(mx.outputs[2],i)
CR=(1,.46,.95,1)
for k in ('red_cotton','red_fibre','red_thread'):
    m=D.materials.get(k); n=m and next((x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'),None)
    if not n: continue
    nt=m.node_tree; i=n.inputs['Base Color']; mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; mx.inputs[6].default_value=i.default_value[:]; mx.inputs[7].default_value=CR
    if i.is_linked: nt.links.new(i.links[0].from_socket,mx.inputs[6])
    nt.links.new(mx.outputs[2],i)
for k in ('buckle_metal','buckle_plate'):
    m=D.materials.get(k); n=m and next((x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'),None)
    if not n: continue
    nt=m.node_tree; g=nt.nodes.new('ShaderNodeNewGeometry'); mr=nt.nodes.new('ShaderNodeMapRange'); nt.links.new(g.outputs['Pointiness'],mr.inputs[0])
    for i,v in enumerate((.53,.60,.60,.32)): mr.inputs[i+1].default_value=v
    i=n.inputs['Roughness']; mu=nt.nodes.new('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[0].default_value=i.default_value
    if i.is_linked: nt.links.new(i.links[0].from_socket,mu.inputs[0])
    nt.links.new(mr.outputs[0],mu.inputs[1]); nt.links.new(mu.outputs[0],i)

H.hide('云海',col=False); sun=D.objects['日_高空']; sun.hide_render=True
w=D.worlds['高空天'].node_tree.nodes['Background']
for l in list(w.inputs[0].links): D.worlds['高空天'].node_tree.links.remove(l)
w.inputs[0].default_value=(.10,.16,.30,1); w.inputs[1].default_value=.010
bank=lambda f: H.ease((f-338)/135)
gm=D.materials.new('远处的灯LOOK'); gm.use_nodes=True; nt=gm.node_tree; nt.nodes.clear(); at=nt.nodes.new('ShaderNodeAttribute'); at.attribute_name='光'; em=nt.nodes.new('ShaderNodeEmission'); ou=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(at.outputs['Color'],em.inputs[0]); nt.links.new(em.outputs[0],ou.inputs[0]); gm.cycles.emission_sampling='NONE'
CITY=D.objects.new('窗外大地',None); sc.collection.objects.link(CITY); CITY.location=(2.8,-1.0,1.0)
def lamps(n,P):
    vs=[];fs=[];cs=[]
    for q,r,c in P:
        r,c=r*4.5,tuple(x/5.5 for x in c); k=len(vs); vs+=[(q[0]+r*a,q[1]+r*b,q[2]+r*c_) for a,b,c_ in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))]; fs+=[(k+i,k+j,k+l) for i,j,l in((0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5))]; cs+=[(*c,1)]*6
    me=D.meshes.new(n); me.from_pydata(vs,[],fs); A=me.color_attributes.new('光','FLOAT_COLOR','POINT'); A.data.foreach_set('color',[x for c in cs for x in c]); me.materials.append(gm); o=D.objects.new(n,me); sc.collection.objects.link(o); o.parent=CITY; o.visible_shadow=False; o.visible_diffuse=False; return o
SO,WH,CO,GR,RE=(1,.42,.10),(1,.80,.55),(.70,.86,1),(.45,1,.72),(1,.10,.05); Z=-260; P=[]
def col(c,k): return tuple(x*k for x in c)
for i in range(7):
    x,y=R.uniform(800,1750),R.uniform(-420,900); k=R.uniform(5,11)
    for j in range(R.randint(1,2)): P.append(((x+R.uniform(-9,9),y+j*30,Z+3),1.0,col(GR if i%3 else WH,k)))
    P.append(((x-9,y+3,Z),1.1,col(GR if i%3 else WH,k*.18)))
lamps('渔火',P); P=[]
coast=lambda y: 1420+170*noise.noise(V((y*.0016,3.1,0)))+60*noise.noise(V((y*.006,9.1,0)))+max(0,y+120)*2.6
y=-2600
while y<60:
    P.append(((coast(y)+R.uniform(-3,3),y,Z+2),.95,col(SO,R.uniform(2.5,5)))); y+=R.uniform(26,70)
roads=[]
for i in range(9):
    y0=R.uniform(-2300,-160); a=R.gauss(0,.5); x=coast(y0); yy=y0; n=R.randint(10,28)
    for j in range(n): a+=R.gauss(0,.05); x+=42*math.cos(a); yy+=42*math.sin(a); P.append(((x+R.uniform(-2,2),yy+R.uniform(-2,2),Z+2),.9,col(SO if i%5 else WH,R.uniform(1.6,4.2))))
for i in range(150):
    cy,cx,sg=R.choice(((-250,2100,230),(-250,2100,230),(-700,1900,260),(-420,1750,200),(-1300,2300,420),(-1000,2100,300),(-500,2500,500)))
    x,yy=R.gauss(cx,sg),R.gauss(cy,sg*1.4)
    if x<coast(yy)+15 or yy>-90 or abs(yy+430-.18*(x-1500)-60*math.sin(x*.004))<34: continue
    c=R.choices((SO,WH,CO,GR,RE),(66,20,10,2,2))[0]; P.append(((x,yy,Z+R.uniform(1,10)),R.uniform(.55,1.15),col(c,min(9,R.lognormvariate(.5,.75)))))
lamps('岸上的灯',P)

g2=gm.copy(); g2.name='玻璃里的影LOOK'; [setattr(n.inputs[1],'default_value',.13) for n in g2.node_tree.nodes if n.type=='EMISSION']; g2.cycles.emission_sampling='NONE'
for k in ('渔火','岸上的灯'):
    o=D.objects[k].copy(); o.name=k+'_玻璃影'; sc.collection.objects.link(o); o.location=(0,30,42); o.material_slots[0].link='OBJECT'; o.material_slots[0].material=g2

def sheet(n,vs,fs,cs):
    me=D.meshes.new(n); me.from_pydata(vs,[],fs); A=me.color_attributes.new('光','FLOAT_COLOR','POINT'); A.data.foreach_set('color',[x for c in cs for x in (*c,1)]); me.materials.append(gm); o=D.objects.new(n,me); sc.collection.objects.link(o); o.parent=CITY; o.visible_shadow=o.visible_diffuse=False; return o
sheet('黑的海',[(20,-9000,Z-5),(9100,-9000,Z-5),(9100,9000,Z-5),(20,9000,Z-5)],[(0,1,2,3)],[(.0003,.0005,.0009)]*4)
ys=[-9000+600*i for i in range(31)]; vs=[];cs=[]
for h,k in((-5,1),(150,.8),(420,.38),(900,.12),(1700,0)):
    for y in ys: g=math.exp(-((y+1500)/2600)**2); vs.append((9000,y,Z+h)); cs.append(tuple(k*(a+g*b)+c for a,b,c in((.004,.030,.0010),(.006,.013,.0016),(.011,.004,.0030))))
sheet('天边的光',vs,[(r*31+i,r*31+i+1,r*31+i+32,r*31+i+31) for r in range(4) for i in range(30)],cs)
for f in range(1,FR+1,2):
    b=bank(f); CITY.rotation_euler=(0,-math.radians(1.0+18.5*b+.25*N(f,.02,31)),math.radians(-20+32*H.ease((f-290)/190))); CITY.location.y=-1.0+.55*(f-400); CITY.keyframe_insert('rotation_euler',frame=f); CITY.keyframe_insert('location',frame=f)

wo=D.objects['窗外_机体']; tip=max((wo.matrix_world@v.co for v in wo.data.vertices),key=lambda q:q.x); H.light('翼尖红','POINT',tip+V((.3,0,.1)),energy=14,size=.05,color=(1,.06,.03)); stb=H.light('频闪','POINT',tip+V((-.6,.6,.7)),energy=0,size=.05,color=(.85,.93,1))
for f0 in range(12,FR,46):
    for f,v in((f0-1,0),(f0,900),(f0+1,900),(f0+3,0),(f0+6,0),(f0+7,500),(f0+9,0)): stb.data.energy=v; stb.data.keyframe_insert('energy',frame=f)

def emis(m,v): [setattr(n.inputs['Strength'],'default_value',v) for n in D.materials[m].node_tree.nodes if n.type=='EMISSION']
emis('顶灯',.0006); emis('壁灯',.0025)
for o in D.objects:
    if o.type=='LIGHT' and o.name.split('.')[0] in('过道光','窗侧光'): o.data.energy*=.00004
def spot(n,loc,to,e,deg,blend,size,c): l=H.light(n,'SPOT',loc,to,energy=e,size=size,color=c); l.data.spot_size=math.radians(deg); l.data.spot_blend=blend; return l
RL=spot('阅读灯',(2.60,-.985,1.665),(2.335,-.945,.84),22,33,.6,.013,(1,.77,.55))
for f in range(1,FR+1,3): RL.data.energy=22*(1+.05*N(f,.05,3)+.25*max(0,jolt(f)-.75)*math.sin(f*2.1)); RL.data.keyframe_insert('energy',frame=f)
SA=H.light('屏光窗位','AREA',(2.36,-1.278,1.035),(2.33,-.85,.80),energy=.34,size=.22,size_y=.12,color=(.26,.52,1)); SB=H.light('屏光中位','AREA',(1.88,-1.278,1.035),(2.24,-.92,.78),energy=.20,size=.22,size_y=.12,color=(.30,.55,1))
wl=D.collections.new('屏光不照墙'); sc.collection.children.link(wl)
for o in D.objects:
    if o.type in('MESH','CURVE') and (o.name.startswith(('侧壁','上壁','下壁','缝后衬','窗圈','内窗板','遮光板','窗霜','soy_cup','soy_steam'))): wl.objects.link(o)
for l in(SA,SB):
    l.visible_glossy=False; l.light_linking.receiver_collection=wl
for x in wl.collection_objects: x.light_linking.link_state='EXCLUDE'
rl=D.collections.new('阅读灯不照'); sc.collection.children.link(rl)
for o in D.objects:
    if o.name.startswith('座_33'): rl.objects.link(o)
RL.light_linking.receiver_collection=rl
for x in rl.collection_objects: x.light_linking.link_state='EXCLUDE'
KW=H.light('屏光杯子','AREA',(2.36,-1.278,1.035),CUP+V((0,0,.05)),energy=.007,size=.2,size_y=.12,color=(.26,.52,1))
D.materials['霜和划痕'].node_tree.nodes['霜量'].outputs[0].default_value=.10

st=D.objects['座_33A']; m=st.data.materials[0].copy(); m.name='前座布'; st.data=st.data.copy(); st.data.materials[0]=m; nt=m.node_tree; n=next(x for x in nt.nodes if x.type=='BSDF_PRINCIPLED'); nd=nt.nodes.new; lk_=nt.links.new
def mth(op,a,b):
    q=nd('ShaderNodeMath'); q.operation=op
    for i,v in((0,a),(1,b)):
        if isinstance(v,(int,float)): q.inputs[i].default_value=v
        else: lk_(v,q.inputs[i])
    return q.outputs[0]
def mrg(v,a,b,c=0.,d=1.):
    q=nd('ShaderNodeMapRange'); lk_(v,q.inputs[0])
    for i,x in enumerate((a,b,c,d)): q.inputs[i+1].default_value=x
    return q.outputs[0]
i=n.inputs['Base Color']; src=i.links[0].from_socket; se=nd('ShaderNodeSeparateColor'); lk_(src,se.inputs[0]); blue=mrg(mth('SUBTRACT',se.outputs[2],se.outputs[0]),.03,.12)
gp=nd('ShaderNodeNewGeometry').outputs['Position']; sp=nd('ShaderNodeSeparateXYZ'); lk_(gp,sp.inputs[0]); X,Zz=sp.outputs[0],sp.outputs[2]
sn=lambda v,k: mth('SINE',mth('MULTIPLY',v,k),0)
zig=mth('ABSOLUTE',mth('SUBTRACT',mth('FRACT',mth('MULTIPLY',X,1/.018),0),.5),0)
tw=sn(mth('ADD',Zz,mth('MULTIPLY',zig,.022)),2*math.pi/.0026); th=sn(X,2*math.pi/.0011)
nz=nd('ShaderNodeTexNoise'); lk_(gp,nz.inputs['Vector']); nz.inputs['Scale'].default_value=900; nb=nd('ShaderNodeTexNoise'); lk_(gp,nb.inputs['Vector']); nb.inputs['Scale'].default_value=13; nb.inputs['Detail'].default_value=6
wv=mth('ADD',mth('ADD',mth('MULTIPLY',tw,.30),mth('MULTIPLY',th,.08)),mth('ADD',mth('MULTIPLY',nz.outputs[0],.5),mrg(nb.outputs[0],.3,.7,.35,.85)))
cb=nd('ShaderNodeCombineColor'); [lk_(mth('MULTIPLY',wv,k),cb.inputs[j]) for j,k in enumerate((.030,.040,.072))]
wh=nd('ShaderNodeMix'); wh.data_type='RGBA'; wh.blend_type='MULTIPLY'; wh.inputs[0].default_value=1; lk_(src,wh.inputs[6]); cw=nd('ShaderNodeCombineColor'); dt=mrg(nb.outputs[0],.35,.65,.55,1.); [lk_(mth('MULTIPLY',dt,k),cw.inputs[j]) for j,k in enumerate((.17,.150,.120))]; lk_(cw.outputs[0],wh.inputs[7])
fm=nd('ShaderNodeMix'); fm.data_type='RGBA'; lk_(blue,fm.inputs[0]); lk_(wh.outputs[2],fm.inputs[6]); lk_(cb.outputs[0],fm.inputs[7]); lk_(fm.outputs[2],i)
bp=nd('ShaderNodeBump'); bp.inputs['Strength'].default_value=.7; bp.inputs['Distance'].default_value=.0005; lk_(mth('MULTIPLY',wv,blue),bp.inputs['Height']); q=n.inputs['Normal']
if q.is_linked: lk_(q.links[0].from_socket,bp.inputs['Normal'])
lk_(bp.outputs[0],q)
def pm(name,c,r): x=D.materials.new(name); x.use_nodes=True; b=x.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; return x
iv=st.matrix_world.inverted()
def hit(a,b):
    d=(b-a); h=st.ray_cast(iv@a,(iv.to_3x3()@d).normalized()); return (st.matrix_world@h[1]) if h[0] else None
def tube(name,pts,r,mat):
    c=D.curves.new(name,'CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=2
    for ps in pts:
        if len(ps)<2: continue
        sp=c.splines.new('POLY'); sp.points.add(len(ps)-1)
        for a,b in zip(sp.points,ps): a.co=(*b,1)
    c.materials.append(mat); o=D.objects.new(name,c); sc.collection.objects.link(o); return o
rear=lambda x,z: hit(V((x,-1.0,z)),V((x,-1.6,z)))
seams=[];stit=[]
for sx in (-.165,.165):
    L=[p for p in (rear(2.36+sx+.004*noise.noise(V((z*9,sx,0))),z) for z in [.80+.006*i for i in range(56)]) if p]
    if L: seams.append(L)
    for e in (-.0055,.0055):
        for k in range(0,70):
            a,b=rear(2.36+sx+e,.80+.0048*k),rear(2.36+sx+e,.80+.0048*k+.0030)
            if a and b and (a-b).length<.006: stit.append([a+V((0,.0004,0)),b+V((0,.0004,0))])
tube('前座包边',seams,.0019,pm('前座包边',(.012,.016,.030),.75)); tube('前座车线',stit,.00042,pm('前座车线',(.11,.12,.13),.7))

CV=[];nu,nv=70,40; ok=True; c0=V((0,-1.39,1.03))
for j in range(nv):
    for i in range(nu):
        x=2.36+(i/(nu-1)-.5)*.31; low=.36+.05*noise.noise(V((i*.09,4.2,0))); an=low+(2.35-low)*j/(nv-1); d=V((0,math.cos(an),math.sin(an))); ce=V((x,c0.y,c0.z)); p=hit(ce+d*.6,ce)
        if not p: ok=False; break
        cr=.0022*noise.noise(V((x*38+an*3,an*4,1.7)))+.0014*abs(noise.noise(V((x*90-an*8,an*9,5.1))))
        CV.append(p+d*(.0034+cr+.004*max(0,1-j/5)*abs(noise.noise(V((i*.16,8.8,0))))))
    if not ok: break
print('头枕巾',ok,len(seams),len(stit))
if ok:
    me=D.meshes.new('头枕巾'); me.from_pydata(CV,[],[(j*nu+i,j*nu+i+1,(j+1)*nu+i+1,(j+1)*nu+i) for j in range(nv-1) for i in range(nu-1)]); me.shade_smooth(); hm=pm('头枕巾布',(.15,.145,.13),.9); hn=hm.node_tree; b=hn.nodes['Principled BSDF']; wt=hn.nodes.new('ShaderNodeTexNoise'); wt.inputs['Scale'].default_value=1400; go=hn.nodes.new('ShaderNodeNewGeometry'); hn.links.new(go.outputs['Position'],wt.inputs['Vector']); bu=hn.nodes.new('ShaderNodeBump'); bu.inputs['Distance'].default_value=.0004; hn.links.new(wt.outputs[0],bu.inputs['Height']); hn.links.new(bu.outputs[0],b.inputs['Normal'])
    me.materials.append(hm); hc=D.objects.new('头枕巾',me); sc.collection.objects.link(hc); so=hc.modifiers.new('厚','SOLIDIFY'); so.thickness=.0008; tube('头枕巾边',[[p+V((0,.0006,0)) for p in CV[2*nu:3*nu]]],.0004,D.materials['前座车线'])
    rl.objects.link(hc); rl.collection_objects[-1].light_linking.link_state='EXCLUDE'

for m,v in (('航路图',.05),('首页',.035)): D.materials[m].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=v
scr=min((o for o in D.objects if o.name.startswith('屏') and o.type=='MESH'),key=lambda o:(sum((o.matrix_world@V(c) for c in o.bound_box),V())/8-V((2.36,-1.2915,1.035))).length)
m=D.materials['航路图_福州']; m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.17; scr.data=scr.data.copy(); scr.data.materials[0]=m
import json
P=[(.5,1)]; F0,F1=V((.62,.80)),V((.335,.505))
me=D.meshes.new('小飞机'); s=.0085; sh=[(0,1.0),(.12,.7),(.13,.25),(.95,-.2),(.95,-.38),(.12,-.12),(.09,-.7),(.36,-.9),(.36,-1.02),(0,-.92)]; pt=[(x*s,y*s,0) for x,y in sh]+[(-x*s,y*s,0) for x,y in sh[::-1][1:-1]]; me.from_pydata(pt,[],[tuple(range(len(pt)))]); me.materials.append(H.emit('小飞机白',(1,1,1),.35)); pl=D.objects.new('小飞机',me); sc.collection.objects.link(pl); pl.parent=scr
x0,x1=min(v.co.x for v in scr.data.vertices),max(v.co.x for v in scr.data.vertices); y0,y1=min(v.co.y for v in scr.data.vertices),max(v.co.y for v in scr.data.vertices)
for f,k in ((1,.52),(400,.86),(508,.985),(FR,1.0)):
    u=F0.lerp(F1,k); pl.location=(x0+(x1-x0)*u.x,y0+(y1-y0)*u.y,.0012); pl.rotation_euler=(0,0,math.radians(122)); pl.keyframe_insert('location',frame=f)
H.linear(pl)

dm=D.materials.new('浮灰LOOK'); dm.use_nodes=True; dm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.9,.86,.8,1); dm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=1
me=D.meshes.new('浮灰'); me.from_pydata([(0,0,1),(.94,0,-.33),(-.47,.82,-.33),(-.47,-.82,-.33)],[],[(0,1,2),(0,2,3),(0,3,1),(1,3,2)]); me.materials.append(dm)
for i in range(90):
    o=D.objects.new('灰',me); sc.collection.objects.link(o); s=R.uniform(.00012,.0004); o.scale=(s,s,s); p=V((R.uniform(1.95,2.75),R.uniform(-1.27,-.55),R.uniform(.78,1.2))); o.visible_shadow=False
    for f in range(1,FR+1,30): o.location=p+V((.05*N(f,.006,i),.05*N(f,.006,i+99),.04*N(f,.006,i+199)-.00006*f)); o.keyframe_insert('location',frame=f)

BK=BUCK
BOX=V((2.36,-.90,.80)); SC=V((2.36,-1.29,1.035)); TOP=CUP+V((0,0,.086))
pos=[(1,(1.815,-1.045,.772)),(95,(1.808,-1.040,.775)),(200,(1.775,-.995,.806)),(340,(1.735,-.955,.812)),(455,(1.700,-.945,.806)),(520,(1.735,-.885,.880)),(FR,(1.745,-.875,.888))]
lk=[(1,(2.20,-1.036,.800)),(80,(2.20,-1.030,.800)),(185,(2.29,-.985,.765)),(300,(2.29,-.972,.790)),(400,(2.30,-.965,.842)),(462,(2.32,-.972,.850)),(515,(2.352,-1.245,.990)),(FR,(2.355,-1.252,.994))]
cam=H.camera(FR,pos,lk,lens=[(1,62),(95,62),(200,56),(320,54),(420,52),(462,52),(520,62),(FR,65)],roll=[(1,-.6),(340,.3),(450,1.6),(FR,.6)],shake=.32,seed=26,clip=(.012,20000))
for o in D.objects:
    pass
if os.environ.get('PV_HAZE')=='1': look.haze(.007,box=((1.55,-1.285,.45),(2.79,-.45,1.55)),color=(.95,.96,1),aniso=.6)
look.wear(1.0,skip=('豆浆','_LOOK','soy','红布','热气','扣','red_','buckle','belt','云','浮灰','遮光','天'))
for fc in list(H.curves(cam.data)):
    if 'dof' in fc.data_path:
        for l in cam.data.animation_data.action.layers:
            for st in l.strips:
                for bag in st.channelbags:
                    if fc in list(bag.fcurves): bag.fcurves.remove(fc)
look.camera(cam,focus=[(1,TOP),(92,TOP),(150,BK),(330,BK),(395,KNOT+V((-.067,-.008,-.004))),(468,KNOT+V((-.067,-.008,-.004))),(512,SC),(FR,SC)],depth=.09,frames=(1,FR))
for m in ('内饰板','内饰浅灰'):
    for n in D.materials[m].node_tree.nodes:
        if n.type=='MIX':
            for i in (6,7): n.inputs[i].default_value=[v*.17 for v in n.inputs[i].default_value[:3]]+[1]
H.exposure([(1,1.7),(200,1.8),(470,1.8),(520,1.45),(FR,1.45)])

T.speak('佟瑶','那爸你以后干什么？',start=120,dur=75); T.speak('翁老板','卖菜。',start=290,dur=60); T.narr('飞机一落地，就是陈建平的老家了。',405,505)
T.finish(cam)
