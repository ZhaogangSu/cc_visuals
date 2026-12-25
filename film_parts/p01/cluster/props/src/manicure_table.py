"""render script"""
import bpy,bmesh,math,random,sys,os,json
import numpy as np
from mathutils import Vector as V,Matrix,Quaternion,Euler,noise as mn
HERE=os.path.dirname(os.path.abspath(__file__)); TEX=os.path.join(HERE,'manicure_table_tex')+'/'
TOP=.75; TZ=.0118; rad=math.radians; pi=math.pi
C=root=None; R=random.Random(26); N_=np.random.default_rng(26); MT={}; ME={}

def link(o,parent=None): C.objects.link(o); o.parent=parent or root; return o
def ob(n,me,mats=(),loc=(0,0,0),rot=(0,0,0),parent=None):
    o=bpy.data.objects.new(n,me); link(o,parent); o.location=loc
    if isinstance(rot,Quaternion): o.rotation_mode='QUATERNION'; o.rotation_quaternion=rot
    else: o.rotation_euler=rot
    if me and not me.materials:
        for m in (mats if isinstance(mats,(list,tuple)) else [mats]): me.materials.append(m)
    return o
def T(x,y,z=0): return V((x/100,y/100,TOP+z))
def empty(n,loc,rot=(0,0,0)):
    e=bpy.data.objects.new(n,None); link(e); e.empty_display_size=.01; e.location=loc
    if isinstance(rot,Quaternion): e.rotation_mode='QUATERNION'; e.rotation_quaternion=rot
    else: e.rotation_euler=rot
    return e
def mesh(n,vs,fs,uv=None,mi=None,smooth=True,recalc=False):
    me=bpy.data.meshes.new(n); me.from_pydata([tuple(map(float,v)) for v in vs],[],[tuple(map(int,f)) for f in fs])
    if uv is not None: me.uv_layers.new(name='UV').data.foreach_set('uv',np.asarray(uv,np.float32).ravel())
    if mi is not None: me.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
    if smooth is True: me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
    elif smooth is not False: me.polygons.foreach_set('use_smooth',np.asarray(smooth,bool))
    if recalc:
        b=bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(me); b.free()
    me.validate(); me.update(); return me
def ss(x,a,b): t=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return t*t*(3-2*t)
def chaikin(p,it=2):
    p=[np.array(q,float) for q in p]
    for _ in range(it):
        q=[p[0]]
        for a,b in zip(p,p[1:]): q+=[a*.75+b*.25,a*.25+b*.75]
        p=q+[p[-1]]
    return p
def lathe(n,prof,seg=64,it=2,sq=0,rk=.0085,flute=None,mi=None,smooth=True):
    """render script"""
    p=chaikin(prof,it) if it else [np.array(q,float) for q in prof]; A=np.arange(seg)*2*pi/seg; vs=[]; rows=[]; ln=0; vv=[]
    for i,(r,z) in enumerate(p):
        if i: ln+=math.hypot(*(p[i]-p[i-1]))
        vv.append(ln)
        if abs(r)<2e-5: rows.append([len(vs)]*seg); vs.append((0,0,z)); continue
        k=np.ones(seg)
        if sq: q=2+sq*float(ss(r,rk-.002,rk+.002)); k=(np.abs(np.cos(A))**q+np.abs(np.sin(A))**q)**(-1/q)
        rr=r*k
        if flute and flute[2]<z<flute[3]: rr=rr-flute[1]*(.5+.5*np.cos(A*flute[0]))**3*min(1,(z-flute[2])/.001,(flute[3]-z)/.001)
        rows.append(list(range(len(vs),len(vs)+seg))); vs+=[(a*math.cos(t),a*math.sin(t),z) for a,t in zip(rr,A)]
    fs=[];uv=[];m=[]
    for j,(a,c) in enumerate(zip(rows,rows[1:])):
        for i in range(seg):
            k=(i+1)%seg; f=[a[i],a[k],c[k],c[i]]; u=[(i/seg,vv[j]),((i+1)/seg,vv[j]),((i+1)/seg,vv[j+1]),(i/seg,vv[j+1])]
            if a[0]==a[1]: f=f[1:]; u=u[1:]; f=[a[0],c[k],c[i]]; u=[u[0],((i+1)/seg,vv[j+1]),(i/seg,vv[j+1])]
            elif c[0]==c[1]: f=[a[i],a[k],c[0]]; u=u[:3]
            fs.append(f); uv+=u; m.append(mi(p[j],p[j+1]) if mi else 0)
    return mesh(n,vs,fs,uv,m,smooth)
def sweep(n,path,hw,ht,ex=2.,seg=20,up=(0,0,1),closed=False,mi=None):
    """render script"""
    P=np.array(path,float); k=len(P); hw=np.broadcast_to(np.asarray(hw,float),(k,)); ht=np.broadcast_to(np.asarray(ht,float),(k,)); ex=np.broadcast_to(np.asarray(ex,float),(k,)); vs=[];rows=[]; A=np.arange(seg)*2*pi/seg
    if closed: t=np.roll(P,-1,0)-np.roll(P,1,0)
    else: t=np.gradient(P,axis=0)
    t/=np.linalg.norm(t,axis=1)[:,None]; u=np.array(up,float); prev=None
    for i in range(k):
        s=np.cross(t[i],u) if prev is None else np.cross(t[i],prev)
        if np.linalg.norm(s)<1e-6: s=np.cross(t[i],(1,0,0))
        s/=np.linalg.norm(s); nn=np.cross(s,t[i]); prev=None if up!=(0,0,1) and False else (nn if len(path)>60 else None)
        if prev is None and abs(np.dot(t[i],u))>.98: pass
        c,s_=np.cos(A),np.sin(A); e=2/ex[i]; x=np.sign(c)*np.abs(c)**e*hw[i]; y=np.sign(s_)*np.abs(s_)**e*ht[i]
        rows.append(list(range(len(vs),len(vs)+seg))); vs+=list(P[i]+x[:,None]*s+y[:,None]*nn)
    fs=[];m=[]
    for j in range(k if closed else k-1):
        a,c=rows[j],rows[(j+1)%k]
        for i in range(seg): fs.append((a[i],a[(i+1)%seg],c[(i+1)%seg],c[i])); m.append(mi(j/(k-1)) if mi else 0)
    if not closed:
        for r,q,d in((rows[0],P[0],1),(rows[-1],P[-1],-1)):
            vs.append(q); x=len(vs)-1
            for i in range(seg): fs.append((x,r[(i+1)%seg],r[i]) if d>0 else (x,r[i],r[(i+1)%seg])); m.append(mi(0. if d>0 else 1.) if mi else 0)
    return mesh(n,vs,fs,None,m,True,recalc=True)
def shell(n,G,th,mi=None,uvf=None):
    """render script"""
    G=np.asarray(G,float); a,b=G.shape[:2]; du=np.gradient(G,axis=0); dv=np.gradient(G,axis=1); nr=np.cross(du,dv); nr/=np.linalg.norm(nr,axis=2)[...,None]+1e-12; H=G-nr*(np.asarray(th)[...,None] if np.ndim(th) else th)
    vs=np.concatenate([G.reshape(-1,3),H.reshape(-1,3)]); I=lambda i,j,k=0:i*b+j+k*a*b; fs=[];m=[];uv=[]; U=uvf or (lambda i,j:(i/(a-1),j/(b-1)))
    for i in range(a-1):
        for j in range(b-1):
            q=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]; mm=mi(i/(a-1),j/(b-1)) if mi else 0
            fs.append([I(*x) for x in q]); uv+=[U(*x) for x in q]; m.append(mm); q=q[::-1]; fs.append([I(*x,1) for x in q]); uv+=[U(*x) for x in q]; m.append(0 if mi else 0)
    E=[(i,0) for i in range(a)]+[(a-1,j) for j in range(1,b)]+[(i,b-1) for i in range(a-2,-1,-1)]+[(0,j) for j in range(b-2,0,-1)]
    for p,q in zip(E,E[1:]+E[:1]): fs.append((I(*q),I(*p),I(*p,1),I(*q,1))); uv+=[U(*q),U(*p),U(*p),U(*q)]; m.append(0)
    return mesh(n,vs,fs,uv,m,True)
def extrude(n,out,h,bev=.0004,mi=None,uvs=None,seg=2):
    """render script"""
    P=np.array(out,float); t=np.roll(P,-1,0)-np.roll(P,1,0); t/=np.linalg.norm(t,axis=1)[:,None]+1e-12; nr=np.column_stack([t[:,1],-t[:,0]]); ar=.5*np.sum(P[:,0]*np.roll(P[:,1],-1)-np.roll(P[:,0],-1)*P[:,1]); nr=nr if ar>0 else -nr; P2=P if ar>0 else P[::-1]; nr=nr if ar>0 else nr[::-1]
    L=[(bev*(1-math.sin(a)),bev*(1-math.cos(a))) for a in np.linspace(0,pi/2,seg+1)]; rings=[(i,z) for i,z in L]+[(i,h-z) for i,z in L[::-1]]; k=len(P2); vs=[]; fs=[]; m=[]; sm=[]
    for i,z in rings: vs+=[(x-nx*i,y-ny*i,z) for (x,y),(nx,ny) in zip(P2,nr)]
    M=mi or (0,0,0)
    for j in range(len(rings)-1):
        for i in range(k): fs.append((j*k+i,j*k+(i+1)%k,(j+1)*k+(i+1)%k,(j+1)*k+i)); m.append(M[1]); sm.append(True)
    fs.append(list(range(k))[::-1]); m.append(M[2]); sm.append(False); fs.append(list(range((len(rings)-1)*k,len(rings)*k))); m.append(M[0]); sm.append(False)
    uv=None
    if uvs: uv=[uvs(vs[i]) for f in fs for i in f]
    return mesh(n,vs,fs,uv,m,sm)
def hair(n,P,r,mat,col=None,loc=(0,0,0),rot=(0,0,0),parent=None):
    """render script"""
    P=np.asarray(P,np.float32); k,m=P.shape[:2]; h=bpy.data.hair_curves.new(n); h.add_curves([m]*k); h.attributes['position'].data.foreach_set('vector',P.ravel())
    a=h.attributes.get('radius') or h.attributes.new('radius','FLOAT','POINT'); a.data.foreach_set('value',np.broadcast_to(np.asarray(r,np.float32),(k,m)).ravel() if np.ndim(r)!=1 else np.repeat(np.asarray(r,np.float32),m))
    if col is not None: a=h.attributes.new('col','FLOAT_COLOR','POINT'); a.data.foreach_set('color',np.repeat(np.column_stack([col,np.ones(k)]),m,0).astype(np.float32).ravel())
    return ob(n,h,mat,loc,rot,parent)
def rr2(w,h,r,k=7):
    o=[]
    for cx,cy,a in((w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)): o+=[(cx+r*math.cos(rad(a+90*i/k)),cy+r*math.sin(rad(a+90*i/k))) for i in range(k+1)]
    return o
def spline(p,k=12):
    p=[np.array(q,float) for q in p]; p=[2*p[0]-p[1]]+p+[2*p[-1]-p[-2]]; o=[]
    for a,b,c,d in zip(p,p[1:],p[2:],p[3:]):
        for i in range(k): t=i/k; o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.array(o+[p[-2]])

def img(n,cs='sRGB'):
    i=bpy.data.images.load(TEX+n,check_existing=True); i.colorspace_settings.name=cs; return i
class M:
    def __init__(s,n):
        s.m=bpy.data.materials.new('mt_'+n); s.m.use_nodes=True; s.N=s.m.node_tree.nodes; s.L=s.m.node_tree.links; s.p=s.N['Principled BSDF']; s.b=s.p.inputs; s.out=[x for x in s.N if x.type=='OUTPUT_MATERIAL'][0]; s._o=None
    def n(s,t,**k):
        x=s.N.new('ShaderNode'+t)
        for a,v in k.items():
            a=a.replace('_',' ') if a.replace('_',' ') in x.inputs else a
            if a in x.inputs: s.put(x.inputs[a],v)
            else: setattr(x,a,v)
        return x
    def put(s,i,v):
        if hasattr(v,'node'): s.L.new(v,i)
        elif isinstance(v,(tuple,list)) and len(v)==3 and i.type=='RGBA': i.default_value=(*v,1)
        else: i.default_value=v
    def set(s,**k):
        for a,v in k.items(): s.put(s.b[a.replace('_',' ')],v)
        return s
    def math(s,op,a,b=None,c=None,cl=False):
        x=s.n('Math',operation=op,use_clamp=cl)
        for i,v in enumerate((a,b,c)):
            if v is not None: s.put(x.inputs[i],v)
        return x.outputs[0]
    def obj(s):
        """render script"""
        if not s._o:
            a=s.n('TexCoord'); r=s.n('ObjectInfo'); q=s.n('VectorMath',operation='MULTIPLY_ADD'); s.L.new(r.outputs['Random'],q.inputs[0]); q.inputs[1].default_value=(3.7,1.9,5.3); s.L.new(a.outputs['Object'],q.inputs[2]); s._o=q.outputs[0]
        return s._o
    def noise(s,sc,det=5,ro=.6,vec=None,st=None,dist=0):
        v=vec or s.obj()
        if st: mp=s.n('Mapping'); mp.inputs['Scale'].default_value=st; s.L.new(v,mp.inputs[0]); v=mp.outputs[0]
        x=s.n('TexNoise'); s.put(x.inputs['Scale'],sc); x.inputs['Detail'].default_value=det; x.inputs['Roughness'].default_value=ro; x.inputs['Distortion'].default_value=dist; s.L.new(v,x.inputs['Vector']); return x.outputs[0]
    def ramp(s,x,a,b,c=0,d=1):
        q=s.n('MapRange',interpolation_type='SMOOTHSTEP'); s.L.new(x,q.inputs[0])
        for i,v in enumerate((a,b,c,d)): q.inputs[i+1].default_value=v
        return q.outputs[0]
    def mix(s,f,a,b,bt='MIX'):
        q=s.n('Mix',data_type='RGBA',blend_type=bt); s.put(q.inputs[0],f); s.put(q.inputs[6],a); s.put(q.inputs[7],b); return q.outputs[2]
    def bump(s,h,st=.3,d=.0002,nrm=None):
        q=s.n('Bump'); q.inputs['Strength'].default_value=st; q.inputs['Distance'].default_value=d; s.L.new(h,q.inputs['Height'])
        if nrm: s.L.new(nrm,q.inputs['Normal'])
        s.L.new(q.outputs[0],s.b['Normal']); return q.outputs[0]
    def tex(s,n,vec=None,cs='sRGB',box=None):
        q=s.n('TexImage'); q.image=img(n,cs)
        if box: mp=s.n('Mapping'); mp.inputs['Scale'].default_value=(1/box,)*3; s.L.new(vec or s.obj(),mp.inputs[0]); q.projection='BOX'; q.projection_blend=.15; s.L.new(mp.outputs[0],q.inputs[0])
        elif vec: s.L.new(vec,q.inputs[0])
        return q.outputs[0]
    def uvm(s,sc=(1,1,1),lo=(0,0,0)):
        q=s.n('Mapping'); q.inputs['Scale'].default_value=sc; q.inputs['Location'].default_value=lo; s.L.new(s.n('UVMap').outputs[0],q.inputs[0]); return q.outputs[0]
    def sep(s,x): q=s.n('SeparateColor'); s.L.new(x,q.inputs[0]); return q.outputs
    def up(s,a=.3,b=.95):
        g=s.n('NewGeometry'); x=s.n('SeparateXYZ'); s.L.new(g.outputs['Normal'],x.inputs[0]); return s.ramp(x.outputs[2],a,b)
    def used(s,col,rough,fp=.18,sc=.15,dust=.25,box=.13,var=.12,dcol=(.42,.37,.31),scb=.12):
        """render script"""
        i=s.sep(s.tex('imp.jpg',cs='Non-Color',box=box)); big=s.noise(14,4)
        d=s.math('MULTIPLY',s.math('MULTIPLY',s.up(),s.ramp(s.math('ADD',i[2],s.math('MULTIPLY',s.math('SUBTRACT',big,.5),.8)),.30,.95)),dust,cl=True)
        h=s.n('HueSaturation'); s.put(h.inputs['Color'],col); s.L.new(s.math('ADD',s.math('MULTIPLY',big,var*2),1-var),h.inputs['Value'])
        s.set(Base_Color=s.mix(d,h.outputs[0],dcol)); r=s.math('ADD',s.math('MULTIPLY',i[0],fp),rough); r=s.math('ADD',r,s.math('MULTIPLY',i[1],sc)); s.set(Roughness=s.math('ADD',r,s.math('MULTIPLY',d,.6),cl=True))
        s.dst=d
        if scb: s.bump(s.math('MULTIPLY',i[1],-1),scb,.0001)
        return s
    def shadow_clear(s,tint=(.92,.93,.92),am=.94):
        """render script"""
        lp=s.n('LightPath'); t=s.n('BsdfTransparent'); t.inputs[0].default_value=(*tint,1); x=s.n('MixShader'); s.L.new(s.math('MULTIPLY',lp.outputs['Is Shadow Ray'],am),x.inputs[0]); s.L.new(s.p.outputs[0],x.inputs[1]); s.L.new(t.outputs[0],x.inputs[2]); s.L.new(x.outputs[0],s.out.inputs[0]); return s
def mt(n,f):
    if n not in MT: MT[n]=f(M(n)).m
    return MT[n]
def plastic(n,col,rough=.32,**k): return mt(n,lambda m:m.used(col,rough,**k).set(IOR=1.49))
def metal(n,col,rough=.2,**k): return mt(n,lambda m:m.used(col,rough,**{'fp':.22,'dust':.12,**k}).set(Metallic=1.))
def steel(): return metal('steel',(.62,.60,.57),.17)
def chrome(): return metal('chrome',(.72,.71,.69),.09)
def glass(n='glass',col=(1,1,1),fp=.10,ior=1.51):
    def f(m):
        i=m.sep(m.tex('imp.jpg',cs='Non-Color',box=.075)); r=m.math('MULTIPLY',m.ramp(i[0],.10,.8),fp); m.set(Base_Color=col,Roughness=m.math('ADD',r,m.math('MULTIPLY',i[1],.10)),Transmission_Weight=1.,IOR=ior); m.bump(m.noise(55,2),.12,.0002); return m.shadow_clear(tuple(.35+.6*c for c in col))
    return mt(n,f)
COL=[(.46,.006,.018),(.60,.19,.20),(.68,.40,.30),(.15,.006,.020),(.06,.007,.045),(.010,.026,.13),(.78,.72,.65),(.72,.15,.085),(.75,.50,.20),(.9,.88,.84),(.010,.009,.011),(.78,.43,.44),(.05,.15,.15),(.42,.10,.16)]
def ink(i):
    def f(m):
        c=COL[i]
        if i==9: m.set(Base_Color=(.97,.94,.88),Transmission_Weight=1.,IOR=1.45,Roughness=.0); return m.shadow_clear()
        m.set(Base_Color=c,Roughness=.07,IOR=1.47,Coat_Weight=.5,Coat_Roughness=.03)
        if i in(8,5,13):
            v=m.n('TexVoronoi'); v.inputs['Scale'].default_value=5200; m.L.new(m.obj(),v.inputs['Vector']); q=m.sep(v.outputs['Color']); m.set(Metallic=m.ramp(q[0],.55,.6,.25 if i!=8 else .7,1),Base_Color=m.mix(m.ramp(q[1],.4,.9),c,tuple(min(1,x*2.4+.05) for x in c)),Roughness=.22)
        return m
    return mt('lacquer_%02d'%i,f)
def dried(i): return mt('dried_%02d'%i,lambda m:m.used(COL[i],.16,fp=.25,sc=.4,dust=.35,box=.05,var=.2))
def film(i):
    def f(m):
        m.set(Base_Color=COL[i],Roughness=.15); z=m.n('SeparateXYZ'); m.L.new(m.uvm(),z.inputs[0]); a=m.noise(1,4,.6,vec=m.uvm((22,130,1))); t=m.n('BsdfTransparent'); x=m.n('MixShader'); m.L.new(m.ramp(m.math('SUBTRACT',a,m.math('MULTIPLY',z.outputs[1],16)),.10,.32),x.inputs[0]); m.L.new(t.outputs[0],x.inputs[1]); m.L.new(m.p.outputs[0],x.inputs[2]); m.L.new(x.outputs[0],m.out.inputs[0]); return m
    return mt('film_%02d'%i,f)
def cell(n,file,x,y,w,h,rough=.4,bumpn=0,dust=.2,var=.08):
    """render script"""
    return mt(n,lambda m:m.used(m.tex(file,m.uvm((w,h,1),(x,1-y-h,0))),rough,fp=.2,dust=dust,var=var))

def table():
    W,D,t=.90,.45,.0288; o=rr2(W,D,.007,10); P=[];
    for a,b in zip(o,o[1:]+o[:1]):
        l=math.dist(a,b); k=max(1,int(l/.0009)); P+=[(a[0]+(b[0]-a[0])*i/k,a[1]+(b[1]-a[1])*i/k) for i in range(k)]
    P=np.array(P); q=np.roll(P,-1,0)-np.roll(P,1,0); q/=np.linalg.norm(q,axis=1)[:,None]; nr=np.column_stack([-q[:,1],q[:,0]])
    ch=[(.104,-.225,.0062,.0042),(-.171,-.225,.013,.0060),(.307,-.225,.018,.0085),(-.031,-.225,.0035,.0013),(.021,-.225,.0022,.0009),(.446,-.219,.020,.0105),(-.288,-.225,.0055,.0024),(.205,-.225,.004,.0015),(-.45,-.08,.012,.005),(.45,.05,.016,.006),(-.447,-.222,.009,.0035),(-.05,.225,.02,.007),(.24,.225,.01,.004)]
    dp=np.zeros(len(P));
    for i,(x,y,w,d) in enumerate(ch):
        r=np.hypot(P[:,0]-x,P[:,1]-y)/w; j=np.array([mn.noise(V((p[0]*420,p[1]*420,i*7)))*.5+mn.noise(V((p[0]*1400,p[1]*1400,i*3)))*.35 for p in P if 1] if True else 0); dp=np.maximum(dp,np.where(r<1.15,d*np.clip(1-r**2.2,0,1)**.6*(1+j*.8),0))
    dp+=np.array([max(0,mn.noise(V((p[0]*900,p[1]*900,50)))-.28)*.0011 for p in P])
    LT=.0009; k=len(P); IN=P+nr*dp[:,None]; vs=[];fs=[];m=[]
    for i_,z in((0,-LT),(.00000,-.00022),(.00016,0)): vs+=[(*(a+n*i_),z) for a,n in zip(IN,nr)]
    for j in range(2):
        for i in range(k): fs.append((j*k+i,j*k+(i+1)%k,(j+1)*k+(i+1)%k,(j+1)*k+i)); m.append(1)
    fs.append(range(2*k,3*k)); m.append(0); uvf=lambda p:(p[0]/W+.5,p[1]/D+.5); uv=[uvf(vs[i]) for f in fs for i in f]
    top=ob('table_top_laminate',mesh('table_top_laminate',vs,fs,uv,m,False),[mt('laminate',lam),mt('laminate_edge',lambda m:m.used((.055,.030,.018),.7,scb=0))],T(0,0))

    s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]); bt=-LT-dp*1.5*(dp>.0008); bb=np.array([-t+max(0,mn.noise(V((p[0]*60,p[1]*60,9)))-.45)*.02 for p in P]); vs=[];fs=[];uv=[]
    for off,z in((.0009,bt),(.0001,bt),(0,bt-.0002),(0,bb),(.0009,bb)): vs+=[(*(a+n*off),zz) for a,n,zz in zip(P,nr,z)]
    for j in range(4):
        for i in range(k): f=(j*k+(i+1)%k,j*k+i,(j+1)*k+i,(j+1)*k+(i+1)%k); fs.append(f); uv+=[(s[x%k]/W*1.0,.5+vs[x][2]/D) for x in f]
    ob('table_edge_band',mesh('table_edge_band',vs,fs,uv,None,False,recalc=True),mt('edgeband',lambda m:m.used(m.mix(.35,m.tex('top_c.jpg',m.uvm()),(.10,.055,.032)),.38,dust=.1)),T(0,0))
    c=P+nr*.0009+nr*(dp*.35)[:,None]; vs=[(*p,-LT-.0001) for p in c]+[(*p,-t) for p in P+nr*.0009]; fs=[((i+1)%k,i,k+i,k+(i+1)%k) for i in range(k)]+[range(k),range(2*k-1,k-1,-1)]
    ob('table_core',mesh('table_core',vs,fs,None,None,False,recalc=True),mt('chipboard',lambda m:(m.used(m.mix(.35,m.tex('chip.jpg',box=.10),(.19,.105,.052),'MULTIPLY'),.9,dust=0,scb=0),m.bump(m.noise(700,4),.8,.0008))[0]),T(0,0))
    st=mt('table_steel',lambda m:m.used((.030,.026,.024),.42,sc=.4))
    for x in(-.415,.415):
        for y in(-.19,.19): ob('table_leg',sweep('table_leg',[(0,0,z) for z in(.004,.006,.35,TOP-t)],.0125,.0125,7,28,up=(0,1,0)),st,(x,y,0)); ob('table_foot',lathe('table_foot',[(0,0),(.013,0),(.0145,.002),(.0145,.012),(0,.012)],32),plastic('rubber_black',(.02,.02,.02),.7),(x,y,0))
        ob('table_rail',sweep('table_rail',[(0,-.18,0),(0,0,0),(0,.18,0)],.0125,.019,7,28),st,(x,0,TOP-t-.020))
    for y in(-.19,.19): ob('table_rail',sweep('table_rail',[(-.40,0,0),(0,0,0),(.40,0,0)],.0125,.019,7,28),st,(0,y,TOP-t-.020))
def lam(m):
    u=m.uvm(); q=m.sep(m.tex('top_m.jpg',u,'Non-Color')); c=m.tex('top_c.jpg',u); o=m.n('TexCoord').outputs['Object']
    pf=m.noise(2600,2,.7,vec=o); pd=m.math('MULTIPLY',q[1],m.ramp(m.math('ADD',pf,m.math('MULTIPLY',m.noise(420,3,.6,vec=o),.5)),.58,.92),cl=True); fine=m.noise(1500,2,.5,vec=o); por=m.noise(900,3,.6,vec=o,st=(.05,1,1))
    c=m.mix(m.math('MULTIPLY',m.ramp(fine,.3,.7),.16),c,(.02,.013,.010),'MULTIPLY'); i=m.sep(m.tex('imp.jpg',o,'Non-Color',box=.16)); c=m.mix(m.math('MULTIPLY',i[1],.20),c,(.42,.36,.31))
    m.set(Base_Color=m.mix(m.math('MULTIPLY',pd,.80),c,(.74,.64,.58)),Roughness=m.math('ADD',m.math('ADD',q[0],m.math('MULTIPLY',pd,.5)),m.math('MULTIPLY',m.math('SUBTRACT',fine,.5),.16),cl=True),IOR=1.5)
    h=m.math('ADD',m.math('MULTIPLY',m.math('ADD',q[2],i[1]),-.55),m.math('ADD',m.math('MULTIPLY',por,.30),m.math('MULTIPLY',pd,1.2))); n=m.bump(h,.35,.00012); b=m.n('Bump'); b.inputs['Strength'].default_value=.25; b.inputs['Distance'].default_value=.0009; m.L.new(m.noise(24,3,.5,vec=o),b.inputs['Height']); m.L.new(n,b.inputs['Normal']); m.L.new(b.outputs[0],m.b['Normal']); return m

HERO=V((0,-.165,TOP))
def lamp():
    d=np.load(TEX+'lamp.npz'); v=d['v'].astype(float); F=d['f']; cp=d['comp']; uv=d['uv']; out=v.copy(); grp=np.zeros(len(v),int)
    E1,E2=rad(65),rad(-15); rot=lambda p,c,a:np.column_stack([p[:,0],c[0]+(p[:,1]-c[0])*math.cos(a)-(p[:,2]-c[1])*math.sin(a),c[1]+(p[:,1]-c[0])*math.sin(a)+(p[:,2]-c[1])*math.cos(a)])
    A1,B1,A2,B2=map(np.array,((.024,0.),(.371,.275),(.040,.031),(.390,.310))); U1,W1,U2,W2=map(np.array,((.370,.275),(.678,-.074),(.405,.280),(.716,-.069)))
    ang=lambda p:math.atan2(p[1],p[0])
    a1=(pi/2-E1)-ang(B1-A1); a2=(-pi/2+E2)-ang(W1-U1); rt=lambda q,c,a:np.array([c[0]+(q[0]-c[0])*math.cos(a)-(q[1]-c[1])*math.sin(a),c[1]+(q[0]-c[0])*math.sin(a)+(q[1]-c[1])*math.cos(a)])
    e=rt(B1,A1,a1)-B1; tt=e+rt(W1,U1,a2)-W1; sh=lambda p,t:p+np.array([0,t[0],t[1]])
    def spring(p,s0,s1,t0,t1):
        l0=np.linalg.norm(s1-s0); l1=np.linalg.norm(t1-t0); a=(s1-s0)/l0; b=(t1-t0)/l1; q=p[:,1:]-s0; u=q@a; w=q@np.array([-a[1],a[0]]); return np.column_stack([p[:,0],*(t0+np.outer(u*l1/l0,b)+np.outer(w,[-b[1],b[0]])).T])
    for k in np.unique(cp):
        i=cp==k; p=v[i]; lo,hi=p.min(0),p.max(0); y0,y1,z0,z1=lo[1],hi[1],lo[2],hi[2]; cy,cz=(y0+y1)/2,(z0+z1)/2; w=hi[0]-lo[0]; g=1
        if y1<.047 and not(w>.04) : g=0; q=p.copy(); q[:,1]-=.0155*(y1<-.015 or (y0<-.08))
        elif y1<.10: q=p
        elif y0<.03 and y1>.3: q=rot(p,A1,a1)
        elif y0<.05 and y1>.3: q=rot(p,A2,a1)
        elif y0>.08 and y1<.17+.025 and z1<.131 and y1-y0>.05: q=spring(p,np.array((.092,.0)),np.array((.191,.1295)),np.array((.092,.0)),rt((.191,.1295),A1,a1))
        elif y0>.17 and y1<.2: q=rot(p,A1,a1)
        elif y0<.38 and y1>.6: q=rot(sh(p,e),U1+e,a2)
        elif y0<.41 and y1>.6: q=rot(sh(p,e),U2+e,a2)
        elif y0>.39 and y1<.53 and z0>.10 and z1-z0>.1: q=spring(p,np.array((.406,.278)),np.array((.515,.112)),np.array((.406,.278))+e,rt(np.array((.515,.112))+e,U1+e,a2))
        elif y0>.5 and y1<.53: q=rot(sh(p,e),U1+e,a2)
        elif y1<.45: q=sh(p,e)
        elif y1-y0<.05 and z0>-.11 and y1<.72: q=sh(p,tt)
        else: g=2; q=sh(p,tt)
        out[i]=q; grp[i]=g
    B=lambda p:np.column_stack([p[:,0],-p[:,2],p[:,1]]); w=B(out); clampw=V((-.385,.2085,TOP+.0045))
    Yaw=Matrix.Rotation(rad(-93),3,'Z'); Rc=Matrix.Rotation(pi,3,'Z'); jc=np.array([[0,.696+tt[0],-.100+tt[1]]]); J=V(B(jc)[0]); sk=V(B(np.array([[.016,.761+tt[0],-.143+tt[1]]]))[0]); bu=V(B(np.array([[-.005,.695+tt[0],-.177+tt[1]]]))[0])
    w_=np.array(w); w_[grp==0]=w[grp==0]@np.array(Rc).T; w_[grp>=1]=w[grp>=1]@np.array(Yaw).T; J,sk,bu=Yaw@J,Yaw@sk,Yaw@bu; ax=(bu-sk).normalized(); aim=(HERO-(clampw+J+V((0,0,-.05)))).normalized(); Q=ax.rotation_difference(aim).to_matrix(); h=grp==2; w_[h]=(w_[h]-np.array(J))@np.array(Q).T+np.array(J); bu=J+Q@(bu-J); ax=Q@ax
    def paint(m):
        u=m.uvm(); c=m.tex('lamp_diff.jpg',u); hs=m.n('HueSaturation'); hs.inputs['Hue'].default_value=.76; hs.inputs['Saturation'].default_value=.42; hs.inputs['Value'].default_value=.50; m.L.new(c,hs.inputs['Color']); a=m.sep(m.tex('lamp_arm.jpg',u,'Non-Color'))
        i=m.sep(m.tex('imp.jpg',cs='Non-Color',box=.10)); cl=m.noise(170,5,.7); d=m.math('MULTIPLY',m.up(.15,.8),m.ramp(m.math('ADD',m.math('MULTIPLY',m.noise(16,4),.6),m.math('MULTIPLY',cl,.75)),.45,.92,.25,.95))
        g=m.n('NewGeometry'); d=m.math('MULTIPLY',d,m.math('SUBTRACT',1,g.outputs['Backfacing'])); m.set(Base_Color=m.mix(d,hs.outputs[0],(.36,.32,.27)),Metallic=m.math('MULTIPLY',a[2],m.math('SUBTRACT',1,d)),Roughness=m.math('ADD',m.math('ADD',a[1],m.math('MULTIPLY',i[0],.12)),m.math('MULTIPLY',d,.6),cl=True))
        nm=m.n('NormalMap'); m.L.new(m.tex('lamp_nor_gl.jpg',u,'Non-Color'),nm.inputs['Color']); m.bump(m.math('MULTIPLY',d,m.noise(1500,3,.7)),.5,.0005,nm.outputs[0]); return m
    ME_=[None]; pm=mt('lamp_paint',paint)
    fg=grp[F[:,0]]
    for g,n in((0,'lamp_clamp'),(1,'lamp_arm'),(2,'lamp_head')):
        f=F[fg==g]; us,inv=np.unique(f,return_inverse=True); pv=V((0,0,0)) if g<2 else J; me=mesh(n,w_[us]-np.array(pv),inv.reshape(-1,3),uv.reshape(-1,3,2)[fg==g].reshape(-1,2)); o=ob(n,me,pm,clampw+pv)
    bl=mt('bulb_opal',lambda m:m.set(Base_Color=(.9,.86,.78),Roughness=.3,Emission_Color=(1,.66,.34),Emission_Strength=22.))
    b=ob('lamp_bulb',lathe('lamp_bulb',[(.0,-.034),(.0135,-.034),(.0145,-.022),(.024,-.006),(.0300,.010),(.0290,.026),(.018,.037),(.0,.0385)],64),bl,clampw+bu,V((0,0,1)).rotation_difference(ax)); b.visible_shadow=False; b.visible_diffuse=False; b.visible_glossy=False
    l=bpy.data.lights.new('KeyLamp','POINT'); l.energy=5.; l.color=(1,.70,.42); l.shadow_soft_size=.024; k=bpy.data.objects.new('KeyLamp',l); link(k); k.location=clampw+bu+ax*.004
    print('LAMP bulb',[round(x,3) for x in clampw+bu],'axis',[round(x,2) for x in ax])

    hv=w_[h]+np.array(clampw); i=N_.choice(len(hv),260); s=hv[i]; s=s[s[:,2]>np.percentile(s[:,2],45)]; lint('lamp_head_lint',s,.0035,.000011)

    p=spline([(-.388,.222,TOP+.050),(-.40,.250,TOP+.055),(-.405,.268,TOP),(-.40,.262,TOP-.2),(-.36,.25,.25),(-.33,.24,.02),(-.2,.27,.006)],14); ob('lamp_cord',sweep('lamp_cord',p,.0030,.0022,2,12),plastic('cord_cream',(.42,.37,.28),.45))
def lint(n,P,L,r,cols=None,mat=None):
    k=len(P); m=7; t=N_.normal(size=(k,3))*[1,1,.35]; t/=np.linalg.norm(t,axis=1)[:,None]; b=N_.normal(size=(k,3))*[1,1,.5]; l=L*N_.uniform(.3,1.6,k)[:,None,None]; u=np.linspace(-.5,.5,m)[None,:,None]; Q=P[:,None]+t[:,None]*l*u+b[:,None]*l*.35*(u*u-.05)+N_.normal(size=(k,1,3))*l*.15*np.sin(u*9); Q[...,2]=np.maximum(Q[...,2],P[:,None,2]+r)
    c=np.array([(.55,.52,.48),(.30,.28,.27),(.5,.38,.36),(.62,.60,.58)])[N_.integers(4,size=k)] if cols is None else cols
    hair(n,Q,r,mat or fiber(),c)
def fiber(n='fiber',ro=.7): return mt(n,lambda m:(m.L.new(m.n('Attribute',attribute_name='col').outputs[0],m.b['Base Color']),m.set(Roughness=ro))[1])

BT=[(.0146,.040,0),(.0128,.046,3.2),(.0118,.054,0),(.0142,.033,5.),(.0160,.036,.5)]
CAP=[('cap_black',(.012,.012,.013),.18),('cap_white',(.66,.62,.55),.30),('cap_gold',None,.24),('cap_rubber',(.025,.024,.025),.55),('cap_pink',(.55,.25,.26),.3)]
def capm(i):
    n,c,r=CAP[i]; return metal(n,(.70,.50,.24),r) if c is None else plastic(n,c,r,fp=.3,dust=.4)
def binner(k,t=.0021): W,H,q=BT[k]; return [(0,.0052),(W-t-.003,.0054),(W-t,.0085),(W-t,H*.64),(W-t-.0004,H*.80),(W*.62,H*.93),(.0054,H-.0008),(.0052,H+.0075)]
def bottle(n,x,y,rz,k,ci,ca,fill,lab,z=0,lie=None):
    W,H,q=BT[k]; g=ME.get(('g',k))
    if not g:
        a=[(0,.0010),(W-.006,.0008),(W-.0030,0),(W-.0004,.0002),(W,.0030),(W,H*.68),(W-.0003,H*.84),(W*.74,H*.965),(.0074,H),(.0068,H+.0012),(.0068,H+.0075)]; p=chaikin(a,2)+chaikin(binner(k)[::-1],2); g=ME[('g',k)]=lathe('polish_glass_%d'%k,p,64,0,q)
    rot=(0,0,rz) if lie is None else Quaternion((0,0,1),rz)@Quaternion((0,1,0),pi/2+lie)@Quaternion((0,0,1),.4 if q<2 else 0); e=empty(n,T(x,y,z+(W if lie is not None else 0)),rot); gl=ob('glass',g,glass(),parent=e); gl.name=n+'_glass'
    lv=.0052+(H*.80-.0052)*fill; ip=chaikin([(r+.00008*(r>0),zz-.00008*(zz<.0056)) for r,zz in binner(k)],2)
    if lie is None:
        p=[q_ for q_ in ip if q_[1]<lv]; r=np.interp(lv,[a[1] for a in ip[2:]],[a[0] for a in ip[2:]]); p+=[(r,lv+.0006),(r-.0005,lv+.0001),(r*.6,lv),(0,lv)]; me=lathe('ink',p,56,0,q)
    else:
        me=lathe('ink',ip+[(0,ip[-1][1])],56,0,q); b=bmesh.new(); b.from_mesh(me); up=(e.rotation_quaternion.inverted()@V((0,0,1))); h=-W+W*2*(.12+.72*fill); r=bmesh.ops.bisect_plane(b,geom=b.verts[:]+b.edges[:]+b.faces[:],plane_co=up*h,plane_no=up,clear_outer=True); ed=[x_ for x_ in r['geom_cut'] if isinstance(x_,bmesh.types.BMEdge)]; bmesh.ops.holes_fill(b,edges=ed); b.to_mesh(me); b.free()
    ob(n+'_lacquer',me,ink(ci),parent=e)
    if ci!=9:
        rr=[a for a in ip if lv-.0008<a[1]<H*.96];
        if lie is None and len(rr)>2: ob(n+'_film',lathe('film',[(a[0]-.00014,a[1]) for a in rr],40,0,q),film(ci),parent=e)
        ob(n+'_crust',lathe('crust',[(.0068,H+.0004),(.0074,H+.0006),(.0077,H+.0014),(.0070,H+.0024)],40),dried(ci),parent=e)
    st=ob(n+'_stem',lathe('stem',[(0,.010),(.0013,.0105),(.0019,.016),(.0015,.021),(.0013,.024),(.0014,H+.007),(0,H+.007)],16),ink(ci) if ci!=9 else plastic('stem_white',(.7,.68,.64),.3),parent=e)
    if lie is not None: st.rotation_euler=(.03,.12,0)
    h=(.027,.031,.024,.020,.033)[(k+ca)%5]; r1=(.0080,.0092,.0086)[(k*2+ca)%3]; r2=r1*(.80,1.,.92)[(k+lab)%3]; fl=(36,.00035,.004,h*.75) if ca==3 or (k+ca)%4==1 else None
    ob(n+'_cap',lathe('cap',[(.0071,.0006),(r1-.0003,.0004),(r1,.0008),(r1,.0040),(r2+(r1-r2)*.3,h*.5),(r2,h-.0022),(r2-.0004,h-.0004),(r2-.0016,h),(0,h+.0002)],108 if fl else 64,2,(2.5 if k==1 and ca!=3 else 0),.006,fl),capm(ca),(0,0,H+.0012),(R.uniform(-.02,.02),R.uniform(-.02,.02),R.uniform(0,6)),e)
    if lab is not None and lab>=0:
        a=W*.0+.92 if q<2 else .60; G=[]
        for i in range(29):
            t=-a+2*a*i/28; qq=2+q; kk=(abs(math.cos(t))**qq+abs(math.sin(t))**qq)**(-1/qq) if q else 1; r=(W+.00006)*kk; G.append([(r*math.cos(t),r*math.sin(t),H*(.20+.42*j/6)) for j in range(7)])
        ob(n+'_label',shell('label',np.array(G),-.00005,uvf=lambda i,j:(i/28,.5+.34*(j/6-.5)*2*.9)),cell('label_%02d'%lab,'labels.jpg',lab%4/4+.004,lab//4/4+.004,.242,.242,.35),parent=e)
    return e
def bottles():

    L=[(8.6,1.2,.5,1,1,0,.62,2),(12.0,-.6,2.2,0,3,0,.35,8),(11.2,3.6,4.4,2,2,1,.80,7),(15.2,2.2,1.1,3,4,2,.55,1),(14.6,5.9,5.6,1,11,1,.48,0),(8.4,6.4,3.7,4,13,0,.70,12),(18.4,4.4,.3,0,6,1,.30,15),(17.6,8.2,2.9,2,5,3,.66,5),(11.6,8.4,1.9,3,8,2,.40,6),(21.0,9.8,4.0,1,7,0,.85,9),(20.6,1.0,5.1,4,12,4,.52,14),(5.2,9.6,.9,0,9,0,.60,10),(14.4,11.6,3.3,1,10,3,.30,13),(-9.6,-4.6,1.4,0,0,0,.58,4),(24.6,3.4,2.4,2,1,4,.22,3),(-6.6,8.2,5.4,3,2,0,.45,11)]
    for i,a in enumerate(L): bottle('polish_%02d'%(i+1),*a)
    bottle('polish_17_tipped',-7.2,-.6,3.0,1,13,0,.34,12,lie=.0); bottle('polish_18_tipped',26.4,-1.6,-.5,0,3,0,.55,8,lie=.0)

    blob('spill_dried',-12.0,.7,.0125,13,3,.00030,1.5); blob('spill_dried_2',-13.6,1.9,.005,13,5,.0002)
def blob(n,x,y,r,ci,seed,h=None,st=1.):
    h=h or r*.13; a,k=40,12; vs=[(0,0,h*.72)];fs=[]; q=[]
    for i in range(a): t=2*pi*i/a; c,s=math.cos(t),math.sin(t); q.append((1+.30*mn.noise(V((c*1.1,s*1.1,seed)))+.12*mn.noise(V((c*3,s*3,seed+9))))*math.sqrt((c*st)**2+(s/st)**2))
    for j in range(1,k+1):
        p=j/k; zz=h*(.72+.42*p**4)*(1-p**14) if j<k else -.00001
        for i in range(a): t=2*pi*i/a; vs.append((r*q[i]*p*math.cos(t),r*q[i]*p*math.sin(t),zz+h*.10*mn.noise(V((p*3*math.cos(t),p*3*math.sin(t),seed+2)))*(1-p)))
    for i in range(a): fs.append((0,1+i,1+(i+1)%a))
    for j in range(k-1):
        for i in range(a): fs.append((1+j*a+i,1+(j+1)*a+i,1+(j+1)*a+(i+1)%a,1+j*a+(i+1)%a))
    return ob(n,mesh(n,vs,fs),dried(ci),T(x,y,.00003),(0,0,seed))
def drips():
    for i in range(64):
        x,y=(R.gauss(2,14),R.gauss(-7,7)) if i<44 else (R.uniform(-42,42),R.uniform(-21,20)); r=R.choice([.0004,.0006,.0006,.0009,.0013,.0019,.0028])
        if abs(x)>43 or abs(y)>21.5 or (abs(x)<6 and y<-10.5 and r>.0010): continue
        blob('drip_dried',x,y,r,R.choice([0,1,1,2,3,3,4,5,6,7,11,13]),i+1,r*.16,R.uniform(.85,1.2))
    blob('drip_dried_big',6.9,-5.6,.0034,3,77,.0004,1.25); blob('drip_dried_big',-7.1,-16.2,.0022,1,78,.0003)

def tea(x=-16.0,y=6.6):
    H=.084; o=T(x,y); g=[(0,.0016),(.018,.0012),(.0225,0),(.0245,.0008),(.0252,.005),(.0318,H-.0015),(.0316,H+.0003),(.0306,H+.0005),(.0298,H-.001),(.0234,.0125),(.0195,.0098),(0,.0092)]; ob('tea_glass',lathe('tea_glass',g,112,2),glass('glass_tea'),o)
    Z=.057; ip=chaikin([(r+.0001*(r>0),z-(.0001 if z<.02 else 0)) for r,z in g[8:]][::-1],2); r=float(np.interp(Z,[a[1] for a in ip[3:]],[a[0] for a in ip[3:]])); p=[a for a in ip if a[1]<Z]+[(r,Z)]
    tm=mt('tea',lambda m:m.set(Base_Color=(.90,.42,.085),Roughness=0.,Transmission_Weight=1.,IOR=1.333).shadow_clear((.95,.55,.18),.9)); ob('tea_body',lathe('tea_body',p,112,0),tm,o)
    q=[(r,Z)]+[(r-.0045*(i/14)**1.3,Z+.0-.0009*(1-math.exp(-i*.32))) for i in range(1,15)]; z1=q[-1][1]; q+=[((r-.0045)*(1-i/26),z1) for i in range(1,27)]; q[-1]=(0,z1); s=ob('tea_surface',lathe('tea_surface',q,112,0),tm,o); s.shape_key_add(name='Basis')
    J=lambda x_:sum(math.cos(x_*math.sin(pi*(k+.5)/24)) for k in range(24))/24
    for nm,f in(('slosh_x',lambda c:.001*c.x/r),('slosh_y',lambda c:.001*c.y/r),('ripple',lambda c:.001*J(3.8317*3*math.hypot(c.x,c.y)/r))):
        kb=s.shape_key_add(name=nm);
        for d in kb.data: d.co.z+=f(d.co)

    G=[[(.0135*(u:=i/12-.5)*2,.0165*(w:=j/14-.5)*2,.0045*(1-(2*u)**4)*(1-(2*w)**4)) for j in range(15)] for i in range(13)]; bm=mt('teabag',lambda m:m.set(Base_Color=(.10,.035,.012),Roughness=.8));
    ob('tea_bag',shell('tea_bag',np.array(G),.006),bm,o+V((.005,-.004,.0185)),(.35,.2,.7))
    sp=spline([(.008,-.004,.024),(.014,-.007,.05),(.0262,-.0146,H-.004),(.0277,-.0154,H+.0010),(.0291,-.0160,H-.005),(.0290,-.0170,.05),(.0285,-.0185,.030)],10); ob('tea_string',sweep('tea_string',sp,.00022,.00022,2,6),mt('string',lambda m:m.set(Base_Color=(.62,.56,.46),Roughness=.9)),o)
    c=ob('tea_tag',shell('tea_tag',np.array([[(.0,.020*(i/8-.5),.015*(j/8-.5)) for j in range(9)] for i in range(9)])+0,.00025,uvf=lambda i,j:(i/8,j/8)),cell('teatag','misc.jpg',.5,.125,.25,.1875,.6),o+V((.0292,-.0190,.0225)),(0,-.10,-.55))
def acetone(x=-29.5,y=8.6):
    e=empty('acetone_pump',T(x,y),(0,0,.35)); W=.0335
    def b(m):
        z=m.n('SeparateXYZ'); m.L.new(m.n('TexCoord').outputs['Object'],z.inputs[0]); m.used(m.mix(m.ramp(z.outputs[2],.058,.0592),(.60,.57,.50),(.76,.74,.69)),.33,fp=.2,sc=.2,dust=.3); m.set(Subsurface_Weight=.6,Subsurface_Scale=.01); m.b['Subsurface Radius'].default_value=(1,.8,.6); return m
    ob('acetone_bottle',lathe('acetone_bottle',[(0,.002),(W-.006,.001),(W-.002,0),(W,.004),(W-.0004,.02),(W-.0004,.09),(W,.104),(W-.004,.114),(.021,.120),(.0165,.122),(.0165,.128),(0,.128)],96),mt('hdpe',b),parent=e)
    G=[[((W+.0001)*math.cos(t:=rad(-150+130*i/40)),(W+.0001)*math.sin(t),.026+.056*j/8) for j in range(9)] for i in range(41)]; ob('acetone_label',shell('acetone_label',np.array(G),-.0001,uvf=lambda i,j:(i/40,j/8)),cell('acetone_label','misc.jpg',.002,.002,.496,.308,.45,dust=.05),parent=e)
    wh=plastic('pump_white',(.70,.68,.62),.30,fp=.25,dust=.5); ob('acetone_collar',lathe('acetone_collar',[(.0165,.121),(.0205,.1212),(.0208,.123),(.0208,.136),(.0198,.138),(.012,.1385)],120,1,0,.0085,(60,.0005,.122,.136)),wh,parent=e)
    ob('acetone_neck',lathe('acetone_neck',[(.0105,.136),(.0105,.1475),(.0135,.149)],48),wh,parent=e)
    ob('acetone_dish',lathe('acetone_dish',[(.006,.1475),(.020,.1480),(.0262,.1500),(.0288,.1560),(.0290,.1600),(.0284,.1605),(.0276,.1598),(.0268,.1560),(.0240,.1528),(.012,.1520),(.0045,.1532),(.0040,.1528),(0,.1525)],96),wh,parent=e)
    ob('acetone_lid',lathe('acetone_lid',[(.0300,0),(.0303,.0006),(.0303,.0045),(.029,.0062),(.0,.0070),(0,.0055),(.0285,.0048),(.0290,.0)],96),wh,(0,.0312,.1610),(rad(105),0,0),e)
COIN=[(.00955,.0015,0),(.0106,.00195,2),(.0121,.00175,4),(.00895,.00135,6)]
def coinmesh(k,side=0):
    r,h,c=COIN[k]; key=('coin',k)
    if key in ME: return ME[key]
    rd=k in(2,3); sg=120; pr=[(0,.0001),(r*.86,.0001),(r*.90,0),(r-.00015,0),(r,.00015),(r,h-.00015),(r-.00015,h),(r*.90,h),(r*.86,h-.0001),(0,h-.0001)]; A=np.arange(sg)*2*pi/sg; vs=[];fs=[];uv=[]
    for j,(q,z) in enumerate(pr): vs+=[((q-(.00010*(i%2) if rd and j in(4,5) else 0))*math.cos(a),(q-(.00010*(i%2) if rd and j in(4,5) else 0))*math.sin(a),z) for i,a in enumerate(A)]
    U=lambda v,s:((c+s)%4/4+.125+.121*v[0]/r*(1 if s else -1),1-((c+s)//4/2+.25)+.242*v[1]/r)
    for j in range(1,len(pr)-2):
        for i in range(sg): f=(j*sg+i,j*sg+(i+1)%sg,(j+1)*sg+(i+1)%sg,(j+1)*sg+i); fs.append(f); uv+=[U(vs[x],1 if j>4 else 0) for x in f]
    fs.append(list(range(sg,2*sg))[::-1]); uv+=[U(vs[x],0) for x in fs[-1]]; fs.append(range((len(pr)-2)*sg,(len(pr)-1)*sg)); uv+=[U(vs[x],1) for x in fs[-1]]; me=ME[key]=mesh('coin_%d'%k,vs,fs,uv,None,[True]*(len(fs)-2)+[False]*2); return me
def coinmat(k):
    def f(m):
        a,b=((.50,.215,.115),(.13,.055,.030)) if k==0 else ((.52,.49,.44),(.20,.18,.155)); oi=m.n('ObjectInfo'); t=m.ramp(m.math('ADD',m.math('MULTIPLY',m.noise(130,4),.6),m.math('MULTIPLY',oi.outputs['Random'],.75)),.35,1.0); m.used(m.mix(t,a,b),.22,fp=.25,dust=.05,box=.05,scb=0); m.set(Metallic=1.); n=m.n('NormalMap'); n.inputs['Strength'].default_value=.9; m.L.new(m.tex('coin_n.jpg',m.uvm(),'Non-Color'),n.inputs['Color']); m.L.new(n.outputs[0],m.b['Normal']); return m
    return mt('coin_%d'%k,f)
JAR=[(0,.0022),(.026,.0014),(.031,0),(.0345,.0008),(.0360,.004),(.0360,.062),(.0350,.070),(.0305,.0765),(.0298,.079),(.0310,.0795),(.0310,.0812),(.0300,.0820),(.0300,.0842),(.0312,.0848),(.0312,.0864),(.0300,.0872),(.0300,.0905),(.0288,.0915),(.0276,.0905),(.0276,.0775),(.0325,.069),(.0335,.061),(.0335,.0075),(.030,.0045),(0,.0042)]
def jar(x=-3.6,y=15.6):
    o=T(x,y); ob('coin_jar',lathe('coin_jar',JAR,112,1),glass('glass_jar',(.97,1,.985),.14),o); p=TEX+'coins.json'
    if os.path.exists(p):
        for k,l,q in json.load(open(p)): ob('coin',coinmesh(k),coinmat(k),o+V(l),Quaternion(q))
    for i,(k,a,b,z,t) in enumerate([(2,2.6,13.4,0,0),(0,1.0,11.4,0,0),(0,3.3,12.6,.00175,0),(3,4.1,15.2,0,0)]): ob('coin_loose',coinmesh(k),coinmat(k),T(a,b,z+.0001),(t,0,i*1.7))
def simcoins():
    """render script"""
    global C,root; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; K=20.; C=sc.collection; root=None; ME.clear(); bpy.ops.rigidbody.world_add(); w=sc.rigidbody_world; w.substeps_per_frame=12; w.solver_iterations=20; sc.gravity=(0,0,-9.81*2); w.point_cache.frame_end=600; sc.frame_end=600
    def add(o,ty,sh,**k):
        bpy.context.view_layer.objects.active=o; o.select_set(True); bpy.ops.rigidbody.object_add(type=ty); b=o.rigid_body; b.collision_shape=sh; b.friction=.35; b.restitution=.1; b.use_margin=True; b.collision_margin=.0004*K/4; o.select_set(False); return b
    me=lathe('j',[(0,-.004),(.05,-.004),(.05,.14),(.0276+.0,.14),(.0276,.0775),(.0325,.069),(.0335,.061),(.0335,.0075),(.030,.0045),(0,.0042)],64,0); me.transform(Matrix.Scale(K,4)); jo=bpy.data.objects.new('j',me); C.objects.link(jo); add(jo,'PASSIVE','MESH'); r=random.Random(5); L=[]
    for i in range(132):
        k=r.choice([0,0,0,0,0,1,2,2,3,3]); a,h,_=COIN[k]; m=lathe('c',[(0,-h/2),(a,-h/2),(a,h/2),(0,h/2)],28,0); m.transform(Matrix.Scale(K,4)); o=bpy.data.objects.new('c',m); C.objects.link(o); o.location=(r.uniform(-.013,.013)*K,r.uniform(-.013,.013)*K,(.03+i*.0040)*K); o.rotation_euler=(r.uniform(-1,1),r.uniform(-1,1),0); add(o,'ACTIVE','CONVEX_HULL'); L.append((k,o))
    for f in range(1,601): sc.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get(); out=[]
    for k,o in L:
        m=o.evaluated_get(dg).matrix_world; q=m.to_quaternion(); p=m.translation/K-q@V((0,0,COIN[k][1]/2))
        if math.hypot(p.x,p.y)<.034 and 0<p.z<.088: out.append((k,[round(v,6) for v in p],[round(v,5) for v in q]))
    json.dump(out,open(TEX+'coins.json','w')); print('COINS',len(out),max(p[1][2] for p in out))

def files():
    grit=lambda n,c1,c2:mt(n,lambda m:grit_(m,c1,c2))
    def grit_(m,c1,c2):
        o=m.n('TexCoord').outputs['Object']; v=m.n('TexVoronoi'); v.inputs['Scale'].default_value=4200; m.L.new(o,v.inputs['Vector']); g=m.sep(v.outputs['Color']); x=m.n('SeparateXYZ'); m.L.new(o,x.inputs[0]); w=m.math('ADD',m.math('MULTIPLY',m.math('ABSOLUTE',x.outputs[0]),13),m.math('MULTIPLY',m.noise(60,5,.65),.9)); bald=m.ramp(w,1.05,.62); pk=m.ramp(m.math('ADD',m.noise(260,4,.7),m.math('MULTIPLY',bald,.25)),.50,.72)
        c=m.mix(m.ramp(g[0],.3,.9),c1,c2); c=m.mix(m.math('MULTIPLY',bald,.55),c,(.40,.33,.30)); c=m.mix(m.math('MULTIPLY',pk,.75),c,(.70,.60,.55)); m.set(Base_Color=c,Roughness=.85); m.bump(m.math('MULTIPLY',v.outputs['Distance'],m.math('SUBTRACT',1,m.math('MULTIPLY',bald,.8))),.9,.00016); return m
    g1=grit('grit_grey',(.10,.095,.10),(.34,.32,.33)); g2=grit('grit_black',(.022,.021,.022),(.12,.115,.12)); g3=grit('grit_white',(.42,.39,.36),(.70,.66,.60)); f1=plastic('foam_pink',(.62,.16,.24),.75,scb=0); f2=plastic('foam_white',(.62,.60,.56),.8,scb=0)
    def st(n,x,y,z,rz,L,W,h,g,f,tilt=0,moon=False,roll=0):
        o=[]
        for i in range(48): a=2*pi*i/48; o.append((math.copysign((L-W)/2,math.cos(a))+W/2*math.cos(a),W/2*math.sin(a)))
        P=[];
        for a,b in zip(o,o[1:]+o[:1]):
            k=max(1,int(math.dist(a,b)/.004)); P+=[(a[0]+(b[0]-a[0])*i/k,a[1]+(b[1]-a[1])*i/k) for i in range(k)]
        if moon: P=[(a,b+.010*(1-(a/(L/2))**2)) for a,b in P]
        P=[(a,b*(1-.03*math.exp(-(a/.03)**2))+.00025*mn.noise(V((a*300,b*300,x)))) for a,b in P]; ob(n,extrude(n,P,h,.0005,(0,1,0)),[g,f],T(x,y,z),(roll,tilt,rad(rz)))
    st('nail_file_1',22.0,-17.4,TZ+.0009,-5,.178,.0192,.0040,g1,f1); st('nail_file_2',-.4,-6.9,.0002,8,.150,.018,.0038,g2,f2,0); st('nail_file_3',-14.2,15.2,.0002,35,.178,.026,.0038,g3,f1,0,True); st('nail_file_4',27.6,-10.2,TZ+.0009,70,.090,.0125,.0028,g2,f2)
    b=bmesh.new(); bmesh.ops.create_cube(b,size=1); bmesh.ops.scale(b,vec=(.094,.026,.026),verts=b.verts); bmesh.ops.bevel(b,geom=b.edges[:],offset=.0018,segments=3,affect='EDGES'); bmesh.ops.subdivide_edges(b,edges=[e for e in b.edges if e.calc_length()>.05],cuts=20)
    for v in b.verts: v.co.y*=1-.05*math.exp(-(v.co.x/.02)**2); v.co.z*=1-.07*math.exp(-((v.co.x-.01)/.02)**2)
    me=bpy.data.meshes.new('buffer_block');
    for f in b.faces: f.smooth=True; f.material_index=0 if abs(f.normal.z)>.7 else 1
    b.to_mesh(me); b.free(); ob('buffer_block',me,[g3,mt('foam_lilac',lambda m:(m.used((.42,.30,.50),.85,scb=0,dust=.6),m.bump(m.noise(1600,3),.7,.0003))[0])],T(-30.4,-13.4,.0131),(0,0,rad(60)))
def taper(z,a): return np.interp(z,[q[0] for q in a],[q[1] for q in a])
def tools():
    s=steel(); q=lambda rz,ry=0:Quaternion((0,0,1),rad(rz))@Quaternion((0,1,0),rad(ry))

    u=np.linspace(0,.128,120); hw=taper(u,[(0,.0004),(.0012,.0030),(.005,.0042),(.011,.0040),(.018,.0020),(.026,.0019),(.034,.0030),(.094,.0030),(.102,.0018),(.112,.0017),(.119,.0026),(.1262,.0029),(.128,.0024)]); ht=taper(u,[(0,.0002),(.004,.00045),(.011,.0006),(.018,.0013),(.026,.0018),(.034,.0030),(.094,.0030),(.102,.0017),(.112,.0010),(.120,.0005),(.128,.00025)]); kn=((u>.046)&(u<.082))*.00018*(np.arange(120)%2); z=-.0022*np.exp(-(u/.008)**2)+.0010*np.exp(-((u-.128)/.009)**2)
    ob('cuticle_pusher_1',sweep('cuticle_pusher_1',np.column_stack([u,u*0,z]),hw-kn,ht-kn,2,28),s,T(11.5,-7.4,TZ+.0042),q(-6))
    ob('cuticle_pusher_2',sweep('cuticle_pusher_2',np.column_stack([u,u*0,z]),hw-kn,ht-kn,2,28),metal('steel_rose',(.66,.42,.33),.2),T(7.4,-21.2,.0031),q(2))

    w=mt('orangewood',lambda m:(m.used(m.mix(m.noise(300,4,vec=None,st=(.06,1,1)),(.52,.33,.17),(.70,.50,.29)),.6,fp=.05),m.bump(m.noise(700,3,st=(.05,1,1)),.4,.0002))[0]); v=np.linspace(0,.112,40); hw=taper(v,[(0,.0006),(.010,.0019),(.1,.0020),(.112,.0017)]); ht=taper(v,[(0,.0003),(.012,.0019),(.100,.0020),(.112,.0004)]); me=sweep('orange_stick',np.column_stack([v,v*0,v*0]),hw,ht,2,18); me.materials.append(w)
    for i,(x,y,zz,r) in enumerate([(-18.6,-17.3,.0021,3),(-17.2,-18.6,.0021,14),(4.6,-3.6,.0021,158),(25.2,-21.2,.0021,3)]): ob('orange_stick_%d'%(i+1),me,w,T(x,y,zz),q(r,-3.4 if i==1 else 0))

    e=empty('cuticle_nipper',T(21.6,-11.7,TZ+.0060),(0,0,rad(196)))
    for sg in(1,-1):
        p=spline([(-.0250,.0006*sg,0),(-.0195,.0030*sg,0),(-.011,.0056*sg,0),(0,.0012*sg,.0),(.012,-.0055*sg,0),(.030,-.0118*sg,0),(.055,-.0140*sg,0),(.075,-.0110*sg,0),(.084,-.0075*sg,0)],9); d=np.linspace(0,1,len(p)); hw=taper(d,[(0,.0005),(.06,.0022),(.18,.0042),(.36,.0050),(.50,.0036),(.7,.0030),(.92,.0027),(1,.0012)]); ht=taper(d,[(0,.0012),(.08,.0030),(.2,.0046),(.36,.0024),(.5,.0026),(.8,.0021),(1,.0011)]); p[:,2]+=.0021*sg*np.exp(-((d-.37)/.09)**2); ob('nipper_half',sweep('nipper_half',p,hw,ht,[3.2]*len(p),24),s,parent=e)
        sp=spline([(.010,-.0050*sg,.0),(.022,-.0045*sg,.0),(.034,-.0010*sg,.0),(.043,-.0078*sg,.0)],8); ob('nipper_spring',sweep('nipper_spring',sp,.00025,.0015,6,12),s,parent=e)
    ob('nipper_pin',lathe('nipper_pin',[(0,-.0050),(.0026,-.0050),(.0031,-.0044),(.0031,.0044),(.0026,.0052),(0,.0054)],40),s,parent=e)

    e=empty('nail_clipper',T(30.7,-8.4,TZ+.0008),(0,0,rad(-82)))
    for sg,zz in((1,.0062),(-1,.0012)): p=np.array([(x_,0,zz+(.0030*sg*-1*math.exp(-((x_-.054)/.006)**2) if sg>0 else .0*x_)+(.0008*sg*math.sin(x_*55))) for x_ in np.linspace(0,.056,26)]); ob('clipper_leaf',sweep('clipper_leaf',p,taper(p[:,0],[(0,.0045),(.04,.0058),(.056,.0064)]),.0009,8,20),chrome(),parent=e)
    ob('clipper_lever',sweep('clipper_lever',[(x_,0,.0098+.0045*(max(0,.048-x_)/.05)**1.6) for x_ in np.linspace(-.004,.050,24)],taper(np.linspace(0,1,24),[(0,.0030),(.1,.0044),(1,.0046)]),.0008,7,20),chrome(),parent=e); ob('clipper_pin',lathe('clipper_pin',[(0,0),(.0016,0),(.0016,.0115),(0,.0117)],20),chrome(),(.046,0,0),parent=e)

    e=empty('dust_brush',T(-27.0,-20.6,.0073),(0,0,rad(1))); ob('brush_handle',sweep('brush_handle',np.column_stack([np.linspace(0,.075,40)]+[np.zeros(40)]*2),taper(np.linspace(0,1,40),[(0,.0008),(.03,.0050),(.5,.0068),(.9,.0092),(1,.0090)]),taper(np.linspace(0,1,40),[(0,.0008),(.03,.0045),(.5,.0055),(.9,.0066),(1,.0064)]),2.6,28),plastic('handle_pink',(.66,.30,.34),.25),parent=e); ob('brush_ferrule',sweep('brush_ferrule',[(x_,0,0) for x_ in(.0735,.074,.080,.086,.0865)],[.0088,.0096,.0092,.0096,.009],[.0062,.0070,.0066,.0070,.0064],2.6,32),metal('ferrule',(.70,.68,.64),.2),parent=e)
    k=2600; a=N_.uniform(0,2*pi,k); rr=np.sqrt(N_.uniform(0,1,k)); y,z_=rr*np.cos(a)*.0084,rr*np.sin(a)*.0058; t=np.linspace(0,1,7)[None,:,None]; l=N_.normal(.034,.0016,k); g=N_.normal(size=(k,2))*[.0022,.0012]; P=np.stack([.085+l[:,None]*t[...,0],y[:,None]*(1+1.1*t[...,0]**1.4)+g[:,:1]*t[...,0]**2,np.maximum(z_[:,None]*(1+.8*t[...,0]**1.4)+g[:,1:]*t[...,0]**2-.0012*t[...,0]**2,-.0094)],2); c=np.array([(.70,.62,.55)])*N_.uniform(.7,1.1,(k,1)); hair('brush_bristles',P,.000045,fiber('bristle',.4),c,parent=e)
def swatches(x=-20.5,y=-14.8):
    e=empty('swatch_fan',T(x,y,.0005),(0,0,rad(0))); cl=mt('swatch_clear',lambda m:m.used((.82,.77,.68),.22,fp=.3,sc=.5,dust=.35).set(Subsurface_Weight=.5,Subsurface_Scale=.003)); L=.066; nu,nv=60,14
    G=[]
    for i in range(nu):
        u=i/(nu-1); w=.0034+(.0056-.0034)*float(ss(u,.42,.56)); w*=min(1,max(.02,1-(max(0,.05-u)/.05)**2)**.5,max(.02,1-(max(0,u-.90)/.10)**2.2)**.5); c=float(ss(u,.42,.6))
        G.append([(u*L,w*math.sin(a:=(j/(nv-1)-.5)*2*(.05+1.0*c))/math.sin(.05+1.0*c),.0020*c*(math.cos(a)-math.cos(.05+1.0*c))/(1-math.cos(.05+1.0*c))+.0010*c*math.sin((u-.5)*3)) for j in range(nv)])
    G=np.array(G); order=[0,13,1,11,2,7,3,4,5,12,8,6,10,9,1,13]
    for i,c in enumerate(order):
        a=rad(18+i*9.6+R.uniform(-1.6,1.6)); sh=.55+R.uniform(-.02,.03); o=ob('swatch_%02d'%(i+1),shell('swatch',G,.00085,mi=lambda u,v,s=sh:1 if u>s+.02*math.sin(v*5) and .06<v<.94 else 0),[cl,ink(c) if c!=9 else cl],(-.0062*math.cos(a),-.0062*math.sin(a),.0010+i*.00088),(0,.0+i*.0125,a),e)
    ob('swatch_ring',sweep('swatch_ring',[(.0085*math.cos(t),.0,.0085*math.sin(t)) for t in np.linspace(0,2*pi,48,endpoint=False)],.0008,.0008,2,12,up=(0,1,0),closed=True),chrome(),(-.004,-.002,.0092),(rad(24),rad(10),rad(100)),e)

    N0=np.array([[((u:=i/29)*.024,(w:=.0052*min(1,(u*12+.02)**.5)*max(.05,1-(max(0,u-.8)/.2)**2.4)**.5)*math.sin(a:=(j/11-.5)*2.1)/math.sin(1.05),.0026*(math.cos(a)-math.cos(1.05))/(1-math.cos(1.05))) for j in range(12)] for i in range(30)]); nt=mt('nail_tip',lambda m:m.used((.80,.70,.60),.22,dust=.2).set(Subsurface_Weight=.4,Subsurface_Scale=.002))
    for i,(a,b,r,c,fl) in enumerate([(-8.4,-12.2,.6,None,0),(7.0,-8.7,5.6,3,0),(-5.6,-9.4,.15,None,1),(15.0,-2.0,5.2,1,0),(-16.9,-6.4,1.3,None,0),(3.4,-9.6,3.2,None,0),(-25.2,-17.4,.3,11,0),(24.6,-1.6,2.6,None,1),(-6.8,3.4,2.9,2,0)]): ob('nail_tip_%d'%(i+1),shell('nail_tip',N0,.0004,mi=lambda u,v,c=c:1 if c is not None and .04<v<.96 and u>.04 else 0),[nt,ink(c) if c is not None else nt],T(a,b,.0004+(.0030 if fl else 0)),(pi*fl,0,r))

def towel(x=21.0,y=-12.2,rz=-6):
    W,H=.235,.135; q=[]
    for i in range(60): q.append((H/2-H*i/59,.0016,0))
    for i in range(1,10): a=-pi/2-pi*i/10; q.append((-H/2+.0021*math.cos(a),.0037+.0021*math.sin(a),1))
    for i in range(60): q.append((-H/2+H*i/59+.001,.0058,2))
    for i in range(1,10): a=-pi/2+pi*i/10; q.append((H/2+.0021*math.cos(a),.0079+.0021*math.sin(a),3))
    for i in range(62): q.append((H/2-(H-.007)*i/61,.0100,4))
    q=np.array(q); nx=110; X=np.linspace(-W/2,W/2,nx); G=np.zeros((nx,len(q),3))
    def wob(a,b): return .0022*(mn.noise(V((a*17,b*17,3)))+.5*mn.noise(V((a*45,b*45,8))))
    for i,a in enumerate(X):
        for j,(b,z,l) in enumerate(q): f=.35+z/.0100; G[i,j]=(a+.0022*mn.noise(V((b*30,l,a*4)))*(1 if abs(a)>W/2-.02 else .3)+l*.0008,b+.0020*mn.noise(V((a*22,l*3,1)))+(.0015*mn.noise(V((a*60,l*3,4)))),max(.0008,z+max(-.0006*f,wob(a,b))*f*.55))
    e=empty('towel',T(x,y),(0,0,rad(rz))); base=(.50,.40,.385); tm=mt('towel_base',lambda m:m.set(Base_Color=(.30,.225,.215),Roughness=.95)); ob('towel_cloth',shell('towel_cloth',G,.0013),tm,parent=e)

    du=np.gradient(G,axis=0); dv=np.gradient(G,axis=1); nr=np.cross(dv,du); nr/=np.linalg.norm(nr,axis=2)[...,None]; nr=-nr; lay=q[:,2]; nu,nl=int(W/.00135),None; pts=[];ns=[];tg=[]
    arc=np.concatenate([[0],np.cumsum(np.hypot(np.diff(q[:,0]),np.diff(q[:,1])))]); jv=np.interp(np.arange(0,arc[-1],.00135),arc,np.arange(len(q)))
    for j in jv:
        j0=min(int(j),len(q)-2); f=j-j0; l=lay[j0]; ed=min(abs(q[j0,0]+H/2),abs(q[j0,0]-H/2))
        for i in np.linspace(0,nx-1.001,nu):
            i=min(nx-1.001,max(0,i+R.uniform(-.25,.25))); i0=int(i); g=i-i0; side=abs(X[i0])>W/2-.006
            if l in(0,2) and ed>.009 and not side: continue
            P=(G[i0,j0]*(1-g)+G[i0+1,j0]*g)*(1-f)+(G[i0,j0+1]*(1-g)+G[i0+1,j0+1]*g)*f; n=nr[i0,j0]; s=-1 if l in(0,) else 1
            pts.append(P); ns.append(n*s); tg.append(du[i0,j0]/np.linalg.norm(du[i0,j0]))
    P=np.array(pts); n=np.array(ns); t=np.array(tg); k=len(P); zc=np.array([(0 if a[2]<.004 else 1) for a in P]); n[(n*np.array([0,0,1])).sum(1)<-.2]*=1; b=np.cross(n,t); an=N_.uniform(-.9,.9,k)+(N_.integers(2,size=k))*pi; d=t*np.cos(an)[:,None]+b*np.sin(an)[:,None]; h=N_.normal(.0017,.00035,k); lean=N_.normal(size=(k,3))*.00055; w=N_.normal(.00055,.0001,k); Q=[]
    for m,(uu,vv) in enumerate([(-.6,-.35),(-1.,.45),(-.55,.95),(.45,1.),(1.,.5),(.6,-.3)]): Q.append(P+d*(w*uu)[:,None]+n*(h*vv)[:,None]+lean*max(0,vv))
    Q=np.stack(Q,1); c=np.array(base)*N_.uniform(.80,1.12,(k,1)); s1=np.array([mn.noise(V((p[0]*28,p[1]*28,p[2]*50+2))) for p in P]); s2=np.array([mn.noise(V((p[0]*20+9,p[1]*20,6))) for p in P])
    for s,th,cc in((s1,.36,COL[3]),(s2,.40,COL[1])): f=ss(s,th,th+.13)[:,None]*.75; c=c*(1-f)+np.array(cc)*f
    dy=ss(s2,-.1,-.5)[:,None]*.35; c=c*(1-dy)+np.array([.26,.19,.16])*dy; hair('towel_loops',Q,.00021,fiber(),c,parent=e); print('LOOPS',k)
def fold(size,seed,folds,n=84,tilt=(58,80),asp=1.,wr=.0006,round_=False,smooth=1,flat=.0):
    """render script"""
    r=random.Random(seed); u=np.linspace(-1,1,n); X,Y=np.meshgrid(u*size/2,u*size/2*asp,indexing='ij')
    if round_: q=np.maximum(np.abs(X),np.abs(Y))/(np.hypot(X,Y)+1e-9); X,Y=X*q,Y*q
    P=np.stack([X,Y,np.zeros_like(X)],2); P[...,2]=wr*np.array([[mn.noise(V((a*60,b*60,seed))) for b in Y[0]] for a in X[:,0]])
    for _ in range(folds):
        a=r.uniform(0,2*pi); t=rad(r.uniform(*tilt)); m=np.array([math.cos(a)*math.sin(t),math.sin(a)*math.sin(t),-math.cos(t)]); d=(P@m); lim=np.percentile(d,r.uniform(52,82)); f=d>lim; P=np.where(f[...,None],P-2*(d-lim)[...,None]*m,P)
    for _ in range(smooth): Q=P.copy(); Q[1:-1,1:-1]=.5*P[1:-1,1:-1]+.125*(P[2:,1:-1]+P[:-2,1:-1]+P[1:-1,2:]+P[1:-1,:-2]); P=Q
    P[...,2]-=P[...,2].min(); z=P[...,2]; P[...,2]=z*(1-flat); P[...,:2]-=P[...,:2].reshape(-1,2).mean(0); return P
def wipes():
    def cloth(m,file,k,tr,bn):
        c=m.tex(file,m.uvm((.49,.49,1),(k%2*.5+.005,.5-k//2*.5+.005,0))); uv=m.uvm(); v=m.n('TexVoronoi'); v.inputs['Scale'].default_value=bn; v.inputs['Randomness'].default_value=.0; m.L.new(uv,v.inputs['Vector']); fi=m.noise(1,3,.7,vec=m.uvm((260,260,1))); m.set(Base_Color=m.mix(m.math('MULTIPLY',fi,.3),c,(.0,.0,.0),'MULTIPLY'),Roughness=.92); m.bump(m.math('ADD',m.ramp(v.outputs['Distance'],.18,.36),m.math('MULTIPLY',fi,.8)),.55,.00022)
        t=m.n('BsdfTranslucent'); m.L.new(c,t.inputs[0]); x=m.n('MixShader'); x.inputs[0].default_value=tr; m.L.new(m.p.outputs[0],x.inputs[1]); m.L.new(t.outputs[0],x.inputs[2]); m.L.new(x.outputs[0],m.out.inputs[0]); return m
    pm=[mt('wipe_blue_%d'%k,lambda m,k=k:cloth(m,'pads_c.jpg',k,.22,26)) for k in range(4)]; tm=[mt('tissue_%d'%k,lambda m,k=k:cloth(m,'tissue_c.jpg',k,.35,44)) for k in range(4)]
    fz=[]
    for i,(x,y,z,rz,sz,fo,k,rd) in enumerate([(-24.4,-4.6,0,.4,.055,2,0,1),(-27.2,-2.4,0,2.0,.055,3,1,1),(-24.9,-1.4,.0046,3.4,.052,2,2,0),(-28.4,-5.6,.0,5.0,.055,2,3,1),(-21.4,-5.4,0,1.2,.05,1,3,0),(8.4,-3.9,.0,2.5,.050,2,0,1),(-11.7,-12.4,0,.9,.050,3,2,0),(-26.4,-3.8,.0085,4.2,.05,3,1,1)]):
        P=fold(sz,40+i,fo,58,(64,82),1.,.0012,bool(rd),2,.25); ob('wipe_blue_%d'%(i+1),shell('wipe_blue',P,.00042),pm[k],T(x,y,z+.0006),(0,0,rz)); E=np.concatenate([P[0],P[-1],P[:,0],P[:,-1]]); c,s=math.cos(rz),math.sin(rz); E=E[N_.choice(len(E),70)]; fz.append(np.column_stack([E[:,0]*c-E[:,1]*s+x/100,E[:,0]*s+E[:,1]*c+y/100,E[:,2]+TOP+z+.0004]))
    fz=np.concatenate(fz); lint('wipe_fuzz',fz,.0022,.0000075,np.tile([[.34,.50,.70]],(len(fz),1)))
    for i,(x,y,rz,sz,fo,k,fl) in enumerate([(-22.4,6.6,.7,.115,7,0,.25),(-38.2,-10.4,2.2,.115,6,1,.3),(10.4,17.2,4.0,.11,7,3,.3),(36.3,-2.9,1.0,.115,8,2,.2)]): P=fold(sz,60+i,fo,96,(38,78),.9,.0012,False,1,fl); ob('tissue_%d'%(i+1),shell('tissue',P,.00010),tm[k],T(x,y,.0004),(0,0,rz))
def paper():
    def sh(n,x,y,z,w,l,rz,curl,m,seed): G=np.array([[(w*(i/30-.5),l*(j/40-.5),curl*abs(j/20-1)**3*(1+.3*mn.noise(V((i*.1,j*.1,seed))))+.0010*(mn.noise(V((i*.12,j*.12,seed+9)))+.5)) for j in range(41)] for i in range(31)]); G[...,2]-=G[...,2].min(); ob(n,shell(n,G,.00022),m,T(x,y,z+.0004),(0,0,rad(rz)))
    sh('receipt',-34.0,16.3,0,.057,.118,95,.008,cell('receipt','misc.jpg',.5,.3125,.5,.6875,.75),4); sh('appointment_card',-38.0,-2.6,0,.088,.054,-24,.0008,cell('apptcard','misc.jpg',0,.3125,.5,.375,.5),7)

def uvlamp(x=33.7,y=12.5,rz=-12):
    e=empty('uv_lamp',T(x,y),(0,0,rad(rz))); W,H,D,th=.098,.076,.150,.0032; na,A=64,np.linspace(0,pi,65); vs=[];fs=[]; rows=[]
    def sec(s,sz,yy,ex=3.2): return [(W*s*math.copysign(abs(math.cos(a))**(2/ex),math.cos(a)),yy,H*sz*abs(math.sin(a))**(2/ex)) for a in A]
    pr=[]
    for i in range(12): t=i/11*pi/2; pr.append((max(.02,math.sin(t)**.5),max(.02,math.sin(t)**.6),D/2-.045*(1-math.cos(t)) if False else D/2-.040*(1-(math.cos(t)))))
    pr+=[(1.0,1.0,.02),(1.0,1.0,-.02),(1.0,.99,-D/2+.012),(.995,.98,-D/2+.004),(.985,.968,-D/2+.0008),(.972,.955,-D/2),(.960,.940,-D/2+.0012),(.955,.930,-D/2+.005),(.95,.92,-D/2+.02),(.94,.90,.0),(.93,.88,.045),(.80,.7,.055),(.02,.02,.056)]
    for s,sz,yy in pr: rows.append(list(range(len(vs),len(vs)+65))); vs+=sec(s,sz,yy)
    m=[]
    for j,(a,c) in enumerate(zip(rows,rows[1:])):
        for i in range(64): fs.append((a[i],a[i+1],c[i+1],c[i])); m.append(1 if j>20 else 0)
    wh=plastic('uvlamp_white',(.70,.655,.56),.30,fp=.32,sc=.35,dust=.6); mi=metal('uvlamp_mirror',(.70,.70,.68),.12,dust=.3); ob('uv_lamp_shell',mesh('uv_lamp_shell',vs,fs,None,m),[wh,mi],(0,0,.0045),parent=e)
    ob('uv_lamp_base',extrude('uv_lamp_base',rr2(.186,.138,.02,10),.0045,.0012,(1,0,0)),[wh,mi],(0,.001,0),parent=e)
    for i in range(9): t=pi*(i+1)/10; ex=2/3.2; ob('uv_led',lathe('uv_led',[(0,0),(.0032,0),(.0032,.0008),(.0024,.0012),(0,.0016)],20),mt('led',lambda m:m.set(Base_Color=(.75,.62,.20),Roughness=.25,Coat_Weight=1.)),(W*.93*math.copysign(abs(math.cos(t))**ex,math.cos(t)),-.01,.0045+H*.885*abs(math.sin(t))**ex),V((0,0,1)).rotation_difference(V((-math.cos(t),0,-math.sin(t)))),e)
    for i in(-1,0,1): ob('uv_button',lathe('uv_button',[(.0062,-.001),(.0062,.0004),(.0055,.0009),(.0050,.0006),(.0050,.0011),(.0042,.0016),(0,.0018)],40),plastic('uvlamp_btn',(.52,.49,.44),.4),(i*.019,-.035,.0045+H*.997),(0,0,0),e)
    ob('uv_window',extrude('uv_window',rr2(.030,.012,.004,8),.0010,.0003),mt('win_black',lambda m:m.used((.010,.009,.010),.08)),(0,-.012,.0045+H*.9985),(0,0,0),e)
    p=spline([(35.2,19.4,.012),(35.8,20.7,.005),(36.6,21.7,.0032),(37.0,22.4,.0032),(37.2,23.3,-.010),(37.1,23.2,-.2),(35,24,-.55),(30,28,-.744)],12); ob('uv_lamp_cord',sweep('uv_lamp_cord',[T(*q_) for q_ in p],.0026,.0026,2,12),plastic('cord_white',(.55,.52,.46),.4))
def cable():
    p=spline([(45.6,2.4,-.25),(45.7,2.4,-.04),(45.35,2.2,-.002),(44.4,1.9,.0021),(42.6,.6,.0021),(41.4,-2.6,.0021),(43.0,-6.2,.0021),(43.6,-10.6,.0021),(42.6,-15.4,.0021),(40.2,-18.4,.0021),(37.6,-18.9,.0021)],16); w=plastic('cable_white',(.62,.59,.53),.38,fp=.2,dust=.45); ob('charge_cable',sweep('charge_cable',[T(*q_) for q_ in p],.0017,.0017,2,12),w)
    e=empty('charge_plug',T(37.6,-18.9,.0030),(0,0,rad(184))); ob('plug_relief',sweep('plug_relief',[(x_,0,0) for x_ in np.linspace(-.004,.008,13)],[.0019+.0004*(i%2) for i in range(13)],[.0019+.0004*(i%2) for i in range(13)],2,20),w,parent=e); ob('plug_body',sweep('plug_body',[(x_,0,0) for x_ in(.0075,.0080,.0095,.021,.0225,.0228)],[.0045,.0054,.0058,.0058,.0054,.0046],[.0022,.0027,.0030,.0030,.0027,.0021],5,32),w,parent=e); ob('plug_metal',sweep('plug_metal',[(x_,0,0) for x_ in(.0225,.0228,.0288,.0291)],[.0041,.0042,.0042,.0040],[.0012,.0013,.0013,.0011],4,28),steel(),parent=e)
def smalls():

    x,y=-24.5,17.2; e=empty('tool_cup',T(x,y)); ob('cup_steel',lathe('cup_steel',[(0,.001),(.024,.001),(.0262,0),(.0272,.002),(.0330,.086),(.0340,.0868),(.0336,.0880),(.0326,.0872),(.0264,.004),(0,.0035)],96),steel(),parent=e)
    hs=[plastic('pen_white',(.70,.66,.6),.25),plastic('pen_black',(.015,.015,.017),.2),plastic('handle_pink',(.66,.30,.34),.25),MT['mt_ow'] if 'mt_ow' in MT else MT['orangewood'],plastic('pen_teal',(.06,.22,.24),.25)]
    for i in range(9):
        a=i*2.4; r=.021; L=R.uniform(.125,.165); p0=np.array([-math.cos(a)*.017,-math.sin(a)*.017,.006]); d=np.array([math.cos(a)*(.029+.017),math.sin(a)*(.029+.017),.086]); d/=np.linalg.norm(d); u=np.linspace(0,1,40); hw=taper(u,[(0,.0012),(.05,.0030),(.70,.0034),(.78,.0026),(.86,.0021),(.90,.0019),(.97,.0010),(1,.0002)]) if i%3 else taper(u,[(0,.0018),(.9,.0020),(.97,.0016),(1,.0004)]); cm=hs[i%5]; tp=[mt('hair_dark',lambda m:(m.set(Base_Color=(.05,.03,.02),Roughness=.6),m)[1]),metal('ferrule',(.70,.68,.64),.2)]
        ob('cup_tool_%d'%(i+1),sweep('cup_tool',p0+np.outer(u*L,d),hw,hw,2,18,up=(1,0,0),mi=(lambda t:2 if t>.90 else 1 if t>.77 else 0) if i%3 else None),[cm,tp[1],tp[0]],parent=e)

    o=[];
    for i in range(4):
        cx=-.030+i*.020
        o+=[(cx-.0052,.004),(cx-.0062,.016)]+[(cx+.0062*math.cos(t),.020+.0062*math.sin(t)) for t in np.linspace(pi,0,9)]+[(cx+.0062,.016),(cx+.0052,.004)]
        if i<3: o+=[(cx+.010+.0048*math.cos(t),.0025+.0040*math.sin(t)) for t in np.linspace(pi*1.05,pi*1.95,7)]
    o+=[(.0372,-.004),(.0355,-.0105),(.030,-.012),(-.030,-.012),(-.0355,-.0105),(-.0372,-.004)]; o=[tuple(q) for q in chaikin(o+[o[0]],1)][:-1]; fm=lambda n,c:mt(n,lambda m:(m.used(c,.9,scb=0,dust=.5),m.bump(m.math('ADD',m.noise(1300,3),m.ramp(m.noise(520,2),.62,.7)),.9,.0005))[0])
    ob('toe_foam_1',extrude('toe_foam',o,.0135,.0011),fm('foam_a',(.62,.26,.36)),T(38.4,-12.2,.0002),(0,0,rad(152))); ob('toe_foam_2',extrude('toe_foam',o,.0135,.0011),fm('foam_a',None),T(-39.4,5.6,.0002),(0,0,rad(74)))

    ob('tape_roll',lathe('tape_roll',[(.0125,.0002),(.0225,.0002),(.0228,.0006),(.0228,.0120),(.0225,.0124),(.0125,.0124),(.0122,.0120),(.0122,.0006),(.0125,.0002)],96,0,mi=lambda a,b:1 if max(a[0],b[0])<.0127 else 0),[mt('tape',lambda m:(m.used((.72,.67,.58),.75,scb=0),m.bump(m.noise(900,2,st=(1,1,.1)),.4,.0002))[0]),mt('cardcore',lambda m:m.used((.36,.25,.15),.9,scb=0))],T(17.2,18.8))
    for i,(x,y,z,c) in enumerate([(20.7,16.0,0,(.74,.42,.42)),(20.9,15.9,.0170,(.80,.76,.70)),(6.4,13.4,0,(.66,.30,.36))]):
        e=empty('powder_pot_%d'%(i+1),T(x,y,z),(0,0,i)); ob('pot_body',lathe('pot_body',[(0,.0008),(.013,.0004),(.0150,0),(.0158,.0012),(.0158,.0085),(.0146,.0092),(.0146,.0110),(.0128,.0110),(.0128,.0034),(0,.0030)],72),glass('acrylic',(.97,.97,.97),.22,1.49),parent=e); ob('pot_powder',lathe('pot_powder',[(0,.0031),(.0127,.0035),(.0127,.0078),(.0,.0086)],48),mt('acrylpowder_%d'%i,lambda m:(m.set(Base_Color=c,Roughness=1.),m.bump(m.noise(2500,3),.6,.0003))[0]),parent=e); ob('pot_lid',lathe('pot_lid',[(.0150,.0094),(.0162,.0094),(.0164,.0100),(.0164,.0160),(.0154,.0170),(0,.0170)],96,1,0,.0085,(48,.0003,.0100,.0160)),capm([1,0,1][i]),parent=e)
    e=empty('oil_dropper',T(18.6,12.6),(0,0,1.)); g=[(0,.001),(.011,0),(.0136,.0003),(.0140,.003),(.0140,.040),(.0128,.046),(.0085,.051),(.0082,.058),(.0066,.058),(.0066,.052),(.0112,.045),(.0122,.039),(.0122,.006),(.010,.004),(0,.0038)]; ob('oil_glass',lathe('oil_glass',g,72),glass('glass_amber',(.62,.20,.025),.12),parent=e); ob('oil',lathe('oil',[(0,.0037),(.0100,.0039),(.01228,.006),(.01228,.027),(0,.027)],64,1),mt('oil',lambda m:m.set(Base_Color=(.95,.74,.32),Transmission_Weight=1.,Roughness=0.,IOR=1.47).shadow_clear((.95,.8,.5))),parent=e)
    ob('oil_cap',lathe('oil_cap',[(.0088,.0505),(.0092,.0505),(.0094,.051),(.0094,.061),(.0088,.062),(.0060,.0625),(.0058,.063),(.0062,.066),(.0060,.078),(.0042,.0835),(0,.0845)],96,1,0,.0085,(40,.0004,.0515,.0605)),capm(3),parent=e)
    ob('oil_label',shell('oil_label',np.array([[(.01408*math.cos(t:=-1.3+2.6*i/30),.01408*math.sin(t),.010+.024*j/6) for j in range(7)] for i in range(31)]),-.00005,uvf=lambda i,j:(i/30,.5+.34*(j/6-.5)*1.8)),cell('label_00','labels.jpg',.004,.004,.242,.242,.35),parent=e)

    rb=mt('rubberband',lambda m:m.used((.46,.27,.10),.55,scb=0))
    for x,y,z,sx,s,z2 in((-41.4,12.2,.0009,.017,3,.0),(-37.0,-17.0,.0009,.017,8,.0)): ob('rubber_band',sweep('rubber_band',[((sx+.004*mn.noise(V((math.cos(t),math.sin(t),s)))*2)*math.cos(t),(sx*.72+.006*mn.noise(V((math.cos(t)*1.3,math.sin(t)*1.3,s+4))))*math.sin(t),.0006*(1+math.sin(3*t))) for t in np.linspace(0,2*pi,90,endpoint=False)],.0005,.0008,6,10,closed=True),rb,T(x,y,z))
    P=fold(.06,91,3,70,(50,75),.62,.0016,False,1,.3); ob('candy_wrapper',shell('candy_wrapper',P,.00005),metal('foil',(.78,.62,.30),.22,scb=0),T(-41.0,-20.0,.0004),(0,0,.6))
    v,f=[],[]; b=bmesh.new()
    for i in range(38):
        r=R.choice([.0007,.0010,.0010,.0014]); x,y=R.gauss(5.6,1.5),R.gauss(11.4,1.0); m=Matrix.Translation((x/100,y/100,0))@Matrix.Rotation(R.uniform(0,6),4,'Z')
        def ring(q,z,n=8): return [b.verts.new(m@V((q*math.cos(2*pi*j/n),q*math.sin(2*pi*j/n),z))) for j in range(n)]
        A_=[ring(r*.7,.0001),ring(r,r*.35),ring(r*.55,r*.85)]; b.faces.new(A_[0][::-1]); b.faces.new(A_[2])
        for p,q in zip(A_,A_[1:]):
            for j in range(8): b.faces.new((p[j],p[(j+1)%8],q[(j+1)%8],q[j]))
    me=bpy.data.meshes.new('rhinestones'); b.to_mesh(me); b.free(); ob('rhinestones',me,mt('rhinestone',lambda m:m.set(Base_Color=(.86,.80,.78),Metallic=.85,Roughness=.03)),T(0,0))
def powder():
    k=14000; g=[(-3.,-7.2,4.6,2.0,.26),(13.5,-17.8,4.2,1.6,.10),(-12.2,-10.8,3.2,2.2,.14),(-20,-9,5,3,.10),(0,-10,16,7,.30),(-9.4,-8.6,2.2,1.6,.10)]; I=N_.choice(6,k,p=[a[4] for a in g]); G=np.array(g); x=G[I,0]+N_.normal(size=k)*G[I,2]; y=G[I,1]+N_.normal(size=k)*G[I,3]; ok=(np.abs(x)<44.3)&(np.abs(y)<21.9)&~((np.abs(x)<6)&(y<-10.5)&(N_.random(k)<.72)); x,y=x[ok],y[ok]; k=len(x); s=np.minimum(.00030,np.exp(N_.normal(-9.75,.50,k)))
    n=N_.normal(size=(k,4,3)); n/=np.linalg.norm(n,axis=2)[...,None]; P=np.column_stack([x/100,y/100,np.zeros(k)])[:,None]+n*s[:,None,None]*[1,1,.6]; P[...,2]-=P[...,2].min(1)[:,None]-.00001; q=np.array([(0,1,2),(0,2,3),(0,3,1),(3,2,1)]); F=(np.arange(k)[:,None,None]*4+q[None]).reshape(-1,3); me=bpy.data.meshes.new('nail_dust'); me.vertices.add(k*4); me.vertices.foreach_set('co',P.astype(np.float32).ravel()); me.loops.add(len(F)*3); me.loops.foreach_set('vertex_index',F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,len(F)*3,3,dtype=np.int32)); me.update(calc_edges=True); me.validate()
    def f(m):
        r=m.n('NewGeometry').outputs['Random Per Island']; c=m.mix(m.ramp(r,.70,.72),(.78,.70,.64),(.62,.34,.34)); c=m.mix(m.ramp(r,.93,.94),c,(.30,.02,.05)); m.set(Base_Color=c,Roughness=.9); return m
    ob('nail_dust',me,mt('nail_dust',f),T(0,0)); P=np.column_stack([N_.normal(-2,17,170)/100,N_.normal(-8,8,170)/100,np.full(170,TOP+.00003)]); P=P[(np.abs(P[:,0])<.44)&(np.abs(P[:,1])<.22)]; lint('table_lint',P,.0042,.0000095)

PARTS=('table','lamp','bottles','drips','tea','acetone','jar','files','tools','swatches','towel','wipes','paper','uvlamp','cable','smalls','powder')
def make(loc=(0,0,0),rot=0.,parts=PARTS):
    """render script"""
    global C,root,R,N_; R=random.Random(26); N_=np.random.default_rng(26); MT.clear(); ME.clear()
    C=bpy.data.collections.new('manicure_table'); bpy.context.scene.collection.children.link(C); root=bpy.data.objects.new('manicure_table',None); C.objects.link(root); root.empty_display_size=.1
    for p in parts: n=len(C.objects); globals()[p](); print('PART',p,len(C.objects)-n)
    root.location=loc; root.rotation_euler=(0,0,rot) if isinstance(rot,(int,float)) else rot; return root
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if 'sim' in a: simcoins()
    bpy.ops.wm.read_factory_settings(use_empty=True); make(); bpy.data.orphans_purge(do_recursive=True); bpy.ops.file.pack_all(); out=os.path.join(HERE,'..','manicure_table.blend'); bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out),compress=True); print('SAVED',os.path.getsize(out)/1e6,'MB','物体',len(C.objects),'面',sum(len(o.data.polygons) for o in C.objects if o.type=='MESH'),'不重复面',sum(len(m.polygons) for m in bpy.data.meshes),'大件',sorted([(len(m.polygons),m.name) for m in bpy.data.meshes])[-22:])
