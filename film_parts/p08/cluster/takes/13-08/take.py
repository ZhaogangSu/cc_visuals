"""render script"""
import bpy,sys,os,math,random,json
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..')); sys.path.insert(0,os.path.join(ROOT,'lib'))
import numpy as np
from mathutils import Vector,Matrix,Euler
from mathutils.bvhtree import BVHTree
import s12kit as K, text3d as T, s13kit as X
D=bpy.data; HERE=os.path.dirname(os.path.abspath(__file__)); END=510; S=K.start(END); VL=bpy.context.view_layer
F=lambda t:1+round(t*30)

for c in('钢琴',): X.coll(c,False)
FX=lambda n:D.objects[n]
VL.update(); dg=bpy.context.evaluated_depsgraph_get()
def bvh(names):
    vs=[];fs=[]
    for n in names:
        o=FX(n).evaluated_get(dg); me=o.to_mesh(); k=len(vs); mw=o.matrix_world; vs+=[mw@v.co for v in me.vertices]; fs+=[[k+i for i in p.vertices] for p in me.polygons]; o.to_mesh_clear()
    return BVHTree.FromPolygons(vs,fs)
KB=FX('坐垫2').data.shape_keys.key_blocks['陷']; KB.slider_max=3; KB.slider_min=-1
GX,GY,GD=-1.50,-2.98,.008; NX,NY=200,110
def grid():
    VL.update(); global dg; dg=bpy.context.evaluated_depsgraph_get(); g=bvh(['沙发扶手.001','坐垫2','坐垫1','边几面','pr_phbody']); a=np.zeros((NX,NY))
    for i in range(NX):
        for j in range(NY):
            h=g.ray_cast(Vector((GX+i*GD,GY+j*GD,.95)),Vector((0,0,-1)))[0]; a[i,j]=h.z if h else 0
    return a
KB.value=0; G0=grid(); KB.value=1; G1=grid()-G0; KB.value=0; VL.update()
def top(x,y,k=0):
    u=min(max((x-GX)/GD,0),NX-1.001); v=min(max((y-GY)/GD,0),NY-1.001); i,j=int(u),int(v); u-=i; v-=j
    f=lambda A:(A[i,j]*(1-u)+A[i+1,j]*u)*(1-v)+(A[i,j+1]*(1-u)+A[i+1,j+1]*u)*v
    return f(G0)+k*f(G1)

def foam(t,i): t=t-.05*i; return 1.0 if t<0 else 1.05*math.exp(-t/.95)*math.cos(t*1.3)-.05*math.exp(-t/2)
def press(t): return 1.15*foam(t,0)+.30+.30*math.exp(-t/.07)*math.cos(t*35)*(t<.4)
for i,n in enumerate(('坐垫2','坐垫1','坐垫0')):
    kb=FX(n).data.shape_keys.key_blocks['陷']; kb.slider_max=3; kb.slider_min=-1
    for f in range(1,END+1):
        if f>150 and f%6: continue
        t=(f-1)/30; kb.value=press(t) if i==0 else 1.6*foam(t,i); kb.keyframe_insert('value',frame=f)
    K.interp(FX(n).data.shape_keys)

hs=FX('pr_handset'); hs.parent=None; hs.rotation_mode='QUATERNION'; FX('pr_hholes').hide_render=True
R0=Matrix((( 0,1,0),(math.cos(math.radians(64)),0,-math.sin(math.radians(64))),(-math.sin(math.radians(64)),0,-math.cos(math.radians(64))))).to_quaternion()
hx,hy=-.50,-2.45
_rz=(Matrix.Rotation(math.radians(-13),3,'Z').to_quaternion()@R0); _pv=[_rz@v.co for v in FX('pr_handset.001').data.vertices]
def restz(k): return max(top(hx+q.x,hy+q.y,k)-q.z for q in _pv)-.0035
_r0,_r1=restz(0),restz(1.45); REST=Vector((hx,hy,_r0+(_r1-_r0)*.30/1.45))
def bounce(t):
    z=0;t0=0
    for v in(.95,.62,.36,.18):
        d=2*v/9.8
        if t<t0+d: u=t-t0; return v*u-4.9*u*u
        t0+=d
    return 0
def hpose(t):
    z=bounce(t); e=math.exp(-t/.16); x=.075*math.exp(-t/.14); rz=math.radians(-13)+math.radians(16)*e*math.cos(t*17); rx=math.radians(17)*math.exp(-t/.22)*math.sin(t*26+.6)
    return Vector((REST.x+x,REST.y+.02*e,_r0+(_r1-_r0)*press(t)/1.45+z)), (Matrix.Rotation(rz,3,'Z')@Matrix.Rotation(rx,3,'X')).to_quaternion()@R0
HP=[hpose((f-1)/30) for f in range(1,END+1)]; q0=None
for f,(p,q) in enumerate(HP,1):
    if q0 and q.dot(q0)<0: q=-q
    q0=q; hs.location=p; hs.rotation_quaternion=q; hs.keyframe_insert('location',frame=f); hs.keyframe_insert('rotation_quaternion',frame=f)
K.interp(hs)

body=FX('pr_handset.001');
for m in(body.modifiers.new('滑','SUBSURF'),): m.levels=1; m.render_levels=2
blk=K.mat('孔里黑',(.0008,.0008,.0008),.9); blk.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=0; ring=K.mat('孔边',(.50,.46,.38),.35)
VL.update(); dg=bpy.context.evaluated_depsgraph_get(); hb=BVHTree.FromObject(body,dg)
def holes(cy,mat,big):
    vs=[];fs=[];rs=[];rf=[]
    for i in range(-3,4):
        for j in range(-3,4):
            x=(i+.5*(j%2))*.0046; y=j*.0040
            if math.hypot(x,y)>.0118: continue
            r=big if (i,j)==(0,0) else .00125
            h=hb.ray_cast(Vector((x,cy+y,-.05)),Vector((0,0,1)))
            if not h[0]: continue
            n=h[1] if h[1].z<0 else -h[1]; c=h[0]+n*.00012; tq=n.to_track_quat('Z','Y'); k=len(vs)
            vs+=[c+tq@Vector((r*math.cos(a*math.pi/10),r*math.sin(a*math.pi/10),0)) for a in range(20)]; fs.append(tuple(range(k,k+20)))
            k=len(rs)
            for rr,zz in((r*.98,.00004),(r*1.10,.00016),(r*1.32,-.0001)): rs+=[c+tq@Vector((rr*math.cos(a*math.pi/10),rr*math.sin(a*math.pi/10),zz)) for a in range(20)]
            rf+=[(k+u*20+a,k+u*20+(a+1)%20,k+u*20+20+(a+1)%20,k+u*20+20+a) for u in(0,1) for a in range(20)]
    a=K.mesh('听筒孔',vs,fs,blk); b=K.mesh('孔边',rs,rf,FX('pr_handset.001').data.materials[0],True)
    for o in(a,b): o.parent=hs
holes(.086,blk,.0024); holes(-.086,blk,.00125)
_h=hb.ray_cast(Vector((0,.086,-.05)),Vector((0,0,1))); EAR_L=_h[0]; EARN_L=(_h[1] if _h[1].z<0 else -_h[1])
def ear(f): p,q=HP[min(END,max(1,int(f)))-1]; return p+q@EAR_L, q@EARN_L
EARW,EARN=ear(END//2)

N=26; port=Vector((-1.205,-2.665,.628)); L0=.80
mic=lambda f:(lambda p,q:p+q@Vector((0,-.1075,.010)))(*HP[f-1])
a0,b0=mic(1),port; P=np.array([a0.lerp(b0,i/(N-1)) for i in range(N)],float); s=np.linspace(0,1,N)
P[:,2]+=.15*np.sin(np.pi*s)**.8+.035*np.sin(np.pi*3*s); P[:,1]+=.05*np.sin(2*np.pi*s); V0=np.zeros_like(P); V0[:,2]=1.3*np.sin(2*np.pi*s)+.5*np.sin(3*np.pi*s); V0[:,1]=.9*np.sin(np.pi*s)
O=P-V0/300; seg=L0/(N-1); CP=[]
for f in range(1,END+1):
    pa=np.array(mic(f)); pp=np.array(mic(max(1,f-1)))
    for ss in range(10):
        n=P+(P-O)*.991; n[:,2]-=9.8/300**2; O=P; P=n
        for it in range(6):
            P[0]=pp+(pa-pp)*(ss+1)/10; P[-1]=port
            d=P[1:]-P[:-1]; l=np.linalg.norm(d,axis=1,keepdims=True); c=d*(1-seg/np.maximum(l,1e-6))*.5*np.where(l>seg,.55,.12); P[:-1]+=c; P[1:]-=c
        P[0]=pp+(pa-pp)*(ss+1)/10; P[-1]=port
    if f<150 or f%3==0:
        for i in range(1,N-1):
            z=top(P[i,0],P[i,1],press((f-1)/30))+.0064
            if P[i,2]<z: P[i,2]=z; O[i]=P[i]-(P[i]-O[i])*.45; O[i,2]=z
    CP.append(P.copy())
cu=D.curves.new('卷线路','CURVE'); cu.dimensions='3D'; cu.resolution_u=5; cu.use_stretch=True; cu.twist_mode='MINIMUM'; sp=cu.splines.new('NURBS'); sp.points.add(N-1); sp.order_u=4; sp.use_endpoint_u=True
co=D.objects.new('卷线路',cu); S.collection.objects.link(co)
for f in range(1,END+1):
    if f>120 and f%3!=1 and f!=END: continue
    for i in range(N): sp.points[i].co=(*CP[f-1][i],1); sp.points[i].keyframe_insert('co',frame=f)
K.interp(cu)
turns=92;pt=14;sec=6;Lm=.8;vs=[];fs=[]; n=turns*pt
for i in range(n+1):
    u=i/n; a=2*math.pi*i/pt; e=min(1,min(u,1-u)*28); r=.0052*e+.0004; c=Vector((u*Lm,r*math.cos(a),r*math.sin(a))); tan=Vector((Lm/n*pt/(2*math.pi),-r*math.sin(a),r*math.cos(a))).normalized(); rad=Vector((0,math.cos(a),math.sin(a))); bi=tan.cross(rad)
    vs+=[c+.0017*(math.cos(2*math.pi*k/sec)*rad+math.sin(2*math.pi*k/sec)*bi) for k in range(sec)]
fs=[(i*sec+k,i*sec+(k+1)%sec,(i+1)*sec+(k+1)%sec,(i+1)*sec+k) for i in range(n) for k in range(sec)]
cord=K.mesh('卷线',vs,fs,FX('pr_handset.001').data.materials[0],True); m=cord.modifiers.new('路','CURVE'); m.object=co; m.deform_axis='POS_X'

def dent(o,c,R3,hw,hl):
    """render script"""
    import bmesh
    me=D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); mats=[q for q in o.data.materials]; W_=o.matrix_world.copy(); I_=W_.inverted(); bm=bmesh.new(); bm.from_mesh(me)
    for it in range(9):
        es=[]
        for e in bm.edges:
            a,b=W_@e.verts[0].co,W_@e.verts[1].co; l=(a-b).length; m=(a+b)/2
            if l>.0018 and (m-c).length<.075+l*.6 and m.z>c.z-.05: es.append(e)
        if not es: break
        bmesh.ops.subdivide_edges(bm,edges=es,cuts=1,use_grid_fill=True)
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4]); r=random.Random(5); T_=R3.transposed()
    cr=[(r.uniform(0,6.28),r.uniform(.018,.040),r.uniform(.0014,.0024),r.uniform(.0004,.0009),r.uniform(-.5,.5)) for _ in range(17)]
    for v in bm.verts:
        w=W_@v.co; q=T_@(w-c)
        if w.z<c.z-.05 or q.length>.09: continue
        dx_,dy_=max(0,abs(q.x)-hw),max(0,abs(q.y)-hl); d=math.hypot(dx_,dy_); h=-.0021*math.exp(-(d/.010)**1.5)+.0005*math.exp(-((d-.017)/.008)**2)
        an=math.atan2(q.y/hl,q.x/hw)
        for a0,ln_,wd,am,bd in cr:
            da=(an-a0-bd*d*12+math.pi)%(2*math.pi)-math.pi; e=da*(.5*(hw+hl)+d); t=d/ln_
            if 0<=t<1: h+=am*math.sin(math.pi*min(1,t+.12))*(-math.exp(-(e/wd)**2)+.6*math.exp(-((e-2.1*wd)/(1.4*wd))**2))
        w.z+=h; v.co=I_@w
    bm.to_mesh(me); bm.free(); o.modifiers.clear()
    if o.data.shape_keys: o.shape_key_clear()
    o.data=me; me.materials.clear(); [me.materials.append(q) for q in mats]; me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); print('MSG 压痕',len(me.vertices))
mp=FX('blackphone_root'); mp.rotation_mode='QUATERNION'; mx,my=-.985,-2.36
nz=Vector((top(mx-.02,my)-top(mx+.02,my),top(mx,my-.03)-top(mx,my+.03),0)); up=Vector((nz.x/.04,nz.y/.06,1)).normalized(); d0=Vector((-.90,.42,0)); fw=(d0-up*d0.dot(up)).normalized(); rt=fw.cross(up)
MR=Matrix((rt,fw,up)).transposed(); mp.rotation_quaternion=MR.to_quaternion(); mp.location=(mx,my,top(mx,my)-.0024); MPM=Matrix.LocRotScale(mp.location,MR.to_quaternion(),(1,1,1)); PH=Vector(mp.location)+up*.0103
mp['lcd']=1.0; dent(FX('沙发扶手.001'),Vector((mx,my,top(mx,my))),MR,.018,.032)
img=D.images.load(os.path.join(HERE,'lcd.png'),check_existing=True); img.colorspace_settings.name='Non-Color'
for m in D.materials:
    if not m.node_tree or 'blackphone' not in m.name: continue
    nt=m.node_tree
    for n in [n for n in nt.nodes if n.type=='TEX_IMAGE' and n.image and n.image.name.startswith(('BP_','blackphone_LCD'))]:
        n.image=img; src=n.inputs[0].links[0].from_socket; q=nt.nodes.new('ShaderNodeMapping'); q.inputs['Scale'].default_value=(.2,1,1); nt.links.new(src,q.inputs[0]); nt.links.new(q.outputs[0],n.inputs[0])
        for t,i in((0,0),(3.0,1),(4.0,2),(5.0,3),(6.0,4)): q.inputs['Location'].default_value[0]=.2*i; q.inputs['Location'].keyframe_insert('default_value',frame=F(t))
        for c in K.curves(nt):
            if q.name in c.data_path:
                for k_ in c.keyframe_points: k_.interpolation='CONSTANT'
OFF=6.55
kc=FX('blackphone_key_call'); z0=kc.location.z
for t,dz in((0,-.0005),(OFF-.03,-.0005),(OFF+.05,.0001),(OFF+.12,0)): kc.location.z=z0+dz; kc.keyframe_insert('location',index=2,frame=F(t))
red=D.materials.new('报警灯'); red.use_nodes=True; pr=red.node_tree.nodes['Principled BSDF'].inputs; pr['Base Color'].default_value=(.10,.004,.004,1); pr['Emission Color'].default_value=(1,.02,.008,1); pr['Roughness'].default_value=.2
REDK=[(1,5),(F(OFF),5),(F(OFF)+3,2),(F(OFF)+12,.0),(END,0)]
for f,v in REDK: pr['Emission Strength'].default_value=v; pr['Emission Strength'].keyframe_insert('default_value',frame=f)
dv=[(0,0,.0009)]+[(.0012*math.cos(b)*math.cos(a),.0012*math.cos(b)*math.sin(a),.0009*math.sin(b)) for b in(.9,.4,-.2) for a in [2*math.pi*k/20 for k in range(20)]]
df=[(0,1+k,1+(k+1)%20) for k in range(20)]+[(1+r_*20+k,21+r_*20+k,21+r_*20+(k+1)%20,1+r_*20+(k+1)%20) for r_ in(0,1) for k in range(20)]
led=K.mesh('报警灯',dv,df,red,True); led.parent=mp; led.location=(.0125,.0268,.0103)
ld=D.lights.new('报警红光','POINT'); ld.color=(1,.03,.015); ld.shadow_soft_size=.0015; lo_=D.objects.new('报警红光',ld); S.collection.objects.link(lo_); lo_.location=MPM@Vector((.0125,.0268,.0135)); lo_.visible_camera=False
for f,v in REDK: ld.energy=v*.00045; ld.keyframe_insert('energy',frame=f)

MAP=json.load(open(os.path.join(HERE,'map.json'))); MW,MH=MAP['size']; ORG=MAP['org']; SW,SH=.262,.196
for o in S.objects:
    if o.name.startswith('皮套'): o.hide_render=o.hide_viewport=True
FX('tablet_root')['tilt']=34.0; FX('tablet_root').update_tag()
VL.update(); scr=FX('tablet_screen'); PM=scr.matrix_world.copy(); PR=PM.to_3x3().normalized(); PAD=PM.translation.copy(); PN=PR@Vector((0,0,1)); PU=PR@Vector((0,1,0)); PX=PR@Vector((1,0,0))
_k=((MAP['K'][0]-3080)/4300*SW,(MAP['K'][1]+75-2390)/4300*SW); PMK=PAD+PX*_k[0]+PU*_k[1]
dev=D.objects.new('屏幕平面',None); S.collection.objects.link(dev); dev.matrix_world=Matrix.LocRotScale(PAD+PN*.0002,PR.to_quaternion(),None)
v=[PAD+PX*x+PU*.055-PN*.006 for x in(-.09,.09)]; w_=[Vector((q.x,q.y+.055,.4775)) for q in v]; g_=K.mesh('皮套后撑',[*v,w_[1],w_[0]],[(0,1,2,3)],K.mat('皮套',(0,0,0))); m_=g_.modifiers.new('厚','SOLIDIFY'); m_.thickness=.004

e0,en=EARW,EARN
PH=Vector(mp.location)
JMP=9.95
PC=PH+Vector((.004,-.004,-.002)); PV=Vector((.170,-.092,.128))
KEY=[(0,e0+Vector((-.01,.275,.120)),e0+Vector((-.050,0,-.031)),66),(.5,e0+Vector((-.02,.285,.130)),e0+Vector((-.052,0,-.027)),66),(1.1,e0+Vector((-.04,.31,.155)),e0+Vector((-.070,0,-.018)),64),(1.9,(-.44,-2.07,.765),(-.555,-2.455,.565),62),
     (2.7,(-.53,-2.05,.79),(-.67,-2.49,.575),62),(3.4,(-.655,-2.12,.83),(-.86,-2.55,.645),64),(4.1,(-.735,-2.32,.855),(-.950,-2.44,.665),74),(4.8,PC+PV*1.32,PC,82),(6.9,PC+PV*1.20,PC,84),
     (7.6,PC+PV*1.20,PC+Vector((.002,0,0)),82),(8.7,(-.55,-2.30,.925),(-.82,-2.43,.62),62),(9.5,(-.445,-2.08,.90),(-.545,-2.45,.560),60),(10.4,(-.435,-2.065,.90),(-.54,-2.45,.560),60),(END/30,(-.43,-2.06,.90),(-.54,-2.45,.560),60)]
CUT=F(JMP)
KEY2=[(0,(-.80,-2.03,.665),(.10,-1.66,.485),50),(JMP,(-.80,-2.03,.665),(.10,-1.66,.485),50),(11.2,(-.745,-2.02,.675),(.12,-1.65,.49),52),(12.4,(-.16,-1.97,.83),PAD+Vector((-.02,.0,-.01)),55),(13.3,PAD+PN*.55+PU*-.075,PAD+PU*-.006,60),(13.9,PAD+PN*.525+PU*-.055,PAD+PU*-.004,60),(15.0,PAD+PN*.45+PU*-.02,PAD+PU*.0,60),(16.2,PMK+PN*.21+PU*-.006,PMK+PU*.002,60),(END/30,PMK+PN*.0985,PMK+PU*.0035,54)]
mk=lambda Q_,sh,sd,n: K.camera(END,[(F(t) if t else 1,tuple(p),tuple(l),mm) for t,p,l,mm in Q_],shake=sh,fstop=6.3,seed=sd,name=n)
cam2=mk(KEY2,.05,21,'CAM2'); cam=mk(KEY,.045,8,'CAM')
for a_,b_ in((cam,cam2),(cam.data,cam2.data)):
    B_={(c.data_path,c.array_index):c for c in K.curves(b_)}
    for c in K.curves(a_):
        g=B_[c.data_path,c.array_index]
        for k_ in c.keyframe_points:
            if k_.co.x>=CUT: k_.co.y=k_.handle_left.y=k_.handle_right.y=g.evaluate(k_.co.x)
        k_=c.keyframe_points.insert(CUT-.5,g.evaluate(CUT)); k_.interpolation='LINEAR'
        for k_ in c.keyframe_points:
            if abs(k_.co.x-(CUT-1))<.01: k_.interpolation='CONSTANT'
        c.update()
D.objects.remove(cam2); S.camera=cam
cam.data.clip_start=.0015
CPOS={c.array_index:c for c in K.curves(cam) if c.data_path=='location'}; CROT={c.array_index:c for c in K.curves(cam) if c.data_path=='rotation_quaternion'}; CMM=[c for c in K.curves(cam.data) if c.data_path=='lens'][0]
from mathutils import Quaternion
def camat(f): return Vector([CPOS[i].evaluate(f) for i in range(3)]),Quaternion([CROT[i].evaluate(f) for i in range(4)]),CMM.evaluate(f)

vs=S.view_settings
for t,e in((0,1.75),(2.7,1.75),(4.6,.55),(7.8,.55),(9.0,1.5),(JMP-1/30,1.5),(JMP,2.0),(11.6,2.0),(12.8,.9),(17,.9)): vs.exposure=e; S.keyframe_insert('view_settings.exposure',frame=F(t) if t else 1)
K.interp(S)

for m in D.materials:
    if not m.name.startswith('rm_浅灰丝绒') or not m.node_tree: continue
    nt=m.node_tree; g_=nt.nodes.new('ShaderNodeNewGeometry'); mp_=nt.nodes['Mapping']; nt.links.new(g_.outputs['Position'],mp_.inputs[0]); mp_.inputs['Scale'].default_value=(5.6,5.6,5.6); mp_.inputs['Rotation'].default_value=(.0,.0,.12)
    for q in nt.nodes:
        if q.type=='TEX_IMAGE': q.projection_blend=.25
        if q.type=='HUE_SAT': q.inputs['Value'].default_value=.20; q.inputs['Saturation'].default_value=.62
        if q.type=='BUMP': q.inputs['Strength'].default_value*=.45 if q.name=='Bump' else .2
        if q.type=='BSDF_PRINCIPLED': q.inputs['Sheen Weight'].default_value=.55; q.inputs['Sheen Roughness'].default_value=.3; q.inputs['Sheen Tint'].default_value=(1,.93,.85,1)

for sl in FX('pr_handset.001').material_slots:
    m=sl.material=sl.material.copy(); nt=m.node_tree; b_=nt.nodes['Principled BSDF']; N2=nt.nodes.new; L2=nt.links.new
    tc=N2('ShaderNodeTexCoord'); sp=N2('ShaderNodeSeparateXYZ'); L2(tc.outputs['Object'],sp.inputs[0]); ab=N2('ShaderNodeMath'); ab.operation='ABSOLUTE'; L2(sp.outputs[1],ab.inputs[0])
    nz_=N2('ShaderNodeTexNoise'); nz_.inputs['Scale'].default_value=38; nz_.inputs['Detail'].default_value=8; nz_.inputs['Roughness'].default_value=.65; L2(tc.outputs['Object'],nz_.inputs[0])
    ad=N2('ShaderNodeMath'); ad.operation='MULTIPLY_ADD'; L2(nz_.outputs[0],ad.inputs[0]); ad.inputs[1].default_value=.05; L2(ab.outputs[0],ad.inputs[2])
    grip=N2('ShaderNodeMapRange'); grip.interpolation_type='SMOOTHSTEP'; L2(ad.outputs[0],grip.inputs[0]); [setattr(grip.inputs[k],'default_value',v) for k,v in((1,.045),(2,.095),(3,1),(4,0))]
    cm=N2('ShaderNodeMix'); cm.data_type='RGBA'; L2(grip.outputs[0],cm.inputs[0]); cm.inputs[6].default_value=(.74,.67,.53,1); cm.inputs[7].default_value=(.66,.55,.37,1); L2(cm.outputs[2],b_.inputs['Base Color'])
    old=b_.inputs['Roughness'].links[0].from_node if b_.inputs['Roughness'].is_linked else None
    if old and old.type=='MAP_RANGE': old.inputs[3].default_value=.26; old.inputs[4].default_value=.40
    rm=N2('ShaderNodeMix'); L2(grip.outputs[0],rm.inputs[0]); rm.inputs[3].default_value=.17; rm.inputs[2].default_value=.32
    if old: L2(old.outputs[0],rm.inputs[2])
    L2(rm.outputs[0],b_.inputs['Roughness']); b_.inputs['Subsurface Weight'].default_value=0
g_=D.lights.new('听筒高光','AREA'); g_.shape='RECTANGLE'; g_.size=.34; g_.size_y=.022; g_.color=(1,.84,.64); go_=D.objects.new('听筒高光',g_); S.collection.objects.link(go_); go_.location=(-.62,-3.02,1.20); go_.rotation_mode='QUATERNION'; go_.rotation_quaternion=(Vector((-.5,-2.45,.58))-go_.location).to_track_quat('-Z','X'); go_.visible_diffuse=False; go_.visible_camera=False
K.key(g_,'energy',[(1,.45),(F(3.2),.45),(F(4.0),0),(F(7.9),0),(F(8.7),.45),(F(9.95)-1,.45),(F(9.95),0)],kind='LINEAR')
KEEP={'灯_台灯.003':(1,(1,.74,.48)),'灯_台灯':(1.05,(1,.75,.50)),'灯_台灯.001':(.10,(1,.60,.30)),'灯_窗引导':(4,(.42,.60,1)),'灯_窗引导.001':(2,(.42,.60,1))}
for o in [o for o in S.objects if o.type=='LIGHT']:
    if o.name in KEEP: k,c=KEEP[o.name]; o.data=o.data.copy(); o.data.energy*=k; o.data.color=c
    elif o.name not in('报警红光','听筒高光'): o.hide_render=True
for n,ks in(('灯_台灯',(1,.30)),('灯_台灯.003',(0,9.))):
    l_=FX(n).data; e0_=l_.energy; K.key(l_,'energy',[(1,e0_*ks[0]),(CUT-1,e0_*ks[0]),(CUT,e0_*ks[1]),(END,e0_*ks[1])],kind='CONSTANT')

kbs=FX('羊绒毯').data.shape_keys.key_blocks[1:]; n=len(kbs); T0,T1=JMP-.15,JMP+2.5
for f in range(1,END+1):
    if 1<f<F(T0)-1: continue
    t=(f-1)/30; u=(t-T0)/(T1-T0); u=0 if u<0 else min(1,u); x=u*n;
    if f>F(T1)+1: break
    for i,k in enumerate(kbs,1):
        k.value=max(0,1-abs(x-i)); k.keyframe_insert('value',frame=f)
K.interp(FX('羊绒毯').data.shape_keys)

for i in(1,2,3):
    b=FX(f'杯身{i}'); z0=b.rotation_euler.z; w=33+5*i; ph=i*1.3
    for f in range(F(JMP)-1,F(JMP+3.6)):
        t=max(0,(f-1)/30-JMP); e=math.exp(-t/(.75+.12*i)); a=.075*e*math.sin(w*t*(1+.35*t)+ph)*(t>0); p=t*5.5+ph
        b.rotation_euler=(a*math.cos(p),a*math.sin(p),z0+.05*e*math.sin(9*t)); b.location.z=.0076+abs(a)*.019; b.keyframe_insert('rotation_euler',frame=f); b.keyframe_insert('location',frame=f)
    e_=FX(f'咖啡杯{i}'); r=random.Random(i); L=e_.location.copy()
    for f in range(F(JMP),F(JMP)+45): k=.0014*math.exp(-(f-F(JMP))/11); e_.location=L+Vector((r.uniform(-k,k),r.uniform(-k,k),abs(r.uniform(0,k)))); e_.keyframe_insert('location',frame=f)
    e_.location=L; e_.keyframe_insert('location',frame=F(JMP)-1); e_.keyframe_insert('location',frame=F(JMP)+45)

def swing(o,hits,w,dec,gain,seed):
    r=random.Random(seed); a=[0,0];v=[0,0]; o.rotation_mode='XYZ'
    for f in range(1,END+1):
        t=(f-1)/30
        for h,k in hits:
            if h<=t<h+1/30: v[0]+=k*gain; v[1]+=k*gain*r.uniform(-.8,.8)
        for i in(0,1):
            for _ in range(4): v[i]+=(-w*w*a[i]-dec*v[i])/120; a[i]+=v[i]/120
        o.rotation_euler=(a[0],a[1],0); o.keyframe_insert('rotation_euler',frame=f)
swing(FX('灯罩轴1'),[(0,1.6),(.17,.6)],15,1.1,.55,1); swing(FX('灯罩轴2'),[(JMP,1)],15,1.2,.35,2)

ON=10.55; PAN0,PAN1=11.6,13.5; LIT=13.35; RT0,RT1=13.8,15.35
mm_=D.materials.new('地图屏'); mm_.use_nodes=True; nt=mm_.node_tree; N_=nt.nodes; LK=nt.links.new; pr=N_['Principled BSDF']; pr.inputs['Base Color'].default_value=(.004,.004,.005,1); pr.inputs['Roughness'].default_value=.13; pr.inputs['Coat Weight'].default_value=.3
uvn=N_.new('ShaderNodeUVMap'); win=N_.new('ShaderNodeMapping'); LK(uvn.outputs[0],win.inputs[0])
WA,WB=((1700,2680),1960),((3080,2390),4300)
def winat(f):
    u=min(1,max(0,(f-F(PAN0))/(F(PAN1)-F(PAN0)))); u=u*u*u*(u*(6*u-15)+10); return tuple(WA[0][i]+(WB[0][i]-WA[0][i])*u for i in(0,1)),WA[1]*(WB[1]/WA[1])**u
for f in range(1,END+1):
    if f%10 and not PAN0-.1<f/30<PAN1+.1 and f!=END: continue
    (cx,cy),w=winat(f); h=w*SH/SW; win.inputs['Scale'].default_value=(w/MW,h/MH,1); win.inputs['Location'].default_value=((cx-w/2-ORG[0])/MW,(cy-h/2-ORG[1])/MH,0)
    for q in('Scale','Location'): win.inputs[q].keyframe_insert('default_value',frame=f)
def tex(n):
    t=N_.new('ShaderNodeTexImage'); t.image=D.images.load(os.path.join(HERE,n),check_existing=True); t.interpolation='Cubic'; t.extension='EXTEND'; return t
base=tex('map.jpg'); LK(win.outputs[0],base.inputs[0]); dx,dy,dw,dh=MAP['detail']; dx-=ORG[0]; dy-=ORG[1]
dm=N_.new('ShaderNodeMapping'); dm.inputs['Location'].default_value=(-dx/dw,-dy/dh,0); dm.inputs['Scale'].default_value=(MW/dw,MH/dh,1); LK(win.outputs[0],dm.inputs[0]); det=tex('market.jpg'); LK(dm.outputs[0],det.inputs[0])
sep=N_.new('ShaderNodeSeparateXYZ'); LK(dm.outputs[0],sep.inputs[0])
def math_(op,a,b=None,cl=False):
    m=N_.new('ShaderNodeMath'); m.operation=op; m.use_clamp=cl
    for i,q in enumerate((a,b)):
        if q is None: continue
        if isinstance(q,(int,float)): m.inputs[i].default_value=q
        else: LK(q,m.inputs[i])
    return m
def edge(s_):
    a=math_('ABSOLUTE',math_('SUBTRACT',s_,.5).outputs[0]); return math_('MULTIPLY',math_('SUBTRACT',.495,a.outputs[0]).outputs[0],16,True).outputs[0]
bx=math_('MULTIPLY',edge(sep.outputs[0]),edge(sep.outputs[1])); lit=math_('MULTIPLY',bx.outputs[0],0.)
fl=random.Random(3)
for t,v in((LIT-.03,0),(LIT,.55),(LIT+.07,.15),(LIT+.13,.8),(LIT+.23,.6),(LIT+.5,1)): lit.inputs[1].default_value=v; lit.inputs[1].keyframe_insert('default_value',frame=F(t))
mx_=N_.new('ShaderNodeMix'); mx_.data_type='RGBA'; LK(lit.outputs[0],mx_.inputs[0]); LK(base.outputs[0],mx_.inputs[6]); LK(det.outputs[0],mx_.inputs[7]);

rt_=tex('route.png'); rt_.image.colorspace_settings.name='Non-Color'; LK(win.outputs[0],rt_.inputs[0]); rs=N_.new('ShaderNodeSeparateColor'); LK(rt_.outputs[0],rs.inputs[0])
go=math_('SUBTRACT',0.,rs.outputs[0]); on=math_('MULTIPLY',go.outputs[0],90,True)
for t,v in((RT0,-.02),(RT1,1.03)): go.inputs[0].default_value=v; go.inputs[0].keyframe_insert('default_value',frame=F(t))
cur=mx_.outputs[2]
for ch_,col in((2,(.30,.60,1.05)),(1,(.03,.27,1.35))):
    m_=N_.new('ShaderNodeMix'); m_.data_type='RGBA'; LK(math_('MULTIPLY',on.outputs[0],rs.outputs[ch_]).outputs[0],m_.inputs[0]); LK(cur,m_.inputs[6]); m_.inputs[7].default_value=(*col,1); cur=m_.outputs[2]
LK(cur,pr.inputs['Emission Color'])
BR=[(ON-.04,0),(ON,.30),(ON+.18,.8),(ON+.45,.95),(17,.95)]
for t,v in BR: pr.inputs['Emission Strength'].default_value=v; pr.inputs['Emission Strength'].keyframe_insert('default_value',frame=F(t))
K.interp(nt)
scr.data.materials.clear(); scr.data.materials.append(mm_); scr=dev
def flat(n,col,e,alpha=1):
    m=K.mat(n,(0,0,0),.4,emit=e,emit_color=col,alpha=alpha); return m
def disc(n,r,z,m,seg=48):
    o=K.mesh(n,[(r*math.cos(2*math.pi*i/seg),r*math.sin(2*math.pi*i/seg),0) for i in range(seg)],[tuple(range(seg))],m); o.parent=scr; o.location.z=z; o.visible_shadow=False; return o
halo=disc('蓝点光圈',1,.00012,flat('蓝圈',(.05,.30,1),1.0,.30)); wh=disc('蓝点白边',.0040,.00020,flat('白边',(1,1,1),1.1)); dot=disc('蓝点',.0030,.00028,flat('蓝',(.01,.19,1),2.2))
def scrp(p,f): (cx,cy),w=winat(f); return ((p[0]-cx)/w*SW,(p[1]-cy)/w*SW)
for f in range(F(ON)-4,END+1):
    x,y=scrp(MAP['M'],f); t=(f-1)/30; k=(t*.8)%1
    for o in(halo,wh,dot): o.location.x,o.location.y=x,y; o.keyframe_insert('location',frame=f)
    s_=.004+.013*(1-(1-k)**2); halo.scale=(s_,s_,1); halo.keyframe_insert('scale',frame=f)
al=D.materials['蓝圈'].node_tree.nodes['Principled BSDF'].inputs['Alpha']
for f in range(F(ON)-4,END+1): k=((f-1)/30*.8)%1; al.default_value=.42*(1-k); al.keyframe_insert('default_value',frame=f)
for o in(halo,wh,dot): K.vis(o,[(1,False),(F(ON),True)]); K.interp(o)
for o in(halo,wh,dot):
    for c in K.curves(o):
        if 'hide' in c.data_path:
            for q in c.keyframe_points: q.interpolation='CONSTANT'

ld=D.lights.new('平板光','AREA'); ld.shape='RECTANGLE'; ld.size,ld.size_y=SW,SH; ld.color=(.62,.74,1); lo_=D.objects.new('平板光',ld); S.collection.objects.link(lo_); lo_.matrix_world=Matrix.LocRotScale(PAD+PN*.004,(PR@Matrix.Rotation(math.pi,3,'X')).to_quaternion(),None); lo_.visible_camera=False; lo_.visible_glossy=False
K.key(ld,'energy',[(F(ON)-1,0),(F(ON)+5,.55),(F(LIT),.55),(F(LIT)+12,.75)])

o=FX('秒针')
for i in range(18):
    f=1+30*i-9; a=math.radians(6*(41+i))
    for g,v in((f,a-math.radians(6)),(f+2,a+.02),(f+4,a)): o.rotation_euler.y=v; o.keyframe_insert('rotation_euler',index=1,frame=g)
r=random.Random(21); vs=[];fs=[]
for i in range(2600):
    c=Vector((r.uniform(-9,-4.95),r.uniform(-9,6),r.uniform(-1,27))); s_=r.uniform(.007,.015)*(1+(-4.95-c.x)*.10); k=len(vs); vs+=[c+Vector(q)*s_ for q in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))]; fs+=[(k+a,k+b,k+d) for a,b,d in((0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5))]
sn=K.mesh('近雪',vs,fs,K.mat('近雪',(.9,.93,1),.9,emit=.35,emit_color=(.85,.9,1)))
for f,v in((1,(0,0,0)),(END,(.0,4.2,-22))): sn.location=v; sn.keyframe_insert('location',frame=f)
K.interp(sn); sn.visible_shadow=False; sn.visible_diffuse=False
S.frame_set(1)

for w,z,a,b in(('他','我没事。',1.9,3.2),('他','把手指从那个按键上拿开。',4.1,6.7),('他','凌晨2点，纽约哪里还亮着灯，有很多人在干活？',8.7,12.9),('玛姬','富尔顿鱼市场！',13.1,15.0)): T.speak(w,z,start=F(a),dur=F(b)-F(a),light=False)

FOC=[(f,ear(f)[0]) for f in range(1,F(.9),2)]+[(F(1.0),EARW),(F(1.7),REST),(F(2.8),REST),(F(3.4),Vector((-.82,-2.57,.68))),(F(4.4),PH),(F(7.2),PH),(F(8.6),Vector((-.80,-2.43,.63))),(F(9.3),REST),(CUT-1,REST),(CUT,FX('咖啡杯1').matrix_world.translation+Vector((0,0,.03))),(F(10.9),PAD-PX*.10),(F(13.0),PAD),(F(15.6),PMK),(END,PMK)]
def fo(f):
    for (a,p0),(b,p1) in zip(FOC,FOC[1:]):
        if a<=f<=b: u=(f-a)/(b-a); return p0.lerp(p1,u*u*(3-2*u))
for ob in(cam,cam.data):
    ad=ob.animation_data
    if not(ad and ad.action): continue
    for ly in ad.action.layers:
        for st_ in ly.strips:
            for cb in st_.channelbags:
                for c in [c for c in cb.fcurves if 'dof' in c.data_path]: cb.fcurves.remove(c)
d_=cam.data.dof; d_.aperture_ratio=1.25
for f in range(1,END+1):
    c,q,mm=camat(f); z=max(.006,-(q.inverted()@(fo(f)-c)).z); d_.focus_distance=z; dep=.30 if z<1.5 else .5
    d_.aperture_fstop=max(2.8,min(32,dep*mm*mm/(2*.025*z*1000))); d_.keyframe_insert('focus_distance',frame=f); d_.keyframe_insert('aperture_fstop',frame=f)
K.interp(cam.data)

VL.update(); SM=[camat(f) for f in range(1,END+1,4)]; hid=0; near=set()
for o in list(S.objects):
    if o.type not in('MESH','CURVE','FONT') or o.hide_render: continue
    bb=[o.matrix_world@Vector(q) for q in o.bound_box]; c=sum(bb,Vector())/8; r=max((q-c).length for q in bb)
    if r<1e-6: continue
    seen=False; dmin=min((c-p).length for p,_,_ in SM)-r
    for p,q,mm in SM:
        v=q.inverted()@(c-p); d=v.length
        if d<r*1.02 or (v.z<r and math.acos(max(-1,min(1,-v.z/d)))-math.asin(min(1,r/d))<math.atan(21/mm)*1.12): seen=True; break
    if not seen and (dmin>1.0 or r<.25) and r<2.2: o.hide_render=True; hid+=1
    elif seen and dmin<1.6:
        for m in o.material_slots:
            if m.material: near.add(m.material.name)
for n in('吊灯轴','地毯'):
    for o in FX(n).children_recursive:
        if n=='吊灯轴': o.hide_render=True
print('MSG 藏掉',hid,'件；近处材质',len(near))
import look
look.wear(.8,skip=('便条','lcd','皮套','rm_浅灰丝绒','rm_羊绒毯','blackphone','孔里黑','地图屏'),only=near)
c_=S.cycles; c_.max_bounces=6; c_.diffuse_bounces=2; c_.glossy_bounces=3; c_.transmission_bounces=6; c_.transparent_max_bounces=10; c_.volume_bounces=0; c_.caustics_reflective=False; c_.caustics_refractive=False
T.finish(cam)
