"""render script"""
import bpy,json,math,os,random,difflib
from mathutils import Vector as V, noise
import text3d as T
HERE=os.path.dirname(os.path.abspath(__file__))
TL=json.load(open(os.path.join(HERE,'..','takes','05_timeline.json'),encoding='utf-8'))
CN={'Xiaoyu':'小雨','Maggie':'玛姬','Victoria':'维多利亚','He':'他','Narrator':'旁白'}
take=None;N=0
def f(t):return int(round(t*30))+1
def begin(name):
    global take,N
    take=TL['takes'][name];N=take['frames'];s=bpy.context.scene;s.frame_start=1;s.frame_end=N;s.render.fps=30;s.render.fps_base=1
    for o in [o for o in bpy.data.objects if o.type=='CAMERA']:bpy.data.objects.remove(o)
    s.frame_set(1);return N
def _cr(K,t):
    """render script"""
    if t<=K[0][0]:return K[0][1].copy()
    if t>=K[-1][0]:return K[-1][1].copy()
    i=max(j for j in range(len(K)) if K[j][0]<=t);i=min(i,len(K)-2)
    def tan(j):
        if j==0:return (K[1][1]-K[0][1])/(K[1][0]-K[0][0])*.35
        if j==len(K)-1:return (K[-1][1]-K[-2][1])/(K[-1][0]-K[-2][0])*.35
        a=(K[j][1]-K[j-1][1])/(K[j][0]-K[j-1][0]);b=(K[j+1][1]-K[j][1])/(K[j+1][0]-K[j][0])
        return V([0 if x*y<=0 else 2*x*y/(x+y) for x,y in zip(a,b)])
    h=K[i+1][0]-K[i][0];u=(t-K[i][0])/h;a,b=K[i][1],K[i+1][1];p,q=tan(i),tan(i+1)
    return a*(2*u**3-3*u*u+1)+p*h*(u**3-2*u*u+u)+b*(3*u*u-2*u**3)+q*h*(u**3-u*u)
def camera(keys,shake=1.,fstop=2.8,roll=None,seed=5,clip=.01):
    """render script"""
    s=bpy.context.scene;d=bpy.data.cameras.new('CAM');c=bpy.data.objects.new('CAM',d);s.collection.objects.link(c);s.camera=c;d.clip_start=clip;d.clip_end=5000;d.dof.use_dof=True;d.dof.aperture_fstop=fstop
    P=[(k[0],V(k[1])) for k in keys];Q=[(k[0],V(k[2])) for k in keys];L=[(k[0],V((k[3],0,0))) for k in keys];F=[(k[0],V(k[4] if len(k)>4 else k[2])) for k in keys];Z=[(a,V((b,0,0))) for a,b in(roll or [(0,0),(1,0)])]
    c.rotation_mode='QUATERNION';last=None;w=.006*shake
    for fr in range(0,N+2):
        t=(fr-1)/30;n=lambda k,sp:noise.noise(V((t*sp+k*17.3+seed,k*3.1,seed*.7)))
        p=_cr(P,t);q=_cr(Q,t);lens=_cr(L,t).x;dist=(q-p).length
        p=p+V((n(1,.55),n(2,.6),n(3,.7)))*w*1.6+V((n(4,2.3),n(5,2.6),n(6,3.1)))*w*.35;q=q+V((n(7,.5),n(8,.45),n(9,.6)))*dist*w*1.3+V((n(10,2.2),n(11,2.5),n(12,2.9)))*dist*w*.3
        r=(q-p).to_track_quat('-Z','Y')
        from mathutils import Quaternion
        r=r@Quaternion((0,0,1),math.radians(_cr(Z,t).x+n(13,.4)*.5*shake))
        if last and last.dot(r)<0:r=-r
        last=r;c.location=p;c.rotation_quaternion=r;c.keyframe_insert('location',frame=fr);c.keyframe_insert('rotation_quaternion',frame=fr)
        d.lens=lens;d.keyframe_insert('lens',frame=fr);fd=(r.inverted()@(_cr(F,t)-p));d.dof.focus_distance=max(.03,-fd.z);d.dof.keyframe_insert('focus_distance',frame=fr)
    T._interp(c,'LINEAR');T._interp(d,'LINEAR');s.frame_set(1);return c
def subs(cam):
    """render script"""
    for l in take['lines']:
        if l['who']=='旁白':T.narr(l['text'],f(l['start']),f(l['end']))
        else:T.CUES.append({'k':'line','who':l['who'],'zh':l['text'],'en':'','f0':f(l['start']),'f1':f(l['end'])})
    T.finish(cam)
def said(who=None):
    """render script"""
    return [(l['start'],l['end'],l['who'],l['text']) for l in take.get('said',take['lines']) if who in(None,l['who'])]
def key(o,path,pairs,interp='BEZIER',index=-1):
    """render script"""
    for t,v in pairs:
        if index<0:setattr(o,path,v)
        else:getattr(o,path)[index]=v
        o.keyframe_insert(path,index=index,frame=f(t))
    if interp!='BEZIER':T._interp(o,interp,path=path)
def dim(group,pairs):
    """render script"""
    for o in bpy.data.collections[group].objects:
        if o.type!='LIGHT':continue
        e=o.data.energy
        if o.data.users>1:o.data=o.data.copy()
        for t,v in pairs:o.data.energy=e*v;o.data.keyframe_insert('energy',frame=f(t))
def mood(ev=1.9,吊灯=.10,壁灯=.30,画灯=.45,台灯=.75,门厅=.35):
    """render script"""
    bpy.context.scene.view_settings.exposure=ev
    for g,k in(('灯_吊灯',吊灯),('灯_壁灯',壁灯),('灯_画灯',画灯),('灯_台灯',台灯),('灯_门厅',门厅)):
        for o in bpy.data.collections[g].objects:
            if o.type=='LIGHT':
                if o.data.users>1:o.data=o.data.copy()
                o.data.energy*=k
def led(pairs):
    """render script"""
    m=bpy.data.materials['pr_phled_on'];b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Emission Strength'];o=bpy.data.objects['pr_led'];p=o.matrix_world.translation
    d=bpy.data.lights.new('LEDGLOW','POINT');d.color=(1,.04,.02);d.shadow_soft_size=.004;g=bpy.data.objects.new('LEDGLOW',d);g.location=p+V((0,0,.02));bpy.context.scene.collection.objects.link(g)
    for t,v in pairs:
        b.default_value=30*v;b.keyframe_insert('default_value',frame=f(t));d.energy=.12*v;d.keyframe_insert('energy',frame=f(t))
def hide(*names):
    """render script"""
    for n in names:
        c=bpy.data.collections.get(n)
        if c:c.hide_render=c.hide_viewport=True;continue
        o=bpy.data.objects.get(n)
        if o:
            for x in[o,*o.children_recursive]:x.hide_render=x.hide_viewport=True
def children(name):o=bpy.data.objects[name];return [o,*o.children_recursive]
