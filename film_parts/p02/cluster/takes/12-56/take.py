
import bpy,sys,os,math,random,json
from mathutils import Vector,Quaternion,Matrix
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(HERE,'..','..','lib'));import p02
D=bpy.data;S=bpy.context.scene;FPS=30

N=750;Lz=[];Ev={}
try:
    J=p02.times('12-56');N=J['frames'];Lz=J.get('lines',[]);Ev=J.get('events',{}) or {}
except FileNotFoundError: pass
DUR=N/FPS
TC=Ev.get('进倒影',DUR*.095)+.45;TF=Ev.get('电视白光',DUR*.424)
T2=Ev.get('第二部手机',TF+DUR*.114);T3=Ev.get('第三部手机',T2+DUR*.095);T6=Ev.get('最后一部红米',T3+DUR*.095)
TS=min(T6+2.4,DUR-3.)
TE=DUR-1.3
print('PV 时间 TC %.2f TF %.2f TS %.2f TE %.2f 共 %.2f'%(TC,TF,TS,TE,DUR))
p02.setup(N)

TW=p02.dress(avoid=[(-.46,10.62,.20),(-.46,10.45,.20),(-.46,10.25,.18)])
def bring(f,cs):
    with D.libraries.load(os.path.join(p02.ROOT,'sets',f),link=False) as (a,b):b.collections=[c for c in cs if c in a.collections]
    for c in b.collections:S.collection.children.link(c)
def kids(o):return [o,*o.children_recursive]
for n in('茶杯_客1','茶杯_客2'):
    for o in kids(D.objects[n]):o.hide_render=True
for n in('纸巾盒','纸巾','plastic_thermos'):
    for o in kids(D.objects[n]):o.hide_render=True
bring('cup_p02.blend',('茶杯',));_c=D.objects['茶杯_根'];_c.location=(-.27,9.93,.7352)

with D.libraries.load(os.path.join(p02.ROOT,'sets','ktv_p02.blend'),link=False) as (a,b): b.collections=['KTV','手机桌']
C=Vector((60,0,0));CP=Vector((60,30,0));roots={}
for n,c in(('KTV',C),('手机桌',CP)):
    k=D.collections[n];S.collection.children.link(k);e=D.objects.new('根_'+n,None);k.objects.link(e);e.location=c;roots[n]=e
    for o in list(k.objects):
        if o is not e and o.parent is None: o.parent=e
O=lambda n:D.objects[n]
def newobj(n,me,col,loc,par=None):
    o=D.objects.new(n,me);D.collections[col].objects.link(o);o.parent=par;o.location=loc;return o

wood=(D.objects['桌板'].material_slots[0].material or D.materials['缅甸花梨木']).copy();wood.name='缅甸花梨木_旧日';dgm=O('桌板').data
wp=wood.node_tree.nodes['Principled BSDF'];wp.inputs['Coat Weight'].default_value=.35;wp.inputs['Coat Roughness'].default_value=.16
import numpy as np
zt=max((O('桌板').matrix_world@Vector(c)).z for c in O('桌板').bound_box)
def table(col,name):
    me=dgm.copy();o=newobj(name,me,col,(0,0,0),roots[col]);o.matrix_local=Matrix.Translation(Vector((-.15,-10.2,-zt)))@O('桌板').matrix_world;me.materials.clear();me.materials.append(wood)
    for sl in o.material_slots:sl.link='DATA'
    for m in O('桌板').modifiers:
        q=o.modifiers.new(m.name,m.type)
        if m.type=='BEVEL':q.width=m.width;q.segments=m.segments;q.limit_method=m.limit_method
    return o
table('KTV','包厢桌');table('手机桌','手机桌板')
for x in(-.74,.74):
    b=O('桌腿').data.copy();o=newobj('包厢桌腿',b,'KTV',(x,0,-.33),roots['KTV']);o.scale=(1,1,.42);b.materials.clear();b.materials.append(wood)

WB=Vector((.15,10.2,zt+.0003));RQ=(.70,.81)
def portal(name,here,there):
    me=D.meshes.new(name);i=.014;me.from_pydata([(-1.025+i,-.46+i,0),(1.025-i,-.46+i,0),(1.025-i,.46-i,0),(-1.025+i,.46-i,0)],[],[(0,1,2,3)])
    pm=D.materials.new(name);me.materials.append(pm);po=D.objects.new(name,me);S.collection.objects.link(po);po.location=here;po.visible_shadow=False
    pm.use_nodes=True;nt=pm.node_tree;nt.nodes.clear();NN=nt.nodes.new;L=nt.links.new
    out=NN('ShaderNodeOutputMaterial');mix=NN('ShaderNodeMixShader');tr=NN('ShaderNodeBsdfTransparent');rp=NN('ShaderNodeBsdfRayPortal');geo=NN('ShaderNodeNewGeometry')
    def put_(q,vs):
        for s_,v in zip(q.inputs,vs):
            if hasattr(v,'links'):L(v,s_)
            else:s_.default_value=v
        return q.outputs[0]
    def vm(op,*v): q=NN('ShaderNodeVectorMath');q.operation=op;return put_(q,v)
    def ma(op,*v): q=NN('ShaderNodeMath');q.operation=op;return put_(q,v)
    def scl(v,sock): q=NN('ShaderNodeVectorMath');q.operation='SCALE';L(v,q.inputs[0]);L(sock,q.inputs['Scale']) if hasattr(sock,'links') else setattr(q.inputs['Scale'],'default_value',sock);return q.outputs[0]
    L(vm('ADD',vm('MULTIPLY',vm('SUBTRACT',geo.outputs['Position'],tuple(here)),(1,-1,0)),(there.x,there.y,there.z+.0002)),rp.inputs['Position'])
    wn=NN('ShaderNodeTexWhiteNoise');wn.noise_dimensions='3D';L(scl(geo.outputs['Position'],7919.),wn.inputs['Vector']);rough=NN('ShaderNodeValue');wav=NN('ShaderNodeValue');fac=NN('ShaderNodeValue');cl=NN('ShaderNodeValue')
    wa=NN('ShaderNodeTexNoise');wa.noise_dimensions='4D';wa.inputs['Scale'].default_value=5.;wa.inputs['Detail'].default_value=2;L(vm('SUBTRACT',geo.outputs['Position'],tuple(here)),wa.inputs['Vector'])
    j=vm('ADD',scl(vm('SUBTRACT',wn.outputs['Color'],(.5,.5,.5)),rough.outputs[0]),scl(vm('SUBTRACT',wa.outputs['Color'],(.5,.5,.5)),wav.outputs[0]))
    L(vm('NORMALIZE',vm('ADD',vm('MULTIPLY',geo.outputs['Incoming'],(-1,1,1)),j)),rp.inputs['Direction'])
    tp=NN('ShaderNodeMapping');tp.inputs['Scale'].default_value=(1/1.3,)*3;L(geo.outputs['Position'],tp.inputs[0]);tx=NN('ShaderNodeTexImage');tx.projection='BOX';tx.projection_blend=.15;L(tp.outputs[0],tx.inputs[0])
    tx.image=D.images.load(os.path.join(p02.ROOT,'sets','tex13','wood_table_worn_Rough.jpg'),check_existing=True);tx.image.colorspace_settings.name='Non-Color'
    mr=NN('ShaderNodeMapRange');mr.interpolation_type='SMOOTHSTEP';mr.inputs[1].default_value=RQ[0];mr.inputs[2].default_value=RQ[1];mr.inputs[3].default_value=1.;mr.inputs[4].default_value=.22;L(tx.outputs[0],mr.inputs[0])
    L(ma('MULTIPLY',fac.outputs[0],ma('ADD',ma('MULTIPLY',mr.outputs[0],ma('SUBTRACT',1.,cl.outputs[0])),cl.outputs[0])),mix.inputs[0]);L(tr.outputs[0],mix.inputs[1]);L(rp.outputs[0],mix.inputs[2]);L(mix.outputs[0],out.inputs[0]);return fac,cl,rough,wav,wa
v=lambda node,ks:p02.key(node.outputs[0],'default_value',ks)
fac,cl,rough,wav,wa=portal('漆面倒影',WB,C+Vector((0,0,.0003)))
v(fac,[(0,.62),(TC*.45,.90),(TC-.5,1.)]);v(cl,[(0,0),(TC*.5,.35),(TC-.6,1.)]);v(rough,[(0,.018),(TC*.4,.006),(TC-.5,.0)]);v(wav,[(0,.035),(TC*.45,.014),(TC-.4,.0)]);p02.key(wa.inputs['W'],'default_value',[(0,0),(TC,1.6)])
fac,cl,rough,wav,wa=portal('包厢桌倒影',C+Vector((0,0,.0003)),WB)
TB=TC+2.6
v(fac,[(0,0),(TC-.4,0),(TC-.3,1.),(TC+.5,1.),(TC+1.5,.45),(TB,0)]);v(cl,[(TC+.4,1.),(TC+1.4,0)]);v(rough,[(TC+.4,0),(TC+1.6,.03)]);v(wav,[(TC+.2,0),(TC+1.5,.03)]);p02.key(wa.inputs['W'],'default_value',[(TC,0),(TB,1.6)])

sp=lambda ks,t:p02.path([(a,b if isinstance(b,tuple) else (b,0.)) for a,b in ks],t)
A=TF-TC
TD=TC+3.75;TD2=TD+1.95
POS=[(-1.5,(-.56,-.98,-.315)),(0,(-.575,-.86,-.29)),(TC*.55,(-.60,-.66,-.20)),(TC-.55,(-.615,-.47,-.050)),(TC,(-.61,-.37,0)),(TC+.55,(-.60,-.31,.055)),(TC+1.6,(-.60,-.36,.26)),(TC+2.7,(-.68,-.22,.36)),(TD,(-.74,.62,.42)),(TD2,(-.80,.80,.36)),(TD2+.95,(-.72,1.10,.30)),(TD2+1.9,(-.44,1.05,.29)),(TF+.1,(-.10,.62,.345)),(TF+1.5,(.05,.35,.38))]

PIT=[(-1.5,25),(0,24),(TC*.55,20),(TC-.55,9),(TC,5),(TC+.55,3),(TC+1.6,4),(TC+2.5,2),(TD,-36),(TD2,-35),(TD2+.95,-14),(TD2+1.9,11),(TF+.1,17.5),(TF+1.5,19)]
YAW=[(-1.5,0),(0,-1),(TC*.55,-3),(TC,-4),(TC+1.6,2),(TC+2.7,3),(TD,-29),(TD2,-45),(TD2+.95,-105),(TD2+1.9,-163),(TF+.1,-172),(TF+1.5,-172)]
ROL=[(-1,180),(TC-.35,180),(TC+.55,118),(TC+1.0,48),(TC+1.75,0),(TC+2.1,0),(TC+2.4,0),(TF+2,0)]
FOC=[(0,1.3),(TC*.55,1.7),(TC-.4,1.5),(TC+.5,1.4),(TC+1.7,2.0),(TC+2.7,1.9),(TD,.86),(TD2,.66),(TD2+1.0,1.6),(TD2+1.9,2.6),(TF-1.0,1.60),(TF,1.28)]
LEN=[(0,25),(TC,23),(TC+1.7,25),(TD,30),(TD2,31),(TD2+1.,34),(TD2+1.9,38),(TF,46),(TF+1,48)]
PX=[-.62,-.46,-.30,-.135,.04,.225]

wt=[TF+1.35,T2+.15,T3+.15,T3+(T6-T3)*.40,T3+(T6-T3)*.72,T6+.15]
QP=[(TF-.6,(-.6235,.030,.052)),(TF,(-.624,.026,.058)),(TF+.55,(-.62,-.055,.125)),(TF+1.35,(-.575,-.165,.165))]+[(wt[k],(PX[k]+.045,-.185-.004*k,.165+.004*k)) for k in range(1,5)]+[(wt[5],(.335,-.205,.175)),(T6+.75,(.36,-.21,.18)),(TS-.8,(.375,-.29,.19)),(TS,(.365,-.318,.228)),(DUR+1.5,(.335,-.262,.212))]
QL=[(TF-.6,(-.626,.042,.040)),(TF,(-.626,.042,.040)),(TF+.55,(-.62,.040,.034)),(TF+1.35,(-.575,.030,.022))]+[(wt[k],(PX[k]+.010,.012,.008)) for k in range(1,5)]+[(wt[5],(.165,.012,.0)),(T6+.75,(.170,.013,.0)),(TS-.8,(.285,.028,.032)),(TS,(.312,.030,.052)),(DUR+1.5,(.322,.032,.062))]
QF=[(TF-.6,38),(TF+1.3,33),(T6,32),(TS,30),(DUR+1,33)]
cd=D.cameras.new('CAM');cam=D.objects.new('CAM',cd);S.collection.objects.link(cam);S.camera=cam;cd.sensor_width=36;cd.clip_start=.002;cd.clip_end=200;cd.dof.use_dof=True;cam.rotation_mode='QUATERNION'
NZ=[p02.fbm(N+2,.45,160+i) for i in range(6)];RX=Quaternion((1,0,0),math.pi);TELE=1.8
def pose(t):
    f=max(0,min(N,int(t*FPS)));u=max(0,min(1,t*FPS-f));nz=[a[f]*(1-u)+a[f+1]*u for a in NZ]
    wob=lambda s:Quaternion((1,0,0),math.radians(nz[3]*s))@Quaternion((0,1,0),math.radians(nz[4]*s))@Quaternion((0,0,1),math.radians(nz[5]*s))
    if t<TF:
        p=sp(POS,t);sh=min(1,abs(p.z)/.12);p=p+Vector(nz[:3])*.007*sh;pl=math.radians(sp(PIT,t)[0]);ro_=math.radians(sp(ROL,t)[0]);y=math.radians(sp(YAW,t)[0])
        q=Quaternion((0,0,1),y)@Quaternion((1,0,0),pl+math.pi/2)@Quaternion((0,0,1),ro_)@wob(.45);foc=sp(FOC,t)[0];ln=sp(LEN,t)[0];fs=2.8+1.7*min(1,max(0,(t-TC-2.7)/1.05))*(1-min(1,max(0,(t-TD2-.6)/1.)))
        if p.z<0: return Vector((p.x+.15,10.2-p.y,zt+.0003-p.z)),RX@q,foc,ln,fs,0
        return C+p,q,foc,ln,fs,1
    p=sp(QP,t);l=sp(QL,t);p=l+(p-l)*TELE;d=(l-p).length;k=min(1,max(0,(t-TF)/1.2));p=p+Vector(nz[:3])*.004*k;q=(l-p).to_track_quat('-Z','Y')@wob(.4*k)
    return CP+p,q,d,sp(QF,t)[0]*TELE,3.2+2.2*k,2

prev=None;q0=None;cutf=[]
def put(P,f):
    global q0
    p,q,foc,ln,fs,w=P;q=q.copy()
    if q0 and q0.dot(q)<0:q.negate()
    q0=q;cam.location=p;cam.rotation_quaternion=q;cd.lens=ln;cd.dof.focus_distance=max(.01,foc);cd.dof.aperture_fstop=fs
    cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f);cd.keyframe_insert('lens',frame=f);cd.dof.keyframe_insert('focus_distance',frame=f);cd.dof.keyframe_insert('aperture_fstop',frame=f)
_z=sp(POS,TC).z
for f in range(1,N+1):
    P=pose((f-1)/FPS)
    if prev and P[5]!=prev[5]:
        a=(prev[0]-prev2[0],);A1=list(prev);A1[0]=prev[0]+a[0]*.45;put(A1,f-.55);nx=pose(f/FPS);B1=list(P);B1[0]=P[0]-(nx[0]-P[0])*.45;put(B1,f-.45);cutf.append(f)
    put(P,f);prev2=prev or P;prev=P
print('PV 换世界的帧',cutf);FC,FF=cutf
def lin(idb):
    if idb.animation_data and idb.animation_data.action:
        for l in idb.animation_data.action.layers:
            for st in l.strips:
                for cb in st.channelbags:
                    for fc in cb.fcurves:
                        for k in fc.keyframe_points:k.interpolation='LINEAR'
lin(cam);lin(cd)

def gate(o,on,off,scale=1.):
    e=o.data.energy*scale;d=o.data
    for f,x in((1,0 if on>1 else e),(on-.5,e),(off-.5,0)):
        if f>N: continue
        d.energy=x;d.keyframe_insert('energy',frame=max(1,f))
    if d.animation_data:
        for l in d.animation_data.action.layers:
            for st in l.strips:
                for cb in st.channelbags:
                    for fc in cb.fcurves:
                        for k in fc.keyframe_points:k.interpolation='CONSTANT'
FB=int(1+(TB+.1)*FPS)
ktvl=[o for o in D.collections['KTV'].objects if o.type=='LIGHT'];K_,W_=p02.film(None,None,n=N,key=(.05,9.45,1.66),tilt=.48,skip=('扫描_桌面','缅甸花梨木_旧日','ktv_镜','ktv_屏','ph_屏'));base=[o for o in S.objects if o.type=='LIGHT' and o not in ktvl and o.name.split('.')[0]!='屏光']
for o in base:
    if o.name=='会闪的那盏':
        R=random.Random(5);e=o.data.energy
        for f in range(1,FB,2):o.data.energy=e*(R.uniform(.05,.5) if R.random()<.28 else 1);o.data.keyframe_insert('energy',frame=f)
        o.data.energy=0;o.data.keyframe_insert('energy',frame=FB);continue
    gate(o,1,FB)
for o in ktvl:
    if o.name=='ktv_电视光':
        e=o.data.energy;R=random.Random(9)
        for f in range(1,FF,3):
            t_=(f-1)/FPS;dk=min(1,max(0,(t_-TC-2.2)/1.2))*(1-min(1,max(0,(t_-TD2-.5)/1.)))
            o.data.energy=e*R.uniform(.82,1.15)*(1-.72*dk);o.data.keyframe_insert('energy',frame=f)
        for f,k in((FF-9,1.1),(FF-6,1.5),(FF-3,4),(FF-1,7),(FF,0)):o.data.energy=e*k;o.data.keyframe_insert('energy',frame=f)
        continue
    if o.name in('ktv_沙发侧灯','ktv_暖顶灯'):
        e=o.data.energy
        for t_,k in((0,1.),(TC+2.2,1.),(TC+3.4,.22),(TD2+.5,.22),(TD2+1.5,1.)):o.data.energy=e*k;o.data.keyframe_insert('energy',frame=1+t_*FPS)
        o.data.energy=0;o.data.keyframe_insert('energy',frame=FF);continue
    gate(o,1,FF)

ball=O('ktv_镜球');rot=O('ktv_光斑').data.node_tree.nodes['转'].inputs['Angle']
for f,x in((1,0),(FF,(FF/FPS)*.42)):
    ball.rotation_euler.z=x;ball.keyframe_insert('rotation_euler',index=2,frame=f);rot.default_value=-x;rot.keyframe_insert('default_value',frame=f)
lin(ball);lin(O('ktv_光斑').data.node_tree)
sn=D.materials['ktv_屏'].node_tree;lo=sn.nodes['摇'].inputs['Location']
for f,x in((1,0.),(FF,.13)):lo.default_value=(x,.07,0);lo.keyframe_insert('default_value',frame=f)
for nm,ks in(('亮',((1,.6),(FF-9,.75),(FF-4,2.),(FF-1,3.))),):
    for f,x in ks:sn.nodes[nm].outputs[0].default_value=x;sn.nodes[nm].outputs[0].keyframe_insert('default_value',frame=f)
for f,x in((FF-9,0.),(FF-3,1.)):sn.nodes['白闪'].inputs[0].default_value=x;sn.nodes['白闪'].inputs[0].keyframe_insert('default_value',frame=f)
BT=1/2.1
for k in range(4):
    o=O(f'ktv_点{k}');z0=o.location.z
    for f in range(1,FF):
        t=(f-1)/FPS;b=t/BT-k;h=max(0,math.sin(math.pi*(b%4))) if b%4<1 else 0;o.location.z=z0+.026*h;o.keyframe_insert('location',index=2,frame=f);s=1+.35*h;o.scale=(s,s,1);o.keyframe_insert('scale',frame=f)
O('ktv_立麦').parent=roots['KTV']

gm_=O('滚麦')
for f in range(1,FF+1):
    t=(f-1)/FPS-(TD-1.1);a=.62*math.exp(-t/2.4)*math.cos(2*math.pi*.95*t) if t>0 else .62
    gm_.rotation_euler.x=a;gm_.location.y=-.0190*a;gm_.location.z=.0045*a*a;gm_.keyframe_insert('rotation_euler',index=0,frame=f);gm_.keyframe_insert('location',frame=f)
sl=D.lights.new('扫光','SPOT');sl.energy=0;sl.color=(1,.72,.34);sl.spot_size=math.radians(24);sl.spot_blend=.5;sl.shadow_soft_size=.02;so=D.objects.new('扫光',sl);S.collection.objects.link(so);P0=Vector((-1.75,1.05,.115));so.location=C+P0;so.rotation_mode='QUATERNION'
for f in range(int(1+(TC+1)*FPS),FF):
    t=(f-1)/FPS;w=sp([(TC,(1.1,1.75,.35)),(TD-.9,(.55,1.5,.1)),(TD+.15,(-.33,1.26,-.05)),(TD2-.1,(-.37,1.26,-.05)),(TD2+1.2,(-1.7,1.6,.3)),(TD2+3,(-2.6,.6,.9))],t);so.rotation_quaternion=(w-P0).to_track_quat('-Z','Y');so.keyframe_insert('rotation_quaternion',frame=f)
for t,e in((0,0),(TC+1,0),(TC+1.8,105),(TD2+1.2,105),(TD2+2.2,0)):sl.energy=e;sl.keyframe_insert('energy',frame=1+t*FPS)
from props import redmi as PH
old=O('手机_6');zr=old.rotation_euler.z
for o in list(old.children_recursive):
    if '来电' not in o.name:D.objects.remove(o,do_unlink=True)
rd=PH.build((0,0,0),0,kind='redmi',state='off');rd.parent=old
PH.show(rd,[(1,'off')],end=N)
sq=PH._kid(rd,'屏');me=D.meshes.new('红米来电屏');me.from_pydata([v.co+Vector((0,0,.000004)) for v in sq.data.vertices],[],[tuple(p.vertices) for p in sq.data.polygons]);u=me.uv_layers.new(name='UV')
xs=[v.co.x for v in sq.data.vertices];ys=[v.co.y for v in sq.data.vertices]
for l in me.loops:c=me.vertices[l.vertex_index].co;u.data[l.index].uv=((c.x-min(xs))/(max(xs)-min(xs)),(c.y-min(ys))/(max(ys)-min(ys)))
me.materials.append(D.materials['ph_屏6'])
_p=D.materials['ph_屏6'].node_tree;_b=_p.nodes['Principled BSDF'];[_p.links.remove(l) for l in list(_b.inputs['Roughness'].links)];_b.inputs['Roughness'].default_value=.12;_b.inputs['Specular IOR Level'].default_value=.0
for m in D.materials:
    if m.use_nodes and '膜_redmi' in m.name:
        for q in m.node_tree.nodes:
            if q.type=='BUMP':q.inputs['Strength'].default_value=.04;o=D.objects.new('红米来电屏',me);S.collection.objects.link(o);o.parent=sq.parent
O('ktv_来电6').parent=sq.parent;O('ktv_来电6').location=(0,.043,sq.data.vertices[0].co.z+.000009)

W=13.333;R=random.Random(3);on=[TF]+[max(TF+1.2,wt[k]-1.0) for k in range(1,6)]
for k in range(6):
    m=D.materials[f'ph_屏{k+1}'].node_tree.nodes;tv=m['时'].outputs[0];am=m['幅'].outputs[0];br=m['亮'].outputs[0];wh=m['白闪'].inputs[0]
    for f,x in((FF,0.),(N,(N-FF)/FPS/W)):tv.default_value=x;tv.keyframe_insert('default_value',frame=f)
    lin(D.materials[f'ph_屏{k+1}'].node_tree)
    if k==0:
        for f,x in((FF,1.),(FF+1,.9),(FF+9,0.)):wh.default_value=x;wh.keyframe_insert('default_value',frame=f)
        for f,x in((FF,3.),(FF+2,2.4),(FF+12,1.6)):br.default_value=x;br.keyframe_insert('default_value',frame=f)
    else:
        wh.default_value=0
        for t,x in((on[k]-.12,.0),(on[k],1.6)):br.default_value=x;br.keyframe_insert('default_value',frame=1+t*FPS)
        for t,x in((on[k]-.1,0.),(on[k]+.15,1.)):am.default_value=x;am.keyframe_insert('default_value',frame=1+t*FPS)
    for t,x in((TE,1.),(TE+.12,0.)):am.default_value=x;am.keyframe_insert('default_value',frame=1+t*FPS)
    b0=1.6
    if k>1:
        q=O(f'ktv_来电{k+1}')
        for f,h in((1,True),(int(on[k]*FPS)+1,False),(int(TE*FPS)+3,True)):q.hide_render=h;q.keyframe_insert('hide_render',frame=f)
    for t,x in((TE,b0),(TE+.10,0.)):br.default_value=x;br.keyframe_insert('default_value',frame=1+t*FPS)
    o=O(f'手机_{k+1}');r0=o.rotation_euler.z;p0=o.location.copy()
    for f in range(max(1,int(on[k]*FPS)),min(N,int(TE*FPS))+1):
        t=(f-1)/FPS;g=1. if (t/BT)%2<1.25 else 0.;o.rotation_euler.z=r0+g*R.uniform(-1,1)*.0045+.012*(t-on[k])*.3;o.location.x=p0.x+g*R.uniform(-1,1)*.00025;o.keyframe_insert('rotation_euler',index=2,frame=f);o.keyframe_insert('location',index=0,frame=f)

def al(n,e,c,loc,look,s,sy=None):
    l=D.lights.new(n,'AREA');l.energy=e;l.color=c;l.size=s;l.shape='RECTANGLE';l.size_y=sy or s;o=D.objects.new(n,l);S.collection.objects.link(o);o.location=CP+Vector(loc);o.rotation_euler=(CP+Vector(look)-o.location).to_track_quat('-Z','Y').to_euler();gate(o,FF,N+5);return o
al('金',7.5,(1,.62,.25),(-1.5,.5,.8),(-.7,0,0),.5);al('窗',10,(.42,.62,1.),(.5,1.9,1.25),(.1,0,0),1.5,.9);al('豆浆背光',4.2,(1,.72,.42),(.74,.50,.36),(.40,.05,.09),.14)
al('杯字光',1.3,(1,.80,.58),(.95,-.42,.30),(.40,.05,.06),.12)
def em(n,c,s):
    m=D.materials.new(n);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(.02,.02,.022,1);p.inputs['Emission Color'].default_value=(*c,1);p.inputs['Emission Strength'].default_value=s;return m
def quad(n,w,h,loc,m):
    me=D.meshes.new(n);me.from_pydata([(-w/2,0,-h/2),(w/2,0,-h/2),(w/2,0,h/2),(-w/2,0,h/2)],[],[(0,1,2,3)]);me.materials.append(m);return newobj(n,me,'手机桌',loc,roots['手机桌'])
quad('暗墙',9,5,(0,2.6,.8),em('暗墙',(.03,.05,.09),.25));quad('暗墙后',9,5,(0,-2.6,.8),em('暗墙后',(.02,.03,.05),.12))
wm=em('窗蓝',(.30,.50,1.),.28)
for i in range(2):
    for j in range(2):quad('窗格',.52,.42,(.55+.57*i,2.55,.55+.47*j),wm)
gm=em('金斑',(1,.6,.2),6);R=random.Random(4)
for i in range(16):quad('金斑',.05,.05,(-2.4+R.random()*1.9,2.5,.05+R.random()*1.1),gm)
st=p02.steam(CP+Vector((.408,.050,.106)),h=.17,w=.062,strength=.62,seed=5,n=N)
rm=next(n for n in st[0].data.materials[0].node_tree.nodes if n.type=='VALTORGB').color_ramp;rm.interpolation='EASE';rm.elements[0].position=.30;rm.elements[1].position=1.
for n_ in st[0].data.materials[0].node_tree.nodes:
    if n_.type=='TEX_NOISE':n_.inputs['Scale'].default_value=1.25;n_.inputs['Detail'].default_value=2.;n_.inputs['Distortion'].default_value=.6

D.objects['ktv_吸管'].data.resolution_u=4

hz=[o for o in S.objects if o.name.startswith('LOOK_HAZE')]
import look
hk=look.haze(.0045,box=((C.x-2.7,C.y-2.7,C.z-.46),(C.x+2.7,C.y+1.85,C.z+2.1)))
for o,ks in [(o,((1,False),(FB,True))) for o in hz]+[(hk,((1,False),(FF,True)))]:
    for f,h in ks:o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
p02.subs('12-56',cam)
