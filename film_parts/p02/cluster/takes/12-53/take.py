

import bpy,sys,os,math,random,json
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));SETS=os.path.join(HERE,'..','..','sets');sys.path.insert(0,os.path.join(HERE,'..','..','lib'));import p02
from mathutils import Vector,Matrix,Quaternion
D=bpy.data;C=bpy.context;FPS=30;sm=p02.sm
CUP=Vector((-.27,9.93,.7355));H=.0450;TEA=.0395
T=p02.times('12-53');N=T['frames'];END=N/FPS;S=p02.setup(N);EV=T['events']
T_DARK=EV['开始暗'];T_CUT=EV['热气断'];T_SINK=T_DARK+.7;T_JOLT=T_DARK+2.5

AZ0,AZ1=math.radians(-8),math.radians(-113);LENS=85
def lerp(a,b,u): return a+(b-a)*u
def orb(t):
    u=t/END;e=sm(max(0,min(1,u)))*.5+u*.5
    return lerp(AZ0,AZ1,e),math.radians(p02.path([(-1,(50,0))]+[(u_*END,(e_,0)) for u_,e_ in((0,47),(.2,33),(.4,23.5),(.6,19.5),(.8,17),(1.03,15.5))],t)[0]),lerp(.47,.365,e)
def campos(t):
    az,el,d=orb(t);return CUP+Vector((math.cos(az)*math.cos(el)*d,math.sin(az)*math.cos(el)*d,H*.75+math.sin(el)*d))
ts=[-1+.5*i for i in range(int((END+2)/.5)+1)]
def fpt(t):
    az,el,d=orb(t);k=lerp(.004,.012,sm(t/END));return CUP+Vector((math.cos(az)*k,math.sin(az)*k,TEA))
cam=p02.cam(N,[(t,tuple(campos(t))) for t in ts],[(t,tuple(CUP+Vector((0,0,lerp(.030,.0345,sm(t/END)))))) for t in ts],lens=LENS,shake=.42,seed=13);cam.data.clip_start=.02

class E:
    def __init__(s,nt,so): s.nt=nt;s.s=so
    def op(s,o,*a,r=False):
        n=s.nt.nodes.new('ShaderNodeMath');n.operation=o
        for i,x in enumerate(((a[0],s) if r else (s,)+a)):
            if isinstance(x,E): s.nt.links.new(x.s,n.inputs[i])
            else: n.inputs[i].default_value=x
        return E(s.nt,n.outputs[0])
    def __add__(s,o): return s.op('ADD',o)
    __radd__=__add__
    def __mul__(s,o): return s.op('MULTIPLY',o)
    __rmul__=__mul__
    def __sub__(s,o): return s.op('SUBTRACT',o)
    def __rsub__(s,o): return s.op('SUBTRACT',o,r=True)
    def __truediv__(s,o): return s.op('DIVIDE',o)
    def sin(s): return s.op('SINE')
    def cos(s): return s.op('COSINE')
    def exp(s): return s.op('EXPONENT',r=False) if False else s.op('POWER',math.e,r=True)
    def clamp(s): return s.op('MAXIMUM',0.).op('MINIMUM',1.)
    def ss(s,a,b):
        n=s.nt.nodes.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';s.nt.links.new(s.s,n.inputs[0]);n.inputs[1].default_value=a;n.inputs[2].default_value=b;return E(s.nt,n.outputs[0])
def mat(name):
    m=D.materials.new(name);m.use_nodes=True;m.node_tree.nodes.clear();return m,m.node_tree
def val(nt,ks,lin=True):
    n=nt.nodes.new('ShaderNodeValue');so=n.outputs[0]
    for t,v in ks: so.default_value=v;so.keyframe_insert('default_value',frame=1+t*FPS)
    if lin:
        for l in nt.animation_data.action.layers:
            for st in l.strips:
                for cb in st.channelbags:
                    for fc in cb.fcurves:
                        if fc.data_path==so.path_from_id('default_value'):
                            for k in fc.keyframe_points:k.interpolation='LINEAR'
    return E(nt,so)
def pbsdf(nt,**k):
    b=nt.nodes.new('ShaderNodeBsdfPrincipled')
    for a,v in k.items():
        s=b.inputs[a.replace('_',' ')]
        if isinstance(v,E): nt.links.new(v.s,s)
        elif hasattr(v,'links'): nt.links.new(v,s)
        else: s.default_value=v
    return b
def outp(nt,sh,): o=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(sh,o.inputs[0]);return o
def mixc(nt,f,a,b):
    n=nt.nodes.new('ShaderNodeMix');n.data_type='RGBA';nt.links.new(f.s,n.inputs[0])
    for x,i in((a,6),(b,7)):
        if hasattr(x,'links'): nt.links.new(x,n.inputs[i])
        else: n.inputs[i].default_value=x
    return n.outputs[2]
def noise(nt,scale,detail=3,dist=0,co='Object'):
    c=nt.nodes.new('ShaderNodeTexCoord');n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail;n.inputs['Distortion'].default_value=dist;nt.links.new(c.outputs[co],n.inputs[0]);return E(nt,n.outputs[0])
def mesh(name,v,f,m=None,smooth=True,uv=None):
    me=D.meshes.new(name);me.from_pydata([tuple(map(float,x)) for x in v],[],f);me.validate()
    if uv is not None:
        u=me.uv_layers.new()
        for l in me.loops:u.data[l.index].uv=uv[l.vertex_index]
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    o=D.objects.new(name,me);S.collection.objects.link(o)
    if m: me.materials.append(m)
    return o

def num(m,name): return next(n for n in m.node_tree.nodes if n.name==name).outputs[0]
def bring(f,cols=(),mats=()):
    with D.libraries.load(os.path.join(SETS,f)) as (s,t): t.collections=[c for c in cols if c in s.collections];t.materials=[m for m in mats if m in s.materials]
    for c in t.collections: S.collection.children.link(c)

TW=p02.dress(avoid=[(CUP.x,CUP.y,.062),(-.36,9.83,.05)]);import dress13 as Q
def off(o):
    o.hide_render=o.hide_viewport=True
    for c in o.children: off(c)
for n in('茶杯_客1','茶杯_客2'): off(D.objects[n])
bring('cup_p02.blend',('茶杯','散茶'));RT=D.objects['茶杯_根'];RT.location=CUP
a0=set(D.objects);bring('cup_p02.blend',('茶杯',));o=next(o for o in D.objects if o not in a0 and o.name.startswith('茶杯_根'));o.location=(.55,9.94,CUP.z);o.rotation_euler.z=2.1
PUL=[T_SINK+.15,T_JOLT];tm=D.objects['茶杯_茶面'].data.materials[0]
nb=p02.fbm(N,1.6,131);so=num(tm,'抖')
for i in range(0,N,4): so.default_value=max(.55,1.+.5*nb[i]);so.keyframe_insert('default_value',frame=i+1)
for i,t0 in enumerate(PUL):
    p02.key(num(tm,'圈%d半径'%(i+1)),'default_value',[(t0,0.),(t0+1.6,.055)],);p02.key(num(tm,'圈%d强度'%(i+1)),'default_value',[(0,0.),(t0-.03,0.),(t0+.04,(.00007,.00015)[i]),(t0+.8,(.00002,.00005)[i]),(t0+1.6,0.)])
def floaty(o,a,r,rot,seed,dz=0.,drift=.25,sink=False):
    n=[p02.fbm(N,.22,seed+i) for i in range(3)];q=[p02.fbm(N,2.4,seed+9+i,2) for i in range(3)];o.rotation_mode='XYZ'
    for f in range(1,N+1,2):
        i=f-1;t=i/FPS;aa=a+drift*t/END+.16*n[0][i];rr=r+.0010*n[1][i];kick=max([0]+[math.exp(-(t-p-.25)*2.2)*math.sin((t-p-.25)*13) if t>p+.25 else 0 for p in PUL])

        dn=sm((t-T_SINK)/4.3) if sink else 0.;zz=lerp(TEA+dz+(.00012*q[0][i]+.0006*kick)*(1-dn),.0245,dn)
        o.location=Vector((lerp(rr*math.cos(aa),-.0095*math.cos(AZ1),dn),lerp(rr*math.sin(aa),-.0095*math.sin(AZ1),dn),zz));o.rotation_euler=(rot[0]+(.028*q[1][i]+.10*kick)*(1-dn)+.45*math.sin(dn*5.)*(1-dn*.5),rot[1]+.028*q[2][i],rot[2]+.5*t/END+.3*n[2][i])
        o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
azE=AZ1;O=D.objects
floaty(O['茶杯_茉莉大'],azE+.9,.0100,(.10,-.06,.3),300,.0008,.25,True);floaty(O['茶杯_茉莉小'],azE+math.pi-1.0,.0180,(-.16,.12,1.9),340,.0006)
floaty(O['茶杯_漂叶1'],azE+math.pi-.35,.0205,(0,0,azE+4.5),380,.0001);floaty(O['茶杯_漂叶2'],azE+.75,.0215,(.1,0,azE+2.2),420,.0001,.18);floaty(O['茶杯_漂瓣'],azE-1.0,.0195,(0,0,.4),460,.0003,.2)

R=random.Random(77);CH=math.radians(-68)
Q.put('cigarette_pack',(-.386,9.826,CUP.z-.0005),.75,['pack_main','foil','cigarettes'])
G=2048;ext=.5;px=ext/G;gy,gx=np.mgrid[0:G,0:G].astype(np.float32);gx=(gx-G/2)*px;gy=(gy-G/2)*px;rng=np.random.default_rng(53)
fq=np.hypot(np.fft.fftfreq(G,px)[:,None],np.fft.fftfreq(G,px)[None])
def nz(mm):
    a=np.fft.ifft2(np.fft.fft2(rng.standard_normal((G,G)))*np.exp(-(fq*mm*.001)**2*3)).real;a/=a.std();return np.clip(.5+a*.22,0,1).astype(np.float32)
n30,n8,n2=nz(30),nz(8),nz(2);col=np.zeros((G,G,3),np.float32);al=np.zeros((G,G),np.float32)
def over(a,c):
    global al
    a=np.clip(a,0,1);col[:]=col*(1-a[...,None])+np.array(c,np.float32)*a[...,None];al=1-(1-al)*(1-a)
for x0,y0,r,k in((.054,.041,.0160,.8),(.061,.048,.0163,.45),(-.071,.034,.0158,.6),(.030,-.078,.0162,.55),(.043,-.040,.0160,.9)):
    d=np.hypot(gx-x0,gy-y0)+(n8-.5)*.0010;w=.0005+.0010*n30;over(np.exp(-((d-r)/w)**2)*k*np.clip(n8*1.8-.25,0,1)+np.clip((r-d)/.002,0,1)*.07*n8,(.045,.018,.007))
buf=np.zeros((G,G,4),np.float32);buf[...,:3]=np.clip(col/np.maximum(al,1e-4)[...,None],0,1);buf[...,3]=al;im=D.images.new('桌面旧痕',G,G,alpha=True);im.alpha_mode='CHANNEL_PACKED';im.colorspace_settings.name='Non-Color';im.pixels.foreach_set(buf.ravel());im.update();im.pack()
m,nt=mat('桌面旧痕_水');tx=nt.nodes.new('ShaderNodeTexImage');tx.image=im;tx.extension='CLIP';b=pbsdf(nt,Base_Color=tx.outputs[0],Roughness=.24,Alpha=tx.outputs[1]);outp(nt,b.outputs[0]);q=ext/2
o=mesh('桌面旧痕',[(-q,-.16,0),(q,-.16,0),(q,q,0),(-q,q,0)],[(0,1,2,3)],m,uv=[(0,.5-.16/ext),(1,.5-.16/ext),(1,1),(0,1)]);o.location=(CUP.x,CUP.y,.73518);o.visible_shadow=False
m,nt=mat('水');b=pbsdf(nt,Base_Color=(.93,.80,.55,1),Roughness=.02,IOR=1.33,Transmission_Weight=1.);t=nt.nodes.new('ShaderNodeBsdfTransparent');lp=nt.nodes.new('ShaderNodeLightPath');x=nt.nodes.new('ShaderNodeMixShader');nt.links.new(lp.outputs['Is Shadow Ray'],x.inputs[0]);nt.links.new(b.outputs[0],x.inputs[1]);nt.links.new(t.outputs[0],x.inputs[2]);outp(nt,x.outputs[0]);WAT=m
V=[];F=[]
for i in range(26):
    if i<8: a=R.uniform(CH-.5,CH+.8);r=R.uniform(.034,.050)
    else: a=R.uniform(0,6.28);r=R.uniform(.036,.12)
    s=R.choice((.0006,.0009,.0013,.0021));ex=R.uniform(.8,1.3);b0=len(V)
    for u in range(7): V+=[(r*math.cos(a)+s*ex*math.cos(u/6*1.571)*math.cos(v*.3927),r*math.sin(a)+s*math.cos(u/6*1.571)*math.sin(v*.3927)*(1+.12*math.sin(3*v+i)),.38*s*math.sin(u/6*1.571)) for v in range(16)]
    F+=[(b0+u*16+v,b0+u*16+(v+1)%16,b0+u*16+16+(v+1)%16,b0+u*16+16+v) for u in range(6) for v in range(16)]
o=mesh('桌上的水珠',V,F,WAT);o.location=CUP+Vector((0,0,-.0004))
V=[];F=[];nj=220
for j in range(nj):
    a=-2.2+4.4*j/nj;w=.0011*max(.03,math.sin(math.pi*j/(nj-1)))**.4*(1+.4*math.sin(a*7)+.25*math.sin(a*23))
    for q in range(7): V.append(((.0170+w*(q/3-1))*math.cos(a),(.0170+w*(q/3-1))*math.sin(a),.00032*(1-(q/3-1)**2)))
F=[(j*7+q,j*7+q+1,(j+1)*7+q+1,(j+1)*7+q) for j in range(nj-1) for q in range(6)];o=mesh('杯底水印',V,F,WAT);o.location=CUP+Vector((.017,-.010,-.0004));o.rotation_euler.z=-.6
for i in range(5):
    a,r=R.gauss(1.1,.35),R.gauss(.066,.012);o=O['散茶叶%d'%i];o.location=CUP+Vector((r*math.cos(a),r*math.sin(a),0));o.rotation_euler.z=R.uniform(0,6.28)
o=O['散茉莉'];o.rotation_euler=(.20,-.14,1.);M_=o.rotation_euler.to_matrix();o.location=CUP+Vector((.060*math.cos(CH+.75),.060*math.sin(CH+.75),-min((M_@v.co).z for v in o.data.vertices)-.0004))

K,W=p02.film(cam,focus=[(1+t*FPS,tuple(fpt(t))) for t in ts if 0<=t<=END],n=N,depth=.06,fill=.012,skip=('茶','茉莉','旧痕','水','倒影'));fl=p02.fbm(N,5,71,2)
for d,lo in((K.data,.42),(W.data,1.6)):
    e0=d.energy*(.55 if d is K.data else .22)
    for f in range(1,N+1,3): d.energy=e0*(1-(1-lo)*sm(((f-1)/FPS-T_DARK)/4.6))*(1+.05*fl[f-1]);d.keyframe_insert('energy',frame=f)
for q in list(S.objects):
    if q.type=='LIGHT' and q.name.startswith('日光灯光') and not q.data.animation_data: e1=q.data.energy;p02.key(q.data,'energy',[(0,e1),(T_DARK-2.,e1),(T_DARK+2.5,e1*.06),(END,e1*.06)])
for q in D.materials['旧瓷杯'].node_tree.nodes:
    if q.type=='BSDF_PRINCIPLED':
        q.inputs['Subsurface Weight'].default_value=.62
        q.inputs['Subsurface Scale'].default_value=.0019;q.inputs['Subsurface Radius'].default_value=(1.,.84,.66)
        for l in list(q.inputs['Roughness'].links): q.id_data.links.remove(l)
        q.inputs['Roughness'].default_value=.10
d=D.lights.new('杯后右','SPOT');d.color=(1.,.85,.64);d.spot_size=math.radians(24);d.spot_blend=1.;d.shadow_soft_size=.03;o=D.objects.new('杯后右',d);S.collection.objects.link(o);o.location=CUP+Vector((.50,.30,.42));o.rotation_euler=(CUP+Vector((.02,0,.028))-o.location).to_track_quat('-Z','Y').to_euler();o.visible_volume_scatter=False
p02.key(d,'energy',[(0,0.),(T_DARK-2.,0.),(T_DARK+3.,9.),(END,9.)])

d=D.lights.new('擦桌暖光','SPOT');d.color=(1.,.66,.42);d.spot_size=math.radians(75);d.spot_blend=1.;d.shadow_soft_size=.05;o=D.objects.new('擦桌暖光',d);S.collection.objects.link(o);o.location=CUP+Vector((-.80,.42,.30));o.rotation_euler=(CUP+Vector((.05,.12,0))-o.location).to_track_quat('-Z','Y').to_euler();o.visible_volume_scatter=False
rc=D.collections.new('只照桌面');[rc.objects.link(D.objects[n]) for n in('桌板','散茉莉')];o.light_linking.receiver_collection=rc
p02.key(d,'energy',[(0,0.),(T_DARK-2.,0.),(T_DARK+3.,16.),(END,16.)])

def glaze():
    m,nt=mat('倒影釉光');L=nt.links.new;em=nt.nodes.new('ShaderNodeEmission');em.inputs[0].default_value=(1.,.96,.90,1)
    ge=nt.nodes.new('ShaderNodeNewGeometry');lp=nt.nodes.new('ShaderNodeLightPath');a=nt.nodes.new('ShaderNodeVectorMath');a.operation='SCALE';L(ge.outputs['Incoming'],a.inputs[0]);L(lp.outputs['Ray Length'],a.inputs['Scale'])
    b=nt.nodes.new('ShaderNodeVectorMath');b.operation='ADD';L(ge.outputs['Position'],b.inputs[0]);L(a.outputs[0],b.inputs[1]);c=nt.nodes.new('ShaderNodeVectorMath');c.operation='DISTANCE';L(b.outputs[0],c.inputs[0]);c.inputs[1].default_value=CUP+Vector((0,0,.028));z=nt.nodes.new('ShaderNodeSeparateXYZ');L(b.outputs[0],z.inputs[0])
    k=E(nt,c.outputs['Value']).op('LESS_THAN',.040)*E(nt,z.outputs[2]).op('GREATER_THAN',CUP.z+.004)
    L((k*val(nt,[(0,0.),(T_DARK-2.,0.),(T_DARK+2.5,15.),(END,15.)])).s,em.inputs[1]);outp(nt,em.outputs[0])
    o=mesh('倒影釉光',[(-.006,0,-.004),(.006,0,-.004),(.004,0,.034),(-.004,0,.034)],[(0,1,2,3)],m);o.visible_camera=o.visible_diffuse=o.visible_shadow=o.visible_transmission=o.visible_volume_scatter=False
    for i in range(int(END*2)+1):
        aa=lerp(orb(i/2)[0],AZ1,.35)+math.radians(82);o.location=CUP+Vector((math.cos(aa)*.085,math.sin(aa)*.085,.002));o.rotation_euler.z=aa+math.pi/2;o.keyframe_insert('location',frame=1+i*15);o.keyframe_insert('rotation_euler',frame=1+i*15)
glaze()
d=D.lights.new('茶面上的光','SPOT');d.color=(1.,.80,.52);d.spot_blend=.6;d.shadow_soft_size=.012;s1=D.objects.new('茶面上的光',d);S.collection.objects.link(s1);s1.visible_volume_scatter=False;s1.location=CUP+Vector((.13,.34,1.0));s1.rotation_euler=(CUP+Vector((0,0,TEA))-s1.location).to_track_quat('-Z','Y').to_euler()
p02.key(d,'energy',[(0,17.),(T_DARK,17.),(T_DARK+4.,19.),(END,18.)]);p02.key(d,'spot_size',[(0,math.radians(7.)),(T_DARK,math.radians(7.)),(T_DARK+4.,math.radians(4.8)),(END,math.radians(4.6))])

import tea
tea.steam(tuple(CUP+Vector((0,0,TEA+.001))),h=.13,w=.024,speed=.12,gain=.30,layers=3,n=N,cam=cam,off=(T_CUT,T_CUT+.9),seed=5)
for m in D.materials:
    if m.name.startswith('热气') and m.node_tree:
        for q in m.node_tree.nodes:
            if q.type=='BSDF_TRANSLUCENT': q.inputs['Color'].default_value=(.66,.84,1.,1)

m,nt=mat('倒影里的灯管');L=nt.links.new;em=nt.nodes.new('ShaderNodeEmission');em.inputs[0].default_value=(.80,.95,1.,1)
ge=nt.nodes.new('ShaderNodeNewGeometry');lp=nt.nodes.new('ShaderNodeLightPath');vm=nt.nodes.new('ShaderNodeVectorMath');vm.operation='SCALE';L(ge.outputs['Incoming'],vm.inputs[0]);L(lp.outputs['Ray Length'],vm.inputs['Scale'])
v2=nt.nodes.new('ShaderNodeVectorMath');v2.operation='ADD';L(ge.outputs['Position'],v2.inputs[0]);L(vm.outputs[0],v2.inputs[1]);v3=nt.nodes.new('ShaderNodeVectorMath');v3.operation='DISTANCE';L(v2.outputs[0],v3.inputs[0]);v3.inputs[1].default_value=CUP+Vector((0,0,TEA))
near=E(nt,v3.outputs['Value']).op('LESS_THAN',.0325)
fk=val(nt,[(i/FPS,(1+.07*fl[i])*lerp(1.,.7,sm((i/FPS-T_DARK)/3))) for i in range(0,N,3)]);oi=nt.nodes.new('ShaderNodeObjectInfo');sc=nt.nodes.new('ShaderNodeSeparateColor');L(oi.outputs['Color'],sc.inputs[0]);L((fk*near*E(nt,sc.outputs[0])).s,em.inputs[1]);outp(nt,em.outputs[0])
for tt_,pw in ((.05*END,46.),(.2*END,38.),(.37*END,27.),(.54*END,16.),(.7*END,8.),(.83*END,5.),(.967*END,3.6)):
    az,el,_=orb(tt_);d0=Vector((-math.cos(az)*math.cos(el),-math.sin(az)*math.cos(el),math.sin(el)))
    for dz,w,h in ((.055,.46,.026),(-.055,.46,.020)):
        q=(-d0).to_track_quat('Z','Y');o=mesh('倒影灯管',[(-w/2,-h/2,0),(w/2,-h/2,0),(w/2,h/2,0),(-w/2,h/2,0)],[(0,1,2,3)],m);o.location=CUP+d0*1.55+Vector((0,0,TEA))+q@Vector((0,dz,0));o.rotation_euler=q.to_euler()
        o.color=(pw,0,0,1);o.visible_camera=False;o.visible_diffuse=False;o.visible_shadow=False;o.visible_transmission=False;o.visible_volume_scatter=False

az,el,_=orb(END-1.);az-=math.radians(8.);el+=math.radians(1.);d0=Vector((-math.cos(az)*math.cos(el),-math.sin(az)*math.cos(el),math.sin(el)));m,nt=mat('倒影里的长灯');em=nt.nodes.new('ShaderNodeEmission');em.inputs[0].default_value=(.86,.95,.93,1);nt.links.new(val(nt,[(0,0.),(T_DARK-2.,0.),(T_DARK+2.5,1.1),(END,1.)]).s,em.inputs[1]);outp(nt,em.outputs[0])
q=(-d0).to_track_quat('Z','Y');o=mesh('倒影长灯',[(-.012,-.22,0),(.012,-.22,0),(.012,.22,0),(-.012,.22,0)],[(0,1,2,3)],m);o.location=CUP+d0*1.55;o.rotation_euler=q.to_euler();o.visible_camera=o.visible_diffuse=o.visible_shadow=o.visible_transmission=o.visible_volume_scatter=False
p02.subs('12-53',cam)
