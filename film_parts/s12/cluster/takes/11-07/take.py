import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(H,'..','..','lib')); import st139 as S, text3d as T, look, props139 as PROPS
import bpy,math,random
from mathutils import Vector,Euler,Matrix,Quaternion
FR=510;O=bpy.data.objects;SC=bpy.context.scene;R=random.Random(1107)
cam=S.begin(FR,exposure=.9,lens=30);S.state(11,rear=0,roses='ROSES_FULL')
import hero11 as HE;HE.casket();rr=HE.roses('TILTED');import roses as RO;bpy.context.view_layer.update()
for c in('杂货店','灯_杂货店','丰田_撞后','丰田_碎窗','方向盘','仪表台','座椅','外后视镜镜面'):S.hide(c)
lin=lambda a,b,t:a+(b-a)*t
sm=lambda t:(lambda u:u*u*(3-2*u))(max(0,min(1,t)))
def visible(o,a,b):
    """render script"""
    for f,h in((1,a>1),(a,False),(b,True)):
        o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
    S.linear(o,True)

dg=bpy.context.evaluated_depsgraph_get()
LF,LH=O['LID_FOOT_SHELL'],O['LID_HEAD_SHELL']
def lid(x,y):
    """render script"""
    e=(LF if y>2.69 else LH).evaluated_get(dg);M=e.matrix_world;I=M.inverted();h=e.ray_cast(I@Vector((x,y,2.5)),I.to_3x3()@Vector((0,0,-1)))
    return (M@h[1],(M.to_3x3()@h[2]).normalized()) if h[0] else (Vector((x,y,1.26)),Vector((0,0,1)))

door=O['DOOR_REAR.001']
import bmesh
dme=door.data=door.data.copy();dM=door.matrix_world.copy();ci=[i for i,m in enumerate(dme.materials) if m and m.name.startswith('H_chrome')]
bm=bmesh.new();bm.from_mesh(dme);bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index in ci and abs((dM@f.calc_center_median()).x+3.35)<.13],context='FACES');bm.to_mesh(dme);bm.free()
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();de=door.evaluated_get(dg);dI=dM.inverted()
from mathutils import noise as NZ
gx,gz=190,120;gv={};SV=[];SF=[]
for j in range(gz+1):
    for i in range(gx+1):
        x=lin(-4.0,-2.7,i/gx);z=lin(.80,1.62,j/gz);h=de.ray_cast(dI@Vector((x,5.5,z)),dI.to_3x3()@Vector((0,-1,0)))
        if not h[0]:continue
        p=dM@h[1];nn=(dM.to_3x3()@h[2]).normalized();a=NZ.noise((x*3.1,z*4.6,2.))+.5*NZ.noise((x*9,z*11,5.))+.25*NZ.noise((x*27,z*27,7.))
        t=a*.50-.40+max(0,nn.z-.25)*.9+max(0,.5+1.5*NZ.noise((x*5.5,3.1,9.)))*(.42*math.exp(-((z-1.122-.012*NZ.noise((x*9,1.,2.)))/.020)**2)+.22*math.exp(-((z-1.365)/.018)**2)+.20*math.exp(-((z-.86)/.03)**2))+.05*NZ.noise((x*70,z*70,1.))
        if t>-.12:gv[i,j]=len(SV);SV.append(dI@(p+nn*max(-.004,.017*math.tanh(t*2.6)*(.75+.6*NZ.noise((x*45,z*45,3.))))))
for (i,j),a in gv.items():
    q=[gv.get(k) for k in((i,j),(i+1,j),(i+1,j+1),(i,j+1))]
    if None not in q:SF.append(q)
def door_hit(x,z):
    h=de.ray_cast(dI@Vector((x,5.5,z)),dI.to_3x3()@Vector((0,-1,0)));return h if h[0] else None
WB=[]
for i in range(5200):
    h=door_hit(R.uniform(-4.04,-3.35),R.uniform(.86,1.45))
    if h:WB.append((h[1],h[2],R.choice((.0009,.0011,.0014,.0018,.0025,.0036,.0046)),R.uniform(.4,.65)))
stuck=S.mesh('后门粘雪',SV,SF,bpy.data.materials['雪'],True,door)
for f,a in((1,0),(17,0),(19,-1.6),(23,-2.2),(38,-34),(55,-80),(66,-97),(74,-94.2),(84,-95)):
    door.rotation_euler.z=math.radians(a);door.keyframe_insert('rotation_euler',index=2,frame=f)
def lum(o,ks):
    for f,v in ks:o.data.energy=v;o.data.keyframe_insert('energy',frame=f)
dome=O['灯_后厢'];dome.location.y=1.85;dome.data.size=.35;lum(dome,((1,2),(17,2),(21,20),(150,20),(230,14),(290,5),(380,4),(420,4),(510,4)))
back=S.light('热气逆光','SPOT',(-3.38,2.85,1.74),0,(1,.56,.24),.10,look=(-3.5,5.4,1.55),angle=95,blend=.8);back.visible_camera=False;back.visible_glossy=False
lum(back,((1,0),(18,0),(26,55),(90,50),(120,30),(165,0)))

mw=lambda o:o.matrix_world.translation
for o in list(rr.children):
    q=mw(o)
    if not o.name.startswith('BASE') and -3.36<q.x and 3.02<q.y:o.hide_render=o.hide_viewport=True
RO.roses_shake(rr,1,FR,amp=.25,hz=9)
heads=sorted((o for o in rr.children if o.name.startswith('ROSE_') and not o.hide_render and -3.60<mw(o).x<-3.37),key=lambda o:-mw(o).y)
three=[]
for o in heads:
    if all((mw(o)-mw(q)).length>.055 for q in three):three.append(o)
    if len(three)==3:break
for i,o in enumerate(three):
    n=RO.rose_take(rr,o);n.animation_data_clear();n.name=f'扶正的玫瑰{i}';n.rotation_mode='QUATERNION';M1=n.matrix_world.copy();q1=M1.to_quaternion();p1=M1.translation.copy();piv=p1-q1@Vector((0,0,.035))
    def pose_(u):
        a=Quaternion(Vector((-1,(-.35,.25,.5)[i],0)).normalized(),math.radians((78,66,84)[i])*u);p=piv+a@(p1-piv);l_=lid(p.x,min(p.y,3.6))[0].z+.030;p.z=max(p.z,l_ if u>.3 else p.z);return p,a@q1
    f0=186+i*12
    for f,u in((1,1.),(f0,1.),(f0+7,.86),(f0+17,.12),(f0+22,-.07),(f0+29,.02),(f0+36,0.)):
        p,q=pose_(u);n.location=p;n.rotation_quaternion=q;n.keyframe_insert('location',frame=f);n.keyframe_insert('rotation_quaternion',frame=f)
print('ROSES',[(o.name,tuple(round(v,3) for v in mw(o))) for o in three])
fr=O['FRAME_ROOT'];fr.rotation_mode='XYZ';fr.location=(.185,2.50,1.332);fr.rotation_euler=(0,math.radians(9),math.pi+.16)
S.hide('FRAME_GLASS',False)
hl=S.light('顶棚返光','AREA',(-3.35,2.75,1.70),0,(1,.70,.42),.7,look=(-3.35,2.751,3));hl.visible_camera=False;hl.visible_glossy=False;lum(hl,((1,0),(18,0),(24,2.),(230,2.),(300,2.2),(FR,2.)))
fl=S.light('花光','AREA',(-3.78,2.90,1.80),0,(1,.80,.58),.14,look=(-3.42,3.2,1.42));fl.visible_camera=False;lum(fl,((1,0),(18,0),(24,3.5),(240,3.5),(300,1.2),(FR,.8)))

def nodes(m):
    m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();return nt
class G:
    """render script"""
    def __init__(s,nt):s.nt=nt
    def n(s,t):return s.nt.nodes.new(t)
    def m(s,op,a,b=0.,c=0.,clamp=False):
        q=s.n('ShaderNodeMath');q.operation=op;q.use_clamp=clamp
        for i,v in enumerate((a,b,c)):
            if isinstance(v,(int,float)):q.inputs[i].default_value=v
            else:s.nt.links.new(v,q.inputs[i])
        return q.outputs[0]
    def ss(s,v,a,b):
        q=s.n('ShaderNodeMapRange');q.interpolation_type='SMOOTHSTEP';s.nt.links.new(v,q.inputs[0]);q.inputs[1].default_value=a;q.inputs[2].default_value=b;return q.outputs[0]
    def val(s,ks,lin_=False):
        q=s.n('ShaderNodeValue')
        for f,v in ks:q.outputs[0].default_value=v;q.outputs[0].keyframe_insert('default_value',frame=f)
        return q.outputs[0]
    def noise(s,vec,scale,w,det=4,rough=.55,dist=0):
        q=s.n('ShaderNodeTexNoise');q.noise_dimensions='4D';s.nt.links.new(vec,q.inputs['Vector']);s.nt.links.new(w,q.inputs['W']);q.inputs['Scale'].default_value=scale;q.inputs['Detail'].default_value=det;q.inputs['Roughness'].default_value=rough;q.inputs['Distortion'].default_value=dist;return q.outputs[0]
def box(name,lo,hi,m):
    x0,y0,z0=lo;x1,y1,z1=hi;V=[(x,y,z) for z in(z0,z1) for y in(y0,y1) for x in(x0,x1)]
    o=S.mesh(name,V,[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)],m);o.visible_shadow=True;return o
def vapour(name,lo,hi,build,color=(.95,.93,.9),aniso=.45):
    m=bpy.data.materials.new(name);nt=nodes(m);g=G(nt);geo=g.n('ShaderNodeNewGeometry');sp=g.n('ShaderNodeSeparateXYZ');nt.links.new(geo.outputs['Position'],sp.inputs[0])
    d=build(g,geo.outputs['Position'],*sp.outputs);v=g.n('ShaderNodeVolumePrincipled');v.inputs['Color'].default_value=(*color,1);v.inputs['Anisotropy'].default_value=aniso;nt.links.new(d,v.inputs['Density'])
    o=g.n('ShaderNodeOutputMaterial');nt.links.new(v.outputs[0],o.inputs['Volume']);return box(name,lo,hi,m)
def shift(g,pos,ks):
    a=g.n('ShaderNodeVectorMath');a.operation='SUBTRACT';g.nt.links.new(pos,a.inputs[0])
    for f,v in ks:a.inputs[1].default_value=v;a.inputs[1].keyframe_insert('default_value',frame=f)
    return a.outputs[0]
def roll(g,pos,x,y,z):
    d=g.m('SUBTRACT',y,4.02)
    front=g.val(((1,-.7),(24,-.6),(40,.45),(62,1.25),(90,2.2),(150,3.2)))
    dens=g.val(((1,0),(22,0),(30,2.6),(60,1.15),(90,.9),(120,1.2),(150,.25),(175,0)))
    w=g.val(((1,0),(180,2.6)))
    p=shift(g,pos,((1,(0,0,0)),(24,(0,0,0)),(70,(0,1.0,.22)),(180,(0,2.1,.75))))
    n1=g.m('SUBTRACT',g.noise(p,2.3,w,5,.6,.6),.5);n2=g.m('SUBTRACT',g.noise(p,7.5,w,3,.6),.5)
    n=g.m('ADD',g.m('MULTIPLY',n1,1.5),g.m('MULTIPLY',n2,.55))
    a=g.ss(g.m('ADD',g.m('SUBTRACT',front,d),n),-.05,.35)
    hc=g.m('MULTIPLY_ADD',d,.22,1.38);th=g.m('MULTIPLY_ADD',d,.24,.50)
    zz=g.m('DIVIDE',g.m('ABSOLUTE',g.m('SUBTRACT',z,hc)),th);b=g.ss(g.m('ADD',g.m('SUBTRACT',1,zz),n),0,.45)
    xx=g.m('DIVIDE',g.m('ABSOLUTE',g.m('ADD',x,3.42)),g.m('MULTIPLY_ADD',d,.34,.62));c=g.ss(g.m('ADD',g.m('SUBTRACT',1,xx),n),0,.45)
    wisps=g.ss(n1,-.07,.13)
    return g.m('MULTIPLY',g.m('MULTIPLY',g.m('MULTIPLY',a,b),g.m('MULTIPLY',c,wisps)),dens)
v1=vapour('热气',(-4.9,3.75,.55),(-1.9,7.2,2.75),roll);visible(v1,20,176)
def exhaust(g,pos,x,y,z):
    w=g.val(((1,0),(120,3.2)));p=shift(g,pos,((1,(0,0,0)),(120,(-.5,2.2,1.9))))
    for fc in S.curves(g.nt):
        for k in fc.keyframe_points:k.interpolation='LINEAR'
    n=g.m('SUBTRACT',g.noise(p,4.5,w,4,.6,.5),.5);d=g.m('SUBTRACT',y,4.25)
    hc=g.m('MULTIPLY_ADD',d,.42,.30);th=g.m('MULTIPLY_ADD',d,.36,.10);dx=g.m('ADD',x,g.m('MULTIPLY_ADD',d,.35,3.95))
    r=g.m('SQRT',g.m('ADD',g.m('POWER',g.m('SUBTRACT',z,hc),2),g.m('POWER',dx,2)));b=g.ss(g.m('ADD',g.m('SUBTRACT',1,g.m('DIVIDE',r,th)),g.m('MULTIPLY',n,2.2)),0,.6)
    return g.m('MULTIPLY',g.m('MULTIPLY',b,g.ss(d,0,.06)),g.m('DIVIDE',2.2,g.m('MULTIPLY_ADD',g.m('MAXIMUM',d,0),3.5,.5)))
v2=vapour('尾气',(-5.3,4.2,.12),(-3.3,6.2,1.5),exhaust,(.9,.9,.92),.3);visible(v2,1,110)
SC.cycles.volume_step_rate=2.;SC.cycles.volume_max_steps=128

m=bpy.data.materials.new('镜头雾');nt=nodes(m);g=G(nt);tc=g.n('ShaderNodeTexCoord');sp=g.n('ShaderNodeSeparateXYZ');nt.links.new(tc.outputs['Object'],sp.inputs[0])
r=g.m('SQRT',g.m('ADD',g.m('POWER',sp.outputs[0],2),g.m('POWER',g.m('MULTIPLY',sp.outputs[1],1.5),2)))
lv=g.val(((1,-.9),(50,-.9),(64,.35),(74,.5),(90,.05),(125,-.55),(140,-.9)))
wv=g.val(((1,0),(150,.6)));n=g.m('SUBTRACT',g.noise(tc.outputs['Object'],1.6,wv,5,.6),.5)
a=g.m('MULTIPLY',g.ss(g.m('ADD',g.m('ADD',lv,g.m('MULTIPLY',r,.55)),g.m('MULTIPLY',n,.7)),0,1.1),.42)
em=g.n('ShaderNodeEmission');em.inputs[0].default_value=(1,.60,.32,1)
for f,v in((1,.05),(55,.12),(72,.17),(110,.08)):em.inputs[1].default_value=v;em.inputs[1].keyframe_insert('default_value',frame=f)
tr=g.n('ShaderNodeBsdfTransparent');mx=g.n('ShaderNodeMixShader');out=g.n('ShaderNodeOutputMaterial')
nt.links.new(a,mx.inputs[0]);nt.links.new(tr.outputs[0],mx.inputs[1]);nt.links.new(em.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],out.inputs[0])
fog=S.mesh('镜头雾',[(-1,-.6,0),(1,-.6,0),(1,.6,0),(-1,.6,0)],[(0,1,2,3)],m,parent=cam);fog.scale=(.03,.03,.03);fog.location=(0,0,-.03)
for k in('visible_diffuse','visible_glossy','visible_shadow','visible_transmission','visible_volume_scatter'):setattr(fog,k,False)
visible(fog,50,141)

water=next((m for m in bpy.data.materials if m.name.startswith('S16_water')),None) or S.mat('water',(1,1,1),0.,Transmission_Weight=1.,IOR=1.333)
def dome_mesh(parts,name,mt=None,seg=8,rings=3):
    """render script"""
    V=[];F=[]
    for p,n,rad,hh in parts:
        q=Vector(n).to_track_quat('Z','Y');b=len(V)
        for i in range(rings):
            a=i/rings*math.pi/2
            for k in range(seg):
                t=2*math.pi*k/seg;V.append(Vector(p)+q@Vector((math.cos(t)*math.cos(a)*rad,math.sin(t)*math.cos(a)*rad,math.sin(a)*rad*hh-.0002)))
        V.append(Vector(p)+q@Vector((0,0,rad*hh)))
        for i in range(rings-1):
            for k in range(seg):F.append((b+i*seg+k,b+i*seg+(k+1)%seg,b+(i+1)*seg+(k+1)%seg,b+(i+1)*seg+k))
        for k in range(seg):F.append((b+(rings-1)*seg+k,b+(rings-1)*seg+(k+1)%seg,len(V)-1))
    return S.mesh(name,V,F,mt or water,True)
bod=O['BODY.001'].evaluated_get(dg);BM=bod.matrix_world;BI=BM.inverted()
def bumper(x,z):
    h=bod.ray_cast(BI@Vector((x,5.2,z)),BI.to_3x3()@Vector((0,-1,0)));return (BM@h[1],(BM.to_3x3()@h[2]).normalized()) if h[0] else None
B=[]
for i in range(420):
    h=bumper(R.uniform(-4.15,-2.65),R.uniform(.45,.74))
    if h and h[0].y>4.0:B.append((h[0],h[1],R.choice((.0016,.002,.003,.0042)),.6))
for i in range(160):
    B.append((Vector((R.uniform(-3.88,-2.82),R.uniform(4.04,4.125),.7415)),(0,0,1),R.uniform(.0015,.005),.5))
bd=dome_mesh(B,'保险杠水珠')
bd.scale=(1,1,1);visible(bd,46,300)
for i in range(26):
    x=R.uniform(-3.95,-2.8);z0=R.uniform(.62,.73);f0=R.uniform(44,120);o=dome_mesh([((0,0,0),(0,1,0),.0035,.7)],'淌水');ok=False
    for k in range(6):
        h=bumper(x+.002*math.sin(k*2.1+i),z0-.035*k-.006*k*k)
        if not h or h[0].y<4.0:break
        o.location=h[0];o.keyframe_insert('location',frame=f0+k*11);ok=True
    if ok:visible(o,max(2,int(f0)),260)
print('WB',len(WB),WB[:2]);wb=dome_mesh(WB,'漆面水珠',None,8,3);wb.parent=door
WB=[]
for i in range(900):
    x=R.uniform(-4.30,-3.9);z=R.uniform(.72,1.6);h=bod.ray_cast(BI@Vector((x-.25,5.5,z)),(BI.to_3x3()@Vector((.18,-1,0))).normalized())
    if h[0]:
        q=BM@h[1]
        if q.y>3.7:WB.append((q,(BM.to_3x3()@h[2]).normalized(),R.choice((.0008,.0011,.0015,.0022,.0032)),R.uniform(.4,.65)))
dome_mesh(WB,'车尾水珠',None,8,3)
flake=S.mat('雪片',(.9,.92,.95),.8)
for i in range(150):
    x=R.uniform(-4.75,-3.55);y=R.uniform(4.45,5.45);f0=R.uniform(-60,100);v_=R.uniform(.75,1.15);rad=R.choice((.0016,.0022,.003,.0042));a=dome_mesh([((0,0,0),(0,0,1),rad,.7),((0,0,0),(.5,.3,-1),rad*.9,.6)],'近雪',flake,6,2);ph=R.uniform(0,6);n_=9
    for k in range(n_+1):
        t=k*.22;a.location=(x+.05*math.sin(ph+t*2.6)+.10*t,y+.04*math.cos(ph+t*2.1),2.0-v_*t);a.rotation_euler=(ph+t*2,t*3,0);a.keyframe_insert('location',frame=f0+k*6.6);a.keyframe_insert('rotation_euler',frame=f0+k*6.6)
    S.linear(a);visible(a,max(1,int(f0)),max(2,min(125,int(f0+n_*6.6))))
for i in range(46):
    x=R.uniform(-3.95,-2.75);y=R.uniform(4.2,5.0);f0=R.uniform(34,150);z=R.uniform(2.3,2.6);zz=R.uniform(1.25,1.75);dx=R.uniform(-.12,.12);t1=26;t2=9;rad=R.uniform(.0035,.006)
    a=dome_mesh([((0,0,0),(0,0,1),rad,.6),((0,0,0),(.4,.2,-1),rad,.5)],'雪片',flake,6,2);b=dome_mesh([((0,0,0),(0,0,1),rad*.55,1.7),((0,0,0),(0,0,-1),rad*.55,1)],'雪化水',water,8,3)
    for f,p in((f0,(x,y,z)),(f0+t1,(x+dx,y+.06,zz))):a.location=p;a.keyframe_insert('location',frame=f)
    S.linear(a);visible(a,max(2,int(f0)),int(f0+t1))
    for k in range(5):
        t=t2*k/4;b.location=(x+dx,y+.06,zz-1.1*t/30-4.9*(t/30)**2-.0);b.keyframe_insert('location',frame=f0+t1+t)
    S.linear(b);visible(b,int(f0+t1),int(f0+t1+t2))
for n in[k for k in('DROPS_HEAD','DROPS_FOOT') if k in O and not O[k].hide_render]:
    o=O[n]
    if o.data.users>1:o.data=o.data.copy()
    o.shape_key_add(name='Basis');k=o.shape_key_add(name='干')
    for v in k.data:v.co.z-=.006
    S.key(k,'value',[(1,1.),(100,1.),(300,0.)])

for i,(x0,y0,f0,path) in enumerate(((-3.44,3.30,214,((-3.40,3.40),(-3.396,3.435),(-3.393,3.452),(-3.392,3.458))),(-3.36,3.28,223,((-3.17,3.43),(-3.146,3.50),(-3.136,3.53),(-3.133,3.538))))):
    o=O.new(f'花瓣{i}',O[('PETAL_03','PETAL_08')[i]].data);SC.collection.objects.link(o);o.rotation_mode='QUATERNION';P=[];p1,n1=lid(*path[0])
    for k in range(6):
        t=k/6;P.append((f0+k*3.2,Vector((lin(x0,path[0][0],t)+.022*math.sin(t*7),lin(y0,path[0][1],t),lin(1.56,p1.z,t))),Euler((1.1*math.sin(t*6+i),.9*math.cos(t*5),t*3)).to_quaternion()))
    for k,(x,y) in enumerate(path):
        p,nn=lid(x,y);P.append((f0+19+(0,16,42,95)[k],p+nn*.0008,nn.to_track_quat('Z','Y')@Euler((0,0,2.6+i+k*.22)).to_quaternion()))
    pq=None
    for f,p,q in P:
        if pq and q.dot(pq)<0:q.negate()
        pq=q;o.location=p;o.rotation_quaternion=q;o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f)
    visible(o,f0,FR+2)
for o in bpy.data.collections['HERO_petals'].objects:o.hide_render=True

XC=-3.565;RB=.0046;EDGE=Vector((XC,3.7045,1.247))
ros=PROPS._load('rosary');RM={m.name:m for m in bpy.data.materials if m.name.startswith('ROSARY')};cord=RM['ROSARY_CORD']
BMS=sorted({o.data for o in ros.objects if o.name.startswith('BEAD_')},key=lambda m:m.name);RB_=random.Random(77)
bm1,bm2=1.,1.28
def tube(Q,name,rad,m_,cyc=False):
    cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=rad;cu.bevel_resolution=2;sp=cu.splines.new('POLY');sp.points.add(len(Q)-1);sp.use_cyclic_u=cyc
    for q,p in zip(sp.points,Q):q.co=(*p,1)
    cu.materials.append(m_);o=O.new(name,cu);SC.collection.objects.link(o);return o
def plies(Q,name,r_=.00042,pitch=.003):
    """render script"""
    L=[0.]
    for a,b in zip(Q,Q[1:]):L.append(L[-1]+(b-a).length)
    n=int(L[-1]/.0003);fr_=[];k=0
    for i in range(n+1):
        d=L[-1]*i/n
        while k<len(L)-2 and L[k+1]<d:k+=1
        u=(d-L[k])/max(1e-9,L[k+1]-L[k]);t=(Q[k+1]-Q[k]).normalized();sd=t.cross(Vector((0,0,1))).normalized();fr_.append((Q[k].lerp(Q[k+1],u),sd,sd.cross(t),d,t))
    for k in range(3):tube([p+a*r_*1.08*math.cos(2*math.pi*(d/pitch+k/3))+b*r_*1.08*math.sin(2*math.pi*(d/pitch+k/3)) for p,a,b,d,t in fr_],name,r_,cord)
    cu=bpy.data.curves.new(name+'毛','CURVE');cu.dimensions='3D';cu.bevel_depth=.00002;cu.bevel_resolution=0;q_=random.Random(len(Q)+n)
    for _ in range(int(L[-1]/.0011)):
        p,a,b,d,t=q_.choice(fr_);v=(a*q_.gauss(0,1)+b*abs(q_.gauss(0,1))+t*q_.gauss(0,.8)).normalized();ln=q_.uniform(.0006,.0026);c=(a*q_.gauss(0,1)+t*q_.gauss(0,1))*.4;sp=cu.splines.new('POLY');sp.points.add(3)
        for i in range(4):u=i/3;sp.points[i].co=(*(p+v*(.0005+ln*u)+c*ln*u*u),1)
    cu.materials.append(RM['ROSARY_FIBRE']);o=O.new(name+'毛',cu);SC.collection.objects.link(o)
CA=((-3.578,3.668),(-3.603,3.615),(-3.592,3.555),(-3.545,3.505),(-3.503,3.452),(-3.512,3.390),(-3.560,3.330),(-3.556,3.255),(-3.500,3.160),(-3.440,3.050))
CB=((-3.548,3.655),(-3.512,3.600),(-3.450,3.560),(-3.372,3.545),(-3.300,3.490),(-3.262,3.405),(-3.290,3.310),(-3.270,3.200),(-3.330,3.090),(-3.440,3.050))
def strand(c):
    c=[(XC,3.7045)]+list(c);N=len(c);Q=[EDGE.copy()]
    for i in range(N-1):
        P4=[Vector(c[max(0,min(N-1,i+k))]) for k in(-1,0,1,2)];a,b,e,d=P4
        for k in range(24):
            t=k/24;q=.5*((2*b)+(e-a)*t+(2*a-5*b+4*e-d)*t*t+(3*b-a-3*e+d)*t**3)
            if q.y<3.697:p,n=lid(q.x,q.y);Q.append(p+n*RB)
    L=[0.]
    for a,b in zip(Q,Q[1:]):L.append(L[-1]+(b-a).length)
    return Q,L
def at(st,d):
    Q,L=st;i=max(0,min(len(Q)-2,next((k for k in range(len(L)-1) if L[k+1]>=d),len(Q)-2)));u=(d-L[i])/(L[i+1]-L[i]);return Q[i].lerp(Q[i+1],u),(Q[i+1]-Q[i]).normalized()
def put(me,st,d,o=None,f=None):
    p,t=at(st,d)
    if o is None:o=O.new('念珠',RB_.choice(BMS));SC.collection.objects.link(o);o.rotation_mode='QUATERNION';o.scale=(me*RB_.uniform(.965,1.03),)*2+(me*RB_.uniform(.95,1.02),);o['a']=RB_.uniform(0,6.28)
    o.location=p;q=t.to_track_quat('Z','Y')@Euler((0,0,o['a']+d*90)).to_quaternion()
    if o.rotation_quaternion.dot(q)<0:q.negate()
    o.rotation_quaternion=q
    if f is not None:o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f)
    return o
SA,SB=strand(CA),strand(CB);plies(SA[0],'念珠绳');plies(SB[0],'念珠绳')
step=.0126;GAP=.034
fw=lambda t:round(t*30)+1
WORDS=[13.43,14.46,14.56,14.71,14.86,15.40,15.55,15.97]
BEFORE=[8.20,9.35,10.40,11.75]
T_=BEFORE+WORDS;n=len(T_)
d=.013;pos=[]
for i in range(n):
    big=(i==7);d+=.012 if big else 0;pos.append((d+R.uniform(-.0011,.0011),big));d+=step+(.012 if big else 0)
for i,(d0,big) in enumerate(pos):
    k=n-1-i;f=fw(T_[k]);nx=T_[k+1] if k+1<n else 99;dur=max(3,min(11,int((nx-T_[k])*30)-1));o=put(bm2 if big else bm1,SA,d0);o.name=f'拨{k:02d}'
    put(None,SA,d0,o,1);put(None,SA,d0,o,f)
    for q in range(1,7):put(None,SA,d0+GAP*sm(q/6),o,f+dur*q/6)

    put(None,SA,d0+GAP-.0006,o,f+dur+3)
def fill(st,d,k,skip=None):
    while d<st[1][-1]-.01:
        big=(k%11==10);d+=.012 if big else 0
        if not(skip and abs(d-skip)<.0085):put(bm2 if big else bm1,st,d+R.uniform(-.0014,.0014))
        d+=step+(.012 if big else 0);k+=1
fill(SA,pos[-1][0]+step+GAP,8);KN=.118;fill(SB,.016,4,KN)
kp,kt=at(SB,KN);kn=lid(kp.x,kp.y)[1];kq=Matrix((kt,kn.cross(kt),kn)).transposed().to_quaternion()
def loc(v):return kp+kq@Vector(v)
tube([loc((.0021*math.sin(a),.0024*math.sin(2*a),-.0012+.0015*math.cos(3*a))) for a in[2*math.pi*i/48 for i in range(48)]],'绳结',.0008,cord,True)
tube([loc((.0006*math.sin(a*3),.0018*math.cos(a),-.001+.0017*math.sin(a))) for a in[2*math.pi*i/40 for i in range(40)]],'绳结',.00075,cord,True)
for sd in(1,-1):plies([loc((.0012*sd+.0032*sd*t,sd*(.002+.0095*t),-.0008+.0035*math.sin(t*2.6)-.0025*t*t)) for t in[i/12 for i in range(13)]],'线头',.0003,.002)
mo=O.new('MEDAL_07',ros.objects['MEDAL'].data);SC.collection.objects.link(mo);mo.location=EDGE+Vector((0,.0015,.001));mo.rotation_euler=(math.radians(-62),0,math.pi)

def cross():
    o=O.new('十字架',ros.objects['CRUCIFIX'].data);SC.collection.objects.link(o);q=O.new('十字架环',ros.objects['CRUCIFIX_RING'].data);SC.collection.objects.link(q);q.parent=o;q.location=(0,.0016,0);return o
NN_=30;CL=.232;XL=.068;SEG=CL/NN_;TOTN=NN_+1+10
hg={}
def hz(x,y):
    """render script"""
    if y>3.699:return 1.236-(y-3.699)*30
    i,j=math.floor(x/.005),math.floor(y/.005)
    def q(a,b):
        if (a,b) not in hg:hg[a,b]=lid(a*.005,min(3.695,b*.005))[0].z
        return hg[a,b]
    u,v=x/.005-i,y/.005-j;return (q(i,j)*(1-u)+q(i+1,j)*u)*(1-v)+(q(i,j+1)*(1-u)+q(i+1,j+1)*u)*v
def lay(t):
    A=[(XC,3.7045),(XC+.032,3.676),(XC+.075,3.655),(XC+.122,3.662),(XC+.165,3.682),(XC+.205,3.672),(XC+.245,3.655)]
    m_=len(A)-1;k=min(m_-1,int(t*m_));u=t*m_-k;P_=[Vector(A[max(0,min(m_,k+q))]) for q in(-1,0,1,2)];a,b,c,d=P_
    return .5*((2*b)+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u**3)
import bisect
fine=[lay(i/600) for i in range(601)];fl_=[0.]
for a,b in zip(fine,fine[1:]):fl_.append(fl_[-1]+(b-a).length)
LEN=CL+XL;nodes_=[]
for i in range(TOTN):
    dist=i*SEG if i<=NN_ else CL+(i-NN_)*(XL/10);k=min(599,bisect.bisect_left(fl_,dist*min(1,fl_[-1]/LEN)));p=fine[k];nodes_.append(Vector((p.x,p.y,hz(p.x,p.y)+.0045)))
nodes_[0]=EDGE.copy();rest=[SEG]*NN_+[XL/10]*10
X=[p.copy() for p in nodes_];V=[Vector((0,0,0)) for _ in X];F_REL=fw(15.97)-2;SUB=14;h=1/30/SUB;REC={}
W_=[0]+[1.]*NN_+[.45]*10
def solve(X,it):
    for _ in range(it):
        for i in range(TOTN-1):
            dv=X[i+1]-X[i];L=dv.length
            if L<1e-9:continue
            w=W_[i]+W_[i+1]
            e=(L-rest[i])/L/w
            if L<rest[i] and i<NN_:e*=.15
            X[i]=X[i]+dv*(e*W_[i]);X[i+1]=X[i+1]-dv*(e*W_[i+1])
        a,b=X[NN_],X[-1];dv=b-a;L=dv.length;e=(L-XL)/L*.5;X[NN_]=a+dv*e;X[-1]=b-dv*e
        a,b=X[NN_],X[-1]
        for k in range(1,10):X[NN_+k]=a.lerp(b,k/10)
def ground(X,P,mu):
    for i in range(1,TOTN):
        p=X[i];r=.0045 if i<=NN_ else .0040
        if p.y<3.7065:
            z=hz(p.x,min(p.y,3.6985))+r
            if p.z<z:
                if z-p.z<3.7065-p.y+.0035 and p.y<3.7:
                    X[i]=Vector((P[i].x+(p.x-P[i].x)*(1-mu),P[i].y+(p.y-P[i].y)*(1-mu),z))
                else:X[i]=Vector((p.x,3.7065,p.z))
for f in range(F_REL,FR+2):
    for s_ in range(SUB):
        P_=[p.copy() for p in X];t_=(f-F_REL)+s_/SUB
        for i in range(1,TOTN):
            V[i]=V[i]*(.9975 if t_<7 else .985)+Vector((0,0,-9.81*h))
            if t_<5 and i>NN_-3:V[i].y+=4.5*h;V[i].x-=1.6*h
            X[i]=X[i]+V[i]*h
        solve(X,14);ground(X,P_,.035)
        V=[(a-b)/h for a,b in zip(X,P_)];V[0]=Vector((0,0,0))
        for v in V:
            if v.length>1.15:v*=1.15/v.length
    REC[f]=[p.copy() for p in X]
cu=bpy.data.curves.new('坠绳','CURVE');cu.dimensions='3D';cu.bevel_depth=.0008;cu.bevel_resolution=2;sp=cu.splines.new('POLY');sp.points.add(NN_);cu.materials.append(cord);po=O.new('坠绳',cu);SC.collection.objects.link(po)
cr=cross();cr.rotation_mode='QUATERNION';PB=[(O.new('坠珠',BMS[(i*3)%len(BMS)]),z,q) for i,(z,q) in enumerate(((.020,bm2),(.075,bm1),(.085,bm1),(.095,bm1),(.160,bm2)))]
for o,_,q in PB:o.scale=(q,)*3;SC.collection.objects.link(o);o.rotation_mode='QUATERNION'
side=Vector((1,0,0));lastq={}
def setq(o,q,f):
    if o.name in lastq and lastq[o.name].dot(q)<0:q.negate()
    lastq[o.name]=q.copy();o.rotation_quaternion=q;o.keyframe_insert('rotation_quaternion',frame=f);o.keyframe_insert('location',frame=f)
def pose(X,f):
    for q,p in zip(sp.points,X):q.co=(*p,1);q.keyframe_insert('co',frame=f)
    for o,z,_ in PB:i=min(NN_-1,int(z/SEG));o.location=X[i].lerp(X[i+1],z/SEG-i);setq(o,(X[i+1]-X[i]).to_track_quat('Z','Y'),f)
    dn=(X[-1]-X[NN_]).normalized();c_=X[NN_].lerp(X[-1],.5)
    out=Vector((0,.35,1)) if c_.z>1.235 else Vector((0,1,max(0.,(c_.z-1.0)*1.5)))
    zz=(out-dn*out.dot(dn)).normalized();yy=-dn;xx=yy.cross(zz);cr.location=X[NN_]+zz*.0006;setq(cr,Matrix((xx,yy,zz)).transposed().to_quaternion(),f)
pose(nodes_,1);pose(nodes_,F_REL-1)
for f in sorted(REC):pose(REC[f],f)
S.linear(cu)
print('CROSS',[tuple(round(v,3) for v in REC[f][-1]) for f in range(F_REL,FR+1,3)])

kl=S.light('念珠光','AREA',(-3.36,3.08,1.76),0,(1,.60,.30),.07,look=(-3.56,3.55,1.31));kl.visible_camera=False;lum(kl,((1,0),(215,0),(265,5.),(FR,5.)))
xl=S.light('灯_路灯斜','AREA',(-4.25,5.55,2.15),0,(1,.52,.20),.10,look=(-3.56,3.71,1.02));xl.visible_camera=False;lum(xl,((1,0),(430,0),(476,26),(FR,26)))
sl=S.light('灯_路灯雪面','AREA',(-2.95,5.25,.30),0,(1,.56,.26),.6,look=(-3.55,3.71,1.0));sl.visible_camera=False;lum(sl,((1,0),(440,0),(480,9.),(FR,9.)))
pc=bpy.data.collections.new('坠子受光')
for o in [cr,po]+list(cr.children)+[q[0] for q in PB]:pc.objects.link(o)
sl.light_linking.receiver_collection=pc
cb=O['CASKET_BODY'].evaluated_get(dg);CM=cb.matrix_world;CI=CM.inverted();E_=[]
for i in range(700):
    q=Vector((R.uniform(-3.69,-3.36),4.2,R.uniform(.86,1.20)));h=cb.ray_cast(CI@q,CI.to_3x3()@Vector((0,-1,0)))
    if h[0]:E_.append((CM@h[1],(CM.to_3x3()@h[2]).normalized(),R.choice((.0006,.0008,.001,.0014,.002,.003)),R.uniform(.45,.65)))
dome_mesh(E_,'棺尾水珠',None,12,5)

def near(x,y,r):return any((Vector((x,y))-Vector((q.x,q.y))).length<r for q in PTS)
PTS=[p for p in SA[0][::2]+SB[0][::2]+nodes_ if p.y>3.1]
D=[]
for i in range(1500):
    x=R.uniform(-3.62,-3.07);y=3.0+.69*R.random()**.6;rad=R.choice((.0007,.0009,.0012,.0016,.0022,.0031,.0044))
    if near(x,y,.0065+rad) or any((x-q[0].x)**2+(y-q[0].y)**2<(rad+q[2]+.0006)**2 for q in D):continue
    p,nn=lid(x,y);D.append((p,nn,rad,R.uniform(.45,.7)))
dz=dome_mesh(D,'盖上化雪',None,12,5);dz.shape_key_add(name='Basis');k=dz.shape_key_add(name='干')
for v in k.data:v.co.z-=.006
S.key(k,'value',[(1,1.),(90,1.),(270,.15),(400,0.)])
for i,(x0,y0,f0,sp_) in enumerate(((-3.485,3.40,236,.0021),(-3.635,3.36,270,.0024),(-3.455,3.40,318,.0019),(-3.365,3.47,352,.0024),(-3.495,3.44,392,.0021),(-3.635,3.49,425,.0024),(-3.42,3.52,455,.0020),(-3.50,3.50,470,.0022))):
    r=random.Random(i+50);o=dome_mesh([((0,0,0),(0,0,1),.0027,.75),((0,-.0022,0),(0,0,1),.0019,.7)],'盖上淌水',None,12,5);x,y,f=x0,y0,f0;o.rotation_mode='QUATERNION';lq=None;first=True
    while f<FR+4 and y<3.692:
        for q in range(1 if first else 4):
            p,nn=lid(x,y);qq=nn.to_track_quat('Z','Y')@Euler((0,0,0)).to_quaternion();o.location=p;o.rotation_quaternion=qq
            sq=1+.35*(q>0);o.scale=(1/sq**.5,sq,1/sq**.4);o.keyframe_insert('location',frame=f);o.keyframe_insert('scale',frame=f);o.keyframe_insert('rotation_quaternion',frame=f);first=False
            y=min(3.692,y+sp_*r.uniform(1.2,3.2)*(1+max(0,y-3.5)*6));x+=r.uniform(-.0007,.0007);f+=3
        f+=r.randint(2,11)
    visible(o,f0,FR+2)

def breath(g,pos,x,y,z):
    w=g.val(((1,0),(FR,6.)));p=shift(g,pos,((1,(0,0,0)),(FR,(-.12,-.75,.75))));ks=[]
    for f in(236,300,372,404,452):ks+=[(f-4,.05),(f+12,1.),(f+44,.12)]
    ks=sorted(ks);den=g.val([k for i,k in enumerate(ks) if i==0 or k[0]>ks[i-1][0]])
    n=g.noise(p,9.,w,4,.6,.8);a=g.ss(n,.50,.72);h_=g.m('SUBTRACT',z,1.30);lo=g.m('SUBTRACT',1,g.ss(h_,.03,.17))
    ex=g.m('SUBTRACT',1,g.ss(g.m('ABSOLUTE',g.m('ADD',x,3.50)),.10,.30));ey=g.m('MULTIPLY',g.ss(y,3.32,3.45),g.m('SUBTRACT',1,g.ss(y,3.66,3.80)))
    return g.m('MULTIPLY',g.m('MULTIPLY',g.m('MULTIPLY',a,lo),g.m('MULTIPLY',ex,ey)),g.m('MULTIPLY',den,3.2))
v3=vapour('呵气',(-3.82,3.3,1.27),(-3.18,3.82,1.44),breath);visible(v3,232,FR+2)

for mn,pk in(('H_tailbar.001',3.2),('H_tail.001',.7)):
    m=bpy.data.materials[mn];nt=m.node_tree;b=nt.nodes['Principled BSDF'];g=G(nt);tc=g.n('ShaderNodeNewGeometry').outputs['Position']
    def spot(c,w):
        q=g.n('ShaderNodeVectorMath');q.operation='DISTANCE';nt.links.new(tc,q.inputs[0]);q.inputs[1].default_value=c;return g.m('EXPONENT',g.m('MULTIPLY',g.m('POWER',g.m('DIVIDE',q.outputs['Value'],w),2.),-1.))
    sp_=g.n('ShaderNodeSeparateXYZ');nt.links.new(tc,sp_.inputs[0]);rib=lambda c,p:g.m('ADD',.62,g.m('MULTIPLY',.38,g.m('SINE',g.m('MULTIPLY',c,2*math.pi/p))))
    ww=g.n('ShaderNodeValue');ww.outputs[0].default_value=0;d=g.noise(tc,38,ww.outputs[0],5,.65);dirt=g.ss(d,.34,.62)
    e=g.m('ADD',.045,g.m('MULTIPLY',spot((-4.04,4.17,1.26),.075),1.));e=g.m('MULTIPLY',g.m('MULTIPLY',e,g.m('MULTIPLY',rib(sp_.outputs[2],.0034),rib(g.m('ADD',sp_.outputs[0],sp_.outputs[1]),.0042))),g.m('MULTIPLY',g.m('ADD',.25,dirt),pk))
    b.inputs['Base Color'].default_value=(.10,.0025,.0015,1);b.inputs['Emission Color'].default_value=(1,.010,.0015,1);nt.links.new(e,b.inputs['Emission Strength']);b.inputs['Roughness'].default_value=.12
T.speak('外婆','你看看，多么和气的一位老先生。',en='Mira qué señor tan simpático.',start=fw(3.6),dur=87)
T.speak('外婆','现在，还有我们临终的时候。',en='ahora y en la hora de nuestra muerte',start=fw(13.4),dur=96)

def K(f,p,l,lens,fs=4.,**k):return dict(f=f,pos=p,look=l,lens=lens,focus=k.pop('focus',(Vector(p)-Vector(l)).length),fstop=fs,**k)
gp=lambda k:at(SA,pos[n-1-k][0]+GAP*.45)[0]
def tg(k):p=gp(k);return(p.x+.006,p.y,p.z+.004)
C_=lambda t,o:(t[0]+o[0],t[1]+o[1],t[2]+o[2])
S.camera_path(cam,[
 K(1,(-4.46,5.62,1.12),(-3.985,4.2,1.165),85),
 K(24,(-4.44,5.57,1.14),(-3.965,4.2,1.175),85),
 K(58,(-4.26,5.38,1.27),(-3.72,4.0,1.27),64),
 K(98,(-3.80,5.00,1.52),(-3.36,3.1,1.45),50),
 K(140,(-3.58,4.66,1.58),(-3.27,3.05,1.465),62),
 K(185,(-3.50,4.42,1.60),(-3.29,3.05,1.455),66),
 K(226,(-3.55,4.25,1.59),(-3.40,3.20,1.42),68),
 K(270,C_(tg(0),(-.150,.40,.225)),tg(0),72),
 K(340,C_(tg(2),(-.165,.335,.200)),tg(2),74),
 K(404,C_(tg(4),(-.165,.320,.190)),tg(4),74),
 K(446,C_(tg(7),(-.160,.330,.180)),tg(7),72),
 K(480,(-3.735,4.07,1.375),(-3.562,3.69,1.165),50),
 K(498,(-3.715,4.05,1.215),(-3.558,3.705,1.010),50),
 K(510,(-3.705,4.035,1.145),(-3.557,3.707,.992),50)],hand=.8,seed=7)
for f,v in((1,.85),(40,.7),(90,.4),(200,.35),(300,.7),(510,.8)):SC.view_settings.exposure=v;SC.view_settings.keyframe_insert('exposure',frame=f)
side=S.light('灯_路灯侧','AREA',(-7.4,5.7,3.4),70,(1,.50,.17),.38,look=(-3.9,4.2,1.1));side.visible_camera=False
look.wear(.8,skip=('S16_photo','S16_ph','petal','落瓣','leaf','rose','PETAL','fern','念珠','ROSARY','飘','H_tail','H_paint','H_gloss','H_tint','镜头'))
look.haze(.004,box=((-5.0,3.9,.05),(-1.9,8.0,3.0)))
O['灯_路灯0'].data.energy*=.30
look.lowkey(key=['后厢','热气逆光','顶棚返光','花光','念珠光','灯_路灯'],fill=.1)
look.camera(cam,focus=[(1,(-3.98,4.21,1.15)),(30,(-3.98,4.21,1.15)),(70,(-3.4,3.7,1.4)),(112,(-3.17,3.10,1.5)),(178,(-3.17,3.10,1.5)),(198,(-3.45,3.28,1.44)),(232,(-3.42,3.38,1.38)),(270,gp(0)),(340,gp(2)),(404,gp(4)),(446,gp(7)),(470,(-3.567,3.69,1.255)),(496,(-3.565,3.712,1.0)),(510,(-3.565,3.712,1.0))],depth=.15,frames=(1,FR))
SC.view_settings.look='AgX - Medium High Contrast'
T.finish(cam)
