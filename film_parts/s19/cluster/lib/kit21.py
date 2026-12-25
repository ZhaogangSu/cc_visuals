"""render script"""
import bpy,math,random,json,os,sys
from mathutils import Vector,noise
D=bpy.data;C=bpy.context;S=C.scene
def setup(frames,exposure=None,blur=.5):
    S.frame_start=1;S.frame_end=frames;S.render.fps=30;S.render.use_motion_blur=True;S.render.motion_blur_shutter=blur
    if exposure is not None:S.view_settings.exposure=exposure
def lerp(keys,f,ease=True):
    """render script"""
    ks=sorted(keys);one=not hasattr(ks[0][1],'__len__');K=[(k,(v,) if one else tuple(v)) for k,v in ks]
    if f<=K[0][0]:r=K[0][1]
    elif f>=K[-1][0]:r=K[-1][1]
    else:
        i=max(j for j in range(len(K)-1) if K[j][0]<=f);t0,a=K[i];t1,b=K[i+1];h=t1-t0;u=(f-t0)/h;r=[]
        for n in range(len(a)):
            d=(b[n]-a[n])/h
            def m(j):
                if j<=0:return (K[1][1][n]-K[0][1][n])/(K[1][0]-K[0][0])
                if j>=len(K)-1:return (K[-1][1][n]-K[-2][1][n])/(K[-1][0]-K[-2][0])
                p=(K[j][1][n]-K[j-1][1][n])/(K[j][0]-K[j-1][0]);q=(K[j+1][1][n]-K[j][1][n])/(K[j+1][0]-K[j][0])
                return 0 if p*q<=0 else 2*p*q/(p+q)
            if not ease:r.append(a[n]+d*(f-t0));continue
            ma,mb=m(i),m(i+1);u2,u3=u*u,u*u*u
            r.append((2*u3-3*u2+1)*a[n]+(u3-2*u2+u)*h*ma+(3*u2-2*u3)*b[n]+(u3-u2)*h*mb)
    return r[0] if one else Vector(r) if len(r)==3 else tuple(r)
def camera(frames,pos,aim,lens=35,fstop=2.8,focus=None,shake=1.,roll=0,seed=21,clip=.02):
    """render script"""
    k=D.cameras.new('CAM');c=D.objects.new('CAM',k);S.collection.objects.link(c);S.camera=c;k.clip_start=clip;k.clip_end=3000
    k.dof.use_dof=fstop is not None
    if fstop:k.dof.aperture_fstop=fstop
    c.rotation_mode='QUATERNION';g=lambda v,f:lerp(v,f) if isinstance(v,list) else v;last=None
    for f in range(1,frames+1):
        p=Vector(g(pos,f));a=Vector(g(aim,f));L=g(lens,f);t=f/30
        n=lambda s,q:noise.noise((t*q,seed*3.7+s*11.3,.5))
        j=Vector((n(1,.6)*.02+n(2,2.1)*.004,n(3,.6)*.02,n(4,.7)*.016+n(5,2.3)*.004))*shake
        q=(a-p).to_track_quat('-Z','Y');w=35/max(L,1)*shake
        from mathutils import Quaternion as Q
        q=q@Q((1,0,0),(n(6,.7)*.010+n(7,2.6)*.0022)*w)@Q((0,1,0),(n(8,.6)*.010+n(9,2.4)*.0022)*w)@Q((0,0,1),n(10,.5)*.010*w+math.radians(g(roll,f)))
        if last and q.dot(last)<0:q.negate()
        last=q.copy();c.location=p+j;c.rotation_quaternion=q;k.lens=L
        c.keyframe_insert('location',frame=f);c.keyframe_insert('rotation_quaternion',frame=f);k.keyframe_insert('lens',frame=f)
        if fstop:k.dof.focus_distance=g(focus,f) if focus is not None else (a-p).length;k.dof.keyframe_insert('focus_distance',frame=f)
    return c
def key(ob,path,keys,ease=True,index=-1):
    """render script"""
    for f in range(int(keys[0][0]),int(keys[-1][0])+1):
        v=lerp(keys,f,ease)
        if index>=0:getattr(ob,path)[index]=v
        elif '.' in path or '[' in path:
            h,_,t=path.rpartition('.');setattr(ob.path_resolve(h),t,v)
        else:setattr(ob,path,v)
        ob.keyframe_insert(path,frame=f,index=index)
def exposure(keys):key(S,'view_settings.exposure',keys)
def hide(*names):
    for n in names:
        c=D.collections.get(n)
        for o in (c.all_objects if c else [D.objects[n]] if n in D.objects else []):
            if o:o.hide_render=True;o.hide_viewport=True
def lock_step(f,beat=30):
    """render script"""
    t=(f-1)/beat;return -.012*abs(math.sin(math.pi*t))**.6+.006,.010*math.sin(math.pi*t)
