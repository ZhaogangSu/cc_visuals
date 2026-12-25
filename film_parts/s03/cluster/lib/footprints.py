"""render script"""
import bpy, math, random
import numpy as np
from types import SimpleNamespace
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree
D=bpy.data

_G=[np.random.default_rng(509+k).random((257,257)).astype('f') for k in range(8)]
for _g in _G: _g[256]=_g[0]; _g[:,256]=_g[:,0]
def _vn(x,y,s,k=0):
    u=x*s+37.3*k+500; v=y*s+11.7*k+500; i=np.floor(u).astype('i4'); j=np.floor(v).astype('i4'); a=(u-i).astype('f'); b=(v-j).astype('f'); a=a*a*a*(a*(a*6-15)+10); b=b*b*b*(b*(b*6-15)+10); g=_G[k%8]; i%=256; j%=256
    return 2*((g[i,j]*(1-a)+g[i+1,j]*a)*(1-b)+(g[i,j+1]*(1-a)+g[i+1,j+1]*a)*b)-1
def _fbm(x,y,s,k=0,o=3,r=.55):
    z=0; a=1
    for n in range(o): z=z+a*_vn(x,y,s,k+n); x,y=.8*x-.6*y,.6*x+.8*y; s*=2.03; a*=r
    return z
def _cell(x,y,s,k=0):
    """render script"""
    u=x*s+k*5.13+300; v=y*s+k*8.21+300; i0=np.floor(u).astype('i4'); j0=np.floor(v).astype('i4'); best=np.full(u.shape,9.); R=np.zeros(u.shape)
    for a in(-1,0,1):
        for b in(-1,0,1): i,j=(i0+a)%256,(j0+b)%256; d=np.hypot(i0+a+_G[0][i,j]-u,j0+b+_G[1][i,j]-v); m=d<best; best=np.where(m,d,best); R=np.where(m,_G[2][i,j],R)
    return best,R
def _ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)

SHOE={'dress':(.047,.030,.033,.73,1.9,1.55,None,.27,.300),'boot':(.054,.042,.041,.82,2.4,2.1,'lug',.30,.315),'sneaker':(.051,.038,.039,.79,2.2,2.0,'chev',.29,.292),'child':(.054,.041,.043,.80,2.3,2.1,'rib',.30,.190),'heel':(.044,.026,.024,.69,1.9,1.45,None,.19,.248),'pump':(.039,.022,.015,.66,1.7,1.35,None,.11,.238)}
def eu(size,shoe='dress'):
    """render script"""
    return round((size/1.5-2)/100+(.0145 if shoe in('heel','pump') else .036 if shoe=='boot' else .028),4)
_OUT={}
def _outline(kind,L):
    if (kind,L) in _OUT: return _OUT[kind,L]
    b,w,h,tt,p,q,_,hl,_l=SHOE[kind]; s=L/.300; t=np.linspace(0,1,80); th={'pump':.055,'heel':.085}.get(kind,.12); kt=[0,.16,.30,.45,.64,.74,.88,1]
    def side(ball,waist,heel,big):
        v=np.interp(t,kt,[heel,heel,waist*1.04,waist,ball*.985,ball,ball*big,ball*big*.9]); f=np.hanning(19); v=np.convolve(np.pad(v,9,'edge'),f/f.sum(),'valid'); v=v*np.sqrt(np.clip(1-(np.clip(th-t,0,1)/th)**2,0,1)); u=np.clip((t-tt)/(1-tt),0,1); return v*np.clip(1-u**p,0,1)**(1/q)*s
    lat=side(b*1.03,w*1.10,h,.95); med=side(b*.97,w*.80,h,1.); bend=.006*np.sin(np.pi*t)*s; y=(t-.5)*L; _OUT[kind,L]=np.concatenate([np.stack([lat-bend,y],1),np.stack([-med-bend,y],1)[::-1][1:-1]]); return _OUT[kind,L]
def _sdf(X,Y,P):
    best=np.full(X.shape,9.,'f'); ins=np.zeros(X.shape,bool)
    for (ax,ay),(bx,by) in zip(P,np.roll(P,-1,0)):
        dx,dy=bx-ax,by-ay; u=np.clip(((X-ax)*dx+(Y-ay)*dy)/max(1e-9,dx*dx+dy*dy),0,1); best=np.minimum(best,(X-ax-u*dx)**2+(Y-ay-u*dy)**2)
        if abs(dy)>1e-9: ins^=((ay>Y)!=(by>Y))&(X<(bx-ax)*(Y-ay)/dy+ax)
    best=np.sqrt(best); return np.where(ins,-best,best)

def _groundfn(g):
    """render script"""
    if g is None: g=0.
    if isinstance(g,(int,float)): return lambda x,y: np.full(np.shape(x),float(g))
    if callable(g): return lambda x,y: np.array([g(a,b) for a,b in zip(np.ravel(x),np.ravel(y))],float).reshape(np.shape(x))
    objs=g if isinstance(g,(list,tuple)) else [g]
    def f(x,y):
        bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); x0,x1,y0,y1=x.min()-.2,x.max()+.2,y.min()-.2,y.max()+.2; out=np.full(x.shape,np.nan)
        for o in objs:
            e=o.evaluated_get(dg); me=e.to_mesh(); me.calc_loop_triangles(); co=np.empty(len(me.vertices)*3,'f'); me.vertices.foreach_get('co',co); M=np.array(o.matrix_world); co=co.reshape(-1,3)@M[:3,:3].T+M[:3,3]; t=np.empty(len(me.loop_triangles)*3,'i'); me.loop_triangles.foreach_get('vertices',t); t=t.reshape(-1,3); e.to_mesh_clear()
            c=co[t]; k=(c[:,:,0].max(1)>x0)&(c[:,:,0].min(1)<x1)&(c[:,:,1].max(1)>y0)&(c[:,:,1].min(1)<y1); t=t[k]
            if not len(t): continue
            us,inv=np.unique(t,return_inverse=True); bv=BVHTree.FromPolygons(co[us].tolist(),inv.reshape(-1,3).tolist()); top=float(co[us][:,2].max())+1; h=[bv.ray_cast(Vector((a,b,top)),Vector((0,0,-1)))[0] for a,b in zip(x.ravel(),y.ravel())]; out=np.fmax(out,np.array([np.nan if p is None else p.z for p in h]).reshape(x.shape))
        if np.isnan(out).all(): raise ValueError('脚印：路线底下没有地面（ground 给错了，或者路线在地面外面）')
        return np.where(np.isnan(out),np.nanmedian(out),out)
    return f
class _Strip:
    """render script"""
    def __init__(s,ground,path,margin,snow,slush,near,seed,ends=.30,sink=False):
        s.path=[np.array(p[:2],float) for p in path]; d=s.path[-1]-s.path[0]
        if len(s.path)<2 or not np.hypot(*(np.diff(s.path,axis=0).T)).sum()>0: raise ValueError('脚印：path 至少要两个不同的点')
        a=math.atan2(d[1],d[0])-math.pi/2 if np.hypot(*d)>1e-6 else 0.; s.c,s.s=math.cos(a),math.sin(a); s.ang=a; s.o=s.path[0]; s.L=[s.loc(p) for p in s.path]; Q=np.array(s.L); m=margin+.12; lo,hi=Q.min(0)-m,Q.max(0)+m; hi[1]+=ends-.12; lo[1]-=ends-.12
        n=np.prod((hi-lo)/near); s.near=near
        if n>5e6: s.near=near*math.sqrt(n/5e6); print(f'脚印：路线太弯或太长，格子从 {near*1000:.1f} 放大到 {s.near*1000:.1f} 毫米；要细就拆成几段')
        near=s.near; s.xs=np.arange(lo[0],hi[0]+near,near); s.ys=np.arange(lo[1],hi[1]+near,near); X,Y=s.X,s.Y=np.meshgrid(s.xs,s.ys); s.k=(seed*3.37)%50; nx,ny=X+s.k,Y+s.k*1.7; s.nx,s.ny=nx,ny
        g=.015; gx=np.arange(lo[0]-g,hi[0]+3*g,g); gy=np.arange(lo[1]-g,hi[1]+3*g,g); GX,GY=np.meshgrid(gx,gy); wx,wy=s.world(GX,GY); G=_groundfn(ground)(wx,wy); u=(X-gx[0])/g; v=(Y-gy[0])/g; i=u.astype(int); j=v.astype(int); u-=i; v-=j; s.B=(G[j,i]*(1-u)+G[j,i+1]*u)*(1-v)+(G[j+1,i]*(1-u)+G[j+1,i+1]*u)*v
        dd=np.full(X.shape,9.)
        for p,q in zip(s.L,s.L[1:]): e=q-p; t=np.clip(((X-p[0])*e[0]+(Y-p[1])*e[1])/max(1e-9,e@e),0,1); dd=np.minimum(dd,np.hypot(X-p[0]-t*e[0],Y-p[1]-t*e[1]))
        s.e=margin-dd+.075*_fbm(nx,ny,2.6,1)+.035*_fbm(nx,ny,11,3); w=_ss(.05,.21,s.e) if sink else _ss(0,.17+.10*np.clip(_fbm(nx,ny,4,5),-.6,1),s.e); T=snow*(1+.17*_fbm(nx,ny,1.7,2)+.055*_fbm(nx,ny,7,4)+(.02+.035*slush)*_fbm(nx,ny,24,5))+.0004*_fbm(nx,ny,45,6)+.00025*_fbm(nx,ny,120,1,2)
        c,r=_cell(nx,ny,34,1); T=T+snow*.13*slush*np.clip(1-c*1.3,0,1)*(r>.62)*_ss(-.1,.5,_fbm(nx,ny,3,6)); s.T=(T*w+.0011*_ss(0,.04,s.e)-.0022*(1-_ss(-.01,.03,s.e)) if sink else T*w*np.clip(1+.55*(1-w)*_fbm(nx,ny,19,7),0,2)-.0022*(1-_ss(-.01,.05,s.e))).astype('f'); s.P=np.zeros(X.shape,'f'); s.W=(.05*w).astype('f'); s.C=np.clip(.10+.30*slush+.35*_fbm(nx,ny,2.2,3)+.20*(1-w),0,1).astype('f'); s.snow,s.slush=snow,slush
        if sink: s._sink(ground,snow,w)
    def _sink(s,g,snow,w):
        """render script"""
        if not isinstance(g,bpy.types.Object) or g.type!='MESH': raise ValueError('脚印：sink=True 时 ground 要给一个网格物体')
        if [m for m in g.modifiers if m.show_render and m.type!='NODES' or m.type=='NODES']: print('脚印：地面还有修改器，压陷是按修改器之前的网格改的，最好先应用')
        if g.data.users>1: g.data=g.data.copy()
        s.B=s.B-snow*w; w=_ss(.09,.24,s.e); me=g.data; co=np.empty(len(me.vertices)*3,'f'); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); M=np.array(g.matrix_world); W=co@M[:3,:3].T+M[:3,3]; x,y=W[:,0]-s.o[0],W[:,1]-s.o[1]; a,b=x*s.c+y*s.s,-x*s.s+y*s.c; i=np.round((a-s.xs[0])/s.near).astype(int); j=np.round((b-s.ys[0])/s.near).astype(int); ok=(i>=0)&(j>=0)&(i<len(s.xs))&(j<len(s.ys)); k=np.flatnonzero(ok); k=k[w[j[k],i[k]]>.02]; ww=w[j[k],i[k]]; tgt=W[k,2]-(snow+.006)*ww; dz=np.minimum(tgt-W[k,2],0); keep=W[k,2]>s.B[j[k],i[k]]-.12; k,dz=k[keep],dz[keep]; D3=np.zeros_like(W); D3[k,2]=dz; D3=D3@np.linalg.inv(M[:3,:3]).T
        for blk in ([kb.data for kb in me.shape_keys.key_blocks] if me.shape_keys else [])+[me.vertices]: c=np.empty(len(me.vertices)*3,'f'); blk.foreach_get('co',c); blk.foreach_set('co',(c.reshape(-1,3)+D3).astype('f').ravel())
        me.update(); print('脚印：压低了',g.name,len(k),'个点')
    def loc(s,p): x,y=p[0]-s.o[0],p[1]-s.o[1]; return np.array((x*s.c+y*s.s,-x*s.s+y*s.c))
    def world(s,x,y): return s.o[0]+x*s.c-y*s.s,s.o[1]+x*s.s+y*s.c
    def win(s,x0,x1,y0,y1): i=np.searchsorted(s.xs,(x0,x1)); j=np.searchsorted(s.ys,(y0,y1)); return (slice(max(0,j[0]-1),j[1]+1),slice(max(0,i[0]-1),i[1]+1))
    def height(s,x,y): a,b=s.loc((x,y)); i=int(np.clip(round((a-s.xs[0])/s.near),0,len(s.xs)-1)); j=int(np.clip(round((b-s.ys[0])/s.near),0,len(s.ys)-1)); return float(s.B[j,i]+max(0,s.T[j,i]))
def _stamp(F,x,y,ang,side,kind,L,depth,w,drag,clean,k):
    """render script"""
    X,Y=F.X[k]-x,F.Y[k]-y; c,s=math.cos(ang),math.sin(ang); v=X*c+Y*s; u=(X*s-Y*c)*side; gx,gy=F.nx[k],F.ny[k]; T=F.T[k]; tr,hl=SHOE[kind][6:8]; sl=F.slush
    n1=_fbm(gx,gy,48,2); n2=_vn(gx,gy,190,4); n3=_fbm(gx,gy,14,5,2); n4=_fbm(gx,gy,105,7,2); core=(np.abs(u)<.08)&(np.abs(v)<L/2); T0=float(np.median(T[core])) if core.any() else F.snow; T0=max(T0,.002); cc,cr=_cell(gx,gy,82,3); lump=np.clip(1-cc*1.35,0,1)*(cr>.45)
    d=_sdf(u,v,_outline(kind,L)); t=v/L+.5; dn=d+.0013*n1+.0006*n4+.0004*n2+.0012*n3; q=1-_ss(-.0060,.0022+.010*_ss(.25,.75,n3),dn); heel=1-_ss(hl-.012,hl+.012,t); fore=_ss(hl+.08,hl+.13,t); arch=np.clip(1-heel-fore,0,1)*(.55 if kind in('boot','child') else 1)
    dp=min(depth,T0*1.02)*(.62+.42*w); fl=T0-dp*(.92*fore+1.12*heel+.42*arch)+.0005*n1+.0003*n2+.0024*_ss(.86,1.,t)+.0010*(np.abs(u)/.05)**2; a=u/L*.3; b=v/L*.3; pt=0
    if tr=='rib': pt=.5+.5*np.sin(b*2*np.pi/.0115+.6*np.sin(a*60))
    elif tr=='chev': pt=.5+.5*np.sin((b+np.abs(np.mod(a+.5,.032)-.016)*.9)*2*np.pi/.0118)
    elif tr=='lug': pt=np.maximum(_ss(.35,.8,np.sin(b*2*np.pi/.021+np.sign(a)*.9)),_ss(.0045,.002,np.abs(a)))
    has=_ss(-.55,.45,n3+1.3*clean-.55)
    fl=fl+.0034*pt*(d<-.004)*(fore+.8*heel)*has+dp*.06*lump*(.35+.65*_ss(.0,.5,n3+.25-clean*.4))+dp*.10*np.clip(n4,0,.8)*np.exp(-np.maximum(-d,0)/.010); fl=np.maximum(fl,-.0012); new=np.minimum(T,fl)
    rb=np.clip(.6+.40*n1+.08*n4,.1,1.1); lop=1+.45*np.sin(ang*3+x*31)*np.sign(u); rim=dp*((.24+.20*sl)*np.exp(-((d-.008-.003*n3)/(.0085+.004*rb))**2)*rb*(.45+.8*_ss(-.5,.6,n3))*lop+(.05*lump)*_ss(.045,.010,d)+.09*np.exp(-np.maximum(d,0)/.022))*(.5+.5*w)*(d>-.001)*(1+.5*_ss(.85,1.05,t)+.4*_ss(.1,-.05,t))
    Tn=T*(1-q)+new*q+rim*(1-q)*_ss(.0,.006,T)
    if drag>.012:
        for sg,ln,wd in((-1,drag,.022),(1,drag*.8,.026)): z=sg*v-L/2+.02; g=(1-_ss(wd*.5,wd*1.2,np.abs(u-.10*z*side-.006*n3)+.005*n1))*_ss(0,.012,z)*(1-_ss(ln*.3,ln+.02,z+.012*n1)); Tn=Tn-g*dp*.62*(.6+.4*w)+dp*.12*np.exp(-((np.abs(u-.10*z*side)-wd*1.15)/.008)**2)*_ss(0,.02,z)*(1-_ss(ln*.5,ln+.02,z))*np.clip(.5+n1,0,1.5); q=np.maximum(q,.6*g)
    Tn=np.maximum(Tn,np.minimum(T,-.0012)); F.T[k]=Tn; F.P[k]=np.maximum(F.P[k]*(1-.3*q),q*np.clip(.55+.45*w,0,1)*(1-.45*arch)); F.W[k]+=((d>-.014)&(d<.034))*np.exp(-np.abs(d-.006)/.012)*(1+n3).astype('f'); return np.clip(heel+.5*arch*(t<hl+.05),0,1)

class _Mat:
    def __init__(s,name):
        s.m=D.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.b=next(n for n in s.t.nodes if n.type=='BSDF_PRINCIPLED').inputs; s.pos=s.n('NewGeometry').outputs['Position']
    def n(s,k,**p):
        n=s.t.nodes.new('ShaderNode'+k); [setattr(n,a,v) for a,v in p.items()]; return n
    def put(s,i,v):
        if v is None: return
        if hasattr(v,'links'): s.t.links.new(v,i)
        else: i.default_value=(*v,1) if hasattr(v,'__len__') and len(i.default_value)==4 and len(v)==3 else v
    def att(s,a,kind='GEOMETRY'): return s.n('Attribute',attribute_name=a,attribute_type=kind).outputs['Fac']
    def op(s,o,a,b=None,c=None,cl=False):
        n=s.n('Math',operation=o,use_clamp=cl); [s.put(n.inputs[i],v) for i,v in enumerate((a,b,c))]; return n.outputs[0]
    def noise(s,sc,det=3,ro=.6):
        n=s.n('TexNoise'); s.put(n.inputs['Vector'],s.pos); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=det; n.inputs['Roughness'].default_value=ro; return n.outputs[0]
    def ramp(s,x,a,b,c=0.,d=1.):
        n=s.n('MapRange',interpolation_type='SMOOTHSTEP'); [s.put(n.inputs[i],v) for i,v in enumerate((x,a,b,c,d))]; return n.outputs[0]
    def mix(s,f,a,b):
        n=s.n('Mix',data_type='RGBA'); s.put(n.inputs[0],f); s.put(n.inputs[6],a); s.put(n.inputs[7],b); return n.outputs[2]
    def set(s,k,v): s.put(s.b[k],v)
def _snowmat(tint,slush,bit=None):
    """render script"""
    name=f'footprints_snow{"bit" if bit else ""}_{slush:.2f}_'+'_'.join(f'{c:.2f}' for c in tint)+(f'_{bit[0]}' if bit else ''); o=D.materials.get(name)
    if o: return o
    m=_Mat(name); M=m.op
    if bit: th,press,dirt=.03,*bit; m.pos=m.n('TexCoord').outputs['Object']
    else:
        ev=m.ramp(M('SUBTRACT',m.att('now','OBJECT'),m.att('when')),0,4); lerp=lambda a,b:M('ADD',M('MULTIPLY',a,M('SUBTRACT',1.,ev)),M('MULTIPLY',b,ev)); th=lerp(m.att('th'),m.att('th1')); press=lerp(m.att('press'),m.att('press1')); dirt=m.att('grime')
    n0=m.noise(9,4); n1=m.noise(75,4); n2=m.noise(330,3,.65); n3=m.noise(1150,2)
    te=M('ADD',th,M('ADD',M('MULTIPLY',M('SUBTRACT',n2,.5),.0050),M('MULTIPLY',M('SUBTRACT',n1,.5),.0055))); thin=m.ramp(te,.0085,.0020); dk=M('MULTIPLY',press,m.ramp(n1,.30,.62,.45+.35*slush,1.)); wet=M('MAXIMUM',M('MULTIPLY',dk,.55+.45*slush),M('MULTIPLY',thin,.35+.5*slush),cl=True)
    c=m.mix(m.ramp(n0,.35,.7),tint,tuple(min(1,v*1.07) for v in tint)); c=m.mix(M('MULTIPLY',dirt,m.ramp(n1,.28,.70,.15,.75),cl=True),c,(.30,.29,.28)); c=m.mix(M('MULTIPLY',press,.85),c,(.40,.40,.40)); c=m.mix(M('MULTIPLY',wet,.93),c,(.036,.034,.033)); sp=m.ramp(m.noise(520,1,.5),.69,.76); c=m.mix(M('MULTIPLY',sp,M('ADD',M('MULTIPLY',dirt,.8),.06),cl=True),c,(.035,.030,.026)); m.set('Base Color',c)
    m.set('Roughness',M('MAXIMUM',M('SUBTRACT',.68,M('ADD',M('MULTIPLY',wet,m.ramp(n1,.32,.62,.30,.52)),M('MULTIPLY',press,.10))),.09)); m.set('IOR',1.31); m.set('Subsurface Weight',M('SUBTRACT',.92,M('MULTIPLY',M('MAXIMUM',M('MAXIMUM',wet,dirt),press),.80),cl=True)); m.b['Subsurface Radius'].default_value=(.98,1.,1.06); m.b['Subsurface Scale'].default_value=.0055 if not bit else .003
    b=m.n('Bump'); m.put(b.inputs['Height'],M('ADD',M('MULTIPLY',n2,.62),M('ADD',M('MULTIPLY',n3,.30),M('MULTIPLY',n1,.55)))); b.inputs['Distance'].default_value=.0045; m.put(b.inputs['Strength'],M('SUBTRACT',1.,M('MULTIPLY',M('MAXIMUM',M('MULTIPLY',press,.6),wet),.70))); m.set('Normal',b.outputs[0])
    v=m.n('TexVoronoi'); m.put(v.inputs['Vector'],m.pos); v.inputs['Scale'].default_value=760; sx=m.n('SeparateColor'); m.put(sx.inputs[0],v.outputs['Color']); a=m.n('VectorMath',operation='MULTIPLY_ADD'); m.put(a.inputs[0],v.outputs['Color']); a.inputs[1].default_value=(1.5,)*3; a.inputs[2].default_value=(-.75,)*3; e=m.n('VectorMath',operation='ADD'); m.put(e.inputs[0],a.outputs[0]); m.put(e.inputs[1],b.outputs[0]); f=m.n('VectorMath',operation='NORMALIZE'); m.put(f.inputs[0],e.outputs[0])
    m.set('Coat Weight',M('MULTIPLY',M('GREATER_THAN',sx.outputs[0],.80),M('SUBTRACT',.7,M('MULTIPLY',press,.5)))); m.set('Coat Roughness',.16); m.set('Coat IOR',1.31); m.put(m.b['Coat Normal'],f.outputs[0])
    if not bit: m.set('Alpha',m.ramp(te,-.0002,.0046))
    return m.m

def _link(o):
    c=D.collections.get('FOOTPRINTS')
    if not c: c=D.collections.new('FOOTPRINTS')
    if c.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    c.objects.link(o); return o
def _normals(F,Z):
    gy,gx=np.gradient(Z,F.near); wx=-(gx*F.c-gy*F.s); wy=-(gx*F.s+gy*F.c); n=np.stack([wx,wy,np.ones_like(Z)],-1); return (n/np.linalg.norm(n,axis=-1,keepdims=True)).astype('f')
def _dw(F,T,P):
    """render script"""
    w=_ss(0,.17,F.e); thin=(1-_ss(.002,.009,T))*w*_ss(.0,.10,F.e); n=np.clip(.75+.6*_fbm(F.nx,F.ny,60,2,2),.2,1.2); return (('dirt',np.clip(.10*w*np.clip(F.C-.12,0,1)+n*P*(.24+.32*F.slush)+.25*thin*F.slush,0,1)),('wet',np.clip(n*P*(.50+.50*F.slush)+.6*thin*F.slush,0,1)))
def _snowlib():
    import os
    h=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); r=os.path.dirname(h)
    for q in (os.environ.get('SNOWLIB',''),h+'/sets/snow.blend',h+'/sets/墓园雪.blend',r+'/标尺/墓园雪.blend',r+'/s03/ref/snow/snow.blend','/home/user/vrcg/s03/ref/snow/snow.blend'):
        if q and os.path.exists(q): return q
    raise RuntimeError("找不到公用雪材质：从 claude/film-s19 取 标尺/墓园雪.blend，或先把'雪地'材质追加进场景")
def _usemat(mat,anim):
    """render script"""
    if isinstance(mat,str):
        n=mat; mat=D.materials.get(n)
        if not mat:
            with D.libraries.load(_snowlib(),link=False) as (a,b):
                if n not in a.materials: raise ValueError(f'脚印：没有叫 {n} 的材质')
                b.materials=[n]
            mat=b.materials[0]
    if not anim: return mat
    n=mat.name+'_脚印snow'; o=D.materials.get(n)
    if o: return o
    m=mat.copy(); m.name=n; hit=0
    def fix(t):
        nonlocal hit
        for g in [x for x in t.nodes if x.type=='GROUP' and x.node_tree]: g.node_tree=g.node_tree.copy(); fix(g.node_tree)
        for a in [x for x in t.nodes if x.type=='ATTRIBUTE' and x.attribute_name in('dirt','wet')]:
            N=t.nodes.new; b=N('ShaderNodeAttribute'); b.attribute_name=a.attribute_name+'1'; w=N('ShaderNodeAttribute'); w.attribute_name='when'; k=N('ShaderNodeAttribute'); k.attribute_type='OBJECT'; k.attribute_name='now'; d=N('ShaderNodeMath'); d.operation='SUBTRACT'; r=N('ShaderNodeMapRange'); r.inputs[1].default_value=0; r.inputs[2].default_value=4; x=N('ShaderNodeMix')
            out=[(l.from_socket.name,l.to_socket) for o_ in a.outputs for l in o_.links]; L=t.links.new; L(k.outputs['Fac'],d.inputs[0]); L(w.outputs['Fac'],d.inputs[1]); L(d.outputs[0],r.inputs[0]); L(r.outputs[0],x.inputs[0]); L(a.outputs['Fac'],x.inputs[2]); L(b.outputs['Fac'],x.inputs[3]); [L(x.outputs[0],q) for _,q in out]; hit+=1
    fix(m.node_tree); print('脚印：材质',mat.name,'接上按帧变脏' if hit else '里没有 dirt/wet 属性，坑底不会自己变脏'); return m
def _mesh(name,F,T,keep,mat,NR,free):
    ny,nx=T.shape; idx=np.arange(nx*ny).reshape(ny,nx); q=np.stack([idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]],-1)[keep]
    if not len(q): return None,None
    us,inv=np.unique(q,return_inverse=True); q=inv.reshape(-1,4); wx,wy=F.world(F.X.ravel()[us],F.Y.ravel()[us]); me=D.meshes.new(name); me.vertices.add(len(us)); me.loops.add(q.size); me.polygons.add(len(q)); me.vertices.foreach_set('co',np.stack([wx,wy,(F.B+T).ravel()[us]+.0003],1).astype('f').ravel()); me.loops.foreach_set('vertex_index',q.ravel().astype('i')); me.polygons.foreach_set('loop_start',np.arange(0,q.size,4,dtype='i')); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth',np.ones(len(q),bool)); me.materials.append(mat)
    for n,a in(('th',T),('th1',T),('press',F.P),('press1',F.P),('grime',F.C),('when',np.full(T.shape,9e6)),*_dw(F,T,F.P),*((n+'1',a) for n,a in _dw(F,T,F.P))): me.attributes.new(n,'FLOAT','POINT').data.foreach_set('value',a.ravel()[us].astype('f'))
    nr=NR.reshape(-1,3)[us]
    if free: me.attributes.new('custom_normal','FLOAT_VECTOR','POINT').data.foreach_set('vector',nr.ravel())
    else: me.normals_split_custom_set_from_vertices(nr)
    o=_link(D.objects.new(name,me)); o['now']=1e6; return o,us
def _clods(tint,slush,bit):
    cn=f'FOOTBITS_{slush:.2f}_{tint[0]:.2f}{tint[2]:.2f}_{bit[0]}'; c=D.collections.get(cn)
    if c: return c
    import bmesh; b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=3,radius=1); V=[v.co.copy() for v in b.verts]; Fc=[tuple(v.index for v in f.verts) for f in b.faces]; b.free(); c=D.collections.new(cn); mt=_snowmat(tint,slush,bit)
    for seed in range(8):
        r=random.Random(seed+5); B=[(Vector((r.gauss(0,.42),r.gauss(0,.42),r.gauss(0,.28))),r.uniform(.38,.72)) for _ in range(r.randint(3,6))]; vs=[]
        for v in V:
            h=.25
            for p,rad in B: k=v.dot(p); q=k*k-p.length_squared+rad*rad; h=max(h,k+math.sqrt(q)) if q>0 else h
            vs.append(v*h*(1+.20*noise.noise(v*3.1+Vector((seed,0,0)))+.13*noise.noise(v*8+Vector((0,seed,0)))))
        me=D.meshes.new(f'footbit{seed}'); me.from_pydata(vs,[],Fc); me.materials.append(mt); me.polygons.foreach_set('use_smooth',[True]*len(Fc)); c.objects.link(D.objects.new(f'{cn}_{seed}',me))
    return c
def _scatter(name,P,S,c,seed):
    """render script"""
    n=len(P)
    if not n: return
    R=np.random.default_rng(seed); me=D.meshes.new(name); me.vertices.add(n); me.vertices.foreach_set('co',np.asarray(P,'f').ravel()); o=_link(D.objects.new(name,me)); at=me.attributes.new
    at('sc','FLOAT_VECTOR','POINT').data.foreach_set('vector',(np.asarray(S)[:,None]*R.uniform(.72,1.28,(n,3))).astype('f').ravel()); at('rt','FLOAT_VECTOR','POINT').data.foreach_set('vector',(R.uniform(-1,1,(n,3))*(.7,.7,3.14)).astype('f').ravel()); at('ix','INT','POINT').data.foreach_set('value',R.integers(0,8,n).astype('i'))
    g=D.node_groups.new(name,'GeometryNodeTree'); I=g.interface; I.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); I.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry'); N=g.nodes.new; L=g.links.new; a=N('NodeGroupInput'); z=N('NodeGroupOutput'); ip=N('GeometryNodeInstanceOnPoints'); ci=N('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value=c; ci.inputs['Separate Children'].default_value=True; ip.inputs['Pick Instance'].default_value=True
    def na(k,t): x=N('GeometryNodeInputNamedAttribute'); x.data_type=t; x.inputs['Name'].default_value=k; return next(s for s in x.outputs if s.enabled and s.name=='Attribute')
    mp=N('GeometryNodeMeshToPoints'); L(a.outputs[0],mp.inputs[0]); L(mp.outputs[0],ip.inputs['Points']); L(ci.outputs[0],ip.inputs['Instance']); L(na('ix','INT'),ip.inputs['Instance Index']); e=N('FunctionNodeEulerToRotation'); L(na('rt','FLOAT_VECTOR'),e.inputs[0]); L(e.outputs[0],ip.inputs['Rotation']); L(na('sc','FLOAT_VECTOR'),ip.inputs['Scale']); L(ip.outputs[0],z.inputs[0]); o.modifiers.new('撒','NODES').node_group=g; return o
def _bits(F,name,w,n,c,rg,big,p=4.5):
    """render script"""
    q=np.maximum(w*(F.T>.0015),0).ravel().astype('f8')
    if q.sum()<=0 or n<1: return
    i=rg.choice(q.size,int(n),p=q/q.sum()); s=.0007+big*rg.random(len(i))**p; j=rg.uniform(-.5,.5,(len(i),2))*F.near; x,y=F.world(F.X.ravel()[i]+j[:,0],F.Y.ravel()[i]+j[:,1]); return _scatter(name,np.stack([x,y,(F.B+np.maximum(F.T,0)).ravel()[i]+s*.25],1),s,c,int(rg.integers(1e6)))
def _hide(o,f):
    for k,h in((0,True),(f,False)): o.hide_render=o.hide_viewport=h; o.keyframe_insert('hide_render',frame=k); o.keyframe_insert('hide_viewport',frame=k)
def _fly(R_,f,x,y,z,n,dx,dy,up,sp,c,big,rd):
    """render script"""
    ms=[o.data for o in c.objects]
    for _ in range(int(n)):
        o=_link(D.objects.new('footprints_kick',rd.choice(ms))); s=.0013+big*rd.random()**2.6; o.scale=(s*rd.uniform(.7,1.3),s,s*rd.uniform(.7,1.2)); vx,vy,vz=dx+rd.gauss(0,sp),dy+rd.gauss(0,sp),up*rd.uniform(.25,1); x0,y0=x+rd.gauss(0,.03),y+rd.gauss(0,.03); tt=2*vz/9.81*(1.+0); w=[rd.uniform(-14,14) for _ in range(3)]; fps=bpy.context.scene.render.fps; m=max(3,int(tt*fps)+1)
        for t in np.linspace(0,tt,m): o.location=(x0+vx*t,y0+vy*t,z+vz*t-4.905*t*t); o.rotation_euler=[a*t for a in w]; o.keyframe_insert('location',frame=f+t*fps); o.keyframe_insert('rotation_euler',frame=f+t*fps)
        o.location=(x0+vx*tt,y0+vy*tt,R_.height(x0+vx*tt,y0+vy*tt)+s*.25); o.keyframe_insert('location',frame=f+tt*fps+1); _hide(o,f); R_.objs.append(o)
def _clock(o):
    """render script"""
    e=bpy.context.scene.frame_end+200.
    for f in(-10.,e): o['now']=f; o.keyframe_insert('["now"]',frame=f)
    for a in(o.animation_data,o.data.shape_keys.animation_data):
        for ly in a.action.layers:
            for st in ly.strips:
                for bg in st.channelbags:
                    for fc in bg.fcurves:
                        for k in fc.keyframe_points: k.interpolation='LINEAR'
def _keep(T): return np.maximum.reduce([T[:-1,:-1],T[:-1,1:],T[1:,1:],T[1:,:-1]])>-.0010
def _coords(F,T,us): wx,wy=F.world(F.X.ravel()[us],F.Y.ravel()[us]); return np.stack([wx,wy,(F.B+T).ravel()[us]+.0003],1).astype('f')

def count(path,stride=.72):
    P=np.array([p[:2] for p in path],float); return max(1,int(np.hypot(*np.diff(P,axis=0).T).sum()/stride)+1)
def _plan(path,stride,width,uneven,rd,first,fit=None):
    """render script"""
    out=[]; sd=[1 if first=='right' else -1]; legs=[[path[0]]]
    def foot(x,y,a,stand,back=0.,wd=None):
        o=sd[0]*((wd or width)/2+uneven*rd.gauss(0,.014)); out.append((x+o*math.sin(a)-back*math.cos(a),y-o*math.cos(a)-back*math.sin(a),a-sd[0]*math.radians(9+uneven*rd.gauss(0,6)),sd[0],stand)); sd[0]=-sd[0]
    for p in path[1:]:
        legs[-1].append(p)
        if len(p)>2 and p[2] is not None and p is not path[-1]: legs.append([p])
    if len(path[0])>2 and path[0][2] is not None: a=math.radians(path[0][2]); foot(*path[0][:2],a,True); foot(*path[0][:2],a,True)
    for g in legs:
        P=[np.array(p[:2],float) for p in g]; seg=[max(1e-9,np.hypot(*(b-a))) for a,b in zip(P,P[1:])]; tot=sum(seg); stop=len(g[-1])>2 and g[-1][2] is not None; go=len(g[0])>2 and g[0][2] is not None
        if fit and len(legs)==1 and not stop and not go: n=fit; st=tot/max(1,n-1); s0=0.
        else: lo,hi=(stride*.6 if go else 0),(tot-(stride*.55 if stop else 0)); n=max(1,int((hi-lo)/stride+1e-6)+1) if hi>=lo else 0; st=(hi-lo)/(n-1) if (stop or go) and n>1 else stride; s0=lo if (stop or go) else (tot-(n-1)*stride)/2
        for i in range(n):
            s=float(np.clip(s0+i*st+uneven*rd.gauss(0,.045)*stride/.72,0,tot)); k=0
            while k<len(seg)-1 and s>seg[k]: s-=seg[k]; k+=1
            d=(P[k+1]-P[k])/seg[k]; p=P[k]+d*s; foot(p[0],p[1],math.atan2(d[1],d[0]),False)
        if stop:
            d=P[-1]-P[-2]; a=math.atan2(d[1],d[0]); b=math.radians(g[-1][2]); df=math.remainder(b-a,2*math.pi); m=int(abs(df)/math.radians(75))
            for i in range(1,m+1): sd[0]=1 if df<0 else -1; foot(P[-1][0]+rd.gauss(0,.02),P[-1][1]+rd.gauss(0,.02),a+df*i/(m+1),True,.03); foot(P[-1][0]+rd.gauss(0,.02),P[-1][1]+rd.gauss(0,.02),a+df*i/(m+1),True,-.03)
            foot(P[-1][0],P[-1][1],b,True,0,width*.95); foot(P[-1][0],P[-1][1],b,True,rd.uniform(-.03,.03),width*.95)
    return out
def trail(ground=None,path=((0,0),(0,3)),stride=.72,width=.20,shoe='dress',length=None,depth=.02,snow=.03,slush=.3,appear=None,seed=1,drag=.35,uneven=.5,margin=.34,near=.004,crumbs=1.,tint=(.80,.835,.88),first='left',kick=1.,size=None,sink=False,steps=None,mat=None):
    """render script"""
    if shoe not in SHOE: raise ValueError(f'鞋只有 {list(SHOE)}')
    L=length or (eu(size,shoe) if size else SHOE[shoe][8]); path=path if steps is None else [q[:2] for q in steps]+[(steps[-1][0]+.02*math.cos(math.radians(steps[-1][2])),steps[-1][1]+.02*math.sin(math.radians(steps[-1][2])))]; F=_Strip(ground,path,margin,snow,slush,near,seed,sink=sink); rd=random.Random(f'fp{seed}'); rg=np.random.default_rng(seed); mat=_usemat(mat,appear is not None) if mat else _snowmat(tint,slush); R=SimpleNamespace(obj=None,objs=[],steps=[],height=F.height,strip=F)
    ST=[]
    for x,y,a,sd,stand in _plan(path,stride,width,uneven,rd,first,None if appear is None or len(appear)==2 else len(appear)) if steps is None else [(q[0],q[1],math.radians(q[2]),q[3],False) for q in steps]:
        l=F.loc((x,y)); ST.append([l[0],l[1],a-F.ang,sd,float(np.clip((.86 if stand else .72)+uneven*rd.gauss(0,.34),.12,1.)),0. if stand else max(0.,L*(rd.uniform(.0,.55)*(rd.random()<drag*1.6)*(.4+drag))),rd.random(),None])
    n=len(ST)
    if appear is not None:
        t=np.interp(np.linspace(0,1,n),np.linspace(0,1,len(appear)),list(appear)) if n>1 else appear[:1]
        for e,f in zip(ST,t): e[7]=int(round(float(f)))
    r=L/2+.075
    def box(e): m=r+e[5]; return (e[0]-m,e[0]+m,e[1]-m,e[1]+m)
    def do(e,k): h=_stamp(F,e[0],e[1],e[2],e[3],shoe,L,depth,e[4],e[5],e[6],k); return h
    clod=_clods(tint,slush,(.05,.05)); wetc=_clods(tint,slush,(.75,.5))
    if not appear:
        for e in ST: do(e,F.win(*box(e)))
        o,_=_mesh('footprints_trail',F,F.T,_keep(F.T),mat,_normals(F,F.B+F.T),True); R.obj=o; R.objs.append(o)
        for c,m,nm,big in((clod,1.,'crumbs',.0066),(wetc,.35+.5*slush,'slushbits',.0058)): x=_bits(F,'footprints_'+nm,F.W*(1 if c is clod else .3+F.P),n*80*crumbs*m,c,rg,big); x and R.objs.append(x)
    else:
        G=[]; T0=F.T.copy(); keep=_keep(T0); NR=_normals(F,F.B+T0)
        for e in ST:
            b=box(e); g=[e]
            for h in [h for h in G if h[0][0]<b[1]+.01 and h[0][1]>b[0]-.01 and h[0][2]<b[3]+.01 and h[0][3]>b[2]-.01]: G.remove(h); b=(min(b[0],h[0][0]),max(b[1],h[0][1]),min(b[2],h[0][2]),max(b[3],h[0][3])); g=h[1]+g
            G.append((b,g))
        pre=F.W.copy(); x=_bits(F,'footprints_crumbs',pre*np.clip(.6+_fbm(F.nx,F.ny,5,2),0,2),n*28*crumbs,clod,rg,.0050); x and R.objs.append(x)
        for gi,(b,g) in enumerate(G):
            k=F.win(*b); m=np.zeros_like(keep); m[k[0].start:k[0].stop-1,k[1].start:k[1].stop-1]=True; o,us=_mesh(f'footprints_step{gi}',F,T0,m&keep,mat,NR,False); keep&=~m
            if o is None: continue
            R.objs.append(o); me=o.data; o.shape_key_add(name='Basis'); base=_coords(F,T0,us); wh=np.full(len(us),9e6,'f'); xs,ys=F.xs[k[1]],F.ys[k[0]]; edge=_ss(0,.02,np.minimum(np.minimum(xs-xs[0],xs[-1]-xs)[None],np.minimum(ys-ys[0],ys[-1]-ys)[:,None]))
            for ei,e in enumerate(sorted(g,key=lambda e:e[7])):
                f=e[7]; kk=F.win(*box(e)); t0=F.T.copy(); w0=F.W.copy(); hm=np.zeros_like(F.T); hm[kk]=do(e,kk); z=np.zeros_like(F.T); z[k]=edge; F.T[:]=t0+(F.T-t0)*z; dz=(F.T-t0).ravel()[us]; H=hm.ravel()[us]
                for nm,mk,ks,dl in(('heel',H,((f-1,0),(f+1,.62),(f+3,1.05),(f+6,1)),0),('fore',1-H,((f+1,0),(f+3,.35),(f+6,.95),(f+9,1.04),(f+13,1)),3)):
                    s=o.shape_key_add(name=f's{gi}_{ei}_{nm}'); s.slider_max=1.5; c=base.copy(); c[:,2]+=dz*mk; s.data.foreach_set('co',c.ravel())
                    for ff,v in ks: s.value=v; s.keyframe_insert('value',frame=ff)
                    a=(np.abs(dz)>.0006)&(mk>.5)&(wh>8e6); wh[a]=f+dl
                wd=np.zeros_like(F.W); wd[kk]=np.clip(F.W[kk]-w0[kk],0,3); x=_bits(F,'footprints_newbits',wd,38*crumbs,clod,rg,.0060); y=_bits(F,'footprints_newslush',wd*(.3+F.P),24*crumbs*(.3+.7*slush),wetc,rg,.0055)
                for q in(x,y):
                    if q: _hide(q,f+3); R.objs.append(q)
                if kick: c_,s_=math.cos(e[2]+F.ang),math.sin(e[2]+F.ang); px,py=F.world(e[0],e[1]); zz=F.height(px,py)+.012; _fly(R,f+1,px-.4*L*c_,py-.4*L*s_,zz,3*kick,-.1*c_,-.1*s_,.5,.15,clod,.0055,rd); _fly(R,f+5,px+.45*L*c_,py+.45*L*s_,zz,5*kick,.22*c_,.22*s_,.6,.15,wetc if slush>.5 else clod,.006,rd)
            for nm,a in(('when',wh),('th1',F.T.ravel()[us]),('press1',F.P.ravel()[us]),*((n_+'1',a_.ravel()[us]) for n_,a_ in _dw(F,F.T,F.P))): me.attributes[nm].data.foreach_set('value',np.asarray(a,'f'))
            _clock(o)
        P1=F.P.copy(); F.P[:]=0; o,_=_mesh('footprints_trail',F,T0,keep,mat,NR,True); F.P[:]=P1; R.obj=o; o and R.objs.append(o)
    R.steps=[(*F.world(e[0],e[1]),e[2]+F.ang,e[3],e[7]) for e in ST]; print(f'脚印 {shoe} {n}步 格{F.near*1000:.1f}毫米 顶点{sum(len(o.data.vertices) for o in R.objs if o.type=="MESH" and o.name.startswith(("footprints_trail","footprints_step")))}'); return R
def knees(ground=None,path=((0,0),(0,1.8)),width=.28,knee=.12,depth=.024,snow=.03,slush=.5,frames=None,seed=1,toes=True,pile=1.,stages=14,margin=.46,near=.005,crumbs=1.,tint=(.80,.835,.88),sink=False,mat=None):
    """render script"""
    F=_Strip(ground,path,margin,snow,slush,near,seed,ends=.45,sink=sink); mat=_usemat(mat,frames is not None) if mat else _snowmat(tint,slush); rg=np.random.default_rng(seed); X,Y,nx,ny=F.X,F.Y,F.nx,F.ny; R=SimpleNamespace(obj=None,objs=[],height=F.height,strip=F); T0=F.T.copy(); w=_ss(0,.10,F.e)

    S=np.zeros_like(X); U=np.zeros_like(X); best=np.full(X.shape,9e9); acc=0; ns=len(F.L)-1
    for i,(p,q) in enumerate(zip(F.L,F.L[1:])):
        e=q-p; l=np.hypot(*e); e=e/max(l,1e-9); t=(X-p[0])*e[0]+(Y-p[1])*e[1]; tc=np.clip(t,None if i==0 else 0,None if i==ns-1 else l); dd=np.hypot(X-p[0]-tc*e[0],Y-p[1]-tc*e[1]); m=dd<best; best=np.where(m,dd,best); S=np.where(m,acc+tc,S); U=np.where(m,(X-p[0])*e[1]-(Y-p[1])*e[0],U); acc+=l
    n5=_fbm(nx,ny,5,1,2); n13=_fbm(nx,ny,13,2,2); n30=_fbm(nx,ny,30,3,2); c,r=_cell(nx,ny,38,2); chunk=np.clip(1-c*1.25,0,1)**.7*(r>.3); c2,r2=_cell(nx,ny,105,4); fine=np.clip(1-c2*1.3,0,1)*(r2>.3); U=U+.016*_vn(S+.4*np.sign(U),0*S,1.6,3)+.006*_vn(S,np.sign(U),5,5); E=np.abs(np.abs(U)-width/2)-knee/2*(.92+.16*_vn(S,np.sign(U)*2,2.4,1))-.010*n5-.005*n30; inn=1-_ss(-.008,.005,E); start=_ss(-.05,.14,S+.05*n5); th=np.maximum(T0,0)
    groove=np.clip(th-min(depth*1.05,snow)+.0011*_vn(U,S*.02,170,1)+.0009*_vn(U,S*.03,420,2)+.0016*n30+.0022*np.clip(n13,0,1)+.004*chunk*(r>.82),.0004,None); berm=(np.exp(-((E-.022)/.020)**2)*(.012+.009*n13+.015*chunk+.004*fine)+np.exp(-((E-.055)/.03)**2)*.006*chunk*(r>.6))*_ss(0,.012,E)*_ss(0,.02,th)*(.6+.5*slush)*(snow/.03)
    if toes: ET=np.abs(np.abs(U)-width/2-.02)-.017-.004*n30; it=(1-_ss(-.006,.005,ET))*.6
    N=1 if frames is None else max(3,int(stages)); states=[]
    for i in range(1,N+1):
        s1=acc*i/N; on=start*(1-_ss(s1-.03,s1+.01,S+.012*n13)); grow=(.25+.75*i/N)*pile*(snow/.03); T=T0+((np.minimum(groove,T0)-T0)*inn+berm)*on
        if toes: tn=it*_ss(-.62,-.45,S)*(1-_ss(s1-.50,s1-.44,S))*(1-inn*on); T=T-tn*np.minimum(depth*.6,th*.7)+.004*np.exp(-((ET-.010)/.008)**2)*(tn>.01)*(T0>.006)*w*np.clip(.5+n30,0,1.5)
        for sg in(-1,1): rr=np.hypot((U-sg*width/2)/1.25,(S-s1-.055)/np.where(S>s1+.055,1.15,.62))*(1+.16*n13); T=np.maximum(T,T0+w*grow*(.058*np.exp(-(rr/.070)**2.4)*(1+.22*n13)+(.018*chunk+.005*fine)*np.exp(-(rr/.12)**4)))
        rd=np.exp(-((S-s1-.080+.5*U**2+.02*n5)/.038)**2)*np.exp(-(np.abs(U)/(width/2+.13))**4); T=np.maximum(T,T0+w*grow*rd*(.022+.010*n13+.016*chunk+.004*fine)); states.append(T.astype('f'))
    F.T=states[-1]; raised=_ss(.003,.012,F.T-T0); on=start*(1-_ss(acc-.03,acc+.01,S)); film=_ss(-.25,.45,_vn(U*1.,S*.10,30,3)+.5*_fbm(nx,ny,6,4,2)); P1=np.clip(inn*on*(.55+.45*film)+(it*.8*_ss(-.62,-.45,S)*(1-_ss(acc-.50,acc-.44,S)) if toes else 0),0,1)*(1-raised); F.C=np.clip(F.C*(1-.5*raised)+.25*raised*slush,0,1).astype('f'); F.W=(.05*w+1.2*np.clip(raised,0,1)+.8*np.exp(-np.abs(E-.02)/.025)*on).astype('f')
    clod=_clods(tint,slush,(.05,.05)); wetc=_clods(tint,slush,(.75,.5))
    if frames is None: F.P=P1.astype('f'); o,_=_mesh('footprints_knees',F,F.T,_keep(F.T),mat,_normals(F,F.B+F.T),True)
    else:
        f0,f1=frames; o,us=_mesh('footprints_knees',F,T0,_keep(np.maximum(T0,F.T)),mat,_normals(F,F.B+T0),False); o.shape_key_add(name='Basis'); ts=[f0+(f1-f0)*(1-math.sqrt(max(0,1-i/N))) for i in range(N+1)]
        for i,T in enumerate(states):
            s=o.shape_key_add(name=f'slide{i}'); s.data.foreach_set('co',_coords(F,T,us).ravel())
            for ff,v in((ts[i],0),(ts[i+1],1),*(((ts[i+2],0),) if i<N-1 else ())): s.value=v; s.keyframe_insert('value',frame=ff)
        wh=np.interp(np.clip(S-.05,0,acc),np.linspace(0,acc,N+1),ts)-2
        for nm,a in(('when',wh),('th1',F.T),('press1',P1),*((n_+'1',a_) for n_,a_ in _dw(F,F.T,P1))): o.data.attributes[nm].data.foreach_set('value',a.ravel()[us].astype('f'))
        _clock(o)
    R.obj=o; R.objs.append(o)
    for c_,nm,k,big in((clod,'crumbs',900,.0085),(wetc,'slushbits',420,.0075)):
        near_=np.exp(-((S-acc)/.35)**2)
        for part,wt,f in((('',F.W,None),) if frames is None else ((('_a',F.W*(1-near_)*(S<acc*.6),(frames[0]+frames[1])/2),('_b',F.W*near_,frames[1]-1)))): x=_bits(F,f'footprints_{nm}{part}',wt*(1 if nm=='crumbs' else .4+P1),k*crumbs*acc/1.8*(1 if frames is None else .5),c_,rg,big,3.6); x and (R.objs.append(x),f and _hide(x,f))
    print(f'膝盖滑痕 {acc:.2f}米 顶点{len(o.data.vertices)}'); return R
