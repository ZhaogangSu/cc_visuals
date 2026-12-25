"""render script"""
import os,math,random,sys
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); TEX=os.path.join(HERE,'tex'); PI2=2*math.pi
RO=.1400; RB=.0021; RC=RO-RB; WALL=RC-.0010; TH=.0010; HS=.018; HE=.112
WA,WB=.1965,.1500; ZW=.0032
TRK=[(.031,.55),(.118,.32),(.172,.7),(.246,.45),(.309,.62),(.402,.3),(.468,.5),(.541,.74),(.618,.4),(.69,.6),(.748,.52),(.803,.35),(.881,.66),(.94,.42)]
def _wig(v,i): return .0013*np.sin(v*6.1+i*1.7)+.0006*np.sin(v*23+i*2.9)
def dome_prof(n=84):
    """render script"""
    a=np.linspace(0,math.pi/2,900); r=np.concatenate([np.full(30,WALL)+np.linspace(.0004,0,30),WALL*np.cos(a)]); z=np.concatenate([np.linspace(.0040,HS,30,endpoint=False),HS+HE*np.sin(a)])
    s=np.concatenate([[0],np.cumsum(np.hypot(np.diff(r),np.diff(z)))]); q=np.linspace(0,s[-1]-.004,n); return np.interp(q,s,r),np.interp(q,s,z),q/s[-1],s[-1]

def make_tex():
    from PIL import Image,ImageDraw,ImageFilter
    os.makedirs(TEX,exist_ok=True); rn=np.random.default_rng(1947); st=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
    def fog(W,H,n,m,o=5,wrap=True):
        yy,xx=np.mgrid[0:H,0:W].astype(np.float32); out=np.zeros((H,W),np.float32); a=.5
        for i in range(o):
            N,M=n*2**i,m*2**i; g=rn.random((M+2,N+1)).astype(np.float32); g[:,-1]=g[:,0] if wrap else g[:,-1]; g[-1]=g[0]; u,v=xx/W*N,yy/H*M; iu,iv=u.astype(int),v.astype(int); fu,fv=u-iu,v-iv; fu=fu*fu*(3-2*fu); fv=fv*fv*(3-2*fv)
            out+=a*((g[iv,iu]*(1-fu)+g[iv,iu+1]*fu)*(1-fv)+(g[iv+1,iu]*(1-fu)+g[iv+1,iu+1]*fu)*fv); a*=.5
        return out/(1-.5**o)
    pr,pz,pv,LEN=dome_prof(200); MU,MV=RO*PI2*1000,LEN*1000
    def bundles(W,H,mu,mv,nb,radius=None,k=2,per=(6,34),L=(18,130),tilt=.10,lum=(40,215),wrap=True,thin=1,curv=.0022):
        """render script"""
        im=Image.new('L',(W*k,H*k),0); d=ImageDraw.Draw(im)
        for _ in range(nb):
            v0=rn.uniform(0,1); u0=rn.uniform(0,1); sc=1 if radius is None else max(.12,float(np.interp(v0,pv,pr))/RO); ln=rn.uniform(*L); cur=rn.normal(0,curv); a=math.tan(max(-1.3,min(1.3,rn.normal(0,tilt)))); wd=rn.uniform(3,24); b=rn.uniform(.35,1)
            for _ in range(int(rn.integers(*per))):
                o=rn.normal(0,wd/2); s0=rn.uniform(-.5,.1)*ln; s1=s0+rn.uniform(.15,.9)*ln; t=np.linspace(s0,s1,18)*math.cos(math.atan(a)); y=o+a*t+cur*t*t; X=(u0+t/(mu*sc))*W*k; Y=(v0+y/mv)*H*k; c=int(rn.uniform(*lum)*b); w=1 if rn.random()<.93 else 2
                for sh in ((0,-W*k,W*k) if wrap else (0,)):
                    if (X+sh).max()<0 or (X+sh).min()>W*k: continue
                    d.line(list(zip((X+sh).tolist(),Y.tolist())),fill=c,width=w*thin)
        return np.asarray(im.resize((W,H),Image.BOX),np.float32)/255
    def save(n,ch,q=88): Image.fromarray((np.clip(np.stack(ch,-1) if isinstance(ch,(list,tuple)) else ch,0,1)*255+.5).astype(np.uint8)).save(os.path.join(TEX,n),**({'quality':q,'subsampling':0} if n.endswith('jpg') else {'optimize':True}))

    W,H=4096,1024; vv=np.linspace(0,1,H,dtype=np.float32)[:,None]
    big=fog(W,H,7,2); mid=fog(W,H,36,9); smear=fog(W,H,26,14,4)
    haze=.55*st(.36,.72,big)+.5*st(.45,.75,smear)*st(.35,.6,mid); wipe=bundles(W,H,MU,MV,130,1,1,(3,7),(40,150),.45,(60,150),thin=13,curv=.006); wipe=np.asarray(Image.fromarray((wipe*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur((22,12))),np.float32)/255; haze=np.clip(haze*(1-.75*wipe)+.10*wipe,0,1)
    scr=np.clip(1.5*bundles(W,H,MU,MV,430,1,2,(3,16),(6,60),.55,(30,200),curv=.009),0,1); mist=st(.30,.02,vv+.34*(big-.5)+.10*(mid-.5))*st(.30,.62,mid+.25*(1-vv))*(1-.8*st(.25,.7,wipe))
    px=mist*0
    for _ in range(230):
        cx,cy,r=rn.uniform(8,W-8),H*min(.95,abs(rn.normal(0,.3))),rn.uniform(2.2,11); x0,y0=int(max(0,cx-r*1.5)),int(max(0,cy-r*1.5)); Y,X=np.mgrid[y0:min(H,int(cy+r*1.5)+2),x0:min(W,int(cx+r*1.5)+2)]; q=np.hypot(X-cx,(Y-cy)*(MV/H)/(MU/W))/r; px[y0:y0+Y.shape[0],x0:x0+X.shape[1]]=np.maximum(px[y0:y0+Y.shape[0],x0:x0+X.shape[1]],np.exp(-((q-.92)/.13)**2)*rn.uniform(.3,.9)+.12*(q<.9))
    haze=np.clip(haze+.6*px,0,1); save('cloche_out.jpg',[haze[::-1],scr[::-1],mist[::-1]],86)

    W2,H2=2048,512; M=np.zeros((H2,W2),np.float32); P=M.copy(); mx,my=MU/W2,MV/H2
    def fp(u,v,ang,sz=1,am=1,cut=9.,drag=0.):
        """render script"""
        sc=float(np.interp(v,pv,pr))/RO; cx,cy=u*W2,v*H2; rr_=13+abs(drag); rx,ry=int(rr_/mx/sc)+2,int(rr_/my)+2; Y,X=np.mgrid[int(cy)-ry:int(cy)+ry,int(cx)-rx:int(cx)+rx]; ok=(Y>=0)&(Y<H2); x=(X-cx)*mx*sc; y=(Y-cy)*my; c,s=math.cos(ang),math.sin(ang); a=(x*c+y*s)/sz; b=(-x*s+y*c)/sz; k1,k2,k3=rn.uniform(0,6,3)
        n1=.8*np.sin(a*.7+b*.3+k1)+.6*np.sin(b*.55-a*.4+k2); patch=np.clip(.45+.55*np.sin(a*.62+n1+k3)*np.sin(b*.5+k1)+.25*np.sin(a*1.7-b*1.3+k2),0,1); bs=np.where(b<0,b/(1+abs(drag)/8),b); m=st(1.15,.30,np.sqrt((a/6)**2+(bs/8)**2)+.13*n1)*patch*st(cut+2.2,cut-2.2,b+.35*a+.8*n1)*am*np.where(b<-6,np.exp((b+6)/4.),1.)
        ph=np.sqrt((a*1.15+.5*np.sin(b*.35+k3))**2+(np.where(b>-2,b*.72+1.4,(b+2)*.35))**2+.6)+.75*n1+.10*a; Y=np.clip(Y,0,H2-1); X=X%W2; o_=M[Y,X]; hit=ok&(m>o_); q=np.clip(o_+m*.55,0,1); M[Y[ok],X[ok]]=np.where(m>o_,np.maximum(m,q*.9),q)[ok]; P[Y[hit],X[hit]]=np.clip(ph[hit]/16,0,1)

    for u,v,a,z,ct,dr in((.735,.34,.5,1,2,0),(.748,.365,.35,1.03,9,3),(.753,.372,.6,.95,0,0),(.771,.385,.2,1,3,6),(.785,.372,.0,.86,9,0),(.80,.20,-.9,1.12,1,4),(.69,.13,.2,1.05,9,0),(.696,.142,.5,1,0,0),(.823,.10,.1,.95,2,7),(.838,.118,-.1,.97,9,0),(.846,.110,-.25,.88,-1,0),(.24,.3,.4,1,1,5),(.256,.322,.25,1.02,9,0),(.262,.33,.0,.95,2,0),(.281,.318,.1,.98,0,3),(.30,.29,-.1,.85,9,0),(.05,.16,.6,1.05,2,6),(.055,.175,.2,1,0,0),(.55,.22,-.5,1.05,1,4)): fp(u,v,a,z,rn.uniform(.5,1),ct,dr)
    for _ in range(46): fp(rn.uniform(.02,.98),rn.uniform(.05,.8),rn.uniform(-1.2,1.2),rn.uniform(.8,1.1),rn.uniform(.12,.45),rn.uniform(-3,7),rn.uniform(0,9)*(rn.random()<.5))
    save('cloche_fp.png',[M[::-1],P[::-1],M[::-1]*0])

    save('cloche_micro.jpg',np.clip(1.4*bundles(1024,1024,110,36,260,None,2,(2,12),(3,26),.65,(30,220),curv=.02),0,1),85)

    W,H=2048,512; vv=np.linspace(0,1,H)[:,None]; uu=np.linspace(0,1,W)[None]; b2=fog(W,H,9,3); f2=fog(W,H,200,60,3); tr=np.zeros((H,W))
    for i,(u,v) in enumerate(TRK): c=u+_wig(vv,i); tr=np.maximum(tr,np.exp(-((uu-c)/.0026)**4)*(vv<v))
    save('cloche_in.jpg',[np.clip(.35+.75*st(.3,.7,b2)+.35*(f2-.5)+.2*st(.4,0,vv),0,1)[::-1],tr[::-1],np.clip(f2,0,1)[::-1]],85)

    W,H=2048,1536; a=Image.new('L',(W*2,H*2),0); d=ImageDraw.Draw(a); mm=W*2/480
    for _ in range(420):
        ln=rn.uniform(6,70); cx,cy,an,cu=rn.uniform(0,480),rn.uniform(0,360),rn.normal(.3,.7),rn.normal(0,.004); t=np.linspace(-.5,.5,14)*ln; x=cx+t*math.cos(an)-cu*t*t*math.sin(an); y=cy+t*math.sin(an)+cu*t*t*math.cos(an); d.line(list(zip((x*mm).tolist(),(y*mm).tolist())),fill=int(rn.uniform(40,230)),width=1 if rn.random()<.85 else 2)
    for _ in range(210):
        k=rn.uniform(.3,1.18); t0=rn.uniform(0,6.28); w=rn.uniform(.1,.5)
        for _ in range(int(rn.integers(5,22))): q=k+rn.normal(0,.035); t=np.linspace(t0+rn.uniform(-.1,.1),t0+w*rn.uniform(.3,1),16); d.line(list(zip(((240+196*q*np.cos(t))*mm).tolist(),((180+150*q*np.sin(t))*mm).tolist())),fill=int(rn.uniform(25,170)),width=1)
    s1=np.asarray(a.resize((W,H),Image.BOX),np.float32)/255; a=Image.new('L',(W*2,H*2),0); d=ImageDraw.Draw(a)
    for _ in range(170): ox,oy=rn.normal(0,1.6,2); r=138+rn.normal(0,.9); t0=rn.uniform(0,360); d.arc([(240+ox-r)*mm,(180+oy-r)*mm,(240+ox+r)*mm,(180+oy+r)*mm],t0,t0+rn.uniform(8,120),fill=int(rn.uniform(60,200)),width=1)
    ring=np.asarray(a.resize((W,H),Image.BOX),np.float32)/255; b3=fog(W,H,5,4); m3=fog(W,H,30,22); save('cloche_tray.jpg',[np.clip(1.4*s1,0,1),np.clip(.6*st(.4,.75,b3)+.5*st(.52,.75,m3)*st(.35,.6,b3),0,1),np.clip(ring*1.3,0,1)],85)

    Y,X=np.mgrid[0:512,0:512]/512*PI2; n=24; wob=.5*np.sin(X*3+Y)+.4*np.sin(Y*2-X); wx=np.abs(np.sin((X*n+wob)/2)); wy=np.abs(np.sin((Y*n+wob)/2)); ck=(np.sin(X*n/2)*np.sin(Y*n/2)>0); g=fog(512,512,24,3,3)*.5+fog(512,512,3,24,3)*.5
    save('cloche_linen.jpg',np.clip(np.where(ck,wx*.95+.05*wy,wy*.95+.05*wx)*(.55+.8*g),0,1),82)
    print({f:os.path.getsize(os.path.join(TEX,f))//1024 for f in sorted(os.listdir(TEX)) if f.startswith('cloche')})
try: import bpy; from mathutils import Vector as V,Matrix
except ImportError: bpy=None

def _mesh(name,vs,fs,mat,parent=None,uv=None,attr=None,mi=None,smooth=True):
    """render script"""
    vs=np.asarray(vs,np.float32); fs=np.asarray(fs,np.int32); tri=fs[:,2]==fs[:,3]; cnt=np.where(tri,3,4); keep=np.ones(fs.shape,bool); keep[tri,3]=False
    me=bpy.data.meshes.new(name); me.vertices.add(len(vs)); me.vertices.foreach_set('co',vs.ravel()); me.loops.add(int(cnt.sum())); me.loops.foreach_set('vertex_index',fs[keep]); me.polygons.add(len(fs)); me.polygons.foreach_set('loop_start',np.concatenate([[0],np.cumsum(cnt)[:-1]]).astype(np.int32)); me.polygons.foreach_set('loop_total',cnt.astype(np.int32))
    if uv is not None: me.uv_layers.new(name='UVMap').data.foreach_set('uv',np.asarray(uv,np.float32)[keep].ravel())
    for m in (mat if isinstance(mat,(list,tuple)) else [mat]): me.materials.append(m)
    if mi is not None: me.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
    me.update(calc_edges=True); me.polygons.foreach_set('use_smooth',np.full(len(fs),smooth))
    for k,a in (attr or {}).items(): me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',np.asarray(a,np.float32))
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); o.parent=parent; return o
def _grid(nv,nu,wrap=True,flip=False,base=0):
    """render script"""
    j,i=np.mgrid[0:nv-1,0:nu if wrap else nu-1]; j,i=j.ravel(),i.ravel(); c=np.stack([np.stack([j,i],1),np.stack([j,i+1],1),np.stack([j+1,i+1],1),np.stack([j+1,i],1)],1)
    if flip: c=c[:,::-1]
    return base+c[...,0]*nu+c[...,1]%nu,c
def _spline(P,k=8):
    """render script"""
    P=np.asarray(P,float); out=[P[0]]
    for i in range(len(P)-1):
        a,b=P[i],P[i+1]
        if np.allclose(a,b): continue
        p=P[i-1] if i and not np.allclose(P[i-1],a) else 2*a-b; n=P[i+2] if i+2<len(P) and not np.allclose(P[i+2],b) else 2*b-a
        t0=0; t1=np.linalg.norm(a-p)**.5+1e-9; t2=t1+np.linalg.norm(b-a)**.5; t3=t2+np.linalg.norm(n-b)**.5+1e-9
        for t in np.linspace(t1,t2,k+1)[1:]:
            A1=(t1-t)/(t1-t0)*p+(t-t0)/(t1-t0)*a; A2=(t2-t)/(t2-t1)*a+(t-t1)/(t2-t1)*b; A3=(t3-t)/(t3-t2)*b+(t-t2)/(t3-t2)*n; B1=(t2-t)/(t2-t0)*A1+(t-t0)/(t2-t0)*A2; B2=(t3-t)/(t3-t1)*A2+(t-t1)/(t3-t1)*A3; out.append((t2-t)/(t2-t1)*B1+(t-t1)/(t2-t1)*B2)
    return np.array(out)
def _lathe(name,prof,mat,parent,seg=96,wob=0,seed=0,wear=None,crev=None,fr=None):
    """render script"""
    p=np.asarray(prof,float); a=np.arange(seg)/seg*PI2; r=p[:,:1]*(1+wob*np.sin(2*a+seed)+wob*.5*np.sin(3*a+seed*2))[None]
    if fr is not None: r=r*fr(p[:,1:2],a[None])
    vs=np.stack([r*np.cos(a),r*np.sin(a),np.repeat(p[:,1:2],seg,1)],-1).reshape(-1,3); f,c=_grid(len(p),seg); s=np.concatenate([[0],np.cumsum(np.hypot(*np.diff(p,axis=0).T))])
    uv=np.stack([c[...,1]/seg,s[c[...,0]]/max(s[-1],1e-9)],-1); at={k:np.repeat(np.array([q(*x) for x in p]) if q else np.zeros(len(p)),seg) for k,q in(('wear',wear),('crev',crev))}; return _mesh(name,vs,f,mat,parent,uv,at)
def _empty(n,parent=None,loc=(0,0,0)):
    o=bpy.data.objects.new(n,None); o.empty_display_size=.03; bpy.context.scene.collection.objects.link(o); o.parent=parent; o.location=loc; return o

class _NT:
    def __init__(s,name):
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
    def attr(s,k): return s.n('Attribute',attribute_name=k).outputs['Fac']
    def noise(s,sc,det=3,rough=.55,dist=0,vec=None,stretch=None):
        q=s.n('TexNoise'); v=vec or s.n('TexCoord').outputs['Object']
        if stretch: mp=s.n('Mapping'); mp.inputs['Scale'].default_value=stretch; s.put(mp.inputs[0],v); v=mp.outputs[0]
        for a,b in(('Vector',v),('Scale',sc),('Detail',det),('Roughness',rough),('Distortion',dist)): s.put(q.inputs[a],b)
        return q.outputs[0]
    def img(s,f,scale=None,color=False):
        im=bpy.data.images.load(os.path.join(TEX,f),check_existing=True)
        if not color: im.colorspace_settings.name='Non-Color'
        q=s.n('TexImage',interpolation='Cubic'); q.image=im; uv=s.n('TexCoord').outputs['UV']
        if scale: mp=s.n('Mapping'); mp.inputs['Scale'].default_value=(*scale,1); s.put(mp.inputs[0],uv); uv=mp.outputs[0]
        s.put(q.inputs[0],uv); c=s.n('SeparateColor'); s.put(c.inputs[0],q.outputs[0]); return c.outputs
    def bump(s,h,dist,strength=1.,nrm=None):
        q=s.n('Bump'); s.put(q.inputs['Height'],h); q.inputs['Distance'].default_value=dist; q.inputs['Strength'].default_value=strength
        if nrm: s.put(q.inputs['Normal'],nrm)
        return q.outputs[0]
SILVER=(.93,.905,.855); BRASS=(.77,.50,.19); TARN=(.13,.085,.045)
def _silver(kind,mist=1.):
    """render script"""
    t=_NT('LOOK_银_'+kind); wear,crev=t.attr('wear'),t.attr('crev'); n1=t.noise(38,5,.62,.8); n2=t.noise(420,4,.6)
    if kind=='out':
        o=t.img('cloche_out.jpg'); f=t.img('cloche_fp.png'); mi=t.img('cloche_micro.jpg',(8,6.3))[0]; hz,sc=o[0],o[1]; wet=t.mad(o[2],mist); rid=t.mad(t.M('SINE',t.mad(f[1],PI2*32,t.mad(t.noise(260,3),3.2))),.5,.5); fp=t.M('MULTIPLY',t.M('MULTIPLY',f[0],t.ramp(t.noise(520,3),.30,.55,.35,1.)),t.mad(t.ramp(rid,.1,.9),.45,.35)); lw=t.n('LayerWeight'); lw.inputs['Blend'].default_value=.5; fp=t.M('MULTIPLY',fp,t.ramp(lw.outputs['Facing'],.35,.92,.07,1.)); film=t.M('ADD',t.mad(hz,.35),t.mad(fp,.5),clamp=True)
        r=t.M('ADD',t.mad(hz,.055,.016),t.mad(sc,.055)); r=t.M('ADD',r,t.mad(mi,.016)); r=t.M('ADD',r,t.mad(fp,.20)); r=t.M('ADD',r,t.mad(wet,.34)); h=t.M('ADD',t.mad(sc,-1.),t.mad(mi,-.45)); nr=t.bump(h,.000008,.4)
    elif kind=='in':
        o=t.img('cloche_in.jpg'); dry=t.M('SUBTRACT',1.,o[1]); film=t.mad(o[0],.55); g=t.M('MULTIPLY',o[0],dry); r=t.mad(t.mad(g,mist),.40,.13); nr=t.bump(t.M('MULTIPLY',t.noise(1900,2),dry),.00004,.5*min(1,mist))
    elif kind=='tray':
        o=t.img('cloche_tray.jpg'); sc=t.M('ADD',o[0],t.mad(o[2],.8),clamp=True); film=t.mad(o[1],.7); r=t.M('ADD',t.mad(o[1],.12,.04),t.mad(sc,.15)); r=t.M('ADD',r,t.mad(t.ramp(n1,.45,.75),.06)); nr=t.bump(t.mad(sc,-1.),.000018,.6)
    else:
        sc=t.ramp(t.noise(260,2,.5,1.5,None,(1,3,4)),.62,.76); film=t.ramp(n1,.42,.72); r=t.M('ADD',t.mad(film,.13,.05),t.mad(sc,.11)); nr=t.bump(t.M('ADD',t.mad(n2,.5),t.mad(sc,-.5)),.00003,.45)
    c=t.mix(t.mad(film,.42),SILVER,(.70,.62,.49)); cv=t.M('MULTIPLY',crev,t.ramp(n1,.25,.6,.55,1.),clamp=True); c=t.mix(cv,c,TARN); r=t.M('ADD',r,t.mad(cv,.32))
    br=t.ramp(t.M('ADD',wear,t.M('ADD',t.mad(n1,.75),t.mad(n2,.35))),1.02,1.16); c=t.mix(br,c,BRASS); r=t.M('ADD',r,t.mad(br,.10))
    t.set(Base_Color=c,Roughness=r,Metallic=1.,Normal=nr,Anisotropic=0.)
    return t.m
def _water():
    t=_NT('LOOK_water_盖'); g=t.n('BsdfGlass'); g.inputs['IOR'].default_value=1.333; g.inputs['Roughness'].default_value=0; tr=t.n('BsdfTransparent'); mx=t.n('MixShader'); t.put(mx.inputs[0],t.n('LightPath').outputs['Is Shadow Ray']); t.put(mx.inputs[1],g.outputs[0]); t.put(mx.inputs[2],tr.outputs[0]); t.put(t.out.inputs[0],mx.outputs[0]); return t.m

def _dent(u,s):
    """render script"""
    a=u*PI2; d=.00007*np.sin(3*a+s*34+1)+.00005*np.sin(5*a-s*61+2)+.000035*np.sin(9*a+s*95)+.00003*np.sin(2*a+s*140)
    for uu,ss,r,h in((.765,.052,.0085,.00042),(.70,.118,.013,.00030),(.17,.040,.010,.0005),(.43,.090,.016,.0004),(.93,.026,.007,.0004)): x=((u-uu+.5)%1-.5)*PI2*.12; d=d-h*np.exp(-(x*x+(s-ss)**2)/(r*r))
    return d
def _drops(name,P,N,D,R,mat,parent,fl=.55,el=None,seed=5):
    """render script"""
    rn=np.random.default_rng(seed); n=len(P); T=np.cross(N,D); T/=np.linalg.norm(T,axis=1)[:,None]+1e-12; D=np.cross(T,N); sg=9; ph=np.array([1.62,1.12,.58]); a=np.arange(sg)/sg*PI2; el=np.ones(n) if el is None else el
    lx=(np.sin(ph)[:,None]*np.cos(a)).ravel(); ly=(np.sin(ph)[:,None]*np.sin(a)).ravel(); lz=np.repeat(np.cos(ph),sg); lx,ly,lz=np.append(lx,0),np.append(ly,0),np.append(lz,1.); m=len(lx); j=1+rn.normal(0,.06,(n,1))*np.sin(2*np.arctan2(ly,lx)[None]+rn.uniform(0,6,(n,1)))
    X=lx[None]*R[:,None]*j; Y=ly[None]*R[:,None]*el[:,None]*j*(1-.22*(el[:,None]-1)*(ly[None]<0)); Z=lz[None]*R[:,None]*fl*(1+.25*(el[:,None]-1)*ly[None]); vs=(P[:,None]+X[...,None]*T[:,None]+Y[...,None]*D[:,None]+Z[...,None]*N[:,None]).reshape(-1,3)
    f,_=_grid(3,sg); cap=np.array([[2*sg+i,2*sg+(i+1)%sg,m-1,m-1] for i in range(sg)]); f=np.concatenate([f,cap]); fs=(f[None]+(np.arange(n)*m)[:,None,None]).reshape(-1,4)
    if np.dot(np.cross(T[0],D[0]),N[0])<0: fs=np.where((fs[:,2]==fs[:,3])[:,None],fs[:,[1,0,2,2]],fs[:,::-1])
    return _mesh(name,vs,fs,mat,parent)
def _lid(par,mist,rn):
    seg=320; r,z,v,LEN=dome_prof(); s=v*LEN; u=np.arange(seg)/seg; a=u*PI2; tr,tz=np.gradient(r),np.gradient(z); q=np.hypot(tr,tz); nr,nz=tz/q,-tr/q
    dn=_dent(u[None],s[:,None]); dn=dn*np.clip(s/.008,0,1)[:,None]; ov=1+.0012*np.cos(2*a+.7)
    def sheet(rr,zz,off): R=(rr[:,None]+nr[:,None]*off+nr[:,None]*dn)*ov[None]; return np.stack([R*np.cos(a),R*np.sin(a),zz[:,None]+nz[:,None]*(off+dn)],-1)
    A=sheet(r,z,0); B=sheet(r,z,-TH); f,c=_grid(len(r),seg); n1=t1=np.linspace(0,1,len(r)); wear=np.repeat(.10*np.clip(1-s/.006,0,1),seg); crev=np.repeat(np.clip(1-s/.0035,0,1)*.8+.75*np.clip((v-.905)/.03,0,1),seg)
    _mesh('餐盖外壁',A.reshape(-1,3),f,_silver('out',mist),par,np.stack([c[...,1]/seg,v[c[...,0]]],-1),dict(wear=wear,crev=crev))
    f2,c2=_grid(len(r),seg,flip=True); inn=_mesh('餐盖内壁',B.reshape(-1,3),f2,_silver('in',mist),par,np.stack([c2[...,1]/seg,v[c2[...,0]]],-1),dict(wear=wear*0,crev=np.repeat(.55*np.clip(1-s/.004,0,1),seg)))

    th=np.radians(np.linspace(118,-162,26)); br,bz=RC+RB*np.cos(th),RB+RB*np.sin(th); br=np.concatenate([[r[0]-.00005],br,[r[0]-TH]]); bz=np.concatenate([[z[0]+.0003],bz,[z[0]+.0002]]); w=np.clip(.18+.50*np.exp(-((th+.35)/.75)**2),0,1); w=np.concatenate([[0],w,[0]]); cr=np.concatenate([[1],np.clip((th-1.35)/.6,0,1)*.9,[.8]])
    k=np.arange(seg); nick=1-.05*np.exp(-((k-243)/1.6)**2)-.04*np.exp(-((k-61)/1.3)**2); R=(RC+(br[:,None]-RC)*nick)*ov; Z=RB+(bz[:,None]-RB)*nick; f3,c3=_grid(len(br),seg,flip=True); _mesh('餐盖卷边',np.stack([R*np.cos(a),R*np.sin(a),Z],-1).reshape(-1,3),f3,CAST,par,None,dict(wear=np.repeat(w,seg),crev=np.repeat(cr,seg)))

    zt=z[-1]; K=[(.0001,-.0012),(.0138,-.0012),(.0148,-.0008),(.0151,.0002),(.0147,.0012),(.0136,.0018),(.0120,.0021),(.0118,.0021),(.0100,.0030),(.0072,.0048),(.0052,.0075),(.0047,.0100),(.0052,.0118),(.0068,.0126),(.0072,.0134),(.0068,.0142),(.0060,.0148),(.0074,.0162),(.0100,.0186),(.0119,.0218),(.0124,.0248),(.0117,.0278),(.0097,.0304),(.0068,.0322),(.0050,.0328),(.0045,.0334),(.0047,.0342),(.0043,.0354),(.0027,.0363),(.0001,.0366)]
    kb=_lathe('盖钮',_spline(K,6),CAST,par,112,.004,2,lambda r_,z_:(.42 if r_>.0112 and z_>.018 else 0)+(.34 if z_>.0345 else 0)+(.36*(r_>.0143)),lambda r_,z_:.95*math.exp(-((z_-.0036)/.0022)**2)*(r_<.0135)+.7*math.exp(-((z_-.0120)/.0009)**2)+.7*math.exp(-((z_-.0148)/.0009)**2)+.75*math.exp(-((z_-.0330)/.0007)**2)); kb.location.z=zt-.0002
    zi=zt-TH; _lathe('垫片',_spline([(.0001,-.0011),(.0090,-.0011),(.0096,-.0008),(.0097,-.0002),(.0092,.0006)],3)[::1],CAST,par,48).location.z=zi
    hx=lambda z_,a_:1-.075*np.clip((z_+.0052)/.0008,0,1)*(1-np.abs(np.cos(3*a_)))**1.0; _lathe('螺母',_spline([(.0001,-.0092),(.0026,-.0088),(.0043,-.0074),(.0049,-.0056),(.0064,-.0051),(.0066,-.0046),(.0066,-.0011)],4),CAST,par,72,fr=hx,crev=lambda r_,z_:.8*(z_>-.0018)).location.z=zi

    W=_water(); rr=np.interp
    def scatter(n,vmin,vmax,rad,inner,nm,pw=1,seed=3):
        R_=np.random.default_rng(seed); q=vmin+(vmax-vmin)*R_.random(n)**pw; U=R_.random(n); keep=R_.random(n)<np.interp(q,v,r)/WALL*.9+.1; q,U=q[keep],U[keep]
        if inner:
            ok=np.ones(len(q),bool)
            for i,(tu,tv) in enumerate(TRK): ok&=~((np.abs(U-tu-_wig(q,i))<.0045)&(q<tv))
            q,U=q[ok],U[ok]; q=np.append(q,[max(.03,tv*.18+.02*(i%4)) for i,(tu,tv) in enumerate(TRK)]); U=np.append(U,[tu+_wig(q[-14+i],i) for i,(tu,tv) in enumerate(TRK)])
        rad_=rad(R_,len(q)); el=1+np.clip(rad_/.0016,0,1)*np.interp(q,[0,.45,.8],[.75,.35,0])
        if inner: rad_[-14:]=R_.uniform(.0016,.0023,14); el[-14:]=1.9
        an=U*PI2; rq,zq=rr(q,v,r),rr(q,v,z); n_r,n_z=rr(q,v,nr),rr(q,v,nz); d=_dent(U,q*LEN)*np.clip(q*LEN/.008,0,1); sg=-1 if inner else 1; off=(-TH if inner else 0)+d; e=np.stack([np.cos(an),np.sin(an),an*0],1); ez=np.array([[0,0,1.]]); N=e*n_r[:,None]+ez*n_z[:,None]; Tn=-(e*(-n_z)[:,None]+ez*n_r[:,None]); P=(e*rq[:,None]+ez*zq[:,None])*np.array([1,1,1]); P[:,:2]*=(1+.0012*np.cos(2*an+.7))[:,None]; P=P+N*off[:,None]
        return _drops(nm,P,N*sg,Tn,rad_,W,par,.5,el,seed)
    if mist>0:
        o=scatter(int(4200*mist),.03,.93,lambda R_,n:np.clip(R_.lognormal(math.log(.00062),.55,n),.00022,.0024),True,'盖内水珠'); o.visible_shadow=False
        o=scatter(int(420*mist),.02,.42,lambda R_,n:np.clip(R_.lognormal(math.log(.00038),.5,n),.00015,.0014),False,'盖外水珠',2.2,8); o.visible_shadow=False
def _tray(root):
    seg=360; t=np.arange(seg)/seg*PI2; E=np.stack([WA*np.cos(t),WB*np.sin(t)],1); nn=np.stack([np.cos(t)/WA,np.sin(t)/WB],1); nn/=np.linalg.norm(nn,axis=1)[:,None]
    P=_spline([(-.004,ZW),(-.004,ZW),(.0,ZW+.0003),(.0042,ZW+.0024),(.0068,ZW+.0068),(.0090,ZW+.0098),(.0120,ZW+.0112),(.0250,ZW+.0147),(.0372,ZW+.0168),(.0398,ZW+.0170),(.0405,ZW+.0163),(.0400,ZW+.0155),(.0372,ZW+.0153),(.0250,ZW+.0132),(.0122,ZW+.0097),(.0098,ZW+.0082),(.0080,ZW+.0058),(.0052,ZW+.0008),(.0010,ZW-.0011),(-.0070,ZW-.0014),(-.0088,ZW-.0022),(-.0096,.0002),(-.0106,0),(-.0118,.0003),(-.0126,ZW-.0022),(-.0150,ZW-.0014),(-.0150,ZW-.0014)],4); k=np.linspace(.0,1,22)[:-1]
    rows=[np.concatenate([(E-nn*.004)*max(q,.002),np.full((seg,1),ZW)],1) for q in k]+[np.concatenate([E+nn*d,np.full((seg,1),h)],1) for d,h in P]+[np.concatenate([(E-nn*.015)*q,np.full((seg,1),ZW-.0014)],1) for q in(.6,.002)]
    X=np.array(rows); n0=len(k); d=np.concatenate([np.full(n0,-.02),P[:,0],[-.02,-.02]]); h=X[:,0,2]; top=np.concatenate([np.ones(n0+np.argmax(P[:,0])),np.zeros(len(X)-n0-np.argmax(P[:,0]))])
    X[...,2]+=top[:,None]*.00006*np.sin(X[...,0]*47+1)*np.sin(X[...,1]*61)*(np.hypot(X[...,0],X[...,1])<.12); f,c=_grid(len(X),seg,flip=True); xy=X.reshape(-1,3)[f][...,:2]; uv=np.stack([xy[...,0]/.480+.5,xy[...,1]/.360+.5],-1)
    wear=np.repeat(np.exp(-((d-.0398)/.0016)**2)*.45+.62*np.exp(-((h-.0002)/.0005)**2),seg); crev=np.repeat(top*(.72*np.exp(-((d-.0355)/.0011)**2)+.30*np.exp(-((d-.0055)/.0022)**2)),seg); tr=_mesh('椭圆银盘',X.reshape(-1,3),f,_silver('tray'),root,uv,dict(wear=wear,crev=crev))

    q=np.linspace(0,PI2,20001); C=np.stack([WA*np.cos(q),WB*np.sin(q)],1); m=np.stack([np.cos(q)/WA,np.sin(q)/WB],1); m/=np.linalg.norm(m,axis=1)[:,None]; C=C+m*.0381; s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]); n=int(s[-1]/.00325); at=(np.arange(n)+.5)/n*s[-1]; cx,cy=np.interp(at,s,C[:,0]),np.interp(at,s,C[:,1]); R_=np.random.default_rng(4); sg=12; ph=np.array([2.0,1.57,1.2,.8,.4]); a=np.arange(sg)/sg*PI2
    L=np.stack([np.outer(np.sin(ph),np.cos(a)).ravel(),np.outer(np.sin(ph),np.sin(a)).ravel(),np.repeat(np.cos(ph),sg)],1); L=np.append(L,[[0,0,1]],0); M=len(L); sz=.00154*(1+R_.normal(0,.025,n)); flat=np.where(R_.random(n)<.12,R_.uniform(.75,.95,n),1.); vs=(L[None]*sz[:,None,None]*np.stack([np.ones(n),np.ones(n),flat],1)[:,None]+np.stack([cx,cy,np.full(n,ZW+.0174)],1)[:,None]).reshape(-1,3); g,_=_grid(5,sg); g=np.concatenate([g,[[4*sg+i,4*sg+(i+1)%sg,M-1,M-1] for i in range(sg)]]); fs=(g[None]+(np.arange(n)*M)[:,None,None]).reshape(-1,4)
    lz=np.tile(L[:,2],n); _mesh('珠边',vs,fs,CAST,root,None,dict(wear=np.clip(lz-.25,0,1)*np.repeat(.28+.3*R_.random(n),M),crev=np.clip(.35-lz,0,.6)*1.5)); return tr
def _blob(name,x,y,z,r,h,mat,par,seed,sx=1,rot=0,arc=None):
    """render script"""
    rn=np.random.default_rng(seed); sg=64; a=np.arange(sg)/sg*PI2; R=1+sum(rn.normal(0,.10/k)*np.sin(k*a+rn.uniform(0,6)) for k in range(2,7)); k=np.array([1.,.985,.95,.88,.75,.5,.25,.02]); H=np.array([-.02,.30,.56,.80,.96,1,1,1]); X=(k[:,None]*R)*np.cos(a)*r*sx; Y=(k[:,None]*R)*np.sin(a)*r
    if arc: t=X/arc; X,Y=(arc+Y)*np.cos(t+rot),(arc+Y)*np.sin(t+rot); x=y=0
    else: X,Y=X*math.cos(rot)-Y*math.sin(rot),X*math.sin(rot)+Y*math.cos(rot)
    f,_=_grid(len(k),sg,flip=bool(arc)); return _mesh(name,np.stack([X+x,Y+y,np.repeat(H[:,None]*h,sg,1)+z],-1).reshape(-1,3),f,mat,par,attr=dict(thin=np.repeat(1-H,sg)))
def _shaker(name,root,loc,holes,grain,seed):
    """render script"""
    e=_empty(name,root,loc); rn=np.random.default_rng(seed); B=[(.0001,.0010),(.0118,.0010),(.0132,.0002),(.0142,0),(.0149,.0005),(.0150,.0013),(.0143,.0022),(.0122,.0030),(.0095,.0042),(.0074,.0062),(.0068,.0080),(.0075,.0092),(.0077,.0100),(.0073,.0108),(.0082,.0126),(.0112,.0172),(.0134,.0228),(.0141,.0285),(.0137,.0340),(.0122,.0392),(.0108,.0424),(.0103,.0440),(.0109,.0447),(.0112,.0455),(.0109,.0462),(.0104,.0465),(.0104,.0465),(.0100,.0466),(.0100,.0466),(.0100,.0469),(.0100,.0469),(.0107,.0471),(.0111,.0476),(.0112,.0500),(.0110,.0512),(.0104,.0520),(.0101,.0528),(.0098,.0546),(.0089,.0572),(.0072,.0596),(.0048,.0611),(.0022,.0618),(.0001,.0620)]
    g=lambda z0,w:(lambda z:math.exp(-((z-z0)/w)**2)); G=[g(.0044,.0012),g(.0110,.0008),g(.0089,.0005),g(.0440,.0005),g(.0467,.0004),g(.0520,.0006)]; S=_spline(B,5); kn=lambda z_,a_:1+.016*np.exp(-((z_-.0488)/.0011)**4)*np.sign(np.sin(48*a_))*np.abs(np.sin(48*a_))**.5
    _lathe(name+'_银',S,CAST,e,192,.002,seed,lambda r,z:.36*(r>.0143)+.24*(z>.0605)+.24*(r>.0135 and z>.02),lambda r,z:min(1,.95*sum(q(z) for q in G)),fr=kn); D=_NT('LOOK_孔'); D.set(Base_Color=(.004,.004,.004),Roughness=.9)
    P=[(0,0)] if holes%2 else []; m=holes-len(P); P+=[(.0052,PI2*i/m+seed) for i in range(m)]; top=S[np.argmax(S[:,1]>.0525):]; o=np.argsort(top[:,0]); zr=lambda r:float(np.interp(r,top[o,0],top[o,1]))
    for i,(r,a) in enumerate(P):
        r=r+rn.normal(0,.0001); a+=rn.normal(0,.03); d=.00055; sl=(zr(r+d)-zr(max(0,r-d)))/(2*d if r>d else d) if r else 0; N=V((-sl*math.cos(a),-sl*math.sin(a),1)).normalized(); c=V((r*math.cos(a),r*math.sin(a),zr(r)))
        for nm,pr,mt in(('孔',[(.0001,.00004),(.00082,.00004)],D.m),('孔口',[(.00120,-.00006),(.00108,.00006),(.00094,.00009),(.00082,.00003),(.00078,-.0002)],CAST)): q=_lathe(nm,pr[::1] if nm=='孔' else pr[::-1][::-1],mt,e,24); q.matrix_basis=Matrix.Translation(c)@N.to_track_quat('Z','Y').to_matrix().to_4x4()

    n=70; vs=[]; fs=[]; cube=np.array([(x,y,z) for x in(-1,1) for y in(-1,1) for z in(-1,1)],float); cf=np.array([(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)])
    for i in range(n):
        s=rn.uniform(.00010,.00024)*(1 if grain=='salt' else 1.25); a=rn.uniform(0,PI2); on=i<46; r=min(.0085,abs(rn.normal(0,.0045))) if on else .0155+rn.exponential(.007); zz=zr(r) if on else 0.; ax=rn.normal(size=3); ax/=np.linalg.norm(ax); R=np.array(Matrix.Rotation(rn.uniform(0,6) if grain!='salt' else rn.normal(0,.5),3,V(ax))); q=cube*np.array([1,rn.uniform(.7,1),rn.uniform(.5,1)])
        if grain!='salt': q=q*rn.uniform(.45,1.25,(8,1))
        vs.append(q@R.T*s+np.array([r*math.cos(a),r*math.sin(a),zz+s*.7])); fs.append(cf+8*i)
    t=_NT('LOOK_'+grain)
    if grain=='salt': t.set(Base_Color=(.92,.92,.90),Roughness=.22,Subsurface_Weight=.4,Subsurface_Scale=.0003,Transmission_Weight=.35)
    else: t.set(Base_Color=t.mix(t.ramp(t.noise(1500,2),.4,.6),(.035,.022,.014),(.33,.24,.14)),Roughness=.8)
    _mesh(name+'_粒',np.concatenate(vs),np.concatenate(fs),t.m,e,smooth=False); return e
def _napkin(root,ang=-47,out=.050):
    """render script"""
    e=_empty('cloche_napkin',root); t=_NT('LOOK_亚麻'); h=t.img('cloche_linen.jpg',(21,21))[0]; n1=t.noise(30,4); st_=t.ramp(t.noise(55,5,.6,.5),.66,.74); hem=t.attr('hem'); c=t.mix(t.ramp(n1,.3,.7),(.80,.775,.72),(.71,.68,.615)); c=t.mix(t.mad(h,-.30,.30),c,(.42,.38,.31)); c=t.mix(t.mad(st_,.30),c,(.52,.36,.18)); t.set(Base_Color=c,Roughness=.86,Sheen_Weight=.35,Sheen_Roughness=.4,Subsurface_Weight=.12,Subsurface_Scale=.0015,Normal=t.bump(t.noise(9,3),.004,.25,t.bump(h,.00016,.8)))
    n=62; L=.205; g=np.linspace(0,1,n)**.75; dv=np.array([math.cos(math.radians(ang)),math.sin(math.radians(ang))]); T_=math.atan2(dv[1]/WB,dv[0]/WA); reach=1/math.sqrt((dv[0]/(WA+.041))**2+(dv[1]/(WB+.041))**2)+out; rn=np.random.default_rng(12)
    ca,sa=math.cos(math.radians(ang-180+45)),math.sin(math.radians(ang-180+45)); q=(1-g)[::-1]; ex=-np.sort(-q)[::-1]
    for k in range(4):
        s=np.sort(1-g); X,Y=np.meshgrid(s*L,s*L); sh=rn.normal(0,.0011,2)+np.array([.0009,.0006])*k; wx=X+sh[0]+.0007*np.sin(Y*70+k*2); wy=Y+sh[1]+.0008*np.sin(X*58+k); w=np.stack([wx*ca-wy*sa,wx*sa+wy*ca],-1)+dv*reach; el=np.sqrt((w[...,0]/(WA+.030))**2+(w[...,1]/(WB+.030))**2); fr=np.clip((el-1)/.24,0,1)
        edge=np.minimum(X,Y); th=.00042; hemb=np.exp(-((edge-.0042)/.0004)**2); z=-.0024+.00056*k+fr**2*(.0052+.0016*k)+fr*.0011*np.sin(X*95+Y*40+k*.7)+fr*.0007*np.sin(Y*120-X*33); rd=np.sqrt(np.clip(1-(1-np.clip(edge/.0004,0,1))**2,0,1)); fat=1+.55*(edge<.0042)*(k in(0,3))
        up=np.concatenate([w,(z+th/2*rd*fat-.00012*hemb)[...,None]],-1).reshape(-1,3); dn=np.concatenate([w,(z-th/2*rd)[...,None]],-1).reshape(-1,3); f,c_=_grid(n,n,False); uv=np.stack([X,Y],-1).reshape(-1,2)/L; fs=np.concatenate([f,f[:,::-1]+n*n]); o=_mesh('餐巾层%d'%k,np.concatenate([up,dn]),fs,t.m,e,np.concatenate([uv[f],uv[f[:,::-1]]]))
    return e
def build(mist=1.,napkin=True,shakers=True,sauce=True,pivot=90,name='cloche'):
    global CAST
    rn=random.Random(7); root=_empty(name); CAST=_silver('cast'); g=math.radians(pivot)
    hinge=_empty('cloche_hinge',root,(RC*math.cos(g),RC*math.sin(g),ZW+RB)); hinge.rotation_euler.z=g-math.pi/2; lid=_empty('cloche_lid',hinge); body=_empty('cloche_body',lid,(0,-RC,-RB)); body.rotation_euler.z=-(g-math.pi/2); _lid(body,mist,rn); tray=_tray(root)
    if mist>0:
        W=_water()
        for i,(a,s) in enumerate(((4.3,17),(4.62,9),(4.95,22),(5.5,11),(.4,8),(1.2,15),(2.3,12),(3.2,19),(3.8,7))): _blob('水圈',0,0,ZW,.0014+.0005*(i%3),.00045,W,root,40+i,s*.62,a,RC-.0006).visible_shadow=False
    if sauce:
        t=_NT('LOOK_酱汁'); th=t.attr('thin'); t.set(Base_Color=t.mix(t.ramp(th,.1,1),(.040,.010,.0035),(.20,.065,.015)),Roughness=t.mad(t.noise(300,3),.14,.06),Coat_Weight=.6,Coat_Roughness=.05,Subsurface_Weight=.15,Subsurface_Scale=.001)
        for i,(x,y,r,h,sx,ro) in enumerate(((.081,-.1325,.0042,.0011,1.15,.4),(.0915,-.1262,.0017,.0006,1,0),(.0985,-.1285,.0009,.0004,1,0),(.0700,-.1372,.0012,.0005,1.7,.9),(-.152,-.058,.0031,.0009,1.3,2.),(-.1605,-.0510,.0011,.0004,1,0),(-.030,-.1465,.0022,.0007,2.6,-.12))): _blob('酱汁',x,y,ZW-.00005 if (x/WA)**2+(y/WB)**2<.93 else ZW,r,h,t.m,root,i,sx,ro)
    for k,v in(('lid',lid),('hinge',hinge),('tray',tray)): root[k]=v
    if shakers: root['salt']=_shaker('shaker_salt',root,(.1655,-.026,ZW),7,'salt',1); root['pepper']=_shaker('shaker_pepper',root,(.1715,.012,ZW),3,'pepper',2)
    if napkin: root['napkin']=_napkin(root)
    return root
def _fcs(o):
    a=o.animation_data and o.animation_data.action
    return [fc for ly in a.layers for st in ly.strips for b in st.channelbags for fc in b.fcurves] if a else []
def lift(root,f0,f1,angle,settle=48,stick=3):
    """render script"""
    lid=root['lid']; a0=-math.degrees(lid.rotation_euler.x); D=angle-a0; n=f1-f0; sub=8; dt=1/30/sub; T=max(.2,(n-stick)/30); w=2*math.pi*max(.9,1.55/T); z=.62; lag=min(.45*T,2*z/w); x=v=0.; out=[a0]
    for i in range((n+settle)*sub):
        t=(i+1)*dt-stick/30; u=min(1,max(0,t/max(.1,T-lag*.55))); u=u**1.12; c=u**3*(10-15*u+6*u*u); v+=(w*w*(c-x)-2*z*w*v)*dt; x+=v*dt
        if (i+1)%sub==0: out.append(a0+D*x)
    brk=f0+stick; s=1 if D>0 else -1; big=max(1,abs(D))
    for i,a in enumerate(out):
        t=i/30; pre=0
        if a0<.5: q=i-stick; pre=(.20*max(0,min(1,i/stick))**2 if q<=0 else .20*math.exp(-q/3.)+.16*math.exp(-q/4.)*math.sin(q*1.9))*s*min(1,big/6)
        th=max(0,a+pre+.018*math.sin(t*9.1)*math.sin(t*2.3+1)*min(1,abs(a-a0)/3)); rt=math.radians(th); lid.rotation_euler=(-rt,.022*rt*math.sin(t*2.1+.6),.010*rt*math.sin(t*1.6)); lid.keyframe_insert('rotation_euler',frame=f0+i); out[i]=th
    for fc in _fcs(lid):
        for k in fc.keyframe_points: k.interpolation='LINEAR'
    sp=np.abs(np.diff(out)); r=dict(脱开=brk,最快=f0+int(sp.argmax()),到位=f1,最大角=round(max(out),2)); print('餐盖 lift',r); return r
if __name__=='__main__' and bpy is None: make_tex()
