import sys,os;R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))));sys.path.insert(0,R+'/lib');from s09 import *
import numpy as np,bmesh,s09,look,assets09 as AS,text3d as T
from props09 import tablet as TABL,phone_table as PT
N=660;begin(N);rnd=random.Random(907);Q=Quaternion;vl=bpy.context.view_layer;C_=S.collection.objects
Zup=V((0,0,1));TZ=.602
BRAKE=385;DOOR=(445,452);CUT=463
BRAKE_S,CUT_S=(BRAKE-1)/30,(CUT-1)/30
JOLT=[(BRAKE,1.),(BRAKE+5,.55),(DOOR[0],.42),(DOOR[1],.34)]

def pbr(n,c,rough=.4,metal=0.,em=None,es=0.,coat=0.,tr=0.,ior=1.5):
    m=D.materials.new(n);b=m.node_tree.nodes['Principled BSDF'].inputs;b['Base Color'].default_value=(*c,1);b['Roughness'].default_value=rough;b['Metallic'].default_value=metal;b['Emission Color'].default_value=(*(em or c),1);b['Emission Strength'].default_value=es;b['Coat Weight'].default_value=coat;b['Transmission Weight'].default_value=tr;b['IOR'].default_value=ior;return m
def emi(m):return m.node_tree.nodes['Principled BSDF'].inputs
def ui(n,c,e=.2):return pbr('屏_'+n,(0,0,0),.6,0,c,e)
def meshobj(n,vs,fs,m=None,smooth=True,parent=None):
    me=D.meshes.new(n);me.from_pydata([tuple(v) for v in vs],[],fs);me.update();o=O.new(n,me);C_.link(o);o.parent=parent
    if smooth:me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    if m:me.materials.append(m)
    return o
def rbox(n,sx,sy,sz,r,m):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1)
    for v in bm.verts:v.co=V((v.co.x*sx,v.co.y*sy,v.co.z*sz))
    bmesh.ops.bevel(bm,geom=[e for e in bm.edges if abs(e.verts[0].co.z-e.verts[1].co.z)>sz*.5],offset=r,segments=5,affect='EDGES',profile=.5)
    bmesh.ops.bevel(bm,geom=[e for e in bm.edges if e.verts[0].co.z>0 and e.verts[1].co.z>0 and e.calc_face_angle(0)>1],offset=min(r,sz)*.45,segments=3,affect='EDGES',profile=.5)
    me=D.meshes.new(n);bm.to_mesh(me);bm.free();me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.materials.append(m);o=O.new(n,me);C_.link(o);return o
def lathe(n,prof,m,seg=64,parent=None):
    vs=[V((r*math.cos(2*math.pi*j/seg),r*math.sin(2*math.pi*j/seg),z)) for r,z in prof for j in range(seg)];fs=[(i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j) for i in range(len(prof)-1) for j in range(seg)];return meshobj(n,vs,fs,m,True,parent)
def txt(s,h,m,parent,x,y,z,align='CENTER',f='NotoSansSC-Bold.otf',rz=0):
    c=D.curves.new('印字','FONT');c.body=s;c.font=T.font(f);c.size=h;c.align_x=align;c.materials.append(m);o=O.new('印字_'+s,c);C_.link(o);o.parent=parent;o.location=(x,y,z);o.rotation_euler.z=rz;return o
def jolt(f):
    return sum(a*math.exp(-(f-h)/4.)*math.cos((f-h)*1.45) for h,a in JOLT if f>=h)
vl.update();HAD=set(D.objects)

TC=V((-1.62,-2.86,0));TR=.46
tb=O['边几'];tb.location=(TC.x,TC.y,tb.location.z);tb.scale=(tb.scale.x*TR/.29,tb.scale.y*TR/.29,tb.scale.z)
for q in [O['台灯'],*O['台灯'].children_recursive]:q.hide_render=q.hide_viewport=True
for n in('靠枕2','靠垫2','靠垫2滚边'):O[n].hide_render=O[n].hide_viewport=True
BOX=AS.mat('Wood067',size=.30,rough=.8,val=.6)
PT.desk(TC,TR,TZ,replace='边几面')
for n,k in(('pr_phled_on',0),('rm_灯泡',.6),('rm_烛泡',1.),('rm_乳白玻璃',.05)):emi(D.materials[n])['Emission Strength'].default_value=k
ph=O['pr_desk_phone'];ph.location=ph.location+V((-1.378,-2.748,.602))-ph.matrix_world.translation
for n in('电线','电线.001'):O[n].hide_render=True
vl.update();PM=ph.matrix_world.copy()

COOL=lambda f:sm(f,CUT+4,CUT+50)
def flick(f):
    x=1+.04*noise.noise(V((f*.06,3,0)))
    for h,a in((BRAKE,.75),(BRAKE+4,.45),(DOOR[0],.22),(DOOR[1],.18)):
        if f>=h:x*=1-a*math.exp(-(f-h)/2.2)
    return x
for o in [o for o in D.objects if o.type=='LIGHT']:o.data.energy*=0 if o.name=='灯_台灯' else .02 if '窗引导' not in o.name else .15
def area(n,loc,look,e,col,sx,sy=None,parent=None):
    l=D.lights.new(n,'AREA');l.energy=e;l.color=col;l.size=sx
    if sy:l.shape='RECTANGLE';l.size_y=sy
    o=O.new(n,l);C_.link(o);o.visible_camera=False;o.location=loc
    if look is not None:o.rotation_mode='QUATERNION';o.rotation_quaternion=(V(look)-V(loc)).to_track_quat('-Z','Y')
    return o

with D.libraries.load(R+'/hero/carlyle_kit.blend',link=False) as (a_,b_):b_.lights=[n for n in a_.lights if n.startswith('KEY_warm')][:1]
S.view_settings.exposure=2.25
KEY=area('小暖灯',(-.58,-3.47,1.22),(-1.60,-2.72,.62),4.2,(1.,.60,.26),.16)
KEY.data=b_.lights[0]
win=area('窗光',(-2.05,-4.25,1.35),(-1.70,-2.75,.65),.5,(.36,.55,1.),.9)
rim=area('边光',(-2.185,-3.02,.90),(-1.893,-2.66,.636),0,(.60,.76,1.),.10)
for f in range(0,N+2):
    w=COOL(f);k=KEY.data;k.energy=4.2*flick(f)*(1-.90*w);k.color=V((1.,.60,.26)).lerp(V((.85,.66,.50)),w);k.keyframe_insert('energy',frame=f);k.keyframe_insert('color',frame=f)
    win.data.energy=.5+.9*w;win.data.keyframe_insert('energy',frame=f);rim.data.energy=.45*sm(f,CUT+40,CUT+120);rim.data.keyframe_insert('energy',frame=f)

def plastic(n,col,rough,dirt):
    m=D.materials[n];nt=m.node_tree;ns=nt.nodes;b=[x for x in ns if x.type=='BSDF_PRINCIPLED'][0];tc=ns.new('ShaderNodeTexCoord');a=ns.new('ShaderNodeTexNoise');a.inputs['Scale'].default_value=11;a.inputs['Detail'].default_value=8;c=ns.new('ShaderNodeTexNoise');c.inputs['Scale'].default_value=420;c.inputs['Detail'].default_value=2
    nt.links.new(tc.outputs['Object'],a.inputs['Vector']);nt.links.new(tc.outputs['Object'],c.inputs['Vector']);mp=ns.new('ShaderNodeMapRange');mp.interpolation_type='SMOOTHSTEP';mp.inputs[1].default_value=.36;mp.inputs[2].default_value=.70;nt.links.new(a.outputs[0],mp.inputs[0])
    sp_=ns.new('ShaderNodeMapRange');sp_.inputs[1].default_value=.66;sp_.inputs[2].default_value=.72;sp_.inputs[4].default_value=.55;nt.links.new(c.outputs[0],sp_.inputs[0])
    m1=ns.new('ShaderNodeMix');m1.data_type='RGBA';m1.inputs[6].default_value=(*col,1);m1.inputs[7].default_value=(*[x*y for x,y in zip(col,(.72,.56,.34))],1);nt.links.new(mp.outputs[0],m1.inputs[0])
    m2=ns.new('ShaderNodeMix');m2.data_type='RGBA';nt.links.new(sp_.outputs[0],m2.inputs[0]);nt.links.new(m1.outputs[2],m2.inputs[6]);m2.inputs[7].default_value=(*dirt,1);nt.links.new(m2.outputs[2],b.inputs['Base Color'])
    for l in list(b.inputs['Roughness'].links):nt.links.remove(l)
    b.inputs['Roughness'].default_value=rough
plastic('pr_ph_ivory',(.50,.40,.235),.42,(.10,.075,.045));plastic('pr_phkey_ivory',(.44,.35,.21),.17,(.12,.09,.05))

top=O['pr_top'];card=O['pr_card'];cv=[card.matrix_world@v.co for v in card.data.vertices];tm=top.matrix_world.to_3x3();cc=sum(cv,V())/4
ax,ay,az=[tm.col[i].normalized() for i in range(3)];LW=.092;LH=.040;card.hide_render=True;B3=Matrix((ax,ay,az)).transposed().to_4x4()
def onphone(o,x,y,z):o.matrix_world=Matrix.Translation(cc+ax*x+ay*y+az*z)@B3;o.parent=ph;o.matrix_parent_inverse=PM.inverted();return o
lcdm=pbr('液晶',(.02,.03,.03),.12,0,(.30,.62,.50),.028);onphone(rbox('液晶屏',LW*.98,LH*.98,.003,.003,lcdm),0,0,.0015)
ink=ui('液晶字',(.62,1.,.82),.13);ink2=ui('液晶字灭',(.62,1.,.82),.035)
def lcd(s,h,y,a,b,m=ink):
    o=txt(s,h,m,None,0,0,0,'LEFT');onphone(o,-LW*.43,y,.0033);step(o,'hide_render',0,a>0)
    if a>0:step(o,'hide_render',a,False)
    if b<=N:step(o,'hide_render',b,True)
lcd('免提通话',LH*.24,LH*.14,0,CUT)
for k in range(17,33):a=CUT-30*(33-k);lcd(f'00:{k:02d}',LH*.40,-LH*.36,max(0,a),a+30)
lcd('通话结束',LH*.24,LH*.14,CUT,N+9,ink2);lcd('00:33',LH*.40,-LH*.36,CUT,N+9,ink2)
for f,e in((0,.028),(CUT-1,.028),(CUT,.010),(CUT+60,.002)):i=emi(lcdm)['Emission Strength'];i.default_value=e;i.keyframe_insert('default_value',frame=f)
ledm=pbr('免提灯',(.10,.008,.006),.2,0,(1,.035,.015),1,coat=.5);LX,LY=LW*.5-.013,-LH*.5-.0125
onphone(rbox('灯座',.032,.0105,.0030,.004,pbr('灯座',(.03,.03,.03),.4)),LX,LY,.0008);onphone(rbox('免提灯',.026,.0062,.0046,.003,ledm),LX,LY,.0022)
ll=D.lights.new('免提灯光','POINT');ll.color=(1,.05,.02);ll.shadow_soft_size=.004;onphone((lambda o:(C_.link(o),o)[1])(O.new('免提灯光',ll)),LX,LY,.014)
TALK=[(30,132,1.),(192,234,.35),(282,BRAKE,1.)]
def led(f):
    if f>=CUT:return 1.4*math.exp(-(f-CUT)/1.2) if f<CUT+6 else 0
    g=.62
    for a,b,k in TALK:
        if a<=f<b:g+=k*.55*abs(noise.noise(V((f*.17,a,0))))*2*sm(f,a,a+6)*(1-sm(f,b-5,b))
    if f>=BRAKE:g=.75+.6*math.exp(-(f-BRAKE)/6)+(.25 if noise.noise(V((f*.45,9,0)))>.08 else -.12)
    return g*(1-.6*(f in(DOOR[0],DOOR[0]+1,DOOR[1],CUT-4,CUT-3)))
for f in range(0,N+2):g=led(f);i=emi(ledm)['Emission Strength'];i.default_value=g*2.4;i.keyframe_insert('default_value',frame=f);ll.energy=g*.035;ll.keyframe_insert('energy',frame=f)
lin(ledm.node_tree);lin(ll)
pe=ph.rotation_euler.copy();pl=ph.location.copy()
bake(ph,N,lambda f:(pl+V((.0022*jolt(f),0,.0010*abs(jolt(f-1)))),(pe.x+.004*jolt(f-2),pe.y+.005*jolt(f),pe.z+.010*jolt(f))),('location','rotation_euler'))

for q in O['pr_ipad.001'].children_recursive:q.hide_render=True
PAD=TABL.build(loc=(-1.715,-2.865,TZ),rot=math.radians(174),power=.3,size=12.9)
TABL.animate(PAD,[dict(name='灵车',color='蓝',path=[(0,('麦迪逊',77.2)),(22,('麦迪逊',80.6))],trail=('麦迪逊',72))],view='上城',width=520,clock='0:33')
TABL.glow(PAD,energy=.03)

GP=V((-1.590,-2.668,TZ))
def thin(n,tint,ior,edge):
    m=D.materials.new(n);nt=m.node_tree;ns=nt.nodes;ns.clear();o=ns.new('ShaderNodeOutputMaterial');mx=ns.new('ShaderNodeMixShader');fr_=ns.new('ShaderNodeFresnel');fr_.inputs[0].default_value=ior;g=ns.new('ShaderNodeBsdfGlossy');g.inputs['Roughness'].default_value=.015;t=ns.new('ShaderNodeBsdfTransparent')
    lw=ns.new('ShaderNodeLayerWeight');lw.inputs[0].default_value=.35;cm=ns.new('ShaderNodeMix');cm.data_type='RGBA';cm.inputs[6].default_value=(*tint,1);cm.inputs[7].default_value=(*edge,1);k=nt.links.new;k(lw.outputs['Facing'],cm.inputs[0]);k(cm.outputs[2],t.inputs[0]);ge=ns.new('ShaderNodeNewGeometry');io=ns.new('ShaderNodeMix');io.inputs[2].default_value=ior;io.inputs[3].default_value=1/ior;k(ge.outputs['Backfacing'],io.inputs[0]);k(io.outputs[0],fr_.inputs[0]);k(fr_.outputs[0],mx.inputs[0]);
    k(t.outputs[0],mx.inputs[1]);k(g.outputs[0],mx.inputs[2]);k(mx.outputs[0],o.inputs[0]);return m
gl=thin('玻璃杯',(.97,.98,.97),1.5,(.74,.78,.77));RG=.0345
lathe('水杯',[(.0001,0),(.030,0),(.0325,.002),(.0335,.006),(.0375,.098),(.0369,.0992),(.0362,.098),(.0322,.011),(.0305,.009),(.0001,.009)],gl).location=GP
ZW=.052;KR=2*math.pi/.0098;nr=40;rw=.0341
prof=[(.0001,.0092),(.0304,.0092),(.0321,.0112),(rw,ZW+.0006)]+[(rw*(1-i/nr)+.00005,ZW+.0006*math.exp(-i/2.)) for i in range(1,nr+1)]
w_=lathe('半杯水',prof,thin('水',(.90,.94,.95),1.33,(.76,.81,.82)),96);w_.location=GP;w_.shape_key_add(name='静')
for nme,fn in(('余弦',lambda r:math.cos(KR*r)),('正弦',lambda r:math.sin(KR*r))):
    q=w_.shape_key_add(name=nme);q.slider_min=-2;q.slider_max=2
    for i in range(4*96,len(prof)*96):v=w_.data.vertices[i].co;r=math.hypot(v.x,v.y);q.data[i].co=V((v.x,v.y,v.z+.00095*fn(r)*min(1,(rw-r)/.003+.25)*(.6+.9*math.exp(-r/.012))))
kb=w_.data.shape_keys.key_blocks
for f in range(0,N+2):
    A=.035+.03*noise.noise(V((f*.05,0,4)));ph_=f*.55
    for h,a in((BRAKE,1.25),(DOOR[0],.75),(DOOR[1],.6)):
        if f>=h:A+=a*min(1,(f-h)/2)*math.exp(-(f-h)/24)
    kb['余弦'].value=A*math.cos(ph_);kb['正弦'].value=A*math.sin(ph_);kb['余弦'].keyframe_insert('value',frame=f);kb['正弦'].keyframe_insert('value',frame=f)

def on(o,x,y,z,yaw):o.location=(x,y,z);o.rotation_euler=(0,0,math.radians(yaw));return o
NP=V((-1.787,-2.690,TZ));NA=math.radians(194);PT.notepad(NP,194,curl=.0015)
def page():
    """render script"""
    src=D.images.load(R+'/lib/props09/tex/phone_table_便签.jpg',check_existing=True);K=13;W,H=76*K,127*K;w0,h0=src.size;px=np.empty(w0*h0*4,np.float32);src.pixels.foreach_get(px);px=px.reshape(h0,w0,4)[::-1,:,:3][::2,::2][:H,:W].copy();px=np.where(px<=.0031308,px*12.92,1.055*np.maximum(px,1e-6)**(1/2.4)-.055) if src.is_float else px
    g=np.random.default_rng(77);y0=int(24*K);fl=np.median(px[int(20*K):int(24*K),int(8*K):W-int(8*K)],axis=(0,1));yy,xx=np.mgrid[0:H,0:W]/K
    low=sum(np.sin(xx*a+yy*b+c)*k for a,b,c,k in((.05,.03,1.,.5),(.11,-.07,2.,.3),(-.04,.13,4.,.4)));grain=g.random((H,W),np.float32);grain=(grain+np.roll(grain,1,0)+np.roll(grain,1,1)+np.roll(grain,1,(0,1)))/4
    pap=fl[None,None]*(1+.012*low-.05*(grain-.5))[...,None];ln=np.zeros((H,W),np.float32)
    for i in range(9):ln=np.maximum(ln,(np.abs(yy-(31+10*i))<.06)*((xx>7)&(xx<69)))
    pap=pap*(1-.24*ln[...,None])+np.array([.20,.235,.225])*.24*ln[...,None];e=np.minimum(np.minimum(xx,76-xx),127-yy);pap*=(1-.07*np.exp(-e/2.2))[...,None];px[y0:]=pap[y0:]
    ink=np.zeros((H,W),np.float32)
    def tri(P,k):
        a,b,c=P;x0,x1=int(max(0,min(a[0],b[0],c[0])*K)),int(min(W-1,max(a[0],b[0],c[0])*K+1));q0,q1=int(max(0,min(a[1],b[1],c[1])*K)),int(min(H-1,max(a[1],b[1],c[1])*K+1))
        if x1<=x0 or q1<=q0:return
        X,Y=xx[q0:q1,x0:x1]+.5/K,yy[q0:q1,x0:x1]+.5/K;d=[(v[0]-u[0])*(Y-u[1])-(v[1]-u[1])*(X-u[0]) for u,v in((a,b),(b,c),(c,a))];m=((d[0]>=0)&(d[1]>=0)&(d[2]>=0))|((d[0]<=0)&(d[1]<=0)&(d[2]<=0));z=ink[q0:q1,x0:x1];z[m]=np.maximum(z[m],k)
    x=8.;end=None
    for ch,h,a,dy,k in(('坚',17.5,-2.5,0,.95),('尼',16.,1.5,1.0,.86),('街',17.5,-3.5,-.6,1.)):
        c=D.curves.new('字',type='FONT');c.body=ch;c.font=D.fonts.load(R+'/fonts/ZhiMangXing-Regular.ttf',check_existing=True);c.size=h;c.resolution_u=6;c.fill_mode='FRONT';o=O.new('字',c);C_.link(o);vl.update();me=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();me.calc_loop_triangles();t=math.radians(a);Q=[(x+v.co.x*math.cos(t)-v.co.y*math.sin(t),62+dy-(v.co.x*math.sin(t)+v.co.y*math.cos(t))) for v in me.vertices]
        for l in me.loop_triangles:tri([Q[i] for i in l.vertices],k)
        x1=max(q[0] for q in Q)
        if ch=='街':lowr=[q for q in Q if q[0]>x1-6.5];end=max(lowr,key=lambda q:q[1])
        x+=(x1-x)*1.0+1.2;D.objects.remove(o)
    ex,ey=end;L=[(ex+13*u**1.15+.35*math.sin(u*7),ey-.4+7.5*u**.8) for u in[i/60 for i in range(61)]]
    for i,(a,b) in enumerate(L):q=.34*(1-.55*i/60)+.05*math.sin(i*.9);d=np.hypot(xx-a,yy-b);ink=np.maximum(ink,np.clip((q-d)/.12+.5,0,1)*(.95-.55*i/60))
    bl=lambda z,n:(lambda f:f(f(z,0),1))(lambda z,ax:sum(np.roll(z,k,ax) for k in range(-n,n+1))/(2*n+1));ink=bl(ink.astype(np.float32),1);tooth=np.clip((grain-.36)*5,0,1);gk=(ink*(.42+.58*tooth)*.80)[...,None];sm_=np.roll(bl(ink,18),(6,22),(0,1))[...,None]
    px=px*(1-.10*sm_);px=px*(1-gk)+np.array([.235,.235,.25])*gk;hgt=.5-.36*bl(ink,2)+.05*(grain-.5)
    def img(n,A,col):
        im=D.images.new(n,W,H,alpha=False,is_data=not col);B=np.ones((H,W,4),np.float32);B[...,:3]=A if A.ndim==3 else A[...,None];im.pixels.foreach_set(np.clip(B[::-1],0,1).ravel());im.update();im.pack();return im
    A,B=img('信纸_坚尼街',px,True),img('信纸_压痕',hgt,False)
    for n in D.materials['LOOK_便签'].node_tree.nodes:
        if n.type=='TEX_IMAGE':n.image=B if '压痕' in n.image.name else A
    return L[-1]
TIPX,TIPY=page()
def onpage(x,y,z=.0066):x,y=(x-38)/1000,(63.5-y)/1000;return NP+V((x*math.cos(NA)-y*math.sin(NA),x*math.sin(NA)+y*math.cos(NA),z))
PN=PT.pencil((0,0,0),0);PN.rotation_mode='QUATERNION';body=O['铅笔_身'];PA_=NA+math.radians(-72);dr=V((math.cos(PA_),math.sin(PA_),0));sd=V((math.cos(PA_-math.pi/2),math.sin(PA_-math.pi/2),0))
O['铅笔屑'].parent=None;O['铅笔屑'].location=onpage(TIPX,TIPY,.0067);body.rotation_mode='XYZ';tp=onpage(TIPX,TIPY)
def hexh(a):a=a%(math.pi/3);return min(.0035/math.cos(math.pi/6)*math.cos(math.pi/6-a),.0035*1.118)
for f in range(0,N+2):
    t=max(0.,min(1.,(f-CUT-14)/74));u=1-(1-t)**1.8;a=math.pi*u;a-=.17*math.sin(6*a)*(1 if t<1 else 0);a+=.10*math.exp(-max(0,f-CUT-88)/7)*math.sin(max(0,f-CUT-88)*.55) if t>=1 else 0
    p=tp+sd*(.0037*a);d_=max(.004,(38-((TIPX-38)+0))/1000/math.cos(math.radians(72))+.0037*a*math.tan(math.radians(72)));sl=math.atan2(.0066,.142-d_)
    PN.location=p+V((0,0,math.tan(sl)*d_));PN.rotation_quaternion=dr.to_track_quat('X','Z')@Matrix.Rotation(sl,3,'Y').to_quaternion();PN.keyframe_insert('location',frame=f);PN.keyframe_insert('rotation_quaternion',frame=f)
    h=hexh(a);body.rotation_euler=(a,0,0);body.location=(0,.0035*math.sin(a),h-.0035*math.cos(a));body.keyframe_insert('rotation_euler',frame=f);body.keyframe_insert('location',frame=f)
PADP=onpage(38,55)
on(rbox('房卡',.0856,.054,.0009,.003,pbr('房卡面',(.035,.03,.028),.35)),-1.487,-2.520,TZ+.0005,158);on(rbox('房卡条',.0856,.007,.0002,.0005,pbr('房卡金',(.55,.36,.14),.3,1)),-1.487,-2.520,TZ+.0011,158)

def dup(n,x,y,rz,k=1.,z=TZ,tilt=0):
    root=O[n];P0=root.matrix_world.copy();M1=Matrix.Translation((x,y,z))@Matrix.Rotation(math.radians(rz),4,'Z')@Matrix.Rotation(math.radians(tilt),4,'X')@Matrix.Scale(k,4)@Matrix.Translation(-P0.translation)
    for o in [root,*root.children_recursive]:
        if o.type in('MESH','CURVE'):q=o.copy();q.parent=None;q.animation_data_clear();C_.link(q);q.matrix_world=M1@o.matrix_world
dup('pr_coffee.002',-1.700,-2.512,40);dup('pr_napkin.002',-1.260,-2.985,20,.6);dup('pr_pen.002',-1.572,-2.545,75)
for x,y,a,q in((-1.625,-2.985,10,0),(-1.886,-2.797,200,2),(-1.610,-2.455,75,2)):AS.place('tissue',(x,y,TZ),a,part=q)
AS.place('round_spectacles',(-1.955,-2.985,TZ),150);AS.place('stationery_supplies',(-1.985,-2.655,TZ),70,part='eraser')
def ring3(n,R_,r_,m,x,y,z,tilt=0,sq=1.):
    vs=[];A_,B_=40,8
    for i in range(A_):
        a=2*math.pi*i/A_
        for j in range(B_):b_=2*math.pi*j/B_+a*3;q=r_*(1+.12*math.sin(9*a+j));vs.append(V(((R_+q*math.cos(b_))*math.cos(a),(R_+q*math.cos(b_))*math.sin(a)*sq,q*math.sin(b_)+R_*math.sin(tilt)*math.cos(a)+r_)))
    o=meshobj(n,vs,[(i*B_+j,((i+1)%A_)*B_+j,((i+1)%A_)*B_+(j+1)%B_,i*B_+(j+1)%B_) for i in range(A_) for j in range(B_)],m);o.location=(x,y,z);o.rotation_euler.z=rnd.random()*6;return o
hair=pbr('头绳',(.02,.02,.025),.9);ring3('头绳',.021,.0024,hair,-1.648,-2.590,TZ,.0,.8)
steel=pbr('发夹',(.03,.03,.035),.3,.9);nick=pbr('镍币',(.42,.40,.37),.35,1);cop=pbr('铜币',(.32,.14,.07),.42,1)
def wire(n,P,r_,m):
    c=D.curves.new(n,'CURVE');c.dimensions='3D';c.bevel_depth=r_;c.bevel_resolution=3;sp_=c.splines.new('NURBS');sp_.points.add(len(P)-1);sp_.use_endpoint_u=True;sp_.order_u=4
    for q,v in zip(sp_.points,P):q.co=(*v,1)
    c.materials.append(m);o=O.new(n,c);C_.link(o);return o
for x,y,a in((-1.600,-2.600,.4),(-1.540,-2.585,1.3),(-1.505,-2.655,2.2),(-1.845,-2.520,.2)):
    d=V((math.cos(a),math.sin(a),0));e=V((-d.y,d.x,0));c=V((x,y,TZ+.0011));wire('发夹',[c-d*.024+e*.001,c-d*.012+e*.0022,c+e*.0010,c+d*.012+e*.0024,c+d*.025+e*.0022,c+d*.0275,c+d*.025-e*.0022,c-d*.026-e*.0010],.0008,steel)
for i,(x,y,m) in enumerate(((-1.500,-2.610,nick),(-1.487,-2.596,cop),(-1.835,-2.600,cop),(-1.655,-2.690,nick),(-1.548,-2.632,cop))):q=lathe('硬币',[(.0001,.0),(.0098,0),(.0102,.0004),(.0102,.0013),(.0096,.0016),(.0090,.0012),(.0001,.0012)],m,32);q.location=(x,y,TZ+.0001+(.0016 if i==1 else 0));q.rotation_euler=(0,.05 if i==1 else 0,i)
for i in(1,):
    vs=[];n_=14;a=rnd.random()*6;x,y=((-1.712,-2.618),(-1.520,-2.520),(-1.93,-2.60),(-1.40,-2.545))[i]
    for j in range(n_+1):
        for k in range(n_+1):p,q=j/n_*2-1,k/n_*2-1;w=.35+.65*abs(p)**1.5 if i%2 else 1;vs.append(V((p*.020,q*.013*w,.001+.0055*abs(noise.noise(V((p*2.3+i*7,q*2.6,i))))+.003*p*p)))
    o=meshobj('糖纸',vs,[(j*(n_+1)+k,j*(n_+1)+k+1,(j+1)*(n_+1)+k+1,(j+1)*(n_+1)+k) for j in range(n_) for k in range(n_)],pbr('糖纸%d'%i,((.5,.08,.05),(.55,.42,.12),(.10,.25,.20),(.5,.48,.45))[i],.22,.7),False);o.location=(x,y,TZ);o.rotation_euler.z=a
wire('充电线',[(-1.86,-2.90,TZ+.012),(-1.87,-2.84,TZ+.003),(-1.85,-2.768,TZ+.0022),(-1.76,-2.756,TZ+.0022),(-1.70,-2.745,TZ+.0022),(-1.662,-2.715,TZ+.0022),(-1.682,-2.670,TZ+.0024),(-1.722,-2.668,TZ+.0050),(-1.718,-2.735,TZ+.0048),(-1.66,-2.765,TZ+.0022),(-1.60,-2.735,TZ+.0022),(-1.545,-2.80,TZ+.0022),(-1.50,-2.95,TZ+.0022),(-1.58,-3.10,TZ+.0022),(-1.75,-3.32,TZ-.05),(-1.80,-3.42,.3)],.0017,pbr('线皮',(.50,.49,.45),.5))
crumb=pbr('碎屑',(.35,.12,.04),.8);vs=[];fs=[]
for i in range(260):
    x,y=rnd.gauss(-1.80,.11),rnd.gauss(-2.60,.09);q=rnd.uniform(.0003,.0011);k=len(vs)
    if (V((x,y,0))-TC).length<TR-.01:vs+=[V((x,y,TZ+q*.6))+V(d)*q for d in((1,0,0),(-1,.3,0),(0,1,0),(0,-1,.2),(0,0,.8),(0,0,-.6))];fs+=[(k+a,k+c,k+e) for a,c,e in((0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5))]
meshobj('碎屑',vs,fs,crumb,False)

brass=O['灯颈'].data.materials[0];CK=O.new('小钟',None);C_.link(CK);CR=.047;CK.matrix_world=Matrix.Translation((-1.985,-2.765,TZ+CR+.010))@Matrix.Rotation(math.radians(180+16),4,'Z')@Matrix.Rotation(math.radians(90-9),4,'X')
lathe('钟壳',[(.0001,-.026),(CR*.86,-.026),(CR,-.018),(CR,.004),(CR*.985,.0065),(CR*.93,.0068),(CR*.90,.0035),(CR*.90,.0)],brass,192,CK)
lathe('钟盘',[(.0001,.0004),(CR*.91,.0004)],pbr('钟盘',(.62,.57,.46),.55),64,CK);blk=pbr('钟黑',(.01,.01,.012),.35)
def bar(w,a,b,z,m,ang,p=CK):
    o=meshobj('针',[(-w/2,a,z),(w/2,a,z),(w/2*.6,b,z),(-w/2*.6,b,z),(-w/2,a,z-.0004),(w/2,a,z-.0004),(w/2*.6,b,z-.0004),(-w/2*.6,b,z-.0004)],[(0,1,2,3),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],m,False,p);o.rotation_mode='XYZ';o.rotation_euler.z=-ang;return o
for i in range(60):bar(.0014 if i%5==0 else .0005,CR*(.76 if i%5==0 else .82),CR*.87,.0008,blk,i*math.pi/30)
for h_,s in((0,'12'),(3,'3'),(6,'6'),(9,'9')):a=h_*math.pi/6;txt(s,.0115,blk,CK,CR*.60*math.sin(a),CR*.60*math.cos(a)-.0042,.0008,f='NotoSerifSC-Bold.otf')
mi=lambda f:(33+(f-CUT)/1800)*math.pi/30
hh=bar(.0030,-.005,CR*.50,.0022,blk,mi(CUT)/12);mh=bar(.0021,-.007,CR*.76,.0030,blk,0);sh=bar(.0007,-.012,CR*.80,.0038,pbr('秒针',(.35,.02,.015),.4),0)
bake(mh,N,lambda f:(0,0,-mi(f)),('rotation_euler',),every=30)
def sec(f):s=math.floor((f+17)/30);x=(f+17)%30;return (s-1+min(1,x/2)+(.16*math.exp(-x/2.2)*math.cos(x*1.7) if x>1 else 0))*math.pi/30
bake(sh,N,lambda f:(0,0,-sec(f)),('rotation_euler',));lathe('针轴',[(.0022,.001),(.0022,.0042),(.0001,.0044)],brass,24,CK)
g_=lathe('钟玻璃',[(CR*.90,.0052),(CR*.6,.0070),(CR*.3,.0080),(.0001,.0083)],pbr('钟玻璃',(1,1,1),.02,tr=1,ior=1.02,coat=.35),64,CK);g_.visible_shadow=False
for sx in(-1,1):o=lathe('钟脚',[(.0001,0),(.006,0),(.005,.004),(.0035,.010),(.004,.022),(.0001,.022)],brass,24);o.location=CK.matrix_world.translation+V((sx*.026,.006,-CR-.010))

BP=V((-1.893,-2.655,TZ));BY=math.radians(180+14);LEAN=math.radians(72)
def old_phone():
    """render script"""
    mp=O['blackphone_root'];mp.rotation_mode='XYZ';mb=O['blackphone_body'];lo=-.032
    for q in O['pr_mini_phone.001'].children_recursive:q.hide_render=True
    mp.matrix_world=Matrix.Translation(BP)@Matrix.Rotation(BY,4,'Z')@Matrix.Rotation(LEAN,4,'X')@Matrix.Translation((0,-lo,0));vl.update()
    mp.location.z-=min((mb.matrix_world@v.co).z for v in mb.data.vertices)-TZ;vl.update()
    for m in D.materials:
        for n in (m.node_tree.nodes if m.node_tree and m.name.startswith('blackphone') else ()):
            if n.type=='TEX_IMAGE' and n.image and n.image.name.startswith(('BP_','blackphone_LCD')):n.image=D.images['BP_idle_033']
    for f,v in((0,0.),(N-60,0.),(N-30,.55),(N-12,.62),(N+1,.55)):mp['lcd']=v;mp.keyframe_insert('["lcd"]',frame=f)
    return mp,-.0126,.0126,.0086,.0264,.0106,lo
mp,x0,x1,y0,y1,zt,lo=old_phone()
back=mp.matrix_world@V((0,.0125,0));bn=V((math.sin(BY),-math.cos(BY),0));bn=-bn if bn.y>0 else bn
on(rbox('小木盒',.052,.030,.044,.003,BOX),back.x+bn.x*.0165,back.y+bn.y*.0165,TZ+.022,194)
print('打 黑手机',lo,x0,x1,y0,y1,zt)
sm_=D.materials.new('屏里的雪');nt=sm_.node_tree;ns,lk=nt.nodes,nt.links;ns.clear();b=ns.new('ShaderNodeEmission');ad_=ns.new('ShaderNodeAddShader');tp_=ns.new('ShaderNodeBsdfTransparent');ou_=ns.new('ShaderNodeOutputMaterial');lk.new(b.outputs[0],ad_.inputs[0]);lk.new(tp_.outputs[0],ad_.inputs[1]);lk.new(ad_.outputs[0],ou_.inputs[0])
uv=ns.new('ShaderNodeTexCoord');sp=ns.new('ShaderNodeSeparateXYZ');lk.new(uv.outputs['Generated'],sp.inputs[0])
def mth(op,a,b_=None,c=None):
    n=ns.new('ShaderNodeMath');n.operation=op
    for i,x in enumerate((a,b_,c)):
        if x is None:continue
        if hasattr(x,'node'):lk.new(x,n.inputs[i])
        else:n.inputs[i].default_value=x
    return n.outputs[0]
gx,gy=sp.outputs[0],sp.outputs[1];tot=None
for sc,rad,spd,sway,br in((4.,.13,.40,.05,1.3),(7.,.12,.26,-.04,.7),(12.,.13,.17,.02,.35)):
    mv=ns.new('ShaderNodeCombineXYZ');val=ns.new('ShaderNodeValue');v=val.outputs[0]
    for f in(0,N+1):v.default_value=f/30;v.keyframe_insert('default_value',frame=f)
    lk.new(mth('ADD',mth('MULTIPLY',gx,sc*1.0),mth('MULTIPLY',v,sway*sc)),mv.inputs[0]);lk.new(mth('ADD',mth('MULTIPLY',gy,sc*1.05),mth('MULTIPLY',v,spd*sc)),mv.inputs[1]);mv.inputs[2].default_value=sc
    vo=ns.new('ShaderNodeTexVoronoi');vo.voronoi_dimensions='2D';vo.inputs['Scale'].default_value=1;lk.new(mv.outputs[0],vo.inputs['Vector']);mr_=ns.new('ShaderNodeMapRange');mr_.interpolation_type='SMOOTHSTEP';lk.new(vo.outputs['Distance'],mr_.inputs[0]);mr_.inputs[1].default_value=rad;mr_.inputs[2].default_value=rad*.35;mr_.inputs[3].default_value=0;mr_.inputs[4].default_value=br
    tot=mr_.outputs[0] if tot is None else mth('ADD',tot,mr_.outputs[0])
lin(nt)

fx=mth('ADD',gx,mth('MULTIPLY',gy,.10));bars=mth('MULTIPLY',mth('GREATER_THAN',mth('ABSOLUTE',mth('SUBTRACT',fx,.60)),.028),mth('GREATER_THAN',mth('ABSOLUTE',mth('SUBTRACT',gy,.30)),.022));edge=mth('MULTIPLY',mth('GREATER_THAN',fx,.12),mth('LESS_THAN',gy,.95))
glow=mth('MULTIPLY',mth('MULTIPLY',bars,edge),mth('ADD',mth('ADD',.16,mth('MULTIPLY',mth('SUBTRACT',1.,gy),.12)),tot))
b.inputs['Color'].default_value=(.50,.68,1.,1);fd=ns.new('ShaderNodeValue');lk.new(mth('MULTIPLY',glow,fd.outputs[0]),b.inputs['Strength'])
for f,v in((0,.055),(N-60,.055),(N-30,.022),(N+1,.022)):fd.outputs[0].default_value=v;fd.outputs[0].keyframe_insert('default_value',frame=f)
cx_,cy_=(x0+x1)/2,(y0+y1)/2;hx,hy=(x1-x0)/2,(y1-y0)/2
nv=8;P=[(cx_+hx*(2*i/nv-1),cy_+hy*(2*j/nv-1),zt+.0002) for j in range(nv+1) for i in range(nv+1)];sc_=meshobj('黑手机屏',P,[(j*(nv+1)+i,j*(nv+1)+i+1,(j+1)*(nv+1)+i+1,(j+1)*(nv+1)+i) for j in range(nv) for i in range(nv)],sm_,False);sc_.matrix_world=mp.matrix_world.copy();sc_.visible_shadow=False

def at(T_,th,phi,r):th,phi=math.radians(th),math.radians(phi);return tuple(V(T_)+V((math.sin(th)*math.cos(phi),math.cos(th)*math.cos(phi),math.sin(phi)))*r)
LEDP=onp=PM@PM.inverted()@(cc+ax*LX+ay*LY);vl.update();WATP=GP+V((0,0,ZW));BLKP=mp.matrix_world@V((cx_,(y0+lo)/2+.006,zt))
print('打 点',[tuple(round(x,3) for x in p) for p in(LEDP,WATP,BLKP)])
K=[
(0,LEDP+V((-.017,.004,.012)),29,17,.54,75),
(50,LEDP+V((-.025,.002,.018)),27.5,16,.63,75),
(130,(-1.572,-2.745,.690),23.5,14.5,.955,75),
(195,(-1.590,-2.750,.688),19,14.5,1.035,75),
(300,(-1.598,-2.752,.686),13,14.8,1.045,75),
(BRAKE,(-1.606,-2.750,.684),7,15.2,1.0,75),
(CUT,(-1.608,-2.748,.683),3,15.6,.98,75),
(CUT+14,(-1.612,-2.747,.681),2.8,15.8,.975,75),
(CUT+82,PADP+V((-.004,.004,.010)),1.5,22,.80,98),
(CUT+112,PADP+V((-.007,.004,.011)),1.,21.5,.775,100)]
P_=[(k[0],at(*k[1:5])) for k in K];L_=[(k[0],tuple(k[1])) for k in K];Z_=[(k[0],k[5]) for k in K];F0=CUT+112;TA=V(K[-1][1]);PA=V(P_[-1][1]);TB=V((-1.924,-2.668,.6425));PB=V(at(TB,1.5,8.5,.60))
vel=lambda t:(.25+.75*sm(t,0,.24))*(1-.78*sm(t,.60,1.));acc=[0.]
for i in range(1,87):acc.append(acc[-1]+vel(i/86))
for i in range(6,86,8):
    e=acc[i]/acc[-1];f=F0+i*(N+1-F0)/86;P_.append((f,tuple(PA.lerp(PB,e))));L_.append((f,tuple(TA.lerp(TB,e))));Z_.append((f,100-5*e))
P_.append((N+1.01,tuple(PB)));L_.append((N+1.01,tuple(TB)));Z_.append((N+1.01,95))
cam=camera(N,P_,L_,lens=Z_,fstop=5.6,shake=.22,clip=(.02,80))
T.shake_camera(cam,BRAKE,.0016,12);T.shake_camera(cam,DOOR[0],.0006,6)

PT.sway(PT.cord_for('pr_desk_phone',TC,TR,TZ),[(BRAKE,1.),(DOOR[0],.4),(DOOR[1],.35)],N)
for m in D.materials:
    if m.name.startswith(('ext_snowflake','雪片')):m.cycles.emission_sampling='NONE'
O['羊毛地毯'].hide_render=O['羊毛地毯'].hide_viewport=True

vl.update();PV=O.new('转台',None);C_.link(PV);PV.matrix_world=Matrix.Translation((-1.64,-2.45,0))@Matrix.Rotation(math.radians(-98.6),4,'Z')@Matrix.Translation((-TC.x,-TC.y,0));vl.update()
for o in [q for q in D.objects if (q not in HAD or q in(tb,ph,PAD,mp)) and q.parent is None and q!=PV and q.name in vl.objects]:o.parent=PV;o.matrix_parent_inverse=Matrix()
vl.update();LEDP,WATP,BLKP,PADP=[PV.matrix_world@q for q in(LEDP,WATP,BLKP,PADP)];DOTP=V(TABL.world(PAD,TABL.dot_uv(PAD,0,220),220))

fl=pbr('雪片',(.8,.85,.95),.8,0,(.6,.7,1),.35);fl.cycles.emission_sampling='NONE'
for j in range(3):
    vs=[];fs=[]
    for i in range(1200):
        p=V((rnd.uniform(-9,-4.95),rnd.uniform(-4,3),rnd.uniform(-1,27)));r=rnd.uniform(.006,.016);k=len(vs);vs+=[p+V(d)*r for d in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))];fs+=[(k+a,k+c,k+e) for a,c,e in((0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5))]
    o=meshobj('雪%d'%j,vs,fs,fl);o.keyframe_insert('location',frame=0);o.location=(rnd.uniform(-.5,.5),rnd.uniform(1,3),-(18+3*j));o.keyframe_insert('location',frame=N+1);lin(o)
q=O['窗帘_南窗_北幅'];q.matrix_world=Matrix.Translation((0,-.46,0))@Matrix.Diagonal((1,.42,1,1))@Matrix.Translation((0,.46,0))@q.matrix_world;vl.update()
for j,n in enumerate(('窗帘_南窗_南幅','窗帘_南窗_北幅')):
    o=O[n];o.rotation_mode='XYZ';r0=o.rotation_euler.copy();bake(o,N,lambda f:(r0.x+.006*math.sin(f*.043+j*2),r0.y+.008*math.sin(f*.031+j),r0.z),('rotation_euler',),every=6)
look.wear(1.0,skip=('雪','液晶','免提灯','blackphone'))
look.camera(cam,focus=[(0,LEDP),(90,LEDP),(150,DOTP),(290,DOTP),(330,PADP),(BRAKE+4,PADP),(BRAKE+18,WATP),(BRAKE+44,WATP),(DOOR[0]-3,LEDP),(CUT+6,LEDP),(CUT+46,PADP),(CUT+118,PADP),(CUT+150,BLKP),(N,BLKP)],depth=.08,frames=(1,N))
s09.subs('09-07',cam)
