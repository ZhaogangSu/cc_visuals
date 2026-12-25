"""render script"""
from kit21 import *
import dress_church21 as DC, props21 as P
def _mesh(name,V,F,m):
    me=D.meshes.new(name);me.from_pydata(V,[],F);me.materials.append(m);me.shade_smooth();return me
def _lathe(name,prof,m,seg=40,wob=None):
    V=[]
    for r,z in prof:
        for k in range(seg):a=2*math.pi*k/seg;q=r+(wob(a,z) if wob else 0);V.append((q*math.cos(a),q*math.sin(a),z))
    return _mesh(name,V,[(j*seg+i,j*seg+(i+1)%seg,(j+1)*seg+(i+1)%seg,(j+1)*seg+i) for j in range(len(prof)-1) for i in range(seg)],m)
def build(rows=range(3,24,2),beats=(),wind=None,gasp=None,energy=5.5,out=False,frames=None,seed=4):
    N=frames or S.frame_end;r=random.Random(seed);brass=P._mat('旧黄铜',(.46,.29,.10),.30,1,bump=.12,scale=70,rvar=.14)
    wax=D.materials.new('蜂蜡');wax.use_nodes=True;I=next(x for x in wax.node_tree.nodes if x.type=='BSDF_PRINCIPLED').inputs;I['Base Color'].default_value=(.78,.55,.28,1);I['Roughness'].default_value=.42;I['Subsurface Weight'].default_value=.6;I['Subsurface Radius'].default_value=(.02,.008,.003);I['Subsurface Scale'].default_value=1.
    wick=P._mat('烛芯',(.01,.008,.006),.9)
    pole=_lathe('烛杆',[(.0001,.62),(.010,.622),(.014,.632),(.009,.645),(.0065,.66),(.0065,.90),(.012,.912),(.013,.920),(.008,.93),(.0065,.94),(.0065,1.06),(.011,1.075),(.016,1.085),(.034,1.100),(.047,1.108),(.0485,1.112),(.046,1.114),(.030,1.108),(.016,1.106),(.0155,1.135),(.017,1.138),(.0168,1.141),(.0140,1.141),(.0135,1.115)],brass)
    clamp=[_lathe('烛箍',[(.0065,z-.012),(.013,z-.012),(.0145,z-.008),(.0145,z+.008),(.013,z+.012),(.0065,z+.012)],brass,28) for z in(.72,.93)]
    arm=[]
    for z in(.72,.93):
        V=[(x,y,z+q) for x in(0,.050) for y in(-.008,.008) for q in(-.008,.008)];arm.append(_mesh('烛臂',V,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],brass))
    fl=DC._flame_mesh();res=[]
    for n in rows:
        for sd,sg in(('左',-1),('右',1)):
            y,x0,x1=DC.pew(sd,n);xe=x1 if sd=='左' else x0;x=xe-sg*.047;y=y+.03+r.uniform(-.03,.03);h=r.uniform(.175,.225);z1=1.118+h;sdk=r.random()*50
            root=D.objects.new('过道烛',None);S.collection.objects.link(root);root.location=(x,y,0);root.rotation_euler=(r.uniform(-.012,.012),r.uniform(-.012,.012),0)
            def put(name,me):o=D.objects.new(name,me);S.collection.objects.link(o);o.parent=root;return o
            for me in(pole,*clamp):put('铜件',me)
            for me in arm:o=put('铜件',me);o.scale.x=sg
            def drip(a,z,q=sdk):t=(z1-z)/h;return .0016*noise.noise((math.cos(a)*2.2,math.sin(a)*2.2,z*9+q))+.0030*max(0,noise.noise((math.cos(a)*3.1+q,math.sin(a)*3.1,z*2.2)))*(1-.4*t)
            pr=[(.0128,1.112)]+[(.0128-.0008*k/14,1.112+(h-.004)*k/14) for k in range(1,15)]+[(.0120,z1+.004),(.0105,z1+.0055),(.0075,z1+.001),(.003,z1-.001),(.0001,z1-.001)]
            put('蜡',_lathe('蜡',pr,wax,36,drip));o=put('芯',_lathe('芯',[(.0008,z1-.002),(.0007,z1+.008),(.0001,z1+.009)],wick,8))
            if out:continue
            q=put('火焰',fl);q.location=(0,0,z1+.005);q.visible_shadow=False;q.rotation_mode='QUATERNION'
            l=D.lights.new('过道烛光','POINT');l.color=(1,.47,.17);l.shadow_soft_size=.018;p=put('过道烛光',l);p.visible_camera=False;p.location=(0,0,z1+.035)
            w0=wind(y)+r.uniform(-1,1) if wind else 1e9;dl=r.uniform(0,2)
            for f in range(1,N+1):
                t=f/30;a,b=noise.noise((t*1.9,sdk,0)),noise.noise((t*1.7,sdk,9));c=noise.noise((t*4.2,sdk,20))+.4*noise.noise((t*9,sdk,31));e=DC.beat_env(f,beats,dl)
                k=f-w0;g=0
                if k>0:u=min(1,k/4.);g=u*u*(3-2*u)*lerp([(0,1.),(26,.95),(60,.62),(110,.45),(400,.35)],k)
                fl_=g*(noise.noise((t*9,sdk,44))*.5+noise.noise((t*17,sdk,47))*.25);j=.22*math.exp(-(f-gasp)/4.) if gasp and f>=gasp else 0
                ln=.24*b+1.22*g+fl_-j*1.2;lx=.24*a+fl_*.4
                from mathutils import Quaternion as Qn
                v=Vector((-ln,lx,0));an=min(1.42,v.length);q.rotation_quaternion=Qn(v if an>1e-6 else (1,0,0),an)
                hh=max(.3,(1+.30*c+.55*e)*(1-.22*g+.5*fl_));ww=max(.5,(1-.12*c-.2*e)*(1-.15*g));q.scale=(1.25*ww,1.25*ww,1.35*hh);al=max(.15,(1+.35*c+.7*e)*(1-.45*g+.4*fl_));q.color=(1,1,1,al)
                l.energy=energy*al;l.keyframe_insert('energy',frame=f)
                q.keyframe_insert('rotation_quaternion',frame=f);q.keyframe_insert('scale',frame=f);q.keyframe_insert('color',frame=f)
            res.append(q)
    return res
