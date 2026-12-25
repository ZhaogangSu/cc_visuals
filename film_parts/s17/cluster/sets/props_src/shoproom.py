"""render script"""
import bpy,bmesh,sys,math,random,os; import numpy as np
from mathutils import Vector,Matrix,Euler,Quaternion
TEX,MOD,COAT,OUT=sys.argv[sys.argv.index('--')+1:][:4]; D=bpy.data; s=bpy.context.scene; O=D.objects; PI=math.pi; R=random.Random(20); NR=np.random.default_rng(20); bpy.context.view_layer.update()
def coll(n):
    c=D.collections.get(n) or D.collections.new(n)
    if n not in {x.name for x in s.collection.children_recursive}: s.collection.children.link(c)
    return c
ROOM=coll('ROOM'); RIGHT=coll('ROOM_RIGHT'); BACK=coll('ROOM_BACK')

for n in('外景_街面','外景_楼','外景_面包店','外景_鱼档','外景_街上物件','外景_雪花','灯_路灯','灯_面包店','灯_鱼档','灯_远处','店内_春天','灯_春天'):
    if n in D.collections:
        for o in list(D.collections[n].all_objects): O.remove(o)
O['灯_招牌_寿品店'].data.energy=0
for n in('灯_招牌_面包店','手电'):
    if n in O: O.remove(O[n])
for o in list(D.collections['外景_门脸'].objects):
    if o.name.startswith(('招牌_','雪条')): O.remove(o)
    elif o.name=='门脸墙': o.data.materials.clear(); o.data.materials.append(D.materials['里间水泥地'])

def mesh(name,V,F,m=None,uv=None,smooth=True,c=ROOM,loc=None,rot=None):
    me=D.meshes.new(name); me.from_pydata([tuple(map(float,v)) for v in V],[],F); me.update()
    for x in(m if isinstance(m,(list,tuple)) else [m] if m else []): me.materials.append(x)
    if uv is not None: me.uv_layers.new(name='UVMap').data.foreach_set('uv',np.asarray(uv,'f').ravel())
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(F))
    o=O.new(name,me); c.objects.link(o)
    if loc: o.location=loc
    if rot: o.rotation_euler=rot
    return o
def vn(P,seed=0,oct=4,g=.5):
    """render script"""
    P=np.asarray(P,'f8'); out=np.zeros(len(P)); a=1; t=0
    for k in range(oct):
        q=P*2**k+17.3*k+seed*3.7; i=np.floor(q).astype(np.int64); f=q-i; f=f*f*(3-2*f); v=0
        for d in range(8):
            o=np.array([d&1,d>>1&1,d>>2&1]); j=i+o; h=(j[:,0]*374761393+j[:,1]*668265263+j[:,2]*2147483647+seed*1274126177)&0xffffffff; h=((h^(h>>13))*1274126177)&0xffffffff; h=(h^(h>>16))/4294967295.; v=v+np.prod(np.where(o,f,1-f),1)*h
        out+=a*(v*2-1); t+=a; a*=g
    return out/t*1.6
def raw_tubes(paths,r,n=5):
    V=[];F=[]
    for P in paths:
        P=np.asarray(P,'f8'); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-9; u=np.cross(T[0],[.31,.2,.9]); u/=np.linalg.norm(u); b=len(V)
        for p,t in zip(P,T): u=u-t*(u@t); u/=np.linalg.norm(u); v=np.cross(t,u); V+=[p+r*(math.cos(a)*u+math.sin(a)*v) for a in np.linspace(0,2*PI,n+1)[:-1]]
        F+=[(b+i*n+j,b+i*n+(j+1)%n,b+(i+1)*n+(j+1)%n,b+(i+1)*n+j) for i in range(len(P)-1) for j in range(n)]
    return V,F
def tube(name,pts,r,m,n=8,c=ROOM,caps=True):
    P=np.asarray(pts,'f8'); rr=np.broadcast_to(r,len(P)); V,F=raw_tubes([P],1.,n); V=np.array(V); C=np.repeat(P,n,0); V=C+(V-C)*np.repeat(rr,n)[:,None]
    if caps: F=F+[tuple(range(n))[::-1],tuple((len(P)-1)*n+j for j in range(n))]
    return mesh(name,V,F,m,c=c)
def lathe(name,prof,m,n=48,c=ROOM):
    V=[(r*math.cos(a),r*math.sin(a),z) for r,z in prof for a in np.linspace(0,2*PI,n+1)[:-1]]; F=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(prof)-1) for j in range(n)]; return mesh(name,V,F,m,c=c)
def box(name,lo,hi,m,c=ROOM,bev=.002):
    x,y,z=zip(lo,hi); V=[(x[i&1],y[i>>1&1],z[i>>2]) for i in range(8)]; o=mesh(name,V,[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)],m,smooth=False,c=c)
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=2
    return o
def img(f,data=False):
    i=D.images.load(f'{TEX}/{f}',check_existing=True)
    if data: i.colorspace_settings.name='Non-Color'
    return i
class M:
    """render script"""
    def __init__(s,name,col=(.5,.5,.5),rough=.6,metal=0,**k):
        s.m=D.materials.new(name); s.m.use_nodes=True; s.nt=s.m.node_tree; s.p=next(n for n in s.nt.nodes if n.type=='BSDF_PRINCIPLED'); s.i=s.p.inputs; s.i['Base Color'].default_value=(*col,1); s.i['Roughness'].default_value=rough; s.i['Metallic'].default_value=metal
        for a,b in k.items(): s.i[a.replace('_',' ')].default_value=b
    def n(s,t,**k):
        q=s.nt.nodes.new('ShaderNode'+t)
        for a,b in k.items(): setattr(q,a,b)
        return q
    def l(s,a,b): s.nt.links.new(a,b)
    def noise(s,sc,det=5,stretch=None):
        q=s.n('TexNoise'); q.inputs['Scale'].default_value=sc; q.inputs['Detail'].default_value=det; v=s.n('TexCoord').outputs['Object']
        if stretch: mp=s.n('Mapping'); mp.inputs['Scale'].default_value=stretch; s.l(v,mp.inputs[0]); v=mp.outputs[0]
        s.l(v,q.inputs['Vector']); return q.outputs[0]
    def ramp(s,x,a,b,c=0.,d=1.):
        q=s.n('MapRange'); q.interpolation_type='SMOOTHSTEP'; s.l(x,q.inputs[0])
        for i,v in enumerate((a,b,c,d)): q.inputs[i+1].default_value=v
        return q.outputs[0]
    def mix(s,f,a,b):
        q=s.n('Mix',data_type='RGBA')
        for i,v in((0,f),(6,a),(7,b)):
            if hasattr(v,'links'): s.l(v,q.inputs[i])
            else: q.inputs[i].default_value=v if i==0 else (*v,1)
        return q.outputs[2]
    def bump(s,h,dist,k=1.):
        b=s.n('Bump'); b.inputs['Distance'].default_value=dist; b.inputs['Strength'].default_value=k; s.l(h,b.inputs['Height']); s.l(b.outputs[0],s.i['Normal'])
    def up(s): q=s.n('SeparateXYZ'); s.l(s.n('NewGeometry').outputs['Normal'],q.inputs[0]); return q.outputs[2]
def pbr(name,f,strength=1.):
    m=M(name); uv=m.n('UVMap',uv_map='UVMap').outputs[0]
    for k,sock in(('col','Base Color'),('rgh','Roughness')): t=m.n('TexImage'); t.image=img(f'{f}_{k}.jpg',k=='rgh'); t.extension='EXTEND'; m.l(uv,t.inputs[0]); m.l(t.outputs[0],m.i[sock])
    t=m.n('TexImage'); t.image=img(f'{f}_nor.jpg',True); t.extension='EXTEND'; m.l(uv,t.inputs[0]); q=m.n('NormalMap',uv_map='UVMap'); q.inputs['Strength'].default_value=strength; m.l(t.outputs[0],q.inputs['Color']); m.l(q.outputs[0],m.i['Normal']); return m.m
def cent(o): return sum((o.matrix_world@Vector(c) for c in o.bound_box),Vector())/8

def panel(name,org,eu,wd,ht,mat,step=.05,amp=.0032,seed=0,crop=None,out=.002):
    """render script"""
    eu=np.array(eu,'f8'); up=np.array((0,1.,0)) if '地' in name else np.array((0,0,1.)); nrm=np.cross(eu,up); u0,v0,u1,v1=crop or(0,0,wd,ht); nu,nv=max(2,int((u1-u0)/step)),max(2,int((v1-v0)/step)); U,V_=np.meshgrid(np.linspace(u0,u1,nu+1),np.linspace(v0,v1,nv+1)); u,v=U.ravel(),V_.ravel()
    P=np.array(org,'f8')+u[:,None]*eu+v[:,None]*up; n_=vn(np.stack([u*1.7,v*1.7,u*0+seed],1),seed,4); e=np.minimum.reduce([u-u0,u1-u,v-v0,v1-v]).clip(0,.05)/.05; P+=nrm*(out+amp*(1+n_*.9)*e)[:,None]
    F=[(j*(nu+1)+i,j*(nu+1)+i+1,(j+1)*(nu+1)+i+1,(j+1)*(nu+1)+i) for j in range(nv) for i in range(nu)]; uv=[(u[k]/wd,v[k]/ht) for f in F for k in f]; o=O[name]; old=o.data; me=D.meshes.new(name+'_面'); a=o.matrix_world.copy()
    b=len(P); V=[tuple(p) for p in P]+[tuple(a@v.co-Vector((0,0,.007*('地' in name)))) for v in old.vertices]; F2=F+[tuple(b+i for i in p.vertices) for p in old.polygons]
    me.from_pydata(V,[],F2); me.materials.append(mat); me.uv_layers.new(name='UVMap').data.foreach_set('uv',np.array(uv+[(.5,.5)]*sum(len(p.vertices) for p in old.polygons),'f').ravel()); me.polygons.foreach_set('use_smooth',[i<len(F) for i in range(len(F2))]); o.data=me; o.matrix_world=Matrix(); return o
W={k:pbr('墙_'+k,k) for k in('left','right','back','part','front','frontp')}; FB,FF=pbr('地_里间','floorb'),pbr('地_前店','floorf')
panel('里左墙',(-1.88,6.27,0),(0,1,0),5.33,2.78,W['left'],seed=1); panel('里右墙',(1.88,11.6,0),(0,-1,0),5.33,2.78,W['right'],seed=2)
for n,cr in(('后墙下',(0,0,3.76,1.72)),('后墙上',(0,2.3,3.76,2.78)),('后墙左',(0,1.72,.63,2.3)),('后墙右',(1.53,1.72,3.76,2.3))): panel(n,(-1.88,11.6,0),(1,0,0),3.76,2.78,W['back'],seed=3,crop=cr)
def back_of(name,cr): q=O.new(name+'_背',D.meshes.new('t')); ROOM.objects.link(q); panel(name+'_背',(1.88,6.34,0),(-1,0,0),3.76,2.78,W['part'],step=.035,seed=4,crop=cr)
for n,cf,cb in(('隔墙左',(0,0,2.0,2.95),(1.76,0,3.76,2.78)),('隔墙右',(3.3,0,3.76,2.95),(0,0,.46,2.78)),('隔墙上',(2.0,2.15,3.3,2.95),(.46,2.15,1.76,2.78))): panel(n,(-1.88,6.2,0),(1,0,0),3.76,2.95,W['frontp'],seed=5,crop=cf); back_of(n,cb)
panel('左墙',(-1.88,.25,0),(0,1,0),6.02,2.95,W['front'],step=.06,seed=6); panel('右墙',(1.88,6.27,0),(0,-1,0),6.02,2.95,W['front'],step=.06,seed=7)
panel('里间地',(-1.88,6.27,0),(1,0,0),3.76,5.33,FB,step=.045,amp=.0025,seed=8,out=-.0035); panel('前店地',(-1.88,.23,0),(1,0,0),3.76,6.04,FF,step=.05,amp=.0015,seed=9,out=-.0015)

J=pbr('门框_旧漆','jamb')
def jamb(name,a,b,sec,seed):
    a,b=Vector(a),Vector(b); L=(b-a).length; t=(b-a)/L; dy=Vector((0,1,0)); dx=dy.cross(t); w,d=sec; r=.005; C=[]
    for sx,sy,a0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for k in range(4): q=math.radians(a0+k*30); C.append((sx*(w/2-r)+r*math.cos(q),sy*(d/2-r)+r*math.sin(q)))
    n=len(C); per=[0]
    for i in range(n): per.append(per[-1]+math.dist(C[i],C[(i+1)%n]))
    m=int(L/.01); nn=vn(np.array([(C[j][0]*30,C[j][1]*30,i*.14) for i in range(m+1) for j in range(n)]),seed,3); V=[];F=[];uv=[]
    for i in range(m+1):
        for j in range(n): k=nn[i*n+j]; e=1-max(0,abs(k)-.45)*.05 if j%4 in(1,2) else 1; V.append(a+t*(L*i/m)+dx*(C[j][0]*e+.003*math.sin(i/m*PI*1.3+seed))+dy*(C[j][1]*e))
    for i in range(m):
        for j in range(n): F.append((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j)); u0,u1=per[j]/per[-1],per[j+1]/per[-1]; z0,z1=i/m*L/2.2,(i+1)/m*L/2.2; uv+=[(u0,z0),(u1,z0),(u1,z1),(u0,z1)]
    o=O[name]; c=o.users_collection[0]; O.remove(o); mesh(name,V,F,J,uv=uv,c=c)
jamb('里间门框',(.095,6.27,0),(.095,6.27,2.22),(.09,.185),1); jamb('里间门框.001',(1.445,6.27,0),(1.445,6.27,2.22),(.09,.185),2); jamb('里间门框.002',(.14,6.27,2.175),(1.40,6.27,2.175),(.09,.18),3)

m=M('角钢_旧漆',(.12,.135,.13),.55); a=m.noise(9,8); b=m.noise(70,6); r=m.ramp(a,.56,.66); c=m.mix(m.ramp(b,.3,.7),(.105,.125,.118),(.16,.175,.165)); m.l(m.mix(r,c,m.mix(m.ramp(b,.35,.65),(.11,.045,.018),(.20,.085,.030))),m.i['Base Color']); m.l(m.ramp(r,0,1,.48,.88),m.i['Roughness']); m.bump(b,.0006,.6); STEEL=m.m; D.materials['货架角钢'].user_remap(STEEL); D.materials.remove(D.materials['货架角钢']); STEEL.name='货架角钢'
def m_wood(name,c0,c1,rough=.7,sc=(1,18,18)):
    m=M(name,c0,rough); g=m.noise(6,8,sc); f=m.noise(40); c=m.mix(m.ramp(g,.3,.7),c0,c1); m.l(m.mix(m.ramp(f,.60,.75,0,.6),c,tuple(x*.35 for x in c0)),m.i['Base Color']); m.bump(g,.0012,.6); return m.m
POLE=m_wood('抬杠杉木',(.26,.155,.075),(.38,.25,.135),.55,(16,1.2,16))
m=M('旧红布',(.4,.018,.014),.95); m.i['Sheen Weight'].default_value=.35; m.i['Sheen Roughness'].default_value=.6; a=m.noise(7,6); b=m.noise(60); c=m.mix(m.ramp(a,.35,.68),(.40,.018,.014),(.25,.012,.012)); c=m.mix(m.ramp(m.up(),.35,1.,0,.25),c,(.30,.22,.17)); m.l(c,m.i['Base Color']); w=[]
for d in('X','Y'): q=m.n('TexWave',bands_direction=d); q.inputs['Scale'].default_value=140; q.inputs['Distortion'].default_value=.6; m.l(m.n('UVMap',uv_map='UVMap').outputs[0],q.inputs[0]); w.append(q.outputs[1])
x=m.n('Math',operation='MULTIPLY'); m.l(w[0],x.inputs[0]); m.l(w[1],x.inputs[1]); y=m.n('Math',operation='ADD'); m.l(x.outputs[0],y.inputs[0]); m.l(b,y.inputs[1]); m.bump(y.outputs[0],.0004,.8); RED=m.m
m=M('粗麻绳',(.40,.29,.165),.95,0,Sheen_Weight=.4); a=m.noise(220,4); m.l(m.mix(m.ramp(a,.3,.7),(.27,.185,.095),(.52,.40,.24)),m.i['Base Color']); m.bump(a,.0008,.8); HEMP=m.m
m=M('旧白铁',(.33,.34,.34),.5,.85); a=m.noise(14,7); m.l(m.mix(m.ramp(a,.55,.70),(.33,.34,.34),(.12,.055,.025)),m.i['Base Color']); m.l(m.ramp(a,.4,.7,.36,.9),m.i['Roughness']); m.l(m.ramp(a,.55,.7,.85,.05),m.i['Metallic']); ZINC=m.m
PVC=M('旧电线皮',(.42,.38,.29),.55).m; BLK=M('黑胶',(.022,.021,.020),.5).m

posts=[o for o in O if o.name.startswith('货架_柱')]
for o in posts:
    b=[o.matrix_world@v.co for v in o.data.vertices]; x0,x1=min(v.x for v in b),max(v.x for v in b); y0,y1=min(v.y for v in b),max(v.y for v in b); H=max(v.z for v in b); near=abs((x0+x1)/2)<1.7; t=.0022; V=[];F=[];mi=[]
    sx=-1 if (x1+x0)/2>0 else 1; sx=sx if not near else -sx; cx=x0 if sx>0 else x1; w=x1-x0; q=lambda a,b_,c:(cx+sx*a,y0+b_,c); prof=[(0,0),(w,0),(w,t),(t,t),(t,w),(0,w)]; n=len(prof); K=14
    for i in range(K+1): V+=[q(a+.0015*math.sin(i*2.1+x0*9)*(a>.01),b_,H*i/K) for a,b_ in prof]
    F+=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(K) for j in range(n)]; mi+=[0]*len(F)
    for k in range(int(H/.05)):
        z=.02+k*.05; a0=w*.5; pts=[(a0-.005,z),(a0+.005,z),(a0+.005,z+.028),(a0-.005,z+.028)]
        for f in((lambda a,c:q(a,-.0004,c)),(lambda a,c:q(-.0004,a,c)),(lambda a,c:q(a,t+.0004,c)),(lambda a,c:q(t+.0004,a,c))): B=len(V); V+=[f(a,c) for a,c in pts]; F.append((B,B+1,B+2,B+3)); mi.append(1)
    me=D.meshes.new(o.name); me.from_pydata(V,[],F); me.materials.append(STEEL); me.materials.append(BLK); me.polygons.foreach_set('material_index',mi); o.data=me; o.matrix_world=Matrix()
bpy.context.view_layer.update(); LV={}
def ys_of(right,back): return sorted({round(cent(o).y,2) for o in posts if (cent(o).x>0)==right and (cent(o).y>6.4)==back})
for o in [o for o in O if o.name.startswith(('货架_板','货架_边'))]:
    b=[o.matrix_world@v.co for v in o.data.vertices]; lo=[min(v[i] for v in b) for i in range(3)]; hi=[max(v[i] for v in b) for i in range(3)]; Y=ys_of(lo[0]>0,lo[1]>6.4); r=random.Random(round(hi[2]*100)+int(lo[0]>0)); A=[r.uniform(.006,.021) for _ in Y]
    def sag(y,Y=Y,A=A):
        for k in range(len(Y)-1):
            if Y[k]<=y<=Y[k+1]: u=(y-Y[k])/(Y[k+1]-Y[k])*2-1; return A[k]*(1-u*u)
        return 0
    n=int((hi[1]-lo[1])/.05); V=[]
    for i in range(n+1): y=lo[1]+(hi[1]-lo[1])*i/n; q=sag(y); V+=[(x,y,z-q) for x,z in((lo[0],lo[2]),(hi[0],lo[2]),(hi[0],hi[2]),(lo[0],hi[2]))]
    F=[(4*i+j,4*i+(j+1)%4,4*i+4+(j+1)%4,4*i+4+j) for i in range(n) for j in range(4)]+[(0,3,2,1),(4*n,4*n+1,4*n+2,4*n+3)]
    me=D.meshes.new(o.name); me.from_pydata(V,[],[f[::-1] for f in F]); [me.materials.append(m) for m in o.data.materials]; o.data=me; o.matrix_world=Matrix()
    if '板' in o.name: LV.setdefault((lo[0]>0,lo[1]>6.4),[]).append((hi[2],lo,hi,sag))
bpy.context.view_layer.update(); on={}
for v in LV.values(): v.sort(key=lambda t:t[0])
for o in list(D.collections['店内_货架'].objects):
    if o.name.startswith('货架_') or o.parent: continue
    c=cent(o); k=(c.x>0,c.y>6.4); L=LV.get(k); z0=min((o.matrix_world@Vector(v)).z for v in o.bound_box); u=[l for l in L or [] if l[0]<=z0+.02]
    if u: o.location.z-=u[-1][3](c.y); on.setdefault((*k,len(u)-1),[]).append(o)

WORN=set()
def worn_card(m):
    if not m or m.name in WORN: return
    WORN.add(m.name); nt=m.node_tree; p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); N=nt.nodes.new; L=nt.links.new; a=N('ShaderNodeAttribute'); a.attribute_name='wear'; z=N('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=55; z.inputs['Detail'].default_value=6; tc=N('ShaderNodeTexCoord'); L(tc.outputs['Object'],z.inputs[0])
    ad=N('ShaderNodeMath'); ad.operation='MULTIPLY_ADD'; L(z.outputs[0],ad.inputs[0]); ad.inputs[1].default_value=1.1; L(a.outputs['Fac'],ad.inputs[2]); mr=N('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHSTEP'; L(ad.outputs[0],mr.inputs[0]); mr.inputs[1].default_value=1.12; mr.inputs[2].default_value=1.42; mr.inputs[4].default_value=.75
    b=p.inputs['Base Color']; mx=N('ShaderNodeMix'); mx.data_type='RGBA'; L(mr.outputs[0],mx.inputs[0]); mx.inputs[7].default_value=(.30,.20,.115,1)
    if b.is_linked: L(b.links[0].from_socket,mx.inputs[6])
    else: mx.inputs[6].default_value=b.default_value
    L(mx.outputs[2],b); w=N('ShaderNodeTexWave'); uvn=N('ShaderNodeUVMap'); uvn.uv_map='UVMap'; w.inputs['Scale'].default_value=26; w.inputs['Distortion'].default_value=.4; L(uvn.outputs[0],w.inputs[0]); bp=N('ShaderNodeBump'); bp.inputs['Distance'].default_value=.0006; bp.inputs['Strength'].default_value=.35; L(w.outputs[1],bp.inputs['Height']); q=p.inputs['Normal']
    if q.is_linked: L(q.links[0].from_socket,bp.inputs['Normal'])
    L(bp.outputs[0],q); p.inputs['Roughness'].default_value=max(p.inputs['Roughness'].default_value,.75)
def crush(me,seed,hard=1.,cuts=11):
    r=random.Random(seed); new=me.copy(); new.name=me.name+'_压%d'%seed; bm=bmesh.new(); bm.from_mesh(new); bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=cuts,use_grid_fill=True); P=np.array([v.co for v in bm.verts]); lo,hi=P.min(0),P.max(0); c=(lo+hi)/2; h=np.maximum((hi-lo)/2,1e-4); Q=(P-c)/h
    de=np.sort(h-np.abs(P-c),axis=1); wear=np.exp(-de[:,1]/.006)*.55+np.exp(-de[:,2]/.02)*.5; D_=np.zeros_like(P); nz=np.stack([vn(P*9,seed+i,3) for i in range(3)],1)
    for a in range(3):
        o=[i for i in range(3) if i!=a]; f=(1-Q[:,o[0]]**2)*(1-Q[:,o[1]]**2)
        for sg in(-1,1): D_[:,a]+=sg*(np.abs(Q[:,a]-sg)<1e-4)*f*r.uniform(-.012,.009)*hard*(1.3 if a==2 and sg>0 else 1)
    for sx in(-1,1):
        for sy in(-1,1):
            for sz in(-1,1):
                if r.random()<(.75 if sz>0 else .4): cn=c+h*np.array([sx,sy,sz]); d=np.linalg.norm(P-cn,axis=1); a=r.uniform(.008,.034)*hard; f=np.exp(-(d/r.uniform(.03,.07))**2); D_+=(c-cn)/np.linalg.norm(c-cn)*(a*f)[:,None]*(1+.6*nz); wear+=f*a*18
    if r.random()<.6: z0=r.uniform(-.3,.6); f=np.exp(-((Q[:,2]-z0-.25*nz[:,0])/.13)**2); D_[:,:2]-=np.sign(Q[:,:2])*(np.abs(Q[:,:2])>.999)*(f*.006*hard)[:,None]
    D_+=nz*.0016*hard; P=P+D_; P[:,2]=np.maximum(P[:,2],lo[2])
    for v,p in zip(bm.verts,P): v.co=p
    bm.to_mesh(new); bm.free(); new.attributes.new('wear','FLOAT','POINT').data.foreach_set('value',wear.clip(0,1.6).astype('f')); new.polygons.foreach_set('use_smooth',[True]*len(new.polygons)); new.set_sharp_from_angle(angle=.6); [worn_card(m) for m in new.materials]; return new
seen={}
for o in [o for o in O if o.name.startswith(('盒_carton','盒_box_')) and o.type=='MESH' and len(o.data.polygons)==6]:
    k=(o.data.name,R.randrange(3))
    if k not in seen: seen[k]=crush(o.data,len(seen)+1,1. if 'carton' in o.name else .55)
    o.data=seen[k]
for (rt,bk,i),L in on.items():
    for o in L:
        if o.name.startswith(('盒_money','盒_joss','盒_pack','盒_shirt')): o.rotation_euler.z+=R.gauss(0,.045 if bk else .02); o.location.x+=R.gauss(0,.004); o.location.y+=R.gauss(0,.004)

BKS=LV[(True,True)]; print('里间货架层',[round(l[0],2) for l in BKS])
def asset(f,loc,rz=0,sc=1.,names=None,c=ROOM):
    with D.libraries.load(f'{MOD}/{f}/{f}.blend') as(a,b): b.objects=[n for n in a.objects if names is None or n in names]
    e=O.new('件_'+f,None); c.objects.link(e); e.location=loc; e.rotation_euler.z=rz; e.scale=(sc,)*3; L=[o for o in b.objects if o and o.type=='MESH' and len(o.data.polygons)]; S=set(L)
    for o in L: c.objects.link(o); o.name='件_'+o.name; o.parent=e if o.parent not in S else o.parent; o.hide_render=False; o.hide_viewport=False
    return e
def onshelf(i,y): l=BKS[i]; return l[0]-l[3](y)
for i,(ya,yb) in((1,(8.9,10.1)),(1,(10.5,11.2)),(2,(8.2,8.95)),(2,(9.7,11.2)),(3,(8.2,9.3)),(3,(9.9,10.5))):
    for o in list(on.get((True,True,i),[])):
        try: y=cent(o).y
        except ReferenceError: continue
        if ya<y<yb: on[(True,True,i)].remove(o); O.remove(o)
CM=[k for k in seen.values() if 'carton' in k.name]
def carton(i,y,x=1.69,sc=.62,rz=0,dz=0):
    o=O.new('盒_carton_旧',R.choice(CM)); ROOM.objects.link(o); o.scale=(sc,)*3; o.rotation_euler=(0,0,PI/2*R.choice((1,3))+rz+R.gauss(0,.05)); o.location=(x+R.gauss(0,.008),y,onshelf(i,y)+dz)
for a in((1,9.10),(1,9.45),(1,9.42,1.69,.55,.1,.225),(1,9.82),(1,10.85),(2,8.4),(2,8.72,1.7,.6,-.12),(2,10.0),(2,10.36,1.68,.6,.08),(2,10.95),(3,8.45),(3,8.80),(3,9.12)):
    if a[0]<len(BKS): carton(*a)
if len(BKS)>3: asset('metal_toolbox',(1.68,10.2,onshelf(3,10.2)),PI/2+.1,.8)
asset('oil_tin',(1.66,10.62,onshelf(2,10.62)),.4); asset('oil_tin',(1.71,10.75,onshelf(2,10.75)),2.1)

def rope(path,r=.006,step=.0075,pitch=.036,n=4):
    P=np.asarray(path,'f8'); L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]); k=max(4,int(L[-1]/step)); t=np.linspace(0,L[-1],k); Q=np.stack([np.interp(t,L,P[:,i]) for i in range(3)],1); T=np.gradient(Q,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-9; U=np.zeros_like(Q); u=np.cross(T[0],[.3,.2,.9]); u/=np.linalg.norm(u)
    for i in range(k): u=u-T[i]*(u@T[i]); u/=np.linalg.norm(u); U[i]=u
    B=np.cross(T,U); return raw_tubes([Q+(np.cos(2*PI*t/pitch+a)[:,None]*U+np.sin(2*PI*t/pitch+a)[:,None]*B)*r*.55 for a in(0,2.094,4.189)],r*.56,n)
def fuzz(V,k,ln=.012):
    V=np.asarray(V); a=V[NR.integers(0,len(V),k)]; d=NR.normal(0,1,(k,3)); d/=np.linalg.norm(d,axis=1,keepdims=True); e=NR.normal(0,1,(k,3))*.00035; b=a+d*(NR.uniform(.3,1,k)*ln)[:,None]; return np.stack([a-e,a+e,b],1).reshape(-1,3),[(3*j,3*j+1,3*j+2) for j in range(k)]
def join(*L):
    V=[];F=[]
    for v,f in L: b=len(V); V+=[tuple(x) for x in v]; F+=[tuple(b+i for i in q) for q in f]
    return V,F

PC=coll('POLES')
def pole(name,L,foot,rest,seed,roll):
    r=random.Random(seed); y0,y1=.30,L-.22; ny=int((y1-y0)/.0072); nt=56; pit=.053
    core=lambda y:(.0345+.004*math.sin(y*1.1+seed))*(1-.10*y/L); bend=lambda y:(.012*math.sin(y/L*PI)*math.cos(seed),.016*math.sin(y/L*PI*1.4+seed)); ties=[.55+r.uniform(-.05,.05),L*.5+r.uniform(-.15,.1),L-.55+r.uniform(-.05,.05)]
    yy=np.linspace(y0,y1,ny+1); th=np.linspace(0,2*PI,nt+1); Y,T=np.meshgrid(yy,th,indexing='ij'); ph=Y/pit+T/(2*PI); fr=ph-np.floor(ph); base=np.array([core(y) for y in yy])[:,None]
    n1=vn(np.stack([np.cos(T)*base*22,Y*22,np.sin(T)*base*22],-1).reshape(-1,3),seed,4).reshape(Y.shape); X4=np.stack([np.cos(T-Y*9)*2.2,Y*7,np.sin(T-Y*9)*2.2],-1).reshape(-1,3); n2=vn(X4,seed+5,3).reshape(Y.shape); on_=vn(X4*.4,seed+9,2).reshape(Y.shape)
    ridge=(1-np.abs(n2))**3; cin=sum(np.exp(-((Y-t)/.045)**2) for t in ties); puff=sum(np.exp(-((np.abs(Y-t)-.075)/.035)**2) for t in ties)
    rad=base+.0045+.0030*(1-fr)*np.minimum(1,fr/.06)+.0022*n1+.0055*ridge*(.35+.65*(on_>0))*(1-.6*cin)-.004*cin+.006*puff*(1+.5*n1); bx=np.array([bend(y) for y in yy])
    V=np.stack([np.cos(T)*rad+bx[:,:1],Y,np.sin(T)*rad+bx[:,1:]],-1)[:,:-1].reshape(-1,3); F=[(i*nt+j,(i+1)*nt+j,(i+1)*nt+(j+1)%nt,i*nt+(j+1)%nt) for i in range(ny) for j in range(nt)]; uv=[q for i in range(ny) for j in range(nt) for q in((j/nt*.26,yy[i]),(j/nt*.26,yy[i+1]),((j+1)/nt*.26,yy[i+1]),((j+1)/nt*.26,yy[i]))]
    cl=mesh(name,V,F,RED,uv=uv,c=PC); n=40; q=[]; k=[0,.004,.012]+list(np.linspace(.05,L-.05,60))+[L-.012,L-.004,L]
    for y in k: e=min(1,(min(y,L-y)+.006)/.018)**.5; a=core(y)*e; b=bend(y); q+=[(a*math.cos(t)*(1+.03*math.sin(3*t+seed))+b[0],y,a*math.sin(t)*(1+.02*math.sin(5*t))+b[1]) for t in np.linspace(0,2*PI,n+1)[:-1]]
    wd=mesh(name+'_木',q,[(i*n+j,(i+1)*n+j,(i+1)*n+(j+1)%n,i*n+(j+1)%n) for i in range(len(k)-1) for j in range(n)]+[tuple(range(n)),tuple((len(k)-1)*n+j for j in range(n))[::-1]],POLE,c=PC); P=[]
    for t in ties:
        nn=9; a=np.linspace(0,2*PI*nn,nn*40); y=t-.056+.0125*a/(2*PI); b=np.array([bend(v) for v in y]); rr=np.array([core(v) for v in y])+.0125+.0012*np.sin(a*3.3); H=np.stack([np.cos(a)*rr+b[:,0],y,np.sin(a)*rr+b[:,1]],1); P.append(rope(H)); e=H[-1]; ln=r.uniform(.10,.22); tl=np.linspace(0,1,24)
        P.append(rope(np.stack([e[0]+.022*np.sin(tl*5),e[1]+(.05+ln*.5)*tl+.02*np.sin(tl*4),e[2]+.018*np.sin(tl*6)*(1-tl)],1))); kn=np.linspace(0,2*PI*2.2,60); P.append(rope(np.stack([e[0]*1.12+.016*np.cos(kn)*np.sin(kn*.5+1),e[1]-.03+.018*np.sin(kn),e[2]*1.12+.014*np.cos(kn)],1)))
    V2,F2=join(*P); ro=mesh(name+'_绳',*join((V2,F2),fuzz(V2,2600)),HEMP,c=PC)
    for o in(wd,ro): o.parent=cl
    dr=Vector(rest)-Vector(foot); cl.rotation_mode='QUATERNION'; cl.rotation_quaternion=dr.to_track_quat('Y','Z')@Quaternion((0,1,0),roll); cl.location=foot
pole('POLE_A',4.2,(-.30,10.42,.045),(-.200,8.02,1.085),3,.3); pole('POLE_B',4.2,(-.47,10.50,.045),(-.262,8.10,1.055),8,1.9)

CKC=coll('CLOCK_SET'); CK=O.new('CLOCK',None); CKC.objects.link(CK); CK.location=(-.36,6.345,1.86); CK.empty_display_size=.1
m=M('钟壳',(.055,.040,.032),.38,0,Coat_Weight=.3); a=m.noise(30,6); m.l(m.ramp(a,.3,.7,.28,.55),m.i['Roughness']); GOLD=M('钟圈铜',(.55,.40,.18),.34,1.).m
def cw(name,prof,m,n=96): o=lathe(name,prof,m,n=n,c=CKC); o.parent=CK; o.rotation_euler=(-PI/2,0,0); return o
cw('钟_壳',[(0,0),(.150,0),(.1545,.004),(.1555,.016),(.1535,.030),(.1475,.040),(.1405,.0435),(.1360,.0405),(.1345,.034),(.1345,.020)],m.m); cw('钟_铜圈',[(.1362,.0412),(.1352,.0428),(.1335,.0424),(.1325,.0400),(.1330,.036)],GOLD)
m=M('钟_盘面',(.8,.76,.64),.6); t=m.n('TexImage'); t.image=img('dial_col.jpg'); m.l(m.n('UVMap',uv_map='UVMap').outputs[0],t.inputs[0]); m.l(t.outputs[0],m.i['Base Color']); n=64; A=np.linspace(0,2*PI,n+1)[:-1]; q=mesh('钟_盘',[(-.136*math.sin(t),.0215,.136*math.cos(t)) for t in A],[tuple(range(n))[::-1]],m.m,uv=[(.5+.49*math.sin(t),.5+.49*math.cos(t)) for t in A][::-1],smooth=False,c=CKC); q.parent=CK
def hand(name,ang,pts,y,m,th=.0008): n=len(pts); V=[(-x,y+d,z) for d in(0,th) for x,z in pts]; o=mesh(name,V,[tuple(range(n)),tuple(range(n,2*n))[::-1]]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)],m,smooth=False,c=CKC); o.parent=CK; o.rotation_euler=(0,-math.radians(ang),0)
ink=M('钟针黑',(.018,.017,.017),.42).m; hr=M('秒针红',(.42,.02,.012),.45).m
hand('CLOCK_HOUR',192.5,[(-.0045,-.020),(.0045,-.020),(.0052,.040),(.0035,.078),(0,.084),(-.0035,.078),(-.0052,.040)],.0250,ink); hand('CLOCK_MIN',150,[(-.0036,-.026),(.0036,-.026),(.0036,.060),(.0018,.112),(0,.118),(-.0018,.112),(-.0036,.060)],.0268,ink); hand('CLOCK_SEC',0,[(-.0016,-.034),(.0016,-.034),(.0007,.120),(-.0007,.120)],.0290,hr); cw('钟_轴',[(.0055,.022),(.0055,.0300),(.004,.0312),(0,.0315)],GOLD,24)
g=M('钟_玻璃'); q=cw('钟_玻璃',[(.1345,.0350),(.125,.0385),(.10,.0420),(.06,.0445),(.02,.0455),(0,.0456)],g.m); q.visible_shadow=False; t=g.n('BsdfTransparent'); x=g.n('MixShader'); y=g.n('MixShader'); gg=g.n('BsdfGlossy'); gg.inputs['Roughness'].default_value=.05; f=g.n('Fresnel'); f.inputs[0].default_value=1.45; du=g.n('BsdfDiffuse'); du.inputs[0].default_value=(.35,.32,.27,1)
g.l(g.ramp(g.noise(16,7),.45,.85,.015,.12),y.inputs[0]); g.l(t.outputs[0],y.inputs[1]); g.l(du.outputs[0],y.inputs[2]); g.l(f.outputs[0],x.inputs[0]); g.l(y.outputs[0],x.inputs[1]); g.l(gg.outputs[0],x.inputs[2]); g.l(x.outputs[0],next(n for n in g.nt.nodes if n.type=='OUTPUT_MATERIAL').inputs[0]); g.nt.nodes.remove(g.p)

def run(name,pts,r=.0035,m=PVC,wob=.004,seg=.05):
    P=np.asarray(pts,'f8'); L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]); t=np.arange(0,L[-1],seg); Q=np.stack([np.interp(t,L,P[:,i]) for i in range(3)],1); w=np.stack([vn(np.stack([t*3,t*0+i,t*0],1),7+i,2) for i in range(3)],1); w[0]=w[-1]=0; flat=np.ptp(P,axis=0)<.01; w[:,flat]=np.abs(w[:,flat])*(.3 if P[0,0]<-1.8 or P[0,1]<6.36 else 1); tube(name,Q+w*wob,r,m); return Q+w*wob
Yp=6.349; q1=run('线_开关',[(1.555,Yp,1.30),(1.56,Yp,2.36),(1.20,Yp,2.43),(.2,Yp,2.41),(-.9,Yp,2.45),(-.92,Yp,2.74)]); run('线_开关2',[(1.567,Yp,1.30),(1.573,Yp,2.372),(1.20,Yp,2.443),(.2,Yp,2.424),(-.42,Yp,2.46),(-.42,Yp,2.75)],wob=.003); q3=run('线_旧花线',[(-1.80,Yp,2.62),(-1.2,Yp,2.50),(-.6,Yp,2.57),(.0,Yp,2.52),(.7,Yp,2.60),(1.7,Yp,2.55)],.0045,BLK,.006)
xl=-1.874; q4=run('线_左墙',[(xl,6.4,2.52),(xl,6.95,2.50),(xl,7.0,2.02),(xl,7.12,1.98)],wob=.002); q5=run('线_左墙2',[(xl,6.95,2.50),(xl,8.6,2.56),(xl,10.2,2.50),(xl,11.5,2.58)],.004,BLK,.012); V=[];F=[]
for q,k in((q1,0),(q3,0),(q4,1),(q5,1)):
    for p in q[3::6]: b=len(V); V+=[(p[0]+(.009*a if not k else .0045*d),p[1]+(.0045*d if not k else .009*a),p[2]+e*.004) for a in(-1,1) for d in(-1,1) for e in(-1,1)]; F+=[tuple(b+i for i in f) for f in((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3))]
mesh('线卡',V,F,STEEL,smooth=False)
for o in asset('modular_electric_cables',(1.558,6.346,1.20),PI,1.,names=['cable_lightswitch']).children: o.location=(0,0,0); print('开关',[tuple(round(c,3) for c in v) for v in o.bound_box][::6])
asset('power_box_01',(-1.80,6.86,1.42),PI/2,.8,names=['power_box_01_door','power_box_01_box']); NL=[([],[]),([],[])]
for k in range(46):
    if k<18: p=(R.uniform(-1.8,.0),6.342,R.uniform(1.3,2.3)); d=(R.gauss(0,.12),1,R.uniform(0,.35))
    elif k<36: p=(-1.878,R.uniform(6.5,11.5),R.uniform(1.2,2.3)); d=(1,R.gauss(0,.12),R.uniform(0,.35))
    else: p=(R.uniform(-1.8,1.8),11.598,R.uniform(1.,2.4)); d=(R.gauss(0,.1),-1,R.uniform(0,.3))
    d=Vector(d).normalized(); e=Vector(p)+d*R.uniform(.012,.035); h=R.uniform(.0011,.0018); w=raw_tubes([[e,e+d*.0006,e+d*.0012]],h*2.3,8); NL[k>=36]=join(NL[k>=36],raw_tubes([[p,(Vector(p)+e)/2,e]],h,6),(w[0],w[1]+[tuple(16+i for i in range(8))]))
mesh('墙钉',*NL[0],ZINC,smooth=False); mesh('后墙_钉',*NL[1],ZINC,smooth=False)
def coil(name,c,n_,rad,r,axis='y'):
    a=np.linspace(0,2*PI*n_,n_*44); w=vn(np.stack([a*.35,a*0,a*0],1),n_,3); rr=rad*(1+.09*w); X=np.cos(a)*rr*.86; Z=np.sin(a)*rr*1.12-rad; Y=.012+.022*np.abs(vn(np.stack([a*.21,a*0+3,a*0],1),n_+3,2))+.006*(a/(2*PI)); P=np.stack([c[0]+X,c[1]+Y,c[2]+Z] if axis=='y' else [c[0]+Y,c[1]+X,c[2]+Z],1); v=rope(P,r,.008,r*6); mesh(name,*join(v,fuzz(v[0],1500,.010)),HEMP)
coil('挂绳_麻',(-1.02,6.345,1.78),7,.15,.0065); coil('挂绳_麻2',(-1.876,10.55,1.95),6,.17,.0065,'x')

ST=coll('STOOL'); E0=O.new('STOOL_COAT',None); ST.objects.link(E0)
with D.libraries.load(COAT) as(a,b): b.objects=['painted_wooden_stool','COAT_LIN']
st,co=b.objects
for o in(st,co): ST.objects.link(o); o.parent=E0; [o.modifiers.remove(m) for m in list(o.modifiers)]
st.name='STOOL_凳'; me=co.data; n=len(me.vertices); pa=np.empty(n*3,'f'); me.attributes['pat'].data.foreach_get('vector',pa); pa=pa.reshape(-1,3); cv=np.empty(n*3,'f'); me.vertices.foreach_get('co',cv); cv=cv.reshape(-1,3); me.attributes.new('collar','FLOAT','POINT').data.foreach_set('value',((pa[:,1]>.90)&(np.abs(pa[:,0])<.17)).astype('f'))
g=M('军绿棉布',(.075,.085,.040),.95,0,Sheen_Weight=.25); UV=g.n('UVMap',uv_map='UVMap').outputs[0]; a1=g.noise(5,6); a2=g.noise(45,6); c=g.mix(g.ramp(a1,.32,.70),(.055,.066,.030),(.115,.122,.062)); c=g.mix(g.ramp(a2,.62,.78,0,.5),c,(.19,.18,.12)); fur=g.noise(420,3); c=g.mix(g.n('Attribute',attribute_name='collar').outputs['Fac'],c,g.mix(g.ramp(fur,.3,.7),(.030,.014,.007),(.095,.048,.022))); g.l(c,g.i['Base Color'])
sp=g.n('SeparateXYZ'); g.l(UV,sp.inputs[0]); x=g.n('Math',operation='MULTIPLY'); g.l(sp.outputs[0],x.inputs[0]); x.inputs[1].default_value=52; y=g.n('Math',operation='SINE'); g.l(x.outputs[0],y.inputs[0]); z=g.n('Math',operation='ABSOLUTE'); g.l(y.outputs[0],z.inputs[0]); ad=g.n('Math',operation='MULTIPLY_ADD'); g.l(a2,ad.inputs[0]); ad.inputs[1].default_value=.35; g.l(g.ramp(z.outputs[0],0,.35),ad.inputs[2]); b1=g.n('Bump'); b1.inputs['Distance'].default_value=.0022; b1.inputs['Strength'].default_value=.6; g.l(ad.outputs[0],b1.inputs['Height']); wv=g.n('TexWave',bands_direction='DIAGONAL'); wv.inputs['Scale'].default_value=130; g.l(UV,wv.inputs[0]); b2=g.n('Bump'); b2.inputs['Distance'].default_value=.0004; b2.inputs['Strength'].default_value=.6; g.l(wv.outputs[1],b2.inputs['Height']); g.l(b1.outputs[0],b2.inputs['Normal']); g.l(b2.outputs[0],g.i['Normal'])
me.materials.clear(); me.materials.append(g.m); so=co.modifiers.new('厚','SOLIDIFY'); so.thickness=.007; so.offset=0; sb=co.modifiers.new('滑','SUBSURF'); sb.levels=sb.render_levels=2; tx=D.textures.new('棉花','CLOUDS'); tx.noise_scale=.035; tx.noise_depth=3; dp=co.modifiers.new('皱','DISPLACE'); dp.texture=tx; dp.strength=.007; dp.mid_level=.5; me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); co.name='STOOL_棉大衣'; bt=M('棕扣子',(.055,.028,.013),.3).m; nn=np.empty(n*3,'f'); me.vertices.foreach_get('normal',nn); nn=nn.reshape(-1,3)
for sx in(-.085,.085):
    for y in(.80,.66,.52,.38): i=int(np.argmin((pa[:,0]-sx)**2+(pa[:,1]-y)**2+(pa[:,2]*9)**2)); q=lathe('扣子',[(0,.004),(.007,.0045),(.0105,.004),(.0125,.0055),(.0135,.0035),(.012,0),(0,0)],bt,24,c=ST); q.parent=E0; q.location=cv[i]+nn[i]*.0065; q.rotation_euler=Vector(nn[i]).to_track_quat('Z','Y').to_euler()
E0.location=(-.86,8.30,0); E0.rotation_euler.z=.5

MP=coll('MOP'); E1=O.new('MOP_BUCKET',None); MP.objects.link(E1); E1.location=(1.13,7.72,0); PR=[]
q=lathe('桶',[(0,.004),(.098,.004),(.102,0),(.106,.004),(.1065,.012),(.118,.10),(.1185,.104),(.1205,.106),(.1205,.110),(.1300,.200),(.1395,.262),(.1430,.266),(.1440,.270),(.1430,.274),(.1395,.273),(.1375,.266),(.1280,.200),(.1040,.012),(0,.010)],ZINC,64,c=MP); PR.append(q)
for v in q.data.vertices: a=math.atan2(v.co.y,v.co.x); k=v.co.z/.27; f=1+.016*k*math.sin(2*a+.6)-.07*math.exp(-((a-1.1)/.32)**2-((k-.62)/.2)**2); v.co.x*=f; v.co.y*=f
PR.append(mesh('脏水',[(.1235*math.cos(t),.1235*math.sin(t),.165) for t in np.linspace(0,2*PI,49)[:-1]],[tuple(range(48))],M('脏水',(.055,.050,.042),.08).m,smooth=False,c=MP)); a=np.linspace(0,PI,40); PR.append(tube('桶_提手',np.stack([.147*np.cos(a),.02+np.sin(a)*.13,.262-.06*np.sin(a)],1),.0032,ZINC,c=MP))
top=Vector((.375,.46,1.12)); bot=Vector((.02,.03,.20)); PR.append(tube('拖把杆',[tuple(bot.lerp(top,t)) for t in np.linspace(0,1,12)],.0125,m_wood('拖把杆',(.42,.29,.16),(.55,.41,.25),.5,(14,14,1)),n=20,c=MP))
m=M('拖把布条',(.20,.185,.155),.95); a=m.noise(18,6); m.l(m.mix(m.ramp(a,.35,.7),(.105,.095,.078),(.30,.28,.24)),m.i['Base Color']); m.bump(m.noise(400,2),.0008,.8); P=[]
for k in range(150):
    an=R.uniform(0,2*PI); out=R.random()<.42; r1=R.uniform(.02,.11); c0=np.array(bot)+np.array([.014*math.cos(an),.014*math.sin(an),R.uniform(-.01,.04)])
    if out: e=.1445*(1+R.uniform(0,.03)); an=R.gauss(4.0,.75); ex=np.array([math.cos(an)*e,math.sin(an)*e,.283+R.uniform(0,.014)]); dn=R.uniform(.05,.20); L=[c0,(c0*.55+ex*.45)+[0,0,.030],ex,ex*np.array([1.05,1.05,1])-[0,0,dn*.4],ex*np.array([1.045,1.045,1])-[0,0,dn]]
    else: L=[c0,c0+[r1*.5*math.cos(an),r1*.5*math.sin(an),.0],[r1*math.cos(an),r1*math.sin(an),.17],[r1*1.02*math.cos(an),r1*1.02*math.sin(an),.12]]
    L=np.array(L); t=np.linspace(0,len(L)-1,22); Q=np.stack([np.convolve(np.pad(np.interp(t,np.arange(len(L)),L[:,i]),3,'edge'),np.ones(7)/7,'valid') for i in range(3)],1); P.append(Q+np.stack([vn(np.stack([t*1.3,t*0+k,t*0+i],1),k,2) for i in range(3)],1)*.004)
PR.append(mesh('拖把头',*raw_tubes(P,.0034,6),m.m,c=MP)); PR.append(tube('拖把箍',[tuple(bot+(top-bot).normalized()*d) for d in(-.005,.0,.05,.055)],[.017,.022,.019,.014],ZINC,n=20,c=MP))
for o in PR: o.parent=E1

SH=coll('SHRINE_BACK'); bpy.context.view_layer.update(); B=Vector((-1.15,6.18,1.62)); S2=Matrix.Translation((-1.872,7.18,1.40))@Matrix.Rotation(PI/2,4,'Z')@Matrix.Scale(.72,4)@Matrix.Translation(-B); P2W=lambda p:S2@Vector(p)
EMB=M('香火_里',(.05,.01,.0),.9); EMB.i['Emission Color'].default_value=(1,.16,.02,1); EMB.i['Emission Strength'].default_value=5; LAMP=M('神龛灯_里',(.35,.02,.01),.3); LAMP.i['Emission Color'].default_value=(1,.10,.025,1); LAMP.i['Emission Strength'].default_value=3
for o in list(O):
    if o.name.startswith(('神龛底','神龛背','神龛边','神龛顶','网_贴_shrine','网_香炉','线香','网_香头','网_电烛')) and cent(o).y<6.3 and o.type=='MESH' and o.name not in('线香.001','网_香头.001','线香.002','网_香头.002'):
        q=o.copy(); q.data=o.data.copy(); SH.objects.link(q); q.name='里_'+o.name; q.parent=None; q.matrix_world=S2@o.matrix_world
        for i,m in enumerate(q.data.materials):
            if m and m.name.startswith('香火'): q.data.materials[i]=EMB.m
            if m and m.name.startswith('神龛红灯'): q.data.materials[i]=LAMP.m
tip=P2W((-1.19,6.012,1.898)); print('香头',tuple(round(x,3) for x in tip)); c0=P2W((-1.15,6.01,1.735)); L=[]
for k in range(34): a=R.uniform(0,6.28); r_=R.uniform(0,.030); p=c0+Vector((r_*math.cos(a),r_*math.sin(a),-.01)); L.append([p,p+Vector((R.gauss(0,.12),R.gauss(0,.12),1))*R.uniform(.015,.04)])
mesh('里_香脚',*raw_tubes([[a,(a+b)/2,b] for a,b in L],.0008,5),M('香脚红',(.30,.025,.02),.9).m,c=SH)

SM=coll('SMOKE'); H=1.05; nz_=230; n=10; V=[]; F=[]
for k in(0,1):
    b=len(V); V+=[((.0011+.0045*(i/nz_)**1.3+.0025*k*(i/nz_))*math.cos(2*PI*j/n)*(1 if not k else .35),(.0011+.010*(i/nz_)**1.3)*math.sin(2*PI*j/n),H*i/nz_*(1-.28*k)) for i in range(nz_+1) for j in range(n)]; F+=[(b+i*n+j,b+i*n+(j+1)%n,b+(i+1)*n+(j+1)%n,b+(i+1)*n+j) for i in range(nz_) for j in range(n)]+[tuple(b+j for j in range(n))[::-1],tuple(b+nz_*n+j for j in range(n))]
so=mesh('SMOKE_香烟',V,F,None,c=SM,loc=tuple(tip)); so.data.attributes.new('strand','FLOAT','POINT').data.foreach_set('value',np.repeat([0.,1.],(nz_+1)*n).astype('f')); mk=D.materials.new('香烟'); mk.use_nodes=True; nt=mk.node_tree; nt.nodes.clear(); N=nt.nodes.new; Lk=nt.links.new; ou=N('ShaderNodeOutputMaterial'); vs=N('ShaderNodeVolumePrincipled'); vs.inputs['Color'].default_value=(.80,.86,1,1); vs.inputs['Anisotropy'].default_value=.45; tc=N('ShaderNodeTexCoord'); sx=N('ShaderNodeSeparateXYZ'); Lk(tc.outputs['Object'],sx.inputs[0]); mr=N('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHERSTEP'; Lk(sx.outputs[2],mr.inputs[0])
for i,v in enumerate((0,H*.96,95,0)): mr.inputs[i+1].default_value=v
Lk(mr.outputs[0],vs.inputs['Density']); Lk(vs.outputs[0],ou.inputs['Volume']); so.data.materials.append(mk)
g=D.node_groups.new('香烟_飘','GeometryNodeTree'); g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry'); N=g.nodes.new; Lk=g.links.new; gi=N('NodeGroupInput'); go=N('NodeGroupOutput'); sp=N('GeometryNodeSetPosition'); Lk(gi.outputs[0],sp.inputs['Geometry']); Lk(sp.outputs[0],go.inputs[0]); sx=N('ShaderNodeSeparateXYZ'); Lk(N('GeometryNodeInputPosition').outputs[0],sx.inputs[0]); tm=N('GeometryNodeInputSceneTime'); na=N('GeometryNodeInputNamedAttribute'); na.data_type='FLOAT'; na.inputs[0].default_value='strand'
def Mt(op,a,b=None):
    q=N('ShaderNodeMath'); q.operation=op
    for i,v in enumerate((a,b)):
        if hasattr(v,'links'): Lk(v,q.inputs[i])
        elif v is not None: q.inputs[i].default_value=v
    return q.outputs[0]
z=sx.outputs[2]; cb=N('ShaderNodeCombineXYZ')
for ax,(f1,f2,sd) in enumerate(((2.6,8.5,0.),(2.2,7.3,40.))):
    s_=None
    for f,v,amp,pw in((f1,.17,.115,1.7),(f2,.21,.042,1.35)):
        q=N('ShaderNodeTexNoise'); q.noise_dimensions='2D'; q.inputs['Scale'].default_value=1; q.inputs['Detail'].default_value=1; cc=N('ShaderNodeCombineXYZ'); Lk(Mt('MULTIPLY',Mt('SUBTRACT',z,Mt('MULTIPLY',tm.outputs['Seconds'],v)),f),cc.inputs[0]); Lk(Mt('ADD',Mt('MULTIPLY',na.outputs[0],.45*(1+f*.12)),sd+f),cc.inputs[1]); Lk(cc.outputs[0],q.inputs['Vector']); a=Mt('MULTIPLY',Mt('SUBTRACT',q.outputs[0],.5),Mt('MULTIPLY',Mt('POWER',Mt('MAXIMUM',Mt('DIVIDE',z,H),0.),pw),amp*2.2)); s_=a if s_ is None else Mt('ADD',s_,a)
    Lk(s_,cb.inputs[ax])
Lk(cb.outputs[0],sp.inputs['Offset']); so.modifiers.new('飘','NODES').node_group=g

m=M('灯架_旧白漆',(.50,.48,.41),.5); c=m.mix(m.ramp(m.noise(12,7),.35,.7),(.50,.48,.40),(.36,.32,.23)); c=m.mix(m.ramp(m.noise(60),.66,.74),c,(.13,.055,.025)); m.l(m.mix(m.ramp(m.up(),.3,.9,0,.9),c,(.13,.115,.095)),m.i['Base Color']); BX=m.m; DU=M('积灰',(.16,.145,.12),1.).m
def tubemat(m):
    nt=m.node_tree; p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); N=nt.nodes.new; L=nt.links.new; tc=N('ShaderNodeTexCoord'); sx=N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'],sx.inputs[0]); ab=N('ShaderNodeMath'); ab.operation='ABSOLUTE'; L(sx.outputs[1],ab.inputs[0]); nz=N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=35; L(tc.outputs['Object'],nz.inputs[0]); ad=N('ShaderNodeMath'); ad.operation='MULTIPLY_ADD'; L(nz.outputs[0],ad.inputs[0]); ad.inputs[1].default_value=.035; L(ab.outputs[0],ad.inputs[2])
    for sock,st in(('Emission Color',((.46,(.80,1,.84)),(.525,(.62,.66,.42)),(.555,(.10,.055,.03)),(.572,(.006,.004,.004)))),('Base Color',((.46,(.62,.63,.58)),(.525,(.34,.31,.25)),(.555,(.055,.045,.04)),(.572,(.012,.011,.012))))):
        r=N('ShaderNodeValToRGB'); E=r.color_ramp.elements; E[0].position=st[0][0]; E[0].color=(*st[0][1],1); E[1].position=st[-1][0]; E[1].color=(*st[-1][1],1)
        for a,c in st[1:-1]: e=E.new(a); e.color=(*c,1)
        L(ad.outputs[0],r.inputs[0]); L(r.outputs[0],p.inputs[sock])
    p.inputs['Roughness'].default_value=.28; p.inputs['Emission Strength'].default_value=0
C_=coll('TUBE_BACK_FIX')
for n in('里1','里2'):
    base='日光灯_'+n; e=O[base]; Q=[]; tubemat(D.materials[base+'_管'])
    for o in list(e.children):
        if o.type=='MESH': O.remove(o)
    prof=[(-.022,0),(-.024,-.004),(-.024,-.030),(-.040,-.052),(-.039,-.054),(-.021,-.036),(.021,-.036),(.039,-.054),(.040,-.052),(.024,-.030),(.024,-.004),(.022,0)]; k=len(prof); ny=24; V=[(x*(1+.012*math.sin(i*1.7+z*50)),-.62+1.24*i/ny,z) for i in range(ny+1) for x,z in prof]
    Q.append(mesh(base+'_架',V,[(i*k+j,(i+1)*k+j,(i+1)*k+(j+1)%k,i*k+(j+1)%k) for i in range(ny) for j in range(k)]+[tuple(range(k)),tuple(ny*k+j for j in range(k))[::-1]],BX,smooth=False,c=C_))
    for sg in(-1,1): Q.append(box(base+'_脚',(-.011,sg*.606-.007,-.098),(.011,sg*.606+.007,-.034),BX,c=C_)); Q.append(tube(base+'_铝头',[(0,sg*y,-.079) for y in(.572,.574,.590,.599)],[.0122,.0132,.0132,.011],ZINC,n=20,c=C_)); Q.append(tube(base+'_吊链',[(0,sg*.45,0),(0,sg*.45,.02),(0,sg*.45,.16)],.0016,ZINC,n=6,c=C_))
    Q.append(tube(base+'_灯管',[(0,y,-.079) for y in np.linspace(-.588,.588,40)],.0128,D.materials[base+'_管'],n=20,c=C_)); Q.append(tube(base+'_启辉器',[(.018,.31,-.036),(.018,.31,-.060),(.018,.31,-.064)],[.0105,.0105,.008],PVC,n=16,c=C_)); m_=9; ny=90
    V=np.array([(-.0235+.047*j/m_,-.615+1.23*i/ny,0) for i in range(ny+1) for j in range(m_+1)]); V[:,2]=.0004+(.0035+.0030*vn(V*45,int(n[-1]),4))*(1-((np.arange(len(V))%(m_+1))/m_*2-1)**6); Q.append(mesh(base+'_灰',V,[(i*(m_+1)+j,i*(m_+1)+j+1,(i+1)*(m_+1)+j+1,(i+1)*(m_+1)+j) for i in range(ny) for j in range(m_)],DU,c=C_)); W_=[]
    for i in range(16): a=np.array([R.choice((-.03,.03)),R.uniform(-.6,.6),-.045]); b=a+[R.uniform(-.03,.03),R.uniform(-.12,.12),-R.uniform(.02,.07)] if i%3 else np.array([0,a[1]+R.uniform(-.05,.05),-.092]); t=np.linspace(0,1,9)[:,None]; W_.append(a*(1-t)+b*t-np.array([0,0,1])*.018*np.sin(t*PI))
    Q.append(mesh(base+'_蛛丝',*raw_tubes(W_,.00035,4),DU,c=C_))
    for q in Q: q.parent=e
    e.location.z=2.63
run('线_灯1',[(-.42,Yp,2.70),(-.42,6.6,2.755),(-.41,6.9,2.75),(-.42,7.15,2.63)],wob=.006); run('线_灯2',[(-.42,7.45,2.635),(-.1,8.2,2.755),(.6,9.3,2.75),(1.02,9.7,2.63)],wob=.01)

DB=coll('DEBRIS'); PAP=[M('碎纸_'+n,c,.9).m for n,c in(('红',(.42,.03,.02)),('黄',(.60,.42,.15)),('白',(.55,.53,.47)),('牛皮',(.33,.22,.12)))]; var=[]
for k in range(14):
    n=7; sz=R.uniform(.008,.032); asp=R.uniform(.5,1.3); V=np.array([((i/n-.5)*sz,(j/n-.5)*sz*asp,0) for i in range(n+1) for j in range(n+1)]); f=vn(V/sz*2.2,k,2); V[:,2]=(f-f.min())*sz*R.uniform(.05,.26); V[:,:2]+=np.stack([vn(V/sz*5,k+20,2),vn(V/sz*5,k+40,2)],1)*sz*.08; q=mesh('碎纸%d'%k,V,[(i*(n+1)+j,(i+1)*(n+1)+j,(i+1)*(n+1)+j+1,i*(n+1)+j+1) for i in range(n) for j in range(n)],PAP[k%4],c=DB); var.append(q.data); O.remove(q)
def floorpt():
    while 1:
        if R.random()<.6: x,y=((-1.88+abs(R.gauss(0,.35)),R.uniform(6.4,11.5)),(1.88-abs(R.gauss(0,.35)),R.uniform(6.4,11.5)),(R.uniform(-1.8,1.8),11.55-abs(R.gauss(0,.35))))[R.randrange(3)]
        else: x,y=R.gauss(.22,.8),R.gauss(8.9,1.2)
        if -1.86<x<1.86 and 6.4<y<11.55: return x,y
for k in range(170): x,y=floorpt(); q=O.new('碎纸.%03d'%k,R.choice(var)); DB.objects.link(q); q.location=(x,y,.0015); q.rotation_euler=(R.gauss(0,.06),R.gauss(0,.06),R.uniform(0,6.28))
def crumbs(name,n,size,m,pt,flat=.6):
    T4=((1,0,0),(-.5,.87,0),(-.5,-.87,0),(.05,.0,1.)); V=[];F=[]
    for k in range(n): x,y=pt(); z=R.lognormvariate(math.log(size),.55); a=R.uniform(0,6.28); c_,s_=math.cos(a),math.sin(a); b=len(V); V+=[(x+z*(p[0]*c_-p[1]*s_)*R.uniform(.6,1.3),y+z*(p[0]*s_+p[1]*c_)*R.uniform(.6,1.3),.0008+z*p[2]*flat*R.uniform(.6,1.2)) for p in T4]; F+=[(b,b+1,b+3),(b+1,b+2,b+3),(b+2,b,b+3),(b,b+2,b+1)]
    mesh(name,V,F,m,smooth=False,c=DB)
crumbs('泥屑',2600,.0016,M('泥屑',(.085,.062,.042),.95).m,lambda:(max(-1.85,min(1.85,R.gauss(.6,.55))) if R.random()<.5 else R.uniform(-1.8,1.8),R.uniform(6.4,11.5))); crumbs('墙皮渣',900,.0024,M('墙皮渣',(.42,.39,.32),.95).m,lambda:R.choice(((-1.875+abs(R.gauss(0,.06)),R.uniform(6.4,11.5)),(R.uniform(-1.85,.05),6.352+abs(R.gauss(0,.05))),(R.uniform(-1.85,1.85),11.59-abs(R.gauss(0,.05))))),.35); crumbs('锯末',2400,.0010,M('锯末',(.45,.30,.15),.95).m,lambda:(R.gauss(.22,.45),R.gauss(9.0,.85)),.8); P=[]
for k in range(26):
    c=np.array([R.choice((R.uniform(-1.85,-1.55),R.uniform(1.5,1.86))),R.uniform(6.5,11.5),.008]); t=np.linspace(0,1,10)
    for j in range(9): P.append(np.maximum(c+NR.normal(0,.007,3)+np.outer(np.sin(t*5+j),NR.normal(0,.010,3))+np.outer(np.cos(t*4),NR.normal(0,.009,3)),[-9,-9,.0006]))
mesh('灰团',*raw_tubes(P,.00028,3),DU,c=DB); P=[]
for k in range(16): x,y=floorpt(); t=np.linspace(0,1,24); L=R.uniform(.03,.14); a=R.uniform(0,6.28); w=vn(np.stack([t*3,t*0+k,t*0],1),k,2); P.append(np.stack([x+L*t*math.cos(a)-L*.3*w*math.sin(a),y+L*t*math.sin(a)+L*.3*w*math.cos(a),t*0+.0022],1))
mesh('断绳头',*join(*[rope(p,.0022,.004,.014,4) for p in P]),HEMP,c=DB)

LC=coll('LIGHTS_S20')
def light(name,kind,loc,to,size,col,grp,spot=None):
    d=D.lights.new(name,kind); d.color=col; d.energy=0
    if kind=='AREA': d.shape='RECTANGLE' if size[1] else 'DISK'; d.size=size[0]; d.size_y=size[1] or size[0]
    else: d.shadow_soft_size=size[0]
    if spot: d.spot_size=math.radians(spot[0]); d.spot_blend=spot[1]
    o=O.new(name,d); LC.objects.link(o); o.location=loc; q=(Vector(to)-Vector(loc)).normalized(); o.visible_camera=False; o['group']=grp
    if kind=='AREA' and size[1]>size[0]*3: z=-q; y=Vector((0,1,0)); y=(y-z*y.dot(z)).normalized(); o.rotation_euler=Matrix((y.cross(z),y,z)).transposed().to_euler()
    else: o.rotation_euler=q.to_track_quat('-Z','Y').to_euler()
CW=(.84,1,.88)
light('SHRINE_KEY','AREA',(-.86,7.18,1.50),(.6,7.15,1.28),(.10,0),(1,.40,.13),'SHRINE'); light('SHRINE_LAMP','POINT',tuple(P2W((-1.15,5.93,1.80))),(0,7.2,1.5),(.02,0),(1,.22,.06),'SHRINE'); light('DAWN_DOOR','AREA',(.4,-.9,1.7),(.4,5,1.7),(3.2,2.2),(.20,.43,1),'DAWN'); light('DAWN_WINDOW','AREA',(-.80,11.86,2.0),(-.6,9.5,.6),(.85,.55),(.20,.43,1),'DAWN'); light('STREET_SODIUM','AREA',(-1.4,-2.2,3.6),(.2,2.2,.9),(.5,0),(1,.45,.13),'STREET')
light('TORCH_SPOT','SPOT',(-.2,6.9,1.35),(.22,8.6,.9),(.012,0),(1,.82,.55),'TORCH',(34,.35)); light('EDGE_L','AREA',(-.72,8.95,2.02),(.20,8.95,1.1),(.09,2.3),CW,'EDGE'); light('EDGE_R','AREA',(1.12,9.35,2.02),(.25,9.2,1.05),(.09,2.0),CW,'EDGE_R'); light('DOOR_WARM','AREA',(.75,6.2,1.45),(.3,8.2,.8),(.5,.9),(1,.60,.30),'DOOR')

for o in D.collections['寿板_抬杠'].objects:
    if o.type=='MESH' and len(o.data.polygons)>3000: q=O.new('t',o.data); s.collection.objects.link(q); d=q.modifiers.new('d','DECIMATE'); d.ratio=.12; bpy.context.view_layer.update(); o.data=D.meshes.new_from_object(q.evaluated_get(bpy.context.evaluated_depsgraph_get())); O.remove(q)
bpy.context.view_layer.update()
for o in O:
    if o.type not in('MESH','CURVE','FONT') or o.name.startswith(('寿板','蓝布','刨花','里天花','里间地','里间横杆','顶水管','SMOKE')): continue
    b=[o.matrix_world@Vector(v) for v in o.bound_box]; x0=min(v.x for v in b); y0=min(v.y for v in b)
    if y0>10.95 or o.name.startswith('后墙'): BACK.objects.link(o)
    if x0>.93 and y0>6.33: RIGHT.objects.link(o)
for o in [o for o in O if o.type=='CAMERA']: O.remove(o)
s.view_settings.exposure=2.; next(n for n in s.world.node_tree.nodes if n.type=='BACKGROUND').inputs[1].default_value=.15
for _ in range(3): D.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
import tempfile; TD=tempfile.mkdtemp(); by={}
for i in list(D.images):
    if not i.size[0] or i.filepath.startswith(TEX) or max(i.size)<=1024 and i.packed_file and not i.name.startswith('Rough.jpg'): continue
    if i.name.startswith('Rough.jpg'): i.scale(512,512); i.pack(); continue
    k=os.path.basename(i.filepath);
    if k in by: i.user_remap(by[k]); D.images.remove(i); continue
    cs=i.colorspace_settings.name; by[k]=i; i.scale(512,512); i.filepath_raw=f'{TD}/{os.path.splitext(k)[0]}.jpg'; i.file_format='JPEG'; i.save(quality=88) if 'quality' in i.bl_rna.functions['save'].parameters else i.save(); i.reload(); i.colorspace_settings.name=cs
for i in D.images:
    if i.size[0] and not i.packed_file and i.filepath: i.pack()
for l in list(D.libraries): D.libraries.remove(l)
print('图',round(sum(i.packed_file.size for i in D.images if i.packed_file)/1e6,1),'MB 点',sum(len(m.vertices) for m in D.meshes),'物件',len(O),'右',len(RIGHT.objects),'后',len(BACK.objects)); print('大图',sorted(((round(i.packed_file.size/1e6,1),i.name) for i in D.images if i.packed_file),reverse=True)[:28])
bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True); print('存',OUT,round(os.path.getsize(OUT)/1e6,1),'MB')
