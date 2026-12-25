"""render script"""
import bpy,math,os,json,random
from mathutils import Vector as V,Matrix,Quaternion,noise
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));S=bpy.context.scene;D=bpy.data;O=D.objects
FPS=30
def begin(frames):
    S.render.fps=30;S.render.fps_base=1;S.frame_start=1;S.frame_end=frames;S.render.use_motion_blur=True;S.render.motion_blur_shutter=.5
def cues(take):return json.load(open(R+'/audio/09_cues.json',encoding='utf-8'))[take]
def fr(sec):return 1+sec*FPS
def sm(x,a=0.,b=1.):
    x=max(0.,min(1.,(x-a)/(b-a) if b!=a else float(x>=a)));return x*x*(3-2*x)
def spline(K,f):
    """render script"""
    T=[k[0] for k in K];P=[V(k[1]) if hasattr(k[1],'__len__') else V((k[1],0,0)) for k in K]
    if f<=T[0]:r=P[0]
    elif f>=T[-1]:r=P[-1]
    else:
        i=max(j for j in range(len(T)-1) if T[j]<=f);d=T[i+1]-T[i];u=(f-T[i])/d
        m=lambda j:(P[1]-P[0])/(T[1]-T[0]) if j==0 else (P[-1]-P[-2])/(T[-1]-T[-2]) if j==len(T)-1 else (P[j+1]-P[j-1])/(T[j+1]-T[j-1])
        r=P[i]*(2*u**3-3*u*u+1)+m(i)*d*(u**3-2*u*u+u)+P[i+1]*(-2*u**3+3*u*u)+m(i+1)*d*(u**3-u*u)
    return r if hasattr(K[0][1],'__len__') else r.x
def lin(o):
    """render script"""
    a=o.animation_data and o.animation_data.action
    if not a:return
    for fc in _curves(a):
        for k in fc.keyframe_points:k.interpolation='LINEAR'
def _curves(a):
    if hasattr(a,'fcurves') and len(getattr(a,'fcurves')):return list(a.fcurves)
    return [fc for l in a.layers for s in l.strips for b in s.channelbags for fc in b.fcurves]
def step(o,path,f,v,index=-1):
    """render script"""
    setattr(o,path,v) if index<0 else getattr(o,path).__setitem__(index,v);o.keyframe_insert(path,index=index,frame=f)
    for fc in _curves(o.animation_data.action):
        if fc.data_path==path:
            for k in fc.keyframe_points:k.interpolation='CONSTANT'
def camera(frames,pos,look,lens=35,fstop=2.8,focus=None,roll=0,shake=1.,seed=9,sensor=36,every=1,clip=(.01,3000)):
    """render script"""
    c=D.cameras.new('CAM');o=O.new('CAM',c);S.collection.objects.link(o);S.camera=o;c.sensor_width=sensor;c.clip_start,c.clip_end=clip;c.dof.use_dof=True;o.rotation_mode='QUATERNION'
    g=lambda x,f:spline(x,f) if isinstance(x,list) else (V(x) if hasattr(x,'__len__') else x)
    q0=None
    for f in range(0,frames+2,every):
        t=f/FPS;p=g(pos,f);l=g(look,f);d=l-p;q=d.to_track_quat('-Z','Y') if abs(d.normalized().z)<.9995 else Quaternion((1,0,0,0))
        n=lambda k,h:sum(noise.noise(V((t*h*m+seed*7.3+k*31.7,k*3.1,m)))/m for m in(1,2.1,4.3))
        q=q@Quaternion((0,0,1),math.radians(g(roll,f)+n(1,.35)*.35*shake))@Quaternion((1,0,0),math.radians(n(2,.45)*.32*shake))@Quaternion((0,1,0),math.radians(n(3,.4)*.32*shake))
        if q0 and q0.dot(q)<0:q=-q
        q0=q;o.location=p+V((n(4,.4),n(5,.37),n(6,.5)))*.004*shake;o.rotation_quaternion=q;c.lens=g(lens,f);c.dof.aperture_fstop=g(fstop,f);c.dof.focus_distance=max(.03,((g(focus,f) if focus else l)-p).length)
        o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f);c.keyframe_insert('lens',frame=f);c.dof.keyframe_insert('aperture_fstop',frame=f);c.dof.keyframe_insert('focus_distance',frame=f)
    lin(o);lin(c);return o
def bake(o,frames,fn,paths=('location',),start=0,every=1):
    """render script"""
    for f in range(start,frames+2,every):
        v=fn(f);v=v if len(paths)>1 else (v,)
        for p,x in zip(paths,v):setattr(o,p,x);o.keyframe_insert(p,frame=f)
    lin(o)

import sys as _s;_s.path.insert(0,R+'/lib');import text3d as T3
CAST={k:dict(c=v['color'],e=v['glow']) for k,v in T3.CAST.items() if isinstance(v,dict)}
def mat(who,emit=None,color=None,**k):
    """render script"""
    return T3.material(who,emit,color)
def glyph(s,size,m,kind='zh',depth=.12,bevel=.012,who='众人'):
    c=D.curves.new('字_'+s,'FONT');c.body=s;q=T3.CAST.get(who,T3.CAST['众人']);n=q['font' if kind=='zh' else 'latin']
    if kind=='zh' or any(ch in T3.MISSING.get(n,'') for ch in s):n=next((T3._font_for(ch,n,True) for ch in s if ch in T3.MISSING.get(n,'')),n)
    c.font=T3.font(n);c.size=size;c.extrude=size*depth/2;c.bevel_depth=size*bevel;c.bevel_resolution=2;c.align_x='LEFT';c.materials.append(m);o=O.new('字_'+s,c);S.collection.objects.link(o);return o
PUN='，。！？、：；…—“”,.!?'
def say(who,zh,en='',size=.1,m=None,en_size=.42,gap=.30,align='CENTER',depth=None,bevel=.012,kind_zh='zh',kind_en='en',breaks=None):
    """render script"""
    root=O.new('句_'+who,None);S.collection.objects.link(root);m=m or mat(who);depth=T3.CAST.get(who,T3.CAST['众人'])['weight']*1.2 if depth is None else depth;Z=[];E=[];rows=zh.split('|');bpy.context.view_layer.update()
    def lay(items,y,sp,B):
        bpy.context.view_layer.update();w=0;X=[]
        for o,a in items:X.append(w);w+=(a if a else o.dimensions.x)+sp
        w-=sp;x0={'CENTER':-w/2,'LEFT':0,'RIGHT':-w}[align]
        for (o,a),x in zip(items,X):o.location=(x0+x,y,0);o.parent=root;B.append(o)
    y=(len(rows)-1)*size*1.18
    for r in rows:
        it=[]
        for ch in r:
            if ch==' ':continue
            it.append((glyph(ch,size,m,'zh',depth,bevel,who),size*(.5 if ch in PUN else 1.0)))
        lay(it,y,size*.04,Z);y-=size*1.18
    if en:
        y=-size*gap-size*en_size
        for r in en.split('|'):
            lay([(glyph(w,size*en_size,m,'en',depth,bevel,who),None) for w in r.split()],y,size*en_size*.30,E);y-=size*en_size*1.2
    return root,Z,E
def face(root,loc,normal=None,up=(0,0,1),look=None):
    """render script"""
    n=(V(look)-V(loc) if look is not None else V(normal)).normalized();u=V(up);x=u.cross(n).normalized();u=n.cross(x);root.matrix_world=Matrix.Translation(loc)@Matrix((x,u,n)).transposed().to_4x4()
def pop(o,f,dur=5,frm=(0,0,-.4),scale=0.,over=1.12):
    """render script"""
    h=o.location.copy();s=o.scale.copy()
    for a,k,q in((f-1,0,scale),(f+dur*.6,1,over),(f+dur,1,1.)):
        o.location=h+V(frm)*(1-k);o.scale=s*max(q,1e-4);o.keyframe_insert('location',frame=a);o.keyframe_insert('scale',frame=a)
    step(o,'hide_render',0,True);step(o,'hide_render',f-1,False)
def zh_times(line,n):
    """render script"""
    w=line['words'];a,b=w[0][1],w[-1][2];return [a+(b-a)*i/max(1,n) for i in range(n)]

def hearse(frames,y,sway=1.,lane=-1.75):
    """render script"""
    r=O['灵车_根'];fn=y if callable(y) else (lambda f:spline(y,f));r.rotation_mode='XYZ'
    z0=r.location.z
    bake(r,frames,lambda f:(lane+noise.noise(V((f*.02,1.5,0)))*.05*sway,fn(f),z0+noise.noise(V((f*.13,7,0)))*.008*sway),('location',))
    new='BODY_shell' in O or any(o.get('hero_part')=='BODY_shell' for o in r.children_recursive);k=-1/.3815 if new else 1/.38
    for n in('FL','FR','RL','RR'):
        w=O['WHEEL_'+n];w.rotation_mode='XYZ';w0=w.rotation_euler.copy();yy=fn(0);bake(w,frames,lambda f:(w0.x+(fn(f)-yy)*k,w0.y,w0.z),('rotation_euler',))
    return r
def lamps(gain={},**K):
    """render script"""
    r=O['HEARSE_ROOT']
    for k,v in K.items():
        assert k in r.keys(),k
        if isinstance(v,(int,float)):r[k]=float(v)
        else:
            for f,x in v:r[k]=float(x);r.keyframe_insert(f'["{k}"]',frame=f)
            for fc in _curves(r.animation_data.action):
                if fc.data_path==f'["{k}"]':
                    for q in fc.keyframe_points:q.interpolation='LINEAR'
    N={'head':'HF_beam_','drl':'HF_drl_light','tail':'HR_L_tail','brake':'HR_L_brake','turn_r':'turn','turn_l':'turn','plate':'HR_L_plate','reverse':'HR_L_reverse'}
    for k,g in gain.items():
        for o in r.children_recursive:
            if o.type=='LIGHT' and N[k] in o.name:o.data.exposure=math.log2(g)
    r.update_tag();return r
def signal(K):
    """render script"""
    for f,v in K:
        S['signal']=float(v);S.keyframe_insert('["signal"]',frame=f)
    for fc in _curves(S.animation_data.action):
        if 'signal' in fc.data_path:
            for k in fc.keyframe_points:k.interpolation='CONSTANT'

SUBS={
'09-01':[('小雨','你叫什么名字？',"What's your name?",2.2,4.0),('Wilson','……Wilson。','…Wilson.',5.2,6.6),('小雨','我们谁都没有生你的气。',"Nobody's mad at you.",8.4,10.6)],
'09-03':[('Wilson','死人是不会接到电话的，对吧？',"Dead people don't get phone calls, right?",0.8,3.8),('Wilson','棺材里有一部手机在响。',"There's a phone ringing. In the box.",5.2,7.7),('Wilson','老是放同一首歌，我觉得是中文歌。',"It keeps playing this song. I think it's Chinese.",8.4,11.5)],
'09-04':[('小雨','什么都别打开。这部手机也不要关机。',"Don't open anything. Don't turn off this phone.",0.8,4.1),('Wilson','我在麦迪逊大道上，刚过72街。',"I'm on Madison. Seventy-second Street.",5.0,7.8)],
'09-05':[('玛姬','那是……','',18.7,20.0),('维多利亚','那是他今天晚上坐的车。','',20.3,22.8)],
'09-06':[('小雨','你刚才是不是在76街停了红灯？','Did you just stop at a red light at Seventy-sixth?',0.5,3.2),('Wilson','……你怎么知道？',"…How'd you know that?",4.2,5.7),('小雨','你开车很规矩。',"You're a good driver.",6.3,7.9)],
'09-07':[('他','叫 Wilson 在外婆身边等着，棺材不要动。','',1.0,4.4),('小雨','你到哪儿了？','',6.4,7.8),('他','刚出荷兰隧道，在坚尼街上。前面……','',9.4,12.8),('小雨','喂？……喂？','',16.2,17.8),('维多利亚','我等不到3点半了。2点他还不打来，我就按。','',18.3,21.8)],
}
def subs(take,cam=None):
    """render script"""
    c=S.cycles;c.transmission_bounces=max(c.transmission_bounces,8);c.max_bounces=max(c.max_bounces,8);c.transparent_max_bounces=max(c.transparent_max_bounces,32)
    import text3d as T
    del T.CUES[:]
    for who,zh,en,a,b in SUBS[take]:
        T.CUES.append({'k':'line','who':who,'zh':zh,'en':en,'f0':1+round(a*30),'f1':1+round(b*30)})
    T.finish(cam)
