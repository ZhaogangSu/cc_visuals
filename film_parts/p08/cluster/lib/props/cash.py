"""render script"""
import bpy,os,math,random,numpy as np
from mathutils import Matrix,Vector
D=bpy.data; TEX=os.path.join(os.path.dirname(os.path.abspath(__file__)),'tex',''); W,HH,T=.0800,.0345,.0225; PER=.46
def _im(n): i=D.images.load(TEX+n,check_existing=True); return i
class _N:
    def __init__(s,name): s.m=D.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.p=s.t.nodes['Principled BSDF'].inputs; s.l=s.t.links.new
    def n(s,k,*a,**p):
        x=s.t.nodes.new('ShaderNode'+k)
        for q,v in p.items(): setattr(x,q,v)
        for i,v in enumerate(a):
            if v is None: continue
            s.l(v,x.inputs[i]) if hasattr(v,'is_output') else setattr(x.inputs[i],'default_value',v)
        return x
    def ma(s,op,*a): return s.n('Math',*a,operation=op).outputs[0]
    def rg(s,v,a,b,c,d): return s.n('MapRange',v,a,b,c,d).outputs[0]
    def mul(s,a,b,f=1.): x=s.n('Mix',data_type='RGBA',blend_type='MULTIPLY'); x.inputs[0].default_value=f; s.l(a,x.inputs[6]); s.l(b,x.inputs[7]) if hasattr(b,'is_output') else setattr(x.inputs[7],'default_value',b); return x.outputs[2]
    def noise(s,v,sc,de=5,di=0.): x=s.n('TexNoise'); s.l(v,x.inputs['Vector']); [setattr(x.inputs[k],'default_value',q) for k,q in(('Scale',sc),('Detail',de),('Distortion',di))]; return x.outputs[0]
def bill_material(translucent=.18):
    m=D.materials.get('旧票面13')
    if m: return m
    s=_N('旧票面13'); g=s.n('NewGeometry'); oi=s.n('ObjectInfo').outputs['Random']; isl=g.outputs['Random Per Island']; uv=s.n('TexCoord').outputs['UV']; se=s.n('SeparateXYZ',uv).outputs
    k=s.ma('FRACT',s.ma('MULTIPLY_ADD',oi,7.31,isl)); v=s.ma('FLOOR',s.ma('MULTIPLY',k,7.999)); fl=s.ma('GREATER_THAN',s.ma('FRACT',s.ma('MULTIPLY',k,31.7)),.62)
    bk=s.ma('ABSOLUTE',s.ma('SUBTRACT',g.outputs['Backfacing'],fl)); cl=lambda a,e:s.rg(a,0.,1.,e,1-e)
    xy=s.n('CombineXYZ',s.ma('MULTIPLY',s.ma('ADD',cl(se[0],.004),bk),.5),s.ma('MULTIPLY',s.ma('ADD',cl(se[1],.008),v),.125)).outputs[0]; x=s.n('TexImage',xy); x.image=_im('cash_face.jpg'); x.extension='EXTEND'
    of=s.n('VectorMath',s.n('CombineXYZ',s.ma('MULTIPLY',k,17.),s.ma('MULTIPLY',k,9.),s.ma('MULTIPLY',k,5.)).outputs[0],uv,operation='ADD').outputs[0]
    hs=s.n('HueSaturation'); s.l(x.outputs[0],hs.inputs['Color']); s.l(s.rg(k,0.,1.,.80,1.02),hs.inputs['Value']); hs.inputs['Saturation'].default_value=1.05; st=s.rg(s.noise(of,2.4,7),.46,.74,1.,.70); c=s.mul(hs.outputs[0],s.n('CombineColor',st,st,s.ma('MULTIPLY',st,.985)).outputs[0]); s.l(c,s.p['Base Color'])
    s.l(s.rg(s.noise(of,5.,5),.3,.7,.62,.90),s.p['Roughness']); s.p['Specular IOR Level'].default_value=.25; s.p['Sheen Weight'].default_value=.08
    b=s.n('Bump'); b.inputs['Strength'].default_value=.55; b.inputs['Distance'].default_value=.0021; s.l(s.noise(of,7.,6,1.4),b.inputs['Height']); b2=s.n('Bump'); b2.inputs['Strength'].default_value=.45; b2.inputs['Distance'].default_value=.0004; s.l(x.outputs[0],b2.inputs['Height']); s.l(b.outputs[0],b2.inputs['Normal']); s.l(b2.outputs[0],s.p['Normal'])
    if translucent: tl=s.n('BsdfTranslucent',c); ms=s.n('MixShader',translucent,s.t.nodes['Principled BSDF'].outputs[0],tl.outputs[0]); s.l(ms.outputs[0],s.t.nodes['Material Output'].inputs['Surface'])
    return s.m
def edge_material():
    """render script"""
    m=D.materials.get('旧票边13')
    if m: return m
    s=_N('旧票边13'); oi=s.n('ObjectInfo').outputs['Random']; uv=s.n('TexCoord').outputs['UV']; of=s.n('CombineXYZ',oi,0.,0.).outputs[0]; q=s.n('VectorMath',uv,of,operation='ADD').outputs[0]; x=s.n('TexImage',q); x.image=_im('cash_edge.jpg')
    w=s.rg(s.ma('FRACT',s.ma('MULTIPLY',oi,13.7)),0.,1.,.78,1.05); sc=s.n('SeparateXYZ',uv).outputs; d=s.rg(s.noise(s.n('VectorMath',q,(9.,1.6,1.),operation='MULTIPLY').outputs[0],1.,5),.42,.72,1.,.62); f=s.ma('MULTIPLY',w,d)
    c=s.mul(x.outputs[0],s.n('CombineColor',f,f,s.ma('MULTIPLY',f,.975)).outputs[0]); s.l(c,s.p['Base Color']); s.p['Roughness'].default_value=.88; s.p['Specular IOR Level'].default_value=.18
    b=s.n('Bump'); b.inputs['Strength'].default_value=.7; b.inputs['Distance'].default_value=.0004; s.l(x.outputs[0],b.inputs['Height']); s.l(b.outputs[0],s.p['Normal']); return s.m
def band_material(i):
    n=f'旧皮筋13_{i}'; m=D.materials.get(n)
    if m: return m
    s=_N(n); s.p['Base Color'].default_value=(*((.46,.27,.12),(.42,.05,.04),(.40,.30,.17),(.08,.20,.14))[i],1); s.p['Roughness'].default_value=.45; s.p['Subsurface Weight'].default_value=.12; s.p['Subsurface Radius'].default_value=(.002,.001,.0006); return s.m
def _mesh(name,V,F,M,UV,mats,smooth=(0,2)):
    me=D.meshes.new(name); me.from_pydata(np.asarray(V).tolist(),[],F); [me.materials.append(m) for m in mats]; me.polygons.foreach_set('material_index',M); me.polygons.foreach_set('use_smooth',[m in smooth for m in M]); me.uv_layers.new(name='UV').data.foreach_set('uv',np.asarray(UV,float).ravel()); me.update(); return me
def _bundle(name,seed,nl=26,gx=17,gy=7,bend=0.,twist=0.,z0=0.,fold=False,sheet=False,simple=False,bands=1,thick=1.,fit=None):
    """render script"""
    r=np.random.default_rng(seed); T_=T*thick*(.80 if fold else 1); V=[];F=[];M=[];UV=[]; n=0
    xs=np.linspace(-1,1,gx); xs=np.sign(xs)*np.abs(xs)**.9; ys=np.linspace(-1,1,gy); U,Y=np.meshgrid(xs,ys,indexing='ij'); I=np.arange(gx*gy).reshape(gx,gy)
    rim=np.concatenate([I[:,0],I[-1,1:],I[-2::-1,-1],I[0,-2:0:-1]]); nr=len(rim); Q=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4); ring=Q[np.isin(Q,rim).any(1)]; uvf=np.stack([(U+1)/2,(Y+1)/2],-1).reshape(-1,2)
    fl=np.stack([U*W,Y*HH],-1).reshape(-1,2)[rim]; per=np.r_[0,np.cumsum(np.linalg.norm(np.roll(fl,-1,0)-fl,axis=1))]/PER
    sq=r.uniform(.40,.52); bx=r.uniform(-.010,.010); sl=r.normal(0,.05); sp=r.uniform(.04,.20,4); by=r.normal(0,.0008); lift=r.uniform(.15,1,4)**2*np.array(r.permutation([.0095,.006,.0035,.002])); lo=r.uniform(0,.003,4)
    def fan():
        g=r.exponential(1,nl)**1.5; g/=g.sum(); h=r.uniform(.7,1.3,nl); h/=h.sum(); a=.30 if not sheet else .55; e=np.r_[0,np.cumsum(h*(1-a)+g*a)]; return e,e[:-1]+(h*(1-a))
    fa=[fan() for _ in range(4)]; wa=np.linspace(0,1,nl+1); C4=((1,1),(1,-1),(-1,1),(-1,-1))
    pin=lambda x,y,w=.030:np.exp(-(np.abs(x-bx-sl*y)/w)**1.5)
    def wxy(x,y): return x*(1-.015*np.abs(y/HH)*pin(x,y)),y*(1-.055*pin(x,y,.022))
    def wz(x,y,f,dep):
        u,v=x/W,y/HH; e=sum(s_*np.clip((a*u+1)/2,0,1)*np.clip((b*v+1)/2,0,1) for s_,(a,b) in zip(sp,C4)); h=T_/2*(1-sq*pin(x,y))*(1+e*u*u*1.3)*(1-.10*np.abs(v)**4)
        z=(2*f-1)*h
        for l,q,(a,b) in zip(lift,lo,C4): c=(np.clip((a*u-.35)/.65,0,1)*np.clip((b*v+.3)/1.3,0,1))**1.6; z=z+l*c*math.exp(-dep/(.10*T_/.0225))-q*c*math.exp(-(1-dep)/.08)
        return z-bend*(u*u-.33)*(1+.2*u)+twist*u*v+by*v*v
    def fd(x,z):
        if not fold: return x,z+z0
        R=.0100; a=x+.004; h=R*math.pi/2; b_=np.clip(a,-h,h)/R; ou=R+z; ex=np.maximum(np.abs(a)-h,0); return -W/2-ou*np.cos(b_)+ex+.012,-ou*np.sin(b_)+z0
    for j in range(nl):
        q=(.0011 if not sheet else .0008); dx,dy,a=r.normal(0,q),r.normal(0,q*.8),r.normal(0,.007)
        if r.random()<.13: dx+=r.normal(0,.0035); dy+=r.normal(0,.0015)
        if simple: dx=dy=a=0
        s=r.uniform(.985,1.); x=U*.0780*s; y=Y*.0330*r.uniform(.985,1.); x,y=x-y*a+dx+.0006*np.sin(Y*5+j),y+x*a+dy+.0005*np.sin(U*7+j*2); u,v=np.clip(x/W,-1,1),np.clip(y/HH,-1,1); k=np.abs(u)**1.4
        w4=[np.clip((a_*u+1)/2,0,1)*np.clip((b_*v+1)/2,0,1) for a_,b_ in C4]; mixf=lambda i:(1-k)*(wa[j+i]-(.0 if not i else .02/nl))+k*sum(w_*(e[0][j] if not i else e[1][j]) for w_,e in zip(w4,fa)); f0,f1=mixf(0),mixf(1); dep=1-(j+.5)/nl
        if simple: f0,f1=0*x,0*x+1; dep=0
        X,Y_=wxy(x,y); wv=0 if not sheet else .00035*np.sin(U*r.uniform(4,9)+r.uniform(0,6))*np.abs(U)
        A=[]
        for f in(f1,f0): z=wz(x,y,f,dep)+wv; xx,zz=fd(X,z); A.append(np.stack([xx+0*z,Y_,zz],-1).reshape(-1,3))
        V+=A; nt=gx*gy; up=Q if j==nl-1 or(j>=nl-3) or simple else ring; dn=Q if j<2 or simple else ring if not sheet else []
        for P,o,rv in((up,n,0),(dn,n+nt,1)):
            for q_ in P: q_=q_[::-1] if rv else q_; F.append((q_+o).tolist()); M.append(0); UV.append(uvf[q_])
        va=[.03+.94*(j+i)/nl for i in(0,1)]; va=(.02,.98) if simple else va
        for a_ in range(nr): p,q=int(rim[a_]),int(rim[(a_+1)%nr]); F.append([n+nt+p,n+nt+q,n+q,n+p]); M.append(1); UV.append(np.array([(per[a_],va[0]),(per[a_+1],va[0]),(per[a_+1],va[1]),(per[a_],va[1])]))
        n+=2*nt
    L_=12 if simple else 30
    for b in range(bands):
        s2=sl+(.0 if not b else r.choice((-1,1))*.09); wd=.0011 if not simple else .0016; ho=.0009+.0004*b; P=[]
        for i in range(L_):
            a=2*math.pi*(i+.5)/L_; cy,sz=math.cos(a),math.sin(a); e=.28; y=HH*math.copysign(abs(cy)**e,cy); f=.5+.5*math.copysign(abs(sz)**e,sz); x=bx+s2*y+.0004*math.sin(i*1.3+b*2); X,yy=wxy(np.array(x),np.array(y)); zz=float(wz(x,y,f,1. if f<.5 else 0.)); l=math.hypot(cy,sz); xx,z_=(float(q) for q in fd(X,zz)); P.append((xx,float(yy)+cy/l*ho*.35,z_+sz/l*ho*.5,cy/l,sz/l))
        for x,y,z,ny,nz_ in P: V.append(np.array([(x-wd,y,z),(x-wd*.5,y+ny*ho,z+nz_*ho),(x+wd*.5,y+ny*ho,z+nz_*ho),(x+wd,y,z)]))
        for i in range(L_):
            for c in range(3): j=(i+1)%L_; F.append([n+i*4+c,n+i*4+c+1,n+j*4+c+1,n+j*4+c]); M.append(2); UV.append(np.zeros((4,2)))
        n+=4*L_
    V=np.concatenate(V)
    if fit:
        lo_,hi=V.min(0),V.max(0); V=(V-(lo_+hi)/2)*np.minimum(1,2*np.array(fit)/(hi-lo_))
    return _mesh(name,V,F,M,np.concatenate(UV),(bill_material(),edge_material(),band_material(seed%4)))
BEND=(.0012,-.0022,.0058,.0005,.0042,-.0015,.0070,.0026); TW=(.0004,.0018,-.0014,.0008,.0024,-.0006,.0012,-.0022)
def meshes(kind='mid'):
    n={'mid':'旧钱捆','far':'远钱捆','near':'近钱捆'}[kind]; k=dict(mid=dict(fit=(.0819,.0369,.0119)),far=dict(nl=1,gx=9,gy=4,simple=True),near=dict(nl=100,gx=27,gy=9,sheet=True,bands=2))[kind]
    out=[D.meshes.get(f'{n}{i}') or _bundle(f'{n}{i}',1700+i,bend=BEND[i],twist=TW[i],**{'bands':1+(i%3==1),**k}) for i in(range(8) if kind!='near' else range(1))]
    if kind=='mid': dress()
    return out
def dress():
    """render script"""
    c=0
    for i in range(10):
        a=D.meshes.get(f'钱捆{i}')
        if not a or a.get('新'): continue
        z=[v.co.z for v in a.vertices]; b=_bundle(f'钱捆{i}_新',1750+i,nl=11,gx=13,gy=5,bend=BEND[(i*3+1)%8]*.45,twist=TW[i%8]*.6,z0=.0185 if i==8 else (min(z)+max(z))/2,fold=i==8,thick=min(1.1,(max(z)-min(z))/.0235) if i!=8 else 1); b['新']=1; a.user_remap(b); c+=1
    return c
def loose():
    """render script"""
    if D.meshes.get('散票0'): return [D.meshes[f'散票{i}'] for i in range(12)]
    out=[]; gx,gy=41,13; s,t=np.meshgrid(np.linspace(-1,1,gx),np.linspace(-1,1,gy),indexing='ij'); I=np.arange(gx*gy).reshape(gx,gy); Q=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4); uv=np.stack([(s+1)/2,(t+1)/2],-1).reshape(-1,2)
    S=np.linspace(-1,1,400); G=lambda p,w:.5+.5*np.tanh((S-p)/w)
    TH=[.10*np.sin(S*4),-.55*S,.9*S+.25*np.sin(S*5),2.9*G(.02,.03),.55*G(-.5,.02)-1.15*G(0,.02)+.6*G(.5,.02),.18*np.sin(S*3+1),.35*np.sin(S*2.2),2.6*S**3,-.5*G(0,.015)+.25,3.0*G(.36,.03)-.05,1.7*S*(S>0),.22*np.sin(S*6)+.12*np.sin(S*13)]
    for k,th in enumerate(TH):
        r=np.random.default_rng(60+k); d=.078*(S[1]-S[0]); px,pz=np.cumsum(np.cos(th))*d,np.cumsum(np.sin(th))*d; px-=px[200]; ls=s[:,0]; x=np.interp(ls,S,px)[:,None]+0*t; y=t*.033; z=np.interp(ls,S,pz)[:,None]+0*t
        if k in(3,9): z=z+.0007*(s>(.02 if k==3 else .36))
        z=z+.0016*np.sin(s*5+k)*t+(.0035 if k in(6,11) else .0012)*np.sin(s*r.uniform(2,4)+t*r.uniform(1,2.5)+k); y=y+(.004*np.sin(s*1.5) if k in(3,9) else 0)
        if k==6: z=z+.011*s*t
        if k in(5,1,8):
            q=(s*.078+t*.033)-.082; m=q>0; h=q/math.sqrt(2); lift=np.minimum(h*.9,.012); x=np.where(m,x-h*1.25,x); y=np.where(m,y-h*1.25,y); z=np.where(m,z+lift+.0006,z)
        if k==11: rr=np.random.default_rng(4); z=z+sum(.0022*np.abs(((s*math.cos(a)*2.3+t*math.sin(a)+b)%1.)-.5)*2 for a,b in rr.uniform(0,3,(5,2)))
        z=z-z.min()+.0002; x=x-(x.max()+x.min())/2; out.append(_mesh(f'散票{k}',np.stack([x,y,z],-1).reshape(-1,3),Q.tolist(),[0]*len(Q),uv[Q].reshape(-1,2),(bill_material(),)))
    return out
def _put(me,e,loc=(0,0,0),rot=None,name='钱'):
    o=D.objects.new(name,me); bpy.context.scene.collection.objects.link(o); o.parent=e; M=(rot or Matrix()).to_4x4(); M.translation=loc; o.matrix_basis=M; return o
def _heap(e,n,ME,inside,floor,seed,cap,tilt=.6):
    """render script"""
    r=np.random.default_rng(seed); CE=.012; N=70; g=(np.arange(N)-N/2+.5)*CE; GX,GY=np.meshgrid(g,g,indexing='ij'); H=floor(GX,GY); ok=inside(GX,GY); a,b=np.meshgrid(np.linspace(-.076,.076,11),np.linspace(-.032,.032,5),indexing='ij'); A=np.stack([a.ravel(),b.ravel(),np.ones(a.size)],1); k=t=0
    while k<n and t<n*60:
        t+=1; x,y,w=r.uniform(-.42,.42),r.uniform(-.42,.42),r.uniform(0,6.28); c,s=math.cos(w),math.sin(w); ia,ib=((x+a*c-b*s)/CE+N/2).astype(int),((y+a*s+b*c)/CE+N/2).astype(int)
        if min(ia.min(),ib.min())<0 or max(ia.max(),ib.max())>=N or not ok[ia,ib].all(): continue
        h=H[ia,ib]; co=np.linalg.lstsq(A,h.ravel(),rcond=None)[0]; co[:2]=np.clip(co[:2],-tilt,tilt); pl=(A@co).reshape(h.shape); z=co[2]+np.quantile(h-pl,.85)
        if z>cap(x,y): continue
        nn=(Matrix.Rotation(w,3,'Z')@Vector((-co[0],-co[1],1))).normalized(); R=Vector((0,0,1)).rotation_difference(nn).to_matrix()@Matrix.Rotation(w,3,'Z'); _put(ME[r.integers(len(ME))],e,Vector((x,y,z))+nn*.0115,R,'钱捆_堆'); np.maximum.at(H,(ia,ib),z+pl-co[2]+.0225); k+=1
    return k
def _bag(seed,Rb=.25,Hb=.36):
    """render script"""
    m=D.materials.get('旧钱_黑塑料袋')
    if not m:
        s=_N('旧钱_黑塑料袋'); s.p['Base Color'].default_value=(.012,.012,.013,1); c=s.n('TexCoord').outputs['Object']; s.l(s.rg(s.noise(c,30.,5),.35,.7,.20,.42),s.p['Roughness']); b=s.n('Bump'); b.inputs['Strength'].default_value=.7; b.inputs['Distance'].default_value=.006; s.l(s.noise(s.n('VectorMath',c,(1.,1.,.35),operation='MULTIPLY').outputs[0],26.,6,2.),b.inputs['Height']); s.l(b.outputs[0],s.p['Normal']); m=s.m
    r=np.random.default_rng(seed); na,nz_=180,46; a=np.linspace(0,2*np.pi,na,endpoint=False)[:,None]; q=np.linspace(0,1,nz_)[None]; ph=r.uniform(0,6.28,9); k=np.minimum(q/.72,1); lip=np.clip((q-.72)/.28,0,1); R=Rb*(np.clip(k/.16,0,1)**.45)*(1+.10*np.sin(k*3)-.10*k**3)+.075*np.sin(lip*2.2)
    fo=.5*np.abs(np.sin(a*7.5+ph[0]+.8*np.sin(a*3+ph[1])+k*1.5))+.3*np.abs(np.sin(a*13+ph[2]-k*2.5))+.2*np.sin(a*29+ph[3]+k*4); R=R*(1+.05*np.sin(2*a+ph[4])+.04*np.sin(3*a+ph[5]))+(fo-.5)*.030*np.clip(k*2,0,1)*(.5+k); z=Hb*(k**1.15)*(1+.05*np.sin(2*a+ph[6])+.03*np.sin(5*a+ph[7]))-.10*lip**1.6*(1+.5*np.sin(4*a+ph[8]))+.03*np.sin(lip*3.1)
    V=np.stack([R*np.cos(a),R*np.sin(a),np.maximum(z,.001)],-1).reshape(-1,3); F=[[i*nz_+j,((i+1)%na)*nz_+j,((i+1)%na)*nz_+j+1,i*nz_+j+1] for i in range(na) for j in range(nz_-1)]; return _mesh(f'敞口垃圾袋{seed}',V,F,[0]*len(F),np.zeros((len(F)*4,2)),(m,),(0,))
def build(loc=(0,0,0),rz=0,kind='bundle',seed=0,n=None,parent=None):
    e=D.objects.new('旧钱_'+kind,None); e.empty_display_size=.03; bpy.context.scene.collection.objects.link(e); e.location=loc; e.rotation_euler=(0,0,rz); e.parent=parent; r=random.Random(seed)
    if kind in('bundle','mid','far'): ME=meshes('near' if kind=='bundle' else kind); me=ME[seed%len(ME)]; _put(me,e,(0,0,-min(v.co.z for v in me.vertices)),name='钱捆_'+kind)
    elif kind=='loose': _put(loose()[seed%12],e,name='散票')
    elif kind=='loose_pile':
        for i in range(n or 12): _put(loose()[r.randrange(12)],e,(r.gauss(0,.06),r.gauss(0,.05),.0012*i),Matrix.Rotation(r.uniform(0,6.28),3,'Z')@Matrix.Rotation(math.pi*(r.random()<.0),3,'X'),'散票')
    elif kind=='bag': _put(_bag(seed),e,name='敞口垃圾袋'); _heap(e,n or 60,meshes(),lambda x,y:x*x+y*y<.225**2,lambda x,y:.13+0*x,seed,lambda x,y:.40-1.6*(x*x+y*y))
    elif kind=='crate':
        import dress13 as Q; b=Q.put('plastic_crate_01',(0,0,0)); b.parent=e; bpy.context.view_layer.update(); P=[e.matrix_world.inverted()@o.matrix_world@Vector(v) for o in b.children for v in o.bound_box]; hx,hy=(max(abs(p[i]) for p in P) for i in(0,1)); top=max(p.z for p in P)
        _heap(e,n or 70,meshes(),lambda x,y:(np.abs(x)<hx-.03)&(np.abs(y)<hy-.03),lambda x,y:max(.02,top-.10)+0*x,seed,lambda x,y:top+.035-.6*(x*x+y*y))
        for i in range(5): _put(loose()[r.randrange(12)],e,(r.uniform(-.1,.1),r.uniform(-.08,.08),top+.06),Matrix.Rotation(r.uniform(0,6.28),3,'Z'),'散票')
    return e
