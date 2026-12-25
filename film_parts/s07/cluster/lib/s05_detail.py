"""render script"""
import bpy,bmesh,math,random,time
import numpy as np
from mathutils import Vector as V,Matrix,noise
from mathutils.bvhtree import BVHTree
import s05 as S
D=bpy.data
GROUPS={'air':['dust','haze'],'life':['cloth','crumbs','lips','sofa','rug','floor','phone','mini','ring','tissue','cable','hairtie','fry'],'motion':['drops','crystal','breath','bubbles']}
WHERE={'dust':(-1.5,-2.81,.8),'haze':(-1.5,-2.81,.8),'cloth':(.35,-1.32,.46),'crumbs':(.35,-1.32,.46),'lips':(.3,-1.42,.66),'sofa':(.35,-2.6,.5),'rug':(.2,-.7,0),'floor':(3.7,-.1,0),'phone':(-1.32,-2.62,.65),'mini':(-.99,-2.5,.66),
 'ring':(-1.58,-2.58,.6),'tissue':(.205,-1.01,.47),'cable':(.05,-2.4,.55),'hairtie':(-.66,-2.33,.55),'fry':(-.75,-1.64,.03),'drops':(-.125,-1.13,.56),'crystal':(.1,-.15,2.4),'breath':(-1.5,-2.81,1.1),'bubbles':(.3,-1.42,.6)}
C=None

def link(o):C.objects.link(o);return o
def ob(name,me,parent=None,loc=None):
    o=link(D.objects.new('dt_'+name,me))
    if parent is not None:o.parent=parent;o.hide_render=o.hide_viewport=parent.hide_render
    if loc is not None:o.location=loc
    return o
def mesh(name,vs,fs,mat=None,smooth=True):
    me=D.meshes.new('dt_'+name);me.from_pydata([tuple(v) for v in vs],[],fs)
    if smooth:me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    if mat:me.materials.append(mat)
    return me
def ico(sub=1):
    b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=sub,radius=1);r=([v.co.copy() for v in b.verts],[[v.index for v in f.verts] for f in b.faces]);b.free();return r
def curves(o,path,idx,frames,vals,interp='BEZIER'):
    """render script"""
    if not o.animation_data:o.animation_data_create()
    if not o.animation_data.action:o.animation_data.action=D.actions.new('dt_'+o.name)
    fc=o.animation_data.action.fcurve_ensure_for_datablock(o,path,index=idx);n=len(frames);fc.keyframe_points.add(n)
    co=np.empty(n*2);co[::2]=frames;co[1::2]=vals;fc.keyframe_points.foreach_set('co',co)
    for k in fc.keyframe_points:k.interpolation=interp;k.handle_left_type=k.handle_right_type='AUTO_CLAMPED'
    fc.update();return fc
class X:
    """render script"""
    def __init__(s,nt,k):s.nt,s.k=nt,k
    def m(s,op,*a,clamp=False):
        n=s.nt.nodes.new('ShaderNodeMath');n.operation=op;n.use_clamp=clamp
        for i,v in enumerate((s,)+a):
            if isinstance(v,X):s.nt.links.new(v.k,n.inputs[i])
            else:n.inputs[i].default_value=v
        return X(s.nt,n.outputs[0])
    def __add__(s,o):return s.m('ADD',o)
    def __sub__(s,o):return s.m('SUBTRACT',o)
    def __mul__(s,o):return s.m('MULTIPLY',o)
    __radd__=__add__;__rmul__=__mul__
    def inv(s):return s*-1.+1.
    def step(s,a,b):
        """render script"""
        n=s.nt.nodes.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';s.nt.links.new(s.k,n.inputs[0]);r=a>b
        n.inputs[1].default_value,n.inputs[2].default_value=(b,a) if r else (a,b);n.inputs[3].default_value,n.inputs[4].default_value=(1,0) if r else (0,1);return X(s.nt,n.outputs[0])
class G:
    """render script"""
    def __init__(s,mat,space='world'):
        s.nt=mat.node_tree;s.b=next(n for n in s.nt.nodes if n.type=='BSDF_PRINCIPLED')
        s.P=s.nt.nodes.new('ShaderNodeNewGeometry').outputs['Position'] if space=='world' else s.nt.nodes.new('ShaderNodeTexCoord').outputs['Object']
    def vec(s,op,a,b):
        n=s.nt.nodes.new('ShaderNodeVectorMath');n.operation=op;s.nt.links.new(a,n.inputs[0])
        if hasattr(b,'is_output'):s.nt.links.new(b,n.inputs[1])
        else:n.inputs[1].default_value=b
        return n
    def dist(s,c,flat=True):
        p=s.vec('MULTIPLY',s.P,(1,1,0)).outputs[0] if flat else s.P
        return X(s.nt,s.vec('DISTANCE',p,(c[0],c[1],0 if flat else c[2])).outputs['Value'])
    def noise(s,scale,detail=3,vector=None):
        n=s.nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail;s.nt.links.new(vector or s.P,n.inputs['Vector']);return X(s.nt,n.outputs[0])
    def color(s,fac,col,blend='MIX',inp='Base Color'):
        i=s.b.inputs[inp];n=s.nt.nodes.new('ShaderNodeMix');n.data_type='RGBA';n.blend_type=blend;A,B=n.inputs[6],n.inputs[7]
        if i.is_linked:s.nt.links.new(i.links[0].from_socket,A)
        else:A.default_value=i.default_value
        B.default_value=(*col,1);s.nt.links.new(fac.k,n.inputs[0]);s.nt.links.new(n.outputs[2],i)
    def value(s,inp,fn):
        i=s.b.inputs[inp]
        if i.is_linked:x=X(s.nt,i.links[0].from_socket)
        else:
            n=s.nt.nodes.new('ShaderNodeValue');n.outputs[0].default_value=i.default_value;x=X(s.nt,n.outputs[0])
        s.nt.links.new(fn(x).m('MINIMUM',1.).k,i)
    def bump(s,h,dist,strength=1.):
        i=s.b.inputs['Normal'];n=s.nt.nodes.new('ShaderNodeBump');n.inputs['Strength'].default_value=strength;n.inputs['Distance'].default_value=dist
        if i.is_linked:s.nt.links.new(i.links[0].from_socket,n.inputs['Normal'])
        s.nt.links.new(h.k,n.inputs['Height']);s.nt.links.new(n.outputs[0],i)
    def ring(s,c,r,w,wob,gap):
        """render script"""
        d=s.dist(c)+wob;return (d-r).m('ABSOLUTE').step(w,w*.15)*gap
def lerp(a,b,f):return a*f.inv()+(b*f if isinstance(b,X) else f*b)
def newmat(name,col=(.8,.8,.8),rough=.5,**kw):
    m=D.materials.new('dt_'+name);m.use_nodes=True;b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough
    for k,v in kw.items():b.inputs[k.replace('_',' ')].default_value=v
    return m
def own(o,slot=0):
    """render script"""
    m=o.material_slots[slot].material.copy()
    if o.data.users>1:o.data=o.data.copy()
    o.data.materials[slot]=m;return m
_B={}
def _bvh(n):
    if n not in _B:o=D.objects[n];_B[n]=(BVHTree.FromObject(o,bpy.context.evaluated_depsgraph_get()),o.matrix_world.copy())
    return _B[n]
def _props():
    """render script"""
    if '占' not in _B:
        A=[]
        for o in D.objects:
            if o.type!='MESH' or o.hide_render or not o.name.startswith('pr_'):continue
            q=[o.matrix_world@V(c) for c in o.bound_box];A.append([f(v[i] for v in q) for f in(min,max) for i in range(3)])
        _B['占']=[a for a in A if a[5]>.44 and a[2]<.75]
    return _B['占']
def ground(x,y,only,z0=.95):
    """render script"""
    if any(a[0]<x<a[3] and a[1]<y<a[4] for a in _props()):return None
    best=None
    for n in only:
        t,M=_bvh(n);I=M.inverted();p,nn,*_=t.ray_cast(I@V((x,y,z0)),I.to_3x3()@V((0,0,-1)))
        if p is not None:
            p=M@p;nn=(M.to_3x3()@nn).normalized()
            if best is None or p.z>best[0].z:best=(p,nn if nn.z>0 else -nn)
    return best
def prints(g,density=.55,size=.0075,cell=.026):
    """render script"""
    n=g.nt.nodes.new('ShaderNodeTexVoronoi');n.inputs['Scale'].default_value=1/cell;g.nt.links.new(g.P,n.inputs['Vector']);d=X(g.nt,n.outputs['Distance'])*cell
    sp=g.nt.nodes.new('ShaderNodeSeparateColor');g.nt.links.new(n.outputs['Color'],sp.inputs[0]);on=X(g.nt,sp.outputs[0]).step(1-density,1-density+.25)
    w=g.noise(140,2);ridge=((d+w*.004)*(2*math.pi/.00052)).m('SINE')*.5+.5
    return d.step(size,size*.55)*on*(ridge*.7+.3)*g.noise(420,2).step(.3,.55)

def dust(q):
    k=q if not isinstance(q,bool) else 1.
    r=random.Random(51);m=D.materials.new('dt_浮尘');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();d=nt.nodes.new('ShaderNodeBsdfDiffuse');d.inputs[0].default_value=(2.6,2.4,2.1,1);t=nt.nodes.new('ShaderNodeBsdfTranslucent');t.inputs[0].default_value=(2.6,2.4,2.1,1)
    a=nt.nodes.new('ShaderNodeAddShader');nt.links.new(d.outputs[0],a.inputs[0]);nt.links.new(t.outputs[0],a.inputs[1]);nt.links.new(a.outputs[0],nt.nodes.new('ShaderNodeOutputMaterial').inputs[0])
    vs,fs=ico(1);M=[mesh('尘',[V((v.x*a,v.y*b,v.z)) for v in vs],fs,m) for a,b in((1,1),(.5,1.5),(1.9,.35))]
    F=np.arange(-10,S.N+30,18)
    for (lx,ly),n,up in(((-1.5,-2.81),48,16),((2.19,-2.81),30,10)):
        for i in range(int((n+up)*k)):
            low=i<n*k
            if low:z=r.uniform(.30,.96);R=.25+(.98-z)*.62
            else:z=r.uniform(1.27,1.75);R=.16+(z-1.24)*.5
            q=R*math.sqrt(r.random());th=r.uniform(0,2*math.pi);p=V((lx+q*math.cos(th),max(-3.40,ly+q*math.sin(th)),z));s=r.uniform(0,900);amp=r.uniform(.02,.05);sp=r.uniform(.12,.25)
            o=ob('尘',M[r.choice((0,0,1,1,2))]);a=r.uniform(.00022,.00050);o.scale=(a,)*3;o.visible_shadow=o.visible_diffuse=o.visible_glossy=o.visible_transmission=False
            rise=.004 if low else .012
            for ax in range(3):
                v=[p[ax]+amp*noise.noise(V((f/30*sp+s,ax*9.7,s*.1)))+(rise*(f/30-S.N/60) if ax==2 else 0) for f in F];curves(o,'location',ax,F,v)
            curves(o,'rotation_euler',0,[1,S.N],[0,r.uniform(-1,1)*S.N/30*1.5],'LINEAR')
def haze(q):
    den=q if not isinstance(q,bool) else .015
    if not den:return
    m=D.materials.new('dt_薄雾');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();v=nt.nodes.new('ShaderNodeVolumeScatter');v.inputs['Color'].default_value=(1,.95,.88,1);v.inputs['Density'].default_value=den;v.inputs['Anisotropy'].default_value=.45
    nt.links.new(v.outputs[0],nt.nodes.new('ShaderNodeOutputMaterial').inputs['Volume']);n=40;R=[(.62,.12),(.27,.975),(.17,1.25),(.42,1.9)]
    vs=[(-1.5+a*math.cos(2*math.pi*i/n),max(-3.42,-2.81+a*math.sin(2*math.pi*i/n)),z) for a,z in R for i in range(n)];fs=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(3) for i in range(n)]+[tuple(range(n))[::-1],tuple(range(3*n,4*n))]
    ob('薄雾',mesh('薄雾',vs,fs,m)).visible_shadow=False

def cloth(q):
    g=G(own(D.objects['亚麻桌布']));wob=(g.noise(38,3)-.5)*.0045;gap=g.noise(23,2).step(.40,.58)
    a=g.ring((.318,-1.418),.0315,.0022,wob,gap)+g.ring((.585,-1.372),.0315,.0017,wob,g.noise(17,2).step(.50,.62))*.7
    w=(g.noise(55,4)-.5)*.014;spill=(g.dist((.262,-1.372))+w).step(.0135,.0115);edge=((g.dist((.262,-1.372))+w)-.0118).m('ABSOLUTE').step(.0018,.0002)
    f=(a*.55+spill*.16+edge*.38).m('MINIMUM',.8);g.color(f,(.50,.36,.17),'MULTIPLY');g.value('Roughness',lambda r:r-f*.18)
    oil=[((.137,-1.432),.0062),((.151,-1.446),.0030),((-.082,-1.452),.0048)];h=None
    for c,r in oil:
        x=(g.dist(c)+(g.noise(160,3)-.5)*.004).step(r,r*.45);h=x if h is None else h.m('MAXIMUM',x)
    g.color(h*.85,(.62,.13,.02));g.value('Roughness',lambda r:lerp(r,.28,h))
def crumbs(q):
    r=random.Random(52);on=('亚麻桌布',);vs,fs=ico(1);V_=[];F_=[]
    def add(x,y,a):
        h=ground(x,y,on)
        if not h:return
        k=len(V_);s=V((r.uniform(.7,1.4),r.uniform(.6,1.1),r.uniform(.45,.8)))*a;R=Matrix.Rotation(r.uniform(0,6.28),3,'Z');sd=r.random()*99
        for v in vs:c=v*(1+.55*noise.noise(v*1.7+V((sd,0,0))));V_.append(h[0]+R@V((c.x*s.x,c.y*s.y,max(-.3,c.z)*s.z+s.z*.3)))
        F_.extend([[k+i for i in f] for f in fs])
    for cx,cy,sx,sy,n in((.50,-1.345,.075,.014,26),(.66,-1.335,.03,.01,9),(.335,-1.335,.02,.02,8),(.27,-1.455,.03,.02,6)):
        for i in range(n):add(r.gauss(cx,sx),r.gauss(cy,sy),r.choice((.0004,.0005,.0007,.0009,.0014)))
    m=newmat('面包屑',(.52,.30,.12),.85);g=G(m);g.color(g.noise(700,2).step(.45,.6),(.74,.55,.31));g.bump(g.noise(2600,2),.0002);ob('面包屑',mesh('面包屑',V_,F_,m,False))
    for x,y,L,a in((.318,-1.338,.017,.6),(.350,-1.352,.009,2.1),(.232,-1.418,.012,1.2)):fry_bit(x,y,L,a,on)
    h=ground(.137,-1.432,on)
    if h:
        v,f=ico(3);ob('红油',mesh('红油',[V((c.x*(1+.12*c.y),c.y,max(0,c.z)*.34))*.0033 for c in v],f,D.materials['pr_chili_oil']),loc=h[0]+V((0,0,.0001)))
def fry_bit(x,y,L,ang,on,z=None):
    h=ground(x,y,on) if z is None else (V((x,y,z)),None)
    if not h:return
    b=bmesh.new();bmesh.ops.create_cube(b,size=1);bmesh.ops.subdivide_edges(b,edges=b.edges[:],cuts=5,use_grid_fill=True);sd=x*97
    for v in b.verts:
        c=v.co;t=c.x;c.x*=L;c.y*=.0074;c.z*=.0070;n=noise.noise(c*210+V((sd,0,0)));c.y+=n*.0009+.0016*math.sin(t*2.2);c.z+=noise.noise(c*180+V((0,sd,0)))*.0008
        if t>.45:c.x+=noise.noise(c*700+V((sd,3,0)))*.0032
    me=D.meshes.new('dt_薯条');b.to_mesh(me);b.free();me.materials.append(D.materials['pr_fry']);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));o=ob('薯条',me,loc=h[0]+V((0,0,.0036)));o.rotation_euler=(.12,.03,ang);d=o.modifiers.new('b','BEVEL');d.width=.0009;d.segments=2;d.limit_method='ANGLE';d.angle_limit=.9
def fry(q):fry_bit(-.757,-1.645,.052,.75,(),.0268)
def profile(o):
    """render script"""
    me=o.data;t=BVHTree.FromPolygons([v.co for v in me.vertices],[p.vertices for p in me.polygons])
    def at(z,th):
        e=V((math.cos(th),math.sin(th),0));p,n,*_=t.ray_cast(V((0,0,z))+e*.4,-e,.4)
        if p is None:return None
        return p,(n if n.dot(e)>0 else -n)
    return at
def lips(q):
    m=D.materials.new('dt_唇印');m.use_nodes=True;g=G(m,'obj');nt=g.nt;out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL');uv=nt.nodes.new('ShaderNodeTexCoord').outputs['UV'];sp=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(uv,sp.inputs[0]);u,v=X(nt,sp.outputs[0]),X(nt,sp.outputs[1])
    g.b.inputs['Base Color'].default_value=(.42,.055,.07,1);g.b.inputs['Roughness'].default_value=.42;g.b.inputs['Coat Weight'].default_value=.3
    x=(u-.5)*2;wv=nt.nodes.new('ShaderNodeCombineXYZ');nt.links.new((u*34+v*3).k,wv.inputs[0]);nt.links.new((v*2.2).k,wv.inputs[1]);crease=g.noise(1.,3,wv.outputs[0]).step(.36,.56)
    top=lerp(x*x*-.10+.98,.90,x.m('ABSOLUTE').step(.16,.0)*.6);low=x*x*.62+.16
    a=(top-v).step(0,.09)*(v-low).step(0,.22)*x.m('ABSOLUTE').step(1.,.72)*(crease*.75+.12)*(g.noise(300,3).step(.25,.6)*.6+.4)*.62
    tr=nt.nodes.new('ShaderNodeBsdfTransparent');mx=nt.nodes.new('ShaderNodeMixShader');nt.links.new(a.k,mx.inputs[0]);nt.links.new(tr.outputs[0],mx.inputs[1]);nt.links.new(g.b.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],out.inputs[0])
    for root,face in(('pr_flute',1.25),('pr_flute.004',2.0)):
        par=D.objects[root];gl=next(c for c in par.children if c.name.startswith('pr_flute'));at=profile(gl);H=max(v.co.z for v in gl.data.vertices);w=gl.matrix_world.to_euler().z;n,mm=28,12;vs=[];uvs=[];ok=True
        for j in range(mm+1):
            for i in range(n+1):
                h=at(H-.0006-.0115*(1-j/mm),face-w+(i/n-.5)*1.05)
                if not h:ok=False;break
                vs.append(h[0]+h[1]*.00012);uvs.append((i/n,j/mm))
        if not ok:continue
        me=mesh('唇印',vs,[(j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i) for j in range(mm) for i in range(n)],m);L=me.uv_layers.new(name='UV')
        for l in me.loops:L.data[l.index].uv=uvs[l.vertex_index]
        o=ob('唇印',me,par);o.matrix_local=gl.matrix_local;o.visible_shadow=False
def tissue(q):
    h=ground(.205,-1.012,('亚麻桌布',))
    if not h:return
    n=52;vs=[];R=random.Random(7).random()*50
    for j in range(n+1):
        for i in range(n+1):
            u,v=i/n*2-1,j/n*2-1;p=V((u*1.5,v*1.5,R));f=0;a=1
            for k in range(4):f+=a*(1-abs(noise.noise(p*(1.3*2**k)))*2.4);a*=.5
            d=max(abs(u),abs(v));e=V((noise.noise(p*1.1+V((9,0,0))),noise.noise(p*1.1+V((0,9,0))),0));rr=.030*(1-.18*d*d)
            z=.017*(1-d**2.2)+.0075*f*(.55+.45*(1-d))+.012*max(0,noise.noise(p*.9+V((0,0,5))))*d
            vs.append(V((u*rr+e.x*.017,v*rr*.86+e.y*.017,z)))
    lo=min(v.z for v in vs);vs=[v-V((0,0,lo-.0004)) for v in vs]
    m=newmat('纸巾',(.86,.85,.82),.95,Sheen_Weight=.15);g=G(m,'obj');g.b.inputs['Subsurface Weight'].default_value=.25;g.b.inputs['Subsurface Radius'].default_value=(.002,.002,.002);g.bump(g.noise(1500,3),.0003,.5);g.color((g.dist((.012,-.006,0),False)+(g.noise(90,3)-.5)*.012).step(.010,.004)*.55,(.60,.17,.12))
    o=ob('纸巾',mesh('纸巾',vs,[(j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i) for j in range(n) for i in range(n)],m),loc=h[0]);o.rotation_euler.z=.6;s=o.modifiers.new('s','SUBSURF');s.levels=s.render_levels=1

SEAT={'坐垫0':(1.16,-2.60,.20,.013),'坐垫1':(.30,-2.72,.15,.010),'坐垫2':(-.47,-2.58,.21,.016)}
def sofa(q):
    for n,(x,y,r,dep) in SEAT.items():
        o=D.objects[n];o.data=o.data.copy();c=o.matrix_world.inverted()@V((x,y,.55));me=o.data;co=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',co);co=co.reshape(-1,3)
        d=np.hypot((co[:,0]-c.x),(co[:,1]-c.y)*1.12)/r;top=np.clip((co[:,2]-.05)/.06,0,1);w=np.where(d<1.35,np.exp(-(d/.62)**2.4),0)
        lob=1+.22*np.cos((co[:,0]-c.x)/r*math.pi);co[:,2]-=top*dep*w*lob;co[:,2]+=top*dep*.16*np.exp(-((d-1.12)/.2)**2);me.vertices.foreach_set('co',co.ravel());me.update()
        g=G(own(o),'obj');nt=g.nt;off=g.vec('MULTIPLY',g.vec('SUBTRACT',g.P,(c.x,c.y,0)).outputs[0],(1,1.12,0)).outputs[0];D_=X(nt,g.vec('LENGTH',off,(0,0,0)).outputs['Value'])
        nm=g.vec('NORMALIZE',off,(0,0,0)).outputs[0];cv=nt.nodes.new('ShaderNodeCombineXYZ');nt.links.new((D_*3.4).k,cv.inputs[2]);st=g.noise(2.6,3,g.vec('ADD',nm,cv.outputs[0]).outputs[0])
        fall=D_.step(r*.30,r*.62)*D_.step(r*1.55,r*.95);fold=((st-.5).m('ABSOLUTE').step(.085,0.))*fall;g.bump(fold*-1.,.0035,.75)
        nap=(g.noise(9,4)-.5)*D_.step(r*1.4,r*.5)+fold*.35;g.color(nap.step(.02,.30)*.32,(.60,.58,.56),'MULTIPLY');g.color((nap*-1.).step(.02,.22)*.16,(.82,.80,.77))
STEPS=[(3.02,-.02),(2.36,-.22),(1.72,-.36),(1.08,-.42),(.44,-.46),(-.18,-.62),(-.62,-1.02),(-.80,-1.42)]
def rug(q):
    o=D.objects['羊毛地毯'];me=o.data;co=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',co);co=co.reshape(-1,3)+np.array(o.matrix_world.translation);x,y=co[:,0],co[:,1];w=np.zeros(len(x));lane=np.zeros(len(x));r=random.Random(54)
    for i in range(len(STEPS)-1):
        a,b=np.array(STEPS[i]),np.array(STEPS[i+1]);e=b-a;L=np.hypot(*e);e/=L;t=np.clip((x-a[0])*e[0]+(y-a[1])*e[1],0,L);lane=np.maximum(lane,np.exp(-(np.hypot(x-a[0]-e[0]*t,y-a[1]-e[1]*t)/.17)**2))
        for k in(0,1):
            c=a+e*L*(k*.5+.2)+np.array((-e[1],e[0]))*(.075 if k else -.075)*r.uniform(.8,1.2);h=math.atan2(e[1],e[0])+r.uniform(-.18,.18)+(.12 if k else -.12);u=(x-c[0])*math.cos(h)+(y-c[1])*math.sin(h);v=-(x-c[0])*math.sin(h)+(y-c[1])*math.cos(h)
            ball=np.hypot((u-.055)/.075,v/.047);heel=np.hypot((u+.075)/.045,v/.034);arch=np.hypot(u/.09,(v+(.012 if k else -.012))/.026);w=np.maximum(w,np.clip((1.18-np.minimum(np.minimum(ball,heel),arch))/.36,0,1)*r.uniform(.65,1.))
    val=np.clip(w+.22*lane*(1-w),0,1);at=me.attributes.new('dt_step','FLOAT','POINT');at.data.foreach_set('value',val.astype(np.float32))
    g=D.materials['rm_羊毛地毯'];G1=G(g);n=G1.nt.nodes.new('ShaderNodeAttribute');n.attribute_name='dt_step';G1.color(X(G1.nt,n.outputs['Fac'])*.55,(.60,.57,.54),'MULTIPLY')
    t=D.materials['rm_绒毛'];b=next((n for n in t.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if b:G2=G(t);n=G2.nt.nodes.new('ShaderNodeAttribute');n.attribute_type='INSTANCER';n.attribute_name='dt_step';G2.color(X(G2.nt,n.outputs['Fac'])*.55,(.62,.59,.56),'MULTIPLY')
    nt=o.modifiers[0].node_group;ip=next(n for n in nt.nodes if n.type=='INSTANCE_ON_POINTS');na=nt.nodes.new('GeometryNodeInputNamedAttribute');na.data_type='FLOAT';na.inputs['Name'].default_value='dt_step';mr=nt.nodes.new('ShaderNodeMapRange');nt.links.new(na.outputs['Attribute'],mr.inputs[0]);mr.inputs[3].default_value=1;mr.inputs[4].default_value=.42
    sx=nt.nodes.new('ShaderNodeMapRange');nt.links.new(na.outputs['Attribute'],sx.inputs[0]);sx.inputs[3].default_value=1;sx.inputs[4].default_value=1.18;cb=nt.nodes.new('ShaderNodeCombineXYZ');[nt.links.new(sx.outputs[0],cb.inputs[i]) for i in(0,1)];nt.links.new(mr.outputs[0],cb.inputs[2]);nt.links.new(cb.outputs[0],ip.inputs['Scale'])
def floor(q):
    r=random.Random(55);g=G(D.materials['rm_人字拼木地板']);w=(g.noise(26,3)-.5)*.030;h=None;dry=None
    for i,(x,y) in enumerate(((4.28,.10),(4.02,-.16),(3.76,.12),(3.52,-.14),(3.30,.06),(4.16,-.10),(3.60,.03))):
        a=(.030,.024,.021,.015,.012,.010,.008)[i];d=(g.dist((x,y))+w*(a/.03))-a;h=d if h is None else h.m('MINIMUM',d)
        if i<3:e=(d-.006).m('ABSOLUTE').step(.004,.0005);dry=e if dry is None else dry.m('MAXIMUM',e)
    wet=h.step(.0008,-.0016);g.color(wet*.55,(.55,.50,.46),'MULTIPLY');g.color(dry*.16,(.62,.60,.57));g.value('Roughness',lambda x:lerp(x+dry*.10,.045,wet));g.value('Coat Weight',lambda x:lerp(x,.0,wet));g.bump(h.step(.0006,-.0034),.0007,.9)

def phone(q):
    g=G(D.materials['pr_ph_ivory'],'obj');n=g.noise(16,4);g.color(n.step(.36,.68)*.50,(.60,.475,.27));grime=g.noise(75,5).step(.55,.75);g.color(grime*.18,(.36,.29,.19));p=prints(g);g.value('Roughness',lambda r:(r+p*.24+grime*.10-g.noise(30,2).step(.5,.7)*.07).m('MAXIMUM',.12))
    g=G(D.materials['pr_phkey_ivory'],'obj');nt=g.nt;oi=X(nt,nt.nodes.new('ShaderNodeObjectInfo').outputs['Random']);use=oi.step(.2,1.)*.7+.3;c=g.dist((0,.0005));mid=c.step(.0075,.002);rim=c.step(.0062,.0098)
    g.color(rim*.42*g.noise(420,3).step(.3,.6),(.33,.25,.15));g.color(use*.38*g.noise(60,2),(.63,.52,.33));g.value('Roughness',lambda r:(r-mid*use*.22+rim*.12).m('MAXIMUM',.14))
    nt=D.materials['pr_phtext_ivory'].node_tree;mx=next(n for n in nt.nodes if n.type=='MIX_SHADER');s=X(nt,mx.inputs[0].links[0].from_socket);tc=nt.nodes.new('ShaderNodeTexCoord');a=nt.nodes.new('ShaderNodeTexNoise');a.inputs['Scale'].default_value=95;a.inputs['Detail'].default_value=2;b=nt.nodes.new('ShaderNodeTexNoise');b.inputs['Scale'].default_value=1500;b.inputs['Detail'].default_value=2
    for k in(a,b):nt.links.new(tc.outputs['Object'],k.inputs['Vector'])
    f=s*(X(nt,a.outputs[0])*.75+X(nt,b.outputs[0])*.5).step(.44,.60).m('MAXIMUM',.42);nt.links.new(f.k,mx.inputs[0])
def mini(q):
    g=G(D.materials['pr_miniblk'],'obj');nt=g.nt;bv=nt.nodes.new('ShaderNodeBevel');bv.samples=4;bv.inputs['Radius'].default_value=.0011;ge=nt.nodes.new('ShaderNodeNewGeometry')
    e=X(nt,g.vec('DOT_PRODUCT',bv.outputs[0],ge.outputs['Normal']).outputs['Value']).inv()*2.4+g.noise(260,6);w=e.step(.70,.78);p=prints(g,.6,.007,.022)
    g.color(w,(.42,.36,.27));g.value('Metallic',lambda r:r+w);g.value('Roughness',lambda r:lerp(r+p*.22,.34,w))
def ring(q):
    g=G(own(D.objects['边几面']));wob=(g.noise(30,3)-.5)*.0035;a=(g.ring((-1.600,-2.612),.0345,.0024,wob,g.noise(24,2).step(.28,.50))+g.ring((-1.572,-2.560),.0345,.0016,wob,g.noise(19,2).step(.48,.60))*.6).m('MINIMUM',1.)
    p=prints(g,.4,.008,.05);g.color(a*.34,(.50,.40,.30));g.value('Roughness',lambda r:r+a*.28+p*.14);g.value('Coat Weight',lambda r:lerp(r,.08,a))
def tube(name,pts,rad,mat,cyc=False):
    c=D.curves.new('dt_'+name,'CURVE');c.dimensions='3D';c.bevel_depth=rad;c.bevel_resolution=4;c.resolution_u=10;s=c.splines.new('BEZIER');s.bezier_points.add(len(pts)-1);s.use_cyclic_u=cyc
    for b,p in zip(s.bezier_points,pts):b.co=p;b.handle_left_type=b.handle_right_type='AUTO'
    c.materials.append(mat);return ob(name,c)
SEATS=('坐垫0','坐垫1','坐垫2')
def cable(q):
    P=[]
    for x,y in((-.02,-2.60),(.03,-2.565),(.085,-2.505),(.105,-2.42),(.07,-2.345),(.005,-2.31),(-.02,-2.265),(.03,-2.222),(.10,-2.232)):
        h=ground(x,y,SEATS)
        if h:P.append(h[0]+h[1]*.0016)
    if len(P)<8:return
    P[0].z-=.012;P.insert(0,P[0]+V((-.028,-.012,-.045)))
    m=newmat('线皮',(.80,.79,.76),.42);g=G(m,'obj');g.color(g.noise(30,4).step(.5,.75)*.35,(.55,.51,.44));g.value('Roughness',lambda r:r+g.noise(200,2)*.12);tube('充电线',P,.0015,m)
    d=(P[-1]-P[-2]).normalized();R=d.to_track_quat('X','Z').to_matrix().to_4x4()
    for L,wd,ht,off,mm,nm in((.017,.0088,.0050,.0080,m,'插头'),(.0066,.0082,.0024,.0196,D.materials.get('pr_steel') or m,'插头金属')):
        b=bmesh.new();bmesh.ops.create_cube(b,size=1)
        for v in b.verts:v.co=V((v.co.x*L,v.co.y*wd,v.co.z*ht))
        me=D.meshes.new('dt_'+nm);b.to_mesh(me);b.free();me.materials.append(mm);me.polygons.foreach_set('use_smooth',[True]*6);o=ob(nm,me);o.matrix_world=Matrix.Translation(P[-1]+d*off+V((0,0,.0012)))@R;k=o.modifiers.new('b','BEVEL');k.width=ht*.46;k.segments=4
def hairtie(q):
    h=ground(-.665,-2.325,SEATS)
    if not h:return
    m=newmat('发圈',(.055,.018,.024),.62,Sheen_Weight=.5);g=G(m,'obj');g.color(g.noise(260,2).step(.45,.7)*.4,(.16,.05,.06));n,k=150,18;vs=[]
    for i in range(n):
        a=2*math.pi*i/n;c=V((.0215*math.cos(a)*(1+.10*math.cos(2*a+.5)),.0200*math.sin(a),0));e=V((math.cos(a),math.sin(a),0));pl=.80+.20*math.sin(a*27+1.6*math.sin(a*5))+.10*noise.noise(V((a*6,1,2)))
        for j in range(k):b=2*math.pi*j/k;rr=.0068*pl*(1+.10*math.sin(3*b+a*11));vs.append(c+e*rr*math.cos(b)+V((0,0,rr*.82*math.sin(b))))
    lo=min(v.z for v in vs);o=ob('发圈',mesh('发圈',vs,[(i*k+j,((i+1)%n)*k+j,((i+1)%n)*k+(j+1)%k,i*k+(j+1)%k) for i in range(n) for j in range(k)],m),loc=h[0]-V((0,0,lo+.0012)));o.rotation_mode='QUATERNION';o.rotation_quaternion=h[1].to_track_quat('Z','Y')

def drops(q):
    par=D.objects['pr_ice_bucket'];bk=next(c for c in par.children if c.name.startswith('pr_bucket'));at=profile(bk);r=random.Random(57);v,f=ico(3)
    me=mesh('水珠',[V((c.x*(1-.28*max(0,c.y)),c.y*(1.35 if c.y>0 else 1.),max(-.15,c.z)*.62)) for c in v],f,D.materials['pr_dew'])
    for i,th in enumerate((-1.95,-1.25,-.65,.75,1.45,2.2)):
        o=ob('水珠',me,par);o.rotation_mode='QUATERNION';a=r.uniform(.0014,.0020);F=[];L=[];Q=[];Z=[];t=-r.uniform(0,7) if i%2 else r.uniform(-1,3)
        while t<S.N/30+1:
            z0,z1=r.uniform(.125,.150),r.uniform(.030,.045);seq=[(0,z0,0),(1.8,z0-.001,1)];z=z0;tt=1.8
            while z>z1:st=r.uniform(.012,.045);tt+=r.uniform(.25,.9);seq.append((tt,z-.0008,1));tt+=st/r.uniform(.05,.12);z=max(z1,z-st);seq.append((tt,z,1))
            seq+=[(tt+.25,z1-.002,0)]
            for dt,z,s in seq:
                th2=th+.05*noise.noise(V((z*60,i*3.1,0)));h=at(z,th2)
                if not h:continue
                n=h[1].normalized();up=(V((0,0,1))-n*n.z).normalized();M=Matrix((up.cross(n),up,n)).transposed();F.append(S.f(t+dt));L.append(h[0]+n*.0001);Q.append(M.to_quaternion());Z.append(a*s)
            t+=tt+r.uniform(4,9)
        if len(F)<2:continue
        for j in range(1,len(Q)):
            if Q[j].dot(Q[j-1])<0:Q[j]=-Q[j]
        for ax in range(3):curves(o,'location',ax,F,[p[ax] for p in L]);curves(o,'scale',ax,F,Z)
        for ax in range(4):curves(o,'rotation_quaternion',ax,F,[p[ax] for p in Q])
def crystal(q):
    k=q if not isinstance(q,bool) else 1.;r=random.Random(58);F=np.arange(-6,S.N+12,6)
    for o in D.objects:
        if not o.name.startswith(('坠中','坠大')) or o.hide_render:continue
        w=o.matrix_world.translation;hz=1.55 if o.name.startswith('坠大') else 1.8;hz*=r.uniform(.93,1.07);a=math.radians(r.uniform(1.2,2.6))*k;ph=w.x*2.1+w.y*1.7+r.uniform(-.7,.7);t=F/30
        env=.55+.45*np.sin(t*.42+w.x*3+w.y*2)
        curves(o,'delta_rotation_euler',0,F,a*env*np.sin(2*math.pi*hz*t+ph));curves(o,'delta_rotation_euler',1,F,a*.7*env*np.sin(2*math.pi*hz*.97*t+ph+1.3))
def breath(q):
    k=q if not isinstance(q,bool) else 1.;F=np.arange(-4,S.N+8,4)
    for i,n in enumerate(('灯_台灯','灯_台灯.001','灯_台灯.002','灯_台灯.003')):
        o=D.objects[n]
        if o.data.users>1:o.data=o.data.copy()
        l=o.data;l.use_nodes=True;e=next(x for x in l.node_tree.nodes if x.type=='EMISSION');e.inputs[0].default_value=(1,1,1,1);curves(l.node_tree,f'nodes["{e.name}"].inputs[1].default_value',0,F,[1+k*(.020*noise.noise(V((f/30*.45,i*7.3,1)))+.007*noise.noise(V((f/30*2.1,i*3.7,5)))) for f in F])
def bubbles(q):
    R=q if isinstance(q,(list,tuple)) else ('pr_flute','pr_flute.002','pr_flute.004');v,f=ico(1);m=D.materials.new('dt_气泡');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
    lw=nt.nodes.new('ShaderNodeLayerWeight');lw.inputs[0].default_value=.4;d=nt.nodes.new('ShaderNodeBsdfDiffuse');d.inputs[0].default_value=(1.7,1.45,1.0,1);tr=nt.nodes.new('ShaderNodeBsdfTransparent');mx=nt.nodes.new('ShaderNodeMixShader');nt.links.new((X(nt,lw.outputs['Facing']).m('POWER',1.6)*.9).k,mx.inputs[0]);nt.links.new(tr.outputs[0],mx.inputs[1]);nt.links.new(d.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],nt.nodes.new('ShaderNodeOutputMaterial').inputs[0])
    for gi,root in enumerate(R):
        par=D.objects[root];wn=next(c for c in par.children if c.name.startswith('pr_wine'));r=random.Random(60+gi);P=[(math.hypot(p.co.x,p.co.y),p.co.z) for p in wn.data.vertices];zl,zh=min(p[1] for p in P),max(p[1] for p in P)-.0016
        for c in par.children:
            if c.name.startswith('pr_bub'):c.hide_render=c.hide_viewport=True
        def wall(z):return max([p[0] for p in P if abs(p[1]-z)<.004] or [.004])
        for s in range(9):
            cnt=r.randint(8,16);per=r.randint(5,9);th=r.uniform(0,6.28);zb=zl+(.003 if s<5 else r.uniform(.015,.5*(zh-zl)));q0=0. if s==0 else (r.uniform(.2,.75) if s<5 else .9);big=r.uniform(.7,1.3);A=[];B=[];Fc=[]
            def pos(i):
                u=min(1,i/cnt);z=zb+(zh-zb)*u**1.4;return V((q0*wall(z)*.86*math.cos(th+.3*u),q0*wall(z)*.86*math.sin(th+.3*u),z)),(0 if i==0 else (.00014+.00040*u)*big)
            for i in range(cnt):
                (p,a),(p2,b)=pos(i),pos(i+1);n=len(A);A+=[p+c*a for c in v];B+=[p2+c*(b if i<cnt-1 else b*.4) for c in v];Fc+=[[n+x for x in y] for y in f]
            me=mesh('气泡',A,Fc,m);o=ob('气泡',me,par);o.matrix_local=wn.matrix_local;o.visible_shadow=False;o.shape_key_add(name='Basis');k=o.shape_key_add(name='升',from_mix=False);k.data.foreach_set('co',np.array(B,dtype=np.float32).ravel())
            ph=r.randint(0,per);fr=[];vl=[];x=1-per-ph+.5
            while x<S.N+per:fr+=[x+.01,x+per-.01];vl+=[0,1];x+=per
            curves(me.shape_keys,'key_blocks["升"].value',0,fr,vl,'LINEAR')

def apply(level='all',near=None,**sw):
    """render script"""
    global C
    if D.collections.get('s05_detail'):return []
    bad=set(sw)-set(WHERE)
    if bad:raise ValueError('s05_detail 没有这个开关：'+'、'.join(sorted(bad)))
    lv=[level] if isinstance(level,str) else list(level);lv=list(GROUPS) if 'all' in lv else lv;on={k:True for g in lv for k in GROUPS[g]};on.pop('haze',None)
    t=next((k for k,x in S.TL['takes'].items() if x is S.take),None)
    for k in{'05-01':['bubbles'],'05-07':['mini']}.get(t,[]):on.pop(k,None)
    if near:R=near[3] if len(near)>3 else 1.6;on={k:v for k,v in on.items() if (V(WHERE[k])-V(near[:3])).length<R+(1.2 if k in('rug','crystal') else 0)}
    for k,v in sw.items():
        if v is False or v is None or (not isinstance(v,(list,tuple)) and v==0):on.pop(k,None)
        else:on[k]=v
    _B.clear();C=D.collections.new('s05_detail');bpy.context.scene.collection.children.link(C)
    order=['sofa']+[k for k in WHERE if k!='sofa'];done=[]
    for k in order:
        if k in on:_t=time.time();globals()[k](on[k]);done.append(k);print('##T',k,round(time.time()-_t,2))
        if k=='sofa':bpy.context.view_layer.update()
    return done
