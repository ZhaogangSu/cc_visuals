"""render script"""
from s23 import *
from s23 import _mat
import numpy as np
from mathutils import Quaternion
TEX=os.path.join(LIB,'tex23');PI=math.pi
A,B,SE=.26,.19,2.7
WELL=.0045

class NT:
    def __init__(s,name,col=(.5,.5,.5),rough=.5,metal=0,**k):
        s.m=D.materials.new(name);s.m.use_nodes=True;s.t=s.m.node_tree;s.N=s.t.nodes;s.b=next(n for n in s.N if n.type=='BSDF_PRINCIPLED');s.nrm=None
        s.set('Base Color',(*col,1));s.set('Roughness',rough);s.set('Metallic',metal)
        for a,v in k.items():s.set(a.replace('_',' '),v)
        s.N.new('NodeFrame').name='LOOK'
    def set(s,k,v):
        i=s.b.inputs[k]
        if hasattr(v,'links'):s.t.links.new(v,i)
        else:i.default_value=v
    def n(s,ty,*a,out=0,**k):
        n=s.N.new('ShaderNode'+ty)
        for q,v in k.items():setattr(n,q,v)
        for i,v in enumerate(a):
            if v is None:continue
            if hasattr(v,'links'):s.t.links.new(v,n.inputs[i])
            else:n.inputs[i].default_value=v
        return n.outputs[out]
    def op(s,o,a,b=None,c=None):return s.n('Math',a,b,c,operation=o)
    def mr(s,x,a,b,c=0,d=1):return s.n('MapRange',x,a,b,c,d,interpolation_type='SMOOTHSTEP')
    def noise(s,scale,det=4,rough=.55,dist=0,vec=None):
        n=s.N.new('ShaderNodeTexNoise');s.t.links.new(vec or s.obj(),n.inputs['Vector'])
        for k,v in(('Scale',scale),('Detail',det),('Roughness',rough),('Distortion',dist)):n.inputs[k].default_value=v
        return n.outputs[0]
    def obj(s):return s.n('TexCoord',out=3)
    def uv(s):return s.n('TexCoord',out=2)
    def map(s,v,sc,loc=(0,0,0),rot=0):return s.n('Mapping',v,loc,(0,0,rot),(sc,)*3 if not hasattr(sc,'__len__') else sc)
    def img(s,f,vec,data=True):
        i=D.images.load(os.path.join(TEX,f),check_existing=True)
        if data:i.colorspace_settings.name='Non-Color'
        n=s.N.new('ShaderNodeTexImage');n.image=i;s.t.links.new(vec,n.inputs[0]);return n.outputs[0]
    def mix(s,f,a,b):
        n=s.N.new('ShaderNodeMix');n.data_type='RGBA'
        for i,v in((0,f),(6,a),(7,b)):
            if hasattr(v,'links'):s.t.links.new(v,n.inputs[i])
            else:n.inputs[i].default_value=v if i==0 else(*v,1)
        return n.outputs[2]
    def attr(s,name):n=s.N.new('ShaderNodeAttribute');n.attribute_name=name;return n.outputs['Fac']
    def bump(s,h,dist,strength=1.):
        n=s.N.new('ShaderNodeBump');n.inputs['Strength'].default_value=strength;n.inputs['Distance'].default_value=dist;s.t.links.new(h,n.inputs['Height'])
        if s.nrm:s.t.links.new(s.nrm,n.inputs['Normal'])
        s.nrm=n.outputs[0];s.set('Normal',s.nrm)
    def nmap(s,c,st):n=s.N.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value=st;s.t.links.new(c,n.inputs['Color']);s.nrm=n.outputs[0];s.set('Normal',s.nrm)

def mesh(name,v,f,mat,root=None,smooth=True,uv=None,attrs=None):
    me=D.meshes.new(name);me.from_pydata([tuple(map(float,p)) for p in v],[],f);me.polygons.foreach_set('use_smooth',[smooth]*len(f))
    for m in(mat if isinstance(mat,(list,tuple)) else[mat]):me.materials.append(m)
    if uv is not None:
        l=me.uv_layers.new(name='uv');i=np.empty(len(me.loops),'i4');me.loops.foreach_get('vertex_index',i);u=np.asarray(uv,'f4')[i]
        s0=np.empty(len(me.polygons),'i4');me.polygons.foreach_get('loop_start',s0);n=np.empty(len(me.polygons),'i4');me.polygons.foreach_get('loop_total',n)
        for a,c in zip(s0,n):
            q=u[a:a+c,0]
            if q.max()-q.min()>.5:q[q<.5]+=1
        l.data.foreach_set('uv',u.ravel())
    for k,a in(attrs or {}).items():me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',np.asarray(a,'f4'))
    me.update();return link(D.objects.new(name,me),root)
def grid(nr,n,close=True):
    return [(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(nr-1) for j in range(n if close else n-1)]
def smooth_path(P,sub=4,it=2):
    P=np.array(P,float);q=[]
    for a,b in zip(P,P[1:]):q+=[a+(b-a)*k/sub for k in range(sub)]
    q=np.array(q+[P[-1]])
    for _ in range(it):q[1:-1]=(q[:-2]+2*q[1:-1]+q[2:])/4
    return q
def lathe(name,P,mat,root,n=128,wob=0.,seed=0,sub=4,it=2,attrs=None):
    """render script"""
    q=smooth_path(P,sub,it);a=np.arange(n)*2*PI/n;v=[];uv=[];L=np.r_[0,np.cumsum(np.hypot(*np.diff(q,axis=0).T))]
    for (r,z),l in zip(q,L):
        for t in a:
            w=1+wob*noise.noise((math.cos(t)*1.3+seed,math.sin(t)*1.3,z*12));v.append((r*w*math.cos(t),r*w*math.sin(t),z));uv.append((t/(2*PI),l*10))
    f=grid(len(q),n)
    for i,rev in((0,True),(len(q)-1,False)):
        if q[i][0]<.004:
            r=tuple(i*n+j for j in range(n));f.append(r[::-1] if rev else r)
    return mesh(name,v,f,mat,root,uv=uv,attrs={k:np.repeat([fn(*p) for p in q],n) for k,fn in(attrs or {}).items()}),q
def empty(name,root=None,loc=(0,0,0),rz=0):
    o=D.objects.new(name,None);o.empty_display_size=.02;link(o,root);o.location=loc;o.rotation_euler=(0,0,rz);return o
def drops(name,P,Nn,R,mat,root,flat=.5,seed=0,seg=12):
    """render script"""
    g=np.random.default_rng(seed);rg=[(1.,0),(.97,.25),(.80,.62),(.48,.90)];a=np.arange(seg)*2*PI/seg;V_=[];F=[]
    for p,n,r in zip(P,Nn,R):
        n=n/np.linalg.norm(n);t=np.cross(n,(0,0,1) if abs(n[2])<.9 else(1,0,0));t/=np.linalg.norm(t);b=np.cross(n,t);w=1+.12*np.sin(2*a+g.random()*6)+.07*np.sin(3*a+g.random()*6);h=flat*r*g.uniform(.75,1.15);o=len(V_)
        for k,z in rg:V_+=list(p+(np.cos(a)*k*r*w)[:,None]*t+(np.sin(a)*k*r*w)[:,None]*b+n*(z*h-.02*r))
        V_.append(p+n*h);F+=[(o+x,o+y,o+z,o+w_) for x,y,z,w_ in grid(4,seg)]+[(o+3*seg+j,o+3*seg+(j+1)%seg,o+4*seg) for j in range(seg)]
    return mesh(name,V_,F,mat,root)
def outline(d,k):
    """render script"""
    t=np.linspace(0,2*PI,4000);c,s=np.cos(t),np.sin(t);x=A*np.sign(c)*abs(c)**(2/SE);y=B*np.sign(s)*abs(s)**(2/SE);l=np.r_[0,np.cumsum(np.hypot(np.diff(x),np.diff(y)))];u=np.linspace(0,l[-1],k,endpoint=False);x,y=np.interp(u,l,x),np.interp(u,l,y)
    nx,ny=abs(x/A)**(SE-1)*np.sign(x)/A,abs(y/B)**(SE-1)*np.sign(y)/B;q=np.hypot(nx,ny);return np.c_[x-nx/q*d,y-ny/q*d],np.c_[nx/q,ny/q],l[-1]

def silver(name,rough=.10,chase=False,rings=(),prints=1.,tarnish=1.,fog=0.,mirror=.0):
    """render script"""
    s=NT(name,metal=1);o=s.obj();big=s.noise(9,5,.6,.8);fine=s.noise(55,5,.6,.5)
    pr=s.img('prints_2k.jpg',s.map(o,(6.5,6.5,6.5),(.13,.41,0),.5));sc=s.img('scratches_2k.jpg',s.map(o,(5.2,5.2,5.2),(.2,.1,0),.3));sc2=s.img('scratches_2k.jpg',s.map(o,(11,11,11),(.7,.3,0),1.9));stn=s.img('stains_2k.jpg',s.map(o,(3.1,3.1,3.1),(.33,.6,0),.9))
    ao=s.N.new('ShaderNodeAmbientOcclusion');ao.samples=6;ao.inputs['Distance'].default_value=.006
    dark=s.op('MULTIPLY',s.mr(ao.outputs['AO'],.74,.34),s.mr(big,.25,.6,.45,1))
    if chase:
        ch=s.img('tray_chasing.jpg',s.uv());on=s.attr('chase');cut=s.op('MULTIPLY',s.mr(ch,.88,.25),on);wearoff=s.mr(big,.34,.62,.25,1);cut=s.op('MULTIPLY',cut,wearoff);dark=s.op('MAXIMUM',dark,s.op('MULTIPLY',cut,.95))
        hh=s.op('MULTIPLY',s.op('MULTIPLY',ch,on),wearoff);s.bump(hh,.0009,1.)
    film=s.op('MULTIPLY',s.mr(stn,.22,.52),.20*tarnish)
    c=s.mix(film,(.93,.915,.885),(.70,.62,.50));c=s.mix(s.op('MULTIPLY',dark,.93*min(1,tarnish)),c,(.055,.040,.028))
    r=s.op('ADD',s.op('MULTIPLY',s.mr(fine,.35,.72),.09),rough);r=s.op('ADD',r,s.op('MULTIPLY',s.mr(pr,.10,.42),.24*prints));r=s.op('ADD',r,s.op('MULTIPLY',s.mr(stn,.25,.5),.10));r=s.op('ADD',r,s.op('MULTIPLY',dark,.35));r=s.op('ADD',r,s.op('MULTIPLY',s.op('MAXIMUM',s.mr(sc,.05,.4),s.mr(sc2,.05,.4)),.16))
    tot=None;wob=s.op('MULTIPLY_ADD',s.noise(42,3),.011,-.0055)
    fat=s.op('ADD',.25,s.op('MULTIPLY',s.mr(s.noise(26,4,.6),.34,.66),2.3))
    for x,y,rad,w,k in rings:
        d=s.op('ADD',s.n('VectorMath',o,(x,y,WELL),out=1,operation='DISTANCE'),wob);l=s.op('MULTIPLY',s.mr(s.op('DIVIDE',s.op('ABSOLUTE',s.op('SUBTRACT',d,rad)),fat),w,0),k);l=s.op('MAXIMUM',l,s.op('MULTIPLY',s.mr(d,rad,rad*.8),k*.22));tot=l if tot is None else s.op('MAXIMUM',tot,l)
    if tot is not None:
        tot=s.op('MULTIPLY',tot,s.op('MULTIPLY',s.mr(s.noise(48,4,.65),.42,.60,.04,1),s.mr(s.noise(17,3),.36,.56,.15,1)));c=s.mix(s.op('MULTIPLY',tot,.10),c,(.66,.64,.60));r=s.op('ADD',r,s.op('MULTIPLY',tot,.30));s.set('Metallic',s.op('SUBTRACT',1,s.op('MULTIPLY',tot,.05)))
    if fog:r=s.op('ADD',r,s.op('MULTIPLY',s.mr(s.noise(16,4),.3,.6,.4,1),fog))
    s.set('Base Color',c);s.set('Roughness',s.op('MINIMUM',r,.8))
    s.bump(s.op('MAXIMUM',s.mr(sc,.05,.5),s.mr(sc2,.08,.5)),-.000016,.7);s.bump(big,.0022,.10);return s.m
def water():
    m=D.materials.get('P23 water')
    if m:return m
    s=NT('P23 water',(1,1,1),.0);s.set('Transmission Weight',1.);s.set('IOR',1.333);return s.m
def lacquer():
    s=NT('P23 lacquer',(.006,.005,.005),.16);o=s.obj();x=s.n('SeparateXYZ',o,out=0);w=s.attr('edge');n=s.noise(900,3);n2=s.noise(130,4,.6)
    st=s.map(o,(28,900,900));gr=s.noise(1.,4,.6,vec=st)
    head=s.op('MULTIPLY',s.mr(x,.062,.103),s.mr(s.op('ADD',s.op('MULTIPLY',w,.60),s.op('MULTIPLY',n2,.75)),.56,.78))
    head=s.op('MAXIMUM',head,s.mr(s.op('ADD',x,s.op('MULTIPLY',n2,.004)),.1095,.1112))
    edge=s.op('MULTIPLY',s.mr(w,.88,1.),s.mr(n2,.60,.72,0,.55));bite=s.op('MULTIPLY',s.mr(x,-.112,-.126),s.mr(n2,.44,.60))
    worn=s.op('MAXIMUM',s.op('MAXIMUM',head,edge),bite);c=s.mix(worn,(.006,.0048,.0045),s.mix(gr,(.30,.25,.20),(.62,.57,.49)))
    lvl=s.op('ADD',x,s.op('MULTIPLY',s.noise(210,3),.016));soup=s.op('MULTIPLY',s.mr(lvl,-.070,-.080),s.mr(s.noise(260,4,.65),.40,.58,.18,1));line=s.mr(s.op('ABSOLUTE',s.op('ADD',lvl,.0745)),.0014,.0003);soup=s.op('MAXIMUM',soup,s.op('MULTIPLY',line,.9))
    c=s.mix(s.op('MULTIPLY',soup,.62),c,(.30,.135,.030));s.set('Base Color',c)
    pr=s.mr(s.img('prints_2k.jpg',s.map(o,(16,16,16),(.3,.2,0),.2)),.08,.4);r=s.op('ADD',s.op('MULTIPLY',worn,.40),s.op('ADD',.13,s.op('MULTIPLY',pr,.20)));r=s.op('ADD',r,s.op('MULTIPLY',soup,s.mr(n2,.35,.6,-.02,.30)));s.set('Roughness',r);s.set('Coat Weight',s.op('MULTIPLY',s.op('SUBTRACT',1,worn),.6));s.set('Coat Roughness',.07)
    s.bump(gr,.00006,.5);s.bump(s.op('SUBTRACT',soup,worn),.00012,.8);s.bump(n,.00001,.5);return s.m
def porcelain(name,col=(.78,.765,.72),line=None,soup=None):
    s=NT(name,col,.10);s.set('Subsurface Weight',.35);s.set('Subsurface Scale',.004);s.set('Subsurface Radius',(1,.75,.5));s.set('Coat Weight',.5);s.set('Coat Roughness',.03);n=s.noise(60,5);c=s.mix(s.mr(n,.35,.7),col,tuple(v*.88 for v in col));c=s.mix(s.mr(s.noise(900,2),.76,.80,0,.6),c,(.20,.13,.08))
    if line:c=s.mix(s.op('MULTIPLY',s.attr('line'),s.mr(s.noise(140,4),.3,.52,.35,.95)),c,line)
    if soup:a=s.op('MULTIPLY',s.attr('soup'),s.mr(s.noise(75,5,.6,.6),.25,.70,.10,.75));c=s.mix(a,c,soup);s.set('Roughness',s.op('ADD',.09,s.op('MULTIPLY',a,.18)))
    else:s.set('Roughness',s.op('ADD',.08,s.op('MULTIPLY',s.mr(s.img('prints_2k.jpg',s.map(s.obj(),(12,12,12))),.1,.4),.18)))
    s.set('Base Color',c);s.bump(n,.0005,.12);return s.m
def linen():
    s=NT('P23 linen',(.8,.79,.76),.85);u=s.map(s.uv(),(2.6,2.6,2.6));d=s.img('tray_linen_diff.jpg',u,False);h=s.N.new('ShaderNodeHueSaturation');h.inputs['Saturation'].default_value=.25;h.inputs['Value'].default_value=1.45;s.t.links.new(d,h.inputs['Color']);c=s.n('VectorMath',h.outputs[0],(1.06,.97,.80),operation='MULTIPLY')
    p=s.uv();n=s.noise(30,5,.6,vec=p)
    for x,y,r,k in((.36,.62,.055,.75),(.43,.55,.028,.6),(.30,.52,.018,.8),(.63,.40,.035,.35)):
        q=s.op('ADD',s.n('VectorMath',p,(x,y,0),out=1,operation='DISTANCE'),s.op('MULTIPLY_ADD',n,.05,-.025));c=s.mix(s.op('MULTIPLY',s.op('MAXIMUM',s.mr(q,r,r*.7,0,.45),s.mr(s.op('ABSOLUTE',s.op('SUBTRACT',q,r)),r*.16,0)),k),c,(.52,.27,.07))
    s.set('Base Color',c);s.set('Sheen Weight',.25);s.nmap(s.img('tray_linen_nor.jpg',u),.9);s.bump(s.noise(14,5,.6,vec=p),.0016,.25)
    tr=s.N.new('ShaderNodeBsdfTranslucent');tr.inputs[0].default_value=(.75,.70,.60,1);mx=s.N.new('ShaderNodeMixShader');mx.inputs[0].default_value=.20;s.t.links.new(s.b.outputs[0],mx.inputs[1]);s.t.links.new(tr.outputs[0],mx.inputs[2]);s.t.links.new(mx.outputs[0],next(n for n in s.N if n.type=='OUTPUT_MATERIAL').inputs[0]);return s.m

SL=.240;COM=.0085
def stick_r(x):return .0018+(.0037-.0018)*min(1,max(0,(x+COM+SL/2)/SL))
BOWLP=[(.034,0),(.036,.09),(.045,.13),(.062,.24),(.076,.44),(.085,.70),(.0885,.93),(.090,1.)]
def bowl_profile(R,H):return np.array([(r*R/.090,WELL+h*H) for r,h in BOWLP])
def simulate(R=.090,H=.080,y0=-.052,x0=.030,yaw=.10,pre=1.5,fps=30,h=1/6000,T=3.2,e=.42,mu=.22,seed=0):
    """render script"""
    prof=bowl_profile(R-.0012,H-.0012);rr=.0012;zr=prof[-1][1];m=.0088;I=np.array((m*.0032**2,m*SL**2/12,m*SL**2/12));sx=np.linspace(-SL/2-COM,SL/2-COM,81);rad=np.array([stick_r(x) for x in sx])
    p=np.array((x0,y0,zr+rr+.0031));q=Matrix.Rotation(yaw,3,'Z').to_quaternion();v=np.zeros(3);w=np.zeros(3);out=[];hits=[];last=-1.;P0,P1=prof[:-1],prof[1:];dP=P1-P0;L2=(dP**2).sum(1);step=0;gone=None;still=0
    while step*h<T:
        t=step*h;Rm=np.array(q.to_matrix());ax=Rm[:,0];X=p+sx[:,None]*ax
        if step%50==0:out.append((t,p.copy(),q.copy()))
        v[2]-=9.81*h;C=[]
        z=X[:,2]-rad-WELL
        for i in(0,80):
            if z[i]<=0:C.append((X[i]-np.array((0,0,rad[i])),np.array((0,0,1.)),z[i],'tray'))
        rho=np.hypot(X[:,0],X[:,1]);G=np.c_[rho,X[:,2]]
        if rho.min()<R+.006:
            u=np.clip(((G[:,None]-P0)*dP).sum(2)/L2,0,1);Z=P0+u[...,None]*dP;d=np.linalg.norm(G[:,None]-Z,axis=2);k=d.argmin(1);j=np.arange(81);dm=d[j,k]-rr-rad
            for i in range(81):
                if dm[i]<=0 and (i==0 or dm[i]<=dm[i-1]) and (i==80 or dm[i]<dm[i+1]):

                    a=0.
                    if 0<i<80:
                        den=dm[i-1]-2*dm[i]+dm[i+1];a=0 if den<1e-12 else .5*(dm[i-1]-dm[i+1])/den
                    x=X[i]+a*(sx[1]-sx[0])*ax;g=np.array((math.hypot(x[0],x[1]),x[2]));Zi=Z[i,k[i]];n2=g-Zi;l=np.linalg.norm(n2)
                    if l<1e-7:continue
                    n2/=l;n=np.array((n2[0]*x[0]/g[0],n2[0]*x[1]/g[0],n2[1]));n-=ax*(n@ax);n/=np.linalg.norm(n);C.append((x-n*rad[i],n,min(0,l-rr-rad[i]),'bowl'))
        Ii=Rm@np.diag(1/I)@Rm.T;acc=[0.]*len(C);ft=[np.zeros(3) for _ in C];vn0=[(v+np.cross(w,c[0]-p))@c[1] for c in C]
        push=.010+.030*max(0,math.sin(t*5.1))**3+.02*max(0,t-1) if gone is None else 0
        for _ in range(8):
            if push and abs(p[1])<R+.004:
                dv=push+v[1]
                if dv>0:v[1]-=min(dv,.4*9.81*h*3)
            for i,(c,n,gap,_k) in enumerate(C):
                r=c-p;vc=v+np.cross(w,r);rn=np.cross(r,n);K=1/m+rn@(Ii@rn);target=(-e*vn0[i] if vn0[i]<-.045 else 0)+max(0,-gap-.00002)*250;dj=(target-vc@n)/K;a=max(0,acc[i]+dj);dj=a-acc[i];acc[i]=a;v+=n*dj/m;w+=Ii@(rn*dj)
                vc=v+np.cross(w,r);vt=vc-n*(vc@n);s=np.linalg.norm(vt)
                if s>1e-9:
                    tt=vt/s;rt=np.cross(r,tt);dj=-s/(1/m+rt@(Ii@rt));f=ft[i]+tt*dj;l=np.linalg.norm(f);f=f*min(1,mu*acc[i]/l) if l>1e-12 else f;df=f-ft[i];ft[i]=f;v+=df/m;w+=Ii@np.cross(r,df)
        for i,c in enumerate(C):
            if c[3]=='tray' and vn0[i]<-.06 and t-last>.012:hits.append((t,-vn0[i]));last=t
        if gone is None and math.hypot(p[0]*0,p[1])>R+.004:gone=t
        if C:w-=ax*(w@ax)*.12
        w*=1-.9*h;p=p+v*h;ang=np.linalg.norm(w)*h
        if ang>0:q=Matrix.Rotation(ang,3,Vector(w)).to_quaternion()@q;q.normalize()
        still=still+1 if hits and np.linalg.norm(v)<.004 and np.linalg.norm(w)<.06 else 0
        if still>600:break
        step+=1
    out.append((step*h,p.copy(),q.copy()))
    if hits:
        Rm=np.array(out[-1][2].to_matrix());a=math.atan2(Rm[2,1],Rm[2,2]);d=round(a/(PI/2))*PI/2-a;out=[(a_,b_,c_@Quaternion((1,0,0),d*sm((a_-hits[0][0])/(hits[-1][0]-hits[0][0]+.05)))) for a_,b_,c_ in out]
    return np.array([o[0] for o in out]),np.array([o[1] for o in out]),[o[2] for o in out],hits
def fall(R,H):
    """render script"""
    f=os.path.join(TEX,'tray_drop.npz')
    if os.path.exists(f):
        z=np.load(f)
        if abs(z['bowl']-(R,H)).max()<1e-6:return z['t'],z['p'],[Quaternion(x) for x in z['q']],[tuple(x) for x in z['hits']]
    return simulate(R,H)

def make_plate(root):
    k=1680;N=112;P=[(.0465,.0008),(.0400,.0030),(.0340,.0165),(.0060,.0190),(.0030,.0198),(.0006,.0206),(0,.0221),(.0008,.0236),(.0028,.0245),(.0052,.0241),(.0066,.0226),(.0078,.0217),(.0090,.0214),(.0170,.0207),(.0265,.0197),(.0335,.0188),(.0372,.0176),(.0405,.0132),(.0432,.0082),(.0462,.0054),(.0500,.0046)]
    q=smooth_path(P,3,1);v=[];uv=[];ch=[];_,nn,per=outline(0,k);u=np.arange(k)/k;rep=round(per/.112)
    for d,z in q:
        xy,_n,_=outline(d,k);bead=max(0,1-((d-.0028)/.0046)**2)*(z>.0198);th=u*N*2*PI;gad=np.abs(np.sin(th/1+d*420))**.65;zz=z+bead*(.0021*(gad-.55));o=bead*.0010*(gad-.5)

        kn=np.array([.0011*noise.noise((x*9,y*9,2.))+.0004*noise.noise((x*31,y*31,5.)) for x,y in xy]);v+=list(np.c_[xy+nn*(o)[:,None],zz+kn*min(1,z/.02)]);uv+=list(np.c_[u*rep,np.full(k,1-(d-.0088)/(.0335-.0088))]);ch+=[1. if .0096<d<.0330 and z>.018 else 0.]*k
    f=grid(len(q),k);base=(len(q)-1)*k;xy,_n,_=outline(.05,k)
    for s in np.linspace(1,0,16)[1:-1]:
        for x,y in xy*s:v.append((x,y,WELL-.0002+.0004*noise.noise((x*8,y*8,4.))*(1-s**6)));uv.append((0,0));ch.append(0.)
    n2=len(v)//k;f+=[tuple(b+base for b in q_) for q_ in grid(15,k)];last=(n2-1)*k;f.append(tuple(last+j for j in range(k)))
    m=silver('P23 tray silver',.115,True,rings=((.112,.092,.0285,.0016,.9),(.150,.080,.0285,.0011,.55),(-.055,-.112,.016,.0016,.8),(.045,-.120,.0085,.0011,.8),(.066,-.107,.005,.0009,.7),(-.150,-.075,.027,.0012,.5),(.100,-.095,.0035,.0008,.9),(-.10,.115,.041,.0011,.45)))
    o=mesh('P23_tray',v,f,m,root);l=o.data.uv_layers.new(name='uv');i=np.empty(len(o.data.loops),'i4');o.data.loops.foreach_get('vertex_index',i);U=np.array(uv,'f4')[i];nq=(len(q)-1)*k*4;a=U[:nq].reshape(-1,4,2);a[...,0]+=np.where((a[...,0].max(1)-a[...,0].min(1)>rep/2)[:,None]&(a[...,0]<rep/2),rep,0);l.data.foreach_set('uv',U.ravel())
    o.data.attributes.new('chase','FLOAT','POINT').data.foreach_set('value',np.array(ch,'f4'));return o
def make_stick(name,root,mat):
    n=28;v=[];E=[];a=np.arange(n)*2*PI/n+PI/4;X=np.r_[-SL/2,-SL/2+.0004,-SL/2+.0012,np.linspace(-SL/2+.003,SL/2-.003,70),SL/2-.0012,SL/2-.0004,SL/2]-COM;s=zlib_seed(name)
    for i,x in enumerate(X):
        r=stick_r(x)*(.55 if i in(0,len(X)-1) else .86 if i in(1,len(X)-2) else .97 if i in(2,len(X)-3) else 1);sq=max(0,min(1,(x+COM+.045)/.07));p=2+2.6*sq
        c,z=np.cos(a),np.sin(a);k=1/(np.abs(c)**p+np.abs(z)**p)**(1/p);bow=.0006*(1-(2*(x+COM)/SL)**2)
        ch=np.array([1-.05*max(0,noise.noise((x*60+s,cc*2,zz*2))) for cc,zz in zip(c,z)]);v+=list(np.c_[np.full(n,x),r*k*c*ch+bow,r*k*z*ch]);E+=list(np.clip((k-1)/.17,0,1)*sq if sq>0 else np.zeros(n))
    f=[q[::-1] for q in grid(len(X),n)]+[tuple(range(n)),tuple(range((len(X)-1)*n,len(X)*n))[::-1]];o=mesh(name,v,f,mat,root,attrs={'edge':E});return o
def zlib_seed(s):return sum(ord(c)*(i+3) for i,c in enumerate(s))%97
def make_spoon(root,mat):
    """render script"""
    ns,nc=74,33;v=[];ln=[];so=[]
    for i in range(ns):
        s=i/(ns-1);x=.135*s
        half=np.interp(s,[0,.03,.10,.22,.34,.44,.52,.62,.80,.95,1],[.004,.0115,.0185,.0232,.0222,.0165,.0112,.0088,.0080,.0074,.0050]);dep=np.interp(s,[0,.03,.12,.25,.38,.50,.65,1],[.0025,.0085,.0145,.0155,.0140,.0085,.0040,.0022]);top=np.interp(s,[0,.1,.25,.40,.55,.75,.92,1],[.0165,.0168,.0172,.0185,.0235,.0330,.0400,.0395])
        for j in range(nc):
            c=j/(nc-1)*2-1;y=half*math.copysign(abs(c)**.82,c);z=top-dep*(1-abs(c)**3.2);v.append((x,y,z));ln.append(1. if abs(c)>.93 and s>.02 else 0.);so.append(max(0,min(1,(.0125-z)/.004)) if s<.46 else 0.)
    v=np.array(v);v=v.reshape(ns,nc,3)
    for _ in range(2):v[1:-1]=(v[:-2]+2*v[1:-1]+v[2:])/4
    v=v.reshape(-1,3);v[:,2]-=v[:,2].min()-.0022;f=[(i*nc+j,(i+1)*nc+j,(i+1)*nc+j+1,i*nc+j+1) for i in range(ns-1) for j in range(nc-1)]
    o=mesh('P23_spoon',v,f,mat,root,attrs={'line':ln,'soup':so});m=o.modifiers.new('t','SOLIDIFY');m.thickness=.0022;m.offset=-1;m=o.modifiers.new('b','BEVEL');m.width=.0008;m.segments=3;m.limit_method='ANGLE';m.angle_limit=1;return o
def make_cloche(root,wet=True):
    """render script"""
    prof=[(.0004,.1370),(.0065,.1355),(.0098,.1305),(.0085,.1250),(.0050,.1215),(.0058,.1185),(.0150,.1165),(.0320,.1130),(.0590,.1020),(.0860,.0810),(.1050,.0530),(.1150,.0230),(.1190,.0075),(.1250,.0050),(.1265,.0028),(.1255,.0008),(.1225,.0010),(.1172,.0040),(.1137,.0230),(.1037,.0520),(.0848,.0797),(.0580,.1006),(.0315,.1115),(.0150,.1149),(.0004,.1156)]
    piv=empty('P23_cloche',root);m=silver('P23 lid silver',.075,prints=1.2,tarnish=.55);o,q=lathe('P23_lid',prof,m,piv,n=192,wob=.004,seed=4)
    P=np.array([v.co for v in o.data.vertices]);best=None
    for th in np.linspace(.2,1.2,400):
        z=-(P[:,2]*math.cos(th)-P[:,0]*math.sin(th));kn=P[:,2]>.120;d=abs(z[kn].min()-z[~kn].min())
        if best is None or d<best[0]:best=(d,th,-z.min())
    _,th,up=best;o.rotation_euler=(PI,0,0);tilt=empty('P23_lid_tilt',piv,(0,0,up));tilt.rotation_mode='XYZ';o.parent=tilt;M=Matrix.Rotation(PI,3,'X')
    z=lambda s:min((Matrix.Rotation(s*th,3,'Y')@(M@v.co)).z for v in o.data.vertices)
    s=1 if abs(z(1)+up)<abs(z(-1)+up) else -1;tilt.rotation_euler=(0,s*th,0);tilt.location.z=-z(s)
    if wet:
        g=np.random.default_rng(8);inn=np.array([(.1137,.0230),(.1037,.0520),(.0848,.0797),(.0580,.1006),(.0315,.1115)]);inn=smooth_path(inn,8,3);seg=np.diff(inn,axis=0);L=np.hypot(*seg.T)*inn[:-1,0];R=[];PP=[];NN=[]
        for r in np.r_[g.uniform(.0011,.0021,170),g.uniform(.0004,.0011,1500)]:
            i=g.choice(len(L),p=L/L.sum());t=g.random();a=g.random()*2*PI;c=inn[i]+seg[i]*t;n2=np.array((seg[i][1],-seg[i][0]));n2/=np.linalg.norm(n2);n2=n2 if n2[0]<0 else -n2;p=np.array((c[0]*math.cos(a),c[0]*math.sin(a),c[1]))
            if PP and (np.linalg.norm(np.array(PP)-p,axis=1)<(np.array(R)+r)*1.02).any():continue
            PP.append(p);NN.append(np.array((n2[0]*math.cos(a),n2[0]*math.sin(a),n2[1])));R.append(r)
        d=drops('P23_lid_drops',PP,NN,R,water(),tilt,.55,3,10);d.rotation_euler=(PI,0,0)
    return piv
def make_bill(root):
    s=NT('P23 bill leather',(.02,.014,.012),.45);u=s.map(s.obj(),(5,5,5));h=s.N.new('ShaderNodeHueSaturation');h.inputs['Saturation'].default_value=.55;h.inputs['Value'].default_value=.055;s.t.links.new(s.img('tray_leather_diff.jpg',u,False),h.inputs['Color'])
    e=s.op('MULTIPLY',s.attr('edge'),s.mr(s.noise(120,4),.36,.6));s.set('Base Color',s.mix(e,h.outputs[0],(.20,.12,.07)));s.set('Roughness',s.op('ADD',.34,s.op('MULTIPLY',s.noise(40,4),.25)));s.nmap(s.img('tray_leather_nor.jpg',u),1.)
    W,H=.124,.226;root=empty('P23_bill',root)
    def slab(name,warp,z0,t=.0034):
        nx,ny=30,54;v=[];ed=[]
        for side in(1,0):
            for j in range(ny):
                for i in range(nx):
                    x=i/(nx-1)*W;y=(j/(ny-1)-.5)*H;q=min(x*.35+.002,W-x,H/2-abs(y));r=.0024;d=max(0,1-q/r);z=t/2+(t/2*math.sqrt(1-d*d))*(1 if side else -1)+warp*(x/W)**2*(1+.5*math.sin(y*14))+z0;v.append((x,y,z));ed.append(max(0,1-q/.004))
        f=[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)];f+=[tuple(nx*ny+a for a in q[::-1]) for q in f];return mesh(name,v,f,s.m,root,attrs={'edge':ed})
    slab('P23_bill_back',.0005,0);t=slab('P23_bill_front',.004,0);t.location=(0,0,.0046);t.rotation_euler=(0,-math.radians(9),0)
    p=NT('P23 bill paper',(.8,.78,.7),.8);p.set('Base Color',p.img('tray_bill.jpg',p.uv(),False));p.bump(p.noise(90,4),.0004,.3);nx,ny=16,28;v=[];uv=[]
    for j in range(ny):
        for i in range(nx):
            a,b=i/(nx-1),j/(ny-1);v.append((.028+a*.105,(b-.5)*.186+.012*a,.0042+.0085*a**1.6+.0012*math.sin(b*7+a*3)));uv.append((a,b))
    o=mesh('P23_bill_paper',v,[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)],p.m,root,uv=uv);return root
def make_glass(root):
    s=NT('P23 tumbler glass',(.985,.995,.99),.0);s.set('Transmission Weight',1.);s.set('IOR',1.50);pr=s.img('prints_2k.jpg',s.map(s.uv(),(2.2,.95,1),(.1,.2,0)));low=s.mr(s.noise(30,4),.45,.7);s.set('Roughness',s.op('ADD',s.op('MULTIPLY',s.mr(pr,.12,.5),.22),s.op('MULTIPLY',low,.02)))
    g=empty('P23_glass',root);lathe('P23_tumbler',[(.0003,.0016),(.020,.0014),(.0262,.0002),(.0285,.0010),(.0300,.0050),(.0325,.040),(.0352,.0935),(.0349,.0955),(.0341,.0958),(.0336,.0940),(.0312,.040),(.0286,.0125),(.0255,.0092),(.012,.0086),(.0003,.0085)],s.m,g,n=144,sub=6,it=2)
    lathe('P23_glass_water',[(.0003,.0084),(.012,.0085),(.0256,.0091),(.0288,.0126),(.0313,.040),(.0322,.0560),(.0320,.0572),(.0313,.0556),(.0300,.0549),(.0003,.0548)],water(),g,n=144,sub=6,it=1)
    r=np.random.default_rng(2);PP=[];NN=[];R=[]
    for _ in range(150):
        z=r.uniform(.010,.058);a=r.random()*2*PI;q=np.interp(z,[.005,.040,.0935],[.0300,.0325,.0352]);PP.append(np.array((q*math.cos(a),q*math.sin(a),z)));NN.append(np.array((math.cos(a),math.sin(a),-.07)));R.append(r.uniform(.0003,.0011))
    drops('P23_glass_sweat',PP,NN,R,water(),g,.5,4,9);return g
def make_soy(root):
    g=empty('P23_soy',root);m=porcelain('P23 dish glaze',line=(.045,.075,.17),soup=(.10,.028,.008))
    lathe('P23_dish',[(.0003,.0022),(.018,.0022),(.0205,.0002),(.0225,.0002),(.0235,.0030),(.0330,.0080),(.0405,.0150),(.0420,.0170),(.0414,.0178),(.0400,.0168),(.0320,.0098),(.0230,.0062),(.0110,.0052),(.0003,.0050)],m,g,n=128,wob=.012,seed=7,attrs={'line':lambda r,z:1. if r>.0404 and z>.0155 else 0.,'soup':lambda r,z:1. if .024<r<.034 and .0064<z<.0112 else 0.})
    s=NT('P23 soy sauce',(.016,.0045,.0015),.02);c=s.attr('thin');s.set('Base Color',s.mix(c,(.010,.0028,.0012),(.24,.055,.010)));s.set('Coat Weight',.3)
    lathe('P23_soy_liquid',[(.0290,.0089),(.0282,.0084),(.0272,.0081),(.0250,.0080),(.0120,.0080),(.0003,.0080)],s.m,g,n=128,wob=.02,seed=7,attrs={'thin':lambda r,z:max(0,min(1,(r-.0245)/.0042))});return g
def make_napkin(root):
    a=np.load(os.path.join(TEX,'tray_napkin.npz'))['co'].astype('f4')/20000+np.array((0,-.088,.0012),'f4');n=int(round(len(a)**.5));f=[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(n-1) for i in range(n-1)]
    uv=[(i/(n-1),j/(n-1)) for j in range(n) for i in range(n)];o=mesh('P23_napkin',a,f,linen(),root);l=o.data.uv_layers.new(name='uv');ix=np.empty(len(o.data.loops),'i4');o.data.loops.foreach_get('vertex_index',ix);l.data.foreach_set('uv',np.array(uv,'f4')[ix].ravel())
    m=o.modifiers.new('r','SMOOTH');m.factor=.5;m.iterations=22;m=o.modifiers.new('s','SUBSURF');m.levels=m.render_levels=1;m=o.modifiers.new('t','SOLIDIFY');m.thickness=.0009;m.offset=0;return o

class Tray:
    def pt(s,x,y,z=0):bpy.context.view_layer.update();return s.root.matrix_world@V((x,y,z))
    def drop(s,frame,settle=True):
        """render script"""
        t,p,q,hits=s.sim;f0=frame-hits[0][0]*FPS;o=s.sticks[0];o.rotation_mode='QUATERNION';last=None
        for f in range(math.ceil(max(1,f0)),math.ceil(f0+t[-1]*FPS)+1):
            u=min(t[-1],max(0,(f-f0)/FPS));i=min(len(t)-2,int(np.searchsorted(t,u,'right'))-1);k=(u-t[i])/max(1e-9,t[i+1]-t[i]);o.location=s.bc+V(p[i]*(1-k)+p[i+1]*k);r=q[i].slerp(q[i+1],k)
            if last and r.dot(last)<0:r.negate()
            o.rotation_quaternion=r;last=r.copy();o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f)
        interp(o);b=s.sticks[1];b0=b.rotation_euler.copy();l0=b.location.copy()
        for f,d,a in((max(1,f0),0,0),(frame-16,.0016,.006),(frame-4,.0034,.016),(frame+1,.0036,.017)):b.location=l0+V((0,-d,0));b.rotation_euler=(b0.x,b0.y,b0.z+a);b.keyframe_insert('location',frame=f);b.keyframe_insert('rotation_euler',frame=f)
        mx=max(h for _,h in hits);return [(round(f0+a*FPS,1),round(h/mx,2)) for a,h in hits if h>.08]
def tray(at=(2.62,.80,.0),rz=math.radians(97),bowl=(.090,.080),items=('spoon','soy','glass','napkin','cloche','bill'),seed=1):
    T=Tray();r=T.root=empty('P23_TRAY',None,at,rz);R,H=bowl;T.bc=V((-.030,.012,0));T.bowl_local=T.bc+V((0,0,WELL));make_plate(r);mat=lacquer()
    T.sim=fall(R,H);t,p,q,_=T.sim;T.sticks=[]
    for i in range(2):
        e=empty('P23_stick%d'%i,r);make_stick('P23_stick%d_mesh'%i,e,mat).rotation_euler=((0,.05)[i],0,0);T.sticks.append(e)
    a=T.sticks[0];a.rotation_mode='QUATERNION';a.location=T.bc+V(p[0]);a.rotation_quaternion=q[0];b=T.sticks[1];b.location=T.bc+V((.004,-.033,WELL+H+.0035));b.rotation_euler=(0,0,.035)
    fl=.0015
    if 'spoon' in items:o=make_spoon(r,porcelain('P23 spoon glaze',line=(.045,.075,.17),soup=(.50,.27,.07)));o.location=(-.165,-.105,WELL+.0002);o.rotation_euler=(0,0,1.45)
    if 'soy' in items:make_soy(r).location=(-.150,.082,WELL)
    if 'glass' in items:g=make_glass(r);g.location=(.128,.100,WELL);g.rotation_euler=(0,0,.7)
    if 'napkin' in items:make_napkin(r)
    if 'cloche' in items:c=make_cloche(r);c.location=(.115,.345,-fl);c.rotation_euler=(0,0,-1.25)
    if 'bill' in items:c=make_bill(r);c.location=(-.215,.300,.001);c.rotation_euler=(0,0,.62)
    g=np.random.default_rng(seed);n=26;x=g.normal((.04,-.108),(.075,.014),(n,2));x=x[np.abs(x[:,1])<.128];drops('P23_tray_drops',np.c_[x,np.full(len(x),WELL+.0001)],np.tile((0,0,1.),(len(x),1)),g.uniform(.0007,.0030,len(x))*g.uniform(.4,1,len(x)),water(),r,.42,5,20)
    bpy.context.view_layer.update();T.bowl=r.matrix_world@T.bowl_local;T.parts=[o for o in r.children_recursive if o.type=='MESH'];return T

def carpet_patches(pile,seed=3,size=.12,n=4):
    s=NT('P23 carpet yarn',(.2,.15,.1),.9);hi=s.n('HairInfo',out=1);rn=s.n('HairInfo',out=4);pos=s.n('NewGeometry',out=0);lay=s.noise(3.2,4,.6,.7,vec=pos);h=s.mix(rn,(.30,.215,.145),(.56,.43,.30));h=s.mix(s.mr(lay,.36,.66,0,.45),h,(.19,.13,.086));h=s.mix(s.mr(hi,0,.75,.70,0),h,(.05,.032,.020));s.set('Base Color',h);s.set('Sheen Weight',.5);s.set('Sheen Roughness',.5);s.set('Specular IOR Level',.2)
    g=np.random.default_rng(seed);C=[]
    for k in range(n):
        q=36;c=size/q;ii,jj=np.meshgrid(np.arange(q),np.arange(q));tx=(np.c_[ii.ravel(),jj.ravel()]+.5+g.uniform(-.28,.28,(q*q,2)))*c-size/2;m=12;P=np.repeat(tx,m,0);N_=len(P);a=g.random(N_)*2*PI;ro=np.sqrt(g.random(N_))*c*.30;root=np.c_[ro*np.cos(a),ro*np.sin(a)];ln=np.repeat(g.normal(0,.13,(q*q,2)),m,0)+g.normal(0,.10,(N_,2))+(.16,.10);hh=pile*np.repeat(g.uniform(.86,1.06,q*q),m)*g.uniform(.88,1.05,N_);pts=np.empty((N_,5,3),'f4')
        for j,u in enumerate(np.linspace(0,1,5)):tw=a+u*2.4;pts[:,j,:2]=P+np.c_[ro*np.cos(tw),ro*np.sin(tw)]*(1+1.0*u)+ln*pile*u*u;pts[:,j,2]=hh*u*(1-.06*u)
        cu=D.hair_curves.new('P23_pile%d'%k);cu.add_curves([5]*N_);cu.attributes['position'].data.foreach_set('vector',pts.ravel());rd=cu.attributes.get('radius') or cu.attributes.new('radius','FLOAT','POINT');rd.data.foreach_set('value',np.tile((.00020,.00019,.00017,.00015,.00009),N_).astype('f4'));cu.materials.append(s.m);C.append(cu)
    return C,size
def sweep(name,prof,path,mat,normals):
    """render script"""
    n=len(prof);v=[tuple(V(p)+V(a)*d+V(b)*w) for p,(a,b) in zip(path,normals) for d,w in prof];return mesh(name,v,[(i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j) for i in range(len(path)-1) for j in range(n-1)],mat,None,False)
class Corner:pass
def corner(pile=.011,area=(1.55,3.29,-.05,1.75),room=True,bed=True,lamp=1.0,frame=True,wall=True,lamp_at=(.45,.30,.40)):
    C=Corner();C.z=pile-.0025;C.key='P23_lamp';C.objs=[];S.cycles_curves.shape='RIBBONS' if hasattr(S,'cycles_curves') else None

    cp,sz=carpet_patches(pile);g=np.random.default_rng(1);x0,x1,y0,y1=area;nx,ny=math.ceil((x1-x0)/sz),math.ceil((y1-y0)/sz)
    for i in range(nx):
        for j in range(ny):o=link(D.objects.new('P23_carpet',cp[g.integers(4)]));o.location=(x1-(i+.5)*sz,y0+(j+.5)*sz,0);C.objs.append(o)
    b=NT('P23 carpet back',(.045,.030,.020),.95);b.set('Sheen Weight',.4);n=b.noise(300,3,vec=b.n('NewGeometry',out=0));b.set('Base Color',b.mix(n,(.05,.034,.023),(.22,.155,.105)));b.bump(n,.004,.8);mesh('P23_carpet_back',[(-1.2,-2.2,.0002),(3.29,-2.2,.0002),(3.29,3.6,.0002),(-1.2,3.6,.0002)],[(0,1,2,3)],b.m)
    xa=x1-nx*sz;yb=y0+ny*sz;mesh('P23_carpet_far',[(a,c,pile*.8) for a,c in((-1.2,-2.2),(xa,-2.2),(xa,3.6),(-1.2,3.6),(xa,-2.2),(3.29,-2.2),(3.29,y0),(xa,y0),(xa,yb),(3.29,yb),(3.29,3.6),(xa,3.6))],[(0,1,2,3),(4,5,6,7),(8,9,10,11)],b.m)
    wd=NT('P23 painted wood',(.62,.585,.52),.36);n=wd.noise(7,5);dirt=wd.N.new('ShaderNodeAmbientOcclusion');dirt.inputs['Distance'].default_value=.03;c=wd.mix(wd.mr(n,.3,.7),(.62,.585,.52),(.52,.485,.42));c=wd.mix(wd.op('MULTIPLY',wd.mr(dirt.outputs['AO'],.9,.45),.6),c,(.10,.075,.05));z=wd.n('SeparateXYZ',wd.n('NewGeometry',out=0),out=2);sc=wd.op('MULTIPLY',wd.mr(z,.22,.03),wd.mr(wd.noise(38,5,.7,.4,vec=wd.map(wd.n('NewGeometry',out=0),(1,.35,2.2))),.55,.66));c=wd.mix(wd.op('MULTIPLY',sc,.55),c,(.16,.12,.09));wd.set('Base Color',c);wd.bump(wd.noise(160,3,vec=wd.map(wd.n('NewGeometry',out=0),(1,1,.12))),.0006,.35)
    Y0,Y1,Z1,X=.478,1.302,2.092,3.355
    if frame:
        pr=[(0,0),(.012,.0),(.015,.004),(.015,.018),(.019,.022),(.024,.030),(.026,.052),(.024,.060),(.032,.066),(.034,.078),(.028,.088),(.026,.094),(0,.094)]
        sweep('P23_architrave',pr,[(X,Y0,0),(X,Y0,Z1),(X,Y1,Z1),(X,Y1,0)],wd.m,[((-1,0,0),(0,-1,0)),((-1,0,0),(0,-1,1)),((-1,0,0),(0,1,1)),((-1,0,0),(0,1,0))])
        for n_,q in(('L',[(X,Y0),(3.45,Y0)]),('R',[(3.45,Y1),(X,Y1)])):mesh('P23_jamb'+n_,[(q[0][0],q[0][1],0),(q[1][0],q[1][1],0),(q[1][0],q[1][1],Z1),(q[0][0],q[0][1],Z1)],[(0,1,2,3)],wd.m)
        mesh('P23_jambT',[(X,Y0,Z1),(3.45,Y0,Z1),(3.45,Y1,Z1),(X,Y1,Z1)],[(0,1,2,3)],wd.m)
    if wall:
        w=NT('P23 wall',(.30,.255,.19),.85);w.set('Base Color',w.mix(w.noise(5,5,vec=w.n('NewGeometry',out=0)),(.24,.20,.145),(.33,.285,.215)));w.bump(w.noise(220,3,vec=w.n('NewGeometry',out=0)),.0008,.4)
        mesh('P23_wall',[(X,a,z) for a,z in((-2.2,0),(Y0,0),(Y0,2.9),(-2.2,2.9),(Y1,0),(3.6,0),(3.6,2.9),(Y1,2.9),(Y0,Z1),(Y1,Z1),(Y1,2.9),(Y0,2.9))],[(0,1,2,3),(4,5,6,7),(8,9,10,11)],w.m)
        sk=[(.017,0),(.017,.105),(.014,.112),(.014,.118),(.010,.126),(.006,.138),(0,.142)]
        for a,c in((-2.2,Y0-.094),(Y1+.094,3.6)):sweep('P23_skirting',sk,[(X,a,0),(X,c,0)],wd.m,[((-1,0,0),(0,0,1))]*2)
        if room:
            mesh('P23_room',[(-1.2,-2.2,0),(-1.2,3.6,0),(-1.2,3.6,2.9),(-1.2,-2.2,2.9),(X,-2.2,0),(X,-2.2,2.9),(X,3.6,0),(X,3.6,2.9)],[(0,1,2,3),(4,0,3,5),(1,6,7,2),(3,2,7,5)],w.m);sweep('P23_skirting_far',sk,[(-1.2,-2.2,0),(-1.2,3.6,0)],wd.m,[((1,0,0),(0,0,1))]*2)
    if bed:
        mh=NT('P23 mahogany',(.11,.035,.016),.28);mh.set('Base Color',mh.mix(mh.noise(1,5,.6,.4,vec=mh.map(mh.obj(),(60,60,5))),(.050,.015,.008),(.19,.065,.028)));mh.set('Coat Weight',.5);BX,BY=1.02,.66
        lathe('P23_bedpost',[(.0003,.0),(.026,.0),(.031,.018),(.026,.045),(.022,.058),(.034,.070),(.041,.100),(.036,.145),(.026,.180),(.031,.190),(.031,.200),(.044,.212),(.044,.400),(.032,.412),(.036,.430),(.028,.470),(.036,.560),(.041,.640),(.030,.720),(.024,.900),(.034,.930),(.034,.950),(.020,.975),(.036,1.010),(.030,1.045),(.0003,1.062)],mh.m,None,n=64)[0].location=(BX,BY,.004)
        mesh('P23_bedrail',[(x,y,z) for x in(BX-.02,BX+.02) for y in(BY,3.2) for z in(.24,.38)],[(4,6,7,5),(1,5,7,3),(0,2,6,4),(0,4,5,1)],mh.m,None,False)
        cl=NT('P23 counterpane',(.30,.055,.045),.8);cl.set('Base Color',cl.mix(cl.noise(26,3),(.24,.040,.034),(.36,.075,.058)));cl.set('Sheen Weight',.6);cl.bump(cl.noise(420,2),.001,.5);v=[];ny,nz=260,26
        for j in range(nz):
            for i in range(ny):y=BY+.07+i/(ny-1)*2.4;d=j/(nz-1);k=max(0,d*1.25-.25);v.append((BX+.035-(.10*(1-min(1,d*4))**2)+k*(.020*math.sin(y*39+1.3*math.sin(y*7))+.010*math.sin(y*83)),y,.62-.55*d+.012*math.sin(y*11)*d))
        mesh('P23_counterpane',v,[(j*ny+i,j*ny+i+1,(j+1)*ny+i+1,(j+1)*ny+i) for j in range(nz-1) for i in range(ny-1)],cl.m);mesh('P23_mattress',[(x,y,.615) for x,y in((-1,BY+.07),(BX-.06,BY+.07),(BX-.06,3.2),(-1,3.2))],[(0,1,2,3)],cl.m)
    if lamp:
        LX,LY,LZ=lamp_at;br=NT('P23 lamp brass',(.55,.36,.14),.25,1);lathe('P23_lampbase',[(.0003,0),(.07,0),(.075,.010),(.060,.022),(.022,.035),(.016,.060),(.038,.100),(.052,.150),(.040,.205),(.014,.235),(.010,.300),(.0003,.302)],br.m,None,n=64)[0].location=(LX,LY,LZ)
        tb=NT('P23 night table',(.07,.025,.012),.3);mesh('P23_nighttable',[(LX+x,LY+y,z) for x in(-.2,.2) for y in(-.2,.2) for z in(LZ-.16,LZ)],[(4,6,7,5),(1,5,7,3),(0,2,6,4),(0,4,5,1),(0,1,3,2),(2,3,7,6)],tb.m,None,False)
        sh=NT('P23 lampshade',(.75,.60,.42),.9);v=[];n=180
        for j in range(9):
            for i in range(n):a=i*2*PI/n;q=(.165-.070*j/8)*(1+.012*math.sin(a*60));v.append((q*math.cos(a),q*math.sin(a),.235+j/8*.20))
        z=sh.n('SeparateXYZ',sh.obj(),out=2);sh.set('Emission Color',(1,.56,.23,1));sh.set('Emission Strength',sh.op('MULTIPLY',sh.op('ADD',sh.mr(z,.22,.33),sh.mr(z,.45,.36)),5*lamp));o=mesh('P23_lampshade',v,grid(9,n),sh.m);o.location=(LX,LY,LZ);o.visible_shadow=False
        d=D.lights.new('P23_lamp','POINT');d.energy=95*lamp;d.color=(1,.60,.29);d.shadow_soft_size=.07;o=link(D.objects.new('P23_lamp',d));o.location=(LX,LY,LZ+.33);C.lamp=o
    return C
