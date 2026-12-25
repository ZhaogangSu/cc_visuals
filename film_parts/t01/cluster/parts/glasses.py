"""render script"""
import os,math,sys
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); TEX=os.path.join(HERE,'tex'); PI2=2*math.pi; NW,NG=1.333,1.5
def make_tex():
    from PIL import Image,ImageDraw,ImageFilter
    rn=np.random.default_rng(76); st=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
    def fog(W,H,n,m,o=5):
        yy,xx=np.mgrid[0:H,0:W].astype(np.float32); out=np.zeros((H,W),np.float32); a=.5
        for i in range(o):
            N,M=n*2**i,m*2**i; g=rn.random((M+2,N+1)).astype(np.float32); g[:,-1]=g[:,0]; u,v=xx/W*N,yy/H*M; iu,iv=u.astype(int),v.astype(int); fu,fv=u-iu,v-iv; fu=fu*fu*(3-2*fu); fv=fv*fv*(3-2*fv); out+=a*((g[iv,iu]*(1-fu)+g[iv,iu+1]*fu)*(1-fv)+(g[iv+1,iu]*(1-fu)+g[iv+1,iu+1]*fu)*fv); a*=.5
        return out/(1-.5**o)
    def save(n,ch,q=86): Image.fromarray((np.clip(np.stack(ch,-1) if isinstance(ch,(list,tuple)) else ch,0,1)*255+.5).astype(np.uint8)).save(os.path.join(TEX,n),**({'quality':q,'subsampling':0} if n.endswith('jpg') else {'optimize':True}))

    W,H=2048,714; M=np.zeros((H,W),np.float32); P=M.copy(); mm=264/W
    def fp(u,v,ang,sz=1,am=1,cut=9.,drag=0.):
        """render script"""
        cx,cy=u*W,v*H; q_=int((13+drag)/mm); Y,X=np.mgrid[int(cy)-q_:int(cy)+q_,int(cx)-q_:int(cx)+q_]; ok=(Y>=0)&(Y<H); x=(X-cx)*mm; y=(Y-cy)*mm; c,s=math.cos(ang),math.sin(ang); a=(x*c+y*s)/sz; b=(-x*s+y*c)/sz; k1,k2,k3=rn.uniform(0,6,3)
        n1=.8*np.sin(a*.7+b*.3+k1)+.6*np.sin(b*.55-a*.4+k2); patch=np.clip(.5+.5*np.sin(a*.62+n1+k3)*np.sin(b*.5+k1)+.25*np.sin(a*1.7-b*1.3+k2),0,1); bs=np.where(b<0,b/(1+drag/8),b); m=st(1.15,.30,np.sqrt((a/6)**2+(bs/8)**2)+.13*n1)*patch*st(cut+2.2,cut-2.2,b+.35*a+.8*n1)*am*np.where(b<-6,np.exp((b+6)/4.),1.)
        ph=np.sqrt((a*1.15+.5*np.sin(b*.35+k3))**2+(np.where(b>-2,b*.72+1.4,(b+2)*.35))**2+.6)+.75*n1+.10*a; Y=np.clip(Y,0,H-1); X=X%W; o=M[Y,X]; h=ok&(m>o); q=np.clip(o+m*.55,0,1); M[Y[ok],X[ok]]=np.where(m>o,np.maximum(m,q*.9),q)[ok]; P[Y[h],X[h]]=np.clip(ph[h]/16,0,1)
    for u,v,a,z,ct,dr in((.60,.62,1.45,1,3,0),(.604,.60,1.2,1,9,5),(.612,.50,1.5,1.04,9,0),(.606,.375,1.6,.98,1,4),(.592,.26,1.7,.86,9,0),(.15,.56,-1.2,1.12,2,6),(.33,.80,.5,.95,0,0),(.34,.77,.2,.95,9,2),(.88,.70,-.6,1,1,7)): fp(u,v,a,z,rn.uniform(.6,1),ct,dr)
    for _ in range(14): fp(rn.uniform(0,1),rn.uniform(.25,.9),rn.uniform(-1.5,1.5),1,rn.uniform(.12,.4),rn.uniform(-3,7),rn.uniform(0,8)*(rn.random()<.5))
    b=np.zeros((H,W),np.float32)
    for _ in range(240):
        cx,cy,r=rn.uniform(12,W-12),rn.uniform(10,H-10),rn.uniform(2.5,12); x0,y0=int(max(0,cx-r*1.5)),int(max(0,cy-r*1.5)); Y,X=np.mgrid[y0:min(H,int(cy+r*1.5)+2),x0:min(W,int(cx+r*1.5)+2)]; e=rn.uniform(.8,1.3); q=np.hypot(X-cx,(Y-cy)*e)/r; s=(slice(y0,y0+Y.shape[0]),slice(x0,x0+X.shape[1])); b[s]=np.maximum(b[s],np.exp(-((q-.92)/.11)**2)*rn.uniform(.15,.6)+.05*(q<.9))
    im=Image.new('L',(W*2,H*2),0); d=ImageDraw.Draw(im)
    for _ in range(900): x,y=rn.uniform(0,W*2),H*2*rn.beta(.8,2.2); a=rn.normal(0,.5); l=rn.uniform(8,150); c=rn.normal(0,.001); t=np.linspace(-l/2,l/2,8); d.line(list(zip((x+t*math.cos(a)).tolist(),(y+t*math.sin(a)+c*t*t).tolist())),fill=int(rn.uniform(20,120)),width=1)
    b=np.maximum(b,np.asarray(im.resize((W,H),Image.BOX),np.float32)/255); b=np.clip(b+.10*st(.45,.8,fog(W,H,9,4)),0,1); save('glasses_fp.png',[(M[::-1]*31).round()/31,P[::-1],(b[::-1]*31).round()/31])

    W,H=2048,512; vv=np.linspace(0,1,H)[:,None]; uu=np.linspace(0,1,W)[None]; f1,f2,f3=fog(W,H,6,2),fog(W,H,60,16),fog(W,H,200,10,3); C=np.zeros((H,W))
    for lv,am,wd in((.70,.85,.0045),(.56,.42,.003),(.40,.65,.004)):
        l=lv+.006*np.sin(uu*PI2+lv*9)+.0035*(f2-.5)[H//2]; C=np.maximum(C,am*np.exp(-np.abs(vv-l)/wd)*(.45+.9*f2)); C=np.maximum(C,am*.20*st(l+.002,l-.004,vv)*(.5+f1)*(.6+.8*f3))
    for _ in range(9):
        u=(.27+rn.normal(0,.05))%1; w=rn.uniform(.0015,.004); C=np.maximum(C,rn.uniform(.15,.4)*np.exp(-((uu-u-.002*np.sin(vv*30+u*50))/w)**2)*(vv<rn.uniform(.75,.97))*(vv>.3))
    for _ in range(26): cx,cy,r=rn.random(),rn.uniform(.55,.95),rn.uniform(.0012,.005); q=np.hypot((uu-cx)*4*r**0,(vv-cy))/(r*3); C=np.maximum(C,rn.uniform(.2,.6)*(np.exp(-((q-.9)/.15)**2)+.3*(q<.9)))
    im=Image.new('L',(W,H),0); d=ImageDraw.Draw(im)
    for _ in range(90): x,y=rn.uniform(0,W),rn.uniform(0,H*.6); l=rn.uniform(10,120); d.line([(x,y),(x+l,y+rn.normal(0,6))],fill=int(rn.uniform(30,160)),width=1)
    save('glasses_cup.jpg',[np.clip(C,0,1)[::-1],(np.asarray(im,np.float32)/255)[::-1],f2[::-1]],84)

    N=1024; Y,X=(np.mgrid[0:N,0:N]/N-.5)*160; f=fog(N,N,12,12); D=np.zeros((N,N))
    for cx,cy,r,a0,ln,am in((2.,-1.5,23.5,.6,4.4,.8),(-3.5,2.,23.5,3.,2.1,.45)): R=np.hypot(X-cx,Y-cy)+.7*(f-.5); a=(np.arctan2(Y-cy,X-cx)-a0)%PI2; D=np.maximum(D,am*(np.exp(-np.abs(R-r)/.30)+.22*np.exp(-((R-r+1.6)/1.2)**2))*st(0,.35,a)*st(ln,ln-.5,a)*(.35+1.1*f))
    for _ in range(34): a,r,s=rn.uniform(0,PI2),rn.uniform(18,70),abs(rn.normal(0,.7))+.2; q=np.hypot(X-r*math.cos(a),Y-r*math.sin(a))/s; D=np.maximum(D,rn.uniform(.25,.8)*(np.exp(-((q-.92)/.1)**2)+.35*(q<.92)))
    im=Image.new('L',(N,N),0); d=ImageDraw.Draw(im)
    for _ in range(140): x,y,a,l=rn.uniform(0,N),rn.uniform(0,N),rn.uniform(0,3.1),rn.uniform(10,160); d.line([(x,y),(x+l*math.cos(a),y+l*math.sin(a))],fill=int(rn.uniform(20,150)),width=1)
    save('glasses_saucer.jpg',[np.clip(D,0,1)[::-1],(np.asarray(im,np.float32)/255)[::-1],f[::-1]],84)

    N=1024; Y,X=(np.mgrid[0:N,0:N]/N-.5)*50; f,f2=fog(N,N,10,10),fog(N,N,40,40); R=np.hypot(X*1.02,Y*.985)+.5*(f-.5); A=np.arctan2(Y,X); seg=9; bd=np.sort((np.arange(seg)+rn.uniform(-.16,.16,seg))/seg*PI2-math.pi); da=np.min(np.abs((A[...,None]-bd+math.pi)%PI2-math.pi),-1); wall=da*R
    core=st(1.3,2.3,R+.6*(f2-.5)); pulp=st(.28,.62,wall+.3*(f2-.5))*st(19.6,18.9,R+.9*(f-.5)+1.6*np.exp(-(wall/1.3)**2))*core
    K=256; yy,xx=(np.mgrid[0:K,0:K]/K-.5)*50; m=520; pa,pq=rn.uniform(0,PI2,m),20*np.sqrt(rn.uniform(.012,1,m)); d1=np.full((K,K),9e9); d2=d1.copy()
    for a_,q_ in zip(pa,pq): dx,dy=xx-q_*math.cos(a_),yy-q_*math.sin(a_); u=dx*math.cos(a_)+dy*math.sin(a_); v=-dx*math.sin(a_)+dy*math.cos(a_); d=np.hypot(u/4.2,v*(1+.10*np.clip(u,-4,4))); d2=np.where(d<d1,d1,np.minimum(d2,d)); d1=np.minimum(d1,d)
    cell=np.asarray(Image.fromarray(np.clip((d2-d1)/.55,0,1).astype(np.float32)).resize((N,N),Image.BICUBIC))
    y=np.stack([.95+.01*cell,.86-.02*cell,.52-.27*cell],-1); pith=np.stack([.93+0*f,.90-.03*f,.76-.08*f],-1); rind=np.stack([.93-.1*f2,.70-.10*f2,.04+0*f2],-1); k=pulp[...,None]; col=pith*(1-k)+y*k; e=st(21.6,22.2,R)[...,None]; col=col*(1-e)+rind*e
    bn=st(.62,.8,f)[...,None]*.25; col=col*(1-bn)+np.array([.55,.36,.12])*bn; save('glasses_lemon.jpg',col[::-1],88); save('glasses_lemon_h.jpg',np.clip(pulp*(.25+.6*cell)+(1-pulp)*.62,0,1)[::-1],85)
    print({f:os.path.getsize(os.path.join(TEX,f))//1024 for f in sorted(os.listdir(TEX)) if f.startswith('glasses')})
try: import bpy; from mathutils import Vector as V,Matrix
except ImportError: bpy=None
def _link(o,par): bpy.context.scene.collection.objects.link(o); o.parent=par; return o
def _mesh(name,vs,fs,mats,par=None,uv=None,mi=None,attr=None,smooth=True):
    vs=np.asarray(vs,np.float32); fs=np.asarray(fs,np.int32); tri=fs[:,2]==fs[:,3]; cnt=np.where(tri,3,4).astype(np.int32); keep=np.ones(fs.shape,bool); keep[tri,3]=False
    me=bpy.data.meshes.new(name); me.vertices.add(len(vs)); me.vertices.foreach_set('co',vs.ravel()); me.loops.add(int(cnt.sum())); me.loops.foreach_set('vertex_index',fs[keep]); me.polygons.add(len(fs)); me.polygons.foreach_set('loop_start',np.concatenate([[0],np.cumsum(cnt)[:-1]]).astype(np.int32)); me.polygons.foreach_set('loop_total',cnt)
    if uv is not None: me.uv_layers.new(name='UVMap').data.foreach_set('uv',np.asarray(uv,np.float32)[keep].ravel())
    for m in (mats if isinstance(mats,(list,tuple)) else [mats]): me.materials.append(m)
    if mi is not None: me.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
    me.update(calc_edges=True); me.polygons.foreach_set('use_smooth',np.full(len(fs),smooth))
    for k,a in (attr or {}).items(): me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',np.asarray(a,np.float32))
    return _link(bpy.data.objects.new(name,me),par)
def _grid(nv,nu,flip=False,wrap=True):
    j,i=np.mgrid[0:nv-1,0:nu if wrap else nu-1]; j,i=j.ravel(),i.ravel(); c=np.stack([np.stack([j,i],1),np.stack([j,i+1],1),np.stack([j+1,i+1],1),np.stack([j+1,i],1)],1)
    if flip: c=c[:,::-1]
    return c[...,0]*nu+c[...,1]%nu,c
def _spline(P,k=8):
    """render script"""
    P=np.asarray(P,float); out=[P[0]]
    for i in range(len(P)-1):
        a,b=P[i],P[i+1]
        if np.allclose(a,b): continue
        p=P[i-1] if i and not np.allclose(P[i-1],a) else 2*a-b; n=P[i+2] if i+2<len(P) and not np.allclose(P[i+2],b) else 2*b-a; t0=0; t1=np.linalg.norm(a-p)**.5+1e-9; t2=t1+np.linalg.norm(b-a)**.5; t3=t2+np.linalg.norm(n-b)**.5+1e-9
        for t in np.linspace(t1,t2,k+1)[1:]:
            A1=(t1-t)/(t1-t0)*p+(t-t0)/(t1-t0)*a; A2=(t2-t)/(t2-t1)*a+(t-t1)/(t2-t1)*b; A3=(t3-t)/(t3-t2)*b+(t-t2)/(t3-t2)*n; B1=(t2-t)/(t2-t0)*A1+(t-t0)/(t2-t0)*A2; B2=(t3-t)/(t3-t1)*A2+(t-t1)/(t3-t1)*A3; out.append((t2-t)/(t2-t1)*B1+(t-t1)/(t2-t1)*B2)
    return np.array(out)
class _NT:
    def __init__(s,name,bsdf=None):
        s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.p=next(n for n in s.t.nodes if n.type=='BSDF_PRINCIPLED'); s.out=next(n for n in s.t.nodes if n.type=='OUTPUT_MATERIAL')
    def n(s,ty,**k):
        q=s.t.nodes.new('ShaderNode'+ty)
        for a,b in k.items(): setattr(q,a,b)
        return q
    def put(s,sock,v):
        if hasattr(v,'links'): s.t.links.new(v,sock)
        else: sock.default_value=(*v,1) if isinstance(v,tuple) and len(v)==3 and sock.type=='RGBA' else v
    def set(s,**k):
        for a,b in k.items(): s.put(s.p.inputs[a.replace('_',' ')],b)
    def M(s,op,a,b=0,c=0,clamp=False):
        q=s.n('Math',operation=op,use_clamp=clamp)
        for i,v in enumerate((a,b,c)): s.put(q.inputs[i],v)
        return q.outputs[0]
    def mad(s,a,k,b=0): return s.M('MULTIPLY_ADD',a,k,b)
    def ramp(s,x,a,b,c=0.,d=1.):
        q=s.n('MapRange',interpolation_type='SMOOTHSTEP')
        for i,v in enumerate((x,a,b,c,d)): s.put(q.inputs[i],v)
        return q.outputs[0]
    def mix(s,f,a,b):
        q=s.n('Mix',data_type='RGBA'); s.put(q.inputs[0],f); s.put(q.inputs[6],a); s.put(q.inputs[7],b); return q.outputs[2]
    def mixsh(s,f,a,b): q=s.n('MixShader'); s.put(q.inputs[0],f); s.put(q.inputs[1],a); s.put(q.inputs[2],b); return q.outputs[0]
    def noise(s,sc,det=3,rough=.55,dist=0):
        q=s.n('TexNoise')
        for a,b in(('Vector',s.n('TexCoord').outputs['Object']),('Scale',sc),('Detail',det),('Roughness',rough),('Distortion',dist)): s.put(q.inputs[a],b)
        return q.outputs[0]
    def img(s,f,color=False):
        im=bpy.data.images.load(os.path.join(TEX,f),check_existing=True)
        if not color: im.colorspace_settings.name='Non-Color'
        q=s.n('TexImage',interpolation='Cubic'); q.image=im; s.put(q.inputs[0],s.n('TexCoord').outputs['UV'])
        if color: return q.outputs[0]
        c=s.n('SeparateColor'); s.put(c.inputs[0],q.outputs[0]); return c.outputs
    def bump(s,h,dist,strength=1.,nrm=None):
        q=s.n('Bump'); s.put(q.inputs['Height'],h); q.inputs['Distance'].default_value=dist; q.inputs['Strength'].default_value=strength
        if nrm: s.put(q.inputs['Normal'],nrm)
        return q.outputs[0]
    def attr(s,k): return s.n('Attribute',attribute_name=k).outputs['Fac']
def _glass(name,ior,tint=(1,1,1),prints=0.,shadow=(.93,.95,.94),wave=0.,cond=0.,zc=.05):
    """render script"""
    t=_NT(name); g=t.n('BsdfGlass'); g.inputs['IOR'].default_value=ior; g.inputs['Color'].default_value=(*tint,1); g.inputs['Roughness'].default_value=0; s=g.outputs[0]; nr=None
    if wave: nr=t.bump(t.noise(26,2,.4),.0009*wave,.5); t.put(g.inputs['Normal'],nr)
    if prints:
        o=t.img('glasses_fp.png'); rid=t.mad(t.M('SINE',t.mad(o[1],PI2*32,t.mad(t.noise(260,3),3.))),.5,.5); fp=t.M('MULTIPLY',o[0],t.mad(t.ramp(rid,.1,.9),.6,.3)); t.put(g.inputs['Roughness'],t.M('ADD',t.mad(fp,.20*prints),t.mad(o[2],.05*prints),clamp=True)); mk=t.M('ADD',t.mad(fp,.10*prints),t.mad(o[2],.09*prints),clamp=True); d=t.n('BsdfDiffuse'); d.inputs[0].default_value=(.80,.80,.78,1); l=t.n('BsdfTranslucent'); l.inputs[0].default_value=(.80,.80,.78,1)
        if cond:
            z=t.n('SeparateXYZ'); t.put(z.inputs[0],t.n('TexCoord').outputs['Object']); fg=t.M('MULTIPLY',t.ramp(t.mad(z.outputs[2],-1.,t.mad(t.noise(70,4),.022,zc)),0.,.016),t.mad(t.ramp(t.noise(900,2),.3,.7),.5,.5)); fg=t.M('MULTIPLY',fg,t.M('MULTIPLY',t.mad(t.ramp(o[0],.05,.35),-.85,1.),t.mad(t.attr('run'),-1.,1.))); fg=t.mad(fg,cond); mk=t.mad(fg,.30,mk); t.put(g.inputs['Roughness'],t.M('ADD',t.mad(fg,.22),t.M('ADD',t.mad(fp,.20*prints),t.mad(o[2],.05*prints)),clamp=True))
        s=t.mixsh(mk,s,t.mixsh(.5,d.outputs[0],l.outputs[0]))
    tr=t.n('BsdfTransparent'); tr.inputs[0].default_value=(*shadow,1); t.put(t.out.inputs[0],t.mixsh(t.n('LightPath').outputs['Is Shadow Ray'],s,tr.outputs[0])); return t.m
def _shell(name,outer,inner,par,mats,seg=160,level=None,uvh=None,ov=.0015,seed=0):
    """render script"""
    I=np.array(inner,float)
    if level is not None:
        k=int(np.argmax(I[:,1]<level)); a,b=I[k-1],I[k]; u=(a[1]-level)/(a[1]-b[1]); I=np.insert(I,k,[a[0]+(b[0]-a[0])*u,level],0); Rw=I[k,0]
    P=np.concatenate([outer,I]); a=np.arange(seg)/seg*PI2; w=1+ov*np.cos(2*a+seed)+ov*.4*np.cos(3*a+seed*2); X=np.stack([P[:,:1]*w*np.cos(a),P[:,:1]*w*np.sin(a),np.repeat(P[:,1:],seg,1)],-1); f,c=_grid(len(P),seg); j=c[:,0,0]; n0=len(outer); mi=np.zeros(len(f),int); mi[j>=n0-1]=1
    if level is not None: mi[j>=n0+k]=2
    z=P[c[...,0],1]; uv=np.stack([c[...,1]/seg,z/(uvh or P[:,1].max())],-1); o=_mesh(name,X.reshape(-1,3),f,mats,par,uv,mi); return (o,Rw,w,a) if level is not None else o
def _surface(name,Rw,z,h,w,a,mat,par,n=54,lc=.0027):
    """render script"""
    q=np.linspace(0,1,n)[1:]; q=1-(1-q)**1.35; r=np.concatenate([[1e-5],q*Rw]); m=h*np.exp(-(Rw-r)/lc); m[0]=h*math.exp(-Rw/lc); X=np.stack([r[:,None]*w*np.cos(a),r[:,None]*w*np.sin(a),np.repeat((z+m)[:,None],len(a),1)],-1); f,_=_grid(len(r),len(a),flip=True); o=_mesh(name,X.reshape(-1,3),f,mat,par)
    if o.data.polygons[len(o.data.polygons)//2].normal.z<0: o.data.flip_normals()
    return o
def _balls(name,C,R,mat,par,sub=2,squash=None):
    bm=__import__('bmesh').new(); __import__('bmesh').ops.create_icosphere(bm,subdivisions=sub,radius=1); vs=np.array([v.co[:] for v in bm.verts]); fs=np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free(); fs=np.concatenate([fs,fs[:,2:]],1); n=len(vs); X=vs[None]*np.asarray(R)[:,None,None]
    if squash is not None: X=X*np.asarray(squash)[:,None,:]
    return _mesh(name,(X+np.asarray(C)[:,None]).reshape(-1,3),(fs[None]+(np.arange(len(C))*n)[:,None,None]).reshape(-1,4),mat,par)
def _wallbub(rn,n,rad,z0,z1,rmin,rmax,bot=None):
    """render script"""
    z=rn.uniform(z0,z1,n); a=rn.uniform(0,PI2,n); s=np.clip(rn.lognormal(math.log((rmin+rmax)/2.6),.5,n),rmin,rmax); r=np.array([rad(q) for q in z])-s*1.03; return np.stack([r*np.cos(a),r*np.sin(a),z],1),s
RUN=[(.07,.92),(.19,.7),(.36,1.05),(.47,.8),(.66,.95),(.79,.75),(.90,1.1)]
def _run(z,zc,j): return .0045*np.sin(z*210+j*2)+.002*np.sin(z*520+j)
def _cond(e,out,zc,mat,n,seed,glass):
    """render script"""
    rn=np.random.default_rng(seed); O=np.array(out); k=np.argmax(O[:,0]>O[:,0].max()*.88); O=O[k:]; O=O[:np.argmax(O[:,1])+1]; zz=np.maximum.accumulate(O[:,1]); rad=lambda z:np.interp(z,zz,O[:,0]); z=.004+(zc-.004)*rn.random(n)**.9*(1+.22*rn.random(n)**3); u=rn.random(n); ok=np.ones(n,bool)
    for j,(a,h) in enumerate(RUN): ok&=~((np.abs(u-a-_run(z,zc,j)/(PI2*.026))<.0085)&(z<zc*h))
    z,u=z[ok],u[ok]; R=np.clip(rn.lognormal(math.log(.00030),.55,len(z)),.00011,.0013); el=1+np.clip(R/.001,0,1)*.35; hz=np.array([.006+zc*h*q for (a,h),q in zip(RUN,(.05,.3,.12,.42,.02,.25,.5))]); z=np.append(z,hz); u=np.append(u,[a+_run(hz[j],zc,j)/(PI2*.026) for j,(a,h) in enumerate(RUN)]); R=np.append(R,rn.uniform(.0011,.0015,7)); el=np.append(el,np.full(7,1.7)); m=z<zz[-1]-.004; z,u,R,el=z[m],u[m],R[m],el[m]
    a=u*PI2; r=rad(z)*(1+.0018*np.cos(2*a+5)+.00072*np.cos(3*a+10)); N=np.stack([np.cos(a),np.sin(a),a*0],1); T=np.stack([-np.sin(a),np.cos(a),a*0],1); P=N*r[:,None]; P[:,2]=z; sg=10; ph=np.array([1.60,1.15,.62]); b=np.arange(sg)/sg*PI2; lx,ly,lz=np.append(np.outer(np.sin(ph),np.cos(b)),0),np.append(np.outer(np.sin(ph),np.sin(b)),0),np.append(np.repeat(np.cos(ph),sg),1); M=len(lx)
    X=lx[None]*R[:,None]*(1+.10*np.sin(2*np.arctan2(ly,lx)[None]+rn.uniform(0,6,(len(R),1)))); Y=ly[None]*R[:,None]*el[:,None]*(1-.2*(el[:,None]-1)*(ly[None]>0)); Z=lz[None]*R[:,None]*.5*(1-.35*(el[:,None]-.9)*ly[None]); vs=P[:,None]+X[...,None]*T[:,None]+Z[...,None]*N[:,None]; vs[...,2]+=Y; f,_=_grid(3,sg); f=np.concatenate([f,[[2*sg+i,2*sg+(i+1)%sg,M-1,M-1] for i in range(sg)]]); o=_mesh('外壁冷凝水',vs.reshape(-1,3),(f[None]+(np.arange(len(R))*M)[:,None,None]).reshape(-1,4),mat,e)
    q=o.data.polygons[0]
    if q.normal.dot(V(N[0]))<0: o.data.flip_normals()
    me=glass.data; c=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',c); c=c.reshape(-1,3); ua=np.arctan2(c[:,1],c[:,0])/PI2%1; w=np.zeros(len(c))
    for j,(a_,h) in enumerate(RUN): w=np.maximum(w,np.exp(-((ua-a_-_run(c[:,2],zc,j)/(PI2*.026))/.0065)**4)*(c[:,2]<zc*h))
    me.attributes.new('run','FLOAT','POINT').data.foreach_set('value',w.astype(np.float32)); return o
def _whisky(e,M,rn):
    out=_spline([(.0001,.0016),(.020,.0015),(.0300,.0009),(.0335,.0001),(.0352,0),(.0368,.0004),(.0381,.0018),(.0390,.0044),(.0400,.012),(.0409,.040),(.0417,.075),(.0420,.0885),(.0419,.0903),(.0413,.0915),(.0405,.0919)],7); inn=_spline([(.0405,.0919),(.0398,.0915),(.0394,.0904),(.0393,.0885),(.0389,.070),(.0379,.036),(.0373,.0255),(.0352,.0207),(.0300,.0183),(.0200,.0172),(.0001,.0168)],9)
    L,h=.0520,.0023; o,Rw,w,a=_shell('威士忌杯',out,inn,e,[M['out'],M['in'],M['if']],192,L+h,.092,.0016,1); s=_surface('水面_whisky',Rw,L,h,w,a,M['water'],e); s['R'],s['h'],s['z']=float(Rw),L-.0175,L; M['cond'] and _cond(e,out,.050,M['drop'],int(420*M['cond']),61,o)
    C=np.array([[.012,.006,.0085],[-.018,.011,.0062],[.004,-.021,.0105],[-.007,-.004,.0045],[.026,.003,.0070],[-.024,-.014,.0098]]); _balls('杯底气泡',C,[.00062,.00034,.00028,.00021,.00026,.00018],M['airg'],e,3,[(1,1.15,.9)]*6)
    I=inn[::-1]; ir=lambda z:float(np.interp(z,np.maximum.accumulate(I[:,1]),I[:,0])); P,S=_wallbub(rn,95,ir,.026,.050,.00016,.00062); q=26; r=.034*np.sqrt(rn.random(q)); t=rn.uniform(0,PI2,q); ss=np.clip(rn.lognormal(math.log(.00028),.4,q),.00014,.0006); zb=np.interp(r,I[:,0],I[:,1])+ss*1.05
    _balls('水里气泡',np.concatenate([P,np.stack([r*np.cos(t),r*np.sin(t),zb],1)]),np.concatenate([S,ss]),M['airw'],e,2); return s
def _tooth(e,M,rn):
    out=_spline([(.0001,.0022),(.018,.0020),(.0240,.0012),(.0262,.0002),(.0275,0),(.0288,.0005),(.0297,.0022),(.0302,.0060),(.0318,.045),(.0334,.095),(.0339,.1025),(.0338,.1034),(.0334,.1038)],7); inn=_spline([(.0334,.1038),(.0329,.1035),(.0326,.1026),(.0320,.095),(.0303,.045),(.0288,.0105),(.0275,.0076),(.0235,.0062),(.0120,.0056),(.0001,.0055)],9)
    L,h=.0660,.0023; o,Rw,w,a=_shell('牙杯',out,inn,e,[M['out2'],M['in'],M['if']],176,L+h,.104,.0022,3); s=_surface('水面_tooth',Rw,L,h,w,a,M['water'],e); s['R'],s['h'],s['z']=float(Rw),L-.006,L; I=inn[::-1]; ir=lambda z:float(np.interp(z,np.maximum.accumulate(I[:,1]),I[:,0])); P,S=_wallbub(rn,60,ir,.012,.062,.00014,.0004); _balls('水里气泡',P,S,M['airw'],e,2); _balls('杯底气泡',[[.009,-.006,.0038]],[.0004],M['airg'],e,3); return s
def _soda(e,M,rn):
    out=_spline([(.0001,.0020),(.016,.0017),(.0205,.0008),(.0224,.0001),(.0236,0),(.0247,.0005),(.0254,.0020),(.0257,.0060),(.0266,.060),(.0278,.130),(.0284,.1500),(.0283,.1512),(.0278,.1518)],8); inn=_spline([(.0278,.1518),(.0272,.1514),(.0269,.1504),(.0265,.130),(.0252,.060),(.0241,.0170),(.0232,.0128),(.0205,.0108),(.0120,.0100),(.0001,.0098)],9)
    L,h=.0360,.0022; o,Rw,w,a=_shell('高杯',out,inn,e,[M['out3'],M['in'],M['if']],160,L+h,.152,.0018,5); s=_surface('水面_soda',Rw,L,h,w,a,M['water'],e); s['R'],s['h'],s['z']=float(Rw),L-.010,L; M['cond'] and _cond(e,out,.058,M['drop'],int(1500*M['cond']),62,o); I=inn[::-1]; ir=lambda z:float(np.interp(z,np.maximum.accumulate(I[:,1]),I[:,0])); P,S=_wallbub(rn,170,ir,.013,.0345,.00012,.00055)

    al=math.radians(57); rl,th=.0212,.0042; sg=96; b=np.arange(sg)/sg*PI2; pr=_spline([(.0001,.5),(.35,.5),(.85,.5),(.95,.5),(.985,.42),(1.0,.2),(1.0,-.2),(.985,-.42),(.95,-.5),(.85,-.5),(.35,-.5),(.0001,-.5)],4); wob=1+.012*np.cos(2*b+1)+.008*np.cos(5*b); X=np.stack([pr[:,:1]*rl*wob*np.cos(b),pr[:,:1]*rl*wob*np.sin(b),np.repeat(pr[:,1:]*th,sg,1)+.0007*np.cos(2*b+.6)*pr[:,:1]**2],-1).reshape(-1,3); f,c=_grid(len(pr),sg,flip=True); xy=X[f][...,:2]
    Rm=np.array(Matrix.Rotation(-al,3,'Y')); W=X@Rm.T; lo=W[:,2].min(); W[:,2]+=.0112-lo
    for dx in np.linspace(.012,-.012,240):
        q=W[:,0]+dx; ok=np.hypot(q,W[:,1])<=np.interp(W[:,2],np.maximum.accumulate(I[:,1]),I[:,0])-.0002
        if ok.all(): break
    else: print('柠檬片没放稳，超出',(~ok).sum())
    W[:,0]+=dx; ln=_mesh('柠檬片',W,f,M['lemon'],e,xy/.050+.5)
    if ln.data.polygons[len(f)//2].normal.dot(V(W[f[len(f)//2]].mean(0)-W.mean(0)))<0: ln.data.flip_normals()
    k=rn.integers(0,len(W),900); k=k[(W[k,2]<.0345)]; nn=W[k]-W.mean(0); ax=Rm@np.array([0,0,1.]); sd=np.sign(nn@ax); s2=np.clip(rn.lognormal(math.log(.00022),.45,len(k)),.0001,.0005); B=W[k]+ax*(sd*s2*.9)[:,None]; g=np.hypot(B[:,0],B[:,1])<.0236; B,s2=B[g][:150],s2[g][:150]; n=22; t=rn.uniform(0,PI2,n); r=.02*np.sqrt(rn.random(n)); U=np.stack([r*np.cos(t),r*np.sin(t),rn.uniform(.016,.034,n)],1); _balls('气泡水的泡',np.concatenate([P,B,U]),np.concatenate([S,s2,rn.uniform(.00012,.00035,n)]),M['airw'],e,2); return s
def _coffee(e,M,rn):
    zs=.0092
    sauc=_spline([(.0001,.0030),(.022,.0030),(.0236,.0022),(.0240,.0003),(.0250,0),(.0262,.0003),(.0272,.0024),(.034,.0036),(.052,.0080),(.068,.0150),(.0745,.0186),(.0762,.0199),(.0767,.0208),(.0760,.0214),(.0748,.0211),(.066,.0171),(.052,.0110),(.038,.0072),(.0285,.0066),(.0278,.0070),(.0268,.0088),(.0258,.0091),(.0252,.0086),(.0248,.0076),(.0235,.0071),(.0001,.0070)],5); sg=192; a=np.arange(sg)/sg*PI2; X=np.stack([sauc[:,:1]*np.cos(a),sauc[:,:1]*np.sin(a),np.repeat(sauc[:,1:],sg,1)+.00025*np.cos(2*a+1)*(sauc[:,:1]/.076)**2],-1).reshape(-1,3); f,c=_grid(len(sauc),sg); _mesh('咖啡碟',X,f,M['saucer'],e,X[f][...,:2]/.160+.5)
    b=_link(bpy.data.objects.new('咖啡杯身',None),e); b.location=(.0002,0,zs-.0021); b.rotation_euler.z=-.75
    out=_spline([(.0001,.0030),(.0170,.0030),(.0185,.0022),(.0190,.0003),(.0202,0),(.0214,.0004),(.0220,.0026),(.0232,.0048),(.0290,.0098),(.0345,.0180),(.0380,.0300),(.0398,.0440),(.0409,.0580),(.0416,.0648),(.0415,.0660),(.0409,.0666)],7); inn=_spline([(.0409,.0666),(.0400,.0663),(.0394,.0652),(.0382,.0580),(.0369,.0440),(.0349,.0310),(.0312,.0200),(.0255,.0122),(.0180,.0080),(.0080,.0068),(.0001,.0066)],8)
    L,h=.0185,.0018; o,Rw,w,a=_shell('咖啡杯',out,inn,b,[M['cera'],M['cerain'],M['cerain']],192,L+h,.0666,.0022,4); _surface('咖啡面',Rw,L,h,w,a,M['coffee'],b,40)

    P=_spline([(.0375,.0535),(.0425,.0548),(.0500,.0560),(.0580,.0545),(.0632,.0480),(.0640,.0400),(.0600,.0310),(.0520,.0238),(.0430,.0200),(.0350,.0185)],9); d=np.gradient(P,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]; nn=np.stack([-d[:,1],d[:,0]],1); s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]); T=s[-1]; fl=np.exp(-((s-.0025)/.0032).clip(0)**1.4)+np.exp(-((T-s-.0055)/.0032).clip(0)**1.4); A=.0021+.0004*np.sin(s/T*math.pi)+.0032*fl; B=.0041-.0006*np.sin(s/T*math.pi)+.0040*fl; q=28; t=np.arange(q)/q*PI2; Y=np.outer(B,np.sign(np.sin(t))*np.abs(np.sin(t))**.9); U=np.outer(A,np.cos(t)); X=np.stack([P[:,:1]+nn[:,:1]*U,Y,P[:,1:]+nn[:,1:]*U],-1).reshape(-1,3); f,c=_grid(len(P),q); hd=_mesh('杯耳',X,f,M['cerah'],b)
    if hd.data.polygons[len(f)//2].normal.dot(V(X[f[len(f)//2]].mean(0)-np.array([*[P[len(P)//2,0],0],P[len(P)//2,1]])))<0: hd.data.flip_normals()

    k=np.linspace(0,1,60); zz=.0650-.0265*k; ro=np.interp(zz,np.maximum.accumulate(out[:,1]),out[:,0]); wd=(.00085-.0004*k+.0009*np.exp(-((k-.97)/.05)**2))*np.sqrt(np.clip((1.02-k)*22,0,1)); aa=PI2*.27+.02*np.sin(k*7); cs=np.linspace(-1,1,9); an=aa[:,None]+wd[:,None]*cs/ro[:,None]; r=(ro*(1+.0022*np.cos(2*aa+4)))[:,None]+.00004+.00010*(1-cs**2)*(.6+1.4*np.exp(-((k[:,None]-.97)/.04)**2)); f,_=_grid(60,9,wrap=False); _mesh('淌下来的咖啡',np.stack([r*np.cos(an),r*np.sin(an),np.repeat(zz[:,None],9,1)],-1).reshape(-1,3),f,M['dry'],b); return None
def _mats(cond):
    M=dict(cond=cond,out=_glass('LOOK_玻璃_外',NG,(.985,.995,.990),1.,wave=.25,cond=.35*cond,zc=.046),out2=_glass('LOOK_玻璃_牙杯',NG,(.975,.992,.984),.7,wave=.6),out3=_glass('LOOK_玻璃_高杯',NG,(.99,.997,.994),.85,wave=.2,cond=cond,zc=.052)); M['in']=_glass('LOOK_玻璃_干内壁',NG); M['if']=_glass('LOOK_水贴玻璃',NG/NW,shadow=(1,1,1)); M['drop']=_glass('LOOK_水珠',NW,shadow=(1,1,1)); M['water']=_glass('LOOK_水面',NW,shadow=(.97,.98,.98)); M['airg']=_glass('LOOK_玻璃里的泡',1/NG,shadow=(1,1,1)); M['airw']=_glass('LOOK_水里的泡',1/NW,shadow=(1,1,1))
    W=(.80,.785,.74)
    def cera(n,tex=None):
        t=_NT(n); c=W; r=t.mad(t.ramp(t.noise(60,4),.4,.7),.10,.10)
        if tex: o=t.img(tex); c=t.mix(t.ramp(o[0],.0,.30),c,(.50,.30,.13)); c=t.mix(t.ramp(o[0],.25,.95),c,(.095,.032,.010)); r=t.M('ADD',r,t.M('ADD',t.mad(o[0],.35),t.mad(o[1],.15))); c=t.mix(t.mad(o[1],.35),c,(.42,.41,.39))
        t.set(Base_Color=c,Roughness=r,Subsurface_Weight=.06,Subsurface_Radius=(1.,.93,.85),Subsurface_Scale=.0012,Coat_Weight=.35,Coat_Roughness=.06,Normal=t.bump(t.noise(120,2),.00006,.35)); return t.m
    M['cera']=cera('LOOK_白瓷'); M['cerah']=cera('LOOK_白瓷耳'); M['cerain']=cera('LOOK_白瓷内','glasses_cup.jpg'); M['saucer']=cera('LOOK_白瓷碟','glasses_saucer.jpg')
    t=_NT('LOOK_咖啡'); t.set(Base_Color=(.014,.0048,.0018),Roughness=t.mad(t.ramp(t.noise(90,4,.6,1.),.52,.66),.10,.035),Specular_IOR_Level=.5,IOR=1.34); M['coffee']=t.m
    t=_NT('LOOK_干咖啡'); t.set(Base_Color=(.10,.035,.011),Roughness=.35); M['dry']=t.m
    t=_NT('LOOK_柠檬'); h=t.img('glasses_lemon_h.jpg')[0]; t.set(Base_Color=t.img('glasses_lemon.jpg',True),Roughness=.22,Subsurface_Weight=.4,Subsurface_Radius=(1.,.75,.25),Subsurface_Scale=.0009,Coat_Weight=.5,Coat_Roughness=.05,Normal=t.bump(t.noise(1100,2),.00015,.3,t.bump(h,.0007,.7))); M['lemon']=t.m; return M
def build(kinds=('whisky','coffee','soda','tooth'),gap=.108,pos=None,ripple_taps=None,end=None,cond=1.,name='glasses'):
    root=_link(bpy.data.objects.new(name,None),None); M=_mats(cond); jit={'whisky':(.0,.0),'coffee':(.0,-.012),'soda':(-.004,.014),'tooth':(-.012,-.004)}; rz={'whisky':.4,'coffee':.0,'soda':1.25,'tooth':2.1}
    for i,k in enumerate(kinds):
        x,y=(pos or {}).get(k,((i-(len(kinds)-1)/2)*gap+jit[k][0],jit[k][1])); e=_link(bpy.data.objects.new('杯_'+k,None),root); e.location=(x,y,0); e.rotation_euler.z=rz[k]; root[k]=e; s={'whisky':_whisky,'coffee':_coffee,'soda':_soda,'tooth':_tooth}[k](e,M,np.random.default_rng(20+i))
        if s: root[k+'_水面']=s
    if ripple_taps: ripple(root,ripple_taps,end or bpy.context.scene.frame_end)
    return root

_JT={}
def _J(m,x):
    """render script"""
    if m not in _JT: t=(np.arange(200)+.5)/200*math.pi; g=np.linspace(0,62,6201); _JT[m]=(g,np.cos(m*t-g[:,None]*np.sin(t)).mean(1))
    return np.interp(x,*_JT[m])
def _zeros(m,n):
    x=np.linspace(.5,60,6000); y=_J(m,x); k=np.nonzero(y[:-1]*y[1:]<0)[0][:n]; return x[k]-y[k]*(x[k+1]-x[k])/(y[k+1]-y[k])
def ripple(root,taps,end,which='whisky',speed=1.,damp=1.,hz=9.,amp=1.,off=.0025):
    o=root[which+'_水面']; me=o.data; R,h=o['R'],o['h']; g,sig,rho,nu=9.81,.0728,998.,1.0e-6
    if me.shape_keys: o.shape_key_clear()
    co=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); a=np.arctan2(co[:,1],co[:,0]); r=np.minimum(np.hypot(co[:,0],co[:,1])/R,1.);
    modes=[]; q=np.linspace(0,1,400); src=lambda r_:np.exp(-(r_/.0052)**2)
    x_,y_=np.meshgrid(np.linspace(-1,1,161)*R,np.linspace(-1,1,161)*R); rr,aa=np.hypot(x_,y_),np.arctan2(y_,x_); ins=rr<R; F=src(np.hypot(x_-off*.8,y_-off*.6)); F2=np.exp(-((x_-off*.8)**2+(y_-off*.6)**2)/(.0104)**2); F=F-F2*F[ins].sum()/F2[ins].sum()
    for m,n in((0,9),(1,6),(2,4)):
        for kz in _zeros(m,n):
            for tr in((np.cos,np.sin) if m else (np.cos,)):
                k=kz/R; B=_J(m,np.minimum(rr,R)*k)*tr(m*aa)*ins; f=(F*B).sum()/(B*B).sum(); w=math.sqrt((g*k+sig*k**3/rho)*math.tanh(k*h)); gam=(2*nu*k*k+math.sqrt(nu*w/2)*(k/2+1/(2*R))*1.+.30*math.sqrt(nu*w/2)*k)*damp; modes.append((_J(m,r*R*k)*tr(m*a)*(r<.99999),w,gam,f))
    f0=int(math.floor(taps[0][0]))-1; sub=24; dt=speed/30/sub; N=int(end-f0+1); wf=2*math.pi*hz; A=np.zeros(len(modes)); Vv=A.copy(); W=np.array([m[1] for m in modes]); G=np.array([m[2] for m in modes]); Fm=np.array([m[3] for m in modes]); out=np.zeros((N,len(modes)))
    for i in range(N*sub):
        t=(f0+i/sub); u=0.
        for tf,s in taps:
            x=(t-tf)/30*speed
            if 0<=x<1.5/hz: u+=s*math.sin(wf*x)*math.sin(math.pi*x*hz/1.5)
        if i%sub==0: out[i//sub]=A
        Vv+=(Fm*u*wf*wf-W*W*A-2*G*Vv)*dt; A=A+Vv*dt
    B=np.stack([m[0] for m in modes],1); ring=(r>.30)&(r<.5)

    A=np.zeros(len(modes)); Vv=A.copy(); pk=0; b=B[ring][::29]
    for i in range(12*sub*2):
        x=i*dt; u=math.sin(wf*x)*math.sin(math.pi*x*hz/1.5) if x<1.5/hz else 0; Vv+=(Fm*u*wf*wf-W*W*A-2*G*Vv)*dt; A=A+Vv*dt
        if i%6==0: pk=max(pk,np.abs(b@A).max())
    out*=.00045*amp/pk; o.shape_key_add(name='Basis',from_mix=False); vis=np.abs(out@B[::53].T).max(1); use=[j for j in range(len(modes)) if np.abs(out[:,j]).max()>2e-6]
    for j in use:
        kb=o.shape_key_add(name='波%02d'%j,from_mix=False); c=co.copy(); c[:,2]+=B[:,j]*.001; kb.data.foreach_set('co',c.ravel()); kb.slider_min=-10; kb.slider_max=10; v=out[:,j]*1000
        kb.value=0; kb.keyframe_insert('value',frame=f0)
    act=me.shape_keys.animation_data.action; fc={c.data_path:c for ly in act.layers for st in ly.strips for bg in st.channelbags for c in bg.fcurves}
    for j in use:
        c=fc['key_blocks["波%02d"].value'%j]; kp=c.keyframe_points; kp.add(N-1); X=np.empty(N*2); X[::2]=np.arange(N)+f0; X[1::2]=out[:,j]*1000; kp.foreach_set('co',X); kp.foreach_set('interpolation',np.ones(N,int)); c.update()
    res=[]
    for i,(tf,s) in enumerate(taps):
        nx=taps[i+1][0] if i+1<len(taps) else end; seg=vis[int(tf)-f0:int(nx)-f0]; k=np.nonzero(seg>.00004)[0]; res.append(dict(碰到=tf,最高毫米=round(float(seg.max())*1000,2) if len(seg) else 0,看不见了=int(tf)+int(k[-1])+1 if len(k) else tf))
    print('涟漪',which,'模',len(use),'主频处相速 %.2f 米/秒'%_cp(hz,h),'到壁 %.1f 帧'%(R/_cp(hz,h)*30/speed),res); return res
def _cp(hz,h):
    w=2*math.pi*hz; k=np.linspace(20,3000,60000); W=np.sqrt((9.81*k+.0728*k**3/998)*np.tanh(k*h)); return w/float(np.interp(w,W,k))
if __name__=='__main__' and bpy is None: make_tex()
