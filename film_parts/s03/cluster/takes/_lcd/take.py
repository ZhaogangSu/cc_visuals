"""render script"""
import sys,os; sys.path.insert(0,os.path.abspath(os.path.join(os.path.dirname(__file__),'../../lib')))
from s02 import *
S,N=begin('_lcd',1.0); S.render.use_motion_blur=False; O=D.objects; rad=math.radians
H=O['HEARSE_ROOT']; WB=2.843; yT=-7.9; RT=5.6; pts=[]
for i in range(401): u=i/400; pts.append((2.7*u*u*(3-2*u),WB+u*(-4.3-WB)))
for i in range(1,101): pts.append((2.7,-4.3+(yT+4.3)*i/100))
for i in range(1,301): a=i/300*math.pi/2; pts.append((2.7-RT*(1-math.cos(a)),yT-RT*math.sin(a)))
pts.append((-42.9,yT-RT)); cum=[0]
for a,b in zip(pts,pts[1:]): cum.append(cum[-1]+math.dist(a,b))
import bisect
def along(s):
    i=min(len(pts)-2,max(0,bisect.bisect_right(cum,s)-1)); u=(s-cum[i])/(cum[i+1]-cum[i]); return Vector((lerp(pts[i][0],pts[i+1][0],u),lerp(pts[i][1],pts[i+1][1],u)))
def pose(s):
    if s<=0: return Vector((0,0,0)),0
    a,b=along(max(0,s-.45)),along(s+.45); d=b-a; h=math.atan2(d.x,-d.y); return Vector((*(along(s)+Vector((math.sin(h),-math.cos(h)))*WB),0)),h
def em(name,col): m=mat(name,(.02,.02,.02),.25,emit=col,power=0); return next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Emission Strength'],m
def strip(P,r,m):
    cu=D.curves.new('st','CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; sp=cu.splines.new('POLY'); sp.points.add(len(P)-1)
    for q,c in zip(sp.points,P): q.co=(*c,1)
    cu.materials.append(m); o=link(D.objects.new('st',cu)); o.parent=H
hs,HL=em('l_white',(.82,.91,1)); as_,AM=em('l_amb',(1,.30,.01)); rs,RD=em('l_red',(1,.02,.01))
for sx in(-1,1):
    strip([(sx*.79,-2.045,.60),(sx*.79,-2.02,.80),(sx*.78,-1.96,.97)],.013,HL); strip([(sx*.66,-2.135,.74),(sx*.66,-2.125,.80)],.028,HL); strip([(sx*.86,3.72,.92),(sx*.84,3.70,1.18)],.022,RD)
strip([(-.835,-1.99,.62),(-.832,-1.955,.82),(-.825,-1.93,.92)],.020,AM); strip([(-.90,3.66,.92),(-.88,3.64,1.12)],.024,AM); strip([(-1.09,-.62,1.10),(-1.02,-.66,1.10)],.012,AM)
def lamp(k,loc,c,r=(0,0,0)):
    ld=D.lights.new('l',k); ld.color=c; ld.shadow_soft_size=.06; ld.energy=0
    if k=='SPOT': ld.spot_size=rad(62)
    o=link(D.objects.new('l',ld)); o.parent=H; o.location=loc; o.rotation_euler=r; o.visible_camera=False; return ld
beam=[lamp('SPOT',(sx*.7,-2.3,.76),(.84,.92,1),(rad(86.5),0,math.pi)) for sx in(-1,1)]; bl=[lamp('POINT',p,(1,.32,.02)) for p in((-1.05,-2.3,.8),(-1.1,3.9,1.0))]; tl=lamp('POINT',(0,4.1,1),(1,.03,.02)); dome=lamp('POINT',(0,.35,1.5),(1,.72,.42))

rd=D.objects['road'].data
import numpy as np
n=len(rd.vertices); co=np.empty(n*3,np.float32); rd.vertices.foreach_get('co',co); co=co.reshape(-1,3); at={}
for k in('snow','wet','tone'): a=np.empty(n,np.float32); rd.attributes[k].data.foreach_get('value',a); at[k]=a
for i in np.nonzero(abs(co[:,0]-5)<7)[0]:
    x,y=float(co[i,0]),float(co[i,1]); p=Vector((x*3.1,y*3.1,0)); d=max(abs(x)-.95,abs(y-.7)-3.05)+.045*noise.noise(p)+.03*noise.noise(p*4); k=1-ease(-.05,.05,d); pud=max(0,min(1,.62+.75*noise.noise(Vector((x*.45,y*.45,3)))))
    at['wet'][i]=(1-k)*max(at['wet'][i],pud); at['snow'][i]=at['snow'][i]*(1-k)-.12*k; at['tone'][i]=lerp(at['tone'][i]*.8,3.2+.5*noise.noise(p*2),k)
for k in at: rd.attributes[k].data.foreach_set('value',at[k])
cd=D.cameras.new('TAKE'); c=link(D.objects.new('TAKE',cd)); S.camera=c; cd.clip_end=400
EY=(10.35,-24.3,1.72)

P=[(0,0,0,0,(0,.6,.85),205,.8),(0,0,0,0,(.1,-1.9,.75),340,-.5),(0,0,0,0,(1.0,-.2,1.05),500,.6),(0,38,0,0,(1.0,-.3,1.05),390,-1),(0,60,0,0,(1.0,-.3,1.05),300,.4),(0,5,0,0,(.95,-.6,1.0),420,1.2),
 (0,0,9,0,(0,-1.9,.75),290,0),(3.2,0,9,0,(0,-.8,.8),215,-1),(6.8,0,9,0,(0,-1.2,.85),240,.8),(12.0,0,9,1,(0,-.4,.9),190,-.6),(17.0,0,9,1,(0,.8,.95),210,.5),(21.0,0,9,1,(-.2,3.2,.95),330,-.8),(26.5,0,9,1,(0,3.0,1.0),260,.6),(None,0,0,0,(0,.5,.1),200,0)]
EX=[((3.5,-9,1.5),(-5.5,2.45,1.3),85),((-1.0,-13,1.6),(.1,-8.1,.7),60),((4.6,2.0,1.7),(.1,8.1,.9),58),((6.0,12,1.7),(0,20,.8),75),((9.6,-2,1.7),(-5.2,5.8,2.1),110),((3,-20,1.7),(-9,-14,2.5),40),((4.0,26,1.7),(.05,14.4,.9),70),((-3.4,-6,1.6),(-5.4,2.4,1.5),50)]
def key(o,p,v,f): setattr(o,p,v); o.keyframe_insert(p,frame=f)
hd=[H];
def tree(o): return [o]+[y for x in o.children for y in tree(x)]
HT=[o for o in tree(H)]+([O['hl2']] if 'hl2' in O else [])
for f in range(1,N+1):
    if f<=14:
        s,door,hl,ind,tg,lens,rl=P[f-1]; q,h=pose(s or 0); eye=Vector(EY); M=Matrix.Translation(q)@Matrix.Rotation(h,4,'Z'); to=M@Vector(tg) if s is not None else Vector(tg)
    else: (eye,to,lens),s,door,hl,ind,rl,q,h=EX[f-15],None,0,0,0,(f%3-1)*1.5,Vector(),0; eye=Vector(eye); to=Vector(to)
    key(H,'location',q,f); key(H,'rotation_euler',(0,0,h),f); key(O['DOOR_FL'],'rotation_euler',(0,0,-rad(door)),f)
    for w in('FL','FR'): key(O['WHEEL_'+w],'rotation_euler',(0,0,-.35 if s and 9<s<20 else 0),f)
    for o in HT: key(o,'hide_render',s is None,f)
    for sk,v in((hs,hl),(as_,30*ind),(rs,5 if hl else 0)): key(sk,'default_value',v,f)
    for b in beam: key(b,'energy',220*(hl>0),f)
    for b in bl: key(b,'energy',14*ind,f)
    key(tl,'energy',8*(hl>0),f); key(dome,'energy',9*(door>3),f)
    key(c,'location',eye,f); key(c,'rotation_euler',((to-eye).to_track_quat('-Z','Y').to_matrix()@Matrix.Rotation(rad(rl),3,'Z')).to_euler(),f); key(cd,'lens',lens,f)
O['santa'].hide_render=False
