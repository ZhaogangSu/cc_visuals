"""render script"""
import bpy,bmesh,sys,os,math,random
from bpy_extras import anim_utils
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(HERE,'..','..','lib'))
import fx01 as fx,text3d as T,look
import dress_street as ds
from fx01 import V,D,pi
from mathutils import Matrix,noise as MN
N=510;S=fx.init(N,ev=.55,look='AgX - Medium High Contrast');R=random.Random(101)
S.render.film_transparent=False;S.cycles.caustics_refractive=False;S.cycles.caustics_reflective=False
S.cycles.max_bounces=max(S.cycles.max_bounces,14);S.cycles.transmission_bounces=14
fx.hide('HEARSE','ESCALADE','BENZ','VAN','esc_hl','esc_hl.001','hl2','nutcracker','carlights')
for n in('ESC','ESC2','BENZ_ROOT','VAN_ROOT','HEARSE_ROOT'):
    o=D.objects.get(n)
    if o:
        for c in o.children_recursive:c.hide_render=True
CARY=10.3;D.objects['ROOT_A'].location.y=CARY;bpy.context.view_layer.update()
with D.libraries.load(os.path.join(HERE,'..','..','sets','props_0101.blend'),link=False) as (a,b):b.images=[i for i in a.images if i.startswith('P1_')];b.materials=['X_xue']
XUE=D.materials['X_xue']

class NT:
    def __init__(s,m):s.m=m;s.N=m.node_tree.nodes;s.L=m.node_tree.links
    def n(s,t,**k):
        x=s.N.new(t)
        for a,b in k.items():setattr(x,a,b)
        return x
    def M(s,op,a,b=None,c=None,clamp=False):
        x=s.n('ShaderNodeMath',operation=op,use_clamp=clamp)
        for i,v in enumerate((a,b,c)):
            if v is None:continue
            if isinstance(v,(int,float)):x.inputs[i].default_value=v
            else:s.L.new(v,x.inputs[i])
        return x.outputs[0]
    def time(s):
        v=s.n('ShaderNodeValue');fx.key(v.outputs[0],'default_value',[(0,0),(N+1,(N+1)/30)],interp='LINEAR');return v.outputs[0]
    def xyz(s):
        x=s.n('ShaderNodeSeparateXYZ');s.L.new(s.n('ShaderNodeNewGeometry').outputs['Position'],x.inputs[0]);return x.outputs
def group(x,y):return (math.floor(y/7)*.29+math.floor(x/10)*.37)
def duty(u):return min(1,max(.07,.62+1.9*math.sin(2*pi*u)))
def blink(m,base,phase,period=2.4):
    """render script"""
    a=NT(m);p=a.xyz();t=a.time();g=a.M('ADD',a.M('MULTIPLY',a.M('FLOOR',a.M('DIVIDE',p[1],7)),.29),a.M('MULTIPLY',a.M('FLOOR',a.M('DIVIDE',p[0],10)),.37))
    u=a.M('ADD',a.M('ADD',a.M('DIVIDE',t,period),g),phase)
    c=a.M('MULTIPLY_ADD',a.M('SINE',a.M('MULTIPLY',u,2*pi)),1.9,.62);c=a.M('MINIMUM',a.M('MAXIMUM',c,.07),1)
    a.L.new(a.M('MULTIPLY',c,base),fx.bsdf(m).inputs['Emission Strength'])
def chase(m,base,lo=.3,wave=2.2,hz=1.5,axes=(1,1,.6)):
    """render script"""
    a=NT(m);p=a.xyz();t=a.time();s=a.M('ADD',a.M('ADD',a.M('MULTIPLY',p[0],axes[0]),a.M('MULTIPLY',p[1],axes[1])),a.M('MULTIPLY',p[2],axes[2]))
    w=a.M('SINE',a.M('MULTIPLY',a.M('SUBTRACT',a.M('DIVIDE',s,wave),a.M('MULTIPLY',t,hz)),2*pi));w=a.M('POWER',a.M('MULTIPLY_ADD',w,.5,.5),2.2)
    a.L.new(a.M('MULTIPLY',a.M('MULTIPLY_ADD',w,1.45,lo),base),fx.bsdf(m).inputs['Emission Strength'])
for i,(n,b) in enumerate((('xl0',30),('xl1',18),('xl2',42),('xl3',22))):blink(D.materials[n],b,i*.25,3.4)
chase(D.materials['bw'],20,.45,2.6,.7)
def bulbmat(name,col,st):return fx.mat(name,col,.35,emit=col,strength=st)
BLK=fx.mat('X_steel',(.02,.022,.025),.45,.6)
def mesh(name,mats):
    me=D.meshes.new(name);o=fx.link(D.objects.new(name,me))
    for m in mats:me.materials.append(m)
    return o
_ico=bmesh.new();bmesh.ops.create_icosphere(_ico,subdivisions=2,radius=1);_iv=[v.co.copy() for v in _ico.verts];_if=[[v.index for v in f.verts] for f in _ico.faces]
def bulbs(name,pts,mats,r,pick=lambda i:0,long=1.0):
    v=[];f=[];mi=[]
    for i,p in enumerate(pts):
        b=len(v);v+=[(p[0]+c.x*r,p[1]+c.y*r,p[2]+c.z*r*long) for c in _iv];f+=[[b+k for k in q] for q in _if];mi+=[pick(i)]*len(_if)
    o=mesh(name,mats);o.data.from_pydata(v,[],f);o.data.polygons.foreach_set('material_index',mi);o.data.polygons.foreach_set('use_smooth',[True]*len(f));o.data.update();return o
def wire(name,pts,r,m):
    c=D.curves.new(name,'CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=1;s=c.splines.new('POLY');s.points.add(len(pts)-1)
    for q,p in zip(s.points,pts):q.co=(*p,1)
    c.materials.append(m);return fx.link(D.objects.new(name,c))

def tex(a,name,scale=1,vec=None,box=False):
    t=a.n('ShaderNodeTexImage');t.image=D.images[name]
    if box:t.projection='BOX';t.projection_blend=.25
    mp=a.n('ShaderNodeMapping');mp.inputs['Scale'].default_value=(scale,)*3 if not hasattr(scale,'__len__') else scale
    a.L.new(vec or a.n('ShaderNodeTexCoord').outputs['Object' if box else 'UV'],mp.inputs[0]);a.L.new(mp.outputs[0],t.inputs[0]);return t.outputs[0]
def nz(a,scale,det=4,rough=.55,vec=None,dist=0):
    n=a.n('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=det;n.inputs['Roughness'].default_value=rough;n.inputs['Distortion'].default_value=dist
    a.L.new(vec or a.n('ShaderNodeTexCoord').outputs['Object'],n.inputs['Vector']);return n.outputs[0]
def ss(a,x,lo,hi,c=0,d=1):
    m=a.n('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');a.L.new(x,m.inputs[0])
    for i,v in enumerate((lo,hi,c,d)):m.inputs[i+1].default_value=v
    return m.outputs[0]
def mixc(a,f,x,y):
    m=a.n('ShaderNodeMix',data_type='RGBA')
    for v,i in((f,0),(x,6),(y,7)):
        if isinstance(v,tuple):m.inputs[i].default_value=(*v,1)
        elif isinstance(v,(int,float)):m.inputs[i].default_value=v
        else:a.L.new(v,m.inputs[i])
    return m.outputs[2]
def bump(a,h,dist,st=1,nrm=None):
    b=a.n('ShaderNodeBump');b.inputs['Strength'].default_value=st;b.inputs['Distance'].default_value=dist;a.L.new(h,b.inputs['Height'])
    if nrm:a.L.new(nrm,b.inputs['Normal'])
    return b.outputs[0]
def lathe(name,prof,mat,seg=48,parent=None,uvs=(1,1),fn=None):
    """render script"""
    v=[];f=[];m=len(prof)
    for r,z in prof:
        for k in range(seg):
            t=2*pi*k/seg;p=(r*math.cos(t),r*math.sin(t),z);v.append(fn(*p) if fn else p)
    for i in range(m-1):
        for k in range(seg):a=i*seg+k;b=i*seg+(k+1)%seg;f.append((a,b,b+seg,a+seg))
    o=mesh(name,[mat]);o.data.from_pydata(v,[],f);uv=o.data.uv_layers.new();q=0
    for i in range(m-1):
        for k in range(seg):
            for u,w in((k,i),(k+1,i),(k+1,i+1),(k,i+1)):uv.data[q].uv=(u/seg*uvs[0],w/(m-1)*uvs[1]);q+=1
    o.data.polygons.foreach_set('use_smooth',[True]*len(f));o.data.update()
    if parent:o.parent=parent
    return o
def curve(pts,n):
    """render script"""
    P=[(i,p) for i,p in enumerate(pts)];return [tuple(fx.hermite(P,(len(P)-1)*i/n).to_2d()) for i in range(n+1)] if False else [(max(1e-5,fx.hermite([(i,p[0]) for i,p in enumerate(pts)],(len(pts)-1)*k/n)),fx.hermite([(i,p[1]) for i,p in enumerate(pts)],(len(pts)-1)*k/n)) for k in range(n+1)]
SNOW=fx.mat('X_snowice',(.82,.86,.92),.55);_b=fx.bsdf(SNOW).inputs;_b['Subsurface Weight'].default_value=.6;_b['Subsurface Radius'].default_value=(.004,.005,.006);_b['Subsurface Scale'].default_value=1
_a=NT(SNOW);_a.L.new(bump(_a,nz(_a,900,3,.8),.0009,.9),_b['Normal'])
ICE=fx.mat('X_ice',(.93,.97,1),.06,trans=1,ior=1.31);_a=NT(ICE);_a.L.new(bump(_a,nz(_a,130,3,.6),.0014,.7),fx.bsdf(ICE).inputs['Normal'])
def lump(name,loc,size,seed,mat=SNOW,rough=.35,parent=None,sub=4,freq=2.2):
    """render script"""
    bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1);o_=V((seed*3.7,seed*1.3,seed*7.1))
    for q in bm.verts:
        c=q.co.copy();k=1+rough*MN.fractal(c*freq+o_,.9,2.1,4)+.10*MN.noise(c*9+o_);q.co=V((c.x*size[0]*k,c.y*size[1]*k,max(-.35,c.z)*size[2]*k))
    o=mesh(name,[mat]);bm.to_mesh(o.data);bm.free();o.location=loc;o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons))
    if parent:o.parent=parent
    return o
def grains(name,pts,r0,r1,mat=SNOW,seed=1):
    """render script"""
    rr=random.Random(seed);v=[];f=[]
    for p in pts:
        b=len(v);r=rr.uniform(r0,r1);M=Matrix.Rotation(rr.uniform(0,6),3,V((rr.random(),rr.random(),rr.random()+.01)));sc=V((rr.uniform(.6,1.3),rr.uniform(.5,1),rr.uniform(.4,.9)))
        for c in _iv1:q=M@V((c.x*sc.x,c.y*sc.y,c.z*sc.z))*r;v.append((p[0]+q.x,p[1]+q.y,p[2]+q.z))
        f+=[[b+k for k in q] for q in _if1]
    o=mesh(name,[mat]);o.data.from_pydata(v,[],f);o.data.update();return o
_i1=bmesh.new();bmesh.ops.create_icosphere(_i1,subdivisions=1,radius=1);_iv1=[q.co.copy() for q in _i1.verts];_if1=[[q.index for q in f.verts] for f in _i1.faces]

COL=((1,.03,.02),(.04,.85,.12),(.06,.16,1),(1,.42,.08),(1,.62,.25));BK=[]
for i,(c,e) in enumerate(zip(COL,(30,19,34,25,25))):
    m=bulbmat('BOKEH_%d'%i,c,e);BK.append(m)
    blink(m,e,i*.2,5.2)
cells={}
for o in list(D.objects):
    if o.type!='MESH' or o.hide_render or o.name.startswith(('B_','reindeer')):continue
    for i,sl in enumerate(o.material_slots):
        k={'xl0':0,'xl1':1,'xl2':2,'xl3':3,'bw':4}.get(sl.material.name if sl.material else '',-1)
        if k<0:continue
        for p in o.data.polygons:
            if p.material_index!=i:continue
            c=o.matrix_world@p.center
            if (c-V((-2.4,12,1.5))).length<8.5 or abs(c.x)>48 or c.y<-62:continue
            q=(math.floor(c.x/1.0),math.floor(c.y/1.0),math.floor(c.z/1.1))
            if q not in cells:cells[q]=(c,k if k==4 else R.randrange(4))
for k in range(74):
    y=-24+.45*k;cells['front%d'%k]=(V((-3.95+.03*math.sin(k*2.1),y,3.3+.9*(1-abs(math.sin(pi*(y+24)/5.6))))),k%5)
CP=list(cells.values());R.shuffle(CP);CP=CP[:900]
for k in range(5):
    pt=[c for c,j in CP if j==k]
    if pt:
        b=bulbs('BOKEH_set%d'%k,pt,[BK[k]],.075);b.visible_shadow=False;b.visible_diffuse=False
SOD=(1,.52,.20);sm_=bulbmat('BOKEH_sod',SOD,95);LP=[o.matrix_world.translation for o in D.objects if o.type=='LIGHT' and (o.name=='sl' or o.name.startswith('sl.'))]
b=bulbs('BOKEH_lamps',LP,[sm_],.17);b.visible_shadow=False;b.visible_diffuse=False

CARL=D.objects.new('FARCAR',None);fx.link(CARL)
for m,y,e in((bulbmat('BOKEH_head',(1,.86,.66),120),0,0),):
    b=bulbs('FAR_head',[(-.72,0,.72),(.72,0,.72)],[m],.11);b.parent=CARL;b.visible_diffuse=False
fx.key(CARL,'location',[(1,(2.4,-60,0)),(150,(2.6,-34,0)),(260,(2.6,-17,0))],interp='LINEAR');fx.key(CARL,'hide_render',[(1,False),(262,True)],interp='CONSTANT')

WIRE=fx.mat('X_wire',(.008,.022,.011),.48);SOCK=fx.mat('X_socket',(.006,.03,.014),.38);BRASS=fx.mat('X_brass',(.62,.40,.16),.34,1);LEAD=fx.mat('X_lead',(.25,.25,.26),.35,1)
for m in(WIRE,SOCK):
    a=NT(m);h=nz(a,240,4,.7);a.L.new(bump(a,h,.0008,.7),fx.bsdf(m).inputs['Normal']);a.L.new(ss(a,nz(a,60),.35,.7,.3,.75),fx.bsdf(m).inputs['Roughness']);d=fx.bsdf(m).inputs['Base Color'];a.L.new(mixc(a,ss(a,nz(a,55,5,.7),.52,.68,0,.45),tuple(d.default_value[:3]),(.20,.19,.17)),d)
def glassmat(i,c):
    m=D.materials.new('X_glass%d'%i);m.use_nodes=True;a=NT(m);b=fx.bsdf(m);p=b.inputs;p['Transmission Weight'].default_value=1;p['IOR'].default_value=1.5
    z=a.xyz() if False else None;oc=a.n('ShaderNodeTexCoord').outputs['Object'];sp=a.n('ShaderNodeSeparateXYZ');a.L.new(oc,sp.inputs[0])
    scr=a.n('ShaderNodeMapping');scr.inputs['Scale'].default_value=(1,1,.12);scr.inputs['Rotation'].default_value=(.5,.3,0);a.L.new(oc,scr.inputs[0])
    worn=ss(a,nz(a,620,5,.75,scr.outputs[0]),.62,.70);chip=ss(a,nz(a,190,6,.7,oc),.60,.63);w=a.M('MAXIMUM',a.M('MULTIPLY',worn,.6),chip)
    a.L.new(mixc(a,w,c,(1,.93,.85)),p['Base Color'])
    a.L.new(ss(a,nz(a,85,5,.7,oc),.35,.75,.02,.17),p['Roughness'])
    a.L.new(bump(a,nz(a,300,3,.6,oc),.00025,.5),p['Normal'])

    du=a.n('ShaderNodeBsdfPrincipled');du.inputs['Base Color'].default_value=(.55,.53,.50,1);du.inputs['Roughness'].default_value=.9;du.inputs['Subsurface Weight'].default_value=0
    dm=a.M('MULTIPLY',ss(a,nz(a,420,6,.8,oc),.50,.72),ss(a,nz(a,45,3,.6,oc),.35,.65,.10,.55));up=ss(a,sp.outputs[2],-.030,.0,0,.55);fr=a.M('MULTIPLY',up,ss(a,nz(a,700,5,.85,oc),.42,.60));f=a.M('MAXIMUM',dm,fr,clamp=True)
    mx=a.n('ShaderNodeMixShader');a.L.new(f,mx.inputs[0]);a.L.new(b.outputs[0],mx.inputs[1]);a.L.new(du.outputs[0],mx.inputs[2]);out=next(n for n in a.N if n.type=='OUTPUT_MATERIAL');a.L.new(mx.outputs[0],out.inputs[0]);return m
GC=((1,.10,.035),(.12,.75,.22),(1,.50,.10),(.12,.25,1));GM=[glassmat(i,c) for i,c in enumerate(GC)];CLR=fx.mat('X_clear',(1,1,1),.0,trans=1,ior=1.5)
OUTP=curve([(.0078,.004),(.0088,-.001),(.0128,-.0085),(.0158,-.019),(.0157,-.029),(.0128,-.040),(.0080,-.049),(.0035,-.0535),(.0001,-.0548)],44)
def hero(i,loc,col,cyc,rot,ice=False):
    h=D.objects.new('HB_%d'%i,None);fx.link(h);h.location=loc;h.rotation_euler=rot
    lathe('HB_glass',OUTP,GM[col],64,h)
    lathe('HB_inner',[(max(1e-5,r-.0007),z+.0006) for r,z in OUTP][::-1],CLR,48,h)
    th=[];[th.extend([(.0084 if k%2 else .0074,.003+.0014*k)]) for k in range(9)];lathe('HB_thread',curve(th,64),BRASS,40,h)
    lathe('HB_socket',curve([(.0092,.0095),(.0112,.0092),(.0118,.011),(.0118,.029),(.0112,.0335),(.0085,.0355),(.0001,.0360)],40),SOCK,40,h)
    for z in(.0145,.0165,.0185):lathe('HB_ring',curve([(.0117,z-.0005),(.0123,z),(.0117,z+.0005)],8),SOCK,40,h)

    fm=bulbmat('X_fil%d'%i,(1,.42,.10),420);inp=fx.bsdf(fm).inputs['Emission Strength'];cinp=fx.bsdf(fm).inputs['Emission Color']
    pts=[]
    for k in range(260):
        t=k/259;an=t*2*pi*17;x=(t-.5)*.0150;pts.append((x,.00095*math.cos(an)+.0012*math.sin(t*pi),-.0235-.0062*math.sin(t*pi)+.00095*math.sin(an)))
    q=wire('HB_filament',pts,.00021,fm);q.parent=h
    for x in(-1,1):q=wire('HB_lead',[(x*.0022,0,.004),(x*.0026,0,-.008),(x*.0075,.0,-.0235)],.00022,LEAD);q.parent=h
    q=lathe('HB_stem',curve([(.0001,-.0095),(.0026,-.0090),(.0034,-.004),(.0060,.003)],16),CLR,24,h)
    pl=D.lights.new('HB_light%d'%i,'POINT');pl.color={0:(1,.16,.05),1:(.2,1,.3),2:(1,.5,.14),3:(.2,.35,1)}[col];pl.shadow_soft_size=.016;po=fx.link(D.objects.new('HB_light%d'%i,pl));po.parent=h;po.location=(0,0,-.066);po.visible_camera=False;po.visible_transmission=False
    for f in range(0,N+2,2):
        u=(f/30+cyc)%4.6;b=min(1,u/.10) if u<2.9 else max(.012,math.exp(-(u-2.9)*3.6));inp.default_value=420*b**1.6+4;inp.keyframe_insert('default_value',frame=f);cinp.default_value=(1,.10+.26*b,.012+.06*b,1);cinp.keyframe_insert('default_value',frame=f);pl.energy=.16*b**1.5;pl.keyframe_insert('energy',frame=f)
    lump('HB_cap',(0,.001,.0375),(.0125,.0145,.0085),i+3,parent=h);lump('HB_cap2',(.006,-.004,.028),(.007,.006,.010),i+9,parent=h)
    if ice:
        lathe('HB_icicle',curve([(.0066,-.0465),(.0058,-.053),(.0038,-.059),(.0026,-.068),(.0021,-.078),(.0012,-.088),(.0002,-.093)],50),ICE,28,h,fn=lambda x,y,z:(x*(1+.16*math.sin(z*900+1)),y*(1+.16*math.sin(z*760)),z))

    for f in range(0,N+4,3):h.rotation_euler=(rot[0]+.035*fx.wob(f/26+i,i),rot[1]+.045*fx.wob(f/31+i*2,i+5),rot[2]);h.keyframe_insert('rotation_euler',frame=f)
    fx.linear(h);return h
HX,HY,HZ=-2.395,16.04,1.535
def lz(y):return HZ+.040+.035*((y-15.0)/1.5)**2-.02
sy=[HY+.62-.31*k for k in range(7)]
LINE=[(HX+.010*math.sin(y*3.1),y,lz(y)) for y in [HY+1.6-.02*k for k in range(176)]]
for ph in(0,pi):wire('HB_wire',[(x+.0022*math.cos(k*.55+ph),y,z+.0022*math.sin(k*.55+ph)) for k,(x,y,z) in enumerate(LINE)],.0021,WIRE)
for i,y in enumerate(sy):
    hero(i,(HX+.010*math.sin(y*3.1),y,lz(y)-.036),(2,3,0,1,2,0,3)[i],(1.2,3.3,.35,2.4,.9,2.0,3.9)[i],(R.uniform(-.12,.12),R.uniform(-.16,.16),R.uniform(0,6)),i in(1,2,4))
rs=random.Random(5);gp=[]
for k in range(900):
    x,y,z=LINE[rs.randrange(len(LINE))];g=rs.gauss(0,.0022);gp.append((x+g,y+rs.uniform(-.01,.01),z+.0042+rs.uniform(-.001,.0022)-abs(g)*.5))
grains('HB_rime',gp,.0007,.0024,seed=2)
for k in range(16):
    x,y,z=LINE[rs.randrange(8,len(LINE)-8)];lump('HB_wsnow',(x,y,z+.003),(.0045,rs.uniform(.010,.028),.0042),k+20,sub=3)

def box(name,size,loc,m,bev=.003,parent=None,seg=3):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bmesh.ops.scale(bm,vec=size,verts=bm.verts)
    if bev:bmesh.ops.bevel(bm,geom=bm.edges[:],offset=min(bev,min(size)*.45),segments=seg,affect='EDGES',profile=.5)
    o=mesh(name,[m]);bm.to_mesh(o.data);bm.free();o.location=loc;o.parent=parent or D.objects['MAC'];return o

SO=D.objects.new('SOLDIER',None);fx.link(SO);SO.location=(-1.93,14.42,0);SO.rotation_euler=(math.radians(1.5),math.radians(-2),math.radians(50))
def paint(name,col,scale=2.2,gloss=.33,chipk=0.0,real=False,ck=0.0):
    m=D.materials.new(name);m.use_nodes=True;a=NT(m);p=fx.bsdf(m).inputs;n='P1_wood_peeling_paint_weathered_'
    uvv=a.n('ShaderNodeTexCoord').outputs['UV'];mp=a.n('ShaderNodeMapping');mp.inputs['Rotation'].default_value=(0,0,pi/2);a.L.new(uvv,mp.inputs[0]);uvv=mp.outputs[0]
    dc=tex(a,n+'Diffuse',scale,uvv);sp=a.n('ShaderNodeSeparateColor');a.L.new(dc,sp.inputs[0])
    chip=ss(a,a.M('SUBTRACT',sp.outputs[0],sp.outputs[2]),.035-chipk,.095-chipk);edge=a.M('MULTIPLY',ss(a,a.M('SUBTRACT',sp.outputs[0],sp.outputs[2]),-.03-chipk,.03-chipk),a.M('SUBTRACT',1,chip))
    tone=ss(a,nz(a,7,6,.7),.25,.8,.55,1.12);pc=a.n('ShaderNodeVectorMath',operation='SCALE');pc.inputs[0].default_value=col;a.L.new(tone,pc.inputs[3])
    c=mixc(a,a.M('MULTIPLY',edge,.55),pc.outputs[0],tuple(x*.35+.02 for x in col));wd=a.n('ShaderNodeHueSaturation');wd.inputs['Saturation'].default_value=.75;wd.inputs['Value'].default_value=.75;a.L.new(dc,wd.inputs['Color']);c=mixc(a,chip,c,wd.outputs[0])
    grime=ss(a,nz(a,16,7,.75),.52,.75,0,.55);c=mixc(a,grime,c,(.035,.028,.02));a.L.new(c,p['Base Color'])
    a.L.new(a.M('ADD',a.M('MULTIPLY',chip,.42),ss(a,nz(a,22,5,.7),.3,.75,gloss-.08,gloss+.28)),p['Roughness'])
    h=a.n('ShaderNodeSeparateColor');a.L.new(tex(a,n+'Displacement',scale,uvv),h.inputs[0]);hh=a.M('SUBTRACT',a.M('MULTIPLY',h.outputs[0],.8),a.M('MULTIPLY',chip,.9))
    ob=a.n('ShaderNodeTexCoord').outputs['Object'];wn=a.n('ShaderNodeTexNoise');wn.inputs['Scale'].default_value=11;wn.inputs['Detail'].default_value=5;a.L.new(ob,wn.inputs['Vector']);wp=a.n('ShaderNodeVectorMath',operation='MULTIPLY_ADD');a.L.new(wn.outputs[1],wp.inputs[0]);wp.inputs[1].default_value=(.045,)*3;a.L.new(ob,wp.inputs[2])
    st=a.n('ShaderNodeMapping');st.inputs['Scale'].default_value=(1,1,.55);a.L.new(wp.outputs[0],st.inputs[0])
    def crack(sc):
        vo=a.n('ShaderNodeTexVoronoi',feature='DISTANCE_TO_EDGE');vo.inputs['Scale'].default_value=sc;a.L.new(st.outputs[0],vo.inputs['Vector']);return a.M('DIVIDE',vo.outputs[0],sc)
    d1,d2=crack(17),crack(58);z=a.n('ShaderNodeSeparateXYZ');a.L.new(ob,z.inputs[0])
    wet=a.M('MAXIMUM',ss(a,z.outputs[2],.225,.30),ss(a,a.M('ABSOLUTE',a.M('SUBTRACT',z.outputs[2],.165)),.030,.0,0,.8))
    rg=ss(a,a.M('ADD',nz(a,8,5,.7,ob),a.M('ADD',a.M('MULTIPLY',wet,.20),ck)),.54,.66);near=ss(a,a.M('SUBTRACT',sp.outputs[0],sp.outputs[2]),-.075-chipk,-.02-chipk);rg=a.M('MAXIMUM',rg,a.M('MULTIPLY',near,.9));rf=a.M('MULTIPLY',rg,ss(a,nz(a,15,4,.6,ob),.50,.62))
    wd_=ss(a,nz(a,24,3,.6,ob),.3,.7,.0003,.0011)
    def prof(d,g,k):
        gr=a.M('MULTIPLY',a.M('SUBTRACT',1,ss(a,a.M('DIVIDE',d,wd_),.4,1.0)),g);lp=a.M('MULTIPLY',a.M('SUBTRACT',1,ss(a,d,.0008,k)),g);return gr,lp
    g1,l1=prof(d1,rg,.0075);g2,l2_=prof(d2,rf,.0032);gv=a.M('MAXIMUM',g1,a.M('MULTIPLY',g2,.7));lp=a.M('MAXIMUM',l1,a.M('MULTIPLY',l2_,.6))
    c=mixc(a,a.M('MULTIPLY',gv,.85),c,(.016,.012,.009));a.L.new(c,p['Base Color'])
    H=a.M('SUBTRACT',a.M('ADD',a.M('MULTIPLY',hh,.45),a.M('ADD',a.M('MULTIPLY',lp,a.M('SUBTRACT',1,chip)),a.M('MULTIPLY',edge,.75))),a.M('MULTIPLY',gv,1.5))
    if real:
        ds_=a.n('ShaderNodeDisplacement');ds_.inputs['Scale'].default_value=.0019;ds_.inputs['Midlevel'].default_value=0;a.L.new(H,ds_.inputs['Height']);out=next(n for n in a.N if n.type=='OUTPUT_MATERIAL');a.L.new(ds_.outputs[0],out.inputs['Displacement']);m.displacement_method='BOTH'
    else:a.L.new(bump(a,H,.0022,1),p['Normal'])
    return m
SK=paint('SO_skin',(.62,.33,.20),(1.6,1.1,1),real=True);HAT=paint('SO_black',(.012,.012,.014),(2,1.0,1),.16);REDP=paint('SO_red',(.46,.018,.010),(2.2,1.2,1),.26);WHP=paint('SO_white',(.66,.62,.54),(1.2,.6,1),.4);GLD=paint('SO_gold',(.62,.36,.07),(3,.4,1),.3,-.01)
HZ0=1.44
def face(x,y,z):
    if y>0:
        w=max(0,y/.165)**.7
        for sx in(-1,1):
            dx,dz=(x-sx*.060)/.040,(z-.205)/.034;y-=.016*w*math.exp(-(dx*dx+dz*dz)*.9)
            dx,dz=(x-sx*.060)/.055,(z-.250)/.016;y+=.010*w*math.exp(-(dx*dx+dz*dz))
            dx,dz=(x-sx*.075)/.042,(z-.135)/.038;y+=.007*w*math.exp(-(dx*dx+dz*dz))
        dx,dz=x/.017,(z-.165)/.050;y+=.040*math.exp(-(dx*dx+max(0,dz)**2*1.2+min(0,dz)**4*8))
        y-=.0035*w*math.exp(-((x-.106-.012*math.sin(z*40))/.0013)**2)
    return (x,y,z)
lathe('SO_head',curve([(.02,0),(.150,.004),(.163,.05),(.165,.15),(.165,.26),(.163,.335),(.02,.34)],560),SK,1050,SO,(1,1),face).location=(0,0,HZ0)
EX,EY,EZ=-.060,.147,HZ0+.205
EYEW=fx.mat('SO_eyewhite',(.70,.66,.56),.10);_a=NT(EYEW);_a.L.new(mixc(_a,ss(_a,nz(_a,330,6,.8),.56,.66),mixc(_a,ss(_a,nz(_a,75,6,.75),.38,.70),(.56,.49,.35),(.27,.19,.10)),(.10,.065,.035)),fx.bsdf(EYEW).inputs['Base Color'])
_v=_a.n('ShaderNodeTexVoronoi',feature='DISTANCE_TO_EDGE');_v.inputs['Scale'].default_value=210;_a.L.new(_a.n('ShaderNodeTexCoord').outputs['Object'],_v.inputs['Vector']);_k=_a.M('MULTIPLY',ss(_a,_v.outputs[0],.075,.02),ss(_a,nz(_a,60,4,.6),.42,.60))
_o=fx.bsdf(EYEW).inputs['Base Color'].links[0].from_socket;_a.L.new(mixc(_a,_k,_o,(.05,.032,.02)),fx.bsdf(EYEW).inputs['Base Color']);_a.L.new(ss(_a,nz(_a,90,5,.7),.35,.7,.16,.48),fx.bsdf(EYEW).inputs['Roughness']);_a.L.new(bump(_a,_k,-.0004,.7),fx.bsdf(EYEW).inputs['Normal']);fx.bsdf(EYEW).inputs['Coat Weight'].default_value=.35;fx.bsdf(EYEW).inputs['Coat Roughness'].default_value=.10
EYEB=fx.mat('SO_iris',(.05,.20,.36),.08);PUP=fx.mat('SO_pupil',(.003,.003,.004),.03)
for m in(EYEB,PUP):fx.bsdf(m).inputs['Coat Weight'].default_value=1;fx.bsdf(m).inputs['Coat Roughness'].default_value=.02
def dome(name,r,h,m,loc,par=SO):
    o=lathe(name,[(max(1e-5,r*math.cos(t*pi/2/14)),h*math.sin(t*pi/2/14)) for t in range(15)],m,64,par);o.location=loc;return o
RIM=paint('SO_rimm',(.05,.022,.012),(1,.1,1),.4);LID_=paint('SO_lidm',(.52,.25,.15),(1,1,1),.33)
for sx in(-1,1):
    e=D.objects.new('SO_eye',None);fx.link(e);e.parent=SO;e.location=(sx*-EX,EY-.006,EZ);e.rotation_euler=(-pi/2,0,math.radians(-sx*16))
    dome('SO_ball',.0245,.0125,EYEW,(0,0,0),e);dome('SO_iris',.0128,.0030,EYEB,(0,0,.0100),e);dome('SO_pup',.0068,.0028,PUP,(0,0,.0116),e);dome('SO_glass',.0136,.0062,CLR,(0,0,.0095),e)
    rim=lathe('SO_rim',curve([(.0225,.0005),(.0252,.0036),(.0272,.0008)],14),RIM,64,e)
    ld=lathe('SO_lid',[(max(1e-5,.0262*math.cos(t*pi/2/20)),.0160*math.sin(t*pi/2/20)) for t in range(21)],LID_,96,e,(.3,.12))
    bm=bmesh.new();bm.from_mesh(ld.data);bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,-.0050,0),plane_no=(.10*sx,1,0),clear_outer=True);bm.to_mesh(ld.data);bm.free();sd_=ld.modifiers.new('t','SOLIDIFY');sd_.thickness=.0016;sd_.offset=-1
    q=wire('SO_lash',[(x_,-.0050-.10*sx*x_+.0002,.0160*math.sqrt(max(0,1-(x_*x_+.0050**2)/.0262**2))+.0006) for x_ in [-.0250+.0025*k for k in range(21)]],.0010,HAT);q.parent=e
    for k in range(5):
        q=wire('SO_brow',[(sx*(.030+.012*k)+.010*t*sx,.166-.05*((.030+.012*k+.01*t)/.10)**2+.004,EZ+.044+.012*math.sin((k+t)/5*pi)+.009*t) for t in(0,.33,.66,1)],.0036,HAT);q.parent=SO
lathe('SO_brim',curve([(.150,.318),(.214,.304),(.222,.309),(.221,.316),(.168,.330),(.166,.36)],50),HAT,200,SO,(1,.3)).location=(0,0,HZ0)
lathe('SO_hat',curve([(.166,.34),(.172,.60),(.178,.80),(.02,.82)],60),HAT,200,SO,(1,1)).location=(0,0,HZ0)
lathe('SO_band',curve([(.168,.334),(.1745,.338),(.1745,.366),(.168,.370)],16),GLD,200,SO,(1,.1)).location=(0,0,HZ0)
lathe('SO_body',curve([(.20,-1.25),(.22,-.8),(.235,-.35),(.225,-.08),(.17,-.012),(.10,.0)],90),REDP,160,SO,(1,1)).location=(0,0,HZ0)
for sx in(-1,1):
    lathe('SO_arm',curve([(.02,-.72),(.066,-.70),(.072,-.4),(.078,-.12),(.055,-.045),(.01,-.035)],60),REDP,80,SO,(.4,1)).location=(sx*.275,0,HZ0)
    lathe('SO_ep',curve([(.002,-.018),(.085,-.022),(.094,-.034),(.090,-.046)],24),GLD,80,SO,(1,.2)).location=(sx*.270,0,HZ0)
    for k in range(40):
        t=2*pi*k/40;q=wire('SO_fr',[(sx*.270+.088*math.cos(t),.088*math.sin(t),HZ0-.044),(sx*.270+.092*math.cos(t+.03),.092*math.sin(t+.03),HZ0-.098+R.uniform(-.004,.004))],.0052,GLD);q.parent=SO
def strands(name,lines,r,m,par):
    c=D.curves.new(name,'CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=0
    for L_ in lines:
        q=c.splines.new('POLY');q.points.add(len(L_)-1)
        for k,(a_,p) in enumerate(zip(q.points,L_)):a_.co=(*p,1);a_.radius=1.0-.75*(k/(len(L_)-1))**2
    c.materials.append(m);o=fx.link(D.objects.new(name,c));o.parent=par;return o
WOOL=fx.mat('SO_wool',(.74,.70,.62),.85);_b=fx.bsdf(WOOL).inputs;_b['Sheen Weight'].default_value=.6;_b['Subsurface Weight'].default_value=.25;_b['Subsurface Radius'].default_value=(.004,.003,.002);_a=NT(WOOL);_a.L.new(mixc(_a,ss(_a,nz(_a,30,5,.7),.45,.72),(.78,.74,.66),(.40,.33,.24)),_b['Base Color'])
INK=fx.mat('SO_mouth',(.006,.004,.004),.6);TEE=paint('SO_teeth',(.70,.65,.53),(.35,.12,1),.30);JAW=paint('SO_jaw',(.60,.31,.19),(.35,.35,1),.33)
box('SO_mouthhole',(.150,.030,.070),(0,.151,HZ0+.062),INK,.004,SO)
for k in range(6):
    x=(k-2.5)*.0215;yy_=.1665-abs(x)**2*2.6
    for z_,h_ in((HZ0+.079,.024),(HZ0+.0475,.024)):
        q=box('SO_tooth',(.0203,.012,h_),(x,yy_,z_+R.uniform(-.0008,.0008)),TEE,.0022,SO);q.rotation_euler=(R.uniform(-.03,.03),R.uniform(-.03,.03),-x*5.2);uv=q.data.uv_layers.new()
        for l_ in q.data.loops:c_=q.data.vertices[l_.vertex_index].co;uv.data[l_.index].uv=(c_.x*12+k*.37+z_*9,c_.z*12+k*.21)
q=box('SO_jawblock',(.140,.034,.052),(0,.151,HZ0+.010),JAW,.004,SO);uv=q.data.uv_layers.new()
for l_ in q.data.loops:c_=q.data.vertices[l_.vertex_index].co;uv.data[l_.index].uv=(c_.x*3,c_.z*3)

CARVE=paint('SO_carve',(.70,.63,.50),(1.3,.55,1),.36,.012,real=True,ck=.07)
def slab(name,fn,nu,nv):
    v=[fn(i/nu,j/nv) for j in range(nv+1) for i in range(nu+1)];o=mesh(name,[CARVE]);o.data.from_pydata(v,[],[(j*(nu+1)+i,j*(nu+1)+i+1,(j+1)*(nu+1)+i+1,(j+1)*(nu+1)+i) for j in range(nv) for i in range(nu)])
    uv=o.data.uv_layers.new();uv.data.foreach_set('uv',[c for l in o.data.loops for c in((l.vertex_index%(nu+1))/nu*.30,(l.vertex_index//(nu+1))/nv*.42)]);o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons));o.data.update();o.parent=SO;return o
def groove(t):return .0034*(abs(math.sin(t))**.55-.62)
def mus(sx):
    def f(u,v):
        q=2*v-1;x=.001+.128*u;w=.0245*max(.02,math.sin(pi*min(1,(u*.90+.10))))**.72*(1-.35*u);zc=HZ0+.113-.030*math.sin(u*2.5)+.052*u*u;b=math.sqrt(max(0,1-q*q))
        return (sx*x,math.sqrt(max(0,.168**2-x*x))-.004+.024*b+groove(q*8.5+u*5+1.4*MN.noise((u*4,q*1.5,sx*3)))*b,zc+w*q)
    return f
for sx in(-1,1):slab('SO_mus',mus(sx),260,110)
def brd(u,v):
    q=2*u-1;t=v;w=.076*(1-.62*t**2.2);x=q*w+.004*math.sin(t*9)*t;z_=.030-.165*t;b=math.sqrt(max(0,1-q**4));yb=.160+.064*max(0,min(1,(-z_+.012)/.085))**1.4
    return (x,yb+(.024*(1-t**6)+.002)*b+groove(q*13+1.6*math.sin(t*7)+2.2*MN.noise((q*2,t*4,9)))*b,HZ0+z_-.010*(1-abs(q))*t)
slab('SO_beard',brd,300,260)
lathe('SO_collar',curve([(.150,-.030),(.176,-.026),(.180,-.012),(.176,.002),(.150,.006)],24),GLD,200,SO,(1,.12)).location=(0,0,HZ0)
for k,zz_ in enumerate((-.135,-.205,-.275,-.345)):
    rr_=.226+.001*k;q=wire('SO_braid',[(rr_*math.sin(t),rr_*math.cos(t)+.004,HZ0+zz_-.010*math.cos(t*3)) for t in [-.85+1.7*i_/40 for i_ in range(41)]],.0062,GLD);q.parent=SO
    for sx in(-1,1):o=dome('SO_btn',.0125,.0090,BRASS,(rr_*math.sin(sx*.80),rr_*math.cos(.80),HZ0+zz_-.006),SO);o.rotation_euler=(-pi/2,0,-sx*.80)
lathe('SO_foot',curve([(.02,.15),(.33,.15),(.33,.19),(.02,.192)],20),HAT,80,SO,(1,.2))
rs=random.Random(8);br=[]
for k in range(1500):t=rs.uniform(0,2*pi);r=rs.uniform(.176,.219);br.append(tuple(SO.matrix_basis@V((r*math.cos(t),r*math.sin(t),HZ0+.330-.055*(r-.176)/.043*.35+rs.uniform(-.003,.004)))))
grains('SO_rime',br,.001,.0042,seed=4)
for k in range(14):t=rs.uniform(0,2*pi);r=.197;o=lump('SO_snow',(r*math.cos(t),r*math.sin(t),HZ0+.321),(.021,.030,.010),k+50,parent=SO);o.rotation_euler.z=t

MAC=D.objects.new('MAC',None);fx.link(MAC)
ALU=fx.mat('MAC_alu',(.30,.31,.33),.32,.9);KEY=fx.mat('MAC_key',(.012,.012,.014),.55);GLS=fx.mat('MAC_bezel',(.004,.004,.005),.08)
W,H=.3557,.2481
box('MAC_base',(W,H,.0115),(0,0,.0075),ALU,.005)
box('MAC_well',(.285,.108,.0006),(0,.045,.0134),KEY,.0002,seg=1)
v=[];f=[]
for r_ in range(6):
    for c_ in range(14):
        x=-.1325+c_*.0204;y=.092-r_*.0187;w,h=.0168,(.0085 if r_==0 else .0155)
        if r_==5 and 4<=c_<=8:
            if c_!=6:continue
            w=.0168+4*.0204
        b=len(v);v+=[(x-w/2,y-h/2,.0149),(x+w/2,y-h/2,.0149),(x+w/2,y+h/2,.0149),(x-w/2,y+h/2,.0149)];f.append((b,b+1,b+2,b+3))
k=mesh('MAC_keys',[fx.mat('MAC_keytop',(.03,.03,.034),.5,emit=(.7,.85,1),strength=.05)]);k.data.from_pydata(v,[],f);k.parent=MAC
box('MAC_pad',(.16,.098,.0005),(0,-.066,.0133),fx.mat('MAC_padm',(.27,.28,.3),.25,.8),.0002,seg=1)
LID=D.objects.new('MAC_LID',None);fx.link(LID);LID.parent=MAC;LID.location=(0,H/2-.002,.0135);LID.rotation_euler=(math.radians(108-90),0,0)
LID.rotation_euler=(-math.radians(18),0,0)
box('MAC_lid',(W,.0042,H-.002),(0,.0022,H/2),ALU,.002,LID);box('MAC_glass',(W-.006,.0008,H-.008),(0,-.0003,H/2),GLS,.0002,LID,1)
iw,ih=768,480;px=[0.]*(iw*ih*4)
def shade(x,y):
    a=.5+.5*math.sin(3.1*x+2.2*math.sin(2.4*y+.6)+.4);b=.5+.5*math.sin(5.2*y-2.7*x+1.7*math.sin(3*x));e=max(0,1-abs(y-.42-.17*math.sin(4*x+.8))*5.5)
    return (.05+.62*a*b+.55*e,.06+.20*b+.24*e,.34+.42*(1-a)+.12*e)
for j in range(ih):
    for i in range(iw):
        x,y=i/iw,j/ih;c=shade(x,y)
        if y>.965:c=tuple(.35*q for q in c)
        wx,wy=(x-.13)/.50,(y-.2)/.62
        if False:
            c=(.86,.88,.9) if wy<.925 else (.62,.65,.7)
            if wy>.925 and any((x-.147-.018*q)**2*2.56+(y-.797)**2<.00004 for q in range(3)):q=int(round((x-.147)/.018));c=((.9,.2,.15),(.95,.65,.1),(.15,.7,.2))[max(0,min(2,q))]
            if wy<.86 and .08<wx<(.9 if int(wy*17)%4 else .52) and (wy*17)%1<.36:c=(.30,.33,.38)
        if .25<x<.75 and .025<y<.105:
            c=tuple(.45*q+.35 for q in c);s=(x-.262)/.0406
            if s%1<.8 and .038<y<.092 and 0<s<11.9:c=[(.1,.45,.95),(.95,.95,.97),(.2,.75,.3),(.95,.35,.2),(.55,.3,.9),(.98,.75,.15)][int(s)%6]
        q=(j*iw+i)*4;px[q:q+4]=(*c,1)
im=D.images.new('MAC_screen',iw,ih,float_buffer=True,is_data=True);im.pixels.foreach_set([p**2.2 if (i%4)!=3 else 1. for i,p in enumerate(px)]);im.update();im.pack()
sm=D.materials.new('MAC_screen');sm.use_nodes=True;a=NT(sm);a.N.clear();e=a.n('ShaderNodeEmission');t=a.n('ShaderNodeTexImage');t.image=im;a.L.new(t.outputs[0],e.inputs[0]);e.inputs[1].default_value=3.2;a.L.new(e.outputs[0],a.n('ShaderNodeOutputMaterial').inputs[0])
sw,sh=W-.016,H-.024;sc=mesh('MAC_scr',[sm]);sc.data.from_pydata([(-sw/2,-.0009,.013),(sw/2,-.0009,.013),(sw/2,-.0009,.013+sh),(-sw/2,-.0009,.013+sh)],[],[(0,1,2,3)])
uv=sc.data.uv_layers.new();[setattr(uv.data[i],'uv',p) for i,p in enumerate(((0,0),(1,0),(1,1),(0,1)))];sc.parent=LID
def drop(name,x,y,z0=1.2):
    """render script"""
    o=D.objects[name];mi=o.matrix_world.inverted();p=mi@V((x,y,z0));d=(mi.to_3x3()@V((0,0,-1))).normalized();h,q,_,_=o.ray_cast(p,d);return (o.matrix_world@q).z if h else None
MX,MY=-.25,CARY+.49
z=[drop('A_Seats_GEN4DR_INTERIOR_0',MX+a,MY+b) for a in(-.1,0,.1) for b in(-.08,0,.06)];z=[q for q in z if q];SEAT=(max(z) if z else .52)+.19

VEL=D.materials.new('X_velour');VEL.use_nodes=True;a=NT(VEL);p=fx.bsdf(VEL).inputs;g=a.n('ShaderNodeHueSaturation');g.inputs['Saturation'].default_value=.62;g.inputs['Value'].default_value=.42;a.L.new(tex(a,'P1_velour_velvet_Diffuse',3,box=True),g.inputs['Color'])
a.L.new(mixc(a,ss(a,nz(a,9,6,.7),.45,.75,0,.6),g.outputs[0],(.085,.035,.03)),p['Base Color']);p['Roughness'].default_value=.9;p['Sheen Weight'].default_value=.35;p['Sheen Roughness'].default_value=.35;p['Sheen Tint'].default_value=(1,.55,.5,1)
h=a.n('ShaderNodeSeparateColor');a.L.new(tex(a,'P1_velour_velvet_Displacement',3,box=True),h.inputs[0]);a.L.new(bump(a,a.M('ADD',h.outputs[0],a.M('MULTIPLY',nz(a,500,3,.8),.5)),.0016,.9),p['Normal'])
def pleat(name,fn,nu=220,nv=70):
    v=[fn(i/nu,j/nv) for j in range(nv+1) for i in range(nu+1)];f=[(j*(nu+1)+i,j*(nu+1)+i+1,(j+1)*(nu+1)+i+1,(j+1)*(nu+1)+i) for j in range(nv) for i in range(nu)]
    o=mesh(name,[VEL]);o.data.from_pydata(v,[],f);o.data.polygons.foreach_set('use_smooth',[True]*len(f));o.data.update();return o
def pl(u):x=abs(math.sin(u*pi*14));return .017*(x**.45)
def cush(u,v):
    x=-.60+1.30*u;y=CARY+.18+.62*v;e=min(1,v/.09)**.5;return (x+.004*MN.noise((x*9,y*9,1)),y,SEAT-.022-.060*(1-e)+pl(u)*(.4+.6*e)-.012*math.exp(-((x+.25)**2+(y-MY)**2)/.03)+.006*MN.noise((x*6,y*6,4)))
def back(u,v):
    x=-.60+1.30*u;y=CARY+.76+.20*v;return (x,y-pl(u)*.9-.004*MN.noise((x*7,v*5,3)),SEAT-.03+.50*v+.012*math.sin(u*pi)*v)
pleat('SEAT_c',cush);pleat('SEAT_b',back)
for k in range(1,14):
    u=k/14
MAC.location=(MX,MY,SEAT+.003);MAC.rotation_euler=(math.radians(2.5),math.radians(-1.5),math.radians(-68))

def wpos(a):return a.n('ShaderNodeNewGeometry').outputs['Position']
VW=VEL.copy();VW.name='X_velour_car'
for n_ in VW.node_tree.nodes:
    if n_.type=='MAPPING':VW.node_tree.links.new(VW.node_tree.nodes.new('ShaderNodeNewGeometry').outputs['Position'],n_.inputs[0])
PLA=fx.mat('X_vinyl',(.052,.026,.021),.5);a=NT(PLA);p=fx.bsdf(PLA).inputs;q=wpos(a);vo=a.n('ShaderNodeTexVoronoi');vo.inputs['Scale'].default_value=620;a.L.new(q,vo.inputs['Vector'])
a.L.new(bump(a,a.M('ADD',vo.outputs[0],a.M('MULTIPLY',nz(a,90,5,.7,q),1.2)),.0006,.8),p['Normal']);a.L.new(ss(a,nz(a,13,6,.72,q),.35,.72,.34,.66),p['Roughness']);a.L.new(mixc(a,ss(a,nz(a,21,7,.75,q),.50,.74,0,.6),(.052,.026,.021),(.105,.090,.075)),p['Base Color'])
INR=fx.mat('X_doorframe',(.40,.34,.25),.34);a=NT(INR);p=fx.bsdf(INR).inputs;q=wpos(a);dirt=ss(a,nz(a,17,7,.75,q),.46,.70,.10,.85);rust=ss(a,nz(a,44,7,.8,q),.66,.72)
a.L.new(mixc(a,rust,mixc(a,dirt,(.40,.34,.25),(.060,.046,.034)),(.11,.035,.012)),p['Base Color']);a.L.new(a.M('MAXIMUM',ss(a,nz(a,35,5,.7,q),.3,.7,.24,.55),a.M('MULTIPLY',rust,.9)),p['Roughness']);a.L.new(bump(a,a.M('ADD',a.M('MULTIPLY',rust,.8),a.M('MULTIPLY',nz(a,700,3,.6,q),.25)),.0009,.7),p['Normal'])
for o in D.objects['ROOT_A'].children_recursive:
    if o.type!='MESH':continue
    m_=VW if 'Seats' in o.name else PLA if 'GEN4DR' in o.name else INR if ('Door_inner' in o.name or 'Door_RR_Inner' in o.name or 'Door_RL_Inner' in o.name) else None
    if m_:
        for sl in o.material_slots:sl.link='OBJECT';sl.material=m_

FROST=D.materials.new('X_frost');FROST.use_nodes=True;a=NT(FROST);a.N.clear();ps=a.n('ShaderNodeNewGeometry').outputs['Position'];z=a.xyz()[2]
gl=a.n('ShaderNodeBsdfPrincipled');gl.inputs['Transmission Weight'].default_value=1;gl.inputs['IOR'].default_value=1.02;gl.inputs['Roughness'].default_value=.0;tr=a.n('ShaderNodeBsdfTransparent');tr.inputs[0].default_value=(.80,.86,.84,1);gs=a.n('ShaderNodeBsdfAnisotropic');gs.inputs['Roughness'].default_value=.05;fr=a.n('ShaderNodeFresnel');fr.inputs[0].default_value=1.45;m0=a.n('ShaderNodeMixShader');a.L.new(fr.outputs[0],m0.inputs[0]);a.L.new(tr.outputs[0],m0.inputs[1]);a.L.new(gs.outputs[0],m0.inputs[2])
wp=a.n('ShaderNodeVectorMath',operation='MULTIPLY_ADD');nn=a.n('ShaderNodeTexNoise');nn.inputs['Scale'].default_value=9;nn.inputs['Detail'].default_value=5;a.L.new(ps,nn.inputs['Vector']);a.L.new(nn.outputs[1],wp.inputs[0]);wp.inputs[1].default_value=(.16,.16,.16);a.L.new(ps,wp.inputs[2])
st1=a.n('ShaderNodeMapping');st1.inputs['Rotation'].default_value=(.6,0,0);st1.inputs['Scale'].default_value=(60,420,46);a.L.new(wp.outputs[0],st1.inputs[0]);st2=a.n('ShaderNodeMapping');st2.inputs['Rotation'].default_value=(-.75,0,0);st2.inputs['Scale'].default_value=(60,460,40);a.L.new(wp.outputs[0],st2.inputs[0])
fe=a.M('MAXIMUM',ss(a,nz(a,1,7,.75,st1.outputs[0]),.47,.62),ss(a,nz(a,1,7,.75,st2.outputs[0]),.49,.64));cv=ss(a,nz(a,5.5,5,.6,ps),.36,.60,.18,1);gr=ss(a,nz(a,330,3,.7,ps),.35,.65,.45,1)
kp=a.n('ShaderNodeValue');kp.name='THICK';kp.outputs[0].default_value=1;fm=a.M('MULTIPLY',a.M('MULTIPLY',a.M('ADD',a.M('MULTIPLY',fe,.75),.30),a.M('MULTIPLY',cv,gr)),kp.outputs[0],clamp=True)
df=a.n('ShaderNodeBsdfDiffuse');df.inputs[0].default_value=(.80,.86,.92,1);tl=a.n('ShaderNodeBsdfTranslucent');tl.inputs[0].default_value=(.80,.86,.92,1);m1=a.n('ShaderNodeMixShader');m1.inputs[0].default_value=.55;a.L.new(df.outputs[0],m1.inputs[1]);a.L.new(tl.outputs[0],m1.inputs[2]);bn=bump(a,fm,.0010,.8);a.L.new(bn,df.inputs['Normal']);a.L.new(bn,tl.inputs['Normal'])
m2=a.n('ShaderNodeMixShader');a.L.new(a.M('MULTIPLY',fm,.93),m2.inputs[0]);a.L.new(m0.outputs[0],m2.inputs[1]);a.L.new(m1.outputs[0],m2.inputs[2]);a.L.new(m2.outputs[0],a.n('ShaderNodeOutputMaterial').inputs[0])
for o in D.objects['ROOT_A'].children_recursive:
    if o.type=='MESH' and any(k in o.name for k in('Glass_door','Windshield','Rear_window','Roof_window')):
        for sl in o.material_slots:sl.material=FROST
g=D.objects['A_Glass_door_RR_UCB_GLASS_CLEAN_0'];mw=g.matrix_world.copy();mw.translation+=V((-.070,0,-.375));g.matrix_world=mw;TH=FROST.copy();TH.name='X_frost_thin';TH.node_tree.nodes['THICK'].outputs[0].default_value=.42;g.material_slots[0].material=TH
g.hide_render=True;g.hide_viewport=True
D.objects['A_Seats_GEN4DR_INTERIOR_0'].hide_render=True;D.objects['A_Seats_GEN4DR_INTERIOR_0'].hide_viewport=True

for m in D.materials:
    if m.name=='Bodycolor':
        a=NT(m);p=fx.bsdf(m).inputs;ps=a.n('ShaderNodeNewGeometry').outputs['Position'];z=a.xyz()[2];old=p['Base Color'].links[0].from_socket if p['Base Color'].is_linked else tuple(p['Base Color'].default_value[:3])
        for k_ in('Roughness','Normal'):
            for l_ in list(p[k_].links):a.L.remove(l_)
        run=a.n('ShaderNodeMapping');run.inputs['Scale'].default_value=(46,46,2.2);a.L.new(ps,run.inputs[0]);rn=nz(a,1,6,.7,run.outputs[0])
        low=a.M('MULTIPLY',ss(a,a.M('ADD',z,a.M('MULTIPLY',nz(a,7,6,.7,ps),.22)),.74,.46),ss(a,nz(a,260,4,.8,ps),.30,.58,.35,1))
        lip=a.M('MULTIPLY',ss(a,z,.80,.935),ss(a,rn,.44,.66));lip=a.M('MULTIPLY',lip,ss(a,z,1.0,.95));f=a.M('MINIMUM',a.M('ADD',a.M('MULTIPLY',low,.85),a.M('MULTIPLY',lip,.38)),1)
        a.L.new(mixc(a,f,old,(.30,.285,.26)),p['Base Color']);a.L.new(a.M('MULTIPLY_ADD',f,.55,.075),p['Roughness']);a.L.new(bump(a,a.M('ADD',nz(a,150,2,.5,ps),a.M('MULTIPLY',f,2)),.00006,.6),p['Normal'])
        p['Coat Weight'].default_value=1;p['Coat Roughness'].default_value=.018
def snowcap(name,x0,x1,y0,y1,thick,step,zmin,zmax,parts,seed=1,edge=.05):
    """render script"""
    nx,ny=int((x1-x0)/step),int((y1-y0)/step);T_=[D.objects[k] for k in parts];M_=[(o,o.matrix_world.copy(),o.matrix_world.inverted()) for o in T_];v=[];ok=[]
    for j in range(ny+1):
        for i in range(nx+1):
            x,y=x0+i*step,y0+j*step;zz=None
            for o,m_,mi in M_:
                h,q,_,_=o.ray_cast(mi@V((x,y,zmax+.3)),(mi.to_3x3()@V((0,0,-1))).normalized())
                if h and zmin<(m_@q).z<zmax and(zz is None or (m_@q).z>zz):zz=(m_@q).z
            d=min(x-x0,x1-x,y-y0,y1-y)/edge;t=thick(x,y) if zz is not None else 0;t*=min(1,max(0,1-(1-min(1,d))**2.6)) if d<1 else 1
            t*=1+.16*MN.fractal((x*9+seed,y*9,3),.8,2.1,4);ok.append(zz is not None and t>.0025);v.append([x,y,zz,t+(.0016*MN.noise((x*70,y*70,seed)) if t>.01 else 0)])
    base=[q[2] for q in v]
    for k,q in enumerate(v):
        z_=q[2]
        if z_ is None:nb=[base[k+a] for a in(1,-1,nx+1,-nx-1,nx,-nx,nx+2,-nx-2) if 0<=k+a<len(base) and base[k+a] is not None and abs((k+a)%(nx+1)-k%(nx+1))<2];z_=min(nb) if nb else 0
        v[k]=(q[0],q[1],z_-.001+q[3])
    f=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)];f=[q for q in f if sum(ok[k] for k in q)>=3]
    o=mesh(name,[XUE]);o.data.from_pydata(v,[],f);bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.delete(bm,geom=[q for q in bm.verts if not q.link_faces],context='VERTS');bm.to_mesh(o.data);bm.free();o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons));print('SNOWCAP',name,len(o.data.vertices),[round(c,3) for c in o.bound_box[0]],[round(c,3) for c in o.bound_box[6]]);return o
snowcap('CAR_snow_roof',-.62,.72,10.02,11.42,lambda x,y:.075,.012,1.25,1.5,['A_Body_Bodycolor_0','A_Roof_window_UCB_GLASS_CLEAN_0'],3,.07)
snowcap('CAR_snow_trunk',-.60,.70,12.03,12.56,lambda x,y:.085+.02*math.sin(y*9),.010,.80,1.1,['A_Trunk_door_Bodycolor_0'],5,.06)
def sillh(x,y):
    c=(y-10.905-.018*MN.noise((y*31,2,2)))/.175;hole=max(0,min(1,(abs(c)-.80)/.30));hole=hole*hole*(3-2*hole);n_=.074+.012*math.sin(y*13)+.008*MN.noise((y*22,x*20,1));return n_*(.10+.90*hole)*(1-.35*max(0,(x+.80)/.06))
snowcap('CAR_snow_sill',-.862,-.742,CARY-.62,CARY+1.10,sillh,.004,.80,1.02,['A_Door_RR_Bodycolor_0','A_Door_RR_Inner_UCB_BOTTOM_0','A_Door_FR_Bodycolor_0','A_Doorcard_RR_GEN4DR_INTERIOR_0'],7,.030)
rs=random.Random(12)
for k in range(9):y=10.905+rs.choice((-1,1))*rs.uniform(.05,.155);r_=rs.uniform(.006,.017);lump('CAR_snowchunk',(-.805+rs.uniform(-.02,.02),y,.925+r_*.5),(r_*1.2,r_*1.5,r_),k+80,mat=XUE,rough=.6)
def kerb(x,y):n_=MN.fractal((x*5,y*3.1,8),.9,2.1,4);return max(0,.052+.075*n_)*(1-abs(x+1.53)/.24*.5)
snowcap('CURB_snow',-1.75,-1.30,5.3,7.55,kerb,.007,-.2,.25,['walk','curb','road'],9,.05)

RFM=[fx.mat('X_refl%d'%i,c,.5,emit=c,strength=46) for i,c in enumerate(COL)]
for j_,(zz_,sg_) in enumerate(((.62,.10),(1.25,.22),(2.1,.25))):
    pts=[(-3.92+.02*math.sin(k*1.9),5.2+.155*k,zz_-sg_*abs(math.sin(k*.155*pi/1.9+j_))) for k in range(35)];o=bulbs('X_reflbulbs',pts,RFM,.019,lambda i:(i*7+j_)%5);o.visible_camera=False;o.visible_diffuse=False
nm=fx.mat('MAC_note',(.9,.92,.95),.5,emit=(.93,.95,1),strength=.62);nt=box('MAC_noteq',(.088,.0004,.026),(sw/2-.052,-.0014,.013+sh-.030),nm,.0001,LID,1)
for k_,(w_,z_) in enumerate(((.040,.005),(.062,-.003))):
    q=box('MAC_notel',(w_,.0003,.0032),(-.036+w_/2,-.0005,z_),fx.mat('MAC_notetx%d'%k_,(.1,.1,.12),.6,emit=(.10,.11,.14),strength=1),.0001,nt,1)
fx.key(nt,'scale',[(1,(0,1,1)),(310,(0,1,1)),(318,(1,1,1)),(372,(1,1,1)),(380,(0,1,1))]);fx.key(sm.node_tree.nodes[e.name].inputs[1],'default_value',[(1,.50),(309,.50),(315,.66),(372,.64),(392,.50)])
bpy.context.view_layer.update();LG=LID.matrix_world
ml=fx.area('MAC_light',LG@V((0,-.02,.13)),LG@V((0,-1,.0)),.30,1.5,(.72,.82,1),.2);ml.visible_camera=ml.visible_glossy=False;fx.key(ml.data,'energy',[(1,8.0),(309,8.0),(315,10.5),(372,10.2),(392,8.0)])
import numpy as np
pw,ph=640,800;ink=np.zeros((ph,pw),np.float32);rs=random.Random(77);yy,xx=np.mgrid[-4:5,-4:5]
def dot(x,y,r_):
    xi,yi=int(x),int(y)
    if 5<xi<pw-6 and 5<yi<ph-6:q=np.clip(r_+.7-np.hypot(xx+xi-x,yy+yi-y),0,1);s_=ink[yi-4:yi+5,xi-4:xi+5];np.maximum(s_,q,out=s_)
def word(x,y,n,h,sl):
    ph_=rs.uniform(0,6);t=0;kd=[rs.choice((.8,.9,1,1.1,2.1,2.2,-1.5)) if rs.random()<.75 else .6 for _ in range(n)];L_=n*h*.95
    while t<n:
        k=int(t);u=t-k;a_=2*pi*u;am=kd[k];X=x+(t+.42*math.sin(a_)*(.7+.3*math.sin(ph_+k)))*h*.95;up=(1-math.cos(a_))/2;Y=y+sl*(X-x)+h*(up*am if am>0 else (up*.9 if u<.5 else up*am))+h*.10*math.sin(ph_+k*1.7);X+=.32*(Y-y);dot(X,Y,1.35+.55*math.sin(a_+1.1)+rs.uniform(-.12,.12));t+=.006
    return x+L_+h*rs.uniform(.9,1.5)
for ln,(x0,y_,mx_) in enumerate(((70,690,420),(64,592,585),(60,508,560),(72,420,590),(66,335,360),(250,190,540))):
    x=x0;sl=rs.uniform(.015,.05)
    while x<mx_:n=rs.randint(2,6);x=word(x,y_+sl*(x-x0),n,rs.uniform(23,28)*(1.25 if ln==5 else 1),sl)
for t in np.linspace(0,1,900):dot(255+300*t,150+22*math.sin(t*5)+18*t,1.5)
pt=np.zeros((ph,pw,4),np.float32);pt[...,3]=1;pt[...,0]=ink;pi_=D.images.new('X_note_ink',pw,ph,float_buffer=True,is_data=True);pi_.pixels.foreach_set(pt.ravel());pi_.update();pi_.pack()
PM=D.materials.new('X_paper');PM.use_nodes=True;a=NT(PM);a.N.clear();uvn=a.n('ShaderNodeTexCoord').outputs['UV'];ti=a.n('ShaderNodeTexImage');ti.image=pi_;a.L.new(uvn,ti.inputs[0]);sx_=a.n('ShaderNodeSeparateXYZ');a.L.new(uvn,sx_.inputs[0])
pc=mixc(a,ss(a,nz(a,24,6,.7),.40,.75,0,.55),(.50,.44,.31),(.33,.255,.15));pc=mixc(a,ss(a,a.M('ABSOLUTE',a.M('SUBTRACT',sx_.outputs[1],.505)),.010,.0,0,.45),pc,(.22,.17,.10));pc=mixc(a,a.M('MULTIPLY',ti.outputs[0],.92),pc,(.012,.018,.085))
df=a.n('ShaderNodeBsdfDiffuse');tl=a.n('ShaderNodeBsdfTranslucent');mm=a.n('ShaderNodeMixShader');mm.inputs[0].default_value=.30;hb=bump(a,a.M('ADD',nz(a,55,6,.7),a.M('MULTIPLY',nz(a,900,3,.7),.12)),.0012,.8)
for q in(df,tl):a.L.new(pc,q.inputs[0]);a.L.new(hb,q.inputs['Normal'])
a.L.new(df.outputs[0],mm.inputs[1]);a.L.new(tl.outputs[0],mm.inputs[2]);a.L.new(mm.outputs[0],a.n('ShaderNodeOutputMaterial').inputs[0])
nw,nh_=.098,.1225;gx,gy=48,60;v=[]
for j in range(gy+1):
    for i in range(gx+1):
        u,w_=i/gx,j/gy;d=max(0,(u*.75+(1-w_)*1.0-.80))/.95;e2=max(0,((1-u)+(1-w_)-1.45))/.55
        up=.034*d**1.7+.012*e2**2+.0016*math.sin(w_*pi)*(1+.8*MN.noise((u*3,w_*3,2)))+.0035*max(0,1-abs(w_-.505)/.16)*(1-w_)
        v.append(((u-.5)*nw-.010*d**2,-.0018-up,(w_-.5)*nh_+.014*d**2))
nt2=mesh('NOTE_paper',[PM]);nt2.data.from_pydata(v,[],[(j*(gx+1)+i,j*(gx+1)+i+1,(j+1)*(gx+1)+i+1,(j+1)*(gx+1)+i) for j in range(gy) for i in range(gx)]);uvl=nt2.data.uv_layers.new();uvl.data.foreach_set('uv',[c for l in nt2.data.loops for c in((l.vertex_index%(gx+1))/gx,(l.vertex_index//(gx+1))/gy)]);nt2.data.polygons.foreach_set('use_smooth',[True]*(gx*gy));nt2.data.update()
nt2.parent=LID;nt2.location=(-.075,0,.128);nt2.rotation_euler=(0,math.radians(-4),0)
tp=fx.mat('X_tape',(.62,.52,.30),.28);fx.bsdf(tp).inputs['Alpha'].default_value=.55;q=box('NOTE_tape',(.052,.0003,.017),(-.071,-.0026,.186),tp,.0001,LID,1);q.rotation_euler=(0,math.radians(7),0)
bpy.context.view_layer.update();fx.spot('KEY_note',(-2.75,12.15,2.15),nt2.matrix_world.translation,16,SOD,9,.6,.03)

CHR=fx.mat('X_chrome',(.62,.60,.56),.20,1);RED=fx.mat('X_lockred',(.6,.015,.01),.4)
for y in(CARY+.80,CARY-.12):
    x=-.665;g=D.objects.new('LOCK',None);fx.link(g);g.location=(x,y,.935);g.rotation_euler=(math.radians(3),math.radians(9),0)
    lathe('LOCK_g',curve([(.0085,-.006),(.0088,.0005),(.0060,.0022),(.0035,.0022)],16),BLK,32,g);lathe('LOCK_rod',curve([(.0024,0),(.0024,.022)],4),CHR,20,g);lathe('LOCK_red',curve([(.0042,.0155),(.0044,.0160),(.0044,.0200),(.0042,.0205)],8),RED,24,g)
    lathe('LOCK_k',curve([(.0043,.0205),(.0045,.024),(.0046,.036),(.0062,.041),(.0066,.0445),(.0050,.0475),(.0001,.0485)],40),CHR,40,g,fn=lambda x,y,z:(x*(1+.05*math.cos(18*math.atan2(y,x))*(z<.036)),y*(1+.05*math.cos(18*math.atan2(y,x))*(z<.036)),z))

gm=D.materials.new('CLUBGLASS');gm.use_nodes=True;a=NT(gm);a.N.clear();lw=a.n('ShaderNodeFresnel');lw.inputs[0].default_value=1.55
gl=a.n('ShaderNodeBsdfAnisotropic');a.L.new(ss(a,nz(a,6,6,.75,dist=1.2),.42,.72,.008,.13),gl.inputs['Roughness']);gl.inputs['Color'].default_value=(.97,.98,1,1);tr=a.n('ShaderNodeBsdfTransparent');mx=a.n('ShaderNodeMixShader')
no=a.n('ShaderNodeTexNoise');no.inputs['Scale'].default_value=1.3;no.inputs['Detail'].default_value=1;bp=a.n('ShaderNodeBump');bp.inputs['Strength'].default_value=.02;bp.inputs['Distance'].default_value=.05;tc=a.n('ShaderNodeTexCoord');a.L.new(tc.outputs['Object'],no.inputs['Vector']);a.L.new(no.outputs[0],bp.inputs['Height']);a.L.new(bp.outputs[0],gl.inputs['Normal'])
a.L.new(a.M('MULTIPLY_ADD',lw.outputs[0],1.6,.10,clamp=True),mx.inputs[0]);a.L.new(tr.outputs[0],mx.inputs[1]);a.L.new(gl.outputs[0],mx.inputs[2]);a.L.new(mx.outputs[0],a.n('ShaderNodeOutputMaterial').inputs[0])
for y0,y1 in((-3.2,-1.59),(-1.5,.12),(.21,1.82),(3.07,4.31)):
    o=mesh('CLUBGLASS',[gm]);o.data.from_pydata([(-5.352,y0,.87),(-5.352,y1,.87),(-5.352,y1,2.92),(-5.352,y0,2.92)],[],[(0,1,2,3)])

DM=D.materials.new('DOORGAP');DM.use_nodes=True;a=NT(DM);a.N.clear();e=a.n('ShaderNodeEmission');e.inputs[0].default_value=(1,.40,.10,1);y=a.xyz()[1]
wy=a.n('ShaderNodeValue');fx.key(wy.outputs[0],'default_value',[(1,1.2),(462,1.2),(496,3.7),(510,4.2)],interp='LINEAR')
d1=a.M('ABSOLUTE',a.M('SUBTRACT',y,wy.outputs[0]));k=a.M('MINIMUM',a.M('MAXIMUM',a.M('DIVIDE',a.M('SUBTRACT',d1,.20),.16),.04),1);zz=a.xyz()[2];k=a.M('MULTIPLY',k,a.M('MULTIPLY',ss(a,zz,2.25,.15,.10,1),ss(a,nz(a,3.1,5,.75),.34,.66,.22,1)));a.L.new(a.M('MULTIPLY',k,4.2),e.inputs[1]);a.L.new(e.outputs[0],a.n('ShaderNodeOutputMaterial').inputs[0])
g=mesh('DOORGAP',[DM]);g.data.from_pydata([(-5.535,1.965,.171),(-5.535,2.94,.171),(-5.535,2.94,.190),(-5.535,1.965,.190),(-5.486,1.956,.19),(-5.486,1.9615,.19),(-5.486,1.9625,2.33),(-5.486,1.956,2.33)],[],[(0,1,2,3),(4,5,6,7)])
DIP=[(1,1),(470,1),(476,.45),(481,.2),(486,.3),(492,.9),(497,1),(511,1)]
sp=fx.area('GAP_spill',(-5.50,2.45,.185),(-4.4,2.45,.10),.95,7,(1,.56,.22),.02);sp.visible_camera=False;fx.key(sp.data,'energy',[(f,7*v) for f,v in DIP])
sp=fx.area('GAP_side',(-5.47,1.985,1.25),(-5.3,1.9,1.25),.02,2.2,(1,.56,.22),2.1);sp.visible_camera=False;fx.key(sp.data,'energy',[(f,2.2*v) for f,v in((1,1),(466,1),(472,.2),(478,.25),(484,.95),(511,1))])
D.objects['club'].data.energy=75
fx.spot('SIGN_key',(-4.80,2.80,3.10),(-5.55,2.35,1.52),62,(1,.74,.45),48,.8,.06)

for o in (D.objects['DOOR_SHUT'],):
    for sl in o.material_slots:
        if sl.material and sl.material.name=='sign.png':
            m=D.materials.new('X_nosign');m.use_nodes=True;m.node_tree.nodes.clear();a=NT(m);a.L.new(a.n('ShaderNodeBsdfTransparent').outputs[0],a.n('ShaderNodeOutputMaterial').inputs[0]);sl.material=m
SGN=D.objects.new('SIGNBOARD',None);fx.link(SGN);SGN.location=(-5.531,2.45,1.575);SGN.rotation_euler=(math.radians(.7),0,pi/2)
def signpaint(name,col,text=False):
    m=D.materials.new(name);m.use_nodes=True;a=NT(m);b=fx.bsdf(m);p=b.inputs
    tc=a.n('ShaderNodeVectorTransform',vector_type='POINT',convert_from='WORLD',convert_to='OBJECT');geo=a.n('ShaderNodeNewGeometry').outputs['Position'];sub=a.n('ShaderNodeVectorMath',operation='SUBTRACT');a.L.new(geo,sub.inputs[0]);sub.inputs[1].default_value=SGN.location[:]
    q=sub.outputs[0];sp=a.n('ShaderNodeSeparateXYZ');a.L.new(q,sp.inputs[0]);yy,zz=sp.outputs[1],sp.outputs[2]
    st=a.n('ShaderNodeMapping');st.inputs['Scale'].default_value=(1,.32,1.5);a.L.new(q,st.inputs[0]);v=st.outputs[0]
    n1=nz(a,9,8,.72,v,.5);n2=nz(a,60,6,.7,v,.3)
    ed=a.M('MAXIMUM',ss(a,a.M('ABSOLUTE',yy),.36,.47,0,.13),ss(a,a.M('ABSOLUTE',zz),.17,.26,0,.13));ed=a.M('ADD',ed,ss(a,zz,-.05,-.26,0,.05))
    f=a.M('ADD',a.M('ADD',a.M('MULTIPLY',n1,.78),a.M('MULTIPLY',n2,.22)),ed);th=.655 if not text else .68
    chip=ss(a,f,th,th+.012);lip=a.M('MULTIPLY',ss(a,f,th-.035,th),a.M('SUBTRACT',1,chip))
    gm_=a.n('ShaderNodeMapping');gm_.inputs['Scale'].default_value=(1,3,60);a.L.new(q,gm_.inputs[0]);gr=nz(a,3,8,.7,gm_.outputs[0],.8)
    wood=mixc(a,ss(a,gr,.3,.7),(.045,.028,.017),(.19,.125,.075));tone=ss(a,nz(a,5,6,.7,q),.25,.8,.6,1.15);sc=a.n('ShaderNodeVectorMath',operation='SCALE');sc.inputs[0].default_value=col;a.L.new(tone,sc.inputs[3])
    c=mixc(a,a.M('MULTIPLY',lip,.45),sc.outputs[0],tuple(x*.6+.10 for x in col));c=mixc(a,ss(a,nz(a,24,7,.75,q),.52,.78,0,.5),c,(.03,.024,.016))
    if not text:c=mixc(a,chip,c,wood)
    xx_=sp.outputs[0];wb=a.M('MULTIPLY',a.M('SUBTRACT',nz(a,9,4,.6,q),.5),.030);rm=None;sk=a.n('ShaderNodeMapping');sk.inputs['Scale'].default_value=(150,1,5);a.L.new(q,sk.inputs[0]);sn=ss(a,nz(a,1,5,.65,sk.outputs[0]),.36,.62,.15,1)
    for hx in(-.412,.412):
        for hz_,ln_ in((.205,.20),(-.205,.075)):
            dn=a.M('SUBTRACT',hz_,zz);ax=a.M('ABSOLUTE',a.M('ADD',a.M('SUBTRACT',xx_,hx),wb));wd=a.M('MULTIPLY_ADD',a.M('MAXIMUM',dn,0),.05,.0065);w1=ss(a,a.M('DIVIDE',ax,wd),1.25,.35);fl=a.M('MULTIPLY',ss(a,dn,-.007,.002),ss(a,dn,ln_,ln_*.15));t_=a.M('MULTIPLY',a.M('MULTIPLY',w1,fl),sn);rm=t_ if rm is None else a.M('MAXIMUM',rm,t_)
    rm=a.M('MAXIMUM',rm,a.M('MULTIPLY',a.M('MULTIPLY',ss(a,a.M('ADD',zz,a.M('MULTIPLY',nz(a,14,5,.7,q),.09)),-.165,-.225),sn),.75));c=mixc(a,a.M('MULTIPLY',rm,.85),c,(.155,.048,.012))
    a.L.new(c,p['Base Color']);a.L.new(a.M('ADD',a.M('MULTIPLY',chip,.4),ss(a,nz(a,30,5,.7,q),.3,.7,.26,.55)),p['Roughness'])
    hh=a.M('ADD',a.M('MULTIPLY',a.M('SUBTRACT',lip,chip),1.0),a.M('MULTIPLY',gr,.25));a.L.new(bump(a,hh,.0018,1),p['Normal'])
    if text:
        mx=a.n('ShaderNodeMixShader');out=next(n for n in a.N if n.type=='OUTPUT_MATERIAL');a.L.new(chip,mx.inputs[0]);a.L.new(b.outputs[0],mx.inputs[1]);a.L.new(a.n('ShaderNodeBsdfTransparent').outputs[0],mx.inputs[2]);a.L.new(mx.outputs[0],out.inputs[0])
    return m
GRB=signpaint('X_signgreen',(.010,.050,.026));GLT=signpaint('X_signgold',(.74,.52,.20),True)
box('SGN_board',(.95,.018,.53),(0,0,0),GRB,.0025,SGN);FL=T.font('NotoSerifSC-Bold.otf')
def st_(body,size,z,w=None,sp=1.0):
    c=D.curves.new('SGN_t','FONT');c.body=body;c.font=FL;c.size=size;c.space_character=sp;c.align_x='CENTER';c.align_y='CENTER';c.extrude=.00035;c.materials.append(GLT)
    o=fx.link(D.objects.new('SGN_t',c));o.parent=SGN;o.location=(0,-.0094,z);o.rotation_euler=(pi/2,0,0);bpy.context.view_layer.update()
    if w:o.scale.x=w/o.dimensions.x
    return o
st_('SAN FORTUNATO',.150,.148,.82,1.02);st_('MUTUAL AID SOCIETY',.100,.022,.80,1.02);st_('SOCIETÀ DI MUTUO SOCCORSO',.056,-.082,.66,1.04);st_('EST. 1926  ·  MEMBERS ONLY',.056,-.172,.64,1.06)
for s_ in(-1,1):
    box('SGN_rule',(.88,.0010,.004),(0,-.0094,s_*.233),GLT,.0002,SGN,1);box('SGN_rule',(.004,.0010,.466),(s_*.438,-.0094,0),GLT,.0002,SGN,1)
    for z_ in(-.205,.205):
        q=bulbs('SGN_screw',[(s_*.412,-.010,z_)],[BRASS],.0052);q.parent=SGN

for o in D.objects:
    if o.type=='LIGHT' and o.name.startswith('sl') and o.data.type=='SPOT':o.data.color=(1,.52,.20);o.data.energy=2800 if o.name=='sl0' else 3800
for k,(c_,y_) in enumerate((((1,.05,.02),3.35),((1,.45,.06),2.85),((.05,1,.12),2.25),((.08,.2,1),1.70))):
    q=fx.spot('SGN_sweep%d'%k,(-5.02,y_,2.42),(-5.53,y_-.30,1.52),0,c_,64,.9,.02);b_=(11,8,7,17)[k]
    fx.key(q.data,'energy',[(1,0)]+[(f,b_*(.10+.90*max(0,math.cos((f-452-k*13)/52*2*pi))**2.2)) for f in range(424,514,4)])
look.lowkey(key=['SGN_','sl','HB_','GAP','MAC','SIGN','club','KEY'],fill=.18)
fx.spot('KEY_bulb',(-1.55,14.7,3.0),(HX,HY,HZ),150,SOD,16,.6,.05)
fx.spot('KEY_bulb2',(-3.6,15.2,2.1),(HX,HY,HZ),14,(.45,.62,1),16,.6,.12)
fx.spot('KEY_soldier',(-3.0,12.6,3.1),(-2.02,14.5,1.6),170,SOD,20,.6,.06)
fx.spot('KEY_soldier2',(-2.9,17.2,1.15),(-2.02,14.5,1.6),16,(1,.12,.05),14,.6,.10)
fx.spot('KEY_car',(1.9,8.3,4.2),(-.6,CARY+.5,1.0),260,SOD,34,.6,.08)

P=[(-30,(-2.462,16.60,1.500)),(1,(-2.465,16.52,1.500)),(60,(-2.480,16.36,1.502)),(98,(-2.53,15.95,1.53)),(128,(-2.63,15.42,1.60)),(154,(-2.68,15.08,1.615)),(178,(-2.70,14.72,1.565)),(196,(-2.36,13.45,1.33)),(212,(-1.86,12.42,1.13)),(240,(-1.90,11.78,1.20)),(285,(-2.08,11.34,1.325)),(345,(-2.03,11.06,1.315)),(378,(-2.00,10.72,1.28)),(393,(-1.26,9.75,.93)),(410,(-1.27,8.05,.42)),(436,(-2.22,5.90,.74)),(458,(-2.62,4.30,1.36)),(478,(-2.76,3.42,1.53)),(494,(-2.71,2.98,1.53)),(510,(-2.64,2.72,1.53)),(545,(-2.55,2.40,1.525))]
L=[(-30,(-2.428,16.04,1.497)),(1,(-2.428,16.04,1.497)),(60,(-2.428,15.82,1.500)),(98,(-2.34,15.00,1.56)),(124,(-2.200,14.50,1.63)),(142,(-2.175,14.44,1.628)),(162,(-2.150,14.44,1.525)),(178,(-2.110,14.40,1.450)),(196,(-1.20,12.10,1.12)),(212,(-.86,11.05,.965)),(240,(-.62,10.93,.95)),(285,(-.27,10.87,.945)),(345,(-.22,10.86,.93)),(378,(-.22,10.70,.93)),(410,(-.86,4.60,.27)),(436,(-4.10,3.10,1.05)),(458,(-5.36,2.60,1.49)),(478,(-5.45,2.36,1.50)),(494,(-5.45,2.32,1.50)),(510,(-5.45,2.31,1.505)),(545,(-5.45,2.31,1.51))]
LENS=[(1,75),(90,75),(140,80),(172,70),(200,68),(245,70),(285,68),(345,72),(388,58),(410,42),(436,46),(465,56),(510,66),(545,68)]
CAM=fx.camera(N,P,L,LENS,None,shake=.55,seed=11,roll=[(1,0),(90,.01),(180,-.02),(300,0),(400,-.03),(470,0),(540,0)])
EYE=SO.matrix_basis@V((-EX,EY+.012,EZ)) if False else SO.matrix_basis@V((EX,EY+.012,EZ))
BRD=SO.matrix_basis@V((-.03,.185,HZ0+.03));bpy.context.view_layer.update();SCR=LID.matrix_world@V((0,0,.12))
F_=[(1,(HX,HY-.002,1.512)),(66,(HX,HY,1.512)),(112,EYE),(142,EYE),(162,BRD),(184,BRD),(208,(-.84,10.98,.93)),(262,(-.80,10.95,.95)),(292,SCR),(380,SCR),(402,(-1.32,7.05,.03)),(416,(-1.40,6.50,.05)),(446,(-5.5,2.45,1.55)),(511,(-5.5,2.45,1.55))]
look.camera(CAM,focus=[(f,V(p)) for f,p in F_],frames=(1,N),fstop=4,depth=.16)
for lay in CAM.data.animation_data.action.layers:
    for st__ in lay.strips:
        for bg in st__.channelbags:
            for fc in [q for q in bg.fcurves if q.data_path=='dof.aperture_fstop']:bg.fcurves.remove(fc)
fx.key(CAM.data.dof,'aperture_fstop',[(1,5.6),(95,5.6),(130,5.6),(170,5.0),(208,5.6),(285,7.1),(380,7.1),(404,2.2),(420,2.2),(450,2.8),(486,4.0),(511,4.5)])
fx.snow((-1,7,2.6),(9,26,5.2),15000,.55,(.22,.10),.0026,seed=5,avoid=[(-20,-5.1,-40,40,9),(-.9,1.0,CARY-2.4,CARY+2.4,1.42)],glow=.02)
ds.wet_road(wet=.75,dry_rect=False,tint=(.6,.8))
for m in D.materials:
    if m.node_tree and m.name.split('.')[0] in('roomwarm','roomwarm2','tv','fridge','tubew','inlamp','cleaners'):
        for n_ in m.node_tree.nodes:
            if n_.type=='BSDF_PRINCIPLED' and not n_.inputs['Emission Strength'].is_linked:n_.inputs['Emission Strength'].default_value*=.45
look.wear(.6,skip=('X_','SO_','MAC','CLUBGLASS','DOORGAP','BOKEH','Bodycolor','SNOW'))
T.narr('这条街上，50多年没丢过一辆车。',288,384)
T.finish(CAM)
