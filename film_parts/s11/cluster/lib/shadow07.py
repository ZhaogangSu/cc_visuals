"""render script"""
import os, math
import numpy as np
L0=np.array([2.70,2.10,1.63]); PIV=np.array([2.70,2.10,2.15]); LEN=.52; PERIOD=1.353
CX,CZ,SZ=1.35,1.49,.72
BEAM=2.02; SUB=2.148; RAD=.013; FPS=30; DT=1/240; TEND=30.
KNOCK=[(0,2.05),(6.2,1.95),(11.15,1.45),(14.35,.90)]; SLIP=14.35
NAIL=np.array([3.27,1.80,2.01])

ITEMS=[
 ('短水管',0,[(-.25,.485),(-.25,.075)],[.034,.034],(0.47,0.45),0,8,0,12,'pipe'),
 ('旧板条',0,[(.25,.485),(.25,.075)],[.031,.031],(.51,.49),0,9,95,14,'slat'),
 ('扳手',0,[(-.27,.455),(.27,.455)],[.031,.031],(.40,.46),0.6,8,95,34,'P_combination_wrench'),
 ('卷起的抹布',0,[(-.25,.285),(.25,.278)],[.026,.028],(.29,.26),0.42,9,100,34,'rag'),
 ('短木条',0,[(-.27,.10),(.27,.10)],[.031,.031],(0.6,0.64),0.36,8,100,36,'slat'),
 ('梯子横档',0,[(-.47,-.035),(.47,-.035)],[.034,.034],(0.409,0.449),0.64,9,85,26,'rung'),
 ('改锥',0,[(.02,-.03),(.02,-.455)],[.034,.034],(0.569,0.549),0,9,0,14,'P_flathead_screwdriver'),
 ('铜管头',0,[(.02,-.215),(.32,-.215)],[.031,.031],(0.4,0.43),0.6,9,100,36,'copper'),
 ('鱼刀',0,[(-.225,-.12),(-.265,-.27),(-.33,-.38),(-.46,-.48)],[.03,.036,.034,.015],(.64,.60),.06,9,80,18,'P_fish_knife'),
 ('木勺',0,[(-.27,-.26),(-.14,-.37),(.08,-.425),(.47,-.455)],[.024,.03,.034,.046],(.42,.47),0.72,8,85,26,'P_wooden_spoon'),
 ('棘轮扳手',1,[(-.035,.455),(-.18,.395),(-.42,.335)],[.03,.032,.022],(.58,.62),0.4,9,95,34,'P_ratchet_wrench'),
 ('砍刀',1,[(-.48,.120),(0,.140),(.45,.170)],[.03,.034,.03],(0.411,0.441),0.56,9,85,24,'P_machete'),
 ('撬棍',1,[(-.18,.39),(-.18,-.45)],[.032,.032],(0.517,0.557),0,8,0,11,'P_crowbar_01'),
 ('细改锥',1,[(-.47,-.185),(-.22,-.105),(.005,-.02)],[.034,.03,.022],(0.6,0.64),.5,9,95,34,'P_screwdriver'),
 ('胶皮管',1,[(.065,.475),(.095,.10),(.18,-.18),(.32,-.40),(.425,-.468),(.475,-.27)],[.024,.027,.032,.039,.034,.017],(0.501,0.541),0,8,90,12,'hose'),
 ('折断的板条',1,[(.365,-.015),(.22,-.21),(-.03,-.42)],[.024,.036,.020],(0.624,0.604),.05,9,90,20,'slat'),
 ('铁钩',1,[(.21,.42),(.30,.345),(.385,.245)],[.020,.034,.036],(.30,.30),.1,10,90,26,'hook'),
]

P=dict(lamp=.155,lrate=.345,free=.22,off=(.20,-.11),lamp_hit=[(0,.8,.35),(6.2,.78,-.6),(11.15,.72,2.6)],seed=11,rate=.312,tau=30.,sc=1.,tw=1.,tl=1.)
def _osc(w,U,rate,tau,x0,hits,eq=None,soft=None):
    """render script"""
    n=len(U); N=int(TEND/DT)+1; X=np.zeros((N,n)); x=np.array(x0,float); v=np.zeros(n); g=2/tau; c=rate*U*np.pi*w/2; vs=c/w*.75
    e=eq(0) if eq else 0.
    acc=lambda x,v: -w*w*(x-e)-g*v-c*np.tanh(v/vs)
    c0=c
    ks={int(round(t/DT)):(np.asarray(a,float),np.asarray(d,float)) for t,a,d in hits}; h=DT
    for i in range(N):
        if eq: e=eq(i*DT)
        if soft: c=c0*soft(i*DT); vs=c/w*.75
        if i in ks: a,d=ks[i]; v=d*w*np.sqrt(np.maximum((a*U)**2-(x-e)**2,(.3*a*U)**2))
        X[i]=x
        a1=acc(x,v); x2=x+v*h/2; v2=v+a1*h/2; a2=acc(x2,v2); x3=x+v2*h/2; v3=v+a2*h/2; a3=acc(x3,v3); x4=x+v3*h; v4=v+a3*h; a4=acc(x4,v4)
        x=x+h*(v+2*v2+2*v3+v4)/6; v=v+h*(a1+2*a2+2*a3+a4)/6
    return X
_C={}
def motion(p=None):
    p={**P,**(p or {})}; k_=repr(p)
    if k_ in _C: return _C[k_]
    w=2*math.pi/PERIOD; r=np.random.RandomState(p['seed']); n=len(ITEMS)

    U=np.array([1.,1.])*p['lamp']; hit=[(t,[a*abs(math.cos(d)),a*max(.2,abs(math.sin(d)))],np.sign([math.cos(d),math.sin(d)])) for t,a,d in p['lamp_hit']]; off=np.array(p['off'])
    lamp=_osc(np.array([w,w*1.012]),U,p['lrate'],p['tau'],off+[.03,-.04],hit,lambda t: off if t<SLIP else 0*off,
        lambda t: p['free'] if t<SLIP else 1.)

    sw,tw,tl=(np.radians([i[q] for i in ITEMS]) for q in(6,7,8)); ws=2*np.pi/(1.42*r.uniform(.86,1.14,n))
    W=np.r_[ws*r.uniform(.95,1.05,n),ws,2*np.pi/r.uniform(2.4,3.8,n),2*np.pi/r.uniform(1.1,2.0,n)]; U=np.r_[sw*.6*p['sc'],sw*p['sc'],tw*p['tw'],tl*p['tl']]+1e-6
    obj=_osc(W,U,p['rate'],p['tau'],U*r.uniform(-1,1,4*n),[(t+.03*(t>0),a*r.uniform(.8,1.08,4*n),r.choice([-1,1],4*n)) for t,a in KNOCK])
    _C[k_]=(lamp,obj); return _C[k_]
_i=lambda t: min(max(0,int(round(t/DT))),int(TEND/DT))
def lamp_at(t,p=None): x,y=motion(p)[0][_i(t)]; return PIV+np.array([x,y,-math.sqrt(max(0,LEN**2-x*x-y*y))])
def angles(i,t,p=None): q=motion(p)[1][_i(t)]; n=len(ITEMS); return q[i],q[n+i],q[2*n+i],q[3*n+i]
def curve(P_,n):
    P_=np.array(P_,float)
    if len(P_)==2: return P_[0]+(P_[1]-P_[0])*np.linspace(0,1,n)[:,None]
    Q=np.vstack([2*P_[0]-P_[1],P_,2*P_[-1]-P_[-2]]); x=np.linspace(0,len(P_)-1,n); j=np.minimum(x.astype(int),len(P_)-2); u=(x-j)[:,None]; a,b,c,d=(Q[j+q] for q in range(4))
    return .5*(2*b+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u**3)
def on_beam(x): return (x-.25+.008)%.5<.071+.016
def wall(ci,e): e=np.asarray(e,float); return np.stack([CX+(.5-ci)*SZ-e[...,0]*SZ,0*e[...,0],CZ+e[...,1]*SZ],-1)
def place(it,n=25):
    """render script"""
    ci,pts,hw,(k0,k1),h=it[1:6]; e=curve(pts,n); k=np.linspace(k0,k1,n)[:,None]; w=wall(ci,e); C=w+(L0-w)*k
    W=np.interp(np.linspace(0,1,n),np.linspace(0,1,len(hw)),hw)*SZ*(1-k[:,0]); H=C[int(round(h*(n-1)))]; return C,W,H,np.array([H[0],H[1],BEAM if on_beam(H[0]) else SUB])
def rx(a): c,s=math.cos(a),math.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def ry(a): c,s=math.cos(a),math.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def rz(a): c,s=math.cos(a),math.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def pose(V,H,pv,a):
    """render script"""
    return pv+((V-H)@(rz(a[2])@ry(a[3])).T+(H-pv))@(ry(a[1])@rx(a[0])).T
def cast(V,L): return (L+(V-L)*(L[1]/(L[1]-V[:,1]))[:,None])[:,[0,2]]

def build(frames=840,extras=True,flags=True):
    """render script"""
    from kit07 import D,ROOT,bpy,Vector,empty,meshobj,mat,fcurves
    O=D.objects; s=bpy.context.scene; col=s.collection.objects; pi=math.pi
    with D.libraries.load(os.path.join(ROOT,'sets','props_shadow.blend'),link=False) as (a,b): b.objects=list(a.objects)
    G={o.name.split('.')[0]:o for o in b.objects}
    for o in G.values(): col.link(o)
    piv=O['灯泡_摆轴']; bulb=O['灯_裸灯泡']; bulb.data.shadow_soft_size=RAD; piv.animation_data_clear(); piv.rotation_euler=(0,0,0); piv.rotation_mode='XYZ'
    bpy.context.view_layer.update(); e=np.linalg.norm(np.array(bulb.matrix_world.translation)-L0)
    if e>.004: raise RuntimeError('灯心不在算好的位置，差 %.1f 毫米：字会合不上'%(e*1000))
    def keys(o,R,step=1,q=(0,1,2)):
        """render script"""
        for f in sorted({*range(1,frames+2,step),frames+1}):
            if f>22*FPS and f%30 and f<frames: continue
            o.rotation_euler=R(f)
            for i in q: o.keyframe_insert('rotation_euler',index=i,frame=f)
    def lr(f):
        x,y=motion()[0][_i((f-1)/FPS)]; a=math.asin(y/LEN); return a,-math.asin(x/(LEN*math.cos(a))),0
    keys(piv,lr); items=[]
    for i,it in enumerate(ITEMS):
        n=it[0]; C,W,H,pv=place(it); A=empty('影挂轴_'+n,tuple(pv)); B=empty('影挂点_'+n,tuple(H-pv),parent=A)
        G['影_'+n].parent=B; G['环_'+n].parent=B; G['丝_'+n].parent=A
        keys(A,lambda f: (*angles(i,(f-1)/FPS)[:2],0),2,(0,1)); keys(B,lambda f: (0,angles(i,(f-1)/FPS)[3],angles(i,(f-1)/FPS)[2]),2,(1,2)); items.append(G['影_'+n])

    w=G['影_拉灯铁丝']; G['影_拉灯钉'].location=tuple(NAIL+[0,0,.012]); w.location=tuple(NAIL); w.rotation_mode='QUATERNION'; v0=None; q0=None
    for f in range(1,min(frames,int(SLIP*FPS+150))+1):
        t=(f-1)/FPS
        if t<SLIP: c=PIV+(lamp_at(t)-PIV)*(.415/LEN); v=c-NAIL; v0=v
        else:
            th0=math.acos(-v0[2]/np.linalg.norm(v0)); th=th0*math.exp(-(t-SLIP)*1.1)*math.cos((t-SLIP)*4.6); h=np.array([v0[0],v0[1],0]); h/=np.linalg.norm(h); v=(h*math.sin(th)-np.array([0,0,1])*math.cos(th))*np.linalg.norm(v0)
        q=Vector(v).to_track_quat('-Z','Y')
        if q0 and q0.dot(q)<0: q.negate()
        q0=q.copy(); w.rotation_quaternion=q; w.scale=(1,1,float(np.linalg.norm(v))); w.keyframe_insert('rotation_quaternion',frame=f); w.keyframe_insert('scale',frame=f)
    out=[]
    if extras:
        g=G['影_扫帚']; g.location=(.30,.15,.0); g.rotation_euler=(.075,-.05,.12); out.append(g)
        A=empty('影挂轴_衣架',(2.50,.35,SUB-.022)); nl=O.new('影_衣架钉',G['影_拉灯钉'].data); col.link(nl); nl.location=(2.50,.35,SUB+.002)
        for k in('影_衣架','影_擦手巾'): G[k].parent=A; out.append(G[k])
        A.rotation_euler=(0,0,.42); r=np.random.RandomState(5)
        keys(A,lambda f: (0,0,.42+.35*(angles(9,(f-1)/FPS)[2]+angles(3,(f-1)/FPS)[2])*.35),2,(2,))
    else:
        for k in('影_扫帚','影_衣架','影_擦手巾'): O.remove(G[k])
    if flags:

        bk=mat('影_黑旗布',(.002,.002,.002),1); k=.86; base=empty('影_旗座',tuple(lamp_at(0)))
        for f in sorted({*range(1,min(frames,630)+1),frames}): base.location=tuple(lamp_at((f-1)/FPS)); base.keyframe_insert('location',frame=f)
        for n,poly in (('右',[(.40,2.6),(.28,1.5),(.46,.2),(-9,.2),(-9,2.6)]),('左',[(2.30,2.6),(2.40,1.7),(2.30,1.02),(9,1.02),(9,2.6)]),('上',[(-9,2.02),(1.0,1.99),(2.6,1.93),(9,1.90),(9,3.6),(-9,3.6)])):
            V=[tuple((L0-np.array([x,0,z]))*k+np.array([x,0,z])-L0) for x,z in poly]; o=meshobj('影_黑旗_'+n,V,[tuple(range(len(V)))],bk,parent=base)
            for a in('visible_camera','visible_glossy','visible_diffuse','visible_transmission','visible_volume_scatter'): setattr(o,a,False)
            out.append(o)
    s.frame_set(1); q=lambda x,z:(CX+x*SZ,0,CZ+z*SZ)
    return dict(lamp=bulb,pivot=piv,items=items,extras=out,center=(CX,0,CZ),corners=[q(1,-.5),q(1,.5),q(-1,.5),q(-1,-.5)],knock=KNOCK,slip=SLIP)
