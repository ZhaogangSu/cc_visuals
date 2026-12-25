"""render script"""
import os,sys,math
import numpy as np
LIB=os.path.dirname(os.path.abspath(__file__));NPZ=os.path.join(LIB,'p23_noodles.npz')
PROF0=[(0,4),(27,4),(28.6,.4),(30,0),(32,0),(33.4,.8),(35,7),(44,10.5),(60,20),(74,36),(83,55),(88,70),(90,78.6),(90.1,79.8),(89.2,80.5),(88.2,80.0),(87.3,77.5),(85,69),(80,54.5),(71,38),(57.5,24),(42,15),(25,11),(0,10)]
def profile(it=3):
    P=np.array(PROF0,float)
    for _ in range(it):Q=np.empty((2*len(P)-2,2));Q[0::2]=.75*P[:-1]+.25*P[1:];Q[1::2]=.25*P[:-1]+.75*P[1:];P=np.vstack([P[:1],Q,P[-1:]])
    return P
NST=8;SOUP=(63.5,41.0)
LIFT=2.3
def level(k):return SOUP[0]+LIFT+(SOUP[1]-SOUP[0]-LIFT)*k/(NST-1)
def bake():
    """render script"""
    import ctypes,subprocess,time
    so='/tmp/p23_nsim_%d.so'%os.getpid();subprocess.check_call(['gcc','-O3','-march=native','-ffast-math','-shared','-fPIC',os.path.join(LIB,'p23_noodles_sim.c'),'-o',so,'-lm']);C=ctypes.CDLL(so);os.remove(so)
    R=np.random.default_rng(int(os.environ.get('SEED','23')));T0=time.time();dbl=np.ctypeslib.ndpointer(np.float64,flags='C');it=np.ctypeslib.ndpointer(np.int32,flags='C')
    P=profile(2);C.set_bowl.argtypes=[dbl,ctypes.c_int];C.set_bowl(np.ascontiguousarray(P),len(P))
    H=2.5;S=[]
    NB=int(os.environ.get('NB','33'))
    for b in range(NB):
        a=R.uniform(0,2*math.pi);q=70*math.sqrt(R.random());p=np.array([q*math.cos(a),q*math.sin(a)]);d=R.uniform(0,2*math.pi);L=R.uniform(170,275);k0=R.uniform(-1,1)*.022;ph=R.uniform(0,6.28,3);path=[]
        for j in range(int(L/H)+1):
            path.append(p.copy());s=j*H;k=k0+.030*math.sin(s*.035+ph[0])+.016*math.sin(s*.09+ph[1]);r=np.hypot(*p)
            if r>52:
                h=np.array([math.cos(d),math.sin(d)]);o=p/r;turn=np.sign(o[0]*h[1]-o[1]*h[0]) or 1;k+=turn*.060*(r-52)/22*(1+max(0,h@o)*2)
            d+=k*H;p=p+H*np.array([math.cos(d),math.sin(d)])
            if np.hypot(*p)>77:p*=77/np.hypot(*p)
        path=np.array(path);t=np.gradient(path,axis=0);t/=np.linalg.norm(t,axis=1)[:,None]+1e-9;nn=np.stack([-t[:,1],t[:,0]],1);m=int(R.integers(3,9))
        for i in range(m):
            off=(i-(m-1)/2)*2.9+R.uniform(-2,2);w=off+R.uniform(2,10)*np.sin(np.arange(len(path))*H*R.uniform(.02,.055)+R.uniform(0,6.28));xy=path+nn*w[:,None];A,B=0,len(path)
            if R.random()<.38:
                n=int(R.uniform(22,120)/H);A=int(R.integers(0,max(1,B-n)));B=A+n
            else:A=int(R.integers(0,8));B-=int(R.integers(0,14))
            xy=xy[A:B];z=62+b*4.4+R.uniform(0,2.5)+1.5*np.sin(np.arange(len(xy))*.21+i);S.append([np.column_stack([xy,z]),0,1.3*R.uniform(.92,1.12),1.75*R.uniform(.90,1.12),R.uniform(0,.35),0.])
    nn_=len(S);long=[i for i in range(nn_*2//5,nn_) if len(S[i][0])>45];R.shuffle(long)

    want=np.radians([-62,-75,-101,-118,-140,-20,-38,5,28,72,110,160,185,215]) ;used=set()
    for w in want:
        best=min((i for i in long if i not in used),key=lambda i:min(abs((math.atan2(S[i][0][e,1],S[i][0][e,0])-w+math.pi)%(2*math.pi)-math.pi)-.006*np.hypot(*S[i][0][e,:2]) for e in(0,-1)));used.add(best);x=S[best][0];e=min((0,-1),key=lambda e:abs((math.atan2(x[e,1],x[e,0])-w+math.pi)%(2*math.pi)-math.pi)-.006*np.hypot(*x[e,:2]))
        if e:S[best][0]=x[::-1].copy()
        S[best][5]=R.uniform(.012,.018)
    zt=62+NB*4.4+15
    for i in range(17):
        n=int(R.integers(9,18));a=R.normal(.6,.8);c=np.array([19,-8.])+R.normal(0,19,2);u=(np.arange(n)-n/2)*H;S.append([np.column_stack([c[0]+u*math.cos(a),c[1]+u*math.sin(a),np.full(n,zt+i*3.5)]),1,R.uniform(1.5,2.5),0,0,0.]);S[-1][3]=S[-1][2]
    for i in range(84):
        a=R.uniform(0,6.28);q=66*R.random()**.6;S.append([np.array([[q*math.cos(a),q*math.sin(a),zt+32+i*.7]]),2,2.6,2.6,0,0.])
    ns=len(S);x=np.ascontiguousarray(np.vstack([s[0] for s in S]));xp=x.copy();ln=np.array([len(s[0]) for s in S],np.int32);fs=np.concatenate([[0],np.cumsum(ln)[:-1]]).astype(np.int32);sid=np.repeat(np.arange(ns,dtype=np.int32),ln)
    arr=lambda k:np.array([s[k] for s in S],np.float64);kind=np.array([s[1] for s in S],np.int32);r0,r1,dl,gd=arr(2),arr(3),arr(4),arr(5);rest=np.array([H]*ns,float)
    c=np.arange(128)*2-128;X,Y=np.meshgrid(c,c,indexing='ij');lump=np.zeros((128,128))
    for k in range(9):f=R.uniform(.03,.085);a=R.uniform(0,6.28);lump+=np.sin((X*math.cos(a)+Y*math.sin(a))*f+R.uniform(0,6.28))*(.05/f)**.8
    lump=np.ascontiguousarray(lump*float(os.environ.get('LUMP','2.6'))-9*np.exp(-((X+24)**2+(Y-21)**2)/26**2));lev=np.array([float(v) for v in os.environ.get('LEV','51.5,72,3,18').split(',')]+list(SOUP))
    ax=(math.radians(-36),math.radians(11));cx,sx,cy,sy=math.cos(ax[0]/2),math.sin(ax[0]/2),math.cos(ax[1]/2),math.sin(ax[1]/2);yaw=math.radians(24);cz,sz=math.cos(yaw/2),math.sin(yaw/2)
    def qm(a,b):return [a[0]*b[0]-a[1]*b[1]-a[2]*b[2]-a[3]*b[3],a[0]*b[1]+a[1]*b[0]+a[2]*b[3]-a[3]*b[2],a[0]*b[2]-a[1]*b[3]+a[2]*b[0]+a[3]*b[1],a[0]*b[3]+a[1]*b[2]-a[2]*b[1]+a[3]*b[0]]
    q=qm([cx,-sx,0,0],qm([cy,0,sy,0],[cz,0,0,sz]));egg=np.array([-24,21,zt-20,*q,27,21,19.5,0,0,0,55.],float)
    mv=ctypes.c_double();F=C.run;F.argtypes=[ctypes.c_int,dbl,dbl,it,it,it,ctypes.c_int,it,dbl,dbl,dbl,dbl,dbl,ctypes.c_int]+[ctypes.c_double]*4+[dbl,dbl,dbl,ctypes.c_int,ctypes.c_int,ctypes.POINTER(ctypes.c_double)]
    def run(n,g0,g1,egon,act,grav=.006,damp=.97):
        np_=F(len(x),x,xp,sid,fs,ln,ns,kind,r0,r1,dl,rest,gd,n,g0,g1,grav,damp,lump,lev,egg,egon,act,ctypes.byref(mv));print('%5.1fs g%.2f 对%d 最快%.3f 顶%.1f 蛋z%.1f 出沿%d'%(time.time()-T0,g1,np_,mv.value,np.percentile(x[:fs[nn_],2],99),egg[2],(np.hypot(x[:,0],x[:,1])>91).sum()),flush=True)
    print(ns,'根',len(x),'点')
    for a in range(1,6):run(500,0,0,0,nn_*a//5)
    run(1200,0,0,0,nn_);zt2=np.percentile(x[:fs[nn_],2],99.5);egg[2]=zt2+24
    m=slice(fs[nn_],None);dz=zt-(zt2+8);x[m,2]-=dz;xp[m,2]-=dz;run(1700,0,0,1,ns);run(600,0,0,1,ns,damp=.9)
    out=[x.copy()];eg=[egg.copy()];K=int(os.environ.get('KS','1500'))
    for k in range(1,NST):run(K,(k-1)/(NST-1),k/(NST-1),1,ns,damp=.95);run(300,k/(NST-1),k/(NST-1),1,ns,damp=.9);out.append(x.copy());eg.append(egg.copy())
    np.savez_compressed(os.environ.get('OUT',NPZ),x=np.round(np.array(out)*100).astype(np.int16),egg=np.array(eg)[:,:10].astype(np.float32),len=ln,kind=kind.astype(np.int8),r0=r0.astype(np.float32),r1=r1.astype(np.float32),dl=dl.astype(np.float32),guide=gd.astype(np.float32));print('存好')
if __name__=='__main__' and sys.argv[-1]=='bake':bake();sys.exit()
import bpy
from mathutils import Vector as V, Matrix, noise as mn
PI=math.pi;MM=.001

class M:
    def __init__(s,name,col=(.5,.5,.5),rough=.5,**k):
        s.m=bpy.data.materials.new('P23N_'+name);s.m.use_nodes=True;s.t=s.m.node_tree;s.N=s.t.nodes;s.b=next(n for n in s.N if n.type=='BSDF_PRINCIPLED');s.nrm=None;s.set('Base Color',(*col,1));s.set('Roughness',rough)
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
    def obj(s):return s.n('TexCoord',out=3)
    def uv(s,sc):return s.n('Mapping',s.n('TexCoord',out=2),(0,0,0),(0,0,0),sc)
    def noise(s,scale,det=4,vec=None,dist=0,rough=.55):
        n=s.N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=det;n.inputs['Distortion'].default_value=dist;n.inputs['Roughness'].default_value=rough;s.t.links.new(vec or s.obj(),n.inputs['Vector']);return n.outputs[0]
    def mix(s,f,a,b):
        n=s.N.new('ShaderNodeMix');n.data_type='RGBA'
        for i,v in((0,f),(6,a),(7,b)):
            if hasattr(v,'links'):s.t.links.new(v,n.inputs[i])
            else:n.inputs[i].default_value=v if i==0 else (*v[:3],1)
        return n.outputs[2]
    def attr(s,name):n=s.N.new('ShaderNodeAttribute');n.attribute_name=name;return n.outputs['Fac']
    def attr3(s,name):n=s.N.new('ShaderNodeAttribute');n.attribute_name=name;return n.outputs['Vector']
    def bump(s,h,dist,strength=1.):
        n=s.N.new('ShaderNodeBump');n.inputs['Strength'].default_value=strength;n.inputs['Distance'].default_value=dist;s.t.links.new(h,n.inputs['Height'])
        if s.nrm:s.t.links.new(s.nrm,n.inputs['Normal'])
        s.nrm=n.outputs[0];s.set('Normal',s.nrm)
    def swell(s,root,expr='s'):
        n=s.N.new('ShaderNodeValue');drive(n.outputs[0],'default_value',root,expr);return n.outputs[0]
def drive(idb,path,root,expr):
    d=idb.driver_add(path).driver;d.type='SCRIPTED';v=d.variables.new();v.name='s';v.type='SINGLE_PROP';v.targets[0].id=root;v.targets[0].data_path='["swell"]';d.expression=expr
def weight(k):
    """render script"""
    q=lambda c:'(0.5*max(0,1.5-abs(s*%d-%d))*max(0,1.5-abs(s*%d-%d))-1.5*max(0,0.5-abs(s*%d-%d))*max(0,0.5-abs(s*%d-%d)))'%((NST-1,c)*4)
    return q(k)+('+'+q(k+1) if k==NST-1 else '')
def shaped(name,X,faces,mat,root,uv=None,attrs=None):
    """render script"""
    X=np.asarray(X,np.float32)*MM;me=bpy.data.meshes.new(name);nv=X.shape[1];lp=np.concatenate([f.ravel() for f in faces]).astype(np.int32);tot=np.concatenate([np.full(len(f),f.shape[1]) for f in faces]).astype(np.int32)
    me.vertices.add(nv);me.vertices.foreach_set('co',X[0].ravel());me.loops.add(len(lp));me.loops.foreach_set('vertex_index',lp);me.polygons.add(len(tot));me.polygons.foreach_set('loop_start',np.concatenate([[0],np.cumsum(tot)[:-1]]).astype(np.int32))
    me.update(calc_edges=True);me.polygons.foreach_set('use_smooth',np.ones(len(tot),bool));me.materials.append(mat)
    if uv is not None:me.uv_layers.new(name='UVMap').data.foreach_set('uv',uv[lp].astype(np.float32).ravel())
    for k,v in (attrs or {}).items():
        v=np.asarray(v,np.float32);me.attributes.new(k,'FLOAT_VECTOR' if v.ndim==2 else 'FLOAT','POINT').data.foreach_set('vector' if v.ndim==2 else 'value',v.ravel())
    o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);o.parent=root
    if len(X)>1:
        o.shape_key_add(name='0')
        for k in range(1,len(X)):b=o.shape_key_add(name=str(k));b.slider_max=1.2;b.data.foreach_set('co',X[k].ravel());drive(b,'value',root,weight(k))
    return o
def grid(nr,n,o=0):i=np.arange(nr-1)[:,None]*n+o;j=np.arange(n);k=(j+1)%n;return np.stack([i+j,i+k,i+n+k,i+n+j],-1).reshape(-1,4)
def vnoise(p,seed):return mn.noise(V((p[0]+seed*7.13,p[1]-seed*3.7,p[2]+seed)))

def load():
    z=np.load(NPZ);d={k:z[k] for k in z.files};d['x']=d['x']/100.;d['fs']=np.concatenate([[0],np.cumsum(d['len'])[:-1]])

    gi=np.where(d['guide']>0)[0];cut=np.zeros(len(d['len']),int);Pf=profile();ot=Pf[:np.argmax(Pf[:,1])+1]
    for c,i in enumerate(gi):
        if c%7 in(1,3,6):
            x=d['x'][-1][d['fs'][i]:d['fs'][i]+d['len'][i]];o=np.where((np.hypot(x[:,0],x[:,1])>87)&(x[:,2]<79-3*(c%4)))[0]
            if len(o) and o.max()<d['len'][i]*.6:cut[i]=o.max()+1
    if cut.any():keep=np.concatenate([np.arange(n)>=c for n,c in zip(d['len'],cut)]);d['x']=d['x'][:,keep];d['len']=d['len']-cut;d['fs']=np.concatenate([[0],np.cumsum(d['len'])[:-1]])

    for i in np.where(d['guide']>0)[0]:
        R=np.random.default_rng(int(i));f,n=d['fs'][i],d['len'][i];A=R.uniform(1.5,4.5);w=R.uniform(.07,.13);ph=R.uniform(-.6,.6);sg=R.choice([-1,1])
        for k in range(NST):
            x=d['x'][k][f:f+n];r=np.hypot(x[:,0],x[:,1]);h=np.where(r>88.5,np.maximum(0,79-x[:,2]),0);u=np.clip(h/14,0,1);u=u*u*(3-2*u);t=np.stack([-x[:,1],x[:,0]],1)/r[:,None];o=x[:,:2]/r[:,None];x[:,:2]+=t*(sg*A*u*np.sin(h*w+ph))[:,None]+o*(.35*A*u*(1-np.cos(h*w)))[:,None]
            if i%3:r=np.hypot(x[:,0],x[:,1]);q=np.interp(x[:,2],ot[2:,1],ot[2:,0])+1.9;x[:,:2]*=(1+(q/r-1)*np.where(r>88,np.clip(h/9,0,1),0)*(.55+.07*(i%7)))[:,None]
    return d
def radii(d,k):
    q=np.clip(k/(NST-1)*1.35-d['dl'],0,1);q=q*q*(3-2*q)*(d['kind']==0);return d['r0']+(d['r1']-d['r0'])*q
def fine(x,m=2):
    """render script"""
    p=np.vstack([2*x[:1]-x[1:2],x,2*x[-1:]-x[-2:-1]]);a,b,c,e=p[:-3],p[1:-2],p[2:-1],p[3:];o=[]
    for i in range(m):t=i/m;o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-e)*t*t+(3*b-a-3*c+e)*t**3))
    return np.vstack([np.stack(o,1).reshape(-1,3),x[-1:]])
def frames(d,ids):
    """render script"""
    Pl=[[fine(d['x'][k][d['fs'][i]:d['fs'][i]+d['len'][i]]) for i in ids] for k in range(NST)];M=[len(p) for p in Pl[0]];mx=max(M);A=np.stack([np.stack([np.pad(p,((0,mx-len(p)),(0,0)),'edge') for p in q]) for q in Pl])
    T=np.empty_like(A);T[:,:,1:-1]=A[:,:,2:]-A[:,:,:-2];T[:,:,0]=A[:,:,1]-A[:,:,0];T[:,:,-1]=T[:,:,-2]
    for j,m in enumerate(M):T[:,j,m-1:]=(A[:,j,m-1]-A[:,j,m-2])[:,None]
    T/=np.linalg.norm(T,axis=-1,keepdims=True)+1e-9;S=np.empty_like(A);nz=lambda s,t:(lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9))(s-t*(s*t).sum(-1,keepdims=True));s=np.tile([.13,.21,.97],(len(ids),1))
    for k in range(NST):s=S[k,:,0]=nz(s,T[k,:,0])
    for u in range(1,mx):S[:,:,u]=nz(S[:,:,u-1],T[:,:,u])
    B=np.cross(T,S);return {(i,k):(A[k,j,:M[j]],T[k,j,:M[j]],S[k,j,:M[j]],B[k,j,:M[j]]) for j,i in enumerate(ids) for k in range(NST)}
def tubes(d,ids,sides,kind):
    """render script"""
    out=[[] for _ in range(NST)];F=[];UV=[];A={'sr':[],'end':[],'fat':[]};base=0;R=np.random.default_rng(5);a=np.arange(sides)*2*PI/sides
    RR=[radii(d,k) for k in range(NST)];FR=frames(d,list(ids))
    for i,sub in ([(i,None) for i in ids] if kind==0 else [(i,j) for i in ids for j in range(6)]):
        f,n=d['fs'][i],d['len'][i];m=(n-1)*2+1;u=np.arange(m);L=u*1.25
        g0=R.uniform(0,99,6);wave=lambda q,fr:sum(np.sin(L*fr*w+g0[c]+q)*h for c,(w,h) in enumerate(((1,.5),(2.3,.3),(4.1,.2))))

        irr=.030*wave(0,.55)[:,None]+.035*np.sin(L[:,None]*.31+a[None]*1+g0[3])+.022*np.sin(L[:,None]*.83+a[None]*2+g0[4]);puff=.075*np.sin(L[:,None]*.47+a[None]+g0[1])*np.sin(L[:,None]*1.1+g0[2])+.045*np.sin(L[:,None]*1.9+a[None]*2+g0[0])
        e=np.minimum(u,m-1-u);cap=np.interp(e,[0,1,2,3],[.52,.88,.98,1.]);skew=np.where(e<2,1,0)[:,None]*np.where(u<m/2,-1,1)[:,None]*(.45*np.sin(a+g0[5])+.30*np.sin(3*a+g0[4]))[None]
        fib=np.zeros(sides);
        if kind==1:fib=.17*np.sin(a*5+g0[0])+.13*np.sin(a*9+g0[1])+.10*np.sin(a*3+g0[2]);cap=np.interp(e,[0,1,2,4,6],[.30,.55,.75,.95,1.]);skew=np.interp(e,[0,1,2,3],[1,.6,.25,0])[:,None]*np.where(u<m/2,-1,1)[:,None]*(1.3*np.sin(3*a+g0[3])+1.0*np.sin(5*a+g0[4]))[None];irr=irr*1.8+.10*np.sin(a[None]*7+L[:,None]*.10+g0[5])
        for k in range(NST):
            P,T,S,B=FR[i,k]
            if kind==1:
                o=sub*PI/3+g0[0]*.02;sp=1+.75*np.exp(-u/3.5)*abs(math.sin(g0[1]))+.75*np.exp(-(m-1-u)/3.5)*abs(math.sin(g0[2]));q=d['r0'][i]*(1.0*math.cos(o)+.28*np.sin(L*.16+g0[3]))*sp;w_=d['r0'][i]*(.50*math.sin(o)+.16*np.sin(L*.21+g0[4]))*sp;P=P+S*q[:,None]+B*w_[:,None]
                lo,hi=int(abs(g0[5])%5),m-1-int(abs(g0[3])%5);P=P[np.clip(u,lo,hi)]+T*((u-np.clip(u,lo,hi))*.02)[:,None]
            g=k/(NST-1);r=RR[k][i]*(.52 if kind==1 else 1.0)
            wx,wy=(1.15,.85) if kind==1 else (1.05,.97);rad=r*cap[:,None]*(1+irr+fib[None]+(puff*g if kind==0 else 0))
            Q=P[:,None]+S[:,None]*(rad*wx*np.cos(a))[:,:,None]+B[:,None]*(rad*wy*np.sin(a))[:,:,None]
            if kind==0:

                fl=(.10+.22*g)*np.clip(np.sin(L*.19+g0[2])+.6*np.sin(L*.43+g0[5])-.1,0,1);Q=P[:,None]+(Q-P[:,None])*(1+.09*np.sin(L*.13+g0[4]))[:,None,None];up=np.array([0,0,1.])-T*T[:,2:];up/=np.linalg.norm(up,axis=1)[:,None]+1e-6;v_=Q-P[:,None];hh=(v_*up[:,None]).sum(2,keepdims=True);Q=P[:,None]+(v_-hh*up[:,None])*(1+fl*.75)[:,None,None]+hh*up[:,None]*(1-fl)[:,None,None];Q[:,:,2]=P[:,None,2]+(Q[:,:,2]-P[:,None,2])*(1-.10*g)
            Q=Q+T[:,None]*(skew*r)[:,:,None];tip=np.stack([P[0]-T[0]*r*.25,P[-1]+T[-1]*r*.25]);out[k].append(np.vstack([Q.reshape(-1,3),tip]))
        N=m*sides;F.append(grid(m,sides,base));j=np.arange(sides);h=(j+1)%sides;F.append(np.stack([base+h,base+j,np.full(sides,base+N)],1));F.append(np.stack([base+N-sides+j,base+N-sides+h,np.full(sides,base+N+1)],1))
        UV.append(np.column_stack([np.repeat(L*MM,sides)+i*.37,np.tile(np.abs(a/PI-1),m)]));UV.append(np.array([[i*.37,.5]]*2));q=R.random();A['sr'].append(np.full(N+2,q));ed=np.interp(e,[0,5],[1,0]);A['end'].append(np.concatenate([np.repeat(ed,sides),[1,1]]));base+=N+2
    quads=np.vstack([f for f in F if f.shape[1]==4]);tris=np.vstack([f for f in F if f.shape[1]==3]);A.pop('fat');return np.stack([np.vstack(o) for o in out]),[quads,tris],np.vstack(UV),{k:np.concatenate(v) for k,v in A.items()}

def heights(d,step=1.0,half=130):
    """render script"""
    n=int(2*half/step);out=[];m=d['kind']!=2;keep=np.repeat(m,d['len'])
    for k in range(NST):
        r=np.repeat(radii(d,k),d['len'])[keep];x=d['x'][k][keep];h=np.full((n,n),-1.);i=((x[:,0]+half)/step).astype(int);j=((x[:,1]+half)/step).astype(int);w=int(3/step)
        for a in range(-w,w+1):
            for b in range(-w,w+1):
                q=(a*a+b*b)*step*step;ok=q<=r*r+.5;np.maximum.at(h,(np.clip(i[ok]+a,0,n-1),np.clip(j[ok]+b,0,n-1)),x[ok,2]+np.sqrt(np.maximum(0,r[ok]**2-q)))
        out.append(h)
    return np.array(out)
_Q=profile();_Q=_Q[np.argmax(_Q[:,1]):][::-1]
def rin(z):
    Q=_Q;return np.interp(z,Q[:,1],Q[:,0])
GS=.5;GN=380
def clearance(d,k,z0):
    """render script"""
    x=np.vstack([d['x'][k],.5*(d['x'][k][1:]+d['x'][k][:-1])]);r=np.repeat(radii(d,k),d['len']);r=np.concatenate([r,r[1:]]);sid=np.repeat(np.arange(len(d['len'])),d['len']);ok=np.concatenate([np.ones(len(sid),bool),sid[1:]==sid[:-1]]);dz=np.abs(x[:,2]-z0);ok&=dz<r+.15;x,r,dz=x[ok],r[ok],dz[ok]
    h=np.full((GN,GN),8.);c=np.sqrt(np.maximum(0,r*r-dz*dz));i=(x[:,0]/GS+GN/2).astype(int);j=(x[:,1]/GS+GN/2).astype(int);w=int(9/GS);good=(i>w)&(j>w)&(i<GN-w-1)&(j<GN-w-1);i,j,c,x=i[good],j[good],c[good],x[good]
    for a in range(-w,w+1):
        for b in range(-w,w+1):
            q=np.hypot((i+a+.5-GN/2)*GS-x[:,0],(j+b+.5-GN/2)*GS-x[:,1])-c;np.minimum.at(h,(i+a,j+b),q)
    e=d['egg'][k];y,xx=np.meshgrid((np.arange(GN)+.5-GN/2)*GS,(np.arange(GN)+.5-GN/2)*GS);u=np.hypot((xx-e[0])/27,(y-e[1])/21)
    if e[2]-19<z0:h=np.minimum(h,(u-math.sqrt(max(0,1-((z0-e[2])/19.5)**2)))*22)
    return h
def bil(h,x,y):
    u=np.clip(x/GS+GN/2-.5,0,GN-1.01);v=np.clip(y/GS+GN/2-.5,0,GN-1.01);i,j=u.astype(int),v.astype(int);a,b=u-i,v-j;return h[i,j]*(1-a)*(1-b)+h[i+1,j]*a*(1-b)+h[i,j+1]*(1-a)*b+h[i+1,j+1]*a*b

def bowl(root):
    P=profile();P=np.vstack([P[:1]*0+[[.01,P[0,1]]],P[1:-1],[[.01,P[-1,1]]]]);n=256;a=np.arange(n)*2*PI/n;R=np.array([[1+.0035*vnoise((math.cos(t)*1.1,math.sin(t)*1.1,z*.012),3) for t in a] for _,z in P]);dz=np.array([.45*vnoise((math.cos(t)*1.3,math.sin(t)*1.3,0),9) for t in a])
    X=np.stack([P[:,:1]*R*np.cos(a),P[:,:1]*R*np.sin(a),P[:,1:]+dz*(P[:,1:]/80)**2],-1).reshape(1,-1,3);top=int(np.argmax(P[:,1]));at=np.repeat((np.arange(len(P))>=top).astype(float),n)
    m=M('porcelain',(.80,.785,.74),.07,Subsurface_Weight=.12,Subsurface_Scale=.004,IOR=1.5);z=m.op('MULTIPLY',m.n('SeparateXYZ',m.obj(),out=2),1000.);ins=m.attr('inside');n1=m.noise(26,5);n2=m.noise(9,3);fine_=m.noise(260,3)
    c=m.mix(m.mr(n2,.3,.7),(.80,.785,.74),(.755,.74,.69))

    v=m.N.new('ShaderNodeTexVoronoi');v.feature='DISTANCE_TO_EDGE';v.inputs['Scale'].default_value=95;m.t.links.new(m.obj(),v.inputs['Vector']);cr=m.op('MULTIPLY',m.mr(v.outputs[0],.028,.004),m.mr(n2,.54,.66,0,.38));c=m.mix(cr,c,(.42,.31,.20))

    lev=m.swell(root,'%.2f-%.2f*s'%(level(0),level(0)-SOUP[1]));wob=m.op('MULTIPLY_ADD',n1,2.2,-1.1);zw=m.op('ADD',z,wob);dtop=m.op('SUBTRACT',zw,level(0)+1.2);ring=m.mr(m.op('ABSOLUTE',dtop),1.25,.15);ring2=m.op('MULTIPLY',m.mr(m.op('ABSOLUTE',m.op('ADD',dtop,5.5)),.7,.1),m.mr(n1,.42,.62,0,.6));film=m.op('MULTIPLY',m.mr(dtop,.6,-.6),m.mr(fine_,.30,.70,.24,.55));res=m.op('MULTIPLY',m.op('MAXIMUM',m.op('MAXIMUM',m.op('MULTIPLY',ring,m.mr(n1,.34,.6,.35,.95)),ring2),film),ins);res=m.op('MULTIPLY',res,m.mr(m.op('SUBTRACT',z,lev),.2,2.5));c=m.mix(res,c,(.60,.36,.09))

    g=m.mr(m.op('ABSOLUTE',m.op('SUBTRACT',z,m.op('MULTIPLY_ADD',n2,.5,77.4))),.62,.50);lip=m.mr(z,79.55,79.9);wear=m.op('ADD',m.op('MULTIPLY',m.noise(17,2),.75),m.op('MULTIPLY',m.noise(420,3,rough=.7),.35));line=m.op('MULTIPLY',m.op('MULTIPLY',g,m.op('SUBTRACT',1.,ins)),m.mr(wear,.60,.54));lp=m.op('MULTIPLY',lip,m.mr(wear,.50,.45));au=m.op('MAXIMUM',line,lp);c=m.mix(au,c,(.78,.50,.17))

    ft=m.mr(z,1.3,.6);c=m.mix(ft,c,(.52,.45,.37));mk=m.N.new('ShaderNodeTexNoise');mk.inputs['Scale'].default_value=16;mk.inputs['Detail'].default_value=2;m.t.links.new(m.n('Mapping',m.obj(),(0,0,0),(.2,.1,.5),(1,16,3)),mk.inputs['Vector']);marks=m.op('MULTIPLY',m.mr(mk.outputs[0],.665,.69),m.mr(n1,.5,.62,0,.38));c=m.mix(marks,c,(.33,.33,.33))
    m.set('Base Color',c);m.set('Metallic',au);ro=m.op('ADD',m.mr(m.noise(40,5),.35,.7,.045,.16),m.op('ADD',m.op('MULTIPLY',ft,.5),m.op('ADD',m.op('MULTIPLY',au,.17),m.op('MULTIPLY',res,.10))));m.set('Roughness',ro);m.bump(m.noise(55,3),.00025,.22);m.bump(res,.00012,.8)
    f=grid(len(P),n);return shaped('P23N_bowl',X,[f],m.m,root,attrs={'inside':at})
def soup(d,root,C):
    n=288;nr=130;a=np.arange(n)*2*PI/n;zs=[level(k) for k in range(NST)];X=[]
    fr=np.concatenate([np.linspace(.004,.90,nr-26),np.linspace(.90,1,27)[1:]])
    for k,z0 in enumerate(zs):
        Rm=float(rin(z0+1.0))+.35;r=fr*Rm;x,y=np.outer(r,np.cos(a)),np.outer(r,np.sin(a));c=np.maximum(0,bil(C[k],x,y));z=z0+.95*np.exp(-c/1.1)+1.1*np.exp(-(Rm-r)/1.2)[:,None]
        rows=[np.stack([x,y,z],-1)]
        for t in(.08,.25,.5,.75,.92,1.):zz=z0*(1-t)+10.2*t;q=max(.02,float(rin(zz))+.35 if t<1 else .02);rows.append(np.stack([q*np.cos(a),q*np.sin(a),np.full(n,zz-.2)],-1)[None])
        X.append(np.vstack(rows).reshape(-1,3))
    m=M('broth',(1,.90,.62),.012,IOR=1.335,Transmission_Weight=1.);out=next(q for q in m.N if q.type=='OUTPUT_MATERIAL')
    m.bump(m.noise(46,2),.0004,.25)
    lp=m.N.new('ShaderNodeLightPath');tr=m.n('BsdfTransparent',(.98,.82,.50,1));mx=m.N.new('ShaderNodeMixShader');m.t.links.new(lp.outputs['Is Shadow Ray'],mx.inputs[0]);cl=m.N.new('ShaderNodeBsdfDiffuse');cl.inputs[0].default_value=(.88,.58,.19,1);mc=m.N.new('ShaderNodeMixShader');m.t.links.new(m.mr(m.noise(24,4,dist=1.2),.35,.75,.03,.13),mc.inputs[0]);m.t.links.new(m.b.outputs[0],mc.inputs[1]);m.t.links.new(cl.outputs[0],mc.inputs[2]);m.t.links.new(mc.outputs[0],mx.inputs[1]);m.t.links.new(tr,mx.inputs[2]);m.t.links.new(mx.outputs[0],out.inputs['Surface'])
    ab=m.N.new('ShaderNodeVolumeAbsorption');ab.inputs['Color'].default_value=(.97,.70,.22,1);ab.inputs['Density'].default_value=24;m.t.links.new(ab.outputs[0],out.inputs['Volume'])
    f=grid(nr+6,n);return shaped('P23N_soup',np.stack(X),[f[:,::-1]],m.m,root)
def oil(d,root,C):
    R=np.random.default_rng(41);n=22;a=np.arange(n)*2*PI/n;zs=[level(k) for k in range(NST)];r0=float(rin(zs[0]));B_=np.zeros((400,3));B=[];X=[[] for _ in zs];F=[];base=0
    for _ in range(9000):
        if len(B)>=330:break
        q=r0*(.975*math.sqrt(R.random()) if R.random()<.45 else 1-.03-.13*R.random()**1.8);t=R.uniform(0,2*PI);r=.35+3.9*R.random()**3.4;x,y=q*math.cos(t),q*math.sin(t);c=float(bil(C[0],np.array(x),np.array(y)))
        if c<r*.6+.2 or q+r>r0-.6 or (len(B) and (np.hypot(B_[:len(B),0]-x,B_[:len(B),1]-y)<r+B_[:len(B),2]+.12).any()):continue
        r=min(r,c-.1);B_[len(B)]=(x,y,r);B.append((x,y,r))
    for i,(x,y,r) in enumerate(B):
        ph=R.uniform(0,6.28,3);sh=1+.05*np.sin(2*a+ph[0])+.035*np.sin(3*a+ph[1]);life=R.uniform(.35,1.15);dr=R.normal(0,2.2,2)
        for k,z0 in enumerate(zs):
            g=k/(NST-1);s=float(rin(z0))/r0;px,py=x*s+dr[0]*g,y*s+dr[1]*g;c=float(bil(C[k],np.array(px),np.array(py)));q=min(r*max(0,1-(g/life)**2),c-.15,float(rin(z0))-math.hypot(px,py)-.5);q=q if q>.18 else .002;h=min(.42,q*.24);b=[]
            for rr,zz in((.02,1),(.45,.86),(.78,.46),(.95,.14),(1,0),(.8,-.8),(.02,-1.1)):b.append(np.column_stack([px+rr*q*sh*np.cos(a),py+rr*q*sh*np.sin(a),np.full(n,z0+.06+h*zz)]))
            X[k].append(np.vstack(b))
        F.append(grid(7,n,base));base+=7*n
    m=M('fat',(1,.70,.22),.02,IOR=1.47,Transmission_Weight=.86);m.set('Base Color',m.mix(m.mr(m.noise(60,2),.3,.7),(1,.76,.28),(1,.58,.13)));return shaped('P23N_oil',np.stack([np.vstack(x) for x in X]),[np.vstack(F)[:,::-1]],m.m,root)
def qmat(q):w,a,b,c=q;return np.array([[1-2*(b*b+c*c),2*(a*b-w*c),2*(a*c+w*b)],[2*(a*b+w*c),1-2*(a*a+c*c),2*(b*c-w*a)],[2*(a*c-w*b),2*(b*c+w*a),1-2*(a*a+b*b)]])
def egg(d,root):
    n=128;t=np.arange(n)*2*PI/n;rows=[];yk=[];ox,oy=2.6,-1.0
    def edge(s):
        cx=np.cos(t);return np.stack([27*cx,20.6*np.sin(t)*(1-.10*cx)],1)*s*(1-.035*np.exp(-((t-5.35)/.07)**2)-.02*np.exp(-((t-3.9)/.05)**2))[:,None]
    E=edge(1.);Y=np.stack([ox+14.2*np.cos(t),oy+13.0*np.sin(t)],1)*1.;Y*=(1+.015*np.sin(3*t+1)+.01*np.sin(5*t))[:,None]
    for s in np.linspace(.01,.97,26):
        p=(Y-[ox,oy])*s+[ox,oy];h=.75-.55*s**4-.5*(s<.55)*(1-(s/.55)**2)**2+np.array([.22*vnoise((x*.35,y*.35,0),4)+.12*vnoise((x*1.1,y*1.1,0),8) for x,y in p])*(1-s**6);rows.append(np.column_stack([p,h]));yk.append(1.)
    for s,h,y in((1.0,-.12,.6),(1.03,-.10,0.)):rows.append(np.column_stack([(Y-[ox,oy])*s+[ox,oy],np.full(n,h)]));yk.append(y)
    Y2=(Y-[ox,oy])*1.03+[ox,oy]
    for s in np.linspace(.12,1,14):
        p=Y2*(1-s)+E*.965*s;h=.10*np.sin(p[:,0]*.21+1)+.12*np.sin(s*PI)-.05;rows.append(np.column_stack([p,h]));yk.append(0.)
    for s,z in((.985,-.12),(.996,-.42),(1,-.9)):rows.append(np.column_stack([E*s,np.full(n,z)]));yk.append(0.)
    for u in np.linspace(.06,.995,26):q=math.cos(u*PI/2);rows.append(np.column_stack([E*q,np.full(n,-19.3*math.sin(u*PI/2)-.4)]));yk.append(0.)
    G=np.vstack(rows);X=[]
    for k in range(NST):e=d['egg'][k];X.append(G@qmat(e[3:7]).T+e[:3]+[0,0,0])
    m=M('egg',(.90,.88,.82),.22,Subsurface_Weight=.85,Subsurface_Scale=.0035);m.set('Subsurface Radius',(1,.75,.5));y=m.attr('yolk');rad=m.attr('rad');n1=m.noise(330,4);n2=m.noise(70,4);yc=m.mix(m.op('ADD',rad,m.op('MULTIPLY_ADD',n2,.5,-.25)),(.90,.25,.012),(.96,.47,.05));yc=m.mix(m.op('MULTIPLY',m.mr(n1,.45,.72,0,.55),rad),yc,(.98,.62,.14));n6=m.noise(115,5,dist=1.4);yc=m.mix(m.op('MULTIPLY',m.mr(n6,.50,.64),m.mr(rad,.25,.7)),yc,(.99,.70,.24));yc=m.mix(m.op('MULTIPLY',m.mr(m.op('ADD',rad,m.op('MULTIPLY_ADD',n6,.9,-.45)),.55,.25),.75),yc,(.80,.17,.006));yc=m.mix(m.op('MULTIPLY',m.mr(m.op('ADD',rad,m.op('MULTIPLY_ADD',n2,.3,-.15)),.80,.90),.80),yc,(.97,.74,.36));wh=m.mix(m.mr(n2,.35,.7),(.91,.89,.83),(.86,.835,.76));n4=m.noise(62,3,vec=m.n('Mapping',m.attr3('rest'),(0,0,0),(0,0,.5),(1.,.45,1)));smear=m.op('MULTIPLY',m.mr(m.op('ADD',m.attr('near'),m.op('MULTIPLY_ADD',n4,1.5,-.80)),.60,.74),.70);ys=m.op('MAXIMUM',m.mr(m.op('ADD',y,m.op('MULTIPLY_ADD',n1,.3,-.15)),.46,.54),smear);m.set('Base Color',m.mix(ys,wh,yc));m.set('Roughness',m.op('ADD',m.op('MULTIPLY',ys,m.mr(rad,.45,.95,-.13,.20)),m.mr(n2,.3,.7,.13,.27)));m.bump(m.op('MULTIPLY',n1,ys),.0006,.55);cut=m.noise(210,3,vec=m.n('Mapping',m.attr3('rest'),(0,0,0),(0,0,.35),(.035,1.,1)));m.bump(m.op('MULTIPLY',cut,m.attr('face')),.0007,.75);m.bump(n2,.0003,.18)
    nr_=np.array([1. if i<28 else max(0,1-(i-28)/9.) if i<43 else 0 for i in range(len(rows))]);fc=np.array([1. if i<43 else 0. for i in range(len(rows))])
    return shaped('P23N_egg',np.stack(X),[grid(len(rows),n)[:,::-1]],m.m,root,attrs={'yolk':np.repeat(yk,n),'near':np.repeat(nr_,n),'face':np.repeat(fc,n),'rest':G*MM,'rad':np.repeat([min(1,i/25) for i in range(len(rows))],n)})
def scallion(d,root):
    R=np.random.default_rng(12);ids=list(np.where(d['kind']==2)[0])+[('wall',a,z) for a,z in((-1.9,75.5),(-1.1,71.5),(.5,76.),(1.35,70.),(1.9,74.5),(2.7,76.5),(-2.6,70.5),(.95,78.),(3.3,72.))];X=[[] for _ in range(NST)];F=[];A=[];base=0;n=30;t=np.arange(n)*2*PI/n;soft=np.repeat(d['kind'],d['len'])==0
    for i in ids:
        big=R.random();r=1.2+3.1*big**1.4;w=.42+.12*R.random();h=R.uniform(.9,2.4) if R.random()<.8 else R.uniform(3,4.5);sl=R.uniform(-.7,.7);sq=R.uniform(.6,.98);ph=R.uniform(0,6.28,3);green=R.random()**.7;loc=[];pale=[];rings=[(r,w)]+([(r*.60,w*.9)] if R.random()<.45 else []);b0=base;fs=[]
        for rr,ww in rings:
            e=(1+.07*np.sin(2*t+ph[0])+.05*np.sin(3*t+ph[1]))
            for q,z,p in((rr,-.5,0),(rr*1.02,0,0),(rr,.42,0),(rr-.12*ww,.5,.35),(rr-.88*ww,.5,.9),(rr-ww,.42,1),(rr-ww,-.42,1),(rr-.5*ww,-.5,.6),(rr,-.5,0)):x=q*e*np.cos(t);loc.append(np.column_stack([x,q*e*sq*np.sin(t),z*h+sl*x]));pale.append(np.full(n,p*.6+(1-green)*.55))
            fs.append(grid(9,n,base));base+=9*n
        loc=np.vstack(loc);F+=fs;A.append(np.concatenate(pale));tw=R.uniform(0,6.28);til=R.normal(0,.28,2);prev=None
        if isinstance(i,tuple):
            _,an,z=i;q=float(rin(z));sl_=(float(rin(z+1))-float(rin(z-1)))/2;nz=np.array([-math.cos(an),-math.sin(an),sl_]);nz/=np.linalg.norm(nz);u=np.array([-math.sin(an),math.cos(an),0]);tw=R.uniform(0,6.28);v_=np.cross(nz,u);u,v_=u*math.cos(tw)+v_*math.sin(tw),v_*math.cos(tw)-u*math.sin(tw);W=loc*[1,1,min(1,1.6/h)]@np.stack([u,v_,nz])+[q*math.cos(an),q*math.sin(an),z]+nz*.75
            for k in range(NST):X[k].append(W)
            continue
        for k in range(NST):
            c=d['x'][k][d['fs'][i]];o=d['x'][k][soft];q=o[(np.hypot(o[:,0]-c[0],o[:,1]-c[1])<6)&(o[:,2]<c[2]+1.5)&(o[:,2]>c[2]-7)];nz=np.array([0,0,1.])
            tp=o[np.hypot(o[:,0]-c[0],o[:,1]-c[1])<2.6];hz=tp[:,2].max()+3.3 if len(tp) and math.hypot(c[0],c[1])<84 and i%5 else -9;c=np.array([c[0],c[1],max(c[2],hz,level(k)+.6)])
            if len(q)>5:q0=q-q.mean(0);co=np.linalg.lstsq(np.column_stack([q0[:,:2],np.ones(len(q0))]),q0[:,2],rcond=None)[0];nz=np.array([-co[0]*.8,-co[1]*.8,1])
            nz[:2]+=til;nz/=np.linalg.norm(nz)
            if prev is not None:nz=nz+prev;nz/=np.linalg.norm(nz)
            prev=nz;u=np.array([math.cos(tw),math.sin(tw),0]);u-=nz*(u@nz);u/=np.linalg.norm(u);X[k].append(loc@np.stack([u,np.cross(nz,u),nz])+c-nz*(1.75 if h<2.5 else .9))
    m=M('scallion',(.1,.3,.04),.20,Subsurface_Weight=.55,Subsurface_Scale=.0011,Coat_Weight=.3);m.set('Subsurface Radius',(.6,1,.25));p=m.op('ADD',m.attr('pale'),m.op('MULTIPLY_ADD',m.noise(300,3),.4,-.2));m.set('Base Color',m.mix(p,(.050,.22,.014),(.52,.68,.24)));m.bump(m.noise(900,2),.0001,.3)
    return shaped('P23N_scallion',np.stack([np.vstack(x) for x in X]),[np.vstack(F)],m.m,root,attrs={'pale':np.concatenate(A)})
def noodle_mat(root):
    m=M('noodle',(.88,.70,.40),.2,Subsurface_Weight=.95,Subsurface_Scale=.0007,Coat_Weight=.8,Coat_Roughness=.05,Coat_IOR=1.42,IOR=1.36);m.set('Subsurface Radius',(1,.88,.74));s=m.swell(root);sr=m.attr('sr');n1=m.noise(5,4,vec=m.uv((60,3,1)));n2=m.noise(420,4);n3=m.noise(1500,2)
    a=m.mix(sr,(.82,.60,.32),(.88,.69,.42));b=m.mix(sr,(.86,.66,.38),(.91,.76,.51));c=m.mix(s,a,b);c=m.mix(m.mr(n1,.42,.75,0,.45),c,(.80,.50,.19));c=m.mix(m.op('MULTIPLY',m.mr(n2,.42,.70),m.op('MULTIPLY_ADD',s,.45,.08)),c,(.95,.87,.70));c=m.mix(m.op('MULTIPLY',m.attr('end'),.35),c,(.95,.86,.66));m.set('Base Color',c)
    m.set('Roughness',m.op('ADD',m.mr(n2,.35,.68,.10,.30),m.op('MULTIPLY',s,.13)));n5=m.noise(230,3,dist=1.);m.set('Coat Weight',m.op('MULTIPLY',m.op('MULTIPLY_ADD',s,-.15,1.),m.mr(n5,.38,.56,.15,1.)));m.set('Coat Roughness',m.mr(m.noise(610,3),.35,.65,.025,.17));m.bump(m.op('ADD',m.op('MULTIPLY',n2,m.op('MULTIPLY_ADD',s,.8,.25)),m.op('MULTIPLY',n3,.2)),.00030,.30);return m.m
def chicken_mat():
    m=M('chicken',(.78,.60,.42),.34,Subsurface_Weight=.30,Subsurface_Scale=.0004,Coat_Weight=.15);m.set('Subsurface Radius',(1,.88,.78));f=m.noise(9,4,vec=m.uv((9,1.6*9/2,1)),dist=.3);n=m.noise(160,4);c=m.mix(m.mr(f,.35,.68),(.88,.72,.51),(.70,.47,.27));c=m.mix(m.mr(n,.55,.75,0,.4),c,(.93,.83,.68));m.set('Base Color',c);m.set('Roughness',m.mr(n,.35,.68,.18,.48));m.bump(f,.0009,.6);m.bump(n,.0004,.25);return m.m
def steam_box(root,dens=9.):
    """render script"""
    a,b=V((-.105,-.105,.070)),V((.105,.105,.40));m=bpy.data.materials.new('P23N_steam_LOOK');m.use_nodes=True;t=m.node_tree;t.nodes.clear();N=lambda ty,**k:[n:=t.nodes.new('ShaderNode'+ty)]+[setattr(n,q,v) for q,v in k.items()] and n
    L=t.links.new;out=N('OutputMaterial');v=N('VolumeScatter');v.inputs['Color'].default_value=(1,.99,.97,1);v.inputs['Anisotropy'].default_value=.6;tc=N('TexCoord');mp=N('Mapping');mp.inputs['Scale'].default_value=(1,1,.40);L(tc.outputs['Object'],mp.inputs[0]);fps=bpy.context.scene.render.fps
    fc=mp.inputs['Location'].driver_add('default_value',2);fc.driver.type='SCRIPTED';fc.driver.expression='-frame*%.6f'%(.105*.40/fps)
    w=N('TexNoise',noise_dimensions='4D');fc=w.inputs['W'].driver_add('default_value');fc.driver.type='SCRIPTED';fc.driver.expression='frame*%.6f'%(.16/fps)
    for k,q in(('Scale',17),('Detail',3),('Distortion',1.6)):w.inputs[k].default_value=q
    L(mp.outputs[0],w.inputs['Vector']);r=N('MapRange');r.interpolation_type='SMOOTHSTEP'
    for i,q in enumerate((.50,.72,0,dens)):r.inputs[i+1].default_value=q
    L(w.outputs[0],r.inputs[0]);se=N('SeparateXYZ');L(tc.outputs['Object'],se.inputs[0]);g=N('TexCoord')
    def op(o,x,y=None,z=None):
        n=N('Math',operation=o)
        for i,q in enumerate((x,y,z)):
            if q is None:continue
            if hasattr(q,'links'):L(q,n.inputs[i])
            else:n.inputs[i].default_value=q
        return n.outputs[0]
    rr=op('SQRT',op('ADD',op('MULTIPLY',se.outputs[0],se.outputs[0]),op('MULTIPLY',se.outputs[1],se.outputs[1])))
    def mr(x,a_,b_):
        n=N('MapRange');n.interpolation_type='SMOOTHSTEP';L(x,n.inputs[0]);n.inputs[1].default_value=a_;n.inputs[2].default_value=b_;return n.outputs[0]
    k=op('MULTIPLY',mr(rr,.100,.035),op('MULTIPLY',mr(se.outputs[2],.078,.115),mr(se.outputs[2],.385,.16)));L(op('MULTIPLY',k,r.outputs[0]),v.inputs['Density']);L(v.outputs[0],out.inputs['Volume'])
    P=[(x,y,z) for x in(a.x,b.x) for y in(a.y,b.y) for z in(a.z,b.z)];me=bpy.data.meshes.new('P23N_steam');me.from_pydata(P,[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]);me.materials.append(m);o=bpy.data.objects.new('P23N_steam',me);bpy.context.scene.collection.objects.link(o);o.parent=root;return o
class Noodles:
    def pt(s,x,y,z=0):bpy.context.view_layer.update();return s.root.matrix_world@V((x,y,z))
    def swell(s,keys):
        for f,v in keys:s.root['swell']=float(v);s.root.keyframe_insert('["swell"]',frame=f)
    def top(s,x,y,g):
        u=max(0,min(NST-1.001,g*(NST-1)));k=int(u);i,j=int(x*1000+130),int(y*1000+130);h=s.H[:,max(0,i-1):i+2,max(0,j-1):j+2].max((1,2));return float(h[k]*(1-(u-k))+h[k+1]*(u-k))*MM
    def serve(s,tray,fall=247,start=193,end=270,first=.10,last=.68):
        """render script"""
        s.swell([(1,first),(start,.50),(fall-3,.555),(end,last)]);A=[fc for ly in s.root.animation_data.action.layers for st in ly.strips for bg in st.channelbags for fc in bg.fcurves][0]
        for q,i in zip(A.keyframe_points,range(4)):q.interpolation='BEZIER';q.handle_left_type=q.handle_right_type='AUTO_CLAMPED'
        taps=tray.drop(frame=fall);s.ride(tray.sticks[1],[A.evaluate(f) for f in range(1,end+2)],.0045,tray.bc);return taps
    def ride(s,o,G,base=.0045,bc=(0,0,0)):
        """render script"""
        sc=bpy.context.scene;now=sc.frame_current;P=[]
        for f in range(1,len(G)+1):sc.frame_set(f);P.append((o.location.copy(),o.rotation_euler.z))
        x0,y0,yaw=P[0][0].x-bc[0],P[0][0].y-bc[1],P[0][1];t=contact(s.H,y0,yaw,x0,P[0][0].z-base-bc[2]-.0805)['table'];g=[q['swell'] for q in t];sm_=lambda k:np.convolve(np.pad([q[k] for q in t],2,'edge'),[.1,.2,.4,.2,.1],'valid');z,sl=sm_('z'),sm_('slope');o.animation_data_clear();o.rotation_mode='XYZ'
        for f,(l,a) in enumerate(P,1):o.location=(l.x,l.y,bc[2]+base+float(np.interp(G[f-1],g,z)));o.rotation_euler=(0,-math.atan(float(np.interp(G[f-1],g,sl))),a);o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
        sc.frame_set(now)
    def chopstick_contact(s,y0=-.052,yaw=.10,x0=.030,half=.0031):return contact(s.H,y0,yaw,x0,half)
def contact(H,y0=-.052,yaw=.10,x0=.030,half=.0031):
    """render script"""
    c,q=math.cos(yaw),math.sin(yaw);T=np.arange(-118,119)*.001;tab=[];lift=drop=None
    for m in range(0,41):
        g=m/40;u=min(NST-1.001,g*(NST-1));k=int(u);h=(H[k]*(1-(u-k))+H[k+1]*(u-k));pts=[]
        for t in T:
            x,y=x0+c*t,y0+q*t;r=math.hypot(x,y);i,j=int(x*1000+130),int(y*1000+130);f=h[i-1:i+2,j-1:j+2].max()*MM if r<.12 else -1;rim=.0805 if .0868<r<.0908 else -1;pts.append((t,max(f,rim),'food' if f>rim+.0004 else 'rim',x,y))
        P=[p for p in pts if p[1]>.03];best=None;L=[p for p in P if p[0]<=-.004];Rr=[p for p in P if p[0]>=.004]
        A=np.array([(p[0],p[1]) for p in P])
        for a in L[::2]:
            for b in Rr[::2]:
                sl=(b[1]-a[1])/(b[0]-a[0]);z=a[1]-sl*a[0]
                if best is not None and z>=best[0]:continue
                if (A[:,1]<=z+sl*A[:,0]+.0006).all():best=(z,sl,a,b)
        if best is None:continue
        z,sl,a,b=best;side=0
        for p in(a,b):
            if p[2]=='food':n=h[int((p[3]+q*.006)*1000+130),int((p[4]-c*.006)*1000+130)];side=max(side,(p[1]*1000-max(n,40))/6)
        tab.append(dict(swell=g,z=z+half,slope=sl,a=(a[3],a[4],a[1]),b=(b[3],b[4],b[1]),on=(a[2],b[2]),side=float(side)))
        if lift is None and 'food' in(a[2],b[2]):lift=g
        if drop is None and (z>.0805+.007 or (a[2]=='food' and b[2]=='food' and side>.45)):drop=g
    return dict(table=tab,lift=lift,drop=drop)
def noodles(at=(0,0,0),rz=0.,steam=1.,swell=0.):
    d=load();n=Noodles();n.d=d;r=n.root=bpy.data.objects.new('P23_NOODLES',None);bpy.context.scene.collection.objects.link(r);r.empty_display_size=.05;r.location=at;r.rotation_euler=(0,0,rz);r['swell']=float(swell);r.id_properties_ui('swell').update(min=0.,max=1.,description='0 刚端来 1 坨成小丘');n.H=heights(d);C=[clearance(d,k,level(k)) for k in range(NST)]
    n.bowl=bowl(r);n.soup=soup(d,r,C);n.oil=oil(d,r,C);ids=np.where(d['kind']==0)[0];X,F,uv,A=tubes(d,ids,12,0);nm=noodle_mat(r);n.noodle=shaped('P23N_noodle',X,F,nm,r,uv,A)

    q=np.repeat(np.arange(len(d['len'])),d['len']);far=np.array([np.hypot(*d['x'][:,q==i,:2].transpose(2,0,1)).max() for i in ids]);X,F,uv,A=tubes(d,ids[far<80],8,0);b=np.array([.94,.94,1]);X=X*b;sink=np.linspace(4.5,8.5,NST);X[:,:,2]-=sink[:,None];n.under=shaped('P23N_under',X,F,nm,r,uv,A);n.under.rotation_euler.z=2.3
    X,F,uv,A=tubes(d,np.where(d['kind']==1)[0],12,1);n.chicken=shaped('P23N_chicken',X,F,chicken_mat(),r,uv,A);n.egg=egg(d,r);n.scallion=scallion(d,r);n.steam=steam_box(r,9.*steam) if steam else None;n.parts=[o for o in r.children];bpy.context.view_layer.update();return n
