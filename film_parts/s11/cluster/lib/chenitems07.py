"""render script"""
import bpy, os, math, random
import numpy as np
from math import sin,cos,pi,exp,tan,radians
from mathutils import Vector,Matrix,noise
from mathutils.bvhtree import BVHTree
from kit07 import key,vis,F,FPS,fcurves,smooth
D=bpy.data; BLEND=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'sets','props_chenitems.blend')
KEYS=('浅一线','晃x','晃y','波a','波b'); MATS=('水晶_内壁','挂壁_酒水')
def _get(col):
    c=D.collections.get(col)
    if not c:
        with D.libraries.load(BLEND,link=False) as (a,b): b.collections=[col]
        c=b.collections[0]
    return c
def _place(col):
    c=_get(col); s=bpy.context.scene
    if c.name not in s.collection.children: s.collection.children.link(c)
    return c
def _bake(o,p,f,t0,t1,idx=-1):
    a,b=round(F(t0)),round(F(t1)); key(o,p,[((q-1)/FPS,f((q-1)/FPS)) for q in range(a,b+1)],idx,'LINEAR')
ease=lambda t,a,b: smooth((t-a)/(b-a))
def value(name):
    """render script"""
    return [n.outputs[0] for m in D.materials if m.node_tree for n in m.node_tree.nodes if n.type=='VALUE' and n.name==name]

def glass(loc,rz=0.,parent=None,kick=.0075):
    """render script"""
    c=_place('陈_杯'); c.objects['桌上湿圈'].hide_render=True; G=c.objects['杯']; G.parent=parent; G.location=loc; G.rotation_euler=(0,0,rz); q=c.objects['杯底焦散']; q.location=loc; q.parent=parent
    if kick:
        L=D.lights.new('酒后暖光','AREA'); L.shape='RECTANGLE'; L.size=.06; L.size_y=.024; L.energy=kick; L.color=(1,.70,.40); o=D.objects.new('酒后暖光',L); bpy.context.scene.collection.objects.link(o); o.parent=parent; o.location=Vector(loc)+Vector((.01,.058,.015)); o.rotation_euler=(-pi/2,0,0); o.visible_camera=o.visible_diffuse=o.visible_glossy=o.visible_volume_scatter=o.visible_shadow=False
    return G
def sync():
    """render script"""
    sk=D.objects['酒'].data.shape_keys; fc={c.data_path:c for c in fcurves(sk)}
    for n in KEYS:
        c=fc.get('key_blocks["%s"].value'%n); V=[D.materials[m].node_tree.nodes[n].outputs[0] for m in MATS]
        if not c:
            for v in V: v.default_value=sk.key_blocks[n].value
            continue
        fr=sorted({round(k.co[0]) for k in c.keyframe_points}); last=None
        for v in V: key(v,'default_value',[((f-1)/FPS,c.evaluate(f)) for f in range(fr[0],fr[-1]+1)],interp='LINEAR')
def _swap(o,p,a,b,cut,idx=-1):
    """render script"""
    key(o,p,[(0,a),((round(F(cut))-1.5)/FPS,b)],idx,'CONSTANT')
def _off(off,caustic):
    if not off: return
    for v in value('焦散'): key(v,'default_value',[(0,caustic),(off,caustic),(off+.034,caustic*.08),(off+.27,0.)],interp='LINEAR')
    for o in D.objects:
        if o.name.startswith('酒后暖光'): w=o.data.energy; key(o.data,'energy',[(0,w),(off,w),(off+.034,w*.08),(off+.27,0.)],interp='LINEAR')
def _swapped(cut,shift,turn,off,caustic,end):
    G=D.objects['杯']; W=D.objects['酒'].data.shape_keys.key_blocks; e=end or cut+5.; T0=cut-.1; d=Vector((*shift,0)); g0=G.location.copy(); c=(round(F(cut))-1.5)/FPS
    for o in [G,D.objects['杯底焦散']]+[o for o in D.objects if o.name.startswith('酒后暖光')]: _swap(o,'location',o.location.copy(),o.location+d,cut)
    _swap(G,'rotation_euler',G.rotation_euler.z,G.rotation_euler.z+turn,cut,2); r=D.objects['桌上湿圈']; r.location=g0+Vector((0,0,.0007)); r.parent=G.parent; vis(r,cut)
    w1=2*pi*3.3; h=lambda t:max(0.,t-c); on=lambda t:1. if t>=c else 0.
    for n,f in (('浅一线',on),('晃y',lambda t:on(t)*.46*exp(-h(t)*1.25)*cos(h(t)*w1)),('晃x',lambda t:on(t)*.36*exp(-h(t)*1.15)*sin(h(t)*w1)),('波a',lambda t:on(t)*.8*exp(-h(t)*1.9)*cos(h(t)*2*pi*4.6)),('波b',lambda t:on(t)*.8*exp(-h(t)*1.9)*sin(h(t)*2*pi*4.6))): _bake(W[n],'value',f,T0,e)
    for v in value('挂壁'): _swap(v,'default_value',0.,1.,cut)
    for v in value('流'): key(v,'default_value',[(0,0.),(cut,0.),(cut+20,20.)],interp='LINEAR')
    for v in value('哈气'): key(v,'default_value',[(0,0.),(c-.02,0.),(c,.85),(cut+.8,.42),(cut+2.,.06),(cut+3.2,0.)],interp='LINEAR')
    for v in value('指印'): _swap(v,'default_value',.45,1.,cut)
    _off(off,caustic); sync()
def sip(t0=13.4,t1=14.9,d0=13.8,d1=14.6,tilt=8.5,off=15.6,caustic=.018,move=True,end=None,lift=False,cut=None,shift=(.019,-.006),turn=.12):
    """render script"""
    if not lift: return _swapped(d0 if cut is None else cut,shift,turn,off,caustic,end)
    D.objects['桌上湿圈'].hide_render=True
    G=D.objects['杯']; W=D.objects['酒'].data.shape_keys.key_blocks; e=end or t1+4.; T0=t0-.1; g0=G.location.copy(); pv=.036
    def ti(t):
        if t<t0: return 0.
        if t<t1: return radians(tilt)*ease(t,t0,t0+.55)*(1-smooth((t-(t1-.55))/.55*.90)/smooth(.90))
        q=t-t1; return radians(.45)*abs(sin(q*21))*exp(-q*11)
    if move:
        R=G.rotation_euler.to_matrix()
        _bake(G,'location',lambda t:g0+R@Vector((0,pv*(1-cos(ti(t))),pv*sin(ti(t)))),T0,t1+.7); _bake(G,'rotation_euler',lambda t:-ti(t),T0,t1+.7,0)

    w1=2*pi*3.3; h=lambda t:max(0.,t-t1); on=lambda t:min(1.,h(t)*7)
    _bake(W['浅一线'],'value',lambda t:ease(t,d0,d1),T0,e)
    lag=lambda t:.16*sin((t-t0)*w1)*exp(-(t-t0)*2.2) if t0<t<=t1 else 0.
    _bake(W['晃y'],'value',lambda t:10*tan(ti(t))+lag(t)+.40*exp(-h(t)*1.25)*sin(h(t)*w1)*on(t),T0,e)
    _bake(W['晃x'],'value',lambda t:.32*exp(-h(t)*1.15)*-cos(h(t)*w1)*on(t),T0,e)
    am=lambda t:.8*on(t)*exp(-h(t)*1.9)
    _bake(W['波a'],'value',lambda t:am(t)*cos(h(t)*2*pi*4.6),T0,e); _bake(W['波b'],'value',lambda t:am(t)*sin(h(t)*2*pi*4.6),T0,e)
    for v in value('挂壁'): key(v,'default_value',[(0,0.),(d0-.15,0.),(d0+.35,1.)])
    s0=d1+.05
    for v in value('流'): key(v,'default_value',[(0,0.),(s0,0.),(s0+20,20.)],interp='LINEAR')
    for v in value('哈气'): key(v,'default_value',[(0,0.),(d0,0.),(d0+.25,1.),(d1,.92),(d1+.7,.42),(d1+2.,.06),(d1+3.2,0.)])
    for v in value('指印'): key(v,'default_value',[(0,.45),(t0,.45),(t0+.25,1.),(t1,1.),(t1+5,.85)])
    _off(off,caustic)
    sync(); return ti

def note(loc,rz=0.,parent=None):
    n=_place('陈_送货单').objects['送货单']; n.parent=parent; n.location=loc; n.rotation_euler=(0,0,rz); return n
def flutter(gusts=((5.4,1.),),start=0.,end=12.,calm=.10,lift=True):
    """render script"""
    K=D.objects['送货单'].data.shape_keys.key_blocks
    def env(t,a=9.,b=2.6): return sum(g*min(1,(t-q)*a)*exp(-(t-q)*b) for q,g in gusts if t>q)
    nz=lambda t,s:noise.noise(Vector((t*.9,s*7.3,.5)))
    amp=lambda t:calm*(.6+.8*nz(t,1))+.95*env(t); ph=lambda t:2*pi*(2.4*t)
    _bake(K['抖a'],'value',lambda t:amp(t)*cos(ph(t)),start,end); _bake(K['抖b'],'value',lambda t:-amp(t)*sin(ph(t)),start,end)
    _bake(K['掀角'],'value',lambda t:max(-.05,.05*nz(t*1.3,3)+.55*env(t,6,2.)*(1+.35*sin((t)*13))),start,end)
    if lift: _bake(K['兜风'],'value',lambda t:max(0,.03+.03*nz(t,5)+.42*env(t,5,3.2)*(1+.25*sin(t*17))),start,end)

_B=None; _N=0
SURF=('方砖','楼梯踏板')
def surfaces(names=None):
    """render script"""
    global _B; dg=bpy.context.evaluated_depsgraph_get(); _B=[]
    for o in bpy.context.scene.objects:
        if o.type=='MESH' and ((o.name in names or o.name.split('.')[0] in names) if names else (o.name.startswith(SURF) or o.name=='地')): m=o.matrix_world.copy(); _B.append((BVHTree.FromObject(o,dg),m,m.inverted()))
    return len(_B)
def drop(x,y,z,up=.05,down=.05):
    """render script"""
    if _B is None: surfaces()
    best=None
    for b,m,i in _B:
        a=i@Vector((x,y,z+up)); d=(i.to_3x3()@Vector((0,0,-1))); h=b.ray_cast(a,d.normalized())
        if h[0]:
            q=(m@h[0]).z
            if q>z-down and (best is None or q>best): best=q
    return best
def _hood(Z,r,fn):
    P=np.pad(Z,r,mode='edge'); n=2*r+1; return fn(np.stack([P[a:a+Z.shape[0],b:b+Z.shape[1]] for a in range(n) for b in range(n)]),0)
def shoe(t,x,y,z,left,step=None,yaw=0.,wetness=1.,slush=None):
    """render script"""
    global _N; _N+=1; R=random.Random(1000+_N); _get('陈_鞋印料'); mo=D.meshes['鞋印模']; GX,GY=46,110; nx,ny=GX+1,GY+1
    co=np.empty(len(mo.vertices)*3,'f'); mo.vertices.foreach_get('co',co); co=co.reshape(-1,3); sd=np.empty(len(co),'f'); mo.attributes['sd'].data.foreach_get('value',sd); lg=np.empty(len(co),'f'); mo.attributes['lug'].data.foreach_get('value',lg); sd=(sd-.5)*40
    a=radians(yaw); lx=co[:,0]*(-1 if left else 1); ly=co[:,1]; X=x-lx*cos(a)+ly*sin(a); Y=y-lx*sin(a)-ly*cos(a)
    keep=sd>-15; Z=np.full(len(co),np.nan)
    for i in np.nonzero(keep)[0]:
        if step and not (step[0]-.001<Y[i]<step[1]): continue
        h=drop(X[i],Y[i],z,.04,.035)
        if h is not None: Z[i]=h
    ok=~np.isnan(Z); base=np.nanmedian(Z) if ok.any() else z; G=np.where(ok,Z,-9.).reshape(ny,nx); mx=_hood(G,1,np.max); m2=_hood(G,2,np.max); low=np.clip((m2-G)/.005,0,1)*ok.reshape(ny,nx); Zw=np.maximum(G,mx-.0012)+.0006
    me=mo.copy(); me.name='湿鞋印'; idx=np.arange(nx*ny).reshape(ny,nx); fl=np.stack([idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]],-1).reshape(-1,4); gz=np.where(ok,Zw.ravel(),np.nan); fz=gz[fl]; good=~np.isnan(fz).any(1); good[good]&=(np.ptp(fz[good],1)<.012); fl=fl[good]
    used=np.unique(fl); mp=np.full(nx*ny,-1); mp[used]=np.arange(len(used)); V=np.stack([X,Y,gz],-1)[used]; f2=mp[fl]
    if not left: f2=f2[:,::-1]
    uv0=np.stack([co[:,0]/.140+.5,(co[:,1]+.1645)/.330],-1)
    me=D.meshes.new('湿鞋印'); me.from_pydata(V.tolist(),[],f2.tolist()); me.materials.append(D.materials['湿鞋印_水']); me.shade_smooth(); l=me.uv_layers.new(name='UVMap'); vi=np.empty(len(me.loops),'i'); me.loops.foreach_get('vertex_index',vi); l.data.foreach_set('uv',uv0[used][vi].astype('f').ravel())
    me.attributes.new('low','FLOAT','POINT').data.foreach_set('value',low.ravel()[used].astype('f'))
    if len(me.polygons) and sum(p.normal.z for p in list(me.polygons)[:40])<0: me.flip_normals()
    o=D.objects.new('湿鞋印',me); bpy.context.scene.collection.objects.link(o); o.visible_shadow=False; o.visible_diffuse=False
    A=1. if step else 0.; c=lambda q:(q/40.,wetness,R0,A); R0=R.random(); T=max(0.,t); key(o,'color',[(T,c(T-t)),(T+30,c(T+30-t))],interp='LINEAR')
    if t>0: vis(o,t)

    n=slush if slush is not None else round(15*max(0,wetness-.30)**1.1/.67); cand=[i for i in used if sd[i]>2 and lg[i]<.35 or -11<sd[i]<-3]; M=[D.meshes['雪碴%d'%i] for i in range(6)]
    for j in range(n):
        i=R.choice(cand); q=D.objects.new('雪碴',R.choice(M)); bpy.context.scene.collection.objects.link(q); r=min(.0052,.0021*math.exp(R.gauss(0,.42)))*(.75+.35*wetness); v=(co[i,1]+.1425)/.285; tr=t+.26+.22*((1-v) if step else v); q.location=(X[i],Y[i],gz[i]-.0003); q.rotation_euler=(R.uniform(-.2,.2),R.uniform(-.2,.2),R.random()*6.28)
        life=R.uniform(3.5,9.); K0=max(0.,tr); S=lambda q_:(lambda d:(r*(1-.45*d),r*(1-.45*d),r*(1-.80*d)))(1-exp(-max(0,q_-tr)/life)); key(q,'scale',[(K0+d,S(K0+d)) for d in(0,.7,1.6,3,5,8,13)])
        if tr>0: vis(q,tr)
    return o
def drops(P,seed=3):
    """render script"""
    R=random.Random(seed); _get('陈_鞋印料'); O=[]
    for t,x,y,z,r in P:
        h=drop(x,y,z)
        if h is None: continue
        o=D.objects.new('水珠',D.meshes['水珠']); bpy.context.scene.collection.objects.link(o); o.location=(x,y,h+.0002); o.rotation_euler=(0,0,R.random()*6); o.visible_shadow=False; a=R.uniform(.8,1.25); key(o,'scale',[(max(0,t),(r*.55,r*.55,r*1.3)),(max(0,t)+.07,(r*1.08*a,r*1.08/a,r*.55)),(max(0,t)+.22,(r*a,r/a,r*.8)),(max(0,t)+4,(r*1.05*a,r*1.05/a,r*.45))]); O.append(o)
        if t>0: vis(o,t)
    return O

STEP=lambda i:(4.590+.235*i,.19*(i+1),(4.468+.235*i,4.733+.235*i))
WALK=[(-2.0,6,0,1.),(-1.5,5,1,1.),(-1.0,4,0,.96),(-.4,3,1,.92),(.80,2,0,.88),(1.33,1,1,.82),(1.86,0,0,.76)]
FLOOR=[(2.40,3.07,3.93,1,-6,.70),(2.95,2.90,3.28,0,8,.58),(3.50,3.02,2.63,1,-3,.47),(4.05,2.84,1.98,0,9,.38),(4.60,2.91,1.33,1,-2,.31),(4.98,2.73,1.29,0,8,.27)]
def footprints(surf=None,walk=WALK,floor=FLOOR,x0=3.0,drip=22,seed=75,shine=30.,puddle=(3.0,4.06)):
    """render script"""
    R=random.Random(seed); surfaces(surf); O=[]
    for t,i,l,w in walk: y,z,yr=STEP(i); O.append(shoe(t,x0+(.085 if l else -.085)+R.uniform(-.012,.012),y,z,l,yr,(-7 if l else 7)+R.uniform(-2,2),w))
    for t,x,y,l,yw,w in floor: O.append(shoe(t,x,y,0.,l,None,yw,w))
    P=[]
    for _ in range(drip): t=R.uniform(1.9,4.9); P.append((t,2.95+R.gauss(0,.17)-.05*(t-2),max(1.2,4.15-(t-1.9)*1.15),0.,R.choice((.0025,.004,.004,.006))))
    W=drops(P)
    if puddle:
        hs=[drop(puddle[0]+a,puddle[1]+b,0.) for a,b in((-.2,0),(.2,0),(0,-.2),(-.2,-.15),(.2,-.15))]; o=D.objects.new('楼梯口积水',D.meshes['楼梯口积水']); bpy.context.scene.collection.objects.link(o); o.location=(puddle[0],puddle[1],max([h for h in hs if h is not None] or [0.])+.0010); o.visible_shadow=False; W.append(o)
    if shine:
        c=D.collections.new('湿印反光只照'); bpy.context.scene.collection.children.link(c)
        for o in O+W: c.objects.link(o)
        for n,loc,rx,sx,sy,e,sh in(('湿印反光',(x0,4.44,1.31),-pi/2,.85,2.6,1.15,False),('湿印反光_梯',(x0,5.62,1.21),-pi/2,.85,2.4,.75,False)):
            L=D.lights.new(n,'AREA'); L.shape='RECTANGLE'; L.size=sx; L.size_y=sy; L.energy=shine*e; L.color=(1,.82,.60); L.use_shadow=sh; o=D.objects.new(n,L); bpy.context.scene.collection.objects.link(o); o.location=loc; o.rotation_euler=(rx,0,0); o.visible_camera=o.visible_diffuse=o.visible_transmission=o.visible_volume_scatter=False; o.light_linking.receiver_collection=c
    return O
