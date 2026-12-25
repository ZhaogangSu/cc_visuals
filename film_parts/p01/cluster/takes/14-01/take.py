"""render script"""
import bpy,sys,os,math,random
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(HERE,'..','..','lib'))
import s14 as Z,st139 as S,text3d as T,dress14 as DR,look
from mathutils import Vector,Matrix
O=bpy.data.objects;W=lambda *p:Vector(Z.car(*p));R=random.Random(1401);N=270;ON=165;STOP=236
cam=S.begin(N,1.3,35);S.state(place=14,toyota='撞后',yukon=True,foil='whole',rear=0,hearse=True,snow=True,amber=False);S.hide('育空_弹孔')
smooth=lambda u:(lambda t:t*t*(3-2*t))(max(0.,min(1.,u)))
bpy.context.view_layer.update()

IP=O['iPhone'];IM=IP.matrix_world.copy()
for o in O:
    if o.name.startswith('iPhone_屏_') or o.name.startswith('iPhone_字_'):o.hide_render=o.hide_viewport=True
def PH(x,y,n=0.,up=0.):return IM@Vector((x*.001,(y+up)*.001,.0005+n*.001))
def emi(name,col,s):
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();e=nt.nodes.new('ShaderNodeEmission');o=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(e.outputs[0],o.inputs[0]);e.inputs[0].default_value=(*col,1);e.inputs[1].default_value=s;return m
LAY=[0]
def flat(name,polys,m,layer,parent=IP):
    """render script"""
    V=[];F=[]
    for p in polys:b=len(V);V+=[(x*.001,y*.001,(.42+.012*layer)*.001) for x,y in p];F.append(tuple(range(b,b+len(p))))
    o=S.mesh('map_'+name,V,F,m,parent=parent);o.visible_shadow=False;return o
def ribbon(pts,w):
    out=[]
    for i in range(len(pts)-1):
        a,b=Vector(pts[i]),Vector(pts[i+1]);t=(b-a)
        if t.length<1e-6:continue
        t.normalize();q=Vector((-t.y,t.x))*w/2;e=t*w*.18;out.append([tuple(a-e-q),tuple(b+e-q),tuple(b+e+q),tuple(a-e+q)])
    return out
def rrect(x0,y0,x1,y1,r,k=6):
    c=[(x1-r,y1-r,0),(x0+r,y1-r,90),(x0+r,y0+r,180),(x1-r,y0+r,270)];return [(cx+r*math.cos(math.radians(a+90*i/k)),cy+r*math.sin(math.radians(a+90*i/k))) for cx,cy,a in c for i in range(k+1)]
disc=lambda x,y,r,k=32:[(x+r*math.cos(2*math.pi*i/k),y+r*math.sin(2*math.pi*i/k)) for i in range(k)]
def spline(P,k=10):
    Q=[Vector(p) for p in P];Q=[2*Q[0]-Q[1]]+Q+[2*Q[-1]-Q[-2]];o=[]
    for i in range(1,len(Q)-2):
        a,b,c,d=Q[i-1:i+3]
        for j in range(k):t=j/k;o.append(tuple(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3)))
    return o+[tuple(Q[-2])]

SHORE=spline([(-33.7,52),(-22,50),(-13,55),(-4,56),(2,63),(10,69),(14,80),(22,87),(26,98),(25,110),(21,120),(19,128),(24,133),(33.7,135)],6)
WATER=SHORE+[(33.7,12)]+[(24.7+9*math.cos(math.radians(a)),11.2+9*math.sin(math.radians(a))) for a in range(0,-91,-10)]+[(-24.7+9*math.cos(math.radians(a)),11.2+9*math.sin(math.radians(a))) for a in range(-90,-181,-10)]
def wet(x,y,g=0.):
    c=False;P=WATER;j=len(P)-1
    for i in range(len(P)):
        if (P[i][1]>y)!=(P[j][1]>y) and x<(P[j][0]-P[i][0])*(y-P[i][1])/(P[j][1]-P[i][1])+P[i][0]:c=not c
        j=i
    return c or (g>0 and min(math.hypot(x-a,y-b) for a,b in SHORE)<g)
ok=lambda x,y,g=.5:-33.6<x<33.6 and 40<y<147 and (abs(x)<24.7 or y<138.2 or math.hypot(abs(x)-24.7,y-138.2)<8.9) and not wet(x,y,g)
SCR=.72
scr=O['iPhone_屏_来电'].copy();scr.name='map_land';scr.data=scr.data.copy();bpy.context.scene.collection.objects.link(scr);scr.hide_render=scr.hide_viewport=False;scr.data.materials.clear();scr.data.materials.append(emi('map_land',(.034,.046,.074),SCR))
flat('water',[WATER],emi('map_water',(.006,.060,.135),SCR),1)
flat('shore',ribbon(SHORE,.35),emi('map_shore',(.03,.16,.28),SCR),2)

parks=[[(-30,112),(-20,116),(-18,126),(-28,128)],[(5,120),(12,117),(16,125),(10,131)],[(17,96),(21,94),(23,103),(20,108)]]
flat('parks',parks,emi('map_park',(.018,.082,.050),SCR),2)
B=[];ST=[];MJ=[]
def grid(ox,oy,ang,sx,sy,test,nx=16,ny=16):
    c,s=math.cos(ang),math.sin(ang);P=lambda a,b:(ox+a*c-b*s,oy+a*s+b*c)
    for i in range(-nx,nx):
        for j in range(-ny,ny):
            q=[(i*sx+.45,j*sy+.4),((i+1)*sx-.45,j*sy+.4),((i+1)*sx-.45,(j+1)*sy-.4),(i*sx+.45,(j+1)*sy-.4)]
            if all(ok(*P(*k),.7) and test(*P(*k)) for k in q):
                n=R.choice((2,3,4));w=(q[1][0]-q[0][0])/n
                for k in range(n):
                    for y0,y1 in((q[0][1],q[0][1]+(q[2][1]-q[0][1])*.44),(q[0][1]+(q[2][1]-q[0][1])*.56,q[2][1])):
                        if R.random()<.88:a=q[0][0]+k*w+.07;b=a+w-.14;d=R.uniform(0,.5);B.append([P(a,y0+d*.4),P(b,y0+d*.4),P(b,y1),P(a,y1)])
    for i in range(-nx,nx):
        for A,f in((ST,lambda t:P(i*sx,t)),(ST,lambda t:P(t,i*sy))):
            run=[]
            for k in range(-90,91):
                p=f(k*.8)
                if ok(*p) and test(*p):run.append(p)
                else:
                    if len(run)>2:A.append([run[0],run[-1]])
                    run=[]
            if len(run)>2:A.append([run[0],run[-1]])
side=lambda x,y:(y-92)*.8+(x-2)*1.5
grid(-19,72,math.radians(-17),6.4,4.2,lambda x,y:side(x,y)<-1);grid(12,100,math.radians(34),5.2,5.2,lambda x,y:side(x,y)>1)
flat('blocks',B,emi('map_block',(.052,.068,.102),SCR),2);flat('streets',[q for r in ST for q in ribbon(r,.42)],emi('map_street',(.085,.110,.160),SCR),3)
MJ=[spline([(-33.6,98),(-22,88),(-12,81),(-3,82),(1,92),(-6,106),(-14,118),(-22,147)]),spline([(-14,57),(-11,68),(-9,80),(-10,96),(-6,112),(5,147)]),spline([(-33.6,66.4),(-20,63),(-8,60)])]
MJ=[[p for p in m if ok(*p,.3)] for m in MJ];flat('major',[q for m in MJ for q in ribbon(m,1.25)],emi('map_major',(.20,.19,.17),SCR),4)

START=(-19.,72.);DEST=(17.7,110.1)
CN=[START,(-16.5,80.),(-4.3,76.3),(-.6,88.3),(3.4,94.2),(16.3,102.9),(13.4,107.2),DEST];RT=[CN[0]]
for a,b,c in zip(CN,CN[1:],CN[2:]):
    a,b,c=map(Vector,(a,b,c));p,q=b+(a-b).normalized()*1.1,b+(c-b).normalized()*1.1
    n=max(1,int((p-Vector(RT[-1])).length/.8));z=Vector(RT[-1]);RT+=[tuple(z.lerp(p,k/n)) for k in range(1,n+1)]+[tuple(p.lerp(b,t/6).lerp(b.lerp(q,t/6),t/6)) for t in range(1,7)]
RT+=[tuple(Vector(RT[-1]).lerp(Vector(DEST),k/5)) for k in range(1,6)]
D=[0.]
for a,b in zip(RT,RT[1:]):D.append(D[-1]+math.dist(a,b))
def along(s):
    s=max(0,min(1,s))*D[-1];i=max(0,min(len(D)-2,next((k for k in range(len(D)-1) if D[k+1]>=s),len(D)-2)));u=(s-D[i])/max(1e-9,D[i+1]-D[i]);return (RT[i][0]+(RT[i+1][0]-RT[i][0])*u,RT[i][1]+(RT[i+1][1]-RT[i][1])*u)
def ribbon_uv(name,w,m,layer):
    V=[];F=[];U=[]
    for i,(x,y) in enumerate(RT):
        a,b=Vector(RT[max(0,i-1)]),Vector(RT[min(len(RT)-1,i+1)]);t=(b-a).normalized();q=Vector((-t.y,t.x))*w/2
        V+=[((x+q.x)*.001,(y+q.y)*.001,(.42+.012*layer)*.001),((x-q.x)*.001,(y-q.y)*.001,(.42+.012*layer)*.001)];U+=[D[i]/D[-1]]*2
        if i:F.append((2*i-2,2*i-1,2*i+1,2*i))
    o=S.mesh('map_'+name,V,F,m,parent=IP);at=o.data.attributes.new('s','FLOAT','POINT');at.data.foreach_set('value',U);o.visible_shadow=False;return o
def route_mat(name,col,s):
    m=emi(name,col,s);nt=m.node_tree;a=nt.nodes.new('ShaderNodeAttribute');a.attribute_name='s';e=next(n for n in nt.nodes if n.type=='EMISSION');out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    lt=nt.nodes.new('ShaderNodeMath');lt.operation='LESS_THAN';nt.links.new(a.outputs['Fac'],lt.inputs[0]);tr=nt.nodes.new('ShaderNodeBsdfTransparent');mx=nt.nodes.new('ShaderNodeMixShader');nt.links.new(lt.outputs[0],mx.inputs[0]);nt.links.new(tr.outputs[0],mx.inputs[1]);nt.links.new(e.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],out.inputs[0])

    sb=nt.nodes.new('ShaderNodeMath');sb.operation='SUBTRACT';nt.links.new(a.outputs['Fac'],sb.inputs[0]);ab=nt.nodes.new('ShaderNodeMath');ab.operation='ABSOLUTE';nt.links.new(sb.outputs[0],ab.inputs[0]);mr=nt.nodes.new('ShaderNodeMapRange');nt.links.new(ab.outputs[0],mr.inputs[0]);mr.inputs[1].default_value=0;mr.inputs[2].default_value=.10;mr.inputs[3].default_value=s*2.1;mr.inputs[4].default_value=s;nt.links.new(mr.outputs[0],e.inputs[1])
    return m,lt.inputs[1],sb.inputs[1]
m1,a1,b1=route_mat('map_route_edge',(.010,.055,.20),SCR);m2,a2,b2=route_mat('map_route',(.010,.20,1.),SCR*2.4)
ribbon_uv('route_edge',2.2,m1,5);ribbon_uv('route',1.35,m2,6)
prog=lambda f:.10+.90*smooth((f+7)/50) if f<43 else 1.
for f in range(0,N+2):
    for k in(a1,a2):k.default_value=prog(f)+.0005;k.keyframe_insert('default_value',frame=f)
    for k in(b1,b2):k.default_value=-1 if f<46 else ((f-46)%52)/40-.1;k.keyframe_insert('default_value',frame=f)
for m in(m1,m2):S.linear(m.node_tree)
white=emi('map_white',(.95,.97,1.),SCR);blue=emi('map_blue',(.02,.22,1.),SCR*2.4);red=emi('map_red',(1.,.035,.02),SCR*2.6);halo=emi('map_halo',(.045,.20,.50),SCR)
def child(name,polys,m,layer,parent):
    o=flat(name,polys,m,layer,parent);return o
def emp(name,x,y):
    e=O.new(name,None);bpy.context.scene.collection.objects.link(e);e.parent=IP;e.location=(x*.001,y*.001,0);return e
me=emp('map_me',*START);child('me_halo',[disc(0,0,3.1)],halo,5,me);child('me_ring',[disc(0,0,1.9)],white,7,me);child('me_dot',[disc(0,0,1.35)],blue,8,me)
hal=O['map_me_halo']
tip=emp('map_tip',*START);child('tip_ring',[disc(0,0,1.5)],white,7,tip)
for f in range(0,N+2):
    x,y=along(prog(f));tip.location=(x*.001,y*.001,0);tip.keyframe_insert('location',frame=f);k=1. if f<42 else max(.001,1-(f-42)/5);tip.scale=(k,k,1);tip.keyframe_insert('scale',frame=f)
    k=.85+.35*(.5+.5*math.sin(f*2*math.pi/45));hal.scale=(k,k,1);hal.keyframe_insert('scale',frame=f)
S.linear(tip);S.linear(hal)

pin=emp('map_pin',*DEST);teardrop=[(0,0)]+[(3.1*math.cos(math.radians(a)),7.0+3.1*math.sin(math.radians(a))) for a in range(-28,209,8)]
child('pin_rim',[[(x*1.16,(y-3.5)*1.13+3.5-.1) for x,y in teardrop]],white,9,pin);child('pin_body',[teardrop],red,10,pin)
def fish(x,y,k):
    b=[(x+k*(math.cos(t)*1.0-.12),y+k*math.sin(t)*.50*(1-.18*math.cos(t))) for t in[2*math.pi*i/36 for i in range(36)]]
    return [b,[(x-k*.86,y),(x-k*1.62,y+k*.56),(x-k*1.40,y),(x-k*1.62,y-k*.56)],[(x-k*.25,y+k*.44),(x+k*.20,y+k*.76),(x+k*.36,y+k*.40)]]
child('pin_eye',fish(.35,7,1.45),white,11,pin);child('pin_eyedot',[disc(1.25,7.12,.17,12)],red,12,pin)
ring=child('pin_wave',[disc(0,0,1.,48)[i:i+2]+disc(0,0,.86,48)[i:i+2][::-1] for i in range(47)],halo,5,pin)
for f,k in((0,.001),(40,.001),(46,1.22),(50,.94),(54,1.03),(58,1.)):pin.scale=(k,k,1);pin.keyframe_insert('scale',frame=f)
for c in range(5):
    for f,k in((47+45*c,.5),(47+45*c+34,8.),(47+45*c+44,8.01)):ring.scale=(k,k,1);ring.keyframe_insert('scale',frame=f)
ring.data.materials[0]=ring.data.materials[0].copy();rs=next(n for n in ring.data.materials[0].node_tree.nodes if n.type=='EMISSION').inputs[1]
rm=ring.data.materials[0].node_tree;ad=rm.nodes.new('ShaderNodeAddShader');tr=rm.nodes.new('ShaderNodeBsdfTransparent');rm.links.new(next(n for n in rm.nodes if n.type=='EMISSION').outputs[0],ad.inputs[0]);rm.links.new(tr.outputs[0],ad.inputs[1]);rm.links.new(ad.outputs[0],next(n for n in rm.nodes if n.type=='OUTPUT_MATERIAL').inputs[0])
rs.default_value=0;rs.keyframe_insert('default_value',frame=46)
for c in range(5):
    for f,v in((47+45*c,SCR*1.6),(47+45*c+34,0.),(47+45*c+44,0.)):rs.default_value=v;rs.keyframe_insert('default_value',frame=f)

def txt(s,x,y,h,m,layer,align='LEFT',bold=True):
    cu=bpy.data.curves.new('map_txt','FONT');cu.body=s;cu.font=T.font('NotoSansSC-Bold.otf' if bold else 'NotoSansSC-Regular.otf');cu.size=h*.001/.73;cu.align_x=align;cu.resolution_u=6;cu.materials.append(m)
    o=O.new('map_txt',cu);bpy.context.scene.collection.objects.link(o);o.parent=IP;o.location=(x*.001,y*.001,(.42+.012*layer)*.001);o.visible_shadow=False;return o
grey=emi('map_grey',(.42,.46,.52),SCR);cardm=emi('map_card',(.020,.024,.034),SCR);green=emi('map_green',(.03,.75,.16),SCR*1.7);black=emi('map_black',(0,0,0),0)
flat('card',[rrect(-29.5,7,29.5,38,4.5)],cardm,7);txt('10',-25,21.5,11,green,8);txt('min',-9.5,21.5,6.6,green,8);txt('Fulton Fish Market',-25,12.2,3.3,white,8,bold=False)
flat('go',[disc(20.5,25.5,6)],blue,8);flat('go_fish',fish(21.3,25.5,3.3),white,9);flat('go_eye',[disc(23.3,25.9,.38,16)],blue,10)
flat('scrim',[rrect(-25.5,138.2,-13.,143.6,2.6)],green,8);txt('1:58',-19.25,139.6,2.7,white,9,'CENTER')
flat('island',[rrect(-10.2,137.6,10.2,143.9,3.1)],black,9)
flat('bat',[rrect(17.2,139.1,24.6,142.6,1.),[(25.,140.2),(25.5,140.2),(25.5,141.5),(25.,141.5)]],grey,8);flat('bat_in',[rrect(17.6,139.5,24.2,142.2,.7)],cardm,9);flat('bat_red',[rrect(17.9,139.8,19.0,141.9,.3)],red,10);txt('11',21.6,140.0,1.9,white,10,'CENTER')
TEX=os.path.join(HERE,'..','..','tex','14')
def film(name,x0,y0,x1,y1,lift,build):
    me=bpy.data.meshes.new(name);me.from_pydata([(x*.001,y*.001,lift*.001) for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1))],[],[(0,1,2,3)]);uv=me.uv_layers.new();uv.data.foreach_set('uv',[0,0,1,0,1,1,0,1])
    o=O.new(name,me);bpy.context.scene.collection.objects.link(o);o.parent=IP;o.visible_shadow=False;m=bpy.data.materials.new(name);m.use_nodes=True;m.node_tree.nodes.clear();build(m.node_tree);me.materials.append(m);return o
def smear(img,amount,rough,scale=1.,mirror=False):
    def b(nt):
        n=nt.nodes.new;l=nt.links.new;out=n('ShaderNodeOutputMaterial');mx=n('ShaderNodeMixShader');t=n('ShaderNodeBsdfTransparent');g=n('ShaderNodeBsdfPrincipled');g.inputs['Base Color'].default_value=(.72,.70,.66,1);g.inputs['Roughness'].default_value=rough
        l(t.outputs[0],mx.inputs[1]);l(g.outputs[0],mx.inputs[2]);l(mx.outputs[0],out.inputs[0]);tx=n('ShaderNodeTexImage');tx.image=bpy.data.images.load(os.path.join(TEX,img),check_existing=True);tx.image.colorspace_settings.name='Non-Color'
        uv=n('ShaderNodeTexCoord');mp=n('ShaderNodeMapping');mp.inputs['Scale'].default_value=(scale,scale*2.16,1);mp.inputs['Rotation'].default_value=(0,0,.35);l(uv.outputs['UV'],mp.inputs[0]);l(mp.outputs[0],tx.inputs[0]);mu=n('ShaderNodeMath');mu.operation='MULTIPLY';mu.inputs[1].default_value=amount;l(tx.outputs[0],mu.inputs[0]);l(mu.outputs[0],mx.inputs[0])
    return b
def gloss(nt):
    n=nt.nodes.new;l=nt.links.new;out=n('ShaderNodeOutputMaterial');mx=n('ShaderNodeMixShader');t=n('ShaderNodeBsdfTransparent');g=n('ShaderNodeBsdfAnisotropic');g.inputs['Roughness'].default_value=.06;f=n('ShaderNodeFresnel');f.inputs[0].default_value=1.5;l(f.outputs[0],mx.inputs[0]);l(t.outputs[0],mx.inputs[1]);l(g.outputs[0],mx.inputs[2]);l(mx.outputs[0],out.inputs[0])
film('phone_gloss',-33.2,9,33.2,141,.66,gloss);film('phone_prints',-33,9,33,141,.70,smear('finger009_a.jpg',.16,.32,1.3));film('phone_hand',-33,9,33,141,.74,smear('hand004_a.jpg',.10,.40,.8));film('phone_scratch',-33,9,33,141,.78,smear('scratch003_a.jpg',.22,.25,1.))
glow=S.light('phone_glow','POINT',W(-.05,.035,.80),.4,(.50,.70,1.),.035)
S.key(glow.data,'energy',[(0,.25),(40,.34),(47,.50),(60,.40),(N,.38)])

for o in O:
    if o.type=='FONT' and o.name.startswith(('屏_','温度_','空调键字','音响键字')):o.hide_render=True
    if o.name.startswith('屏漏光_') and '仪表' not in o.name:o.hide_render=True
    if o.name.startswith('中控屏') and '玻璃' not in o.name or o.name.startswith(('空调键灯','风量格')):o.hide_render=True
O['灯_灵车前排'].data.energy=.10;O['灯_后厢'].data.energy=.25
S.light('sodium_front','AREA',W(-.9,-2.6,2.3),3,(1.,.46,.13),.7,W(.1,-.2,1.05));S.light('sodium_side','AREA',W(1.5,-1.3,1.75),7,(1.,.43,.12),.3,W(-.1,-.7,1.15))
def strip(name,loc,look_,energy,sx,sy,col=(1.,.42,.11)):
    l=S.light(name,'AREA',W(*loc),energy,col,sx,W(*look_));l.data.shape='RECTANGLE';l.data.size_y=sy;l.visible_camera=False;return l
strip('sodium_edge',(-.56,-.70,1.335),(.0,-.62,1.20),.55,.05,.12)
strip('sodium_rim',(.60,-.62,1.36),(.28,-.45,1.02),.50,.05,.14)
dr=DR.cabin()
DR.falling_snow(N+1,((-3.2,-9.,.1),(2.8,.9,4.)),380,seed=4,avoid='hearse')

P=O['圣卡_摆'];Q=O['圣卡_转'];p0=Vector(P.rotation_euler);q0=Vector(Q.rotation_euler);P.rotation_mode=Q.rotation_mode='XYZ'
ax,ay=.10,.10;vx=vy=tw=0.;vt=1.6;w2p=9.81/.2;dt=1/120;bead=dr['beads'][0] if dr.get('beads') else None;HUM=lambda f:smooth((f-(ON+12))/50)
for f in range(0,N+2):
    for k in range(4):
        t=f/30+k*dt;hum=2.4*HUM(f)
        vx+=(-w2p*ax-.45*vx+hum*math.sin(2*math.pi*1.13*t)+hum*2.4*math.sin(2*math.pi*8.7*t))*dt;vy+=(-w2p*ay-.45*vy+hum*.8*math.sin(2*math.pi*1.06*t+1)+hum*2.2*math.sin(2*math.pi*10.1*t))*dt
        vt+=(-14*tw-.5*vt+hum*1.6*math.sin(2*math.pi*.6*t))*dt;ax+=vx*dt;ay+=vy*dt;tw+=vt*dt
    P.rotation_euler=(p0.x+ax,p0.y+ay,p0.z);Q.rotation_euler=(q0.x,q0.y,q0.z+max(-.6,min(.6,tw)));P.keyframe_insert('rotation_euler',frame=f);Q.keyframe_insert('rotation_euler',frame=f)
    if bead:bead.rotation_euler=(ax*.35,ay*.2,0);bead.keyframe_insert('rotation_euler',frame=f)
S.linear(P);S.linear(Q)

pc=O['圣卡_塑封'];bb=[Vector(c) for c in pc.bound_box];lo=Vector([min(c[i] for c in bb) for i in range(3)]);hi=Vector([max(c[i] for c in bb) for i in range(3)]);dm=hi-lo;ti=min(range(3),key=lambda i:dm[i]);ua,va=[i for i in range(3) if i!=ti];mid=(lo+hi)/2;k=.0006;V=[];F=[]
for a,b in((ua,va),(va,ua)):
    for sd in(-1,1):
        c=mid.copy();c[b]+=sd*dm[b]/2;h=Vector((k,k,k));h[a]=dm[a]/2;b0=len(V);V+=[c+Vector((x*h.x,y*h.y,z*h.z)) for x in(-1,1) for y in(-1,1) for z in(-1,1)];F+=[tuple(b0+i for i in q) for q in((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3))]
ed=S.mesh('card_edge',V,F,S.mat('card_edge',(.80,.78,.72),.16,Coat_Weight=.6));ed.parent=pc.parent;ed.matrix_parent_inverse=pc.matrix_parent_inverse.copy();ed.matrix_basis=pc.matrix_basis.copy()

LIFT=.52;SILL=.02;SLOPE=.13
MC=W(0,-.385,1.425)
LZ=lambda y:1.425-SLOPE*(y+.385)
M=O['后视镜_转'];END=W(0,-.10,LZ(-.10));TGT=W(0,6.38,.95+LIFT)
n=((END-MC).normalized()+(TGT-MC).normalized()).normalized();x=-(Vector((0,0,1)).cross(n)).normalized();x=x if x.x<0 else -x
M.rotation_mode='XYZ';M.rotation_euler=(M.parent.matrix_world.to_3x3().normalized().inverted()@Matrix((x,n.cross(x),n)).transposed()).to_euler('XYZ');m0=Vector(M.rotation_euler)
for f in range(ON,N+2):
    a=.0006*HUM(f);M.rotation_euler=m0+Vector((a*math.sin(f*2.1),0,a*math.sin(f*2.7+1)));M.keyframe_insert('rotation_euler',frame=f)
S.linear(M)

for nme,sg in(('帘_留缝_右',-1),('帘_留缝_左',1),('帘_留缝_右_环',-1),('帘_留缝_左_环',1)):
    o=O[nme];x0=W(sg*.6,0,0).x;o.matrix_world=Matrix.Translation((x0,0,0))@Matrix.Diagonal((.72,1,1,1))@Matrix.Translation((-x0,0,0))@o.matrix_world;o.visible_shadow=False
for nme in('CASKET_ROOT','ROSES_FULL_ROOT'):O[nme].location.z-=.26

Y=O['育空_ROOT'];y0=Y.location.y;Y.location.z+=LIFT
def yoff(f):
    if f>=STOP:return .02*math.exp(-(f-STOP)/4)*math.sin((f-STOP)*.9)
    if f>=ON-10:u=(STOP-f)/(STOP-ON+10);return 11.*u*u
    return 11.+(ON-10-f)*.27
WH=[O['育空_轮_'+k] for k in('FL','FR','RL','RR')]
for f in range(100,N+2):
    Y.location.y=y0+yoff(f);Y.keyframe_insert('location',index=1,frame=f)
    for o in WH:o.rotation_mode='XYZ';o.rotation_euler.x=yoff(f)/.41;o.keyframe_insert('rotation_euler',index=0,frame=f)
for o in[Y]+WH:S.linear(o)
lamp=lambda f:0. if f<ON else {0:.55,1:1.25,2:1.1}.get(f-ON,1.+.02*math.sin(f*1.7))
hm=bpy.data.materials['育空_大灯'].node_tree;HS=[n.inputs['Emission Strength'] for n in hm.nodes if n.type=='BSDF_PRINCIPLED']+[n.inputs['Strength'] for n in hm.nodes if n.type=='EMISSION'];HB=[max(s.default_value,1) for s in HS]
SP=[(O[n],O[n].data.energy) for n in('灯_育空_近光L','灯_育空_近光R')]
gm=bpy.data.materials.new('glare');gm.use_nodes=True;nt=gm.node_tree;nt.nodes.clear();nn=nt.nodes.new;L_=nt.links.new
tc=nn('ShaderNodeTexCoord');ln=nn('ShaderNodeVectorMath');ln.operation='LENGTH';L_(tc.outputs['Object'],ln.inputs[0])
cr=nn('ShaderNodeValToRGB');cr.color_ramp.interpolation='EASE';e=cr.color_ramp.elements;e[0].position=0;e[0].color=(1,1,1,1);e[1].position=1;e[1].color=(0,0,0,1)
for pos,v in((.07,.95),(.12,.16),(.24,.045),(.5,.010)):q=cr.color_ramp.elements.new(pos);q.color=(v,v,v,1)
sx=nn('ShaderNodeSeparateXYZ');L_(tc.outputs['Object'],sx.inputs[0])
def mm(op,a,b=None):
    n=nn('ShaderNodeMath');n.operation=op
    for i,v in enumerate((a,b)):
        if v is None:continue
        if hasattr(v,'links'):L_(v,n.inputs[i])
        else:n.inputs[i].default_value=v
    return n.outputs[0]
star=None
for deg,wd,amp in((8,.0075,.55),(63,.0060,.34),(121,.0060,.30),(88,.0045,.16)):
    ca,sa=math.cos(math.radians(deg)),math.sin(math.radians(deg));dd=mm('ABSOLUTE',mm('SUBTRACT',mm('MULTIPLY',sx.outputs[0],sa),mm('MULTIPLY',sx.outputs[2],ca)))
    ray=mm('MULTIPLY',mm('EXPONENT',mm('MULTIPLY',mm('DIVIDE',dd,wd),-1.)),mm('MULTIPLY',mm('POWER',mm('MAXIMUM',mm('SUBTRACT',1.,ln.outputs['Value']),0.),3.2),amp));star=ray if star is None else mm('ADD',star,ray)
L_(ln.outputs['Value'],cr.inputs[0]);mu=nn('ShaderNodeMath');mu.operation='MULTIPLY';L_(mm('ADD',cr.outputs[0],star),mu.inputs[0]);gs=mu.inputs[1]
ge=nn('ShaderNodeEmission');ge.inputs[0].default_value=(.80,.90,1.,1);L_(mu.outputs[0],ge.inputs[1]);tr=nn('ShaderNodeBsdfTransparent');ad=nn('ShaderNodeAddShader');L_(ge.outputs[0],ad.inputs[0]);L_(tr.outputs[0],ad.inputs[1]);ou=nn('ShaderNodeOutputMaterial');L_(ad.outputs[0],ou.inputs[0])
bpy.context.view_layer.update()
for i,(o,_) in enumerate(SP):
    k=40;g=S.mesh(f'glare_{i}',[(math.cos(2*math.pi*j/k),0,math.sin(2*math.pi*j/k)) for j in range(k)],[tuple(range(k))],gm)
    g.parent=Y;g.location=Y.matrix_world.inverted()@(o.matrix_world.translation+Vector((0,-.10,0)));g.scale=(.62,.62,.62);g.visible_shadow=False;g.visible_diffuse=False;g.visible_volume_scatter=False
    for f,k in((ON,.9),(ON+3,1.5),(ON+20,1.35),(STOP,1.9),(N,2.5)):g.scale=(k,k,k);g.keyframe_insert('scale',frame=f)

fl=DR.falling_snow(N+1,(tuple(W(-.62,.95,.80)),tuple(W(.62,1.32,1.72))),150,seed=9,size=.0035);fl.visible_camera=fl.visible_glossy=False

SW=[]
for i,(dx,low) in enumerate(((-.15,1),(.15,1),(-.15,0),(.15,0))):
    l=S.light(f'sweep_{i}','SPOT',W(0,1.55,1.),1,(.80,.90,1.),.005,W(0,0,1.5),.12,70);l.visible_camera=l.visible_glossy=l.visible_volume_scatter=False;SW.append((l,dx,low))
for f in range(ON-1,N+2):
    v=lamp(f)
    for s,b in zip(HS,HB):s.default_value=b*v;s.keyframe_insert('default_value',frame=f)
    for o,b in SP:o.data.energy=b*v;o.data.keyframe_insert('energy',frame=f)
    gs.default_value=(34+46*smooth((f-ON-10)/70))*v;gs.keyframe_insert('default_value',frame=f)
    u=max(0,(f-ON)/(STOP-ON));e=1-(1-min(1,u))**1.7;c=smooth(u*.92);drift=max(0,f-STOP)*.0014+.0012*math.sin(f*2.3)*HUM(f)
    for l,dx,low in SW:
        q=W(-.42+.56*e+dx*(.7+.6*e)+drift,1.55,1.04+.06*e) if low else W(-.40+.52*e+dx*(.7+.6*e)+drift,1.55,1.56-.03*e)
        a=W(.02,.30-1.2*c,1.78) if low else W(.02,-.75,2.02-1.02*c)
        l.location=q;l.rotation_euler=(a-q).to_track_quat('-Z','Y').to_euler();l.data.energy=((26+34*e) if low else (20+22*e))*v
        l.keyframe_insert('location',frame=f);l.keyframe_insert('rotation_euler',frame=f);l.data.keyframe_insert('energy',frame=f)
for t in(hm,nt,*[o.data for o,_ in SP],*[l for l,*_ in SW],*[l.data for l,*_ in SW]):S.linear(t)

DR.falling_snow(N+1,(tuple(W(-1.9,4.0,.70)),tuple(W(1.9,6.1,2.7))),260,seed=12,size=.0075)
DR.breath(tuple(Y.matrix_world.inverted()@Vector((Y.matrix_world.translation.x+.35,Y.matrix_world.translation.y-2.95,Y.matrix_world.translation.z+.62))),N+1,dir=(.15,-.25,1.),size=.10,length=1.1,n=5,density=.30,parent=Y,seed=6)
S.light('sodium_back','AREA',W(-1.6,17.5,4.6),55,(1.,.45,.12),1.2,W(0,8.5,1.7)).visible_camera=False

FR=[strip('flash_top',(.0,.46,1.70),(.0,-.45,1.47),1.,.50,.015,(.80,.90,1.)),strip('flash_side',(.30,.30,1.46),(.0,-.40,1.36),1.,.02,.10,(.80,.90,1.))]
for l,b in zip(FR,(1.5,.55)):
    l.visible_glossy=True;l.visible_volume_scatter=False
    for f in range(ON-1,N+2):l.data.energy=b*lamp(f)*(1.+1.4*math.exp(-max(0,f-ON)/9.));l.data.keyframe_insert('energy',frame=f)
    S.linear(l.data)

V=[];F=[];nx,ny=24,14
for j in range(ny):
    for i in range(nx):
        x=-.66+1.32*i/(nx-1);y=-1.0+.56*j/(ny-1);V.append(W(x,y,1.462-.565*(-.6-y)-.14*x*x-.022));
        if i and j:a=j*nx+i;F.append((a-nx-1,a-nx,a,a-1))
fog=bpy.data.materials.new('glass_fog');fog.use_nodes=True;fn=fog.node_tree;fn.nodes.clear();q=fn.nodes.new;ql=fn.links.new
rf=q('ShaderNodeBsdfRefraction');rf.inputs['IOR'].default_value=1.12;rf.inputs['Color'].default_value=(.30,.29,.28,1);tr2=q('ShaderNodeBsdfTransparent');tr2.inputs[0].default_value=(.42,.41,.40,1);nz=q('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=7.;nz.inputs['Detail'].default_value=5.;ge2=q('ShaderNodeNewGeometry');ql(ge2.outputs['Position'],nz.inputs['Vector'])
rr=q('ShaderNodeMapRange');ql(nz.outputs[0],rr.inputs[0]);rr.inputs[1].default_value=.3;rr.inputs[2].default_value=.7;rr.inputs[3].default_value=.26;rr.inputs[4].default_value=.46;ql(rr.outputs[0],rf.inputs['Roughness'])
fm=q('ShaderNodeMixShader');fm.inputs[0].default_value=.88;ql(tr2.outputs[0],fm.inputs[1]);ql(rf.outputs[0],fm.inputs[2]);fo=q('ShaderNodeOutputMaterial');ql(fm.outputs[0],fo.inputs[0])
S.mesh('windscreen_breath',V,F,fog,smooth=True).visible_shadow=False

mb=mc_=O['后视镜_镜面'];ms=bpy.data.meshes.new('mirror_smear');ms.from_pydata([(-.115,-.028,.0009),(.115,-.028,.0009),(.115,.028,.0009),(-.115,.028,.0009)],[],[(0,1,2,3)]);ms.uv_layers.new().data.foreach_set('uv',[0,0,1,0,1,.5,0,.5])
mo=O.new('mirror_smear',ms);bpy.context.scene.collection.objects.link(mo);mo.parent=mb;mo.visible_shadow=False;mt=bpy.data.materials.new('mirror_smear');mt.use_nodes=True;mt.node_tree.nodes.clear();smear('finger009_a.jpg',.10,.30,1.1)(mt.node_tree);ms.materials.append(mt)

mm=S.mat('mote',(.85,.83,.78),.9)
for g in range(4):
    V=[];F=[]
    for i in range(110):
        c=W(R.uniform(-.5,.5),R.uniform(-.65,.02),R.uniform(1.12,1.62));r=R.choice((.0004,.0005,.0007,.0010))
        b=len(V);V+=[c+Vector(d)*r for d in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))];F+=[(b+i_,b+j_,b+k_) for i_ in(0,1) for j_ in(2,3) for k_ in(4,5)]
    o=S.mesh(f'motes_{g}',V,F,mm);o.visible_shadow=False;ph=R.uniform(0,6);d=Vector((R.uniform(-.05,.05),R.uniform(-.04,.04),R.uniform(-.05,.02)))
    for f in range(0,N+16,15):o.location=d*(f/N)+Vector((.012*math.sin(f*.030+ph),.010*math.sin(f*.023+ph*2),.012*math.sin(f*.027+ph*3)));o.keyframe_insert('location',frame=f)

def K(f,pos,look_,lens):return dict(f=f,pos=tuple(pos),look=tuple(look_),lens=lens)
CARD=W(.0,-.42,1.262);DUST=W(-.13,-.80,1.150)
KEYS=[K(1,PH(-14,74,80),PH(-14,80),60),
 K(24,PH(-3,86,80),PH(-1.5,91),60),
 K(46,PH(8,102,88),PH(10.5,107),60),
 K(60,W(-.050,.085,.800),PH(8,96),60),
 K(88,W(-.036,.235,.965),PH(1,66),60),
 K(106,W(.020,.215,1.065),W(.215,-.44,.985),60),
 K(122,W(.075,.185,1.200),W(.265,-.47,1.120),60),
 K(142,W(.105,.150,1.292),W(-.030,-.42,1.262),60),
 K(150,W(.090,.150,1.312),W(-.030,-.42,1.290),60),
 K(163,W(.010,.170,LZ(.17)),W(.000,-.385,1.392),60),
 K(180,W(.004,.130,LZ(.13)),W(.000,-.385,1.414),60),
 K(235,W(.000,-.020,LZ(-.02)),W(.000,-.385,1.424),58),
 K(271,W(.000,-.100,LZ(-.10)),W(.000,-.385,1.426),56)]
S.camera_path(cam,KEYS,hand=.55,seed=5)
T.speak('玛姬','富尔顿鱼市场，开车10分钟！',start=52,dur=83)
bpy.context.scene.frame_set(1)

wd=bpy.context.scene.world
for n in(wd.node_tree.nodes if wd and wd.node_tree else ()):
    if n.type=='BACKGROUND':n.inputs[1].default_value*=.35
look.wear(1.0,skip=('mote','map_','H_','N_镜面','phone_','mirror_','glass_','glare'))
look.haze(.003,box=(tuple(W(-8,-30,.0)),tuple(W(8,24,7.))));look.haze(.0025,box=(tuple(W(-.60,-.72,.76)),tuple(W(.60,3.35,1.70))))
look.lowkey(key=['phone_glow','sweep_','灯_育空','sodium_','屏漏光_仪表','flash_'],fill=.07)
MIR=W(0,-.385,1.425);LMP=W(0,-7.0,2.29)
look.camera(cam,focus=[(1,PH(-14,80)),(24,PH(-1.5,91)),(46,PH(10.5,107)),(62,PH(8,98)),(88,PH(1,66)),(96,PH(1,66)),(106,W(.225,-.45,1.0)),(122,W(.29,-.49,1.13)),(136,CARD),(152,CARD),(167,MIR),(172,MIR),(192,LMP),(N,LMP)],depth=.24,frames=(1,N))
D=cam.data.dof
for f in range(150,N+1,6):
    u=smooth((f-150)/45);bpy.context.scene.frame_set(f);D.aperture_fstop=D.aperture_fstop**(1-u)*5.**u;D.keyframe_insert('aperture_fstop',frame=f)
bpy.context.scene.frame_set(1)
T.finish(cam)
