"""render script"""
import sys,os,bpy,math,random
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,'..','_06b')); sys.path.insert(0,os.path.join(HERE,'..','..','lib'))
import util as U
import text3d as T, look
sys.path.insert(0,os.path.join(HERE,'..','..','props_s10'))
def mod(n):
    try: return __import__(n)
    except ImportError: return None
BOX,EARTH=mod('doublebox'),mod('earth')
from mathutils import Vector, Euler, Matrix, noise
frames,_=U.setup(HERE); D=bpy.data; R=random.Random(657); fr=U.fr
ZB,ZM,FZ,Z0=-2.195,-2.105,-2.4635,-2.475

def casket():
    import bmesh
    THICK={'CASKET_BODY':.0022,'CASKET_INNER_WALL':.0014,'CASKET_UNDER':.002,'LID_FOOT_SHELL':.0022,'LID_HEAD_SHELL':.0022,'LID_FOOT_PUFF':.005,'LID_HEAD_PUFF':.005,'LID_FOOT_TUFT':.005,'LID_HEAD_TUFT':.005,'LINING_SIDES':.004}
    skip=('THROW','TAG','CRANK','NAMEPLATE','MATTRESS','PILLOW','PINE_BOARD','HANDLE_OPEN','KEYHOLE','CASKET_KEYHOLE','DOUBLE')
    allp=[o for o in D.objects if o.get('hero_part')]; bpy.context.view_layer.update(); W={o:o.matrix_world.copy() for o in allp}
    c=D.collections.new('CASKET_CUT'); bpy.context.scene.collection.children.link(c); obs=[]
    for o in allp:
        if o.type=='MESH' and not o['hero_part'].startswith(skip): obs.append(o); c.objects.link(o)
    for o in obs:
        if o.type!='MESH': continue
        M=W[o]; I=M.inverted(); q=bmesh.new(); q.from_mesh(o.data); q.verts.ensure_lookup_table(); nrm=(I.to_3x3()@Vector((0,-1,0))).normalized(); name=o['hero_part']
        cut=bmesh.ops.bisect_plane(q,geom=q.verts[:]+q.edges[:]+q.faces[:],plane_co=I@Vector((0,2e-5,0)),plane_no=nrm,clear_outer=True)['geom_cut']
        if name.startswith(('HANDLE','CASKET_BEAD','CASKET_GASKET','LINING_CORD')): bmesh.ops.holes_fill(q,edges=[e for e in cut if isinstance(e,bmesh.types.BMEdge)],sides=0)
        if not q.faces: q.free(); D.objects.remove(o); continue
        me=D.meshes.new(name+'_cut'); q.to_mesh(me); q.free(); mats=[x.material for x in o.material_slots]
        for m in mats: me.materials.append(m)
        o.data=me
        for x,m in zip(o.material_slots,mats): x.link='DATA'
        if name in THICK: t=o.modifiers.new('sheet','SOLIDIFY'); t.thickness=THICK[name]; t.offset=0
    for o in list(c.objects): o.parent=None; o.matrix_world=W[o]
    for o in [o for o in D.objects if o.get('hero_part') and o.name not in c.objects]: D.objects.remove(o)
casket()

CAM=[
 (0.,  (.62,-2.10,.62),(.05,.95,.70),50,(0,.93,.70)),
 (1.7, (.50,-1.95,.62),(.05,.95,.67),50,(0,.93,.68)),
 (2.7, (.32,-1.66,.62),(.06,.62,.38),47,(.02,.72,.36)),
 (3.4, (.16,-1.36,.43),(.08,-.35,-.15),40,(.08,-.55,.08)),
 (3.95,(.09,-1.20,.05),(.05,-.22,-.75),36,(.05,-.3,-.6)),
 (4.7, (.12,-.98,-.25),(.03,0,-.55),42,(.03,0,-.45)),
 (6.0, (.26,-.76,-.62),(.02,0,-.74),48,(.04,0,-.72)),
 (7.6, (.28,-.71,-1.02),(.00,0,-1.12),50,(.02,0,-1.10)),
 (9.0, (.22,-.73,-1.40),(-.02,0,-1.52),50,(.0,0,-1.51)),
 (10.3,(.06,-.76,-1.72),(-.17,.03,-1.865),48,(-.14,.0,-1.86)),
 (11.6,(-.19,-.74,-1.92),(-.45,.09,-2.035),51,(-.48,.11,-2.055)),
 (13.0,(-.38,-.75,-1.96),(-.46,.03,-2.09),57,(-.46,.04,-2.09)),
 (14.2,(-.42,-.75,-2.04),(-.40,0,-2.15),57,(-.42,0,-2.13)),
 (15.4,(-.56,-.80,-2.22),(-.10,.08,-2.285),46,(-.04,.09,-2.33)),
 (16.4,(-.60,-.74,-2.25),(-.08,.10,-2.305),45,(-.05,.10,-2.33)),
 (18.0,(-.74,-.15,-2.330),(-.04,.15,-2.370),38,(-.06,.13,-2.35)),
 (19.4,(-.68,.080,-2.350),(.12,.165,-2.365),38,(-.06,.13,-2.33)),
 (20.2,(-.63,.060,-2.380),(-.06,.130,-2.330),40,(-.215,.1165,-2.36)),
 (20.9,(-.54,.040,-2.400),(-.16,.1165,-2.262),42,(-.215,.1165,-2.24)),
 (21.5,(-.38,-.20,-2.395),(-.05,.14,-2.250),42,(-.10,.1165,-2.2)),
 (22.2,(.02,-1.00,-2.23),(.05,.12,-2.15),40,(.04,0,-2.12)),
 (23.0,(.50,-1.98,-1.97),(.0,.10,-2.06),40,(0,0,-2.08)),
 (23.6,(.68,-2.32,-1.74),(-.01,.03,-1.93),40,(0,0,-2.05)),
 (24.2,(.60,-2.38,-1.10),(0,-.30,-1.22),40,(0,-.5,-1.3)),
 (24.9,(.38,-2.32,-.20),(0,-.10,-.10),42,(0,-.4,-.2)),
 (25.6,(.24,-2.24,.40),(.01,.75,.52),46,(0,.85,.5)),
 (26.3,(.20,-2.16,.60),(.0,.95,.68),50,(0,.93,.66)),
 (27.1,(.16,-2.06,.62),(.0,.95,.70),51,(0,.93,.66)),
]
cam=U.camera(CAM,frames,shake=.30,fstop=4,seed=57)

def ks(o,t,loc=None,rot=None):
    if loc is not None: o.location=loc; o.keyframe_insert('location',frame=fr(t))
    if rot is not None: o.rotation_euler=rot; o.keyframe_insert('rotation_euler',frame=fr(t))
def show(o,pairs): U.key(o,'hide_render',[(t,not v) for t,v in pairs],'CONSTANT')
def chip(mat,s,name='bit'):
    o=D.objects.new(name,D.meshes[f'rock{R.randrange(7)}']); bpy.context.scene.collection.objects.link(o); o.material_slots[0].link='OBJECT'; o.material_slots[0].material=D.materials[mat]; o.scale=(s,)*3; return o
def fall(o,t0,p,v,dur,spin=5.,g=9.8,n=10):
    ph=[R.uniform(0,6) for _ in range(3)]
    for k in range(n+1): t=dur*k/n; ks(o,t0+t,Vector(p)+Vector((v[0]*t,v[1]*t,v[2]*t-.5*g*t*t)),[a+spin*t*(1+.3*i) for i,a in enumerate(ph)])
    show(o,[(-.1,False),(t0,True),(t0+dur,False)])

for i in range(90):
    a=R.uniform(0,6.28); r=R.uniform(.05,.30); v=R.uniform(.1,.35); fall(chip('g_flake',min(.022,R.lognormvariate(-5.1,.7))),3.83,(.10+r*math.cos(a),-1.18+r*math.sin(a),.13+R.uniform(-.03,.01)),(v*math.cos(a),v*math.sin(a),R.uniform(-.6,1.4)),1.05)
for i in range(70):
    t0=4.0+5.2*R.random()**1.3; z=-.27-.12*(t0-4); x=R.gauss(0,.42); fall(chip(R.choice(['g_clod','g_rock3','g_clod']),min(.013,R.lognormvariate(-5.5,.5))),t0,(x,-R.uniform(.03,.10),z),(R.gauss(0,.08),-R.uniform(.02,.22),0),.62)

from mathutils.bvhtree import BVHTree
def tree(names):
    v=[];f=[]
    for n_ in names: me=D.objects[n_].data; k=len(v); v+=[p.co.copy() for p in me.vertices]; f+=[tuple(k+i for i in p.vertices) for p in me.polygons]
    return BVHTree.FromPolygons(v,f)
BED=tree(['SHEET','PILLOW_TOP']); FRONT=tree(['SHEET','FALSE_FLOOR_0']); _b={}; _f={}
def bed(x,y):
    k=(round(x*700),round(y*700))
    if k not in _b: h=BED.ray_cast(Vector((k[0]/700,max(.001,k[1]/700),-1.8)),Vector((0,0,-1)))[0]; _b[k]=h.z if h else ZM
    return _b[k]
def front(x,z):
    k=(round(x*700),round(z*700))
    if k not in _f: h=FRONT.ray_cast(Vector((k[0]/700,-.3,k[1]/700)),Vector((0,1,0)))[0]; _f[k]=h.y if h else .02
    return _f[k]
for i,(t0,t1,x,y) in enumerate(((11.0,11.9,-.27,.12),(11.7,12.4,-.60,.10),(12.5,13.4,-.40,.15),(13.1,14.0,-.17,.07),(10.6,11.5,.08,.13))):
    o=D.objects[f'PETAL_FALL_{i}']; z1=bed(x,y)+.007; z0=-1.992; ph=R.uniform(0,6); n=22
    for k in range(n+1):
        u=k/n; w=(1-u)**.6; a=ph+u*5.5; ks(o,t0+(t1-t0)*u,(x+.030*w*math.sin(a),y+.018*w*math.cos(a*.8),z0+(z1-z0)*u+.012*w*math.cos(2*a)),(.7*w*math.cos(a),.9*w*math.sin(a)+.1,ph+u*2.2))
    show(o,[(-.1,False),(t0,True)])

RB=.0043
def solve(start,T0,T1,stick,push,over,LP=56,SUB=5):
    q=[p.copy() for p in start]; m=len(q); old=[p.copy() for p in q]; dt=1/30/SUB; log=[]; st=stick; L=.0120
    links=[(i,(i+1)%LP) for i in range(LP)]+[(0,LP)]+[(i,i+1) for i in range(LP,m-1)]
    for f in range(-40,int((T1-T0)*30)):
        run=f>=0; ov=sum(p.z<ZM-.022 for p in q)
        if ov>=over: st=min(6e-4,st*1.35+1e-6)
        for _ in range(SUB):
            was=[p.copy() for p in q]; on=[p.y>.004 and p.z<bed(p.x,p.y)+RB+.002 for p in q]
            for i in range(m):
                v=q[i]-old[i]; v*=(.90 if on[i] else .990); a=Vector((0,0,-9.8))
                if run and on[i] and i>=LP: a.y-=push
                old[i]=q[i].copy(); q[i]=q[i]+v+a*dt*dt
            for _ in range(16):
                for a,b in links:
                    d=q[b]-q[a]; l=d.length or 1e-6
                    if l>L or l<L*.92: c=d*(.5*(l-L)/l); q[a]+=c; q[b]-=c
            for i in range(m):
                p=q[i]; h=bed(p.x,p.y)+RB if p.y>.002 else -9
                if p.z<h and h-p.z<.03: p.z=h
                elif p.y<=.010: p.y=min(p.y,front(p.x,p.z)-RB)
                if on[i] and p.y>.004:
                    d=p-was[i]; k=max(0,1-st/max(1e-9,(d.x**2+d.y**2)**.5)) if run else 0; q[i]=Vector((was[i].x+d.x*k,was[i].y+d.y*k,p.z))
        log.append([p.copy() for p in q])
    return log
def rope_start():
    P=[(-.50+.105*math.cos(a)+.012*math.sin(3*a),.118+.052*math.sin(a)+.008*math.sin(2*a+1)) for a in [i/56*2*math.pi for i in range(56)]]
    P+=[(-.395+.010*i,.118-.0075*i) for i in range(1,7)]+[(-.330,.062),(-.328,.050),(-.328,.038),(-.330,.026)]
    return [Vector((x,y,bed(x,y)+RB)) for x,y in P]
wires=[D.objects[f'BLINK_{i:02d}'] for i in range(66)]
beads=sorted((o for o in D.objects if o.name.startswith('BEAD_')),key=lambda o:o.name); cross=D.objects['ROSARY_CROSS']; T0=11.6
log=solve(rope_start(),T0,17.6,3e-5,1.0,7); pq=None
for k in range(0,len(log),2):
    f=int(fr(T0))-40+k; P=log[k]
    for o,p in zip(beads,P): o.location=p; o.keyframe_insert('location',frame=f)
    for o,(a,b) in zip(wires,[(i,(i+1)%56) for i in range(56)]+[(0,56)]+[(i,i+1) for i in range(56,65)]):
        d=P[b]-P[a]; o.location=(P[a]+P[b])/2; o.rotation_mode='QUATERNION'; e_=d.to_track_quat('Z','Y')
        if k and e_.dot(o.rotation_quaternion)<0: e_.negate()
        o.rotation_quaternion=e_; o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f)
    up=(P[-2]-P[-1]).normalized().to_track_quat('Z','Y'); cross.rotation_mode='QUATERNION'
    if pq and up.dot(pq)<0: up.negate()
    pq=up; cross.location=P[-1]; cross.rotation_quaternion=up; cross.keyframe_insert('location',frame=f); cross.keyframe_insert('rotation_quaternion',frame=f)

tr=D.objects['TRICKLE']; show(tr,[(-.1,False),(17.4,True),(24.6,False)])
hp=D.objects['SOIL_HEAP']; U.key(hp,'scale',[(17.4,(.02,.02,.02)),(19.4,(.62,.62,.5)),(21.5,(.85,.85,.8)),(24.,(1,1,1))])

fl=D.objects['FILL']; U.key(fl,'location',[(22.7,(0,0,-3.60)),(23.1,(0,0,-2.70)),(23.5,(0,0,-1.82)),(24.,(0,0,-1.05)),(24.6,(0,0,-.32))],'BEZIER')
show(fl,[(-.1,False),(22.65,True),(25.3,False)])
for o in D.collections['FILL'].objects:
    if o is not fl: show(o,[(-.1,False),(22.65,True),(25.3,False)])
top=lambda t:-3.6+1.78*max(0,min(1,(t-22.7)/.8))+1.5*max(0,min(1,(t-23.5)/1.1))
for i in range(330):
    t0=22.35+2.1*R.random(); near=R.random()<.22; y=-R.uniform(.9,2.2) if near else -R.uniform(.12,.75); s=min(.09,R.lognormvariate(-4.0,.75))*(.5 if near else 1); z0=-.30; dur=.2
    while dur<.8 and z0-1.2*dur-4.9*dur*dur>top(t0+dur): dur+=.03
    fall(chip('g_soil_loose',s),t0,(R.uniform(-1.9,1.9),y,z0),(R.gauss(0,.15),R.gauss(0,.08),-1.2),dur,R.uniform(2,7),n=7)

nt=D.materials['g_snow'].node_tree; v=nt.nodes['COVER'].outputs[0]
for t,x in((3.5,1.),(24.8,.92),(25.8,.45),(27.,.0)): v.default_value=x; v.keyframe_insert('default_value',frame=fr(t))

for o in [o for o in bpy.context.scene.objects if o.type=='LIGHT']: D.objects.remove(o)
def lamp(n,kind,loc,e,c,size,at=None,spot=None,sy=None):
    o=U.light(loc,e,c,size,kind,at,n); o.visible_camera=False
    if spot: o.data.spot_size=math.radians(spot); o.data.spot_blend=.9
    if sy: o.data.shape='RECTANGLE'; o.data.size_y=sy
    return o
WARM,SODIUM,COLD=(1.,.60,.28),(1.,.50,.18),(.36,.56,1.)
bpy.context.scene.view_settings.exposure=2.75
def move(o,ks_):
    o.rotation_mode='QUATERNION'
    for t,p,q,e in ks_: o.location=p; o.rotation_quaternion=(Vector(q)-Vector(p)).to_track_quat('-Z','Y'); o.data.energy=e; o.keyframe_insert('location',frame=fr(t)); o.keyframe_insert('rotation_quaternion',frame=fr(t)); o.data.keyframe_insert('energy',frame=fr(t))
lamp('KEY_STREET','SPOT',(-3.0,.10,1.95),210,(1.,.62,.30),.05,(0,.93,.72),44)
lamp('RIM_STREET','SPOT',(4.2,3.4,2.6),120,(1.,.55,.22),.12,(.1,1.,.7),40)
cd=lamp('GRAVE_CANDLE','POINT',(-.70,.63,.17),.30,(1.,.33,.10),.02); r=random.Random(5)
for i in range(0,frames,3):
    if i<125 or i>735: cd.data.energy=.30*r.uniform(.6,1.2); cd.data.keyframe_insert('energy',frame=i+1)

leak=lamp('SNOWLIGHT','AREA',(-.52,-.16,-.30),0,(1.,.86,.70),.16,(0,.0,-.8),None,.05)
move(leak,[(3.95,(-.55,-.13,-.27),(.05,.02,-.62),0.),(4.5,(-.55,-.13,-.27),(.05,.02,-.62),2.3),(6.0,(-.60,-.13,-.48),(.05,.02,-.85),2.3),(7.6,(-.60,-.12,-.86),(.05,.02,-1.22),2.3),(9.0,(-.62,-.12,-1.18),(.0,.02,-1.52),2.0),(10.0,(-.62,-.12,-1.38),(.0,.02,-1.70),.4),(10.8,(-.62,-.12,-1.40),(.0,.02,-1.72),0.)])

bedl=lamp('BED','AREA',(.30,.25,-1.995),.42,WARM,.05,(-.36,.05,-2.12)); U.key(bedl.data,'energy',[(8.5,.42),(14.2,.42),(15.3,.24),(20.8,.24),(22.3,.9),(24.2,.9),(24.8,0.)])

edge=lamp('EDGE','SPOT',(-1.15,-.34,-2.03),0,WARM,.02,(-.08,.0,-2.19),34); U.key(edge.data,'energy',[(11.5,0.),(13.5,1.6),(15.2,.7),(17.,.7),(18.5,.0),(21.2,0.),(22.3,2.4),(24.2,2.4),(24.8,0.)])

low=lamp('LOW','AREA',(-.60,.075,-2.208),0,WARM,.03,(-.02,.13,-2.35)); low.data.spread=math.radians(48); U.key(low.data,'energy',[(13.8,0.),(15.0,.36),(18.,.30),(20.,.22),(21.,.24),(24.2,.30),(24.8,0.)])
rim=lamp('SHOE_RIM','AREA',(.13,.275,-2.212),0,(1.,.74,.46),.03,(-.09,.09,-2.30)); rim.data.spread=math.radians(60); U.key(rim.data,'energy',[(14.2,0.),(15.1,.85),(21.,.60),(24.2,.45),(24.8,0.)])
gap=lamp('GAP_0','AREA',(-.10,.1168,ZB+.004),0,WARM,.9,(-.10,.1168,-3),None,.004); gap.data.spread=math.radians(50); U.key(gap.data,'energy',[(14.,0.),(15.5,.03),(18.5,.05),(23.,.04)])
lamp('FAR_COLD','AREA',(.90,.17,-2.23),.08,COLD,.06,(-.05,.15,-2.28),None,.08)
pour=lamp('POUR','SPOT',(-1.5,-.35,-.5),0,WARM,.05,(.1,-.6,-1.9),60); U.key(pour.data,'energy',[(22.4,0.),(23.1,5.),(24.3,4.),(24.8,0.)])
bg=next(x for x in bpy.context.scene.world.node_tree.nodes if x.type=='BACKGROUND'); bg.inputs[1].default_value=.012

for zh,en,a,b in(
 ('我们这一行有个老故事。',"There's an old story in this business.",.8,2.8),
 ('假如你杀了一个人，警察正在找这具尸体。',"Say you killed somebody, and the police are looking for the body.",4.7,8.7),
 ('你把它放进棺材里。别人的棺材。',"You put it in a coffin. Somebody else's coffin.",9.3,12.4),
 ('上面躺着一位老奶奶，下面还躺着一个死人。',"There's a grandmother on top, and there's another dead guy underneath.",12.9,16.7),
 ('这世上没有人会挖开坟墓，',"Nobody in the world digs up a grave",17.3,19.5),
 ('去看老奶奶身子底下压着什么。',"to see what's under Grandma.",19.6,22.2),
 ('他们叫它双层棺材。','They called it a double-decker.',23.5,25.6)):
    T.speak('Richie',zh,en=en,start=fr(a),dur=int((b-a)*30)).leave(fr(b))

S_=bpy.context.scene; zc=[]
for f in range(1,frames+1): S_.frame_set(f); zc.append(cam.matrix_world.translation.z)
S_.frame_set(1)
def open_when(names,test):
    for n in names:
        o=D.objects.get(n)
        if not o: continue
        last=None
        for f,z in enumerate(zc,1):
            h=bool(test(f,z))
            if h!=last: o.hide_render=h; o.keyframe_insert('hide_render',frame=f); last=h
open_when(('SNOW_FRONT',),lambda f,z:-.34<z<(.32 if f>700 else .17))
open_when(('SHAFT_ROOF','ROOTS_ROOF'),lambda f,z:f>700 and z>-.55)
look.wear(.8,skip=('soil','snow','petal','flake','trickle','mote','bead','satin','pillow','sawn','S16','LOOKED'))
look.haze(.012,box=((-2.5,-2.9,-3.3),(2.5,-.07,-.27)))
look.camera(cam,focus=[(int(fr(k[0])),k[4]) for k in CAM],depth=.28,frames=(1,frames))
T.finish(cam)
