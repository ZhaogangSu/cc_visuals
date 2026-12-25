import bpy,os,sys,math,random; ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../..')); sys.path.insert(0,ROOT+'/cluster/lib'); sys.path.insert(0,ROOT+'/cluster/takes/22-03')
import s22 as K, text3d as T, common34 as Z
from mathutils import Vector as V,Matrix,Quaternion
FR=K.init(270);S=bpy.context.scene;R=random.Random(2204);C1,C2=58,106
B=Z.blanket('throw',1);K.shoes('after')

ph,lcd,lit=Z.phone();G0=V((.79,-1.235,.036));RP,RQ=Z.REST
def phone(f):
    if f<=5: d=(5-f)/30;return G0+V((.45*d,-.55*d,.62*d+4.9*d*d)),RQ@Quaternion((1,0,0),math.pi+1.2*(5-f)/4)@Quaternion((0,0,1),.5*(5-f)/4)
    k=min(1,(f-5)/8);p=G0.lerp(RP,k);p.z+=.045*4*k*(1-k);q=RQ@Quaternion((1,0,0),math.pi*(1-K.smooth(k)))@Quaternion((0,0,1),.35*(1-k))
    if f>13: m=(f-13)/5;p.z+=.007*max(0,4*m*(1-m)) if m<1 else 0;q=RQ@Quaternion((0,1,0),.10*max(0,1-(f-13)/12)*math.sin((f-13)*1.7))
    return p,q
for f in range(0,FR+1): Z.kf(ph,f,*phone(f))
lit([(1,1),(30,1),(31,.55),(46,.5),(50,.12),(54,0),(FR,0)],1.4)

for i in range(7):
    o=Z.bead('甩水',R.uniform(.0008,.0018));v=V((R.uniform(-.7,.7),R.uniform(-.2,.9),R.uniform(.5,1.3)));L=9+i%4
    for k in range(L+1): t=k/30;Z.kf(o,5+k,G0+v*t+V((0,0,-4.9*t*t)))
    K.hide(o,0,4);K.hide(o,5+L,FR+1)

for n,(st,mid) in dict(SLIPPERS_V=((1.12,-1.86),(1.66,-1.52)),SLIPPERS_M=((.42,-1.72),(-.75,-.55)),SLIPPERS_X=((-.42,-1.84),(.12,-1.22))).items():
    o=Z.get(n)
    if not o or 'after' not in K.SHOES[n]: continue
    e,a,_=K.SHOES[n]['after'];a0=K.SHOES[n]['sleep'][1]
    for f in range(0,FR+1):
        k=1-math.exp(-f/13.);p=V((*st,.022)).lerp(V((*mid,.022)),min(1,k*1.9)) if k<.5263 else V((*mid,.022)).lerp(V(e),min(1,(k-.5263)/.47));o.rotation_mode='XYZ';o.location=p;o.rotation_euler=(0,0,math.radians(a0+(a-a0+(360 if n.endswith('V') else 0))*k));o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
Z.floor_clear();K.sofa_fix(1.)

for w,st in(('V',46),('M',60),('X',74)): K.sofa_rise(w,st,1,FR)

ps=[o for o in bpy.data.collections['沙发靠枕'].objects if o.name.startswith('靠枕2')]
for o in bpy.data.collections['沙发靠枕'].objects:
    if o.name.startswith('靠枕3'): o.hide_render=o.hide_viewport=True
c=V((-.68,-2.60,.68));bm={o:o.matrix_world.copy() for o in ps if not o.parent}
def pil(f):
    t=(f-C1-2)/30;x=K.ev(f,[(C1+6,0),(C1+22,.55),(C1+32,1)]);p=c.lerp(V((-.62,-2.16,.64)),x);a=1.05*x
    if f>C1+32: u=(f-C1-32)/30;p=V((-.62,-2.16+.75*min(u,.36),.64-min(4.9*u*u,.52)));a=1.05+3.2*min(u,.42)
    return Matrix.Translation(p)@Matrix.Rotation(-a,4,'X')@Matrix.Translation(-c)
for o,m in bm.items():
    for f in range(1,FR+1): M=pil(f)@m;Z.kf(o,f,M.to_translation(),M.to_quaternion())

TR=[Z.tree(B,FR)];best=None;SW=0
if B.get('s22'):
    import s22_cloth as C
    P=C.positions(B,FR);ny,nx=P.shape[:2];CA_=[(V(P[j,i].tolist()),min(i,nx-1-i,max(0,j-5),max(0,ny-6-j))) for j in range(6,ny-6,2) for i in range(0,nx,2)]
else: CA_=[(h[0],9) for x in range(-12,13) for y in range(-12,13) for h in [Z.down(TR[0],RP.x+.04*x-.2,RP.y+.04*y+.2)] if h]
for p,edge in CA_:
    w=p-RP;w.z=0;d=w.length
    if not .13<d<.60 or p.z<.03: continue
    w/=d;cd=(-w*.20+V((0,0,.12))).normalized();h=TR[0].ray_cast(p+cd*.30,-cd)
    if not h[0] or (h[0]-p).length>.012: continue
    n=h[1] if h[1].dot(cd)>0 else -h[1];U_=cd.orthogonal().normalized();W_=cd.cross(U_);fl=0
    for x,y in((.015,0),(-.015,0),(0,.015),(0,-.015)): q=TR[0].ray_cast(p+cd*.3+U_*x+W_*y,-cd);fl+=abs((q[3] if q[0] else .6)-h[3])
    b_=TR[0].ray_cast(RP+V((0,0,.02))-w*.24+V((0,0,.16)),(p-(RP+V((0,0,.02))-w*.24+V((0,0,.16)))).normalized());vis=0 if b_[0] and (b_[0]-p).length<.03 else 1
    sc=n.dot(cd)*1.2-fl*6-abs(d-.20)*4-.05*min(abs(edge-3),12)-vis*.6
    if best is None or sc>best[0]: best=(sc,h[0],n,cd,w)
_,SP,SN,CD,WD=best;print('## 鱼鳞在',[round(x,3) for x in SP],'离手机',round((SP-RP).length,3),'分',round(best[0],2))
U=(V((0,0,1))-CD*CD.z).normalized();RT=U.cross(CD).normalized();sm=Z.scale_mat();SC=[]
def lies(x,y):
    """render script"""
    v=0
    for a,b in((0,0),(.008,0),(-.008,0),(0,.008),(0,-.008)):
        h=TR[SW].ray_cast(SP+RT*(x+a)+U*(y+b)+CD*.2,-CD)
        if h[0] and abs(h[3]-.2)<.02: v+=1.5-abs(h[3]-.2)*30
    return v
A3=max(range(0,360,15),key=lambda a:lies(.021*math.cos(math.radians(a)),.017*math.sin(math.radians(a))));X3,Y3=.021*math.cos(math.radians(A3)),.017*math.sin(math.radians(A3));print('## 第三片压在布上',round(lies(X3,Y3),2),'/7.5')
for i,(x,y,r,tl) in enumerate(((-.0060,.0010,.0052,(.25,-.2)),(.0018,.0052,.0043,(-.9,.75)),(X3,Y3,.0036,(.7,.5)))):
    h=TR[SW].ray_cast(SP+RT*x+U*y+CD*.2,-CD);p,n=(h[0],h[1]) if h[0] else (SP,SN);n=n if n.dot(CD)>0 else -n
    o=Z.add('鱼鳞',Z.scale_mesh(i+1));o.data.materials.append(sm);o.scale=(r,r,r);o.rotation_mode='QUATERNION';o.rotation_quaternion=Z.axes((n*.6+CD*.4+RT*tl[0]*.5+U*tl[1]*.5).normalized(),U,R.uniform(0,360));o.location=p+n*((.0012 if Z.real() else Z.LIFT*.9+.0008)+.0009+.0006*i);SC.append((p,n,r));q=o.modifiers.new('t','SOLIDIFY');q.thickness=.055
    b=Z.bead('湿',r*.20,.5);b.rotation_mode='QUATERNION';b.rotation_quaternion=o.rotation_quaternion;b.location=o.location+o.rotation_quaternion@V((r*.3,r*.15,r*.16))
    K.hide(o,0,C2-2);K.hide(b,0,C2-2)

for x,y,q in((.0135,-.004,.0008),(.0125,-.0015,.0005),(.010,-.013,.0009)):
    o=Z.bead('水珠',q,.42,ph);o.location=(x,.0175+y,.0053);K.hide(o,0,20)
Z.fine_weave(4.);wt=Z.stain(B,'腥水');wt.location=SP;wt.scale=(.0085,.012,.010)

cu=bpy.data.curves.new('绒毛','CURVE');cu.dimensions='3D';cu.bevel_depth=.000045;cu.bevel_resolution=0
for i in range(70 if Z.real() else 26000):
    a=R.uniform(0,6.283);q=(.017 if Z.real() else .080)*math.sqrt(R.random());h=TR[SW].ray_cast(SP+RT*q*math.cos(a)*1.35+U*q*math.sin(a)+CD*.2,-CD)
    if not h[0]: continue
    p,n=h[0],h[1] if h[1].dot(CD)>0 else -h[1];t=n.orthogonal().normalized();w=n.cross(t);b=R.uniform(0,6.283);d=(t*math.cos(b)+w*math.sin(b));L=R.uniform(.0018,.0062);cv=R.uniform(-1.4,1.4);e=n.cross(d);sp=cu.splines.new('POLY');sp.points.add(4)
    for k in range(5): u=k/4;sp.points[k].co=(*(p+n*(L*.62*u*(1-.45*u)+Z.LIFT+.0004)+d*L*.75*u+e*L*.35*cv*u*u),1);sp.points[k].radius=1-.7*u
mm=K.mat('羊绒毛尖',(.40,.375,.35),.9);mm.node_tree.nodes['Principled BSDF'].inputs['Sheen Weight'].default_value=.6;cu.materials.append(mm);fz=Z.add('绒毛',cu);K.hide(fz,0,C2-2)

cam=K.camera(lens=75);
Z.cuts(cam,[(1,C1-1,[(1,(1.38,-1.385,.140),(.80,-1.22,.120),45),(6,(1.365,-1.38,.135),(.76,-1.19,.082),45),(24,(1.10,-1.295,.112),(.69,-1.135,.066),50),(C1-1,(1.02,-1.265,.104),(.69,-1.13,.056),52)],-1.2),
 (C1,C2-1,[(C1,(1.52,-1.36,.80),(.62,-2.36,.50),75),(C2-1,(1.24,-1.30,.76),(.16,-2.37,.50),75)],0),
 (C2,FR,[(C2,SP-WD*.225+V((0,0,.138)),SP-U*.006,100),(160,SP-WD*.165+V((0,0,.098)),SP-U*.006,100),(208,SP-WD*.155+V((0,0,.094)),SP-U*.007,100),(246,RP-WD*.215+V((0,0,.150)),RP+WD*.020,100),(FR,RP-WD*.200+V((0,0,.140)),RP+WD*.014,100)],1)],hand=.12,seed=41)
for f,a in((5,.0025),): T.shake_camera(cam,f,a,9,seed=f)
Z.focus(cam,[(1,C1-1,[(1,(.80,-1.24,.06)),(12,RP),(C1-1,RP)],.045),(C1,C2-1,[(C1,(1.0,-2.28,.54)),(C1+8,(1.0,-2.28,.54)),(C1+26,(.38,-2.28,.53)),(C2-1,(.1,-2.28,.53))],.075),(C2,FR,[(C2,SP),(212,SP),(240,RP+V((0,0,.006))),(FR,RP+V((0,0,.006)))],.020)],FR)
if Z.real():
    import s22_cloth as C
    Z.fur(B,cam,frames=[6,20,30,50,C2,160,208,230,270])
G,A=Z.lights('22-04',cam,[(1,(-1.75,-2.02,.80),(.6,-1.3,.12),20,.45),(C1,(-2.1,-2.50,1.45),(.4,-2.4,.5),34,.6),(C2,Z.lamp_at(TR[0],SP,CD),SP,34,.22)],window=.3)
G.aim(C1,at=(.35,-2.35,.52));G.aim(C2,at=tuple(SP));G.level(C2,key=1.1,sky=2.2)

g=K.area(SP-RT*.5+U*.28-CD*.02,SP,0,.10,(.93,.97,1),'鳞光')
for f in range(C2-1,FR+1,3): k=(f-C2)/(FR-C2);g.location=SP-RT*(.42-.62*k)+U*.36+CD*(.05+.08*math.sin(math.pi*k));g.rotation_euler=(SP-g.location).to_track_quat('-Z','Y').to_euler();g.keyframe_insert('location',frame=f);g.keyframe_insert('rotation_euler',frame=f)
for f,e in((C2-1,0),(C2,.18),(FR,.18)): g.data.energy=e;g.data.keyframe_insert('energy',frame=f)
Z.dust(((.2,-2.6,.3),(1.4,-1.3,1.0)),n=70,seed=8)
K.sub('小雨','回来了？！',at=40,frames=42);K.sub('维多利亚','你臭死了。',at=120);K.sub('维多利亚','你身上全是鱼的味道。',at=165)
S.frame_set(1);Z.finish_look()
T.finish(cam)
