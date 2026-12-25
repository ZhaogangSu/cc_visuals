"""render script"""
import sys,os;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'));import sc08 as K
import bpy,math,random
from mathutils import Vector,Matrix,noise,Euler
import look
N=480;K.setup(N);S=K.S;O=K.O;V=Vector;R=random.Random(802);H=K.hearse()
bpy.context.view_layer.update()
K.state(curtain='留缝',phone='黑屏',roses='FULL')
K.lamps(雪地反光=.25,屏幕仪表=.8,后厢垫光=.18)
K.hide_col('CASKET_INTERIOR','CASKET_MATTRESS','CASKET_FALSE_BOTTOM')
S.view_settings.exposure=1.1
S.render.film_transparent=False
link=S.collection.objects.link
RED,GRN,AMB=(1,.03,.045),(.05,1,.28),(1,.42,.1)
BT=[11.0+.45455*n for n in range(12)]
def beat(t):
    s=0
    for n,b in enumerate(BT):
        if t>=b:s+=(1.4 if n%4==0 else .8)*math.exp(-(t-b)*8.5)
    return s
def smooth(a,b,t):
    u=min(1,max(0,(t-a)/(b-a)));return u*u*(3-2*u)
STOP,GO=8.0,14.65
def speed(t):return 5.2*(1-smooth(6.7,STOP,t)) if t<GO else 4.2*smooth(GO,16.6,t)
DI=[0]
for f in range(1,N+40):DI.append(DI[-1]+speed((f-.5)/30)/30)
def dist(t):
    x=max(0,min(len(DI)-1.001,t*30));i=int(x);return DI[i]+(DI[i+1]-DI[i])*(x-i)
K.outside('canal',.45,rz=math.pi/2)
_n=S.world.node_tree;_b=next(x for x in _n.nodes if x.type=='BACKGROUND');_o=next(x for x in _n.nodes if x.type=='OUTPUT_WORLD')
_k=_n.nodes.new('ShaderNodeBackground');_k.inputs[0].default_value=(.010,.008,.009,1);_k.inputs[1].default_value=.5;_m=_n.nodes.new('ShaderNodeMixShader');_l=_n.nodes.new('ShaderNodeLightPath')
_n.links.new(_l.outputs['Is Camera Ray'],_m.inputs[0]);_n.links.new(_b.outputs[0],_m.inputs[1]);_n.links.new(_k.outputs[0],_m.inputs[2]);_n.links.new(_m.outputs[0],_o.inputs[0])
_e=next(x for x in _n.nodes if x.type=='TEX_ENVIRONMENT');_t=_n.nodes.new('ShaderNodeMix');_t.data_type='RGBA';_t.blend_type='MULTIPLY';_t.inputs[0].default_value=1;_n.links.new(_e.outputs[0],_t.inputs[6]);_n.links.new(_t.outputs[2],_b.inputs[0])
for a,c_ in((0,(1,1,1,1)),(7.0,(1,1,1,1)),(8.0,(1,.16,.13,1)),(14.6,(1,.16,.13,1)),(15.0,(.8,1,.85,1))):_t.inputs[7].default_value=c_;_t.inputs[7].keyframe_insert('default_value',frame=1+a*30)
mp=next(n for n in S.world.node_tree.nodes if n.type=='MAPPING').inputs['Scale']
for f in range(1,N+1,6):mp.default_value=(1,.85+dist((f-1)/30)*.022,1);mp.keyframe_insert('default_value',frame=f)
K.fix(S.world.node_tree)

POS=[(0,(.47,.03,1.165)),(1.4,(.455,.025,1.185)),(3.2,(.40,.02,1.215)),(4.0,(.24,.035,1.285)),(5.0,(.125,.24,1.322)),(6.6,(.115,.285,1.328)),(8.0,(.11,.27,1.328)),(10.15,(.10,.17,1.322)),(10.65,(.09,.06,1.20)),(11.2,(.07,-.02,.985)),(12.2,(.062,-.03,.972)),(12.8,(.03,-.12,1.105)),(13.95,(.012,-.165,1.098)),(14.35,(.02,-.14,1.13)),(15.1,(.09,.05,1.325)),(16,(.10,.055,1.356))]
LOOK=[(0,(.36,-.55,1.165)),(1.4,(.37,-.75,1.215)),(3.2,(.30,-.74,1.245)),(4.0,(.08,-.50,1.32)),(5.0,(.012,-.395,1.334)),(6.6,(.014,-.395,1.326)),(8.4,(.014,-.395,1.326)),(9.6,(-.012,-.40,1.302)),(10.15,(-.022,-.40,1.292)),(10.65,(-.01,-.36,1.10)),(11.2,(-.043,-.130,.607)),(12.2,(-.043,-.130,.607)),(12.75,(.0,-.68,.945)),(13.95,(0,-.68,.952)),(14.35,(0,-.60,1.08)),(15.1,(0,-.39,1.395)),(16,(0,-.39,1.422))]
FOC=[(0,.60),(.7,.60),(1.6,.95),(3.3,.95),(4.6,.72),(5.4,.70),(6.0,2.0),(7.9,1.9),(8.6,1.7),(8.8,1.65),(9.5,.70),(10.2,.60),(10.6,.80),(10.85,.66),(11.1,.41),(12.25,.39),(12.75,.62),(13.95,.55),(14.8,1.2),(15.3,2.0),(16,1.9)]
LENS=[(0,50),(3.2,52),(5.0,44),(8.4,44),(10.2,54),(11.2,70),(12.2,70),(12.8,45),(13.95,48),(15.1,56),(16,60)]
FST=[(0,2.0),(3,2.2),(5,3.2),(6.0,5.6),(7.9,6.3),(9.2,6.3),(10.2,5.6),(11.1,5.6),(14,5.6),(15,7),(16,8)]
def ease(P,sg=.20):
    P=[(a,V(b) if hasattr(b,'__len__') else b) for a,b in P]
    def lin(t):
        t=max(0,min(16,t))
        for (a,p),(b,q) in zip(P,P[1:]):
            if t<=b:return p+(q-p)*((t-a)/(b-a))
        return P[-1][1]
    W=[(k/10,math.exp(-(k/10)**2*2)) for k in range(-16,17)];tot=sum(w for _,w in W);out=[]
    for f in range(N):
        t=f/30;a=lin(t+W[0][0]*sg*1.5)*(W[0][1]/tot)
        for d,w in W[1:]:a=a+lin(t+d*sg*1.5)*(w/tot)
        out.append((t,a))
    return out
def brake(t):
    u=t-7.6;return 0 if u<0 else math.exp(-u*1.15)*math.sin(u*5.4)
def lurch(t):
    a=0 if t<7.55 else -.024*math.exp(-(t-7.55)*1.9)*math.sin(min(9,(t-7.55)*4.6));b=0 if t<GO+.1 else .012*math.exp(-(t-GO-.1)*2)*math.sin(min(9,(t-GO-.1)*4))
    q=speed(t)/5.2;z=.0010*q*(noise.noise(V((dist(t)*2.1,1,9)))+.6*noise.noise(V((t*7.3,4,9))))
    return V((0,a+b,z-.25*abs(a)))
PS=[(t,p+lurch(t)) for t,p in ease(POS)];LK=ease(LOOK)
K.camera(N,PS,LK,ease(LENS),ease(FOC,.16),fstop=ease(FST),parent=H,shake=.0018,rot=.14)
S.camera.data.dof.aperture_ratio=1.33
cam=lambda t:PS[max(0,min(N-1,round(t*30)))][1]

mr=O['后视镜_转'];mw=mr.matrix_world.copy();c=mw.translation;c5=O['后视镜_镜面'];ctr=V((0,-.385,1.424));
n0=(mw.to_3x3()@V((0,0,1))).normalized();n1=(((cam(7)*.5+cam(15.8)*.5)-ctr).normalized()+(V((0,1.6,1.375))-ctr).normalized()).normalized()
if n0.dot(n1)<0:n0=-n0
q=n0.rotation_difference(n1).to_matrix().to_4x4();mr.matrix_world=Matrix.Translation(c)@q@mw.to_3x3().to_4x4()

gz=lambda x,y:1.209+.57*(y+1)-.147*x*x
hq=bpy.data.materials.new('哈气');hq.use_nodes=True;t_=hq.node_tree;nn=t_.nodes;ll=t_.links;nn.clear()
ou=nn.new('ShaderNodeOutputMaterial');mx=nn.new('ShaderNodeMixShader');tr=nn.new('ShaderNodeBsdfTransparent');ad=nn.new('ShaderNodeAddShader');df=nn.new('ShaderNodeBsdfDiffuse');tl=nn.new('ShaderNodeBsdfTranslucent')
df.inputs[0].default_value=(.55,.58,.62,1);tl.inputs[0].default_value=(.75,.78,.82,1);uv=nn.new('ShaderNodeTexCoord');gr=nn.new('ShaderNodeVectorMath');gr.operation='DISTANCE';gr.inputs[1].default_value=(.5,.5,0);nz=nn.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=5;nz.inputs['Detail'].default_value=6
ma=nn.new('ShaderNodeMath');ma.operation='MULTIPLY_ADD';ma.inputs[1].default_value=.35;mg=nn.new('ShaderNodeMapRange');mg.interpolation_type='SMOOTHERSTEP';mg.inputs[3].default_value=1;mg.inputs[4].default_value=0;mu=nn.new('ShaderNodeMath');mu.operation='MULTIPLY'
ll.new(uv.outputs['UV'],gr.inputs[0]);ll.new(uv.outputs['UV'],nz.inputs[0]);ll.new(nz.outputs[0],ma.inputs[0]);ll.new(gr.outputs['Value'],ma.inputs[2]);ll.new(ma.outputs[0],mg.inputs[0]);ll.new(mg.outputs[0],mu.inputs[0]);ll.new(mu.outputs[0],mx.inputs[0]);ll.new(tr.outputs[0],mx.inputs[1]);ll.new(df.outputs[0],ad.inputs[0]);ll.new(tl.outputs[0],ad.inputs[1]);ll.new(ad.outputs[0],mx.inputs[2]);ll.new(mx.outputs[0],ou.inputs[0])
RA,OP=mg.inputs[2],mu.inputs[1];mg.inputs[1].default_value=.10
for t,r,o in((0,.12,0),(1.45,.14,0),(1.75,.42,.62),(2.05,.50,.72),(2.25,.52,.66),(2.6,.62,.85),(3.6,.55,.5),(4.55,.35,.12),(4.8,.45,.6),(5.3,.56,.75),(5.6,.56,.68),(6.1,.64,.85),(6.6,.63,.72),(7.1,.66,.85),(8.6,.55,.45),(10.5,.3,.08),(12,.15,0)):
    F=1+t*30;RA.default_value=r;OP.default_value=o;RA.keyframe_insert('default_value',frame=F);OP.keyframe_insert('default_value',frame=F)
K.fix(t_)
me=bpy.data.meshes.new('哈气');nx,ny=20,14;vs=[(.40+.60*(i/nx-.5),-.86+.40*(j/ny-.5),0) for j in range(ny+1) for i in range(nx+1)];me.from_pydata([(x,y,gz(x,y)-.016) for x,y,_ in vs],[],[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)])
ul=me.uv_layers.new()
for l in me.loops:i=l.vertex_index;ul.data[l.index].uv=((i%(nx+1))/nx,(i//(nx+1))/ny)
me.materials.append(hq);o=O.new('哈气',me);link(o);o.parent=H;o.visible_shadow=False

def emi(n,col,e):
    m=bpy.data.materials.new(n);m.use_nodes=True;t=m.node_tree;t.nodes.clear();a=t.nodes.new('ShaderNodeEmission');a.inputs[0].default_value=(*col,1);a.inputs[1].default_value=e;o=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(a.outputs[0],o.inputs[0]);return m
ME={'r':emi('招牌红',RED,3.2),'g':emi('招牌绿',GRN,2.0),'a':emi('招牌黄',AMB,2.2)};BX=bpy.data.materials.new('招牌底');BX.use_nodes=True;BX.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.02,.02,.025,1)
FN=K.T.font('NotoSansSC-Bold.otf');box=bpy.data.meshes.new('招牌箱');q=[(-.5,-.5,-.5),(.5,-.5,-.5),(.5,.5,-.5),(-.5,.5,-.5),(-.5,-.5,.5),(.5,-.5,.5),(.5,.5,.5),(-.5,.5,.5)];box.from_pydata(q,[],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]);box.materials.append(BX)
WORDS=['金\n行','海\n鲜','药\n房','茶\n楼','面\n家','珠\n宝','参\n茸','饭\n店']
def dimr(t):return 1-.94*smooth(7.0,8.1,t)+.6*smooth(14.5,15.6,t)
def sign(side,y,k,word,z,x):
    root=O.new('招牌',None);link(root);root.parent=H;m=ME[k];col={'r':RED,'g':GRN,'a':AMB}[k]
    cu=bpy.data.curves.new('招牌字','FONT');cu.body=word;cu.font=FN;cu.size=.62;cu.space_line=.72;cu.align_x='CENTER';cu.align_y='CENTER';cu.extrude=.02;cu.materials.append(m)
    t=O.new('招牌字',cu);link(t);t.parent=root;t.rotation_euler=(math.pi/2,0,-side*math.pi/2);t.location=(-side*.12,0,0)
    bx=O.new('招牌箱',box);link(bx);bx.parent=root;bx.scale=(.16,.8,1.45);L=[t,bx]
    for sy in(-1,1):
        s=O.new('灯管',box);link(s);s.parent=root;s.scale=(.05,.035,1.4);s.location=(-side*.11,sy*.41,0);s.material_slots[0].link='OBJECT';s.material_slots[0].material=m;L.append(s)
    for o in L:o.visible_diffuse=False;o.visible_shadow=False;o.visible_camera=False
    l=K.light('招牌灯','AREA',(-side*.3,0,0),0,col,size=.7,parent=root);l.data.shape='RECTANGLE';l.data.size_y=1.5;l.rotation_euler=(0,side*math.pi/2,0);l.visible_camera=l.visible_transmission=False
    E={'r':95,'g':70,'a':45}[k]*R.uniform(.8,1.2);sc=R.uniform(.75,1.25);was=None
    for f in range(1,N+4,4):
        t=(f-1)/30;yy=y+dist(t);root.location=(side*x,yy,z);root.keyframe_insert('location',frame=f)
        root.scale=(sc*max(.02,smooth(-20,-13,yy)),)*3;root.keyframe_insert('scale',frame=f)
        l.data.energy=E*smooth(-9,-6,yy)*(1-smooth(3,5.5,yy))*(max(0,dimr(t)-.06) if k=='g' else dimr(t));l.data.keyframe_insert('energy',frame=f)
        off=not(-20<yy<9)
        if off!=was:
            for o in L+[l]:o.hide_render=off;o.keyframe_insert('hide_render',frame=f)
            was=off
    K.fix(root);K.fix(l.data)
for side in(1,-1):
    y=2.0 if side>0 else .4;i=0
    while y>-22-dist(16):
        k='rgrgrag'[i%7] if side>0 else 'grgrgra'[i%7]
        sign(side,y,k,WORDS[(i*3+(side>0))%8],R.uniform(1.6,3.0),R.uniform(3.0,4.6));y-=R.uniform(3.0,5.6);i+=1

bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=6,radius=1);_q=bpy.context.object;bs=_q.data;O.remove(_q)
BM=[(emi('焦外橙',(1,.36,.08),26),.09,3),(emi('焦外红',(1,.03,.02),20),.07,3),(emi('焦外白',(1,.80,.55),22),.07,2),(emi('焦外绿',(.05,1,.35),13),.10,1.6),(emi('焦外粉',(1,.08,.22),15),.10,1.4),(emi('焦外冷',(.45,.65,1),12),.07,1)]
bs.materials.append(BM[0][0])
for i,u in((0,.75),(1,1.5),(2,.55),(3,.06),(4,.7),(5,.15)):
    s_=BM[i][0].node_tree.nodes['Emission'].inputs[1];e_=s_.default_value
    for a,v in((0,1),(7.0,1),(8.0,u),(14.6,u),(15.0,1)):s_.default_value=e_*v;s_.keyframe_insert('default_value',frame=1+a*30)
    K.fix(BM[i][0].node_tree)
def bok(x,y,z,k,s,sz=1):
    o=O.new('焦外',bs);link(o);o.parent=H;o.material_slots[0].link='OBJECT';o.material_slots[0].material=BM[k][0];o.scale=(s,s,s*sz);o.visible_diffuse=False;o.visible_shadow=False
    for f in range(1,N+4,4):o.location=(x,y+dist((f-1)/30),z);o.keyframe_insert('location',frame=f)
    K.fix(o)
    if y+dist(16)>-3:
        g=next((f for f in range(1,N+1) if y+dist((f-1)/30)>-2.6),None)
        if g:
            for f,h_ in((1,False),(g,True)):o.hide_render=h_;o.keyframe_insert('hide_render',frame=f)
rb=random.Random(77)
for i in range(120):
    k=rb.choices(range(6),[b[2] for b in BM])[0];sd=rb.choice((-1,1));y=-dist(16)-rb.uniform(8,75) if i%3 else -rb.uniform(6,40);x=sd*rb.uniform(4.2,9.5);z=rb.choice((rb.uniform(.6,1.4),rb.uniform(2.2,3.8),rb.uniform(2.4,5.5),rb.uniform(5,8)));s=BM[k][1]*rb.uniform(.6,1.5)
    if k==0:z=rb.uniform(5.5,7)
    bok(x,y,z,k,s)
    if rb.random()<.6:bok(x*.85,y+rb.uniform(-1,1),-.05-rb.uniform(0,.3),k,s*.45,rb.uniform(3,7))
for i in range(9):
    y=-dist(16)-14-i*6.5;x=(-1.6,1.0,-3.2)[i%3]
    for d in(-.7,.7):bok(x+d,y,.85,1,.075);bok(x+d,y+.5,-.2,1,.04,6)
    if i%2:
        for d in(-.65,.65):bok(4.0+d,y-9,.75,2,.085)

def onoff(pts):return pts
TL=O.new('信号灯',None);link(TL);TL.parent=H
hb=O.new('信号灯箱',box);link(hb);hb.parent=TL;hb.scale=(.36,.24,1.05)
for z,col,e,pt in((.33,(1,.02,.01),14,[(0,0),(7.15,0),(7.2,1),(14.6,1),(14.65,0)]),(0,(1,.36,.02),10,[(0,0),(6.15,0),(6.2,1),(7.15,1),(7.2,0)]),(-.33,(.03,1,.35),9,[(0,1),(6.15,1),(6.2,0),(14.6,0),(14.65,1)])):
    m=emi('信号',col,0);bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=.135);d=bpy.context.object;d.data.materials.append(m);d.parent=TL;d.location=(0,.10,z);d.visible_diffuse=False
    s=m.node_tree.nodes['Emission'].inputs[1]
    for a,v in pt:s.default_value=e*v+.02;s.keyframe_insert('default_value',frame=1+a*30)
    K.fix(m.node_tree)
for f in range(1,N+4,4):TL.location=(-1.75,-7.5-dist(8.2)+dist((f-1)/30),2.75);TL.keyframe_insert('location',frame=f)
K.fix(TL)
def key(l,pts):
    e=l.data.energy
    for a,v in pts:l.data.energy=e*v;l.data.keyframe_insert('energy',frame=1+a*30)
    K.fix(l.data)
rl=K.light('红灯进来','AREA',(-.5,-4.2,1.98),300,(1,.022,.016),.16,look=(0,.8,1.25),parent=H);rl.visible_camera=False;key(rl,[(0,0),(6.9,0),(7.35,.45),(8.0,1),(14.6,1),(14.75,.02),(15,0)])
rr=K.light('红灯侧','AREA',(-2.6,-.2,1.9),7,(1,.02,.02),1.2,look=(.1,.5,1.1),parent=H);rr.visible_camera=False;key(rr,[(0,0),(7.1,0),(8.0,1),(14.6,1),(14.75,0)])
rl.data.shape='DISK'
def only(l,names,out=False):
    c_=bpy.data.collections.new('照_'+l.name)
    for n in names:c_.objects.link(O[n])
    l.light_linking.receiver_collection=c_
    if out:
        for x in c_.collection_objects:x.light_linking.link_state='EXCLUDE'
DASH=[n for n in('仪表台_上软包','DIRT_dash','仪表罩') if n in O];only(rl,DASH,True)
rd=K.light('红灯落在仪表台','AREA',(-.5,-4.2,1.98),135,(1,.022,.016),.12,look=(.27,-.80,1.11),parent=H,shape='DISK');rd.visible_camera=rd.visible_transmission=False;rd.data.spread=math.radians(13);key(rd,[(0,0),(6.9,0),(7.35,.45),(8.0,1),(14.6,1),(14.75,.02),(15,0)]);only(rd,DASH)
gl=K.light('绿灯进来','AREA',(-.5,-4.2,1.98),260,(.04,1,.36),.8,look=(0,.8,1.25),parent=H);gl.visible_camera=False;key(gl,[(0,0),(14.6,0),(14.72,1),(16,.8)])
rk=K.light('棺盖红','AREA',(-.30,1.2,1.74),6.5,(1,.03,.025),.35,look=(.05,1.75,1.36),parent=H);rk.visible_camera=False;key(rk,[(0,0),(7.3,0),(8.1,1),(14.6,1),(14.72,0)])
gk=K.light('棺盖绿','AREA',(-.30,1.2,1.74),4.2,(.05,1,.34),.35,look=(.05,1.75,1.36),parent=H);gk.visible_camera=False;key(gk,[(0,0),(14.6,0),(14.75,1),(16,.9)])
for nm,col,e,pt in(('红',(1,.03,.025),1,[(0,0),(7.3,0),(8.1,1),(14.6,1),(14.72,0)]),('绿',(.05,1,.34),.65,[(0,0),(14.6,0),(14.75,1),(16,.9)])):
    a_=K.light('棺盖肩'+nm,'AREA',(.16,.92,1.72),1.6*e,col,.10,look=(0,1.25,1.34),parent=H);a_.visible_camera=False;key(a_,pt)
    b_=K.light('帘缝'+nm,'AREA',(-.46,.30,1.60),3.4*e,col,.035,look=(0,.60,1.42),parent=H);b_.visible_camera=False;key(b_,pt);only(b_,['帘_留缝_左','帘_留缝_右'])
gd=bpy.data.meshes.new('窗框影');gv=[];gf=[]
A_=V((-.46,.30,1.60));D0=(V((0,.60,1.42))-A_).normalized();X_=D0.cross(V((0,0,1))).normalized();Y_=X_.cross(D0)
for x0,x1,sk in((-.075,-.052,.012),(-.030,-.024,-.004),(-.004,.012,.010),(.031,.035,.003),(.050,.080,-.01)):
    k=len(gv);gv+=[A_+D0*.11+X_*a+Y_*b for a,b in((x0-sk,-.09),(x1-sk,-.09),(x1+sk,.09),(x0+sk,.09))];gf.append((k,k+1,k+2,k+3))
k=len(gv);gv+=[A_+D0*.11+X_*a+Y_*b for a,b in((-.09,-.030),(.09,-.022),(.09,-.012),(-.09,-.018))];gf.append((k,k+1,k+2,k+3))
gd.from_pydata(gv,[],gf);go=O.new('窗框影',gd);link(go);go.parent=H;go.visible_camera=go.visible_glossy=go.visible_diffuse=go.visible_transmission=False
for n in('雪地反光前','雪地反光左','雪地反光右'):O[n].visible_transmission=False;key(O[n],[(0,1),(6.9,1),(8.0,.10),(14.6,.10),(15.4,.6)])
cl=K.light('杯架光','AREA',(-.03,-.25,1.15),.30,(1,.30,.16),.10,look=(-.045,-.12,.62),parent=H);cl.visible_camera=False;key(cl,[(0,0),(9.8,0),(10.8,1),(12,1),(12.4,.3),(14.4,.3),(14.7,0)])

def slide(t0,t1,col,k):
    for i in range(8):
        o=O[f'棺盖流光_{i}'];d=o.data.copy();n=O.new(f'滑光{t0}_{i}',d);link(n);n.parent=o.parent;n.matrix_local=o.matrix_local.copy();n.visible_camera=False;d.color=col;e=2.2*k;c=t0+(t1-t0)*(i+.5)/8;w=(t1-t0)/8*1.35
        for a,v in((c-w,0),(c,1),(c+w,0)):d.energy=e*v;d.keyframe_insert('energy',frame=1+a*30)
        K.fix(d)
slide(1.0,2.2,RED,2.4);slide(2.9,4.1,GRN,2.0);slide(4.3,5.5,RED,3.0);slide(5.6,7.0,GRN,2.0)

O['后厢垫光'].data.color=(.75,.84,1)
cf=K.light('冷补光','AREA',(0,-1.0,1.42),2.6,(.42,.6,1),.9,look=(0,.6,1.2),parent=H);cf.visible_camera=cf.visible_transmission=False;cf.visible_glossy=False;e=cf.data.energy
for a,v in((0,1),(7,.6),(8.1,.05),(14.6,.05),(15.4,.4)):cf.data.energy=e*v;cf.data.keyframe_insert('energy',frame=1+a*30)
K.fix(cf.data)
def sweep(side,t0,T,col,e):
    l=K.light('扫','AREA',(0,0,0),0,col,.10,parent=H,shape='RECTANGLE',size_y=.5);l.visible_camera=False;l.data.spread=math.radians(120)
    for i in range(9):
        u=i/8;p=V((side*.60,-1.0+1.45*u,1.42));l.location=p;l.rotation_euler=(V((-side*.12,p.y+.55-.35*u,1.22))-p).to_track_quat('-Z','Y').to_euler();l.data.energy=e*math.sin(math.pi*min(1,u*1.02))**.7 if 0<u<1 else 0
        F=1+(t0+T*u)*30;l.keyframe_insert('location',frame=F);l.keyframe_insert('rotation_euler',frame=F);l.data.keyframe_insert('energy',frame=F)
    K.fix(l);K.fix(l.data)
t=-.6;i=0
while t<6.4:
    c=(RED,GRN,RED,AMB,GRN)[i%5];sweep((1,-1)[i%2],t,1.9,c,{RED:5.5,GRN:3.6,AMB:2.6}[c]);t+=R.uniform(.75,1.0);i+=1

w=O['方向盘_转'];cd=O['圣卡_摆'];cd.location=cd.location+(cd.parent.matrix_world.inverted().to_3x3() if cd.parent else Matrix.Identity(3))@V((-.045,0,0));run=lambda t:speed(t)/5.2
for f in range(1,N+1):
    t=(f-1)/30;q=run(t)
    w.rotation_euler=(0,0,math.radians(9*noise.noise(V((dist(t)*.11,3,1)))+2.5*noise.noise(V((dist(t)*.37,7,2)))));w.keyframe_insert('rotation_euler',frame=f)
    j=beat(t)*math.sin(t*95)*.7
    cd.rotation_euler=(math.radians(4*math.sin(t*5.1)*q*(.6+.5*noise.noise(V((t*.4,1,1))))+15*brake(t)+j),math.radians(6*math.sin(t*4.4+1)*q*(.6+.6*noise.noise(V((t*.5,5,1))))+3*brake(t+.3)),math.radians(14*noise.noise(V((dist(t)*.13,2,8)))+10*brake(t)+9));cd.keyframe_insert('rotation_euler',frame=f)

K.vis(O['纸巾团'],False)
K.vis(O['面板_灰'],False)
for i,n in enumerate(('硬币10分','硬币1分','硬币25分','硬币25分b')):
    o=O[n];l0=o.location.copy();r0=o.rotation_euler.copy();g=random.Random(40+i);a=V((g.uniform(-1,1),g.uniform(-1,1),g.uniform(-.6,.6)))
    if i==0:l0=l0+V((-.004,.016,.001))
    if i==3:l0=l0+V((-.004,-.006,0))
    for f in range(325,N+1):
        t=(f-1)/30;B=beat(t);o.location=l0+V((0,0,.0016*B*abs(math.sin(t*61+i))));o.rotation_euler=(r0.x+a.x*.16*B*math.sin(t*73+i),r0.y+a.y*.16*B*math.sin(t*67+i*2),r0.z+a.z*.05*B+.012*a.z*sum(1 for b in BT if b<t));o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
    K.fix(o)
for n,p in(('帘_留缝_左',1),('帘_留缝_右',2)):
    o=O[n];l0=o.location.copy();o.data=o.data.copy();W=o.matrix_world.copy();Wi=W.inverted();vs=[W@v.co for v in o.data.vertices];ym=sum(v.y for v in vs)/len(vs);zt=max(v.z for v in vs)
    for v,c in zip(o.data.vertices,vs):
        dn=min(1,(zt-c.z)/.25);am=.55+1.1*noise.noise(V((c.x*7.3+p*5,c.z*.9,p)))+.35*noise.noise(V((c.x*17,c.z*2.2,p+7)))
        v.co=Wi@V((c.x+dn*(.016*noise.noise(V((c.x*9,c.z*1.7,p+3)))+.006*noise.noise(V((c.x*3,c.z*5,p+9)))),ym+(c.y-ym)*(1-dn+dn*max(.18,am+.35))+dn*.012*noise.noise(V((c.x*4,c.z*2.6,p+5))),c.z))
    for f in range(1,N+1,3):
        t=(f-1)/30;q=.25+.75*run(t);o.location=l0+V((.004*noise.noise(V((t*.8,p,0)))*q,.006*noise.noise(V((t*.7,p,4)))*q-.012*brake(t),0));o.keyframe_insert('location',frame=f)
for i,o in enumerate(sorted((x for x in K.C['ROSES_FULL'].all_objects if x.name.startswith(('ROSE_','LEAF'))),key=lambda x:x.name)):
    if o.type!='MESH' or o.rotation_mode=='QUATERNION':continue
    r0=o.rotation_euler.copy();g=random.Random(i);d=V((g.uniform(-1,1),g.uniform(-1,1),g.uniform(-1,1)))*math.radians(3.4 if not o.name.startswith('LEAF') else 6)
    o.keyframe_insert('rotation_euler',frame=325)
    for n,b in enumerate(BT):
        F=1+b*30;k=1.4 if n%4==0 else .8
        for a,v in((-.5,0),(1.2,1),(4,-.45),(7,.2),(10.5,0)):
            o.rotation_euler=(r0.x+d.x*k*v,r0.y+d.y*k*v,r0.z+d.z*k*v);o.keyframe_insert('rotation_euler',frame=F+a)

for o in O:
    if o.name.startswith('屏_'):K.vis(o,False)
ON,OFF=12.2,13.9;scr=O['中控屏']
bk=bpy.data.materials.new('屏黑');bk.use_nodes=True;b=bk.node_tree.nodes['Principled BSDF'].inputs;b['Base Color'].default_value=(.004,.004,.005,1);b['Roughness'].default_value=.12;b['Emission Color'].default_value=(.035,.075,.13,1)
def cst(idb,sock,pts):
    for a,v in pts:sock.default_value=v;sock.keyframe_insert('default_value',frame=round(1+a*30))
cst(bk,b['Emission Strength'],[(0,0),(ON-.04,0),(ON,.55),(ON+.13,.16),(ON+.3,.26),(OFF-.04,.26),(OFF,.05),(OFF+.1,0)]);K.fix(bk.node_tree)
import numpy as np
def smudge(w=1024,h=640):
    g=np.random.default_rng(21);y,x=np.mgrid[0:h,0:w].astype('f4');o=np.zeros((h,w),'f4')
    for k in range(11):
        cx,cy=(g.uniform(.25,.8)*w,g.uniform(.2,.85)*h);an=g.uniform(-.5,.5);ra=g.uniform(30,40);u=(x-cx)*math.cos(an)+(y-cy)*math.sin(an);v=(-(x-cx)*math.sin(an)+(y-cy)*math.cos(an))/1.35;d=np.hypot(u,v)
        rd_=.5+.5*np.sin(np.hypot(u*1.5,v+g.uniform(14,26))*1.1+2.4*np.sin(u*.07+k)+1.7*np.sin(v*.08+k*2));bl_=np.clip(.75+.55*np.sin(x*.05+k*3)*np.sin(y*.043+k)+.35*np.sin(x*.13+y*.11+k),.12,1);o=np.maximum(o,np.clip((ra-d)/12,0,1)*(.5+.5*rd_)*bl_*g.uniform(.35,1))
    for k in range(5):
        cx,cy=(g.uniform(.2,.8)*w,g.uniform(.2,.8)*h);an=g.uniform(-.5,.3);u=(x-cx)*math.cos(an)+(y-cy)*math.sin(an);v=-(x-cx)*math.sin(an)+(y-cy)*math.cos(an)+.0009*u*u;L=g.uniform(110,220)
        o=np.maximum(o,np.clip((26-np.abs(v))/14,0,1)*np.clip((L-np.abs(u))/70,0,1)*(.30+.20*np.sin(v*1.1+np.sin(u*.02)*2)))
    im=bpy.data.images.new('屏指纹',w,h,alpha=False);im.colorspace_settings.name='Non-Color';px=np.ones((h,w,4),'f4');px[...,:3]=np.clip(o,0,1)[...,None];im.pixels.foreach_set(px.ravel());im.update();return im
t_=bk.node_tree;tc_=t_.nodes.new('ShaderNodeTexCoord');mp_=t_.nodes.new('ShaderNodeMapping');bb=[V(x) for x in scr.bound_box];x0,x1,y0,y1=min(v.x for v in bb),max(v.x for v in bb),min(v.y for v in bb),max(v.y for v in bb)
mp_.inputs['Scale'].default_value=(1/(x1-x0),1/(y1-y0),1);mp_.inputs['Location'].default_value=(-x0/(x1-x0),-y0/(y1-y0),0);ti_=t_.nodes.new('ShaderNodeTexImage');ti_.image=smudge();t_.links.new(tc_.outputs['Object'],mp_.inputs[0]);t_.links.new(mp_.outputs[0],ti_.inputs[0])
rr_=t_.nodes.new('ShaderNodeMapRange');rr_.inputs[3].default_value=.09;rr_.inputs[4].default_value=.46;t_.links.new(ti_.outputs[0],rr_.inputs[0]);t_.links.new(rr_.outputs[0],b['Roughness'])
mm_=t_.nodes.new('ShaderNodeMix');mm_.data_type='RGBA';mm_.inputs[6].default_value=(.004,.004,.005,1);mm_.inputs[7].default_value=(.030,.028,.026,1);t_.links.new(ti_.outputs[0],mm_.inputs[0]);t_.links.new(mm_.outputs[2],b['Base Color'])
scr.data=scr.data.copy();scr.data.materials.clear();scr.data.materials.append(bk)
lk=O['屏漏光_中控'];K.vis(lk,True);lk.data.color=(.50,.74,1);lk.data.energy=1.5;key(lk,[(0,0),(ON-.04,0),(ON,1.2),(ON+.13,.8),(ON+.3,1),(OFF-.04,1),(OFF,.1),(OFF+.1,0)])
ck=K.light('屏光落到零钱','AREA',(-.03,-.30,1.12),.35,(.50,.74,1),.10,look=(-.045,-.12,.62),parent=H);ck.visible_camera=False;ck.data.spread=math.radians(50);key(ck,[(0,0),(ON-.04,0),(ON,1.2),(ON+.13,.7),(ON+.3,1),(OFF-.04,1),(OFF,0)])

bpy.context.view_layer.update();sn=(scr.matrix_world.to_3x3()@V((0,0,1))).normalized();sp_=scr.matrix_world@V((.030,.018,0));vd=(sp_-(H.matrix_world@cam(13.95))).normalized();rv=vd-2*vd.dot(sn)*sn
for n_,di,sz,e in(('屏里红灯',.25,.017,.0060),('屏里红天',.22,.16,.0095)):
    q_=sp_+rv*di;l_=K.light(n_,'AREA',q_,e,(1,.03,.02),sz,look=sp_,shape='DISK');l_.visible_camera=False;key(l_,[(0,0),(7.1,0),(8.0,1),(14.6,1),(14.75,0)]);only(l_,[n for n in('中控屏','中控屏_指纹') if n in O])
for n_ in('温度_左','温度_右'):
    o=O[n_];o.data=o.data.copy()
    for i,m in enumerate(o.data.materials):
        m=m.copy();o.data.materials[i]=m
        for nd in m.node_tree.nodes:
            k_={'EMISSION':'Strength','BSDF_PRINCIPLED':'Emission Strength'}.get(nd.type)
            if k_:nd.inputs[k_].default_value*=.4
FB,FR=K.T.font('NotoSansSC-Bold.otf'),K.T.font('NotoSansSC-Regular.otf');WH=emi('屏字白',(.74,.88,1),1.5);DM=emi('屏字暗',(.30,.52,.8),.5);HT=emi('屏字红',(1,.16,.05),1.5)
def show(o,a,b_):
    for t,h_ in((0,True),(a,False),(b_,True)):o.hide_render=h_;o.keyframe_insert('hide_render',frame=max(1,round(1+t*30)))
def stxt(s,x,y,size,m,a,b_,font=None,al='CENTER'):
    cu=bpy.data.curves.new('屏显','FONT');cu.body=s;cu.font=font or FB;cu.size=size;cu.align_x=al;cu.align_y='CENTER';cu.materials.append(m);o=O.new('屏显_'+s,cu);link(o);o.parent=scr;o.location=(x,y,.0016);o.visible_shadow=False;show(o,a,b_);return o
def bar(x,y,w_,h,m,a,b_,z=.0014):
    d=bpy.data.meshes.new('条');d.from_pydata([(0,-h/2,0),(w_,-h/2,0),(w_,h/2,0),(0,h/2,0)],[],[(0,1,2,3)]);d.materials.append(m);o=O.new('条',d);link(o);o.parent=scr;o.location=(x,y,z);o.visible_shadow=False;show(o,a,b_);return o
stxt('RADIO',-.086,.046,.0105,DM,ON,OFF,al='LEFT');stxt('收音机',.086,.046,.0105,DM,ON,OFF,al='RIGHT');bar(-.086,.037,.172,.0006,DM,ON,OFF)
V0=22;lev=lambda t:V0*(1-(.55*smooth(12.6,13.02,t)+.45*smooth(13.1,13.55,t)));TO=13.6
tk=bar(-.075,-.041,.150,.0045,emi('槽',(.10,.17,.27),.35),ON,TO);fl=bar(-.075,-.041,.150,.0045,WH,ON,TO,.0018)
st=None;t0=ON;f=round(1+ON*30)
while f<=round(1+TO*30):
    t=(f-1)/30;v=round(lev(t));fl.scale=(max(.001,v/30),1,1);fl.keyframe_insert('scale',frame=f)
    if v!=st or f==round(1+TO*30):
        if st is not None:stxt(str(st),0,-.003,.070,WH if st>0 else HT,t0,t)
        st=v;t0=t
    f+=1
K.fix(fl,'CONSTANT')
stxt('VOL',-.075,-.028,.0095,DM,ON,TO,al='LEFT')
stxt('关',0,.004,.062,HT,TO,OFF);stxt('RADIO OFF',0,-.040,.0125,WH,TO,OFF)

def pixel(m):
    t=m.node_tree;L_=t.links;n=t.nodes.new;tc=n('ShaderNodeTexCoord');tc.object=scr;mp_=n('ShaderNodeMapping');mp_.inputs['Scale'].default_value=(2300,2300,1);sx=n('ShaderNodeSeparateXYZ');L_.new(tc.outputs['Object'],mp_.inputs[0]);L_.new(mp_.outputs[0],sx.inputs[0]);v=[]
    for a in(0,1):
        fr_=n('ShaderNodeMath');fr_.operation='FRACT';L_.new(sx.outputs[a],fr_.inputs[0]);g=n('ShaderNodeMath');g.operation='GREATER_THAN';g.inputs[1].default_value=.22;L_.new(fr_.outputs[0],g.inputs[0]);v.append(g.outputs[0])
    mu_=n('ShaderNodeMath');mu_.operation='MULTIPLY';L_.new(v[0],mu_.inputs[0]);L_.new(v[1],mu_.inputs[1])
    ns=n('ShaderNodeTexNoise');mp2=n('ShaderNodeMapping');mp2.inputs['Scale'].default_value=(18,900,1);mp2.inputs['Rotation'].default_value=(0,0,.5);L_.new(tc.outputs['Object'],mp2.inputs[0]);L_.new(mp2.outputs[0],ns.inputs[0]);sr=n('ShaderNodeMapRange');sr.inputs[1].default_value=.66;sr.inputs[2].default_value=.72;sr.inputs[3].default_value=1;sr.inputs[4].default_value=.55;L_.new(ns.outputs[0],sr.inputs[0])
    ng=n('ShaderNodeTexNoise');ng.inputs['Scale'].default_value=26;L_.new(tc.outputs['Object'],ng.inputs[0]);gr_=n('ShaderNodeMapRange');gr_.inputs[1].default_value=.3;gr_.inputs[2].default_value=.7;gr_.inputs[3].default_value=.6;gr_.inputs[4].default_value=1.15;L_.new(ng.outputs[0],gr_.inputs[0])
    a=mu_.outputs[0]
    for x in(sr.outputs[0],gr_.outputs[0]):q_=n('ShaderNodeMath');q_.operation='MULTIPLY';L_.new(a,q_.inputs[0]);L_.new(x,q_.inputs[1]);a=q_.outputs[0]
    for nd in list(t.nodes):
        k={'EMISSION':'Color','BSDF_PRINCIPLED':'Emission Color'}.get(nd.type)
        if k:
            c_=nd.inputs[k].default_value;cb=n('ShaderNodeMix');cb.data_type='RGBA';cb.inputs[6].default_value=(0,0,0,1);cb.inputs[7].default_value=c_;L_.new(a,cb.inputs[0]);L_.new(cb.outputs[2],nd.inputs[k])
for m in(bk,WH,DM,HT):pixel(m)

for i in(1,2,3):
    K.vis(O[f'音响键{i}'],False);K.vis(O[f'音响键字{i}'],False)
src=O['旋钮_左温度'];kn=O.new('音量旋钮',None);link(kn);kn.parent=H;kn.rotation_mode='XYZ';kb=src.matrix_world.copy();kc=V((0,-.6435,.868));base=Matrix.Translation(kc)@kb.to_3x3().to_4x4()@Matrix.Scale(.92,4)
kn.matrix_world=base
sp=O.new('音量旋钮_转',None);link(sp);sp.parent=kn;bpy.context.view_layer.update()
for c_ in src.children:
    o=c_.copy();link(o);o.parent=sp;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_local=kb.inverted()@c_.matrix_world;o.name='音量'+c_.name;K.vis(o,True)
    if '刻线' in o.name:o.scale=[x*1.7 for x in o.scale]
for f in range(1,N+1,1):
    if 1+12.5*30<=f<=1+13.7*30 or f in(1,N):sp.rotation_euler=(0,0,math.radians(130-270*(1-lev((f-1)/30)/V0)));sp.keyframe_insert('rotation_euler',frame=f)
K.fix(sp)
bpy.ops.mesh.primitive_torus_add(major_radius=.0215,minor_radius=.0011,major_segments=48,minor_segments=8);rg=bpy.context.object;rm=emi('旋钮光圈',(.45,.72,1),0);rg.data.materials.append(rm);rg.parent=kn;rg.matrix_parent_inverse=Matrix.Identity(4);rg.location=(0,0,.003)
s=rm.node_tree.nodes['Emission'].inputs[1]
for a,v in((0,.015),(ON-.04,.015),(ON,3),(OFF-.04,3),(OFF,.015)):s.default_value=v;s.keyframe_insert('default_value',frame=1+a*30)
K.fix(rm.node_tree)

bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1);ic=bpy.context.object;sm=ic.data;O.remove(ic)
SN=bpy.data.materials.new('雪片');SN.use_nodes=True;b=SN.node_tree.nodes['Principled BSDF'].inputs;b['Base Color'].default_value=(.9,.92,.95,1);b['Roughness'].default_value=.9;b['Emission Color'].default_value=(1,.86,.7,1);b['Emission Strength'].default_value=.35;sm.materials.append(SN)
def flake(x,y0,y1,z0,z1,s,ph):
    o=O.new('雪',sm);link(o);o.parent=H;o.visible_diffuse=False;o.visible_shadow=False;y=y0+(y1-y0)*R.random();z=z0+(z1-z0)*R.random();new=True;st=3
    for f in range(1,N+st,st):
        t=(f-1)/30;v=speed(t)*1.25+.35;vy=v;vz=-.85+(1.0*max(0,1-(y1-y)/2.2)*v/6 if abs(x)<1.1 else 0)
        yy=y+vy*st/30;zz=z+vz*st/30;end=yy>y1 or zz<z0
        o.location=(x+.05*math.sin(t*1.7+ph),y,z);o.scale=((0,)*3 if new or end else (s,)*3);o.keyframe_insert('location',frame=f);o.keyframe_insert('scale',frame=f)
        new=False
        if end:
            new=True
            if v>1.5:y=y0+R.uniform(0,2.5);z=z0+(z1-z0)*R.random()
            else:y=y0+(y1-y0)*R.random();z=z1
        else:y,z=yy,zz
    K.fix(o)
for i in range(260):
    x=R.uniform(-2.4,2.4);flake(x,-12 if i%3 else -6,-1.75,1.05,2.7,R.uniform(.004,.0085),i)
for i in range(110):
    sd=R.choice((1,-1));flake(sd*R.uniform(1.25,2.6),-6,5,1.0,2.4,R.uniform(.004,.008),i)
glass=lambda x,y:1.209+.57*(y+1)-.147*x*x+.022
RB=bpy.data.materials.new('雨刷胶');RB.use_nodes=True;b=RB.node_tree.nodes['Principled BSDF'].inputs;b['Base Color'].default_value=(.01,.01,.011,1);b['Roughness'].default_value=.45
O['风挡_水珠'].hide_render=True
def drops():
    q=random.Random(5);vs=[];fc=[];PV=((.66,-1.24),(-.02,-1.33))
    for i in range(7500):
        x=q.uniform(-.62,.74);y=q.uniform(-1.24,-.42);inw=any(.10<math.hypot(x-a,(y-b)/.87)<.575 for a,b in PV)
        s=.0007+.0030*q.random()**5+(.0022 if q.random()<.05 else 0)
        if inw:
            if q.random()<.45:continue
            s=.0005+.0013*q.random()**4
        n=V((.294*x,-.57,1)).normalized();c=V((x,y,gz(x,y)+.003));u=n.cross(V((1,0,0))).normalized();w_=u.cross(n);o=len(vs);el=q.uniform(1,1.7);sg=7;ht=q.uniform(.35,.6)
        for rr,hh in((1,0),(.86,.5),(.5,.87)):
            for k in range(sg):
                a=k/sg*6.283;wob=1+.16*math.sin(a*2+i)+.10*math.sin(a*3+i*1.7);vs.append(c+(u*math.sin(a)*el+w_*math.cos(a))*s*rr*wob+n*s*hh*ht*1.2)
        vs.append(c+n*s*ht*1.2)
        for r_ in range(2):
            for k in range(sg):fc.append((o+r_*sg+k,o+r_*sg+(k+1)%sg,o+(r_+1)*sg+(k+1)%sg,o+(r_+1)*sg+k))
        for k in range(sg):fc.append((o+2*sg+k,o+2*sg+(k+1)%sg,o+3*sg))
    d=bpy.data.meshes.new('水珠');d.from_pydata(vs,[],fc);d.polygons.foreach_set('use_smooth',[True]*len(d.polygons));m=bpy.data.materials.new('水珠');m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'].inputs;b['Transmission Weight'].default_value=1;b['IOR'].default_value=1.33;b['Roughness'].default_value=.0;d.materials.append(m);o=O.new('水珠',d);link(o);o.parent=H;o.visible_shadow=False;o.visible_diffuse=False
drops()
def wiper(x0,y0,L):
    na=17;ns=14;cu=bpy.data.meshes.new('雨刷');v=[];fc=[]
    def pts(a):
        r=[]
        for i in range(ns+1):
            d=.02+(L-.02)*i/ns;w=.004 if d<.16 else .009;x=x0+d*math.cos(a);y=y0+d*math.sin(a)*.87;nx,ny=-math.sin(a)*w,math.cos(a)*w*.87
            for sx,dz in((-1,0),(1,0),(1,.014),(-1,.014)):r.append((x+sx*nx,y+sx*ny,glass(x+sx*nx,y+sx*ny)+dz))
        return r
    for i in range(ns):
        for j in range(4):a=i*4+j;b_=i*4+(j+1)%4;fc.append((a,b_,b_+4,a+4))
    cu.from_pydata(pts(math.pi*.985),[],fc);cu.materials.append(RB);o=O.new('雨刷',cu);link(o);o.parent=H;o.shape_key_add(name='0')
    for i in range(1,na):
        k=o.shape_key_add(name=str(i),from_mix=False)
        for vv,p in zip(k.data,pts(math.pi*(.985-.47*i/(na-1)))):vv.co=p
    sk=cu.shape_keys;sk.use_relative=False
    for k in sk.key_blocks:k.interpolation='KEY_LINEAR'
    fr=[k.frame for k in sk.key_blocks];t=-.35
    while t<7:
        for d,u in((0,0),(.12,.10),(.45,.90),(.58,1),(.70,.90),(1.05,.10),(1.18,0)):sk.eval_time=fr[0]+(fr[-1]-fr[0])*u;sk.keyframe_insert('eval_time',frame=1+(t+d)*30)
        t+=2
    for a,u in((7.65,0),(7.77,.10),(7.92,.44),(8.0,.50),(8.06,.485),(8.12,.49),(GO,.49),(GO+.2,.85),(GO+.35,1),(GO+.5,.88),(GO+.85,.1),(GO+1,0)):sk.eval_time=fr[0]+(fr[-1]-fr[0])*u;sk.keyframe_insert('eval_time',frame=1+a*30)
    K.fix(sk)
wiper(.66,-1.24,.56);wiper(-.02,-1.33,.56)

with bpy.data.libraries.load(K.CL+'/sets/sc08_02_tex.blend',link=False) as(a,b):b.images=[i for i in a.images if i.startswith('PH_')]
IM=lambda n:bpy.data.images['PH_'+n]
def scan(m,tex,scale,bright,sat,rough,bump,sheen=0):
    t=m.node_tree;n=t.nodes.new;L_=t.links
    P=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED').inputs;tc=n('ShaderNodeTexCoord');mp_=n('ShaderNodeMapping');mp_.inputs['Scale'].default_value=(scale,)*3;mp_.inputs['Rotation'].default_value=(.2,.35,.6);L_.new(tc.outputs['Object'],mp_.inputs[0])
    def im(k):
        i=n('ShaderNodeTexImage');i.image=IM(tex+'_'+k);i.projection='BOX';i.projection_blend=.35;L_.new(mp_.outputs[0],i.inputs[0]);return i.outputs[0]
    hs=n('ShaderNodeHueSaturation');hs.inputs['Saturation'].default_value=sat;hs.inputs['Value'].default_value=bright;L_.new(im('Diffuse'),hs.inputs['Color']);L_.new(hs.outputs[0],P['Base Color'])
    mr_=n('ShaderNodeMapRange');mr_.inputs[3].default_value,mr_.inputs[4].default_value=rough;L_.new(im('Rough'),mr_.inputs[0]);L_.new(mr_.outputs[0],P['Roughness'])
    bp=n('ShaderNodeBump');bp.inputs['Strength'].default_value=bump;bp.inputs['Distance'].default_value=.004;L_.new(im('Displacement'),bp.inputs['Height'])
    if P['Normal'].is_linked:L_.new(P['Normal'].links[0].from_socket,bp.inputs['Normal'])
    L_.new(bp.outputs[0],P['Normal'])
    if sheen:P['Sheen Weight'].default_value=sheen;P['Sheen Roughness'].default_value=.35
D_=bpy.data.materials
for k,sc,br in(('N_座椅皮',2.6,.16),('N_黑皮',3.2,.10),('N_方向盘皮',5,.11)):
    if k in D_:scan(D_[k],'fabric_leather_02',sc,br,.35,(.18,.72),.75)
scan(D_['N_黑绒'],'velour_velvet',3.0,.045,.12,(.75,1),.5,.35)
def lint(m,sc,th,col):
    t=m.node_tree;n=t.nodes.new;L_=t.links;P=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED').inputs;tc=n('ShaderNodeTexCoord');a=None
    for rot,st_ in((.4,(sc,sc*.09,sc)),(1.9,(sc*.8,sc*.8,sc*.10)),(2.7,(sc*2.2,sc*2.2,sc*2.2))):
        mp_=n('ShaderNodeMapping');mp_.inputs['Rotation'].default_value=(rot,rot*.7,rot*1.3);mp_.inputs['Scale'].default_value=st_;ns=n('ShaderNodeTexNoise');ns.inputs['Detail'].default_value=1;ns.inputs['Distortion'].default_value=1.2;L_.new(tc.outputs['Object'],mp_.inputs[0]);L_.new(mp_.outputs[0],ns.inputs[0]);g=n('ShaderNodeMapRange');g.inputs[1].default_value=th;g.inputs[2].default_value=th+.03;L_.new(ns.outputs[0],g.inputs[0])
        if a is None:a=g.outputs[0]
        else:x=n('ShaderNodeMath');x.operation='MAXIMUM';L_.new(a,x.inputs[0]);L_.new(g.outputs[0],x.inputs[1]);a=x.outputs[0]
    mx_=n('ShaderNodeMix');mx_.data_type='RGBA';L_.new(a,mx_.inputs[0]);src=P['Base Color']
    if src.is_linked:L_.new(src.links[0].from_socket,mx_.inputs[6])
    else:mx_.inputs[6].default_value=src.default_value
    mx_.inputs[7].default_value=(*col,1);L_.new(mx_.outputs[2],P['Base Color'])

gc,ge=K.kit('glass',parent=H)
if gc:
    for o in O:
        if o.name.split('.')[0] in('哈气','水珠','雨刷'):o.hide_render=o.hide_viewport=True
    G=gc['api'].as_module();G.mount();x_,y_=G.aim()
    G.fog('GL_FOG',[(1+t*30,x_+dx,y_+dy,st_,ra) for t,dx,dy,st_,ra in((1.45,0,0,.60,.10),(1.85,.02,-.01,.45,.12),(2.35,-.01,.01,.35,.10),(4.55,0,.01,.55,.10),(5.0,.02,0,.50,.12),(5.5,-.01,-.01,.45,.12),(6.1,.01,.01,.60,.11),(6.6,0,0,.45,.12),(9.4,.0,-.02,.28,.09))],base=[(1,.10),(240,.12),(N,.18)],dry=.30,streams=False)
    G.wipe(1,240,60,.46);G.wipe(round(1+GO*30),N+30,60,0)
    G.snow([(1,1)],wind=(0,5,-1.2),already=20)
    sn_=next(o for o in O if o.name.startswith('GL_SNOW'));G._set(sn_,'Wind',[(f,V((0,speed((f-1)/30)*1.2,-1.2))) for f in range(1,N+1,10)])
    G.slush([(1,.45),(N,.6)])
c2,e2=K.kit('curtain',parent=H)
lint(D_['N_黑绒'],420,.735,(.16,.15,.14));lint(D_['N_座椅皮'],420,.77,(.13,.12,.11));lint(D_['N_黑塑料'],420,.755,(.10,.095,.09))

import bmesh,numpy as np
def card_art(w=640,h=1020):
    y,x=np.mgrid[0:h,0:w].astype('f4');u=(x-w/2)/w;v=(y-h/2)/w;g=np.random.default_rng(8);ss=lambda a,b,t:np.clip((t-a)/(b-a),0,1)**2*(3-2*np.clip((t-a)/(b-a),0,1))
    def fbm(n0,oct=5):
        o=np.zeros((h,w),'f4');am=1
        for k in range(oct):
            n=n0*2**k;a=g.random((n+2,n+2)).astype('f4');yy=y/h*n;xx=x/w*n;i0=yy.astype(int);j0=xx.astype(int);fy=yy-i0;fx=xx-j0;fy=fy*fy*(3-2*fy);fx=fx*fx*(3-2*fx)
            o+=am*((a[i0,j0]*(1-fx)+a[i0,j0+1]*fx)*(1-fy)+(a[i0+1,j0]*(1-fx)+a[i0+1,j0+1]*fx)*fy);am*=.5
        return o/(2-2**(1-oct))
    N1,N2=fbm(4),fbm(24)
    mix=lambda a,b,t:a*(1-t[...,None])+np.array(b,'f4')*t[...,None]
    c=np.zeros((h,w,3),'f4')+np.array((.030,.055,.16),'f4');c=mix(c,(.16,.03,.045),ss(-.2,.75,v)*.9);c*=(.75+.5*N1)[...,None]
    cy=-.20;d=np.hypot(u,v-cy)*.80;a=np.arctan2(v-cy,u);ray=(np.abs(np.sin(a*24))**6*.55+np.abs(np.sin(a*12+.13))**14)*ss(.17,.21,d)*(1-ss(.26,.62,d))
    glow=np.exp(-(d/.20)**2);c=mix(c,(.95,.62,.20),np.clip(glow*.75,0,1));c=mix(c,(.85,.55,.16),np.clip(ray*(.6+.6*N2),0,.9))
    for r0,wd in((.165,.010),(.19,.003),(.205,.003)):c=mix(c,(.92,.68,.26),(np.abs(d-r0)<wd)*(.55+.5*N2).clip(0,1))
    c=mix(c,(1,.93,.74),ss(.15,.05,d)*.85)
    for cx,top,hw in((-.17,.30,.032),(0,.20,.037),(.17,.33,.032)):
        body=(np.abs(u-cx+.0012*np.sin(v*31+cx*9)+.004*(N2-.5))<hw)&(v>top)&(v<.66);sh=1-.55*np.abs((u-cx)/hw+.25).clip(0,1);c=np.where(body[...,None],np.array((.86,.78,.60),'f4')*(sh*(.34+.75*np.exp(-(v-top)/.09)))[...,None],c)
        q=np.hypot(u-cx,(v-top+.06)*.9);c+=np.array((1,.45,.10),'f4')*(np.exp(-(q/.075)**2)*.55)[...,None];fy=(v-(top-.055))/.055;fw=.017*np.clip(1-fy**2,0,1)**.5*(1-.35*fy.clip(-1,0)**2);fl=(np.abs(fy)<1)&(np.abs(u-cx)<fw*(.55+.45*(fy+1)/2+.15));c=np.where(fl[...,None],np.array((1,.88,.48),'f4'),c)
    e=np.minimum(w/2/w-np.abs(u),h/2/w-np.abs(v));gold=np.array((.72,.50,.17),'f4')
    for lo,hi in((.022,.032),(.040,.044)):c=np.where(((e>lo)&(e<hi))[...,None],gold*(.55+.9*N2)[...,None],c)
    c=np.where((e<.016)[...,None],np.array((.80,.74,.62),'f4')*(.8+.3*N1)[...,None],c)
    dot=.5+.5*np.sin(x*1.9+y*.55)*np.sin(y*1.9-x*.55);c*=(.90+.16*dot)[...,None]
    cr_=np.exp(-((w/2/w-np.abs(u))+(h/2/w-np.abs(v)))/.05);N3=fbm(70,3);wear=ss(.70,.80,N3*.55+.42*np.exp(-e/.012)+.55*cr_+.12*N2);c=c*(.80+.35*N1)[...,None];c=mix(c,(.66,.61,.52),wear*.85)
    for k in range(2):
        p=g.uniform(-.4,.4);an=g.uniform(-1.2,1.2);ln=np.abs((u-p)*np.cos(an)+v*np.sin(an)+.02*(N1-.5));c=mix(c,(.72,.67,.58),np.exp(-(ln/.0016)**2)*ss(.40,.55,N2)*.55)
    c=c*np.array((.74,.68,.55),'f4')+np.array((.012,.010,.006),'f4');im=bpy.data.images.new('圣卡图',w,h,alpha=False,float_buffer=False);px=np.ones((h,w,4),'f4');px[...,:3]=np.clip(c,0,1)[::-1]**(1/2.2);im.pixels.foreach_set(px.ravel());im.update();return im
def sheet(n,w,h,mat,off,curl_,seed,thick=0):
    d=bpy.data.meshes.new(n);nx,ny=28,44;vv=[]
    for j in range(ny+1):
        for i in range(nx+1):
            a,b=2*i/nx-1,2*j/ny-1;rx,ry=max(0,abs(a)*w/2-(w/2-.004)),max(0,abs(b)*h/2-(h/2-.004));k=math.hypot(rx,ry);f=1 if k<=.004 or rx==0 or ry==0 else .004/k
            X=math.copysign(min(abs(a)*w/2,w/2-.004)+rx*f,a);Z=math.copysign(min(abs(b)*h/2,h/2-.004)+ry*f,b)
            y=.0030*a*a+.0065*max(0,a*.85+b*.95-1.02)**1.6-.0055*max(0,-a*.9-b*.8-.98)**1.5+.004*max(0,a-b*.9-1.15)**1.4+.0005*math.sin(b*5+a*2)+.0009*noise.noise(V((a*1.7,b*2.4,seed)))
            vv.append((X,y*curl_+off,Z))
    d.from_pydata(vv,[],[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]);ul=d.uv_layers.new()
    for l in d.loops:i=l.vertex_index;ul.data[l.index].uv=(1-(i%(nx+1))/nx,(i//(nx+1))/ny)
    d.polygons.foreach_set('use_smooth',[True]*len(d.polygons));d.materials.append(mat);o=O.new(n,d);link(o);o.parent=O['圣卡_转'];o.location=(0,0,-.060)
    if thick:m=o.modifiers.new('厚','SOLIDIFY');m.thickness=thick;m.offset=0
    return o
for n in('圣卡_圣母','圣卡_老人','圣卡_塑封'):O[n].hide_render=O[n].hide_viewport=True
cm=pm_=bpy.data.materials.new('圣卡纸');cm.use_nodes=True;t_=cm.node_tree;b=t_.nodes['Principled BSDF'].inputs;ti=t_.nodes.new('ShaderNodeTexImage');ti.image=card_art();uvn=t_.nodes.new('ShaderNodeUVMap');t_.links.new(uvn.outputs[0],ti.inputs[0]);t_.links.new(ti.outputs[0],b['Base Color']);b['Roughness'].default_value=.62;b['Subsurface Weight'].default_value=0
tl_=t_.nodes.new('ShaderNodeBsdfTranslucent');t_.links.new(ti.outputs[0],tl_.inputs[0]);mx_=t_.nodes.new('ShaderNodeMixShader');mx_.inputs[0].default_value=.62;ou_=t_.nodes['Material Output'];t_.links.new(t_.nodes['Principled BSDF'].outputs[0],mx_.inputs[1]);t_.links.new(tl_.outputs[0],mx_.inputs[2]);t_.links.new(mx_.outputs[0],ou_.inputs[0])
CARD=sheet('圣卡新',.060,.0956,cm,0,1,1.3,.0005)
fm=bpy.data.materials.new('塑封膜玻璃');fm.use_nodes=True;t_=fm.node_tree;t_.nodes.clear();ou_=t_.nodes.new('ShaderNodeOutputMaterial');tr_=t_.nodes.new('ShaderNodeBsdfTransparent');gl_=t_.nodes.new('ShaderNodeBsdfGlossy');fr_=t_.nodes.new('ShaderNodeFresnel');fr_.inputs[0].default_value=1.45;ns_=t_.nodes.new('ShaderNodeTexNoise');ns_.inputs['Scale'].default_value=38;ns_.inputs['Detail'].default_value=8;bp_=t_.nodes.new('ShaderNodeBump');bp_.inputs['Strength'].default_value=.12;bp_.inputs['Distance'].default_value=.0008;mrr=t_.nodes.new('ShaderNodeMapRange');mrr.inputs[1].default_value=.45;mrr.inputs[2].default_value=.75;mrr.inputs[3].default_value=.06;mrr.inputs[4].default_value=.38
t_.links.new(ns_.outputs[0],bp_.inputs['Height']);t_.links.new(ns_.outputs[0],mrr.inputs[0]);t_.links.new(mrr.outputs[0],gl_.inputs['Roughness']);t_.links.new(bp_.outputs[0],gl_.inputs['Normal']);t_.links.new(bp_.outputs[0],fr_.inputs['Normal']);ms_=t_.nodes.new('ShaderNodeMixShader');t_.links.new(fr_.outputs[0],ms_.inputs[0]);t_.links.new(tr_.outputs[0],ms_.inputs[1]);t_.links.new(gl_.outputs[0],ms_.inputs[2]);
uu=t_.nodes.new('ShaderNodeUVMap');sx_=t_.nodes.new('ShaderNodeSeparateXYZ');t_.links.new(uu.outputs[0],sx_.inputs[0])
def mt(op,a,b=None):
    n=t_.nodes.new('ShaderNodeMath');n.operation=op
    for i,x in enumerate((a,b)):
        if x is None:continue
        if isinstance(x,(int,float)):n.inputs[i].default_value=x
        else:t_.links.new(x,n.inputs[i])
    return n.outputs[0]
ed=mt('MAXIMUM',mt('ABSOLUTE',mt('SUBTRACT',sx_.outputs[0],.5)),mt('ABSOLUTE',mt('SUBTRACT',sx_.outputs[1],.5)))
ef=mt('ADD',mt('MULTIPLY',mt('GREATER_THAN',ed,.443),.16),mt('MULTIPLY',mt('GREATER_THAN',ed,.486),.50))
tb=t_.nodes.new('ShaderNodeBsdfTranslucent');tb.inputs[0].default_value=(.85,.82,.76,1);m2=t_.nodes.new('ShaderNodeMixShader');t_.links.new(ef,m2.inputs[0]);t_.links.new(ms_.outputs[0],m2.inputs[1]);t_.links.new(tb.outputs[0],m2.inputs[2]);t_.links.new(m2.outputs[0],ou_.inputs[0])
sheet('塑封前',.0685,.1085,fm,.0011,1.12,2.1);sheet('塑封后',.0685,.1085,fm,-.0011,1.05,4.4)
cs=K.light('圣卡擦边','AREA',(-.50,-.22,1.44),.55,(1,.05,.035),.12,look=(-.045,-.42,1.25),parent=H);cs.visible_camera=False;key(cs,[(0,0),(7.1,0),(8.0,1),(14.6,1),(14.75,0)]);only(cs,['圣卡新','塑封前','塑封后'])

def crumple(n,w,h,at,rot,amp,mat,seed,twist=0):
    d=bpy.data.meshes.new(n);nx,ny=26,18;vv=[]
    for j in range(ny+1):
        for i in range(nx+1):
            u=i/nx-.5;v=j/ny-.5;q_=V((u*5+seed,v*4,seed));pin=1
            if twist:pin=1-.78*math.exp(-((abs(u)-.32)/.05)**2)
            z=amp*(noise.noise(q_)+.55*abs(noise.noise(q_*2.7))+.3*noise.noise(q_*6));vv.append((u*w,v*h*pin,z+(.35*h*pin*math.sqrt(max(0,.25-v*v)) if twist else 0)))
    d.from_pydata(vv,[],[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]);ul=d.uv_layers.new()
    for l in d.loops:ul.data[l.index].uv=((l.vertex_index%(nx+1))/nx,(l.vertex_index//(nx+1))/ny)
    d.materials.append(mat);o=O.new(n,d);link(o);o.parent=H;o.location=at;o.rotation_euler=rot;return o
def pm(n,col,ro,me_=0,**k):
    m=D_.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'].inputs;b['Base Color'].default_value=(*col,1);b['Roughness'].default_value=ro;b['Metallic'].default_value=me_
    for a,v in k.items():b[a].default_value=v
    return m
F1,F2=pm('糖纸红',(.55,.02,.03),.22,.85),pm('糖纸银',(.65,.62,.58),.25,1);RC=O['小票'].data.materials[0]
crumple('糖纸',.052,.020,(-.030,-.158,.618),(.5,.25,.7),.0035,F1,3.1,1);crumple('糖纸',.046,.018,(-.070,-.215,.667),(.1,-.1,2.0),.003,F2,8.4,1);crumple('糖纸',.05,.02,(.035,-.075,.667),(0,.1,-.5),.003,F1,5.5,1)
crumple('收据',.055,.085,(-.002,-.212,.670),(.35,.15,.35),.010,RC,2.2);crumple('收据',.05,.07,(-.085,-.150,.640),(1.2,-.3,-1.2),.009,RC,6.6)
CR=pm('碎屑',(.30,.24,.17),.9);cd_=bpy.data.meshes.new('碎屑');cd_.from_pydata([(-1,0,0),(1,-.3,0),(.2,1,.2),(0,.2,.9)],[],[(0,1,2),(0,1,3),(1,2,3),(0,2,3)]);cd_.materials.append(CR);qc=random.Random(9)
for i in range(150):
    a=qc.random()*6.28;d=.036*math.sqrt(qc.random());c_=((-.045,-.132,.6035),(-.045,-.035,.6035))[i%5==0];o=O.new('碎屑',cd_);link(o);o.parent=H;s_=qc.uniform(.0003,.0013)
    o.location=(c_[0]+d*math.cos(a),c_[1]+d*math.sin(a),c_[2]) if i<90 else (qc.uniform(-.1,.1),qc.uniform(-.27,.03),.6625);o.scale=(s_,)*3;o.rotation_euler=[qc.uniform(0,6) for _ in range(3)]
look.wear(1.15,skip=('GL_','哈气','塑封','圣卡纸','招牌','焦外','信号','屏','雨刷','S16_gyp','ROSE','S16_rose'))

for o in O:
    if o.type in('MESH','CURVE') and (o.name.startswith(('GL_IN','GL_OUT','GL_SNOW','GL_DROP','GL_STICKER','GL_PIT','GL_ICECHIPS','WINDSHIELD')) or any(q.material and q.material.name in('GL_OUT','GL_FOG','CAB_风挡玻璃') for q in o.material_slots)):
        o.visible_shadow=o.visible_diffuse=o.visible_glossy=o.visible_volume_scatter=False
for m in D_:
    if m.name.startswith(('焦外','招牌','信号','雪片','屏字','槽','旋钮光圈')):m.cycles.emission_sampling='NONE'
tg=D_.new('风挡玻璃_薄');tg.use_nodes=True;t_=tg.node_tree;t_.nodes.clear();a=t_.nodes.new('ShaderNodeBsdfTransparent');a.inputs[0].default_value=(.94,.96,.95,1);b=t_.nodes.new('ShaderNodeBsdfGlossy');b.inputs['Roughness'].default_value=.01;c=t_.nodes.new('ShaderNodeFresnel');m_=t_.nodes.new('ShaderNodeMixShader');u=t_.nodes.new('ShaderNodeOutputMaterial')
t_.links.new(c.outputs[0],m_.inputs[0]);t_.links.new(a.outputs[0],m_.inputs[1]);t_.links.new(b.outputs[0],m_.inputs[2]);t_.links.new(m_.outputs[0],u.inputs[0])
if 'WINDSHIELD' in O:
    for q in O['WINDSHIELD'].material_slots:
        if q.material and '玻璃' in q.material.name:q.material=tg

K.T.speak('Wilson','Mel 先生，您结过婚的吧？',en='You was married, right, Mr. Mel?',start=1+1.0*30,dur=2.0*30)
K.T.speak('Wilson','美甲店的 Yadira，我一直不敢开口。您第一次是怎么说的？',en="There's Yadira, at the nail salon. I can't even say hi. How'd you talk to yours, the first time?",start=1+3.3*30,dur=4.1*30)
print('NOTE 08-02 ok',len(O))
K.T.finish(K.S.camera)
