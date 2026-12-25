"""render script"""
import bpy,math,random,os,sys
import numpy as np
from mathutils import Vector as V,Euler,noise
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from road import fbm,ss
D=bpy.data;S=bpy.context.scene;rad=math.radians
HAZE=(.0070,.0050,.0039,1)
def col():
    c=D.collections.get('CITY')
    if not c:c=D.collections.new('CITY');bpy.context.scene.collection.children.link(c)
    return c
def mesh(n,v,f,m=None,smooth=False):
    me=D.meshes.new(n);me.from_pydata(v,[],f);me.update();o=D.objects.new(n,me);col().objects.link(o)
    if m:me.materials.append(m)
    if smooth:me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    return o
def attr(o,n,v):o.data.attributes.new(n,'FLOAT','POINT').data.foreach_set('value',v)
def fcurves(b):
    a=b.animation_data
    if not a or not a.action:return []
    return [c for l in a.action.layers for s in l.strips for g in s.channelbags for c in g.fcurves]
def linear(b):
    for c in fcurves(b):
        for k in c.keyframe_points:k.interpolation='LINEAR'
class G:
    """render script"""
    def __init__(s,name,N=None):
        s.m=D.materials.new(name);s.m.use_nodes=True;s.t=s.m.node_tree;s.t.nodes.clear();s.out=s.new('OutputMaterial');s._F=None;s.N=N or S.frame_end
    @property
    def F(s):
        if s._F is None:
            v=s.new('Value');s._F=v.outputs[0]
            for g in(0,s.N+2):s._F.default_value=float(g);s._F.keyframe_insert('default_value',frame=g)
            linear(s.t)
        return s._F
    def new(s,k):return s.t.nodes.new('ShaderNode'+k)
    def put(s,sock,v):
        if hasattr(v,'is_output'):s.t.links.new(v,sock)
        else:sock.default_value=v
    def op(s,o,a,b=0.,c=0.,clamp=False):
        n=s.new('Math');n.operation=o;n.use_clamp=clamp
        for i,v in enumerate((a,b,c)):s.put(n.inputs[i],v)
        return n.outputs[0]
    def at(s,n):a=s.new('Attribute');a.attribute_name=n;return a.outputs['Fac']
    def ramp(s,x,a,w):return s.op('DIVIDE',s.op('SUBTRACT',x,a),w,clamp=True)
    def mix(s,f,a,b):
        m=s.new('Mix');m.data_type='RGBA';s.put(m.inputs[0],f)
        for i,v in((6,a),(7,b)):s.put(m.inputs[i],v if hasattr(v,'is_output') else (*v[:3],1))
        return m.outputs[2]
    def xyz(s,*v):
        n=s.new('CombineXYZ')
        for i,x in enumerate(v):s.put(n.inputs[i],x)
        return n.outputs[0]
    def pos(s):return s.new('NewGeometry').outputs['Position']
    def noise(s,v,sc,det=6.,rough=.6,w=None):
        n=s.new('TexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;n.inputs['Roughness'].default_value=rough
        if w is not None:n.noise_dimensions='4D';s.put(n.inputs['W'],w)
        s.put(n.inputs['Vector'],v);return n.outputs[0]
    def white(s,*v):
        n=s.new('TexWhiteNoise');n.noise_dimensions='3D';s.put(n.inputs['Vector'],s.xyz(*v));return n
    def bsdf(s,color,rough=.8,metal=0.,bump=None,dist=.02,strength=.6):
        b=s.new('BsdfPrincipled');s.put(b.inputs['Base Color'],color if hasattr(color,'is_output') else (*color[:3],1));s.put(b.inputs['Roughness'],rough);b.inputs['Metallic'].default_value=metal
        if bump is not None:p=s.new('Bump');p.inputs['Strength'].default_value=strength;p.inputs['Distance'].default_value=dist;s.put(p.inputs['Height'],bump);s.t.links.new(p.outputs[0],b.inputs['Normal'])
        return b
    def haze(s,sock,near=60.,far=620.,color=HAZE):
        """render script"""
        d=s.new('CameraData').outputs['View Distance'];h=s.op('SUBTRACT',1.,s.op('EXPONENT',s.op('DIVIDE',s.op('MAXIMUM',s.op('SUBTRACT',d,near),0.),-far)));e=s.new('Emission');e.inputs[0].default_value=color
        m=s.new('MixShader');s.t.links.new(h,m.inputs[0]);s.t.links.new(sock,m.inputs[1]);s.t.links.new(e.outputs[0],m.inputs[2]);s.t.links.new(m.outputs[0],s.out.inputs[0]);s.m.cycles.emission_sampling='NONE';return s.m
def plain(n,color,rough=.8,metal=0.,sc=1.5,bump=.02,var=.5):
    if n in D.materials:return D.materials[n]
    g=G(n);q=g.noise(g.pos(),sc,7.,.65);b=g.bsdf(g.mix(g.ramp(q,.32,.36),[c*var for c in color],color),g.op('MULTIPLY_ADD',q,.3,rough-.15),metal,q if bump else None,bump or .02);return g.haze(b.outputs[0])
def brick(n,c1,c2,mortar=(.13,.115,.10)):
    """render script"""
    if n in D.materials:return D.materials[n]
    g=G(n);p=g.pos();s=g.new('SeparateXYZ');g.put(s.inputs[0],p);t=g.new('TexBrick');g.put(t.inputs['Vector'],g.xyz(g.op('ADD',s.outputs[0],s.outputs[1]),s.outputs[2],0.))
    for k,x in(('Scale',1.),('Brick Width',.215),('Row Height',.075),('Mortar Size',.009),('Bias',-.15)):t.inputs[k].default_value=x
    t.inputs['Color1'].default_value=(*c1,1);t.inputs['Color2'].default_value=(*c2,1);t.inputs['Mortar'].default_value=(*mortar,1)
    q=g.noise(p,.55,8.,.65);st=g.noise(g.xyz(g.op('MULTIPLY',g.op('ADD',s.outputs[0],s.outputs[1]),1.),g.op('MULTIPLY',s.outputs[2],.12),0.),2.2,6.,.6);k=g.op('MULTIPLY',g.ramp(q,.25,.5),g.op('MULTIPLY_ADD',g.ramp(st,.35,.3),.6,.4))
    b=g.bsdf(g.mix(k,(.022,.017,.014),t.outputs['Color']),.86,0.,g.op('MULTIPLY',t.outputs['Fac'],-1.),.012);return g.haze(b.outputs[0])
def glow(n,color,strength):
    """render script"""
    g=G(n);e=g.new('Emission');e.inputs[0].default_value=(*color,1);g.put(e.inputs[1],strength(g));t=g.new('BsdfTransparent');a=g.new('AddShader');g.t.links.new(e.outputs[0],a.inputs[0]);g.t.links.new(t.outputs[0],a.inputs[1]);g.t.links.new(a.outputs[0],g.out.inputs[0]);g.m.cycles.emission_sampling='NONE';return g.m
def sheet(n,v,f,k,m):
    o=mesh(n,v,f,m,True);attr(o,'k',k);o.visible_shadow=False;o.visible_diffuse=False;return o
def disc(n,m,loc,rx,ry,rot,rings=9,seg=32):
    v=[(0,0,0)];k=[1.]
    for i in range(1,rings+1):r=i/rings;v+=[(r*rx*math.cos(j/seg*math.tau),r*ry*math.sin(j/seg*math.tau),0) for j in range(seg)];k+=[max(0,(math.exp(-r*r*4.2)-.015)/.985)]*seg
    f=[(0,1+j,1+(j+1)%seg) for j in range(seg)]+[(1+(i-1)*seg+j,1+i*seg+j,1+i*seg+(j+1)%seg,1+(i-1)*seg+(j+1)%seg) for i in range(1,rings) for j in range(seg)]
    o=sheet(n,v,f,k,m);o.location=loc;o.rotation_euler=rot;return o
FACE=(0,rad(90),0)
def light(n,kind,loc,energy,color,size):
    d=D.lights.new(n,kind);d.energy=energy;d.color=color;o=D.objects.new(n,d);col().objects.link(o);o.location=loc
    if kind=='SUN':d.angle=size
    else:d.shadow_soft_size=size
    return o
class Bld:
    """render script"""
    def __init__(s):s.d={}
    def add(s,m,v,f):q=s.d.setdefault(m,([],[]));k=len(q[0]);q[0].extend(v);q[1].extend([tuple(k+i for i in t) for t in f])
    def box(s,m,c,z,rz=0.,bev=0.):
        """render script"""
        cx,cy,cz=c;x,y,h=z[0]/2,z[1]/2,z[2]/2;C,Q=math.cos(rz),math.sin(rz);W=lambda a,b,e:(cx+a*C-b*Q,cy+a*Q+b*C,cz+e)
        if not bev:s.add(m,[W(a*x,b*y,e*h) for a in(-1,1) for b in(-1,1) for e in(-1,1)],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]);return
        def ring(x,y,k,e):return [W(a,b,e) for a,b in((-x+k,-y),(x-k,-y),(x,-y+k),(x,y-k),(x-k,y),(-x+k,y),(-x,y-k),(-x,-y+k))]
        k=min(bev,x*.45,y*.45,h*.45);v=ring(x,y,k,-h)+ring(x,y,k,h-k)+ring(x-k,y-k,k,h);s.add(m,v,[(r*8+j,r*8+(j+1)%8,r*8+8+(j+1)%8,r*8+8+j) for r in(0,1) for j in range(8)]+[tuple(range(16,24))])
    def beam(s,m,a,b,w):
        a,b=V(a),V(b);t=(b-a).normalized();u=t.cross(V((0,0,1)) if abs(t.z)<.9 else V((1,0,0))).normalized()*w/2;q=t.cross(u);s.add(m,[tuple(p+i*u+j*q) for p in(a,b) for i,j in((-1,-1),(1,-1),(1,1),(-1,1))],[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(3,2,1,0),(4,5,6,7)])
    def lathe(s,m,c,pr,n=20):
        s.add(m,[(c[0]+r*math.cos(j/n*math.tau),c[1]+r*math.sin(j/n*math.tau),c[2]+z) for r,z in pr for j in range(n)],[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(pr)-1) for j in range(n)])
    def cyl(s,m,c,r0,r1,h,n=12):s.lathe(m,c,[(0,-h/2),(r0,-h/2),(r1,h/2),(0,h/2)],n)
    def done(s,pre=''):
        for m,(v,f) in s.d.items():mesh(pre+m.name,v,f,m)
        s.d={}
class City:
    def __init__(s,N,TS=(600,255,0),river=(230,285,120),axis=lambda x:57-.115*x,seed=107):
        s.N=N;s.TS=V(TS);s.RIV=river;s.axis=axis;s.R=random.Random(seed);s.Q=Bld();s.fac=dict(v=[],f=[],u=[],w=[],lit=[],id=[],ww=[],wh=[])
        s.SNOW=s._snow();s.BRICK=brick('城砖_红',(.115,.045,.030),(.070,.028,.020));s.BRICK2=brick('城砖_黄',(.17,.125,.080),(.12,.085,.055));s.TAR=plain('城_焦油毡',(.022,.022,.025),.62,0.,.9,.03,.45);s.WOOD=s._wood();s.IRON=plain('城_旧铁',(.040,.038,.037),.6,.5,3.,.004);s.ZINC=plain('城_镀锌皮',(.27,.28,.30),.45,.8,1.4,.01);s.STONE=plain('城_石压顶',(.24,.215,.185),.8,0.,2.,.01);s.CLAY=plain('城_陶管',(.21,.085,.045),.8,0.,3.,.01)
        g=G('城_防风灯');e=g.new('Emission');e.inputs[0].default_value=(1,.50,.18,1);e.inputs[1].default_value=2.2;s.LAMP=g.haze(e.outputs[0],far=3000.);g=G('城_航空灯');e=g.new('Emission');e.inputs[0].default_value=(1,.03,.01,1);g.put(e.inputs[1],g.op('MULTIPLY_ADD',g.ramp(g.op('SINE',g.op('MULTIPLY',g.F,.105)),-.2,.8),3.2,.15));s.RED=g.haze(e.outputs[0],far=3000.)

    def _snow(s):
        g=G('城_屋顶积雪');p=g.pos();a=g.noise(p,1.3,7.,.62);f=g.noise(p,26.,5.,.7);b=g.bsdf(g.mix(g.ramp(a,.34,.32),(.40,.40,.42),(.66,.68,.72)),.66,0.,g.op('MULTIPLY_ADD',f,.25,a),.05,.7);return g.haze(b.outputs[0])
    def _wood(s):
        """render script"""
        g=G('城_雪松板');p=g.pos();x=g.new('SeparateXYZ');g.put(x.inputs[0],p);v=g.xyz(g.op('MULTIPLY',x.outputs[0],1.),g.op('MULTIPLY',x.outputs[1],1.),g.op('MULTIPLY',x.outputs[2],.08));q=g.noise(v,7.,8.,.7);d=g.noise(v,1.6,4.,.6)
        b=g.bsdf(g.mix(g.op('MULTIPLY',g.ramp(q,.30,.4),g.ramp(d,.25,.45)),(.018,.013,.010),(.125,.085,.056)),.82,0.,q,.012);return g.haze(b.outputs[0])

    def snowstrip(s,a,b,w,h,seed=0,cover=.85):
        """render script"""
        a,b=V(a),V(b);L=(b-a).length;t=(b-a)/L;n=V((-t.y,t.x,0));m=max(4,int(L/.16));v=[];f=[];x=np.arange(m+1)*L/m;q=fbm(x*.9+seed*7.3,x*0+seed,seed,4,.55);r=fbm(x*3.7+seed,x*0+3.,seed+5,3,.6)
        for i in range(m+1):
            k=max(0,min(1,(q[i]-(1-cover)*.62)/.16));H=h*k*(.55+.9*r[i]);p=a+t*x[i];o=(r[i]-.5)*w*.22
            for u,z in((-.56,-.02),(-.52,.45),(-.30,.92),(.02,1.),(.33,.80),(.53,.35),(.55,-.02)):v.append(tuple(p+n*(u*w*(.75+.25*k)+o)+V((0,0,z*H-.004))))
            if i:f+=[((i-1)*7+j,(i-1)*7+j+1,i*7+j+1,i*7+j) for j in range(6)]
        s.Q.add(s.SNOW,v,f)
    def tank(s,x,y,z,k=1.,det=True):
        """render script"""
        Q=s.Q;R=s.R;h=2.9*k;e=1.25*k;r=1.72*k;Hh=3.75*k;zb=z+h+.34
        for a in(-1,1):
            for b in(-1,1):Q.beam(s.IRON,(x+a*e*1.1,y+b*e*1.1,z-.2),(x+a*e,y+b*e,z+h),.15);Q.box(s.STONE,(x+a*e*1.1,y+b*e*1.1,z+.12),(.42,.42,.3))
            Q.box(s.IRON,(x+a*e,y,z+h),(.16,2*e+.7,.20));Q.box(s.IRON,(x,y+a*e,z+h*.45),(2*e,.08,.08));Q.box(s.IRON,(x+a*e,y,z+h*.45),(.08,2*e,.08))
            if det:
                for q in(-1,1):Q.beam(s.IRON,(x+a*e,y-q*e,z+.2),(x+a*e,y+q*e,z+h*.45),.035);Q.beam(s.IRON,(x-q*e,y+a*e,z+h*.45),(x+q*e,y+a*e,z+h),.035)
        for i in range(7):Q.box(s.WOOD,(x-1.5*k+i*.5*k,y,z+h+.19),(.13,3.5*k,.2))
        n=34 if det else 16;Q.box(s.WOOD,(x,y,zb+.03),(2*r*.9,2*r*.9,.06))
        for j in range(n):
            a=j/n*math.tau;w=math.tau*r/n*(.965+R.uniform(-.02,.01));rr=r+R.uniform(-.008,.008);t=.05;c,q=math.cos(a),math.sin(a);v=[]
            for zz,sc in((0,1.),(Hh+R.uniform(-.02,.02),.955)):
                for d,ww in((rr,-w/2),(rr,w/2),(rr-t,w/2),(rr-t,-w/2)):v.append((x+(d*c-ww*q)*sc,y+(d*q+ww*c)*sc,zb+zz))
            Q.add(s.WOOD,v,[(0,1,5,4),(1,2,6,5),(3,0,4,7),(4,5,6,7)])
        Q.lathe(s.TAR,(x,y,zb),[(r-.06,0),((r-.06)*.955,Hh)],20)
        for i in range(9):
            u=(i/8)**1.35;zz=zb+.16+u*(Hh-.35);rr=(r+.012)*(1-.045*(zz-zb)/Hh);Q.lathe(s.IRON,(x,y,zz),[(rr,-.028),(rr+.014,-.026),(rr+.014,.026),(rr,.028)],34);a=R.uniform(0,6.28)
            if det:Q.box(s.IRON,(x+math.cos(a)*(rr+.04),y+math.sin(a)*(rr+.04),zz),(.10,.07,.10),a)
        zt=zb+Hh;ro=r*1.10;Q.lathe(s.TAR,(x,y,zt),[(ro,-.10),(ro,0),(.10,1.12*k),(0,1.16*k)],16)
        m=26;v=[];f=[]
        for i,(u,th) in enumerate(((1.03,-.02),(1.02,.07),(.92,.11),(.62,.13),(.30,.12),(.04,.07))):
            for j in range(m):
                a=j/m*math.tau;w=.45+.55*math.cos(a-2.1);q=noise.noise(V((math.cos(a)*1.7+x,math.sin(a)*1.7+y,u*2)));g_=max(0,min(1,(w+q*.9+.18)*2.2));uu=u if i or g_>.2 else .9
                v.append((x+ro*uu*math.cos(a),y+ro*uu*math.sin(a),zt+1.12*k*(1-uu)*1.0+(th+.05*q)*g_-.01))
        for i in range(5):f+=[(i*m+j,i*m+(j+1)%m,(i+1)*m+(j+1)%m,(i+1)*m+j) for j in range(m)]
        f.append(tuple(range(5*m,6*m)));Q.add(s.SNOW,v,f)
        if det:
            for j in range(22):a=R.uniform(2.6,5.4);l=R.uniform(.08,.42);Q.lathe(s.ZINC,(x+ro*math.cos(a),y+ro*math.sin(a),zt-.10-l),[(0,0),(.012,l*.6),(.022,l)],5)
            for a in(-.2,.2):Q.beam(s.IRON,(x+a,y-r-.16,z+.1),(x+a,y-r-.10,zt+.1),.035)
            for i in range(int((h+Hh)/.3)):Q.beam(s.IRON,(x-.2,y-r-.15,z+.3+i*.3),(x+.2,y-r-.15,z+.3+i*.3),.022)
        Q.lathe(s.ZINC,(x+.3,y+.2,z),[(.13,0),(.13,h+.3)],10)
    def roof(s,x0,x1,y0,y1,z,seed,tanks=(),door=None,brick=None,c=.12,rich=1.):
        """render script"""
        Q=s.Q;R=random.Random(seed*31+7);BR=brick or (s.BRICK if seed%3 else s.BRICK2);w,d=x1-x0,y1-y0;PH=R.uniform(.75,1.1);T=.30;melt=[];solid=[]
        for i,(a,b,e) in enumerate((((x0,y0+T/2),(x1,y0+T/2),0),((x0,y1-T/2),(x1,y1-T/2),0),((x0+T/2,y0+T),(x0+T/2,y1-T),1),((x1-T/2,y0+T),(x1-T/2,y1-T),1))):
            cx,cy=(a[0]+b[0])/2,(a[1]+b[1])/2;L=math.dist(a,b);sz=(T,L) if e else (L,T);ph=PH+(.35 if i==2 else 0);Q.box(BR,(cx,cy,z+ph/2-.1),(*sz,ph+.2));Q.box(s.STONE,(cx,cy,z+ph+.04),(sz[0]+.10,sz[1]+(.10 if not e else 0),.09),0.,.015);s.snowstrip((*a,z+ph+.085),(*b,z+ph+.085),T+.08,R.uniform(.13,.21),seed*7+i)

        if w>6 and d>6:
            bx,by=door or (R.uniform(x0+3.2,x1-3.2),R.uniform(y0+2.6,y1-2.6));bw,bd,bh=2.5,2.9,2.55;Q.box(BR,(bx,by,z+bh/2),(bw,bd,bh));Q.box(s.STONE,(bx,by,z+bh+.05),(bw+.22,bd+.22,.12),0,.02)
            for sgn in(-1,0,1):s.snowstrip((bx+sgn*bw*.32,by-bd/2-.05,z+bh+.10),(bx+sgn*bw*.32,by+bd/2+.05,z+bh+.10),bw*.40,.17,seed*7+20+sgn,1.)
            Q.box(s.IRON,(bx-bw/2-.03,by+.3,z+1.08),(.05,.92,2.05),0,.01);Q.box(s.ZINC,(bx-bw/2-.06,by+.02,z+1.05),(.05,.05,.12));Q.box(s.STONE,(bx-bw/2-.05,by+.3,z+.05),(.3,1.1,.10));solid.append((bx,by,bw/2,bd/2))
            if R.random()<.45*rich:Q.lathe(s.IRON,(bx-bw/2-.12,by+.3,z+2.25),[(0,.13),(.10,.11),(.13,.0)],12);Q.lathe(s.LAMP,(bx-bw/2-.12,by+.3,z+2.16),[(0,0),(.05,.03),(.06,.09),(0,.1)],10)

            tx,ty=x0+.95,by+R.uniform(-1.5,1.5);trail=[]
            for back in(0,1):
                n=int(math.dist((bx-bw/2-.5,by+.3),(tx,ty))/.66)
                for i in range(n+1):u=i/max(1,n);u=1-u if back else u;px=bx-bw/2-.5+(tx-bx+bw/2+.5)*u;py=by+.3+(ty-by-.3)*u+.25*math.sin(u*3.1)+(.34 if back else 0);trail.append((px,py+(.1 if i%2 else -.1),0. if back else math.pi))
            trail+=[(tx+.02,ty+.12,3.0),(tx,ty-.14,3.3),(tx+.05,ty+.5,2.7)]
        else:trail=[]
        for t in tanks:s.tank(t[0],t[1],z,t[2] if len(t)>2 else 1.,True);solid+=[(t[0]+a*1.37,t[1]+b*1.37,.2,.2) for a in(-1,1) for b in(-1,1)]
        free=lambda x,y,r:all(abs(x-a)>p+r or abs(y-b)>q+r for a,b,p,q in solid) and all(math.hypot(x-t[0],y-t[1])>r+2. for t in tanks) and x0+T+r<x<x1-T-r and y0+T+r<y<y1-T-r
        def place(r,n=30):
            for _ in range(n):
                x,y=R.uniform(x0+.6,x1-.6),R.uniform(y0+.6,y1-.6)
                if free(x,y,r):solid.append((x,y,r,r));return x,y
        for _ in range(int(5*rich)+1):
            p=place(.35)
            if not p:continue
            x,y=p;h=R.uniform(.45,1.25);r=R.choice((.055,.075,.11));k=R.random();melt.append((x,y,r+R.uniform(.06,.30)))
            Q.lathe(s.IRON if k<.6 else s.ZINC,(x,y,z),[(r*2.2,0),(r*2.1,.04),(r,.10),(r,h),(r*1.18,h+.01),(r*1.18,h+.07),(r*.7,h+.07),(r*.7,h-.1)],14)
            if k>.6:Q.lathe(s.ZINC,(x,y,z+h),[(r*1.1,.06),(r*2.5,.10),(r*2.4,.16),(r*.9,.30),(0,.33)],16);Q.lathe(s.SNOW,(x,y,z+h),[(r*2.3,.165),(r*1.9,.27),(r*.8,.36),(0,.385)],14)
        for _ in range(R.choice((1,2,2,3)) if rich>.6 else 1):
            p=place(.85)
            if not p:continue
            x,y=p;a=R.uniform(-.06,.06)+R.choice((0,1.5708));h=R.uniform(.62,.95)
            for q in(-.3,.3):Q.box(s.WOOD,(x+q*math.cos(a),y+q*math.sin(a),z+.07),(.11,1.0,.14),a)
            Q.box(s.ZINC,(x,y,z+.16+h/2),(.92,.86,h),a,.03);Q.lathe(s.TAR,(x,y,z+.16+h),[(.36,.002),(.36,.03),(.33,.03),(.33,.004),(0,.004)],24)
            for q in(.08,.16,.24,.31):Q.lathe(s.IRON,(x,y,z+.16+h),[(q,.030),(q+.008,.036),(q+.016,.030)],24)
            for q in range(9):Q.box(s.TAR,(x-.47*math.cos(a),y-.47*math.sin(a),z+.26+q*h*.085),(.01,.70,.018),a)
            c_,s_=math.cos(a),math.sin(a);s.snowstrip((x+.38*s_+.30*c_,y-.38*c_+.30*s_,z+.16+h),(x-.38*s_+.30*c_,y+.38*c_+.30*s_,z+.16+h),.34,.11,seed+x,.8);melt.append((x,y,.72))
        for _ in range(R.choice((1,2))):
            p=place(.7)
            if not p:continue
            x,y=p;h=R.uniform(1.5,2.4);Q.box(BR,(x,y,z+h/2),(.62,1.15,h));Q.box(s.STONE,(x,y,z+h+.05),(.76,1.29,.11),0,.02);s.snowstrip((x,y-.62,z+h+.10),(x,y+.62,z+h+.10),.62,.10,seed+int(x*9),.55);melt.append((x,y,.75))
            for q in(-.3,.3):Q.lathe(s.CLAY,(x,y+q,z+h+.08),[(.15,0),(.13,.05),(.12,.42),(.15,.45),(.15,.52),(.10,.52),(.10,.1)],14)
        p=place(1.0)
        if p and rich>.6:
            x,y=p;Q.box(s.ZINC,(x,y,z+.17),(1.25,1.75,.34));g_=[(x-.6,y-.85,z+.34),(x+.6,y-.85,z+.34),(x+.6,y+.85,z+.34),(x-.6,y+.85,z+.34),(x,y-.5,z+.72),(x,y+.5,z+.72)];Q.add(s.TAR,g_,[(0,1,4),(1,2,5,4),(2,3,5),(3,0,4,5)])
            for a,b in((0,4),(1,4),(2,5),(3,5),(4,5)):Q.beam(s.ZINC,g_[a],g_[b],.05)
            s.snowstrip((x+.32,y-.7,z+.50),(x+.32,y+.7,z+.50),.5,.12,seed+3)
        p=place(.3)
        if p:
            x,y=p;t=V((x+R.uniform(-.25,.25),y+R.uniform(-.25,.25),z+3.1));Q.beam(s.IRON,(x,y,z),t,.035)
            for q in range(6):o=t+V((-.55+q*.22,0,0));Q.beam(s.IRON,o-V((0,.36-.03*q,0)),o+V((0,.36-.03*q,0)),.012)
            Q.beam(s.IRON,t-V((.6,0,0)),t+V((.6,0,0)),.02)

        ax,ay,bx_,by_=x0+T-.02,y0+T-.02,x1-T+.02,y1-T+.02;nx,ny=int((bx_-ax)/c)+1,int((by_-ay)/c)+1;Y,X=np.meshgrid(np.linspace(ay,by_,ny+1),np.linspace(ax,bx_,nx+1),indexing='ij')
        q=fbm(X*.42+seed*3.1,Y*.42,seed,5,.55);f3=fbm(X*3.1,Y*3.1,seed+9,4,.6);H=.05+.17*np.clip((q-.30)*2.2,0,1)+.035*(f3-.5);wv=np.sin((X*.8+Y*.35)*3.6+q*9)*.012;H=H+wv*np.clip(H*6,0,1)
        H+=.30*np.exp(-(X-ax)/.42)*(.4+q)+.24*np.exp(-(by_-Y)/.36)*(.3+q)+.10*np.exp(-(bx_-X)/.25)
        for a,b,p,r in solid:
            dd=np.maximum(np.abs(X-a)-p,np.abs(Y-b)-r)
            if p>.5:H+=.16*np.exp(-np.maximum(dd,0)/.35)*(X>a)
            H=np.where(dd<-.05,0,H)
        for a,b,r in melt:H*=ss(np.hypot(X-a,Y-b)+(f3-.5)*.35,r*.75,r+.42)
        for px,py,h in trail:
            C,S_=math.cos(h),math.sin(h);u=(X-px)*C+(Y-py)*S_;v_=-(X-px)*S_+(Y-py)*C;e=np.sqrt((u/.17)**2+(v_/.085)**2);H=np.where(e<1.9,H*np.where(e<1,.22,1)+.035*np.exp(-((e-1.35)/.3)**2),H)
        H=np.maximum(H,0);v=np.stack([X,Y,z+H+.004],-1).reshape(-1,3);o=mesh('城_近屋顶雪',v.tolist(),[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)],s._roofsnow(),True);attr(o,'h',H.ravel())
        Q.box(s.TAR,((x0+x1)/2,(y0+y1)/2,z-.05),(w-.1,d-.1,.1))
    def _roofsnow(s):
        if '城_屋顶雪面' in D.materials:return D.materials['城_屋顶雪面']
        g=G('城_屋顶雪面');p=g.pos();h=g.at('h');n1=g.noise(p,5.5,6.,.65);n2=g.noise(p,40.,4.,.7);k=g.ramp(g.op('MULTIPLY_ADD',n1,.05,h),.045,.022);a=g.noise(p,.7,6.,.6);sn=g.mix(g.ramp(a,.35,.3),(.42,.42,.43),(.68,.70,.74));tr=g.mix(g.ramp(n1,.4,.25),(.012,.012,.014),(.034,.034,.037))
        b=g.bsdf(g.mix(k,tr,sn),g.op('MULTIPLY_ADD',k,.40,.26),0.,g.op('MULTIPLY_ADD',n2,.3,n1),.03,.6);return g.haze(b.outputs[0])
    def near_roofs(s,only=None):
        """render script"""
        want={'楼_西_103':(1,[],None),'楼_西_104':(2,[(20.5,43.1,.92)],(16.5,43.)),'楼_西_105':(3,[],(18.5,52)),'楼_西_500':(4,[(22.2,66.4,1.)],(17.2,63.4)),'楼_西_501':(5,[(16.8,82.,1.05)],None),'楼_东_203':(6,[],None),'楼_东_204':(7,[(-20.,53.,1.)],None),'楼_东_600':(8,[],None),'楼_东_202':(9,[(-18.,27.,1.)],None),'楼_西_102':(10,[(18.5,29.,1.)],None),'楼_西_101':(11,[],None),'楼_东_201':(12,[],None)}
        for n,(sd,tk,dr) in want.items():
            o=D.objects.get(n)
            if not o:continue
            P=[o.matrix_world@V(q) for q in o.bound_box];a=[min(p[i] for p in P) for i in range(3)];b=[max(p[i] for p in P) for i in range(3)];w=n[2]=='西'
            s.roof(12.9 if w else -26.9,26.9 if w else -12.9,a[1]+.02,b[1]-.02,b[2]-.16,sd,tk,dr,None,.11 if sd in(2,3,4,5) else .16)

    def bldg(s,x0,x1,y0,y1,h,lit,z0=0.,fl=3.2,cw=2.55,ww=.42,wh=.55,side=None):
        """render script"""
        F=s.fac;i_=s.R.uniform(0,900)
        for q,(a,b) in enumerate((((x0,y1),(x0,y0)),((x0,y0),(x1,y0)),((x1,y0),(x1,y1)),((x1,y1),(x0,y1)))):
            n=max(1,round(math.dist(a,b)/cw));k=len(F['v']);F['v']+=[(*a,z0),(*b,z0),(*b,z0+h),(*a,z0+h)];F['f'].append((k,k+1,k+2,k+3));F['u']+=[0,n,n,0];r=max(1,round(h/fl));F['w']+=[0,0,r,r];w=ww if q or side is None else ww*side
            for m,x in(('lit',lit),('id',i_+q*13.7),('ww',w),('wh',wh)):F[m]+=[x]*4
    def simple_roof(s,x0,x1,y0,y1,h,tank):
        Q=s.Q;R=s.R;cx,cy=(x0+x1)/2,(y0+y1)/2;w,d=x1-x0,y1-y0;Q.box(s.SNOW,(cx,cy,h+.04),(w-.5,d-.5,.2))
        for a,b,p,q in((cx,y0+.14,w,.28),(cx,y1-.14,w,.28),(x0+.14,cy,.28,d-.5),(x1-.14,cy,.28,d-.5)):ph=R.uniform(.5,1.1);Q.box(s.BRICK,(a,b,h+ph/2),(p,q,ph));Q.box(s.SNOW,(a,b,h+ph+.05),(p*.99,q*1.15,R.uniform(.06,.14)),0,.04)
        if d>5:
            bx,by=R.uniform(x0+3,x1-3),R.uniform(y0+2,y1-2) if d>7 else cy;Q.box(s.BRICK2 if R.random()<.4 else s.BRICK,(bx,by,h+1.3),(2.5,2.7,2.6));Q.box(s.SNOW,(bx,by,h+2.7),(2.7,2.9,.16),0,.05)
            for _ in range(R.randint(2,5)):x,y=R.uniform(x0+.8,x1-.8),R.uniform(y0+.8,y1-.8);k=R.uniform(.6,1.7);Q.lathe(s.IRON,(x,y,h),[(.09,0),(.09,k),(.15,k),(.12,k+.12),(0,k+.16)],8)
            if R.random()<.5:x,y=R.uniform(x0+1.5,x1-1.5),R.uniform(y0+1.3,y1-1.3);Q.box(s.ZINC,(x,y,h+.6),(1.3,1.0,.9),0,.03);Q.box(s.SNOW,(x,y,h+1.09),(1.2,.9,.10),0,.04)
            if R.random()<.5:x,y=R.uniform(x0+1,x1-1),R.uniform(y0+1,y1-1);k=R.uniform(1.4,2.6);Q.box(s.BRICK,(x,y,h+k/2),(.6,1.0,k));Q.box(s.SNOW,(x,y,h+k+.05),(.66,1.05,.10),0,.03)
        if tank:s.tank(R.uniform(x0+3,x1-3),R.uniform(y0+2.2,y1-2.2) if d>5 else cy,h,R.uniform(.88,1.1),False)
    def on_axis(s,x,y,w=30):return 28<x<s.RIV[0]+2 and abs(y-s.axis(x))<w
    def blocks(s):
        """render script"""
        R=s.R;o=D.objects.get('远楼')
        if o:
            import bmesh;b=bmesh.new();b.from_mesh(o.data);bmesh.ops.delete(b,geom=[q for q in b.faces if (o.matrix_world@q.calc_center_median()).x>28 and -160<(o.matrix_world@q.calc_center_median()).y<240],context='FACES');b.to_mesh(o.data);b.free()
        r0,r1,ry=s.RIV;x=31.
        while x<1250:
            near=x<r0;bw=R.uniform(17,25) if near else R.uniform(24,44);y=-300. if near else -600.;top=520 if near else 860
            while y<top:
                d=R.choice((7.6,7.6,7.6,15.2,11.4)) if near else R.uniform(18,44);x1,y1=x+bw,y+d;cx,cy=(x+x1)/2,(y+y1)/2;r=math.hypot(cx-s.TS.x,cy-s.TS.y);a=s.on_axis(cx,cy)
                if not(abs(cy)<13 and near or (x1>r0-4 and x<r1+64 and y<ry+4) or r<150 or min((cy-60)%78,78-(cy-60)%78)<12.5):
                    if not near and cy<ry+30:h=R.uniform(14,22);lt=.0
                    elif near:h=R.choice((13.2,16.4,16.4,19.6,19.6,R.uniform(12,27)));lt=R.choice((.02,.05,.09,.14))
                    else:h=R.uniform(26,70);lt=R.uniform(.04,.15)
                    if a:h=min(h,20.4 if cx<125 else 16.)
                    h+=R.uniform(-.5,.5);s.bldg(x,x1,y,y1,h,lt,side=R.choice((0,0,0,.8,1.)),ww=R.uniform(.34,.48),wh=R.uniform(.48,.62),cw=R.uniform(2.2,2.9))
                    if near and a and cx<100:s.roof(x,x1,y,y1,h,int(cx*7+cy*3)%997+20,[(cx+2,cy,.95)] if d>8 and R.random()<.45 and not s.on_axis(cx,cy,11) else (),None,None,.2,.7)
                    elif near and abs(cy-60)<150 or not near and cx<430 and abs(cy-30)<110:s.simple_roof(x,x1,y,y1,h,R.random()<.30 and not s.on_axis(cx,cy,13+d/2))
                    else:s.Q.box(s.SNOW,(cx,cy,h+.1),(bw,d,.3))
                y=y1+(R.uniform(3,6) if R.random()<.10 else .02)
            x+=bw+(14 if R.random()<.45 else 2.)
        m=plain('城_街雪',(.15,.15,.16),.6,0.,.12,.05);r2=1400;mesh('城_街地',[(27,-r2,-.05),(r0,-r2,-.05),(r0,r2,-.05),(27,r2,-.05),(r1,-r2,.4),(2400,-r2,.4),(2400,r2,.4),(r1,r2,.4),(r0-3,ry,.38),(r1+3,ry,.38),(r1+3,r2,.38),(r0-3,r2,.38)],[(0,1,2,3),(4,5,6,7),(8,9,10,11)],m)
        g=G('城_哈莱姆河');q=g.noise(g.pos(),.5,5.,.6,g.op('MULTIPLY',g.F,.02));b=g.bsdf((.004,.005,.007),.09,0.,q,.25,.3);mesh('城_河',[(r0-3,-r2,-1),(r1+3,-r2,-1),(r1+3,ry,-1),(r0-3,ry,-1)],[(0,1,2,3)],g.haze(b.outputs[0]))

        gp=glow('城_街灯摊',(1,.42,.11),lambda g:g.op('MULTIPLY',g.at('k'),.040));gh=glow('城_街灯晕',(1,.46,.13),lambda g:g.op('MULTIPLY',g.at('k'),.16))
        for k in range(-3,7):
            yy=60+78*k
            for q in range(7):
                x=38+q*28+(k%2)*9;t=-1 if q%2 else 1;s.Q.beam(s.IRON,(x,yy+t*7,0),(x,yy+t*7,8.6),.14);s.Q.beam(s.IRON,(x,yy+t*7,8.6),(x,yy+t*5,8.75),.07);s.Q.box(s.LAMP,(x,yy+t*5,8.62),(.32,.6,.08));disc('城_灯晕',gh,(x,yy+t*5,8.5),1.5,1.5,FACE,4,12)
                if abs(yy-60)<90 and x<180:light('北路灯','POINT',(x,yy+t*5,8.3),520,(1,.43,.115),.15)
                else:disc('城_灯摊',gp,(x,yy+t*3,.5),9,9,(0,0,0),4,14)

    def tower(s,cx,cy,w,h,tiers=3,spire=0.,lit=.12):
        z=0.;R=s.R
        for i in range(tiers):f=1-.20*i-R.uniform(0,.06)*i;hh=h*((.52,.30,.18) if tiers==3 else (.7,.3) if tiers==2 else (1.,))[i];d=w*R.uniform(.85,1.25);s.bldg(cx-w*f/2,cx+w*f/2,cy-d*f/2,cy+d*f/2,hh,lit*(1 if i<2 else .5),z,fl=R.uniform(3.6,4.1),cw=R.uniform(1.6,3.),ww=R.uniform(.55,.9),wh=R.uniform(.4,.62));z+=hh;s.Q.box(s.SNOW,(cx,cy,z+.15),(w*f,d*f,.4))
        if spire:s.Q.box(s.IRON,(cx,cy,z+spire*.12),(w*.32,w*.32,spire*.24));s.Q.lathe(s.IRON,(cx,cy,z+spire*.24),[(w*.10,0),(w*.05,spire*.3),(.6,spire*.32),(.15,spire*.76)],10);s.Q.box(s.RED,(cx,cy,z+spire+.6),(1.4,1.4,1.4))
        elif R.random()<.5:s.Q.box(s.IRON,(cx+w*.1,cy,z+3),(w*.4,w*.4,6))
    def midtown(s):
        """render script"""
        R=s.R;T=s.TS
        for i in range(64):
            a=R.uniform(0,math.tau);r=22+135*math.sqrt(R.random());cx,cy=T.x+r*math.cos(a),T.y+r*math.sin(a)*1.45;w=R.uniform(18,36);h=R.uniform(60,135)+(R.random()<.3)*R.uniform(30,80)
            if cx<T.x-15 and abs(cy-T.y+4)<26:continue
            s.tower(cx,cy,w,h,R.choice((1,2,3,3)),R.choice((0,0,0,22)) if h>120 else 0.,R.uniform(.05,.22))
        s.tower(T.x-118,T.y+128,40,205,3,62,.16);s.tower(T.x+70,T.y-120,30,190,3,48,.12);s.tower(T.x-60,T.y-172,30,150,2,0,.10)
        FL=lambda k:lambda g:g.op('MULTIPLY',g.op('MULTIPLY',g.at('k'),k),g.op('ADD',1.,g.op('MULTIPLY',.07,g.op('ADD',g.op('SINE',g.op('MULTIPLY',g.F,.21)),g.op('SINE',g.op('MULTIPLY',g.F,.087))))))
        disc('城_广场光_后',glow('城_广场光后',(1,.90,.80),FL(.55)),(T.x+165,T.y,62),165,300,FACE);disc('城_广场光_中',glow('城_广场光中',(1,.94,.87),FL(.75)),(T.x-6,T.y-4,18),62,120,FACE);disc('城_广场光_前',glow('城_广场光前',(1,.84,.68),FL(.035)),(T.x-165,T.y,55),130,240,FACE)
        light('广场照城','POINT',(T.x-20,T.y-6,205),1.0e6,(1,.92,.82),35)

        px,py=T.x-88,T.y-6;PH=92.;s.bldg(px-7,px+7,py-8,py+8,PH,.10);s.Q.box(s.SNOW,(px,py,PH+.2),(13,15,.5));s.Q.box(s.IRON,(px,py,PH+2),(8,8,3.6))
        for k in range(4):a=k*1.5708+.785;s.Q.beam(s.ZINC,(px+.8*math.cos(a),py+.8*math.sin(a),PH+3),(px+.35*math.cos(a),py+.35*math.sin(a),PH+41),.16)
        for k in range(12):s.Q.beam(s.ZINC,(px-.6,py-.6*(-1)**k,PH+4+k*3),(px+.6,py+.6*(-1)**k,PH+7+k*3),.10)
        import bmesh;b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=3,radius=1.);v=[];f=[];p=[];BR=1.85
        for t in b.faces:
            ce=t.calc_center_median();q=R.random()*6.28;k=len(v);v+=[tuple((ce+(x.co-ce)*.88)*BR) for x in t.verts];p+=[q]*3;f.append((k,k+1,k+2))
        b.free();o=s.BALL=mesh('水晶球',v,f);attr(o,'ph',p);o.location=(px,py,PH+42)
        g=G('水晶');b=g.bsdf((.8,.86,.92),.06);tw=g.op('POWER',g.op('MULTIPLY_ADD',g.op('SINE',g.op('ADD',g.op('MULTIPLY',g.F,.19),g.at('ph'))),.5,.5),2.);b.inputs['Emission Color'].default_value=(.84,.92,1,1);g.put(b.inputs['Emission Strength'],g.op('MULTIPLY_ADD',tw,4.,1.4));o.data.materials.append(g.haze(b.outputs[0],far=6000.))
        for q in(1,s.N+2):o.rotation_euler=(0,0,q*.006);o.keyframe_insert('rotation_euler',frame=q)
        linear(o);disc('城_球晕',glow('城_球晕光',(.84,.92,1),FL(.22)),(px-4,py,PH+42),5.5,5.5,FACE)
    def clouds(s,z=265.):
        """render script"""
        T=s.TS;nx,ny=64,64;v=[];k=[]
        for j in range(ny+1):
            for i in range(nx+1):
                x,y=60+i*38,-1200+j*40;r=math.hypot((x-T.x)*.95,(y-T.y)*.72);q=noise.noise(V((x*.0055,y*.0055,0)));v.append((x,y,z+16*q));ed=min(1,min(i,nx-i,j,ny-j)/8);k.append((.95*math.exp(-(r/(120+34*q))**2)+.16*math.exp(-(r/300)**2)+.012*math.exp(-(r/900)**2)+.0012)*ed)
        def st(g):
            p=g.pos();a=g.noise(p,.0085,9.,.60,g.op('MULTIPLY',g.F,.0010));b=g.noise(p,.030,7.,.62,g.op('MULTIPLY',g.F,.0022));return g.op('MULTIPLY',g.at('k'),g.op('MULTIPLY_ADD',g.op('POWER',g.ramp(g.op('MULTIPLY_ADD',b,.35,g.op('MULTIPLY',a,.75)),.34,.40),1.5),1.25,.10))
        sheet('城_低云',v,[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)],k,glow('城_低云光',(1,.93,.86),st))
        bm=glow('城_光柱',(.86,.92,1),lambda g:g.op('MULTIPLY',g.at('k'),.055));sm=glow('城_云上光斑',(.90,.95,1),lambda g:g.op('MULTIPLY',g.at('k'),.42))
        for i,(yy,a0,am,w,ph) in enumerate([(-64,-13,13,.0100,.3),(-18,10,15,.0082,2.1),(44,15,14,.0091,4.4),(92,28,12,.0075,1.2)]):
            v=[];k=[];nz,na=14,10
            for q in range(nz+1):
                t=q/nz
                for j in range(na+1):u=j/na*2-1;v.append((0,u*(1.3+6.5*t),t));k.append(math.exp(-u*u*5)*(1-abs(u))**.5*(1.-.62*t)*min(1,q/1.5))
            o=sheet('城_探照灯',v,[(q*(na+1)+j,q*(na+1)+j+1,(q+1)*(na+1)+j+1,(q+1)*(na+1)+j) for q in range(nz) for j in range(na)],k,bm);z0=24;o.location=(T.x+70+i*9,T.y+yy,z0);d=disc('城_光斑',sm,(0,0,0),24,19,(0,0,0),7,24)
            for f in range(200,s.N+4,5):
                th=rad(a0+am*math.sin(w*f+ph));tx=rad(6*math.sin(w*.7*f+ph*2));H=z-z0;o.rotation_euler=(-th,tx,0);o.scale=(1,1,H/(math.cos(th)*math.cos(tx)));q=Euler((-th,tx,0)).to_matrix()@V((0,0,1));q=q/q.z*H;d.location=(o.location.x+q.x,o.location.y+q.y,z-6-i)
                for a,p in((o,'rotation_euler'),(o,'scale'),(d,'location')):a.keyframe_insert(p,frame=f)
        light('云底天光','SUN',(0,0,400),.0045,(.86,.90,1.),rad(150))
    def facade(s):
        g=G('城_楼面');u,w=g.at('u'),g.at('w');fu,fw=g.op('FRACT',u),g.op('FRACT',w);iu,iw=g.op('ADD',g.op('FLOOR',u),.5),g.op('ADD',g.op('FLOOR',w),.5);i_=g.at('id')
        c=g.new('SeparateColor');wn=g.white(iu,iw,i_);g.t.links.new(wn.outputs['Color'],c.inputs[0]);r1,r2,r3=c.outputs[0],c.outputs[1],c.outputs[2]
        jx=g.op('MULTIPLY',g.op('SUBTRACT',r3,.5),.05);win=g.op('MULTIPLY',g.op('LESS_THAN',g.op('ABSOLUTE',g.op('SUBTRACT',g.op('ADD',fu,jx),.5)),g.op('MULTIPLY',g.at('ww'),.5)),g.op('LESS_THAN',g.op('ABSOLUTE',g.op('SUBTRACT',fw,.52)),g.op('MULTIPLY',g.at('wh'),.5)))
        bar=g.op('GREATER_THAN',g.op('ABSOLUTE',g.op('SUBTRACT',fw,.52)),.022);wf=g.white(g.op('FLOOR',g.op('DIVIDE',u,4.)),iw,g.op('ADD',i_,3.7)).outputs['Value'];prob=g.op('MULTIPLY',g.at('lit'),g.op('MULTIPLY_ADD',g.op('GREATER_THAN',wf,.78),3.,.35))
        on=g.op('MULTIPLY',g.op('MULTIPLY',win,bar),g.op('LESS_THAN',wn.outputs['Value'],prob));shade=g.op('MULTIPLY_ADD',g.op('LESS_THAN',fw,g.op('MULTIPLY_ADD',r1,.55,.35)),.72,.28)
        cl=g.mix(g.op('GREATER_THAN',r1,.80),g.mix(r3,(1,.40,.11),(1,.66,.34)),(.62,.80,1))
        q=g.noise(g.pos(),.16,7.,.65);br=g.mix(g.op('FRACT',g.op('MULTIPLY',i_,7.31)),(.085,.036,.026),(.125,.10,.078));br=g.mix(g.ramp(q,.30,.4),(.020,.016,.014),br);b=g.bsdf(g.mix(win,br,(.008,.009,.012)),g.op('MULTIPLY_ADD',win,-.65,.86))
        g.put(b.inputs['Emission Color'],cl);g.put(b.inputs['Emission Strength'],g.op('MULTIPLY',g.op('MULTIPLY',on,shade),g.op('MULTIPLY_ADD',g.op('POWER',r2,3.),.85,.06)));return g.haze(b.outputs[0])
    def done(s):
        F=s.fac;o=mesh('城_楼',F['v'],F['f'],s.facade())
        for n in('u','w','lit','id','ww','wh'):attr(o,n,F[n])
        s.Q.done()
