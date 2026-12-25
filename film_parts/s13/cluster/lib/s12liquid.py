"""render script"""
import bpy,math,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import s12kit as K
FPS=30.;G=9.81;SR=6.7e-5;LC=math.sqrt(SR/G);D=bpy.data
def _ss(x,a,b):
    t=np.clip((np.asarray(x,float)-a)/(b-a),0,1);return t*t*(3-2*t)
def _wob(x,seed,n=512):
    """render script"""
    v=np.random.default_rng(seed).normal(0,1,n);x=np.asarray(x,float);i=np.floor(x).astype(int);t=x-i;t=t*t*t*(t*(6*t-15)+10);return 1.35*(v[i%n]*(1-t)+v[(i+1)%n]*t)
def _obj(x):return D.objects[x] if isinstance(x,str) else x
def _pose(p,f=None):
    """render script"""
    S=bpy.context.scene;q=p;an=False
    while q:an|=bool(q.animation_data);q=q.parent
    if f is None or not an:bpy.context.view_layer.update();return p.matrix_world.copy()
    c=S.frame_current;S.frame_set(int(f));M=p.matrix_world.copy();S.frame_set(c);return M
def _parent(o,p,f=None):
    """render script"""
    if p is None:return
    M=_pose(p,f);o.parent=p;o.matrix_parent_inverse=M.inverted()

def tea_mat(strength=1.):
    """render script"""
    n=f'茶水_吸收_{strength:g}';m=D.materials.get(n)
    if m:return m
    m=D.materials.new(n);m.use_nodes=True;m['done']=1;t=m.node_tree;t.nodes.clear();N=t.nodes.new;L=t.links.new;out=N('ShaderNodeOutputMaterial')
    g=N('ShaderNodeBsdfGlass');g.inputs['Color'].default_value=(1,1,1,1);g.inputs['IOR'].default_value=1.34;g.inputs['Roughness'].default_value=0
    tr=N('ShaderNodeBsdfTransparent');tr.inputs[0].default_value=(.96,.96,.96,1);lp=N('ShaderNodeLightPath');mx=N('ShaderNodeMath');mx.operation='MAXIMUM';L(lp.outputs['Is Shadow Ray'],mx.inputs[0]);L(lp.outputs['Is Diffuse Ray'],mx.inputs[1])
    s=N('ShaderNodeMixShader');L(mx.outputs[0],s.inputs[0]);L(g.outputs[0],s.inputs[1]);L(tr.outputs[0],s.inputs[2]);L(s.outputs[0],out.inputs['Surface'])
    sig=[-math.log(c)/.01*strength for c in(.86,.56,.20)];d=max(sig)*1.02;v=N('ShaderNodeVolumeAbsorption');v.inputs['Color'].default_value=(*[1-q/d for q in sig],1);v.inputs['Density'].default_value=d;L(v.outputs[0],out.inputs['Volume']);return m
def bubble_mat():
    m=D.materials.get('茶水_气泡')
    if m:return m
    m=D.materials.new('茶水_气泡');m.use_nodes=True;m['done']=1;t=m.node_tree;t.nodes.clear();N=t.nodes.new;L=t.links.new
    f=N('ShaderNodeFresnel');f.inputs[0].default_value=1.33;k=N('ShaderNodeMath');k.operation='MULTIPLY';k.use_clamp=True;k.inputs[1].default_value=1.8;L(f.outputs[0],k.inputs[0])
    a=N('ShaderNodeBsdfTransparent');a.inputs[0].default_value=(.97,.93,.86,1);b=N('ShaderNodeBsdfGlossy');b.inputs['Roughness'].default_value=.0;s=N('ShaderNodeMixShader');L(k.outputs[0],s.inputs[0]);L(a.outputs[0],s.inputs[1]);L(b.outputs[0],s.inputs[2]);L(s.outputs[0],N('ShaderNodeOutputMaterial').inputs[0]);return m

def backlight(at,cam,power=.10,color=(1,.62,.30),size=(.05,.14),back=.42,side=.05,up=.02):
    """render script"""
    at,cam=Vector(at),Vector(cam);d=(at-cam);d.z*=.3;d.normalize();s=d.cross(Vector((0,0,1))).normalized();l=D.lights.new('茶水背光','AREA');l.shape='RECTANGLE';l.size,l.size_y=size;l.energy=power;l.color=color;l.spread=math.radians(70)
    o=D.objects.new('茶水背光',l);bpy.context.scene.collection.objects.link(o);o.location=at+d*back+s*side+Vector((0,0,up));o.rotation_euler=(at-o.location).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;o.visible_glossy=False;return o

def _grid(nr,na,base=0):
    """render script"""
    i=np.arange(nr-1)[:,None]*na+base;j=np.arange(na)[None];k=(j+1)%na;return np.stack([i+j,i+na+j,i+na+k,i+k],-1).reshape(-1,4).tolist()
def _mk(name,v,f,m):
    o=K.mesh(name,np.asarray(v,float).tolist(),f,m,smooth=True);return o
def _fc(idb,path,index=0):
    for c in K.curves(idb):
        if c.data_path==path and c.array_index==index:return c
def _curve(idb,block,prop,F,V,kind='LINEAR'):
    """render script"""
    setattr(block,prop,float(V[0]));block.keyframe_insert(prop,frame=float(F[0]));path=block.path_from_id(prop) if block!=idb else prop;c=_fc(idb,path);p=c.keyframe_points
    if len(p)>1:p.clear();p.add(1)
    n=len(F)
    if n>1:p.add(n-1)
    co=np.empty(2*n,'f4');co[0::2]=F;co[1::2]=V;p.foreach_set('co',co);ks=[kind]*n if isinstance(kind,str) else kind
    for q,k in zip(p,ks):q.interpolation=k
    c.update()
def _baked(name,F,V,faces,m,parent=None,hide_after=True,pf=None):
    """render script"""
    o=_mk(name,V[0],faces,m);me=o.data
    for i in range(len(F)):
        k=o.shape_key_add(name=f'f{F[i]}',from_mix=False);k.data.foreach_set('co',np.asarray(V[i],'f4').ravel());k.interpolation='KEY_LINEAR'
    s=me.shape_keys;s.use_relative=False;_curve(s,s,'eval_time',[float(f) for f in F],[k.frame for k in s.key_blocks])
    v=[(F[0]-1,False),(F[0],True)]+([(F[-1]+1,False)] if hide_after else []);K.vis(o,v);_parent(o,parent,pf);return o
_BALL={}
def _ball(m,dome=False):
    k=(m.name,dome)
    try:
        if _BALL[k].users>=0:return _BALL[k]
    except (KeyError,ReferenceError):pass
    nr,na=11,20;top=math.pi if not dome else math.pi*.56;v=[(math.sin(top*i/nr)*math.cos(2*math.pi*j/na),math.sin(top*i/nr)*math.sin(2*math.pi*j/na),math.cos(top*i/nr)) for i in range(1,nr+(1 if dome else 0)) for j in range(na)];n=len(v)//na
    v.append((0,0,1));f=_grid(n,na)+[(len(v)-1,j,(j+1)%na) for j in range(na)]
    if not dome:v.append((0,0,-1));f+=[(len(v)-1,(n-1)*na+(j+1)%na,(n-1)*na+j) for j in range(na)]
    me=D.meshes.new('水珠' if not dome else '泡');me.from_pydata(v,[],f);me.update();me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.materials.append(m);_BALL[k]=me;return me
def _bead(name,m,F,P,S,parent=None,dome=False,last=True,pf=None):
    """render script"""
    o=D.objects.new(name,_ball(m,dome));bpy.context.scene.collection.objects.link(o)
    for f,p,s in zip(F,P,S):
        o.location=p;o.scale=(s,)*3 if np.isscalar(s) else s;o.keyframe_insert('location',frame=float(f));o.keyframe_insert('scale',frame=float(f))
    K.interp(o);a=math.ceil(F[0]-1e-6);v=[(a-1,False),(a,True)]
    if last:v.append((max(a+1,math.floor(F[-1]+1e-6)+1),False))
    for f,q in v:
        o.hide_render=o.hide_viewport=not q;o.keyframe_insert('hide_render',frame=f);o.keyframe_insert('hide_viewport',frame=f)
    _parent(o,parent,pf);return o

def strip_tea(o):
    """render script"""
    for c in o.children_recursive:
        if c.name.startswith(('茶汤_','沿边的泡_')) or c.name.endswith(('_茶汤','_沿边的泡')):
            for k in('hide_render','hide_viewport'):c.driver_remove(k);setattr(c,k,True)
    ids=[i for i,m in enumerate(o.data.materials) if m and '茶汤' in m.name]
    if not ids or not any(p.material_index in ids for p in o.data.polygons):return
    import bmesh
    if o.data.users>1:o.data=o.data.copy()
    b=bmesh.new();b.from_mesh(o.data);bmesh.ops.delete(b,geom=[f for f in b.faces if f.material_index in ids],context='FACES');b.to_mesh(o.data);b.free();o.data.update()
class _Wall:
    """render script"""
    def __init__(s,cup,at,r,depth,na,f=1):
        s.th=np.arange(na)*2*math.pi/na
        if cup is None:
            s.zb=at.z-depth;s.zt=at.z+.0075;s.z=np.linspace(s.zb+1e-4,s.zt,48);q=np.clip((s.z-s.zb)/depth,0,2);s.R=np.repeat((r*np.where(q<1,.42+.58*q**.62,1+.30*(q-1)))[None],na,0);return
        strip_tea(cup);M=_pose(cup,f);dg=bpy.context.evaluated_depsgraph_get();b=BVHTree.FromObject(cup,dg);I=M.inverted();I3=I.to_3x3()
        def cast(p,d):
            h=b.ray_cast(I@Vector(p),(I3@Vector(d)).normalized());return None if h[0] is None else M@h[0]
        bb=[M@Vector(c) for c in cup.bound_box];s.zt=max(q.z for q in bb);h=cast((at.x,at.y,s.zt+.01),(0,0,-1))
        if h is None:raise ValueError(f'{cup.name}：at 不在杯子上方')
        s.zb=h.z;s.z=np.linspace(s.zb+2e-4,s.zt-3e-4,48);s.R=np.full((na,48),np.nan)
        for j,z in enumerate(s.z):
            for i,a in enumerate(s.th):
                h=cast((at.x,at.y,z),(math.cos(a),math.sin(a),0))
                if h:s.R[i,j]=math.hypot(h.x-at.x,h.y-at.y)
        for i in range(na):
            q=s.R[i];ok=np.isfinite(q)
            if ok.sum()<4:raise ValueError(f'{cup.name}：量不到内壁')
            s.R[i]=np.interp(s.z,s.z[ok],q[ok])
        s.R=(np.roll(s.R,1,0)+2*s.R+np.roll(s.R,-1,0))/4
    def at(s,z):
        z=np.broadcast_to(np.asarray(z,float),(len(s.th),));u=np.clip((z-s.z[0])/(s.z[-1]-s.z[0])*(len(s.z)-1),0,len(s.z)-1.001);i=u.astype(int);t=u-i;k=np.arange(len(s.th));return s.R[k,i]*(1-t)+s.R[k,i+1]*t
    def volume(s,z):
        q=np.linspace(s.zb,z,60);A=np.array([(s.at(x)**2).mean()*math.pi for x in q]);return float(((A[1:]+A[:-1])/2*np.diff(q)).sum())

_H=np.linspace(1.999,1e-3,600)*LC;_X=LC*(np.arccosh(2*LC/_H)-np.sqrt(np.maximum(4-(_H/LC)**2,0)))
def _meniscus(x,H):return np.where(x>6*LC,0,np.interp(x+np.interp(-H,-_H,_X),_X,_H))

def _J(m,x):
    t=(np.arange(200)+.5)*math.pi/200;x=np.asarray(x,float);return np.cos(m*t-x[...,None]*np.sin(t)).mean(-1)
def _roots(m,n):
    x=np.linspace(.3,3.3*n+2*m+6,4000);d=np.gradient(_J(m,x),x);i=np.where(d[1:]*d[:-1]<0)[0];r=x[i]-d[i]*(x[1]-x[0])/(d[i+1]-d[i]);return r[:n]

class Tea:
    """render script"""
    NA=112;UNIT=.0005
    def __init__(s,name,at,r,level_keys,frames,cup,depth,buzz,land,strength,angle,seed,hz):
        s.name,s.at,s.frames,s.seed,s.hz=name,Vector(at),int(frames),seed,hz;s.cup=_obj(cup) if cup is not None else None;s.land=np.array(land,float);s.ca=math.radians(angle)
        s.keys=[(*k,'')[:3] for k in (level_keys or [(1,0)])];s.f0=s.keys[0][0];s.W=_Wall(s.cup,s.at,r,depth,s.NA,s.f0);s.mat=tea_mat(strength);s.pulses=[];s.pours=[];s.shapes={};s.dent=None
        s.buzzk=[(1,float(buzz))] if np.isscalar(buzz) else [(f,float(v)) for f,v in buzz]
        zs=[s.at.z+k[1] for k in s.keys]
        for z in zs:
            if z>s.W.zt-.0008 or z<s.W.zb+.002:raise ValueError(f'{name}：水位 {z:.4f} 超出杯子 {s.W.zb:.4f}–{s.W.zt:.4f}')
        lo,hi=min(zs),max(zs);n=1 if hi-lo<2e-4 else max(2,math.ceil((hi-lo)/.0011)+1);s.L=np.linspace(lo,hi,n)
        s.drop_at=s.land.copy();s.build(s.land)
    def build(s,centre):
        """render script"""
        old=getattr(s,'obj',None);s.gc=np.array(centre,float);s.modes=None;name,hi,n=s.name,s.L[-1],len(s.L)
        if old:me=old.data;D.objects.remove(old);D.meshes.remove(me)
        R=float(s.W.at(hi).mean());q=[0.];step=lambda x:min(.00036+max(0,x-.0085)*.09,.00058,.00013+max(0,R-x)*.16)
        while q[-1]<R:q.append(q[-1]+step(q[-1]))
        q=np.array(q[1:]);s.rho=np.append(q/q[-1],1.);s.nr=len(s.rho);s.nk=9;s.Rref=R
        s.top,s.P=[],[]
        for z in s.L:s.P.append(s._verts(z))
        nt=1+s.nr*s.NA;f=[(0,1+j,1+(j+1)%s.NA) for j in range(s.NA)]+_grid(s.nr+s.nk,s.NA,1);nv=len(s.P[0]);f+=[(nv-1,nv-1-s.NA+(j+1)%s.NA,nv-1-s.NA+j) for j in range(s.NA)]
        s.ref=s.P[-1];s.obj=o=_mk(name,s.ref,f,s.mat);o.shape_key_add(name='满',from_mix=False)
        d=s.ref[:,:2]-np.array(s.at[:2]);s.pr=np.hypot(d[:,0],d[:,1]);s.pa=np.arctan2(d[:,1],d[:,0]);s.lr,s.la=s._polar(s.land)
        s.w=np.zeros(nv);s.w[:nt]=1;s.w[nt:nt+s.NA]=1;s._levels()
        if any(v for _,v in s.buzzk):s._bake()
        _parent(o,s.cup,s.f0)
    def _polar(s,c):
        e=s.ref[:,:2]-np.array(s.at[:2])-np.asarray(c);return np.hypot(e[:,0],e[:,1]),np.arctan2(e[:,1],e[:,0])
    def _verts(s,L):
        W=s.W;zc=np.full(s.NA,L+.0015)
        for _ in range(6):
            sl=(W.at(zc+3e-4)-W.at(zc-3e-4))/6e-4;ph=np.clip(math.pi/2-np.arctan(sl)-s.ca,-.3,1.4);H=np.sign(ph)*LC*np.sqrt(2*(1-np.cos(ph)));zc=np.minimum(.5*zc+.5*(L+H),W.zt-2e-4)
        R=W.at(zc);H=np.maximum(zc-L,1e-5);c,sn=np.cos(W.th),np.sin(W.th);V=[[s.gc[0],s.gc[1],L]]
        for i,q in enumerate(s.rho):
            x=s.gc[0]*(1-q)+R*q*c;y=s.gc[1]*(1-q)+R*q*sn;z=L+_meniscus(np.maximum(R-np.hypot(x,y),0),H)
            if i==s.nr-1:x,y=x+.0003*c,y+.0003*sn;z=zc+.0001
            V+=np.stack([x,y,z],1).tolist()
        for q in np.linspace(.04,1,s.nk):
            z=zc*(1-q)+(W.zb-.0002)*q;r=W.at(z)+.0003;V+=np.stack([r*c,r*sn,z],1).tolist()
        V.append([0,0,W.zb-.0003]);V=np.array(V);V[:,0]+=s.at.x;V[:,1]+=s.at.y;return V
    def level(s,f):
        k=s.keys;z=k[0][1]
        for (a,u,_),(b,v,c) in zip(k,k[1:]):
            if f>=b:z=v
            elif f>a:z=u if c=='cut' else u+(v-u)*(f-a)/(b-a);break
            else:break
        return s.at.z+z
    def rim(s,f):return float(s.W.at(s.level(f)+.0015).mean())
    def _levels(s):
        """render script"""
        if len(s.L)<2:return
        F=[s.keys[0][0]];
        for (a,u,_),(b,v,c) in zip(s.keys,s.keys[1:]):F+=[b] if c=='cut' or u==v else list(range(int(a)+1,int(b)+1))
        cut={b for _,(b,_,c) in zip(s.keys,s.keys[1:]) if c=='cut'};Z=np.array([s.level(f) for f in F]);U=(Z-s.L[0])/(s.L[1]-s.L[0]);kind=['CONSTANT' if i+1<len(F) and F[i+1] in cut else 'LINEAR' for i in range(len(F))]
        for i in range(len(s.L)-1):
            k=s.obj.shape_key_add(name=f'水位{i}',from_mix=False);k.data.foreach_set('co',s.P[i].astype('f4').ravel());_curve(s.obj.data.shape_keys,k,'value',F,np.clip(1-abs(U-i),0,1),kind)
    def _key(s,name,off):
        k=s.obj.shape_key_add(name=name,from_mix=False);k.slider_min,k.slider_max=-10,10;k.data.foreach_set('co',(s.ref+off).astype('f4').ravel());return k
    def _setup(s):
        """render script"""
        s.modes=[];a0=math.atan2(s.land[1],s.land[0]);R=s.Rref;h=max(.004,s.L.mean()-s.W.zb)*.75
        for m,n in((0,15),(1,8),(2,6),(3,5)):
            for x in _roots(m,n):
                k=x/R;w=math.sqrt((G*k+SR*k**3)*math.tanh(k*h));r=(np.arange(200)+.5)/200*R;N_=(_J(m,k*r)**2*r).sum()*R/200*(2 if m==0 else 1)*math.pi
                sh=_J(m,k*s.pr)*np.cos(m*(s.pa-a0));s.modes.append(dict(m=m,k=k,w=w,g=1.6+.016*w+1e-6*k*k,n=k*math.tanh(k*h)/N_,a0=a0,shape=sh*s.w))
        for i,q in enumerate(s.modes):q['key']=s._key(f'波{q["m"]}_{i}',np.outer(q['shape'],(0,0,s.UNIT)))
    def _gain(s,c):
        r=float(np.hypot(*c));a=math.atan2(c[1],c[0]);return np.array([q['n']*float(_J(q['m'],np.array([q['k']*r]))[0])*math.cos(q['m']*(a-q['a0'])) for q in s.modes])
    def wave(s,f,impulse,spot=.0022):
        """render script"""
        s.pulses.append((f,impulse,spot,tuple(s.land)));s._bake()
    def pour(s,f0,f1,force):
        s.pours.append((f0,f1,force));s._bake()
    def _bake(s):
        if s.modes is None:s._setup()
        F=np.arange(1,s.frames+1);k=np.array([q['k'] for q in s.modes]);w=np.array([q['w'] for q in s.modes]);g=np.array([q['g'] for q in s.modes]);gain=s._gain(s.land);Q=np.zeros((len(k),s.frames+1));SUB=36;dt=1/FPS/SUB
        if s.pulses or s.pours:
            st=int(min([p[0] for p in s.pulses]+[p[0] for p in s.pours]))-1;n=(s.frames-st)*SUB;r=np.random.default_rng(s.seed+77);P=np.zeros(n+1);x=np.zeros(len(k));v=np.zeros(len(k));Gs=np.exp(-(k*.0030)**2/4);kick={}
            for a,b,fo in s.pours:
                T=st+np.arange(n+1)/SUB;nz=_wob(T/FPS*9,s.seed+5)*.55+_wob(T/FPS*23,s.seed+6)*.55+_wob(T/FPS*47,s.seed+7)*.35;P+=fo*nz*_ss(T,a,a+2)*(1-_ss(T,b,b+3))
            for a,i,sp,c in s.pulses:kick.setdefault(int(round((a-st)*SUB)),[]).append(s._gain(c)*i*np.exp(-(k*sp)**2/4))
            for i in range(n+1):
                if i in kick:
                    for q in kick[i]:v-=q/1000
                v+=dt*(-2*g*v-w*w*x-gain/1000*P[i]*Gs);x+=dt*v
                if i%SUB==0 and 1<=st+i//SUB<=s.frames:Q[:,st+i//SUB]=x
        B=np.interp(F,[q[0] for q in s.buzzk],[q[1] for q in s.buzzk])
        if B.any():
            r=np.random.default_rng(s.seed+3);t=F/FPS
            for hz,am in((s.hz,1.),(2*s.hz+.7,.75)):
                wb=2*math.pi*hz;A=np.array([(1 if q['m']==0 else .45 if q['m']<3 else .3)*wb/math.hypot(q['w']**2-wb*wb,6*q['g']*wb)*wb for q in s.modes])*r.uniform(.6,1.,len(k))*np.where(k>1900,0,1);A*=.00030*am/np.sqrt((A**2).sum());ph=r.uniform(-1.3,1.3,len(k))
                Q[:,1:]+=A[:,None]*np.cos(wb*t+ph[:,None])*B*(1+.28*_wob(t*1.7,s.seed+9)).clip(.3,1.7)
        for q,a in zip(s.modes,Q[:,1:]):
            a=a/s.UNIT;on=abs(a)>.002;i=np.arange(s.frames);keep=on|np.roll(on,1)|np.roll(on,-1)|(i==0)|(i==s.frames-1);_curve(s.obj.data.shape_keys,q['key'],'value',F[keep],np.where(on,a,0)[keep].clip(-9.9,9.9))
    def dimple(s,f0,f1,a):
        """render script"""
        r=s.lr;q=a/.0013;h=-.0015*q*np.exp(-(r/(.0021*q))**2)+.00042*q*np.exp(-((r-.0044*q)/(.0014*q))**2);lob=np.cos(3*s.la+1)*np.exp(-((r-.0040*q)/(.0016*q))**2)*.0003*q
        for nm,off,b0,sd in(('坑',h,1.,1),('坑歪',lob,0.,2)):
            k=s._key(nm+str(f0),np.outer(off*s.w,(0,0,1)));F=np.arange(f0-1,f1+5);e=_ss(F,f0-1,f0+1)*(1-_ss(F,f1,f1+3));_curve(s.obj.data.shape_keys,k,'value',F,e*(b0+(.24 if b0 else 1.)*_wob(F*.63,s.seed+f0+sd).clip(-1.5,1.5)))
    def crown(s,ti,size=1.):
        """render script"""
        r,la=s._polar(s.drop_at);c=np.cos(la);sn=np.sin(la);spk=1+.34*np.cos(9*la+1.3)+.24*np.cos(5*la+.4)+.14*np.cos(14*la);f0=math.ceil(ti)
        for f in range(f0,f0+7):
            t=(f-ti)/FPS;Rc=(.0030+.0036*min(1,t/.034)**.55)*size;off=np.zeros((len(r),3))
            dep=.0052*size*math.sin(math.pi*min(1,max(t,.004)/.062));h=-dep*np.exp(-(r/(Rc*.80))**4)
            H=.0036*size*(min(1,t/.010) if t<.010 else math.exp(-((t-.010)/.024)**1.5));band=np.exp(-((r-Rc)/(.00062*size))**2);foot=.0007*size*np.exp(-((r-Rc*1.12)/(.0018*size))**2)*math.exp(-t/.05);h+=H*band*spk.clip(.2)+foot
            j=_ss(t,.048,.070)*(1-_ss(t,.105,.165));h+=.0098*size*j/(1+(r/(.00115*size))**2.6)
            off[:,2]=h*s.w;out=band*H*.32*s.w;off[:,0]=out*c;off[:,1]=out*sn
            k=s._key(f'水冠{f}',off);_curve(s.obj.data.shape_keys,k,'value',[f-1,f,f+1],[0,1,0])
def surface(name,at,r,level_keys=None,frames=660,cup=None,depth=.024,buzz=1.,land=(-.003,.002),strength=1.,angle=26,seed=0,hz=24.4):
    """render script"""
    return Tea(name,at,r,level_keys,frames,cup,depth,buzz,land,strength,angle,seed,hz)

class _Jet:
    """render script"""
    def __init__(s,lip,to,vz=.06,flow=4e-6,flat=.75,seed=0,bead=1.,wander=1.):
        s.lip=np.array(lip,float);to=np.array(to,float);s.vz=vz;s.Q=flow;s.flat=flat;s.sd=seed;s.bead=bead;s.wa=wander;d=to-s.lip;s.h=-d[2];s.tf=(-vz+math.sqrt(vz*vz+2*G*s.h))/G;s.vh=math.hypot(d[0],d[1])/s.tf
        s.dir=np.array([d[0],d[1],0])/max(1e-9,math.hypot(d[0],d[1])) if s.vh>1e-4 else np.array([0,-1.,0]);s.side=np.cross([0,0,1.],s.dir);s.T=np.linspace(0,s.tf*1.15,700);v=s.speed(s.T);s.S=np.r_[0,np.cumsum((v[1:]+v[:-1])/2*np.diff(s.T))]
        a=s.rad(s.T);s.Ph=np.r_[0,np.cumsum(np.sqrt(6*SR/a[1:]**3)*np.diff(s.T))];s.Gr=np.r_[0,np.cumsum(.34*np.sqrt(SR/a[1:]**3)*np.diff(s.T))]
    def speed(s,t):return np.hypot(s.vh,s.vz+G*t)
    def rad(s,t):return np.sqrt(s.Q/math.pi/np.maximum(s.speed(t),.24))
    NR=104;NL=12;NA=20
    def rings(s,t,t0,t1,level,cutage=0.):
        """render script"""
        joined=t0<=0;t0=max(0,t0);u=np.linspace(0,1,s.NR);u=.55*u+.45*(1-np.cos(math.pi*u))/2;S0,S1=np.interp([t0,t1],s.T,s.S);q=S0+(S1-S0)*u;tt=np.interp(q,s.S,s.T);born=t-tt
        a=s.rad(tt)*(1+.05*_wob(born*7,s.sd+1));C=s.lip+np.outer(s.vh*tt,s.dir);C[:,2]-=s.vz*tt+.5*G*tt*tt;C[:,2]+=.0011
        w=_ss(tt/s.tf,.05,1.)*s.wa;C+=np.outer(.0011*w*_wob(born*5.5,s.sd+2),s.side)+np.outer(.0008*w*_wob(born*5,s.sd+3),s.dir)

        g=np.interp(tt,s.T,s.Gr);am=np.minimum(.66,s.bead*np.exp(np.minimum(g/np.interp(s.tf,s.T,s.Gr)*(1+.35*min(cutage,2))-1,.25)*4.6)*.48*np.clip(1+.55*_wob(born*17,s.sd+8),.15,2));lam=np.maximum(s.speed(tt),.3)/(9.5*np.maximum(a,.0008));f0=float(lam[-1]);a=a*np.clip(1+am*np.sin(2*math.pi*(f0*born+.55*_wob(born*31,s.sd+4)))+.35*am*_wob(born*90,s.sd+5),.14,1.9)
        E=np.exp(s.flat*np.cos(np.interp(tt,s.T,s.Ph)+.3*_wob(born*6,s.sd+6))*np.exp(-tt/.040))
        foot=C[-1,2]<=level+.0012
        ds=S1-q
        if not foot:b=np.maximum(a[-1],.0012);a=a*(1+.62*np.exp(-((ds-1.5*b)/(1.5*b))**2));a*=np.sqrt(np.clip(1-(1-np.clip(ds/(1.25*b),0,1))**2,0,1));E=1+(E-1)*_ss(ds,0,.006)
        else:a=a*(1+.85*np.exp(-np.maximum(C[:,2]-level,0)/.0007))
        if not joined:
            ds=q-S0;b=max(a[0],.0009);a=a*(1+.40*np.exp(-((ds-1.4*b)/(1.2*b))**2));a*=np.sqrt(np.clip(1-(1-np.clip(ds/(1.2*b),0,1))**2,0,1))
        Tn=np.gradient(C,axis=0);Tn/=np.linalg.norm(Tn,axis=1)[:,None]+1e-12;Nn=np.cross(Tn,s.side);Nn/=np.linalg.norm(Nn,axis=1)[:,None]+1e-12
        th=np.arange(s.NA)*2*math.pi/s.NA;ring=lambda c,n,x,y:c[None]+np.outer(x*np.cos(th),s.side)+np.outer(y*np.sin(th),n)
        V=[]
        l=np.linspace(1,0,s.NL,endpoint=False)
        for x in l:
            if joined:c=C[0]+s.dir*(-.0085*x)+np.array([0,0,.0004*x]);k=math.sqrt(max(0,1-max(0,(x-.80)/.2)**2));V.append(ring(c,Nn[0],a[0]*E[0]*(1+.35*x)*k,a[0]/E[0]*(1-.25*x)*k))
            else:V.append(ring(C[0],Nn[0],0,0))
        V+=[ring(C[i],Nn[i],a[i]*E[i],a[i]/E[i]) for i in range(s.NR)];return np.concatenate([[V[0].mean(0)],*V,[C[-1]]])
    def faces(s):
        n=s.NR+s.NL;f=[(0,1+(j+1)%s.NA,1+j) for j in range(s.NA)]+[q[::-1] for q in _grid(n,s.NA,1)];e=1+(n-1)*s.NA;return f+[(e+s.NA,e+j,e+(j+1)%s.NA) for j in range(s.NA)]
    def bake(s,name,a,b,m,level,cut=False,parent=None):
        F=[];V=[];
        gap=float(np.interp(.0075,s.S,s.T)) if cut else 0.
        for f in range(int(a)-1,int(b)+int(s.tf*FPS)+4):
            t=f/FPS;L=level(f);tl=(-s.vz+math.sqrt(s.vz**2+2*G*max(1e-4,s.lip[2]+.0011-L+.0006)))/G;hd=max(0,(f-a)/FPS)+.010;tail=(f-b)/FPS+gap if f>=b else -1
            if tail>0:tail+=.004*min(1,(f-b)/2)
            if tail>=tl-.003:break
            F.append(f);V.append(s.rings(t,tail,min(hd,tl),L,max(0,(f-b)/FPS)*4))
        o=_baked(name,F,np.array(V),s.faces(),m,parent);return o,F[-1]
_YL=None
def _pendant(rt=.0020):
    """render script"""
    global _YL
    if _YL:return _YL
    out=[]
    for b in np.geomspace(.0100,.00135,150):
        r=z=ph=vol=0.;ds=2.2e-5;P=[(0,0)];first=None;mx=0
        for i in range(900):
            c=1/b if r<1e-9 else math.sin(ph)/r;dph=2/b-z/LC**2-c;pm=ph+dph*ds/2;r1=r+math.cos(pm)*ds;z1=z+math.sin(pm)*ds;vol+=math.pi*((r+r1)/2)**2*(z1-z);ph+=dph*ds
            up=r<rt<=r1;dn=r>=rt>r1;r,z=r1,z1;P.append((r,z))
            if up or dn:out.append((vol,0 if up else 1,b,np.array(P)))
            if dn or r<=0 or ph<0 or ph>math.pi:break
    A=sorted([o for o in out if o[1]==0],key=lambda o:o[0]);A=[o for o in A if o[0]<2/3*math.pi*rt**3*1.35];B=sorted([o for o in out if o[1]==1],key=lambda o:o[0]);B=[o for o in B if not A or o[0]>A[-1][0]];res=[]
    for v,_,_,P in A+B:
        s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];q=np.linspace(0,s[-1],34);r=np.interp(q,s,P[:,0]);z=np.interp(q,s,P[:,1]);res.append((v,r,z-z[-1]))
    _YL=res;return res
def _drop_shape(v):
    Y=_pendant();V=[y[0] for y in Y];i=int(np.clip(np.searchsorted(V,v),1,len(V)-1));t=min(1,max(0,(v-V[i-1])/max(1e-15,V[i]-V[i-1])));return Y[i-1][1]*(1-t)+Y[i][1]*t,Y[i-1][2]*(1-t)+Y[i][2]*t
def _revolve(r,z,c,na=24):
    """render script"""
    r=np.r_[r[1:],r[-1]*.82,r[-1]*.35];z=np.r_[z[1:],.0006,.0010];lo=z[0]-(z[1]-z[0])*.35;th=np.arange(na)*2*math.pi/na;V=np.stack([np.outer(r,np.cos(th)),np.outer(r,np.sin(th)),np.repeat(z[:,None],na,1)],-1).reshape(-1,3);V=np.concatenate([V,[[0,0,lo]],[[0,0,z[-1]]]]);return V+np.asarray(c)
def _revolve_faces(n,na=24):
    n+=1;return [q[::-1] for q in _grid(n,na)]+[(n*na,(j+1)%na,j) for j in range(na)]+[(n*na+1,(n-1)*na+j,(n-1)*na+(j+1)%na) for j in range(na)]
def _hang(name,lip,f0,f1,m,parent,drop=None,seed=0,small=.26):
    """render script"""
    Vm=_pendant()[-1][0];F=list(range(f0,f1+1));out=[];c0=np.array(lip)+np.array([0,0,-.0002])
    for f in F:
        t=(f-f0)/FPS
        if drop and f<drop:q=(f-f0)/(drop-f0);v=Vm*(.42+.575*(1-(1-q)**1.7))
        elif drop:v=Vm*.24
        else:v=Vm*small*(1-.25*_ss(t,.3,3))
        r,z=_drop_shape(v);age=t if not drop or f<drop else (f-drop)/FPS;st=1+.20*math.exp(-age*7)*math.cos(age*2*math.pi*8.5+.6)
        if drop:st+=.016*math.sin(f*2.31)*(1 if f<drop else .3)*_ss(t,.3,1.)
        r=r/np.where(np.arange(len(r))<len(r)-6,math.sqrt(st),1);z=z*st
        if t<3.5/FPS:
            k=1-_ss(t*FPS,-.5,3.2);y=np.linspace(0,1,len(r));zl=-.0078*(1-y);rl=.00035+.0017*y**2.2;rl[0]=0;r=r*(1-k)+rl*k;z=z*(1-k)+zl*k
        if drop and drop-5<f<drop:
            k=((f-(drop-5))/4.)**1.6;y=z/z[0];nk=np.exp(-((y-.34)/.20)**2);r=r*(1-.86*k*nk);z=z-.0030*k*_ss(y,.18,.62)
        out.append(_revolve(r,z,c0+np.array([.00012*math.sin(f*1.7+seed),.00010*math.cos(f*1.3),0])*(1 if drop else .4)))
    o=_baked(name,F,np.array(out),_revolve_faces(33),m,parent,hide_after=False,pf=f0);return o,Vm
def stream(cup,a,b,cut=False,lip=None,jug=None,flow=None,frames=None,bubbles=26,drops=1.,hold=1.9,seed=0,strength=1.,wave=1.,name=None):
    """render script"""
    tea=cup if isinstance(cup,Tea) else None;c=np.array(tea.at if tea else cup,float);tag=name or (tea.name if tea else '杯');seed+=int(a);R=np.random.default_rng(seed+900);jug=_obj(jug) if jug else None;m=tea.mat if tea else tea_mat(strength)
    lip=c+np.array([.012,0,.098]) if lip is None else np.array(lip,float);lev=tea.level if tea else (lambda f:float(c[2]));to=c.copy()
    if tea:to[:2]+=tea.land
    to[2]=lev(b);off=lip[:2]-c[:2]
    if tea and cut:
        q=tea.rim(b+hold*FPS)-.0085;n=np.hypot(*off)
        if n>q:print(f'{tag}：壶嘴离杯心 {n*1000:.0f} 毫米，直着掉的一滴会砸在杯沿上；lip 离杯心要小于 {q*1000:.0f} 毫米');off=off*q/n
        if not tea.pours:tea.build(off)
        tea.drop_at=off
    if flow is None:
        dv=(tea.W.volume(lev(b+4))-tea.W.volume(lev(a)))*1e6 if tea else 0;flow=dv/((b-a)/FPS) if dv>.5 else 4.
        if flow>16:print(f'{tag}：要涨这么多水，流量得 {flow:.0f} 毫升/秒，水柱会很粗；b-a 加长或水位少涨一点')
        flow=min(max(flow,1.2),16)
    J=_Jet(lip,to,flow=flow*1e-6,seed=seed);frames=frames or (tea.frames if tea else int(b)+150);O=[];sj,last=J.bake('水柱_'+tag,a,b,m,lev,cut);O.append(sj);land=a+J.tf*FPS;rb=float(J.rad(J.tf));ev=dict(start=a,land=round(land,1),end=b,last=round(b+J.tf*FPS,1))
    vh,vv=J.vh,J.vz+G*J.tf
    if tea:
        tea.dimple(int(land)+1,int(b+J.tf*FPS),max(rb,.0009));tea.pours.append((land,b+J.tf*FPS,1000*flow*1e-6*vv*.30*wave));tea.pulses.append((land,1000*flow*1e-6*vv*.02*wave,.003,tuple(tea.land)))

    def spat(f,n,v0,s0,tag2):
        for i in range(n):
            an=R.uniform(0,2*math.pi);v=v0*R.uniform(.6,1.15);el=math.radians(R.uniform(52,80));vx,vz=v*math.cos(el),v*math.sin(el);s=s0*float(np.clip(R.lognormal(0,.35),.5,1.8));T=2*vz/G;n_=max(2,math.ceil(T*FPS)+1);f_=math.ceil(f);L=lev(f_);F=[f_+j for j in range(n_)];P=[]
            for q in F:t=max(0,(q-f)/FPS);P.append((to[0]+math.cos(an)*(.002+vx*t),to[1]+math.sin(an)*(.002+vx*t),L+.0002+vz*t-.5*G*t*t))
            O.append(_bead(f'溅珠_{tag}_{tag2}_{i}',m,F,P,[s]*len(F)))
    f=land+.3;k=0
    while f<b+J.tf*FPS-2 and drops>0:
        spat(f,1 if k else 3,.50,.00036,f'{k}');f+=R.exponential(9/drops)+2;k+=1

    if tea and bubbles:
        bm=bubble_mat();cl=R.uniform(0,2*math.pi,5)
        for i in range(bubbles):
            s=float(np.clip(R.lognormal(math.log(.00062),.42),.00035,.0019));f0=land+1+(b-land)*R.random()**.8;an=R.uniform(0,2*math.pi);d=np.angle(np.exp(1j*(cl-an)));pull=float(d[np.argmin(abs(d))])*R.uniform(.35,.95);T=R.uniform(11,26);life=T+float(np.clip(R.lognormal(math.log(62),.6),18,230));die=min(f0+life,frames)
            F=sorted({round(x) for x in [*np.linspace(f0,f0+T,9),*np.arange(f0+T,die,9),die]});P=[];Z=[]
            for q in F:
                u=1-(1-min(1,(q-f0)/T))**2.2;L=lev(q);Rw=tea.rim(q);rr=.0030+(Rw-s*.92-.0004-.0030)*u;ag=an+pull*_ss(q,f0+T*.4,f0+T*3.2);k=1-u;x=c[0]+tea.land[0]*k+rr*math.cos(ag);y=c[1]+tea.land[1]*k+rr*math.sin(ag);dw=max(0,Rw-math.hypot(x-c[0],y-c[1]));P.append((x,y,L+float(_meniscus(np.array(dw),.0014))-s*.10));Z.append(s*min(1,.4+(q-f0)/3))
            o=_bead(f'气泡_{tag}_{i}',bm,F,P,Z,parent=tea.cup,pf=tea.f0,dome=True,last=die<frames);O.append(o)
    hf=min(frames,int(b)+(400 if cut else 60))
    if cut:
        dp=int(round(b+hold*FPS));h,Vm=_hang('嘴上一滴_'+tag,lip,int(b),max(hf,dp+20),m,jug,drop=dp,seed=seed);O.append(h);vd=Vm*.74;rd=(vd*3/4/math.pi)**(1/3);r,z=_drop_shape(Vm*.995);z0=lip[2]-.0002+z[0]-.0030+rd;L=lev(dp+4);ti=dp+(-.10+math.sqrt(.01+2*G*max(.005,z0-rd-L)))/G*FPS;w2=math.sqrt(8*SR/rd**3);F=list(range(dp,math.ceil(ti)+1));P=[];Z=[];lx=(lip[0],lip[1])
        for f in F:
            t=(f-dp)/FPS;e=1+.24*math.exp(-t*9)*math.cos(w2*t*.5+.2);P.append((*lx,z0-.10*t-.5*G*t*t));Z.append((rd/math.sqrt(e),rd/math.sqrt(e),rd*e))
        O.append(_bead('掉下的一滴_'+tag,m,F,P,Z));O.append(_bead('跟着的小珠_'+tag,m,F,[(p[0],p[1],p[2]+.0052+.03*(f-dp)/FPS) for f,p in zip(F,P)],[.00048]*len(F)));ev.update(drop=dp,plink=round(ti,1),still=int(ti+45))
        if tea:
            tea.crown(ti);tea.pulses.append((ti+.9,vd*1000*math.sqrt(2*G*max(.005,z0-L))*1.15*wave,.0030,tuple(tea.drop_at)))
            to[:2]=np.array(tea.at[:2])+tea.drop_at;spat(ti,5,.62,.00042,'咚');f_=math.ceil(ti+1.9);O.append(_bead('弹起的一粒_'+tag,m,[f_+i for i in range(5)],[(to[0],to[1],L+.0098+.36*i/FPS-.5*G*(i/FPS)**2) for i in range(5)],[.00095]*5))
    else:
        h,_=_hang('嘴上一滴_'+tag,lip,int(b),hf,m,jug,seed=seed);O.append(h);K.vis(h,[(hf+1,False)]) if hf<frames else None
    if tea:tea._bake()
    return dict(events=ev,lip=Vector(lip),flow=flow,objs=O,dia=(2e3*float(J.rad(0)),2e3*rb))

def pose_jug(jug,lip,toward=(-1,0),tilt=66):
    """render script"""
    from mathutils import Matrix
    jug=_obj(jug);v=np.empty(len(jug.data.vertices)*3);jug.data.vertices.foreach_get('co',v);v=v.reshape(-1,3);zt=v[:,2].max();h=zt-v[:,2].min();q=v[v[:,2]>zt-.06*h];c=(q[:,:2].max(0)+q[:,:2].min(0))/2;r=np.hypot(*(q[:,:2]-c).T);k=int(r.argmax());a=math.atan2(q[k,1]-c[1],q[k,0]-c[0]) if r.max()>np.median(r)*1.08 else 0.
    R3=Matrix.Rotation(math.atan2(toward[1],toward[0]),3,'Z')@Matrix.Rotation(math.radians(tilt),3,'Y')@Matrix.Rotation(-a,3,'Z');jug.rotation_mode='XYZ';jug.rotation_euler=R3.to_euler();s=np.array(jug.scale);w=(q*s)@np.array(R3).T;ne=np.cos(np.arctan2(q[:,1]-c[1],q[:,0]-c[0])-a)>.98;w=w[ne]
    low=w[int(np.argmin(w[:,2]))];jug.location=Vector(np.array(lip,float)-low);bpy.context.view_layer.update();return jug.location.copy()
def jug_tea(jug,lip,frame=None,strength=1.,name='壶里的茶'):
    """render script"""
    import bmesh
    jug=_obj(jug);strip_tea(jug);M=_pose(jug,frame);b=BVHTree.FromObject(jug,bpy.context.evaluated_depsgraph_get());bb=[Vector(c) for c in jug.bound_box];zt=max(q.z for q in bb);cx=(bb[0].x+bb[6].x)/2;cy=(bb[0].y+bb[6].y)/2
    h=b.ray_cast(Vector((cx,cy,zt+1)),Vector((0,0,-1)))[0];zb=h.z;na,nz=72,40;V=[];sc=1/M.to_scale().x;an=np.arange(na)*2*math.pi/na;last=None
    for i,z in enumerate(np.linspace(zb+(zt-zb)*.02,zt-(zt-zb)*.004,nz)):
        q=np.array([b.ray_cast(Vector((cx,cy,z)),Vector((math.cos(a),math.sin(a),0)))[3] or np.nan for a in an]);med=np.nanmedian(q) if np.isfinite(q).any() else last.mean();q=np.where(np.isfinite(q)&(q<med*1.35),q,med);last=q
        V+=[tuple(M@Vector((cx+(r+.0002*sc)*math.cos(a),cy+(r+.0002*sc)*math.sin(a),z-(.0003*sc if i==0 else 0)))) for a,r in zip(an,q)]
    me=D.meshes.new(name);me.from_pydata(V,[],[q[::-1] for q in _grid(nz,na)]+[tuple(range(na))[::-1],tuple(range((nz-1)*na,nz*na))]);bm=bmesh.new();bm.from_mesh(me)
    g=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,lip[2]-.0002),plane_no=(0,0,1),clear_outer=True)
    ed=[e for e in g['geom_cut'] if isinstance(e,bmesh.types.BMEdge)]
    if ed:bmesh.ops.contextual_create(bm,geom=ed)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(me);vol=bm.calc_volume()*1e6;bm.free();me.materials.append(tea_mat(strength))
    for p in me.polygons:p.use_smooth=len(p.vertices)<=6
    o=D.objects.new(name,me);bpy.context.scene.collection.objects.link(o);_parent(o,jug,frame);print(name,f'{vol:.0f} 毫升');return o

def _stain_mat():
    """render script"""
    m=D.materials.new('湿痕');m.use_nodes=True;m['done']=1;t=m.node_tree;t.nodes.clear();N=t.nodes.new;L=t.links.new
    a=N('ShaderNodeAttribute');a.attribute_name='edge';g=N('ShaderNodeAttribute');g.attribute_name='grain';n=N('ShaderNodeTexNoise');n.inputs['Scale'].default_value=1;n.inputs['Detail'].default_value=5;L(g.outputs['Vector'],n.inputs['Vector'])
    def M(op,x,y):
        q=N('ShaderNodeMath');q.operation=op
        for i,v in enumerate((x,y)):
            if isinstance(v,(int,float)):q.inputs[i].default_value=v
            else:L(v,q.inputs[i])
        return q
    dry=M('ADD',0.,0.);dry.name='DRY';s=M('ADD',M('MULTIPLY',a.outputs['Fac'],1.).outputs[0],M('MULTIPLY',M('SUBTRACT',n.outputs[0],.5).outputs[0],1.1).outputs[0]);s=M('SUBTRACT',s.outputs[0],dry.outputs[0]);r=N('ShaderNodeMapRange');r.interpolation_type='SMOOTHSTEP';r.inputs[1].default_value=.02;r.inputs[2].default_value=.22;L(s.outputs[0],r.inputs[0])
    ln=N('ShaderNodeValToRGB');e=ln.color_ramp.elements;e[0].position=.04;e[0].color=(0,0,0,1);e[1].position=.62;e[1].color=(0,0,0,1);q=e.new(.20);q.color=(1,1,1,1);q=e.new(.34);q.color=(.25,.25,.25,1);L(s.outputs[0],ln.inputs[0]);ri=M('MULTIPLY',ln.outputs[0],0.);ri.name='RIM'
    mc=N('ShaderNodeMix');mc.data_type='RGBA';L(ri.outputs[0],mc.inputs[0]);mc.inputs[6].default_value=(.60,.50,.42,1);mc.inputs[7].default_value=(.26,.13,.06,1);d=N('ShaderNodeBsdfTransparent');gl=N('ShaderNodeBsdfGlossy');gl.inputs['Roughness'].default_value=.13;f=N('ShaderNodeFresnel');f.inputs[0].default_value=1.33;w=N('ShaderNodeMixShader');lp=N('ShaderNodeLightPath');un=M('LESS_THAN',lp.outputs['Transmission Depth'],.5)
    L(M('MULTIPLY',f.outputs[0],un.outputs[0]).outputs[0],w.inputs[0]);wt=N('ShaderNodeMix');wt.data_type='RGBA';L(un.outputs[0],wt.inputs[0]);wt.inputs[6].default_value=(.28,.23,.18,1);L(mc.outputs[2],wt.inputs[7]);L(wt.outputs[2],d.inputs[0]);L(d.outputs[0],w.inputs[1]);L(gl.outputs[0],w.inputs[2])
    c=N('ShaderNodeBsdfTransparent');x=N('ShaderNodeMixShader');L(r.outputs[0],x.inputs[0]);L(c.outputs[0],x.inputs[1]);L(w.outputs[0],x.inputs[2]);L(x.outputs[0],N('ShaderNodeOutputMaterial').inputs[0]);return m
def _live_mat(m,name,live):
    m=m.copy();m.name='茶水_'+name;t=m.node_tree;L=t.links.new;tc=t.nodes.new('ShaderNodeTexCoord');n=t.nodes.new('ShaderNodeTexNoise');n.noise_dimensions='4D';n.inputs['Scale'].default_value=95;n.inputs['Detail'].default_value=1;b=t.nodes.new('ShaderNodeBump');b.inputs['Distance'].default_value=.00016;L(tc.outputs['Object'],n.inputs['Vector']);L(n.outputs[0],b.inputs['Height'])
    for q in t.nodes:
        if q.type=='BSDF_GLASS':L(b.outputs[0],q.inputs['Normal'])
    a,z=live
    for f,w in((a,0),(z,(z-a)/FPS*3.1)):n.inputs['W'].default_value=w;n.inputs['W'].keyframe_insert('default_value',frame=f)
    K.interp(t);return m
def _table(at):
    h=bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(),Vector((at[0],at[1],at[2]+.0005 if len(at)>2 else 1.2)),Vector((0,0,-1)));return h[1].z if h[0] else (at[2] if len(at)>2 else 0)
def spill(name,at,f0,frames=660,r=.036,ml=None,toward=(-1,-.8),stretch=1.35,grain=(1,0),spread=39,recede=.09,avoid=(),lip=None,radius=None,strength=1.4,beads=9,seed=4,z=None,law=None,live=None):
    """render script"""
    at=tuple(at);z=_table(at) if z is None else z;R=np.random.default_rng(seed);m=tea_mat(strength);NA=256 if radius is None else 480;th=np.arange(NA)*2*math.pi/NA;u=np.stack([np.cos(th),np.sin(th)],1);gr=np.array(grain,float)/np.hypot(*grain);gp=np.array([-gr[1],gr[0]]);tw=np.array(toward,float)/max(1e-9,np.hypot(*toward))
    if radius is not None:R1=np.asarray(radius(th),float)
    else:
        cs=u@tw;R1=r*(1+(stretch-1)*(.55*cs+.75*np.maximum(cs,0)**3))*(1+.13*(u@gr)**2-.05)
        for k,a_ in((2,.07),(3,.10),(5,.06),(8,.025)):R1=R1*(1+a_*np.sin(k*th+R.uniform(0,6.28)))
    lag=np.clip(.5+.30*sum(np.sin(k*th+R.uniform(0,6.28))/k**.5 for k in(2,3,5)),0,1);stick=R.uniform(0,6.28,3)
    P1=u*R1[:,None];side=np.sign(P1@gr)*np.abs(u@gr)**.7;fs_=min(1.8,R1.mean()/.028);fing=(np.maximum(0,_wob((P1@gp)/.0046+np.sign(side)*40,seed+1))*.0014+np.maximum(0,_wob((P1@gp)/.0120+np.sign(side)*90,seed+2)-.2)*.0036)*side*fs_;ke=np.exp(-(np.arange(-6,7)*R1.mean()*2*math.pi/NA/.0017)**2);ke/=ke.sum();fing=np.convolve(np.r_[fing[-6:],fing,fing[:6]],ke,'valid')
    pin=np.clip(.5+.5*_wob(th/2/math.pi*17,seed+3,17),0,1);blk=np.full(NA,9.)
    for (x,y,q) in avoid:
        d=np.array([x-at[0],y-at[1]]);b=u@d;c=d@d-(q+.0004)**2
        if c<=0:raise ValueError(f'{name}：at 落在 avoid 的圆里面了')
        s=b*b-c;h=(s>0)&(b>0);blk[h]=np.minimum(blk[h],b[h]-np.sqrt(s[h]))
    def edge(f):
        t=(f-f0)/FPS;T=spread/FPS;p=np.clip(t/(T*(.80+.20*lag)),0,1);g=1-(1-p)**2.5;g=g+.012*np.sin(9*g*math.pi+stick[0]+3*th)*(p>0)*(p<1)*(1-p);e=R1*(.16+.84*np.clip(g,0,1)) if t>=0 else R1*.10
        if law is not None:e=R1*np.clip(float(law(f-f0))*(1+.012*np.sin(3*th+stick[1]+t*2)),.05,1)
        return np.minimum(e*(1-recede*(1-pin)**1.5*_ss(t,T*1.05,T+2.6)),blk)
    e1=np.minimum(R1,blk);area=float((e1**2).sum()*math.pi/NA);V=(ml*1e-6 if ml else area*.0019)
    d_=np.array([0,.00012,.00028,.0005,.0008,.0012,.0017,.0023,.0031,.0041,.0054,.0070,.0090]);Rm=float(R1.mean());rh=[1-q/Rm for q in d_ if q<Rm*.4];k_=min(26,max(5,int(rh[-1]*Rm/.0022)));rho=np.array([*np.linspace(0,rh[-1],k_+1)[1:-1],*rh[::-1]]);nr=len(rho)
    fc=[(0,1+j,1+(j+1)%NA) for j in range(NA)]+_grid(nr+1,NA,1);nv=1+(nr+1)*NA;fc+=[(nv,nv-NA+(j+1)%NA,nv-NA+j) for j in range(NA)]
    nb=(np.arange(NA)[:,None]+np.arange(-NA//10,NA//10+1)[None])%NA
    F=[int(f0)]
    while F[-1]<f0+spread+4:F.append(F[-1]+(1 if F[-1]<f0+70 else 3))
    while F[-1]<min(frames,f0+spread+100):F.append(F[-1]+5)
    if F[-1]>frames>F[0]+2:F=[q for q in F if q<=frames]
    Vs,Ws=[],[];env=np.zeros(NA)
    def outline(e,t):
        grow=(e/np.maximum(R1,1e-6)).clip(0,1)*(.45+.55*_ss(t,.25,2.2));free=(e<blk-1e-4);return u*e[:,None]+np.outer(fing*grow*free,gr)
    for f in F:
        t=(f-f0)/FPS;T=spread/FPS;e=edge(f);C=outline(e,t);X=C[None]*rho[:,None,None]

        base=(u*e[:,None])[None]*rho[:,None,None];dd=(1-rho)[:,None]*e[None];X=base+(X-base)*np.exp(-dd/.009)[...,None]
        Q=C;d2=np.full(X.shape[:2],9.)
        A_,B_=Q,np.roll(Q,-1,0);AB=B_-A_;LL=(AB**2).sum(1)+1e-14
        dist=dd.copy()
        for w in range(nr):
            if dd[w].min()<.016:
                p_=X[w][:,None];s=np.clip(((p_-A_[nb])*AB[nb]).sum(-1)/LL[nb],0,1);dist[w]=np.sqrt(((A_[nb]+s[...,None]*AB[nb]-p_)**2).sum(-1)).min(1)
        dist[-1]=0
        ar=.5*abs(np.cross(np.c_[A_,np.zeros(NA)],np.c_[B_,np.zeros(NA)])[:,2].sum());vol=V*min(1,((t+.03)/.42))**.8;ang=math.radians(58-34*_ss(t,T*.8,T+1.6));H=float(np.clip(vol/ar*1.0,.0009,.0046));h=H*np.sqrt(1-np.exp(-2*dist*math.tan(ang)/H))
        adv=(1-_ss(t,T*.35,T*1.1));h*=1+.32*adv*np.exp(-((dist-.0032)/.0022)**2)
        rr=np.hypot(X[...,0],X[...,1]);am=.00042*math.exp(-t/.55)*_ss(t,0,.05);h+=am*np.cos(rr*2*math.pi/max(.013,4.5*Rm/k_)-t*2*math.pi*9+1.4*np.sin(2*th)[None])*np.minimum(1,dist/.003)
        near=np.exp(-((blk-e)/.0008).clip(0,30))[None]*np.exp(-dist/.0024);h+=near*.0016*_ss(t,.05,.5)
        top=np.concatenate([[[0,0,float(h[0].mean())]],np.c_[X.reshape(-1,2),h.ravel()],np.c_[C*(1-.00005/np.maximum(e,1e-3))[:,None],np.full(NA,-.0004)],[[0,0,-.0005]]]);top[1+nr*NA-NA:1+nr*NA,2]=np.where(near[-1]>.05,near[-1]*.0016*_ss(t,.05,.5),0);Vs.append(top+np.array([at[0],at[1],z]))
        env=np.maximum(env,e);oe=u*env[:,None]+np.outer(fing*(env/np.maximum(R1,1e-6)).clip(0,1)*(.45+.55*_ss(t,.25,2.2))*1.25*(env<blk-1e-4),gr);q=np.array([.5,.72,.84,.91,.955,.985,1.]);W=np.concatenate([[[0,0]],(oe[None]*(1+.00035/np.maximum(env,.004))[None,:,None]*q[:,None,None]).reshape(-1,2)]);Ws.append(np.c_[W+np.array(at[:2]),np.full(len(W),z+.00015)])
    fs=[(0,1+j,1+(j+1)%NA) for j in range(NA)]+_grid(7,NA,1);O=[]
    pu=_baked(name,F,np.array(Vs,'f4'),fc,_live_mat(m,name,live) if live else m,hide_after=False)
    sm=_stain_mat();st=_baked(name+'_湿痕',F,np.array(Ws),fs,sm,hide_after=False);me=st.data;w=Ws[-1][:,:2];me.attributes.new('edge','FLOAT','POINT').data.foreach_set('value',np.r_[1,np.repeat([1,1,.95,.8,.55,.28,0],NA)].astype('f4'))
    gv=np.c_[w@gr*55,w@gp*520,np.zeros(len(w))];me.attributes.new('grain','FLOAT_VECTOR','POINT').data.foreach_set('vector',gv.astype('f4').ravel());st.visible_shadow=False
    dn=sm.node_tree.nodes['DRY'].inputs[0]
    for f,v in((f0+spread,-.15),(f0+spread+150,.10),(f0+spread+500,.42)):dn.default_value=v;dn.keyframe_insert('default_value',frame=f)
    rn=sm.node_tree.nodes['RIM'].inputs[1]
    for f,v in((f0+spread,.12),(f0+spread+260,.75)):rn.default_value=v;rn.keyframe_insert('default_value',frame=f)
    K.interp(sm.node_tree)

    for i in range(beads):
        a_=math.atan2(tw[1],tw[0])+R.normal(0,.75);dist=float(np.interp(a_%(2*math.pi),np.r_[th,2*math.pi],np.r_[e1,e1[0]]))+R.uniform(.004,.034);s=float(np.clip(R.lognormal(math.log(.0011),.45),.0005,.0026));p=np.array([math.cos(a_),math.sin(a_)])*dist+np.array(at[:2])
        if any(math.hypot(p[0]-x,p[1]-y)<q+s*2 for x,y,q in avoid):continue
        T=R.integers(4,8);fa=int(f0)+int(R.integers(0,4));vz=.5*G*T/FPS;Fl=list(range(fa,fa+T+1));Pp=[(at[0]+(p[0]-at[0])*j/T,at[1]+(p[1]-at[1])*j/T,z+.0006+vz*j/FPS-.5*G*(j/FPS)**2) for j in range(T+1)];O.append(_bead(f'{name}_飞珠{i}',m,Fl,Pp,[s*.8]*(T+1)))
        el=1+.35*R.random();o=_bead(f'{name}_小珠{i}',m,[fa+T,fa+T+1,fa+T+3],[(p[0],p[1],z-s*.12)]*3,[(s*.9,s*.9,s*.7),(s*1.5*el,s*1.45,s*.5),(s*1.35*el,s*1.3,s*.62)],last=False);o.rotation_euler.z=math.atan2(gr[1],gr[0]);O.append(o)
    ev=dict(hit=f0,settled=f0+spread,still=F[-1])
    if lip is not None:
        d=lip[2]-z;t_=(-.10+math.sqrt(.01+2*G*d))/G;fa=f0-t_*FPS;J=_Jet(lip,(at[0],at[1],z),vz=.10,flow=V*.8/.30,flat=.95,seed=seed,bead=1.6,wander=2.4);o,l=J.bake(name+'_挂下来',fa,f0+8,m,lambda f:z+.0006);O.append(o);ev.update(out=round(fa,1),cut=f0+8,dry=l)
    return dict(puddle=pu,stain=st,objs=O,edge=edge,z=z,ml=V*1e6,events=ev)
