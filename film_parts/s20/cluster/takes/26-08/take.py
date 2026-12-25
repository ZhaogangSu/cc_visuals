"""render script"""
import sys,os,math; HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.abspath(os.path.join(HERE,'..','..','..')); sys.path[:0]=[os.path.join(ROOT,'cluster/lib'),HERE]
import bpy, text3d as T, s26 as H, look, path as PA
from mathutils import Vector as V, noise
N=1080; s=H.setup(N); O=bpy.data.objects; C=s.collection
sn=lambda f,k,w=.45: noise.noise(V((f*w,k*5.3,k*1.7)))

fs=sorted(set(list(range(1,240,4))+list(range(240,1081,8))+[1080]))
pos=[(f,PA.pos(f)) for f in fs]; look=[(f,PA.pos(f)+PA.look_dir(f)*(1.3 if f<150 else 40)) for f in fs]
tabd=lambda f:(PA.TAB+V((.04,-.08,0))-PA.pos(f)).length
cam=H.camera(N,pos,look,lens=PA.LENS,focus=[(1,tabd(1)),(60,tabd(60)),(120,tabd(120)),(165,3.2),(185,3.6),(215,16),(280,70),(500,110),(728,170),(809,130),(900,260),(1080,600)],fstop=[(1,4.5),(110,4.),(170,4),(215,2.),(280,.5),(340,.28),(500,.20),(809,.08),(1080,.05)],shake=1.,seed=8,clip=(.02,40000))

def val(name,keys):
    x=bpy.data.node_groups['时刻'].nodes[name].outputs[0]
    for f,v in keys: x.default_value=v; x.keyframe_insert('default_value',frame=f)
val('帧',[(1,1),(1080,1080)]); val('天色',[(1,.10),(110,.32),(165,.52),(215,.86),(260,1.12),(300,1.38),(340,1.62),(480,1.68),(1080,1.76)]); val('灯',[(1,.05),(170,.18),(215,.45),(280,.85),(340,1.),(1080,1.)]); val('雪幕',[(1,.4),(1080,.4)])
for fc in H.curves(bpy.data.node_groups['时刻']):
    for k in fc.keyframe_points: k.interpolation='LINEAR'
H.exposure([(1,1.25),(120,1.3),(200,1.45),(330,1.6),(1080,1.6)])

sun=H.light('夕阳','SUN',(0,0,50),energy=9.2,color=(1,.62,.32)); sun.data.angle=.012; sun.rotation_mode='QUATERNION'
for f in range(1,245,4):
    t=min(1,max(0,(f-20)/215)); el=math.radians(12.8*(1-t**1.25)-1.2*t); az=.229-.06*t; sun.rotation_quaternion=V((math.cos(az)*math.cos(el),math.sin(az)*math.cos(el),-math.sin(el))).to_track_quat('-Z','Y'); sun.keyframe_insert('rotation_quaternion',frame=f)
H.linear(sun)
H.key(sun.data,'energy',[(1,9.2),(90,8.),(150,6.),(190,4.2),(218,2.),(238,.3),(250,0)])
for f,c in ((1,(1,.62,.32)),(90,(1,.52,.23)),(150,(1,.40,.14)),(210,(1,.27,.07)),(250,(1,.20,.05))): sun.data.color=c; sun.data.keyframe_insert('color',frame=f)
for i,y in enumerate((-1.15,1.25)):
    a=H.light(f'窗光{i}','AREA',(-3.30,y,1.65),to=(0,y*.6,1.),energy=1.2,size=1.2,size_y=1.6,color=(.62,.70,1)); H.key(a.data,'energy',[(1,1.2),(150,1.2),(300,.5)])
for n in('台灯右_灯','台灯左_灯'): H.key(O[n].data,'energy',[(1,.35),(70,.5),(140,3.),(185,18),(225,60),(300,90)])
for o in O:
    if o.name in('太阳','光口_西0','光口_西1') or o.name.startswith('外_孩子'): o.hide_render=True

def env(f):
    if f>178: return 0
    b=.30+.70*max(0,math.sin(f*.115+.9))**1.5; return b*max(0,1-f/165)**.8+.02*(f<170)
def shake(o,mm,deg,k,w=1.45,z=1.):
    for f in range(1,181):
        e=env(f+k%3*2); o.delta_location=V((sn(f,k,w)*.6,sn(f,k+9,w)*.6,sn(f,k+17,w)*z))*mm*.002*e; r=[math.radians(deg)*2*e*sn(f,k+30+i,w) for i in range(3)]
        if o.rotation_mode=='QUATERNION':
            from mathutils import Euler
            o.delta_rotation_quaternion=Euler(r).to_quaternion(); o.keyframe_insert('delta_rotation_quaternion',frame=f)
        else: o.delta_rotation_euler=r; o.keyframe_insert('delta_rotation_euler',frame=f)
        o.keyframe_insert('delta_location',frame=f)
    H.linear(o)
for i,(n,mm,dg) in enumerate((('枕头_第四位',3,.10),('枕头_小雨',4.5,.14),('枕头_玛姬',5,.16),('枕头_维多利亚',4.5,.14),('鹅绒被',3.2,.05),('羊绒毯',3.2,.05),('tablet_root',2.2,.45),('26_便签_把手',2.4,.35),('26_手机_把手',2.4,.3),('床头板',.8,.02),('台灯右罩',1.2,.0),('台灯左罩',1.,.0))):
    if n in O: shake(O[n],mm,dg,i+1)

scr=O['tablet_screen']; scr['screen_power']=.17; dot=O['26_圆点_把手']; dz=dot.location.z; x0,y0,x1,y1=-.0005,-.0054,.0572,.0125
for f in range(1,241):
    if f<=44: t=H.ease(f/44); x,y=x0+.006*t,y0+.0012*math.sin(f*.9)*t; k=1+.05*math.sin(f*.5)
    elif f<=55: t=(f-44)/11; e=H.ease(t); x,y=x0+.006+(x1-x0-.006)*e,y0+(y1-y0)*e+.016*math.sin(math.pi*t)*(1-e*.4); k=1+.25*math.sin(math.pi*t)
    else: q=math.exp(-(f-55)/9); x,y=x1+.0008*sn(f,3,.5)*2,y1-.004*q*math.sin((f-55)*.75); k=1-.16*q*math.cos((f-55)*.75)
    dot.location=(x,y,dz); dot.scale=(k,k,1); dot.keyframe_insert('location',frame=f); dot.keyframe_insert('scale',frame=f)
H.linear(dot)
rg=O['26_圆点波纹']
for f in range(1,241,2): k=1+.55*((f%44)/44) if f<44 or f>60 else 1+2.2*(f-44)/16; rg.scale=(k,k,1); rg.keyframe_insert('scale',frame=f)
fm=H.emit('店名框亮',(1,.12,.34),0); fe=[n for n in fm.node_tree.nodes if n.type=='EMISSION'][0].inputs[1]
for f,v in((1,0),(51,0),(57,.5),(64,.16),(240,.2)): fe.default_value=v; fe.keyframe_insert('default_value',frame=f)
bw,bh,cx,cy=.0395,.015,.0572,.0162; vv=[]; ff=[]
for ax,ay,bx,by in((-bw,-bh,bw,-bh+.0014),(-bw,bh-.0014,bw,bh),(-bw,-bh,-bw+.0014,bh),(bw-.0014,-bh,bw,bh)): i=len(vv); vv+=[(cx+ax,cy+ay,.0004),(cx+bx,cy+ay,.0004),(cx+bx,cy+by,.0004),(cx+ax,cy+by,.0004)]; ff.append((i,i+1,i+2,i+3))
me=bpy.data.meshes.new('店名框'); me.from_pydata(vv,[],ff); me.materials.append(fm); fo=bpy.data.objects.new('店名框',me); C.objects.link(fo); fo.parent=scr

for n,k0 in(('西帘1帘',0),('西帘1帘.001',2)):
    kb=O[n].data.shape_keys.key_blocks['鼓']
    for f in range(1,215,3):
        b=.12+.06*math.sin(f*.05+k0); g=1.15*math.exp(-((f-146-k0*2)/24)**2); kb.value=max(0,min(1,b+g*(.9+.1*math.sin(f*.21+k0)))); kb.keyframe_insert('value',frame=f)

m=H.emit('窗_远光',(1,.50,.17),0); me=bpy.data.meshes.new('窗_远光'); me.from_pydata([(-3.40,.62,.86),(-3.40,1.88,.86),(-3.40,1.88,2.42),(-3.40,.62,2.42)],[],[(0,1,2,3)]); me.materials.append(m); wq=bpy.data.objects.new('窗_远光',me); C.objects.link(wq); wq.visible_diffuse=wq.visible_shadow=False
e=[n for n in m.node_tree.nodes if n.type=='EMISSION'][0].inputs[1]
for f,v in((1,0),(299,.5),(420,2.),(620,6),(1080,9)): e.default_value=v; e.keyframe_insert('default_value',frame=f)
for f,v in((1,-400),(296,-400),(297,0)):
    wq.location.z=v; wq.keyframe_insert('location',index=2,frame=f)
for fc in H.curves(wq):
    for k in fc.keyframe_points: k.interpolation='CONSTANT'
for f,v in((1,True),(299,True),(300,False)): wq.hide_render=v; wq.keyframe_insert('hide_render',frame=f)
def lampkeys(name,fn,a=1,b=N,st=1):
    for mn in(name,name+'_晕'):
        q=[n for n in bpy.data.materials[mn].node_tree.nodes if n.name=='亮'][0].inputs[1]
        for f in range(a,b+1,st): q.default_value=fn(f); q.keyframe_insert('default_value',frame=f)

c=O['灵车灯']
for f in range(1,N+1):
    p=PA.car(f); d=(PA.pos(f)-p).length; k=max(1.1,d*.00031); c.location=p; c.scale=(k,k,k); c.keyframe_insert('location',frame=f); c.keyframe_insert('scale',frame=f)
H.linear(c); lampkeys('灵车灯',lambda f:0 if f<322 or PA.hidden(f) or f>829 else 7.5*min(1,(f-321)/8)*(1-H.ease((f-813)/16)))

import props26 as NP
PL={'戴克高地':('place_dyker',2.3,2.6,40,.05,.75,9.),'大桥':('place_bridge',1.15,5.,46,.12,.85,22.),'第八大道':('place_eighth',1.8,2.6,40,.12,.8,5.),'鱼市场':('place_fishmarket',.62,1.,40,.25,.8,0),'教堂':('place_church',1.9,2.8,34,.4,1.,0),'废车场':('place_junkyard',1.1,.45,50,.05,.6,9.),'坚尼街':('place_canal',1.2,.45,50,.05,.6,8.),'东139街':('place_e139',.7,.5,50,.08,.6,6.),'墓地':('place_cemetery',.4,.8,24,.4,.9,0)}
NP.bring([v[0] for v in PL.values()])
for n,f,xy in PA.SITES:
    if n=='美甲店': continue
    k,sc,gain,du,hal,px,thin=PL[n]; o=O[k]; o.location=(xy[0],xy[1]+(3 if n=='美甲店' else 0),PA.G+PA.LIFT.get(n,0)+(-2.9 if n=='大桥' else .12)); o.scale=(sc,)*3; o['px']=px; NP.halo(k,hal); NP.thin(k,thin)
    NP.prop(o,'on',[(f-2,0.),(f+du,1.)]); NP.prop(o,'gain',[(f+du,gain),(f+du+70,gain*.72)] if n in PA.MAIN6 and n!='美甲店' else [(1,gain)])
NP.posts(PA.SP['鱼市场'],.62,PA.G)

ch=NP.near(PA)
NP.plume([(ch[1][0],ch[1][1],ch[1][2],26,1),(ch[2][0],ch[2][1],ch[2][2],30,-1),(ch[4][0],ch[4][1],ch[4][2],32,1),(480,1700,30,30,1)],PA.G)
pk=H.light('店门口的粉光','AREA',(728,2325.5,PA.G+6.5),to=(728,2350,PA.G),energy=0,size=9,size_y=2.5,color=(1,.13,.34)); pk.visible_camera=False; H.key(pk.data,'energy',[(804,0),(809,140),(812,30),(818,260),(824,150),(832,420),(849,520),(1080,700)])

moon=H.light('月','SUN',(0,0,60),energy=0,color=(.52,.68,1)); moon.data.angle=.012; moon.rotation_euler=V((.80,.42,-.30)).to_track_quat('-Z','Y').to_euler(); H.key(moon.data,'energy',[(1,0),(215,0),(330,.06),(1080,.085)])
O['place_bridge_water'].hide_render=True
for o in O:
    if o.name.startswith('飞机'): o.hide_render=True

def snow():
    import random; r=random.Random(5); B=V((36,36,24)); me=bpy.data.meshes.new('雪花'); n=5200; me.from_pydata([(r.random()*B.x,r.random()*B.y,r.random()*B.z) for _ in range(n)],[],[]); o=bpy.data.objects.new('雪花',me); C.objects.link(o)
    a=me.attributes.new('大小','FLOAT','POINT'); a.data.foreach_set('value',[r.uniform(.5,1.4) for _ in range(n)])
    g=bpy.data.node_groups.new('雪花','GeometryNodeTree'); g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry'); A=g.nodes; L=g.links
    def vm(op,x,y=None,w=None):
        q=A.new('ShaderNodeVectorMath'); q.operation=op
        for i,k in enumerate((x,y,w)):
            if k is None: continue
            if hasattr(k,'node'): L.new(k,q.inputs[i])
            else: q.inputs[i].default_value=k
        return q.outputs[0]
    gi=A.new('NodeGroupInput'); go=A.new('NodeGroupOutput'); t=A.new('GeometryNodeInputSceneTime').outputs['Seconds']; oi=A.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value=cam; cl=oi.outputs['Location']; ps=A.new('GeometryNodeInputPosition').outputs[0]
    sc=A.new('ShaderNodeVectorMath'); sc.operation='SCALE'; sc.inputs[0].default_value=(.9,-.5,-1.15); L.new(t,sc.inputs[3]); nz=A.new('ShaderNodeTexNoise'); nz.noise_dimensions='4D'; nz.inputs['Scale'].default_value=.35; L.new(ps,nz.inputs['Vector']); L.new(t,nz.inputs['W']); wob=vm('MULTIPLY',vm('SUBTRACT',nz.outputs['Color'],(.5,.5,.5)),(1.6,1.6,.7))
    c2=vm('ADD',cl,(9,7,-1)); q=vm('ADD',vm('ADD',ps,sc.outputs[0]),wob); hb=B/2; w=vm('WRAP',vm('SUBTRACT',q,c2),tuple(hb),tuple(-hb)); fin=vm('ADD',w,c2)
    st=A.new('GeometryNodeSetPosition'); L.new(gi.outputs[0],st.inputs['Geometry']); L.new(fin,st.inputs['Position']); sx=A.new('ShaderNodeSeparateXYZ'); L.new(A.new('GeometryNodeInputPosition').outputs[0],sx.inputs[0]); cp=A.new('ShaderNodeMath'); cp.operation='GREATER_THAN'; L.new(sx.outputs[0],cp.inputs[0]); cp.inputs[1].default_value=-4.1
    de=A.new('GeometryNodeDeleteGeometry'); L.new(st.outputs[0],de.inputs[0]); L.new(cp.outputs[0],de.inputs['Selection']); ic=A.new('GeometryNodeMeshIcoSphere'); ic.inputs['Radius'].default_value=.011; ic.inputs['Subdivisions'].default_value=1
    na=A.new('GeometryNodeInputNamedAttribute'); na.data_type='FLOAT'; na.inputs['Name'].default_value='大小'; ml=A.new('ShaderNodeMath'); ml.name='雪大小'; ml.operation='MULTIPLY'; L.new(na.outputs[0],ml.inputs[0]); ml.inputs[1].default_value=1
    ip=A.new('GeometryNodeInstanceOnPoints'); L.new(de.outputs[0],ip.inputs['Points']); L.new(ic.outputs[0],ip.inputs['Instance']); L.new(ml.outputs[0],ip.inputs['Scale']); mt=bpy.data.materials.new('雪花'); mt.use_nodes=True; bs=mt.node_tree.nodes['Principled BSDF']; bs.inputs['Base Color'].default_value=(.85,.9,1,1); bs.inputs['Emission Color'].default_value=(.5,.6,.85,1); bs.inputs['Emission Strength'].default_value=.06; mt.cycles.emission_sampling='NONE'
    sm=A.new('GeometryNodeSetMaterial'); sm.inputs['Material'].default_value=mt; L.new(ip.outputs[0],sm.inputs[0]); L.new(sm.outputs[0],go.inputs[0]); o.modifiers.new('雪花','NODES').node_group=g
    for f,k in((1,1),(222,1),(262,0),(930,0),(1010,.7),(1080,.9)): ml.inputs[1].default_value=k; ml.inputs[1].keyframe_insert('default_value',frame=f)
    o.cycles.use_motion_blur=False; o.visible_shadow=False
snow()
s.cycles.transparent_max_bounces=24; s.frame_set(1)
T.finish(cam)
