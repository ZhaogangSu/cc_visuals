"""render script"""
import os,sys; R=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..')); sys.path.insert(0,os.path.join(R,'lib'))
import s05 as S, text3d as T, bpy, math, random
from mathutils import Vector as V, Matrix, Euler, Quaternion, noise
S.begin('05-03');S.mood()
sc=bpy.context.scene;N=S.N;rnd=random.Random(503);pi=math.pi
T0=1.0;FC=S.f(T0)-.5
K=.2646/200;SX,SY=35.,0.;HW,HH=99.6,74.8
FAR=V((0,0,-300))
sm=lambda a,b,x:(lambda u:u*u*(3-2*u))(min(1,max(0,(x-a)/(b-a))))

def shoreE(y):return 14+3.2*math.sin(y/19+.6)+1.4*math.sin(y/7.3)+max(0,y-30)*.35
def shoreW(y):return -43+3.4*math.sin(y/23+2.)+1.5*math.sin(y/8.1+1)-max(0,y-38)*.12
def yc(x):return .0042*max(0,x-46)**2-.0030*max(0,-x-104)**2
def zd(x):return .16+5.0*sm(48,16,x)*(1-sm(-50,-108,x))

VK=[(0,3.2),(2.4,3.8),(4.6,6.0),(6.2,8.2),(8.5,10.2),(10.4,13.5),(12.2,17.5),(13.6,20),(16.9,23)]
def vb(t):
    for (a,p),(b,q) in zip(VK,VK[1:]):
        if t<=b:return p+(q-p)*(t-a)/(b-a)
    return VK[-1][1]
JMP=[.35,1.7,2.9,4.5,5.7,7.3,8.8,10.5,11.7,13.2,14.7,16.0]
def pul(t):
    s=.62
    for j in JMP:
        d=t-j
        if d>0:s+=1.75*(1-math.exp(-d/.05))*math.exp(-d/.32)
    return s
DT=1/300;_D=[62.];
for i in range(int(20/DT)):_D.append(_D[-1]-vb(i*DT)*pul(i*DT)*DT*.93)
def D(t):
    x=min(max(t,0)/DT,len(_D)-2);i=int(x);return _D[i]+(_D[i+1]-_D[i])*(x-i)
def Ds(t,w=.75):return sum(D(t+w*(k/6))*math.exp(-(k/6)**2*2) for k in range(-6,7))/sum(math.exp(-(k/6)**2*2) for k in range(-6,7))-(0 if t>w else 0)
LANE=2.3

root=bpy.data.objects.new('CITY',None);sc.collection.objects.link(root);root.rotation_mode='QUATERNION'
dev=bpy.data.objects['pr_device'].matrix_world.copy()
Mroom=dev@Matrix.Translation((0,0,.00535))@Matrix.Scale(K,4)@Matrix.Translation((-SX,-SY,0));Mfar=Matrix.Translation(FAR)
def cons(o,path,pairs,index=-1):
    """render script"""
    for fr,v in pairs:
        if index<0:setattr(o,path,v)
        else:getattr(o,path)[index]=v
        o.keyframe_insert(path,index=index,frame=fr)
    T._interp(o,'CONSTANT',path=path)
for fr,M in((0,Mroom),(FC,Mfar)):
    l,q,s=M.decompose();root.location=l;root.rotation_quaternion=q;root.scale=s
    for p in('location','rotation_quaternion','scale'):root.keyframe_insert(p,frame=fr)
T._interp(root,'CONSTANT')
def add(o,par=None):
    sc.collection.objects.link(o);o.parent=par or root;return o
def mesh(name,v,f,mat,uv=None,at=None,par=None,smooth=False):
    """render script"""
    m=bpy.data.meshes.new(name);m.from_pydata(v,[],f);m.materials.append(mat)
    if uv:
        l=m.uv_layers.new();i=[0]*len(m.loops);m.loops.foreach_get('vertex_index',i);l.data.foreach_set('uv',[c for k in i for c in uv[k]])
    for n,a in(at or {}).items():m.attributes.new(n,'FLOAT','POINT').data.foreach_set('value',a)
    if smooth:m.polygons.foreach_set('use_smooth',[True]*len(m.polygons))
    m.update();return add(bpy.data.objects.new(name,m),par)
def far_only(o):cons(o,'hide_render',[(0,True),(FC,False)]);return o
class Buf:
    def __init__(s):s.v=[];s.f=[];s.a={}
    def at(s,n,**k):
        for q,x in k.items():s.a.setdefault(q,[]).extend([x]*n)
    def box(s,c,d,rz=0,z0=None,ch=0,**k):
        x,y,z=c;a,b,h=d[0]/2,d[1]/2,d[2];co,si=math.cos(rz),math.sin(rz);n=len(s.v)
        P=[(-a,-b),(a,-b),(a,b),(-a,b)];rows=[(0,z),(0,z+h-ch)]+([(ch,z+h)] if ch else [])
        for i,zz in rows:
            for px,py in P:px-=math.copysign(i,px);py-=math.copysign(i,py);s.v.append((x+px*co-py*si,y+px*si+py*co,zz))
        for r in range(len(rows)-1):
            for j in range(4):s.f.append((n+r*4+j,n+r*4+(j+1)%4,n+r*4+4+(j+1)%4,n+r*4+4+j))
        e=n+4*(len(rows)-1);s.f.append((e,e+1,e+2,e+3));s.at(4*len(rows),**k)
    def tube(s,p,q,r,r2=None,m=5,**k):
        p,q=V(p),V(q);d=(q-p).normalized();a=d.orthogonal().normalized();b=d.cross(a);n=len(s.v)
        for c,rr in((p,r),(q,r if r2 is None else r2)):
            for i in range(m):w=2*pi*i/m;s.v.append(tuple(c+(a*math.cos(w)+b*math.sin(w))*rr))
        for i in range(m):s.f.append((n+i,n+(i+1)%m,n+m+(i+1)%m,n+m+i))
        s.f.append(tuple(n+i for i in range(m))[::-1]);s.f.append(tuple(n+m+i for i in range(m)));s.at(2*m,**k)
    def beam(s,p,q,w,d,**k):
        """render script"""
        p,q=V(p),V(q);n=len(s.v);ax=V((1,0,0));t=(q-p).normalized();ay=t.cross(ax).normalized()
        for c in(p,q):
            for a,b in((-1,-1),(1,-1),(1,1),(-1,1)):s.v.append(tuple(c+ax*a*w/2+ay*b*d/2))
        s.f+=[(n,n+1,n+5,n+4),(n+1,n+2,n+6,n+5),(n+2,n+3,n+7,n+6),(n+3,n,n+4,n+7),(n+3,n+2,n+1,n),(n+4,n+5,n+6,n+7)];s.at(8,**k)
    def obj(s,name,mat,**k):return mesh(name,s.v,s.f,mat,at=s.a,**k)

class Mat:
    def __init__(s,name):
        s.m=bpy.data.materials.new('MAP_'+name);s.m.use_nodes=True;s.t=s.m.node_tree;s.t.nodes.clear();s.out=s.n('OutputMaterial')
    def n(s,k,**p):
        x=s.t.nodes.new('ShaderNode'+k)
        for a,b in p.items():setattr(x,a,b)
        return x
    def set(s,sock,v):
        if hasattr(v,'is_output') or isinstance(v,bpy.types.NodeSocket):s.t.links.new(v,sock)
        elif v is not None:sock.default_value=v
    def math(s,op,a,b=None,c=None):
        x=s.n('Math',operation=op)
        for i,v in enumerate((a,b,c)):
            if v is not None:s.set(x.inputs[i],v)
        return x.outputs[0]
    def attr(s,n):return s.n('Attribute',attribute_name=n).outputs['Fac']
    def clock(s):
        x=s.n('Value');o=x.outputs[0]
        for fr in(1,N):o.default_value=(fr-1)/30;o.keyframe_insert('default_value',frame=fr)
        for fc in T._fc(s.t):
            for k in fc.keyframe_points:k.interpolation='LINEAR'
        return o
    def surf(s,x):s.t.links.new(x,s.out.inputs[0]);return s.m
    def bsdf(s,col,rough,metal=0,em=None,st=None,**k):
        b=s.n('BsdfPrincipled');P=b.inputs;s.set(P['Base Color'],(*col,1));s.set(P['Roughness'],rough);P['Metallic'].default_value=metal
        if em:s.set(P['Emission Color'],em if not isinstance(em,tuple) else (*em,1));s.set(P['Emission Strength'],st)
        for a,v in k.items():s.set(P[a.replace('_',' ')],v)
        return b
def emit(name,col,st):
    M=Mat(name);e=M.n('Emission');e.inputs[0].default_value=(*col,1);e.inputs[1].default_value=st;return M.surf(e.outputs[0])
def ribbon(name,col,core,halo,sharp,flow=0,sp=6,L=14):
    """render script"""
    M=Mat(name);uv=M.n('SeparateXYZ');M.set(uv.inputs[0],M.n('UVMap').outputs[0]);d=M.math('ABSOLUTE',uv.outputs[1])
    c=M.math('MULTIPLY',M.math('SMOOTH_MIN',1.,M.math('EXPONENT',M.math('MULTIPLY',M.math('POWER',M.math('MULTIPLY',d,sharp),2.),-1.)),.01),core)
    h=M.math('MULTIPLY',M.math('POWER',M.math('SUBTRACT',1.,d),3.),halo);s=M.math('ADD',c,h)
    s=M.math('MULTIPLY',s,M.attr('b'))
    if flow:
        w=M.math('SINE',M.math('MULTIPLY',M.math('ADD',uv.outputs[0],M.math('MULTIPLY',M.clock(),sp)),2*pi/L));w=M.math('POWER',M.math('MULTIPLY_ADD',w,.5,.5),6.)
        s=M.math('MULTIPLY',s,M.math('MULTIPLY_ADD',w,flow,1.))
    e=M.n('Emission');e.inputs[0].default_value=(*col,1);M.set(e.inputs[1],s);a=M.n('AddShader');M.t.links.new(e.outputs[0],a.inputs[0]);M.t.links.new(M.n('BsdfTransparent').outputs[0],a.inputs[1])
    return M.surf(a.outputs[0])
AMB=(1.,.36,.055);BLU=(.05,.2,.75)
m_art=ribbon('主干',AMB,.75,.10,5.,.7);m_loc=ribbon('支路',BLU,.36,.035,5.,1.4,4,22);m_line=ribbon('车道边线',(1.,.42,.08),1.1,.06,3.2)

M=Mat('地');nz=M.n('TexNoise');nz.inputs['Scale'].default_value=.35;nz.inputs['Detail'].default_value=6;M.set(nz.inputs['Vector'],M.n('TexCoord').outputs['Object'])
r_=M.math('MULTIPLY_ADD',nz.outputs[0],.35,.35);m_land=M.surf(M.bsdf((.010,.014,.022),r_,0,(.02,.05,.12),.05).outputs[0])

M=Mat('水');tc=M.n('TexCoord').outputs['Object'];ck=M.clock();h=None
for scl,sp,w in((.55,.5,1.),(2.3,1.1,.42),(7.,1.8,.14)):
    mp=M.n('Mapping');M.set(mp.inputs[0],tc);mp.inputs['Scale'].default_value=(1.0,.55,1);z=M.n('TexNoise',noise_dimensions='4D');M.set(z.inputs['Vector'],mp.outputs[0]);M.set(z.inputs['W'],M.math('MULTIPLY',ck,sp*.6));z.inputs['Scale'].default_value=scl;z.inputs['Detail'].default_value=2
    q=M.math('MULTIPLY',z.outputs[0],w);h=q if h is None else M.math('ADD',h,q)
bp=M.n('Bump');bp.inputs['Strength'].default_value=.55;bp.inputs['Distance'].default_value=.22;M.set(bp.inputs['Height'],h)
m_water=M.surf(M.bsdf((.0015,.004,.009),.06,0,(.01,.05,.12),.02,Normal=bp.outputs[0],Specular_IOR_Level=.9).outputs[0])

M=Mat('楼');ge=M.n('NewGeometry');pz=M.n('SeparateXYZ');M.set(pz.inputs[0],M.n('TexCoord').outputs['Object']);rr=M.attr('rv')
up=M.math('EXPONENT',M.math('MULTIPLY',pz.outputs[2],-.9));fr_=M.n('LayerWeight');fr_.inputs[0].default_value=.25
st=M.math('ADD',M.math('MULTIPLY',up,M.math('MULTIPLY_ADD',rr,.16,.03)),M.math('MULTIPLY',fr_.outputs['Facing'],M.math('MULTIPLY_ADD',rr,.03,.012)))
mx=M.n('MixRGB') if hasattr(bpy.types,'ShaderNodeMixRGB') else None
if mx:mx.inputs[1].default_value=(.10,.30,.85,1);mx.inputs[2].default_value=(1.,.40,.10,1);M.set(mx.inputs[0],M.math('GREATER_THAN',rr,.62));ecol=mx.outputs[0]
else:ecol=(.12,.32,.85)
nz=M.n('TexNoise');nz.inputs['Scale'].default_value=9;M.set(nz.inputs['Vector'],M.n('TexCoord').outputs['Object'])
m_bld=M.surf(M.bsdf((.05,.085,.14),M.math('MULTIPLY_ADD',nz.outputs[0],.3,.2),0,ecol,st,Coat_Weight=.4,Coat_Roughness=.25).outputs[0])

m_win=emit('窗光',(1.,.62,.28),.9)

LAMP=5.
M=Mat('桥面');uv=M.n('SeparateXYZ');M.set(uv.inputs[0],M.n('UVMap').outputs[0]);g=M.math('PINGPONG',uv.outputs[0],LAMP/2);g=M.math('EXPONENT',M.math('MULTIPLY',M.math('POWER',g,2.),-1.1))
g=M.math('MULTIPLY',g,M.math('MULTIPLY_ADD',M.math('ABSOLUTE',uv.outputs[1]),.7,.3));nz=M.n('TexNoise');nz.inputs['Scale'].default_value=3;nz.inputs['Detail'].default_value=8;M.set(nz.inputs['Vector'],M.n('TexCoord').outputs['Object'])
bp=M.n('Bump');bp.inputs['Strength'].default_value=.3;bp.inputs['Distance'].default_value=.02;M.set(bp.inputs['Height'],nz.outputs[0])
m_deck=M.surf(M.bsdf((.022,.024,.028),M.math('MULTIPLY_ADD',nz.outputs[0],.7,.0),0,(1.,.42,.12),M.math('MULTIPLY',g,.045),Normal=bp.outputs[0]).outputs[0])
m_dash=emit('虚线',(.75,.85,1.),.55);m_bulb=emit('灯头',(1.,.55,.2),9.)
M=Mat('桥塔');pz=M.n('SeparateXYZ');M.set(pz.inputs[0],M.n('TexCoord').outputs['Object']);wash=M.math('EXPONENT',M.math('MULTIPLY',M.math('ABSOLUTE',M.math('SUBTRACT',pz.outputs[2],5.2)),-.20))
m_tow=M.surf(M.bsdf((.30,.33,.38),.5,0,(.42,.62,1.),M.math('MULTIPLY',wash,.13)).outputs[0])
m_steel=Mat('钢');m_steel=m_steel.surf(m_steel.bsdf((.03,.034,.04),.38,.8).outputs[0])

M=Mat('拉索');d=M.math('SUBTRACT',M.clock(),M.attr('t'));on=M.math('MINIMUM',1.,M.math('MAXIMUM',0.,M.math('MULTIPLY',d,4.)));fl=M.math('MULTIPLY',on,M.math('EXPONENT',M.math('MULTIPLY',M.math('MAXIMUM',d,0.),-2.6)))
m_cab=M.surf(M.bsdf((.2,.22,.25),.4,.5,(.55,.78,1.),M.math('ADD',M.math('MULTIPLY_ADD',on,.50,.015),M.math('MULTIPLY',fl,2.2))).outputs[0])
m_red=emit('红灯',(1.,.02,.01),6.);m_tail=emit('别的车尾灯',(1.,.03,.01),2.2);m_head=emit('别的车头灯',(1.,.9,.72),4.)

def rrect(w,h,r,n=8):
    P=[]
    for cx,cy,a in((w-r,h-r,0),(-w+r,h-r,90),(-w+r,-h+r,180),(w-r,-h+r,270)):
        for i in range(n+1):t=math.radians(a+90*i/n);P.append((cx+r*math.cos(t),cy+r*math.sin(t)))
    return P
IN=rrect(HW,HH,6.8)
def inside(x,y,g=0):
    dx,dy=abs(x-SX),abs(y-SY)
    if dx>HW-g or dy>HH-g:return False
    ex,ey=dx-(HW-6.8),dy-(HH-6.8);return not(ex>0 and ey>0 and math.hypot(ex,ey)>6.8-g)
wt=[(SX+x,SY+y,0) for x,y in IN];mesh('水_屏内',wt,[tuple(range(len(wt)))],m_water)
far_only(mesh('水_外',[(-420,-420,-.02),(420,-420,-.02),(420,420,-.02),(-420,420,-.02)],[(0,1,2,3)],m_water))
def land(name,fn,sg,y0,y1,xe,z,far):
    v=[];f=[];Y=[y0+(y1-y0)*i/160 for i in range(161)]
    for y in Y:
        a=fn(y);e=xe
        if not far:
            dy=abs(y-SY);ey=dy-(HH-6.8);cut=HW-6.8+math.sqrt(max(0,6.8**2-ey*ey)) if ey>0 else HW;e=SX+sg*cut
        v+=[(a,y,-.03),(a+sg*.12,y,z),(e,y,z)]
    for i in range(160):
        for k in(0,1):q=(i*3+k,i*3+k+1,i*3+k+4,i*3+k+3);f.append(q if sg<0 else q[::-1])
    o=mesh(name,v,f,m_land)
    if far:far_only(o);
    return o
for n,fn,sg in(('岛',shoreE,1),('新泽西',shoreW,-1)):
    land(n,fn,sg,-HH,HH,0,.10,False);land(n+'_外',fn,sg,-400,400,sg*400,.09,True)
def dry(x,y,g=1.):return x>shoreE(y)+g or x<shoreW(y)-g

class Rib:
    def __init__(s):s.v=[];s.f=[];s.uv=[];s.b=[]
    def path(s,P,w,b=1.,u=0.,z=None):
        n=len(s.v)
        for i,p in enumerate(P):
            a,c=V(P[max(0,i-1)][:2]),V(P[min(len(P)-1,i+1)][:2]);t=(c-a).normalized();nn=V((-t.y,t.x));zz=p[2] if len(p)>2 else z
            for k in(-1,1):s.v.append((p[0]+nn.x*w*k,p[1]+nn.y*w*k,zz));s.uv.append((u,k));s.b.append(b if not callable(b) else b(p[0],p[1]))
            if i<len(P)-1:u+=(V(P[i+1][:2])-V(p[:2])).length
        for i in range(len(P)-1):s.f.append((n+2*i,n+2*i+2,n+2*i+3,n+2*i+1))
    def obj(s,name,mat):return mesh(name,s.v,s.f,mat,uv=s.uv,at={'b':s.b}) if s.v else None
CLR=[(37,53.5,3.8,31.5),(17,40,-23,-3.5)]
def free(x,y,g=0):return not any(a-g<x<b+g and c-g<y<d+g for a,b,c,d in CLR)
def dimf(x,y):
    d=math.hypot(x-10,y)/230;b=max(0,1-d*d)
    if x<-60:b*=max(.0,1-(-60-x)/75)**1.5
    return b
RB={(k,i):Rib() for k in('art','loc') for i in(0,1)}
def road(kind,P,w,b=1.,z=.13):
    """render script"""
    run=[];last=None;u=0
    def flush():
        if len(run)>1:RB[(kind,last)].path(run,w,lambda x,y:b*dimf(x,y),u,z)
    for p in P:
        ok=dry(p[0],p[1],.6);k=0 if inside(p[0],p[1],.8) else 1
        if not ok:flush();run=[];last=None;continue
        if last is not None and k!=last:
            if k==1:run.append(p)
            flush();run=run[-1:]
        run.append(p);last=k
    flush()
def grid(cx,cy,ang,nx,ny,sx,sy,side,seed):
    r=random.Random(seed);ca,sa=math.cos(ang),math.sin(ang);X=[0];Y=[0]
    for i in range(nx):X.append(X[-1]+sx*r.uniform(.75,1.3))
    for i in range(ny):Y.append(Y[-1]+sy*r.uniform(.75,1.3))
    mx_,my_=X[-1]/2,Y[-1]/2;w=lambda a,b:(cx+(a-mx_)*ca-(b-my_)*sa+.9*math.sin(b/17+seed),cy+(a-mx_)*sa+(b-my_)*ca+.8*math.sin(a/21+seed))
    cells=[]
    for hor,A,B in((0,X,Y),(1,Y,X)):
        for i,a in enumerate(A):
            art=i%6==3
            P=[w(a,B[0]+(B[-1]-B[0])*j/int((B[-1]-B[0])/1.5)) if not hor else w(B[0]+(B[-1]-B[0])*j/int((B[-1]-B[0])/1.5),a) for j in range(int((B[-1]-B[0])/1.5)+1)]
            for q in _split(P,side,r,.10 if not art else 0):road('art' if art else 'loc',q,.75 if art else .42,1. if art else r.uniform(.45,1.))
    for i in range(nx):
        for j in range(ny):cells.append((w((X[i]+X[i+1])/2,(Y[j]+Y[j+1])/2),X[i+1]-X[i],Y[j+1]-Y[j]))
    return cells,ang
def _split(P,side,r,miss):
    out=[];run=[]
    for p in P:
        ok=(p[0]>5 if side>0 else p[0]<-30) and free(p[0],p[1]) and abs(p[1]-yc(p[0]))>(1. if p[0]>47 or p[0]<-108 else 5.6)
        if ok:run.append(p)
        else:
            if len(run)>2:out.append(run)
            run=[]
    if len(run)>2:out.append(run)
    return [q for q in out if r.random()>=miss]
C1=grid(112,0,math.radians(-6),32,40,6.2,8.4,1,3);C2=grid(-128,0,math.radians(17),26,34,7.0,9.0,-1,8)

for fn,sg,o in((shoreE,1,2.2),(shoreW,-1,3.)):
    P=[(fn(y)+sg*o,y) for y in [i*1.5 for i in range(-90,91)]]
    for q in _split(P,sg,rnd,0):road('art',q,.7,.8)
for(k,i),r in RB.items():
    o=r.obj(f'路_{k}_{i}',m_art if k=='art' else m_loc)
    if i and o:far_only(o)

NR=14;rings=[Buf() for _ in range(NR)];wins=[Buf() for _ in range(NR)];outer=Buf();owin=Buf();HIT=(56,8)
def clear(x,y):return free(x,y,1.2) and abs(y-yc(x))>6.3 and dry(x,y,3.6)
for cells,ang in(C1,C2):
    for(cx,cy),w,h in cells:
        if not(-215<cx<215 and -150<cy<150):continue
        nj=cx<0;b=dimf(cx,cy)
        if rnd.random()<(.50 if nj else .10):continue
        na=rnd.choice((1,2,2)) ;nb=rnd.choice((1,2,2,3))
        for i in range(na):
            for j in range(nb):
                if rnd.random()<.12:continue
                bw,bh=(w-1.3)/na,(h-1.3)/nb;px,py=(-(w-1.3)/2+bw*(i+.5)),(-(h-1.3)/2+bh*(j+.5));x=cx+px*math.cos(ang)-py*math.sin(ang);y=cy+px*math.sin(ang)+py*math.cos(ang)
                if not clear(x,y):continue
                near=math.exp(-((y-yc(x))/26)**2);H=rnd.choice((.7,.9,1.1,1.5,2.))*(1+1.1*near*rnd.random())*(.7 if nj else 1);ins=inside(x,y,3)
                k=min(NR-1,int(math.hypot(x-HIT[0],y-HIT[1])/9));B,W=(rings[k],wins[k]) if ins else (outer,owin)
                sx_,sy_=bw*rnd.uniform(.62,.86),bh*rnd.uniform(.62,.86);rv=rnd.random()*b
                B.box((x,y,.1),(sx_,sy_,H),ang,ch=.07,rv=rv)
                if H>1.4 and rnd.random()<.6:B.box((x,y,.1+H),(sx_*.55,sy_*.5,H*.35),ang,ch=.05,rv=rv*.6)
                if b>.25:
                    for _ in range(rnd.choice((0,1,2,3))):
                        s_=rnd.choice((-1,1));zz=.1+H*rnd.uniform(.25,.8);
                        if rnd.random()<.65:lx,ly,dx,dy=s_*(sx_/2+.005),rnd.uniform(-.35,.35)*sy_,.02,.13
                        else:lx,ly,dx,dy=rnd.uniform(-.35,.35)*sx_,s_*(sy_/2+.005),.13,.02
                        W.box((x+lx*math.cos(ang)-ly*math.sin(ang),y+lx*math.sin(ang)+ly*math.cos(ang),zz),(dx,dy,.09),ang)
def rise(o,t,z0=.004,d=.62):
    """render script"""
    S.key(o,'scale',[(0,z0),(t,z0),(t+d*.55,1.16),(t+d*.85,.95),(t+d*1.2,1.)],index=2)
for k in range(NR):
    for B,m in((rings[k],m_bld),(wins[k],m_win)):
        if B.v:rise(B.obj(f'楼_{k}',m),.52+.075*k)
for B,m in((outer,m_bld),(owin,m_win)):
    if B.v:far_only(B.obj('楼_外',m))

B=Buf()
for i in range(26):
    x,y=-52-rnd.random()*22,rnd.choice((-1,1))*rnd.uniform(9,40)
    if y>5 and -72<x<-54 and y<42:continue
    if dry(x,y,3):
        r=rnd.uniform(1.,1.9);B.tube((x,y,.1),(x,y,.1+r*.9),r,m=28,rv=rnd.random()*.45)
if B.v:rise(B.obj('油罐',m_bld),1.5)

BR=bpy.data.objects.new('桥',None);add(BR);S.key(BR,'scale',[(0,.02),(1.15,.02),(1.75,1.06),(2.05,.98),(2.35,1.)],index=2)
Xs=[150-i*.75 for i in range(int(330/.75)+1)];TW=(9.,-37.);W=3.7;G=[-LANE,LANE]
def split_far(name,build):
    """render script"""
    for far,sel in((0,[x for x in Xs if inside(x,yc(x),.6) and -63<x<133]),(1,[x for x in Xs if x>=132]),(1,[x for x in Xs if x<=-62.8])):
        if len(sel)<2:continue
        o=build(sel)
        if o and far:far_only(o)
def deck(sel):
    v=[];f=[];uv=[];n=0
    for g in G:
        n=len(v)
        for x in sel:
            z=zd(x);y=yc(x)+g;q=[(-W/2,-.32),(-W/2,.09),(-W/2+.08,.09),(-W/2+.08,0),(W/2-.08,0),(W/2-.08,.09),(W/2,.09),(W/2,-.32)]
            for a,b in q:v.append((x,y+a,max(z+b,.105) if b<0 else z+b));uv.append((x,a/(W/2)))
        for i in range(len(sel)-1):
            for k in range(8):f.append((n+i*8+k,n+i*8+(k+1)%8,n+i*8+8+(k+1)%8,n+i*8+8+k)[::-1])
    return mesh('桥面',v,f,m_deck,uv=uv,par=BR)
split_far('d',deck)
def lines(sel):
    r=Rib();[r.path([(x,yc(x)+g+s*(W/2-.02),zd(x)+.105) for x in sel],.13,lambda x,y:max(.10,dimf(x,y))*(1 if x>-100 else max(0,1-(-100-x)/38))) for g in G for s in(-1,1)];o=r.obj('边线',m_line);o.parent=BR;return o
split_far('l',lines)
def dashes(sel):
    v=[];f=[]
    for g in G:
        for s in(-.6,.6):
            x=max(sel)
            while x-.9>min(sel):
                if x>-128:
                    n=len(v)
                    for xx,k in((x,-1),(x,1),(x-.8,1),(x-.8,-1)):v.append((xx,yc(xx)+g+s+k*.03,zd(xx)+.012))
                    f.append((n,n+1,n+2,n+3))
                x-=2.4
    return mesh('虚线',v,f,m_dash,par=BR) if v else None
split_far('s',dashes)
def lamps(sel):
    P=Buf();L=Buf();a=math.floor(max(sel)/LAMP)*LAMP
    while a>min(sel):
        if a>-126:
            for s in(-1,1):
                y=yc(a)+s*(LANE+W/2+.06);z=zd(a);top=(a,y-s*.55,z+1.62);P.tube((a,y,z-.1),(a,y,z+1.45),.028,.018);P.tube((a,y,z+1.45),top,.018);L.box((a,top[1],z+1.585),(.17,.09,.03))
        a-=LAMP

    x=max(sel)
    while x>min(sel):
        if x>-126 and zd(x)>.6:
            for g in G:
                for s in(-1,1):P.box((x,yc(x)+g+s*(W/2-.04),zd(x)+.09),(.05,.05,.17))
        x-=1.25
    if P.v:P.obj('灯杆',m_steel,par=BR);
    o=L.obj('灯头',m_bulb,par=BR) if L.v else None
    if min(sel)<-63.5 or max(sel)>134:far_only(bpy.data.objects[-1] if 0 else P_last(P))
    return o
def P_last(P):return next(o for o in reversed(list(root.children_recursive)) if o.name.startswith('灯杆'))
split_far('p',lamps)

B=Buf();x=44.
while x>-104:
    if zd(x)>.8 and not -39<x<11:
        for g in G:
            for s in(-1,1):B.box((x,g+s*1.1,-.1),(.5,.42,zd(x)-.2))
            B.box((x,g,zd(x)-.62),(.6,3.3,.32))
    x-=7.
B.obj('桥墩',m_tow,par=BR)

B=Buf();C=Buf();RD=Buf();DK=zd(-14);TOP=DK+13.5
for i,tx in enumerate(TW):
    sg=1 if i==0 else -1
    B.box((tx,0,-.1),(3.6,10.6,.9),ch=.2)
    for g in G:
        s0=1 if g>0 else -1
        for out in(1,0):
            y0=s0*(LANE+W/2+.30) if out else s0*.26;y1=y0+(s0*2.7 if out else s0*.0);yb=y0-(s0*1.15 if out else 0);B.beam((tx,yb,.5),(tx,y1,TOP),1.15,.62 if out else .40)
            RD.box((tx,y1,TOP),(.16,.16,.16))
            for side in(1,-1):
                for c in range(11):
                    u=(c+1)/11;dx=side*(2.4+u*(19.6 if side*sg<0 else 17.5));z1=DK+4.6+u*8.2;yy=y0+(y1-y0)*(z1-.5)/(TOP-.5);xe=tx+dx;t=1.75+(9+17.5-xe)/62*4.6+rnd.uniform(-.05,.05)
                    C.tube((tx+side*.35,yy,z1),(xe,g+(1 if out else -1)*s0*(W/2-.02),zd(xe)+.08),.036,m=4,t=t)
        B.box((tx,g,DK-.75),(1.0,W+.5,.42))
B.obj('桥塔',m_tow,par=BR);C.obj('拉索',m_cab,par=BR);rd=RD.obj('塔顶红灯',m_red,par=BR)
nd=m_red.node_tree.nodes;e=next(n for n in nd if n.type=='EMISSION').inputs[1]
for k in range(0,18):
    for a,v in((0,.6),(.18,9),(.55,9),(.8,.6)):e.default_value=v;e.keyframe_insert('default_value',frame=S.f(k*1.4+a))

dot=bpy.data.objects.new('DOT',None);add(dot);HS=1.
P=[(-.78,.10),(-.80,.30),(-.52,.36),(-.34,.55),(.62,.58),(.76,.50),(.80,.12)]
v=[];f=[];n=len(P);prof=[(1,.0),(.86,.0)]
for y,q in((-.27,.94),(-.29,1),(.29,1),(.27,.94)):
    for px,pz in P:v.append((px*q,y*(.86 if pz>.4 else 1),.10+(pz-.10)*(q if pz>.4 else 1)))
for r in range(3):
    for i in range(n):f.append((r*n+i,r*n+(i+1)%n,(r+1)*n+(i+1)%n,(r+1)*n+i))
f+= [tuple(range(n))[::-1],tuple(3*n+i for i in range(n))]
M=Mat('灵车');m_car=M.surf(M.bsdf((.004,.004,.005),.12,0,Coat_Weight=1.).outputs[0]);mesh('灵车',v,f,m_car,par=dot)
B=Buf()
for x in(-.5,.5):
    for y in(-.27,.27):B.tube((x,y-.04,.11),(x,y+.04,.11),.11,m=14)
B.obj('车轮',m_car,par=dot);B=Buf()
for y in(-.22,.22):B.box((.80,y,.30),(.02,.09,.04))
B.obj('灵车尾灯',m_tail,par=dot);B=Buf()
for y in(-.21,.21):B.box((-.80,y,.22),(.02,.09,.05))
B.obj('灵车头灯',m_head,par=dot)
def disc(name,r0,r1,mat,par,n=64,z=0):
    v=[];f=[];uv=[]
    for r in(r0,r1):
        for i in range(n):a=2*pi*i/n;v.append((r*math.cos(a),r*math.sin(a),z));uv.append((0,(r-r0)/(r1-r0)))
    for i in range(n):f.append((i,n+i,n+(i+1)%n,(i+1)%n))
    return mesh(name,v,f,mat,uv=uv,par=par)
m_blue=emit('点蓝',(.012,.20,1.),1.9);m_white=emit('点白',(.85,.93,1.),1.15)
face=bpy.data.objects.new('点面',None);add(face,dot);face.location=(.05,0,.98)
ds_=[disc('点_蓝',.0005,.235,m_blue,face,z=.004),disc('点_白边',.235,.315,m_white,face,z=.002)]
def soft(name,col,st,ring):
    """render script"""
    M=Mat(name);uv=M.n('SeparateXYZ');M.set(uv.inputs[0],M.n('UVMap').outputs[0]);q=uv.outputs[1];oi=M.n('ObjectInfo').outputs['Alpha']
    s=M.math('POWER',M.math('SUBTRACT',1.,q),2.4) if not ring else M.math('ADD',M.math('MULTIPLY',M.math('POWER',q,9.),1.),.10)
    e=M.n('Emission');e.inputs[0].default_value=(*col,1);M.set(e.inputs[1],M.math('MULTIPLY',M.math('MULTIPLY',s,st),oi));a=M.n('AddShader');M.t.links.new(e.outputs[0],a.inputs[0]);M.t.links.new(M.n('BsdfTransparent').outputs[0],a.inputs[1]);return M.surf(a.outputs[0])
m_h=soft('点晕',(.03,.26,1.),.42,0);m_r=soft('点圈',(.05,.32,1.),.75,1)
disc('点_晕',.30,.95,m_h,face,z=-.01);gl=disc('路面蓝光',.02,2.1,m_h,dot,z=.03);gl.color=(1,1,1,.9)
for k in range(2):
    o=disc(f'呼吸圈{k}',.0005,1.,m_r,dot,z=.035+.004*k);t=-k*1.05
    while t<16.8:
        for a,s,al in((0,.25,0),(.12,.5,.95),(1.5,2.3,.25),(2.05,2.7,0)):
            o.scale=(s,s,1);o.color=(1,1,1,al);fr=S.f(t+a);o.keyframe_insert('scale',frame=fr);o.keyframe_insert('color',frame=fr)
        t+=2.1

def dscale(t):return 1+3.6*(1-sm(.9,3.6,t))
for fr in range(0,N+2):
    t=(fr-1)/30;x=D(t);dx=.15;p=V((x,yc(x)+LANE,zd(x)));br=sm(1.15,1.75,t);p.z=.16+(p.z-.16)*br+.02
    dot.location=p;dot.rotation_euler=(0,math.atan((zd(x+dx)-zd(x-dx))/(2*dx))*-1*br,math.atan((yc(x+dx)-yc(x-dx))/(2*dx)));s=dscale(t);dot.scale=(s,s,s)
    for q in('location','rotation_euler','scale'):dot.keyframe_insert(q,frame=fr)
T._interp(dot,'LINEAR')

for i in range(15):
    west=i<8;B=Buf();L=Buf();B.box((0,0,.06),(1.0,.46,.22),ch=.04);B.box((.08,0,.28),(.55,.40,.16),ch=.05);sg=1 if west else -1
    for y in(-.17,.17):L.box((.505*sg if west else -.505*sg*-1,y,.17),(.02,.09,.05))
    c=bpy.data.objects.new('车',None);add(c);B.obj('车身',m_car,par=c);L.obj('车灯',m_tail if west else m_head,par=c)
    ln=(-1.15,1.15)[i%2];x0=(40-i*15.5) if west else(-150+(i-8)*31);sp=-3.4 if west else 8.5
    for t in(0,4,8,12,16.9):
        for q in range(1):
            x=x0+sp*t
            c.location=(x,yc(x)+(LANE+ln if west else -LANE+ln),zd(x)+.01);c.keyframe_insert('location',frame=S.f(t))
    for t in [k*.5 for k in range(34)]:x=x0+sp*t;c.location=(x,yc(x)+(LANE+ln if west else -LANE+ln),zd(x)+.01);c.keyframe_insert('location',frame=S.f(t))
    T._interp(c,'LINEAR');far_only(c)
    for o in c.children:far_only(o)

B=Buf();r=random.Random(9)
for i in range(5200):
    x,y,z=r.uniform(-125,75),r.gauss(2,11),r.uniform(0,26);s=r.uniform(.010,.024);B.tube((x,y,z),(x,y,z+s*1.6),s,m=4)
for k in(0,1):
    M=m_dash if k else None
    if k==0:
        m_sn=Mat('雪');m_sn=m_sn.surf(m_sn.bsdf((.8,.86,.95),.6,0,(.6,.75,1.),.16).outputs[0]);o=B.obj('雪',m_sn)
        for t,zz in((0,6.),(16.9,-7.)):o.location=(-t*.12,t*.35,zz);o.keyframe_insert('location',frame=S.f(t))
        T._interp(o,'LINEAR');far_only(o)

d=bpy.data.lights.new('MOON','AREA');d.size=160;d.color=(.35,.55,1.);d.use_shadow=True;o=add(bpy.data.objects.new('MOON',d));o.location=(-60,70,120);o.rotation_euler=(V((60,-70,-120))).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;o.visible_glossy=False
S.key(d,'energy',[(0,0),(T0+.02,0),(2.2,16000)]);far_only(o)

def cx(t):return Ds(t)+7.2+5.2*(1-sm(4.4,6.8,t))
TS=14.25;Xstop=cx(TS)-7.6
def cxs(t):
    if t<=TS:return cx(t)
    u=t-TS;x0=cx(TS);v0=(cx(TS)-cx(TS-.1))/.1
    return Xstop+(x0-Xstop)*math.exp(-u*3.1)*math.cos(u*3.3)-.42*max(0,u-.5)+(v0+3.1*(x0-Xstop))*u*math.exp(-u*5.2)
K_=[]
A=lambda t:V((D(t),yc(D(t))+LANE,zd(D(t))))
Kdive=[(0,(150,-150,470),(38,-14,0),29),(.42,(133,-112,390),(42,-6,0),28),(.76,(95,-40,185),(53,0,0),26),(1.0,(81,-7,74),(57,0,0),25),(1.32,(79,7,45),(50,13,0),24),
 (1.9,(74.5,13,30),(48,16,0),24),(2.75,(73.5,13.5,26.5),(47,12.5,0),24),(3.5,(69,7.5,17.5),(39,0,.5),24)]
for t,p,q,l in Kdive:K_.append((t,V(p),V(q),l))
for t,h,dy,aim,aimz,ty in((4.5,8.2,-.6,26,1.6,-5.2),(5.5,3.7,-.5,22,2.4,-1.2),(6.6,1.95,-.6,22,2.5,-.4),(7.8,1.75,.2,22,2.6,.4),(8.8,1.55,.7,24,2.6,1.6),(9.9,1.5,.5,24,2.7,2.2),(11.,1.35,-.3,24,2.6,.6),(12.2,1.25,-.1,24,3.6,0),(13.0,1.2,.1,24,3.6,.0),(13.6,1.2,.15,24,2.2,.0),(14.25,1.35,.1,24,1.35,0)):
    x=cxs(t);K_.append((t,V((x,yc(x)+LANE+dy,zd(x)+h)),V((x-aim,yc(x-aim)+LANE+ty,zd(x-aim)*.0+zd(x)+aimz)),22 if t>11 else 24))
for t in(15.0,15.8,16.9):
    x=cxs(t);K_.append((t,V((x,yc(x)+LANE+.1,zd(x)+1.55+.10*(t-15))),V((x-24,LANE+.1,zd(x)+2.0+.2*(t-15))),24))

PK=[(k[0],k[1]) for k in K_];QK=[(k[0],k[2]) for k in K_];LK=[(k[0],V((k[3],0,0))) for k in K_];ZK=[(a,V((b,0,0))) for a,b in((0,0),(1.0,-7),(1.7,3),(3.2,-5),(4.6,3),(5.8,0),(7.4,2.2),(9,-2.4),(10.6,2.6),(12,-2.2),(13.6,1.8),(14.6,-1.2),(15.6,0),(17,.4))]
def cam_at(t):
    p=S._cr(PK,t);q=S._cr(QK,t);w=sm(4.5,5.5,t)
    if w>0:x=cxs(t);dx=q.x-p.x;p.x+=(x-p.x)*w;q.x=p.x+dx
    return p,q
UP=[(0,V((-.62,.78,0))),(.5,V((-.75,.66,0))),(1.05,V((-1,.03,0))),(17,V((-1,0,0)))]
d=bpy.data.cameras.new('CAM');cam=bpy.data.objects.new('CAM',d);sc.collection.objects.link(cam);sc.camera=cam;d.clip_end=5000;d.dof.use_dof=True;cam.rotation_mode='QUATERNION'
def frame_at(t):
    p,q=cam_at(t);n=lambda k,s:noise.noise(V((t*s+k*17.3+5,k*3.1,3.5)));dist=(q-p).length;fast=sm(9,13.4,t)*(1-sm(14.2,14.9,t));a=.010+.026*fast;w=.0011 if t>1.2 else .0011
    q=q+V((n(7,.5),n(8,.45),n(9,.6)))*dist*.008+V((n(10,2.4),n(11,2.7),n(12,3.1)))*dist*(.0016+.0030*fast);p=p+V((0,n(2,.6)*.12,n(3,.7)*.06))*sm(3,5,t)+V((0,n(5,5.1),n(6,6.3)))*a*sm(3,5,t)
    f_=(q-p).normalized();u=S._cr(UP,t);g=abs(f_.z);u=(u*sm(.25,.8,g)+V((0,0,1))*(1-sm(.25,.8,g)));z=-f_;x=u.cross(z).normalized();y=z.cross(x);m=Matrix((x,y,z)).transposed()
    r=m.to_quaternion()@Quaternion((0,0,1),math.radians(S._cr(ZK,t).x));return p,r,S._cr(LK,t).x
Rroom=Mroom.to_quaternion();last=None
def focus(t):
    p,_=cam_at(t);a=A(t);w=sm(2.4,4.6,t);L1=V((46,16,0));fp=L1.lerp(a,w) if t<5 else a
    if t>14.2:fp=a.lerp(V((cxs(16)-7.5,LANE,0)),sm(14.2,14.75,t));return max(3,(V((fp.x,0,0))-V((p.x,0,0))).length)
    return (fp-p).length
def bake(fr,room):
    global last
    t=(fr-1)/30;p,r,L=frame_at(max(0,t));fd=focus(max(0,t))
    fs=2.8 if t<1 else 2.8
    ap=[(0,.9),(1.,.9),(2.,.55),(4.5,.055),(9,.05),(14.2,.05),(15,.07),(17,.07)];q=S._cr([(a,V((b,0,0))) for a,b in ap],t).x
    if room:p=Mroom@p;r=Rroom@r;fd*=K;q*=K
    if last and last.dot(r)<0:r=-r
    last=r.copy();cam.location=p if room else p+FAR;cam.rotation_quaternion=r;d.lens=L;d.dof.focus_distance=fd;d.dof.aperture_fstop=max(.01,L*.001/(2*q));d.clip_start=.0015 if room else .12
    for o,pth in((cam,'location'),(cam,'rotation_quaternion'),(d,'lens'),(d,'clip_start'),(d.dof,'focus_distance'),(d.dof,'aperture_fstop')):o.keyframe_insert(pth,frame=fr)
c0=int(FC-.5);
for fr in range(0,c0+1):bake(fr,True)
bake(FC-.01,True);bake(FC,False)
for fr in range(c0+1,N+2):bake(fr,False)
T._interp(cam,'LINEAR');T._interp(d,'LINEAR')
for fc in T._fc(d):
    if fc.data_path=='clip_start':
        for k in fc.keyframe_points:k.interpolation='CONSTANT'
cr=face.constraints.new('COPY_ROTATION');cr.target=cam

keep={'长沙发','地毯','_绒簇','沙发靠枕','羊绒毯','灯_台灯','灯_吊灯','小物_05','小物_常在','房间_外壳','台灯','茶几'}
for c in sc.collection.children:
    if c.name not in keep:c.hide_render=c.hide_viewport=True
for n in keep:
    for o in [x for x in bpy.data.collections[n].all_objects if x]:
        if not o.hide_render:cons(o,'hide_render',[(0,False),(FC,True)])
S.dim('灯_台灯',[(0,1),(.35,.8),(.95,.25)])
bg=next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND').inputs['Strength']
for fr,v_ in((0,bg.default_value),(FC,0)):bg.default_value=v_;bg.keyframe_insert('default_value',frame=fr)
T._interp(sc.world.node_tree,'CONSTANT')

FLAT=(0,0,pi/2);EAST=(pi/2,0,pi/2)
def put(i,txt,loc,size,rot=EAST,g=1.,**k):
    who=k.pop('who',None);w=who or S.CN[S.take['lines'][i]['who']];k.setdefault('light',False);L=S.say(i,txt,who=who,loc=loc,rot=rot,size=size,width=k.pop('width',40),glow=T.CAST[w]['glow']*S.GLOW*g,**k);L.root.parent=root;return L
def ztop(x):return zd(x)

a=put(0,'你在',(50.3,8.6,.75),3.0,FLAT,g=.75,align='CENTER');b=put(0,'史坦顿岛。',(44.6,17.6,.75),5.0,FLAT,g=.75)
for L in(a,b):L.leave(S.f(2.42),'fade',12)

t2=S.at(0,'不对');nb=put(0,'不对，',(43.8,17.4,3.4),7.2,(0,0,pi/2+.13),g=1.25,enter='slam');T.shake_camera(cam,S.f(t2)+1,.55,16);nb.leave(S.f(3.18),'fade',14)

xb=19.5;p1=put(0,'你马上要离开',(xb,-12.4,8.5),2.5,g=1.);p2=put(0,'史坦顿岛了，',(xb,-12.4,5.4),2.5,g=1.)
for L in(p1,p2):L.leave(S.f(5.12),'fade',20)
B=Buf()
for y in(-19.5,-14.8,-10,-5.3):B.tube((xb-.35,y,0),(xb-.35,y,10.9),.10,m=6);B.tube((xb-.35,y,8),(xb-3.2,y,.1),.07,m=5)
for z in(5.1,8.2):B.box((xb-.35,-12.4,z),(.14,16.5,.14))
rise(B.obj('广告牌架',m_steel),2.35,d=.7)
def gantry(x,h,w,t,yo=0,z2=None):
    """render script"""
    B=Buf();z=zd(x);yy=[yo-w/2,yo+w/2]
    for y in yy:B.box((x-.35,y,z-.3),(.26,.26,h+.3+(z2 or 1.9)))
    for dz in((0,(z2 or 1.9)-.15)):B.box((x-.35,yo,z+h+dz),(.20,w,.14))
    n=int(w/1.1)
    for k in range(n):y=yo-w/2+w*(k+.5)/n;q=w/n/2*(1 if k%2 else -1);B.tube((x-.35,y-q,z+h+.07),(x-.35,y+q,z+h+(z2 or 1.9)-.1),.035,m=5)
    o=B.obj('龙门架',m_steel)
    o.location=(0,0,0);return o

x4=cxs(6.7)-8.0;gantry(x4,2.75,11.,5);l4=put(0,'你上了一座桥，',(x4,.4,zd(x4)+3.0),1.45,g=.95);l4.leave(S.f(6.38),'fade',10)

x5=10.7;gantry(x5,2.7,12.4,6,z2=3.0);l5=put(1,'叫戈索尔斯大桥，',(x5,.2,zd(x5)+3.95),1.5,g=1.05)
n5=T.speak('标注','Goethals Bridge',start=S.f(S.at(1,'，过了桥')-.35),dur=14,loc=(x5,.2,zd(x5)+2.98),rot=EAST,size=.98,width=40,glow=1.4*S.GLOW*1.6,light=False,shadow=False);n5.root.parent=root;l5.leave(S.f(8.58),'fade',16);n5.leave(S.f(8.95),'fade',14)

xn=-60.;p6=put(1,'过了桥就是',(xn,23.5,16.2),4.2,g=1.);p7=put(1,'新泽西州。',(xn,24.5,8.6),6.3,g=1.15,enter='flicker');p6.leave(S.f(10.2),'fade',18);p7.leave(S.f(11.2),'fade',20)
B=Buf()
for y in(10,17,24,31,38):B.tube((xn-.8,y,0),(xn-.8,y,15.4),.16,m=6);B.tube((xn-.8,y,11),(xn-5,y,.1),.1,m=5)
for z in(8.1,15.4):B.box((xn-.8,24,z),(.22,31,.22))
B.obj('对岸字架',m_steel)

l7=put(1,'你开得好快，',(0,0,0),1.25,(pi/2,0,pi/2-.20),g=1.)
for c in l7.chars:c['o'].parent.rotation_euler=(0,0,0)
t7=S.at(1,'你开得')
for fr in range(S.f(t7)-3,S.f(13.4)):
    t=(fr-1)/30;x=cxs(t)-(15.5-2.9*max(0,t-t7)-2.6*max(0,t-t7-1.15)**2);l7.root.location=(x,-2.9-.9*max(0,t-t7-1.),zd(x)+2.1+.05*math.sin(t*9));l7.root.keyframe_insert('location',frame=fr)
T._interp(l7.root,'LINEAR');l7.leave(S.f(11.42),'fade',14)

x8=cxs(13.0)-14.5;z8=zd(x8);gantry(x8-.3,2.75,6.4,11,yo=LANE,z2=5.6)
B=Buf();PW,PH=4.1,5.4;zc=z8+2.95
def plate(w,h,x,mat,name,r=.35):
    P=rrect(w/2,h/2,r,6);n=len(P);v=[(x,LANE+a,zc+PH/2+b) for a,b in P]+[(x-.08,LANE+a,zc+PH/2+b) for a,b in P];return mesh(name,v,[tuple(range(n))]+[(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)],mat)
M=Mat('牌底');m_pl=M.surf(M.bsdf((.006,.007,.010),.35,0,Coat_Weight=.6).outputs[0]);plate(PW,PH,x8-.12,emit('牌白边',(.9,.95,1.),.55),'牌边',.42);plate(PW-.26,PH-.26,x8-.08,m_pl,'牌底',.32)
t8=S.at(1,'这座桥')
xa=cxs(t8)-24;gantry(xa,2.05,5.4,8,yo=-LANE);l80=put(1,'这座桥',(xa,-LANE,zd(xa)+2.35),1.55,g=1.);l80.leave(S.f(12.08),'fade',12);l8=put(1,'限速',(x8,LANE,zc+3.72),1.55,g=1.05);put(1,'80',(x8,LANE,zc+1.62),2.6,g=1.15,enter='stamp');put(1,'公里',(x8,LANE,zc+.36),1.22,g=1.)

t9=S.at(1,'你超速了');l9=put(1,'你超速了。',(0,0,0),.66,g=1.35,stay='shake')
for fr in range(S.f(t9)-3,N+2):
    t=(fr-1)/30;u=max(0,t-t9);off=1.25+4.3*math.exp(-u*3.4)*(1-.0*u)-.55*math.exp(-u*2.2)*math.sin(u*9);x=D(t-.07)+off;l9.root.location=(x,yc(x)+LANE+.10*math.sin(t*13),zd(x)+1.62+.04*math.sin(t*21));l9.root.keyframe_insert('location',frame=fr)
T._interp(l9.root,'LINEAR');l9.leave(S.f(14.72),'fade',20)

xe=cxs(16.0)-7.6;he=put(2,'不是我。',(xe,LANE+.15,zd(xe)+2.35),1.12,g=1.35,enter='still')
for c in he.chars:
    o,p,f0=c['o'],c['pos'],c['f'];b0=V(c['base'])
    for df,al in((-9,0),(-2,1)):o.color=(1,1,1,al);o.keyframe_insert('color',frame=f0+df)
    for df,h in((-9,2.6),(-1,.55),(5,.03),(12,0)):p.location=b0+V((0,h,0));p.keyframe_insert('location',frame=f0+df)
ld=bpy.data.lights.new('HELIGHT','AREA');ld.shape='RECTANGLE';ld.size=4.4;ld.size_y=.8;ld.color=(1,.93,.82);hl=add(bpy.data.objects.new('HELIGHT',ld),he.root);hl.location=(0,-.25,-.2);hl.rotation_euler=(-pi/2+.35,0,0);hl.visible_camera=False
S.key(ld,'energy',[(0,0),(14.85,0),(15.6,55)])
sc.frame_set(1)
if os.environ.get('TK_CHECK'):
    from bpy_extras.object_utils import world_to_camera_view as W2
    for q in range(0,17):print('## t',q,'dot',round(D(q),1),'cam',[round(x,1) for x in cam_at(q)[0]])
    print('## 位',dict(x4=x4,x5=x5,x8=x8,xe=xe,Xstop=Xstop),'obj',len(bpy.data.objects),'楼',sum(len(b.f) for b in rings)+len(outer.f))
    LS={'你在':a,'岛':b,'不对':nb,'要':p1,'离开':p2,'上桥':l4,'戈':l5,'Goe':n5,'过桥':p6,'NJ':p7,'快':l7,'超速':l9,'限速':l8,'这座':l80,'不是我':he}
    for i in range(3,68):
        t=i*.25;sc.frame_set(S.f(t));o=[]
        for n,L in LS.items():
            if S.f(t)<L.chars[0]['f']:continue
            cs=[L.chars[0],L.chars[-1]];P=[]
            for c in cs:
                mw=c['o'].matrix_world
                for co in((-.5,0,0),(.5,.9,0)):P.append(W2(sc,cam,mw@V(co)))
            if min(p.z for p in P)<=0:continue
            X=[p.x for p in P];Y=[p.y for p in P]
            if max(X)<0 or min(X)>1 or min(Y)>1:continue
            o.append(f'{n}[{min(X):.2f}-{max(X):.2f},{min(Y):.2f}-{max(Y):.2f} h{abs(P[1].y-P[0].y):.2f}]')
        p=W2(sc,cam,dot.matrix_world.translation);print(f'## {t:.2f} 点({p.x:.2f},{p.y:.2f},{p.z:.1f})',' '.join(o))
    sc.frame_set(31);dg=0
    for u,v_ in((0,0),(1,0),(1,1),(0,1)):
        fr=cam.data.view_frame(scene=sc);k=[fr[2],fr[1],fr[0],fr[3]][(0,1,2,3)[[(0,0),(1,0),(1,1),(0,1)].index((u,v_))]];o=root.matrix_world.inverted()@cam.matrix_world.translation;w=(root.matrix_world.inverted()@(cam.matrix_world@k))-o;h=o+w*(-o.z/w.z);print('## 换世界帧角落落在',round(h.x,1),round(h.y,1),'屏内',inside(h.x,h.y))
