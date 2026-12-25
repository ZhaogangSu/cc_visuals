"""render script"""
import sys,os; ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../..')); sys.path.insert(0,ROOT+'/cluster/lib')
import bpy,math,random; import numpy as np; import text3d as T, s20, look, room_s20, key_s20; from mathutils import Vector,Quaternion
N=540; s=s20.begin(N); s.render.motion_blur_shutter=.3; D=bpy.data.objects; C=bpy.data.collections; col=s.collection; CX=.22
def link(name,data): o=D.new(name,data); col.objects.link(o); return o
def mat(name,colr,rough=.7,emit=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value=(*colr,1); p.inputs['Roughness'].default_value=rough
    if emit: p.inputs['Emission Color'].default_value=(*colr,1); p.inputs['Emission Strength'].default_value=emit
    return m

for c in list(C):
    if c.name.startswith(('外景_','灯_面包店','灯_鱼档','灯_招牌','ROOM_RIGHT','ROOM_BACK')) or c.name=='寿板_蓝布': c.hide_render=True
for n in ('蓝布','wooden_ladder','plastic_crate_02','plastic_crate_02.001','网_钟壳','网_钟面','拉线'):
    if n in D: D[n].hide_render=True
for o in list(D):
    if o.data and o.data.name.startswith('网_纸人') and not o.parent:
        for q in [o]+list(o.children): q.hide_render=True
old=C['寿板']
for o in list(old.all_objects): D.remove(o)
for c in [*old.children_recursive,old]: C.remove(c)
s20.append('coffin_s20.blend',['寿板2']); D['寿板_根'].location=(CX,8.98,.36)
for m in bpy.data.materials:
    q=m.node_tree and m.node_tree.nodes.get('灰量')
    if q and m.name.startswith(('大漆','金箔')): q.outputs[0].default_value=.14
bpy.context.view_layer.update(); bot=D['寿板_底']; Mi=bot.matrix_world.inverted()
def board(x,y):
    d=(Mi.to_3x3()@Vector((0,0,-1))).normalized(); ok,p,n,i=bot.ray_cast(Mi@Vector((x,y,.9)),d); return (bot.matrix_world@p).z if ok else .54
YS=np.linspace(8.06,9.88,60); ZS=np.array([max(board(x,y) for x in(.10,.18,.26,.34)) for y in YS])+.0004; zb=lambda y: float(np.interp(y,YS,ZS))

lid=D['寿板_盖']; ax=Vector(lid['推开方向'])
for f,v in((1,.235),(4,.245),(11,.42),(16,.44),(27,.62),(32,.64),(45,.82),(50,.84),(58,.895),(63,.90)): lid.location=ax*v+Vector((.0025*math.sin(f),0,0)); lid.keyframe_insert('location',frame=f)

UND=[(112,.27,8.62,.85),(123,.25,8.76,.95),(134,.23,8.90,1.0)]
HITS=[(62,.20,8.92,1.0),(74,.23,8.78,1.0),(86,.20,8.64,1.05)]+UND
F0,F1=60,232; FR=list(range(F0,F1+1)); g=9.81/900.; rg=np.random.default_rng(207)
def sim(P,hop,rest=.22):
    """render script"""
    n=len(P); off=np.zeros((n,3)); v=np.zeros((n,3)); spin=np.zeros(n); w=np.zeros(n); out=[]; rot=[]; lag=rg.uniform(0,1.5,n)
    sub=4
    for f in FR:
        for k in range(sub):
            t=f+k/sub
            for hf,hx,hy,a in HITS:
                d=np.hypot(P[:,0]+off[:,0]-hx,P[:,1]+off[:,1]-hy); tt=hf+d/.16*1.0+lag*.6
                on=(tt>=t)&(tt<t+1/sub); k_=a*(np.exp(-(d/.30)**2)+.16)*hop
                vz=np.sqrt(2*g*.050*np.maximum(k_,0))*rg.uniform(.35,1.,n); dx=(P[:,0]+off[:,0]-hx)/(d+.05); dy=(P[:,1]+off[:,1]-hy)/(d+.05)
                v[on,2]=np.maximum(v[on,2],vz[on]); v[on,0]+=(vz*.22*dx+rg.normal(0,.0005,n))[on]; v[on,1]+=(vz*.22*dy+rg.normal(0,.0005,n))[on]; w[on]=(rg.normal(0,.35,n)*vz/.03)[on]
            v[:,2]-=g/sub; off+=v/sub; spin+=w/sub; dn=off[:,2]<0; off[dn,2]=0
            b=dn&(v[:,2]<-.006); v[dn&~b]=0; w[dn&~b]=0; v[b,2]*=-rest; v[b,:2]*=.4; w[b]*=.4
            xx=P[:,0]+off[:,0]; off[:,0]=np.clip(xx,CX-.235,CX+.235)-P[:,0]
        out.append(off.copy()); rot.append(spin.copy())
    return out,rot
def scatter(name,P,shape,faces,size,m,hop,smooth=False):
    """render script"""
    n,k=len(P),shape.shape[1]; z=np.interp(P[:,1],YS,ZS); off,rot=sim(P,hop)
    def co(o,r):
        c,q=np.cos(r)[:,None],np.sin(r)[:,None]; S=shape.copy(); y=S[:,:,1]*c-S[:,:,2]*q; zz=S[:,:,1]*q+S[:,:,2]*c; S[:,:,1]=y; S[:,:,2]=zz
        S+=(P+o)[:,None,:]; return S
    def full(o,r):
        A=co(o,r); A[:,:,2]+=z[:,None]; low=A[:,:,2].min(1)-(z+o[:,2]); A[:,:,2]-=np.minimum(low,0)[:,None]; return A.reshape(-1,3).astype('f')
    me=bpy.data.meshes.new(name); V=full(off[0],rot[0]); fs=[tuple(i*k+j for j in fc) for i in range(n) for fc in faces]; me.from_pydata(V.tolist(),[],fs); me.materials.append(m)
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(fs))
    o=link(name,me); o.shape_key_add(name='静')
    for a,b in zip(off[1:],rot[1:]): o.shape_key_add(name='k').data.foreach_set('co',full(a,b).ravel())
    sk=me.shape_keys; sk.use_relative=False; fr=[b.frame for b in sk.key_blocks]
    sk.eval_time=fr[0]; sk.keyframe_insert('eval_time',frame=F0); sk.eval_time=fr[-1]; sk.keyframe_insert('eval_time',frame=F1)
    for fc in T._fc(sk):
        for q in fc.keyframe_points: q.interpolation='LINEAR'
    return o
def spread(n,y0=8.07,y1=9.86,clump=.35):
    y=rg.uniform(y0,y1,n); x=CX+rg.uniform(-.235,.235,n); c=rg.random(n)<clump; x[c]=CX+np.sign(rg.random(c.sum())-.5)*(.235-np.abs(rg.normal(0,.03,c.sum()))); return np.stack([x,y,np.zeros(n)],1)

n=4200; P=spread(n); T4=np.array([(1,1,1),(1,-1,-1),(-1,1,-1),(-1,-1,1)])/1.7; sz=np.clip(rg.lognormal(math.log(.00055),.45,n),.00025,.0017)
st=np.stack([rg.uniform(.6,2.2,n),rg.uniform(.6,1.4,n),rg.uniform(.5,.9,n)],1); an=rg.uniform(0,6.28,n); SH=T4[None]*sz[:,None,None]*st[:,None,:]; X=SH[:,:,0]*np.cos(an)[:,None]-SH[:,:,1]*np.sin(an)[:,None]; Y=SH[:,:,0]*np.sin(an)[:,None]+SH[:,:,1]*np.cos(an)[:,None]; SH[:,:,0]=X; SH[:,:,1]=Y
scatter('锯末',P,SH,[(0,1,2),(0,3,1),(0,2,3),(1,3,2)],sz,mat('锯末',(.93,.74,.47),.9),1.9)

CURL=mat('小刨花',(.74,.50,.31),.95); nt=CURL.node_tree; ps=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); ps.inputs['Specular IOR Level'].default_value=.12
tl=nt.nodes.new('ShaderNodeBsdfTranslucent'); tl.inputs[0].default_value=(.90,.60,.36,1); mx=nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value=.5; ou=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'); nt.links.new(ps.outputs[0],mx.inputs[1]); nt.links.new(tl.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],ou.inputs[0])
n=70; P=spread(n,8.25,9.6,.4); K=30; SH=np.zeros((n,2*K,3))
for i in range(n):
    r0=rg.uniform(.0025,.0070); tn=rg.uniform(1.1,2.9); wd=rg.uniform(.0025,.0065); a=np.linspace(0,1,K); th=a*tn*2*math.pi; r_=r0*(1-.45*a)*(1+.07*np.sin(a*23+i)); u,v=r_*np.cos(th),r_*np.sin(th)+r0; h=rg.uniform(0,6.28)
    for q in (0,1): x=(q-.5)*wd*(1-.5*a**3)+a*wd*1.7; SH[i,q::2]=np.stack([x*math.cos(h)-u*math.sin(h),x*math.sin(h)+u*math.cos(h),v],1)
scatter('小刨花',P,SH,[(2*j,2*j+1,2*j+3,2*j+2) for j in range(K-1)],None,CURL,2.3,True)

T4=T4
n=700; A=np.stack([CX+rg.uniform(-.24,.24,n),rg.uniform(8.1,9.8,n),rg.uniform(.58,1.35,n)],1); sz=rg.uniform(.00022,.00055,n)
nr=(A[:,1]>8.95)&(abs(A[:,0]-.21)<.13)&(A[:,2]<.86); A[nr,0]=np.where(A[nr,0]<.21,.03,.40)+rg.uniform(-.03,.03,nr.sum())
me=bpy.data.meshes.new('浮尘'); me.from_pydata((A[:,None]+T4[None]*sz[:,None,None]).reshape(-1,3).tolist(),[],[(4*i+a,4*i+b,4*i+c) for i in range(n) for a,b,c in((0,1,2),(0,3,1),(0,2,3),(1,3,2))]); me.materials.append(mat('浮尘',(.95,.85,.7),.9,.05)); mo=link('浮尘',me); mo.visible_shadow=False; mo.shape_key_add(name='a')
ph=rg.uniform(0,6.28,(n,3))
for j in range(1,17):
    t=j*16; o_=np.stack([.030*np.sin(ph[:,0]+t*.021),.030*np.sin(ph[:,1]+t*.017)+.00028*t,.022*np.sin(ph[:,2]+t*.024)-.00015*t],1)-np.stack([.030*np.sin(ph[:,0]),.030*np.sin(ph[:,1]),.022*np.sin(ph[:,2])],1)
    mo.shape_key_add(name='k').data.foreach_set('co',((A+o_)[:,None]+T4[None]*sz[:,None,None]).astype('f').ravel())
sk=me.shape_keys; sk.use_relative=False; fr=[b.frame for b in sk.key_blocks]
for f,v in((1,fr[0]),(257,fr[-1])): sk.eval_time=v; sk.keyframe_insert('eval_time',frame=f)
for fc in T._fc(sk):
    for q in fc.keyframe_points: q.interpolation='LINEAR'

kr=key_s20.key_and_slip((CX-.02,8.80,zb(8.80)+.0006)); kids={o.name:o for o in kr.children}; [setattr(q,'hide_render',True) for q in [kids['SLIP']]+list(kids['SLIP'].children_recursive)]; ky=kids['KEY_ROOT']; ky.location=(0,0,.0004)
base=Vector(ky.location); rz=math.radians(28); rr=random.Random(4); pos=Vector((0,0)); keys={1:(0,0,0,0,0,rz)}
for f,hx,hy,a in HITS:
    a=a*math.exp(-((8.80-hy)/.45)**2); v0=math.sqrt(2*g*.017*a); f0=f+.4; dx,dy=rr.uniform(-.006,.006),rr.uniform(-.007,.003); dr=rr.uniform(-.16,.16); tx,ty=rr.uniform(-.16,.16),rr.uniform(-.22,.22); t=2*v0/g
    st=lambda fr,h,k,tl: keys.__setitem__(round(fr,2),(pos.x+dx*k,pos.y+dy*k,h,tx*tl,ty*tl,rz+dr*k))
    st(f0,0,0,0)
    for j in range(1,8): q=t*j/8; st(f0+q,v0*q-g*q*q/2,.75*j/8,math.sin(math.pi*j/8))
    st(f0+t,0,.75,.10); v1=v0*.33; t1=2*v1/g
    for j in range(1,4): q=t1*j/4; st(f0+t+q,v1*q-g*q*q/2,.75+.2*j/4,-.35*math.sin(math.pi*j/4))
    st(f0+t+t1,0,.95,0); st(f0+t+t1+2,0,1,.03); st(f0+t+t1+4,0,1,0); pos+=Vector((dx,dy)); rz+=dr
for fr,(x,y,z,a,b_,c) in sorted(keys.items()): ky.location=base+Vector((x,y,z+abs(a)*.004+abs(b_)*.012)); ky.rotation_euler=(a,b_,c); ky.keyframe_insert('location',frame=fr); ky.keyframe_insert('rotation_euler',frame=fr)
T._interp(ky,'LINEAR')

fr_=s20.prop('zhizha_figures')
def fig(n,x,y,zf,turn=0,tilt=0,nod=0,look_=(.32,8.36)):
    e=D[f'FIG_{n}']; b=[v for o in e.children_recursive if o.type=='MESH' for v in o.bound_box]; h={1:1.04,2:.95,3:.89,4:1.10,5:.99,6:.85}[n]; k=zf/(.87*h); e.scale=(k,)*3; e.location=(x,y,0); e.rotation_euler=(0,0,math.atan2(look_[0]-x,-(look_[1]-y))+math.radians(turn))
    q=D[f'FIG_{n}_HEAD']; q.rotation_euler=(math.radians(nod),math.radians(tilt),math.radians(-turn))
fig(4,.34,6.90,1.30,6,3,2); fig(1,.90,7.10,1.24,-7,-4,1); fig(2,.17,6.60,1.41,5,5,0); fig(5,.64,6.52,1.37,-4,-3,3); fig(6,1.30,7.60,1.08,-9,4,-2); fig(3,1.12,6.62,1.30,-5,-5,2)

def paper(m,sat,val,ph_,head):
    nt=m.node_tree; nn=nt.nodes.new; lk=nt.links.new; ps=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    def M(op,a,b=0.,c=0.):
        n=nn('ShaderNodeMath'); n.operation=op
        for i,v in enumerate((a,b,c)):
            if hasattr(v,'node'): lk(v,n.inputs[i])
            else: n.inputs[i].default_value=v
        return n.outputs[0]
    q=ps.inputs['Roughness']; lk(M('MAXIMUM',q.links[0].from_socket if q.links else q.default_value,.82),q)
    if 'Coat Weight' in ps.inputs and not ps.inputs['Coat Weight'].links: ps.inputs['Coat Weight'].default_value=0
    if ps.inputs['Base Color'].links: base=ps.inputs['Base Color'].links[0].from_socket
    else: return
    h=nn('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value=sat; h.inputs['Value'].default_value=val; lk(base,h.inputs['Color']); out=h.outputs[0]
    if head:
        tc=nn('ShaderNodeTexCoord'); sp=nn('ShaderNodeSeparateXYZ'); lk(tc.outputs['Object'],sp.inputs[0]); nz=nn('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=14; lk(tc.outputs['Object'],nz.inputs['Vector'])
        a=M('ARCTAN2',sp.outputs[0],M('MULTIPLY',sp.outputs[1],-1.)); w_=M('MULTIPLY',M('SUBTRACT',nz.outputs[0],.5),.16); u=M('FRACT',M('ADD',M('ADD',M('MULTIPLY',a,8/6.28318),ph_),w_)); d=M('ABSOLUTE',M('SUBTRACT',u,.5))
        rib=M('POWER',M('MULTIPLY',d,2.),7.); lap=M('SMOOTH_MIN',M('MULTIPLY',u,9.),1.,.2); paste=M('MULTIPLY',M('LESS_THAN',u,.085),M('ADD',.10,M('MULTIPLY',nz.outputs[0],.22))); edge=M('MULTIPLY',M('LESS_THAN',u,.014),.35)
        ht=M('ADD',M('MULTIPLY',rib,.0016),M('MULTIPLY',lap,-.00045)); bp=nn('ShaderNodeBump'); bp.inputs['Strength'].default_value=1; bp.inputs['Distance'].default_value=1; lk(ht,bp.inputs['Height'])
        if ps.inputs['Normal'].links: lk(ps.inputs['Normal'].links[0].from_socket,bp.inputs['Normal'])
        lk(bp.outputs[0],ps.inputs['Normal']); vm=nn('ShaderNodeVectorMath'); vm.operation='SCALE'; lk(out,vm.inputs[0]); lk(M('SUBTRACT',1.,M('MAXIMUM',paste,edge)),vm.inputs['Scale']); out=vm.outputs[0]
    lk(out,ps.inputs['Base Color'])
for n,(sat,val,ph_,ax_,ay_) in {1:(.78,.92,.03,-1.2,2.4),2:(.62,1.06,-.05,1.0,-2.0),3:(.55,.88,.06,-2.0,1.6),4:(.84,1.0,-.03,-1.0,-1.8),5:(.48,.95,.05,1.6,3.0),6:(.66,1.04,0,-1.5,-3.2)}.items():
    e=D[f'FIG_{n}']; e.rotation_euler.x+=math.radians(ax_); e.rotation_euler.y+=math.radians(ay_)
    for part in('BODY','HEAD'):
        for sl in D[f'FIG_{n}_{part}'].material_slots:
            if sl.material and sl.material.name.startswith(('ZZ_TISSUE','ZZ_GLOSSY')): sl.link='OBJECT'; m=sl.link and D[f'FIG_{n}_{part}'].data.materials[sl.slot_index].copy(); sl.material=m; paper(m,sat,val,ph_,part=='HEAD')

for o in list(C['POLES'].all_objects): o.hide_render=True
def fir():
    m=bpy.data.materials.new('抬杠_光杉木'); m.use_nodes=True; nt=m.node_tree; nn=nt.nodes.new; lk=nt.links.new; ps=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    at=nn('ShaderNodeAttribute'); at.attribute_name='Col'; lk(at.outputs['Color'],ps.inputs['Base Color']); ra=nn('ShaderNodeAttribute'); ra.attribute_name='rough'; lk(ra.outputs['Fac'],ps.inputs['Roughness'])
    tc=nn('ShaderNodeTexCoord'); mp=nn('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(420,9,420); nz=nn('ShaderNodeTexNoise'); nz.inputs['Detail'].default_value=4; bp=nn('ShaderNodeBump'); bp.inputs['Strength'].default_value=1; bp.inputs['Distance'].default_value=.00025
    lk(tc.outputs['Object'],mp.inputs[0]); lk(mp.outputs[0],nz.inputs['Vector']); lk(nz.outputs[0],bp.inputs['Height']); lk(bp.outputs[0],ps.inputs['Normal']); return m
FIR=fir()
def pole(name,seed,L=3.):
    g_=np.random.default_rng(seed); ny,nt=900,96; y=np.linspace(0,L,ny); th=np.linspace(0,2*np.pi,nt,endpoint=False); Y,TH=np.meshgrid(y,th,indexing='ij')
    gv=sum(np.exp(-((Y-c)/.011)**2) for c in(.42,.455,L-.42,L-.455)); mid=np.exp(-((Y-L/2)/.42)**2); R_=.035*(1-.035*(Y/L-.5))+.0005*np.sin(3*TH+seed+Y*2)+.0004*np.sin(Y*7+seed)-.0030*gv; ed=np.minimum(Y,L-Y); R_-=.004*np.clip(1-ed/.004,0,1)**2
    f=g_.uniform(0,6.28,12); lines=sum(np.sin(TH*k+f[i]+(.9*np.sin(Y*(1.1+.3*i)+f[-1-i])))*w for i,(k,w) in enumerate(((5,.5),(11,.45),(19,.4),(31,.3),(43,.22)))); v=np.clip(.5+.33*lines,0,1)
    a=np.array((.50,.335,.185)); b=np.array((.27,.150,.068)); c=a+(b-a)*(v[...,None]**1.6); c=c*(1-.55*np.clip(gv,0,1)[...,None])*(1-.22*mid[...,None]); rough=.72-.36*mid+.1*np.clip(gv,0,1)
    for _ in range(9):
        yk,tk,s_=g_.uniform(.15,L-.05),g_.uniform(0,6.28),g_.uniform(.004,.008); q=np.exp(-(((Y-yk)/1.5)**2+(.035*((TH-tk+np.pi)%(2*np.pi)-np.pi))**2)/s_**2); c=c*(1-.72*q[...,None])
    V=np.stack([R_*np.cos(TH),Y,R_*np.sin(TH)],-1).reshape(-1,3); F=[(i*nt+j,i*nt+(j+1)%nt,(i+1)*nt+(j+1)%nt,(i+1)*nt+j) for i in range(ny-1) for j in range(nt)]; cc=[c.reshape(-1,3)]; rr=[rough.reshape(-1)]; Vs=[V]; n0=len(V)
    for yy,last in((0,0),(L,(ny-1)*nt)):
        nr=60; rad=np.linspace(1,0.01,nr)[1:]; r0=np.hypot(V[last:last+nt,0],V[last:last+nt,2]); RR=rad[:,None]*r0[None]; w=np.sin(RR*1000*2.6+.8*np.sin(TH[0]*2+seed)[None]+.4*np.sin(TH[0]*5)[None]); ck=np.zeros_like(RR)
        for tk in g_.uniform(0,6.28,5): ck=np.maximum(ck,np.exp(-((((TH[0]-tk+np.pi)%(2*np.pi)-np.pi)[None]*RR)/.0005)**2)*(RR<.027))
        k=.5+.5*w; Vs.append(np.stack([RR*np.cos(TH[0]),np.full_like(RR,yy)+(1 if yy==0 else -1)*(.0012*ck+.0003*k),RR*np.sin(TH[0])],-1).reshape(-1,3)); cc.append((np.array((.46,.31,.175))*(1-.5*k[...,None]**2)*(1-.8*ck[...,None])).reshape(-1,3)); rr.append(np.full(RR.size,.9))
        idx=lambda i,j: last+j%nt if i==0 else n0+(i-1)*nt+j%nt
        F+=[(idx(i,j),idx(i,j+1),idx(i+1,j+1),idx(i+1,j)) for i in range(nr-1) for j in range(nt)]; n0+=(nr-1)*nt
    V=np.concatenate(Vs); me=bpy.data.meshes.new(name); me.from_pydata(V.tolist(),[],F); me.materials.append(FIR); me.polygons.foreach_set('use_smooth',[True]*len(F))
    me.attributes.new('Col','FLOAT_COLOR','POINT').data.foreach_set('color',np.concatenate([np.concatenate(cc),np.ones((len(V),1))],1).astype('f').ravel()); me.attributes.new('rough','FLOAT','POINT').data.foreach_set('value',np.concatenate(rr).astype('f')); return link(name,me)
PQ={}; dr=Vector((.375,-2.30,1.045))
for n,foot,sd in(('抬杠1',(-.538,10.33,.045),3),('抬杠2',(-.545,10.65,.045),8)): o=pole(n,sd); o.location=foot; o.rotation_mode='QUATERNION'; PQ[n]=dr.to_track_quat('Y','Z'); o.rotation_quaternion=PQ[n]
for f,a in((1,3.0),(408,3.0),(417,2.6),(425,1.6),(431,.5),(435,0),(438,.28),(441,0),(443,.09),(445,0)): D['抬杠2'].rotation_quaternion=Quaternion((1,0,0),-math.radians(a))@PQ['抬杠2']; D['抬杠2'].keyframe_insert('rotation_quaternion',frame=f)
sec=D['CLOCK_SEC']; sec.rotation_mode='XYZ'; a0=sec.rotation_euler.y
for k in range(0,N//30+1):
    for f,v in((30*k-1,k-1),(30*k,k+.15),(30*k+1,k-.05),(30*k+2,k)):
        if f>=1: sec.rotation_euler.y=a0-math.radians(6*v); sec.keyframe_insert('rotation_euler',index=1,frame=f)
T._interp(sec,'LINEAR')

cam=s20.camera(lens=50,fstop=4,near=.02)
K=[(1,(.215,9.60,.640),(.22,8.05,.690),39),(20,(.213,9.585,.636),(.22,8.10,.672),40),(46,(.21,9.56,.631),(.218,8.50,.625),45),(62,(.205,9.53,.628),(.215,8.80,.590),50),(90,(.20,9.47,.624),(.212,8.79,.578),52),
 (125,(.205,9.42,.628),(.206,8.79,.575),54),(150,(.21,9.38,.634),(.206,8.79,.575),55),(174,(.215,9.32,.655),(.21,8.76,.60),54),(192,(.22,9.22,.72),(.24,8.20,.90),50),(210,(.23,9.08,.80),(.34,7.05,1.255),48),
 (226,(.245,8.84,.875),(.38,7.05,1.26),48),(238,(.27,8.56,1.03),(.42,7.05,1.26),49),(252,(.31,8.36,1.25),(.48,7.08,1.255),51),(275,(.37,8.29,1.34),(.54,7.10,1.245),53),(315,(.44,8.30,1.35),(.58,7.12,1.245),54),(362,(.38,8.35,1.37),(.34,7.02,1.27),54),(388,(.28,8.47,1.415),(.14,6.88,1.375),54),(412,(.17,8.82,1.435),(-.17,6.55,1.50),53),(435,(.125,9.10,1.405),(-.25,6.42,1.535),53),
 (480,(.105,9.40,1.345),(-.27,6.40,1.50),53),(540,(.12,9.64,1.295),(-.28,6.40,1.45),52)]
s20.fly(cam,K,N,shake=.0012,rot=.03)
for ly in cam.data.animation_data.action.layers:
    for st_ in ly.strips:
        for bg_ in st_.channelbags:
            for fc in list(bg_.fcurves):
                if 'focus' in fc.data_path: bg_.fcurves.remove(fc)

R=room_s20.rig('shrine',frames=N); room_s20.key('SHRINE',[(1,.5),(200,.5)]+[(f,2.4*(1+.05*math.sin(f*.31)+.03*math.sin(f*.83))) for f in range(222,N+3,3)])
ld=bpy.data.lights.new('缝光柱','SPOT'); ld.color=(.80,.93,1); ld.spot_size=math.radians(44); ld.spot_blend=.3; ld.shadow_soft_size=.05; lo=link('缝光柱',ld); lo.location=(-.12,7.22,2.62); lo.rotation_euler=(Vector((.24,8.75,.6))-lo.location).to_track_quat('-Z','Y').to_euler(); lo.visible_camera=False
s20.key(ld,'energy',[(f,64*k) for f,k in((1,1.3),(40,1),(134,1),(135,.7),(137,1),(203,1),(205,.35),(207,.9),(209,.2),(212,.5),(216,0))])
look.haze(.13,box=((-.30,8.0,.45),(.74,9.95,1.02)),color=(1,.98,.94),aniso=.6).name='棺内尘'; hz=D['棺内尘']; dn=next(x for x in hz.data.materials[0].node_tree.nodes if x.type=='PRINCIPLED_VOLUME').inputs['Density']
for f,v in((1,.17),(95,.13),(190,.08),(214,0)): dn.default_value=v; dn.keyframe_insert('default_value',frame=f)
hz.hide_render=False; hz.keyframe_insert('hide_render',frame=1); hz.hide_render=True; hz.keyframe_insert('hide_render',frame=214)
for o,v0 in zip(R['DAWN'],(9.,.25)):
    s20.key(o.data,'energy',[(1,v0),(400,v0),(540,v0*2.1)]); c0=tuple(o.data.color)
    for f,k in((1,0),(400,0),(540,.55)): o.data.color=[a*(1-k)+b*k for a,b in zip(c0,(.74,.84,1))]; o.data.keyframe_insert('color',frame=f)
ko=D['SHRINE_KEY']; ko.data.color=(1,.70,.42)
def spot(name,a,b,deg,colr,keys,size=.08):
    l=bpy.data.lights.new(name,'SPOT'); l.color=colr; l.spot_size=math.radians(deg); l.spot_blend=.9; l.shadow_soft_size=size; o=link(name,l); o.location=a; o.rotation_euler=(Vector(b)-Vector(a)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; s20.key(l,'energy',keys); return o
spot('杠边光',(-1.45,7.55,2.0),(-.12,8.45,1.08),44,(1,.78,.55),[(1,0),(370,0),(415,2.6),(540,3.0)])
spot('纸脸轮廓',(.98,6.34,1.90),(.64,6.52,1.42),60,(.45,.66,1),[(1,0),(200,0),(225,.7),(480,.7)],.05)

for m in bpy.data.materials:
    if not m.node_tree: continue
    if m.name.startswith(('ZZ_TISSUE','ZZ_GLOSSY')):
        for n in m.node_tree.nodes:
            if n.type=='NORMAL_MAP': n.inputs['Strength'].default_value*=1.7
    if m.name=='杉木_里子':
        for n in m.node_tree.nodes:
            if n.type=='BUMP': n.inputs['Strength'].default_value*=.4
    if m.name in('杉木_底板','杉木_里子'):
        nt=m.node_tree; ps=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); l=ps.inputs['Base Color'].links[0]; a=l.from_socket; g=nt.nodes.new('ShaderNodeGamma'); g.inputs[1].default_value=1.45 if m.name=='杉木_底板' else 1.1; h=nt.nodes.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value=.80 if m.name=='杉木_底板' else .62; h.inputs['Value'].default_value=1.1; nt.links.new(a,g.inputs[0]); nt.links.new(g.outputs[0],h.inputs['Color']); nt.links.new(h.outputs[0],ps.inputs['Base Color'])
        if m.name=='杉木_底板':
            nn=nt.nodes.new; lk=nt.links.new
            def M(op,a,b=0.,c=0.):
                n=nn('ShaderNodeMath'); n.operation=op
                for i,v in enumerate((a,b,c)):
                    if hasattr(v,'node'): lk(v,n.inputs[i])
                    else: n.inputs[i].default_value=v
                return n.outputs[0]
            def NZ(sc_,det=3.,rough=.5):
                mp=nn('ShaderNodeMapping'); mp.inputs['Scale'].default_value=sc_; z=nn('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=1; z.inputs['Detail'].default_value=det; z.inputs['Roughness'].default_value=rough; lk(ge.outputs['Position'],mp.inputs[0]); lk(mp.outputs[0],z.inputs['Vector']); return z.outputs[0]
            ge=nn('ShaderNodeNewGeometry'); sp=nn('ShaderNodeSeparateXYZ'); lk(ge.outputs['Position'],sp.inputs[0]); X_,Y_=sp.outputs[0],sp.outputs[1]
            u=M('ADD',X_,M('MULTIPLY',M('SUBTRACT',NZ((3.2,.9,0),1.),.5),.16)); u=M('ADD',u,M('MULTIPLY',M('SUBTRACT',NZ((30,5,0),2.),.5),.006)); kn=0.; kd=0.
            for xk,yk,R0 in((.315,8.95,.0125),(.095,8.69,.0095)):
                dx=M('SUBTRACT',X_,xk); dy=M('MULTIPLY',M('SUBTRACT',Y_,yk),.42); r2=M('ADD',M('MULTIPLY',dx,dx),M('MULTIPLY',dy,dy)); u=M('SUBTRACT',u,M('DIVIDE',M('MULTIPLY',dx,R0*R0*2.2),M('MAXIMUM',r2,R0*R0)))
                rn=M('DIVIDE',M('SQRT',M('ADD',M('MULTIPLY',dx,dx),M('MULTIPLY',M('MULTIPLY',dy,dy),2.8))),R0); rn=M('ADD',rn,M('MULTIPLY',M('SUBTRACT',NZ((90,90,0),2.),.5),.25)); k1=M('SUBTRACT',1.,M('SMOOTHSTEP' if False else 'MINIMUM',M('MULTIPLY',M('MAXIMUM',M('SUBTRACT',rn,.92),0.),7.),1.)); ring=M('ADD',.72,M('MULTIPLY',M('SINE',M('MULTIPLY',rn,26.)),.28)); kn=M('MAXIMUM',kn,k1); kd=M('MAXIMUM',kd,M('MULTIPLY',k1,ring))
            p_=M('MULTIPLY',u,118.); fr=M('FRACT',p_); late=M('MULTIPLY',M('POWER',fr,3.2),M('MINIMUM',M('MULTIPLY',M('SUBTRACT',1.,fr),9.),1.)); late=M('MULTIPLY',late,M('ADD',.45,M('MULTIPLY',NZ((14,1.6,0),2.),.9))); fib=NZ((1300,55,0),3.)
            k_=M('ADD',M('MULTIPLY',late,.78),M('MULTIPLY',M('SUBTRACT',fib,.5),.42)); k_=M('MULTIPLY',k_,M('SUBTRACT',1.,kn))
            def mix(f,A,B):
                x=nn('ShaderNodeMix'); x.data_type='RGBA'; x.clamp_factor=True; I=[i for i in x.inputs if i.type=='RGBA']
                (lk(f,x.inputs[0]) if hasattr(f,'node') else setattr(x.inputs[0],'default_value',f))
                for i,v in zip(I,(A,B)): lk(v,i) if hasattr(v,'node') else setattr(i,'default_value',(*v,1))
                return next(o for o in x.outputs if o.type=='RGBA')
            wood=mix(k_,(.52,.37,.235),(.205,.105,.050)); wood=mix(kd,wood,(.085,.036,.017)); lk(mix(.80,h.outputs[0],wood),ps.inputs['Base Color'])
            bp=nn('ShaderNodeBump'); bp.inputs['Strength'].default_value=1; bp.inputs['Distance'].default_value=1; lk(M('ADD',M('MULTIPLY',late,.00022),M('ADD',M('MULTIPLY',fib,.00016),M('MULTIPLY',kn,.0005))),bp.inputs['Height'])
            lk(bp.outputs[0],ps.inputs['Normal'])

me=bpy.data.meshes.new('挡光'); me.from_pydata([(-1.6,7.2,1.75),(0,7.2,1.75),(0,9.1,1.75),(-1.6,9.1,1.75)],[],[(0,1,2,3)]); me.materials.append(mat('挡光',(.02,.02,.02),1)); fl=link('挡光',me)
for a in('visible_camera','visible_glossy','visible_diffuse','visible_transmission'): setattr(fl,a,False)
s20.key(fl,'location',[(1,(-1.2,0,0)),(88,(-1.2,0,0)),(111,(.015,0,0)),(135,(.0,0,0)),(178,(-.01,0,0)),(202,(-1.2,0,0))])
fl.hide_render=False; fl.keyframe_insert('hide_render',frame=1); fl.hide_render=True; fl.keyframe_insert('hide_render',frame=206)
for o in[q for q in D if q.name.startswith(('锯末','小刨花','浮尘'))]+[ky]+list(ky.children_recursive):
    o.hide_render=False; o.keyframe_insert('hide_render',frame=1); o.hide_render=True; o.keyframe_insert('hide_render',frame=262)
look.camera(cam,focus=[(1,(.22,8.52,.55)),(14,(.22,8.60,.55)),(48,(.21,8.80,.55)),(178,(.21,8.80,.55)),(206,(.34,7.05,1.29)),(300,(.34,7.05,1.29)),(335,(.84,7.26,1.23)),(362,(.34,7.05,1.30)),(388,(.18,6.76,1.40)),(410,(.18,6.76,1.40)),(432,(-.36,6.38,1.86))],depth=.12,frames=(1,N))

for f in range(1,193):
    s.frame_set(f); k=2.0 if 44<=f<=178 else (1.4+.6*f/44 if f<44 else 2.0-(f-178)/14); FS=globals().setdefault('FS',{}); FS[f]=cam.data.dof.aperture_fstop*k
for f,v in FS.items(): cam.data.dof.aperture_fstop=v; cam.data.dof.keyframe_insert('aperture_fstop',frame=f)

T.speak('Richie','只有一层。',en='One floor.',start=87,dur=39,loc=(0,0,0)).leave(126)
T.speak('他','只有一层。',en='One floor.',start=138,dur=39,loc=(0,0,0)).leave(177)
T.narr('寿品店老板林伯用福州话问佟瑶，他们这是什么风俗。',183,288)
T.speak('佟瑶','我也听不懂你说什么，大爷，咱俩说普通话吧。',start=294,dur=105,loc=(0,0,0)).leave(402)
s.frame_set(1)
T.finish(cam)
