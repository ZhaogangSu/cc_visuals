"""render script"""
import bpy, math, random
import numpy as np
from mathutils import Vector, Euler
FPS=30
_rs=np.random.RandomState(1919); _P=np.concatenate([_rs.permutation(512)]*3); _A=_rs.uniform(0,2*np.pi,512); _GX,_GY=np.cos(_A),np.sin(_A); _U=_rs.uniform(0,1,512)
def _ns(x,y,s=0):
    """render script"""
    x=np.asarray(x,float)+s*17.31; y=np.asarray(y,float)-s*9.77; xi=np.floor(x).astype(int); yi=np.floor(y).astype(int); fx=x-xi; fy=y-yi
    def g(a,b): h=_P[(_P[(xi+a)&511]+yi+b)&511]; return _GX[h]*(fx-a)+_GY[h]*(fy-b)
    u=fx*fx*fx*(fx*(fx*6-15)+10); v=fy*fy*fy*(fy*(fy*6-15)+10); a=g(0,0); b=g(1,0); c=g(0,1); d=g(1,1)
    return 1.5*((a+(b-a)*u)*(1-v)+(c+(d-c)*u)*v)
def _fbm(x,y,s=0,o=4,r=.5):
    t=0; a=1; k=1
    for i in range(o): t=t+a*_ns(np.asarray(x)*k,np.asarray(y)*k,s+i*3.7); a*=r; k*=2.03
    return t
def _cell(x,y,s=0):
    """render script"""
    x=np.asarray(x,float)+s*5.13; y=np.asarray(y,float)+s*8.21; xi=np.floor(x).astype(int); yi=np.floor(y).astype(int); D=np.full(x.shape,9.); R=np.zeros(x.shape)
    for a in(-1,0,1):
        for b in(-1,0,1):
            h=_P[(_P[(xi+a)&511]+yi+b)&511]; d=np.hypot(xi+a+_U[h]-x,yi+b+_U[_P[h]]-y); m=d<D; D=np.where(m,d,D); R=np.where(m,_U[_P[h+7]],R)
    return D,R
def _ss(a,b,x): t=np.clip((np.asarray(x)-a)/(b-a),0,1); return t*t*(3-2*t)
def _outline(L=.300):
    """render script"""
    t=np.linspace(0,1,52); kt=[0,.16,.30,.45,.64,.74,.88,1]
    def side(ball,waist,big):
        v=np.interp(t,kt,[.033,.033,waist*1.04,waist,ball*.985,ball,ball*big,ball*big*.9]); f=np.hanning(13); v=np.convolve(np.pad(v,6,'edge'),f/f.sum(),'valid'); v=v*np.sqrt(np.clip(1-(np.clip(.12-t,0,1)/.12)**2,0,1)); u=np.clip((t-.73)/.27,0,1); return v*np.clip(1-u**1.9,0,1)**(1/1.55)
    bend=.006*np.sin(np.pi*t); y=(t-.5)*L+.012; return np.concatenate([np.stack([side(.0484,.033,.95)-bend,y],1),np.stack([-side(.0456,.024,1.)-bend,y],1)[::-1][1:-1]])
_OL=_outline()
def _sole(u,v):
    """render script"""
    u,v=np.broadcast_arrays(np.asarray(u,float),np.asarray(v,float)); best=np.full(u.shape,9.); ins=np.zeros(u.shape,bool)
    for (ax,ay),(bx,by) in zip(_OL,np.roll(_OL,-1,0)):
        dx,dy=bx-ax,by-ay; q=np.clip(((u-ax)*dx+(v-ay)*dy)/max(1e-12,dx*dx+dy*dy),0,1); best=np.minimum(best,(u-ax-q*dx)**2+(v-ay-q*dy)**2)
        if abs(dy)>1e-9: ins^=((ay>v)!=(by>v))&(u<(bx-ax)*(v-ay)/dy+ax)
    e=np.sqrt(best); return np.where(ins,-e,e),v<-.058

class Ground: pass

def _axis(c,half,hot0,hot1,fine,grow=1.032,mx=.45):
    a=list(np.arange(hot0,hot1+fine*.5,fine)); s=fine
    while a[-1]<c+half: s=min(mx,s*grow); a.append(a[-1]+s)
    s=fine; b=[]; x=hot0
    while x>c-half: s=min(mx,s*grow); x-=s; b.append(x)
    return np.array(b[::-1]+a)

def _raw(x,y,G):
    """render script"""
    s=G.seed; c,r=_cell(x*95,y*95,s); asp=-.0008+.0016*np.sqrt(np.clip(1-c*1.5,0,1))*(.4+.6*r)+.006*_fbm(x*.55,y*.55,s+1,3); crack=.0035*_ss(.055,.0,np.abs(_fbm(x*.42+2,y*.42,s+9,4,.55)))
    T=.021+.015*_fbm(x*.8,y*.8,s+2,4,.52)
    fresh=np.clip(_ss(-.25,.35,_fbm(x*.62,y*.62,s+31,3))*.75+.55*G.path*np.exp(-((x-G.cx)/.95)**2),0,.92)
    T=T+.0065*_fbm(x*5.5,y*5.5,s+3,3)*(1-.72*fresh)+.0022*fresh*_ns(x*2.2+.6*_ns(x*1.1,y*1.1,s+33),y*9,s+32)
    T=T+G.path*.016*np.exp(-((x-G.cx)/.75)**2)

    comp=np.zeros_like(x); ridge=np.zeros_like(x); tread=np.zeros_like(x)
    for k,(x0,b,ph,dep) in enumerate(G.ruts):
        cc=x0+b*np.sin((y-48)*.16+ph)+.05*_ns(y*.5,y*0+k,s)
        for sd in(-.80,.80):
            d=x-(cc+sd); ad=np.abs(d)+.014*_ns(x*7,y*7,s+k); m=1-_ss(.088,.118,ad); comp=np.maximum(comp,m*dep); ridge+=dep*np.exp(-((ad-.142)/.030)**2)*(.012+.010*_fbm(x*9,y*9,s+k+4,3));
            t=np.clip(1-np.abs(((y+np.abs(d)*.7)/.034)%1-.5)*3.6,-.6,1); lug=np.where(np.abs(np.abs(d)-.04)<.006,-1,t); tread=np.where(m>.5,np.maximum(tread,lug*dep*(.45+.55*_ss(-.3,.4,_ns(x*1.3,y*1.3,s+k+20)))),tread)
    T=T*(1-.72*comp)+ridge+.0030*tread*comp

    dirt=np.zeros_like(x)
    for px,py,an,sg,dp in G.old:
        i0,i1=np.searchsorted(x[0],(px-.25,px+.25)); j0,j1=np.searchsorted(y[:,0],(py-.28,py+.28)); m=(slice(j0,j1),slice(i0,i1))
        if i0==i1 or j0==j1: continue
        dx,dy=x[m]-px,y[m]-py; ca,sa=math.cos(an),math.sin(an); u,v=(dx*ca+dy*sa)*sg,-dx*sa+dy*ca; e,_=_sole(u,v); e=e+.006*_ns(x[m]*28,y[m]*28,s+5); q=1-_ss(-.012,.010,e); T[m]=T[m]*(1-q*dp)+.008*dp*np.exp(-((e-.020)/.013)**2)*(.6+.8*_ns(x[m]*22,y[m]*22,s+6)); dirt[m]=np.maximum(dirt[m],q*.6*dp)

    c,r=_cell(x*15+.35*_ns(x*9,y*9,s),y*15,s+3); lump=np.clip(1-c*1.35,0,1)**.8*(r>.55)*(r-.4)*(1-.85*fresh); T=T+.017*lump*_ss(.10,.45,_fbm(x*1.1,y*1.1,s+8,3))*(1-.8*comp)
    T=T+.0016*(1-.6*fresh)*_fbm(x*42,y*42,s+11,3,.6)*_ss(.002,.012,T)
    asp=asp-crack*(1-_ss(.004,.018,T)); thin=_ss(.0,.006,T); snow=np.maximum(T,0)
    h=asp+snow

    lev=.0085+.006*_ns(x*.35,y*.35,s+13)+.0045*comp; ice=_ss(-.0005,.0022,lev-h)*_ss(-.15,.12,_fbm(x*.6,y*.6,s+14,3)+.42*comp-.05); h=h+(np.maximum(h,lev+.0004*_ns(x*3,y*3,s))-h)*ice
    for px,py,rx,ry in G.puddles:
        e=np.hypot((x-px)/rx,(y-py)/ry)-1+.30*_fbm(x*4.2,y*4.2,s+21,3)+.05*_ns(x*24,y*24,s+22); q=1-_ss(-.10,.06,e); lv=.0125+.0005*_ns(x*5,y*5,s+23)+.00022*_ns(x*31,y*31,s+24)
        h=h+(lv-h)*q; ice=np.maximum(ice,1-_ss(-.16,-.02,e)); snow=snow*(1-q); thin=np.maximum(thin*(1-q),.9*np.exp(-((e+.03)/.06)**2)); dirt=dirt*(1-q)
    dirt=dirt*(1-.6*fresh); dirt=np.clip(dirt+.55*comp+.45*_ss(.0,.7,_fbm(x*.9,y*.9,s+15,4))+.5*(1-_ss(.004,.016,snow))*thin,0,1)
    return h,thin*(1-.75*ice),ice,dirt,np.clip(.75*comp*thin,0,1)

def _mat(tile=False):
    n='ICE19_踩过' if tile else 'ICE19_雪地'; m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; N=nt.nodes; L=nt.links; b=N['Principled BSDF']; P=b.inputs
    def M(op,a,b_=None,c=None,clamp=False):
        q=N.new('ShaderNodeMath'); q.operation=op; q.use_clamp=clamp
        for i,v in enumerate((a,b_,c)):
            if v is None: continue
            if hasattr(v,'links'): L.new(v,q.inputs[i])
            else: q.inputs[i].default_value=v
        return q.outputs[0]
    def rng(x,a,b_,c=0,d=1,sm=True):
        q=N.new('ShaderNodeMapRange'); q.interpolation_type='SMOOTHSTEP' if sm else 'LINEAR'; L.new(x,q.inputs[0])
        for i,v in enumerate((a,b_,c,d)): q.inputs[i+1].default_value=v
        return q.outputs[0]
    def mix(f,a,c):
        q=N.new('ShaderNodeMix'); q.data_type='RGBA'
        for k,v in((0,f),(6,a),(7,c)):
            if hasattr(v,'links'): L.new(v,q.inputs[k])
            else: q.inputs[k].default_value=v
        return q.outputs[2]
    g=N.new('ShaderNodeNewGeometry'); pos=g.outputs['Position']
    def noise(sc,det=4,rough=.6):
        q=N.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value=sc; q.inputs['Detail'].default_value=det; q.inputs['Roughness'].default_value=rough; L.new(pos,q.inputs['Vector']); return q.outputs[0]
    def vor(sc,feat='F1'):
        q=N.new('ShaderNodeTexVoronoi'); q.inputs['Scale'].default_value=sc; q.feature=feat; L.new(pos,q.inputs['Vector']); return q
    a=N.new('ShaderNodeVertexColor'); a.layer_name='冰雪'; col=a.outputs[0]; pk=a.outputs[1]
    if tile:
        a2=N.new('ShaderNodeVertexColor'); a2.layer_name='踩后'; tm=N.new('ShaderNodeAttribute'); tm.attribute_name='几时'; clk=N.new('ShaderNodeValue'); clk.name='钟'
        w=rng(M('SUBTRACT',clk.outputs[0],tm.outputs['Fac']),-1.,.5); col=mix(w,a.outputs[0],a2.outputs[0]); pk=M('ADD',M('MULTIPLY',pk,M('SUBTRACT',1,w)),M('MULTIPLY',a2.outputs[1],w))
    sp=N.new('ShaderNodeSeparateColor'); L.new(col,sp.inputs[0]); snow,ice,dirt=sp.outputs
    n1=noise(26,7,.65); n2=noise(210,4,.6); n3=noise(3.1,5,.6)
    edge=M('ADD',snow,M('MULTIPLY',M('SUBTRACT',n1,.5),1.3)); sn=rng(edge,.32,.62)
    dr=M('ADD',M('MULTIPLY',dirt,.8),M('MULTIPLY',M('SUBTRACT',n3,.5),.5),clamp=True)
    sc=mix(dr,(.82,.86,.91,1),(.33,.34,.36,1)); sc=mix(rng(n2,.66,.74,0,.30),sc,(.13,.12,.115,1))
    pn=M('MULTIPLY',pk,rng(n1,.30,.52,.55,1.)); sc=mix(pn,sc,(.60,.72,.80,1))
    wt=M('MULTIPLY',rng(noise(1.5,5,.62),.44,.60),M('SUBTRACT',1,M('MULTIPLY',pk,.6))); sc=mix(M('MULTIPLY',wt,.62),sc,(.25,.30,.36,1))
    v1=vor(210); asp=mix(rng(v1.outputs['Distance'],.1,.6),(.052,.052,.054,1),(.009,.009,.010,1)); asp=mix(M('MULTIPLY',rng(n1,.45,.7),.35),asp,(.17,.175,.18,1))
    base=mix(sn,asp,sc); bub=vor(330); white=M('MULTIPLY',rng(bub.outputs['Distance'],.34,.14),rng(n3,.48,.62))
    wetice=mix(M('MAXIMUM',rng(n1,.44,.70,0,.5),M('MULTIPLY',white,.55)),(.016,.018,.021,1),(.30,.34,.37,1)); ic=rng(M('ADD',ice,M('MULTIPLY',M('SUBTRACT',n1,.5),.35)),.35,.65); base=mix(M('MULTIPLY',ic,.90),base,wetice); L.new(base,P['Base Color'])
    ro=M('ADD',M('MULTIPLY',sn,.28),M('ADD',.40,M('MULTIPLY',M('SUBTRACT',n1,.5),.5))); ro=M('ADD',M('MULTIPLY',ro,M('SUBTRACT',1,pn)),M('MULTIPLY',pn,rng(n1,.3,.7,.20,.42))); ro=M('SUBTRACT',ro,M('MULTIPLY',M('MULTIPLY',wt,sn),rng(n1,.32,.64,.40,.12)))
    ro=M('ADD',M('MULTIPLY',ro,M('SUBTRACT',1,ic)),M('MULTIPLY',ic,rng(n1,.35,.7,.055,.30))); L.new(ro,P['Roughness'])
    P['Specular IOR Level'].default_value=.45; P['IOR'].default_value=1.33; L.new(M('MULTIPLY',M('ADD',M('MULTIPLY',sn,M('ADD',.35,M('MULTIPLY',pn,.35))),M('MULTIPLY',ic,.15)),1.),P['Subsurface Weight']); P['Subsurface Radius'].default_value=(.55,.80,1.); P['Subsurface Scale'].default_value=.009
    L.new(M('MULTIPLY',pn,.35),P['Coat Weight']); P['Coat Roughness'].default_value=.16; P['Coat IOR'].default_value=1.31
    n4=noise(620,3,.7); hh=M('ADD',M('MULTIPLY',n2,.6),M('ADD',M('MULTIPLY',n4,.30),M('MULTIPLY',v1.outputs['Distance'],-.35))); bp=N.new('ShaderNodeBump'); bp.inputs['Distance'].default_value=.0030; L.new(M('SUBTRACT',.80,M('MAXIMUM',M('MULTIPLY',ic,.76),M('MULTIPLY',pn,.62))),bp.inputs['Strength']); L.new(hh,bp.inputs['Height']); L.new(bp.outputs[0],P['Normal'])

    v2=vor(520); rn=N.new('ShaderNodeVectorMath'); rn.operation='MULTIPLY_ADD'; L.new(v2.outputs['Color'],rn.inputs[0]); rn.inputs[1].default_value=(1.5,1.5,.9); rn.inputs[2].default_value=(-.75,-.75,.25); nm=N.new('ShaderNodeVectorMath'); nm.operation='NORMALIZE'; L.new(rn.outputs[0],nm.inputs[0])
    gl=N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.20; gl.inputs[0].default_value=(1,1,1,1); L.new(nm.outputs[0],gl.inputs['Normal']); sel=N.new('ShaderNodeSeparateColor'); L.new(v2.outputs['Color'],sel.inputs[0])
    w=M('MULTIPLY',M('MULTIPLY',rng(sel.outputs[2],.70,.74),rng(v2.outputs['Distance'],.42,.30)),M('MULTIPLY',M('MULTIPLY',sn,M('SUBTRACT',1,M('MAXIMUM',ic,pn))),.36)); mx=N.new('ShaderNodeMixShader'); L.new(w,mx.inputs[0]); L.new(b.outputs[0],mx.inputs[1]); L.new(gl.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],N['Material Output'].inputs[0])
    if tile:
        S=bpy.context.scene; v=clk.outputs[0]
        for f in(0,S.frame_end+2): v.default_value=f; v.keyframe_insert('default_value',frame=f)
        for ly in nt.animation_data.action.layers:
            for st in ly.strips:
                for bg in st.channelbags:
                    for fc in bg.fcurves:
                        for k in fc.keyframe_points: k.interpolation='LINEAR'
    return m

def _build(name,X,Y,Z,cols,mt,keep=None,col=None):
    """render script"""
    ny,nx=X.shape; idx=np.arange(nx*ny).reshape(ny,nx); q=np.stack([idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]],-1).reshape(-1,4)
    if keep is not None: q=q[keep.reshape(-1)]
    me=bpy.data.meshes.new(name); me.vertices.add(nx*ny); me.vertices.foreach_set('co',np.stack([X,Y,Z],-1).astype('f').ravel()); n=len(q); me.loops.add(n*4); me.loops.foreach_set('vertex_index',q.astype('i').ravel()); me.polygons.add(n); me.polygons.foreach_set('loop_start',np.arange(0,n*4,4,dtype='i')); me.polygons.foreach_set('use_smooth',np.ones(n,bool))
    me.update(calc_edges=True)
    for nm,c in cols.items():
        if c[0] is None: continue
        if len(c)==1: at=me.attributes.new(nm,'FLOAT','POINT'); at.data.foreach_set('value',np.asarray(c[0]).astype('f').ravel())
        else: at=me.color_attributes.new(nm,'FLOAT_COLOR','POINT'); at.data.foreach_set('color',np.stack([*c]+([np.ones_like(c[0])] if len(c)<4 else []),-1).astype('f').ravel())
    me.materials.append(mt); o=bpy.data.objects.new(name,me); (col or bpy.context.scene.collection).objects.link(o); return o

def ground(center=(0,57.5),size=(34,24),z=-.03,hot=(-1.25,1.25,49.0,62.6),fine=(.0085,.0115),seed=3,path=1.,ruts=None,old=130,hide=True,puddles=(),clear=0.):
    """render script"""
    G=Ground(); G.seed=seed; G.z0=z; G.path=path; G.cx=(hot[0]+hot[1])/2; G.hot=hot; G.puddles=puddles; r=random.Random(seed*7+1); G.col=bpy.context.scene.collection
    G.ruts=ruts or [(-2.35,.22,.4,.95),(1.55,.30,2.1,.9),(-.55,.35,4.0,.55),(5.2,.4,1.,.9),(-6.6,.5,3.,.9),(9.4,.4,5.,.8),(-10.5,.4,.2,.8)]
    G.old=[(r.gauss(G.cx,2.0),r.uniform(center[1]-size[1]/2,center[1]+size[1]/2),r.gauss(0,.45)+(math.pi if r.random()<.5 else 0),r.choice((-1,1)),r.uniform(.45,.9)) for _ in range(old)]; G.old=[q for q in G.old if abs(q[0]-G.cx)>clear]
    xs=_axis(center[0],size[0]/2,hot[0],hot[1],fine[0]); ys=_axis(center[1],size[1]/2,hot[2],hot[3],fine[1]); G.xs,G.ys=xs,ys; X,Y=np.meshgrid(xs,ys); H,s,i,d,pk=_raw(X,Y,G)
    e=np.minimum(np.minimum(X-xs[0],xs[-1]-X),np.minimum(Y-ys[0],ys[-1]-Y)); H=H+.004; H=H-.03*(1-_ss(0,.8,e))
    G.X,G.Y,G.H=X,Y,H; G.H2=H.copy(); G.W=np.full(H.shape,1e9); G.cols=(s,i,d,pk); G.keep=np.ones((len(ys)-1,len(xs)-1),bool); G.tiles=[]; G.mat=_mat(); G.tmat=None; G.obj=None; _static(G)
    if hide and '停车场地面' in bpy.data.objects:
        o=bpy.data.objects['停车场地面']; me=o.data
        o.location.z-=.035
        for n in('LOOK_SLUSH','LOOK_BERM'):
            if n in bpy.data.objects: bpy.data.objects[n].hide_render=True
    def zz(x,y,after=False):
        A=G.H2 if after else G.H; i=int(np.clip(np.searchsorted(xs,x)-1,0,len(xs)-2)); j=int(np.clip(np.searchsorted(ys,y)-1,0,len(ys)-2)); u=(x-xs[i])/(xs[i+1]-xs[i]); v=(y-ys[j])/(ys[j+1]-ys[j]); return float(z+(A[j,i]*(1-u)+A[j,i+1]*u)*(1-v)+(A[j+1,i]*(1-u)+A[j+1,i+1]*u)*v)
    def when(x,y): return float(G.W[int(np.clip(np.searchsorted(ys,y)-1,0,len(ys)-2)),int(np.clip(np.searchsorted(xs,x)-1,0,len(xs)-2))])
    G.when=when; G.z=zz; print('冰雪地',X.size,'点'); return G
def _static(G):
    if G.obj: me=G.obj.data; bpy.data.objects.remove(G.obj); bpy.data.meshes.remove(me)
    G.obj=_build('冰雪地',G.X,G.Y,G.H+G.z0,{'冰雪':G.cols},G.mat,G.keep)

def _tile(G,x0,x1,y0,y1,sub):
    """render script"""
    i0,i1=np.clip(np.searchsorted(G.xs,(x0,x1)),1,len(G.xs)-2); j0,j1=np.clip(np.searchsorted(G.ys,(y0,y1)),1,len(G.ys)-2)
    if not G.keep[j0:j1,i0:i1].all():
        ok=G.keep[j0:j1,i0:i1].all(1);
        if not ok.any(): return None
        k=np.flatnonzero(ok); run=max(np.split(k,np.flatnonzero(np.diff(k)>1)+1),key=len); j0,j1=j0+run[0],j0+run[-1]+1
    G.keep[j0:j1,i0:i1]=False; f=lambda a,p,q: np.interp(np.arange((q-p)*sub+1)/sub,np.arange(q-p+1),a[p:q+1]); xs,ys=f(G.xs,i0,i1),f(G.ys,j0,j1); X,Y=np.meshgrid(xs,ys)
    def up(A):
        B=A[j0:j1+1,i0:i1+1]; C=np.stack([np.interp(np.arange((i1-i0)*sub+1)/sub,np.arange(i1-i0+1),r) for r in B]); return np.stack([np.interp(np.arange((j1-j0)*sub+1)/sub,np.arange(j1-j0+1),c) for c in C.T]).T
    H0,s,i,d,pk=_raw(X,Y,G); H0=H0+.004; C0=(s,i,d,pk); L=up(G.H); e=np.minimum(np.minimum(X-X[0,0],X[0,-1]-X),np.minimum(Y-Y[0,0],Y[-1,0]-Y)); w=_ss(0,.02,e); H0=L+(H0-L)*w
    return dict(X=X,Y=Y,H=H0,C=C0,w=_ss(0,.03,e),ij=(i0,i1,j0,j1),sub=sub)
def _finish(G,t,name,states,after,when):
    if G.tmat is None: G.tmat=_mat(True)
    o=_build(name,t['X'],t['Y'],t['H']+G.z0,{'冰雪':t['C'],'踩后':after,'几时':(when,)},G.tmat); o.shape_key_add(name='原'); ks=[]
    for k,Z in enumerate(states):
        kb=o.shape_key_add(name=f's{k}'); kb.data.foreach_set('co',np.stack([t['X'],t['Y'],Z+G.z0],-1).astype('f').ravel()); ks.append(kb)
    i0,i1,j0,j1=t['ij']; q=t['sub']; A=states[-1][::q,::q]; B=np.broadcast_to(when,t['X'].shape)[::q,::q]; m=np.abs(A-G.H[j0:j1+1,i0:i1+1])>.0015; G.H2[j0:j1+1,i0:i1+1]=A; G.W[j0:j1+1,i0:i1+1]=np.where(m,B,G.W[j0:j1+1,i0:i1+1]); G.tiles.append(o); return o,ks
def _linear(o):
    a=o.data.shape_keys.animation_data.action
    for ly in a.layers:
        for st in ly.strips:
            for bg in st.channelbags:
                for fc in bg.fcurves:
                    for k in fc.keyframe_points: k.interpolation='LINEAR'

def footprints(G,points,depth=1.,sub=3):
    """render script"""
    out=[]
    for n,p in enumerate(points):
        f,x,y,sd,an=p[:5]; sm=p[5] if len(p)>5 else 0; t=_tile(G,x-.20,x+.20,y-.30,y+.28+sm,sub)
        if t is None: continue
        X,Y,H,w=t['X'],t['Y'],t['H'],t['w']; s,i,d,pk=t['C']; dx,dy=X-x,Y-y; ca,sa=math.cos(an),math.sin(an); u,v=(dx*ca+dy*sa)*sd,-dx*sa+dy*ca
        e,heel=_sole(u,v)
        if sm:
            for q in np.linspace(0,sm,6)[1:]: e2,h2=_sole(u,v-q); heel=np.where(e2<e,h2,heel); e=np.minimum(e,e2)
        e=e+.0022*_ns(X*60,Y*60,n)+.0012*_ns(X*150,Y*150,n+4); inn=1-_ss(-.0035,.0030,e); thick=np.clip(H-.004,0,.05)*(.25+.75*s)
        waist=np.exp(-((v+.030)/.026)**4)*(0 if sm>.05 else 1)
        floor=H-thick*.80*depth*(1-.62*waist)-.0012+.0011*_ns(X*70,Y*70,n+2)+.0010*np.clip(np.sin(v*2*np.pi/.0085),-.2,.6)*heel+np.where(heel,-.0015,0)
        c,r=_cell(X*85,Y*85,n+1); crumb=np.clip(1-c*1.4,0,1)*(r>.35)
        rim=np.exp(-((e-.0085)/.0075)**2)*thick*(.42+.45*_ns(X*34,Y*34,n+3)+.55*crumb)+_ss(.055,.012,e)*_ss(.002,.006,e)*crumb*.005*(r>.62)
        kick=np.exp(-(u/.040)**2-((v+.048)/.010)**2)*thick*.35*(.5+crumb)*inn
        Z=H+(np.where(inn>0,H+(floor-H)*inn,H)-H+np.maximum(rim,0)*(1-inn)+kick)*w
        bare=_ss(.15,-.35,_fbm(X*17,Y*17,n,3)+.9*(thick/.03)-.55)
        A=(np.clip(np.maximum(s*(1-inn*.75*bare),.9*_ss(.03,.004,e)*(1-inn)*_ss(.004,.012,thick)),0,1),np.clip(i*(1-inn)+inn*bare*.55,0,1),np.clip(d*(1-.75*_ss(.04,.0,e)),0,1),np.clip(pk*(1-inn)+inn*(1-bare),0,1))
        o,k=_finish(G,t,f'鞋印{n}',[H+(Z-H)*1.12,Z],A,np.full(X.shape,float(f)))
        for kb,K in((k[0],((f-1,0),(f+1,1),(f+4,0))),(k[1],((f+1,0),(f+4,1)))):
            for ff,vv in K: kb.value=vv; kb.keyframe_insert('value',frame=ff)
        _linear(o); out.append(o)
    _static(G); return out

def knees(G,path,kd=.135,width=.060,stages=16,sub=2,pile=1.,margin=.42):
    """render script"""
    P=np.array(path,float); fr,px,py=P.T; ya,yb=py[0],py[-1]; t=_tile(G,px.min()-kd-margin,px.max()+kd+margin,ya-.35,yb+.42,sub)
    if t is None: raise ValueError('滑痕跟别的块叠了')
    X,Y,H,w=t['X'],t['Y'],t['H'],t['w']; s,i,d,pk=t['C']; cx=np.interp(Y,py,px); thick=np.clip(H-.004,0,.05)*(.25+.75*s); n5=_ns(X*5,Y*5,41); n13=_ns(X*13,Y*13,42); n30=_ns(X*30,Y*30,43); cc,cr=_cell(X*38+.4*n13,Y*38,5); chunk=np.clip(1-cc*1.15,0,1)*np.clip(cr*1.9-.45,0,1.3); cb,rb=_cell(X*17+.5*n13,Y*17+.3*n30,7); big=np.clip(1-cb*1.2,0,1)*np.clip(rb*2.6-1.35,0,1.2); c2,r2=_cell(X*105,Y*105,6); fine=np.clip(1-c2*1.3,0,1)*(r2>.3); sx=np.sign(X-cx)
    E=np.abs(X-cx-sx*kd)-width-.010*n5-.0035*n30; inn0=1-_ss(-.007,.005,E); start=_ss(ya-.05,ya+.16,Y+.05*n5)
    streak=.0011*_ns(X*170,Y*2.2,44)+.0008*_ns(X*420,Y*4,45); floor=H-thick*.93-.0010+streak
    berm=(np.exp(-((E-.022)/.020)**2)*(.011+.009*n13+.013*chunk+.024*big+.003*fine)+np.exp(-((E-.055)/.03)**2)*.006*chunk*(cr>.6))*(.55+.45*_ss(0,.02,thick))*(.42+1.0*_ss(-.45,.45,_fbm(sx*3.1+X*.6,Y*2.7,46,3)))
    fall=_ss(.0,.012,E)
    S=[];g=np.linspace(0,1,stages+1)[1:]; F=fr[0]+(fr[-1]-fr[0])*g
    def front(ff): return np.interp(ff,fr,px),np.interp(ff,fr,py)
    for ff,u in zip(F,g):
        x1,y1=front(ff); on=start*(1-_ss(y1-.03,y1+.01,Y+.012*n13)); grow=(.25+.75*(y1-ya)/(yb-ya))*pile; Z=H+((floor-H)*inn0+berm*fall)*on
        for sd in(-1,1):
            r=np.hypot((X-x1-sd*kd)/1.25,(Y-y1-.060)/np.where(Y>y1+.06,1.30,.62))*(1+.16*n13); Z=np.maximum(Z,H+grow*(.054*np.exp(-(r/.092)**2)*(1+.16*n13)+(.008*chunk+.011*big+.004*fine)*np.exp(-(r/.125)**4)))
        rd=np.exp(-((Y-y1-.085+.5*(X-x1)**2+.02*n5)/.040)**2)*np.exp(-((X-x1)/.27)**4); Z=np.maximum(Z,H+grow*rd*(.030+.009*n13+.007*chunk+.010*big+.004*fine)); S.append(H+(Z-H)*w)
    ring=(S[-1]-H); x1,y1=front(fr[-1]); on=start*(1-_ss(y1-.03,y1+.01,Y)); tr=inn0*on; clean=_ss(.004,.016,ring)
    film=_ss(-.25,.35,_fbm(X*26,Y*2.6,48,3)+.35*_ns(X*5,Y*4,49)+.25)
    A=(np.clip(np.maximum(s*(1-tr)+tr*(.10+.80*film),clean),0,1),np.clip(i*(1-clean)*(1-tr*film)+tr*(1-film)*(.75+.35*_ns(X*8,Y*3,47)),0,1),np.clip(d*(1-.85*clean)*(1-.6*tr),0,1),np.clip(pk*(1-clean)*(1-tr)+tr*film,0,1))
    when=np.interp(Y-.05,py,fr); when=np.where(ring>.004,np.minimum(when,fr[-1]),when)
    o,ks=_finish(G,t,'膝盖滑痕',S,A,when); ex=[fr[0]]+list(F)
    for n,kb in enumerate(ks):
        for ff,v in[(ex[n],0),(ex[n+1],1)]+([(ex[n+2],0)] if n<len(ks)-1 else []): kb.value=v; kb.keyframe_insert('value',frame=ff)
    _linear(o); _static(G); return o

def grit(G,chunks=3400,salt=3600,sand=2600,seed=8):
    """render script"""
    R=np.random.RandomState(seed); hx=(G.hot[1]-G.hot[0])/2; S=bpy.context.scene
    base=np.array([(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)],float); tri=np.array([(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)]); cube=np.array([(a,b,c) for a in(-1,1) for b in(-1,1) for c in(-1,1)],float); ct=np.array([(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)])
    def m(name,col,rough,trans=0,sss=0):
        k=bpy.data.materials.new(name); k.use_nodes=True; I=k.node_tree.nodes['Principled BSDF'].inputs; I['Base Color'].default_value=(*col,1); I['Roughness'].default_value=rough; I['Transmission Weight'].default_value=trans; I['IOR'].default_value=1.31; I['Subsurface Weight'].default_value=sss; I['Subsurface Radius'].default_value=(.004,.005,.007); I['Subsurface Scale'].default_value=1.; return k
    def scatter(name,n,size,V0,F0,mt,sink,clump):
        x=G.cx+R.normal(0,hx*1.15,n*3); y=R.uniform(G.hot[2]-1,G.ys[-1]-1,n*3); ok=(np.abs(x-G.cx)<9)&(_fbm(x*1.7,y*1.7,seed+clump,3)+R.uniform(-.5,.5,n*3)>.05); x,y=x[ok][:n],y[ok][:n]; n=len(x); a=size(n)
        i=np.clip(np.searchsorted(G.xs,x)-1,0,len(G.xs)-2); j=np.clip(np.searchsorted(G.ys,y)-1,0,len(G.ys)-2); hid=~G.keep[j,i]; h=np.minimum(G.H[j,i],G.H2[j,i])+G.z0; vis=~(hid&(np.abs(G.H2[j,i]-G.H[j,i])>.0015)); x,y,a,h=x[vis],y[vis],a[vis],h[vis]; n=len(x)
        q=R.normal(size=(n,4)); q/=np.linalg.norm(q,axis=1)[:,None]; w_,x_,y_,z_=q.T; Rm=np.stack([1-2*(y_*y_+z_*z_),2*(x_*y_-z_*w_),2*(x_*z_+y_*w_),2*(x_*y_+z_*w_),1-2*(x_*x_+z_*z_),2*(y_*z_-x_*w_),2*(x_*z_-y_*w_),2*(y_*z_+x_*w_),1-2*(x_*x_+y_*y_)],-1).reshape(n,3,3)
        loc=V0[None]*R.uniform(.55,1.25,(n,len(V0),1))*R.uniform(.55,1.2,(n,1,3)); V=np.einsum('nij,nkj->nki',Rm,loc)*a[:,None,None]; V+=np.stack([x,y,h+a*sink],-1)[:,None]; k=len(V0); F=(F0[None]+np.arange(n)[:,None,None]*k).reshape(-1,F0.shape[1]); me=bpy.data.meshes.new(name); me.from_pydata(V.reshape(-1,3).tolist(),[],F.tolist()); me.materials.append(mt); o=bpy.data.objects.new(name,me); G.col.objects.link(o); return o
    pw=lambda a,b,e: (lambda n:a+(b-a)*R.uniform(0,1,n)**e)
    out=[scatter('冰碴_雪',chunks*2//3,pw(.0022,.017,4.5),base,tri,m('ICE19_雪碴',(.80,.84,.89),.6,0,.5),.45,0),scatter('冰碴_冰',chunks//3,pw(.002,.014,3.6),base,tri,m('ICE19_冰碴水',(.88,.93,.97),.10,.75),.45,3),
         scatter('盐粒_雪',salt,pw(.0009,.0026,2),cube*.8,ct,m('ICE19_盐',(.82,.82,.80),.28,.35),.5,5),scatter('砂粒',sand,pw(.0007,.0022,2.2),base,tri,m('ICE19_砂',(.085,.065,.045),.75),.4,7)]
    for o in out[1:]: o.visible_shadow=o.name.startswith('冰碴')
    return out
