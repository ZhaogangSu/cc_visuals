import sys,os; ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../..')); sys.path.insert(0,ROOT+'/cluster/lib'); import bpy,math,random; import text3d as T, s20, look, ice; import numpy as np; from mathutils import Vector, Matrix, noise as mn; from mathutils.bvhtree import BVHTree

HERE=os.path.dirname(os.path.abspath(__file__))
N=450; D=bpy.data; pi=math.pi
exec(D.texts["market_switch"].as_string(), globals()); 场(20,'内')
sc=s20.begin(N); R=random.Random(203)
COL=D.collections.new('S20_03'); sc.collection.children.link(COL)
def add(n,data,loc=(0,0,0),parent=None):
    o=D.objects.new(n,data); COL.objects.link(o); o.location=loc; o.parent=parent; return o
ST=.758
_环境((.022,.028,.034),(.006,.008,.012)); sc.view_settings.exposure=.1
for l in D.lights:
    if l.name.startswith('顶灯_'): l.energy*=.055
for n in('白大褂0','白大褂1','白大褂2','枕头大褂'): D.objects[n].hide_render=True
D.collections['警戒带'].hide_render=True
for o in D.objects:
    if o.name.startswith('带子立杆'): o.hide_render=True

class G:
    def __init__(s,name):
        s.m=D.materials.new(name); s.m.use_nodes=True; s.nt=s.m.node_tree; s.nt.nodes.clear(); s.out=s.n('OutputMaterial')
    def n(s,t,**kw):
        x=s.nt.nodes.new('ShaderNode'+t)
        for k,v in kw.items(): setattr(x,k,v)
        return x
    def l(s,a,b): s.nt.links.new(a,b)
    def put(s,sock,v):
        if hasattr(v,'node'): s.l(v,sock)
        else: sock.default_value=v
    def math(s,op,a,b=None,c=None):
        x=s.n('Math',operation=op)
        for i,v in enumerate((a,b,c)):
            if v is not None: s.put(x.inputs[i],v)
        return x.outputs[0]
    def rng(s,v,a,b,c=0,d=1,smooth=False):
        x=s.n('MapRange'); x.clamp=True
        if smooth: x.interpolation_type='SMOOTHSTEP'
        s.put(x.inputs[0],v)
        for i,q in enumerate((a,b,c,d)): s.put(x.inputs[i+1],q)
        return x.outputs[0]
    def noise(s,vec,scale,detail=4,rough=.55,w=None):
        x=s.n('TexNoise')
        if w is not None: x.noise_dimensions='4D'; s.put(x.inputs['W'],w)
        s.l(vec,x.inputs['Vector']); x.inputs['Scale'].default_value=scale; x.inputs['Detail'].default_value=detail; x.inputs['Roughness'].default_value=rough; return x.outputs[0]
    def mixc(s,f,a,b):
        x=s.n('Mix',data_type='RGBA'); s.put(x.inputs[0],f); s.put(x.inputs[6],a); s.put(x.inputs[7],b); return x.outputs[2]
    def pr(s,**kw):
        x=s.n('BsdfPrincipled')
        for k,v in kw.items(): s.put(x.inputs[k.replace('_',' ')],v)
        return x
    def bump(s,h,st,dist):
        x=s.n('Bump'); x.inputs['Strength'].default_value=st; x.inputs['Distance'].default_value=dist; s.l(h,x.inputs['Height']); return x.outputs[0]
    def mix(s,f,a,b):
        x=s.n('MixShader'); s.put(x.inputs[0],f); s.l(a,x.inputs[1]); s.l(b,x.inputs[2]); return x.outputs[0]
    def key(s,vals,interp='LINEAR'):
        x=s.n('Value'); k=x.outputs[0]
        for f,v in vals: k.default_value=v; k.keyframe_insert('default_value',frame=f)
        for fc in T._fc(s.nt):
            if fc.data_path==k.path_from_id('default_value'):
                for p in fc.keyframe_points: p.interpolation=interp
        return k
    def end(s,sh): s.l(sh,s.out.inputs[0]); return s.m
def geo(g): return g.n('NewGeometry')

g=G('S3_湿钢'); P=g.n('TexCoord').outputs['Object']; wet=g.rng(g.noise(P,5,6),.44,.54); fr=g.rng(g.noise(P,26,8,.7),.50,.62)
xyz=g.n('SeparateXYZ'); g.l(P,xyz.inputs[0]); ex=g.rng(g.math('ABSOLUTE',g.math('SUBTRACT',xyz.outputs[0],.9)),.20,.35); ey=g.rng(g.math('ABSOLUTE',g.math('SUBTRACT',xyz.outputs[1],6.36)),.70,1.08)
fr=g.math('MULTIPLY',fr,0.); mp=g.n('Mapping'); mp.inputs['Scale'].default_value=(60,1.2,1); g.l(P,mp.inputs[0]); br=g.noise(mp.outputs[0],9,3)
ro=g.math('ADD',g.rng(wet,0,1,.22,.08),g.math('MULTIPLY',br,.06)); ro=g.math('MAXIMUM',ro,g.math('MULTIPLY',fr,.85))
NRM=g.bump(g.math('ADD',g.math('MULTIPLY',g.noise(P,38,2,.4,g.key([(1,0),(248,3.2),(262,6.5),(300,8.6),(N,10.5)])),g.math('MULTIPLY',wet,g.key([(1,.35),(248,.35),(255,1.6),(285,.8),(330,.4),(N,.35)]))),g.math('MULTIPLY',fr,.6)),.20,.002)
b=g.pr(Base_Color=g.mixc(fr,(.15,.158,.165,1),(.80,.86,.92,1)),Metallic=g.rng(fr,0,.6,.95,0),Roughness=ro,Normal=NRM); STEEL=g.end(b.outputs[0])

g=G('S3_碎冰'); gg=geo(g); P=g.n('TexCoord').outputs['Object']; oi=g.noise(P,40,3)
a=g.pr(Base_Color=(.86,.93,.97,1),Roughness=.07,IOR=1.31,Transmission_Weight=1.0); c=g.pr(Base_Color=(.82,.89,.94,1),Roughness=.38,Subsurface_Weight=.6,Subsurface_Scale=.01); CRUSH=g.end(g.mix(g.rng(oi,.30,.55,.55,.98),a.outputs[0],c.outputs[0]))
g=G('S3_水珠'); WATER=g.end(g.pr(Base_Color=(1,1,1,1),Roughness=.0,IOR=1.33,Transmission_Weight=1.0).outputs[0])

def mesh(n,v,f,mat,smooth=True,loc=(0,0,0),parent=None):
    m=D.meshes.new(n); m.from_pydata(v,[],f); m.materials.append(mat); m.validate(); m.shade_smooth() if smooth else m.shade_flat(); return add(n,m,loc,parent)
mesh('S3_钢面',[(.575,5.30,ST),(1.225,5.30,ST),(1.225,7.42,ST),(.575,7.42,ST)],[(0,1,2,3)],STEEL,False)

def crush(n,cnt,spot,seed,flat=False):
    r=random.Random(seed); v=[];f=[]
    ico=[(0,0,-1),(.72,-.53,-.45),(-.28,-.85,-.45),(-.89,0,-.45),(-.28,.85,-.45),(.72,.53,-.45),(.28,-.85,.45),(-.72,-.53,.45),(-.72,.53,.45),(.28,.85,.45),(.89,0,.45),(0,0,1)]
    F=[(0,1,2),(1,0,5),(0,2,3),(0,3,4),(0,4,5),(1,5,10),(2,1,6),(3,2,7),(4,3,8),(5,4,9),(1,10,6),(2,6,7),(3,7,8),(4,8,9),(5,9,10),(6,10,11),(7,6,11),(8,7,11),(9,8,11),(10,9,11)]
    from mathutils import Euler
    for _ in range(cnt):
        x,y,z,s=spot(r); e=Euler([r.uniform(0,6.3) for _ in range(3)]).to_matrix(); st=Vector((r.uniform(.6,1.3),r.uniform(.6,1.3),r.uniform(.4,.9))); b=len(v)
        for p in ico: v.append(tuple(Vector((x,y,z+s*.45))+e@Vector([p[i]*st[i]*s*r.uniform(.78,1.15) for i in range(3)])))
        f+=[tuple(b+i for i in t) for t in F]
    return mesh(n,v,f,CRUSH,False)
def edge(r):
    s=r.choice((.0015,.0025,.004,.006)); y=r.uniform(5.32,7.40); x=1.222-abs(r.gauss(0,.014)); return x,y,ST,s
def loose(r): return r.uniform(.74,1.18),r.uniform(5.8,7.0),ST,r.choice((0.001,.0015,.002,.003))
PX,PY=.720,6.605
ice.region((.130,1.36),.034,loc=(.645,6.40,ST),seed=11,size=(.006,.028),melt=.5,red=.18,edge=.05,tris=300000)
PILE=ice.heap((.088,.118),.054,loc=(PX,PY,ST),seed=5,size=(.006,.028),melt=.5,red=.08,tris=120000)
r=random.Random(3); ice.scatter([(.700+abs(r.gauss(0,.012)),r.uniform(5.95,6.85),ST) for _ in range(70)],size=(.0012,.0045),seed=4)

def film():
    g_=.0018; X,Y=np.meshgrid(np.arange(.70,1.215,g_),np.arange(5.98,6.86,g_)); n=ice.fbm(X*7.5+3,Y*5.2,seed=31,n=4)+.10*ice.noise(X*60,Y*60,0,33); f=.0010*np.sqrt(np.clip((n-.20)/.05,0,1)); ix=np.arange(X.size).reshape(X.shape); c=np.minimum.reduce([f[:-1,:-1],f[1:,:-1],f[:-1,1:],f[1:,1:]])>0
    F=np.stack([ix[:-1,:-1][c],ix[:-1,1:][c],ix[1:,1:][c],ix[1:,:-1][c]],1); u,inv=np.unique(F,return_inverse=True); V=np.stack([X.ravel()[u],Y.ravel()[u],ST+.0002+f.ravel()[u]],1); mesh('S3_水膜',V.tolist(),inv.reshape(-1,4).tolist(),WATER)
film()
def beads():
    r=random.Random(9); v=[];f=[]; C=[(r.uniform(.74,1.19),r.uniform(6.02,6.80),r.uniform(.010,.034),r.uniform(.6,1.5)) for _ in range(17)]
    for _ in range(560):
        cx,cy,sd,k=r.choice(C); s=min(.0062,max(.0005,r.lognormvariate(-6.75,.62)*k)); x,y=r.gauss(cx,sd),r.gauss(cy,sd*1.3)
        if r.random()<.06: x,y=r.uniform(.72,1.2),r.uniform(5.98,6.84)
        b=len(v); K=14; e=r.uniform(.75,1.3); p=r.uniform(0,6.3); w=r.uniform(.04,.13); fl=.62-26*s
        for j in range(5):
            a=j/4*pi/2*.985
            for i in range(K): t=i/K*2*pi; q=s*math.cos(a)*(1+w*math.sin(2*t+p)+w*.6*math.sin(3*t)); v.append((x+math.cos(t)*q*e,y+math.sin(t)*q,ST+.0002+math.sin(a)*s*fl))
        for j in range(4):
            for i in range(K): f.append((b+j*K+i,b+j*K+(i+1)%K,b+(j+1)*K+(i+1)%K,b+(j+1)*K+i))
        f.append(tuple(b+4*K+i for i in range(K)))
    mesh('S3_水珠们',v,f,WATER)
beads()
def ball(n,s,seg=12):
    import bmesh
    m=D.meshes.new(n); bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=seg,v_segments=seg//2,radius=s); bm.to_mesh(m); bm.free(); m.shade_smooth(); return m

RL=(.921,6.241,ST); his=s20.prop('glove_rubber',RL,(0,0,math.radians(53.1)))
bpy.context.view_layer.update(); HM=his.matrix_world.copy(); kid=lambda root,n: next(o for o in root.children_recursive if o.name.split('.')[0]==n)
skin=kid(his,'GLOVE_SKIN'); HT=BVHTree.FromPolygons([v.co[:] for v in skin.data.vertices],[q.vertices[:] for q in skin.data.polygons]); SM=HM@skin.matrix_basis
def top(x,y):
    h=HT.ray_cast(Vector((x,y,.1)),Vector((0,0,-1)))[0]; return h.z if h else 0
def onhis(x,y,dz=0): return HM@Vector((x,y,top(x,y)+dz))
W=s20.prop('glove_wool'); W.scale=(1,-1,1); wool=kid(W,'GLOVE_WOOL'); A1,A0=math.radians(-70.1),math.radians(-75); d=Vector((-.34,.94,0)).normalized(); tip=Vector((.1037,-.0092,0))
KB=wool.data.shape_keys.key_blocks;
def settle():
    n=len(wool.data.vertices); q=np.empty(n*3,np.float32); KB['Basis'].data.foreach_get('co',q); q=q.reshape(-1,3); g_=.004; i=((q[:,0]+.13)/g_).astype(int); j=((q[:,1]+.09)/g_).astype(int); lo=np.full((70,48),9.); hi=np.full((70,48),-9.); np.minimum.at(lo,(i,j),q[:,2]); np.maximum.at(hi,(i,j),q[:,2])
    P=lambda a,m,f: f(np.stack([np.roll(np.roll(a,u,0),v,1) for u in range(-m,m+1) for v in range(-m,m+1)]),axis=0)
    lo=P(lo,2,np.min); hi=P(hi,2,np.max); ok=lo<5; w=P(np.where(ok,1.,0),2,np.mean); lo=P(np.where(ok,lo,0),2,np.mean)/np.maximum(w,1e-6); hi=P(np.where(ok,hi,0),2,np.mean)/np.maximum(w,1e-6)
    b,t=lo[i,j],hi[i,j]; k=np.clip((t-q[:,2])/np.maximum(t-b,.003),0,1); x=np.clip((.060-q[:,0])/.03,0,1); dz=np.maximum(b-.0010,0)*k*x*x*(3-2*x); print('LOG 羊毛手套垂下',round(float(dz.max())*1000,1),'mm 最低',round(float((q[:,2]-dz).min())*1000,2))
    for kb in KB:
        c=np.empty(n*3,np.float32); kb.data.foreach_get('co',c); c=c.reshape(-1,3); c[:,2]=np.maximum(c[:,2]-dz,np.minimum(c[:,2],.0009)); y=x*x*(3-2*x); fold=.0016*np.sin(q[:,0]*150+q[:,1]*60+2*np.sin(q[:,1]*45))+.0010*np.sin(q[:,1]*210+q[:,0]*70); u=np.clip(q[:,2]/.02,0,1); c[:,2]=np.maximum(c[:,2]*(1-.46*y)+fold*u*y,np.minimum(c[:,2],.0009)); kb.data.foreach_set('co',c.ravel())
    wool.data.update()
settle(); sk=KB['lean']; co=np.empty(len(wool.data.vertices)*3,np.float32); sk.data.foreach_get('co',co); co=co.reshape(-1,3)
cb=np.empty(len(wool.data.vertices)*3,np.float32); KB['Basis'].data.foreach_get('co',cb); cb=cb.reshape(-1,3); fr_=np.where(cb[:,0]>.045)[0][::3]; iv=HM.inverted()
def bad(o,a,v,gap=.0010):
    c,q=math.cos(a),math.sin(a); P=(cb[fr_]*(1-v)+co[fr_]*v); X=np.stack([P[:,0]*c+P[:,1]*q,P[:,0]*q-P[:,1]*c,P[:,2]],1); n=0
    for x in X:
        u=iv@(Vector(x)+o); h=HT.find_nearest(u,.012)
        if h[0] is not None and (h[3]<gap or (u-h[0]).dot(h[1])<0): n+=1
    return n
base=onhis(.030,.077); c_,q_=math.cos(A1),math.sin(A1); H1=Vector((base.x,base.y,ST+.0004))-Vector((tip.x*c_-tip.y*q_,tip.x*q_+tip.y*c_,0))-d*.014
H0=H1+d*.078; her=W
g=G('S3_鱼鳞'); SCALE=g.end(g.pr(Base_Color=(.72,.78,.80,1),Roughness=.12,Metallic=.35,Coat_Weight=1.0,Thin_Film_Thickness=380.0,Thin_Film_IOR=1.45,Transmission_Weight=.35).outputs[0])
def fishscale(n,M,seed):
    r=random.Random(seed); v=[];f=[]
    for m in M:
        s=r.uniform(.0024,.0042); b=len(v); K=14; ti=Matrix.Rotation(r.uniform(0,6.3),4,'Z')@Matrix.Rotation(r.uniform(-.22,.22),4,'X')
        for j,rr in enumerate((0,.55,1)):
            for i in range(K): a=2*pi*i/K; e=1+(.10*math.cos(5*a) if math.cos(a)>.3 and j==2 else 0); v.append(tuple(Vector(m)+(ti@Vector((rr*s*e*math.cos(a),rr*s*.88*math.sin(a),.0004+.0007*(1-rr*rr))))))
        for j in range(2):
            for i in range(K): f.append((b+j*K+i,b+(j+1)*K+i,b+(j+1)*K+(i+1)%K,b+j*K+(i+1)%K))
    mesh(n,v,f,SCALE)
r=random.Random(12); fishscale('S3_鳞_台',[(r.uniform(.72,1.20),r.uniform(6.02,6.75),ST) for _ in range(30)],2)
DROP=ball('S3_滴',.0022,16); DROP.materials.append(WATER)

ks=s20.prop('key_slip'); key=kid(ks,'KEY'); slip=kid(ks,'SLIP');
for o in kid(ks,'TAG').children_recursive: o.hide_render=True
slip.location=(1.054,6.318,ST+.0003); slip.rotation_euler=(0,0,pi/2-.07); sp=kid(ks,'SLIP_PAPER'); sm=slip.matrix_basis@sp.matrix_basis; PT=BVHTree.FromPolygons([sm@v.co for v in sp.data.vertices],[q.vertices[:] for q in sp.data.polygons])
def pz(x,y):
    h=PT.ray_cast(Vector((x,y,2)),Vector((0,0,-1)))[0]; return h.z if h else ST
def under(x,y,a):
    c,q=math.cos(a),math.sin(a); return max(pz(x+u*c-w*q,y+u*q+w*c) for u in(-.030,-.018,-.006,.006,.018,.030) for w in(-.009,0,.009))
for f in [1]+list(range(296,350)):
    t=max(0,min(1,(f-298)/46)); t=1-(1-t)**2.6; x,y,a=1.080-.036*t,6.338+.112*t,pi/2-.22+.45*t; key.location=(x,y,under(x,y,a)+.0003); key.rotation_euler=(0,0,a); key.keyframe_insert('location',frame=f); key.keyframe_insert('rotation_euler',frame=f)

def coat():
    g=G('S3_黑呢'); P=g.n('TexCoord').outputs['Object']; b_=g.bump(g.math('ADD',g.noise(P,900,3,.7),g.math('MULTIPLY',g.noise(P,160,4,.6),.7)),.55,.0012)
    M=g.end(g.pr(Base_Color=g.mixc(g.rng(g.noise(P,420,4,.7),.40,.66),(.0075,.0078,.0088,1),(.026,.027,.031,1)),Roughness=.95,Sheen_Weight=.55,Sheen_Roughness=.45,Sheen_Tint=(.62,.68,.80,1),Normal=b_).outputs[0])
    q=.004; nx,ny=int(.42/q),int(.62/q); v=[];f=[]
    for j in range(ny+1):
        for i in range(nx+1):
            u,w=i*q,j*q; x=.868+u+.010*mn.noise(Vector((w*9,1,0)))*(1-min(1,u/.1)); e=6.545-.050*min(1,u/.16)+.012*math.sin(u*17+.6)+.006*mn.noise(Vector((u*22,7,0))); y=e+w
            k=min(1,min(w,u*1.2)/.13); k=k*k*(3-2*k); fo=.5+.5*math.sin(w*46+u*13+2.2*mn.noise(Vector((u*6,w*6,3)))); z=.0045+k*(.010+.022*fo*fo+.012*mn.noise(Vector((u*8,w*8,9))))+.0022*mn.noise(Vector((u*30,w*30,5)))*min(1,w/.02+.2)
            over=x-1.232
            if over>0: x=1.232+.010*(1-math.exp(-over/.01))+.004*math.sin(y*60); z-=over*.96
            v.append((x,y,ST+max(z,.0032) if over<=0 else ST+z))
    for j in range(ny):
        for i in range(nx): a=j*(nx+1)+i; f.append((a,a+1,a+nx+2,a+nx+1))
    o=mesh('S3_大衣角',v,f,M); m=o.modifiers.new('厚','SOLIDIFY'); m.thickness=.0052; m.offset=.2; m=o.modifiers.new('滑','SUBSURF'); m.levels=m.render_levels=1
coat()

TILT=add('S3_车',None,(.9,6.36,.40))
s20.key(PILE,'location',[(f,(PX+x,PY+y,ST+z)) for f,(x,y,z) in [(1,(0,0,0)),(120,(0,.004,0)),(190,(-.003,.012,0)),(218,(-.006,.024,0)),(230,(-.030,.056,.002)),(238,(-.120,.110,.006)),(244,(-.24,.17,-.05)),(250,(-.38,.23,-.30))]]); s20.key(PILE,'rotation_euler',[(1,(0,0,0)),(238,(0,0,0)),(250,(0,0,-.1))]);
ice.hide(PILE,251)
cart=D.objects['运鱼推车']; bpy.context.view_layer.update(); T0=TILT.matrix_world.inverted()
for o in list(COL.objects)+[o for o in sc.collection.objects if o.name.startswith('ICE_') and o.type=='EMPTY']+[cart,ks,his,W]:
    if o is not TILT and o.parent is None: o.parent=TILT; o.matrix_parent_inverse=T0
def tilt(f):
    a=f-243; return 0 if a<0 else 1.25*(1-math.exp(-a/2.8))*math.exp(-a/36)*math.cos(a/17.5)
for f in list(range(241,300))+list(range(300,N+1,4)):
    a=max(0,f-243); TILT.rotation_euler=(math.radians(tilt(f)),0,0); TILT.location.z=.40-.006*(1-math.exp(-a/2.5))+.0022*math.exp(-a/7)*math.sin(a*1.1); TILT.keyframe_insert('rotation_euler',frame=f); TILT.keyframe_insert('location',frame=f)
LV={}
for f in [1]+list(range(245,292)):
    t=max(0,min(1,(f-246)/24)); q=t*t*(2.1-1.1*t); e=0 if f<270 else .0010*math.exp(-(f-270)/5)*math.sin((f-270)/2.2); W.location=H0.lerp(H1,q)+d*abs(e); W.rotation_euler=(0,0,A0+(A1-A0)*q); W.keyframe_insert('location',frame=f); W.keyframe_insert('rotation_euler',frame=f)
    if f<271:
        lo,hi=0,1.0
        if bad(W.location,W.rotation_euler.z,0)>1:
            for _ in range(7):
                m=(lo+hi)/2
                if bad(W.location,W.rotation_euler.z,m)>1: lo=m
                else: hi=m
        else: hi=0
        LV[f]=1.0 if f>=269 else max(hi,max(0,(f-259)/10)**1.5)
lv=lambda f: max([LV.get(k,0)*(1-abs(k-f)/4) for k in range(f-3,f+4)]+[LV.get(f,0)])
print('LOG lean',[(f,round(lv(f),2)) for f in range(246,271,3)],'left',bad(H1,A1,lv(270)))
for f in [1]+list(range(245,271)): sk.value=lv(f) if f>1 else 0; sk.keyframe_insert('value',frame=f)
for f,v in((1,.0),(306,.0),(330,.45),(390,.85),(N,1.0)): wool['湿']=v; wool.keyframe_insert('["湿"]',frame=f)

iv=HM.inverted(); c_,q_=math.cos(A1),math.sin(A1); tw=iv@(H1+Vector((tip.x*c_-tip.y*q_,tip.x*q_+tip.y*c_,.012))); e0=Vector((tw.x,.074,0)); a0=Vector((.045,.040,0)); path=[a0.lerp(e0,k/6)+Vector((.003*math.sin(k*1.7),0,0))*(k<6) for k in range(7)]
dr=add('S3_淌水',DROP,(0,0,0),his)
for f in [1]+list(range(273,311)):
    t=max(0,min(1,(f-274)/32))**1.5; q=t*6; i=min(int(q),5); u=path[i].lerp(path[i+1],q-i); s20.key(dr,'location',[(f,(u.x,u.y,top(u.x,u.y)+.0012))])
s20.key(dr,'scale',[(1,(.2,.2,.1)),(230,(1.1,1.1,.7)),(274,(1.2,1.2,.75)),(290,(.95,1.5,.7)),(304,(1.1,1.2,.8)),(312,(0,0,0))])

def area(n,loc,look,e,col,sx,sy=None,cam=False):
    l=D.lights.new(n,'AREA'); l.energy=e; l.color=col; l.size=sx
    if sy: l.shape='RECTANGLE'; l.size_y=sy
    o=add(n,l,loc); o.rotation_euler=(Vector(look)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=cam; return o
def tint(m,c,rough=None):
    nt=m.node_tree
    for n in [n for n in nt.nodes if n.type.startswith('BSDF')]:
        i=n.inputs.get('Base Color') or n.inputs.get('Color')
        if i is None: continue
        if i.is_linked: x=nt.nodes.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; nt.links.new(i.links[0].from_socket,x.inputs[6]); x.inputs[7].default_value=(*c,1); nt.links.new(x.outputs[2],i)
        else: i.default_value=(*[a*b for a,b in zip(i.default_value[:3],c)],1)
        if rough is not None and 'Roughness' in n.inputs:
            q=n.inputs['Roughness']
            if q.is_linked: nt.links.remove(q.links[0])
            q.default_value=rough
for m in D.materials:
    k=m.name.split('.')[0]
    if k in('KEY_寄存单','KEY_寄存单背','KEY_纸边'): tint(m,(.60,.60,.62))
    if k in('wool_yarn','wool_darning'): tint(m,(.50,.58,.72))
    if k=='wool_hair': tint(m,(1.5,1.7,2.0))
for o in [cart]:
    for sl in o.material_slots:
        if sl.material: sl.material=sl.material.copy(); tint(sl.material,(.13,.135,.145),.38)
sw=add('S3_灯摆',None,(.42,5.12,1.95)); warm=area('S3_暖灯',(0,0,0),(.51,1.24,-.43),1,(1,.62,.32),.12); warm.data.spread=math.radians(60); warm.parent=sw; warm.location=(0,0,-.75); s20.key(warm.data,'energy',[(1,3.0),(200,5.5),(275,12),(380,15),(N,15)])
s20.key(sw,'rotation_euler',[(f,(math.radians(2.2*math.sin(f/17)),math.radians(1.4*math.sin(f/21+1)),0)) for f in range(1,N+1,3)])
c1=area('S3_冷轮廓',(.12,7.10,1.42),(.925,6.36,.785),16,(.62,.82,1),.16); c1.data.spread=math.radians(38); s20.key(c1.data,'energy',[(1,2.8),(250,2.6),(380,1.0),(N,.6)])
g=G('S3_灯泡'); BULB=g.end(g.pr(Base_Color=(1,.7,.4,1),Emission_Color=(1,.56,.22,1),Emission_Strength=16.).outputs[0]); g=G('S3_电线'); WIRE=g.end(g.pr(Base_Color=(.01,.01,.01,1),Roughness=.5).outputs[0])
bm_=ball('S3_泡',.028,16); bm_.materials.append(BULB)
def string(x,y0,y1,z,n,seed,e):
    r=random.Random(seed); root=add('S3_灯串',None,(x,(y0+y1)/2,z+.25)); cu=D.curves.new('S3_线','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.004; sp=cu.splines.new('POLY'); sp.points.add(48); cu.materials.append(WIRE); Lh=(y1-y0)/2
    zz=lambda t: -.30+.22*(abs(math.sin(t*2.5*pi/1)))*.0-.16*(1-((t*2-1)**2))
    for i in range(49): t=i/48; sp.points[i].co=(0,-Lh+2*Lh*t,zz(t),1)
    add('S3_线',cu,(0,0,0),root)
    for i in range(n):
        t=(i+.5+r.uniform(-.12,.12))/n; o=add('S3_泡',bm_,(0,-Lh+2*Lh*t,zz(t)-.06),root)
    p=r.uniform(0,6); s20.key(root,'rotation_euler',[(f,(math.radians(.35*math.sin(f/21+p)),math.radians(5*math.sin(f/17+p)+1.6*math.sin(f/7.3)),0)) for f in range(1,N+1,3)])
string(-1.55,3.6,10.2,.83,7,3,0)
sh=area('S3_水面天光',(-.45,6.40,1.10),(.95,6.38,.76),2.2,(.66,.84,1),2.2,.28); s20.key(sh.data,'energy',[(1,.18),(250,.18),(N,.10)])
st=area('S3_断指光',(.80,5.86,.94),(.988,6.302,ST+.028),1.1,(.80,.90,1),.05); s20.key(st.data,'energy',[(1,.60),(200,.55),(N,.45)])

def fog(x,y0,y1,z0,z1,dens,seed,sp):
    g=G('S3_雾'); tc=g.n('TexCoord'); u=g.n('SeparateXYZ'); g.l(tc.outputs['Generated'],u.inputs[0]); P=geo(g).outputs['Position']; mp=g.n('Mapping'); mp.inputs['Scale'].default_value=(1,1,1.9); g.l(P,mp.inputs[0])
    mp.inputs['Location'].default_value=(seed,0,0); mp.inputs['Location'].keyframe_insert('default_value',frame=1) if False else None
    for f,v in((1,(seed,0,0)),(N,(seed,-sp*N/30,-.05*N/30))): mp.inputs['Location'].default_value=v; mp.inputs['Location'].keyframe_insert('default_value',frame=f)
    for fc in T._fc(g.nt):
        for k in fc.keyframe_points: k.interpolation='LINEAR'
    n=g.rng(g.noise(mp.outputs[0],3.2,5,.55,g.key([(1,seed),(N,seed+1.5)])),.40,.72,0,1,True); y=u.outputs[1]; z=u.outputs[2]
    a=g.math('MULTIPLY',g.math('MULTIPLY',n,g.math('MULTIPLY',g.rng(y,0,.18,0,1,True),g.rng(y,1,.82,0,1,True))),g.math('MULTIPLY',g.rng(z,0,.10,0,1,True),g.rng(z,1,.15,0,1,True)))
    d=g.n('BsdfTranslucent'); d.inputs[0].default_value=(.85,.92,1,1); e=g.n('BsdfDiffuse'); e.inputs[0].default_value=(.85,.92,1,1); ms=g.mix(.5,d.outputs[0],e.outputs[0]); m=g.end(g.mix(g.math('MULTIPLY',a,dens),g.n('BsdfTransparent').outputs[0],ms))
    o=mesh('S3_雾',[(x,y0,z0),(x,y1,z0),(x,y1,z1),(x,y0,z1)],[(0,1,2,3)],m,False); o.visible_shadow=False; o.visible_glossy=False; return o
fog(.62,5.0,8.0,.745,.95,.42,1.3,.06); fog(.40,4.4,8.6,.60,1.00,.40,4.1,.08); fog(-.5,3.6,9.5,.3,1.3,.40,7.7,.07)

T.speak('翁老板','他陪了建平一天一夜，没有让建平一个人待着。',start=24,dur=126,loc=(0,0,0)).leave(160)
T.speak('翁老板','你跟他女儿说，送给他用。',start=172,dur=60,loc=(0,0,0)).leave(245)
T.speak('Rosalie','他外甥回家的机票，所有的费用，全都由我们家来出。',en="His nephew's flight home, the papers, all of it, that's on us.",start=318,dur=123,loc=(0,0,0)).leave(446)

cam=s20.camera(lens=60,fstop=4.5)
def orb(f,lk,d,az,el,lens):
    a,e=math.radians(az),math.radians(el); L=Vector(lk); p=L+d*Vector((math.cos(e)*math.cos(a),math.cos(e)*math.sin(a),math.sin(e))); return (f,tuple(p),lk,lens,None)
m=lambda y: 12.72-y
K=[orb(1,(.992,6.302,ST+.016),.25,31,33,60),orb(70,(.990,6.312,ST+.016),.30,28,29,60),orb(150,(.965,6.343,ST+.020),.47,20,21,60),orb(215,(.968,6.370,ST+.018),.60,13,15,60),orb(272,(.972,6.368,ST+.014),.585,6,14.5,60),orb(330,(.995,6.376,ST+.006),.56,-1,16,60),orb(400,(1.005,6.376,ST+.004),.545,-8,18.5,60),orb(N,(1.005,6.374,ST+.002),.525,-13,19.5,60)]
s20.fly(cam,K,N,shake=.0012,rot=.04,seed=23)
for o in D.objects:
    if o.name.startswith('S16_'): o.hide_render=True
fz=lambda x,y,dz=0: tuple(onhis(x,y,dz))
look.camera(cam,focus=[(1,fz(.079,-.033)),(80,fz(.079,-.033)),(160,fz(.029,.066)),(330,fz(.029,.066)),(400,(1.042,6.43,ST+.004)),(N,(1.042,6.43,ST+.004))],fstop=8,frames=(1,N))
T.finish(cam)
