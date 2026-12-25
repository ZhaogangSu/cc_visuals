

import sys,os;R=os.path.abspath(__file__).split('/cluster/')[0];sys.path.insert(0,R+'/cluster/takes');from trap10 import *;from radio10 import *;from lib10 import _ip;import look,glass,street,breath
from mathutils.bvhtree import BVHTree
begin(240,1.1);L,A,B,VAN=after_trap(door=0,slide=0,steps=False,lin_int=False);END=242
RN=random.Random(1006);hide(cols=['长焦相机'])
KEYUP,LET,HOOK,SAY=22,29,45,76
for n in('SPR_A_LAMP','SPR_B_LAMP'):energy(n,[(1,0)])
prop(L,'刹车灯',[(1,0)]);prop(L,'近光',[(1,0)]);prop(L,'示宽尾灯',[(1,0)])
snow((-3,5.),(26,46),top=12,n=3600)
bpy.context.view_layer.update();VI=VAN.matrix_world.inverted()
def bvh(n):
    o=D.objects[n];M=VI@o.matrix_world;e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();return BVHTree.FromPolygons([M@v.co for v in e.vertices],[tuple(p.vertices) for p in e.polygons])
DB=bvh('仪表台')
def dz(x,y):
    h=DB.ray_cast(V((x,y,1.62)),V((0,0,-1)))[0];return h.z if h else 1.436

TAIL=mat('菜车尾灯',(1,.03,.015),.3,emit=5.5)
def go(root,ks):
    """render script"""
    root.animation_data_clear()
    for f in range(0,END+1):
        x,y,h=_ip([(k[0],tuple(k[1:])) for k in ks],f);root.location=(x,y,CARZ);root.rotation_euler=(0,0,rad(h));root.keyframe_insert('location',frame=f);root.keyframe_insert('rotation_euler',frame=f)
    ease(root,'LINEAR')
go(A,[(0,-2.9,-9.,2.),(80,-2.6,-19.,1.),(160,-2.3,-38.,0.),(242,-2.0,-66.,0.)]);go(B,[(0,1.3,-1.,-9.),(80,.4,-9.,-7.),(160,-.9,-25.,-4.),(242,-1.7,-51.,-1.)])
for r in(A,B):
    for s in(-1,1):box('菜车尾灯',(s*.90,3.03,1.12),(.11,.02,.36),TAIL,.008,p=r)
    q=light('菜车尾光','AREA',(0,3.3,1.1),2.6,(1,.05,.02),1.4,look=(0,8,.2),parent=r);q.visible_camera=False

rd=Radio(VAN);HA=rd.HANG.translation;HX_,HY_,HZ_=HA;HO=(-.292,-1.370,1.548)
MP=[(1,HO),(LET,HO),(36,(HX_-.004,HY_+.105,1.475)),(41,(HX_,HY_+.040,1.399)),(43,(HX_,HY_+.012,1.377)),(HOOK,(HX_,HY_-.001,1.3642)),(47,(HX_,HY_,1.3672)),(50,tuple(HA))]
MR=[(1,(-.22,-.12,-.34)),(LET,(-.22,-.12,-.34)),(37,(-.34,.10,-.14)),(HOOK,(.03,.02,0)),(50,(0,0,0))]
def micM(f):
    n=lambda k,q:noise.noise(V((f/30*q,k*7.3,1.7)));p=V(_ip(MP,f));r=V(_ip(MR,f));k=1-max(0,min(1,(f-LET)/14))
    p+=k*V((.004*n(1,.5)+.0008*n(4,2.6),.003*n(2,.45),.0045*n(3,.42)+.0008*n(5,2.4)));r+=k*V((.035*n(6,.5),.035*n(7,.45),.03*n(8,.4)))
    t=(f-HOOK)/30
    if t>0:r.y+=rad(7.)*math.exp(-t/1.5)*math.sin(2*pi*1.55*t)+rad(.35)*math.sin(f*.16);r.x+=rad(2.)*math.exp(-t/.5)*math.sin(2*pi*3.1*t)
    return Matrix.Translation(p)@Euler(tuple(r)).to_matrix().to_4x4()
def slow(f,a,b):
    t=(f-HOOK)/30;return 0. if t<0 else 3.2*math.exp(-t/3.4)*math.sin(2*pi*(.80 if a<2 else 1.02)*t+(.5 if a<2 else 0))
rd.pose(micM,1,240,quake=slow);rd.tx(1)
def anim(sock,ks):
    for f,v in ks:sock.default_value=v;sock.keyframe_insert('default_value',frame=f)
for idb in(rd.lamp.data,D.objects['话筒灯罩'].data.materials[0].node_tree):
    if idb.animation_data:idb.animation_data_clear()
anim(rd.q,[(1,12.),(KEYUP-1,12.),(KEYUP+1,.5),(KEYUP+3,0)]);energy(rd.lamp,[(1,.026),(KEYUP-1,.026),(KEYUP+1,.001),(KEYUP+3,0)])
for f,x in((KEYUP-2,.0302),(KEYUP,.0325)):rd.ptt.location.x=x;rd.ptt.keyframe_insert('location',frame=f)
for o_,h in((rd.rxo,False),(rd.txo,True)):o_.hide_render=h;o_.keyframe_insert('hide_render',frame=KEYUP)
rd.lcd.default_value=.22;rd.glow.data.energy*=.22

def dashboard():
    m=D.materials['仪表台塑料'];t=m.node_tree;b=t.nodes['Principled BSDF'];K=t.links.new;q=t.nodes.new('ShaderNodeTexCoord').outputs['Object']
    def noi(sc,det=5,ro=.6,di=0,st=None,rot=(0,0,0)):
        n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;n.inputs['Roughness'].default_value=ro;n.inputs['Distortion'].default_value=di;v=q
        if st:p=t.nodes.new('ShaderNodeMapping');p.inputs['Scale'].default_value=st;p.inputs['Rotation'].default_value=rot;K(q,p.inputs[0]);v=p.outputs[0]
        K(v,n.inputs['Vector']);return n.outputs[0]
    def r(x,a,b_,c=0.,d=1.):
        n=t.nodes.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';K(x,n.inputs[0])
        for i,y in enumerate((a,b_,c,d)):n.inputs[i+1].default_value=y
        return n.outputs[0]
    def o(op,*a):
        n=t.nodes.new('ShaderNodeMath');n.operation=op
        for i,x in enumerate(a):
            if hasattr(x,'links'):K(x,n.inputs[i])
            else:n.inputs[i].default_value=x
        return n.outputs[0]
    def mix(f,a,b_):
        n=t.nodes.new('ShaderNodeMix');n.data_type='RGBA'
        for i,x in((0,f),(6,a),(7,b_)):
            if hasattr(x,'links'):K(x,n.inputs[i])
            else:n.inputs[i].default_value=(*x,1)
        return n.outputs[2]
    vo=t.nodes.new('ShaderNodeTexVoronoi');vo.feature='DISTANCE_TO_EDGE';vo.inputs['Scale'].default_value=430;ad=t.nodes.new('ShaderNodeVectorMath');ad.operation='MULTIPLY_ADD';wn=t.nodes.new('ShaderNodeTexNoise');wn.inputs['Scale'].default_value=300;K(q,wn.inputs['Vector']);K(wn.outputs[1],ad.inputs[0]);ad.inputs[1].default_value=(.0014,)*3;K(q,ad.inputs[2]);K(ad.outputs[0],vo.inputs['Vector'])
    grain=r(vo.outputs[0],.02,.30);sc=o('MAXIMUM',r(noi(22,3,.5,0,(1,46,1),(0,0,.5)),.655,.70),r(noi(15,3,.5,0,(1,60,1),(0,0,-1.05)),.665,.70));wipe=noi(9,4,.6,1.4,(1,3.4,1),(0,0,.3));fine=noi(1900,3,.7)
    dust=o('MULTIPLY',r(noi(6,7,.68),.34,.66,.15,.85),r(wipe,.40,.60,1.,.22));dust=o('MULTIPLY',dust,o('ADD',.45,o('MULTIPLY',r(fine,.40,.66),.9)));dust=o('MULTIPLY',dust,o('SUBTRACT',1.,o('MULTIPLY',sc,.8)))
    c=mix(r(grain,0,1),(.009,.009,.010),(.028,.0275,.028));c=mix(o('MULTIPLY',dust,.52),c,(.20,.185,.16));c=mix(o('MULTIPLY',sc,.35),c,(.09,.09,.09));K(c,b.inputs['Base Color'])
    K(o('ADD',o('ADD',.36,o('MULTIPLY',wipe,.18)),o('MULTIPLY',dust,.38)),b.inputs['Roughness']);b.inputs['Specular IOR Level'].default_value=.42
    bp=t.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=1.;bp.inputs['Distance'].default_value=.00045;K(o('SUBTRACT',grain,o('MULTIPLY',sc,.7)),bp.inputs['Height']);K(bp.outputs[0],b.inputs['Normal'])
dashboard()

SX,SY=-.035,-1.700;sw=D.objects['三明治_桌上_原点'];sw.parent=VAN;sw.matrix_parent_inverse=Matrix();sw.location=(SX,SY,1.45);sw.rotation_euler=(0,0,rad(28));sw.scale=(.80,.80,.62);bpy.context.view_layer.update()
PARTS=[o for o in sw.children_recursive if o.type=='MESH' and not o.hide_render];zs=lambda:min((VI@o.matrix_world@v.co).z for o in PARTS for v in o.data.vertices)
PZ=dz(SX,SY)+.0035;sw.location.z+=PZ-zs();bpy.context.view_layer.update()
NG=64;v=[];f=[];cr=math.cos(rad(-13));sr=math.sin(rad(-13))
for j in range(NG+1):
    for i in range(NG+1):
        a,b=(i/NG-.5)*.215,(j/NG-.5)*.170;x,y=SX+.004+a*cr-b*sr,SY+a*sr+b*cr;e=max(0,max(abs(a)/.1075,abs(b)/.085)-.50)/.50
        cz=abs(noise.noise(V((a*26+3,b*26,1.))))+.5*abs(noise.noise(V((a*61,b*61,5.))));v.append((x,y,dz(x,y)+.0012+.0012*cz*(1-e)+e*e*(.007+.018*max(0,noise.noise(V((a*15,b*15,9.)))+.25))+.012*cz*e))
f=[(j*(NG+1)+i,j*(NG+1)+i+1,(j+1)*(NG+1)+i+1,(j+1)*(NG+1)+i) for j in range(NG) for i in range(NG)]
OP=worn('油纸',(.40,.35,.27),.38,45,.14,.2);b=OP.node_tree.nodes['Principled BSDF'].inputs;b['Transmission Weight'].default_value=0;b['Subsurface Weight'].default_value=.35;b['Subsurface Radius'].default_value=(.004,.003,.002);b['Subsurface Scale'].default_value=1.
P(mesh('油纸',v,f,OP,True))
def ico():
    b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=2,radius=1);r=[v.co.copy() for v in b.verts],[tuple(v.index for v in q.verts) for q in b.faces];b.free();return r
IV,IF=ico()
def bits(n,L_,m):
    v=[];f=[]
    for x,y,z,r in L_:
        k=len(v);s=RN.uniform(0,99);v+=[(x+c.x*r*(1+.5*noise.noise(c*1.7+V((s,0,0)))),y+c.y*r*(1+.5*noise.noise(c*1.7+V((s,9,0)))),z+r*.45+c.z*r*.6) for c in IV];f+=[tuple(i+k for i in q) for q in IF]
    return P(mesh(n,v,f,m,True))
BRD=worn('面包渣',(.44,.31,.17),.92,900,.3);DST=mat('灰粒',(.40,.38,.34),.9);c1=[];c2=[]
for i in range(70):
    a,q=RN.uniform(0,6.28),abs(RN.gauss(0,.075))+.045;x,y=SX+math.cos(a)*q*1.3,min(-1.60,SY+math.sin(a)*q);c1.append((x,y,dz(x,y)+(.0025 if q<.09 else 0),RN.uniform(.0005,.0021)))
for i in range(300):x,y=RN.uniform(-.34,.24),RN.uniform(-1.92,-1.60);c2.append((x,y,dz(x,y),RN.uniform(.00012,.0004)))
bits('面包渣',c1,BRD);bits('灰粒',c2,DST)
pen=P(D.objects.new('笔_根',None));col().objects.link(pen);pen.location=(.150,-1.69,dz(.150,-1.69)+.0043);pen.rotation_euler=(0,0,rad(-58))
lathe('笔杆',[(0,-.066),(.0008,-.066),(.0032,-.054),(.0042,-.050),(.0042,.045),(.0038,.046),(.0038,.060),(.0015,.061),(.0015,.068),(0,.068)],worn('笔蓝',(.012,.022,.10),.25,300),rot=(0,pi/2,0),seg=32,p=pen);box('笔夹',(.045,0,.0055),(.034,.003,.0012),STEEL,.0004,p=pen)

g=glass.Windshield(VAN,1006);g.base([(1,.20),(120,.21),(241,.27)]);g.breathe((-.10,1.64),[SAY+38],r=.22,amount=.40,hold=10,fall=70);g.drops(54,shake=HOOK);g.build(2560)

cp=[(1,(-.060,-.640,1.548)),(52,(-.066,-.668,1.538)),(150,(-.080,-.712,1.533)),(240,(-.094,-.758,1.530))]
YP=[(1,(5.6,-3.4)),(14,(5.6,-3.5)),(52,(4.0,-7.0)),(150,(3.7,-6.8)),(240,(3.3,-6.6))]
cl=[]
for f in range(1,242,4):y,p=(rad(q) for q in _ip(YP,f));cl.append((f,V(_ip(cp,f))+V((-math.sin(y)*math.cos(p),-math.cos(y)*math.cos(p),math.sin(p)))))
cl=[(f,tuple(p)) for f,p in cl]
def fd(f):
    a=(V(_ip(cl,f))-V(_ip(cp,f))).normalized();return (micM(f).translation-V(_ip(cp,f))).dot(a)
c=cam(cp,cl,50,shake=.10,parent=VAN,seed=6,fstop=4.,focus=[(f,fd(f)-.012) for f in(1,10,20,29,33,37,41,45,50,60,90,130,170,205,240)])
c.data.dof.aperture_ratio=1.33
bpy.context.view_layer.update();street.night(key='dash',mist=0)

for o in D.objects:
    if o.type=='LIGHT' and o.name.startswith('灯_'):o.data.energy*=0. if '天光' in o.name else .06
def lamp(n,p,w,h,e,c,to):
    o=light(n,'AREA',p,e,c,w,to,parent=VAN);o.data.shape='RECTANGLE';o.data.size=w;o.data.size_y=h;o.visible_camera=False;return o
nr=lamp('霓虹侧逆光',(-.70,-1.84,1.70),.05,.16,.24,(1,.07,.035),(-.26,-1.52,1.38))
km=lamp('话筒勾边',(.02,-1.86,1.78),.06,.09,.17,(.86,.93,1),(-.28,-1.50,1.38))
rim=lamp('轮廓光',(-.05,-1.92,1.90),1.1,.06,.42,(1,.66,.36),(-.05,-1.55,1.42))
bl=lamp('哈气逆光',(-.05,-1.98,1.80),.16,.16,.30,(1,.78,.55),(-.22,-1.20,1.56));bl.data.spread=rad(50)
for n_,p_,sz,e_,c_ in(('雾上红',(-.46,-2.35,1.62),.10,.30,(1,.06,.03)),('雾上橙',(.10,-2.40,1.66),.16,.16,(1,.50,.18))):lamp(n_,p_,sz,sz,e_,c_,(p_[0]*.9,-1.9,1.62))
r2=random.Random(12);k=[(1,.24)];f=34
while f<END:k+=[(f,.24),(f+1,.24*r2.uniform(.45,.7)),(f+3,.25),(f+5,.18),(f+7,.24)];f+=r2.randint(66,120)
energy(nr,k)

breath.puff((-.375,-1.000,1.635),SAY,'talk',yaw=27,pitch=-13,parent=VAN,s=1.,seed=3)
look.wear(.6,only={m.name for c_ in('VAN_CAB','VAN_SEATS') for o in D.collections[c_].all_objects if o.type=='MESH' for m in o.data.materials if m and m.name!='仪表台塑料' and '玻璃' not in m.name})
T.speak('Haggerty','那个人，以前肯定被人绑架过。',en='That man has been kidnapped before.',start=SAY,dur=92)
T.finish(c)
