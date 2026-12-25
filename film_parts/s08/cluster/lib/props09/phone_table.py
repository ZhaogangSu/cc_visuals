"""render script"""
import bpy,math,os,random
from mathutils import Vector as V,Matrix,Euler,noise
R_=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))));TEX=R_+'/lib/props09/tex/phone_table_';D=bpy.data

def _col():
    c=D.collections.get('座机小桌')
    if not c:c=D.collections.new('座机小桌');bpy.context.scene.collection.children.link(c)
    return c
def _obj(n,data,parent=None):
    o=D.objects.new(n,data);_col().objects.link(o);o.parent=parent;return o
def _mesh(n,vs,fs,m,parent=None,smooth=True,uv=None,mi=None):
    me=D.meshes.new(n);me.from_pydata([tuple(v) for v in vs],[],fs)
    for x in (m if isinstance(m,(list,tuple)) else [m]):me.materials.append(x)
    if mi:me.polygons.foreach_set('material_index',mi)
    me.polygons.foreach_set('use_smooth',[smooth]*len(me.polygons))
    if uv:
        l=me.uv_layers.new(name='UV')
        for p in me.polygons:
            for i in p.loop_indices:l.data[i].uv=uv(me.loops[i].vertex_index,p)
    me.update();return _obj(n,me,parent)
def _root(n,loc,rot):
    o=_obj(n,None);o.empty_display_size=.02;r=(0,0,rot) if isinstance(rot,(int,float)) else rot;o.location=loc;o.rotation_euler=[math.radians(x) for x in r];return o
def _lathe(n,prof,m,seg=96,parent=None):
    k=len(prof);vs=[(r*math.cos(2*math.pi*j/seg),r*math.sin(2*math.pi*j/seg),z) for r,z in prof for j in range(seg)]
    return _mesh(n,vs,[(i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j) for i in range(k-1) for j in range(seg)],m,parent)
def _tube(n,P,r,m,seg=10,parent=None,caps=True):
    """render script"""
    vs=[];t=[(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized() for i in range(len(P))];u=t[0].orthogonal().normalized()
    for i,p in enumerate(P):
        u=(u-t[i]*u.dot(t[i])).normalized();w=t[i].cross(u);q=r(i/(len(P)-1)) if callable(r) else r
        vs+=[p+(u*math.cos(2*math.pi*j/seg)+w*math.sin(2*math.pi*j/seg))*q for j in range(seg)]
    fs=[(i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j) for i in range(len(P)-1) for j in range(seg)]
    if caps:fs+=[tuple(range(seg-1,-1,-1)),tuple(range((len(P)-1)*seg,len(P)*seg))]
    return _mesh(n,vs,fs,m,parent)
def _box(n,s,c,m,bev,parent,seg=3):
    import bmesh
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1)
    for v in bm.verts:v.co=V((v.co.x*s[0]+c[0],v.co.y*s[1]+c[1],v.co.z*s[2]+c[2]))
    bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bev,segments=seg,affect='EDGES',profile=.5);me=D.meshes.new(n);bm.to_mesh(me);bm.free();me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.materials.append(m);return _obj(n,me,parent)

class _N:
    def __init__(s,name):
        s.m=D.materials.new(name);s.nt=s.m.node_tree;s.n=s.nt.nodes;s.b=s.n.get('Principled BSDF');s.out=s.n.get('Material Output')
    def new(s,t):return s.n.new('ShaderNode'+t)
    def put(s,a,sock):
        if isinstance(a,_X):s.nt.links.new(a.s,sock)
        elif hasattr(a,'node'):s.nt.links.new(a,sock)
        else:sock.default_value=(*a,1) if isinstance(a,(tuple,list)) and len(a)==3 and len(sock.default_value)==4 else a
    def f(s,op,*a):
        q=s.new('Math');q.operation=op
        for i,x in enumerate(a):s.put(x,q.inputs[i])
        return _X(s,q.outputs[0])
    def step(s,x,a,b,c=0.,d=1.):
        q=s.new('MapRange');q.interpolation_type='SMOOTHSTEP'
        for i,v in enumerate((x,a,b,c,d)):s.put(v,q.inputs[i])
        return _X(s,q.outputs[0])
    def noise(s,v,sc,det=4,rough=.55,dist=0,stretch=None):
        if stretch:v=s.map(v,scale=stretch)
        q=s.new('TexNoise');s.put(v,q.inputs['Vector'])
        for k,x in(('Scale',sc),('Detail',det),('Roughness',rough),('Distortion',dist)):q.inputs[k].default_value=x
        return _X(s,q.outputs[0])
    def map(s,v,loc=(0,0,0),rot=0,scale=(1,1,1)):
        q=s.new('Mapping');s.put(v,q.inputs[0]);q.inputs['Location'].default_value=loc;q.inputs['Rotation'].default_value=(0,0,rot);q.inputs['Scale'].default_value=scale;return q.outputs[0]
    def xyz(s,v):q=s.new('SeparateXYZ');s.put(v,q.inputs[0]);return [_X(s,o) for o in q.outputs]
    def vec(s,x,y,z=0.):
        q=s.new('CombineXYZ')
        for i,a in enumerate((x,y,z)):s.put(a,q.inputs[i])
        return q.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        q=s.new('Mix');q.data_type='RGBA';q.blend_type=mode;s.put(f,q.inputs[0]);s.put(a,q.inputs[6]);s.put(b,q.inputs[7]);return q.outputs[2]
    def img(s,p,v,data=True,box=False):
        q=s.new('TexImage');q.image=D.images.load(p,check_existing=True);q.image.colorspace_settings.name='Non-Color' if data else 'sRGB';s.put(v,q.inputs[0])
        if box:q.projection='BOX';q.projection_blend=.2
        return q.outputs[0]
    def co(s,k,ob=None):
        q=s.new('TexCoord')
        if ob:q.object=ob
        return q.outputs[k]
    def up(s):q=s.new('NewGeometry');return s.xyz(q.outputs['Normal'])[2]
    def bump(s,h,dist,strength=1.,nrm=None):
        q=s.new('Bump');s.put(h,q.inputs['Height']);q.inputs['Distance'].default_value=dist;q.inputs['Strength'].default_value=strength
        if nrm:s.put(nrm,q.inputs['Normal'])
        return q.outputs[0]
    def bevel(s,r):q=s.new('Bevel');q.samples=4;q.inputs[0].default_value=r;return q.outputs[0]
    def set(s,**k):
        for a,x in k.items():s.put(x,s.b.inputs[a.replace('_',' ')])
        return s.m
class _X:
    def __init__(s,g,k):s.g,s.s=g,k
    def __add__(s,o):return s.g.f('ADD',s,o)
    __radd__=__add__
    def __mul__(s,o):return s.g.f('MULTIPLY',s,o)
    __rmul__=__mul__
    def __sub__(s,o):return s.g.f('SUBTRACT',s,o)
    def __rsub__(s,o):return s.g.f('SUBTRACT',o,s)
    def __truediv__(s,o):return s.g.f('DIVIDE',s,o)
def _once(n,fn):return D.materials.get(n) or fn(_N(n))

def _paper(edge):
    def f(g):
        if edge:
            x,y,z=g.xyz(g.co('Object'));w=g.noise(g.co('Object'),60,2);l=g.f('SINE',(z+w*.0003)*2*math.pi/.00021)*.5+.5
            return g.set(Base_Color=g.mix(l,(.40,.36,.27),(.74,.69,.56)),Roughness=.9,Normal=g.bump(l,.00006))
        uv=g.co('UV');c=g.img(TEX+'便签.jpg',uv,False);h=g.img(TEX+'便签_压痕.png',uv);fib=g.noise(g.co('Object'),2600,3)
        q=g.new('RGBToBW');g.put(c,q.inputs[0]);k=g.step(_X(g,q.outputs[0]),.16,.45)
        return g.set(Base_Color=c,Roughness=k*.40+.46,Subsurface_Weight=.12,Subsurface_Radius=(.0006,.0005,.0004),Normal=g.bump(fib,.00004,.5,g.bump(h,.00022)))
    return _once('LOOK_便签侧' if edge else 'LOOK_便签',f)
def _pbr(n,c,r,metal=0.,bumpy=0.,sc=900,var=.12,**k):
    def f(g):
        o=g.co('Object');a=g.noise(o,55,5);b=g.noise(o,sc,3);d=dict(Base_Color=g.mix(a,tuple(x*(1-var*2) for x in c),tuple(min(1,x*(1+var)) for x in c)),Roughness=a*.22+(r-.11),Metallic=metal,**k)
        if bumpy:d['Normal']=g.bump(b,bumpy)
        return g.set(**d)
    return _once('LOOK_'+n,f)
def _plastic(n,c=(.62,.52,.35)):
    def f(g):
        o=g.co('Object');a=g.noise(o,38,5);b=g.noise(o,1500,2);q=g.new('AmbientOcclusion');q.samples=4;q.inputs['Distance'].default_value=.0035;ao=g.step(_X(g,q.outputs['AO']),.35,.85)
        return g.set(Base_Color=g.mix(ao,tuple(x*y for x,y in zip(c,(.24,.19,.14))),g.mix(a,tuple(x*y for x,y in zip(c,(.86,.80,.68))),c)),Roughness=a*.25+.27,Subsurface_Weight=.08,Subsurface_Radius=(.002,.0014,.0008),Normal=g.bump(b,.00003,.6))
    return _once('LOOK_'+n,f)

def notepad(loc=(0,0,0),rot=0,sheets=26,curl=.006,loose=True):
    """render script"""
    r=_root('便签本',loc,rot);rd=random.Random(76);W,H=.076,.127;B=.0011;_box('便签_底板',(W+.0006,H+.0004,B),(0,0,B/2),_pbr('灰纸板',(.27,.25,.21),.9,bumpy=.00005),.0002,r,1)
    T=sheets*.00021;n,m=15,25
    def lift(x,y,k):
        u=max(0,(x/W+.5)*.62+(.5-y/H)*.55-.62);return curl*k**3*(u/.55)**2+.0004*k*math.sin(x*70)*max(0,.4-y/H)
    vs=[];fs=[];mi=[]
    for q in range(0,sheets,2):
        k=(q+2)/sheets;dx,dy,a=rd.gauss(0,.00016),rd.gauss(0,.0001),rd.gauss(0,.0009);last=q+2>=sheets
        if not last and q%2:continue
        for z0,e in((B+T*q/sheets,(q)/sheets),(B+T*(q+1.9)/sheets,k)):
            b=len(vs)
            for j in range(m):
                for i in range(n):
                    x,y=W*(i/(n-1)-.5),H*(j/(m-1)-.5);g=.5-y/H;f=min(1,g*8);vs.append((x+(dx-a*y)*f,y+(dy+a*x)*f,z0+lift(x,y,e)))
        lo,up=b-n*m,b;ring=[i for i in range(n)]+[j*n+n-1 for j in range(1,m)]+[(m-1)*n+i for i in range(n-2,-1,-1)]+[j*n for j in range(m-2,0,-1)]
        for i in range(len(ring)):p,s=ring[i],ring[(i+1)%len(ring)];fs.append((lo+p,lo+s,up+s,up+p));mi.append(1)
        for j in range(m-1):
            for i in range(n-1):fs.append((up+j*n+i,up+j*n+i+1,up+(j+1)*n+i+1,up+(j+1)*n+i));mi.append(0 if last else 1)
    o=_mesh('便签_纸',vs,fs,[_paper(False),_paper(True)],r,True,lambda i,p:(vs[i][0]/W+.5,vs[i][1]/H+.5),mi);o.data.set_sharp_from_angle(angle=.7)
    _box('便签_胶头',(W+.0003,.0012,T*.96),(0,H/2+.0003,B+T*.48),_pbr('便签胶',(.33,.045,.035),.55,bumpy=.00005),.0003,r,2)
    vs=[];fs=[]
    for i in range(90):
        x=W*(i/90-.5);h=.0009+.0022*max(0,noise.noise(V((x*260,3,1))))+.0006*rd.random();b=len(vs);z=B+T;vs+=[(x,H/2,z+.0002),(x+W/90,H/2,z+.0002),(x+W/90,H/2-h*.55,z+h*.32),(x,H/2-h*.55,z+h*.30)];fs.append((b,b+1,b+2,b+3))
    _mesh('便签_毛边',vs,fs,_paper(True),r,False)
    if loose:
        n=26;vs=[]
        for j in range(n):
            for i in range(n):
                x,y=W*(i/(n-1)-.5),H*.8*(j/(n-1)-.5);c=abs(noise.noise(V((x*34,y*34,5))))+.5*abs(noise.noise(V((x*80,y*80,9))));vs.append((x,y,.0003+.0075*c*(.35+1.1*abs(x/W)+.6*abs(y/H))))
        o=_mesh('撕下的便签',vs,[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(n-1) for i in range(n-1)],_pbr('空白纸',(.74,.70,.59),.85,bumpy=.00004,sc=2200,var=.04),r);o.location=(-.052,-.028,0);o.rotation_euler.z=.62;o['off_table']=True
        zlow=min(v[2] for v in vs)
        for v in o.data.vertices:v.co.z-=zlow-.0001
        o.location.x=-.101
    return r
def pencil(loc=(0,0,0),rot=0,length=.142,color=(.028,.034,.032)):
    """render script"""
    r=_root('铅笔',loc,rot);ra=.0035;seg=72;hexr=lambda a:min(ra/math.cos((a+math.pi/6)%(math.pi/3)-math.pi/6),ra*1.118);tip,cone=.0,.0205;X=[0,.0006,.0018,.0034,.0046]+[.0046+i*.0006 for i in range(1,32)]+[.026,.035,.050,.075,.100,length-.022]+[length-.020+i*.0012 for i in range(15)]+[length-.0012,length-.0004,length]
    vs=[];fs=[];mi=[];S=[]
    for i,x in enumerate(X):
        for j in range(seg):
            a=2*math.pi*j/seg;h=hexr(a);c=.00022+x*(ra*1.118-.0002)/cone*(1+.03*math.sin(3*a+x*900));q=min(h,c)
            if x>length-.021 and x<length-.003:q-=.00038*max(0,noise.noise(V((x*420,math.cos(a)*1.6,math.sin(a)*1.6)))-.18)*2.2
            if x>length-.001:q-=.0004*(x-length+.001)/.001
            S.append(0 if c<h*.985 else 1);vs.append((x,q*math.sin(a),ra+q*math.cos(a)))
    for i in range(len(X)-1):
        for j in range(seg):p=i*seg+j;s=i*seg+(j+1)%seg;fs.append((p,s,s+seg,p+seg));mi.append(2 if X[i]<.0044 else 1 if not(S[p] and S[s] and S[p+seg]) else 0)
    k=(len(X)-1)*seg;fs+=[tuple(range(k,k+seg)),tuple(range(seg-1,-1,-1))];mi+=[1,2]
    def lac(g):
        o=g.co('Object');x,y,z=g.xyz(o);w=g.step(g.noise(o,420,4),.60,.68);t=g.f('LESS_THAN',g.f('ABSOLUTE',x-(length-.0245)),.0006);return g.set(Base_Color=g.mix(w*.7,g.mix(t,color,(.58,.38,.13)),(.42,.27,.13)),Metallic=t*.9,Roughness=w*.4+.20,Coat_Weight=.35,Normal=g.bump(g.noise(o,900,2),.00003))
    wood=lambda g:g.set(Base_Color=g.mix(g.noise(g.co('Object'),700,4,stretch=(.06,1,1)),(.36,.20,.095),(.66,.44,.24)),Roughness=.75,Normal=g.bump(g.noise(g.co('Object'),1600,2,stretch=(1,.15,.15)),.00006))
    o=_mesh('铅笔_身',vs,fs,[_once('LOOK_铅笔漆',lac),_once('LOOK_铅笔木',wood),_pbr('石墨',(.045,.045,.05),.32,.35,bumpy=.00004)],r,True,None,mi);o.data.set_sharp_from_angle(angle=.45)
    e=D.meshes.new('铅笔屑');rd=random.Random(3);v=[];f=[]
    for i in range(14):
        q=rd.uniform(.0001,.0003);c=V((rd.gauss(-.006,.006),rd.gauss(0,.006),q));b=len(v);v+=[c+V(d)*q for d in((1,0,0),(-1,.2,0),(0,1,0),(0,-1,0),(0,0,.8),(0,0,-.9))];f+=[(b+a,b+c_,b+z) for a,c_,z in((0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5))]
    _mesh('铅笔屑',v,f,D.materials['LOOK_石墨'],r,False);return r

def _curve(P,step):
    """render script"""
    Q=[];P=[V(p) for p in P];E=[P[0]*2-P[1],*P,P[-1]*2-P[-2]]
    for i in range(1,len(E)-2):
        a,b,c,d=E[i-1:i+3]
        for k in range(40):t=k/40;Q.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    Q.append(P[-1]);out=[Q[0]];need=step
    for a,b in zip(Q,Q[1:]):
        l=(b-a).length
        while l>=need>0:a=a.lerp(b,need/l);out.append(a.copy());l=(b-a).length;need=step
        need-=l
    return out
def cord(p0,p1,center=(0,0),R=.46,z=.602,drop=.24,gap=.085,side=None,coil=.0050,wire=.00155,d0=None,d1=None,avoid=None,edge=.012,seed=5,mat=None):
    """render script"""
    p0,p1,c=V(p0),V(p1),V((*center[:2],0));m=(p0+p1)/2-c;th=math.radians(side) if side is not None else math.atan2(m.y,m.x);ro=coil+wire;h=z+ro+.0004;w=gap/2/R
    E=lambda a,r,zz:c+V((math.cos(a)*r,math.sin(a)*r,zz));s=1 if (p0-c).cross(V((math.cos(th),math.sin(th),0))).z<0 else -1;A,B=th+s*w,th-s*w;g=ro+.0010;rd=random.Random(seed)
    dirs=[V(d).normalized() if d else V((math.cos(th),math.sin(th),0)) for d in(d0,d1)]
    top=lambda p,a,d,g0:[p,p+d*(.030 if d is dirs[0] else .020),V((p.x*.5+E(a,R-.05,0).x*.5+d.x*g0,p.y*.5+E(a,R-.05,0).y*.5+d.y*g0,h))]
    P=[*top(p0,A,dirs[0],.064),E(A,R-.045,h),E(A,R-.014,h),E(A,R+g*.72,z+g*.55),E(A-s*w*.05,R+g+.001,z-edge-.012),E(A-s*w*.10,R+g+.004,z-drop*.55),E(th+s*w*.42,R+g+.010,z-drop*.93),E(th-s*w*.10,R+g+.014,z-drop),E(th-s*w*.62,R+g+.009,z-drop*.88),E(B-s*w*.05,R+g+.003,z-drop*.50),E(B,R+g+.001,z-edge-.012),E(B,R+g*.72,z+g*.55),E(B,R-.014,h),E(B,R-.045,h),*top(p1,B,dirs[1],.040)[::-1]]
    st=.00016;C=_curve(P,st)
    for q in C:
        if (q-c).to_2d().length<R-.004 and q.z>z-.02:q.z=max(q.z,h)
    if avoid:
        M,x0,x1,y0,y1=avoid;G=M.inverted();e=ro+.0012;k0=int(.024/st);Q=[G@q for q in C]
        def push():
            for q in Q[k0:-k0]:
                o=min(((q.x-x0+e,0,x0-e),(x1+e-q.x,0,x1+e),(q.y-y0+e,1,y0-e),(y1+e-q.y,1,y1+e)))
                if o[0]>0:q[o[1]]=o[2]
        push()
        for _ in range(3):
            w=40;X=[sum((q.to_2d() for q in Q[:2*w+1]),V((0,0)))];
            for i in range(w+1,len(Q)-w):X.append(X[-1]+Q[i+w].to_2d()-Q[i-w-1].to_2d())
            for i in range(max(w,k0),len(Q)-max(w,k0)):q=X[i-w]/(2*w+1);Q[i].x,Q[i].y=q.x,q.y
            push()
        C=[M@q for q in Q]
    n=len(C);L=n*st;vs=[];ph=0.;hand=1.;t0=[(C[min(i+1,n-1)]-C[max(i-1,0)]).normalized() for i in range(n)];u=t0[0].orthogonal().normalized();flip=int(n*.60);K=[]
    for i,q in enumerate(C):
        s_=i*st;end=min(s_,L-s_);k=max(0,min(1,(end-.014)/.012));k=k*k*(3-2*k)
        d=max(0,(z-.02-q.z)/drop);hang=max(0,min(1,(z-.01-q.z)/.03))
        pit=.0039+.0050*hang*(1-.75*d)+.0009*noise.noise(V((s_*22,seed,0)))
        if abs(i-flip)<95:hand=math.cos(math.pi*min(1,(i-flip+95)/190));pit*=.9
        ph+=2*math.pi*st/pit*hand;u=(u-t0[i]*u.dot(t0[i])).normalized();v=t0[i].cross(u)
        a=coil*k*(1-.16*hang*(1-d))*(1+.05*noise.noise(V((s_*60,1,seed))));K.append(q+(u*math.cos(ph)+v*math.sin(ph))*a)
    Q=[K[0]]
    for q in K[1:]:
        if (q-Q[-1]).length>=.0009:Q.append(q)
    mat=mat or _plastic('卷线',(.58,.48,.32));o=_tube('听筒卷线',Q,wire,mat,10);org=E(th,R,z)
    for v in o.data.vertices:v.co-=org
    o.location=org;o['length']=round(L,3);o['drop']=drop;o['th']=th
    for p,i,k in((p0,0,1),(p1,-1,-1)):
        d=(C[40*k if k>0 else -41]-C[i]).normalized();b=_tube('线头护套',[p-d*.002+d*.013*j/8 for j in range(9)],lambda t:.0030-.0011*t,mat,12,o);b.matrix_parent_inverse=Matrix.Translation(-org)
    return o
def cord_for(phone='pr_desk_phone',center=(0,0),R=.46,z=.602,hide=('pr_cord',),**k):
    """render script"""
    bpy.context.view_layer.update();o=D.objects[hide[0]];me=o.data;vs=[o.matrix_world@v.co for v in me.vertices];n={i:[] for i in range(len(vs))}
    for e in me.edges:a,b=e.vertices;n[a].append(b);n[b].append(a)
    def far(s):
        seen={s};q=[s]
        while q:
            q2=[b for a in q for b in n[a] if not(b in seen or seen.add(b))]
            if not q2:return q
            q=q2
    a=far(0);b=far(a[0]);A,B=[sum((vs[i] for i in q),V())/len(q) for q in(a,b)];H=D.objects.get('pr_handset.001')
    if B.z>A.z:A,B=B,A
    if H:
        hc=H.matrix_world@(sum((V(x) for x in H.bound_box),V())/8)
    ph=D.objects[phone];M=ph.matrix_world;G=M.inverted();bd=D.objects.get('pr_phbody');d0=d1=None
    if H:q=G@A-G@hc;d0=M.to_3x3()@V((0,math.copysign(1,q.y),-.25))
    if bd:
        X=[G@bd.matrix_world@V(x) for x in bd.bound_box];lo=[min(p[i] for p in X) for i in(0,1)];hi=[max(p[i] for p in X) for i in(0,1)];q=G@B;d=min(((q.x-lo[0],(-1,0,0)),(hi[0]-q.x,(1,0,0)),(q.y-lo[1],(0,-1,0)),(hi[1]-q.y,(0,1,0))))[1];d1=M.to_3x3()@V(d)
    k={'d0':d0,'d1':d1,'avoid':(M.copy(),lo[0],hi[0],lo[1],hi[1]) if bd else None,**k}
    for h in hide:D.objects[h].hide_render=D.objects[h].hide_viewport=True
    c=cord(A,B,center,R,z,**k);return c
def sway(o,hits,frames,amp=.010,idle=.0006,fps=30):
    """render script"""
    d=o['drop'];th=o['th'];o.shape_key_add(name='静');T=V((-math.sin(th),math.cos(th),0));N_=V((math.cos(th),math.sin(th),0));K=[]
    for n,a in(('顺桌沿',T),('往外',N_)):
        k=o.shape_key_add(name=n);k.slider_min,k.slider_max=-3,3;K.append(k)
        for i,v in enumerate(o.data.vertices):
            q=max(0,(-v.co.z-.018)/d)
            if q:k.data[i].co=v.co+a*amp*q**1.4
    w=math.sqrt(9.81/(d*.72))
    for f in range(0,frames+2):
        t=f/fps;x=idle/amp*math.sin(w*t);y=0
        for h,a in hits:
            if f>=h:s=(f-h)/fps;x+=a*math.sin(w*s)*math.exp(-s*.9);y+=.35*a*abs(math.sin(w*.97*s))*math.exp(-s*1.1)
        for k,v in zip(K,(x,y)):k.value=v;k.keyframe_insert('value',frame=f)
    return o

def _linen(g):
    """render script"""
    g.n.remove(g.b);u,v,_=g.xyz(g.co('UV'));p=.00062;o=g.vec(u,v);w=g.noise(o,90,3)
    a=(u+(w-.5)*.0006)/p;b=(v+(w-.5)*.0005)/p;fa,fb=g.f('FLOOR',a),g.f('FLOOR',b)
    na=g.noise(g.vec(fa*7.31,v*70,1.),1,2);nb=g.noise(g.vec(fb*5.17,u*70,9.),1,2)
    ta=g.f('ABSOLUTE',g.f('SINE',a*math.pi))*(na*.9+.45);tb=g.f('ABSOLUTE',g.f('SINE',b*math.pi))*(nb*.9+.45)
    ck=g.f('PINGPONG',fa+fb,1.);h=g.f('MAXIMUM',ta*(ck*.45+.55),tb*(1.-ck*.45));gap=g.step(h,.62,.20);slub=g.step(g.f('MAXIMUM',na,nb),.60,.74)
    big=g.noise(g.co('Object'),7,4);drt=g.step(v,.0,.03,.80,1.);col=g.mix(slub*.5,g.mix(big,(.56,.47,.33),(.70,.61,.45)),(.42,.32,.19));nrm=g.bump(h,.00020,.9)
    di=g.new('BsdfDiffuse');g.put(col,di.inputs[0]);g.put(nrm,di.inputs['Normal']);tr=g.new('BsdfTranslucent');g.put(g.mix(1.,g.mix(gap,g.mix(slub*.6,(.50,.36,.20),(.26,.16,.08)),(.86,.70,.46)),g.vec(drt,drt,drt),'MULTIPLY'),tr.inputs[0]);g.put(nrm,tr.inputs['Normal'])
    m=g.new('MixShader');m.inputs[0].default_value=.52;g.put(di.outputs[0],m.inputs[1]);g.put(tr.outputs[0],m.inputs[2]);g.put(m.outputs[0],g.out.inputs[0]);return g.m
def lamp(loc=(0,0,0),rot=0,r_bot=.145,r_top=.105,h=.185,z=.215,watts=3.0,color=(1.,.60,.26),tilt=1.6,base=True):
    """render script"""
    r=_root('台灯_亚麻',loc,rot);sh=_obj('灯罩组',None,r);sh.location=(0,0,z);sh.rotation_euler=(math.radians(tilt),math.radians(-tilt*.6),0);n,m=128,16;sl=math.hypot(r_bot-r_top,h);vs=[];uv=[]
    for j in range(m+1):
        t=j/m
        for i in range(n+1):a=2*math.pi*i/n;q=(r_bot+(r_top-r_bot)*t)*(1+.0022*math.sin(8*a+1)*math.sin(math.pi*t));vs.append((q*math.cos(a),q*math.sin(a),h*t));uv.append((a*(r_bot+r_top)/2,t*sl))
    _mesh('灯罩_亚麻',vs,[(j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i) for j in range(m) for i in range(n)],_once('LOOK_亚麻灯罩',_linen),sh,True,lambda i,p:uv[i])
    tr=_pbr('灯罩滚边',(.36,.27,.15),.85,bumpy=.0001,sc=1400)
    for q,zz,s in((r_bot,0,1),(r_top,h,-1)):
        k=(r_top-r_bot)/h;_lathe('灯罩包边',[(q-.0012,zz),(q-.0004,zz-s*.0012),(q+.0009,zz-s*.0009),(q+.0013+k*s*.0006,zz+s*.0006),(q+.0013+k*s*.0088,zz+s*.0088),(q+.0002+k*s*.0098,zz+s*.0098)],tr,n,sh)
    a=2.2;P=[V(((r_bot+(r_top-r_bot)*t+.0011)*math.cos(a+d),(r_bot+(r_top-r_bot)*t+.0011)*math.sin(a+d),h*(.05+.90*t))) for t in(0,.25,.5,.75,1) for d in(-.028,.028)];_mesh('灯罩接缝',P,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(4)],tr,sh)
    br=_pbr('旧黄铜',(.52,.34,.13),.34,1.,bumpy=.00003,var=.22)
    for i in range(3):a=i*2.094+.4;_tube('灯罩架',_curve([V((.008*math.cos(a),.008*math.sin(a),h-.016)),V((r_top*.55*math.cos(a),r_top*.55*math.sin(a),h-.018)),V(((r_top-.002)*math.cos(a),(r_top-.002)*math.sin(a),h-.004))],.004),.0013,br,8,sh)
    _lathe('灯罩顶钮',[(.0001,h+.012),(.004,h+.011),(.0058,h+.006),(.004,h+.001),(.003,h-.004),(.009,h-.006),(.009,h-.017),(.0001,h-.018)],br,32,sh)
    zb=h*.72;gb=_once('LOOK_灯泡',lambda g:g.set(Base_Color=(.9,.85,.75),Emission_Color=color,Emission_Strength=watts*6))
    b=_lathe('灯泡',[(.0001,zb+.034),(.012,zb+.032),(.0235,zb+.021),(.029,zb+.004),(.027,zb-.012),(.018,zb-.028),(.0135,zb-.040),(.013,zb-.046)],gb,40,sh);b.visible_shadow=False;b.visible_diffuse=False
    l=D.lights.new('LOOK_亚麻台灯','POINT');l.energy=watts;l.color=color;l.shadow_soft_size=.024;lo=_obj('亚麻台灯_光',l,sh);lo.location=(0,0,zb);lo.visible_camera=False;r['light']=lo.name;r['watts']=watts
    r['ring']=round(r_bot*(z+zb)/zb,3)
    if base:
        _lathe('灯座石',[(.0001,0),(.066,0),(.0685,.0015),(.0690,.004),(.0690,.017),(.0675,.0205),(.063,.022),(.0001,.022)],_pbr('灯座石',(.10,.085,.07),.22,sc=30,var=.4),96,r)
        _lathe('灯柱',[(.030,.022),(.031,.024),(.029,.028),(.016,.034),(.010,.044),(.0085,.062),(.0125,.070),(.0135,.075),(.0120,.081),(.0085,.088),(.0092,.120),(.0125,.155),(.0135,.172),(.0110,.190),(.0070,.202),(.0070,z+.02),(.0165,z+.022),(.0180,z+.026),(.0180,z+zb-.048),(.0140,z+zb-.044)],br,64,r)
        P=[V((.019+.018*min(1,i/6),.004,z+.030-max(0,i-4)*.0033)) for i in range(34)];rd=random.Random(1);vs=[];fs=[]
        for p in P:
            k=len(vs);vs+=[p+V((math.sin(a)*math.cos(b),math.sin(a)*math.sin(b),math.cos(a)))*.0013 for a in(.01,.8,1.57,2.35,3.13) for b in[2*math.pi*j/8 for j in range(8)]];fs+=[(k+i*8+j,k+i*8+(j+1)%8,k+(i+1)*8+(j+1)%8,k+(i+1)*8+j) for i in range(4) for j in range(8)]
        _mesh('拉链',vs,fs,br,r)
    return r
def flick(r,fn,frames):
    l=D.objects[r['light']].data;w=r['watts'];e=D.materials['LOOK_灯泡'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    for f in range(0,frames+2):
        k=fn(f);l.energy=w*k;l.keyframe_insert('energy',frame=f);e.default_value=w*6*k;e.keyframe_insert('default_value',frame=f)

def desk(center=(0,0),R=.46,z=.602,rings=((.115,.300,.034,1.),(.040,.205,.0335,.7),(-.045,.190,.038,.45)),clean=((.242,.112,.232,.205,-20.),),dust=1.,scratch=1.,replace=None,thick=.024):
    """render script"""
    if replace:D.objects[replace].hide_render=D.objects[replace].hide_viewport=True
    r=_root('旧胡桃桌面',(center[0],center[1],z),0)
    def f(g):
        o=g.co('Object');x,y,_=g.xyz(o);up=g.step(g.up(),.6,.97);wd=R_+'/assets/tex/Wood067/';q=g.map(o,scale=(1/.42,)*3)
        c=g.img(wd+'color.jpg',q,False,True);ro=_X(g,g.new('RGBToBW').outputs[0]);g.put(g.img(wd+'rough.jpg',q,True,True),ro.s.node.inputs[0])
        s=g.new('SeparateColor');g.put(g.img(TEX+'划痕.png',g.map(o,rot=.3,scale=(1/.46,)*3)),s.inputs[0]);hair,deep,fluff=[_X(g,k)*scratch for k in s.outputs]
        big=g.noise(o,5,5,.6,.5);mid=g.noise(o,26,5);fin=g.noise(o,240,3);rad=g.f('SQRT',x*x+y*y)
        ring=None;stain=None
        for i,(a,b,rr,k) in enumerate(rings):
            wob=(g.noise(g.vec(x,y,i*3.7),30,3)-.5)*.0035;d=g.f('SQRT',(x-a)*(x-a)+(y-b)*(y-b))+wob;br=g.step(g.noise(g.vec(x,y,i+9.),24,4),.36,.62)
            e=g.f('MAXIMUM',g.step(g.f('ABSOLUTE',d-rr),.0021,.0003),g.step(g.f('ABSOLUTE',d-(rr-.0036)),.0012,.0002)*.5)*br*k;e=e+g.step(d,rr,rr*.5)*.07*k;ring=e if ring is None else g.f('MAXIMUM',ring,e)
        ring=ring if ring is not None else _X(g,g.f('ADD',0.,0.).s);cl=None
        for a,b,w,h,t in clean:
            t=math.radians(t);u=(x-a)*math.cos(t)+(y-b)*math.sin(t);v=(y-b)*math.cos(t)-(x-a)*math.sin(t);d=g.f('MAXIMUM',g.f('ABSOLUTE',u)-w/2,g.f('ABSOLUTE',v)-h/2)+(mid-.5)*.004;k=g.step(d,-.001,.0045);cl=k if cl is None else cl*k
        wipe=g.step(g.noise(o,7,3,.5,1.2,(1.,2.6,1.)),.34,.60,.18,1.);du=(big*.35+.10)*wipe*g.step(rad,R*.25,R*.95,.55,1.15)*up*dust
        if cl is not None:
            q=g.f('MULTIPLY',cl,1.);du=du*(q*.92+.08)
        du=du*(fin*.9+.45);du=g.f('MINIMUM',g.f('MAXIMUM',du+fluff*up*.55*(cl if cl is not None else 1.),0.),1.)
        c=g.mix(1.,c,g.mix(big,(.50,.40,.32),(.80,.68,.56)),'MULTIPLY');worn=g.step(rad+(mid-.5)*.012,R-.010,R-.002)*g.step(mid,.40,.62)
        c=g.mix(worn*.65,c,(.30,.175,.085));c=g.mix(deep*.75,c,(.28,.17,.085));c=g.mix(hair*.10,c,(.35,.27,.19));c=g.mix(g.f('MINIMUM',ring*.42,1.),c,(.42,.36,.29));c=g.mix(du*.30,c,(.33,.30,.26))
        rough=ro*.30+.16+(mid-.5)*.18+hair*.10+deep*.3+ring*.22+du*.42+worn*.25
        H=hair*-.35+deep*-1.6+ro*-.10+fluff*.5;return g.set(Base_Color=c,Roughness=g.f('MINIMUM',g.f('MAXIMUM',rough,.10),.95),Coat_Weight=.0,Normal=g.bump(H,.00010,.9,g.bump(g.noise(o,14,2),.00025,.35)))
    old=D.materials.get('LOOK_旧胡桃桌面');m=f(_N('LOOK_旧胡桃桌面'));t=thick
    _lathe('桌面_胡桃',[(.0001,0),(R*.5,0),(R*.8,0),(R-.0075,0),(R-.0050,-.0004),(R-.0026,-.0017),(R-.0010,-.0038),(R-.0003,-.0065),(R,-.0095),(R-.0006,-.0125),(R-.0030,-.0145),(R-.0032,-.0162),(R-.0050,-.0185),(R-.0085,-.0215),(R-.0125,-t+.0004),(R-.016,-t),(.0001,-t)],m,192,r);return r

def jack(loc=(0,0,0),normal=(0,1,0),plug=True,drop=.26,run=(.35,.10)):
    """render script"""
    r=_obj('电话插口',None);n=V(normal).normalized();u=V((0,0,1));x=u.cross(n).normalized();r.matrix_world=Matrix.Translation(loc)@Matrix((x,u,n)).transposed().to_4x4()
    pl=_plastic('插口面板',(.60,.52,.38));W,H,T=.070,.114,.0055;w,h=.0118,.0116;vs=[];fs=[];n_=64
    def sq(a,W,H,e):c,s=math.cos(a),math.sin(a);k=(abs(c/(W/2))**e+abs(s/(H/2))**e)**(-1/e);return(c*k,s*k)
    A=[2*math.pi*(i+.5)/n_ for i in range(n_)]
    for W_,H_,z_,e in((W,H,0,18),(W,H,T*.45,18),(W-.0022,H-.0022,T*.80,16),(W-.0060,H-.0060,T,14),(.030,.030,T,10),(w+.0016,h+.0016,T,14),(w,h,T-.0006,20),(w,h,-.010,20)):vs+=[(*sq(a,W_,H_,e),z_) for a in A]
    for j in range(7):fs+=[(j*n_+i,j*n_+(i+1)%n_,(j+1)*n_+(i+1)%n_,(j+1)*n_+i) for i in range(n_)]
    fs.append(tuple(7*n_+i for i in range(n_)));_mesh('插口_面板',vs,fs,pl,r).data.set_sharp_from_angle(angle=.6)
    br=_pbr('触点金',(.75,.52,.20),.25,1.);st=_pbr('螺丝',(.42,.40,.36),.42,1.,bumpy=.00004)
    for i in range(4):_tube('触点',[V((-.0015+i*.00102,.0050,-.0085)),V((-.0015+i*.00102,.0025,-.0040)),V((-.0015+i*.00102,-.0010,-.0075))],.00022,br,6,r)
    for s,a in((1,.35),(-1,1.2)):
        q=_lathe('插口_螺丝',[(.0001,.0015),(.0018,.0014),(.0031,.0007),(.0034,.0)],st,40,r);q.location=(0,s*.0418,T-.0002);b=_box('螺丝槽',(.0060,.0009,.0007),(0,0,.0012),_pbr('旧墙漆',(.40,.36,.29),.8),.00012,r,1);b.location=(0,s*.0418,T-.0002);b.rotation_euler.z=a
    rd=random.Random(4);vs=[];m=200
    for i in range(m):
        a=2*math.pi*i/m;g=noise.noise(V((math.cos(a)*5,math.sin(a)*5,2)));vs+=[(*sq(a,W-.001,H-.001,18),.0011),(*sq(a,W+.0014+.0022*max(0,g+.2),H+.0014+.0022*max(0,g+.2),16),.0001)]
    _mesh('插口_漆边',vs,[(2*i,2*i+1,2*((i+1)%m)+1,2*((i+1)%m)) for i in range(m)],_pbr('旧墙漆',(.40,.36,.29),.8),r)
    if plug:
        cl=_once('LOOK_水晶头',lambda g:g.set(Base_Color=(.86,.80,.62),Roughness=.14,IOR=1.49,Transmission_Weight=.85,Normal=g.bump(g.noise(g.co('Object'),500,3),.00004)));_box('水晶头',(.0096,.0066,.0165),(0,-.0008,T+.0030),cl,.0005,r);_box('水晶头卡舌',(.0032,.0009,.0125),(0,.0044,T+.0052),cl,.0003,r).rotation_euler.x=.0
        z0=loc[2];s0=T+.0110;k=z0-.0022
        P=[(0,-.0010,s0),(0,-.0018,s0+.012),(.002,-.010,s0+.022),(.006,-.05*k/.3,s0+.021),(.004,-k*.55,s0+.013),(.010,-k*.88,s0+.020),(.030,-k+.0035,s0+.040),(.075,-k,s0+.055),(run[0]*.55,-k,run[1]*.55),(run[0]*.8,-k,run[1]*1.15),(run[0],-k,run[1])]
        o=_tube('电话线',_curve(P,.004),.0019,_plastic('电话线',(.55,.46,.31)),10,r)
        for v in o.data.vertices:v.co.y=max(v.co.y,-z0+.0002)
    return r
