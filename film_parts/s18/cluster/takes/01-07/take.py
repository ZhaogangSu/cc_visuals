
import bpy,sys,os,math,random
import numpy as np
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','lib'))
import fx01 as fx, text3d as T, look
from mathutils import Vector as V,Matrix,Euler
from mathutils.bvhtree import BVHTree
D=bpy.data;N=480;S=fx.init(N,ev=.6);R=random.Random(107);RS=np.random.RandomState(107)
STOP=112
RISE0,RISE1=246,352
def ss(x,a=0.,b=1.):
    x=np.clip((x-a)/(b-a),0,1);return x*x*(3-2*x)

_g=[RS.rand(256,256) for _ in range(6)]
def vn(x,y,s,k=0):
    """render script"""
    g=_g[k%6];X=x/s+k*17.3+500;Y=y/s+k*9.1+500;i=np.floor(X).astype(int);j=np.floor(Y).astype(int);u=X-i;v=Y-j;u=u*u*(3-2*u);v=v*v*(3-2*v)
    a=g[i%256,j%256];b=g[(i+1)%256,j%256];c=g[i%256,(j+1)%256];d=g[(i+1)%256,(j+1)%256]
    return (a*(1-u)+b*u)*(1-v)+(c*(1-u)+d*u)*v
def fbm(x,y,s,o=4,k=0):
    r=0;w=0;a=1
    for n in range(o): r=r+a*vn(x,y,s/2**n,k+n);w+=a;a*=.55
    return r/w

with D.libraries.load(os.path.join(fx.CL,'sets','props_0107.blend'),link=False) as (a_,b_):b_.images=[n for n in a_.images if n.startswith('S7_')];b_.materials=['S7_雪地'];b_.objects=[n for n in a_.objects if n.startswith('S7_PETAL')]
IM={i.name.split('.')[0]:i for i in D.images if i.name.startswith('S7_')}
def tex(name,x,y,size,ox=0.,oy=0.):
    """render script"""
    if name not in _TX:
        i=IM[name];a=np.empty(i.size[0]*i.size[1]*4,'f');i.pixels.foreach_get(a);a=a.reshape(i.size[1],i.size[0],4)[:,:,0].astype(float);_TX[name]=(a-a.mean())/a.std()
    a=_TX[name];n=a.shape[0];U=((x+ox)/size%1)*n;W=((y+oy)/size%1)*n;i=np.floor(U).astype(int);j=np.floor(W).astype(int);u=U-i;v=W-j;i%=n;j%=n;i1=(i+1)%n;j1=(j+1)%n
    return (a[j,i]*(1-u)+a[j,i1]*u)*(1-v)+(a[j1,i]*(1-u)+a[j1,i1]*u)*v
_TX={}

SEG=[[],[]];TRI=[[],[]]
def put(txt,fname,size,y0,track,cx=0.,raise_={},g=0):
    """render script"""
    f=T.font(fname);adv=[T._advance(c,fname)*size if c!='　' else size for c in txt];w=sum(adv)+track*size*(len(txt)-1);x=cx-w/2
    for c,a in zip(txt,adv):
        if not c.isspace():
            cu=D.curves.new('_t','FONT');cu.body=c;cu.font=f;cu.size=size;cu.align_x='CENTER';cu.resolution_u=8;cu.fill_mode='FRONT'
            o=D.objects.new('_t',cu);S.collection.objects.link(o);dg=bpy.context.evaluated_depsgraph_get();me=o.evaluated_get(dg).to_mesh();me.calc_loop_triangles()
            P=np.array([v.co[:2] for v in me.vertices])+[x+a/2,y0+raise_.get(c,0)*size];cnt={}
            for t in me.loop_triangles:
                TRI[g].append(P[list(t.vertices)])
                for i in range(3):
                    e=tuple(sorted((t.vertices[i],t.vertices[(i+1)%3])));cnt[e]=cnt.get(e,0)+1
            SEG[g].extend(P[list(e)] for e,n in cnt.items() if n==1)
            o.evaluated_get(dg).to_mesh_clear();D.objects.remove(o);D.curves.remove(cu)
        x+=a+track*size
    return w
SERIF='NotoSerifSC-Bold.otf'
put('THE',SERIF,.31,.560,.34)
W_T=put('UNDER-GROUND',SERIF,.655,-.085,.045,raise_={'-':.10})
put('第六章　地下','NotoSansSC-Regular.otf',.60,-.800,.16,g=1)
SEG=[np.array(q) for q in SEG];TRI=[np.array(q) for q in TRI];print('片名宽',round(W_T,2),'线段',len(SEG[0]),len(SEG[1]))
FAR=.16
def text_sdf(x,y,g=0):
    """render script"""
    u=-y+TY;v=x-TX;d=np.full(u.shape,FAR);ins=np.zeros(u.shape,bool)
    u0,v0=u[0,0],v[0,0];du=u[0,1]-u0 if abs(u[0,1]-u0)>1e-9 else u[1,0]-u0;ax=1 if abs(u[0,1]-u0)>1e-9 else 0;dv=(v[1,0]-v0) if ax else (v[0,1]-v0)
    def win(a,b,o,s,n):
        i,j=sorted(((a-o)/s,(b-o)/s));return max(0,int(math.floor(i))),min(n,int(math.ceil(j))+1)
    nu=u.shape[ax];nv=u.shape[1-ax]
    for A,m in((SEG[g],FAR),(TRI[g],0)):
        for q in A:
            a,b=win(q[:,0].min()-m,q[:,0].max()+m,u0,du,nu);c,e=win(q[:,1].min()-m,q[:,1].max()+m,v0,dv,nv)
            if a>=b or c>=e:continue
            sl=(slice(c,e),slice(a,b)) if ax else (slice(a,b),slice(c,e));U=u[sl];W=v[sl]
            if m:
                p,r=q[0],q[1]-q[0];t=np.clip(((U-p[0])*r[0]+(W-p[1])*r[1])/max(r@r,1e-12),0,1);d[sl]=np.minimum(d[sl],np.hypot(U-p[0]-t*r[0],W-p[1]-t*r[1]))
            else:
                k=[(q[(i+1)%3][0]-q[i][0])*(W-q[i][1])-(q[(i+1)%3][1]-q[i][1])*(U-q[i][0]) for i in range(3)]
                ins[sl]|=((k[0]>=0)&(k[1]>=0)&(k[2]>=0))|((k[0]<=0)&(k[1]<=0)&(k[2]<=0))
    return np.where(ins,-d,d)
RX,RY,RC=.95,3.05,.70
TX,TY=0.,RC
def rect_d(x,y):
    """render script"""
    a=np.abs(x)-RX;b=np.abs(y-RC)-RY;return np.where((a<0)&(b<0),np.maximum(a,b),np.hypot(np.maximum(a,0),np.maximum(b,0)))

def path(p,t):
    n=len(p)-1;t=max(0,min(1,t))*n;i=min(int(t),n-1);return fx.hermite([(k,(*q,0)) for k,q in enumerate(p)],t)
PR=[]
slots=[-.62,-.17,.27,.68,1.12,1.55,1.98,2.40,2.86,3.28,3.72,4.12,4.55]
order=sorted(range(len(slots)),key=lambda i:-abs(slots[i]-2.4)+R.uniform(-.7,.7))
for k,i in enumerate(order):
    ys=slots[i];y0=2.45+R.uniform(-.2,.2);xs=-1.86+R.uniform(-.05,.05)
    P=[(-6.0,y0),(-5.0,2.45+(ys-2.45)*.13+R.uniform(-.1,.1)),(-3.3,2.45+(ys-2.45)*.66+R.uniform(-.12,.12)),(xs,ys)]
    L=sum(math.dist(P[a],P[a+1]) for a in range(3));n=max(5,round(L/R.uniform(.62,.76)));cad=R.uniform(7.2,8.6);arr=STOP-R.uniform(0,20)*(1-k/13)
    side=R.choice((-1,1));ty=2+k%6;out=R.uniform(.02,.24);gait=R.uniform(.055,.12)
    for s in range(n):
        ts=(s+R.uniform(-.17,.17)*(0<s))/n;p=path(P,ts);q=path(P,ts+.02);d=(q-p).normalized();a=math.atan2(d.y,d.x);side=-side;w_=gait+R.uniform(-.03,.03)
        PR.append((p.x-d.y*side*w_,p.y+d.x*side*w_,a+side*out+R.gauss(0,.09),arr-(n-s)*cad,side,ty))
        if k==4 and s%2:PR.append((p.x-d.y*-.33+d.x*.2,p.y+d.x*-.33+d.y*.2,a,arr-(n-s)*cad+1,1,1))
    for j,sd in enumerate((side,-side)):
        a=R.uniform(-.12,.12);PR.append((xs+R.uniform(-.06,.05),ys+sd*-R.uniform(.085,.13),a-sd*R.uniform(.02,.3),arr+j*5,-sd,ty))
        if k in(1,3,6,8,11) and j==0:PR.append((xs+R.uniform(-.17,-.09),ys+sd*-.1+R.uniform(-.06,.06),a+R.uniform(-.5,.5),arr-3,-sd,ty))
    if k==4:PR.append((xs+.16,ys-.34,0,arr+7,1,1))
print('脚印',len(PR),'最早',min(p[3] for p in PR),'最晚',max(p[3] for p in PR))
TYPE={2:(.300,1.00,'皮底'),3:(.318,1.10,'大齿'),4:(.292,.96,'横纹'),5:(.306,1.05,'人字'),6:(.285,.90,'尖头'),7:(.312,1.08,'圆钉')}
def shoe(u,v,side,ty=2):
    """render script"""
    ln,wd,_=TYPE[ty];k0=PRK[0];v=v*side;L=u/ln+.5;L_=np.clip(L,0,1);c=.010*np.sin(L_*3.0-.4)-.004
    tip=.006 if ty==6 else .030;w=wd*np.interp(L_,[0,.04,.12,.22,.34,.46,.60,.74,.86,.95,1.],[.016,.028,.035,.035,.029,.031,.044,.049,.041 if ty!=6 else .031,.016+tip*.6,tip*.55])
    e=np.maximum(np.abs(v-c)-w,np.maximum(-L,L-1)*.3);e=e+.0060*(vn(u*3.1+k0,v*3.1,.045,2)-.5)+.0045*(vn(u+k0,v,.011,3)-.5)
    m=1-ss(e,-.005,.0035);hl=ss(np.abs(L-.335),.02,.045);m=m*((.45+.55*hl) if ty in(2,6) else (.80+.20*hl))
    if ty==3:q=np.maximum(np.sin(u*2*pi/.036),-1)*np.where(np.abs(v-c)>.016,1,-1);m=m*(1-.42*(q>.1))
    elif ty==4:m=m*(1-.34*(np.sin(u*2*pi/.016)>.15))
    elif ty==5:m=m*(1-.34*(np.sin((u+.9*np.abs(np.mod(v+.012,.024)-.012))*2*pi/.017)>.1))
    elif ty==7:m=m*(1-.36*((np.sin(u*2*pi/.021)*np.sin(v*2*pi/.021))>.12))
    dp=.72+.28*vn(np.full(u.shape,k0*9.7),v*0,1.,8)+.10*(L_-.5);m=np.clip(m*dp,0,1)
    fall=(1-ss(vn(u+k0*2,v,.05,6),.60,.80)*.45*np.exp(-(e/.012)**2));m=m*fall
    rim=np.exp(-((e-.011)/.009)**2)*(.20+.62*vn(u*2+k0,v*2,.026,4)**1.4)*(1+.9*np.clip(L-.7,0,.3)/.3)
    return np.where(m>.03,m,-rim)
PRK=[0.]
pi=math.pi
def cane(u,v,s):
    q=np.hypot(u,v)/.021;return np.where(q<1.2,1-ss(q,.85,1.2),-.3*np.exp(-((q-1.4)/.2)**2))

def track_path():
    p=V((0,RC-1.95));a=-pi/2;out=[]
    for i in range(352):
        q=i*.05;st=.30*ss(q,0,1.2)-.60*ss(q,3.2,4.8)+.30*ss(q,7.0,8.2)-.33*ss(q,8.8,9.6)+.33*ss(q,16.6,17.2);a+=st*.05/1.55;p=p+V((math.cos(a),math.sin(a)))*.05;out.append((p.x,p.y,a))
    return out
pi=math.pi;TP=np.array(track_path());print('车辙',TP[::40].round(1).tolist())
def track_d(x,y):
    """render script"""
    m=np.zeros(x.shape);best=np.full(x.shape,9.);lat=np.zeros(x.shape);al=np.zeros(x.shape)
    for i in range(0,len(TP),2):
        px,py,a=TP[i];dx=x-px;dy=y-py;l=dx*math.cos(a)+dy*math.sin(a);s=np.abs(l)<.075;w=-dx*math.sin(a)+dy*math.cos(a);b=np.abs(l);k=s&(b<best)&(np.abs(w)<1.2);best[k]=b[k];lat[k]=w[k];al[k]=i*.05+l[k]
    e=np.abs(np.abs(lat)-.80);on=best<1;m=np.where(on,1-ss(e,.10,.135),0);rim=np.where(on,np.exp(-((e-.155)/.03)**2),0)
    tread=.5+.5*np.sign(np.sin(al*2*pi/.055+np.sign(lat)*e*30));return m,rim,tread

def bvh(names):
    vs=[];fs=[]
    for n in names:
        me=D.objects[n].data;q=len(vs);co=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',co);co=co.reshape(-1,3);vs+=co.tolist()
        for p in me.polygons:
            v=p.vertices;c=co[v[0]]
            if -8<c[0]<9 and -12<c[1]<12:fs.append([q+i for i in v])
    return BVHTree.FromPolygons(vs,fs)
BV=bvh(('road','walk','curb'))
CR=[]
for (sx,sy,ang,n) in((-1.3,-.55,.12,120),(1.6,2.55,2.95,130),(1.15,-7.2,1.57,560),(-.2,2.2,1.2,46)):
    a=ang;px_,py_=sx,sy;L_=[]
    for i in range(n):a+=R.gauss(0,.24)+(ang-a)*.10;px_+=math.cos(a)*.026;py_+=math.sin(a)*.026;L_.append((px_,py_))
    CR.append(np.array(L_))
def cracks(x,y):
    d=np.full(x.shape,.2);X0,Y0=x[0,0],y[0,0];dx=x[1,0]-X0;dy=y[0,1]-Y0
    for C in CR:
        for a,b in zip(C[:-1],C[1:]):
            i0=max(0,int((min(a[0],b[0])-.05-X0)/dx));i1=int((max(a[0],b[0])+.05-X0)/dx)+2;j0=max(0,int((min(a[1],b[1])-.05-Y0)/dy));j1=int((max(a[1],b[1])+.05-Y0)/dy)+2
            if i1<=0 or j1<=0 or i0>=x.shape[0] or j0>=x.shape[1]:continue
            sl=(slice(i0,i1),slice(j0,j1));e=b-a;t=np.clip(((x[sl]-a[0])*e[0]+(y[sl]-a[1])*e[1])/(e@e),0,1);d[sl]=np.minimum(d[sl],np.hypot(x[sl]-a[0]-t*e[0],y[sl]-a[1]-t*e[1]))
    return d
def asphalt(x,y):
    """render script"""
    c=cracks(x,y);wv=.0045*(fbm(x,y,.7,3,0)-.5);st=.0011*np.clip(tex('S7_wa_disp',x,y,2.),-2.5,2.5);cr=.008*np.exp(-(c/.0055)**2)-.0012*np.exp(-((c-.012)/.008)**2)
    return .006+wv+st-cr,c
def ground(x,y):
    z=np.empty(x.size)
    for i,(a,b) in enumerate(zip(x.ravel(),y.ravel())):
        h=BV.ray_cast((a,b,1.2),(0,0,-1),2);z[i]=h[0].z if h[0] is not None else -.02
    return z.reshape(x.shape)

AMT=[(1,0.),(RISE0-14,0.),(285,.16),(330,.62),(372,1.0),(N+1,1.32)]
def imgn(nt,name,scale,mapping=None):
    n=nt.nodes.new('ShaderNodeTexImage');n.image=IM[name];g=nt.nodes.new('ShaderNodeNewGeometry');m=nt.nodes.new('ShaderNodeMapping');m.inputs['Scale'].default_value=(1/scale,1/scale,1);nt.links.new(g.outputs['Position'],m.inputs['Vector']);nt.links.new(m.outputs[0],n.inputs[0]);return n
def snow_material():
    """render script"""
    m=D.materials['S7_雪地'];nt=m.node_tree;Nn=nt.nodes;L=nt.links;b=Nn['Principled BSDF'];at=Nn.new('ShaderNodeAttribute');at.attribute_name='dep';g=Nn.new('ShaderNodeNewGeometry')
    n=Nn.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=150;n.inputs['Detail'].default_value=4;L.new(g.outputs['Position'],n.inputs['Vector'])
    ad=Nn.new('ShaderNodeMath');ad.operation='MULTIPLY_ADD';L.new(n.outputs[0],ad.inputs[0]);ad.inputs[1].default_value=.0056;ad.inputs[2].default_value=-.0028;ds=Nn.new('ShaderNodeMath');L.new(ad.outputs[0],ds.inputs[0]);L.new(at.outputs['Fac'],ds.inputs[1])
    r=Nn.new('ShaderNodeMapRange');r.interpolation_type='SMOOTHSTEP';r.inputs[1].default_value=0.;r.inputs[2].default_value=.0055;L.new(ds.outputs[0],r.inputs[0])
    for nm,low,rgba in(('Base Color',(.020,.021,.024,1),True),('Roughness',.10,False)):
        old=b.inputs[nm].links[0].from_socket;x=Nn.new('ShaderNodeMix');x.data_type='RGBA' if rgba else 'FLOAT';i=(6,7) if rgba else (2,3);L.new(r.outputs[0],x.inputs[0]);x.inputs[i[0]].default_value=low;L.new(old,x.inputs[i[1]]);L.new(x.outputs[2 if rgba else 0],b.inputs[nm])
    return m
SM=snow_material()
def snow_tree():
    ng=D.node_groups.new('SNOWPACK','GeometryNodeTree');ng.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    Q=ng.nodes;L=ng.links
    def M(op,a,b=None,c=None,clamp=False):
        n=Q.new('ShaderNodeMath');n.operation=op;n.use_clamp=clamp
        for i,x in enumerate((a,b,c)):
            if x is None:continue
            if isinstance(x,(int,float)):n.inputs[i].default_value=x
            else:L.new(x,n.inputs[i])
        return n.outputs[0]
    def A(nm):
        n=Q.new('GeometryNodeInputNamedAttribute');n.data_type='FLOAT';n.inputs['Name'].default_value=nm;return next(o for o in n.outputs if o.enabled and o.name=='Attribute')
    def sm(x):return M('MULTIPLY',M('MULTIPLY',x,x),M('SUBTRACT',3,M('MULTIPLY',2,x)))
    amt=Q.new('ShaderNodeValue');amt.label='积雪量';fx.key(amt.outputs[0],'default_value',AMT,interp='LINEAR')
    fr=Q.new('GeometryNodeInputSceneTime').outputs['Frame']
    u=sm(M('DIVIDE',M('SUBTRACT',amt.outputs[0],M('MULTIPLY',A('th'),.55)),.5,clamp=True))
    more=M('MULTIPLY',M('MAXIMUM',M('SUBTRACT',amt.outputs[0],1),0),.9)
    grow=M('MULTIPLY',A('hm'),M('ADD',u,more))
    pr=None
    for k in'12':
        s=sm(M('DIVIDE',M('SUBTRACT',fr,A('t'+k)),2.4,clamp=True));q=M('MULTIPLY',A('d'+k),s);pr=q if pr is None else M('ADD',pr,q)
    pr=M('MINIMUM',pr,1.);g=M('ADD',A('h0'),grow)
    dep=M('SUBTRACT',g,M('MULTIPLY',pr,M('ADD',M('MAXIMUM',A('h0'),0),M('ADD',.004,M('MULTIPLY',grow,.42)))))
    dep=M('MAXIMUM',dep,-.012)
    ps=Q.new('GeometryNodeInputPosition');sx=Q.new('ShaderNodeSeparateXYZ');L.new(ps.outputs[0],sx.inputs[0]);cb=Q.new('ShaderNodeCombineXYZ');L.new(sx.outputs[0],cb.inputs[0]);L.new(sx.outputs[1],cb.inputs[1]);L.new(M('ADD',A('zb'),dep),cb.inputs[2])
    gi=Q.new('NodeGroupInput');st=Q.new('GeometryNodeStoreNamedAttribute');st.data_type='FLOAT';st.domain='POINT';st.inputs['Name'].default_value='dep';L.new(gi.outputs[0],st.inputs['Geometry']);L.new(dep,next(i for i in st.inputs if i.name=='Value' and i.enabled))
    s2=Q.new('GeometryNodeStoreNamedAttribute');s2.data_type='FLOAT';s2.domain='POINT';s2.inputs['Name'].default_value='wet';L.new(st.outputs[0],s2.inputs['Geometry']);L.new(M('MULTIPLY',M('SUBTRACT',1,M('DIVIDE',dep,.011),clamp=True),.8),next(i for i in s2.inputs if i.name=='Value' and i.enabled))
    sp=Q.new('GeometryNodeSetPosition');L.new(s2.outputs[0],sp.inputs['Geometry']);L.new(cb.outputs[0],sp.inputs['Position']);go=Q.new('NodeGroupOutput');L.new(sp.outputs[0],go.inputs[0]);return ng
NG=snow_tree()
def uvs(me,x,y):
    u=me.uv_layers.new(name='UVMap');i=np.empty(len(me.loops),'i');me.loops.foreach_get('vertex_index',i);c=np.stack([x.ravel(),y.ravel()],-1)[i];u.data.foreach_set('uv',c.astype('f').ravel())
def patch(name,x0,x1,y0,y1,step,holes=None,title=False):
    nx=int(round((x1-x0)/step))+1;ny=int(round((y1-y0)/step))+1;xs=np.linspace(x0,x1,nx);ys=np.linspace(y0,y1,ny);x,y=np.meshgrid(xs,ys,indexing='ij')
    zb=ground(x,y);walk=x<-1.36;zb=np.where(walk,zb,zb+asphalt(x,y)[0]) if x1>-1 else zb;rd=rect_d(x,y)+.012*(fbm(x,y,.09,3,1)-.5);inr=1-ss(rd,-.006,.012)
    big=fbm(x,y,.9,3,2);mid=fbm(x,y,.16,4,3);fine=fbm(x,y,.035,2,4);sc=np.clip(tex('S7_sn_h',x,y,2.),-2,2);cl=np.clip(tex('S7_s3_disp',x,y,1.3,.4,.2),-2,2)

    h0=np.where(walk,.0165+.010*(big-.5)+.007*(mid-.5)+.0022*(fine-.5)+.0016*sc+.0008*cl,-.006)
    gut=(~walk)&(x<-1.16);h0=np.where(gut,.018*(mid-.42)-.004*ss(x,-1.34,-1.16),h0)
    ring=.024*np.where(rd<.024,np.exp(-((rd-.024)/.013)**2),np.exp(-((rd-.024)/.045)**2))*ss(fbm(x,y,.24,3,0),.33,.47)*(.35+1.2*fbm(x,y,.024,2,1));h0=np.where(walk,h0,np.maximum(h0,ring-.0025))

    wx=x+.10*(fbm(x,y,.5,3,7)-.5);wy=y+.10*(fbm(x,y,.5,3,8)-.5);swell=fbm(x,y,.62,2,9)-.5;rip=vn(wx*.55+wy*.95,wy*.42-wx*.72,.15,11)-.5;clot=np.clip(fbm(x,y,.030,2,12)-.52,0,1)*np.clip(fbm(x,y,.21,2,13)-.30,0,1)*2
    relief=.030*swell+.010*rip+.034*clot
    hm=np.where(walk,.018,.040)*(.86+.28*big)+.006*(mid-.5)+.0030*(fine-.5)+.0020*sc+.0014*cl+relief;th=.10+.75*(.45*mid+.35*big+.2*fine)
    rin=.0365+.0050*(mid-.5)+.0030*(fine-.5)+.0018*sc+.0014*cl+.85*relief;hm=hm*(1-inr)+rin*inr;th=th+.30*inr;h0=h0-.004*inr
    if x0<-1.5:
        q=np.hypot(x+2.6,y-1.2)+.05*(fbm(x,y,.12,3,6)-.5);k=ss(q,.17,.275);h0=h0*k-.008*(1-k)+.005*np.exp(-((q-.29)/.03)**2);hm=hm*(.12+.88*k)
    if title:
        nz=.013*(fbm(x,y,.055,3,5)-.5)+.007*(fbm(x,y,.018,2,0)-.5);da=text_sdf(x,y)+nz;db=text_sdf(x,y,1)+nz*.40
        d=np.minimum(da,db);e=np.minimum(np.clip((da-.001)/.030,0,1),np.clip((db+.001)/.018,0,1));prof=1-(1-e)**2.9;hm=hm*prof-.010*(1-prof);h0=h0-.012*(d<.03);th=th-.12*prof*(d<.12)*inr
        slump=ss(fbm(x,y,.10,2,3),.50,.66)*np.exp(-((da-.020)/.030)**2);hm=hm*(1-.62*slump)+.010*ss(fbm(x,y,.10,2,3),.50,.66)*np.exp(-((da+.012)/.012)**2)*inr*(vn(x,y,.013,14)>.45)
    tm,trim,tr=track_d(x,y);tm=tm*ss(rect_d(x,y),-.12,.05)*(~walk);trim=trim*ss(rect_d(x,y),-.02,.08)*(~walk)
    hm=hm*(1-tm*(.93-.14*tr))+.009*trim*(.5+fbm(x,y,.05,3,2));h0=h0-.003*tm;th=th+.12*tm
    L1=[np.full(x.shape,9999.),np.zeros(x.shape)];L2=[np.full(x.shape,9999.),np.zeros(x.shape)]
    if x0<-1.5:
        for(px,py,a,t,sd,c) in sorted(PR,key=lambda p:p[3]):
            r=.05 if c else .24;i0,i1=np.searchsorted(xs,(px-r,px+r));j0,j1=np.searchsorted(ys,(py-r,py+r))
            if i0>=i1 or j0>=j1:continue
            sl=(slice(i0,i1),slice(j0,j1));dx=x[sl]-px;dy=y[sl]-py;u=dx*math.cos(a)+dy*math.sin(a);v=-dx*math.sin(a)+dy*math.cos(a);PRK[0]=(t*3.7+px)%50;m=cane(u,v,sd) if c==1 else shoe(u,v,sd,c);on=np.abs(m)>.03
            tt=t+np.clip((u+.14)/.28,0,1)*2.2;a1=on&(np.abs(L1[1][sl])<.04);a2=on&~a1
            for Lx,k in((L1,a1),(L2,a2)):
                Lx[0][sl]=np.where(k,tt,Lx[0][sl]);Lx[1][sl]=np.where(k,m,Lx[1][sl])
    keep=np.ones((nx-1,ny-1),bool)
    if holes:
        cx=(xs[:-1]+xs[1:])/2;cy=(ys[:-1]+ys[1:])/2;a,b,c,d_=holes;keep&=~((cx[:,None]>a)&(cx[:,None]<b)&(cy[None]>c)&(cy[None]<d_))
    idx=np.arange(nx*ny).reshape(nx,ny);q=np.stack([idx[:-1,:-1],idx[1:,:-1],idx[1:,1:],idx[:-1,1:]],-1)[keep]
    me=D.meshes.new(name);me.vertices.add(nx*ny);me.vertices.foreach_set('co',np.stack([x,y,zb],-1).astype('f').ravel());me.loops.add(q.size);me.loops.foreach_set('vertex_index',q.ravel().astype('i'));me.polygons.add(len(q));me.polygons.foreach_set('loop_start',np.arange(0,q.size,4,dtype='i'));me.update(calc_edges=True);me.polygons.foreach_set('use_smooth',np.ones(len(q),bool))
    for n,v in dict(zb=zb,h0=h0,hm=hm,th=th,t1=L1[0],d1=L1[1],t2=L2[0],d2=L2[1],dirt=np.where(walk,.02+.16*ss(x,-1.9,-1.42)*mid+.05*ss(x,-4.8,-5.5),.30*(1-ss(x,-1.30,-1.02))+.10*np.exp(-((rd-.02)/.03)**2)+.12*trim)).items():me.attributes.new(n,'FLOAT','POINT').data.foreach_set('value',v.astype('f').ravel())
    uvs(me,x,y);me.materials.append(SM);o=fx.link(D.objects.new(name,me));o.modifiers.new('snow','NODES').node_group=NG;o.cycles.use_deform_motion=False;print(name,nx*ny,'点');return o
TB=(-1.08,1.08,RC-3.18,RC+3.18)
patch('SNOW_TITLE',*TB,.005,title=True)
patch('SNOW_WALK',-5.62,-1.36,-1.2,5.2,.0075)
patch('SNOW_WALK_S',-5.62,-1.36,-5.4,-1.2,.0105)
patch('SNOW_ROAD',-1.36,5.0,-7.0,6.4,.018,holes=TB)

def asphalt_material():
    m=D.materials.new('ASPH7');m.use_nodes=True;nt=m.node_tree;Q=nt.nodes;L=nt.links;b=fx.bsdf(m)
    A=lambda n:(lambda q:(setattr(q,'attribute_name',n),q.outputs['Fac'])[1])(Q.new('ShaderNodeAttribute'))
    def mix(f,a,c,rgba=True):
        n=Q.new('ShaderNodeMix');n.data_type='RGBA' if rgba else 'FLOAT';I=(6,7) if rgba else (2,3);L.new(f,n.inputs[0])
        for k,v in zip(I,(a,c)):
            if hasattr(v,'links'):L.new(v,n.inputs[k])
            else:n.inputs[k].default_value=v
        return n.outputs[2 if rgba else 0]
    def M(op,a,c,d=None):
        n=Q.new('ShaderNodeMath');n.operation=op
        for i,v in enumerate((a,c,d)):
            if v is None:continue
            if hasattr(v,'links'):L.new(v,n.inputs[i])
            else:n.inputs[i].default_value=v
        return n.outputs[0]
    di=imgn(nt,'S7_wa_diff',2.);ro=imgn(nt,'S7_wa_rough',2.);no=imgn(nt,'S7_wa_nor',2.);wet,oil,pud,ton=A('wet'),A('oil'),A('pud'),A('tone')
    hs=Q.new('ShaderNodeHueSaturation');hs.inputs['Saturation'].default_value=.45;L.new(ton,hs.inputs['Value']);L.new(di.outputs[0],hs.inputs['Color'])
    wc=Q.new('ShaderNodeVectorMath');wc.operation='SCALE';wc.inputs['Scale'].default_value=.30;L.new(hs.outputs[0],wc.inputs[0]);c=mix(wet,hs.outputs[0],wc.outputs[0]);c=mix(oil,c,(.010,.009,.008,1));lt=Q.new('ShaderNodeValue');lt.label='字里的雪水';fx.key(lt.outputs[0],'default_value',[(1,0),(262,0),(300,.35),(345,1),(N+1,1)],interp='LINEAR');lw=M('MULTIPLY',A('let'),lt.outputs[0]);dk=Q.new('ShaderNodeVectorMath');dk.operation='SCALE';dk.inputs['Scale'].default_value=.075;L.new(c,dk.inputs[0]);c=mix(lw,c,dk.outputs[0]);L.new(c,b.inputs['Base Color'])
    g=mix(wet,M('MULTIPLY_ADD',ro.outputs[0],.20,.82),.11,False);g=mix(pud,g,.025,False);g=mix(oil,g,.30,False);g=mix(lw,g,.42,False);L.new(g,b.inputs['Roughness'])
    nm=Q.new('ShaderNodeNormalMap');nm.uv_map='UVMap';L.new(no.outputs[0],nm.inputs['Color']);L.new(M('SUBTRACT',1.15,M('MULTIPLY',pud,1.1)),nm.inputs['Strength']);L.new(nm.outputs[0],b.inputs['Normal']);return m
AM=asphalt_material()
_a=np.empty(IM['S7_wa_diff'].size[0]**2*4,'f');IM['S7_wa_diff'].pixels.foreach_get(_a);_a=_a.reshape(-1,4)[::7,:3];_a=np.where(_a>.04045,((_a+.055)/1.055)**2.4,_a/12.92).mean();PALE=float(.36/_a);print('柏油平均反照率',round(float(_a),3),'干地提亮',round(PALE,1));del _a
def pavement(name,x0,x1,y0,y1,step,holes=None):
    nx=int(round((x1-x0)/step))+1;ny=int(round((y1-y0)/step))+1;xs=np.linspace(x0,x1,nx);ys=np.linspace(y0,y1,ny);x,y=np.meshgrid(xs,ys,indexing='ij')
    h,c=asphalt(x,y);z=ground(x,y)+h
    e=rect_d(x,y)+.014*(fbm(x,y,.22,4,1)-.5)+.008*(fbm(x,y,.04,2,3)-.5);dry=1-ss(e,-.004,.009);n1=fbm(x,y,.75,4,4);n2=fbm(x,y,.20,3,2);wet=(1-dry)*np.clip(.86+.7*(n1-.42)+.4*(n2-.5),.62,1.)
    pud=(1-dry)*ss(.62*n1+.38*n2-6.*(h-.006),.50,.62);z=np.where(pud>0,z*(1-.6*pud)+(ground(x,y)+.0056)*.6*pud,z)
    td=track_d(x,y)[0]*ss(rect_d(x,y),-.02,.10)*ss(y,-9.5,-3.);wet=wet*(1-.60*td);pud=pud*(1-.9*td)
    oil=np.zeros(x.shape)
    for ox,oy,rr,k in((.10,-.75,.17,.75),(.02,-.98,.06,.8),(-.12,-.58,.045,.7),(.20,-.42,.03,.7),(.3,2.55,.05,.5),(.52,3.35,.10,.35)):oil=np.maximum(oil,k*(1-ss(np.hypot(x-ox,y-oy)+rr*.9*(fbm(x,y,.07,3,5)-.5),rr*.45,rr)))
    oil=np.maximum(oil,.55*np.exp(-(c/.010)**2));ton=(.80+.40*(fbm(x,y,1.1,3,3)-.5)+.25*(n2-.5))*(1+(PALE*(.86+.5*(fbm(x,y,.5,4,1)-.3))-1)*dry);p=(x>1.9)&(x<3.0)&(y>-1.6)&(y<.9);ton=np.where(p,ton*.6,ton)
    keep=np.ones((nx-1,ny-1),bool)
    if holes:cx=(xs[:-1]+xs[1:])/2;cy=(ys[:-1]+ys[1:])/2;a,b,q_,d_=holes;keep&=~((cx[:,None]>a)&(cx[:,None]<b)&(cy[None]>q_)&(cy[None]<d_))
    idx=np.arange(nx*ny).reshape(nx,ny);q=np.stack([idx[:-1,:-1],idx[1:,:-1],idx[1:,1:],idx[:-1,1:]],-1)[keep]
    let=np.maximum(1-ss(text_sdf(x,y),.006,.030),1-ss(text_sdf(x,y,1),.002,.016)) if step<.01 else np.zeros(x.shape)
    me=D.meshes.new(name);me.vertices.add(nx*ny);me.vertices.foreach_set('co',np.stack([x,y,z],-1).astype('f').ravel());me.loops.add(q.size);me.loops.foreach_set('vertex_index',q.ravel().astype('i'));me.polygons.add(len(q));me.polygons.foreach_set('loop_start',np.arange(0,q.size,4,dtype='i'));me.update(calc_edges=True);me.polygons.foreach_set('use_smooth',np.ones(len(q),bool))
    for n,v in dict(wet=wet,oil=oil,pud=pud,tone=ton,let=let).items():me.attributes.new(n,'FLOAT','POINT').data.foreach_set('value',v.astype('f').ravel())
    uvs(me,x,y);me.materials.append(AM);return fx.link(D.objects.new(name,me))
pavement('ASPHALT_RECT',*TB,.006);pavement('ASPHALT_STREET',-1.345,4.6,-7.0,6.4,.018,holes=TB)

import bmesh
def dele(name,fn):
    me=D.objects[name].data;b=bmesh.new();b.from_mesh(me);F=[f for f in b.faces if fn(f.calc_center_median())];bmesh.ops.delete(b,geom=F,context='FACES');b.to_mesh(me);b.free();print(name,'去掉',len(F),'面')
dele('road',lambda c:-1.36<c.x<4.59 and -6.98<c.y<6.38)
dele('street',lambda c:-1.80<c.x<-1.30 and 1.15<c.y<1.65 and c.z<.40)
dele('street',lambda c:-1.98<c.x<-1.72 and -2.73<c.y<-2.47 and c.z>.08)
dele('grime',lambda c:-1.36<c.x<4.6 and -7<c.y<6.4 and c.z>-.05)
for o in D.objects:
    if o.name.startswith('metal_trash_can'):o.hide_render=True
for n in('walk','road'):
    o=D.objects[n];me=o.data;P=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',P);P=P.reshape(-1,3);X,Y=P[:,0],P[:,1]
    a=np.empty(len(P));me.attributes['snow'].data.foreach_get('value',a)
    if n=='walk':
        k=(X>-5.62)&(Y>-5.4)&(Y<5.2);a[k]=-.06;me.attributes['snow'].data.foreach_set('value',a);me.attributes['wet'].data.foreach_get('value',P[:,0].copy())
        w=np.empty(len(P));me.attributes['wet'].data.foreach_get('value',w);w[k]=np.maximum(w[k],.85);me.attributes['wet'].data.foreach_set('value',w)
        t=np.empty(len(P));me.attributes['tone'].data.foreach_get('value',t);t[k]*=.6;me.attributes['tone'].data.foreach_set('value',t)
    else:
        t=np.empty(len(P));me.attributes['tone'].data.foreach_get('value',t);k=rect_d(X,Y)<.02;t[k]*=.62;me.attributes['tone'].data.foreach_set('value',t)
        w=np.empty(len(P));me.attributes['wet'].data.foreach_get('value',w);xx=X[None];yy=Y[None];near=(np.abs(X+1)<6)&(np.abs(Y+9)<11);tm=np.zeros(len(P));tm[near]=track_d(X[near][None],Y[near][None])[0][0];w=w*(1-.62*tm*ss(rect_d(X,Y),-.05,.05));me.attributes['wet'].data.foreach_set('value',w)
        fl=ss(rect_d(X,Y),-.02,.03)*(1-.92*tm);me.attributes.new('nofill','FLOAT','POINT').data.foreach_set('value',fl.astype('f'))
    m=o.data.materials[0];nt=m.node_tree;ad=nt.nodes['Math.002'];src=next(l for l in nt.links if l.to_node==ad and l.from_node.type=='ATTRIBUTE').from_socket;dst=next(l for l in nt.links if l.to_node==ad and l.from_node.type=='ATTRIBUTE').to_socket
    v=nt.nodes.new('ShaderNodeValue');v.label='积雪量';fx.key(v.outputs[0],'default_value',[(1,0),(RISE0-20,.0),(300,.030),(360,.075),(N+1,.09)],interp='LINEAR');val=v.outputs[0]
    if n=='road':
        q=nt.nodes.new('ShaderNodeAttribute');q.attribute_name='nofill';mu=nt.nodes.new('ShaderNodeMath');mu.operation='MULTIPLY';nt.links.new(val,mu.inputs[0]);nt.links.new(q.outputs['Fac'],mu.inputs[1]);val=mu.outputs[0]
    s=nt.nodes.new('ShaderNodeMath');s.operation='ADD';nt.links.new(src,s.inputs[0]);nt.links.new(val,s.inputs[1]);nt.links.new(s.outputs[0],dst)

def pts(name,co,attrs,build,flat=.3):
    me=D.meshes.new(name);me.from_pydata([tuple(c) for c in co],[],[])
    for n,v in attrs.items():
        v=np.asarray(v,'f');a=me.attributes.new(n,'FLOAT_VECTOR' if v.ndim==2 else 'FLOAT','POINT');a.data.foreach_set('vector' if v.ndim==2 else 'value',v.ravel())
    o=fx.link(D.objects.new(name,me));ng=D.node_groups.new(name,'GeometryNodeTree');ng.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    Q=ng.nodes;L=ng.links
    def M(op,a,b=None,clamp=False):
        n=Q.new('ShaderNodeMath');n.operation=op;n.use_clamp=clamp
        for i,x in enumerate((a,b)):
            if x is None:continue
            if isinstance(x,(int,float)):n.inputs[i].default_value=x
            else:L.new(x,n.inputs[i])
        return n.outputs[0]
    def A(nm,t='FLOAT'):
        n=Q.new('GeometryNodeInputNamedAttribute');n.data_type=t;n.inputs['Name'].default_value=nm;return next(x for x in n.outputs if x.enabled and x.name=='Attribute')
    fr=Q.new('GeometryNodeInputSceneTime').outputs['Frame'];geo=Q.new('NodeGroupInput').outputs[0];geo,scale=build(Q,L,M,A,fr,geo)
    ic=Q.new('GeometryNodeMeshIcoSphere');ic.inputs['Radius'].default_value=1;ic.inputs['Subdivisions'].default_value=1;tr=Q.new('GeometryNodeTransform');L.new(ic.outputs[0],tr.inputs['Geometry']);tr.inputs['Scale'].default_value=(1,.8,flat)
    sm=Q.new('GeometryNodeSetMaterial');L.new(tr.outputs[0],sm.inputs['Geometry']);sm.inputs['Material'].default_value=FM
    ip=Q.new('GeometryNodeInstanceOnPoints');L.new(geo,ip.inputs['Points']);L.new(sm.outputs[0],ip.inputs['Instance']);L.new(scale,ip.inputs['Scale']);L.new(Q.new('GeometryNodeInputNamedAttribute').outputs[0],ip.inputs['Rotation']) if 0 else None
    out=Q.new('NodeGroupOutput');L.new(ip.outputs[0],out.inputs[0]);o.modifiers.new('p','NODES').node_group=ng;return o
FM=fx.mat('FLAKE_REST',(.88,.91,.96),.6)
n=9000;x=RS.uniform(-RX+.02,RX-.02,n);y=RC+RS.uniform(-RY+.02,RY-.02,n);cw=fbm(x,y,.42,3,5);k_=RS.rand(n)<np.clip((cw-.40)*4.2,.05,1.);x,y=x[k_],y[k_];n=len(x)
g=(lambda q:np.minimum(text_sdf(*q),text_sdf(*q,1)))(np.meshgrid(np.arange(-1,1.001,.01),RC+np.arange(-3.1,3.101,.01),indexing='ij'))
sd=g[np.clip(((x+1)/.01).round().astype(int),0,200),np.clip(((y-RC+3.1)/.01).round().astype(int),0,620)];t=70+280*RS.rand(n)**.62;t[:int(n*.05)]=-9
melt=RS.rand(n)<.45;off=np.where(melt,np.maximum(t,0)+RS.uniform(24,110,n),np.where(sd>.022,9999,RS.uniform(290,345,n)));keep=(sd>.03)|(t<230);x,y,t,off=x[keep],y[keep],t[keep],off[keep]
def b_rest(Q,L,M,A,fr,geo):return geo,M('MULTIPLY',A('r'),M('MULTIPLY',M('MULTIPLY',M('SUBTRACT',fr,A('t')),.5,True),M('MULTIPLY',M('SUBTRACT',A('off'),fr),.06,True)))
pts('FLAKES_ON_DRY',np.stack([x,y,ground(x,y)+.0085],-1),dict(t=t,off=off,r=.0016+.0052*RS.rand(len(x))**2.6),b_rest)
def scatter(n,seed):
    q=np.random.RandomState(seed);x=q.uniform(TB[0],TB[1],n);y=q.uniform(TB[2],TB[3],n);i=np.clip(((x+1)/.01).round().astype(int),0,200);j=np.clip(((y-RC+3.1)/.01).round().astype(int),0,620);return q,x,y,g[i,j]
q,x,y,sd=scatter(90000,5);rd=rect_d(x,y);k_=(q.rand(len(x))<np.where(sd<.0,.05,.40*np.exp(-np.maximum(sd,0)/.030)))&(rd<-.03);x,y,sd=x[k_],y[k_],sd[k_];n=len(x);r_=.0022+.0095*q.rand(n)**3.2
pts('TITLE_CRUMBS',np.stack([x,y,ground(x,y)+.007+.043*ss(sd,.004,.030)+r_*.3],-1),dict(t=q.uniform(318,356,n),r=r_),lambda Q,L,M,A,fr,geo:(geo,M('MULTIPLY',A('r'),M('MULTIPLY',M('SUBTRACT',fr,A('t')),.2,True))),flat=.72)
q=np.random.RandomState(6);n=26000;x=q.uniform(-1.12,1.12,n);y=RC+q.uniform(-3.22,3.22,n);rd=rect_d(x,y);k_=(rd>.004)&(rd<.12)&(q.rand(n)<.55*np.exp(-np.maximum(rd-.02,0)/.028))&(fbm(x,y,.24,3,0)>.34);x,y=x[k_],y[k_];n=len(x);r_=.0025+.012*q.rand(n)**3.4
pts('EDGE_CRUMBS',np.stack([x,y,ground(x,y)+.010+r_*.4],-1),dict(r=r_),lambda Q,L,M,A,fr,geo:(geo,A('r')),flat=.72)
co=[];vel=[];tt=[];rr=[]
for(px,py,a,t0,sd_,c) in PR:
    if px<-5.5:continue
    for _ in range(2 if c==1 else 11):
        w=a+R.gauss(0,.9);v=R.uniform(.25,1.1);co.append((px+math.cos(a)*.1+R.uniform(-.05,.05),py+math.sin(a)*.1+R.uniform(-.05,.05),.165));vel.append((math.cos(w)*v,math.sin(w)*v,R.uniform(.5,1.5)));tt.append(t0+R.uniform(1,3.5));rr.append(R.uniform(.002,.0065))
def b_kick(Q,L,M,A,fr,geo):
    s=M('MAXIMUM',M('DIVIDE',M('SUBTRACT',fr,A('t')),30),0);v=Q.new('ShaderNodeVectorMath');v.operation='SCALE';L.new(A('v','FLOAT_VECTOR'),v.inputs[0]);L.new(s,v.inputs['Scale'])
    g=Q.new('ShaderNodeCombineXYZ');L.new(M('MULTIPLY',M('MULTIPLY',s,s),-4.9),g.inputs[2]);ad=Q.new('ShaderNodeVectorMath');L.new(v.outputs[0],ad.inputs[0]);L.new(g.outputs[0],ad.inputs[1])
    sp=Q.new('GeometryNodeSetPosition');L.new(geo,sp.inputs['Geometry']);L.new(ad.outputs[0],sp.inputs['Offset']);life=M('MULTIPLY',M('GREATER_THAN',s,0),M('LESS_THAN',s,.32));return sp.outputs[0],M('MULTIPLY',A('r'),life)
pts('KICKED_SNOW',co,dict(t=tt,v=vel,r=rr),b_kick)

fx.hide('open','in1','in2','DOOR_SHUT',on=False);fx.hide('leaf')
H=fx.link(D.objects.new('DOOR_HINGE',None));H.location=(-5.285,2.945,0);d=D.objects['DOOR_SHUT'];d.parent=H;d.matrix_parent_inverse=Matrix.Diagonal((1,.975,1,1))@Matrix.Translation((5.585,-2.952,0))
H.rotation_mode='XYZ';fx.key(H,'rotation_euler',[(-4,0),(3,math.radians(7)),(11,math.radians(52)),(21,math.radians(93)),(27,math.radians(95)),(48,math.radians(91)),(80,math.radians(89)),(N,math.radians(88))],idx=2)

CY=1.62
PX,PY=-.74,-1.66
def cam_at(f):
    t=f/30;P=fx.hermite([(-14,(-3.55,-.52,.37)),(20,(-3.62,-.70,.36)),(50,(-3.72,-1.15,.42)),(80,(-3.72,-2.35,.72)),(104,(-3.50,-3.65,1.16)),(122,(-3.32,-4.25,1.33)),(136,(-3.24,-4.36,1.35)),(154,(-3.12,-4.26,1.32)),(180,(-2.62,-3.72,1.04)),(206,(-1.86,-2.95,.64)),(230,(-1.36,-2.30,.33)),(RISE0,(-1.20,-2.07,.21)),(RISE0+24,(-1.14,-1.97,.20))],f)
    run=fx.smooth((f-30)/20)*(1-fx.smooth((f-96)/26));P=P+V((0,0,.012*math.sin(t*2*pi*2.1)))*run+V((.012*math.sin(t*2*pi*1.05),0,0))*run
    yp=math.degrees(math.atan2(PY-P.y,PX-P.x));pp=-math.degrees(math.atan2(P.z-.05,math.hypot(PX-P.x,PY-P.y)))
    k=fx.smooth((f-138)/72);yaw=fx.lerp(fx.hermite([(-14,123.),(24,121.5),(46,111.),(68,90.),(88,68.),(106,54.5),(124,50.5),(160,50.5)],f),yp,k);pit=fx.lerp(fx.hermite([(-14,1.2),(24,0.),(46,-4.),(70,-8.5),(98,-12.),(116,-13.2),(160,-13.6)],f),pp+4.2,k)
    lens=fx.hermite([(-14,46.),(24,45.),(64,40.),(98,37.5),(140,38.),(178,46.),(212,58.),(RISE0,64.),(RISE0+24,64.)],f)
    if f>RISE0:
        q=(f-RISE0)/(RISE1-RISE0);s=fx.smooth(q);z=fx.lerp(P.z,8.45,s)+.0052*max(0,f-RISE1+40)*fx.smooth((f-RISE1+40)/60);x=fx.lerp(P.x,0,fx.smooth(q*1.05));y=fx.lerp(P.y,RC-.16,fx.smooth(q*1.05))
        P=V((x,y,z));dh=math.hypot(PX-x,PY-y)*(1-fx.smooth(q*1.15))*.9;aim=-math.degrees(math.atan2(z,dh+1e-6));pit=fx.lerp(pit,aim,fx.smooth((f-RISE0)/40));yaw=yaw*(1-fx.smooth(q*1.1));lens=fx.lerp(lens,36.,fx.smooth(q*1.25))
    return P,pit,yaw,lens
c=D.cameras.new('CAM');cam=fx.link(D.objects.new('CAM',c));S.camera=cam;c.sensor_width=36;c.clip_start=.03;c.clip_end=600;cam.rotation_mode='QUATERNION';c.dof.use_dof=True;last=None
for f in range(0,N+2):
    P,pit,yaw,lens=cam_at(f);t=f/30;up=fx.smooth((f-RISE0)/(RISE1-RISE0));k=1-.72*up;still=.8-.4*fx.smooth((f-124)/16)*(1-up)
    P=P+V((fx.wob(t,1),fx.wob(t,2),fx.wob(t,3)))*.007*k*still+V((fx.wob(t*.5,8),fx.wob(t*.5,9),0))*.02*up
    a=[fx.wob(t*.8,4)*.005,fx.wob(t*.8,5)*.005,fx.wob(t*.6,6)*.006];a=[q*k*still for q in a]
    q=(Matrix.Rotation(math.radians(yaw)-pi/2+a[2]*.6,3,'Z')@Matrix.Rotation(pi/2+math.radians(pit)+a[0],3,'X')@Matrix.Rotation(a[1],3,'Z')).to_quaternion()
    if last and q.dot(last)<0:q.negate()
    last=q.copy();cam.location=P;cam.rotation_quaternion=q;c.lens=lens
    fd=fx.hermite([(0,3.55),(30,3.3),(56,2.9),(80,3.6),(112,4.6),(140,4.8)],f);dp=(V((PX,PY,.02))-P).length;fd=fx.lerp(fd,dp,fx.smooth((f-150)/40))
    c.dof.focus_distance=fx.lerp(fd,P.z,fx.smooth((f-RISE0)/30));c.dof.aperture_fstop=fx.lerp(fx.hermite([(0,3.2),(60,3.2),(125,5.0),(150,5.0),(210,6.3),(RISE0,8.0)],f),1.0,up)
    for p in('location','rotation_quaternion'):cam.keyframe_insert(p,frame=f)
    c.keyframe_insert('lens',frame=f);c.keyframe_insert('dof.focus_distance',frame=f);c.keyframe_insert('dof.aperture_fstop',frame=f)
fx.linear(cam);fx.linear(c)

house=(-20,-5.35,-30,30,9)
fx.snow((1.6,1.2,2.6),(12,14,5.4),count=4200,flake=.0068,seed=3,avoid=house,name='SNOW_STREET')
fx.snow((0,0,5.2),(10.5,8.5,10.4),count=8500,flake=.0075,wind=(.22,.10),seed=7,avoid=house,start=232,name='SNOW_HEAVY')
fx.snow((4,14,4),(18,13,8),count=4200,flake=.010,seed=9,name='SNOW_FAR')

PZ=lambda x,y:float(ground(np.array([[x]]),np.array([[y]]))[0,0]+asphalt(np.array([[x,x],[x+.01,x+.01]]),np.array([[y,y+.01],[y,y+.01]]))[0][0,0])+.0015
PT={o.name.split('.')[0]:o for o in b_.objects}
for nm,px_,py_,rz,sc,lift in(('S7_PETAL_11',PX,PY,-28,1.18,1.),('S7_PETAL_13',-.40,-1.02,74,1.12,.35)):
    pe=PT[nm];fx.link(pe);hz=fx.link(D.objects.new(nm+'_ROOT',None));pe.parent=hz;pe.matrix_parent_inverse=Matrix();pe.location=(0,.024,0);pe.scale=(sc,)*3;pz=PZ(px_,py_);hz.rotation_mode='XYZ'
    for f in range(0,N+2):
        t=f/30;g=0.
        for f0,am,up_,dn in((126,.30,9,14),(192,.85,10,17),(222,.38,7,13)):
            k=f-f0-(1-lift)*9
            if 0<=k<=up_+dn:g+=lift*am*(fx.smooth(k/up_) if k<up_ else 1-fx.smooth((k-up_)/dn))*(1+.12*math.sin(k*1.9))
        sl=fx.smooth((f-198)/16)*lift;hz.location=(px_+.022*(sl-1),py_-.03*(sl-1),pz);hz.rotation_euler=(max(0,g+.025*(1+fx.wob(t*2.3,6+lift))),.10*g,math.radians(rz)+.35*(sl-1))
        hz.keyframe_insert('location',frame=f);hz.keyframe_insert('rotation_euler',frame=f)
    fx.linear(hz)

fx.steam((.55,3.95,.20),N,direction=(-.35,.6,.10),speed=.42,rise=.10,size=(.10,.80),life=118,rate=3,density=.17,color=(.92,.95,1),seed=4,start=1,end=78,name='EXHAUST_LEFT')

L=T.speak('Paul','Richie。',en='Richie,',start=136,dur=39,loc=(0,CY,.4),face=cam,size=.1);T.name_card('Paul',start=136,end=252,above=L)
T.speak('Paul','Mel 在哪儿？',en='where is Mel?',start=184,dur=69,loc=(0,CY,.4),face=cam,size=.1)

def under(o,n):
    while o:
        if o.name==n:return True
        o=o.parent
for o in D.objects:
    if o.type!='LIGHT' and (under(o,'ESC') or under(o,'ESC2')):o.hide_render=o.hide_viewport=True
yr=next(o for o in D.objects if o.name.startswith('yukon_ROOT'))
for k_,v_ in(('drl',1.),('low',.35)):
    if k_ in yr:yr[k_]=v_
look.lowkey(key=['xb'],fill=.05)
AMB=(1.,.54,.22)
for o in D.objects:
    if o.type!='LIGHT':continue
    l=o.data
    if o.name.startswith('flood'):l.energy*=4
    elif o.name in('sl.003','sl.005'):l.energy=900;l.color=AMB
    elif o.name.startswith('sl.'):l.energy=3800;l.color=AMB
    elif o.name=='sl0':l.energy=420;l.color=AMB
    elif o.name in('esc_hl','esc_hl.001'):l.energy=110;l.color=(.80,.90,1.);l.shadow_soft_size=.05
D.objects['club'].data.energy=14
wn=S.world.node_tree
for n in list(wn.nodes):
    if n.type!='OUTPUT_WORLD':wn.nodes.remove(n)
bg=wn.nodes.new('ShaderNodeBackground');lp=wn.nodes.new('ShaderNodeLightPath');mx=wn.nodes.new('ShaderNodeMix');mx.data_type='RGBA';wn.links.new(lp.outputs['Is Camera Ray'],mx.inputs[0]);mx.inputs[6].default_value=(.018,.031,.058,1);mx.inputs[7].default_value=(.0040,.0050,.0075,1);wn.links.new(mx.outputs[2],bg.inputs[0]);wn.links.new(bg.outputs[0],next(n for n in wn.nodes if n.type=='OUTPUT_WORLD').inputs[0])
key=fx.spot('KEY_SODIUM',(9.2,10.4,3.5),(.2,RC,0),2800,(1.,.58,.26),angle=60,blend=.6,radius=.16)
lc=D.collections.new('KEY_NOT');[lc.objects.link(o) for o in D.objects if o.name.startswith('SNOW_WALK') or o.name=='walk'];key.light_linking.receiver_collection=lc
for c_ in lc.collection_objects:c_.light_linking.link_state='EXCLUDE'
rk=fx.spot('RAKE_LOW',(7.2,6.6,1.25),(0,RC,0),1,(1.,.70,.42),angle=62,blend=.7,radius=.10);fx.key(rk.data,'energy',[(1,0),(RISE0,0),(318,1500),(N+1,1500)])
fx.key(key.data,'energy',[(1,2800),(RISE0,2800),(318,1300),(N+1,1300)])
fx.spot('DOOR_WARM',(-7.4,2.62,1.30),(-3.4,1.6,.1),620,(1.,.60,.26),angle=75,blend=.5,radius=.09)
fx.hide('in1','in2')
look.haze(.0030,box=((-5.3,-9,-.1),(16,26,9)))
S.cycles.max_bounces=max(S.cycles.max_bounces,12);S.cycles.diffuse_bounces=max(S.cycles.diffuse_bounces,5);S.cycles.transmission_bounces=max(S.cycles.transmission_bounces,8)
S.frame_set(1)
T.finish(cam)
