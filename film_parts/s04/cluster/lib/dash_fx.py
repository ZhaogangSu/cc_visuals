"""render script"""
import bpy,math,os,sys
from mathutils import Vector,Matrix,noise
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import s03
D=bpy.data
_b=lambda o:o.name.split('.')[0]
def _all(r):return [r]+list(r.children_recursive)
def find(r,name):
    """render script"""
    if r.get('@'+name):return r['@'+name]
    for o in _all(r):
        if _b(o)==name:return o
    raise KeyError(f'{r.name} 下没有 {name}')
def _old(name):
    c=[o for o in D.objects if _b(o)==name];c=[o for o in c if o.name in bpy.context.scene.objects] or c
    if not c:raise KeyError('车厢里没有 '+name)
    return c[-1]
def _val(k):
    if callable(k):return k
    if not hasattr(k,'__len__'):return lambda f:float(k)
    p=sorted((float(a),float(b)) for a,b in k)
    def g(f):
        if f<=p[0][0]:return p[0][1]
        for (a,x),(b,y) in zip(p,p[1:]):
            if f<=b:u=(f-a)/max(1e-6,b-a);return x+(y-x)*u*u*(3-2*u)
        return p[-1][1]
    return g
def _span(keys):
    if isinstance(keys,tuple) and callable(keys[0]):return keys[0],int(keys[1]),int(keys[2])
    k=sorted(keys);return _val(k),int(math.floor(k[0][0])),int(math.ceil(k[-1][0]))
def _bake(idb,target,path,frames,vals,index=-1):
    """render script"""
    n=len(vals[0]) if hasattr(vals[0],'__len__') else 1
    if index<0:setattr(target,path,vals[0])
    else:getattr(target,path)[index]=vals[0]
    target.keyframe_insert(path,index=index,frame=frames[0]);dp=path if target is idb else target.path_from_id(path)
    for c in s03.curves(idb):
        if c.data_path!=dp or(index>=0 and c.array_index!=index):continue
        kp=c.keyframe_points
        while len(kp):kp.remove(kp[-1],fast=True)
        kp.add(len(frames));co=[]
        for f,v in zip(frames,vals):co+=[f,v[c.array_index] if n>1 else v]
        kp.foreach_set('co',co)
        for k in kp:k.interpolation='LINEAR'
        c.update()
def install_wheel():
    ax,tn=_old('方向盘_轴'),_old('方向盘_转')
    old=[o for o in ax.children_recursive if o.type in('MESH','FONT','CURVE')]
    r,_=s03.prop('wheel',parent=ax)
    for o in old:o.hide_render=True
    t=find(r,'wheel_turn');r['@wheel_turn']=t;t.parent=tn;t.matrix_parent_inverse.identity();return r
def install_vent(sides=('左','右')):
    out={}
    for s in sides:
        v=_old(f'中{s}出风口');k=_old(f'旋钮_{s}温度');r,O=s03.prop('vent',tag='_'+s)
        O['vent_knob'].parent=O['vent_knob_base'];O['vent_knob'].matrix_parent_inverse.identity()
        if O['vent'].parent!=r:O['vent'].parent=r;O['vent'].matrix_parent_inverse.identity()
        r.parent=v.parent;r.matrix_parent_inverse=v.matrix_parent_inverse.copy();r.matrix_basis=v.matrix_basis.copy();_fix(r)
        for o in [v,_old(f'中{s}出风口_框')]+[q for q in k.children_recursive if q.type=='MESH']:o.hide_render=True
        if s=='右':
            find(r,'vent_knob_base').location.x*=-1
            for n in(1,2):find(r,f'vent_lint_{n}').hide_render=True
        t=find(r,'vent_knob');r['@vent_knob']=t;t.parent=k;t.matrix_parent_inverse.identity();out[s]=r
    return out
def _fix(r):
    """render script"""
    for i in(1,2,3):
        o,g=find(r,f'vent_lint_{i}'),find(r,f'vent_lint_{i}_path')
        if g.data.users>1:g.data=g.data.copy()
        for m in o.modifiers:
            if m.type=='CURVE':m.object=g
def wheel_turn(root,keys):
    fn,a,b=_span(keys);o=find(root,'wheel_turn');o.rotation_mode='XYZ';F=list(range(a-1,b+2));V=[fn(f) for f in F];_bake(o,o,'rotation_euler',F,[math.radians(v) for v in V],2);return dict(zip(F,V))
def from_path(at,ratio=16.,micro=1.,seed=5):
    def g(f):
        h=math.floor(f/19.);u=min(1,(f/19.-h)*3);u=u*u*(3-2*u);n=lambda k:noise.noise((k*1.37+.21,seed*3.1,2.))
        return math.degrees(at(f).steer)*ratio+micro*(2.4*(n(h-1)*(1-u)+n(h)*u)+.35*noise.noise((f*.2,seed,4.)))
    return g
def knob(root,keys,detent=12):
    fn,a,b=_span(keys);o=find(root,'vent_knob');o.rotation_mode='XYZ';F=list(range(a-1,b+2));V=[]
    for f in F:
        v=fn(f)
        if detent:q=v/detent;i=math.floor(q);u=max(0,min(1,(q-i-.36)/.28));v=(i+u*u*(3-2*u))*detent
        V.append(v)
    _bake(o,o,'rotation_euler',F,[-math.radians(v) for v in V],2);return dict(zip(F,V))
def vanes(root,deg):
    for i in range(1,8):o=find(root,f'vent_vane_{i}');b=o.get('rx0',o.rotation_euler.x);o['rx0']=b;o.rotation_euler.x=b+math.radians(deg)
def lint(root,frames,strength,seed=0,clock=None,only=None,wind=2.7,every=1):
    """render script"""
    a,b=(1,int(frames)) if not hasattr(frames,'__len__') else map(int,frames);st=_val(strength);ck=clock or(lambda f:f);_fix(root);bpy.context.view_layer.update()
    g=root.matrix_world.to_3x3().normalized().inverted()@Vector((0,0,-9.81));F=list(range(a-1,b+2));SUB=10;res={}
    for i in(only or(1,2,3)):
        gd=find(root,f'vent_lint_{i}_path');cu=gd.data;sp=cu.splines[0];N=len(sp.points);L=gd['L']*1.0;h=L/(N-1);A=Vector(gd.location);sd=seed*7.3+i*3.1
        rest=[Vector((.30*math.sin(k*.9+i*2),0,.22*math.cos(k*.7+i)))*h for k in range(N)]
        P=[Vector((0,-h*k*.98,.0006*k)) for k in range(N)];Q=[p.copy() for p in P];T=ck(F[0])/30-3.;out=[]
        def step(t,dt,s):
            v0=wind*s
            for k in range(1,N):
                p=P[k];w=A+p;u=k/(N-1);v=(p-Q[k])/dt_[0]
                jet=max(0.,1-abs(w.x)/.045)**.5*math.exp(-max(0.,w.z)/.16)*max(0.,min(1.,(w.y+.085)/.035))
                n=lambda q,fr:noise.noise((w.x*22+q*9.1+sd,w.y*22-t*fr,w.z*16-t*v0*7+q))
                air=Vector((.62*n(1,5.),.16+.72*n(2,6.)-.10,1+.45*n(3,4.)))*(v0*jet)+Vector((n(4,.35),n(5,.3),n(6,.4)))*.035
                acc=g+(air-v)*(19.+5*math.sin(k*2.3+i));Q[k]=p.copy();P[k]=p+v*dt+acc*dt*dt
            dt_[0]=dt
            for _ in range(9):
                P[0]=Vector();d=P[1]-P[0];r=d.normalized()*h;P[1]=P[1].lerp(r,.9)
                for k in range(1,N-1):
                    d=P[k+1]-P[k];e=(d.length-h)/max(1e-9,d.length)*.5;P[k]+=d*e*(1 if k>1 else .4);P[k+1]-=d*e
                for k in range(1,N-1):m=(P[k-1]+P[k+1])*.5+rest[k]*.5-P[k];P[k]+=m*.035;P[k-1]-=m*.0175*(k>1);P[k+1]-=m*.0175
                for k in range(1,N):
                    w=A+P[k]
                    if abs(w.x)<.028 and -.066<w.y<.066:z=.0044 if w.y<-.0555 or w.y>.0555 or abs(w.x)>.0215 else .0016-min(k,2)*.0004;P[k].z=max(P[k].z,z-A.z)
        dt_=[1/300.];t=T
        for _ in range(900):step(t,1/300.,st(F[0]));t+=1/300.
        for j,f in enumerate(F):
            if j:
                d=max(0.,ck(f)-ck(F[j-1]))/30.;n=max(1,int(math.ceil(d*300))) if d>0 else 0
                for q in range(n):step(t,d/n,st(F[j-1]+(q+1)/n));t+=d/n
            out.append([p.copy() for p in P])
        FF=[(f,o) for f,o in zip(F,out) if (f-F[0])%every==0 or f==F[-1]]
        for k in range(N):_bake(cu,sp.points[k],'co',[f for f,_ in FF],[(*o[k],1.) for _,o in FF])
        res[i]={f:[A+p for p in o] for f,o in zip(F,out)}
    return res
