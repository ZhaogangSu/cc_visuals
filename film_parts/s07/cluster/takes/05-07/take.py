

import os,sys;HERE=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.abspath(os.path.join(HERE,'..','..','lib')),HERE]
import bpy,math,random
import numpy as np
from mathutils import Vector as V,Quaternion as Q,Matrix
import s05 as S,room05 as R,text3d as T,facade as F
S.begin('05-07');D=bpy.data;SC=bpy.context.scene;f=S.f;rnd=random.Random(507);link=F.link
R.setup(near=(-1.0,-2.5,.66),lamps=.05,window=.25)
def ease(u):u=max(0.,min(1.,u));return u*u*(3-2*u)
def rot2(a):a=math.radians(a);return V((math.cos(a),math.sin(a),0))
for n,v in(('窗帘_南窗_北幅',1),('窗帘_南窗_南幅',1),('窗帘_北窗_北幅',0),('窗帘_北窗_南幅',0)):D.objects[n].data.shape_keys.key_blocks['拉开'].value=v
o=D.objects['靠枕2'];o.location+=V((.62,.10,-.02));o.rotation_euler.z+=.35
S.hide('外墙石','pr_pen.001')

im=D.images.load(os.path.join(HERE,'..','..','hero','blackphone_screens','idle_2310.png'))
for m in D.materials:
    for n in(m.node_tree.nodes if m.node_tree else ()):
        if n.type=='TEX_IMAGE' and n.image and n.image.name.startswith(('BP_','blackphone_LCD')):im.colorspace_settings.name=n.image.colorspace_settings.name;n.image=im
BP=D.objects['blackphone_root'];LCD=[(0,.80),(1.2,.85),(2.6,1.0),(3.1,.95),(6.4,.62),(9,.5),(10.7,.55),(11.2,.85),(12.2,.6),(14.2,.6),(20,.6)]
for t,v in LCD:BP['lcd']=v;BP.keyframe_insert('["lcd"]',frame=f(t))

U,Rr=rot2(8),rot2(-82);C=V((-.99,-2.5,0));OP=C+U*.032+Rr*.002;PW,PH=.124,.150
arms=[D.objects['沙发扶手.001'],D.objects['沙发扶手滚边.001']];bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
def armz(x,y):
    z=0
    for a in arms:
        e=a.evaluated_get(dg);i=e.matrix_world.inverted();h,p,_,_=e.ray_cast(i@V((x,y,1)),(i.to_3x3()@V((0,0,-1))).normalized())
        if h:z=max(z,(e.matrix_world@p).z)
    return z
gx=np.array([(r,u) for r in np.linspace(-.075,.09,19) for u in np.linspace(-.078,.078,27)]);gz=np.array([armz(*(OP+Rr*r+U*u).xy) for r,u in gx]);ok=gz>.632
poly=lambda r,u:np.stack([np.ones_like(u),u,u**2,u**3,u**4,r,r*u,r*r,r**3],-1)
sc=lambda r,u:poly(np.asarray(r)/.08,np.asarray(u)/.08)
cf=np.linalg.lstsq(sc(gx[ok,0],gx[ok,1]),gz[ok],rcond=None)[0];res=gz[ok]-sc(gx[ok,0],gx[ok,1])@cf;LIFT=float(np.percentile(res,97));print('信纸贴合误差 %.2f~%.2f 毫米'%(res.min()*1e3,res.max()*1e3))
def pz(r,u):
    """render script"""
    z=sc(r,u)@cf+LIFT+.0002
    for u0,h in((.0250,.0011),(-.0250,.0006)):z=z+h*np.exp(-np.abs(u-u0)/.010)*(1 if u0>0 else np.clip((np.abs(r+.002)-.03)/.02,0,1))
    a=np.clip((r-.030)/.034,0,1)*np.clip((u-.036)/.040,0,1);z=z+.011*a**1.6
    b=np.clip((-r-.040)/.024,0,1)*np.clip((u-.048)/.030,0,1);z=z+.0035*b**1.5
    return z+.00022*np.sin(r*95+1.1)*np.sin(u*61+.4)*np.clip(np.hypot(r+.002,u+.032)/.03-1,0,1)
nx,ny=156,188;rr,uu=np.meshgrid(np.linspace(-PW/2,PW/2,nx+1),np.linspace(-PH/2,PH/2,ny+1),indexing='ij');zz=pz(rr,uu)
jr=.00012*np.sin(uu*900)*(np.abs(rr)>PW/2-1e-6);co=[tuple(OP+Rr*float(a+j)+U*float(b)+V((0,0,float(z)))) for a,j,b,z in zip(rr.ravel(),jr.ravel(),uu.ravel(),zz.ravel())]
id_=lambda i,j:i*(ny+1)+j
me=D.meshes.new('F07_信纸');me.from_pydata(co,[],[(id_(i,j),id_(i+1,j),id_(i+1,j+1),id_(i,j+1)) for i in range(nx) for j in range(ny)]);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
if me.polygons[0].normal.z<0:me.flip_normals()
uv=me.uv_layers.new(name='mm').data;lv=np.empty(len(me.loops),int);me.loops.foreach_get('vertex_index',lv);uv.foreach_set('uv',np.stack([rr.ravel()[lv]*10,uu.ravel()[lv]*10],1).ravel().astype('f4'))
paper=link(D.objects.new('F07_信纸',me));mo=paper.modifiers.new('厚','SOLIDIFY');mo.thickness=.00016;mo.offset=-1

bod=D.objects['blackphone_body'];ups=[BP.matrix_world@V((x,y,0)) for x in np.linspace(-.016,.016,9) for y in np.linspace(-.029,.029,13)]
BP.location.z+=max(float(pz((p-OP).dot(Rr),(p-OP).dot(U)))-p.z for p in ups)-.00025;bpy.context.view_layer.update()

m=F.N('F07_信纸_look',(.8,.74,.62),.8);uvn=m.n('UVMap',uv_map='mm').outputs[0];mm=F.scale(m,uvn,(.1,.1,.1))
def region(img,x0,y0,w,h,cs='Non-Color'):
    """render script"""
    i=D.images.load(os.path.join(HERE,img));i.colorspace_settings.name=cs
    t=m.n('TexImage',{0:m.n('Mapping',{0:uvn,1:(-x0/w,-y0/h,0),3:(100/w,100/h,1)}).outputs[0]},image=i,extension='CLIP',interpolation='Cubic');return t.outputs[0]
IX,IY=-37,-4.5
ink=m.n('SeparateColor',{0:region('ink.png',IX,IY,72,32)});sa,sb,order=ink.outputs[0],ink.outputs[1],ink.outputs[2]
head=region('head.png',-28,46,56,26);press=region('press.png',-62,-75,124,150)
fib=m.noise(F.scale(m,m.n('Mapping',{0:mm,2:(0,0,.6)}).outputs[0],(900,5200,1)),1.,4,.6,1.2);fib2=m.noise(F.scale(m,m.n('Mapping',{0:mm,2:(0,0,-.9)}).outputs[0],(1100,6500,1)),1.,3,.6,1.6);cloud=m.noise(mm,130,5,.6);tooth=m.noise(mm,5200,3,.6)
S2=lambda n_,v=0.:m.n('Value',label=n_)
def val(name,ks):
    n=m.nt.nodes.new('ShaderNodeValue');n.name=name;s=n.outputs[0]
    for t,v,*i in ks:
        s.default_value=v;s.keyframe_insert('default_value',frame=f(t) if not i else i[0])
    return s

SWAP=f(11.27)
onB=val('划掉和3:30',[(0,0),(0,0,SWAP-1),(0,1,SWAP),(20,1)])
front=val('干到哪了',[(0,-.35),(0,-.35,SWAP),(12.6,-.12),(14.2,.34),(16.2,.62),(20,.9)])
wetB=m.step(m.math('SUBTRACT',order,front),0.,.34)
bleed=m.math('MULTIPLY',m.math('SUBTRACT',1.,wetB),.045)
rag=m.math('MULTIPLY',m.math('SUBTRACT',m.math('ADD',fib,fib2),1.),.12)
def inkmask(s,extra):e=m.math('ADD',m.math('ADD',s,extra),rag);return m.step(e,.47,.53)
mA=inkmask(sa,.02);mB=m.math('MULTIPLY',inkmask(sb,bleed),onB)
pool=m.step(m.noise(mm,420,3),.35,.7);rimA=m.step(sa,.80,.55);densA=m.math('MULTIPLY_ADD',pool,.35,m.math('MULTIPLY_ADD',rimA,.25,.42),clamp=True)
base=m.mix(m.step(cloud,.3,.7),(.70,.63,.50),(.80,.735,.60));base=m.mix(m.math('MULTIPLY',m.step(fib,.60,.74),.30),base,(.52,.44,.32));base=m.mix(m.math('MULTIPLY',m.step(fib2,.62,.76),.35),base,(.92,.87,.76))
base=m.mix(m.math('MULTIPLY',m.step(head,.25,.75),.93),base,(.035,.05,.09))
halo=m.math('MULTIPLY',m.step(sb,.16,.5),m.math('MULTIPLY',onB,m.math('MULTIPLY_ADD',wetB,-.10,.12)));base=m.mix(halo,base,(.20,.24,.42))
c=m.mix(m.math('MULTIPLY',mA,densA),base,(.018,.028,.085));c=m.mix(m.math('MULTIPLY',mB,m.math('MULTIPLY_ADD',wetB,.10,.90)),c,m.mix(wetB,(.014,.020,.062),(.003,.004,.012)))
wet=m.math('MULTIPLY',mB,wetB);domeB=m.math('POWER',m.step(sb,.44,.92),.55)
rough=m.math('MULTIPLY_ADD',mA,-.22,.80);rough=m.n('Mix',{0:mB,2:rough,3:.50}).outputs[0];rough=m.n('Mix',{0:wet,2:rough,3:.045}).outputs[0]
dry=m.math('SUBTRACT',1.,wet)
h=m.math('ADD',m.math('MULTIPLY',m.math('ADD',m.math('MULTIPLY',fib,.5),m.math('MULTIPLY_ADD',fib2,.5,m.math('MULTIPLY',tooth,.35))),m.math('MULTIPLY',dry,.030)),m.math('MULTIPLY',cloud,.05))
h=m.math('ADD',h,m.math('MULTIPLY',press,-.075));h=m.math('ADD',h,m.math('MULTIPLY',m.step(head,.2,.8),.045))
h=m.math('ADD',h,m.math('MULTIPLY',mA,-.012));h=m.math('ADD',h,m.math('MULTIPLY',m.math('MULTIPLY',domeB,wet),.17))
ys=m.n('SeparateXYZ',{0:uvn}).outputs[1]
for u0 in(.25,-.25):
    dd=m.math('ABSOLUTE',m.math('ADD',m.math('SUBTRACT',ys,u0),m.math('MULTIPLY',m.math('SUBTRACT',cloud,.5),.004)));h=m.math('ADD',h,m.math('MULTIPLY',m.step(dd,.007,0.),.06))
    c=m.mix(m.math('MULTIPLY',m.step(dd,.004,0.),m.step(fib,.35,.65,.2,.6)),c,(.88,.83,.73))
m.set(Base_Color=c,Roughness=rough,Normal=m.bump(h,.001,1.),Specular_IOR_Level=.45,Subsurface_Weight=0.)
me.materials.append(m.m)

def lathe(name,P,mat,n=40):
    vs=[(x,r*math.cos(2*math.pi*k/n),r*math.sin(2*math.pi*k/n)) for x,r in P for k in range(n)];fs=[(i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k) for i in range(len(P)-1) for k in range(n)]
    a=D.meshes.new(name);a.from_pydata(vs,[],fs+[tuple(range(n)),tuple(range((len(P)-1)*n,len(P)*n))]);a.materials.append(mat);a.polygons.foreach_set('use_smooth',[True]*len(a.polygons));a.validate();o=link(D.objects.new(name,a))
    b=o.modifiers.new('e','EDGE_SPLIT');b.split_angle=math.radians(35);return o
rs=F.N('F07_笔_树脂_look',(.010,.010,.012),.13);tc=rs.n('TexCoord').outputs['Object'];sr=rs.noise(F.scale(rs,tc,(60,900,900)),1.,4);rs.set(Roughness=rs.step(sr,.45,.75,.10,.32),Coat_Weight=.4,Coat_Roughness=.06)
gd=F.N('F07_笔_金_look',(.95,.66,.30),.16);gt=gd.n('TexCoord').outputs['Object'];gd.set(Metallic=1.,Roughness=gd.step(gd.noise(F.scale(gd,gt,(300,2500,2500)),1.,4),.4,.75,.12,.34))
pen=link(D.objects.new('F07_钢笔',None));pen.empty_display_size=.02;R0=.0062
parts=[lathe('F07_笔身',[(-.0640,.0012),(-.0638,.0026),(-.0628,.0037),(-.060,.0046),(-.052,.0054),(-.035,.0060),(-.010,R0),(.012,R0),(.0135,.0061)],rs.m),lathe('F07_笔箍',[(.0135,.0063),(.0138,.00645),(.0150,.00645),(.0153,.0063)],gd.m),
       lathe('F07_笔牙',[(x,.0052 if i%2 else .0055) for i,x in enumerate(np.linspace(.0153,.0200,13))],rs.m),lathe('F07_握位',[(.0200,.0056),(.0206,.0058),(.024,.0056),(.031,.0050),(.036,.0048),(.0385,.0051),(.0392,.0049),(.0393,.0040)],rs.m),
       lathe('F07_笔舌',[(.0393,.0030)]+[(x,(.0029 if i%2 else .0025)*(1-.35*(i/16))) for i,x in enumerate(np.linspace(.040,.050,17))]+[(.056,.0011),(.0585,.0004)],rs.m,24)]
parts[-1].location.z=-.0008
vs=[];fs=[];nu,nv=44,20
for i in range(nu+1):
    s=i/nu;x=.0385+.0235*s;w=.0034*(1 if s<.30 else max(.075,(1-((s-.30)/.70)**1.15)*.93+.07*0+.075));w=.0030+(.0044-.0030)*ease(s/.30) if s<.30 else max(.00032,.0044*(1-(s-.30)/.70)**.88);rad=.0040+.0035*s
    for j in range(nv+1):
        a=(j/nv*2-1)*w/rad;gap=.00006*max(0,s-.42)/.58;vs.append((x,rad*math.sin(a)+math.copysign(gap,j-nv/2),rad*math.cos(a)-rad+.0036-.0016*s-.0010*max(0,s-.6)/.4))
for i in range(nu):
    for j in range(nv):
        s=(i+.5)/nu;yj=(j+.5)-nv/2
        if abs(s-.42)<.035 and abs(yj)<1.6:continue
        if j in(nv//2-1,nv//2) and s>.44 and False:continue
        fs.append((i*(nv+1)+j,(i+1)*(nv+1)+j,(i+1)*(nv+1)+j+1,i*(nv+1)+j+1))
a=D.meshes.new('F07_笔尖');a.from_pydata(vs,[],fs);a.polygons.foreach_set('use_smooth',[True]*len(fs))
nb=F.N('F07_笔尖_look',(.95,.68,.32),.16);p=nb.n('SeparateXYZ',{0:nb.n('TexCoord').outputs['Object']});ax,ay=p.outputs[0],nb.math('ABSOLUTE',p.outputs[1])
sl=nb.math('MULTIPLY',nb.step(ay,.00011,.00006),nb.step(ax,.0483,.0487));inkm=nb.math('MULTIPLY',nb.step(nb.math('ADD',ay,nb.math('MULTIPLY',nb.noise(nb.n('TexCoord').outputs['Object'],900,3),.0010)),.0013,.0009),nb.step(ax,.0535,.0575));dk=nb.math('MAXIMUM',sl,inkm)
rim=nb.math('MULTIPLY',nb.step(nb.math('ABSOLUTE',nb.math('SUBTRACT',ay,nb.math('MULTIPLY_ADD',ax,-.10,.0077))),.00016,.00008),nb.step(ax,.0555,.053))
nb.set(Base_Color=nb.mix(dk,nb.mix(nb.math('MULTIPLY',rim,.6),(.95,.68,.32),(.45,.27,.09)),(.004,.006,.02)),Metallic=nb.math('SUBTRACT',1.,dk),Roughness=nb.step(nb.noise(F.scale(nb,nb.n('TexCoord').outputs['Object'],(300,2500,2500)),1.,4),.4,.75,.10,.28))
a.materials.append(nb.m);nibo=link(D.objects.new('F07_笔尖',a));x=nibo.modifiers.new('t','SOLIDIFY');x.thickness=.00022;parts.append(nibo)
for o in parts:o.parent=pen
AX=rot2(17);SD_=V((AX.y,-AX.x,0));CR=max(armz(-1.0+i*.004,-2.578) for i in range(-6,7));P1=V((-1.004,-2.584,CR+R0+.0003));L=.150
XQ=AX.to_track_quat('X','Z')
def penat(t):
    """render script"""
    a,b=11.27,12.75
    if t<b:s=L*(1-(t-a)/(b-a))**2.
    else:s=-.0011*math.sin((t-b)*13)*math.exp(-(t-b)*5.5)
    for t0,k in SH:
        d=t-t0
        if d>0:s-=k*.35*(1-math.exp(-d*9))
    return s
SH=[(14.55,.0035),(15.02,.0045),(15.50,.010)]
def hop(t,k=1.,w=0.,g=9.8):
    """render script"""
    z=0
    for t0,h in SH:
        d=t-t0;h=h*k;T1=2*math.sqrt(2*h/g);h2=h*.16;T2=2*math.sqrt(2*h2/g)
        if 0<d<T1:z=max(z,4*h*(d/T1)*(1-d/T1))
        elif T1<=d<T1+T2:q=(d-T1)/T2;z=max(z,4*h2*q*(1-q))
    return z
def buzz(t,hz,dec=7.):return sum(k*math.sin(2*math.pi*hz*(t-t0))*math.exp(-(t-t0)*dec) for t0,k in SH if t>t0)
pen.rotation_mode='QUATERNION'
for fr in range(SWAP,f(17)+1):
    t=(fr-1)/30;s=penat(t);pen.location=P1+SD_*s+V((0,0,hop(t,.55)));pen.rotation_quaternion=XQ@Q((1,0,0),s/R0+.25);pen.keyframe_insert('location',frame=fr);pen.keyframe_insert('rotation_quaternion',frame=fr)
for o in parts:
    for fr,h_ in((1,True),(SWAP,False)):o.hide_render=o.hide_viewport=h_;o.keyframe_insert('hide_render',frame=fr);o.keyframe_insert('hide_viewport',frame=fr)

TALK=S.said('他');led=[(0,.35)]
for a_,b_,*_ in TALK:
    t=a_
    while t<b_:led+=[(t,.35),(t+.10,.95-.25*rnd.random())];t+=.26
    led.append((b_+.1,.35))
led=[x for x in led if x[0]<14.45]+[(14.5,.4),(14.6,1.),(16.07,1.),(16.12,0.),(20,0.)];lg=R.led(led)
red=D.lights.new('红灯映手机','AREA');red.shape='DISK';red.size=.05;red.color=(1,.05,.02);ro=link(D.objects.new('红灯映手机',red));ro.location=(-1.30,-2.585,.735);ro.rotation_euler=(V((-.99,-2.5,.67))-ro.location).to_track_quat('-Z','Y').to_euler();ro.visible_camera=False
for t,v in led:red.energy=.045*v;red.keyframe_insert('energy',frame=f(t))

fr0,wine=R.flute(1);fr0.location=(-1.555,-2.555,.6005)
FZ=fr0.location.z;PZ0=R.PHONE.location.z;hs=R.part('PHONE','handset');hs0=hs.location.copy();hr0=hs.rotation_euler.copy();pr0=R.PHONE.rotation_euler.copy();bz=BP.location.z;fr0['speed']=.35
for fr in range(f(14.4),f(17.6)):
    t=(fr-1)/30;d=max(0,t-14.55);fr0.location.z=FZ+hop(t,.55);fr0.keyframe_insert('location',index=2,frame=fr);fr0['ripple']=min(1.,abs(sum(k*110*math.exp(-(t-t0)*2.6) for t0,k in SH if t>=t0)));fr0.keyframe_insert('["ripple"]',frame=fr)
    fr0['tilt_x']=buzz(t,2.6,2.2)*17;fr0['tilt_y']=buzz(t,2.2,2.4)*-13;fr0.keyframe_insert('["tilt_x"]',frame=fr);fr0.keyframe_insert('["tilt_y"]',frame=fr)
    R.PHONE.location.z=PZ0+hop(t,.7);R.PHONE.rotation_euler.y=pr0.y+buzz(t,8)*.9;R.PHONE.keyframe_insert('location',index=2,frame=fr);R.PHONE.keyframe_insert('rotation_euler',index=1,frame=fr)
    hs.location=hs0+V((0,0,hop(t-.02,1.25)+abs(buzz(t,14,6))*.16));hs.rotation_euler=(hr0.x+buzz(t,11,6)*3.2,hr0.y+buzz(t,13,6)*2.4,hr0.z);hs.keyframe_insert('location',frame=fr);hs.keyframe_insert('rotation_euler',frame=fr)
    BP.location.z=bz+hop(t,.32);BP.keyframe_insert('location',index=2,frame=fr)
paper.shape_key_add(name='Basis',from_mix=False);kb=paper.shape_key_add(name='一惊',from_mix=False);kb.slider_min=-2;kb.slider_max=2
g_=np.clip((rr-.0)/.06,0,1)*np.clip((uu-.01)/.065,0,1);
for i,z in enumerate((g_**1.3*.010).ravel()):kb.data[i].co.z+=float(z)
for fr in range(f(14.4),f(17)):t=(fr-1)/30;kb.value=max(-.1,sum(min(1,k*130)*math.exp(-(t-t0)*6)*(math.sin(min((t-t0)*16,1.57)) if (t-t0)*16<1.57 else .6+.4*math.cos((t-t0)*30)) for t0,k in SH if t>t0));kb.keyframe_insert('value',frame=fr)

KEYP=D.objects['blackphone_键盘_call'];gk=KEYP.matrix_world@(sum((V(q) for q in KEYP.bound_box),V())/8)
def on(r,u,dz=0.):return V((*(OP+Rr*(r/1000)+U*(u/1000)).xy,float(pz(r/1000,u/1000))+dz))
WA,WB,PC=on(-19,10),on(12,11),BP.matrix_world@V((0,0,.010));UPK=gk+V((0,0,.006))

ARC=[(0,  130, 36,.190, gk,             42, gk,    24),
     (1.4,127, 29,.135, gk+V((0,0,.002)),41, gk,    26),
     (2.75,123,19,.074, gk+V((-.003,.004,.0085)),38, gk,28),
     (3.4,122, 18,.0725,gk+V((-.003,.004,.0088)),38, gk,28),
     (6.3,117, 19,.082, gk+V((-.003,.004,.0088)),38, gk,28),
     (7.9, 84, 40,.175, PC.lerp(WA,.35),40, PC.lerp(WA,.5),24),
     (9.3, 52, 48,.190, WA.lerp(PC,.12),44, WA,    24),
     (10.6,40, 43,.175, WA.lerp(PC,.12),45, WA,    24),
     (11.27,20,13,.150, PC+U*.012,      42, PC,    24),
     (12.05,2, 44,.165, WB.lerp(WA,.35),43, WB,    24),
     (13.0,-13,49,.158, WB.lerp(WA,.12),45, WB,    24),
     (13.95,-20,47,.175,WB.lerp(WA,.2), 44, WB,    22)]
def track(i,j=None):return [(k[0],V((k[i],0,0)) if j is None else k[i]) for k in ARC]
TH,EL,DS,LN,FS=[track(i) for i in(1,2,3,5,7)];TG,FC=track(4,1),track(6,1);keys=[];stops=[]
ts=sorted({*np.round(np.arange(0,13.96,.25),3),*(k[0] for k in ARC)})
for t in ts:
    a,e,d,l=[S._cr(X_,t).x for X_ in(TH,EL,DS,LN)];g=S._cr(TG,t);dr=rot2(a)*math.cos(math.radians(e))-V((0,0,math.sin(math.radians(e))));keys.append((float(t),g-dr*d,g,l,S._cr(FC,t)));stops.append((float(t),S._cr(FS,t).x))
OUT=V((-16.6,-3.35,2.55));WM=V((-4.63,-1.2,1.30))
keys+=[(14.55,(-1.72,-1.93,.90),(-1.20,-2.53,.715),31,(-1.12,-2.53,.68)),
       (15.4, (-1.80,-1.88,.915),(-1.22,-2.53,.715),30.5,(-1.15,-2.54,.68)),
       (16.15,(-1.90,-1.82,.94),(-1.23,-2.52,.720),30,(-1.2,-2.55,.68)),
       (16.65,(-2.40,-1.62,1.02),(-1.26,-2.42,.76),28.5,(-1.2,-2.5,.68)),
       (17.3,(-4.63,-1.21,1.32),(-1.6,-2.05,1.02),26,(-1.3,-2.3,.8)),
       (18.0,(-9.1,-1.75,1.75),(-3.0,-1.62,1.25),24,(-4.6,-1.6,1.2)),
       (18.9,(-14.6,-2.85,2.35),(-4.7,-1.35,1.55),23,(-4.6,-1.6,1.2)),
       (19.55,(-16.35,-3.28,2.53),(-4.8,-1.15,1.62),23,(-4.6,-1.6,1.2)),
       (20.05,OUT,(-4.8,-1.12,1.63),23,(-4.6,-1.6,1.2))]
cam=S.camera(keys,shake=.035,fstop=24,clip=.006)
for t,v in stops+[(14.55,7.),(16.2,6.),(17.3,3.5),(18.6,2.4),(20,2.4)]:cam.data.dof.aperture_fstop=v;cam.data.dof.keyframe_insert('aperture_fstop',frame=f(t))
for i,(t0,k) in enumerate(SH):T.shake_camera(cam,f(t0)+1,k*1.0,11,seed=i+1)

bpy.context.view_layer.update()
def on_off(o,ks):
    for t,v in ks:o.data.energy=v;o.data.keyframe_insert('energy',frame=f(t))
k1=R.key((-1.50,-2.36,.98),(-.99,-2.5,.67),1.);on_off(k1,[(0,.62),(6.2,.62),(8.6,.22),(11,.10),(14,.0)])
k2=R.key((-.40,-2.60,1.02),(-.95,-2.5,.66),1.,size=(.20,.12));on_off(k2,[(0,.10),(6.2,.12),(8.8,.95),(13.9,1.0),(14.8,1.15),(16.4,.9),(17.6,.5)])
k3=R.key((-1.02,-3.02,1.22),(-1.36,-2.58,.66),1.,size=(.18,.18));on_off(k3,[(0,0),(13.6,0),(14.6,2.3),(16.05,2.3),(16.2,1.5),(17.6,.6)])
gl=R.glow((-1.47,-2.74,.80),(-1.555,-2.555,.74),.10,size=(.10,.24));on_off(gl,[(0,0),(13.6,0),(14.5,.10),(17,.08)])
g=D.lights.new('绿键映','POINT');g.color=(.10,1,.32);g.shadow_soft_size=.003;go=link(D.objects.new('绿键映',g));go.location=gk+BP.matrix_world.to_3x3()@V((0,0,.0055));go.visible_camera=go.visible_glossy=False
on_off(go,[(0,.0006),(1.0,.0008),(2.7,.0020),(3.1,.0012),(6.3,.0006),(11,.0006),(11.3,.0010),(12.4,.0005),(20,.0005)])

def sweep(name,col,t0,e,x):
    for tag,at,aim0,aim1,size,k in(('手机',V((-3.3,-1.35,1.25)),V((-1.25,-2.05,.66)),V((-.85,-2.95,.70)),13,1.),('屋',V((-4.45,-1.62,.35)),V((-3.1,-2.6,1.3)),V((-3.6,-.7,1.5)),46,.55)):
        d=D.lights.new(name+tag,'SPOT');d.color=col;d.spot_size=math.radians(size);d.spot_blend=1;d.shadow_soft_size=.05;o=link(D.objects.new(name+tag,d));o.location=at;o.visible_camera=False
        for i in range(13):
            u=i/12;o.rotation_euler=(aim0.lerp(aim1,u)-at).to_track_quat('-Z','Y').to_euler();o.keyframe_insert('rotation_euler',frame=f(t0+u*.62))
        for t,v in((0,0),(t0,0),(t0+.16,1),(t0+.44,.9),(t0+.62,0)):d.energy=e*k*v;d.keyframe_insert('energy',frame=f(t))
for t0,e in((4.55,16),(5.45,9)):sweep('警红',(1,.03,.03),t0,e,0);sweep('警蓝',(.04,.14,1),t0+.42,e*1.5,0)

F.build()
sky=D.lights.new('F07_天光','AREA');sky.shape='RECTANGLE';sky.size=34;sky.size_y=16;sky.color=(.40,.56,1);o=link(D.objects.new('F07_天光',sky));o.location=(-26,17,17);o.rotation_euler=(V((-4.8,0,0))-o.location).to_track_quat('-Z','Y').to_euler();o.visible_camera=o.visible_glossy=False
on_off(o,[(0,0),(16.7,0),(17.3,150),(20,150)])
st=D.lights.new('F07_街光','AREA');st.shape='RECTANGLE';st.size=26;st.size_y=5;st.color=(.72,.80,1);o=link(D.objects.new('F07_街光',st));o.location=(-11,-9,-19);o.rotation_euler=(V((-4.8,-2,3))-o.location).to_track_quat('-Z','Y').to_euler();o.visible_camera=o.visible_glossy=False
on_off(o,[(0,0),(16.7,0),(17.3,42),(20,42)])
leak=D.lights.new('F07_漏光','AREA');leak.shape='RECTANGLE';leak.size=1.6;leak.size_y=1.9;leak.color=(1,.60,.26);leak.spread=2.6;o=link(D.objects.new('F07_漏光',leak));o.location=(-4.70,-1.65,1.15);o.rotation_euler=(V((-9,-1.6,.5))-o.location).to_track_quat('-Z','Y').to_euler();o.visible_camera=o.visible_glossy=False
on_off(o,[(0,0),(17.3,0),(18.1,7),(20,7)])
for g_n,k in(('灯_台灯',9.),('灯_吊灯',16.),('灯_壁灯',10.),('灯_画灯',6.)):S.dim(g_n,[(0,1),(16.2,1),(16.9,1),(18.6,k),(20,k)])

cp=lambda t:S._cr([(k[0],V(k[1])) for k in keys],t)
r=np.random.default_rng(11);n=5200;x=-5.6-(r.random(n)**.8)*13;d=(x+OUT.x*-1).clip(.2)+.6;P=np.stack([x,-2.2+(r.random(n)*2-1)*(d*.98+1),2.2+(r.random(n)*2-1)*(d*.60+1)],1);F.snowfall('F07_雪_远',P,r.uniform(.0035,.0085,n),seed=4,wind=(.0,-.30),anchor=19.3)
n=420;P=np.stack([r.uniform(-7.4,-5.35,n),r.uniform(-3.2,.4,n),r.uniform(-.3,3.4,n)],1);F.snowfall('F07_雪_窗前',P,r.uniform(.004,.008,n),seed=5,wind=(.0,-.24),anchor=19.2)
P=[];rad=[];an=[]
for i in range(150):
    t=17.55+2.5*(i+r.random())/150;c_=cp(t);d=r.uniform(.5,2.6);P.append((c_.x+d,c_.y+r.uniform(-.8,.8)*d,c_.z+r.uniform(-.48,.48)*d));rad.append(r.uniform(.003,.0075));an.append(t)
P=np.array(P);P[:,0]=np.minimum(P[:,0],-5.4);F.snowfall('F07_雪_近',P,rad,seed=6,wind=(.0,-.28),anchor=an)
SC.frame_set(1);R.done(cam,skip=('F07_',))
