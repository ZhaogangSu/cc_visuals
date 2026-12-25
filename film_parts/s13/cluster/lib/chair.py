"""render script"""
import bpy,math,os
from mathutils import Matrix,Vector
LIB=os.path.dirname(os.path.abspath(__file__));BLEND=os.path.join(os.path.dirname(LIB),'sets','prop_chair.blend')
OB=None;HOME=None;EV=[];DT=1/240
REAR=.2525
ALPHA=6.6
def _s(t): t=max(0.,min(1.,t));return t*t*(3-2*t)
def _fps(): r=bpy.context.scene.render;return r.fps/r.fps_base
def place(replace='dining_chair_02',loc=None,rz=None,name=None):
    """render script"""
    global OB,HOME,EV
    with bpy.data.libraries.load(BLEND) as(a,b): b.objects=['翁老板旧皮椅']
    o=b.objects[0];bpy.context.scene.collection.objects.link(o);old=bpy.data.objects.get(replace) if replace else None
    if name: o.name=name
    if old:
        bpy.context.view_layer.update();m=old.matrix_world;l=m.translation.copy();z=m.to_euler().z;old.hide_render=old.hide_viewport=True
    else: l=Vector((0,0,0));z=0.
    if loc is not None: l=Vector(loc)
    if rz is not None: z=rz
    OB=o;HOME=(l,z);EV=[];o.rotation_mode='XYZ';_bake();return o
def back(帧,距离=.29,twist=6.,lift=2.5):
    """render script"""
    EV.append(('back',(帧-1)/_fps(),float(距离),math.radians(twist),math.radians(lift)));EV.sort(key=lambda e:e[1]);_bake()
def sit(帧,weight=1.,scoot=.035,slow=1.6):
    """render script"""
    EV.append(('sit',(帧-1)/_fps(),float(weight),float(scoot),float(slow)));EV.sort(key=lambda e:e[1]);_bake()
def _slip(t,K):
    p=0.
    for a,b,v in K:
        if t<=a: return p
        if t<b: return p+(v-p)*_s(((t-a)/(b-a))**1.25)
        p=v
    return p
BK=((.05,.17,.45),(.215,.33,.83),(.365,.465,1.));SK=((-.12,.10,.44),(.17,.31,.80),(.36,.47,1.))
def _hops(t,t0,peak,e=.40,n=4):
    w=math.sqrt(2*ALPHA*max(peak,1e-9));t-=t0
    for _ in range(n):
        T=2*w/ALPHA
        if t<0: return 0.
        if t<T: return w*t-.5*ALPHA*t*t
        t-=T;w*=e
    return 0.
def _land(t0,peak,e=.40,n=3):
    w=math.sqrt(2*ALPHA*peak);r=[]
    for _ in range(n): t0+=2*w/ALPHA;r.append((t0,w));w*=e
    return r
def _ring(t,hz,dec,amp): return amp*math.exp(-dec*t)*math.sin(2*math.pi*hz*t) if t>0 else 0.
def _lag(e): return (e[4]-1)*.59
def _springs(T):
    n=int(T/DT)+2;A=[0.]*n;L=[0.]*n;x=1.;v=0.;y=1.;w=0.;cr=1.;pk=1.
    def load(t):
        a=b=1.
        for e in EV:
            if e[0]=='back' and t>e[1]-.16: a=1-_s((t-e[1]+.16)/.24);b=1-_s((t-e[1]+.20)/.14)
            if e[0]=='sit':
                e=(e[0],e[1]+_lag(e),e[2])
                if t>e[1]+.50: a=e[2]*(.55*_s((t-e[1]-.50)/.30)+.45*_s((t-e[1]-.62)/.75))
                if t>e[1]+.85: b=e[2]*(_s((t-e[1]-.85)/.55))
                if t>e[1]+1.26: b-=.35*_s((t-e[1]-1.26)/.10)*(1-_s((t-e[1]-1.52)/.30));a+=.03*_s((t-e[1]-1.26)/.10)*(1-_s((t-e[1]-1.52)/.30))
        return a,b
    for i in range(n):
        a,b=load(i*DT)
        for _ in range(2):
            h=DT/2;up=a<x;f=2*math.pi*(3.4 if up else 2.3);z=.80 if up else .52
            v+=(f*f*(a-x)-2*z*f*v)*h;x+=v*h;g=2*math.pi*4.2;w+=(g*g*(b-y)-2*.22*g*w)*h;y+=w*h
        cr+=(a-cr)*DT/(1.5 if a<cr else .9)
        A[i]=.80*x+.20*cr;L[i]=y
    return (lambda t:A[max(0,min(n-1,int(t/DT)))]),(lambda t:L[max(0,min(n-1,int(t/DT)))])
def _pose(t):
    d=0.;yaw=0.;th=0.;sx=0.;prev=(0.,0.)
    for e in EV:
        q=t-e[1]
        if e[0]=='back':
            if q<-.02: continue
            k=_slip(q,BK);d=prev[0]+e[2]*k;yaw=prev[1]+e[3]*(.7*_slip(q-.012,BK)+.3*k)
            th=max(_hops(q,.045,e[4]*.42,n=1),_hops(q,.205,e[4]))
            for a,b,_ in BK: th+=abs(_ring(q-b,11,16,math.radians(.16)))
            for x,w in _land(e[1]+.205,e[4]): sx+=_ring(t-x,8.5,9,.0011*w/.75)
            nd=(prev[0]+e[2],prev[1]+e[3])
            if q>1.2: prev=nd
            else: prev=(d,yaw) if q<0 else nd
        else:
            if q<-.12: continue
            q=(q+.12)/e[4]-.12 if q<-.12+.59*e[4] else q-_lag(e)
            s=min(e[3],abs(prev[0])*.5);k=_slip(q,SK);m=_slip(q,((1.30,1.42,.62),(1.47,1.58,1.)))
            d=prev[0]*(1-k)+s*k*(1-m)+.004*_s((q-.50)/.05)*(1-m);yaw=prev[1]*(1-.82*k-.18*k*m)
            th=math.radians(.35)*_s((q+.12)/.08)*(1-_s((q-.44)/.04))*(0 if q>.5 else 1)
            sx+=_ring(q-.50,7.5,8,.0010)+_ring(q-1.42,9,14,.0004)+_ring(q-1.58,9,14,.0005)
            if q>1.8: prev=(0.,0.)
    return d,yaw,max(0.,th),sx
def hits():
    r=[]
    for e in EV:
        if e[0]=='back': r+=[(e[1]+.05,'蹭',1.),(e[1]+.215,'蹭',.8),(e[1]+.365,'蹭',.5)]+[(x,'磕',min(1,w/.75)) for x,w in _land(e[1]+.205,e[4])]
        else: g=_lag(e);z=e[4];r+=[(e[1]-.12,'蹭',.5),(e[1]-.12+.29*z,'蹭',.45),(e[1]-.12+.48*z,'蹭',.35),(e[1]+g+.50,'坐',1.),(e[1]+g+1.30,'挪',.4),(e[1]+g+1.47,'挪',.3)]
    return sorted(r)
def _bake():
    o=OB;S=bpy.context.scene;fps=_fps();N=S.frame_end;l,z=HOME;kb=o.data.shape_keys;kb.animation_data_clear();o.animation_data_clear();fa,fl=_springs(N/fps+.1);C={}
    for f in range(1,N+1):
        t=(f-1)/fps;d,yaw,th,sx=_pose(t);a,b=fa(t),fl(t)
        occ=max(0.,min(1.,b));br=math.sin(2*math.pi*.27*t+.6*math.sin(.9*t))
        a+=.010*br*occ;b+=.055*br*occ
        R=Matrix.Rotation(-th,3,'X');p=Vector((0,REAR,0));Q=Matrix.Rotation(z+yaw,3,'Z');q=Q@(p-R@p);w=l+Matrix.Rotation(z,3,'Z')@Vector((sx,d,0))+q
        e=(Q@R).to_euler('XYZ')
        for k,v in(('location',w),('rotation_euler',e)):
            for i in range(3): C.setdefault((o,k,i),[]).append((f,v[i]))
        C.setdefault((kb,'key_blocks["坐着"].value',0),[]).append((f,a));C.setdefault((kb,'key_blocks["后仰"].value',0),[]).append((f,b))
    from bpy_extras import anim_utils
    for x in(o,kb):
        ad=x.animation_data_create();ac=bpy.data.actions.new('椅子_'+('形' if x is kb else '动'));sl=ac.slots.new('KEY' if x is kb else 'OBJECT','椅');ad.action=ac;ad.action_slot=sl;cb=anim_utils.action_ensure_channelbag_for_slot(ac,sl)
        for (y,k,i),v in C.items():
            if y is not x: continue
            fc=cb.fcurves.new(k,index=i);fc.keyframe_points.add(len(v));fc.keyframe_points.foreach_set('co',[q for p in v for q in p]);fc.keyframe_points.foreach_set('interpolation',[1]*len(v));fc.update()
