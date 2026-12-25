"""render script"""
import sys,os;R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))));sys.path.insert(0,R+'/lib');from s09 import *
import numpy as np,bmesh
N=540;begin(N);rnd=random.Random(904)
HX,HY0=-1.75,-204.
def hy(f):
    t=(f-1)/FPS
    return HY0+8*t if t<=7 else spline([(6,HY0+48),(7,HY0+56),(9,-134.5),(12,-119.5),(15,-106.5),(18,-94),(18.4,-92.3)],t)
hearse(N,hy);root=O['灵车_根'];signal([(0,1)])
hx=lambda f:HX
bake(root,N,lambda f:(hx(f)+noise.noise(V((f*.02,1.5,0)))*.05,hy(f),.10+noise.noise(V((f*.13,7,0)))*.008),('location',))

def new(n,v,F,ms,mi=None,uv=None,smooth=False):
    me=D.meshes.new(n);me.from_pydata(v,[],F)
    for m in(ms if isinstance(ms,(list,tuple)) else [ms]):me.materials.append(m)
    if mi:me.polygons.foreach_set('material_index',mi)
    if uv:me.uv_layers.new(name='UVMap').data.foreach_set('uv',np.array(uv,np.float32).ravel())
    if smooth:me.polygons.foreach_set('use_smooth',[True]*len(F))
    me.update();o=O.new(n,me);S.collection.objects.link(o);return o
def box(n,x0,x1,y0,y1,z0,z1,m,bev=0.):
    v=[(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)];o=new(n,v,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m)
    if bev:b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=3
    return o
def tube(n,P,r,m,res=3):
    c=D.curves.new(n,'CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=res;s=c.splines.new('POLY');s.points.add(len(P)-1)
    for q,p in zip(s.points,P):q.co=(*p,1)
    c.materials.append(m);o=O.new(n,c);S.collection.objects.link(o);return o
def pm(n,c,rough=.6,metal=0.,e=0.,ec=None,**k):
    m=D.materials.new(n);b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal;b.inputs['Emission Color'].default_value=(*(ec or c),1);b.inputs['Emission Strength'].default_value=e
    for a,v in k.items():b.inputs[a.replace('_',' ')].default_value=v
    return m
def light(n,typ,loc,e,c,size=.2,rot=None,**k):
    l=D.lights.new(n,typ);l.energy=e;l.color=c
    if typ=='AREA':l.shape='RECTANGLE';l.size,l.size_y=size if isinstance(size,tuple) else (size,size)
    else:l.shadow_soft_size=size
    for a,v in k.items():setattr(l,a,v)
    o=O.new(n,l);S.collection.objects.link(o);o.location=loc
    if rot:o.rotation_euler=rot
    return o
def key(o,path,K,interp='LINEAR'):
    """render script"""
    for t,v in K:setattr(o,path,v);o.keyframe_insert(path,frame=fr(t))
    for fc in _curves_(o):
        if fc.data_path==path:
            for k in fc.keyframe_points:k.interpolation=interp
import s09;_curves_=lambda o:s09._curves(o.animation_data.action)
def show(o,a=None,b=None):
    if a is not None:step(o,'hide_render',0,True);step(o,'hide_render',round(fr(a)),False)
    else:step(o,'hide_render',0,False)
    if b is not None:step(o,'hide_render',round(fr(b)),True)
IRON=D.materials['黑铁'];SNOW=D.materials['雪'];import mad_detail as MD

MD.no_people()
def drop_pts(o,cond):
    at=o.data.attributes['sc'].data
    for v in o.data.vertices:
        if cond(v.co):at[v.index].vector=(1e-4,)*3
MD.real_night(-212.,-140.,lamps=1.15,banks=False,dead=.15,mist=(35.,300.))
MD._realground(-140.,-60.,True,MD.LANES,True,True,21)
MD.windows(-196,-88,sides=(1,));MD.curb(-206,-88);MD.hearse_detail(drops=0,crust=0,frames=330)
MD.facade(9.3,46.,20.,99.,skip=[(23.76,94.34)],icicles=1.)

GREEN=pm('路牌绿',(.004,.13,.05),.38,e=.10);WHITE=pm('路牌白',(.9,.92,.9),.4,e=.55)
sy,sx,sz=-166.9,5.0,3.35;W2,H2=1.12,.52
tube('路牌杆',[(8.75,sy,0),(8.75,sy,4.35)],.06,IRON);tube('路牌臂',[(8.75,sy,4.12),(3.75,sy,4.2)],.035,IRON);tube('路牌斜撑',[(8.75,sy,3.5),(7.95,sy,4.13)],.02,IRON)
box('路牌',sx-W2,sx+W2,sy-.012,sy+.012,sz,sz+H2,GREEN,.008)
for q in((-W2+.03,W2-.03,.03,.045),(-W2+.03,W2-.03,H2-.045,H2-.03),(-W2+.03,-W2+.045,.03,H2-.03),(W2-.045,W2-.03,.03,H2-.03)):box('路牌边',sx+q[0],sx+q[1],sy-.016,sy-.012,sz+q[2],sz+q[3],WHITE)
import text3d as T3
c=D.curves.new('路牌字','FONT');c.body='E 72 St';c.font=T3.font('NotoSansSC-Bold.otf');c.size=.47;c.align_x='CENTER';c.extrude=.002;c.materials.append(WHITE);o=O.new('路牌字',c);S.collection.objects.link(o);o.location=(sx,sy-.017,sz+.095);o.rotation_euler=(math.pi/2,0,0)
for xx in(-.8,.8):tube('路牌吊',[(sx+xx,sy,sz+H2),(sx+xx,sy,4.16)],.012,IRON)
box('路牌雪',sx-W2-.01,sx+W2+.01,sy-.035,sy+.035,sz+H2,sz+H2+.055,SNOW,.02)

XW=12.2;T_OPEN=16.5
from props09 import hero_window as HW,tablet as TB
W28=HW.build(side='outside');HW.open_curtain(fr(T_OPEN),fr(17.2))

l_=W28['台灯光'];l_.data.energy*=.09;l_.data.shadow_soft_size=.03;l_.location.z-=.075
for o in W28['集'].objects:
    if any(k in o.name for k in('pr_device','灯泡')):o.hide_render=True
pad=HW.tablet(tilt=74,power=.4,size=12.9)
TB.animate(pad,[dict(name='灵车',color='蓝',path=[(0,('麦迪逊',71.2)),(5,('麦迪逊',72.)),(18,('麦迪逊',74.9))],trail=('麦迪逊',66.),size=2.2)],width=[(0,420.),(18,420.)],center='follow',frames=N)

class GN:
    def __init__(s,name):
        s.g=D.node_groups.new(name,'GeometryNodeTree');s.g.interface.new_socket('G',in_out='OUTPUT',socket_type='NodeSocketGeometry');s.N=s.g.nodes
        me=D.meshes.new(name);s.o=O.new(name,me);S.collection.objects.link(s.o);s.o.modifiers.new('GN','NODES').node_group=s.g;s.T=s.nd('GeometryNodeInputSceneTime').outputs['Seconds']
    def nd(s,t,**k):
        x=s.N.new(t)
        for a,v in k.items():setattr(x,a,v)
        return x
    def put(s,v,i):
        if isinstance(v,(int,float,tuple)):i.default_value=v
        else:s.g.links.new(v,i)
    def ma(s,op,*a):
        x=s.nd('ShaderNodeMath',operation=op)
        for v,i in zip(a,x.inputs):s.put(v,i)
        return x.outputs[0]
    def vm(s,op,*a):
        x=s.nd('ShaderNodeVectorMath',operation=op)
        for v,i in zip(a,x.inputs):s.put(v,i)
        return x.outputs['Value'] if op in('LENGTH','DISTANCE') else x.outputs[0]
    def sc(s,v,f):
        x=s.nd('ShaderNodeVectorMath',operation='SCALE');s.put(v,x.inputs[0]);s.put(f,x.inputs['Scale']);return x.outputs[0]
    def rv(s,a,b,seed):
        r=s.nd('FunctionNodeRandomValue',data_type='FLOAT_VECTOR' if isinstance(a,tuple) else 'FLOAT');i=[k for k in r.inputs if k.enabled];i[0].default_value=a;i[1].default_value=b;r.inputs['Seed'].default_value=seed;return [k for k in r.outputs if k.enabled][0]
    def xyz(s,*a):
        x=s.nd('ShaderNodeCombineXYZ')
        for v,i in zip(a,x.inputs):s.put(v,i)
        return x.outputs[0]
    def sep(s,v):
        x=s.nd('ShaderNodeSeparateXYZ');s.put(v,x.inputs[0]);return x.outputs
    def rng(s,v,a,b,c=0.,d=1.):
        x=s.nd('ShaderNodeMapRange')
        for q,i in zip((v,a,b,c,d),x.inputs):s.put(q,i)
        return x.outputs[0]
    def loc(s,ob):
        x=s.nd('GeometryNodeObjectInfo');x.transform_space='ORIGINAL';x.inputs[0].default_value=ob;return x.outputs['Location']
    def end(s,n,pos,rad,m):
        l=s.nd('GeometryNodeMeshLine');l.inputs['Count'].default_value=n;p=s.nd('GeometryNodeMeshToPoints');s.put(l.outputs[0],p.inputs[0]);s.put(pos,p.inputs['Position']);s.put(rad,p.inputs['Radius']);q=s.nd('GeometryNodeSetMaterial');s.put(p.outputs[0],q.inputs[0]);q.inputs['Material'].default_value=m;s.put(q.outputs[0],s.nd('NodeGroupOutput').inputs[0])
FLK=D.materials['雪花']
def powder(name,n,life,vlo,vhi,r0,r1,seed,yo=-2.51,cen=0.):
    g=GN(name);A=g.ma('FRACT',g.ma('ADD',g.ma('DIVIDE',g.T,life),g.rv(0.,1.,seed)));a=g.ma('MULTIPLY',A,life);side=g.ma('SUBTRACT',g.ma('MULTIPLY',g.ma('GREATER_THAN',g.rv(0.,1.,seed+1),.5),1.68),.84)
    v=g.rv(vlo,vhi,seed+2);w=g.sc(g.rv((-1.,-1.,-.5),(1.,1.,.8),seed+3),g.ma('MULTIPLY',a,.5));base=g.vm('ADD',g.loc(root),g.vm('ADD',g.xyz(side,yo,.02),g.rv((-.11,-.10,-.03),(.11,.10,.08),seed+4)))
    p=g.vm('ADD',g.vm('ADD',base,g.sc(v,a)),g.vm('ADD',w,g.xyz(0.,0.,g.ma('MULTIPLY',g.ma('MULTIPLY',a,a),-1.35))));q=g.sep(p);p=g.xyz(q[0],q[1],g.ma('MAXIMUM',q[2],.12))
    g.end(n,p,g.ma('MULTIPLY',g.rv(r0,r1,seed+5),g.ma('MULTIPLY',g.rng(A,.05,.15),g.rng(A,.93,.55))),FLK)

    show(g.o,None,10.2)
powder('雪粉_后细',26000,1.05,(-.75,-9.0,.3),(.75,-5.0,2.5),.003,.009,91);powder('雪粉_后块',1800,.75,(-.7,-9.5,.8),(.7,-5.5,3.1),.008,.022,97)
powder('雪粉_前细',34000,.8,(-.2,-8.6,.2),(1.0,-5.2,1.9),.003,.009,111,1.12);powder('雪粉_前块',2600,.6,(-.2,-8.8,.5),(1.1,-5.2,2.3),.006,.018,117,1.12)
def camsnow(cam,n,h,r0,r1,seed):
    g=GN('雪_跟镜头');cl=g.loc(cam);p0=g.rv((-h[0],-h[1],-h[2]),h,seed);vel=g.rv((-.9,-.7,-2.0),(.3,.6,-1.0),seed+1);ph=g.rv((0.,0.,0.),(6.28,6.28,6.28),seed+2);sw=g.sc(g.vm('SINE',g.vm('ADD',g.xyz(g.ma('MULTIPLY',g.T,2.1),g.ma('MULTIPLY',g.T,1.7),g.ma('MULTIPLY',g.T,1.1)),ph)),.13)
    q=g.vm('SUBTRACT',g.vm('ADD',g.vm('ADD',p0,g.sc(vel,g.T)),sw),cl);rel=g.vm('WRAP',q,h,tuple(-x for x in h));u=g.sep(g.vm('ABSOLUTE',g.vm('DIVIDE',rel,h)));m=g.ma('MAXIMUM',g.ma('MAXIMUM',u[0],u[1]),u[2])
    wp=g.vm('ADD',rel,cl);wz=g.sep(wp);nearw=g.ma('LESS_THAN',wz[0],12.1)
    g.end(n,wp,g.ma('MULTIPLY',g.ma('MULTIPLY',g.rv(r0,r1,seed+3),nearw),g.ma('MULTIPLY',g.rng(m,.88,.70),g.rng(g.vm('LENGTH',rel),1.4,3.))),FLK)

Y=lambda t,d:hy(fr(t))+d
s5=lambda x,a,b:(lambda u:u*u*u*(u*(6*u-15)+10))(max(0.,min(1.,(x-a)/(b-a))))

K=[(0.0, 0.35,Y(0,.10),.38,   42,   4, 38),
   (0.9, 0.38,Y(.9,-.30),.38, 36,   4, 38),
   (2.2, 0.55,Y(2.2,-2.2),.40, 21,  5, 37),
   (3.5, 0.85,Y(3.5,-5.0),.47, 6,   7, 33),
   (4.7, 1.00,Y(4.7,-6.6),.60,-3,   9, 29),
   (5.8, 0.90,Y(5.8,-7.0),.80, 5,   6, 29),
   (6.6, 1.40,Y(6.6,-5.4),1.30, 9,  3, 29),
   (7.4, 2.90,Y(7.4,-1.6),2.4, 10,  0, 29),
   (8.2, 4.05,Y(8.2,4.0),4.0,   10,  0, 29),
   (9.0, 4.40,Y(9.0,10.5),5.8,  10,  0, 29),
   (10.2,4.30,Y(10.2,20.),7.5, 10,  0, 29)]
KP=[(fr(k[0]),k[1:4]) for k in K];KA=[(fr(k[0]),(k[4],k[5],k[6])) for k in K];FO=[(1,1.75),(fr(1.),2.1),(fr(1.6),2.9),(fr(2.2),3.8),(fr(2.8),5.1),(fr(3.5),7),(fr(4.6),7.5),(fr(5.6),8),(fr(8),9)]

_B=[0.];_n=2000
for i_ in range(_n):u_=(i_+.5)/_n;_B.append(_B[-1]+u_**3.2*(1-u_)**2.1)
def rise(t,a=7.2,b=16.1):
    u=max(0.,min(1.,(t-a)/(b-a)))*_n;i_=min(_n-1,int(u));return (_B[i_]+(_B[i_+1]-_B[i_])*(u-i_))/_B[-1]
WIN=V((14.05,23.93,94.93));CARP=lambda f:V((hx(f),hy(f)+.5,1.))
def ang(d):
    y=math.degrees(math.atan2(-d.x,d.y));return (y+360 if y<-20 else y),math.degrees(math.asin(d.normalized().z))
def raw(f):
    """render script"""
    t=(f-1)/FPS;l=spline(KP,f);a=spline(KA,f)
    g=s5(t,8.2,12.6);yh=23.2+.8*s5(t,14.4,19.)-14.*(1-s5(t,10.4,15.6))
    x=l.x+(10.25-l.x)*s5(t,9.2,12.2)-3.15*s5(t,13.6,16.6)+2.3*s5(t,15.9,18.7);z=l.z+(94.98-l.z)*rise(t);p=V((x,l.y+(yh-l.y)*g,z))
    car=CARP(f);cy,cq=ang(car-p);w=s5(t,6.0,8.2);cy+=5.5*s5(t,10.4,12.4);cq+=4.*(1-s5(t,9.,11.5))+2.5*s5(t,11.,13.)
    y=a.x+(cy-a.x)*w;q=a.y+(cq-a.y)*w;wy,wq_=ang(WIN-p);u=s5(t,13.05,16.5)*.2+sm(t,13.05,16.5)*.8;y=y+(wy-y)*u;q=q+(wq_-q)*u
    L=a.z+9.*s5(t,8.6,12.)+24.*s5(t,11.6,13.9)-22.*s5(t,13.1,14.5)+8.*s5(t,14.8,16.6)+19.*s5(t,15.9,18.8)
    fd=max(1.,spline(FO,f));fd=fd+((car-p).length-fd)*s5(t,7.6,8.8);fd=fd+((WIN-p).length-fd)*s5(t,14.2,15.4);return p,y,q,L,fd

SG1,SG2=.42,.34
_R=[raw(f) for f in range(0,N+3)]
def view(f):
    t=(f-1)/FPS;sg=.1+SG1*sm(t,5.9,7.3)*(1-sm(t,9.2,11.))+SG2*sm(t,12.2,13.6)*(1-sm(t,15.6,16.6));sg*=FPS
    if t<5.9:return _R[f]
    w=[(math.exp(-.5*(k/sg)**2),_R[max(0,min(N+2,f+k))]) for k in range(-int(3*sg),int(3*sg)+1)];a=sum(q[0] for q in w);p,y,q,L,fd=_R[f]
    return p,sum(k*v_[1] for k,v_ in w)/a,sum(k*v_[2] for k,v_ in w)/a,L,fd

POS=[];LOOK=[];KL=[]
for f in range(0,N+3):
    p,y,q,L,fd=view(f);y,q=math.radians(y),math.radians(q);POS.append((f,p));LOOK.append((f,p+V((-math.sin(y)*math.cos(q),math.cos(y)*math.cos(q),math.sin(q)))*fd));KL.append((f,L))
CAM=camera(N,POS,LOOK,lens=KL,fstop=[(1,1.4),(fr(2.6),1.5),(fr(5.2),2.),(fr(6.6),2.8),(fr(9),4.),(fr(15),4.),(N,2.4)],shake=1.7)
for a_,b_,sd_ in((0.,8.3,61),(12.,18.1,62)):
    n_=set(O);MD.near_snow(box=((-3.2,-3.2,-2.6),(3.2,3.2,3.4)),n=3200,follow=CAM,seed=sd_)
    for o in set(O)-n_:
        if o.type=='MESH' and not o.name.startswith('细_原件'):show(o,a_ or None,b_)
camsnow(CAM,30000,(10.,10.,8.),.006,.019,300)

for s_ in(-1,1):
    o=O.new(f'车灯晕_{s_}',D.meshes['光晕球']);S.collection.objects.link(o);o.parent=root;o.location=(s_*.71,-2.36,.79);o.scale=(1.1,)*3;o.color=(75,68,58,1)
    for a in('visible_shadow','visible_diffuse','visible_glossy','visible_transmission'):setattr(o,a,False)
    show(o,9.0)

import look

for i,y in enumerate(np.arange(-196,-150,8.)):light('橱窗漏光','AREA',(11.7,y,2.2),70,((1,.78,.50),(1,.86,.68),(1,.66,.38))[i%3],(4.6,2.),(math.radians(90),0,math.radians(90))).visible_camera=False

light('街光托墙','AREA',(-9.5,8,16),15000,(1,.60,.30),(16,30),(V((22,14,34))).to_track_quat('-Z','Y').to_euler()).visible_camera=False

k_=light('街光托高层','AREA',(3.5,19.,76.),1,(1,.62,.34),(7,12),(V((12.2-3.5,4.8,18.4))).to_track_quat('-Z','Y').to_euler());k_.visible_camera=False;key(k_.data,'energy',[(0,0),(12.2,0),(14.6,2600),(16.5,2600),(17.6,1500)])
at=O['窗户_1'].data;r_=random.Random(28)
for v_ in at.vertices:
    if abs(v_.co.x-XW)<.05 and v_.co.y<66 and r_.random()<.26:at.attributes['lit'].data[v_.index].value=r_.uniform(.15,.5);at.attributes['tmp'].data[v_.index].value=r_.uniform(.1,.8)

me=D.meshes.new('窗户_南');P=[(12.2+(b+.5)*3.4,9.1,5.2+f*3.27+3.27*.26) for f in range(31) for b in range(10)];me.from_pydata(P,[],[])
for k_,ty,fn in(('rz','FLOAT',lambda:0.),('lit','FLOAT',lambda:r_.uniform(.12,.5) if r_.random()<.24 else r_.uniform(.0,.012)),('tmp','FLOAT',lambda:r_.uniform(.05,.9)),('blind','FLOAT',lambda:r_.choice((0,0,.2,.4,.9))),('rnd','FLOAT',r_.random)):me.attributes.new(k_,ty,'POINT').data.foreach_set('value',[fn() for _ in P])
me.attributes.new('sc','FLOAT_VECTOR','POINT').data.foreach_set('vector',[1.7,1.,1.75]*len(P));o=O.new('窗户_南',me);S.collection.objects.link(o);o.modifiers.new('GN','NODES').node_group=O['窗户_1'].modifiers[0].node_group

l=light('前轮逆光','SPOT',(0,0,0),300,(1,.90,.74),.05);l.parent=root;l.location=(-1.25,-2.45,.75);l.rotation_euler=(V((.12,3.,-.45))).to_track_quat('-Z','Y').to_euler();l.data.spot_size=1.25;l.data.spot_blend=1.;show(l,None,10.)

def car_look():
    s09.lamps(head=1.,drl=.3,tail=1.,salt=.7,wet=.55,gain=dict(head=4.))
    for l_ in {o.data for o in O['HEARSE_ROOT'].children_recursive if o.type=='LIGHT' and 'HF_beam_' in o.name}:key(l_,'exposure',[(0,2.),(12,2.),(14.2,3.6),(18,3.6)])
car_look()
look.wear(.8,skip=('墙_','路牌','平板','街','HF_','HR_','HW_','H_paint','H_glass','H_chrome','H_alloy','H_plastic','H_rubber','H_curtain'))
s09.subs('09-04',CAM)
