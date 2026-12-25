import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(H,'..','..','lib')); import st139 as S, text3d as T, look, props139 as P
import bpy,math,random
import numpy as np
from mathutils import Vector,Matrix,Quaternion,Euler,noise
FR=600
cam=S.begin(FR,exposure=1.3,lens=22);bpy.context.scene.render.motion_blur_shutter=.30;bpy.context.scene.view_settings.look='AgX - Medium High Contrast';S.state(11,hearse=False,door5a=0.)
sc=bpy.context.scene;O=bpy.data.objects;C=bpy.data.collections;M=bpy.data.materials
F=lambda t:t*30+1
CY=-3.4;HW=.38

CAR=None
if os.path.exists(os.path.join(H,'..','..','hero','hearse.blend')):
    import hero11 as HR
    CAR=HR.hearse();O['HEARSE_ROOT_OLD'].location.y=-7.9
    for k_,v_ in(('tail',1.),('salt',.6),('wet',.5)):CAR[k_]=v_
    CAR.update_tag();vis_=[o for o in C['HERO_hearse'].all_objects]

for n in('楼_548号','楼_街坊','防火梯','街上杂物','杂货店','2C室','快餐店','灯_育空','弹壳_14','丰田','摆位_11','摆位_14','HEARSE','灵车_附','灯_2C','灯_快餐店','灯_杂货店'):S.hide(n)
for o in list(O):
    if o.name.startswith('车_轿车'):o.hide_render=o.hide_viewport=True
def vis(o,a,b=None):
    """render script"""
    o.hide_render=True;o.keyframe_insert('hide_render',frame=min(0,a-1))
    o.hide_render=False;o.keyframe_insert('hide_render',frame=a)
    if b:o.hide_render=True;o.keyframe_insert('hide_render',frame=b)
def vis_end(col,a):
    for o in C[col].objects:
        if not o.hide_render:vis(o,a)
for n in('街面','停着的车','飘雪','灯_路灯'):vis_end(n,470)
try:import stair_real as R_
except ImportError:R_=None
if R_:R_.apply(hw=HW)

for f in (() if R_ else range(1,7)):
    me=O[f'楼道_{f}层'].data;n=len(me.vertices);a=np.empty(n*3,np.float32);me.vertices.foreach_get('co',a);a=a.reshape(-1,3)
    k=(a[:,0]>-16.95)&(a[:,0]<-14.6)&(np.abs(a[:,1]-CY)<.3)
    if f==6:k&=a[:,0]<-14.8
    a[k,1]+=np.sign(a[k,1]-CY)*(HW-.12);me.vertices.foreach_set('co',a.ravel());me.update()
class B:
    def __init__(s):s.v=[];s.f=[]
    def box(s,a,b,M_=None):
        i=len(s.v);p=[Vector((x,y,z)) for x in(a[0],b[0]) for y in(a[1],b[1]) for z in(a[2],b[2])];s.v+=[M_@q if M_ else q for q in p];s.f+=[tuple(i+j for j in q) for q in((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3))]
    def lathe(s,c,pr,n=20,M_=None):
        i=len(s.v)
        for r,z in pr:
            for j in range(n):
                q=Vector((r*math.cos(2*math.pi*j/n),r*math.sin(2*math.pi*j/n),z));q=M_@q if M_ else q;s.v.append(q+Vector(c))
        for k in range(len(pr)-1):
            for j in range(n):s.f.append((i+k*n+j,i+k*n+(j+1)%n,i+(k+1)*n+(j+1)%n,i+(k+1)*n+j))
    def obj(s,n,m,smooth=False,bev=0,parent=None):
        o=S.mesh(n,s.v,s.f,m,smooth,parent)
        if bev:q=o.modifiers.new('b','BEVEL');q.width=bev;q.segments=2;q.limit_method='ANGLE'
        return o
I,W=B(),B()
for f in (() if R_ else range(1,6)):
    z=.65+f*3
    if f<5:
        for i in ((0,1,4,5) if f in(1,4) else range(6)):y=CY-.325+i*.13;I.box((-14.776,y-.006,z),(-14.764,y+.006,z+.9))
        W.box((-14.797,CY-.39,z+.9),(-14.742,CY+.39,z+.945))
    zz=z-1.5
    for i in ((0,1,4,5) if f==4 else range(6)):y=CY-.325+i*.13;I.box((-16.806,y-.006,zz),(-16.794,y+.006,zz+.9))
    W.box((-16.828,CY-.39,zz+.9),(-16.772,CY+.39,zz+.945))
    for x,y,q in((-14.77,CY+.41,z),(-14.70,CY-.41,z)):W.box((x-.05,y-.05,q+1.05),(x+.05,y+.05,q+1.075));I.box((x-.04,y-.04,q),(x+.04,y+.04,q+1.05))
if not R_:I.obj('井边铁栏',M['黑漆铁']);W.obj('井边扶手',M['扶手木'],bev=.008)

def hexmat():
    NX,NY=12,12;p=.0254;w,h=1024,int(1024*(NY*.8660254)/NX);yy,xx=np.mgrid[0:h,0:w];X=(xx+.5)/w*NX;Y=(yy+.5)/h*NY*.8660254
    best=np.full((h,w),9.);sec=np.full((h,w),9.);idx=np.zeros((h,w),int)
    for r in range(-1,NY+1):
        for c in range(-1,NX+1):
            cx=c+.5*(r%2);cy=r*.8660254;dx=np.abs(X-cx);dy=np.abs(Y-cy);d=np.maximum(dx,dx*.5+dy*.8660254);k=d<best;sec=np.where(k,best,np.minimum(sec,d));idx=np.where(k,(r%NY)*NX+(c%NX),idx);best=np.where(k,d,best)
    rg=np.random.default_rng(7);tone=rg.uniform(.75,1.08,NX*NY);col=np.outer(tone,(.46,.43,.36))
    for r,c in((3,3),(9,9)):
        for dr,dc in((0,0),):col[(r+dr)*NX+c+dc]=(.03,.035,.04)
        for dr,dc in((0,1),(0,-1),(1,0 if r%2==0 else 1),(-1,0 if r%2==0 else 1),(1,-1 if r%2==0 else 0),(-1,-1 if r%2==0 else 0)):col[(r+dr)*NX+c+dc]=(.05,.055,.06)
    ed=np.clip((.5-best)/.05,0,1);ed=ed*ed*(3-2*ed);im=np.ones((h,w,4),np.float32);im[...,:3]=col[idx]*ed[...,None]+np.array((.03,.026,.022))*(1-ed[...,None]);im[...,3]=ed
    i=bpy.data.images.new('六角砖',w,h,alpha=True,float_buffer=False);i.colorspace_settings.name='Non-Color';i.alpha_mode='CHANNEL_PACKED';i.pixels.foreach_set(im.ravel());i.update();i.pack()
    m=M.new('六角地砖');m.use_nodes=True;nt=m.node_tree;N=nt.nodes;L=nt.links;b=N['Principled BSDF'];g=N.new('ShaderNodeNewGeometry');mp=N.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1/(NX*p),1/(NY*.8660254*p),1);L.new(g.outputs['Position'],mp.inputs[0]);t=N.new('ShaderNodeTexImage');t.image=i;L.new(mp.outputs[0],t.inputs[0])
    def nz(s,a,b_,det=8):
        q=N.new('ShaderNodeTexNoise');q.inputs['Scale'].default_value=s;q.inputs['Detail'].default_value=det;L.new(g.outputs['Position'],q.inputs['Vector']);r=N.new('ShaderNodeMapRange');r.inputs[1].default_value=a;r.inputs[2].default_value=b_;L.new(q.outputs[0],r.inputs[0]);return r.outputs[0]
    def mth(op,a,b_):
        q=N.new('ShaderNodeMath');q.operation=op;q.use_clamp=True
        for k,v in enumerate((a,b_)):
            if isinstance(v,(int,float)):q.inputs[k].default_value=v
            else:L.new(v,q.inputs[k])
        return q.outputs[0]
    def mix(f,a,b_):
        q=N.new('ShaderNodeMix');q.data_type='RGBA'
        for s_,v in((q.inputs[0],f),(q.inputs[6],a),(q.inputs[7],b_)):
            if isinstance(v,tuple):s_.default_value=(*v,1)
            elif isinstance(v,(int,float)):s_.default_value=v
            else:L.new(v,s_)
        return q.outputs[2]
    sp=N.new('ShaderNodeSeparateXYZ');L.new(g.outputs['Position'],sp.inputs[0]);low=mth('LESS_THAN',sp.outputs[2],1.);wet=mth('MULTIPLY',low,nz(1.6,.36,.5,5));dirt=mth('MULTIPLY',nz(2.3,.35,.75),.75)
    c=mix(dirt,t.outputs[0],(.055,.045,.036));c=mix(mth('MULTIPLY',wet,.55),c,(.012,.011,.010));L.new(c,b.inputs['Base Color'])
    r=N.new('ShaderNodeMix');L.new(wet,r.inputs[0]);L.new(mth('ADD',mth('MULTIPLY',nz(5,.3,.7),.35),.25),r.inputs[2]);r.inputs[3].default_value=.035;L.new(r.outputs[0],b.inputs['Roughness'])
    bp=N.new('ShaderNodeBump');bp.inputs['Distance'].default_value=.0015;L.new(t.outputs[1],bp.inputs['Height']);L.new(mth('SUBTRACT',.6,mth('MULTIPLY',wet,.5)),bp.inputs['Strength']);L.new(bp.outputs[0],b.inputs['Normal']);return m
HX=None if R_ else hexmat()
for o in (() if R_ else C['楼道'].objects):
    if o.type=='MESH':
        for i,m in enumerate(o.data.materials):
            if m and m.name=='楼道马赛克':o.data.materials[i]=HX

FL=.65+.0018
def puddles(x0,x1,y0,y1,z,lo,sc_=3.1):
    o=S.mesh('积水',[(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],[(0,1,2,3)]);m=M.new('积水water');m.use_nodes=True;nt=m.node_tree;N=nt.nodes;L=nt.links;b=N['Principled BSDF'];b.inputs['Base Color'].default_value=(.75,.73,.70,1);b.inputs['Roughness'].default_value=.015;b.inputs['Transmission Weight'].default_value=1;b.inputs['IOR'].default_value=1.33
    g=N.new('ShaderNodeNewGeometry');n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc_;n.inputs['Detail'].default_value=4;L.new(g.outputs['Position'],n.inputs['Vector']);r_=N.new('ShaderNodeMapRange');r_.inputs[1].default_value=lo;r_.inputs[2].default_value=lo+.015;L.new(n.outputs[0],r_.inputs[0]);L.new(r_.outputs[0],b.inputs['Alpha']);w=N.new('ShaderNodeTexNoise');w.noise_dimensions='4D';w.inputs['Scale'].default_value=14;L.new(g.outputs['Position'],w.inputs['Vector']);S.key(w.inputs['W'],'default_value',[(1,0),(600,8)],'LINEAR')
    bp=N.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.10;bp.inputs['Distance'].default_value=.004;L.new(w.outputs[0],bp.inputs['Height']);L.new(bp.outputs[0],b.inputs['Normal']);o.data.materials.append(m);o.visible_shadow=False
puddles(-16.7,-8.9,CY-1.1,CY+1.1,FL+.0006,.57);puddles(-14.7,-13.36,-7.3,-4.9,12.6512,.55,4.2)
TUBE={}
for f in range(1,7):
    ob=O[f'楼道_{f}层']
    if f'灯管{f}' in M:TUBE[f]=M[f'灯管{f}'];continue
    TUBE[f]=M['日光灯管'].copy();TUBE[f].name=f'灯管{f}'
    for i,q in enumerate(ob.data.materials):
        if q and q.name=='日光灯管':ob.data.materials[i]=TUBE[f]
LV={}
for f in range(1,7):
    d=O[f'灯_楼道{f}'].data;d.animation_data_clear();d.energy={1:3,2:0,3:16,4:0,5:9,6:0}[f];d.color=(.74,1,.80)
    b=TUBE[f].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'];b.default_value={1:3,2:0,3:10,4:.2,5:8,6:0}[f]
    def lev(fr,f=f):
        v=1.
        if f==5:
            if fr>222:v=.45 if fr<470 else .7
            if 433<=fr<=470:v*=(.08 if (fr*7919)%5<3 else 1.3)
            if fr>470:v*=.6
        if f==4 and 433<=fr<=462:v=.3 if fr%4<2 else 1.
        return v
    S.flicker([f'灯_楼道{f}'],[b],FR,seed=40+f,rate=(.05 if f in(4,5) else .03),lo=.15,level=lev)

for z,on in((12.40,1),(9.95,0)):
    b=B();b.box((-17.905,CY-.03,z-.66),(-17.862,CY+.03,z+.66));b.box((-17.87,CY-.02,z-.62),(-17.825,CY+.02,z-.585));b.box((-17.87,CY-.02,z+.585),(-17.825,CY+.02,z+.62));b.obj('壁灯座',M['灯座白'],bev=.004)
    m=S.mat(f'壁灯管{on}',(.5,.52,.48),.3,emit=(.70,1,.80),strength=10 if on else .1);b=B();b.lathe((-17.846,CY,z-.59),[(.013,0),(.013,1.18)],14);b.obj('壁灯管',m,True)
    if on:
        l=S.light('壁灯光','AREA',(-17.80,CY,z),38,(.72,1,.80),.06);l.data.shape='RECTANGLE';l.data.size_y=1.15;l.rotation_euler=(math.pi/2,0,-math.pi/2);l.visible_camera=False
        S.flicker(['壁灯光'],[m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']],FR,seed=91,rate=.035,lo=.12)
if not R_:
  b=B();b.box((-14.62,-6.35,15.40),(-14.50,-5.15,15.46));b.obj('门前灯座',M['灯座白'])
if not R_:
  b=B();b.lathe((-14.56,-6.3,15.375),[(.016,0),(.016,1.1)],10,Euler((-math.pi/2,0,0)).to_matrix());b.obj('门前灯管',TUBE[4],True)

def solemat():
    w,h=128,384;yy,xx=np.mgrid[0:h,0:w];u=(xx+.5)/w*2-1;v=(yy+.5)/h
    hw=np.interp(v,(0,.03,.1,.25,.42,.6,.75,.88,.96,1),(0,.38,.55,.56,.47,.66,.80,.70,.40,0));cx=np.interp(v,(0,.3,.55,1),(0,-.02,.05,-.08));a=np.clip((hw-np.abs(u-cx))/.10,0,1)
    tr=np.abs(((v*22+.9*np.abs(((u*2.5)%1)-.5))%1)-.5)*2;g=np.clip((tr-.30)/.25,0,1);rg=np.random.default_rng(3);n=np.zeros((h,w))
    for s in(6,14,40):
        q=rg.random((s*3+2,s+2));n+=np.array([[0]]) + q[(yy*s*3//h),(xx*s//w)]*(6/s)**.4
    n=(n-n.min())/(n.max()-n.min());al=a*np.clip(.35+.65*g,0,1)*np.clip((n+.6)*1.3,0,1)*(1-.75*np.clip(1-np.abs(v-.40)/.06,0,1)*(u<0));im=np.ones((h,w,4),np.float32);im[...,:3]=al[...,None];i=bpy.data.images.new('鞋印',w,h);i.colorspace_settings.name='Non-Color';i.pixels.foreach_set(im.astype(np.float32).ravel());i.update();i.pack()
    m=S.mat('湿鞋印',(.014,.012,.010),.20,Coat_Weight=.6,Coat_Roughness=.08);nt=m.node_tree;_t=nt.nodes.new('ShaderNodeTexCoord');_n=nt.nodes.new('ShaderNodeTexNoise');_n.inputs['Scale'].default_value=75;_n.inputs['Detail'].default_value=3;_b=nt.nodes.new('ShaderNodeBump');_b.inputs['Strength'].default_value=.7;_b.inputs['Distance'].default_value=.003;nt.links.new(_t.outputs['Object'],_n.inputs['Vector']);nt.links.new(_n.outputs[0],_b.inputs['Height']);nt.links.new(_b.outputs[0],nt.nodes['Principled BSDF'].inputs['Normal']);nt.links.new(_b.outputs[0],nt.nodes['Principled BSDF'].inputs['Coat Normal']);t=nt.nodes.new('ShaderNodeTexImage');t.image=i;t.extension='CLIP';q=nt.nodes.new('ShaderNodeMath');q.operation='MULTIPLY';q.inputs[1].default_value=.95;nt.links.new(t.outputs[0],q.inputs[0]);nt.links.new(q.outputs[0],m.node_tree.nodes['Principled BSDF'].inputs['Alpha']);return m
SOLE=solemat();SLUSH=S.mat('化雪',(.50,.53,.55),.22,Transmission_Weight=.6,IOR=1.31)
R=random.Random(11)
_dg=[None]
def surf(x,y,z):
    """render script"""
    if _dg[0] is None:bpy.context.view_layer.update();_dg[0]=bpy.context.evaluated_depsgraph_get()
    h=sc.ray_cast(_dg[0],Vector((x,y,z+.05)),Vector((0,0,-1)),distance=.07);return h[1].z if h[0] else z
def footprint(x,y,z,yaw,left,f,front=1.,snow=3):
    """render script"""
    L,w=.295,.108;v0=1-front;s=-1 if left else 1;a=math.cos(yaw);b=math.sin(yaw);P=[]
    for u,v in((-1,v0),(1,v0),(1,1),(-1,1)):
        pass
    G=9;UVs=[]
    for i in range(G+1):
        for j in range(G+1):
            v=v0+(1-v0)*i/G;hw_=float(np.interp(v,(0,.03,.1,.25,.42,.6,.75,.88,.96,1),(.05,.45,.62,.63,.54,.73,.87,.77,.47,.05)));cx_=float(np.interp(v,(0,.3,.55,1),(0,-.02,.05,-.08)));u=(cx_+(j/G*2-1)*hw_)*(-1 if left else 1);lx=(v-.5-v0/2)*L;ly=-u*w/2;px,py=x+a*lx-b*ly,y+b*lx+a*ly;P.append((px,py,surf(px,py,z)+.0014));UVs.append(((1-u)/2 if left else (u+1)/2,v))
    fa=[(i*(G+1)+j,i*(G+1)+j+1,(i+1)*(G+1)+j+1,(i+1)*(G+1)+j) for i in range(G) for j in range(G)];o=S.mesh('鞋印',P,fa,SOLE);uv=o.data.uv_layers.new()
    for l_ in o.data.loops:uv.data[l_.index].uv=UVs[l_.vertex_index]
    vis(o,max(1,round(f)))
    for i in range(snow):
        r=R.uniform(.006,.015);b_=B();qx,qy=x+R.uniform(-.1,.1),y+R.uniform(-.07,.07);b_.lathe((0,0,0),[(r*R.uniform(.7,1),0),(r*.95,r*.4),(r*.55,r*.75),(.0005,r*.85)],7,Euler((0,0,R.random()*6)).to_matrix());e=b_.obj('雪渣',SLUSH,True);e.location=(qx,qy,z);vis(e,max(1,round(f)));S.key(e,'scale',[(f,(1.2,1,1)),(f+260,(.5,.45,.12))],'LINEAR')
tr=.245;rs=.1875
for i in range(8):footprint(-14.8-(i+.55)*tr,-4.22+(.10 if i%2 else -.10),9.65+(i+1)*rs,math.pi+R.uniform(-.12,.12),i%2==0,(i-4)*8,front=.72)
for (x,y,a),f in zip([(-17.0,-4.1,2.7),(-17.32,-3.72,1.9),(-17.36,-3.18,1.35),(-17.12,-2.72,.5)],(32,39,46,53)):footprint(x,y,11.15,a,f%2==0,f)
for i in range(8):footprint(-16.76+(i+.45)*tr,-2.58+(.10 if i%2 else -.10),11.15+(i+1)*rs,R.uniform(-.12,.12),i%2==1,60+i*7.3,front=.72)
for k,(x,y,a,f) in enumerate([(-14.42,-2.85,-.7,114),(-14.12,-3.32,-1.25,121),(-14.22,-3.98,-1.6,129),(-13.98,-4.6,-1.5,137),(-14.14,-5.2,-1.55,146),(-13.98,-5.78,-1.35,155),(-13.84,-6.42,-.4,164),(-13.80,-6.70,-.1,171),(-14.12,-6.28,1.9,181),(-14.02,-5.72,1.7,189),(-14.16,-5.98,-1.2,199),(-13.90,-6.50,-.25,206),(-13.70,-6.62,.03,213)]):footprint(x,y,12.65,a,k%2==0,f)
for x,y,a in((-14.10,-6.42,.35),(-14.30,-6.62,-.2)):footprint(x,y,12.65,a,x<-14.2,435)

CUP0=Vector((-14.77,CY+.41,13.726));cup=O.new('奶昔',None);sc.collection.objects.link(cup);cup.rotation_mode='QUATERNION'
b=B();b.lathe((0,0,0),[(.0005,0),(.030,0),(.031,.004),(.043,.118),(.0445,.120),(.0445,.124)],28);b.obj('杯身',S.mat('奶昔杯',(.82,.24,.46),.22,Subsurface_Weight=.25,Coat_Weight=.6),True,parent=cup)
b=B();b.lathe((0,0,.122),[(.046,0),(.046,.006),(.043,.008),(.040,.026),(.028,.042),(.010,.047),(.0005,.047)],28);b.obj('杯盖',S.mat('杯盖',(.95,.95,.95),.05,Transmission_Weight=.92,IOR=1.25),True,parent=cup)
b=B();b.lathe((0,0,.120),[(.041,0),(.037,.014),(.022,.028),(.0005,.034)],20);b.obj('奶油',S.mat('奶油',(.88,.62,.62),.5),True,parent=cup)
b=B();b.lathe((.004,0,.10),[(.0042,0),(.0042,.155)],10,Euler((.09,.12,0)).to_matrix());b.obj('吸管',S.mat('吸管',(.65,.03,.03),.3),True,parent=cup)
b=B();b.box((-.0004,-.018,.045),(.0004,.018,.085),Matrix.Translation((-.0375,0,0))@Matrix.Rotation(-.1,4,'Y'));b.obj('杯上小票',S.mat('小票',(.75,.73,.68),.8),parent=cup)

def floor(x,y):
    if x<-14.8:
        if y>CY+HW:return 11.15+(min(7,max(-1,math.floor((x+16.76)/tr)))+1)*rs
        if y>CY-HW:return .65
        return 12.65+min(8,(-14.8-x)//tr+1)*rs
    return 12.65
def sim(P,V,W0,f0,f1,r,q0,rest=.35,xr=(-14.72,-13.36),flat=True,roll=False):
    """render script"""
    p,v,w,q=Vector(P),Vector(V),Vector(W0),q0.copy();out=[];hit=[];sub=8;dt=1/30/sub;down=0
    for f in range(int(f0),int(f1)+1):
        out.append((f,p.copy(),q.copy()))
        for _ in range(sub):
            v.z-=9.81*dt;n=p+v*dt;g=floor(n.x,n.y)
            if n.z-r<g:
                if g-(p.z-r)>.05:n.x,n.y=p.x,p.y;v.x*=-.35;v.y*=.7;g=floor(p.x,p.y)
                if n.z-r<g:
                    n.z=g+r
                    if v.z<-.5:hit.append((f,Vector((n.x,n.y,g))));v.z*=-rest;v.x*=.72;v.y*=.72;w*=.62
                    else:v.z=0;v.x*=(.996 if roll else .97);v.y*=(.99 if roll else .97);w*=.94;down+=1
            if n.x<xr[0] and n.y<CY+HW or n.x>xr[1]:v.x*=-.4;n.x=p.x
            if n.y<CY+HW+.06 and n.x<-14.8:v.y=abs(v.y)*.4;n.y=max(n.y,CY+HW+.06)
            if n.y>-2.2 and n.x<-14.8:v.y=-abs(v.y)*.4;n.y=-2.2
            if n.x<-17.85:v.x=abs(v.x)*.3;n.x=-17.85
            p=n;q=(Quaternion(w.normalized(),w.length*dt) if w.length>1e-4 else Quaternion())@q
        if flat and down:
            up=q@Vector((0,0,1));t=up.rotation_difference(Vector((0,0,1 if up.z>=-.2 else -1)))@q;q=q.slerp(t,.35)
    return out,hit
def bake(o,tr_,root=None,quat='rotation_quaternion'):
    o.rotation_mode='QUATERNION';Ri=root.rotation_euler.to_quaternion().inverted() if root else Quaternion();L0=root.location if root else Vector();pr=None
    for f,p,q in tr_:
        o.location=Ri@(p-L0);k=Ri@q
        if pr and pr.dot(k)<0:k.negate()
        pr=k.copy();o.rotation_quaternion=k;o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f)
    for fc in S.curves(o):
        if fc.data_path in('location','rotation_quaternion'):
            for k in fc.keyframe_points:
                if k.co.x>=tr_[0][0]:k.interpolation='LINEAR'
def drops(P,f0,n,mat_,seed,v=(.5,1.6),r=(.002,.006),fl=.65,life=22,vmax=1.2):
    """render script"""
    r_=random.Random(seed)
    for i in range(n):
        a=r_.uniform(0,6.283);h=r_.uniform(.2,vmax);z=r_.uniform(*v);s=r_.uniform(*r);b_=B();b_.lathe((0,0,0),[(.0003,-s),(s*.75,-s*.6),(s,0),(s*.75,s*.6),(.0003,s)],8);o=b_.obj('水珠',mat_,True);t=z*2/9.81;N=max(2,int(t*30))
        for k in range(N+1):
            u=k/30;o.location=(P[0]+math.cos(a)*h*u,P[1]+math.sin(a)*h*u,max(fl+s*.4,P[2]+.01+z*u-4.905*u*u));o.keyframe_insert('location',frame=f0+k)
        S.linear(o);o.scale=(1,1,1);o.keyframe_insert('scale',frame=f0+N);o.scale=(2.2,2.2,.25);o.keyframe_insert('scale',frame=f0+N+1);vis(o,round(f0),None)

G5=P.take('grandma_door',(-13.3,-6.6,12.65)) if os.path.exists(os.path.join(P.D,'grandma_door.blend')) else None
D=O['门_5A'];D.animation_data_clear()
if G5:
    for n in('门_5A','框5A','5A_门缝光','外婆家','灯_外婆家顶灯'):S.hide(n)
    D=G5['DOOR'];D.animation_data_clear();D.rotation_mode='XYZ'
    b=B();b.box((-13.312,-7.00,12.6705),(-13.300,-6.20,12.6765));gm=b.obj('门槛上的门缝光',S.mat('门槛上的门缝光',(1,.6,.3),emit=(1,.50,.16),strength=26));vis(gm,1,226);O['5A_门缝光'].hide_viewport=True
for f,v in((1,0),(222,0),(226,.18),(236,1.22),(242,1.38),(250,1.33),(300,1.345),(432,1.345),(435,1.12),(441,1.40),(449,1.28),(458,1.35),(480,1.33)):D.rotation_euler.z=v;D.keyframe_insert('rotation_euler',index=2,frame=f)
l5=O['灯_5A透出'];l5.hide_render=False;l5.visible_camera=False;S.key(l5.data,'energy',[(1,0),(223,0),(240,8),(600,8)],'LINEAR');O['灯_门缝'].visible_camera=False
if not G5:vis(O['5A_门缝光'],1,226)
b=B();b.lathe((-13.315,-7.135,13.80),[(.026,0),(.026,.006),(.012,.009),(.0005,.009)],20,Euler((0,-math.pi/2,0)).to_matrix());b.obj('门铃',M['旧黄铜'],True);b=B();b.lathe((-13.3235,-7.135,13.80),[(.0095,0),(.009,.004),(.0005,.0055)],16,Euler((0,-math.pi/2,0)).to_matrix());b.obj('门铃钮',S.mat('门铃钮',(.9,.6,.3),.3,emit=(1,.45,.12),strength=1.6),True)
def steam():
    b=B();b.box((-14.79,-7.95,12.66),(-13.2,-4.6,15.45));m=M.new('热气');m.use_nodes=True;nt=m.node_tree;N=nt.nodes;L=nt.links;N.clear();o=N.new('ShaderNodeOutputMaterial');v=N.new('ShaderNodeVolumePrincipled');v.inputs['Color'].default_value=(1,.95,.88,1);v.inputs['Anisotropy'].default_value=.45;L.new(v.outputs[0],o.inputs[1]);g=N.new('ShaderNodeNewGeometry');n=N.new('ShaderNodeTexNoise');n.noise_dimensions='4D';n.inputs['Scale'].default_value=1.9;n.inputs['Detail'].default_value=3
    mp=N.new('ShaderNodeMapping');L.new(g.outputs['Position'],mp.inputs[0]);L.new(mp.outputs[0],n.inputs['Vector']);S.key(mp.inputs['Location'],'default_value',[(220,(0,0,0)),(480,(2.6,-.5,-3.4))],'LINEAR');S.key(n.inputs['W'],'default_value',[(220,0),(480,2.2)],'LINEAR')
    r=N.new('ShaderNodeMapRange');r.inputs[1].default_value=.42;r.inputs[2].default_value=.72;L.new(n.outputs[0],r.inputs[0]);q=N.new('ShaderNodeMath');q.operation='MULTIPLY';L.new(r.outputs[0],q.inputs[0]);S.key(q.inputs[1],'default_value',[(222,0),(236,.45),(262,.14),(300,.04)],'LINEAR');L.new(q.outputs[0],v.inputs['Density']);e=b.obj('热气',m);vis(e,223,300)
steam()

_pre=set(O);Z5=12.65;GW=M['外婆家墙'];O['灯_外婆家顶灯'].data.energy=4
b=B();b.box((-13.18,-6.09,Z5),(-13.165,-5.1,15.5));b.box((-13.18,-10,Z5),(-13.165,-7.11,15.5));b.box((-13.18,-7.11,Z5+2.13),(-13.165,-6.09,15.5));b.box((-13.18,-5.12,Z5),(-12.95,-5.10,15.5));b.obj('门这面墙',GW)
b=B();b.box((-13.2,-10,Z5-.02),(-12.97,-5.1,Z5+.004));b.obj('门里地条',M['柜子木'])
def cardimg():
    w,h=96,144;yy,xx=np.mgrid[0:h,0:w];X=(xx+.5)/w;Y=(yy+.5)/h;rg=np.random.default_rng(4);A=np.ones((h,w*8,4),np.float32)
    pal=[((.05,.14,.42),(.75,.62,.32)),((.35,.05,.06),(.85,.6,.3)),((.08,.25,.16),(.7,.7,.45)),((.30,.16,.42),(.9,.75,.6)),((.10,.30,.45),(.85,.88,.85)),((.42,.24,.08),(.95,.8,.45)),((.03,.05,.16),(.6,.5,.75)),((.25,.32,.36),(.9,.82,.7))]
    for k,(a,b_) in enumerate(pal):
        c=np.ones((h,w,3))*(.78,.72,.58);ins=(np.abs(X-.5)<.38)&(Y>.27)&((Y<.72)|(((X-.5)/.38)**2+((Y-.72)/.19)**2<1));g=np.clip(1-np.hypot((X-.5)*1.3,Y-.62)/.45,0,1)[...,None];pic=np.array(a)*(1-g)+np.array(b_)*g
        cross=((np.abs(X-.5)<.028)&(Y>.36)&(Y<.80))|((np.abs(X-.5)<.15)&(np.abs(Y-.66)<.02));fl=np.zeros_like(cross)
        for q in range(5):t=q*1.2566+.3;fl|=((X-.5-.09*math.cos(t))**2+((Y-.55-.065*math.sin(t))*1.5)**2)<.0045
        s=cross if k%3!=1 else fl;pic=np.where(s[...,None],np.array((.92,.86,.66)) if k%2 else np.array((.10,.06,.03)),pic);c=np.where(ins[...,None],pic,c)
        rim=(np.abs(X-.5)>.455)|(np.abs(Y-.5)>.47);c=np.where(rim[...,None],np.array((.55,.38,.10)),c)
        for q,yy0 in enumerate((.20,.15,.10)):
            ln=(np.abs(Y-yy0)<.008)&(np.abs(X-.5)<(.30,.22,.26)[q])&(rg.random((1,w))[0][None]>.18);c=np.where(ln[...,None],.18,c)
        A[:,k*w:(k+1)*w,:3]=c*(1-.10*rg.random((h,w,1)))
    i=bpy.data.images.new('弥撒卡',w*8,h);i.pixels.foreach_set(A.ravel());i.update();i.pack();m=S.mat('弥撒卡',(1,1,1),.35);t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=i;m.node_tree.links.new(t.outputs[0],m.node_tree.nodes['Principled BSDF'].inputs['Base Color']);return m
CARD=cardimg();r=random.Random(31);V_=[];F_=[];UV=[];tk=B()
for n in range(31):
    c,q=n%8,n//8;x=-12.27+c*.152+r.uniform(-.012,.012)+(.07 if q==3 else 0);z=Z5+1.93-q*.185+r.uniform(-.01,.01);a=r.uniform(-.07,.07);k=r.randrange(8);i=len(V_)
    for u,v,d in((-1,-1,r.uniform(.004,.014)),(1,-1,r.uniform(.004,.014)),(1,1,.003),(-1,1,.003)):lx,lz=u*.052,v*.078;V_.append((x+lx*math.cos(a)-lz*math.sin(a),-5.10-d,z+lx*math.sin(a)+lz*math.cos(a)))
    F_.append((i,i+1,i+2,i+3));UV+=[(k/8+.002,0),((k+1)/8-.002,0),((k+1)/8-.002,1),(k/8+.002,1)];tk.lathe((x,-5.104,z+.066),[(.0045,0),(.004,.004),(.0005,.0055)],8,Euler((math.pi/2,0,0)).to_matrix())
o=S.mesh('31张弥撒卡',V_,F_,CARD);u=o.data.uv_layers.new()
for i,q in enumerate(UV):u.data[i].uv=q
tk.obj('图钉',M['旧黄铜'],True)
b=B();b.box((-12.36,-5.52,Z5+.08),(-11.16,-5.11,Z5+.86));b.box((-12.39,-5.55,Z5+.86),(-11.13,-5.105,Z5+.89))
for x in(-12.33,-11.21):
    for y in(-5.49,-5.14):b.box((x-.025,y-.025,Z5),(x+.025,y+.025,Z5+.08))
for k in range(2):
    for j in range(2):b.box((-12.32+k*.58,-5.532,Z5+.13+j*.36),(-11.78+k*.58,-5.52,Z5+.45+j*.36))
b.obj('斗柜',M['柜子木'],bev=.006);b=B()
for k in range(2):
    for j in range(2):b.lathe((-12.05+k*.58,-5.532,Z5+.29+j*.36),[(.006,0),(.006,.012),(.014,.018),(.0005,.026)],12,Euler((math.pi/2,0,0)).to_matrix())
b.obj('抽屉钮',M['旧黄铜'],True)
b=B();b.box((-12.25,-5.56,Z5+.891),(-11.27,-5.2,Z5+.894));b.obj('台布',S.mat('台布',(.62,.55,.42),.95))
GL=[S.mat('烛杯红',(.75,.03,.02),.08,Transmission_Weight=.75,emit=(1,.06,.02),strength=.9),S.mat('烛杯蓝',(.05,.12,.6),.08,Transmission_Weight=.75,emit=(.1,.2,1),strength=.5),S.mat('烛杯白',(.85,.72,.5),.1,Transmission_Weight=.6,emit=(1,.42,.1),strength=1.2)]
FLM=S.mat('烛火',(1,.6,.2),emit=(1,.42,.09),strength=45);rf=random.Random(9)
for i,(x,y,hh) in enumerate(((-12.21,-5.38,.17),(-12.06,-5.26,.20),(-11.90,-5.41,.12),(-11.71,-5.29,.20),(-11.57,-5.42,.14))):
    b=B();b.lathe((x,y,Z5+.894),[(.0005,0),(.030,0),(.032,.01),(.032,hh),(.0295,hh),(.0295,hh*.86),(.0005,hh*.84)],20);b.obj('长明烛',GL[(i*2)%3],True)
    b=B();b.lathe((0,0,0),[(.0005,0),(.0055,.006),(.0065,.014),(.003,.030),(.0005,.040)],10);e=b.obj('烛火',FLM,True);e.location=(x,y,Z5+.897+hh*.86)
    for f in range(220,452,3):
        g=1+.3*rf.uniform(-1,1);wd=1.8 if 234<f<262 or f>434 else .5;e.scale=(1,1,g);e.rotation_euler=(rf.uniform(-.25,.25)*wd,rf.uniform(-.25,.25)*wd,0);e.keyframe_insert('scale',frame=f);e.keyframe_insert('rotation_euler',frame=f)
cl=S.light('烛光','POINT',(-11.75,-5.55,Z5+1.17),8,(1,.56,.26),.09)
for f in range(222,470,2):cl.data.energy=8*(1+.16*rf.uniform(-1,1))*(.6 if 434<f<444 else 1);cl.data.keyframe_insert('energy',frame=f)
def shoe(b,X,s=1.):
    n=26;P=[(0,1.,0),(.022,1.04,0),(.026,1.0,0),(.045,.98,1),(.062,.90,1),(.078,.74,1),(.088,.52,1),(.092,.30,1)];i0=len(b.v)
    for z,k,up in P:
        for j in range(n):
            t=j/n*6.283;cx,sy=math.cos(t),math.sin(t);lx=.142*k*cx if not up else (.142*k*cx if cx<0 else (.142*(k if z<.05 else k*(1-(z-.05)*11))*cx));wy=.047*(1+.10*cx)*k;b.v.append(X@Vector((lx,wy*sy,z*(1 if cx<.3 or z<.03 else 1-.35*(cx-.3)))))
    for k in range(len(P)-1):
        for j in range(n):b.f.append((i0+k*n+j,i0+k*n+(j+1)%n,i0+(k+1)*n+(j+1)%n,i0+(k+1)*n+j))
WS=S.mat('白鞋',(.70,.69,.65),.45);SO=S.mat('鞋口',(.10,.09,.08),.95);b=B();b2=B();lc=B()
for y,a in((-5.43,-1.62),(-5.45,-1.50)):
    X=Matrix.Translation((-10.93+(0 if y>-5.44 else .125),y,Z5+.008))@Matrix.Rotation(a,4,'Z');shoe(b,X);b2.lathe((0,0,0),[(.0005,.0),(1,.0)],20,Matrix.Identity(3));k=len(b2.v)-40
    for j in range(40):q=b2.v[k+j];b2.v[k+j]=X@Vector((q.x*.045-.012,q.y*.015,.0905))
    for j in range(4):lc.box((.030+j*.017,-.022,.0),(.036+j*.017,.022,.004),X@Matrix.Translation((0,0,.090-j*.011))@Matrix.Rotation(.45,4,'Y'))
b.obj('护工白鞋',WS,True);b2.obj('鞋口',SO);lc.obj('鞋带',S.mat('鞋带',(.8,.79,.75),.8))
b=B();b.box((-11.10,-5.62,Z5+.001),(-10.62,-5.22,Z5+.004));b.obj('垫鞋的报纸',M['报纸'] if '报纸' in M else WS)

def split(ob,mn):
    me=ob.data;ix=[i for i,m in enumerate(me.materials) if m and m.name==mn][0];np_=len(me.polygons);mi=np.empty(np_,np.int32);me.polygons.foreach_get('material_index',mi);P=[me.polygons[i] for i in np.nonzero(mi==ix)[0]];vs=sorted({v for p in P for v in p.vertices});mp={v:i for i,v in enumerate(vs)};co=[me.vertices[v].co.copy() for v in vs];fa=[tuple(mp[v] for v in p.vertices) for p in P]
    for v in vs:me.vertices[v].co.z=-40
    return co,fa
co,fa=split(O['外婆家_墙和家具'],'紫羽绒服');pv=Vector((-8.95,-8.82,Z5+1.88));coat=S.mesh('紫羽绒服',[c-pv for c in co],fa,M['紫羽绒服'],True);coat.location=pv
for f in range(222,470,3):
    t=(f-228)/30;a=.10*math.exp(-t*.55)*math.sin(t*4.3) if t>0 else 0;t=(f-434)/30;a+=.16*math.exp(-t*.8)*math.sin(t*4.6) if t>0 else 0;coat.rotation_euler=(a,a*.25,0);coat.keyframe_insert('rotation_euler',frame=f)
for i in range(4):
    e=M[f'彩灯{i}'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'];S.key(e,'default_value',[(f,24 if (f//18+i)%4 else 2) for f in range(1,601,18)],'CONSTANT')
SL=S.mat('粉拖鞋',(.62,.16,.24),.95);b=B()
for y,a in((-6.36,.12),(-6.56,-.10)):
    X=Matrix.Translation((-12.90,y,Z5+.005))@Matrix.Rotation(math.pi+a,4,'Z');i0=len(b.v)
    for k in range(9):
        for j in range(20):
            u=j/20*6.283;h=[0,.012,.018,.018,.022,.05,.066,.072,.074][k];s=[1,1.03,1,.93,.98,.95,.75,.4,.02][k];ln=.125 if k<4 else .075;b.v.append(X@Vector((.055*(k>=4)+math.cos(u)*ln*s,math.sin(u)*.048*s*(1+.12*math.cos(u)),h)))
    for k in range(8):
        for j in range(20):b.f.append((i0+k*20+j,i0+k*20+(j+1)%20,i0+(k+1)*20+(j+1)%20,i0+(k+1)*20+j))
slp=b.obj('拖鞋',SL,True)

def kit(n,loc,dims,rot=0,parent=None):
    """render script"""
    cn='K06_'+n
    if cn not in C:
        with bpy.data.libraries.load(os.path.join(H,'kit.blend'),link=False) as (a,b_):b_.collections=[cn]
    src=list(C[cn].objects);root=O.new('KIT_'+n,None);sc.collection.objects.link(root);P_=[o.matrix_basis@Vector(q) for o in src if o.type=='MESH' for q in o.bound_box];sz=[max(q[i] for q in P_)-min(q[i] for q in P_) for i in range(3)];mp={}
    for o in src:k=o.copy();mp[o]=k;sc.collection.objects.link(k)
    for o,k in mp.items():k.parent=mp.get(o.parent,root)
    root.scale=[(d/s_ if d else 1) for d,s_ in zip(dims,sz)];root.location=loc;root.rotation_euler=(0,0,rot);root.parent=parent;return root
kit('GothicCommode_01',(-11.76,-5.335,Z5),(1.20,.43,.89));kit('mantel_clock_01',(-11.29,-5.23,Z5+.893),(None,None,None),.12)
for n in('斗柜','抽屉钮'):O[n].hide_render=True;O[n].hide_viewport=True
if G5:
    for o in O:
        if o not in _pre:o.hide_render=o.hide_viewport=True
    for n in('COAT','SCARF'):
        o=G5[n];o.rotation_mode='XYZ';e0=o.rotation_euler.copy();w=4.4 if n=='COAT' else 5.6
        for f in range(222,520,3):
            t=(f-228)/30;a=.05*math.exp(-t*.6)*math.sin(t*w) if t>0 else 0;t=(f-434)/30;a+=.17*math.exp(-t*.7)*math.sin(t*w) if t>0 else 0;o.rotation_euler=(e0.x+a,e0.y+a*.2,e0.z);o.keyframe_insert('rotation_euler',frame=f)
    rf=random.Random(9)
    for k in range(3):
        l=G5[f'L_CANDLE_{k}'];l.data=l.data.copy();e0=l.data.energy*1.6
        for f in range(222,470,2):l.data.energy=e0*(1+.18*rf.uniform(-1,1))*(.45 if 434<f<444 else 1);l.data.keyframe_insert('energy',frame=f)
    G5['L_BULB'].data=G5['L_BULB'].data.copy();S.key(G5['L_BULB'].data,'energy',[(1,2.),(222,2.),(232,9.)],'LINEAR')

class Path:
    def __init__(s,K,end):s.K=K;s.end=end
    def __call__(s,t):
        K=s.K
        if t<=K[0][0]:return Vector(K[0][1])
        for (a,p),(b_,q) in zip(K,K[1:]):
            if t<=b_:
                T=b_-a;u=t-a;p,q=Vector(p),Vector(q);r_=p+(q-p)*(u/T);r_.z=p.z+((q.z-p.z)/T+4.905*T)*u-4.905*u*u;return r_
        p,(t1,q)=Vector(K[-1][1]),s.end;u=min(1,(t-K[-1][0])/(t1-K[-1][0]));return p+(Vector(q)-p)*(1-(1-u)**2)
r0=.0085;f5=Z5+r0;st=lambda i:11.15+(i+1)*rs
f2=3.65+r0;g0=FL+r0
BEAD=Path([(14.44,(-12.53,-6.47,13.40)),(14.63,(-13.24,-7.015,13.05)),(14.84,(-13.62,-6.25,f5)),(15.11,(-14.02,-5.10,f5)),(15.34,(-14.43,-4.10,f5)),(15.55,(-14.815,-3.41,f5+.002)),(16.105,(-16.98,-3.37,11.15+r0)),(16.28,(-17.895,-3.30,11.24)),(16.39,(-17.42,-3.33,11.15+r0)),(16.48,(-17.08,-3.37,11.15+r0)),(16.555,(-16.80,-3.40,11.153+r0)),(17.48,(-15.62,-3.03,6.96)),(18.365,(-14.66,-3.31,f2)),(18.47,(-14.55,-3.19,f2)),(18.53,(-14.525,-3.12,f2)),(18.59,(-14.57,-3.12,f2)),(18.65,(-14.68,-3.20,f2)),(18.70,(-14.79,-3.30,f2)),(19.48,(-15.08,-3.42,g0)),(19.60,(-14.93,-3.40,g0)),(19.66,(-14.87,-3.396,g0))],(19.84,(-14.79,-3.39,g0)))
ch=.040
CUP=Path([(14.43,(-14.50,-5.95,13.232)),(14.55,(-14.745,-5.30,13.52)),(14.86,(-14.42,-4.2,Z5+ch)),(15.12,(-14.60,-2.80,Z5+ch)),(15.32,(-15.03,-2.62,Z5+ch)),(15.67,(-15.745,-2.52,st(4)+ch)),(16.12,(-16.98,-2.6,11.15+ch)),(16.27,(-17.85,-2.85,11.30)),(16.42,(-17.3,-3.15,11.15+ch)),(16.62,(-16.82,-3.40,11.16+ch)),(18.08,(-14.72,-3.52,FL+ch)),(18.42,(-14.40,-3.60,FL+ch)),(18.60,(-14.26,-3.62,FL+ch))],(19.22,(-13.98,-3.66,FL+ch)))
def spin(path,w0,f0,f1,rest,seed,q0=None,kick=(0,)):
    """render script"""
    r=random.Random(seed);q=(q0 or Quaternion()).copy();w=Vector();out=[];C_=[k[0] for k in path.K];n=-1;t1=path.end[0]
    for f in range(f0,f1+1):
        t=(f-1)/30;k=sum(1 for c in C_ if c<=t)-1
        if k!=n and k>=0:
            n=k;v=(path(t+.05)-path(t))/.05;w=Vector((-v.y,v.x,0));w=(w.normalized() if w.length>1e-3 else Vector((1,0,0)))*w0*r.uniform(.6,1.2)+Vector([r.uniform(-1,1)*w0*.4 for _ in range(3)])
        s=max(0,(t1-t)/(t1-C_[-1])) if t>C_[-1] else 1
        out.append((f,path(t),q.copy()));ww=w*s/30
        if ww.length>1e-5:q=Quaternion(ww.normalized(),ww.length)@q
        if rest is not None and t>C_[-1]-.28:q=q.slerp(rest(t),.35)
    return out
b=B();n=[(r0*.18,-r0*.96)]+[(r0*math.cos(a),r0*math.sin(a)) for a in np.linspace(-1.35,1.35,15)]+[(r0*.18,r0*.96),(r0*.18,-r0*.96)];b.lathe((0,0,0),n,28)
def wood():
    m=S.mat('念珠木',(.10,.032,.012),.22,Coat_Weight=.7,Coat_Roughness=.08);nt=m.node_tree;N=nt.nodes;t=N.new('ShaderNodeTexCoord');mp=N.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(900,900,130);z=N.new('ShaderNodeTexNoise');z.inputs['Scale'].default_value=1;z.inputs['Detail'].default_value=5;r=N.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.35;r.color_ramp.elements[0].color=(.018,.006,.003,1);r.color_ramp.elements[1].position=.68;r.color_ramp.elements[1].color=(.27,.085,.026,1);nt.links.new(t.outputs['Object'],mp.inputs[0]);nt.links.new(mp.outputs[0],z.inputs['Vector']);nt.links.new(z.outputs[0],r.inputs[0]);nt.links.new(r.outputs[0],N['Principled BSDF'].inputs['Base Color']);return m
has=lambda n:os.path.exists(os.path.join(P.D,n+'.blend'))
def pmesh(n,ob,sc_=1.,centre=True):
    """render script"""
    me=next(o for o in P._load(n).all_objects if o.name.split('.')[0]==ob).data.copy();a=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',a);a=a.reshape(-1,3)
    if centre:a-=(a.max(0)+a.min(0))/2
    a*=sc_;me.vertices.foreach_set('co',a.ravel());me.update();return me
WD=wood();bead=b.obj('念珠_主',WD,True)
if has('bead_loose'):bead.data=pmesh('bead_loose','BEAD_LOOSE',r0*2/.0104)
bake(bead,spin(BEAD,34,435,601,None,2));vis(bead,435)
BEADFR=lambda f:BEAD((f-1)/30)
b=B();b.lathe((0,0,r0*.9),[(.0006,0),(.0009,.004),(.0004,.009),(.0001,.012)],6,Euler((.5,.2,0)).to_matrix());b.obj('断线',S.mat('棉线',(.5,.42,.3),.9),parent=bead).hide_render=False;vis(O['断线'],435)

cup.location=(-14.50,-5.95,13.165);cup.keyframe_insert('location',frame=1);cup.rotation_quaternion=Quaternion();cup.keyframe_insert('rotation_quaternion',frame=1)
lie=lambda t:Quaternion((0,0,1),2.3+5.5*max(0,19.22-t)**1.4)@Quaternion((1,0,0),math.pi/2)
tc=[(f,p-q@Vector((0,0,.067)),q) for f,p,q in spin(CUP,13,434,601,lie,5)];bake(cup,tc)
b=B();b.lathe((0,0,0),[(.0005,.505),(.150,.505),(.165,.495),(.165,.470),(.150,.462)],24);seat=b.obj('凳面',S.mat('凳面',(.36,.03,.025),.3),True);b=B()
for a in range(4):
    t=a*math.pi/2+.785;p,q=Vector((math.cos(t)*.17,math.sin(t)*.17,0)),Vector((math.cos(t)*.125,math.sin(t)*.125,.465));b.lathe(p,[(.011,0),(.011,(q-p).length)],8,(q-p).to_track_quat('Z','Y').to_matrix())
leg=b.obj('凳腿',M['镀铬'],True);sr=O.new('凳子',None);sc.collection.objects.link(sr);seat.parent=leg.parent=sr;seat.hide_render=leg.hide_render=True;seat.hide_viewport=leg.hide_viewport=True;kit('painted_wooden_stool',(0,0,0),(.33,.33,.515),.3,sr);sr.location=(-14.52,-5.95,Z5)
for f,a,y in((1,0,0),(432,0,0),(436,-.35,.02),(441,-1.05,.10),(446,-1.62,.16),(449,-1.50,.18),(453,-1.60,.19),(470,-1.60,.20)):sr.rotation_euler=(a,0,.1);sr.location=(-14.52,-5.95+y,Z5+(.16*min(1,-a/1.6)));sr.keyframe_insert('rotation_euler',frame=f);sr.keyframe_insert('location',frame=f)
PINK=S.mat('洒出来的奶昔',(.84,.30,.50),.18,Coat_Weight=.8,Subsurface_Weight=.1)
def splat(P,nrm,s,f,seed):
    r=random.Random(seed);T_=Vector(nrm).to_track_quat('Z','Y');b=B()
    for q in range(12):
        a=r.uniform(0,6.283);d=0 if q==0 else s*r.uniform(.6,2.4);rr=s*(r.uniform(.75,1) if q==0 else r.uniform(.05,.28));el=1 if q==0 else r.uniform(1,2.6);c_=Vector((math.cos(a)*d,math.sin(a)*d,0));i=len(b.v);n=16;b.v.append(Vector(P)+T_@(c_+Vector((0,0,.004*min(1,rr/.02)))))
        for j in range(n):
            t=j/n*6.283;e=1+.35*noise.noise((math.cos(t)*1.6+seed,math.sin(t)*1.6,q));l=Vector((math.cos(t)*rr*el*e,math.sin(t)*rr*e,0));l.rotate(Euler((0,0,a)));b.v.append(Vector(P)+T_@(c_+l+Vector((0,0,.0012))))
        b.f+=[(i,i+1+j,i+1+(j+1)%n) for j in range(n)]
    vis(b.obj('奶昔点',PINK,True),f)
fr=lambda t:round(F(t))
splat((-14.797,-5.30,13.52),(1,0,0),.105,fr(14.55),1)
for i in range(5):
    b=B();y=-5.30+(i-2)*.035;b.lathe((0,0,0),[(.0005,0),(.0045,-.02),(.0035,-.5),(.0055,-.99),(.0005,-1.0)],8);o=b.obj('奶昔淌',PINK,True);o.location=(-14.797,y,13.50);S.key(o,'scale',[(fr(14.6),(1,1,.02)),(fr(14.6)+60,(1,1,.18+.07*(i*3%5))),(600,(1,1,.3+.07*(i*3%5)))]);vis(o,fr(14.6))
drops((-14.74,-5.30,13.52),fr(14.55),26,PINK,60,(.3,2.2),(.003,.009),Z5,vmax=2.0)
for i,(t,p,s) in enumerate([(k[0],k[1],s) for k,s in zip(CUP.K[2:],(.06,.05,.035,.045,.035,0,.03,0,.05,.03,0))]):
    if s:g=p[2]-ch;splat((p[0],p[1],g+.0005),(0,0,1),s,fr(t),70+i);drops((p[0],p[1],g),fr(t),8,PINK,80+i,(.5,1.6),(.002,.006),g)

KN=Vector((-12.53,-6.43,13.64));RB=random.Random(12);ros=O.new('念珠串',None);sc.collection.objects.link(ros);ros.parent=D;ros.location=(-.078,-.777,.992);b=B();b.lathe((0,0,0),[(.0005,-.0052),(.0036,-.0036),(.0052,0),(.0036,.0036),(.0005,.0052)],12);bm0=None;pts=[]
for i in range(44):u=i/43*2-1;pts.append(Vector((.012*u,-.052*math.cos(u*math.pi/2)**.7*(1 if u>0 else -1)*1.0,-.40*(1-abs(u)**2.2))))
for i in range(7):pts.append(Vector((0,0,-.41-.013*i)))
for i,p in enumerate(pts):
    o=(b.obj('珠',WD,True) if i==0 else O.new('珠',bm0));bm0=o.data
    if i==0 and has('rosary'):bm0=o.data=pmesh('rosary','BEAD_001',1.15)
    if i:sc.collection.objects.link(o)
    o2=o.copy();sc.collection.objects.link(o2);o.parent=ros;o.location=p;vis(o,1,435)
    if i%3==0:o2.hide_render=True;continue
    o2.parent=None;tr1,_=sim(KN+p,(RB.uniform(-3.4,.4),RB.uniform(-1.6,.6),RB.uniform(-.2,2.2)),(5,5,5),435,500,.0052,Quaternion(),.5,xr=(-14.72,-9.),flat=False,roll=True);bake(o2,tr1);vis(o2,435)
b=B();b.box((-.004,-.0035,-.052),(.004,.0035,.012));b.box((-.018,-.003,-.016),(.018,.003,-.008));x_=b.obj('小十字架',WD,bev=.001,parent=ros);x_.location=(0,0,-.505)
if has('rosary'):x_.data=pmesh('rosary','CRUCIFIX',1.,False);x_.location=(0,0,-.496);x_.rotation_euler=(Matrix.Rotation(-math.pi/2,3,'Z')@Matrix.Rotation(math.pi/2,3,'X')).to_euler();x_.modifiers.clear()
vis(x_,1,435)
b=B();b.v=[c.v for c in ()] if False else [];cx=b.obj if False else None
cu_=bpy.data.curves.new('念珠线','CURVE');cu_.dimensions='3D';cu_.bevel_depth=.0007;sp_=cu_.splines.new('POLY');sp_.points.add(len(pts)-1)
for q,p in zip(sp_.points,pts):q.co=(*p,1)
cu_.materials.append(S.mat('念珠线',(.05,.03,.02),.8));o=O.new('念珠线',cu_);sc.collection.objects.link(o);o.parent=ros;vis(o,1,435)
for f in range(224,436,4):t=(f-236)/30;a=.5*math.exp(-t*.9)*math.sin(t*6.2) if t>0 else .2*(f-224)/12;ros.rotation_euler=(a*.4,a+.03*math.sin(f*.11),.25);ros.keyframe_insert('rotation_euler',frame=f)

K=lambda f,p,l,**k:dict(f=f,pos=p,look=l,**k)
KEYS=[K(1,(-14.42,-4.02,10.20),(-15.6,-4.20,10.30),lens=36),K(20,(-15.02,-4.02,10.60),(-16.2,-4.2,10.78)),K(42,(-15.85,-4.0,11.14),(-17.1,-3.95,11.17)),K(57,(-16.66,-4.12,11.37),(-17.3,-3.0,11.13)),K(72,(-17.12,-3.86,11.40),(-17.05,-2.7,11.16)),K(86,(-17.3,-3.2,11.36),(-16.5,-2.55,11.38)),
 K(98,(-17.12,-2.72,11.56),(-15.9,-2.6,11.86)),K(114,(-16.2,-2.62,12.18),(-14.95,-2.62,12.55)),K(128,(-15.30,-2.62,12.80),(-14.2,-2.9,12.70)),K(138,(-14.78,-2.62,12.88),(-14.12,-3.5,12.68)),K(150,(-14.36,-3.12,12.83),(-14.0,-5.1,12.68)),K(164,(-14.10,-4.45,12.78),(-13.75,-6.4,12.68)),
 K(184,(-14.18,-5.42,12.745),(-13.47,-6.6,12.69),lens=36),K(204,(-14.20,-5.70,12.735),(-13.40,-6.62,12.70)),K(224,(-14.19,-5.86,12.735),(-13.36,-6.62,12.72)),K(236,(-14.14,-5.98,12.76),(-13.2,-6.62,12.80)),K(248,(-13.86,-6.28,13.05),(-12.4,-6.72,13.25)),
 K(264,(-13.20,-6.62,13.62),(-11.2,-6.95,13.70),lens=34),K(282,(-12.35,-6.82,13.90),(-10.9,-6.1,14.0),lens=36),K(300,(-11.95,-6.78,14.02),(-11.78,-5.1,14.14),lens=36),K(322,(-11.86,-6.45,13.98),(-11.80,-5.1,14.02),lens=40),K(346,(-11.72,-6.08,13.74),(-11.96,-5.25,13.62),lens=46),K(368,(-11.42,-6.16,13.16),(-11.35,-5.42,12.74),lens=46),K(379,(-11.38,-6.18,13.10),(-11.35,-5.42,12.72),lens=46),
 K(399,(-11.70,-6.82,13.56),(-12.53,-6.43,13.44),lens=46),K(410,(-12.02,-6.86,13.50),(-12.54,-6.43,13.38),lens=48),K(421,(-12.95,-6.72,13.42),(-14.4,-6.1,13.24),lens=46),K(431,(-13.86,-6.44,13.36),(-14.56,-5.91,13.24),lens=46),K(438,(-14.02,-6.40,13.33),(-14.70,-5.62,13.42),lens=42),K(443,(-13.90,-6.60,13.14),(-14.45,-5.40,12.98),lens=46)]
AZ=[(448,(92.,)),(460,(113.,)),(466,(150.,)),(471,(180.,)),(484,(184.,)),(498,(202.,)),(512,(150.,)),(526,(88.,)),(540,(14.,)),(551,(10.,)),(558,(54.,)),(563,(54.,)),(575,(16.,)),(588,(4.,)),(601,(-10.,))]
PT=[(448,(-13.,)),(460,(-14.,)),(466,(-24.,)),(474,(-48.,)),(484,(-30.,)),(491,(-40.,)),(499,(-66.,)),(512,(-78.,)),(526,(-66.,)),(536,(-72.,)),(546,(-44.,)),(553,(-16.,)),(560,(-17.,)),(571,(-60.,)),(579,(-60.,)),(586,(-27.,)),(595,(-10.,)),(601,(-8.,))]
DD=[(448,(.85,)),(460,(.55,)),(474,(.52,)),(484,(.82,)),(494,(.52,)),(526,(.50,)),(541,(.52,)),(551,(.82,)),(559,(.52,)),(574,(.52,)),(585,(.86,)),(593,(.52,)),(601,(.52,))]
LN=[(448,(48.,)),(460,(58.,)),(515,(56.,)),(553,(58.,)),(590,(62.,)),(601,(70.,))]
def sm(f):
    k=1.6+1.2*math.exp(-((f-490)/5.)**2);w=[math.exp(-(i/k*1.5)**2) for i in range(-9,10)];return sum((BEADFR(min(601,f+i))*w[i+9] for i in range(-9,10)),Vector())/sum(w)
for f in range(448,602):
    az,pt,d=math.radians(S._hermite(AZ,f)[0]),math.radians(S._hermite(PT,f)[0]),S._hermite(DD,f)[0];v=Vector((math.cos(az)*math.cos(pt),math.sin(az)*math.cos(pt),math.sin(pt)));p=sm(f);up=(Vector((0,0,1))-v*v.z).normalized();c=p-v*d;c.z=max(c.z,(FL if p.z<3 else -9)+.035);KEYS.append(K(f,tuple(c),tuple(p+up*d*.03),lens=S._hermite(LN,f)[0]))
def smooth(KEYS,sg):
    """render script"""
    ln=29.;K2=[]
    for k in KEYS:ln=k.get('lens',ln);K2.append(dict(k,lens=ln))
    Pp=[(k['f'],tuple(k['pos'])) for k in K2];L_=[(k['f'],tuple(k['look'])) for k in K2];E=[(k['f'],(k['lens'],)) for k in K2];A=np.array([S._hermite(Pp,f)+S._hermite(L_,f)+S._hermite(E,f) for f in range(1,602)]);out=[]
    for i in range(601):
        s_=sg(i+1);w=np.exp(-.5*((np.arange(601)-i)/s_)**2);v=(A*w[:,None]).sum(0)/w.sum();v[2]=max(v[2],FL+.04);out.append(K(i+1,tuple(v[:3]),tuple(v[3:6]),lens=float(v[6])))
    return out
KEYS=smooth(KEYS,lambda f:float(np.interp(f,(1,415,433,444,456,601),(4,4,2.6,2.6,1.6,1.6))))
S.camera_path(cam,KEYS,hand=.8,seed=6);cam.data.clip_start=.01
def shake2(f0,amp,n,seed):
    r=random.Random(seed);cam.delta_location=(0,0,0);cam.keyframe_insert('delta_location',frame=f0-1)
    for i in range(0,n,3):a=amp*(1-i/n)**2;cam.delta_location=[r.uniform(-a,a) for _ in range(3)];cam.keyframe_insert('delta_location',frame=f0+i+1)
    cam.delta_location=(0,0,0);cam.keyframe_insert('delta_location',frame=f0+n)
for f in range(1,200,4):
    a=.013*min(1,(200-f)/30);cam.delta_location=(0,0,a*math.sin(f/30*2*math.pi*2.0));cam.keyframe_insert('delta_location',frame=f)
cam.delta_location=(0,0,0);cam.keyframe_insert('delta_location',frame=201);shake2(433,.045,12,3)

GONE=fr(18.50)
e=B();e.lathe((0,0,0),[(.0085,0),(.0005,.0015)],14,Euler((0,-math.pi/2,0)).to_matrix());e=e.obj('猫眼亮',S.mat('猫眼亮',(1,1,1),emit=(.88,.96,1),strength=420));e.location=(-13.302,-.20,5.15);vis(e,505,GONE)
hl=S.light('猫眼光','SPOT',(-13.33,-.20,5.15),28,(.86,.95,1),.006,look=(-14.8,-2.2,4.75),blend=.3,angle=24);vis(hl,505,GONE)
b=B();b.box((-13.33,-.63,3.655),(-13.28,.23,3.668));WL=S.mat('2C门缝',(1,1,1),emit=(.88,.96,1),strength=60);vis(b.obj('2C缝_整',WL),505,GONE+1)
b=B()
for a,c in((-.63,-.36),(-.25,-.12),(-.01,.23)):b.box((-13.33,a,3.655),(-13.28,c,3.668))
vis(b.obj('2C缝_有脚',WL),GONE+1)
l=S.light('2C门缝灯','AREA',(-13.34,-.2,3.69),5,(.88,.96,1),.8,look=(-14.6,-.6,3.65));l.data.shape='RECTANGLE';l.data.size_y=.03
O['灯_楼道2'].data.energy;

O['灯_门厅'].data.energy=3
rd=S.light('尾灯红','AREA',(-7.9,-3.0,1.15),22,(1,.015,.008),.20,look=(-13.5,-3.45,.65));rd.data.shape='DISK'
S.light('路灯进门','AREA',(-7.7,-3.9,2.3),26,(1,.50,.18),.5,look=(-12.0,-3.35,.65)).visible_camera=False
for n,vv in(('大门_左扇',((1,-1.05),(520,-1.10),(560,-1.25),(601,-1.02))),('大门_右扇',((1,.75),(540,.80),(575,.95),(601,.78)))):
    o=O[n];o.animation_data_clear()
    for f,v in vv:o.rotation_euler.z=v;o.keyframe_insert('rotation_euler',index=2,frame=f)
r=random.Random(5);SN=S.mat('屋里的雪',(.9,.93,.96),.8)
for k in range(30):
    b=B()
    for i in range(14):s=r.uniform(.0015,.0035);b.lathe((r.uniform(-.7,.7),r.uniform(-.5,.5),r.uniform(-.4,.4)),[(.0003,-s),(s,0),(.0003,s)],5)
    o=b.obj('飘进来的雪',SN,True);x=r.uniform(-14.6,-8.6);y=CY+r.uniform(-.35,.35);z=r.uniform(.9,2.2)
    for f in(520,540,560,580,601):t=(f-520)/30;o.location=(x-1.1*t+.1*math.sin(f+k),y+.13*math.sin(f*.09+k),z-.32*t);o.keyframe_insert('location',frame=f)
    S.linear(o);vis(o,540)
def slush(name,n,area,seed,hs=(.004,.014)):
    r=random.Random(seed);b=B()
    for i in range(n):
        x,y=r.uniform(*area[0]),r.uniform(*area[1]);s=r.uniform(.006,.028)*(1 if r.random()<.85 else 1.7);h=r.uniform(*hs);i0=len(b.v);m=18
        for k,(a,zz) in enumerate(((1,0),(.94,.4),(.74,.75),(.42,.95))):
            for j in range(m):
                t=j/m*6.283;e=1+.6*noise.noise((math.cos(t)*1.7+i*3.1,math.sin(t)*1.7,k*.3))+.25*noise.noise((math.cos(t)*5+i,math.sin(t)*5,k));b.v.append(Vector((x+math.cos(t)*s*a*e*1.25,y+math.sin(t)*s*a*e,.6502+h*zz*(1+.9*noise.noise((j*.9,i,k*.8))))))
        for k in range(3):
            for j in range(m):b.f.append((i0+k*m+j,i0+k*m+(j+1)%m,i0+(k+1)*m+(j+1)%m,i0+(k+1)*m+j))
        b.f.append(tuple(i0+3*m+j for j in range(m)))
    b.obj(name,SLUSH,True)
slush('雪泥1',14,((-15.6,-13.6),(CY-.34,CY-.20)),1);slush('雪泥2',18,((-15.6,-13.5),(CY+.22,CY+.8)),2);slush('雪泥3',110,((-13.2,-8.9),(CY-.75,CY+.75)),3,(.006,.022))
WATER=S.mat('水珠',(.9,.95,1),.02,Transmission_Weight=1.,IOR=1.33)
for t,p,n in((19.48,BEAD.K[-3][1],14),(18.08,CUP.K[-3][1],20),(18.42,CUP.K[-2][1],12),(19.60,BEAD.K[-2][1],6)):drops((p[0],p[1],.655),fr(t),n,WATER,100+n,(.5,1.7),(.0012,.004))
bl_=S.light('珠子上的暖光','AREA',(0,0,0),.22,(1,.58,.26),.28);bl_.visible_camera=False
for f in range(446,602):
    az=math.radians(S._hermite(AZ,max(448,f))[0]);p=BEADFR(f);q=p+Vector((math.cos(az+.7)*.30,math.sin(az+.7)*.30,.30));bl_.location=q;bl_.rotation_mode='QUATERNION';k=(p-q).to_track_quat('-Z','Y');bl_.rotation_quaternion=k;bl_.keyframe_insert('location',frame=f);bl_.keyframe_insert('rotation_quaternion',frame=f)
S.linear(bl_);vis(bl_,446)

for y,e_ in (() if R_ else ((-6.6,1.),(-.2,.7))):
    b=B();b.box((-13.33,y-.42,9.655),(-13.285,y+.42,9.666));b.obj('四楼门缝',S.mat('四楼门缝光',(1,.6,.3),emit=(1,.50,.16),strength=22));l=S.light('四楼门缝灯','AREA',(-13.35,y,9.69),2.2*e_,(1,.55,.2),.8,look=(-14.6,y+(.9 if y<-3 else -.9),9.66));l.data.shape='RECTANGLE';l.data.size_y=.03
fk=S.light('井底冷光','AREA',(-15.9,-2.45,2.1),2.2,(.72,.95,1),.25,look=(-14.7,-3.45,.66));fk.visible_camera=False

S.key(sc.view_settings,'exposure',[(1,2.6),(40,2.5),(80,2.0),(300,2.0),(345,2.5),(385,2.4),(425,2.0),(601,2.0)],'LINEAR')

T.speak('Wilson','外婆……',en='Abuela…',start=F(6.2),dur=36,loc=(0,0,-50),rot=(0,0,0),light=False);T.name_card('Wilson',start=F(6.2),end=F(7.7),loc=(0,0,-50),title='Wilson　17岁')
T.name_card('外婆',start=F(7.9),end=F(10.6),loc=(0,0,-50),title='Altagracia Peralta　Wilson 的外婆，71岁')
T.narr('他的外婆做了24年居家护工，送走过31位老人。',F(8.6),F(12.6))
T.speak('外婆','你就把人家一个人扔在楼下？',en='¿Y lo dejaste solo allá abajo?',start=F(15.6),dur=78,loc=(0,0,-50),rot=(0,0,0),light=False)

if 'SR_wall' in M:
    N_=M['SR_wall'].node_tree.nodes
    for n_,A_,B_ in(('Mix.015',(.085,.080,.055,1),(.125,.105,.07,1)),('Mix.003',(.24,.19,.125,1),(.16,.125,.085,1))):
        if n_ in N_:
            for k_,c_ in((  'A',A_),('B',B_)):
                q=next((x for x in N_[n_].inputs if x.name==k_ and x.type=='RGBA' and not x.is_linked),None)
                if q:q.default_value=c_

def grainy(m,sc_,bump,var,rv=.12):
    if not m or not m.use_nodes or 'Principled BSDF' not in m.node_tree.nodes:return
    nt=m.node_tree;N=nt.nodes;L=nt.links;p=N['Principled BSDF'];g=N.new('ShaderNodeTexCoord');n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc_;n.inputs['Detail'].default_value=6;L.new(g.outputs['Object'],n.inputs['Vector'])
    if not p.inputs['Normal'].is_linked:b=N.new('ShaderNodeBump');b.inputs['Strength'].default_value=bump;b.inputs['Distance'].default_value=.001;L.new(n.outputs[0],b.inputs['Height']);L.new(b.outputs[0],p.inputs['Normal'])
    if not p.inputs['Base Color'].is_linked:
        c=list(p.inputs['Base Color'].default_value);r_=N.new('ShaderNodeValToRGB');r_.color_ramp.elements[0].position=.3;r_.color_ramp.elements[1].position=.7;r_.color_ramp.elements[0].color=[x*(1-var) for x in c[:3]]+[1];r_.color_ramp.elements[1].color=c;L.new(n.outputs[0],r_.inputs[0]);L.new(r_.outputs[0],p.inputs['Base Color'])
    if not p.inputs['Roughness'].is_linked:
        v=p.inputs['Roughness'].default_value;r_=N.new('ShaderNodeMapRange');r_.inputs[3].default_value=max(.02,v-rv/2);r_.inputs[4].default_value=min(1,v+rv);L.new(n.outputs[0],r_.inputs[0]);L.new(r_.outputs[0],p.inputs['Roughness'])
for n_,a_ in(('奶昔杯',(38,.12,.10,.10)),('杯盖',(55,.10,.02,.10)),('白鞋',(70,.35,.28,.2)),('鞋口',(260,.5,.4)),('鞋带',(420,.5,.35)),('报纸',(45,.4,.35)),(PINK.name,(90,.25,.16,.12))):grainy(M.get(n_),*a_)
for m_ in GL:grainy(m_,60,.12,.15)
for o in O:
    if o.name.startswith('雪渣') and o.data and o.data.materials:grainy(o.data.materials[0],180,.6,.3);break
look.wear(1.0,skip=(*{m.name for o in (G5 or {}).values() if o.type=='MESH' for m in o.data.materials if m},*{m.name for o in (C['HERO_hearse'].all_objects if CAR else ()) if o.type=='MESH' for m in o.data.materials if m},'ROSARY','弥撒卡','圣母','鞋印','奶昔','热气','猫眼','彩灯','烛','六角','积水','化雪','杯','吸管'))
look.haze(.012,box=((-17.9,-7.9,.7),(-8.9,1.1,18.3)),color=(1,1,1))
look.camera(cam,focus=[(1,(-15.6,-4.22,10.2)),(30,(-16.6,-4.2,11.0)),(55,(-17.2,-3.4,11.15)),(80,(-16.9,-2.7,11.15)),(105,(-15.8,-2.6,12.0)),(130,(-14.4,-2.9,12.65)),(150,(-14.0,-4.6,12.65)),(180,(-13.8,-6.4,12.66)),(230,(-13.7,-6.5,12.66)),(256,(-11.5,-6.8,13.5)),(296,(-11.8,-5.1,14.1)),(326,(-11.8,-5.1,14.0)),(344,(-11.96,-5.25,13.6)),(366,(-11.35,-5.45,12.72)),(384,(-11.35,-5.45,12.72)),(396,(-12.54,-6.43,13.42)),(411,(-12.54,-6.43,13.38)),(424,(-14.5,-5.95,13.25)),(436,(-14.6,-5.6,13.3)),(447,bead)],depth=.20,frames=(1,447))
look.camera(cam,focus=bead,depth=.12,frames=(448,FR))
T.finish(cam)
