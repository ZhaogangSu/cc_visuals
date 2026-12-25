import bpy,os,sys,math,random; ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../..')); sys.path.insert(0,ROOT+'/cluster/lib'); sys.path.insert(0,ROOT+'/cluster/takes/22-03')
import s22 as K, text3d as T, common34 as Z
from mathutils import Vector as V,Matrix,Quaternion,noise as N
FR=K.init(360);S=bpy.context.scene;R=random.Random(2203);STOP=262;HIT=245;PRE=214
B=Z.blanket('sleep',1,stop=STOP);K.shoes('sleep');Z.floor_clear();K.sofa_fix(.35)
for o in bpy.data.collections['沙发靠枕'].objects:
    if o.name.startswith('靠枕3'): o.hide_render=o.hide_viewport=True

ph,c,lit=Z.phone();OWN=not Z.real('phone')
if not OWN:
    import s22_cloth as C
    C.phone(ph,1,FR+1,start=1,stop=STOP);S.frame_set(1);bpy.context.view_layer.update();Q=ph.rotation_euler.to_quaternion();PX,PY=ph.location.x,ph.location.y;L0={f:None for f in ()}
else: PX,PY=1.10,-2.33;h=Z.down(Z.tree(B,1),PX,PY);Q=Z.axes(h[1]*.55+V((.55,.5,.3)).normalized()*.95,V((0,0,1)),9)
UP=Q@V((0,1,0));FN=Q@V((0,0,1));PT=None if OWN else Z.path(ph);wet=V((PX+.055,PY+.075,0));Hs={}
for f in [*range(1,STOP+16,4),STOP+16]:
    t=Z.tree(B,f);h=Z.down(t,wet.x,wet.y);Hs[f]=(Z.down(t,PX,PY)[0]+UP*.009+FN*.006 if OWN else PT(f),h[0]+V((0,0,Z.LIFT)))
def at(f,k):
    f=max(1,min(f,STOP+16));a=max(x for x in Hs if x<=f);b=min(x for x in Hs if x>=f);return Hs[a][k] if a==b else Hs[a][k].lerp(Hs[b][k],(f-a)/(b-a))
def pp(f): return at(f,0)+V((0,0,-(.0014*math.exp(-(f-HIT)/3)*math.cos((f-HIT)*1.7) if f>=HIT else 0)))
if OWN:
    for f in range(0,FR+2): Z.kf(ph,f,pp(f),Q)

    for i,(a,l,w,s) in enumerate(((UP*-.017+FN*.006,.040,.012,.014),(Q@V((.024,-.006,0)),.010,.032,.011),(Q@V((-.024,-.010,0)),.010,.032,.012))):
        e=Z.add('褶',None);e.rotation_mode='QUATERNION';e.rotation_quaternion=Q;e.scale=(l,w,.05)
        for f in range(1,FR+1,3): e.location=pp(f)+a;e.keyframe_insert('location',frame=f)
        tx=bpy.data.textures.new('褶','BLEND');tx.progression='SPHERICAL';m=B.modifiers.new('褶%d'%i,'DISPLACE');m.texture=tx;m.texture_coords='OBJECT';m.texture_coords_object=e;m.mid_level=0;m.strength=s;B.modifiers.move(len(B.modifiers)-1,i)

P1=pp(HIT);T1=Z.tree(B,1)
def sf(x):
    return max((h[0] for i in range(12) for h in [Z.down(T1,x,-2.40+.05*i)] if h),key=lambda q:q.z,default=V((x,-2.2,.75)))
AX=[sf(-.42),sf(.40),sf(1.08)];ZT=max(a.z for a in AX)
CD=(V((FN.x,FN.y,0)).normalized()*.80+V((.45,.35,0))+V((0,0,.62))).normalized() if not OWN else (V((.60,.52,0)).normalized()+V((0,0,.42))).normalized()
E1,E2=118,186
print('## 手机看得见',sum(T1.ray_cast(P1+UP*.0175+Q@V((x,y,.004)),CD,.45)[0] is None for x in(-.01,0,.01) for y in(-.006,0,.006)),'/9 三处顶',[tuple(round(c,2) for c in a) for a in AX])
MID=V((.36,-2.12,ZT-.20))
cam=K.camera(lens=60)
Z.cuts(cam,[(1,E1,[(1,(2.02,-1.62,ZT+.19),(.30,-2.42,ZT-.08),60),(60,(1.93,-1.68,ZT+.205),(.40,-2.41,ZT-.07),60),(E1,(1.80,-1.72,ZT+.215),(.62,-2.38,ZT-.065),60)],-.5),
 (E1+1,E2,[(E1+1,(1.92,-.92,ZT+.50),MID,58),(E2,(1.74,-.96,ZT+.46),MID+V((.03,0,0)),58)],.6),
 (E2+1,FR,[(E2+1,P1+CD*.47+V((.02,0,.006)),P1+UP*.004+V((-.014,.004,0)),100),(HIT,P1+CD*.375,P1+UP*.0095+V((-.012,.003,0)),100),(262,P1+CD*.35,P1+UP*.0115+V((-.011,.003,0)),100),(FR,P1+CD*.225,P1+UP*.0165+V((-.004,.001,0)),100)],.8)],hand=.30,seed=22)
Z.focus(cam,[(1,E1,[(1,AX[0]),(28,AX[0]),(52,AX[1]),(72,AX[1]),(98,AX[2]),(E1,AX[2])],.10),(E1+1,E2,[(E1+1,AX[1]),(E2,AX[1])],.09),(E2+1,FR,[(E2+1,pp),(FR,pp)],.016)],FR)
if Z.real():
    import s22_cloth as C
    Z.fur(B,cam,frames=[1,40,80,E1,E1+1,150,E2,E2+1,215,245,300,360])
G,A=Z.lights('22-03',cam,[(1,(-2.1,-2.50,1.45),(.5,-2.4,ZT-.1),78,.5),(E1+1,(-1.75,-2.75,ZT+.62),(.3,-2.3,ZT-.12),95,.5),(E2+1,Z.lamp_at(Z.tree(B,HIT),P1+UP*.02,CD),P1,20,.22)])
G.level(246,46,key=.30,sky=.45,warm=.6)
for f,e in((246,3.6),(292,1.1),(360,.7)): A[2].data.energy=e;A[2].data.keyframe_insert('energy',frame=f)
lit([(1,0),(251,0),(252,.35),(253,1.1),(255,.75),(257,1),(360,1)],1.5)

e=Z.stain(B,'湿印')
for f in range(PRE-1,FR+1,3): e.location=at(f,1);e.keyframe_insert('location',frame=f)
for f,s in((PRE-1,.0001),(PRE,.003),(PRE+5,.006),(PRE+40,.010),(FR,.012)): Z.kf(e,f,s=s)
def fall(hit,to,r=.0021):
    o=Z.bead('水滴',r)
    for f in range(hit-13,hit+1): d=(hit-f)/30;Z.kf(o,f,to+V((.004*d,0,.35*d+4.9*d*d)),s=(1-.12*math.sin(f*1.9),1-.12*math.sin(f*1.9),1.18+.15*math.sin(f*1.9)))
    K.hide(o,0,hit-13);K.hide(o,hit+1,FR+1)
def burst(hit,at_,n,nv,sp,seed):
    r=random.Random(seed);u=nv.orthogonal().normalized();w=nv.cross(u)
    for i in range(n):
        a=2*math.pi*(i+r.random()*.7)/n;v=(u*math.cos(a)+w*math.sin(a))*r.uniform(.25,.9)*sp+nv*r.uniform(.35,1.25)*sp;q=Z.bead('溅',r.uniform(.00025,.0008));L=r.randint(6,14)
        for k in range(L+1): t=k/30;Z.kf(q,hit+k,at_+v*t+V((0,0,-4.9*t*t)),s=1-.6*k/L)
        K.hide(q,0,hit);K.hide(q,hit+L,FR+1)
W=at(PRE,1);fall(PRE,W+V((0,0,.004)));burst(PRE,W+V((0,0,.004)),8,V((0,0,1)),.35,1)
HP=P1+Q@V((.0030,.0150,.0070))
fall(HIT,HP);burst(HIT,HP,22,(FN+V((0,0,.8))).normalized(),.75,2)

for i,(x,y,r) in enumerate(((.003,-.0025,.0034),(-.0052,.0032,.0011),(.0098,.0042,.0008),(-.0080,-.0058,.0009),(.0110,-.0120,.0013),(-.0015,.0070,.0006),(-.0118,.0012,.0006),(-.004,-.021,.0010))):
    o=Z.bead('水珠',r,.42,ph);p=V((c.x+x,c.y+y,.0053))
    for k in range(0,16): Z.kf(o,HIT+k,p,s=(1+.55*math.exp(-k/3)*math.cos(k*1.5),1+.55*math.exp(-k/3)*math.cos(k*1.5+.8),1-.5*math.exp(-k/3)*math.cos(k*1.5)))
    Z.kf(o,FR,p+(V((0,-.0016,0)) if i==0 else V((0,0,0))));K.hide(o,0,HIT-1 if i==0 else HIT+1)
Z.dust(((.55,-2.75,.55),(1.5,-1.85,1.15)),n=120)
S.frame_set(1)
Z.finish_look()
T.finish(cam)
