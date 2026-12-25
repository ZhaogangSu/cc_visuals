"""render script"""
import sys,os; ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); sys.path.insert(0,ROOT+'/cluster/lib')
sys.path.insert(0,ROOT+'/cluster/takes/16-08')
import bpy, bmesh, math, random
from mathutils import Vector as V, Matrix, Euler, noise
import s16 as K, text3d as T, hats16 as H, look, lid, photo, water16 as W, swap_casket as C
T._advance=lambda ch,fn: 1.0 if ord(ch)>=0x2E80 else .5
D=bpy.data; S=bpy.context.scene; N=780; D0=382; CUT=384
K.setup(N,stage='后',hearse=True); K.mood(level=.50,side=.16)
C.swap()
LID=lid.glasses_and_rosary(150)
H.place_all(ymin=-40,ymax=30,skip=lambda k,p:k not in H.KINDS,clear=[(-.3,4.6,1.0),(-.4,6,.9),(-.4,7.5,.9),(-.4,9,1.0),(-1.7,9.2,.9),(-1.6,3.5,.9),(-1.6,2,.8)])
R=random.Random(1608); pi=math.pi
CR=D.objects['CASKET_ROOT']; CAS=V((0,2.05,.75))
bpy.context.view_layer.update()

def link(o): S.collection.objects.link(o); return o
def mat(name,col,rough=.4,metal=0,coat=0):
    m=D.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*col,1)
    b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; b.inputs['Coat Weight'].default_value=coat; return m
def mesh(name,vs,fs,m,smooth=True):
    me=D.meshes.new(name); me.from_pydata([tuple(v) for v in vs],[],fs); me.materials.append(m); o=link(D.objects.new(name,me))
    if smooth:
        for p in me.polygons: p.use_smooth=True
    return o
def light(name,kind,loc,energy,color,size=.1,rot=None,parent=None):
    l=D.lights.new(name,kind); l.energy=energy; l.color=color
    if kind=='AREA': l.size=size
    else: l.shadow_soft_size=size
    o=link(D.objects.new(name,l)); o.location=loc; o.parent=parent
    if rot: o.rotation_euler=rot
    return o
def visible_from(o,fr):
    for x,h in((fr-1,True),(fr,False)): o.hide_render=h; o.keyframe_insert('hide_render',frame=x)

def pinch(y): return .20*math.exp(-((y+.4)/1.1)**2)

WAY=[(-1.65,-8),(-1.65,-4),(-1.45,-.4),(-1.65,2.6),(-2.42,4.9),(-2.42,7.6),(-1.95,8.95),(-1.15,9.45),(-.62,8.75),(-.44,7.4),(-.36,6.2),(-.33,5.22)]
def spline(i,t):
    p=[V(WAY[max(0,min(len(WAY)-1,i+k))]) for k in(-1,0,1,2)]
    return .5*((2*p[1])+(p[2]-p[0])*t+(2*p[0]-5*p[1]+4*p[2]-p[3])*t*t+(3*p[1]-p[0]-3*p[2]+p[3])*t**3)
LINE=[spline(i,k/40) for i in range(len(WAY)-1) for k in range(40)]+[V(WAY[-1])]
def back(dist):
    a=0
    for i in range(len(LINE)-1,0,-1):
        l=(LINE[i]-LINE[i-1]).length
        if a+l>=dist or i==1: d=(LINE[i]-LINE[i-1]).normalized(); return LINE[i]-d*(dist-a),math.atan2(-d.x,d.y)
        a+=l
def steps(last,df,side,off,drop):
    out=[]
    for k in range(drop,52):
        p,a=back(.47*k+R.uniform(-.015,.015)); s_=1 if k%2 else -1; o=off(p)+s_*side
        out.append((p.x+math.cos(a)*o,p.y+math.sin(a)*o,a-s_*.09+R.uniform(-.04,.04),s_,last-df*(k-drop)))
    return out[::-1]
SHOES=steps(446,18,.080,lambda p:0,0); a_=SHOES[-1]; SHOES.append((WAY[-1][0]+.080*(1 if a_[3]>0 else -1),WAY[-1][1]+.01,pi+.07*(1 if a_[3]>0 else -1),-a_[3],461))
BOOTS=steps(438,18,.060,lambda p:.16 if p.x<-1.75 else .44 if p.y>4.9 else .28 if p.y<1.5 else .40,2)
OLD=[q for q in SHOES if q[4]<=1]; NEW=[q for q in SHOES if q[4]>1]; BOLD=[q for q in BOOTS if q[4]<=1]; BNEW=[q for q in BOOTS if q[4]>1]
RUN=[(-1.92,-1.6,0,-1,212),(-1.70,-.55,0,1,218),(-1.98,.55,0,-1,224),(-1.76,1.65,0,1,230),(-2.02,2.75,.05,-1,236),(-1.80,3.80,-.2,1,242),(-1.30,4.50,-.9,-1,248),(-.62,4.55,-2.0,1,254),(-.10,4.22,-3.1,-1,260),(.14,4.25,-3.2,1,264)]
RUN=[(*q[:4],q[4]+D0) for q in RUN]

W.reset()
W.puddle(center=(-.12,7.55),size=(2.35,3.9),seed=8,depth=.006,oil=.25,scales=22,ice=16,rough=.45)
W.film(-2.95,-1.02,-2.6,4.75,cover=.72,seed=5,depth=.004,scales=10,ice=20)
W.film(-.95,1.5,3.95,5.75,cover=.28,seed=11,depth=.0015)
for x,y,a,sd,fr in SHOES:
    if fr>-420: W.footprint('clothshoe',x,y,a,sd,fr,force=.62,spray=.12)
for x,y,a,sd,fr in BOOTS:
    if fr>-420: W.footprint('snowboot',x,y,a,sd,fr,force=.55,spray=.15)
for x,y,a,sd,fr in RUN: W.footprint('big',x,y,a,sd,fr,force=2.6 if y<4 else 1.7,spray=1.5)
for i in(2,3,4,5): x,y,a,sd,fr=RUN[i]; W.splash((x,y),fr,strength=1.25,dir=(.15,1))
W.finish()

SL=D.materials.new('SLUSH1608_snow'); SL.use_nodes=True; nt=SL.node_tree; nd=nt.nodes; L=nt.links; b=nd['Principled BSDF']
b.inputs['Base Color'].default_value=(.60,.68,.72,1); b.inputs['Roughness'].default_value=.28; b.inputs['Subsurface Weight'].default_value=.25; b.inputs['Subsurface Radius'].default_value=(.01,.014,.02)
tc=nd.new('ShaderNodeNewGeometry'); vo=nd.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value=95; L.new(tc.outputs['Position'],vo.inputs['Vector'])
bu=nd.new('ShaderNodeBump'); bu.inputs['Distance'].default_value=.004; bu.invert=True; L.new(vo.outputs['Distance'],bu.inputs['Height']); L.new(bu.outputs[0],b.inputs['Normal'])

def crumbs():
    vs=[];fs=[]; base=[(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]; tri=[(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)]
    steps=[(q[0],q[1]) for q in OLD+NEW+BOLD+BNEW]
    k=0
    while k<5000:
        if R.random()<.3: y=R.uniform(4.6,10.6); x=R.choice((-1.15,.95))+R.gauss(0,.22)
        else: y=R.uniform(-2.5,4.4); x=-1.65+pinch(y)*.6+R.gauss(0,.40)
        if (y<4.0 and x>-1.0) or not -3.0<x<1.2 or (y>4.9 and abs(x+.03)<.16): continue
        d=noise.noise(V((x*1.7,y*1.1,4)))+.5*noise.noise(V((x*5,y*5,9)))
        if d<R.uniform(-.55,.35): continue
        if any(abs(x-a)<.06 and abs(y-c)<.15 for a,c in steps): continue
        s=R.uniform(.0025,.0085)*(1.5 if R.random()<.06 else 1); M=Euler((R.random()*6,R.random()*6,R.random()*6)).to_matrix(); i=len(vs)
        for q in base: v=M@V((q[0]*s,q[1]*s*R.uniform(.6,1.2),q[2]*s*.7)); vs.append((x+v.x,y+v.y,.009+v.z*.8))
        fs+=[tuple(i+j for j in t) for t in tri]; k+=1
    return mesh('CRUMBS1608',vs,fs,SL,False)
crumbs()

src=D.objects['空箱3']
def crate(loc,rz):
    o=link(D.objects.new('CRATE1608',src.data)); o.scale=src.scale; o.location=loc; o.rotation_euler=(src.rotation_euler.x,src.rotation_euler.y,rz); return o
A=crate((-2.30,2.95,.0),.25); B=crate((-2.50,3.72,.0),-.15)
def bump_crate(o,fr,dx,dy,rz,tilt,up):
    L0=V(o.location); r0=o.rotation_euler.copy()
    for x,t,z,k in((fr,0,0,0),(fr+3,.28,.62,.7),(fr+7,.60,1,1.25),(fr+12,.88,.30,.5),(fr+14,.95,.0,-.10),(fr+17,.98,.10,-.05),(fr+20,1,0,.03),(fr+26,1.02,0,0)):
        o.location=L0+V((dx*t,dy*t,up*z)); o.rotation_euler=(r0.x+tilt*k*.5,r0.y-tilt*k,r0.z+rz*t); o.keyframe_insert('location',frame=x); o.keyframe_insert('rotation_euler',frame=x)
bump_crate(A,D0+235,-.55,-.10,1.4,.42,.30); bump_crate(B,D0+241,-.18,.30,-1.2,.50,.38)

PIV=link(D.objects.new('SPRUNG1608',None)); PIV.location=(0,-1.36,.4); bpy.context.view_layer.update()
def hang(o):
    w=o.matrix_world.copy(); o.parent=PIV; o.matrix_parent_inverse=PIV.matrix_world.inverted()@(w@o.matrix_basis.inverted())
for n_ in('BODY','DOOR_FL','DOOR_FR','DOOR_REAR','CASKET_ROOT'): hang(D.objects[n_])
def dip(x):
    t=x-262-D0; return 0 if t<0 else -.0068*(1-math.exp(-t/3.2)*math.cos(t*.36))*(.45+.55*math.exp(-t/55))
for x in[1]+list(range(D0+260,N+1,2)): PIV.rotation_euler=(dip(x),0,0); PIV.keyframe_insert('rotation_euler',frame=x)

WARM=(1.0,.56,.24)
def switched(o,on):
    e=o.data.energy
    for x,v in((1,e if on=='A' else 0),(CUT-1,e if on=='A' else 0),(CUT,0 if on=='A' else e)): o.data.energy=v; o.data.keyframe_insert('energy',frame=x)
    for c in K.fcurves(o.data):
        for k in c.keyframe_points: k.interpolation='CONSTANT'
def area(name,loc,aim,energy,color,sx,sy):
    o=light(name,'AREA',loc,energy,color); o.data.shape='RECTANGLE'; o.data.size=sx; o.data.size_y=sy; o.rotation_euler=(V(aim)-V(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; return o
pr=random.Random(5)
for i,(px_,w_,e_) in enumerate(((-.62,.055,.55),(-.62,.055,.30),(-.60,.055,.42),(-.02,.030,.22),(-.03,.030,.12))):
    z_=(.55,1.35,2.15,.80,1.75)[i]; h_=(.62,.45,.60,.55,.40)[i]; s_=area('PATH_A1608_%d'%i,(px_,13.2,z_),(px_,5,z_-.2),1,(.78,.90,1.0),w_,h_)
    for x,k in((1,0),(312,0),(340,1),(CUT-1,1)): s_.data.energy=9*w_*h_*e_*k; s_.data.keyframe_insert('energy',frame=x)
    s_.data.energy=0; s_.data.keyframe_insert('energy',frame=CUT)
    for c in K.fcurves(s_.data): c.keyframe_points[-2].interpolation='CONSTANT'
switched(area('WARM_A1608',(-.50,3.35,1.72),(.10,2.75,1.36),1.5,(1,.52,.22),.020,.55),'A')
for i,(x_,z_,c_,e_) in enumerate(((-1.35,1.5,(1,.62,.30),7),(-.95,2.3,(1,.70,.42),4),(.42,1.2,(.72,.86,1),5),(.80,2.0,(1,.60,.28),6),(1.35,1.6,(.75,.88,1),3))):
    m=D.materials.new('BULB1608_%d'%i); m.use_nodes=True; b_=m.node_tree.nodes['Principled BSDF']; b_.inputs['Base Color'].default_value=(0,0,0,1); b_.inputs['Emission Color'].default_value=(*c_,1); b_.inputs['Emission Strength'].default_value=e_
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.024,segments=16,ring_count=10,location=(x_,13+.4*i%1.1,z_)); o_=bpy.context.object; o_.name='LOOK_BULB1608_%d'%i; o_.data.materials.append(m)
    for x,q in((1,False),(CUT-1,False),(CUT,True)): o_.hide_render=q; o_.keyframe_insert('hide_render',frame=x)
switched(area('KEY_A1608',(.75,9.9,2.75),(-.1,4.2,.3),36,(.78,.90,1.0),1.2,.12),'A')
switched(area('KEY_B1608',(-2.5,5.4,2.3),(-.1,3.6,.7),70,(.78,.90,1.0),1.2,.12),'B')
switched(area('PILLAR1608',(-.52,3.52,1.18),(-.36,5.6,.0),1.6,(1,.80,.55),.07,.80),'B')
switched(area('GLINT1608',(1.05,6.4,1.0),(0,3.09,.85),9,(.80,.92,1.0),.12,1.1),'B')
def glass_and_bronze():
    """render script"""
    nt=D.materials['LENS_16_07'].node_tree; N_=nt.nodes; LK=nt.links.new
    def m(op,a,b=0,c=None):
        n=N_.new('ShaderNodeMath'); n.operation=op
        for i,v in enumerate((a,b,c)):
            if v is None: continue
            if isinstance(v,(int,float)): n.inputs[i].default_value=v
            else: LK(v,n.inputs[i])
        return n.outputs[0]
    def near(x,half,soft):
        n=N_.new('ShaderNodeMapRange'); n.interpolation_type='SMOOTHSTEP'; n.inputs[1].default_value=half+soft; n.inputs[2].default_value=half; LK(m('ABSOLUTE',x),n.inputs[0]); return n.outputs[0]
    tc=N_.new('ShaderNodeTexCoord'); sp=N_.new('ShaderNodeSeparateXYZ'); LK(tc.outputs['Object'],sp.inputs[0]); x=sp.outputs[0]
    u=m('DIVIDE',m('SUBTRACT',x,m('MULTIPLY',m('SIGN',x),.0335)),.0245); v=m('DIVIDE',m('SUBTRACT',sp.outputs[2],.0195),.0178)
    nz=N_.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=140; LK(tc.outputs['Object'],nz.inputs['Vector'])
    arc=m('SUBTRACT',v,m('SUBTRACT',.56,m('MULTIPLY',m('MULTIPLY',u,u),.62))); line=m('MULTIPLY',near(arc,.035,.07),near(m('ADD',u,.12),.38,.34)); line=m('MULTIPLY',line,m('ADD',.45,m('MULTIPLY',nz.outputs[0],.9)))
    fu=m('DIVIDE',m('ADD',u,.30),.36); fv=m('DIVIDE',m('ADD',v,.34),.52); r2=m('SQRT',m('ADD',m('MULTIPLY',fu,fu),m('MULTIPLY',fv,fv)))
    ridge=m('MULTIPLY',m('ADD',m('SINE',m('ADD',m('MULTIPLY',r2,40),m('MULTIPLY',nz.outputs[0],9))),1),.5); fp=m('MULTIPLY',m('MULTIPLY',ridge,near(r2,.75,.3)),m('MULTIPLY',m('GREATER_THAN',x,0),m('GREATER_THAN',nz.outputs[0],.44)))
    on=N_.new('ShaderNodeValue')
    for f_,q in((1,0),(168,0),(200,1),(CUT,1)): on.outputs[0].default_value=q; on.outputs[0].keyframe_insert('default_value',frame=f_)
    em=N_.new('ShaderNodeEmission'); em.inputs[0].default_value=(.80,.90,1,1); LK(m('MULTIPLY',m('ADD',m('MULTIPLY',line,.060),m('MULTIPLY',fp,.010)),on.outputs[0]),em.inputs[1])
    o=next(n for n in N_ if n.type=='OUTPUT_MATERIAL'); ad=N_.new('ShaderNodeAddShader'); LK(o.inputs[0].links[0].from_socket,ad.inputs[0]); LK(em.outputs[0],ad.inputs[1]); LK(ad.outputs[0],o.inputs[0])
    nt=D.materials['S16_bronze_lid'].node_tree
    for b in[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED']:
        c=b.inputs['Base Color']; x_=nt.nodes.new('ShaderNodeMix'); x_.data_type='RGBA'; x_.blend_type='MULTIPLY'; a_,t_,r_=[q for q in x_.inputs if q.type=='RGBA'][0],[q for q in x_.inputs if q.type=='RGBA'][1],[q for q in x_.outputs if q.type=='RGBA'][0]
        if c.is_linked: nt.links.new(c.links[0].from_socket,a_)
        else: a_.default_value=c.default_value
        t_.default_value=(.95,.62,.36,1); nt.links.new(r_,c)
        for f_,q in((1,1),(CUT-1,1),(CUT,0)): x_.inputs[0].default_value=q; x_.inputs[0].keyframe_insert('default_value',frame=f_)
    if nt.animation_data:
        for c in K.fcurves(nt):
            if 'Mix' in c.data_path:
                for k in c.keyframe_points: k.interpolation='CONSTANT'
glass_and_bronze()
end=area('END1608',(.55,5.5,1.05),(0,3.09,.95),1,(1,.84,.64),.10,.80)
for x,k in((1,0),(490,0),(508,5),(540,5),(572,.8),(604,0)): end.data.energy=k; end.data.keyframe_insert('energy',frame=x)
pil=D.objects['PILLAR1608'].data; pil.animation_data_clear()
for x,k in((1,0),(CUT-1,0),(CUT,2.2),(478,2.2),(500,0)): pil.energy=k; pil.keyframe_insert('energy',frame=x)
for k in K.fcurves(pil)[0].keyframe_points: k.interpolation='CONSTANT' if k.co.x in(1,CUT-1) else 'LINEAR'
dome=area('DOME1608',(0,2.95,1.70),(0,2.95,0),7,WARM,.30,.035)
for x in range(1,N+1,4): dome.data.energy=(2.2 if x<CUT else 5)*(1+.05*noise.noise(V((x*.05,3,0)))+.03*noise.noise(V((x*.4,9,0)))); dome.data.keyframe_insert('energy',frame=x)
b=D.objects['BODY']; bm=bmesh.new(); bm.from_mesh(b.data); im=[i for i,m in enumerate(b.data.materials) if m and m.name.startswith('H_interior')]; mw=b.matrix_world
bmesh.ops.delete(bm,geom=[q for q in bm.faces if q.material_index in im and all(3.45<(mw@v.co).y<3.85 and 1.28<(mw@v.co).z<1.36 for v in q.verts)],context='FACES'); bm.to_mesh(b.data); bm.free()
if True:
    K.append('props_1603.blend',['ROSES_BARE','PHOTO_FRAME'])
    for n_ in('ROSES_BARE_ROOT','FRAME_ROOT','FRAME_GLASS'):
        if n_ not in D.objects: raise RuntimeError('16-08: '+n_+' is missing from props_1603.blend')
    ro=D.objects.get('ROSES_BARE_ROOT')
    if ro: ro.parent=CR; ro.location.y-=.40
    FR=D.objects.get('FRAME_ROOT')
    if FR: FR.location=(-.225,3.235,.752); FR.rotation_euler=(0,0,pi+.10); bpy.context.view_layer.update(); hang(FR); photo.dress(.5)

from mathutils.bvhtree import BVHTree
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); BVH={}
for n_ in('CASKET_BODY','LID_FOOT_SHELL'):
    o=D.objects[n_].evaluated_get(dg); me=o.to_mesh(); M=o.matrix_world.copy(); BVH[n_]=BVHTree.FromPolygons([M@v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons]); o.to_mesh_clear()
del dg,o,me
def ray(name,p,d):
    q,n,_,_=BVH[name].ray_cast(V(p),V(d).normalized());
    if q is None: return None,None
    return q,(n if n.dot(V(d))<0 else -n)
COP=mat('COPPER1608',(.86,.40,.20),.17,1); DK=mat('SLOT1608',(.01,.006,.004),.8)
def screw(p,n,turn,r=.0072):
    vs=[(0,0,.0042)];fs=[]; n_=20
    for rr,z in((r*.55,.0038),(r*.9,.0022),(r,.0004)):
        for i in range(n_): a=2*pi*i/n_; vs.append((rr*math.cos(a),rr*math.sin(a),z))
    for i in range(n_):
        j=(i+1)%n_; fs.append((0,1+i,1+j))
        for k in(0,1): fs.append((1+k*n_+i,1+(k+1)*n_+i,1+(k+1)*n_+j,1+k*n_+j))
    o=mesh('SCREW1608',vs,fs,COP); s=mesh('SLOT1608',[(-r*.8,-.0009,.0046),(r*.8,-.0009,.0046),(r*.8,.0009,.0046),(-r*.8,.0009,.0046)],[(0,1,2,3)],DK,False)
    s.parent=o; o.location=p; o.rotation_euler=(n.to_track_quat('Z','Y').to_matrix()@Matrix.Rotation(turn,3,'Z')).to_euler(); return o
tb=D.objects['TAG_FUNERAL_HOME']; bv_=BVHTree.FromPolygons([v.co for v in tb.data.vertices],[tuple(p.vertices) for p in tb.data.polygons])
tm=D.objects['TAG_NAME']; cu_=D.curves.new('TAGTXT','FONT'); cu_.body='Mel Bonfiglio'; cu_.font=D.fonts.load(ROOT+'/cluster/fonts/FilmSerif.ttf'); cu_.size=.0128; cu_.align_x='CENTER'; cu_.align_y='CENTER'; cu_.offset=.00012; to_=link(D.objects.new('TAGTXT',cu_)); bpy.context.view_layer.update(); me=D.meshes.new_from_object(to_.evaluated_get(bpy.context.evaluated_depsgraph_get())); D.objects.remove(to_)
for v in me.vertices:
    x_,z_=.183-v.co.x,.186-.004+v.co.y; q_=bv_.ray_cast(V((x_,2,z_)),V((0,-1,0)))[0]; v.co=(x_,(q_.y if q_ else 1.05)+.0004,z_)
me.materials.append(mat('TAGINK1608',(.008,.008,.012),.6)); tm.data=me
SC=[]
for y in(1.2,1.42,1.64,1.86,2.08,2.30,2.52,2.74,2.96):
    p,n=ray('CASKET_BODY',(-2,y,.792),(1,0,0)); SC.append(screw(p,n,R.uniform(0,3)))
for x in(-.24,-.08,.08,.24):
    p,n=ray('CASKET_BODY',(x,5,.792),(0,-1,0)); SC.append(screw(p,n,R.uniform(0,3)))
for o in SC: o.location=V(o.location)-CAS; o.parent=CR

for fr,v in((1,0),(583,0),(586,.85),(588,.6),(593,.8),(597,.65),(601,0)): C.slit_glow(fr,v,(.075,3.09,.8155) if fr==1 else None,.055 if fr==1 else None)

HITS=[(D0+261,1.0),(D0+266,.6),(D0+300,.18)]
CB=V(CR.location)
def rock(x):
    a=0
    for h,s in HITS:
        t=x-h
        if t>=0: a+=s*math.exp(-t/13)*math.sin(t*.62)
    return a
for x in[1]+list(range(D0+256,N+1)):
    a=rock(x); CR.rotation_euler=(-.0055*a,.009*a,.002*a); CR.location=CB+V((.0015*a,-.007*max(0,a),-.0022*abs(a))); CR.keyframe_insert('rotation_euler',frame=x); CR.keyframe_insert('location',frame=x)

K.append('hearse_casket.blend',['PETALS']); PM=[o for o in D.collections['PETALS'].objects if o.type=='MESH']
for o in PM: o.hide_render=True
PMAT=[]
for i_,(c0,c1,edge) in enumerate((((.60,.50,.38),(.20,.09,.03),.62),((.42,.30,.18),(.10,.045,.018),.50),((.22,.12,.06),(.05,.022,.010),.42),((.66,.58,.47),(.28,.14,.06),.72))):
    m=D.materials.new('PETAL1608_%d'%i_); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=.72; at=nt.nodes.new('ShaderNodeAttribute'); at.attribute_name='rim'; nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=160; nz.inputs['Detail'].default_value=5
    ad=nt.nodes.new('ShaderNodeMath'); ad.operation='MULTIPLY_ADD'; ad.inputs[1].default_value=.75; nt.links.new(nz.outputs[0],ad.inputs[0]); nt.links.new(at.outputs['Fac'],ad.inputs[2]); mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value=edge+.10; mr.inputs[2].default_value=edge+.62; nt.links.new(ad.outputs[0],mr.inputs[0])
    mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; A_c=[q for q in mx.inputs if q.type=='RGBA']; A_c[0].default_value=(*c0,1); A_c[1].default_value=(*c1,1); nt.links.new(mr.outputs[0],mx.inputs[0]); nt.links.new([q for q in mx.outputs if q.type=='RGBA'][0],b.inputs['Base Color']); PMAT.append(m)
def petal(i,loc,rot):
    """render script"""
    r=random.Random(900+i*7); L_=r.uniform(.014,.036); W_=L_*r.uniform(.62,1.05); n=18; cu=r.uniform(.3,2.6); lo=r.uniform(-.5,1.6); tw=r.uniform(-.8,.8); notch=r.uniform(0,.22); ph=r.uniform(0,9)
    vs=[];fs=[];rim=[]
    for a in range(n+1):
        v=a/n; half=W_/2*(math.sin(pi*min(1,v*.93+.05))**.62)*(1+.12*noise.noise(V((v*3,ph,0))))
        for b in range(n+1):
            u=b/n*2-1; e=max(abs(u),abs(2*v-1)); x=u*half; y=(v-.5)*L_*(1-notch*(1-u*u)*max(0,v-.7)/.3); z=L_*(.16*cu*u*u*(.4+v*.6)+.20*lo*(v-.4)**2+tw*.10*u*(v-.5))+.0012*noise.noise(V((u*2.2,v*2.6,ph)))*(1+2*e*e)
            k=max(0,abs(u)-.72)/.28; x-=math.copysign(half*.30*k*k*min(1.4,cu),u); z+=L_*.10*k*k*cu
            vs.append((x,y,z)); rim.append(e**2)
    for a in range(n):
        for b in range(n): q=a*(n+1)+b; fs.append((q,q+1,q+n+2,q+n+1))
    z0=min(q[2] for q in vs); me=D.meshes.new('PET1608'); me.from_pydata([(x,y,z-z0) for x,y,z in vs],[],fs); me.polygons.foreach_set('use_smooth',[True]*len(fs)); me.attributes.new('rim','FLOAT','POINT').data.foreach_set('value',rim); me.materials.append(PMAT[(i*3+i//4)%4])
    o=link(D.objects.new('PET1608',me)); so=o.modifiers.new('t','SOLIDIFY'); so.thickness=.0003; o.location=loc; o.rotation_euler=rot; return o
for i in range(8):
    if i%2: petal(i,(R.uniform(-.5,.55),R.uniform(3.2,3.5),.757),(R.uniform(-.2,.2),R.uniform(-.2,.2),R.uniform(0,6.3)))
    else: petal(i,(R.uniform(-.9,1.0),R.uniform(3.9,5.4),.006),(0,0,R.uniform(0,6.3)))
def fall(i,start,p0,p1,dur):
    o=petal(20+i,p0,(0,0,0)); a=R.uniform(0,6.28); r0=[R.uniform(-1,1) for _ in range(3)]; d=V(p1)-V(p0)
    for x in range(start-2,start+dur+1,2):
        t=min(1,max(0,(x-start)/dur)); w=min(1,t*5)*(1-t)**.5
        o.location=(p0[0]+d.x*t+.05*w*math.sin(a+t*9),p0[1]+d.y*t+.04*w*math.cos(a+t*7.4),p0[2]+d.z*(t*.75+t*t*.25))
        o.rotation_euler=(r0[0]*(1-t)+.75*w*math.sin(a+t*9+1),.75*w*math.cos(a+t*9),a+t*2.6*r0[2]); o.keyframe_insert('location',frame=x); o.keyframe_insert('rotation_euler',frame=x)
    visible_from(o,start-2)
fall(2,D0+260,(.27,2.85,1.52),(.36,3.42,.758),62); fall(5,D0+264,(-.30,2.80,1.55),(-.36,3.40,.758),74);
fall(11,D0+290,(-.24,2.9,1.55),(-.44,3.36,.758),70); fall(17,D0+349,(-.29,2.95,1.48),(-.42,3.44,.758),66)

for i,(px,py,fr,rad,st,life) in enumerate(((.03,2.955,D0+270,.17,.80,210),(-.12,2.90,D0+318,.19,.88,240),(.09,2.985,D0+352,.155,1.0,330))):
    q,_=ray('LID_FOOT_SHELL',(px,py,3),(0,0,-1)); C.breath(1,tuple(q),.02,0,slot=i+1)
    for x,k,v in((fr-1,.15,0),(fr+3,.45,.55),(fr+12,.85,.95),(fr+22,1.0,1),(fr+44,1.0,.95),(fr+life*.6,1.04,.55),(fr+life,1.08,.12)): C.breath(int(x),None,rad*k,st*v,slot=i+1)

bd=mat('BEAD1608',(1,1,1),.0); bb=bd.node_tree.nodes['Principled BSDF']; bb.inputs['Transmission Weight'].default_value=1; bb.inputs['IOR'].default_value=1.33
for i in range(11):
    x=[-.21,.12,.02,-.09,.22,-.16,.07,.17,-.03,-.24,.14][i]; y0=2.93+R.uniform(-.05,.05); fr=D0+266+i*11; r=.0062*R.uniform(.75,1.35)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,radius=r); o=bpy.context.object; o.name='BEAD1608'; o.data.materials.append(bd); o.parent=CR
    for q in o.data.polygons: q.use_smooth=True
    pts=[]
    for y in(y0,y0,y0+.02,y0+.05,3.03,3.06,3.085): q,n_=ray('LID_FOOT_SHELL',(x,y,3),(0,0,-1)); pts.append((q,n_))
    wait=R.randint(8,34); T_=(0,5,wait+8,wait+20,wait+34,wait+40,wait+48)
    q,n_=pts[0]; o.location=q+V((0,0,.30))-CAS; o.keyframe_insert('location',frame=fr-7); visible_from(o,fr-7)
    for t,(q,n_) in zip(T_,pts): o.location=q+n_*r*.25-CAS; o.rotation_euler=n_.to_track_quat('Z','Y').to_euler(); o.scale=(1,1,.62); o.keyframe_insert('location',frame=fr+t); o.keyframe_insert('rotation_euler',frame=fr+t); o.keyframe_insert('scale',frame=fr+t)

def rack(cam,fo):
    c=cam.data
    for q in K.fcurves(c):
        if q.data_path=='dof.focus_distance': fd=q
    lo=sorted((q for q in K.fcurves(cam) if q.data_path=='location'),key=lambda q:q.array_index)
    for k in fd.keyframe_points:
        x=max(k.co.x,fo[0][0]); a=[q for q in fo if q[0]<=x]; b=[q for q in fo if q[0]>x]; p=V(a[-1][1])
        if b: t=max(0,min(1,(x-a[-1][0])/(b[0][0]-a[-1][0]))); p=p.lerp(V(b[0][1]),t*t*(3-2*t))
        k.co.y=max(.05,(p-V([q.evaluate(k.co.x) for q in lo])).length); k.interpolation='LINEAR'
    fd.update()
def lens(cam,depth):
    c=cam.data; c.dof.aperture_ratio=1.33
    fd=next(q for q in K.fcurves(c) if q.data_path=='dof.focus_distance'); fl=next(q for q in K.fcurves(c) if q.data_path=='lens')
    for x in range(1,N+1,6): d=K._hermite(depth,x).x; c.dof.aperture_fstop=max(1.4,min(22,d*fl.evaluate(x)**2/(50*fd.evaluate(x)))); c.dof.keyframe_insert('aperture_fstop',frame=x)
PR=V(LID['target'])
def thru(c,t): c,t=V(c),V(t); return tuple(c+(t-c)*(c.z/(c.z-t.z)))
C_=[(.115,2.02,1.655),(.085,1.98,1.665),(.050,1.99,1.670),(.020,2.02,1.680),(-.010,2.10,1.695),(-.030,2.18,1.705),(-.045,2.28,1.710),(-.055,2.36,1.710)]
A_=K.camera([
  (1,C_[0],thru(C_[0],(.045,2.84,1.340)),100),
  (110,C_[1],thru(C_[1],(.005,2.84,1.350)),100),
  (210,C_[2],thru(C_[2],(-.010,2.84,1.355)),100),
  (300,C_[3],thru(C_[3],(-.030,2.84,1.368)),98),
  (346,C_[4],(-.30,7.75,0),96),(CUT,C_[5],(-.34,7.35,0),92),(N,C_[5],(-.34,7.35,0),92)],
  shake=.35,fstop=4,seed=8,name='CAM_A1608')
rack(A_,[(1,(.05,2.82,1.365)),(150,(.05,2.82,1.365)),(192,(-.08,2.86,1.37)),(226,(.0,2.85,1.37)),(304,(-.05,2.85,1.37)),(342,(-.55,8.0,0)),(CUT,(-.44,7.1,0)),(N,(-.44,7.1,0))])
lens(A_,[(1,(.10,0,0)),(300,(.10,0,0)),(330,(.30,0,0)),(N,(.34,0,0))])
B_=K.camera([
  (CUT,(-.12,8.70,1.20),(-.40,6.20,.0),62),
  (430,(-.11,8.15,1.14),(-.37,5.55,.0),66),
  (470,(-.10,7.65,1.10),(-.35,5.12,.0),70),
  (491,(-.10,7.76,1.04),(-.32,5.02,.0),72),
  (516,(-.078,9.12,.205),(-.03,3.09,-.24),60),
  (533,(-.070,9.02,.215),(-.02,3.09,-.14),62),
  (554,(.0,8.50,.50),(.04,3.09,.62),104),
  (576,(.13,7.60,.895),(.075,3.09,.812),205),
  (602,(.15,7.40,.890),(.070,3.09,.812),208),
  (617,(.24,6.02,1.25),(-1.66,3.45,.42),42),
  (636,(.18,5.60,1.55),(-.25,3.15,1.05),42),
  (662,(.07,5.00,1.70),(.0,3.0,1.18),46),
  (710,(.03,4.92,1.71),(.0,3.0,1.14),46),
  (780,(.05,5.22,1.72),(.01,3.04,1.00),43)],
  shake=.5,fstop=5.6,seed=9,name='CAM_B1608')
rack(B_,[(CUT,(-.40,6.6,0)),(446,(-.34,5.25,0)),(496,(-.33,5.2,0)),(514,(0,3.5,0)),(533,(0,3.5,0)),(554,(.07,3.2,.8)),(602,(.07,3.09,.81)),(615,(-1.7,3.3,.3)),(629,(-1.3,3.9,.3)),(644,(0,3.0,1.3)),(780,(0,3.03,1.22))])
lens(B_,[(CUT,(.22,0,0)),(570,(.10,0,0)),(602,(.10,0,0)),(617,(.30,0,0)),(650,(.24,0,0)),(780,(.30,0,0))])
S.timeline_markers.new('A',frame=1).camera=A_; S.timeline_markers.new('B',frame=CUT).camera=B_; S.camera=A_
T.shake_camera(B_,D0+262,.008,12)

for n_ in('CASKET_INTERIOR','CASKET_MATTRESS','CASKET_FALSE_BOTTOM'):
    if n_ in D.collections:
        for o in D.collections[n_].all_objects:
            if 'SLIT' not in o.name: o.hide_render=True
for o in D.objects:
    if o.name.startswith(('LID_HEAD_TUFT','LID_HEAD_PUFF','LID_FOOT_TUFT','LID_FOOT_PUFF')): o.hide_render=True
def cull():
    """render script"""
    see=[]
    for c,fr in((A_,range(1,CUT,24)),(B_,range(CUT,N+1,8))):
        for x in fr:
            S.frame_set(x); m=c.matrix_world.inverted(); t=18/c.data.lens*1.35; see.append((m,t)); see.append((m@Matrix.Diagonal((1,1,-1,1)),t))
    n=0
    for o in S.objects:
        if o.type!='MESH' or o.hide_render or o.animation_data or o.name.startswith(('water16','PET','LOOK')): continue
        bb=[o.matrix_world@V(q) for q in o.bound_box]; p=sum(bb,V())/8; r=max((q-p).length for q in bb)
        if r>1.1 or (p-V((-.3,4,.6))).length<3.2: continue
        ok=False
        for m,t in see:
            q=m@p
            if -q.z>-r and abs(q.x)<-q.z*t+r*1.3 and abs(q.y)<-q.z*t*.5625+r*1.3: ok=True; break
        if not ok: o.hide_render=True; n+=1
    gone=[o for o in S.objects if o.type=='MESH' and o.hide_render and not o.animation_data and not o.children and not o.name.startswith(('LID_','CASKET','TAG','HAT','HERO','GLASS','LENS','DROP'))]
    D.batch_remove(gone); D.orphans_purge(do_recursive=True)
    key={}; k=0
    for i in list(D.images):
        if i.source!='FILE' or not i.size[0]: continue
        q=(i.name.rsplit('.',1)[0] if i.name[-3:].isdigit() else i.name,tuple(i.size),i.colorspace_settings.name,i.packed_file.size if i.packed_file else i.filepath)
        if q in key: i.user_remap(key[q]); k+=1
        else: key[q]=i
    print('CULL',n,'objects',k,'pictures')
cull()
lit=D.collections.new('LID_ONLY1608')
for o in CR.children_recursive:
    if o.type in('MESH','CURVE'): lit.objects.link(o)
D.objects['KEY_A1608'].light_linking.receiver_collection=lit; D.objects['WARM_A1608'].light_linking.receiver_collection=lit
for o in('GLINT1608','END1608'): D.objects[o].light_linking.receiver_collection=lit
for m in D.materials:
    if m.name.startswith('water16_print_'):
        for q in m.node_tree.nodes:
            if q.type=='BSDF_TRANSPARENT' and q.inputs[0].default_value[0]<.5: q.inputs[0].default_value=(.80,.79,.78,1)
            if q.type=='BSDF_GLOSSY': q.inputs['Roughness'].default_value=.05
for n_ in('飘雪0','飘雪1'): D.objects[n_].hide_render=True

for n_ in('H_tailbar','H_tail'):
    nt=D.materials[n_].node_tree; p_=nt.nodes['Principled BSDF']; g_=nt.nodes.new('ShaderNodeNewGeometry'); w_=nt.nodes.new('ShaderNodeTexWave'); w_.bands_direction='Z'; w_.inputs['Scale'].default_value=38; w_.inputs['Distortion'].default_value=.4; nt.links.new(g_.outputs['Position'],w_.inputs['Vector'])
    n2=nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=9; nt.links.new(g_.outputs['Position'],n2.inputs['Vector'])
    a_=nt.nodes.new('ShaderNodeMath'); a_.operation='POWER'; a_.inputs[1].default_value=4; nt.links.new(w_.outputs[1],a_.inputs[0]); b_=nt.nodes.new('ShaderNodeMath'); b_.operation='MULTIPLY'; nt.links.new(a_.outputs[0],b_.inputs[0]); nt.links.new(n2.outputs[0],b_.inputs[1]); c_=nt.nodes.new('ShaderNodeMath'); c_.operation='MULTIPLY'; c_.inputs[1].default_value=.30 if n_=='H_tailbar' else .03; nt.links.new(b_.outputs[0],c_.inputs[0]); nt.links.new(c_.outputs[0],p_.inputs['Emission Strength'])
    bu=nt.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=.6; bu.inputs['Distance'].default_value=.002; nt.links.new(w_.outputs[1],bu.inputs['Height']); nt.links.new(bu.outputs[0],p_.inputs['Normal']); p_.inputs['Base Color'].default_value=(.05,.002,.002,1)
look.lowkey(key=['1608'],fill=.10)
look.wear(1.0)
look.haze(.008,box=((-2.6,3.95,.02),(1.9,11.5,3.2)))

T.narr('他女儿等了一夜。这口棺材，只有她有权利打开。',8,122)
T.name_card('Rosalie',start=128,end=222)
T.speak('Rosalie','他是一个人待着的吗？',en='Was he alone?',start=130,dur=64)
T.speak('外婆','没有，妹子。',en='No, mami.',start=228,dur=40)
T.speak('外婆','我一直陪着他。',en='I was with him.',start=276,dur=50)
T.speak('Richie','嘿，老板。',en='Hey, boss,',start=D0+270,dur=40)
T.speak('Richie','没事了，我来了，我在这儿呢。',en="Hey. I got you. I'm here.",start=D0+314,dur=72)
S.frame_set(1)
T.finish(A_)
