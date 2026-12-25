"""render script"""
import bpy, math, random
import numpy as np
from mathutils import Vector as V
lerp=lambda a,b,u:a+(b-a)*u
_M={}
def _mat(n,col,tr,sheen,rough=.42):
    m=bpy.data.materials.get(n)
    if m: return m
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); A=nt.nodes.new; L=nt.links.new
    d1=A('ShaderNodeBsdfDiffuse'); d2=A('ShaderNodeBsdfTranslucent'); mx=A('ShaderNodeMixShader'); g=A('ShaderNodeBsdfGlossy'); m2=A('ShaderNodeMixShader'); ou=A('ShaderNodeOutputMaterial')

    oi=A('ShaderNodeObjectInfo'); rp=A('ShaderNodeValToRGB'); e=rp.color_ramp.elements; e[0].color=(*[c*.80 for c in col],1); e[1].color=(*col,1); e[1].position=.45; L(oi.outputs['Random'],rp.inputs[0]); L(rp.outputs[0],d1.inputs[0]); L(rp.outputs[0],d2.inputs[0])
    g.inputs['Roughness'].default_value=rough; mx.inputs[0].default_value=tr; m2.inputs[0].default_value=sheen
    L(d1.outputs[0],mx.inputs[1]); L(d2.outputs[0],mx.inputs[2]); L(mx.outputs[0],m2.inputs[1]); L(g.outputs[0],m2.inputs[2]); L(m2.outputs[0],ou.inputs[0]); return m
def mats(): return _mat('羽_绒丝',(.91,.885,.84),.55,.05),_mat('羽_轴',(.80,.72,.58),.35,.14,.3),_mat('羽_绒朵',(.93,.915,.88),.5,0)
def _goose(name,Ln,W,bow,curl,nb,seed,down=.26,near=False):
    r=random.Random(seed); vs=[];fs=[];mi=[]
    ctr=lambda u:V(((u-.5)*Ln,bow*math.sin(u*2.6),curl*4*(u-.5)**2)); tan=lambda u:(ctr(min(1,u+.01))-ctr(max(0,u-.01))).normalized()
    n=30; ns=8 if near else 5
    for i in range(n+1):
        u=i/n; c=ctr(u); T=tan(u); sd=V((0,0,1)).cross(T).normalized(); up=T.cross(sd); w=lerp(.00080,.00006,u**.75)*(Ln/.058)
        for k in range(ns): a=2*math.pi*k/ns; vs.append(c+sd*(w*math.cos(a))+up*(w*.8*math.sin(a)))
    for i in range(n):
        for k in range(ns): fs.append((i*ns+k,i*ns+(k+1)%ns,(i+1)*ns+(k+1)%ns,(i+1)*ns+k)); mi.append(1)
    fs.append(tuple(range(ns))[::-1]); mi.append(1)
    def rib(p0,d,L_,w,bend,dr,seg,wd,wav=0,bar=0):
        o0=len(vs); p=p0.copy(); s=L_/seg; ph=r.uniform(0,6)
        for k in range(seg+1):
            e=k/seg; ww=w*(1-e**2.2*.88); vs.append(p-wd*ww*.5); vs.append(p+wd*ww*.5)
            if bar and k>1:
                for _ in range(bar): a=len(vs); q=(d+V((r.gauss(0,.8),r.gauss(0,.8),r.gauss(0,.8)))).normalized()*r.uniform(.0006,.0016); vs.extend((p-wd*.00003,p+wd*.00003,p+q)); FT.append((a,a+1,a+2))
            p=p+d*s; d=(d+bend/seg+V((0,0,dr/seg))+(V((math.sin(ph+e*9),math.cos(ph*1.7+e*8),math.sin(ph*2.3+e*7)))*wav/seg)).normalized()
        return o0,seg
    FT=[]
    def quads(o0,seg):
        for k in range(seg): a=o0+k*2; Qd.append((a,a+1,a+3,a+2))

    Qd=[]
    def strand(*a,**k):
        if k.get('bar'):
            b=k.pop('bar'); o0,seg=rib(*a,**k); quads(o0,seg)
            for j in range(2,seg+1):
                p=(vs[o0+j*2]+vs[o0+j*2+1])/2; dd=(p-(vs[o0+j*2-2]+vs[o0+j*2-1])/2).normalized()
                for _ in range(b): i0=len(vs); q=(dd+V((r.gauss(0,.8),r.gauss(0,.8),r.gauss(0,.8)))).normalized()*r.uniform(.0007,.0020); s_=dd.cross(q).normalized()*.00004; vs.extend((p-s_,p+s_,p+q)); FT.append((i0,i0+1,i0+2))
        else: quads(*rib(*a,**k))
    for sg in(1,-1):
        sp=[(r.uniform(.35,.95),r.uniform(.10,.24)) for _ in range(r.choice((1,2,3)))]
        for i in range(nb):
            u=down+(1-down)*(i+.5)/nb*.985; T=tan(u); sd=V((0,0,1)).cross(T).normalized()*sg; x=(u-down)/(1-down); ang=lerp(.92,.42,x**1.3)+r.gauss(0,.016)
            for us,am in sp: ang+=am*math.exp(-abs(u-us)/.05)*(1 if u<us else -1)
            L_=W*(min(1,.62+x*1.9) if x<.2 else 1)*math.sqrt(max(.02,1-max(0,(x-.45)/.56)**2.2))*r.uniform(.94,1.04)*(r.uniform(.4,.8) if r.random()<.03 else 1)
            strand(ctr(u),T*math.cos(ang)+sd*math.sin(ang),L_,Ln*(1-down)/nb*1.18,T*.38,-.16*(1+.5*x),6 if near else 4,T)
        for i in range(int(nb*(.7 if near else .5))):
            u=.06+down*1.15*r.random(); T=tan(u); sd=V((0,0,1)).cross(T).normalized()*sg; ang=r.uniform(.7,1.7); d=(T*math.cos(ang)+sd*math.sin(ang)+V((0,0,r.uniform(-.5,.6)))).normalized()
            strand(ctr(u),d,W*r.uniform(.6,1.35),.00014 if near else .00022,T*r.uniform(-.3,.6),r.uniform(-.4,.5),8 if near else 4,T,wav=2.2,bar=3 if near else 0)
    fs+=Qd+FT; mi+=[0]*(len(Qd)+len(FT)); a,b,c=mats(); return _mesh(name,vs,fs,(a,b),mi)
def _tuft(name,seed,near=False):
    r=random.Random(seed); vs=[];fs=[]; g=lambda s:V((r.gauss(0,s),r.gauss(0,s),r.gauss(0,s)))
    def fil(p,d,L,w,seg):
        s=d.cross(g(1)).normalized()*w; o0=len(vs); pts=[]
        for k in range(seg+1): u=k/seg; vs.extend((p+s*(1.2-u),p-s*(1.2-u))); pts.append(p.copy()); p=p+d*(L/seg); d=(d+g(.22)).normalized()
        for k in range(seg): a=o0+k*2; fs.append((a,a+1,a+3,a+2))
        return pts
    for i in range(220 if near else 80):
        d=V((r.gauss(0,1),r.gauss(0,1),r.gauss(0,.7)+.25)).normalized(); pts=fil(V((0,0,0)),d,r.uniform(.005,.0135),.00007 if near else .00013,6 if near else 4)
        for q in pts[1:]:
            for _ in range(3 if near else 1): fil(q,(d+g(.9)).normalized(),r.uniform(.0012,.0034),.00005 if near else .0001,1)
    return _mesh(name,vs,fs,(mats()[2],),None)
def _mesh(name,vs,fs,ms,mi):
    m=bpy.data.meshes.new(name); m.from_pydata([tuple(v) for v in vs],[],fs)
    for x in ms: m.materials.append(x)
    if mi: m.polygons.foreach_set('material_index',mi)
    m.polygons.foreach_set('use_smooth',[True]*len(m.polygons)); return m
SPEC={'long':(.058,.0125,.003,.0075,1,.26),'short':(.040,.0125,-.002,.0085,2,.34),'flat':(.050,.0100,.004,.0045,3,.22),'grey':(.066,.0115,-.005,.010,4,.20)}
def mesh(kind='long',near=False,seed=0):
    k=(kind,near,seed)
    if k not in _M or _M[k].users<0:
        if kind=='tuft': _M[k]=_tuft(f'绒朵_{seed}_{int(near)}',seed+1,near)
        else:
            L,W,b,c,s,d=SPEC[kind]; q=random.Random(seed*31+s) if seed else None
            if q: L*=q.uniform(.86,1.12); W*=q.uniform(.85,1.2); b+=q.uniform(-.007,.007); c*=q.uniform(.5,2.1); d*=q.uniform(.85,1.35)
            _M[k]=_goose(f'羽_{kind}_{seed}_{int(near)}',L,W,b,c,190 if near else 62,s+seed*17,d,near)
    return _M[k]
def build(kind='long',near=False,seed=0,scale=1.0):
    o=bpy.data.objects.new('羽毛',mesh(kind,near,seed)); bpy.context.scene.collection.objects.link(o); o.scale=(scale,)*3; return o

def qmul(a,b):
    w,x,y,z=np.moveaxis(a,-1,0); W,X,Y,Z=np.moveaxis(b,-1,0); return np.stack((w*W-x*X-y*Y-z*Z,w*X+x*W+y*Z-z*Y,w*Y-x*Z+y*W+z*X,w*Z+x*Y-y*X+z*W),-1)
def qaa(ax,an): an=np.asarray(an)[...,None]*.5; return np.concatenate((np.cos(an),np.sin(an)*ax),-1)
def qrot(q,v): u=q[...,1:]; w=q[...,:1]; c=np.cross(u,v)+w*v; return v+2*np.cross(u,c)
def sm(a,b,x): x=np.clip((x-a)/(b-a),0,1); return x*x*(3-2*x)
class Ground:
    """render script"""
    def __init__(s,fn,xr,yr,step=.025):
        s.x0,s.y0,s.st=xr[0],yr[0],step; s.nx=int((xr[1]-xr[0])/step)+1; s.ny=int((yr[1]-yr[0])/step)+1; s.z=np.zeros((s.nx,s.ny)); s.n=np.zeros((s.nx,s.ny,3))
        for i in range(s.nx):
            for j in range(s.ny): z,n=fn(xr[0]+i*step,yr[0]+j*step); s.z[i,j]=z; s.n[i,j]=n
    def __call__(s,p):
        i=np.clip(np.rint((p[...,0]-s.x0)/s.st).astype(int),0,s.nx-1); j=np.clip(np.rint((p[...,1]-s.y0)/s.st).astype(int),0,s.ny-1); return s.z[i,j],s.n[i,j]
def air(p,t,puffs,fps,drift=.05):
    """render script"""
    x,y,z=np.moveaxis(p,-1,0); W=np.stack((np.sin(1.9*y+.7*t+.4)*np.cos(1.3*z+.31*t),np.sin(1.6*x-.5*t+2)*np.cos(1.1*z+.4*t+1),.45*np.sin(1.4*x+1.7*y+.6*t)),-1)*drift
    W=W+np.stack((np.sin(6.1*y+5.3*z+1.7*t),np.sin(5.7*z+6.6*x-1.9*t),np.sin(6.3*x+5.1*y+1.4*t)),-1)*drift*.45
    for q in puffs:
        u=t-q['f']/fps
        if u<0: continue
        d=p-np.array(q['at']); r=np.linalg.norm(d,axis=-1,keepdims=True)+1e-4; R=q.get('R',.45); up=np.array((0,0,q.get('up',.55))); dr=d/r+up; dr/=np.linalg.norm(dr,axis=-1,keepdims=True)
        W=W+dr*(q['U']*math.exp(-u/q.get('tau',.22)))/(1+(r/R)**2)+np.array((0,0,1))*(q['U']*.055*math.exp(-u/1.3))/(1+(np.hypot(d[...,:1],d[...,1:2])/(R*1.6))**2)
    return W
def swarm(H,n,f0,f1,emit,puffs,seed=1,over=1.8,reject=None,fps=30,box=((-2.6,.1,0),(2.6,2.92,2.95)),births=(0,0,0,0,1,1,2,2,3,5,8,12,16),big=.68):
    """render script"""
    g=np.random.default_rng(seed); m=int(n*over); birth=f0+g.choice(births,m); isb=g.random(m)<big; kind=np.where(isb,g.choice(['long','short','flat','grey'],m,p=[.3,.36,.24,.10]),'tuft'); sc=np.where(isb,np.clip(g.lognormal(-.06,.34,m),.38,1.7),g.uniform(.5,1.3,m))
    vt=np.where(isb,g.uniform(.20,.48,m),g.uniform(.07,.20,m)); P=np.zeros((m,3)); v=np.zeros((m,3)); E={int(f):emit(int(f)) for f in set(birth)}
    for i in range(m): p,q=E[int(birth[i])]; P[i]=np.array(p)+np.array(q@V((g.uniform(-.17,.14),g.uniform(.12,.25),g.uniform(-.05,.06))))
    A=np.where(isb,g.uniform(.03,.12,m),g.uniform(.006,.03,m)); per=g.uniform(.85,1.7,m)*np.where(isb,1,1.4); ph=g.uniform(0,6.283,m); az=g.uniform(0,6.283,m); prec=g.normal(0,.35,m); yaw=g.uniform(0,6.283,m); spin=(g.random(m)<.16); yr=np.where(spin,g.choice((-1,1),m)*g.uniform(4,9,m),g.normal(0,.7,m)); A=np.where(spin,A*.35,A)
    flat=np.where(g.random(m)<.4,math.pi,0)+g.normal(0,.22,m); fa=g.uniform(0,6.283,m); tx=g.normal(size=(m,3)); tx/=np.linalg.norm(tx,axis=1,keepdims=True); tw=g.uniform(6,15,m); th0=np.where(isb,g.uniform(.6,1.15,m),.4); rest=np.zeros(m,bool); hold=np.zeros((m,3)); lo,hi=np.array(box[0]),np.array(box[1]); nf=f1-f0+1; pos=np.zeros((nf,m,3)); rot=np.zeros((nf,m,4)); Z=np.array((0,0,1.)); tl=np.full(m,1e9); yl=yaw.copy()
    for k in range(nf):
        f=f0+k; live=f>=birth; u=np.maximum(0,(f-birth)/fps)
        for sub in range(3):
            w=air(P,(f+sub/3)/fps,puffs,fps); w[:,2]-=vt; a=1-math.exp(-1/(3*fps)/.06); mv=live&~rest; v=np.where(mv[:,None],v+(w-v)*a,0); Pn=np.clip(P+v/(3*fps),lo,hi); gz,gn=H(Pn); wall=mv&(gz>Pn[:,2]+.05); Pn[wall,:2]=P[wall,:2]; P=np.where(mv[:,None],Pn,P)
            gz,gn=H(P); gz=gz+.0045*sc+.002; hit=mv&(P[:,2]<=gz); P[hit,2]=gz[hit]; rest|=hit; tl=np.where(hit,f,tl)
        gz,gn=H(P); gz=gz+.0045*sc+.002; h=P[:,2]-gz; am=sm(0,.20,h)*sm(.25,1.1,u)*(1+.35*np.sin(1.7*u+ph*2)); phi=6.283*u/per+ph+.5*np.sin(.9*u+az); sw=np.sin(phi); aa=az+prec*u; d=np.stack((np.cos(aa),np.sin(aa),0*aa),-1); ax=np.cross(Z,d)
        p=P+d*(A*sw*am)[:,None]; p[:,2]+=A*.40*sw*sw*am; yl=np.where(rest,yl,yaw+yr*u)
        s=1-sm(0,.10,h); c=np.cross(np.broadcast_to(Z,gn.shape),gn); cn=np.linalg.norm(c,axis=1)+1e-9; tilt=np.arctan2(cn,gn[:,2])*s*np.where(rest,sm(0,6,f-tl)*.35+.65,1)
        q=qaa(c/cn[:,None],tilt); q=qmul(q,qaa(ax,-th0*sw*am)); q=qmul(q,qaa(d,.35*np.sin(phi*.5+1)*am)); q=qmul(q,qaa(np.stack((np.cos(fa),np.sin(fa),0*fa),-1),flat)); q=qmul(q,qaa(tx,(1-sm(0,1.1,u))*tw*u)); q=qmul(q,qaa(np.broadcast_to(Z,gn.shape),yl)); pos[k]=p; rot[k]=q
    dot=(rot[1:]*rot[:-1]).sum(-1); sgn=np.cumprod(np.where(dot<0,-1,1),0); rot[1:]*=sgn[...,None]
    ok=np.ones(m,bool)
    if reject is not None: ok&=~reject(pos,birth,sc,f0)
    I=np.nonzero(ok)[0][:n]; return dict(kind=kind[I],scale=sc[I],birth=birth[I],pos=pos[:,I],rot=rot[:,I],f0=f0,rest=tl[I],fps=fps)
def _curve(o,path,frames,arr):
    setattr(o,path,arr[0]); o.keyframe_insert(path,frame=int(frames[0])); act=o.animation_data.action; sl=o.animation_data.action_slot
    for fc in act.layers[0].strips[0].channelbag(sl).fcurves:
        if fc.data_path!=path: continue
        n=len(frames); kp=fc.keyframe_points; kp.add(n-len(kp)); co=np.empty(2*n); co[0::2]=frames; co[1::2]=arr[:,fc.array_index]; kp.foreach_set('co',co); kp.foreach_set('interpolation',np.ones(n,int)); fc.update()
def bake(o,frames,pos=None,rot=None):
    if rot is not None: o.rotation_mode='QUATERNION'; _curve(o,'rotation_quaternion',frames,rot)
    if pos is not None: _curve(o,'location',frames,pos)
def place(sw,seeds=4,near=()):
    out=[]; f0=sw['f0']; nf=len(sw['pos'])
    for i in range(len(sw['kind'])):
        a=int(sw['birth'][i])-f0; b=min(nf,int(min(sw['rest'][i],1e8))-f0+9); o=build(str(sw['kind'][i]),i in near,i%seeds,float(sw['scale'][i])); fr=np.arange(a,b)+f0; bake(o,fr,sw['pos'][a:b,i],sw['rot'][a:b,i])
        o.hide_render=True; o.keyframe_insert('hide_render',frame=0); o.hide_render=False; o.keyframe_insert('hide_render',frame=int(f0+a)); out.append(o)
    return out
