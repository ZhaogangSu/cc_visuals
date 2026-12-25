

import sys,os;sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))));import s25lib as Z
import bpy,math,random,numpy as np
from mathutils import Vector,Quaternion,noise as mn
T=Z.T;s=Z.begin('25-02');D=bpy.data;q=math.radians;LINK=s.collection.objects.link
SETS=os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),'sets')

CUT=dict(A=1,B=106,C=171,D=276,E=368,F=469,G=538);ORD='ABCDEFG';END={k:(CUT[ORD[i+1]]-1 if i<6 else 690) for i,k in enumerate(ORD)}
f=lambda t:1+t*30

Z.hide('窗外烟花','行李箱')
D.objects['ext_fw_flash'].data.animation_data_clear();D.objects['ext_fw_flash'].data.energy=0
wt=s.world.node_tree;wt.animation_data_clear()
for i in range(3):wt.nodes['Combine Color'].inputs[i].default_value=0
hs=wt.nodes.new('ShaderNodeHueSaturation');hs.inputs['Saturation'].default_value=.45;hs.inputs['Value'].default_value=.16
wt.links.new(wt.nodes['Environment Texture'].outputs[0],hs.inputs['Color']);wt.links.new(hs.outputs[0],wt.nodes['Background'].inputs['Color'])
s.view_settings.exposure=2.25

def curves(o):return T._fc(o if isinstance(o,bpy.types.ID) else o.id_data)
def key(o,path,ks,idx=-1,interp='BEZIER',scale=30):
    """render script"""
    for t,v in ks:
        if idx>=0:getattr(o,path)[idx]=v
        else:setattr(o,path,v)
        o.keyframe_insert(path,index=idx,frame=1+t*scale if scale==30 else t)
    for fc in curves(o):
        if fc.data_path.endswith(path):
            for k in fc.keyframe_points:k.interpolation=interp;k.handle_left_type=k.handle_right_type='AUTO_CLAMPED'
def per_shot(o,path,d,idx=-1):
    ks=[]
    for k in ORD:
        v=d.get(k,d.get('*',0));v=v if isinstance(v,list) else [(CUT[k],v),(END[k],v)]
        ks+=[(CUT[k]-.49,v[0][1])]+v+[(END[k]+.49,v[-1][1])]
    key(o,path,ks,idx,'LINEAR',1)
def show(o,shots,sub=True):
    for k in ORD:o.hide_render=k not in shots;o.keyframe_insert('hide_render',frame=CUT[k])
    if sub:
        for c in o.children:show(c,shots)

class X:
    def __init__(s,g,k):s.g=g;s.k=k
    def _m(s,op,*a,c=False):
        n=s.g.nodes.new('ShaderNodeMath');n.operation=op;n.use_clamp=c
        for i,v in enumerate((s,)+a):
            if isinstance(v,X):s.g.links.new(v.k,n.inputs[i])
            else:n.inputs[i].default_value=v
        return X(s.g,n.outputs[0])
    def __add__(s,o):return s._m('ADD',o)
    __radd__=__add__
    def __mul__(s,o):return s._m('MULTIPLY',o)
    __rmul__=__mul__
    def __sub__(s,o):return s._m('SUBTRACT',o)
    def __rsub__(s,o):return (s*-1)+o
    def __truediv__(s,o):return s._m('DIVIDE',o)
    def __pow__(s,o):return s._m('POWER',o)
    def sin(s):return s._m('SINE')
    def cos(s):return s._m('COSINE')
    def max(s,o):return s._m('MAXIMUM',o)
    def min(s,o):return s._m('MINIMUM',o)
    def atan2(s,o):return s._m('ARCTAN2',o)
    def step(s,a,b):
        t=(s-a)/(b-a) if not(isinstance(a,(int,float)) and isinstance(b,(int,float))) else (s-a)*(1/(b-a))
        t=t._m('ADD',0.,c=True);return t*t*(3-2*t)
def val(g,name,ks,interp='BEZIER'):
    n=g.nodes.new('ShaderNodeValue');n.name=n.label=name;o=n.outputs[0]
    for t,v in ks:o.default_value=v;o.keyframe_insert('default_value',frame=1+t*30)
    for fc in T._fc(g):
        if name in fc.data_path:
            for k in fc.keyframe_points:k.interpolation=interp;k.handle_left_type=k.handle_right_type='AUTO_CLAMPED'
    return X(g,o)
def vec(g,x,y,z):
    n=g.nodes.new('ShaderNodeCombineXYZ')
    for i,v in enumerate((x,y,z)):
        if isinstance(v,X):g.links.new(v.k,n.inputs[i])
        else:n.inputs[i].default_value=v
    return n.outputs[0]
def noise(g,v,sc,det=2):
    n=g.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;g.links.new(v,n.inputs['Vector']);return X(g,n.outputs[0])
def voro(g,v,sc,smooth=False):
    n=g.nodes.new('ShaderNodeTexVoronoi');n.inputs['Scale'].default_value=sc;n.feature='SMOOTH_F1' if smooth else 'F1';g.links.new(v,n.inputs['Vector'])
    c=g.nodes.new('ShaderNodeSeparateColor');g.links.new(n.outputs['Color'],c.inputs[0]);return X(g,n.outputs['Distance']),X(g,c.outputs[0]),X(g,c.outputs[1])
def lamp(name,loc,kind,energy,color=(1,1,1),radius=0.):
    l=D.lights.new(name,kind);l.energy=energy;l.color=color;l.shadow_soft_size=radius;o=D.objects.new(name,l);LINK(o);o.location=loc;l.use_nodes=True;g=l.node_tree;g.nodes.clear()
    e=g.nodes.new('ShaderNodeEmission');u=g.nodes.new('ShaderNodeOutputLight');g.links.new(e.outputs[0],u.inputs[0])
    q=g.nodes.new('ShaderNodeNewGeometry');sp=g.nodes.new('ShaderNodeSeparateXYZ');g.links.new(q.outputs['Incoming'],sp.inputs[0])
    d=[X(g,k) for k in sp.outputs]
    return o,g,e,d

def prop(name,coll,loc,rot=(0,0,0),shots=ORD,scale=1.):
    """render script"""
    p=os.path.join(SETS,'props',name+'.blend')
    if not os.path.exists(p):print('占位:',name,coll);return None
    with D.libraries.load(p,link=False) as (src,dst):
        if coll not in src.collections:print('没有集合:',name,coll,list(src.collections));return None
        dst.collections=[coll]
    c=dst.collections[0];s.collection.children.link(c);r=D.objects.new('PROP_'+coll,None);LINK(r)
    for o in list(c.all_objects):
        if o.parent is None:o.parent=r
    r.location=loc;r.rotation_euler=rot;r.scale=(scale,)*3
    for o in c.all_objects:show(o,shots,False)
    r['coll']=c.name;return r
def area(n,loc,to,size,power,col,sy=None):
    l=D.lights.new(n,'AREA');l.size=size;l.color=col
    if sy:l.shape='RECTANGLE';l.size_y=sy
    o=D.objects.new(n,l);LINK(o);o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;per_shot(l,'energy',power);return o

SH={'灯_吊灯':dict(A=.02,B=[(106,.20),(124,.20),(134,.09),(170,.085)],C=.03,D=.02,E=.08,F=.03,G=.03),
    '灯_台灯':dict(A=.012,B=.01,C=.004,D=.0,E=.006,F=.02,G=.02),'灯_台灯.004':dict(A=.03,B=.10,C=.45,D=.50,E=0,F=.02,G=.02),
    '灯_门厅':dict(A=.02,B=.08,C=.45,D=.24,E=0,F=.02,G=.03),'灯_壁灯':dict(A=.015,B=.02,F=.02,G=.03),'灯_画灯':dict(A=.02,B=.01,F=.03,G=.04),'灯_窗引导':dict()}
for o in [o for o in s.objects if o.type=='LIGHT' and o.name.startswith('灯_')]:
    d=SH.get(o.name) or SH[o.name.split('.')[0]];e=o.data.energy
    if o.data.users>1:o.data=o.data.copy()
    per_shot(o.data,'energy',{k:([(a,b*e) for a,b in v] if isinstance(v,list) else v*e) for k,v in d.items()})
D.objects['灯_台灯.004'].visible_glossy=D.objects['灯泡.004'].visible_glossy=False

c=D.objects['水晶吊灯']
for i in range(0,232):
    t=i/10;a=.0030+.010*math.exp(-max(0,t-12.3)*.8)*(t>12.2);c.rotation_euler[0]=a*math.sin(t*3.1);c.rotation_euler[1]=a*math.sin(t*2.7+1);c.keyframe_insert('rotation_euler',frame=1+t*30)

def cloth_mat(n,col,rough,sheen,z0,z1,trans=.0):
    m=D.materials.new(n);m.use_nodes=True;g=m.node_tree;b=next(x for x in g.nodes if x.type=='BSDF_PRINCIPLED');u=next(x for x in g.nodes if x.type=='OUTPUT_MATERIAL')
    b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;b.inputs['Sheen Weight'].default_value=sheen;b.inputs['Sheen Tint'].default_value=(*[min(1,c*3+.05) for c in col],1)
    tc=g.nodes.new('ShaderNodeTexCoord');sp=g.nodes.new('ShaderNodeSeparateXYZ');g.links.new(tc.outputs['Object'],sp.inputs[0]);z=X(g,sp.outputs[2]);t=g.nodes.new('ShaderNodeBsdfTransparent');mx=g.nodes.new('ShaderNodeMixShader')
    g.links.new(z.step(z1,z0).k,mx.inputs[0]);g.links.new(t.outputs[0],mx.inputs[1]);g.links.new(b.outputs[0],mx.inputs[2]);g.links.new(mx.outputs[0],u.inputs[0]);return m
def only(lamp_o,objs,n):
    c=D.collections.new(n);[c.objects.link(o) for o in objs];lamp_o.light_linking.receiver_collection=c
def unseen(o):
    o.visible_camera=False;o.visible_shadow=False;o.visible_transmission=False
def skirt(n,mt,H,waist,hem,flare,folds,amp,seed,train=0,lift=.16):
    """render script"""
    N,Mr=220,44;V=[];K=[];r_=random.Random(seed);ph=[r_.uniform(0,6.28) for _ in range(6)]
    for i in range(Mr+1):
        h=i/Mr
        for j in range(N):
            a=2*math.pi*j/N;fo=math.sin(folds*a+ph[0]+.7*math.sin(2*a+ph[1]))*.6+math.sin((folds*2-3)*a+ph[2]+h*2)*.28+math.sin(3*a+ph[3])*.35
            R0=waist+(hem-waist)*h**1.25;r=R0+amp*h**1.3*fo;tr=train*max(0,math.cos(a-math.pi/2))**3*h**3
            V.append((r*math.cos(a),r*math.sin(a)+tr,H*(1-h)+.012+.010*(1+math.sin(folds*a+ph[4]))*h))
            aw=a-1.15*h**1.6;R1=waist+(flare-waist)*h**1.05;r=R1+amp*.75*h**1.2*fo;zz=H*(1-h*(1-lift))+.05*h*math.sin(3*a+ph[5])
            K.append((r*math.cos(aw),r*math.sin(aw),zz))
    F=[(i*N+j,i*N+(j+1)%N,(i+1)*N+(j+1)%N,(i+1)*N+j) for i in range(Mr) for j in range(N)]
    me=D.meshes.new(n);me.from_pydata(V,[],F);me.materials.append(mt);me.polygons.foreach_set('use_smooth',[True]*len(F));o=D.objects.new(n,me);LINK(o);o.shape_key_add(name='Basis');k=o.shape_key_add(name='飞')
    for p,v in zip(k.data,K):p.co=v
    unseen(o);return o

RED=skirt('红绸',cloth_mat('红绸',(.34,.022,.020),.42,.3,.62,1.02),1.02,.17,.40,.86,13,.052,3)
key(RED,'location',[(9.1,1.75),(9.75,.95),(10.35,.42),(10.95,.30),(11.45,.55),(12.2,1.9)],1);key(RED,'location',[(9.1,7.0),(10.4,6.90),(11.2,6.95),(12.2,7.05)],0)
key(RED,'rotation_euler',[(9.1,-.5),(9.9,-.2),(10.25,1.2),(10.95,6.4),(11.35,7.6),(12.2,8.0)],2)
k=RED.data.shape_keys.key_blocks['飞']
for t,v in((9.1,.08),(9.9,.10),(10.35,.55),(10.75,1.),(11.1,.82),(11.5,.30),(12.2,.10)):k.value=v;k.keyframe_insert('value',frame=f(t))
RL=area('红绸_灯',(5.75,-1.25,1.7),(6.95,.45,.35),.22,dict(D=130),(1,.86,.70));only(RL,[RED],'只照红绸');RED.visible_diffuse=False;show(RED,'D')

GRN=skirt('墨绿丝绒',cloth_mat('墨绿丝绒',(.036,.094,.064),.85,.6,1.15,1.50),1.55,.13,.215,.27,17,.017,8,train=.45,lift=.02)
key(GRN,'location',[(15.55,-.95),(16.2,-1.34),(17.0,-1.80),(17.75,-2.00),(17.95,-2.01)],0);key(GRN,'location',[(15.55,1.05),(17.0,1.16),(17.9,1.20)],1);key(GRN,'rotation_euler',[(15.55,q(-105)),(17.2,q(-95)),(17.9,q(-78))],2)
k=GRN.data.shape_keys.key_blocks['飞']
for t,v in((15.55,.35),(16.4,.25),(17.4,.12),(17.9,.02)):k.value=v;k.keyframe_insert('value',frame=f(t))
g=GRN.data.materials[0].node_tree;mx=next(x for x in g.nodes if x.type=='MIX_SHADER');z=X(g,next(x for x in g.nodes if x.type=='SEPXYZ').outputs[2]);lw=g.nodes.new('ShaderNodeLayerWeight');lw.inputs[0].default_value=.5
g.links.new((X(g,mx.inputs[0].links[0].from_socket)*z.step(.16,.74)*X(g,lw.outputs['Facing']).step(.97,.45)).k,mx.inputs[0])
GL=area('墨绿_灯',(-2.75,1.72,1.85),(-2.0,1.2,.75),.30,dict(F=26),(1,.90,.78));only(GL,[GRN],'只照墨绿')
gl=D.materials.new('闪点');gl.use_nodes=True;b=next(x for x in gl.node_tree.nodes if x.type=='BSDF_PRINCIPLED');b.inputs['Emission Color'].default_value=(.85,.95,1,1)
for i,(an,z_) in enumerate(((118,.66),(141,.47),(97,.52))):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10,ring_count=6,radius=.0022);o=bpy.context.object;o.name='沾着的亮片%d'%i;m2=gl.copy();o.data.materials.append(m2);o.parent=GRN;o.location=(.225*math.cos(q(an)+q(85)),.225*math.sin(q(an)+q(85)),z_);unseen(o);o.visible_diffuse=False;show(o,'F')
    e=next(x for x in m2.node_tree.nodes if x.type=='BSDF_PRINCIPLED').inputs['Emission Strength']
    for t in range(0,24):e.default_value=max(0,mn.noise((t*.55+i*9,i*3.1,.4)))**2*60;e.keyframe_insert('default_value',frame=469+t*3)
show(GRN,'F')

def drape(n,mt,w,h,folds,amp,seed):
    nx,ny=70,40;r_=random.Random(seed);p1,p2=r_.uniform(0,6),r_.uniform(0,6);V=[]
    for j in range(ny+1):
        for i in range(nx+1):
            u=i/nx-.5;v=j/ny;V.append((u*w*(1+.10*(1-v)),amp*(math.sin(u*folds*6.28+p1+v*.8)+.5*math.sin(u*folds*13+p2)),v*h))
    F=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]
    me=D.meshes.new(n);me.from_pydata(V,[],F);me.materials.append(mt);me.polygons.foreach_set('use_smooth',[True]*len(F));o=D.objects.new(n,me);LINK(o);unseen(o);o.visible_diffuse=False;show(o,'G');return o
def drape_mat(n,col,rough,sheen,w):
    m=cloth_mat(n,col,rough,sheen,9,10);g=m.node_tree;mx=next(x for x in g.nodes if x.type=='MIX_SHADER');sp=next(x for x in g.nodes if x.type=='SEPXYZ');x=X(g,sp.outputs[0]);z=X(g,sp.outputs[2])
    g.links.new((x.step(-w*.5,-w*.30)*x.step(w*.5,w*.30)*z.step(.0,.25)*z.step(1.15,.85)).k,mx.inputs[0]);return m

SP=(.05,-.15,1.38)
o,g,e,d=lamp('银_亮片',SP,'POINT',1.0,(.93,.96,1.))
ph=val(g,'ph',[(12.2,-.95),(12.7,-.40),(13.3,-.27),(13.9,-.03),(14.45,.05),(15.05,.29),(15.7,.37)]);tm=val(g,'tm',[(0,0),(23,23)],'LINEAR')
up=val(g,'up',[(12.3,-.2),(12.95,1.25)]);am=val(g,'am',[(12.22,0),(12.40,.25),(12.85,1.35),(13.5,1),(14.3,.95),(15.6,.55)])
dis=val(g,'dis',[(14.0,-.12),(15.62,.98)]);cs,sn=ph.cos(),ph.sin();dx=d[0]*cs-d[1]*sn;dy=d[0]*sn+d[1]*cs;dz=d[2]
out=None
for sc,th,w,sq in((27,.34,1.,1.2),(47,.32,1.1,1.1),(83,.30,.9,1.0)):
    V=vec(g,dx+sc*.37,dy-sc*.11,dz*sq);q,c1,c2=voro(g,V,sc)
    rad=(c1*.75+.35)*th;tw=((c2*6.283+tm*(3.2+sc*.05)).sin()*.5+.5)**1.6*.85+.15
    dot=q.step(rad,rad*.45)*(1-.45*q/rad)*tw*(c2*c2*1.5+.35)*w*((c1*.6+c2*.4).step(dis,dis+.12))
    out=dot if out is None else out+dot
lit=(dz+(noise(g,vec(g,dx,dy,dz),7)-.5)*.6).step(up+.12,up-.12)
g.links.new((out*lit*am*430+am*.3).k,e.inputs['Strength'])
SILVER=o;show(o,'E')
bc=D.collections.new('银_不挡');bc.children.link(D.collections['水晶吊灯']);o.light_linking.blocker_collection=bc;bc.collection_children[0].light_linking.link_state='EXCLUDE'

q=math.radians

def mat(n,col,rough,metal=0,coat=0,sheen=0,bump=0,scale=300,wear=0):
    m=D.materials.new(n);m.use_nodes=True;g=m.node_tree;b=next(x for x in g.nodes if x.type=='BSDF_PRINCIPLED');p=b.inputs
    p['Base Color'].default_value=(*col,1);p['Roughness'].default_value=rough;p['Metallic'].default_value=metal;p['Coat Weight'].default_value=coat;p['Coat Roughness'].default_value=.04;p['Sheen Weight'].default_value=sheen
    c=g.nodes.new('ShaderNodeTexCoord')
    if bump:
        z=g.nodes.new('ShaderNodeTexNoise');z.inputs['Scale'].default_value=scale;z.inputs['Detail'].default_value=3;g.links.new(c.outputs['Object'],z.inputs['Vector']);u=g.nodes.new('ShaderNodeBump');u.inputs['Strength'].default_value=bump;u.inputs['Distance'].default_value=.001;g.links.new(z.outputs[0],u.inputs['Height']);g.links.new(u.outputs[0],p['Normal'])
    if wear:
        z=g.nodes.new('ShaderNodeTexNoise');z.inputs['Scale'].default_value=38;z.inputs['Detail'].default_value=6;g.links.new(c.outputs['Object'],z.inputs['Vector']);r=g.nodes.new('ShaderNodeMapRange')
        for i,v in zip((1,2,3,4),(.45,.7,rough,min(1,rough+wear))):r.inputs[i].default_value=v
        g.links.new(z.outputs[0],r.inputs[0]);g.links.new(r.outputs[0],p['Roughness'])
    return m
def ease(a,b,x):
    t=min(1,max(0,(x-a)/(b-a)));return t*t*(3-2*t)
def build_shoe(kind,side,face,sole,lining,heel):
    man=kind=='man';L=.298 if man else .236;N=56;Mr=12;H=heel;run=L*(1 if man else 1-.9*H/L*H/L)
    Tw=[0,.05,.14,.30,.48,.66,.78,.88,.95,1];W=[.006,.021,.029,.028,.030,.039,.039,.030,.019,.003] if not man else [.008,.027,.035,.034,.037,.048,.050,.045,.032,.006]
    zb=lambda t:(H*(1-ease(.12,.68,t)) if not man else 0)+.004+(.012 if not man else .010)*ease(.80,1,t)
    bend=lambda t:side*(.012*math.sin(math.pi*t)+.008*ease(.6,1,t))
    thr=(.66 if kind!='strap' else .70) if not man else .47
    def top(p):
        t=thr*(1-p)**1.0 if p<1 else 0
        h=np.interp(p,[0,.18,.5,.8,1],[.036,.034,.030,.044,.060] if not man else [.088,.076,.058,.058,.068]);return t+.012*(p>=.999),h
    P=[];ring=[]
    for i in range(N):
        a=2*math.pi*i/N;p=1-abs(1-a/math.pi);sd=1 if a<=math.pi else -1
        ring.append((p,sd))
    def surf(p,sd,b):
        to=1-(1-math.cos(p*math.pi))/2;wo=float(np.interp(to,Tw,W));x0=bend(to)+sd*wo;y0=-run*to;z0=zb(to)
        tt,h=top((1-math.cos(p*math.pi))/2);wt=float(np.interp(tt,Tw,W))*(.93 if not man else .80)*math.sin(min(1,p*(2.1 if not man else 1.8))*math.pi/2 if p<.9 else (1-p)/.1*math.pi/2)**.8
        x1=bend(tt)+sd*wt;y1=-run*tt;z1=zb(tt)+h
        toe=ease(.62,.15,p);c=b*math.pi/2;hz=(1-math.cos(c))*toe+b*(1-toe);vt=math.sin(c)**(.85)*toe+b*(1-toe)
        bulge=math.sin(b*math.pi)*(.0035 if not man else .005)*(1-toe)
        return Vector((x0+(x1-x0)*hz+sd*bulge,y0+(y1-y0)*hz,z0+(z1-z0)*vt))
    O=[]
    def add(n,V,F,mats,solid=0,sub=1,off=-1,smooth=True):
        m=D.meshes.new(n);m.from_pydata([tuple(v) for v in V],[],F);[m.materials.append(k) for k in mats];m.polygons.foreach_set('use_smooth',[smooth]*len(m.polygons));o=D.objects.new(n,m);LINK(o)
        if solid:k=o.modifiers.new('s','SOLIDIFY');k.thickness=solid;k.offset=off;k.material_offset=len(mats)-1;k.material_offset_rim=0
        if sub:k=o.modifiers.new('u','SUBSURF');k.levels=k.render_levels=sub
        O.append(o);return o
    def tube(n,pts,r,mt,k=8,sub=0):
        V=[];F=[];pts=[Vector(p) for p in pts]
        for i,p in enumerate(pts):
            d=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized();u=d.orthogonal().normalized();v=d.cross(u);rr=r[i] if hasattr(r,'__len__') else r
            V+=[p+(u*math.cos(6.2832*j/k)+v*math.sin(6.2832*j/k))*rr for j in range(k)]
        F=[(i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j) for i in range(len(pts)-1) for j in range(k)]+[tuple(range(k))[::-1],tuple(range((len(pts)-1)*k,len(pts)*k))]
        return add(n,V,F,[mt],0,sub)
    V=[surf(p,sd,b/(Mr-1)) for b in range(Mr) for p,sd in ring];F=[(b*N+i,b*N+(i+1)%N,(b+1)*N+(i+1)%N,(b+1)*N+i) for b in range(Mr-1) for i in range(N)]
    add('帮',V,F,[face,lining],.0018)
    tube('口线',[surf(p,sd,1.) for p,sd in ring]+[surf(*ring[0],1.)],.0011 if not man else .0016,face)

    def bed(n,k,dz,mt,th):
        T_=[(1-math.cos(math.pi*i/30))/2 for i in range(31)];V=[];w=9
        for t in T_:
            for j in range(w):u=j/(w-1)*2-1;V.append((bend(t)+u*float(np.interp(t,Tw,W))*k,-run*t*(1 if k<=1 else 1.012)+(.0025 if k>1 else 0),zb(t)+dz-.001*(1-u*u)))
        add(n,V,[(i*w+j,(i+1)*w+j,(i+1)*w+j+1,i*w+j+1) for i in range(30) for j in range(w-1)],[mt],th,1,0)
    bed('底',1.07 if man else 1.02,-.001 if man else -.001,sole,.007 if man else .0035);bed('垫',.95,.0045,lining,0)
    if man:
        w=12;V=[]
        for z in(-.024,.0):
            for j in range(24):a=6.2832*j/24;V.append((math.cos(a)*.035,-.036+math.sin(a)*(.038 if math.sin(a)>0 else .036),z+.001))
        add('跟',V,[(j,(j+1)%24,24+(j+1)%24,24+j) for j in range(24)]+[tuple(range(24))[::-1]],[sole],0,0)
        for i,b in enumerate((.60,.70,.80,.90)):
            tube('带',[surf(abs(j)/10*.13+1e-4,1 if j>=0 else -1,b)+Vector((0,0,.0030-.0022*(abs(j)/10)**4)) for j in range(-10,11)],.0017,face)
        tube('结',[surf(1e-4,1,.93)+Vector(v) for v in((0,0,.003),(.012,.004,.012),(.030,.008,.008),(.036,.0,-.002),(.022,-.004,.002),(0,-.002,.004),(-.014,-.002,.010),(-.031,.004,.004),(-.036,-.006,-.006),(-.018,-.004,.001),(0,0,.003))],.0015,face)
        tube('结2',[surf(1e-4,1,.93)+Vector(v) for v in((0,0,.004),(.014,-.016,-.002),(.030,-.030,-.022),(.034,-.050,-.034))],.0015,face)
        tube('包头缝',[surf(j/14*.30+1e-4,1,.34+.05*j/14)+Vector((0,0,.0004)) for j in range(14,-1,-1)]+[surf(j/14*.30+1e-4,-1,.34+.05*j/14)+Vector((0,0,.0004)) for j in range(1,15)],.0011,face)
    else:
        thin=kind!='strap';zz=[0,.004,H*.25,H*.55,H*.80,H*.95,H+.004];rr=[.0050,.0045,.0050,.0072,.0125,.0205,.0240] if thin else [.0125,.0125,.0128,.0140,.0170,.0215,.0240];yy=[-.014,-.014,-.012,-.012,-.016,-.023,-.027] if thin else [-.020,-.020,-.020,-.021,-.022,-.024,-.027]
        tube('跟',[(bend(.1),y,z) for y,z in zip(yy,zz)],rr,face,16,1);tube('跟皮',[(bend(.1),yy[0],-.0004),(bend(.1),yy[0],.003)],rr[0]*1.05,sole,16)
        if kind=='strap':
            for sd in(1,-1):
                q=[surf(.86,sd,1.),surf(.86,sd,1.)+Vector((sd*.004,.0,.022)),surf(.8,sd,1.)+Vector((sd*.012,-.012,.036)),surf(.74,sd,1.)+Vector((sd*.024,-.030,.030)),surf(.68,sd,1.)+Vector((sd*.032,-.048,.004)),surf(.62,sd,1.)+Vector((sd*.034,-.060,-.026))];tube('踝带',q,.0023,face,8,1)
    r=D.objects.new('鞋',None)
    for o in O:o.parent=r
    return r
sole=mat('sh_底',(.10,.055,.03),.55,wear=.3,bump=.3);dark=mat('sh_黑底',(.012,.011,.010),.5,wear=.3);nude=mat('sh_里',(.55,.38,.26),.5,wear=.25,bump=.2);blk=mat('sh_黑里',(.03,.026,.024),.6,wear=.2)
satin=mat('sh_红缎',(.42,.010,.012),.32,sheen=.4,bump=.25,scale=900,wear=.15);silv=mat('sh_银皮',(.78,.77,.74),.24,metal=1,bump=.35,scale=420,wear=.2);velv=mat('sh_墨绿绒',(.006,.055,.032),.75,sheen=.9,bump=.4,scale=700);patent=mat('sh_漆皮',(.006,.006,.007),.10,coat=1,wear=.10)
def shoe(kind,side,mats,heel,x,y,yaw,roll=0,z=0):
    r=build_shoe(kind,side,mats[0],mats[1],mats[2],heel);LINK(r);r.rotation_mode='XYZ';r.location=(x,y,z+(.024 if kind=='man' and not roll else 0));r.rotation_euler=(0,roll,yaw);show(r,'CD');return r

GY_=-.02
if not prop('shoes_s16','SHOE_RED',(4.30,GY_+.04,0),(0,0,q(-40)),'CD'):
    XY=(satin,sole,nude);MG=(silv,sole,nude);VC=(velv,sole,nude);HE=(patent,dark,blk)
    shoe('pump',1,XY,.088,4.37,GY_+.10,q(-62));shoe('pump',-1,XY,.088,4.145,GY_-.155,q(-152),q(86),.036)
    shoe('strap',1,MG,.066,4.36,GY_-.20,q(-48));shoe('strap',-1,MG,.066,4.25,GY_-.29,q(-14))
    shoe('pump',1,VC,.100,4.44,GY_-.33,q(-58));shoe('pump',-1,VC,.100,4.40,GY_-.44,q(-42))
    shoe('man',1,HE,0,4.42,GY_-.62,q(-60));shoe('man',-1,HE,0,4.26,GY_-.60,q(-20))

PW,PH_=.155,.200
pr=T._empty('通知',None,(4.185,GY_+.085,.0015));pr.rotation_mode='XYZ';pr.rotation_euler=(0,0,q(-80))
pf=T._empty('通知_面',pr,(0,0,0));pf.rotation_euler=(q(56),q(3),0)
def bend(x,y):
    v=y/PH_;u=x/PW;z=.010*math.sin(v*math.pi)*-.35-.0045*(1-(abs(v-.335)/.335)**1.3 if v<.67 else 0)+(.0030*(1-min(1,abs(v-.67)/.2)))
    return z+.016*max(0,u-.12)**2*4*max(0,v-.55)*2+.0016*math.sin(u*7+v*4)+.0009*math.sin(u*17-v*13)
nx,ny=60,78;V=[((i/nx-.5)*PW,j/ny*PH_,0) for j in range(ny+1) for i in range(nx+1)];V=[(x,y,bend(x,y)-.0003) for x,y,_ in V]
me=D.meshes.new('通知');me.from_pydata(V,[],[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));o=D.objects.new('通知_正',me);LINK(o);o.parent=pf;INKS=[o]
m=D.materials.new('通知_纸');m.use_nodes=True;g=m.node_tree;b=next(x for x in g.nodes if x.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=(.80,.75,.64,1);b.inputs['Roughness'].default_value=.75
tc=g.nodes.new('ShaderNodeTexCoord');z=g.nodes.new('ShaderNodeTexNoise');z.inputs['Scale'].default_value=140;z.inputs['Detail'].default_value=5;g.links.new(tc.outputs['Object'],z.inputs['Vector']);u=g.nodes.new('ShaderNodeBump');u.inputs['Strength'].default_value=.12;u.inputs['Distance'].default_value=.0006;g.links.new(z.outputs[0],u.inputs['Height']);g.links.new(u.outputs[0],b.inputs['Normal'])
tl=g.nodes.new('ShaderNodeBsdfTranslucent');tl.inputs[0].default_value=(.75,.66,.52,1);mx=g.nodes.new('ShaderNodeMixShader');mx.inputs[0].default_value=.22;ou=next(x for x in g.nodes if x.type=='OUTPUT_MATERIAL');g.links.new(b.outputs[0],mx.inputs[1]);g.links.new(tl.outputs[0],mx.inputs[2]);g.links.new(mx.outputs[0],ou.inputs[0])
INKS[0].data.materials.append(m)
def ink(n,col,rough=.45):
    m=D.materials.new(n);m.use_nodes=True;b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;return m
INK=ink('墨水',(.006,.010,.045));YEL=ink('黄蜡笔',(.86,.50,.03),.8);ORG=ink('橙蜡笔',(.80,.20,.02),.8);HEAD=ink('信头',(.10,.075,.045))
def conform(o,xy,rot,sc,mt,lift=.00025):
    LINK(o);bpy.context.view_layer.update();me=D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));D.objects.remove(o);cs,sn=math.cos(rot),math.sin(rot);flat=not any(abs(v.co.z)>1e-5 for v in me.vertices)
    for v in me.vertices:
        x,y=v.co.x*sc,v.co.y*sc;X_,Y_=xy[0]+x*cs-y*sn,xy[1]+x*sn+y*cs;v.co=(X_,Y_,bend(X_,Y_)+lift+(0 if flat else v.co.z*.15))
    me.materials.clear();me.materials.append(mt);n=D.objects.new('ink',me);LINK(n);n.parent=pf;n.visible_shadow=False;INKS.append(n);return n
def hand(text,x,y,h,fn,mt,jit=1.,gap=1.0):
    rr=random.Random(text);x0=x
    for ch in text:
        ff=T._font_for(ch,fn);w=T._advance(ch,ff)*h*gap
        if not ch.isspace():
            c=D.curves.new('ink','FONT');c.body=ch;c.font=T.font(ff);c.align_x='CENTER';c.size=h*(1+rr.uniform(-.09,.09)*jit);c.resolution_u=4;c.offset=.00032*jit;c.materials.append(mt);o=D.objects.new('ink_'+ch,c)
            conform(o,(x+w/2+rr.uniform(-.0009,.0009)*jit,y+(x-x0)*.030*jit+rr.uniform(-.0013,.0013)*jit),rr.uniform(-.08,.08)*jit+.03*jit,1,mt)
        x+=w*(.55 if ch=='　' else 1)
HW='ZhiMangXing-Regular.ttf'
hand('THE CARLYLE',-.0300,.1845,.0075,'NotoSerifSC-Regular.otf',HEAD,0,1.12)
hand('通知',-.0330,.1440,.0330,HW,INK);hand('今晚11点　客厅',-.0655,.1130,.0215,HW,INK);hand('请穿晚礼服',-.0655,.0830,.0235,HW,INK);hand('不必穿鞋',-.0655,.0510,.0255,HW,INK)
def stroke(pts,r,mt,fill=False,z=.0003,cyc=False):
    c=D.curves.new('笔',"CURVE");c.dimensions='2D' if fill else '3D';s_=c.splines.new('BEZIER');s_.bezier_points.add(len(pts)-1);s_.use_cyclic_u=cyc or fill
    if fill:c.fill_mode='FRONT'
    else:c.bevel_depth=r;c.bevel_resolution=1
    for p,(x,y) in zip(s_.bezier_points,pts):p.co=(x,y,0);p.handle_left_type=p.handle_right_type='AUTO'
    o=D.objects.new('笔',c);conform(o,(.044,.022),0,1.05,mt,z)
bd=[(-.017,.006),(-.010,-.004),(.006,-.006),(.015,.002),(.014,.010),(.004,.011),(-.006,.010),(-.013,.013),(-.019,.014)];hd=[(.003,.017),(.009,.011),(.016,.016),(.014,.024),(.007,.025)]
stroke(bd,0,YEL,True,.00016);stroke([(x*.97+.0006,y*.96) for x,y in hd],0,YEL,True,.00020)
stroke(bd,.00042,INK,cyc=True,z=.0003);stroke(hd,.00042,INK,cyc=True,z=.0003);stroke([(.0155,.0195),(.0215,.0180),(.0155,.0165)],.0009,ORG,z=.0003);stroke([(.0108,.0198),(.0112,.0200)],.0008,INK);stroke([(-.006,.005),(.0,.001),(.006,.005)],.00040,INK)
for x in(-.004,.003):stroke([(x,-.006),(x+.0005,-.0105),(x+.004,-.0108)],.00042,ORG)
for o in INKS:show(o,'CD')

q=math.radians

def smooth(n,V,F,mt,sub=1,keys=None):
    me=D.meshes.new(n);me.from_pydata([tuple(v) for v in V],[],F);me.materials.append(mt);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));o=D.objects.new(n,me);LINK(o)
    if keys:
        o.shape_key_add(name='Basis');k=o.shape_key_add(name='歪')
        for p,v in zip(k.data,keys):p.co=v
    if sub:k=o.modifiers.new('u','SUBSURF');k.levels=k.render_levels=sub
    return o
silk=D.materials.new('黑真丝');silk.use_nodes=True;g=silk.node_tree;b=next(x for x in g.nodes if x.type=='BSDF_PRINCIPLED');p=b.inputs
p['Base Color'].default_value=(.016,.016,.019,1);p['Roughness'].default_value=.30;p['Anisotropic'].default_value=.6;p['Sheen Weight'].default_value=.35;p['Sheen Roughness'].default_value=.3;p['Specular IOR Level'].default_value=.8
tc=g.nodes.new('ShaderNodeTexCoord');w=g.nodes.new('ShaderNodeTexWave');w.inputs['Scale'].default_value=420;w.bands_direction='DIAGONAL';u=g.nodes.new('ShaderNodeBump');u.inputs['Strength'].default_value=.22;u.inputs['Distance'].default_value=.0002;g.links.new(tc.outputs['Object'],w.inputs['Vector']);g.links.new(w.outputs[0],u.inputs['Height']);g.links.new(u.outputs[0],p['Normal'])
TX,TY=-2.634,2.163
TIE=T._empty('领结',None,(TX,TY,.9838));BOW=T._empty('结扣',TIE)
def wing(sd,LL,hw,th,z0,puff,seed):
    V=[];C=[];N1,N2=20,36
    for i in range(N1+1):
        u_=i/N1;H=hw(u_);tt=th(u_)
        for j in range(N2):
            v=2*math.pi*j/N2;cy,sz=math.cos(v),math.sin(v);y=H*(abs(cy)**.75)*(1 if cy>0 else -1);zz=tt*.5*sz
            pl=(1-u_)**1.3;zz+=pl*.0016*math.sin(y/H*8.5+seed)*(sz>0);zz-=puff*.0030*max(0,1-(y/H*1.3)**2)*u_*(1-u_)*4*(sz>0)
            x=sd*(.0055+LL*u_)+sd*.0025*(1-(y/H)**2)*(u_>.95);z=z0+tt*.5+zz
            V.append((x,y,max(z,.0002)));tw=sd*u_
            C.append((x*(1-.10*u_),y*(1-.18*u_)-sd*.011*u_*u_+.002*math.sin(u_*7+seed),max(z*(1+.35*u_)+.009*max(0,tw)*u_+.0025*math.sin(u_*5+y*160),.0002)))
    F=[(i*N2+j,i*N2+(j+1)%N2,(i+1)*N2+(j+1)%N2,(i+1)*N2+j) for i in range(N1) for j in range(N2)]+[tuple(range(N1*N2,(N1+1)*N2))]
    if sd<0:F=[t[::-1] for t in F]
    o=smooth('翼',V,F,silk,1,C);o.parent=BOW;return o
fl=lambda a,b_,c,d_:(lambda u_:float(np.interp(u_,[0,.35,.72,.94,1],[a,b_,c,d_,d_*.93])))
W_=[]
for sd in(1,-1):
    W_.append(wing(sd,.0555,fl(.0075,.0125,.0195,.0205),fl(.004,.0035,.0028,.0024),.0004,0,2.+sd))
    W_.append(wing(sd,.0465,fl(.0080,.0135,.0180,.0165),fl(.0085,.0120,.0110,.0055),.0034,1,.5-sd))
V=[];F=[]
for i in range(15):
    for j in range(28):
        ph_=math.pi*i/14-math.pi/2;v=2*math.pi*j/28;sg=lambda x,e:abs(x)**e*(1 if x>0 else -1);c=math.cos(ph_)
        V.append((.0088*sg(c,.5)*sg(math.cos(v),.6)*(1+.05*math.sin(ph_*9)),.0118*sg(math.sin(ph_),.7),.0090+.0088*sg(c,.5)*sg(math.sin(v),.6)+.0007*math.sin(ph_*7)))
F=[(i*28+j,i*28+(j+1)%28,(i+1)*28+(j+1)%28,(i+1)*28+j) for i in range(14) for j in range(28)];KN=smooth('结',V,F,silk,1);KN.parent=BOW
def strap(P,wd=.0075):
    P=[Vector(p) for p in P];V=[]
    for i,pt in enumerate(P):
        d=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized();sd=Vector((-d.y,d.x,0)).normalized() if abs(d.z)<.9 else Vector((0,1,0))
        V+=[pt-sd*wd,pt+Vector((0,0,.0004)),pt+sd*wd]
    o=smooth('带子',V,[(i*3+j,(i+1)*3+j,(i+1)*3+j+1,i*3+j+1) for i in range(len(P)-1) for j in(0,1)],silk,2);k=o.modifiers.new('s','SOLIDIFY');k.thickness=.0011;k.offset=1;return o
sx,sy=-2.634,2.163
strap([(sx+.004,sy+.004,.988),(sx-.022,sy+.030,.9855),(sx-.048,sy+.052,.9848),(sx-.070,sy+.060,.984),(-2.722,sy+.064,.9795),(-2.755,sy+.066,.972),(-2.786,sy+.066,.960),(-2.799,sy+.064,.925),(-2.803,sy+.061,.890)])
strap([(sx+.004,sy-.004,.988),(sx-.018,sy-.026,.9850),(sx-.046,sy-.036,.9845),(sx-.074,sy-.030,.983),(-2.735,sy-.016,.972),(-2.765,sy+.002,.9695),(-2.782,sy+.022,.966)])
AT=19.25
key(TIE,'rotation_euler',[(18,q(135-25)),(AT,q(135-25)),(AT+.20,q(135+4)),(AT+.34,q(135-1)),(AT+.62,q(135)),(AT+.74,q(136.2)),(AT+.92,q(135))],2)
key(TIE,'location',[(18,.9838),(AT,.9838),(AT+.11,.9905),(AT+.26,.9838),(AT+.66,.9838),(AT+.74,.9850),(AT+.86,.9838)],2)
for o in W_:
    k=o.data.shape_keys.key_blocks['歪']
    for t,v in((18,1),(AT,1),(AT+.24,.22),(AT+.62,.22),(AT+.86,0)):k.value=v;k.keyframe_insert('value',frame=1+t*30)
key(KN,'scale',[(18,1.18),(AT+.62,1.16),(AT+.84,1.)],0)

GX,GY,GZ=-2.668,2.046,.9836
def lathe(n,prof,mt,seg=56):
    V=[(r_*math.cos(2*math.pi*j/seg),r_*math.sin(2*math.pi*j/seg),z) for r_,z in prof for j in range(seg)];F=[(i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j) for i in range(len(prof)-1) for j in range(seg)]
    o=smooth(n,V,F,mt,1);o.location=(GX,GY,GZ);return o
def glass(n,ior):
    m=D.materials.new(n);m.use_nodes=True;g=m.node_tree;g.nodes.clear();b=g.nodes.new('ShaderNodeBsdfGlass');b.inputs['Roughness'].default_value=0;b.inputs['IOR'].default_value=ior;u=g.nodes.new('ShaderNodeOutputMaterial');g.links.new(b.outputs[0],u.inputs[0]);return m,g,b
gm,_,_=glass('水杯玻璃',1.5);lathe('水杯',[(.0004,.0002),(.026,.0002),(.0288,.0012),(.0297,.004),(.0325,.045),(.0335,.0835),(.0330,.0845),(.0322,.0835),(.0310,.045),(.0282,.013),(.026,.0112),(.0004,.0108)],gm)
wm,g,b=glass('杯里的水',1.333);tc=g.nodes.new('ShaderNodeTexCoord');sp=g.nodes.new('ShaderNodeSeparateXYZ');g.links.new(tc.outputs['Object'],sp.inputs[0]);x,y,z=[X(g,k) for k in sp.outputs];tm=val(g,'tm',[(0,0),(23,23)],'LINEAR')
rp=val(g,'rp',[(18,.02),(AT+.05,.02),(AT+.2,1),(AT+.8,.75),(21,.25),(23,.08)]);bp=g.nodes.new('ShaderNodeBump');bp.inputs['Distance'].default_value=.0012;bp.inputs['Strength'].default_value=1
hh=((x*x+y*y)**.5*900-tm*26).sin()*rp*z.step(.0278,.0284)+(x*300+tm*9).sin()*rp*.3*z.step(.0278,.0284);g.links.new(hh.k,bp.inputs['Height']);g.links.new(bp.outputs[0],b.inputs['Normal'])
b.inputs['Color'].default_value=(.93,.52,.14,1)
lathe('酒',[(.0004,.0110),(.0258,.0114),(.0281,.0132),(.0296,.0265),(.0299,.0292),(.0292,.0288),(.0004,.0286)],wm)

for n,ro,co in(('pr_latiao',.20,.9),('pr_shrimp',.22,.8),('pr_chili_oil',.05,1),('pr_bun',.30,.5),('pr_patty',.30,.6),('pr_cheddar',.25,.5)):
    m=D.materials.get(n)
    for b in(m.node_tree.nodes if m else()):
        if b.type=='BSDF_PRINCIPLED':
            i=b.inputs['Roughness']
            for l in list(i.links):m.node_tree.links.remove(l)
            i.default_value=ro;b.inputs['Coat Weight'].default_value=co;b.inputs['Coat Roughness'].default_value=.06
me=D.meshes.new('冷气');me.from_pydata([(x,y,z) for z in(.475,.80) for x,y in((2.06,-3.16),(2.66,-3.16),(2.66,-2.56),(2.06,-2.56))],[],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
o=D.objects.new('冷气',me);LINK(o);m=D.materials.new('冷气');me.materials.append(m);m.use_nodes=True;g=m.node_tree;g.nodes.clear();v=g.nodes.new('ShaderNodeVolumeScatter');u=g.nodes.new('ShaderNodeOutputMaterial');g.links.new(v.outputs[0],u.inputs['Volume']);v.inputs['Color'].default_value=(.86,.94,1,1);v.inputs['Anisotropy'].default_value=.45
gp=g.nodes.new('ShaderNodeNewGeometry');sp=g.nodes.new('ShaderNodeSeparateXYZ');g.links.new(gp.outputs['Position'],sp.inputs[0]);x,y,z=[X(g,k) for k in sp.outputs];tm=val(g,'tm',[(0,0),(23,23)],'LINEAR')
ax=x-2.35;ay=y+2.87;rd=(ax*ax+ay*ay)**.5;w=noise(g,vec(g,x+rd*.6,y,z*1.4-tm*.055),13,4)
g.links.new((w.step(.50,.72)*rd.step(.29,.12)*z.step(.74,.57)*3.2).k,v.inputs['Density'])
show(o,'A')

Z.hide('地毯');rr=random.Random(77);nr=np.random.default_rng(77)
RX0,RX1,RYC,TH=.03,3.74,2.60,.0045;A0,A1=0.,2*math.pi*7.35;PITCH=.0142
def roll(a_,x):
    r_=.024+PITCH*a_/(2*math.pi)+.0050*mn.noise((a_*.17,x*.5,1.))+.0018*mn.noise((a_*.55,x*1.3,1.))+.0009*mn.noise((a_*1.9,x*4.,5.));th=A1-a_-math.pi*.60
    y,z=r_*math.cos(th)*(1.10+.25*max(0,-math.sin(th))*r_),r_*math.sin(th)*.93;z=z*(1-.9*r_) if z<0 else z*.98
    if z<-.078:z=-.078+(z+.078)*.42
    return y,z
zmin=min(roll(A1-i*.05,.5)[1] for i in range(130))
def rug(a_,x,lift=0.):
    y,z=roll(a_,x);e=1e-2;y2,z2=roll(a_+e,x);ty,tz=y2-y,z2-z;l=math.hypot(ty,tz);n=(tz/l,-ty/l)
    if n[0]*y+n[1]*z<0:n=(-n[0],-n[1])
    return Vector((0,RYC+y-n[0]*lift,z-zmin+.0008-n[1]*lift)),Vector((0,-n[0],-n[1]))
def edge(a_):return RX0+.010*mn.noise((a_*.21,3.3,0))+.007*mn.noise((a_*.05,9.,0))+.0015*mn.noise((a_*6,1.,0))
NA,xs=760,[0,.004,.012,.03,.06]+[.1+.08*i for i in range(20)]+[1.9,2.4,3.0,3.70]
V=[]
for x in xs:
    for i in range(NA+1):
        a_=A0+(A1-A0)*(i/NA)**.62;p,_=rug(a_,x);V.append((edge(a_)+x,p.y,p.z))
F=[(i*(NA+1)+j,i*(NA+1)+j+1,(i+1)*(NA+1)+j+1,(i+1)*(NA+1)+j) for i in range(len(xs)-1) for j in range(NA)]
def wool(n,col,var,rough=.95):
    m=D.materials.new(n);m.use_nodes=True;g=m.node_tree;b=next(x for x in g.nodes if x.type=='BSDF_PRINCIPLED');b.inputs['Roughness'].default_value=rough;b.inputs['Sheen Weight'].default_value=.35;b.inputs['Specular IOR Level'].default_value=.15
    hi=g.nodes.new('ShaderNodeHairInfo');cr=g.nodes.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].color=(*[c*(1-var) for c in col],1);cr.color_ramp.elements[1].color=(*[min(1,c*(1+var*.5)) for c in col],1);g.links.new(hi.outputs['Random'],cr.inputs[0]);g.links.new(cr.outputs[0],b.inputs['Base Color']);return m
me=D.meshes.new('毯');me.from_pydata(V,[],F);uv=me.uv_layers.new(name='UV')
arc=[0.]
for i in range(NA):arc.append(arc[-1]+(Vector(V[i+1])-Vector(V[i])).length)
uv.data.foreach_set('uv',[c for f_ in me.polygons for vi in f_.vertices for c in (V[vi][0],arc[vi%(NA+1)])]);me.polygons.foreach_set('use_smooth',[True]*len(F))
bm=D.materials.new('毯背');bm.use_nodes=True;g=bm.node_tree;b=next(x for x in g.nodes if x.type=='BSDF_PRINCIPLED');b.inputs['Roughness'].default_value=.93;b.inputs['Specular IOR Level'].default_value=.2
tc=g.nodes.new('ShaderNodeUVMap');tc.uv_map='UV';sp=g.nodes.new('ShaderNodeSeparateXYZ');g.links.new(tc.outputs[0],sp.inputs[0]);u,v=X(g,sp.outputs[0]),X(g,sp.outputs[1]);w1=noise(g,vec(g,u,v,0),9,3)-.5;w2=noise(g,vec(g,u,v,3.),160,2)-.5;w3=noise(g,vec(g,u*.25,v,7.),30,4)-.5
u2=u+w1*.004;v2=v+w1*.003;kx=(u2*2*math.pi/.0052).sin();ky=(v2*2*math.pi/.0040).sin();kn=((kx*ky)*.5+.5)**.8;row=(ky*.5+.5)**.7;H=kn*.6+row*.4+w2*.7
bp=g.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=1;bp.inputs['Distance'].default_value=.0011;g.links.new(H.k,bp.inputs['Height']);g.links.new(bp.outputs[0],b.inputs['Normal'])
fr_=(((u-.62)*(1/.09))._m('ABSOLUTE').step(1.15,.95)*.55+((u-.86)*(1/.02))._m('ABSOLUTE').step(1.2,.9)*.7)
k_=(H*.42+.42+w1*.5+w3*.35).max(.08);cr=g.nodes.new('ShaderNodeCombineColor')
for i,(a_,b_) in enumerate(((.50,.28),(.455,.22),(.375,.16))):g.links.new((k_*(fr_*(b_-a_)+a_)).k,cr.inputs[i])
g.links.new(cr.outputs[0],b.inputs['Base Color']);me.materials.append(bm);PILE=wool('毯绒',(.62,.54,.42),.45);me.materials.append(PILE)
o=D.objects.new('毯卷',me);LINK(o);k=o.modifiers.new('s','SOLIDIFY');k.thickness=TH;k.offset=-1;k.material_offset=0;RUG=[o]
def strands(n,roots,mt,rad):
    c=D.hair_curves.new(n);c.add_curves([len(p) for p in roots]);P=np.array([q_ for p in roots for q_ in p],dtype='f4')
    c.attributes['position'].data.foreach_set('vector',P.ravel());at=c.attributes.get('radius') or c.attributes.new('radius','FLOAT','POINT');at.data.foreach_set('value',np.concatenate([np.linspace(rad,rad*.45,len(p)) for p in roots]).astype('f4'))
    c.materials.append(mt);o=D.objects.new(n,c);LINK(o);RUG.append(o)
ST=[]
for _ in range(52000):
    if rr.random()<.86:a_=A0+(A1-A0)*rr.random()**.62;x=.055*rr.random()**1.6
    else:a_=A1-rr.random()*.22;x=1.75*rr.random()**1.2
    p,n_=rug(a_,x,TH);p.x=edge(a_)+x;h=.0078*(.75+.4*rr.random())*(1. if a_>5 else .7);l=Vector((rr.gauss(-.25 if x<.02 else 0,.28),rr.gauss(0,.25),rr.gauss(0,.25)));ST.append((p,p+n_*h*.55+l*h*.25,p+n_*h*.95+l*h*.8))
strands('毯绒_丝',ST,PILE,.00042)
FR=[];x=RX0+.006
while x<2.3:
    p,n_=rug(A1,x);out=Vector((0,-1,0));ln=.062*rr.uniform(.8,1.12);sw=rr.gauss(0,.016);sk=rr.gauss(0,.35);tw=rr.uniform(0,6)
    for _ in range(26 if x<1.3 else 12):
        a_=rr.uniform(0,6.28);d_=.0017*math.sqrt(rr.random());j=(math.cos(a_)*d_,math.sin(a_)*d_);sp_=rr.gauss(0,.006);pts=[]
        for i in range(9):
            t=i/8;kn_=1-.45*math.exp(-((t-.13)/.05)**2);fl=1+1.9*t*t;z=max(.0007+abs(j[1])*.6+.0004*rr.random(),p.z*(1-t*2.6)+abs(j[1]));pts.append(Vector((x+sw*t*t+sk*.02*math.sin(t*4+tw)*t+j[0]*kn_*fl+sp_*t*t,p.y-ln*t+.002*math.sin(t*7+a_)*t,z+j[1]*kn_*.4)))
        FR.append(pts)
    x+=rr.uniform(.0085,.0125)
strands('流苏',FR,wool('流苏',(.66,.58,.45),.35),.00030)
for o in RUG:show(o,'B',False)

SHOTS=dict(
A=[(1,(2.715,-3.395,.715),(2.345,-3.075,.512),48,(2.36,-3.15,.49)),(60,(2.655,-3.415,.690),(2.345,-3.060,.515),49,(2.36,-3.15,.49)),(105,(2.610,-3.425,.675),(2.350,-3.035,.522),50,(2.40,-3.00,.56))],
B=[(106,(-.640,1.600,.215),(.280,2.560,.165),50,(.06,2.50,.18)),(170,(-.545,1.740,.235),(.360,2.600,.175),51,(.10,2.52,.18))],
C=[(171,(3.300,-.260,.400),(4.270,-.330,.070),68,(4.26,-.30,.05)),(205,(3.310,-.170,.402),(4.225,-.120,.078),69,(4.16,-.02,.06)),(240,(3.325,-.060,.400),(4.180,.020,.082),70,(4.145,.06,.08)),(275,(3.345,-.025,.394),(4.172,.032,.084),71,(4.145,.06,.08))],
D=[(276,(3.330,.640,.560),(4.940,.470,.000),50,(5.30,.45,.0)),(367,(3.430,.590,.535),(5.000,.430,.000),50,(5.30,.45,.0))],
E=[(368,(1.640,-1.700,1.110),(-.480,1.300,2.960),54,(.35,-.45,2.35)),(395,(1.600,-1.650,1.122),(-.500,1.320,2.965),54,(.10,.10,2.5)),(420,(1.545,-1.590,1.138),(-.540,1.360,2.970),55,(-.55,1.40,3.05)),(468,(1.420,-1.450,1.175),(-.640,1.430,2.975),56,(-.60,1.45,3.05))],
F=[(469,(-3.500,.780,1.245),(-2.500,2.170,.880),45,(-2.60,1.94,.85)),(537,(-3.600,.875,1.215),(-2.590,2.180,.875),46,(-2.62,1.94,.85))],
G=[(538,(-2.300,2.600,1.130),(-2.620,2.365,1.035),42,(-2.58,2.36,1.05)),(558,(-2.330,2.505,1.175),(-2.632,2.185,1.002),46,(-2.63,2.165,.99)),(580,(-2.340,2.455,1.195),(-2.636,2.150,.996),49,(-2.63,2.163,.99)),(655,(-2.335,2.415,1.190),(-2.634,2.142,.994),51,(-2.63,2.163,.99)),(690,(-2.235,2.365,1.060),(-2.365,2.155,.905),44,(-2.36,2.16,.906))])
STOP=dict(A=5.6,B=4.,C=8.,D=2.8,E=3.2,F=4.,G=9.)
def camera():
    d=D.cameras.new('CAM25');o=D.objects.new('CAM25',d);LINK(o);s.camera=o;d.sensor_width=36;d.clip_start=.004;d.clip_end=6000;d.dof.use_dof=True;d.dof.aperture_ratio=1.33;o.rotation_mode='QUATERNION';q0=None
    for S in ORD:
        ks=SHOTS[S];ts=[k[0] for k in ks];V=[[Vector(k[i]) for k in ks] for i in(1,2,4)];L=[Vector((k[3],0,0)) for k in ks];a,b=CUT[S],END[S];d.dof.aperture_fstop=STOP[S]
        for t in(a-.49,b+.49):d.dof.keyframe_insert('aperture_fstop',frame=t)
        for fr in range(a,b+1):
            p,l,fo=[Z._cr(v,ts,fr) for v in V];ln=Z._cr(L,ts,fr).x;t=fr/30;n=lambda r,k:mn.noise((t*r+7.1*k,k*3.7,ORD.index(S)*5.3))
            dist=(l-p).length;p=p+Vector((n(.45,1),n(.45,2),n(.6,3)))*.0035*min(1,dist);k=.0016*50/ln
            Q=(l-p).to_track_quat('-Z','Y')@Quaternion((1,0,0),n(.8,4)*k)@Quaternion((0,1,0),n(.7,5)*k)@Quaternion((0,0,1),n(.4,6)*k*1.5)
            if q0 and Q.dot(q0)<0:Q.negate()
            q0=Q.copy();o.location=p;o.rotation_quaternion=Q;d.lens=ln;d.dof.focus_distance=max(.05,(fo-p).dot(Q@Vector((0,0,-1))))
            for g_ in((fr-.49,fr) if fr==a else (fr,fr+.49) if fr==b else (fr,)):
                o.keyframe_insert('location',frame=g_);o.keyframe_insert('rotation_quaternion',frame=g_);d.keyframe_insert('lens',frame=g_);d.dof.keyframe_insert('focus_distance',frame=g_)
    for x in(o,d):
        for fc in curves(x):
            for k in fc.keyframe_points:k.interpolation='LINEAR'
    return o
cam=camera()

q=math.radians

def spot(n,loc,to,ang,power,col,rad=.05,blend=.8):
    l=D.lights.new(n,'SPOT');l.color=col;l.shadow_soft_size=rad;l.spot_size=q(ang);l.spot_blend=blend;o=D.objects.new(n,l);LINK(o);o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;per_shot(l,'energy',power);return o
spot('A_主光',(1.42,-2.86,1.12),(2.36,-3.08,.49),44,dict(A=30),(1,.62,.30),.07,1.)
LB=[(106,30),(124,30),(134,13),(170,12.5)]
spot('B_落地灯',(-.72,3.10,1.10),(.10,2.50,.10),75,dict(B=LB),(1,.62,.30),.08,1.)
area('C_逆光',(5.7,-.95,.95),(4.25,-.15,.05),.22,dict(C=8),(1,.66,.36))
area('C_纸光',(3.35,1.35,.60),(4.15,.05,.08),.18,dict(C=.8),(1,.74,.46))
area('F_窗光',(-4.35,1.55,1.75),(-2.7,2.3,.80),.9,dict(F=5.0),(.52,.70,1),1.5);WN=D.objects['F_窗光'];wc=D.collections.new('只照钢琴');wc.children.link(D.collections['钢琴']);WN.light_linking.receiver_collection=wc;area('F_窗光_余',(-4.35,1.55,1.75),(-2.7,2.3,.80),.9,dict(F=.7),(.52,.70,1),1.5)
area('F_弧边',(-1.05,3.30,1.30),(-2.0,2.2,.97),1.3,dict(F=1.6),(.55,.72,1),.10)
area('F_谱子',(-3.15,3.15,1.55),(-2.62,2.75,1.12),.10,dict(F=.55),(1,.66,.36))
area('F_墙',(-1.0,2.95,.50),(-1.6,3.48,1.3),.3,dict(F=.7),(1,.64,.36))
area('G_轮廓光',(-3.15,2.75,1.55),(-2.63,2.16,.99),.14,dict(G=1.5),(1,.66,.36))
area('G_顶光',(-2.85,1.55,1.75),(-2.63,2.16,.99),.10,dict(G=.35),(.80,.92,.85))

C_=Vector(SHOTS['G'][3][1]);P_=Vector((-2.634,2.150,.984));dv=P_-C_;hz=math.hypot(dv.x,dv.y);M_=P_+Vector((dv.x,dv.y,-dv.z))/hz*.90;RT=Vector((dv.y,-dv.x,0))/hz;yaw=math.atan2(RT.y,RT.x)
WD=.36
d1=drape('G_墨绿',drape_mat('G_墨绿',(.020,.100,.060),.85,.8,WD),WD,1.15,5.5,.022,5);d2=drape('G_暖白',drape_mat('G_暖白',(.80,.74,.64),.55,.2,WD),WD,1.15,1.4,.012,9)
for o,ks in((d1,[(17.9,.95),(18.5,.52),(19.1,.20),(20.6,.185),(21.7,.150),(23,.146)]),(d2,[(20.3,-1.0),(21.0,-.42),(21.75,-.150),(23,-.146)])):
    o.rotation_euler=(0,0,yaw);b0=M_-Vector((0,0,.60))
    for t,x in ks:o.location=b0+RT*x;o.keyframe_insert('location',frame=f(t))
    for fc in curves(o):
        if fc.data_path=='location':
            for k in fc.keyframe_points:k.interpolation='BEZIER';k.handle_left_type=k.handle_right_type='AUTO_CLAMPED'
LG=M_+Vector((-dv.x,-dv.y,0))/hz*.45+RT*.85+Vector((0,0,.45));LW=M_+Vector((-dv.x,-dv.y,0))/hz*.6-RT*.7+Vector((0,0,.5))
g1=area('G_墨绿灯',LG,M_,.18,dict(G=70),(1,.95,.85));g2=area('G_暖白灯',LW,M_,.25,dict(G=15),(1,.80,.58));only(g1,[d1],'只照墨绿布');only(g2,[d2],'只照暖白布')

o,_,_,_=lamp('琴肚子里的光',(-2.20,2.25,.899),'POINT',1,(1,.66,.34),.003);per_shot(o.data,'energy',dict(G=[(538,.02),(645,.02),(684,.42),(690,.45)]))

import look
look.wear(.8,skip=('pn_lacquer_worn','红绸','墨绿丝绒','G_','通知','墨水','蜡笔','信头','黑真丝','sh_','冷气','毯','流苏'))
for l in list(D.materials['pn_lacquer_worn'].node_tree.links):
    if l.to_socket.name in('Normal','Coat Normal') and l.to_node.type=='BSDF_PRINCIPLED':D.materials['pn_lacquer_worn'].node_tree.links.remove(l)
b=next(x for x in D.materials['pn_lacquer_worn'].node_tree.nodes if x.type=='BSDF_PRINCIPLED');[D.materials['pn_lacquer_worn'].node_tree.links.remove(l) for l in list(b.inputs['Roughness'].links)];b.inputs['Roughness'].default_value=.05
g=D.materials['pn_lacquer_worn'].node_tree;tc=g.nodes.new('ShaderNodeNewGeometry');z=g.nodes.new('ShaderNodeTexNoise');z.inputs['Scale'].default_value=4.5;z.inputs['Detail'].default_value=0;g.links.new(tc.outputs['Position'],z.inputs['Vector']);u=g.nodes.new('ShaderNodeBump');u.inputs['Strength'].default_value=1;u.inputs['Distance'].default_value=.0013;g.links.new(z.outputs[0],u.inputs['Height']);g.links.new(u.outputs[0],b.inputs['Normal'])
m=D.materials['rm_白大理石'];g=m.node_tree
for b in[x for x in g.nodes if x.type=='BSDF_PRINCIPLED']:
    b.inputs['Coat Weight'].default_value=0;r=b.inputs['Roughness']
    if r.is_linked:n=g.nodes.new('ShaderNodeMath');n.operation='ADD';n.inputs[1].default_value=.09;g.links.new(r.links[0].from_socket,n.inputs[0]);g.links.new(n.outputs[0],r)
    else:r.default_value=.19

Z.say('25-15_vic');Z.say('25-15_him')
Z.finish(cam)
