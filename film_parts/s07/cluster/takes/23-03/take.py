import sys,os
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'));sys.path.insert(0,os.path.join(ROOT,'lib'))
from s23 import *
from s23 import _mat
import numpy as np
from look23 import look as light23,darken
from p23_tub import tub,inner_at
from detail23 import _beads
import look,text3d as T

N=330;BREAK=272;HIT=306;MM=.001
begin(N);light23('day');darken('白大理石_墙',.60,(.95,.98,1.0));finestone('石墙北','浴窗石窗台');S.view_settings.exposure=1.05
H=V((5.822,2.565,.672));FW=V((-.866,.5,0));RT=V((.5,.866,0));UP=V((0,0,1));ROTZ=math.radians(60)
def P(r,u,f,o=H):return o+(RT*r+UP*u+FW*f)*MM
IMP=V((H.x,H.y,WATER_Z))
SLOW=(HIT-BREAK)/30/math.sqrt(2*(H.z-.0098-WATER_Z)/9.81);MS=1000/30/SLOW
hide('水面');tub(level=None)
hide(['沫子','沫子皮','龙头水珠'])
for o in D.objects:
    if o.name.startswith('龙头水珠'):hide(o.name)

def lathe(name,frames,mat,seg=64,sub=0,extra=None):
    """render script"""
    n=len(frames[0][1]);a=np.arange(seg)*2*math.pi/seg;ca,sa=np.cos(a),np.sin(a)
    def co(p,off):
        x=p[:,None,0]*ca+off[:,None,0];y=p[:,None,0]*sa+off[:,None,1];z=np.repeat(p[:,None,1],seg,1);return (np.stack([x,y,z],-1)*MM).reshape(-1,3)
    fs=[(j*seg+i,j*seg+(i+1)%seg,(j+1)*seg+(i+1)%seg,(j+1)*seg+i) for j in range(n-1) for i in range(seg)]+[tuple(range(seg))[::-1],tuple((n-1)*seg+i for i in range(seg))]
    return keyed(name,[(f,co(p,o)) for f,p,o in frames],fs,mat,sub)
def keyed(name,keys,faces,mat,sub=0):
    me=D.meshes.new(name);me.from_pydata(keys[0][1].tolist(),[],faces);me.materials.append(mat);me.polygons.foreach_set('use_smooth',[True]*len(faces));o=link(D.objects.new(name,me));T=[]
    if len(keys)>1:
        for f,c in keys:
            k=o.shape_key_add(name='k%d'%f,from_mix=False);k.interpolation='KEY_LINEAR';k.data.foreach_set('co',c.astype(np.float32).ravel())
        K=me.shape_keys;K.use_relative=False
        for (f,c),k in zip(keys,K.key_blocks):K.eval_time=k.frame;K.keyframe_insert('eval_time',frame=f)
        interp(K)
    if sub:q=o.modifiers.new('s','SUBSURF');q.levels=0;q.render_levels=sub
    return o
def smooth(x):x=np.clip(x,0,1);return x*x*(3-2*x)

SC=1.15;CAP=2.72;R0=1.9
NP=72
def resample(Q,n=NP):
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(Q,axis=0).T))];u=np.linspace(0,1,n)**1.0*d[-1];return np.c_[np.interp(u,d,Q[:,0]),np.interp(u,d,Q[:,1])]
def curve(b,branch):
    r=z=phi=big=0;ds=.01;Q=[(0,0)]
    for _ in range(3000):
        k=2/b-z/CAP**2-(math.sin(phi)/r if r>1e-6 else 1/b);phi+=k*ds;r+=math.cos(phi)*ds;z+=math.sin(phi)*ds;Q.append((r,z))
        if branch==0 and r>=R0 or branch==1 and phi>math.pi/2 and r<=R0:
            Q=np.array(Q);return (np.sum(math.pi*Q[1:,0]**2*np.diff(Q[:,1])),resample(Q)) if Q[:,0].max()>=R0 else None
        big=max(phi,big)
        if phi>math.pi or r<0 or (big>math.pi/2 and phi<math.pi/2):return None
fam=[]
for br,bs in((0,np.linspace(6,1.2,240)),(1,np.linspace(1.2,3,260))):
    for b in bs:
        c=curve(b,br)
        if c and (not fam or c[0]>fam[-1][0]+.02):fam.append(c)
VO=np.array([v for v,_ in fam]);PR=np.array([p for _,p in fam])
def prof(v):
    """render script"""
    x=VO[0]+(VO[-1]-VO[0])*max(0,min(1,v));i=min(len(VO)-2,max(0,int(np.searchsorted(VO,x))-1));u=(x-VO[i])/(VO[i+1]-VO[i]);p=(PR[i]*(1-u)+PR[i+1]*u)*SC;p=p.copy();p[:,1]-=p[-1,1];return p
CAPR=np.array([(1.04,.16),(1.13,.36),(1.28,.62),(1.47,.92),(.4,1.3)])
def withcap(p):
    r=p[-1,0];return np.r_[p,np.c_[CAPR[:,0]*r,CAPR[:,1]]]
def pinch(V_=0):
    """render script"""
    q=prof(.97);k=q[:,1]<q[0,1]*.18;Rs=(3*abs(np.trapezoid(math.pi*q[k,0]**2,q[k,1]))/4/math.pi)**(1/3)*.97;top=-3.0;zc=top-1.35-Rs;a=np.linspace(0,math.pi*.90,60);sp=np.c_[Rs*np.sin(a),zc-Rs*np.cos(a)]
    up=np.array([(.17,zc+Rs+.12),(.09,zc+Rs+.45),(.08,top-.35),(.13,top),(.27,-2.35),(.55,-1.7),(.95,-1.05),(1.5,-.45),(R0*SC,0)]);return resample(np.r_[sp,up])
P1=pinch();E1=int(np.argmax(P1[:40,0]))/(NP-1)
def relax(p,n):
    q=p.copy()
    for _ in range(n):q[1:-1]=(q[:-2]+2*q[1:-1]+q[2:])/4
    return q
def neck(p,e):
    """render script"""
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];d/=d[-1];k=min(.62,d[int(np.argmax(p[:-3,0]))]);u=np.interp(np.linspace(0,1,NP),[0,E1,1],[0,k,1]);q=np.c_[np.interp(u,d,p[:,0]),np.interp(u,d,p[:,1])]
    return relax(resample(q*(1-e)+P1*e),4)
def wob(f,n,amp=1.0,k=1.0):
    """render script"""
    t=f/FPS;ax=.16*math.sin(t*11.3)+.10*math.sin(t*17.9+1);ay=.13*math.sin(t*9.7+2)+.07*math.sin(t*21.1);return np.linspace(1,0,n)**1.5,ax*amp*k,ay*amp*k
glass=mat_water('水滴23',(.985,.997,1.0))
KEY=[]
def vol(f):return .16+.62*float(smooth(np.array(f/95.)))**.85+.20*max(0,(f-80)/(BREAK-80.))
def hold(f):
    """render script"""
    e=0
    for a,b,h in((52,76,.13),(128,150,.20),(206,230,.31)):
        if a<=f<b:e+=h*((f-a)/(b-a))**1.8
        elif f>=b:u=f-b;e+=h*math.exp(-u/6.5)*math.cos(u*.72)
    if f>BREAK-15:e+=max(0,1-e)*((f-BREAK+15)/15)**2.2
    return max(-.22,min(1,e))
KEY=[]
for f in range(1,BREAK+1):
    g_=min(f,BREAK-1);p=prof(vol(g_));e=hold(g_)+(.12*math.exp(-f/9)*math.cos(f*1.0) if f<40 else 0);p=neck(p,min(e,.985)) if e>0 else np.c_[p[:,0]*(1-e*.2),p[:,1]*(1+e*.4)]
    s=1+.012*math.sin(f*.95)+.007*math.sin(f*1.63+1);p[:,1]*=s;p[:,0]/=math.sqrt(s);dn=-p[:,1];p[:,0]*=1+(.0065*np.sin(dn*2.1-f*.62)+.0035*np.sin(dn*4.3-f*1.05+1))*np.clip(dn/1.2,0,1)*np.clip((-p[0,1]-dn)/1.0,0,1);q=withcap(p);w,ax,ay=wob(f,len(q),.45);o_=np.c_[w*ax,w*ay];o_[-6:]=0;KEY.append((f,q,o_))
RES=[]
for f in range(BREAK,N+2):
    u=f-BREAK;v=.17+.05*(1-math.exp(-u/30));p=prof(v);t=-p[:,1]/-p[0,1];e=math.exp(-u/1.6);p[:,1]*=1+e*2.2*t**3+.22*math.exp(-u/14)*math.cos(u*1.3);p[:,0]*=1-e*.86*smooth(t*1.5);RES.append((f,withcap(p),np.zeros((NP+5,2))))
pe=lathe('pend',KEY,glass,64,1);pe.location=H;born(pe,1,BREAK);re_=lathe('stub',RES,glass,64,1);re_.location=H;born(re_,BREAK)

ZB=float(KEY[BREAK-2][1][0,1]);kk=KEY[BREAK-2][1][:40,0];RD=float(kk.max());Z0=H.z+(ZB+RD)*MM
def fallz(f,f0=BREAK):u=max(0,min(1,(f-f0)/(HIT-BREAK)));return Z0+(WATER_Z+.0018-Z0)*u*u
def falling(name,f0,f1):
    K=[];t=np.linspace(0,math.pi,44)
    for f in range(f0,f1+1):
        u=f-f0;st=math.exp(-u/1.5);osc=.12*math.cos(u*2*math.pi*35*MS/1000)*math.exp(-u/45)+.03*math.cos(u*2*math.pi*68*MS/1000+1)*math.exp(-u/20);r=RD*np.sin(t);z=-RD*np.cos(t);up=np.clip(z/RD,0,1);P2=(3*np.cos(t)**2-1)/2;k=1+osc*P2;r=r*k*(1-.5*st*up**2);z=z*k+st*1.0*up**3;K.append((f,np.c_[np.maximum(r,.004),z],np.zeros((44,2))))
    o=lathe(name,K,glass,56,1)
    for f in range(f0,f1+1):o.location=(H.x,H.y,fallz(f,f0));o.keyframe_insert('location',frame=f)
    interp(o);born(o,max(1,f0),f1+1);return o
falling('fall0',12-(HIT-BREAK),12);last=falling('fall1',BREAK,HIT)
ts=np.linspace(0,math.pi,20);sat=lathe('sat',[(BREAK+k_,np.c_[np.sin(ts)*.42*(1-.45*math.exp(-k_/2.2)*math.cos(k_*1.9))+1e-3,-np.cos(ts)*.42*(1+1.6*math.exp(-k_/2.2)*math.cos(k_*1.9))],np.zeros((20,2))) for k_ in range(0,HIT-BREAK+8)],glass,28,1)
for f in range(BREAK,HIT+6):sat.location=(H.x,H.y,max(WATER_Z+.0002,fallz(f-1.2)-0+(RD+1.5)*MM));sat.keyframe_insert('location',frame=f)
interp(sat);born(sat,BREAK,HIT+3)

AX=V((-.156,0,-.988)).normalized();EC=H-V((0,0,-.0002))-(V((1,0,0))-AX*AX.x).normalized()*.0078
def ringpts():
    """render script"""
    L=[(14.0,-19),(14.9,-18.5),(15.2,-17.8),(14.8,-17),(13.9,-16.5),(12.4,-15),(10.6,-11),(9.4,-6),(8.9,-3.6),(9.2,-3.1),(9.4,-2.2),(9.2,-1.2),(8.6,-.45),(7.8,0),(7.0,-.15),(6.4,-.8),(6.1,-1.8),(6.0,-4),(6.0,-12)];Q=np.array(L,float);d=np.r_[0,np.cumsum(np.hypot(*np.diff(Q,axis=0).T))];u=np.linspace(0,d[-1],240);W=np.c_[np.interp(u,d,Q[:,0]),np.interp(u,d,Q[:,1])]
    for _ in range(9):W[1:-1]=(W[:-2]+2*W[1:-1]+W[2:])/4
    return W
def nickel(tip):
    """render script"""
    m,t,N_,L_=_mat('旧镀镍%d'%tip);b=N_('ShaderNodeBsdfPrincipled');b.inputs['Metallic'].default_value=1;d=N_('ShaderNodeBsdfPrincipled');d.inputs['Roughness'].default_value=.82;d.inputs['Subsurface Weight'].default_value=.25;d.inputs['Subsurface Scale'].default_value=.0008;tc=N_('ShaderNodeTexCoord').outputs['Object']
    def no(sc,det=6,ro=.6,di=0,st=None):
        n=N_('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;n.inputs['Roughness'].default_value=ro;n.inputs['Distortion'].default_value=di;v=tc
        if st:q=N_('ShaderNodeMapping');q.inputs['Scale'].default_value=st;L_(tc,q.inputs[0]);v=q.outputs[0]
        L_(v,n.inputs['Vector']);return n.outputs[0]
    def ra(x,a,b_,c=0,e=1):
        q=N_('ShaderNodeMapRange');q.interpolation_type='SMOOTHSTEP';L_(x,q.inputs[0])
        for i,v in enumerate((a,b_,c,e)):q.inputs[i+1].default_value=v
        return q.outputs[0]
    def ma(op,a,b_):
        q=N_('ShaderNodeMath');q.operation=op
        for i,v in enumerate((a,b_)):
            if isinstance(v,(int,float)):q.inputs[i].default_value=v
            else:L_(v,q.inputs[i])
        return q.outputs[0]
    def mix(f,a,b_):
        q=N_('ShaderNodeMix');q.data_type='RGBA';L_(f,q.inputs[0])
        for i,v in((6,a),(7,b_)):
            if isinstance(v,tuple):q.inputs[i].default_value=(*v,1)
            else:L_(v,q.inputs[i])
        return q.outputs[2]
    z=N_('ShaderNodeSeparateXYZ');L_(tc,z.inputs[0]);z=z.outputs[2];cloud=no(120,8,.7,.8);fine=no(900,6,.7);run=no(260,7,.65,.6,(1,1,.12) if tip else (.12,1,.12));pit=no(2600,3,.6)
    worn=ma('MULTIPLY',ra(cloud,.56,.66),ra(fine,.42,.60));L_(mix(worn,mix(ra(cloud,.3,.7),(.50,.46,.38),(.66,.62,.54)),(.50,.30,.12)),b.inputs['Base Color'])
    L_(ma('ADD',ra(cloud,.35,.68,.10,.34),ma('MULTIPLY',ra(run,.45,.65),.22)),b.inputs['Roughness'])
    if tip:e=ma('ADD',ra(z,-.0045,.0003,0,.24),ra(z,-.0145,-.0172,0,.16))
    else:e=.05
    sc=ra(ma('ADD',ma('ADD',ma('MULTIPLY',run,.6),ma('MULTIPLY',fine,.4)),e),.74,.93);L_(mix(ra(cloud,.45,.65),(.50,.48,.43),(.30,.29,.26)) if tip else mix(cloud,(.55,.52,.46),(.38,.36,.31)),d.inputs['Base Color'])
    bu=N_('ShaderNodeBump');bu.inputs['Strength'].default_value=.9;bu.inputs['Distance'].default_value=.00018;L_(ma('ADD',ma('MULTIPLY',sc,fine),ma('MULTIPLY',pit,.05)),bu.inputs['Height']);L_(bu.outputs[0],d.inputs['Normal']);L_(bu.outputs[0],b.inputs['Normal'])
    mx=N_('ShaderNodeMixShader');L_(ma('MULTIPLY',sc,.92),mx.inputs[0]);L_(b.outputs[0],mx.inputs[1]);L_(d.outputs[0],mx.inputs[2]);L_(mx.outputs[0],N_('ShaderNodeOutputMaterial').inputs[0]);return m
NK=nickel(True);NP=nickel(False);ro=AX.to_track_quat('Z','X');rp=ringpts();SG=256;a=np.arange(SG)*2*math.pi/SG;n=len(rp)
for q in('出水嘴','横管','架柱','阀体','阀体.001'):O(q).data.materials[0]=NP
vs=np.stack([rp[:,None,0]*np.cos(a),rp[:,None,0]*np.sin(a),np.repeat(rp[:,None,1],SG,1)],-1).reshape(-1,3)
for i,v in enumerate(vs):
    w=V(v);k=math.hypot(v[0],v[1]);e=sm((v[2]+4.5)/4.5);q=.10*noise.noise(w*.16)+e*(.16*noise.noise(w*.75)+.10*max(0,noise.noise(w*1.9+V((7,3,1)))));vs[i]=(v[0]*(1+q/k*1.3),v[1]*(1+q/k*1.3),v[2]+q*e)
vs*=MM
col=keyed('嘴口',[(1,vs)],[(j*SG+i,(j+1)*SG+i,(j+1)*SG+(i+1)%SG,j*SG+(i+1)%SG) for j in range(n-1) for i in range(SG)]+[tuple((n-1)*SG+i for i in range(SG))],NK);col.location=EC;col.rotation_mode='QUATERNION';col.rotation_quaternion=ro
R=rnd(5);sph=lathe('珠',[(1,np.c_[np.sin(np.linspace(0,math.pi,14))+1e-4,-np.cos(np.linspace(0,math.pi,14))],np.zeros((14,2)))],glass,20);sph.scale=(0,0,0);sph.hide_render=True
bpy.context.view_layer.update();Mc=col.matrix_world;PP=[];NN_=[];RR=[];me=col.data
for i in range(1500):
    j=int(R.random()**.8*150)+12;vi=j*SG+R.randrange(SG);v=me.vertices[vi];p_=Mc@v.co;c_=noise.noise(v.co*260);r_=(.06+.60*R.random()**7)*MM
    if c_<-.12 or (p_-H).length<(3.3*MM+r_) or any((p_-q).length<(r_+k)*.95 for q,k in zip(PP,RR)):continue
    PP.append(p_);NN_.append((Mc.to_3x3()@v.normal).normalized());RR.append(r_)
_beads('冷凝',[tuple(q) for q in PP],[tuple(q) for q in NN_],RR,glass,seed=4,big=.0003)
cv=O('出水嘴').data.splines[0].points;PP=[];NN_=[];RR=[]
for i in range(1100):
    q=R.uniform(4,31);k=int(q);A0=V(cv[k].co[:3]);A1=V(cv[k+1].co[:3]);t_=(A1-A0).normalized();c0=A0.lerp(A1,q-k);x_=t_.cross(V((0,1,0))).normalized();an=R.uniform(0,6.283);nn=x_*math.cos(an)+V((0,1,0))*math.sin(an);p_=c0+nn*.0135
    if noise.noise(p_*120)<-.05:continue
    PP.append(tuple(p_));NN_.append(tuple(nn));RR.append((.10+1.0*R.random()**6)*MM)
_beads('冷凝管',PP,NN_,RR,glass,seed=6,big=.0003)

wt=tub_water(amp=.0007);old=wt.data
SEG=160;IN=np.linspace(.02,2.5,28);BA=np.linspace(2.62,9,46);OU=np.arange(9.25,70,.5);FA=np.geomspace(70.8,1900,40);R0A=np.r_[IN,BA,OU,FA];th=np.arange(SEG)*2*math.pi/SEG;CT,ST=np.cos(th),np.sin(th)
xs=np.linspace(4.235,5.885,90);YF=np.array([inner_at(x,WATER_Z,'front')[0].y for x in xs]);YB=np.array([inner_at(x,WATER_Z,'back')[0].y for x in xs])
def inside(x,y):return (x>xs[0])&(x<xs[-1])&(y>np.interp(x,xs,YF)-.002)&(y<np.interp(x,xs,YB)+.002)
lo=np.zeros(SEG);hi=np.full(SEG,2.0)
for _ in range(24):m_=(lo+hi)/2;ok=inside(IMP.x+CT*m_,IMP.y+ST*m_);lo=np.where(ok,m_,lo);hi=np.where(ok,hi,m_)
EDGE=lo/MM
def J0(x):
    a=np.linspace(0,math.pi,65);w=np.full(65,1/64.);w[[0,-1]]*=.5;near=np.zeros_like(x);k=x<14;near[k]=(np.cos(x[k][:,None]*np.sin(a))*w).sum(1);y=np.maximum(x,14);return np.where(k,near,np.sqrt(2/math.pi/y)*(np.cos(y-math.pi/4)+np.sin(y-math.pi/4)/(8*y)))

KW=np.arange(4.,1700,5.);A0=.0043;AK=-.0052*(A0**4*KW**2/8)*np.exp(-(KW*A0)**2/4)*KW*5.;OM=np.sqrt(9.81*KW+7.28e-5*KW**3);JM=J0(R0A[:,None]*MM*KW[None,:])
def eta(ms):t=ms/1000;return JM@(AK*np.cos(OM*t)*np.exp(-2e-6*KW**2*t))/MM
r3=rnd(9);FG=[(i*2*math.pi/15+r3.uniform(-.19,.19),r3.random()**1.6,r3.uniform(.05,.10)) for i in range(15)];SP=np.zeros(SEG)
for a0,h_,w_ in FG:SP=np.maximum(SP,h_*np.exp(-np.abs(((th-a0+math.pi)%(2*math.pi)-math.pi)/w_)**1.5))
LOW=np.array([noise.noise((math.cos(x)*1.3,math.sin(x)*1.3,4.2)) for x in th])
UNE=np.array([.40+.46*noise.noise((math.cos(x)*1.1+3,math.sin(x)*1.1,7.7))+.30*noise.noise((math.cos(x)*4.3,math.sin(x)*4.3,2.1))+.12*noise.noise((math.cos(x)*11,math.sin(x)*11,5.5)) for x in th]);UNE=np.clip(UNE,.08,.9)
def crown(t):return 4.3*math.sin(math.pi*min(1,t/27)**.60),2.5+.80*math.sqrt(t)
def water(t):
    """render script"""
    r=np.repeat(R0A[:,None],SEG,1);z=np.zeros_like(r)
    if t>0:
        cen=float(smooth(np.array((t-36)/26)));f_=(cen+(1-cen)*smooth((R0A-3)/6))*float(smooth(np.array(t/9)));z=np.repeat((eta(t)*f_)[:,None],SEG,1);h,Rc=crown(t);dep=-2.9*math.sin(math.pi*min(1,t/37)**.8)
        z+=dep*np.exp(-(r/(.72*Rc))**4)
        if t<28:
            w=float(smooth(np.array(t/3.)))*float(1-smooth(np.array((t-19)/8)));s=(R0A-2.6)/6.4;sb=np.clip(s,0,1);pr=(1-np.abs(2*sb-1))**.85
            hh=h*(UNE[None,:]+.95*SP[None,:]*pr[:,None]**3);zz=hh*pr[:,None];thk=(.055+.70*(1-pr)**3)[:,None];sg=np.clip((sb-.5)*6,-1,1)[:,None]
            Rm=Rc+thk*sg+.12*zz+.045*zz**2*(.6+.4*t/27)+.11*sg*np.exp(-((pr-1)/.08)**2)[:,None];b=((s>=0)&(s<=1))[:,None];A=np.where(b,Rm,0);Z=np.where(b,zz+dep*np.clip(1-sb*2.2,0,1)[:,None],0)
            ri=max(.6,Rc-.755);A=np.where((s<0)[:,None],R0A[:,None]/2.6*ri,A);Z=np.where((s<0)[:,None],(dep*(1.12-.12*np.clip(R0A/2.6,0,1)**2))[:,None],Z)
            ro_=Rc+.755;k=smooth((R0A-9)/12.);A=np.where((s>1)[:,None],((ro_+(R0A-9)*(21-ro_)/12.)*(1-k)+R0A*k)[:,None],A);Z=np.where((s>1)[:,None],z,Z);A=np.maximum(A,.01);r=r*(1-w)+A*w;z=z*(1-w)+Z*w
        ta=(t-33)/1000
        if ta>0:
            J=max(1.2,(.55*ta-4.905*ta*ta)/MM);w=float(smooth(np.array(ta/.012)));q=R0A/9.;inn=q<=1;top=min(1.45,.5+J*.12);cp=np.clip(q/.16,0,1);nk=1.02;d_=np.clip((q-.16)/.54,0,1);g=np.clip((q-.70)/.30,0,1);y0=J+top*(math.cos(2.2)-1);b0=.16*J
            rr=np.where(q<.16,top*np.sin(cp*2.2),np.where(q<.70,nk+(top*math.sin(2.2)-nk)*np.exp(-d_*9)+.9*d_**2.5,nk+.9+(9-nk-.9)*g**1.5));zz=np.where(q<.16,J+top*(np.cos(cp*2.2)-1),np.where(q<.70,y0*(1-d_)+b0*d_,b0*(1-smooth(g))**1.6))
            r=np.where(inn[:,None],r*(1-w)+np.maximum(rr,.01)[:,None]*w,r);z=np.where(inn[:,None],z*(1-w)+(zz[:,None]+z*g[:,None])*w,z)
    lim=EDGE[None,:];ov=r>=lim-.4;r=np.minimum(r,lim);z=np.where(ov,z*.3,z);return (np.stack([r*CT,r*ST,z],-1)*MM).reshape(-1,3)
WK=[(f,water((f-12)*MS)) for f in range(1,112) if f in(1,11) or f>=12]+[(150,water(0)),(HIT-1,water(0))]+[(f,water((f-HIT)*MS)) for f in range(HIT,N+2)]
nr=len(R0A);WF=[(j*SEG+i,(j+1)*SEG+i,(j+1)*SEG+(i+1)%SEG,j*SEG+(i+1)%SEG) for j in range(nr-1) for i in range(SEG)]+[tuple(range(SEG))]
WM=D.materials['洗澡水'].copy();WM.name='洗澡水_03'
TW=WM.node_tree;NN=TW.nodes.new;tc=NN('ShaderNodeTexCoord');sp=NN('ShaderNodeSeparateXYZ');mr=NN('ShaderNodeMapRange');mc=NN('ShaderNodeMix');mc.data_type='RGBA';TW.links.new(tc.outputs['Object'],sp.inputs[0]);ab=NN('ShaderNodeMath');ab.operation='ABSOLUTE';TW.links.new(sp.outputs[2],ab.inputs[0]);TW.links.new(ab.outputs[0],mr.inputs[0]);mr.inputs[1].default_value=.0006;mr.inputs[2].default_value=.0018;TW.links.new(mr.outputs[0],mc.inputs[0]);mc.inputs[6].default_value=(.37,.44,.43,1);mc.inputs[7].default_value=(.97,.99,1,1)
for q in list(TW.nodes):
    if q.type=='BUMP':q.inputs['Strength'].default_value*=.10
    if q.type=='BSDF_TRANSPARENT':TW.links.new(mc.outputs[2],q.inputs['Color'])
    if q.type=='BSDF_PRINCIPLED':TW.links.new(mc.outputs[2],q.inputs['Base Color'])
tmp=keyed('water03',WK,WF,WM);tmp.location=IMP
for q in list(wt.modifiers):
    m=tmp.modifiers.new(q.name,'DISPLACE');m.texture=q.texture;m.texture_coords='OBJECT';m.texture_coords_object=q.texture_coords_object;m.strength=q.strength;m.direction='Z'
D.objects.remove(wt)

for i,(a0,h_,w_) in enumerate(FG*2):
    first=i<15;f0=HIT+(r3.randint(2,3) if first else r3.randint(1,2));t0=(f0-HIT)*MS;h,Rc=crown(t0);hh=h*(.42+.95*h_);rs=Rc+.12*hh+.045*hh*hh;a0+=0 if first else r3.uniform(-.2,.2)
    r_=(r3.uniform(.18,.46) if first else r3.uniform(.07,.20));v=r3.uniform(.10,.22) if first else r3.uniform(.25,.55);vz=r3.uniform(.18,.38) if first else r3.uniform(.4,.75);o=link(D.objects.new('溅%d'%i,sph.data));end=None
    for f in range(f0,N+2):
        t=(f-f0)*MS;z=hh+vz*t-.5*.00981*t*t
        if z<0:end=f;break
        k_=.16*math.cos(t*.5+i)*math.exp(-t/40);o.scale=(r_*(1-k_/2)*1,r_*(1-k_/2),r_*(1+k_));o.keyframe_insert('scale',frame=f);o.location=IMP+V((math.cos(a0)*(rs+v*t),math.sin(a0)*(rs+v*t),z))*MM;o.keyframe_insert('location',frame=f)
    interp(o);born(o,f0,end)
o=link(D.objects.new('柱顶滴',sph.data));f0=HIT+math.ceil((33+52)/MS)
for f in range(f0,N+2):t=((f-HIT)*MS-85)/1000;k_=.12*math.cos(t*700);z=.55*.052-4.905*.052**2+.0014+.16*t-4.905*t*t;o.location=IMP+V((.0002,0,z));o.scale=(1.3*(1-k_/2),1.3*(1-k_/2),1.3*(1+k_));o.keyframe_insert('location',frame=f);o.keyframe_insert('scale',frame=f)
interp(o);born(o,f0)

AZ2=math.radians(-3)
def off(L,**k):
    for o in L:
        for a,b in k.items():setattr(o,a,b)
def az(f):return ROTZ+(AZ2-ROTZ)*float(smooth(np.array((f-BREAK)/(HIT-BREAK))))
def Q_(a,r,u,fw,o):return o+(V((math.cos(a),math.sin(a),0))*r+UP*u+V((-math.sin(a),math.cos(a),0))*fw)*MM

from p23_lastnight import corner
NC=corner(at=(40,0,0),lamp=.24,key=.12,screen='BP_idle_156');bk=mat_solid('昨夜暗',(.010,.008,.006),rough=.9);bpy.ops.mesh.primitive_cube_add(size=9,location=(40,0,1.5));bpy.context.object['a']=1.0;bpy.context.object.data.materials.append(bk)
EY=[(1,(-.17,.25,.11),(.06,-.06,.035)),(56,(-.16,.24,.11),(.05,-.05,.03)),(156,(.0225,.056,.117),(-.0075,-.0183,.010)),(214,(.0215,.0535,.113),(-.0076,-.0189,.010)),(HIT,(-.05,.15,.10),(.01,-.02,.015))]
def ey(n,f):
    k=max(0,max((i for i in range(len(EY)-1) if EY[i][0]<=f),default=0));a_,b_=EY[k],EY[k+1];return V(a_[n]).lerp(V(b_[n]),sm((f-a_[0])/(b_[0]-a_[0])))
MQ=[]
pm,t_,N_,L_=_mat('昨夜门');g_=N_('ShaderNodeNewGeometry');neg=N_('ShaderNodeVectorMath');neg.operation='SCALE';neg.inputs['Scale'].default_value=-1;L_(g_.outputs['Incoming'],neg.inputs[0])
def vt(sock,kind):q=N_('ShaderNodeVectorTransform');q.vector_type=kind;q.convert_from='WORLD';q.convert_to='OBJECT';L_(sock,q.inputs[0]);return q.outputs[0]
def mp_(sock,kind,loc=None):
    q=N_('ShaderNodeMapping');q.vector_type=kind;L_(sock,q.inputs[0]);MQ.append((q,loc))
    return q.outputs[0]

zm=N_('ShaderNodeCombineXYZ');zm.inputs[2].default_value=1;zv=N_('ShaderNodeValue');zv.label='ZOOM';ng=N_('ShaderNodeMath');ng.operation='MULTIPLY';ng.inputs[1].default_value=-1;L_(zv.outputs[0],ng.inputs[0]);L_(ng.outputs[0],zm.inputs[0]);L_(ng.outputs[0],zm.inputs[1]);ml=N_('ShaderNodeVectorMath');ml.operation='MULTIPLY';L_(vt(neg.outputs[0],'VECTOR'),ml.inputs[0]);L_(zm.outputs[0],ml.inputs[1]);no=N_('ShaderNodeVectorMath');no.operation='NORMALIZE';L_(mp_(ml.outputs[0],'VECTOR'),no.inputs[0])
rp_=N_('ShaderNodeBsdfRayPortal');gc=N_('ShaderNodeValue');cc=N_('ShaderNodeCombineColor')
for i_ in range(3):L_(gc.outputs[0],cc.inputs[i_])
L_(cc.outputs[0],rp_.inputs['Color']);L_(mp_(vt(g_.outputs['Position'],'POINT'),'POINT',True),rp_.inputs['Position']);L_(no.outputs[0],rp_.inputs['Direction']);L_(rp_.outputs[0],N_('ShaderNodeOutputMaterial').inputs[0])
me=D.meshes.new('昨夜门');me.from_pydata([(4.3*MM*math.cos(a_*math.pi/24),4.3*MM*math.sin(a_*math.pi/24),0) for a_ in range(48)],[],[tuple(range(48))]);me.materials.append(pm);tr=link(D.objects.new('昨夜门',me));off([tr],visible_camera=False,visible_diffuse=False,visible_glossy=False,visible_shadow=False,visible_volume_scatter=False)
prop(NC.phone,'lcd',[(1,.62),(246,.62),(249,.22),(252,.33),(258,0)],'LINEAR')
gl=area(H+FW*.0045+V((0,0,-.0035)),H+V((0,0,.004)),1,.003,(.25,1,.45),'屏绿');gl.visible_transmission=False
key(gl.data,'energy',[(1,0),(110,0),(160,.0004),(214,.0004),(246,.00025),(252,.0001),(258,0)])
PE=None
for f in range(1,HIT+2,3):
    a_=NC.pt(*ey(1,f));b_=NC.pt(*ey(2,f));e_=(b_-a_).to_track_quat('-Z','Y').to_euler('XYZ',PE) if PE else (b_-a_).to_track_quat('-Z','Y').to_euler();PE=e_
    for q,l_ in MQ:
        q.inputs['Rotation'].default_value=e_;q.inputs['Rotation'].keyframe_insert('default_value',frame=f)
        if l_:q.inputs['Location'].default_value=a_;q.inputs['Location'].keyframe_insert('default_value',frame=f)
skey(zv.outputs[0],[(1,.42),(62,.40),(112,.27),(158,.250),(210,.240),(258,.27),(HIT,.34)]);skey(gc.outputs[0],[(1,1.2),(50,1.3),(130,1.6),(BREAK,1.5),(HIT-6,1.3),(HIT,.0)]);born(tr,1,HIT+1)
def look_(f):
    """render script"""
    e=float(smooth(np.array((f-BREAK+3)/9)));l=float(smooth(np.array((f-HIT+17)/22)));z=H.z-.0056;d=fallz(f)-.0004;w=WATER_Z+.0042;z=z*(1-e)+(d+.0012)*e;return z*(1-l)+w*l

k=area(P(-60,70,140),H,.10,.05,(.86,.94,1),'滴里的亮点');k.visible_glossy=True

area(P(-95,30,60),H,.16,.07,(.80,.91,1),'边光左');area(P(90,10,55),H,.05,.04,(1,.62,.32),'边光右')

em,t_,N_,L_=_mat('窗影');e_=N_('ShaderNodeEmission');e_.inputs[0].default_value=(.66,.82,1,1);e_.inputs[1].default_value=3.0;L_(e_.outputs[0],N_('ShaderNodeOutputMaterial').inputs[0])
vs=[];fs=[]
for x0,x1 in((-96,-62),(-56,-22)):
    for z0,z1 in((62,112),(118,176)):
        b=len(vs);vs+=[Q_(AZ2,x,z,300,IMP) for x,z in((x0,z0),(x1,z0),(x1,z1),(x0,z1))];fs.append((b,b+1,b+2,b+3))
me=D.meshes.new('窗影');me.from_pydata(vs,[],fs);me.materials.append(em);w_=link(D.objects.new('窗影',me));w_.visible_camera=w_.visible_diffuse=w_.visible_shadow=False;born(w_,1,44);born(w_,BREAK+4)
hide('浴室_蒸汽');look.haze(.010,box=((3.5,.1,.06),(7.0,2.95,2.8)))

def C(f,at,to,mm,fs,fo=None,roll=0):return dict(f=f,at=at,to=to,mm=mm,fstop=fs,focus=fo or to,roll=roll)
wz=lambda r,u,fw,a=AZ2:Q_(a,r,u,fw,IMP)
FS=24
def fallcam(f):
    u=(f-BREAK)/(HIT-BREAK);a=az(f);l=look_(f);e=float(smooth(np.array(u)));return C(f,Q_(a,-2-3*e,0,-71-33*e,V((H.x,H.y,l-.0110*(1-e)+.0295*e))),Q_(a,-.8+.6*e,0,0,V((H.x,H.y,l))),100-20*e,FS,Q_(a,0,0,.5-2.5*e,V((H.x,H.y,l-.0005))))
r_=math.radians
camera([C(1,Q_(r_(-16),5,54,-190,IMP),Q_(r_(-16),1,13,0,IMP),86,11,IMP),
 C(13,Q_(r_(-9),3,58,-178,IMP),Q_(r_(-9),0,14,0,IMP),82,11,IMP),
 C(26,Q_(r_(24),-3,122,-158,IMP),Q_(r_(24),0,103,0,IMP),64,18,H),
 C(44,P(-4,-20,-104),P(-.8,-6.0,0),84,20,P(0,-2,0)),
 C(62,P(-3,-16.5,-77),P(-.8,-3.9,0),96,24),
 C(112,P(-1,-12.6,-51),P(-.3,-3.5,0),100,34),
 C(160,P(.8,-9.2,-32.5),P(0,-3.35,0),100,56),
 C(205,P(-.6,-8.9,-29.5),P(0,-3.45,0),100,60),
 C(246,P(-2.0,-13.0,-51),P(-.4,-4.1,0),100,34),
 *[fallcam(f) for f in list(range(BREAK,HIT,4))+[HIT]],
 C(HIT+10,wz(-3,30,-100),wz(0,2.6,0),80,40,wz(0,1.5,-2.5)),
 C(N,wz(2,32,-106),wz(0,4.8,0),80,40,wz(0,4,-.6))],hand=.22,fstop=20,seed=3)
cam=S.camera;FC=[next(c for c in fcurves(cam) if c.data_path=='location' and c.array_index==i) for i in range(3)]
for f in range(1,HIT+1):
    q=KEY[min(f,BREAK)-1][1];rb=float(q[:40,0].max())*MM;c=H+V((0,0,float(q[0,1])*MM+rb)) if f<BREAK else V((H.x,H.y,fallz(f)));p=V([k.evaluate(max(1,f)) for k in FC]);d=(c-p).normalized();tr.location=c+d*(rb+.0004);tr.rotation_mode='QUATERNION';tr.rotation_quaternion=d.to_track_quat('-Z','Y');tr.keyframe_insert('location',frame=f);tr.keyframe_insert('rotation_quaternion',frame=f)

    if f>=62 and f<BREAK:u=float(smooth(np.array((f-90)/50.))*(1-smooth(np.array((f-222)/26.))));cam.data.dof.focus_distance=(c-p).length-(.0005+.0030*u);cam.data.dof.keyframe_insert('focus_distance',frame=f)
interp(tr);interp(cam.data)

T.speak('维多利亚','昨夜1点56分，我的手指已经放在按键上了。',start=75,dur=122)
T.finish(cam)
