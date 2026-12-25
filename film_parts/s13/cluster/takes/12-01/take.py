
import bpy,sys,os,math
import numpy as np
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'));sys.path.insert(0,os.path.join(ROOT,'lib'))
import s12kit as K
from mathutils import Vector
from mathutils.bvhtree import BVHTree
N=360;S=K.start(N,exposure=.95);D=bpy.data;O=D.objects;rad=math.radians
def ss(x,a,b):
    t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def skey(kb,ks):
    kb.slider_max=2
    for f,v in ks:kb.value=v;kb.keyframe_insert('value',frame=f)
def lin(o,ext=True):
    for c in K.curves(o):
        for k in c.keyframe_points:k.interpolation='LINEAR'
        if ext:c.extrapolation='LINEAR'
def light(name,kind,loc,to,energy,color,size=(.5,.5),spread=None,cam=False):
    l=D.lights.new(name,kind);l.energy=energy;l.color=color
    if kind=='AREA':
        l.shape='RECTANGLE';l.size,l.size_y=size
        if spread:l.spread=rad(spread)
    else:l.shadow_soft_size=size[0]
    if kind=='SPOT':l.spot_size=rad(spread or 60);l.spot_blend=.6
    o=D.objects.new(name,l);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();o.visible_camera=cam;return o
def box(name,a,b,m,parent=None):
    v=[(x,y,z) for x in(a[0],b[0]) for y in(a[1],b[1]) for z in(a[2],b[2])]
    o=K.mesh(name,v,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m)
    if parent:o.parent=parent
    return o
snowfall=O['飘雪'];lin(snowfall);K.vis(snowfall,[(1,True),(224,True),(225,False)])
snowfall.hide_viewport=False
for c in K.curves(snowfall):
    if c.data_path.startswith('hide'):
        for k in c.keyframe_points:k.interpolation='CONSTANT'

fm=D.materials['雪片'].node_tree.nodes['Principled BSDF'].inputs;fm['Emission Color'].default_value=(1,.86,.70,1);fm['Emission Strength'].default_value=.22
for i,(dx,dy,dz,vx,vz) in enumerate(((3.1,-1.3,1.7,-1.5,-11.5),(6.3,-2.2,.6,-.4,-7.5))):
    o=D.objects.new(f'飘雪_{i}',snowfall.data);S.collection.objects.link(o);K.key(o,'location',[(1,(dx,dy,dz)),(301,(dx+vx,dy,dz+vz))],'LINEAR');lin(o);K.vis(o,[(1,True),(224,True),(225,False)]);flakes=globals().setdefault('flakes',[snowfall]);flakes.append(o)

X0,X1,Y0,Y1=-3.95,.25,-17.3,-.07;ST=.018
dg=bpy.context.evaluated_depsgraph_get();trees=[(BVHTree.FromObject(O[n],dg),O[n].matrix_world.inverted()) for n in('雪_马路','雪_人行道近')]
def ground(x,y):
    z=-.15
    for t,mi in trees:
        h=t.ray_cast(mi@Vector((x,y,2)),Vector((0,0,-1)))[0]
        if h:z=max(z,(mi.inverted()@h).z)
    return z
cx=np.arange(X0-.1,X1+.15,.05);cy=np.arange(Y0-.1,Y1+.15,.05);G=np.array([[ground(x,y) for x in cx] for y in cy])
G[cy>Y1-.02]=G[np.searchsorted(cy,Y1-.02)-1]
def blur(a,n):
    for _ in range(n):
        p=np.pad(a,1,'edge');a=(p[1:-1,1:-1]*4+(p[:-2,1:-1]+p[2:,1:-1]+p[1:-1,:-2]+p[1:-1,2:])*2+p[:-2,:-2]+p[2:,2:]+p[:-2,2:]+p[2:,:-2])/16
    return a
CX,CY=np.meshgrid(cx,cy);wr=ss(-CY,5.2,5.8);Gs=blur(G,5)*(1-wr)+blur(G,70)*wr

ramp=-.115+.19*ss(CY,-6.1,-4.35)+.012*np.sin(CX*5+CY*3);bw=ss(CY,-6.5,-5.7)*ss(-CY,3.9,4.5)*(1-ss(np.abs(CX+1.85),1.0,1.75));G=G*(1-bw)+ramp*bw;Gs=Gs*(1-bw)+ramp*bw
xs=np.arange(X0,X1+1e-6,ST);ys=np.arange(Y0,Y1+1e-6,ST);nx,ny=len(xs),len(ys);XX,YY=np.meshgrid(xs,ys)
def bil(A,x,y):
    i=np.clip(((x-cx[0])/.05).astype(int),0,len(cx)-2);j=np.clip(((y-cy[0])/.05).astype(int),0,len(cy)-2);u=(x-cx[0])/.05-i;v=(y-cy[0])/.05-j
    return (A[j,i]*(1-u)+A[j,i+1]*u)*(1-v)+(A[j+1,i]*(1-u)+A[j+1,i+1]*u)*v
def vnoise(x,y,sc,seed):
    r=np.random.default_rng(seed).normal(0,1,(256,256));x=x/sc+100;y=y/sc+100;i=np.floor(x).astype(int);j=np.floor(y).astype(int);u=x-i;v=y-j;u=u*u*(3-2*u);v=v*v*(3-2*v);i%=255;j%=255
    return (r[j,i]*(1-u)+r[j,i+1]*u)*(1-v)+(r[j+1,i]*(1-u)+r[j+1,i+1]*u)*v
edge=ss(XX+.22*vnoise(XX,YY,.45,1)+.08*vnoise(XX,YY,.14,8),X0+.10,X0+1.25)*ss(-(XX+.22*vnoise(XX,YY,.45,2)+.08*vnoise(XX,YY,.14,9)),-(X1-.10),-(X1-1.25))*ss(YY,Y0,Y0+.3)*ss(XX,X0,X0+.45)*ss(-XX,-X1,-X1+.45)
road=1-ss(YY,-5.3,-4.8)
Z=bil(G,XX,YY)*(1-edge)+bil(Gs,XX,YY)*edge+.005+edge*(.012+.024*road)+edge*(.006*vnoise(XX,YY,.16,3)+.0025*vnoise(XX,YY,.05,4))
mid=lambda y:-1.55-.40*(y+17.3)/17.3
def local(px,py,a):
    c,s=math.cos(a),math.sin(a);dx,dy=XX-px,YY-py;return dx*c+dy*s,-dx*s+dy*c
def sole(px,py,a,side,deep,seed,soft=0.):
    """render script"""
    j=max(0,int((py-.5-Y0)/ST));e=min(ny,int((py+.5-Y0)/ST));u,v=local(px,py,a);u,v=u[j:e]*side,v[j:e]
    w=np.interp(v,[-.155,-.14,-.10,-.03,.05,.10,.14,.165],[.001,.028,.036,.030,.047,.045,.030,.001]);mu=np.interp(v,[-.15,.02,.16],[0,.004,-.012])
    d=np.maximum(np.abs(u-mu)-w,np.abs(v-.005)-.152);d+=.004*vnoise(XX[j:e],YY[j:e],.03,seed)
    ins=1-ss(d,-.012-soft,.010+soft*.6);rim=(1-soft*22)*np.exp(-((d-.024)/.016)**2)*(d>0)*(.6+.5*np.clip(vnoise(XX[j:e],YY[j:e],.06,seed+1),-1,1.6))
    dz=np.zeros((ny,nx));dk=np.zeros((ny,nx));dz[j:e]=-ins*(deep+.010*np.clip(-v/.15,0,1)-.006*np.sin(v*2*math.pi/.05)*(np.abs(v)<.13))+.026*rim;dk[j:e]=ins;return dz,dk
def groove(p,q,seed):
    """render script"""
    L=math.dist(p,q);a=math.atan2(-(q[0]-p[0]),q[1]-p[1]);u,v=local(p[0],p[1],a);u=u+.012*np.sin(v*5+seed);m=ss(v,-.03,.05)*ss(-v,-L-.03,-L+.05);d=np.abs(u)-.034-.006*vnoise(XX,YY,.05,seed)
    ins=(1-ss(d,-.016,.012))*m;rim=np.exp(-((d-.022)/.016)**2)*(d>0)*m*(.7+.5*np.clip(vnoise(XX,YY,.07,seed+1),-1,1.5));return -.056*ins+.032*rim,ins*.8
Y_A,Y_B,F_B=-10.9,-.15,188;when=lambda y:1+(y-Y_A)/(Y_B-Y_A)*(F_B-1)
ev=[];r=np.random.default_rng(12)
def add(f,dz,dk):ev.append((f,dz,dk))
for k,(off,st,t0,dp) in enumerate(((-1.22,.70,-17.0,.030),(-.86,.80,-16.7,.036),(.02,.74,-17.2,.026),(.86,.77,-16.9,.034),(1.16,.68,-16.6,.030))):
    y,i=t0,0
    while y<-.30:
        s=1 if i%2 else -1;q_=off*(1-.45*float(ss(np.array(y),-3.2,-.3)))+.16*math.sin(y*.55+k*2.1)+.07*math.sin(y*1.3+k)
        if r.random()>.10:add(-9,*sole(mid(y)+q_+s*.10+r.normal(0,.045),y+r.normal(0,.05),rad(-s*r.uniform(0,14)+r.normal(0,9)),s,dp*r.uniform(.6,1.15),600+k*40+i,.022))
        y+=st+r.normal(0,.07);i+=1
for i in range(20):
    add(-9,*sole(-1.95+r.uniform(-1.05,1.05),r.uniform(-2.5,-.45),r.uniform(-3.1,3.1),1 if i%2 else -1,r.uniform(.016,.034),900+i,.020))
nc=len(ev)
y,i=-17.15,0
while y<-.12:
    s=1 if i%2 else -1;add(when(y),*sole(mid(y)+.40+s*.085+r.normal(0,.008),y,rad(-s*5),s,.080,50+i));y+=.78+r.normal(0,.012);i+=1
y,i=-16.9,0;lastR=None
while y<-.12:
    s=1 if i%2 else -1;px=mid(y)-.42+s*.10+r.normal(0,.02)
    if s>0:
        if lastR:
            p,q=Vector(lastR),Vector((px,y));m1=p.lerp(q,.33);m2=p.lerp(q,.6);m3=q-(q-p).normalized()*.13;f=when(y)
            add(f-8,*groove(m1,m2,300+i));add(f-4,*groove(m2-(m2-m1).normalized()*.05,m3,300+i))
        add(when(y),*sole(px,y,rad(-17),s,.052,200+i));lastR=(px,y)
    else:add(when(y),*sole(px,y,rad(6),s,.080,200+i))
    y+=(.70 if s>0 else .84)+r.normal(0,.03);i+=1
low=-.144*np.ones_like(Z);TF=np.zeros_like(Z);DK=np.zeros_like(Z);base=Z.copy();late=[]
for n_,(f,dz,dk) in enumerate(ev):
    if n_<nc:dk=dk*.34
    e_=ss(edge,0,.35);dz=dz*e_;dk=dk*e_;m=dk>DK;DK[m]=dk[m];TF[m]=max(f,-20)
    if f<=1:base=np.minimum(np.maximum(base+dz,low),np.maximum(base,Z+.03))
    else:late.append((f,dz))
v=np.stack([XX,YY,base],-1).reshape(-1,3).astype('f4');I=np.arange(nx*ny).reshape(ny,nx);q=np.stack([I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]],-1).reshape(-1,4)
me=D.meshes.new('新雪');me.vertices.add(len(v));me.vertices.foreach_set('co',v.ravel());me.loops.add(q.size);me.loops.foreach_set('vertex_index',q.ravel().astype('i4'));me.polygons.add(len(q));me.polygons.foreach_set('loop_start',np.arange(0,q.size,4,dtype='i4'));me.update(calc_edges=True);me.polygons.foreach_set('use_smooth',np.ones(len(q),bool))
snow=D.objects.new('新雪',me);S.collection.objects.link(snow)
for n,a in(('dent',DK),('when',TF),('fresh',edge*road*(.75+.25*vnoise(XX,YY,.5,6)).clip(0,1)+(1-road))):
    t=me.attributes.new(n,'FLOAT','POINT');t.data.foreach_set('value',a.ravel().astype('f4'))
snow.shape_key_add(name='Basis',from_mix=False)
for i,(f,dz) in enumerate(late):
    kb=snow.shape_key_add(name=f'踩{i:02d}',from_mix=False);c=v.copy();z=np.maximum(base+dz,low);c[:,2]=z.ravel();kb.points.foreach_set('co',c.ravel());kb.value=0
    f=round(f);skey(kb,[(max(1,f-3),0),(f+1,1.06),(f+4,1)])
m=D.materials['雪'].copy();m.name='新雪';t=m.node_tree;p=t.nodes['Principled BSDF'];old=p.inputs['Base Color'].links[0].from_socket
def node(k,**kw):
    n=t.nodes.new(k)
    for a,b in kw.items():setattr(n,a,b)
    return n
a1=node('ShaderNodeAttribute',attribute_name='dent');a2=node('ShaderNodeAttribute',attribute_name='when');fr=node('ShaderNodeValue');fr.name='帧'
for f in(1,N):fr.outputs[0].default_value=f;fr.outputs[0].keyframe_insert('default_value',frame=f)
K.interp(t);gt=node('ShaderNodeMath',operation='GREATER_THAN');t.links.new(fr.outputs[0],gt.inputs[0]);t.links.new(a2.outputs['Fac'],gt.inputs[1])
mu=node('ShaderNodeMath',operation='MULTIPLY');t.links.new(gt.outputs[0],mu.inputs[0]);t.links.new(a1.outputs['Fac'],mu.inputs[1]);mu2=node('ShaderNodeMath',operation='MULTIPLY');mu2.inputs[1].default_value=.72;t.links.new(mu.outputs[0],mu2.inputs[0])
mx=node('ShaderNodeMix',data_type='RGBA');t.links.new(mu2.outputs[0],mx.inputs[0])
src=D.materials['马路脏雪'].node_tree;sm=src.nodes['Mix'];sn=src.nodes['Noise Texture.002'];sr=src.nodes['Map Range']
n1=node('ShaderNodeTexNoise');n2=node('ShaderNodeMapRange');n3=node('ShaderNodeMix',data_type='RGBA');geo=t.nodes['Geometry']
for a,b in((sn,n1),(sr,n2),(sm,n3)):
    for i_,j_ in zip(a.inputs,b.inputs):
        try:j_.default_value=i_.default_value
        except Exception:pass
t.links.new(geo.outputs['Position'],n1.inputs['Vector']);t.links.new(n1.outputs[0],n2.inputs[0]);t.links.new(n2.outputs[0],n3.inputs[0])
af=node('ShaderNodeAttribute',attribute_name='fresh');n4=node('ShaderNodeMix',data_type='RGBA');t.links.new(af.outputs['Fac'],n4.inputs[0]);t.links.new(n3.outputs[2],n4.inputs[6]);t.links.new(old,n4.inputs[7]);t.links.new(n4.outputs[2],mx.inputs[6])
mx.inputs[7].default_value=(.10,.105,.12,1);t.links.new(mx.outputs[2],p.inputs['Base Color']);me.materials.append(m)
for n in('雪_马路','雪_人行道近'):
    o=O[n];c=np.empty(len(o.data.vertices)*3,'f4');o.data.vertices.foreach_get('co',c);c=c.reshape(-1,3);k=(c[:,0]>X0+.9)&(c[:,0]<X1-.9)&(c[:,1]>Y0+.15)&(c[:,1]<Y1-.0);c[k,2]-=.13;o.data.vertices.foreach_set('co',c.ravel());o.data.update()
for o in list(O):
    q_=o.matrix_world.translation
    if o.name.startswith('碎雪块') and (abs(q_.x+1.85)<1.05 and Y0-.5<q_.y<-4):o.hide_render=True

for o in flakes:o.hide_viewport=True
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
def cap(name,x0,x1,y0,y1,th,melt,seed):
    d=.045;gx=np.arange(x0,x1,d);gy=np.arange(y0,y1,d);H=np.full((len(gy),len(gx)),np.nan)
    for j,b in enumerate(gy):
        for i,a in enumerate(gx):
            h,l,n,_,ob,_=S.ray_cast(dg,Vector((a,b,4)),Vector((0,0,-1)))
            if h and ob.name.startswith('凌特') and n.z>.55:H[j,i]=l.z
    A,B=np.meshgrid(gx,gy);ok=~np.isnan(H);u=np.clip(np.minimum(np.minimum(A-x0,x1-A),np.minimum(B-y0,y1-B))/.10,0,1);nz=vnoise(A,B,.16,seed)+.5*vnoise(A,B,.07,seed+1)
    T=th*ss(nz*.35+1-melt,.0,.55)*u;T2=th*.75*ss(nz*.35+1-melt*1.35,.0,.55)*u;id_={};vs=[];v2=[];fs=[]
    for j in range(len(gy)):
        for i in range(len(gx)):
            if ok[j,i]:id_[j,i]=len(vs);vs.append((A[j,i],B[j,i],H[j,i]-.006+T[j,i]));v2.append((A[j,i],B[j,i],H[j,i]-.006+T2[j,i]))
    for (j,i) in id_:
        f=[(j,i),(j,i+1),(j+1,i+1),(j+1,i)]
        if all(k in id_ for k in f) and max(T[k] for k in f)>.003:fs.append([id_[k] for k in f])
    if not fs:return
    o=K.mesh(name,vs,fs,D.materials['雪_净'],True);o.shape_key_add(name='Basis');kb=o.shape_key_add(name='化');kb.points.foreach_set('co',np.array(v2,'f4').ravel());kb.value=0;skey(kb,[(1,0),(230,1)]);K.interp(o.data.shape_keys)
cap('车顶雪甲',-11.6,-7.25,-7.05,-5.25,.075,.15,21);cap('引擎盖雪甲',-6.1,-5.3,-7.0,-5.3,.040,.95,23)
cap('车顶雪乙',6.05,10.4,-7.5,-5.7,.075,.15,25);cap('引擎盖雪乙',4.15,5.0,-7.45,-5.75,.040,.95,27)
for i,(p_,h,rr,q_) in enumerate((((-5.62,-6.45,1.2),1.0,.20,1.3),((-5.55,-5.85,1.2),.8,.17,1.1),((4.55,-6.9,1.25),1.0,.20,1.3),((4.6,-6.3,1.25),.8,.17,1.1))):K.vis(K.steam(f'引擎盖热气{i}',p_,h=h,r=rr,density=q_,speed=.3,frames=N,seed=i*4),[(1,True),(170,False)])

cols=[(1,.62,.28),(1,.72,.42),(.75,.88,1),(1,.5,.22)];eye=Vector((-1.4,-15.5,1.2));r=np.random.default_rng(58);dark=K.mat('暗窗玻璃',(.01,.012,.016),.12)
def win(c,ax,w,h):
    if S.ray_cast(dg,eye,(Vector(c)-eye).normalized(),distance=max(0,(Vector(c)-eye).length-.5))[0]:return
    lit=r.random()<.3;k=int(r.integers(0,4));e=float(r.uniform(.08,.42));top=h*(1-(float(r.uniform(0,.6)) if r.random()<.5 else 0))
    def quad(z0,z1,mm,off):
        x,y,z=c;p=[(-w/2,z0-h/2),(w/2,z0-h/2),(w/2,z1-h/2),(-w/2,z1-h/2)]
        K.mesh('远窗',[(x-off,y-a,z+b) if ax=='x' else (x+a,y-off,z+b) for a,b in p],[(0,1,2,3)],mm)
    if lit:quad(0,top,K.mat(f'远窗光{k}_{int(e*20)}',(.02,.02,.02),.5,emit=round(e*20)/20+.03,emit_color=cols[k]),.05)
    quad(top if lit else 0,h,dark,.05) if (not lit or top<h) else None
    quad(h*.48,h*.52,K.mat('远窗框',(.03,.03,.032),.6),.08)
for z in(4.7,7.6):
    for yy in np.arange(1.0,13,2.3):win((16.01,yy,z),'x',1.0,1.5)
for x0,x1,yy in((18.6,24.4,43.34),(25.6,33.4,35.84),(34.5,42,38.83)):
    for z in np.arange(2.2,14,2.9):
        for x in np.arange(x0,x1,1.75):
            h=S.ray_cast(dg,Vector((x,yy-1.5,z)),Vector((0,1,0)),distance=3)
            if h[0]:win((x,h[1].y,z),'y',.95,1.5)
for o in flakes:o.hide_viewport=False

r=np.random.default_rng(3);UP=.36
gate=[O['福旺卷帘门_离地半人高'],O['底杠.030']]
for o in gate:
    z0=o.location.z
    def dz(f):
        a=UP*(1-float(ss(np.array(float(f)),194,222)));q=.010*math.sin(f*2.1)*math.exp(-abs(f-186)/9)+(.012*math.sin(f*2.4)*math.exp(-(f-221)/6) if f>221 else 0);return a+q+.0015*math.sin(f*.7)
    for f in range(1,241):o.location.z=z0+dz(f);o.keyframe_insert('location',index=2,frame=f)
    K.interp(o)

for n,k in(('街灯光',.42),('街灯光.001',.24),('街灯光.002',.05),('街灯光.003',.2),('街灯光.004',.3),('远街灯',.5),('远街灯.001',.5),('招牌射灯',.8),('招牌射灯.001',.8),('招牌射灯.002',.8)):O[n].data.energy*=k
light('斜钠灯','SPOT',(10.5,-12.6,3.7),(-1.8,-8.8,0),900,(1,.52,.20),(.12,),58)
light('侧逆钠灯','SPOT',(4.3,-4.3,3.9),(-1.7,-13.2,0),4200,(1,.50,.19),(.07,),72)
S.world.node_tree.nodes['Background'].inputs[0].default_value=(.040,.048,.070,1)
O['店堂日光灯'].hide_render=True;bad=D.materials['灯管坏'];O['灯管.001'].data=O['灯管.001'].data.copy();O['灯管.001'].data.materials[0]=bad
tube=D.materials['灯管亮'].copy();O['灯管.002'].data=O['灯管.002'].data.copy();O['灯管.002'].data.materials[0]=tube
fl=O['店堂日光灯.001'].data;em=tube.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
for f,q_ in((1,.10),(232,.10),(236,.5),(238,.12),(243,.6),(249,.12),(262,.12),(266,.45),(268,.08),(290,.10),(294,.35),(297,.08)):
    fl.energy=70*q_;fl.keyframe_insert('energy',frame=f);em.default_value=14*q_;em.keyframe_insert('default_value',frame=f)
K.interp(fl);K.interp(tube.node_tree)
O['店里漏光'].data.energy=14;O['楼梯口灯'].data.energy=13;O['楼梯口灯'].location=(2.32,13.95,-.62)
light('门缝进来的街灯','AREA',(-1.95,.12,.46),(-1.3,6,.55),26,(1,.60,.30),(2.4,.7),120)
light('门底下斜进来的长光','SPOT',(-2.75,-.22,.66),(.9,7.6,.62),150,(1,.55,.24),(.05,),88)
light('冷柜的光','AREA',(-.2,8.9,2.7),(-1.2,3.5,.6),20,(.55,.86,1),(1.6,.3),150)
for i,(x,c_) in enumerate(((-.42,(.1,1,.35)),(-.36,(1,.45,.05)))):
    K.mesh(f'冷库指示灯{i}',[(x-.011,9.615,1.72),(x+.011,9.615,1.72),(x+.011,9.615,1.742),(x-.011,9.615,1.742)],[(0,1,2,3)],K.mat(f'冷库指示灯{i}',(.02,.02,.02),.3,emit=22,emit_color=c_))
light('指示灯的绿光','POINT',(-.40,9.5,1.73),(0,0,0),1.6,(.25,1,.5),(.02,))
light('冷库里的灯','AREA',(-1.1,11.2,2.6),(-.8,9.8,1),70,(.62,.82,1),(.8,.8))
piv=O['冷库门_转轴'];[(setattr(piv.rotation_euler,'z',-rad(9+2.2*math.sin(f/19))),piv.keyframe_insert('rotation_euler',index=2,frame=f)) for f in range(1,N+1,6)]
for i,(p_,h,rr,q_) in enumerate((((-.52,9.36,1.5),1.45,.20,1.0),((-.62,9.25,.75),.72,.30,1.3))):
    o=K.steam(f'冷库白气{i}',p_,h=h,r=rr,density=q_,speed=.35,frames=N,seed=30+i*5);o.rotation_euler.x=math.pi;K.vis(o,[(1,False),(195,True),(330,False)])

hub=D.objects.new('吊秤',None);S.collection.objects.link(hub);hub.location=(-1.98,5.1,3.05);iron=K.mat('秤铁',(.30,.31,.31),.35,.9);enam=K.mat('秤面搪瓷',(.75,.74,.68),.3);red=K.mat('秤针红',(.5,.02,.015),.4);blk=K.mat('秤黑字',(.02,.02,.02),.5)
def cyl(name,rr,y0,y1,m_,at,n=40,axis='y'):
    v_=[(rr*math.cos(2*math.pi*i/n),y,rr*math.sin(2*math.pi*i/n)) if axis=='y' else (rr*math.cos(2*math.pi*i/n),rr*math.sin(2*math.pi*i/n),y) for y in(y0,y1) for i in range(n)];o=K.mesh(name,v_,[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[tuple(range(n)),tuple(range(n,2*n))[::-1]],m_);o.parent=hub;o.location=at;return o
def rod(a,b,rr=.004):
    a,b=Vector(a),Vector(b);o=cyl('秤链',rr,0,(b-a).length,iron,a,8,'z');o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o
rod((0,0,0),(0,0,-1.22),.006);cyl('秤壳',.135,-.045,.045,iron,(0,0,-1.36));cyl('秤面',.122,-.049,-.044,enam,(0,0,-1.36))
for i in range(32):
    a=2*math.pi*i/32;l=.022 if i%4==0 else .011;o=box('刻度',(-.0016,-.0515,.115-l),(.0016,-.050,.115),blk,hub);o.location=(0,0,-1.36);o.rotation_euler.y=a
nd=box('秤针',(-.003,-.054,-.02),(.003,-.052,.10),red,hub);nd.location=(0,0,-1.36);rod((0,0,-1.49),(0,0,-1.56),.006)
for i in range(3):a=2*math.pi*i/3+.5;rod((0,0,-1.56),(.19*math.cos(a),.19*math.sin(a),-1.86),.0028)
pv=[];pn=36
for k,(rr,z) in enumerate(((.02,-1.93),(.10,-1.925),(.16,-1.90),(.195,-1.855),(.20,-1.86),(.165,-1.905),(.10,-1.93),(.02,-1.935))):pv+=[(rr*math.cos(2*math.pi*i/pn),rr*math.sin(2*math.pi*i/pn),z) for i in range(pn)]
K.mesh('秤盘',pv,[(k*pn+i,k*pn+(i+1)%pn,(k+1)*pn+(i+1)%pn,(k+1)*pn+i) for k in range(7) for i in range(pn)],iron,True).parent=hub
cab=D.objects.new('秤上白菜',D.objects['街白菜0.001'].data if '街白菜0.001' in O else O['街白菜0'].data);S.collection.objects.link(cab);cab.parent=hub;cab.location=(.0,.0,-1.92);cab.rotation_euler.z=1.1
for f in range(1,N+1,3):
    d=math.exp(-max(0,f-200)/260);hub.rotation_euler=(rad(1.6*d*math.sin(f/9.5)),rad(2.4*d*math.sin(f/8.8+1)),0);hub.keyframe_insert('rotation_euler',frame=f);nd.rotation_euler.y=rad(118+3*math.sin(f/3.1));nd.keyframe_insert('rotation_euler',frame=f)

way=[(-1.95,.35),(-1.75,2.2),(-1.35,4.2),(-.35,6.2),(.95,7.8),(1.85,9.0),(2.05,9.6)];seg=[math.dist(way[i],way[i+1]) for i in range(6)];cum=np.r_[0,np.cumsum(seg)];wet=[]
def at(s):x=float(np.interp(s,cum,[q[0] for q in way]));y=float(np.interp(s,cum,[q[1] for q in way]));x2=float(np.interp(s+.2,cum,[q[0] for q in way]));y2=float(np.interp(s+.2,cum,[q[1] for q in way]));return x,y,math.atan2(-(x2-x),y2-y+1e-6)
smear=K.mat('拖水印',(.03,.03,.03),.06,coat=.5,alpha=.55);prev=None
for who,off,st in(('他',.24,.76),('R',-.24,.74)):
    s=.0;i=0;prev=None
    while s<cum[-1]-.1:
        x,y,a=at(s);sd=1 if i%2 else -1;o_=off*(1-.75*s/cum[-1])+sd*.075;px,py=x+o_*math.cos(a),y+o_*math.sin(a);wet.append((px,py,math.degrees(a)-(16 if who=='R' and sd>0 else 5)*sd,'R' if sd>0 else 'L'))
        if who=='R' and sd>0:
            if prev:
                d=Vector((px-prev[0],py-prev[1]));n_=Vector((-d.y,d.x)).normalized();pts=[]
                for k in range(13):q_=Vector(prev)+d*(.32+.50*k/12);w=.030*(.5+.5*math.sin(k*1.3+i))+.012;pts+=[(*(q_-n_*w),.0022),(*(q_+n_*w),.0022)]
                K.mesh('拖水印',pts,[(2*k,2*k+1,2*k+3,2*k+2)[::-1] for k in range(12)],smear)
            prev=(px,py)
        s+=st;i+=1
K.footprints(wet,[-10]*len(wet),name='湿印')
down=[];zz=[]
for n in range(14,7,-1):
    y,z=13.52-.2554*n,-2.760+.1965*n;sd=1 if n%2 else -1
    if n>8:down.append((2.26+sd*.075,y,-5*sd,'R' if sd>0 else 'L'));zz.append(z)
    down.append((1.82-sd*.075,y-.01,16 if sd<0 else 6,'L' if sd>0 else 'R'));zz.append(z)
for o,z in zip(K.footprints(down,[-10]*len(down),size=.265,name='下楼湿印'),zz):o.location.z=z+.003
r=np.random.default_rng(41);old=[];oz=[]
for n in range(7,-1,-1):
    if r.random()<.75:old.append((r.uniform(1.72,2.38),13.52-.2554*n+r.normal(0,.015),r.normal(0,12)+(180 if r.random()<.45 else 0),'LR'[n%2]));oz.append(-2.760+.1965*n)
for i in range(11):old.append((r.uniform(1.70,2.40),r.uniform(13.85,14.78),r.normal(0,16)+(180 if i%2 else 0),'LR'[i%2]));oz.append(-2.97)
for o,z in zip(K.footprints(old,[-10]*len(old),size=.27,name='湿_干泥印'),oz):
    o.location.z=z+.003+.00015*len(o.name);t=o.data.materials[0].node_tree;t.animation_data_clear();q_=t.nodes['Principled BSDF'].inputs;q_['Base Color'].default_value=(.115,.082,.052,1);q_['Roughness'].default_value=.93;q_['Coat Weight'].default_value=0
    for m_ in t.nodes:
        if m_.type=='MATH':m_.inputs[1].default_value=float(r.uniform(.22,.55))
        if m_.type=='MAP_RANGE':m_.inputs[1].default_value,m_.inputs[2].default_value=.42,.62
def blot(name,x,y,z,rr,sd,m_):
    q_=np.random.default_rng(sd).normal(0,1,6);K.mesh(name,[(x+rr*(1+.16*sum(q_[k]*math.cos((k+2)*a+q_[k]*3) for k in range(4))/2)*math.cos(a),y+rr*(1+.16*sum(q_[k]*math.cos((k+2)*a+q_[k]*3) for k in range(4))/2)*math.sin(a),z) for a in np.linspace(0,2*math.pi,40,endpoint=False)],[tuple(range(40))],m_)
wetm=K.mat('湿_滴水',(.022,.022,.022),.04,coat=.6,alpha=.8)
blot('滴水滩',1.80,14.42,-2.9655,.095,5,wetm)
for i in range(26):a=r.uniform(0,6.28);d=.12+abs(r.normal(0,.13));x,y=1.80+d*math.cos(a),14.42+d*math.sin(a);(1.56<x<2.54 and 13.7<y<14.9) and blot('滴水点',x,y,-2.9653,r.uniform(.003,.011),50+i,wetm)
for f0 in(262,301,338):
    o=cyl('水滴',.0032,-.006,.006,K.mat('湿_水珠',(.8,.9,1),.02,trans=1),(1.80,14.42,0),10,'z');o.parent=None
    for f in range(22):o.location=(1.80,14.42,-.44-.5*9.8*(f/30)**2);o.keyframe_insert('location',frame=f0+f)
    K.vis(o,[(1,False),(f0,True),(f0+22,False)]);[setattr(k,'interpolation','CONSTANT' if 'hide' in c.data_path else 'LINEAR') for c in K.curves(o) for k in c.keyframe_points]

con=D.materials['楼梯间墙'].copy();t=con.node_tree;p=t.nodes['Principled BSDF'];bc=p.inputs['Base Color']
geo=t.nodes.new('ShaderNodeNewGeometry');mp=t.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(5,5,.55);n1=t.nodes.new('ShaderNodeTexNoise');n1.inputs['Scale'].default_value=1.4;n1.inputs['Detail'].default_value=7;n1.inputs['Roughness'].default_value=.62
n2=t.nodes.new('ShaderNodeTexNoise');n2.inputs['Scale'].default_value=2.2;n2.inputs['Detail'].default_value=5
def mr(src,a,b,c,d):
    q_=t.nodes.new('ShaderNodeMapRange')
    for i_,x_ in enumerate((a,b,c,d)):q_.inputs[i_+1].default_value=x_
    t.links.new(src,q_.inputs[0]);return q_.outputs[0]
def mulc(a,b):
    q_=t.nodes.new('ShaderNodeMath');q_.operation='MULTIPLY';t.links.new(a,q_.inputs[0]);t.links.new(b,q_.inputs[1]);return q_.outputs[0]
t.links.new(geo.outputs['Position'],mp.inputs[0]);t.links.new(mp.outputs[0],n1.inputs['Vector']);t.links.new(geo.outputs['Position'],n2.inputs['Vector'])
gr=mulc(mr(n1.outputs[0],.42,.62,.16,1),mr(n2.outputs[0],.36,.62,.35,1));xm=t.nodes.new('ShaderNodeMix');xm.data_type='RGBA';xm.inputs[6].default_value=(.045,.040,.030,1)
if bc.links:t.links.new(bc.links[0].from_socket,xm.inputs[7])
else:xm.inputs[7].default_value=bc.default_value
t.links.new(gr,xm.inputs[0]);t.links.new(xm.outputs[2],bc)
for n in('梯墙','梯墙.001'):O[n].data.materials[0]=con
stp=D.materials['水泥楼梯']
steel=K.mat('下面钢板门',(.33,.34,.34),.42,.6);fz=-2.97;DY=15.0
box('底下地',(1.46,13.6,fz-.06),(2.64,DY+.3,fz),stp);box('底下左墙',(1.41,14.1,fz),(1.51,DY,.0),con);box('底下右墙',(2.59,14.1,fz),(2.69,DY,.0),con)
box('底下左墙低',(1.41,13.6,fz-.1),(1.51,14.1,-2.8),con);box('底下右墙低',(2.59,13.6,fz-.1),(2.69,14.1,-2.8),con)
box('底下顶',(1.41,13.62,-.42),(2.69,DY+.1,-.34),con);box('底下顶挡',(1.41,13.60,-.42),(2.69,13.66,-.0),con)
box('门上墙',(1.41,DY,fz+2.06),(2.69,DY+.1,-.3),con);box('门左墙',(1.41,DY,fz),(1.60,DY+.1,fz+2.06),con);box('门右墙',(2.50,DY,fz),(2.69,DY+.1,fz+2.06),con)
for a,b in(((1.55,DY-.03,fz),(1.60,DY+.1,fz+2.08)),((2.50,DY-.03,fz),(2.55,DY+.1,fz+2.08)),((1.55,DY-.03,fz+2.04),(2.55,DY+.1,fz+2.09))):box('底下门框',a,b,steel)
h=D.objects.new('底下门轴',None);S.collection.objects.link(h);h.location=(2.5,DY+.06,fz)
box('底下门扇',(-.892,0,.035),(-.006,.05,2.03),steel,h)
for z in(.35,1.02,1.72):box('底下门条',(-.87,-.012,z),(-.03,0,z+.055),steel,h)
box('底下门把',(-.83,-.05,.95),(-.80,0,1.13),iron,h)
r=np.random.default_rng(8)
for f in list(range(1,N,2))+[N]:h.rotation_euler.z=-rad(.5+.12*math.sin(f*1.7)+(.9*float(ss(np.array(float(f)),336,360))));h.keyframe_insert('rotation_euler',index=2,frame=f)
glow=K.mat('门后青白光',(.1,.1,.1),.5,emit=7,emit_color=(.70,.92,1));box('门后光',(1.3,DY+.55,fz-.05),(2.8,DY+.6,fz+2.4),glow)
box('门后地',(1.3,DY+.1,fz-.06),(2.8,DY+.55,fz),stp)
g1=light('门缝漏上来的光','AREA',(2.0,DY-.06,fz+.10),(2.0,DY-1.4,fz+.55),40,(.60,.88,1),(.9,.08),170);K.key(g1.data,'energy',[(f,(9+7*max(0,(f-320)/40))*(1+.13*math.sin(f*2.3)+.08*math.sin(f*1.31+1))) for f in range(1,N+1,2)],'LINEAR')
g2=light('楼梯井青白光','AREA',(1.75,DY-.12,fz+1.1),(2.05,11,-.9),24,(.60,.88,1),(.10,1.9),160);K.key(g2.data,'energy',[(f,4.5*(1+.10*math.sin(f*2.3)+.06*math.sin(f*1.31+1))) for f in range(1,N+1,2)],'LINEAR')
g3=light('帘子后面的光','AREA',(2.05,10.9,-.45),(2.05,9.72,1.7),16,(.60,.88,1),(.9,.5));K.key(g3.data,'energy',[(1,15),(312,15),(327,2)])

for i in range(6):
    o=O['条帘' if i==0 else f'条帘.{i:03d}'];L=1.13;c0=o.location.copy();e0=o.rotation_euler.copy();top=c0+Vector((0,0,L))
    for f in range(1,N+1,2):
        w=rad(3.2*math.sin(f/7.5+i*.8));k=float(ss(np.array(float(f)),312+i%3,331+i%3))*(1-float(ss(np.array(float(f)),344,356)));a=w*(1-k)+rad(74+5*math.sin(i*2.1))*k
        o.rotation_euler=(e0.x+a,e0.y,e0.z);o.location=top+Vector((0,math.sin(a)*L,-math.cos(a)*L));o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)

cam=K.camera(N,[(1,(-1.42,-16.9,.96),(-1.50,-9.5,-.03),30,(-1.7,-14.6,0)),(55,(-1.62,-14.6,.74),(-1.55,-7,.12),29,(-1.7,-12.2,0)),(105,(-1.68,-11.4,.50),(-1.55,-.5,.95),27,(-1.8,-5.5,.3)),(148,(-1.82,-7.4,.44),(-1.80,0,.66),24,(-1.8,-2.6,.4)),
 (188,(-1.95,-3.0,.47),(-1.95,1.5,.62),23,(-1.9,.2,.6)),(212,(-1.90,.02,.45),(-1.60,4.5,.62),22),(234,(-1.58,1.95,.74),(-1.05,7,.98),22),(268,(-1.12,4.35,1.08),(.35,9.6,1.02),23),(298,(.20,6.75,1.16),(1.75,10.0,.60),23),
 (322,(1.66,8.70,1.05),(2.05,11.9,-.70),23),(341,(2.05,10.45,.66),(2.05,13.4,-1.45),23),(N,(2.03,12.28,-.66),(2.03,15.0,-2.66),24)],shake=.8,fstop=5.6,seed=12)

def grime(name,streak=.7,damp=(0,.9),floor=False):
    """render script"""
    m=D.materials.get(name)
    if not m or m.node_tree.nodes.get('脏湿'):return
    t=m.node_tree;L=t.links.new;p=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
    def nn(k,**kw):
        n=t.nodes.new(k)
        for a,b in kw.items():setattr(n,a,b)
        return n
    def rng(src,a,b,c,d):
        q=nn('ShaderNodeMapRange');q.interpolation_type='SMOOTHSTEP'
        for i_,x_ in enumerate((a,b,c,d)):q.inputs[i_+1].default_value=x_
        L(src,q.inputs[0]);return q.outputs[0]
    def mth(op,a,b):
        q=nn('ShaderNodeMath',operation=op)
        for i_,x_ in enumerate((a,b)):
            if isinstance(x_,(int,float)):q.inputs[i_].default_value=x_
            else:L(x_,q.inputs[i_])
        return q.outputs[0]
    def noi(sc,det=6,vec=(1,1,1)):
        mp=nn('ShaderNodeMapping');mp.inputs['Scale'].default_value=vec;L(P,mp.inputs[0]);q=nn('ShaderNodeTexNoise');q.inputs['Scale'].default_value=sc;q.inputs['Detail'].default_value=det;q.inputs['Roughness'].default_value=.62;L(mp.outputs[0],q.inputs['Vector']);return q.outputs[0]
    P=nn('ShaderNodeNewGeometry').outputs['Position'];sx=nn('ShaderNodeSeparateXYZ');sx.name='脏湿';L(P,sx.inputs[0]);bc,ro=p.inputs['Base Color'],p.inputs['Roughness']
    def keep(s_):return s_.links[0].from_socket if s_.is_linked else None
    oc,orr=keep(bc),keep(ro)
    if floor:
        lane=mth('SUBTRACT',1,rng(mth('ABSOLUTE',mth('SUBTRACT',sx.outputs[0],mth('ADD',-1.9,mth('MULTIPLY',mth('POWER',mth('MULTIPLY',sx.outputs[1],.1),2),4.0))),0),.35,1.5,0,1))
        wet=rng(mth('ADD',noi(1.5),mth('MULTIPLY',lane,.10)),.50,.60,0,1);dirt=mth('MAXIMUM',rng(noi(5,8),.45,.68,0,.75),mth('MULTIPLY',lane,rng(noi(9,8),.38,.60,0,.8)));dark=mth('MAXIMUM',mth('MULTIPLY',wet,.60),dirt)
    else:
        st=mth('MULTIPLY',rng(noi(1.4,7,(6,6,.45)),.50,.68,0,1),streak);low=mth('MULTIPLY',mth('SUBTRACT',1,rng(mth('ADD',sx.outputs[2],mth('MULTIPLY',mth('SUBTRACT',noi(2.6),.5),1.1)),*damp,0,1)),.8);old=rng(noi(2.1,8),.52,.70,0,.55);dark=mth('MAXIMUM',mth('MAXIMUM',st,low),old);wet=mth('MULTIPLY',low,rng(noi(4),.45,.6,0,.8))
    x=nn('ShaderNodeMix',data_type='RGBA',blend_type='MULTIPLY');L(dark,x.inputs[0]);x.inputs[7].default_value=(.20,.17,.125,1)
    if oc:L(oc,x.inputs[6])
    else:x.inputs[6].default_value=bc.default_value
    L(x.outputs[2],bc);y=nn('ShaderNodeMix',data_type='FLOAT');L(wet,y.inputs[0]);y.inputs[3].default_value=.045 if floor else .22
    if orr:L(orr,y.inputs[2])
    else:y.inputs[2].default_value=max(.45,ro.default_value)
    L(y.outputs[0],ro)
grime('店堂地砖',floor=True);grime('店堂墙',.8,(.1,1.5));grime('冷库板',.55,(0,.8));grime('店堂顶',.0,(-9,-8))

import look as LK
K.dress('street')
def split(o,rows=64):
    """render script"""
    me=o.data;n=len(me.vertices);kb=me.shape_keys.key_blocks
    def rd(x):c=np.empty(n*3,'f4');x.foreach_get('co',c);return c.reshape(-1,3)
    B=rd(kb[0].data);ks=[(k.name,rd(k.data)[:,2]-B[:,2]) for k in list(kb)[1:]];an={}
    for c in K.curves(me.shape_keys):an[c.data_path.split('"')[1]]=[tuple(q.co) for q in c.keyframe_points]
    at_={a.name:a for a in me.attributes if a.data_type=='FLOAT' and a.domain=='POINT'};AT={}
    for k,a in at_.items():c=np.empty(n,'f4');a.data.foreach_get('value',c);AT[k]=c.reshape(ny,nx)
    N_=np.empty(n*3,'f4');me.vertices.foreach_get('normal',N_);mats=list(me.materials);first=min([ny]+[int(np.where(np.abs(d)>1e-5)[0].min()//nx) for _,d in ks if (np.abs(d)>1e-5).any()]);cut=[0,max(2,first-2)]
    while cut[-1]+rows<ny-1:cut.append(cut[-1]+rows)
    cut.append(ny-1);cut=sorted(set(cut));out=[]
    for a,b in zip(cut[:-1],cut[1:]):
        r0,r1=a*nx,(b+1)*nx;m2=D.meshes.new(f'新雪段_{a}');v2=B[r0:r1];h_=b+1-a;I_=np.arange(nx*h_).reshape(h_,nx);q2=np.stack([I_[:-1,:-1],I_[:-1,1:],I_[1:,1:],I_[1:,:-1]],-1).reshape(-1,4).astype('i4')
        m2.vertices.add(len(v2));m2.vertices.foreach_set('co',v2.ravel());m2.loops.add(q2.size);m2.loops.foreach_set('vertex_index',q2.ravel());m2.polygons.add(len(q2));m2.polygons.foreach_set('loop_start',np.arange(0,q2.size,4,dtype='i4'));m2.update(calc_edges=True);m2.polygons.foreach_set('use_smooth',np.ones(len(q2),bool))
        for x in mats:m2.materials.append(x)
        for k,c in AT.items():m2.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',c[a:b+1].ravel())
        o2=D.objects.new(m2.name,m2);S.collection.objects.link(o2);out.append(o2);mine=[(k,d[r0:r1]) for k,d in ks if (np.abs(d[r0:r1])>1e-5).any()]
        if mine:
            o2.shape_key_add(name='Basis',from_mix=False)
            for k,d in mine:
                w=o2.shape_key_add(name=k,from_mix=False);c=v2.copy();c[:,2]+=d;w.data.foreach_set('co',c.ravel());w.value=0;skey(w,an[k])
    D.objects.remove(o);return out
parts=split(snow);print('新雪拆成',len(parts),'段，形态键',[len(o.data.shape_keys.key_blocks)-1 if o.data.shape_keys else 0 for o in parts])
r=np.random.default_rng(77);src=sorted([o for o in O if o.name.startswith('烂菜叶')],key=lambda o:o.name);bpy.context.view_layer.update()
def drop(o,x,y,z,sc=1.,a=0.,name=None):
    """render script"""
    from mathutils import Matrix
    W=np.array([o.matrix_world@Vector(c) for c in o.bound_box]);c=Vector((*(W.min(0)+W.max(0))[:2]/2,W[:,2].min()));q=D.objects.new(name or '店里_'+o.name,o.data);S.collection.objects.link(q)
    q.matrix_world=Matrix.Translation((x,y,z))@Matrix.Rotation(a,4,'Z')@Matrix.Scale(sc,4)@Matrix.Translation(-c)@o.matrix_world;return q
for i in range(46):
    k=i%4;x,y=((r.uniform(-2.34,-2.0),r.uniform(1.3,8.3)),(r.uniform(-.75,.75),r.uniform(2.6,2.95) if r.random()<.5 else r.uniform(4.25,4.7)),(r.uniform(1.6,2.12),r.uniform(3,8.2)),(r.uniform(-1.9,.9),r.uniform(1.0,8.8)))[k];drop(src[int(r.integers(len(src)))],x,y,.001,r.uniform(.6,1.1),r.uniform(0,6.28))
lump=sorted([o for o in O if o.name.startswith('碎雪块') and not o.hide_render and max(o.dimensions)<.2],key=lambda o:o.name)[:60]
for i in range(34):
    if lump:drop(lump[int(r.integers(len(lump)))],-1.95+r.normal(0,.55),abs(r.normal(0,.55))+.12,-.004,r.uniform(.12,.42),r.uniform(0,6.28))
for i,(n_,x,y,a_) in enumerate((('压扁的纸箱.006',-.95,5.9,.5),('压扁的纸箱.014',1.25,5.2,1.9))):
    if n_ in O:drop(O[n_],x,y,.001,.8,a_)

LK.wear(.8,skip=('店堂','冷库板','新雪','雪','碎雪','湿印','拖水印','远窗','暗窗','灯','门后','指示灯','条帘','秤面',*[m_.name for m_ in D.materials if m_.get('done')]))
LK.haze(.0035,box=((-27,-22,-.3),(16,-.32,9.5)),color=(1,.95,.9))
LK.haze(.016,box=((-3.36,.06,.004),(3.17,9.62,3.08)))
LK.haze(.022,box=((1.515,9.80,-2.96),(2.585,14.98,3.05)),color=(.9,.97,1))
K.T.finish(cam)
