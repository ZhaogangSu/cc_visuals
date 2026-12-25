"""render script"""
import bpy,os,math,random,numpy as np
from mathutils import Vector,Matrix
from h19 import *
HERE_=os.path.dirname(os.path.abspath(__file__));D=bpy.data;G=.0055;Q=16
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
def unit(a):return a/(np.linalg.norm(a,axis=-1,keepdims=True)+1e-12)
_T=np.random.default_rng(7).random((32,32,32))*2-1
def nz(x,y,z=0.):
    p=[np.asarray(q,float)+100 for q in np.broadcast_arrays(x,y,z)];i=[np.floor(q).astype(int) for q in p];f=[q-k for q,k in zip(p,i)];f=[t*t*(3-2*t) for t in f];o=0
    for a in(0,1):
        for b in(0,1):
            for c in(0,1):o=o+_T[(i[0]+a)%32,(i[1]+b)%32,(i[2]+c)%32]*(f[0] if a else 1-f[0])*(f[1] if b else 1-f[1])*(f[2] if c else 1-f[2])
    return o
def up(X,ax,cyc=False,lin=False):
    """render script"""
    X=np.moveaxis(np.asarray(X,float),ax,0);n=len(X);g=(lambda k:X[(np.arange(n)+k)%n]) if cyc else (lambda k:X[np.clip(np.arange(n)+k,0,n-1)])
    m=(g(0)+g(1))/2 if lin else (-g(-1)+9*g(0)+9*g(1)-g(2))/16;o=np.empty((2*n,)+X.shape[1:]);o[::2]=X;o[1::2]=m
    return np.moveaxis(o if cyc else o[:-1],0,ax)
def up2(X,cyc=False,lin=False):return up(up(X,1,cyc,lin),0,False,lin)
def grad(X,ax,cyc):
    if cyc and ax==1:return np.roll(X,-1,1)-np.roll(X,1,1)
    return np.gradient(X,axis=ax)*2
def normal(X,cyc,ref):
    n=unit(np.cross(grad(X,1,cyc),grad(X,0,cyc)));return n*(1 if (n*ref).sum(-1).mean()>0 else -1)
def quads(nv,nu,cyc,flip=False):
    I=np.arange(nv*nu).reshape(nv,nu);A=I if cyc else I[:,:-1];B=np.roll(I,-1,1) if cyc else I[:,1:];F=np.stack([A[:-1],B[:-1],B[1:],A[1:]],-1).reshape(-1,4);return F[:,::-1] if flip else F
class Bag:
    """render script"""
    def __init__(s):s.V=[[],[]];s.F=[];s.M=[];s.UV=[];s.Q=[];s.n=0
    def add(s,Va,Vb,F,m,uv=None,q=None):
        Va,Vb=np.reshape(Va,(-1,3)),np.reshape(Vb,(-1,3));F=np.asarray(F);n=len(Va);s.V[0].append(Va);s.V[1].append(Vb);s.F.append(F+s.n);s.M.append(np.full(len(F),m));s.UV.append(np.zeros((n,2)) if uv is None else np.reshape(uv,(n,2)));s.Q.append(np.tile([0,.5,0,0.],(n,1)) if q is None else np.reshape(q,(n,4)));s.n+=n
    def build(s,name,mats,smooth=True):
        V=np.concatenate(s.V[0]);F=np.concatenate([f for f in s.F]);me=D.meshes.new(name);k=F.shape[1];me.vertices.add(len(V));me.vertices.foreach_set('co',V.ravel());me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.ravel().astype(np.int32));me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,F.size,k,dtype=np.int32))
        for m in mats:me.materials.append(m)
        me.polygons.foreach_set('material_index',np.concatenate(s.M).astype(np.int32));me.update(calc_edges=True);me.shade_smooth() if smooth else None
        uv=me.uv_layers.new(name='布');uv.data.foreach_set('uv',np.concatenate(s.UV)[F.ravel()].ravel());a=me.color_attributes.new('q','FLOAT_COLOR','POINT');a.data.foreach_set('color',np.concatenate(s.Q).ravel())
        o=D.objects.new(name,me);bpy.context.scene.collection.objects.link(o);W=np.concatenate(s.V[1])
        if np.abs(W-V).max()>1e-5:
            o.shape_key_add(name='平时');k=o.shape_key_add(name='缩');k.data.foreach_set('co',W.ravel());drive(k,'value','sway',o)
        return o
_ROOT=[None]
def drive(owner,path,prop,idb=None,expr='v',idx=-1):
    f=owner.driver_add(path,idx) if idx>=0 else owner.driver_add(path);d=f.driver;d.type='SCRIPTED';v=d.variables.new();v.name='v';v.type='SINGLE_PROP';v.targets[0].id=_ROOT[0];v.targets[0].data_path=f'["{prop}"]';d.expression=expr
def key(root,prop,kv):
    for f,v in kv:root[prop]=float(v);root.keyframe_insert(f'["{prop}"]',frame=f)
def douse(root,f):
    """render script"""
    key(root,'phone_glow',[(f-3,1),(f-1,.25),(f+1,.6),(f+3,0)]);key(root,'phone_drop',[(f-4,0),(f+5,1)]);key(root,'sway',[(f-3,0),(f+2,.85),(f+5,1),(f+12,.55),(f+34,.12)])

class NT:
    def __init__(s,name):
        s.m=D.materials.new(name);s.m.use_nodes=True;s.t=s.m.node_tree;s.b=s.t.nodes['Principled BSDF']
    def n(s,k,inp={},**at):
        o=s.t.nodes.new('ShaderNode'+k)
        for a,v in at.items():setattr(o,a,v)
        for a,v in inp.items():s.put(o.inputs[a],v)
        return o
    def put(s,i,v):
        if hasattr(v,'bl_idname') and hasattr(v,'outputs'):v=v.outputs[0]
        if isinstance(v,bpy.types.NodeSocket):s.t.links.new(v,i)
        else:i.default_value=v
    def math(s,op,a,b=0.,c=0.,clamp=False):
        o=s.n('Math',operation=op,use_clamp=clamp)
        for k,v in enumerate((a,b,c)):s.put(o.inputs[k],v)
        return o.outputs[0]
    def ramp(s,x,a,b,lo=0.,hi=1.):return s.n('MapRange',{'Value':x,'From Min':a,'From Max':b,'To Min':lo,'To Max':hi},interpolation_type='SMOOTHSTEP').outputs[0]
    def noise(s,v,sc,det=4.,dist=0.,rough=.55):return s.n('TexNoise',{'Vector':v,'Scale':sc,'Detail':det,'Distortion':dist,'Roughness':rough}).outputs[0]
    def scale(s,v,xyz):return s.n('Mapping',{'Vector':v,'Scale':xyz}).outputs[0]
    def mix(s,f,a,b):
        o=s.n('Mix',data_type='RGBA');I=[i for i in o.inputs if i.type=='RGBA'];s.put(o.inputs[0],f)
        for i,v in zip(I,(a,b)):s.put(i,(*v,1) if isinstance(v,tuple) and len(v)==3 else v)
        return [q for q in o.outputs if q.type=='RGBA'][0]
    def bump(s,h,dist,st=1.,prev=None):
        o=s.n('Bump',{'Height':h,'Distance':dist,'Strength':st})
        if prev is not None:s.put(o.inputs['Normal'],prev)
        return o.outputs[0]
    def set(s,**k):
        for a,v in k.items():s.put(s.b.inputs[a.replace('_',' ')],(*v,1) if isinstance(v,tuple) and len(v)==3 and a not in('Normal','Subsurface_Radius') else v)
        return s.m
def nylon(name,col,fade,rough,inner=False,im=None):
    t=NT(name);uv=t.n('UVMap',uv_map='布').outputs[0];ob=t.n('TexCoord').outputs['Object'];at=t.n('Attribute',attribute_name='q');sp=t.n('SeparateColor',{'Color':at.outputs['Color']}).outputs;seam,rnd,worn,wet=sp[0],sp[1],sp[2],at.outputs['Alpha']
    big=t.noise(uv,7,3,.6);mid=t.noise(uv,48,5,1.4);fine=t.noise(uv,260,3,.8)
    c=t.mix(t.math('MULTIPLY',big,t.math('MULTIPLY_ADD',rnd,.5,.35)),col,fade);c=t.mix(t.math('MULTIPLY',worn,.42),c,tuple(min(1,x*1.7+.012) for x in fade))
    down=t.ramp(t.noise(uv,75,2,2.),.46,.66);c=t.mix(t.math('MULTIPLY',down,.18),c,tuple(x*.55 for x in col))
    grime=t.math('MULTIPLY',t.ramp(seam,.35,1.),t.ramp(mid,.35,.62));c=t.mix(t.math('MULTIPLY',grime,.55),c,(.016,.011,.016))
    wv=t.math('ADD',wet,t.math('MULTIPLY_ADD',t.noise(ob,16,5,.8),1.1,-.42));w=t.ramp(wv,.50,.58);tide=t.math('MULTIPLY',t.ramp(wv,.43,.495),t.math('SUBTRACT',1.,t.ramp(wv,.495,.53)))
    c=t.mix(t.math('MULTIPLY',w,.55),c,tuple(x*.38 for x in col));c=t.mix(t.math('MULTIPLY',tide,.34),c,(.30,.27,.33))
    r=t.math('ADD',t.math('MULTIPLY_ADD',mid,.26,rough-.13),t.math('MULTIPLY',grime,.22));r=t.math('SUBTRACT',r,t.math('MULTIPLY',worn,.10));r=t.math('SUBTRACT',r,t.math('MULTIPLY',w,.10));r=t.math('ADD',r,t.math('MULTIPLY',tide,.2),clamp=True)

    rg=lambda v,sc,d:t.math('ABSOLUTE',t.math('SUBTRACT',t.noise(v,sc,2,d),.5));pat=t.ramp(big,.38,.62,.35,1.);n=None
    if im:n=t.bump(t.n('TexImage',{'Vector':t.scale(uv,(1/AT[0],1/AT[1],1))},image=im,interpolation='Cubic',extension='EXTEND').outputs[0],.004,1.)
    n=t.bump(t.math('MULTIPLY',rg(uv,60,1.6),pat),.0036,.6,n);n=t.bump(rg(uv,170,1.),.0009,.6,n);n=t.bump(rg(uv,430,.7),.00022,.6,n)
    gr=lambda ax:t.ramp(t.math('ABSOLUTE',t.math('SUBTRACT',t.math('FRACT',t.math('MULTIPLY',t.n('SeparateXYZ',{'Vector':uv}).outputs[ax],270.)),.5)),.40,.47)
    n=t.bump(t.math('MAXIMUM',gr(0),gr(1)),.00012,.7,n)
    wx=t.n('TexWave',{'Vector':uv,'Scale':310.,'Distortion':.6},bands_direction='X').outputs[1];wy=t.n('TexWave',{'Vector':uv,'Scale':310.,'Distortion':.6},bands_direction='Y').outputs[1];n=t.bump(t.math('ADD',wx,wy),.00006,.5,n)
    if not inner:
        sn=t.ramp(t.noise(t.scale(uv,(2.2,900,1)),1.,1.),.735,.76);n=t.bump(t.math('MULTIPLY',sn,t.ramp(big,.5,.62)),.0005,.8,n);c=t.mix(t.math('MULTIPLY',t.math('MULTIPLY',sn,t.ramp(big,.5,.62)),.4),c,(.20,.11,.28))
    return t.set(Base_Color=c,Roughness=r,Normal=n,Sheen_Weight=.07,Sheen_Roughness=.3,Specular_IOR_Level=.44,Coat_Weight=t.math('MULTIPLY',w,.22),Coat_Roughness=.22,Anisotropic=.25)
def knit():
    t=NT('罗纹袖口');uv=t.n('UVMap',uv_map='布').outputs[0];n=t.bump(t.n('TexWave',{'Vector':uv,'Scale':130.,'Distortion':2.},bands_direction='Y').outputs[1],.0005,.7);n=t.bump(t.noise(uv,900,2),.0006,.6,n);c=t.mix(t.ramp(t.noise(uv,30,5),.4,.7),(.030,.012,.050),(.075,.050,.090));return t.set(Base_Color=c,Roughness=.88,Normal=n,Sheen_Weight=.5,Specular_IOR_Level=.2)
def fur_m(name,a,b):
    t=NT(name);at=t.n('Attribute',attribute_name='q');sp=t.n('SeparateColor',{'Color':at.outputs['Color']}).outputs;return t.set(Base_Color=t.mix(sp[0],a,b),Roughness=t.math('MULTIPLY_ADD',sp[1],.2,.38),Specular_IOR_Level=.5,Subsurface_Weight=.0)
def steel(name,paint,chip=.55,rough=.42):
    """render script"""
    t=NT(name);ob=t.n('TexCoord').outputs['Object'];geo=t.n('NewGeometry').outputs['Pointiness'];a=t.noise(ob,26,8,.4,.62);b=t.noise(ob,140,5,.5);e=t.math('MULTIPLY',t.ramp(geo,.505,.56),.16);z=t.n('SeparateXYZ',{'Vector':ob}).outputs[2];low=t.ramp(z,.16,.0,0.,.13)
    h=t.math('ADD',t.math('ADD',a,e),t.math('ADD',low,t.math('MULTIPLY',b,.10)));ch=t.ramp(h,chip+.10,chip+.112);ru=t.math('MULTIPLY',ch,t.ramp(t.noise(ob,60,6,1.),.40,.56));halo=t.math('MULTIPLY',t.ramp(h,chip+.03,chip+.10),t.math('SUBTRACT',1.,ch))
    c=t.mix(t.ramp(t.noise(ob,9,4),.3,.7),paint,tuple(x*.62 for x in paint));c=t.mix(t.math('MULTIPLY',halo,.65),c,(.10,.038,.014));c=t.mix(ch,c,(.33,.32,.31));rc=t.mix(b,(.052,.017,.007),(.20,.070,.022));c=t.mix(ru,c,rc)
    sc=t.ramp(t.noise(t.scale(ob,(1,1,.05)),420,2),.66,.72);met=t.math('MULTIPLY',ch,t.math('SUBTRACT',1.,ru));r=t.math('ADD',t.math('MULTIPLY_ADD',a,.3,rough-.15),t.math('MULTIPLY',ru,.42),clamp=True)
    n=t.bump(t.math('SUBTRACT',1.,ch),.0004,.9);n=t.bump(t.math('MULTIPLY',ru,b),.0011,.8,n);n=t.bump(t.noise(ob,500,2),.00006,.5,n);n=t.bump(sc,.00008,.4,n);return t.set(Base_Color=c,Metallic=met,Roughness=r,Normal=n)

def seamfields(seam,cyc):
    """render script"""
    nv,nu=seam.shape;row=seam.mean(1)>.8;r=np.nonzero(row)[0];dh=np.abs(np.arange(nv)[:,None]-r[None]).min(1)[:,None]*G*np.ones((nv,nu)) if len(r) else np.full((nv,nu),1.);dv=np.full((nv,nu),1.)
    for j in range(nv):
        jj=j if not row[j] else min(j+1,nv-1);jj=jj if not row[jj] else max(j-1,0);i=np.nonzero(seam[jj])[0] if not row[jj] else []
        if len(i):d=np.abs(np.arange(nu)[:,None]-np.asarray(i)[None]);d=np.minimum(d,nu-d) if cyc else d;dv[j]=d.min(1)*G
    return dh,dv,r
def sheet(bag,P,Pin,seam,cyc,m,uv0,seed,worn=None,wet=1.):
    """render script"""
    nv,nu=seam.shape;dh,dv,r=seamfields(seam,cyc);UV=np.stack(np.meshgrid(np.arange(nu)*G,np.arange(nv)*G),-1).astype(float);dh,dv=up2(dh,cyc,True),up2(dv,cyc,True);uv=np.stack(np.meshgrid(np.arange(dh.shape[1])*G/2,np.arange(dh.shape[0])*G/2),-1);U,W=uv[...,0],uv[...,1]
    kh,kv=np.round(W/(Q*G)),np.round(U/.1);rip=lambda x,k:.55*np.abs(np.sin(x*330+5*nz(x*26,k*3.1,seed)))+.45*np.abs(np.sin(x*570+6*nz(x*40,k*5.7,seed+3)))
    amp=.45+.75*np.clip(nz(U*9,W*9,seed)+.5,0,1);d=-.0017*rip(U,kh)*np.exp(-dh/.0085)*(1-np.exp(-dh/.0016))*amp-.0015*rip(W,kv)*np.exp(-dv/.0075)*(1-np.exp(-dv/.0016))*amp-.0011*np.exp(-(dh/.0022)**2)-.0010*np.exp(-(dv/.0022)**2)
    rr,sg=seamsegs(seam);d+=creases(U,W,rr,sg,nu*G,.017,(.016,.042),(.0023,.0039),(.0011,.0027),np.random.default_rng(seed+40),nu*G if cyc else 0.)
    d+=.0042*sm(0,.036,dh)*sm(0,.040,dv)*(.75+.5*nz(kv*3.3+.5,kh*5.1+.5,seed))
    d+=.0005*nz(U*85,W*85,seed+8)*np.clip(np.minimum(dh,dv)/.02,0,1);out=[]
    for k in(0,1):
        X=P[k];ref=X-Pin[k];X=X.copy();X[1:-1]=.75*X[1:-1]+.125*(X[:-2]+X[2:]);X[:,1:-1]=.75*X[:,1:-1]+.125*(X[:,:-2]+X[:,2:]);X=up2(X,cyc);n=normal(X,cyc,up2(ref,cyc,True));X=X+n*d[...,None];out.append((X,n))
    X,n=out[0];fl=(np.cross(grad(X,1,cyc),grad(X,0,cyc))*n).sum(-1).mean()<0;nv2,nu2=X.shape[:2];s=np.exp(-np.minimum(dh,dv)/.006)
    rnd=np.random.default_rng(seed).random(9999)[(np.floor(W/(Q*G)).astype(int)*37+np.floor(U/.19+.5*(np.floor(W/(Q*G))%2)).astype(int))%9999];lap=X-(np.roll(X,3,0)+np.roll(X,-3,0)+np.roll(X,3,1)+np.roll(X,-3,1))/4;cv=np.clip((lap*n).sum(-1)/.0022,0,1);cv[:3]=cv[-3:]=0
    wo=np.clip(cv*.55*(1-s)+(0 if worn is None else up2(worn,cyc,True)),0,1);z=X[...,2];we=np.clip(.44*sm(.36,.03,z)+.40*sm(.80,.93,z)*sm(.2,-.5,-n[...,2])+.12*(1-sm(.0,.02,dh)),0,1)*wet
    F=quads(nv2,nu2,cyc,fl);u=uv+np.array(uv0);bag.add(X,out[1][0],F,m,u,np.stack([s,rnd,wo,we],-1));return out,(dh,dv,uv)
AT=(2.16,.90);RES=.0006;ORG={'body':(0,0),'slA':(1.22,0),'slB':(1.65,0),'hood':(1.22,.61),'pocket':(1.955,.61)}
def creases(U,W,rows,segs,L,step,ln,wd,dp,rng,cyc=0.,spread=.62):
    """render script"""
    H=np.zeros(U.shape);du,dw=U[0,1]-U[0,0],W[1,0]-W[0,0];u0,w0=U[0,0],W[0,0];nh,nw=U.shape;S_=[]
    for v in rows:
        for sg in(-1,1):
            x=rng.uniform(0,step)
            while x<L:S_.append((x,v,sg*math.pi/2));x+=step*rng.choice([.35,.7,1.,1.5,2.3])*rng.uniform(.7,1.3)
    for u,a,b in segs:
        for sg in(0,math.pi):
            x=a+rng.uniform(.2,1)*step
            while x<b:S_.append((u,x,sg));x+=step*rng.uniform(.6,2.1)
    for x,y,an in S_:
        an+=rng.normal(0,spread*.75);l=rng.uniform(*ln)*rng.choice([.6,1.,1.,1.5]);w=rng.uniform(*wd);d=rng.uniform(*dp)*rng.choice([-1,-1,-1,.7]);cu=rng.normal(0,9.);r=l+4*w;c,n=math.cos(an),math.sin(an)
        cx,cy=x+c*l/2,y+n*l/2;i0,i1=int((cx-u0-r*.75)/du),int((cx-u0+r*.75)/du)+2;j0,j1=max(0,int((cy-w0-r*.75)/dw)),min(nh,int((cy-w0+r*.75)/dw)+2)
        if j1<=j0:continue
        ii=np.arange(i0,i1);ii=ii%nw if cyc else ii[(ii>=0)&(ii<nw)]
        if not len(ii):continue
        g=np.ix_(np.arange(j0,j1),ii);px,py=U[g]-x,W[g]-y
        if cyc:px=(px+cyc/2)%cyc-cyc/2
        a=px*c+py*n;q=-px*n+py*c+cu*a*a;t=np.clip(a/l,0,1);ww=w*(.55+.9*t);k=np.exp(-(q/ww)**2)-.42*np.exp(-((np.abs(q)-1.9*ww)/ww)**2);H[g]+=d*k*(1-t)**1.2*(a<l)*np.exp(-(np.minimum(a,0)/.0012)**2)
    return H
def seamsegs(seam):
    nv,nu=seam.shape;row=seam.mean(1)>.8;R_=np.nonzero(row)[0];o=[]
    for a,b in zip(R_,R_[1:]):
        if b-a>5:
            m=(a+b)//2;o+=[(i*G,a*G,b*G) for i in np.nonzero(seam[m])[0]]
    return R_*G,o
def crease_image(Z):
    """render script"""
    w,h=int(AT[0]/RES),int(AT[1]/RES);im=np.zeros((h,w),np.float32);rng=np.random.default_rng(88)
    for n in('body','slA','slB','hood'):
        sd=Z[n+'.seam'];cyc=n[:2]=='sl';L_=sd.shape[1]*G;hh=int(sd.shape[0]*G/RES);ww=int(L_/RES);U,W=np.meshgrid(np.arange(ww)*RES,np.arange(hh)*RES);r,sg=seamsegs(sd);k=L_ if cyc else 0.
        H=creases(U,W,r,sg,L_,.0062,(.008,.028),(.0007,.0015),(.00026,.00070),rng,k)+creases(U,W,r,sg,L_,.0058,(.005,.014),(.0007,.0013),(.00010,.00026),rng,k,.4);x,y=int(ORG[n][0]/RES),int(ORG[n][1]/RES);im[y:y+hh,x:x+ww]=H[:h-y,:w-x]
    ww,hh=int(.172/RES),int(.205/RES);U,W=np.meshgrid(np.arange(ww)*RES,np.arange(hh)*RES);x,y=int(ORG['pocket'][0]/RES),int(ORG['pocket'][1]/RES);im[y:y+hh,x:x+ww]=creases(U,W,[.0165,.19],[(.004,.02,.19),(.166,.02,.19)],.17,.0045,(.005,.017),(.0007,.0015),(.0002,.0005),rng)
    I=D.images.new('羽绒服细皱',w,h,float_buffer=True,is_data=True);px=np.ones((h,w,4),np.float32);px[...,:3]=np.clip(im/.004+.5,0,1)[...,None];I.pixels.foreach_set(px.ravel());I.update();I.pack();return I
def stitches(bag,out,cyc,rows,seam,m,rng):
    """render script"""
    L=[];nv,nu=seam.shape;isrow=seam.mean(1)>.8
    for r in rows:L.append([(2*r,i) for i in range(out[0][0].shape[1])])
    for i in range(nu):
        j=0
        while j<nv:
            if seam[j,i] and not isrow[j]:
                a=j
                while j<nv and seam[j,i] and not isrow[j]:j+=1
                if j-a>6 and not (seam[a:j,max(i-1,0)].all() and i>0):L.append([(k,2*i) for k in range(2*a-1,2*j)])
            j+=1
    for path in L:
        J=np.array(path);pts=[o[0][J[:,0],J[:,1]] for o in out];nn=[o[1][J[:,0],J[:,1]] for o in out];d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts[0],axis=0),axis=1))];n=int(d[-1]/.0042)
        if n<3:continue
        a=np.arange(n)*.0042+rng.uniform(-.0002,.0002,n);keep=rng.random(n)>.012;a=a[keep];T=np.stack([a,a+.0009,a+.0020,a+.0029],1);h=np.array([-.0005,.00035,.00035,-.0005]);R=.00034;Vs=[]
        for p,q in zip(pts,nn):
            C_=np.stack([np.interp(T,d,p[:,k]) for k in range(3)],-1);N_=unit(np.stack([np.interp(T,d,q[:,k]) for k in range(3)],-1));C_=C_+N_*(h[None,:,None]+.0002);t=unit(np.gradient(C_,axis=1));b=np.cross(t,N_);Vs.append(np.stack([C_+R*(math.cos(g)*N_+math.sin(g)*b) for g in(0,1.571,3.142,4.712)],2))
        k=len(a);b0=(np.arange(k)*16)[:,None,None];f=np.array([[s*4+g,s*4+(g+1)%4,s*4+4+(g+1)%4,s*4+4+g] for s in range(3) for g in range(4)])[None];bag.add(Vs[0],Vs[1],(b0+f).reshape(-1,4),m)
def boxes(bag,C2,A,B,N_,size,m):
    """render script"""
    s=np.array([(i,j,k) for i in(-1,1) for j in(-1,1) for k in(-1,1)],float)*np.array(size);V=[c[:,None]+s[None,:,0:1]*a[:,None]+s[None,:,1:2]*b[:,None]+s[None,:,2:3]*n[:,None] for c,a,b,n in zip(C2,A,B,N_)];f=np.array([(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]);bag.add(V[0],V[1],((np.arange(len(C2[0]))*8)[:,None,None]+f[None]).reshape(-1,4),m)
def strands(bag,root,dirs,length,curl,width,m,rng,seg=4,down=.4,bow=None,q1=None):
    """render script"""
    n=len(root[0]);t=np.linspace(0,1,seg+1)[None,:,None];w=width*(1-t[0,:,0]**1.6*.85);c=rng.normal(0,1,(n,3))*curl;side=unit(rng.normal(0,1,(n,3)));V=[]
    for r,d in zip(root,dirs):
        L=length[:,None,None];C_=r[:,None]+unit(d)[:,None]*L*t+c[:,None]*L*t**2+np.array([0,0,-down])*L*t**2;ta=unit(np.gradient(C_,axis=1));b=unit(np.cross(ta,side[:,None]));V.append(np.stack([C_-b*w[None,:,None],C_+b*w[None,:,None]],2))
    f=np.array([(2*s,2*s+1,2*s+3,2*s+2) for s in range(seg)]);q=np.zeros((n,seg+1,2,4));q[...,0]=t;q[...,1]=rng.random(n)[:,None,None];q[...,3]=0
    if q1 is not None:q[...,0]=np.clip(q[...,0]*.7+q1[:,None,None],0,1)
    bag.add(V[0],V[1],((np.arange(n)*(2*seg+2))[:,None,None]+f[None]).reshape(-1,4),m,None,q)
def frame_box(C_,ax,ay,az,size,bev=.25):
    """render script"""
    V=[];F=[]
    for z,s in((-1,1-bev),(-1+bev,1),(1-bev,1),(1,1-bev)):
        for x,y in((-1+bev,-1),(1-bev,-1),(1,-1+bev),(1,1-bev),(1-bev,1),(-1+bev,1),(-1,1-bev),(-1,-1+bev)):V.append(C_+ax*x*s*size[0]+ay*y*s*size[1]+az*z*size[2])
    F=[(k*8+i,k*8+(i+1)%8,k*8+8+(i+1)%8,k*8+8+i) for k in range(3) for i in range(8)]+[(b,b+1,b+2,b+3) for b in(0,24)]+[(b,b+3,b+4,b+7) for b in(0,24)]+[(b+4,b+5,b+6,b+7) for b in(0,24)];return np.array(V),np.array(F)
def zipper(bag,body,inn,ab,mt,ms,mtape):
    a,b=ab;E=[]
    for side in(0,1):
        e=[]
        for X,n in body:
            c0,c1=(X[:,0],X[:,7]) if side==0 else (X[:,-1],X[:,-8]);e.append((c0,unit(c0-c1),n[:,2] if side==0 else n[:,-3]))
        E.append(e)
    for side in(0,1):
        p0=E[side][0][0];d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p0,axis=0),axis=1))];s=np.arange(.004,d[-1]-.004,.0033)+side*.00165;C2=[];A=[];B=[];N_=[]
        for p,o,n in E[side]:
            I=lambda q:np.stack([np.interp(s,d,q[:,k]) for k in range(3)],-1);P_=I(p);t=unit(np.gradient(P_,axis=0));o_=I(o);o_=unit(o_-(o_*t).sum(-1,keepdims=True)*t);n_=unit(np.cross(t,o_));n_*=np.sign((n_*I(n)).sum(-1).mean());C2.append(P_+o_*.0010+n_*.0004);A.append(o_);B.append(t);N_.append(n_)
        boxes(bag,C2,A,B,N_,(.0024,.00088,.0012),mt)
        T=[]
        for c,o,n in zip(C2,A,N_):T.append(np.stack([c-o*.0095+n*.0004,c-o*.004+n*.0009,c+o*.0002-n*.0002],1))
        k=len(s);bag.add(T[0],T[1],quads(k,3,False),mtape,np.stack([np.tile([0,.005,.009],(k,1)),np.repeat(s[:,None],3,1)],-1))

    V2=[]
    for st in(0,1):
        j=2*a;c=(E[0][st][0][j]+E[1][st][0][j])/2;t=unit(E[0][st][0][j+8]-E[0][st][0][j-2]);n=unit(E[0][st][2][j]+E[1][st][2][j]);n=unit(n-(n@t)*t);x=np.cross(t,n);dn=np.array([0,0,-1.]);dn=unit(dn-min(0,dn@n)*n+n*.10);xx=unit(np.cross(dn,n));nn=np.cross(xx,dn);P=[]
        P.append(frame_box(c+n*.0030,x,t,n,(.0052,.0075,.0011)));P.append(frame_box(c-n*.0026,x,t,n,(.0052,.0075,.0009)));P.append(frame_box(c+n*.0052+t*.001,x,t,n,(.0011,.0048,.0016)));h=c+n*.0068+t*.002
        P.append(frame_box(h+dn*.004+nn*.0004,xx,dn,nn,(.0034,.0052,.0006)));P.append(frame_box(h+dn*.021+nn*.0006,xx,dn,nn,(.0043,.0130,.0008)));P.append(frame_box(h+dn*.021+nn*.0015,xx,dn,nn,(.0026,.0095,.0004)));V2.append(P)
    for p,q in zip(*V2):bag.add(p[0],q[0],p[1],ms)
def curler(bag,c2,ax2,m,mh,rng):
    """render script"""
    R=.0142;L=.063;V2=[]
    nr,na=22,16;F=[];sub=6
    for st in(0,1):
        a=unit(ax2[st]);x=unit(np.cross(a,[.3,1,.1]));y=np.cross(a,x);P=lambda r,th,z:c2[st]+a*z+(x*math.cos(th)+y*math.sin(th))*r;V=[];F=[]
        def bar(q,r0,r1,w,along):
            b=len(V)
            for th,z in q:
                for r,s in((r0,-w),(r1,-w),(r1,w),(r0,w)):V.append(P(r,th+(s/R if along else 0),z+(0 if along else s)))
            for k in range(len(q)-1):
                for g in range(4):F.append((b+4*k+g,b+4*k+(g+1)%4,b+4*k+4+(g+1)%4,b+4*k+4+g))
        for i in range(na):bar([(2*math.pi*i/na,z) for z in np.linspace(-L/2,L/2,8)],R-.0014,R+.0002,.00115,True)
        for k in range(10):z=-L/2+L*k/9;bar([(2*math.pi*i/48,z) for i in range(49)],R-.0012,R+(.0014 if k in(0,9) else .0004),.0017 if k in(0,9) else .0010,False)
        for i in range(na):
            for k in range(9):
                z=-L/2+L*(k+.5)/9;th=2*math.pi*i/na;b=len(V)
                for r,s in((R,.0006),(R+.0024,.00032)):V+= [P(r,th+s/R,z+s),P(r,th+s/R,z-s),P(r,th-s/R,z-s),P(r,th-s/R,z+s)]
                F+=[(b+g,b+(g+1)%4,b+4+(g+1)%4,b+4+g) for g in range(4)]+[(b+4,b+5,b+6,b+7)]
        V2.append(np.array(V))
    bag.add(V2[0],V2[1],F,m);n=22;th=rng.uniform(0,6.28,n);z=rng.uniform(.0,L/2,n);r=[];d=[]
    for st in(0,1):a=unit(ax2[st]);x=unit(np.cross(a,[.3,1,.1]));y=np.cross(a,x);rr=np.cos(th)[:,None]*x+np.sin(th)[:,None]*y;r.append(c2[st]+a*z[:,None]+rr*R);d.append(np.cross(a,rr)+rr*.25)
    strands(bag,r,d,rng.uniform(.025,.075,n),.45,.00010,mh,rng,8,.5)
def drops(bag,sheets,m,rng,n=420):
    """render script"""
    ring=6;pr=[(1.,-.12),(.98,.25),(.72,.62),(.0,.80)];V=[[],[]];F=[];b=0
    for _ in range(n):
        S_=sheets[int(rng.choice(len(sheets),p=[.62,.12,.10,.16]))];X,N_=S_[0][0],S_[0][1];h,w=X.shape[:2];j,i=rng.integers(3,h-3),rng.integers(3,w-3);z=X[j,i,2]
        if rng.random()>.15+.55*(z>.72)+.75*(z<.22) or N_[j,i,2]<-.35:continue
        r=rng.uniform(.0005,.0011) if rng.random()<.72 else rng.uniform(.0012,.0023);sl=rng.uniform(1,1.5)
        for st in(0,1):
            c,k=S_[st][0][j,i],S_[st][1][j,i];g=np.array([0,0,-1.])+1e-3;g=unit(g-(g@k)*k);x=np.cross(g,k)
            for q,(a,hh) in enumerate(pr):
                for t in range(ring):th=2*math.pi*t/ring;V[st].append(c+k*hh*r+(x*math.cos(th)+g*math.sin(th)*(sl if math.sin(th)>0 else 1.))*a*r)
        F+=[(b+q*ring+t,b+q*ring+(t+1)%ring,b+q*ring+ring+(t+1)%ring,b+q*ring+ring+t) for q in range(3) for t in range(ring)];b+=ring*4
    bag.add(np.array(V[0]),np.array(V[1]),F,m)
def coat(wet=1.,fluff=True):
    Z={k:v for k,v in np.load(os.environ.get('PUFFER_NPZ',HERE_+'/puffer_jacket.npz')).items()};Pz=lambda k:Z[k].astype(float)/20000.;rng=np.random.default_rng(1906);B=Bag();global _Z;_Z=Z;S=Bag()
    ny=nylon('紫尼龙_面',(.060,.012,.120),(.100,.038,.165),.47,False,crease_image(Z));li=nylon('紫尼龙_里',(.030,.012,.050),(.050,.026,.070),.58,True);M=[ny,li,knit()]
    p={n:sheet(B,Pz(n),Pz(n+'_in'),Z[n+'.seam'],n[:2]=='sl',0,o,sd,wo,wet) for n,o,sd,wo in(('body',ORG['body'],3,None),('slA',ORG['slA'],5,self_worn(Z['slA.seam'])),('slB',ORG['slB'],6,self_worn(Z['slB.seam'])),('hood',ORG['hood'],8,None))}
    for n in('body','slA','slB','hood'):
        X=Pz(n+'_in');cyc=n[:2]=='sl';nv,nu=X.shape[1:3];uv=np.stack(np.meshgrid(np.arange(nu)*G+12,np.arange(nv)*G),-1);s=np.exp(-np.minimum(*seamfields(Z[n+'.seam'],cyc)[:2])/.006);q=np.stack([s,0*s+.5,0*s,.3*wet*sm(.3,.03,X[0][...,2])],-1);O_=Pz(n);X=[k-normal(k,cyc,o_-k)*.0026 for k,o_ in zip(X,O_)];F_=quads(nv,nu,cyc);c_=16*nu if cyc else 0
        if c_:B.add(X[0],X[1],F_[:c_],0,uv,q)
        B.add(X[0],X[1],F_[c_:],1,uv,q)

    K=[up2(up2(k)) for k in Pz('pocket')];n=[normal(k,False,np.array([-1.,0,0])+0*k) for k in K];h,w=K[0].shape[:2];uv=np.stack(np.meshgrid(np.arange(w)*G/4+ORG['pocket'][0],np.arange(h)*G/4+ORG['pocket'][1]),-1);U,W=uv[...,0]-ORG['pocket'][0],uv[...,1]-ORG['pocket'][1];de=np.minimum(np.minimum(U,U.max()-U),W.max()-W);s=np.maximum(np.exp(-np.abs(de-.004)/.002),np.exp(-np.abs(W-.017)/.002));d=-.0008*np.exp(-((W-.017)/.0014)**2)-.0007*np.exp(-((de-.004)/.0013)**2)+.0004*nz(U*120,W*60)*np.exp(-((W-.017)/.008)**2)+.0019*(1-sm(.0165,.0185,W))*(1-.35*np.exp(-W/.003))+.0004*np.abs(np.sin(U*520+3*nz(U*60,2.)))*np.exp(-((W-.010)/.006)**2)-.0007*np.exp(-((W-.0125)/.0011)**2)
    q=np.stack([s,0*s+.3,.45*np.exp(-W/.012),0*s+.15],-1);X=[k+m_*(d+.0011)[...,None] for k,m_ in zip(K,n)];B.add(X[0],X[1],quads(h,w,False),0,uv,q);Y=[k-m_*.0006 for k,m_ in zip(K,n)];B.add(Y[0],Y[1],quads(h,w,False),1,uv,q);B.add(np.stack([X[0][0],Y[0][0]]),np.stack([X[1][0],Y[1][0]]),quads(2,w,False),0,np.stack([uv[0],uv[0]]),np.stack([q[0],q[0]]))
    pk=[(x,m_) for x,m_ in zip(X,n)]
    for nm in('slA','slB'):
        R=[up2(up2(k,True),True) for k in Pz(nm+'_rib')];nn=[normal(k,True,k-k.mean((0,1))) for k in R];h,w=R[0].shape[:2];U,W=np.meshgrid(np.arange(w)/w,np.arange(h)/(h-1));rb=np.abs(np.sin(math.pi*37*U))**.7*.0013*(1-.4*W**6);uv=np.stack([U*.2+18,W*.055],-1);X=[k+m_*(rb+.0009)[...,None] for k,m_ in zip(R,nn)];Y=[k-m_*(.0012-rb*.6)[...,None] for k,m_ in zip(R,nn)];B.add(X[0],X[1],quads(h,w,True),2,uv);B.add(Y[0],Y[1],quads(h,w,True),2,uv);B.add(np.stack([X[0][-1],Y[0][-1]]),np.stack([X[1][-1],Y[1][-1]]),quads(2,w,True),2,np.stack([uv[-1],uv[-1]]))
    jk=B.build('羽绒服',M)

    th=mat('缝线',(.105,.045,.16),.55);nk=NT('旧镍');ob=nk.n('TexCoord').outputs['Object'];a_=nk.noise(ob,160,6);nk.set(Base_Color=nk.mix(nk.ramp(a_,.4,.65),(.60,.56,.50),(.20,.16,.12)),Metallic=1.,Roughness=nk.ramp(a_,.3,.7,.22,.55));tp=mat('拉链布',(.028,.010,.050),.85);pk_=NT('卷发筒');ob=pk_.n('TexCoord').outputs['Object'];o_=pk_.noise(ob,120,6);pk_.set(Base_Color=pk_.mix(pk_.ramp(o_,.42,.68),(.62,.20,.29),(.30,.15,.16)),Roughness=pk_.ramp(o_,.3,.7,.42,.7),Subsurface_Weight=.35,Subsurface_Radius=(.006,.002,.002),Coat_Weight=0.)
    ha=fur_m('帽子毛',(.075,.055,.044),(.55,.47,.40));gh=mat('灰头发',(.42,.40,.38),.4);dn=mat('绒毛',(.80,.78,.74),.8);wa=mat('水珠',(1,1,1),.02,trans=1.,ior=1.333);SM=[th,nk.m,tp,pk_.m,ha,gh,dn,wa]
    for n in('body','slA','slB','hood'):sd=Z[n+'.seam'];cyc=n[:2]=='sl';stitches(S,p[n][0],cyc,seamfields(sd,cyc)[2][(0 if n!='hood' else 1):],sd,0,rng)
    h=np.zeros((pk[0][0].shape[0]//2+1,pk[0][0].shape[1]//2+1),int);h[2]=1;h[3]=1;h[:,2]=h[:,-3]=1;h[-3]=1;stitches(S,pk,False,[4,6],h*0,0,rng)
    zipper(S,p['body'][0],None,Z['zip'],1,1,2)

    b=[np.array(k) for k in Pz('body')];i0,i1,j0,j1=Z['pk'];c2=[];ax=[]
    for st in(0,1):
        P=Pz('pocket')[st];m_=P.shape[1]//2;bb=b[st][j0:j1+1,i0:i1+1];top=P[1,m_]*.34+bb[1,m_]*.66;low=P[11,m_]*.22+bb[11,m_]*.78;a=unit(top-low+.10*unit(P[2,m_+3]-P[2,m_-3])*np.linalg.norm(top-low)*3);c2.append(top+a*.004);ax.append(a)
    curler(S,c2,ax,3,5,rng)

    X=[o[0] for o in p['hood'][0]];N_=[o[1] for o in p['hood'][0]];w=X[0].shape[1];nc=430;n=13000;ci=rng.integers(2,w-2,nc);cj=rng.integers(0,7,nc);ln=rng.uniform(.014,.036,nc)*rng.choice([.55,.8,1.,1.,1.35],nc);cd=rng.normal(0,1,(nc,3));lay=np.sin(ci*.045+1.)*.9;k=rng.integers(0,nc,n);i=np.clip(ci[k]+rng.normal(0,1.7,n).round().astype(int),1,w-2);j=np.clip(cj[k]+rng.integers(-1,2,n),0,8);tight=rng.uniform(.25,.95,nc)[k][:,None];L_=ln[k]*rng.uniform(.62,1.08,n);ro=[];di=[]
    for x,m in zip(X,N_):
        r0=x[cj,ci];al=unit(x[0,ci+2]-x[0,ci-2]);d0=unit(unit(x[0,ci]-x[8,ci])*.85+m[cj,ci]*(.10+.10*cj)[:,None]+al*lay[:,None]*.8+cd*.38);tip=r0+d0*ln[:,None];r_=x[j,i]+m[j,i]*.0006;ro.append(r_);di.append(unit(d0[k]*(1-tight*.75)+unit(tip[k]-r_)*tight*.75+0)+0)
    jit=rng.normal(0,.10,(n,3))+(rng.random(n)<.08)[:,None]*rng.normal(0,.45,(n,3));strands(S,ro,[q+jit for q in di],L_,.10,.00012,4,rng,4,.75,None,rng.uniform(-.35,.35,nc)[k]+rng.uniform(-.1,.1,n))
    if fluff:
        for _ in range(46):
            nm=['body','body','slA','hood','slB'][rng.integers(5)];o=p[nm][0];dh,dv,_u=p[nm][1];h,w=dh.shape;ij=rng.integers([4,4],[h-4,w-4],(400,2));e=np.minimum(dh,dv)[ij[:,0],ij[:,1]];jj,ii=ij[np.argmin(e) if rng.random()<.8 else 0];n=int(rng.integers(9,22));lean=rng.normal(0,.5,3);dv_=rng.normal(0,.62,(n,3));strands(S,[np.repeat(q[0][jj,ii][None],n,0) for q in o],[q[1][jj,ii]*1.+lean+dv_ for q in o],rng.uniform(.004,.012,n),.5,.00009,6,rng,4,.25)
        for _ in range(16):
            o=p[['body','slA'][rng.integers(2)]][0];h,w=o[0][0].shape[:2];j,i=rng.integers(20,h-20),rng.integers(20,w-20);strands(S,[q[0][j,i][None] for q in o],[(q[1][j,i]+rng.normal(0,.2,3))[None] for q in o],np.array([rng.uniform(.006,.013)]),1.1,.00018,0,rng,8,.8)
    if wet>0:drops(S,[p[k][0] for k in('body','slA','slB','hood')],7,rng,int(1500*wet))
    dt=S.build('羽绒服细活',SM);return [jk,dt]
def self_worn(seam):nv,nu=seam.shape;return (sm(.62,1.,np.arange(nv)/(nv-1))[:,None]*np.ones((1,nu)))*.85

def sweep(P,r,n=20,flat=()):
    P=np.array(P,float);t=unit(np.gradient(P,axis=0));a=np.array([0,1,0.]) if abs(t[0][1])<.9 else np.array([1,0,0.]);V=[]
    for p,d in zip(P,t):
        u=unit(a-(a@d)*d);w=np.cross(d,u);a=u
        for k in range(n):g=2*math.pi*k/n;V.append(p+r*(math.cos(g)*u+math.sin(g)*w))
    m=len(P);F=[(i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k) for i in range(m-1) for k in range(n)];F+=[tuple(range(n))[::-1],tuple(range((m-1)*n,m*n))];return V,F
def chair_():
    O=[];pt=steel('椅漆',(.155,.150,.128));Y=.205;R=.0112;zt=.8685;rub=mat('椅脚胶',(.022,.021,.020),.8,bump=.5,scale=300);zi=steel('镀锌',(.36,.36,.35),.50,.38)
    def obj(n,V,F,m,bev=0.):o=mesh(n,V,F,m,smooth=True,bevel=bev);O.append(o);return o
    arc=[(-.05,Y-.045+.045*math.sin(t),zt-.045+.045*math.cos(t)) for t in np.linspace(0,math.pi/2,12)];dn=[(-.05+.03*k/12,Y,.8235-(.8235-.45)*k/12) for k in range(1,13)];lo=[(-.02+.32*k/12,Y,.45-.438*k/12) for k in range(1,13)];h=arc+dn+lo;P=[(p[0],-p[1],p[2]) for p in h[::-1]]+h;V,F=sweep(P,R,22);obj('椅背管',V,F,pt)
    for s in(-1,1):
        V,F=sweep([(.38-.50*k/16,.182*s,.445-.433*k/16) for k in range(17)],R*.95,22);obj('椅前腿',V,F,pt)
        for x,y in((.302,Y*s),(-.122,.182*s)):o=lathe('脚套',[(.0001,0),(.0125,0),(.0142,.004),(.0140,.028),(.0128,.031),(.0113,.031)],rub,(x,y,.0),24);O.append(o)
        for x,z in((.098,.288),):V,F=sweep([(x,s*(Y-.032),z),(x,s*(Y-.01),z),(x,s*(Y+.0135),z)],.0042,14);obj('铆钉',V,F,zi);V,F=sweep([(x,s*(Y+.0112),z),(x,s*(Y+.0150),z)],.0085,18);obj('铆钉头',V,F,zi,.0012)
    for x,z,y in((.225,.115,Y),(-.055,.070,.182)):V,F=sweep([(x,-y,z),(x,0,z-.001),(x,y,z)],.0072,16);obj('横撑',V,F,pt)
    n,m=60,26;V=[];F=[]
    for side in(0,1):
        for j in range(m+1):
            for i in range(n+1):a,b=i/n*2-1,j/m*2-1;roll=.0045*max(0,(abs(b)-.90)/.10)**2;V.append((-.047+.010*(1-a*a)-roll+side*.0014,a*.194,.775+b*.078))
    w=n+1;b0=w*(m+1);F=[(j*w+i,j*w+i+1,(j+1)*w+i+1,(j+1)*w+i) for j in range(m) for i in range(n)];F+=[tuple(q+b0 for q in f[::-1]) for f in F];rim=[i for i in range(w)]+[j*w+n for j in range(1,m+1)]+[m*w+i for i in range(n-1,-1,-1)]+[j*w for j in range(m-1,0,-1)];F+=[(rim[k],rim[k-1],rim[k-1]+b0,rim[k]+b0) for k in range(len(rim))];obj('椅背板',V,F,pt)

    n=150;sx,sy=.190,.193;g=np.linspace(-1,1,n+1);A,B_=np.meshgrid(g,g,indexing='ij');ex=np.abs(A)**5+np.abs(B_)**5;k_=np.maximum(1,ex**.2);x,y=A/np.maximum(1,(np.abs(A)**7+np.abs(B_)**7)**(1/7))*sx+.20,B_/np.maximum(1,(np.abs(A)**7+np.abs(B_)**7)**(1/7))*sy;ed=np.maximum(np.abs(A),np.abs(B_));z=.4465+.0275*np.maximum(0,1-ed**9)**.42-.007*np.exp(-((x-.20)/.11)**2-((y)/.12)**2)+.0012*nz(x*26,y*26)+.0010*np.exp(-((ed-.86)/.02)**2)
    cx,cy,an=.285,-.085,.55;px=(x-cx)*math.cos(an)+(y-cy)*math.sin(an);py=-(x-cx)*math.sin(an)+(y-cy)*math.cos(an);L_=.062;wd=.0125*np.clip(1-(px/L_)**2,0,1)**.8*(1+.45*nz(px*70,1.))+.0;c0=.006*nz(px*30,5.);e=np.abs(py-c0)-wd;inx=(np.abs(px)<L_)&(e<0);lip=np.exp(-np.maximum(e,0)/.007)*(np.abs(px)<L_*1.05)*np.clip(1-(px/L_)**2,0,1)**.5
    zz=z+lip*(.0042+.0035*nz(px*60,py*9,2));y2=y+np.sign(py-c0)*math.cos(an)*lip*.002;V=np.stack([x,y2,zz],-1);I=np.arange((n+1)**2).reshape(n+1,n+1);F=quads(n+1,n+1,False);keep=inx.ravel()[F].sum(1)<3;V2=V.copy();V2[...,2]-=.0011;b=(n+1)**2;allF=np.concatenate([F[keep],F[keep][:,::-1]+b])
    vy=NT('人造革');ob=vy.n('TexCoord').outputs['Object'];cr=vy.n('TexVoronoi',{'Vector':ob,'Scale':640.},feature='DISTANCE_TO_EDGE').outputs[0];ck=vy.ramp(vy.n('TexVoronoi',{'Vector':ob,'Scale':85.},feature='DISTANCE_TO_EDGE').outputs[0],.0,.035);bg=vy.noise(ob,14,5);cw=vy.math('MULTIPLY',vy.math('SUBTRACT',1.,ck),vy.ramp(bg,.48,.62));vy.set(Base_Color=vy.mix(vy.math('MULTIPLY',cw,.8),vy.mix(bg,(.050,.014,.012),(.088,.026,.020)),(.20,.15,.11)),Roughness=vy.ramp(bg,.3,.7,.30,.52),Normal=vy.bump(vy.math('SUBTRACT',1.,cw),.0009,.8,vy.bump(cr,.00025,.6)))
    pad=mesh('坐垫',np.concatenate([V.reshape(-1,3),V2.reshape(-1,3)]),allF.tolist(),vy.m,smooth=True);O.append(pad)
    fo=NT('旧海绵');ob=fo.n('TexCoord').outputs['Object'];v=fo.n('TexVoronoi',{'Vector':ob,'Scale':900.}).outputs[0];f2=fo.noise(ob,60,6);fo.set(Base_Color=fo.mix(f2,(.52,.33,.10),(.70,.52,.22)),Roughness=.95,Normal=fo.bump(v,.0012,.9,fo.bump(f2,.004,.8)),Subsurface_Weight=.25,Subsurface_Radius=(.004,.002,.001))
    a,b=np.meshgrid(np.linspace(-1,1,120),np.linspace(-1,1,44));fx,fy=a*.069,b*.022;wx,wy=cx+fx*math.cos(an)-fy*math.sin(an),cy+fx*math.sin(an)+fy*math.cos(an);fz=.4738-.0030-.0045*np.abs(nz(fx*140,fy*140))-.0022*np.abs(nz(fx*400,fy*400,3))-.007*np.exp(-(fy/.004)**2)*np.clip(nz(fx*60,3)+.4,0,1);fz-=.004*(b**4+a**8);O.append(mesh('海绵',np.stack([wx,wy,fz],-1).reshape(-1,3),quads(44,120,False).tolist(),fo.m,smooth=True))
    pan=box('座底铁盘',(.20,0,.4400),(.350,.356,.013),pt,.005);O.append(pan);return O

def phone_(place_,rot_):
    O=[];e=D.objects.new('手机根',None);bpy.context.scene.collection.objects.link(e)
    def slab(n,w,h,r,z0,z1,m,bev=.0):
        P=[(sx*(w/2-r)+r*math.cos(a),sy*(h/2-r)+r*math.sin(a)) for sx,sy,a0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)) for a in[math.radians(a0+9*k) for k in range(11)]];k=len(P);V=[(x,y,z0) for x,y in P]+[(x,y,z1) for x,y in P];o=mesh(n,V,[tuple(range(k))[::-1],tuple(range(k,2*k))]+[(i,(i+1)%k,k+(i+1)%k,k+i) for i in range(k)],m,smooth=False,bevel=bev);o.parent=e;O.append(o);return o
    cs=mat('手机壳',(.013,.013,.015),.55,bump=.25,scale=900);gl=mat('手机玻璃',(.004,.004,.005),.10,coat=.5);slab('壳',.0765,.152,.0125,-.0060,.0040,cs,.0022);slab('玻璃',.0715,.1467,.0100,.0030,.0042,gl,.0004);slab('镜头台',.030,.033,.008,-.0078,-.0055,cs,.001).location=(-.018,.052,0)
    for x,y in((-.024,.060),(-.012,.045)):o=lathe('镜头',[(.0001,-.0084),(.0052,-.0084),(.0062,-.0080),(.0062,-.006)],gl,(x,y,0),28);o.parent=e;O.append(o)
    t=NT('手机屏');ob=t.n('TexCoord').outputs['Object'];s=t.n('SeparateXYZ',{'Vector':ob}).outputs;c=t.mix(t.ramp(s[1],-.075,.075),(.003,.018,.007),(.006,.040,.014))
    def disc(cx,cy,r):d=t.n('VectorMath',{0:ob,1:(cx,cy,.0043)},operation='DISTANCE').outputs['Value'];return t.ramp(d,r,r-.0008)
    def bar(cx,cy,w,h):return t.math('MULTIPLY',t.ramp(t.math('ABSOLUTE',t.math('SUBTRACT',s[0],cx)),w,w-.0006),t.ramp(t.math('ABSOLUTE',t.math('SUBTRACT',s[1],cy)),h,h-.0005))

    for cx,cy,w,h,k in((0,.0575,.0328,.0062,(.010,.075,.028)),(0,.0585,.0085,.0011,(.35,.80,.45)),(.0095,.043,.0195,.0048,(.020,.62,.085)),(-.0115,.0305,.0170,.0040,(.045,.11,.060)),(.0060,.0145,.0230,.0085,(.020,.62,.085)),(-.0145,-.0020,.0140,.0040,(.045,.11,.060)),(.0135,-.0150,.0155,.0048,(.020,.62,.085)),(.0045,-.0310,.0245,.0075,(.020,.62,.085)),(-.003,-.0590,.0260,.0044,(.030,.085,.042))):c=t.mix(bar(cx,cy,w,h),c,k)
    for cx,cy,w in((.0095,.0443,.0160),(.0050,.0415,.0110),(-.0115,.0305,.0135),(.0060,.0190,.0195),(.0050,.0145,.0185),(-.0010,.0100,.0125),(-.0145,-.0020,.0105),(.0135,-.0150,.0120),(.0045,-.0285,.0210),(-.0020,-.0335,.0145)):c=t.mix(t.math('MULTIPLY',t.math('MULTIPLY',bar(cx,cy,w,.0007),t.ramp(t.noise(t.scale(ob,(520,40,1)),1.,1),.40,.46)),.8),c,(.60,.92,.66))
    sg=t.ramp(t.noise(t.scale(ob,(1,.35,1)),120,4),.35,.7,1.,.72);t.set(Base_Color=(.004,.005,.005),Roughness=.14,Emission_Color=t.mix(sg,(0,0,0),c));sc=slab('屏',.0655,.1405,.0070,.0036,.0043,t.m);drive(t.b.inputs['Emission Strength'],'default_value','phone_glow',None,'v*1.1')
    l=light('手机光','AREA',(0,0,.012),1,(.24,1,.34),.10);l.rotation_euler=(math.pi,0,0);l.parent=e;drive(l.data,'energy','phone_glow',None,'v*1.1');O.append(l)
    e.location=place_;e.rotation_euler=rot_;drive(e,'location','phone_drop',None,f'{place_[0]}+v*.022',0);drive(e,'location','phone_drop',None,f'{place_[1]}+v*.022',1);return e,O
PHONE=((.018,-.163,.555),(math.radians(83),math.radians(9),math.radians(-64)))
def make(loc=(0,0,0),rot=0,phone=True,chair=True,wet=1.,fluff=True,**kw):
    r=D.objects.new('羽绒服和椅子',None);bpy.context.scene.collection.objects.link(r);r['phone_glow']=1.;r['sway']=0.;r['phone_drop']=0.;_ROOT[0]=r
    for k in('phone_glow','sway','phone_drop'):r.id_properties_ui(k).update(min=0.,max=1. if k!='phone_glow' else 3.)
    O=coat(wet,fluff)
    if chair:O+=chair_()
    if phone:e,_=phone_(*kw.get('phone_at',PHONE));O.append(e)
    for o in O:o.parent=r
    r.location=loc;r.rotation_euler=(0,0,rot);return r
