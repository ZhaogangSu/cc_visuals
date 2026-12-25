"""render script"""
import sys,os,math
try: import bpy
except ImportError: bpy=None
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));CL=os.path.dirname(HERE);OUT=os.path.join(CL,'sets','props','window_s16.blend')
S_='/tmp/claude-0/s/699048791991/scratchpad';WK=S_+'/w/props_window'
ROOT=(-4.63,-1.65,0.);FPS=30.;T_CRACK=0.;T_GO=.5
rg=np.random.default_rng(2805)

_pr=np.random.default_rng(77);_P=np.concatenate([_pr.permutation(256)]*3);_G=_pr.normal(size=(256,3));_G/=np.linalg.norm(_G,axis=1)[:,None]
def pn(x,y=0.,z=0.):
    x,y,z=np.broadcast_arrays(np.asarray(x,float),y,z);i,j,k=[np.floor(a).astype(int) for a in(x,y,z)];f,g,h=x-i,y-j,z-k;i&=255;j&=255;k&=255;r=0.
    S=lambda t:t*t*t*(t*(t*6-15)+10);u,v,w=S(f),S(g),S(h)
    for a in(0,1):
        for b in(0,1):
            for c in(0,1):
                q=_G[_P[_P[_P[i+a]+j+b]+k+c]];r=r+(u if a else 1-u)*(v if b else 1-v)*(w if c else 1-w)*(q[...,0]*(f-a)+q[...,1]*(g-b)+q[...,2]*(h-c))
    return r*1.5
def fbm(x,y=0.,z=0.,o=4,g=.5):
    r=0;a=1
    for i in range(o):r=r+a*pn(np.asarray(x)*2**i+i*17.3,np.asarray(y)*2**i,np.asarray(z)*2**i);a*=g
    return r
def ss(a,b,x):t=np.clip((np.asarray(x,float)-a)/(b-a),0,1);return t*t*(3-2*t)

PW,PH=.80,.62
def textures():
    from PIL import Image,ImageDraw
    from scipy.ndimage import gaussian_filter as gf
    os.makedirs(WK,exist_ok=True);W,H=3600,2790;px=W/PW
    for n in range(2):
        r=np.random.default_rng(900+n);im=Image.new('L',(W,H),0);dr=ImageDraw.Draw(im)
        prof=lambda u:.020+.17*math.exp(-u/.10)*(1.0 if n==0 else .7)+.20*math.exp(-(PW-u)/.085)*(.6 if n==0 else 1.)
        def fern(x,y,a,L,lv,cu):
            st=.0011;k=int(L/st);sd=1
            for i in range(k):
                f=1-i/k;a+=cu*st+r.normal(0,.035);x2=x+math.cos(a)*st;y2=y+math.sin(a)*st
                lim=prof(min(max(x2,0),PW))*1.25
                if y2>lim and r.random()<.25:return
                dr.line([(x*px,H-y*px),(x2*px,H-y2*px)],fill=int(255*min(1,.35+.65*f)*(1-.14*lv)),width=max(1,int((3-lv)*1.6*f+1)));x,y=x2,y2
                if lv<3 and i%max(2,int(3.2-lv))==0 and i>2:
                    sd=-sd;ll=L*(.42 if lv==0 else .34)*(f**.7)*r.uniform(.6,1.1)
                    if ll>.0022:fern(x,y,a+sd*r.uniform(.75,1.05),ll,lv+1,cu*.5*sd)
        for i in range(150):
            e=r.random()
            if e<.55:u=r.random()*PW;fern(u,-.002,math.pi/2+r.normal(0,.5),prof(u)*r.uniform(.5,1.25),0,r.normal(0,7))
            elif e<.78:v=r.random()**1.6*.30;fern(-.002,v,r.normal(.35,.45),.12*math.exp(-v/.16)*r.uniform(.5,1.3)+.012,0,r.normal(0,8))
            else:v=r.random()**1.6*.34;fern(PW+.002,v,math.pi-r.normal(.35,.45),.12*math.exp(-v/.17)*r.uniform(.5,1.3)+.012,0,r.normal(0,8))
        F=np.asarray(im,float)/255;yy,xx=np.mgrid[0:H,0:W];U=xx/px;V=(H-1-yy)/px;del yy,xx
        PR=np.vectorize(prof)(np.linspace(0,PW,W))[None];sm=lambda s:gf(r.normal(size=(H,W)).astype('f'),s)*s*3.5
        g1=sm(2.2);g2=sm(14);g3=sm(70);edge=np.minimum(np.minimum(U,PW-U)*1.4,V)
        rime=ss(.0,.9,g1*.5+g2*.35+(1-V/(PR*.42))*1.15)*ss(1.05,.55,V/PR)+ss(.012,.002,edge+g2*.0018)*.9
        body=ss(-.4,.8,g2*.5+g3*.4+(1-V/PR)*1.1)*.30
        frost=np.clip(F*.9+rime*.75+body*(.4+.6*(F>0)),0,1)

        fog=ss(1.0,.12,(V-PR)/(.30+.025*g3.clip(-1,1)))*(.52+.05*g3+.09*g2+.05*g1)*ss(.15,.75,V/PR)
        D=[];nr=9
        cell={}
        for i in range(5200):
            R=min(.0030,.00042+r.gamma(1.6,.00042));u,v=r.uniform(.006,PW-.006),r.uniform(.02,.60);pz=(v-prof(u))/.25
            if pz<.0 or r.random()<ss(.35,1.25,pz) or len(D)>1150:continue
            c=(int(u/.007),int(v/.007));ok=all(math.hypot(u-a,v-b)>R+q+.0002 for i_ in(-1,0,1) for j_ in(-1,0,1) for a,b,q in cell.get((c[0]+i_,c[1]+j_),()))
            if ok:cell.setdefault(c,[]).append((u,v,R));D.append((u,v,R))
        mk=Image.new('L',(W,H),0);dm=ImageDraw.Draw(mk)
        for u,v,R in D:q=(R*1.28+.0002)*px;dm.ellipse([u*px-q,H-v*px-q*1.05,u*px+q,H-v*px+q*1.05],fill=255)
        RUN=[]
        for i in range(nr):
            u=r.uniform(.05,PW-.05);v=prof(u)+r.uniform(.10,.27);w=r.uniform(.0014,.0026);p=[(u,v)]
            while v>prof(u)*.95:v-=.0015;u+=r.normal(0,.00028);p.append((u,v))
            for a,b in zip(p,p[1:]):dm.line([(a[0]*px,H-a[1]*px),(b[0]*px,H-b[1]*px)],fill=235,width=int(w*2*px))
            RUN.append((p[-1][0],p[-1][1]+.002,w*1.35));D=[d for d in D if min(abs(d[0]-q[0])+.4*abs(d[1]-q[1]) for q in p[::4])>w*2.2]+[RUN[-1]]
        fog=np.clip(fog,0,1)*(1-gf(np.asarray(mk,float)/255,1.2))
        hgt=np.clip(.55*gf(frost,1.5)+.45*gf(F,.7)+.12*g1*frost,0,1)
        Image.fromarray((np.stack([frost,fog,hgt],-1)*255).astype('u1')).save(f'{WK}/frost{n}.jpg',quality=70,subsampling=0);np.save(f'{WK}/drops{n}.npy',np.array(D));print('drops',len(D),'frost',frost.mean(),'fog',fog.mean())

    r=np.random.default_rng(41);N=1800;S=.13;pxm=N/S;y,x=np.mgrid[0:N,0:N]/pxm;A=np.zeros((N,N))
    n1=gf(r.normal(size=(N,N)),90)*90*3.5;n2=gf(r.normal(size=(N,N)),9)*9*3.5
    for cx,cy,an,pr_ in((.030,.050,.32,.8),(.052,.036,.10,1.),(.076,.037,-.08,.9),(.097,.055,-.30,.55),(.050,.098,.15,.45)):
        dx,dy=x-cx,y-cy;u=dx*math.cos(an)+dy*math.sin(an);v=-dx*math.sin(an)+dy*math.cos(an);d=np.hypot(u/.0072,v/.0102)
        rr=np.hypot(u,(v+.002)*.72)+.0006*n1+.00006*n2;rid=.5+.5*np.sin(rr*2*math.pi/.00046);m=ss(1.02,.80,d+.06*n2)*ss(-1.3,.2,n2+.6*n1+.5)
        A=np.maximum(A,m*(.25+.75*ss(.30,.62,rid))*pr_);sml=ss(1.0,.3,np.abs(u)/.0068)*(v>0)*ss(.034,.006,v)*(.5+.5*np.sin(u*2*math.pi/.0011+n1*2))*.35;A=np.maximum(A,sml*pr_)
    Image.fromarray((A.clip(0,1)*255).astype('u1')).save(f'{WK}/prints.png')

class G:
    def __init__(s,name):
        m=bpy.data.materials.new(name);m.use_nodes=True;s.mat=m;s.nt=m.node_tree;s.N=s.nt.nodes;s.L=s.nt.links;s.b=next(n for n in s.N if n.type=='BSDF_PRINCIPLED');s.out=next(n for n in s.N if n.type=='OUTPUT_MATERIAL')
    def n(s,t,**k):
        x=s.N.new('ShaderNode'+t)
        for a,b in k.items():setattr(x,a,b)
        return x
    def put(s,k,v):
        k=s.b.inputs[k] if isinstance(k,str) else k
        if hasattr(v,'is_output'):s.L.new(v,k)
        else:k.default_value=(*v,1) if k.type=='RGBA' and len(v)==3 else v
    def m(s,op,a,b=0.,c=None,cl=False):
        x=s.n('Math',operation=op,use_clamp=cl);s.put(x.inputs[0],a);s.put(x.inputs[1],b)
        if c is not None:s.put(x.inputs[2],c)
        return x.outputs[0]
    def mul(s,a,b):return s.m('MULTIPLY',a,b)
    def add(s,*a):
        r=a[0]
        for b in a[1:]:r=s.m('ADD',r,b)
        return r
    def ramp(s,v,a,b,lo=0.,hi=1.):
        x=s.n('MapRange',interpolation_type='SMOOTHSTEP');s.put(x.inputs[0],v)
        for i,q in enumerate((a,b,lo,hi)):s.put(x.inputs[i+1],q)
        return x.outputs[0]
    def mix(s,f,a,b):
        x=s.n('Mix',data_type='RGBA');s.put(x.inputs[0],f)
        for i,q in((6,a),(7,b)):s.put(x.inputs[i],q if hasattr(q,'is_output') or len(q)==4 else (*q,1))
        return x.outputs[2]
    def noise(s,v,sc,d=4,ro=.5,dist=0.):
        x=s.n('TexNoise');s.put(x.inputs['Vector'],v);x.inputs['Scale'].default_value=sc;x.inputs['Detail'].default_value=d;x.inputs['Roughness'].default_value=ro;x.inputs['Distortion'].default_value=dist;return x.outputs[0]
    def map(s,v,sc=(1,1,1),loc=(0,0,0)):
        x=s.n('Mapping');s.put(x.inputs[0],v);x.inputs['Scale'].default_value=sc;x.inputs['Location'].default_value=loc;return x.outputs[0]
    def co(s,k='Object'):return s.n('TexCoord').outputs[k]
    def xyz(s,v):x=s.n('SeparateXYZ');s.L.new(v,x.inputs[0]);return x.outputs
    def vor(s,v,sc,f='F1',o='Distance'):
        x=s.n('TexVoronoi',feature=f);s.put(x.inputs['Vector'],v);x.inputs['Scale'].default_value=sc;return x.outputs[o]
    def warp(s,v,sc,a):
        n=s.n('TexNoise');s.put(n.inputs['Vector'],v);n.inputs['Scale'].default_value=sc;q=s.n('VectorMath',operation='MULTIPLY_ADD');s.L.new(n.outputs[1],q.inputs[0]);q.inputs[1].default_value=(a,a,a);s.put(q.inputs[2],v);return q.outputs[0]
    def ao(s,d,inside=False):
        x=s.n('AmbientOcclusion',inside=inside);x.samples=4;x.inputs['Distance'].default_value=d;return x.outputs['AO']
    def bump(s,h,dist,st=1.,to='Normal',nrm=None):
        x=s.n('Bump');x.inputs['Distance'].default_value=dist;x.inputs['Strength'].default_value=st;s.put(x.inputs['Height'],h)
        if nrm is not None:s.L.new(nrm,x.inputs['Normal'])
        if to:s.L.new(x.outputs[0],s.b.inputs[to])
        return x.outputs[0]
def m_paint():
    """render script"""
    g=G('w28_paint');o=g.co();uv=g.co('UV');z=g.xyz(o)[2];big=g.noise(o,5.,4);med=g.noise(o,34.,5,.6);fin=g.noise(o,260.,3)
    edge=g.ramp(g.ao(.005,True),.92,.60);cor=g.ramp(g.ao(.030),.86,.50);a=g.ao(.009);tight=g.ramp(a,.72,.30)
    cv=g.vor(g.map(g.warp(uv,40.,.010),(230,30,1)),1.,'DISTANCE_TO_EDGE');zone=g.mul(cor,g.ramp(g.noise(g.map(o,(1,1,1),(4,2,9)),11.,4,.6),.50,.64));ck=g.mul(g.ramp(cv,.020,.004),zone)
    nick=g.mul(edge,g.mul(g.ramp(g.add(med,g.mul(fin,.12)),.655,.675),g.ramp(big,.50,.56)));c1=g.ramp(nick,.30,.36);c2=g.ramp(nick,.78,.84)
    br=g.noise(g.map(uv,(800,14,1)),1.,3,.6);sag=g.noise(g.map(uv,(60,22,1)),1.,2);tone=g.noise(o,2.3,3)
    top=g.mix(g.ramp(tone,.35,.70),(.70,.685,.635),(.655,.63,.565));top=g.mix(g.ramp(med,.45,.80,0,.10),top,(.55,.51,.42))
    col=g.mix(c1,top,(.56,.555,.47));col=g.mix(c2,col,(.44,.43,.40));col=g.mix(g.mul(ck,.5),col,(.24,.21,.165))
    dirt=g.mul(tight,g.ramp(med,.30,.62,.35,1.));col=g.mix(g.mul(dirt,.62),col,(.115,.098,.075));col=g.mix(g.mul(cor,g.ramp(med,.4,.7,.02,.16)),col,(.34,.30,.23));g.put('Base Color',col)
    g.put('Roughness',g.m('MINIMUM',g.add(.24,g.mul(med,.16),g.mul(c1,.2),g.mul(dirt,.4),g.mul(cor,.08)),.95));g.put('IOR',1.5)
    g.bump(g.add(g.mul(br,.10),g.mul(sag,.55),g.mul(g.noise(o,75.,3),.10),g.mul(c1,-.42),g.mul(c2,-.40),g.mul(ck,-.45),g.mul(dirt,.10)),.00055);return g.mat
def m_brass():
    """render script"""
    g=G('w28_brass');o=g.co();n=g.noise(o,28.,5,.65);f=g.noise(o,190.,4,.6);t=g.ramp(g.ao(.006),.62,.22,0,.75);col=g.mix(t,g.mix(n,(.78,.56,.25),(.68,.47,.19)),(.20,.125,.05));g.put('Base Color',col);g.put('Metallic',1.)
    sm=g.noise(o,70.,4,.7,1.2);sc=g.ramp(g.noise(g.map(o,(700,700,30)),1.,2),.60,.72);g.put('Roughness',g.add(.09,g.mul(g.ramp(sm,.42,.70),.17),g.mul(t,.3),g.mul(sc,.07)));g.bump(g.add(g.mul(f,.3),g.mul(sc,-.25)),.00006);return g.mat
def _shadow(g,sh,tint,dens=None):
    lp=g.n('LightPath');tr=g.n('BsdfTransparent');g.put(tr.inputs[0],tint if dens is None else g.mix(dens,tint,(.42,.44,.46)));mx=g.n('MixShader');g.L.new(lp.outputs['Is Shadow Ray'],mx.inputs[0]);g.L.new(sh,mx.inputs[1]);g.L.new(tr.outputs[0],mx.inputs[2]);g.L.new(mx.outputs[0],g.out.inputs[0])
def _glassbase(name):
    g=G(name);b=g.b.inputs;b['Transmission Weight'].default_value=1;b['IOR'].default_value=1.52;b['Base Color'].default_value=(.955,.978,.962,1);b['Roughness'].default_value=0;return g
def m_glass():
    g=_glassbase('w28_glass');o=g.co();dust=g.mul(g.ramp(g.noise(o,9.,5,.65),.40,.75),.05);d=g.n('BsdfDiffuse');d.inputs[0].default_value=(.45,.42,.37,1);mx=g.n('MixShader');spk=g.mul(g.ramp(g.vor(o,310.),.14,.07),g.ramp(g.noise(o,22.,3),.52,.62));g.put(mx.inputs[0],g.add(g.mul(spk,.5),dust))
    g.L.new(g.b.outputs[0],mx.inputs[1]);g.L.new(d.outputs[0],mx.inputs[2]);_shadow(g,mx.outputs[0],(.90,.93,.91));return g.mat
def m_glass_in(i,pr):
    """render script"""
    g=_glassbase(f'w28_glass_in{i}');uv=g.co('UV');im=bpy.data.images.load(f'{WK}/frost{i}.jpg');im.colorspace_settings.name='Non-Color';t=g.n('TexImage',image=im,extension='CLIP');g.put(t.inputs[0],uv);sp=g.n('SeparateColor');g.L.new(t.outputs[0],sp.inputs[0]);fr,fo,hh=sp.outputs
    p=g.n('TexImage',image=pr,extension='CLIP');u0,v0,k=((.60,.86,.13),(.09,1.02,.13))[i];g.put(p.inputs[0],g.map(uv,(PW/k,PH/k,1),(-u0/k,-v0/k,0)));fp=p.outputs[0]
    sme=g.mul(g.ramp(g.noise(g.map(uv,(5,16,1)),1.,5,.7,1.),.50,.80),.07);g.put('Roughness',g.m('MINIMUM',g.add(g.mul(fo,.34),g.mul(fp,.22),sme),.5))
    nz=g.bump(g.add(hh,g.mul(g.noise(uv,900.,2),.12)),.0006,.9,None);ti=g.n('BsdfTranslucent');ti.inputs[0].default_value=(.86,.90,.95,1);di=g.n('BsdfPrincipled');di.inputs['Base Color'].default_value=(.80,.85,.92,1);di.inputs['Roughness'].default_value=.33;di.inputs['IOR'].default_value=1.31;di.inputs['Transmission Weight'].default_value=.35
    for q in(ti,di):g.L.new(nz,q.inputs['Normal'])
    m1=g.n('MixShader');m1.inputs[0].default_value=.45;g.L.new(di.outputs[0],m1.inputs[1]);g.L.new(ti.outputs[0],m1.inputs[2]);m2=g.n('MixShader');cov=g.m('MINIMUM',g.add(g.mul(fr,.86),g.mul(fo,.13),g.mul(fp,.05)),1.);g.put(m2.inputs[0],cov);g.L.new(g.b.outputs[0],m2.inputs[1]);g.L.new(m1.outputs[0],m2.inputs[2]);_shadow(g,m2.outputs[0],(.92,.95,.93),cov);return g.mat
def m_clear(name,ior,rough,tint,cloud=0.):
    g=G(name);b=g.b.inputs;b['Transmission Weight'].default_value=1;b['IOR'].default_value=ior;b['Roughness'].default_value=rough;b['Base Color'].default_value=(*tint,1);sh=g.b.outputs[0]
    if cloud:
        o=g.co();w=g.ramp(g.noise(o,55.,4,.6),.45,.72,0,cloud);d=g.n('SubsurfaceScattering');d.inputs['Color'].default_value=(.90,.91,.92,1);d.inputs['Scale'].default_value=.006;mx=g.n('MixShader');g.put(mx.inputs[0],w);g.L.new(sh,mx.inputs[1]);g.L.new(d.outputs[0],mx.inputs[2]);sh=mx.outputs[0];g.bump(g.noise(o,130.,3),.0007)
    _shadow(g,sh,(.86,.90,.93));return g.mat
def m_snow(name='w28_snow',big=1.,layers=False):
    """render script"""
    g=G(name);o=g.co();n1=g.noise(o,16.,5,.6);n2=g.noise(o,120.,4,.65);grain=g.noise(o,900.,2,.7);cl=g.vor(o,620.)
    cr=g.ramp(g.noise(g.map(o,(1,1,1),(3,5,1)),9.,4,.55),.47,.60);dn=g.mul(g.ramp(g.noise(o,3.2,3),.5,.75),.35)
    soot=g.mul(g.ramp(g.vor(o,260.),.13,.06),g.ramp(g.noise(o,31.,2),.56,.66));col=g.mix(g.mul(cr,.5),(.905,.925,.945),(.83,.875,.915));col=g.mix(dn,col,(.80,.79,.76));col=g.mix(g.mul(soot,.75),col,(.10,.09,.08));ice=0.
    if layers:
        at=g.n('Attribute',attribute_name='lay');ly=g.add(at.outputs['Fac'],g.mul(g.m('SUBTRACT',n1,.5),.22),g.mul(g.m('SUBTRACT',n2,.5),.12));ice=g.mul(g.ramp(ly,.13,.02),.8)
        cav=g.ramp(g.noise(o,95.,5,.7),.36,.62);col=g.mix(g.mul(g.ramp(at.outputs['Fac'],.99,.93),g.m('SUBTRACT',1.,cav)),col,(.70,.71,.72));col=g.mix(ice,col,(.80,.815,.825));cr=g.m('MAXIMUM',g.mul(cr,g.ramp(at.outputs['Fac'],.90,.985)),ice)
    g.put('Base Color',col)
    b=g.b.inputs;b['Subsurface Weight'].default_value=1;b['Subsurface Radius'].default_value=(.80,.92,1.);b['Subsurface Scale'].default_value=.0085*big
    for k,v in(('Subsurface IOR',1.31),('Subsurface Anisotropy',.35),('IOR',1.31),('Coat IOR',1.31)):
        if k in b:b[k].default_value=v
    g.put('Roughness',g.add(.62,g.mul(n2,.25)));g.put('Coat Weight',g.mul(cr,.75));g.put('Coat Roughness',g.add(.16,g.mul(n2,.40)))
    soft=g.bump(g.add(g.mul(n1,1.2),g.mul(n2,.40),g.mul(g.mul(g.add(grain,g.mul(cl,.8)),g.m('SUBTRACT',1.15,cr)),.22)),.0035*big**.5,.75)
    if layers:
        br=g.mul(g.ramp(at.outputs['Fac'],.99,.95),g.ramp(at.outputs['Fac'],.01,.05));gr=g.add(g.mul(g.vor(o,520.),.8),g.mul(g.vor(o,1300.),.45),g.mul(g.noise(o,110.,6,.8),1.8));soft=g.bump(g.mul(br,gr),.0040,1.,'Normal',soft)

    vc=g.n('TexVoronoi');g.put(vc.inputs['Vector'],o);vc.inputs['Scale'].default_value=720.;rn=g.n('VectorMath',operation='SUBTRACT');g.L.new(vc.outputs['Color'],rn.inputs[0]);rn.inputs[1].default_value=(.5,.5,.5);ge=g.n('NewGeometry');ad=g.n('VectorMath',operation='MULTIPLY_ADD');g.L.new(rn.outputs[0],ad.inputs[0]);ad.inputs[1].default_value=(1.5,1.5,1.5);g.L.new(ge.outputs['Normal'],ad.inputs[2]);nn=g.n('VectorMath',operation='NORMALIZE');g.L.new(ad.outputs[0],nn.inputs[0])
    gl=g.n('BsdfAnisotropic');gl.inputs['Roughness'].default_value=.10;gl.inputs['Color'].default_value=(.95,.97,1,1);g.L.new(nn.outputs[0],gl.inputs['Normal']);mx=g.n('MixShader');pk=g.mul(g.ramp(vc.outputs['Distance'],.36,.26),g.ramp(g.noise(o,333.,1),.60,.64,0,.16));g.put(mx.inputs[0],pk);g.L.new(g.b.outputs[0],mx.inputs[1]);g.L.new(gl.outputs[0],mx.inputs[2]);g.L.new(mx.outputs[0],g.out.inputs[0]);return g.mat
def m_stone():
    g=G('w28_stone');o=g.co();X=g.xyz(o);big=g.noise(o,2.2,5,.6);n=g.noise(o,30.,6,.7);f=g.noise(o,240.,3,.7);st=g.noise(g.map(o,(9,9,.7)),1.,4,.6);a=g.ao(.07);nz=g.xyz(g.n('NewGeometry').outputs['Normal'])[2]
    col=g.mix(g.ramp(n,.3,.7),(.40,.36,.29),(.29,.255,.20));col=g.mix(g.ramp(st,.45,.72,0,.65),col,(.115,.10,.082));soot=g.m('ADD',g.mul(g.ramp(a,.9,.45),.75),g.mul(g.ramp(nz,-.3,-.8),g.ramp(big,.38,.6,.15,.75)),cl=True);col=g.mix(soot,col,(.035,.031,.027))
    pit=g.ramp(g.vor(g.warp(o,60.,.01),95.),.22,.10);pit=g.mul(pit,g.ramp(n,.45,.6));col=g.mix(g.mul(pit,.6),col,(.08,.07,.06));wet=g.ramp(g.noise(g.map(o,(5,5,1.2),(2,1,0)),1.,3),.55,.66);col=g.mix(g.mul(wet,.45),col,(.10,.088,.072))
    fr=g.mul(g.ramp(nz,.35,.8),g.ramp(n,.42,.56,0,.8));col=g.mix(fr,col,(.80,.83,.87));g.put('Base Color',col);g.put('Roughness',g.add(.88,g.mul(wet,-.35)));g.bump(g.add(g.mul(n,1.),g.mul(f,.25),g.mul(pit,-.6)),.0035);return g.mat
def m_lead():
    g=G('w28_lead');o=g.co();n=g.noise(o,14.,5,.65);st=g.noise(g.map(o,(3,40,3)),1.,4);g.put('Base Color',g.mix(n,(.10,.105,.11),(.22,.225,.23)));g.put('Metallic',.6);g.put('Roughness',g.add(.35,g.mul(n,.35)));g.bump(g.add(n,g.mul(st,.4)),.003);return g.mat
def m_marble():
    g=G('w28_marble');o=g.co();w=g.warp(o,5.,.09);v=g.ramp(g.m('ABSOLUTE',g.m('SUBTRACT',g.noise(w,7.,6,.62),.5)),.030,.0);v2=g.ramp(g.m('ABSOLUTE',g.m('SUBTRACT',g.noise(w,19.,5,.6),.5)),.02,.0);c=g.noise(o,4.,4)
    col=g.mix(c,(.66,.645,.60),(.56,.54,.49));col=g.mix(g.mul(v,.5),col,(.24,.235,.23));col=g.mix(g.mul(v2,.22),col,(.33,.29,.23));sx=g.xyz(o);stn=g.mul(g.ramp(g.noise(o,21.,5,.7),.5,.66),g.ramp(sx[0],.09,.0,0,.55));col=g.mix(stn,col,(.30,.235,.15))
    d=g.n('VectorMath',operation='DISTANCE');g.L.new(g.map(o,(1,1,0)),d.inputs[0]);d.inputs[1].default_value=(.085,.33,0);ring=g.mul(g.ramp(g.m('ABSOLUTE',g.m('SUBTRACT',d.outputs['Value'],.034)),.0022,.0006),g.ramp(g.noise(o,40.,3),.40,.56,0,.6));col=g.mix(ring,col,(.29,.21,.13));g.put('Base Color',col)
    g.put('Roughness',g.add(.13,g.mul(g.ramp(g.noise(o,26.,5,.7,1.),.4,.7),.22),g.mul(ring,.3),g.mul(stn,.25)));b=g.b.inputs;b['Subsurface Weight'].default_value=.15;b['Subsurface Scale'].default_value=.004;g.bump(g.noise(o,90.,3),.00012);return g.mat
def m_fluff():
    g=G('w28_snow_fluff');a=g.n('BsdfDiffuse');c=g.n('BsdfTranslucent');a.inputs[0].default_value=(.90,.92,.95,1);c.inputs[0].default_value=(.90,.92,.95,1);x=g.n('MixShader');x.inputs[0].default_value=.6;g.L.new(a.outputs[0],x.inputs[1]);g.L.new(c.outputs[0],x.inputs[2])
    lw=g.n('LayerWeight');lw.inputs[0].default_value=.5;al=g.ramp(g.add(lw.outputs['Facing'],g.mul(g.noise(g.n('NewGeometry').outputs['Position'],900.,2),.5)),1.05,.35,0,.62);y=g.n('MixShader');g.put(y.inputs[0],al);g.L.new(g.n('BsdfTransparent').outputs[0],y.inputs[1]);g.L.new(x.outputs[0],y.inputs[2]);g.L.new(y.outputs[0],g.out.inputs[0]);return g.mat
def m_powder():
    g=G('w28_snow_powder');a=g.n('BsdfDiffuse');c=g.n('BsdfTranslucent');a.inputs[0].default_value=(.90,.92,.95,1);c.inputs[0].default_value=(.90,.92,.95,1);x=g.n('MixShader');x.inputs[0].default_value=.6;g.L.new(a.outputs[0],x.inputs[1]);g.L.new(c.outputs[0],x.inputs[2]);g.L.new(x.outputs[0],g.out.inputs[0]);return g.mat

MAT={};COL={}
def obj(name,V,F,mats,col,uv=None,parent=None,smooth=True,midx=None,loc=None,sharp=None):
    me=bpy.data.meshes.new(name);V=np.asarray(V,float)
    if loc is not None:V=V-np.asarray(loc)
    V=np.round(V*2.**17)/2.**17
    me.from_pydata(V.tolist(),[],[list(map(int,f)) for f in F])
    for m in(mats if isinstance(mats,(list,tuple)) else[mats]):me.materials.append(MAT[m] if isinstance(m,str) else m)
    if uv is not None and any(k in str(mats) for k in('w28_paint','glass_in')):
        l=me.uv_layers.new(name='UV');vi=np.empty(len(me.loops),int);me.loops.foreach_get('vertex_index',vi);l.data.foreach_set('uv',(np.round(np.asarray(uv,'f')*2**12)/2**12)[vi].ravel())
    if midx is not None:me.polygons.foreach_set('material_index',np.asarray(midx,int))
    me.update();me.shade_smooth()
    if sharp:me.set_sharp_from_angle(angle=math.radians(sharp))
    o=bpy.data.objects.new(name,me);COL[col].objects.link(o)
    if parent is not None:o.parent=parent
    if loc is not None:o.location=loc
    return o
def empty(name,col,loc=(0,0,0),parent=None):
    o=bpy.data.objects.new(name,None);o.empty_display_size=.1;COL[col].objects.link(o);o.location=loc;o.parent=parent;return o
class Acc:
    def __init__(s):s.V=[];s.F=[];s.U=[];s.M=[];s.n=0
    def add(s,V,F,U=None,m=0):
        V=np.asarray(V,float).reshape(-1,3);s.V.append(V);s.U.append(np.zeros((len(V),2)) if U is None else np.asarray(U,float).reshape(-1,2));s.F+=[[i+s.n for i in f] for f in F];s.M+=[m]*len(F);s.n+=len(V)
    def make(s,name,mats,col,**k):return obj(name,np.concatenate(s.V),s.F,mats,col,uv=np.concatenate(s.U),midx=s.M,**k)
def rnd(pts,r=.002,n=3):
    """render script"""
    P=[np.array(p[:2],float) for p in pts];R=[p[2] if len(p)>2 else r for p in pts];o=[]
    for i,p in enumerate(P):
        a=P[i-1]-p;b=P[(i+1)%len(P)]-p;la,lb=np.linalg.norm(a),np.linalg.norm(b);q=min(R[i],la*.45,lb*.45)
        if q<1e-5:o.append(p);continue
        A=p+a/la*q;B=p+b/lb*q
        for t in np.linspace(0,1,n+1):o.append((1-t)**2*A+2*t*(1-t)*p+t*t*B)
    return np.array(o)
def sweep(acc,prof,A,B,Uv,Vv,mit=(0,0),step=.014,wob=.00022,m=0):
    """render script"""
    A,B,Uv,Vv=[np.array(q,float) for q in(A,B,Uv,Vv)];L=np.linalg.norm(B-A);d=(B-A)/L;n=max(2,int(L/step));k=len(prof);t=np.linspace(0,1,n+1)[:,None];u,v=prof[:,0][None],prof[:,1][None]
    al=mit[0]*u*(1-t)+(L+mit[1]*u)*t;P=A+d*al[...,None]+Uv*u[...,None]+Vv*v[...,None]
    if wob:
        q=P*31.;w=np.stack([pn(q[...,0]+c*9.7+acc.n%97,q[...,1],q[...,2]) for c in range(3)],-1)+.5*np.stack([pn(q[...,0]*4+c*9.7,q[...,1]*4,q[...,2]*4) for c in range(3)],-1);P=P+w*wob
    if d@np.cross(Uv,Vv)<0:fl=1
    else:fl=0
    ar=np.sum(prof[:,0]*np.roll(prof[:,1],-1)-np.roll(prof[:,0],-1)*prof[:,1]);fl^=ar<0
    F=[]
    for i in range(n):
        for j in range(k):
            a,b,c,e=i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j;F.append([a,e,c,b] if fl else [a,b,c,e])
    c0=list(range(k));F+= [c0 if fl else c0[::-1],[n*k+i for i in(c0[::-1] if fl else c0)]]
    pr=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(prof,axis=0),axis=1))]);UV=np.stack([np.broadcast_to(pr[None],al.shape)+rg.uniform(0,9),al+rg.uniform(0,9)],-1);acc.add(P,F,UV,m)
def loop(acc,prof,y0,y1,z0,z1,**k):
    """render script"""
    X=(1,0,0)
    for a,b,u in(((0,y0,z0),(0,y1,z0),(0,0,1)),((0,y1,z0),(0,y1,z1),(0,-1,0)),((0,y1,z1),(0,y0,z1),(0,0,-1)),((0,y0,z1),(0,y0,z0),(0,1,0))):sweep(acc,prof,a,b,u,X,(1,-1),**k)
def lathe(acc,prof,o,ax=(0,0,1),n=28,m=0,sx=1.):
    """render script"""
    ax=np.array(ax,float);ax/=np.linalg.norm(ax);e=np.array([0,0,1.]) if abs(ax[2])<.9 else np.array([1.,0,0]);a=np.cross(e,ax);a/=np.linalg.norm(a);b=np.cross(ax,a);th=np.arange(n)*2*math.pi/n;P=np.array(o)+np.concatenate([[max(r,1e-5)*(math.cos(t)*a*sx+math.sin(t)*b)+ax*h for t in th] for r,h in prof]);F=[]
    for i in range(len(prof)-1):
        for j in range(n):F.append([i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j])
    k=len(prof)-1;F+=[list(range(n))[::-1],[k*n+i for i in range(n)]];acc.add(P,F,None,m)
def tube(acc,pts,r,n=16,m=0,flat=1.):
    pts=np.array(pts,float);r=np.broadcast_to(r,(len(pts),));T=np.gradient(pts,axis=0);T/=np.linalg.norm(T,axis=1)[:,None];up=np.array([0,0,1.]) if abs(T[0][2])<.8 else np.array([1.,0,0]);V=[]
    for p,t,q in zip(pts,T,r):
        a=np.cross(up,t);a/=np.linalg.norm(a);b=np.cross(t,a);up=b;V+=[p+q*(math.cos(h)*a+math.sin(h)*b*flat) for h in np.arange(n)*2*math.pi/n]
    F=[[i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j] for i in range(len(pts)-1) for j in range(n)]+[list(range(n))[::-1],[(len(pts)-1)*n+i for i in range(n)]];acc.add(V,F,None,m)
def screw(acc,p,ax,r=.0034,m=0):lathe(acc,[(r*1.02,-.001),(r,.0004),(r*.8,.0010),(r*.4,.0013),(.00001,.0014)],p,ax,14,m)
def icicle(acc,p,L,r,m=0):
    k=22;q=np.linspace(0,1,k);bx,by=rg.normal(0,.05,2);h=rg.uniform(0,9);V=np.stack([p[0]+bx*L*q**2,np.full(k,p[1])+by*L*q**2,p[2]+.012-(L+.012)*q],-1);rr=r*(1-q)**.62*(1+.10*np.sin(q*L*2*math.pi/.011+h)*(q>.08))+.0006;rr=rr+r*1.7*np.exp(-q*(L+.012)/(r*1.5))*(1+.25*pn(q*9,h));rr[-1]=.0003;tube(acc,V,rr,14,m)

GZ0,GZ1=.178,1.998
def pane(name,y0,y1,z0,z1,x,par,mat_in,seed,col='WINDOW',off=(0,0,0)):
    """render script"""
    ny,nz=int((y1-y0)/.009),int((z1-z0)/.011);y,z=np.meshgrid(np.linspace(y0,y1,ny),np.linspace(z0,z1,nz));w=lambda s:.00016*pn(y*9+s,z*2.1,s)+.00006*pn(y*24+s,z*5,s+3)+.00035*pn(y*2.3,z*1.3+s,1.)
    a=np.stack([x-.002+w(seed),y,z],-1).reshape(-1,3);b=np.stack([x+.002+w(seed+.7),y,z],-1).reshape(-1,3);n=ny*nz;V=np.concatenate([a,b]);F=[];M=[]
    for j in range(nz-1):
        for i in range(ny-1):
            q=j*ny+i;F.append([q,q+ny,q+ny+1,q+1]);M.append(0);F.append([n+q,n+q+1,n+q+ny+1,n+q+ny]);M.append(1)
    rim=[i for i in range(ny)]+[j*ny+ny-1 for j in range(1,nz)]+[(nz-1)*ny+i for i in range(ny-2,-1,-1)]+[j*ny for j in range(nz-2,0,-1)]
    for p,q in zip(rim,rim[1:]+rim[:1]):F.append([p,q,n+q,n+p]);M.append(0)
    U=np.stack([(V[:,1]-y0-.009)/PW,(V[:,2]-z0-.009)/PH],-1);r=np.random.default_rng(int(seed*10));ac=Acc();ac.add(V,F,U)
    for _ in range(7):
        c=(x+r.uniform(-.0008,.0008),r.uniform(y0+.05,y1-.05),r.uniform(z0+.1,z1-.05));s=r.uniform(.00025,.0007);th=np.linspace(0,math.pi,7);ph=np.arange(8)*math.pi/4;P=[(c[0]+s*.6*math.sin(t)*math.cos(p),c[1]+s*math.sin(t)*math.sin(p),c[2]+s*3.2*math.cos(t)) for t in th for p in ph];ac.add(P,[[i*8+j,i*8+(j+1)%8,(i+1)*8+(j+1)%8,(i+1)*8+j] for i in range(6) for j in range(8)])
    ac.M=M+[0]*(len(ac.F)-len(M));ac.V=[np.concatenate(ac.V)-np.array(off)];ac.U=[np.concatenate(ac.U)];return ac.make(name,['w28_glass',mat_in],col,parent=par)
def sash(par,name,y0,y1,z0,z1,st,bot,top,x0,x1,off,left):
    """render script"""
    a=Acc();o=np.array(off);pf=lambda w,r=.0040:rnd([(0,x0),(w,x0),(w,x1),(0,x1)],r,5)
    g=.0004
    sweep(a,pf(st),(0,y0,z0),(0,y0,z1),(0,1,0),(1,0,0));sweep(a,pf(st),(0,y1,z0),(0,y1,z1),(0,-1,0),(1,0,0))
    sweep(a,pf(bot),(0,y0+st+g,z0),(0,y1-st-g,z0),(0,0,1),(1,0,0));sweep(a,pf(top),(0,y0+st+g,z1),(0,y1-st-g,z1),(0,0,-1),(1,0,0))
    gx=(x0+x1)/2-.002;Y0,Y1,Z0,Z1=y0+st,y1-st,z0+bot,z1-top;e=.0015
    ov=[(-e,x1-.0006),(.002,x1-.0008),(.0024,x1-.0036)]+[(.0024+.0085*math.sin(t),gx+.0052+(x1-.0042-gx-.0052)*math.cos(t)) for t in np.linspace(.05,math.pi/2,8)]+[(.0116,gx+.0046),(.0116,gx+.0021),(-e,gx+.0021)]
    loop(a,np.array(ov),Y0,Y1,Z0,Z1,step=.010,wob=.00030)
    loop(a,rnd([(-e,x0+.0005),(.0008,x0+.0008),(.0112,gx-.0052),(.0118,gx-.0021),(-e,gx-.0021)],.0006,2),Y0,Y1,Z0,Z1,step=.006,wob=.0006)

    n=150
    for sx in(gx+.0026,):
        P=[];F=[];pts=[]
        for p,q,u in(((Y0,Z0),(Y1,Z0),(0,1)),((Y1,Z0),(Y1,Z1),(-1,0)),((Y1,Z1),(Y0,Z1),(0,-1)),((Y0,Z1),(Y0,Z0),(1,0))):
            t=np.linspace(0,1,n);w=.0125+.0016*np.abs(fbm(t*np.hypot(q[0]-p[0],q[1]-p[1])*42,sum(p)*7+3,0,3))+.0006;b=len(P)
            for i in range(n):
                y_=p[0]+(q[0]-p[0])*t[i];z_=p[1]+(q[1]-p[1])*t[i];P+=[(sx,y_+u[0]*.010,z_+u[1]*.010),(sx,y_+u[0]*w[i],z_+u[1]*w[i])]
            F+=[[b+2*i,b+2*i+2,b+2*i+3,b+2*i+1] for i in range(n-1)]
        a.add(P,F,np.array(P)[:,1:])
    a.V=[np.concatenate(a.V)-o];a.U=[np.concatenate(a.U)];return a.make(name,['w28_paint'],'WINDOW',parent=par,sharp=40),(Y0,Y1,Z0,Z1,gx)
def drops(par,i,Y0,Z0,x,off):
    D=np.load(f'{WK}/drops{i}.npy');a=Acc();r=np.random.default_rng(60+i);nt=10
    for u,v,R in D:
        y,z=Y0+u,Z0+v;h=R*r.uniform(.38,.55);P=[];th=np.arange(nt)*2*math.pi/nt+r.uniform(0,6);ex=1+.10*np.sin(th*2+r.uniform(0,6));sag=min(1.,R/.0025)
        for q,k in((1.,0.),(.90,.34),(.66,.74),(.34,.95)):
            for t,e in zip(th,ex):yy,zz=math.cos(t)*R*q*e,math.sin(t)*R*q*e;P.append((x+.00006+h*k*(1-.35*sag*zz/R),y+yy,z+zz*(1+.25*sag)-.12*sag*R*k))
        P.append((x+h,y,z-.12*sag*R));F=[[c*nt+j,c*nt+(j+1)%nt,(c+1)*nt+(j+1)%nt,(c+1)*nt+j] for c in range(3) for j in range(nt)]+[[3*nt+j,3*nt+(j+1)%nt,4*nt] for j in range(nt)]+[list(range(nt))[::-1]];a.add(np.array(P)-off,F)
    return a.make(f'WINDOW_waterdrops{"LR"[i]}',['w28_water'],'WINDOW',parent=par)
def window(root):
    f=Acc();x0,x1=-.035,.035
    J=lambda w:rnd([(0,x0),(w,x0),(w,.0095),(w+.011,.0095),(w+.011,.030,.005),(w+.004,x1),(0,x1)],.0036,5)
    sweep(f,J(.055),(0,-.90,.058),(0,-.90,2.662),(0,1,0),(1,0,0));sweep(f,J(.055),(0,.90,.058),(0,.90,2.662),(0,-1,0),(1,0,0))
    sweep(f,J(.055),(0,-.845,2.662),(0,.845,2.662),(0,0,-1),(1,0,0))
    sweep(f,rnd([(0,-.050),(.030,-.050),(.040,.0095),(.052,.0095),(.052,.030,.004),(.044,.048),(0,.048)],.002,3),(0,-.845,.058),(0,.845,.058),(0,0,1),(1,0,0))
    sweep(f,rnd([(0,-.043,.004),(.062,-.036),(.062,.038,.004),(.050,.043),(.012,.043),(0,.036),(0,.0095),(-.011,.0095),(-.011,-.0)][:7],.002,3),(0,-.845,2.049),(0,.845,2.049),(0,0,1),(1,0,0))
    sweep(f,rnd([(-.0115,.0095),(.0,.0095),(.0,.030),(-.0115,.026,.004)],.001,2),(0,-.845,2.0495),(0,.845,2.0495),(0,0,1),(1,0,0))
    sweep(f,rnd([(-.030,-.034),(.030,-.034),(.030,.036),(-.030,.036)],.002,3),(0,0,2.1115),(0,0,2.6065),(0,1,0),(1,0,0))

    cas=rnd([(-.004,.0345),(-.004,.052),(.010,.058,.004),(.016,.053),(.046,.060,.003),(.052,.066,.004),(.060,.066,.004),(.060,.0345)],.0016,3)
    f.make('WINDOW_frame',['w28_paint'],'WINDOW',parent=root,sharp=40)

    for i,(a,b) in enumerate(((-.8445,-.0305),(.0305,.8445))):
        s,(Y0,Y1,Z0,Z1,gx)=sash(root,f'WINDOW_transom{i}',a,b,2.1118,2.6062,.034,.036,.036,-.030,.010,(0,0,0),0);pane(f'WINDOW_glass_top{i}',Y0-.002,Y1+.002,Z0-.002,Z1+.002,gx,root,'w28_glass',30+i*3.3)
    R={}
    for i,(a,b,hy) in enumerate(((-.8425,-.0025,-.8425),(.0015,.8425,.8425))):
        h=empty('WINDOW_hinge'+'LR'[i],'WINDOW',(-.040,hy,0),root);off=np.array((-.040,hy,0));s,(Y0,Y1,Z0,Z1,gx)=sash(h,'WINDOW_sash'+'LR'[i],a,b,.1015,2.0455,.050,.0765,.050,-.040,.0085,off,i==0)
        pane('WINDOW_glass'+'LR'[i],Y0-.002,Y1+.002,Z0-.002,Z1+.002,gx,h,f'w28_glass_in{i}',11+i*7.7,off=off);drops(h,i,Y0+.007,Z0+.007,gx+.0021,off);R['hinge'+'LR'[i]]=h
    hR=np.array((-.040,.8425,0));a=Acc()
    sweep(a,rnd([(-.017,.0088),(-.017,.0135,.002),(-.011,.0185,.004),(.012,.0185,.004),(.018,.0135,.002),(.018,.0088)],.001,3),(0,0,.106),(0,0,2.041),(0,1,0),(1,0,0));a.V=[a.V[0]-hR];a.make('WINDOW_astragal',['w28_paint'],'WINDOW',parent=R['hingeR'],sharp=40)

    b=Acc();zc=1.085;bx=.0185
    pl=rnd([(-.0125,-.088,.006),(.0125,-.088,.006),(.0125,.088,.006),(-.0125,.088,.006)],.006,6);sweep(b,np.stack([pl[:,0]+.001,pl[:,1]+zc],-1),(bx-.0005,0,0),(bx+.0030,0,0),(0,1,0),(0,0,1),step=.002,wob=.00004)
    q=rnd([(-.0098,-.044,.004),(.0098,-.044,.004),(.0098,.044,.004),(-.0098,.044,.004)],.004,6);sweep(b,np.stack([q[:,0]+.001,q[:,1]+zc],-1),(bx+.0028,0,0),(bx+.0180,0,0),(0,1,0),(0,0,1),step=.004,wob=.00002)
    for z0_,z1_ in((.120,zc-.043),(zc+.043,2.030)):sweep(b,np.array([(.0048*math.cos(t)+.001,bx+.0030+.0050*math.sin(t)) for t in np.linspace(-.35,math.pi+.35,13)]),(0,0,z0_),(0,0,z1_),(0,1,0),(1,0,0),step=.03,wob=.00009)
    for z in(.165,.46,.76,1.42,1.72,1.985):
        sweep(b,np.array([(.0075*math.cos(t)+.001,bx+.0028+.0078*math.sin(t)) for t in np.linspace(0,math.pi,11)]),(0,0,z-.006),(0,0,z+.006),(0,1,0),(1,0,0),step=.004,wob=.00005)
        sweep(b,rnd([(-.0140,bx-.0003),(.0160,bx-.0003),(.0160,bx+.0014),(-.0140,bx+.0014)],.0008,2),(0,0,z-.0055),(0,0,z+.0055),(0,1,0),(1,0,0),step=.004,wob=.00003)
        for s_ in(-.0106,.0126):screw(b,(bx+.0014,s_,z+rg.normal(0,.0004)),(1,0,0),.0019)
    for s_ in(-1,1):screw(b,(bx+.0028,.001,zc+s_*.072),(1,0,0),.0036)
    lathe(b,[(.0105,.0),(.0102,.004),(.0072,.0065),(.0062,.012),(.0072,.0165),(.0082,.018)],(bx+.0175,.001,zc),(1,0,0),30)
    t=np.linspace(-1,1,34);tw=math.radians(83);c=np.array([bx+.0425,.001,zc]);dy,dz=math.cos(tw),math.sin(tw);tube(b,[(c[0]+.0035*abs(s_)**2.2,c[1]+s_*.043*dy,c[2]+s_*.043*dz) for s_ in t],[.0024+.0088*max(0,1-abs(s_)**2.6)**.5*(.80+.20*math.cos(s_*3)) for s_ in t],22,flat=.74)
    b.V=[np.concatenate(b.V)-hR];b.make('WINDOW_cremone',['w28_brass'],'WINDOW',parent=R['hingeR'],sharp=38)
    k=Acc()
    for s_ in(-1,1):
        for z in(.30,1.07,1.86):
            for i in range(5):lathe(k,[(.0052,0),(.0056,.0008),(.0056,.0168),(.0052,.0176)],(-.0445,s_*.8440,z-.045+i*.018),(0,0,1),18)
            for e_,h_ in((-.0455,-1),(.0455,1)):lathe(k,[(.0034,0),(.0040,.0015),(.0036,.0045),(.0012,.0065)],(-.0445,s_*.8440,z+e_*.99),(0,0,h_),14)
    for z,q_ in((.1105,1),(2.0385,-1)):sweep(k,rnd([(-.020,.0100),(.022,.0100),(.022,.0290),(-.020,.0290)],.0015,3),(0,0,z-.0012 if q_>0 else z-.0008),(0,0,z+.0012),(0,1,0),(1,0,0),step=.002,wob=0)
    k.make('WINDOW_hinges',['w28_brass'],'WINDOW',parent=root,sharp=38)
    e=Acc();o_=np.array((-.040,-.8425,0));z=.150
    bar=rnd([(-.0065,.0128),(.0065,.0128),(.0065,.0156),(-.0065,.0156)],.0008,2);sweep(e,bar,(0,-.70,z),(0,-.395,z-.004),(0,0,1),(1,0,0),step=.01,wob=.00012)
    for i in range(6):lathe(e,[(.0026,0),(.0023,.0004),(.0008,.0003)],(.0156,-.66+i*.038,z-.0006*i),(1,0,0),14)
    lathe(e,[(.0085,0),(.0085,.0030),(.0060,.0052),(.0040,.0085),(.0046,.0105),(.0030,.0125)],(.0082,-.70,z),(1,0,0),22);tube(e,[(.0145,-.395,z-.004),(.0175,-.385,z-.005),(.0225,-.375,z-.005),(.0245,-.360,z-.001),(.0225,-.347,z+.006)],[.0035,.0034,.0032,.0030,.0036],12)
    sweep(e,rnd([(-.008,.0083),(.012,.0083),(.012,.0125),(-.008,.0125)],.001,2),(0,-.425,z-.004),(0,-.407,z-.004),(0,0,1),(1,0,0),step=.004,wob=0)
    e.V=[np.concatenate(e.V)-o_];e.make('WINDOW_stay',['w28_brass'],'WINDOW',parent=R['hingeL'],sharp=38)

    s=Acc();sweep(s,rnd([(.0,.0305),(.0,.152,.004),(.012,.156,.006),(.026,.154,.007),(.0305,.146,.006),(.0305,.0305)],.0015,5),(0,-.92,.0317),(0,.92,.0317),(0,0,1),(1,0,0),step=.02,wob=.00012);s.make('WINDOW_stool',['w28_marble'],'WINDOW',parent=root,sharp=38)
    s=Acc();P=rnd([(-.050,.0),(.0,.0),(.060,-.115),(.060,-.128),(.046,-.128)],.003,4);P=rnd([(-.040,.005),(-.040,.052),(-.115,.045,.004),(-.180,.036,.008),(-.187,.026,.006),(-.187,-.012,.004),(-.172,-.013),(-.169,-.004),(-.160,-.004),(-.157,-.013),(-.118,-.014),(-.118,.005)],.003,4)
    for a_,b_ in((-1.02,-.312),(-.309,.44),(.443,1.02)):sweep(s,P[:,::-1],(0,a_,0),(0,b_,0),(0,0,1),(1,0,0),step=.010,wob=.0011)
    s.make('WINDOW_outersill',['w28_stone'],'WINDOW',parent=root,sharp=42)
    s=Acc()
    for y_,u in((-.9005,1),(.9005,-1)):sweep(s,rnd([(0,-.137),(.010,-.137,.004),(.010,-.0365),(0,-.0365)],.002,3),(0,y_,.050),(0,y_,2.662),(0,u,0),(1,0,0),step=.03,wob=.0008)
    sweep(s,rnd([(0,-.137),(.010,-.137,.004),(.010,-.0365),(0,-.0365)],.002,3),(0,-.89,2.6605),(0,.89,2.6605),(0,0,-1),(1,0,0),step=.03,wob=.0008);s.make('WINDOW_reveal',['w28_stone'],'WINDOW',parent=root,sharp=42)

    w=Acc();rr=np.random.default_rng(8)
    for cy,L_,W_ in((-.46,.13,.008),(-.13,.045,.006),(.31,.18,.010),(.66,.05,.006)):
        n=64;th=np.arange(n)*2*math.pi/n;rad=1+.35*fbm(np.cos(th)*1.6+cy*30,np.sin(th)*1.6,0,3);P=[]
        for q,hh in((1,0),(.985,.0007),(.95,.0011),(.6,.00125)):P+=[(.050+W_*q*r_*math.cos(t)+W_*.4,cy+L_*q*r_*math.sin(t),.0622+hh) for t,r_ in zip(th,rad)]
        P.append((.050+W_*.4,cy,.0634));w.add(P,[[c_*n+j,c_*n+(j+1)%n,(c_+1)*n+(j+1)%n,(c_+1)*n+j] for c_ in range(3) for j in range(n)]+[[3*n+j,3*n+(j+1)%n,4*n] for j in range(n)]+[list(range(n))[::-1]])
    w.make('WINDOW_waterpool',['w28_water'],'WINDOW',parent=root)
    snow_sill(root);return R
def snow_sill(root):
    """render script"""
    ny,nt=710,92;y=np.linspace(-.888,.888,ny)[:,None];Hh=.114+.045*ss(-.1,.9,y)+.010*pn(y*2.1,3.)+.008*ss(-.7,-.9,y);ov=.205+.012*pn(y*3.1,8.)+.006*pn(y*9,2.);gp=.050+.010*np.abs(pn(y*4,5.))+.012*ss(.0,.4,pn(y*1.7,1.))
    nt_=ss(.215,.235,y+.012*pn(y*40,2.))*ss(.415,.385,y+.014*pn(y*33,6.));ov=ov-.036*nt_+.010*pn(y*1.6,12.);Hh=Hh-.012*nt_+.012*pn(y*4.3,9.)
    base=.048;xi,xo=-gp,-ov;top=base+Hh;low=base+Hh*(.40+.10*pn(y*3.3,6.))
    K=[(xi+.002,base-.004),(xi,base+.02),(xi-.001,low),(xi-.012,low+.022),(xi-.040,top-.006),(xi-.085,top),(xo+.040,top-.004),(xo+.012,top-.026),(xo,top-.058),(xo+.004,base+.022),(xo+.018,base-.004),(xo+.040,base-.014)]
    K=[(np.broadcast_to(a,y.shape),np.broadcast_to(b,y.shape)) for a,b in K];n=len(K);t=np.linspace(0,1,nt)**1.*(n-1);wd=np.array([.3,.5,.6,1.1,1.2,1.4,.9,.8,.8,.5,.4]);cu=np.concatenate([[0],np.cumsum(wd)]);t=np.interp(np.linspace(0,cu[-1],nt),cu,np.arange(n));i=np.minimum(t.astype(int),n-2);f=t-i
    def cr(c):
        g=lambda k:np.concatenate([K[int(np.clip(q,0,n-1))][c] for q in k],1);a,b,cc,d=g(i-1),g(i),g(i+1),g(i+2);return .5*((2*b)+(-a+cc)*f+(2*a-5*b+4*cc-d)*f**2+(-a+3*b-3*cc+d)*f**3)
    X,Z=cr(0),cr(1);Y=np.broadcast_to(y,X.shape);P=np.stack([X,Y,Z],-1);nm=np.cross(np.gradient(P,axis=0),np.gradient(P,axis=1));nm/=np.linalg.norm(nm,axis=-1)[...,None]
    if nm[ny//2,nt//2,2]<0:nm=-nm
    up=np.clip(nm[...,2],0,1);q=(Y*.94+X*.34+.012*pn(Y*7,X*7))*2*math.pi/.047;rip=(np.sin(q+.55*np.sin(q))+.35*np.sin(q*2.3+1))*.0036*ss(-.4,.3,pn(Y*2.7,X*5,4.)+.15)*up
    big=.0068*fbm(X*17,Y*17,Z*17,4,.55);fine=.0021*fbm(X*110,Y*110,Z*110,3,.6)

    r=np.random.default_rng(3);sx,sy=r.uniform(-.23,-.03,420),r.uniform(-.9,.9,420);sh=r.normal(0,1,420);wx,wy=X+.004*pn(X*90,Y*90,1.),Y+.004*pn(X*90,Y*90,7.);d1=np.full(X.shape,9.);d2=d1.copy();hid=np.zeros(X.shape)
    for a,b,h in zip(sx,sy,sh):d=(wx-a)**2+(wy-b)**2;m=d<d1;d2=np.where(m,d1,np.minimum(d2,d));hid=np.where(m,h,hid);d1=np.where(m,d,d1)
    crust=ss(.02,.10,pn(X*13,Y*8,2.)+.10*pn(X*60,Y*60))*up;ed=np.sqrt(d2)-np.sqrt(d1);pl=crust*(.0026+.0018*hid)*ss(.0004,.0030,ed)
    dimp=0
    for a,b,q_,dd in((-.12,-.38,.011,.010),(-.095,.12,.007,.007),(-.15,.55,.009,.008),(-.075,-.62,.006,.006)):dimp=dimp-dd*np.exp(-((X-a)**2+(Y-b)**2)/q_**2*(1+.3*pn(X*70,Y*70)))*up
    P=P+nm*(big+rip+(fine+0)*(1-.6*crust)+pl+dimp)[...,None];P[:,:3]=np.where(P[:,:3]*[1,0,0]>-.0425,P[:,:3]*[0,1,1]+[-.0425,0,0],P[:,:3]);P[...,0]=np.minimum(P[...,0],-.0425)
    F=[[a*nt+b,a*nt+b+1,(a+1)*nt+b+1,(a+1)*nt+b] for a in range(ny-1) for b in range(nt-1)];F+=[[(a+1)*nt,(a+1)*nt+nt-1,a*nt+nt-1,a*nt] for a in range(ny-1)];F+=[list(range(nt))[::-1],[(ny-1)*nt+b for b in range(nt)]]
    if nm is not None:
        a,b,c=P[355,45],P[355,46],P[356,46]
        if np.cross(b-a,c-a)[2]<0:F=[q_[::-1] for q_ in F]
    V=P.reshape(-1,3);o=obj('WINDOW_sillsnow',V,F,['w28_snow'],'WINDOW',parent=root);o.shape_key_add(name='Basis');k=o.shape_key_add(name='swept');W=V.copy()
    dy=W[:,1]+.8425;dx=W[:,0]+.040;R=np.hypot(dx,dy);ins=ss(.862,.835,R+.012*pn(W[:,1]*30,W[:,0]*30));lim=.082+.006*pn(W[:,0]*40,W[:,1]*40)+.004*pn(W[:,0]*140,W[:,1]*140);W[:,2]=np.where(W[:,2]>lim,W[:,2]*(1-ins)+lim*ins,W[:,2]);W[:,0]-=.018*ins*ss(-.12,-.20,W[:,0]);k.data.foreach_set('co',(np.round(W*2.**17)/2.**17).astype('f').ravel());k.value=0
    a=Acc();idx=[(int(p),int(q_)) for p,q_ in zip(rg.uniform(4,ny-4,3000),rg.normal(nt*.52,nt*.16,3000)) if 14<q_<nt*.74];n_=0
    for p,q_ in idx:
        if pn(P[p,q_,1]*6,P[p,q_,0]*9,5.)<.06 or n_>620:continue
        n_+=1;s=.0006+rg.gamma(1.5,.00065);s=min(s,.0052);ax=np.linalg.qr(rg.normal(size=(3,3)))[0]*[1,rg.uniform(.45,.9),rg.uniform(.2,.6)]*s;B=np.array([(i_,j_,k_) for i_ in(-1,1) for j_ in(-1,1) for k_ in(-1,1)])*rg.uniform(.55,1.,(8,3));a.add(P[p,q_]+nm[p,q_]*s*.25+B@ax.T,[[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]])
    c=a.make('WINDOW_snow_chips',['w28_snow'],'WINDOW',parent=root,smooth=False);c.data.shade_flat()
    a=Acc()
    for y_ in np.sort(rg.uniform(-.93,.93,13)):icicle(a,(-.176+rg.normal(0,.002),y_,-.010),(L_:=min(.16,.008+.030*math.exp(rg.normal(0,.85)))),(.0024+.055*L_)*rg.uniform(.7,1.4))
    a.make('WINDOW_ice_glass_icicles',['w28_ice_glass'],'WINDOW',parent=root)

AN=math.radians(40);Wp=np.array([-.125,3.372]);DV=np.array([-math.cos(AN),-math.sin(AN)]);NV=np.array([-math.sin(AN),math.cos(AN)]);LS=.690;SS=.785;YA,YB=-1.90,2.15;YL,YR=-3.0,3.2
_s=np.linspace(0,SS+.12,600);_a=AN+math.radians(36)*ss(LS-.02,SS+.04,_s);_st=np.stack([-np.cos(_a),-np.sin(_a)],-1);_B=Wp+np.concatenate([[[0,0]],np.cumsum((_st[1:]+_st[:-1])/2*np.diff(_s)[:,None],0)]);_N=np.stack([-np.sin(_a),np.cos(_a)],-1)
def snowmap(y,s,t):
    """render script"""
    y,s,t=np.broadcast_arrays(np.asarray(y,float),s,t);k=np.clip(.95+.85*pn(y*2.1,4.)+.50*pn(y*6.3,2.)+.28*pn(y*17,5.)+.14*pn(y*47,1.),.10,2.3);s2=np.where(s>LS,LS+(s-LS)*k,s);S2=LS+(SS-LS)*k;bx=np.interp(s2,_s,_B[:,0]);bz=np.interp(s2,_s,_B[:,1]);nx=np.interp(s2,_s,_N[:,0]);nz=np.interp(s2,_s,_N[:,1]);l=np.hypot(nx,nz)
    H=(.096+.016*pn(y*1.3,1.)+.030*ss(.22,.0,s)+.014*pn(y*3.7,s*4,3.)+.009*fbm(y*11,s*11,5.,4)+.0036*fbm(y*60,s*60,1.,3,.6))
    q=(s*.9+y*.25+.02*pn(y*5,s*5))*2*math.pi/.085;H=H+.0036*np.sin(q+.5*np.sin(q))*ss(-.2,.4,pn(y*2,s*3,9.)+.1)
    tw=.075+.035*pn(y*8.3,7.);e=np.clip((s2-(S2-tw))/tw,0,1);Hf=H;H=H*(1-ss(LS-.22,LS+.05,s)*np.clip(.28+.55*pn(y*4.7,11.)+.25*pn(y*19,3.),0,.62));H=H*np.sqrt(np.maximum(0,1-e**2.6))+.003;und=np.where(s>LS+.01,.007*pn(y*13,s*13,2.)*ss(LS,LS+.08,s),0)
    h=H*t+und*(1-t);snowmap.lay=h/Hf;return np.stack([bx+nx/l*h,y,bz+nz/l*h],-1)
snowmap.lay=None
LAYS=lambda t:sum(k*np.exp(-((t-c)/w)**2) for c,w,k in((.30,.025,1.),(.47,.02,.8),(.55,.03,1.1),(.74,.02,.8),(.06,.07,1.4)))
def wob(seed,am):return lambda q:am*(.62*pn(np.asarray(q)*3.1,seed*7.7)+.28*pn(np.asarray(q)*11,seed*3.1)+.13*pn(np.asarray(q)*37,seed)+.05*pn(np.asarray(q)*110,seed))
def patch(ya,yb,sa,sb,res=.013,nt=9,rough=1.,seed=0,grain=.6,closed=(1,1,1,1)):
    """render script"""
    w=float(np.mean(yb(np.array([.5]))-ya(np.array([.5]))));l=float(np.mean(sb(np.array([(ya(.5)+yb(.5))/2]))-sa(np.array([(ya(.5)+yb(.5))/2]))));na,nb=max(6,int(w/res)),max(5,int(l/res));A,Bb=np.meshgrid(np.linspace(0,1,na+1),np.linspace(0,1,nb+1),indexing='ij');s=np.full(A.shape,float(sa(0.)+sb(0.))/2);y=ya(s)+(yb(s)-ya(s))*A
    for _ in range(6):s=sa(y)+(sb(y)-sa(y))*Bb;y=ya(s)+(yb(s)-ya(s))*A
    top=snowmap(y,s,1.);LY=[snowmap.lay.ravel()];bot=snowmap(y,s,0.);LY.append(snowmap.lay.ravel());sh=(na+1,nb+1);ix=np.arange((na+1)*(nb+1)).reshape(sh);V=[top.reshape(-1,3),bot.reshape(-1,3)];n0=ix.size;F=[]
    for a in range(na):
        for b in range(nb):q=[ix[a,b],ix[a+1,b],ix[a+1,b+1],ix[a,b+1]];F.append(q);F.append([n0+i for i in q[::-1]])
    ring=[(a,0) for a in range(na)]+[(na,b) for b in range(nb)]+[(a,nb) for a in range(na,0,-1)]+[(0,b) for b in range(nb,0,-1)];R=np.array(ring);m=len(ring);ry,rs=y[R[:,0],R[:,1]],s[R[:,0],R[:,1]];cy,cs=y.mean(),s.mean();iy=np.where(R[:,0]==0,1.,np.where(R[:,0]==na,-1.,0));is_=np.where(R[:,1]==0,1.,np.where(R[:,1]==nb,-1.,0));fr=np.where((R[:,1]==nb)&(closed[3]==0),0.,1.)
    prev=[ix[a,b] for a,b in ring];c=2*n0;ts=np.linspace(1,0,nt+1)[1:-1]
    for t in ts:
        e=max(.45*(t>.5),math.sin(math.pi*t)**.35);lay=.6+.9*pn(ry*19,rs*19,t*5+seed*3);d=((.009*lay+.013*np.abs(pn(ry*14,rs*14,t*4+seed))+.006*np.abs(pn(ry*45,rs*45,t*11+seed))+grain*(.0042*np.abs(pn(ry*95,rs*95,t*24+seed))+.0030*pn(ry*210,rs*210,t*50))))*e*rough*fr;V.append(snowmap(ry+iy*d,rs+is_*d,t));LY.append(snowmap.lay.ravel());cur=[c+i for i in range(m)];c+=m
        F+=[[prev[i],cur[i],cur[(i+1)%m],prev[(i+1)%m]] for i in range(m)];prev=cur
    cur=[n0+ix[a,b] for a,b in ring];F+=[[prev[i],cur[i],cur[(i+1)%m],prev[(i+1)%m]] for i in range(m)];V=np.concatenate(V);p=V[F[0]];nn=np.cross(p[1]-p[0],p[2]-p[1])
    if nn[2]<0:F=[f[::-1] for f in F]
    patch.lay[len(V),round(float(V[:,1].sum()),6)]=np.concatenate(LY);return V,F
patch.lay={}
def setlay(o,V):
    a=o.data.attributes.new('lay','FLOAT','POINT');a.data.foreach_set('value',(np.round(patch.lay[len(V),round(float(V[:,1].sum()),6)]*1024)/1024).astype('f'))
def quat(R):
    from mathutils import Matrix
    return np.array(Matrix(R.tolist()).to_quaternion())
def rotv(v):
    a=np.linalg.norm(v)
    if a<1e-9:return np.eye(3)
    k=v/a;K=np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]);return np.eye(3)+math.sin(a)*K+(1-math.cos(a))*K@K
def simulate(P2,t0,dur=2.6,dt=.0005,mu=.09):
    """render script"""
    c=np.zeros(2);v=np.zeros(2);ph=0.;w=0.;I=(P2[:,0].ptp()**2+P2[:,1].ptp()**2+.05)/12 if hasattr(P2,'ptp') else ((P2[:,0].max()-P2[:,0].min())**2+(P2[:,1].max()-P2[:,1].min())**2+.05)/12;out=[];k=16000.;cd=150.;E=Wp+DV*LS;rel=None;N=int(dur/dt);c0=P2[0]*0
    for i in range(N+1):
        t=i*dt
        if i%round(1/120/dt+.0)==0 or i==N:pass
        out.append((c[0],c[1],ph))
        if t<t0:continue
        co,si=math.cos(ph),math.sin(ph);r=np.stack([P2[:,0]*co+P2[:,1]*si,-P2[:,0]*si+P2[:,1]*co],-1);p=simulate.C+c+r;q=p-Wp;sg=q@DV;nu=q@NV;vel=v+w*np.stack([r[:,1],-r[:,0]],-1);on=(sg<LS)&(sg>-.3)&(nu<0);f=np.array([0,-9.81]);tq=0.
        if on.any():
            vn=vel[on]@NV;vt=vel[on]@DV;m=max(1,on.sum());fn=np.maximum(0,-k*nu[on]-cd*vn)/len(P2);ff=fn[:,None]*NV-np.sign(vt)[:,None]*mu*fn[:,None]*DV;f=f+ff.sum(0);tq+=np.sum(r[on][:,1]*ff[:,0]-r[on][:,0]*ff[:,1])

        j=np.searchsorted(sg,LS) if np.all(np.diff(sg)>0) else 0
        if 0<j<len(P2):
            a_=(LS-sg[j-1])/(sg[j]-sg[j-1]);nn=nu[j-1]+a_*(nu[j]-nu[j-1])
            if nn<0:
                e=p[j]-p[j-1];nb=np.array([e[1],-e[0]]);nb/=np.linalg.norm(nb);nb=nb if nb@NV>0 else -nb;rr=E-simulate.C-c;vv=v+w*np.array([rr[1],-rr[0]]);F_=max(0,-k*nn*.5-cd*.5*(vv@nb))*nb;f=f+F_;tq+=rr[1]*F_[0]-rr[0]*F_[1]
            rel=t
        v=v+f*dt;w+=tq/I*dt;w*=1-.4*dt;c=c+v*dt;ph+=w*dt
    st=round(1/120/dt);return np.array(out[::st] if st*120*dt==1 else [out[min(len(out)-1,round(q/120/dt))] for q in range(int(dur*120)+1)]),rel or t0
def _key(o,path,frames,vals,ip='LINEAR'):
    for f,v in zip(frames,vals):
        setattr(o,path,v);o.keyframe_insert(path,frame=float(f))
def _fcs(idb):
    ad=idb.animation_data;act=ad and ad.action
    if not act:return[]
    if getattr(act,'layers',None):return[fc for l in act.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
    return list(getattr(act,'fcurves',[]))
def ptsys(o,name,mat,pts):
    """render script"""
    g=bpy.data.node_groups.new(name,'GeometryNodeTree');g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');N=g.nodes;L=g.links;gi=N.new('NodeGroupInput');go=N.new('NodeGroupOutput')
    def put(s,v):
        if hasattr(v,'is_output'):L.new(v,s)
        else:s.default_value=v
    def M(op,a,b=0.,c=0.):
        n=N.new('ShaderNodeMath');n.operation=op
        for i,v in enumerate((a,b,c)):put(n.inputs[i],v)
        return n.outputs[0]
    def VM(op,a,b=(0,0,0),c=None,sc=None):
        n=N.new('ShaderNodeVectorMath');n.operation=op;put(n.inputs[0],a);put(n.inputs[1],b)
        if c is not None:put(n.inputs[2],c)
        if sc is not None:put(n.inputs['Scale'],sc)
        return n.outputs[0]
    def at(nm,t='FLOAT'):
        n=N.new('GeometryNodeInputNamedAttribute');n.data_type=t;n.inputs[0].default_value=nm;return n.outputs[0]
    fr=N.new('GeometryNodeInputSceneTime').outputs['Frame'];st=N.new('ShaderNodeValue');st.name='START';st.outputs[0].default_value=100001.
    T=M('MAXIMUM',M('SUBTRACT',M('DIVIDE',M('SUBTRACT',fr,st.outputs[0]),FPS),at('t0')),0.);k=at('k');ex=M('DIVIDE',M('SUBTRACT',1.,M('EXPONENT',M('MULTIPLY',M('MULTIPLY',k,T),-1.))),k);vt=at('vT','FLOAT_VECTOR')
    p0=N.new('GeometryNodeInputPosition').outputs[0] if pts else at('p0','FLOAT_VECTOR')
    geo=gi.outputs[0];v0=at('v0','FLOAT_VECTOR')
    if pts:
        du=N.new('GeometryNodeDuplicateElements');du.domain='POINT';L.new(geo,du.inputs['Geometry']);du.inputs['Amount'].default_value=6;du.name='DUP';geo=du.outputs[0]
        def rv(sd,a):n=N.new('FunctionNodeRandomValue');n.data_type='FLOAT_VECTOR';n.inputs[0].default_value=(-a,)*3;n.inputs[1].default_value=(a,)*3;n.inputs['Seed'].default_value=sd;return n.outputs[0]
        p0=VM('ADD',p0,rv(3,.035));v0=VM('ADD',v0,rv(4,.40))
    p=VM('ADD',p0,VM('ADD',VM('SCALE',VM('SUBTRACT',v0,vt),sc=ex),VM('SCALE',vt,sc=T)))
    nz=N.new('ShaderNodeTexNoise');nz.noise_dimensions='4D';put(nz.inputs['Vector'],p);put(nz.inputs['W'],M('MULTIPLY',T,.45));nz.inputs['Scale'].default_value=1.7;nz.inputs['Detail'].default_value=3;tb=VM('SCALE',VM('SUBTRACT',nz.outputs[1],(.5,.5,.5)),sc=M('MULTIPLY',M('MINIMUM',T,1.6),at('turb')));p=VM('ADD',p,tb)
    al=M('MULTIPLY',M('GREATER_THAN',T,.0001),M('SUBTRACT',1.,M('DIVIDE',T,at('life'))));al=M('POWER',M('MAXIMUM',al,0.),.33)
    if not pts:
        rt=N.new('ShaderNodeVectorRotate');rt.rotation_type='AXIS_ANGLE';put(rt.inputs['Vector'],at('off','FLOAT_VECTOR'));put(rt.inputs['Axis'],at('axis','FLOAT_VECTOR'));put(rt.inputs['Angle'],M('MULTIPLY',T,at('spin')));p=VM('ADD',p,VM('SCALE',rt.outputs[0],sc=M('GREATER_THAN',al,.02)))
    sp=N.new('GeometryNodeSetPosition');L.new(geo,sp.inputs['Geometry']);L.new(p,sp.inputs['Position']);h=sp.outputs[0]
    if pts:mp=N.new('GeometryNodeMeshToPoints');L.new(h,mp.inputs[0]);L.new(M('MULTIPLY',at('rad'),al),mp.inputs['Radius']);h=mp.outputs[0]
    sm=N.new('GeometryNodeSetMaterial');L.new(h,sm.inputs[0]);sm.inputs['Material'].default_value=MAT[mat];L.new(sm.outputs[0],go.inputs[0]);mo=o.modifiers.new('GN','NODES');mo.node_group=g
def attrs(me,**k):
    for n,v in k.items():
        v=np.round(np.asarray(v,'f')*2048)/2048 if n not in('rad','off') else np.round(np.asarray(v,'f')*2**17)/2**17;v=v.astype('f');a=me.attributes.new(n,'FLOAT_VECTOR' if v.ndim==2 else 'FLOAT','POINT');a.data.foreach_set('vector' if v.ndim==2 else 'value',v.ravel())
def eave(root):
    C='EAVE'

    a=Acc();cy=[(-.16+(-.10)*q,2.735+.065*(q-.16*math.sin(2*math.pi*q))) for q in np.linspace(0,1,9)];ca=[(-.615-.035*math.sin(q),2.878+.030*(1-math.cos(q))) for q in np.linspace(0,math.pi/2,6)]
    pf=np.array([(-.110,2.664)]+[tuple(p) for p in rnd([(-.150,2.664),(-.150,2.700),(-.160,2.703)],.002,2)]+[tuple(p) for p in cy]+[(-.262,2.802),(-.262,2.814),(-.520,2.815),(-.524,2.827),(-.545,2.827),(-.549,2.815)]+[tuple(p) for p in rnd([(-.590,2.809),(-.602,2.809),(-.603,2.868),(-.612,2.871)],.004,3)]+[tuple(p) for p in ca]+[(-.654,2.912),(-.6545,2.9225),(-.640,2.929),(-.110,3.372)])
    js=np.concatenate([[YL],np.sort([-2.12,-1.02,.11,1.23,2.36]),[YR]])
    for y0,y1 in zip(js,js[1:]):sweep(a,pf,(0,y0+.0022,0),(0,y1-.0022,0),(1,0,0),(0,0,1),step=.016,wob=.0016)
    sweep(a,pf*[.985,1]+[0,-.001],(0,YL,0),(0,YR,0),(1,0,0),(0,0,1),step=.3,wob=0)
    a.make('EAVE_stone',['w28_stone'],C,parent=root,sharp=45)
    w=Acc()
    for r_ in range(4):
        z=3.36+r_*.33;off=(r_%2)*.36;y=YL-.36+off
        while y<YR:
            q0,q1=max(y,YL),min(y+.72,YR)
            if q1-q0>.05:sweep(w,rnd([(-.03,z+.0022),(-.121+rg.normal(0,.0012),z+.0022,.004),(-.121+rg.normal(0,.0012),z+.3278,.004),(-.03,z+.3278)],.003,2),(0,q0+.002,0),(0,q1-.002,0),(1,0,0),(0,0,1),step=.05,wob=.0011)
            y+=.72
    sweep(w,np.array([(-.03,3.3),(-.115,3.3),(-.115,4.68),(-.03,4.68)]),(0,YL,0),(0,YR,0),(1,0,0),(0,0,1),step=.5,wob=0);w.make('EAVE_wall',['w28_stone'],C,parent=root,sharp=45)
    y,s=np.meshgrid(np.linspace(YL,YR,300),np.linspace(0,LS+.012,44),indexing='ij');hh=.0035+.0012*pn(y*3,s*6)+.0035*np.exp(-((y-np.round(y/.62)*.62)/.008)**2);P=np.stack([Wp[0]+DV[0]*s+NV[0]*hh,y,Wp[1]+DV[1]*s+NV[1]*hh],-1);P[:,-1,2]-=.012;grid=lambda n,m,fl=0:[([i*m+j,i*m+j+1,(i+1)*m+j+1,(i+1)*m+j] if fl else [i*m+j,(i+1)*m+j,(i+1)*m+j+1,i*m+j+1]) for i in range(n-1) for j in range(m-1)]
    obj('EAVE_lead',P.reshape(-1,3),grid(300,44),['w28_lead'],C,parent=root)
    y,s=np.meshgrid(np.linspace(YA-.02,YB+.02,320),np.linspace(.05,LS+.004,56),indexing='ij');hh=-.004+.016*(fbm(y*21,s*5,2.,5,.7)*.8+.35*pn(y*3,s*3,8.)-.02)+.010*ss(.22,.08,s);P=np.stack([Wp[0]+DV[0]*s+NV[0]*hh,y,Wp[1]+DV[1]*s+NV[1]*hh],-1);obj('EAVE_residue_snow',P.reshape(-1,3),grid(320,56),['w28_snow'],C,parent=root)

    K=lambda v:(lambda q:np.zeros_like(np.asarray(q,float))+v);crown=lambda q,f=wob(1,.040):.115+f(q)
    ya=lambda q,f=wob(3,.045):-.30+.92*(SS-np.asarray(q,float))+f(q)
    yb=lambda q,f=wob(5,.060):1.02+.18*(SS-np.asarray(q,float))+f(q);S0,S1=K(0.),K(SS)
    def add(name,args,seed,res=.0125,loc=None,**k):
        V,F=patch(*args,res=res,seed=seed,**k);c=V.mean(0) if loc is None else loc;o=obj(name,V,F,['w28_snow_eave'],C,parent=root,loc=c,sharp=48);setlay(o,V);return o
    whole=add('EAVE_snow_whole',(K(YL),K(YR),S0,S1),1,rough=.6);keep=[add('EAVE_snow_endS',(K(YL),ya,S0,S1),2,rough=.7),add('EAVE_snow_endN',(yb,K(YR),S0,S1),3,rough=.7),add('EAVE_snow_crown',(ya,yb,S0,crown),4,rough=.6)]
    slab=add('EAVE_snow_A',(ya,yb,crown,S1),5,rough=.55);HOFF=.012;dH=np.array([DV[0]*HOFF,.004,DV[1]*HOFF])
    r=np.random.default_rng(515);sb_=[crown,S1];subs=[];F120=lambda t:np.clip(t,0,2.6)*120
    import bmesh as _b
    bm=_b.new();_b.ops.create_icosphere(bm,subdivisions=2,radius=1.);_kv=np.array([q.co[:] for q in bm.verts]);_kf=[[l.index for l in f.verts] for f in bm.faces];bm.free();stuck=[]
    for ri in range(1):
        n=3;wd=np.array([.13,.65,.22]);cc=np.concatenate([[0],np.cumsum(wd/wd.sum())]);E=[ya]+[(lambda c,f,i_:(lambda z:ya(z)+(yb(z)-ya(z))*(c+(.16-.32*i_)*(np.asarray(z,float)-.4))+f(z)))(c,wob(200+ri*20+i_,.075),i_) for i_,c in enumerate(cc[1:-1])]+[yb];s0,s1=sb_[ri],sb_[ri+1]
        parts=[patch(E[i],E[i+1],s0,s1,seed=40+ri*20+i,res=.0085,rough=1.,nt=13,grain=1.) for i in range(n)];cs=[p[0].mean(0) for p in parts];cm=np.average(cs,axis=0,weights=wd);ym=cm[1];sr=np.linspace(float(s0(ym)),float(s1(ym)),14);bp=snowmap(np.full(14,ym),sr,0.)[:,[0,2]];go=T_GO
        simulate.C=cm[[0,2]]+dH[[0,2]];tr,rel=simulate(bp-cm[[0,2]],go,mu=.05);sl=(cm[[0,2]]-Wp)@DV;ph_=tr[:,2];i_=int(np.argmax(np.abs(ph_)>.05));t_rel=max(go+.06,i_/120.) if i_ else go+.1;ex=np.array([.42,.10,-.30])
        def pose(t,tr=tr,cm=cm,ex=ex,t_rel=t_rel):
            q=F120(t);i=min(int(q),len(tr)-2);x,z,p=tr[i]+(tr[i+1]-tr[i])*(q-i);sn=1-math.exp(-max(0,t-T_CRACK)/.030) if t>0 else 0.;u=max(0,t-t_rel);return np.array([cm[0]+dH[0]*sn+x,cm[1]+dH[1]*sn,cm[2]+dH[2]*sn+z]),rotv(ex*(u-.12*(1-math.exp(-u/.12))))@rotv(np.array([0,p,0]))
        for i,((V,F),c0) in enumerate(zip(parts,cs)):
            o=obj(f'EAVE_chunk_A{i:02d}',V,F,['w28_snow_eave'],C,parent=root,loc=c0,sharp=48);setlay(o,V);rl=c0-cm;eps=.004;tsp=t_rel+(.30,.17,.24)[i]
            kick=(c0-cm)*[1,1,1]/max(.05,np.linalg.norm(c0-cm))*(.65,.10,.50)[i]+r.normal(0,.06,3);kw=r.normal(0,1.,3)*(1.6,.5,1.2)[i]
            p1,R1=pose(tsp);p0,R0=pose(tsp-eps);x1=p1+R1@rl;v1=(x1-(p0+R0@rl))/eps;dR=R1@R0.T;wv=np.array([dR[2,1]-dR[1,2],dR[0,2]-dR[2,0],dR[1,0]-dR[0,1]])/2/eps
            def fp(t,pose=pose,rl=rl,tsp=tsp,x1=x1,v1=v1,R1=R1,wv=wv,kick=kick,kw=kw):
                if t<=tsp:p,R=pose(t);return p+R@rl,R
                u=t-tsp;return x1+(v1+kick)*u+np.array([0,0,-9.81/2])*u*u,rotv((wv+kw)*u)@R1
            nv=(len(V)-0);sd=np.where((np.abs(patch.lay[len(V),round(float(V[:,1].sum()),6)]-.5)<.44))[0];ac=Acc();rq=np.random.default_rng(900+i)
            for q in rq.choice(sd,min(len(sd),(100,270,140)[i]),replace=False):
                R_=min(.0075,.0009+rq.gamma(1.2,.0013));w_=_kv*R_*rq.uniform(.6,1.2,3);w_=w_*(1+.45*pn(_kv[:,0]*1.9+q,_kv[:,1]*1.9,_kv[:,2]*1.9))[:,None];ac.add(V[q]+w_+rq.normal(0,R_*.35,3),_kf)
            so=ac.make(f'EAVE_snow_stuck{i}',['w28_snow'],C,parent=o,loc=(0,0,0));so.location=-c0;stuck.append((so,o))
            fp.tsp=tsp;fp.t_rel=t_rel;fp.end=(.62,.86,.74)[i];subs.append((o,fp,c0,0,ri,go,V))
    size={q[0].name:(q[1].tsp,q[1].end,q[1].t_rel) for q in subs}
    fr=np.concatenate([[-1,0,1,2,3,4,6],np.arange(round(T_GO*FPS)-1,66)]).astype(float)
    def animate(o,fp,off=None):
        o.rotation_mode='QUATERNION';lq=None
        for f in fr:
            p,R=fp(f/FPS);q=quat(R);q=-q if lq is not None and q@lq<0 else q;lq=q;o.location=p if off is None else p+R@off;o.rotation_quaternion=q;o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f)
    def vis(o,spans):
        for f,v in spans:
            for p in('hide_render','hide_viewport'):setattr(o,p,not v);o.keyframe_insert(p,frame=f)
    fg=round(T_GO*FPS)-1
    fe=65
    for o,fp,*_ in subs:
        animate(o,fp);vis(o,[(-1,False),(fg,True),(fe,False)]);ts,en,_r=size[o.name]
        for f in(fg,*np.arange(math.ceil(ts*FPS),fe+1,4)):k=1-(1-en)*float(ss(ts,ts+.75,f/FPS));o.scale=(k,k*.97,k);o.keyframe_insert('scale',frame=float(f))
    import bmesh as _b
    bm=_b.new();_b.ops.create_icosphere(bm,subdivisions=4,radius=1.);kv=np.array([q.co[:] for q in bm.verts]);kf=[[l.index for l in f.verts] for f in bm.faces];bm.free();r=np.random.default_rng(61)
    for i,R_ in enumerate((.058,.047,.041,.034,.030,.026,.021,.018,.015)):
        q=kv*R_*r.uniform(.55,1.15,3)
        for _ in range(4):nn=r.normal(size=3);nn/=np.linalg.norm(nn);h=(q@nn)-R_*r.uniform(.35,.7);q=q-np.where(h>0,h,0)[:,None]*nn*.9
        u_=kv*4+i*9;q=q*(1+.30*pn(kv[:,0]*1.6+i*7,kv[:,1]*1.6,kv[:,2]*1.6)+.12*fbm(u_[:,0],u_[:,1],u_[:,2],4,.65)+.05*pn(kv[:,0]*22+i,kv[:,1]*22,kv[:,2]*22))[:,None];o_,fp_,c0_,*_x=subs[i%3];V_=_x[-1];t_=fp_.tsp+r.uniform(0,.12);j=int(np.argmax(V_@np.array([r.normal(),r.normal(),r.normal()])));a_,Ra=fp_(t_);b_,_=fp_(t_-.01);x0=a_+Ra@(V_[j]-c0_)*.9;v0=(a_-b_)/.01*r.uniform(.75,1.)+r.normal(0,.40,3);w0=r.normal(0,5,3)
        o=obj(f'EAVE_snow_lump{i}',q,kf,['w28_snow'],C,parent=root,loc=(0,0,0));animate(o,lambda t,x0=x0,v0=v0,w0=w0,t_=t_:(x0+v0*(t-t_)+np.array([0,0,-4.905])*(t-t_)**2,rotv(w0*(t-t_))));vis(o,[(-1,False),(math.ceil(t_*FPS),True),(fe,False)])
    vis(whole,[(-1,True),(0,False)])
    for o in keep:vis(o,[(-1,False),(0,True)])
    c=np.array(slab.location)
    for f in(-1,0,1,2,3,4,6,fg):slab.location=c+dH*(1-math.exp(-max(0,f/FPS)/.030));slab.keyframe_insert('location',frame=f)
    vis(slab,[(-1,False),(0,True),(fg,False)])
    for so,_o in stuck:vis(so,[(-1,False),(fg,True),(fe,False)])

    front=[q for q in subs ];sq=np.linspace(LS-.02,SS,60);r=np.random.default_rng(99)
    def lowest(yy):P=snowmap(np.full(60,yy),sq,0.);return P[np.argmin(P[:,2])]
    def rim(ac,y0_,y1_):
        ys=np.arange(y0_,y1_,.006);Q=np.array([lowest(v) for v in ys]);Q[:,2]+=.002+.003*pn(ys*21,3.);on=ss(-.05,.25,pn(ys*5,2.)+.3*pn(ys*23,9.));tube(ac,Q,np.maximum(.0008,(.0048+.0026*pn(ys*17,1.)+.0018*pn(ys*52,6.))*np.clip(np.minimum(ys-y0_,y1_-ys)/.03,.12,1)*(.15+.85*on)),10,flat=.7);y_=y0_+r.uniform(.02,.10)
        while y_<y1_-.01:
            L_=min(.17,.006+.021*math.exp(r.normal(0,.95)));icicle(ac,lowest(y_)-[0,0,.001],L_,(.0022+.055*L_)*r.uniform(.65,1.5));y_+=.008+r.gamma(.75,.115)
    for n,(o,fp,c0,side,ri,go,V) in enumerate(front):
        ac=Acc();w_=V[V[:,2]<np.percentile(V[:,2],25)];y0_,y1_=w_[:,1].min()+.02,w_[:,1].max()-.02
        if y1_-y0_<.03:continue
        rim(ac,y0_,y1_);i=ac.make(f'EAVE_ice_glass_{n:02d}',['w28_ice_glass'],C,parent=root,loc=c0);animate(i,fp);vis(i,[(-1,True),(fe,False)])
    ac=Acc();rim(ac,YL+.05,float(ya(SS))-.03);rim(ac,float(yb(SS))+.03,YR-.05);ac.make('EAVE_ice_glass_edge',['w28_ice_glass'],C,parent=root)
    ac=Acc()
    for yy in r.uniform(YL+.1,YR-.1,16):icicle(ac,(-.597+r.normal(0,.002),yy,2.812),(L_:=.006+.018*math.exp(r.normal(0,.8))),(.0022+.055*L_)*r.uniform(.7,1.4))
    ac.make('EAVE_ice_glass_stone',['w28_ice_glass'],C,parent=root)

    def emit(N,big):
        p=np.zeros((N,3));v=np.zeros((N,3));t0=np.zeros(N);kind=r.random(N)
        for i in range(N):
            k=kind[i]
            if k<.035:
                if r.random()<.35:yy=r.uniform(.35,1.05);s_=float(crown(yy))
                else:s_=r.uniform(.12,SS);yy=float(ya(s_))
                p[i]=snowmap(yy,s_,r.uniform(.2,1));t0[i]=r.gamma(1.5,.05);v[i]=r.normal(0,.10,3)+[-.10,0,.05]
            elif k<.30:
                yy=r.uniform(-.32,1.08);u=r.gamma(2.,.19);t0[i]=T_GO+.08+u;e=Wp+DV*(LS+.01);p[i]=(e[0]-r.uniform(0,.05),yy,e[1]+r.uniform(-.01,.09));v[i]=np.array([DV[0],0,DV[1]])*min(2.4,4.8*min(u,.5))*r.uniform(.25,1.)+r.normal(0,.30,3)
            elif k>.985:
                yy=r.uniform(-.4,1.15);e=Wp+DV*(LS+.01);p[i]=(e[0]-.005,yy,e[1]+.02);t0[i]=r.uniform(1.4,3.2);v[i]=[-.3,0,-.1]+r.normal(0,.08,3)
            else:
                o,fp,c0,side,ri,go,V=subs[r.integers(len(subs))];t=fp.tsp+(abs(r.normal(0,.05)) if r.random()<.45 else r.gamma(1.6,.16))-.02;t=min(t,1.95);a_,R=fp(t);b_,_=fp(t-.01);q=V[r.integers(len(V))]-c0;p[i]=a_+R@q*.9;t0[i]=t;v[i]=(a_-b_)/.01*r.uniform(.25,.85)+r.normal(0,.55,3)
        return p,v,t0
    N=36000;p,v,t0=emit(N,0);rad=np.clip(r.gamma(1.4,.00016,N)+.00014,0,.0009);bg_=r.random(N)<.035;rad[bg_]=r.uniform(.0007,.0015,bg_.sum());vt=np.clip(.55+rad*1500*r.uniform(.6,1.4,N),.5,2.2);me=bpy.data.meshes.new('EAVE_powder');me.from_pydata(p.tolist(),[],[]);wind=np.stack([.02+r.normal(0,.20,N),-.16+r.normal(0,.13,N),-vt],-1)
    attrs(me,v0=v,t0=t0,k=np.clip(9.81/vt,3.0,16),vT=wind,rad=rad,life=r.uniform(2.2,4.2,N),turb=np.clip(.9-vt*.2,.12,.8));o=bpy.data.objects.new('EAVE_snow_powder',me);COL[C].objects.link(o);o.parent=root;me.materials.append(MAT['w28_snow_powder']);ptsys(o,'EAVE_powder','w28_snow_powder',True)
    N=1500;p,v,t0=emit(N,1);sz=np.clip(r.gamma(1.4,.00055,N)+.0006,0,.0021);import bmesh;bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1.);iv=np.array([q.co[:] for q in bm.verts]);iF=[[l.index for l in f.verts] for f in bm.faces];bm.free();shp=[]
    for i in range(24):
        shp.append(np.concatenate([iv*r.uniform(.28,.62,3)*(1+.35*pn(iv[:,0]*1.7+i*5,iv[:,1]*1.7,iv[:,2]*1.7+k))[:,None]+r.normal(0,.42,3) for k in range(4)]))
    iF=[[q+k*len(iv) for q in f] for k in range(4) for f in iF];iv=np.tile(iv,(4,1))
    m=len(iv);off=np.concatenate([shp[i%24]*sz[i] for i in range(N)]);rp=lambda a:np.repeat(a,m,0);V=rp(p)+off;F=(np.array(iF)[None]+np.arange(N)[:,None,None]*m).reshape(-1,3);ax=r.normal(size=(N,3));ax/=np.linalg.norm(ax,axis=1)[:,None];vt=np.clip(.9+sz*900,1.,3.);wind=np.stack([np.full(N,-.1),np.full(N,-.15),-vt],-1)
    o=obj('EAVE_snow_crumbs',V,F,['w28_snow_fluff'],C,parent=root);o.visible_shadow=False;attrs(o.data,p0=rp(p),v0=rp(v*.8),t0=rp(t0),k=rp(9.81/vt),vT=rp(wind),life=rp(np.full(N,3.)),turb=rp(np.full(N,.05)),off=off,axis=rp(ax),spin=rp(r.normal(0,9,N)));ptsys(o,'EAVE_crumbs','w28_snow_fluff',False)
    mist(root)
def mist(root):
    """render script"""
    x0,x1,y0,y1,z0,z1=-3.0,-.16,-2.7,2.9,-3.2,3.55;V=[(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)];g=G('w28_snow_mist');g.N.remove(g.b);o=g.co();X=g.xyz(o);T=g.n('Value');T.name='T';t=T.outputs[0]
    u=g.m('MAXIMUM',g.m('SUBTRACT',t,T_GO+.22),0.);front=g.m('SUBTRACT',3.0,g.m('MULTIPLY',g.m('SUBTRACT',u,g.m('MULTIPLY',.30,g.m('SUBTRACT',1.,g.m('EXPONENT',g.m('DIVIDE',u,-.30))))),3.6))
    back=g.m('SUBTRACT',3.25,g.mul(g.m('MAXIMUM',g.m('SUBTRACT',u,.35),0.),1.05));ez=g.mul(g.ramp(X[2],front,g.m('ADD',front,.9)),g.ramp(X[2],g.m('ADD',back,.10),g.m('SUBTRACT',back,.75)))
    cx=g.m('SUBTRACT',-.95,g.mul(g.m('SQRT',u),.42));ex=g.ramp(g.m('ABSOLUTE',g.m('SUBTRACT',X[0],cx)),g.m('ADD',.42,g.mul(u,.32)),.02);ey=g.mul(g.ramp(X[1],-1.0,.05),g.ramp(X[1],1.85,.80))
    cm=g.n('CombineXYZ');g.put(cm.inputs[0],g.mul(u,.25));g.put(cm.inputs[1],g.mul(u,.20));g.put(cm.inputs[2],g.mul(u,1.5));ad=g.n('VectorMath',operation='ADD');g.L.new(o,ad.inputs[0]);g.L.new(cm.outputs[0],ad.inputs[1])
    n=g.noise(ad.outputs[0],1.9,5,.62,.5);d=g.ramp(n,.43,.72);d=g.mul(d,g.mul(ez,g.mul(ex,ey)));d=g.mul(d,g.mul(g.ramp(u,.0,.35),g.m('EXPONENT',g.m('DIVIDE',u,-1.35))));v=g.n('VolumeScatter');v.inputs['Color'].default_value=(.95,.96,.98,1);v.inputs['Anisotropy'].default_value=.45;k=g.n('Value');k.name='DENSITY';k.outputs[0].default_value=3.2;g.put(v.inputs['Density'],g.mul(d,k.outputs[0]))
    for l in list(g.out.inputs[0].links):g.L.remove(l)
    g.L.new(v.outputs[0],g.out.inputs['Volume']);MAT['w28_snow_mist']=g.mat;b=obj('EAVE_snow_mist',V,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],['w28_snow_mist'],'EAVE',parent=root);b.data.shade_flat();b.display_type='WIRE';b.visible_shadow=False
    for f,q in((0,0.),(180,6.)):t.default_value=q;t.keyframe_insert('default_value',frame=f)
    for f,h in((-1,True),(round((T_GO+.22)*FPS),False),(150,True)):
        for p in('hide_render','hide_viewport'):setattr(b,p,h);b.keyframe_insert(p,frame=f)

def _objs(name='EAVE'):return[o for c in bpy.data.collections if c.name.split('.')[0]==name for o in c.all_objects]
def slide(start_frame,col=None):
    """render script"""
    acts=set()
    for o in(col.all_objects if col else _objs()):
        r=o
        while r.parent and not r.name.startswith('EAVE_root'):r=r.parent
        sh=start_frame-r.get('start',0);ids=[(o,o.name)]
        if o.type=='MESH' and 'mist' in o.name:ids.append((o.data.materials[0].node_tree,'m'))
        for idb,_ in ids:
            a=idb.animation_data and idb.animation_data.action
            if not a or a in acts:continue
            acts.add(a)
            for fc in _fcs(idb):
                n=len(fc.keyframe_points);co=np.empty(n*2,'f')
                for at in('co','handle_left','handle_right'):fc.keyframe_points.foreach_get(at,co);co[::2]+=sh;fc.keyframe_points.foreach_set(at,co)
                fc.update()
        for m in o.modifiers:
            if m.type=='NODES' and m.node_group and 'START' in m.node_group.nodes:m.node_group.nodes['START'].outputs[0].default_value=start_frame
    for o in(col.all_objects if col else _objs()):
        if o.name.startswith('EAVE_root'):o['start']=start_frame
    return dict(crack=start_frame,go=start_frame+round(T_GO*FPS),past_window=(start_frame+round((T_GO+.35)*FPS),start_frame+round(1.95*FPS)),mist_until=start_frame+140)
def place(north=False,eave_=True,window_=True,hide_old=True):
    """render script"""
    D=bpy.data;sc=bpy.context.scene;want=(['WINDOW'] if window_ else[])+(['EAVE'] if eave_ else[])
    with D.libraries.load(OUT) as(a,b):b.collections=want
    out={}
    for c in b.collections:sc.collection.children.link(c);[out.__setitem__(k,o) for o in c.objects for k,n in(('hingeL','WINDOW_hingeL'),('hingeR','WINDOW_hingeR'),('snow','WINDOW_sillsnow'),('root','WINDOW_root'),('eave','EAVE_root')) if o.name.split('.')[0]==n]
    if hide_old and window_ and '窗' in D.collections:
        for o in list(D.collections['窗'].all_objects):
            if o and (north or sum((o.matrix_world@__import__('mathutils').Vector(q)).y for q in o.bound_box)<0):o.hide_render=o.hide_viewport=True
    if north and window_:
        with D.libraries.load(OUT) as(a,b):b.collections=['WINDOW']
        c=b.collections[0];sc.collection.children.link(c)
        for o in c.objects:
            if o.name.startswith('WINDOW_root'):o.location.y=1.65
    return out
def sweep_snow(v=1.0):
    for o in _objs('WINDOW'):
        if o.name.startswith('WINDOW_sillsnow'):o.data.shape_keys.key_blocks['swept'].value=v
def street(energy=1.0,col=(1.,.70,.44)):
    """render script"""
    from mathutils import Vector
    out=[];c=bpy.data.collections.new('w28_lit')
    for o in _objs('WINDOW')+_objs('EAVE'):
        if o.name not in c.objects:c.objects.link(o)
    for n,p,t,e,s in(('w28_street',(-8.6,-2.6,-3.2),(-5.3,-1.6,2.7),190.,2.2),('w28_street2',(-7.2,1.8,-2.6),(-5.2,-1.2,2.4),50.,1.2)):
        d=bpy.data.lights.new(n,'AREA');d.energy=e*energy;d.color=col;d.size=s;d.shape='DISK';o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);o.location=p;o.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;o.light_linking.receiver_collection=c;out.append(o)
    return out
def materials():
    pr=bpy.data.images.load(WK+'/prints.png');pr.colorspace_settings.name='Non-Color'
    MAT.update({m.name:m for m in(m_paint(),m_brass(),m_glass(),m_glass_in(0,pr),m_glass_in(1,pr),m_clear('w28_water',1.333,.0,(.98,.99,.99)),m_clear('w28_ice_glass',1.31,.06,(.975,.985,.99),.75),m_snow(),m_snow('w28_snow_eave',1.5,True),m_stone(),m_lead(),m_marble(),m_powder(),m_fluff())})
def build():
    import subprocess
    if not os.path.exists(WK+'/prints.png') or '--tex' in sys.argv:subprocess.run(['nice','-n','10','python3',os.path.abspath(__file__),'--tex'],check=True)
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.fps=30
    for n in('WINDOW','EAVE'):COL[n]=bpy.data.collections.new(n);sc.collection.children.link(COL[n])
    materials();r1=empty('WINDOW_root','WINDOW',ROOT);window(r1);r2=empty('EAVE_root','EAVE',ROOT);eave(r2)
    for o in _objs():
        for idb in(o,o.data.materials[0].node_tree if 'mist' in o.name else None):
            for fc in(_fcs(idb) if idb else()):
                for k in fc.keyframe_points:k.interpolation='CONSTANT' if fc.data_path.startswith('hide') else 'LINEAR'
    r2['start']=0;slide(100001);sc.frame_set(1);bpy.context.view_layer.update()
    for n in('WINDOW','EAVE'):print('FACES',n,sum(len(o.data.polygons) for o in COL[n].objects if o.type=='MESH'),'objs',len(COL[n].objects))
    bpy.ops.file.pack_all();os.makedirs(os.path.dirname(OUT),exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True);print('SIZE',os.path.getsize(OUT)/1e6,'MB')
if __name__=='__main__':
    if bpy is None:textures()
    else:build()
