"""render script"""
import bpy,os,sys,math,random,subprocess
import numpy as np
from mathutils import Vector,Matrix,Euler
from mathutils.bvhtree import BVHTree
HERE=os.path.dirname(os.path.abspath(__file__)); DL='/opt/work/dl_folder'; TX='/opt/work/tmp_folder/tex'; PY='/opt/venv/bin/python'
bpy.ops.wm.read_factory_settings(use_empty=True); D=bpy.data; S=bpy.context.scene; S.unit_settings.system='METRIC'
for a in('Paper001','Paper005','Fabric030'):
    if not os.path.exists(f'{DL}/{a}/{a}_2K-JPG_Displacement.jpg'):
        os.makedirs(DL,exist_ok=True); subprocess.run(['curl','-sSL','-o',f'{DL}/{a}.zip',f'https://ambientcg.com/get?file={a}_2K-JPG.zip'],check=True); subprocess.run(['unzip','-qo',f'{DL}/{a}.zip','-d',f'{DL}/{a}'],check=True)
TS=os.path.join(HERE,'build_s09_prop_folder_tex.py')
if not os.path.exists(TX+'/net.png') or os.path.getmtime(TX+'/net.png')<os.path.getmtime(TS): subprocess.run([PY,TS,TX,DL],check=True)
C=D.collections.new('S09_folder'); S.collection.children.link(C); PX='S09_folder_'
def link(o,parent=None):
    C.objects.link(o)
    if parent: o.parent=parent
    return o
def empty(n,parent=None,size=.03): o=D.objects.new(PX+n,None); o.empty_display_size=size; return link(o,parent)
ROOT=empty('ROOT',size=.1); FOLDER=empty('FOLDER',ROOT)

def img(f,data=False):
    i=D.images.get(f) or D.images.load(f'{TX}/{f}'); i.colorspace_settings.name='Non-Color' if data else 'sRGB'; return i
class M:
    """render script"""
    def __init__(s,name,col=(.8,.8,.8),rough=.6,**k):
        s.m=D.materials.new(PX+name); s.m.use_nodes=True; s.nt=s.m.node_tree; s.b=s.nt.nodes['Principled BSDF']; s.col=s.v3(col); s.rough=s.val(rough); s.n=None; s.uv=None
        for a,b in k.items(): s.b.inputs[a.replace('_',' ')].default_value=b
    def nd(s,t,**k):
        n=s.nt.nodes.new('ShaderNode'+t)
        for a,b in k.items(): setattr(n,a,b)
        return n
    def lk(s,a,b): s.nt.links.new(a,b)
    def v3(s,c): n=s.nd('RGB'); n.outputs[0].default_value=(*c,1); return n.outputs[0]
    def val(s,v): n=s.nd('Value'); n.outputs[0].default_value=v; return n.outputs[0]
    def tex(s,f,data=False,scale=None,uv='UVMap',ext='EXTEND',rot=0):
        t=s.nd('TexImage',interpolation='Cubic',extension='REPEAT' if scale else ext); t.image=img(f,data); u=s.nd('UVMap',uv_map=uv); o=u.outputs[0]
        if scale: mp=s.nd('Mapping'); mp.inputs['Scale'].default_value=(*scale,1); mp.inputs['Rotation'].default_value=(0,0,rot); s.lk(o,mp.inputs[0]); o=mp.outputs[0]
        s.lk(o,t.inputs[0]); return t
    def sep(s,sock): n=s.nd('SeparateColor'); s.lk(sock,n.inputs[0]); return n.outputs
    def mix(s,f,a,b,mode='MIX'):
        n=s.nd('Mix',data_type='RGBA',blend_type=mode);
        for k,x in((0,f),(6,a),(7,b)):
            if isinstance(x,(int,float)): n.inputs[k].default_value=x
            elif isinstance(x,tuple): n.inputs[k].default_value=(*x,1)
            else: s.lk(x,n.inputs[k])
        return n.outputs[2]
    def mth(s,op,a,b=0.0,clamp=False):
        n=s.nd('Math',operation=op,use_clamp=clamp)
        for i,x in enumerate((a,b)):
            if isinstance(x,(int,float)): n.inputs[i].default_value=x
            else: s.lk(x,n.inputs[i])
        return n.outputs[0]
    def bump(s,h,dist,st=1.0):
        n=s.nd('Bump'); n.inputs['Strength'].default_value=st; n.inputs['Distance'].default_value=dist; s.lk(h,n.inputs['Height'])
        if s.n: s.lk(s.n,n.inputs['Normal'])
        s.n=n.outputs[0]
    def done(s):
        s.lk(s.col,s.b.inputs['Base Color']); s.lk(s.rough,s.b.inputs['Roughness'])
        if s.n: s.lk(s.n,s.b.inputs['Normal'])
        return s.m
BLACK=(.020,.018,.021); PENC=(.022,.045,.30); GOLD=(.30,.185,.055)
def pmat(name,w,h,ink=None,ag=None,base=(.80,.785,.74),spot=GOLD,tooth=('crumple.jpg',.17,.00011),rough=.72,fine=.000011,deboss=None,raised=0,spotmetal=0,inkrough=.5,back=False):
    """render script"""
    m=M(name,base,rough); m.b.inputs['Specular IOR Level'].default_value=.38
    if ag: m.col=m.mix(1.0,m.col,m.tex(ag+'_age.jpg').outputs[0],'MULTIPLY')
    m.bump(m.tex(tooth[0],True,(w/tooth[1],h/tooth[1]),rot=hash_(name)%7*.3).outputs[0],tooth[2])
    m.bump(m.tex('tooth.jpg',True,(w/.045,h/.045)).outputs[0],fine)
    if deboss: m.bump(m.tex(deboss,True).outputs[0],.00020)
    if ink:
        r=m.sep(m.tex(ink+'_ink.png',True).outputs[0]); m.col=m.mix(r[0],m.col,BLACK); m.col=m.mix(r[2],m.col,spot); m.col=m.mix(m.mth('MULTIPLY',r[1],.93),m.col,PENC)
        k=m.mth('MAXIMUM',r[0],r[2]); m.rough=m.mth('SUBTRACT',m.rough,m.mth('ADD',m.mth('MULTIPLY',k,rough-inkrough),m.mth('MULTIPLY',r[1],rough-.40)),True)
        if raised: m.bump(k,raised)
        m.bump(m.mth('SUBTRACT',1.0,r[1]),.000035)
        if spotmetal: m.lk(m.mth('MULTIPLY',r[2],spotmetal),m.b.inputs['Metallic'])
    return m.done()
def hash_(s): return sum((i+3)*ord(c) for i,c in enumerate(s))
WHITE=(.80,.79,.755); CREAM=(.80,.755,.655); IVORY=(.79,.75,.67)

def fold(p,deg,L=.034,r=.0006): return ('f',p,math.radians(deg),L,r)
def curl(p,R,to=9.,ease=.01): return ('c',p,1/R,to,ease)
def theta(b,s):
    if b[0]=='f': _,p,a,L,r=b; d=s-p; return .5*a*np.tanh(d/r)*np.exp(-np.abs(d)/L)
    _,p,k,to,e=b; d=np.clip(s-p,0,to); return k*np.where(d<e,d*d/(2*e),d-e/2)
def waves(X,Y,seed,amp,lam):
    g=np.random.default_rng(seed); z=0
    for i in range(9): a=g.uniform(0,math.pi); l=lam*g.uniform(.6,1.7); z=z+np.sin((X*math.cos(a)+Y*math.sin(a))*2*math.pi/l+g.uniform(0,6.28))*g.uniform(.4,1)*(l/lam)
    return amp*z/3
def axis(L,n,extra=()):
    a=list(np.linspace(-L/2,L/2,n+1))
    for p in extra: a=[q for q in a if abs(q-p)>.0052]+[p+d for d in(-.0045,-.0028,-.0016,-.0008,-.0003,.0003,.0008,.0016,.0028,.0045)]
    e=L/2; a=[q for q in a if e-abs(q)>.0015 or e-abs(q)<1e-9]+[-e+.0004,-e+.0011,e-.0004,e-.0011]; return np.array(sorted(set(a)))
SHEETS={}
def sheet(name,w,h,t,mats,bends=(),wave=(.0006,.10),edge=(.0008,.045),seed=0,rc=.0008,n=None,parent=None,rough_edge=.00008,bevel=0,extra=None,origin='c',ground=True,keys=True,flexamp=.006):
    """render script"""
    dx=n or max(.0024,min(.0045,w/40)); fx=[b[1][1] for b in bends if b[1][0]=='f' and b[0]==0]; fy=[b[1][1] for b in bends if b[1][0]=='f' and b[0]==90]
    ax,ay=axis(w,int(w/dx),fx),axis(h,int(h/dx),fy); X,Y=np.meshgrid(ax,ay); U,V=X/w+.5,Y/h+.5; ny,nx=X.shape

    r=max(rc,.0004); cx,cy=np.clip(np.abs(X)-(w/2-r),0,r),np.clip(np.abs(Y)-(h/2-r),0,r); m=np.maximum(cx,cy); q=np.hypot(cx,cy); f=np.where((cx>0)&(cy>0),m/np.maximum(q,1e-9),1)
    x0=X+np.sign(X)*(cx*f-cx); y0=Y+np.sign(Y)*(cy*f-cy); g=np.random.default_rng(seed+900)
    j=lambda s,L:sum(np.sin(s*2*math.pi/l+g.uniform(0,6))*a for l,a in((.021,.5),(.0083,.35),(.0047,.3)))*L
    x0=x0+j(y0,rough_edge)*(np.abs(U-.5)*2)**12*np.sign(X); y0=y0+j(x0,rough_edge)*(np.abs(V-.5)*2)**12*np.sign(Y)
    xx,yy=x0.copy(),y0.copy(); Z=np.zeros_like(X)
    for ang,b in bends:
        c,s_=math.cos(math.radians(ang)),math.sin(math.radians(ang)); s=x0*c+y0*s_; T=np.linspace(s.min()-1e-6,s.max()+1e-6,6000); th=theta(b,T); dT=T[1]-T[0]; Cs=np.cumsum(np.cos(th))*dT; Sn=np.cumsum(np.sin(th))*dT; k=np.interp(0,T,Cs)-0; d=np.interp(s,T,Cs)-k-s; xx+=d*c; yy+=d*s_; Z+=np.interp(s,T,Sn)
    Z+=waves(X,Y,seed,*wave); e=np.exp(-np.minimum(w/2-np.abs(X),h/2-np.abs(Y))/.014); Z+=e*waves(X,Y,seed+50,*edge)
    if extra: Z+=extra(X,Y)
    P=np.dstack([xx,yy,Z]); du=np.gradient(P,axis=1); dv=np.gradient(P,axis=0); N=np.cross(du,dv); N/=np.linalg.norm(N,axis=2,keepdims=True)
    B=P; Tt=P+N*t
    if bevel:
        s1=np.zeros_like(X); s1[0]=s1[-1]=1; s1[:,0]=s1[:,-1]=1; Tt=Tt-N*(bevel*s1)[...,None]; B=B+N*(bevel*s1)[...,None]
    if ground: zz=B[...,2].min(); B=B-[0,0,zz]; Tt=Tt-[0,0,zz]
    if origin=='l': B=B+[w/2,0,0]; Tt=Tt+[w/2,0,0]
    return build(name,B,Tt,U,V,t,mats,parent,keys,flexamp,w,h)
def build(name,B,Tt,U,V,t,mats,parent,keys=True,flexamp=.006,w=1,h=1):
    ny,nx=U.shape; k=ny*nx; I=np.arange(k).reshape(ny,nx); q=np.stack([I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]],-1).reshape(-1,4); ring=np.r_[I[0,:-1],I[:-1,-1],I[-1,:0:-1],I[:0:-1,0]]; m=len(ring); E0,E1=B.reshape(-1,3)[ring],Tt.reshape(-1,3)[ring]; cen=B.reshape(-1,3).mean(0)
    thin=t<.0002; out=(E0+E1)/2-cen; out[:,2]=0; out/=np.linalg.norm(out,axis=1,keepdims=True); Em=(E0+E1)/2+out*t*.18; V3=np.r_[Tt.reshape(-1,3),B.reshape(-1,3),E0,*([] if thin else [Em]),E1]; r=np.arange(m); r2=(r+1)%m; b0=2*k
    F=np.r_[q,q[:,::-1]+k,*[np.stack([b0+j*m+r,b0+j*m+r2,b0+(j+1)*m+r2,b0+(j+1)*m+r],-1) for j in range(1 if thin else 2)]]; mi=np.r_[np.zeros(len(q),int),np.ones(len(q),int),np.full((1 if thin else 2)*m,2)]
    uv=np.c_[U.ravel(),V.ravel()]; uva=np.r_[uv,uv,*[uv[ring]]*(2 if thin else 3)]; o=raw(name,V3,F,mats,uva,mi,parent)
    o['size_mm']=[round(w*1000,1),round(h*1000,1),round(t*1000,2)]
    if keys:
        o.shape_key_add(name='Basis'); a=o.shape_key_add(name='FLEX'); a.slider_min=-1; a.value=0; z=flexamp*(4*(uva[:,0]-.5)**2-.33+.5*(uva[:,1]-.5)*(uva[:,0]-.5)); c=V3.copy(); c[:,2]+=z; a.data.foreach_set('co',(np.round(c*2**20)/2**20).ravel())
    SHEETS[name]=dict(o=o,V=V3,n=k,uv=uva,w=w,h=h); return o
def raw(name,V,F,mats,uv=None,mi=None,parent=None,smooth=True):
    me=D.meshes.new(PX+name); me.from_pydata((np.round(np.asarray(V,float)*2**20)/2**20).tolist(),[],[list(map(int,f)) for f in F])
    for m in(mats if isinstance(mats,(list,tuple)) else [mats]): me.materials.append(m)
    if uv is not None: L=me.uv_layers.new(name='UVMap'); idx=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',idx); L.data.foreach_set('uv',(np.round(np.asarray(uv)*2**17)/2**17)[idx].astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth',[smooth]*len(me.polygons))
    if mi is not None: me.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
    me.update(); return link(D.objects.new(PX+name,me),parent)

PL=[]
def wm(o):
    m=o.matrix_basis.copy()
    while o.parent: o=o.parent; m=o.matrix_basis@m
    return m
def solid(o):
    m=np.array(wm(o)); v=np.empty(len(o.data.vertices)*3); (o.data.shape_keys.key_blocks['DRAPE'].data if o.data.shape_keys and 'DRAPE' in o.data.shape_keys.key_blocks else o.data.vertices).foreach_get('co',v); v=v.reshape(-1,3)@m[:3,:3].T+m[:3,3]
    PL.append((BVHTree.FromPolygons(v.tolist(),[list(p.vertices) for p in o.data.polygons]),v.min(0),v.max(0),o.name)); return v
def top(x,y,skip=()):
    H=np.zeros(len(x))
    for t,lo,hi,n in PL:
        if n in skip: continue
        for i in np.nonzero((x>=lo[0]-1e-4)&(x<=hi[0]+1e-4)&(y>=lo[1]-1e-4)&(y<=hi[1]+1e-4))[0]:
            h=t.ray_cast(Vector((x[i],y[i],2)),Vector((0,0,-1)))[0]
            if h is not None and h.z>H[i]: H[i]=h.z
    return H
def place(name,x,y,yaw,sag=2e-5,gap=.00012,parent=None,it=2500,skip=(),stay=False):
    """render script"""
    d=SHEETS[name]; o=d['o']; V=d['V'][d['n']:2*d['n']]; uv=d['uv'][d['n']:2*d['n']]; c,s=math.cos(math.radians(yaw)),math.sin(math.radians(yaw)); W=np.c_[V[:,0]*c-V[:,1]*s,V[:,0]*s+V[:,1]*c]; H=top(W[:,0]+x,W[:,1]+y,skip); L=V[:,2]
    a=b=0.; f=lambda a,b:float((H-L-a*W[:,0]-b*W[:,1]).max()); best=f(0,0); st=0 if sag else .12
    while st>1e-4:
        imp=False
        for i in range(12): t=i*math.pi/6; v=f(a+st*math.cos(t),b+st*math.sin(t));
        for i in range(16):
            t=i*math.pi/8; aa,bb=a+st*math.cos(t),b+st*math.sin(t); v=f(aa,bb)
            if v<best-1e-7: best,a,b,imp=v,aa,bb,True
        if not imp: st*=.5
    nz=Vector((-a,-b,1)).normalized(); R=Vector((0,0,1)).rotation_difference(nz).to_matrix()@Matrix.Rotation(math.radians(yaw),3,'Z')
    o.matrix_basis=Matrix.Translation((x,y,best+gap))@R.to_4x4(); m=np.array(o.matrix_basis); V0=d['V']@m[:3,:3].T+m[:3,3]; B=V0[d['n']:2*d['n']]
    HH=top(B[:,0],B[:,1],skip); o.matrix_basis.translation.z+=0
    lift=max(0,float((HH-B[:,2]).max())); o.location.z+=lift+gap; V0[:,2]+=lift+gap; B=V0[d['n']:2*d['n']]
    if sag:
        if not o.data.shape_keys: o.shape_key_add(name='Basis')
        nu,nv=max(8,int(d['w']/.005)),max(8,int(d['h']/.005)); gu,gv=np.meshgrid(np.linspace(0,1,nu),np.linspace(0,1,nv)); lx=(gu-.5)*d['w']; ly=(gv-.5)*d['h']; Pw=np.array([[*(m[:2,:2]@np.array([p,q])+m[:2,3])] for p,q in zip(lx.ravel(),ly.ravel())]); Hc=top(Pw[:,0],Pw[:,1],skip).reshape(nv,nu)

        ku=np.sort(np.unique(np.round(uv[:,0],6))); kv=np.sort(np.unique(np.round(uv[:,1],6))); Zr=B[:,2].reshape(len(kv),len(ku)); iu=np.clip(np.searchsorted(ku,gu[0]),0,len(ku)-1); iv=np.clip(np.searchsorted(kv,gv[:,0]),0,len(kv)-1); Zg=Zr[np.ix_(iv,iu)];
        a_,b_=np.clip(uv[:,0]*(nu-1),0,nu-1.001),np.clip(uv[:,1]*(nv-1),0,nv-1.001); D_=np.full((nv,nu),-9.); rz=HH-B[:,2]
        for di in(0,1):
            for dj in(0,1): np.maximum.at(D_,(b_.astype(int)+dj,a_.astype(int)+di),rz)
        lo=np.minimum(np.maximum(Hc-Zg,D_)+gap*2.2,0); z=np.zeros_like(lo)
        for i in range(it): p=np.pad(z,1,mode='reflect',reflect_type='odd'); z=np.maximum(np.minimum((p[:-2,1:-1]+p[2:,1:-1]+p[1:-1,:-2]+p[1:-1,2:])*.25-sag,0),lo)
        for i in range(6): p=np.pad(z,1,mode='edge'); z=np.maximum((p[:-2,1:-1]+p[2:,1:-1]+p[1:-1,:-2]+p[1:-1,2:]+4*z)/8,lo)
        def smp(u,v):
            a,b=np.clip(u*(nu-1),0,nu-1.001),np.clip(v*(nv-1),0,nv-1.001); i,j=a.astype(int),b.astype(int); a,b=a-i,b-j; return (z[j,i]*(1-a)+z[j,i+1]*a)*(1-b)+(z[j+1,i]*(1-a)+z[j+1,i+1]*a)*b
        dz=smp(d['uv'][:,0],d['uv'][:,1]); q=np.maximum(HH+gap-B[:,2]-dz[d['n']:2*d['n']],0); fix=np.zeros(len(dz)); fix[:d['n']]=q; fix[d['n']:2*d['n']]=q
        ny,nx=len(kv),len(ku); I=np.arange(ny*nx).reshape(ny,nx); ring=np.r_[I[0,:-1],I[:-1,-1],I[-1,:0:-1],I[:0:-1,0]]; fix[2*d['n']:]=np.tile(q[ring],(len(dz)-2*d['n'])//len(ring)); dz=dz+fix
        k=o.shape_key_add(name='DRAPE'); k.value=1; loc=d['V']+dz[:,None]*(np.linalg.inv(m[:3,:3])@np.array([0,0,1])); k.data.foreach_set('co',(np.round(loc*2**20)/2**20).ravel())
    if parent: o.parent=parent; o.matrix_basis=wm(parent).inverted()@o.matrix_basis
    if not stay: solid(o)
    return o

W,H,TB=.330,.250,.0014; HS=.032; HX=-W/2
cv=M('COVER',rough=.7); cv.col=cv.tex('cover.jpg').outputs[0]; q=cv.sep(cv.tex('cover_d.jpg',True).outputs[0]); cv.rough=q[1]; cv.bump(cv.tex('crumple.jpg',True,(W/.14,H/.14)).outputs[0],.00022); cv.bump(q[0],.00022); cv.b.inputs['Specular IOR Level'].default_value=.35; COVER=cv.done()
inn=M('INNER',rough=.8); inn.col=inn.tex('inner.jpg').outputs[0]; q=inn.sep(inn.tex('inner_d.jpg',True).outputs[0]); inn.bump(q[0],.0002); INNER=inn.done()
pu=M('PULP',(.40,.215,.135),.95); pu.bump(pu.tex('tooth.jpg',True,(60,60)).outputs[0],.0004); PULP=pu.done()
def boardz(X,Y):
    x=X+W/2; z=.0066*np.sin(np.pi*np.clip(x/W,0,1))*(1-.30*(2*Y/H)**2)-.0026*np.exp(-((x-.249)/.028)**2)*np.abs(2*Y/H)**4
    z-=.0010*np.exp(-((x-.249)/.0045)**2)*np.exp(-(H/2-np.abs(Y))/.0022); d=x-.330+(-Y-H/2)+.034; z+=np.where(d>0,.42*d*np.tanh(d/.004),0)*.75; d=x-.330+(Y-H/2)+.012; z-=np.where(d>0,.55*d,0); return z
LID=empty('LID',FOLDER)
lid=sheet('COVER',W,H,TB,[COVER,INNER,PULP],[],wave=(.0005,.13),edge=(.0007,.03),seed=3,rc=.0042,n=.0040,rough_edge=.00030,bevel=.00035,extra=boardz,origin='l',ground=False,keys=False); lid.parent=LID
base=sheet('BASE',W,H,TB,[INNER,COVER,PULP],[],wave=(.0003,.15),edge=(.0004,.04),seed=4,rc=.0042,n=.0085,rough_edge=.00030,bevel=.00035,parent=FOLDER,keys=False); base.location.z=.0011; solid(base)

rr=random.Random(8); COL=[pmat(f'STUFF{i}',.28,.216,None,'plain',c,tooth=('crumple.jpg',.2,.0003)) for i,c in enumerate((WHITE,(.78,.76,.70),CREAM,(.79,.66,.30),(.72,.50,.46),(.52,.36,.20)))]; NS=36; Z0=.0030; TT=.0290
STF=[]
for i in range(NS):
    k=i/(NS-1); big=rr.random(); w,h=(rr.uniform(.274,.281),rr.uniform(.212,.217)) if big<.6 else (rr.uniform(.20,.25),rr.uniform(.15,.20)); c=rr.choice([0,0,0,1,1,2,2,3,4,5]); cx=min(HX+.006+w/2+rr.uniform(.004,.075)*(.4+k),W/2+rr.choice([.004,.012,.020,.030,.046])*(.5+.5*k)-w/2); cy=rr.uniform(-1,1)*(.250-h)*.42-.002; yaw=rr.gauss(0,1.9); t=rr.choice([.00012,.00012,.00012,.0003])
    def ex(X,Y,k=k,cx=cx,s=i):
        u=(X+cx-HX)/W; fan=.35+.65*np.clip(u,0,1.1)**1.5; return k*TT*(.86+.30*np.sin(np.pi*np.clip(u,0,1)))*(.80+.2*fan)+waves(X,Y,400+s,.00020,.09)*(.4+1.3*np.clip(u,0,1.2)**3)
    o=sheet(f'STUFF{i:02d}',w,h,t,[COL[c],COL[c],COL[c]],[(rr.choice([0,30,-30]),curl(w/2-.035,rr.choice([.16,.25,.35,.5])))] if rr.random()<.6 else [],wave=(.00006,.10),edge=(.00055*(.4+k),.05),seed=60+i,n=.012,extra=ex,ground=False,keys=False); o.location=(cx,cy,Z0+.0001*i); o.rotation_euler.z=math.radians(yaw); STF.append(o)

for a,b,n in((0,13,'STUFF_LOW'),(13,25,'STUFF_MID'),(25,36,'STUFF_TOP')):
    V=[];F=[];U=[];mi=[];off=0
    for o in STF[a:b]:
        m=np.array(o.matrix_basis); d=SHEETS.pop(o.name[len(PX):]); V.append(d['V']@m[:3,:3].T+m[:3,3]); U.append(d['uv']); F+=[[v+off for v in p.vertices] for p in o.data.polygons]; j=int(o.data.materials[0].name[-1]); mi+=[j]*len(o.data.polygons); off+=len(d['V'])
    q=raw(n,np.concatenate(V),F,COL,np.concatenate(U),mi,FOLDER); solid(q)
for o in STF: me=o.data; D.objects.remove(o); D.meshes.remove(me)

TH=('tooth.jpg',.07,.00003)
QB=pmat('QUOTE_BACK',.2159,.2794,None,'quote',WHITE)
sheet('QUOTE',.2159,.2794,.00012,[pmat('QUOTE',.2159,.2794,'quote','quote',WHITE,inkrough=.42),QB,QB],[(90,fold(.2794/2-.0932,-21)),(90,fold(.2794/2-.1863,24)),(45,curl(.128,.05))],wave=(.0007,.11),edge=(.0009,.05),seed=11)
CB=pmat('CHART_BACK',.2794,.2159,None,'chart',WHITE)
sheet('CHART',.2794,.2159,.00012,[pmat('CHART',.2794,.2159,'chart','chart',WHITE,inkrough=.42),CB,CB],[(0,fold(0,20)),(90,fold(0,-15)),(-50,curl(.105,.06)),(225,curl(.135,-.07))],wave=(.0008,.12),edge=(.0011,.05),seed=12)
for a,sd,bd in(('A',13,[(20,curl(-.02,1.1)),(-40,curl(.088,.09))]),('B',14,[(90,curl(-.05,.85)),(52,curl(.094,-.05))])):
    b=pmat('INVITE_BACK'+a,.127,.1778,None,'invite'+a,IVORY,tooth=TH); sheet('INVITE_'+a,.127,.1778,.00042,[pmat('INVITE_'+a,.127,.1778,'invite','invite'+a,IVORY,tooth=TH,raised=.00006,inkrough=.35,spotmetal=.75,spot=(.62,.40,.15)),b,b],bd,wave=(.00025,.14),edge=(.0003,.06),seed=sd,rc=.0010,bevel=.00006,flexamp=.003)
RB=[pmat(f'REPLY_BACK{i}',.127,.0889,None,f'reply{i}',CREAM,tooth=TH) for i in range(4)]; r=random.Random(3)
for i in range(14):
    j=i%4; bd=[(r.choice([0,15,-20]),curl(-.03,r.choice([.45,-.6,.9]))),(r.choice([40,-40,140,220]),curl(r.uniform(.054,.064),r.choice([.045,-.06,.08])))][:1+(i%3>0)]
    sheet(f'REPLY_{i:02d}',.127,.0889,.00034,[pmat(f'REPLY_{i:02d}',.127,.0889,f'reply{i:02d}',f'reply{j}',CREAM,tooth=TH,raised=.00004),RB[j],RB[j]],bd,wave=(.00022,.10),edge=(.0003,.05),seed=20+i,rc=.0009,bevel=.00005,n=.0042,keys=False)
MB=pmat('MENU_BACK',.1016,.2032,None,'menu',IVORY,tooth=('tooth.jpg',.05,.000045)); MENU=sheet('MENU',.1016,.2032,.0009,[pmat('MENU',.1016,.2032,'menu','menu',IVORY,tooth=('tooth.jpg',.05,.000045),deboss='menu_h.png',rough=.8,inkrough=.6,spot=(.27,.155,.045)),MB,MB],[(78,curl(-.11,1.5)),(-35,curl(.080,.11))],wave=(.00018,.13),edge=(.0002,.07),seed=40,rc=.0011,bevel=.00015,n=.0026,flexamp=.0018)
for i,c in enumerate(((.82,.66,.10),(.80,.64,.09),(.80,.30,.38),(.82,.67,.12))):
    b=pmat(f'STICKY_BACK{i}',.076,.076,None,f'sticky{i}',c); sheet(f'STICKY_{i}',.076,.076,.0001,[pmat(f'STICKY_{i}',.076,.076,f'sticky{i}',f'sticky{i}',c,rough=.78),b,b],[(270+(-8,5,0,12)[i],curl(-.018,(.10,.075,.14,.09)[i]))],wave=(.00012,.06),edge=(.0002,.04),seed=44+i,rc=.0005,n=.0030,keys=False)
RC=[pmat(f'RECEIPT{i}',.079,.19,f'receipt{i}',f'receipt{i}',(.79,.785,.76),rough=.48) for i in range(3)]; RCB=pmat('RECEIPT_BACK',.079,.19,None,'receipt1',(.78,.775,.75))

CLIP=empty('CLIPPED_CARDS',ROOT)
b1=pmat('BAND_BACK',.0889,.0508,None,'band',(.78,.77,.74),tooth=TH); bd=sheet('CARD_BAND',.0889,.0508,.00034,[pmat('CARD_BAND',.0889,.0508,'band','band',(.80,.79,.76),spot=(.33,.02,.03),tooth=('tooth.jpg',.2,.00002),rough=.35),b1,b1],[(10,curl(-.02,6))],wave=(.0001,.08),edge=(.0001,.05),seed=51,rc=.0007,bevel=.00005,parent=CLIP,keys=False); bd.location=(.0045,-.004,.0011); bd.rotation_euler.z=math.radians(-3.5)
b2=pmat('QUARTET_BACK',.0889,.0508,None,'quartet',IVORY,tooth=TH); qt=sheet('CARD_QUARTET',.0889,.0508,.00042,[pmat('CARD_QUARTET',.0889,.0508,'quartet','quartet',IVORY,tooth=('tooth.jpg',.05,.00004),raised=.00006),b2,b2],[(-30,curl(.026,.10))],wave=(.0001,.08),edge=(.0001,.05),seed=52,rc=.0007,bevel=.00005,parent=CLIP,keys=False); qt.location=(-.003,.002,.0021); qt.rotation_euler.z=math.radians(2.2)
st=M('STEEL',(.56,.56,.57),.27,Metallic=1.0); STEEL=st.done()
def tube(name,P,r,mat,parent=None,n=10,cap=True,closed=False):
    P=np.array(P,float); T=np.gradient(P,axis=0) if not closed else np.roll(P,-1,0)-np.roll(P,1,0); T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-12; u=np.cross(T[0],[0.12,.3,1]); u/=np.linalg.norm(u); V=[];R=np.broadcast_to(np.asarray(r,float),(len(P),))
    for i in range(len(P)):
        u=u-T[i]*u.dot(T[i]); u/=np.linalg.norm(u); v=np.cross(T[i],u)
        for a in range(n): t=2*math.pi*a/n; V.append(P[i]+R[i]*(math.cos(t)*u+math.sin(t)*v))
    m=len(P); F=[(i*n+a,i*n+(a+1)%n,((i+1)%m)*n+(a+1)%n,((i+1)%m)*n+a) for i in range(m if closed else m-1) for a in range(n)]
    if cap and not closed: F+=[tuple(range(n-1,-1,-1)),tuple((m-1)*n+a for a in range(n))]
    return V,F
arc=lambda cx,cy,r,a,b,n=22:[(cx+r*math.cos(math.radians(a+(b-a)*i/n)),cy+r*math.sin(math.radians(a+(b-a)*i/n))) for i in range(n+1)]
seg=lambda p,q,n=16:[(p[0]+(q[0]-p[0])*i/n,p[1]+(q[1]-p[1])*i/n) for i in range(n)]
g=seg((-4,3),(-4,-11))+arc(0,-11,4,180,360)+seg((4,-11),(4,12))+arc(.5,12,3.5,0,180)+seg((-3,12),(-3,-6))+arc(-.2,-6,2.8,180,360)+seg((2.6,-6),(2.6,5))+[(2.6,5)]
P=[]; n1=17+22+17
for i,(x,y) in enumerate(g):
    s=0 if y<8 and i<n1+12 else 1 if y<8 else max(0,min(1,((8-0)*0+ (i-(n1+3))/(22+3)))) ; s=s*s*(3-2*s); P.append((x/1000,y/1000,(.00315*(1-s)+.00050*s)))
V,F=tube('c',P,.00046,STEEL); clip=raw('PAPERCLIP',V,F,STEEL,None,None,CLIP); clip.location=(-.0365,.0150,0); clip.rotation_euler.z=math.radians(5)

place('CHART',.150,.020,-6,3e-5); place('INVITE_B',.128,-.070,-19,0)

v=SHEETS['COVER']; k=v['n']; Vb=v['V'][k:2*k]; sel=Vb[:,0]>.012; Vb=Vb[sel]; lo,hi=-.10,.5
for i in range(22):
    ph=(lo+hi)/2; x=HX+Vb[:,0]*math.cos(ph)-Vb[:,2]*math.sin(ph); z=HS+Vb[:,0]*math.sin(ph)+Vb[:,2]*math.cos(ph)
    if i==0 or True: ok=np.all(top(x,Vb[:,1])<=z-.0001)
    if ok: hi=ph
    else: lo=ph
PHI=hi; LID.location=(HX,0,HS); LID.rotation_euler=(0,-PHI,0); print('封面角度',round(math.degrees(PHI),2)); solid(lid)

cl=M('SPINE_CLOTH',(.085,.030,.026),.85); cl.b.inputs['Sheen Weight'].default_value=.12; wv=cl.tex('weave.jpg',True,(1,1)).outputs[0]; cl.bump(wv,.0002); cl.col=cl.mix(cl.mth('MULTIPLY',wv,.5),cl.col,(.20,.085,.065)); CLOTH=cl.done()
pz=[(.016,0.0004),(.001,.0004),(-.0008,.0012)]
for i in range(3): z0=.0016+i*(HS-.002)/3; dz=(HS-.002)/3; pz+=[(-.0045,z0+dz*.16),(-.0072,z0+dz*.42),(-.0076,z0+dz*.5),(-.0070,z0+dz*.58),(-.0042,z0+dz*.84),(-.0012,z0+dz)]
pz=np.array(pz);
def cat(P,n):
    P=np.array(P,float); Q=np.r_[[2*P[0]-P[1]],P,[2*P[-1]-P[-2]]]; o=[]
    for i in range(1,len(Q)-2):
        a,b,c,d=Q[i-1:i+3]
        for t in np.linspace(0,1,n,endpoint=False): o.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    o.append(Q[-2]); return np.array(o)
pz=np.r_[cat(pz,4),[(.0002,HS+.0012)]]; ys=np.linspace(-H/2+.0012,H/2-.0012,52); L=np.r_[0,np.cumsum(np.hypot(*np.diff(pz,axis=0).T))]; U,Vv=np.meshgrid(ys/.05,L/.05,indexing='ij'); Yg=np.repeat(ys[:,None],len(pz),1); w=waves(Yg,np.broadcast_to(L*3,Yg.shape),77,.0006,.06)*np.clip(L/.02,0,1)*np.clip((L[-1]-L)/.01,0,1); B=np.dstack([HX+pz[:,0]+w,Yg,.0002+pz[:,1]+w*.4]); N=np.cross(np.gradient(B,axis=0),np.gradient(B,axis=1)); N/=np.linalg.norm(N,axis=2,keepdims=True)
sp_=build('SPINE',B,B+N*.0006,U,Vv,.0006,[CLOTH,CLOTH,CLOTH],FOLDER,keys=False)

yy=np.linspace(-H/2+.001,H/2-.001,90); xs=np.array([-.0006,.0004,.002,.005,.009,.013,.0163,.0172]); X,Y=np.meshgrid(xs,yy); T0=SHEETS['COVER']; bv=BVHTree.FromPolygons(T0['V'].tolist(),[p.vertices[:] for p in lid.data.polygons]); Z=np.zeros_like(X)
for i in np.ndindex(X.shape): h=bv.ray_cast(Vector((max(.0008,X[i]),Y[i]*.995,1)),Vector((0,0,-1)))[0]; Z[i]=h.z+.00005 if h else 0
X=X+(X>.016)*waves(Y,Y,5,.0004,.02); B=np.dstack([X,Y,Z]); build('COVER_TAPE',B,B+[0,0,.00045],Y/.05,X/.05,.00045,[CLOTH]*3,LID,keys=False)

el=M('ELASTIC',(.030,.027,.028),.75); el.b.inputs['Sheen Weight'].default_value=.25; wa=el.nd('TexWave',wave_type='BANDS',bands_direction='Y'); wa.inputs['Scale'].default_value=1.0; u=el.nd('UVMap',uv_map='UVMap'); mp=el.nd('Mapping'); mp.inputs['Scale'].default_value=(1,260,1); el.lk(u.outputs[0],mp.inputs[0]); el.lk(mp.outputs[0],wa.inputs[0]); el.bump(wa.outputs[1],.00018); wa2=el.nd('TexWave',wave_type='BANDS',bands_direction='X'); mp2=el.nd('Mapping'); mp2.inputs['Scale'].default_value=(2.6,1,1); el.lk(u.outputs[0],mp2.inputs[0]); el.lk(mp2.outputs[0],wa2.inputs[0]); el.bump(wa2.outputs[1],.00022); el.col=el.mix(el.mth('MULTIPLY',wa.outputs[1],.45),el.col,(.075,.068,.068)); ELA=el.done()
rb=M('RUBBER',(.52,.44,.33),.6); RUB=rb.done()
def strip(name,P,Wd,wid,t,mats,parent=None,vs=1.0,nw=8,keys=False,soft=None):
    """render script"""
    P=np.array(P,float); Wd=np.array(Wd,float); Wd/=np.linalg.norm(Wd,axis=1,keepdims=True); wid=np.broadcast_to(np.asarray(wid,float),(len(P),)); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; a=np.linspace(-.5,.5,nw+1); B=P[:,None]+Wd[:,None]*(a[None,:]*wid[:,None])[...,None]
    if soft: B=soft(B,a,s)
    N=np.cross(np.gradient(B,axis=1),np.gradient(B,axis=0)); N/=np.linalg.norm(N,axis=2,keepdims=True)+1e-12; U,V=np.meshgrid(a+.5,s*vs); return build(name,B-N*t/2,B+N*t/2,U,V,t,mats,parent,keys=keys)
XB=HX+.249*math.cos(PHI); yy=np.linspace(-H/2+.0004,H/2-.0004,150); zt=np.array([max((PL[-1][0].ray_cast(Vector((XB+dx,y,2)),Vector((0,0,-1)))[0] or Vector((0,0,0))).z for dx in(-.0035,0,.0035)) for y in yy]); zt=np.maximum(zt,cat(np.c_[np.arange(16),zt[::10][:15].tolist()+[zt[-1]]],10)[:150,1]*0)
z1,z2=zt[0]+.0006,zt[-1]+.0006; e=.0011; side=lambda y,za,zb:[(y,za+(zb-za)*i/24) for i in range(1,24)]
yz=[(-.06,.00055),(-.10,.00055),(-H/2+.002,.00055),(-H/2-e*.6,.0009)]+side(-H/2-e,.002,z1-.0016)+[(-H/2-e*.7,z1-.0004)]+[(y,z+.0006) for y,z in zip(yy[1:-1],zt[1:-1])]+[(H/2+e*.7,z2-.0004)]+side(H/2+e,z2-.0016,.002)+[(H/2+e*.6,.0009),(H/2-.002,.00055),(.10,.00055),(.06,.00055)]
yz=np.array(yz); s=np.r_[0,np.cumsum(np.hypot(*np.diff(yz,axis=0).T))]; ss=np.linspace(0,s[-1],300); yz=np.c_[np.interp(ss,s,yz[:,0]),np.interp(ss,s,yz[:,1])]; sn=ss[np.argmin(np.abs(yz[:,0]+.052)+(yz[:,1]<.02)*9)]
wid=.0078*(1-.62*np.exp(-((ss-sn)/.0085)**2))*(1+.03*np.sin(ss*90)); P=np.c_[XB+.0011*np.sin(ss*11)+.0016*np.exp(-((ss-sn)/.012)**2),yz]; P[:,2]+=.0004*np.exp(-((ss-sn)/.01)**2); tw=.0*ss; Wd=np.c_[np.ones(len(ss)),0*ss,0*ss]
strip('ELASTIC',P,Wd,wid,.0009,[ELA]*3,FOLDER)
rg=np.random.default_rng(6); V=[];F=[];mi=[]
def addt(v,f,m):
    k=len(V); V.extend(v); F.extend([tuple(i+k for i in q) for q in f]); mi.extend([m]*len(f))
i0=np.argmin(np.abs(ss-sn)); c0=P[i0]
for i in range(16):
    sd=rg.choice([-1,1]); ln=rg.uniform(.0015,.0055); y0=c0[1]+rg.uniform(-.013,.013); x0=c0[0]+sd*rg.uniform(.0010,.0024); z0=c0[2]+rg.uniform(0,.0004); a=rg.uniform(-1.2,1.2); up=rg.uniform(.05,.6); cr=rg.uniform(-320,320); pts=[(x0+sd*math.cos(a+cr*q)*q,y0+math.sin(a+cr*q)*q,z0+up*q*(1-q/ln*.6)) for q in np.linspace(0,ln,9)]; m=int(rg.random()<.4); addt(*tube('',pts,(.00016 if m else .00007),None,n=5),m)
for i in range(6): x0=c0[0]+(i-2.5)*.0006; addt(*tube('',[(x0*1+.0003*math.sin(q*900+i),c0[1]+q,np.interp(c0[1]+q,yy,zt)+.0014) for q in np.linspace(-.011,.011,16)],.00022,None,n=6),1)
raw('ELASTIC_FRAY',V,F,[ELA,RUB],None,mi,FOLDER)

a=np.linspace(0,1,260); th=a*2*math.pi*1.35; R=.036+.022*a+.006*np.sin(3*th); P=np.c_[R*np.cos(th)*1.25,R*np.sin(th),.0045+.004*np.sin(2*th+.5)+.008*np.exp(-((a-.86)/.05)**2)]; Wd=np.c_[.35*np.cos(th),.35*np.sin(th),np.ones(260)*(.9)]; o=strip('ELASTIC_SNAPPED',P,Wd,.0076*(1-.55*np.clip((a-.95)/.05,0,1))*(1-.55*np.clip((.05-a)/.05,0,1)),.0009,[ELA]*3,ROOT); z=min(v.co.z for v in o.data.vertices); o.data.transform(Matrix.Translation((0,0,-z))); o.location=(.0,-.30,0); o.hide_render=True; o.hide_viewport=True; SHEETS.pop('ELASTIC_SNAPPED')

V=[];F=[];mi=[]; co=SHEETS['COVER']['V']; n0=SHEETS['COVER']['n']*2; ed=co[n0:]; ed=ed[ed[:,0]>.05]; dc=np.minimum(np.hypot(ed[:,0]-W,ed[:,1]-H/2),np.hypot(ed[:,0]-W,ed[:,1]+H/2)); pr=np.exp(-dc/.012)+.05; pr/=pr.sum()
for i in rg.choice(len(ed),260,p=pr):
    p=ed[i]; o=np.array([p[0]-W*.6,p[1],0]); o=np.array([1 if W-p[0]<.004 else 0,np.sign(p[1]) if H/2-abs(p[1])<.004 else 0,0.])+rg.normal(0,.45,3); o/=np.linalg.norm(o); ln=rg.uniform(.0005,.0019); b=rg.normal(0,.5,3); addt(*tube('',[p+o*ln*q+b*ln*q*q for q in np.linspace(0,1,5)],.000025,None,n=4),0)
raw('COVER_FUZZ',V,F,[PULP],None,mi,LID)
print('文件夹高',round(max(p[2][2] for p in PL),4))

V=[];F=[];U=[];mi=[];off=0; rq=random.Random(9)
for i in range(7):
    w,h=(.079,.19) if i%3!=1 else (.057,.15); j=i%3; o=sheet('tmp',w,h,.00007,[RC[j],RCB,RCB],[(270,curl(-.02+i*.004,.24-.014*i+rq.uniform(-.02,.02))),(0,curl(-.01,.30))],wave=(.00015,.07),edge=(.0003,.04),seed=70+i,n=.0052,ground=False,keys=False); d=SHEETS.pop('tmp'); v=d['V'].copy(); up=np.abs(v[:,1]-h/2)<.006; v[:,2]-=np.median(v[up][:,2]); v[:,1]+=.095-h/2; a=math.radians(rq.uniform(-3,3)); x,y=v[:,0]+rq.uniform(-.004,.004),v[:,1]-.09; v[:,0],v[:,1]=x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a)+.09; k=i; prev=0
    v[:,2]+=.0011*i*(1-.55*np.exp(-np.abs(v[:,1]-.088)/.02)); F+=[[q+off for q in p.vertices] for p in o.data.polygons]; mi+=[(j if p.material_index==0 else 3) for p in o.data.polygons]; V.append(v); U.append(d['uv']); off+=len(v); me=o.data; D.objects.remove(o); D.meshes.remove(me)
V=np.concatenate(V); V[:,2]-=V[:,2].min(); zt_=V[(np.abs(V[:,1]-.086)<.004)][:,2].max(); rec=raw('RECEIPTS',V,F,RC+[RCB],np.concatenate(U),mi,ROOT)
v,f=tube('',[(-.006,.0865,zt_-.004),(-.0058,.0865,zt_+.0001),(-.005,.0865,zt_+.0003),(.005,.0862,zt_+.0003),(.0058,.0862,zt_+.0001),(.006,.0862,zt_-.004)],.00025,None,n=6); stp=raw('RECEIPTS_STAPLE',v,f,STEEL,None,None,rec)
sheet('RECEIPT_LOOSE',.079,.19,.00007,[RC[0],RCB,RCB],[(270,curl(.01,.12))],wave=(.0002,.07),edge=(.0004,.04),seed=79,n=.0030)

def put(o,x,y,yaw,z=None):
    """render script"""
    o.matrix_basis=Matrix.Translation((x,y,0))@Matrix.Rotation(math.radians(yaw),4,'Z'); V=[]
    for q in [o,*o.children_recursive]:
        if q.type=='MESH': m=np.array(wm(q)); v=np.empty(len(q.data.vertices)*3); q.data.vertices.foreach_get('co',v); V.append(v.reshape(-1,3)@m[:3,:3].T+m[:3,3])
    V=np.concatenate(V); V=V[::max(1,len(V)//4000)]; o.location.z=max(0,float((top(V[:,0],V[:,1])-V[:,2]).max()))+.0001
    for q in [o,*o.children_recursive]:
        if q.type=='MESH': solid(q)

PLAN=[('INVITE_A',.425,.085,-14,0),('RECEIPT_LOOSE',.318,.182,204,1.5e-5),('REPLY_00',.062,-.163,9,0),('REPLY_01',.318,-.185,-24,0),('REPLY_02',.395,-.150,7,0),('REPLY_03',.383,-.158,-3,0),('REPLY_04',.398,-.146,13,0),('QUOTE',.366,.004,6,3e-5),
      ('REPLY_05',.392,-.156,2,0),('REPLY_06',.402,-.149,-8,0),('REPLY_07',.388,-.151,5,0),('REPLY_08',.396,-.160,17,0),('REPLY_09',.120,-.188,-17,0),('REPLY_10',.390,-.147,-1,0),('REPLY_11',.399,-.155,9,0),('REPLY_12',.386,-.152,-13,0),('MENU',.268,-.088,-12,0),('REPLY_13',.030,-.196,31,0)]
for n,x,y,a,g in PLAN:
    place(n,x,y,a,g)
put(rec,.262,.150,-24)
place('STICKY_0',HX+.075,-.070,7,0);
def ride(n,host,lx,ly,yaw):
    h=SHEETS[host]['o']; p=wm(h)@Vector((lx,ly,0)); e=math.degrees(wm(h).to_euler().z); place(n,p.x,p.y,e+yaw,0,parent=h)
o=SHEETS['STICKY_0']['o']; m=wm(o); o.parent=LID; o.matrix_basis=wm(LID).inverted()@m
ride('STICKY_1','QUOTE',.052,.074,-5); ride('STICKY_2','INVITE_A',.015,.045,8); place('STICKY_3',.500,-.185,-21,0)
put(CLIP,-.060,-.176,-8)

mo=MENU; d=SHEETS['MENU']; key=mo.data.shape_keys.key_blocks['Basis'].data; vv=np.empty(len(key)*3); key.foreach_get('co',vv); vv=vv.reshape(-1,3); mb=BVHTree.FromPolygons(vv.tolist(),[p.vertices[:] for p in mo.data.polygons])
def on(x,y): h=mb.ray_cast(Vector((x,y,1)),Vector((0,0,-1))); return h[0],h[1]
sx,sy=.086-.0508,.1016-.184; n=90; gx=np.linspace(-.0165,.0165,n); X,Y=np.meshgrid(gx,gx); R=np.hypot(X*1.0,Y*1.25+.25*X); hh=.62-R/.0118+waves(X,Y,501,.30,.009)+waves(X,Y+.35*X,502,.26,.0045)+.35*np.exp(-((np.hypot(X+.001,Y)-.0070)/.0020)**2); ht=.0008*np.clip(hh,0,1)**.55*(.55+.45*np.clip(hh,0,1.2)); V=[];ix={};F=[]
ok=hh>-.04
for i in range(n-1):
    for j in range(n-1):
        c=[(i,j),(i,j+1),(i+1,j+1),(i+1,j)]
        if all(ok[q] for q in c) and all(sx+X[q]<.0503 and sy+Y[q]>-.1010 for q in c):
            for q in c:
                if q not in ix: p,nn_=on(sx+X[q],sy+Y[q]); ix[q]=len(V); V.append(p+Vector((0,0,ht[q]-(.00004 if hh[q]<=0 else 0))))
            F.append([ix[q] for q in c])
cr=M('CREAM_DRIED',(.76,.67,.49),.5,Subsurface_Weight=.25,Subsurface_Scale=.002); cr.bump(cr.nd('TexNoise').outputs[0],.0001); CRM=cr.done(); raw('MENU_CREAM',V,F,CRM,None,None,mo)
import bmesh
def blob(sub,rad,seed,rough=.25,ang=False):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1); g=np.random.default_rng(seed); V=np.array([v.co[:] for v in bm.verts]); Fc=[[v.index for v in f.verts] for f in bm.faces]; bm.free()
    if ang:
        for i in range(7): a=g.normal(size=3); a/=np.linalg.norm(a); c=g.uniform(.30,.75); q=V@a-c; V-=np.where(q>0,q,0)[:,None]*a
    V=V*(1+rough*(np.sin(V@g.normal(0,3,3)+1)*.4+np.sin(V@g.normal(0,7,3))*.25)[:,None]); return V*np.array(rad),Fc
PIS=[]
for i,c in enumerate(((.30,.36,.075),(.46,.47,.17),(.17,.085,.055))): m=M(f'PISTACHIO{i}',c,.62,Subsurface_Weight=.12,Subsurface_Scale=.001); t=m.nd('TexNoise'); t.inputs['Scale'].default_value=2600; m.bump(t.outputs[0],.00012); PIS.append(m.done())
V=[];F=[];mi=[];g=np.random.default_rng(31)
for i in range(46):
    s=g.choice([.0004,.0007,.0010,.0014,.0019])*g.uniform(.8,1.15)*(1 if i<20 else .5); a=g.uniform(0,6.28); q=abs(g.normal(0,1))*(.0075 if i<34 else .02); x=np.clip(sx+q*math.cos(a)-.002,-.049,.0495); y=np.clip(sy+q*math.sin(a)*1.2+.002,-.1005,.09); p,_=on(x,y)
    v,f=blob(2,(s,s*g.uniform(.6,.95),s*g.uniform(.35,.6)),700+i,.05,True); v=v@np.array(Euler(g.uniform(0,6.28,3)).to_matrix()).T; z=p.z-v[:,2].min()-.05*s+(.0004 if q<.005 else 0); k=len(V); V+=[(p.x+a_[0],p.y+a_[1],z+a_[2]) for a_ in v]; F+=[[b+k for b in e_] for e_ in f]; mi+=[int(g.choice([0,0,1,1,2]))]*len(f)
raw('MENU_PISTACHIO',V,F,PIS,None,mi,mo)

BAG=empty('ALMOND_BAG',ROOT); g=np.random.default_rng(12); NA=11; L3=np.array([-.0068,0,.0068]); rs=np.array([.0056,.0071,.0060]); ce=np.c_[g.normal(0,.010,NA),g.normal(0,.010,NA),np.linspace(.008,.055,NA)]; ax=g.normal(0,1,(NA,3)); ax[:,2]*=.45; ax/=np.linalg.norm(ax,axis=1,keepdims=True)
for it in range(1500):
    ce[:,2]-=.00010; S3=ce[:,None]+ax[:,None]*L3[None,:,None]; dc=np.zeros_like(ce); da=np.zeros_like(ce)
    for i in range(NA):
        for j in range(i+1,NA):
            v=S3[i][:,None]-S3[j][None]; ds=np.linalg.norm(v,axis=2); pn=rs[:,None]+rs[None]-ds
            if pn.max()>0:
                a,b=np.unravel_index(pn.argmax(),pn.shape); n_=v[a,b]/(ds[a,b]+1e-9)*pn[a,b]*.5; dc[i]+=n_; dc[j]-=n_; da[i]+=n_*L3[a]*3e3; da[j]-=n_*L3[b]*3e3
        lo_=(S3[i][:,2]-rs); a=lo_.argmin()
        if lo_[a]<.0008: dc[i,2]+=.0008-lo_[a]; da[i,2]+=(.0008-lo_[a])*L3[a]*6e3
        q=np.hypot(S3[i][:,0],S3[i][:,1])+rs; a=q.argmax(); lim=.0225
        if q[a]>lim: dc[i,:2]-=S3[i][a,:2]/np.hypot(*S3[i][a,:2])*(q[a]-lim)*.6
    ce+=np.clip(dc,-.002,.002)*.6; ax+=np.clip(da,-.1,.1)*.05; ax/=np.linalg.norm(ax,axis=1,keepdims=True)
SG=[]
for i,c in enumerate(((.80,.77,.72),(.74,.50,.50),(.80,.76,.66))): m=M(f'ALMOND{i}',c,.36,Subsurface_Weight=.18,Subsurface_Scale=.002,Coat_Weight=.15,Coat_Roughness=.3); t=m.nd('TexNoise'); t.inputs['Scale'].default_value=420; t.inputs['Detail'].default_value=4; m.bump(t.outputs[0],.00030); t=m.nd('TexNoise'); t.inputs['Scale'].default_value=90; m.bump(t.outputs[0],.0007); SG.append(m.done())
AL=[]
for i in range(NA):
    v,f=blob(4,(1,1,1),800+i,.035); x=v[:,0]; pr=np.sqrt(np.clip(1-x*x,0,1)); s=g.uniform(.94,1.06); sh=1-.16*x; rr_=np.hypot(v[:,1],v[:,2])+1e-9; v=np.c_[x*.0126,v[:,1]*.0078*sh,v[:,2]*.0061*sh]*s; q=Vector((1,0,0)).rotation_difference(Vector(ax[i])).to_matrix()@Matrix.Rotation(g.uniform(0,3),3,'X'); v=v@np.array(q).T+ce[i]; AL.append((v,f)); raw(f'ALMOND_{i:02d}',v,f,SG[int(g.choice([0,0,1,2]))],None,None,BAG)
zmin=min(v[:,2].min() for v,_ in AL); tp=max(v[:,2].max() for v,_ in AL)
bvs=[BVHTree.FromPolygons(v.tolist(),f) for v,f in AL]; NA_,NR=126,74; zn=tp+.006; Tn=zn+.030
pr=np.linspace(0,1,NR); an=np.arange(NA_)*2*math.pi/NA_; nb=int(NR*.62); cz=(zmin+tp)/2; Rc=np.zeros((nb,NA_)); dirs=[]
ph=np.linspace(-math.pi/2,math.pi*.36,nb)
for i in range(nb):
    for j in range(NA_):
        dv=Vector((math.cos(ph[i])*math.cos(an[j]),math.cos(ph[i])*math.sin(an[j]),math.sin(ph[i]))); o_=Vector((0,0,cz)); m_=0
        for b in bvs:
            h=b.ray_cast(o_+dv*.08,-dv)[0]
            if h is not None and (h-o_).dot(dv)>m_: m_=(h-o_).dot(dv)
        Rc[i,j]=m_+.0006; dirs.append(dv)
r=np.maximum(Rc,.0205)
for it in range(260): p=np.pad(r,((1,1),(0,0)),mode='edge'); q=(p[:-2]+p[2:]+np.roll(r,1,1)+np.roll(r,-1,1))*.25; r=np.maximum(q-.00005,Rc)
dirs=np.array(dirs).reshape(nb,NA_,3); B1=dirs*r[...,None]+[0,0,cz]; pl=9; cr_=.50*np.sin(an*7+1.3*np.sin(an*2+1))+.34*np.sin(an*12+1.7*np.sin(an*3))+.24*np.sin(an*4+2);
for i in range(nb): k=max(0,(ph[i]-.15)/(math.pi*.36-.15)); B1[i,:,:2]*=(1+.10*k*cr_)[:,None]
rows=[B1]; top_=B1[-1]; n2=NR-nb
for i in range(1,n2+1):
    u=i/n2; k=u/.42
    if k<=1: e_=k*k*(3-2*k); R=(1-e_)*np.hypot(top_[:,0],top_[:,1])+e_*.0030*(1+.35*cr_); z=top_[:,2]*(1-k)+zn*k
    else: k=(k-1)/(1/.42-1); R=.0030+(.0205*k**.85)*(1+.10*np.sin(an*3+1)); R=R*(1+(.34*k**.5+.05)*cr_); z=zn+(Tn-zn)*(k**.9)*(1-.10*k*np.sin(an*2+.7))+.0022*k*np.sin(an*pl*2+1)-.006*k**3
    rows.append(np.dstack([R*np.cos(an)+.0030*u*u,R*np.sin(an)-.002*u*u,z*np.ones(NA_)])[0][None])
B=np.concatenate(rows); B[...,2]=np.maximum(B[...,2],zmin+.0000); B=np.concatenate([B,B[:,:1]],1); s=np.cumsum(np.r_[0,np.linalg.norm(np.diff(B,axis=0),axis=2).mean(1)]); U,Vv=np.meshgrid(np.linspace(0,1,NA_+1)*22,s/.0066); I=np.arange(B.shape[0]*B.shape[1]).reshape(B.shape[:2]); F=np.stack([I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]],-1).reshape(-1,4)
m=M('NET',(.80,.76,.66),.5,Sheen_Weight=.3); al=m.tex('net.png',True,(1,1)).outputs[0]; m.lk(al,m.b.inputs['Alpha']); m.bump(al,.0002); NET=m.done(); raw('NET_BAG',B.reshape(-1,3),F,NET,np.c_[U.ravel(),Vv.ravel()],None,BAG)
SAT=[]
for n_,c in(('SATIN',(.30,.018,.040)),('RIBBON_IVORY',(.74,.66,.52))):
    m=M(n_,c,.46,Sheen_Weight=.55,Sheen_Roughness=.35); m.b.inputs['Specular IOR Level'].default_value=.32; w_=m.nd('TexWave',wave_type='BANDS',bands_direction='Y'); mp=m.nd('Mapping'); mp.inputs['Scale'].default_value=(1,900,1); m.lk(m.nd('UVMap',uv_map='UVMap').outputs[0],mp.inputs[0]); m.lk(mp.outputs[0],w_.inputs[0]); m.bump(w_.outputs[1],.00002); sel=m.nd('SeparateXYZ'); m.lk(m.nd('UVMap',uv_map='UVMap').outputs[0],sel.inputs[0]); ed_=m.mth('GREATER_THAN',m.mth('ABSOLUTE',m.mth('SUBTRACT',sel.outputs[0],.5)),.455); m.col=m.mix(m.mth('MULTIPLY',ed_,.45),m.col,tuple(x*.45 for x in c)); m.bump(ed_,.00006); SAT.append(m.done())

t=np.linspace(0,4*math.pi,120); strip('BAG_TIE',np.c_[.0041*np.cos(t),.0041*np.sin(t),zn+.0003+.0011*t/12],np.c_[0*t,0*t,1+0*t],.0036,.0001,[SAT[0]]*3,BAG)
for i,(pp) in enumerate(([(0,-.0045,0),(.007,-.010,.003),(.016,-.0095,.005),(.019,-.007,.001),(.012,-.0055,-.0025),(.001,-.0052,0)],[(0,-.0045,0),(-.007,-.0095,.004),(-.015,-.0085,.004),(-.0175,-.006,-.001),(-.010,-.0055,-.003),(-.001,-.0052,0)],[(0,-.005,0),(.004,-.011,-.003),(.007,-.019,-.011),(.011,-.0225,-.020),(.012,-.026,-.027)],[(0,-.005,0),(-.003,-.012,-.004),(-.009,-.018,-.012),(-.010,-.023,-.021),(-.015,-.0245,-.028)])):
    P=cat(pp,18)+[0,0,zn+.001]; T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); up=np.array([0,-.5,1.0]) if i<2 else np.array([1.,.1,.2]); Wd=up-T*(T@up)[:,None]; strip(f'BAG_BOW{i}',P,Wd,.0058,.0001,[SAT[0]]*3,BAG)
v,f=blob(3,(.0036,.0026,.0030),5,.2); raw('BAG_KNOT',v+[0,-.0052,zn+.0008],f,SAT[0],None,None,BAG)
for k in list(SHEETS):
    if k.startswith('BAG'): SHEETS.pop(k)
for o in BAG.children: o.data.transform(Matrix.Translation((0,0,-zmin)))
put(BAG,-.165,-.180,20)

P=cat([(-.035,-.085,.0275),(-.030,-.112,.0268),(-.026,-.128,.0215),(-.022,-.137,.010),(-.012,-.150,.0060),(.012,-.170,.0052),(.045,-.205,.0060),(.090,-.228,.0040),(.140,-.232,.0050),(.185,-.224,.0035),(.225,-.226,.0045),(.262,-.243,.0028)],34); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; u=s/s[-1]; sm=lambda a,b:np.clip((u-a)/(b-a),0,1)**2*(3-2*np.clip((u-a)/(b-a),0,1)); psi=math.pi*(sm(.34,.50)-sm(.60,.76))+.10*np.sin(s*70); side_=np.cross([0,0,1],T); side_/=np.linalg.norm(side_,axis=1,keepdims=True); nn=np.cross(T,side_); Wd=side_*np.cos(psi)[:,None]+nn*np.sin(psi)[:,None]
WR=.0125; free=u>.30; hw=np.abs(Wd[:,2])*WR/2; hb=np.maximum(top(P[:,0],P[:,1]),np.maximum(top(P[:,0]+side_[:,0]*WR/2,P[:,1]+side_[:,1]*WR/2),top(P[:,0]-side_[:,0]*WR/2,P[:,1]-side_[:,1]*WR/2))); wv_=.0016*(1+np.sin(s*48+1.7*np.sin(s*21)))*sm(.28,.40); z=np.where(P[:,1]>-.127,P[:,2],np.maximum(hb+hw+.0003+wv_,0));
k=(P[:,1]<=-.127);
for i in range(60): z2_=np.convolve(np.pad(z,2,mode='edge'),[.1,.2,.4,.2,.1],'valid'); z=np.where(k,np.maximum(z2_,hb+hw+.0002),P[:,2]);
i0=np.argmax(k); z[:i0]=P[:i0,2]; P[:,2]=z
for i in range(8): P[i0-9:i0+20,2]=np.convolve(np.pad(P[i0-11:i0+22,2],0),[.1,.2,.4,.2,.1],'valid')

def limp(B,a,s):

    T=np.gradient(B[:,5],axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); N=np.cross(B[:,-1]-B[:,0],T); N/=np.linalg.norm(N,axis=1,keepdims=True); S_,A=s[:,None],a[None,:]; L=s[-1]
    cup=(.0011*np.sin(S_*31+.6)+.0005*np.sin(S_*83))*(4*A*A-.5); wr=.00038*np.sin(S_*310+A*7+2.2*np.sin(S_*37))*(.25+.75*np.sin(S_*19+1)**2)+.00030*np.sin(S_*190-A*9+1)*(2*np.abs(A))**2
    B=B+N[:,None]*(cup+wr)[...,None]; w=np.clip((S_-(L-.013))/.013,0,1); B=B+T[:,None]*(w*(2*np.abs(A)-1)*.0055)[...,None]
    H_=top(B[...,0].ravel(),B[...,1].ravel()).reshape(A.shape[1] and B.shape[:2])+.00016; k=B[...,1]<-.1285; B[...,2]=np.where(k,np.maximum(B[...,2],H_),B[...,2]); return B
o=strip('RIBBON_SATIN',P,Wd,WR,.00010,[SAT[0]]*3,FOLDER,nw=10,soft=limp); solid(o)
a=np.linspace(0,1,260); th=a*2*math.pi*5.3; R=.0072+.0065*a**1.4+.0006*np.sin(9*a); P=np.c_[(a-.5)*.105+.004*np.sin(6*a),R*np.cos(th)+.010*np.sin(3*a),R*np.sin(th)]; P[:,2]-=np.interp(a,a,-R)*1-0; Wd=np.c_[np.ones(260),.18*np.sin(th),.18*np.cos(th)]; o=strip('RIBBON_CURL',P,Wd,.0052,.00010,[SAT[1]]*3,ROOT,nw=6); z=min(v.co.z for v in o.data.vertices); o.data.transform(Matrix.Translation((0,0,-z))); put(o,.262,-.246,-10)

for n,d in SHEETS.items():
    if d['o'].parent is None: d['o'].parent=ROOT
bpy.context.view_layer.update()
tot=0; bad=[]
for o in C.all_objects:
    if o.type!='MESH': continue
    tot+=len(o.data.polygons)
    if not o.hide_render:
        z=min((o.matrix_world@v.co).z for v in o.data.vertices)
        if z<-.0002: bad.append((o.name,round(z,4)))
print('面',tot,'物体',len(C.all_objects),'低于0',bad)
for o in C.all_objects:
    if o.type=='MESH': v=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',v); o.data.vertices.foreach_set('co',np.round(v*2**20)/2**20)
for i in list(D.images):
    if i.users: i.pack()
    else: D.images.remove(i)
for i in D.images: i.filepath=''; i.filepath_raw=''
OUT=os.environ.get('OUT',os.path.join(HERE,'s09_prop_folder.blend')); D.orphans_purge(do_recursive=True); bpy.context.preferences.filepaths.save_version=0; bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True); print('存',OUT,round(os.path.getsize(OUT)/1e6,2),'MB')
