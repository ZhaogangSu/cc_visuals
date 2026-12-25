
import bpy,sys,os,math
import numpy as np
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'));sys.path.insert(0,os.path.join(ROOT,'lib'))
import s12kit as K,s12liquid as W,s12mess as MS
from mathutils import Vector,Matrix,Euler
N=480;S=K.start(N,exposure=.25);O=bpy.data.objects;R=np.random.default_rng(1203);bpy.context.view_layer.update()
STOP,FALL,PICK=112,134,200
SHUT,BOLT=246,255

for n in('铁柱.001','柱帽.001','柱脚.001'):O[n].hide_render=True
K.look(N)
def lamp(name,kind,at,look,energy,color,**k):
    l=bpy.data.lights.new(name,kind);l.energy=energy;l.color=color
    for a,b in k.items():setattr(l,a,b)
    o=O.new(name,l);S.collection.objects.link(o);o.location=at;o.rotation_euler=(Vector(look)-Vector(at)).to_track_quat('-Z','Y').to_euler();return o
cold=lamp('门外冷光','AREA',(2.05,-.55,1.98),(1.85,2.2,0),95,(.62,.80,1),shape='RECTANGLE',size=.8,size_y=.35);K.key(cold.data,'energy',[(1,95),(SHUT-22,95),(SHUT,0)],'LINEAR')
lamp('门口旧灯','SPOT',(2.35,2.1,2.3),(1.75,.7,.5),46,(.90,1,.90),spot_size=1.9,spot_blend=.8,shadow_soft_size=.12)

r=math.radians;K.key(O['钢板门_转轴'],'rotation_euler',[(1,0),(8,0),(13,r(-5)),(36,r(-76)),(44,r(-81)),(54,r(-77)),(130,r(-74)),(SHUT-25,r(-73)),(SHUT-2,r(-3)),(SHUT,0),(SHUT+3,r(-1.2)),(SHUT+6,0)],index=2)
for n in('插销','插销把','插销.001','插销把.001'):o=O[n];x=o.location.x;K.key(o,'location',[(1,x+.15),(BOLT-4,x+.15),(BOLT,x-.004),(BOLT+3,x)],'LINEAR',0)

m=O['地面'].data.materials[0];t=m.node_tree;b=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED');m['done']=1
def through(sock,node,i,o):
    if sock.is_linked:t.links.new(sock.links[0].from_socket,node.inputs[i])
    else:node.inputs[i].default_value=sock.default_value
    t.links.new(node.outputs[o],sock)
q=t.nodes.new('ShaderNodeMapRange');q.inputs[3].default_value,q.inputs[4].default_value=.72,1.;through(b.inputs['Roughness'],q,0,0)
q=t.nodes.new('ShaderNodeBrightContrast');q.inputs['Brightness'].default_value=.03;through(b.inputs['Base Color'],q,0,0)
for n in('Coat Weight',):b.inputs[n].default_value=0
b.inputs['Specular IOR Level'].default_value=.2

STUFF=[o for c in('09_菜筐里的钱','10_大白菜','11_白菜筐_压箱子的两筐') for o in bpy.data.collections[c].objects]
def inside(x0,x1,y0,y1,z0=-.1,z1=.6):
    return [o for o in STUFF if o.parent is None and x0<o.matrix_world.translation.x<x1 and y0<o.matrix_world.translation.y<y1 and z0<o.matrix_world.translation.z<z1]
near=inside(1.0,1.6,1.29,1.81)
for o in inside(1.66,2.18,3.45,4.05):o.location+=Vector((-.47,-.45,0))

for o in near:
    K.key(o,'delta_location',[(STOP+5,0),(STOP+7,-.013),(STOP+11,.005),(STOP+15,-.002),(STOP+19,0)],index=0)

bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();me=bpy.data.meshes
for o in O:
    if o.name.startswith(('搭着的','落着的')) and (o.matrix_world.translation.xy-Vector((1.30,1.55))).length<.42:o.hide_render=o.hide_viewport=True
def under(x,y):
    h=max(q[1].z if q[0] else .25 for q in(S.ray_cast(dg,Vector((x+a,y+b,.75)),Vector((0,0,-1)),distance=.7) for a in(-.05,0,.05) for b in(-.02,.02)));return h
X,Y=1.46,1.69;top=min(max(.255,under(X,Y)),.36)+.001;print('筐沿那捆钱的高度',round(top,3))
PAPER=K.mat('扎钞纸_白',(.80,.76,.64),.8)
def pack(name):
    o=O.new(name,me.get('菜筐_钱捆2') or O['钱捆2.109'].data);S.collection.objects.link(o);o.rotation_mode='XYZ'
    st=me.get('菜筐_扎钞纸2')
    if st:st=st.copy();st.materials.append(PAPER);p=O.new(name+'_纸条',st);S.collection.objects.link(p);p.parent=o
    return o
def show(o,keys):
    for q in(o,*o.children):K.vis(q,keys)
b=pack('那捆钱');a=FALL;LIE=(1.70,2.17,.001)
K.key(b,'location',[(1,(X,Y,top)),(STOP+6,(X,Y,top)),(STOP+8,(X+.015,Y+.01,top+.010)),(STOP+12,(X+.035,Y+.02,top)),(a-6,(X+.05,Y+.045,top)),(a-2,(X+.065,Y+.085,top-.012)),(a,(X+.08,Y+.115,top-.040)),(a+2,(X+.10,Y+.145,top-.088)),(a+4,(X+.12,Y+.175,top-.152)),(a+6,(X+.14,Y+.205,.045)),(a+7,(X+.15,Y+.22,.034)),(a+10,(X+.18,Y+.29,.075)),(a+14,(X+.21,Y+.38,.034)),(a+17,(X+.225,Y+.43,.048)),(a+20,(X+.235,Y+.465,.016)),(a+25,LIE)],'LINEAR')
K.key(b,'rotation_euler',[(1,(0,0,.10)),(STOP+6,(0,0,.10)),(STOP+8,(.06,.08,.10)),(STOP+12,(-.03,0,.16)),(a-6,(-.10,0,.18)),(a-2,(-.32,.03,.20)),(a,(-.62,.05,.22)),(a+2,(-1.05,.08,.25)),(a+4,(-1.6,.10,.28)),(a+7,(-2.4,.10,.32)),(a+10,(-3.3,.05,.38)),(a+14,(-4.6,0,.48)),(a+17,(-5.5,0,.55)),(a+20,(-6.1,0,.60)),(a+25,(-6.2832,0,.64))],'LINEAR')
show(b,[(1,True),(PICK,False)])

q=np.random.default_rng(31)
for i in range(7):
    o=O.new(f'散开的钱{i}',me.get(f'菜筐_散张{i%5}') or O[f'散张{i%5}'].data);S.collection.objects.link(o);f=a-3+i*3;z=q.uniform(0,6.3);A=Vector((X+q.uniform(-.12,.10),Y+.05,top+.012+.004*i));e=Vector((1.55+q.uniform(-.16,.30),2.02+q.uniform(-.05,.36),.002+i*.0011));g=int(q.integers(20,30));sw=q.uniform(-.09,.09)
    K.vis(o,[(1,False),(a-12,True),(PICK,False)]);ks=[(a-12,A),(f,A)]+[(f+round(g*u),A.lerp(e,u**.8)+Vector((sw*math.sin(u*6.3),0,(A.z-e.z)*(u**.8-u**1.7)+.0))) for u in(.2,.4,.6,.8,1)];K.key(o,'location',ks)
    K.key(o,'rotation_euler',[(a-12,(0,0,z)),(f,(0,0,z)),(f+round(g*.25),(q.normal(0,.5),q.normal(0,.5),z+.3)),(f+round(g*.6),(q.normal(0,.45),q.normal(0,.45),z+.7)),(f+g,(0,0,z+.9))])
O['地上那捆钱_他捡起来的'].hide_render=O['地上那捆钱_他捡起来的'].hide_viewport=True
neat=pack('那捆钱_放回去');neat.location=(X-.01,Y+.005,top);neat.rotation_euler=(0,0,.02);show(neat,[(1,False),(PICK,True)])

def walk(path,step,side0,off=.085):
    """render script"""
    P=np.array(path,float)
    for _ in range(3):
        Q=[P[0]]
        for a,b_ in zip(P[:-1],P[1:]):Q+=[a*.75+b_*.25,a*.25+b_*.75]
        P=np.array(Q+[P[-1]])
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];n=max(1,round(d[-1]/step));out=[];s=side0
    for i in range(n+1):
        q=d[-1]*i/n;p=np.array([np.interp(q,d,P[:,k]) for k in(0,1)]);e=np.array([np.interp(min(q+.12,d[-1]),d,P[:,k])-np.interp(max(q-.12,0),d,P[:,k]) for k in(0,1)]);e/=np.linalg.norm(e)
        k=1 if s=='R' else -1;x,y=p+k*off*np.array([e[1],-e[0]]);out.append((x,y,-math.degrees(math.atan2(e[0],e[1]))-k*6+R.normal(0,2),s));s='L' if s=='R' else 'R'
    return out
def beside(st,yaw=0,off=.17):
    x,y,a,s=st;k=1 if s=='L' else -1;t=math.radians(yaw);return (x+k*off*math.cos(t),y+k*off*math.sin(t),yaw+(-6 if k>0 else 6),'R' if s=='L' else 'L')

h1=walk([(1.98,.36),(1.98,1.2),(2.10,2.08)],.56,'R');h1.append(beside(h1[-1],4));f1=[42+15*i for i in range(len(h1))]
hb=[(2.03,1.98,118,'R'),(1.95,2.20,96,'L')];fb=[160,173]
h2=walk([(1.90,2.46),(1.50,2.74),(1.02,3.22),(.68,4.15),(.60,4.9),(.58,6.0),(.50,7.2),(.10,8.2),(-.32,8.80)],.62,'L');h2.append(beside(h2[-1],0));f2=[round(210+12.8*i) for i in range(len(h2))]

r1=walk([(2.06,.40),(2.02,1.0),(1.90,1.52)],.42,'L');n=len(r1);fr1=[round(v) for v in np.linspace(70,STOP,n)]
turn=[(1.84,1.52,68,'L'),(1.80,1.73,80,'R')];ft=[STOP+9,STOP+16]
r2=walk([(1.86,2.05),(1.62,2.55),(1.16,3.10),(.86,3.95),(.80,4.8),(.78,6.0),(.70,7.4),(.72,8.82)],.55,'L');r2.append(beside(r2[-1],0))
fr2=[];f=219
for s in r2:fr2.append(round(f));f+=12.6 if s[3]=='R' else 8.6
print('他',len(h2),f2[-1],'Richie',n,len(r2),fr2[-1])
HE=(h1+hb+h2,f1+fb+f2);RI=(r1+turn+r2,fr1+ft+fr2)
WETS=[]
_h=bpy.data.images.get('壳_floor_h')
if _h:w_,h_=_h.size;_a=np.empty(w_*h_*4,'f4');_h.pixels.foreach_get(_a);_a=_a.reshape(h_,w_,4)[...,0]
def floor_z(x,y):
    if not _h:return 0.
    p=(x+4.2)/8.4*w_-.5;q=(y+3.2)/16.4*h_-.5;c=int(min(max(p,0),w_-2));r_=int(min(max(q,0),h_-2));t=min(max(p-c,0),1);s_=min(max(q-r_,0),1)
    return ((_a[r_,c]*(1-t)+_a[r_,c+1]*t)*(1-s_)+(_a[r_+1,c]*(1-t)+_a[r_+1,c+1]*t)*s_-1)*.0075
def lay(o,up):
    """render script"""
    a=o.rotation_euler.z;c,s_=math.cos(a),math.sin(a);o.location.z=0
    for v in o.data.vertices:v.co.z=floor_z(o.location.x+c*v.co.x-s_*v.co.y,o.location.y+s_*v.co.x+c*v.co.y)+up
def soles(steps,fr,L,who):
    """render script"""
    T_=[0,.05,.14,.28,.42,.56,.70,.83,.93,1];W_=[0,.075,.108,.102,.078,.095,.132,.130,.085,0]
    for i,((x,y,a,s),f) in enumerate(zip(steps,fr)):
        k=1 if s=='R' else -1;hw=lambda t:np.interp(t,T_,W_)*L;cx=lambda t:-k*.030*L*math.sin(math.pi*t*1.1);vs=[];fs=[];ts=np.linspace(0,1,34)
        ol=[(cx(t)+u*max(hw(t)*1.06,.004),(t-.5)*L*1.03,0) for t in ts for u in np.linspace(-1,1,9)]
        film=K.mesh(f'{who}_膜{i}',ol,[(9*j+q,9*j+q+1,9*j+q+10,9*j+q+9) for j in range(33) for q in range(8)],FILM)
        t=.03
        while t<.97:
            q=.034;narrow=.5 if .34<t<.50 else .93
            if not .405<t<.44:
                n0=len(vs);m_=7
                for j in range(m_):
                    u=j/(m_-1)*2-1;bend=.018*L*abs(u)*(1 if t<.4 else -1)
                    for tt in(t,t+q):vs.append((cx(tt)+u*hw(min(max(tt,.02),.98))*narrow,(tt-.5)*L+bend,.0012))
                fs+=[(n0+2*j,n0+2*j+2,n0+2*j+3,n0+2*j+1) for j in range(m_-1)]
            t+=.050
        lug=K.mesh(f'{who}_印{i}',vs,fs,LUG)
        for o,z in((film,.0010),(lug,.0016)):o.location=(x,y,0);o.rotation_euler.z=math.radians(a);lay(o,z+(i%5)*.0001);K.vis(o,[(1,False),(f,True)])
def wet(name,scale=40,lo=.38,hi=.62,al=.75):
    m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree;m['done']=1;p=t.nodes['Principled BSDF'].inputs;p['Base Color'].default_value=(.022,.022,.021,1);p['Roughness'].default_value=.05;p['Coat Weight'].default_value=.5
    tc=t.nodes.new('ShaderNodeNewGeometry');z=t.nodes.new('ShaderNodeTexNoise');z.inputs['Scale'].default_value=scale;z.inputs['Detail'].default_value=4;t.links.new(tc.outputs['Position'],z.inputs['Vector']);q=t.nodes.new('ShaderNodeMapRange')
    for i,v in enumerate((lo,hi,0,al)):q.inputs[i+1].default_value=v
    t.links.new(z.outputs[0],q.inputs[0]);t.links.new(q.outputs[0],p['Alpha']);return m
FILM=wet('水膜',26,.30,.46,.80);LUG=wet('鞋底花纹',70,.24,.36,1.)
soles(*HE,.31,'他');soles(*RI,.295,'Richie')
WET=wet('湿痕',30,.33,.47,.95);PUD=wet('化开的水',18,.30,.42,.75)

prev=None
for (x,y,a,s),f in zip(*RI):
    if s!='R':continue
    if prev and .3<math.hypot(x-prev[0],y-prev[1])<1.6:
        A=Vector((prev[0],prev[1],0));B=Vector((x,y,0));L=(B-A).length;u=(B-A)/L;A=A+u*.13;L-=.24;n=24;vs=[];fs=[];bow=R.normal(.022,.008)
        for i in range(n+1):
            q=i/n;w=(.024+.020*q)*(1+.18*math.sin(9*q+f))*(.25+.75*min(1,q*7));cx=bow*math.sin(math.pi*q)
            vs+=[(cx-w,L*q,0),(cx+w,L*q,0)]
            if i:fs.append((2*i-2,2*i-1,2*i+1,2*i))
        o=K.mesh(f'拖痕_{f}',vs,fs,WET);o.location=(A.x,A.y,.0018);o.rotation_euler.z=-math.atan2(u.x,u.y);lay(o,.0013);K.vis(o,[(1,False),(f-11,True)]);o.scale=(1,.02,1);K.key(o,'scale',[(f-11,(1,.02,1)),(f-1,(1,1,1))],'LINEAR')
    prev=(x,y)

SNOW=K.mat('雪沫',(.62,.66,.70),.35);SNOW['done']=1
def crumbs(n,sd,spread):
    q=np.random.default_rng(sd);vs=[];fs=[]
    for _ in range(n):
        c=q.normal(0,1,2)*spread;rr=.003+.009*q.random()**2.2;k=len(vs)
        base=[(c[0]+rr*q.uniform(.7,1.2)*math.cos(t),c[1]+rr*q.uniform(.7,1.2)*math.sin(t),0) for t in np.arange(6)*math.pi/3];mid=[(c[0]+(x-c[0])*.75,c[1]+(y-c[1])*.75,rr*q.uniform(.5,.9)) for x,y,_ in base]
        vs+=base+mid+[(c[0],c[1],rr*1.05)];fs+=[(k+i,k+(i+1)%6,k+6+(i+1)%6,k+6+i) for i in range(6)]+[(k+6+i,k+6+(i+1)%6,k+12) for i in range(6)]
    return vs,fs
j=0
for st,fr,cnt in((*HE,9),(*RI,7)):
    for (x,y,a,s),f in list(zip(st,fr))[:cnt]:
        j+=1;k=1 if s=='R' else -1;t=math.radians(a);ex=k*.075;px=x+ex*math.cos(t)-.02*math.sin(t);py=y+ex*math.sin(t)+R.uniform(-.09,.09)
        o=K.mesh(f'雪沫_{j}',*crumbs(3+(j*7)%5,j,(.022,.07)),SNOW,True);o.location=(px,py,.002);o.rotation_euler.z=t;K.vis(o,[(1,False),(f,True),(f+100,False)])
        K.key(o,'scale',[(f,(1,1,1)),(f+22,(.95,.95,.8)),(f+100,(.45,.45,.02))])
        vs=[(math.cos(q)*(.05+.012*math.sin(3*q+j)),math.sin(q)*(.085+.02*math.sin(2*q+j)),0) for q in np.arange(24)*math.pi/12];vs=[(x*g,y*g,0) for g in(1,.75,.5,.25,.02) for x,y,_ in vs];w=K.mesh(f'雪水_{j}',vs,[(24*g+i,24*g+(i+1)%24,24*g+24+(i+1)%24,24*g+24+i) for g in range(4) for i in range(24)],PUD);w.location=(px,py,0);w.rotation_euler.z=t;lay(w,.0006+j*.00001);K.vis(w,[(1,False),(f+12,True)]);K.key(w,'scale',[(f+12,(.1,.1,1)),(f+105,(1,1,1))])

q=np.random.default_rng(77)
for i in range(18):
    o=K.mesh(f'抖落{i}',*crumbs(1,300+i,(.001,.001)),SNOW,True);sc=q.uniform(.8,1.9);x0,y0=1.86+q.normal(0,.06),1.56+q.normal(0,.09);x1,y1=x0+q.normal(-.04,.07),y0+q.normal(.05,.09);f=STOP+int(q.integers(0,7));h=q.uniform(.06,.15);d=max(4,round(30*math.sqrt(2*h/9.8)))
    K.vis(o,[(1,False),(f,True),(f+95,False)]);K.key(o,'location',[(f,(x0,y0,h)),(f+d,(x1,y1,.003)),(f+d+2,(x1+.01,y1+.008,.016)),(f+d+5,(x1+.018,y1+.014,.003))],'LINEAR');K.key(o,'scale',[(f,(sc,)*3),(f+30,(sc,)*3),(f+95,(sc*.4,sc*.4,.05))])

def coldair():
    x0,x1,y0,y1,h=1.05,3.2,-.15,3.3,.34;v=[(x,y,z) for z in(.004,h) for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1))]
    m=bpy.data.materials.new('冷气');m.use_nodes=True;m['done']=1;t=m.node_tree;t.nodes.clear();A=t.nodes.new;L=t.links.new
    out=A('ShaderNodeOutputMaterial');vol=A('ShaderNodeVolumePrincipled');vol.inputs['Color'].default_value=(.93,.97,1,1);vol.inputs['Anisotropy'].default_value=.45;L(vol.outputs[0],out.inputs['Volume'])
    g=A('ShaderNodeNewGeometry');mp=A('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1.5,1.1,3.2);L(g.outputs['Position'],mp.inputs[0]);no=A('ShaderNodeTexNoise');no.noise_dimensions='4D';no.inputs['Scale'].default_value=1.9;no.inputs['Detail'].default_value=3.5;no.inputs['Distortion'].default_value=.9;L(mp.outputs[0],no.inputs['Vector'])
    s=A('ShaderNodeSeparateXYZ');L(g.outputs['Position'],s.inputs[0])
    def rng(src,*k):
        x=A('ShaderNodeMapRange');x.interpolation_type='SMOOTHSTEP'
        for i,q in enumerate(k):x.inputs[i+1].default_value=q
        L(src,x.inputs[0]);return x
    def mul(a,b_):
        x=A('ShaderNodeMath');x.operation='MULTIPLY';L(a,x.inputs[0])
        if isinstance(b_,(int,float)):x.inputs[1].default_value=b_
        else:L(b_,x.inputs[1])
        return x
    fy=A('ShaderNodeMath');fy.operation='SUBTRACT';L(s.outputs[1],fy.inputs[0])
    q=mul(mul(mul(rng(no.outputs[0],.44,.70,0,1).outputs[0],rng(s.outputs[2],0,h*.95,1,0).outputs[0]).outputs[0],rng(fy.outputs[0],-1.1,0,1,0).outputs[0]).outputs[0],rng(s.outputs[0],x0,x0+.5,0,1).outputs[0])
    q=mul(q.outputs[0],rng(s.outputs[0],x1-.6,x1,1,0).outputs[0]);amt=mul(q.outputs[0],5.);L(amt.outputs[0],vol.inputs['Density'])
    for f,z in((12,-.2),(40,1.2),(80,2.6),(130,3.6),(N,4.4)):fy.inputs[1].default_value=z;fy.inputs[1].keyframe_insert('default_value',frame=f)
    for f,z in((1,0),(12,0),(30,6.),(56,3.6),(85,1.5),(130,.8),(230,.4),(300,0),(N,0)):amt.inputs[1].default_value=z;amt.inputs[1].keyframe_insert('default_value',frame=f)
    for f,z in((1,0),(70,-1.7),(200,-3.4),(N,-5.5)):mp.inputs['Location'].default_value=(0,z,0);mp.inputs['Location'].keyframe_insert('default_value',frame=f)
    for f,z in((1,0),(N,5.)):no.inputs['W'].default_value=z;no.inputs['W'].keyframe_insert('default_value',frame=f)
    o=K.mesh('冷气',v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m);o.visible_shadow=False;return o
coldair()

K.T.speak('Richie','圣母啊。',en="Madonn'.",start=STOP+10,dur=48)
K.T.speak('翁老板','坐，请坐，坐。喝茶。很好的茶。',en='Sit, please, sit. Drink tea. Very good tea.',start=263,dur=94)
K.T.name_card('翁老板',start=358,end=479,title='翁老板　布鲁克林第八大道，地下钱庄的老板')

for n,f,dy,dr in(('凳子_客1',379,-.075,.06),('凳子_客2',393,-.07,-.07)):
    o=O[n];y=o.location.y;a=o.rotation_euler.z;K.key(o,'location',[(1,y+dy),(f,y+dy),(f+3,y+dy-.010),(f+9,y+.004),(f+13,y)],index=1);K.key(o,'rotation_euler',[(1,a+dr),(f,a+dr),(f+10,a)],index=2)

O['茶水'].hide_render=True
for i,n in enumerate(('茶杯_客2','盖碗_盖','公道杯','茶杯3','茶杯4','茶杯5')):K.tremble(O[n],N,.00035,seed=i+5)
W.surface('茶_他',Vector((-.27,9.93,.7645)),.0265,[(1,0)],frames=N,cup='茶杯_客1',buzz=0)
W.surface('茶_客2',Vector((.55,9.94,.7645)),.0265,[(1,-.013)],frames=N,cup='茶杯_客2',buzz=1,land=(-.004,.002))
getattr(MS,'dishes',lambda:print('盐碟花生碟还没有'))()
for i,(p,d) in enumerate((((-.27,9.93,.7645),1.1),((.55,9.94,.7645),.44),((.17,10.37,.815),.8),((.95,10.4,.95),1.3))):
    T=N/30;K.steam(f'热气{i}',p,h=.2,r=.026,density=15*d,frames=N,seed=i*3-T*.35);t=bpy.data.materials[f'热气{i}'].node_tree;bpy.data.materials[f'热气{i}']['done']=1
    for c in K.curves(t):
        if 'Mapping' in c.data_path and c.array_index==2:
            for k in c.keyframe_points:k.co[1]+=T*.09*.45

END=((-.95,8.35,1.02),(.10,10.35,1.10),32)
e=Vector(END[1])-Vector(END[0]);ey=math.degrees(math.atan2(e.x,e.y));ep=math.degrees(math.atan2(e.z,math.hypot(e.x,e.y)))

C=[(1,(1.98,2.42,.20),180,9,22,2.3),(45,(1.99,2.74,.27),181,1,22,2.0),(95,(1.97,3.10,.37),187,-8,25,1.45),(134,(1.92,3.00,.38),190,-9,28,1.30),(160,(1.90,3.16,.38),188,-9,27,1.25),(180,(1.78,3.74,.37),183,-6,25,1.7),(200,(1.36,4.00,.36),176,-4,25,2.3),(221,(.96,3.86,.37),166.5,-4,29,2.15),(240,(.80,4.45,.41),165.5,0,28,3.6),
   (262,(.60,5.45,.46),164,1,27,5.0),(288,(.40,6.45,.50),143,-7,25,2.4),(314,(.02,6.95,.54),100,-13,25,1.6),(340,(-.40,7.15,.58),55,-14,24,1.7),(366,(-.60,7.30,.61),20,-10,24,2.0),(395,(-.66,7.52,.68),17,-8,25,2.1),(435,(-.78,7.95,.86),21,-3.5,28,2.3),(N,END[0],ey,ep,END[2],e.length)]
F_=[c[0] for c in C];ff=np.arange(1,N+1.);sp=lambda g:K._spline(F_,[g(c) for c in C],ff)
P=sp(lambda c:c[1]);yw,pt,mm,fd=(sp(lambda c,i=i:[c[i]])[:,0] for i in(2,3,4,5))
def soft(v,sg=8.):
    """render script"""
    v=np.asarray(v,float);one=v.ndim==1;v=v[:,None] if one else v;m=int(sg*4);k=np.exp(-.5*(np.arange(-m,m+1)/sg)**2);k/=k.sum();a=np.arange(m,0,-1)[:,None];L_=v[0]-(v[1]-v[0])*a;R_=v[-1]+(v[-1]-v[-2])*a[::-1];x=np.r_[L_,v,R_];y=np.stack([np.convolve(x[:,j],k,'valid') for j in range(v.shape[1])],1);return y[:,0] if one else y
P,yw,pt,mm,fd=(soft(v) for v in(P,yw,pt,mm,fd));keys=[]
for i in range(N):
    a,b_=math.radians(yw[i]),math.radians(pt[i]);l=Vector(P[i])+float(fd[i])*Vector((math.sin(a)*math.cos(b_),math.cos(a)*math.cos(b_),math.sin(b_)));keys.append((i+1,tuple(P[i]),tuple(l),float(mm[i])))
cam=K.camera(N,keys,shake=.9,fstop=3.5,seed=12)
for f,v in((1,4.),(95,4.5),(180,4.5),(240,4.),(366,4.),(N,6.3)):cam.data.dof.aperture_fstop=v;cam.data.keyframe_insert('dof.aperture_fstop',frame=f)

g=K.camera(660,[(1,END[0],END[1],END[2]),(38,(-.35,8.75,1.02),(.42,10.1,.93),36)],shake=.55,fstop=6.3,seed=4,name='对头');S.frame_set(1);gp,gq=g.location.copy(),g.rotation_quaternion.copy();O.remove(g,do_unlink=True);S.camera=cam
S.frame_set(N);cp,cq=cam.location.copy(),cam.rotation_quaternion.copy();gq=gq if gq.dot(cq)>0 else -gq
dl=list(gp-cp)+list(Vector(gq)-Vector(cq))
for c in K.curves(cam):
    i=c.array_index+(0 if c.data_path=='location' else 3)
    for k in c.keyframe_points:
        f=k.co[0];w=min(1,max(0,(f-400)/80));k.co[1]+=dl[i]*w*w*(3-2*w)
K.done(cam)
