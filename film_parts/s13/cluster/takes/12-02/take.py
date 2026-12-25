
import bpy,sys,os,math,random
import numpy as np
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'));sys.path.insert(0,os.path.join(ROOT,'lib'))
import s12kit as K
from mathutils import Vector,Matrix
N=540;S=K.start(N,exposure=.1);D=bpy.data;O=D.objects;C=S.collection.objects;R=random.Random(1202);rad=math.radians
bpy.context.view_layer.update();W={o.name:o.matrix_world.translation.copy() for o in O}
def link(o):C.link(o);return o
def near(pre,x,y,z=None,r=.12):
    q=[o for o in O if o.name.startswith(pre) and o.type=='EMPTY' and (W[o.name].xy-Vector((x,y))).length<r and (z is None or abs(W[o.name].z-z)<.1)];return q[0]
def hide(o):o.hide_render=o.hide_viewport=True
def dup(root,loc,rz):
    q=link(root.copy());q.animation_data_clear();q.location=loc;q.rotation_euler=(0,0,rad(rz))
    for ch in root.children:k=link(ch.copy());k.parent=q
    return q

dz=O['钢板门_转轴'];dz.animation_data_clear()
K.key(dz,'rotation_euler',[(1,rad(-3)),(5,rad(-9)),(22,rad(-80)),(33,rad(-86)),(48,rad(-81)),(66,rad(-83)),(90,rad(-82))],index=2)

cab=[o for o in O if o.type=='EMPTY' and o.name.startswith('plastic_crate_02') and any('大白菜' in c.name for c in o.children) and len(o.children)>=7]
G1,G2,G3=near('plastic',1.28,1.05),near('plastic',1.30,1.55),near('plastic',1.92,3.75);G4=[o for o in O if o.type=='EMPTY' and o.name.startswith('plastic') and (W[o.name].xy-Vector((2.49,3.79))).length<.12]
OR=next(o.data for o in O if o.type=='MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name=='plastic_crate_02')
B=[O[n].data for n in('钱捆0.108','钱捆1.112','钱捆2.112','钱捆3.082','钱捆6.105','钱捆7.093')]
def orange(q):
    for c in q.children:
        if c.name.startswith('plastic'):c.data=OR
    return q
def veg(i,x,y,z,rz):return orange(dup(cab[i],(x,y,z),rz))
STR=[K.mat('扎钞纸黄',(.62,.36,.06),.75),K.mat('扎钞纸白',(.74,.72,.66),.8),K.mat('扎钞纸紫',(.25,.12,.30),.8)];BAND={}
def band(me,m):
    k=(me.name,m.name)
    if k not in BAND:
        v=np.empty(len(me.vertices)*3,'f4');me.vertices.foreach_get('co',v);v=v.reshape(-1,3);c=v[np.abs(v[:,0]-v[:,0].mean())<.02];(_,ya,za),(_,yb,zb)=c.min(0),c.max(0);q=[];ya-=.0006;yb+=.0006;za-=.0004;zb+=.0008
        for x in(-.017,.017):q+=[(x,ya,za),(x,yb,za),(x,yb,zb),(x,ya,zb)]
        b=D.meshes.new('扎钞纸');b.from_pydata(q,[],[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]);b.materials.append(m);BAND[k]=b
    return BAND[k]
def cash(x,y,z,rz):
    q=orange(dup(G1,(x,y,z),rz))
    for l,(nx,ny) in enumerate(((3,4),(3,4),(3,4),(3,4),(3,3),(2,3),(2,2))):
        for i in range(nx):
            for j in range(ny):
                o=link(O.new('筐里码的钱',R.choice(B)));o.parent=q;o.location=((i-(nx-1)/2)*.168+R.gauss(0,.009),(j-(ny-1)/2)*.094+R.gauss(0,.006),.150+l*.0285+R.uniform(0,.003));o.rotation_euler=(R.gauss(0,.02),R.gauss(0,.02),R.gauss(0,.10)+(math.pi if R.random()<.5 else 0))
                k=link(O.new('扎钞纸',band(o.data,R.choices(STR,(6,3,1))[0])));k.parent=o
    return q

veg(0,1.60,.98,0,4);cash(1.59,1.50,0,-4);veg(3,1.61,2.02,0,5);cash(1.585,2.54,0,-3)
cash(2.98,1.75,0,86);veg(5,2.97,2.38,0,94);veg(7,1.00,1.35,0,84);cash(1.00,2.05,0,92)
orange(dup(G2,(1.86,3.72,0),3));veg(3,1.86,3.72,.236,2);orange(dup(G2,(2.45,3.74,0),-3));cash(2.45,3.74,.236,-2)
for o in[G1,G2,G3]+G4:o.location.y-=20
O['地上那捆钱_他捡起来的'].location=(2.42,1.50,.001)

fly=O['点钞机1_飞钞0'].data
for i in range(8):
    o=link(O.new('掀起的钞',fly));f0=16+i*3;v=Vector((R.uniform(-.25,.55),R.uniform(.15,.95),R.uniform(1.0,1.7)));p=Vector((1.60+R.uniform(-.18,.18),(1.50,2.54)[i%2]+R.uniform(-.1,.1),.37));r0=[R.uniform(-.2,.2),R.uniform(-.2,.2),R.uniform(-1,1)];sp=[R.uniform(-6,6) for _ in range(3)]
    o.location=p;o.rotation_euler=r0;o.keyframe_insert('location',frame=1);o.keyframe_insert('rotation_euler',frame=1)
    for k in range(0,130,2):
        o.location=p;o.rotation_euler=[r0[a]+sp[a]*min(k,90)/30 for a in range(3)];o.keyframe_insert('location',frame=f0+k);o.keyframe_insert('rotation_euler',frame=f0+k)
        if p.z>.012:
            v.z=max(v.z-9.8/15,-.55);v.x*=.93;v.y*=.93;p=p+v/15;p.x+=.014*math.sin(k*.35+i)
            if p.z<=.012:p.z=.012;sp=[0,0,0];r0=[0,0,r0[2]]
    K.interp(o)

MY=(4.86,5.22,5.58,5.94);M=[O[f'点钞机{i}'] for i in(1,2,3,4)]
for o,y in zip(M,MY):o.location.y=y;o.rotation_euler.z=rad(90)+(o.rotation_euler.z-rad(90))*.6
PATH=[(0,-.020,.117,-1.38,0),(1,-.026,.113,-1.28,1),(2,-.036,.106,-1.08,1),(3,-.046,.097,-.86,1),(4,-.056,.087,-.62,1),(5,-.063,.077,-.44,1),(6,-.067,.071,-.42,1),(7,-.067,.066,-.42,0),(8,-.020,.117,-1.38,0)]
for mi,m in enumerate(M):
    for i in range(4):
        o=O[f'点钞机{mi+1}_飞钞{i}'];o.animation_data_clear();o.hide_render=o.hide_viewport=False;ph=1+i*2+mi;jz=R.gauss(0,.05);jx=R.gauss(0,.002);jr=R.gauss(0,.06)
        for t,y,z,a,s in PATH:
            o.location=(jx,y,z);o.rotation_euler=(a+jr*(1 if 0<t<5 else 0),0,jz*(t%8)/6);o.scale=(max(s,.001),)*3
            for q in('location','rotation_euler','scale'):o.keyframe_insert(q,frame=ph+t)
        K.interp(o)
        for c in K.curves(o):c.modifiers.new('CYCLES')
SEG=dict(zip('abcdefg',[(0,1,'h'),(1,.5,'v'),(1,-.5,'v'),(0,-1,'h'),(-1,-.5,'v'),(-1,.5,'v'),(0,0,'h')]));NUM=['abcdef','bc','abged','abgcd','fgbc','afgcd','afgedc','abc','abcdefg','abcdfg']
led=K.mat('数码红',(.9,.05,.02),.4,emit=2.6,emit_color=(1,.07,.02));off=K.mat('数码灭',(.03,.008,.008),.3);glass=K.mat('数码窗',(.006,.006,.008),.10,coat=.6)
def segmesh(n,segs,m,z,h=.0155,w=.0080,t=.0019):
    v=[];f=[]
    for s in segs:
        x,y,k=SEG[s];cx,cy=x*w,y*h;L=(w if k=='h' else h/2)-.0007
        pts=[(-L,0),(-L+t,t),(L-t,t),(L,0),(L-t,-t),(-L+t,-t)]
        if k=='v':pts=[(b,a) for a,b in pts][::-1]
        b=len(v);v+=[(cx+a+(cy+c)*.12,cy+c,z) for a,c in pts];f.append(tuple(range(b,b+6))[::-1])
    me=D.meshes.new(n);me.from_pydata(v,[],f);me.materials.append(m);me.update();return me
DG=[segmesh(f'数{i}',NUM[i],led,.0012) for i in range(10)];D8=segmesh('数底',list('abcdefg'),off,.0010)
FR=Matrix.Translation((-.035,-.0195,.1585))@Matrix.Rotation(rad(38),4,'X')
def on(m,me,x,n):
    o=link(O.new(n,me));o.parent=m;o.matrix_local=FR@Matrix.Translation((x,0,0));return o
wm=D.meshes.new('数码窗');wm.from_pydata([(-.0425,-.021,.0008),(.0425,-.021,.0008),(.0425,.021,.0008),(-.0425,.021,.0008)],[],[(0,1,2,3)]);wm.materials.append(glass)
for mi,m in enumerate(M):
    on(m,wm,0,'数码窗');o0=(3,17,31,44)[mi]
    def cnt(f):return min(100,((f//2)+o0-101)%112)
    for p,px in enumerate((-.024,0,.024)):
        on(m,D8,px,'数底');dg=[on(m,DG[k],px,f'数_{mi}_{p}_{k}') for k in range(10)];keys=[[(1,False)] for _ in dg];last=None
        for f in range(1,N+1):
            c=cnt(f);k=(c//(100,10,1)[p])%10
            if (p==0 and c<100) or (p==1 and c<10):k=None
            if k!=last:
                if last is not None:keys[last].append((f,False))
                if k is not None:keys[k].append((f,True))
                last=k
        for o,q in zip(dg,keys):
            q=dict(q);K.vis(o,sorted(q.items()))

bpy.context.view_layer.update()
def shift(names,src,dst,rz=0,dz_=0):
    A=Matrix.Translation(Vector((*dst,dz_)))@Matrix.Rotation(rad(rz),4,'Z')@Matrix.Translation(-Vector((*src,0)))
    for o in names:o.matrix_world=A@o.matrix_world
shift([o for o in O if o.name in('账本','账本底','圆珠笔')],(-1.35,5.18),(2.49,6.27),12)
shift([o for o in O if o.name=='计算器' or o.name=='计算器屏' or o.name=='键' or o.name.startswith('键.')],(-1.05,2.80),(2.575,6.20),-16,.0205)
shift([o for o in O if o.name.startswith('散橡皮筋')],(2.62,4.80),(2.655,6.125))
for o in O:
    p=W.get(o.name)
    if p and o.type=='MESH' and o.parent is None and .86<p.z<1.0 and p.x>1.9 and p.x<2.9:
        if o.name.startswith('钱捆') and p.y>6.05:hide(o)
        if o.name.startswith('一次性杯'):hide(o)
def lathe(n,prof,m,at,seg=48):
    v=[(r*math.cos(2*math.pi*i/seg),r*math.sin(2*math.pi*i/seg),z) for r,z in prof for i in range(seg)];f=[(j*seg+i,j*seg+(i+1)%seg,(j+1)*seg+(i+1)%seg,(j+1)*seg+i) for j in range(len(prof)-1) for i in range(seg)]
    o=K.mesh(n,v,f,m,True);o.location=at;return o
CUP=(2.335,6.345,.8815);paper=K.mat('纸杯白',(.80,.79,.75),.62)
lathe('佟瑶的纸杯',[(.001,.004),(.0275,.004),(.028,0),(.0375,.090),(.0385,.0915),(.0392,.0935),(.0385,.0955),(.0372,.0945),(.0365,.090),(.0274,.008)],paper,CUP)
lathe('杯里的茶',[(.0352,.076),(.0001,.076)],K.mat('杯里的茶',(.10,.045,.012),.05,coat=1),CUP)

lm=K.mat('口红',(.42,.012,.03),.42,coat=.25);t=lm.node_tree;L=t.links.new;p=t.nodes['Principled BSDF'];uv=t.nodes.new('ShaderNodeAttribute');uv.attribute_name='lip';nz=t.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=1;nz.inputs['Detail'].default_value=3;mr=t.nodes.new('ShaderNodeMapRange')
for i,v in((1,.36),(2,.50),(3,0),(4,.95)):mr.inputs[i].default_value=v
L(uv.outputs['Vector'],nz.inputs['Vector']);L(nz.outputs[0],mr.inputs[0]);L(mr.outputs[0],p.inputs['Alpha'])
def lips():
    v=[];f=[];a=[];n=40;m=8;th0=math.atan2(-.50,.27)
    for part in(0,1):
        b=len(v)
        for i in range(n+1):
            s=-1+2*i/n;e=max(0,1-abs(s)**2.4)
            if part==0:lo=.0800+.0016*s*s;hi=lo+e*(.0075-.0018*math.exp(-(s/.16)**2))
            else:hi=.0785+.0016*s*s;lo=hi-e*.0118
            for j in range(m+1):
                z=lo+(hi-lo)*j/m;r=.028+(.0095)*z/.090+.00025;th=th0+s*.56+.05*(z-.08)/.01;v.append((r*math.cos(th),r*math.sin(th),z));a.append((s*17,z*170,part*5.))
        f+=[(b+i*(m+1)+j,b+(i+1)*(m+1)+j,b+(i+1)*(m+1)+j+1,b+i*(m+1)+j+1) for i in range(n) for j in range(m)]
    o=K.mesh('口红印',v,f,lm,True);at=o.data.attributes.new('lip','FLOAT_VECTOR','POINT');at.data.foreach_set('vector',np.array(a,'f4').ravel());o.location=CUP
lips();K.steam('纸杯热气',(CUP[0],CUP[1],CUP[2]+.08),h=.20,r=.03,density=9,frames=N,seed=5)

def lamp(i):return next(c for c in O[f'日光灯{i}'].children if c.type=='LIGHT')
base=[lamp(i) for i in range(8)];E0=[b.data.energy for b in base]
tl=K.look(N)
for i,k in {0:.16,1:.55,2:.10,4:.10,5:.12,6:.09,7:.10}.items():
    if i!=5:base[i].data.energy=E0[i]*k
K.key(base[1].data,'energy',[(1,E0[1]*.55),(200,E0[1]*.55),(330,E0[1]*.12)])
K.key(base[3].data,'energy',[(1,E0[3]*.95),(352,E0[3]*.95),(420,E0[3]*.12)])
def tube(i,name,e):
    q=[c for c in O[f'日光灯{i}'].children if c.name.startswith('灯管') and '端' not in c.name];m=q[0].data.materials[0].copy();m.name=name;b=m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'];b.default_value=e
    for c in q:c.data=c.data.copy();c.data.materials[0]=m
for i in(0,2,4,6,7):tube(i,f'灯管暗{i}',.8)

TW=378;e=tl.data.energy*1.9;K.key(tl.data,'energy',[(f,e*v) for f,v in((1,.10),(TW-10,.9),(TW-8,.12),(TW-3,.65),(TW-2,.15),(TW+1,1.1),(TW+4,.85),(TW+6,1),(TW+71,.8),(TW+73,1))],'CONSTANT')
def area(n,at,to,size,e,col=(.93,1,.97),keys=None):
    l=D.lights.new(n,'AREA');l.energy=e;l.color=col;l.size=size;o=link(O.new(n,l));o.location=at;o.rotation_euler=(Vector(to)-Vector(at)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False
    if keys:K.key(l,'energy',keys,'LINEAR')
    return o

wl=area('门里冲出来的光',(1.80,1.7,1.75),(2.0,-1.0,1.0),.22,0,(.90,1,.98),[(1,900),(5,700),(11,460),(19,230),(32,100),(48,50),(72,0)]);wl.data.spread=rad(70)
hz=D.materials.new('楼梯间的灰');hz.use_nodes=True;t=hz.node_tree;t.nodes.clear();a=t.nodes.new('ShaderNodeOutputMaterial');b=t.nodes.new('ShaderNodeVolumeScatter');b.inputs['Density'].default_value=.085;b.inputs['Anisotropy'].default_value=.45;t.links.new(b.outputs[0],a.inputs['Volume'])
x0,x1,y0,y1,z0,z1=1.4,2.7,-3.4,-.005,.0,2.9;hb=K.mesh('楼梯间的灰',[(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],hz);K.vis(hb,[(1,True),(56,False)])
def fade(o):K.key(o.data,'energy',[(1,o.data.energy),(352,o.data.energy),(410,0)],'LINEAR')
for o in(area('走钞背光',(1.35,5.45,1.95),(2.40,5.45,.98),.9,34,(.88,.97,1)),area('佟瑶侧光',(3.35,6.75,1.75),(2.45,6.3,.9),.35,7,(1,.93,.82)),area('出钞口的光',(3.15,5.2,1.55),(2.36,5.35,.96),.5,11,(.93,1,.98))):fade(o)
area('筐上的光',(2.9,1.6,2.0),(1.6,2.0,.3),.45,0,(.95,1,.97),[(1,16),(150,16),(200,0)])
O['楼梯口灯'].data.energy=14
K.steam('翁老板的茶气',(.17,10.37,.80),h=.22,r=.03,density=9,frames=N,seed=9)

cam=K.camera(N,[
 (1,(2.03,-1.28,1.12),(1.95,0,1.10),24),
 (20,(2.01,-.90,.98),(1.95,1.0,.80),24),
 (42,(2.02,.02,.60),(1.80,1.4,.34),25),
 (62,(2.05,.58,.40),(1.62,1.45,.27),27),
 (92,(2.06,1.10,.36),(1.60,1.95,.27),28),
 (124,(2.08,1.72,.37),(1.66,2.60,.29),28),
 (152,(2.16,2.35,.50),(2.10,3.65,.50),28,(2.1,3.45,.5)),
 (180,(2.36,3.10,.96),(2.30,4.7,.86),29),
 (202,(2.64,4.35,1.07),(2.35,4.72,.985),34),
 (247,(2.645,4.98,1.025),(2.345,5.18,.985),36),
 (284,(2.635,5.50,1.02),(2.35,5.74,.985),36),
 (308,(2.60,5.72,1.10),(2.47,6.34,.925),36),
 (350,(2.55,5.80,1.15),(2.46,6.37,.925),38),
 (374,(2.42,6.10,1.27),(.62,10.9,.92),35,(.2,10.9,.9)),
 (430,(1.70,6.95,1.24),(.20,10.9,.84),35),
 (N,(.32,8.40,1.12),(.15,10.95,.80),35)],shake=.7,fstop=2.8,seed=12)
for f,v in((1,3.5),(165,3.5),(202,3),(287,3),(310,5.6),(350,5.6),(374,3),(N,2.8)):cam.data.dof.aperture_fstop=v;cam.data.keyframe_insert('dof.aperture_fstop',frame=f)

K.T.narr('12月30日，一天收进来的现金：230万美元。',88,224)
K.T.name_card('佟瑶',start=296,end=408,title='佟瑶　翁老板的儿媳妇，管地下室的账')
K.T.narr('翁老板收毒贩的美元，再卖给想买房的人。',418,534)
K.T.finish(cam)
