"""render script"""
import bpy,math,random,json,os
from mathutils import Vector as V,Matrix,Euler,Quaternion,noise as _n
import text3d as T
H=os.path.dirname(os.path.abspath(__file__));W=json.load(open(H+'/s22_words.json',encoding='utf-8'))
def init(n):
    S=bpy.context.scene;S.frame_start=1;S.frame_end=n;S.render.fps=30;S.frame_set(1);S.render.use_motion_blur=True;S.render.motion_blur_shutter=.5;return n
def smooth(t): t=max(0,min(1,t));return t*t*(3-2*t)
def ev(f,ks):
    if f<=ks[0][0]: return ks[0][1]
    for (a,x),(b,y) in zip(ks,ks[1:]):
        if f<=b:
            t=smooth((f-a)/(b-a));return x+(y-x)*t if not isinstance(x,(tuple,list,V)) else V(x).lerp(V(y),t)
    return ks[-1][1]
def spring(t,freq=2.2,damp=5.5): return 0 if t<=0 else 1-math.exp(-damp*t)*math.cos(2*math.pi*freq*t)
def noise(seed,t): return max(-1,min(1,1.9*_n.noise(V((t,seed*13.37,7.1)))))
def drop(t,h=1,g=9.8,e=.32):
    """render script"""
    t0=math.sqrt(2*h/g)
    if t<=0: return h
    if t<t0: return h-g*t*t/2
    v=g*t0*e;t-=t0
    for _ in range(3):
        d=2*v/g
        if t<d: return v*t-g*t*t/2
        t-=d;v*=e
    return 0
def camera(lens=28,fstop=2.8,name='CAM'):
    c=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,c);bpy.context.scene.collection.objects.link(o);bpy.context.scene.camera=o;c.lens=lens;c.clip_start=.01;c.clip_end=500;c.dof.use_dof=True;c.dof.aperture_fstop=fstop;o.rotation_mode='QUATERNION';return o
def _spl(P,F,f):
    """render script"""
    if f<=F[0]: return P[0]
    if f>=F[-1]: return P[-1]
    i=max(k for k in range(len(F)) if F[k]<=f);i=min(i,len(F)-2);h=F[i+1]-F[i];t=(f-F[i])/h
    def m(k):
        if k==0: return (P[1]-P[0])/(F[1]-F[0])*.6
        if k==len(F)-1: return (P[-1]-P[-2])/(F[-1]-F[-2])*.6
        a=(P[k]-P[k-1])/(F[k]-F[k-1]);b=(P[k+1]-P[k])/(F[k+1]-F[k]);return (a+b)/2
    return P[i]*(2*t**3-3*t*t+1)+m(i)*h*(t**3-2*t*t+t)+P[i+1]*(-2*t**3+3*t*t)+m(i+1)*h*(t**3-t*t)
def fly(cam,keys,hand=.6,roll=None,seed=1,steps=False):
    """render script"""
    n=bpy.context.scene.frame_end;F=[k[0] for k in keys];P=[V(k[1]) for k in keys];A=[V(k[2]) for k in keys];L=[];Z=[];l0=cam.data.lens
    for k in keys: l0=(k[3] if len(k)>3 and k[3] else l0);L.append(V((l0,0,0)));z=k[4] if len(k)>4 else None;d=(V(k[2])-V(k[1])).length if z is None else z if isinstance(z,(int,float)) else (V(z)-V(k[1])).length;Z.append(V((d,0,0)))
    pq=None
    for f in range(0,n+2):
        t=f/30;p=_spl(P,F,f);a=_spl(A,F,f);p=p+V((noise(seed,t*.55),noise(seed+1,t*.6),noise(seed+2,t*.7)))*.010*hand
        if steps: p.z+=.012*abs(math.sin(math.pi*t*1.75))*hand
        q=(a-p).to_track_quat('-Z','Y');q=q@Euler((.0045*hand*noise(seed+3,t*.9),.0045*hand*noise(seed+4,t*.8),.006*hand*noise(seed+5,t*.5)+math.radians(ev(f,roll) if roll else 0))).to_quaternion()
        if pq and pq.dot(q)<0: q=-q
        pq=q.copy();cam.location=p;cam.rotation_quaternion=q;cam.data.lens=_spl(L,F,f).x;cam.data.dof.focus_distance=max(.05,_spl(Z,F,f).x)
        cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f);cam.data.keyframe_insert('lens',frame=f);cam.data.dof.keyframe_insert('focus_distance',frame=f)
    bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
def line(wid,who,zh,at,w=None,**k):
    ws=W[wid];ws=ws[w[0]:w[1]] if w else ws;words=[(a,at+b*30) for a,b,c in ws];return T.speak(who,zh,start=round(words[0][1]),dur=round((ws[-1][2]-ws[0][1])*30),words=words,**k)
def bake(o,a,b,fn,step=1):
    o=bpy.data.objects[o] if isinstance(o,str) else o
    for f in range(a,b+1,step):
        for k,v in fn(f).items(): setattr(o,k,v);o.keyframe_insert(k,frame=f)
def parts(o): o=bpy.data.objects[o] if isinstance(o,str) else o;return [o,*o.children_recursive]
def hide(o,a,b):
    for q in parts(o):
        for f,v in((a-1,False),(a,True),(b,True),(b+1,False)):
            if f>=0: q.hide_render=v;q.keyframe_insert('hide_render',frame=f)
def off(*names):
    for n in names:
        for q in parts(n): q.hide_render=True
def mat(name,rgb,rough=.5,metal=0,emit=0,coat=0):
    m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*rgb,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal;p.inputs['Coat Weight'].default_value=coat;p.inputs['Emission Color'].default_value=(*rgb,1);p.inputs['Emission Strength'].default_value=emit;return m
def area(loc,to,energy,size=.5,color=(1,.86,.7),name='KEY'):
    d=bpy.data.lights.new(name,'AREA');d.energy=energy;d.size=size;d.color=color;o=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(o);o.location=loc;o.rotation_euler=(V(to)-V(loc)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;return o

START=dict(zip(('22-%02d'%i for i in range(1,10)),(0, 330, 720, 1080, 1350, 1590, 2160, 2490, 2850)))
def sub(who,zh,at,frames=None):
    """render script"""
    n=sum(1 for c in zh if ord(c)>0x3000 and c not in '，。？！、：“”');d=int(frames or max(30,n*5+18));return T.speak(who,zh,start=int(at),dur=d,loc=(0,0,-9),rot=(0,0,0),size=.05)
SHOES={
 'SLIPPERS_V':{'sleep':((1.12,-1.86,.022),8,0),'after':((1.75,.95,.022),130,0),'row':((.52,.22,.022),-20,0)},
 'SLIPPERS_M':{'sleep':((.42,-1.72,.022),-35,1),'after':((-1.15,.55,.022),75,1),'row':((.28,.45,.022),35,1)},
 'SLIPPERS_X':{'sleep':((-.42,-1.84,.022),-4,0),'after':((.95,.75,.022),-60,0),'row':((-.12,.12,.022),12,0)},
 'HIS_SHOES':{'after':((.10,.28,.022),180,0),'row':((.10,.28,.022),180,0)}}
def shoes(state):
    for n,d in SHOES.items():
        o=bpy.data.objects.get(n)
        if not o: continue
        if state not in d: off(n);continue
        p,a,_=d[state];o.location=p;o.rotation_euler=(0,0,math.radians(a))
def prop(name,loc=None,rotz=None,replace=(),path=None):
    """render script"""
    p=path or os.path.join(os.path.dirname(H),'props',name+'.blend')
    if not os.path.exists(p): print('道具还没有',name);return None
    for n in replace:
        if bpy.data.objects.get(n):
            for q in reversed(parts(n)): bpy.data.objects.remove(q)
    old=set(bpy.data.objects)
    with bpy.data.libraries.load(p,link=False) as (a,b): b.collections=[c for c in a.collections if c==name]
    c=b.collections[0];bpy.context.scene.collection.children.link(c);r=next((o for o in c.all_objects if o not in old and o.parent is None and o.name.split('.')[0]==name),None) or next(o for o in c.all_objects if o.parent is None)
    if loc is not None: r.location=loc
    if rotz is not None: r.rotation_mode='XYZ';r.rotation_euler=(0,0,math.radians(rotz))
    return r
HERO={'HERO_blackphone':'blackphone','HERO_tablet':'cupphone','HERO_cupphone':'cupphone'}
def hero(coll,loc=None,rotz=None,replace=()):
    """render script"""
    import hashlib
    p=os.path.join(os.path.dirname(H),'hero',HERO[coll]+'.blend');have=set(bpy.data.collections)
    r=prop(coll,loc,rotz,replace,p)
    if r:
        d=open(p,'rb').read();k=coll.replace('HERO_','')
        for c in bpy.data.collections:
            if c not in have and c.name.startswith(coll) and 'LOD' not in c.name: c['hero']=k;c['hero_as']=k;c['hero_sha']=hashlib.sha1(b'blob %d\0'%len(d)+d).hexdigest()
    return r
def blackphone(loc=None,rotz=None,replace=('pr_mini_phone',)):
    """render script"""
    r=hero('HERO_blackphone',loc,rotz,replace)
    if r:
        im=bpy.data.images.load(os.path.join(os.path.dirname(H),'textures','bp_idle_1313.png'),check_existing=True);n_=0
        for o in parts(r):
            for s in o.material_slots:
                for n in (s.material.node_tree.nodes if s.material and s.material.node_tree else ()):
                    if n.type=='TEX_IMAGE' and n.image and n.image.name.startswith(('BP_','blackphone_LCD')): im.colorspace_settings.name=n.image.colorspace_settings.name;n.image=im;n_+=1
        if not n_: print('黑手机屏幕没换上')
    return r
def tablet(loc=None,rotz=None,image=None,tilt=None,replace=()):
    """render script"""
    r=hero('HERO_tablet',loc,rotz,replace)
    if r:
        if tilt is not None: r['tilt']=tilt
        o=bpy.data.objects['tablet_screen']
        if image: o.data.materials[0].node_tree.nodes['SCREEN'].image=bpy.data.images.load(image,check_existing=True)
        r.update_tag()
    return r
def kit(*names,loc=None):
    """render script"""
    p=os.path.join(os.path.dirname(H),'props','kit25_table.blend');names=names or ('table','bucket')
    with bpy.data.libraries.load(p,link=False) as (a,b): b.collections=['KIT_'+n for n in names]
    R={}
    for n,c in zip(names,b.collections):
        bpy.context.scene.collection.children.link(c);R[n]=next(o for o in c.all_objects if o.name.startswith('KIT_'+n+'_root'))
    if 'table' in R and not loc and bpy.data.objects.get('贵妃榻'): off('贵妃榻')
    bpy.context.view_layer.update()
    if loc:
        d=V(loc)-V((-2.62,-1.46,0))
        for r in R.values(): r.location=r.location+d
    return R

WHO={'V':0,'M':1,'X':2}
def sofa_fix(sink=.35,strokes=1.):
    """render script"""
    import numpy as np
    from mathutils.kdtree import KDTree
    from mathutils.bvhtree import BVHTree
    D=bpy.data;R=random.Random(22);up=bpy.context.view_layer.update;up()
    ss=lambda x:(lambda t:t*t*(3-2*t))(np.clip(x,0,1));A=lambda *p:np.array(p,float)
    nz=lambda Q,sc,sd:np.array([_n.noise(V((q[0]*sc+sd,q[1]*sc,q[2]*sc+sd*.7))) for q in Q])
    def co(me): a=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',a);return a.reshape(-1,3).astype(float)
    def nor(me): a=np.empty(len(me.vertices)*3,np.float32);me.vertex_normals.foreach_get('vector',a);return a.reshape(-1,3).astype(float)
    def xf(m,P): m=np.array(m);return P@m[:3,:3].T+m[:3,3]
    def put(me,P): me.vertices.foreach_set('co',P.astype(np.float32).ravel());me.update()
    def attr(me,n,v): t='FLOAT_VECTOR' if v.ndim==2 else 'FLOAT';a=me.attributes.get(n) or me.attributes.new(n,t,'POINT');a.data.foreach_set('vector' if v.ndim==2 else 'value',v.astype(np.float32).ravel())
    def mesh_of(o): dg=bpy.context.evaluated_depsgraph_get();return D.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg)

    def seat(i,P):
        cx=(1.17,.35,-.47)[i];u=(P[:,0]-cx)/.41;v=(P[:,1]+2.515)/.37;top=ss((P[:,2]-.37)/.15);r=np.hypot(u-(.10,-.16,.05)[i],v-.10);d=np.zeros_like(P)
        d[:,2]-=top*((.016,.024,.012)[i]*np.exp(-r**2*1.5)+.009*(.5+.5*nz(P,4.5,3+i*9))+.012*(u*v)**2)+ss((P[:,2]-.24)/.18)*ss((v-.35)/.6)*(.010,.016,.007)[i]*np.exp(-((u-(.15,-.25,.0)[i])/.55)**2);d[:,1]-=top*ss((v-.5)/.5)*.004;return d
    def dent(i,P):
        cx=(1.17,.35,-.47)[i]+(.03,-.04,.02)[i];x,y=P[:,0]-cx,P[:,1]+2.47;top=ss((P[:,2]-.34)/.17);r=np.hypot(x/.245,y/.215);g=np.exp(-r**2.6);d=np.zeros_like(P);k=(1.,1.12,.86)[i]
        th=sum(np.exp(-((x-s*.092-s*.12*np.clip(y,0,1))/.062)**2) for s in(-1,1))*ss((y+.02)/.16)*(1-.45*ss((y-.20)/.13));an=np.arctan2(y,x);f=np.array([_n.noise(V((math.cos(a)*2.9,math.sin(a)*2.9,i*7+q*.12))) for a,q in zip(an,r)])
        fold=np.clip(1-np.abs(f)*5.5,0,1)**1.5*np.exp(-((r-1.22)/.34)**2);d[:,2]-=top*k*(.066*g+.026*th*(1-.5*g)+.0065*fold-.002*np.exp(-((r-1.6)/.25)**2));d[:,:2]+=np.stack([-x,-y],1)*(top*g*.05)[:,None];return d
    def pan(P):
        d=np.zeros_like(P);d[:,2]=-.14*ss((P[:,2]-.36)/.06)*ss((1.66-np.abs(P[:,0]-.35)-.36)/.06)*ss((P[:,1]+2.90)/.05)*ss((-2.24-P[:,1])/.05);return d
    def back(i,P,F,c0):
        cx=(1.161,.353,-.473)[i];s=(P-c0)@F;u=(P[:,0]-cx)/.42;h=P[:,2];d=-F[None]*(ss(s/.10)*((.034,.022,.040)[i]*np.exp(-((u-(.12,-.2,.05)[i])/.52)**2-((h-(.67,.70,.65)[i])/.125)**2)+.008*(.5+.5*nz(P,5,40+i))))[:,None]
        d[:,2]-=ss((h-.70)/.22)*((.022,.012,.030)[i]*np.exp(-((u-(-.1,.3,.15)[i])/.5)**2)+.012*u**4);return d
    def stroke(P,Nw,L,base):
        T=np.tile(base,(len(P),1)).astype(float)
        for c,dr,l,w,s in L:
            q=P-c;a=np.clip(q@dr,-l,l);e=np.linalg.norm(q-a[:,None]*dr,axis=1)+nz(P,42,s*50)*.007;k=ss((w-e)/.013)[:,None];T=T*(1-k)+dr*s*strokes*k
        return T-Nw*(T*Nw).sum(1)[:,None]
    out={}
    for n in('坐垫0','坐垫1','坐垫2','靠垫0','靠垫1','靠垫2','沙发扶手','沙发扶手.001','沙发底座','沙发靠背'):
        o=D.objects.get(n)
        if not o or o.data.attributes.get('seamk'): continue
        i=int(n[2]) if n[2:3].isdigit() else 0;kind=n[:2];soft=kind in('坐垫','靠垫');M=o.matrix_world.copy();iM=M.inverted();pipe=next((c for c in o.children if '滚边' in c.name),None)
        if soft: me=mesh_of(o);o.data=me
        elif o.data.users>1: o.data=o.data.copy()
        me=o.data;P=xf(M,co(me));Nw=nor(me)@np.array(iM)[:3,:3];Nw/=np.linalg.norm(Nw,axis=1)[:,None]+1e-9;c0=np.array(M.translation);F=np.array((M.to_3x3()@V((0,0,1))).normalized());F=F if F[1]>0 or kind!='靠垫' else -F
        S_=[]
        if pipe:
            for sp in pipe.data.splines:
                q=[np.array(pipe.matrix_world@V(p.co[:3])) for p in(sp.points if len(sp.points) else sp.bezier_points)];q+=q[:1] if sp.use_cyclic_u else []
                S_+=[a+(b-a)*t for a,b in zip(q,q[1:]) for t in np.linspace(0,1,8,endpoint=False)]
        if S_:
            kd=KDTree(len(S_));[kd.insert(p,j) for j,p in enumerate(S_)];kd.balance();H=[kd.find(p) for p in P];sd=np.array([h[2] for h in H]);sp_=np.array([h[0] for h in H])
        else: sd=np.full(len(P),9.);sp_=P
        fn=(lambda Q:seat(i,Q)) if kind=='坐垫' else (lambda Q:back(i,Q,F,c0)) if kind=='靠垫' else pan if n=='沙发底座' else (lambda Q:np.zeros_like(Q))
        P1=P+fn(P)
        if soft:
            ex=P[:,0]-c0[0];w2=np.cross(A(1,0,0),F) if kind=='靠垫' else A(0,1,0);ey=(P-c0)@w2;hx,hy=np.abs(ex).max(),np.abs(ey).max();fo=np.zeros(len(P))
            for a in(-1,1):
                for b in(-1,1):
                    dx,dy=ex-a*hx*.93,ey-b*hy*.92;d=np.hypot(dx,dy);an=np.arctan2(dy,dx);f=np.array([_n.noise(V((q*4.2,a*3+i*5,b*7+kind.count('靠')*11+e*1.5))) for q,e in zip(an,d)]);fo+=np.clip(1-np.abs(f)*4.5,0,1)**1.4*np.exp(-((d-.075)/.060)**2)*R.uniform(.6,1.15)
            pk=nz(sp_,46,i*4+1);P1-=Nw*((.0058*fo+.0030*np.clip(.5+pk*1.5,0,1)*np.exp(-((sd-.016)/.014)**2))*ss((sd-.003)/.010))[:,None]
        put(me,xf(iM,P1));me.shade_smooth()

        L=[];uv=lambda a:A(math.cos(a),math.sin(a),0)
        if kind=='坐垫':
            for k in range(9): a=R.uniform(0,6.283);r=R.uniform(.05,.23);L.append((A(c0[0]+.02+r*math.cos(a)*1.15,-2.45+r*math.sin(a),.54),uv(R.choice((1.57,-1.57,0,3.14))+R.uniform(-.5,.5)),R.uniform(.018,.050),R.uniform(.020,.040),R.uniform(.22,.44)))
            for k in range(3): L.append((A(c0[0]+R.uniform(-.28,.28),-2.19,.50),uv(R.uniform(-.4,.4)+R.choice((0,3.14))),R.uniform(.03,.07),R.uniform(.018,.030),R.uniform(.25,.4)))
        elif kind=='靠垫':
            for k in range(5): a=R.uniform(-1,1);L.append((A(c0[0]+R.uniform(-.25,.25),0,0)+A(0,c0[1],R.uniform(.60,.82))+F*.13,A(math.cos(a),0,math.sin(a))*R.choice((1,-1)),R.uniform(.02,.055),R.uniform(.020,.038),R.uniform(.2,.4)))
        elif '扶手' in n:
            for k in range(4): L.append((A(c0[0]+R.uniform(-.06,.06),R.uniform(-2.7,-2.25),P[:,2].max()-.01),uv(R.uniform(1,2)*R.choice((1,-1))),R.uniform(.02,.06),R.uniform(.02,.035),R.uniform(.2,.4)))
        attr(me,'nap',stroke(P1,Nw,L,A(0,.07,-.03)));attr(me,'seamk',np.exp(-sd/.020));attr(me,'seamp',sp_)
        fr=ss((P[:,1]-(np.quantile(P[:,1],.70) if kind!='靠垫' else -9))/.12) if kind!='靠垫' else ss((P[:,2]-.80)/.08)*.7
        attr(me,'worn',np.clip(np.exp(-((sd-.004)/.022)**2)*fr*np.clip(.55+nz(P,9,60+i)*1.5+nz(P,45,8)*.6,0,1)*1.15,0,1) if S_ else np.zeros(len(P)))
        obs=[o]
        if soft and pipe:
            pm=mesh_of(pipe);Q=xf(pipe.matrix_world,co(pm));Q+=fn(Q);Q[:,2]+=nz(Q,30,5)*.0010;nm=pipe.name;cs=list(pipe.users_collection);mat_=pipe.active_material;D.objects.remove(pipe);np_=D.objects.new(nm,pm);[c.objects.link(np_) for c in cs]
            np_.parent=o;pm.materials.clear();pm.materials.append(mat_);put(pm,xf(iM,Q));pm.shade_smooth();attr(pm,'worn',np.clip(nz(Q,14,i)*1.6+.12,0,.8)*(ss((Q[:,1]+2.42)/.15) if kind=='坐垫' else ss((Q[:,2]-.72)/.1)));attr(pm,'nap',np.zeros((len(Q),3)))
            bv=BVHTree.FromPolygons([V(p) for p in P1],[p.vertices[:] for p in me.polygons]);S1=np.array(S_)+fn(np.array(S_));ctr=c0+F*.06;vs=[];fs=[];acc=0
            for a,b in zip(S1,np.roll(S1,-1,0)):
                acc+=np.linalg.norm(b-a)
                if acc<.0052: continue
                acc=0;t=(b-a)/(np.linalg.norm(b-a)+1e-9);inw=ctr-a;inw-=t*(inw@t);inw/=np.linalg.norm(inw);h=bv.find_nearest(V(a+inw*.0085+F*.004))
                if not h[0]: continue
                p,nn=np.array(h[0]),np.array(h[1]);nn=nn if nn@(p-c0)>0 else -nn;w=np.cross(nn,t);j0=len(vs)
                for e,rr,hh in((-.0019,.00012,-.0004),(-.0011,.00034,.0001),(.0011,.00034,.0001),(.0019,.00012,-.0004)): vs+=[p+t*e+w*rr*math.cos(q*1.0472)+nn*(hh+rr*math.sin(q*1.0472)) for q in range(6)]
                fs+=[(j0+r*6+q,j0+r*6+(q+1)%6,j0+r*6+6+(q+1)%6,j0+r*6+6+q) for r in range(3) for q in range(6)]
            sm=D.meshes.new(n+'缝线');sm.from_pydata([tuple(p) for p in xf(iM,np.array(vs))],[],fs);sm.materials.append(D.materials.get('S22_沙发线') or mat('S22_沙发线',(.085,.090,.098),.6));sm.shade_smooth();so=D.objects.new(n+'缝线',sm);[c.objects.link(so) for c in cs];so.parent=o;obs+=[np_,so]
        if kind=='坐垫':
            who='VMX'[i];v=sink.get(who,0) if isinstance(sink,dict) else sink
            for q in obs:
                m=q.data;q.shape_key_add(name='平');k=q.shape_key_add(name='sink_'+who);W=xf(M,co(m));k.data.foreach_set('co',xf(iM,W+dent(i,W)).astype(np.float32).ravel());k.value=v
            out[who]=obs
        if soft: s=o.modifiers;s.clear();s=s.new('细','SUBSURF');s.levels=s.render_levels=1

    def velvet(m,c):
        nt=m.node_tree;N=nt.nodes;L=nt.links;img={k:next((x.image for x in N if x.type=='TEX_IMAGE' and x.image and k in x.image.name),None) for k in('diff','disp')};N.clear()
        def nn(t,ins=(),**k):
            q=N.new(t)
            for a,b in k.items(): setattr(q,a,b)
            for a,b in dict(ins).items():
                if hasattr(b,'links'): L.new(b,q.inputs[a])
                else: q.inputs[a].default_value=b
            return q
        f=lambda op,a,b=0.,c=0.:nn('ShaderNodeMath',{0:a,1:b,2:c},operation=op).outputs[0]
        rp=lambda x,a,b,c=0.,d=1.:nn('ShaderNodeMapRange',{0:x,1:a,2:b,3:c,4:d},interpolation_type='SMOOTHSTEP').outputs[0]
        at=lambda n,i:nn('ShaderNodeAttribute',attribute_name=n).outputs[i]
        mx=lambda t,a,b:nn('ShaderNodeMix',{0:t,6:a,7:b},data_type='RGBA').outputs[2]
        nN=lambda v,sc,det=3,ro=.55:nn('ShaderNodeTexNoise',{'Vector':v,'Scale':sc,'Detail':det,'Roughness':ro}).outputs[0]
        nn('NodeFrame').name='LOOK'
        x=nn('ShaderNodeTexCoord').outputs['Object'];worn=f('MULTIPLY',at('worn',2),1.);sk=at('seamk',2);box={}
        for k,im in img.items():
            if im: q=nn('ShaderNodeTexImage',{0:nn('ShaderNodeVectorMath',{0:x,1:(1/.30,)*3},operation='MULTIPLY').outputs[0]},projection='BOX',projection_blend=.25);q.image=im;box[k]=nn('ShaderNodeRGBToBW',{0:q.outputs[0]}).outputs[0]
        pile=nN(x,620,3,.6);clump=nN(x,120,3,.6);v=f('MULTIPLY',rp(pile,.25,.75,.72,1.28),rp(clump,.3,.7,.90,1.10));v=f('MULTIPLY',v,rp(nN(x,1.6,2),.3,.7,.95,1.05));v=f('MULTIPLY',v,f('SUBTRACT',1.,f('MULTIPLY',sk,.40)))
        cc=nn('ShaderNodeVectorMath',{0:c},operation='SCALE');L.new(v,cc.inputs['Scale'])
        sx=nn('ShaderNodeSeparateXYZ',{0:x});wv=f('MULTIPLY',f('ADD',f('SINE',f('MULTIPLY',f('ADD',sx.outputs[0],f('MULTIPLY',sx.outputs[2],.7)),5200.)),1.),f('ADD',f('SINE',f('MULTIPLY',f('ADD',sx.outputs[1],f('MULTIPLY',sx.outputs[2],.7)),5200.)),1.))
        g=sum(c)/3;gr=nn('ShaderNodeVectorMath',{0:tuple(q*1.2+g*.9 for q in c)},operation='SCALE');L.new(f('ADD',.62,f('MULTIPLY',wv,.20)),gr.inputs['Scale']);wk=f('MULTIPLY',worn,rp(pile,.30,.62,1.,.35));col=mx(wk,cc.outputs[0],gr.outputs[0])
        b=None
        def bump(h,dist,st=1.):
            nonlocal b
            b=nn('ShaderNodeBump',{'Height':h,'Distance':dist,'Strength':st,**({'Normal':b} if b else {})}).outputs[0]
        bump(f('MULTIPLY',f('MULTIPLY',nN(at('seamp',1),58,2,.5),sk),1.),.0050,.9);bump(nN(x,17,3,.5),.0035,.35)
        if 'disp' in box: bump(box['disp'],.0010,.5)
        bump(clump,.0008,.6);bump(pile,.00045,.7)
        nap=nn('ShaderNodeVectorMath',{0:at('nap',1)},operation='SCALE');L.new(f('SUBTRACT',1.,worn),nap.inputs['Scale']);no=nn('ShaderNodeVectorMath',{0:nn('ShaderNodeVectorMath',{0:b,1:nap.outputs[0]},operation='ADD').outputs[0]},operation='NORMALIZE').outputs[0]
        p=nn('ShaderNodeBsdfPrincipled',{'Base Color':col,'Roughness':.92,'Specular IOR Level':.10,'Sheen Roughness':.24,'Sheen Tint':(.74,.81,.90,1),'Normal':no});L.new(f('MULTIPLY',f('SUBTRACT',.42,f('MULTIPLY',worn,.30)),rp(pile,.3,.7,.6,1.3)),p.inputs['Sheen Weight']);L.new(p.outputs[0],nn('ShaderNodeOutputMaterial').inputs[0])
    for n,c in(('rm_浅灰丝绒',(.050,.058,.070)),('rm_米色绒',(.125,.120,.108)),('rm_灰蓝绒',(.030,.047,.064))):
        m=D.materials.get(n)
        if m and not(m.node_tree.nodes.get('LOOK') and m.node_tree.nodes['LOOK'].type=='FRAME'): velvet(m,c)
    up();return out
def _sofa_keys(who): i=WHO[who];return [o.data.shape_keys.key_blocks['sink_'+who] for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('坐垫%d'%i) and o.data.shape_keys and 'sink_'+who in o.data.shape_keys.key_blocks]
def sofa_sink(who,fn,a,b,step=1):
    """render script"""
    for k in _sofa_keys(who):
        for f in range(a,b+1,step): k.value=max(0,min(1.05,fn(f)));k.keyframe_insert('value',frame=f)
def sofa_rise(who,at,a,b,keep=.30):
    """render script"""
    def fn(f):
        t=(f-at)/30
        return 1. if t<0 else keep+(1-keep)*(.62*math.exp(-t*7)+.38*math.exp(-t*1.5))-(.05*math.sin(t*9) if t*9<math.pi else 0)
    sofa_sink(who,fn,a,b)
