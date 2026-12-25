"""render script"""
import bpy,sys,os,math,random
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
from nodekit import T,image,obj
bpy.ops.wm.read_factory_settings(use_empty=True)
OR=np.array([.7,1.14,.83]);R=random.Random(1404);TX=HERE+'/door_inner_tex/'
C=bpy.data.collections.new('door_outer');bpy.context.scene.collection.children.link(C);root=bpy.data.objects.new('door_outer',None);root.empty_display_size=.03;C.objects.link(root)
IM={n:image(TX+n+'.jpg',n) for n in('dust014_a','scratch003_a','finger009_a')}
def O_(name,V,F,m,loc=None,par=None,**k):
    V=np.asarray(V,float);L=OR if loc is None else np.asarray(loc,float);o=obj(name,V-L,F,m,root,C,loc=tuple(L-OR),**k)
    if par:o.parent=par;o.location=(0,0,0)
    return o
def grid(n,m,wrap=False,flip=False):
    F=[]
    for i in range(n-1):
        for j in range(m if wrap else m-1):q=(i*m+j,i*m+(j+1)%m,(i+1)*m+(j+1)%m,(i+1)*m+j);F.append(q[::-1] if flip else q)
    return F
sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
def chrome():
    t=T('外镀铬');p=t.obj();s=t.tex(IM['scratch003_a'],p,5.);f=t.tex(IM['finger009_a'],p,7.);d=t.tex(IM['dust014_a'],p,4.);n=t.noise(p,34.,5.,.62);n2=t.noise(p,130.,4.,.6);gm=t.t.nodes.new('ShaderNodeNewGeometry');z=t.sep(gm.outputs['Normal'])[2]
    salt=t.mul(t.r(n,.44,.64),t.r(n2,.36,.62));salt=t.mul(salt,t.add(.35,t.mul(t.r(z,.3,-.6),.65)));pit=t.t.nodes.new('ShaderNodeTexVoronoi');pit.inputs['Scale'].default_value=600.;t.set(pit.inputs['Vector'],p);pt=t.mul(t.r(pit.outputs[0],.16,.07),t.r(t.noise(p,52.,3.),.55,.67))
    dr=t.t.nodes.new('ShaderNodeTexVoronoi');dr.inputs['Scale'].default_value=420.;t.set(dr.inputs['Vector'],p);drop=t.mul(t.r(dr.outputs[0],.30,.05),t.r(t.noise(p,28.,3.),.47,.60))
    col=t.mix(t.mul(salt,.55),(.60,.605,.61),(.42,.41,.39));col=t.mix(t.mul(pt,.8),col,(.08,.055,.035));ro=t.add(.065,t.add(t.mul(salt,.42),t.add(t.mul(f,.10),t.mul(s,.22))))
    return t.out(t.bsdf(Base_Color=col,Metallic=t.sub(1.,t.add(t.mul(salt,.45),t.mul(pt,.5)),cl=True),Roughness=ro,Normal=t.bump(t.add(t.sub(t.mul(t.noise(p,24.,2.),.7),t.add(t.mul(s,.3),pt)),t.mul(drop,1.5)),.28,.0007),Coat_Weight=t.mul(drop,.6),Coat_Roughness=.02))
def snow():
    t=T('把手上的雪');p=t.obj();n=t.noise(p,900.,3.,.7);return t.out(t.bsdf(Base_Color=(.86,.885,.92),Roughness=.55,Subsurface_Weight=.7,Subsurface_Radius=(.004,.005,.006),Subsurface_Scale=1.,Normal=t.bump(t.add(n,t.mul(t.noise(p,320.,4.),1.5)),.8,.0008)))
def ice():t=T('冰珠');p=t.obj();return t.out(t.bsdf(Base_Color=(.93,.96,1.),Roughness=t.r(t.noise(p,220.,3.),.4,.7,.03,.22),Transmission_Weight=.92,IOR=1.31,Normal=t.bump(t.noise(p,260.,3.),.3,.0005)))
def blk(n,b,ro):t=T(n);p=t.obj();return t.out(t.bsdf(Base_Color=t.mix(t.r(t.noise(p,60.,5.),.45,.65),b,(.10,.095,.088)),Roughness=ro,Normal=t.bump(t.noise(p,900.,2.),.3,.0003)))
CHR,SNOW,ICE,RUB,DK=chrome(),snow(),ice(),blk('胶垫',(.012,.012,.012),.65),blk('锁孔黑',(.004,.004,.004),.5)
zc=lambda y:1.0990+(y-1.985)*.079
def body(y):return float(np.interp(y,[1.97,1.99,2.03,2.15,2.17,2.20],[.7185,.7180,.7185,.7255,.7235,.7215]))
Ya,Yb,Yc,Yd=1.9835,2.1572,2.1586,2.1960
def cx(y):t=(y-Ya)/(Yd-Ya);return body(y)*.0+.7345+.0125*math.sin(math.pi*min(1,max(0,t*.96+.02)))**.8+.0015*t
def section(y,na,e):
    """render script"""
    V=[];w=.0126*(.42+.58*e);tk=.0066*(.50+.50*e)
    for j in range(na):
        a=6.2832*j/na;c,s=math.cos(a),math.sin(a);px=math.copysign(abs(c)**(.85 if c>0 else .55),c)*tk*(1. if c>0 else .72);pz=math.copysign(abs(s)**.74,s)*w
        if c>0:px+=.0005*math.cos(pz/w*math.pi*1.)*e
        V.append((px,pz))
    return V
def bar(y0,y1,ny,na,r0,r1):
    V=[];
    for i in range(ny):
        u=i/(ny-1);y=y0+(y1-y0)*(.5-.5*math.cos(math.pi*u)*(1) if (r0 and r1) else (1-math.cos(math.pi/2*u) if r0 else math.sin(math.pi/2*u)))
        e=1.
        if r0:e=min(e,math.sqrt(max(0,1-(1-min(1,(y-y0)/r0))**2)))
        if r1:e=min(e,math.sqrt(max(0,1-(1-min(1,(y1-y)/r1))**2)))
        flat=1.
        if not r0:flat=min(flat,.955+.045*sm((y-y0)/.0009))
        if not r1:flat=min(flat,.955+.045*sm((y1-y)/.0009))
        for px,pz in section(y,na,e):V.append((cx(y)-(1-e)*.0085+px*flat*max(.05,e**.4),y,zc(y)+pz*flat*(e**.25 if e>0 else 0)))
    return V,grid(ny,na,True)+[tuple(range(na))[::-1],tuple(range((ny-1)*na,ny*na))]
HG=np.array([.7275,1.9925,zc(1.9925)]);V,F=bar(Ya,Yb,110,56,.030,0);h=O_('handle_out',V,F,CHR,loc=HG)
for k,x in dict(axis='Z',axis_index=2,travel_deg=-13.,latch_release_deg=-8.,spring_hz=10.,spring_damping=.34,return_frames_30fps=4).items():h[k]=x
h['how']='rotation_euler.z：0 收着，radians(-13) 往外拉到底，约 -8 度锁舌脱开；松手 4 帧弹回'
V,F=bar(Yc,Yd,46,56,0,.026);O_('cap_rear',V,F,CHR)

yk=2.1735;xk=cx(yk)+.0068;V=[];L=[(.0062,-.0008),(.0062,.0003),(.0058,.0007),(.0050,.0006),(.0047,.0001),(.0046,-.0002),(.0045,.0002),(.0040,.0004),(.0001,.0004)]
for r,dx in L:
    for j in range(40):a=6.2832*j/40;V.append((xk+dx,yk+r*math.cos(a),zc(yk)+r*math.sin(a)))
O_('key_cylinder',V,grid(len(L),40,True),CHR);V=[]
for a,b in((-.00055,-.0029),(.00055,-.0029),(.00055,-.0004),(.00110,.0002),(.00110,.0016),(.00045,.0029),(-.00045,.0029),(-.0011,.0016),(-.0011,.0002),(-.00055,-.0004)):V.append((xk+.00046,yk+a,zc(yk)+b))
O_('key_slot',V,[tuple(range(10))],DK,smooth=False)

for nm,y0,rl in(('gasket_front',1.9965,.0150),('gasket_rear',2.1765,.0205)):
    V=[]
    for r,dx in((1.10,-.004),(1.10,.0012),(1.04,.0021),(.90,.0022),(.80,.0060)):
        for j in range(48):a=6.2832*j/48;yy=y0+rl*r*math.copysign(abs(math.cos(a))**.8,math.cos(a));V.append((body(yy)+dx,yy,zc(yy)+.0122*r*math.copysign(abs(math.sin(a))**.8,math.sin(a))))
    O_(nm,V,grid(5,48,True),RUB)
for nm,y0,w,x1 in(('leg_front',1.9965,.0095,.734),('leg_rear',2.1765,.0135,.738)):
    V=[]
    for k,s in((0,1.05),(.5,.96),(1,1.)):
        for j in range(32):a=6.2832*j/32;yy=y0+w*s*math.copysign(abs(math.cos(a))**.7,math.cos(a));V.append((body(yy)-.003+(x1-body(yy)+.003)*k,yy,zc(yy)+.0088*s*math.copysign(abs(math.sin(a))**.7,math.sin(a))))
    O_(nm,V,grid(3,32,True),CHR)

ns=np.random.default_rng(7);phi=ns.random((6,3))*6.28
def nz(a,b,s):return sum(math.sin(s*(1+.63*k)*(a*math.cos(phi[k,0])+b*math.sin(phi[k,0]))+phi[k,1])*.72**k for k in range(6))/2.6
def snowcap(name,y0,y1,par,gap):
    ny=int((y1-y0)/.0008);nx=17;V=[];F=[]
    for i in range(ny):
        y=y0+(y1-y0)*i/(ny-1);en=min(1,(y-y0)/.006,(y1-y)/.004);wp=1.
        if gap:wp=1-sm((.021-abs(y-gap)+.004*nz(y,0,700))/.007)
        hh=max(0.,(.0032+.0021*nz(y,.0,95)))*max(0,en)**.5*wp
        for j in range(nx):
            u=j/(nx-1)*2-1;x=u*.0066;und=math.sqrt(max(0,1-(abs(u)*.93)**2));zt=zc(y)+.0126*(max(0,1-abs(x/.0068)**2.6))**.40-.0012
            V.append((cx(y)-.0004+x*(1+.12*hh/.004),y+.0003*nz(y,x*3,1900),zt+(hh*und**.8*(1+.28*nz(y,x*2,620)+.12*nz(y,x*2,1900)) if hh>.0002 else -.0012)))
    return O_(name,V,grid(ny,nx),SNOW,loc=(HG if par else None),par=par)
sc=snowcap('snow_on_handle',1.9990,2.1560,h,2.085);snowcap('snow_on_cap',2.1600,2.1900,None,None)
V=[];F=[]
for i in range(46):
    y=R.uniform(2.004,2.153);r=R.uniform(.0006,.0017);ln=r*(R.uniform(.9,1.7) if R.random()<.75 else R.uniform(3.,6.));k0=len(V);n=14;x=cx(y)+R.uniform(-.003,.0035);zb=zc(y)-.0122
    for q in range(9):
        t=q/8;rad=r*(math.cos(t*math.pi/2)**.55 if ln<r*2 else (1-t)**.62*(1+.12*math.sin(t*16)));z=zb+.0008-ln*t
        for j in range(n):a=6.2832*j/n;V.append((x+rad*math.cos(a),y+rad*math.sin(a),z))
    F+=[tuple(a+k0 for a in f) for f in grid(9,n,True,True)]
O_('ice_beads',V,F,ICE,loc=HG,par=h)
root['strip']='DOOR_FL.001 网格里 世界盒 x .70-.76, y 1.975-2.202, z 1.078-1.131 的两块独立小件';root['hide']=[];root['how']="DA.strip_outer(O['DOOR_FL.001']); do=Z.prop('door_outer',parent=O['左门_内饰']); DA.outer(do,[(300,0),(306,.35),(334,0)])"
bpy.context.view_layer.update()
for o in root.children_recursive:
    if o.type=='MESH':print('  ',o.name,len(o.data.polygons),[round(x,4) for x in o.dimensions])
fp=os.path.join(HERE,'..','door_outer.blend');bpy.ops.wm.save_as_mainfile(filepath=fp,compress=True);print('PROP MB',os.path.getsize(fp)/1e6)
