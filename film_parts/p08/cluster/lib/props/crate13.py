"""render script"""
import bpy,os,math,random
from mathutils import Vector,Matrix,noise
from mathutils.bvhtree import BVHTree
D=bpy.data; HERE=os.path.dirname(os.path.abspath(__file__))
PRE='C13_'

class G:
    def __init__(s,name):
        s.m=D.materials.new(PRE+name); s.m.use_nodes=True; s.t=s.m.node_tree; s.N=s.t.nodes; s.b=s.N['Principled BSDF']; s.obj=s.n('TexCoord').outputs['Object']
    def n(s,k): return s.N.new('ShaderNode'+k)
    def put(s,sock,v):
        if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,sock)
        elif hasattr(v,'__len__') and len(v)==3 and len(sock.default_value)==4: sock.default_value=(*v,1)
        else: sock.default_value=v
    def math(s,op,a,b=0.,c=None,clamp=False):
        q=s.n('Math'); q.operation=op; q.use_clamp=clamp; s.put(q.inputs[0],a); s.put(q.inputs[1],b)
        if c is not None: s.put(q.inputs[2],c)
        return q.outputs[0]
    def mul(s,a,b): return s.math('MULTIPLY',a,b)
    def add(s,a,b): return s.math('ADD',a,b)
    def ramp(s,x,a,b,c=0.,d=1.):
        q=s.n('MapRange'); q.interpolation_type='SMOOTHSTEP'; [s.put(q.inputs[i],v) for i,v in enumerate((x,a,b,c,d))]; return q.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        q=s.n('Mix'); q.data_type='RGBA'; q.blend_type=mode; s.put(q.inputs[0],f); s.put(q.inputs[6],a); s.put(q.inputs[7],b); return q.outputs[2]
    def scale(s,v,k,loc=(0,0,0)):
        q=s.n('Mapping'); s.put(q.inputs[0],v); q.inputs['Scale'].default_value=k; q.inputs['Location'].default_value=loc; return q.outputs[0]
    def noise(s,k,d=4,dist=0.,rough=.55,loc=(0,0,0),v=None):
        q=s.n('TexNoise'); q.inputs['Scale'].default_value=1; q.inputs['Detail'].default_value=d; q.inputs['Roughness'].default_value=rough; q.inputs['Distortion'].default_value=dist
        s.put(q.inputs['Vector'],s.scale(v or s.obj,k if hasattr(k,'__len__') else (k,)*3,loc)); return q.outputs[0]
    def attr(s,name): q=s.n('Attribute'); q.attribute_name=name; return q
    def edge(s,r,lo=.02,hi=.20):
        """render script"""
        b=s.n('Bevel'); b.samples=6; b.inputs['Radius'].default_value=r; g=s.n('NewGeometry'); d=s.n('VectorMath'); d.operation='DOT_PRODUCT'; s.t.links.new(b.outputs[0],d.inputs[0]); s.t.links.new(g.outputs['Normal'],d.inputs[1])
        return s.ramp(s.math('SUBTRACT',1.,d.outputs['Value']),lo,hi)
    def bump(s,h,dist,st=1.,nrm=None):
        q=s.n('Bump'); q.inputs['Distance'].default_value=dist; q.inputs['Strength'].default_value=st; s.put(q.inputs['Height'],h)
        if nrm: s.put(q.inputs['Normal'],nrm)
        return q.outputs[0]
    def ball(s,c,r0,r1,k=(1,1,1)):
        """render script"""
        q=s.n('VectorMath'); q.operation='DISTANCE'; s.put(q.inputs[0],s.scale(s.obj,k)); q.inputs[1].default_value=[a*b for a,b in zip(c,k)]; return s.ramp(q.outputs['Value'],r0,r1,1.,0.)
    def rings(s,off,step,wob,v=None,k=(1.,1.,1.)):
        """render script"""
        a=s.scale(v or s.obj,(0,k[1],k[2]),off); w=s.n('TexNoise'); w.inputs['Scale'].default_value=1; w.inputs['Detail'].default_value=3; s.put(w.inputs['Vector'],s.scale(v or s.obj,(2.2,5,5)))
        c=s.n('VectorMath'); c.operation='MULTIPLY_ADD'; s.t.links.new(w.outputs['Color'],c.inputs[0]); c.inputs[1].default_value=(0,wob,wob); s.put(c.inputs[2],a)
        l=s.n('VectorMath'); l.operation='LENGTH'; s.t.links.new(c.outputs[0],l.inputs[0]); r=s.math('DIVIDE',l.outputs['Value'],step); f=s.math('FRACT',r)
        late=s.mul(s.ramp(f,.35,.90),s.ramp(f,.93,1.,1.,0.)); idx=s.math('FLOOR',r); wn=s.n('TexWhiteNoise'); wn.noise_dimensions='1D'; s.put(wn.inputs['W'],idx); return late,wn.outputs['Value']
    def out(s,**k):
        for a,v in k.items(): s.put(s.b.inputs[a.replace('_',' ')],v)
        return s.m

def walnut():
    """render script"""
    g=G('胡桃木'); late,rid=g.rings((0,.075,.055),.0034,.010); fib=g.noise((14,420,420),5); pore=g.ramp(g.noise((26,900,900),2,rough=.7),.60,.72); fig=g.noise((5,30,30),3,.8)
    c=g.mix(g.ramp(fib,.3,.7),(.070,.031,.013),(.150,.074,.033)); c=g.mix(g.mul(late,.75),c,(.030,.013,.006)); c=g.mix(g.ramp(fig,.40,.68,0.,.55),c,(.035,.016,.008)); c=g.mix(g.mul(rid,.30),c,(.19,.10,.045)); c=g.mix(g.mul(pore,.8),c,(.010,.005,.003))

    hand=g.math('MAXIMUM',g.ball((-.200,0,-.012),.030,.085,(.75,1,1)),g.ball((.245,.0,-.03),.030,.075,(.8,1,1))); hand=g.mul(hand,g.ramp(g.noise((14,40,40),4),.28,.55))
    c=g.mix(g.mul(hand,.62),c,g.mix(.55,c,(.34,.185,.085)))

    dirt=g.ramp(g.noise((9,16,16),6,.6),.50,.70); c=g.mix(g.mul(dirt,g.math('SUBTRACT',.60,g.mul(hand,.6))),c,(.018,.010,.006))
    e=g.edge(.0035,.012,.10); e=g.mul(e,g.ramp(g.noise((26,60,60),5,.4,.65),.40,.58)); c=g.mix(e,c,g.mix(fib,(.23,.135,.070),(.38,.25,.145)))

    dv=0
    for p,r,k in(((-.395,.016,-.050),.010,(.55,1,1)),((-.330,.016,-.020),.006,(1,1,.6)),((-.445,.016,-.085),.007,(1,1,1)),((.215,.019,-.006),.005,(.5,1,1)),((-.395,-.016,-.055),.009,(.6,1,1)),((-.290,-.016,-.030),.006,(1,1,.5)),((.285,-.019,-.010),.005,(.6,1,1))):
        q=g.ball(p,r*.35,r,k); dv=g.math('MAXIMUM',dv,q)
    dn=g.mul(dv,g.ramp(g.noise(160,3),.30,.50)); c=g.mix(g.mul(dn,.75),c,(.30,.19,.10))
    scr=g.ramp(g.noise((7,1100,150),2,0,.4,(3,0,0),),.665,.70); c=g.mix(g.mul(scr,.40),c,(.30,.19,.10))
    ro=g.add(g.ramp(g.noise((30,60,60),5),.3,.7,.30,.52),g.mul(late,.05)); ro=g.math('SUBTRACT',ro,g.mul(hand,.15)); ro=g.math('MAXIMUM',ro,g.mul(g.math('MAXIMUM',e,dn),.68))
    h=g.add(g.mul(pore,-.5),g.add(g.mul(fib,.35),g.mul(scr,-.5))); n=g.bump(h,.00022,.8); n=g.bump(g.mul(dv,-1.),.0016,1.,n)
    return g.out(Base_Color=c,Roughness=ro,Normal=n,Specular_IOR_Level=.45)

def blued(name='旧烤蓝',scr=1.):
    """render script"""
    g=G(name); cl=g.noise((9,24,24),6,.5); fine=g.noise((5,1500,1500),2,0,.5); s1=g.mul(g.ramp(fine,.60,.68),g.ramp(g.noise((8,45,45),4,.3),.42,.60)); s2=g.ramp(g.noise((3,520,520),2,0,.45,(7,2,1)),.690,.715); s=g.math('MAXIMUM',g.mul(s1,.55),s2); s=g.mul(s,scr)
    c=g.mix(g.ramp(cl,.35,.68),(.016,.020,.030),(.036,.038,.044)); rust=g.mul(g.ramp(g.noise((26,48,48),7,.4,.68),.60,.72),g.ramp(g.noise((6,9,9),3,0,.5,(4,1,0)),.46,.62)); c=g.mix(g.mul(rust,.8),c,(.070,.030,.014))
    e=g.edge(.0022,.015,.13); e=g.mul(e,g.ramp(g.noise((34,70,70),5,0,.65),.33,.52)); c=g.mix(e,c,(.40,.39,.37)); c=g.mix(g.mul(s,.55),c,(.24,.24,.24))
    oil=g.mul(g.ball((-.055,.017,.004),.028,.075,(.7,1,1)),g.ramp(g.noise((24,50,50),4,.8),.42,.52)); oil=g.math('MAXIMUM',oil,g.mul(g.ball((-.055,-.017,.004),.028,.075,(.7,1,1)),g.ramp(g.noise((24,50,50),4,.8),.42,.52)))
    ro=g.ramp(g.noise((18,70,70),6,.3),.30,.70,.25,.46); ro=g.add(ro,g.mul(rust,.30)); ro=g.math('SUBTRACT',ro,g.mul(e,.08)); ro=g.mix(oil,ro,(.10,.10,.10)); me=g.math('SUBTRACT',.92,g.mul(rust,.6))
    h=g.add(g.mul(s,-1.),g.mul(rust,.8)); return g.out(Base_Color=c,Roughness=ro,Metallic=me,Normal=g.bump(h,.00012,.7),Coat_Weight=g.mul(oil,.8),Coat_Roughness=.05)

def pine():
    """render script"""
    g=G('旧松木'); a=g.attr('板'); mv=g.n('VectorMath'); mv.operation='MULTIPLY_ADD'; g.t.links.new(a.outputs['Vector'],mv.inputs[0]); mv.inputs[1].default_value=(3.1,.05,.03); g.put(mv.inputs[2],g.obj); v=mv.outputs[0]
    late,rid=g.rings((0,.11,.045),.0062,.030,v); fib=g.noise((7,300,300),5,0,.6,v=v); big=g.noise((2.2,8,8),5,.5,v=v)
    c=g.mix(g.ramp(fib,.3,.7),(.150,.088,.042),(.235,.150,.080)); c=g.mix(g.mul(late,.72),c,(.085,.040,.016)); c=g.mix(g.mul(rid,.25),c,(.27,.175,.10))

    vo=g.n('TexVoronoi'); vo.inputs['Scale'].default_value=1; vo.inputs['Randomness'].default_value=1; g.put(vo.inputs['Vector'],g.scale(v,(3.6,8.0,8.0))); kd=g.add(vo.outputs['Distance'],g.mul(g.noise(60,3),.03)); kn=g.ramp(kd,.085,.12,1.,0.); hal=g.ramp(kd,.12,.26,1.,0.); c=g.mix(g.mul(hal,.45),c,(.095,.042,.016)); c=g.mix(kn,c,(.030,.013,.007))

    c=g.mix(g.ramp(big,.36,.68,.10,.70),c,(.075,.062,.047)); sp=g.ramp(g.noise((8,20,20),7,.8,.65),.52,.70); c=g.mix(g.mul(sp,.65),c,(.022,.016,.011))
    ge=g.n('NewGeometry'); sx=g.n('SeparateXYZ'); g.t.links.new(ge.outputs['Position'],sx.inputs[0]); da=g.ramp(g.add(sx.outputs[2],g.mul(g.noise((9,9,1),4),.07)),.045,.085,1.,0.); c=g.mix(g.mul(da,.60),c,(.026,.021,.016))
    ch=g.attr('崩').outputs['Fac']; pr=g.attr('压').outputs['Fac']; ed=g.mul(g.edge(.0035,.02,.16),g.ramp(g.noise((30,70,70),5),.36,.56)); ed=g.mul(ed,.65); c=g.mix(g.mul(pr,.62),c,(.030,.019,.011)); c=g.mix(ed,c,(.27,.185,.105)); c=g.mix(g.mul(ch,.85),c,g.mix(fib,(.24,.145,.070),(.40,.27,.15)))
    crk=g.mul(g.ramp(g.noise((2.6,190,190),2,0,.4,(5,0,0),v=v),.70,.725),g.ramp(big,.42,.6)); c=g.mix(crk,c,(.012,.008,.005)); saw=g.noise((260,6,6),2,.3)
    h=g.add(g.add(g.mul(late,.45),g.mul(fib,.6)),g.add(g.mul(crk,-2.2),g.mul(saw,.18))); ro=g.ramp(g.noise((12,40,40),5),.3,.7,.56,.86); ro=g.math('SUBTRACT',ro,g.mul(pr,.18)); return g.out(Base_Color=c,Roughness=ro,Normal=g.bump(h,.0007,.9),Specular_IOR_Level=.35)

def iron():
    g=G('锈铁箍'); r=g.ramp(g.noise(55,7,.6,.68),.36,.60); c=g.mix(r,(.055,.050,.047),(.095,.036,.014)); c=g.mix(g.ramp(g.noise(170,4,0,.6),.55,.72),c,(.17,.062,.020)); e=g.mul(g.edge(.0012,.02,.16),g.ramp(g.noise(80,4),.4,.55)); c=g.mix(e,c,(.30,.28,.26))
    return g.out(Base_Color=c,Roughness=g.math('SUBTRACT',g.ramp(r,0.,1.,.42,.80),g.mul(e,.2)),Metallic=g.math('SUBTRACT',.85,g.mul(r,.65)),Normal=g.bump(g.noise(260,6,0,.65),.0005,.8))
def wool():
    """render script"""
    g=G('旧军毯'); w=g.n('TexWave'); w.wave_type='BANDS'; w.bands_direction='DIAGONAL'; w.inputs['Scale'].default_value=120; w.inputs['Distortion'].default_value=1.4; w.inputs['Detail'].default_value=2; g.put(w.inputs['Vector'],g.obj); f=g.noise(900,3,0,.7); z=g.noise(14,6,.8)
    c=g.mix(g.ramp(f,.3,.7),(.030,.034,.020),(.085,.088,.056)); c=g.mix(g.mul(w.outputs[1],.45),c,(.026,.028,.018)); c=g.mix(g.ramp(z,.52,.66,0.,.65),c,(.020,.017,.012)); s=g.attr('条').outputs['Fac']; c=g.mix(g.mul(s,.85),c,(.016,.016,.015))
    return g.out(Base_Color=c,Roughness=.95,Specular_IOR_Level=.15,Sheen_Weight=.22,Sheen_Roughness=.5,Normal=g.bump(g.add(w.outputs[1],g.mul(f,.8)),.0011,.9))
def oilpaper():
    g=G('旧油纸'); z=g.noise(26,6,.7); cr=g.ramp(g.math('ABSOLUTE',g.math('SUBTRACT',g.noise(38,4,.9),.5)),0.,.022,1.,0.); c=g.mix(g.ramp(z,.35,.68),(.30,.19,.085),(.17,.095,.036)); c=g.mix(g.mul(cr,.45),c,(.44,.31,.17))
    return g.out(Base_Color=c,Roughness=g.ramp(z,.3,.7,.20,.42),Subsurface_Weight=.15,Subsurface_Radius=(.002,.0012,.0006),Normal=g.bump(g.add(cr,g.noise(240,3)),.0005,.7))
def _tag():
    p=os.path.join(HERE,'tex','crate13_tag.jpg'); g=G('旧标签'); t=g.n('TexImage'); t.image=D.images.load(p,check_existing=True); c=g.mix(g.ramp(g.noise(50,6),.42,.70,0.,.55),t.outputs[0],(.16,.10,.045)); return g.out(Base_Color=c,Roughness=.82,Normal=g.bump(g.noise(300,4),.0002,.6))
_M={}
def M(k,f):
    m=D.materials.get(PRE+k)
    if not m: m=f()
    return m

def _mesh(name,V,F,m,smooth=True,attrs=()):
    me=D.meshes.new(PRE+name); me.from_pydata(V,[],F); me.update(); me.materials.append(m)
    if smooth: me.shade_smooth()
    for n,a in attrs: me.attributes.new(n,'FLOAT','POINT').data.foreach_set('value',a)
    return me
def _axis(L,step,fine):
    """render script"""
    h=L/2; e=[-h+x for x in fine if x<h*.8]; n=max(1,int((L-2*fine[-1])/step)) if fine[-1]<h*.8 else 1; a,b=e[-1],-e[-1]; return e+[a+(b-a)*i/n for i in range(1,n)]+[-x for x in reversed(e)]
def plank(name,dx,dy,dz,seed,split='z',press=(-.215,.232),chips=9):
    """render script"""
    R=random.Random(seed); X=_axis(dx,.005,(0,.0015,.004)); fine=(0,.0007,.0018,.0035,.006,.0095); Y=_axis(dy,.012,fine); Z=_axis(dz,.012,fine)
    def seam(A,L):
        return sorted(set([a for a in A if abs(a)>.0062]+[-.005,-.0026,-.0012,-.0004,.0004,.0012,.0026,.005]))
    if split=='z' and dz>.05: Z=seam(Z,dz)
    if split=='y' and dy>.05: Y=seam(Y,dy)
    long_='x' if dx>max(dy,dz) else 'y'; L=max(dx,dy if long_=='y' else 0); idx={}; V=[];F=[]
    ch=[]
    for _ in range(chips): ch.append((R.uniform(-.47,.47)*L,(R.choice((-1,1)),R.choice((-1,1,1,1))),R.uniform(.006,.030),R.uniform(.0025,.0075)))
    A1=[];A2=[];A3=[]
    def vid(i,j,k):
        q=(i,j,k)
        if q in idx: return idx[q]
        x,y,z=X[i],Y[j],Z[k]; p=Vector((x,y,z)); l=x if long_=='x' else y; t,th=(y,dy) if long_=='x' else (x,dx); top=z
        thin_is_z=dz<.03; a,ah=(t,th/2) if not thin_is_z else (z,dz/2); b,bh=(z,dz/2) if not thin_is_z else (t,th/2)
        br=1 if b>0 else 0; da,db=ah-abs(a),bh-abs(b); near=math.hypot(da,db); chip=0.
        w=.0006+.0009*(noise.noise((l*38,seed,b*9+3))+.6*noise.noise((l*120,seed+4,2)))
        for c,(sa,sb),hw,dp in ch:
            if sa*a>0 and sb*b>0 and abs(l-c)<hw:
                u=abs(l-c)/hw; q_=dp*(1-u**2)*(1+.55*noise.noise((l*230,seed+c*50,1)))*(1 if l<c else 1-u*.5); lack=q_-(da+db*.55)
                if lack>0: w=max(w,.0); chip=max(chip,min(1,lack/.0012)); a-=math.copysign(min(lack*.75,ah*.8),a); b-=math.copysign(lack*.42,b)
        if not chip and da+db<w*2.2: s_=(w*2.2-da-db)*.5; a-=math.copysign(min(s_,ah*.5),a); b-=math.copysign(s_,b)

        gp=0
        if bh>.025 and ((split=='z' and not thin_is_z) or (split=='y' and thin_is_z)):
            jw=.0010+.0012*max(0,noise.noise((l*5,seed,8))); b0=b+.0
            if abs(b0)<.0027 and da<.0001: gp=(1-abs(b0)/.0027); a-=math.copysign(.0050*gp**.5 if abs(b0)<jw else .0014*gp,a)
        a+=(.0013*noise.noise((l*2.2,seed,br*7)) +.0007*noise.noise((l*9,b*22,seed)))*(1 if da<.02 else 1); b+=.0011*noise.noise((l*3.1,seed+9,br*5))
        pr=0.
        for s in press:
            u=abs(l-s-.004*noise.noise((b*14,seed,3)));
            if long_=='x' and u<.013 and da<.0005: e=min(1,(.013-u)/.0035); pr=max(pr,e*(.6+.6*max(0,noise.noise((l*50,b*24,seed))+.35))); a-=math.copysign(.0011*e,a)
        if thin_is_z: p.z=a;
        elif long_=='x': p.y=a
        else: p.x=a
        if thin_is_z:
            if long_=='x': p.y=b
            else: p.x=b
        else: p.z=b
        idx[q]=len(V); V.append(p); A1.append(chip); A2.append(min(1,pr)); A3.append(br+seed*2.); return idx[q]
    nx,ny,nz=len(X)-1,len(Y)-1,len(Z)-1
    for i in range(nx):
        for j in range(ny): F+=[(vid(i,j,0),vid(i,j+1,0),vid(i+1,j+1,0),vid(i+1,j,0)),(vid(i,j,nz),vid(i+1,j,nz),vid(i+1,j+1,nz),vid(i,j+1,nz))]
        for k in range(nz): F+=[(vid(i,0,k),vid(i+1,0,k),vid(i+1,0,k+1),vid(i,0,k+1)),(vid(i,ny,k),vid(i,ny,k+1),vid(i+1,ny,k+1),vid(i+1,ny,k))]
    for j in range(ny):
        for k in range(nz): F+=[(vid(0,j,k),vid(0,j,k+1),vid(0,j+1,k+1),vid(0,j+1,k)),(vid(nx,j,k),vid(nx,j+1,k),vid(nx,j+1,k+1),vid(nx,j,k+1))]
    me=_mesh(name,V,F,M('旧松木',pine),True,(('崩',A1),('压',A2),('板',A3))); me.set_sharp_from_angle(angle=math.radians(38)); return me
def nails(name,P,m,r=.0032):
    """render script"""
    V=[];F=[];n=10; R=random.Random(5)
    for p,d in P:
        d=Vector(d).normalized(); u=d.orthogonal().normalized(); w=d.cross(u); p=Vector(p)+d*R.uniform(-.0002,.0006); b=len(V); q=r*R.uniform(.85,1.15)
        for rr,h in((1.,-.001),(1.,.0005),(.75,.0011)):
            for i in range(n): a=6.2832*i/n; V.append(p+(u*math.cos(a)+w*math.sin(a))*q*rr*(1+.06*R.random())+d*h)
        F+=[(b+k*n+i,b+k*n+(i+1)%n,b+(k+1)*n+(i+1)%n,b+(k+1)*n+i) for k in(0,1) for i in range(n)]+[tuple(b+2*n+i for i in range(n))]
    return _mesh(name,V,F,m)
def strap(name,w,h,side,seed):
    """render script"""
    nx,nz=8,30; V=[];F=[]
    for s in(0,1):
        for i in range(nx+1):
            for k in range(nz+1):
                x,z=(i/nx-.5)*w,(k/nz-.5)*h; x+=.0008*noise.noise((z*30,seed,i>4)); y=side*.0036+(-side)*(.0016*s+.0007*(1+noise.noise((x*60,z*26,seed)))); V.append((x,y,z))
    g=(nx+1)*(nz+1); I=lambda s,i,k:s*g+i*(nz+1)+k
    for i in range(nx):
        for k in range(nz): F.append((I(1,i,k),I(1,i+1,k),I(1,i+1,k+1),I(1,i,k+1)))
        F+=[(I(0,i,0),I(0,i+1,0),I(1,i+1,0),I(1,i,0)),(I(0,i,nz),I(1,i,nz),I(1,i+1,nz),I(0,i+1,nz))]
    for k in range(nz): F+=[(I(0,0,k),I(1,0,k),I(1,0,k+1),I(0,0,k+1)),(I(0,nx,k),I(0,nx,k+1),I(1,nx,k+1),I(1,nx,k))]
    me=_mesh(name,V,F,M('锈铁箍',iron)); import bmesh; bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); me.set_sharp_from_angle(angle=.6); return me
def _child(name,me,parent,mw=None):
    o=D.objects.new(name,me); (parent.users_collection[0] if parent.users_collection else bpy.context.scene.collection).objects.link(o); o.parent=parent
    if mw: o.matrix_local=mw
    return o
def _guntree(root,guns):
    bpy.context.view_layer.update(); inv=root.matrix_world.inverted(); V=[];F=[]
    for o in guns:
        t=inv@o.matrix_world; b=len(V); V+=[t@v.co for v in o.data.vertices]; F+=[tuple(b+i for i in p.vertices) for p in o.data.polygons]
    return BVHTree.FromPolygons(V,F)
def blanket_z(x,y,T):
    f=.0215+.0065*noise.noise((x*5,y*9,2.3))+.0045*(1-abs(noise.noise((x*7+y*5,y*13,7.1)))*3.2)+.0018*noise.noise((x*30,y*34,4))
    w=max(0,abs(y)-.118)/.03; f+=.016*min(1,w)**2*(.6+.8*noise.noise((x*8,y>0,5))); lim=1.
    for dx,dy in((0,0),(.012,0),(-.012,0),(0,.010),(0,-.010)):
        h=T.ray_cast(Vector((x+dx,y+dy,-.2)),Vector((0,0,1)))[0]
        if h: lim=min(lim,h.z-.0008+math.hypot(dx,dy)*.35)
    return max(.0212,min(f,lim))
def blanket(T):
    nx,ny=300,80; V=[];S=[]; W=.314
    for i in range(nx+1):
        for j in range(ny+1):
            x,y=(i/nx-.5)*1.186,(j/ny-.5)*W; V.append((x+.003*noise.noise((x*9,y*9,1)),y,blanket_z(x,y,T))); d=x+.004*noise.noise((y*12,0,3)); S.append(1. if .455<d<.475 or .488<d<.494 else 0.)
    F=[(i*(ny+1)+j,(i+1)*(ny+1)+j,(i+1)*(ny+1)+j+1,i*(ny+1)+j+1) for i in range(nx) for j in range(ny)]; return _mesh('旧军毯',V,F,M('旧军毯',wool),True,(('条',S),))
def paper_sheet(T,x0,x1,y0,y1,seed=3):
    """render script"""
    nx,ny=90,80; H=[[0]*(ny+1) for _ in range(nx+1)]
    for i in range(nx+1):
        for j in range(ny+1):
            x,y=x0+(x1-x0)*i/nx,y0+(y1-y0)*j/ny; h=T.ray_cast(Vector((x,y,.3)),Vector((0,0,-1)))[0]; H[i][j]=max(blanket_z(x,y,T)+.0010,h.z+.0008 if h else 0)
    Z=[r[:] for r in H]
    for _ in range(26):
        Z=[[max(H[i][j],(Z[max(0,i-1)][j]+Z[min(nx,i+1)][j]+Z[i][max(0,j-1)]+Z[i][min(ny,j+1)])/4) for j in range(ny+1)] for i in range(nx+1)]
    V=[];F=[]
    for i in range(nx+1):
        for j in range(ny+1):
            x,y=x0+(x1-x0)*i/nx,y0+(y1-y0)*j/ny; V.append((x,y,Z[i][j]+.0045*abs(noise.noise((x*24,y*30,seed)))+.002*abs(noise.noise((x*70,y*70,seed+2)))))
    for i in range(nx):
        for j in range(ny):
            u,v=i/nx,j/ny; tear=.20+.16*noise.noise((v*3.2,seed,0))+.05*noise.noise((v*17,seed,1))+.018*noise.noise((v*60,seed,2))
            if u>tear: F.append((i*(ny+1)+j,(i+1)*(ny+1)+j,(i+1)*(ny+1)+j+1,i*(ny+1)+j+1))
    return _mesh('旧油纸',V,F,M('旧油纸',oilpaper))
def tag_tex():
    """render script"""
    p=os.path.join(HERE,'tex','crate13_tag.jpg')
    if os.path.exists(p): return
    from PIL import Image,ImageDraw,ImageFont,ImageFilter
    import glob; R=random.Random(4); W,H=1200,600; im=Image.new('RGB',(W,H),(196,170,120)); d=ImageDraw.Draw(im); fp=(glob.glob('/usr/share/fonts/**/*CJK*',recursive=True)+glob.glob('/usr/share/fonts/**/wqy*.ttc',recursive=True)+[None])[0]; F=lambda s:ImageFont.truetype(fp,s) if fp else ImageFont.load_default(s)
    ink=(52,40,34); d.rectangle((70,60,W-60,H-60),outline=ink,width=5)
    for y in(210,330,450): d.line((190,y,W-60,y),fill=ink,width=3)
    d.ellipse((90,250,170,330),fill=(120,90,55),outline=(90,40,20),width=10); d.text((215,95),'顺合货栈  验讫',font=F(76),fill=ink); d.text((215,235),'编 号  0417',font=F(66),fill=ink); d.text((215,355),'件 数  2',font=F(66),fill=ink); d.text((215,470),'勿 压 勿 潮',font=F(50),fill=ink)
    st=Image.new('RGBA',(360,360),(0,0,0,0)); s=ImageDraw.Draw(st); s.ellipse((20,20,340,340),outline=(150,30,22,190),width=12); s.text((92,120),'查讫',font=F(90),fill=(150,30,22,190)); st=st.rotate(17); im.paste(st,(800,190),st)
    px=im.load()
    for _ in range(26000): x,y=R.randrange(W),R.randrange(H); q=R.randint(-24,14); px[x,y]=tuple(max(0,min(255,c+q)) for c in px[x,y])
    im.filter(ImageFilter.GaussianBlur(.8)).save(p,quality=88)
def tag(T,cx,cy,rz):
    w,h=.072,.036; nx,ny=24,12; V=[];U=[]; c,s=math.cos(rz),math.sin(rz)
    for i in range(nx+1):
        for j in range(ny+1):
            u,v=(i/nx-.5)*w,(j/ny-.5)*h; x,y=cx+u*c-v*s,cy+u*s+v*c; k=T.ray_cast(Vector((x,y,.3)),Vector((0,0,-1)))[0]; V.append([x,y,max(blanket_z(x,y,T)+.0012,k.z+.0008 if k else 0)+.004*max(0,u/w+.1)**2]); U.append((i/nx,j/ny))
    for _ in range(6):
        Z=[q[2] for q in V]
        for i in range(nx+1):
            for j in range(ny+1): q=[Z[a*(ny+1)+b] for a,b in((max(0,i-1),j),(min(nx,i+1),j),(i,max(0,j-1)),(i,min(ny,j+1)))]; V[i*(ny+1)+j][2]=max(Z[i*(ny+1)+j],sum(q)/4)
    F=[(i*(ny+1)+j,(i+1)*(ny+1)+j,(i+1)*(ny+1)+j+1,i*(ny+1)+j+1) for i in range(nx) for j in range(ny)]; me=_mesh('旧标签',V,F,M('旧标签',_tag)); uv=me.uv_layers.new(name='UVMap')
    for l in me.loops: uv.data[l.index].uv=U[l.vertex_index]
    return me,Vector(V[ny//2+1*(ny+1)])
def string(P,r=.0006):
    cu=D.curves.new(PRE+'标签绳','CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; s=cu.splines.new('NURBS'); s.points.add(len(P)-1); s.use_endpoint_u=True
    for q,p in zip(s.points,P): q.co=(*p,1)
    m=D.materials.get(PRE+'棉绳')
    if not m: g=G('棉绳'); m=g.out(Base_Color=(.30,.25,.17),Roughness=.9)
    cu.materials.append(m); return cu

def _kids():
    r=D.objects['长木箱']; return r,list(r.children_recursive)
def guns(objs):
    for o in objs:
        o.data=o.data.copy(); ms=o.data.materials
        for i,m in enumerate(ms):
            if m and '木' in m.name: ms[i]=M('胡桃木',walnut)
            elif m and '蓝' in m.name: ms[i]=M('旧烤蓝',blued)
        me=o.data
        if not o.modifiers.get('棱'): b=o.modifiers.new('棱','BEVEL'); b.width=.0011; b.segments=2; b.limit_method='ANGLE'; b.angle_limit=math.radians(40); b.harden_normals=False
def swap(guns_=True,box=True,blanket_=True,paper=True):
    """render script"""
    root,K=_kids(); by=lambda n:[o for o in K if o.name.split('.')[0]==n]; G_=[o for o in K if o.name.startswith('箱里的枪')]
    if guns_: guns(G_)
    if box:
        pm=M('锈铁箍',iron)
        def rep(o,me): o.data=me; o.modifiers.clear()
        for i,o in enumerate(by('侧')): rep(o,plank('侧',1.22,.016,.22,11+i,chips=11))
        for i,o in enumerate(by('端')): rep(o,plank('端',.016,.324,.22,21+i,press=(),chips=5))
        for o in by('底'): rep(o,plank('底',1.22,.322,.016,31,'y',press=(),chips=0))
        for o in by('木箱盖'): rep(o,plank('盖',1.24,.37,.018,41,'y',chips=12))
        for i,o in enumerate(by('箍')):
            s=1 if o.matrix_local.translation.y<0 else -1; rep(o,strap('箍',.034,.222,s,i)); q=_child('箱钉',nails('箍钉',[((x,s*.0014,z),(0,-s,0)) for x,z in((-.009,.088),(.008,.079),(-.006,-.082),(.009,-.091))],pm),o)
        P=[]
        for sx in(-1,1):
            for sy in(-1,1): P+=[((sx*(.602-.004*(n%2)),sy*.1782,.03+.047*n),(0,sy,0)) for n in range(5)]
        _child('箱钉',nails('箱钉',P,pm,.0028),root)
    T=_guntree(root,G_)
    if blanket_:
        for o in by('箱里的旧毯子'): o.data=blanket(T); o.modifiers.clear()
    if paper and G_:
        g2=G_[-1]; c=root.matrix_world.inverted()@g2.matrix_world; a,b=c@Vector((.30,0,0)),c@Vector((.575,0,0)); x0,x1=(a.x,b.x); y=(a.y+b.y)/2
        _child('箱里油纸',paper_sheet(T,x0,max(-.59,min(.59,x1)),y-.052,y+.045),root)
        tag_tex(); c1=root.matrix_world.inverted()@G_[0].matrix_world; q=c1@Vector((-.110,0,-.045)); me,h=tag(T,q.x-.052,q.y+(.030 if q.y<0 else -.030),.55); _child('枪上标签',me,root); _child('标签绳',string([h,h.lerp(q,.35)+Vector((.004,.006,.004)),h.lerp(q,.75)+Vector((-.003,0,.006)),q+Vector((0,0,.004)),q]),root)
    bpy.context.view_layer.update(); return root
def build(loc=(0,0,0),rz=0,**k):
    """render script"""
    r=swap(**k); r.location=loc; r.rotation_euler=(0,0,rz); return r
