"""render script"""
import bpy,os,sys,json,math,random
from mathutils import Vector,Quaternion,noise
HERE=os.path.dirname(os.path.abspath(__file__));CL=os.path.dirname(HERE);sys.path.insert(0,os.path.join(CL,'lib'))
import text3d as T
TL=json.load(open(os.path.join(HERE,'s25_timeline.json'),encoding='utf-8'))
LINES={l[0]:dict(id=l[0],who=l[1],wav=l[2],t=l[3],dur=l[4],zh=l[5],en=l[6],take=k) for k,v in TL['takes'].items() for l in v['lines']}
f=lambda s:1+round(s*30)
def begin(take):
    s=bpy.context.scene;s.frame_start=1;s.frame_end=TL['takes'][take]['frames'];s.render.fps=30;s.render.fps_base=1;s.render.use_motion_blur=True;s.render.motion_blur_shutter=.5
    random.seed(take);s.frame_set(1);return s
def hide(*names):
    for n in names:
        c=bpy.data.collections.get(n);o=bpy.data.objects.get(n)
        if c:
            c.hide_render=True;c.hide_viewport=True
        if o:o.hide_render=True;o.hide_viewport=True
        if not c and not o:print('hide: not found',n)
def say(lid,zh=None,en=None,who=None,**k):
    l=LINES[lid];s=f(l['t'])
    return T.speak(who or l['who'],zh or l['zh'],en=l['en'] if en is None else en,start=s,dur=round(l['dur']*30),**k)
def narr(lid):
    l=LINES[lid];T.narr(l['zh'],f(l['t']),f(l['t']+l['dur']))
def finish(cam=None):T.finish(cam)
def _cr(P,ts,t):
    if t<=ts[0]:return P[0]
    if t>=ts[-1]:return P[-1]
    i=max(k for k in range(len(ts)) if ts[k]<=t);h=ts[i+1]-ts[i];u=(t-ts[i])/h
    m=lambda j:(P[j+1]-P[j-1])/(ts[j+1]-ts[j-1]) if 0<j<len(P)-1 else (P[1]-P[0])/(ts[1]-ts[0])*.6 if j==0 else (P[-1]-P[-2])/(ts[-1]-ts[-2])*.6
    a,b=m(i)*h,m(i+1)*h;return P[i]*(2*u**3-3*u**2+1)+a*(u**3-2*u**2+u)+P[i+1]*(-2*u**3+3*u**2)+b*(u**3-u**2)
def camera(keys,fstop=2.8,focus='look',shake=1.0,seed=1,step=1,roll=None,name='CAM25'):
    """render script"""
    s=bpy.context.scene;d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);s.collection.objects.link(o);s.camera=o
    d.sensor_width=36;d.clip_start=.004;d.clip_end=6000;d.dof.use_dof=True;d.dof.aperture_fstop=fstop;o.rotation_mode='QUATERNION'
    ts=[k[0] for k in keys];A=[Vector(k[1]) for k in keys];B=[Vector(k[2]) for k in keys];C=[Vector((k[3],0,0)) for k in keys]
    q0=None
    for fr in range(s.frame_start,s.frame_end+1,step):
        p,l=_cr(A,ts,fr),_cr(B,ts,fr);t=fr/30;n=lambda a,k:noise.noise((t*a+seed*7.13,k*3.7,seed*1.9))
        dist=(l-p).length;amp=min(1,dist/1.2)
        p=p+Vector((n(.7,1),n(.7,2),n(.9,3)))*.010*shake*amp
        q=(l-p).to_track_quat('-Z','Y');r=(_cr([Vector((x,0,0)) for _,x in roll],[x for x,_ in roll],fr).x if roll else 0)
        q=q@Quaternion((0,0,1),r+n(.5,6)*.006*shake)@Quaternion((1,0,0),(n(1.1,4)*.006+n(4,7)*.0012)*shake)@Quaternion((0,1,0),(n(1.0,5)*.007+n(4,8)*.0012)*shake)
        if q0 and q.dot(q0)<0:q.negate()
        q0=q.copy();o.location=p;o.rotation_quaternion=q;o.keyframe_insert('location',frame=fr);o.keyframe_insert('rotation_quaternion',frame=fr)
        d.lens=_cr(C,ts,fr).x;d.keyframe_insert('lens',frame=fr)
        if focus=='look':d.dof.focus_distance=max(.02,dist);d.dof.keyframe_insert('focus_distance',frame=fr)
    if isinstance(focus,(list,tuple)):
        for fr,x in focus:d.dof.focus_distance=x;d.dof.keyframe_insert('focus_distance',frame=fr)
    s.frame_set(1);return o
