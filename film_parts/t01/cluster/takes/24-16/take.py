
import os,sys; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[os.path.dirname(H),os.path.join(H,'..','..','lib')]
import bpy,json,math,random,numpy as np,lib24 as K,tea24,look
from mathutils import Vector as V, Matrix, Quaternion, noise
O=bpy.data.objects; S=bpy.context.scene; F=K.F; rad=math.radians; R=random.Random(2416)
HIT=F(6.4); GO=F(7.6)
B=V((.17,10.37,.735)); TZ=tea24.TZ
t=K.Take('24-16',ev=.6); t.subs()
def bsdf(m): return next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
def sock(s,ks):
    for f,v in ks: s.default_value=v; s.keyframe_insert('default_value',frame=f)
def linear(idb,interp='LINEAR'):
    for fc in K.fcs(idb):
        for k in fc.keyframe_points: k.interpolation=interp
def env(f):
    if f>=HIT: return 0.
    s=f/30; return .55+.30*K.smooth(0,6.2,s)+.35*math.exp(-((s-3.5)/.5)**2)+.30*math.exp(-((s-5.7)/.45)**2)

for n in('12_长木箱','相机','相机_12场','相机_13场','26场_锁上的门外','茶泼了_13场砸桌后','04_门外楼梯'):
    if n in bpy.data.collections: bpy.data.collections[n].hide_render=True
for n in('凳子_客1','凳子_客2','dining_chair_02','翁老板的手机','翁老板的手机_屏'): O[n].hide_render=True
sys.path.append(os.path.join(H,'..','..','parts')); import gaiwan,cash,counter
X=tea24.table(bowl=False)

for i in range(8):
    root=O[f'日光灯{i}']
    for c in root.children:
        if c.type=='LIGHT' and i!=3: c.data=c.data.copy(); c.data.energy=0
        if c.name.startswith('灯管') and '端' not in c.name and i!=3: c.material_slots[0].link='OBJECT'; c.material_slots[0].material=bpy.data.materials['灯管坏']
L3=next(c for c in O['日光灯3'].children if c.type=='LIGHT'); L3.data=L3.data.copy(); L3.data.color=(.70,1,.86); L3.data.energy=34
W=X['warm'].data; e=W.energy
for f in range(1,HIT+1,2): W.energy=e*(1-.10*env(f)*max(0,noise.noise(V((f*.37,2,7)))*2)); W.keyframe_insert('energy',frame=f)
W.energy=e; W.keyframe_insert('energy',frame=HIT+2)
for n in('楼上透下来的光','楼梯口灯'): O[n].data.energy=0
next(n for n in S.world.node_tree.nodes if n.type=='BACKGROUND').inputs[1].default_value*=.06
def light(n,typ,loc,at,en,col,size): l=bpy.data.lights.new(n,typ); l.energy=en; l.color=col; o=bpy.data.objects.new(n,l); S.collection.objects.link(o); o.location=loc; o.rotation_euler=(V(at)-V(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; return o,l
o,l=light('冷边光','AREA',(-1.0,8.9,1.75),(.2,10.2,.78),3.2,(.62,1,.86),0); l.shape='RECTANGLE'; l.size=1.17; l.size_y=.05

BZ=.77; bench=K.dup('不锈钢案板3'); bench.location=(.35,7.62,BZ-.882); bench.rotation_euler=(0,0,0); bench.name='案板_远'
MC=counter.build(seed=4,cable=.35,stack=22,hopper=70,note='4号机'); MC.location=(.47,7.80,BZ+.001); MC.rotation_euler=(0,0,rad(180+9)); counter.run(MC,end=300)
for i,(x,y,z,a) in enumerate(((.90,7.76,0,-.12),(.92,7.75,.026,.1),(.91,7.77,.052,.3),(.10,7.74,0,.15))): X['bundle'](x,y,BZ+.001+z,a,i)
W.spot_size=2.65; W.spot_blend=.75

_pl=gaiwan.pose_lid; gaiwan.pose_lid=lambda *a,**k:'见 lid.json'; g=gaiwan.build(pose='斜搭',level_mm=1.5); gaiwan.pose_lid=_pl; g.location=B; TZ=g['tea_z']; lid=g['lid']; AZ=rad(180+8)
LJ=os.path.join(H,'lid.json')
lid.rotation_mode='QUATERNION'; J=json.load(open(LJ)); print('INFO 盖',J['before'],J['after'],J['hits'])
for f,l,q in J['keys']: lid.location=l; lid.rotation_quaternion=q; lid.keyframe_insert('location',frame=f); lid.keyframe_insert('rotation_quaternion',frame=f)
gaiwan.linear(lid)
LF=J.get('lift') or 260
gaiwan.ripple(g,[(f,.60*env(f)) for f in range(1,HIT,3)]+[(HIT-1,.6*env(HIT-1)),(HIT+3,.30),(HIT+7,.08),(HIT+12,0),(LF-3,0),(LF,.22),(LF+9,.10),(LF+24,0),(300,0)])

fo=next(o for o in g['swirl'].children if '茉莉花' in o.name); me=fo.data; co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)*1000; ce=np.array([(-13.5,8.),(11.,14.5),(5.5,-17.)]); own=((co[:,None,:2]-ce)**2).sum(-1).argmin(1)
import bmesh; bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[v for v in bm.verts if own[v.index]!=0],context='VERTS'); az_=-rad(14)-g['bowl'].rotation_euler.z-g['swirl'].rotation_euler.z; tgt=V((.0285*math.cos(az_),.0285*math.sin(az_),0)); bmesh.ops.translate(bm,verts=bm.verts,vec=tgt-V((-.0135,.008,0))); bm.to_mesh(me); bm.free()
lo=next(o for o in g['swirl'].children if '浮叶' in o.name)
for a_ in(1.9,3.7): c=lo.copy(); S.collection.objects.link(c); c.name='盖碗_浮叶又'; c.delta_rotation_euler.z=a_
sw=g['swirl']; a0=sw.rotation_euler.z
for f in range(1,HIT+15,2): u=min(f,HIT-8)+min(8,max(0,f-HIT+8)*.4); sw.rotation_euler.z=a0-.0016*u; sw.keyframe_insert('rotation_euler',index=2,frame=f)
gaiwan.linear(sw)

def steam16(at,w,h,n):
    g=tea24.G('茶_热气'); g.N.remove(bsdf(g.m)); sp=g.n('SeparateXYZ'); g.L.new(g.tc.outputs['UV'],sp.inputs[0]); u,v=sp.outputs[0],sp.outputs[1]; oi=g.n('ObjectInfo'); rd=g.ma('MULTIPLY',oi.outputs['Random'],37.); tm=g.n('Value'); d=tm.outputs[0].driver_add('default_value').driver; d.expression='frame/30'
    X_=g.ma('MULTIPLY',g.ma('SUBTRACT',u,.5),w*100); Y_=g.ma('SUBTRACT',g.ma('MULTIPLY',v,h*100),g.ma('MULTIPLY',tm.outputs[0],5.5))
    def nz(sx,sy,k,det=2,sp_=.25):
        c=g.n('CombineXYZ'); g.put(g.ma('MULTIPLY',X_,sx),c.inputs[0]); g.put(g.ma('MULTIPLY',Y_,sy),c.inputs[1]); g.put(g.ma('ADD',g.ma('ADD',rd,k),g.ma('MULTIPLY',tm.outputs[0],sp_)),c.inputs[2]); q=g.n('TexNoise'); q.inputs['Scale'].default_value=1; q.inputs['Detail'].default_value=det; g.L.new(c.outputs[0],q.inputs['Vector']); return g.ma('SUBTRACT',q.outputs[0],.5)
    up=g.ma('POWER',v,.8); X0=X_; bend=g.ma('ADD',g.ma('MULTIPLY',nz(.10,.30,1.),g.ma('MULTIPLY',up,13.)),g.ma('MULTIPLY',nz(.5,.75,5.),g.ma('MULTIPLY',up,4.5))); X_=g.ma('DIVIDE',g.ma('ADD',X_,bend),g.ma('ADD',.55,g.ma('MULTIPLY',v,1.5)))
    Y_=g.ma('ADD',Y_,g.ma('MULTIPLY',nz(.6,.5,9.),g.ma('MULTIPLY',up,4.))); fil=nz(.85,.22,3.,3,.18); f1=g.ramp(g.ma('ABSOLUTE',fil),.075,.0); soft=g.ramp(nz(.55,.30,6.,3),-.02,.22); brk=g.ramp(nz(.35,.42,8.,2,.1),-.12,.12)
    env_=g.ma('MULTIPLY',g.ramp(g.ma('ABSOLUTE',X_),2.1,.3),g.ma('MULTIPLY',g.ramp(v,.0,.10),g.ma('POWER',g.ma('SUBTRACT',1.,v),1.5))); edge=g.ma('MULTIPLY',g.ramp(u,0.,.12),g.ramp(u,1.,.88)); den=g.ma('MULTIPLY',g.ma('MULTIPLY',g.ma('ADD',g.ma('MULTIPLY',f1,.55),g.ma('MULTIPLY',soft,.45)),brk),g.ma('MULTIPLY',env_,edge)); st=g.n('Value'); a_=g.ma('MULTIPLY',den,st.outputs[0],clamp=True)
    df=g.n('BsdfDiffuse'); tl=g.n('BsdfTranslucent'); ad=g.n('AddShader'); tr=g.n('BsdfTransparent'); mx=g.n('MixShader'); g.L.new(df.outputs[0],ad.inputs[0]); g.L.new(tl.outputs[0],ad.inputs[1]); g.L.new(a_,mx.inputs[0]); g.L.new(tr.outputs[0],mx.inputs[1]); g.L.new(ad.outputs[0],mx.inputs[2]); g.L.new(mx.outputs[0],g.out.inputs[0])
    for i in range(n):
        me=bpy.data.meshes.new('热气'); me.from_pydata([(-w/2,0,0),(w/2,0,0),(w/2,0,h),(-w/2,0,h)],[],[(0,1,2,3)]); uv=me.uv_layers.new(); [setattr(uv.data[k],'uv',c) for k,c in enumerate(((0,0),(1,0),(1,1),(0,1)))]; me.materials.append(g.m); o=bpy.data.objects.new('热气',me); S.collection.objects.link(o); o.location=V(at)+V(((i-1)*.008,(i-1)*.012,0)); o.visible_shadow=False; o.visible_glossy=False; o.scale.x=1 if i%2 else -1
        for f,h_ in((1,False),): o.hide_render=h_; o.keyframe_insert('hide_render',frame=f)
    return g,st
sg,sv=steam16(B+V((.022,0,TZ+.001)),.16,.17,3); sock(sv.outputs[0],[(1,.42),(HIT,.42),(HIT+30,.16),(300,.16)])

def age(name,rim,ring):
    ob=next(o for o in g.children_recursive if name in o.name); m=ob.data.materials[0]; h=tea24.G.__new__(tea24.G); h.m=m; h.N=m.node_tree.nodes; h.L=m.node_tree.links; h.tc=h.n('TexCoord'); P=next(n for n in h.N if n.type=='BSDF_PRINCIPLED').inputs
    sp=h.n('SeparateXYZ'); h.L.new(h.tc.outputs['Object'],sp.inputs[0]); z=sp.outputs[2]; big,fine=h.noise(70,5,.65,.8),h.noise(420,5,.7,.6); run=h.ramp(h.noise(150,3,.5,0,None,(1,1,.07)),.60,.72)
    k=h.ma('MULTIPLY',h.ma('MULTIPLY',h.ramp(z,rim-ring,rim-.0004),h.ramp(fine,.32,.62,.25,1.)),h.ramp(big,.36,.62,.10,.62)); k=h.ma('MAXIMUM',k,h.ma('MULTIPLY',h.ma('MULTIPLY',run,h.ramp(z,rim-.030,rim-.002)),.26)); k=h.ma('MAXIMUM',k,h.ma('MULTIPLY',h.ramp(h.noise(23,4,.6,1.),.55,.75),.10))
    c0=P['Base Color'].links[0].from_socket if P['Base Color'].is_linked else tuple(P['Base Color'].default_value)[:3]; c=h.mix(k,c0,h.mix(h.ramp(k,.1,.6),(.62,.40,.19),(.27,.115,.030))); h.L.new(c,P['Base Color'])
    scr=0.
    for sx,rot in(((1,30,1),.5),((26,1,1),1.1),((1,1,24),2.)): q=h.n('Mapping'); q.inputs['Rotation'].default_value=(rot,rot*.6,rot*1.7); h.L.new(h.tc.outputs['Object'],q.inputs[0]); scr=h.ma('ADD',scr,h.ma('MULTIPLY',h.ramp(h.noise(60,2,.5,.2,q.outputs[0],sx),.655,.68),h.ramp(big,.42,.6)))
    fp=0.
    for x_,y_,z_,s_ in((.030,.022,.016,1.),(.020,.036,.006,.9),(-.018,.030,.012,1.1),(.040,.004,.030,1.),(.012,.044,.034,.9)):
        q=h.n('VectorMath'); q.operation='SUBTRACT'; h.L.new(h.tc.outputs['Object'],q.inputs[0]); q.inputs[1].default_value=(x_,y_,z_); l=h.n('VectorMath'); l.operation='LENGTH'; h.L.new(q.outputs[0],l.inputs[0]); d=h.ma('ADD',l.outputs['Value'],h.ma('MULTIPLY',h.ma('SUBTRACT',h.noise(110,2),.5),.004)); fp=h.ma('MAXIMUM',fp,h.ma('MULTIPLY',h.ma('MULTIPLY',h.ramp(d,.0072*s_,.0045*s_),h.ma('ADD',.45,h.ma('MULTIPLY',h.ma('SINE',h.ma('MULTIPLY',d,2*math.pi/.00052)),.55))),h.ramp(fine,.3,.6,.3,1.)))
    s_=P['Coat Roughness']; r0=s_.links[0].from_socket if s_.is_linked else s_.default_value; h.L.new(h.ma('ADD',r0,h.ma('ADD',h.ma('MULTIPLY',scr,.16),h.ma('ADD',h.ma('MULTIPLY',fp,.24),h.ma('MULTIPLY',k,.25))),clamp=True),s_)
age('碗胎',.0487,.0042); age('盖胎',.0012,.0040)
try:
    A_=gaiwan._arcs()['lid']; lp=A_['lip']; DR=[]
    for th,s0,r in((1.15,5.,1.15),(1.75,3.2,.9),(2.35,7.5,.75),(.7,2.6,.8),(2.9,4.2,1.),(1.48,12.,.6)):
        ss=[s0]+[s0+r*1.5+j*r*.95 for j in range(7)]; p,nn=gaiwan.on_surface('lid',np.array([lp+x for x in ss]),np.array([th+.02*math.sin(j*1.3) for j in range(8)])); nn=nn*np.where(nn[:,2:]<0,-1,1); DR+=[(p[j],nn[j],r if j==0 else r*(.46-.04*j),.40) for j in range(8) if j<5 or j%2]
    gaiwan.drops('盖碗_盖外水珠',DR,next(m for m in bpy.data.materials if m.name.startswith('盖碗_水珠')),lid)
except Exception as ex: print('INFO 盖外水珠没做成',repr(ex))

CV=J['crev']; RB=np.random.default_rng(16); an=[c[0] for c in CV]; seg=[[]]
for c in CV:
    if seg[-1] and c[0]-seg[-1][-1][0]>4: seg.append([])
    seg[-1].append(c)
fm=tea24.G('茶_缝里的茶垢'); fm.p['Base Color'].default_value=(.045,.018,.006,1); fm.p['Roughness'].default_value=.16
for q in seg:
    if len(q)<3: continue
    c=bpy.data.curves.new('暗缝','CURVE'); c.dimensions='3D'; c.bevel_depth=.00022; sp=c.splines.new('POLY'); sp.points.add(len(q)-1)
    for i,(p_,k) in enumerate(zip(sp.points,q)): p_.co=(k[1]*.001,k[2]*.001,k[3]*.001,1); p_.radius=(.35+.65*math.sin(math.pi*(i+.5)/len(q)))*(.7+.6*RB.random())
    c.materials.append(fm.m); o=bpy.data.objects.new('暗缝',c); S.collection.objects.link(o); o.parent=g['bowl']
Ab=gaiwan._arcs()['bowl']['lip']; n=64; th=np.radians(RB.choice(an,n)+RB.normal(0,3.5,n)); p,nn=gaiwan.on_surface('bowl',Ab+RB.normal(0,1.1,n),th); p0,n0=gaiwan.on_surface('bowl',np.array([Ab]),np.array([0.])); nn=nn*np.sign(n0[0,2] or 1); gaiwan.drops('盖碗_沿上凝珠',[(p[i],nn[i],float(.16+.42*RB.random()**2.5),.42) for i in range(n)],next(m for m in bpy.data.materials if m.name.startswith('盖碗_水珠')),g['bowl'])

b0=B+V((.026,.030,g['rim_z'])); LN=58; LK=lambda x,z:B+V((x,-.02,z))
t.cam([(0,(.075,11.000,.935),LK(.018,.036),LN,6,b0),(3.2,(.079,10.960,.929),LK(.019,.039),LN,6,b0),(6.4,(.083,10.914,.922),LK(.0205,.043),LN,6,b0),(8.2,(.0855,10.888,.9185),LK(.0195,.046),LN,6,b0),(10,(.089,10.858,.914),LK(.0175,.048),LN,6,b0)],shake=.35)
look.wear(1.0,skip=('茶桌_','茶','瓜子','旧钞','灯','纸条','烟灰','橡皮筋','账条','镜','火柴','计算器','笔','纸巾'))
look.haze(.010,box=((-2.5,4.5,.02),(2.9,11.9,2.25)))
K.T.finish(t.camera)
