import sys,os; sys.path.insert(0,os.path.abspath(os.path.join(os.path.dirname(__file__),'../../lib')))
from s02 import *; from s02_archive import *; import text3d as T, look; from s02_props import place
S,N=begin('02-01',.6); van=load_van(light=2)
R=random.Random(201); O=D.objects; pi=math.pi
def inv(o): o.parent=van; o.matrix_parent_inverse=Matrix(); return o
def key(sock,vals):
    for f,v in vals: sock.default_value=v; sock.keyframe_insert('default_value',frame=f)
def mesh(name,vs,fs,m,smooth=False):
    me=D.meshes.new(name); me.from_pydata(vs,[],fs); me.materials.append(m)
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    return inv(link(D.objects.new(name,me)))
def curve(name,pts,r,m):
    c=D.curves.new(name,'CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=2; s=c.splines.new('NURBS'); s.points.add(len(pts)-1)
    for p,q in zip(s.points,pts): p.co=(*q,1)
    s.use_endpoint_u=True; s.order_u=3; c.materials.append(m); return inv(link(D.objects.new(name,c)))

CUT=166
K1=[
 (1,  (1.75,3.62,1.78), 249,   0, 75, 2.15),
 (48, (1.71,3.28,1.67), 248,  -1, 72, 1.75),
 (90, (1.63,2.42,1.55), 246,  -2, 64, 1.45),
 (128,(1.62,.66,1.66),  243,  -1, 54, 1.85),
 (150,(1.42,-.34,1.80), 240,  -2, 52, .95),
 (165,(1.13,-.86,1.85), 229,  -3, 52, .35)]
K2=[
 (166,(.12,1.10,2.02),  206,   0, 50, .40),
 (192,(.14,.98,1.97),   205,  -2, 50, .82),
 (228,(.14,.90,1.94),   205,  -4, 50, .82),
 (262,(.10,.38,1.92),   202,  -3, 50, .92),
 (292,(.09,.08,1.87),   196,  -4, 50, .90),
 (322,(.10,-.18,1.92),  218, -16, 50, 1.05),
 (344,(.09,-.40,1.95),  235, -32, 50, 1.02),
 (360,(.06,-.52,1.89),  239, -35, 54, .90)]
import s02 as _s
def sp(i,f):
    K=K1 if f<CUT else K2; return _s._spline([(k[0],Vector(k[i]) if i==1 else float(k[i])) for k in K],f)
ks=[]
for f in range(1,N+1):
    p=sp(1,f); y,pt=math.radians(sp(2,f)),math.radians(sp(3,f)); d=Vector((math.cos(y)*math.cos(pt),math.sin(y)*math.cos(pt),math.sin(pt)))
    ks.append((f,V(*p),V(*(p+d)),sp(4,f),sp(5,f)))
cam=camera(ks,N,shake=.5,seed=11,clip=(.02,300)); cam.data.dof.aperture_ratio=1.33
FS=[(1,11),(60,10),(95,8),(128,5.6),(150,2.8),(165,1.6),(166,1.6),(192,3.2),(225,4),(300,4.5),(330,3.2),(360,5)]
bake(cam.data.dof,'aperture_fstop',[math.exp(_s._spline([(a,math.log(b)) for a,b in FS],f)) for f in range(1,N+1)])

m=D.materials['车_外漆']; nt=m.node_tree; pb=lambda nt:next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); b=pb(nt); I=b.inputs; Lk=nt.links.new
if I['Roughness'].is_linked:
    ro=nt.nodes.new('ShaderNodeMath'); ro.operation='MULTIPLY'; ro.inputs[1].default_value=.5; Lk(I['Roughness'].links[0].from_socket,ro.inputs[0]); Lk(ro.outputs[0],I['Roughness'])
else: I['Roughness'].default_value=.18

A=nt.nodes.new
def math_(op,a,b=None,clamp=False):
    n=A('ShaderNodeMath'); n.operation=op; n.use_clamp=clamp
    for i,v in enumerate((a,b)):
        if v is None: continue
        if hasattr(v,'links'): Lk(v,n.inputs[i])
        else: n.inputs[i].default_value=v
    return n.outputs[0]
def rng_(x,a,b,c,d):
    n=A('ShaderNodeMapRange'); n.interpolation_type='SMOOTHSTEP'; Lk(x,n.inputs[0])
    for i,v in enumerate((a,b,c,d)): n.inputs[i+1].default_value=v
    return n.outputs[0]
geo=A('ShaderNodeNewGeometry'); xyz=A('ShaderNodeSeparateXYZ'); Lk(geo.outputs['Position'],xyz.inputs[0]); Z=xyz.outputs[2]
def nz_(scale,detail,stretch=(1,1,1),dist=0):
    mp=A('ShaderNodeMapping'); mp.inputs['Scale'].default_value=stretch; Lk(geo.outputs['Position'],mp.inputs[0]); n=A('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=detail; n.inputs['Distortion'].default_value=dist; n.inputs['Roughness'].default_value=.65; Lk(mp.outputs[0],n.inputs['Vector']); return n.outputs[0]
streak=math_('MULTIPLY',rng_(nz_(26,5,(1,1,.035)),.46,.70,0,1),rng_(nz_(2.3,4),.35,.6,.25,1))
grain=nz_(210,3); cloud=nz_(4.5,8,(1,1,.55),.8)
salt=math_('MULTIPLY',rng_(math_('ADD',cloud,rng_(Z,1.75,.75,-.16,.34)),.52,.70,0,1),rng_(grain,.38,.62,.35,1),True)
def mixc(f,a,col,mode='MIX'):
    n=A('ShaderNodeMix'); n.data_type='RGBA'; n.blend_type=mode
    if hasattr(f,'links'): Lk(f,n.inputs[0])
    else: n.inputs[0].default_value=f
    if hasattr(a,'links'): Lk(a,n.inputs[6])
    else: n.inputs[6].default_value=a
    n.inputs[7].default_value=col; return n.outputs[2]
c0=I['Base Color'].links[0].from_socket if I['Base Color'].is_linked else list(I['Base Color'].default_value)
c1=mixc(1,c0,(.36,.37,.39,1),'MULTIPLY'); c1=mixc(math_('MULTIPLY',streak,.75),c1,(.045,.034,.024,1)); c1=mixc(math_('MULTIPLY',salt,.85),c1,(.34,.33,.31,1)); Lk(c1,I['Base Color'])
rs=I['Roughness'].links[0].from_socket if I['Roughness'].is_linked else I['Roughness'].default_value
Lk(math_('ADD',math_('ADD',rs,math_('MULTIPLY',salt,.6)),math_('MULTIPLY',streak,.22),True),I['Roughness']); Lk(math_('SUBTRACT',1.0,math_('ADD',salt,math_('MULTIPLY',streak,.5)),True),I['Coat Weight'])
I['Coat Roughness'].default_value=.05
def wave(nt,b,strength=.18):
    g=nt.nodes.new('ShaderNodeNewGeometry'); z=nt.nodes.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=7; z.inputs['Detail'].default_value=3; nt.links.new(g.outputs['Position'],z.inputs['Vector'])
    u=nt.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value=strength; u.inputs['Distance'].default_value=.02; nt.links.new(z.outputs[0],u.inputs['Height']); nt.links.new(u.outputs[0],b.inputs['Coat Normal']); nt.links.new(u.outputs[0],b.inputs['Normal'])
wave(nt,b)

wat=D.materials.new('waterbead'); wat.use_nodes=True; nt=wat.node_tree; nt.nodes.clear(); A=nt.nodes.new
fr_=A('ShaderNodeFresnel'); fr_.inputs[0].default_value=1.55; tr=A('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(1,1,1,1); gl=A('ShaderNodeBsdfAnisotropic'); gl.inputs['Roughness'].default_value=.09
ms=A('ShaderNodeMixShader'); ou=A('ShaderNodeOutputMaterial'); nt.links.new(fr_.outputs[0],ms.inputs[0]); nt.links.new(tr.outputs[0],ms.inputs[1]); nt.links.new(gl.outputs[0],ms.inputs[2]); nt.links.new(ms.outputs[0],ou.inputs[0])
sh=O['车身外皮']; Mi=(van.matrix_world.inverted()@sh.matrix_world); Mb=Mi.inverted()
def side(y,z):
    ok,h,n,_=sh.ray_cast(Mb@Vector((2.2,y,z)),(Mb.to_3x3()@Vector((-1,0,0))).normalized())
    if not ok: return None,None
    return Mi@h,(Mi.to_3x3()@n).normalized()
def dome(vs,fs,p,n,r,tall=1.0):
    t=n.cross(Vector((0,0,1))).normalized(); u=t.cross(n); u=u if u.z>0 else -u; i=len(vs); seg=10
    for a,h in((0,0),(.6,.55)):
        for k in range(seg):
            w=2*pi*k/seg; rr=r*math.cos(a*1.25); vs.append(p+t*rr*math.cos(w)+u*rr*tall*math.sin(w)+n*(r*h*.75-.0004))
    vs.append(p+n*r*.55)
    for k in range(seg): j=(k+1)%seg; fs+=[(i+k,i+j,i+seg+j,i+seg+k),(i+seg+k,i+seg+j,i+2*seg)]

O['车身字'].hide_render=True; HERE=os.path.dirname(os.path.abspath(__file__)); G=8; vs=[];fs=[];mi=[];uv=[]
for j in range(4*G+1):
    for i in range(8*G+1):
        y,z=.18+2.54*i/(8*G),2.04-1.02*j/(4*G); p,n=side(y,z); vs.append(p+n*.0011)
for j in range(4*G):
    for i in range(8*G):
        a=j*(8*G+1)+i; fs.append((a,a+8*G+1,a+8*G+2,a+1)); mi.append(j//G*8+i//G); u0,v0=i%G/G,j%G/G; d=1/G; uv.append([(u0,1-v0),(u0,1-v0-d),(u0+d,1-v0-d),(u0+d,1-v0)])
me=D.meshes.new('vinyl'); me.from_pydata(vs,[],fs); l=me.uv_layers.new(name='UV')
for t in range(32):
    m=D.materials.new(f'vinyl{t}'); m.use_nodes=True; nt=m.node_tree; b=pb(nt); im=nt.nodes.new('ShaderNodeTexImage'); im.image=D.images.load(f'{HERE}/sign_{t//8}{t%8}.png',check_existing=True); im.extension='EXTEND'
    hs=nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Value'].default_value=.6; hs.inputs['Saturation'].default_value=.9; nt.links.new(im.outputs[0],hs.inputs['Color']); nt.links.new(hs.outputs[0],b.inputs['Base Color']); nt.links.new(im.outputs[1],b.inputs['Alpha'])
    bu=nt.nodes.new('ShaderNodeBump'); bu.inputs['Distance'].default_value=.0012; bu.inputs['Strength'].default_value=.8; nt.links.new(im.outputs[1],bu.inputs['Height']); nt.links.new(bu.outputs[0],b.inputs['Normal'])
    b.inputs['Roughness'].default_value=.32; b.inputs['Coat Weight'].default_value=.3; b.inputs['Coat Roughness'].default_value=.08; me.materials.append(m)
for p in me.polygons:
    p.material_index=mi[p.index]; p.use_smooth=True
    for li,q in zip(p.loop_indices,uv[p.index]): l.data[li].uv=q
vy=inv(link(D.objects.new('vinyl',me))); vy.visible_shadow=False
blue=mat('peel_blue',(.012,.035,.16),.4); red=mat('peel_red',(.30,.012,.010),.4); gum=mat('peel_back',(.30,.28,.22),.8)
for u,v,w,ln,ang,m in((.143,.202,.030,.055,-70,blue),(.505,.063,.028,.045,60,blue),(.69,.202,.034,.060,-110,blue),(.86,.172,.022,.030,-50,blue),(.215,.690,.030,.05,-80,blue),(.55,.535,.03,.04,110,blue),(.877,.692,.034,.055,-60,blue),(.72,.690,.028,.04,-95,blue),(.05,.44,.02,.035,-120,red),(.60,.345,.024,.04,80,red))[:0]:
    p,n=side(.18+2.54*u,2.04-1.02*v); a=math.radians(ang); t=Vector((0,math.cos(a),math.sin(a))); k=n.cross(t); q=[];ff=[]
    for i in range(9):
        h=i/8*2.6; rr=ln/2.6; e=p+t*(-rr*math.sin(h))+n*(rr*(1-math.cos(h))+.0015); tw=1-.35*i/8; q+=[e-k*w/2*tw,e+k*w/2*tw]
    ff=[(2*i,2*i+1,2*i+3,2*i+2) for i in range(8)]; pe=mesh('peel',q,ff,m,True); so=pe.modifiers.new('s','SOLIDIFY'); so.thickness=.0006
vs=[];fs=[]
for _ in range(2600):
    y,z=R.uniform(-.45,2.8),R.uniform(1.15,2.12); p,n=side(y,z)
    if p and p.x>.85: dome(vs,fs,p,n if n.x>0 else -n,.0012+.0042*R.random()**3,R.uniform(1,1.5))
mesh('beads',vs,fs,wat,True).visible_shadow=False
for k in range(16):
    y=R.uniform(.35,2.45); z=R.uniform(1.75,2.12); t0=R.uniform(-30,110); vs=[];fs=[]; dome(vs,fs,Vector(),Vector((1,0,0)),R.uniform(.0035,.0055),1.7)
    q=mesh('run',vs,fs,wat,True); q.visible_shadow=False; z1=z
    for f in range(1,166,3):
        if f>t0: z1-=max(0,math.sin((f+k*17)*.13))**2*R.uniform(.006,.02)
        p,_n=side(y+.004*math.sin(z1*40+k),max(1.0,z1))
        if p: q.location=p; q.keyframe_insert('location',frame=f)
    linear(q)

COL=[(1,.03,.02),(.05,.9,.08),(1,.42,.03),(.04,.16,1),(1,.05,.5)]
for c,col in enumerate(COL):
    m=mat(f'bulb{c}',(0,0,0),.5,emit=col,power=30); es=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Emission Strength']
    pulse=[(f,1.2+7*(.5+.5*math.sin(f/30*2*pi*.62-c*2*pi/5))**2) for f in range(1,226,4)]; key(es,pulse)
    vs=[];fs=[]
    for row,(x,z0,sag) in enumerate(((2.9,2.75,.35),(3.4,2.05,.3),(3.1,1.35,.22),(4.2,3.4,.5))):
        for i in range(c,44,5):
            y=-4.2+i*.24+row*.07; zz=z0-sag*abs(math.sin((y+row)*1.1)); r=.034; j=len(vs)
            vs+=[Vector((x+r*math.cos(a)*math.sin(h),y+r*math.sin(a)*math.sin(h),zz+1.3*r*math.cos(h))) for h in(.35,1.1,1.95,2.8) for a in[2*pi*e/10 for e in range(10)]]
            fs+=[(j+10*h+e,j+10*h+10+e,j+10*h+10+(e+1)%10,j+10*h+(e+1)%10) for h in range(3) for e in range(10)]+[tuple(j+e for e in range(10)),tuple(j+39-e for e in range(10))]
    q=mesh(f'bulbs{c}',vs,fs,m); q.visible_camera=False; q.visible_diffuse=False; q.visible_shadow=False
    ld=D.lights.new(f'bulbglow{c}','POINT'); ld.color=col; ld.shadow_soft_size=.3; lo=inv(link(D.objects.new(f'key_bulbglow{c}',ld))); lo.visible_camera=False; lo.visible_glossy=False
    for f in range(1,226,4):
        lo.location=(2.6,-1.6+c*1.15,1.9+.25*math.sin(c*2)); ld.energy=.05*(.35+(.5+.5*math.sin(f/30*2*pi*.62-c*2*pi/5))**2); ld.keyframe_insert('energy',frame=f)

w=O['侧窗1']; g=w.data.materials[0].copy(); w.data.materials[0]=g; nt=g.node_tree; ou=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'); s0=ou.inputs[0].links[0].from_socket
mx=nt.nodes.new('ShaderNodeMixShader'); tt=nt.nodes.new('ShaderNodeBsdfTransparent'); nt.links.new(s0,mx.inputs[1]); nt.links.new(tt.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],ou.inputs[0]); key(mx.inputs[0],((1,0),(156,0),(165,1)))
for f,h in((1,False),(166,True)): w.hide_render=h; w.keyframe_insert('hide_render',frame=f)

wx=lambda z:-(.95-.114*(z-1.42))
fog=D.materials.new('fogglass'); fog.use_nodes=True; nt=fog.node_tree; nt.nodes.clear(); A=nt.nodes.new; Lk=nt.links.new
tc=A('ShaderNodeTexCoord'); nz=A('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=3.2; nz.inputs['Detail'].default_value=6; Lk(tc.outputs['Object'],nz.inputs['Vector'])
mr=A('ShaderNodeMapRange'); mr.inputs[1].default_value=.3; mr.inputs[2].default_value=.65; mr.inputs[3].default_value=.45; mr.inputs[4].default_value=.86; Lk(nz.outputs[0],mr.inputs[0])
tr=A('ShaderNodeBsdfTransparent'); tl=A('ShaderNodeBsdfTranslucent'); tl.inputs[0].default_value=(.55,.62,.7,1); df=A('ShaderNodeBsdfDiffuse'); df.inputs[0].default_value=(.3,.36,.42,1); ad=A('ShaderNodeMixShader'); ad.inputs[0].default_value=.4
ms=A('ShaderNodeMixShader'); ou=A('ShaderNodeOutputMaterial'); Lk(tl.outputs[0],ad.inputs[1]); Lk(df.outputs[0],ad.inputs[2]); Lk(mr.outputs[0],ms.inputs[0]); Lk(tr.outputs[0],ms.inputs[1]); Lk(ad.outputs[0],ms.inputs[2]); Lk(ms.outputs[0],ou.inputs[0])
mesh('fog',[(wx(z)+.008,y,z) for y,z in((-1.97,1.44),(-.64,1.44),(-.64,2.1),(-1.40,2.1))],[(0,1,2,3)],fog).visible_shadow=False

A=archive(van,light=0)
sl=photo(0,.165,seed=5); sl.name='heat_out'; inv(sl); sl.data.materials[0]=D.materials['暖气报修条'].copy()
sl.location=(-.752,-.20,1.755); sl.rotation_euler=(pi/2+.1,-.07,pi/2)
for i,o in enumerate(A['prints']):
    e=o.rotation_euler.copy()
    for f in range(166,346,5): o.rotation_euler=(e.x+.012*math.sin(f*.11+i),e.y+.010*math.sin(f*.083+i*2),e.z); o.keyframe_insert('rotation_euler',frame=f)

for n in('空杯3','杯身.002'):
    if n in O and O[n].parent in(van,None): O[n].location.y+=.2
rec=O['录音面板']; me=rec.data; uv=me.uv_layers[0].data; Mr=van.matrix_world.inverted()@rec.matrix_world
def at(u,v):
    l=min(range(len(uv)),key=lambda i:(uv[i].uv.x-u)**2+(uv[i].uv.y-v)**2); return Mr@me.vertices[me.loops[l].vertex_index].co
p0,pu,pv_=at(0,0),at(1,0),at(0,1); eu,ev=pu-p0,pv_-p0; nn=eu.cross(ev).normalized(); black=mat('vu_off',(.002,.01,.006),.5)
for k in range(8):
    c=p0+eu*((414+43*k)/1024)+ev*(1-58/256)+nn*.0012; h=ev*(-122/256); q=mesh('vu',[-eu*.0155,eu*.0155,eu*.0155+h,-eu*.0155+h],[(0,1,2,3)],black); q.location=c; q.visible_shadow=False
    for f in range(166,N+1,3):
        s=.35+.55*abs(noise.noise((f*.09,k*2.7,3)))*1.6; q.scale=(1,1,1); q.scale=(1,1,min(.97,s)); q.keyframe_insert('scale',frame=f)
O['长焦相机_原点'].rotation_euler.z-=math.radians(40)
for n,base in(('灯_屏1',1),('灯_屏2',1)):
    ld=O[n].data; e=ld.energy
    for f in range(200,N+1,4): ld.energy=e*(1+.12*noise.noise((f*.17,base,len(n)))); ld.keyframe_insert('energy',frame=f)

cl=O['黑布套']; su=cl.modifiers.new('sub','SUBSURF'); su.subdivision_type='SIMPLE'; su.levels=su.render_levels=2
for n,sc,st in(('fold',.045,.011),('crease',.013,.0035)):
    tx=D.textures.new(n,'CLOUDS'); tx.noise_scale=sc; tx.noise_depth=2; dp=cl.modifiers.new(n,'DISPLACE'); dp.texture=tx; dp.strength=st; dp.mid_level=.35; dp.texture_coords='LOCAL'

seat=O['副驾驶座']; Si=van.matrix_world.inverted()@seat.matrix_world; Sb=Si.inverted()
def on_seat(x,y):
    ok,h,n,_=seat.ray_cast(Sb@Vector((x,y,1.45)),(Sb.to_3x3()@Vector((0,0,-1))).normalized()); return (Si@h,(Si.to_3x3()@n).normalized()) if ok else (None,None)
for n,x,y,rz,up in(('clipboard',-.16,-1.12,.5,.004),('pen_blue',-.15,-1.10,1.3,.030),('cassette',-.66,-1.20,.8,.002),('cassette',-.63,-1.28,-.4,.002),('note_sheet',-.60,-1.12,.3,.001),('round_spectacles',-.20,-1.32,2.4,.004),('pencil_used',-.60,-1.36,1.1,.003)):
    h,nr=on_seat(x,y)
    if h is None or h.z<.95: continue
    o=place(n,h+nr*up,parent=van); o.rotation_mode='QUATERNION'; o.rotation_quaternion=nr.to_track_quat('Z','Y')@Euler((0,0,rz)).to_quaternion(); print('seat',n,[round(v,2) for v in h])
for c,(col,x) in enumerate((((1,.25,.05),-.55),((.1,.35,1),-.05),((1,.04,.12),-.3))):
    ld=D.lights.new('lensglow','POINT'); ld.color=col; ld.shadow_soft_size=.1; lo=inv(link(O.new('key_lensglow',ld))); lo.location=(x,-1.72+.06*c,1.80); lo.visible_camera=False
    for f in range(300,N+1,3): ld.energy=.22*ease(305,335,f)*(.35+(.5+.5*math.sin(f/30*2*pi*.62-c*2.1))**2); ld.keyframe_insert('energy',frame=f)
ld=D.lights.new('lcdglow','POINT'); ld.color=(.6,.85,1); ld.energy=.12; ld.shadow_soft_size=.03; lo=link(O.new('key_lcd',ld)); lo.parent=O['相机小屏']; lo.location=(0,0,.12); lo.visible_camera=False
breath(V(-.12,-.30,1.70),300,dir=(-.05,.10,.16),size=.13,power=.22,seed=2)
snow((8.4,-26),(9,14,6),N,density=5,speed=1.0,flake=.0055,seed=21,keepout=(9.1,11.3,-29.1,-23,2.7))
snow((8.3,-26.4),(1.2,6,3),N,density=60,speed=.9,wind=(.12,.3),flake=.006,seed=22,keepout=(9.12,11.3,-29.1,-23,2.7))
b=next(n for n in D.materials['snowflake'].node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs; b['Emission Color'].default_value=(1,.86,.7,1); b['Emission Strength'].default_value=.6

def lamp(n,loc,to,e,size,col,spread=pi):
    ld=D.lights.new(n,'AREA'); ld.shape='DISK'; ld.size=size; ld.energy=e; ld.color=col; ld.spread=spread; o=inv(link(D.objects.new(n,ld))); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; return o

for n,e,scr,k in(('灯_屏1',.35,'屏1',.75),('灯_屏2',.03,'屏2',.18)):
    ld=O[n].data; ld.color=(.45,.82,1)
    from bpy_extras import anim_utils
    if ld.animation_data and ld.animation_data.action:
        for c in anim_utils.action_get_channelbag_for_slot(ld.animation_data.action,ld.animation_data.action_slot).fcurves:
            for q in c.keyframe_points: q.co.y*=e; q.handle_left.y*=e; q.handle_right.y*=e
    ld.energy*=e; pb(D.materials[scr].node_tree).inputs['Emission Strength'].default_value*=k
look.lowkey(key=['key_','灯_屏'],fill=.05)
for o in D.objects:
    if o.type=='LIGHT' and o.name.split('.')[0] in('sl','sl0') and (o.matrix_world.translation-V(1,1,2)).length<40: o.hide_render=True; print('off',o.name)
lamp('key_street',(1.75,-2.7,3.05),(1.0,1.5,1.60),17,.16,(1,.58,.26),.75)
lamp('key_clip',(-.44,-.33,2.24),(-.76,.35,1.93),.55,.05,(1,.66,.36),2.2).visible_glossy=False
lamp('key_windscreen',(.10,-1.78,1.92),(-.38,-1.2,1.3),.45,.16,(1,.58,.27),1.6).visible_glossy=True
if S.world and S.world.node_tree:
    for x in S.world.node_tree.nodes:
        if x.type=='BACKGROUND' and not x.inputs['Strength'].is_linked: x.inputs['Strength'].default_value*=.2
used={m.name for o in [van,*van.children_recursive] if getattr(o.data,'materials',None) is not None for m in o.data.materials if m}
look.wear(.15,only=used-{'waterbead','车_外漆','fogglass'},skip=('bulb',),bevel=.0012)
a,b=V(.86,2.84,.76),V(-.86,-.36,2.44); pass
T.name_card('Haggerty',241,297); T.name_card('Priya',301,357)
end('02-01',cam)
