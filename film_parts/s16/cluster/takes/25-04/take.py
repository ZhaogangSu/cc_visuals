
import sys,os;sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))));import s25lib as Z;s=Z.begin('25-04')
import bpy,math,random
from math import sin,cos,pi,exp
from mathutils import Vector as V,Quaternion,Matrix,noise
T=Z.T;END=690;R=random.Random(2504);COL=s.collection
KO=V((30,0,0))
RINGS=(10,100);F_BEND,F_OUT=111,161
F_SWAP=F_TP=0;HOT=140
import numpy as np
import importlib.util as _U;sys.path.insert(0,os.path.join(Z.CL,'props_src'));import phone as PN
_p=_U.spec_from_file_location('t2505',os.path.join(Z.CL,'takes','25-05','take.py'));N5=_U.module_from_spec(_p);_p.loader.exec_module(N5)
def const(o,path,keys,idx=None):
    for f,v in keys:
        setattr(o,path,v);o.keyframe_insert(path,frame=f)
    T._interp(o,'CONSTANT',path=path)

def mat(n,col,rough=.5,metal=0,emit=0,ecol=None,trans=0,bump=0,scale=40,coat=0,vary=0,alpha=1,ior=1.45,sheen=0):
    m=bpy.data.materials.new('rk_'+n);m.use_nodes=True;nt=m.node_tree;b=nt.nodes['Principled BSDF'];P=b.inputs
    P['Base Color'].default_value=(*col,1);P['Roughness'].default_value=rough;P['Metallic'].default_value=metal;P['Coat Weight'].default_value=coat
    P['Transmission Weight'].default_value=trans;P['IOR'].default_value=ior;P['Alpha'].default_value=alpha;P['Sheen Weight'].default_value=sheen
    if emit:P['Emission Color'].default_value=(*(ecol or col),1);P['Emission Strength'].default_value=emit
    if bump or vary:
        tc=nt.nodes.new('ShaderNodeTexCoord');nz=nt.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=scale;nz.inputs['Detail'].default_value=6;nt.links.new(tc.outputs['Object'],nz.inputs['Vector'])
        if bump:
            bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=bump;bp.inputs['Distance'].default_value=.002;nt.links.new(nz.outputs[0],bp.inputs['Height']);nt.links.new(bp.outputs[0],P['Normal'])
        if vary:
            mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.inputs[6].default_value=(*[c*(1-vary) for c in col],1);mx.inputs[7].default_value=(*[min(1,c*(1+vary)) for c in col],1);nt.links.new(nz.outputs[0],mx.inputs[0]);nt.links.new(mx.outputs[2],P['Base Color'])
            mr=nt.nodes.new('ShaderNodeMapRange');mr.inputs[3].default_value=max(.03,rough*.7);mr.inputs[4].default_value=min(1,rough*1.35);nt.links.new(nz.outputs[0],mr.inputs[0]);nt.links.new(mr.outputs[0],P['Roughness'])
    return m
def mesh(n,vs,fs,m,parent=None,loc=(0,0,0),smooth=True,rot=(0,0,0)):
    me=bpy.data.meshes.new(n);me.from_pydata([tuple(v) for v in vs],[],fs);me.update()
    if smooth:me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    if m:me.materials.append(m)
    o=bpy.data.objects.new(n,me);COL.objects.link(o);o.parent=parent;o.location=loc;o.rotation_euler=rot;return o
def empty(n,loc=(0,0,0),parent=None,rot=(0,0,0)):
    o=bpy.data.objects.new(n,None);COL.objects.link(o);o.location=loc;o.parent=parent;o.rotation_euler=rot;o.empty_display_size=.02;return o
def lathe(n,prof,m,parent=None,loc=(0,0,0),seg=48,rot=(0,0,0)):
    vs=[];fs=[];k=len(prof)
    for i in range(seg):
        a=2*pi*i/seg;vs+=[(r*cos(a),r*sin(a),z) for r,z in prof]
    for i in range(seg):
        j=(i+1)%seg
        for q in range(k-1):fs.append((i*k+q,j*k+q,j*k+q+1,i*k+q+1))
    o=mesh(n,vs,fs,m,parent,loc,True,rot);return o
def box(n,dim,m,parent=None,loc=(0,0,0),rot=(0,0,0),bev=.004,seg=3):
    x,y,z=[d/2 for d in dim];vs=[(a*x,b*y,c*z) for a in(-1,1) for b in(-1,1) for c in(-1,1)]
    o=mesh(n,vs,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m,parent,loc,True,rot)
    b=o.modifiers.new('b','BEVEL');b.width=min(bev,min(x,y,z)*.95);b.segments=seg;b.harden_normals=True;return o
def tube(n,pts,r,m,parent=None,loc=(0,0,0),res=4,cyc=False):
    c=bpy.data.curves.new(n,'CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=res;sp=c.splines.new('POLY');sp.points.add(len(pts)-1);c.use_fill_caps=True
    for p,q in zip(sp.points,pts):p.co=(*q,1)
    sp.use_cyclic_u=cyc;sp.use_smooth=True
    if m:c.materials.append(m)
    o=bpy.data.objects.new(n,c);COL.objects.link(o);o.parent=parent;o.location=loc;return o
def light(n,kind,loc,e,col,size=.1,parent=None,look=None):
    d=bpy.data.lights.new(n,kind);d.energy=e;d.color=col
    if kind=='AREA':d.size=size
    else:d.shadow_soft_size=size
    if kind=='SPOT':d.spot_size=.7;d.spot_blend=.8
    o=bpy.data.objects.new(n,d);COL.objects.link(o);o.location=loc;o.parent=parent
    if look is not None:o.rotation_euler=(V(look)-V(loc)).to_track_quat('-Z','Y').to_euler()
    return o

living=[o for o in bpy.data.objects if o.type not in('EMPTY','CAMERA') and not o.hide_render]
Z.hide('窗外烟花','机位')
N5.TOP=.6002;N5.table();N5.lamp();_t=bpy.data.objects['边几面'];_t.hide_render=_t.hide_viewport=True;N5.hide_old();N5.MINI=V((-2.205,-2.875,.6005));N5.GLASS=V((-2.345,-2.965,.6002));bph=N5.blackphone();bph.rotation_euler=(0,0,2.6);cup,wine5=N5.glass()
def phone_in(M,tag):
    b0=set(bpy.data.objects)
    with bpy.data.libraries.load(os.path.join(Z.CL,'sets','props','phone_s16.blend')) as (a,b):b.collections=['PHONE']
    COL.children.link(b.collections[0]);n=[o for o in bpy.data.objects if o not in b0];D_={o.name.split('.')[0]:o for o in n};D_['PHONE'].matrix_world=M;bpy.context.view_layer.update()
    for k in('PHONE_line','PHONE_cord'):D_[k].hide_render=D_[k].hide_viewport=True
    return D_
old5=bpy.data.objects['pr_desk_phone']
for o in[old5,*old5.children_recursive]:o.hide_render=o.hide_viewport=True
HOTEL=phone_in(Matrix.Translation((-2.035,-3.03,.6002))@Matrix.Rotation(math.radians(160),4,'Z'),'h')
living=[o for o in bpy.data.objects if o.type not in('EMPTY','CAMERA') and not o.hide_render]
nt=s.world.node_tree;nt.animation_data_clear()
for i in nt.nodes['Combine Color'].inputs:i.default_value=0
bg=nt.nodes['Background'].inputs['Strength']
for n in bpy.data.objects:
    if n.type=='LIGHT' and n.name.startswith('灯_'):n.data.energy*=.42 if n.name=='灯_台灯' else .10 if '台灯' in n.name else .16
lathe('边几面_圆',[(0,.578),(.345,.578),(.354,.5795),(.3590,.5835),(.3600,.589),(.3592,.5945),(.3565,.5985),(.3530,.5998),(.349,.6002),(.2,.6002),(0,.6002)],bpy.data.objects['边几面'].data.materials[0],None,(-2.22,-3.125,0),256)
living.append(bpy.data.objects['边几面_圆'])
def ring(f):
    a=0
    for r in RINGS:
        if r<=f<r+34:a=max(a,min(1,(f-r)/2)*(1-max(0,(f-r-26)/8)))
    return a
hs=HOTEL['PHONE_handset'];hs.rotation_mode='XYZ';l0=hs.location.copy();r0=hs.rotation_euler.copy()
sn=lambda f,k,a:noise.noise((f*a,k*5.3,2.2))
for f in range(1,HOT):
    a=ring(f);hs.location=l0+V((sn(f,1,.83)*.0007*a,0,abs(sn(f,2,.83))*.0016*a));hs.rotation_euler=(r0.x+.010*a*sn(f,3,.83),r0.y+.016*a*sn(f,4,.83),r0.z);hs.keyframe_insert('location',frame=f);hs.keyframe_insert('rotation_euler',frame=f)
lampv=[n for n in HOTEL['PHONE_msglamp'].data.materials[0].node_tree.nodes if n.name=='LAMP'][0].outputs[0]
ledl=light('灯_来电','POINT',HOTEL['PHONE_msglamp'].matrix_world@V((.072,.076,.066)),0,(1,.10,.03),.004)
for f in range(1,HOT):
    v=ring(f)*(.5+.5*math.tanh(3*sin(f*.70)));lampv.default_value=v;lampv.keyframe_insert('default_value',frame=f);ledl.data.energy=.022*v;ledl.data.keyframe_insert('energy',frame=f)

wm=wine5.data;RL=wine5['RL'];wine5.shape_key_add(name='Basis');glass=mat('glass',(1,1,1),.02,trans=1,ior=1.45);KW=[wine5.shape_key_add(name=x) for x in 'SC']
for q_,fn in zip(KW,(sin,cos)):
    q_.slider_min=-2
    for i,v in enumerate(wm.vertices):
        if v.co.z>=N5.LIQ-1e-6:r_=math.hypot(v.co.x,v.co.y);q_.data[i].co.z=v.co.z+.00034*fn(2*pi*r_/.0074)*(.4+.6*min(1,r_/RL*3))*max(0,1-(r_/RL)**12)
e=0
for f in range(1,HOT):
    e=max(e*.94,ring(f))
    for q_,v in zip(KW,(cos(f*1.02),-sin(f*1.02))):q_.value=e*v;q_.keyframe_insert('value',frame=f)

RC,RW=.0048,.00145
def cr(P,n=24):
    out=[];Q=[2*P[0]-P[1]]+P+[2*P[-1]-P[-2]]
    for i in range(1,len(Q)-2):
        a,b,c,d=Q[i-1:i+3]
        for j in range(n):
            t=j/n;out.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    out.append(P[-1]);return out
bpy.context.view_layer.update();E,DO=PN.jack_handset(hs);PB,NB=PN.jack_body(HOTEL['PHONE_body']);E,DO,PB,NB=V(E),V(DO),V(PB),V(NB)
side=V((.35,-.25,0))
A=cr([PB+NB*.004,PB+NB*.016,PB+NB*.030+V((0,.004,-.006)),V((-1.868,-2.995,.560)),V((-1.862,-2.950,.505)),V((-1.880,-2.905,.500)),E+DO*.066+V((0,0,-.085)),E+DO*.057+V((0,0,-.048)),E+DO*.046+V((0,0,-.017)),E+DO*.032,E+DO*.020,E+DO*.010,E],20);iE=len(A)-1;iB=9*20

sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(min(1,max(0,(x-a)/(b-a))))
d0=-DO;a0=math.atan2(d0.y,d0.x);b0=math.asin(d0.z);p=E.copy();LT=.078;st=.0005;h1=None
for i in range(int(LT/st)):
    x=(i+.5)*st;ya=a0+math.radians(34)*sm(.006,.034,x)-math.radians(78)*sm(.028,.074,x);pi_=b0*(1-sm(.010,.060,x))+math.radians(9)*sin(pi*sm(.01,.07,x));h1=V((cos(ya)*cos(pi_),sin(ya)*cos(pi_),sin(pi_)));p=p+h1*st;A.append(p.copy())
MO=A[-1].copy();iM=len(A)-1
MOUTH_K=V((-.985,.045,1.235));dg=V((.50,.80,0)).normalized()
MK=Matrix.Translation(KO+MOUTH_K)@Matrix.Rotation(math.atan2(dg.y,dg.x)-math.atan2(h1.y,h1.x),4,'Z')@Matrix.Translation(-MO);MKi=MK.inverted();QK=MK.to_quaternion()
kq=lambda x,y,z:MKi@(V((x,y,z))+KO)
CZ=.9105;HP=V((-.555,.846,CZ));RP=phone_in(Matrix.Translation(KO+V((0,0,-3))),'k');H2=RP['PHONE_handset']
for k_,o in RP.items():
    if k_ not in('PHONE_handset',):o.hide_render=o.hide_viewport=True
H2.parent=None;H2.data=H2.data.copy();H2.data.materials[5]=H2.data.materials[0];PN.rest_handset(H2,KO.x+HP.x,KO.y+HP.y,CZ,yaw=-pi/2+.06,roll=180.);bpy.context.view_layer.update();H2M=H2.matrix_world.copy()
J2,JD=PN.jack_handset(H2);J2=V(J2)-KO;JD=V(JD);k3=lambda v:kq(*v)
sw=cr([MO,MO+h1*.005+V((0,0,-.0012)),MO+h1*.011+V((0,0,-.0075)),MO+h1*.014+V((0,0,-.020)),kq(-.950,.080,1.16),kq(-.945,.17,.98),kq(-.935,.29,.84),kq(-.905,.43,.76),kq(-.865,.56,.78),kq(-.825,.655,.86),kq(-.795,.712,.918),kq(-.775,.765,.9170),kq(-.745,.812,.9170),k3(J2+JD*.040+V((0,0,-.004))),k3(J2+JD*.022),k3(J2)],20)
C=A+sw[1:];S=[0]
for a,b in zip(C,C[1:]):S.append(S[-1]+(b-a).length)
sBEND,sE,sMOUTH=S[iB],S[iE],S[iM]
def lerpk(K_,x):
    if x<=K_[0][0]:return K_[0][1]
    for (a,u),(b,v) in zip(K_,K_[1:]):
        if x<=b:t=(x-a)/(b-a);t=t*t*(3-2*t);return u+(v-u)*t
    return K_[-1][1]
PK=[(0,.0036),(sBEND-.05,.0050),(sBEND-.010,.0088),(sBEND+.004,.0088),(sBEND+.018,.0037),(sE+.008,.0037),(sE+.018,.0088),(sE+.040,.0088),(sE+.050,.0044),(sMOUTH-.014,.0044),(sMOUTH-.004,.0084),(sMOUTH+.012,.0088),(sMOUTH+.05,.0060),(S[-1]-.03,.0050),(S[-1],.0034)]
pitch=lambda x:lerpk(PK,x)*(1+.07*noise.noise((x*90,3.1,0)))
import bisect
def at(x):
    x=min(max(x,0),S[-1]-1e-6);i=max(0,bisect.bisect_right(S,x)-1);i=min(i,len(C)-2);t=(x-S[i])/max(1e-9,S[i+1]-S[i]);return C[i].lerp(C[i+1],t)
def tan(x,h=.0012):return (at(x+h)-at(x-h)).normalized()
N=[];x=0;ph=0;nr=V((1,0,0));prev=tan(.001);wl=0;last=None;PT=48
nr=(nr-prev*nr.dot(prev)).normalized()
while x<S[-1]:
    t=tan(x);nr=(prev.rotation_difference(t)@nr);nr=(nr-t*nr.dot(t)).normalized();prev=t;p=at(x);bi=t.cross(nr);rad=nr*cos(ph)+bi*sin(ph);rr=RC*(1+.018*noise.noise((ph*.09,7,1)))*min(1,(S[-1]-x)/.006,(x+.001)/.006);le=.13*sin(ph*.059+1)+.08*sin(ph*.18)
    w=p+rad*rr+t*(rr*sin(ph)*le)
    if last:wl+=(w-last).length
    last=w;N.append((x,w,rad,t,wl));st_=2*pi/PT;x+=pitch(x)*st_/(2*pi);ph+=st_
def cord(n,a,b,Mx_,m,g=16):
    L=[k for k in N if a<=k[0]<=b];vs=[];fs=[];u=[];O_=L[0][1]
    for i,(x_,w,rad,t,wl_) in enumerate(L):
        d=((L[i+1][1]-w) if i+1<len(L) else (w-L[i-1][1])).normalized();b1=d.cross(rad).normalized();b2=b1.cross(d)
        for j in range(g):an=2*pi*j/g;vs.append(w+(b1*cos(an)+b2*sin(an))*RW-O_);u.append(wl_)
    for i in range(len(L)-1):
        for j in range(g):fs.append((i*g+j,i*g+(j+1)%g,(i+1)*g+(j+1)%g,(i+1)*g+j))
    o=mesh(n,vs,fs,m,None,(0,0,0));o.matrix_world=Mx_@Matrix.Translation(O_);at_=o.data.attributes.new('wl','FLOAT','POINT');at_.data.foreach_set('value',u);return o

tot=0;x=sBEND
while x<sMOUTH:tot+=.0002/pitch(x);x+=.0002
nf=F_OUT-F_BEND;W_=[.55+.45*sm(0,.30,(i+.5)/nf)*1.0 for i in range(nf)];SF={F_BEND:sBEND};x=sBEND;k_=tot/sum(W_)
for i in range(nf):
    for _ in range(40):x+=k_*W_[i]/40*pitch(x)
    SF[F_BEND+i+1]=x
SF[F_OUT]=sMOUTH;F_SWAP=min(f for f in SF if SF[f]>sE-.0065);F_TP=min(f for f in SF if SF[f]>sMOUTH-.034)
print('cord: turns per frame',round(k_,3),'turns',round(tot,1),'swap',F_SWAP,'teleport',F_TP)
def cordmat(n,col,name_v):
    m=mat(n,col,.38,coat=.12);nt=m.node_tree;A=nt.nodes;L=nt.links;P=A['Principled BSDF'].inputs
    P['Subsurface Weight'].default_value=.12;P['Subsurface Radius'].default_value=(.0012,.0006,.0003)
    a=A.new('ShaderNodeAttribute');a.attribute_name='wl';ph=A.new('ShaderNodeValue');ph.name='phase';am=A.new('ShaderNodeValue');am.name='amp'
    def M(op,x,y=None):
        k=A.new('ShaderNodeMath');k.operation=op
        for i,v in enumerate((x,y)):
            if v is None:continue
            if isinstance(v,(int,float)):k.inputs[i].default_value=v
            else:L.new(v,k.inputs[i])
        return k.outputs[0]
    def nz(sc,det=5,st=None):
        tc=A.new('ShaderNodeTexCoord');mp=A.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=st or (1,1,1);x=A.new('ShaderNodeTexNoise');x.inputs['Scale'].default_value=sc;x.inputs['Detail'].default_value=det;L.new(tc.outputs['Object'],mp.inputs[0]);L.new(mp.outputs[0],x.inputs['Vector']);return x.outputs[0]
    def rmp(x,p,q_,lo=0,hi=1):
        k=A.new('ShaderNodeMapRange');k.interpolation_type='SMOOTHSTEP';L.new(x,k.inputs[0])
        for i,v in enumerate((p,q_,lo,hi)):k.inputs[i+1].default_value=v
        return k.outputs[0]
    def mix(f_,c1,c2):
        k=A.new('ShaderNodeMix');k.data_type='RGBA';L.new(f_,k.inputs[0])
        for i,c in((6,c1),(7,c2)):
            if isinstance(c,tuple):k.inputs[i].default_value=(*c,1)
            else:L.new(c,k.inputs[i])
        return k.outputs[2]
    big=nz(230);sm=nz(1500,6);sc_=nz(700,3,(1,14,1));sp=nz(8500,2)
    ao=A.new('ShaderNodeAmbientOcclusion');ao.samples=6;ao.inputs['Distance'].default_value=.0026
    grime=M('MULTIPLY',rmp(ao.outputs['AO'],.80,.30),rmp(big,.30,.62,.45,1));dust=M('MULTIPLY',rmp(sm,.50,.66),rmp(big,.40,.60,.2,.9))
    c=mix(rmp(big,.35,.65),tuple(x*.72 for x in col),col);c=mix(grime,c,(.035,.022,.012));c=mix(M('MULTIPLY',dust,.6),c,(.23,.20,.16));c=mix(rmp(sp,.66,.72,0,.8),c,(.05,.035,.02));L.new(c,P['Base Color'])
    L.new(M('ADD',M('ADD',.30,M('MULTIPLY',dust,.45)),rmp(sc_,.58,.70,0,.22)),P['Roughness']);bp=A.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.5;bp.inputs['Distance'].default_value=.00012;L.new(M('ADD',sm,M('MULTIPLY',rmp(sc_,.58,.68),-1.2)),bp.inputs['Height']);L.new(bp.outputs[0],P['Normal'])
    fr=M('FRACT',M('SUBTRACT',M('MULTIPLY',a.outputs['Fac'],1/.30),ph.outputs[0]))
    e=M('POWER',fr,16);L.new(M('MULTIPLY',M('MULTIPLY',M('ADD',e,.002),am.outputs[0]),rmp(sm,.62,.40,.35,1)),P['Emission Strength']);P['Emission Color'].default_value=(1,.27,.045,1);return m
def drive(m,name,keys):
    n=m.node_tree.nodes[name].outputs[0]
    for f,v in keys:n.default_value=v;n.keyframe_insert('default_value',frame=f)
    for fc in T._fc(m.node_tree):
        for k in fc.keyframe_points:k.interpolation='LINEAR'
ci=cordmat('cord_ivory',(.50,.42,.29),'a');ck=cordmat('cord_beige',(.50,.42,.29),'b')
ID=Matrix.Identity(4);c_out=cord('线_酒店',0,sE+.002,ID,ci);c_in=cord('线_隧道',sBEND-.004,sMOUTH+.03,ID,ci,28);c_k=cord('线_厨房',sMOUTH-.055,S[-1],MK,ck)
def shown(o,a,b):const(o,'hide_render',[(1,not a<=1),(a,False)]+([(b,True)] if b<=END else []))
shown(c_out,1,F_SWAP);shown(c_in,F_SWAP,F_TP);shown(c_k,F_TP,END+1)
for m in(ci,ck):drive(m,'phase',[(1,0),(END,END*.040)])
drive(ci,'amp',[(f,0 if f<F_BEND-12 else .62*min(1,(f-F_BEND+12)/16)) for f in range(1,F_TP+3,1)])

p_=os.path.join(Z.CL,'sets','richie_kitchen.blend');before=set(bpy.data.objects);bm=set(bpy.data.materials)
with bpy.data.libraries.load(p_) as (a,b):b.collections=[c for c in a.collections if c.startswith(('厨房','s02_'))]
kids={k for c in b.collections for k in c.children}
for c in b.collections:
    if c not in kids:COL.children.link(c)
old=[o for o in bpy.data.objects if o not in before];Z.hide('厨房机位')
for o in old:
    if o.parent is None:o.location=o.location+KO
    if o.type=='MESH' and len(o.data.polygons)==6 and o.name not in('厨房地','客厅地'):
        o.modifiers.new('b','BEVEL').width=.0035 if '墙' not in o.name else .002;o.modifiers['b'].segments=2
G=2**(.6-2.7)
for m in bpy.data.materials:
    if m in bm or not m.use_nodes:continue
    for n in m.node_tree.nodes:
        if n.type in('BSDF_PRINCIPLED','EMISSION'):
            i=n.inputs['Emission Strength' if n.type=='BSDF_PRINCIPLED' else 'Strength']
            if not i.is_linked:i.default_value*=G
            else:print('linked emission',m.name)
def ob(n):return next((o for o in old if o.name==n),None) or bpy.data.objects[n]
WARM=dict(zip(('灯_厨房顶','灯_吊柜底','灯_客厅顶','灯_电视闪'),((.006,(1,.62,.32)),(2.4,(1,.64,.33)),(.035,(1,.55,.25)),(7.,(.45,.62,1)))))
for n,(g,c) in WARM.items():o=ob(n);o.data.energy*=G*g;o.data.color=c
for n in('听筒','没人喝的茴香酒','冰箱纸_seating','冰箱纸_kid1','冰箱纸_notes','磁铁','磁铁.001','磁铁.002'):
    for o in [ob(n)]+list(ob(n).children_recursive):Z.hide(o.name)
K0=empty('K',KO)
with bpy.data.libraries.load(os.path.join(Z.CL,'sets','props_25-04.blend')) as (a,b):b.collections=[c for c in a.collections if c.startswith('PH_')];b.materials=[m for m in a.materials if m.startswith('PHT_')]
PHM={m.name[4:]:m for m in b.materials};PHM['gingham_check'].node_tree.nodes['MAP'].inputs['Scale'].default_value=(3.5,)*3;PHM['wood_table_worn'].node_tree.nodes['MAP'].inputs['Scale'].default_value=(2.9,)*3;PHM['poly_wool_herringbone'].node_tree.nodes['MAP'].inputs['Scale'].default_value=(3.7,)*3;PHM['brown_leather'].node_tree.nodes['MAP'].inputs['Scale'].default_value=(6,)*3
def PH(col,loc,yaw=0,sc=1,pick=None,tilt=(0,0),par=None):
    c=bpy.data.collections['PH_'+col];O=[o for o in c.objects if o.type=='MESH' and (pick is None or pick in o.name)];e_=empty('ph_'+col,loc,par or K0,(tilt[0],tilt[1],yaw));e_.scale=(sc,)*3
    B=[o.matrix_basis@V(v) for o in O for v in o.bound_box];lo=[min(v[i] for v in B) for i in range(3)];hi=[max(v[i] for v in B) for i in range(3)];off=Matrix.Translation((-(lo[0]+hi[0])/2,-(lo[1]+hi[1])/2,-lo[2]))
    for o in O:n_=o.copy();COL.objects.link(n_);n_.parent=e_;n_.matrix_basis=off@o.matrix_basis
    e_['h']=hi[2]-lo[2];return e_
for n in('脏盘子','潘多洛面包','潘多洛盒子','扁豆锅','起泡酒_0','起泡酒_1','起泡酒_2','起泡酒_3'):
    for o in [ob(n)]+list(ob(n).children_recursive):Z.hide(o.name)
o=ob('台面');o.data.materials.clear();o.data.materials.append(PHM['wood_table_worn']);o.modifiers['b'].width=.009;o.modifiers['b'].segments=4
def k_(m):return m
white=mat('china',(.80,.76,.68),.12,coat=.6,vary=.04);gold=mat('goldrim',(.95,.62,.22),.18,1);steel=mat('steel',(.62,.60,.57),.22,1,bump=.1,scale=90)
cloth=mat('cloth',(.30,.018,.022),.75,bump=.5,scale=380,vary=.18,sheen=.35);wood=mat('wood',(.17,.070,.028),.38,bump=.25,scale=9,vary=.35,coat=.2);seat=mat('seat',(.42,.055,.04),.42,bump=.3,scale=120,vary=.12)
beige=mat('phone',(.66,.52,.33),.34,bump=.08,scale=120,vary=.05,coat=.25);dark=mat('dark',(.02,.017,.014),.5);wine=mat('wine',(.30,.006,.016),.03,trans=.75,ior=1.35);green=mat('bottle',(.03,.11,.035),.05,trans=.75,ior=1.5)
label=mat('label',(.74,.66,.48),.7,vary=.12,scale=30);sauce=mat('sauce',(.42,.045,.012),.28,bump=1,scale=55,vary=.5,coat=.4);pasta=mat('pasta',(.85,.55,.20),.35,vary=.15,coat=.3);cheese=mat('cheese',(.95,.72,.34),.35,vary=.25,scale=60,bump=.6)
card_m=mat('card',(.86,.80,.66),.8,bump=.2,scale=300);foil=mat('foil',(.75,.74,.72),.25,1,bump=.8,scale=70);cand=mat('candle',(.9,.8,.62),.4,emit=.03,ecol=(1,.5,.15));flame=mat('flame',(1,.6,.2),.5,emit=9,ecol=(1,.42,.10))
CO=[(.85,.05,.05),(.95,.60,.08),(.04,.42,.18),(.05,.20,.62),(.85,.80,.72),(.80,.16,.42)];cm=[mat(f'party{i}',c,.4,coat=.2) for i,c in enumerate(CO)];cg=mat('party_gold',(1,.68,.22),.2,1);cs=mat('party_silver',(.85,.85,.88),.18,1)
TZ=.752;TX,TY,TW,TD=.47,-.60,1.74,.90
IM=[]

for i,(x,y) in enumerate(((-1,-1),(1,-1),(-1,1),(1,1))):box(f'leg{i}',(.06,.06,.70),wood,K0,(TX+x*(TW/2-.09),TY+y*(TD/2-.08),.36))
vs=[];fs=[];n=420;rows=[(0,.0),(0,.4),(0,.75),(0,.94),(0,.985),(.006,1.0),(.02,1.012),(.05,1.018),(.10,1.022),(.16,1.028),(.22,1.034),(.275,1.04)]
def rrect(a,hw,hd,r=.05):
    c,s_=cos(a),sin(a);p=8;d=(abs(c/hw)**p+abs(s_/hd)**p)**(-1/p);return d*c,d*s_
for dz,sc in rows:
    for i in range(n):
        a=2*pi*i/n;x,y=rrect(a,TW/2,TD/2);per=i/n*5.28;fold=(sin(per*21+2.3*sin(per*3.1))+.5*sin(per*47+1))*dz*.085+noise.noise((per*3,dz*4,2))*dz*.10
        l=math.hypot(x,y);vs.append((x*sc+x/l*fold,y*sc+y/l*fold,TZ-dz-(.05*dz*sin(per*9))+ (noise.noise((x*sc*9,y*sc*9,1))*.0012 if dz==0 else 0)))
for r_ in range(len(rows)-1):
    for i in range(n):j=(i+1)%n;fs.append((r_*n+i,(r_+1)*n+i,(r_+1)*n+j,r_*n+j))
mesh('tablecloth',vs,fs,PHM['gingham_check'],K0,(TX,TY,0))

def chair(n_,x,y,yaw):
    e_=empty(n_,(x,y,0),K0,(0,0,yaw))
    for a,b in((-1,-1),(1,-1)):tube(n_+'f',[(a*.19,b*.18,0),(a*.18,b*.17,.44)],.015,wood,e_)
    for a in(-1,1):tube(n_+'b',[(a*.18,.21,0),(a*.175,.18,.25),(a*.17,.18,.45),(a*.165,.21,.70),(a*.15,.235,.86)],.015,wood,e_)
    tube(n_+'t',[(-.15,.235,.86),(-.08,.250,.885),(0,.255,.893),(.08,.250,.885),(.15,.235,.86)],.018,wood,e_)
    for k in range(5):tube(n_+'s',[(-.10+.05*k,.185,.47),(-.10+.05*k,.225,.68),(-.095+.0475*k,.25,.885)],.006,wood,e_)
    lathe(n_+'seat',[(0,.452),(.15,.455),(.19,.452),(.205,.440),(.205,.428),(.19,.42),(0,.42)],wood,e_);lathe(n_+'pad',[(0,.485),(.13,.482),(.168,.470),(.18,.458),(.17,.452),(0,.45)],seat,e_);return e_
CH=[chair('chair1',.80,.34,.16),chair('chair2',.12,.12,-.38),chair('chair3',1.62,-.72,-1.25),chair('chair4',.30,-1.36,pi+.30),chair('chair5',1.05,-1.33,pi-.42)]

PLATE=[(0,.006),(.075,.006),(.082,.0085),(.098,.015),(.128,.020),(.135,.0215),(.1355,.0195),(.128,.0165),(.10,.0095),(.085,.003),(.055,.0025),(.053,0),(.049,0),(.049,.002),(0,.002)]
def plate(n_,loc,par=None,sc=1,rot=(0,0,0)):
    o=lathe(n_,PLATE,white,par or K0,loc,144,rot);o.scale=(sc,)*3;lathe(n_+'r',[(.1335,.0214),(.1352,.0222),(.1366,.0212),(.1358,.0196)],gold,o,(0,0,0),144);lathe(n_+'r2',[(.0985,.0155),(.1000,.0161),(.1010,.0160)],gold,o,(0,0,.0002),144);return o
WG=[(0,.003),(.033,.0012),(.035,.002),(.030,.0035),(.007,.007),(.004,.014),(.0036,.075),(.006,.083),(.022,.093),(.036,.113),(.0405,.140),(.038,.172),(.0345,.195),(.0337,.1955),(.0333,.194),(.0368,.172),(.0390,.140),(.0346,.1140),(.021,.0948),(.005,.0862),(0,.0855)]
SL=[]
def wineglass(n_,x,y,lvl=.128,m=wine,z=TZ):
    e_=empty(n_,(x,y,z),K0,(0,0,R.uniform(0,6)));lathe(n_+'g',WG,glass,e_)
    rr=.0372;sl=empty(n_+'s',(0,0,lvl),e_)
    lathe(n_+'top',[(0,0),(rr*.5,0),(rr*.9,.0002),(rr,.0012)],m,sl);lathe(n_+'w',[(rr,.0005),(.0332,-(lvl-.113)),(.0205,-(lvl-.0953)),(.004,-(lvl-.0868)),(0,-(lvl-.0864))],m,e_,(0,0,lvl));SL.append((sl,R.uniform(0,6),x,y,z));return e_
def bottle(n_,x,y,m,z=TZ,lab=None,cap=None,h=.30):
    e_=empty(n_,(x,y,z),K0,(0,0,R.uniform(-.5,.5)));k=h/.30
    lathe(n_+'b',[(0,.012),(.030,.004),(.035,.003),(.0375,.010),(.0378,.185*k),(.034,.205*k),(.020,.225*k),(.0145,.240*k),(.0138,.285*k),(.0158,.287*k),(.0158,.296*k),(.0118,.300*k),(.0110,.296*k),(.0118,.24*k),(.018,.222*k),(.032,.203*k),(.0355,.18*k),(.0350,.012),(0,.018)],m,e_)
    lathe(n_+'w',[(0,.019),(.0346,.014),(.0350,.12*k),(0,.12*k)],wine,e_)
    vs=[];g=20
    for zz in(.055*k,.135*k):vs+=[(.0385*cos(-pi/2+(i/g-.5)*2.2),.0385*sin(-pi/2+(i/g-.5)*2.2),zz) for i in range(g+1)]
    mesh(n_+'l',vs,[(i,i+1,g+2+i,g+1+i) for i in range(g)],label,e_)
    vs=[(x_*1.012,y_*1.012,(.118*k if z_>.1*k else .112*k)) for x_,y_,z_ in vs];mesh(n_+'l2',vs,[(i,i+1,g+2+i,g+1+i) for i in range(g)],gold,e_);return e_
for i,(x,y,l) in enumerate(((.72,-.82,.135),(-.16,-.93,.120),(.52,-.98,.142),(.02,-.22,.118),(1.27,-.30,.125),(.60,-.22,.131))):wineglass(f'wg{i}',x,y,l)
BN=sorted(o.name for o in bpy.data.collections['PH_wine_bottles_01'].objects if o.type=='MESH');print('bottles',BN)
for i,(x,y,z,a) in enumerate(((.80,-.22,TZ,.5),(.72,-.25,TZ,2.),(-.30,-.24,TZ,.2),(-.60,1.22,.911,.4),(-.70,1.25,.911,1.2),(-.03,1.22,.911,2.2),(-1.05,1.22,.911,.3))):PH('wine_bottles_01',(x,y,z),a,1,BN[i%len(BN)])
def fork(n_,x,y,yaw,z=TZ+.003,par=None):
    e_=empty(n_,(x,y,z),par or K0,(0,0,yaw));w=[(.0035,-.09),(.0055,-.085),(.0035,-.03),(.0025,.02),(.0095,.045),(.0105,.055)]
    vs=[(s_*a,b,.0012*math.sin((b+.09)*25)+h) for h in(0,.0016) for s_ in(1,-1) for a,b in w];k=len(w);fs=[(i,i+1,k+i+1,k+i) for i in range(k-1)]+[(2*k+i,3*k+i,3*k+i+1,2*k+i+1) for i in range(k-1)]
    mesh(n_+'h',vs,fs,steel,e_)
    for j in range(4):tube(n_+f't{j}',[(-.0085+.00567*j,.052,.001),(-.008+.0053*j,.075,.004),(-.0075+.005*j,.093,.002)],.0010,steel,e_,res=2)
    return e_
USED=[(.70,-1.0+.12,.2),(.46,-.86,1.1)]
for i,(x,y,a) in enumerate(USED):
    p=plate(f'used{i}',(x,y,TZ+.001),sc=.92,rot=(0,0,a))
    vs=[(0,0,.0073)]+[((.035+.022*noise.noise((cos(j/24*2*pi)*1.5,sin(j/24*2*pi)*1.5,i*5)))*cos(j/24*2*pi),(.03+.02*noise.noise((j*.4,i,1)))*sin(j/24*2*pi),.0072) for j in range(24)];mesh(f'smear{i}',vs,[(0,1+j,1+(j+1)%24) for j in range(24)],sauce,p)
    fork(f'fk{i}',x+.03,y+.02,a+.6,TZ+.020)
PH('strawberry_chocolate_cake',(.46,-.56,TZ+.018),.4);plate('cakeplate',(.46,-.56,TZ+.001),sc=1.12);fork('serve',.63,-.60,.9,TZ+.006)

def steam(n_,x,y,z,w,h,dens=.5,par=None):
    m=bpy.data.materials.new('rk_steam_'+n_);m.use_nodes=True;nt=m.node_tree;A=nt.nodes;L=nt.links;A.clear();o_=A.new('ShaderNodeOutputMaterial');mx=A.new('ShaderNodeMixShader');tr=A.new('ShaderNodeBsdfTransparent');em=A.new('ShaderNodeEmission')
    em.inputs[0].default_value=(1,.80,.58,1);em.inputs[1].default_value=.16;tc=A.new('ShaderNodeTexCoord');mp=A.new('ShaderNodeMapping');nz=A.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=2.2;nz.inputs['Detail'].default_value=5;nz.inputs['Distortion'].default_value=1.4
    mp.inputs['Scale'].default_value=(2.3,1,1.1);L.new(tc.outputs['Generated'],mp.inputs[0]);L.new(mp.outputs[0],nz.inputs['Vector']);r_=A.new('ShaderNodeMapRange');r_.inputs[1].default_value=.50;r_.inputs[2].default_value=.78;r_.inputs[4].default_value=dens;L.new(nz.outputs[0],r_.inputs[0])
    sp=A.new('ShaderNodeSeparateXYZ');L.new(tc.outputs['Generated'],sp.inputs[0])
    def M(op,a,b):
        k=A.new('ShaderNodeMath');k.operation=op
        for i,v in enumerate((a,b)):
            if isinstance(v,(int,float)):k.inputs[i].default_value=v
            else:L.new(v,k.inputs[i])
        return k.outputs[0]
    X=M('MULTIPLY',M('MULTIPLY',sp.outputs[0],M('SUBTRACT',1,sp.outputs[0])),4);Y_=M('MULTIPLY',M('MULTIPLY',sp.outputs[2],6),M('POWER',M('SUBTRACT',1,sp.outputs[2]),1.6));f_=M('MINIMUM',M('MULTIPLY',M('MULTIPLY',r_.outputs[0],X),Y_),.6)
    L.new(f_,mx.inputs[0]);L.new(tr.outputs[0],mx.inputs[1]);L.new(em.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],o_.inputs[0])
    for f,v in((1,0),(END,-7.5)):mp.inputs['Location'].default_value=(v*.12,v*.2,v);mp.inputs['Location'].keyframe_insert('default_value',frame=f)
    for fc in T._fc(nt):
        for k in fc.keyframe_points:k.interpolation='LINEAR'
    for i,(a,dy) in enumerate(((.15,.0),(-.5,.03),(1.1,-.02))):
        e_=mesh(f'steam_{n_}{i}',[(-w/2,0,0),(w/2,0,0),(w/2,.002,h),(-w/2,.002,h)],[(0,1,2,3)],m,par or K0,(x,y+dy,z),True,(0,0,a));e_.visible_shadow=False
PH('pot_enamel_01',(-.85,1.06,.911),.35,1.22,'base');PH('pot_enamel_01',(-.80,1.09,1.045),.35,1.22,'lid',(.42,.10));steam('pot',-.85,1.05,1.07,.30,.60,.85)

def hat(n_,x,y,z,m,m2,rot=(0,0,0),h=.17,par=None):
    e_=empty(n_,(x,y,z),par or K0,rot);vs=[(0,0,h)];fs=[];sg=48;k=6
    for q_ in range(1,k+1):vs+=[(.055*q_/k*cos(2*pi*j/sg),.055*q_/k*sin(2*pi*j/sg),h*(1-q_/k)) for j in range(sg)]
    fs=[(0,1+j,1+(j+1)%sg) for j in range(sg)]
    for q_ in range(k-1):
        for j in range(sg):a=1+q_*sg;fs.append((a+j,a+sg+j,a+sg+(j+1)%sg,a+(j+1)%sg))
    o=mesh(n_+'c',vs,fs,m,e_);o.data.materials.append(m2);
    for p in o.data.polygons:
        c_=p.center;p.material_index=int(((math.atan2(c_.y,c_.x)/(2*pi)*6+c_.z*9)%1)>.5)
    for j in range(26):
        d=V((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1))).normalized()*.016;tube(n_+'p',[(0,0,h),(d.x,d.y,h+d.z)],.0011,cg,e_,res=1)
    tube(n_+'e',[(.055*cos(t/10*pi),.055*sin(t/10*pi),-.0-.035*sin(t/10*pi)) for t in range(11)],.0008,cm[4],e_,res=1);return e_
hat('hat1',.86,-.20,TZ+.002,cm[0],cg);hat('hat2',-.10,-.72,TZ+.055,cm[3],cs,(1.88,0,.9));hat('hat3',1.22,-.66,TZ+.055,cm[2],cg,(1.88,0,-2.2));hat('hat5',-.22,1.0,.912,cm[1],cm[0])
def curl(n_,p0,d,turns,r_,w,m,par=None,fall=0):
    vs=[];g_=int(turns*18)
    for i in range(g_+1):
        t=i/g_;a=t*turns*2*pi;rr=r_*(1-.35*t+.15*sin(t*9));c_=V(p0)+V(d)*t;x_=V((cos(a)*rr,sin(a)*rr,0));vs+=[c_+x_,c_+x_+V((0,0,w))]
    return mesh(n_,vs,[(2*i,2*i+2,2*i+3,2*i+1) for i in range(g_)],m,par or K0)
HANG=[]
for i in range(34):
    x,y=R.uniform(-1.0,1.8),R.uniform(-1.75,1.15)
    if y>.55 and (x<.15 or x>.95):continue
    l=R.uniform(.22,.55) if R.random()<.7 else R.uniform(.5,.75);e_=empty(f'hang{i}',(x,y,2.45),K0);curl(f'stream{i}',(0,0,0),(0,0,-l),l*R.uniform(9,16),R.uniform(.012,.024),.011,R.choice(cm+[cg,cs,cg]),e_);HANG.append((e_,R.uniform(0,6),l))
for i in range(9):
    x,y=TX+R.uniform(-.75,.75),TY+R.uniform(-.38,.38);a=R.uniform(0,6.3);l=R.uniform(.12,.3);e_=curl(f'tstream{i}',(0,0,0),(0,0,l),l*30,.013,.009,R.choice(cm+[cg,cs]));e_.location=(x,y,TZ+.016);e_.rotation_euler=(pi/2,0,a)
def confetti(n_,cnt,x0,x1,y0,y1,z,mats):
    B=[[] for _ in mats]
    for _ in range(cnt):B[R.randrange(len(mats))].append((R.uniform(x0,x1),R.uniform(y0,y1)))
    for m,L_ in zip(mats,B):
        vs=[];fs=[]
        for x,y in L_:
            a=R.uniform(0,6.3);w=R.uniform(.003,.006);t1,t2=R.uniform(-.25,.25),R.uniform(-.25,.25);c_=len(vs)
            for p,q_ in((-1,-1),(1,-1),(1,1),(-1,1)):u_,v_=p*w,q_*w*.7;vs.append((x+u_*cos(a)-v_*sin(a),y+u_*sin(a)+v_*cos(a),z+.0018+abs(t1)*w+(u_*t1+v_*t2)))
            fs.append((c_,c_+1,c_+2,c_+3))
        mesh(n_,vs,fs,m,K0,smooth=False)
confetti('conf_table',420,TX-.82,TX+.82,TY-.41,TY+.41,TZ,cm+[cg,cs]);confetti('conf_counter',90,-1.1,.02,.76,1.0,.911,cm+[cg]);confetti('conf_floor',900,-1.1,1.9,-1.9,1.3,.001,cm+[cg,cs])
for i in range(3):
    x,y,a=((.33,-.93,.4),(1.0,-.55,2.4),(-.3,-.62,1.2))[i];e_=empty('horn',(x,y,TZ+.018),K0,(0,pi/2,a));lathe('hornc',[(.004,0),(.005,.05),(.017,.115),(.0165,.115),(.004,.05)],cm[(i*2)%6],e_);lathe('hornm',[(0,-.03),(.004,-.03),(.0045,0),(0,0)],cg,e_)
for i in range(30):
    if i<9:x,y,z=R.uniform(-.65,.05),R.uniform(.745,.80),.9185
    else:x,y,z=TX+R.uniform(-.7,.7),TY+R.uniform(-.38,.38),TZ+.009
    if i<9 and -.53<x<-.33:x-=.24
    m=R.choice(cm+[cg]);e_=empty('sweet',(x,y,z),K0,(R.uniform(-.3,.3),R.uniform(-.3,.3),R.uniform(0,6.3)));lathe('sw',[(0,-.012),(.006,-.010),(.0088,-.004),(.0088,.004),(.006,.010),(0,.012)],m,e_,seg=36,rot=(0,pi/2,0))
    for sg_ in(-1,1):lathe('swt',[(.0015,.010),(.009,.021),(.0085,.0215),(.001,.011)],m,e_,seg=9,rot=(0,sg_*pi/2,0))
FL=[]

PH('wooden_cutting_board',(-.40,1.045,.911),.07);PH('carrot_cake',(-.36,1.055,.947),1.1);PH('wooden_spoon',(-.60,1.0,.911),.7);PH('yellow_onion',(-.625,.985,.911),.4);PH('yellow_onion',(-.655,1.055,.911),2.4);PH('lemon',(-.205,.985,.911),1.2);PH('standing_picture_frame_01',(-.10,1.255,.911),pi+.25-pi/2);PH('croissant',(.02,1.07,.913),.6)
for i in range(6):plate(f'dirty{i}',(.0+.004*i-.18,1.20+.003*(i%2),.911+.0092*i),sc=.95,rot=(0,0,i))
PH('food_pomegranate_01',(1.27,-.52,TZ),.6);PH('lemon',(.62,-.80,TZ),2.2);PH('food_apple_01',(1.21,-.60,TZ),.3)
wineglass('wgc',-.235,.945,.122,z=.911);wineglass('wgc2',-.52,.985,.131,z=.911)
def crumbs(n_,cnt,cx,cy,sx,sy,z,m,s0,s1):
    vs=[];fs=[]
    for _ in range(cnt):
        x,y=R.gauss(cx,sx),R.gauss(cy,sy)
        if z>.9 and not(-1.12<x<.04 and .738<y<1.3):continue
        r_=s0+(s1-s0)*R.random()**3;b=len(vs);P_=[V((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1))).normalized()*r_*R.uniform(.6,1.2) for _ in range(8)]
        P_=[V((sx_*r_*R.uniform(.5,1),sy_*r_*R.uniform(.5,1),r_*.8+sz_*r_*R.uniform(.4,.8))) for sx_ in(-1,1) for sy_ in(-1,1) for sz_ in(-1,1)];vs+=[V((x,y,z))+q_ for q_ in P_];fs+=[(b,b+1,b+3,b+2),(b+4,b+6,b+7,b+5),(b,b+4,b+5,b+1),(b+2,b+3,b+7,b+6),(b,b+2,b+6,b+4),(b+1,b+5,b+7,b+3)]
    mesh(n_,vs,fs,m,K0)
crm=mat('crumb',(.46,.25,.085),.85,vary=.4,scale=90);crb=mat('crumb_dark',(.10,.045,.018),.85,vary=.4,scale=90)
crumbs('crumb1',520,-.40,.86,.15,.07,.911,crm,.0004,.0028);crumbs('crumb2',260,-.30,.88,.25,.08,.911,crb,.0003,.0016);crumbs('crumb3',420,.9,-.55,.35,.18,TZ,crm,.0004,.0025);crumbs('crumb4',160,.75,-.7,.4,.18,TZ,crb,.0003,.0015)
wet=mat('wet',(.030,.006,.004),.05,coat=1,alpha=.72);wat=mat('watr',(.25,.17,.10),.03,coat=1,alpha=.22)
def stain(n_,x,y,r_,z,m,ringed):
    vs=[];g_=72
    for j in range(g_):
        a=2*pi*j/g_;w=.0009+.0016*max(0,noise.noise((cos(a)*2+x*9,sin(a)*2,y*7))+.25) if ringed else r_;o_=r_*(1+.04*noise.noise((cos(a)*2,sin(a)*2,x*31))) if ringed else r_*(1+.55*noise.noise((cos(a)*1.4+x*13,sin(a)*1.4,y*17)))
        vs+=[(x+(o_-w)*cos(a),y+(o_-w)*sin(a),z+.0002),(x+(o_-w*.5)*cos(a),y+(o_-w*.5)*sin(a),z+.0007),(x+o_*cos(a),y+o_*sin(a),z+.0001)]
    mesh(n_,vs,[(3*j+k_,3*j+k_+1,3*((j+1)%g_)+k_+1,3*((j+1)%g_)+k_) for j in range(g_) for k_ in(0,1)],m,K0)
stain('ring1',-.350,.900,.033,.9105,wet,True);stain('ring2',-.505,.775,.034,.9105,wet,True);stain('ring3',-.18,.775,.033,.9105,wet,True)
for i in range(26):stain('drop',R.uniform(-.62,.02),R.uniform(.745,.90),R.uniform(.0012,.006),.9105,wat if i%3 else wet,False)
stain('ring4',.80,-.58,.034,TZ,wet,True)
cork=mat('cork',(.42,.25,.11),.9,bump=1,scale=260,vary=.35)
for i,(x,y,z,a) in enumerate(((-.475,.905,.911,.6),(-.215,.765,.911,2.1),(.87,-.66,TZ,1.0),(1.20,-.42,TZ,2.6))):lathe('cork',[(0,-.0215),(.0105,-.0213),(.0115,-.020),(.0112,.004),(.0125,.008),(.0135,.018),(.012,.0215),(0,.022)],cork,K0,(x,y,z+.0118),26,(pi/2,.0,a))
def crumple(n_,x,y,z,r_,m,sd):
    g_=34;vs=[]
    for i in range(g_+1):
        for j in range(g_+1):
            u,v=(i/g_-.5)*2,(j/g_-.5)*2;h_=abs(noise.noise((u*2.1+sd,v*2.1,1)))*1.1+abs(noise.noise((u*5+sd,v*5,4)))*.45;k_=1-.38*(u*u+v*v)*.5;vs.append((x+r_*(u*k_+.25*noise.noise((u*3,v*3,sd))),y+r_*(v*k_+.25*noise.noise((u*3,v*3,sd+5))),z+.0006+r_*h_*.62))
    mesh(n_,vs,[(i*(g_+1)+j,(i+1)*(g_+1)+j,(i+1)*(g_+1)+j+1,i*(g_+1)+j+1) for i in range(g_) for j in range(g_)],m,K0,smooth=False)
napk=mat('napkin',(.72,.68,.60),.9,bump=.4,scale=500);crumple('napkin',.80,-.76,TZ,.045,napk,3.3);crumple('foilscrap',-.355,.866,.911,.013,mat('scrapfoil',(.80,.80,.78),.18,1),7.1);crumple('wrap2',-.60,.768,.911,.016,cg,9.7);crumple('napkin2',-.70,.93,.911,.05,napk,5.2);crumple('wrap3',1.17,-.70,TZ,.02,cm[0],2.2)
for i,(x,y) in enumerate(((1.33,-.24),(-.20,-.55),(.62,-.20))):
    e_=PH('brass_candleholders',(x,y,TZ),i*1.3,[.72,.8,.62][i],'holder_01');h=e_['h']*[.72,.8,.62][i]
    fl=lathe(f'flame{i}',[(0,0),(.0030,.004),(.0043,.010),(.0032,.019),(.0012,.029),(0,.035)],flame,K0,(x,y,TZ+h-.006),14);fl.visible_shadow=False;FL.append((fl,light(f'烛{i}','POINT',(x,y,TZ+h+.020),.8,(1,.50,.18),.010,K0),i))
def micro(m,layers):
    nt=m.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');tc=nt.nodes.new('ShaderNodeTexCoord')
    for sc_,st_,di_,sq_ in layers:
        mp=nt.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=sq_;x=nt.nodes.new('ShaderNodeTexNoise');x.inputs['Scale'].default_value=sc_;x.inputs['Detail'].default_value=3;bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=st_;bp.inputs['Distance'].default_value=di_
        nt.links.new(tc.outputs['Object'],mp.inputs[0]);nt.links.new(mp.outputs[0],x.inputs['Vector']);nt.links.new(x.outputs[0],bp.inputs['Height'])
        if b.inputs['Normal'].is_linked:nt.links.new(b.inputs['Normal'].links[0].from_socket,bp.inputs['Normal'])
        nt.links.new(bp.outputs[0],b.inputs['Normal'])
FR=ob('冰箱_家')
for sl_ in FR.material_slots:
    m=sl_.material
    if m.name.startswith(('WhiteSmoke','0010_Snow')):
        micro(m,((260,.35,.0006,(1,1,1)),(30,.10,.002,(1,1,1))));b=m.node_tree.nodes['Principled BSDF'];b.inputs['Roughness'].default_value=.33;b.inputs['Coat Weight'].default_value=.15
        hs_=m.node_tree.nodes.new('ShaderNodeHueSaturation');hs_.inputs['Value'].default_value=.62;l_=b.inputs['Base Color'].links[0].from_socket;m.node_tree.links.new(l_,hs_.inputs['Color']);m.node_tree.links.new(hs_.outputs[0],b.inputs['Base Color'])
    elif m.name.startswith('Black'):b=m.node_tree.nodes['Principled BSDF'];[m.node_tree.links.remove(l_) for l_ in list(b.inputs['Base Color'].links)];b.inputs['Base Color'].default_value=(.02,.02,.02,1);[m.node_tree.nodes.remove(x) for x in list(m.node_tree.nodes) if x.type=='TEX_IMAGE']
rub=mat('gasket',(.010,.010,.010),.7,bump=.2,scale=200)
box('门封中',(.872,.075,.037),rub,K0,(1.5,.604,1.1305),bev=.004)
for z0,z1 in((.09,1.11),(1.151,1.695)):
    for x in(1.0555,1.9445):box('门封侧',(.010,.016,z1-z0),rub,K0,(x,.636,(z0+z1)/2),bev=.002)
box('冰箱脚',(.885,.12,.085),rub,K0,(1.5,.585,.0425),bev=.004)
micro(white,((900,.10,.0002,(1,1,1)),(420,.16,.00012,(1,14,1))));micro(cloth,((1800,.3,.0003,(1,1,1)),));micro(PHM['wood_table_worn'],((1300,.35,.0002,(.09,1,1)),(3200,.2,.0001,(1,1,1))));micro(PHM['gingham_check'],((1500,.35,.0003,(1,1,1)),(5,.25,.004,(1,1,1))))
lint=mat('lint',(.70,.66,.58),.95)
for i in range(70):
    if i<48:x,y,z=TX+R.uniform(-.6,.75),TY+R.uniform(-.38,.36),TZ+.0004
    else:x,y,z=R.uniform(-.62,-.02),R.uniform(.745,.95),.9112
    a=R.uniform(0,6.3);l=R.uniform(.004,.014);k_l=R.uniform(-.5,.5);tube('lint',[(x+l*q_/6*cos(a+k_l*q_/3),y+l*q_/6*sin(a+k_l*q_/3),z+.0008*sin(q_/6*pi)*R.random()) for q_ in range(7)],.00008,lint,K0,res=0)

tr0=ob('圣诞树')
for o in [tr0]+[o for o in old if o.name.startswith('树灯')]:o.hide_render=o.hide_viewport=True
for n_,dx in(('沙发座',-1.02),('沙发背',-1.02),('落地灯杆',-1.25),('落地灯罩',-1.25),('电视屏',.52),('灯_电视闪',.52)):ob(n_).location.x+=dx
box('电视柜',(.95,.42,.86),wood,K0,(2.67,5.02,.43),bev=.01)
TE=empty('树',(1.55,4.75,0),K0);nv=[];nf=[];bs=[];rt=np.random.default_rng(12)
def needles(a,b,l0):
    d=(b-a);L_=np.linalg.norm(d);d/=L_;n_=max(3,int(L_/.0035));s_=rt.random(n_)[:,None];c_=a+(b-a)*s_;v=rt.normal(size=(n_,3));v-=d*(v@d)[:,None];v/=np.linalg.norm(v,axis=1)[:,None];tip=c_+(v*.8+d*.6)*l0*rt.uniform(.7,1.1,(n_,1));w=np.cross(tip-c_,rt.normal(size=(n_,3)));w=w/np.linalg.norm(w,axis=1)[:,None]*.0011
    k=len(nv)*0+sum(len(q) for q in nv);nv.append(np.stack([c_-w,c_+w,tip],1).reshape(-1,3));nf.append(np.arange(n_*3).reshape(-1,3)+k)
tw=[]
for w_ in range(19):
    z0=.28+1.72*w_/18;R0=.60*(1-(z0-.2)/1.95)**.85+.03
    for i in range(max(4,int(11-w_*.35))):
        a=rt.uniform(0,6.28);r1=R0*rt.uniform(.72,1.12);P_=[np.array([cos(a)*r1*q_,sin(a)*r1*q_,z0-.16*r1*2*q_*q_+.10*r1*q_**4*2+rt.normal()*.003]) for q_ in np.linspace(.04,1,7)]
        tw.append(P_)
        for q_ in range(6):
            needles(P_[q_],P_[q_+1],.022)
            for sd_ in(-1,1):
                l=r1*.34*(1-q_/7)*rt.uniform(.7,1.2);b_=a+sd_*rt.uniform(.6,.95);e_=P_[q_+1]+np.array([cos(b_)*l,sin(b_)*l,-.12*l+rt.normal()*.01]);needles(P_[q_+1],e_,.020);tw.append([P_[q_+1],e_])
nv=np.concatenate(nv);nf=np.concatenate(nf);ndl=mat('needle',(.018,.060,.022),.5,vary=.45,scale=14);mesh('树针',nv.tolist(),nf.tolist(),ndl,TE,smooth=False);bark=mat('bark',(.05,.028,.015),.9,bump=1,scale=60);tube('树干',[(0,0,0),(0,0,1.1),(0,0,2.12)],.022,bark,TE)
for P_ in tw[::1]:
    if len(P_)>2:tube('树枝',[tuple(q_) for q_ in P_],.0035,bark,TE,res=0)
print('tree needles',len(nf))

bc=[(1,.05,.03),(1,.55,.08),(.06,.75,.16),(.08,.25,1),(1,.72,.35)];bm_=[mat(f'bulb{i}',c,.2,emit=2.6,ecol=c) for i,c in enumerate(bc)];wire=mat('wire',(.015,.05,.02),.5)
def swag(a,b,n_,dip,seed):
    a,b=V(a),V(b);P_=[a.lerp(b,i/40)+V((0,0,-dip*4*(i/40)*(1-i/40))) for i in range(41)];tube('fairywire',P_,.0022,wire,K0,res=2)
    for i in range(n_):
        t=(i+.5)/n_;p=a.lerp(b,t)+V((0,0,-dip*4*t*(1-t)));k_i=(i*3+seed)%5;lathe('socket',[(0,0),(.007,0),(.007,-.016),(0,-.016)],wire,K0,p,10);o=lathe('fairy',[(0,-.045),(.004,-.042),(.0098,-.029),(.0105,-.022),(.007,-.014),(0,-.012)],bm_[k_i],K0,p,14,(R.uniform(-.3,.3),R.uniform(-.3,.3),0))
for j,x0 in enumerate((-1.10,-.55,0,.55,1.1)):pass
swag((-1.12,.98,2.36),(.10,.98,2.36),9,.07,0);swag((.10,1.31,2.34),(1.03,1.31,2.34),7,.08,2);swag((1.03,1.31,2.36),(1.93,1.31,2.36),6,.07,1);swag((-1.13,-1.95,2.36),(-1.13,-.75,2.36),8,.09,3);swag((-1.13,-.75,2.36),(-1.13,.98,2.36),11,.10,4)
for x,y,c_ in((-.5,.92,(1,.45,.15)),(1.30,.12,(1,.52,.20)),(-1.05,-.5,(1,.50,.16))):light('灯_彩灯','POINT',(x,y,2.2),.55,c_,.12,K0)
for i in range(74):
    q_=(i+.5)/74;z_=.30+1.72*q_;r_=(.60*(1-(z_-.2)/1.95)**.85+.03)*R.uniform(.72,.98);a=i*2.4+R.uniform(-.3,.3);lathe('fairy_tree',[(0,-.012),(.005,-.008),(.0062,0),(.004,.008),(0,.010)],bm_[i%5],TE,(r_*cos(a),r_*sin(a),z_-.05),10)

dp=empty('door_hinge',(.215,1.49,0),K0);box('door_leaf',(.725,.036,2.02),ob('下柜').data.materials[0],dp,(.365,.02,1.012))
for z,h in((.52,.72),(1.45,.86)):box('door_panel',(.50,.05,h),ob('下柜').data.materials[0],dp,(.365,.02,z),bev=.012)
for y in(-.02,.06):lathe('knob',[(0,.05),(.017,.046),(.026,.032),(.024,.018),(.009,.010),(.009,0),(.022,0)],gold,dp,(.67,y,1.0),28,(pi/2 if y<0 else -pi/2,0,0))

TOSS=163
from mathutils.bvhtree import BVHTree
hv=np.empty(len(H2.data.vertices)*3,np.float32);H2.data.vertices.foreach_get('co',hv);hv=hv.reshape(-1,3)[::7];H2.rotation_mode='QUATERNION'
for f in range(F_TP,END+1):
    t=max(0,f-TOSS+8);a=.24*exp(-t/34)*sin(t*.27)+.020*exp(-max(0,f-600)/22)*noise.noise((f*.16,4,0))*2
    if f>640:a*=max(0,1-(f-640)/24)
    pv=KO+HP;M_=Matrix.Translation(pv)@Matrix.Rotation(.10*exp(-t/30)*sin(t*.15),4,'Z')@Matrix.Rotation(a,4,'X')@Matrix.Translation(-pv)@H2M;zmin=float((hv@np.array(M_)[2,:3]).min()+M_[2][3]);M_=Matrix.Translation((0,0,CZ-zmin+.0002))@M_
    H2.location=M_.translation;H2.rotation_quaternion=M_.to_quaternion();H2.scale=(1,1,1);H2.keyframe_insert('location',frame=f);H2.keyframe_insert('rotation_quaternion',frame=f)
def text(body,size,m,par,loc,rot=(0,0,0),fnt='NotoSerifSC-Bold.otf',ext=.0001,al='CENTER'):
    c=bpy.data.curves.new('t','FONT');c.body=body;c.font=T.font(fnt);c.size=size;c.extrude=ext;c.align_x=al;c.align_y='CENTER';c.materials.append(m);o=bpy.data.objects.new('t',c);COL.objects.link(o);o.parent=par;o.location=loc;o.rotation_euler=rot;return o

KY=empty('keys',(-.300,.835,CZ),K0);tube('keyring',[(.0155*cos(i*pi/18),.0155*sin(i*pi/18),.0025+.0016*sin(i*pi/18+1)) for i in range(36)],.00095,steel,KY,cyc=True)
black=mat('fob',(.012,.012,.013),.35,bump=.15,scale=400,coat=.1);lea=PHM['brown_leather']
fb=empty('fobp',(0,0,0),KY,(0,.05,.5));box('fob',(.062,.034,.012),black,fb,(.050,0,.0075),bev=.0055,seg=4)
for i,(x,c_) in enumerate(((.036,(.55,.55,.55)),(.050,(.55,.55,.55)),(.064,(.75,.05,.03)))):box('fobb',(.0095,.018,.0015),mat(f'fobb{i}',[q_*.35 for q_ in c_],.5),fb,(x,0,.0138),bev=.0006)
for i,(a,l) in enumerate(((2.2,.056),(2.75,.052),(-2.6,.047))):
    e_=empty('keyp',(0,0,.002+.0024*i),KY,(R.uniform(-.06,.06),.03,a));lathe('keybow',[(.004,-.0011),(.0125,-.0011),(.0130,0),(.0125,.0011),(.004,.0011),(.004,-.0011)],gold if i==1 else steel,e_,(.026,0,0),32);pr=[(.036,-.0042)]+[(.036+(l-.02)*(q_+k*.5)/7,-.0042+(.0019 if (q_*(3+i)+k)%3 else 0)) for q_ in range(7) for k in(0,1)]+[(.036+l-.02,-.002),(.036+l-.018,.0015),(.036+l-.021,.0042),(.036,.0042)]
    k=len(pr);mesh('keyblade',[(x,y,-.0009) for x,y in pr]+[(x,y,.0009) for x,y in pr],[tuple(reversed(range(k))),tuple(range(k,2*k))]+[(q_,(q_+1)%k,k+(q_+1)%k,k+q_) for q_ in range(k)],gold if i==1 else steel,e_,smooth=False)
tg=empty('tagp',(0,0,.0015),KY,(0,.03,-1.15));box('keytag',(.058,.024,.0032),lea,tg,(.046,0,.001),bev=.0015);tube('stitch',[(.022,-.0095,.0028),(.070,-.0095,.0028),(.070,.0095,.0028),(.022,.0095,.0028)],.0004,card_m,tg,res=1,cyc=True)
for f in range(F_TP,300):
    t=max(0,f-TOSS);w=.44*30*(1-exp(-t/30));KY.rotation_euler=(.10*exp(-t/14)*sin(t*1.3),.08*exp(-t/14)*cos(t*1.1),1.2-w);KY.location=V((-.300,.835,CZ))+V((.01,-.05,0))*exp(-t/11);KY.keyframe_insert('rotation_euler',frame=f);KY.keyframe_insert('location',frame=f)

def relief(n_,X_,Y_,H_,keep,edge,dep,m,par,loc,rot,base=None):
    nx,ny=X_.shape;idx=-np.ones(X_.shape,int);use=keep.copy();idx[use]=np.arange(use.sum());q=np.stack([idx[:-1,:-1],idx[1:,:-1],idx[1:,1:],idx[:-1,1:]],-1).reshape(-1,4);q=q[(q>=0).all(1)]
    z=H_+(0 if base is None else base);o=mesh(n_,np.stack([X_[use],Y_[use],z[use]],1).tolist(),q.tolist(),m,par,loc,True,rot)
    for nm,a in(('edge',edge),('dep',dep)):o.data.attributes.new(nm,'FLOAT','POINT').data.foreach_set('value',a[use].astype(np.float32))
    return o
def sdf_poly(P_,X_,Y_):
    P_=np.asarray(P_);a=P_;b=np.roll(P_,-1,0);x=X_.ravel();y=Y_.ravel();dm=np.full(x.shape,9.);ins=np.zeros(x.shape,bool)
    for (ax,ay),(bx,by) in zip(a,b):
        ex,ey=bx-ax,by-ay;t_=np.clip(((x-ax)*ex+(y-ay)*ey)/(ex*ex+ey*ey+1e-18),0,1);dm=np.minimum(dm,np.hypot(x-ax-t_*ex,y-ay-t_*ey))
        c_=(ay>y)!=(by>y)
        if ay!=by:ins^=c_&(x<(bx-ax)*(y-ay)/(by-ay)+ax)
    return np.where(ins,dm,-dm).reshape(X_.shape)
def stamp(body,size,X_,Y_,cx,cy,blur=2,fnt='NotoSerifSC-Bold.otf'):
    c=bpy.data.curves.new('stamp','FONT');c.body=body;c.font=T.font(fnt);c.size=size;c.align_x='CENTER';c.align_y='CENTER';o=bpy.data.objects.new('stamp',c);COL.objects.link(o);bpy.context.view_layer.update()
    me=o.to_mesh();bv_=BVHTree.FromPolygons([v.co.copy() for v in me.vertices],[p.vertices[:] for p in me.polygons]);o.to_mesh_clear();bpy.data.objects.remove(o);g=np.zeros(X_.shape)
    for i,j in np.argwhere((abs(X_-cx)<size*2)&(abs(Y_-cy)<size*.8)):g[i,j]=bv_.ray_cast(V((X_[i,j]-cx,Y_[i,j]-cy,1)),V((0,0,-1)))[0] is not None
    for _ in range(blur):g=(g+np.roll(g,1,0)+np.roll(g,-1,0)+np.roll(g,1,1)+np.roll(g,-1,1))/5
    return g
def grid(x0,x1,y0,y1,st):return np.meshgrid(np.arange(x0,x1,st),np.arange(y0,y1,st),indexing='ij')
def attr_mix(m,src,name,col,k_):
    nt=m.node_tree;a=nt.nodes.new('ShaderNodeAttribute');a.attribute_name=name;f_=nt.nodes.new('ShaderNodeMath');f_.operation='MULTIPLY';f_.inputs[1].default_value=k_;nt.links.new(a.outputs['Fac'],f_.inputs[0]);x=nt.nodes.new('ShaderNodeMix');x.data_type='RGBA';nt.links.new(f_.outputs[0],x.inputs[0]);nt.links.new(src,x.inputs[6]);x.inputs[7].default_value=(*col,1);return x.outputs[2]
mlea=PHM['brown_leather'].copy();mlea.name='rk_melkey_leather';mlea.node_tree.nodes['MAP'].inputs['Scale'].default_value=(9,)*3;B_=mlea.node_tree.nodes['Principled BSDF'];hv_=mlea.node_tree.nodes.new('ShaderNodeHueSaturation');hv_.inputs['Value'].default_value=.62;l_=B_.inputs['Base Color'].links[0].from_socket;mlea.node_tree.links.new(l_,hv_.inputs['Color'])
c1_=attr_mix(mlea,hv_.outputs[0],'edge',(.36,.17,.065),.75);c1_=attr_mix(mlea,c1_,'dep',(.012,.006,.003),.88);mlea.node_tree.links.new(c1_,B_.inputs['Base Color'])
mr_=mlea.node_tree.nodes.new('ShaderNodeMapRange');ea=mlea.node_tree.nodes.new('ShaderNodeAttribute');ea.attribute_name='edge';mr_.inputs[3].default_value=.55;mr_.inputs[4].default_value=.24;mlea.node_tree.links.new(ea.outputs['Fac'],mr_.inputs[0]);mlea.node_tree.links.new(mr_.outputs[0],B_.inputs['Roughness'])
mkey=mat('melkey_metal',(.56,.53,.47),.20,1,bump=.05,scale=700);B_=mkey.node_tree.nodes['Principled BSDF'];rg=mkey.node_tree.nodes.new('ShaderNodeRGB');rg.outputs[0].default_value=(.56,.53,.47,1);c1_=attr_mix(mkey,rg.outputs[0],'edge',(.80,.55,.24),.8);c1_=attr_mix(mkey,c1_,'dep',(.035,.028,.020),.85);mkey.node_tree.links.new(c1_,B_.inputs['Base Color'])
MK0=empty('melkey',(-.448,.800,CZ+.0002),K0,(0,0,.06))

hwv=lambda x:.0145*min(1,max(0,(x+.0065)/.026))**.55
xs=[-.0065+.0485*(i/60)**1.6 for i in range(61)];pts=[(x,-hwv(x)) for x in xs]+[(.042+.0085*sin(a),-.0145+.0085-.0085*cos(a)) for a in [pi/2*i/12 for i in range(13)]]+[(.042+.0085*cos(a),.0145-.0085+.0085*sin(a)) for a in [pi/2*i/12 for i in range(13)]]+[(x,hwv(x)) for x in reversed(xs)]
X_,Y_=grid(-.008,.052,-.016,.016,.00014);D_s=sdf_poly(pts,X_,Y_);wob=np.vectorize(lambda x,y:noise.noise((x*160,y*160,3)))(X_,Y_);D_s=D_s+.00035*wob;D_s=np.minimum(D_s,np.hypot(X_,Y_)-.0026)
cl=np.interp(Y_,[-.016,-.009,-.004,.001,.006,.010,.016],[.0385,.0372,.0391,.0378,.0402,.0392,.0410]);cw=np.interp(Y_,[-.016,.0055,.0062,.0085,.016],[-.001,-.0004,.00006,.00028,.00060]);cd=abs(X_-cl)-cw
crease=np.exp(-((X_-cl)/.00035)**2)*(Y_<.0065)*np.clip((Y_+.012)/.008,0,1);D_s=np.where(Y_>.0050,np.minimum(D_s,cd),D_s)
T_=.0030;h_=T_*np.sqrt(np.clip(1-(1-np.clip(D_s/.0011,0,1))**2,0,1));L_=stamp('M.B.',.0135,X_,Y_,.0225,-.0004);cr2=np.exp(-((X_-.0105-.12*Y_)/.0005)**2);fine=np.vectorize(lambda x,y:abs(noise.noise((x*520,y*300,8))))(X_,Y_);groove=np.exp(-((D_s-.0024)/.00032)**2)*(X_>.008)
h_=h_-.00062*L_*(h_>.001)-.00045*crease-.00022*cr2-.00020*groove+.00010*wob-.00010*np.clip(1-fine*7,0,1);h_=np.clip(h_,0,None);bend=.0016*np.clip((X_-.012)/.038,0,1)**2+.0022*np.clip((.010-X_)/.016,0,1)
TGm=empty('melkey_tagp',(0,0,0),MK0,(0,0,.10));relief('melkey_tag',X_,Y_,h_,D_s>0,np.clip(np.clip(1-D_s/.0022,0,1)+.35*crease+.2*cr2+.25*np.clip(wob,0,1),0,1),np.clip(L_*.95+.7*crease*(fine<.12)+.5*groove+.35*np.clip(1-fine*7,0,1),0,1),mlea,TGm,(0,0,0),(0,0,0),bend)
thr=mat('melkey_thread',(.42,.34,.21),.8,bump=.5,scale=900,vary=.3);sp_=[(x,-hwv(x)+.0024) for x in np.arange(.010,.044,.0031)]+[(x,hwv(x)-.0024) for x in np.arange(.010,.044,.0031)]
for i,(x,y) in enumerate(sp_):
    if y>0 and .034<x<.0445 or i==4:continue
    z_=.0026+.0016*max(0,(x-.012)/.038)**2;tube('melkey_stitch',[(x-.0011,y,z_-.0002),(x-.0007,y+.0001,z_+.00035),(x+.0006,y+.0001,z_+.00035),(x+.0011,y,z_-.0002)],.00026,thr,TGm,res=2)
tube('melkey_stitch',[(.0335,.0118,.0031),(.0350,.0125,.0040),(.0362,.0142,.0042),(.0368,.0162,.0024)],.00022,thr,TGm,res=2)

bow=[(.0072+.0112*cos(a),.0108*sin(a)) for a in [2*pi*i/90 for i in range(90)]];bl=[(.012,-.0040)]+[(x,-.0040+.0013*max(0,sin((x-.0225)*1150+1.3*sin(x*700)))*min(1,(x-.0225)/.002)*(1 if x>.0225 else 0)) for x in np.arange(.0180,.0500,.0004)]+[(.0515,-.0018),(.0526,.0002),(.0520,.0022),(.0500,.0036),(.0470,.0040),(.012,.0040)]
X_,Y_=grid(-.0055,.054,-.012,.012,.00012);D1=sdf_poly(bow,X_,Y_);D2=sdf_poly(bl,X_,Y_);k_s=.0012;hh_=np.clip(.5+.5*(D1-D2)/k_s,0,1);D_s=D2*(1-hh_)+D1*hh_+k_s*hh_*(1-hh_);D_s=np.minimum(D_s,np.hypot(X_,Y_)-.0024)
T_=.0021;h_=T_*np.sqrt(np.clip(1-(1-np.clip(D_s/.00065,0,1))**2,0,1));g1=np.clip(1-(abs(Y_-.0010)/.00055)**4,0,1)*np.clip((X_-.0195)/.001,0,1);rec=np.clip((D1-.0024)/.0004,0,1)*np.clip((np.hypot(X_,Y_)-.0042)/.0004,0,1);L_=stamp('K 1127',.0036,X_,Y_,.0098,0,1)
sc_n=np.vectorize(lambda x,y:noise.noise((x*90+y*900,y*260,5)))(X_,Y_);h_=np.clip(h_-.00060*g1-.00028*rec-.00016*L_*rec+.000012*sc_n,0,None)
KYm=empty('melkey_keyp',(-.0072,-.0146,0),MK0,(0,math.radians(1.6),-.66));KYm.location.z=.0016;relief('melkey_key',X_,Y_,h_,D_s>0,np.clip(1-D_s/.0009,0,1)*(.6+.4*np.clip(sc_n*2,0,1)),np.clip(.75*g1+.55*L_*rec+.25*rec*np.clip(sc_n*2,0,1)+.6*np.exp(-((D1-.0024)/.0003)**2)*(X_<.017),0,1),mkey,KYm,(0,0,0),(0,0,0))
rp=[]
for i in range(150):
    a=i/150*4*pi;b_=(a+1.95)%(2*pi);over=sm(0,.5,b_)*(1-sm(1.55,2.05,b_));rp.append((-.0100+.0110*cos(a),-.0040+.0110*sin(a),.0010+.0040*over+.0011*(i/150)))
tube('melkey_ring',rp,.00062,mat('melkey_ringm',(.50,.47,.42),.24,1,bump=.05,scale=600),MK0,res=4)

capm=mat('capcloth',(.008,.009,.014),.8,bump=.4,scale=420,sheen=.3,vary=.2);pat=mat('patent',(.006,.006,.007),.07,coat=1)
CP=empty('cap',(-.075,.868,CZ),K0);prof=[(.088,.000),(.0905,.004),(.0905,.040),(.0915,.044),(.108,.060),(.1235,.072),(.1275,.078),(.1245,.084),(.100,.090),(.06,.0915),(0,.090)];vs=[];fs=[];sg=96
for i in range(sg):
    a=2*pi*i/sg
    for r_,z in prof:u=max(0,z-.044)/.05;vs.append((r_*cos(a)*.93,r_*sin(a)*1.07-.004*u,z*(1-.0*u)+u*(.020*max(0,-sin(a))-.006*max(0,sin(a)))+u*.0025*noise.noise((cos(a)*3,sin(a)*3,r_*20))))
k=len(prof)
for i in range(sg):
    j=(i+1)%sg
    for q_ in range(k-1):fs.append((i*k+q_,j*k+q_,j*k+q_+1,i*k+q_+1))
mesh('cap_top',vs,fs,capm,CP);lathe('cap_pipe',[(.1262,.0755),(.1290,.0785),(.1268,.0812)],capm,CP,seg=96).scale=(.93,1.07,1)
lathe('cap_band',[(.0912,.006),(.0925,.010),(.0925,.036),(.0912,.040)],mat('capband',(.012,.012,.016),.45,bump=.6,scale=900),CP,seg=96).scale=(.93,1.07,1)
vs=[];fs=[]
for i in range(41):
    a=-pi/2+(i/40-.5)*2.15;e2=sin(pi*i/40)**.7
    for q_ in range(9):
        t=q_/8;r_=.0905+.056*t*e2;vs.append((r_*cos(a)*.93,r_*sin(a)*1.07,.012-.013*t*t*e2-.006*t*e2+.004))
for i in range(40):
    for q_ in range(8):fs.append((i*9+q_,(i+1)*9+q_,(i+1)*9+q_+1,i*9+q_+1))
o=mesh('cap_visor',vs,fs,pat,CP);so=o.modifiers.new('s','SOLIDIFY');so.thickness=.0025
for dz in(0,.0045):tube('cap_cord',[(.0945*cos(-pi/2+(i/30-.5)*2.3)*.93,.0945*sin(-pi/2+(i/30-.5)*2.3)*1.07,.017+dz+.0008*sin(i*2.6)) for i in range(31)],.0021,gold,CP)
for s_ in(-1,1):a=-pi/2+s_*1.17;lathe('cap_btn',[(0,.004),(.004,.0032),(.0062,0),(0,-.001)],gold,CP,(.0945*cos(a)*.93,.0945*sin(a)*1.07,.019),20,(pi/2,0,a+pi/2))
for f in range(F_TP,330):
    t=max(0,f-186);h=max(0,(192-f)/45);CP.rotation_euler=(.075*exp(-t/15)*cos(t*.42),.05*exp(-t/15)*sin(t*.42),-.42);CP.location=(-.075,.868,CZ+.0055*exp(-t/15));CP.keyframe_insert('rotation_euler',frame=f);CP.keyframe_insert('location',frame=f)

coat=PHM['poly_wool_herringbone'];hsn=coat.node_tree.nodes.new('ShaderNodeHueSaturation');bs_=coat.node_tree.nodes['Principled BSDF'];l_=bs_.inputs['Base Color'].links[0];hsn.inputs['Value'].default_value=.22;hsn.inputs['Saturation'].default_value=.5;coat.node_tree.links.new(l_.from_socket,hsn.inputs['Color']);coat.node_tree.links.new(hsn.outputs[0],bs_.inputs['Base Color']);CTe=empty('coat',(0,.255,.900),CH[0]);vs=[];fs=[];gu,gv=72,110
for i in range(gu+1):
    u=i/gu*2-1
    for j in range(gv+1):
        v=j/gv;s_=(v-.36)*1.05;sh=.020+.065*abs(u)**3
        if abs(s_)<.05:th=s_/.05*pi/2;y,z=.032*sin(th),.032*cos(th)
        else:y,z=(.032+.10*(abs(s_)-.05)**1.3*(.5 if s_>0 else .2))*(1 if s_>0 else -1),-(abs(s_)-.05)
        d_=min(1,abs(s_)*2.4);vs.append((u*(.215+.03*d_+.02*sin(v*9)*d_),y+(.022*sin(u*9+v*2)+.012*sin(u*21+3))*d_*(1 if s_>0 else .5),z-sh*(1-d_*.4)+.012*noise.noise((u*2,v*3,3))))
for i in range(gu):
    for j in range(gv):a=i*(gv+1)+j;fs.append((a,a+gv+1,a+gv+2,a+1))
o=mesh('coat_body',vs,fs,coat,CTe);so=o.modifiers.new('s','SOLIDIFY');so.thickness=.007
SV=[]
for s_ in(-1,1):
    e_=empty('sleeve',(s_*.215,.02,-.055),CTe);vs=[];fs=[];nn=28
    for i in range(nn+1):
        t=i/nn;r_=.062-.020*t
        for j in range(24):a=2*pi*j/24;w=1+.10*noise.noise((cos(a)*2,sin(a)*2,t*9))+.05*sin(t*34+a);vs.append((s_*(.018*sin(t*2.6))+r_*cos(a)*w*.75,r_*sin(a)*w+.02*t,-.56*t))
    for i in range(nn):
        for j in range(24):fs.append((i*24+j,(i+1)*24+j,(i+1)*24+(j+1)%24,i*24+(j+1)%24))
    o=mesh('sleeve',vs,fs,coat,e_);so=o.modifiers.new('s','SOLIDIFY');so.thickness=.004;SV.append(e_)
for f in range(F_TP,420,2):
    t=f-F_TP;SV[0].rotation_euler=(.20*exp(-t/75)*sin(t*.115),.05*exp(-t/75)*sin(t*.10+1),0);SV[1].rotation_euler=(.13*exp(-t/60)*sin(t*.12+1),0,0)
    for e_ in SV:e_.keyframe_insert('rotation_euler',frame=f)

ink=mat('ink',(.012,.030,.16),.5);red=mat('marker',(.62,.008,.010),.42);pap=mat('paper',(.80,.76,.66),.8,bump=.25,scale=140,vary=.03);pap2=mat('paper2',(.88,.83,.72),.6,bump=.15,scale=500);blueL=mat('rule',(.42,.55,.66),.8)
micro(pap,((1600,.35,.0002,(1,1,1)),(9,.30,.004,(1,1,1))));micro(pap2,((2200,.35,.0002,(1,1,1)),))
CH_=empty('chart',(1.395,.5165,1.305),K0,(pi/2,0,.018));W_,H_=.30,.385;vs=[];fs=[]
for i in range(25):
    for j in range(31):x,y=(i/24-.5)*W_,(j/30-.5)*H_;vs.append((x,y,.0+.022*max(0,-y/H_-.32)**1.0*max(0,x/W_+.15)))
for i in range(24):
    for j in range(30):a=i*31+j;fs.append((a,a+31,a+32,a+1))
o=mesh('chart_paper',vs,fs,pap,CH_);IZ=.0009
for i in range(13):y=H_/2-.052-.0255*i;tube('rule',[(-W_/2+.002,y,IZ-.0008),(W_/2-.002,y,IZ-.0008)],.0004,blueL,CH_,res=1)
def ringy(x,y,r_,m,w,loops=1,wob=.05,sd=0,sq=1):
    n_=int(44*loops);tube('ringy',[(x+r_*(1+wob*noise.noise((cos(i/44*6.283)*1.3+sd,sin(i/44*6.283)*1.3,i/44*.8))+.03*(i/n_))*cos(i/44*6.283+sd),y+sq*r_*(1+wob*noise.noise((cos(i/44*6.283)*1.3+sd,sin(i/44*6.283)*1.3,i/44*.8)))*sin(i/44*6.283+sd),IZ) for i in range(n_+1)],w,m,CH_,res=2)
HAND='LXGWWenKaiTC-Regular.ttf'
text('Tables  -  June',.030,ink,CH_,(-.01,H_/2-.030,IZ),(0,0,.02),HAND,.0002);tube('ul',[(-.10,H_/2-.050,IZ),(-.02,H_/2-.0485,IZ),(.09,H_/2-.0475,IZ)],.0008,ink,CH_,res=1)
for k in range(9):
    c_,r_=k%3,k//3;x=-.095+.095*c_+R.uniform(-.003,.003);y=.078-.104*r_+R.uniform(-.003,.003);ringy(x,y,.0235,ink,.0009,1.08,.07,k*1.7);text(str(k+1),.032 if k!=5 else .036,ink,CH_,(x,y-.001,IZ),(0,0,R.uniform(-.08,.08)),HAND,.0003)
    for j in range(8):
        a=2*pi*j/8+k*.3;px,py=x+.0345*cos(a),y+.0345*sin(a)
        if k==5 and j in(6,7,0,1):ringy(px,py,.0068,red,.0011,1.15,.10,j)
        else:lathe('seated',[(0,.0008),(.0042,.0006),(.0050,0)],ink,CH_,(px,py,IZ-.0004),12);
ringy(.095,.078-.104,.0485,red,.0019,2.08,.07,2.2,1.02)
for x,c_ in((-.11,cm[1]),(.10,cm[2])):lathe('magnet',[(0,.0075),(.009,.0072),(.0125,.005),(.013,0)],c_,CH_,(x,H_/2-.012,.001),28)
INV=empty('invite',(1.665,.5165,1.395),K0,(pi/2,0,-.05));box('inv_card',(.150,.205,.0014),pap2,INV,(0,0,.0009),bev=.0005);iz=.0019
for g_,w in((.008,.0008),(.0115,.0004)):x,y=.075-g_,.1025-g_;tube('inv_b',[(-x,-y,iz),(x,-y,iz),(x,y,iz),(-x,y,iz)],w,gold,INV,cyc=True,res=2)
for x in(-.0115,.0115):tube('inv_ring',[(x+.0175*cos(i*pi/24),.050+.0175*sin(i*pi/24),iz+.0012+(.0008 if x>0 else 0)) for i in range(48)],.0017,gold,INV,cyc=True)
text('Wedding',.0245,mat('invink',(.16,.09,.03),.5),INV,(0,.008,iz),(0,0,0),'NotoSerifSC-Regular.otf');text('June',.020,bpy.data.materials['rk_invink'],INV,(0,-.026,iz),(0,0,0),'NotoSerifSC-Regular.otf');text('Table 6',.0165,red,INV,(.010,-.064,iz),(0,0,.12),HAND,.0002)
lathe('magnet2',[(0,.0075),(.009,.0072),(.0125,.005),(.013,0)],cm[0],INV,(0,.092,.001),28)

PX,PY=1.045,-.335;BT=[474,486,498,511]
for i,f0 in enumerate(BT):
    o=plate(f'four{i}',(0,0,0));ox,oy=((0,0),(.006,.003),(-.005,.004),(.003,-.004))[i];z=TZ+.0008+i*.0092;yw=R.uniform(0,6)
    for f in range(F_TP,END+1):
        t=f-f0
        if t<0:z_=1.75*min(1,(-t/15))**2+.0001;tl,ph,sp=(.20*min(1,-t/8),1.0,0)
        else:A_,ta=((.10,3.2),(.10,3.2),(.11,3.4),(.155,24.))[i];tl=A_*exp(-t/ta) if i<3 else A_*max(0,1-t/82)**.62;ph=1.0+(1.1*t if i<3 else .46*t+.0052*t*t);z_=0
        ax=V((cos(ph),sin(ph),0));q_=Quaternion(ax,tl)@Quaternion((0,0,1),yw+(0 if t<0 or i<3 else -.10*t));o.rotation_mode='QUATERNION'
        o.rotation_quaternion=q_;o.location=(PX+ox,PY+oy,z+z_+.053*sin(tl) if f>f0-16 else 3.2)
        if f>=f0-17 or f==F_TP:o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f)
        if t>95:break
    IM.append((f0,1.0+.25*i))

IM.sort()
def shock(f,x=None,tau=16):return sum(a*exp(-(f-t)/tau) for t,a in IM if t<=f<t+5*tau)
for sl,ph_,x,y,z in SL:
    for f in range(F_TP,END+2,2):
        a=.035+.075*min(1.6,shock(f,tau=20));sl.rotation_euler=(a*sin(f*.36+ph_),a*cos(f*.33+ph_*1.7),0);sl.keyframe_insert('rotation_euler',frame=f)
for e_,ph_,l in HANG:
    for f in range(F_TP,END+3,6):e_.rotation_euler=(.05*sin(f*.07/l**.5+ph_)+.02*sin(f*.19+ph_),.05*cos(f*.06/l**.5+ph_*2),.5*sin(f*.03+ph_));e_.keyframe_insert('rotation_euler',frame=f)
for f in range(F_TP,END+3,3):dp.rotation_euler=(0,0,1.45+.42*exp(-(f-F_TP)/170)*sin((f-F_TP)*.075+.6));dp.keyframe_insert('rotation_euler',frame=f)
tv=ob('灯_电视闪');e0=tv.data.energy;tvc=0
f=F_TP
while f<END:
    k=R.uniform(.35,1.6);tv.data.energy=e0*k;tv.data.keyframe_insert('energy',frame=f);tv.data.color=R.choice(((.35,.55,1),(.6,.7,1),(1,.7,.5),(.8,.45,1)));tv.data.keyframe_insert('color',frame=f);f+=R.choice((5,8,14,22))
T._interp(tv.data,'CONSTANT')
for fl,lt,i in FL:
    for f in range(F_TP,END+2,2):
        g_=1+.12*noise.noise((f*.13,i*5,0))-.25*min(1,shock(f,tau=7));fl.scale=(1,1,g_*1.05);fl.rotation_euler=(.18*noise.noise((f*.09,i,3)),.18*noise.noise((f*.08,i,7)),0);fl.keyframe_insert('scale',frame=f);fl.keyframe_insert('rotation_euler',frame=f);lt.data.energy=1.5*g_;lt.data.keyframe_insert('energy',frame=f)
drive(ck,'amp',[(F_TP-1,.75),(F_OUT+4,.5),(F_OUT+24,.10),(620,.06),(END,.06)])

B=at(sBEND)
LIV=[(1,(-2.17,-1.86,.87),(-2.125,-2.98,.690),58),(50,(-2.13,-2.13,.83),(-2.10,-2.98,.680),56),(86,(-2.02,-2.42,.745),(-1.99,-2.96,.655),48),(98,tuple(E+DO*.27+V((-.030,0,.045))),tuple(E+V((-.004,0,.002))),38),(105,tuple(E+DO*.125+V((-.004,0,.006))),tuple(E),26),(F_BEND,tuple(B),tuple(B-DO*.03),20)]
Mx=MOUTH_K
from mathutils.bvhtree import BVHTree
bv=BVHTree.FromPolygons([v.co for v in H2.data.vertices],[p.vertices for p in H2.data.polygons]);hh=[]
for i in range(-60,61):
    for j in range(-460,-260):
        r_=bv.ray_cast(V((i*.00025,j*.00025,-.06)),V((0,0,1)))
        if r_[0] is not None and H2.data.polygons[r_[2]].material_index==1:hh.append(r_[0])
c_=sum(hh,V())/len(hh);nh=[v for v in hh if (v-c_).length<.0015] or hh;c_=sum(nh,V())/len(nh);print('mouthpiece hole',len(hh),len(nh),[round(x*1000,2) for x in c_])
Mr=Matrix.Translation((0,0,0))@H2M;Hn=(Mr.to_3x3()@V((0,0,-1))).normalized();Hp=Mr@(c_+V((0,0,-.0018)))-KO
KIT=[(F_OUT,tuple(Mx),tuple(Mx+dg*.10+V((0,0,-.004))),20),(165,tuple(Mx+dg*.022+V((0,0,.004))),tuple(Mx+dg*.30+V((0,0,-.022))),21),(176,(-.90,.22,1.25),(-.57,.84,.95),32),(187,(-.80,.36,1.20),(-.545,.845,.938),48),(198,(-.620,.455,1.150),(-.475,.822,.924),58),(212,(-.492,.540,1.150),(-.426,.781,.914),69),(230,(-.468,.545,1.140),(-.412,.783,.914),69),
 (244,(-.415,.47,1.050),(-.292,.835,.917),68),(262,(-.25,.44,1.07),(-.10,.86,.965),52),(290,(.10,-.03,1.20),(.72,.62,1.00),46),(318,(.55,-.28,1.29),(1.34,.52,1.32),48),(350,(.96,-.20,1.34),(1.545,.52,1.350),50),(385,(1.22,-.10,1.32),(1.475,.52,1.308),60),(425,(1.33,-.08,1.305),(1.487,.5165,1.281),70),(446,(1.25,-.38,1.16),(1.42,.45,1.17),54),
 (474,(1.00,-1.00,.905),(1.10,-.20,.935),42),(500,(.965,-1.035,.890),(1.085,-.25,.905),43),(545,(.90,-.97,.905),(1.055,-.32,.855),50),(585,(.835,-.90,.935),(1.04,-.335,.812),58),(607,(.60,-.62,1.07),(.46,.25,.98),46),(632,(.06,-.06,1.17),(-.40,.78,.96),46),(654,(-.29,.37,1.11),(-.57,.84,.945),50),(668,tuple(Hp+Hn*.150+V((.055,-.085,0))),tuple(Hp),56),(680,tuple(Hp+Hn*.062+V((.010,-.018,0))),tuple(Hp),72),(END,tuple(Hp+Hn*.0125+V((0,-.0004,0))),tuple(Hp-Hn*.01),100)]
def path(KS,f):
    ts=[k[0] for k in KS];return Z._cr([V(k[1]) for k in KS],ts,f),Z._cr([V(k[2]) for k in KS],ts,f),Z._cr([V((k[3],0,0)) for k in KS],ts,f).x
d=bpy.data.cameras.new('CAM25');cam=bpy.data.objects.new('CAM25',d);COL.objects.link(cam);s.camera=cam;d.sensor_width=36;d.clip_end=6000;d.dof.use_dof=True;cam.rotation_mode='QUATERNION'
def up(v,k=0):
    z=-v.normalized();x=(V((0,0,1))*(1-k)+V((-.54,.84,0))*k).cross(z).normalized();return Matrix((x,z.cross(x),z)).transposed().to_quaternion()
POS={};Q={};LN={};DI={}
for f in range(1,END+1):
    if f<=F_BEND:p,l,n_=path(LIV,f);POS[f]=p;Q[f]=up(l-p);LN[f]=n_;DI[f]=(l-p).length
    elif f<F_OUT:
        x=SF[f];p=at(x);l=(at(x+.010)+at(x+.016)+at(x+.022))/3 if x+.022<sMOUTH else at(x)+(at(min(x+.010,sMOUTH))-at(x)).normalized()*.6*.016+h1*.4*.016;k=min(1,(f-F_BEND)/5);l=p+((B-DO*.03-p).normalized().lerp((l-p).normalized(),k)).normalized()*.02
        q=up(l-p)
        if f>=F_TP:p=MK@p;q=QK@q
        POS[f]=p;Q[f]=q;LN[f]=20-3*sin(pi*(f-F_BEND)/(F_OUT-F_BEND));DI[f]=.016
    else:p,l,n_=path(KIT,f);p=p+KO;l=l+KO;POS[f]=p;Q[f]=up(l-p,sm(640,684,f));LN[f]=n_;w=sm(F_OUT,F_OUT+16,f);DI[f]=math.exp(math.log(.016)*(1-w)+math.log((l-p).length)*w)
n1=lambda a,k,f:noise.noise((f/30*a+17.3,k*3.7,5.1));pq=None
def keycam(f,p,q):
    cam.location=p;cam.rotation_quaternion=q;cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f)
prevd=None
for f in range(1,END+1):
    am_=.45*34/max(34,LN[f])*min(1,DI[f]/1.0) if f<F_BEND else (0 if f<F_OUT else min(1,(f-F_OUT)/14)*min(1,.25+DI[f]))*.45*34/max(34,LN[f])
    kick=.8*34/LN[f]*sum(a*exp(-(f-t)/8)*sin((f-t)*.55) for t,a in IM if t<=f<t+40);p=POS[f]+V((n1(.7,1,f),n1(.7,2,f),n1(.9,3,f)))*.010*am_
    q=Q[f]@Quaternion((0,0,1),n1(.5,6,f)*.010*am_+.0012*kick)@Quaternion((1,0,0),n1(1.1,4,f)*.007*am_+.0030*kick)@Quaternion((0,1,0),n1(1,5,f)*.008*am_)
    if pq and q.dot(pq)<0:q.negate()
    if f==F_TP:
        p0_=MKi@p;m_=(pp_+p0_)*.5;mq=pq.slerp(QK.inverted()@q,.5);keycam(f-.5-.002,m_,mq);keycam(f-.5+.002,MK@m_,QK@mq)
    pq=q.copy();pp_=p.copy();keycam(f,p,q)
    d.lens=LN[f];d.keyframe_insert('lens',frame=f);d.dof.focus_distance=max(.004,DI[f]);d.dof.keyframe_insert('focus_distance',frame=f)
    ap=min(LN[f]/1000/2.8,max(.004,DI[f])*(.030 if f<F_BEND else .016 if f<F_OUT else .026));d.dof.aperture_fstop=max(.8,LN[f]/1000/ap);d.dof.keyframe_insert('aperture_fstop',frame=f)
    d.clip_start=.0004 if 100<=f<=172 or f>=664 else .004;d.keyframe_insert('clip_start',frame=f)
T._interp(cam,'LINEAR');T._interp(d,'LINEAR')
gl=light('灯_线里','POINT',(0,0,0),0,(1,.50,.20),.0008)
gl.data.energy=0;gl.data.keyframe_insert('energy',frame=1)
for f in range(F_BEND-6,F_OUT+1):
    x=(SF[f] if f>=F_BEND else sBEND)+.015+.003*sin(f*.35);gp=at(min(x,sMOUTH+.03))+V((.0010*sin(f*.31),.0008*cos(f*.27),.0010*cos(f*.37)));gl.location=MK@gp if f>=F_TP else gp;gl.keyframe_insert('location',frame=f);gl.data.energy=1.3e-4*(.8+.35*sin(f*.55))*min(1,max(0,f-F_BEND+6)/8)*min(1,max(0,F_OUT+1-f)/6);gl.data.keyframe_insert('energy',frame=f)
T._interp(gl,'CONSTANT')

for i in(bg,):
    for f,v in((1,1),(F_SWAP-1,1),(F_SWAP,0)):i.default_value=v;i.keyframe_insert('default_value',frame=f)
for fc in T._fc(nt):
    for k in fc.keyframe_points:k.interpolation='CONSTANT'
mine={c_out,c_in,c_k,cam,gl};mineL={o for o in COL.objects if o.name.startswith(('灯_来电',))}
for o in living+list(mineL):
    if o.type!='EMPTY' and not o.hide_render:const(o,'hide_render',[(1,False),(F_SWAP,True)])
const(H2,'hide_render',[(1,True),(F_TP,False)])
rk=[o for o in bpy.data.objects if o not in before and o not in mine and o not in mineL and o.type not in('EMPTY','CAMERA') and not o.hide_render]
for o in rk:const(o,'hide_render',[(1,True),(F_TP,False)])
print('kitchen objects',len(rk),'faces',sum(len(o.data.polygons) for o in rk if o.type=='MESH'))
for l in('25-28_ri','25-29_ri','25-29b_ri','25-29c_ri','25-30_ri'):Z.say(l)
wp=[k[1] for k in N];from mathutils.kdtree import KDTree
kt=KDTree(len(wp));[kt.insert(v,i) for i,v in enumerate(wp)];kt.balance();mn=min((kt.find(SF_p)[2]-RW,f) for f in range(F_BEND,F_OUT+1) for SF_p in [at(SF[f])]);print('nearest wire to the lens inside the cord: %.2f mm at frame %d'%(mn[0]*1000,mn[1]))
s.frame_set(1)
import look
look.wear(.9,skip=('cord','melkey','needle','t05','phone','rk_glass','champ','bubble','flame','fairy','bulb','PH','wine','wet','watr','led','hs_hole','steam'),bevel=.0007)
Z.finish(cam)
