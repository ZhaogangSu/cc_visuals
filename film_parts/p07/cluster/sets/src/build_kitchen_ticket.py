"""render script"""
import bpy,bmesh,sys,math,random,json,os
from mathutils import Vector as V
DL,TX,OUT=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene;R=random.Random(8)
w=bpy.data.worlds.new('W');S.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.030,.022,.018,1);w.node_tree.nodes['Background'].inputs[1].default_value=.25
C=bpy.data.collections.new('厨房');S.collection.children.link(C)
def img(p,nc=False):
    i=bpy.data.images.load(p,check_existing=True)
    if nc: i.colorspace_settings.name='Non-Color'
    return i
def mat(n,rgb=(.5,.5,.5),rough=.5,metal=0,emit=0,ecol=None,coat=0):
    m=bpy.data.materials.new(n);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF'].inputs;p['Base Color'].default_value=(*rgb,1);p['Roughness'].default_value=rough;p['Metallic'].default_value=metal;p['Coat Weight'].default_value=coat
    p['Emission Color'].default_value=(*(ecol or rgb),1);p['Emission Strength'].default_value=emit;return m
def nd(m,t,**k):
    n=m.node_tree.nodes.new(t)
    for a,b in k.items(): setattr(n,a,b)
    return n
def dirty(m,scale=3,fp=.35,lo=.22,hi=.42,brushed=True,axis=(1,1,1),smear=.25,tint=.06):
    """render script"""
    nt=m.node_tree;L=nt.links;P=nt.nodes['Principled BSDF'];tc=nd(m,'ShaderNodeTexCoord');geo=nd(m,'ShaderNodeNewGeometry')
    def tex(f,s):
        mp=nd(m,'ShaderNodeMapping');mp.inputs['Scale'].default_value=[s*a for a in axis] if 'Metal' in f else (s,)*3;L.new(geo.outputs['Position'],mp.inputs[0])
        t=nd(m,'ShaderNodeTexImage',image=img(DL+'/'+f,True),projection='BOX',projection_blend=.2);L.new(mp.outputs[0],t.inputs[0]);return t
    def math_(op,a,b):
        q=nd(m,'ShaderNodeMath',operation=op)
        for i,x in enumerate((a,b)):
            if isinstance(x,(int,float)): q.inputs[i].default_value=x
            else: L.new(x,q.inputs[i])
        return q.outputs[0]
    n=nd(m,'ShaderNodeTexNoise');n.inputs['Scale'].default_value=9;n.inputs['Detail'].default_value=6;L.new(geo.outputs['Position'],n.inputs['Vector'])
    r=math_('ADD',lo,math_('MULTIPLY',n.outputs[0],hi-lo))
    if brushed: b=tex('Metal009_1K-JPG_Roughness.jpg',scale*1.7);r=math_('ADD',r,math_('MULTIPLY',math_('SUBTRACT',b.outputs[0],.45),.5))
    f=tex('Fingerprints002_1K-JPG_Opacity.jpg',scale);r=math_('ADD',r,math_('MULTIPLY',f.outputs[0],fp))
    s=tex('Smear005_1K-JPG_Opacity.jpg',scale*.6);r=math_('ADD',r,math_('MULTIPLY',s.outputs[0],smear));L.new(r,P.inputs['Roughness'])
    bp=nd(m,'ShaderNodeBump');bp.inputs['Strength'].default_value=.12;bp.inputs['Distance'].default_value=.0006;L.new((b if brushed else n).outputs[0],bp.inputs['Height']);L.new(bp.outputs[0],P.inputs['Normal'])
    c=P.inputs['Base Color'].default_value[:];mx=nd(m,'ShaderNodeMix',data_type='RGBA');mx.inputs[6].default_value=c;mx.inputs[7].default_value=(c[0]*.75+tint,c[1]*.68+tint*.6,c[2]*.55,1);L.new(math_('MULTIPLY',n.outputs[0],n.outputs[0]),mx.inputs[0]);L.new(mx.outputs[2],P.inputs['Base Color']);return m
STEEL=dirty(mat('不锈钢',(.60,.59,.57),.3,1),3.2);STEELD=dirty(mat('不锈钢_旧',(.36,.35,.34),.4,1),2,.3,.3,.55)
ALU=dirty(mat('铝合金条',(.74,.74,.74),.35,1),6,.2,.3,.45,smear=.1)
BLK=dirty(mat('黑塑料',(.022,.022,.024),.4),7,.32,.33,.45,False,smear=.3,tint=.01);BLK2=mat('黑塑料_内',(.008,.008,.009),.6)
IRON=mat('铸铁',(.018,.017,.016),.65,.3);TILEM=mat('瓷砖',(.6,.6,.6),.25);COP=dirty(mat('紫铜',(.78,.33,.16),.25,1),3,.3,.16,.36,False)
WHITE=mat('白瓷',(.78,.76,.72),.15,coat=.5);RUB=mat('橡胶',(.02,.02,.02),.8);RED=mat('红塑料',(.45,.02,.015),.35);SCREW=mat('铆钉',(.5,.49,.47),.3,1);BRASS=mat('黄铜',(.75,.5,.2),.22,1)
def add(me,n,m=None,loc=(0,0,0),rot=(0,0,0),par=None,smooth=False):
    o=bpy.data.objects.new(n,me);C.objects.link(o);o.location=loc;o.rotation_euler=rot;o.parent=par
    if m and not me.materials: me.materials.append(m)
    if smooth: me.shade_smooth()
    return o
def bev(o,w=.002,s=3): b=o.modifiers.new('b','BEVEL');b.width=w;b.segments=s;b.limit_method='ANGLE';b.harden_normals=False;o.data.shade_smooth();return o
def box(n,x,y,z,m,b=.002,rot=(0,0,0)):
    """render script"""
    me=bpy.data.meshes.new(n);c=[(p[0]+p[1])/2 for p in(x,y,z)];h=[(p[1]-p[0])/2 for p in(x,y,z)]
    me.from_pydata([(a*h[0],bb*h[1],d*h[2]) for a in(-1,1) for bb in(-1,1) for d in(-1,1)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)])
    o=add(me,n,m,c,rot);return bev(o,b) if b else o
def prof(n,pts,x0,x1,m,b=.002):
    """render script"""
    k=len(pts);me=bpy.data.meshes.new(n);me.from_pydata([(x,*p) for x in(x0,x1) for p in pts],[],[tuple(range(k)),tuple(range(2*k-1,k-1,-1))]+[(i,i+k,(i+1)%k+k,(i+1)%k) for i in range(k)])
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free();o=add(me,n,m);return bev(o,b) if b else o
def lathe(n,pts,m,loc=(0,0,0),rot=(0,0,0),seg=40):
    me=bpy.data.meshes.new(n);k=len(pts);v=[(r*math.cos(2*math.pi*i/seg),r*math.sin(2*math.pi*i/seg),z) for i in range(seg) for r,z in pts]
    me.from_pydata(v,[],[(i*k+j,((i+1)%seg)*k+j,((i+1)%seg)*k+j+1,i*k+j+1) for i in range(seg) for j in range(k-1)]);bm=bmesh.new();bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-6);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free();return add(me,n,m,loc,rot,smooth=True)
def cyl(n,a,b,r,m,seg=20):
    a,b=V(a),V(b);d=b-a;o=lathe(n,[(0,0),(r*.9,0),(r,r*.1),(r,d.length-r*.1),(r*.9,d.length),(0,d.length)],m,a,seg=seg);o.rotation_euler=d.to_track_quat('Z','Y').to_euler();return o
def tube(n,pts,r,m):
    c=bpy.data.curves.new(n,'CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=4;s=c.splines.new('BEZIER');s.bezier_points.add(len(pts)-1)
    for q,p in zip(s.bezier_points,pts): q.co=p;q.handle_left_type=q.handle_right_type='AUTO'
    return add(c,n,m)
def rivet(x,y,z,ax='y',r=.0055):
    o=lathe('铆钉',[(0,.0022),(r*.5,.0020),(r*.85,.0011),(r,0)],SCREW,(x,y,z),(math.pi/2,0,0) if ax=='y' else (0,0,0),16)

prof('架板',[(-.002,1.380),(-.002,1.416),(.004,1.42),(.42,1.42),(.42,1.38),(.41,1.38),(.41,1.408),(.012,1.408),(.012,1.380)],-1.3,1.3,STEEL,.0015)
for x in(-.86,.86):
    for y in(.03,.38): box('立柱',(x-.019,x+.019),(y-.019,y+.019),(.92,1.95),STEELD,.003)
    box('角码',(x-.05,x+.05),(-.006,-.002),(1.386,1.414),STEEL,.001)
    for dx in(-.034,.034): rivet(x+dx,-.006,1.40)
for i in range(9):
    if abs(-1.1+i*.275)>.12: rivet(-1.1+i*.275,.03,1.42,'z')
for i in range(6): rivet(-.42+i*.168,-.0275,1.3985)
prof('夹单条',[(-.004,1.413),(-.022,1.413),(-.0275,1.408),(-.0275,1.388),(-.020,1.379),(-.017,1.379),(-.021,1.390),(-.021,1.405),(-.004,1.407)],-.80,.80,ALU,.0008)
for x in(-.80,.80): box('夹单条堵头',(x-.004,x+.004),(-.029,-.003),(1.377,1.4145),BLK,.001)
box('架面高光条',(-1.3,1.3),(.405,.42),(1.42,1.47),STEEL,.002)

Z=1.4235;BEFORE=set(C.objects)
for x in(-.058,.058):
    for y in(.02,.18): lathe('脚垫',[(0,0),(.008,0),(.008,.004)],RUB,(x,y,1.42),seg=16)
prof('打印机_下壳',[(.004,Z),(0,Z+.004),(0,Z+.106),(.012,Z+.106),(.012,Z+.119),(.195,Z+.119),(.195,Z)],-.0725,.0725,BLK,.0022)
prof('打印机_上盖',[(.001,Z+.1215),(.004,Z+.128),(.022,Z+.1465),(.030,Z+.148),(.185,Z+.148),(.195,Z+.138),(.195,Z+.1215)],-.0725,.0725,BLK,.003)
for s in(-1,1): box('出纸口_颊',tuple(sorted((s*.0435,s*.0722))),(.0008,.02),(Z+.1055,Z+.121),BLK,.0012)
box('出纸口_内',(-.0435,.0435),(.0118,.02),(Z+.106,Z+.121),BLK2,0)
v=[];f=[];n=58
for i in range(n+1):
    x=-.0425+.085*i/n;t=0 if i%2 else .0016;v+=[(x,.0035,Z+.1213),(x,-.0012-t*.5,Z+.1190-t*.55)]
f=[(2*i,2*i+2,2*i+3,2*i+1) for i in range(n)];me=bpy.data.meshes.new('撕纸刀');me.from_pydata(v,[],f);o=add(me,'撕纸刀',SCREW);q=o.modifiers.new('s','SOLIDIFY');q.thickness=.0005
box('面板',(-.066,-.049),(-.0008,.002),(Z+.022,Z+.092),mat('面板黑亮',(.012,.012,.014),.12,coat=1),.0006)
for i,(c,e,n) in enumerate([((.02,1,.18),14,'LED_电源'),((1,.25,.01),0,'LED_缺纸'),((1,.02,.01),0,'LED_错误')]):
    lathe(n,[(0,.0012),(.0014,.0010),(.0020,0)],mat(n,tuple(.25*a for a in c),.3,emit=e,ecol=c),(-.0575,-.0008,Z+.082-i*.013),(math.pi/2,0,0),16)
LBL=mat('印字灰',(.34,.34,.35),.6)
for i,tt in enumerate(('POWER','PAPER','ERROR','FEED')):
    c=bpy.data.curves.new('印字','FONT');c.body=tt;c.size=.0026;c.align_x='LEFT';add(c,'印字',LBL,(-.0535 if i<3 else -.0615,-.00095,Z+((.0812-i*.013) if i<3 else .0225)),(math.pi/2,0,0))
box('进纸键',(-.0625,-.0525),(-.0022,.001),(Z+.028,Z+.040),mat('灰键',(.10,.10,.105),.5),.0012)
for i in range(7): box('散热缝',(.0722,.0729),(.06+i*.013,.066+i*.013),(Z+.03,Z+.08),BLK2,0)
box('开盖扳手',(.0715,.0755),(.045,.078),(Z+.112,Z+.130),BLK,.0015)
tube('电源线',[(.03,.19,Z+.02),(.04,.24,Z+.012),(.12,.30,1.4245),(.30,.36,1.4245),(.42,.39,1.4245),(.46,.425,1.40),(.47,.43,1.2)],.0028,RUB)
tube('网线',[(-.02,.19,Z+.02),(-.05,.25,1.4245),(-.2,.31,1.4245),(-.5,.37,1.4245),(-.7,.40,1.4245)],.0025,mat('网线蓝',(.03,.08,.22),.5))

nt=BLK.node_tree;P_=nt.nodes['Principled BSDF'];old=P_.inputs['Normal'].links[0].from_node;gt=nd(BLK,'ShaderNodeNewGeometry');gn=nd(BLK,'ShaderNodeTexNoise');gn.inputs['Scale'].default_value=1500;gn.inputs['Detail'].default_value=1;nt.links.new(gt.outputs['Position'],gn.inputs['Vector']);gb=nd(BLK,'ShaderNodeBump');gb.inputs['Strength'].default_value=.35;gb.inputs['Distance'].default_value=.00012;nt.links.new(gn.outputs[0],gb.inputs['Height']);nt.links.new(gb.outputs[0],old.inputs['Normal'])
for z in(Z+.0165,Z+.0985): box('面板凹线',(-.0465,.0665),(-.0002,.0006),(z,z+.0007),BLK2,0)
for x in(-.0465,.0658): box('面板凹线',(x,x+.0007),(-.0002,.0006),(Z+.0165,Z+.0992),BLK2,0)
for sx in(-1,1):
    box('分模线',tuple(sorted((sx*.0722,sx*.0727))),(.004,.19),(Z+.058,Z+.0586),BLK2,0)
    for y in(.03,.165): lathe('螺丝',[(0,-.0002),(.0022,-.0002),(.0026,.0006),(.0030,0)],SCREW,(sx*.0726,y,Z+.018),(0,sx*math.pi/2,0),16)
box('规格贴纸',(.0724,.0727),(.10,.155),(Z+.066,Z+.10),mat('贴纸银',(.42,.42,.41),.4,.3),0)
SAUCE=mat('溅的酱汁',(.10,.022,.006),.25,coat=.6);DROP=mat('水珠',(.8,.8,.8),.05,coat=1);DROP.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value=1;R2=random.Random(31)
def splat(x,z,r,m,h=.25,drip=0):
    k=18;a0=[r*R2.uniform(.75,1.2) for _ in range(k)];v=[(x,-.0002-r*h,z)];f=[]
    for q,(rr,hh) in enumerate(((.55,.8),(.85,.45),(1,0))):
        for i in range(k):
            t=6.2832*i/k;dz=math.sin(t)*a0[i]*rr;v.append((x+math.cos(t)*a0[i]*rr*(.8 if drip and dz<0 else 1),-.0002-r*h*hh,z+dz*(1+(drip if math.sin(t)<-.6 else 0))))
    f=[(0,1+i,1+(i+1)%k) for i in range(k)]+[(1+q*k+i,1+(q+1)*k+i,1+(q+1)*k+(i+1)%k,1+q*k+(i+1)%k) for q in range(2) for i in range(k)]
    me=bpy.data.meshes.new('溅点');me.from_pydata(v,[],f);add(me,'溅点',m,smooth=True)
for i in range(46):
    c=R2.random();splat(.050+R2.gauss(0,.012) if c<.7 else R2.uniform(-.07,.07),Z+.05+R2.gauss(0,.022) if c<.7 else Z+R2.uniform(.01,.10),abs(R2.gauss(0,.0007))+.00022,SAUCE if c<.75 else DROP,.35,R2.choice((0,0,0,2.5)))

L=nt.links;pr=P_.inputs
def q_(t,**k): return nd(BLK,t,**k)
def qm(op,a,b=0):
    n=q_('ShaderNodeMath',operation=op,use_clamp=op in('ADD','MULTIPLY'))
    for i,x in enumerate((a,b)):
        if isinstance(x,(int,float)): n.inputs[i].default_value=x
        else: L.new(x,n.inputs[i])
    return n.outputs[0]
def qs(x,a,b,lo=0,hi=1):
    n=q_('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');L.new(x,n.inputs[0])
    for i,v in enumerate((a,b,lo,hi)): n.inputs[i+1].default_value=v
    return n.outputs[0]
def qn(sc,det=5,dist=0):
    n=q_('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;n.inputs['Distortion'].default_value=dist;L.new(gt.outputs['Position'],n.inputs['Vector']);return n.outputs[0]
bv=q_('ShaderNodeBevel');bv.samples=6;bv.inputs[0].default_value=.0035;dt=q_('ShaderNodeVectorMath',operation='DOT_PRODUCT');L.new(bv.outputs[0],dt.inputs[0]);L.new(gt.outputs['Normal'],dt.inputs[1]);worn=qm('MULTIPLY',qs(dt.outputs['Value'],.985,.90),qs(qn(38,6,.4),.36,.62))
ao=q_('ShaderNodeAmbientOcclusion');ao.samples=6;ao.inputs['Distance'].default_value=.006;sep=q_('ShaderNodeSeparateXYZ');L.new(gt.outputs['Normal'],sep.inputs[0])
flour=qm('ADD',qm('MULTIPLY',qs(ao.outputs['AO'],.80,.50),qs(qn(60,5),.45,.66)),qm('MULTIPLY',qm('MULTIPLY',qs(sep.outputs[2],.5,.95),qs(qn(22,8,.8),.50,.72)),.42))
fpt=q_('ShaderNodeTexImage',image=img(DL+'/Fingerprints002_1K-JPG_Opacity.jpg',True),projection='BOX',projection_blend=.1);mpf=q_('ShaderNodeMapping');mpf.inputs['Scale'].default_value=(9.5,)*3;mpf.inputs['Location'].default_value=(.31,.12,.47);L.new(gt.outputs['Position'],mpf.inputs[0]);L.new(mpf.outputs[0],fpt.inputs[0])
hand=qm('MULTIPLY',qs(fpt.outputs[0],.10,.55),qs(qn(13,3,.6),.40,.58))
def qc(f,a,col):
    n=q_('ShaderNodeMix',data_type='RGBA');L.new(f,n.inputs[0]);L.new(a,n.inputs[6]);n.inputs[7].default_value=col;return n.outputs[2]
bc=pr['Base Color'].links[0].from_socket;bc=qc(qm('MULTIPLY',hand,.55),bc,(.060,.052,.040,1));bc=qc(qm('MULTIPLY',worn,.85),bc,(.115,.112,.108,1));bc=qc(qm('MULTIPLY',flour,.8),bc,(.50,.47,.41,1));L.new(bc,pr['Base Color'])
r0=pr['Roughness'].links[0].from_socket;r1=qm('SUBTRACT',r0,qm('MULTIPLY',worn,.18));r1=qm('ADD',r1,qm('MULTIPLY',hand,.22));r1=qm('ADD',r1,qm('MULTIPLY',flour,.5));L.new(r1,pr['Roughness'])
GUM=mat('残胶',(.10,.092,.075),.75);FUZ=mat('残纸',(.38,.36,.31),.95);R3=random.Random(77)
def rag(x,z,w1,h1,m,y,j_):
    k=64;pt=[]
    for i in range(k):
        t=i/k*4;e=int(t);u=t-e;px,pz=((u,0),(1,u),(1-u,1),(0,1-u))[e];pt.append((x+(px-.5)*w1+R3.gauss(0,j_),y,z+(pz-.5)*h1+R3.gauss(0,j_)))
    me=bpy.data.meshes.new('残胶');me.from_pydata([(x,y,z)]+pt,[],[(0,1+i,1+(i+1)%k) for i in range(k)]);add(me,'残胶',m)
rag(-.018,Z+.040,.036,.021,GUM,-.00035,.0005);rag(-.026,Z+.0445,.018,.010,FUZ,-.0005,.0011);rag(-.007,Z+.0335,.011,.005,FUZ,-.0005,.0008);rag(-.030,Z+.0335,.007,.004,FUZ,-.0005,.0007)
PRN=bpy.data.objects.new('PRINTER',None);C.objects.link(PRN);PRN.location=(0,-.010,0)
for o in set(C.objects)-BEFORE-{PRN}: o.parent=PRN

art=json.load(open(TX+'/art.json'))
def paper_mat(n,f,tr=.30):
    m=mat('纸_'+n,(.9,.9,.88),.42);nt=m.node_tree;P=nt.nodes['Principled BSDF'];L=nt.links;t=nd(m,'ShaderNodeTexImage',image=img(TX+'/'+f),extension='CLIP')
    L.new(t.outputs[0],P.inputs['Base Color']);P.inputs['Specular IOR Level'].default_value=.35;T=nd(m,'ShaderNodeBsdfTranslucent');L.new(t.outputs[0],T.inputs[0])
    a=nd(m,'ShaderNodeMixShader');a.inputs[0].default_value=tr;L.new(P.outputs[0],a.inputs[1]);L.new(T.outputs[0],a.inputs[2]);b=nd(m,'ShaderNodeMixShader');L.new(t.outputs[1],b.inputs[0]);L.new(nd(m,'ShaderNodeBsdfTransparent').outputs[0],b.inputs[1]);L.new(a.outputs[0],b.inputs[2])
    nz=nd(m,'ShaderNodeTexNoise');nz.inputs['Scale'].default_value=9;nz.inputs['Detail'].default_value=5;uvn=nd(m,'ShaderNodeTexCoord');mv=nd(m,'ShaderNodeMapping');mv.inputs['Scale'].default_value=(1,6,1);L.new(uvn.outputs['UV'],mv.inputs[0]);L.new(mv.outputs[0],nz.inputs['Vector']);rr=nd(m,'ShaderNodeMapRange');rr.inputs[3].default_value=.30;rr.inputs[4].default_value=.55;L.new(nz.outputs[0],rr.inputs[0]);L.new(rr.outputs[0],P.inputs['Roughness']);pn=nd(m,'ShaderNodeTexImage',image=img(DL+'/Paper001_1K-JPG_NormalGL.jpg',True));L.new(mv.outputs[0],pn.inputs[0]);nn_=nd(m,'ShaderNodeNormalMap');nn_.inputs[0].default_value=.5;L.new(pn.outputs[0],nn_.inputs[1]);bp=nd(m,'ShaderNodeBump');bp.inputs['Strength'].default_value=.25;bp.inputs['Distance'].default_value=.001;L.new(nz.outputs[0],bp.inputs['Height']);L.new(nn_.outputs[0],bp.inputs['Normal']);L.new(bp.outputs[0],P.inputs['Normal'])
    L.new(b.outputs[0],[x for x in nt.nodes if x.type=='OUTPUT_MATERIAL'][0].inputs[0]);return m
def strip(n,Ln,N,M,fn,m,**k):
    me=bpy.data.meshes.new(n);me.from_pydata([fn(j/N*Ln,-.04+.08*i/M) for j in range(N+1) for i in range(M+1)],[],[(j*(M+1)+i,j*(M+1)+i+1,(j+1)*(M+1)+i+1,(j+1)*(M+1)+i) for j in range(N) for i in range(M)])
    uv=me.uv_layers.new(name='UV')
    for l in me.loops: j,i=divmod(l.vertex_index,M+1);uv.data[l.index].uv=(i/M,j/N)
    return add(me,n,m,smooth=True,**k)
PL=art['ticket']['len'];o=strip('PAPER',PL,300,8,lambda u,x:(x,-.03,1.1+u),paper_mat('小票','ticket.png'));o['len']=PL;o['N']=300;o['M']=8;o['rows']=json.dumps(art['ticket']['rows']);o['slot']=(0,.002,Z+.1135)

pm=[paper_mat(f'旧{i}',f'old{i}.png',.3) for i in range(3)]
for k,x in enumerate((-.13,-.235,-.33,-.45,-.56,-.70,.56,.63,.70,.76)):
    i=k%3;Ln=art[f'old{i}']['len'];c=R.uniform(-3.5,5);y0=R.uniform(-.001,.001)
    e=bpy.data.objects.new(f'TICKET_{k}',None);C.objects.link(e);e.empty_display_size=.03;e.location=(x,-.0225+y0,1.386);e.rotation_euler=(0,R.uniform(-.09,.09),R.uniform(-.12,.12));e.scale=(.92,1,1)
    strip(f'旧单_{k}',Ln,16,4,lambda u,xx:(xx,-c*(Ln-u)**2*.5-6*xx*xx*(Ln-u)*2,-(Ln-u)+.012),pm[i],par=e)

for i in range(9):
    x=R.uniform(-.78,.78);w1=R.uniform(.006,.022);l1=R.uniform(.004,.013);me=bpy.data.meshes.new('纸角');me.from_pydata([(-w1,0,0),(w1,0,0),(w1*R.uniform(-.2,.9),-.002,-l1),(-w1*R.uniform(.1,.9),-.001,-l1*R.uniform(.3,1))],[],[(0,3,2,1)]);add(me,'纸角',mat('碎纸',(.80,.77,.70),.7) if i==0 else bpy.data.materials['碎纸'],(x if abs(x)>.07 else x+.2,-.0235,1.3805),(0,0,R.uniform(-.1,.1)))
TAPE=mat('旧胶带',(.55,.42,.20),.35,coat=.4)
for x,a in((.155,.06),(-.52,-.1)): box('胶带',(x-.026,x+.026),(.018,.036),(1.4201,1.4204),TAPE,0,(0,0,a))

def gltf(a,loc,rot=0,h=None,tilt=(0,0)):
    b=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=f'{DL}/{a}/m.gltf');new=[o for o in bpy.data.objects if o not in b];r=bpy.data.objects.new(a,None);C.objects.link(r);bpy.context.view_layer.update();P=[o.matrix_world@V(c) for o in new if o.type=='MESH' for c in o.bound_box];z0=min(p.z for p in P);H=max(p.z for p in P)-z0
    cx=(max(p.x for p in P)+min(p.x for p in P))/2;cy=(max(p.y for p in P)+min(p.y for p in P))/2
    for o in new:
        for c in list(o.users_collection): c.objects.unlink(o)
        C.objects.link(o)
        if o.parent is None: o.parent=r;o.location-=V((cx,cy,z0))
    s=(-h/H if h and h<0 else h) or 1;r.scale=(s,s,s);r.location=loc;r.rotation_euler=(*tilt,rot);print(a,'高',round(H,3),'宽',round(max(p.x for p in P)-min(p.x for p in P),3));return r
lathe('备用纸卷',[(.006,0),(.036,0),(.036,.08),(.006,.08),(.006,0)],mat('纸卷',(.85,.84,.80),.7),(-.62,.17,1.4205));lathe('备用纸卷2',[(.006,0),(.034,0),(.034,.08),(.006,.08),(.006,0)],bpy.data.materials['纸卷'],(-.70,.14,1.4205))
lathe('叫菜铃',[(0,.052),(.006,.052),(.007,.045),(.020,.043),(.034,.034),(.041,.018),(.042,.012),(.040,.012)],BRASS,(-.18,.11,1.42));lathe('铃钮',[(0,.066),(.004,.065),(.006,.061),(.0035,.058),(.0035,.050)],SCREW,(-.18,.11,1.42),seg=24);lathe('铃座',[(0,.012),(.046,.012),(.049,.006),(.049,0),(0,0)],BLK,(-.18,.11,1.42))
lathe('插单座',[(0,.012),(.03,.010),(.04,.004),(.04,0),(0,0)],IRON,(-.33,.14,1.42));cyl('插单针',(-.33,.14,1.42),(-.33,.14,1.58),.0013,SCREW)
for i in range(9): box('插着的旧单',(-.37+R.uniform(-.006,.006),-.29+R.uniform(-.006,.006)),(.10,.18),(1.436+i*.0035,1.4362+i*.0035),bpy.data.materials['纸卷'],0,(R.uniform(-.05,.05),R.uniform(-.05,.05),R.uniform(-.6,.6)))
gltf('metal_jug',(.34,.27,1.421),2.27,-.19);gltf('wooden_spoon',(.335,.255,1.56),.4,1,(1.25,.25));gltf('wooden_spoon',(.36,.285,1.56),2.0,.9,(1.35,-.3))
gltf('brass_pan_01',(.62,.24,1.421),2.5,1.15);gltf('brass_pan_01',(.625,.235,1.452),2.9,1.0,(.05,.06));gltf('brass_pot_02',(.95,.24,1.421),.4,.7)
gltf('wooden_cutting_board',(-.44,.27,1.421),.25,1);gltf('yellow_onion',(-.40,.24,1.4455),1.1);gltf('yellow_onion',(-.50,.29,1.4455),2.7,.9,(.5,.3));gltf('lemon',(-.335,.20,1.421),.3);gltf('lemon',(.205,.30,1.421),2.3,1,(.2,.8));gltf('food_ginger_01',(-.255,.25,1.435),.9,.22,(1.45,0))
cyl('记号笔2',(.155,.235,1.4268),(.262,.205,1.4268),.0066,BLK);cyl('记号笔2帽',(.150,.2364,1.4268),(.192,.2246,1.4268),.0073,RED)
gltf('tea_set_01',(-.92,.22,1.421),.5,.8)
def ball(x,y,z,r,sd):
    q=random.Random(sd);k=sd%3;Ln=art[f'old{k}']['len'];n=110;m=84;P_=[V(((a/m-.5)*.08,(b/n-.5)*Ln*.92,.0004*math.sin(a*.3+b*.21))) for b in range(n+1) for a in range(m+1)]
    for t in range(q.randint(20,30)):
        d=V((q.gauss(0,1),q.gauss(0,1),q.gauss(0,1.3))).normalized();rr=r*(2.6-1.75*min(1,t/11))*q.uniform(.86,1.12);jt=V((q.uniform(-1,1),q.uniform(-1,1),q.uniform(-1,1)))*r*.10
        for a in range(len(P_)):
            e=P_[a].dot(d)-rr
            if e>0: P_[a]=P_[a]-d*(e*q_k)+jt*min(1,e/(r*.5))
    zz=min(p.z for p in P_);me=bpy.data.meshes.new('废单团');me.from_pydata(P_,[],[(b*(m+1)+a,b*(m+1)+a+1,(b+1)*(m+1)+a+1,(b+1)*(m+1)+a) for b in range(n) for a in range(m)]);uv=me.uv_layers.new(name='UV')
    for l in me.loops: b,a=divmod(l.vertex_index,m+1);uv.data[l.index].uv=(a/m,.04+.92*b/n)
    o=add(me,'废单团',pm[k],(x,y,z-zz),(0,0,q.uniform(0,6)));me.shade_smooth();me.set_sharp_from_angle(angle=.45);return o
q_k=1.86
ball(.128,.060,1.4207,.0155,4);ball(.235,.090,1.4207,.020,8);ball(-.115,.055,1.4207,.0135,15);ball(.30,.04,.9207,.02,3)
def slip(x,y,z,rz,L,c,k):
    o=strip(f'散单_{k}',L,30,6,lambda u,xx:(xx,math.sin(u*c)/c,(1-math.cos(u*c))/c+.0006),pm[k%3],loc=(x,y,z),rot=(0,0,rz));return o
slip(.17,.02,1.4205,-.5,art['old0']['len'],17,0);slip(.42,.05,1.4205,.9,art['old1']['len'],26,1);slip(-.25,.03,1.4205,.35,art['old2']['len'],12,2);slip(.12,.02,.9205,.8,art['old0']['len'],22,3)

CL=mat('旧厨巾',(.60,.575,.52),.95);nt=CL.node_tree;L=nt.links;P=nt.nodes['Principled BSDF'];P.inputs['Sheen Weight'].default_value=.25
def nn2(t,**k): return nd(CL,t,**k)
uvc=nn2('ShaderNodeTexCoord');sx=nn2('ShaderNodeSeparateXYZ');L.new(uvc.outputs['UV'],sx.inputs[0])
def mm_(op,a,b=0,c=None):
    q=nn2('ShaderNodeMath',operation=op)
    for i,x in enumerate((a,b,c)):
        if x is None: continue
        if isinstance(x,(int,float)): q.inputs[i].default_value=x
        else: L.new(x,q.inputs[i])
    return q.outputs[0]
def step(x,a,b,lo=0,hi=1):
    q=nn2('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');L.new(x,q.inputs[0])
    for i,v in enumerate((a,b,lo,hi)): q.inputs[i+1].default_value=v
    return q.outputs[0]
def cn(sc,det=5,dist=0):
    q=nn2('ShaderNodeTexNoise');q.inputs['Scale'].default_value=sc;q.inputs['Detail'].default_value=det;q.inputs['Distortion'].default_value=dist;L.new(uvc.outputs['UV'],q.inputs['Vector']);return q.outputs[0]
def cmix(f,a,col):
    q=nn2('ShaderNodeMix',data_type='RGBA');L.new(f,q.inputs[0]);L.new(a,q.inputs[6]) if hasattr(a,'links') else setattr(q.inputs[6],'default_value',a);q.inputs[7].default_value=col;return q.outputs[2]
xa=mm_('ABSOLUTE',mm_('SUBTRACT',sx.outputs[0],.5));stripe=mm_('MULTIPLY',step(mm_('ABSOLUTE',mm_('SUBTRACT',xa,.40)),.016,.012),.75)
grime=step(cn(4,6,.5),.42,.72,0,.75);oil=step(cn(2.3,3,.8),.60,.66,0,.8);edge=mm_('MULTIPLY',step(cn(2.3,3,.8),.585,.60),step(cn(2.3,3,.8),.635,.615))
wet=step(mm_('ADD',mm_('ADD',sx.outputs[0],mm_('MULTIPLY',sx.outputs[1],1.3)),mm_('MULTIPLY',cn(7,4),.35)),.66,.58)
c=cmix(stripe,(.60,.575,.52,1),(.10,.15,.24,1));c=cmix(grime,c,(.33,.27,.19,1));c=cmix(oil,c,(.30,.17,.055,1));c=cmix(mm_('MULTIPLY',edge,.6),c,(.15,.08,.03,1));c=cmix(mm_('MULTIPLY',wet,.62),c,(.12,.105,.085,1));L.new(c,P.inputs['Base Color']);L.new(mm_('SUBTRACT',.95,mm_('MULTIPLY',wet,.5)),P.inputs['Roughness'])
wv=nn2('ShaderNodeTexImage',image=img(DL+'/Fabric030_1K-JPG_NormalGL.jpg',True));wm_=nn2('ShaderNodeMapping');wm_.inputs['Scale'].default_value=(6,9,1);L.new(uvc.outputs['UV'],wm_.inputs[0]);L.new(wm_.outputs[0],wv.inputs[0]);nm=nn2('ShaderNodeNormalMap');L.new(wv.outputs[0],nm.inputs[1]);CR=mm_('MAXIMUM',step(mm_('ABSOLUTE',mm_('SUBTRACT',sx.outputs[0],.5)),.012,0),mm_('MAXIMUM',step(mm_('ABSOLUTE',mm_('SUBTRACT',sx.outputs[1],.36)),.008,0),step(mm_('ABSOLUTE',mm_('SUBTRACT',sx.outputs[1],.68)),.008,0)));cb_=nn2('ShaderNodeBump');cb_.inputs['Strength'].default_value=.6;cb_.inputs['Distance'].default_value=.0016;ya=mm_('ABSOLUTE',mm_('SUBTRACT',sx.outputs[1],.5));hem=mm_('MAXIMUM',step(xa,.470,.474),step(ya,.482,.485))
def dash(co,pos,w_,n_): return mm_('MULTIPLY',mm_('LESS_THAN',mm_('ABSOLUTE',mm_('SUBTRACT',pos,w_)),.0022),mm_('LESS_THAN',mm_('FRACT',mm_('MULTIPLY',co,n_)),.62))
st_=mm_('MAXIMUM',dash(sx.outputs[1],xa,.477,130),dash(sx.outputs[0],ya,.4865,80));hh=mm_('SUBTRACT',mm_('ADD',CR,mm_('MULTIPLY',hem,1.1)),mm_('MULTIPLY',st_,.9));L.new(hh,cb_.inputs['Height']);L.new(nm.outputs[0],cb_.inputs['Normal']);L.new(cb_.outputs[0],P.inputs['Normal'])
TWF=os.path.join(os.path.dirname(os.path.abspath(__file__)),'kitchen_towel.npz')
def towel_smooth(a,k=14):
    """render script"""
    import numpy as np
    a=a.copy()
    for _ in range(k):
        for ax in(0,1):
            b=np.moveaxis(a,ax,0);c=b.copy();c[1:-1]=b[1:-1]*.5+.25*(b[2:]+b[:-2]);c[0]=b[0]*.75+.25*b[1]+0*b[0];c[-1]=b[-1]*.75+.25*b[-2];a=np.moveaxis(c,0,ax)
    n,m=a.shape[:2];v,u=np.mgrid[0:n,0:m];u=u/(m-1);v=v/(n-1);h=np.clip((1.40-a[...,2])/.12,0,1)
    a[...,1]-=h*(.010*(.5+.5*np.sin(u*15+v*2.2+.6))**2+.006*(.5+.5*np.sin(u*29-v*3.1+1.9))**3*(1-.5*v)+.0015*np.sin(u*8+v*23));a[...,0]+=h*.006*np.sin(v*7+u*3)
    return a
def towel(x0,W=.34,Ln=.50,m=76,n=112):
    vs=[];ca,sa=math.cos(.20),math.sin(.20)
    for j in range(n+1):
        for i in range(m+1):
            a=i/m-.5;b=j/n;pl=.5+.5*math.sin(a*17+1.2*math.sin(b*2.2)+.7);p2=.5+.5*math.sin(a*37+b*3+2)
            u=a*.245;v=.115-b*Ln;vs.append((x0+u*ca-v*sa+.02,u*sa+v*ca,1.4245+.003+(.017*pl*pl*(1-.35*abs(a))+.004*p2)*(.45+.55*min(1,b*4))+.02*max(0,b-.3)))
    me=bpy.data.meshes.new('旧厨巾');me.from_pydata(vs,[],[(j*(m+1)+i,(j+1)*(m+1)+i,(j+1)*(m+1)+i+1,j*(m+1)+i+1) for j in range(n) for i in range(m)]);uv=me.uv_layers.new(name='UV')
    for l in me.loops: j,i=divmod(l.vertex_index,m+1);uv.data[l.index].uv=(i/m,1-j/n)
    if os.path.exists(TWF):
        import numpy as np;a=towel_smooth(np.load(TWF)['co'].reshape(n+1,m+1,3));me.vertices.foreach_set('co',a.ravel());me.update();me.name='旧厨巾';o=add(me,'旧厨巾',CL,smooth=True);q=o.modifiers.new('s','SOLIDIFY');q.thickness=.0016;return o
    o=add(me,'旧厨巾_算',CL,smooth=True);g=o.vertex_groups.new(name='pin');g.add([j*(m+1)+i for j in range(3) for i in range(0,m+1,4)],1,'REPLACE')
    bx=box('挡',(-1.3,1.3),(-.030,.42),(1.375,1.4205),RUB,.005);q=bx.modifiers.new('c','COLLISION');bx.collision.thickness_outer=.002;bx.collision.cloth_friction=25
    q=o.modifiers.new('cl','CLOTH');st=q.settings;st.quality=6;st.mass=.28;st.tension_stiffness=18;st.compression_stiffness=12;st.shear_stiffness=8;st.bending_stiffness=.35;st.vertex_group_mass='pin';st.air_damping=2;q.collision_settings.use_collision=True;q.collision_settings.distance_min=.002;q.collision_settings.use_self_collision=True;q.collision_settings.self_distance_min=.0025;q.point_cache.frame_start=1;q.point_cache.frame_end=90
    S.frame_start=1;S.frame_end=90
    for f in range(1,91): S.frame_set(f);bpy.context.view_layer.update()
    nw=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));nw.name='旧厨巾';bpy.data.objects.remove(o);bpy.data.objects.remove(bx);S.frame_set(1)
    o=add(nw,'旧厨巾');nw.shade_smooth();q=o.modifiers.new('s','SOLIDIFY');q.thickness=.0016
    import numpy as np;np.savez_compressed(TWF,co=np.array([v.co for v in nw.vertices],dtype=np.float32))
    z=[v.co.z for v in nw.vertices];y=[v.co.y for v in nw.vertices];x=[v.co.x for v in nw.vertices];print('## 厨巾 z %.3f..%.3f y %.3f..%.3f x %.3f..%.3f'%(min(z),max(z),min(y),max(y),min(x),max(x)));return o
towel(.375)
cyl('记号笔',(-.52,.05,1.427),(-.40,.075,1.427),.0065,BLK);cyl('记号笔帽',(-.525,.049,1.427),(-.485,.0573,1.427),.0072,RED)

box('出菜台',(-1.6,1.6),(-.16,.55),(.885,.92),STEEL,.004)
for px,py,k in((-.42,.22,11),(-.66,.28,7),(.55,.25,9)):
    for i in range(k): lathe('盘子',[(0,.003),(.075,.003),(.11,.014),(.132,.018),(.133,.016),(.11,.010),(.078,0),(0,0)],WHITE,(px+R.uniform(-.002,.002),py,.92+i*.008))
lathe('汤碗',[(0,.004),(.035,.004),(.075,.035),(.088,.075),(.091,.075),(.079,.033),(.04,0),(0,0)],WHITE,(.20,.10,.92));lathe('汤',[(0,.058),(.0815,.058)],mat('鸡汤',(.75,.38,.06),.06,coat=1),(.20,.10,.92))
lathe('菜罩',[(0,.155),(.012,.155),(.015,.145),(.006,.135),(.05,.130),(.10,.10),(.135,.04),(.140,0),(.137,0)],STEEL,(-.19,.33,.92),seg=64)
gltf('food_ginger_01',(-.055,.12,.965),.6,.24,(1.45,0));gltf('food_ginger_01',(.03,.19,.965),2.3,.2,(1.5,0));gltf('wooden_cutting_board',(-.02,.17,.921),.2,1);gltf('yellow_onion',(.33,.20,.921),1);gltf('lemon',(.37,.12,.921),1)

TY=1.85;TZ=1.0
box('灶身',(-2.2,2.2),(1.5,2.3),(.1,.96),STEELD,.006);box('灶面',(-2.2,2.2),(1.52,2.28),(.955,.97),IRON,.003)
for i in range(16): lathe('旋钮',[(0,.032),(.018,.032),(.022,.028),(.024,0)],BLK if i%5 else RED,(-1.95+i*.26,1.5,.89),(math.pi/2,0,0),20)
cyl('灶前扶手',(-2.1,1.44,.80),(2.1,1.44,.80),.014,STEEL)
FM=mat('蓝火');nt=FM.node_tree;nt.nodes.clear();ou=nd(FM,'ShaderNodeOutputMaterial');em=nd(FM,'ShaderNodeEmission');tr=nd(FM,'ShaderNodeBsdfTransparent');mx=nd(FM,'ShaderNodeMixShader');tc=nd(FM,'ShaderNodeTexCoord');sp=nd(FM,'ShaderNodeSeparateXYZ');cr=nd(FM,'ShaderNodeValToRGB');ar=nd(FM,'ShaderNodeValToRGB');L=nt.links
L.new(tc.outputs['Generated'],sp.inputs[0]);L.new(sp.outputs[2],cr.inputs[0]);L.new(sp.outputs[2],ar.inputs[0]);L.new(cr.outputs[0],em.inputs[0]);em.inputs[1].default_value=16;L.new(ar.outputs[0],mx.inputs[0]);L.new(tr.outputs[0],mx.inputs[1]);L.new(em.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],ou.inputs[0])
E=cr.color_ramp.elements;E[0].color=(.02,.10,1,1);E[1].position=1;E[1].color=(.10,.16,1,1);e=E.new(.35);e.color=(.03,.30,1,1);e=E.new(.7);e.color=(.10,.45,1,1)
E=ar.color_ramp.elements;E[0].color=(.85,)*3+(1,);E[1].position=1;E[1].color=(0,0,0,1);e=E.new(.55);e.color=(.45,.45,.45,1)
fl=bpy.data.meshes.new('火苗');k=[(.0,0),(.0055,.10),(.0075,.28),(.0055,.60),(.0022,.86),(0,1)];g=10
fl.from_pydata([(r*math.cos(6.2832*i/g),r*math.sin(6.2832*i/g),z*.055) for i in range(g) for r,z in k],[],[(i*6+j,((i+1)%g)*6+j,((i+1)%g)*6+j+1,i*6+j+1) for i in range(g) for j in range(5)]);fl.materials.append(FM);fl.shade_smooth()
fin=fl.copy();fin.materials.clear();fin.materials.append(mat('蓝火_内焰',(.25,.6,1),.5,emit=30,ecol=(.18,.55,1)))
def burner(x,y,r,h,n,on=True):
    lathe('炉头',[(0,.018),(r*.8,.018),(r*.95,.010),(r,0)],IRON,(x,y,.97))
    for a in range(4):
        d=V((math.cos(a*math.pi/4),math.sin(a*math.pi/4),0))*.15;box('炉架',(x-.15,x+.15),(y-.006,y+.006),(1.0,1.016),IRON,.002,(0,0,a*math.pi/4))
    box('炉架框',(x-.17,x+.17),(y-.172,y-.158),(.97,1.016),IRON,.003);box('炉架框',(x-.17,x+.17),(y+.158,y+.172),(.97,1.016),IRON,.003)
    if on:
        for i in range(n):
            a=6.2832*i/n;o=bpy.data.objects.new('FLAME',fl);C.objects.link(o);o.location=(x+r*math.cos(a),y+r*math.sin(a),.985);s=h*R.uniform(.85,1.15);o.scale=(1.35,1.35,s);o.rotation_euler=(-.45*math.sin(a),.45*math.cos(a),0);o.visible_shadow=False
            q=bpy.data.objects.new('FLAMEIN',fin);C.objects.link(q);q.parent=o;q.scale=(.62,.62,.42);q.visible_shadow=False
        d=bpy.data.lights.new('FIRELIGHT','POINT');d.energy=2.2*h;d.color=(.06,.22,1);d.shadow_soft_size=.06;l=bpy.data.objects.new('FIRELIGHT',d);C.objects.link(l);l.location=(x,y-.10,1.04)
for x,r,h,n,pot in((-1.35,.055,1.0,22,('brass_pot_01',.9)),(-.86,.06,1.25,24,('brass_pot_02',.85)),(-.36,.055,1.6,24,None),(.13,.06,1.3,24,('brass_pot_01',1.08)),(.62,.06,1.75,26,('brass_pan_01',1.6)),(1.12,.055,1.2,22,('brass_pot_02',.95)),(1.6,.055,1.4,22,None)):
    burner(x,TY,r,h,n)
    if pot: gltf(pot[0],(x,TY,1.016),R.uniform(0,6),pot[1])
gltf('brass_pan_01',(-.36,TY+.02,1.016),.5,1.5)

W=box('瓷砖墙',(-3.2,3.2),(2.42,2.46),(0,3.2),TILEM,0);nt=TILEM.node_tree;L=nt.links;P=nt.nodes['Principled BSDF'];ge=nd(TILEM,'ShaderNodeNewGeometry')
for fnm,inp in(('Color','Base Color'),('Roughness','Roughness')):
    mp=nd(TILEM,'ShaderNodeMapping');mp.inputs['Scale'].default_value=(1.25,)*3;L.new(ge.outputs['Position'],mp.inputs[0]);t=nd(TILEM,'ShaderNodeTexImage',image=img(f'{DL}/Tiles107_1K-JPG_{fnm}.jpg',inp!='Base Color'),projection='BOX');L.new(mp.outputs[0],t.inputs[0])
    if inp=='Base Color': g=nd(TILEM,'ShaderNodeMix',data_type='RGBA',blend_type='MULTIPLY');g.inputs[0].default_value=1;g.inputs[7].default_value=(.50,.42,.34,1);L.new(t.outputs[0],g.inputs[6]);L.new(g.outputs[2],P.inputs[inp])
    else: L.new(t.outputs[0],P.inputs[inp])
box('墙架',(-2,2),(2.12,2.42),(1.60,1.625),STEEL,.003)
for i in range(12): gltf(('brass_pot_01','brass_pot_02','brass_pan_01','metal_jug','brass_pot_01','brass_pot_02')[i%6],(-1.7+i*.3+R.uniform(-.04,.04),2.27+R.uniform(-.03,.03),1.626),R.uniform(0,6),(.75,.7,1.1,.45,.6,.8)[i%6]*R.uniform(.85,1.1),(0,0) if i%5 else (.0,.06))
cyl('挂杆',(-2,1.98,1.93),(2,1.98,1.93),.009,STEEL)
for i in range(11):
    x=-1.55+i*.3+R.uniform(-.05,.05);l=R.uniform(.22,.32);e=bpy.data.objects.new(f'UTENSIL_{i}',None);C.objects.link(e);e.location=(x,1.98,1.93)
    q=box('柄',(-.008,.008),(-.0015,.0015),(-l,0),STEEL,0);q.parent=e;q=lathe('勺',[(0,-.045),(.03,-.035),(.045,0),(.043,0),(.028,-.032),(0,-.042)],STEEL if i%2 else COP,(0,-.02,-l),(1.2,0,0),24);q.parent=e
prof('排烟罩',[(1.25,2.06),(1.25,2.20),(1.75,2.75),(2.42,2.75),(2.42,2.06),(2.38,2.06),(2.38,2.70),(1.77,2.70),(1.28,2.19),(1.28,2.06)],-2.3,2.3,STEELD,.004)
for i in range(9):
    for k in range(5): box('滤网片',(-2.2+i*.49+k*.09,-2.13+i*.49+k*.09),(1.9,1.91),(2.25,2.66),STEEL,.002,(.6,0,0))
box('烟罩滴油槽',(-2.3,2.3),(1.235,1.262),(2.045,2.075),STEEL,.003)
box('地',(-4,4),(-3,2.5),(-.02,0),mat('地砖',(.06,.035,.03),.3),0);box('左墙',(-3.2,-3.16),(-3,2.5),(0,3.2),TILEM,0);box('右墙',(3.16,3.2),(-3,2.5),(0,3.2),TILEM,0);box('顶',(-4,4),(-3,2.5),(3.2,3.22),TILEM,0)
box('对面冷柜',(-1.6,1.6),(-2.9,-2.3),(0,2.1),STEELD,.01)

BULB=mat('保温灯泡',(1,.3,.06),.4,emit=11,ecol=(1,.24,.035));HOT=mat('发热管',(1,.2,.03),.4,emit=7,ecol=(1,.17,.02))
for i,(x,y,z) in enumerate(((-.40,.72,1.535),(-.78,.78,1.56),(.86,.80,1.56))):
    e=bpy.data.objects.new(f'LAMP_{i}',None);C.objects.link(e);e.location=(x,y,2.55)
    for q in(lathe('灯罩',[(.012,.17),(.03,.165),(.036,.13),(.07,.10),(.105,.045),(.118,0),(.115,0),(.10,.045),(.066,.095),(.03,.125),(.012,.13)],COP,(0,0,z-2.55),seg=56),lathe('灯泡',[(0,.012),(.030,.018),(.046,.040),(.045,.06),(.025,.095),(.014,.12)],BULB,(0,0,z-2.55)),cyl('灯线',(0,0,0),(0,0,z-2.55+.165),.004,RUB)): q.parent=e
    d=bpy.data.lights.new('HEATLIGHT','SPOT');d.energy=42;d.color=(1,.30,.06);d.spot_size=2.4;d.spot_blend=.8;d.shadow_soft_size=.05;l=bpy.data.objects.new('HEATLIGHT',d);C.objects.link(l);l.parent=e;l.location=(0,0,z-2.55+.005)
box('发热管槽',(-.62,.72),(.17,.27),(1.385,1.407),STEELD,.002);cyl('发热管',(-.6,.22,1.378),(.7,.22,1.378),.006,HOT)
def area(n,loc,to,e,s,c,sy=None):
    d=bpy.data.lights.new(n,'AREA');d.energy=e;d.size=s;d.color=c
    if sy: d.shape='RECTANGLE';d.size_y=sy
    o=bpy.data.objects.new(n,d);C.objects.link(o);o.location=loc;o.rotation_euler=(V(to)-V(loc)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;return o
area('管光',(.05,.22,1.37),(.05,.15,.9),5,1.2,(1,.28,.05),.03)
area('主光_保温灯',(-.55,-.55,2.02),(0,-.04,1.35),9.5,.22,(1,.66,.38))
area('补光_冷',(.9,-1.3,1.5),(0,0,1.35),.5,.8,(.72,.82,1))
area('塑料反光',(-.30,-.95,1.50),(0,0,1.50),.35,.30,(1,.72,.46))
area('蓝火_逆光',(.35,.95,1.08),(0,-.05,1.36),5,.5,(.10,.28,1))
area('打印机轮廓光',(.55,.62,1.95),(0,.05,1.52),2.2,.12,(.45,.62,1));area('打印机轮廓光_橙',(-.55,.55,1.62),(0,.08,1.52),1.6,.12,(1,.36,.08))
area('烟罩灯',(0,1.75,2.2),(0,1.9,1),6,1.6,(1,.70,.42),.12);area('烟罩灯_墙',(0,2.0,2.1),(0,2.42,1.5),1.5,2.6,(1,.62,.32),.1)

def steam(n,loc,w_,h_,dens,col,scale=3.2,seed=0,emit=.35,rx=0):
    m=bpy.data.materials.new('汽_'+n);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();L=nt.links;tc=nd(m,'ShaderNodeTexCoord');rise=nd(m,'ShaderNodeValue',name='RISE');rise.outputs[0].default_value=0
    cb=nd(m,'ShaderNodeCombineXYZ');ml=nd(m,'ShaderNodeMath',operation='MULTIPLY');ml.inputs[1].default_value=-1;L.new(rise.outputs[0],ml.inputs[0]);L.new(ml.outputs[0],cb.inputs[1]);cb.inputs[0].default_value=seed*7.3
    mp=nd(m,'ShaderNodeMapping');mp.inputs['Scale'].default_value=(w_/h_*1.7,1,1);L.new(tc.outputs['Generated'],mp.inputs[0]);ad=nd(m,'ShaderNodeVectorMath',operation='ADD');L.new(mp.outputs[0],ad.inputs[0]);L.new(cb.outputs[0],ad.inputs[1])
    nz=nd(m,'ShaderNodeTexNoise',noise_dimensions='4D');nz.inputs['Scale'].default_value=scale;nz.inputs['Detail'].default_value=5;nz.inputs['Distortion'].default_value=.9;L.new(ad.outputs[0],nz.inputs['Vector']);wm=nd(m,'ShaderNodeMath',operation='MULTIPLY');wm.inputs[1].default_value=.45;L.new(rise.outputs[0],wm.inputs[0]);L.new(wm.outputs[0],nz.inputs['W'])
    mr=nd(m,'ShaderNodeMapRange');mr.interpolation_type='SMOOTHSTEP';mr.inputs[1].default_value=.42;mr.inputs[2].default_value=.74;L.new(nz.outputs[0],mr.inputs[0]);sp=nd(m,'ShaderNodeSeparateXYZ');L.new(tc.outputs['Generated'],sp.inputs[0]);last=mr.outputs[0]
    for ax,a,b in((0,0,.32),(0,1,.68),(1,0,.10),(1,1,.45)):
        q=nd(m,'ShaderNodeMapRange');q.interpolation_type='SMOOTHSTEP';q.inputs[1].default_value=a;q.inputs[2].default_value=b
        if a>b: q.inputs[1].default_value=b;q.inputs[2].default_value=a;q.inputs[3].default_value=1;q.inputs[4].default_value=0
        L.new(sp.outputs[ax],q.inputs[0]);z=nd(m,'ShaderNodeMath',operation='MULTIPLY');L.new(last,z.inputs[0]);L.new(q.outputs[0],z.inputs[1]);last=z.outputs[0]
    dn=nd(m,'ShaderNodeMath',operation='MULTIPLY',name='DENS');dn.inputs[1].default_value=dens;L.new(last,dn.inputs[0]);mx=nd(m,'ShaderNodeMixShader');L.new(dn.outputs[0],mx.inputs[0]);L.new(nd(m,'ShaderNodeBsdfTransparent').outputs[0],mx.inputs[1])
    df=nd(m,'ShaderNodeBsdfTranslucent');df.inputs[0].default_value=(.8,.8,.8,1);d2=nd(m,'ShaderNodeBsdfDiffuse');d2.inputs[0].default_value=(.8,.8,.8,1);em=nd(m,'ShaderNodeEmission');em.inputs[0].default_value=(*col,1);em.inputs[1].default_value=emit
    s1=nd(m,'ShaderNodeMixShader');L.new(df.outputs[0],s1.inputs[1]);L.new(d2.outputs[0],s1.inputs[2]);s2=nd(m,'ShaderNodeAddShader');L.new(s1.outputs[0],s2.inputs[0]);L.new(em.outputs[0],s2.inputs[1]);L.new(s2.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],nd(m,'ShaderNodeOutputMaterial').inputs[0])
    me=bpy.data.meshes.new(n);me.from_pydata([(-w_/2,0,0),(w_/2,0,0),(w_/2,h_,0),(-w_/2,h_,0)],[],[(0,1,2,3)]);o=add(me,'STEAM_'+n,m,loc,(math.pi/2+rx,0,0));o.visible_shadow=False;return o
for i,(x,y,z,ww,hh,d) in enumerate(((-.86,1.62,1.2,.7,1.0,.85),(.13,1.60,1.28,.8,1.0,.9),(1.12,1.62,1.25,.7,1.0,.85),(-.3,1.3,1.1,1.6,1.3,.45),(.7,1.25,1.05,1.5,1.3,.42))): steam(f'灶{i}',(x,y,z),ww,hh,d,(1,.72,.48),3,i,.10)
steam('汤碗',(.20,.10,.985),.20,.42,.75,(1,.75,.5),2.6,9,.06);steam('掠过',(.0,-.40,1.30),.36,.40,0,(1,.80,.62),2.2,12,.12)
S.render.fps=30;S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast';S.render.resolution_x=1920;S.render.resolution_y=1080
bpy.context.preferences.filepaths.save_version=0
for o in list(bpy.data.objects):
    if o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
bpy.data.orphans_purge(do_recursive=True);bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True,relative_remap=False);print('## 存好',len(bpy.data.objects),os.path.getsize(OUT)/1e6)
