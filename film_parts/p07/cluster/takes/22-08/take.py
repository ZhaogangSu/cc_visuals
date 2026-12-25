"""render script"""
import bpy,os,sys; ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../..')); sys.path.insert(0,ROOT+'/cluster/lib'); import s22 as K, text3d as T
import json,math
import numpy as np
from mathutils import Vector as V,Euler
FR=K.init(360);D=bpy.data;cam=K.camera(lens=70,fstop=5.6)
P=D.objects['PAPER'];PL=P['len'];NR=P['N'];MC=P['M'];SLOT=V(P['slot']);ROWS={n:(a,b) for n,a,b in json.loads(P['rows']) if n and n!='-'}

SCH=[('12/31  1:21 PM',7),('SUITE 28',17),('IN-ROOM DINING',27),('EXTRA GINGER',43),('LARGE POT',53),('NOODLE SOUP',63),('1 CHICKEN',73),('WELL DONE',87),('2 FRIED EGGS',94),
     ('MEDIUM RARE',105),('12 OZ',114),('1 NY STRIP',123),('SPINACH',135),('1 CREAMED',142),('POTATOES',151),('1 MASHED',158),('WHOLE',169),('1 ROAST CHICKEN',178),('LAVA CAKE',191),('4 CHOCOLATE',201),
     ('CHOPSTICKS',272),('4 PAIRS',284)]
KEY=[];e0=.020
for n,f in SCH:
    e1=ROWS[n][1]+.011;d=4+min(5,(e1-e0)/.004);KEY.append((f-d,f,e0,e1));e0=e1
KEY.append((289,297,e0,e0+.024))
def feed(f):
    e=.020
    for a,b,x,y in KEY:
        if f>=b: e=y
        elif f>a: t=(f-a)/(b-a);t=t*t*(3-2*t)*.5+t*.5;return x+(y-x)*t
    return e
def buzz(f): return max([0]+[min(1,(f-a+1.5)/1.5,(b+2-f)/2) for a,b,_,_ in KEY if a-1.5<f<b+2])

def solve(L,th,l=.066,th0=math.radians(14),k0=-13):
    """render script"""
    n=len(th);h=L/(n-1);th=[float(x) for x in th]
    for _ in range(40):
        c=[0.]*n;d=[0.]*n;d[0]=th0-th[0]
        for i in range(1,n-1):
            q=(L-i*h)/l**3*h*h;b=-2+q*math.sin(th[i]);r=-(th[i+1]-2*th[i]+th[i-1]-q*math.cos(th[i]));m=b-c[i-1];c[i]=1/m;d[i]=(r-d[i-1])/m
        r=-(th[-1]-th[-2]-k0*h);x=[0.]*n;x[-1]=(r+d[n-2])/(1+c[n-2])
        for i in range(n-2,-1,-1): x[i]=d[i]-c[i]*x[i+1]
        m=max(map(abs,x));k=min(1,.35/max(m,1e-9));th=[a+k*b for a,b in zip(th,x)]
        if m<1e-5: break
    return np.array(th)
def swing():
    """render script"""
    a=v=0;out=[];pv=0
    for i in range(4*(FR+3)):
        f=i/4;L=max(.05,feed(f));w2=9.8/(L*.75);vel=(feed(f+.25)-feed(f))*4*30;ac=(vel-pv)*120;pv=vel
        v+=(-w2*a-1.5*v-ac*.16+w2*.045*K.noise(41,f/30*.8)+w2*.02*K.noise(42,f/30*2.1))/120;a+=v/120
        if i%4==0: out.append(max(-.35,min(.35,a)))
    return out
SW=swing();N=121;U=np.linspace(0,PL,NR+1);XI=np.linspace(-.04,.04,MC+1);th=np.linspace(math.radians(10),math.radians(-20),N);CEN=[None]*(FR+2)
def shape(f):
    global th
    L=feed(f);t=f/30;kq=max(0,min(1,(f-112)/85));th=solve(L,th,k0=-13-6*kq*kq*(3-2*kq));s=np.linspace(0,L,N);r=s/L
    tt=th+SW[f]*(1-np.exp(-s/.05))*(.55+.45*r)+(.05*np.sin(s*38-t*7)+.03*np.sin(s*67-t*11+1))*np.minimum(1,s/.12)*(.45+.55*K.noise(43,t*.9)**2)+buzz(f)*.010*math.sin(f*2.4)*np.exp(-s/.06)
    h=s[1];mid=(tt[1:]+tt[:-1])/2;y=SLOT.y+np.r_[0,np.cumsum(-np.cos(mid)*h)];z=SLOT.z+np.r_[0,np.cumsum(np.sin(mid)*h)]
    x=.007*r**1.5*(L/.4)*K.noise(44,t*.7)+.0022*np.sin(s*12-t*4)*r;tw=(.17*K.noise(45,t*.6)+.05*math.sin(t*3.1)+.30*r**1.6*kq)*r*min(1,L/.2)
    d=L-U;di=np.clip(d,0,L);g=lambda a:np.interp(di,s,a);Y=g(y);Z=g(z);X=g(x);A=g(tt);W=g(tw)
    neg=d<0;Y[neg]=SLOT.y+np.minimum(-d[neg],.12);Z[neg]=SLOT.z;A[neg]=th[0]
    c=.0016*np.clip(di/.06,0,1)*(.6+.8*di/L);nx=XI/.04
    co=np.zeros((NR+1,MC+1,3));bend=c[:,None]*(nx**2)[None]*-1;off=XI[None]*np.sin(W)[:,None]+bend
    co[...,0]=X[:,None]+XI[None]*np.cos(W)[:,None];co[...,1]=Y[:,None]+np.sin(A)[:,None]*off;co[...,2]=Z[:,None]+np.cos(A)[:,None]*off
    q=np.clip((1.475-co[...,2])/.05,0,1);q=q*q*(3-2*q);p=np.clip((1.385-co[...,2])/.05,0,1);p=p*p*(3-2*p);co[...,1]=np.where(d[:,None]>.01,np.minimum(co[...,1],-.012-.0205*q+.10*p),co[...,1])
    return co
P.shape_key_add(name='Basis',from_mix=False);kb=D.shape_keys[P.data.shape_keys.name];kb.use_relative=False;fs=[]
for f in range(0,FR+2):
    co=shape(f);CEN[f]=co[:,MC//2].copy();k=P.data.shape_keys.key_blocks[0] if f==0 else P.shape_key_add(name=f'f{f}',from_mix=False);k.interpolation='KEY_LINEAR';k.data.foreach_set('co',co.astype(np.float32).ravel());fs.append(k.frame)
for f in range(0,FR+2): kb.eval_time=fs[f];kb.keyframe_insert('eval_time',frame=f)
T._interp(kb,'LINEAR');P.data.shape_keys.key_blocks[0].data
def at(row,f,e=.5): a,b=ROWS[row];u=(a+(b-a)*e)/PL*NR;i=int(u);return V(CEN[f][i])*(1-u+i)+V(CEN[f][min(NR,i+1)])*(u-i)

CK=[(1,(.105,-.33,1.655),(-.006,-.025,1.527),70),(44,(.085,-.47,1.625),(.020,-.04,1.487),60),(84,(.060,-.60,1.545),(.052,-.045,1.457),50),(134,(.020,-.70,1.480),(.060,-.045,1.440),50),(182,(.060,-.76,1.440),(.062,-.045,1.446),50),
    (204,(.110,-.82,1.400),(.060,-.045,1.436),48),(232,(.37,-1.04,1.150),(.045,-.02,1.285),38),(250,(.345,-1.00,1.180),(.045,-.02,1.295),38),(283,(.130,-.56,1.560),(.046,-.04,1.492),50),(312,(.085,-.46,1.565),(.044,-.04,1.488),52),(360,(.050,-.345,1.545),(.036,-.045,1.486),54)]
foc=lambda f:at('SUITE 28',f) if 60>f>30 else V((0,-.045,1.45)) if f<255 else at('CHOPSTICKS',f,.9)
K.fly(cam,[(f,p,a,l,(V(foc(f))-V(p)).dot((V(a)-V(p)).normalized()) if f>1 else .34) for f,p,a,l in CK],hand=.28,seed=8)

class On:
    """render script"""
    def __init__(s,rows,off): s.rows,s.off=rows,V(off)
    def __iter__(s): f=max(0,min(FR+1,bpy.context.scene.frame_current));return iter(tuple(sum((at(r,f) for r in s.rows),V())/len(s.rows)+s.off))
for zh,rows,f0,f1,up in(('纽约客牛排\n12盎司',['12 OZ'],124,183,.012),('烤鸡\n一整只',['WHOLE'],187,246,.02),('四双筷子\n最后补的',['4 PAIRS','CHOPSTICKS'],290,358,.006)):
    a,b=On(rows,(.041,0,0)),On(rows,(.062,0,up));T.note(zh,tuple(b),tuple(a),f0,f1,face=cam)
    if getattr(T,'CUES',None): T.CUES[-1].update(at=b,to=a)

for k in range(10):
    o=D.objects[f'TICKET_{k}'];r=Euler(o.rotation_euler)
    K.bake(o,0,FR+1,lambda f:dict(rotation_euler=(r.x-.05+.13*K.noise(60+k,f/30*.75)+.05*K.noise(80+k,f/30*2.3),r.y+.02*K.noise(90+k,f/30*.6),r.z+.10*K.noise(70+k,f/30*.9))))

def jit(o,path,strength,scale,phase,idx=None):
    o.keyframe_insert(path,frame=1)
    for c in T._fc(o):
        if c.data_path==path and (idx is None or c.array_index==idx): m=c.modifiers.new('NOISE');m.scale=scale;m.strength=strength;m.phase=phase;m.depth=1
for i,o in enumerate(x for x in D.objects if x.name.startswith('FLAME') and not x.parent): z=o.scale.z;jit(o,'scale',z*.95,3.2,i*17.3,2);jit(o,'rotation_euler',.35,5,i*7.7)
for i,l in enumerate(x for x in D.lights if x.name.startswith('FIRELIGHT')): jit(l,'energy',l.energy*.5,3.5,i*31)

for m in D.materials:
    if m.name.startswith('汽_'):
        n=m.node_tree.nodes['RISE'].outputs[0];sp={'汽_掠过':.55,'汽_汤碗':.42}.get(m.name,.34)
        for f in(0,FR+1): n.default_value=sp*f/30;n.keyframe_insert('default_value',frame=f)
        T._interp(m.node_tree,'LINEAR')
o=D.objects['STEAM_掠过'];K.bake(o,0,FR+1,lambda f:dict(location=(-.16+.30*K.smooth((f-292)/66),-.19,1.33+.05*K.smooth((f-292)/66))),3)
dn=D.materials['汽_掠过'].node_tree.nodes['DENS'].inputs[1]
for f,v in((292,0),(318,.42),(342,.36),(360,.14)): dn.default_value=v;dn.keyframe_insert('default_value',frame=f)
for f,v in((0,True),(292,False)): o.hide_render=v;o.keyframe_insert('hide_render',frame=f)

e=D.materials['LED_电源'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
for f in range(1,FR+1): e.default_value=14 if buzz(f)<.1 else (22 if f%4<2 else 5);e.keyframe_insert('default_value',frame=f)
for o in [x for x in D.objects if x.name.startswith(('LAMP_','UTENSIL_'))]:
    s=sum(map(ord,o.name))%97;a=.012 if o.name[0]=='L' else .05;K.bake(o,0,FR+1,lambda f:dict(rotation_euler=(a*K.noise(s,f/30*.5),a*K.noise(s+1,f/30*.45),0)),3)
bpy.context.scene.frame_set(1)
import look
look.wear(.6,skip=('黑塑料','旧厨巾','残','胶带','水珠','纸','火','汽','灯泡','发热','印字','food','lemon','onion'))
look.haze(.014,box=((-3.1,.45,.3),(3.1,2.4,2.6)),color=(1,.93,.85))
import bpy_extras.anim_utils as au
cb=au.action_get_channelbag_for_slot(cam.data.animation_data.action,cam.data.animation_data.action_slot)
for c in list(cb.fcurves):
    if c.data_path.startswith('dof'): cb.fcurves.remove(c)
look.camera(cam,focus=[(1,V((0,-.012,SLOT.z)))]+[(f,foc(f)) for f in range(30,FR+1,6)],depth=.062,frames=(1,FR))
T.finish(cam)
