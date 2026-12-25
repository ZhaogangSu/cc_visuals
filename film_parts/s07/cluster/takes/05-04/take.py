"""render script"""
import os,sys; R=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..')); sys.path.insert(0,os.path.join(R,'lib'))
import bpy,bmesh,math,random
import numpy as np
from mathutils import Vector as V, Matrix, Euler, noise
from mathutils.bvhtree import BVHTree
import s05 as S, text3d as T
N=S.begin('05-04');S.mood(壁灯=.10,画灯=.12)
sc=bpy.context.scene;rnd=random.Random(504);D=bpy.data
S.hide('钢琴','门厅','门厅地面','行李箱','购物袋','兰花')
link=sc.collection.objects.link
def ob(n,d,p=None,loc=(0,0,0)):
    o=D.objects.new(n,d);link(o);o.parent=p;o.location=loc;return o
def smooth(a,b,x):
    u=min(1,max(0,(x-a)/(b-a)));return u*u*(3-2*u)
def ground(x,y,z=1.6):
    h,p,*_=sc.ray_cast(bpy.context.evaluated_depsgraph_get(),V((x,y,z)),V((0,0,-1)));return p.z if h else 0
def bake(o,path,frames,fn):
    """render script"""
    for fr in frames:setattr(o,path,fn((fr-1)/30));o.keyframe_insert(path,frame=fr)
    T._interp(o,'LINEAR',path=path)

GL=V((-1.63,-2.60,.60))
cam=S.camera([
 (0,   (1.35,.32,1.22),(.35,-2.2,1.02),30),
 (2.3, (.72,.38,1.20),(-.02,-2.2,1.0),29),
 (4.4, (-.35,.36,1.17),(-.85,-2.1,.85),28),
 (6.2, (-1.50,.27,1.14),(-1.95,-1.6,.30),28,(-1.9,-1.45,.05)),
 (7.7, (-1.64,.14,1.09),(-1.98,-1.55,.36),27,(-2.0,-1.45,.05)),
 (9.2, (-1.98,-.22,1.02),(-2.80,-1.50,.42),35,(-3.05,-1.4,.35)),
 (11.1,(-2.10,-.42,.98),(-2.15,-1.65,.36),30,(-1.8,-1.4,.05)),
 (12.8,(-2.06,-.80,.96),(-2.02,-2.30,.62),30,(-2.05,-2.35,.75)),
 (14.7,(-1.98,-1.12,.93),(-1.92,-2.40,.68),31,(-2.02,-2.35,.75)),
 (15.9,(-1.71,-1.88,.88),(-1.565,-2.60,.735),36,GL+V((0,0,.18))),
 (17.7,(-1.60,-2.08,.86),(-1.553,-2.60,.752),41,GL+V((0,0,.18))),
 (19.6,(-1.615,-2.29,.835),(-1.632,-2.60,.763),46,GL+V((0,0,.18)))],shake=.7,fstop=3.2)
S.led([(0,1)])

Q=[]
for txt,end,frm,sz in(('什么车啊？',(.58,-1.95,1.33),(1.3,-2.45,1.0),.17),('是你租的车吗？',(-.02,-2.02,1.12),(.8,-2.45,.95),.165),('丢了什么贵重东西？',(-.74,-2.08,.88),(.45,-2.45,.8),.15)):
    a=S.at(0,txt);L=S.say(0,txt,loc=end,face=cam,size=sz,aim_frame=S.f(a+.7));Q.append(L)
    e,b=V(end),V(frm);L.root.rotation_euler.x=math.radians(90)
    def go(t,a=a,e=e,b=b):
        u=(t-a+.08)/.42
        if u<=0:return b
        if u<1:return b.lerp(e+(e-b)*.10,1-(1-u)**3)
        k=t-a-.34;return e+(e-b)*.10*math.exp(-7*k)*math.cos(17*k)
    bake(L.root,'location',range(max(1,S.f(a)-4),S.f(a)+34),go)
c=T.name_card('玛姬',S.f(.8),S.f(3.6),above=Q[0],title='玛姬',size=.085)

def go_away(L,t,how,d,keep=0,drop=.7):
    cs=L.chars;L.chars=cs[:len(cs)-keep];L.drop=drop;L.leave(S.f(t),how,d);L.chars=cs
go_away(Q[0],2.55,'drop',20);go_away(Q[1],4.75,'drop',24);go_away(Q[2],5.05,'dust',26,keep=1)

q=Q[2].chars[-1];qr=Q[2].root.rotation_euler.copy();h=Q[2].size
t0,t1=7.45,8.42;j=q['jit'];M=(Matrix.Translation(V((-.74,-2.08,.88)))@qr.to_matrix().to_4x4()@Matrix.Translation(V(q['base'])));floor=(M.inverted()@V((M.translation.x-.10,M.translation.y+.16,.045)))
for t,l,r in((t0,(0,0,0),(0,0,0)),(t0+.30,(.01,0,0),(0,0,-.30)),(t0+.52,(.012,-.004,0),(0,0,-.24)),(t0+.72,(.03,-.02,.01),(-.25,0,-.75)),(t1,floor,(-1.52,0,-1.35)),(t1+.10,floor+V((0,.022,0)),(-1.38,0,-1.42)),(t1+.20,floor,(-1.55,0,-1.40)),(t1+.27,floor+V((0,.005,0)),(-1.50,0,-1.41)),(t1+.34,floor,(-1.55,0,-1.41))):
    j.location=l;j.rotation_euler=r
    for p in('location','rotation_euler'):j.keyframe_insert(p,frame=S.f(t))
for fc in T._fc(j):
    for k in fc.keyframe_points:
        if abs(k.co.x-S.f(t0+.72))<.5:k.interpolation='QUAD';k.easing='EASE_IN'

SPK=D.objects['pr_spk'].matrix_world@V((0,0,0));SPK=sum((D.objects['pr_spk'].matrix_world@V(c) for c in D.objects['pr_spk'].bound_box),V())/8
def from_phone(L,d=.36,lift=.22):
    bpy.context.view_layer.update();W=L.root.matrix_world.inverted()
    for ch in L.chars:
        p,o=ch['pos'],ch['o'];p.animation_data_clear();o.animation_data_clear();A=W@SPK;B=V(ch['base']);f0=ch['f']
        for k in range(0,20):
            u=min(1,k/(d*30));w=1-(1-u)**2.6;s=.10+.90*w;q=A.lerp(B,w)+V((0,math.sin(math.pi*w)*lift,0));x=max(0,k/30-d)
            q=q+V((0,-.05*L.size*math.exp(-14*x)*math.sin(30*x),0))
            p.location=q;p.keyframe_insert('location',frame=f0-3+k);p.rotation_euler=(0,0,.5*(1-w));p.keyframe_insert('rotation_euler',frame=f0-3+k)
            o.scale=(s,s,s);o.keyframe_insert('scale',frame=f0-3+k)
        for fr,g,a in((f0-4,0,0),(f0-3,2.4,1),(f0+8,1.5,1),(f0+24,1,1)):o.color=(g,1,1,a);o.keyframe_insert('color',frame=fr)
IM=V((-1.80,-1.36,0));cp=V((-1.55,.2,0));up=(IM-cp).normalized();rt=V((up.y,-up.x,0));ang=math.atan2(rt.y,rt.x)
L1=S.say(1,'是一辆灵车，',loc=(-1.98,-2.12,.125),rot=(math.radians(84),0,ang),size=.20,glow=.75);from_phone(L1)
e=IM+rt*.70-up*.02;L2=S.say(1,'在后面。',loc=(e.x,e.y,.095),rot=(math.radians(80),0,ang),size=.175,glow=.75);from_phone(L2,lift=.10)

go_away(L1,8.6,'fade',20);go_away(L2,9.0,'fade',20)

tc=D.curves.new('MEL','FONT');tc.font=T.font('NotoSerifSC-Bold.otf');tc.size=.50
def raster(body,curve,res,pad,blurs):
    curve.body=body;o=D.objects.new('_r',curve);link(o);bpy.context.view_layer.update();me=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    vs=[v.co.copy() for v in me.vertices];bv=BVHTree.FromPolygons(vs,[p.vertices[:] for p in me.polygons]);x0=min(v.x for v in vs)-pad;x1=max(v.x for v in vs)+pad;y0=min(v.y for v in vs)-pad;y1=max(v.y for v in vs)+pad
    nx,ny=int((x1-x0)/res),int((y1-y0)/res);G=np.zeros((ny,nx))
    for iy in range(ny):
        for ix in range(nx):G[iy,ix]=bv.ray_cast(V((x0+ix*res,y0+iy*res,1)),V((0,0,-1)))[0] is not None
    D.objects.remove(o);out=[G]
    for b in blurs:
        k=np.exp(-.5*(np.arange(-3*b,3*b+1)/b)**2);k/=k.sum();g=np.apply_along_axis(lambda r:np.convolve(r,k,'same'),0,G);out.append(np.apply_along_axis(lambda r:np.convolve(r,k,'same'),1,g))
    return x0,y0,res,out
def sample(G,x0,y0,res,X,Y):
    fx=(X-x0)/res;fy=(Y-y0)/res;ix=np.floor(fx).astype(int);iy=np.floor(fy).astype(int);ok=(ix>=0)&(iy>=0)&(ix<G.shape[1]-1)&(iy<G.shape[0]-1);r=np.zeros(len(X));a,b,u,v=ix[ok],iy[ok],(fx-ix)[ok],(fy-iy)[ok]
    r[ok]=G[b,a]*(1-u)*(1-v)+G[b,a+1]*u*(1-v)+G[b+1,a]*(1-u)*v+G[b+1,a+1]*u*v;return r
ca=D.objects['羊毛地毯'];ca.data=ca.data.copy();MW=ca.matrix_world;bm=bmesh.new();bm.from_mesh(ca.data)
sel=[f for f in bm.faces if f.normal.z>.5 and abs((MW@f.calc_center_median()-IM).dot(rt))<.52 and abs((MW@f.calc_center_median()-IM).dot(up))<.30]
eds={e for f in sel for e in f.edges if all(g in sel_s for g in e.link_faces)} if (sel_s:=set(sel)) else set()
bmesh.ops.subdivide_edges(bm,edges=list(eds),cuts=3,use_grid_fill=True);bm.to_mesh(ca.data);bm.free()
co=np.empty(len(ca.data.vertices)*3);ca.data.vertices.foreach_get('co',co);co=co.reshape(-1,3);wx=co+np.array(MW.translation)-np.array(IM);X=wx@np.array(rt);Y=wx@np.array(up);top=co[:,2]>.012
ca.shape_key_add(name='Basis');adv=[];x=0
for ch in 'Mel':w=T._advance(ch,'NotoSerifSC-Bold.otf')*.50;adv.append((ch,x));x+=w+.012
tot=x;press=np.zeros(len(co));MT=[6.20,6.31,6.40]
for (ch,x),t in zip(adv,MT):
    x0,y0,res,(G,b1,b2)=raster(ch,tc,.0025,.09,(2,14));xx=X+tot/2-x;yy=Y+.17
    a=sample(b1,x0,y0,res,xx,yy);b=sample(b2,x0,y0,res,xx,yy);m=np.clip((a-.12)/.70,0,1);m=m*m*(3-2*m);press=np.maximum(press,m)
    dz=np.where(top,-.0165*m+(1-m)*.020*b*(1-b)*(1-m)-.0015*b,0);c2=co.copy();c2[:,2]=np.maximum(c2[:,2]+dz,np.where(top,.0025,-1));k=ca.shape_key_add(name='压_'+ch);k.data.foreach_set('co',c2.ravel())
    for tt,v in((t,0),(t+.10,.30),(t+.24,.86),(t+.6,.94),(t+1.8,1)):k.value=v;k.keyframe_insert('value',frame=S.f(tt))
at=ca.data.attributes.new('press','FLOAT','POINT');at.data.foreach_set('value',press.astype(np.float32))
g=ca.modifiers[0].node_group=ca.modifiers[0].node_group.copy();n=g.nodes;inst=next(x for x in n if x.type=='INSTANCE_ON_POINTS')
na=n.new('GeometryNodeInputNamedAttribute');na.data_type='FLOAT';na.inputs[0].default_value='press';va=n.new('ShaderNodeValue');va.name='压'
mu=n.new('ShaderNodeMath');mu.operation='MULTIPLY';g.links.new(next(o for o in na.outputs if o.enabled and o.type=='VALUE'),mu.inputs[0]);g.links.new(va.outputs[0],mu.inputs[1]);sb=n.new('ShaderNodeMath');sb.operation='MULTIPLY_ADD';sb.inputs[1].default_value=-.82;sb.inputs[2].default_value=1;g.links.new(mu.outputs[0],sb.inputs[0]);g.links.new(sb.outputs[0],inst.inputs['Scale'])
for tt,v in((6.2,0),(6.7,1)):va.outputs[0].default_value=v;va.outputs[0].keyframe_insert('default_value',frame=S.f(tt))

ld=D.lights.new('RAKE','SPOT');ld.color=(1,.72,.42);ld.shadow_soft_size=.02;ld.spot_size=math.radians(50);ld.spot_blend=.9;rk=ob('RAKE',ld);rk.visible_camera=False
def rake(t):
    a=.0+.30*smooth(6.2,8.5,t)-.55*smooth(10.8,12.0,t);d=(-rt*math.cos(a)+up*math.sin(a+.45)).normalized();return IM+d*1.15+V((0,0,.215))
fr=list(range(170,400,3));bake(rk,'location',fr,rake);bake(rk,'rotation_euler',fr,lambda t:(IM-rake(t)).to_track_quat('-Z','Y').to_euler())
S.key(ld,'energy',[(5.6,0),(6.5,9),(8.4,7),(10.75,5),(11.15,15),(11.9,8),(14.5,3)])
S.dim('灯_台灯',[(4.6,1),(6.3,.62),(10.8,.55),(14,.8),(15.6,.9)])

bpy.context.view_layer.update();ly=-1.42;xs=[-3.6+.005*i for i in range(120)];zs=[ground(x,ly) for x in xs];ez=max(zs[:20]);EX=next(x for x,z in zip(xs,zs) if z<ez-.05)
for o in S.children('pr_paper.002')+S.children('pr_pen'):o.hide_render=o.hide_viewport=True
face=V((-1.98,-.22,0));lc=V((EX-.165,ly,0));lu=(lc-face).normalized();la=math.atan2(-lu.x,lu.y)
P=ob('LETTER',None,loc=(lc.x,lc.y,ez+.006));P.rotation_euler=(0,0,la)
W0,H0=.20,.26;nx,ny=100,130;vs=[];fs=[]
ink=D.curves.new('INK','FONT');ink.font=T.font('LiuJianMaoCao-Regular.ttf');ink.size=.050
rx,ry,rs,(I0,I1,I2)=raster('Dear Papa,',ink,.001,.03,(2,8))
TX,TY=-W0/2+.018,.052
for iy in range(ny+1):
    for ix in range(nx+1):
        x=-W0/2+W0*ix/nx;y=-H0/2+H0*iy/ny;vs.append((x,y,.0015*noise.noise(V((x*14,y*14,3)))+.004*smooth(.07,.10,abs(x))*smooth(-.05,-.13,y)))
fs=[(a:=iy*(nx+1)+ix,a+1,a+nx+2,a+nx+1) for iy in range(ny) for ix in range(nx)]
me=D.meshes.new('LETTER');me.from_pydata(vs,[],fs);A=np.array(vs)
for nm,G in(('i1',I1),('i2',I2)):me.attributes.new(nm,'FLOAT','POINT').data.foreach_set('value',sample(G,rx,ry,rs,A[:,0]-TX,A[:,1]-TY).astype(np.float32))
for p in me.polygons:p.use_smooth=True
sh=ob('LETTER_纸',me,P)
def inkmat():
    m=D.materials.new('LETTERPAPER');m.use_nodes=True;t=m.node_tree;n=t.nodes;K=t.links.new;b=n['Principled BSDF'] if 'Principled BSDF' in n else next(x for x in n if x.type=='BSDF_PRINCIPLED')
    b.inputs['Roughness'].default_value=.7;a1=n.new('ShaderNodeAttribute');a1.attribute_name='i1';a2=n.new('ShaderNodeAttribute');a2.attribute_name='i2';co=n.new('ShaderNodeTexCoord');nz=n.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=70;nz.inputs['Detail'].default_value=6;K(co.outputs['Object'],nz.inputs['Vector'])
    v=n.new('ShaderNodeValue');v.name='洇';mm=lambda op,*a:(lambda q:([K(x,q.inputs[i]) if hasattr(x,'node') else setattr(q.inputs[i],'default_value',x) for i,x in enumerate(a)],q.outputs[0])[1])((lambda q:(setattr(q,'operation',op),q)[1])(n.new('ShaderNodeMath')))
    s=mm('ADD',a2.outputs['Fac'],mm('MULTIPLY',mm('SUBTRACT',nz.outputs[0],.5),.30));th=mm('SUBTRACT',.75,mm('MULTIPLY',v.outputs[0],.66));bl=mm('MULTIPLY',mm('MINIMUM',mm('MAXIMUM',mm('DIVIDE',mm('SUBTRACT',s,th),.16),0),1),mm('MULTIPLY',mm('MINIMUM',v.outputs[0],1),.80))
    mx=n.new('ShaderNodeMix');mx.data_type='RGBA';c=[i for i in mx.inputs if i.type=='RGBA'];c[0].default_value=(.80,.76,.68,1);c[1].default_value=(.012,.02,.09,1);K(bl,mx.inputs[0]);K(next(o for o in mx.outputs if o.type=='RGBA'),b.inputs['Base Color'])
    for tt,x in((8.6,0),(9.0,.25),(9.8,.75),(12,1)):v.outputs[0].default_value=x;v.outputs[0].keyframe_insert('default_value',frame=S.f(tt))
    return m
me.materials.append(inkmat())
im=D.materials.new('INK');im.use_nodes=True;b=next(x for x in im.node_tree.nodes if x.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=(.008,.012,.05,1);b.inputs['Roughness'].default_value=.35
ink.materials.append(im);ink.body='Dear Papa,';ob('INK_Dear',ink,P,(TX,TY,.0022))
for k,(s,l) in enumerate((('Happy New Year from New York.',.021),('It is snowing tonight and',.021),('we are waiting for',.021))):
    c2=D.curves.new('INK2','FONT');c2.font=ink.font;c2.size=l;c2.body=s;c2.materials.append(im);ob('INK_行',c2,P,(TX,.012-.034*k,.0024))
pn=D.objects['pr_pen.001'].copy();link(pn);pn.parent=None;pn.hide_render=pn.hide_viewport=False;pw=D.objects['pr_pen.001'].matrix_world;pn.matrix_world=Matrix.Translation(V((EX-.30,ly+.14,ez+.012))-V((-3.62,-1.42,.488)))@pw

src=D.objects['pr_mask'].data;mm=D.objects.new('MASK',src.copy());link(mm);mc=np.empty(len(src.vertices)*3);src.vertices.foreach_get('co',mc);mc=mc.reshape(-1,3);mc=mc-(mc.min(0)+mc.max(0))/2
hx,hy=mc[:,0].ptp() if hasattr(mc[:,0],'ptp') else np.ptp(mc[:,0]),np.ptp(mc[:,1])
top_z=ez+.0125;ed=EX+.012;r=.035;q1=ed-r;arc=r*math.pi/2;drop=top_z-r-.006-.02;fl=.020
def prof(s):
    s=np.asarray(s,float);x=np.where(s<0,q1+s,0.);z=np.where(s<0,top_z,0.);n1=np.zeros_like(s);n2=np.ones_like(s)
    a=np.clip(s/r,0,math.pi/2);k=(s>=0)&(s<arc);x=np.where(k,q1+r*np.sin(a),x);z=np.where(k,top_z-r+r*np.cos(a),z)
    k=(s>=arc)&(s<arc+drop);x=np.where(k,ed+(s-arc)*.10,x);z=np.where(k,top_z-r-(s-arc),z);x1=ed+drop*.10
    b=np.clip((s-arc-drop)/fl,0,math.pi/2);k=(s>=arc+drop);x=np.where(k,x1+fl*(1-np.cos(b))+np.maximum(0,s-arc-drop-fl*math.pi/2),x);z=np.where(k,top_z-r-drop-fl*np.sin(b),z)
    return x,z,np.where(s<arc,np.where(s<0,0,np.sin(a)),np.where(s<arc+drop,1,np.cos(b))),np.where(s<arc,np.where(s<0,1,np.cos(a)),np.where(s<arc+drop,0,np.sin(b)))
END=arc+drop+fl*math.pi/2+hy/2+.035;S0=-.105
def path(t):
    if t<7.9:return S0
    if t<8.75:return S0+.055*((t-7.9)/.85)**2.2
    u=t-8.75;return min(END,S0+.055+.14*u+3.1*u*u)
tl=next(t/300 for t in range(2600,3300) if path(t/300)>=END)
rng=np.random.RandomState(4);ph=rng.rand(6)*6.28
def shape(t):
    s=path(t)-mc[:,1];x,z,nx_,nz_=prof(s);y=ly+mc[:,0]*(1+.03*np.sin(mc[:,1]*30));air=np.clip((s-arc)/.10,0,1)*np.clip((arc+drop+.03-s)/.08,0,1)
    w=(.0022*np.sin(mc[:,0]*70+ph[0]+mc[:,1]*30)+.0018*np.sin(mc[:,1]*95+ph[1]))*(.35+air)+air*.013*np.sin(s*22-t*17+ph[2])+np.abs(mc[:,0]/hx)**2*.03*air
    if t>tl:k=t-tl;w=w+.007*np.exp(-9*k)*np.maximum(0,np.cos(np.hypot(mc[:,0],mc[:,1])*60-46*k))
    w=np.maximum(w+.002,.0008)+mc[:,2]*.5;return np.stack([x+nx_*w,y,z+nz_*w],1)
F0,F1=S.f(7.9),S.f(tl+.45);mm.data.vertices.foreach_set('co',shape(7)[:].ravel());mm.shape_key_add(name='Basis')
for fr in range(F0,F1+1):
    k=mm.shape_key_add(name=f'm{fr}');k.data.foreach_set('co',shape((fr-1)/30).ravel())
    for a,v in((fr-1,0),(fr,1),(fr+1,0 if fr<F1 else 1)):k.value=v;k.keyframe_insert('value',frame=a)
T._interp(mm.data.shape_keys,'LINEAR')
if not mm.data.materials:mm.data.materials.append(D.materials['pr_mask'])

def area(n,loc,to,e,col,sz):
    d=D.lights.new(n,'AREA');d.size=sz;d.color=col;d.energy=e;o=ob(n,d,None,loc);o.rotation_euler=(V(to)-V(loc)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;return d
cl=area('窗冷光',(-4.1,-1.9,1.6),(-3.2,-1.4,.4),1,(.45,.62,1),.6);S.key(cl,'energy',[(5.5,2),(8,7),(12,5),(15,2)])
wl=area('信暖光',(-2.4,-2.3,1.3),(-3.2,-1.4,.3),1,(1,.75,.45),.25);S.key(wl,'energy',[(6.8,0),(8.2,3.2),(10.3,3),(12,.8)])
for n_ in('窗帘_南窗_北幅',):
    kb=D.objects[n_].data.shape_keys
    if kb and '拉开' in kb.key_blocks:kb.key_blocks['拉开'].value=max(kb.key_blocks['拉开'].value,.75)

L3=S.say(2,'就是你今天晚上去\n吊唁的那位老先生？',loc=(-2.04,-2.36,.80),face=cam,size=.118,aim_frame=S.f(13.6),glow=.42)
L3.root.rotation_euler.x=math.radians(88)
b0=V((-2.04,-2.36,.80));bake(L3.root,'location',range(S.f(11.8),S.f(15.8),2),lambda t:b0+V((-.16*(1-smooth(11.8,14.6,t)),.05*(1-smooth(11.8,14.6,t)),0)))
L3.leave(S.f(15.02),'drop',20)
L4=S.say(4,'已经过世\n的那位？',loc=(-1.475,-2.56,.80),face=cam,size=.036,aim_frame=S.f(17.4),glow=.5);go_away(L4,18.2,'fade',14)

for o in S.children('pr_flute.002'):o.hide_render=o.hide_viewport=True
KX,KZ=1.42,1.15;G0=ob('GLASS',None,loc=GL);G0.scale=(KX,KX,KZ);gl=ob('GLASS_杯',D.objects['pr_flute.005'].data,G0)
PR=[(.0826,.0030),(.084,.0056),(.086,.0076),(.089,.0098),(.094,.0123),(.100,.0149),(.106,.0173),(.114,.0196),(.122,.0216),(.131,.0230),(.140,.0241),(.150,.0247),(.158,.0250),(.165,.0250),(.172,.0249)]
SU=.172;SEG=64;vs=[];zf=[]
for z,r_ in PR:
    for i in range(SEG):a=2*math.pi*i/SEG;vs.append((r_*math.cos(a),r_*math.sin(a),z))
RI=14
for k in range(1,RI):
    r_=.0249*(1-k/RI)
    for i in range(SEG):a=2*math.pi*i/SEG;vs.append((r_*math.cos(a),r_*math.sin(a),SU))
ct=len(vs);vs.append((0,0,SU));bt=len(vs);vs.append((0,0,PR[0][0]-.0008));nr=len(PR)+RI-1
fs=[(k*SEG+i,k*SEG+(i+1)%SEG,(k+1)*SEG+(i+1)%SEG,(k+1)*SEG+i) for k in range(nr-1) for i in range(SEG)]+[((nr-1)*SEG+i,(nr-1)*SEG+(i+1)%SEG,ct) for i in range(SEG)]+[((i+1)%SEG,i,bt) for i in range(SEG)]
me=D.meshes.new('WINE');me.from_pydata(vs,[],fs);me.materials.append(D.materials['pr_champagne']);[setattr(p,'use_smooth',True) for p in me.polygons];wn=ob('WINE',me,G0);wn.shape_key_add(name='Basis')
A=np.array(vs);rr=np.hypot(A[:,0],A[:,1])/.0249;th=np.arctan2(A[:,1],A[:,0]);sf=np.clip((A[:,2]-.158)/(SU-.158),0,1)
modes={'晃x':(rr*np.cos(th),7.5,1.3),'晃y':(rr*np.sin(th),8.3,1.2),'圈1':(np.cos(rr*3.83)*.9,21,2.6),'圈2':(np.cos(rr*10.2)*np.exp(-rr),39,4.0),'凹':(np.exp(-(rr/.33)**2),30,7)}
HIT=[16.03,18.70];AMP={'晃x':.0022,'晃y':.0016,'圈1':.0022,'圈2':.0022,'凹':-.009}
for i,(nm,(shp,w,dc)) in enumerate(modes.items()):
    k=wn.shape_key_add(name=nm);k.slider_min=-10;k.slider_max=10;c2=A.copy();c2[:,2]+=shp*sf*.001;k.data.foreach_set('co',c2.ravel())
    for fr in range(S.f(14),N+2):
        t=(fr-1)/30;v=.12*math.sin(t*5+i)
        for h_ in HIT:
            if t>=h_:x=t-h_;v+=AMP[nm]*1000*math.exp(-dc*x)*math.cos(w*x+(0 if nm=='凹' else -1.2))*min(1,x*20+.3)
        k.value=v;k.keyframe_insert('value',frame=fr)
T._interp(me.shape_keys,'LINEAR')

def ball(n,mat,r=1):
    m=D.meshes.new(n);b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=2,radius=r);b.to_mesh(m);b.free();[setattr(p,'use_smooth',True) for p in m.polygons];m.materials.append(mat);return m
bmtl=D.materials.new('BUBBLE');bmtl.use_nodes=True;b=next(x for x in bmtl.node_tree.nodes if x.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=(1,.93,.75,1);b.inputs['Roughness'].default_value=.05;b.inputs['Alpha'].default_value=.55;b.inputs['Emission Color'].default_value=(1,.85,.55,1);b.inputs['Emission Strength'].default_value=.10
bub,drp=ball('BUB',bmtl),ball('DROP',D.materials['pr_champagne']);sz=SU*KZ
def rad(z):return float(np.interp(z/KZ,[p[0] for p in PR],[p[1] for p in PR]))*KX*.93
def bubble(t0,x,y,z0,r_,v,hold=None):
    o=ob('b',bub,None);T0=(sz-.001-z0)/v
    for k in range(9):
        u=k/8;t=t0+T0*u;w=.0012*math.sin(u*9+x*900);z=z0+(sz-.001-z0)*(u*.75+.25*u*u);R=rad(z);q=V((x+w,y+w*.6));q=q if q.length<R else q.normalized()*R
        o.location=GL+V((q.x,q.y,z));o.keyframe_insert('location',frame=1+t*30);s=r_*(.7+.5*u);o.scale=(s,s,s);o.keyframe_insert('scale',frame=1+t*30)
    for t,s in((t0-.04,0),(t0,r_*.7),(t0+T0,r_*1.2),(t0+T0+.06,0)):o.scale=(s,)*3;o.keyframe_insert('scale',frame=1+t*30)
    T._interp(o,'LINEAR')
cols=[(rnd.uniform(-.014,.014),rnd.uniform(-.014,.014)) for _ in range(5)]
for x,y in cols:
    for i in range(16):bubble(14.4+i*.34+rnd.random()*.1,x*.5,y*.5,.100+rnd.random()*.004,rnd.uniform(.0004,.0007),.055)
for h_ in HIT:
    for i in range(70):
        a=rnd.uniform(0,6.28);r_=.030*math.sqrt(rnd.random());bubble(h_+.05+rnd.random()**1.6*(1.5 if h_<17 else .8),r_*math.cos(a),r_*math.sin(a),rnd.uniform(.125,.18),rnd.uniform(.0004,.0011),rnd.uniform(.05,.10))
    for i in range(26):
        a=6.283*i/26+rnd.uniform(-.1,.1);v=rnd.uniform(.05,.13);vz=rnd.uniform(.55,1.0);r_=rnd.uniform(.0007,.0017);o=ob('d',drp)
        T1=2*vz/9.8
        for k in range(9):
            t=T1*k/8;p=.012+v*t;p=min(p,.0305);o.location=GL+V((p*math.cos(a),p*math.sin(a),sz+vz*t-4.9*t*t));o.keyframe_insert('location',frame=1+(h_+.01+t)*30)
        for t,s in((h_-.02,0),(h_+.01,r_),(h_+T1,r_),(h_+T1+.03,0)):o.scale=(s,s,s*1.2);o.keyframe_insert('scale',frame=1+t*30)
        T._interp(o,'LINEAR')

def pebble(i,hit,dx,tilt):
    H=.0305;L=S.say(i,loc=GL,rot=(math.radians(90),0,math.radians(180-3)),size=H,glow=1.0,shadow=False,light=False);bpy.context.view_layer.update();WI=L.root.matrix_world.inverted()
    t0=hit-.30;peak=.42
    for n_,ch in enumerate(L.chars):
        p,o,j=ch['pos'],ch['o'],ch['jit']
        for z_ in(p,o):z_.animation_data_clear()
        lag=.05*n_;big=n_==0;rest=V((dx,0,.146*KZ-.0)) if big else V((dx*.45+.004*(1 if dx>0 else -1),-.006,.1085*KZ))
        cx=.36*H if big else .18*H;cy=.38*H if big else .10*H
        c0=V((.5*H if False else 0,0,0))
        for fr in range(S.f(t0+lag)-1,N+2):
            t=(fr-1)/30-lag;u=(t-t0)/.30
            if u<1:
                u=max(0,u);a=SPK;e=GL+V((dx*.5,0,sz));w=a.lerp(e,u);w.z=a.z+(e.z-a.z)*u+.115*4*u*(1-u);s=.25+.75*min(1,u*1.6);rz=tilt*3.2*(1-u)
            else:
                x=t-hit;k=1-math.exp(-3.4*x);w=GL+V((dx*(.5+.5*k)+.003*math.exp(-1.6*x)*math.sin(7*x),0,sz+(rest.z-sz)*k+.0022*math.exp(-1.0*x)*math.sin(6.5*x)));s=1;rz=tilt*math.exp(-1.7*x)*math.cos(5.5*x)
                if not big:w.x=GL.x+dx*.5+(rest.x-dx*.5)*k;w.y=GL.y+rest.y*k
                g_=smooth(18.95,19.35,t);w+=V((.00055*g_*math.sin(t*2*math.pi*7.3+dx*90),0,.00045*g_*math.sin(t*2*math.pi*9.1+dx*50)));rz+=.035*g_*math.sin(t*2*math.pi*8.2+dx*70)
                for h2 in HIT:
                    if hit<h2<t:y=t-h2;w.x+=(.0025 if dx>0 else -.0025)*math.exp(-3*y)*math.sin(11*y);rz+=.22*math.exp(-3*y)*math.sin(9*y)
            q=WI@w;p.location=q-V((0,.38*H*s,0));p.keyframe_insert('location',frame=fr);p.rotation_euler=(0,0,rz);p.keyframe_insert('rotation_euler',frame=fr);o.scale=(s,s,s);o.keyframe_insert('scale',frame=fr)
        a=S.f(t0+lag)
        for fr,g_,al in((a-1,0,0),(a,2,1),(S.f(hit),1.8,1),(S.f(hit+.7),1,1)):o.color=(g_,1,1,al);o.keyframe_insert('color',frame=fr)
    return L

pebble(3,HIT[0],.0162,.5);pebble(5,HIT[1],-.0162,-.45)
bk=area('酒后光',(-1.52,-2.95,.98),GL+V((0,0,.17)),1,(1,.70,.34),.12);S.key(bk,'energy',[(13.5,0),(15.4,.8),(19.6,1.0)])
S.dim('灯_壁灯',[(14,1),(15.6,.5)])
sc.frame_set(1)
