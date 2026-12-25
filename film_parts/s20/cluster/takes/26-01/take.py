
import sys,os; ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..')); sys.path[:0]=[os.path.join(ROOT,'cluster/lib'),os.path.join(ROOT,'cluster/props')]
import text3d as T, s26 as H, look, xray_lane as XL
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
N=300; S=H.setup(N); D=bpy.data; COL=D.collections; sc=S.collection
def off(o): o.hide_render=o.hide_viewport=True
def bring(name):
    with D.libraries.load(os.path.join(ROOT,'cluster/props',name+'.blend'),link=False) as (a,b): b.collections=[name]
    c=b.collections[0]; sc.children.link(c); return c
def box(name,a,b,m,bev=.004):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1)
    for v in bm.verts: v.co=Vector([(a[i]+b[i])/2+v.co[i]*(b[i]-a[i]) for i in range(3)])
    if bev: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bev,segments=2,affect='EDGES')
    me=D.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m); o=D.objects.new(name,me); sc.objects.link(o); return o

lane=bring('xray_lane'); bring('red_bundle'); XL.swap(); S.view_layers[0].update()
for o in COL['X光机'].objects:
    if o.name.split('.')[0] not in ('机座','座缝','脚轮','防撞条'): off(o)
for o in COL['安检筐'].objects:
    if o.location.y<5: off(o)
for n in ('手机','皮带','皮带扣','保温杯','外套','书包','箱_绿硬箱'): off(D.objects[n])
for o in [*COL['操作员台'].objects,*COL['红布盒'].objects]: off(o)

DY=1.40; OUT=XL.CY-DY
def ybb(o): y=[(o.matrix_world@Vector(c)).y for c in o.bound_box]; return min(y),max(y)
KEEP=('XL_belt','XL_slider','XL_nose','XL_side_guide','XL_roller','XL_table','XL_chair','XL_monitor','XL_glow')
for o in list(lane.all_objects):
    if o.type!='MESH' or o.parent or o.name.startswith(KEEP): continue
    if o.name.startswith('XL_strip_out'): o['y']=o['y']-DY; continue
    if o.name.startswith('XL_strip_in'): continue
    a,b=ybb(o)
    if o.name in('XL_rivets','XL_screws','XL_cable'):
        bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.y>.20],context='VERTS'); bm.to_mesh(o.data); bm.free(); continue
    if o.name=='XL_body':
        for v in o.data.vertices: v.co.y=-1.15+(v.co.y+1.15)*.90/2.30
        continue
    if a>1.1 and not o.name.startswith(('XL_lining','XL_ceiling')): o.location.y-=DY
    elif a>.2: off(o)
for n in ('XL_side_guide_1L','XL_side_guide_1R'):
    for k in (1,2): q=D.objects[n].copy(); lane.objects.link(q); q.location.y-=.583*k

def grime(m,z0,z1,col,th,rough=.6):
    nt=m.node_tree; N_=nt.nodes; L_=nt.links; b=next((n for n in N_ if n.type=='BSDF_PRINCIPLED'),None)
    if not b or N_.get('脏'): return
    def M(op,a,b_):
        n=N_.new('ShaderNodeMath'); n.operation=op; n.use_clamp=True
        for i,v in enumerate((a,b_)):
            if hasattr(v,'links'): L_.new(v,n.inputs[i])
            else: n.inputs[i].default_value=v
        return n.outputs[0]
    g=N_.new('ShaderNodeNewGeometry'); s=N_.new('ShaderNodeSeparateXYZ'); L_.new(g.outputs['Position'],s.inputs[0]); h=N_.new('ShaderNodeMapRange'); h.interpolation_type='SMOOTHSTEP'; L_.new(s.outputs[2],h.inputs[0]); h.inputs[1].default_value=z1; h.inputs[2].default_value=z0
    mp=N_.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1,.25,2.6); L_.new(g.outputs['Position'],mp.inputs[0]); n=N_.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=19; n.inputs['Detail'].default_value=9; n.inputs['Roughness'].default_value=.68; L_.new(mp.outputs[0],n.inputs['Vector'])
    k=N_.new('ShaderNodeMapRange'); k.interpolation_type='SMOOTHSTEP'; L_.new(M('ADD',M('MULTIPLY',h.outputs[0],.34),n.outputs[0]),k.inputs[0]); k.inputs[1].default_value=th; k.inputs[2].default_value=th+.10; f=M('MULTIPLY',k.outputs[0],h.outputs[0])
    for key_,val in (('Base Color',(*col,1)),('Roughness',rough)):
        i=b.inputs[key_]; x=N_.new('ShaderNodeMix'); x.name='脏'; x.data_type='RGBA' if key_=='Base Color' else 'FLOAT'; A_,B_=(6,7) if x.data_type=='RGBA' else (2,3)
        if i.is_linked: L_.new(i.links[0].from_socket,x.inputs[A_])
        else: x.inputs[A_].default_value=i.default_value
        x.inputs[B_].default_value=val; L_.new(f,x.inputs[0]); L_.new(x.outputs[2 if x.data_type=='RGBA' else 0],i)
seen=set()
for o in lane.all_objects:
    if o.type=='MESH' and o.name.startswith(('XL_bezel','XL_hood_in','XL_hood_out','XL_lining','XL_edge_guard','XL_side_guide','XL_tape')):
        for m in o.data.materials:
            if m and m.name not in seen: seen.add(m.name); grime(m,.77,1.10,*(((.20,.20,.19),.74,.35) if o.name.startswith('XL_tape') else ((.018,.018,.019),.70)))

V=.0200; Y0=-2.75; F0=200; FD=72
def by(f):
    if f<=F0: return Y0+V*(f-1)
    t=min(1,(f-F0)/FD); return Y0+V*(F0-1)+V*FD*(t-t*t*t+.5*t**4)
XL.belt(by,(0,N+2)); XL.joint(-.78)
root=D.objects['red_bundle_root']; root.parent=D.objects['XL_run']; root.location=(.004,.012,.004); root.rotation_euler=(0,0,math.radians(4))
fo=D.objects['XL_folder']; TH=math.radians(22.3); fo.location=(-.062,-.436,.0665); fo.rotation_mode='XYZ'; fo.rotation_euler=(TH,0,math.radians(5))
for o in fo.children:
    if o.type!='MESH': continue
    o.data=o.data.copy()
    for v in o.data.vertices: y=v.co.y+o.location.y; v.co.z-=.011*max(0,1-(y/.17)**2)
    for m in o.data.materials:
        b=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None) if m else None
        if not b or m.node_tree.nodes.get('压暗'): continue
        c=b.inputs['Base Color']; x=m.node_tree.nodes.new('ShaderNodeMix'); x.name='压暗'; x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; k=.60 if o.name=='XL_name_slip' else .42; x.inputs[7].default_value=(k,k,k*.97,1)
        if c.is_linked: m.node_tree.links.new(c.links[0].from_socket,x.inputs[6])
        else: x.inputs[6].default_value=c.default_value
        m.node_tree.links.new(x.outputs[2],c)
        for k_ in ('Specular IOR Level',): b.inputs[k_].default_value*=.55
sp=D.objects['XL_name_slip']
xs=[v.co.x for v in sp.data.vertices]; ys=[v.co.y for v in sp.data.vertices]; mx,my,lx,ly=max(xs),min(ys),max(xs)-min(xs),max(ys)-min(ys)
for v in sp.data.vertices: q=max(0,(v.co.x-mx)/lx*1.6+1-(v.co.y-my)/ly*.5); v.co.z+=.007*q*q
for n in ('XL_name_slip','XL_slip_tape','XL_slip_tape.001'): D.objects[n].location.y+=.028
mo=D.objects['XL_monitor']; mo.location=(-.80,-1.22,1.19); mo.rotation_euler=(-.07,0,.30)
XL.rollers(1,70,900,'in')

CX=[(1,(.37,-1.32,1.075)),(35,(.31,-1.28,1.06)),(75,(.13,-1.22,1.02)),(105,(.035,-1.21,1.0)),(150,(.03,-1.20,.995)),(212,(.045,-1.08,1.0)),(240,(.13,-1.10,1.015)),(270,(.23,-1.20,1.035)),(300,(.285,-1.25,1.04))]
LX=[(1,(-.12,.02,.870)),(45,(-.15,.02,.875)),(75,(-.05,.02,.855)),(105,(.0,.02,.840)),(195,(.0,.02,.840)),(225,(.03,.02,.850)),(265,(.13,.05,.875)),(300,(.18,.05,.880))]
def cp(f): v=H.mono(CX,f); return (v.x,by(f)+v.y,v.z)
def lp(f): v=H.mono(LX,f); return (v.x,by(f)+v.y,v.z)
CH=Vector((.84,3.90,0))

cy=lambda f:by(f)+H.mono(CX,f).y
def first(y): return next((f for f in range(1,N+1) if cy(f)>=y),N)
def foc():
    K=[(1,-H.mono(CX,1).y-.10)]
    for c,shut in ((-XL.CY,72),(OUT,168)):
        a=first(c-.30); b=first(c+.16)
        K+=[(shut,-H.mono(CX,shut).y-.12)]+[(f,max(.27,c-cy(f)+.02)) for f in range(shut+12,b+1,3) if f<=a]+[(a+1,.27),(b,.27),(b+13,-H.mono(CX,b+13).y-.12)]
    K+=[(250,-H.mono(CX,250).y-.12),(291,3.06),(300,3.06)]; return K
FOC=foc(); print('焦点',[(f,round(v,2)) for f,v in FOC])
CAM=H.camera(N,[(f,cp(f)) for f in range(1,N+1)],[(f,lp(f)) for f in range(1,N+1)],lens=50,focus=FOC,fstop=[(1,5.6),(250,5.6),(290,3.5),(300,3.5)],shake=.4,seed=3,clip=(.02,200))

if not os.environ.get('NO_SIM'):
    XL.part(None,.27,.215,.22,path=by,extra=((0,0,0,.44,.60,.116),(-.062,-.44,0,.26,.28,.076)),cam=CAM,cam_half=(.10,.23,.055),verbose=False)
else: XL.hang()

pm=D.objects['XL_monitor_panel'].active_material; pb=next(n for n in pm.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); e=pb.inputs['Emission Strength']
for f,v in ((1,.12),(38,.12),(58,1.0),(300,1.0)): e.default_value=v; e.keyframe_insert('default_value',frame=f)

ch=D.objects['XL_chair']; ch.location=CH; ch.rotation_euler=(0,0,math.radians(35)); XL.spin(120,345,-330,start=40)

def lay(n,x,y,z,rot,s):
    o=D.objects[n]; o.animation_data_clear(); o.parent=None; o.hide_render=o.hide_viewport=False; o.rotation_mode='XYZ'; o.rotation_euler=rot; o.scale=(s,)*3
    M=Matrix.LocRotScale(None,o.rotation_euler,o.scale); P=[M@v.co for v in o.data.vertices]; c=lambda k:(min(p[k] for p in P)+max(p[k] for p in P))/2; o.location=(x-c(0),y-c(1),z-min(p.z for p in P))
lay('箱_深蓝软箱',.02,4.75,.748,(-math.pi/2,0,.14),.62); lay('箱_绿硬箱',-.05,5.30,.748,(-math.pi/2,0,-.22),.60); lay('箱_蓝硬箱',-.10,5.45,.940,(-math.pi/2,0,.4),.55)

mat=lambda n:D.materials[n]; off(D.objects['墙右']); wl=mat('墙'); dk=mat('深灰漆')
box('窗实墙',(12,-12,0),(12.2,2.2,3.6),wl,0); box('窗下墙',(12,2.2,0),(12.2,14,.45),wl,0); box('窗上墙',(12,2.2,3.05),(12.2,14,3.6),wl,0)
for i in range(0,6): box('窗框',(12,2.2+i*2-.06,.45),(12.12,2.2+i*2+.06,3.05),dk,.005)
me=D.meshes.new('天'); me.from_pydata([(13,-16,-1),(13,18,-1),(13,18,6),(13,-16,6)],[],[(0,1,2,3)]); me.materials.append(H.emit('天光',(.62,.80,1.0),.9)); sky=D.objects.new('天',me); sc.objects.link(sky); sky.visible_shadow=False

def nodes(m):
    nt=m.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); g=nt.nodes.new('ShaderNodeNewGeometry')
    def N_(k,*l,**v):
        n=nt.nodes.new('ShaderNode'+k)
        for a,x in v.items(): setattr(n,a,x)
        for i,x in l: nt.links.new(x,n.inputs[i]) if hasattr(x,'links') else setattr(n.inputs[i],'default_value',x)
        return n
    return nt,b,g.outputs['Position'],N_
fl=D.materials.new('LOOK水磨石'); fl.use_nodes=True; nt,b,P_,N_=nodes(fl)
v1=N_('TexVoronoi',(0,P_),('Scale',70)); sp_=N_('SeparateColor',(0,v1.outputs['Color'])); rp=N_('ValToRGB',(0,sp_.outputs[0])); e_=rp.color_ramp.elements; e_[0].position=.55; e_[0].color=(.15,.155,.16,1); e_[1].position=.95; e_[1].color=(.36,.35,.33,1); q=e_.new(.75); q.color=(.21,.21,.21,1)
big=N_('TexNoise',(0,P_),('Scale',.8),('Detail',5)); rr=N_('MapRange',(0,big.outputs[0]),(1,.35),(2,.7),(3,.085),(4,.24))
bk=N_('TexBrick',('Vector',P_),('Scale',1),('Mortar Size',.004),('Brick Width',1.5),('Row Height',1.5),offset=0); mj=N_('Mix',(0,bk.outputs['Fac']),(6,rp.outputs[0]),(7,(.05,.05,.052,1)),data_type='RGBA')
wv=N_('TexNoise',(0,P_),('Scale',2.6),('Detail',2)); bp=N_('Bump',('Height',wv.outputs[0]),('Strength',.10),('Distance',.02))
for a_,k_ in ((mj.outputs[2],'Base Color'),(rr.outputs[0],'Roughness'),(bp.outputs[0],'Normal')): nt.links.new(a_,b.inputs[k_])
D.objects['地'].data.materials.clear(); D.objects['地'].data.materials.append(fl)
near=box('地_出口',(-.6,-1,-.02),(11.99,11.9,.0008),fl,0)

cl=D.materials.new('LOOK柱板'); cl.use_nodes=True; nt,b,P_,N_=nodes(cl); s_=N_('SeparateXYZ',(0,P_)); md=N_('Math',(0,s_.outputs[2]),(1,1.08),operation='MODULO'); lt=N_('Math',(0,md.outputs[0]),(1,.012),operation='LESS_THAN'); mx=N_('Mix',(0,lt.outputs[0]),(6,(.56,.57,.57,1)),(7,(.04,.04,.045,1)),data_type='RGBA'); nt.links.new(mx.outputs[2],b.inputs['Base Color']); b.inputs['Roughness'].default_value=.28; b.inputs['Metallic'].default_value=.25
for o in COL['安检厅壳'].objects:
    if o.name.startswith('方柱'): o.data=o.data.copy(); o.data.materials.clear(); o.data.materials.append(cl)
    if o.name.startswith('柱护角'): off(o)
for i,(dx,dy) in enumerate(((-4.4,8.6),(-4.4,10.6),(-6.0,9.4))):
    q=D.objects['隔离带'].copy(); sc.objects.link(q); q.location=(dx,dy,0)
sun=H.light('早晨太阳','SUN',(20,8,4),None,5.0,color=(1,.70,.42)); sun.data.angle=math.radians(.6); sun.rotation_euler=Vector((-1,-.18,-.135)).to_track_quat('-Z','Y').to_euler()
dead=mat('格栅灯').copy(); dead.name='格栅灯_关'
for n in dead.node_tree.nodes:
    if n.type=='EMISSION': n.inputs[0].default_value=(.5,.52,.55,1); n.inputs[1].default_value=.03
    if n.type=='BSDF_PRINCIPLED': n.inputs['Emission Strength'].default_value=.02
ON=[(x,y*2.44+.305) for x in (-4.57,-7.01) for y in (0,1,2,3,4)]+[(2.74,10.06),(5.18,10.06)]
for o in COL['灯具'].objects:
    if o.name.startswith('灯盘') and not any(abs(o.location.x-a)<.2 and abs(o.location.y-b)<.2 for a,b in ON): o.material_slots[0].link='OBJECT'; o.material_slots[0].material=dead
D.objects['顶光'].data.energy=5
lit=D.collections.new('太阳照到的'); S.collection.children.link(lit)
for o in list(S.objects):
    if o.type in('MESH','CURVES') and (o.name in('地','吊顶') or o.name.startswith(('墙','方柱','后隔墙','护墙','踢脚','左','海报')) or (o.matrix_world.translation.x<-3.5)): lit.objects.link(o)
sun.light_linking.receiver_collection=lit
for c_ in lit.collection_objects: c_.light_linking.link_state='EXCLUDE'
cold,warm=(.62,.80,1),(1,.66,.36)
def A(n,loc,at,w,col,sx,sy=None,spread=180): l=H.light(n,'AREA',loc,at,w,sx,col,sy); l.data.spread=math.radians(spread); return l
A('进口冷灯',(1.35,-2.45,1.72),(-.05,-1.75,1.),30,cold,.22); A('进口暖边',(-1.5,-3.6,1.6),(0,-1.9,.9),1.6,warm,.4); A('进口顶光',(0,-1.2,2.6),(0,-2.2,.8),5,cold,.3)
A('夹子灯',(.75,-3.4,1.65),(0,-2.7,.82),.8,cold,.18)

g=D.objects['XL_glow_tunnel']; g.location.y=-.72; g.data.size_y=1.75; g.data.energy=2.2
for x,w in ((-.30,1.3),(.30,.8)):
    q=A('洞里勾边',(x,-.62,1.335),None,w*1.7,cold,.02,1.85); q.rotation_euler=(0,math.radians(38)*(1 if x>0 else -1),0)
sl=D.objects['XL_glow_slot']; sl.data.energy=1.0; sl.rotation_euler=Vector((1,.55,-.12)).to_track_quat('-Z','Y').to_euler(); sl.data.spread=math.radians(40)

A('出口冷灯',(-1.15,2.35,1.75),(0,1.75,.88),7,cold,.20); A('椅子冷边',(-.2,5.2,2.3),(.98,3.62,.7),16,cold,.35)

look.wear(.6,skip=('红','red','XL','cloth','urn','bundle','格栅灯','LOOK'))
if not os.environ.get('PV_FAST'): look.haze(.008,box=((-6,-4,.02),(11.9,11.9,3.28)))

H.exposure([(1,1.0),(85,1.0),(118,1.7),(192,1.7),(208,1.9),(219,1.8),(240,.75),(258,.6),(N,.6)])
T.narr('里面是陈建平的骨灰。',226,292)
S.frame_set(1)
T.finish(CAM)
