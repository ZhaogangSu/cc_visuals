import sys,os; sys.path.insert(0,os.path.abspath(os.path.join(os.path.dirname(__file__),'../../lib')))
from s02 import *; import bisect
S,N=begin('_feed09',1.2); S.render.use_motion_blur=False
c=D.collections['HEARSE']; c.hide_render=False; c.hide_viewport=False
def lc(l):
    if l.collection==c: l.exclude=False; l.hide_viewport=False
    for k in l.children: lc(k)
lc(bpy.context.view_layer.layer_collection)
H=D.objects['HEARSE_ROOT']; WB=2.843; yT=-7.9; RT=5.6; pts=[]
for o in H.children_recursive: o.hide_render=False
for i in range(401): u=i/400; pts.append((2.7*u*u*(3-2*u),WB+u*(-4.3-WB)))
for i in range(1,101): pts.append((2.7,-4.3+(yT+4.3)*i/100))
for i in range(1,301): a=i/300*math.pi/2; pts.append((2.7-RT*(1-math.cos(a)),yT-RT*math.sin(a)))
pts.append((2.7-RT-40,yT-RT)); cum=[0]
for a,b in zip(pts,pts[1:]): cum.append(cum[-1]+math.dist(a,b))
def along(s):
    i=min(len(pts)-2,max(0,bisect.bisect_right(cum,s)-1)); u=(s-cum[i])/(cum[i+1]-cum[i]); a,b=pts[i],pts[i+1]; return Vector((lerp(a[0],b[0],u),lerp(a[1],b[1],u)))
def head(s): d=along(s+.45)-along(max(0,s-.45)); return math.atan2(d.x,-d.y)
AM=mat('amb',(.02,.02,.02),.3,emit=(1,.30,.01),power=0); e=next(n for n in AM.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Emission Strength']
WH=mat('wht',(.02,.02,.02),.3,emit=(.85,.92,1),power=10)
def strip(P,r,m):
    cu=D.curves.new('st','CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.use_fill_caps=True; sp=cu.splines.new('POLY'); sp.points.add(len(P)-1)
    for q,p in zip(sp.points,P): q.co=(*p,1)
    cu.materials.append(m); o=link(D.objects.new('st',cu)); o.parent=H
strip([(-.835,-1.99,.62),(-.835,-1.98,.72),(-.832,-1.955,.82),(-.825,-1.93,.92)],.060,AM); strip([(-1.09,-.62,1.10),(-1.02,-.66,1.10)],.035,AM); strip([(-.86,3.72,.95),(-.86,3.72,1.15)],.060,AM)
for sx in(-1,1): strip([(sx*.66,-2.135,.72),(sx*.66,-2.125,.82)],.04,WH)
def lamp(kind,loc,en,col,rot=(0,0,0)):
    d=D.lights.new('l',kind); d.energy=en; d.color=col
    if kind=='SPOT': d.spot_size=1.1; d.spot_blend=.8
    o=link(D.objects.new('l',d)); o.parent=H; o.location=loc; o.rotation_euler=rot; return o
for sx in(-1,1): lamp('SPOT',(sx*.7,-2.3,.76),220,(.84,.92,1),(math.radians(84),0,math.pi))
B=[lamp('POINT',(-1.15,-2.2,.75),0,(1,.32,.02)),lamp('POINT',(-1.15,3.6,1.0),0,(1,.32,.02))]
for f in range(1,N+1):
    s=5.2+15.8*((f-1)/(N-1)); q=along(s); h=head(s); q=q+Vector((math.sin(h),-math.cos(h)))*WB; H.location=(q.x,q.y,0); H.rotation_euler=(0,0,h); H.keyframe_insert('location',frame=f); H.keyframe_insert('rotation_euler',frame=f)
    on=((f-1)//4)%2==0; e.default_value=110 if on else 0; e.keyframe_insert('default_value',frame=f)
    for b in B: b.data.energy=320 if on else 0; b.data.keyframe_insert('energy',frame=f)
    for w in('FL','FR','RL','RR'): o=D.objects['WHEEL_'+w]; o.rotation_euler=(s/.38,0,-.35 if w[0]=='F' and 9<s<20 else 0); o.keyframe_insert('rotation_euler',frame=f)
cd=D.cameras.new('c'); cam=link(D.objects.new('c',cd)); cam.location=(-3.0,-20.2,3.7); cd.lens=22; S.camera=cam; cam.rotation_euler=(Vector((.7,-9.0,.5))-cam.location).to_track_quat('-Z','Y').to_euler()
