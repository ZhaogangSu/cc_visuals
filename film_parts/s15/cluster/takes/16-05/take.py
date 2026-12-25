"""render script"""
import sys,os; ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); sys.path[:0]=[ROOT+'/cluster/lib',os.path.dirname(os.path.abspath(__file__))]
import bpy,math,random,gc
import numpy as np
from mathutils import Vector as V, noise
from mathutils.bvhtree import BVHTree
import s16 as K, text3d as T, hats16 as H, scans16 as SC, look, path as PATH
N=540; K.setup(N,stage='前'); K.mood(level=.012,side=0,exposure=1.1); S=bpy.context.scene; D=bpy.data; R=random.Random(1605)
look.lowkey(key=[],fill=.012)
for n in S.world.node_tree.nodes:
    if n.type=='BACKGROUND': n.inputs[1].default_value*=.03
hats=H.place_all(seed=1605); TAB=PATH.table(); WHEN=PATH.landings(TAB); by={o['role']:(o,p,WHEN[int(o.name[4:7])]) for o,p in hats if o['role']}
def at(p,x,y,z): return tuple(p+V((x,y,z)))

f_,p_,t_,l_=PATH.camera(); cam=K.camera([(int(f),tuple(p),tuple(t),float(l)) for f,p,t,l in zip(f_,p_,t_,l_)],shake=.30,fstop=5.6)
S.frame_set(1); bpy.context.view_layer.update()
def front(r,u=.075): q=by[r][1]; d=(V(p_[min(N-1,max(0,by[r][2]+20))])-q); d.z=0; return tuple(q+d.normalized()*u+V((0,0,.045)))
FX=[(1,front('felt')),(96,front('felt'))]
for r in('cap','trapper','beret','kid'): FX+=[(by[r][2]-2,front(r)),(by[r][2]+26,front(r))]
FX=[q for i,q in enumerate(FX) if i==0 or q[0]>FX[i-1][0]]; a=max(314,FX[-1][0]+4)
FX+=[(a+10,(-3.6,9.9,.62)),(a+34,(-2.9,8.6,.62)),(396,(-1.6,6.4,.7)),(410,(-1.2,5.6,.8)),(442,front('benny')),(N,front('benny'))]
IRIS=[(1,5.0),(300,5.0),(330,3.2),(405,3.2),(442,5.6),(N,5.6)]
for ad in [cam.data.animation_data]:
    for ly in (ad.action.layers if ad and ad.action else ()):
        for st in ly.strips:
            for bag in st.channelbags:
                for fc in [fc for fc in bag.fcurves if fc.data_path.startswith('dof.')]: bag.fcurves.remove(fc)
for f in range(1,N+1):
    i=max(i for i in range(len(FX)) if FX[i][0]<=f); j=min(i+1,len(FX)-1); u=max(0,min(1,(f-FX[i][0])/max(1,FX[j][0]-FX[i][0]))); u=u*u*(3-2*u); q=V(FX[i][1]).lerp(V(FX[j][1]),u); p=V(p_[f-1]); d=(V(t_[f-1])-p).normalized(); c=cam.data; c.dof.use_dof=True; c.dof.focus_object=None; c.dof.focus_distance=max(.3,(q-p).dot(d)); c.dof.keyframe_insert('focus_distance',frame=f)
    c.dof.aperture_fstop=float(np.interp(f,*zip(*IRIS))); c.dof.keyframe_insert('aperture_fstop',frame=f)
cam.data.dof.aperture_ratio=1.33

SC.replace(); bpy.context.view_layer.update()
for o in S.objects:
    if 'broom' in o.name and o.matrix_world.translation.y>6: o.hide_render=True

fm=D.materials.new('FLOOR_DRY'); fm.use_nodes=True; nt=fm.node_tree; k=nt.links.new; b=nt.nodes['Principled BSDF']; tc=nt.nodes.new('ShaderNodeTexCoord')
def nz(sc,det,ro):
    t=nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=sc; t.inputs['Detail'].default_value=det; t.inputs['Roughness'].default_value=ro; k(tc.outputs['Object'],t.inputs['Vector']); return t.outputs[0]
def rm(v,a,c,lo,hi):
    r=nt.nodes.new('ShaderNodeMapRange'); k(v,r.inputs[0])
    for i,x in zip(range(1,5),(a,c,lo,hi)): r.inputs[i].default_value=x
    return r.outputs[0]
wide,fine,grit=nz(.8,5,.55),nz(38,8,.72),nz(210,4,.7); cr=nt.nodes.new('ShaderNodeMix'); cr.data_type='RGBA'; cr.inputs[6].default_value=(.020,.020,.021,1); cr.inputs[7].default_value=(.052,.050,.047,1); ad=nt.nodes.new('ShaderNodeMath'); k(rm(wide,.35,.7,0,.6),ad.inputs[0]); k(rm(fine,.35,.7,0,.4),ad.inputs[1]); k(ad.outputs[0],cr.inputs[0]); k(cr.outputs[2],b.inputs['Base Color']); k(rm(fine,.3,.7,.72,.92),b.inputs['Roughness']); last=None
for src,di in((fine,.0016),(grit,.0005)):
    q=nt.nodes.new('ShaderNodeBump'); q.inputs['Distance'].default_value=di; k(src,q.inputs['Height']); last and k(last,q.inputs['Normal']); last=q.outputs[0]
k(last,b.inputs['Normal'])
for sl in D.objects['地面'].material_slots: sl.material=fm
import water16 as W
for x,y,sx,sy,sd in((-.72,7.6,.34,4.6,3),(.76,8.2,.30,3.9,5),(-.15,10.6,1.3,1.5,8),(.9,5.0,.9,1.0,11)): W.puddle(center=(x,y),size=(sx,sy),seed=sd,depth=.004,oil=.25)

def board(seed):
    m=D.materials.new('HATBOX_BOARD'); m.use_nodes=True; nt=m.node_tree; n=nt.nodes; k=nt.links.new; b=n['Principled BSDF']; tc=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeMapping'); mp.inputs['Location'].default_value=(seed*3.1,seed*1.7,seed); k(tc.outputs['Object'],mp.inputs[0])
    def noi(sc,det=5,rough=.6,stretch=None):
        t=n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=sc; t.inputs['Detail'].default_value=det; t.inputs['Roughness'].default_value=rough; src=mp.outputs[0]
        if stretch: q=n.new('ShaderNodeMapping'); q.inputs['Scale'].default_value=stretch; k(src,q.inputs[0]); src=q.outputs[0]
        k(src,t.inputs['Vector']); return t.outputs[0]
    def rng_(v,a,c,lo=0,hi=1): r=n.new('ShaderNodeMapRange'); [r.inputs[i].__setattr__('default_value',x) for i,x in zip(range(1,5),(a,c,lo,hi))]; k(v,r.inputs[0]); return r.outputs[0]
    def mix(f,a,c):
        q=n.new('ShaderNodeMix'); q.data_type='RGBA'; k(f,q.inputs[0])
        for i,v in((6,a),(7,c)): k(v,q.inputs[i]) if hasattr(v,'links') else setattr(q.inputs[i],'default_value',(*v,1))
        return q.outputs[2]
    fib=noi(420,4,.7,(.10,1,1)); fib2=noi(900,3,.7,(1,1,.12)); damp=noi(5.5,6,.62); scuff=noi(34,7,.72,(.35,1,1)); dent=noi(9,3,.5)
    c=mix(rng_(fib,.35,.68),(.060,.040,.024),(.115,.078,.048)); c=mix(rng_(fib2,.60,.74,0,.55),c,(.17,.125,.082)); c=mix(rng_(damp,.47,.60,0,.72),c,(.024,.016,.010)); c=mix(rng_(scuff,.63,.75,0,.7),c,(.20,.165,.12)); k(c,b.inputs['Base Color']); k(rng_(damp,.40,.62,  .80,.50),b.inputs['Roughness']); b.inputs['Coat Weight'].default_value=0; b.inputs['Coat Roughness'].default_value=.35
    w=n.new('ShaderNodeTexWave'); w.bands_direction='X'; w.inputs['Scale'].default_value=22; w.inputs['Distortion'].default_value=.4; k(tc.outputs['Object'],w.inputs[0]); last=None
    for src,st,di in((dent,.8,.010),(w.outputs[1],.10,.0003),(scuff,.45,.0010),(fib,.5,.0005)):
        q=n.new('ShaderNodeBump'); q.inputs['Strength'].default_value=st; q.inputs['Distance'].default_value=di; k(src,q.inputs['Height']); last and k(last,q.inputs['Normal']); last=q.outputs[0]
    k(last,b.inputs['Normal']); return m
bm_=[board(i) for i in range(4)]; nb=0
for o in D.collections['HATBOXES'].objects:
    if o.location.y>4.2:
        for sl in o.material_slots: sl.link='OBJECT'; sl.material=bm_[nb%4]
        nb+=1
print('board boxes',nb)

def area(n,loc,tgt,sx,sy,e,c,soft=None,glossy=True):
    """render script"""
    l=D.lights.new(n,'AREA'); l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.energy=e; l.color=c; o=D.objects.new(n,l); S.collection.objects.link(o); o.location=loc; o.rotation_euler=(V(tgt)-V(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; o.visible_glossy=glossy
    if soft:
        l.use_nodes=True; nt=l.node_tree; em=next(n for n in nt.nodes if n.type=='EMISSION'); fo=nt.nodes.new('ShaderNodeLightFalloff'); fo.inputs['Strength'].default_value=soft; fo.inputs['Smooth'].default_value=1.; nt.links.new(fo.outputs['Linear'],em.inputs['Strength'])
    return o
COLD=(.62,.82,1); WARM=(1,.52,.19)
key=area('HEARSE_KEY',(0,3.75,1.28),(-2.6,11,.75),.95,.55,42,WARM,soft=1.); area('HEARSE_ROOF',(0,1.6,1.60),(0,1.6,0),.9,2.2,5,WARM)
area('HEARSE_HIGH',(.2,2.6,3.9),(-2.8,10.6,.6),1.3,.7,75,WARM,soft=1.,glossy=False)
area('TUBE_LEFT',(8.3,3.0,3.05),(-1.0,8.6,.6),2.4,.05,75,COLD); area('TUBE_RIGHT',(-8.6,1.5,3.0),(-3.2,10.5,.7),2.4,.05,16,COLD)
for r in by:
    q,f=by[r][1],by[r][2]; g=min(N-1,max(0,f+24)); d=V(p_[g])-q; d.z=0; d.normalize(); s_=V((d.y,-d.x,0)); s_=s_ if s_.x>0 else -s_; area('RIM_'+r,q-d*.55+s_*.72+V((0,0,.46)),q+V((0,0,.05)),.14,.14,1.5,WARM); area('COLD_'+r,q+d*.75-s_*.45+V((0,0,.75)),q+V((0,0,.05)),.5,.5,.42,COLD,glossy=False)
for f in range(1,N+1,12): key.data.energy=42*(1+.04*noise.noise(V((f*.05,1,1)))); key.data.keyframe_insert('energy',frame=f)

def steam_mat():
    m=D.materials.new('HAT_BREATH'); m.use_nodes=True; nt=m.node_tree; n=nt.nodes; n.clear(); k=nt.links.new
    def nd(t,**i):
        q=n.new(t)
        for a,b in i.items(): q.inputs[a].default_value=b
        return q
    def ma(op,a,b=None):
        q=n.new('ShaderNodeMath'); q.operation=op; q.use_clamp=op=='MULTIPLY'
        for i,v in enumerate((a,b)):
            if v is None: continue
            if isinstance(v,(int,float)): q.inputs[i].default_value=v
            else: k(v,q.inputs[i])
        return q.outputs[0]
    uv=nd('ShaderNodeTexCoord'); oi=nd('ShaderNodeObjectInfo'); co=nd('ShaderNodeSeparateColor'); k(oi.outputs['Color'],co.inputs[0])
    sub=n.new('ShaderNodeVectorMath'); sub.operation='SUBTRACT'; sub.inputs[1].default_value=(.5,.5,0); k(uv.outputs['UV'],sub.inputs[0]); ln=n.new('ShaderNodeVectorMath'); ln.operation='LENGTH'; k(sub.outputs[0],ln.inputs[0])
    fall=nd('ShaderNodeMapRange',**{'From Min':.5,'From Max':.06}); fall.interpolation_type='SMOOTHSTEP'; k(ln.outputs['Value'],fall.inputs['Value'])
    off=n.new('ShaderNodeCombineXYZ'); k(ma('MULTIPLY',oi.outputs['Random'],1),off.inputs[2]); q=n.new('ShaderNodeMath'); q.operation='MULTIPLY'; q.inputs[1].default_value=37; k(oi.outputs['Random'],q.inputs[0]); k(q.outputs[0],off.inputs[0])
    y=n.new('ShaderNodeMath'); y.operation='MULTIPLY'; y.inputs[1].default_value=-1.6; k(co.outputs[0],y.inputs[0]); k(y.outputs[0],off.inputs[1])
    add=n.new('ShaderNodeVectorMath'); k(uv.outputs['UV'],add.inputs[0]); k(off.outputs[0],add.inputs[1]); tx=nd('ShaderNodeTexNoise',Scale=2.6,Detail=5,Roughness=.58,Distortion=1.1); k(add.outputs[0],tx.inputs['Vector'])
    rp=nd('ShaderNodeMapRange',**{'From Min':.42,'From Max':.74}); rp.interpolation_type='SMOOTHSTEP'; k(tx.outputs[0],rp.inputs['Value'])
    a=ma('MULTIPLY',ma('MULTIPLY',fall.outputs[0],rp.outputs[0]),oi.outputs['Alpha'])
    tr=nd('ShaderNodeBsdfTransparent'); em=nd('ShaderNodeEmission',Color=(1,.74,.46,1),Strength=.07); mx=nd('ShaderNodeMixShader'); k(a,mx.inputs[0]); k(tr.outputs[0],mx.inputs[1]); k(em.outputs[0],mx.inputs[2]); o=nd('ShaderNodeOutputMaterial'); k(mx.outputs[0],o.inputs[0]); return m
SM=steam_mat(); me=D.meshes.new('BREATH'); me.from_pydata([(-.5,0,0),(.5,0,0),(.5,0,1),(-.5,0,1)],[],[(0,1,2,3)]); me.uv_layers.new(name='UVMap'); me.materials.append(SM)
for l,u in zip(me.uv_layers[0].data,((0,0),(1,0),(1,1),(0,1))): l.uv=u
steamcol=D.collections.new('BREATHS'); S.collection.children.link(steamcol); campos={}
for f in range(1,N+1,4): S.frame_set(f); campos[f]=cam.matrix_world.translation.copy()
S.frame_set(1); cp=lambda f: campos[min(537,max(1,(int(f)-1)//4*4+1))]
def breath(p,f,life,w,h,rise,alpha,drift=0,facing=None):
    """render script"""
    o=D.objects.new('BREATH',me); steamcol.objects.link(o); d=(facing or cp(f+life*.4))-p; yaw=math.atan2(d.y,d.x)+math.pi/2; o.visible_shadow=False; o.visible_diffuse=False
    for t,sw,sh,z,a in((0,.55,.25,0,0),(.16,.8,.55,rise*.12,alpha),(.45,1,.85,rise*.42,alpha*.62),(1,1.45,1.2,rise,0)):
        x=f+life*t; o.location=p+V((drift*t,drift*.4*t,z)); o.rotation_euler=(0,0,yaw); o.scale=(w*sw,1,h*sh); o.color=(t*life/90,1,1,a)
        for c in('location','rotation_euler','scale','color'): o.keyframe_insert(c,frame=x)
    for fr,v in((f-1,True),(f,False),(f+life,True)): o.hide_render=v; o.keyframe_insert('hide_render',frame=fr)
    return o

def lay(o,p,f,drop,soft,seed,tilt=.2):
    """render script"""
    K.settle(o,f,drop=drop,tilt=tilt,seed=seed,dur=16); s=o.scale.x
    if 'Settle' in str([k.name for q in o.instance_collection.objects if q.type=='MESH' and q.data.shape_keys for k in q.data.shape_keys.key_blocks]):
        for q in o.instance_collection.objects:
            for x,v in((f+1,0),(f+5,.08),(f+9,.86),(f+13,.78),(f+20,.9),(f+58,1)): q.data.shape_keys.key_blocks['Settle'].value=v; q.data.shape_keys.key_blocks['Settle'].keyframe_insert('value',frame=x)
        return
    for x,xy,z in((f-1,.97,1+soft*.8),(f+4,.97,1+soft*.8),(f+8,1.05,1-soft*.45),(f+13,1.0,1+soft*.12),(f+19,1.02,1-soft*.12),(f+60,1.025,1-soft*.24)):
        o.scale=(s*xy,s*xy,s*z); o.keyframe_insert('scale',frame=x)

for o,p in hats:
    f=WHEN[int(o.name[4:7])]; k=o['kind']; i=int(o.name[4:7]); r=o['role']
    if p.y<4: continue
    lay(o,p,f,.06 if r=='benny' else R.uniform(.09,.15),.17 if 'knit' in k else .09 if 'felt' in k or 'beret' in k or 'trapper' in k else .04,i if not r else 3,tilt=.16 if r=='benny' else .24)
    if r:
        for j in range(9 if r=='benny' else 5): breath(p+V((R.uniform(-.05,.05),R.uniform(-.05,.05),.05)),f+6+j*(7 if r=='benny' else 4),R.uniform(46,70),R.uniform(.12,.2),R.uniform(.2,.34),R.uniform(.14,.26),R.uniform(.35,.5),R.uniform(0,.05))
    elif R.random()<.55: breath(p+V((0,0,.05)),f+4,R.uniform(40,66),R.uniform(.2,.32),R.uniform(.3,.45),R.uniform(.2,.36),R.uniform(.18,.30),R.uniform(-.05,.08))

for o,p in hats:
    if 4<p.y<11.6 and R.random()<.30: f=R.uniform(446,515); breath(p+V((0,0,.06)),f,R.uniform(70,100),R.uniform(.3,.5),R.uniform(.45,.75),R.uniform(.3,.5),R.uniform(.14,.24),R.uniform(.05,.2))
W.finish()

hz=look.haze(.0028,box=((-9.5,-2,0),(9.5,16,5.6))); nt=hz.data.materials[0].node_tree; vol=next(n for n in nt.nodes if n.type=='PRINCIPLED_VOLUME'); tc=nt.nodes.new('ShaderNodeTexCoord'); dv=nt.nodes.new('ShaderNodeVectorMath'); dv.operation='DISTANCE'; dv.inputs[1].default_value=(0,3.9,1.1); mr=nt.nodes.new('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHERSTEP'
for i,v in zip(range(1,5),(.3,5.0,.0085,.0005)): mr.inputs[i].default_value=v
nt.links.new(tc.outputs['Object'],dv.inputs[0]); nt.links.new(dv.outputs['Value'],mr.inputs[0]); nt.links.new(mr.outputs[0],vol.inputs['Density'])
gc.collect(); S.frame_set(1); T.finish(cam)
