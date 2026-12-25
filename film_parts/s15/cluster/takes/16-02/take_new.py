import sys,os; ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); sys.path.insert(0,ROOT+'/cluster/lib')
import s16 as K, text3d as T
import bpy, bmesh, math, random, json
import numpy as np
from mathutils import Vector as V, Matrix, Euler, Quaternion, noise
D=bpy.data; S=bpy.context.scene; N=510; pi=math.pi
K.setup(N,stage='前'); K.append('hearse_casket.blend',['PETALS'])
import water16 as W_, scans16 as SC, swap_casket as CK
CK.swap(); SC.replace(); W_.reset()
R=random.Random(1602); link=S.collection.objects.link

Y0=50.67; STOP=314; DEC=72
VEL=Y0/((STOP-1)-DEC/2)
def ry(f):
    if f>=STOP: return 0.
    if f<=STOP-DEC: return Y0-VEL*(f-1)
    u=STOP-f; return VEL*u*u/(2*DEC)
def rx(f):
    y=ry(f); return .10*math.sin(y*.16)*min(1,y/9) if y>0 else 0.
FRONT=-2.37
def pass_frame(y,ahead=0.):
    for f in range(-60,STOP+1):
        if ry(f)+FRONT-ahead<=y: return f
    return STOP
def mat(name,col,rough=.5,emit=0,trans=0,metal=0):
    m=D.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF'].inputs
    b['Base Color'].default_value=(*col,1); b['Roughness'].default_value=rough; b['Metallic'].default_value=metal; b['Transmission Weight'].default_value=trans
    if emit: b['Emission Color'].default_value=(*col,1); b['Emission Strength'].default_value=emit
    return m
def keys(o,path,ks,interp='LINEAR'):
    """render script"""
    ad=o.animation_data or o.animation_data_create(); a=ad.action
    if not a:
        a=D.actions.new(o.name); ad.action=a; ad.action_slot=a.slots.new(o.id_type,o.name)
    la=a.layers[0] if a.layers else a.layers.new('L'); st=la.strips[0] if la.strips else la.strips.new(type='KEYFRAME'); cb=st.channelbag(ad.action_slot,ensure=True)
    vec=not isinstance(ks[0][1],(int,float,bool)); n=len(ks[0][1]) if vec else 1; ks=sorted(ks,key=lambda k:k[0]); e={'CONSTANT':0,'LINEAR':1,'BEZIER':2}[interp]
    for i in range(n):
        fc=cb.fcurves.find(path,index=i if vec else 0) or cb.fcurves.new(path,index=i if vec else 0); fc.keyframe_points.clear(); fc.keyframe_points.add(len(ks))
        fc.keyframe_points.foreach_set('co',[z for f,v in ks for z in (float(f),float(v[i] if vec else v))]); fc.keyframe_points.foreach_set('interpolation',[e]*len(ks))
        if interp=='BEZIER':
            for k in fc.keyframe_points: k.handle_left_type=k.handle_right_type='AUTO_CLAMPED'
        fc.update()
def vis(o,ks): keys(o,'hide_render',[(f,not v) for f,v in ks],'CONSTANT')
def ripple(x,y,frame,r=.35,h=.004,life=50,n=1): W_.rings((x,y),frame,min(2.5,h/.004),'splash' if r>.3 else 'drop')
def linear(idb):
    for c in K.fcurves(idb):
        for k in c.keyframe_points: k.interpolation='LINEAR'
def bake_mesh(name,faces,frames,fn,material):
    """render script"""
    me=D.meshes.new(name); co=fn(frames[0]); me.from_pydata([tuple(c) for c in co],[],faces); me.materials.append(material)
    o=D.objects.new(name,me); link(o); o.shape_key_add(name='B')
    for i,f in enumerate(frames):
        k=o.shape_key_add(name=f'{f}'); k.data.foreach_set('co',np.asarray(fn(f),dtype=np.float32).ravel()); k.slider_max=1
        for g,v in ((frames[i-1] if i else f-1,0),(f,1),(frames[i+1] if i+1<len(frames) else f+1,1 if i+1==len(frames) else 0)): k.value=v; k.keyframe_insert('value',frame=g)
    linear(me.shape_keys); return o

D.objects['运鱼推车'].delta_location=(1.45,.2,0)
D.objects['Wilson坐的箱'].delta_location=(1.5,.4,0)
D.objects['软帘1.5'].hide_render=True

root=D.objects['HEARSE_ROOT']; W={n:D.objects['WHEEL_'+n] for n in('FL','FR','RL','RR')}; W0={n:V(o.rotation_euler) for n,o in W.items()}
door=D.objects['DOOR_FL']; dr=D.objects['DOOR_FR']; rear=D.objects['DOOR_REAR']; dF=door.rotation_euler.z; dR=dr.rotation_euler.z
print('DOORS',dF,dR,rear.rotation_euler.z)
for f in range(0,N+2):
    x,y=rx(f),ry(f); yaw=math.atan2(rx(f+1)-rx(f-1),-(ry(f+1)-ry(f-1)) or 1) if f<STOP else 0
    dive=.010*min(1,max(0,(f-(STOP-DEC))/14)) if f<STOP else .010*math.exp(-(f-STOP)/7)*math.cos((f-STOP)*.55)
    bump=.004*noise.noise(V((f*.21,3,1))) if f<STOP else 0
    root.location=(x,y,0); root.rotation_euler=(dive*.8,bump,yaw); root.keyframe_insert('location',frame=f); root.keyframe_insert('rotation_euler',frame=f)
    for n,o in W.items(): o.rotation_euler=W0[n]+V(((Y0-y)/.38,0,0)); o.keyframe_insert('rotation_euler',index=0,frame=f)
    a=-1.75+.09*math.sin(f*.23)*(1 if f<STOP else math.exp(-(f-STOP)/16))+(.20*math.exp(-(f-STOP)/14)*math.sin((f-STOP)*.24) if f>=STOP else 0)
    rear.rotation_euler.z=a; rear.keyframe_insert('rotation_euler',index=2,frame=f)
for o in (root,rear,*W.values()): linear(o)
for o,a in ((door,-.62),(dr,.50)):
    keys(o,'rotation_euler',[(f,(0,0,a*k)) for f,k in ((1,0),(STOP+12,0),(STOP+20,.7),(STOP+27,1.03),(STOP+34,.97),(STOP+50,.90),(STOP+74,.28),(STOP+82,0),(STOP+85,.03),(STOP+89,0),(N,0))],'BEZIER')

def frost_glass():
    m=mat('S1602_FROSTGLASS',(.02,.025,.03),.06); nt=m.node_tree; b=nt.nodes['Principled BSDF']; g=nt.nodes.new
    tc=g('ShaderNodeTexCoord'); n1=g('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=5; n1.inputs['Detail'].default_value=12; n1.inputs['Distortion'].default_value=1.5
    r=g('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.42; r.color_ramp.elements[0].color=(.018,.022,.028,1); r.color_ramp.elements[1].position=.66; r.color_ramp.elements[1].color=(.55,.62,.68,1)
    q=g('ShaderNodeMapRange'); q.inputs[1].default_value=.42; q.inputs[2].default_value=.62; q.inputs[3].default_value=.04; q.inputs[4].default_value=.75
    L=nt.links.new; L(tc.outputs['Object'],n1.inputs[0]); L(n1.outputs[0],r.inputs[0]); L(n1.outputs[0],q.inputs[0]); L(r.outputs[0],b.inputs['Base Color']); L(q.outputs[0],b.inputs['Roughness']); return m
FG=frost_glass()
for o in (D.objects['BODY'],door,dr):
    for s in o.material_slots:
        if s.material and s.material.name.split('.')[0]=='H_glass': s.material=FG

BEAD=mat('S1602_LENS',(.86,.93,1),.2,38); bpy.ops.mesh.primitive_uv_sphere_add(radius=1,segments=16,ring_count=8); bead=bpy.context.object.data; D.objects.remove(bpy.context.object); bead.materials.append(BEAD)

cv=[(r_*math.cos(a),y_,r_*math.sin(a)) for r_,y_ in((.010,.024),(.022,.018),(.029,.004),(.033,-.014),(.036,-.015),(.036,.020)) for a in [k*pi/12 for k in range(24)]]; cm=D.meshes.new('S1602_CUP')
cm.from_pydata(cv,[],[(r_*24+k,r_*24+(k+1)%24,r_*24+24+(k+1)%24,r_*24+24+k) for r_ in range(5) for k in range(24)]); cm.materials.append(mat('S1602_CUP',(.72,.74,.76),.16,0,0,1)); [setattr(q,'use_smooth',True) for q in cm.polygons]
for sx in(-1,1):
    ld=D.lights.new('HEADLIGHT','SPOT'); ld.energy=420; ld.spot_size=.74; ld.spot_blend=.8; ld.shadow_soft_size=.05; ld.color=(.84,.92,1)
    lo=D.objects.new('HEADLIGHT',ld); link(lo); lo.parent=root; lo.location=(sx*.74,-2.46,.74); lo.rotation_euler=(-(pi/2-.13),0,0); lo.visible_camera=lo.visible_transmission=lo.visible_glossy=False
    for x,y,z in((.795,-2.035,.86),(.725,-2.105,.865),(.655,-2.135,.87)):
        q=D.objects.new('LENS',bead); link(q); q.parent=root; q.location=(sx*x,y,z); q.scale=(.013,.009,.011); c_=D.objects.new('LAMP_CUP',cm); link(c_); c_.parent=root; c_.location=(sx*x,y-.004,z); c_.visible_shadow=False; q.visible_shadow=False; q.visible_diffuse=False; q.visible_volume_scatter=False

bpy.ops.mesh.primitive_cube_add(size=1); mi=bpy.context.object; mi.name='LAMP_MIST'; mi.parent=root; mi.location=(0,-3.55,.62); mi.scale=(3.0,2.3,1.2); mm=D.materials.new('S1602_MIST'); mm.use_nodes=True; nt=mm.node_tree; nt.nodes.clear(); g=nt.nodes.new; L=nt.links.new
ou=g('ShaderNodeOutputMaterial'); vp=g('ShaderNodeVolumePrincipled'); tc=g('ShaderNodeTexCoord'); vm=g('ShaderNodeVectorMath'); vm.operation='SUBTRACT'; vm.inputs[1].default_value=(0,.40,.05); ln=g('ShaderNodeVectorMath'); ln.operation='LENGTH'; mr=g('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHSTEP'
L(tc.outputs['Object'],vm.inputs[0]); L(vm.outputs[0],ln.inputs[0]); L(ln.outputs['Value'],mr.inputs[0]); [setattr(mr.inputs[i+1],'default_value',k) for i,k in enumerate((.10,.50,.013,0))]; L(mr.outputs[0],vp.inputs['Density']); vp.inputs['Anisotropy'].default_value=.5; L(vp.outputs[0],ou.inputs['Volume']); mi.data.materials.append(mm); mi.visible_shadow=False

l=D.lights.new('HL_RAKE','SPOT'); l.color=(.90,.95,1); l.energy=95; l.spot_size=.30; l.spot_blend=.5; l.shadow_soft_size=.03; o=D.objects.new('HL_RAKE',l); link(o); o.location=(1.42,5.2,1.30); o.rotation_euler=(V((.94,-.6,.62))-o.location).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; keys(l,'energy',[(1,95),(346,95),(368,0)])

for n,p,c,e,r_ in (('BAY',(0,2.75,1.60),(1,.55,.24),16,.10),('TAIL',(.70,3.78,.86),(1,.03,.01),2.2,.05),('TAIL',(-.70,3.78,.86),(1,.03,.01),2.2,.05)):
    l=D.lights.new('HL_'+n,'POINT'); l.color=c; l.energy=e; l.shadow_soft_size=r_; o=D.objects.new('HL_'+n,l); link(o); o.parent=root; o.location=p; o.visible_camera=False

l=D.lights.new('HL_SPILL','SPOT'); l.color=(1,.80,.70); l.energy=42; l.spot_size=1.0; l.spot_blend=.9; l.shadow_soft_size=.16; o=D.objects.new('HL_SPILL',l); link(o); o.parent=root; o.location=(.30,3.95,1.50); o.visible_glossy=False; o.rotation_euler=(V((-.25,4.9,0))-o.location).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False

for n,p_,t_,e,ks in (('FILL',(1.55,4.75,.50),(.05,4.35,.02),3.0,((1,0),(370,0),(384,1),(510,1))),('LAND',(-.62,4.30,.55),(.42,3.97,.05),9,((1,0),(376,0),(384,1),(420,1),(440,0))),('REST',(-1.20,5.62,.50),(-.42,4.88,.03),7,((1,0),(410,0),(440,1),(510,1)))):
    l=D.lights.new('HL_'+n,'AREA'); l.size=.14; l.color=(1,.62,.32); o=D.objects.new('HL_'+n,l); link(o); o.location=p_; o.rotation_euler=(V(t_)-V(p_)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; keys(l,'energy',[(f,e*k) for f,k in ks])

l=D.lights.new('HL_PENDANT','SPOT'); l.color=(.86,.94,1); l.energy=300; l.spot_size=.62; l.spot_blend=.7; l.shadow_soft_size=.12; o=D.objects.new('HL_PENDANT',l); link(o); o.location=(-1.9,9.6,3.9); o.rotation_euler=(V((.0,4.3,0))-o.location).to_track_quat('-Z','Y').to_euler()

LAMPS=[]
for i,(x,y) in enumerate(((-2.0,37.0),(2.1,29.5),(-2.1,22.0),(2.0,15.8),(-2.2,8.8))):
    l=D.lights.new('HL_LAMP','SPOT'); l.color=(.80,.91,1); l.energy=420; l.spot_size=1.15; l.spot_blend=.8; l.shadow_soft_size=.18; o=D.objects.new('HL_LAMP',l); link(o); o.location=(x,y,4.1); o.rotation_euler=(-.42,0,0); o.visible_camera=False; LAMPS.append((l,y))

for x,e in((3.3,230),(-2.6,120)):
    l=D.lights.new('HL_TUBES','AREA'); l.shape='RECTANGLE'; l.size=.10; l.size_y=46; l.energy=e; l.color=(.86,.94,1); o=D.objects.new('HL_TUBES',l); link(o); o.location=(x,22,3.6); o.rotation_euler=(0,math.atan2(x,2.8),0); o.visible_camera=False; o.visible_diffuse=False; o.visible_volume_scatter=False

def body_wear(m):
    nt=m.node_tree; b=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not b: return
    g=nt.nodes.new; L=nt.links.new; tc=g('ShaderNodeTexCoord'); sp=g('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'],sp.inputs[0])
    def rg(x,a,b_,c,d): q=g('ShaderNodeMapRange'); L(x,q.inputs[0]); [setattr(q.inputs[i+1],'default_value',k) for i,k in enumerate((a,b_,c,d))]; return q.outputs[0]
    def mt(op,x,y): q=g('ShaderNodeMath'); q.operation=op; q.use_clamp=True; L(x,q.inputs[0]); (L(y,q.inputs[1]) if hasattr(y,'links') else setattr(q.inputs[1],'default_value',y)); return q.outputs[0]
    def nz(sc,det,st=(1,1,1)): mp=g('ShaderNodeMapping'); mp.inputs['Scale'].default_value=st; L(tc.outputs['Object'],mp.inputs[0]); q=g('ShaderNodeTexNoise'); q.inputs['Scale'].default_value=sc; q.inputs['Detail'].default_value=det; q.inputs['Roughness'].default_value=.68; L(mp.outputs[0],q.inputs[0]); return q.outputs[0]

    ro=g('ShaderNodeMapping'); ro.inputs['Rotation'].default_value=(-.42,0,0); L(tc.outputs['Object'],ro.inputs[0]); st=g('ShaderNodeMapping'); st.inputs['Scale'].default_value=(3,.9,26); L(ro.outputs[0],st.inputs[0])
    n1=g('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=1.5; n1.inputs['Detail'].default_value=9; n1.inputs['Roughness'].default_value=.62; L(st.outputs[0],n1.inputs[0]); Y,Z=sp.outputs[1],sp.outputs[2]
    plume=lambda yw: mt('MULTIPLY',mt('MULTIPLY',rg(Y,yw+.22,yw+.40,0,1),rg(Y,yw+.45,yw+1.75,1,0)),rg(Z,.40,.98,1,0))
    drips=nz(9,6,(3.2,3.2,.22)); sill=mt('MULTIPLY',rg(Z,.62,.28,0,.62),rg(drips,.30,.70,.62,1)); nose=mt('MULTIPLY',mt('MULTIPLY',rg(Y,-1.75,-2.05,0,1),rg(Z,.86,.40,.04,.72)),rg(drips,.36,.66,.1,1))
    fl=mt('MULTIPLY',mt('ADD',plume(-1.36),plume(2.84)),rg(n1.outputs[0],.42,.64,0,1)); fr=mt('MAXIMUM',mt('MAXIMUM',mt('MULTIPLY',fl,.85),sill),nose); fr=mt('MULTIPLY',fr,rg(nz(3.1,6),.30,.58,.45,1))
    ax=g('ShaderNodeMath'); ax.operation='ABSOLUTE'; L(sp.outputs[0],ax.inputs[0]); side=rg(ax.outputs[0],.86,.90,0,1)
    band=mt('ADD',mt('MULTIPLY',rg(sp.outputs[2],.74,.755,0,1),rg(sp.outputs[2],.80,.785,0,1)),mt('MULTIPLY',rg(sp.outputs[2],.87,.88,0,1),rg(sp.outputs[2],.915,.905,0,1))); scr=mt('MULTIPLY',mt('MULTIPLY',band,side),rg(nz(30,6,(1,.05,1.6)),.40,.52,0,1))
    def mix(sock,fac,val,col):
        q=g('ShaderNodeMix'); q.data_type='RGBA' if col else 'FLOAT'; i,j,o=(6,7,2) if col else (2,3,0); L(fac,q.inputs[0])
        if sock.is_linked: L(sock.links[0].from_socket,q.inputs[i])
        else: q.inputs[i].default_value=sock.default_value
        q.inputs[j].default_value=val; L(q.outputs[o],sock)
    P=b.inputs; mix(P['Base Color'],scr,(.38,.37,.36,1),True); mix(P['Roughness'],scr,.42,False); mix(P['Metallic'],scr,.9,False); mix(P['Base Color'],fr,(.215,.205,.19,1),True); mix(P['Roughness'],fr,.72,False); mix(P['Metallic'],fr,0,False); mix(P['Coat Weight'],fr,0,False)
for m in list(D.objects['BODY'].data.materials):
    if m and m.name.split('.')[0] in('H_paint','H_plastic','H_gloss','H_satin','H_chrome'): body_wear(m)

def cy(f,d): return ry(f)+FRONT-d
CK=[]; FO=[]
for f,x,d,z,ax,ay,az,le in ((1,1.05,4.6,.34,.20,.3,.80,50),(40,1.15,3.2,.24,.55,.3,.62,55),(80,1.32,2.3,.17,.80,.7,.42,64),(130,1.22,2.0,.14,.86,.9,.36,70),(160,.60,2.8,.18,.88,.4,.42,55),(178,.36,3.4,.21,.50,.2,.46,48),
        (194,.40,3.7,.21,.42,.2,.46,48),(215,.74,2.9,.18,1.08,.9,.36,55),(245,1.52,1.9,.17,1.00,1.4,.38,58),(285,1.74,.95,.20,.98,2.3,.70,50)):
    CK.append((f,(x,cy(f,d),z),(ax+rx(f),ry(f)+FRONT+ay,az),le)); FO.append((f,(.80+rx(f),ry(f)+FRONT+(.1 if f<60 else .75),.5)) if not 170<f<222 else (f,(1.25,13.2,.4)))

CK+=[(314,(1.76,-2.78,.15),(.98,-1.05,.38),56),(332,(1.72,-2.50,.13),(1.02,-1.10,.24),60),(350,(1.95,-.90,.15),(1.35,2.10,.26),58),(368,(2.12,1.45,.13),(.95,3.80,.26),64),(384,(1.95,3.12,.11),(.45,3.90,.17),76),(398,(1.72,3.55,.092),(.40,4.02,.055),86),
     (412,(1.58,3.80,.086),(.33,4.24,.035),90),(430,(1.30,4.02,.082),(.10,4.52,.035),94),(450,(.86,4.18,.082),(-.20,4.75,.036),97),(476,(.42,4.27,.084),(-.42,4.90,.043),100),(510,(.14,4.30,.092),(-.43,4.925,.046),100)]
FO+=[(314,(.93,-1.5,.15)),(334,(.93,-1.5,.12)),(350,(1.2,1.5,.3)),(372,(1.45,3.4,.3)),(390,(1.42,3.47,.03)),(412,(.80,3.92,.02)),(434,(.08,4.36,.02)),(456,(-.26,4.7,.02)),(476,(-.45,4.9,.02)),(510,(-.45,4.9,.02))]
cam=K.camera(CK,shake=.75,fstop=3.2,focus=FO,seed=162)
_c=[c for c in K.fcurves(cam) if c.data_path=='location']; CP={f:V([c.evaluate(f) for c in _c]) for f in range(1,N+1)}

bo=D.objects['BODY'].data; co=np.empty(len(bo.vertices)*3,np.float32); bo.vertices.foreach_get('co',co); co=co.reshape(-1,3)
prof=[]
for y in np.arange(-2.37,3.8,.12):
    s=co[(abs(co[:,1]-y)<.09)&(abs(co[:,0])<.8)]
    if len(s): prof.append((float(y),float(s[:,2].max())+.02))
prof.insert(0,(-2.42,.45))
sys.path.insert(0,ROOT+'/cluster/props'); import strip_curtain as PVC
PY,PZ,LEN,SEG=47.96,4.308,4.304,PVC.R-1
def strip(f,x):
    """render script"""
    off=ry(f); pts=[(off+a,b) for a,b in prof if off+a<PY-.01] if abs(x)<.96 else []
    hull=[(PY,PZ)]
    if pts:
        pts=sorted(pts,key=lambda p:-p[0])
        for p in pts:
            while len(hull)>1:
                a,b=hull[-2],hull[-1]
                if (b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0])<=0: hull.pop()
                else: break
            hull.append(p)
    hull.append((hull[-1][0],-9))
    out=[];i=0;acc=0
    for k in range(SEG+1):
        s=LEN*k/SEG
        while i<len(hull)-2 and acc+math.dist(hull[i],hull[i+1])<s: acc+=math.dist(hull[i],hull[i+1]); i+=1
        a,b=hull[i],hull[i+1]; d=math.dist(a,b) or 1; t=(s-acc)/d; out.append((a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t))
    return out
GONE=52
def drive(P,top,hits,frames,fps,seed,draught,width):
    """render script"""
    global PZ,LEN
    PZ=top; LEN=top-.004; rg=np.random.default_rng(seed+2); n=len(P); ph=rg.uniform(0,6.28,n); w_=rg.uniform(.142,.168,n); dc=rg.uniform(24,31,n); f0,f1=frames; out=np.zeros((f1-f0+1,n,SEG+1,2,3),np.float32)
    def swing(a):
        q=[];y,z=PY,PZ
        for k in range(SEG+1): q.append((y,z)); b=a*(1-.35*math.sin(k/SEG*3)); y+=math.sin(b)*LEN/SEG; z-=math.cos(b)*LEN/SEG
        return np.array(q)
    for f in range(f0,f1+1):
        taut=np.array(strip(min(f,GONE),0.)); d=np.gradient(taut,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]+1e-9; nrm=np.stack((d[:,1],-d[:,0]),1)
        for i,p in enumerate(P):
            x=p['x']; lay=.0085 if p['layer'] else -.0085; breath=.018*math.sin(f*.06+ph[i])+.010*math.sin(f*.17+2*ph[i]); ins=abs(x)<.5; hold=taut+nrm*(-lay)
            if ins and f<=GONE: q=hold
            elif ins:
                t=f-GONE; q=swing(-1.02*math.exp(-t/dc[i])*math.cos(t*w_[i])+breath); q[:,0]+=lay
                if t<6: u=t/6; u=u*u*(3-2*u); q=hold*(1-u)+q*u
            else:
                t=max(0,f-4-max(0,abs(x)-1)*5); q=swing(breath-.42*math.exp(-max(0,abs(x)-1)*1.1)*math.exp(-t/30)*math.sin(t*w_[i])); q[:,0]+=lay
            sd=1 if x>=0 else -1; ax=abs(x); on=min(1,max(0,(f-3)/19.)); on=on*on*(3-2*on)*(1 if f<=GONE else math.exp(-(f-GONE)/7.)); hz=np.clip((2.9-q[:,1])/1.6,0,1); hz=hz*hz*(3-2*hz)
            if ax<1.12: xs=x+sd*on*hz*(ax*.62 if ax<.5 else 1.13-ax+.10*(ax-.5))
            else: xs=x+sd*on*hz*.10*math.exp(-(ax-1.12)*3)
            tw=.10*math.sin(ph[i]+f*.05)*np.linspace(0,1,SEG+1)**2*(0 if ins and f<=GONE else 1)
            for s_ in(0,1): h_=(s_-.5)*PVC.W; out[f-f0,i,:,s_]=np.stack((xs+h_,q[:,0]-PY+h_*tw,np.maximum(q[:,1],.012+.004*p['layer'])),1)
    return out
PVC._simulate=drive
import inspect; PVC.W=.20; PVC.FROST=.35; exec(compile(inspect.getsource(PVC._layout).replace('.1975','.160'),'layout','exec'),PVC.__dict__)
gate=PVC.make(loc=PVC.WEST,frames=(1,170),seed=19,ice=.35)

pm=D.materials['旧PVC条帘']; nt=pm.node_tree; g=nt.nodes.new; L=nt.links.new
def at_(n): a=g('ShaderNodeAttribute'); a.attribute_name=n; return a.outputs['Fac']
def mr_(x,a,b_,c,d): q=g('ShaderNodeMapRange'); L(x,q.inputs[0]); [setattr(q.inputs[i+1],'default_value',v) for i,v in enumerate((a,b_,c,d))]; return q.outputs[0]
def ma_(op,x,y):
    q=g('ShaderNodeMath'); q.operation=op
    for i,v in enumerate((x,y)): (L(v,q.inputs[i]) if hasattr(v,'links') else setattr(q.inputs[i],'default_value',v))
    return q.outputs[0]
geo=g('ShaderNodeNewGeometry'); wn=g('ShaderNodeTexWhiteNoise'); wn.noise_dimensions='1D'; L(at_('rnd'),wn.inputs['W']); v0=g('ShaderNodeVectorMath'); v0.operation='SUBTRACT'; L(wn.outputs['Color'],v0.inputs[0]); v0.inputs[1].default_value=(.5,.5,.5)
v1=g('ShaderNodeVectorMath'); v1.operation='SCALE'; L(v0.outputs[0],v1.inputs[0]); L(ma_('MULTIPLY',ma_('SUBTRACT',1.,geo.outputs['Backfacing']),.55),v1.inputs['Scale'])
for n in [n for n in nt.nodes if n.type=='BSDF_PRINCIPLED' and n.inputs['Transmission Weight'].default_value>.5]:
    i_=n.inputs['Normal']; a=g('ShaderNodeVectorMath'); a.operation='ADD'; L(i_.links[0].from_socket,a.inputs[0]); L(v1.outputs[0],a.inputs[1]); nn=g('ShaderNodeVectorMath'); nn.operation='NORMALIZE'; L(a.outputs[0],nn.inputs[0]); L(nn.outputs[0],i_)
out_=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL').inputs[0]; body_=out_.links[0].from_socket
edge=mr_(ma_('ABSOLUTE',ma_('SUBTRACT',at_('u'),.5),0.),.470,.492,0,.85); tl=g('ShaderNodeBsdfTranslucent'); tl.inputs[0].default_value=(1,1,.92,1); gl=g('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.12; m0=g('ShaderNodeMixShader'); m0.inputs[0].default_value=.35; L(tl.outputs[0],m0.inputs[1]); L(gl.outputs[0],m0.inputs[2])
m1=g('ShaderNodeMixShader'); L(edge,m1.inputs[0]); L(body_,m1.inputs[1]); L(m0.outputs[0],m1.inputs[2])
mn=g('ShaderNodeTexNoise'); mn.inputs['Scale'].default_value=11; mn.inputs['Detail'].default_value=6; L(geo.outputs['Position'],mn.inputs['Vector']); mud=mr_(ma_('ADD',at_('hgt'),ma_('MULTIPLY',mn.outputs[0],.34)),.42,.26,0,.96)
df=g('ShaderNodeBsdfDiffuse'); df.inputs[0].default_value=(.012,.010,.008,1); m2=g('ShaderNodeMixShader'); L(mud,m2.inputs[0]); L(m1.outputs[0],m2.inputs[1]); L(df.outputs[0],m2.inputs[2]); L(m2.outputs[0],out_)

SNOW=mat('S1602_SNOW',(.9,.94,1),.7,.35); nf=620; fl=[]
for i in range(nf):
    t0=R.uniform(-8,58) if i%4 else R.uniform(40,120); fl.append((t0,V((R.uniform(-2.8,2.8),R.uniform(47.0,48.0),R.uniform(.2,3.6))),V((R.uniform(-.035,.035),-R.uniform(.06,.20),R.uniform(-.004,.02))),R.uniform(.003,.0075),R.uniform(0,6)))
def snow(f):
    v=[]
    for t0,p,vel,r,ph in fl:
        t=f-t0
        if t<0: c=V((0,60,-3)); r=.0001
        else:
            d=26*(1-math.exp(-t/26)); c=p+V((vel.x*d+.10*math.sin(t*.08+ph),vel.y*d*1.6,vel.z*d-.012*t+.05*math.sin(t*.11+ph)))
            if c.z<.004: c.z=.004; r=r*max(.02,1-t/220)
        v+=[(c.x+r,c.y,c.z),(c.x-r*.5,c.y+r*.86,c.z),(c.x-r*.5,c.y-r*.86,c.z),(c.x,c.y,c.z+r*.8)]
    return v
sf=[]
for i in range(nf): b=i*4; sf+=[(b,b+1,b+3),(b+1,b+2,b+3),(b+2,b,b+3),(b,b+2,b+1)]
sn=bake_mesh('SNOW_GUST',sf,list(range(1,181,4)),snow,SNOW); sn.hide_render=False; sn.keyframe_insert('hide_render',frame=1); sn.hide_render=True; sn.keyframe_insert('hide_render',frame=182)

HALF=.99
def reach(o,rz,ax=0):
    c,s_=math.cos(rz),math.sin(rz); P_=[(c*b[0]*o.scale.x-s_*b[1]*o.scale.y,s_*b[0]*o.scale.x+c*b[1]*o.scale.y) for b in o.bound_box]; return -min(q[0] for q in P_) if ax==0 else max(abs(q[1]) for q in P_)
def fly(o,f0,p0,r0,p1,r1,hop,dur,seed):
    """render script"""
    r=random.Random(seed); o.rotation_mode='XYZ'; p0,p1=V(p0),V(p1); lo=[(0,tuple(p0))]; ro=[(0,tuple(r0))]
    for f in range(int(f0),int(f0+dur)+34):
        u=max(0,min(1,(f-f0)/dur)); e=1-(1-u)**1.7; p=p0.lerp(p1,e); a,b=.52,.80
        base=p0.z+(p1.z-p0.z)*min(1,u/a)**2
        h=hop*4*(u/a)*(1-u/a) if u<a else hop*.28*4*((u-a)/(b-a))*(1-(u-a)/(b-a)) if u<b else 0
        p.z=max(base+h,p1.z); w=min(1,u/.86)**.8; rot=[x+(y-x)*w+(.16*math.sin(u*9)*(1-u) if u<1 else 0) for x,y in zip(r0,r1)]
        p.x=max(p.x,rx(f)+HALF+reach(o,rot[2]))
        lo.append((f,tuple(p))); ro.append((f,tuple(rot)))
    keys(o,'location',lo); keys(o,'rotation_euler',ro)
HIT=pass_frame(13.15); C0=(1.22,13.0)
order=[1,4,7,2,6,8,0,3,5]
for i,n in enumerate(order):
    o=D.objects[f'空箱{n}']; r1=tuple(o.rotation_euler); p1=V(o.location)+V((.06,0,0)); p1+=V({5:(.0,.42,0),6:(.32,-.05,0),8:(0,.10,0),0:(.10,0,0)}.get(n,(0,0,0))); p1.x=max(p1.x,HALF+.05+reach(o,r1[2]))
    colm,h=(0,i) if i<5 else(1,i-5); z=h*.285; r0=(0,0,R.uniform(-.07,.07)+(0 if colm==0 else .05))
    fly(o,HIT+colm*3+h*.8,(rx(HIT)+HALF+.005+reach(o,r0[2])+R.uniform(0,.03),C0[1]+colm*.52+R.uniform(-.02,.02),z),r0,p1,r1,.10+.09*h,24+h*5,n)
for k in range(5): ripple(R.uniform(1.5,3),R.uniform(11,14),HIT+16+k*4,r=.45)

src=[o for o in D.collections['PETALS'].all_objects if o.type=='MESH']
KEEPP=0
for i in range(120):
    q=R.choice(src); o=D.objects.new('PETAL',q.data); link(o); sc=R.uniform(.5,1.45); o.scale=(sc*R.uniform(.75,1.15),sc,sc*R.uniform(.5,2.2)); tp=(R.uniform(-.28,.28),R.uniform(-.28,.28))
    f0=R.uniform(6,STOP+26) if i<112 else R.uniform(STOP-4,STOP+60); side=R.gauss(0,.55); y0=ry(f0)+R.uniform(3.4,4.1); x0=rx(f0)+side*.6; z0=R.uniform(.8,1.3); T1=R.uniform(26,48)
    spd=(ry(f0)-ry(f0+1)); x1=x0+side*.9; y1=y0-spd*R.uniform(6,16)+R.uniform(-.3,.3)
    if i>=112: x0=1.0+R.uniform(0,.2); y0=R.uniform(-.4,1.2); z0=R.uniform(.9,1.5); x1=x0+R.uniform(.1,1.3); y1=y0+R.uniform(-1.4,.3)
    a=R.uniform(0,6.3)
    if -2.2<x1<2.6 and -1.<y1<7.5:
        KEEPP+=1
        if KEEPP>3: D.objects.remove(o); continue
        x1,y1=((-1.0,5.35),(.75,4.75),(-.05,5.75))[KEEPP-1]
    vis(o,[(0,0),(int(f0),1)]); lo,ro=[],[]
    for k in range(9):
        u=k/8; e=1-(1-u)**2
        lo.append((f0+T1*u,(x0+(x1-x0)*e+.09*math.sin(u*8+a)*(1-u),y0+(y1-y0)*e,z0*(1-u)**1.15+.004))); ro.append((f0+T1*u,(1.3*math.sin(u*7+a)*(1-u)+tp[0]*u,1.1*math.cos(u*6+a)*(1-u)+tp[1]*u,a+u*2.5)))
    keys(o,'location',lo,'BEZIER'); keys(o,'rotation_euler',ro,'BEZIER')

for n in('FL','RL','FR'):
    r=random.Random(n); w=W[n]; out=1 if n[1]=='L' else -1
    for i in range(9):
        q=r.choice(src); o=D.objects.new('TYRE_PETAL',q.data); link(o); o.parent=w; a=r.uniform(0,6.28); sc=r.uniform(1.0,1.4)
        if i<5: e=(V((0,math.cos(a),math.sin(a)))); o.location=V((r.uniform(-.09,.09),0,0))+e*.379; o.rotation_euler=e.to_track_quat('Z','X').to_euler()
        else: e=V((out,0,0)); o.location=V((out*.118,math.cos(a)*.325,math.sin(a)*.325)); o.rotation_euler=(e.to_track_quat('Z','Y')@Euler((0,0,a)).to_quaternion()).to_euler()
        o.scale=(sc,sc,.35)

for i in range(3000):
    r=random.Random(i*31+7); t0=r.uniform(2,STOP-4); sp=(ry(t0)-ry(t0+1))/VEL
    if r.random()>sp*1.1: continue
    wx,wy=((.82,-1.36),(-.82,-1.36),(.82,2.84))[0 if i%6<4 else(1 if i%6==4 else 2)]; k=r.random(); rad=.0007+.0022*k**4; u=VEL*30*sp
    W_._spray((wx+rx(t0)+math.copysign(r.uniform(.0,.13),wx),ry(t0)+wy+r.uniform(-.2,.22),.012),(math.copysign(abs(r.gauss(.45,.55)),wx)*sp,-u*r.uniform(.25,1.05),r.uniform(.35,2.3)*sp*(1-.35*k)),t0,rad)

stop=lambda y: max(6,pass_frame(y,1.5)) if y>-6 else STOP+4+int((-y)*.7)
sys.path.insert(0,ROOT+'/cluster/takes/16-01'); import bustle
bustle.build(-20,47,stop=stop)
for l,y in LAMPS+[(o.data,o.location.y) for o in D.objects if o.type=='LIGHT' and o.name.startswith('S16_BULB') and o.location.y>6]:
    e=l.energy; q=stop(y)+8; keys(l,'energy',[(1,e),(q,e),(q+2,e*.25),(q+4,e*.8),(q+7,e*.3),(q+10,e*.5),(q+30,e*.38),(N,e*.36)])
print('OWN OBJECTS',len(D.objects))

CURLER_END=V((-.45,4.9,.0201))
def curler(F0=380,p0=(.46,3.76,.712),hit=(.42,3.97),end=CURLER_END,stop_f=476):
    K.append('props_curler.blend',['CURLER']); o=D.objects['CURLER']; r=.0201; g=9.8/900; p=V(p0); n=math.sqrt(2*(p.z-r)/g); v=V(((hit[0]-p.x)/n,(hit[1]-p.y)/n,0)); P=[(F0-12,p-v*12+V((0,0,0))),(F0,p.copy())]; hits=[]; f=F0
    while len(hits)<3:
        f+=1; v.z-=g; p=p+v
        if p.z<r:
            p.z=r; hits.append((f,p.copy())); v.z=-v.z*(.40 if len(hits)==1 else .42)
        P.append((f,p.copy()))
    f3=f; a=p.copy(); c=a+V((v.x,v.y,0)).normalized()*.45; end=V(end); T_=stop_f-f3
    for f in range(f3+1,stop_f+1):
        u=(f-f3)/T_; e=1-(1-u)**1.6; q=a*(1-e)**2+c*2*e*(1-e)+end*e*e; q.z=r; P.append((f,q))
    dv=P[-1][1]-P[-8][1]; dv.z=0; dv.normalize()
    for f,k in ((stop_f+3,-.0035),(stop_f+7,.0018),(stop_f+11,0)): P.append((f,end+dv*k))
    ang=0; L=[]; q0=None; pv=P[0][1]; hd=math.atan2(v.y,v.x)
    for f,p in P:
        d=V((p.x-pv.x,p.y-pv.y,0)); s=d.length*(1 if d.dot(dv)>=0 or f<stop_f else -1); ang+=s/r
        if d.length>.004: hd=math.atan2(d.y,d.x)
        k=max(0,1-max(0,f-hits[0][0])/(f3-hits[0][0])); q=(Matrix.Rotation(hd+pi/2,4,'Z')@Matrix.Rotation(k*(.75*math.sin((f-F0)*.29+.5)),4,'Y')@Matrix.Rotation(ang+(f-F0)*.12*k,4,'X')).to_quaternion()
        if q0 and q.dot(q0)<0: q.negate()
        q0=q.copy(); L.append((f,q)); pv=p
    o.rotation_mode='QUATERNION'; keys(o,'location',P); keys(o,'rotation_quaternion',L); vis(o,[(0,0),(F0-12,1)])
    return o,P,hits
cu,CP_,hits=curler(); print('CURLER hits',[(h[0],[round(x,2) for x in h[1]]) for h in hits],'end',[round(x,3) for x in CP_[-1][1]],cu.rotation_quaternion)
W_.puddle(center=(.46,4.02),size=(1.25,.85),seed=5,depth=.005,oil=.55,scales=6,ice=2); W_.puddle(center=(-.30,4.98),size=(1.35,.95),seed=9,depth=.005,oil=.6,scales=7,ice=2)
W_.puddle(center=(.98,-1.05),size=(1.15,2.3),seed=12,depth=.007,oil=.25,scales=8,ice=4)
for f in range(STOP-30,STOP+1,3): W_.splash((1.02,ry(f)-1.50),f,strength=.25+1.5*(ry(f)-ry(f+1))/VEL*2,dir=(.7,-.8),crown=False,seed=f)
W_.rings((.90,-1.55),STOP+1,2.4,'foot'); W_.drip((.93,-1.02,.52),[STOP+6,STOP+13,STOP+22]); W_.drip((.95,-1.70,.50),[STOP+9,STOP+18,STOP+27])
W_.film(-3.1,3.1,-5.5,3.0,cover=.42,seed=2); W_.film(-3.1,3.1,5.6,47.2,cover=.46,seed=3)
rs=random.Random(392)
for i,(f,p) in enumerate(hits):
    for j in range((190,60,18)[i]):
        a=rs.uniform(0,2*pi); k=rs.random(); vr=rs.uniform(.12,1.05)*(1,.6,.4)[i]; W_._spray((p.x+.022*math.cos(a),p.y+.022*math.sin(a),.008),(vr*math.cos(a)-.05,vr*math.sin(a)+.18,rs.uniform(.35,1.95)*(1,.62,.4)[i]*(1-.35*k)),f+rs.uniform(0,1.6),.0005+.0022*k**3)
    for d_,w_ in((0,(2.5,1.4,.8)[i]),(4,(1.6,.8,.4)[i]),(9,(.9,.4,.2)[i])): W_.rings((p.x,p.y),f+d_,w_,'splash' if i<2 else 'drop')
for f,p in CP_:
    if f>hits[2][0] and f<472 and f%7==0: W_.rings((p.x,p.y),f,.8,'drop')
W_.rings((-.45,4.9),473,1.6,'splash'); W_.drip((.62,3.80,.34),[410,436,455,481,503])
W_.finish()

T.speak('外婆','谁是这里管事的？',en='¿Quién manda aquí?',start=436,dur=60,face=cam,size=.29,end=496)
SC.dress((2.9,7.2,0),1.2,12,cam=cam,kinds=('plastic','tubs')); SC.dress((2.7,.6,0),.9,4,cam=cam,kinds=('carton','plastic'),avoid=[(1.9,3.2,.8)])
for m in D.materials:
    if m.name in('远窗','办公室窗亮'):
        for n in list(m.node_tree.nodes):
            i=n.inputs.get('Emission Strength') if n.type=='BSDF_PRINCIPLED' else(n.inputs.get('Strength') if n.type=='EMISSION' else None)
            if i is None: continue
            if i.is_linked: k=m.node_tree.nodes.new('ShaderNodeMath'); k.operation='MULTIPLY'; k.inputs[1].default_value=.10; m.node_tree.links.new(i.links[0].from_socket,k.inputs[0]); m.node_tree.links.new(k.outputs[0],i)
            else: i.default_value*=.10

fm=D.materials['湿水泥地']; nt=fm.node_tree; b=nt.nodes['Principled BSDF']; g=nt.nodes.new; L=nt.links.new; pos=g('ShaderNodeNewGeometry').outputs['Position']
def nd(t,sc,st=(1,1,1),rz=0,**k):
    mp=g('ShaderNodeMapping'); mp.inputs['Scale'].default_value=st; mp.inputs['Rotation'].default_value=(0,0,rz); L(pos,mp.inputs[0]); q=g(t); L(mp.outputs[0],q.inputs['Vector']); q.inputs['Scale'].default_value=sc
    for a,v in k.items(): q.inputs[a].default_value=v
    return q.outputs
def rg(x,a,b_,c,d): q=g('ShaderNodeMapRange'); L(x,q.inputs[0]); [setattr(q.inputs[i+1],'default_value',v) for i,v in enumerate((a,b_,c,d))]; return q.outputs[0]
def mt(op,x,y):
    q=g('ShaderNodeMath'); q.operation=op
    for i,v in enumerate((x,y)): (L(v,q.inputs[i]) if hasattr(v,'links') else setattr(q.inputs[i],'default_value',v))
    return q.outputs[0]
def mul(col,fac,to):
    q=g('ShaderNodeMix'); q.data_type='RGBA'; L(fac,q.inputs[0]); L(col,q.inputs[6]); q.inputs[7].default_value=(*to,1); return q.outputs[2]
vo=nd('ShaderNodeTexVoronoi',420); pick_=g('ShaderNodeSeparateColor'); L(vo['Color'],pick_.inputs[0]); patch=rg(nd('ShaderNodeTexNoise',2.6,Detail=5)[0],.42,.62,.12,1)
grain=mt('MULTIPLY',mt('MULTIPLY',rg(vo['Distance'],.42,.16,0,1),mt('GREATER_THAN',pick_.outputs[0],.80)),patch)
fine=nd('ShaderNodeTexNoise',310,Detail=6,Roughness=.7)[0]; film=rg(nd('ShaderNodeTexNoise',9,Detail=7,Roughness=.62)[0],.44,.56,0,1)
scr=mt('MAXIMUM',mt('MULTIPLY',rg(nd('ShaderNodeTexNoise',60,(1,.012,1),.12,Detail=3)[0],.66,.70,0,1),rg(nd('ShaderNodeTexNoise',1.7)[0],.45,.6,0,1)),mt('MULTIPLY',rg(nd('ShaderNodeTexNoise',60,(1,.02,1),1.1,Detail=3)[0],.68,.72,0,1),rg(nd('ShaderNodeTexNoise',2.3)[0],.5,.62,0,1)))
P=b.inputs; tx=next(n for n in nt.nodes if n.type=='TEX_IMAGE' and n.image and n.image.name.startswith('Diffuse')); mp0=tx.inputs[0].links[0].from_node; mpf=g('ShaderNodeMapping'); mpf.inputs['Scale'].default_value=[v*4.7 for v in mp0.inputs['Scale'].default_value]; mpf.inputs['Rotation'].default_value=(0,0,.6); L(pos,mpf.inputs[0]); txf=g('ShaderNodeTexImage'); txf.image=tx.image; txf.projection=tx.projection; L(mpf.outputs[0],txf.inputs[0])
c0=P['Base Color'].links[0].from_socket; r0=P['Roughness'].links[0].from_socket; n0=P['Normal'].links[0].from_socket
ov=g('ShaderNodeMix'); ov.data_type='RGBA'; ov.blend_type='OVERLAY'; ov.inputs[0].default_value=.6; L(c0,ov.inputs[6]); L(txf.outputs[0],ov.inputs[7]); c0=ov.outputs[2]
c1=mul(c0,rg(fine,.40,.70,.45,0),(.012,.012,.012)); c1=mul(c1,mt('MULTIPLY',scr,.5),(.17,.165,.155)); c1=mul(c1,mt('MULTIPLY',grain,.75),(.24,.22,.19)); L(c1,P['Base Color'])
ro_=mt('MULTIPLY',r0,rg(film,0,1,1.12,.42)); ro_=mt('ADD',ro_,mt('MULTIPLY',mt('MAXIMUM',grain,scr),.22)); ro_=mt('MINIMUM',ro_,.95); L(ro_,P['Roughness'])
bp=g('ShaderNodeBump'); bp.inputs['Strength'].default_value=.55; bp.inputs['Distance'].default_value=.0011; L(n0,bp.inputs['Normal']); L(mt('SUBTRACT',mt('ADD',grain,mt('MULTIPLY',mt('MULTIPLY',fine,.35),rg(film,0,1,1,.15))),mt('MULTIPLY',scr,.35)),bp.inputs['Height']); L(bp.outputs[0],P['Normal'])
import look
look.wear(1.0,skip=('S1602_','S16_CURLER','S16_HAIR'),only=[m.name for m in D.materials if m.name.startswith(('H_','S16_'))])
look.lowkey(key=('HEADLIGHT','HL_','BEACON','FORK_HEAD','S16_BULB1','S16_BULB2','S16_BULB3'),fill=.09)
D.objects['S16_HAZE'].hide_render=D.objects['S16_BREATH'].hide_render=True
look.haze(.0015,box=((-5.2,-5,-.02),(5.2,50.5,4.6)))
look.camera(cam,focus=FO[0][1],depth=.20)

fc={(c.data_path,c.array_index):c for c in K.fcurves(cam)}; fl={c.data_path:c for c in K.fcurves(cam.data)}; cu={c.array_index:c for c in K.fcurves(D.objects['CURLER']) if c.data_path=='location'}
def zd(f,p):
    q=Quaternion([fc[('rotation_quaternion',i)].evaluate(f) for i in range(4)]); return max(.3,(V(p)-V([fc[('location',i)].evaluate(f) for i in range(3)])).dot(q@V((0,0,-1))))
ss=lambda f,a,b: (lambda t:t*t*(3-2*t))(max(0,min(1,(f-a)/(b-a))))
fr_=np.arange(1,N+1); ld=[]
for f in fr_:
    f=int(f); g=min(f,334); u=ss(f,285,318); nose=math.log(zd(g,(.80+rx(g),ry(g)+FRONT+.1+.65*ss(g,40,80),.5))); whl=math.log(zd(g,(.93,ry(g)-1.5,.13)))
    p=(.42,3.97,.03) if f<392 else tuple(cu[i].evaluate(f) for i in range(3)); w=ss(f,336,384); ld.append((nose*(1-u)+whl*u)*(1-w)+(math.log(zd(f,p))*w if w else 0))
ker=np.exp(-.5*(np.arange(-12,13)/4.)**2); ker/=ker.sum(); smooth=lambda a:np.convolve(np.pad(a,12,'edge'),ker,'valid')
dist=np.exp(smooth(np.array(ld))); lens=np.array([fl['lens'].evaluate(float(f)) for f in fr_]); stp=np.exp(smooth(np.log(np.clip(.20*lens**2/(50*dist),4,11)))); pick=[int(f) for f in fr_ if (f-1)%3==0 or f==N]
keys(cam.data,'dof.focus_distance',[(f,float(dist[f-1])) for f in pick]); keys(cam.data,'dof.aperture_fstop',[(f,float(stp[f-1])) for f in pick])
print('FOCUS',[(f,round(float(dist[f-1]),2),round(float(stp[f-1]),1)) for f in range(1,N+1,20)])
S.frame_set(1); T.finish(cam)
