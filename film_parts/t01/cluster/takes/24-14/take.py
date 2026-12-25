
import os,sys; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,os.path.dirname(H),os.path.join(H,'..','..','lib'),os.path.join(H,'..','..','parts')]
import bpy,math,random,lib24 as K,look,tea24,tea24_bits,counter,gaiwan,cash,steeldoor,steam14
from mathutils import Vector as V, Matrix, Euler, Quaternion
O=bpy.data.objects; S=bpy.context.scene; F=K.F; rad=math.radians; R=random.Random(2414)
SHUT=F(9.05); BOLT=F(9.35); LOCK=BOLT+20; FX=F(9.93); POUR=F(1.0)
B=V((.17,10.37,.735))
t=K.Take('24-14',ev=.6); t.subs()
def kf(o,path,ks,interp='BEZIER',index=-1): K.key(o,path,[k[0] for k in ks],[k[1] for k in ks],interp,index)
def sock(s,ks):
    for f,v in ks: s.default_value=v; s.keyframe_insert('default_value',frame=f)
def bsdf(m): return next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')

for n in('12_长木箱','相机','相机_12场','相机_13场','26场_锁上的门外','茶泼了_13场砸桌后'):
    if n in bpy.data.collections: bpy.data.collections[n].hide_render=True
for n in('凳子_客1','凳子_客2','dining_chair_02','翁老板的手机','翁老板的手机_屏'): O[n].hide_render=True
X=tea24.table(bowl=False)

g=gaiwan.build(pose='斜搭',level_mm=7.); g.location=B; TZ=g['tea_z']; lid=g['lid']; AZ=rad(188)

def lamp(i,k,tube,light=None):
    root=O[f'日光灯{i}']; tb=sorted([c for c in root.children if c.name.startswith('灯管') and '端' not in c.name],key=lambda o:o.name); l=next(c for c in root.children if c.type=='LIGHT'); l.data=l.data.copy(); l.data.energy*=k; ms=[]
    for n,c in enumerate(tb):
        m=bpy.data.materials['灯管亮' if tube[n] else '灯管坏'].copy(); c.material_slots[0].link='OBJECT'; c.material_slots[0].material=m; ms.append(m)
        if tube[n]: bsdf(m).inputs['Emission Strength'].default_value=22*tube[n]
    return l,ms
for i in(0,2,4,5,6): lamp(i,0,(0,0))
lamp(7,0,(0,0)); lamp(1,0,(0,0)); L3,M3=lamp(3,.38,(.6,0)); L3.data.color=(.74,1,.86)
L7=X['warm']; L7.data.spot_size=2.65; L7.data.spot_blend=.75
cl=bpy.data.lights.new('冷边光','AREA'); cl.energy=3.2; cl.color=(.62,1,.86); cl.shape='RECTANGLE'; cl.size=1.17; cl.size_y=.05; co=bpy.data.objects.new('冷边光',cl); S.collection.objects.link(co); co.location=(-1.0,8.9,1.75); co.rotation_euler=(V((.2,10.2,.78))-co.location).to_track_quat('-Z','Y').to_euler(); co.visible_camera=False
e=L3.data.energy; FL=[(1,1),(FX-1,1),(FX,.2),(FX+2,1.5),(FX+3,.1),(FX+5,1.7),(FX+10,1.2),(FX+11,1.6),(FX+15,.55),(FX+22,.8),(FX+30,1),(t.n,1)]
hl=bpy.data.lights.new('栓侧光','SPOT'); hl.color=(.66,1,.90); hl.spot_size=rad(34); hl.spot_blend=.9; hl.shadow_soft_size=.05; ho=bpy.data.objects.new('栓侧光',hl); S.collection.objects.link(ho); ho.location=(.35,.62,1.95); ho.rotation_euler=(V((1.80,.06,1.16))-ho.location).to_track_quat('-Z','Y').to_euler(); ho.visible_camera=False
for f,k in FL:
    hl.energy=(6 if f<FX else 95*k); hl.keyframe_insert('energy',frame=f); cl.energy=3.2*(.12+.88*k); cl.keyframe_insert('energy',frame=f); L3.data.energy=e*k; L3.data.keyframe_insert('energy',frame=f); q=bsdf(M3[0]).inputs['Emission Strength']; q.default_value=12*k+.02; q.keyframe_insert('default_value',frame=f)
for fc in list(K.fcs(L3.data))+list(K.fcs(hl))+list(K.fcs(cl))+list(K.fcs(M3[0].node_tree)):
    for k in fc.keyframe_points: k.interpolation='CONSTANT'
e=L7.data.energy; kf(L7.data,'energy',[(1,e),(FX-1,e),(FX,e*.62),(FX+3,e*.7),(FX+6,e*.97),(FX+12,e),(t.n,e)],'LINEAR')
if O.get('楼上透下来的光'): O['楼上透下来的光'].data.energy=0
O['楼梯口灯'].data.energy=60
bg=next(n for n in S.world.node_tree.nodes if n.type=='BACKGROUND'); bg.inputs[1].default_value*=.08

for i in range(1,5):
    for o in [O[f'点钞机{i}'],*O[f'点钞机{i}'].children_recursive]: o.hide_render=True
bench=K.dup('不锈钢案板3'); bench.location=(.35,9.24,.77-.882); bench.rotation_euler.z=0
for i,(loc,rz,kw) in enumerate((((2.22,4.86,.882),208,dict(stickers=(3,))),((2.25,5.27,.882),201,dict(stickers=(2,))),((2.19,5.72,.882),213,dict(stickers=(1,2))),((2.27,6.16,.882),205,dict(stickers=(0,))))):
    m=counter.build(seed=i+1,**kw); m.location=loc; m.rotation_euler.z=rad(rz); counter.run(m,t.n+1)

D=steeldoor.fit(); steeldoor.pose(D,27)
for f,a in((1,27),(80,25.5),(160,26.6),(F(7.5),26)): steeldoor._ang(D,f,a)
print('INFO 门',steeldoor.close(D,F(7.5),SHUT,start=26),steeldoor.lock(D,BOLT,LOCK))

def metal(n,c,r):
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; q=bsdf(m); q.inputs['Metallic'].default_value=.9; tc=nt.nodes.new('ShaderNodeTexCoord'); z=nt.nodes.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=9; z.inputs['Detail'].default_value=6; mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.4,3,3); nt.links.new(tc.outputs['Object'],mp.inputs[0]); nt.links.new(mp.outputs[0],z.inputs['Vector'])
    a=nt.nodes.new('ShaderNodeMix'); a.data_type='RGBA'; a.inputs[6].default_value=(*[x*.45 for x in c],1); a.inputs[7].default_value=(*c,1); nt.links.new(z.outputs[0],a.inputs[0]); nt.links.new(a.outputs[2],q.inputs['Base Color']); b=nt.nodes.new('ShaderNodeMapRange'); b.inputs[3].default_value=r-.12; b.inputs[4].default_value=r+.16; nt.links.new(z.outputs[0],b.inputs[0]); nt.links.new(b.outputs[0],q.inputs['Roughness']); return m
MB,MK=metal('横闩钢_灯',(.62,.63,.60),.34),metal('横闩座_灯',(.16,.17,.16),.5); LF=D['leaf']; bpy.context.view_layer.update(); LI=LF.matrix_world.inverted(); BH=1.185
def on_leaf(o,x,y,z): o.parent=LF; o.matrix_parent_inverse.identity(); o.rotation_euler=(0,0,0); o.location=LI0@V((x,y,z)); return o
_a=LF.rotation_euler.z; LF.rotation_euler.z=0; bpy.context.view_layer.update(); LI0=LF.matrix_world.inverted(); LF.rotation_euler.z=_a; bpy.context.view_layer.update()
bar=on_leaf(K.box('大横闩',(.80,.028,.100),MB,(0,0,0),bev=.004),2.10,.097,BH); bx=bar.location.x
def gx(x): return bx+(x-2.10)
kf(bar,'location',[(1,gx(2.10)),(BOLT+4,gx(2.10)),(BOLT+6,gx(2.085)),(LOCK-2,gx(1.735)),(LOCK,gx(1.748)),(LOCK+2,gx(1.745)),(t.n,gx(1.745))],'BEZIER',0)
for x in(1.80,2.42):
    on_leaf(K.box('闩座底',(.09,.072,.16),MK,(0,0,0),bev=.004),x,.043,BH)
    for z in(-.061,.061): on_leaf(K.box('闩座唇',(.07,.052,.016),MK,(0,0,0),bev=.003),x,.104,BH+z)
    on_leaf(K.box('闩座面',(.07,.010,.138),MK,(0,0,0),bev=.003),x,.125,BH)
on_leaf(K.box('闩电机',(.15,.10,.13),MK,(0,0,0),bev=.008),2.16,.058,BH-.125)
for z in(-.061,.061): K.box('墙闩唇',(.10,.10,.016),MK,(1.40,.080,BH+z),bev=.003)
K.box('墙闩面',(.10,.010,.138),MK,(1.40,.125,BH),bev=.003); K.box('墙闩底',(.15,.050,.24),MK,(1.40,.030,BH),bev=.004)

sl=bpy.data.lights.new('门灯','SPOT'); sl.energy=26; sl.spot_size=rad(70); sl.spot_blend=.8; sl.shadow_soft_size=.06; sl.color=(.80,1,.92); so=bpy.data.objects.new('门灯',sl); S.collection.objects.link(so); so.location=(.95,.80,2.25); so.rotation_euler=(V((2.0,.05,.9))-so.location).to_track_quat('-Z','Y').to_euler(); so.visible_camera=False
kf(sl,'energy',[(1,14),(F(7),16),(SHUT,34),(t.n,40)])

gaiwan.ripple(g,[(1,.5),(POUR,.45),(POUR+22,.22),(POUR+60,.12),(SHUT-1,.12),(SHUT+1,.55),(SHUT+12,.2),(SHUT+34,.12),(t.n,.12)])
def level(f): return -.009*(1-K.smooth(1,POUR+4,f))
gaiwan.level(g,[(f,7+1000*level(f)) for f in(1,10,20,POUR+4)])
gaiwan.spin(g,1,t.n+1,.20,2.6,.022)
def spin(f): s=f/30; return 2*math.pi*(.022*s+.20*2.6*(1-math.exp(-s/2.6)))

print('INFO 盖',gaiwan.pose_lid('斜搭',g,az=AZ,shift=29.))
HITS=gaiwan.rattle(lid,1,SHUT-1,[(1,.10),(SHUT-1,.10)]); HIT2=gaiwan.rattle(lid,SHUT,t.n+1,[(SHUT,.10),(SHUT+1,.55),(SHUT+5,.3),(SHUT+17,.10),(t.n,.10)]); print('INFO 磕碰',HIT2[:12])
CG=g

wm=bpy.data.materials.new('茶水柱'); wm.use_nodes=True; q=bsdf(wm).inputs; q['Base Color'].default_value=(.97,.80,.42,1); q['Roughness'].default_value=.03; q['Transmission Weight'].default_value=.85; q['IOR'].default_value=1.33
hp=V((.027,.007,TZ+.001)); Hh=.46; NS=46; NR=12
def stream():
    vs=[];fs=[]
    for i in range(NS+1):
        u=i/NS; z=u*Hh; r=.0019*(.62+.95*u)*(1+.16*math.sin(u*47+2*math.sin(u*19))*(1-u)); cx=.0013*math.sin(u*17)*(1-u)+.034*u*u; cy=.0009*math.cos(u*13)*(1-u)+.012*u*u
        for k in range(NR): a=2*math.pi*k/NR; e_=1+.30*math.cos(2*a+u*26)*(1-.6*u); vs.append((cx+r*e_*math.cos(a),cy+r*math.sin(a)/e_,z))
    for i in range(NS):
        for k in range(NR): fs.append((i*NR+k,i*NR+(k+1)%NR,(i+1)*NR+(k+1)%NR,(i+1)*NR+k))
    fs+=[tuple(range(NR-1,-1,-1)),tuple(NS*NR+k for k in range(NR))]
    me=bpy.data.meshes.new('水柱'); me.from_pydata(vs,[],fs); [setattr(p,'use_smooth',True) for p in me.polygons]; me.materials.append(wm); o=bpy.data.objects.new('水柱',me); S.collection.objects.link(o); o.parent=CG; return o
st=stream(); st.location=hp; st.rotation_mode='XYZ'
for f in range(1,POUR+1,2): st.rotation_euler=(0,0,f*1.7); k=1+.12*math.sin(f*1.9); st.scale=(k,2-k,1); st.location=hp+V((.0006*math.sin(f*.8),.0006*math.cos(f*.6),level(f)-.001)); st.keyframe_insert('rotation_euler',frame=f); st.keyframe_insert('scale',frame=f); st.keyframe_insert('location',frame=f)
for q_ in range(0,7): k=max(0,1-(q_/6)**1.6); st.scale=(max(.02,.9*k**.5),max(.02,.9*k**.5),max(.004,k)); st.keyframe_insert('scale',frame=POUR+q_)
st.hide_render=False; st.keyframe_insert('hide_render',frame=1); st.hide_render=True; st.keyframe_insert('hide_render',frame=POUR+6)
def blob(r):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=14,ring_count=8,radius=r); o=bpy.context.object; [setattr(p,'use_smooth',True) for p in o.data.polygons]; o.data.materials.append(wm); o.parent=CG; return o
for i,(f0,r) in enumerate(((POUR+8,.0021),(POUR+15,.0017),(POUR+29,.0019))):
    o=blob(r); hh=.42
    for k in range(0,9): s_=k/8; z=hp.z+hh*(1-s_*s_)-.002; o.location=(hp.x+.002*i,hp.y-.001*i,z); o.scale=(1,1,1.25); o.keyframe_insert('location',frame=f0+k)
    for f,v in((1,True),(f0,False),(f0+8,True)): o.hide_render=v; o.keyframe_insert('hide_render',frame=f)
def bubbles():
    bm=bpy.data.materials.new('茶泡'); bm.use_nodes=True; q=bsdf(bm).inputs; q['Base Color'].default_value=(1,.93,.75,1); q['Roughness'].default_value=.05; q['Alpha'].default_value=.38
    for i in range(16):
        o=blob(R.uniform(.0006,.0017)); o.data.materials.clear(); o.data.materials.append(bm); a0=R.uniform(0,6.28); r=R.uniform(.037,.0455) if i<11 else R.uniform(.004,.03); end=R.randint(45,260)
        for f in range(1,end+3,6): a=a0+spin(f)*.8; o.location=(r*math.cos(a),r*math.sin(a),TZ+.0002+level(f)); o.keyframe_insert('location',frame=f)
        o.scale=(1,1,.6); o.keyframe_insert('scale',frame=end-1); o.scale=(0,0,0); o.keyframe_insert('scale',frame=end+1)
bubbles()

def orb(th,r,h): return B+V((r*math.cos(rad(th)),r*math.sin(rad(th)),h))
c0=B+V((0,0,.040)); mach=V((2.24,5.5,1.0)); door=V((1.95,.05,1.0))
near=V((.36,9.52,.90))
def pchip(T_,Y,x):
    n=len(T_); h=[T_[k+1]-T_[k] for k in range(n-1)]; d=[(Y[k+1]-Y[k])/h[k] for k in range(n-1)]; m=[d[0]*.35]
    for k in range(1,n-1): m.append(0 if d[k-1]*d[k]<=0 else 3*(h[k-1]+h[k])/((2*h[k]+h[k-1])/d[k-1]+(h[k]+2*h[k-1])/d[k]))
    m.append(d[-1]*.45); x=max(T_[0],min(T_[-1],x)); k=max(q for q in range(n-1) if T_[q]<=x); u=(x-T_[k])/h[k]
    return (2*u**3-3*u*u+1)*Y[k]+(u**3-2*u*u+u)*h[k]*m[k]+(-2*u**3+3*u*u)*Y[k+1]+(u**3-u*u)*h[k]*m[k+1]

ab=lambda p,b,el: p+V((math.sin(rad(b)),-math.cos(rad(b)),math.tan(rad(el))))*1.5
c1,c2=orb(88,.55,.118),orb(97,.57,.122); b0=B+V((.012,.02,g['rim_z']))
fr=lambda th: B+V((.030*math.cos(rad(th)),.030*math.sin(rad(th)),g['rim_z']))
KEY=[(0,orb(42,.47,.180),B+V((.002,0,.036)),68,12,fr(42)),(2.2,orb(53,.47,.174),B+V((0,0,.037)),68,12,fr(53)),(4.3,orb(64,.48,.162),B+V((0,0,.040)),67,12,fr(64)),(5.6,orb(72,.50,.148),B+V((.008,-.05,.045)),64,10,fr(72)),
     (6.9,orb(80,.53,.140),V((.245,9.92,.835)),58,5,fr(80)),(8.0,orb(88,.55,.190),orb(88,.55,.190)+V((.28,-1.5,.03)),57,3.6,V((.5,9.0,.9))),
     (8.75,V((.15,10.90,1.12)),V((1.30,5.0,1.02)),62,3.2,V((1.2,5.6,1))),(9.6,V((.16,10.82,1.32)),V((1.84,.05,1.12)),80,3.2,door),(12.5,V((.20,10.68,1.38)),V((1.84,.05,1.24)),98,3.2,door)]
TT=[k[0] for k in KEY]; cy=[(math.atan2((k[1]-B).y,(k[1]-B).x)%(2*math.pi),math.hypot((k[1]-B).x,(k[1]-B).y),k[1].z) for k in KEY]; dr=[(k[2]-k[1]) for k in KEY]
AZ=[math.atan2(d.y,d.x) for d in dr]
for k in range(1,len(AZ)):
    while AZ[k]-AZ[k-1]>math.pi: AZ[k]-=2*math.pi
    while AZ[k]-AZ[k-1]<-math.pi: AZ[k]+=2*math.pi
EL=[math.atan2(d.z,math.hypot(d.x,d.y)) for d in dr]; DI=[1/(k[5]-k[1]).dot(d.normalized()) for k,d in zip(KEY,dr)]; CK=[]
for n in range(0,t.n//5+1):
    x=n/6; p_=lambda Y: pchip(TT,Y,x); a,r_,z=[p_([c[q] for c in cy]) for q in range(3)]; p=V((B.x+r_*math.cos(a),B.y+r_*math.sin(a),z)); az,el=p_(AZ),p_(EL); d=V((math.cos(az)*math.cos(el),math.sin(az)*math.cos(el),math.sin(el))); CK.append((x,p,p+d,p_([k[3] for k in KEY]),p_([k[4] for k in KEY]),p+d/p_(DI)))
t.cam(CK,shake=.45); t.camera.data.dof.aperture_ratio=1.33
for i in range(18):
    a=.0035*(1-i/18)**2; t.camera.delta_location=(R.uniform(-a,a),0,R.uniform(-a,a)); t.camera.keyframe_insert('delta_location',frame=SHUT+i)
t.camera.delta_location=(0,0,0); t.camera.keyframe_insert('delta_location',frame=SHUT-1); t.camera.keyframe_insert('delta_location',frame=SHUT+18)

ST=steam14.steam(B+V((.012,0,TZ-.002)),h=.17,w=.055,gain=1.,seed=5,n=t.n,cam=t.camera,fade_keys=[(1,1.25),(45,1),(F(6.2),1),(F(7.8),.1),(t.n,.05)])
BZ=.771
for i,(x,y,z,a) in enumerate(((-.02,9.36,0,.2),(-.03,9.35,.026,.05),(-.22,9.42,0,-.3),(.70,9.36,0,-.12),(.72,9.35,.026,.1),(-.20,9.42,.026,.2),(.90,9.42,0,.5),(-.01,9.34,.052,-.1),(.71,9.37,.052,.3))): X['bundle'](x,y,BZ+z,a,i)
cash.loose(7,area=(.45,.28),seed=4,center=(-.12,9.45),z=BZ); cash.loose(8,area=(.42,.28),seed=9,center=(.80,9.45),z=BZ); cash.rubber(5,area=(1.1,.25),seed=2,center=(.3,9.5)).location.z=BZ
steam14.steam(V((-.37,10.22,.765)),h=.20,w=.018,gain=.8,seed=9,n=t.n,cam=t.camera,name='烟',fade_keys=[(1,1),(F(6.2),1),(F(7.8),.1),(t.n,.1)])
t.dust(B+V((-.5,-1.2,.05)),B+V((.9,.5,.8)),n=220,size=.0005); look.wear(1.0,skip=('茶','瓜子','旧钞','灯','纸条','烟灰','橡皮筋','账条','镜','火柴','计算器','笔','纸巾')); look.haze(.010,box=((-3.9,-.0,.0),(3.9,12.4,2.6)))
t.dust((.6,.3,.4),(2.6,6.5,2.2),n=260,size=.0011,seed=8)
K.T.finish(t.camera)
