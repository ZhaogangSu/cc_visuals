"""render script"""
import bpy, os, sys, math, json, random
import numpy as np
from mathutils import Vector as V, Matrix, Quaternion
H=os.path.dirname(os.path.abspath(__file__)); TEX=os.path.join(H,'tex'); L,W=.156,.066; TH=.0001; pi=math.pi
KINDS=('旧','旧双筋','新','纸带','旧纸带','散开','便条')

def _link(o,parent=None,col=None):
    (col or bpy.context.scene.collection).objects.link(o)
    if parent: o.parent=parent
    return o
def _empty(n,col=None): o=bpy.data.objects.new(n,None); o.empty_display_size=.05; return _link(o,None,col)
def _mesh(name,vs,qs,uv=None,mats=(),mi=None,attr=None,smooth=True):
    """render script"""
    vs=np.asarray(vs,np.float32); qs=np.asarray(qs,np.int32); me=bpy.data.meshes.new(name); M=len(qs)
    me.vertices.add(len(vs)); me.vertices.foreach_set('co',vs.ravel()); me.loops.add(M*4); me.loops.foreach_set('vertex_index',qs.ravel()); me.polygons.add(M); me.polygons.foreach_set('loop_start',np.arange(M,dtype=np.int32)*4)
    me.update(calc_edges=True)
    if uv is not None: u=me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv',np.asarray(uv,np.float32)[qs.ravel()].ravel())
    for k,a in (attr or {}).items(): me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',np.asarray(a,np.float32))
    for m in mats: me.materials.append(m)
    if mi is not None: me.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
    me.polygons.foreach_set('use_smooth',np.full(M,smooth)); me.update(); return me
class _Acc:
    def __init__(s): s.v=[]; s.q=[]; s.u=[]; s.m=[]; s.a=[]; s.n=0
    def add(s,v,q,u,m,a): v=np.asarray(v).reshape(-1,3); s.v.append(v); s.q.append(np.asarray(q).reshape(-1,4)+s.n); s.u.append(np.asarray(u).reshape(-1,2)); s.m.append(np.full(len(s.q[-1]),m)); s.a.append(np.asarray(a).reshape(-1,2)*np.ones((len(v),1))); s.n+=len(v)
    def mesh(s,name,mats): a=np.concatenate(s.a); return _mesh(name,np.concatenate(s.v),np.concatenate(s.q),np.concatenate(s.u),mats,np.concatenate(s.m),{'sid':a[:,0],'edge':a[:,1]})
def _gridq(nx,ny): i,j=np.meshgrid(np.arange(nx),np.arange(ny),indexing='ij'); a=i*(ny+1)+j; return np.stack([a,a+ny+1,a+ny+2,a+1],-1)
def _perim(nx,ny): I=lambda i,j:i*(ny+1)+j; return np.array([I(i,0) for i in range(nx)]+[I(nx,j) for j in range(ny)]+[I(i,ny) for i in range(nx,0,-1)]+[I(0,j) for j in range(ny,0,-1)])
def _sins(r,n,lo,hi): a=r.uniform(0,2*pi,n); k=2*pi/np.exp(r.uniform(math.log(lo),math.log(hi),n)); return k*np.cos(a),k*np.sin(a),r.uniform(0,2*pi,n)
def _smooth(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)

class _G:
    def __init__(s,name):
        s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.N=s.t.nodes; s.L=s.t.links; s.b=next(n for n in s.N if n.type=='BSDF_PRINCIPLED'); s.p=s.b.inputs; s.out=next(n for n in s.N if n.type=='OUTPUT_MATERIAL'); s.b.name='LOOK'
    def n(s,t,**k):
        x=s.N.new('ShaderNode'+t)
        for a,v in k.items(): setattr(x,a,v)
        return x
    def put(s,i,v):
        if hasattr(v,'links'): s.L.new(v,i)
        elif v is not None: i.default_value=v if not isinstance(v,tuple) or len(v)!=3 or i.type=='VECTOR' else (*v,1)
    def ma(s,op,a,b=None,c=None,cl=False):
        x=s.n('Math',operation=op,use_clamp=cl)
        for i,v in enumerate((a,b,c)): s.put(x.inputs[i],v) if v is not None else None
        return x.outputs[0]
    def mix(s,f,a,b,mode='MIX'): x=s.n('Mix',data_type='RGBA',blend_type=mode); s.put(x.inputs[0],f); s.put(x.inputs[6],a); s.put(x.inputs[7],b); return x.outputs[2]
    def ramp(s,x,a,b,c=0.,d=1.): m=s.n('MapRange',interpolation_type='SMOOTHSTEP'); [s.put(m.inputs[i],v) for i,v in enumerate((x,a,b,c,d))]; return m.outputs[0]
    def noise(s,v,sc,det=4,ro=.55,dist=0.): x=s.n('TexNoise'); s.put(x.inputs['Vector'],v); x.inputs['Scale'].default_value=sc; x.inputs['Detail'].default_value=det; x.inputs['Roughness'].default_value=ro; x.inputs['Distortion'].default_value=dist; return x.outputs[0]
    def map(s,v,loc=(0,0,0),sc=(1,1,1)): x=s.n('Mapping'); s.put(x.inputs[0],v); s.put(x.inputs['Location'],loc); s.put(x.inputs['Scale'],sc); return x.outputs[0]
    def comb(s,x,y,z=0.): c=s.n('CombineXYZ'); [s.put(c.inputs[i],v) for i,v in enumerate((x,y,z))]; return c.outputs[0]
    def img(s,f,v,data=False):
        p=os.path.join(TEX,f); i=bpy.data.images.load(p,check_existing=True); i.colorspace_settings.name='Non-Color' if data else 'sRGB'; x=s.n('TexImage',image=i,extension='EXTEND' if not data else 'MIRROR'); s.put(x.inputs[0],v); return x.outputs[0]
    def bump(s,h,st,d,nr=None): x=s.n('Bump'); s.put(x.inputs['Height'],h); x.inputs['Strength'].default_value=st; x.inputs['Distance'].default_value=d; s.put(x.inputs['Normal'],nr) if nr else None; return x.outputs[0]
    def at(s,n): return s.n('Attribute',attribute_name=n).outputs['Fac']
def _mat(name,fn):
    m=bpy.data.materials.get(name)
    if m: return m
    g=_G(name); fn(g); return g.m
def _paper(age,single=False):
    """render script"""
    def fn(g):
        uv=g.n('UVMap').outputs[0]; sp=g.n('SeparateXYZ'); g.put(sp.inputs[0],uv); u,v=sp.outputs[0],sp.outputs[1]; sid=g.at('sid'); ed=g.at('edge'); oi=g.n('ObjectInfo').outputs['Random']; back=g.n('NewGeometry').outputs['Backfacing']
        F=g.img('cash_front.jpg',uv); B=g.img('cash_back.jpg',g.comb(g.ma('SUBTRACT',1,u),v)); face=g.mix(back,F,B)

        rr=g.ma('FRACT',g.ma('ADD',g.ma('MULTIPLY',sid,7.31),g.ma('MULTIPLY',oi,3.7))); fl=g.ma('SUBTRACT',g.ma('MULTIPLY',g.ma('GREATER_THAN',rr,.5),2),1); fv=g.ma('SUBTRACT',g.ma('MULTIPLY',g.ma('GREATER_THAN',g.ma('FRACT',g.ma('MULTIPLY',rr,2)),.5),2),1)
        wv=g.comb(g.ma('ADD',g.ma('MULTIPLY',g.ma('SUBTRACT',u,.5),fl),.5),g.ma('ADD',g.ma('MULTIPLY',g.ma('SUBTRACT',v,.5),fv),.5)); ws=g.n('SeparateColor'); g.put(ws.inputs[0],g.img('cash_wear.jpg',wv,True)); ht,dirt,rub=ws.outputs
        big=g.noise(g.comb(g.ma('ADD',u,g.ma('MULTIPLY',rr,9)),g.ma('ADD',g.ma('MULTIPLY',v,.42),g.ma('MULTIPLY',oi,17))),3.2,5,.6)
        c=face
        if age>.05: c=g.mix(g.ma('MULTIPLY',rub,.52*age),c,(.50,.49,.40)); c=g.mix(.26*age,c,(.33,.295,.185)); d=g.ma('MULTIPLY',g.ma('ADD',dirt,g.ma('MULTIPLY',g.ma('SUBTRACT',big,.42),.9)),1.05*age,cl=True); c=g.mix(d,c,(.115,.092,.055))

        e=g.mix(sid,(.46,.455,.37),(.70,.68,.57)) if age<.3 else g.mix(sid,(.30,.27,.18),(.72,.67,.51)); fib=g.noise(g.comb(g.ma('MULTIPLY',u,60),g.ma('MULTIPLY',v,26),g.ma('MULTIPLY',sid,99)),6,3,.7); e=g.mix(g.ma('MULTIPLY',g.ramp(fib,.45,.72),.25+.35*age),e,(.10,.085,.052)); e=g.mix(g.ma('MULTIPLY',g.ramp(big,.48,.70),.6*age),e,(.085,.068,.040)); c=g.mix(ed,c,e)
        hs=g.n('HueSaturation'); g.put(hs.inputs['Color'],c); g.put(hs.inputs['Value'],g.ma('ADD',.80,g.ma('ADD',g.ma('MULTIPLY',oi,.22),g.ma('MULTIPLY',sid,.16)))); g.put(hs.inputs['Hue'],g.ma('ADD',.488,g.ma('MULTIPLY',oi,.022))); g.put(hs.inputs['Saturation'],g.ma('ADD',.80,g.ma('MULTIPLY',rr,.3))); c=hs.outputs[0]
        g.put(g.p['Base Color'],c); g.put(g.p['Roughness'],g.ma('ADD',.56 if age<.3 else .66,g.ma('MULTIPLY',g.ma('SUBTRACT',big,.5),-.35))); g.p['Specular IOR Level'].default_value=.32; g.p['Sheen Weight'].default_value=.10*age; g.p['Sheen Roughness'].default_value=.6
        pf=g.noise(g.comb(g.ma('MULTIPLY',u,156),g.ma('MULTIPLY',v,66),sid),1.6,3,.7); nr=g.bump(pf,.16,.00012)
        if age>.05: nr=g.bump(ht,.55*age,.0011,nr)
        nr_=g.n('Mix',data_type='VECTOR'); g.put(nr_.inputs[0],ed); g.put(nr_.inputs[4],nr); g.put(nr_.inputs[5],g.n('NewGeometry').outputs['Normal']); g.put(g.p['Normal'],nr_.outputs[1])
        if single:
            t=g.n('BsdfTranslucent'); g.put(t.inputs[0],g.mix(.5,c,g.mix(1.,F,B,'MULTIPLY'))); g.put(t.inputs['Normal'],nr); x=g.n('MixShader'); x.inputs[0].default_value=.24; g.L.new(g.b.outputs[0],x.inputs[1]); g.L.new(t.outputs[0],x.inputs[2]); g.L.new(x.outputs[0],g.out.inputs[0])
    return _mat(f'灰绿钞_{int(age*100)}{"单" if single else ""}',fn)
def _band(i=0):
    A,B=(((.36,.20,.085),(.19,.088,.032)),((.30,.050,.030),(.16,.035,.022)),((.15,.19,.10),(.085,.095,.045)))[i%3]
    def fn(g):
        uv=g.n('UVMap').outputs[0]; a=g.noise(g.map(uv,sc=(1,2.2,1)),.10,4,.6); cr=g.noise(g.map(uv,sc=(2.6,1.1,1)),1.,3,.6,.5); cr=g.ma('MULTIPLY',g.ramp(cr,.60,.70),g.ramp(a,.36,.58)); fine=g.noise(g.map(uv,sc=(9,2,1)),1.2,3,.7); bl=g.noise(g.map(uv,sc=(1,6,1)),.5,4,.7)
        c=g.mix(g.ramp(a,.35,.66),A,B); c=g.mix(g.ma('MULTIPLY',g.ramp(bl,.50,.72),.55),c,(.42,.34,.23)); c=g.mix(g.ma('MULTIPLY',cr,.88),c,(.040,.022,.011)); g.put(g.p['Base Color'],c); g.put(g.p['Roughness'],g.ma('ADD',.46,g.ma('MULTIPLY',g.ramp(bl,.4,.7),.32))); g.p['Specular IOR Level'].default_value=.4; g.p['Subsurface Weight'].default_value=.12; g.p['Subsurface Radius'].default_value=(.0012,.0006,.0003); g.p['Subsurface Scale'].default_value=1.
        g.put(g.p['Normal'],g.bump(g.ma('SUBTRACT',g.ma('MULTIPLY',fine,.25),cr),.8,.00035))
    return _mat(f'旧橡皮筋{i%3}',fn)
def _flat(name,tex,rough=.72,old=.4):
    def fn(g):
        uv=g.n('UVMap').outputs[0]; c=g.img(tex,uv); n=g.noise(uv,7,5,.62); oi=g.n('ObjectInfo').outputs['Random']; c=g.mix(g.ma('MULTIPLY',g.ramp(n,.45,.75),old),c,(.19,.14,.075)); c=g.mix(g.at('edge'),c,(.42,.38,.28)); g.put(g.p['Base Color'],c); g.p['Roughness'].default_value=rough; g.p['Specular IOR Level'].default_value=.3; f=g.noise(g.map(uv,sc=(3,1,1)),160,3,.7); g.put(g.p['Normal'],g.bump(g.ma('ADD',g.ma('MULTIPLY',f,.2),g.noise(uv,9,3,.5)),.35,.0007))
    return _mat(name,fn)

def _hull(P):
    P=sorted(map(tuple,P));
    def half(Q):
        o=[]
        for p in Q:
            while len(o)>1 and (o[-1][0]-o[-2][0])*(p[1]-o[-2][1])-(o[-1][1]-o[-2][1])*(p[0]-o[-2][0])<=0: o.pop()
            o.append(p)
        return o[:-1]
    return np.array(half(P)+half(P[::-1]))
def _loop(P,off,n,sm=3):
    """render script"""
    Q=np.vstack([P,P[:1]]); s=np.r_[0,np.cumsum(np.hypot(*np.diff(Q,axis=0).T))]; t=np.linspace(0,s[-1],n,endpoint=False); R=np.stack([np.interp(t,s,Q[:,0]),np.interp(t,s,Q[:,1])],1)
    tn=np.roll(R,-1,0)-np.roll(R,1,0); N=np.stack([tn[:,1],-tn[:,0]],1); N/=np.linalg.norm(N,axis=1)[:,None]+1e-12
    for _ in range(sm): N=(N+np.roll(N,1,0)+np.roll(N,-1,0)); N/=np.linalg.norm(N,axis=1)[:,None]
    return R+N*off,N,t*1000
def _sweep(acc,C,Nn,X,s,w,h,mat,k=10,roll=None):
    """render script"""
    n=len(C); a=np.linspace(0,2*pi,k,endpoint=False)+pi/k; cx=np.sign(np.cos(a))*np.abs(np.cos(a))**.45*w/2; cy=np.sign(np.sin(a))*np.abs(np.sin(a))**.6*h/2
    if roll is None: roll=np.zeros(n)
    A=X*np.cos(roll)[:,None]+Nn*np.sin(roll)[:,None]; B=Nn*np.cos(roll)[:,None]-X*np.sin(roll)[:,None]
    v=C[:,None]+A[:,None]*cx[None,:,None]+B[:,None]*cy[None,:,None]; v=np.concatenate([v,v[:1]]); u=np.stack(np.broadcast_arrays(np.r_[s,s[-1]+s[1]-s[0]][:,None],np.arange(k)[None]/k*2*(w+h)*1000),-1)
    i,j=np.meshgrid(np.arange(n),np.arange(k),indexing='ij'); q=np.stack([i*k+j,(i+1)*k+j,(i+1)*k+(j+1)%k,i*k+(j+1)%k],-1); acc.add(v,q,u,mat,(0,0))

def _stack(kind,seed,lod):
    r=np.random.RandomState((abs(sum(ord(c)*(i*31+7) for i,c in enumerate(kind)))+seed*7919)%2**31); n=100; new=kind in('新','纸带'); age=.06 if new else .85; fan=kind=='散开'
    old=not new; T=(.0116 if new else r.uniform(.0142,.0172)); nx,ny=((64,28) if lod else (36,16)); st=2 if lod else 1
    if fan: nx,ny=(40,18) if lod else (28,12)

    e=lambda m:(lambda t:np.sin(t*pi/2*.86)/math.sin(pi/2*.86))(np.linspace(-1,1,m+1)); gx=e(nx)*L/2; gy=e(ny)*W/2; X,Y=np.meshgrid(gx,gy,indexing='ij'); xn=X/(L/2); yn=Y/(W/2)

    two=kind=='旧双筋'; strap=kind in('纸带','旧纸带'); bs=[] if fan else ([r.uniform(-.047,-.036),r.uniform(.036,.047)] if two else [r.uniform(-.006,.006)] if strap else [r.uniform(-.012,.012) if kind!='便条' else -.022+r.uniform(-.004,.004)])
    slant=[r.uniform(-.05,.05)*(0 if strap else 1) for _ in bs]

    Tt=T*(1+(.03 if new else .12)*np.cos(yn*pi/2)**2-(.02 if new else .10)*np.abs(yn)**4+(0 if new else .09)*_smooth(.2,1,np.abs(xn)))
    pack=n*TH*1.03
    for b,s in zip(bs,slant):
        d=np.abs(X-b-s*Y); wv=.017 if strap else .0035; g=np.exp(-(np.maximum(0,d-(.013 if strap else .0008))/wv)**2)*.72+.28*np.exp(-d/.016); k=(.10 if strap else .30) if old else .05; Tt=Tt*(1-g*(k+(.0 if strap else .16 if old else .05)*np.abs(yn)**5))
    Tt=np.maximum(Tt,pack*1.02); gap=Tt-n*TH
    kk=np.arange(n)[:,None,None]; ph=r.uniform(0,2*pi,(3,n,1,1)); base=r.gamma(.55 if old else 1.2,1.,(n,1,1))+.12; w=base*np.ones((1,nx+1,ny+1))
    for q,(lo,hi,a) in enumerate(((.05,.12,.55),(.018,.04,.35),(.012,.02,.2))): ax,ay,_=_sins(r,n,lo,hi); w*=1+a*np.sin(ax[:,None,None]*X+ay[:,None,None]*Y+ph[q])
    ei=_smooth(.75,1,np.maximum(np.abs(xn),np.abs(yn))); w*=1+ei*(r.uniform(-.7,1.6,(n,1,1)))
    w/=w.sum(0); G=w*gap; Z=np.cumsum(TH+G,0)-G

    curl=np.zeros_like(X); cs=[]
    if old:
        for sx in(-1,1):
            for sy in(-1,1): a=r.uniform(0,.0050)*(r.rand()<.7); d=np.maximum(0,(xn*sx-.62)/.38)*np.maximum(0,(yn*sy+.1)/1.1); curl+=a*d**1.6; cs.append(a)
        curl+=r.uniform(-.0003,.0022)*np.maximum(0,(xn*r.choice([-1,1])-.4)/.6)**2
    lift=(np.arange(n)/(n-1))[:,None,None]**2.6; Z=Z+curl*lift

    bow=r.uniform(-.0022,.0030) if old else r.uniform(-.0006,.0006); Wp=bow*xn**2+(r.uniform(-.0012,.0012) if old else 0)*xn*yn
    if old:
        ax,ay,p0=_sins(r,5,.022,.07); Wp=Wp+sum(.00016*np.sin(ax[i]*X+ay[i]*Y+p0[i]) for i in range(5)); Wp-=.0007*np.exp(-(X/.0025)**2)*r.choice([0,1])
    Z=Z-Tt/2+Wp;

    sg=(.00065,.00055,.0045) if old else (.00012,.0001,.0006)
    if fan: sg=(.0045,.003,.045)
    dx,dy=r.normal(0,sg[0],n),r.normal(0,sg[1],n); an=r.normal(0,sg[2],n)
    if old and not fan: j=r.choice(n,5,False); dx[j]+=r.uniform(-.0035,.0035,5); dy[j]+=r.uniform(-.0022,.0022,5)
    if old: t=np.linspace(-1,1,n); dx+=r.uniform(-.0012,.0012)*t; dy+=r.uniform(-.0008,.0008)*t
    if fan: t=np.linspace(-.5,.5,n); a0=r.uniform(.028,.045)*r.choice([-1,1]); dx+=a0*t*np.abs(t*2)**.4; dy+=r.uniform(-.016,.016)*t; an+=r.uniform(.12,.30)*t
    sid=r.rand(n); acc=_Acc(); q=_gridq(nx,ny); I,J=np.meshgrid(np.arange(nx),np.arange(ny),indexing='ij'); rim=(I<st)|(I>=nx-st)|(J<st)|(J>=ny-st); per=_perim(nx,ny); P=len(per); U=np.stack([xn/2+.5,yn/2+.5],-1).reshape(-1,2)
    xs,ys=X.ravel(),Y.ravel(); used=np.zeros((nx+1)*(ny+1),bool); used[q[rim].ravel()]=True; ri=np.where(used)[0]; mp=np.zeros(len(xs),int); mp[ri]=np.arange(len(ri)); qr=mp[q[rim]]; top=[]; al=[]
    corner=np.array([(0,0),(nx,0),(nx,ny),(0,ny)])
    for k in range(n):
        full=fan or k>=n-(3 if lod else 2) or k<2; z=Z[k].ravel(); x=xs*(1+r.normal(0,.0008 if old else .0001)); y=ys*(1+r.normal(0,.0015 if old else .0002))
        if old:
            for c in range(4):
                R_=r.uniform(.0008,.0032) if r.rand()>.05 else r.uniform(.005,.010); sx,sy=(1 if corner[c][0] else -1),(1 if corner[c][1] else -1); cxx,cyy=sx*(L/2-R_),sy*(W/2-R_); ax_,ay_=(x-cxx)*sx,(y-cyy)*sy; m=(ax_>0)&(ay_>0); d=np.hypot(ax_,ay_)+1e-9; f=np.minimum(1,R_/d); x=np.where(m,cxx+sx*ax_*f,x); y=np.where(m,cyy+sy*ay_*f,y)
            t=np.maximum(np.abs(xn),0).ravel(); ins=.00013*np.sin(xs*900+k*2.1)+.00016*np.sin(xs*310+k*5.); y=y-np.where(np.abs(yn.ravel())>.999,np.sign(y)*np.abs(ins),0); x=x-np.where(t>.999,np.sign(x)*np.abs(.0002*np.sin(ys*700+k*3)),0)
            if r.rand()<.10: xx=r.uniform(-.07,.07); sy=r.choice([-1,1]); y-=sy*r.uniform(.001,.0035)*np.exp(-((xs-xx)/.0016)**2)*(yn.ravel()*sy>.999)
        c,s=math.cos(an[k]),math.sin(an[k]); px,py=x*c-y*s+dx[k],x*s+y*c+dy[k]
        v=np.stack([px,py,z],1); al.append(v)
        if k==n-1: top=v
        if full: acc.add(v,q,U,0,(sid[k],0))
        else: acc.add(v[ri],qr,U[ri],0,(sid[k],0))
        ev=np.concatenate([v[per],v[per]-[0,0,TH]]); a=np.arange(P); b=(a+1)%P; acc.add(ev,np.stack([a,a+P,b+P,b],1),np.concatenate([U[per],U[per]]),0,(sid[k],1))
    return dict(acc=acc,Z=Z,al=np.array(al),X=X,Y=Y,gx=gx,gy=gy,bs=bs,slant=slant,strap=strap,fan=fan,r=r,age=age,top=top,nx=nx,ny=ny,new=new,cs=cs)
def _bil(S,F,x,y):
    i=np.clip(np.searchsorted(S['gx'],x)-1,0,S['nx']-1); j=np.clip(np.searchsorted(S['gy'],y)-1,0,S['ny']-1); a=np.clip((x-S['gx'][i])/(S['gx'][i+1]-S['gx'][i]),0,1); b=np.clip((y-S['gy'][j])/(S['gy'][j+1]-S['gy'][j]),0,1); return (F[i,j]*(1-a)+F[i+1,j]*a)*(1-b)+(F[i,j+1]*(1-a)+F[i+1,j+1]*a)*b
def _bundle_mesh(kind,seed,lod):
    nm=f'钱_{kind}_{seed}_{lod}'; me=bpy.data.meshes.get(nm)
    if me: return me
    S=_stack(kind,seed,lod); acc,r=S['acc'],S['r']; ZT=S['Z'][-1]; ZB=S['Z'][0]-TH; hi=np.maximum(ZT,(S['Z'].max(0))); cols=[_paper(S['age'])]; slipz=None
    if kind=='便条':
        nx,ny=30,18; sl,sw=.094,.0545; a=r.uniform(-.10,.10); ox,oy=.012,r.uniform(-.003,.003); u,v=np.meshgrid(np.linspace(0,1,nx+1),np.linspace(0,1,ny+1),indexing='ij'); X=(u-.5)*sl; Y=(v-.5)*sw; Y=Y+np.where(u>.999,0,0); tr=.0009*np.sin(v*31)+.0006*np.sin(v*77); X=X+tr*(u<.001); c,s=math.cos(a),math.sin(a); px,py=X*c-Y*s+ox,X*s+Y*c+oy; z=_bil(S,ZT,px,py)+.0003; d=np.abs(px-S['bs'][0]); z=z+.0045*_smooth(.03,.075,d)**1.5+.0012*_smooth(.004,.02,d)*(1+.6*np.sin(px*90+py*60)); P=np.stack([px,py,z],-1).reshape(-1,3); q=_gridq(nx,ny); UV=np.stack([u,v],-1).reshape(-1,2); m=len(cols); cols.append(_flat(f'便条纸{seed%2}',f'cash_slip{seed%2}.jpg')); acc.add(P,q,UV,m,(.5,0)); pe=_perim(nx,ny); n=len(pe); i=np.arange(n); j=(i+1)%n; acc.add(np.concatenate([P[pe],P[pe]-[0,0,.00012]]),np.stack([i,i+n,j+n,j],1),np.concatenate([UV[pe]]*2),m,(.5,1)); slipz=(px,py,z)

    for bi,(b,sl) in enumerate(zip(S['bs'],S['slant'])):
        al=S['al']; ys=np.linspace(-W/2,W/2,40); nn=220
        near=np.abs(al[:,:,0]-b-sl*al[:,:,1])<(.013 if S['strap'] else .003); Q=al[near][:,1:]; Q=np.vstack([Q,Q-[0,TH]])
        if S['strap']:
            H_=_hull(Q); C,N,s=_loop(H_,.00012,nn,4); m=len(cols); cols.append(_flat('纸带新' if S['new'] else '纸带旧','cash_strap.jpg',.7,.15 if S['new'] else .75))

            st=np.argmin(C[:,1]+np.abs(C[:,0]-.012)*.3); ii=(np.arange(nn+34)+st)%nn; lay=np.r_[np.zeros(nn),np.full(34,.00016)]; lay[nn-6:nn]=np.linspace(0,.00016,6); C=C[ii]+N[ii]*lay[:,None]; N=N[ii]; s=np.r_[0,np.cumsum(np.hypot(*np.diff(C,axis=0).T))]*1000
            k=9; ww=np.linspace(-.5,.5,k); sk=r.uniform(-.006,.006); Vv=np.stack([np.broadcast_to(b+ww[None]*.030+sk*np.linspace(-.1,.1,len(C))[:,None],(len(C),k)),*(np.broadcast_to((C[:,q]+0)[:,None],(len(C),k)) for q in(0,1))],-1).copy()
            Vv[...,1]+=N[:,0,None]*.00025*np.abs(ww*2)**6*(1 if not S['new'] else .3)*(1+np.sin(s*.5)[:,None]); Vv[...,2]+=N[:,1,None]*.00025*np.abs(ww*2)**6*(1+np.sin(s*.5)[:,None])
            UV=np.stack(np.broadcast_arrays((s/175)[:,None],ww[None]+.5),-1); acc.add(Vv,_gridq(len(C)-1,k-1),UV,m,(.5,0))
            for e_ in(0,k-1): P=Vv[:,e_]; n=len(P)-1; i=np.arange(n); Pn=np.concatenate([P,P-np.stack([N[:,0]*0,N[:,0],N[:,1]],1)*.00012]); acc.add(Pn,np.stack([i,i+n+1,i+n+2,i+1],1),np.zeros((len(Pn),2)),m,(.5,1))
            continue
        wd=r.uniform(.0024,.0034); th=r.uniform(.0009,.0011); m=len(cols); cols.append(_band([0,0,1,0,2,0][(seed+bi)%6]))
        turns=1 if (S['new'] or len(S['bs'])>1) else 2; prev=None
        for tn in range(turns):
            sll=sl+(0 if tn==0 else r.choice([-1,1])*r.uniform(.05,.11)); b2=b+(0 if tn==0 else r.uniform(-.0015,.0015)); near=np.abs(al[:,:,0]-b2)<.0045; Q=al[near][:,1:]; Q=np.vstack([Q,Q-[0,TH]])
            if slipz: ms=np.abs(slipz[0]-b2)<.004; Q=np.vstack([Q,np.stack([slipz[1][ms],slipz[2][ms]],1)])
            H_=_hull(Q); C,N,s=_loop(H_,th/2*.55,nn,3); cx=b2+sll*C[:,0]*np.sign(N[:,1]+1e-9)*np.minimum(1,np.abs(N[:,1])*1.5)+.0005*np.sin(s*.11+tn*2)
            f=np.ones(20)/20; cx=np.convolve(np.r_[cx[-10:],cx,cx[:9]],f,'valid')
            if prev is not None: up=np.exp(-((cx-prev)/(wd*1.05))**4)*th*.92; up=np.convolve(np.r_[up[-4:],up,up[:4]],np.ones(9)/9,'valid'); C=C+N*up[:,None]
            prev=cx; Cc=np.stack([cx,C[:,0],C[:,1]],1); tg=np.roll(Cc,-1,0)-np.roll(Cc,1,0); tg/=np.linalg.norm(tg,axis=1)[:,None]; N3=np.stack([0*cx,N[:,0],N[:,1]],1); X3=np.cross(N3,tg); X3/=np.linalg.norm(X3,axis=1)[:,None]
            wv=wd*(1+.10*np.sin(s*.13+tn)); _sweep(acc,Cc,N3,X3,s+tn*170,wd,th,m,12 if lod else 8,roll=.10*np.sin(s*.07+tn*3))
    lo=min(v[:,2].min() for v in acc.v)
    for v in acc.v: v[:,2]-=lo
    if not S['new'] and not S['fan'] and kind!='便条' and seed%2==0: _dogear(acc,S,r,lo)
    return acc.mesh(nm,cols)
def _dogear(acc,S,r,lo):
    """render script"""
    n3=[i for i,(a,m) in enumerate(zip(acc.a,acc.m)) if m[0]==0]; it=n3[-2]; ie=n3[-1]; F=acc.v[it].reshape(S['nx']+1,S['ny']+1,3); nx,ny=130,56

    gx,gy=S['gx'],S['gy']; fx=np.linspace(-L/2,L/2,nx+1); fy=np.linspace(-W/2,W/2,ny+1); X,Y=np.meshgrid(fx,fy,indexing='ij'); P=np.stack([_bil(S,F[...,k],X,Y) for k in range(3)],-1)
    sx,sy=r.choice([-1,1]),r.choice([-1,1]); a=r.uniform(.6,1.0); nr=np.array([sx*math.cos(a),sy*math.sin(a)]); size=r.uniform(.009,.017); c0=nr@np.array([sx*L/2,sy*W/2])-size; d=X*nr[0]+Y*nr[1]-c0; R_=.0011; full=r.uniform(2.90,3.10); t=np.clip(d/R_,0,full); s=np.maximum(0,d-R_*full)
    along=R_*np.sin(t)+s*np.cos(full); up=R_*(1-np.cos(t))+s*math.sin(full); m=d>0; dl=np.where(m,along-d,0);
    x2,y2=X+nr[0]*dl,Y+nr[1]*dl; Q=np.stack([_bil(S,F[...,k],np.where(m,X-nr[0]*np.maximum(0,d),X),np.where(m,Y-nr[1]*np.maximum(0,d),Y)) for k in range(3)],-1); P=np.where(m[...,None],Q+np.stack([nr[0]*along,nr[1]*along,up*1.],-1),P)

    m2=d>R_*pi/2; zb=_bil(S,F[...,2],x2,y2); P[...,2]=np.where(m2,np.maximum(P[...,2],zb+.0004),P[...,2])
    P=P.reshape(-1,3); U=np.stack([X/L+.5,Y/W+.5],-1).reshape(-1,2); sid=acc.a[it][0,0]; o=acc

    V_,Q_,U_,M_,A_=o.v,o.q,o.u,o.m,o.a; off=np.cumsum([0]+[len(v) for v in V_]); parts=[(V_[i],Q_[i]-off[i],U_[i],M_[i][0],A_[i]) for i in range(len(V_)) if i not in(it,ie)]
    pe=_perim(nx,ny); k=len(pe); i=np.arange(k); j=(i+1)%k; parts+=[(P,_gridq(nx,ny).reshape(-1,4),U,0,(sid,0)),(np.concatenate([P[pe],P[pe]-[0,0,TH*.8]]),np.stack([i,i+k,j+k,j],1),np.concatenate([U[pe]]*2),0,(sid,1))]
    o.__init__(); [o.add(*p) for p in parts]
def bundle(kind='旧',seed=0,lod=1,parent=None,col=None,name=None):
    o=_link(bpy.data.objects.new(name or f'钱捆_{kind}',_bundle_mesh(kind,seed,lod)),parent,col); return o

POOL=(('旧',0),('旧',1),('旧',2),('旧',3),('旧双筋',0),('旧双筋',1),('旧纸带',0),('便条',0)); PW=(5,5,5,5,4,4,1,1)
CRATE=(.476,.376,.240)
SHAPES={'筐满':dict(box=CRATE,n=96),'筐半':dict(box=CRATE,n=46),'筐冒尖':dict(box=CRATE,n=128),'筐底':dict(box=CRATE,n=16),'地堆小':dict(n=44,pen=(.30,.24)),'地堆中':dict(n=120,pen=(.42,.34)),'地堆大':dict(n=200,pen=(.56,.42)),'墙角':dict(n=150,pen=(.50,.40),walls=1),'码放':dict(n=60,neat=(4,3)),'码放小':dict(n=18,neat=(2,2))}
def shapes(): return sorted(f[10:-5] for f in os.listdir(TEX) if f.startswith('cash_pile_') and f.endswith('.json'))
_HP={}
def _hullpts(kind,seed,lod=0,soft=True):
    """render script"""
    if (kind,seed,soft) in _HP: return _HP[kind,seed,soft]
    me=_bundle_mesh(kind,seed,lod); v=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',v); v=v.reshape(-1,3).copy()
    if soft: a,b=np.percentile(v[:,2],(1.,97.)); v[:,2]=np.clip(v[:,2],a+.0003,b); a,b=np.percentile(v[:,1],(.4,99.6)); v[:,1]=np.clip(v[:,1],a,b); a,b=np.percentile(v[:,0],(.4,99.6)); v[:,0]=np.clip(v[:,0],a,b)
    i=np.arange(260)+.5; ph=np.arccos(1-2*i/260); t=pi*(1+5**.5)*i; d=np.stack([np.cos(t)*np.sin(ph)/2.4,np.sin(t)*np.sin(ph),np.cos(ph)*2.5],1); idx=np.unique([int(np.argmax(v@k)) for k in d]); _HP[kind,seed,soft]=v[idx]; return v[idx]
def _hullmesh(pts,name='碰撞壳'):
    import bmesh
    b=bmesh.new(); [b.verts.new(p) for p in pts]; bmesh.ops.convex_hull(b,input=b.verts); [b.verts.remove(v) for v in [v for v in b.verts if not v.link_faces]]; me=bpy.data.meshes.new(name); b.to_mesh(me); b.free(); return me
def solve(shape,seed=0):
    """render script"""
    import time; T0=time.time(); d=SHAPES[shape]; r=np.random.RandomState(seed*131+sum(map(ord,shape))); S=10.; n=d['n']; sc=bpy.context.scene
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    sc.gravity=(0,0,-9.81*S*.6); sc.render.fps=60; bpy.ops.rigidbody.world_add(); w=sc.rigidbody_world; w.substeps_per_frame=7 if n>160 else 12; w.solver_iterations=40; w.point_cache.frame_end=6000; w.use_split_impulse=False
    shells={}
    for k in POOL: p=_hullpts(*k)*S; c=(p.max(0)+p.min(0))/2; shells[k]=(_hullmesh(p-c),c/S)
    def body(o,typ,shp,fr=.62,mass=1.):
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o; bpy.ops.rigidbody.object_add(type=typ); b=o.rigid_body; b.collision_shape=shp; b.friction=fr; b.restitution=0; b.use_margin=True; b.collision_margin=.002; b.mass=mass
        if typ=='ACTIVE': b.linear_damping=.12; b.angular_damping=.25; b.use_deactivation=False
    def slab(x0,x1,y0,y1,z0,z1): bpy.ops.mesh.primitive_cube_add(size=1,location=((x0+x1)/2*S,(y0+y1)/2*S,(z0+z1)/2*S)); o=bpy.context.object; o.scale=((x1-x0)*S,(y1-y0)*S,(z1-z0)*S); bpy.ops.object.transform_apply(location=False,scale=True,rotation=False); body(o,'PASSIVE','BOX',.70 if d.get('pen') and z1<=0 else .45); return o
    slab(-3,3,-3,3,-.3,0); hi=[]; B=d.get('box')
    if B:
        for z0,z1 in((-.01,B[2]),(B[2],2.6)):
            a,b=B[0]/2,B[1]/2; e=0. if z0<0 else .0; q=[slab(a+e,a+.25,-b-.25,b+.25,z0,z1),slab(-a-.25,-a-e,-b-.25,b+.25,z0,z1),slab(-a,a,b+e,b+.25,z0,z1),slab(-a,a,-b-.25,-b-e,z0,z1)]; hi+=q if z0>0 else []
    pen=d.get('pen'); wc=(pen[0]/2,-pen[1]/2) if d.get('walls') else (0,0)
    if pen:
        a,b=pen[0]/2,pen[1]/2; cx,cy=wc; hi=[slab(cx+a,cx+a+.25,cy-b-.25,cy+b+.25,-.01,4),slab(cx-a-.25,cx-a,cy-b-.25,cy+b+.25,-.01,4),slab(cx-a,cx+a,cy+b,cy+b+.25,-.01,4),slab(cx-a,cx+a,cy-b-.25,cy-b,-.01,4)]
        if d.get('walls'): hi=[hi[0],hi[3]]
    items=[]; tops=[]; pr=np.array(PW)/sum(PW); z=.05
    for i in range(n):
        k=POOL[r.choice(len(POOL),p=pr)]; o=_link(bpy.data.objects.new('体',shells[k][0]))
        if d.get('neat'):
            a,b=d['neat']; c=i%(a*b); lay=i//(a*b); x=(c%a-(a-1)/2)*.170+r.normal(0,.0028); y=(c//a-(b-1)/2)*.0765+r.normal(0,.002); z=.014+lay*.0265; e=(0,0,r.normal(0,.030)+pi*r.randint(2))
        else:
            q_=B or pen; sx,sy=q_[0]/2-.088,q_[1]/2-.088; x,y=wc[0]+r.uniform(-sx,sx),wc[1]+r.uniform(-sy,sy)
            e=(r.normal(0,.24),r.normal(0,.14),r.uniform(0,2*pi)); hz=.083*abs(math.sin(e[1]))+.036*abs(math.sin(e[0]))+.0135; z=max([hz+.003]+[t+hz+.002 for a,b,t in tops if math.hypot(a-x,b-y)<.176]); tops.append((x,y,z+hz)); e=(e[0]+pi*r.randint(2),e[1],e[2])
        o.location=(x*S,y*S,(z)*S); o.rotation_euler=e; body(o,'ACTIVE','CONVEX_HULL',.80 if d.get('pen') else .62); items.append([k,o])
    def run(a,b):
        for f in range(a,b): sc.frame_set(f)
        dg=bpy.context.evaluated_depsgraph_get(); return [np.array(o.evaluated_get(dg).matrix_world) for _,o in items]

    fall=int(60*(2*z*S/(9.81*S*.6))**.5); N1=fall+(170 if not d.get('neat') else 60); run(1,N1)
    if hi:
        for h in hi: h.rigid_body.kinematic=True; h.keyframe_insert('location',frame=N1); v=h.location.copy(); v.z=0; v-=V((wc[0]*S,wc[1]*S,0)); v.normalize(); h.location+=v*14; h.keyframe_insert('location',frame=N1+150); _linear(h)
    N1+=100 if hi else 0; m0=run(N1-100 if hi else N1,N1+200)

    for _,o in items: o.rigid_body.linear_damping=.6; o.rigid_body.angular_damping=.8
    m1=run(N1+200,N1+290); m2=run(N1+290,N1+320); out=[]; mv=[]; fe=N1+320
    for _ in range(25):
        if max(np.abs(a-b)[:3,3].max() for a,b in zip(m1,m2))<.0006*S: break
        m1=m2; m2=run(fe,fe+30); fe+=30
    for (k,o),a,b in zip(items,m1,m2):
        M=b.copy(); M[:3,3]/=S; c=shells[k][1]; R3=M[:3,:3]; t=M[:3,3]-R3@c; P=_hullpts(*k)@R3.T+t
        if B and (P[:,2].min()<-.02 or np.abs(P[:,0]).max()>B[0]/2+.075 or np.abs(P[:,1]).max()>B[1]/2+.075 or (P[:,2].max()<B[2] and (np.abs(P[:,0]).max()>B[0]/2+.004 or np.abs(P[:,1]).max()>B[1]/2+.004))): continue
        if P[:,2].min()<-.01: continue
        q=Matrix(M[:3,:3].tolist()).to_quaternion(); out.append([k[0],k[1],*[round(float(v),5) for v in (*t,*q)]]); mv.append(np.abs(a-b)[:3,3].max()/S*1000)
    A=np.concatenate([_hullpts(k,s)@np.array(Quaternion(q[3:]).to_matrix()).T+q[:3] for k,s,*q in out]); J=dict(shape=shape,seed=seed,box=B,walls=bool(d.get('walls')),lo=A.min(0).round(4).tolist(),hi=A.max(0).round(4).tolist(),items=out)
    json.dump(J,open(f'{TEX}/cash_pile_{shape}_{seed}.json','w'),ensure_ascii=False,separators=(',',':')); print(f'{shape}_{seed}: 倒 {n} 留 {len(out)}，最后半秒最多动 {max(mv):.2f} 毫米，范围 {J["lo"]} {J["hi"]}，{time.time()-T0:.0f} 秒')
def _pick(shape,seed):
    fs=[f[10:-5].rsplit('_',1) for f in os.listdir(TEX) if f.startswith('cash_pile_') and f.endswith('.json')]
    if isinstance(shape,str):
        s=sorted(int(b) for a,b in fs if a==shape)
        if not s: raise KeyError(f'没有解过 {shape}；有的：{shapes()}；要新的先 /opt/t01/bl -P cash.py -- solve {shape} {seed}')
        return f'{shape}_{s[seed%len(s)]}'
    best=[]
    for a,b in fs:
        J=json.load(open(f'{TEX}/cash_pile_{a}_{b}.json')); lo,hi=J['lo'],J['hi']; D=(hi[0]-lo[0],hi[1]-lo[1],hi[2])
        if D[0]<=shape[0] and D[1]<=shape[1] and D[2]<=shape[2]*1.35: best.append((len(J['items']),f'{a}_{b}'))
    if not best: raise KeyError(f'没有放得进 {shape} 的；有的：{shapes()}')
    best.sort(); top=[x for x in best if x[0]>=best[-1][0]*.85]; return top[seed%len(top)][1]
def pile(shape='筐满',seed=0,lod=0,notes=0,leaves=0,mud=0,col=None,hide=()):
    J=json.load(open(f'{TEX}/cash_pile_{_pick(shape,seed)}.json')); root=_empty('钱堆_'+J['shape'],col); r=random.Random(seed*7+1); ob=[]
    for i,(k,s,*q) in enumerate(J['items']):
        if i in hide: continue
        o=bundle(k,s,lod,root,col); o.location=q[:3]; o.rotation_mode='QUATERNION'; o.rotation_quaternion=q[3:]; ob.append(o)
    root['top']=J['hi'][2]; root['n']=len(ob); lo,hi=J['lo'],J['hi']; c=((lo[0]+hi[0])/2,(lo[1]+hi[1])/2); ar=((hi[0]-lo[0])*.55,(hi[1]-lo[1])*.5)
    if notes or leaves or mud:
        g=_ground(ob,local=True)
        if leaves:
            for i in range(leaves): o=leaf(seed+i*3+1,on=g,at=(c[0]+r.uniform(-.5,.5)*ar[0]*.8,c[1]+r.uniform(-.5,.5)*ar[1]*.8),rz=r.uniform(0,6.28),col=col); o.parent=root; g.append(o)
            g=_ground(ob+[o for o in g if hasattr(o,'type')],local=True)
        if notes: x=loose(notes,area=ar,on=g,seed=seed+5,center=c,col=col); x.parent=root
        if mud: x=globals()['mud'](mud,area=ar,on=g,seed=seed+9,center=c,col=col); x.parent=root
    return root

class _Gr(list): pass
def _ground(objs,local=False):
    """render script"""
    from mathutils.bvhtree import BVHTree
    if isinstance(objs,_Gr): return objs
    if not local: bpy.context.view_layer.update()
    vs=[]; fs=[]; n=0; todo=[]
    for o in objs:
        todo+= [o]+list(o.children_recursive) if not local else [o]
    for o in todo:
        if o.type!='MESH': continue
        M=o.matrix_basis if local else o.matrix_world
        if o.data.name.startswith('钱_'):
            k,s=o.data.name.split('_')[1:3]; me=_hullmesh(_hullpts(k,int(s),int(o.data.name.split('_')[3][0]),False)); tmp=True
        else: me=o.data; tmp=False
        A=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',A); A=A.reshape(-1,3)@np.array(M.to_3x3()).T+np.array(M.translation); vs+=A.tolist(); fs+=[[v+n for v in p.vertices] for p in me.polygons]; n+=len(A)
        if tmp: bpy.data.meshes.remove(me)
    g=_Gr(); g.bvh=BVHTree.FromPolygons(vs,fs) if fs else None; return g
def _hgt(g,X,Y,base=0.):
    if g is None or g.bvh is None: return np.full(X.shape,base)
    z=np.full(X.size,base)
    for i,(x,y) in enumerate(zip(X.ravel(),Y.ravel())):
        p=g.bvh.ray_cast(V((x,y,5)),V((0,0,-1)))[0]
        if p: z[i]=max(base,p.z)
    return z.reshape(X.shape)
def _settle(r,h,own,X,Y,kmax=6.,smax=.75):
    """render script"""
    hf,of,x,y=(q.ravel() for q in(h,own,X,Y)); best=None; mu=np.zeros(4); sg=np.array([.25,.25,2.5,1.6])
    for it in range(11):
        q=mu+r.normal(0,1,(60,4))*sg; q[0]=mu; q[:,:2]=np.clip(q[:,:2],-smax,smax); q[:,2]=np.clip(q[:,2],-kmax,kmax)
        S=of+q[:,:1]*x+q[:,1:2]*y+q[:,2:3]*(x*np.cos(q[:,3:])+y*np.sin(q[:,3:]))**2; c=(hf-S).max(1); E=c+S.mean(1)+.00004*q[:,2]**2+.004*(q[:,0]**2+q[:,1]**2); i=int(np.argmin(E))
        if best is None or E[i]<best[0]: best=(E[i],(S[i]+c[i]).reshape(h.shape),q[i]); mu=q[i]
        sg=sg*.74
    return best[1]+.00025,best[2][:2]
def _own(r,X,Y,strong=1.):
    """render script"""
    xn,yn=X/(L/2),Y/(W/2); f=r.uniform(.02,.11)*r.choice([-1,1,1])*strong; z=f*np.sqrt(X**2+.0012**2)+r.uniform(-.003,.006)*strong*np.abs(xn)**2.4+r.uniform(-.0015,.0045)*strong*yn**2+r.uniform(-.003,.003)*strong*xn*yn
    for lo,hi,a in((.05,.10,.0008),(.018,.035,.00028),(.009,.016,.00010)):
        ax,ay,p=_sins(r,4,lo,hi); z=z+sum(a*strong*(np.sin(ax[i]*X+ay[i]*Y+p[i])) for i in range(4))
    sx,sy=r.choice([-1,1],2); return z+r.uniform(0,.010)*strong*np.maximum(0,(xn*sx-.6)/.4+ (yn*sy-.2)/.8-.9)**1.7
def _sheet(name,P,sid,mat,nx,ny,U=None):
    pe=_perim(nx,ny); n=len(pe); i=np.arange(n); j=(i+1)%n; m=len(P); u,v=np.meshgrid(np.linspace(0,1,nx+1),np.linspace(0,1,ny+1),indexing='ij'); U=np.stack([u,v],-1).reshape(-1,2) if U is None else U
    vs=np.concatenate([P,P[pe],P[pe]-[0,0,TH]]); q=np.concatenate([_gridq(nx,ny).reshape(-1,4),np.stack([i,i+n,j+n,j],1)+m]); return _mesh(name,vs,q,np.concatenate([U,U[pe],U[pe]]),(mat,),None,{'sid':np.full(len(vs),sid),'edge':np.r_[np.zeros(m),np.ones(2*n)]})
def _outline(r,X,Y):
    """render script"""
    X,Y=X.copy(),Y.copy(); xn,yn=X/(L/2),Y/(W/2)
    for sx in(-1,1):
        for sy in(-1,1): R_=r.uniform(.001,.0035); ax,ay=X*sx-(L/2-R_),Y*sy-(W/2-R_); m=(ax>0)&(ay>0); f=np.minimum(1,R_/(np.hypot(ax,ay)+1e-9)); X=np.where(m,sx*(L/2-R_+ax*f),X); Y=np.where(m,sy*(W/2-R_+ay*f),Y)
    e=np.abs(yn)>.999; Y=np.where(e,Y-np.sign(Y)*np.abs(.00022*np.sin(X*700+r.uniform(0,6))),Y)
    if r.rand()<.35: a=r.uniform(-.06,.06); s=r.choice([-1,1]); Y=Y-s*r.uniform(.001,.004)*np.exp(-((X-a)/.002)**2)*(yn*s>.999)
    return X,Y
def loose(n=20,area=(.4,.3),on=None,seed=0,center=(0,0),age=.85,z=0.,curl=1.,col=None,stack=True):
    """render script"""
    root=_empty('散钞',col); r=np.random.RandomState(seed+77); nx,ny=44,18; X0,Y0=np.meshgrid(np.linspace(-L/2,L/2,nx+1),np.linspace(-W/2,W/2,ny+1),indexing='ij'); g=_ground(on) if on is not None else None; H0=[]; mat=_paper(age,True); lib=[]
    for i in range(n):
        x,y,a=center[0]+r.normal(0,.30)*area[0],center[1]+r.normal(0,.30)*area[1],r.uniform(0,2*pi); c,s=math.cos(a),math.sin(a); X,Y=_outline(r,X0,Y0); own=_own(r,X0,Y0,curl); fl=r.rand()<.4
        gx=gy=0.;
        for p in range(2):
            u=np.array([gx,gy]); G2=gx*gx+gy*gy; k=(1/math.sqrt(1+G2)-1)/G2 if G2>1e-6 else 0; pr=X*gx+Y*gy; Xs,Ys=X+pr*gx*k,Y+pr*gy*k; wx,wy=x+Xs*c-Ys*s,y+Xs*s+Ys*c
            h=_hgt(g,wx,wy,z) if g is not None else np.full(wx.shape,z)
            if stack:
                for (xx,yy,cc,ss,Zz) in H0:
                    lx=(wx-xx)*cc+(wy-yy)*ss; ly=-(wx-xx)*ss+(wy-yy)*cc; m=(np.abs(lx)<L/2+.002)&(np.abs(ly)<W/2+.002)
                    if m.any(): ii=np.clip(np.rint((lx/L+.5)*nx).astype(int),0,nx); jj=np.clip(np.rint((ly/W+.5)*ny).astype(int),0,ny); h=np.where(m,np.maximum(h,Zz[ii,jj]+.0005),h)
            if h.max()-h.min()>.0002: Z,(gx,gy)=_settle(r,h,own,X0,Y0)
            else: Z=h+own-own.min()+.0002; break
        H0.append((x,y,c,s,Z)); P=np.stack([Xs,Ys,Z],-1).reshape(-1,3);
        if fl: U=np.stack([1-(X0/L+.5),Y0/W+.5],-1).reshape(-1,2)
        me=_sheet('散钞',P,r.rand(),mat,nx,ny,U if fl else None)
        if fl: me.flip_normals()
        o=_link(bpy.data.objects.new('散钞',me),root,col); o.location=(x,y,0); o.rotation_euler.z=a
    return root

_KEYS=('弯长','弯长缩','弯短','弯短缩','拧','荷叶','软')
def note(seed=0,age=.85,curl=.45,col=None):
    r=np.random.RandomState(seed+501); nx,ny=60,26; X0,Y0=np.meshgrid(np.linspace(-L/2,L/2,nx+1),np.linspace(-W/2,W/2,ny+1),indexing='ij'); X,Y=_outline(r,X0,Y0); own=_own(r,X0,Y0,curl); own-=own.min(); me=_sheet('钞票',np.stack([X,Y,own],-1).reshape(-1,3),.37,_paper(age,True),nx,ny); o=_link(bpy.data.objects.new('钞票',me),None,col)
    pe=_perim(nx,ny); al=lambda F:np.concatenate([F.reshape(-1,3),F.reshape(-1,3)[pe],F.reshape(-1,3)[pe]]); xn,yn=X0/(L/2),Y0/(W/2); O_=0*X; B=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',B); o.shape_key_add(name='Basis'); a,b=.010,.005; a2,b2=L/2,W/2
    ax,ay,p=_sins(r,4,.030,.060); soft=sum(np.sin(ax[i]*X+ay[i]*Y+p[i]) for i in range(4))*.0007
    D={'弯长':(O_,O_,a*xn**2-a/3),'弯长缩':(-(2/3)*a*a*X0**3/a2**4,O_,O_),'弯短':(O_,O_,b*yn**2-b/3),'弯短缩':(O_,-(2/3)*b*b*Y0**3/b2**4,O_),'拧':(O_,O_,.008*xn*yn),'荷叶':(O_,O_,.004*np.sin(xn*4.4+.6)*yn*np.abs(yn)),'软':(O_,O_,soft)}
    for k,d in D.items(): s=o.shape_key_add(name=k,from_mix=False); s.slider_min=-10; s.slider_max=10; s.value=0; s.data.foreach_set('co',(B.reshape(-1,3)+al(np.stack(d,-1))).astype(np.float32).ravel())
    return o
def _setkeys(o,v):
    K=o.data.shape_keys.key_blocks
    for k in v: K[k].value=v[k]
def flutter(o,f0,f1,end=None,floor=0.,rz=None,flips=None,amp=46,hz=None,out=None,slide=.035,sway=None,settle=14,seed=0,fps=None,hold=True):
    """render script"""
    assert o.parent is None,'flutter 的票不要有父物体'
    fps=fps or bpy.context.scene.render.fps; r=np.random.RandomState(seed+9); bpy.context.view_layer.update(); M0=o.matrix_world.copy(); p0=np.array(M0.translation); q0=M0.to_quaternion(); T=(f1-f0)/fps; Hh=p0[2]-floor; assert T>.1 and Hh>.005,'时间或高度不够'
    if flips is None: flips=1 if T>.9 and Hh>.12 else 0
    hz=hz or max(1.,min(2.3,round(T*1.75*2)/2/T)); e0=q0.to_matrix(); yaw0=math.atan2(e0[1][0],e0[0][0]); up0=1 if e0[2][2]>=-.05 else -1
    yaw1=rz if rz is not None else yaw0+r.uniform(.5,1.0)*r.choice([-1,1]);
    if rz is not None:
        while yaw1-yaw0>pi/2*1.2: yaw1-=pi
        while yaw1-yaw0<-pi/2*1.2: yaw1+=pi
    ym=yaw0*.5+yaw1*.5; sd=np.array([-math.sin(ym),math.cos(ym),0]);
    v0=np.array(out if out is not None else tuple(sd*(.10 if (end is None or np.dot(np.array([*end,0])-p0*[1,1,0],sd)>0) else -.10)),float); sg=1 if v0@sd>=0 else -1
    sway=sway if sway is not None else min(1,Hh/.5+.4); A=math.radians(amp)*min(1,Hh/.45+.45); tf=.52; tw=min(.34,.30*T); w=2*pi*hz; end_ph=w*T
    def ang(t):
        u=min(1,t/T); env=_smooth(0,.16,u)*(1-_smooth(.80,1.0,u)); a=A*env*(math.sin(w*t-.35)+.13*math.sin(2*w*t+1.1)); a+=flips*pi*_smooth(tf-tw/T/2*max(1,flips),tf+tw/T/2*max(1,flips),u); return -sg*a+sg*.085*_smooth(.86,1.,u)
    dt=1/240; Nn=int(round(T/dt))
    def sim(Cn,keep=False):
        p=np.zeros(3); v=v0.copy(); tr=[]
        for i in range(Nn):
            t=i*dt; th=ang(t); n=np.cross(sd,(0,0,0))+np.array([0,0,math.cos(th)])-sd*math.sin(th); vn=v@n; h=max(0,1+p[2]/Hh); ge=1+1.6*math.exp(-h*Hh/.018); a=np.array([0,0,-9.81])-Cn*ge*vn*abs(vn)*n-Cn*.35*vn*n-.9*(v-vn*n)
            lim=np.linalg.norm(a); a=a if lim<400 else a*400/lim; v=v+a*dt; p=p+v*dt
            if keep: tr.append((p.copy(),v.copy(),n))
        return tr if keep else p[2]
    a,b=math.log(.02),math.log(4000.)
    for _ in range(34):
        c=(a+b)/2
        if sim(math.exp(c))<-(Hh-.003): a=c
        else: b=c
    tr=sim(math.exp((a+b)/2),True); fz=tr[-1][0][2]; kz=(Hh-.003)/-fz if fz<-1e-3 else 1
    P=np.array([t[0] for t in tr]); Vv=np.array([t[1] for t in tr]); Nr=np.array([t[2] for t in tr]); lat=(P@sd)*sway; oth=P-np.outer(P@sd,sd); P=oth+np.outer(lat,sd); P[:,2]*=kz
    vl=Vv[-1]@sd; dr=np.sign(vl) if abs(vl)>.02 else sg; slv=sd*dr*slide; land=p0+P[-1]
    if end is not None: tgt=np.array([end[0],end[1],0])-slv; corr=np.array([tgt[0]-land[0],tgt[1]-land[1],0]); u=np.linspace(0,1,Nn); P=P+np.outer(u*u*(3-2*u)*.6+u*.4,corr); land=p0+P[-1]
    me=o.data; kb=me.shape_keys.key_blocks; get=lambda k:(lambda A:(kb[k].data.foreach_get('co',A),A.reshape(-1,3).astype(float))[1])(np.empty(len(me.vertices)*3,np.float32)); B=get('Basis'); D={k:get(k)-B for k in _KEYS}; K0={k:kb[k].value for k in _KEYS}; o.rotation_mode='QUATERNION'
    base_flip=Quaternion((1,0,0),0 if up0>0 else pi); LP={k:K0[k] for k in _KEYS}; lastq=q0; path=[]; rest=f1+settle; vnl=0; F0=max(1,f0-1); tail=np.random.RandomState(seed+3).uniform(-.10,.10); zoff=None; thT=-sg*flips*pi
    for f in range(f0,rest+1):
        t=(f-f0)/fps; air=f<=f1
        if air:
            i=min(Nn-1,int(round(t/dt))); p=p0+(P[i] if f>f0 else 0); th=ang(t); vn=float(Vv[i]@Nr[i]); u=t/T; yaw=yaw0+(yaw1-yaw0)*_smooth(-.1,1.05,u); yaw=yaw0 if f==f0 else yaw; pit=.16*math.sin(w*.62*t+.8)*_smooth(.05,.3,u)*(1-_smooth(.75,1,u))+.05*_smooth(.8,1,u)
            fsgn=math.cos(th)*up0; tgt={'弯短':-vn*2.2*up0*math.copysign(1,1),'弯长':-vn*1.5*up0+.5*math.sin(w*t*.5),'拧':1.1*math.sin(w*.62*t+2)*(1-u*.6),'荷叶':.8*math.sin(w*1.7*t)*(1-u*.5),'软':.8*math.sin(w*1.1*t+1)}
        else:
            s=(f-f1)/settle; g=1-(1-s)**2.4; p=land+slv*g; p[2]=floor; yaw=yaw1+tail*g; th=thT+(ang(T)-thT)*(1-_smooth(0,.55,s))*math.cos(s*5); pit=.05*(1-_smooth(0,.6,s)); m=(1-_smooth(0,.9,s)); tgt={'弯短':.5*m,'弯长':.35*m,'拧':.25*m*math.cos(s*7),'荷叶':.25*m*math.cos(s*9),'软':0.}
        q=Quaternion((0,0,1),yaw)@Quaternion((1,0,0),th)@Quaternion((0,1,0),pit)@base_flip
        if air and t<.22*min(1,T/.9)+1e-6: q=q0.slerp(q,_smooth(0,.22*min(1,T/.9),t))
        q=q if q.dot(lastq)>=0 else -q; lastq=q
        for k,v in tgt.items():
            a_=.42 if air else .55; LP[k]=K0[k] if f==f0 else (1-a_)*LP[k]+a_*max(-3.5,min(3.5,v))
            if f==rest: LP[k]=0.
        LP['弯长缩']=LP['弯长']**2; LP['弯短缩']=LP['弯短']**2
        S=B+sum(LP[k]*D[k] for k in _KEYS); z=(S@np.array(q.to_matrix())[2]).min(); low=floor+.00025-z
        if air: p=np.array(p); p[2]=max(p[2],low);
        else:
            if zoff is None: zoff=max(0,path[-1][1][2]-path[-1][2])
            p[2]=low+zoff*max(0,1-(f-f1)/4)**2
        path.append((f,tuple(p),low)); o.location=p; o.rotation_quaternion=q; o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f); _setkeys(o,LP)
        for k in _KEYS: kb[k].keyframe_insert('value',frame=f)
    if hold:
        for idb in(o,me.shape_keys): _linear(idb)
    return dict(land=(f1,tuple(land)),rest=rest,path=[(f,p) for f,p,_ in path])
def _linear(idb):
    ad=idb.animation_data; act=ad.action
    try: fcs=list(act.fcurves)
    except AttributeError: fcs=[fc for l in act.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
    for fc in fcs:
        for k in fc.keyframe_points: k.interpolation='LINEAR'

def rubber(n=5,area=(.2,.1),seed=0,center=(0,0),col=None):
    root=_empty('散皮筋',col); r=np.random.RandomState(seed+31)
    for i in range(n):
        acc=_Acc(); m=150; t=np.linspace(0,2*pi,m,endpoint=False); rad=np.full(m,r.uniform(.017,.024));
        for k in range(2,6): rad*=1+r.uniform(.05,.30)/k*np.sin(k*t+r.uniform(0,6))
        x,y=rad*np.cos(t)*1.3,rad*np.sin(t)*.75; wd,th=r.uniform(.0022,.0032),.001; tw=1.4*np.sin(t+r.uniform(0,6))*r.uniform(0,1)+pi/2; z=.0002+np.abs(np.sin(tw))*wd/2+np.abs(np.cos(tw))*th/2; z=np.convolve(np.r_[z[-6:],z,z[:6]],np.ones(13)/13,'valid')
        C=np.stack([x,y,z],1); T=np.roll(C,-1,0)-np.roll(C,1,0); T/=np.linalg.norm(T,axis=1)[:,None]; N=np.cross(T,(0,0,1)); N/=np.linalg.norm(N,axis=1)[:,None]; Zz=np.cross(N,T); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]*1000; _sweep(acc,C,Zz,N,s,wd,th,0,10,roll=tw)
        o=_link(bpy.data.objects.new('旧皮筋',acc.mesh('旧皮筋',[_band(r.choice([0,0,1,2]))])),root,col); o.location=(center[0]+r.uniform(-.5,.5)*area[0],center[1]+r.uniform(-.5,.5)*area[1],i*.00005); o.rotation_euler.z=r.uniform(0,6.28)
    return root
def _leafmat():
    def fn(g):
        uv=g.n('UVMap').outputs[0]; sp=g.n('SeparateXYZ'); g.put(sp.inputs[0],uv); u,v=sp.outputs[0],sp.outputs[1]; wh=g.at('sid'); ed=g.at('edge'); ob=g.n('TexCoord').outputs['Object']; n1=g.noise(ob,28,5,.6); n2=g.noise(ob,140,4,.6)
        rib=g.noise(g.comb(g.ma('MULTIPLY',v,13),g.ma('MULTIPLY',u,1.6)),1.,3,.5); av=g.ma('ABSOLUTE',v); vein=g.ma('ABSOLUTE',g.ma('SINE',g.ma('ADD',g.ma('MULTIPLY',g.ma('SUBTRACT',u,g.ma('MULTIPLY',av,.42)),30),g.ma('MULTIPLY',n1,7)))); vein=g.ramp(vein,.30,.02); net=g.n('TexVoronoi',feature='DISTANCE_TO_EDGE'); g.put(net.inputs['Vector'],ob); net.inputs['Scale'].default_value=210; nt=g.ramp(net.outputs[0],.10,.0)
        green=g.mix(g.ramp(n1,.32,.68),(.085,.165,.030),(.225,.31,.070)); green=g.mix(g.ma('MULTIPLY',vein,.75),green,(.50,.56,.29)); green=g.mix(g.ma('MULTIPLY',nt,.28),green,(.42,.50,.20)); white=g.mix(g.ramp(rib,.35,.65),(.74,.75,.62),(.60,.645,.44)); c=g.mix(g.ramp(g.ma('ADD',wh,g.ma('MULTIPLY',g.ma('SUBTRACT',n1,.5),.35)),.25,.62),green,white)
        br=g.ma('MULTIPLY',g.ramp(g.ma('ADD',ed,g.ma('MULTIPLY',g.ma('SUBTRACT',n1,.5),1.1)),.55,1.),.9); c=g.mix(br,c,(.17,.095,.035)); sp_=g.ma('MULTIPLY',g.ramp(n2,.64,.74),g.ramp(n1,.45,.62)); c=g.mix(g.ma('MULTIPLY',sp_,.65),c,(.22,.13,.05)); md=g.ramp(g.noise(g.map(ob,(3,7,1)),46,6,.68),.585,.66); c=g.mix(g.ma('MULTIPLY',md,.88),c,(.062,.040,.022))
        g.put(g.p['Base Color'],c); g.put(g.p['Roughness'],g.ma('ADD',g.ma('ADD',.30,g.ma('MULTIPLY',n2,.2)),g.ma('MULTIPLY',md,.4))); g.p['Subsurface Weight'].default_value=.30; g.p['Subsurface Radius'].default_value=(.004,.005,.0018); g.p['Subsurface Scale'].default_value=1.
        h=g.ma('ADD',g.ma('MULTIPLY',rib,g.ma('MULTIPLY',wh,1.2)),g.ma('ADD',g.ma('MULTIPLY',vein,g.ma('SUBTRACT',.7,g.ma('MULTIPLY',wh,.7))),g.ma('ADD',g.ma('MULTIPLY',n2,.25),g.ma('MULTIPLY',md,.6)))); g.put(g.p['Normal'],g.bump(h,.55,.0011))
    return _mat('白菜帮子',fn)
def leaf(seed=0,on=None,at=(0,0),rz=0.,size=1.,z=0.,col=None):
    r=np.random.RandomState(seed+900); nu,nv=110,84; u,v=np.meshgrid(np.linspace(0,1,nu+1),np.linspace(-1,1,nv+1),indexing='ij'); Ln=r.uniform(.115,.150)*size; w0=r.uniform(.024,.030)*size
    pet=w0*(1-.62*_smooth(.05,1.,u)); le,re=(r.uniform(.4,1.,2)); sideL=.5+.5*np.sin(u*3.1+r.uniform(0,2)); fr=np.where(v<0,le,re)*_smooth(.12,.65,u)*.034*size;
    ax=r.uniform(0,6,8); tear=.0040*np.sin(u*9+ax[0]+v*2)+.0022*np.sin(u*23+ax[1])+.0008*np.sin(u*57+ax[2]); hw=pet+np.maximum(0,fr+tear*_smooth(.1,.5,u)); y=v*hw; d=np.abs(y)-pet; wh=1-_smooth(-.0045*size,.0035*size,d+.0018*np.sin(u*37+ax[3]))
    endt=(.010*np.sin(v*4+ax[4])+.006*np.sin(v*11+ax[5])+.003*np.sin(v*31+ax[6]))*size; x=(u-.5)*Ln+endt*_smooth(.7,1,u)*1.2+(.0022*np.sin(v*7+ax[7])+.0011*np.sin(v*23))*(1-_smooth(0,.08,u))
    th=size*(.0074*(1-.55*u)*np.maximum(0,1-(y/(pet*1.05))**2)**.8*wh+.0007); k=r.uniform(.6,1.1); mid=k*.014*size*(np.abs(y)/w0)**2*(1-.5*u)/(1+.45*(np.abs(y)/w0)**2)+r.uniform(-.004,.012)*(2*u-1)**2*size
    ru=_smooth(0,.030*size,np.maximum(0,d)); mid=mid+ru*size*(.0050*np.sin(u*10+np.sign(v)*2+ax[0]+np.abs(v)*2)+.0022*np.sin(u*24+ax[1]+v*3)+.0007*np.sin(u*52+ax[2])); th=th*(1+.045*np.sin(y*620+ax[3]+3*np.sin(u*2))+.03*np.sin(y*1130+ax[4]))
    top=mid+th; bot=mid; ang=rz; c,s=math.cos(ang),math.sin(ang); wx,wy=at[0]+x*c-y*s,at[1]+x*s+y*c
    if on is not None:
        g=_ground(on) if not isinstance(on,_Gr) else on; q=slice(None,None,6); xx,yy=wx[q,q],wy[q,q]; h=_hgt(g,xx,yy,z); _,co=_settle(r,h,bot[q,q],xx-at[0],yy-at[1],.01,.6); pl=co[0]*(wx-at[0])+co[1]*(wy-at[1]); Zz=pl+np.percentile(h-(pl+bot)[q,q],98)
    else: Zz=np.full_like(x,z)-bot.min()
    nn=(nu+1)*(nv+1); P=np.concatenate([np.stack([wx,wy,Zz+top],-1).reshape(-1,3),np.stack([wx,wy,Zz+bot],-1).reshape(-1,3)]); Q=_gridq(nu,nv).reshape(-1,4); pe=_perim(nu,nv); pn=np.roll(pe,-1); qs=np.concatenate([Q,Q[:,::-1]+nn,np.stack([pe,pe+nn,pn+nn,pn],1)]); UV=np.concatenate([np.stack([u,v],-1).reshape(-1,2)]*2); e=np.maximum(_smooth(.88,1.,np.abs(v))*_smooth(.2,.5,u)*.8,np.maximum(_smooth(.95,1,u)*.75,(1-_smooth(0,.035,u))*.9)); cen=np.array([at[0],at[1],P[:,2].min()])
    me=_mesh('白菜帮子',P-cen,qs,UV,(_leafmat(),),None,{'sid':np.tile(wh.ravel(),2),'edge':np.tile(e.ravel(),2)}); o=_link(bpy.data.objects.new('白菜帮子',me),None,col); o.location=cen; return o
def _mudmat():
    def fn(g): ob=g.n('TexCoord').outputs['Object']; n=g.noise(ob,2.2,5,.65); g.put(g.p['Base Color'],g.mix(g.ramp(n,.35,.65),(.050,.032,.018),(.135,.092,.052))); g.put(g.p['Roughness'],g.ramp(n,.3,.6,.62,.95)); g.p['Specular IOR Level'].default_value=.3; g.put(g.p['Normal'],g.bump(g.noise(ob,5,5,.7),.8,.25))
    return _mat('泥点',fn)
def _mudmesh(i):
    n=f'泥点_{i}'; me=bpy.data.meshes.get(n)
    if me: return me
    import bmesh; b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=4,radius=1); r=np.random.RandomState(i+60); ax=r.normal(0,1,(9,3))*np.array([1.2]*3+[2.6]*3+[6.]*3)[:,None]; p=r.uniform(0,6,9); am=[.17]*3+[.10]*3+[.035]*3; fl=r.uniform(.16,.55)
    for v in b.verts: k=1+sum(a*math.sin(float(np.dot(q,v.co))+f) for a,q,f in zip(am,ax,p)); v.co=v.co*k; v.co.z=max(-.05,v.co.z*fl)
    me=bpy.data.meshes.new(n); b.to_mesh(me); b.free(); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.materials.append(_mudmat()); return me
def mud(n=20,area=(.4,.3),on=None,seed=0,center=(0,0),z=0.,big=.0035,col=None):
    root=_empty('泥点',col); r=np.random.RandomState(seed+41); g=_ground(on) if on is not None else None; cl=[(r.normal(0,.28)*area[0],r.normal(0,.28)*area[1]) for _ in range(max(1,n//7))]
    for i in range(n):
        c=cl[r.randint(len(cl))]; x,y=center[0]+c[0]+r.normal(0,.018),center[1]+c[1]+r.normal(0,.018); p,nr=V((x,y,z)),V((0,0,1))
        if g is not None and g.bvh:
            a=g.bvh.ray_cast(V((x,y,5)),V((0,0,-1)))
            if a[0]: p,nr=a[0],a[1]
        s=big*min(1.6,.18+r.gamma(1.1,.28)); o=_link(bpy.data.objects.new('泥点',_mudmesh(i%7)),root,col); o.location=p; o.rotation_mode='QUATERNION'; o.rotation_quaternion=(nr if nr.z>0 else -nr).to_track_quat('Z','Y')@Quaternion((0,0,1),r.uniform(0,6.28)); o.scale=(s*r.uniform(.7,1.3),s*r.uniform(.7,1.3),s)
    return root
def build(what='bundle',**k): return globals()[what](**k)
if __name__=='__main__' and '--' in sys.argv:
    a=sys.argv[sys.argv.index('--')+1:]
    if a and a[0]=='solve': solve(a[1],int(a[2]) if len(a)>2 else 0)
