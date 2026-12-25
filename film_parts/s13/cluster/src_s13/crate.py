"""render script"""
import bpy,bmesh,math,numpy as np
from mathutils import Vector,noise as MN
from mathutils.bvhtree import BVHTree
D=bpy.data
HX,HY,RC=.2435,.1935,.032;T=.0026;RIM=.0093;HT=.2541
S1=2*(HX-RC);S2=2*(HY-RC);AR=math.pi/2*RC
def frame(u,z,drop=0):
    """render script"""
    seg=[(S1,'L0'),(AR,'c'),(S2,'E0'),(AR,'c'),(S1,'L1'),(AR,'c'),(S2,'E1'),(AR,'c')];P=sum(s for s,_ in seg);u%=P
    cen=[(HX-RC,-HY+RC),(HX-RC,HY-RC),(-HX+RC,HY-RC),(-HX+RC,-HY+RC)];k=0
    for i,(l,n) in enumerate(seg):
        if u<=l or i==7:break
        u-=l
    a=-math.pi/2+(i//2)*math.pi/2
    if i%2==0:
        n=(math.cos(a),math.sin(a));t=(-n[1],n[0]);q=u-l/2;h=HY if i in(0,4) else HX
        return np.array([n[0]*h+t[0]*q,n[1]*h+t[1]*q]),np.array(n),seg[i][1],q
    c=cen[i//2];b=a+u/RC;n=np.array([math.cos(b),math.sin(b)]);return np.array(c)+RC*n,n,'c',u-l/2
def inset(z):
    """render script"""
    return .0045*(1-z/HT)+(.0085 if z<.0300 else 0)
def ulines(pitch,slot):
    L=[];u0=0
    for l,n in[(S1,'L'),(AR,'c'),(S2,'E'),(AR,'c')]*2:
        if n=='c':L+=[(u0+l*k/6,'c',k) for k in range(6)]
        else:
            m=int(l/pitch);off=(l-m*pitch)/2;L.append((u0,'b',-1))
            for k in range(m):L+=[(u0+off+k*pitch+(pitch-slot)/2,'s',k),(u0+off+k*pitch+(pitch+slot)/2,'b',k)]
        u0+=l
    return L,u0
ROWS=[(0,.004,'foot'),(.004,.0255,'fslot'),(.0255,.0300,'foot'),(.0300,.0312,'ledge'),(.0312,.0368,'rib'),(.0368,.0555,'slot'),(.0555,.0585,'mid'),(.0585,.0775,'slot'),(.0775,.0833,'rib'),(.0833,.1020,'slot'),(.1020,.1050,'mid'),(.1050,.1240,'slot'),(.1240,.1298,'rib'),(.1298,.1485,'slot'),(.1485,.1515,'mid'),(.1515,.1700,'slot'),(.1700,.1758,'rib'),(.1758,.1830,'solid'),(.1830,.1875,'hf'),(.1875,.2175,'hand'),(.2175,.2222,'hf'),(.2222,.2300,'solid'),(.2300,HT,'rim')]
def shell(pitch=.0146,slot=.0092):
    U,P=ulines(pitch,slot);nu=len(U);Z=[r[0] for r in ROWS]+[HT];nz=len(ROWS);d=np.full((nu,nz),np.nan)
    for i in range(nu):
        u,k,m=U[i];um=(u+(U[(i+1)%nu][0] if i<nu-1 else P))/2;p,n,side,q=frame(um,0)
        pillar=(k=='b' and m>=0 and m%6==5) or (k=='c' and m in(0,5))
        long=side[0]=='L';end=side[0]=='E'
        for j,(a,b,t) in enumerate(ROWS):
            v=0.
            if t=='rib':v=.0058
            elif t=='ledge':v=0
            elif t=='slot':
                panel=long and abs(q)<.0615 and .083<a<.171
                v=np.nan if (k=='s' and not panel) else (.0048 if pillar and not panel else 0.)
                if panel:v=.0006
            elif t=='mid':
                panel=long and abs(q)<.0615 and .083<a<.171;v=.0006 if panel else(.0048 if pillar else -.0007)
            elif t=='fslot':v=np.nan if (k=='s' and m%2==0) else 0.
            elif t in('hf','hand'):
                if end and abs(q)<.054:v=np.nan if t=='hand' else .0085
                elif end and abs(q)<.0615:v=.0085
                elif long and t=='hand' and k=='s' and abs(q)>.0615:v=np.nan
                else:v=.0048 if pillar else 0.
            elif t=='rim':v=RIM
            elif t=='solid':v=.0048 if pillar else 0.
            d[i,j]=v
    return U,P,Z,d
def build_shell(pitch=.0146,slot=.0092):
    U,P,Z,d=shell(pitch,slot);nu,nz=d.shape;V={};co=[];F=[];lev={}
    def solid(i,j):return 0<=j<nz and not math.isnan(d[i%nu,j])
    def vid(i,j,o):
        k=(i%nu,j,round(o,5))
        if k not in V:
            u=U[i%nu][0];z=Z[j];p,n,_,_=frame(u,z);ins=inset(z if j<4 or True else z);
            if j==3:ins=inset(.0299)
            q=p+n*(o-ins);V[k]=len(co);co.append((q[0],q[1],z));lev.setdefault((i%nu,j),set()).add(round(o,5))
        return V[k]
    for i in range(nu):
        for j in range(nz):
            if solid(i,j):
                for a,b in((0,0),(1,0),(1,1),(0,1)):vid(i+a,j+b,d[i,j]);vid(i+a,j+b,-T)
    def between(i,j,lo,hi):return sorted(o for o in lev[(i%nu,j)] if lo+1e-6<o<hi-1e-6)
    def wall(p,q,lo,hi,flip):
        f=[vid(*p,lo)]+[vid(*p,o) for o in between(*p,lo,hi)]+[vid(*p,hi),vid(*q,hi)]+[vid(*q,o) for o in between(*q,lo,hi)[::-1]]+[vid(*q,lo)];F.append(f[::-1] if flip else f)
    for i in range(nu):
        for j in range(nz):
            if not solid(i,j):continue
            e=d[i,j];F.append([vid(i,j,e),vid(i+1,j,e),vid(i+1,j+1,e),vid(i,j+1,e)]);F.append([vid(i,j,-T),vid(i,j+1,-T),vid(i+1,j+1,-T),vid(i+1,j,-T)])
            for (ii,jj),(p,q),fl in(((i+1,j),((i+1,j),(i+1,j+1)),0),((i-1,j),((i,j),(i,j+1)),1),((i,j+1),((i,j+1),(i+1,j+1)),1),((i,j-1),((i,j),(i+1,j)),0)):
                lo=d[ii%nu,jj] if solid(ii,jj) else -T
                if lo<e-1e-6:wall(p,q,lo,e,fl)
    return co,F
def floor(pitch=.0165,hole=.0112):
    X,Y=HX-.0045-.0085-T+.001,HY-.0045-.0085-T+.001;z0,z1=.0028,.0056
    def ln(h):
        m=int(2*(h-.012)/pitch);o=-m*pitch/2;L=[-h]
        for k in range(m):L+=[o+k*pitch+(pitch-hole)/2,o+k*pitch+(pitch+hole)/2]
        return L+[h]
    A,B=ln(X),ln(Y);na,nb=len(A)-1,len(B)-1;co=[];V={};F=[];r=.022
    sol=lambda i,j:0<=i<na and 0<=j<nb and not(i%2==1 and j%2==1) and not (min(abs(A[i]),abs(A[i+1]))>X-r*.45 and min(abs(B[j]),abs(B[j+1]))>Y-r*.45)
    def v(i,j,z):
        k=(i,j,z)
        if k not in V:V[k]=len(co);co.append((A[i],B[j],z))
        return V[k]
    for i in range(na):
        for j in range(nb):
            if not sol(i,j):continue
            F.append([v(i,j,z1),v(i+1,j,z1),v(i+1,j+1,z1),v(i,j+1,z1)]);F.append([v(i,j,z0),v(i,j+1,z0),v(i+1,j+1,z0),v(i+1,j,z0)])
            for (a,b),(p,q) in(((i+1,j),((i+1,j),(i+1,j+1))),((i-1,j),((i,j+1),(i,j))),((i,j+1),((i+1,j+1),(i,j+1))),((i,j-1),((i,j),(i+1,j)))):
                if not sol(a,b):F.append([v(*p,z0),v(*q,z0),v(*q,z1),v(*p,z1)])
    return co,F
def ob(n,co,F,mats=()):
    me=D.meshes.new(n);me.from_pydata([tuple(c) for c in co],[],F);me.validate();me.update();o=D.objects.new(n,me);bpy.context.scene.collection.objects.link(o)
    for m in mats:me.materials.append(m)
    return o
def bake(o,n):
    dg=bpy.context.evaluated_depsgraph_get();dg.update();me=D.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg);me.name=n;return me
def blob(c,r,seed,m,sq=(1,1,1),amp=.35,sub=4):
    bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1);s=Vector((seed*3.1,seed*1.7,seed*.9))
    for v in bm.verts:
        q=v.co.copy();k=1+amp*MN.fractal(q*1.3+s,1.,2.,4)+.10*MN.noise(q*6+s);v.co=Vector((q.x*sq[0],q.y*sq[1],q.z*sq[2]))*r*k+Vector(c)
    me=D.meshes.new('b');bm.to_mesh(me);bm.free();me.materials.append(D.materials['周转筐_断口']);b=D.objects.new('b',me);bpy.context.scene.collection.objects.link(b);return b
def at(u,z,o=0):
    p,n,_,_=frame(u,z);q=p+n*(o-inset(z));return (q[0],q[1],z)
def crack(u,z0,z1,seed,w=.0007):
    """render script"""
    n=14;co=[];F=[];r=np.random.default_rng(seed);x=0
    for k in range(n):
        t=k/(n-1);z=z1+.004-(z1-z0+.004)*t;x+=r.normal(0,.0016);h=w*(1-t)+.00012
        for a,o in((-h,-.008),(h,-.008),(h,.016),(-h,.016)):p=at(u+x+a,max(z,.031),o);co.append((p[0],p[1],z))
    F=[[0,1,2,3],[4*n-1,4*n-2,4*n-3,4*n-4]]+[[4*k+a,4*k+4+a,4*k+4+(a+1)%4,4*k+(a+1)%4] for k in range(n-1) for a in range(4)]
    return ob('crack',co,F,[D.materials['周转筐_断口']])
def attrs(me,rays=40,seed=0):
    n=len(me.vertices);v=np.empty(n*3,'f4');me.vertices.foreach_get('co',v);v=v.reshape(-1,3);no=np.empty(n*3,'f4');me.vertex_normals.foreach_get('vector',no);no=no.reshape(-1,3)
    bv=BVHTree.FromPolygons([tuple(x) for x in v],[tuple(p.vertices) for p in me.polygons]);r=np.random.default_rng(seed);R=r.normal(0,1,(rays,3));R/=np.linalg.norm(R,axis=1)[:,None];R=[Vector(q) for q in R];cast=bv.ray_cast;ao=np.empty(n,'f4')
    for i in range(n):
        N=Vector(no[i]);c=Vector(v[i])+N*.0004;h=0;B=N*.6
        for q in R:
            x=cast(c,(q if q.dot(N)>0 else -q)+B,.05)[3]
            if x is not None:h+=1-x/.05
        ao[i]=1-h/rays
    E=np.empty(len(me.edges)*2,'i4');me.edges.foreach_get('vertices',E);E=E.reshape(-1,2)
    for _ in range(2):
        t=ao.copy();k=np.ones(n);np.add.at(t,E[:,0],ao[E[:,1]]);np.add.at(t,E[:,1],ao[E[:,0]]);np.add.at(k,E.ravel(),1);ao=(t/k).astype('f4')

    ex=np.empty(n,'f4')
    for i,(x,y,z) in enumerate(v):
        ax,ay=abs(x)-(HX-RC),abs(y)-(HY-RC);dd=math.hypot(max(ax,0),max(ay,0))+min(max(ax,ay),0)-RC;ex[i]=dd+inset(max(z,0))
    for k,a in(('ao',ao),('ex',ex)):
        t=me.attributes.new(k,'FLOAT','POINT');t.data.foreach_set('value',a.astype('f4'))
def warp(me,seed,amp=1.):
    r=np.random.default_rng(seed);n=len(me.vertices);v=np.empty(n*3,'f4');me.vertices.foreach_get('co',v);v=v.reshape(-1,3);x,y,z=v.T.copy();h=np.clip((z-.03)/.22,0,1)
    a=r.uniform(.002,.0055,4)*amp
    v[:,1]+=np.where(y>0,a[0],-a[1])*np.cos(np.clip(x/HX,-1,1)*math.pi/2)**2*h*(np.abs(y)>.12);v[:,0]+=np.where(x>0,a[2],-a[3])*.6*np.cos(np.clip(y/HY,-1,1)*math.pi/2)**2*h*(np.abs(x)>.17)
    v[:,2]+=amp*(-.0022*np.cos(np.clip(x/HX,-1,1)*math.pi/2)**2*h*(np.abs(y)>.15)+r.normal(0,.0012)*x*y/(HX*HY)*h)
    v[:,0]+=amp*r.normal(0,.0025)*h;v[:,1]+=amp*r.normal(0,.0025)*h
    me.vertices.foreach_set('co',v.ravel());me.update()
def patch(u0,z0,w,h,mat,off=.0011,nx=18,nz=12,seed=0,rot=0.):
    """render script"""
    r=np.random.default_rng(seed);co=[];uv=[]
    for j in range(nz+1):
        for i in range(nx+1):
            s,t=i/nx-.5,j/nz-.5;a,b=s*w*math.cos(rot)-t*h*math.sin(rot),s*w*math.sin(rot)+t*h*math.cos(rot)
            lift=.0045*max(0,(s+t-.55))**1.3*4+.00015*MN.noise(Vector((s*7,t*7,seed)))
            co.append(at(u0+a,z0+b,off+max(0,lift)));uv.append((s+.5,t+.5))
    F=[[j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i] for j in range(nz) for i in range(nx)]
    o=ob('patch',co,F,[mat]);l=o.data.uv_layers.new(name='UV')
    for p in o.data.polygons:
        p.use_smooth=True
        for k in p.loop_indices:l.data[k].uv=uv[o.data.loops[k].vertex_index]
    return o
PER=2*S1+2*S2+4*AR
def make(name,seed,hi=True,chips=(),bars=(),cracks=(),labels=()):
    """render script"""
    mp,mb=D.materials['周转筐_塑料'],D.materials['周转筐_断口'];bev=[]
    pc=(.0146,.0092) if hi else (.0205,.0130)
    a=ob('wall',*build_shell(*pc),[mp,mb]);b=ob('floor',*floor(*((.0165,.0112) if hi else(.030,.021))),[mp,mb])
    for o in(a,b):
        bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(o.data);bm.free()
        if hi:
            m=o.modifiers.new('b','BEVEL');m.width=.00075;m.segments=1;m.limit_method='ANGLE';m.angle_limit=math.radians(40);m.profile=.6
    me=[bake(o,'x') for o in(a,b)]
    for o,x in zip((a,b),me):o.modifiers.clear();o.data=x
    if hi and (chips or bars or cracks):
        cut=[blob(at(u,z,.004),r,seed*10+i,mb,sq=(1,1,1.1)) for i,(u,z,r) in enumerate(chips)]+[blob(at(u,z,0),r,seed*10+50+i,mb,amp=.5,sub=3) for i,(u,z,r) in enumerate(bars)]+[crack(*c,seed+i) for i,c in enumerate(cracks)]
        col=D.collections.new('cut')
        for c in cut:col.objects.link(c)
        m=a.modifiers.new('c','BOOLEAN');m.operation='DIFFERENCE';m.operand_type='COLLECTION';m.collection=col;m.solver='EXACT';m.use_self=True;m.material_mode='TRANSFER'
        x=bake(a,'x');a.modifiers.clear();a.data=x
        for c in cut:D.objects.remove(c)
        D.collections.remove(col)
    lb=[patch(*l) for l in labels] if hi else []
    bpy.ops.object.select_all(action='DESELECT')
    for o in[a,b]+lb:o.select_set(True)
    bpy.context.view_layer.objects.active=a;bpy.ops.object.join();me=a.data;me.name=name
    nr=np.empty(len(me.polygons)*3,'f4');me.polygons.foreach_get('normal',nr);me.polygons.foreach_set('use_smooth',np.abs(nr.reshape(-1,3)).max(1)<.9995)
    attrs(me,14 if hi else 10);warp(me,seed);x=me.copy();D.objects.remove(a);x.name=name;D.meshes.remove(me);x.name=name;x.use_fake_user=True
    print(name,'面',len(x.polygons),'点',len(x.vertices),'材质',[m.name for m in x.materials]);return x
