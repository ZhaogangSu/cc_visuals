"""render script"""
import os,sys; R_=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..')); sys.path.insert(0,os.path.join(R_,'lib'))
import bpy,math,random
import numpy as np
from mathutils import Vector as V, Matrix, Quaternion, noise
import s05 as S, room05 as R, text3d as T, look, hero, m05_city as C, m05_bridge as B
N=S.begin('05-03');sc=bpy.context.scene;D=bpy.data;pi=math.pi;rnd=random.Random(503)
sm=lambda a,b,x:(lambda u:u*u*(3-2*u))(min(1,max(0,(x-a)/(b-a))))
def cv(K,t):return S._cr([(a,V((b,0,0)) if not hasattr(b,'__len__') else V(b)) for a,b in K],t)
def c1(K,t):return cv(K,t).x
T0=1.2;F0=S.f(T0);SC=.01;TS=12.8
WZ=C.WZ

R.setup(near=(.33,-2.38,.56),props=False,lamps=.05,sconce=.03,window=.22)
R.key(at=(1.25,-2.72,1.12),to=(.33,-2.38,.56),e=2.2,size=(.14,.14))
scr=D.objects['tablet_screen'];im=D.images.load(C.DATA+'/m05_map.png',check_existing=True);scr.data.materials[0].node_tree.nodes['SCREEN'].image=im;scr['screen_power']=.5
look.wear(.6,skip=('phone_','CH_','LOOK'));look.haze(.0035,box=((-5,-3.6,0),(4.5,3.4,2.9)))
ROOM=[o for o in sc.objects]
bpy.context.view_layer.update()
K=.2619420/C.MAP[2];Mroom=scr.matrix_world@Matrix.Translation((0,0,.0004))@Matrix.Scale(K,4)@Matrix.Translation((-C.MAP[0],-C.MAP[1],-WZ));Mfar=Matrix.Scale(SC,4);Mri=Mroom.inverted()
root=D.objects.new('CITY',None);sc.collection.objects.link(root);root.matrix_world=Mfar;bpy.context.view_layer.update()

M=C.build(root,t0=T0+.12,c=(850.,0.),power=.5,fs=S.f(5.2))
L=1500;XB=L/2
BR=D.objects.new('BR_rise',None);sc.collection.objects.link(BR);BR.parent=root;BR.location=(0,0,WZ)
br=B.build('BRIDGE',length=L,near=(-190,640),base=False,lamp=.20,wash=.16,beacon=.35,car=.16);br.parent=BR;br.location=(0,0,-WZ)
for t,z in((0,.0015),(T0+.35,.0015),(T0+.82,1.10),(T0+1.05,.975),(T0+1.3,1.)):BR.scale=(1,1,z);BR.keyframe_insert('scale',index=2,frame=S.f(t))
def zd(x):
    """render script"""
    a=abs(x)-XB
    return 0. if a<=0 else (C.LZ+.9)*(lambda u:u*u*(3-2*u))(min(1,a/560))
q=C.Q()
for s in(1,-1):
    X=[XB+560*i/28 for i in range(29)]
    for a,b in zip(X,X[1:]):
        za,zb=zd(a)-.02,zd(b)-.02
        for y0,y1 in((6.4,24.2),(-24.2,-6.4)):
            v=[(s*a,y0,za),(s*b,y0,zb),(s*b,y1,zb),(s*a,y1,za)]
            if s<0:v=v[::-1]
            q.add(v,[(0,1,2,3)],[[(a,-.8),(b,-.8),(b,.8),(a,.8)]],0)
            for y in(y0,y1):q.bar((s*a,y,za+.35),(s*b,y,zb+.35),.45,1.5,m=1)
        if (int((a-XB)/20))%3==0 and za>-30:
            for y in(-15,15):q.box(s*a,y,C.LZ-1,2,12,za-C.LZ,0,1)
o=C.obj('ramps',q.mesh('ramps',[M['road'],M['tank']]),BR);o.location=(0,0,-WZ)

VK=[(0,42),(4.6,46),(6.8,68),(8.8,82),(10.8,92),(12.6,108),(13.4,96),(14.6,62),(16.2,56)]
DT=1/240;xs=[905.]
for i in range(int(17/DT)):xs.append(xs[-1]-c1(VK,i*DT)*DT)
def HX(t):
    u=min(max(t,0)/DT,len(xs)-2);i=int(u);return xs[i]+(xs[i+1]-xs[i])*(u-i)
HY=B.HEARSE_Y
def HP(t):x=HX(t);return V((x,HY+.10*math.sin(t*1.3),zd(x)))
HM=D.objects.new('HEARSE_MOVE',None);sc.collection.objects.link(HM);HM.parent=root
FULL=os.environ.get('M05_LOD')!='1'
HH=hero.add('hearse',at=(0,0,0),rotz=90,parent=HM,lod=not FULL);SFX='' if FULL else '_LOD';hp=lambda k:HH.get(k) or HH[k+SFX]
HR=hp('HEARSE_ROOT')
for k,v in(('head',1.),('drl',1.),('tail',1.),('plate',1.),('salt',.35),('wet',.25),('dust',.35),('frost',.34),('tint',.18)):HR[k]=v
HR.update_tag();bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
for o in HH.values():
    if o.type!='LIGHT':continue
    e=o.evaluated_get(dg).data.energy;d=o.data
    if d.users>1:d=o.data=d.copy()
    if d.animation_data:d.animation_data_clear()
    d.energy=e*SC*SC*(.10 if 'beam' in o.name or 'glow' in o.name else .3)
    if d.type!='AREA':d.shadow_soft_size*=SC
body=hp('HEARSE_BODY');b0=body.location.copy()
for f in range(0,N+2):
    t=(f-1)/30;p=HP(t);x=p.x;HM.location=p;HM.rotation_euler=(0,-math.atan((zd(x+2)-zd(x-2))/4),.0022*math.sin(t*1.3+1.2));HM.keyframe_insert('location',frame=f);HM.keyframe_insert('rotation_euler',frame=f)
    body.location=b0+V((0,0,.010*math.sin(t*13.1)+.006*math.sin(t*21.7+1)));body.rotation_euler=(.0030*math.sin(t*9.7),.0035*math.sin(t*7.3+2),0);body.keyframe_insert('location',frame=f);body.keyframe_insert('rotation_euler',frame=f)
    for w in('FL','FR','RL','RR'):o=hp('WHEEL_'+w);o.rotation_euler.x=-(905.-HX(t))/.3815;o.keyframe_insert('rotation_euler',index=0,frame=f)
for o in(HM,body,*(hp('WHEEL_'+w) for w in('FL','FR','RL','RR'))):T._interp(o,'LINEAR')

s=C.N('cabin',root);n=s.noise(18,3);m_cab=s.out(s.bsdf(s.mix(n,(.10,.10,.105),(.055,.055,.06)),.62,0.,s.bump(n,.01,.4)),False)
q=C.Q();q.box(-1.02,0,.74,.52,1.44,.24);q.box(-.86,0,.93,.24,1.38,.07);q.box(-.52,0,.52,.62,.26,.26)
for y in(-.38,.38):q.box(.18,y,.50,.56,.52,.20);q.bar((.42,y,.62),(.62,y,1.24),.50,.14);q.bar((.62,y,1.27),(.67,y,1.44),.26,.10)
for k in range(18):
    a,b=2*pi*k/18,2*pi*(k+1)/18;f=lambda w:(-.60+.07*math.sin(w),.38+.185*math.cos(w),.98+.175*math.sin(w));q.bar(f(a),f(b),.03)
o=C.obj('cabin',q.mesh('cabin',[m_cab]),HM)

BLUE=(.035,.22,1.)
def em(name,col,st,halo=False):
    s=C.N(name,root);e=s.n('Emission');e.inputs[0].default_value=(*col,1);e.inputs[1].default_value=st
    if halo:
        w=s.n('LayerWeight');w.inputs[0].default_value=.5;f=s.f('POWER',s.f('SUBTRACT',1.,w.outputs['Facing']),3.);s.lk(s.mul(f,st),e.inputs[1]);a=s.n('AddShader');s.t.links.new(e.outputs[0],a.inputs[0]);s.t.links.new(s.n('BsdfTransparent').outputs[0],a.inputs[1]);return s.out(a.outputs[0],False)
    return s.out(e.outputs[0],False)
import bmesh
def sphere(name,mat):
    b=bmesh.new();bmesh.ops.create_uvsphere(b,u_segments=40,v_segments=20,radius=1.);m=D.meshes.new(name);b.to_mesh(m);b.free();m.materials.append(mat);m.polygons.foreach_set('use_smooth',[True]*len(m.polygons));return C.obj(name,m,root)
dot=sphere('dot',em('dot',(.03,.22,1.),1.15));halo=sphere('dothalo',em('dothalo',(.03,.20,1.),.22,True))
v=[];f=[]
for r in(.0,1.30):
    for i in range(64):v.append((r*math.cos(2*pi*i/64),r*math.sin(2*pi*i/64),0))
ring=C.obj('dotring',C.npmesh('dotring',v[64:],list(range(64)),[0],em('dotring',(.9,.94,1.),.55)),root)
for o in(halo,ring):o.visible_shadow=False
RK=[(0,math.log(78)),(1.0,math.log(74)),(1.9,math.log(34)),(3.0,math.log(11)),(4.2,math.log(3.4)),(5.4,math.log(.95)),(6.6,math.log(.20)),(7.6,math.log(.045)),(16.2,math.log(.045))]
def li(name,kind,par,at=(0,0,0),to=None,**k):
    d=D.lights.new(name,kind);d.color=BLUE;o=D.objects.new(name,d);sc.collection.objects.link(o);o.parent=par;o.location=at
    if to:o.rotation_euler=(V(to)-V(at)).to_track_quat('-Z','Y').to_euler()
    for a,v in k.items():setattr(d,a,v)
    o.visible_camera=False;return o
PH=V((-.55,-.02,.86))
bl=li('蓝点光','POINT',root,shadow_soft_size=.3*SC)
E0=SC*SC
ins=li('蓝_车厢','POINT',HM,PH+V((-.05,0,.22)),shadow_soft_size=.05*SC)
ws=li('蓝_风挡外','AREA',HM,(-1.62,0,1.22),(-3.6,0,.0),shape='RECTANGLE',size=1.25,size_y=.42,spread=2.6)
sl=li('蓝_左窗','AREA',HM,(-.35,-.93,1.22),(-.9,-3.2,0),shape='RECTANGLE',size=.8,size_y=.32,spread=2.4);sr=li('蓝_右窗','AREA',HM,(-.35,.93,1.22),(-.9,3.2,0),shape='RECTANGLE',size=.8,size_y=.32,spread=2.4)
for o in(ws,sl,sr):o.visible_glossy=False
for f in range(0,N+2):
    t=(f-1)/30;r=math.exp(c1(RK,t));h=HP(t);k=sm(4.6,6.6,t);up=sm(T0+.1,T0+1.2,t);r*=1+.10*math.sin(t*5.2)*(1-sm(1.2,2.4,t))
    top=V((h.x-.3,h.y,(WZ+16)*(1-up)+(h.z+2.3+r*.8)*up));p=top.lerp(h+PH,k);dot.location=p;zf=.10+.90*sm(T0+.1,T0+1.2,t);dot.scale=(r,r,r*zf);g=2.4*(1-.35*k);hr=max(r*g,.0001)*(1-sm(6.2,7.2,t))+1e-5;halo.location=p;halo.scale=(hr,hr,hr*zf)
    rr=r*(1-sm(1.5,2.6,t)*.4)+1e-5;ring.location=p-V((0,0,r*zf*.6));ring.scale=(rr,rr,rr);bl.location=p+V((0,0,.2));bl.data.energy=E0*(900*r*r+260)*up*(1-sm(5.6,6.9,t)) if t<7 else 0
    for o in(dot,halo,ring):o.keyframe_insert('location',frame=f);o.keyframe_insert('scale',frame=f)
    bl.keyframe_insert('location',frame=f);bl.data.keyframe_insert('energy',frame=f)
    g=sm(5.2,7.2,t)*(1+.05*math.sin(t*3.1))
    for o,e in((ins,26),(ws,46),(sl,13),(sr,13)):o.data.energy=E0*e*g;o.data.keyframe_insert('energy',frame=f)
for o in(dot,halo,ring,bl):T._interp(o,'LINEAR')

q=C.Q();q.bar(PH+V((.02,0,-.06)),PH+V((-.03,0,.09)),.085,.012);C.obj('phone',q.mesh('phone',[em('phone',(.10,.36,1.),7.)]),HM)

room_cam=(V((.33,-1.2,1.05)),V((.33,-2.38,.56)));P0=Mri@room_cam[0];W0=Mri@room_cam[1];a0=P0-W0;d0=a0.length;el0=math.degrees(math.asin(a0.z/d0));az0=math.degrees(math.atan2(a0.y,a0.x))
print('## 起机位(城市坐标)',P0[:],W0[:],'d',d0,'el',el0,'az',az0)
KD=[(0,math.log(d0)),(.35,math.log(d0*.93)),(T0,math.log(3150)),(2.0,math.log(1250)),(2.9,math.log(470)),(3.9,math.log(165)),(5.0,math.log(52)),(6.2,math.log(18)),(7.4,math.log(9.6)),(9.0,math.log(6.6)),(10.9,math.log(6.1)),(11.8,math.log(7.4)),(TS,math.log(6.4)),(16.2,math.log(6.4))]
KE=[(0,el0),(.35,el0+4),(T0,82),(2.0,60),(2.9,38),(3.9,23),(5.0,13),(6.2,8.5),(7.4,7.5),(9.0,8.5),(10.9,8),(11.8,8),(TS,9.5),(16.2,9.5)]
KA=[(0,az0),(.35,az0),(T0,80),(2.0,62),(2.9,40),(3.9,20),(5.0,8),(6.2,3),(7.3,-8),(8.7,-112),(9.6,-128),(10.9,-136),(12.3,-7),(TS,-2),(16.2,-2)]
KL=[(0,40),(T0,27),(2.6,24),(5.0,25),(7.4,30),(9.0,33),(10.9,33),(12.2,27),(TS,26),(14.0,29),(16.2,31)]
KO=[(0,(0,0,0)),(2.6,(-60,0,0)),(3.9,(-34,0,2)),(5.0,(-14,0,2.)),(6.2,(-6,0,1.6)),(7.4,(-2.,0,1.15)),(8.7,(-1.35,0,1.02)),(10.9,(-1.35,0,1.02)),(12.0,(-3.6,0,1.5)),(TS,(-5.0,0,1.9)),(16.2,(-5.,0,1.9))]
def orb(t):
    k=sm(.25,2.1,t);W=W0.lerp(HP(t),k)+cv(KO,t);d=math.exp(c1(KD,t));e=math.radians(c1(KE,t));a=math.radians(c1(KA,t));p=W+V((math.cos(e)*math.cos(a),math.cos(e)*math.sin(a),math.sin(e)))*d
    if t>5.6:w=sm(5.6,6.6,t);y=min(21.8,max(8.3,p.y));p.y+=(y-p.y)*w
    return p,W
pS,wS=orb(TS);vS=(orb(TS)[0]-orb(TS-.05)[0])/.05
def cam_at(t):
    if t<=TS:return orb(t)
    u=t-TS;x=pS.x+vS.x*.235*(1-math.exp(-u/.235)*(1+0*u))+.9*math.exp(-u*3.0)*math.sin(u*7.5)*sm(0,.25,u)-.35*sm(1.2,3.4,u);p=V((x,pS.y+vS.y*.2*(1-math.exp(-u/.2))-.0*u,pS.z+(.35*sm(.2,3.2,u))))
    h=HP(t);far=V((x-60,HY-1.2,8.2));k=sm(0.05,1.5,u);w=(h+V((-5,0,1.9))).lerp(far,k);w.z-=1.7*math.exp(-u*4.2)*math.sin(u*9)*0.5;return p,w
cd=D.cameras.new('CAM');cam=D.objects.new('CAM',cd);sc.collection.objects.link(cam);sc.camera=cam;cam.rotation_mode='QUATERNION';cd.clip_start=.004;cd.clip_end=900;cd.sensor_width=36;cd.dof.use_dof=True;cd.dof.aperture_blades=0;cd.dof.aperture_ratio=1.25
BK=[(0,.020),(T0,.020),(2.0,.040),(3.4,.055),(5.4,.050),(7.4,.045),(9.,.040),(10.9,.040),(TS,.050),(16.2,.050)]
last=None;CAMP={}
def key(fr,t,far):
    global last
    p,w=cam_at(t);d=(p-w).length;tr=lambda k,s:noise.noise(V((t*s+k*17.3,k*3.1,3.7)));kk=sm(0,.4,t)*(.55 if t<6.5 else 1.)
    p=p+V((tr(1,.6),tr(2,.7),tr(3,.6)))*min(d,40)*.006*kk+V((tr(4,2.6),tr(5,2.9),tr(6,3.3)))*min(d,14)*.0022*kk;w=w+V((tr(7,.6),tr(8,.5),tr(9,.7)))*d*.007*kk
    m=Mfar if far else Mroom;P,W=m@p,m@w;qn=(W-P).to_track_quat('-Z','Y');bank=math.radians(-6.0*math.exp(-((t-2.3)/.9)**2)+5*math.exp(-((t-8.0)/.55)**2)-6*math.exp(-((t-11.6)/.45)**2)+tr(11,.5)*.5*kk);qn=qn@Quaternion((0,0,1),bank)
    if last and last.dot(qn)<0:qn.negate()
    last=qn.copy();cam.location=P;cam.rotation_quaternion=qn;cd.lens=c1(KL,t);h=HP(t)+V((-1.2,0,1.0))
    fo=(p-w).length if t<4.6 else None;fz=max(.5,(qn.inverted()@((h-p).normalized())).z*-1*(h-p).length) if fo is None else fo
    if fo is None:fz=fz*sm(4.6,5.6,t)+(p-w).length*(1-sm(4.6,5.6,t))
    ms=m.to_scale().x;bk=c1(BK,t);ref=fz if t<TS else min(fz,(cam_at(TS)[0]-HP(TS)).length*1.0+4*(t-TS));A=bk*ref*ms
    if t>TS+1.2:fz=fz+(150-fz)*sm(TS+1.2,TS+2.6,t)
    cd.dof.focus_distance=fz*ms;cd.dof.aperture_fstop=max(.0005,cd.lens*1e-3/A)
    for a in('location','rotation_quaternion'):cam.keyframe_insert(a,frame=fr)
    cd.keyframe_insert('lens',frame=fr);cd.dof.keyframe_insert('focus_distance',frame=fr);cd.dof.keyframe_insert('aperture_fstop',frame=fr);CAMP[fr]=(p.copy(),h)
for f in range(0,F0+1):key(f,max(0,(f-1)/30),False)
key(F0+.49,(F0-1+.49)/30,False);last=None;key(F0+.51,(F0-1+.51)/30,True)
for f in range(F0+1,N+2):key(f,(f-1)/30,True)
T._interp(cam,'LINEAR');T._interp(cd,'LINEAR')
for fr,m in((0,Mroom),(F0+.5,Mfar)):
    l,qn,s_=m.decompose();root.rotation_mode='QUATERNION';root.location=l;root.rotation_quaternion=qn;root.scale=s_
    for a in('location','rotation_quaternion','scale'):root.keyframe_insert(a,frame=fr)
T._interp(root,'CONSTANT')

cars=B.traffic(br,(1,N+1),seed=5,density=.80,lights=10,speed=dict(W=(31.,0,25.),E=(31.,28.,25.)))
B.fit_lights(br,SC);rm=0
for c in cars:
    fc=next(q for q in B._curves(c) if q.data_path=='location');bad=False
    for f in range(S.f(3.6),N+1):
        p,h=CAMP[f];x=fc.evaluate(f)
        if abs(p.z)<9 and abs(c.location.y-p.y)<2.6 and abs(x-p.x)<(14 if c['kind']=='semi' else 8):bad=True;break
        if TS-.2<(f-1)/30 and c['lane'][0]=='W' and -70<x-p.x<6:bad=True;break
        if 8.4<(f-1)/30<11.2 and c['lane']=='W0' and -14<x-h.x<14:bad=True;break
    if bad:
        for o in c.children_recursive:D.objects.remove(o)
        D.objects.remove(c);rm+=1
print('## 车',len(cars),'拿掉',rm)

r=np.random.default_rng(9);n=9000;P=np.c_[r.uniform(-260,760,n),r.normal(6,26,n),r.uniform(-20,46,n)];sz=r.uniform(.020,.050,n)*r.choice([.8,1.,1.5],n);o6=np.array([(1,0,0),(0,1,0),(-1,0,0),(0,-1,0),(0,0,1),(0,0,-1)]);fc=np.array([(0,1,4),(1,2,4),(2,3,4),(3,0,4),(1,0,5),(2,1,5),(3,2,5),(0,3,5)])
s=C.N('flake',root);mf=s.out(s.bsdf((.80,.82,.86),.6),False);sn=C.obj('snowfall',C.npmesh('snowfall',(P[:,None]+o6[None]*sz[:,None,None]).reshape(-1,3),(fc[None]+np.arange(n)[:,None,None]*6).reshape(-1),np.arange(n*8)*3,mf),root)
for t,z,x in((0,9.,0.),(16.1,-9.,-3.)):sn.location=(x,z*.25,z);sn.keyframe_insert('location',frame=S.f(t))
T._interp(sn,'LINEAR')

def lamp(name,at,to,e,size,col):
    d=D.lights.new(name,'AREA');d.shape='DISK';d.size=size;d.color=col;d.energy=e;o=D.objects.new(name,d);sc.collection.objects.link(o);o.location=V(at)*SC;o.rotation_euler=(V(to)-V(at)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;CITYL.append(o);return o
CITYL=[]
KEY=lamp('沙盘主灯',(-900,2100,760),(150,0,0),1500,1.6,(1.,.63,.32))
FIL=lamp('沙盘冷光',(1500,-2600,2600),(0,0,0),260,14,(.42,.60,1.))
w=sc.world;bg=next((n for n in w.node_tree.nodes if n.type=='BACKGROUND'),None)
if bg:
    st=bg.inputs['Strength'];s0=st.default_value;print('## world',s0,bg.inputs[0].default_value[:],bg.inputs[0].is_linked)
    for f,v in((1,s0),(F0,s0),(F0+1,s0*.05)):st.default_value=v;st.keyframe_insert('default_value',frame=f)

def swap(o,first):
    """render script"""
    fc=next((q for q in B._curves(o) if q.data_path=='hide_render'),None)
    if first:
        if o.hide_render and not fc:return
        o.hide_render=False if not fc else o.hide_render
        if not fc:o.keyframe_insert('hide_render',frame=1)
        o.hide_render=True;o.keyframe_insert('hide_render',frame=F0+1);return
    v=bool(round(fc.evaluate(F0+1))) if fc else o.hide_render
    if fc:
        for k in fc.keyframe_points:
            if k.co.x<=F0:k.co.y=1
    o.hide_render=True;o.keyframe_insert('hide_render',frame=1);o.hide_render=v;o.keyframe_insert('hide_render',frame=F0+1)
for o in ROOM:
    if o.type in('MESH','LIGHT','CURVE','FONT','SURFACE','META','VOLUME','CURVES','EMPTY'):swap(o,True)
keep={dot,halo,ring}
for o in [*root.children_recursive,*CITYL]:
    if o not in keep and o.type!='EMPTY':swap(o,False)
print('## 三角（大约）',sum(len(o.data.loops)-2*len(o.data.polygons) for o in sc.objects if o.type=='MESH' and o not in ROOM and not o.name.endswith('_rise')),'物体',len(sc.objects))
sc.render.use_motion_blur=True;sc.render.motion_blur_shutter=.5
S.subs(cam)
