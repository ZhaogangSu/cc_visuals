"""render script"""
import bpy,os,math,random
import numpy as np
from mathutils import Matrix,Quaternion,Vector,Euler
_L=os.path.dirname(os.path.abspath(__file__)); BLEND=os.path.join(_L,'..','sets','props_chips.blend'); D=bpy.data; FPS=30; H=.0033; VALUES=('5','100','500','1000','5000')
def load():
    if D.meshes.get('筹码_100_0'): return
    with D.libraries.load(os.path.abspath(BLEND),link=False) as (a,b): b.meshes=[n for n in a.meshes if n.startswith(('筹码_','牌_'))]; b.materials=['牌面_背蓝']
def mesh(name): load(); return D.meshes[name]
def _obj(name,me,parent=None):
    o=D.objects.new(name,me); bpy.context.scene.collection.objects.link(o); o.parent=parent; return o
def _v(rd): return rd.choices(range(6),(4,5,1.5,4,3,3))[0]
def _root(name,loc,rz): e=_obj(name,None); e.location=loc; e.rotation_euler=(0,0,rz); e.empty_display_size=.02; return e
def chip(value,loc,rz=0,var=None,seed=0,rot=None,parent=None,name='筹码'):
    rd=random.Random(f'{value}{seed}{loc}'); o=_obj(name,mesh(f'筹码_{value}_{_v(rd) if var is None else var}'),parent); o.location=loc; o.rotation_euler=rot or (0,0,rz); return o
def stack(loc,n,value='500',seed=0,messy=.0005,lean=.00012,parent=None,name='筹码摞'):
    """render script"""
    rd=random.Random(f'摞{seed}{loc}'); a=rd.random()*6.283; out=[]
    for j in range(n):
        v=value if isinstance(value,str) else value[j%len(value)]
        out.append(chip(v,(loc[0]+math.cos(a)*lean*j+rd.gauss(0,messy),loc[1]+math.sin(a)*lean*j+rd.gauss(0,messy),loc[2]+.00012+j*(H+.00006)),rd.random()*6.283,seed=seed*1000+j,parent=parent,name=name))
    return out
_Z=None
def _sim(k):
    global _Z
    if _Z is None: _Z=np.load(os.path.join(_L,'chips07.npz'))
    return _Z[k+'_P'].astype('f8'),_Z[k+'_Q'].astype('f8')/32767.
def _kinds(kind,n,rd,values):
    if kind=='push':
        hs=[int(x) for x in _Z['push_h']]; out=[]
        for i,h in enumerate(hs): v=values[i%len(values)]; out+=[v if (j<h-1 or rd.random()<.6) else rd.choice(values) for j in range(h)]
        return out+[rd.choice(values) for _ in range(n-len(out))]
    if kind=='heap': b=[values[i%len(values)] for i in range(3)]; return [b[0 if i<15 else 1 if i<28 else 2] if rd.random()<.88 else rd.choice(values) for i in range(n)]
    return [values[0] if rd.random()<.9 else rd.choice(values) for _ in range(n)]
def _still(kind,loc,rz,values,seed,name):
    P,Q=_sim(kind); rd=random.Random(f'{kind}{seed}'); e=_root(name,loc,rz); out=[]
    for i,v in enumerate(_kinds(kind,P.shape[1],rd,values)):
        o=_obj(name+'_枚',mesh(f'筹码_{v}_{_v(rd)}'),e); o.rotation_mode='QUATERNION'; o.location=P[-1,i]; o.rotation_quaternion=Quaternion(Q[-1,i]).normalized(); out.append(o)
    return e,out
def heap(loc,rz=0,values=('500','1000','100'),seed=0): return _still('heap',loc,rz,values,seed,'塌掉的堆')
def spread(loc,rz=0,values=('1000','500'),seed=0): return _still('spread',loc,rz,values,seed,'滑开的筹码')
def _ease(u): u=min(1,max(0,u)); return u*u*(3-2*u)
TAIL=.87
def push_time(t,t0,back=None,speed=1.,start=0.):
    """render script"""
    s=min(9,start+max(0,(t-t0)*speed))
    if back and t>back[0]:
        u=min(1,(t-back[0])/(back[1]-back[0])); e=1-(1-(.35*u*u+.65*u*u*u*u*(5-4*u)))
        s0=min(start+(back[0]-t0)*speed,float(_Z['push_rest'])); s=start+(s0-start)*(1-e)
    r=float(_Z['push_rest'])-.3
    return s if s<r else r+.3*(1-math.exp(-(s-r)/.3))
def push(t0,loc=(0,0,0),rz=0,back=None,speed=1.,values=('500','1000','5000','100','1000','500','5000'),seed=0,step=1,start=0.):
    """render script"""
    P,Q=_sim('push'); rd=random.Random(f'push{seed}'); N,n=P.shape[:2]; e=_root('全推',loc,rz); K=_kinds('push',n,rd,values)
    rest=float(_Z['push_rest']); f0=math.floor(1+t0*FPS); f1=math.ceil(1+(t0+(rest-start+.9)/speed)*FPS)+1; F=list(range(f0,f1+1,step))
    if back: F=[f for f in F if f<1+back[0]*FPS]; F+=list(range(math.floor(1+back[0]*FPS),math.ceil(1+back[1]*FPS)+2,step))
    S=np.array([push_time((f-1)/FPS,t0,back,speed,start) for f in F])*60; a=np.clip(np.floor(S).astype(int),0,N-1); b=np.minimum(a+1,N-1); w=(S-a)[:,None,None]
    p=P[a]*(1-w)+P[b]*w; qb=Q[b]*np.sign((Q[a]*Q[b]).sum(-1,keepdims=True)+1e-9); q=Q[a]*(1-w)+qb*w; q/=np.linalg.norm(q,axis=-1,keepdims=True)
    for i in range(1,len(F)): q[i]*=np.sign((q[i]*q[i-1]).sum(-1,keepdims=True)+1e-9)
    from bpy_extras import anim_utils
    out=[]; F_=np.array(F,'f4')
    for i in range(n):
        o=_obj('全推筹码_%03d'%i,mesh(f'筹码_{K[i]}_{_v(rd)}'),e); o.rotation_mode='QUATERNION'; o.location=p[0,i]; o.rotation_quaternion=q[0,i]; ad=o.animation_data_create(); ac=D.actions.new(o.name); sl=ac.slots.new('OBJECT',o.name); ad.action=ac; ad.action_slot=sl; bag=anim_utils.action_ensure_channelbag_for_slot(ac,sl)
        for path,A in(('location',p[:,i]),('rotation_quaternion',q[:,i])):
            for c in range(A.shape[1]):
                fc=bag.fcurves.new(path,index=c); fc.keyframe_points.add(len(F)); co=np.empty((len(F),2),'f4'); co[:,0]=F_; co[:,1]=A[:,c]; fc.keyframe_points.foreach_set('co',co.ravel()); fc.keyframe_points.foreach_set('interpolation',[1]*len(F)); fc.update()
        out.append(o)
    return e,out
def tail(t0,loc=(0,0,0),rz=0,back=None,**k):
    """render script"""
    return push(t0,loc,rz,back,start=TAIL,**k)

def card(name,loc,rz=0,up=True,seed=0,parent=None,blue=False):
    me=mesh('牌_'+name+'_平' if D.meshes.get('牌_'+name+'_平') or name in('KC','KD','AS','AH') else '牌_'+name); o=_obj('牌',me,parent); lo=min(v.co.z for v in me.vertices); hi=max(v.co.z for v in me.vertices)
    o.location=(loc[0],loc[1],loc[2]+.00006+(-lo if up else hi)); o.rotation_euler=(0 if up else math.pi,0,rz)
    if blue: o.material_slots[1].link='OBJECT'; o.material_slots[1].material=D.materials['牌面_背蓝']
    return o
def _curve(ks,u):
    x=[k[0] for k in ks]; y=[k[1] for k in ks]; n=len(x); d=[(y[i+1]-y[i])/(x[i+1]-x[i]) for i in range(n-1)]; m=[0]+[0 if d[i-1]*d[i]<=0 else 2*d[i-1]*d[i]/(d[i-1]+d[i]) for i in range(1,n-1)]+[0]
    if u<=x[0]: return y[0]
    if u>=x[-1]: return y[-1]
    i=next(i for i in range(n-1) if u<=x[i+1]); h=x[i+1]-x[i]; t=(u-x[i])/h
    return y[i]*(1+2*t)*(1-t)**2+m[i]*h*t*(1-t)**2+y[i+1]*t*t*(3-2*t)+m[i+1]*h*t*t*(t-1)
PI=math.pi
KF=dict(hinge=[(0,PI),(.17,PI),(.30,PI*.955),(.44,PI*.73),(.56,PI*.46),(.67,PI*.20),(.755,0),(1,0)],
        phi=[(0,.72),(.20,.60),(.42,.0),(1,0)],
        s0=[(0,.72),(.20,.36),(.40,.02),(1,0)],
        bend=[(0,0),(.10,-.42),(.25,-1.05),(.42,-.72),(.55,-.05),(.655,.52),(.735,.40),(.80,.13),(.845,.035),(.885,.085),(.93,.018),(1,0)])
def flip_pose(R,u,sg=1):
    """render script"""
    x,y,z=R[:,0],R[:,1],R[:,2]; W,Hc=.0635,.0889; phi=_curve(KF['phi'],u); B=_curve(KF['bend'],u); c,s=math.cos(phi),math.sin(phi)*sg
    S=x*c+(y*sg+Hc/2)*sg*s; T=-x*s+y*c; smax=W*c+Hc*abs(s); s0=_curve(KF['s0'],u)*smax; L=max(1e-6,smax-s0); n=240
    g=np.linspace(0,L,n+1); be=B*(g/L)**1.35; de=L/n; X_=np.concatenate([[0],np.cumsum((np.cos(be[1:])+np.cos(be[:-1]))/2*de)]); Z_=np.concatenate([[0],np.cumsum((np.sin(be[1:])+np.sin(be[:-1]))/2*de)])
    q=np.clip(S-s0,0,L); a=np.interp(q,g,be); S2=np.minimum(S,s0)+np.interp(q,g,X_); Z2=np.interp(q,g,Z_)
    S3=S2-z*np.sin(a); Z3=Z2+z*np.cos(a); dS=S3-S; X=x+dS*c; Y=y+dS*s; h=_curve(KF['hinge'],u)
    P=np.stack([X*math.cos(h)-Z3*math.sin(h),Y,X*math.sin(h)+Z3*math.cos(h)],1); P[:,2]-=P[:,2].min(); return P
def flip(name,loc,rz,t0,t1,corner=1,seed=0,u0=0.):
    """render script"""
    src=mesh('牌_'+(name if name in('KC','KD','AS','AH') else 'KC')); me=src.copy(); me.name='翻牌_'+name; o=_obj('翻_'+name,me); o.location=(loc[0],loc[1],loc[2]+.00006); o.rotation_euler=(0,0,rz)
    if name not in('KC','KD','AS','AH'): me.materials[0]=mesh('牌_'+name).materials[0]
    o.shape_key_clear(); R=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',R); R=R.reshape(-1,3); n=max(8,round((t1-t0)*FPS))
    for i in range(n+1): k=o.shape_key_add(name='%02d'%i,from_mix=False); k.interpolation='KEY_LINEAR'; k.data.foreach_set('co',flip_pose(R,u0+(1-u0)*i/n,corner).astype('f4').ravel())
    K=me.shape_keys; K.use_relative=False; fr=[k.frame for k in K.key_blocks]
    for i,f in enumerate(fr): K.eval_time=f; K.keyframe_insert('eval_time',frame=1+t0*FPS+i*(t1-t0)*FPS/n)
    from kit07 import fcurves
    for c in fcurves(K):
        for p in c.keyframe_points: p.interpolation='LINEAR'
    return o
def land(name,loc,rz,t0,dur=.36,corner=1):
    """render script"""
    return flip(name,loc,rz,t0,t0+dur,corner,u0=.655)
