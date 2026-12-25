"""render script"""
import sys,os; sys.path.insert(0,os.path.abspath(os.path.join(os.path.dirname(__file__),'../../lib')))
from s02 import *; import text3d as T, s02, look, s02_glass as G, hero
S,N=begin('02-03',.6); van=load_van(light=3); O=D.objects
R=random.Random(203); rad=math.radians

aim=G.aim
K=[(1,(10.24,-25.52,1.80),18.5,-4.0,52),(80,(10.22,-25.40,1.83),20.5,-2.8,64),(170,(10.20,-25.26,1.85),21.3,-2.6,70),(245,(10.19,-25.15,1.85),23,-2.8,66),
   (305,(10.18,-25.06,1.85),26.5,-2.8,58),(345,(10.18,-24.99,1.85),30,-2.6,53),(385,(10.19,-24.96,1.85),26,-2.4,55),(425,(10.20,-24.92,1.86),22.4,-3.0,68),(480,(10.20,-24.84,1.86),21.8,-3.7,82)]
def pose(f): return s02._spline([(k[0],Vector(k[1])) for k in K],f)
cam=camera([(f,p,aim(p,d,e),z,20) for f,p,d,e,z in K],N,shake=.5,seed=23,fstop=8)

PUFF=[(31,11.5,-6.5,.075),(47,15,2.2,.085),(64,30,3.0,.090),(121,10,-1.5,.115),(140,32,4.2,.110),(158,17,5.0,.120),(178,8,-7.5,.135),(210,36,3.4,.130),(236,13,2.0,.145),(260,38,-7,.150),(282,16,-5.5,.155),(302,33,4.2,.150),(318,20,2.5,.175),(330,31,-4.0,.200),(340,24,-2.0,.25),(352,27,0,.36)]
SWEEP=[(.455,.070,-42,37,397,411),(.360,.075,36,-37,416,429),(.541,.0068,-31,20,398,409),(.559,.0062,-27,11,399,408),(.575,.0045,-22,1,400,407)]
RUNS=[(R.uniform(-.27,.30),R.uniform(-.06,.18),R.uniform(.06,.20),q,R.uniform(.0017,.0036)) for q in (-60,-20,40,95,150,190,225,255,285,310,335,352,366,380,428,436)]
FINGERS=[(.155,.055,.35,.0085),(.176,.066,.28,.0088),(.197,.062,.18,.0082),(-.165,-.035,-.5,.0095),(-.02,.135,.1,.0080)]
GL=O['前挡玻璃']; Gl=G.build(GL,N,pose,PUFF,SWEEP,RUNS,FINGERS,origin=(415,23,-1.5)); Gi=GL.matrix_world.inverted(); glass,gframe,Net=Gl.glass,Gl.gframe,G.Net
for i,(f,d,e,r) in enumerate(PUFF[:13]):
    q=glass(pose(f),d,e); s0=q+Vector((.10,-.42,-.16)); breath(s0,max(1,f-9),dir=(q-s0)*.8,size=.10+r*.4,life=20,power=.10,seed=i+1)

def under(o,r):
    while o:
        if o.name==r: return True
        o=o.parent
for o in list(O):
    if under(o,'HEARSE_ROOT') or o.name=='hl2': o.hide_render=o.hide_viewport=True; o.name='old_'+o.name
H=link(D.objects.new('HEARSE_MOVE',None)); SP=link(D.objects.new('HEARSE_SPRUNG',None)); SP.parent=H; SP.rotation_mode='XYZ'
HH=hero.add('hearse',at=(0,.70,0),rotz=180,parent=H,lod=True)
for c_ in D.collections:
    if c_.name.startswith('HERO_hearse'): c_.hide_render=c_.hide_viewport=False
part=lambda k: HH[k+'_LOD']; HR,HB=part('HEARSE_ROOT'),part('HEARSE_BODY'); hb0=HB.location.copy(); HR['dust']=.25; HR['salt']=.35; HR['wet']=.6
bpy.context.view_layer.update(); RA=part('WHEEL_RL').matrix_world.translation.y; WB=3.70; WR=.3815
F_GO=fr(6); yT=-7.9; RT=5.6
pts=[]
for i in range(401): u=i/400; pts.append((2.7*u*u*(3-2*u),RA+u*(-4.3-RA)))
for i in range(1,101): pts.append((2.7,-4.3+(yT+4.3)*i/100))
for i in range(1,301): a=i/300*math.pi/2; pts.append((2.7-RT*(1-math.cos(a)),yT-RT*math.sin(a)))
pts.append((2.7-RT-40,yT-RT))
cum=[0]
for a,b in zip(pts,pts[1:]): cum.append(cum[-1]+math.dist(a,b))
import bisect
def along(s):
    i=min(len(pts)-2,max(0,bisect.bisect_right(cum,s)-1)); u=(s-cum[i])/(cum[i+1]-cum[i]); a,b=pts[i],pts[i+1]
    return Vector((lerp(a[0],b[0],u),lerp(a[1],b[1],u))),i
def head(s):
    a,b=along(max(0,s-.45))[0],along(s+.45)[0]; d=b-a; return math.atan2(d.x,-d.y)
def speed(t): return 0 if t<6 else 3.22*ease(6,9.6,t)**.62+5.3*ease(12.0,13.0,t)
s=0; HM=[]; ph=lambda t,c,w,z:math.exp(-z*(t-c))*math.sin(w*(t-c)) if t>c else 0
for f in range(1,N+1):
    t=(f-1)/30; v=speed(t); s+=v/30; p,_=along(s); h=head(s) if s>0 else 0; acc=(speed(t+.05)-speed(t-.05))/.1
    fw=Vector((math.sin(h),-math.cos(h))); q=p+fw*RA; yaw=(head(s+.5)-head(max(0,s-.5)))
    H.location=(q.x,q.y,0); H.rotation_euler=(0,0,h)
    pitch=-acc*.0042+.0035*ph(t,1.90,14,4)-.004*ph(t,.45,10,3)+(.0016*math.sin(t*11.3)+.0012*math.sin(t*17.9+1))*min(1,v/3)
    roll=yaw*v*.010+.011*ph(t,.40,9,2.6)-.009*ph(t,1.90,15,3.5)
    SP.rotation_euler=(pitch,roll,0); SP.location=(0,0,-.012*ease(.2,.9,t)+.003*math.sin(t*9.1)*min(1,v/3))
    HB.rotation_euler=(-pitch,-roll,0); HB.location=hb0+SP.location
    for o,pa in((H,'location'),(H,'rotation_euler'),(SP,'rotation_euler'),(SP,'location'),(HB,'rotation_euler'),(HB,'location')): o.keyframe_insert(pa,frame=f)
    steer=math.atan(yaw*WB)*.9 if s>0 else .32*ease(5.0,6.0,t)
    if s>0 and s<.8: steer=lerp(.32,steer,s/.8)
    for w in('FL','FR','RL','RR'):
        o=part('WHEEL_'+w); o.rotation_euler.x=-s/WR; o.keyframe_insert('rotation_euler',frame=f)
        if w[0]=='F': o=part('STEER_'+w); o.rotation_euler.z=steer; o.keyframe_insert('rotation_euler',frame=f)
    HM.append((q.copy(),h))
bpy.context.view_layer.update()
def on(name,o): o.parent=SP; o.name=name; return o
door=part('DOOR_FL'); bake(door,'rotation_euler',[-rad(60+3*math.sin(f/9)*(1-ease(1,26,f)))*(1-ease(38,58,f)**1.25) for f in range(1,121)],2)

def keys(sock,ks,step=False):
    for f,v in ks: sock.default_value=v; sock.keyframe_insert('default_value',frame=f)
    if step:
        a=sock.id_data.animation_data.action
        for fc in T._fc(sock.id_data):
            if fc.data_path==sock.path_from_id('default_value'):
                for q in fc.keyframe_points: q.interpolation='CONSTANT'
HOME=set()
def lamp(name,kind,loc,energy,color,parent=SP,rot=(0,0,0),size=.05,spot=None):
    ld=D.lights.new(name,kind); ld.color=color; ld.energy=energy
    if kind=='SPOT': ld.spot_size,ld.spot_blend,ld.shadow_soft_size=spot[0],spot[1],size
    elif kind=='POINT': ld.shadow_soft_size=size
    o=link(D.objects.new(name,ld)); o.parent=parent; o.location=loc; o.rotation_euler=rot; o.visible_camera=False; o.visible_transmission=False; HOME.add(o.name); return o
def ekeys(o,ks):
    for f,v in ks: o.data.energy=v; o.data.keyframe_insert('energy',frame=f)
def switch(name,ks,step=False):
    for f,v in ks: HR[name]=float(v); HR.keyframe_insert(f'["{name}"]',frame=f)
    if step:
        for fc in T._fc(HR):
            if fc.data_path==f'["{name}"]':
                for q in fc.keyframe_points: q.interpolation='CONSTANT'
B0=290; bk=[(1,0)]
for i in range(5): bk+=[(B0+20*i,1),(B0+20*i+10,0)]
switch('turn_r',bk,True)
for n_ in('head','drl'): switch(n_,[(1,0),(80,0),(97,1)])
switch('tail',[(1,0),(74,0),(76,1)]); switch('plate',[(1,0),(74,0),(76,1)]); switch('brake',[(1,0),(74,0),(76,1),(172,1),(181,0)])
ekeys(lamp('dome','POINT',(0,.35,1.55),0,(1,.72,.42),size=.05),[(1,7),(58,7),(66,6),(98,0)])

def rbox(name,x,y0,y1,prof,m,parent):
    vs=[(sx*a,y,z) for y in(y0,y0+.05,y1-.05,y1) for a,z in prof for sx in(1,)]; k=len(prof)
    vs=[]; ring=[(a,z) for a,z in prof]+[(-a,z) for a,z in reversed(prof)]; k=len(ring)
    for y,s_ in((y0,.9),(y0+.06,1),(y1-.06,1),(y1,.9)): vs+=[(a*x*s_,y,z) for a,z in ring]
    fs=[(j*k+i,j*k+(i+1)%k,(j+1)*k+(i+1)%k,(j+1)*k+i) for j in range(3) for i in range(k)]+[tuple(range(k-1,-1,-1)),tuple(range(3*k,4*k))]
    me=D.meshes.new(name); me.from_pydata(vs,[],fs); me.materials.append(m); o=link(D.objects.new(name,me)); o.parent=parent; bv=o.modifiers.new('b','BEVEL'); bv.width=.012; bv.segments=2; return o
rbox('casket',.34,1.44,3.52,[(.86,.71),(.92,.78),(.88,.82),(.95,1.08),(1,1.11),(1,1.15),(.92,1.17),(.72,1.27),(.35,1.31)],mat('casket_bronze',(.20,.115,.055),.24,.85,coat=.6),SP)
lamp('casket_lamp','POINT',(0,2.3,1.62),3.0,(1,.66,.36),size=.08)
HR['tint']=.35

def bleed(name,loc,col,size,ks):
    g=Net(name); tc=g.n('ShaderNodeTexCoord').outputs['Object']; ln=g.n('ShaderNodeVectorMath'); ln.operation='LENGTH'; g.l(tc,ln.inputs[0]); r=ln.outputs['Value']
    a=g.M('POWER',g.M('SUBTRACT',1,r,clamp=True),3.2); em_=g.n('ShaderNodeEmission'); em_.inputs[0].default_value=(*col,1); g.l(g.M('MULTIPLY',a,g.value(ks)),em_.inputs[1]); ad=g.n('ShaderNodeAddShader'); g.l(em_.outputs[0],ad.inputs[0]); g.l(g.n('ShaderNodeBsdfTransparent').outputs[0],ad.inputs[1]); ou=g.n('ShaderNodeOutputMaterial'); g.l(ad.outputs[0],ou.inputs[0])
    me=D.meshes.new(name); me.from_pydata([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[],[(0,1,2,3)]); me.materials.append(g.m); o=link(D.objects.new(name,me)); o.parent=SP; o.location=loc; o.scale=(size,)*3; o.visible_shadow=False; o.visible_diffuse=False
    c=o.constraints.new('TRACK_TO'); c.track_axis='TRACK_Z'; c.up_axis='UP_Y'; c.target=cam; return o
blinkon=lambda f: float(any(B0+20*i<=f<B0+20*i+10 for i in range(5)))
bleed('bleed_amber',(-.90,-2.45,.78),(1,.30,.015),1.7,[blinkon(f)*(1.0+4.2*ease(300,335,f))*(1-.7*ease(354,376,f)) for f in range(1,N+1)])
bleed('bleed_white',(0,-2.6,.78),(.8,.9,1),1.5,[ease(83,97,f)*(.04+.16*ease(200,310,f)) for f in range(1,N+1)])

bus=O['coach'].copy(); link(bus); bus.name='bus_wipe'; bus.rotation_euler=(0,0,math.pi/2); LAMP=O['coach.001'].copy(); LAMP.name='bus_lamp'; LAMP.data=O['coach.001'].data.copy(); link(LAMP); LAMP.parent=bus; LAMP.location=(1.75,0,2.2); LAMP.rotation_euler=(rad(-55),0,rad(-90)); LAMP.data.energy=22
BV=10.9; t0=11.85
for f in range(1,N+1):
    t=(f-1)/30; x=4.9-6.25+BV*(t-t0)
    bus.location=(max(x,-60),-17.75,.012*math.sin(t*8)); bus.rotation_euler[0]=.004*math.sin(t*6.3); bus.keyframe_insert('location',frame=f); bus.keyframe_insert('rotation_euler',frame=f)
hide_until(bus,fr(9.5)); LAMP.hide_render=False
for f,h_ in((0,True),(fr(9.5),False)): LAMP.hide_render=h_; LAMP.keyframe_insert('hide_render',frame=f)

def dry():
    m=mat('dry_road',(.60,.58,.54),1.0); t=m.node_tree; b=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED'); b.inputs['Specular IOR Level'].default_value=.05
    n=t.nodes.new; l=t.links.new; tc=n('ShaderNodeTexCoord'); a=n('ShaderNodeTexNoise'); a.inputs['Scale'].default_value=9; a.inputs['Detail'].default_value=8; l(tc.outputs['Object'],a.inputs['Vector'])
    c=n('ShaderNodeTexNoise'); c.inputs['Scale'].default_value=160; c.inputs['Detail'].default_value=3; l(tc.outputs['Object'],c.inputs['Vector'])
    mr=n('ShaderNodeMapRange'); mr.inputs[1].default_value=.3; mr.inputs[2].default_value=.7; mr.inputs[3].default_value=.62; mr.inputs[4].default_value=1.2; l(c.outputs[0],mr.inputs[0])
    vm=n('ShaderNodeVectorMath'); vm.operation='SCALE'; vm.inputs[0].default_value=(.60,.58,.54); l(mr.outputs[0],vm.inputs['Scale']); l(vm.outputs[0],b.inputs['Base Color'])
    sp=n('ShaderNodeSeparateXYZ'); l(tc.outputs['Object'],sp.inputs[0])
    def M(op,x,y):
        q=n('ShaderNodeMath'); q.operation=op
        for i,v in((0,x),(1,y)):
            if isinstance(v,(int,float)): q.inputs[i].default_value=v
            elif v is not None: l(v,q.inputs[i])
        return q.outputs[0]
    ex=M('SUBTRACT',.95,M('ABSOLUTE',sp.outputs[0],None)); ey=M('SUBTRACT',3.05,M('ABSOLUTE',sp.outputs[1],None)); e=M('ADD',M('MINIMUM',ex,ey),M('MULTIPLY',M('SUBTRACT',a.outputs[0],.5),.16))
    al=n('ShaderNodeMapRange'); al.inputs[1].default_value=-.02; al.inputs[2].default_value=.05; l(e,al.inputs[0]); l(al.outputs[0],b.inputs['Alpha'])
    me=D.meshes.new('dry'); me.from_pydata([(-1.05,-3.15,0),(1.05,-3.15,0),(1.05,3.15,0),(-1.05,3.15,0)],[],[(0,1,2,3)]); me.materials.append(m); o=link(D.objects.new('dry_rectangle',me)); o.location=(0,.70,.016)

    q=random.Random(31); vs=[];fs=[]
    for _ in range(2600):
        u=q.uniform(0,16); a,b_=(u-3.05,-1) if u<6.1 else (u-9.15,1) if u<12.2 else (None,u-14.1); off=abs(q.gauss(0,.075))
        x,y=((.97+off)*b_,a) if a is not None else (b_,(3.07+off)*q.choice((-1,1)))
        z=q.uniform(.006,.022)*(1-min(.7,off*3)); k=len(vs)
        for i in range(5): t=2*math.pi*i/5+q.random(); r=z*q.uniform(1.0,2.0); vs.append((x+r*math.cos(t),y+r*math.sin(t),-.004))
        vs.append((x,y,z)); fs+=[(k+i,k+(i+1)%5,k+5) for i in range(5)]
    me=D.meshes.new('slush'); me.from_pydata(vs,[],fs); me.materials.append(mat('slush',(.62,.64,.67),.55)); e=link(D.objects.new('slush',me)); e.parent=o; return o
dry()

snow((4,-11),(20,29,7),N,density=2.4,flake=.0085,wind=(-.35,.12),keepout=(9.0,11.45,-29.2,-22.9,2.7))
me=D.meshes.new('speck'); vs=[];fs=[]
for i in range(9): a=2*math.pi*i/9; r=1+.35*math.sin(i*2.3); vs.append((r*math.cos(a),r*math.sin(a),0))
vs.append((0,0,.5)); fs=[(i,(i+1)%9,9) for i in range(9)]; me.from_pydata(vs,[],fs); me.materials.append(D.materials['snowflake']); c0=Vector((10.2,-25.1,1.85))
for i in range(90):
    d,e=R.uniform(-6,52),R.uniform(-9,12); h,q,nn,_=GL.ray_cast(Gi@c0,(Gi.to_3x3()@aim((0,0,0),d,e)).normalized())
    if not h: continue
    o=link(D.objects.new('speck',me)); Bm=gframe(c0,d,e); o.rotation_euler=(Bm@Matrix.Rotation(math.pi,3,'X')).to_euler(); P=GL.matrix_world@q-Bm.col[2]*.004; z=R.uniform(.0011,.0030); o.scale=(z,)*3; f=R.uniform(-300,N); sl=R.uniform(0,.012)
    o.location=P; o.keyframe_insert('location',frame=max(1,f)); o.location=P-Bm.col[1]*sl; o.keyframe_insert('location',frame=N+40)
    if f>1: hide_until(o,int(f))
for i,f in enumerate((80,94,110,128,146,164,180,196)): breath((-.45,4.0,.42),f,dir=(-.25,.7,.75),size=.62,life=60,power=.42,seed=20+i)

for o in list(S.objects):
    if o.type!='LIGHT' or o.name in HOME or o.name in('coach.001','bus_lamp'): continue
    n=o.name; o.data.energy*=0 if n.startswith('灯_挡风') else .10 if n.startswith('灯_') else .75 if n.split('.')[0] in('sl','sl0') else 0 if n.startswith('esc_hl') else 1
    if n=='sl.003': o.data.energy*=.40
ld=D.lights.new('glass_key','AREA'); ld.shape='SQUARE'; ld.size=.16; ld.color=(1,.52,.20); ld.energy=13; gk=link(D.objects.new('glass_key',ld)); gk.location=(8.45,-22.55,2.58); gk.visible_camera=False
gk.rotation_euler=(glass(pose(300),24,0)-gk.location).to_track_quat('-Z','Y').to_euler()
BC=[((1,.03,.02),20),((1,.42,.08),17),((.04,.85,.12),13),((.06,.16,1),20),((1,.62,.25),17)]; BM=[]
for i,(c,p) in enumerate(BC):
    g=Net(f'lamp_bulb{i}'); e=g.n('ShaderNodeEmission'); e.inputs[0].default_value=(*c,1); ph_=R.uniform(0,9); e.inputs[1].default_value=p
    if i%2: g.l(g.value([p*(.72+.28*math.sin(f/30*2.1+ph_)) for f in range(1,N+1)]),e.inputs[1])
    ou=g.n('ShaderNodeOutputMaterial'); g.l(e.outputs[0],ou.inputs[0]); BM.append(g.m)
def bulbs(a,b,n,sag,seed,r=.032):
    q=random.Random(seed); a,b=Vector(a),Vector(b); vs=[];fs=[];mi=[]
    for i in range(n):
        u=(i+.5+q.uniform(-.2,.2))/n; p=a.lerp(b,u)+Vector((q.uniform(-.05,.05),0,-sag*4*u*(1-u)+q.uniform(-.05,.05))); k=len(vs)
        vs+=[tuple(p+Vector(v)*r) for v in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1.5),(0,0,-1.5))]; f=[(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)]; fs+=[tuple(k+x for x in t) for t in f]; mi+=[q.randrange(5)]*8
    me=D.meshes.new('bulbs'); me.from_pydata(vs,[],fs); [me.materials.append(m) for m in BM]; me.polygons.foreach_set('material_index',mi); link(D.objects.new('bulbs',me))
for y0,y1,z,sd in((-10.6,-4,3.5,1),(5.6,11.2,3.3,3),(21,33,3.4,5),(34,52,4.2,6)): bulbs((-3.95,y0,z),(-3.95,y1,z+.1),max(8,int((y1-y0)*1.7)),.35,sd)
for y,sd in((27,11),(45,12)): bulbs((-3.9,y,6.1),(13.6,y,6.1),24,1.0,sd)

for n,y in(('ESC',12.65),('ESC2',19.0),('BENZ_ROOT',25.2)): O[n].location.y=y
for o in O:
    if o.type=='LIGHT' and o.name.startswith('esc_hl'): o.location.y+=4.6; o.rotation_euler.x-=.02
def frost():
    g=Net('sedan_frost'); tc=g.n('ShaderNodeNewGeometry').outputs['Position']; a=g.noise(tc,7,6,.7); c=g.noise(tc,90,4,.7,(0,0,0),(1,1,2.5)); sp=g.n('ShaderNodeSeparateXYZ'); g.l(tc,sp.inputs[0])
    k=g.M('ADD',g.smooth(g.M('ADD',a,g.M('MULTIPLY',g.M('SUBTRACT',1.12,sp.outputs[2]),.9)),.42,.62,.12,.92),g.M('MULTIPLY',g.M('SUBTRACT',c,.5),.7),clamp=True)
    df=g.n('ShaderNodeBsdfPrincipled'); df.inputs['Base Color'].default_value=(.46,.50,.55,1); df.inputs['Roughness'].default_value=.62; tr=g.n('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.35,.38,.38,1); gl=g.n('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.06
    m1=g.n('ShaderNodeMixShader'); m1.inputs[0].default_value=.10; g.l(tr.outputs[0],m1.inputs[1]); g.l(gl.outputs[0],m1.inputs[2]); m2=g.n('ShaderNodeMixShader'); g.l(k,m2.inputs[0]); g.l(m1.outputs[0],m2.inputs[1]); g.l(df.outputs[0],m2.inputs[2]); ou=g.n('ShaderNodeOutputMaterial'); g.l(m2.outputs[0],ou.inputs[0]); return g.m
def muddy(src):
    m=src.copy(); m.name='sedan_mud'; t=m.node_tree; b=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED'); n=t.nodes.new; l=t.links.new
    p=n('ShaderNodeNewGeometry').outputs['Position']; sp=n('ShaderNodeSeparateXYZ'); l(p,sp.inputs[0]); z=n('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=11; z.inputs['Detail'].default_value=8; z.inputs['Roughness'].default_value=.7; l(p,z.inputs['Vector'])
    a=n('ShaderNodeMath'); a.operation='MULTIPLY_ADD'; l(z.outputs[0],a.inputs[0]); a.inputs[1].default_value=-1.1; l(sp.outputs[2],a.inputs[2]); f=n('ShaderNodeMapRange'); f.interpolation_type='SMOOTHSTEP'; l(a.outputs[0],f.inputs[0]); f.inputs[1].default_value=.30; f.inputs[2].default_value=-.12; f.inputs[3].default_value=.10; f.inputs[4].default_value=.95
    for sk,v,ty in(('Base Color',(.115,.092,.070,1),'RGBA'),('Roughness',.92,'FLOAT')):
        x=n('ShaderNodeMix'); x.data_type=ty; i0,i1,i2,ou=(0,6,7,2) if ty=='RGBA' else (0,2,3,0); l(f.outputs[0],x.inputs[i0]); s_=b.inputs[sk]
        if s_.is_linked: l(s_.links[0].from_socket,x.inputs[i1])
        else: x.inputs[i1].default_value=s_.default_value
        x.inputs[i2].default_value=v; l(x.outputs[ou],s_)
    return m
DIM={}
for o in list(O):
    if o.type!='MESH' or not any(under(o,r) for r in('ESC','ESC2','BENZ_ROOT')): continue
    for sl_ in o.material_slots:
        m=sl_.material
        if not m or not m.use_nodes: continue
        if m.name not in DIM:
            c=m.copy(); hit=False
            for n in c.node_tree.nodes:
                q=n.inputs.get('Emission Strength') if n.type=='BSDF_PRINCIPLED' else n.inputs.get('Strength') if n.type=='EMISSION' else None
                if q and q.default_value>.5: print('DIM',o.name,m.name,q.default_value,q.is_linked); q.default_value*=.10; hit=True
            DIM[m.name]=c if hit else None
        if DIM[m.name]: sl_.link='OBJECT'; sl_.material=DIM[m.name]
FR=frost(); MUD={}
for o in list(O):
    if o.type!='MESH' or not under(o,'ROOT_A'): continue
    for sl_ in o.material_slots:
        m=sl_.material
        if not m: continue
        if 'GLASS' in m.name.upper() and 'headlight' not in m.name: sl_.link='OBJECT'; sl_.material=FR
        elif m.name.split('.')[0] in('Bodycolor','Numberplates_dif','RIMSTOCK_02_1') and any(n.type=='BSDF_PRINCIPLED' for n in m.node_tree.nodes):
            if m.name not in MUD: MUD[m.name]=muddy(m)
            sl_.link='OBJECT'; sl_.material=MUD[m.name]
me=D.meshes.new('sign'); me.from_pydata([(-5.066,5.0,3.0),(-5.066,11.2,3.0),(-5.066,11.2,3.77),(-5.066,5.0,3.77)],[],[(0,1,2,3)]); me.materials.append(mat('sign_board',(.40,.37,.30),.55)); link(D.objects.new('sign',me))
for tx,z,h,c in(('VERRAZANO DRY CLEANERS',3.31,.40,(.33,.02,.02)),('ALTERATIONS  .  SAME DAY SHIRTS',3.09,.15,(.05,.07,.13))):
    cu=D.curves.new('sign_text','FONT'); cu.body=tx; cu.font=T.font('NotoSansSC-Bold.otf'); cu.size=h; cu.extrude=.008; cu.align_x='CENTER'; cu.materials.append(mat('sign_paint',c,.45)); o=link(D.objects.new('sign_text',cu)); o.location=(-5.05,8.1,z); o.rotation_euler=(math.pi/2,0,math.pi/2)

ld=D.lights.new('place_lamp','SPOT'); ld.color=(1,.62,.30); ld.energy=2100; ld.spot_size=rad(48); ld.spot_blend=.9; ld.shadow_soft_size=.12; pl=link(D.objects.new('place_lamp',ld)); pl.location=(-.3,4.7,6.35); pl.visible_camera=False; pl.rotation_euler=(Vector((.1,.3,0))-pl.location).to_track_quat('-Z','Y').to_euler()

def track(v,f): return s02._spline(v,f)
FS=[(f,math.log(v)) for f,v in((1,9),(110,9.5),(240,8),(300,5.6),(345,3.6),(400,3.6),(445,3.2),(480,3.2))]
for f in range(1,N+1):
    gl=(glass(pose(f),*[track([(k[0],k[i]) for k in K],f) for i in(2,3)])-pose(f)).length; dof=cam.data.dof
    dof.focus_distance=math.exp(lerp(math.log(gl),math.log(13),ease(409,442,f))); dof.aperture_fstop=math.exp(track(FS,f)); dof.keyframe_insert('focus_distance',frame=f); dof.keyframe_insert('aperture_fstop',frame=f)
cam.data.dof.aperture_blades=0; cam.data.dof.aperture_ratio=1.33
bpy.context.view_layer.update()
end('02-03',cam)
