"""render script"""
import bpy,math,os,numpy as np
from mathutils import Vector,Matrix,Euler,noise
D=bpy.data;V=Vector;pi=math.pi;HERE=os.path.dirname(os.path.abspath(__file__))
RX,RY,RZ=-.43,-1.548,1.378;PITCH=math.radians(-14);HX,HY,HZ=-.283,-1.53,1.392
ROOT_M=Matrix.Translation((RX,RY,RZ))@Matrix.Rotation(PITCH,4,'X')

TURN=46;RAD=.0062;WR=.0020;P0=.0043
W1=.0115;TP=.17;CMP=1.15
FLIP=33.
Q=4;PER=26;SIDE=12;NT=TURN+2
CO=ROOT_M@V((.072,.1015,-.008));DA=(ROOT_M.to_3x3()@V((0,1,0))).normalized()
_LW=math.sqrt((2*pi*RAD)**2+P0**2)
_tn=np.arange(NT*Q+1)/Q;_tr=np.arange(NT*PER+1)/PER
def _sm(x,a,b):t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def _wob(amp,seed,step=1.):
    r=np.random.default_rng(seed);k=np.arange(-2,NT/step+3);y=r.normal(size=len(k));return lambda t:amp*np.interp(np.asarray(t)/step,k,y)
_loose=1+.10*np.abs(_wob(1,3,2.)(_tn[:-1]+.5/Q))+.75*np.exp(-((_tn[:-1]-13.5)/2.2)**2)+.30*np.exp(-((_tn[:-1]-39)/1.5)**2)
_rw=1+_wob(.028,5)(_tr);_ox,_oy=_wob(.00035,6)(_tr),_wob(.00035,7)(_tr)
_ph=2*pi*(-.42*np.log(2*np.cosh((_tr-FLIP)/.42)))+.12*np.interp(_tr,np.arange(NT+1),np.random.default_rng(8).normal(size=NT+1))
_amp=_sm(_tr,.45,1.45)*_sm(NT-_tr,.45,1.45)
def _conv(P,sig):
    """render script"""
    n=int(3*sig);k=np.exp(-.5*(np.arange(-n,n+1)/sig)**2);k/=k.sum();A=np.concatenate([2*P[0]-P[n:0:-1],P,2*P[-1]-P[-2:-n-2:-1]]);return np.stack([np.convolve(A[:,i],k,'valid') for i in range(3)],1)
def _chain(d,p,w):
    """render script"""
    n=len(p);W=np.zeros((n,3));W[:,2]=w*(np.arange(n)+.5);L=np.linalg.norm(d);T0=d/max(L,1e-6)*.35-np.array((0,0,w*n/2));I=np.eye(3)
    def ev(T0):
        T=T0+W;t=np.sqrt((T*T).sum(1)+.012**2);x=t-TP;q=np.sqrt(x*x+.03**2);l=p*(1+CMP*.5*(x+q));return T,t,l,(T*(l/t)[:,None]).sum(0)-d,p*CMP*.5*(1+x/q)
    T,t,l,r,dl=ev(T0);e=np.linalg.norm(r)
    for _ in range(40):
        if e<1e-7:break
        f=l/t;g=(dl/t-l/t**2)/t;J=I*f.sum()+(T*g[:,None]).T@T;s=np.linalg.solve(J,-r);a=1.
        while a>1e-4:
            q=ev(T0+s*a);e2=np.linalg.norm(q[3])
            if e2<e*(1-.1*a):break
            a*=.5
        T0=T0+s*a;T,t,l,r,dl=q;e=e2
    return np.concatenate([np.zeros((1,3)),np.cumsum(T*(l/t)[:,None],0)])
def axis(M,sw=(0,0,0),sw2=(0,0,0),al=0.):
    """render script"""
    R3=np.array(M.to_3x3());d0=np.array(M@V((0,0,-.0605)));dn=-R3[:,2];a0=np.array(CO);da=np.array(DA);a1=a0+da*.022+np.array((0,0,-.011));b1=d0+dn*.021
    c=_loose[Q:-Q];p=P0/Q*c
    for _ in range(3):
        X=a1+_chain(b1-a1,p,W1/Q);X+=((b1-X[-1])*np.linspace(0,1,len(X))[:,None])
        t=np.linspace(0,1,Q+1)[:-1,None];A=a0-da*.006+(a1-a0+da*.006)*t+da*.006*np.sin(pi*t);B=b1+(d0-dn*.006-b1)*np.linspace(0,1,Q+1)[1:,None];C=_conv(np.concatenate([A,X,B]),1.5*Q)
        t1=np.gradient(C,axis=0);h=np.linalg.norm(t1,axis=1);u=t1/h[:,None];k=np.linalg.norm(np.gradient(u,axis=0),axis=1)/h;k=.5*(k[1:]+k[:-1])[Q:-Q];p=P0/Q*np.maximum(c,1+.9*(RAD+WR)*np.minimum(k,60))
    s=np.linspace(0,1,len(C))[:,None];S1=np.sin(pi*s);return C+np.clip(S1,0,1)**1.2*np.array(sw)+np.sin(2*pi*s)*np.array(sw2)+u*np.sin(2*pi*s)*al
def _frames(C):
    t=np.gradient(C,axis=0);t/=np.linalg.norm(t,axis=1)[:,None];r=np.array((1.,0,0));r-=t[0]*t[0].dot(r);r/=np.linalg.norm(r);P=C.tolist();T=t.tolist();out=[tuple(r)];r=list(r)
    for i in range(len(P)-1):
        a=[P[i+1][k]-P[i][k] for k in(0,1,2)];c=a[0]*a[0]+a[1]*a[1]+a[2]*a[2] or 1e-12;q=2/c*(a[0]*r[0]+a[1]*r[1]+a[2]*r[2]);rl=[r[k]-q*a[k] for k in(0,1,2)];q=2/c*(a[0]*T[i][0]+a[1]*T[i][1]+a[2]*T[i][2]);tl=[T[i][k]-q*a[k] for k in(0,1,2)]
        b=[T[i+1][k]-tl[k] for k in(0,1,2)];c=b[0]*b[0]+b[1]*b[1]+b[2]*b[2]
        r=rl if c<1e-14 else [rl[k]-2/c*(b[0]*rl[0]+b[1]*rl[1]+b[2]*rl[2])*b[k] for k in(0,1,2)];out.append(tuple(r))
    return t,np.array(out)
def _cr(P,t):
    """render script"""
    n=len(P)-1;x=t*Q;i=np.clip(np.floor(x).astype(int),0,n-1);f=(x-i)[:,None];g=lambda j:P[np.clip(j,0,n)];a,b,c,d=g(i-1),g(i),g(i+1),g(i+2);return .5*(2*b+(c-a)*f+(2*a-5*b+4*c-d)*f*f+(3*b-a-3*c+d)*f**3)
_un=lambda a:a/(np.linalg.norm(a,axis=1)[:,None]+1e-12)
def helix(C):
    """render script"""
    t,r=_frames(C);c=_cr(C,_tr);t=_un(_cr(t,_tr));u=_un(_cr(r,_tr));u=_un(u-t*(u*t).sum(1)[:,None]);w=np.cross(t,u);pt=np.linalg.norm(np.gradient(c,axis=0),axis=1)*PER;k=np.exp(-.5*(np.arange(-PER,PER+1)/(PER*.4))**2);pt=np.convolve(np.pad(pt,PER,'edge'),k/k.sum(),'valid')
    R=np.sqrt(np.maximum(_LW**2-pt**2,(.25*_LW)**2))/(2*pi)*_rw*_amp;co,si=np.cos(_ph)[:,None],np.sin(_ph)[:,None];e=u*co+w*si;H=c+e*R[:,None]+(u*_ox[:,None]+w*_oy[:,None])*_amp[:,None]
    T=_un(np.gradient(H,axis=0));O=_un(e-T*(e*T).sum(1)[:,None]);return H,T,O,np.cross(T,O)
_ang=np.arange(SIDE)*2*pi/SIDE;NR=len(_tr)
def _crumbs(n=300,hair=46):
    """render script"""
    r=np.random.default_rng(21);g=(1+5**.5)/2;ico=_un(np.array([(-1,g,0),(1,g,0),(-1,-g,0),(1,-g,0),(0,-1,g),(0,1,g),(0,-1,-g),(0,1,-g),(g,0,-1),(g,0,1),(-g,0,-1),(-g,0,1)],float))
    fc=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
    ring,an,loc,F=[],[],[],[];b=0
    for i in range(n):
        s=.00010+.00052*r.random()**4;p=ico*r.uniform(.5,1.25,(12,1))*s*np.array([r.uniform(.7,1.8),.55,r.uniform(.6,1.2)]);p[:,1]+=s*.25;a=pi+r.normal()*1.0 if r.random()<.62 else r.uniform(0,2*pi);c=r.choice((9.,14.,22.,30.,41.))+r.normal()*2.6 if r.random()<.6 else r.uniform(1.5,NT-1.5)
        ring+=[min(NR-2,max(1,int(c*PER)))]*12;an+=[a]*12;loc.append(p);F+=[tuple(b+j for j in q) for q in fc];b+=12
    for i in range(hair):
        m=9;L=r.uniform(.002,.0075);x=np.linspace(-.5,.5,m)*L;h=.00008+r.uniform(.0002,.0012)*np.linspace(-1,1,m)**2;y=r.uniform(-.001,.001)*np.sin(np.linspace(0,r.uniform(2,5),m));q=r.uniform(0,pi);c,s_=math.cos(q),math.sin(q)
        for j in range(m):
            for k in range(3):loc.append(np.array([[x[j]*c-y[j]*s_,h[j]+.000013*math.cos(k*2.1),x[j]*s_+y[j]*c+.000013*math.sin(k*2.1)]]))
            if j<m-1:F+=[(b+j*3+k,b+j*3+(k+1)%3,b+j*3+3+(k+1)%3,b+j*3+3+k) for k in range(3)]
        ring+=[int(r.uniform(2,NT-2)*PER)]*(m*3);an+=[r.uniform(0,2*pi)]*(m*3);b+=m*3
    return np.array(ring),np.array(an),np.concatenate(loc),F
_CR=_crumbs()
def cord(M,sw=(0,0,0),sw2=(0,0,0),al=0.):
    """render script"""
    H,T,O,B=helix(axis(M,sw,sw2,al));v=(H[:,None]+(O[:,None]*np.cos(_ang)[None,:,None]+B[:,None]*np.sin(_ang)[None,:,None])*WR).reshape(-1,3)
    i,a,l,_=_CR;c,s=np.cos(a)[:,None],np.sin(a)[:,None];o,b=O[i]*c+B[i]*s,B[i]*c-O[i]*s;return np.concatenate([v,H[i]+T[i]*l[:,:1]+o*(WR+l[:,1:2])+b*l[:,2:]])
def _coil_obj(M,mats,link):
    v=cord(M);n=NR*SIDE;i=np.arange(NR-1)[:,None]*SIDE;k=np.arange(SIDE)[None];k2=(k+1)%SIDE;f=np.stack([i+k,i+k2,i+SIDE+k2,i+SIDE+k],2).reshape(-1,4).tolist();me=D.meshes.new('卷线');me.from_pydata(v.tolist(),[],f+[tuple(n+a for a in q) for q in _CR[3]]);me.update()
    me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool));mi=np.zeros(len(me.polygons),np.int32);mi[len(f):]=1
    for m in mats:me.materials.append(m)
    me.polygons.foreach_set('material_index',mi);uv=me.uv_layers.new(name='UVMap');u=np.zeros((len(me.loops),2),np.float32);r=np.repeat(np.arange(NR-1),SIDE);s=np.tile(np.arange(SIDE),NR-1);U=lambda a,b:np.stack([a/PER*_LW,b/SIDE*2*pi*WR],1);u[:len(f)*4]=np.stack([U(r,s),U(r,s+1),U(r+1,s+1),U(r+1,s)],1).reshape(-1,2)
    li=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',li);e=li[len(f)*4:]-n;u[len(f)*4:]=_CR[2][e][:,[0,2]]+_CR[0][e][:,None]*.0113;uv.data.foreach_set('uv',u.ravel())
    c=np.zeros((len(v),4),np.float32);c[:,3]=1;co=np.tile(np.cos(_ang),NR);c[:n,0]=.22+.40*np.maximum(0,co)**2;c[:n,1]=.10+.42*np.maximum(0,-co);a=me.color_attributes.new('m','BYTE_COLOR','POINT');a.data.foreach_set('color',c.ravel());o=D.objects.new('卷线',me);link(o);return o

def _linear(o):
    for l in o.animation_data.action.layers:
        for st in l.strips:
            for bag in st.channelbags:
                for c in bag.fcurves:
                    for k in c.keyframe_points:k.interpolation='LINEAR'
class Radio:
    def __init__(s,VAN=None,collection=None):
        S=bpy.context.scene;C=collection or D.collections.get('TAKE') or S.collection
        with D.libraries.load(HERE+'/radio.blend') as(a,b):b.collections=['RADIO'];b.materials=['RD_卷线胶','RD_碎屑']
        mats=list(b.materials);col=b.collections[0];s.parts={o.name.split('.')[0]:o for o in col.objects}
        for o in list(col.objects):C.objects.link(o)
        D.collections.remove(col);g=s.parts;s.root=g['电台_根'];s.mic=g['话筒_根'];s.hook=g['挂钩_根']
        for o in(s.root,s.mic,s.hook):o.parent=VAN
        s.root.location=(RX,RY,RZ);s.root.rotation_euler=(PITCH,0,0);s.hook.location=(HX,HY-.0195,1.394)
        s.HANG=Matrix.Translation((HX,HY,1.366));s.HOLD=Matrix.Translation((-.425,-1.43,1.705))@Euler((-.20,-.10,-.42)).to_matrix().to_4x4();s.mic.matrix_basis=s.HANG
        s.ptt=g['讲话键'];s.rxo=g['发射灯'];s.txo=g['发射灯亮'];s.txo.hide_render=True;s.coil=_coil_obj(s.HANG,mats,C.objects.link);s.coil.parent=VAN
        s.q=g['话筒灯罩'].data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'];s.q.default_value=0;s.lcd=g['液晶'].data.materials[0].node_tree.nodes['亮度'].outputs[0]
        def lamp(n,k,loc,par,color,e,size,look=None):
            d=D.lights.new(n,k);d.energy=e;d.color=color;o=D.objects.new(n,d);C.objects.link(o);o.location=loc;o.parent=par;o.visible_camera=False
            if k=='AREA':d.size=size;o.rotation_euler=(V(look)-V(loc)).to_track_quat('-Z','Y').to_euler()
            else:d.shadow_soft_size=size
            return o
        s.glow=lamp('屏光','AREA',(RX+.01,RY+.115,RZ+.01),VAN,(.22,1,.16),.05,.035,(RX+.01,RY+.4,RZ+.06));s.lamp=lamp('话筒灯光','POINT',(-.016,.020,-.031),s.mic,(1,.06,.02),0,.003)
    def held(s,f):
        """render script"""
        n=lambda k,q:noise.noise(V((f/30*q,k*7.3,1.7)));M=s.HOLD
        return Matrix.Translation(M.translation+V((.004*n(1,.5)+.0008*n(4,2.6),.003*n(2,.45),.0045*n(3,.42)+.0008*n(5,2.4))))@Euler((-.20+.035*n(6,.5),-.10+.035*n(7,.45),-.42+.03*n(8,.4))).to_matrix().to_4x4()
    def sway(s,fn,f0,f1,kick=None,quake=None):
        """render script"""
        F=range(f0-1,f1+2);p=np.array([fn(f).translation for f in F]);n=len(p);a=np.zeros((n,3));a[1:-1]=(p[2:]-2*p[1:-1]+p[:-2])*900.;t=np.arange(90)/30.;qk=quake or(lambda f,a,b:0.);out={}
        def resp(hz,z,g):w=2*pi*hz;h=np.exp(-z*w*t)*np.sin(w*t)/w/30;return np.stack([-g*np.convolve(a[:,k],h)[:n] for k in range(3)],1)
        A,B,L=resp(1.75,.10,.62),resp(3.3,.12,.30),resp(2.4,.11,.35);co=np.array(CO)
        for i,f in enumerate(F):
            w=A[i]+np.array((.006*qk(f,2.1,.6)+.0012*math.sin(f*.11),.003*qk(f,1.7,.6)+.001*math.sin(f*.083),0));u=p[i]-co;u/=np.linalg.norm(u)+1e-9;tt=(f-kick)/30 if kick else -1
            if tt>0:w+=np.array((.012*math.exp(-tt/.6)*math.sin(2*pi*1.9*tt),.008*math.exp(-tt/.5)*math.sin(2*pi*2.5*tt),0))
            al=float(L[i]@u);w=w*(.045/max(.045,np.linalg.norm(w)));out[f]=(w-u*(w@u)*.7,B[i],max(-.012,min(.012,al)))
        return out
    def pose(s,fn,f0,f1,kick=None,quake=None):
        cd=s.coil;cd.data.shape_keys or cd.shape_key_add(name='B');last=None;sw=s.sway(fn,f0,f1,kick,quake)
        for f in range(f0-1,f1+2):
            M=fn(f);r=M.to_euler('XYZ',last) if last else M.to_euler();last=r;s.mic.location=M.translation;s.mic.rotation_euler=r;s.mic.keyframe_insert('location',frame=f);s.mic.keyframe_insert('rotation_euler',frame=f)
            k=cd.shape_key_add(name='f%d'%f,from_mix=False);k.data.foreach_set('co',cord(M,*sw[f]).astype(np.float32).ravel())
            for g,x in((f-1,0),(f,1),(f+1,0)):
                if f==f0-1 and g<f:x=1
                if f==f1+1 and g>f:x=1
                k.value=x;k.keyframe_insert('value',frame=g)
        _linear(s.mic);_linear(cd.data.shape_keys)
    def tx(s,f0):
        for f,x in((f0-3,.0325),(f0-1,.0302)):s.ptt.location.x=x;s.ptt.keyframe_insert('location',frame=f)
        for o,a in((s.rxo,False),(s.txo,True)):
            for f,h in((f0-1,a),(f0,not a)):o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
        for f,k in((f0-1,0),(f0,1.3),(f0+4,1)):s.q.default_value=26*k;s.q.keyframe_insert('default_value',frame=f);s.lamp.data.energy=.045*k;s.lamp.data.keyframe_insert('energy',frame=f)
