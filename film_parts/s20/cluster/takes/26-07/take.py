"""render script"""
import sys,os; ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..')); sys.path.insert(0,os.path.join(ROOT,'cluster/lib')); import text3d as T, s26 as H, look
import bpy,bmesh,math,random
from mathutils import Vector,Matrix,Quaternion,Euler,noise
N=480; sc=H.setup(N); O=bpy.data.objects; R=random.Random(2607); V=Vector; rad=math.radians
PROPS=os.path.join(ROOT,'cluster/props')
def link(o): sc.collection.objects.link(o); return o
def N1(f,s,k): return noise.noise(V((f*s,k*3.71,k*1.3)))
def prop(name):
    """render script"""
    p=os.path.join(PROPS,name+'.blend')
    if not os.path.exists(p): return None
    with bpy.data.libraries.load(p) as (a,b): b.collections=[name]
    c=b.collections[0]; sc.collection.children.link(c); return c
def mat(n,col,rough=.4,metal=0,coat=0,**k):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF'].inputs; b['Base Color'].default_value=(*col,1); b['Roughness'].default_value=rough; b['Metallic'].default_value=metal; b['Coat Weight'].default_value=coat
    for a,v in k.items(): b[a.replace('_',' ')].default_value=v
    return m
def lathe(n,prof,m,loc=(0,0,0),seg=64,parent=None):
    b=bmesh.new(); rows=[]
    for r,z in prof: rows.append([b.verts.new((r*math.cos(2*math.pi*i/seg),r*math.sin(2*math.pi*i/seg),z)) for i in range(seg)])
    for a,c in zip(rows,rows[1:]):
        for i in range(seg): b.faces.new((a[i],a[(i+1)%seg],c[(i+1)%seg],c[i])).smooth=True
    me=bpy.data.meshes.new(n); b.to_mesh(me); b.free(); me.materials.append(m); o=link(O.new(n,me)); o.location=loc; o.parent=parent; return o

DOOR=20; OPEN=54; SHUT=112; FALL=383; GATHER=196

TOP=.752; D=V((-1.36,1.30,TOP+.050)); DOORMID=V((1.75,.12,1.2)); VD=(V((DOORMID.x,DOORMID.y,0))-V((D.x,D.y,0))).normalized(); RT=V((VD.y,-VD.x,0))

H.hide('公共汽车','站位','垃圾桶','胶条','甲油5.029','甲油8.028','甲油16.031','甲油18.034',col=False)
ch=O['客人椅']; bpy.context.view_layer.update()
def wbb(o): P=[c.matrix_world@V(q) for c in [o]+list(o.children_recursive) if c.type=='MESH' for q in c.bound_box]; return V([min(p[i] for p in P) for i in range(3)]),V([max(p[i] for p in P) for i in range(3)])
ch.rotation_euler[2]+=rad(22); bpy.context.view_layer.update(); a_,b_=wbb(ch); ch.location+=V((-.72-(a_.x+b_.x)/2,1.06-(a_.y+b_.y)/2,0))
for c in [ch]+list(ch.children_recursive):
    for m in (c.data.materials if c.type=='MESH' else ()):
        for n in (m.node_tree.nodes if m and m.use_nodes else ()):
            if n.type=='BSDF_PRINCIPLED' and not n.inputs['Metallic'].is_linked and n.inputs['Metallic'].default_value>.5 and not n.inputs['Roughness'].is_linked: n.inputs['Roughness'].default_value=.24
for o in O:
    if o.name.startswith('盆栽'): o.hide_render=o.hide_viewport=True

for o in O:
    if any(k in c.name for c in o.users_collection for k in('楼_对面','停的车','馅饼车','街两头','街具')): o.visible_shadow=False
sun=O['日_午后']; sun.animation_data_clear(); sun.rotation_mode='XYZ'; SD=V((-.72,.556,-.411)); sun.rotation_euler=SD.to_track_quat('-Z','Y').to_euler(); sun.data.angle=rad(.45); sun.data.color=(1.0,.76,.46)
H.key(sun.data,'energy',[(1,8),(56,16),(80,34),(118,34),(134,14),(210,3.0),(300,1.2),(394,1.0),(480,1.6)])

far=bpy.data.collections.new('街对面受光')
for o in O:
    if o.type=='MESH' and any(k in c.name for c in o.users_collection for k in('楼_对面','停的车','街两头','馅饼车')): far.objects.link(o)
s2=H.light('对街的太阳','SUN',(0,0,5),to=(-7,-5,2.6),energy=24,color=(1,.62,.30)); s2.data.angle=rad(.6); s2.light_linking.receiver_collection=far; H.key(s2.data,'energy',[(1,48),(130,18),(250,.7),(N,.7)])
H.key(O['店顶光'].data,'color',[(1,(1,.80,.55)),(50,(1,.80,.55)),(92,(.66,.84,1))]); H.key(O['店顶光'].data,'energy',[(1,55),(60,30),(88,13),(130,7),(200,1.4),(N,1.4)])
off=mat('灭的灯盘',(.35,.35,.33),.5); pm=bpy.data.materials['店灯盘']; ge=[n for n in pm.node_tree.nodes if n.type=='EMISSION'][0]; ge.inputs['Color'].default_value=(1,.92,.80,1); pe=ge.inputs['Strength']
for n in('灯盘','灯盘.001','灯盘.003'): O[n].material_slots[0].link='OBJECT'; O[n].material_slots[0].material=off
for f in range(1,N+1,2): pe.default_value=H.mono([(1,4.0),(80,3.2),(150,1.0),(N,.6)],f)*(1+.05*N1(f,.9,3)-(.4 if f in(247,249,341) else 0)); pe.keyframe_insert('default_value',frame=f)
gm=bpy.data.materials['橱窗玻璃']
for n in gm.node_tree.nodes:
    if n.type=='BSDF_TRANSPARENT': n.inputs['Color'].default_value=(.70,.67,.60,1)
    if n.type=='FRESNEL': n.inputs['IOR'].default_value=1.9

END=D-VD*.090
cam=H.camera(N,
 pos=[(1,(1.30,-1.92,1.42)),(DOOR,(1.40,-1.62,1.42)),(42,(1.58,-1.02,1.42)),(62,(1.76,-.12,1.42)),(82,(1.72,.86,1.42)),(95,(1.56,1.18,1.42)),(110,(1.30,1.38,1.40)),(138,(.10,1.90,1.22)),(168,(-.94,2.00,1.05)),(204,(-1.36,1.76,.90)),(244,(-1.475,1.47,.808)),(296,END+V((-.010,.012,-.009))),(368,END+V((.006,.001,-.012))),(383,END+V((-.004,.005,-.014))),(398,END+V((-.030,.012,-.021))),(410,END+V((-.042,.017,-.014))),(442,END+V((-.055,.022,.006))),(N,END+V((-.066,.028,.014)))],
 look=[(1,(1.60,.06,1.57)),(DOOR,(1.67,.10,1.57)),(36,(1.50,.95,1.33)),(50,(1.14,1.25,1.08)),(64,(.66,1.38,.74)),(79,(.35,1.50,.60)),(95,(-.10,1.52,.42)),(112,(-.55,1.42,.32)),(126,(-1.0,1.32,.55)),(142,(-1.28,1.33,.765)),(172,D),(234,D+RT*.008),(300,D+V((.0,.0,-.0002))),(345,D+V((0,0,-.0012))),(360,D+V((0,0,-.0026))),(375,D+V((0,0,-.0062))),(383,D+V((0,0,-.0115))),(387,D+V((0,0,-.0165))),(390,D+V((0,0,-.0210))),(394,D+V((0,0,-.0285))),(398,D+V((0,0,-.0370))),(402,D+V((0,0,-.0405))),(412,D+V((0,0,-.0415))),(N,D+V((0,0,-.042)))],
 lens=[(1,35),(DOOR,36),(66,34),(112,34),(150,60),(190,85),(240,100),(396,100),(440,92),(N,94)],focus=1,fstop=8,shake=.8,seed=7,name='CAM_26_07')

hinge=O['门铰链']; hinge.animation_data_clear(); hinge.rotation_mode='XYZ'; hinge.rotation_euler=(0,0,0)
sg=O['营业']; bpy.context.view_layer.update(); hm=Matrix.Translation(hinge.matrix_world.translation)
if sg.parent!=hinge: sg.parent=hinge; sg.matrix_parent_inverse=hm.inverted()
for f in range(1,N+1): hinge.rotation_euler[2]=rad(H.mono([(1,0),(DOOR,0),(26,6),(33,16),(OPEN,76),(62,80),(85,79),(95,60),(104,27),(109,8),(SHUT,0),(N,0)],f)); hinge.keyframe_insert('rotation_euler',index=2,frame=f)
H.linear(hinge)
def damp(t,a,tau,per,ph=0): return a*math.exp(-t/tau)*math.sin(2*math.pi*t/per+ph) if t>0 else 0

hp=bpy.data.materials.new('玻璃的脏'); hp.use_nodes=True; nt=hp.node_tree; nt.nodes.clear(); im=nt.nodes.new('ShaderNodeTexImage'); im.image=bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'glass_dirt.png')); im.image.colorspace_settings.name='Non-Color'
df=nt.nodes.new('ShaderNodeBsdfDiffuse'); df.inputs[0].default_value=(.9,.84,.74,1); tl=nt.nodes.new('ShaderNodeBsdfTranslucent'); tl.inputs[0].default_value=(.9,.84,.74,1); ad=nt.nodes.new('ShaderNodeMixShader'); tr=nt.nodes.new('ShaderNodeBsdfTransparent'); mx=nt.nodes.new('ShaderNodeMixShader'); mm=nt.nodes.new('ShaderNodeMath'); mm.operation='MULTIPLY'; mm.inputs[1].default_value=.22; ou=nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(df.outputs[0],ad.inputs[1]); nt.links.new(tl.outputs[0],ad.inputs[2]); nt.links.new(im.outputs[0],mm.inputs[0]); nt.links.new(mm.outputs[0],mx.inputs[0]); nt.links.new(tr.outputs[0],mx.inputs[1]); nt.links.new(ad.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],ou.inputs[0])
me=bpy.data.meshes.new('玻璃的脏'); me.from_pydata([(.05,-.022,.22),(.95,-.022,.22),(.95,-.022,2.02),(.05,-.022,2.02)],[],[(0,1,2,3)]); uv=me.uv_layers.new()
for i,c in enumerate(((0,0),(1,0),(1,1),(0,1))): uv.data[i].uv=c
me.materials.append(hp); o=link(O.new('玻璃的脏',me)); o.parent=hinge; o.visible_shadow=False

sg.visible_shadow=False
me=bpy.data.meshes.new('窗下遮光'); me.from_pydata([(-3,-.045,0),(1.22,-.045,0),(1.22,-.045,2.6),(-3,-.045,2.6)],[],[(0,1,2,3)]); me.materials.append(mat('遮光',(0,0,0))); w_=link(O.new('窗下遮光',me))
for a in('camera','diffuse','glossy','transmission','volume_scatter'): setattr(w_,'visible_'+a,False)

O['门铃'].hide_render=O['门铃'].hide_viewport=True
brass=mat('旧黄铜',(.68,.44,.15),.22,1); BP=V((.44,-.02,2.01))
cu=bpy.data.curves.new('铃架','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.0032; cu.extrude=.0; s=cu.splines.new('NURBS'); pts=[(0,.075,.02),(0,.10,.045),(0,.155,.05),(0,.175,.03),(0,.165,.005)]; s.points.add(4); s.use_endpoint_u=True; s.order_u=3
for q,c in zip(s.points,pts): q.co=(*c,1)
cu.materials.append(brass); fr=link(O.new('铃架',cu)); fr.parent=hinge; fr.location=BP
bj=link(O.new('铜铃摆',None)); bj.parent=hinge; bj.location=BP+V((0,.165,.002))
prof=[(.0005,.002),(.006,.0015),(.010,-.001),(.0125,-.006),(.0145,-.016),(.0165,-.027),(.0200,-.036),(.0255,-.0425),(.0268,-.0445),(.0262,-.0455),(.0240,-.0440),(.0185,-.036),(.0150,-.026),(.0130,-.014),(.0100,-.005),(.0005,-.003)]
k=1.7; o=lathe('小铜铃',[(a*k,b*k) for a,b in prof],brass,parent=bj); cl=lathe('铃舌',[(.0007,-.004),(.0007,-.066),(.0056,-.070),(.0078,-.077),(.0056,-.084),(.0004,-.086)],brass,parent=bj,seg=24)
bl=H.light('铃上的光','SPOT',(.62,.55,1.55),energy=40,size=.03,color=(1,.74,.42)); bl.parent=hinge; bl.location=(.72,.52,1.62); bl.rotation_mode='QUATERNION'; bl.rotation_quaternion=(BP+V((0,.165,-.03))-V(bl.location)).to_track_quat('-Z','Y'); bl.data.spot_size=rad(24)
def swing(f): return damp(f-DOOR,26,24,9.5)+damp(f-OPEN,12,26,9.5)+damp(f-SHUT,24,66,9.5)
for f in range(1,N+1):
    bj.rotation_euler=(rad(swing(f)),rad(.4*damp(f-SHUT,14,52,8.3)+.4*damp(f-DOOR,16,24,8.3)),0); bj.keyframe_insert('rotation_euler',frame=f); cl.rotation_euler=(rad(-1.3*swing(f)),0,0); cl.keyframe_insert('rotation_euler',frame=f)

gl=H.light('铃的反光','SPOT',(1.72,.30,1.98),energy=1,size=.004,color=(1,.72,.34)); gl.data.spot_size=rad(1.15); gl.data.spot_blend=.55; gl.rotation_mode='QUATERNION'; G0=D+VD*.075+RT*.022-V((0,0,.05))
for f in range(118,N+1): gl.rotation_quaternion=(G0+RT*.0045*swing(f)+VD*.0022*damp(f-SHUT,24,66,8.3,1)-gl.location).to_track_quat('-Z','Y'); gl.keyframe_insert('rotation_quaternion',frame=f)
H.key(gl.data,'energy',[(1,0),(150,0),(185,170),(395,120),(N,120)])

for n in('OPEN','OPEN壳'): O[n].location+=V((2.93,0,-.62))
bpy.context.view_layer.update(); a_,b_=wbb(O['OPEN']); OC=(a_+b_)/2; OW,OH=b_.x-a_.x,b_.z-a_.z; OY=min(a_.y,wbb(O['OPEN壳'])[0].y)-.016; print('PV OPEN',tuple(round(x,3) for x in a_),tuple(round(x,3) for x in b_)); O['OPEN'].hide_render=O['OPEN'].hide_viewport=True
def tube(n,pts,m,rad_,cyc=False):
    cu=bpy.data.curves.new(n,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=rad_; cu.bevel_resolution=4; cu.use_fill_caps=True; q=cu.splines.new('POLY'); q.points.add(len(pts)-1); q.use_cyclic_u=cyc; q.use_smooth=True
    for a,b in zip(q.points,pts): a.co=(*b,1)
    cu.materials.append(m); return link(O.new(n,cu))
def fil(P,rr,cyc=False):
    o=[]; n=len(P)
    for i in range(n):
        if not cyc and i in(0,n-1): o.append(V(P[i])); continue
        p=V(P[i]); a=(V(P[i-1])-p); b=(V(P[(i+1)%n])-p); d=min(rr,a.length*.48,b.length*.48); a=p+a.normalized()*d; b=p+b.normalized()*d
        o+=[a*(1-t)**2+p*2*t*(1-t)+b*t*t for t in(k/7 for k in range(8))]
    return o
def nm(n,c,st): m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF'].inputs; b['Base Color'].default_value=(.8,.8,.8,1); b['Roughness'].default_value=.05; b['Emission Color'].default_value=(*c,1); b['Emission Strength'].default_value=st; return m
red=nm('霓虹_红',(1,.10,.06),7); blu=nm('霓虹_蓝',(.08,.22,1),7); blk=mat('灯管黑头',(.015,.013,.012),.35); clr=mat('灯管卡子',(.55,.55,.52),.2)
PX=lambda x,z,dy=0: (OC.x+x,OY+dy,OC.z+z); hw,hh=OW*.44,OH*.40; tr_=max(.0045,OH*.028)
tube('霓虹框',fil([PX(-hw,-hh),PX(hw,-hh),PX(hw,hh),PX(-hw,hh)],hh*.55,True),blu,tr_,True)
lw,lh=hw*.30,hh*.55; gp=hw*.42
G=dict(O=[[(-.5,-.2),(-.5,1),(.5,1),(.5,-1),(-.5,-1),(-.5,-.35)]],P=[[(-.5,-1),(-.5,1),(.5,1),(.5,-.05),(-.38,-.05)]],E=[[(.5,1),(-.5,1),(-.5,-1),(.5,-1)],[(-.40,.02),(.36,.02)]],N=[[(-.5,-1),(-.5,1),(.5,-1),(.5,1)]])
for i,c in enumerate('OPEN'):
    for P in G[c]:
        Q=[PX((i-1.5)*gp+x*lw,z*lh) for x,z in P]; pt=fil(Q,lw*(.42 if c!='N' else .16)); tube('霓虹_'+c,pt,red,tr_)
        for a,b in((pt[0],pt[1]),(pt[-1],pt[-2])):
            d=(V(b)-V(a)).normalized(); tube('管头',[V(a)-d*.002,V(a)+d*.011],blk,tr_*1.25); tube('管头',[V(a),V(a)+V((0,.016,0))],blk,tr_*.9)
        for k in(len(pt)//3,2*len(pt)//3): tube('卡子',[V(pt[k])+V((0,-tr_*.6,0)),V(pt[k])+V((0,.015,0))],clr,tr_*.42)
wx=[V(PX(hw*1.02,-hh*1.1,.01)),V(PX(hw*1.06,-hh*1.5,.012)),V(PX(hw*1.0,-hh*2.2,.013)),V(PX(hw*1.05,-hh*3.2,.013))]; tube('灯的电线',fil(wx,.05),blk,.0028)
for x,c in((.20,(1,.12,.08)),(hw*1.0,(.10,.25,1))): l=H.light('OPEN的光','POINT',PX(x,0,-.05),energy=.35,size=.03,color=c); l.visible_camera=False

for n in('美甲桌_1','纸巾','纸巾盒'): O[n].hide_render=O[n].hide_viewport=True
SKY=(.012,.20,.74)
tab=prop('nail_clutter'); drop=prop('polish_drop'); bpy.context.view_layer.update()
def place(c,M):
    for o in c.all_objects:
        if o.parent is None: o.matrix_world=M@o.matrix_world
place(tab,Matrix.Translation((-1.42,1.35,TOP)))
BO=D-RT*.047; BO.z=TOP+.0004; ROT=Matrix((( RT.x,VD.x,0,BO.x),(RT.y,VD.y,0,BO.y),(0,0,1,BO.z),(0,0,0,1)))
place(drop,ROT); sys.path.insert(0,PROPS); import polish_drop_anim as PD
lm=bpy.data.materials['lacquer_wet'].node_tree.nodes
for n in lm:
    if n.type=='BSDF_PRINCIPLED': n.inputs['Base Color'].default_value=(.028,.26,.86,1)
    if n.type=='BSDF_REFRACTION': n.inputs[0].default_value=(.06,.38,.95,1)
EV=PD.animate(GATHER,FALL,N-6,slow=10,ease=.08,within=drop)
bpy.context.view_layer.update();
for c in(O.get('bristles') or next((o for o in drop.all_objects if o.name.startswith('bristles')),None),):
    if c:
        cu=c.data; cu.bevel_depth*=.55; L_=[[p.co.copy() for p in q.points] for q in cu.splines]; rr=[q.points[0].radius for q in cu.splines]
        for i in range(len(L_)):
            for j in(8,13):
                k_=(i+j)%len(L_)
                if len(L_[i])!=len(L_[k_]): continue
                q=cu.splines.new('POLY'); q.points.add(len(L_[i])-1); q.use_smooth=True
                for m_,(a,b) in enumerate(zip(L_[i],L_[k_])): q.points[m_].co=(a+b)*.5; q.points[m_].radius=rr[i]
        h_=mat('裹着甲油的刷毛',(.012,.10,.42),.16,coat=1,Subsurface_Weight=.5,Subsurface_Scale=.0002); cu.materials.clear(); cu.materials.append(h_)
        for q in cu.splines:
            if R.random()<.16:
                a,b=q.points[-2].co.copy(),q.points[-1].co.copy(); d=(b-a).normalized()*R.uniform(.0002,.0008); d.w=0; q.points[-1].co=b+d
            if R.random()<.05:
                n_=len(q.points); k1,k2=R.uniform(-.0005,.0005),R.uniform(-.0001,.0006)
                for m_ in range(n_): t_=(m_/(n_-1))**2; q.points[m_].co.y+=k1*t_; q.points[m_].co.z+=k2*t_
        xs=[p.co.x for q in cu.splines for p in q.points]; X0,X1=min(xs),max(xs)
        cm=bpy.data.materials['lacquer_wet'].copy(); cm.name='甲油_裹在毛上'; nt=cm.node_tree; out=[n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'][0]; src=out.inputs[0].links[0].from_socket
        tc=nt.nodes.new('ShaderNodeTexCoord'); sx=nt.nodes.new('ShaderNodeSeparateXYZ'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(260,2600,2600); nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=1; nz.inputs['Detail'].default_value=4
        ad=nt.nodes.new('ShaderNodeMath'); ad.operation='MULTIPLY_ADD'; ad.inputs[1].default_value=(X1-X0)*.62; mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value=X0+(X1-X0)*.66; mr.inputs[2].default_value=X0+(X1-X0)*.76; tr=nt.nodes.new('ShaderNodeBsdfTransparent'); mx=nt.nodes.new('ShaderNodeMixShader'); L=nt.links.new
        L(tc.outputs['Object'],sx.inputs[0]); L(tc.outputs['Object'],mp.inputs[0]); L(mp.outputs[0],nz.inputs['Vector']); L(nz.outputs[0],ad.inputs[0]); L(sx.outputs[0],ad.inputs[2]); L(ad.outputs[0],mr.inputs[0]); L(mr.outputs[0],mx.inputs[0]); L(tr.outputs[0],mx.inputs[1]); L(src,mx.inputs[2]); L(mx.outputs[0],out.inputs[0])
        for o in drop.all_objects:
            if o.name.startswith(('drop_hang','drop_retract')): o.data.materials[0]=cm
        print('PV 刷毛',len(cu.splines),round(X0*1000,1),round(X1*1000,1))
cp=bpy.data.materials.get('cap_black_pp')
if cp:
    b=cp.node_tree.nodes['Principled BSDF']; bi=b.inputs['Base Color']
    for l in list(bi.links): cp.node_tree.links.remove(l)
    bi.default_value=(.010,.010,.013,1); b.inputs['Specular IOR Level'].default_value=.3
bulb=O['台灯_灯泡'].matrix_world if '台灯_灯泡' in O else None

lamp=H.light('桌灯光','SPOT',(0,0,0),energy=1,size=.022,color=(1,.72,.46)); lamp.data.spot_size=rad(125); lamp.data.spot_blend=.6
if bulb: lamp.matrix_world=bulb
else: lamp.location=D+VD*.2+RT*.14+V((0,0,.24)); lamp.rotation_euler=(D-lamp.location).to_track_quat('-Z','Y').to_euler()
for f in range(1,N+1,3): lamp.data.energy=4.4*(1+.025*N1(f,.8,8)); lamp.data.keyframe_insert('energy',frame=f)
rim=H.light('后缘','AREA',D+VD*.17+RT*.17+V((0,0,.075)),to=D+V((0,0,-.004)),energy=.10,size=.04,size_y=.07,color=(1,.66,.36)); rim.visible_glossy=True
win=H.light('窗光','AREA',D+VD*1.4-RT*.75+V((0,0,.45)),to=D,energy=1.1,size=.5,size_y=.7,color=(.62,.80,1.0))

kd=bpy.data.collections.new('受光_甲油和桌面'); kb=bpy.data.collections.new('受光_后头的瓶子'); kr=bpy.data.collections.new('受光_只有甲油')
for o in drop.all_objects:
    if o.type in('MESH','CURVE'): kd.objects.link(o); kr.objects.link(o)
for o in tab.all_objects:
    if o.type in('MESH','CURVE'): (kd if max(o.dimensions.x,o.dimensions.y)>.45 or '台灯' in o.name else kb).objects.link(o)
lamp.light_linking.receiver_collection=kd; rim.light_linking.receiver_collection=kr; win.light_linking.receiver_collection=kd
l2=H.light('桌灯光_瓶子','SPOT',(0,0,0),energy=.55,size=.012,color=(1,.50,.24)); l2.data.spot_size=rad(125); l2.data.spot_blend=.6; l2.matrix_world=lamp.matrix_world.copy(); l2.light_linking.receiver_collection=kb

def glow(n,col,st,quads):
    m=bpy.data.materials.new(n); m.use_nodes=True; nn=m.node_tree.nodes; nn.clear(); e=nn.new('ShaderNodeEmission'); e.inputs[0].default_value=(*col,1); e.inputs[1].default_value=st; u=nn.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(e.outputs[0],u.inputs[0])
    me=bpy.data.meshes.new(n); me.from_pydata([v for q in quads for v in q],[],[tuple(range(sum(len(z) for z in quads[:i]),sum(len(z) for z in quads[:i+1]))) for i in range(len(quads))]); me.materials.append(m); o=link(O.new(n,me)); o.visible_shadow=False; return o,e
def card(c,w,h,n):
    z=(D-c).normalized(); x=z.cross(V((0,0,1))).normalized(); y=x.cross(z); g=.10
    return [[c+x*w*((i+a)/n-.5)+y*h*((j+b)/n-.5) for a,b in((g,g),(1-g,g),(1-g,1-g),(g,1-g))] for i in range(n) for j in range(n)]
def disc(c,r):
    z=(D-c).normalized(); x=z.cross(V((0,0,1))).normalized(); y=x.cross(z); return [[c+(x*math.cos(t*math.pi/12)+y*math.sin(t*math.pi/12))*r for t in range(24)]]
for o in(glow('映出来的窗',(.70,.86,1),2.6,card(D-VD*.42-RT*.42+V((0,0,.26)),.20,.28,2))[0],glow('映出来的灯',(1,.62,.28),9,disc(D-VD*.34+RT*.40+V((0,0,.20)),.026))[0]):
    for a in('camera','diffuse','transmission','volume_scatter'): setattr(o,'visible_'+a,False)

for i,(a,h,r_,st) in enumerate(((.115,.085,.012,.55),(.34,.13,.010,.35),(-.20,.16,.011,.30))):
    o,e=glow('远处的光%d'%i,((1,.55,.22),(1,.40,.20),(1,.66,.34))[i],st,disc(D+VD*2.7+RT*a+V((0,0,h)),r_)); o.visible_diffuse=False
    for f in range(200,N+1,4): e.inputs[1].default_value=st*H.mono([(200,0),(290,1),(N,1)],f)*(1+.12*N1(f,.06,i+30)); e.inputs[1].keyframe_insert('default_value',frame=f)

ci=bpy.data.images.load(os.path.join(PROPS,'rosado','card_front.png')); cf=mat('名片正面',(1,1,1),.55); q=cf.node_tree.nodes.new('ShaderNodeTexImage'); q.image=ci; cf.node_tree.links.new(q.outputs[0],cf.node_tree.nodes['Principled BSDF'].inputs['Base Color']); ce=mat('名片纸边',(.90,.80,.80),.7)
C0=D+VD*.20+RT*.10; CZ=math.atan2(RT.y,RT.x)
for i in range(16):
    me=bpy.data.meshes.new('名片'); w,h,t=.0445,.0254,.00017; me.from_pydata([(x*w,y*h,z*t) for z in(-1,1) for x,y in((-1,-1),(1,-1),(1,1),(-1,1))],[],[(4,5,6,7),(3,2,1,0),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]); uv=me.uv_layers.new()
    for k,c in enumerate(((0,0),(1,0),(1,1),(0,1))): uv.data[k].uv=c
    me.materials.append(cf); me.materials.append(ce)
    for k in range(1,6): me.polygons[k].material_index=1
    o=link(O.new('名片',me)); o.location=(C0.x+R.gauss(0,.0012),C0.y+R.gauss(0,.0012),TOP+.0012+i*.00036); o.rotation_euler=(0,0,CZ+.25+R.gauss(0,.03)+(.22 if i==15 else 0)); kd.objects.link(o)

tea=O.get('茶水')
if tea and tea.data.shape_keys:
    K_=tea.data.shape_keys.key_blocks; SK=tea.data.shape_keys
    for f in range(100,N+1):
        t0,t1=f-SHUT-2,f-EV['touch']-1
        for nm,a,w,c in(('波A',.45,.62,38),('波B',.28,.88,26),('晃',.7,.36,60)):
            v=a*math.exp(-t0/c)*math.sin(w*t0) if t0>0 else 0
            if t1>0: v+=a*.30*math.exp(-t1/c)*math.sin(w*t1)
            K_[nm].slider_min=-2; K_[nm].slider_max=2; K_[nm].value=v; K_[nm].keyframe_insert('value',frame=f)

def sway(f): return H.mono([(1,1),(200,1),(330,.4),(392,.10),(FALL+4,1.3),(430,1.0),(N,.8)],f)
ACC=[0]
for f in range(1,N+1): ACC.append(ACC[-1]+sway(f))
dm=mat('灰尘',(1,.92,.8),.6); mb=bmesh.new(); bmesh.ops.create_icosphere(mb,subdivisions=1,radius=.0005); dme=bpy.data.meshes.new('灰'); mb.to_mesh(dme); mb.free(); dme.materials.append(dm)
for i in range(130):
    o=link(O.new('灰',dme)); o.visible_shadow=False; near=i<50; p=D+VD*R.uniform(.02,.5)+RT*R.uniform(-.12,.12)+V((0,0,R.uniform(-.0,.14))) if near else V((R.uniform(-1.2,1.6),R.uniform(.3,2.0),R.uniform(.2,1.7))); s=R.uniform(.12,.35) if near else R.uniform(1,2.2); o.scale=(s,s*R.uniform(.4,1),s); d=V((R.uniform(-1,1),R.uniform(-1,1),R.uniform(-.7,.5)))*(.00006 if near else .0008); w=.006 if near else .06
    for f in range(1,N+1,8):
        a=ACC[f]; o.location=p+d*a+V((N1(a,.02,i*.37),N1(a,.02,i*.37+50),N1(a,.02,i*.37+90)))*w; o.keyframe_insert('location',frame=f)

wb=[n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND'][0].inputs['Strength']; w0=wb.default_value if not wb.is_linked else 1
if not wb.is_linked:
    for f,k in((1,1),(130,.8),(250,.03),(N,.03)): wb.default_value=w0*k; wb.keyframe_insert('default_value',frame=f)
H.exposure([(1,.6),(44,.6),(74,1.5),(112,1.7),(200,2.1),(N,2.1)])
look.wear(1.0,skip=('甲油','玻璃','灰尘','红绳'))
if os.environ.get('PV_FAST')!='1': look.haze(.012,box=((-2.58,.12,.01),(2.58,8.9,2.84)))
for fc in list(H.curves(cam.data)):
    if fc.data_path.startswith('dof'):
        for l in cam.data.animation_data.action.layers:
            for st in l.strips:
                for b in st.channelbags:
                    if any(x==fc for x in b.fcurves): b.fcurves.remove(fc); break
look.camera(cam,focus=[(1,V((1.70,.03,1.5))),(DOOR+4,V((1.72,.10,1.5))),(50,V((1.2,1.0,.9))),(90,V((-.2,1.95,0))),(114,V((-.35,1.65,0))),(140,D),(368,D+V((0,0,-.002))),(383,D+V((0,0,-.010))),(390,D+V((0,0,-.022))),(398,D+V((0,0,-.043))),(N,D+V((0,0,-.044)))],depth=.32,frames=(1,N))
for fc in H.curves(cam.data):
    if fc.data_path=='dof.aperture_fstop':
        for k in fc.keyframe_points:
            f=k.co.x; k.co.y=max(k.co.y,H.mono([(1,8),(44,8),(80,5),(150,5)],f)) if f<170 else H.mono([(170,k.co.y),(215,30),(260,48),(N,52)],f); k.interpolation='LINEAR'

T.speak('Yadira','你好，是来做指甲的吗？',en='Hi. You here for a manicure?',start=106,dur=80,face=cam)
T.speak('Wilson','对。',en='Yeah.',start=404,dur=44,face=cam)
print('PV 26-07',tab.name,{k:v for k,v in EV.items()},'D',tuple(round(x,3) for x in D),'cam end',tuple(round(x,3) for x in END))
T.finish(cam)
