import sys,os
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'));sys.path.insert(0,os.path.join(ROOT,'lib'))
from s23 import *
from look23 import look as light23
from p23_noodles import noodles
from p23_tray import tray,corner
import look,bmesh
import text3d as T

END=270;SNAP=9;TAP=247
begin(END);light23('door');S.view_settings.exposure=1.9
def bake(o,path,fn,f0=1,f1=END+1,idx=-1):
    for f in range(f0,f1+1):
        v=fn(f)
        if idx>=0:getattr(o,path)[idx]=v
        else:setattr(o,path,v)
        o.keyframe_insert(path,index=idx,frame=f)
WARM=(1,.60,.25);KN=[(8.5,1.0),(16,.8),(23.5,1.15)]

H=O('门_浴室_铰链');H0=H.rotation_euler.z;leaf=O('门_浴室');me=leaf.data=leaf.data.copy();IW=leaf.matrix_world.inverted()
for v in me.vertices:
    w=leaf.matrix_world@v.co
    if w.z<.1:w.z=.026;v.co=IW@w
def swing(f):
    if f<23.5:return 0
    t=(f-23.5)/FPS;a=17*(1-math.exp(-7*t))+41*sm((t-.25)/1.45);return a+.7*math.sin(t*15)*math.exp(-t*3)+.5*math.sin(t*19)*sm((t-.35)/.4)*(1-sm((t-1.7)/.6))
def shake(f):return sum(a*math.exp(-(f-k)/FPS*10)*math.cos(2*math.pi*9.5*(f-k)/FPS+.4) for k,a in KN if f>=k)
bake(H,'rotation_euler',lambda f:H0+math.radians(.6*shake(f)*(f<23.5)+swing(f)),idx=2);interp(H)
for n in('门_浴室把手.001','门_浴室把手'):
    o=O(n);o.data=o.data.copy();mw=o.matrix_world.copy();c=sum(((mw@V(b)) for b in o.bound_box),V())/8;lc=mw.inverted()@c;o.data.transform(Matrix.Translation(-lc));o.matrix_world=mw@Matrix.Translation(lc);o.rotation_mode='XYZ';r0=o.rotation_euler.copy();ax=(o.matrix_world.to_3x3().inverted()@V((1,0,0)));i=max(range(3),key=lambda j:abs(ax[j]))
    bake(o,'rotation_euler',lambda f:r0[i]+.30*sum(a*math.exp(-(f-k)/FPS*7)*math.sin((f-k)/FPS*70) for k,a in KN if f>=k),idx=i);interp(o)

c=corner(lamp=.22);t=tray(at=(2.60,.74,c.z),items=('spoon','soy','glass','napkin','cloche'));n=noodles(at=t.bowl,rz=t.root.rotation_euler.z)
n.serve(t,fall=TAP,start=193,end=END)
W=D.materials['P23 painted wood']
def box(name,a,b,mat):
    a,b=V(a),V(b);me=D.meshes.new(name);me.from_pydata([(x,y,z) for x in(a.x,b.x) for y in(a.y,b.y) for z in(a.z,b.z)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]);me.materials.append(mat);o=link(D.objects.new(name,me));q=o.modifiers.new('b','BEVEL');q.width=.005;q.segments=3;return o
for a,b in(((3.45,.385,0),(3.482,.480,2.09)),((3.45,1.300,0),(3.482,1.395,2.09)),((3.45,.385,2.09),(3.486,1.395,2.19))):box('door_casing',a,b,W)
for x in(.27,.63):
    for y in(.12,.48):box('night_leg',(x-.016,y-.016,0),(x+.016,y+.016,.25),D.materials['P23 night table'])
box('hall_ceiling',(-1.2,-2.2,2.9),(3.36,3.6,2.95),W)

WARM=(1,.60,.26)
def principled(n,c,r):
    m=D.materials.new(n);m.use_nodes=True;b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;return m
def snap(idb,path,v):key(idb,path,[(1,0.),(SNAP-1,0.),(SNAP,v*.55),(SNAP+1,v*.28),(SNAP+4,v)],'LINEAR')
bx,by,bz=t.bowl;rim=bz+.080
kl=area((bx-.72,by+.66,bz+.56),(bx,by,bz+.05),4.4,.16,(1,.77,.52),'KEY_warm')
for y,e in((-.30,.45),(.34,.65)):
    a=area((bx-.55,by+y,bz+.20),(bx,by,bz+.06),e,.17,(1,.66,.34),'soup_glow');a.data.shape='RECTANGLE';a.data.size_y=.5;a.visible_glossy=False
area((3.95,.25,.80),(bx,by,bz+.06),2.4,.35,(.56,.76,1),'bath_day')
d=D.lights.new('door_key','SPOT');d.energy=95;d.color=WARM;d.spot_size=math.radians(38);d.spot_blend=.6;d.shadow_soft_size=.06;o=link(D.objects.new('door_key',d));o.location=(1.55,1.80,1.05);o.rotation_euler=(V((4.15,.62,0))-o.location).to_track_quat('-Z','Y').to_euler();o.visible_camera=False
h=area((3.472,.89,.022),(4.2,.89,0),.42,.74,WARM,'crack');h.data.shape='RECTANGLE';h.data.size_y=.010
area((4.10,2.45,.95),(3.42,.80,.25),2.2,.30,(.62,.80,1),'door_rake')
for o in [o for o in D.objects if o.type=='LIGHT']:
    if o.name.startswith(('窗_','屋_','浴_壁灯')) or o.name=='太阳':o.data.energy*=.16
    if o.data.energy>0:snap(o.data,'energy',o.data.energy)
e=h.data.energy;key(h.data,'energy',[(24,e),(44,0)])
sk=S.world.node_tree.nodes['日'].inputs['Strength'];v=sk.default_value*.16;skey(sk,[(1,0),(SNAP-1,0),(SNAP+4,v)]);interp(S.world.node_tree)
sh=D.materials['P23 lampshade'];q=next(x for x in sh.node_tree.nodes if x.type=='BSDF_PRINCIPLED').inputs['Emission Color'];col=tuple(q.default_value);skey(q,[(1,(0,0,0,1)),(SNAP-1,(0,0,0,1)),(SNAP,col)]);interp(sh.node_tree,'CONSTANT')
for o in D.objects:
    if o.name.startswith('门_浴室') and o.type=='MESH' and any(m and m.name.startswith('木作') for m in o.data.materials):o.data=o.data.copy();o.data.materials.clear();o.data.materials.append(W)
for o in D.objects:
    if o.name.startswith('外_'):o.hide_render=o.hide_viewport=True

def puddle():
    st=.0125;n0=V((3.47,.12));nx,ny=int(1.95/st),int(2.1/st);idx={};vs=[]
    for j in range(ny):
        for i in range(nx):
            x,y=n0.x+i*st,n0.y+j*st;d=noise.fractal((x*1.7+3,y*1.7,4.2),.9,2,3)+.42-1.5*max(0,abs(x-4.15)-.52)-1.5*max(0,abs(y-.95)-.62)
            if d>0:idx[i,j]=len(vs);vs.append((x,y,.0008+.0016*min(1,d*7)))
    fs=[[idx[k] for k in((i,j),(i+1,j),(i+1,j+1),(i,j+1))] for (i,j) in idx if all(k in idx for k in((i+1,j),(i+1,j+1),(i,j+1)))]
    me=D.meshes.new('puddle');me.from_pydata(vs,[],fs);me.polygons.foreach_set('use_smooth',[True]*len(fs));me.materials.append(D.materials['积水']);o=link(D.objects.new('puddle',me))
    for k,a in KN:
        q=o.modifiers.new('w','WAVE');q.start_position_x,q.start_position_y=3.46,.89;q.time_offset=k;q.lifetime=70;q.damping_time=45;q.speed=.030;q.width=.075;q.narrowness=55;q.height=.0016*a;q.falloff_radius=1.9;q.use_normal=False
    t=D.textures.new('pw','CLOUDS');t.noise_scale=.12;e=link(D.objects.new('pwE',None));q=o.modifiers.new('d','DISPLACE');q.texture=t;q.texture_coords='OBJECT';q.texture_coords_object=e;q.strength=.0006;q.direction='Z';key(e,'location',[(1,(0,0,0)),(END,(.2,.1,.5))],'LINEAR')
puddle()
def ball(name,r,mat,seg=10):
    bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=seg,v_segments=seg//2+1,radius=r);me=D.meshes.new(name);bm.to_mesh(me);bm.free();me.materials.append(mat);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));return me
R=rnd(8);wm=mat_water('spray');dm=[ball('d%d'%i,r,wm,8) for i,r in enumerate((.0020,.0028,.0040))]
for k,a in KN:
    for i in range(12):
        o=link(D.objects.new('spray',dm[i%3]));p=V((3.45,.89+R.uniform(-.38,.38),R.uniform(.15,1.5)));v=V((R.uniform(.4,1.2)*a,R.uniform(-.4,.4),R.uniform(-.2,.8)));f0=f=round(k);q=p
        while q.z>.004 and f<f0+30:t=(f-f0)/FPS;q=p+v*t+V((0,0,-4.9*t*t));o.location=q;o.keyframe_insert('location',frame=f);f+=1
        interp(o);born(o,f0,f-1)
hide('浴室_蒸汽');look.haze(.012,box=((3.47,.06,.01),(7.03,2.98,2.88)))
if os.environ.get('S23_NOSTEAM'):O('LOOK_HAZE').hide_render=True

K=lambda f,at,to,mm,fs,fo=None:dict(f=f,at=at,to=to,mm=mm,fstop=fs,focus=fo)
cam=camera([K(1,(5.02,.96,.225),(3.42,.80,.130),44,4,(3.44,.75,.03)),K(26,(4.90,.86,.215),(3.42,.72,.140),44,4,(3.44,.72,.03)),K(62,(4.36,.665,.205),(bx+.3,by-.01,.13),50,4.5,(bx,by,rim)),
 K(98,(3.70,.590,.275),(bx+.02,by+.01,rim-.024),62,5.6,(bx,by,rim)),K(130,(3.42,.560,.350),(bx+.01,by+.005,rim-.022),76,8,(bx+.03,by-.01,rim)),K(200,(3.35,.60,.375),(bx+.01,by+.005,rim-.018),84,9,(bx+.04,by-.01,rim)),
 K(247,(3.355,.645,.370),(bx+.03,by,rim-.040),74,9,(bx+.055,by-.01,rim-.01)),K(270,(3.35,.67,.368),(bx+.03,by,rim-.038),74,9,(bx+.05,by-.01,rim-.005))],hand=.22,seed=8)
def ember():
    """render script"""
    S.frame_set(1);C=cam.matrix_world;w=36/cam.data.lens;d=(C.to_3x3()@V(((.493-.5)*w,(.4195-.5)*w*9/16,-1))).normalized();o0=C.translation;X=3.490;p=o0+d*((X-o0.x)/d.x)
    m=principled('firefly_ember',(0,0,0),1);b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED').inputs;N=48
    me=D.meshes.new('ember');me.from_pydata([(0,math.cos(2*math.pi*k/N),math.sin(2*math.pi*k/N)) for k in range(N)],[],[tuple(range(N))]);me.materials.append(m);o=link(D.objects.new('ember',me));born(o,1,SNAP)
    for f in range(1,SNAP+1):
        u=sm((f-2.5)/5.5);o.location=(p+V((0,-.008,-.0012))*(f-1)).lerp(V((X,.89,.020)),u);o.scale=(1,EMB+(.375-EMB)*u**1.6,EMB+(.0055-EMB)*sm(u*1.6));o.keyframe_insert('location',frame=f);o.keyframe_insert('scale',frame=f)
        b['Emission Color'].default_value=(1,.05+.42*u,.008+.14*u,1);b['Emission Color'].keyframe_insert('default_value',frame=f);b['Emission Strength'].default_value=.85+1.0*u;b['Emission Strength'].keyframe_insert('default_value',frame=f)
    interp(o);interp(m.node_tree)
EMB=.026;ember()
look.wear(.6,skip=('firefly','spray','积水','漫水','混了'))
T.speak('玛姬','面要坨了！',start=228,dur=42);T.finish(cam)
