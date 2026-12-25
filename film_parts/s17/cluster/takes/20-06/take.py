"""render script"""
import sys,os; ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../..')); sys.path.insert(0,ROOT+'/cluster/lib')
import bpy,math,random
import text3d as T, s20, look, room_s20
from mathutils import Vector,Quaternion,Matrix
N=660; sc=s20.begin(N); D=bpy.data; R=random.Random(1962); C0=Vector((.22,8.98,.36)); EX=1/3.5
def lerp(a,b,u): return a+(b-a)*u
def ss(a,b,x): u=min(1,max(0,(x-a)/(b-a))); return u*u*(3-2*u)
def curve(P,f):
    """render script"""
    if f<=P[0][0]: return P[0][1]
    for (a,x),(b,y) in zip(P,P[1:]):
        if f<=b: return lerp(x,y,ss(a,b,f))
    return P[-1][1]
def bake(o,path,fn,f0,f1,step=1,index=-1):
    for f in range(f0,f1+1,step): s20.key(o,path,[(f,fn(f))],index)
def link(o,parent=None):
    sc.collection.objects.link(o); o.parent=parent; return o

cl=D.objects['蓝布']; sk=cl.data.shape_keys; sk.animation_data_clear(); sk.eval_time=sk.key_blocks[-1].frame
for n in ('wooden_ladder','plastic_crate_02.001'): D.objects[n].hide_render=True
for c in ('外景_楼','外景_面包店','外景_鱼档','外景_街上物件','外景_雪花','灯_面包店','灯_鱼档','灯_远处'):
    if c in D.collections: D.collections[c].hide_render=True
sc.cycles.transparent_max_bounces=32

def top(o):
    while o.parent: o=o.parent
    return o
for o in list(sc.objects):
    t=top(o)
    if t.name.startswith('网_纸人') and t.matrix_world.translation.y>7.5: o.hide_render=True
s20.prop('zhizha_figures')
for m in D.materials:
    if m.name.startswith('ZZ_') and m.node_tree:
        for x in m.node_tree.nodes:
            if x.type=='BSDF_PRINCIPLED':
                for k,v in(('Metallic',.15),('Roughness',.75),('Coat Weight',0),('Specular IOR Level',.2)):
                    for l in list(x.inputs[k].links): m.node_tree.links.remove(l)
                    x.inputs[k].default_value=v
for i,(x,y,z) in enumerate(((-1.52,7.92,1.50),(-1.50,8.42,1.70),(-1.55,8.95,1.45),(-1.50,9.42,1.62),(-1.53,9.90,1.40)),1):
    o=D.objects[f'FIG_{i}']; o.location=(x,y,0); o.rotation_euler=(0,0,z)
for o in [D.objects['FIG_6'],*D.objects['FIG_6'].children_recursive]: o.hide_render=True
for o in list(D.collections['POLES'].all_objects):
    for f,v in((1,True),(630,not o.name.endswith('_木'))): o.hide_render=v; o.keyframe_insert('hide_render',frame=f)
bpy.context.view_layer.update()

old=D.collections['寿板']
for o in list(old.all_objects): D.objects.remove(o)
for c in [*old.children_recursive,old]: D.collections.remove(c)
for m in [m for m in D.materials if m.name.startswith(('大漆','杉木','底漆','旧板凳')) and not m.users]: D.materials.remove(m)
s20.append('coffin_s20.blend',['寿板2']); D.objects['寿板_根'].location=C0
for m in D.materials:
    if m.name.startswith(('大漆','金箔_寿')) and m.node_tree:
        for n,v in(('灰量',.07),('上漆',12),('金',1),('袖痕',1)):
            q=m.node_tree.nodes.get(n)
            if q: q.outputs[0].default_value=v
bpy.context.view_layer.update()
rig=room_s20.rig('edge',exposure=2.3)
DIM=[(382,1),(422,.018),(600,.018)]
def shop(f):
    if f<=630: return curve(DIM,f)
    return curve([(630,.018),(634,.02),(636,.40),(638,.14),(641,.7),(643,.5),(648,1)],f)
KF=[1]+list(range(382,424,3))+list(range(630,652))

ROOM=[o for o in sc.objects if o.type in('MESH','CURVE') and (o.matrix_world@Vector(o.bound_box[6])).y>6.1 and (o.matrix_world@Vector(o.bound_box[0])).y<11.8 and not o.name.startswith('寿板_') and o.name not in('里间地',) and not any(c.name=='寿板2' or c.name.startswith('寿板_') for c in o.users_collection)]
G0,G1=424,634

def bb(o): P=[o.matrix_world@Vector(c) for c in o.bound_box]; return [min(p[i] for p in P) for i in range(3)],[max(p[i] for p in P) for i in range(3)]
RIGHT,BACK=set(),set()
for o in ROOM:
    a,b=bb(o)
    U={c.name for c in o.users_collection}
    if 'ROOM_RIGHT' in U or a[1]>6.36 and a[0]>.95 and b[2]<2.77 or o.name=='里右墙': RIGHT.add(o)
    elif 'ROOM_BACK' in U or a[1]>11.1 or o.name.startswith(('后墙','高窗','窗栅','花圈')) or (a[1]>11.0 and b[2]<1.7): BACK.add(o)
def share(objs,keys):
    """render script"""
    act=None
    for o in objs:
        if act is None or (o.animation_data and o.animation_data.action):
            for path,vals in keys:
                for f,v in vals: setattr(o,path,v); o.keyframe_insert(path,frame=f)
            if act is None: act,slot=o.animation_data.action,o.animation_data.action_slot
        else: a=o.animation_data_create(); a.action=act; a.action_slot=slot
GL=('visible_glossy',((1,True),(G0,False),(G1,True)))
share([o for o in ROOM if o not in RIGHT and o not in BACK],[GL]); share(RIGHT,[GL,('hide_render',((1,True),(597,False)))]); share(BACK,[GL,('hide_render',((1,False),(436,True)))])

cam=s20.camera('CAM_2006',lens=60,fstop=4,near=.05)
K=[(-10,(-.17,7.30,.96),(-.03,7.93,.85),88),
   (1,  (-.14,7.30,.95),(.01,7.93,.85),88),
   (50, (.03,7.30,.92),(.15,7.92,.84),88),
   (100,(.24,7.27,.91),(.25,7.92,.83),83),
   (150,(.60,7.06,.97),(.31,7.95,.84),62),
   (200,(1.16,6.88,1.10),(.42,8.05,.87),50),
   (255,(2.35,7.55,1.10),(.30,8.75,.83),48),
   (308,(3.15,8.62,1.00),(.22,9.02,.80),40),
   (350,(2.85,9.40,.94),(.24,9.15,.82),46),
   (392,(2.10,9.80,.89),(.36,9.40,.83),56),
   (432,(1.72,10.12,.84),(.40,9.56,.80),58),
   (475,(1.78,10.85,.77),(.36,9.86,.84),48),
   (515,(1.74,11.58,.72),(.24,9.96,.87),49),
   (550,(1.22,12.10,.71),(.21,10.0,.87),51),
   (580,(.60,12.33,.73),(.22,10.0,.87),51),
   (607,(.02,12.30,.79),(.19,9.95,.86),51),
   (632,(-.52,11.95,.95),(.08,9.90,.92),54),
   (660,(-.92,11.42,1.14),(-.02,9.72,1.08),62),
   (680,(-1.04,11.18,1.18),(-.05,9.62,1.10),64)]
s20.fly(cam,K,N,shake=.002,rot=.04,seed=206)

FC={(c.data_path,c.array_index):c for c in T._fc(cam)}; FL={c.data_path:c for c in T._fc(cam.data)}
cam.data.dof.aperture_ratio=1.33
for f in list(range(1,N,6))+[N]:
    z=FL['dof.focus_distance'].evaluate(f) if 'dof.focus_distance' in FL else 1.; dep=curve([(1,.055),(110,.06),(200,.12),(300,.30),(400,.14),(500,.28),(600,.28),(660,.18)],f)
    if f>190: z-=curve([(190,0),(255,.35),(350,.35),(480,.10),(600,.0)],f)
    l=FL['lens'].evaluate(f); cam.data.dof.aperture_fstop=max(1.4,min(22,dep*l*l/(.05*z*1000))); cam.data.dof.keyframe_insert('aperture_fstop',frame=f)
for who,zh,en,f0,f1 in (('Richie','上面写的是什么？',"What's it say?",15,69),
    ('他','长寿。在中国，活过90岁的老人去世，叫作喜丧，也算一件喜事，所以要用红色。',"Longevity. In China, when someone lives past ninety, the funeral is also a celebration. That's why it's red.",78,279),
    ('Richie','红色的，他肯定喜欢。',"Red. He's gonna love it.",292,352),
    ('Richie','1962年他有过一辆红色的凯迪拉克，谁都没办法把他从那辆车里弄出来。',"He had a red Cadillac in '62. You couldn't get him out of that car.",388,562)):
    T.speak(who,zh,en=en,start=f0,dur=f1-f0,loc=(0,0,0)).leave(f1)

def strip(name,loc,at,size,col,keys,move=None):
    d=D.lights.new(name,'AREA'); d.shape='RECTANGLE'; d.size,d.size_y=size; d.color=col; o=link(D.objects.new(name,d)); o.location=loc; o.visible_camera=False
    q=(Vector(at)-Vector(loc)).normalized(); y=Vector((0,1,0)) if abs(q.y)<.9 else Vector((1,0,0)); x=y.cross(-q).normalized(); y=(-q).cross(x); o.rotation_euler=Matrix((x,y,-q)).transposed().to_euler()
    for f,v in keys: d.energy=v*EX; d.keyframe_insert('energy',frame=f)
    for f,l in move or (): o.location=l; o.keyframe_insert('location',frame=f)
    return o
CW=(.86,1,.93); WARM=(1,.60,.30)

for nm in('主光_暖','主光_金'): strip(nm,(-.62,7.42,1.20),(.20,7.95,.86),(.42,.42),(1,.62,.28),[(1,5),(90,5),(165,11),(225,11),(300,3),(384,3),(415,0)],[(1,(-.70,7.36,1.22)),(90,(-.55,7.30,1.24)),(170,(-1.12,7.22,1.30)),(300,(-1.25,7.45,1.35))])

strip('暖_箔',(-.60,7.05,.55),(.18,7.93,.82),(.45,.45),(1,.70,.38),[(1,1.6),(100,2.0),(185,2.4),(235,1.8),(265,0)],[(1,(-.42,7.05,.72)),(100,(-.30,7.0,.70)),(185,(-.66,7.06,.56)),(240,(-1.0,7.2,.5))])

strip('暖_镜',(.25,6.95,.60),(.10,7.93,.85),(.60,.22),(1,.68,.36),[(1,1.3),(80,1.3),(140,0)],[(1,(.42,6.95,.60)),(100,(-.05,6.95,.60))])

room_s20.key('EDGE',[(1,.25),(90,.4),(170,2.2),(255,3.0),(384,3.0),(420,0),(574,0),(598,1.5),(632,1.5),(648,2.6)])
room_s20.key('DOOR',[(1,0),(120,0),(210,.25),(384,.25),(418,0),(634,0),(648,.6)])
room_s20.key('DAWN',[(1,.08),(420,.08),(598,.08),(618,.45),(634,.45),(648,.9)])
room_s20.key('EDGE_R',[(1,0)]+[(f,2.0*shop(f) if f>633 else 0) for f in range(630,652)])

def bulbs(name,P,rad,st,keys):
    V,F=[],[]
    for x,y,z in P:
        i=len(V); V+=[(x+rad*math.cos(math.radians(a))*math.cos(b*math.pi/6),y+rad*math.cos(math.radians(a))*math.sin(b*math.pi/6),z+rad*1.25*math.sin(math.radians(a))) for a in(-75,-40,0,40,75) for b in range(12)]
        F+=[(i+j*12+k,i+j*12+(k+1)%12,i+(j+1)*12+(k+1)%12,i+(j+1)*12+k) for j in range(4) for k in range(12)]
    me=D.meshes.new(name); me.from_pydata(V,[],F); m=D.materials.new('夜路_'+name); nt=m.node_tree; nt.nodes.clear(); e=nt.nodes.new('ShaderNodeEmission'); o=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0],o.inputs[0]); e.inputs[0].default_value=(1,.62,.27,1); me.materials.append(m)
    for f,v in keys: e.inputs[1].default_value=st*v; e.inputs[1].keyframe_insert('default_value',frame=f)
    o=link(D.objects.new(name,me)); o.visible_camera=o.visible_diffuse=o.visible_shadow=o.visible_volume_scatter=o.visible_transmission=False
bulbs('灯泡_前',[(-.75+.24*i,6.42+.02*(i%3),1.52-.05*math.sin(math.pi*i/9)+.012*(i%2)) for i in range(10)],.022,16,[(1,1),(384,1),(412,0),(634,0),(648,1)])
bulbs('灯泡_右',[(1.75,7.35,1.60),(1.80,8.02,1.66),(1.74,8.40,1.55),(1.79,9.75,1.63),(1.76,11.2,1.58)],.024,13,[(1,1),(384,1),(412,0),(634,0),(648,1)])
bulbs('灯_一盏',[(-.95,7.0,1.55)],.055,5,[(1,1),(384,1),(412,0),(634,0),(648,1)])

me=D.meshes.new('光条'); me.from_pydata([(-.11,0,-.55),(.11,0,-.55),(.11,0,.55),(-.11,0,.55)],[],[(0,1,2,3)]); m=D.materials.new('夜路_光条'); nt=m.node_tree; nt.nodes.clear(); N_=nt.nodes.new; e=N_('ShaderNodeEmission'); q=N_('ShaderNodeOutputMaterial'); tc=N_('ShaderNodeTexCoord'); vm=N_('ShaderNodeVectorMath'); vm.operation='MULTIPLY'; vm.inputs[1].default_value=(9.1,1,1.82); ln=N_('ShaderNodeVectorMath'); ln.operation='LENGTH'; mr=N_('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHERSTEP'; mr.inputs[3].default_value=1; mr.inputs[4].default_value=0; mu=N_('ShaderNodeMath'); mu.operation='MULTIPLY'
for a_,b_ in((tc.outputs['Object'],vm.inputs[0]),(vm.outputs[0],ln.inputs[0]),(ln.outputs['Value'],mr.inputs[0]),(mr.outputs[0],mu.inputs[0]),(mu.outputs[0],e.inputs[1]),(e.outputs[0],q.inputs[0])): nt.links.new(a_,b_)
e.inputs[0].default_value=(1,.60,.27,1); me.materials.append(m); o=link(D.objects.new('光条',me)); o.visible_camera=o.visible_diffuse=o.visible_shadow=o.visible_volume_scatter=o.visible_transmission=False
for f,v in((1,3.2),(210,3.2),(265,0)): mu.inputs[1].default_value=v; mu.inputs[1].keyframe_insert('default_value',frame=f)
for f,x in((1,.62),(55,.34),(110,.0),(190,-.34),(265,-.9)): o.location=(x,6.85,.72); o.keyframe_insert('location',frame=f)

strip('暖_尾',(2.55,11.7,1.55),(.62,8.8,.80),(.40,.40),(1,.70,.45),[(1,0),(150,0),(215,26),(384,30),(430,18),(500,11),(560,4),(598,0)])
strip('暖_尾补',(.9,13.0,1.75),(.2,10.0,.75),(.6,.3),(1,.74,.52),[(1,0),(592,0),(612,2.2),(634,2.2),(648,5)])
strip('暖_回',(-1.5,11.2,1.45),(-.1,9.9,.80),(.5,.5),(1,.74,.52),[(1,0),(634,0),(648,17)])

def vel(f): return curve([(384,.03),(425,.13),(500,.42),(545,.50),(572,.28),(602,.03)],f)
F0,F1=384,624; pos={F0:0.}
for f in range(F0,F1+3): pos[f+1]=pos[f]+vel(f)
def onoff(f): return ss(386,410,f)*(1-ss(562,600,f))
def emat(name,col,st):
    m=D.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; n.clear(); e=n.new('ShaderNodeEmission'); o=n.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(e.outputs[0],o.inputs[0]); e.inputs[0].default_value=(*col,1)
    for f in [1]+list(range(386,429,3))+list(range(560,604,2)): e.inputs[1].default_value=st*EX*onoff(f); e.inputs[1].keyframe_insert('default_value',frame=f)
    return m
def boxes(name,items,mat,parent):
    """render script"""
    V,F=[],[]
    for x,y,z,a,b,c in items:
        i=len(V); V+=[(x+sx*a/2,y+sy*b/2,z+sz*c/2) for sz in(-1,1) for sx,sy in((-1,-1),(1,-1),(1,1),(-1,1))]; F+=[tuple(i+j for j in q) for q in((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))]
    me=D.meshes.new(name); me.from_pydata(V,[],F); me.materials.append(mat); o=link(D.objects.new(name,me),parent)
    o.visible_camera=o.visible_diffuse=o.visible_shadow=o.visible_transmission=o.visible_volume_scatter=False
    for f,h in((1,True),(387,False),(603,True)): o.hide_render=h; o.keyframe_insert('hide_render',frame=f)
    return o
road=link(D.objects.new('夜路',None)); road.location=(C0.x,C0.y,0)
fast=link(D.objects.new('夜路_对面来车',None)); fast.location=(C0.x,C0.y,0)
for f in range(F0,F1+1):
    road.location.y=C0.y+pos[f]; road.keyframe_insert('location',index=1,frame=f)
    fast.location.y=C0.y+pos[f]*2.1; fast.keyframe_insert('location',index=1,frame=f)
for o in(road,fast): T._interp(o,'LINEAR')
SP=6.; LEN=pos[F1]+30; ks=[-LEN+i*SP for i in range(int((LEN+36)/SP))]
boxes('路灯',[(s*2.9,y,3.1,.34,.85,.10) for y in ks for s in(-1,1)],emat('夜路_钠灯',(1,.46,.12),85),road)
cols={'霓虹红':(1,.03,.06),'霓虹青':(.05,.75,1),'霓虹琥珀':(1,.35,.03),'橱窗白':(1,.8,.55)}
for i,(n,c) in enumerate(cols.items()):
    it=[]
    for s in(-1,1):
        y=-LEN+R.uniform(0,6)
        while y<34:
            if n=='橱窗白': it.append((s*4.4,y,R.uniform(.9,1.3),.05,R.uniform(.9,1.8),R.uniform(.5,1.0)))
            else: it.append((s*R.uniform(3.4,4.2),y,R.uniform(1.2,2.9),.05,R.uniform(.9,3.4),R.uniform(.05,.13)))
            y+=R.uniform(6,14) if n!='橱窗白' else R.uniform(9,18)
    boxes(n,it,emat('夜路_'+n,c,(38,32,36,4)[i]),road)
boxes('车道线',[(s*1.15,y*.75,.02,.12,1.9,.01) for y in ks for s in(-1,1)],emat('夜路_白线',(1,.85,.6),2.2),road)
boxes('来车灯',[(-3.6+dx,y,.75,.20,.06,.16) for y in [-LEN*2.1+k*17 for k in range(int((LEN*2.1+30)/17))] for dx in(-.55,.55)],emat('夜路_来车',(1,.93,.78),36),fast)
boxes('天际',[(s*7,0,1.6,.05,60,.5) for s in(-1,1)],emat('夜路_天际',(.10,.17,.42),.55),None).location=(0,8.98,0)

for nm,z,h,c,st in(('天光长条',2.55,.30,(.55,.72,1),1.5),('地平线',1.02,.045,(1,.62,.30),2.6)):
    m=D.materials.new('夜路_'+nm); nt=m.node_tree; nt.nodes.clear(); e=nt.nodes.new('ShaderNodeEmission'); q=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0],q.inputs[0]); e.inputs[0].default_value=(*c,1)
    for f,v in((1,0),(462,0),(512,1),(566,1),(612,.22),(634,.22),(650,.3)): e.inputs[1].default_value=st*EX*v; e.inputs[1].keyframe_insert('default_value',frame=f)
    me=D.meshes.new(nm); me.from_pydata([(-5,14.2,z-h/2),(5.4,14.2,z-h/2),(5.4,14.2,z+h/2),(-5,14.2,z+h/2)],[],[(0,1,2,3)]); me.materials.append(m); o=link(D.objects.new(nm,me)); o.visible_camera=o.visible_diffuse=o.visible_shadow=o.visible_volume_scatter=o.visible_transmission=False

for s in(-1,1):
    d=D.lights.new('路灯光','AREA'); d.shape='DISK'; d.size=.35; d.color=(1,.50,.17); o=link(D.objects.new('路灯光',d)); o.visible_glossy=o.visible_camera=False; o.rotation_euler=(0,s*.5,0)
    for f in range(F0,F1+1):
        u=((pos[f]+(0 if s>0 else SP*.5))%SP)/SP; d.energy=2.6*EX*onoff(f)*math.sin(math.pi*u)**2; o.location=(C0.x+s*1.15,9.2+(u-.5)*SP*.78,2.55)
        d.keyframe_insert('energy',frame=f); o.keyframe_insert('location',frame=f)
    T._interp(o,'LINEAR')

tail=link(D.objects.new('车尾',None)); tail.location=C0
def show(o):
    for f,h in((1,True),(434,False),(620,True)): o.hide_render=h; o.keyframe_insert('hide_render',frame=f)
    return o
def ghost(name,col,metal,rough,em=0,emcol=(1,.02,.01),coat=1,wipe=((448,8.6),(496,10.75)),body=((1,1),(597,1),(612,0))):
    """render script"""
    m=D.materials.new(name); m.use_nodes=True; nt=m.node_tree; n=nt.nodes; L=nt.links.new; p=next(x for x in n if x.type=='BSDF_PRINCIPLED'); I=p.inputs
    I['Base Color'].default_value=(*col,1); I['Metallic'].default_value=metal; I['Roughness'].default_value=rough; I['Coat Weight'].default_value=coat; I['Coat Roughness'].default_value=.03
    g=n.new('ShaderNodeNewGeometry'); s=n.new('ShaderNodeSeparateXYZ'); L(g.outputs['Position'],s.inputs[0]); w=n.new('ShaderNodeValue')
    for f,v in wipe: w.outputs[0].default_value=v; w.outputs[0].keyframe_insert('default_value',frame=f)
    d=n.new('ShaderNodeMath'); d.operation='SUBTRACT'; L(w.outputs[0],d.inputs[0]); L(s.outputs[1],d.inputs[1])
    a=n.new('ShaderNodeMapRange'); a.inputs[1].default_value=0; a.inputs[2].default_value=.22; L(d.outputs[0],a.inputs[0])
    o=n.new('ShaderNodeValue')
    for f,v in body: o.outputs[0].default_value=v; o.outputs[0].keyframe_insert('default_value',frame=f)
    k=n.new('ShaderNodeMath'); k.operation='MULTIPLY'; L(a.outputs[0],k.inputs[0]); L(o.outputs[0],k.inputs[1]); L(k.outputs[0],I['Alpha'])
    b=n.new('ShaderNodeMapRange'); b.inputs[1].default_value=.30; b.inputs[2].default_value=.02; b.inputs[3].default_value=em*EX; b.inputs[4].default_value=(em+.5)*EX; L(d.outputs[0],b.inputs[0]); L(b.outputs[0],I['Emission Strength'])
    I['Emission Color'].default_value=(*emcol,1); return m
def tube(name,pts,r,mat,res=3):
    c=D.curves.new(name,'CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=res; c.use_fill_caps=True; sp=c.splines.new('POLY'); sp.points.add(len(pts)-1)
    for q,p in zip(sp.points,pts): q.co=(*p,1)
    sp.use_smooth=True; c.materials.append(mat); return show(link(D.objects.new(name,c),tail))

FADE=((1,1),(586,1),(618,0))
red=ghost('尾鳍_红漆',(.33,.010,.005),0,.12,0,wipe=((466,8.4),(512,10.75)),body=((466,0),(518,1),(554,1),(584,.40),(612,0)))
chrome=ghost('尾鳍_镀铬',(.82,.82,.84),1,.07,0,(1,.45,.15),0,body=FADE); dark=ghost('尾鳍_暗',(.01,.01,.011),0,.4,0,body=((480,0),(524,1),(554,1),(602,0)))
edge=ghost('尾鳍_灯痕',(.02,.01,.0),0,.3,6,(1,.42,.10),0,wipe=((436,8.3),(486,10.75)),body=((1,1),(512,1),(538,0)))
def kx(y): return 1-.22*(y+1.1)/2.2
def kz(y): return 1-.25*(y+1.1)/2.2
def mesh(name,V,F,mat,sharp=.7):
    me=D.meshes.new(name); me.from_pydata([tuple(v) for v in V],[],F); me.polygons.foreach_set('use_smooth',[True]*len(F)); me.set_sharp_from_angle(angle=sharp); me.materials.append(mat); return show(link(D.objects.new(name,me),tail))
def sect(s,u):
    """render script"""
    y=lerp(-.55,1.10,u); yb=min(y,1.05); K,Z=kx(yb),kz(yb)/.756; e=ss(.02,.72,u); q=ss(.80,1,u); h=.078*u**1.4; X=.445*K+lerp(-.035,.030,e); g=.036*e
    zb=.550*Z
    P=[(X-.07,.312*Z,0),(X-.01+g,.322*Z,.035),(X+g,.336*Z,.04),(X+g*.45,.362*Z,.02),(X-.004,.405*Z,0),(X+.001,.455*Z,0),(X+.006,.505*Z,0),(X,.532*Z,-.005),(X-.010,zb+.006,-.022),(X-.010+.004*u,zb+h*.55,.012),(X-.006+.004*u,zb+h,.048),(X-.012+.004*u,zb+h,.048),(X-.022,zb+h*.5,.010),(X-.036,zb+.004,-.022),(X-.06,zb-.004,-.02),(X-.12,zb-.010,-.02)]
    return [Vector((s*x,y+q*o,z)) for x,z,o in P]
def loft(name,cx,cz,hx,hz,pr,mat,peak=0,m=40):
    """render script"""
    V=[]
    for y,k in pr:
        for j in range(m):
            t=6.28318*j/m; c,n=math.cos(t),math.sin(t); x=math.copysign(abs(c)**.55,c)*k; z=math.copysign(abs(n)**.55,n)*k; V.append((cx+hx*x,y-.10*hz*z+peak*(1-abs(z)),cz+hz*z))
    return mesh(name,V,[(i*m+j,(i+1)*m+j,(i+1)*m+(j+1)%m,i*m+(j+1)%m) for i in range(len(pr)-1) for j in range(m)],mat)
LAMP=[]; OUT={(1,0):566,(1,1):573,(-1,0):586,(-1,1):612}; BRAKE=546
def lampv(s,k,f):
    a=ss(500+8*k,512+8*k,f); br=1+1.4*ss(BRAKE,BRAKE+5,f); return a*br*(1-ss(OUT[(s,k)],OUT[(s,k)]+4,f))
def lens(s,k):
    m=ghost(f'尾灯{s}{k}',(.5,.004,.004) if k==0 else (.55,.42,.40),0,.10,body=FADE); nt=m.node_tree; p=next(x for x in nt.nodes if x.type=='BSDF_PRINCIPLED'); I=p.inputs['Emission Strength']
    for l in list(I.links): nt.links.remove(l)
    p.inputs['Emission Color'].default_value=(1,.006,.003,1)
    lw=nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5; mp=nt.nodes.new('ShaderNodeMapRange'); mp.inputs[1].default_value=.0; mp.inputs[2].default_value=.75; mp.inputs[3].default_value=1; mp.inputs[4].default_value=.12; nt.links.new(lw.outputs['Facing'],mp.inputs[0])
    mu=nt.nodes.new('ShaderNodeMath'); mu.operation='MULTIPLY'; nt.links.new(mp.outputs[0],mu.inputs[0]); K_=mu.inputs[1]
    g=nt.nodes.new('ShaderNodeNewGeometry'); vd=nt.nodes.new('ShaderNodeVectorMath'); vd.operation='DISTANCE'; nt.links.new(g.outputs['Position'],vd.inputs[0]); vd.inputs[1].default_value=(C0.x+s*(.352 if k else .360),C0.y+(1.16 if k else 1.11),C0.z+(.445 if k else .575))
    mr=nt.nodes.new('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHERSTEP'; mr.inputs[1].default_value=.004; mr.inputs[2].default_value=.072; mr.inputs[3].default_value=1.25; mr.inputs[4].default_value=.16; nt.links.new(vd.outputs['Value'],mr.inputs[0])
    m2=nt.nodes.new('ShaderNodeMath'); m2.operation='MULTIPLY'; nt.links.new(mu.outputs[0],m2.inputs[0]); nt.links.new(mr.outputs[0],m2.inputs[1]); nt.links.new(m2.outputs[0],I)
    for f in range(494,620): K_.default_value=1.25*EX*lampv(s,k,f); K_.keyframe_insert('default_value',frame=f)
    return m
ZC=.455
for s in(-1,1):
    n=70; Q=[sect(s,i/n) for i in range(n+1)]; m=len(Q[0]); F=[(i*m+j,(i+1)*m+j,(i+1)*m+(j+1)%m,i*m+(j+1)%m)[::s] for i in range(n) for j in range(m)]; F.append(tuple(n*m+j for j in range(m))[::s])
    o=mesh('尾鳍',[v for q in Q for v in q],F,red); bv=o.modifiers.new('b','BEVEL'); bv.width=.003; bv.segments=2; bv.limit_method='ANGLE'; bv.angle_limit=.6
    e=Q[-1]
    tube('鳍顶灯痕',[(q[10]+q[11])/2+Vector((0,0,.001)) for q in Q[8:]],.0026,edge); tube('下鳍灯痕',[q[2]+Vector((s*.001,0,0)) for q in Q[16:]],.0022,edge); tube('腰灯痕',[q[6]+Vector((s*.001,0,0)) for q in Q[20:]],.0016,edge)
    tube('下鳍镀铬',[q[1].lerp(q[2],.5) for q in Q[24:]],.0036,chrome)

    B=(e[8]+e[13])/2+Vector((0,.004,.002)); Tp=(e[10]+e[11])/2+Vector((0,.002,-.004)); d=(Tp-B).normalized(); nn=Vector((0,d.z,-d.y)).normalized(); V=[]; w=7
    for i in range(13):
        t=i/12; c=B.lerp(Tp,t); hw=lerp(.0125,.0030,t); V+=[c+Vector((hw*math.cos(math.pi*j/(w-1)),0,0))+nn*(.013*lerp(1,.5,t)*math.sin(math.pi*j/(w-1))) for j in range(w)]
    F=[(i*w+j,(i+1)*w+j,(i+1)*w+j+1,i*w+j+1) for i in range(12) for j in range(w-1)]+[tuple(range(w)),tuple(12*w+j for j in range(w))]
    mesh('尾灯',V,F,lens(s,0)); tube('红灯镀铬',[B+Vector((s2*.0135,0,0)) for s2 in(-1,1)],.0035,chrome)

    cx=s*.352; loft('灯壳',cx,ZC,.040,.077,[(1.03,.97),(1.12,1.0),(1.142,.985),(1.156,.93),(1.160,.86),(1.156,.80),(1.146,.78)],chrome,.008)
    pr=[(1.146,.785)]
    for i in range(7): k=.76-.105*i; pr+=[(1.153+.0016*i,k),(1.1505+.0016*i,k-.035)]
    pr.append((1.163,.01)); loft('尾灯',cx,ZC,.040,.077,pr,lens(s,1),.008)

    pts=[(.335,.386),(.386,.388),(abs(e[2].x)+.004,e[2].z+.004),(abs(e[1].x)+.004,e[1].z-.006),(.350,.350)]; V=[(s*x,y+(.03 if 1<i<4 else 0),z) for y in(1.06,1.150) for i,(x,z) in enumerate(pts)]
    o=mesh('下鳍尖',V,[tuple(range(5))[::s],tuple(range(9,4,-1))[::s]]+[(j,j+5,(j+1)%5+5,(j+1)%5)[::s] for j in range(5)],chrome); bv=o.modifiers.new('b','BEVEL'); bv.width=.005; bv.segments=3
    d=D.lights.new('尾灯光','POINT'); d.shadow_soft_size=.05; d.color=(1,.03,.012); o=link(D.objects.new('尾灯光',d),tail); o.location=(s*.35,1.30,.46); o.visible_glossy=False
    for f in range(494,620): d.energy=.30*EX*(.4*lampv(s,0,f)+lampv(s,1,f)*(1+1.2*ss(584,598,f))); d.keyframe_insert('energy',frame=f)
def span(name,pr,mat,w,bow=.016,crown=0,nx=32):
    """render script"""
    V=[]; m=len(pr)
    for i in range(nx+1):
        x=lerp(-w,w,i/nx); k=1-(x/w)**2; V+=[(x,y+bow*k,z+crown*k*(1 if z>.54 else 0)) for y,z in pr]
    return mesh(name,V,[(i*m+j,i*m+j+1,(i+1)*m+j+1,(i+1)*m+j) for i in range(nx) for j in range(m-1)],mat,.5)
span('后备箱',[(.98,.572),(1.06,.567),(1.105,.560),(1.134,.548),(1.142,.538),(1.140,.515),(1.134,.492),(1.112,.490)],red,.325,crown=.012)
span('格栅底',[(1.116,.492),(1.116,.436)],dark,.318)
span('车尾下沿',[(1.112,.438),(1.138,.437),(1.142,.428),(1.140,.410)],red,.318)
arc=lambda z,r,mat,y=1.128,w=.314:tube('横条',[(x,y+.016*(1-(x/w)**2),z) for x in[lerp(-w,w,i/24) for i in range(25)]],r,mat,2)
satin=ghost('尾鳍_缎铬',(.55,.55,.57),1,.24,0,body=FADE)
for i in range(6): arc(.4445+.0080*i,.0019,satin)
arc(.4905,.0024,chrome,1.136)
for i in range(1,8): x=lerp(-.314,.314,i/8); k=.016*(1-(x/.314)**2); tube('竖条',[(x,1.126+k,.439),(x,1.126+k,.489)],.0012,satin,1)
span('后保险杠',[(1.10,.418),(1.146,.415),(1.162,.406),(1.168,.392),(1.166,.374),(1.156,.362),(1.150,.356),(1.140,.306),(1.125,.296),(1.08,.294)],chrome,.350,bow=.022)

V,F=[],[]
for _ in range(2600):
    s=R.choice((-1,1)); x=s*R.uniform(.50,1.5) if R.random()<.7 else R.uniform(-1.4,1.4); z=R.uniform(.1,2.2) if abs(x)>.5 else R.uniform(1.45,2.2); y=-R.uniform(-2,pos[F1]*1.0+2); r=R.uniform(.0015,.0042); i=len(V)
    V+=[(x+r,y,z+r),(x-r,y,z+r*.6),(x,y+r,z-r),(x,y-r,z-r)]; F+=[(i,i+1,i+2),(i,i+3,i+1),(i,i+2,i+3),(i+1,i+3,i+2)]
me=D.meshes.new('细雪'); me.from_pydata(V,[],F); sm=D.materials.new('细雪'); sm.use_nodes=True; b=next(x for x in sm.node_tree.nodes if x.type=='BSDF_PRINCIPLED').inputs; b['Base Color'].default_value=(.9,.9,.9,1); b['Emission Color'].default_value=(1,.6,.3,1)
for f in [1]+list(range(386,429,3))+list(range(560,604,2)): b['Emission Strength'].default_value=1.6*EX*onoff(f); b['Emission Strength'].keyframe_insert('default_value',frame=f); pass
q=sm.node_tree.nodes; g=q.new('ShaderNodeNewGeometry'); x=q.new('ShaderNodeSeparateXYZ'); u=q.new('ShaderNodeMapRange'); u.inputs[1].default_value=10.5; u.inputs[2].default_value=10.9; u.inputs[3].default_value=1; u.inputs[4].default_value=0
for a_,b_ in((g.outputs['Position'],x.inputs[0]),(x.outputs[1],u.inputs[0]),(u.outputs[0],b['Alpha'])): sm.node_tree.links.new(a_,b_)
me.materials.append(sm); o=link(D.objects.new('细雪',me),road); o.visible_shadow=False
for f,h in((1,True),(388,False),(603,True)): o.hide_render=h; o.keyframe_insert('hide_render',frame=f)
far=D.collections.new('照不亮的'); gold=D.collections.new('只照金箔'); gold.objects.link(D.objects['寿板_金寿']); far.objects.link(D.objects['寿板_金寿'])
for i in range(1,6):
    for c in D.objects[f'FIG_{i}'].children_recursive: far.objects.link(c)
for c in far.collection_objects: c.light_linking.link_state='EXCLUDE'
for o in sc.objects:
    if o.type=='LIGHT' and o.name.startswith(('路灯光','尾灯光','暖_尾','暖_回','主光_暖')): o.light_linking.receiver_collection=far
    if o.type=='LIGHT' and o.name in('主光_暖','暖_尾','暖_尾补','暖_回'): o.visible_glossy=False
    if o.type=='LIGHT' and o.name in('主光_金','暖_箔','暖_镜'): o.light_linking.receiver_collection=gold
sc.frame_set(1)
look.wear(1.0,skip=('墙_','地_','门框_','军绿','旧红布','钟_','杉木','大漆','尾','鳍','夜路','细雪','天'))
look.haze(.012,box=((-1.88,6.4,0),(4.2,13.0,2.75)))
T.finish(cam)
