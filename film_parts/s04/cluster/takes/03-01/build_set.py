"""render script"""
import bpy,sys,os,math,random
from mathutils import Vector,Matrix,Euler,noise
GEN,DL,OUT=sys.argv[sys.argv.index('--')+1:][:3];R=random.Random(301);pi=math.pi;D=bpy.data
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene;COL=S.collection
FL=-.76

def img(p,nc=False):
    i=D.images.load(p,check_existing=True)
    if nc:i.colorspace_settings.name='Non-Color'
    return i
class M:
    def __init__(s,n,col=(.5,.5,.5),rough=.5,metal=0,**k):
        m=s.m=D.materials.new(n);m.use_nodes=True;s.nt=m.node_tree;s.N=s.nt.nodes;s.b=s.N['Principled BSDF'];s.out=s.N['Material Output'];s.P=s.b.inputs
        s.P['Base Color'].default_value=(*col,1);s.P['Roughness'].default_value=rough;s.P['Metallic'].default_value=metal
        for a,v in k.items():s.P[a.replace('_',' ')].default_value=v
    def n(s,t,**k):
        x=s.N.new('ShaderNode'+t)
        for a,v in k.items():
            if a in x.inputs:x.inputs[a].default_value=v
            else:setattr(x,a,v)
        return x
    def l(s,a,b):s.nt.links.new(a,b)
    def tex(s,p,nc=False,scale=None,co='UV',rot=0,ext='REPEAT'):
        t=s.n('TexImage');t.image=img(p,nc);t.extension=ext;c=s.n('TexCoord');mp=s.n('Mapping');s.l(c.outputs[co],mp.inputs[0]);s.l(mp.outputs[0],t.inputs[0])
        if scale:mp.inputs['Scale'].default_value=(scale,)*3 if not hasattr(scale,'__len__') else scale
        mp.inputs['Rotation'].default_value[2]=rot;return t
    def ns(s,scale,detail=5,co='Object',lo=.4,hi=.6,a=0.,b=1.,rough=.55):
        c=s.n('TexCoord');n=s.n('TexNoise',Scale=scale,Detail=detail,Roughness=rough);s.l(c.outputs[co],n.inputs['Vector']);r=s.n('MapRange');s.l(n.outputs[0],r.inputs[0])
        for i,v in enumerate((lo,hi,a,b)):r.inputs[i+1].default_value=v
        return r.outputs[0]
    def bump(s,h,st=.3,d=.001):
        b=s.n('Bump');b.inputs['Strength'].default_value=st;b.inputs['Distance'].default_value=d;s.l(h,b.inputs['Height'])
        if s.P['Normal'].links:s.l(s.P['Normal'].links[0].from_socket,b.inputs['Normal'])
        s.l(b.outputs[0],s.P['Normal']);return s
    def mix(s,f,a,b,mode='MIX'):
        x=s.n('Mix');x.data_type='RGBA';x.blend_type=mode;I=x.inputs
        for so,v in((I[0],f),(I[6],a),(I[7],b)):
            if hasattr(v,'links') or hasattr(v,'is_output'):s.l(v,so)
            elif hasattr(v,'__len__'):so.default_value=(*v[:3],1)
            else:so.default_value=v
        return x.outputs[2]
    def grime(s,scale=30,lo=.25,hi=.6):
        s.l(s.ns(scale,6,lo=.35,hi=.68,a=lo,b=hi),s.P['Roughness']);return s

def ob(n,v,f,m,uv=None,smooth=True,loc=(0,0,0),rot=(0,0,0),parent=None):
    me=D.meshes.new(n);me.from_pydata(v,[],f);me.update()
    if uv:
        u=me.uv_layers.new(name='UVMap')
        for p in me.polygons:
            for li in p.loop_indices:u.data[li].uv=uv[me.loops[li].vertex_index]
    for p in me.polygons:p.use_smooth=smooth
    for x in(m if isinstance(m,(list,tuple)) else [m]):me.materials.append(x.m if isinstance(x,M) else x)
    o=D.objects.new(n,me);COL.objects.link(o);o.location=loc;o.rotation_euler=rot;o.parent=parent;return o
def mod(o,t,**k):
    x=o.modifiers.new(t,t)
    for a,v in k.items():setattr(x,a,v)
    return o
def lathe(n,pr,m,seg=48,shape=None,**k):
    """render script"""
    v=[];f=[];uv=[];L=len(pr);cum=[0]
    for a,b in zip(pr,pr[1:]):cum.append(cum[-1]+math.hypot(a[0]-b[0],a[1]-b[1]))
    for i in range(seg+1):
        a=2*pi*i/seg-pi/2-pi;s=shape(a) if shape else 1
        for j,(r,z) in enumerate(pr):v.append((r*s*math.cos(a),r*s*math.sin(a),z));uv.append((i/seg,cum[j]/cum[-1]))
    for i in range(seg):
        for j in range(L-1):f.append((i*L+j,(i+1)*L+j,(i+1)*L+j+1,i*L+j+1))
    return ob(n,v,f,m,uv,**k)
def box(n,sx,sy,sz,m,b=.002,loc=(0,0,0),rot=(0,0,0),parent=None,uv=None,seg=3):
    x,y=sx/2,sy/2;v=[(-x,-y,0),(x,-y,0),(x,y,0),(-x,y,0),(-x,-y,sz),(x,-y,sz),(x,y,sz),(-x,y,sz)]
    o=ob(n,v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m,[((a+x)/sx,(b_+y)/sy) for a,b_,c in v],False,loc,rot,parent)
    if b:
        mod(o,'BEVEL',width=b,segments=seg,limit_method='ANGLE');mod(o,'WEIGHTED_NORMAL')
        for p in o.data.polygons:p.use_smooth=True
    return o
def cr(P,n):
    """render script"""
    P=[Vector(p) for p in P];o=[]
    for i in range(len(P)-1):
        a,b,c,d=P[max(i-1,0)],P[i],P[i+1],P[min(i+2,len(P)-1)]
        for k in range(n):
            t=k/n;o.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return o+[P[-1]]
def tube(n,P,r,m,seg=10,flat=1,up=Vector((0,0,1)),**k):
    """render script"""
    P=[Vector(p) for p in P];v=[];f=[];uv=[];L=len(P)
    for i,p in enumerate(P):
        t=(P[min(i+1,L-1)]-P[max(i-1,0)]).normalized();s=t.cross(up);s=s.normalized() if s.length>1e-4 else Vector((1,0,0));q=s.cross(t)
        for j in range(seg):
            a=2*pi*j/seg;rr=r(i/(L-1),a) if callable(r) else r;v.append(p+s*math.cos(a)*rr+q*math.sin(a)*rr*flat);uv.append((j/seg,i/(L-1)))
    for i in range(L-1):
        for j in range(seg):f.append((i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j))
    f+= [tuple(range(seg))[::-1],tuple((L-1)*seg+j for j in range(seg))];return ob(n,v,f,m,uv,**k)
def sheet(n,w,h,nx,ny,fn,m,**k):
    """render script"""
    v=[];uv=[];f=[]
    for j in range(ny+1):
        for i in range(nx+1):
            a,b=i/nx,j/ny;d=fn(a,b);v.append(((a-.5)*w+d[0],(b-.5)*h+d[1],d[2]));uv.append((a,b))
    for j in range(ny):
        for i in range(nx):q=j*(nx+1)+i;f.append((q,q+1,q+nx+2,q+nx+1))
    return ob(n,v,f,m,uv,**k)
def flutter(o,fn):
    """render script"""
    o.shape_key_add(name='Basis');k=o.shape_key_add(name='风')
    for i,v in enumerate(o.data.vertices):k.data[i].co=v.co+Vector(fn(v.co))
    return o
def empty(n,loc=(0,0,0),rot=(0,0,0),parent=None):
    o=D.objects.new(n,None);o.empty_display_size=.03;COL.objects.link(o);o.location=loc;o.rotation_euler=rot;o.parent=parent;return o
def bring(a,names=None,world=False):
    p=f'{DL}/{a}/{a}.blend'
    with D.libraries.load(p) as(f,t):t.objects=[o for o in f.objects if names is None or any(o.startswith(x) for x in names)]
    r=[o for o in t.objects if o and o.type=='MESH' and not o.name.startswith('wdg') and 'LOD1' not in o.name and 'LOD2' not in o.name]
    for o in t.objects:
        if o:COL.objects.link(o)
    bpy.context.view_layer.update();W={o:o.matrix_world.copy() for o in r}
    for o in r:
        o.parent=None;o.animation_data_clear()
        for md in list(o.modifiers):
            if md.type=='ARMATURE':o.modifiers.remove(md)
        o.matrix_world=W[o]
    for o in t.objects:
        if o and o not in r:D.objects.remove(o)
    bpy.context.view_layer.update();return r
def parts(a):
    print('件',a,[(o.name,[round(v,3) for v in o.dimensions]) for o in D.objects if o.get('src')==a])
CACHE={}
def place(a,x,y,rz=0,z=0,rx=0,ry=0,s=1,keys=None,name=None,sink=0,drop=None,raw=False):
    """render script"""
    if a not in CACHE:
        CACHE[a]=[(o,o.matrix_world.copy()) for o in bring(a,world=True)]
        for o,_ in CACHE[a]:o['src']=a
        parts(a)
        for o,_ in CACHE[a]:COL.objects.unlink(o)
    src=[(o,m) for o,m in CACHE[a] if (keys is None or any(k in o.name for k in keys)) and not(drop and drop in o.name)];assert src,(a,keys)
    if raw:src=[(o,Matrix.Identity(4)) for o,_ in src]
    Q=Matrix.Rotation(rz,4,'Z')@Matrix.Rotation(ry,4,'Y')@Matrix.Rotation(rx,4,'X')@Matrix.Scale(s,4);P=[]
    for o,m in src:
        q=Q@m;V=o.data.vertices;st=max(1,len(V)//1500);P+=[q@V[i].co for i in range(0,len(V),st)]
    lo=[min(p[i] for p in P) for i in range(3)];hi=[max(p[i] for p in P) for i in range(3)];t=Matrix.Translation((x-(lo[0]+hi[0])/2,y-(lo[1]+hi[1])/2,z-lo[2]-sink));out=[]
    for o,m in src:
        n=o.copy();COL.objects.link(n);n.parent=None;n.matrix_world=t@Q@m
        if name:n.name=name+'_'+o.name.split('.')[0]
        out.append(n)
    return out
nz=lambda x,y=0,z=0:noise.noise((x,y,z))
G=lambda n:f'{GEN}/{n}'
T=lambda a,n:f'{DL}/{a}/{n}.jpg'

black=M('黑塑料',(.018,.018,.02),.42).grime(60,.3,.55);steel=M('钢',(.55,.55,.56),.28,1).grime(40,.18,.45);chrome=M('亮钢',(.75,.75,.76),.12,1);white_e=M('白瓷漆',(.78,.77,.72),.3).grime(20,.2,.5)
alu=M('摩卡壶铝',(.62,.62,.63),.33,1);alu.grime(26,.22,.55);alu.bump(alu.ns(180,3),.12,.0004)
al_d=alu.ns(9,7,lo=.5,hi=.75,a=0,b=.55);alu.l(alu.mix(al_d,(.62,.62,.63),(.16,.12,.09)),alu.P['Base Color'])

w=M('桌面木',rough=.45);sc=(1.9,1.9,1);dif=w.tex(T('wood_table_worn','4k_Diffuse'),False,sc,'Object',pi/2);rg=w.tex(T('wood_table_worn','Rough'),True,sc,'Object',pi/2);nr=w.tex(T('wood_table_worn','4k_nor_gl'),True,sc,'Object',pi/2)
oi_=w.n('ObjectInfo');of=w.n('VectorMath');of.operation='SCALE';of.inputs[0].default_value=(3.7,5.3,0);w.l(oi_.outputs['Random'],of.inputs['Scale'])
for t in(dif,rg,nr):w.l(of.outputs[0],t.inputs[0].links[0].from_node.inputs['Location'])
hs=w.n('HueSaturation',Saturation=.82,Value=1.5);w.l(dif.outputs[0],hs.inputs['Color'])
worn=w.ns(5.5,9,lo=.52,hi=.70,a=0,b=.62,rough=.68);c1=w.mix(worn,hs.outputs[0],(.36,.235,.135))
oil=w.ns(3.1,5,lo=.60,hi=.68,a=0,b=.55);c2=w.mix(oil,c1,(.022,.014,.009))

def scr(rot,sx,lo):
    c=w.n('TexCoord');mp=w.n('Mapping');mp.inputs['Rotation'].default_value[2]=rot;mp.inputs['Scale'].default_value=(sx,sx*46,1);w.l(c.outputs['Object'],mp.inputs[0]);n=w.n('TexNoise',Scale=6,Detail=2);w.l(mp.outputs[0],n.inputs['Vector']);r=w.n('MapRange');w.l(n.outputs[0],r.inputs[0])
    for i,v in enumerate((lo,lo+.035,0,1)):r.inputs[i+1].default_value=v
    return r.outputs[0]
s1,s2,s3=scr(.35,1.1,.715),scr(-.9,1.5,.72),scr(1.9,.8,.73);mx=w.n('Math');mx.operation='MAXIMUM';w.l(s1,mx.inputs[0]);w.l(s2,mx.inputs[1]);my=w.n('Math');my.operation='MAXIMUM';w.l(mx.outputs[0],my.inputs[0]);w.l(s3,my.inputs[1])
sm=w.n('Math');sm.operation='MULTIPLY';sm.inputs[1].default_value=.5;w.l(my.outputs[0],sm.inputs[0]);c3=w.mix(sm.outputs[0],c2,(.42,.30,.19))

prev=c3
for cx,cy,r0,am in((.47,.27,.036,.5),(.505,.31,.036,.32),(1.24,.30,.051,.42),(.90,.50,.036,.4)):
    g=w.n('TexCoord');vs=w.n('VectorMath');vs.operation='DISTANCE';sx=w.n('Mapping');sx.inputs['Scale'].default_value=(1,1,0);w.l(g.outputs['Object'],sx.inputs[0]);w.l(sx.outputs[0],vs.inputs[0]);vs.inputs[1].default_value=(cx,cy,0)
    su=w.n('Math');su.operation='SUBTRACT';su.inputs[1].default_value=r0;w.l(vs.outputs['Value'],su.inputs[0]);ab=w.n('Math');ab.operation='ABSOLUTE';w.l(su.outputs[0],ab.inputs[0]);mr=w.n('MapRange');w.l(ab.outputs[0],mr.inputs[0])
    for i,v in enumerate((.0008,.0026,am,0)):mr.inputs[i+1].default_value=v
    mu=w.n('Math');mu.operation='MULTIPLY';w.l(mr.outputs[0],mu.inputs[0]);w.l(w.ns(45,3,lo=.38,hi=.55),mu.inputs[1]);prev=w.mix(mu.outputs[0],prev,(.03,.017,.01))
tc_=w.n('TexCoord');sp_=w.n('SeparateXYZ');w.l(tc_.outputs['Object'],sp_.inputs[0])
fy=w.n('MapRange');fy.interpolation_type='SMOOTHSTEP';w.l(sp_.outputs[1],fy.inputs[0]);fx=w.n('MapRange');fx.interpolation_type='SMOOTHSTEP';w.l(sp_.outputs[0],fx.inputs[0])
for q_,v_ in((fy,(.46,.74,0,.55)),(fx,(1.38,1.14,0,1))):
    for i,v in enumerate(v_):q_.inputs[i+1].default_value=v
fm=w.n('Math');fm.operation='MULTIPLY';w.l(fy.outputs[0],fm.inputs[0]);w.l(fx.outputs[0],fm.inputs[1]);prev=w.mix(fm.outputs[0],prev,(.012,.0075,.0045))
w.l(prev,w.P['Base Color'])
rr=w.n('Math');rr.operation='MULTIPLY_ADD';w.l(rg.outputs[0],rr.inputs[0]);rr.inputs[1].default_value=.55;w.l(w.ns(16,8,lo=.35,hi=.7,a=.02,b=.32),rr.inputs[2]);w.l(rr.outputs[0],w.P['Roughness'])
nm=w.n('NormalMap');nm.inputs['Strength'].default_value=.8;w.l(nr.outputs[0],nm.inputs['Color']);w.l(nm.outputs[0],w.P['Normal']);w.bump(my.outputs[0],.3,.0005);w.bump(w.ns(1500,3,lo=.3,hi=.7),.10,.00012)
E=empty('桌子')
for k in range(4):
    y0=.002+k*.2125;b=box(f'桌板{k}',1.62,.2115,.032,w,.0028,(.8,y0+.10575,-.032),parent=E)
    b.data.transform(Matrix.Translation(b.location));b.location=(0,0,0)
paint=M('桌腿漆',(.10,.055,.03),.5).grime(12,.35,.7)
box('桌围',1.46,.02,.09,paint,.003,(.8,.06,-.124));box('桌围后',1.46,.02,.09,paint,.003,(.8,.80,-.124))
for x in(.08,1.52):
    for y in(.07,.79):box('桌腿',.055,.055,.70,paint,.006,(x,y,FL))

crumb=M('面包屑',(.50,.29,.12),.85);crumb.l(crumb.mix(crumb.ns(300,3),(.62,.40,.19),(.23,.10,.035)),crumb.P['Base Color']);sugar=M('糖粒',(.9,.9,.88),.25,Transmission_Weight=.4)
def bits(n,m,pts,sz,sq=.7):
    v=[];f=[];ico=[(0,0,1),(.89,0,.45),(.28,.85,.45),(-.72,.53,.45),(-.72,-.53,.45),(.28,-.85,.45),(.72,.53,-.45),(-.28,.85,-.45),(-.89,0,-.45),(-.28,-.85,-.45),(.72,-.53,-.45),(0,0,-1)]
    fc=[(0,1,2),(0,2,3),(0,3,4),(0,4,5),(0,5,1),(1,6,2),(2,7,3),(3,8,4),(4,9,5),(5,10,1),(6,7,2),(7,8,3),(8,9,4),(9,10,5),(10,6,1),(11,7,6),(11,8,7),(11,9,8),(11,10,9),(11,6,10)]
    for x,y in pts:
        s=sz*math.exp(R.gauss(0,.55));q=Euler((R.random()*6,R.random()*6,R.random()*6)).to_matrix();b=len(v);z=s*sq*.75
        for p in ico:
            c=q@(Vector(p)*s*R.uniform(.6,1.15));v.append((x+c.x,y+c.y,z+c.z*sq))
        f+=[(a+b,c+b,d+b) for a,c,d in fc]
    return ob(n,v,f,m,smooth=False)
g2=lambda cx,cy,s,n:[(cx+R.gauss(0,s),cy+R.gauss(0,s*.7)) for _ in range(n)]
def flakes(n,m,pts,sz):
    v=[];f=[]
    for x,y in pts:
        a=sz*math.exp(R.gauss(0,.5));b_=a*R.uniform(.35,.9);q=Euler((R.gauss(0,.22),R.gauss(0,.22),R.random()*6.3)).to_matrix();c_=R.uniform(-.5,.9)*a*.5;b=len(v);k=8;P=[Vector((0,0,c_*.0))]
        for i in range(k):t=2*pi*i/k;u=R.uniform(.55,1.15);X_=math.cos(t)*a*u;P.append(Vector((X_,math.sin(t)*b_*u,c_*(X_/a)**2)))
        W=[q@p for p in P];z0=min(p.z for p in W);v+=[(x+p.x,y+p.y,p.z-z0+.00015) for p in W];f+=[(b,b+1+i,b+1+(i+1)%k) for i in range(k)]
    return ob(n,v,f,m)
flk=M('酥皮渣',(.5,.25,.08),.55);flk.l(flk.mix(flk.ns(190,3,lo=.35,hi=.65),(.58,.31,.10),(.20,.075,.018)),flk.P['Base Color']);flk.bump(flk.ns(900,3),.4,.0002)
def around(n,fall,cx=.812,cy=.715,r0=.092):
    o=[]
    while len(o)<n:
        a=R.uniform(0,2*pi) if R.random()<.35 else R.gauss(-pi/2,.75);d=r0+.003+R.expovariate(1/fall);x,y=cx+d*math.cos(a),cy+d*math.sin(a)
        if 0<x<1.6 and .02<y<.83:o.append((x,y))
    return o
flakes('酥皮渣',flk,around(40,.022),.0021)
bits('面包屑',crumb,around(105,.026)+around(22,.075)+g2(.36,.22,.03,7)+[(R.uniform(0,1.6),R.uniform(.05,.8)) for _ in range(12)],.00062,.38)
bits('大面包屑',crumb,around(9,.018),.0012,.35);bits('糖粒',sugar,g2(.10,.17,.035,150)+g2(.43,.50,.03,60),.00045)
bits('缝里的渣',M('渣',(.03,.02,.014),.9),[(R.uniform(0,1.6),.2133+.2125*R.randrange(3)+R.gauss(0,.0006)) for _ in range(420)],.0007)

wat=M('洒的水',(.93,.90,.84),.03,Transmission_Weight=1,IOR=1.33);cof=M('洒的咖啡',(.20,.085,.03),.04,Transmission_Weight=.75,IOR=1.34)
def spill(n,x,y,r_,m,sd,sq=1.):
    v=[(0,0,.0011)];f=[];k=72;Rr=(.35,.7,.88,.96,1.);H=(.0011,.0011,.0010,.0006,.0)
    for q,h in zip(Rr,H):
        for i in range(k):a=2*pi*i/k;rr=r_*q*(1+.45*nz(math.cos(a)*1.3+sd,math.sin(a)*1.3,sd)+.14*nz(math.cos(a)*5,math.sin(a)*5,sd));v.append((rr*math.cos(a)*sq,rr*math.sin(a),h+.0001))
    for i in range(k):
        j=(i+1)%k;f.append((0,1+i,1+j))
        for c in range(4):f.append((1+c*k+i,1+(c+1)*k+i,1+(c+1)*k+j,1+c*k+j))
    f.append(tuple(1+4*k+i for i in range(k))[::-1]);return ob(n,v,f,m,loc=(x,y,0))
spill('水1',.345,.385,.027,wat,3.1,1.5);spill('水2',.318,.425,.008,wat,5.2);spill('水3',.372,.352,.0045,wat,7.7);spill('咖啡渍1',.535,.585,.017,cof,1.4,1.4);spill('咖啡渍2',.508,.560,.005,cof,9.1);spill('水4',1.432,.296,.013,wat,2.6,1.3);spill('水5',1.408,.281,.004,wat,4.4)

def papermat(n,p,tr=.25,rough=.75,bs=.0):
    m=M(n,rough=rough);t=m.tex(p,ext='EXTEND');m.l(t.outputs[0],m.P['Base Color']);m.bump(m.ns(700,2),.12,.0002)
    tl=m.n('BsdfTranslucent');m.l(t.outputs[0],tl.inputs[0]);x=m.n('MixShader');x.inputs[0].default_value=tr;m.l(m.b.outputs[0],x.inputs[1]);m.l(tl.outputs[0],x.inputs[2]);m.l(x.outputs[0],m.out.inputs[0]);return m
hw=papermat('作业纸',G('homework.jpg'))
def curl(a,b):
    d1=max(0,(a+b)-1.52);d2=max(0,(1-a)+(b)-1.72);d3=max(0,a+(1-b)-1.60);z=.0006+.16*d1**2+.10*d2**2+.20*d3**2+.0016*(1+math.sin(a*5+b*3))+.0012*nz(a*4,b*4)+.004*abs(b-.5)**3
    z+=.0022*math.exp(-((b-.5)/.012)**2)
    return(-.10*d1**1.6-.12*d3**1.6,-.10*d1**1.6+.1*d3**1.6,z)
h=sheet('作业_98',.2159,.2794,60,78,curl,hw,loc=(.775,.405,.0050),rot=(0,0,-.13));flutter(h,lambda c:(0,0,.006*max(0,(c.x+c.y)/.2-.35)**2+.004*max(0,(c.x-c.y)/.2-.4)**2))
h2=sheet('作业_底下一张',.2159,.2794,20,26,lambda a,b:(0,0,.0004+.0012*(1+math.sin(a*4+1))*b),papermat('横格纸',G('rent.jpg')),loc=(.80,.43,.0001),rot=(0,0,.05));h2.data.materials.clear();h2.data.materials.append(M('白纸底',(.72,.71,.66),.8).m)

MM=place('retro_multimeter',.546,.365,0,0,rx=-pi/2,name='万用表');seg=black
def prop_up(P,rz):
    bpy.context.view_layer.update();w=lambda o:[o.matrix_world@v.co for v in o.data.vertices];hd=next(o for o in P if 'handle' in o.name);A=w(next(o for o in P if o.name.endswith('multimeter_LOD0')))
    y0=min(p.y for p in A);H=w(hd);pv=Vector((0,min(p.y for p in H)+.006,sum(sorted(p.z for p in H)[::max(1,len(H)//50)])/len(sorted(H,key=lambda p:p.z)[::max(1,len(H)//50)])))
    leg=max((p-Vector((p.x,pv.y,pv.z))).length for p in H);best=None
    for i in range(60,400):
        a=math.radians(i/10);R_=Matrix.Translation((0,y0,0))@Matrix.Rotation(a,4,'X')@Matrix.Translation((0,-y0,0));h=(R_@pv).z
        if h<=leg*math.cos(math.radians(6))+.0043:best=(a,R_)
    a,R_=best;Rh=R_@Matrix.Translation(pv)@Matrix.Rotation(-(pi/2-math.radians(6)+a),4,'X')@Matrix.Translation(-pv)
    c=sum(A,Vector())/len(A);Z_=Matrix.Translation((c.x,c.y,-.0037))@Matrix.Rotation(rz,4,'Z')@Matrix.Translation((-c.x,-c.y,0))
    for o in P:o.matrix_world=Z_@(Rh if o is hd else R_)@o.matrix_world
    bpy.context.view_layer.update();lo=min(p.z for p in w(hd));print('材料 万用表仰',round(math.degrees(a),1),'支脚长',round(leg,3),'支脚底',round(lo,4),'机身底',round(min(p.z for o in P if o is not hd for p in w(o)),4))
redp=M('红塑料',(.50,.012,.010),.34).grime(60,.25,.5);chrome2=chrome
def leads():
    import bmesh
    o=next(o for o in MM if 'cables' in o.name);o.data=o.data.copy();b=bmesh.new();b.from_mesh(o.data);seen=set();kill=[];tips={}
    for v in b.verts:
        if v in seen:continue
        st=[v];seen.add(v);c=[]
        while st:
            x=st.pop();c.append(x)
            for e in x.link_edges:
                y=e.other_vert(x)
                if y not in seen:seen.add(y);st.append(y)
        if min(x.co.y for x in c)<-.11:kill+=c
        else:
            k=c[0].co.x>0;q=min(c,key=lambda x:x.co.y).co;A=[x.co for x in c if x.co.y<q.y+.0015];m=sum(A,Vector())/len(A)
            if k not in tips or m.y<tips[k].y:tips[k]=m
    bmesh.ops.delete(b,geom=kill,context='VERTS');b.to_mesh(o.data);b.free();bpy.context.view_layer.update();W=o.matrix_world;N_=(W.to_3x3()@Vector((0,-1,0))).normalized();E=[]
    for k,mt,side in((False,seg,((.470,.215,.0021),(.500,.150,.0021),(.590,.095,.0021),(.640,.045,.0021),(.655,.002,.0030),(.658,-.012,-.012),(.660,-.013,-.10))),(True,redp,((.655,.190,.0021),(.690,.150,.0021),(.700,.100,.0021),(.680,.060,.0021),(.690,.002,.0030),(.692,-.012,-.012),(.690,-.013,-.12)))):
        a=W@tips[k];E.append(tuple(round(x,3) for x in a));f=Vector(side[0]);tube('表笔线'+('红' if k else '黑'),cr([tuple(a-N_*.003),tuple(a+N_*.010),tuple(a.lerp(f,.45)+Vector((0,-.006,.022)))]+list(side),12),.0019,mt,10)
    print('材料 插头尖',E)
prop_up(MM,-.31);leads()
def used(m):
    w=M.__new__(M);w.m=m;w.nt=m.node_tree;w.N=w.nt.nodes;w.b=next(x for x in w.N if x.type=='BSDF_PRINCIPLED');w.P=w.b.inputs;TX=os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),'tex','cabin')
    for x in w.N:
        if x.type=='TEX_IMAGE' and x.image and '_diff' in x.image.filepath:x.image=img(f'{DL}/retro_multimeter/4k_multimeter_diff.jpg')
    def box3(f,sc):
        t=w.tex(f'{TX}/{f}',True,sc,'Object');t.projection='BOX';t.projection_blend=.3;return t.outputs[0]
    def rg(x,a,b,c=0.,d=1.):
        q=w.n('MapRange');q.interpolation_type='SMOOTHSTEP';w.l(x,q.inputs[0])
        for i,v in enumerate((a,b,c,d)):q.inputs[i+1].default_value=v
        return q.outputs[0]
    def op(o,a,b):
        q=w.n('Math');q.operation=o
        for i,v in enumerate((a,b)):
            if hasattr(v,'is_output'):w.l(v,q.inputs[i])
            else:q.inputs[i].default_value=v
        return q.outputs[0]
    fin=box3('finger.jpg',9.);scra=box3('scratch.jpg',7.);du=box3('dust.jpg',6.)
    bv=w.n('Bevel',Radius=.0022);bv.samples=8;ge=w.n('NewGeometry');dt=w.n('VectorMath');dt.operation='DOT_PRODUCT';w.l(bv.outputs[0],dt.inputs[0]);w.l(ge.outputs['True Normal'],dt.inputs[1])
    edge=op('MULTIPLY',rg(dt.outputs['Value'],.985,.86),w.ns(170,4,lo=.40,hi=.60));sc_=op('MULTIPLY',rg(scra,.35,.8),w.ns(14,3,lo=.42,hi=.62,b=.55))
    base=w.P['Base Color'].links[0].from_socket;c=w.mix(w.ns(22,5,lo=.35,hi=.7,b=.22),base,(.055,.040,.026));c=w.mix(op('MULTIPLY',rg(du,.4,.9),.16),c,(.24,.21,.17));c=w.mix(sc_,c,(.17,.165,.155));c=w.mix(op('MULTIPLY',edge,.85),c,(.23,.215,.19))
    ao=w.n('AmbientOcclusion');ao.samples=8;ao.inputs['Distance'].default_value=.007;gd=op('MULTIPLY',rg(ao.outputs['AO'],.86,.50),w.ns(260,4,lo=.30,hi=.62,b=.80));c=w.mix(gd,c,(.20,.165,.12))
    w.l(c,w.P['Base Color'])
    ro=w.P['Roughness'].links[0].from_socket;v=op('ADD',op('MULTIPLY',ro,.55),.20);v=op('ADD',v,op('MULTIPLY',gd,.35));v=op('SUBTRACT',v,op('MULTIPLY',edge,.14));v=op('ADD',v,op('MULTIPLY',op('SUBTRACT',fin,.35),.34));v=op('ADD',v,op('MULTIPLY',w.ns(35,5,lo=.35,hi=.68),.13));v=op('MAXIMUM',op('MINIMUM',v,.9),.24);w.l(v,w.P['Roughness'])
    b2=w.n('Bevel',Radius=.0009);b2.samples=6
    if w.P['Normal'].links:w.l(w.P['Normal'].links[0].from_socket,b2.inputs['Normal'])
    w.l(b2.outputs[0],w.P['Normal']);w.bump(op('SUBTRACT',w.ns(1400,2,lo=.3,hi=.7),op('MULTIPLY',sc_,1.6)),.16,.00012)
    return fin,scra
for m_ in {s_.material for o in MM for s_ in o.material_slots if s_.material}:
    if 'glass' not in m_.name:used(m_);continue
    nt=m_.node_tree;nt.nodes.clear();w=M.__new__(M);w.m=m_;w.nt=nt;w.N=nt.nodes;t=w.tex(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),'tex','cabin','finger.jpg'),True,11.,'Object');t.projection='BOX'
    rr=w.n('MapRange');w.l(t.outputs[0],rr.inputs[0]);rr.inputs[1].default_value=.3;rr.inputs[2].default_value=.9;rr.inputs[3].default_value=.035;rr.inputs[4].default_value=.22
    gl=w.n('BsdfAnisotropic');gl.inputs['Roughness'].default_value=.05;w.l(rr.outputs[0],gl.inputs['Roughness']);fr=w.n('Fresnel',IOR=1.45);tr=w.n('BsdfTransparent');tr.inputs[0].default_value=(.95,.95,.92,1);df=w.n('BsdfDiffuse');df.inputs[0].default_value=(.5,.47,.42,1)
    a=w.n('MixShader');w.l(fr.outputs[0],a.inputs[0]);w.l(tr.outputs[0],a.inputs[1]);w.l(gl.outputs[0],a.inputs[2]);k=w.n('MapRange');w.l(t.outputs[0],k.inputs[0]);k.inputs[1].default_value=.5;k.inputs[2].default_value=1.;k.inputs[4].default_value=.05
    b=w.n('MixShader');w.l(k.outputs[0],b.inputs[0]);w.l(a.outputs[0],b.inputs[1]);w.l(df.outputs[0],b.inputs[2]);o_=w.n('OutputMaterial');w.l(b.outputs[0],o_.inputs[0])

gv=bring('garden_gloves_01')[0];bpy.ops.object.select_all(action='DESELECT');gv.select_set(True);bpy.context.view_layer.objects.active=gv
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.separate(type='LOOSE');bpy.ops.object.mode_set(mode='OBJECT')
P=sorted([o for o in D.objects if o.name.startswith('garden_gloves_01')],key=lambda o:-len(o.data.polygons));print('手套块',[len(o.data.polygons) for o in P],[tuple(round(sum(v.co[i] for v in o.data.vertices)/len(o.data.vertices),3) for i in range(3)) for o in P])
top=max(P[:2],key=lambda o:sum(v.co.z for v in o.data.vertices)/len(o.data.vertices)) if len(P)>1 else P[0]
zc=lambda o:sum(v.co.z for v in o.data.vertices)/len(o.data.vertices)
cuff=max(P[2:],key=zc)
for o in P:
    if o not in(top,cuff):D.objects.remove(o)
bpy.ops.object.select_all(action='DESELECT');cuff.select_set(True);top.select_set(True);bpy.context.view_layer.objects.active=top;bpy.ops.object.join()
c=sum((v.co for v in top.data.vertices),Vector())/len(top.data.vertices);mz=min(v.co.z for v in top.data.vertices);top.data.transform(Matrix.Translation((-c.x,-c.y,-mz)));
for v in top.data.vertices:v.co.z=v.co.z*.50+.006*nz(v.co.x*16,v.co.y*16,2)*min(1,v.co.z*40)+.0012*nz(v.co.x*60,v.co.y*60)
top.name='机油手套';top.location=(.62,.60,.001);top.rotation_euler=(0,0,-1.0);mod(top,'SUBSURF',levels=1,render_levels=1)
gm=top.data.materials[0];nt=gm.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');src=b.inputs['Base Color'].links[0].from_socket
no=nt.nodes.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=17;no.inputs['Detail'].default_value=7;tc=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(tc.outputs['Object'],no.inputs['Vector']);mr=nt.nodes.new('ShaderNodeMapRange');mr.inputs[1].default_value=.38;mr.inputs[2].default_value=.56;mr.inputs[4].default_value=.88;nt.links.new(no.outputs[0],mr.inputs[0])
mi=nt.nodes.new('ShaderNodeMix');mi.data_type='RGBA';nt.links.new(mr.outputs[0],mi.inputs[0]);nt.links.new(src,mi.inputs[6]);mi.inputs[7].default_value=(.012,.010,.008,1);nt.links.new(mi.outputs[2],b.inputs['Base Color'])
m2=nt.nodes.new('ShaderNodeMapRange');m2.inputs[1].default_value=.44;m2.inputs[2].default_value=.62;m2.inputs[3].default_value=.8;m2.inputs[4].default_value=.3;nt.links.new(no.outputs[0],m2.inputs[0]);nt.links.new(m2.outputs[0],b.inputs['Roughness'])
place('screwdriver',.372,.488,1.1,rx=pi/2)

pk=M('粉塑料',(.86,.20,.36),.26,Subsurface_Weight=.25,Coat_Weight=.3);pk.P['Subsurface Radius'].default_value=(.004,.002,.002);pk.grime(70,.16,.38);bl=M('刀片',(.8,.8,.82),.16,1);lub=M('润滑条',(.55,.78,.72),.4)
Z=empty('剃刀',(.352,.198,.0),(0,0,2.78))
tube('剃刀柄',cr([(0,0,.0065),(.02,0,.0055),(.05,0,.0050),(.078,0,.0085),(.092,0,.0145)],8),lambda t,a:(.0052-.0016*math.sin(t*pi)*.6+(.0008*math.sin(t*150) if .12<t<.42 else 0))*(1 if t<.97 else .8),pk,18,.72,parent=Z)
H=empty('剃刀头',(.094,0,.0145),(0,math.radians(52),0),Z)
box('刀头座',.0105,.0415,.0042,pk,.0014,(0,0,-.001),parent=H)
for x in(-.0018,.0012):box('刀片',.0018,.037,.0003,bl,0,(x,0,.0034),(0,-.35,0),H)
box('润滑条',.002,.036,.0008,lub,.0003,(-.0040,0,.0032),parent=H);box('护条',.0016,.038,.0014,pk,.0005,(.0043,0,.0030),parent=H)

bead=M('念珠木',(.13,.028,.014),.25,Coat_Weight=.5);bead.l(bead.mix(bead.ns(120,4),(.20,.05,.022),(.05,.010,.006)),bead.P['Base Color']);silver=M('旧银',(.62,.60,.55),.34,1).grime(200,.22,.6)
DX=Vector((-.715,.015,0));lp=cr([(.915,.335,0),(.918,.372,0),(.940,.402,0),(.972,.404,0),(.990,.380,0),(.982,.352,0),(.958,.332,0),(.944,.306,0),(.958,.280,0),(.990,.268,0),(1.020,.282,0),(1.034,.312,0),(1.022,.340,0),(.996,.345,0),(.978,.322,0),(.962,.300,0),(.935,.305,0),(.915,.335,0)],24)
def along(P,step):
    o=[P[0]];acc=0
    for a,b in zip(P,P[1:]):
        L=(b-a).length;acc+=L
        while acc>=step:acc-=step;o.append(b-(b-a).normalized()*acc)
    return o
lp=[p+DX for p in lp];L_=sum((b-a).length for a,b in zip(lp,lp[1:]));B=along(lp,L_/62)[:62];uvs=[]
def beads(n,pts,r,m):
    v=[];f=[]
    for p in pts:
        b=len(v);sg,rg=14,8
        for j in range(rg+1):
            for i in range(sg):a=2*pi*i/sg;h_=pi*j/rg;v.append((p.x+r*math.sin(h_)*math.cos(a),p.y+r*math.sin(h_)*math.sin(a),p.z+r+r*.94*math.cos(h_)))
        for j in range(rg):
            for i in range(sg):f.append((b+j*sg+i,b+(j+1)*sg+i,b+(j+1)*sg+(i+1)%sg,b+j*sg+(i+1)%sg))
    return ob(n,v,f,m)
lift=[]
for i,p in enumerate(B):
    z=0
    for q in lift:
        d=((p.x-q.x)**2+(p.y-q.y)**2)**.5
        if d<.0066 and i-lift.index(q)>2:z=max(z,q.z+math.sqrt(max(0,.0068**2-d*d)))
    lift.append(Vector((p.x,p.y,z)))
beads('念珠_小',[p for i,p in enumerate(lift) if i%11!=5],.0036,bead);beads('念珠_大',[p for i,p in enumerate(lift) if i%11==5],.0047,silver)
tube('念珠链',[p+Vector((0,0,.0036)) for p in lift]+[lift[0]+Vector((0,0,.0036))],.0006,silver,6)
tl=cr([(.915,.335,0),(.895,.318,0),(.882,.292,0),(.884,.262,0)],12);tl=[p+DX for p in tl];tb=along(tl,.0105);beads('念珠_坠',tb[1:7],.0036,bead);tube('坠链',[p+Vector((0,0,.0036)) for p in tl],.0006,silver,6)
lathe('圣牌',[(0,.0020),(.0065,.0020),(.0075,.0012),(.0075,0),(0,0)],silver,28,loc=(.198,.348,.004),rot=(.25,-.2,0))
C=empty('十字架',(.171,.255,.0016),(0,0,2.95));box('十_竖',.0055,.044,.0032,bead,.0008,(0,.004,0),parent=C);box('十_横',.026,.0055,.0032,bead,.0008,(0,.012,.0001),parent=C)
for p in((0,.027),(0,-.019),(.0135,.012),(-.0135,.012)):lathe('十_包头',[(0,.0040),(.003,.0036),(.0036,.002),(.003,0)],silver,16,loc=(*p,0),parent=C)

cv=M('作文本封面',rough=.42);t=cv.tex(G('compbook.jpg'),ext='EXTEND');cv.l(t.outputs[0],cv.P['Base Color']);cv.grime(30,.3,.62);cv.bump(cv.ns(260,3),.1,.0003)
box('厚课本',.205,.262,.029,M('课本',(.10,.14,.17),.5),.002,(1.03,.585,0),(0,0,.05));nb=empty('作文本',(1.030,.578,.0292),(0,0,.12));box('本子内页',.184,.240,.0085,M('纸边',(.70,.67,.58),.85).m,.0005,(.002,0,.0008),parent=nb)
for i in range(3):sheet(f'本子翘页{i}',.184,.24,16,20,lambda a,b,i=i:(0,0,.0004+(.012-.003*i)*max(0,a+(1-b)-1.15)**2),M('翘页',(.72,.69,.60),.85),loc=(.002,0,.0094+.0004*i),parent=nb)
f_=sheet('本子封面',.1905,.2476,30,36,lambda a,b:(-.02*max(0,a+1-b-1.3)**2,.02*max(0,a+1-b-1.3)**2,.0004+.0008*nz(a*3,b*3)+.010*max(0,a+(1-b)-1.25)**2+.002*b*a*a),cv,loc=(0,0,.0112),parent=nb);mod(f_,'SOLIDIFY',thickness=.0006)
box('本子封底',.1905,.2476,.0007,black,0,parent=nb);box('书脊布',.022,.2482,.0009,black,.0002,(-.0855,0,.0112),parent=nb)
mg=M('杂志页',rough=.34);t=mg.tex(G('magazine.jpg'),ext='EXTEND');mg.l(t.outputs[0],mg.P['Base Color']);t=mg.tex(G('magazine_a.png'),True,ext='EXTEND');mg.l(t.outputs[0],mg.P['Alpha']);mg.grime(26,.24,.5)
RC=random.Random(77);CR=[(RC.uniform(0,pi),RC.uniform(-.1,.1),RC.uniform(-.07,.07),RC.uniform(-.0022,.0022),RC.uniform(.012,.05)) for _ in range(26)]
def crum(a,b):
    x,y=(a-.5)*.2,(b-.5)*.14;z=.0022
    for an,px,py,h_,w_ in CR:d=(x-px)*math.sin(an)-(y-py)*math.cos(an);z+=h_*max(0,1-abs(d)/w_)
    z+=.0016*math.exp(-(y/.004)**2)+.0012*nz(x*30,y*30,8);z+=.30*max(0,a+b-1.62)**2+.22*max(0,a+(1-b)-1.70)**2
    return(-.03*max(0,a+b-1.62),0,max(.0006,z*min(1,.25+a*3)))
mag=sheet('杂志页',.200,.140,120,84,crum,mg,loc=(1.010,.418,.0305),rot=(math.radians(24),0,.075));flutter(mag,lambda c:(0,0,.006*max(0,(c.x+c.y)/.17-.35)**2))
ink=M('墨水',(.02,.035,.16),.45);ink_k=M('黑记号笔',(.012,.012,.014),.4)
def inkmat(n,png,col):
    m=M(n,col,.45);t=m.tex(png,True,ext='CLIP');sep=m.n('SeparateColor');oi=m.n('ObjectInfo');m.l(oi.outputs['Color'],sep.inputs[0]);u=m.n('SeparateXYZ');tc=m.n('TexCoord');m.l(tc.outputs['UV'],u.inputs[0])
    a=m.n('Math');a.operation='SUBTRACT';m.l(sep.outputs[0],a.inputs[0]);m.l(u.outputs[0],a.inputs[1]);r=m.n('MapRange');m.l(a.outputs[0],r.inputs[0]);r.inputs[1].default_value=0;r.inputs[2].default_value=.02;q=m.n('Math');q.operation='MULTIPLY';m.l(r.outputs[0],q.inputs[0]);m.l(t.outputs[0],q.inputs[1]);m.l(q.outputs[0],m.P['Alpha']);return m

place('round_spectacles',.105,.455,.5)
rn=papermat('房租单',G('rent.jpg'));box('垫着的盒子',.12,.09,.026,M('纸盒',(.55,.50,.42),.8),.002,(1.225,.520,0),(0,0,.3));rs=sheet('房租单',.165,.213,40,50,lambda a,b:(0,0,.001+.0045*abs(math.sin((b*3)*pi/1))**.9*(1 if .02<b<.98 else .6)*(.3+.7*a)+.10*max(0,a+b-1.6)**2),rn,loc=(1.222,.440,.0165),rot=(math.radians(9),0,-.09));flutter(rs,lambda c:(0,0,.007*max(0,(c.x+c.y)/.14)**2))
amb=M('橙色药瓶',(1,.27,.012),.12,Transmission_Weight=1,IOR=1.35);amb.grime(50,.06,.25)
PB=empty('药瓶',(1.345,.402,.0),(0,0,.25));lathe('药瓶身',[(0,.0012),(.0150,.0012),(.0165,.003),(.0165,.058),(.0150,.061),(.0150,.066),(.0138,.066),(.0138,.0605),(.0152,.057),(.0152,.004),(.013,.0024),(0,.0024)],amb,48,parent=PB)
lb=M('药瓶标签',rough=.5);t=lb.tex(G('pill.jpg'),ext='EXTEND');lb.l(t.outputs[0],lb.P['Base Color'])
def arc(n,R_,w,h,z,m,par,a0=0,nx=40,rough_e=0,fz=0):
    v=[];uv=[];f=[]
    for j in range(5):
        for i in range(nx+1):
            u=i/nx;a=-pi/2+a0+(u-.5)*w/R_;e=rough_e*(nz(j*3.3,u*0+ (0 if u<.5 else 9))) if i in(0,nx) else 0;v.append((R_*math.cos(a+e),R_*math.sin(a+e),z+h*j/4+fz*math.sin(u*pi)));uv.append((u,j/4))
    for j in range(4):
        for i in range(nx):q=j*(nx+1)+i;f.append((q,q+1,q+nx+2,q+nx+1))
    return ob(n,v,f,m,uv,parent=par)
arc('药瓶标签',.01668,.062,.036,.012,lb,PB);wp=M('白瓶盖',(.80,.80,.77),.42);lathe('药瓶盖',[(0,.080),(.0165,.080),(.0180,.0785),(.0185,.066),(.0180,.0645),(.016,.0645)],wp,96,lambda a:1+.012*(1 if math.sin(a*36)>0 else -1),parent=PB)
pl=M('药片',(.86,.84,.80),.6)
for i in range(13):a=R.random()*6.28;r=R.uniform(0,.009);lathe('药片',[(0,.0036),(.0036,.0033),(.0042,.0022),(.0042,.0012),(.0036,.0003),(0,0)],pl,20,loc=(r*math.cos(a),r*math.sin(a),.004+.0032*(i//3)),rot=(R.uniform(-.7,.7),R.uniform(-.7,.7),0),parent=PB)

CN=empty('咖啡罐',(1.445,.455,.0),(0,0,-.10));cm=M('旧罐漆',rough=.35);t=cm.tex(G('can.jpg'));cm.l(t.outputs[0],cm.P['Base Color']);t2=cm.tex(G('can_r.jpg'),True);cm.l(t2.outputs[0],cm.P['Roughness']);cm.bump(cm.ns(22,4),.25,.0012)
Rz=.050;pr=[(Rz,.004)]
for i in range(1,60):
    z=.004+i*.127/59;rib=.0007*math.sin(z*2*pi/.0085) if .040<z<.052 or .104<z<.116 else 0;pr.append((Rz+rib,z))
lathe('罐身',pr,cm,96,lambda a:1+.004*nz(math.cos(a)*2,math.sin(a)*2,3)-.030*math.exp(-((a+1.35)%(2*pi)-0)**2*18),parent=CN)
tin=M('镀锡铁',(.50,.47,.42),.32,1);tin.grime(30,.25,.55);tin.l(tin.mix(tin.ns(26,7,lo=.52,hi=.7),(.52,.50,.45),(.17,.075,.03)),tin.P['Base Color'])
lathe('罐里',[(0,.003),(Rz-.0012,.003),(Rz-.0010,.131),(Rz-.0005,.1335),(Rz+.0006,.1335),(Rz+.0008,.131),(Rz+.0004,.130)],tin,96,parent=CN);lathe('罐底边',[(Rz-.004,.0005),(Rz+.0012,.0),(Rz+.0014,.0035),(Rz,.0048)],tin,96,parent=CN)
LD=empty('罐盖',(0,0,.1225),(0,0,0),CN);cm2=M('罐盖漆',(.40,.022,.02),.35);cm2.l(cm2.mix(cm2.ns(16,9,lo=.55,hi=.72,rough=.7),(.36,.018,.018),(.38,.30,.22)),cm2.P['Base Color']);cm2.grime(24,.22,.6)
lathe('盖',[(0,.0130),(.020,.0130),(.0215,.0138),(.044,.0138),(.0455,.0130),(.0478,.0150),(.0512,.0146),(.0526,.0125),(.0526,.0010),(.0532,.0002),(.0522,-.0003),(.0515,.0015),(.0512,.0120),(0,.0120)],cm2,120,lambda a:1+.0035*math.cos(a*48),parent=LD)
box('盖上磕痕',.010,.0016,.0003,tin,0,(.026,-.018,.01385),(0,0,.6),LD)
bill=M('旧钞边',(.36,.40,.29),.85);bill.l(bill.mix(bill.ns(70,8,lo=.42,hi=.6),(.40,.44,.33),(.20,.25,.17)),bill.P['Base Color']);bill.bump(bill.ns(300,4),.3,.0004);band=M('橡皮筋',(.52,.20,.07),.6)
def roll(n,x,y,z,r,h,tx,ty,turns=9,bd=True):
    v=[];f=[];uv=[];N_=turns*30;e=empty(n,(x,y,z),(tx,ty,R.random()*6),CN)
    for i in range(N_+1):
        t=i/N_;a=t*turns*2*pi;rr=.003+(r-.003)*t+.00035*nz(a*1.3,t*9);dz=.0012*nz(t*turns*1.0,3.3)
        if t>.985:rr+=.004*(t-.985)/.015
        for j in range(5):v.append((rr*math.cos(a),rr*math.sin(a),h*j/4+dz));uv.append((t*turns,j/4))
    for i in range(N_):
        for j in range(4):q=i*5+j;f.append((q,q+5,q+6,q+1))
    o=ob(n+'_纸',v,f,bill,uv,parent=e);mod(o,'SOLIDIFY',thickness=.00025)
    if bd:tube(n+'_皮筋',[(1.012*r*math.cos(a/24*2*pi),1.012*r*math.sin(a/24*2*pi),h*.62+.001*math.sin(a)) for a in range(25)],.0011,band,8,parent=e)
sl_=M('盐罐纸筒',(.028,.07,.20),.6);sl_.l(sl_.mix(sl_.ns(20,8,lo=.56,hi=.72),(.028,.07,.20),(.45,.42,.36)),sl_.P['Base Color']);lathe('盐罐',[(0,.0),(.040,.0),(.041,.002),(.041,.1325),(.0398,.1342),(.0392,.1335),(0,.1335)],sl_,64,loc=(.038,.090,0),parent=CN)
lathe('盐罐白圈',[(.0412,.045),(.0412,.088)],M('盐罐白圈',(.72,.70,.64),.65),64,loc=(.038,.090,0),parent=CN)
roll('钞票卷1',-.0190,-.0130,.052,.0175,.066,.03,-.05);roll('钞票卷2',.0195,-.0150,.050,.0155,.066,.05,.05,8);roll('钞票卷3',.0015,.0215,.055,.0180,.066,-.05,.02,9)
tp=M('美纹纸胶带',(.74,.66,.47),.8);tp.l(tp.mix(tp.ns(90,5,lo=.4,hi=.65),(.76,.68,.49),(.58,.49,.33)),tp.P['Base Color']);tp.bump(tp.ns(260,2),.35,.0004)
arc('胶带1',Rz+.0010,.084,.030,.050,tp,CN,0,60,.10,.0012)
o=arc('字_RENTA',Rz+.0016,.076,.0208,.0545,inkmat('字_RENTA',G('ink_renta.png'),(.012,.012,.014)),CN,.02,60,0,.0012);o.color=(1.05,1,1,1);o.visible_shadow=False

ts=bring('tea_set_01',['tea_set_01_cup_small_01','tea_set_01_saucer_circular_04','tea_set_01_sugar_cup_01','tea_set_01_plate_large_circular_03'])
def put(o,x,y,z,rz,s=1):
    c=[Vector(b) for b in o.bound_box];cx=(min(v.x for v in c)+max(v.x for v in c))/2;cy=(min(v.y for v in c)+max(v.y for v in c))/2;o.data.transform(Matrix.Translation((-cx,-cy,0)));o.location=(x,y,z);o.rotation_euler=(0,0,rz);o.scale=(s,)*3
for o in ts:
    n=o.name
    if 'cup_small' in n:put(o,.455,.665,.006,2.2);o.name='茶杯'
    elif 'saucer' in n:put(o,.45,.66,.001,.4);o.name='茶碟'
    elif n.endswith('lid'):put(o,-.055,.185,0,.3);o.name='糖罐盖'
    elif 'sugar' in n:put(o,-.055,.185,0,.3);o.name='糖罐'
    else:put(o,.812,.715,.0012,.9,.92);o.name='盘子'
for m_ in {q.material for o in ts for q in o.material_slots if q.material}:
    w=M.__new__(M);w.m=m_;w.nt=m_.node_tree;w.N=w.nt.nodes;w.b=next(x for x in w.N if x.type=='BSDF_PRINCIPLED');w.P=w.b.inputs
    if w.P['Base Color'].links:c=w.mix(1.,w.P['Base Color'].links[0].from_socket,(.50,.45,.37),'MULTIPLY');c=w.mix(w.ns(60,6,lo=.50,hi=.72,b=.5),c,(.12,.07,.03));w.l(c,w.P['Base Color'])
co=M('杯里的咖啡',(.028,.010,.004),.05,IOR=1.33);wv=co.n('TexWave',Scale=26,Distortion=2);wv.name='波';wv.wave_type='RINGS';wv.rings_direction='Z';tc=co.n('TexCoord');co.l(tc.outputs['Object'],wv.inputs[0]);co.bump(wv.outputs[1],.10,.0006);co.N.active=None
lathe('咖啡面',[(0,.0),(.033,.0),(.0350,.0006)],co,48,loc=(.447,.672,.054))
place('croissant',.815,.715,.6,.0125,s=.8)

place('pliers',.405,.560,-.5,rx=0);None;None;place('flathead_screwdriver',.415,.262,1.15,rx=pi/2)
None;place('medical_tape',.030,.285,.3);place('office_notepads',1.02,.535,.3,.0135,keys=None) if False else None;place('lightbulb_01',.735,.200,.6,rx=pi/2+.2);None
None;place('small_oil_can_01',1.04,.805,0);place('digital_wrist_watch',.915,.262,-.95)
[place('stationery_supplies',x,y,rz,z,keys=[k],raw=True) for k,x,y,rz,z in(('pen_red',1.085,.312,.22,0),('pencil_used',.830,.120,-.25,0),('pen_blue',.735,.243,-.10,0),('eraser',.955,.250,.5,0),('pencil_new_a',1.150,.180,-.25,0),('pencil_old',.640,.150,.7,0),('pen_fancy',.560,.170,-.3,0))];place('stationery_supplies',1.180,.600,0,keys=['pencilcup'])
BD=place('wooden_cutting_board',1.400,.775,.05)
from mathutils.bvhtree import BVHTree
bpy.context.view_layer.update();BB=BVHTree.FromPolygons([BD[0].matrix_world@v.co for v in BD[0].data.vertices],[tuple(p.vertices) for p in BD[0].data.polygons]);ZB=BB.ray_cast(Vector((1.40,.775,1)),Vector((0,0,-1)))[0].z;print('材料 砧板面',round(ZB,4))
place('food_ginger_01',1.265,.745,.8,ZB,rx=pi/2,s=.27);place('yellow_onion',1.350,.755,0,ZB,rx=.3);place('yellow_onion',1.415,.705,2,ZB,rx=1.4,ry=.5,s=.9);place('sweet_potato',1.310,.850,.3,ZB,rx=pi/2,s=1.4);place('lemon',1.300,.600,.7,rx=1.3,s=.95);place('food_lime_01',1.222,.865,1.7,ZB,rx=1.1);place('food_apple_01',.316,.655,.3,rx=.15);None
place('bananas',1.540,.775,.7,ZB+.0022,keys=['bunch']);place('modified_thermos',.625,.805,.9);place('jug_01',.030,.720,.8);place('alarm_clock_01',.045,.560,.45);None;place('wooden_spoon',1.500,.250,.5);place('pocket_watch',1.110,.255,1.9,rx=-pi/2)
place('magnifying_glass_01',1.290,.205,.6,.0,rx=pi/2)

ch=bring('painted_wooden_chair_01')[0];ch.location=(.30,.735,FL);ch.rotation_euler=(0,0,.10);ch.name='椅子'
ny=M('羽绒服尼龙',(.0045,.005,.0075),.46,Sheen_Weight=.05);ny.bump(ny.ns(38,6,lo=.3,hi=.7),.55,.006);ny.bump(ny.ns(150,4),.25,.0015)
def body(u,v):
    s=(v-.5)*1.05+.05*(u-.5);rr=.022;x=(u-.5)*.40;q=abs(math.sin((s+.02)*pi/.066+.22*nz(u*5,s*3)))**.42;edge=max(0,1-abs(2*u-1)**5)
    bulge=(.022*q*(.8+.35*nz(u*7,s*9,4)))*edge+.006*nz(u*22,s*26,5)*edge
    sag=.030*nz(u*2.6,s*2,1)-.055*max(0,.35-u)-.020*(2*u-1)**2
    if abs(s)<rr*pi/2:a=s/rr;y=math.sin(a)*(rr+bulge);z=math.cos(a)*(rr+bulge)-rr
    else:d=abs(s)-rr*pi/2;y=math.copysign(rr+bulge+.05*d+.012*nz(u*6,d*8,7),s);z=-rr-d
    return(.012*nz(s*8,u*3,2),y-(v-.5)*1.0,z+sag)
jk=sheet('羽绒服身',.40,1.0,130,300,body,ny,loc=(.335,1.005,.226),rot=(0,0,.10))
lathe('拉链头',[(0,.0),(.004,.002),(.0035,.016),(0,.018)],steel,12,loc=(.200,.945,.10))
sl=cr([(.44,.985,.215),(.41,.935,.195),(.365,.880,.130),(.325,.815,.066),(.262,.768,.050),(.195,.752,.046)],50)
tube('羽绒服袖子',sl,lambda t,a:(.040-.006*t+.014*abs(math.sin(t*pi*8.5+.25*math.sin(a*2)))**.42+.006*nz(math.cos(a)*2,math.sin(a)*2,t*14)+.002*nz(math.cos(a)*7,math.sin(a)*7,t*50))*(1 if t<.985 else .55),ny,72,.74);tube('羽绒服袖口',cr([(.205,.753,.045),(.172,.749,.041),(.150,.748,.038)],6),lambda t,a:.033+.0012*math.cos(a*30)-.003*t,M('袖口罗纹',(.010,.010,.012),.85),60,.72)

wl=M('旧墙漆',rough=.55);t=wl.tex(T('white_plaster_02','Diffuse'),False,1.2,'Object');wl.l(wl.mix(1,t.outputs[0],(.60,.66,.50),'MULTIPLY'),wl.P['Base Color']);wl.bump(wl.ns(9,8),.4,.004)
YW=1.56;wx0,wx1,wz0,wz1=.42,1.36,.10,1.36
def wall(n,x0,x1,z0,z1):ob(n,[(x0,YW,z0),(x1,YW,z0),(x1,YW,z1),(x0,YW,z1)],[(0,1,2,3)],wl,smooth=False)
wall('墙左',-1.6,wx0,FL,1.9);wall('墙右',wx1,2.42,FL,1.9);wall('墙下',wx0,wx1,FL,wz0);wall('墙上',wx0,wx1,wz1,1.9)
ob('左墙',[(-1.6,-1.6,FL),(-1.6,YW,FL),(-1.6,YW,1.9),(-1.6,-1.6,1.9)],[(0,1,2,3)],wl);tl_=M('灶边瓷砖',rough=.25);t=tl_.tex(T('interior_tiles','Diffuse'),False,2.0);t.inputs[0].links;tl_.l(tl_.mix(1,t.outputs[0],(.86,.84,.74),'MULTIPLY'),tl_.P['Base Color']);n_=tl_.tex(T('interior_tiles','nor_gl'),True,2.0);nm=tl_.n('NormalMap');tl_.l(n_.outputs[0],nm.inputs['Color']);tl_.l(nm.outputs[0],tl_.P['Normal']);tl_.grime(8,.15,.5)
ob('右墙瓷砖',[(2.40,YW,FL),(2.40,-1.6,FL),(2.40,-1.6,1.9),(2.40,YW,1.9)],[(0,1,2,3)],tl_,[(0,0),(3.2,0),(3.2,2.7),(0,2.7)],False)
fl=M('地',(.16,.10,.07),.5);ob('地面',[(-1.6,-1.6,FL),(2.42,-1.6,FL),(2.42,YW,FL),(-1.6,YW,FL)],[(0,1,2,3)],fl);ob('天花',[(-1.6,-1.6,1.9),(-1.6,YW,1.9),(2.42,YW,1.9),(2.42,-1.6,1.9)],[(0,1,2,3)],M('天花漆',(.62,.60,.52),.8));ob('身后墙',[(-1.6,-1.6,FL),(-1.6,-1.6,1.9),(2.42,-1.6,1.9),(2.42,-1.6,FL)],[(0,1,2,3)],wl)
fr=M('窗框漆',(.62,.61,.55),.45);fr.grime(20,.3,.6);cx=(wx0+wx1)/2
for x in(wx0-.03,wx1+.03):box('窗套',.075,.03,wz1-wz0+.1,fr,.004,(x,YW-.012,wz0-.02))
box('窗台',wx1-wx0+.2,.13,.028,fr,.005,(cx,YW-.03,wz0-.028));box('窗楣',wx1-wx0+.16,.035,.08,fr,.004,(cx,YW-.014,wz1))
for x in(wx0+.02,wx1-.02):box('窗梃',.04,.05,wz1-wz0,fr,.003,(x,YW+.05,wz0))
for z in(wz0,.70,wz1-.045):box('窗横',wx1-wx0,.045,.045,fr,.003,(cx,YW+.05,z))
wg=M('窗玻璃',(1,1,1),.02);wg.b.inputs['Alpha'].default_value=.10;ob('窗玻璃',[(wx0,YW+.05,wz0),(wx1,YW+.05,wz0),(wx1,YW+.05,wz1),(wx0,YW+.05,wz1)],[(0,1,2,3)],wg)
snow=M('雪',(.86,.90,.96),.8);sheet('窗外台上的雪',wx1-wx0,.12,40,8,lambda a,b:(0,0,.034*math.sin(min(1,b*1.4)*pi*.5)*(.8+.4*nz(a*7,b*2))),snow,loc=(cx,YW+.15,wz0-.01))
os_=M('对街楼',rough=1);t=os_.tex(G('outside.jpg'));em=os_.n('Emission');em.inputs[1].default_value=.20;em.name='对街亮度';os_.l(os_.mix(1,t.outputs[0],(.78,.95,1.35),'MULTIPLY'),em.inputs[0]);os_.l(em.outputs[0],os_.out.inputs[0])
ob('对街楼',[(-9,15,-6),(12,15,-6),(12,15,7.2),(-9,15,7.2)],[(0,1,2,3)],os_,[(0,0),(1,0),(1,1),(0,1)],False);sk_=M('天');em=sk_.n('Emission');em.inputs[0].default_value=(.42,.56,.80,1);em.inputs[1].default_value=.26;em.name='天亮度';sk_.l(em.outputs[0],sk_.out.inputs[0]);ob('天',[(-30,24,-6),(34,24,-6),(34,24,24),(-30,24,24)],[(0,1,2,3)],sk_,None,False)
fk=M('雪花',(.9,.94,1),.7);fk.P['Emission Color'].default_value=(.7,.82,1,1);fk.P['Emission Strength'].default_value=.12
for k,(n,y0,y1,sz) in enumerate((('近',1.9,3.2,.0028),('中',3.2,6,.0042),('远',6,11,.006))):
    v=[];f=[];nn=(900,1500,1700)[k];sp=.2+.16*y1
    for i in range(nn):
        y=R.uniform(y0,y1);x=cx+R.uniform(-1,1)*(.6+.75*(y-1.0));z=R.uniform(-2.2,30);s=sz*R.uniform(.6,1.3);b=len(v);q=Euler((R.random()*6,R.random()*6,0)).to_matrix()
        v+=[Vector((x,y,z))+q@Vector(p)*s for p in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))];f+=[(b+a,b+c,b+d) for a,c,d in((0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5))]
    ob('雪_'+n,v,f,fk,smooth=False)
ln=M('窗帘布',(.72,.68,.58),.9);t=ln.tex(T('rough_linen','Diffuse'),False,(5,9,1));ln.l(ln.mix(1,t.outputs[0],(1.0,.93,.80),'MULTIPLY'),ln.P['Base Color']);tr=ln.n('BsdfTranslucent');tr.inputs[0].default_value=(.74,.68,.56,1);x=ln.n('MixShader');x.inputs[0].default_value=.55;ln.l(ln.b.outputs[0],x.inputs[1]);ln.l(tr.outputs[0],x.inputs[2]);ln.l(x.outputs[0],ln.out.inputs[0])
for n,x,wd,ph in(('左',.50,.30,0),('右',1.30,.26,2)):
    o=sheet('窗帘_'+n,wd,1.36,90,40,lambda a,b,ph=ph,wd=wd:(.012*math.sin(a*40+ph),(b-.5)*-1.36+.020*math.sin(a*34+ph+.5*math.sin(b*4))*(1.1-.4*b)+.007*nz(a*8,b*3,ph),(b-.5)*1.36),ln,loc=(x,YW-.075,.77))
    o.shape_key_add(name='Basis')
    for j,(fx,am) in enumerate(((5,.030),(8,.018))):
        k=o.shape_key_add(name=f'风{j}')
        for i,v in enumerate(o.data.vertices):d=max(0,(.68-v.co.z)/1.36);k.data[i].co=v.co+Vector((.35*am*d*math.sin(v.co.z*fx+j),-am*d**1.5*(1+.8*math.sin(v.co.x*18+j*2+v.co.z*fx)),0))
tube('帘杆',[(wx0-.14,YW-.075,1.455),(wx1+.14,YW-.075,1.455)],.007,steel,14)

vg=M('红玻璃',(.75,.03,.02),.08,Transmission_Weight=1,IOR=1.4);lathe('蜡烛玻璃',[(0,.002),(.028,.002),(.030,.006),(.030,.17),(.0285,.17),(.0285,.01),(0,.008)],vg,40,loc=(1.12,YW-.045,wz0));wx=M('蜡',(.85,.16,.08),.5,Subsurface_Weight=.4);wx.P['Emission Color'].default_value=(1,.22,.05,1);wx.P['Emission Strength'].default_value=.6;lathe('蜡',[(0,.10),(.027,.098),(.028,.008)],wx,32,loc=(1.12,YW-.045,wz0))
fm=M('烛火');em=fm.n('Emission');em.inputs[0].default_value=(1,.50,.14,1);em.inputs[1].default_value=9;fm.l(em.outputs[0],fm.out.inputs[0]);lathe('烛火',[(0,0),(.0035,.004),(.0045,.010),(.002,.021),(0,.028)],fm,16,loc=(1.12,YW-.045,wz0+.106))
pt=M('陶盆',(.34,.13,.06),.8);lathe('花盆',[(0,.0),(.034,0),(.045,.075),(.049,.075),(.049,.088),(.044,.088),(.042,.07),(0,.07)],pt,36,loc=(.66,YW-.045,wz0));lf=M('叶子',(.06,.16,.045),.5)
for i in range(38):
    a=R.random()*6.28;l=R.uniform(.07,.17);b=R.uniform(.02,.09);P=[Vector((.66+math.cos(a)*(.012+b*t*t),YW-.045+math.sin(a)*(.012+b*t*t)*.8,wz0+.07+l*t-.06*b/.09*t**3)) for t in(0,.25,.5,.75,1)];tube('叶',P,lambda t,_:.0045*math.sin(min(1,t*1.1+.12)*pi)+.0003,lf,6,.18)

cal=box('挂历',.24,.004,.33,M('挂历纸',(.75,.73,.66),.8),0,(-.12,YW-.006,.36));box('挂历图',.21,.002,.15,M('挂历图',(.10,.26,.34),.6),0,(-.12,YW-.010,.52))
for r in range(5):
    for c_ in range(7):box('日',.016,.001,.013,M('日',(.25,.25,.27),.8) if not D.materials.get('日') else D.materials['日'],0,(-.21+c_*.03,YW-.0095,.48-r*.024-.02))

rt=Matrix.Translation((2.03,.74,FL))@Matrix.Rotation(-pi/2,4,'Z')
for o in bring('electric_stove'):
    if o.name.startswith('hinge'):D.objects.remove(o);continue
    o.data.transform(o.matrix_basis);o.matrix_basis=rt
for m_ in {s_.material for o in D.objects if o.type=='MESH' for s_ in o.material_slots if s_.material and 'electric_stove' in s_.material.name}:
    w=M.__new__(M);w.m=m_;w.nt=m_.node_tree;w.N=w.nt.nodes;w.b=next(x for x in w.N if x.type=='BSDF_PRINCIPLED');w.P=w.b.inputs
    if not w.P['Base Color'].links:continue
    def op(o_,*A):
        q=w.n('Math');q.operation=o_
        for i,v in enumerate(A):
            if hasattr(v,'is_output'):w.l(v,q.inputs[i])
            else:q.inputs[i].default_value=v
        return q.outputs[0]
    def rg(x,a,b,c=0.,d=1.):
        q=w.n('MapRange');q.interpolation_type='SMOOTHSTEP';w.l(x,q.inputs[0])
        for i,v in enumerate((a,b,c,d)):q.inputs[i+1].default_value=v
        return q.outputs[0]
    c=w.P['Base Color'].links[0].from_socket;bw=w.n('RGBToBW');w.l(c,bw.inputs[0]);en=rg(bw.outputs[0],.22,.50);c=w.mix(op('MULTIPLY',en,.55),c,(.70,.67,.60))
    ge=w.n('NewGeometry');sp=w.n('SeparateXYZ');w.l(ge.outputs['Position'],sp.inputs[0]);d=None
    for y_ in(.847,.788,.730,.671,.613,.5545):
        a=op('POWER',op('SUBTRACT',sp.outputs[1],y_),2.);z_=op('SUBTRACT',sp.outputs[2],.0265);z_=op('MULTIPLY',z_,op('ADD',.62,op('MULTIPLY',.45,op('GREATER_THAN',z_,0.))));q=op('SQRT',op('ADD',a,op('POWER',z_,2.)));d=q if d is None else op('MINIMUM',d,q)
    ring=op('MULTIPLY',op('MULTIPLY',rg(d,.040,.0225),op('LESS_THAN',sp.outputs[0],1.75)),w.ns(120,5,lo=.32,hi=.62,b=.80));c=w.mix(ring,c,(.085,.040,.012))
    drip=op('MULTIPLY',op('MULTIPLY',rg(w.ns(16,2,lo=0,hi=1),.60,.68),rg(sp.outputs[2],.012,-.03)),op('LESS_THAN',sp.outputs[0],1.75));c=w.mix(op('MULTIPLY',drip,.22),c,(.12,.06,.02))
    bv=w.n('Bevel',Radius=.0045);bv.samples=8;dt=w.n('VectorMath');dt.operation='DOT_PRODUCT';w.l(bv.outputs[0],dt.inputs[0]);w.l(ge.outputs['True Normal'],dt.inputs[1])
    e=op('MULTIPLY',rg(dt.outputs['Value'],.975,.90),en);ch=w.ns(62,4,lo=0,hi=1,rough=.6);chip=op('MULTIPLY',e,rg(ch,.535,.56));rim=op('MULTIPLY',e,rg(ch,.495,.54))
    c=w.mix(op('MULTIPLY',rim,.7),c,(.17,.065,.02));c=w.mix(chip,c,(.012,.010,.009));w.l(c,w.P['Base Color'])
    ro=w.P['Roughness'].links[0].from_socket if w.P['Roughness'].links else .5;sm=op('ADD',.085,op('MULTIPLY',w.ns(24,5,lo=.35,hi=.7),.10));v=op('ADD',op('MULTIPLY',ro,op('SUBTRACT',1.,en)),op('MULTIPLY',sm,en));v=op('ADD',v,op('MULTIPLY',ring,.22));v=op('ADD',v,op('MULTIPLY',chip,.5));w.l(v,w.P['Roughness']);w.P['Specular IOR Level'].default_value=.6
    b2=w.n('Bevel',Radius=.0022);b2.samples=6;w.l(b2.outputs[0],w.P['Normal']);w.bump(op('MULTIPLY',chip,-1.),.8,.0006);w.bump(w.ns(130,1,lo=.2,hi=.8),.05,.0003)
o=ob('缝影',[(1.612,-.10,-.006),(1.706,-.10,-.006),(1.706,1.0,-.006),(1.612,1.0,-.006)],[(0,1,2,3)],black);o.visible_camera=o.visible_glossy=False
ZS=FL+.859;MP=empty('摩卡壶',(1.885,.865,ZS-.004),(0,0,3.3));oct8=lambda a:1/math.cos(((a+pi/8)%(pi/4))-pi/8)*.965
lathe('壶下座',[(0,0),(.043,0),(.0445,.003),(.0435,.030),(.0375,.066),(.0372,.070)],alu,8*8,oct8,parent=MP);lathe('壶腰圈',[(.0372,.068),(.0395,.069),(.0395,.076),(.0360,.077)],alu,64,parent=MP);lathe('安全阀',[(0,.006),(.003,.006),(.004,.003),(.005,0)],M('铜',(.7,.42,.16),.3,1),12,loc=(.041,.0,.040),rot=(0,pi/2,0),parent=MP)
def spout(a):
    d=(a%(2*pi)-pi+pi)%(2*pi);d=min(d,2*pi-d);return oct8(a)
up=lathe('壶上身',[(.0350,.076),(.0335,.080),(.0395,.118),(.0440,.146),(.0450,.148),(.0440,.148),(.0385,.118),(.0320,.084),(0,.084)],alu,64,spout,parent=MP)
for v in up.data.vertices:
    a=math.atan2(v.co.y,v.co.x)
    if abs(a)<.55 and v.co.z>.108:k=(1-abs(a)/.55)**1.5*(v.co.z-.108)/.04;v.co.x+=.017*k;v.co.y*=1-.5*k
ML=empty('摩卡壶盖',(-.044,0,.1485),(0,0,0),MP);lathe('盖',[(.046,0),(.045,.003),(.022,.013),(.006,.017),(0,.0175)],alu,64,oct8,loc=(.044,0,0),parent=ML);lathe('盖钮',[(.003,0),(.005,.004),(.0085,.012),(.0075,.018),(0,.020)],black,24,loc=(.044,0,.016),parent=ML)
tube('壶把',cr([(-.0385,0,.118),(-.060,0,.127),(-.078,0,.120),(-.077,0,.090),(-.069,0,.052)],8),lambda t,a:.0075+.0012*math.sin(t*9),black,16,1.35,Vector((0,1,0)),parent=MP)
pan=lathe('灶上小锅',[(0,.004),(.082,.004),(.088,.010),(.089,.09),(.091,.091),(.091,.093),(.087,.092),(.086,.012),(0,.007)],M('搪瓷',(.045,.10,.20),.25).grime(20,.15,.4),64,loc=(2.15,.63,ZS-.002));tube('锅把',[(2.07,.59,ZS+.075),(1.99,.53,ZS+.085),(1.955,.505,ZS+.085)],.008,black,12,.6)

def steam(n,loc,w_,h_,col=(.86,.90,.95),dens=.5,sc=3.0,lean=(0,0),k=3,spread=1.0):
    m=M('汽_'+n);N=m.n;tc=N('TexCoord');sp=N('SeparateXYZ');m.l(tc.outputs['UV'],sp.inputs[0]);tm_=N('Value');tm_.name='走';dn=N('Value');dn.name='浓';dn.outputs[0].default_value=dens;tm_.outputs[0].default_value=0
    oi=N('ObjectInfo')
    def op(o,a,b=0.,c=None):
        x=N('Math');x.operation=o
        for i,v in enumerate((a,b,c)):
            if v is None:continue
            if hasattr(v,'is_output') :m.l(v,x.inputs[i])
            else:x.inputs[i].default_value=v
        return x.outputs[0]
    u,v=sp.outputs[0],sp.outputs[1];seed=op('MULTIPLY',oi.outputs['Random'],40.)
    c1=N('CombineXYZ');m.l(op('MULTIPLY',u,1.6),c1.inputs[0]);m.l(op('SUBTRACT',op('MULTIPLY',v,1.5),op('MULTIPLY',tm_.outputs[0],.42)),c1.inputs[1]);m.l(seed,c1.inputs[2]);n1=N('TexNoise',Scale=2.2,Detail=2);m.l(c1.outputs[0],n1.inputs['Vector'])
    warp=op('MULTIPLY',op('SUBTRACT',n1.outputs[0],.5),op('MULTIPLY',v,1.25))
    uu=op('ADD',u,warp);half=op('MULTIPLY_ADD',op('POWER',v,.75),.36*spread,.035);d=op('DIVIDE',op('ABSOLUTE',op('SUBTRACT',uu,.5)),half);body_=N('MapRange');body_.interpolation_type='SMOOTHERSTEP';m.l(d,body_.inputs[0])
    for i,q in enumerate((1.,.0,0,1)):body_.inputs[i+1].default_value=q
    c2=N('CombineXYZ');m.l(op('MULTIPLY',uu,sc),c2.inputs[0]);m.l(op('SUBTRACT',op('MULTIPLY',v,sc*h_/w_*.42),op('MULTIPLY',tm_.outputs[0],1.0)),c2.inputs[1]);m.l(op('MULTIPLY_ADD',tm_.outputs[0],.22,seed),c2.inputs[2]);n2=N('TexNoise',Scale=1,Detail=5,Roughness=.52,Distortion=.7);m.l(c2.outputs[0],n2.inputs['Vector']);w2=N('MapRange');w2.interpolation_type='SMOOTHSTEP';m.l(n2.outputs[0],w2.inputs[0])
    for i,q in enumerate((.36,.70,0,1)):w2.inputs[i+1].default_value=q
    fade=N('MapRange');fade.interpolation_type='SMOOTHSTEP';m.l(v,fade.inputs[0]);[setattr(fade.inputs[i+1],'default_value',q) for i,q in enumerate((1.,.35,0,1))];st_=N('MapRange');m.l(v,st_.inputs[0]);[setattr(st_.inputs[i+1],'default_value',q) for i,q in enumerate((0.,.05,0,1))]
    al=op('MULTIPLY',op('MULTIPLY',op('MULTIPLY',body_.outputs[0],w2.outputs[0]),op('MULTIPLY',fade.outputs[0],st_.outputs[0])),dn.outputs[0]);al=op('MINIMUM',al,1.)
    df=N('BsdfDiffuse');df.inputs[0].default_value=(*col,1);tr=N('BsdfTranslucent');tr.inputs[0].default_value=(*col,1);a=N('MixShader');a.inputs[0].default_value=.5;m.l(df.outputs[0],a.inputs[1]);m.l(tr.outputs[0],a.inputs[2]);tp_=N('BsdfTransparent');b=N('MixShader');m.l(al,b.inputs[0]);m.l(tp_.outputs[0],b.inputs[1]);em=N('Emission');em.inputs[0].default_value=(.62,.74,.95,1);em.inputs[1].default_value=.03;ad=N('AddShader');m.l(a.outputs[0],ad.inputs[0]);m.l(em.outputs[0],ad.inputs[1]);m.l(ad.outputs[0],b.inputs[2]);m.l(b.outputs[0],m.out.inputs[0])
    e=empty('汽_'+n,loc)
    for i in range(k):
        o=sheet(f'汽_{n}_{i}',w_,h_,6,16,lambda a,b,i=i:(lean[0]*b*b+.02*math.sin(b*4+i*2)*b*w_/.1,-(b-.5)*h_+lean[1]*b*b+.015*math.sin(b*3+i),b*h_),m,parent=e,rot=(0,0,(i-(k-1)/2)*.45));o.location.y=(i-1)*.008;o.visible_shadow=False
    return e
steam('摩卡',(1.835,.858,ZS+.150),.22,.46,dens=.85,lean=(-.10,-.05));steam('茶',(.447,.672,.060),.10,.20,dens=.42,sc=2.4,lean=(.015,0))

def skin(key,gam,tint,rough,streak=None,spots=.3,sc=1.,st=.35,dk=(.05,.025,.012),hi=None):
    for m_ in {q.material for o in D.objects if o.type=='MESH' and o.get('src')==key for q in o.material_slots if q.material}:
        if m_.get('皮') or not m_.node_tree:continue
        b=next((x for x in m_.node_tree.nodes if x.type=='BSDF_PRINCIPLED'),None)
        if not b or not b.inputs['Base Color'].links:continue
        m_['皮']=1;w=M.__new__(M);w.m=m_;w.nt=m_.node_tree;w.N=w.nt.nodes;w.b=b;w.P=b.inputs
        if hi:
            for x in w.N:
                if x.type=='TEX_IMAGE' and x.image:
                    for a_,n_ in(('_diff','diff'),('_nor','nor')):
                        if a_ in x.image.filepath:x.image=img(f'{DL}/{key}/2k_{key}_{n_}.jpg',n_=='nor')
        c=w.P['Base Color'].links[0].from_socket;g=w.n('Gamma');w.l(c,g.inputs[0]);g.inputs[1].default_value=gam;c=w.mix(1.,g.outputs[0],tint,'MULTIPLY')
        def ns(scale,vec,lo,hi_,det=4):
            t=w.n('TexCoord');mp=w.n('Mapping');mp.inputs['Scale'].default_value=vec;w.l(t.outputs['Object'],mp.inputs[0]);n=w.n('TexNoise',Scale=scale*sc,Detail=det,Roughness=.62,Distortion=.4);w.l(mp.outputs[0],n.inputs['Vector']);q=w.n('MapRange');q.interpolation_type='SMOOTHSTEP';w.l(n.outputs[0],q.inputs[0]);q.inputs[1].default_value=lo;q.inputs[2].default_value=hi_;return q.outputs[0]
        def mul(a,k):x=w.n('Math');x.operation='MULTIPLY';w.l(a,x.inputs[0]);x.inputs[1].default_value=k;return x.outputs[0]
        blot=ns(38,(1,1,1),.52,.70,6);c=w.mix(mul(blot,spots),c,dk);c=w.mix(mul(ns(260,(1,1,1),.66,.72,2),.55),c,dk)
        if streak:l_=ns(210,streak,.40,.62,3);c=w.mix(mul(l_,.42),c,dk);w.bump(l_,st,.0005)
        w.l(c,w.P['Base Color']);w.bump(ns(520,(1,1,1),.3,.7,4),st,.0003)
        for a_ in('Subsurface Weight','Coat Weight','Sheen Weight'):
            if not w.P[a_].links:w.P[a_].default_value=0
        w.P['Specular IOR Level'].default_value=.28
        for l in list(w.P['Roughness'].links):w.nt.links.remove(l)
        w.l(w.ns(70*sc,5,lo=.35,hi=.68,a=rough-.10,b=min(.95,rough+.14)),w.P['Roughness'])
skin('croissant',1.75,(1.05,.86,.62),.56,(1,.12,1),.45,1.,.55,(.085,.026,.007),True);skin('yellow_onion',1.25,(.95,.86,.72),.60,(1,1,.06),.40,.8,.40,(.10,.045,.018),True)
skin('sweet_potato',1.1,(.92,.86,.80),.74,None,.5,.8,.5);skin('lemon',1.1,(.95,.90,.75),.60,None,.28,1.2,.5,(.16,.085,.02));skin('food_lime_01',1.1,(.9,.9,.8),.60,None,.3,1.2,.5);skin('food_apple_01',1.15,(.92,.85,.8),.52,(1,1,.10),.28,1.,.22,(.10,.045,.02));skin('food_ginger_01',1.1,(.92,.88,.8),.80,None,.4,1.,.5);skin('bananas',1.08,(.95,.92,.85),.60,None,.32,1.,.25,(.075,.035,.012))

def light(n,t,loc,e,col,**k):
    l=D.lights.new(n,t);l.energy=e;l.color=col
    for a,v in k.items():setattr(l,a,v)
    o=D.objects.new(n,l);COL.objects.link(o);o.location=loc;return o
o=light('窗光','AREA',(cx,YW+.0,.74),2.0,(.40,.60,1.0),shape='RECTANGLE',size=.9,size_y=1.2);o.rotation_euler=(-pi/2+.30,0,0);o.visible_camera=False
LAMP=place('desk_lamp_arm_01',.81,.865,2.6,0,s=.58,name='台灯')
bpy.context.view_layer.update();hd=[o for o in LAMP if 'lamp-head' in o.name];pv=next(o for o in LAMP if 'top-pivot' in o.name);pc=sum((pv.matrix_world@Vector(b) for b in pv.bound_box),Vector())/8
for o in hd:o.matrix_world=Matrix.Translation(pc)@Matrix.Rotation(math.radians(-54),4,'X')@Matrix.Translation(-pc)@o.matrix_world
bpy.context.view_layer.update();h_=next(o for o in hd if 'button' not in o.name);B_=sorted([h_.matrix_world@Vector(b) for b in h_.bound_box],key=lambda v:v.z);mo=sum(B_[:4],Vector())/4;ba=sum(B_[4:],Vector())/4;print('台灯头',pc,mo,ba)
o=light('台灯光','AREA',mo.lerp(ba,-.05),4.2,(1,.60,.26),shape='DISK',size=.12);o.rotation_euler=(Vector((.92,.34,0))-o.location).to_track_quat('-Z','Y').to_euler();o.visible_camera=False
o=light('台灯罩里','POINT',mo.lerp(ba,.35),.12,(1,.60,.26),shadow_soft_size=.02)
o=light('烛光','POINT',(1.12,YW-.045,wz0+.125),.05,(1,.45,.12),shadow_soft_size=.006)
o=light('屋里反光','AREA',(.8,-1.2,1.2),.03,(.86,.86,.95),shape='RECTANGLE',size=2.4,size_y=1.2);o.rotation_euler=(math.radians(55),0,0);o.visible_camera=False
wd=D.worlds.new('厨房');S.world=wd;wd.use_nodes=True;wd.node_tree.nodes['Background'].inputs[0].default_value=(.30,.38,.52,1);wd.node_tree.nodes['Background'].inputs[1].default_value=.008
bpy.context.preferences.filepaths.save_version=0;S.render.engine='CYCLES';S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast';S.view_settings.exposure=0
import tempfile
KL=[]
for o in list(D.objects):
    top=o
    while top.parent:top=top.parent
    if o.name.startswith(('作业_','杂志页','房租单')) or (top.name=='咖啡罐' and o is not top and not o.name.startswith('盐罐')):KL.append(o)
for o in KL:D.objects.remove(o)
BIG=('retro_multimeter','garden_gloves','desk_lamp','wood_table','homework','magazine','rent','can.jpg','pliers','compbook','cutting_board','stationery','tea_set','magnifying','alarm_clock','cabin','2k_','adjustable','pill','magazine_a','ink_')
tmp=tempfile.mkdtemp();bpy.ops.outliner.orphans_purge(do_recursive=True)
for im in list(D.images):
    if im.source!='FILE' or not im.users:continue
    w_,h_=im.size[:]
    if not w_:continue
    lim=4096 if 'wood_table' in im.filepath or '4k_multimeter' in im.filepath else 2048 if any(k in im.filepath for k in BIG) else 1024
    fp=bpy.path.abspath(im.filepath);ex=im.is_float or (os.path.exists(fp) and os.path.getsize(fp)>5e5 and 'magazine' not in fp)
    if max(w_,h_)<=lim and not ex:continue
    if max(w_,h_)>lim:im.scale(max(1,w_*lim//max(w_,h_)),max(1,h_*lim//max(w_,h_)))
    q=os.path.join(tmp,f'{len(os.listdir(tmp)):03d}.jpg');cs=im.colorspace_settings.name;im.file_format='JPEG';im.filepath_raw=q;im.save(filepath=q,quality=80 if w_>3000 else 84);k=D.images.load(q);k.colorspace_settings.name=cs if cs in('sRGB',) else 'Non-Color';im.user_remap(k)
print('材料',len(D.materials),'物体',len(D.objects));bpy.ops.outliner.orphans_purge(do_recursive=True);bpy.ops.file.pack_all();bpy.ops.outliner.orphans_purge(do_recursive=True);bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True);print('存了',OUT,round(os.path.getsize(OUT)/1e6,1),'MB')
L=[(i.packed_file.size if i.packed_file else 0,i.name,tuple(i.size),i.users) for i in D.images];L.sort(reverse=True);print('材料 图总',round(sum(x[0] for x in L)/1e6,1),len(L),[(round(x[0]/1e6,2),*x[1:]) for x in L[:24]]);print('材料 网',sorted(((len(m.vertices),m.name) for m in D.meshes),reverse=True)[:14])
