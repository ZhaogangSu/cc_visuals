"""render script"""
import bpy,math,random,os,sys,json
from mathutils import Vector,Matrix,Euler,noise
ROOT=os.path.abspath(__file__).split('/cluster/')[0];sys.path.insert(0,ROOT+'/cluster/lib')
import text3d as T
sys.path.insert(0,ROOT+'/cluster/parts')
import road
from road import fresh_snow,step
S=bpy.context.scene;D=bpy.data;V=Vector;rad=math.radians
def col(n='TAKE'):
    c=D.collections.get(n)
    if not c:c=D.collections.new(n);S.collection.children.link(c)
    return c
def begin(frames,exposure=1.0):
    S.frame_start=1;S.frame_end=frames;S.render.fps=30;S.view_settings.view_transform='AgX';S.view_settings.look='None';S.view_settings.exposure=exposure
def hide(*names,cols=(),on=True):
    for o in D.objects:
        if any(o.name.startswith(n) for n in names):o.hide_render=on
    for c in cols:
        if c in D.collections:D.collections[c].hide_render=on
def hide_tree(root,on=True):
    r=D.objects[root] if isinstance(root,str) else root
    for o in [r,*r.children_recursive]:o.hide_render=on

def fcs(o):return T._fc(o)
def ease(o,kind='BEZIER'):
    for fc in fcs(o):
        for k in fc.keyframe_points:k.interpolation=kind
def _ip(keys,f):
    """render script"""
    K=keys
    if f<=K[0][0]:return K[0][1]
    if f>=K[-1][0]:return K[-1][1]
    i=next(i for i in range(len(K)-1) if K[i][0]<=f<=K[i+1][0])
    tup=isinstance(K[0][1],(tuple,list,Vector));g=lambda j:tuple(K[j][1]) if tup else (K[j][1],)
    x0,x1=K[i][0],K[i+1][0];h=x1-x0;t=(f-x0)/h;out=[]
    for a in range(len(g(i))):
        d=lambda j:(g(j+1)[a]-g(j)[a])/(K[j+1][0]-K[j][0])
        def m(j):
            if j==0 or j==len(K)-1:return 0.
            p,q=d(j-1),d(j);return 0. if p*q<=0 else 2*p*q/(p+q)
        a0,a1=g(i)[a],g(i+1)[a];t2=t*t;t3=t2*t
        out.append((2*t3-3*t2+1)*a0+(t3-2*t2+t)*h*m(i)+(3*t2-2*t3)*a1+(t3-t2)*h*m(i+1))
    return tuple(out) if tup else out[0]
def hand(f,seed=0,amp=1.):
    """render script"""
    n=lambda k,s:noise.noise(V((f/30*s+k*17.3+seed*5.1,k*3.7,seed*.9)))
    return V((n(1,.55)*.010+n(2,2.3)*.0025,n(3,.5)*.010+n(4,2.1)*.0025,n(5,.4)*.006))*amp,V((n(6,.6)*.02,n(7,.6)*.02,n(8,.8)*.015))*amp
def cam(pos,look,lens=30,shake=1.,roll=0.,focus=None,fstop=2.8,seed=0,parent=None,name='CAM'):
    """render script"""
    d=D.cameras.new(name);o=D.objects.new(name,d);col().objects.link(o);S.camera=o;d.sensor_width=36;d.clip_start=.02;d.clip_end=5000
    K=lambda v:v if isinstance(v,list) else [(1,v)]
    pos,look,lens,roll=K(pos),K(look),K(lens),K(roll);foc=K(focus) if focus is not None else None
    d.dof.use_dof=fstop is not None;d.dof.aperture_fstop=fstop or 8;q0=None;o.rotation_mode='QUATERNION';o.parent=parent
    for f in range(S.frame_start-1,S.frame_end+2):
        p=V(_ip(pos,f));l=V(_ip(look,f));r,t=hand(f,seed,shake);q=(l-p).to_track_quat('-Z','Y')@Euler((r.x,r.y,r.z+rad(_ip(roll,f)))).to_quaternion()
        if q0 and q.dot(q0)<0:q.negate()
        q0=q;o.location=p+t;o.rotation_quaternion=q;o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f)
        if len(lens)>1 or f==1:d.lens=_ip(lens,f);d.keyframe_insert('lens',frame=f)
        d.dof.focus_distance=max(.05,_ip(foc,f) if foc else (l-p).length);d.dof.keyframe_insert('focus_distance',frame=f)
    ease(o,'LINEAR');return o
def move(o,keys,path='location',every=1):
    """render script"""
    o=D.objects[o] if isinstance(o,str) else o
    if o.animation_data and path=='location':o.animation_data_clear()
    for f in [*range(int(keys[0][0]),int(keys[-1][0])+1,every),keys[-1][0]]:
        setattr(o,path,_ip(keys,f));o.keyframe_insert(path,frame=f)
    ease(o,'LINEAR');return o
def prop(o,name,keys):
    """render script"""
    o=D.objects[o] if isinstance(o,str) else o
    for f,v in keys:o[name]=float(v);o.keyframe_insert('["%s"]'%name,frame=f)
def energy(l,keys):
    l=D.objects[l] if isinstance(l,str) else l
    for f,v in keys:l.data.energy=v;l.data.keyframe_insert('energy',frame=f)

_BV={}
def road_z(x,y):
    """render script"""
    from mathutils.bvhtree import BVHTree
    if 'b' not in _BV:
        v=[];f=[]
        for n in('坚尼街路面','近段路面','远段路面','横街','人行道','人行道.001','人行道.002','人行道.003'):
            o=D.objects.get(n)
            if not o:continue
            k=len(v);M=o.matrix_world;v+=[M@a.co for a in o.data.vertices];f+=[[k+i for i in p.vertices] for p in o.data.polygons]
        _BV['b']=BVHTree.FromPolygons(v,f)
    h=_BV['b'].ray_cast(V((x,y,3)),V((0,0,-1)))[0];return h.z if h else 0.

CARZ=.105
def cars(lincoln=True,sprinters=True,van=True,lin_int=True,van_in=True,van_ext=True):
    """render script"""
    with D.libraries.load(ROOT+'/cluster/sets/cars10.blend') as (a,b):b.collections=['CARS']
    S.collection.children.link(D.collections['CARS']);C=D.collections
    hide(cols=['灵车占位'])
    if not lincoln:C['LIN_EXT'].hide_render=True;C['LIN_SNOW'].hide_render=True
    if not(lincoln and lin_int):C['LIN_INT'].hide_render=True
    if not sprinters:
        for n in('SPR_A_C','SPR_B_C','TRAP_PROPS'):C[n].hide_render=True
    if not van:
        for n in('VAN_C','VAN_BOX','VAN_CAB','VAN_SEATS','VAN_EXT'):C[n].hide_render=True
    if not van_in:
        for n in('VAN_BOX','铁架','架上杂物','折叠桌设备','转椅','咖啡杯','长焦相机','灯_车内','毛毯'):
            if n in C:C[n].hide_render=True
    if not van_ext:C['VAN_EXT'].hide_render=True
    for o in D.objects:
        if o.type=='EMPTY' and o.name in('停13','停14') :hide_tree(o)
        if o.type=='EMPTY' and any(c.name=='车流' for c in o.users_collection):hide_tree(o)
    hide('蒸汽烟囱','交通桶','蒸汽_烟囱','蒸汽光')
    for n,z in(('LINCOLN_ROOT',CARZ),('SPR_A',CARZ),('SPR_B',CARZ),('VAN_ROOT',.055)):D.objects[n].location.z=z
    bpy.context.view_layer.update();return D.objects['LINCOLN_ROOT'],D.objects['SPR_A'],D.objects['SPR_B'],D.objects['VAN_ROOT']
def slide_door(which,keys):
    """render script"""
    o=D.objects[f'SPR_{which}_DOOR'];return move(o,[(f,(-.006-.084*min(1,v*8),1.86*v,0)) for f,v in keys])

def mat(n,color=(.8,.8,.8),rough=.5,metal=0,emit=0,alpha=1,ecolor=None):
    if n in D.materials:return D.materials[n]
    m=D.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'].inputs
    b['Base Color'].default_value=(*color,1);b['Roughness'].default_value=rough;b['Metallic'].default_value=metal;b['Alpha'].default_value=alpha
    if emit:b['Emission Color'].default_value=(*(ecolor or color),1);b['Emission Strength'].default_value=emit
    return m
def mesh(n,v,f,m=None,smooth=False):
    me=D.meshes.new(n);me.from_pydata(v,[],f);me.update();o=D.objects.new(n,me);col().objects.link(o)
    if m:me.materials.append(m)
    if smooth:me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    return o
def light(n,kind,loc,energy,color=(1,1,1),size=.3,look=None,spot=60,parent=None):
    d=D.lights.new(n,kind);d.energy=energy;d.color=color;o=D.objects.new(n,d);col().objects.link(o);o.location=loc;o.parent=parent
    if kind=='AREA':d.size=size
    else:d.shadow_soft_size=size
    if kind=='SPOT':d.spot_size=rad(spot);d.spot_blend=.6
    if look:o.rotation_euler=(V(look)-V(loc)).to_track_quat('-Z','Y').to_euler()
    return o
def snow(center=(0,0),size=(30,30),top=9.,n=5200,speed=1.15,wind=(.35,.2),seed=1,r=(.0035,.0085),emit=.12):
    """render script"""
    R=random.Random(seed);dur=S.frame_end/30+1;H=top+speed*dur;k=int(n*size[0]*size[1]*H/(30*30*9));v=[];f=[];P=[(1,0,0),(-.5,.87,0),(-.5,-.87,0),(0,0,.8),(0,0,-.8)]
    dx,dy=abs(wind[0])*dur,abs(wind[1])*dur
    for i in range(k):
        c=V((center[0]+R.uniform(-.5,.5)*(size[0]+2*dx),center[1]+R.uniform(-.5,.5)*(size[1]+2*dy),R.uniform(0,H)));s=R.uniform(*r);E=Euler([R.uniform(0,6.28) for _ in range(3)]).to_matrix();b=len(v)
        v+=[tuple(c+E@(V(p)*s)) for p in P];f+=[(b,b+1,b+3),(b+1,b+2,b+3),(b+2,b,b+3),(b+1,b,b+4),(b+2,b+1,b+4),(b,b+2,b+4)]
    o=mesh('SNOWFALL',v,f,mat('雪片',(.9,.92,.95),.6,emit=emit));o.visible_shadow=False
    for g in(0,S.frame_end+1):t=g/30;o.location=(wind[0]*(t-dur/2),wind[1]*(t-dur/2),-speed*t);o.keyframe_insert('location',frame=g)
    ease(o,'LINEAR');return o
def walk(path,start,pace=15,stride=.62,limp=False,first_left=True,scale=1.,z=.032):
    """render script"""
    P=[V((*p,0)) for p in path];L=[(P[i+1]-P[i]).length for i in range(len(P)-1)];tot=sum(L);n=max(1,round(tot/stride));f=start;left=first_left
    for k in range(n+1):
        d=tot*k/n;i=0
        while i<len(L)-1 and d>L[i]:d-=L[i];i+=1
        t=(P[i+1]-P[i]).normalized();c=P[i]+t*d;side=V((-t.y,t.x,0))*(.105 if left else -.105);h=math.atan2(t.x,-t.y);p=c+side
        step(p.x,p.y,h+(-.12 if left else .12)*-1,f,left,z,scale,drag=(.22 if limp and not left else 0));f+=pace*(1 if not limp else (1.35 if left else .8));left=not left
    return f
def breath_mat(n='哈气',strength=.6):
    m=D.materials.new(n);m.use_nodes=True;t=m.node_tree;t.nodes.clear();o=t.nodes.new('ShaderNodeOutputMaterial');v=t.nodes.new('ShaderNodeVolumePrincipled');v.inputs['Density'].default_value=strength;t.links.new(v.outputs[0],o.inputs['Volume']);return m
def fnum(sec):return round(sec*30)+1
