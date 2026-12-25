"""render script"""
import bpy, math, random
import numpy as np
from mathutils import Vector as V, noise
D=bpy.data; pi=math.pi; G=9.81; SIG=.0728; RHO=998.; NU=1.0e-6
NR,NT,DR,SUB=800,480,.002,5
CLS={'drop':(0,.006),'splash':(1,.014),'foot':(2,.030)}; LIFE={0:46,1:74,2:94}
MAXS,MAXF=22,7
BOX=.40; NS=384
KIND={'oxford':(.305,.0520),'clothshoe':(.262,.0460),'snowboot':(.295,.0560),'heel':(.245,.0400),'big':(.325,.0600)}
STEP={'oxford':.70,'clothshoe':.52,'snowboot':.50,'heel':.58,'big':.80}
def reset():
    global EV,FEET,POOLS,DROPS,SHEETS,DRIPS,_done
    EV=[];FEET=[];POOLS=[];DROPS=[];SHEETS=[];DRIPS=[];_done=False
reset(); _tab={}; _sole={}
def _fps(): return bpy.context.scene.render.fps/bpy.context.scene.render.fps_base

def omega(k,h): return np.sqrt((G*k+SIG*k**3/RHO)*np.tanh(k*h))
def damping(k,h):
    w=omega(k,h); s=np.sqrt(NU*w/2); return 2*NU*k*k+k*s/np.sinh(np.minimum(2*k*h,50))+.5*k*s
def _bessel(n,x):
    """render script"""
    y=(x/3)**2; b=np.maximum(x,3.); z=3/b; P=lambda c,q: sum(a*q**i for i,a in enumerate(c))
    if n==0:
        lo=P((1,-2.2499997,1.2656208,-.3163866,.0444479,-.0039444,.0002100),y)
        f=P((.79788456,-.00000077,-.00552740,-.00009512,.00137237,-.00125105,.00041048,-.00004160),z); t=b+P((-.78539816,-.04166397,-.00003954,.00262573,-.00054125,-.00029333,.00013558,-.00004160),z)
    else:
        lo=x*P((.5,-.56249987,.21093573,-.04443319,.00443319,-.00031761,.00001109),y)
        f=P((.79788456,.00000156,.01659667,.00017105,-.00249511,.00113653,-.00020033,.00013558),z); t=b+P((-2.35619449,.12499612,.00005650,-.00637879,.00074348,.00079824,-.00029166,.00013558),z)
    return np.where(x<=3,lo,f/np.sqrt(b)*np.cos(t))
def table(h):
    """render script"""
    h=min((.001,.0015,.002,.003,.004,.005,.0065,.008,.011,.015,.025),key=lambda q:abs(math.log(q/h)))
    if (h,_fps()) in _tab: return h,_tab[h,_fps()]
    k=np.arange(1.,1101,2.); r=np.arange(NR)*DR; t=np.arange(NT)/(SUB*_fps()); w=omega(k,h); g=damping(k,h); kr=np.outer(k,r)
    J0=_bessel(0,kr).astype(np.float32); J1=_bessel(1,kr).astype(np.float32); T=np.cos(np.outer(t,w))*np.exp(-np.outer(t,g)); out=[]
    fr=np.clip((NR-1-np.arange(NR))/60,0,1); ft=np.clip((NT-1-np.arange(NT))/120,0,1)[:,None]
    for c,(i,a) in sorted(CLS.items(),key=lambda q:q[1][0]):
        F=a*a/2*(k*k*a*a/4)*np.exp(-k*k*a*a/4)*k*2.
        out.append((((T*F).astype(np.float32)@J0*fr*ft).astype(np.float32),(-(T*F*k).astype(np.float32)@J1*fr*ft).astype(np.float32)))
    _tab[h,_fps()]=out; return h,out
def _wave_image(h):
    h,t=table(h); n=f'water16_waves_{h*1000:g}mm_{_fps():g}'; im=D.images.get(n)
    if im: return im
    im=D.images.new(n,NR,NT,alpha=True,float_buffer=True,is_data=True); px=np.ones((NT,NR,4),np.float32)
    for i in range(3): px[:,:,i]=t[i][1]
    im.alpha_mode='CHANNEL_PACKED'; im.pixels.foreach_set(px.ravel()); im.update(); im.pack(); return im

def _outline(kind):
    """render script"""
    if kind in('oxford','big'):
        b=1.0 if kind=='oxford' else 1.12
        return [(.0,.235,((0,.60,.60),(.12,.63,.64),(.235,.60,.62)),.036,.006),(.375,1.0,((.375,.42,.58),(.45,.58,.78),(.58,.86,.98),(.68,.93,1.0),(.78,.80*b,.86*b),(.88,.56*b*b,.62*b*b),(.95,.41*b**3,.43*b**3),(1,.33*b**4,.35*b**4)),.03,.020 if kind=='oxford' else .034)]
    if kind=='heel': return [(.02,.085,((0,.2,.2),(.1,.2,.2)),.008,.008),(.47,1.0,((.47,.35,.45),(.6,.82,.95),(.7,.92,1.),(.82,.62,.70),(.93,.36,.38),(1,.24,.25)),.02,.012)]
    if kind=='snowboot': return [(0,1,((0,.74,.74),(.15,.78,.80),(.35,.70,.80),(.55,.90,.98),(.70,.98,1.),(.85,.90,.86),(1,.66,.60)),.040,.050)]
    return [(0,1,((0,.66,.66),(.15,.72,.74),(.35,.68,.80),(.55,.86,.98),(.70,.96,1.),(.85,.84,.82),(1,.58,.54)),.036,.042)]
def sole(kind):
    """render script"""
    if kind in _sole: return _sole[kind]
    L,Wd=KIND[kind]; P=[]
    for y0,y1,kn,ra,rb in _outline(kind):
        y=np.linspace(y0*L,y1*L,260); a=np.array(kn); s=np.ones_like(y)
        for q,rad in((y-y[0],ra),(y[-1]-y,rb)): m=q<rad; s[m]=np.minimum(s[m],np.sqrt(np.maximum(0,1-(1-q[m]/rad)**2)))
        ker=np.hanning(41); ker/=ker.sum(); sm=lambda c: np.convolve(np.pad(np.interp(y/L,a[:,0],a[:,c]),20,'edge'),ker,'valid')
        t=y/L; cx=Wd*(-.20*np.clip((t-.62)/.38,0,1)**1.4+.05*np.exp(-((t-.45)/.2)**2)); P.append((y-L/2,cx-sm(1)*Wd*s,cx+sm(2)*Wd*s))
    n=NS//2; g=(np.arange(n)+.5)/n*BOX-BOX/2; X,Y=np.meshgrid(g,g); sdf=np.full((n,n),9.,np.float32)
    for y,xi,xo in P:
        px=np.concatenate([xi,xo[::-1]]); py=np.concatenate([y,y[::-1]]); seg=np.hypot(np.diff(px,append=px[0]),np.diff(py,append=py[0])); cu=np.concatenate([[0],np.cumsum(seg)]); u=np.linspace(0,cu[-1],560,endpoint=False)
        px=np.interp(u,cu,np.append(px,px[0])); py=np.interp(u,cu,np.append(py,py[0]))
        d=np.stack([np.sqrt((X[j][:,None]-px)**2+(Y[j][:,None]-py)**2).min(1) for j in range(n)]); ins=(Y>y[0])&(Y<y[-1])&(X>np.interp(Y,y,xi))&(X<np.interp(Y,y,xo)); sdf=np.minimum(sdf,np.where(ins,-d,d))
    i=(np.arange(NS)+.5)/2-.5; i0=np.clip(np.floor(i).astype(int),0,n-2); f=np.clip(i-i0,0,1)
    s=sdf[i0]*(1-f)[:,None]+sdf[i0+1]*f[:,None]; s=s[:,i0]*(1-f)+s[:,i0+1]*f
    b=np.pad(s,2,'edge'); s=sum(b[2+j:2+j+NS,2+k:2+k+NS]*w for j,k,w in((0,0,.36),(1,0,.12),(-1,0,.12),(0,1,.12),(0,-1,.12),(1,1,.04),(1,-1,.04),(-1,1,.04),(-1,-1,.04)))
    gy,gx=np.gradient(s,BOX/NS); x=(np.arange(NS)+.5)/NS*BOX-BOX/2; X,Y=np.meshgrid(x,x); r=np.random.RandomState(len(kind)*7); step=lambda q,a,b: np.clip((q-a)/(b-a),0,1)
    if kind=='clothshoe':
        row=np.round(Y/.0065); ux=X/.0072+.5*(row%2); d=np.hypot((ux-np.round(ux))*.0072,Y-row*.0065); t=.35+.65*step(d,.0011,.0021); t=np.where(s>-.006,1-.55*(np.abs(s+.0035)<.0009),t)
    elif kind=='snowboot':
        q=(Y+np.abs(X)*.7)/.0165; a=np.abs(q-np.floor(q)-.5); c=step(a,.17,.23); e=np.abs(Y/.0145-np.floor(Y/.0145)-.5); t=np.where(s<-.017,1-c,1-step(e,.33,.40)); t*=1-(np.abs(s+.017)<.0018)
    else:
        th=np.arctan2(Y-.05,X)*28; t=1-.6*((np.abs(s+.0055)<.0008)&(np.sin(th)>-.35)&(Y>-.04)); h=Y<-L/2+.25*L
        if kind!='heel':
            t=np.where(h&(np.abs(Y+L/2-.030)<.0009),.25,t)
            for k in range(9): a=pi+pi*k/8; t=np.where(np.hypot(X-.021*math.cos(a),Y+L/2-.042-.026*math.sin(a))<.0016,.2,t)
        w=np.exp(-((X-.012)**2+(Y-.055)**2)/.0009); t=t*(1-.0*w)
    out=dict(s=s,gx=gx,gy=gy,t=t); _sole[kind]=out; return out
def _sole_image(kind):
    n='water16_sole_'+kind; im=D.images.get(n)
    if im: return im
    o=sole(kind); im=D.images.new(n,NS,NS,alpha=True,float_buffer=True,is_data=True); im.alpha_mode='CHANNEL_PACKED'
    im.pixels.foreach_set(np.stack([o['gx'],o['gy'],o['s']*10,o['t']],-1).astype(np.float32).ravel()); im.update(); im.pack(); return im

class _N:
    def __init__(s,nt): s.nt=nt; s.N=nt.nodes; s.L=nt.links
    def n(s,t,**k):
        a=s.N.new(t)
        for q,v in k.items(): setattr(a,q,v)
        return a
    def put(s,sock,v):
        if hasattr(v,'is_linked') or hasattr(v,'links'): s.L.new(v,sock)
        else: sock.default_value=v
    def m(s,op,*a,clamp=False,name=None):
        x=s.n('ShaderNodeMath',operation=op,use_clamp=clamp)
        for i,v in enumerate(a): s.put(x.inputs[i],v)
        if name: x.name=name
        return x.outputs[0]
    def v(s,op,*a,name=None,out=0):
        x=s.n('ShaderNodeVectorMath',operation=op)
        for i,q in enumerate(a):
            if op=='SCALE' and i==1: s.put(x.inputs['Scale'],q)
            else: s.put(x.inputs[i],q)
        if name: x.name=name
        return x.outputs[out]
    def ss(s,x,a,b,c=0.,d=1.):
        m=s.n('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP')
        for i,v in enumerate((x,a,b,c,d)): s.put(m.inputs[i],v)
        return m.outputs[0]
    def xyz(s,x=0.,y=0.,z=0.):
        c=s.n('ShaderNodeCombineXYZ')
        for i,v in enumerate((x,y,z)): s.put(c.inputs[i],v)
        return c.outputs[0]
    def noise(s,p,sc,det=3,rough=.55):
        x=s.n('ShaderNodeTexNoise'); s.put(x.inputs['Vector'],p); x.inputs['Scale'].default_value=sc; x.inputs['Detail'].default_value=det; x.inputs['Roughness'].default_value=rough; return x.outputs[0]
    def attr(s,name,out='Fac'): a=s.n('ShaderNodeAttribute',attribute_name=name); return a.outputs[out]
    def img(s,im,uv,ext='CLIP'): x=s.n('ShaderNodeTexImage',image=im,extension=ext,interpolation='Linear'); s.L.new(uv,x.inputs[0]); return x
    def mix(s,f,a,b): x=s.n('ShaderNodeMixShader'); s.put(x.inputs[0],f); s.L.new(a,x.inputs[1]); s.L.new(b,x.inputs[2]); return x.outputs[0]
    def rgb(s,f,a,b):
        x=s.n('ShaderNodeMix',data_type='RGBA'); s.put(x.inputs[0],f); s.put(x.inputs[6],a); s.put(x.inputs[7],b); return x.outputs[2]
def _keys(idb,path,ks,interp='CONSTANT'):
    """render script"""
    ad=idb.animation_data or idb.animation_data_create(); a=ad.action
    if not a: a=D.actions.new('water16'); ad.action=a; ad.action_slot=a.slots.new(idb.id_type,'water16')
    la=a.layers[0] if a.layers else a.layers.new('L'); st=la.strips[0] if la.strips else la.strips.new(type='KEYFRAME'); cb=st.channelbag(ad.action_slot,ensure=True)
    vec=isinstance(ks[0][1],(tuple,list)); e={'CONSTANT':0,'LINEAR':1}[interp]
    for i in range(len(ks[0][1]) if vec else 1):
        fc=cb.fcurves.new(path,index=i if vec else 0); fc.keyframe_points.add(len(ks)); fc.keyframe_points.foreach_set('co',[z for f,v in ks for z in(float(f),float(v[i] if vec else v))]); fc.keyframe_points.foreach_set('interpolation',[e]*len(ks)); fc.update()
        if interp=='LINEAR' and len(ks)==2 and path.endswith('TIME"].outputs[0].default_value'): fc.extrapolation='LINEAR'
def _time(q):
    t=q.n('ShaderNodeValue'); t.name='TIME'; t.outputs[0].default_value=bpy.context.scene.frame_current; _keys(q.nt,'nodes["TIME"].outputs[0].default_value',[(0,0),(1000,1000)],'LINEAR'); return t.outputs[0]
def _mat(name):
    m=D.materials.new(name); m.use_nodes=True; m.node_tree.nodes.clear(); return m,_N(m.node_tree)
def _link(o): bpy.context.scene.collection.objects.link(o); return o
def _obj(name,vs,fs,mats,smooth=True):
    me=D.meshes.new(name); me.from_pydata([tuple(map(float,v)) for v in vs],[],[tuple(map(int,f)) for f in fs])
    for m in mats: me.materials.append(m)
    if smooth and len(me.polygons): me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    return _link(D.objects.new(name,me))

class Pool:
    def __init__(s,x0,y0,dx,dep,z,kw): s.x0=x0;s.y0=y0;s.dx=dx;s.d=dep;s.z=z;s.kw=kw;s.ny,s.nx=dep.shape;s.ev=[];s.ft=[];s.mean=float(dep[dep>0].mean()) if (dep>0).any() else .002
    def at(s,x,y):
        i=(x-s.x0)/s.dx; j=(y-s.y0)/s.dx
        if not(0<=i<s.nx-1 and 0<=j<s.ny-1): return -1.
        a,b=int(i),int(j); u,v=i-a,j-b; q=s.d; return float((q[b,a]*(1-u)+q[b,a+1]*u)*(1-v)+(q[b+1,a]*(1-u)+q[b+1,a+1]*u)*v)
    def shore(s):
        if not hasattr(s,'_sh'):
            w=s.d>0; e=np.zeros_like(w); e[1:-1,1:-1]=w[1:-1,1:-1]&~(w[:-2,1:-1]&w[2:,1:-1]&w[1:-1,:-2]&w[1:-1,2:]); gy,gx=np.gradient(s.d); j,i=np.nonzero(e); n=np.hypot(gx[j,i],gy[j,i])+1e-9
            s._sh=(s.x0+i*s.dx,s.y0+j*s.dx,-gx[j,i]/n,-gy[j,i]/n)
        return s._sh
    def mirrors(s,x,y,n=3,reach=.75):
        X,Y,nx,ny=s.shore(); out=[]
        if not len(X): return out
        d=np.hypot(X-x,Y-y); face=((X-x)*nx+(Y-y)*ny)/(d+1e-9); ok=(d<reach)&(d>.02)&(face>.9)
        for i in np.argsort(np.where(ok,d,9)):
            if len(out)==n or not ok[i]: break
            v=(X[i]-x,Y[i]-y)
            if all((v[0]*a+v[1]*b)/(d[i]*math.hypot(a,b))<.5 for a,b in out): out.append(v)
        return [(x+2*a,y+2*b,math.hypot(a,b)) for a,b in out]
def _fbm(x,y,s,o=4): return noise.fractal(V((x,y,s*3.71+.13)),.9,2.1,o)
def puddle(center=None,size=(1.,.7),outline=None,seed=0,depth=.005,z=.004,oil=0.,murk=.45,scales=0,ice=0,petals=0,rough=.35):
    """render script"""
    r=random.Random(f'pud{seed}')
    if outline is None:
        a0=r.uniform(0,pi); outline=[]
        for i in range(72):
            a=2*pi*i/72; k=1+.30*noise.noise(V((math.cos(a)*1.1,math.sin(a)*1.1,seed*1.7+.3)))+.16*noise.noise(V((math.cos(a)*2.9,math.sin(a)*2.9,seed*2.3+.7))); outline.append((center[0]+size[0]/2*k*math.cos(a),center[1]+size[1]/2*k*math.sin(a)))
    P=np.array(outline,float); lo=P.min(0)-.09; hi=P.max(0)+.09; dx=max(.008,float(max(hi-lo))/190); nx=int((hi[0]-lo[0])/dx)+2; ny=int((hi[1]-lo[1])/dx)+2
    X,Y=np.meshgrid(lo[0]+np.arange(nx)*dx,lo[1]+np.arange(ny)*dx); Q=np.roll(P,-1,0); ins=np.zeros_like(X,bool); dist=np.full_like(X,9.)
    for (ax,ay),(bx,by) in zip(P,Q):
        ex,ey=bx-ax,by-ay; t=np.clip(((X-ax)*ex+(Y-ay)*ey)/(ex*ex+ey*ey+1e-12),0,1); dist=np.minimum(dist,np.hypot(X-ax-t*ex,Y-ay-t*ey))
        c=(ay>Y)!=(by>Y); ins^=c&(X<ax+(Y-ay)*ex/np.where(ey==0,1e-9,ey))
    s=np.where(ins,dist,-dist); w=max(.05,.30*s.max()); base=np.where(s>0,1-np.exp(-s/w),s/w)
    n=np.array([[_fbm(x*5.5,y*5.5,seed) for x in X[0]] for y in Y[:,0]]); d=depth*(1.25*base+rough*.55*n*np.exp(-np.maximum(s,0)/(1.6*w))-.02)
    return _pool(lo[0],lo[1],dx,np.where(s<-.08,-.01,d),z,dict(seed=seed,oil=oil,murk=murk,scales=scales,ice=ice,petals=petals,name='water16_puddle'))
def film(x0,x1,y0,y1,cover=.45,seed=0,depth=.0025,z=.0035,scale=1.25,oil=0.,murk=.25,scales=0,ice=0,petals=0):
    """render script"""
    dx=max(.016,math.sqrt((x1-x0)*(y1-y0)/60000)); nx=int((x1-x0)/dx)+1; ny=int((y1-y0)/dx)+1
    n=np.array([[_fbm((x0+i*dx)*scale,(y0+j*dx)*scale*.8,seed+.5,6) for i in range(nx)] for j in range(ny)]); th=np.quantile(n,1-cover); d=depth*(n-th)/max(1e-6,(n.max()-th))*1.8
    e=np.minimum(np.minimum(np.arange(nx),np.arange(nx)[::-1])[None,:],np.minimum(np.arange(ny),np.arange(ny)[::-1])[:,None])*dx; d=np.minimum(d,(e-.12)*.02)
    return _pool(x0,y0,dx,np.maximum(d,-.01),z,dict(seed=seed,oil=oil,murk=murk,scales=scales,ice=ice,petals=petals,name='water16_film'))
def _pool(x0,y0,dx,d,z,kw): p=Pool(x0,y0,dx,d,z,kw); POOLS.append(p); return p
def depth_at(x,y):
    """render script"""
    b=(-1.,None)
    for p in POOLS:
        q=p.at(x,y)
        if q>max(0,b[0]): b=(q,p)
    return b

def rings(point,frame,strength=1.,size='drop'):
    """render script"""
    c=CLS[size][0]; EV.append((float(point[0]),float(point[1]),float(frame),c,strength*(.0012,.0016,.0016)[c]))
def _spray(p,v,t0,rad,ring=False):
    f=_fps(); T=max(.02,(v[2]+math.sqrt(max(0,v[2]**2+2*G*max(0,p[2]-.004))))/G); DROPS.append((tuple(p),tuple(v),t0,T,rad))
    if ring: rings((p[0]+v[0]*T,p[1]+v[1]*T),round(t0+T*f),min(1.2,(rad/.0022)**1.5*.7),'drop')
def splash(point,frame,strength=1.,dir=None,crown=True,ring=True,seed=0):
    """render script"""
    r=random.Random(f'spl{seed}{point[0]:.3f}{point[1]:.3f}{frame}'); x,y=point[0],point[1]; z=point[2] if len(point)>2 else .004; k=strength; dx,dy=dir or(0,0); U=.95*k**.45
    lobes=r.randint(9,14); ph=[r.uniform(0,2*pi) for _ in range(5)]
    def reach(a): return 1+.20*math.sin(lobes*a+ph[0])+.16*math.sin(3*a+ph[1])+.10*math.sin((lobes+5)*a+ph[2])+.45*(math.cos(a)*dx+math.sin(a)*dy)
    r0=.014*k**.4
    if crown: SHEETS.append((x,y,z,r0,U,reach,frame,min(.20,1.3*U/G),lobes))
    for i in range(int(34*k**.7)+6):
        a=(int(r.random()*lobes)+.25+r.gauss(0,.12))*2*pi/lobes-ph[0]/lobes if r.random()<.65 else r.uniform(0,2*pi); el=math.radians(r.gauss(58,11)); u=U*max(.25,reach(a))*r.uniform(.75,1.45)
        rad=min(.0042,.0009*math.exp(r.gauss(.12,.5))*k**.15); _spray((x+r0*math.cos(a),y+r0*math.sin(a),z+.002),(u*math.cos(el)*math.cos(a)+dx*.35*U,u*math.cos(el)*math.sin(a)+dy*.35*U,u*math.sin(el)),frame+r.uniform(0,1.2),rad,ring=ring and rad>.0014 and i<int(8+4*k))
    if ring: rings((x,y),frame,1.0*k**.5,'splash'); rings((x+dx*.02,y+dy*.02),frame+1,.7*k**.6,'foot')
def drip(point,frames,seed=0,rad=.0025):
    """render script"""
    x,y,z=point; F=sorted([frames] if isinstance(frames,(int,float)) else frames); r=random.Random(f'drip{seed}{x:.3f}{y:.3f}'); T=math.sqrt(2*G*max(.02,z-.004))/G; DRIPS.append((x,y,z,F,rad))
    for f in F:
        q=rad*r.uniform(.92,1.08); DROPS.append(((x,y,z-q*1.4),(0,0,0),f,T,q)); h=f+T*_fps(); hit=int(math.ceil(h)); u=min(1.,math.sqrt(2*G*z)/6)
        rings((x,y),hit,1.0+.5*u,'drop'); rings((x,y),hit+2,-.45,'splash')
        SHEETS.append((x,y,.004,.0045,.42+.25*u,lambda a,p=r.uniform(0,6):1+.22*math.sin(9*a+p),h,.075,9))
        for i in range(7): a=2*pi*i/7+r.uniform(-.3,.3); e=math.radians(r.gauss(62,9)); s=r.uniform(.45,.95); _spray((x,y,.006),(s*math.cos(e)*math.cos(a),s*math.cos(e)*math.sin(a),s*math.sin(e)),h,r.uniform(.0004,.0008))
        _spray((x,y,.010),(r.uniform(-.03,.03),r.uniform(-.03,.03),.62+.25*u),h+1.6,rad*.62,ring=True)
def footprint(kind,x,y,yaw,side,frame,force=1.,stance=None,wet=None,spray=1.):
    """render script"""
    FEET.append(dict(kind=kind,x=x,y=y,a=yaw,side=1 if side>0 else -1,f=float(frame),q=force,T=stance or max(6.,19./max(.6,force)**.6),wet=wet,spray=spray,walk=len(FEET),n=0,dry=26.))
def footsteps(path,kind='oxford',stride=None,seed=0,wet=.85,force=None,dry=26.,spray=1.,end=True):
    """render script"""
    st=stride or STEP[kind]; r=random.Random(f'walk{seed}{kind}'); P=sorted(path); q=[(P[0][0],V(P[0][1:3]))]
    for i in range(len(P)-1):
        a,b=V(P[i][1:3]),V(P[i+1][1:3]); p=[V(P[i-1][1:3]) if i else 2*a-b,a,b,V(P[i+2][1:3]) if i+2<len(P) else 2*b-a]
        for j in range(1,41): t=j/40; q.append((P[i][0]+(P[i+1][0]-P[i][0])*t,.5*(2*p[1]+(p[2]-p[0])*t+(2*p[0]-5*p[1]+4*p[2]-p[3])*t*t+(3*p[1]-p[0]-3*p[2]+p[3])*t**3)))
    s=[0.]
    for a,b in zip(q,q[1:]): s.append(s[-1]+(b[1]-a[1]).length)
    n=max(1,round(s[-1]/st)); st=s[-1]/n; side=1 if r.random()<.5 else -1; out=[]; off={'heel':.032,'snowboot':.055,'big':.060}.get(kind,.045); tout=math.radians({'clothshoe':10,'heel':4,'big':10}.get(kind,7))
    def at(u):
        i=max(0,min(len(s)-2,int(np.searchsorted(s,u))-1)); t=(u-s[i])/max(1e-9,s[i+1]-s[i]); return q[i][0]+(q[i+1][0]-q[i][0])*t,q[i][1].lerp(q[i+1][1],t)
    wid=len(FEET)
    for k in range(n+1+(1 if end else 0)):
        last=k==n+1; u=min(s[-1],max(0,k*st+(0 if k in(0,n) else r.gauss(0,.022)*st))); f,p=at(u); _,a=at(max(0,u-.06)); _,b=at(min(s[-1],u+.06)); v=(b-a).normalized(); f1,_=at(max(0,u-st*.5)); f2,_=at(min(s[-1],u+st*.5)); per=max(2.,(f2-f1)*(2 if u in(0,s[-1]) else 1))
        if last: f=out[-1][0]+max(8,per*.9); p=p-v*r.uniform(-.01,.03)
        sp=st/per*_fps(); F=force if force else max(.45,min(3.,(sp/1.3)**1.3)); F*=.6 if last else 1; yaw=math.atan2(-v.x,v.y)-side*(tout+r.gauss(0,.035)); n_=V((v.y,-v.x)); c=p+n_*side*(off+r.gauss(0,.006))
        FEET.append(dict(kind=kind,x=c.x,y=c.y,a=yaw,side=side,f=float(round(f)),q=F,T=1e5 if (last or(k==n and end)) else max(5.,min(26.,per*1.2)),wet=None,spray=spray,walk=wid,n=k,dry=dry,start=wet)); out.append((round(f),c.x,c.y,yaw,side)); side=-side
    return out

def _pt(f,v):
    """render script"""
    return f['x']-math.sin(f['a'])*v,f['y']+math.cos(f['a'])*v
def _resolve():
    wet={}
    for i,f in enumerate(FEET):
        L=KIND[f['kind']][0]; r=random.Random(f'ft{i}{f["kind"]}'); ds=[depth_at(*_pt(f,v)) for v in(-.32*L,.2*L,0)]; d,p=max(ds,key=lambda q:q[0]); f['part']=min(q[0] for q in ds)<=0; w=wet.get(f['walk'],f.get('start',.85)); f['pool']=p
        if p is None: f['w']=w if f['wet'] is None else f['wet']; wet[f['walk']]=w*.84; continue
        wet[f['walk']]=1.; f['w']=1.; k=min(1.4,d/.004)
        for q in POOLS:
            if any(q.at(*_pt(f,v))>0 for v in(-.32*L,0,.2*L)): q.ft.append(f)
        amp=f['q']*(.35+.65*k); tb=.15*min(f['T'],22)
        for v,t,a,s in((-.32*L,0,.62*amp,'splash'),(-.30*L,.5,.45*amp,'foot'),(.20*L,tb,.85*amp,'foot'),(.24*L,tb+.5,.45*amp,'splash')): rings(_pt(f,v),f['f']+t,a,s)
        if f['T']<1e4: rings(_pt(f,.16*L),f['f']+f['T'],-.40*min(amp,1.2),'foot'); rings(_pt(f,.30*L),f['f']+f['T']+1,.4*min(amp,1.2),'splash')
        E=f['q']*k**.5*f['spray']; c,s=math.cos(f['a']),math.sin(f['a']); Wd=KIND[f['kind']][1]
        for v,t,n in((-.40*L,.3,int(9*E+2)),(.18*L,tb,int(20*E**1.3+3))):
            for _ in range(n):
                sd=r.choice((-1,1)); u=r.uniform(.35,1.15)*(.55+.62*E**.6); e=math.radians(max(6,r.gauss(24,12))); az=r.gauss(.35,.5)*(1 if v>0 else -1.2); lx=sd*Wd*.95; ly=v+r.uniform(-.06,.06)*L*3
                vx=sd*u*math.cos(e)*math.cos(az); vy=u*math.cos(e)*math.sin(az)+.12*E; rad=.0007*math.exp(r.gauss(.1,.5))*min(1.7,E**.25)
                _spray((f['x']+lx*c-ly*s,f['y']+lx*s+ly*c,.006),(vx*c-vy*s,vx*s+vy*c,u*math.sin(e)),f['f']+t+r.uniform(0,1.3),min(.0035,rad),ring=rad>.0013)
        if E>1.5:
            x,y=_pt(f,.12*L); SHEETS.append((x,y,.004,Wd*.9,.80*E**.5,lambda a,h=f['a'],p=r.uniform(0,6):.75+.25*math.sin(11*a+p)+.35*math.cos(2*(a-h)),f['f']+tb,.15,11))
        if f['T']<1e4:
            for _ in range(int(3+3*E)):
                u=r.uniform(.3,.9)*(.6+.4*f['q']); x,y=_pt(f,L*.4); _spray((x+r.gauss(0,.02),y+r.gauss(0,.02),.012),(-s*u+r.gauss(0,.1),c*u+r.gauss(0,.1),r.uniform(.2,.75)),f['f']+f['T']+r.uniform(0,2.5),r.uniform(.0006,.0014),ring=False)
    for x,y,f,c,a in EV:
        for p in POOLS:
            d=p.at(x,y)
            if d<=.0002: continue
            a_=max(-.45*max(d,.0012),min(.45*max(d,.0012),a)); p.ev.append((x,y,f,c,a_))
            if c>0 and abs(a_)>.0004 and p.kw['name']!='water16_film':
                for X,Y,dd in p.mirrors(x,y): p.ev.append((X,Y,f,c,a_*.35))
def _slots(ev,n,life,weight):
    """render script"""
    S=[]
    for e in sorted(ev,key=lambda q:q[0]):
        for s in S:
            if s[-1][0]+life(s[-1])<=e[0]: s.append(e); break
        else:
            if len(S)<n: S.append([e])
            else:
                k=min(S,key=lambda s:weight(s[-1],e[0]-s[-1][0]))
                if weight(k[-1],e[0]-k[-1][0])<weight(e,0): k.append(e)
    return S
def _water_material(p):
    kw=p.kw; m,q=_mat(kw['name']); T=_time(q); fps=_fps(); im=_wave_image(p.mean); geo=q.n('ShaderNodeNewGeometry'); P=q.v('MULTIPLY',geo.outputs['Position'],(1,1,0)); base=q.attr('depth'); path=lambda n,i: f'nodes["{n}"].inputs[{i}].default_value'
    grain=q.noise(P,85,3,.65); mid=q.noise(P,17,2); dep=q.m('ADD',base,q.m('ADD',q.m('MULTIPLY',q.m('SUBTRACT',grain,.5),.0011),q.m('MULTIPLY',q.m('SUBTRACT',mid,.5),.0014)))

    S=_slots([(f,x,y,c,a) for x,y,f,c,a in p.ev],MAXS,lambda e:LIFE[e[3]],lambda e,t:abs(e[4])*math.exp(-t/(9,20,30)[e[3]])*(.6,.9,1)[e[3]]); slope=None; iu=1/(NR*DR); iv=SUB/NT
    for i,s in enumerate(S):
        df=q.v('SUBTRACT',P,(0,0,0),name=f'P{i}'); ln=q.v('LENGTH',df,out=1); u=q.m('MULTIPLY_ADD',ln,iu,.5/NR); v=q.m('MULTIPLY_ADD',T,iv,0.,name=f'T{i}'); t=q.img(im,q.xyz(u,v)); am=q.v('DOT_PRODUCT',t.outputs[0],(0,0,0),name=f'A{i}',out=1); g=q.v('SCALE',q.v('NORMALIZE',df),am); slope=g if slope is None else q.v('ADD',slope,g)
        _keys(q.nt,path(f'P{i}',1),[(e[0],(e[1],e[2],0)) for e in s]); _keys(q.nt,path(f'T{i}',2),[(e[0],.5/NT-e[0]*iv) for e in s]); _keys(q.nt,path(f'A{i}',1),[(e[0],tuple(e[4] if e[3]==c else 0. for c in range(3))) for e in s])
    if slope is not None: slope=q.v('SCALE',slope,q.ss(dep,0.,.0016),name='SLOPE')

    hole=None; tread=None; close=.38*math.sqrt(G*p.mean)/fps
    for kind in sorted({f['kind'] for f in p.ft}):
        L=KIND[kind][0]; si=_sole_image(kind); fl=[(f['f'],f) for f in p.ft if f['kind']==kind]
        for i,s in enumerate(_slots(fl,MAXF,lambda e:e[1]['T']+.06/close+3,lambda e,t:1e3-t+(1e4 if e[1]['T']>1e4 else 0))):
            n=f'{kind}{i}'; df=q.v('SUBTRACT',P,(0,0,0),name='FP'+n); lx=q.v('DOT_PRODUCT',df,(1,0,0),name='FX'+n,out=1); ly=q.v('DOT_PRODUCT',df,(0,1,0),name='FY'+n,out=1); age=q.m('SUBTRACT',T,0.,name='FT'+n)
            t=q.img(si,q.xyz(q.m('MULTIPLY_ADD',lx,1/BOX,.5),q.m('MULTIPLY_ADD',ly,1/BOX,.5)),'EXTEND'); sp=q.n('ShaderNodeSeparateXYZ'); q.L.new(t.outputs[0],sp.inputs[0]); vn=q.m('MULTIPLY_ADD',ly,1/L,.5,clamp=True)
            opening=q.m('SUBTRACT',1.,q.m('MULTIPLY',q.m('SUBTRACT',age,q.m('MULTIPLY',vn,2.8,name='FD'+n)),.75),clamp=True); up=q.m('SUBTRACT',age,q.m('MULTIPLY_ADD',vn,0.,0.,name='FU'+n))
            jag=q.m('MULTIPLY',q.m('SUBTRACT',mid,.5),.012); se=q.m('ADD',q.m('MULTIPLY',sp.outputs[2],.1),q.m('ADD',q.m('MULTIPLY',opening,.06),q.m('MULTIPLY',q.m('MAXIMUM',up,0.),close))); se=q.m('ADD',se,q.m('MULTIPLY',jag,q.m('MULTIPLY',up,.12,clamp=True)))
            w=.007; x=q.m('MULTIPLY',se,-1/w,clamp=True); H=q.ss(x,0.,1.); sl=q.m('MULTIPLY',q.m('MULTIPLY',q.m('MULTIPLY',x,q.m('SUBTRACT',1.,x)),6/w),q.m('MAXIMUM',dep,0.))
            g=q.v('ADD',q.v('SCALE',(1,0,0),q.m('MULTIPLY',sp.outputs[0],sl),name='GX'+n),q.v('SCALE',(0,1,0),q.m('MULTIPLY',sp.outputs[1],sl),name='GY'+n)); slope=g if slope is None else q.v('ADD',slope,g)
            tr=q.m('MULTIPLY',H,t.outputs[1]); hole=H if hole is None else q.m('MAXIMUM',hole,H); tread=tr if tread is None else q.m('MAXIMUM',tread,tr); K=[(e[0],e[1]) for e in s]; X=lambda f:(math.cos(f['a'])*f['side'],math.sin(f['a'])*f['side'],0); Yv=lambda f:(-math.sin(f['a']),math.cos(f['a']),0)
            for nm,ix,fn in(('FP',1,lambda f:(f['x'],f['y'],0)),('FX',1,X),('GX',0,X),('FY',1,Yv),('GY',0,Yv),('FT',1,lambda f:f['f']),('FD',1,lambda f:.15*min(f['T'],22)),('FU',1,lambda f:.55*f['T']),('FU',2,lambda f:.45*f['T'])): _keys(q.nt,path(nm+n,ix),[(t0,fn(f)) for t0,f in K])

    cover=q.ss(dep,0.,.0005); bp=q.n('ShaderNodeBump'); bp.inputs['Strength'].default_value=1; bp.inputs['Distance'].default_value=1; q.L.new(q.m('MULTIPLY',q.ss(dep,0.,.0013),.0011),bp.inputs['Height']); Nn=bp.outputs[0]
    breath=q.n('ShaderNodeTexNoise',noise_dimensions='4D'); q.L.new(P,breath.inputs['Vector']); breath.inputs['Scale'].default_value=7; breath.inputs['Detail'].default_value=1; q.L.new(q.m('MULTIPLY',T,.02),breath.inputs['W'])
    Nn=q.v('ADD',Nn,q.v('MULTIPLY',q.v('SUBTRACT',breath.outputs[1],(.5,.5,.5)),(.006,.006,0)))
    if slope is not None: Nn=q.v('SUBTRACT',Nn,slope)
    Nn=q.v('NORMALIZE',Nn); eff=q.m('MAXIMUM',dep,0.)
    if hole is not None: eff=q.m('MULTIPLY',eff,q.m('SUBTRACT',1.,q.m('MULTIPLY',hole,.95)))
    fr=q.n('ShaderNodeFresnel'); fr.inputs['IOR'].default_value=1.333; q.L.new(Nn,fr.inputs['Normal']); F=fr.outputs[0]; gl=q.n('ShaderNodeBsdfGlossy'); q.L.new(Nn,gl.inputs['Normal']); ro=.012
    if hole is not None: ro=q.m('ADD',.012,q.m('MULTIPLY',hole,.20)); F=q.m('MULTIPLY',F,q.m('SUBTRACT',1.,q.m('MULTIPLY',q.m('SUBTRACT',hole,tread),.75)))
    q.put(gl.inputs['Roughness'],ro)
    if kw['oil']:
        nz=q.n('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=2.3; nz.inputs['Detail'].default_value=5; nz.inputs['Distortion'].default_value=2.6; pp=q.v('ADD',P,(kw['seed']*3.1,0,0)); pp=q.v('ADD',pp,q.v('SCALE',slope,.25)) if slope is not None else pp; q.L.new(pp,nz.inputs['Vector'])
        th=q.ss(nz.outputs[0],.38,.72,90.,720.); co=[q.m('MULTIPLY_ADD',q.m('COSINE',q.m('MULTIPLY',th,4*pi*1.47*.80/l)),-.5,.5) for l in(620.,540.,455.)]; where=q.m('MULTIPLY',q.ss(nz.outputs[0],.42,.56),kw['oil'],clamp=True); q.L.new(q.rgb(q.m('MULTIPLY',where,.75),(1,1,1,1),q.xyz(*co)),gl.inputs['Color']); F=q.m('MULTIPLY',F,q.m('MULTIPLY_ADD',where,.8,1.),clamp=True)
    mk=kw['murk']; thick=q.m('SUBTRACT',1.,q.m('EXPONENT',q.m('MULTIPLY',eff,-(60+260*mk)))); tr=q.n('ShaderNodeBsdfTransparent'); q.L.new(q.rgb(thick,(.66,.67,.67,1),(.10,.115,.105,1)),tr.inputs[0])
    di=q.n('ShaderNodeBsdfDiffuse'); di.inputs[0].default_value=(.12,.125,.108,1); body=q.mix(q.m('MULTIPLY',thick,.35*mk),tr.outputs[0],di.outputs[0]); water=q.mix(F,body,gl.outputs[0])
    dry=q.n('ShaderNodeBsdfTransparent'); dk=q.n('ShaderNodeBsdfTransparent'); dk.inputs[0].default_value=(.62,.61,.60,1); g2=q.n('ShaderNodeBsdfGlossy'); g2.inputs['Roughness'].default_value=.32; damp=q.mix(q.ss(dep,-.0022,.0002),dry.outputs[0],q.mix(.03,dk.outputs[0],g2.outputs[0]))
    out=q.n('ShaderNodeOutputMaterial'); q.L.new(q.mix(cover,damp,water),out.inputs[0]); return m
def _build_pool(p):
    d=p.d; ny,nx=d.shape; keep=(d>-.0035); f=keep[:-1,:-1]|keep[1:,:-1]|keep[:-1,1:]|keep[1:,1:]; j,i=np.nonzero(f); q=np.stack([j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i],1); used,inv=np.unique(q,return_inverse=True); inv=inv.reshape(-1,4)
    o=_obj(p.kw['name'],np.stack([p.x0+(used%nx)*p.dx,p.y0+(used//nx)*p.dx,np.full(len(used),p.z)],1),inv,[_water_material(p)]); a=o.data.attributes.new('depth','FLOAT','POINT'); a.data.foreach_set('value',d.ravel()[used].astype(np.float32)); o.visible_shadow=False; o.visible_diffuse=False; p.obj=o

def _print_material(kind):
    """render script"""
    m,q=_mat('water16_print_'+kind); T=_time(q); uv=q.n('ShaderNodeUVMap',uv_map='UVMap'); t=q.img(_sole_image(kind),uv.outputs[0],'EXTEND'); sp=q.n('ShaderNodeSeparateXYZ'); q.L.new(t.outputs[0],sp.inputs[0]); us=q.n('ShaderNodeSeparateXYZ'); q.L.new(uv.outputs[0],us.inputs[0]); geo=q.n('ShaderNodeNewGeometry'); P=geo.outputs['Position']
    n1=q.noise(P,130,3,.7); n2=q.noise(P,22,3); L=KIND[kind][0]; vn=q.m('MULTIPLY_ADD',q.m('SUBTRACT',us.outputs[1],.5),BOX/L,.5,clamp=True); age=q.m('SUBTRACT',T,q.attr('t0')); down=q.m('SUBTRACT',age,q.m('MULTIPLY',vn,2.8),clamp=True)
    edge=q.ss(q.m('ADD',q.m('MULTIPLY',sp.outputs[2],.1),q.m('ADD',q.m('MULTIPLY',q.m('SUBTRACT',n2,.5),.007),q.m('MULTIPLY',q.m('SUBTRACT',n1,.5),.005))),.0012,-.0016)
    w=q.m('MULTIPLY',q.attr('wet'),q.m('EXPONENT',q.m('MULTIPLY',q.m('MAXIMUM',age,0.),q.attr('rate')))); mix=q.m('ADD',q.m('MULTIPLY',t.outputs[1],.55),q.m('ADD',q.m('MULTIPLY',n2,.55),q.m('MULTIPLY',n1,.40)))
    film=q.ss(q.m('ADD',mix,w),1.05,1.55); dark=q.m('MULTIPLY',q.m('POWER',w,.6),q.ss(q.m('ADD',mix,q.m('MULTIPLY',w,1.6)),.75,1.75)); vis=q.m('MULTIPLY',edge,down)
    clear=q.n('ShaderNodeBsdfTransparent'); dk=q.n('ShaderNodeBsdfTransparent'); dk.inputs[0].default_value=(.36,.35,.34,1); gl=q.n('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.11; bp=q.n('ShaderNodeBump'); bp.inputs['Strength'].default_value=1; bp.inputs['Distance'].default_value=1; q.L.new(q.m('MULTIPLY',q.m('ADD',film,q.m('MULTIPLY',n1,.6)),.00035),bp.inputs['Height']); q.L.new(bp.outputs[0],gl.inputs['Normal']); fr=q.n('ShaderNodeFresnel'); fr.inputs['IOR'].default_value=1.333
    s=q.mix(q.m('MULTIPLY',vis,dark),clear.outputs[0],dk.outputs[0]); s=q.mix(q.m('MULTIPLY',q.m('MULTIPLY',vis,film),fr.outputs[0]),s,gl.outputs[0]); out=q.n('ShaderNodeOutputMaterial'); q.L.new(s,out.inputs[0]); return m
def _build_prints():
    for kind in sorted({f['kind'] for f in FEET}):
        F=[f for f in FEET if f['kind']==kind and (f['pool'] is None or f['part']) and f['w']>.04]
        if not F: continue
        vs=[];uv=[];A=[[],[],[]]; b=BOX/2
        for i,f in enumerate(F):
            c,s=math.cos(f['a']),math.sin(f['a'])
            for a,e in((-1,-1),(1,-1),(1,1),(-1,1)): lx=a*b*.45*f['side']; ly=e*b*.96; vs.append((f['x']+lx*c-ly*s,f['y']+lx*s+ly*c,.0022+.00004*(i%20))); uv+=[.5+a*.45*.5,.5+e*.96*.5]
            for k,v in enumerate((f['f'],f['w'],-1/(f['dry']*_fps()))): A[k]+=[v]*4
        o=_obj('water16_prints_'+kind,vs,[(i*4,i*4+1,i*4+2,i*4+3) for i in range(len(F))],[_print_material(kind)],False); o.data.uv_layers.new(name='UVMap').data.foreach_set('uv',uv); o.visible_shadow=False; o.visible_diffuse=False
        for n,v in zip(('t0','wet','rate'),A): o.data.attributes.new(n,'FLOAT','POINT').data.foreach_set('value',v)

def _drop_material():
    m=D.materials.new('water16_drop'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=.0; b.inputs['Transmission Weight'].default_value=1; b.inputs['IOR'].default_value=1.333; b.inputs['Base Color'].default_value=(.97,.99,1,1); return m
def _sheet_material():
    """render script"""
    m,q=_mat('water16_sheet'); T=_time(q); age=q.m('SUBTRACT',T,q.attr('t0')); life=q.m('MULTIPLY',q.attr('life'),_fps()); x=q.m('DIVIDE',age,life,clamp=True); geo=q.n('ShaderNodeNewGeometry'); s=q.attr('s'); n=q.noise(q.attr('para','Vector'),3.2,3,.6)
    tear=q.ss(q.m('ADD',n,q.m('MULTIPLY',q.m('SUBTRACT',1.,q.m('MULTIPLY',x,q.m('MULTIPLY_ADD',s,.35,.75))),.62)),.56,.62); bp=q.n('ShaderNodeBump'); bp.inputs['Distance'].default_value=.0035; q.L.new(q.noise(geo.outputs['Position'],170,2),bp.inputs['Height']); gl=q.n('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.03; q.L.new(bp.outputs[0],gl.inputs['Normal'])
    lw=q.n('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.22; q.L.new(bp.outputs[0],lw.inputs['Normal']); tr=q.n('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.93,.95,.95,1); c=q.n('ShaderNodeBsdfTransparent'); w=q.mix(q.m('MULTIPLY_ADD',lw.outputs['Fresnel'],.95,.05),tr.outputs[0],gl.outputs[0]); out=q.n('ShaderNodeOutputMaterial'); q.L.new(q.mix(tear,c.outputs[0],w),out.inputs[0]); return m
def _ballistic(o,drops):
    """render script"""
    g=D.node_groups.new(o.name,'GeometryNodeTree'); g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry'); q=_N(g); I=q.n('NodeGroupInput').outputs[0]; O=q.n('NodeGroupOutput')
    def at(n,t): x=q.n('GeometryNodeInputNamedAttribute',data_type=t); x.inputs[0].default_value=n; return x.outputs[0]
    age=q.m('DIVIDE',q.m('SUBTRACT',q.n('GeometryNodeInputSceneTime').outputs['Frame'],at('t0','FLOAT')),_fps()); dead=q.m('MAXIMUM',q.m('LESS_THAN',age,0.),q.m('GREATER_THAN',age,at('life','FLOAT')))
    dl=q.n('GeometryNodeDeleteGeometry',domain='POINT'); q.L.new(I,dl.inputs[0]); q.L.new(dead,dl.inputs[1]); vel=at('vel','FLOAT_VECTOR'); off=q.v('ADD',q.v('SCALE',vel,age),q.xyz(0.,0.,q.m('MULTIPLY',q.m('MULTIPLY',age,age),-G/2))); now=q.v('ADD',vel,q.xyz(0.,0.,q.m('MULTIPLY',age,-G)))
    st=q.n('GeometryNodeStoreNamedAttribute',data_type='FLOAT_VECTOR',domain='POINT'); q.L.new(dl.outputs[0],st.inputs[0]); st.inputs['Name'].default_value='velocity'; q.L.new(now,st.inputs['Value']); sp=q.n('GeometryNodeSetPosition'); q.L.new(st.outputs[0],sp.inputs['Geometry']); q.L.new(off,sp.inputs['Offset']); last=sp.outputs[0]
    if not drops:
        s2=q.n('GeometryNodeSetPosition'); px=q.n('ShaderNodeSeparateXYZ'); q.L.new(q.n('GeometryNodeInputPosition').outputs[0],px.inputs[0]); q.L.new(last,s2.inputs['Geometry']); q.L.new(q.xyz(px.outputs[0],px.outputs[1],q.m('MAXIMUM',px.outputs[2],.0035)),s2.inputs['Position']); last=s2.outputs[0]
    else:
        ic=q.n('GeometryNodeMeshIcoSphere'); ic.inputs['Radius'].default_value=1; ic.inputs['Subdivisions'].default_value=3; al=q.n('FunctionNodeAlignRotationToVector',axis='Z'); q.L.new(at('velocity','FLOAT_VECTOR'),al.inputs['Vector']); rad=at('rad','FLOAT'); wob=q.m('MULTIPLY',q.m('SINE',q.m('MULTIPLY_ADD',age,150.,q.m('MULTIPLY',rad,9e4))),q.m('MULTIPLY',q.m('EXPONENT',q.m('MULTIPLY',age,-7.)),.28))
        ip=q.n('GeometryNodeInstanceOnPoints'); q.L.new(last,ip.inputs['Points']); q.L.new(ic.outputs[0],ip.inputs['Instance']); q.L.new(al.outputs[0],ip.inputs['Rotation']); a=q.m('MULTIPLY',rad,q.m('MULTIPLY_ADD',wob,-.5,1.)); q.L.new(q.xyz(a,a,q.m('MULTIPLY',rad,q.m('ADD',wob,1.))),ip.inputs['Scale']); rl=q.n('GeometryNodeRealizeInstances'); q.L.new(ip.outputs[0],rl.inputs[0]); ss=q.n('GeometryNodeSetShadeSmooth'); q.L.new(rl.outputs[0],ss.inputs[0]); mt=q.n('GeometryNodeSetMaterial'); mt.inputs['Material'].default_value=o.data.materials[0]; q.L.new(ss.outputs[0],mt.inputs[0]); last=mt.outputs[0]
    q.L.new(last,O.inputs[0]); o.modifiers.new('water16','NODES').node_group=g; o.visible_diffuse=False; o.visible_shadow=False
def _build_spray():
    if DROPS:
        o=_obj('water16_drops',[d[0] for d in DROPS],[],[_drop_material()],False); at=o.data.attributes
        at.new('vel','FLOAT_VECTOR','POINT').data.foreach_set('vector',[c for d in DROPS for c in d[1]])
        for n,i in(('t0',2),('life',3),('rad',4)): at.new(n,'FLOAT','POINT').data.foreach_set('value',[d[i] for d in DROPS])
        _ballistic(o,True)
    if SHEETS:
        vs=[];fs=[];vel=[];A={k:[] for k in('t0','life','s')}; para=[]
        for x,y,z,r0,U,reach,f,life,lobes in SHEETS:
            na,ns=96,9; b=len(vs)
            for j in range(ns):
                s=j/(ns-1)
                for i in range(na):
                    a=2*pi*i/na; c,k=math.cos(a),math.sin(a); R=1+(max(.3,reach(a))-1)*s; up=U*s**.75*R; out=U*(.34+.22*s*s)*(.6+.4*R)
                    vs.append((x+r0*c,y+r0*k,z)); vel.append((out*c,out*k,up)); A['t0'].append(f); A['life'].append(life); A['s'].append(s); para.append((c*2+b*.01,k*2,s*1.5))
            fs+=[(b+j*na+i,b+j*na+(i+1)%na,b+(j+1)*na+(i+1)%na,b+(j+1)*na+i) for j in range(ns-1) for i in range(na)]
        o=_obj('water16_sheets',vs,fs,[_sheet_material()]); at=o.data.attributes; at.new('vel','FLOAT_VECTOR','POINT').data.foreach_set('vector',[c for v in vel for c in v]); at.new('para','FLOAT_VECTOR','POINT').data.foreach_set('vector',[c for v in para for c in v])
        for n,v in A.items(): at.new(n,'FLOAT','POINT').data.foreach_set('value',v)
        _ballistic(o,False)
    for x,y,z,F,rad in DRIPS:
        vs=[];n=16
        for j in range(12):
            t=j/11; q=t*pi; w=math.sin(q)*(1-.45*(1-t)**1.0*(t<.5))*rad*(.55+.45*t); vs+=[(w*math.cos(2*pi*i/n),w*math.sin(2*pi*i/n),-t*rad*2.5) for i in range(n)]
        o=_obj('water16_pendant',vs,[(j*n+i,(j+1)*n+i,(j+1)*n+(i+1)%n,j*n+(i+1)%n) for j in range(11) for i in range(n)],[D.materials.get('water16_drop')]); o.location=(x,y,z); ks=[]; prev=F[0]-60
        for f in F:
            g=max(4,min(45,f-prev-1)); ks+=[(f-g+g*t,(.25+.75*t**.5,.25+.75*t**.5,.10+.90*t**1.6)) for t in(0,.25,.5,.75,.92)]+[(f-.5,(.92,.92,1.18)),(f,(.3,.3,.12))]; prev=f
        _keys(o,'scale',ks,'LINEAR'); o.visible_shadow=False

def _wave_at(p,ev,x,y,f):
    """render script"""
    _,tb=table(p.mean); h=gx=gy=0.
    for ex,ey,ef,c,a in ev:
        r=math.hypot(x-ex,y-ey); j=int(round((f-ef)*SUB)); i=r/DR
        if j<0 or j>=NT or i>=NR-2: continue
        k=int(i); u=i-k; H,S=tb[c]; h+=a*(H[j,k]*(1-u)+H[j,k+1]*u); s=a*(S[j,k]*(1-u)+S[j,k+1]*u)
        if r>1e-6: gx+=s*(x-ex)/r; gy+=s*(y-ey)/r
    return h,gx,gy
def _float_mats():
    if D.materials.get('water16_petal'): return [D.materials['water16_'+n] for n in('scale','ice','petal')]
    out=[]
    for n,col,ro,tw,sp in(('scale',(.62,.66,.66,1),.16,.35,.8),('ice',(.93,.97,1,1),.16,.92,.5),('petal',(.80,.76,.68,1),.42,0,.4)):
        m=D.materials.new('water16_'+n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=col; b.inputs['Roughness'].default_value=ro; b.inputs['Transmission Weight'].default_value=tw; b.inputs['IOR'].default_value=1.31 if n=='ice' else 1.45; q=_N(m.node_tree); tc=q.n('ShaderNodeTexCoord'); g=q.n('ShaderNodeSeparateXYZ'); q.L.new(tc.outputs['Generated'],g.inputs[0])
        bp=q.n('ShaderNodeBump'); bp.inputs['Distance'].default_value=.001; q.L.new(bp.outputs[0],b.inputs['Normal'])
        if n=='scale':
            d=q.v('LENGTH',q.v('SUBTRACT',tc.outputs['Generated'],(.5,.2,.5)),out=1); q.L.new(q.m('SINE',q.m('MULTIPLY',d,95.)),bp.inputs['Height']); bp.inputs['Strength'].default_value=.25; b.inputs['Thin Film Thickness'].default_value=330
        elif n=='ice': q.L.new(q.noise(tc.outputs['Object'],160,3),bp.inputs['Height']); bp.inputs['Strength'].default_value=.6
        else:
            v=q.noise(q.v('MULTIPLY',tc.outputs['Generated'],(26,2.2,1)),1.,3); q.L.new(v,bp.inputs['Height']); bp.inputs['Strength'].default_value=.4; r=q.v('LENGTH',q.v('MULTIPLY',q.v('SUBTRACT',tc.outputs['Generated'],(.5,.5,.5)),(1,1,0)),out=1); q.L.new(q.rgb(q.ss(q.m('ADD',r,q.m('MULTIPLY',v,.18)),.44,.66),col,(.30,.17,.07,1)),b.inputs['Base Color']); b.inputs['Subsurface Weight'].default_value=.35; b.inputs['Subsurface Radius'].default_value=(.004,.003,.002)
        out.append(m)
    return out
def _build_floats(p):
    kw=p.kw; S=bpy.context.scene; r=random.Random(f'float{kw["seed"]}'); M=_float_mats() if kw['scales'] or kw['ice'] or kw['petals'] else None; big=[e for e in p.ev if e[3]>0 or abs(e[4])>.0008]; used=[]
    J,I=np.nonzero(p.d>.0011)
    if not len(J): return
    for t,n in enumerate((kw['scales'],kw['ice'],kw['petals'])):
        for k in range(n):
            sz=(r.uniform(.0035,.0065),min(.016,.006*math.exp(r.gauss(.25,.45))),r.uniform(.014,.021))[t]
            for _ in range(60):
                q=r.randrange(len(J)); x,y=p.x0+I[q]*p.dx,p.y0+J[q]*p.dx
                if t<2 and used and r.random()<.45: a=r.choice(used); x,y=a[0]+r.gauss(0,.05),a[1]+r.gauss(0,.05)
                if p.at(x,y)>.0009 and all(math.hypot(x-a[0],y-a[1])>(sz+a[2])*.85 for a in used): break
            else: continue
            used.append((x,y,sz)); vs=[];fs=[]
            if t==1:
                import bmesh; bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=3,radius=1); sd=r.uniform(0,99); e=(r.uniform(.7,1.2),r.uniform(.6,1),r.uniform(.45,.7)); cut=[(V((r.gauss(0,1),r.gauss(0,1),r.gauss(0,1))).normalized(),r.uniform(.55,.85)) for _ in range(9)]
                for v in bm.verts:
                    c=v.co.copy()
                    for nn,dd in cut:
                        q=c.dot(nn)-dd
                        if q>0: c-=nn*q*.93
                    c*=1+.10*noise.noise(c*2+V((sd,0,0))); vs.append((c.x*sz*e[0],c.y*sz*e[1],c.z*sz*e[2]+sz*.02))
                fs=[[v.index for v in f.verts] for f in bm.faces]; bm.free()
            else:
                nr,na=7,28; cur=r.uniform(.10,.35) if t==0 else r.uniform(.25,.6); w1=r.uniform(0,6)
                for j in range(nr+1):
                    for i in range(na):
                        a=2*pi*i/na; q=j/nr; rad=sz*(1+.05*math.sin(3*a+w1)) if t==0 else sz*(1+.16*math.sin(a)-.10*math.cos(2*a)+.05*math.sin(5*a+w1)); xx,yy=q*rad*math.cos(a),q*rad*math.sin(a)*(1. if t==0 else 1.12); vs.append((xx,yy,.0006+cur*(xx*xx*.5+yy*yy)/sz*(1+.5*math.sin(2*a+w1))+(.0012*q*q*math.sin(4*a+w1) if t==2 else 0)))
                fs=[(j*na+i,(j+1)*na+i,(j+1)*na+(i+1)%na,j*na+(i+1)%na) for j in range(nr) for i in range(na)]
            o=_obj('water16_'+('scale','ice','petal')[t],vs,fs,[M[t]]); yaw=r.uniform(0,6.28); dv=(r.gauss(0,.00005),r.gauss(0,.00005)); px,py=x,y; L=[];R=[]; vx=vy=vr=0.
            for f in range(S.frame_start-1,S.frame_end+2):
                live=[e for e in big if 0<=f-e[2]<60]; h,gx,gy=_wave_at(p,live,px,py,f) if live else(0.,0.,0.); damp=min(1.,.012/max(sz,.001))**.5
                vx=vx*.90-gx*.0042; vy=vy*.90-gy*.0042; vr=vr*.95+(gx-gy)*.006; nx,ny=px+vx+dv[0],py+vy+dv[1]
                if p.at(nx,ny)>.0007: px,py=nx,ny
                else: vx=vy=0; dv=(0,0)
                yaw+=vr; L.append((f,(px,py,p.z+h*damp))); R.append((f,(gy*damp*1.0,-gx*damp*1.0,yaw)))
            ch=lambda s:[s[0]]+[s[i] for i in range(1,len(s)-1) if max(abs(a-b)+abs(a-c) for a,b,c in zip(s[i][1],s[i-1][1],s[i+1][1]))>2e-4]+[s[-1]]
            o.rotation_mode='ZYX' if False else 'XYZ'; _keys(o,'location',ch(L),'LINEAR'); _keys(o,'rotation_euler',ch(R),'LINEAR')
def finish():
    """render script"""
    global _done
    if _done: raise RuntimeError('water16.finish() was already called')
    _done=True; _resolve()
    for p in POOLS: _build_pool(p); _build_floats(p)
    _build_prints(); _build_spray(); bpy.context.view_layer.update()
    print('WATER16',len(POOLS),'sheets',len(EV),'events',len(FEET),'prints',len(DROPS),'drops')
