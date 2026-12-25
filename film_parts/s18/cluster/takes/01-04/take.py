

import bpy,sys,os,math,random
import numpy as np
LIB=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','lib');sys.path.insert(0,LIB)
import fx01 as fx,text3d as T,dress_street as ds,look
from mathutils import Vector as V,Matrix
from mathutils.bvhtree import BVHTree
D=bpy.data;pi=math.pi;N=420;R=random.Random(104)
S=fx.init(N,ev=.6)
HC=next((c for c in D.collections if c.get('hero') and any(o.get('hero_part')=='HEARSE_ROOT' for o in c.all_objects) and not c.name.endswith('LOD')),None);HERO=HC is not None
fx.hide('metal_trash_can*','BENZ')
L_=lambda a,b,t:a+(b-a)*t
RA,FA=2.30,-1.40
def inp(m,**k):
    i=fx.bsdf(D.materials[m]).inputs
    for a,b in k.items():i[a.replace('_',' ')].default_value=b
    return i

if 'H_landau' in D.materials:
    m=D.materials['H_paint'];nt=m.node_tree;b=fx.bsdf(m)
    for l in list(nt.links):
        if l.to_node==b and l.to_socket.name in('Base Color','Coat Weight'):nt.links.remove(l)
    for k,v in{'Base Color':(.0012,.0013,.0016,1),'Roughness':.16,'Specular IOR Level':.5,'Coat Weight':1,'Coat Roughness':.03,'Coat IOR':1.6}.items():b.inputs[k].default_value=v

    tc=nt.nodes.new('ShaderNodeTexCoord');nz=nt.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=9;nz.inputs['Detail'].default_value=1
    bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.02;bp.inputs['Distance'].default_value=.003
    nt.links.new(tc.outputs['Object'],nz.inputs[0]);nt.links.new(nz.outputs[0],bp.inputs['Height']);nt.links.new(bp.outputs[0],b.inputs['Coat Normal'])

    g_=nt.nodes;gl_=nt.links;sx_=g_.new('ShaderNodeSeparateXYZ');gl_.new(tc.outputs['Object'],sx_.inputs[0]);n2=g_.new('ShaderNodeTexNoise');n2.inputs['Scale'].default_value=7;n2.inputs['Detail'].default_value=9;n2.inputs['Roughness'].default_value=.68;gl_.new(tc.outputs['Object'],n2.inputs[0])
    a_=g_.new('ShaderNodeMath');a_.operation='MULTIPLY_ADD';a_.inputs[1].default_value=.55;gl_.new(n2.outputs[0],a_.inputs[0]);gl_.new(sx_.outputs[2],a_.inputs[2])
    mg=g_.new('ShaderNodeMapRange');gl_.new(a_.outputs[0],mg.inputs[0]);mg.inputs[1].default_value=.96;mg.inputs[2].default_value=.62;mg.inputs[3].default_value=0;mg.inputs[4].default_value=.75
    mc=g_.new('ShaderNodeMix');mc.data_type='RGBA';gl_.new(mg.outputs[0],mc.inputs[0]);mc.inputs[6].default_value=(.0012,.0013,.0016,1);mc.inputs[7].default_value=(.055,.048,.040,1);gl_.new(mc.outputs[2],b.inputs['Base Color'])
    iv=g_.new('ShaderNodeMath');iv.operation='SUBTRACT';iv.inputs[0].default_value=1;gl_.new(mg.outputs[0],iv.inputs[1]);gl_.new(iv.outputs[0],b.inputs['Coat Weight'])
    rr=g_.new('ShaderNodeMath');rr.operation='MULTIPLY_ADD';rr.inputs[1].default_value=.6;rr.inputs[2].default_value=.16;gl_.new(mg.outputs[0],rr.inputs[0]);gl_.new(rr.outputs[0],b.inputs['Roughness'])
    inp('H_landau',Roughness=.3)
    for n,e in(('H_tail',5.),('H_tailbar',9.)):
        i=inp(n,Emission_Strength=e);i['Emission Color'].default_value=(1,.02,.008,1)

def glossy_only(o):o.visible_camera=False;o.visible_diffuse=False;o.visible_shadow=False;o.visible_transmission=False;o.visible_volume_scatter=False
def emit(name,col,st):
    m=D.materials.new(name);m.use_nodes=True;n=m.node_tree;n.nodes.clear();e=n.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(*col,1);e.inputs[1].default_value=st
    n.links.new(e.outputs[0],n.nodes.new('ShaderNodeOutputMaterial').inputs[0]);return m
def strip(name,a,b,w,col,st,move=0):
    a,b=V(a),V(b);d=(b-a).normalized();u=d.cross(V((1,0,0))).normalized()*w/2
    me=D.meshes.new(name);me.from_pydata([a-u,b-u,b+u,a+u],[],[(0,1,2,3)]);me.materials.append(emit(name,col,st));o=fx.link(D.objects.new(name,me));glossy_only(o)
    if move:fx.key(o,'location',[(1,0),(N,move)],1,'LINEAR')
strip('ST_long1',(-5.2,-9,3.0),(-5.2,12,3.0),.5,(1,.70,.42),.10)
bulbs=[emit(f'BULB{i}',c,st) for i,(c,st) in enumerate((((1,.03,.02),20),((1,.42,.08),17),((.04,.85,.12),13),((.06,.16,1),20),((1,.62,.25),17)))]
for i in range(26):
    y=-8+i*.72;me=D.meshes.get(f'BB{i%5}')
    if not me:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,radius=.032);q=bpy.context.object;me=q.data;me.name=f'BB{i%5}';me.materials.append(bulbs[i%5]);D.objects.remove(q)
    o=fx.link(D.objects.new(f'BB_{i}',me));o.location=(-4.4,y,1.9+.22*abs(math.sin(y*.9)));glossy_only(o)

P0,P1,PH=8.3,9.5,.034
def bumpz(y):
    return PH*fx.smooth((y-P0+.16)/.16)*fx.smooth((P1+.16-y)/.16)
def travel(D_,stop,end,p=1.6):
    def g(f):
        u=(f-1)/(stop-1)
        if u>=1:return end
        return end+D_*(1-u)**p if u>=0 else end+D_*(1-p*u)
    return g
yH=travel(16,150,0.);yE=travel(17,172,8.75);yF=travel(22,190,15.1)
def lane(yf,x0,end,dx,span):
    x=lambda f:x0+dx*fx.smooth((yf(f)-end)/span)
    def yaw(f):
        a,b=x(f+1)-x(f-1),yf(f+1)-yf(f-1)
        return math.atan2(a,-b) if abs(b)>1e-5 else 0.
    return x,yaw
xH,wH=lane(yH,0,0,1.6,12);xE,wE=lane(yE,.12,8.75,1.7,12);xF,wF=lane(yF,.05,15.1,1.9,12)
def springs(yf,ya,yb,w,z,static,kb,stop=None,sub=12):
    """render script"""
    pos=list(static);vel=[0.,0.];out={}
    for f in range(-40,N+3):
        for k in range(sub):
            t=f+k/sub;acc=(yf(t+1)-2*yf(t)+yf(t-1))*900;acc=max(-.5,min(3.2,acc)) if yf(t)-yf(N)>.002 else 0
            tg=(static[0]+bumpz(yf(t)+ya)-kb*acc,static[1]+bumpz(yf(t)+yb)+kb*acc*1.2)
            for i in(0,1):
                vel[i]+=(-(w[i]**2)*(pos[i]-tg[i])-2*z[i]*w[i]*vel[i])/30/sub;pos[i]+=vel[i]/30/sub
            if stop is not None and pos[1]<stop+bumpz(yf(t)+yb):
                pos[1]=stop+bumpz(yf(t)+yb);vel[1]=abs(vel[1])*.45
            if stop is not None and abs(yf(t)+yb-P0)<.05 and vel[1]>-.6:vel[1]-=.16
        out[f]=tuple(pos)
    return out
SAG=.138 if not HERO else .072
sH=springs(yH,FA,RA,(8.2,6.6),(.10,.055),(.050 if not HERO else .030,-SAG),.008,-SAG-.052)
sE=springs(yE,-1.5,1.5,(12,12),(.45,.45),(0,0),.0035);sF=springs(yF,-1.5,1.5,(12,12),(.45,.45),(0,0),.0035)
def E_(n,par=None):
    o=fx.link(D.objects.new(n,None));o.parent=par;o.rotation_mode='XYZ';return o
def kf(o,p,i,f,v):getattr(o,p)[i]=v;o.keyframe_insert(p,index=i,frame=f)
DO,DC=176,202
def roll(f):
    t=f-DC;r=0
    if DO<=f<DC:r=-.010*fx.smooth((f-DO)/12)+.004*fx.smooth((f-DO-12)/10)
    if t>=0:r=.008*math.exp(-t/22)*math.cos(t*.42)-.006*math.exp(-t/9)
    return r+.0016*fx.wob(f*.13,3)*min(1,abs(yH(f-1)-yH(f))*8)
def wheel(o,flat,bulge,yaxle):
    ng=D.node_groups.new('WH_'+o.name,'GeometryNodeTree');ng.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    A=ng.nodes;K=ng.links
    def n(t,**k):
        q=A.new(t)
        for a,c in k.items():setattr(q,a,c)
        return q
    def m(op,*v):
        q=n('ShaderNodeMath',operation=op)
        for i,x in enumerate(v):
            if isinstance(x,(int,float)):q.inputs[i].default_value=x
            else:K.new(x,q.inputs[i])
        return q.outputs[0]
    gi=n('NodeGroupInput');go=n('NodeGroupOutput');tr=n('GeometryNodeTransform');st=n('GeometryNodeStoreNamedAttribute',data_type='FLOAT_VECTOR',domain='POINT');st.inputs['Name'].default_value='op';p0=n('GeometryNodeInputPosition');K.new(p0.outputs[0],next(x for x in st.inputs if x.name=='Value' and x.enabled));K.new(gi.outputs[0],st.inputs['Geometry']);K.new(st.outputs[0],tr.inputs['Geometry'])
    ang=n('ShaderNodeValue');cx=n('ShaderNodeCombineXYZ');K.new(ang.outputs[0],cx.inputs[0]);K.new(cx.outputs[0],tr.inputs['Rotation'])
    fx.key(ang.outputs[0],'default_value',[(f,(34-yH(f))/.38) for f in range(0,N+2)],interp='LINEAR')
    xs=[v.co.x for v in o.data.vertices];cxx=(min(xs)+max(xs))/2
    ps=n('GeometryNodeInputPosition');sx=n('ShaderNodeSeparateXYZ');K.new(ps.outputs[0],sx.inputs[0]);x,y,z=sx.outputs
    rad=m('SQRT',m('ADD',m('MULTIPLY',y,y),m('MULTIPLY',z,z)))
    k=m('MULTIPLY',m('MINIMUM',m('MAXIMUM',m('DIVIDE',m('SUBTRACT',rad,.25),.05),0),1),m('EXPONENT',m('MULTIPLY',m('POWER',m('DIVIDE',m('ADD',z,.31),.075),2),-1)))
    nx=m('ADD',x,m('MULTIPLY',m('MULTIPLY',k,bulge),m('DIVIDE',m('SUBTRACT',x,cxx),.12)))
    low=-(.388-flat);nz=m('MAXIMUM',z,low);cb=n('ShaderNodeCombineXYZ');K.new(nx,cb.inputs[0]);K.new(y,cb.inputs[1]);K.new(nz,cb.inputs[2])
    sp=n('GeometryNodeSetPosition');K.new(tr.outputs[0],sp.inputs['Geometry']);K.new(cb.outputs[0],sp.inputs['Position']);K.new(sp.outputs[0],go.inputs[0]);o.modifiers.new('wheel','NODES').node_group=ng
    zc=.388-flat
    for f in range(0,N+2):o.location.z=zc+bumpz(yH(f)+yaxle);o.keyframe_insert('location',index=2,frame=f)
    fx.linear(o)
    return o
if HERO:
    PT={o['hero_part']:o for o in HC.all_objects if o.get('hero_part')};H=PT.__getitem__
    rt=H('HEARSE_ROOT');bd=H('HEARSE_BODY');rt.rotation_mode=bd.rotation_mode='XYZ';b0=bd.location.copy()
    for f in range(0,N+2):
        kf(rt,'location',0,f,xH(f));kf(rt,'location',1,f,yH(f)+.70);kf(rt,'rotation_euler',2,f,pi+wH(f));a,b_z=sH[f]
        kf(bd,'location',2,f,b0.z+b_z+.0004*math.sin(f*2.3));kf(bd,'rotation_euler',0,f,(a-b_z)/(RA-FA));kf(bd,'rotation_euler',1,f,-roll(f))
    fx.linear(rt);fx.linear(bd)
    for n,ya in(('FL',FA),('FR',FA),('RL',RA),('RR',RA)):
        w=H('WHEEL_'+n);w.rotation_mode='XYZ';z_=w.location.z;ho=H('STEER_'+n) if n[0]=='F' else w;zz=ho.location.z
        for f in range(0,N+2):kf(w,'rotation_euler',0,f,-(16-yH(f))/.3815);kf(ho,'location',2,f,zz+bumpz(yH(f)+ya))
        fx.linear(w);fx.linear(ho)
        kb=H('SQUASH_'+n).data.shape_keys.key_blocks['压扁'];kb.slider_max=3
        for f in range(0,N+2):kb.value=.35 if n[0]=='F' else max(1.2,min(2.8,2.0+(-SAG-sH[f][1]+bumpz(yH(f)+RA))*22));kb.keyframe_insert('value',frame=f)
        fx.linear(kb.id_data)
    hb=bd;DFL=H('DOOR_FL');DSG=-1
    def lamp(p,ks):
        if p in rt:
            for f,v in ks:rt[p]=float(v);rt.keyframe_insert(f'["{p}"]',frame=f)
    lamp('head',[(1,1)]);lamp('drl',[(1,1)]);lamp('tail',[(1,1)]);lamp('brake',[(0,0),(28,0),(31,1),(160,1),(163,0)]);lamp('cabin',[(1,0),(DO,0),(DO+3,1),(DC+14,1),(DC+60,.12)]);lamp('plate',[(1,1)]);lamp('salt',[(1,.75)]);lamp('wet',[(1,.7)]);lamp('wear',[(1,.6)]);lamp('frost',[(1,.3)])
    CC=next((c for c in D.collections if c.get('hero')=='cabin'),None)
    if CC:
        for o in CC.all_objects:
            if o.type=='LIGHT' and str(o.get('hero_part','')).startswith('DOME_LAMP'):fx.key(o.data,'energy',[(1,0),(DO,0),(DO+3,4),(DC+30,4),(DC+80,.5),(384,.5),(414,1.2)])
    TL,WN,LX=3.70,.18,.82
else:
    SH=RA-2.843;FAO=-1.36+SH
    rt=D.objects['HEARSE_ROOT'];rt.rotation_mode='XYZ';hb=E_('HBODY',rt);sh=Matrix.Translation((0,SH,0))
    for o in list(rt.children):
        if o.name.startswith('WHEEL'):o.location.y+=SH
    for n in('BODY','DOOR_FL','DOOR_FR','DOOR_REAR','hl2'):
        o=D.objects[n];o.parent=hb;o.matrix_parent_inverse=sh
    for f in range(0,N+2):
        kf(rt,'location',0,f,xH(f));kf(rt,'location',1,f,yH(f));kf(rt,'rotation_euler',2,f,wH(f));a,b_=sH[f];r=(b_-a)/(RA-FA)
        kf(hb,'rotation_euler',0,f,r);kf(hb,'rotation_euler',1,f,roll(f));kf(hb,'location',2,f,b_-RA*r+.0004*math.sin(f*2.3))
    fx.linear(rt);fx.linear(hb)
    for n,fl,bu_,ya in(('WHEEL_FL',.008,.004,FAO),('WHEEL_FR',.008,.004,FAO),('WHEEL_RL',.046,.040,RA),('WHEEL_RR',.046,.040,RA)):wheel(D.objects[n],fl,bu_,ya)
    BR=[(0,2.5),(28,2.5),(31,15),(160,15),(164,3.0),(N,3.0)]
    for n,k in(('H_tail',.6),('H_tailbar',1.)):
        i=fx.bsdf(D.materials[n]).inputs;i['Emission Color'].default_value=(1,.02,.008,1);fx.key(i['Emission Strength'],'default_value',[(f,v*k) for f,v in BR],interp='LINEAR')
    D.objects['hl2'].hide_render=True;DFL=D.objects['DOOR_FL'];DSG=-1;TL,WN,LX=3.12,-.90,.75
DFL.rotation_mode='XYZ';z0=DFL.rotation_euler[2];fx.key(DFL,'rotation_euler',[(DO,z0),(DO+11,z0+DSG*math.radians(50)),(DO+16,z0+DSG*math.radians(52)),(DC,z0)],2)
sgn=-1 if HERO else 1
def on_body(o,p):
    """render script"""
    o.parent=hb
    if HERO:o.matrix_parent_inverse=Matrix.Translation(-V(b0))@Matrix.Rotation(pi,4,'Z')@Matrix.Translation((0,-.70,0))
    o.location=p

RED=D.lights.new('REDTAIL','AREA');RED.shape='RECTANGLE';RED.size=.10;RED.size_y=.55;RED.color=(1,.025,.012);RED.spread=math.radians(150)
for i,sx in enumerate((-1,1)):
    o=fx.link(D.objects.new(f'REDTAIL{i}',RED));o.rotation_euler=(-pi/2,0,0);on_body(o,(sx*LX,TL+.09,1.0));o.visible_camera=False
fx.key(RED,'energy',[(0,1.2),(28,1.2),(31,9),(160,9),(164,2.2),(N,2.2)],interp='LINEAR')
if not HERO:
    for sx in(-1,1):
        l=fx.spot(f'H_HL{sx}',(0,0,0),(0,-9.6,-.8),46,(.84,.92,1),60,.7,.05);on_body(l,(sx*.68,-3.75,.70))
    dome=D.lights.new('DOME','POINT');dome.color=(1,.8,.55);dome.shadow_soft_size=.05;do=fx.link(D.objects.new('DOME',dome));on_body(do,(0,WN+.1,1.58))
    fx.key(dome,'energy',[(1,.0),(DO,.0),(DO+3,3),(DC+12,3),(DC+60,.25),(390,.25),(420,.5)])
dash=D.lights.new('DASH','AREA');dash.size=.4;dash.energy=.35;dash.color=(.55,.8,1);da=fx.link(D.objects.new('DASH',dash));da.rotation_euler=(-pi/2.2,0,0);on_body(da,(.35,WN-.38,1.12))
for n,yf,xf,wf,ss in(('ESC',yE,xE,wE,sE),('ESC2',yF,xF,wF,sF)):
    e=D.objects[n];q=E_(n+'_DRV');e.parent=q;e.matrix_parent_inverse=Matrix.Translation((-(0.12 if n=='ESC' else .05),-(8.05 if n=='ESC' else 14.4),0))
    for i,x in enumerate((-.78,.78)):
        l=fx.spot(f'{n}_HL{i}',(x,-2.80,.95),(x*1.1,-14,.0),46,(.84,.92,1),50,.8,.05);l.parent=q
        g0,g1=(172,192) if n=='ESC' else (190,210);fx.key(l.data,'energy',[(1,46),(g0,46),(g1,5)])
    for f in range(0,N+2):
        kf(q,'location',0,f,xf(f));kf(q,'location',1,f,yf(f));kf(q,'rotation_euler',2,f,wf(f));a,b_=ss[f];kf(q,'rotation_euler',0,f,(b_-a)/3);kf(q,'location',2,f,(a+b_)/2)
    fx.linear(q)
fx.hide('esc_hl*')

x0_,x1_=-.62,1.9;me=D.meshes.new('PLATE');e_=.012
me.from_pydata([(x0_,P0,-.03),(x1_,P0,-.03),(x1_,P1,-.03),(x0_,P1,-.03),(x0_,P0,PH-.006),(x1_,P0,PH-.006),(x1_,P1,PH-.006),(x0_,P1,PH-.006),(x0_+.006,P0+.006,PH),(x1_-.006,P0+.006,PH),(x1_-.006,P1-.006,PH),(x0_+.006,P1-.006,PH)],[],[(8,9,10,11),(4,5,9,8),(5,6,10,9),(6,7,11,10),(7,4,8,11),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
pm=fx.mat('PLATE',(.16,.13,.11),.38,1);me.materials.append(pm);nt=pm.node_tree;A_=nt.nodes;K_=nt.links;tc=A_.new('ShaderNodeTexCoord');mp=A_.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1,.12,1);K_.new(tc.outputs['Object'],mp.inputs[0])
nz=A_.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=6;nz.inputs['Detail'].default_value=10;nz.inputs['Roughness'].default_value=.7;K_.new(tc.outputs['Object'],nz.inputs[0]);n2=A_.new('ShaderNodeTexNoise');n2.inputs['Scale'].default_value=45;n2.inputs['Detail'].default_value=6;K_.new(mp.outputs[0],n2.inputs[0])
cr=A_.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].position=.40;cr.color_ramp.elements[0].color=(.20,.19,.18,1);cr.color_ramp.elements[1].position=.60;cr.color_ramp.elements[1].color=(.060,.026,.012,1);K_.new(nz.outputs[0],cr.inputs[0]);K_.new(cr.outputs[0],fx.bsdf(pm).inputs['Base Color'])
for src,tgt,lo,hi in((nz,'Metallic',1.,.1),(n2,'Roughness',.22,.62)):
    r_=A_.new('ShaderNodeMapRange');r_.inputs[1].default_value=.38;r_.inputs[2].default_value=.62;r_.inputs[3].default_value=lo;r_.inputs[4].default_value=hi;K_.new(src.outputs[0],r_.inputs[0]);K_.new(r_.outputs[0],fx.bsdf(pm).inputs[tgt])
bp=A_.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.7;bp.inputs['Distance'].default_value=.0015;K_.new(n2.outputs[0],bp.inputs['Height']);K_.new(bp.outputs[0],fx.bsdf(pm).inputs['Normal']);fx.link(D.objects.new('PLATE',me))

def wx(r,ay,side=-.81):
    """render script"""
    f=lambda q:1.6*fx.smooth(q/12);yw=math.atan2(f(r)-f(r+.05),.05);return f(r)+side*math.cos(yw)-ay*math.sin(yw)

path=[(-30,(-1.30,6.84,.25)),(1,(-1.29,6.80,.24)),(50,(-1.29,6.68,.23)),(72,(-1.29,5.95,.24)),(90,(-1.30,4.30,.27)),(110,(-1.32,2.55,.31)),(130,(-1.36,1.32,.34)),(150,(-1.40,.74,.35)),(172,(-1.41,.58,.37)),(196,(-1.38,.46,.64)),(222,(-1.35,.22,.96)),(250,(-1.40,.10,1.05)),(276,(-1.74,-.06,.95)),(290,(-2.02,.10,.80)),
      (306,(-2.28,.46,.64)),(332,(-2.46,.74,.44)),(358,(-2.62,.76,.40)),(380,(-2.34,.40,.58)),(402,(-1.72,WN-.24,1.04)),(420,(-1.36,WN-.28,1.30)),(445,(-1.05,WN-.24,1.30))]
TY=lambda f:fx.hermite([(-30,70),(150,72),(180,71),(196,69),(222,66),(248,70),(268,96),(290,129),(310,144),(332,146),(352,147),(366,143),(384,112),(402,66),(420,22),(445,10)],f)
TP=lambda f:fx.hermite([(-30,4),(172,4),(196,2),(222,0),(250,-3),(276,-9),(306,-9),(332,-6),(358,-6.5),(376,-10),(398,-5),(420,-3),(445,-4)],f)
def aim(f):
    p=fx.hermite(path,f);a,b=math.radians(TY(f)),math.radians(TP(f));k=1-fx.smooth((f-160)/36)
    if k>0:
        q=fx.smooth((f-20)/24);y1,y2=yH(f)+FA,yH(f)+RA
        w=V((wx(yH(f),FA),y1,.40)).lerp(V((wx(yH(f),RA)-.05,y2,.46)),q)-p
        a=L_(a,math.atan2(w.y,w.x)+.17*fx.smooth((f-58)/24),k);b=L_(b,math.atan2(w.z,math.hypot(w.x,w.y))+.012,k)
    return p+V((math.cos(a)*math.cos(b),math.sin(a)*math.cos(b),math.sin(b)))*2
FOC=[(1,5.8),(20,4.0),(40,3.1),(58,2.6),(72,2.1),(90,1.85),(110,1.8),(130,1.72),(150,1.65),(172,1.6),(196,1.15),(222,.95),(250,.95),(272,1.5),(300,2.8),(336,2.75),(364,2.6),(384,2.0),(404,1.0),(420,.95)]
cam=fx.camera(N,path,[(f,aim(f)) for f in range(-3,N+10,3)],lens=[(1,100),(20,92),(40,76),(58,50),(74,40),(150,37),(196,40),(246,46),(290,42),(332,45),(372,42),(420,40)],focus=FOC,fstop=6.3,shake=.55,seed=4);cam.data.dof.aperture_ratio=1.33
S.frame_set(1)

def when(yf,y):
    """render script"""
    a,b=-60.,float(N)
    for _ in range(40):
        m_=(a+b)/2
        if yf(m_)>y:a=m_
        else:b=m_
    return a
def slush():
    st=.0115;xs=np.arange(-1.30,.62,st);ys=np.arange(4.6,8.26,st);X,Y=np.meshgrid(xs,ys);h=ds._height('snow_03',X,Y,.62)
    cov=ds._sm(ds._fbm(X,Y,.75,4,31),.40,.60)*ds._sm(Y,4.6,5.3)*ds._sm(X,.60,.15);Z=-.012+cov*(.014+.030*h+.02*ds._fbm(X,Y,.3,3,33))
    tr=np.zeros_like(X);tt=np.full_like(X,1e4)
    for ay,car in((FA,0),(RA,0),(-1.5,1),(1.5,1)):
        t=np.array([when(yE if car else yH,y-ay) for y in ys]);t=np.where(t>N-1,1e4,t);c=np.array([xE(min(N,q_))-.85 if car else wx(y-ay,ay) for y,q_ in zip(ys,t)]);u=np.abs(X-c[:,None]+.008*np.sin(Y*31)) ;k=1-ds._sm(u,.108,.135);berm=np.exp(-((u-.155)/.028)**2)*.5
        groove=.82+.18*(np.abs(((X-c[:,None])/.034)%1-.5)>.17);tr=np.maximum(tr,k*groove)-berm*(tr<.05);tt=np.minimum(tt,np.where(u<.19,t[:,None],1e4))
    ny_,nx_=X.shape;co=np.stack([X,Y,Z],-1).reshape(-1,3).astype(np.float32);k=(np.arange(ny_-1)[:,None]*nx_+np.arange(nx_-1)[None]).reshape(-1);F=np.stack([k,k+1,k+nx_+1,k+nx_],-1);keep=(cov.reshape(-1)[F].max(1)>.02);F=F[keep]
    me=D.meshes.new('SLUSH');me.from_pydata(co.tolist(),[],F.tolist());me.polygons.foreach_set('use_smooth',[True]*len(F))
    dirt=np.clip(.35+.5*(1-cov)+.4*(ds._fbm(X,Y,.2,3,35)-.5),0,1)
    for n,v in(('dirt',dirt),('tr',tr),('tt',tt)):me.attributes.new(n,'FLOAT','POINT').data.foreach_set('value',v.astype(np.float32).ravel())
    me.materials.append(ds._snow_mat());o=fx.link(D.objects.new('SLUSH',me))
    ng=D.node_groups.new('SLUSH','GeometryNodeTree');ng.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');A=ng.nodes;K=ng.links
    gi=A.new('NodeGroupInput');go=A.new('NodeGroupOutput');sp=A.new('GeometryNodeSetPosition');K.new(gi.outputs[0],sp.inputs['Geometry']);K.new(sp.outputs[0],go.inputs[0])
    def at(n):
        q=A.new('GeometryNodeInputNamedAttribute');q.data_type='FLOAT';q.inputs['Name'].default_value=n;return next(x for x in q.outputs if x.name=='Attribute' and x.enabled)
    def m(op,a,b,clamp=False):
        q=A.new('ShaderNodeMath');q.operation=op;q.use_clamp=clamp
        for i,x in enumerate((a,b)):
            if isinstance(x,(int,float)):q.inputs[i].default_value=x
            else:K.new(x,q.inputs[i])
        return q.outputs[0]
    fr=A.new('GeometryNodeInputSceneTime').outputs['Frame'];p=A.new('GeometryNodeInputPosition');sx=A.new('ShaderNodeSeparateXYZ');K.new(p.outputs[0],sx.inputs[0])
    on=m('MULTIPLY',m('ADD',m('SUBTRACT',fr,at('tt')),1.2),.5,True);dz=m('MULTIPLY',m('MULTIPLY',on,at('tr')),m('MULTIPLY',m('ADD',sx.outputs[2],.006),-.86));cb=A.new('ShaderNodeCombineXYZ');K.new(dz,cb.inputs[2]);K.new(cb.outputs[0],sp.inputs['Offset']);o.modifiers.new('press','NODES').node_group=ng;return o
slush()
def fly(meshes,jobs,name):
    """render script"""
    for i,(f0,life,p,v,sz,stay) in enumerate(jobs):
        o=fx.link(D.objects.new(name,meshes[i%len(meshes)]));p,v=V(p),V(v);rs=V((R.uniform(-9,9),R.uniform(-9,9),R.uniform(-9,9)));land=None
        for f in range(int(f0),min(N+1,int(f0+life))+1):
            t=(f-f0)/30;z=p.z+v.z*t-4.9*t*t
            if z<.012 and land is None:land=t
            if land is not None and stay:t=land;z=.010
            elif land is not None:
                q=t-land;w=max(0,-(v.z-9.8*land)*.35);z=.012+max(0,w*q-4.9*q*q)
            o.location=(p.x+v.x*t,p.y+v.y*t,z);o.rotation_euler=rs*t;k=sz if stay else sz*((1-(f-f0)/(life+1))**.6);o.scale=(k,k,k);o.keyframe_insert('location',frame=f);o.keyframe_insert('scale',frame=f);o.keyframe_insert('rotation_euler',frame=f)
            if stay and land is not None:break
        fx.linear(o)
        for hv,hf in((True,0),(False,int(f0)))+(() if stay else ((True,int(f0+life)),)):o.hide_render=hv;o.keyframe_insert('hide_render',frame=hf)
def ico(name,m,n=1,j=0.):
    r=[]
    for k in range(n):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1);q=bpy.context.object;me=q.data;D.objects.remove(q);me.name=name
        for v in me.vertices:v.co=V((v.co.x*R.uniform(1-j,1+j),v.co.y*R.uniform(1-j,1+j),v.co.z*R.uniform(1-j,1+j*.3)))
        me.materials.append(m);r.append(me)
    return r
wet=fx.mat('SLUSHBIT',(.42,.45,.48),.22,trans=.35,ior=1.31);bits=ico('SLUSHBIT',wet,5,.45);jobs=[]
for ay,n in((FA,120),(RA,230)):
    for i in range(n):
        y=R.uniform(5.3,8.15);f0=when(yH,y-ay)+R.uniform(-.5,1.5);v_=(yH(f0+.5)-yH(f0-.5))*30;s_=R.choice((-1,-1,-1,1))
        jobs.append((f0,40,(wx(y-ay,ay)+s_*.12,y,.02),(s_*abs(R.gauss(.9,.55))*(1.25 if ay==RA else 1),v_*R.uniform(-.1,.55),abs(R.gauss(.95,.5))),.0022+.0075*R.random()**2.4,True))
fly(bits,jobs,'SLUSHBIT')
FS=int(when(yH,P0+.15-(RA+1.02)));print('擦地帧',FS,'过坎',[round(when(yH,a-b)) for b in(FA,RA) for a in(P1,P0)],'凯雷德',[round(when(yE,a+1.5)) for a in(P1,P0)])
sm_=emit('SPARK',(1,.40,.09),90);jobs=[]
for i in range(170):
    f0=FS+int(R.random()**1.5*11);y=P0+R.uniform(-.02,.03);vc=(yH(f0+1)-yH(f0))*30
    jobs.append((f0,R.randint(5,19),(xH(f0)+R.choice((-1,-1,-1,1))*R.uniform(.25,.72),y,PH+.012),(R.gauss(-1.0,1.3),vc*R.uniform(.1,.7)+R.gauss(.1,.7),abs(R.gauss(1.1,.9))+.15),R.uniform(.0014,.0042),False))
fly(ico('SPARK',sm_),jobs,'SPK')
ld=D.lights.new('SPKL','POINT');ld.color=(1,.45,.12);ld.shadow_soft_size=.05;lo=fx.link(D.objects.new('SPKL',ld));lo.location=(xH(FS+3)-.6,P0-.05,.07)
fx.key(ld,'energy',[(FS-1,0),(FS,9),(FS+2,3),(FS+4,11),(FS+7,4),(FS+12,0)],interp='LINEAR')
wa=fx.mat('DRIP',(.9,.92,.95),.02,trans=1.,ior=1.33);jobs=[]
for x,y,p in((-.80,RA-.66,19),(-.72,RA-.52,27),(-.62,TL-.2,33)):
    f=156+R.randint(0,14)
    while f<262:jobs.append((f,8,(x+R.uniform(-.004,.004),y,.20),(0,0,0),.0042,False));f+=p+R.randint(-4,5)
fly(ico('DRIP',wa),jobs,'DRIP')

EXX=-.52
ex=[(f,(xH(f)+EXX,yH(f)+TL+.08,.22)) for f in list(range(-90,151,6))+[N+1]]
fx.steam(ex,N,direction=(-.35,1,.05),speed=.7,rise=.26,size=(.04,.50),life=76,rate=3,density=.42,seed=2,name='EXH')
fx.steam((-.60,TL+.12,.22),240,direction=(-.8,.25,.10),speed=.42,rise=.20,size=(.05,.42),life=54,rate=4,density=.36,seed=5,start=150,name='EXH2')

walk=D.objects['walk'];dg=bpy.context.evaluated_depsgraph_get();bv=BVHTree.FromObject(walk,dg);im=walk.matrix_world.inverted()
def gz(x,y):
    h=bv.ray_cast(im@V((x,y,1)),V((0,0,-1)));return (walk.matrix_world@h[0]).z if h[0] else .15
P=[]
def stride(pts,frames,side,vary=.05):
    """render script"""
    seg=[(V(pts[i]),V(pts[i+1])) for i in range(len(pts)-1)];L=[(b-a).length for a,b in seg];tot=sum(L);n=len(frames)
    for k,f in enumerate(frames):
        s=side if k%2==0 else -side;u=tot*k/(n-1)+(-.05 if s<0 else .03);u=max(0,min(tot,u));q=u
        for (a,b),l in zip(seg,L):
            if q<=l+1e-6:break
            q-=l
        d=(b-a).normalized();p=a+d*q;nrm=V((-d.y,d.x));p=p+nrm*s*.115;h=math.atan2(d.y,d.x)+(-.16*s)+R.uniform(-vary,vary)
        if s<0:h-=.12
        P.append((p.x,p.y,h,s,f,1. if s>0 else .62,0 if s>0 else .09))
OUT=[258,273,287,303,317,333,347];BACK=[372,388,402,417]
stride([(-1.80,WN-1.0),(-2.75,.36),(-4.45,1.72)],OUT,1)
P.append((-4.86,1.98,2.55,1,350,1.,0));P.append((-4.74,2.17,2.60,-1,359,1.,0))
stride([(-4.10,1.62),(-2.95,1.05),(-1.55,WN+.55)],BACK,1)

for a,c in(((-1.8,3.3),(-4.7,2.5)),((-2.2,3.6),(-4.8,2.7)),((-1.75,2.7),(-4.6,2.25)),((-3.1,3.6),(-4.8,2.6))):
    L=(V(c)-V(a)).length;stride([a,c],[-200]*max(3,int(L/.62)),R.choice((1,-1)),.25)
for i in range(16):P.append((R.gauss(-4.55,.2),R.gauss(2.95,.25),R.uniform(0,6.28),R.choice((1,-1)),-200,R.uniform(.5,.9),0))
def sole(u,v,s):
    """render script"""
    def ell(u0,v0,a,b):
        k=math.hypot((u-u0)/a,(v-v0)/b);return (k-1)*min(a,b)
    ball=ell(.052,.004,.098,.050);heel=max(abs(u+.108)-.034,abs(v)-.036,ell(-.108,0,.046,.042));return min(ball,heel)
x0,x1,y0,y1,st=-4.95,-1.5,-3.1,3.6,.0135;nx=int((x1-x0)/st);ny=int((y1-y0)/st)
vs=[];dA=[];tA=[];wA=[];cell={}
for i,p in enumerate(P):
    for a in range(-1,2):
        for c in range(-1,2):cell.setdefault((int(p[0]//.3)+a,int(p[1]//.3)+c),[]).append(p)
for j in range(ny+1):
    y=y0+j*st
    for i in range(nx+1):
        x=x0+i*st;vs.append((x,y,0));best=(.05,1e5,0)
        for p in cell.get((int(x//.3),int(y//.3)),()):
            dx,dy=x-p[0],y-p[1];co,si=math.cos(p[2]),math.sin(p[2]);u=dx*co+dy*si;v=(-dx*si+dy*co)*p[3]
            if p[6] and u<-.05:u=min(-.05,u+p[6]*.7) if u>-.05-p[6]*.7 else u+p[6]*.7
            d=sole(u,v,p[3])
            if d<.012 and (best[0]>=.012 or p[4]<best[1]) or (d<best[0] and best[0]>=.012):best=(d,p[4]+max(0,(u+.14)*16),p[5])
        dA.append(best[0]);tA.append(best[1]);wA.append(best[2])
vs=[(x,y,gz(x,y)+.0022) for x,y,_ in vs];W=nx+1
me=D.meshes.new('FROST');me.from_pydata(vs,[],[(j*W+i,j*W+i+1,(j+1)*W+i+1,(j+1)*W+i) for j in range(ny) for i in range(nx)])
for n,arr in(('fd',dA),('ft',tA),('fw',wA)):me.attributes.new(n,'FLOAT','POINT').data.foreach_set('value',arr)
fo=fx.link(D.objects.new('FROST',me));fm=fx.mat('FROST',(.74,.82,.95),.42);me.materials.append(fm);nt=fm.node_tree;A=nt.nodes;L=nt.links
def nd(t,**k):
    n=A.new(t)
    for a,c in k.items():setattr(n,a,c)
    return n
def M(op,a,c=None,e=None):
    n=nd('ShaderNodeMath',operation=op)
    for i,x in enumerate((a,c,e)):
        if x is None:continue
        if isinstance(x,(int,float)):n.inputs[i].default_value=x
        else:L.new(x,n.inputs[i])
    return n.outputs[0]
def sm(x,a,c,lo=0,hi=1):
    n=nd('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');L.new(x,n.inputs[0]);n.inputs[1].default_value,n.inputs[2].default_value,n.inputs[3].default_value,n.inputs[4].default_value=a,c,lo,hi;return n.outputs[0]
def noise(sc,det=4):
    n=nd('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;L.new(ge.outputs['Position'],n.inputs[0]);return n.outputs[0]
ge=nd('ShaderNodeNewGeometry');at=lambda n:nd('ShaderNodeAttribute',attribute_name=n).outputs['Fac']
fr=nd('ShaderNodeValue');fx.key(fr.outputs[0],'default_value',[(0,0),(N+1,N+1)],interp='LINEAR')
fine=noise(420,3);mid=noise(38);big=noise(2.2)
inside=sm(M('ADD',at('fd'),M('MULTIPLY',M('SUBTRACT',mid,.5),.014)),.003,-.006)
on=sm(M('SUBTRACT',fr.outputs[0],at('ft')),0,3)
pr=M('MULTIPLY',M('MULTIPLY',inside,on),at('fw'))
cov=M('MULTIPLY',sm(M('ADD',fine,M('MULTIPLY',M('SUBTRACT',mid,.5),.5)),.38,.60),sm(big,.25,.55,.45,.92))
edge=nd('ShaderNodeSeparateXYZ');L.new(ge.outputs['Position'],edge.inputs[0])
fade=M('MULTIPLY',M('MULTIPLY',sm(edge.outputs[1],y0,y0+.9),sm(edge.outputs[1],y1,y1-.9)),sm(edge.outputs[0],x0,x0+.25))
al=M('MULTIPLY',M('MULTIPLY',cov,fade),M('SUBTRACT',1,pr));L.new(al,fx.bsdf(fm).inputs['Alpha'])
bu=nd('ShaderNodeBump');bu.inputs['Strength'].default_value=.6;bu.inputs['Distance'].default_value=.002;L.new(al,bu.inputs['Height']);L.new(bu.outputs[0],fx.bsdf(fm).inputs['Normal'])

wm=emit('CRACK',(1,.56,.22),30)
for a,b_ in(((-5.484,2.958,.18),(-5.484,2.972,2.30)),((-5.484,1.97,.166),(-5.484,2.95,.180))):
    me=D.meshes.new('CRACK');me.from_pydata([(a[0],a[1],a[2]),(a[0],b_[1],a[2]),(a[0],b_[1],b_[2]),(a[0],a[1],b_[2])],[],[(0,1,2,3)]);me.materials.append(wm);fx.link(D.objects.new('CRACK',me))
def crack(n,loc,to,sx,sy,e,sp):
    o=fx.area(n,loc,to,sx,e,(1,.58,.25),sy);o.data.spread=math.radians(sp);o.visible_camera=False;return o
crack('CRACKB',(-5.46,2.45,.185),(-3.4,1.2,.16),1.0,.02,2.6,120);crack('CRACKV',(-5.46,2.96,1.1),(-3.0,.9,.15),.025,2.0,3.4,70)

ds.grade(sodium=1.2);ds.night_sky(glow=.35);ds.wet_road(wet=.80,puddles=1.5,dry_rect=False,tint=(.70,.85));ds.twinkle(N);ds.tv_windows()
ds.asphalt((-1.33,1.5,2.3,10.9),.0095);ds.sidewalk((-4.95,-1.55,WN-1.2,3.2),.010)
ds.curb_snow(((-1.36,WN-1.5),(-1.36,4.7)),width=.22,height=.06,gaps=.55,dirty=1.4,seed=5)
def bank(y0,y1,xc=-1.36,w=.31,h=.095,st=.006):
    """render script"""
    ys=np.arange(y0,y1,st*1.3);u=np.concatenate([np.linspace(0,.55,30),np.linspace(.56,1.,44)]);U,Y=np.meshgrid(u,ys);f=lambda a,b,sc,o,sd:ds._fbm(a,b,sc,o,sd)
    gate=ds._sm(f(Y*0+3.1,Y,1.3,3,71),.33,.47)*ds._sm(Y,y0,y0+.5);bite=ds._sm(f(Y*0+9.,Y,.34,4,72),.60,.72)*.6
    H=h*(.55+.8*f(Y*0,Y,.8,3,73))*(1-bite)*gate+.004;W=w*(.75+.45*f(Y*0+5,Y,.5,4,74))-.05*bite
    k=np.clip((U-.62)/.38,0,1);top=ds._sm(U,0,.12)*.35+.65*ds._sm(U,.05,.5);zf=np.where(U<.62,top,1-k**1.25);X=xc+W*np.where(U<.62,U/.62*.86,.86+.14*k**.55)
    sn=ds._height('snow_03',X,Y,.45);lump=f(X,Y,.09,4,75);Z=-.035+H*zf*(.72+.35*lump+.28*sn)+.010*(sn-.5)*ds._sm(zf,0,.2)
    cut=ds._sm(k,.05,.2)*ds._sm(k,1.,.8)*ds._sm(f(Y*0+2,Y,.6,2,76),.35,.5);X=X+cut*(.010*(f(Y*.04,Z*1.,.011,3,77)-.5)*2+.004*(f(Y*.02,Z,.004,2,78)-.5)*2)+(1-cut)*.016*(f(Y,Z*2,.05,4,79)-.5)
    dirt=np.clip(.10+.95*ds._sm(Z,.030,-.030)+.55*(f(X,Y,.16,4,80)-.42)+.30*cut*(f(Y*.03,Z,.008,2,81)),0,1.2)
    ny_,nx_=X.shape;q=(np.arange(ny_-1)[:,None]*nx_+np.arange(nx_-1)[None]).reshape(-1);F=np.stack([q,q+1,q+nx_+1,q+nx_],-1)
    me=D.meshes.new('BANK');me.from_pydata(np.stack([X,Y,Z],-1).reshape(-1,3).tolist(),[],F.tolist());me.polygons.foreach_set('use_smooth',[True]*len(F));me.attributes.new('dirt','FLOAT','POINT').data.foreach_set('value',dirt.astype(np.float32).ravel());me.materials.append(ds._snow_mat());fx.link(D.objects.new('CURB_BANK',me))
    q=random.Random(41);CH=[]
    for k_ in range(7):
        bm=bmesh.new();
        for _ in range(q.randint(11,17)):bm.verts.new((q.uniform(-1,1),q.uniform(-1,1)*q.uniform(.6,1),q.uniform(-1,1)*.62))
        r_=bmesh.ops.convex_hull(bm,input=bm.verts);bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS');bmesh.ops.bevel(bm,geom=list(bm.edges),offset=.09,segments=2,affect='EDGES');bmesh.ops.subdivide_edges(bm,edges=list(bm.edges),cuts=1,use_grid_fill=True)
        for v in bm.verts:v.co*=1+.10*(noise_.noise(v.co*2.3)+.6*noise_.noise(v.co*6.1))
        cm=D.meshes.new('CLOD');bm.to_mesh(cm);bm.free();cm.polygons.foreach_set('use_smooth',[True]*len(cm.polygons));cm.attributes.new('dirt','FLOAT','POINT').data.foreach_set('value',[max(0,min(1,.35-.45*v.co.z+.2*k_/7)) for v in cm.vertices]);cm.materials.append(ds._snow_mat());CH.append(cm)
    for _ in range(int((y1-y0)*46)):
        y=q.uniform(y0+.2,y1);j=int((y-y0)/(st*1.3));j=min(ny_-1,j)
        if gate[j,0]<.3:continue
        r_=.0045+.026*q.random()**3.6;on=q.random()<.25;x=X[j,q.randrange(20,40)] if on else X[j,-1]+abs(q.gauss(0,.055))+r_*.4;z=(np.interp(x,X[j,:50],Z[j,:50]) if on else -.030)+r_*.32
        o=fx.link(D.objects.new('CLOD',q.choice(CH)));o.location=(x,y,z);o.rotation_euler=(q.gauss(0,.35),q.gauss(0,.35),q.uniform(0,6.3));o.scale=(r_*q.uniform(.8,1.3),r_*q.uniform(.8,1.3),r_)
import bmesh
from mathutils import noise as noise_
bank(5.0,11.5)
def G_(m):
    nt=m.node_tree;A=nt.nodes;L=nt.links
    def nd(t,**k):
        n=A.new(t)
        for a,c in k.items():setattr(n,a,c)
        return n
    def M(op,*v):
        n=nd('ShaderNodeMath',operation=op)
        for i,x in enumerate(v):
            if isinstance(x,(int,float)):n.inputs[i].default_value=x
            else:L.new(x,n.inputs[i])
        return n.outputs[0]
    def ss(x,a,c,lo=0.,hi=1.):
        n=nd('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');L.new(x,n.inputs[0])
        for i,q in enumerate((a,c,lo,hi)):n.inputs[i+1].default_value=q
        return n.outputs[0]
    def mix(f,a,c):
        n=nd('ShaderNodeMix',data_type='RGBA');L.new(f,n.inputs[0])
        for i,q in((6,a),(7,c)):
            if isinstance(q,tuple):n.inputs[i].default_value=(*q,1)
            else:L.new(q,n.inputs[i])
        return n.outputs[2]
    def noise(v,sc,det=6,ro=.6):
        n=nd('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;n.inputs['Roughness'].default_value=ro;L.new(v,n.inputs['Vector']);return n.outputs[0]
    return nt,L,nd,M,ss,mix,noise
for mn in() if HERO else('H_rubber','H_rim','H_disc'):
    m=D.materials[mn];b=fx.bsdf(m);nt,L,nd,M,ss,mix,noise=G_(m);at=nd('ShaderNodeAttribute',attribute_name='op').outputs['Vector'];sp=nd('ShaderNodeSeparateXYZ');L.new(at,sp.inputs[0]);x,y,z=sp.outputs
    rad=M('SQRT',M('ADD',M('MULTIPLY',y,y),M('MULTIPLY',z,z)));ang=M('ARCTAN2',z,y);mud=noise(at,9.,9,.7)
    for n in('Base Color','Roughness','Normal'):
        for l in list(b.inputs[n].links):L.remove(l)
    if mn=='H_rubber':
        ax=M('ABSOLUTE',M('SUBTRACT',M('ABSOLUTE',x),0.));lug=M('PINGPONG',M('ADD',M('MULTIPLY',ang,64/(2*pi)),M('MULTIPLY',x,9.)),.5);tr=ss(rad,.366,.374)
        gro=M('PINGPONG',M('MULTIPLY',x,28.),.5);h=M('MULTIPLY',M('MULTIPLY',ss(lug,.06,.12),ss(gro,.07,.12)),tr)
        ribs=M('MULTIPLY',M('SUBTRACT',1.,tr),M('ADD',M('MULTIPLY',ss(M('PINGPONG',M('MULTIPLY',rad,55.),.5),.08,.2),.22),M('MULTIPLY',ss(M('SINE',M('MULTIPLY',ang,150.)),-.2,.2),M('MULTIPLY',ss(rad,.325,.329),M('MULTIPLY',ss(rad,.341,.337),.22)))))
        H=M('ADD',M('ADD',h,ribs),M('MULTIPLY',noise(at,160.,4),.05));bu=nd('ShaderNodeBump');bu.inputs['Strength'].default_value=1;bu.inputs['Distance'].default_value=.006;L.new(H,bu.inputs['Height']);L.new(bu.outputs[0],b.inputs['Normal'])
        f=M('MULTIPLY',ss(mud,.40,.66),ss(rad,.27,.36,.25,1.));L.new(mix(f,(.012,.012,.013),(.105,.090,.074)),b.inputs['Base Color']);L.new(ss(mud,.35,.6,.42,.9),b.inputs['Roughness'])
    else:
        f=M('MULTIPLY',ss(noise(at,14.,8,.7),.30,.72),ss(rad,.06,.26,.95,.55));L.new(mix(f,(.42,.42,.43),(.035,.028,.022)),b.inputs['Base Color']);L.new(ss(f,0,.8,.24,.8),b.inputs['Roughness']);L.new(ss(f,.1,.9,1.,.15),b.inputs['Metallic'])
        bu=nd('ShaderNodeBump');bu.inputs['Strength'].default_value=.4;bu.inputs['Distance'].default_value=.001;L.new(noise(at,120.,4),bu.inputs['Height']);L.new(bu.outputs[0],b.inputs['Normal'])
if not HERO:fx.bsdf(D.materials['H_plastic']).inputs['Roughness'].default_value=.6

for mn in('concrete_pavement153','asphalt_02152'):
    m=D.materials[mn];b=fx.bsdf(m);nt,L,nd,M,ss,mix,noise=G_(m);co=nd('ShaderNodeTexCoord').outputs['Object']
    g1,g2,g3=noise(co,520.,5,.75),noise(co,1700.,3,.7),noise(co,38.,8,.7);pit=ss(g1,.36,.27);v=M('MULTIPLY',M('ADD',.62,M('MULTIPLY',g2,.76)),M('MULTIPLY',M('SUBTRACT',1.,M('MULTIPLY',pit,.65)),M('ADD',.72,M('MULTIPLY',g3,.56))))
    k=b.inputs['Base Color']
    if k.is_linked:
        sc=nd('ShaderNodeVectorMath',operation='SCALE');L.new(k.links[0].from_socket,sc.inputs[0]);L.new(v,sc.inputs['Scale']);L.new(sc.outputs[0],k)
    k=b.inputs['Roughness']
    if k.is_linked:L.new(M('ADD',k.links[0].from_socket,M('MULTIPLY',M('SUBTRACT',g2,.5),.22)),k)
    bu=nd('ShaderNodeBump');bu.inputs['Strength'].default_value=.55;bu.inputs['Distance'].default_value=.0012;L.new(M('SUBTRACT',M('ADD',g1,M('MULTIPLY',g2,.4)),M('MULTIPLY',pit,.8)),bu.inputs['Height']);k=b.inputs['Normal']
    if k.is_linked:L.new(k.links[0].from_socket,bu.inputs['Normal'])
    L.new(bu.outputs[0],k)

for d_ in {o.data for o in S.objects if o.type=='LIGHT' and not o.hide_render}:
    n=next(o.name for o in S.objects if o.data==d_);b0_=n.split('.')[0]
    if b0_ in('sl','sl0'):d_.energy=3800 if b0_=='sl' else 2800
    elif b0_ in('flood','bak','xm'):d_.energy=0
    else:d_.energy*=0 if n.startswith('灯_挡风') else .10 if n.startswith('灯_') else .12 if b0_=='club' else 1
for n_ in S.world.node_tree.nodes:
    if n_.type=='BACKGROUND':
        k_=n_.inputs['Strength']
        if k_.is_linked:
            m_=S.world.node_tree.nodes.new('ShaderNodeMath');m_.operation='MULTIPLY';m_.inputs[1].default_value=.30;S.world.node_tree.links.new(k_.links[0].from_socket,m_.inputs[0]);S.world.node_tree.links.new(m_.outputs[0],k_)
        else:k_.default_value*=.30
for o in S.objects:
    if o.type=='MESH' and any(m and m.name.startswith('alpha_badges') for m in o.data.materials):o.hide_render=o.hide_viewport=True
def key(n,loc,to,e):
    o=fx.area(n,loc,to,.16,e,(1,.52,.20));o.visible_camera=False
key('KEY',(-3.0,12.2,2.7),(-.5,7.7,.2),45);key('KEY2',(-3.9,TL+2.4,2.8),(-.95,1.3,.9),18)
def cord(a,b,n,sag,sd):
    q=random.Random(sd);a,b=V(a),V(b)
    for i in range(n):
        t=i/(n-1);o=fx.link(D.objects.new('CORD',D.meshes[f'BB{q.randrange(5)}']));o.location=a.lerp(b,t)-V((0,0,sag*4*t*(1-t)))
for y0,y1,z,sd in((-10.6,-4,3.5,1),(5.6,11.2,3.3,3),(21,33,3.4,5),(34,52,4.2,6)):cord((-3.95,y0,z),(-3.95,y1,z+.1),max(8,int((y1-y0)*1.7)),.35,sd)
for y,sd in((27,11),(45,12)):cord((-3.9,y,6.1),(13.6,y,6.1),24,1.,sd)
for i in range(5):
    e_=next(n for n in bulbs[i].node_tree.nodes if n.type=='EMISSION').inputs[1];b1=e_.default_value
    for f in range(1,N+8,8):e_.default_value=b1*(.62+.38*math.sin(f*.055+i*1.7));e_.keyframe_insert('default_value',frame=f)
look.wear(.8,skip=('H_','SCAN','DS_','FROST','ASPHALT','WALK','asphalt','CURB_SNOW','PLATE','SLUSH','DRIP','concrete_pave'))
look.haze(.006,box=((-5.4,-7,-.05),(6,22,5)))

T.narr('Mel 躺在车里，回家。',14,96)
q=T.speak('Richie','26年了，每天晚上10点他都到这里来。',en="Twenty-six years, every night at ten o'clock he comes here.",start=116,dur=110,loc=(0,0,1),face=cam)
T.name_card('Richie Palmeri',start=116,end=250,above=q,title='给 Mel 开了26年车的司机');q.leave(250,'fade')
q=T.speak('Richie','现在让我从门口直接开过去？',en="And now I'm supposed to drive him right past the door?",start=280,dur=100,loc=(0,0,1),face=cam);q.leave(406,'fade')
S.frame_set(1)
T.finish(cam)
