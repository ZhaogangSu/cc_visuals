"""render script"""
import bpy,sys,math,numpy as np
from mathutils import Matrix,Euler
TX,OUT=sys.argv[sys.argv.index('--')+1:][:2]
TIN=np.load(f'{TX}/tin.npy'); TN=TIN.shape[0]; PI=math.pi
def tin(u,v,s,o=0):
    a=(u/s+o*.377)%1*TN; b=(v/s+o*.619)%1*TN; i=a.astype(int)%TN; j=b.astype(int)%TN; f=a-np.floor(a); g=b-np.floor(b); I=(i+1)%TN; J=(j+1)%TN
    return (TIN[j,i]*(1-f)+TIN[j,I]*f)*(1-g)+(TIN[J,i]*(1-f)+TIN[J,I]*f)*g
def lin(c): c=np.asarray(c,float); return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def ss(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def nrm(a): return a/(np.linalg.norm(a,axis=-1,keepdims=True)+1e-12)
def gnorm(P): return nrm(np.cross(np.gradient(P,axis=0),np.gradient(P,axis=1)))
def smooth1(x,n):
    for _ in range(n): x=(np.roll(x,1,0)+2*x+np.roll(x,-1,0))/4
    return x
MATS={}
class Acc:
    def __init__(s): s.V=[];s.F=[];s.U=[];s.C=[];s.M=[];s.I=[];s.n=0; s.D=[]
    def grid(s,P,uv,mat,col,mot=(.8,.62,.25),mask=None,dirt=0.):
        nv,nu=P.shape[:2]; k=nv*nu; s.V.append(P.reshape(-1,3)); s.U.append(uv.reshape(-1,2)); s.C.append(np.broadcast_to(lin(col),(nv,nu,3)).reshape(-1,3)); s.M.append(np.broadcast_to(lin(mot),(k,3))); s.D.append(np.broadcast_to(np.asarray(dirt,float),(nv,nu)).reshape(-1))
        i=(np.arange(nv-1)[:,None]*nu+np.arange(nu-1)[None])
        if mask is not None: i=i[mask]
        i=i.ravel()+s.n; s.F.append(np.stack([i,i+nu,i+nu+1,i+1],1)); s.I.append(np.full(len(i),MATS[mat][0])); s.n+=k
    def ribbons(s,P,mat,col,uvs=1.):
        m,g=P.shape[:2]; s.V.append(P.reshape(-1,3)); L=np.linspace(0,.05,g)[None,:,None]+np.arange(m)[:,None,None]*.0137; w=np.array([0,.004])[None,None]+np.arange(m)[:,None,None]*.0091; s.U.append(np.stack([np.broadcast_to(w,(m,g,2)),np.broadcast_to(L,(m,g,2))],-1).reshape(-1,2)*uvs)
        c=lin(col); c=np.broadcast_to(c,(m,3)) if c.ndim==1 else c; s.C.append(np.repeat(c,g*2,0)); s.M.append(np.zeros((m*g*2,3))); s.D.append(np.zeros(m*g*2)); b=(np.arange(m)[:,None]*g*2+np.arange(g-1)[None]*2).ravel()+s.n; s.F.append(np.stack([b,b+2,b+3,b+1],1)); s.I.append(np.full(len(b),MATS[mat][0])); s.n+=m*g*2
    def make(s,name,parent,rng,age,sun,T=None,zoff=0.):
        V=np.concatenate(s.V); F=np.concatenate(s.F); U=np.concatenate(s.U); C=np.concatenate(s.C); M=np.concatenate(s.M); I=np.concatenate(s.I); D=np.concatenate(s.D)
        fn=np.cross(V[F[:,2]]-V[F[:,0]],V[F[:,3]]-V[F[:,1]]); N=np.zeros_like(V)
        for q in range(4): np.add.at(N,F[:,q],fn)
        N=nrm(N); q=V*9+age*31; nz=.5+.25*(np.sin(q[:,0]*2.1+1.7*np.sin(q[:,2]*1.3))+np.sin(q[:,1]*2.7+1.3*np.sin(q[:,0]*1.9+q[:,2])))
        dust=ss(N[:,2],.15,.85)*(.35+.65*nz)*(.45+.55*age); fade=np.clip((N@np.array(sun))*.75+.30,0,1)*(.35+.65*age)*(.75+.5*nz); stain=np.clip(D+.45*age*ss(nz,.62,.95)+.6*ss(-(V[:,2]+zoff),-.13,-.03)*(.4+.6*nz),0,1)
        if T is not None: V=T(V)
        me=bpy.data.meshes.new(name); me.vertices.add(len(V)); V=np.round(V*2**16)/2**16; U=np.round(U*2**12)/2**12; me.vertices.foreach_set('co',V.astype('f').ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.astype('i').ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(len(F),dtype='i')*4); me.polygons.foreach_set('material_index',I.astype('i')); me.polygons.foreach_set('use_smooth',np.ones(len(F),bool)); me.update(calc_edges=True)
        l=me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv',U[F.ravel()].astype('f').ravel()); o1=np.ones((len(V),1))
        for n,a in(('Col',C),('Mot',M),('Age',np.stack([np.clip(fade,0,1),np.clip(dust,0,1),stain],1))): t=me.attributes.new(n,'BYTE_COLOR','POINT'); t.data.foreach_set('color',np.hstack([a,o1]).astype('f').ravel())
        for m in sorted(MATS.values(),key=lambda x:x[0]): me.materials.append(m[1])
        used=set(I.tolist());
        o=bpy.data.objects.new(name,me); COL.objects.link(o); o.parent=parent; return o

def img(n,data=False):
    i=bpy.data.images.get(n) or bpy.data.images.load(f'{TX}/{n}.jpg'); i.name=n; i.colorspace_settings.name='Non-Color' if data else 'sRGB'
    if not i.packed_file: i.pack()
    return i
class Mt:
    def __init__(s,n): s.m=bpy.data.materials.new(n); s.m.use_nodes=True; s.t=s.m.node_tree; s.p=next(x for x in s.t.nodes if x.type=='BSDF_PRINCIPLED'); s.o=next(x for x in s.t.nodes if x.type=='OUTPUT_MATERIAL'); MATS[n]=(len(MATS),s.m)
    def n(s,k,out=0,_in={},**a):
        x=s.t.nodes.new('ShaderNode'+k)
        for q,v in a.items(): setattr(x,q,v)
        for q,v in _in.items(): s.set(x.inputs[q],v)
        return x.outputs[out] if out is not None else x
    def set(s,sk,v):
        if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,sk)
        else: sk.default_value=v
    def math(s,op,a,b=0.,c=None,cl=False): return s.n('Math',0,{0:a,1:b} if c is None else {0:a,1:b,2:c},operation=op,use_clamp=cl)
    def mix(s,f,a,b,bl='MIX'): return s.n('Mix',2,{0:f,6:a,7:b},data_type='RGBA',blend_type=bl)
    def rng(s,x,a,b,c=0.,d=1.): return s.n('MapRange',0,{0:x,1:a,2:b,3:c,4:d})
    def tex(s,im,v): x=s.n('TexImage',None,{0:v},image=im); return x.outputs[0]
    def uv(s,k,loc=(0,0,0)): return s.n('Mapping',0,{0:s.n('UVMap'),'Scale':(1/k,1/k,1),'Location':loc})
    def noise(s,sc,det=5.,v=None,ro=.6): return s.n('TexNoise',0,{'Scale':sc,'Detail':det,'Roughness':ro,**({'Vector':v} if v is not None else {})})
def aged(m,c,crk=.5,white=(.74,.68,.57,1)):
    """render script"""
    sp=m.n('SeparateColor',None,{0:m.n('Attribute',0,attribute_name='Age')}); ob=m.n('TexCoord',3); n1=m.noise(11.,6.,ob); n2=m.noise(75.,4.,ob)
    if crk: c=m.mix(m.math('MULTIPLY',m.tex(img('crump_crk',True),m.uv(.35)),crk),c,white)
    pale=m.mix(.52,c,(.66,.60,.48,1)); c=m.mix(m.math('MULTIPLY',sp.outputs[0],m.rng(n1,.25,.65,.45,.95)),c,pale)
    c=m.mix(m.math('MULTIPLY',sp.outputs[2],m.rng(n1,.35,.6,.25,.9)),c,(.52,.40,.27,1),'MULTIPLY')
    d=m.math('MULTIPLY',sp.outputs[1],m.math('MULTIPLY',m.rng(n1,.30,.62,.30,1.),m.rng(n2,.28,.62,.55,1.))); return m.mix(m.math('MULTIPLY',d,.72),c,(.235,.21,.175,1)),d
def finish(m,c,d,rough,nor,ns,tr,back=None,spec=.45,metal=0.,trc=None):
    p=m.p;
    if back is not None: c=m.mix(m.math('MULTIPLY',m.n('NewGeometry','Backfacing'),back),c,(.60,.545,.435,1))
    m.set(p.inputs['Base Color'],c); m.set(p.inputs['Roughness'],m.math('ADD',rough,m.math('MULTIPLY',d,.4),cl=True)); p.inputs['Specular IOR Level'].default_value=spec; m.set(p.inputs['Metallic'],metal)
    fb=m.n('Bump',0,{'Strength':.12,'Distance':.0004,'Height':m.noise(900.,3.,m.n('UVMap')),'Normal':m.n('NormalMap',0,{0:ns,1:nor})}); m.set(p.inputs['Normal'],fb)
    if tr: t=m.n('BsdfTranslucent',0,{0:trc or c,1:fb}); mx=m.n('MixShader',0,{0:tr,1:p.outputs[0],2:t}); m.t.links.new(mx,m.o.inputs[0])
def materials():
    at=lambda m,n: m.n('Attribute',0,attribute_name=n)
    cr,pu,pt=img('crump_nor',True),img('pulp_nor',True),img('pattern',True)
    for n,ch in(('ZZ_GLOSSY',None),('ZZ_GLOSSY_R',0),('ZZ_GLOSSY_G',1),('ZZ_GLOSSY_B',2)):
        m=Mt(n); c=at(m,'Col'); r=.36
        if ch is not None: f=m.n('SeparateColor',ch,{0:m.tex(pt,m.uv(.27,(.13*ch,.4,0)))}); c=m.mix(f,c,at(m,'Mot'))
        c,d=aged(m,c,.62); finish(m,c,d,m.rng(m.noise(26.,4.,m.n('UVMap')),.3,.7,.27,.50),m.tex(cr,m.uv(.35)),.85,.20,.88)
    m=Mt('ZZ_TISSUE'); c,d=aged(m,at(m,'Col'),.18); finish(m,c,d,.82,m.tex(cr,m.uv(.20)),1.25,.42,None,.2)

    m=Mt('ZZ_CREPE'); c,d=aged(m,at(m,'Col'),0); finish(m,c,d,.85,m.tex(cr,m.uv(.16)),.9,.38,None,.15); w=m.n('TexNoise',0,{'Vector':m.n('Mapping',0,{0:m.n('UVMap'),'Scale':(1.,.10,1.)}),'Scale':1100.,'Detail':3.}); b=next(x for x in m.t.nodes if x.type=='BUMP'); m.set(b.inputs['Height'],w); b.inputs['Strength'].default_value=.75; b.inputs['Distance'].default_value=.0006
    m=Mt('ZZ_FOIL'); k=m.tex(img('crump_crk',True),m.uv(.13)); w=m.rng(m.math('ADD',k,m.math('MULTIPLY',m.noise(60.,5.,m.n('UVMap')),.8)),.62,.95); c,d=aged(m,m.mix(w,(.74,.47,.145,1),(.60,.42,.20,1)),0); finish(m,c,d,m.rng(m.noise(40.,3.,m.n('UVMap')),.3,.7,.20,.42),m.tex(cr,m.uv(.11)),1.15,0,1.,.5,m.math('MULTIPLY',m.math('SUBTRACT',1.,m.math('MULTIPLY',w,.8)),m.math('SUBTRACT',1.,d),cl=True))
    m=Mt('ZZ_GOUACHE'); c,d=aged(m,at(m,'Col'),0); finish(m,c,d,.68,m.tex(pu,m.uv(.20)),1.1,0,None,.3)
    m=Mt('ZZ_NEWS'); c,d=aged(m,m.tex(img('news'),m.uv(.23)),.2); finish(m,c,d,.85,m.tex(cr,m.uv(.25)),1.0,.25,None,.2)
    m=Mt('ZZ_BAMBOO'); v=m.n('Mapping',0,{0:m.n('UVMap'),'Scale':(1.,.02,1.)}); c=m.mix(m.noise(700.,5.,v),(.42,.27,.115,1),(.70,.52,.28,1)); c,d=aged(m,c,0); finish(m,c,d,.5,m.tex(pu,m.uv(.05)),.3,0,None,.4)
    for k in(0,1):
        m=Mt(f'ZZ_PLAQUE_{k}'); c=m.tex(img(f'plaque_{k}'),m.n('UVMap')); c,d=aged(m,c,0); finish(m,c,d,.42,m.tex(cr,m.n('Mapping',0,{0:m.n('UVMap'),'Scale':(.32,.55,1),'Location':(.3*k,.2,0)})),.8,.10,.9)
    m=Mt('ZZ_STICKER'); c,d=aged(m,m.tex(img('sticker'),m.n('UVMap')),0); finish(m,c,d,.45,m.tex(cr,m.n('Mapping',0,{0:m.n('UVMap'),'Scale':(.2,.13,1)})),.5,0,1.)
    m=Mt('ZZ_PE_FILM'); nn=m.n('NormalMap',0,{0:1.5,1:m.tex(cr,m.uv(.16))}); g=m.n('BsdfAnisotropic',0,{0:(.9,.9,.9,1),1:.16,'Normal':nn}); t=m.n('BsdfTransparent',0,{0:(.90,.905,.90,1)}); df=m.n('BsdfDiffuse',0,{0:(.55,.54,.50,1),'Normal':nn}); fr=m.n('LayerWeight','Facing',{0:.35,1:nn}); a=m.n('MixShader',0,{0:m.rng(fr,0.,1.,.09,.75),1:t,2:g}); a=m.n('MixShader',0,{0:.07,1:a,2:df}); m.t.links.new(a,m.o.inputs[0])
    for k in range(6):
        m=Mt(f'ZZ_FACE_{k+1}'); uv=m.n('UVMap'); f=m.tex(img(f'face_{k}'),uv); lum=m.n('RGBToBW',0,{0:f}); c,d=aged(m,f,0); mp=lambda s,l: m.n('Mapping',0,{0:uv,'Scale':(s,s,1),'Location':(l,l*.7,0)})
        finish(m,c,d,m.rng(lum,.02,.25,.42,.66),m.tex(pu,mp(1.25,.17*k)),1.35,0,None,.35); b=next(x for x in m.t.nodes if x.type=='BUMP'); m.set(b.inputs['Height'],m.math('ADD',m.noise(260.,4.,uv),m.math('MULTIPLY',lum,.9))); b.inputs['Strength'].default_value=.35; b.inputs['Distance'].default_value=.0005

class Sheet:
    """render script"""
    def __init__(s,r,hoops,ribs,nu,nv,sag=.10,disp=.0022,ts=(.16,.30),th0=2.3,ov=.16,pleat=0,pa=(0,0),node=.0022,lift=.004,hem=True,seed=0,ribth=None,off=0.):
        H=np.array(hoops,float); zz=H[:,0]; L=np.r_[0,np.cumsum(np.hypot(np.diff(H[:,0]),np.diff(H[:,1])))]; s.len=L[-1]; v=np.linspace(0,1,nv); l=v*L[-1]; h=np.clip(np.searchsorted(L,l,'right')-1,0,len(H)-2); tv=(l-L[h])/(L[h+1]-L[h]); R=H[h]*(1-tv)[:,None]+H[h+1]*tv[:,None]
        s.th0=th0; s.ov=ov; s.full=2*PI+ov; u=np.linspace(0,1,nu); a=u*s.full;
        A=np.sort((np.arange(ribs)+r.uniform(-.16,.16,ribs))/ribs*2*PI+.1) if ribth is None else ribth; s.ribs=A; Ae=np.r_[A[-1]-2*PI,A,A[0]+2*PI];
        for q in A:
            i=int(np.argmin(np.abs((a+th0-q+PI)%(2*PI)-PI))); a[i]-=(a[i]+th0-q+PI)%(2*PI)-PI if 0<i<nu-1 and not pleat else 0
        am=(a+th0)%(2*PI); j=np.clip(np.searchsorted(Ae,am,'right')-1,0,ribs); t=(am-Ae[j])/(Ae[j+1]-Ae[j]); A0,A1=Ae[j],Ae[j+1]
        rx,ry,cy,z=R[:,1:2],R[:,2:3],R[:,3:4],R[:,0:1]; X=rx*((1-t)*np.sin(A0)+t*np.sin(A1)); Y=-ry*((1-t)*np.cos(A0)+t*np.cos(A1)); th=a+th0; n=np.stack([np.sin(th),-np.cos(th)],-1); rm=(rx+ry)/2; arc=a[None]*rm.mean(); s.arc=a*rm.mean()
        ch=rm*(A1-A0); d=-sag*ch*.5*(4*t*(1-t))[None]*(.45+.55*np.sqrt(np.clip(4*tv*(1-tv),0,1))[:,None])
        LL=np.broadcast_to(l[:,None],(nv,nu)); AA=np.broadcast_to(arc,(nv,nu)); amp=.55+.9*np.clip(tin(AA,LL,.9,seed+5)*.5+.5,0,1); d=d+disp*tin(AA+.35*LL,LL,ts[0],seed)*amp+disp*.35*tin(AA,LL,ts[0]*.36,seed+3)
        for hi in range(len(H)):
            for q in range(ribs):
                x=((am-A[q]+PI)%(2*PI)-PI)[None]*rm; y=(l-L[hi])[:,None]; rr=np.hypot(x,y); ph=np.arctan2(y,x); k=r.integers(5,9); d=d+node*np.exp(-rr/.028)*np.minimum(rr/.010,1)*(np.abs(((ph*k/PI+r.random())%2)-1)*2-1)*(r.random()**.5)
        if pleat: tp=(a/(2*PI)*pleat)%1; jit=.7+.6*np.interp(a/(2*PI)*pleat,np.arange(pleat*2),r.random(pleat*2)); d=d+(np.abs(tp*2-1)*2-1)[None]*(pa[0]+(pa[1]-pa[0])*v)[:,None]*jit[None]
        d=d+off; e=(a-2*PI)/ov; d=d+np.where(e>0,.0010+lift*np.clip(e,0,1)**2*(.3+.7*np.clip(tin(LL,AA,.2,seed+9)+.4,0,1.4)),0.)
        P=np.stack([X+n[None,:,0]*d,Y+n[None,:,1]*d+cy,np.broadcast_to(z,X.shape)+.35*disp*tin(AA,LL,.2,seed+7)*(v[:,None]>.03)],-1)
        s.uv=np.stack([AA,-LL],-1); s.P=P; s.nm=gnorm(P); s.hem=None
        if hem:
            e=P[-1]; o=s.nm[-1]*np.array([1,1,0]); q=np.stack([e,e-o*.0009+[0,0,-.0008],e-o*.0022+[0,0,.0004],e-o*.0020+[0,0,.0085]]); s.hem=(q,np.stack([np.stack([s.arc,-l[-1]-np.full(nu,w)],-1) for w in(0,.001,.002,.010)]))
    def a_of(s,th): return ((np.asarray(th,float)-s.th0)%(2*PI))/s.full
    def v_of(s,z): zc=s.P[:,:,2].mean(1); return np.interp(-np.asarray(z,float),-zc,np.linspace(0,1,len(zc)))
    def on(s,a,v,off=0.):
        nv,nu=s.P.shape[:2]; x=np.clip(a,0,1)*(nu-1); y=np.clip(v,0,1)*(nv-1); i=np.minimum(x.astype(int),nu-2); j=np.minimum(y.astype(int),nv-2); f=(x-i)[...,None]; g=(y-j)[...,None]
        S=lambda G: (G[j,i]*(1-f)+G[j,i+1]*f)*(1-g)+(G[j+1,i]*(1-f)+G[j+1,i+1]*f)*g
        return S(s.P)+nrm(S(s.nm))*np.asarray(off)[...,None]
    def add(s,A,mat,col,mot=(.8,.62,.25),mask=None,dirt=0.):
        A.grid(s.P,s.uv,mat,col,mot,mask,dirt)
        if s.hem is not None: A.grid(*s.hem,mat,col,mot)
def band(A,s,thf,zf,w,mat,col,r,n=120,off=.0010,nv=4,lift=.0016,seed=0):
    """render script"""
    t=np.linspace(0,1,n); th=np.interp(t,np.linspace(0,1,len(thf)),thf); z=np.interp(t,np.linspace(0,1,len(zf)),zf); a=s.a_of(th); v=s.v_of(z); C=s.on(a,v); T=nrm(np.gradient(C,axis=0)); N=nrm(np.stack([C[:,0],C[:,1]-C[:,1].mean()*0,np.zeros(n)],-1)); B=np.cross(N,T); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]
    q=np.linspace(-.5,.5,nv); ww=w*(1+.10*tin(L,L*0,.12,seed)); G=[];
    for k in q:
        dz=(B[:,2]*k*ww); ds=T[:,2]*0+(B[:,0]*np.cos(th)+B[:,1]*np.sin(th))*k*ww; rm=np.hypot(C[:,0],C[:,1]); G.append(s.on(s.a_of(th+ds/rm),s.v_of(z+dz),off+lift*np.clip(tin(L,L*0+k*.05,.10,seed+2),0,1)*(abs(k)*2)))
    G=np.stack(G); uv=np.stack([np.broadcast_to(L,(nv,n)),np.broadcast_to(q[:,None]*w,(nv,n))+seed*.07],-1)
    if gnorm(G)[nv//2].reshape(-1,3).dot([0,0,0]) is None: pass
    o=(gnorm(G)[1]*N).sum(1).mean(); G,uv=(G,uv) if o>0 else (G[::-1],uv[::-1]); A.grid(G,uv,mat,col)
    return C,T,N
def fringe(A,C,N,L,w,mat,col,r,seg=5,bow=.012,sway=.010,up=0.,two=None):
    """render script"""
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]; m=int(d[-1]/w); x=(np.arange(m)+.5)*w; c=np.stack([np.interp(x,d,C[:,i]) for i in range(3)],-1); n=nrm(np.stack([np.interp(x,d,N[:,i]) for i in range(3)],-1)); t=nrm(np.gradient(c,axis=0)); s=np.linspace(0,1,seg)
    grp=smooth1(r.normal(0,1,m),6)*2.2; Lr=L*(1+r.normal(0,.05,m)); b=bow*(.5+.6*r.random(m)+.5*grp); sw=sway*(grp+.5*r.normal(0,1,m)); cu=r.uniform(-.004,.012,m)*(r.random(m)<.35)
    P=c[:,None]+np.stack([0*s,0*s,-s+.10*s**2],-1)[None]*Lr[:,None,None]*(1-2*up)+n[:,None]*(b[:,None]*s**1.6+cu[:,None]*np.sin(s*5))[...,None]+t[:,None]*(sw[:,None]*s**2)[...,None]; tw=r.normal(0,.7,m)[:,None]*s; W=t[:,None]*np.cos(tw)[...,None]+n[:,None]*np.sin(tw)[...,None]; hw=w*.44*(1-.15*s)[None,:,None]
    col=np.asarray(col); cc=np.tile(col,(m,1))*r.uniform(.88,1.06,(m,1));
    if two is not None: cc[(np.arange(m)//int(max(1,.016/w)))%2==1]=two
    k=r.random(m)>.035; A.ribbons(np.stack([P-W*hw,P+W*hw],2)[k],mat,cc[k])
def ruffle(A,C,N,w,mat,col,r,waves=60,amp=.006,nu=300,drop=.3,seed=0,nv=5):
    """render script"""
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]; x=np.linspace(0,d[-1],nu); c=np.stack([np.interp(x,d,C[:,i]) for i in range(3)],-1); n=nrm(np.stack([np.interp(x,d,N[:,i]) for i in range(3)],-1)); t=nrm(np.gradient(c,axis=0)); u=nrm(np.cross(t,n)); u=u*np.sign(u[:,2:3]+1e-9); ph=np.linspace(0,waves*2*PI,nu)+3*np.sin(np.linspace(0,waves*.9,nu)+seed)+smooth1(r.normal(0,1,nu),4)*1.5; aw=amp*(.7+.6*np.abs(np.sin(np.linspace(0,11,nu)+seed))); G=[]
    for s in np.linspace(0,1,nv): G.append(c+n*(w*s*(.9+.15*np.sin(ph*.13))[:,None])+u*((-drop*w*s*s+aw*s**.7*np.sin(ph))[:,None])+t*((aw*.55*s*np.sin(2*ph))[:,None]))
    G=np.stack(G); uv=np.stack([np.broadcast_to(np.linspace(0,d[-1]*2.2,nu),(nv,nu)),np.broadcast_to(np.linspace(0,w,nv)[:,None],(nv,nu))],-1); A.grid(G,uv,mat,col)
def tube(A,P,R,mat,col,n=8,flat=1.,ref=(0,0,1),seed=0,disp=0.,cap=True,nv=None,mot=(.8,.6,.2)):
    P=np.asarray(P,float); R=np.asarray(R,float);
    if nv: q=np.linspace(0,1,len(P)); k=np.linspace(0,1,nv); P=np.stack([np.interp(k,q,P[:,i]) for i in range(3)],-1); R=np.interp(k,q,R)
    T=nrm(np.gradient(P,axis=0)); X=nrm(np.cross(T,np.asarray(ref,float))); Y=np.cross(T,X); a=np.linspace(0,2*PI,n+1); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    rr=R[:,None]+disp*tin(a[None]*R.mean()+0*L[:,None],L[:,None]+0*a[None],.06,seed); rr[:,-1]=rr[:,0]; G=P[:,None]+X[:,None]*(rr*np.cos(a))[...,None]+Y[:,None]*(rr*np.sin(a)*flat)[...,None]
    if cap: G=np.concatenate([P[:1,None]+0*G[:1],G,P[-1:,None]+0*G[-1:]]); L=np.r_[L[0],L,L[-1]]
    uv=np.stack([np.broadcast_to(a*R.mean(),G.shape[:2]),np.broadcast_to(L[:,None],G.shape[:2])],-1); i=len(G)//2
    if (gnorm(G)[i,n//4]*(G[i,n//4]-G[i,:-1].mean(0))).sum()<0: G=G[:,::-1]; uv=uv[:,::-1]
    A.grid(G,uv,mat,col,mot); return G
def ball(A,c,R,mat,col,seed,n=22,disp=.12,sc=(1,1,1),creases=.05):
    u=np.linspace(0,2*PI,n+1); v=np.linspace(0,PI,n*2//3); U,V=np.meshgrid(u,v); q=tin(np.where(U>PI,2*PI-U,U)*R,V*R*1.2,R*3.4,seed)+.4*tin(np.where(U>PI,2*PI-U,U)*R,V*R,R*1.3,seed+3); rr=R*(1+disp*q*np.sin(V)**.3)
    G=np.asarray(c)+np.stack([rr*np.sin(V)*np.sin(U)*sc[0],-rr*np.sin(V)*np.cos(U)*sc[1],rr*np.cos(V)*sc[2]],-1); A.grid(G,np.stack([U*R,-V*R],-1)+seed*.03,mat,col)
def pom(A,c,R,mat,col,r,m=70,up=(0,0,1),spread=1.,w=.0035,seg=5):
    d=nrm(r.normal(0,1,(m,3))*[1,1,1]+np.asarray(up)*(1.6/spread)); s=np.linspace(0,1,seg); L=R*r.uniform(.75,1.1,m); side=nrm(np.cross(d,r.normal(0,1,(m,3)))); bend=np.cross(d,side)*r.uniform(-.5,.5,(m,1))
    P=np.asarray(c)+d[:,None]*(s[None]*L[:,None])[...,None]+bend[:,None]*(s[None]**2*L[:,None])[...,None]-np.array([0,0,1.])*(s**2*.25*R)[None,:,None]; hw=w*.5*np.sin(np.clip(s*.9+.12,0,1)*PI)[None,:,None]; A.ribbons(np.stack([P-side[:,None]*hw,P+side[:,None]*hw],2),mat,np.tile(np.asarray(col),(m,1))*r.uniform(.8,1.1,(m,1)))
def flower(A,c,n,R,col,r,layers=((1.,6),(.65,5)),mat='ZZ_CREPE'):
    n=nrm(np.asarray(n,float)); x=nrm(np.cross(n,[.1,.2,1])); y=np.cross(n,x)
    for f,m in layers:
        a0=r.uniform(0,6)
        for q in range(m):
            a=a0+q*2*PI/m+r.uniform(-.12,.12); t,s=np.meshgrid(np.linspace(0,1,6),np.linspace(-1,1,6),indexing='ij'); w=.62*R*f*np.sin(np.clip(t*.86+.1,0,1)*PI)**.6; rad=R*f*t*r.uniform(.9,1.1); h=R*(.55-.35*f)*t+R*.16*s**2*t+R*.10*np.sin(s*5+r.uniform(0,6))*t**2; ex=x*math.cos(a)+y*math.sin(a); ey=-x*math.sin(a)+y*math.cos(a); G=np.asarray(c)+rad[...,None]*ex+(s*w)[...,None]*ey+h[...,None]*n; A.grid(G,np.stack([s*w,rad],-1)+q*.013,mat,np.asarray(col)*r.uniform(.85,1.08))
    pom(A,np.asarray(c)+n*R*.15,R*.42,'ZZ_FOIL',(.8,.6,.2),r,18,n,.8,.0025,4)

class Head:
    LON=math.radians(105)
    def __init__(s,k,r,girl):
        nu,nv=94,76; t=np.linspace(-1,1,nu+1); lam=PI*(.42*t+.58*t**3); lat=np.linspace(PI/2,-PI/2,nv+1); s.lam,s.lat=lam,lat; G=s.surf(*np.meshgrid(lam,lat),k); G[:,-1]=G[:,0]; s.G=G; s.k=k
        L,Q=np.meshgrid(lam,lat); s.uv=np.stack([.5+L/(2*s.LON),.5+Q/PI],-1); s.nm=gnorm(G); s.nm[0]=[0,0,1]; s.nm[-1]=[0,0,-1]
    def surf(s,L,Q,k):
        r=np.random.default_rng(50+k); f=r.uniform(-1,1,12); x=L/s.LON*132; y=Q/(PI/2)*132; w=(1.03,.99,1.05,1.0,.97,1.04)[k]; cq=np.clip(np.cos(Q),0,1)**.88; A=.0735*w*(1+.085*np.exp(-((y+38)/34)**2)-.10*ss(-y,72,128)); B=.0715; C=.0885
        n=nrm(np.stack([np.sin(L)*np.cos(Q),-np.cos(L)*np.cos(Q),np.sin(Q)*.85],-1)); P=np.stack([A*np.sin(L)*cq,-B*np.cos(L)*cq,C*np.sin(Q)],-1); g=lambda X,Y,a,b: np.exp(-((x-X)/a)**2-((y-Y)/b)**2); j=f*.7
        d=7.2*g(j[0],-24,6.2,7.5)+2.6*g(j[0],-10,4.6,13)-2.7*(g(-30+j[1],-7,13,9)+g(30+j[2],-7+j[3],13,9))+2.0*(g(-30,-8,8,5.5)+g(30,-8+j[3],8,5.5))+4.2*g(-43,-33+j[4],18,15)+3.7*g(43+j[5],-33,18,15)+2.4*g(j[6],-45,10,4.6)-1.0*g(0,-53,12,3.4)+4.4*g(j[7],-71,17,11)+1.5*(g(-29,12,17,6)+g(29,12,17,6))-1.1*(g(-17,-39,5,8)+g(17,-39,5,8))
        d=d+.75*np.exp(-((np.abs(x)-111+2*np.sin(y*.05))/2.2)**2)*np.cos(Q)
        xs=np.abs(x)*np.where(x>0,1,1.0)/1000*np.cos(Q)+np.where(x>0,.5,0)*np.clip(np.cos(Q),0,1); d=d+(.62*tin(np.where(np.abs(x)>200,.2,xs),y/1000,.13,k)+.20*tin(xs,y/1000,.045,k+4))*np.cos(Q)*ss(210-np.abs(x),0,30)
        for q in range(5): X,Y=r.uniform(-120,120),r.uniform(-70,90); sz=r.uniform(9,24); dd=np.hypot(x-X,y-Y)/sz; d=d-r.uniform(.5,1.5)*np.clip(1-dd,0,1)**.7*(np.hypot(X,Y+20)>45)
        return P+n*(d/1000)[...,None]
    def at(s,L,y,off=0.):
        L=np.asarray(L,float); Q=np.asarray(y,float)/132*PI/2; L,Q=np.broadcast_arrays(L,Q); e=.01; P=s.surf(L,Q,s.k); du=s.surf(L+e,Q,s.k)-P; dv=s.surf(L,Q-e,s.k)-P; return P+nrm(np.cross(dv,du))*np.broadcast_to(np.asarray(off,float),L.shape)[...,None]
def head(k,r,girl,p):
    A=Acc(); h=Head(k,r,girl); A.grid(h.G,h.uv,f'ZZ_FACE_{k+1}',(1,1,1)); black=(.17,.155,.165); skin=(.90,.77,.68); D=math.radians
    tube(A,[(0,.006,-.125),(0,.004,-.07)],[.027,.024],'ZZ_GOUACHE',skin,14,.95,(0,1,0),3,.0012,False,5)
    for sd in(-1,1):
        t=np.linspace(0,2*PI,17); q=np.linspace(0,1,6); T_,Q_=np.meshgrid(t,q); c=h.at(sd*D(86),-10,0.); ex=nrm(np.array([sd*.55,.80,.05])); ey=np.array([0,.12,1.]); n=nrm(np.cross(ex,ey))*sd; a,b=.0115*Q_*(1+.12*np.sin(T_)),.0175*Q_*(1+.10*np.sin(T_)); G=c+ex*.008+a[...,None]*np.cos(T_)[...,None]*ex+b[...,None]*np.sin(T_)[...,None]*ey+(.0050*Q_**2-.0020*np.sin(Q_*PI))[...,None]*n*(-1); G=G if sd>0 else G[:,::-1]; A.grid(G,np.stack([a*np.cos(T_),b*np.sin(T_)],-1),'ZZ_GOUACHE',np.where((np.abs(Q_-.55)<.25)[...,None],np.array((.80,.52,.45)),np.array(skin)))

    lo=-34 if girl else 4; l0=D(66 if girl else 78); L=np.linspace(l0,2*PI-l0,62); y=np.linspace(128,lo,24); L2,Y2=np.meshgrid(L,y); front=np.minimum(L2-l0,2*PI-l0-L2); yy=Y2+3*tin(L2*.07,Y2*0,.11,k); of=.0013+.0011*np.clip(tin(L2*.072,Y2/1000,.10,k+2)+.5,0,2)+.0045*np.exp(-front/.05)*np.clip(tin(Y2/1000,L2*0,.09,k+5)+.3,0,1)+.004*ss(-(Y2-lo),-9,0); G=h.at(np.where(L2>PI,L2-2*PI,L2),yy,of); A.grid(G,np.stack([L2*.072,Y2/1000],-1),'ZZ_TISSUE',black)
    if girl:
        m=74; l=np.sort(r.uniform(-1.2,1.2,m)); s=np.linspace(0,1,6); y0=58-10*(np.abs(l)/1.2)**2; Ln=np.where(np.abs(l)>.95,30,20)+r.uniform(-4,5,m)-7*np.exp(-(l/.12)**2); W=r.uniform(.0030,.0052,m)/2; sk=r.normal(0,.035,m); of=.0012+r.uniform(0,.0012,m)[:,None]+(r.uniform(0,.0075,m)**1.0)[:,None]*s**2.5; ll=l[:,None]+sk[:,None]*s; yy=y0[:,None]-Ln[:,None]*s; P=[h.at(ll+e*W[:,None]/.07*(1-.25*s),yy,of) for e in(-1,1)]; A.ribbons(np.stack(P,2),'ZZ_TISSUE',np.tile(black,(m,1))*r.uniform(.8,1.5,(m,1)))
        if k<5:
            for sd in(-1,1):
                c=np.array([sd*.052+r.uniform(-.004,.004),.012,.078+r.uniform(-.005,.006)]); R=r.uniform(.026,.030); ball(A,c,R,'ZZ_TISSUE',black,k*7+sd,26,.13,(1,1,.95)); a=np.linspace(0,2*PI,50); q=nrm(np.array([sd*.55,-.1,.8])); x=nrm(np.cross(q,[0,1,0])); yv=np.cross(q,x); C=c-q*R*.55+(x[None]*np.cos(a)[:,None]+yv[None]*np.sin(a)[:,None])*R*.86; N=nrm(C-(c-q*R*.55)); ruffle(A,C,N,.010,'ZZ_CREPE',p['acc'],r,16,.0035,80,.2,sd,4)
                flower(A,c+np.array([sd*.012,-R*.95,-.004]),(sd*.25,-1,.15),.020+.003*r.random(),p['fl'],r)
                C=np.array([c+[sd*.018,-R*.6,-.012]]);
                for q in range(2): t=np.linspace(0,1,9); e=np.array([sd*(.020+.012*q),-.012,-.075-.02*q])*r.uniform(.85,1.1); P=C+t[:,None]*e+np.stack([.004*np.sin(t*7+q),.003*np.sin(t*9),0*t],-1); A.ribbons(np.stack([P-[.004,.001,0],P+[.004,-.001,0]],1)[None],'ZZ_CREPE',np.asarray(p['acc'])[None])
        else:
            for sd in(-1,1):
                for q in range(6): R=.0165-.0013*q; ball(A,(sd*(.079+.004*math.sin(q)+.002*q),-.004-.004*q,-.012-q*.021),R,'ZZ_TISSUE',black,k*5+q+sd*3,14,.20,(1,.85,.92))
                c=np.array([sd*.092,-.026,-.137]); pom(A,c+[0,0,.004],.026,'ZZ_TISSUE',black,r,26,(0,0,-1),.7,.005,4); a=np.linspace(0,2*PI,30); C=c+[0,0,.006]+np.stack([.008*np.cos(a),.008*np.sin(a),0*a],-1); ruffle(A,C,nrm(C-c-[0,0,.006]),.010,'ZZ_CREPE',p['acc'],r,9,.004,60,.2,1,4); flower(A,(sd*.081,-.020,.006),(sd*.7,-1,.1),.017,p['fl'],r)
            flower(A,h.at(.12,78,.004),(.1,-.6,.8),.024,p['fl'],r);
    elif k==2:
        pom(A,(0.004,.006,.088),.058,'ZZ_TISSUE',black,r,120,(.1,.05,1),.55,.006); a=np.linspace(0,2*PI,40); C=np.stack([.004+.013*np.cos(a),.006+.013*np.sin(a),0*a+.093],-1); ruffle(A,C,nrm(C-[.004,.006,.093]),.014,'ZZ_CREPE',p['acc'],r,12,.0045,90,.1,0,4)
        a=np.linspace(-PI,PI,130); G=np.stack([h.at(a,47+q*11-3*np.cos(a)+1.5*tin(a*.07,a*0,.1,3),.0022+.0012*np.clip(tin(a*.07,a*0+q*.02,.06,q),0,1)) for q in(1,.6,.2,0)]); A.grid(G,np.stack([np.broadcast_to(a*.07,(4,130)),np.broadcast_to(np.array([1,.6,.2,0])[:,None]*.011,(4,130))],-1),'ZZ_CREPE',p['acc']); flower(A,h.at(0.02,53,.004),(0,-1,.25),.013,p['fl'],r,((1.,6),))
    else:
        hs=Sheet(r,[(.119,.003,.003,.002),(.115,.026,.026,.002),(.101,.051,.051,.002),(.079,.0685,.068,.002),(.049,.0725,.071,.002)],6,110,20,.05,.0011,(.10,.2),2.6,.12,0,(0,0),.0012,.002,True,k,None); hs.add(A,'ZZ_GLOSSY',p['hat']);
        for q in hs.ribs: band(A,hs,[q,q+.001],[.1135,.062],.0042,'ZZ_FOIL',(1,1,1),r,24,.0008,3,.0008,int(q*9))
        band(A,hs,[-PI+.02,PI-.02],[.0565,.0565],.0125,'ZZ_FOIL',(1,1,1),r,150,.0012,5,.0014,k);
        ball(A,(0,.002,.122),.0085,'ZZ_TISSUE',p['acc'],k,12,.18); pom(A,(0,.002,.126),.026,'ZZ_TISSUE',p['acc'],r,80,(.2,0,.5),1.3,.003); flower(A,hs.on(hs.a_of(.02),hs.v_of(.062),.003),(0,-1,.2),.011,p['fl'],r,((1.,6),))
    return A

def sleeve(A,r,S,E,W,p,sd,k):
    S,E,W=map(np.array,(S,E,W)); n=42; t=np.linspace(0,1,n); l1,l2=np.linalg.norm(E-S),np.linalg.norm(W-E); d=t*(l1+l2); C=np.where((d<l1)[:,None],S+(E-S)*(d/l1)[:,None],E+(W-E)*((d-l1)/l2)[:,None])
    for _ in range(14): C[1:-1]=(C[:-2]+2*C[1:-1]+C[2:])/4
    T=nrm(np.gradient(C,axis=0)); inn=nrm((S+W)/2-E); X=nrm(np.cross(T,np.array([0,.3,1.]))); X=nrm(X); Y=np.cross(T,X); m=32; a=np.linspace(0,2*PI*1.04,m); rb=6; tr=(a/(2*PI)*rb)%1; poly=1-.12*4*tr*(1-tr)
    R=np.interp(t,[0,.05,.13,.22,.45,.55,.85,1],[.010,.026,.035,.037,.033,.034,.041,.052]); dirs=X[:,None]*np.cos(a)[None,:,None]+Y[:,None]*np.sin(a)[None,:,None]; ci=np.clip((dirs*inn).sum(-1),0,1); el=np.exp(-((d-l1)/.034)**2)[:,None]
    rr=R[:,None]*poly[None]+.0013*tin(a[None]*.036+0*d[:,None],d[:,None]+0*a[None],.13,k*3+sd)+.0010*tin(a[None]*.036+0*d[:,None],d[:,None]+0*a[None],.045,k+sd)+el*ci*.0058*(np.abs((d/.0135+.3*sd)%2-1)*2-1)[:,None]-el*ci*.006+el*(1-ci)*.0014*(np.abs((d/.021)%2-1)*2-1)[:,None]+(a>2*PI)*.0010
    G=C[:,None]+dirs*rr[...,None]; uv=np.stack([np.broadcast_to(a*.037,(n,m)),np.broadcast_to(d[:,None],(n,m))],-1)+[.11*k+.2*sd,0]
    fl=(gnorm(G)[n//2]*dirs[n//2]).sum(-1).mean()<0
    def g(P,u,mat,c,mot=p['mot']): A.grid(P[:,::-1] if fl else P,u[:,::-1] if fl else u,mat,c,mot)
    g(G,uv,p['pat'],p['jac']); q=np.stack([G[-1],G[-1]-dirs[-1]*.0012+T[-1]*.0008,G[-1]-dirs[-1]*.0022,G[-1]-dirs[-1]*.0035-T[-1]*.030]); g(q,np.stack([uv[-1]]*4)+np.arange(4)[:,None,None]*[0,.008],'ZZ_GLOSSY',p['lin'])
    for z0,w,mat,c in((.985,.013,'ZZ_FOIL',(1,1,1)),(.88,.010,'ZZ_GLOSSY',p['acc'])):
        x=np.linspace(z0*(l1+l2)-w,z0*(l1+l2),4); B=np.stack([np.stack([np.interp(y,d,G[:,j,i]) for i in range(3)],-1) for y in x for j in range(m)]).reshape(4,m,3)+dirs[-3][None]*(.0009+.0012*np.clip(tin(a*.04,a*0,.09,sd+k),0,1))[None,:,None]; g(B,np.stack([np.broadcast_to(a*.05,(4,m)),np.broadcast_to(x[:,None],(4,m))],-1),mat,c)
    a2=np.linspace(0,2*PI,60); c0=C[-1]-T[-1]*.012; D2=X[-1][None]*np.cos(a2)[:,None]+Y[-1][None]*np.sin(a2)[:,None]; q=[]
    for i,(z,rf) in enumerate(((-.03,.72),(0,.80),(.012,.84),(.022,.92))): q.append(c0+T[-1]*z+D2*(R[-1]*rf+ .0022*i*np.sin(a2*13+k))[:,None]+T[-1][None]*(.002*i*np.sin(a2*13+1.3))[:,None])
    A.grid(np.stack(q)[:,::-1] if fl else np.stack(q),np.stack([np.broadcast_to(a2*.04,(4,60)),np.broadcast_to(np.arange(4)[:,None]*.012,(4,60))],-1),'ZZ_CREPE',(.90,.86,.78))

    f=nrm(T[-1]+np.array([-sd*.35,-.1,0.])); up=np.array([0,0,1.]); b=C[-1]-T[-1]*.012; skin=np.array((.90,.76,.67))*r.uniform(.94,1.03); tube(A,[b,b+f*.018,b+f*.036],[.010,.0135,.0125],'ZZ_GOUACHE',skin,10,.62,up,k,.0008,True,8)
    for q in range(4): o=b+f*.030+up*(.0088-.0060*q); L=(.024,.028,.026,.020)[q]; dn=nrm(f+np.array([-sd*.25,.45,-.08])); tube(A,[o,o+f*L*.5,o+f*L*.5+dn*L*.55],[.0034,.0033,.0022],'ZZ_GOUACHE',skin*r.uniform(.95,1.03),7,1.,up,q,.0004,True,7)
    tube(A,[b+f*.010+up*.008,b+f*.024+up*.018,b+f*.036+up*.019],[.0045,.0040,.0028],'ZZ_GOUACHE',skin,7,1.,(0,1,.1),5,.0004,True,7); return G
def tear(A,s,mat_col,th,z,w,hh,r,k):
    """render script"""
    a0=float(s.a_of(th)); v0=float(s.v_of(z)); nv,nu=s.P.shape[:2]; X=(np.linspace(0,1,nu)-a0)*s.arc[-1]; Yv=(np.linspace(0,1,nv)-v0)*s.len
    def F(x,y): q=np.arctan2(y/hh,x/w); return (np.hypot(x/w,y/hh)-1-.20*np.sin(q*3+k)-.13*np.sin(q*7+2)-.30*tin(x+.3,y+.4,.09,k))*min(w,hh)
    f=F(*np.meshgrid(X,Yv)); gy,gx=np.gradient(f,Yv[1]-Yv[0],X[1]-X[0]); c=(Yv[1]-Yv[0]+X[1]-X[0])*.42; nr=(np.abs(f)<c); g2=np.maximum(gx**2+gy**2,.2); dx,dy=-f*gx/g2*nr,-f*gy/g2*nr; aa=np.linspace(0,1,nu)[None]+dx/s.arc[-1]; vv=np.linspace(0,1,nv)[:,None]+dy/s.len
    lift=.004*np.exp(-np.clip(f,0,1)/.010)*np.clip(tin(np.broadcast_to(X,f.shape),np.broadcast_to(Yv[:,None],f.shape),.12,3)+.5,0,1.6); P=s.on(aa,vv,lift); s.uv=np.stack([aa*s.arc[-1],-vv*s.len],-1); keep=np.where(nr,0,f); base=Sheet.__new__(Sheet); base.__dict__.update(s.__dict__); s.P=P; m=np.stack([keep[:-1,:-1],keep[1:,:-1],keep[1:,1:],keep[:-1,1:]]).min(0)>=0
    x,y=np.meshgrid(np.arange(-w*1.6,w*1.6,.0022),np.arange(-hh*1.6,hh*1.6,.0022)); fx=F(x,y); G=lambda o: base.on(a0+x/s.arc[-1],v0+y/s.len,o); lim=lambda lo,hi: (lambda q:(np.stack([q[:-1,:-1],q[1:,:-1],q[1:,1:],q[:-1,1:]]).min(0)>=lo)&(q[:-1,:-1]<hi))
    A.grid(G(-.0006+0*x),np.stack([x,y],-1),'ZZ_TISSUE',(.80,.74,.62),mask=lim(-.0032,.010)(fx+.0028*tin(x,y,.03,1)))
    A.grid(G(-.0030-.002*np.clip(tin(x,y,.1,8),0,1)),np.stack([x,-y],-1)+.05,'ZZ_NEWS',(1,1,1),mask=lim(-.017,.022)(fx+.010*tin(x,y,.07,2)))

    t=np.linspace(0,1,12)[:,None]; q=np.linspace(-1,1,6)[None]; e=base.on(np.array(a0+w*.1/s.arc[-1]),np.array(v0-hh*.72/s.len),0.); n=nrm(e*[1,1,0]); tg=np.array([-n[1],n[0],0]); wd=w*.55*(1-t*.75)*(1+.15*np.sin(t*17)); L=hh*1.15; P=e+tg*(q*wd+.006*t*t)[...,None]+n*(.003+.030*np.sin(t*2.0)+.004*q*q*t)[...,None]+np.array([0,0,-1.])*(L*(t-.28*t**3)+0*q)[...,None]
    if (gnorm(P)[4,2]*n).sum()>0: P=P[:,::-1]
    A.grid(P,np.stack([q*wd,L*t+0*q],-1),'ZZ_GLOSSY',mat_col); return m
def figure(k,p,x0):
    r=np.random.default_rng(300+k); girl=k%2==1; A=Acc(); e=bpy.data.objects.new(f'FIG_{k+1}',None); e.empty_display_size=.2; COL.objects.link(e); e.location=(x0,0,0)
    wd=(1.,.95,1.06,.98,.95,1.04)[k]; jz=.425
    T=Sheet(r,[(.752,.029,.027,0),(.740,.062,.042,0),(.718,.100*wd,.055,0),(.640,.094*wd,.066,-.003),(.545,.088*wd,.068,-.003),(jz,.122*wd,.098,0)],8,104,40,.115,.0013,(.20,.34),2.2+.3*r.random(),.17,0,(0,0),.0015,.005,True,k*11)
    sk=[(.50,.080*wd,.062,0),(.40,.112*wd,.092,0),(.22,.142*wd,.122,0),(.075,.164*wd,.146,0)]
    if girl: K=Sheet(r,sk,8,60*4+1,13,.03,.0012,(.2,.4),2.4,  .0001,60,(.0015,.0062),.0008,0.,True,k*13)
    else: K=Sheet(r,sk,8,110,34,.11,.0016,(.24,.42),2.5,.15,0,(0,0),.0017,.006,True,k*13)

    for q in K.ribs:
        P=[(sx*math.sin(q)*.965,-sy*math.cos(q)*.965,z) for z,sx,sy,_ in [(.735,.07,.04,0),(.545,.080*wd,.060,0)]+sk[1:]+[(.014,.160*wd,.141,0)]]; tube(A,P,[.0026+.0008*r.random()]*len(P),'ZZ_BAMBOO',(1,1,1),4,.7,(math.sin(q),-math.cos(q),.01),int(q*7),0,True,14)
    a=np.r_[K.ribs,K.ribs[:2]+2*PI]; a=np.interp(np.linspace(0,1,33),np.linspace(0,1,len(a)),a); ka=np.r_[K.ribs,K.ribs[:2]+2*PI]; ho_=lambda f: np.interp(a,ka,f(ka))
    for z,sx,sy,_ in sk[1:]+[(.018,.166*wd,.147,0)]: tube(A,np.stack([sx*.935*ho_(np.sin),-sy*.935*ho_(np.cos),z+.004*a/6+0*a],-1),[.0024]*33,'ZZ_BAMBOO',(1,1,1),4,1.,(0,0,1),3)

    for sd in(-1,1):
        tube(A,[(sd*.052,-.045,.19),(sd*.055,-.060,.05),(sd*.055,-.062,.020)],[.030,.034,.030],'ZZ_GLOSSY',p['lin'],12,1.,(0,1,0),k+sd,.0022,False,9); t=np.linspace(0,PI,15); q=np.linspace(0,1,14); T_,Q_=np.meshgrid(t,q); w=.0265*np.sin(np.clip(Q_*.90+.09,0,1)*PI)**.42; h=.037*(1-.55*Q_)*np.sin(np.clip(Q_*.95+.12,0,1)*PI)**.35; yaw=sd*.16; X=w*np.cos(T_); Y=-(Q_*.105-.025); Z=.007+h*np.sin(T_)**.75+.0012*tin(X+.1,Y+.3,.05,k); G=np.stack([sd*.058+X*math.cos(yaw)-Y*math.sin(yaw),-.075+X*math.sin(yaw)+Y*math.cos(yaw),Z],-1); G=G if gnorm(G)[6,7,2]>0 else G[:,::-1]; A.grid(G,np.stack([X,Y],-1),'ZZ_GLOSSY',p['shoe']); b=np.concatenate([G[:,0],G[::-1,-1]]); b=np.r_[b,b[:1]]; b[:,2]=.0095; n=nrm(b-b[:-1].mean(0)); S=np.stack([b+n*.0022,b+n*.0028-[0,0,.0088]]); S=S if (gnorm(S)[0]*n).sum()>0 else S[:,::-1]; A.grid(S,np.stack([np.broadcast_to(np.arange(len(b))*.008,(2,len(b))),np.array([[0.],[.009]])+np.zeros((2,len(b)))],-1),'ZZ_GOUACHE',(.86,.83,.75))
    mask=tear(A,K,p['ski'],-.62,.265,.030,.046,r,k) if k==4 else None
    K.add(A,'ZZ_GLOSSY' if girl else p['pat2'],p['ski'],p['mot2'],mask); full=[-PI+.02,PI-.02]
    if girl:
        C,_,N=band(A,K,full,[.098,.098],.016,'ZZ_FOIL',(1,1,1),r,170,.0068,3,.001,k)

        t=np.linspace(-1,1,22)[None]; q=np.linspace(0,1,36)[:,None]; z=.455-q*.325; th=t*(.40+.02*q); K2=Sheet(np.random.default_rng(1),[(z_,a_+.009,b_+.009,c_) for z_,a_,b_,c_ in sk],8,110,24,.04,.0020,(.17,.3),2.5,.1,0,(0,0),.0015,.003,False,k*3,K.ribs); PP=K2.on(K2.a_of(th),K2.v_of(z+0*th),.001+.006*np.abs(t)**6*np.clip(np.sin(q*7+k),0,1)); A.grid(PP,np.stack([th*.12,z+0*th],-1),p['pat'],p['pan'],p['mot2'])
        for s_ in(-.38,.38): band(A,K2,[s_*.97,s_*1.03],[.452,.134],.009,'ZZ_FOIL',(1,1,1),r,50,.0022,3,.002,k)
        C,_,N=band(A,K2,[-.42,.42],[.136,.136],.014,'ZZ_FOIL',(1,1,1),r,40,.0024,3,.002,k+1); fringe(A,C-[0,0,.005],N,.042,.0030,'ZZ_TISSUE',p['fr'],r,5,.010,.008)
        a=np.linspace(-PI,PI,150); C=T.on(T.a_of(a),T.v_of(jz+.004+0*a),-.004); N=nrm(C*[1,1,0]); fringe(A,C,N,.085,.0042,'ZZ_TISSUE',p['fr'],r,6,.020,.010,0,p['fr2'])
    else:
        C,_,N=band(A,K,full,[.150,.150],.011,'ZZ_FOIL',(1,1,1),r,140,.0012,3,.002,k); band(A,K,full,[.118,.118],.046,'ZZ_GLOSSY_B',p['pan'],r,140,.0010,5,.002,k+3); C,_,N=band(A,K,full,[.088,.088],.010,'ZZ_FOIL',(1,1,1),r,140,.0016,3,.002,k+1); fringe(A,C-[0,0,.004],N,.034,.0040,'ZZ_TISSUE',p['fr'],r,5,.009,.007)
        a=np.linspace(-PI,PI,150); C=T.on(T.a_of(a),T.v_of(jz+.004+0*a),-.003); fringe(A,C,nrm(C*[1,1,0]),.045,.0040,'ZZ_TISSUE',p['fr'],r,5,.014,.008,0,p['fr2'])
        for s_ in(-1,1):
            t=np.linspace(0,1,14); P=np.array([s_*.012+.02,-.092,.505])+np.stack([s_*.020*t+.004*np.sin(t*6),-.034*np.sin(t*1.7)-.012*t,-(.17+.02*s_)*t],-1); w=np.array([.011,.002,0]); G=np.stack([P-w,P-[0,.0025,0],P+w]); A.grid(G,np.stack([np.array([0,.011,.022])[:,None]+np.zeros((3,14)),np.broadcast_to(t*.17,(3,14))],-1),'ZZ_CREPE',p['acc'])
    T.add(A,p['pat'],p['jac'],p['mot']); band(A,T,full,[jz+.010,jz+.010],.017,'ZZ_FOIL',(1,1,1),r,140,.0014,4,.003,k+5); band(A,T,full,[jz+.030,jz+.030],.009,'ZZ_GLOSSY',p['acc'],r,140,.0012,3,.002,k+6)
    band(A,T,[.02,.16,.55,1.05,1.30,1.36],[.745,.722,.700,.672,.62,.45],.013,'ZZ_FOIL',(1,1,1),r,90,.0016,4,.003,k+7)
    for th,z in((.24,.715),(.98,.677),(1.32,.60),(1.34,.52)): c=T.on(np.array(T.a_of(th)),np.array(T.v_of(z)),.004); ball(A,c,.0052,'ZZ_CREPE',p['acc'],int(z*99),10,.15)
    if k in(0,2,4): a=np.linspace(-PI,PI,150); C=T.on(T.a_of(a),T.v_of(.512+0*a),.001); N=nrm(C*[1,1,0]); G=np.stack([C+N*.002+[0,0,h]+N*b for h,b in((.010,0),(.005,.0022),(-.001,.0010),(-.006,.0026),(-.011,0))]); A.grid(G,np.stack([np.broadcast_to(a*.085,(5,150)),np.broadcast_to(np.arange(5)[:,None]*.006,(5,150))],-1),'ZZ_CREPE',p['acc']); ball(A,(.02,-.080,.505),.013,'ZZ_CREPE',p['acc'],k,14,.22,(1.2,.8,.8))

    dy=r.uniform(-.008,.010);
    for sd in(-1,1): h=r.uniform(-.010,.012); sleeve(A,r,(sd*.058*wd,.004,.706),(sd*(.158+.01*r.random())*wd,.004+dy,.575+h),(sd*(.050+.006*r.random()),-.128,.522+h),p,sd,k)

    if girl or k==4:
        for lay,(w0,cc,o0,ph) in enumerate(((.076,p['pan'],.0042,.0),(.050,p['acc'],.0070,.39))):
            n=121; a=np.linspace(-PI,PI,n); m=8; q=((a+ph)/(2*PI)*m)%1; lob=.60+.40*np.abs(np.sin(q*PI))**.55-.07*np.exp(-((q-.5)/.06)**2); s_=np.r_[np.linspace(0,.80,6),.86,.93,1.]; V0=T.v_of(.750)*0+.004; G=np.stack([T.on(T.a_of(a),V0+(w0/T.len)*lob*x,o0*min(1,x*3)+.007*x**3*np.clip(.3+tin(a*.08,a*0,.12,k+lay),0,1.2)) for x in s_]); uv=np.stack([np.broadcast_to(a*.08,(9,n)),np.broadcast_to(-s_[:,None]*w0,(9,n))],-1); i=6; A.grid(G[:i+1],uv[:i+1],p['pat'] if lay==0 else 'ZZ_GLOSSY',cc,p['mot2']); A.grid(G[i:]+gnorm(G)[i:]*.0002,uv[i:],'ZZ_FOIL',(1,1,1))
    a=np.linspace(-PI,PI,90)
    for i,(R,z,w,c) in enumerate(((.031,.748,.034,p['fl'] if girl else p['acc']),(.029,.757,.026,(.90,.86,.78)))): C=np.stack([R*np.sin(a),-R*.95*np.cos(a),z+0*a],-1); ruffle(A,C,nrm(np.stack([np.sin(a),-np.cos(a),.12+0*a],-1)),w,'ZZ_CREPE',c,r,26+4*i,.0062,230,.35,k+i,4)

    x,y=np.meshgrid(np.linspace(-1,1,15),np.linspace(0,1,24)); ro=r.uniform(-.07,.07); w,h=.0315,.108; X=x*w; Yy=(y-.5)*h; X,Yy=X*math.cos(ro)-Yy*math.sin(ro),X*math.sin(ro)+Yy*math.cos(ro); zc=.612; base=T.on(T.a_of(X/.088+.0),T.v_of(zc-Yy),.0); fy=base[...,1]; fy=fy.min()*.45+.55*fy-.0045; cu=(np.abs(x)**3*np.abs(2*y-1)**4)*np.where(y>.5,np.where(x>0,.013,.004),np.where(x>0,.003,.007)); G=np.stack([X,fy-cu-.0010*tin(X+.1,Yy+.2,.08,k),zc-Yy+cu*.3*(y-.5)],-1); A.grid(G,np.stack([(x+1)/2,1-y],-1),f'ZZ_PLAQUE_{k%2}',(1,1,1))
    q=np.stack([G[:, -1],G[:,-1]+[-.0003,.0010,0]]);

    def stick(s,th,z,w,h,ro,off=.0035): x,y=np.meshgrid(np.linspace(-1,1,9),np.linspace(-1,1,7)); X=x*w*math.cos(ro)-y*h*math.sin(ro); Y=x*w*math.sin(ro)+y*h*math.cos(ro); P=s.on(s.a_of(th+X/.12),s.v_of(z-Y),off+.006*np.clip(x-.2,0,1)**2*np.clip(y,0,1)); A.grid(P,np.stack([(x+1)/2,(1-y)/2],-1),'ZZ_STICKER',(1,1,1))
    if k in(0,3): stick(K if k==0 else K2,.45 if k==0 else .1,.30,.024,.015,.12-.3*(k==3),.0045)
    if k==5: stick(T,-.55,.47,.022,.014,-.2,.004)

    p_=(1.04,.95,.89,1.10,.99,.85)[k]; H=head(k,r,girl,p); top=max(v[:,2].max() for v in H.V)+.848; sc=p_/top; lx,ly=((.012,-.02),(-.03,-.012),(.028,.0),(-.014,-.03),(.045,-.025),(-.02,.012))[k]
    sun=nrm(np.array([(-1,-.4,.2),(1,-.3,.2),(-.7,.6,.3),(-1,-.2,.1),(1,-.5,.2),(.5,-.9,.2)][k],float)); age=(.35,.65,.55,.30,1.,.60)[k]
    lean=lambda V: np.stack([V[:,0]+lx*V[:,2]**1.3*np.sign(1),V[:,1]+ly*V[:,2]**1.3,V[:,2]],-1)*sc if False else np.stack([V[:,0]+lx*np.clip(V[:,2],0,2)**1.3,V[:,1]+ly*np.clip(V[:,2],0,2)**1.3,V[:,2]],-1)*sc
    b=A.make(f'FIG_{k+1}_BODY',e,r,age,sun,lean); hz=.848; ho=H.make(f'FIG_{k+1}_HEAD',e,r,age,sun,lambda V:(V+[0,0,.105])*sc,1.); ho.location=lean(np.array([[0,-.004,hz-.105]]))[0]; ho.rotation_euler=((.03,0,.05,.02,-.02,.06)[k],(.02,-.05,.05,-.02,.075,-.03)[k],(-.05,.07,-.03,.04,.10,-.08)[k])
    if k==5:
        B=Acc(); S=Sheet(r,[(.31,.150,.128,0),(.20,.160,.142,0),(.10,.190,.170,0),(.03,.200,.182,0),(.004,.215,.20,0)],9,110,40,.06,.0060,(.26,.5),1.,.1,0,(0,0),.004,.0,False,77); top=np.interp(np.linspace(0,1,110),np.linspace(0,1,14),r.uniform(-.02,.055,14)); S.P[...,2]+=np.linspace(1,0,40)[:,None]**2*top[None]; S.P[:,-1]=S.P[:,0]; B.grid(S.P,S.uv,'ZZ_PE_FILM',(1,1,1)); B.make(f'FIG_{k+1}_BAG',e,r,age,sun,lean)
    t=sum(len(o.data.polygons)*2 for o in e.children); print(e.name,'tris',t,'dims',[round(v,3) for v in (np.max([np.array(o.matrix_basis@c_.co) for o in e.children for c_ in o.data.vertices],0))]); return t
bpy.ops.wm.read_factory_settings(use_empty=True); COL=bpy.data.collections.new('ZHIZHA'); bpy.context.scene.collection.children.link(COL); materials()
W_=(.88,.84,.76)
PAL=[dict(jac=(.13,.23,.50),mot=(.84,.66,.28),pat='ZZ_GLOSSY_R',ski=(.80,.58,.17),pat2='ZZ_GLOSSY_B',mot2=(.70,.22,.16),pan=(.16,.40,.36),acc=(.76,.15,.17),fl=(.86,.35,.47),fr=(.85,.42,.50),fr2=(.88,.74,.30),lin=(.72,.30,.33),shoe=(.12,.11,.13),hat=(.13,.14,.24)),
 dict(jac=(.79,.25,.42),mot=(.93,.80,.52),pat='ZZ_GLOSSY_G',ski=(.10,.42,.33),mot2=(.88,.70,.35),pan=(.86,.66,.22),acc=(.20,.34,.62),fl=(.90,.40,.30),fr=(.88,.72,.30),fr2=(.80,.25,.35),lin=(.85,.75,.45),shoe=(.70,.15,.18)),
 dict(jac=(.14,.42,.30),mot=(.87,.76,.42),pat='ZZ_GLOSSY_B',ski=(.72,.27,.15),pat2='ZZ_GLOSSY_R',mot2=(.86,.66,.28),pan=(.20,.28,.55),acc=(.82,.20,.17),fl=(.90,.72,.28),fr=(.88,.70,.25),fr2=(.35,.55,.42),lin=(.30,.40,.62),shoe=(.12,.11,.13)),
 dict(jac=(.17,.50,.55),mot=(.91,.70,.62),pat='ZZ_GLOSSY_G',ski=(.77,.21,.17),mot2=(.90,.74,.36),pan=(.84,.42,.52),acc=(.84,.62,.18),fl=(.84,.20,.32),fr=(.90,.55,.62),fr2=(.36,.62,.52),lin=(.88,.80,.55),shoe=(.18,.26,.52)),
 dict(jac=(.38,.22,.45),mot=(.82,.68,.36),pat='ZZ_GLOSSY_R',ski=(.80,.70,.42),pat2='ZZ_GLOSSY_G',mot2=(.64,.30,.26),pan=(.24,.44,.38),acc=(.74,.24,.18),fl=(.86,.50,.25),fr=(.82,.62,.42),fr2=(.60,.36,.52),lin=(.45,.52,.62),shoe=(.12,.11,.13),hat=(.32,.15,.17)),
 dict(jac=(.83,.36,.16),mot=(.96,.84,.52),pat='ZZ_GLOSSY_B',ski=(.17,.26,.55),mot2=(.90,.84,.62),pan=(.76,.24,.38),acc=(.18,.48,.42),fl=(.88,.34,.46),fr=(.30,.58,.50),fr2=(.90,.74,.34),lin=(.86,.58,.62),shoe=(.70,.18,.22))]
print('tris',sum(figure(k,PAL[k],(k-2.5)*.55) for k in range(6)))
for o in COL.objects:
    if o.type!='MESH': continue
    me=o.data; I=np.empty(len(me.polygons),'i'); me.polygons.foreach_get('material_index',I); u=sorted(set(I.tolist())); ms=[me.materials[i] for i in u]; me.materials.clear(); [me.materials.append(m) for m in ms]; me.polygons.foreach_set('material_index',np.searchsorted(u,I).astype('i')); me.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True); import os; print('MB',round(os.path.getsize(OUT)/1e6,2))
