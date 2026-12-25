"""render script"""
import bpy,math,os
import numpy as np
from mathutils import Vector as V,Matrix
from p23_liushen import NT,liushen,part
TAU=math.tau;D=bpy.data;EV=1.05;BED=math.radians(35);COIL=(.30,.13);LAMP=(-.45,.95,.60)
sm=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
def wob(x,wl,seed,n=7):
    """render script"""
    r=np.random.default_rng(seed);x=np.asarray(x,float);return sum(np.sin(x*TAU/wl*r.uniform(.5,1.7)+r.uniform(0,TAU)) for _ in range(n))/math.sqrt(n)*.8
class B:
    """render script"""
    def __init__(s):s.v=[];s.f=[];s.a={};s.m=[];s.n=0
    def add(self,co,f,mat=0,**at):
        co=np.asarray(co,float).reshape(-1,3);f=np.asarray(f,int)
        if f.shape[1]==3:f=np.c_[f,np.full(len(f),-1)]
        self.v.append(co);self.f.append(np.where(f<0,-1,f+self.n));self.m.append(np.full(len(f),mat))
        for k in set(at)|set(self.a):
            if k not in self.a:self.a[k]=[np.zeros(self.n)]
            x=np.asarray(at.get(k,0.),float);self.a[k].append(np.full(len(co),float(x)) if x.ndim==0 else x.ravel())
        self.n+=len(co)
    def obj(s,name,root,mats,smooth=True):
        co=np.vstack(s.v);F=np.vstack(s.f);me=D.meshes.new(name);cnt=np.where(F[:,3]<0,3,4);lp=F[F>=0]
        me.vertices.add(len(co));me.vertices.foreach_set('co',co.astype(np.float32).ravel());me.loops.add(len(lp));me.loops.foreach_set('vertex_index',lp.astype(np.int32));me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.r_[0,np.cumsum(cnt)[:-1]].astype(np.int32))
        for m in mats:me.materials.append(m)
        me.polygons.foreach_set('material_index',np.concatenate(s.m).astype(np.int32));me.update(calc_edges=True);me.polygons.foreach_set('use_smooth',np.full(len(F),smooth))
        for k,x in s.a.items():me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',np.concatenate(x).astype(np.float32))
        o=D.objects.new(name,me);bpy.context.scene.collection.objects.link(o);o.parent=root;return o
def grid(n,m,wrap=False):
    """render script"""
    i,j=np.meshgrid(np.arange(n-1),np.arange(m if wrap else m-1),indexing='ij');j2=(j+1)%m;return np.stack([i*m+j,i*m+j2,(i+1)*m+j2,(i+1)*m+j],-1).reshape(-1,4)
def fan_f(m):return [[m,j,(j+1)%m] for j in range(m)]
def tube(P,r,k=10,flat=1.,up=(0,0,1)):
    """render script"""
    P=np.asarray(P,float);up=np.asarray(up,float);T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1)[:,None];U=up-T*(T@up)[:,None];U/=np.maximum(np.linalg.norm(U,axis=1),1e-6)[:,None];W=np.cross(T,U);r=np.broadcast_to(np.asarray(r,float),(len(P),)).copy()
    P=np.vstack([P[:1],P,P[-1:]]);U=np.vstack([U[:1],U,U[-1:]]);W=np.vstack([W[:1],W,W[-1:]]);r=np.r_[r[0]*.02,r,r[-1]*.02];a=np.arange(k)/k*TAU
    return P[:,None]+(W[:,None]*np.cos(a)[None,:,None]+U[:,None]*(np.sin(a)*flat)[None,:,None])*r[:,None,None],grid(len(P),k,True)
def lathe(prof,k=72):
    p=np.asarray(prof,float);a=np.arange(k)/k*TAU;return np.stack([p[:,0][:,None]*np.cos(a),p[:,0][:,None]*np.sin(a),np.repeat(p[:,1][:,None],k,1)],-1),grid(len(p),k,True)
def dense(p,n):
    """render script"""
    p=np.asarray(p,float);d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];u=np.linspace(0,d[-1],n);p=np.c_[np.interp(u,d,p[:,0]),np.interp(u,d,p[:,1])]
    for _ in range(2):p[1:-1]=p[:-2]*.25+p[1:-1]*.5+p[2:]*.25
    return p
def rot(co,rx=0,ry=0,rz=0,at=(0,0,0)):
    M=np.array(Matrix.Rotation(rz,3,'Z')@Matrix.Rotation(ry,3,'Y')@Matrix.Rotation(rx,3,'X'));return np.asarray(co).reshape(-1,3)@M.T+np.asarray(at,float)

def mat(n):m=D.materials.new('LOOK夏_'+n);m.use_nodes=True;m.node_tree.nodes.clear();return m,NT(m)
def out(t,s):t.n('ShaderNodeOutputMaterial',None,ins={0:s})
def mix(t,f,a,b):return t.n('ShaderNodeMix',2,ins={0:f,6:a,7:b},data_type='RGBA')
NAMES={'c':'Base Color','r':'Roughness','n':'Normal','s':'Specular IOR Level','sss':'Subsurface Weight','ss':'Subsurface Scale','sr':'Subsurface Radius','me':'Metallic','ec':'Emission Color','es':'Emission Strength'}
def pr(t,**k):return t.n('ShaderNodeBsdfPrincipled',ins={NAMES[a]:b for a,b in k.items()})
def vec(t,x,y,z=0.):return t.n('ShaderNodeCombineXYZ',ins={0:x,1:y,2:z})
def scan(t,f,co,k):return t.n('ShaderNodeSeparateColor',ins={0:t.img(f,t.n('ShaderNodeMapping',ins={0:co,'Scale':(k,k,k)}),True)})
def mat_bamboo():
    """render script"""
    m,t=mat('竹');u,w,nd,i,brk=(t.attr(k) for k in('u','w','nd','id','brk'));A=lambda a,b:t.m('ADD',a,b);X=lambda a,b:t.m('MULTIPLY',a,b);U=A(u,X(i,37.));co=t.n('ShaderNodeTexCoord','Object');aw=t.m('ABSOLUTE',w)
    fib=t.noise(vec(t,X(U,9.),X(w,16.),X(i,50.)),1.,5,0,.62);fine=t.noise(vec(t,X(U,30.),X(w,70.),X(i,50.)),1.,3);big=t.noise(co,7.,4,.6);blot=t.noise(vec(t,X(U,26.),X(w,1.4),X(i,50.)),1.,4,.5)
    wn=t.n('ShaderNodeTexWhiteNoise',ins={'W':i},noise_dimensions='1D');sc=scan(t,'scratches_2k.jpg',co,2.6)
    c=mix(t,wn,(.30,.135,.040,1),(.46,.255,.085,1));c=mix(t,t.mr(fib,.35,.70),c,(.20,.075,.020,1));c=mix(t,X(t.mr(fine,.45,.75),.45),c,(.10,.040,.014,1))
    c=mix(t,X(t.mr(blot,.60,.74),.55),c,(.075,.030,.012,1));c=mix(t,X(t.mr(big,.42,.66),.5),c,(.16,.062,.020,1))
    ed=t.mr(aw,.72,1.);dst=X(t.mr(aw,.80,.97),t.mr(t.noise(co,55.,5,0,.65),.36,.60));c=mix(t,X(ed,.75),c,(.030,.014,.007,1));c=mix(t,X(t.mr(t.m('ABSOLUTE',nd),.0042,.0008),.8),c,(.055,.022,.010,1));c=mix(t,X(t.mr(sc,.35,.8),.30),c,(.52,.34,.15,1));c=mix(t,brk,c,(.55,.37,.17,1));c=mix(t,X(dst,.8),c,(.150,.120,.090,1))
    sw=t.m('MULTIPLY',t.mr(t.noise(co,16.,5,1.4,.6),.53,.60),t.mr(t.noise(co,5.,2),.42,.56));c=mix(t,X(sw,.55),c,(.050,.021,.009,1))
    ck=t.m('ABSOLUTE',t.m('SUBTRACT',w,X(t.m('SUBTRACT',t.noise(vec(t,X(U,3.),X(i,50.),5.),1.,3),.5),2.2)));cr=X(t.mr(ck,.055,.012),t.mr(t.noise(vec(t,X(U,4.),X(i,50.),9.),1.,1),.56,.62));c=mix(t,cr,c,(.008,.004,.002,1))
    ro=A(A(.13,X(t.mr(big,.35,.65),.17)),A(X(fib,.16),A(A(X(dst,.45),X(sw,.16)),X(brk,.45))));h=A(A(X(fib,.55),X(fine,.40)),A(X(cr,-4.),X(sc,-.35)));out(t,pr(t,c=c,r=ro,n=t.bump(h,.00035,.75)));return m
def mat_simple(n,c,r=.6,**k):m,t=mat(n);out(t,pr(t,c=(*c,1),r=r,**k));return m
def mat_coil():
    """render script"""
    m,t=mat('蚊香');s=t.attr('s');co=t.n('ShaderNodeTexCoord','Object');a=t.noise(co,1400.,4);b=t.noise(co,260.,4);sj=t.m('ADD',s,t.m('MULTIPLY',t.m('SUBTRACT',b,.5),2.2))
    c=mix(t,a,(.030,.026,.014,1),(.068,.056,.030,1));c=mix(t,t.mr(sj,4.5,1.2),c,(.012,.009,.007,1));c=mix(t,t.mr(sj,-.6,-1.8),c,mix(t,t.mr(t.m('ADD',t.m('MULTIPLY',a,.6),t.m('MULTIPLY',b,.4)),.36,.62),(.085,.075,.068,1),(.50,.475,.44,1)))
    g=t.m('MULTIPLY',t.m('MULTIPLY',t.mr(sj,1.4,.3),t.mr(sj,-2.4,-.7)),t.m('ADD',.08,t.mr(a,.42,.66)))
    out(t,pr(t,c=c,r=.92,s=.2,n=t.bump(t.m('ADD',a,t.m('MULTIPLY',b,.8)),.0005,.9),ec=mix(t,g,(1.,.030,.002,1),(1.,.13,.012,1)),es=t.m('MULTIPLY',g,t.attr('glow','OBJECT'))));return m
def mat_enamel():
    """render script"""
    m,t=mat('搪瓷');X=lambda a,b:t.m('MULTIPLY',a,b);co=t.n('ShaderNodeTexCoord','Object');n=t.noise(co,95.,5,.4,.55);n2=t.noise(co,22.,4);k=t.m('ADD',n,X(t.attr('chip'),.215));ch=t.mr(k,.735,.750);rm=t.mr(t.m('ADD',t.attr('rim'),X(t.m('SUBTRACT',n2,.5),.35)),.45,.55)
    c=mix(t,n2,(.60,.565,.48,1),(.70,.68,.61,1));c=mix(t,X(t.mr(scan(t,'stains_2k.jpg',co,7),.25,.8),.45),c,(.30,.20,.10,1));c=mix(t,rm,c,(.010,.018,.055,1));c=mix(t,X(t.mr(k,.690,.735),.6),c,(.20,.085,.030,1));c=mix(t,ch,c,mix(t,n,(.010,.008,.007,1),(.085,.034,.014,1)))
    out(t,pr(t,c=c,r=t.m('ADD',t.m('ADD',.13,X(ch,.6)),X(n2,.12)),n=t.bump(t.m('ADD',X(ch,-1.),X(n2,.6)),.0009,1.),s=.6));return m
def mat_tin():
    m,t=mat('铁片');a=t.noise(t.n('ShaderNodeTexCoord','Object'),240.,6,.5,.62);r=t.mr(a,.42,.58);out(t,pr(t,c=mix(t,r,(.32,.30,.28,1),(.090,.032,.012,1)),r=t.m('ADD',.30,t.m('MULTIPLY',r,.5)),me=t.m('SUBTRACT',1.,r),n=t.bump(a,.0002,.6)));return m
def mat_melon():
    """render script"""
    m,t=mat('西瓜');X=lambda a,b:t.m('MULTIPLY',a,b);co=t.n('ShaderNodeTexCoord','Object');de=t.attr('de');fl=t.attr('fl');g=t.noise(co,520.,3);b=t.noise(co,60.,4,.4);d=t.m('ADD',de,X(t.m('SUBTRACT',b,.5),5.))
    c=mix(t,b,(.50,.030,.022,1),(.66,.085,.050,1));c=mix(t,X(t.mr(g,.52,.72),.35),c,(.80,.24,.16,1));c=mix(t,t.mr(d,16.,8.5),c,(.72,.40,.26,1));c=mix(t,t.mr(d,9.5,5.5),c,(.66,.68,.42,1));c=mix(t,t.mr(de,2.0,.9),c,(.045,.085,.022,1))
    st=t.noise(t.n('ShaderNodeMapping',ins={0:co,'Scale':(9,46,46)}),1.,4,1.2);c=mix(t,fl,mix(t,t.mr(st,.46,.56),(.012,.030,.009,1),(.085,.125,.035,1)),c)
    out(t,pr(t,c=c,r=t.m('ADD',t.m('ADD',.16,X(g,.26)),X(b,.16)),sss=X(fl,.55),ss=.006,sr=(1.,.22,.12),n=t.bump(t.m('ADD',X(g,.8),X(b,2.)),.0009,t.m('ADD',.10,X(fl,.75)))));return m
def mat_fan():
    """render script"""
    m,t=mat('蒲扇');X=lambda a,b:t.m('MULTIPLY',a,b);r,ph=t.attr('rr'),t.attr('ph');a=t.noise(vec(t,X(r,14.),X(ph,11.)),1.,4);i=t.n('ShaderNodeTexWhiteNoise',ins={'W':t.m('FLOOR',ph)},noise_dimensions='1D');b=t.noise(t.n('ShaderNodeTexCoord','Object'),26.,5,.5)
    c=mix(t,i,(.40,.27,.115,1),(.54,.40,.20,1));c=mix(t,X(t.mr(a,.45,.72),.55),c,(.25,.14,.050,1));c=mix(t,X(t.mr(b,.55,.72),.7),c,(.17,.085,.030,1));vn=t.mr(t.m('ABSOLUTE',t.m('SUBTRACT',t.m('FRACT',t.m('ADD',ph,.5)),.5)),.10,.02);c=mix(t,X(vn,.6),c,(.62,.45,.22,1));fv=t.noise(vec(t,X(r,3.),X(ph,46.)),1.,2);c=mix(t,X(t.mr(fv,.52,.66),.35),c,(.20,.11,.040,1));n=t.bump(t.m('ADD',t.m('ADD',a,X(fv,.7)),X(vn,1.2)),.0005,.8)

    hole=X(t.mr(t.m('ABSOLUTE',t.m('SUBTRACT',t.m('FRACT',ph),t.m('ADD',.5,X(t.m('SUBTRACT',a,.5),.25)))),.085,.06),X(t.m('GREATER_THAN',i,.86),t.m('GREATER_THAN',r,t.m('ADD',.12,X(i,.05)))))
    s=t.n('ShaderNodeMixShader',ins={0:.32,1:pr(t,c=c,r=t.m('ADD',.42,X(b,.25)),s=.35,n=n),2:t.n('ShaderNodeBsdfTranslucent',ins={0:t.v('MULTIPLY',c,(1.,.72,.42)),1:n})});out(t,t.n('ShaderNodeMixShader',ins={0:hole,1:s,2:t.n('ShaderNodeBsdfTransparent')}));return m
def mat_smoke():
    """render script"""
    m,t=mat('烟');g=t.n('ShaderNodeNewGeometry',None);cs=t.m('MAXIMUM',t.m('ABSOLUTE',t.v('DOT_PRODUCT',g.outputs['True Normal'],g.outputs['Incoming'],out=1)),.07);al=t.m('SUBTRACT',1.,t.m('EXPONENT',t.m('MULTIPLY',t.m('DIVIDE',t.attr('tau'),cs),-1.)))
    s=t.n('ShaderNodeAddShader',ins={0:t.n('ShaderNodeBsdfTranslucent',ins={0:(.80,.80,.80,1),'Normal':g.outputs['Incoming']}),1:t.n('ShaderNodeBsdfDiffuse',ins={0:(.2,.2,.2,1),'Normal':g.outputs['Incoming']})});out(t,t.n('ShaderNodeMixShader',ins={0:t.m('MINIMUM',al,.85),1:t.n('ShaderNodeBsdfTransparent'),2:s}));return m
def mat_emit(n,c,e,k=None):m,t=mat(n);out(t,t.n('ShaderNodeEmission',ins={0:(*c,1),1:e if k is None else t.m('MULTIPLY',t.attr(k,'OBJECT'),e)}));return m
def mat_water():m,t=mat('水珠');lp=t.n('ShaderNodeLightPath',None);out(t,t.n('ShaderNodeMixShader',ins={0:t.m('MAXIMUM',lp.outputs['Is Shadow Ray'],lp.outputs['Is Diffuse Ray']),1:t.n('ShaderNodeBsdfGlass',ins={'IOR':1.34,'Color':(1.,.86,.80,1)}),2:t.n('ShaderNodeBsdfTransparent',ins={0:(.92,.82,.76,1)})}));return m

def slat(b,y0,wid,x0,x1,z0,seed,node0,cut=0):
    """render script"""
    r=np.random.default_rng(seed);ns=node0+np.arange(-6,9)*r.uniform(.26,.34);X=np.arange(x0,x1,.009)
    for n in ns:X=np.r_[X,n+np.array([-.006,-.004,-.0025,-.0012,0,.0012,.0025,.004,.006])]
    if cut:X=np.r_[X,(x1 if cut>0 else x0)-cut*np.linspace(0,.03,14)]
    X=np.unique(np.round(X[(X>=x0)&(X<=x1)],5));h=wid/2;w=np.array([-1.,-.985,-.93,-.80,-.55,-.28,0,.28,.55,.80,.93,.985,1.]);zc=np.array([-2.6,-1.35,-.62,-.22,0,0,0,0,0,-.22,-.62,-1.35,-2.6])*1e-3-(w*h)**2/(2*.030)
    w=np.r_[w,.9,-.9];zc=np.r_[zc,-.0046,-.0046];m=len(w);nd=X[:,None]-ns[None];nd=nd[np.arange(len(X)),np.abs(nd).argmin(1)]
    ridge=.00095*np.exp(-(nd/.0016)**2)-.00040*np.exp(-((nd-.0032)/.0013)**2)+.00045*np.exp(-((nd-.0068)/.0013)**2);P=np.empty((len(X),m,3));P[...,0]=X[:,None];P[...,1]=(y0+.0011*wob(X,.55,seed)+.0004*wob(X,.09,seed+1))[:,None]+w*h*(1+.018*wob(X,.12,seed+4))[:,None]
    P[...,2]=(z0+.0009*wob(X,.6,seed+2)+.00025*wob(X,.07,seed+3))[:,None]+zc+ridge[:,None]*np.clip(1.15-np.abs(w),0,1)*(np.arange(m)<13);bk=np.zeros((len(X),m))
    if cut:
        jag=.004+.010*np.abs(wob(np.arange(m)*1.,3.1,seed+7))+r.uniform(0,.006,m);jag[13:]=jag[[10,2]];t=np.clip(1-np.abs(X-(x1 if cut>0 else x0))/.03,0,1)[:,None];P[...,0]-=cut*jag*t**2;P[...,2]+=t**2*r.uniform(-.0016,.0022,m);bk=sm(t*np.ones(m),.45,.85)
    i=seed*.137%1;b.add(P,grid(len(X),m,True),u=np.repeat(X,m),w=np.tile(np.r_[w[:13],1,-1],len(X)),nd=np.repeat(nd,m),id=i,brk=bk)
    for row in(0,len(X)-1):b.add(np.vstack([P[row],P[row].mean(0)]),fan_f(m),u=X[row],w=.3,nd=.1,id=i,brk=.8 if cut else 0)
def pole(b,p0,p1,rad,seed):
    p0,p1=np.array(p0,float),np.array(p1,float);L=np.linalg.norm(p1-p0);r=np.random.default_rng(seed);s=np.arange(0,L,.006);ns=np.arange(-1,12)*.225+r.uniform(0,.2)
    for n in ns:s=np.r_[s,n+np.array([-.005,-.003,-.0015,0,.0015,.003,.005])]
    s=np.unique(np.round(s[(s>=0)&(s<=L)],5));nd=s[:,None]-ns[None];nd=nd[np.arange(len(s)),np.abs(nd).argmin(1)];rr=rad*(1+.02*wob(s,.4,seed))+.0016*np.exp(-(nd/.0025)**2)-.0007*np.exp(-((nd-.005)/.002)**2)
    P=p0+(p1-p0)*(s/L)[:,None];P[:,2]+=.002*wob(s,.7,seed+1);k=26;c,f=tube(P,rr,k);b.add(c,f,u=np.repeat(np.r_[s[0],s,s[-1]],k),w=np.tile(np.abs(np.arange(k)/k*2-1)*1.5-.75,len(s)+2),nd=np.repeat(np.r_[nd[0],nd,nd[-1]],k),id=seed*.31%1)
def bed(R):
    b=B();r=np.random.default_rng(23);y=-.352;i=0;node=.05;GA=[];x0,x1=-.62,1.02
    while y<.90:
        wid=r.uniform(.0165,.0215);z=-.0006+r.uniform(-.0007,.0007);node=node+r.choice([.0,.012,.02,.13,-.09])+r.uniform(-.004,.004) if i%3 else r.uniform(-.2,.2);c=y+wid/2
        if i==7:slat(b,c,wid,x0,.275,z,105,node,1);slat(b,c+.0012,wid,.318,x1,z-.0014,105,node,-1)
        elif i==11:slat(b,c,wid,x0,.135,z,111,node,1);slat(b,c-.0008,wid,.150,x1,z+.0010,111,node,-1)
        elif i==19:slat(b,c,wid,x0,.60,z,113,node,1)
        else:slat(b,c,wid,x0,x1,z,100+i,node)
        g=r.uniform(.0012,.0032);GA.append(y+wid+g/2);y+=wid+g;i+=1
    pole(b,(-.62,-.378,.003),(1.10,-.378,.003),.0205,41);pole(b,(1.045,-.42,.004),(1.045,.95,.004),.021,42)
    for k,x in enumerate((-.35,.08,.52,.90)):pole(b,(x,-.37,-.0215),(x,.90,-.0215),.0155,50+k)
    o=b.obj('夏_竹凉床',R,[mat_bamboo()]);o.rotation_euler.z=BED;o['缝']=[g for g in GA if g<.35];return o

def coil(R):
    pit=.0112;turn=3.75;th=np.r_[np.linspace(.7,turn*TAU-.62,760),np.linspace(turn*TAU-.62,turn*TAU,260)[1:]];rr=.0065+pit*th/TAU;tip0=math.radians(-128);ds=np.r_[0,np.cumsum(np.hypot(np.diff(rr),rr[1:]*np.diff(th)))]*1000;s=ds[-1]-16.5-ds
    a=th+tip0-turn*TAU;q=np.clip(-s,0,99);P=np.c_[rr*np.cos(a),rr*np.sin(a),.0004*wob(ds,60,3)-.00085*(q/6)**1.9];P[:,:2]*=(1-.0060*(q/6)**2)[:,None]
    N=np.c_[np.cos(a),np.sin(a),0*a];k=26;an=np.arange(k)/k*TAU;se=lambda x:np.sign(x)*np.abs(x)**.55;ash=sm(-s,0,2.);rg=np.random.default_rng(5);W=.0030*(1-.18*ash)*(1+.03*wob(ds,9,8)*(1+3*ash));H=.0021*(1-.10*ash)*(1+.03*wob(ds,7,9)*(1+3*ash));W[:14]*=np.linspace(1.9,1,14)
    C=P[:,None]+N[:,None]*(W[:,None]*se(np.cos(an)))[...,None];C[...,2]+=H[:,None]*se(np.sin(an));

    cq=np.r_[3.1,5.0,7.6,9.1,11.7,13.9]
    cd=np.zeros((len(a),k))
    for j,c_ in enumerate(cq):cd+=(.34 if j%2 else .20)*np.exp(-((q[:,None]-c_-.45*np.sin(an+j*1.9)-.25*np.sin(3*an+j))/.17)**2)
    G3=C.reshape(-1,3)*1000;nz=sum(np.sin(G3@(w_:=rg.normal(size=3)*f_)+rg.uniform(0,TAU))/f_**.8 for f_ in(1.2,2.,3.2,4.6,6.) for _ in range(5)).reshape(len(a),k);ce=P[:,None];C=ce+(C-ce)*(1-ash[:,None]*(cd+.085*nz)-.012*nz)[...,None]
    seg=np.searchsorted(cq,q);C+=(ash[:,None]*np.c_[np.array([0,.10,-.16,.20,-.12,.26,-.2])[seg],np.array([0,-.12,.14,-.05,.22,-.15,.1])[seg],np.array([0,.05,-.12,.10,-.18,.05,-.25])[seg]]/1000)[:,None]
    en_=np.clip((q-15.)/1.5,0,1)[:,None]*(.6+.5*np.sin(an*2+1)+.35*np.sin(an*5));C+=np.gradient(P,axis=0)[:,None]/np.linalg.norm(np.gradient(P,axis=0),axis=1)[:,None,None]*(-.0011*en_)[...,None]
    b=B();b.add(C,grid(len(a),k,True),s=np.repeat(s,k))
    for row in(0,len(a)-1):b.add(np.vstack([C[row],C[row].mean(0)]),fan_f(k),s=s[row])
    M=Matrix.Translation((0,0,.0285))@Matrix.Rotation(math.radians(3.2),4,'X')@Matrix.Rotation(math.radians(-2.5),4,'Y');E=D.objects.new('夏_蚊香根',None);bpy.context.scene.collection.objects.link(E);E.parent=R;E.location=(*COIL,.0005)
    mc=mat_coil();o=b.obj('夏_蚊香',E,[mc]);o.matrix_local=M;o['glow']=1.;b=B()
    for i in range(34):
        big=i<7;l=rg.uniform(.003,.011) if big else rg.uniform(.0006,.002);aa=tip0+rg.normal(.45,.42);q=np.array([.046*math.cos(aa),.046*math.sin(aa)])+rg.normal(0,.0035,2);d=rg.uniform(0,TAU);u=np.linspace(-.5,.5,7);v,f=tube(np.c_[q[0]+u*l*math.cos(d),q[1]+u*l*math.sin(d),np.full(7,.0043)],(.0021 if big else l*.4)*(1+.15*rg.normal(size=7)),9,.75);b.add(v,f,s=-9.)
    b.obj('夏_香灰',E,[mc]);b=B();u=np.linspace(-1,1,31);strip=lambda f_:np.stack([f_(s1,s2) for s1,s2 in((-1,-1),(1,-1),(1,1),(-1,1))],1)
    for d,hh in((.5,0.),(.5+TAU/4,.0006)):b.add(rot(strip(lambda s1,s2:np.c_[u*.034,s1*.0046*(1+.25*u**2),.0042+.0085*(1-u**2)+hh+s2*.00025]),rz=d),grid(31,4,True))
    v=np.linspace(0,1,14);b.add(rot(strip(lambda s1,s2:np.c_[.006*(1-v)**3+s2*.0003,s1*(.0028*(1-v)**.7+.0002),.0125+v*.024]),rz=.5),grid(14,4,True));b.obj('夏_铁片架',E,[mat_tin()],False)
    p=dense([(0,.0030),(.02,.0030),(.040,.0031),(.050,.0036),(.056,.0055),(.062,.0098),(.0685,.0140),(.0725,.0158),(.0745,.0163),(.0756,.0158),(.0754,.0149),(.072,.0140),(.066,.0110),(.060,.0062),(.055,.0022),(.049,.0004),(.045,.0),(.043,.0008),(.02,.0012),(0,.0012)],120)
    v,f=lathe(p,120);an=np.arctan2(v[...,1],v[...,0]);rd=np.hypot(v[...,0],v[...,1]);v[...,2]+=.0005*np.sin(2*an+.7)*(rd/.075)**2+.00035*np.sin(5*an+2)*sm(rd,.055,.075);en=mat_enamel();b=B();b.add(v,f[:,::-1],rim=sm(rd,.0705,.0722),chip=sm(rd,.066,.075)+sum(w_*np.exp(-(((an-a_+math.pi)%TAU-math.pi)*rd/d_)**2-((rd-r_)/d_)**2) for a_,r_,d_,w_ in((-2.35,.0725,.0055,1.),(-1.92,.0745,.0035,.9),(2.75,.071,.0060,1.),(-2.75,.050,.0026,1.1),(-1.2,.073,.0050,1.))));b.obj('夏_搪瓷碟',E,[en])
    return en,V(E.location)+M@V(P[np.abs(s).argmin()]+[0,0,.0022]),o
def mug(R,en,at):
    p=dense([(0,.0025),(.030,.0025),(.038,.004),(.0425,.010),(.0435,.02),(.0438,.08),(.0442,.0855),(.0458,.0872),(.0468,.0862),(.0462,.0845),(.0450,.080),(.0448,.02),(.0437,.009),(.039,.0022),(.036,.0),(.033,.0010),(0,.0012)],150)
    v,f=lathe(p,96);b=B();z=v[...,2];b.add(v,f[:,::-1],rim=sm(z,.0815,.0830),chip=np.maximum(sm(z,.078,.087),1-sm(z,0,.012)));a=np.linspace(-1.45,1.45,40);hv,hf=tube(np.c_[.0425+.030*np.cos(a)**.8,0*a,.046+.028*np.sin(a)],.0048,12,.55,(0,1,0));b.add(hv,hf,rim=1.,chip=.5);o=b.obj('夏_搪瓷缸',R,[en]);o.location=at;o.rotation_euler.z=.3;return o

def fan(R):
    """render script"""
    n=62;sub=6;A=np.linspace(math.radians(-147),math.radians(147),n*sub+1);ph=np.arange(n*sub+1)/sub;c=.118;Ra=.155*(1+.012*wob(A,1.3,4)+.006*wob(A,.25,5));edge=c*np.cos(A)+np.sqrt(np.maximum(Ra**2-(c*np.sin(A))**2,0));t=np.linspace(0,1,46)**.8*.985+.015
    jr=np.random.default_rng(31).uniform(0,1,n+1)[np.minimum(ph.astype(int),n)];bad=sm(A,-1.78,-1.66)*sm(A,-1.02,-1.14);edge=edge*(1-bad*(.025+.10*jr**2+.018*np.abs(wob(ph,.7,33))));rad=edge[:,None]*t;fold=np.abs((ph%1)-.5)*2-.5;amp=np.minimum(rad*.022,.0030)*(1-.45*sm(t,.8,1.))*(1+.4*wob(ph,7,6))[:,None];x=rad*np.sin(A)[:,None];y=rad*np.cos(A)[:,None]
    z=fold[:,None]*amp*2+.55*x**2+.22*(y-.1)**2+.0035*wob(A,1.6,9)[:,None]*t**2+.0016*wob(ph,5,10)[:,None]*t**3;P=np.stack([x,y,z],-1);b=B();b.add(P,grid(len(A),46),rr=rad,ph=np.repeat(ph,46))
    e=P[:,-1];e=np.stack([np.convolve(np.pad(e[:,i],4,'edge'),np.ones(9)/9,'valid') for i in range(3)],-1);
    for m_ in(A<-1.72,A>-1.08):q=e[m_].copy();u=np.linspace(0,1,len(q));lo=np.exp(-((1-u) if m_[0] else u)/.018);q+=np.c_[-.004*lo,-.006*lo,.007*lo];v,f=tube(q,.0024*(1+.10*wob(A[m_],.2,12)),10,.62);b.add(v,f,1)
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(e,axis=0),axis=1))]
    for q in np.arange(.004,s[-1]-.004,.0095):
        at=lambda q:np.array([np.interp(q,s,e[:,j]) for j in range(3)]);p=at(q)
        if -1.76<math.atan2(p[0],p[1])<-1.04:continue
        d=at(q+.003)-p;d/=np.linalg.norm(d);inn=np.array([0,c,p[2]])-p;inn/=np.linalg.norm(inn);k=np.linspace(-.2,1.2,9)*math.pi;v,f=tube(p+inn*.0004+np.outer(np.cos(k),inn)*.0036+np.outer(np.sin(k),[0,0,1])*.0025+np.outer(k*.0004,d),.00042,5,1.,d);b.add(v,f,2)
    u=np.linspace(0,1,50);v,f=tube(np.c_[.004*np.sin(u*2.2),.055-.215*u,.0022*(1-u)+.0035*np.sin(u*3)],np.interp(u,[0,.10,.28,.6,1],[.0015,.0045,.0085,.0068,.0078]),14,.5);b.add(v,f,3,u=np.repeat(np.r_[0,u,1]*.2,14),w=np.tile(np.cos(np.arange(14)/14*TAU)*.7,52),nd=.1,id=.43)
    return b.obj('夏_蒲扇',R,[mat_fan(),mat_simple('扇边',(.23,.125,.045),.55),mat_simple('扇线',(.33,.27,.19),.9),D.materials['LOOK夏_竹']])

def seed_mesh(r,L=.0046):
    a=np.linspace(0,math.pi,9);x=-np.cos(a)*L;w=np.sin(a)**.8*L*.62*(1+.32*np.cos(a));k=10;t=np.arange(k)/k*TAU;return rot(np.stack([np.repeat(x[:,None],k,1),w[:,None]*np.cos(t),w[:,None]*np.sin(t)*.42],-1),rz=r.uniform(0,TAU)),grid(9,k,True)
def melon(R,at,rz,lie,seed,half=(.112,.098),dang=40,bites=()):
    """render script"""
    L,Q=half;r=np.random.default_rng(seed);n=110;X=np.sin(np.linspace(-1,1,n)*math.pi/2*.985)*L;rm=Q*np.sqrt(1-(X/L)**2)*(1+.006*wob(X,.08,seed));r0=np.full(n,.0012);h=math.radians(dang)/2;P=[];de=[];fl=[]
    for bx,dep,br in bites:q=br**2-(X-bx*L)**2;r0=np.maximum(r0,np.where(q>0,dep*Q-br+np.sqrt(np.maximum(q,0)),0))
    r0=np.maximum(np.minimum(r0,rm-.0075*(rm>.012)-.0004),.0003)
    def put(rad,ang,flesh):P.append(np.stack([X,rad*np.sin(ang),rad*np.cos(ang)],-1));de.append((rm-rad)*1000);fl.append(np.full(n,flesh))
    for sd in(1,-1):
        for i in range(40):
            t=i/39 if sd>0 else 1-i/39;t=1-(1-t)**1.25;rad=r0+(rm-r0)*t;put(rad,sd*(h-.0007*wob(X,.016,seed+30+i//3+20*sd)/np.maximum(rad,.02)*(.02<t<.93)),1.)
        for i in range(1,24 if sd>0 else 12):
            if sd>0:put(rm,np.full(n,h-2*h*i/24),0. if 1<i<23 else .4)
            else:u=i/12;put(np.minimum(r0+(.0035*np.sin(u*math.pi)+.0010*wob(X,.006,seed+60+i))*(r0>.004),rm-.003*(rm>.005)),np.full(n,-h+2*h*u),1.)
    M=np.array(Matrix.Rotation(math.radians(lie),3,'X'));c=np.stack(P,0).reshape(-1,3)@M.T;zm=c[:,2].min();c[:,2]-=zm;m=len(P);i=np.arange(n-1);b=B();b.add(c,np.vstack([grid(m,n)[:,::-1],np.stack([(m-1)*n+i,i,i+1,(m-1)*n+i+1],-1)]),de=np.concatenate(de),fl=np.concatenate(fl))
    o=b.obj('夏_西瓜',R,[mat_melon()]);o.location=at;o.rotation_euler.z=rz;s=B()
    for sd in(1,-1):
        for _ in range(26):
            x=r.uniform(-.75,.75)*L;lim=Q*math.sqrt(1-(x/L)**2);rad=lim*r.uniform(.56,.78)
            if rad<r0[np.abs(X-x).argmin()]+.004 or lim-rad<.016:continue
            v,f=seed_mesh(r);d=np.array([0,math.sin(sd*h),math.cos(sd*h)]);s.add((rot(v,rx=-math.pi/2-sd*h)+np.array([x,0,0])+d*rad)@M.T-[0,0,zm],f)
    s.obj('夏_瓜籽',o,[D.materials['LOOK夏_籽']]);return o

def smoke(R,src,n,f0):
    """render script"""
    K=20;SUB=3;AGE=190;h=1/90;rg=np.random.default_rng(11);md=[]
    for wl,am in((.120,.085),(.058,.080),(.030,.040)):
        for _ in range(5):d=rg.normal(size=3);d/=np.linalg.norm(d);a=np.cross(d,rg.normal(size=3));a/=np.linalg.norm(a);md.append((d*TAU/wl*rg.uniform(.8,1.25),a*am/math.sqrt(2.5),rg.uniform(0,TAU),rg.uniform(1.,3.)))
    def vel(P,t):
        z=np.maximum(P[...,2],0);g=((.10+.90*sm(z,.040,.13))*(z>.004)).reshape(z.shape+(1,));U=np.zeros_like(P);Q=P-np.array([0,0,.20*t])
        for k,a,p,w in md:U+=a*np.sin(Q@k+p+w*t)[...,None]
        U*=g;U[...,2]=U[...,2]*.6+.07+.20*(1-np.exp(-z/.05));U[...,0]+=(.020*math.sin(t*.9+.4)+.012*math.sin(t*2.1))*(.25+z/.12);U[...,1]+=.012*math.sin(t*1.3+2)*(.2+z/.12);return U
    a=np.arange(K)/K*TAU;ring=np.stack([.0017*np.cos(a),.0011*np.sin(a),0*a],-1);X=np.zeros((0,K,3));fr=[];tau=[];ag=np.arange(AGE)/AGE;pre=AGE+10
    for i in range(pre+n*SUB):
        t=(i-pre)*h;X=np.concatenate([ring[None]*(1+.12*math.sin(t*9)),X])[:AGE];X=X+vel(X+vel(X,t)*h/2,t+h/2)*h
        if i>=pre and (i-pre)%SUB==0:
            A=np.linalg.norm(np.cross(np.roll(X,-1,1)-X,np.gradient(X,axis=0)),axis=-1);A=(A+np.roll(A,1,1)+np.roll(A,-1,1))/3;fr.append(X.copy());tau.append(np.clip(A[2:6].mean()/np.maximum(A,1e-12),0,1.6)**.8*.20*sm(ag,0,.03)[:,None]*(1-sm(ag,.45,1.))[:,None])
    b=D.meshes.new('夏_烟数据');P=np.stack(fr).reshape(-1,3);b.vertices.add(len(P));b.vertices.foreach_set('co',P.astype(np.float32).ravel());b.attributes.new('tau','FLOAT','POINT').data.foreach_set('value',np.stack(tau).ravel().astype(np.float32));q=D.objects.new('夏_烟数据',b);bpy.context.scene.collection.objects.link(q);q.parent=R;q.hide_render=True
    g=B();g.add(fr[0],grid(AGE,K,True));o=g.obj('夏_烟',R,[mat_smoke()]);o.location=src;o.visible_shadow=o.visible_diffuse=o.visible_glossy=False
    G=D.node_groups.new('夏_烟','GeometryNodeTree')
    for io in('INPUT','OUTPUT'):G.interface.new_socket('Geometry',in_out=io,socket_type='NodeSocketGeometry')
    t=NT.__new__(NT);t.t=G;gi=t.n('NodeGroupInput');f=t.m('MINIMUM',t.m('MAXIMUM',t.m('SUBTRACT',t.n('GeometryNodeInputSceneTime','Frame'),float(f0)),0.),n-1.001);b0=t.m('MULTIPLY',t.m('FLOOR',f),float(AGE*K));ix=t.n('GeometryNodeInputIndex');geo=t.n('GeometryNodeObjectInfo','Geometry',ins={'Object':q})
    def smp(typ,val,idx):
        x=t.n('GeometryNodeSampleIndex',None,data_type=typ,domain='POINT');G.links.new(geo,x.inputs['Geometry']);G.links.new(t.n('FunctionNodeFloatToInt',ins={0:t.m('ADD',idx,.5)},rounding_mode='FLOOR'),x.inputs['Index']);G.links.new(val,next(s for s in x.inputs if s.name=='Value' and s.enabled));return next(s for s in x.outputs if s.enabled)
    na=t.n('GeometryNodeInputNamedAttribute',ins={'Name':'tau'},data_type='FLOAT');pos=t.n('GeometryNodeInputPosition');i0=t.m('ADD',b0,ix);i1=t.m('ADD',t.m('ADD',b0,float(AGE*K)),t.m('MINIMUM',t.m('ADD',ix,float(SUB*K)),AGE*K-1.))
    p0,p1=smp('FLOAT_VECTOR',pos,i0),smp('FLOAT_VECTOR',pos,i1);p=t.v('ADD',p0,t.n('ShaderNodeVectorMath',ins={0:t.v('SUBTRACT',p1,p0),3:t.m('FRACT',f)},operation='SCALE'));s=t.n('GeometryNodeSetPosition',ins={'Geometry':gi,'Position':p});x=t.n('GeometryNodeStoreNamedAttribute',None,ins={'Geometry':s,'Name':'tau'},data_type='FLOAT',domain='POINT')
    G.links.new(smp('FLOAT',na,i0),next(s for s in x.inputs if s.name=='Value' and s.enabled));t.n('NodeGroupOutput',None,ins={0:x.outputs[0]});o.modifiers.new('烟','NODES').node_group=G;return o

def bits(R):
    r=np.random.default_rng(77);sd=mat_simple('籽',(.012,.007,.005),.28);b=B()
    for x,y in((.455,.035),(.478,.022),(.505,.060),(.372,-.030),(.44,.085),(.17,.065)):v,f=seed_mesh(r);b.add(v+[x,y,.0016],f)
    b.obj('夏_吐的籽',R,[sd]);b=B();o=D.objects['夏_竹凉床'];GA=np.array(o['缝'])
    for i in range(700):
        x=r.uniform(-.25,.75);y=r.choice(GA)+r.normal(0,.0012);l=r.uniform(.0003,.0010)*(4 if i%14==0 else 1);d=r.uniform(0,TAU);u=np.linspace(-.5,.5,3);v,f=tube(np.c_[x+u*l*math.cos(d),y+u*l*math.sin(d),np.full(3,-.0009-abs(r.normal(0,.0006)))+u*l*r.uniform(-.3,.3)],min(l*.4,.0005),5);b.add(rot(v,rz=BED),f)
    for x,y,l,d in((.10,-.05,.09,.3),(.24,-.16,.06,1.9)):u=np.linspace(0,1,40);v,f=tube(np.c_[x+l*u*math.cos(d)+.010*np.sin(u*5),y+l*u*math.sin(d)+.008*np.sin(u*7+1),.0009+.0016*np.abs(np.sin(u*9))],.00004,4);b.add(v,f,1)
    b.obj('夏_缝里的灰',R,[mat_simple('灰',(.17,.135,.10),.95),mat_simple('头发',(.02,.012,.008),.4)]);b=B()
    for x,y,a,l in((.205,.045,.95,.036),(.232,.018,.25,.031)):
        u=np.linspace(-.5,.5,12);c=np.c_[x+u*l*math.cos(a),y+u*l*math.sin(a),.0016+.0066*np.clip(u-.1,0,1)**1.5];v,f=tube(c,.00105,4);b.add(v,f,k=np.repeat(sm(np.r_[-.5,u,.5],.05,.3),4));t=np.linspace(0,math.pi,8);e=c[-1];v,f=tube(np.c_[e[0]-.0018*np.cos(t)*math.cos(a),e[1]-.0018*np.cos(t)*math.sin(a),np.full(8,e[2])],.0013*np.sin(t)+.0001,8);b.add(v,f,k=1.)
    m,t=mat('火柴');k=t.attr('k');out(t,pr(t,c=mix(t,k,(.50,.33,.17,1),(.010,.008,.007,1)),r=.85));b.obj('夏_火柴',R,[m],False);b=B()
    for i in range(16):
        q=r.uniform(.0008,.0036)*(.6 if i>4 else 1);t=np.linspace(0,math.pi/2,7);v,f=lathe(np.c_[np.sin(t)*q,np.cos(t)*q*.42],20);v[...,0]*=r.uniform(.8,1.3);b.add(rot(v,rz=r.uniform(0,3),at=(.52+r.normal(0,.035),.10+r.normal(0,.022),.0002)),f[:,::-1])
    b.obj('夏_瓜汁',R,[mat_water()])
def moth(R,f0,n):
    """render script"""
    b=B();u=np.linspace(0,1,12);v,f=tube(np.c_[(u-.5)*.008,0*u,0*u],.0011*np.sin(u*math.pi)**.6+.0001,8);b.add(v,f);o=b.obj('夏_虫',R,[mat_simple('虫',(.16,.11,.07),.7)]);wg,t=mat('虫翅');out(t,t.n('ShaderNodeMixShader',ins={0:.6,1:t.n('ShaderNodeBsdfTransparent'),2:t.n('ShaderNodeBsdfTranslucent',ins={0:(.62,.50,.36,1)})}));W=[]
    for s in(1,-1):b=B();a=np.arange(14)/14*TAU;c=np.c_[.0030*np.cos(a)-.001,s*(.0045+.0045*np.sin(a)),0*a];b.add(np.vstack([c,c.mean(0)]),fan_f(14));W.append(b.obj('夏_虫翅',o,[wg]))
    r=np.random.default_rng(9);p0=None
    for i in range(n):
        t=i/30;p=V(LAMP)+V((.10+.20*math.sin(1.9*t+4.9)+.03*math.sin(7.1*t),-.05+.13*math.cos(2.3*t)+.02*math.sin(9*t),-.14+.16*math.sin(1.35*t+4.4)+.022*math.sin(8.3*t+1)));o.location=p;o.keyframe_insert('location',frame=f0+i)
        if p0:o.rotation_euler=(p-p0).to_track_quat('X','Z').to_euler()
        o.keyframe_insert('rotation_euler',frame=f0+i);p0=p;a=r.uniform(-.7,1.1)
        for w,s in zip(W,(1,-1)):w.rotation_euler=(s*a,0,0);w.keyframe_insert('rotation_euler',frame=f0+i)

def light(n,R,at,e,col,size):d=D.lights.new(n,'POINT');d.energy=e;d.color=col;d.shadow_soft_size=size;o=D.objects.new(n,d);bpy.context.scene.collection.objects.link(o);o.parent=R;o.location=at;o.visible_camera=False;return o
def summer(at=(60,0,0),f0=None,f1=None,bottle=False):
    S=bpy.context.scene;old=set(D.objects);G=2**(EV-S.view_settings.exposure);R=D.objects.new('夏夜',None);S.collection.objects.link(R);R.location=at;s0=f0 or 1;n=(f1-s0+1) if f1 else 240;R['远窗']=1.
    bed(R);en,tip,co=coil(R);mug(R,en,(.467,.565,.0008));F=fan(R);F.location=(.441,.281,.0380);F.rotation_euler=(math.radians(11.7),math.radians(1.5),math.radians(-5));bits(R);melon(R,(.625,.175,.0008),math.radians(-35),70,3,bites=((-.62,.36,.024),(-.32,.42,.026)));smoke(R,tip,n,s0)
    if bottle:Q=liushen(fill=.36,cap='off',wet=0.);part(Q,'盖').hide_render=True;Q.parent=R;Q.location=(-.163,.032,.0295);Q.rotation_euler=V((.98,-.19,0)).to_track_quat('Z','Y').to_euler()
    K=light('夏_灯泡',R,LAMP,13*G,(1.,.56,.24),.028);h=light('夏_火头',R,tip+V((-.003,-.004,.004)),.0016*G,(1.,.10,.012),.002);h.visible_glossy=False;R['灯泡'],R['红光'],R['火头']=K.name,h.name,list(V(at)+tip)
    for i in range(0,n,2):
        t=i/30;k=1+.10*math.sin(2.3*t)+.07*math.sin(5.9*t+1);co['glow']=11.*G*k;co.keyframe_insert('["glow"]',frame=s0+i);h.data.energy=.0016*G*k;h.data.keyframe_insert('energy',frame=s0+i)
    b=B();r=11.;b.add([(x*r,y*r,z*r) for x in(-1,1) for y in(-1,1) for z in(-1,1)],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]);o=b.obj('夏_夜',R,[mat_emit('夜',(.35,.55,1.),.00035*G)],False)
    for i,(az,z,w,hh,c,e) in enumerate(((50,-.22,.20,.24,(1.,.52,.20),1.4),(73,.30,.17,.24,(1.,.60,.28),.8),(77.5,-.12,.11,.20,(.70,.86,1.),.4))):
        x=np.array([0,1,1,0])*w*.46;y=np.array([0,0,1,1])*hh*.46;b=B();[b.add(np.c_[x+w*(p-.5),0*x,y+hh*(q-.5)],[(0,1,2,3)]) for p in(0,.5) for q in(0,.5)];o=b.obj('夏_远窗%d'%i,R,[mat_emit('远窗%d'%i,c,e*G,'k')],False);a=math.radians(az);o.location=(9.5*math.cos(a),9.5*math.sin(a),z);o.rotation_euler.z=a-math.pi/2;o.visible_diffuse=False
        o['k']=1.;d=o.driver_add('["k"]').driver;d.type='AVERAGE';v=d.variables.new();v.targets[0].id=R;v.targets[0].data_path='["远窗"]'
    moth(R,s0,n);new=[o for o in D.objects if o not in old]
    if f0:
        for o in new:
            if o.type=='EMPTY' or o.name.startswith('夏_烟数据'):continue
            for f,hd in((1,True),(f0,False))+(((f1+1,True),) if f1 else ()):o.hide_render=hd;o.keyframe_insert('hide_render',frame=f)
            for c in [c for l in o.animation_data.action.layers for st in l.strips for bg in st.channelbags for c in bg.fcurves if c.data_path=='hide_render']:
                for k in c.keyframe_points:k.interpolation='CONSTANT'
    S.cycles.transparent_max_bounces=max(S.cycles.transparent_max_bounces,24);bpy.context.view_layer.update();print('夏夜 面数',sum(len(o.data.polygons) for o in new if o.type=='MESH'));return R
