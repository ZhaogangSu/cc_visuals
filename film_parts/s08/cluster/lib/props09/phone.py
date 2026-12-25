"""render script"""
import bpy,os,sys,json,math
from mathutils import Matrix,Vector,noise as _n
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))));TEX=R+'/lib/props09/tex/'
if R+'/hero/_src' not in sys.path:sys.path.append(R+'/hero/_src')
import cupphone_phone as B
E,vec,sep=B.E,B.vec,B.sep
UI=json.load(open(TEX+'phone_ui.json'));D=bpy.data
CASE_Z=.0021
def _load(path,name):
    with D.libraries.load(path,link=False) as (a,b):b.collections=[name]
    c=b.collections[0];L=list(c.objects);d=D.collections.get('手机09') or D.collections.new('手机09')
    if d.name not in bpy.context.scene.collection.children:bpy.context.scene.collection.children.link(d)
    for o in L:d.objects.link(o)
    D.collections.remove(c);return L
def _hero():
    for p in(R+'/hero/cupphone.blend',R+'/hero/_src/cupphone_phone.blend'):
        if os.path.exists(p):
            with D.libraries.load(p) as (a,b):ok='HERO_cupphone' in a.collections
            if ok:return _load(p,'HERO_cupphone')
    raise FileNotFoundError('先跑 cluster/hero/_src/cupphone_phone.py')
def _ui(m,v,t0):
    """render script"""
    t=m.node_tree;u=UI[v];s=t.nodes['SCREEN'];s.image=D.images.load(TEX+f'phone_{v}_ui.png',check_existing=True);W,H=UI['W'],UI['H']
    links=[l.to_socket for l in s.outputs[0].links];uv=E(t,s.inputs[0].links[0].from_socket);x,y,_=sep(t,uv);X=x*W;Y=(1-y)*H
    def val(n,k):
        q=t.nodes.new('ShaderNodeValue');q.name=q.label=n;q.outputs[0].default_value=k;return E(t,q.outputs[0])
    mm,ss=t0.split(':');dg=[int(mm)//10,int(mm)%10,10,int(ss)//10,int(ss)%10];U=None;ins=None
    for i,((a,w),c) in enumerate(zip(u['tx'],UI['CW'])):
        q=(X-a)/w;k=(q>0)*(q<1);d=10. if i==2 else val(f'T{i}',dg[i]);e=k*(q*c+(.5-c/2)+d)/11.;U=e if U is None else U+e;ins=k if ins is None else ins+k
    V=(Y-(u['timer_y']-UI['DH']*u['ts']/2))/(UI['DH']*u['ts']);dig=sep(t,B.img(t,TEX+'phone_digits.png',vec(t,U,1-V),'DIGITS','Non-Color'),'RGB')[0]*ins*(V>0)*(V<1)
    bx,by,bw,bh=u['bars'];n=u['n'];p=bw/n;r=p*.24;tm,lv=val('TIME',0.),val('LEVEL',.0);q=(X-bx)/p;i=q.floor();fx=(q-i-.5)*p
    nz=B.noise(t,vec(t,i*1.731+.37,tm,3.1),1.,1,.5).ss(.30,.70);env=1-((i-(n-1)/2)/(n*.60)).abs()._m('POWER',1.7)
    hh=((lv*env*(nz*.95+.05)).min(1.)*bh).max(p*.48)*.5;dy=((Y-(by+bh/2)).abs()-(hh-r)).max(0);dd=(fx*fx+dy*dy)._m('SQRT')-r;bar=(1-dd.ss(-1.3,1.3))*(q>0)*(q<n)
    c=B.mixc(t,dig,E(t,s.outputs[0]),tuple(u['col']));c=B.mixc(t,bar*(.55+(lv*1.5).min(1.)*.45),c,tuple(u['bar']))
    for k in links:t.links.new(c.o,k)
def build(variant='xiaoyu',loc=(0,0,0),rot=(0,0,0),power=None,like=None,parent=None,t0=None,live=True,fit=(-.0015,.009,.012)):
    """render script"""
    L=_hero();h=next(o for o in L if o.type=='EMPTY');P=D.objects.new(f'手机_{variant}',None);P.empty_display_size=.03;h.users_collection[0].objects.link(P);h.parent=P;g=lambda n:next(o for o in L if o.name.split('.')[0]==n);sc,fc=g('cupphone_screen'),g('cupphone_frontcam')
    if variant=='xiaoyu':
        h.location.z=CASE_Z;K=_load(R+'/lib/props09/phone_case.blend','CASE_xiaoyu');k=next(o for o in K if o.type=='EMPTY');k.parent=h;dz=.00030;sc.location.z+=dz;fc.location.z+=dz;im=D.images.load(TEX+'phone_xiaoyu_grime.png',check_existing=True);im.colorspace_settings.name='Non-Color'
        for m in {m for o in L if o.type=='MESH' for m in o.data.materials}:
            if m.node_tree.nodes.get('GRIME') and 'back' not in m.name:m.node_tree.nodes['GRIME'].image=im
            if 'titanium' in m.name:
                b=m.node_tree.nodes['BSDF'].inputs['Base Color'];B.put(m.node_tree,B.mixc(m.node_tree,1.,E(m.node_tree,b.links[0].from_socket),(1.7,1.62,1.52),'MULTIPLY'),b)
    P['variant']=variant;P['screen']=sc;P['t0']=t0 or {'xiaoyu':'00:41','his':'06:14'}[variant];sc['screen_power']=float(power if power is not None else {'xiaoyu':.40,'his':.40}[variant])
    if live:_ui(sc.data.materials[0],variant,P['t0'])
    P.rotation_mode='XYZ'
    if like is not None:
        bpy.context.view_layer.update();P.matrix_world=Matrix.Translation(fit)@like.matrix_world@Matrix.Translation((0,.0735,-B.T))
        for o in like.children_recursive:
            for f in('hide_render','hide_viewport'):
                o.animation_data_clear() if f=='hide_render' else None;setattr(o,f,True)
    else:P.location=loc;P.rotation_euler=[math.radians(a) for a in rot]
    if parent:P.parent=parent
    return P
def lean(P,foot,tilt,turn=0.):
    """render script"""
    hy=.0735+(.00165-.0010 if P['variant']=='xiaoyu' else 0);P.matrix_world=Matrix.Translation(foot)@Matrix.Rotation(math.radians(turn),4,'Z')@Matrix.Rotation(math.radians(tilt),4,'X')@Matrix.Translation((0,hy,0));bpy.context.view_layer.update();lo=min((o.matrix_world@v.co).z for o in P.children_recursive if o.type=='MESH' for v in o.data.vertices);P.location.z+=foot[2]-lo;return P
def rest(P,loc,turn=0.):
    """render script"""
    if P['variant']=='xiaoyu':P.location=loc;P.rotation_euler=(0,0,math.radians(turn));return P
    h=next(o for o in P.children if 'rest_rx' in o);return lean(P,Vector(loc)-Matrix.Rotation(math.radians(turn),3,'Z')@Vector((0,.0735,0)),h['rest_rx'],turn)
def talker(talk,seed=0):
    """render script"""
    def sm(a,b,x):x=max(0.,min(1.,(x-a)/(b-a)));return x*x*(3-2*x)
    def f(t):
        v=0.
        for a,b,k in talk:
            if a-.05<t<b+.4:
                s=.5+.5*math.sin(2*math.pi*(4.6*(t-a)+.55*_n.noise((t*1.9,a,seed+.5))))if b-a>.35 else 1.;v=max(v,k*sm(a-.04,a+.05,t)*(1-sm(b-.03,b+.26,t))*(.30+.70*s)*(.78+.44*_n.noise((t*3.1,seed+a,7.7))))
        return max(0.,min(1.2,v))
    return f
def animate(root,frames,talk=(),t0=None,level=None,fps=None,first=1):
    """render script"""
    a,b=(0,frames+1) if isinstance(frames,int) else frames;fps=fps or bpy.context.scene.render.fps/bpy.context.scene.render.fps_base;N=root['screen'].data.materials[0].node_tree.nodes;m,s=map(int,(t0 or root['t0']).split(':'));z=m*60+s;lv=level or talker(talk)
    for f in range(int(a),int(b)+1):
        t=(f-first)/fps;q=max(0,z+math.floor(t+1e-6));K={'T0':q//600%10,'T1':q//60%10,'T3':q%60//10,'T4':q%10,'TIME':t*7.,'LEVEL':min(1.,max(0.,lv(t)))}
        for k,v in K.items():o=N[k].outputs[0];o.default_value=v;o.keyframe_insert('default_value',frame=f)
    return lv
def power(root,v,frame=None):
    s=root['screen'];s['screen_power']=float(v)
    if frame is not None:s.keyframe_insert('["screen_power"]',frame=frame)
