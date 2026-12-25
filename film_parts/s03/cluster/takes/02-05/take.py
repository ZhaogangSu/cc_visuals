

import sys,os,re; sys.path.insert(0,os.path.abspath(os.path.join(os.path.dirname(__file__),'../../lib')))
from s02 import *
import text3d as T, numpy as np, look
import s02_archive as ARC
O=D.objects
S,N=begin('02-05',1.6); van=load_van(light=1.6)
S.cycles.transparent_max_bounces=32
def kid(o,p=None): o.parent=p or van; o.matrix_parent_inverse=Matrix(); return o
def ntree(name):
    m=D.materials.new(name); m.use_nodes=True; nt=m.node_tree; return m,nt,next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
def ma(t,op,a,b=None,clamp=False):
    q=t.nodes.new('ShaderNodeMath'); q.operation=op; q.use_clamp=clamp
    for i,x in enumerate((a,b)):
        if x is None: continue
        if isinstance(x,(int,float)): q.inputs[i].default_value=x
        else: t.links.new(x,q.inputs[i])
    return q.outputs[0]
def box(name,c,s,m,bev=.0015,parent=None):
    x,y,z=[v/2 for v in s]; me=D.meshes.new(name); me.from_pydata([(a*x,b*y,e*z) for a in(-1,1) for b in(-1,1) for e in(-1,1)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)])
    me.materials.append(m); o=kid(link(D.objects.new(name,me)),parent); o.location=c
    if bev: q=o.modifiers.new('b','BEVEL'); q.width=bev; q.segments=2; q.limit_method='NONE'
    return o
def disc(name,c,r,h,m,seg=40,parent=None):
    vs=[(x,r*math.cos(2*math.pi*i/seg),r*math.sin(2*math.pi*i/seg)) for x in(-h/2,h/2) for i in range(seg)]
    fs=[(i,(i+1)%seg,seg+(i+1)%seg,seg+i) for i in range(seg)]+[tuple(range(seg))[::-1],tuple(range(seg,2*seg))]
    me=D.meshes.new(name); me.from_pydata(vs,[],fs); me.materials.append(m); o=kid(link(D.objects.new(name,me)),parent); o.location=c; q=o.modifiers.new('b','BEVEL'); q.width=min(h,r)*.18; q.segments=2; return o
def small(txt,loc,size,m,parent=None,rot=(math.pi/2,0,math.pi/2),font='NotoSansSC-Bold.otf',align='CENTER'):
    cu=D.curves.new('lab','FONT'); cu.body=txt; cu.font=T.font(font); cu.size=size; cu.align_x=align; cu.align_y='CENTER'; cu.materials.append(m); o=kid(link(D.objects.new('lab',cu)),parent); o.location=loc; o.rotation_euler=rot; return o

for o in list(O):
    if o.name=='HEARSE_ROOT' or (o.parent and o.parent.name=='HEARSE_ROOT') or o.name.startswith('面包屑') or o.name in('对讲机','hl2'): o.hide_render=True

UP,TX,OUT,STOP=22,46,70,164
OFF,HALF,BACK,HANG=366,381,400,512

HANDHELD=.4

def rng(t,x,a,b,c=0,d=1):
    m=t.nodes.new('ShaderNodeMapRange'); m.interpolation_type='SMOOTHSTEP'; t.links.new(x,m.inputs[0])
    for i,v in enumerate((a,b,c,d)): m.inputs[i+1].default_value=v
    return m.outputs[0]
def nse(t,scale,det=5,rough=.6,stretch=None,dist=0):
    tc=t.nodes.new('ShaderNodeTexCoord'); v=tc.outputs['Object']
    if stretch: mp=t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=stretch; mp.inputs['Rotation'].default_value=(.2,.6,.4); t.links.new(v,mp.inputs[0]); v=mp.outputs[0]
    q=t.nodes.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value=scale; q.inputs['Detail'].default_value=det; q.inputs['Roughness'].default_value=rough; q.inputs['Distortion'].default_value=dist; t.links.new(v,q.inputs['Vector']); return q.outputs[0]
def mixc(t,f,a,b):
    m=t.nodes.new('ShaderNodeMix'); m.data_type='RGBA'; t.links.new(f,m.inputs[0])
    for i,v in((6,a),(7,b)):
        if isinstance(v,tuple): m.inputs[i].default_value=(*v,1)
        else: t.links.new(v,m.inputs[i])
    return m.outputs[2]
def plastic(name,col,edge=(.13,.125,.12),polish=.45,grain=2300,rough=(.24,.52),seam=False,dirt=(.17,.145,.11),gr=.30,crk=.55):
    """render script"""
    m,t,b=ntree(name); L=t.links.new; geo=t.nodes.new('ShaderNodeNewGeometry')
    hand=rng(t,nse(t,34,4,.55,dist=.5),.62-polish*.4,.74-polish*.3); smear=nse(t,120,5,.65,(1,3,1),1.2); fine=nse(t,grain,2,.5); scr=rng(t,nse(t,150,2,.5,(1,46,1)),.67,.72); mot=nse(t,60,6)
    bvn=t.nodes.new('ShaderNodeBevel'); bvn.samples=6; bvn.inputs['Radius'].default_value=.0011; dt=t.nodes.new('ShaderNodeVectorMath'); dt.operation='DOT_PRODUCT'; L(bvn.outputs[0],dt.inputs[0]); L(geo.outputs['Normal'],dt.inputs[1]); ed=ma(t,'MULTIPLY',ma(t,'MAXIMUM',rng(t,geo.outputs['Pointiness'],.525,.60),rng(t,dt.outputs['Value'],.985,.90)),rng(t,mot,.28,.72,.15,1)); ao=t.nodes.new('ShaderNodeAmbientOcclusion'); ao.samples=6; ao.inputs['Distance'].default_value=.0045; cre=ma(t,'MULTIPLY',rng(t,ao.outputs['AO'],.80,.35),rng(t,mot,.30,.62,.25,1))
    c=mixc(t,rng(t,mot,.3,.7),col,tuple(v*1.5+.004 for v in col)); c=mixc(t,ed,c,edge); c=mixc(t,ma(t,'MULTIPLY',scr,.35),c,edge); c=mixc(t,ma(t,'MULTIPLY',cre,crk),c,dirt); L(c,b.inputs['Base Color'])
    r=ma(t,'SUBTRACT',rough[1],ma(t,'MULTIPLY',hand,rough[1]-rough[0])); r=ma(t,'ADD',r,ma(t,'MULTIPLY',ma(t,'SUBTRACT',smear,.5),.15)); r=ma(t,'ADD',r,ma(t,'MULTIPLY',cre,.4)); L(ma(t,'MAXIMUM',r,.10),b.inputs['Roughness'])
    h=ma(t,'MULTIPLY',fine,ma(t,'SUBTRACT',1,ma(t,'MULTIPLY',hand,.85))); h=ma(t,'SUBTRACT',h,ma(t,'MULTIPLY',scr,.9))
    if seam:
        tc=t.nodes.new('ShaderNodeTexCoord'); sp=t.nodes.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'],sp.inputs[0]); g=rng(t,ma(t,'ABSOLUTE',ma(t,'SUBTRACT',sp.outputs[0],.0195)),.00015,.00055,1,0); h=ma(t,'SUBTRACT',h,ma(t,'MULTIPLY',g,3.0))
    bp=t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=gr; bp.inputs['Distance'].default_value=.00022; L(h,bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal']); b.inputs['Specular IOR Level'].default_value=.5; return m
black=plastic('mic_abs',(.020,.020,.021),seam=True); pttm=plastic('mic_ptt',(.030,.029,.028),edge=(.19,.18,.165),polish=1.0,rough=(.13,.40)); rub=plastic('mic_rubber',(.014,.014,.015),polish=.1,rough=(.45,.72),grain=1400)
case_=plastic('radio_case',(.030,.031,.033),grain=900,gr=.45,polish=.25); face_=plastic('radio_face',(.060,.062,.064),edge=(.34,.33,.31),grain=1500,rough=(.26,.44))
alu=mat('m5_alu',(.46,.46,.46),.34,1); steel=mat('m5_steel',(.40,.39,.37),.22,1); ink=mat('m5_ink',(.02,.02,.025),.7); white=mat('m5_white',(.50,.49,.45),.6); ply=D.materials.get('旧胶合板') or mat('m5_ply',(.35,.24,.14),.7)

def used(m,prints):
    t=m.node_tree; L=t.links.new; b=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED'); tc=t.nodes.new('ShaderNodeTexCoord'); P_=t.nodes.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'],P_.inputs[0]); N_=t.nodes.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Normal'],N_.inputs[0])
    A_=[ma(t,'ABSOLUTE',N_.outputs[k]) for k in range(3)]; mx=ma(t,'MAXIMUM',ma(t,'MAXIMUM',A_[0],A_[1]),A_[2]); n1=nse(t,45,5,.62); scr=nse(t,70,3,.6,(1,1,9),.4)
    rim_=ma(t,'MULTIPLY',rng(t,mx,.93,.76),rng(t,ma(t,'ADD',ma(t,'MULTIPLY',n1,.55),ma(t,'MULTIPLY',scr,.45)),.47,.58))
    old=b.inputs['Base Color'].links[0].from_socket; L(mixc(t,ma(t,'MULTIPLY',rim_,.75),old,(.34,.325,.295)),b.inputs['Base Color'])
    zz=ma(t,'ABSOLUTE',ma(t,'ADD',P_.outputs[2],.004)); palm=ma(t,'MULTIPLY',rng(t,zz,.034,.012),rng(t,ma(t,'ADD',A_[1],ma(t,'MULTIPLY',ma(t,'SUBTRACT',n1,.5),.5)),.25,.75))
    ro=b.inputs['Roughness'].links[0].from_socket; r=ma(t,'SUBTRACT',ro,ma(t,'MULTIPLY',palm,.26)); r=ma(t,'SUBTRACT',r,ma(t,'MULTIPLY',rim_,.12))
    for y,z,a,w_ in prints:
        c_,s_=math.cos(a),math.sin(a); dy=ma(t,'SUBTRACT',P_.outputs[1],y); dz=ma(t,'SUBTRACT',P_.outputs[2],z); u_=ma(t,'ADD',ma(t,'MULTIPLY',dy,c_),ma(t,'MULTIPLY',dz,s_)); v_=ma(t,'MULTIPLY',ma(t,'SUBTRACT',ma(t,'MULTIPLY',dz,c_),ma(t,'MULTIPLY',dy,s_)),.72)
        d_=ma(t,'SQRT',ma(t,'ADD',ma(t,'MULTIPLY',u_,u_),ma(t,'MULTIPLY',v_,v_))); rid=ma(t,'SINE',ma(t,'MULTIPLY',ma(t,'ADD',d_,ma(t,'MULTIPLY',nse(t,160,2),.0016)),2*math.pi/.00055)); mk=ma(t,'MULTIPLY',rng(t,d_,.0078,.0048),rng(t,A_[0],.6,.9))
        r=ma(t,'SUBTRACT',r,ma(t,'MULTIPLY',mk,ma(t,'ADD',w_,ma(t,'MULTIPLY',rid,w_*.6))))
    L(ma(t,'MAXIMUM',r,.12),b.inputs['Roughness']); b.inputs['Coat Weight'].default_value=.10; b.inputs['Coat Roughness'].default_value=.22
used(black,((.015,-.036,.5,.13),(-.016,-.030,-.4,.11),(.010,.030,.2,.09),(-.019,.006,1.2,.10)))

RX=-.775; RY,RZ=-.175,1.790
box('plate',(-.806,-.105,1.785),(.012,.40,.115),ply,.002); FXR=RX+.0305; FS=FXR+.0060
def fine(name,c,s_,m,w,par=None,cuts=(),seg=4):
    """render script"""
    o=box(name,c,s_,m,0,par)
    if cuts:
        vs=[];fs=[]
        for p_,z_ in cuts:
            k=len(vs); vs+=[tuple(p_[i]-c[i]+q_[i]*z_[i]/2 for i in range(3)) for q_ in[(a,b_,e) for a in(-1,1) for b_ in(-1,1) for e in(-1,1)]]; fs+=[tuple(k+i for i in f) for f in[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]]
        me=D.meshes.new('cut'); me.from_pydata(vs,[],fs); q_=kid(link(D.objects.new('cut',me)),par); q_.location=c; q_.hide_render=True; q_.display_type='WIRE'
        bo=o.modifiers.new('c','BOOLEAN'); bo.operation='DIFFERENCE'; bo.object=q_; bo.solver='EXACT'
    b_=o.modifiers.new('b','BEVEL'); b_.width=w; b_.segments=seg; b_.limit_method='ANGLE'; b_.harden_normals=True; b_.use_clamp_overlap=True
    o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons)); return o
def lathe(name,c,prof,m,par=None,flute=0,dep=0,rng_=(0,0),axis='x',nu=None,rot=0):
    """render script"""
    nu=nu or max(64,flute*6); P_=[]
    for (a,ra),(b_,rb) in zip(prof,prof[1:]): P_+=[(a,ra)]
    P_+=[prof[-1]]; vs=[]
    for j,(a,r) in enumerate(P_):
        for i in range(nu):
            t=2*math.pi*i/nu; q_=r-(dep*(.5-.5*math.cos(t*flute))**.6 if flute and rng_[0]<=j<=rng_[1] else 0); v=(a,q_*math.cos(t+rot),q_*math.sin(t+rot)); vs.append(v if axis=='x' else (v[1],v[0],v[2]))
    n_=len(P_); fs=[(j*nu+i,j*nu+(i+1)%nu,(j+1)*nu+(i+1)%nu,(j+1)*nu+i) for j in range(n_-1) for i in range(nu)]+[tuple(range((n_-1)*nu,n_*nu))]
    if axis!='x': fs=[f[::-1] for f in fs]
    me=D.meshes.new(name); me.from_pydata(vs,[],[f[::-1] if 0 else f for f in fs]); me.update(); me.polygons.foreach_set('use_smooth',[True]*len(fs)); me.materials.append(m); o=kid(link(D.objects.new(name,me)),par); o.location=c
    q_=o.modifiers.new('e','EDGE_SPLIT'); q_.split_angle=math.radians(50); return o
def screw(p,r,par=None,a=.6):
    lathe('scr',p,[(-.0006,r*1.35),(0,r*1.35),(.0002,r*1.28),(.0002,r),(.0008,r*.97),(.0013,r*.80),(.0016,r*.5),(.00165,r*.05)],steel,par,nu=40)
    for k in(0,math.pi/2): box('scs',(p[0]+.00135,p[1],p[2]),(.0007,r*1.15,r*.26),ink,0,par).rotation_euler=(a+k,0,0)
MY,MZ=RY+.026,RZ+.004; LY,LZ=RY+.082,RZ+.018; JK=Vector((FS+.004,RY+.048,RZ-.029))
KN=((-.076,.0098),(-.044,.0098),(LY-RY,.0078))
LV=[((RX+.004-k*.0062,RY+.1035,RZ+.004),(.0026,.006,.044)) for k in range(6)]; LT=[((RX-.002,RY-.075+k*.0075,RZ+.0400),(.036,.0028,.006)) for k in range(21)]
box('radio_in',(RX-.004,RY,RZ),(.050,.198,.072),mat('m5_inside',(.004,.004,.004),.9),0)
fine('radio',(RX-.0015,RY,RZ),(.0590,.2060,.0800),case_,.0032,cuts=[((RX-.004,RY,RZ),(.052,.2030,.0770)),*LV,*LT])
fine('radio_face',(FXR+.0020,RY,RZ),(.0080,.1985,.0725),face_,.0009,cuts=[((FXR+.006,MY,MZ),(.0088,.0640,.0460)),((FXR+.006,RY-.052,RZ-.0035),(.0088,.0620,.0250))]+[((FXR+.006,RY+y,RZ-.020 if y<0 else RZ-.0215),(.0022,r*2.35,r*2.35)) for y,r in KN[:0]])
fine('radio_lip',(FXR-.0030,RY,RZ),(.0030,.2030,.0768),black,.0007)
for y in(-.0935,.0935):
    for z in(-.0310,.0310): screw((FS+.0001,RY+y,RZ+z),.0024,a=y*20+z*30)

fine('brk',(RX-.004,RY+.1052,RZ-.004),(.022,.0016,.074),alu,.0004); fine('brk2',(RX-.004,RY+.02,RZ-.0415),(.022,.172,.0016),alu,.0004)
lathe('thumb',(RX-.004,RY+.1060,RZ-.006),[(0,.0060),(.0010,.0060),(.0011,.0088),(.0018,.0094),(.0070,.0094),(.0078,.0088),(.0080,.0060),(.0074,.0056),(.0074,.0002)],rub,flute=22,dep=.0010,rng_=(2,5),axis='y')
faceM,nt,b=ntree('m5_meterglow'); L=nt.links.new; nzz=nse(nt,40,5); L(mixc(nt,rng(nt,nzz,.35,.7),(.62,.47,.24),(.44,.31,.15)),b.inputs['Base Color']); b.inputs['Emission Color'].default_value=(1,.46,.11,1); ME=b.inputs['Emission Strength']
box('meter',(FXR+.0018,MY,MZ),(.002,.062,.044),faceM,.0008)
redink=mat('m5_redink',(.42,.02,.015),.6)
for i in range(21):
    a=lerp(-.78,.78,i/20); big=i%5==0; box('tick',(FXR+.0031,MY+math.sin(a)*.0335,MZ-.0205+math.cos(a)*.0335),(.0003,.0009 if big else .0004,.0058 if big else .0032),redink if i>14 else ink,0).rotation_euler=(-a,0,0)
for i,t_ in enumerate(('1','3','5','9','+30')): a=lerp(-.78,.78,i/4); small(t_,(FXR+.0032,MY+math.sin(a)*.0265,MZ-.0205+math.cos(a)*.0265),.0042,redink if i>3 else ink)
small('SIGNAL',(FXR+.0032,MY,MZ-.0100),.0042,ink)
nd=kid(link(D.objects.new('needle',None))); nd.location=(FXR+.0040,MY,MZ-.0205); box('nb',(0,0,.0185),(.0003,.0007,.037),ink,0,nd); disc('nh',(0,0,0),.0040,.0015,ink,20,nd)
gm,nt,b=ntree('m5_glass'); b.inputs['Base Color'].default_value=(1,1,1,1); L=nt.links.new; L(rng(nt,nse(nt,70,5,.65,(1,3,1),1),.42,.62,.03,.30),b.inputs['Roughness']); L(rng(nt,nse(nt,90,6),.45,.75,.05,.17),b.inputs['Alpha']); box('mglass',(FXR+.0052,MY,MZ),(.0006,.062,.044),gm,0).visible_shadow=False
def lens_mat(nm):
    m,nt,b=ntree(nm); b.inputs['Base Color'].default_value=(.14,.004,.003,1); b.inputs['Roughness'].default_value=.12; b.inputs['Coat Weight'].default_value=.5; lw=nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value=.35; nt.links.new(mixc(nt,rng(nt,lw.outputs['Facing'],.02,.75),(1,.055,.012),(.16,.0008,.0004)),b.inputs['Emission Color']); return m,b.inputs['Emission Strength']
rl,RE=lens_mat('m5_txlamp')
def dome(name,c,r,h,m,par=None):
    NJ,NI=40,64; rp=lambda j:1-.035*(.5-.5*math.cos(j/NJ*2*math.pi*6)); vs=[(h*math.sin(j/NJ*math.pi/2)*rp(j),r*rp(j)*math.cos(j/NJ*math.pi/2)*math.cos(i/NI*2*math.pi),r*rp(j)*math.cos(j/NJ*math.pi/2)*math.sin(i/NI*2*math.pi)) for j in range(NJ+1) for i in range(NI)]
    me=D.meshes.new(name); me.from_pydata(vs,[],[(j*NI+i,j*NI+(i+1)%NI,(j+1)*NI+(i+1)%NI,(j+1)*NI+i) for j in range(NJ) for i in range(NI)]); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.materials.append(m); o=kid(link(D.objects.new(name,me)),par); o.location=c; return o
def ring(name,c,r,w,m,par=None):
    cu=D.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=w; cu.bevel_resolution=4; sp=cu.splines.new('BEZIER'); sp.bezier_points.add(3); sp.use_cyclic_u=True
    for i,q in enumerate(sp.bezier_points): q.co=(0,r*math.cos(i*math.pi/2),r*math.sin(i*math.pi/2)); q.handle_left_type=q.handle_right_type='AUTO'
    cu.materials.append(m); o=kid(link(D.objects.new(name,cu)),par); o.location=c; return o
lathe('txhood',(FS,LY,LZ),[(0,.0104),(.0008,.0104),(.0012,.0098),(.0012,.0088),(.0062,.0084),(.0068,.0080),(.0068,.0072),(.0062,.0069),(.0004,.0067)],steel,flute=24,dep=.0004,rng_=(3,4)); dome('tx',(FS-.0002,LY,LZ),.0062,.0058,rl); small('TX',(FS+.0001,LY,LZ-.0135),.0052,white)
dg_,nt,b=ntree('m5_digits'); b.inputs['Base Color'].default_value=(.01,.02,.01,1); b.inputs['Emission Color'].default_value=(.10,1,.30,1); b.inputs['Emission Strength'].default_value=1.1; box('lcdw',(FXR+.0018,RY-.052,LZ-.004),(.002,.060,.024),mat('m5_lcdw',(.006,.010,.007),.12),.0006); small('CH 09',(FXR+.0031,RY-.052,LZ-.004),.0165,dg_)
for y,r in KN:
    z_=RZ-.020; lathe('knob',(FS,RY+y,z_),[(.0004,r*1.16),(.0014,r*1.16),(.0022,r*1.08),(.0028,r*1.0),(.0034,r),(.0128,r*.93),(.0142,r*.90),(.0150,r*.82),(.0150,r*.70),(.0145,r*.66),(.0145,r*.02)],pttm,flute=26,dep=.0009,rng_=(4,5),rot=y*40)
    a=y*37; box('kl',(FS+.0153,RY+y-math.sin(a)*r*.62,z_+math.cos(a)*r*.62),(.0006,.0011,r*.55),white,0).rotation_euler=(a,0,0)
    for i in range(11): t=lerp(-2.3,2.3,i/10); box('kt',(FS+.0001,RY+y-math.sin(t)*r*1.42,z_+math.cos(t)*r*1.42),(.0002,.0005,.0016),white,0).rotation_euler=(t,0,0)
small('VOL',(FS+.0001,RY-.076,RZ-.0045+.0002),.0030,white); small('SQL',(FS+.0001,RY-.044,RZ-.0045+.0002),.0030,white)
lathe('jackr',(FS,JK.y,JK.z),[(0,.0074),(.0012,.0074),(.0016,.0070),(.0016,.0062),(.0060,.0062),(.0064,.0058),(.0064,.0046)],steel,flute=6,dep=.0006,rng_=(0,1)); lathe('jackp',(FS+.0050,JK.y,JK.z),[(0,.0055),(.0006,.0058),(.0090,.0058),(.0096,.0052),(.0130,.0040),(.0190,.0032),(.0195,.0020)],rub,flute=18,dep=.0005,rng_=(1,2)); JK.x=FS+.010
tq=box('rtape',(FS+.0002,RY+.004,RZ-.0285),(.00025,.052,.0095),mat('m5_masktape2',(.40,.32,.17),.8),0); tq.rotation_euler=(-.035,0,0); small('LEAVE ON 9',(FS+.0005,RY+.004,RZ-.0285),.0066,mat('m5_pen2',(.02,.03,.10),.7),rot=(math.pi/2-.035,0,math.pi/2),font='LXGWWenKaiTC-Regular.ttf')

HK=Vector((-.790,.020,1.802)); box('hookplate',(HK.x-.008,HK.y,HK.z),(.004,.030,.046),alu,.0012)
for z in(-.016,.016): screw((HK.x-.005,HK.y,HK.z+z),.0032,a=z*60)
hook=kid(link(D.objects.new('hook',None))); hook.location=(HK.x-.006,HK.y,HK.z-.004)
def wirep(name,P_,r,m,par,cyc=False):
    cu=D.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=5; cu.use_fill_caps=True; sp=cu.splines.new('NURBS'); sp.points.add(len(P_)-1); sp.use_endpoint_u=True; sp.order_u=3; sp.resolution_u=12
    for q_,p in zip(sp.points,P_): q_.co=(*p,1)
    sp.use_cyclic_u=cyc; cu.materials.append(m); return kid(link(D.objects.new(name,cu)),par)
wirep('fork',[(.036,-.0085,.016),(.034,-.0085,.004),(.030,-.0085,-.002),(.010,-.0085,-.002),(.002,-.0075,-.002),(.000,0,-.002),(.002,.0075,-.002),(.010,.0085,-.002),(.030,.0085,-.002),(.034,.0085,.004),(.036,.0085,.016)],.0014,steel,hook)
hv=[]
for f in range(1,N+1):
    if f<UP: v=.13
    elif f<HANG: g=f-UP; v=-.06+.19*math.exp(-g/3.0)*math.cos(g*1.7)
    else: g=f-HANG; v=.13+.17*math.exp(-g/4.0)*math.cos(g*1.15)
    hv.append(v)
bake(hook,'rotation_euler',hv,1)

mic=kid(link(D.objects.new('mic',None))); mic.rotation_mode='XYZ'
sg=lambda v,e:np.sign(v)*np.abs(v)**e
def shell(name,c,h3,e1,e2,m,par,fn=None,nu=144,nv=90):
    ph=np.linspace(-1,1,nv+2)[1:-1]; ph=np.sign(ph)*(1-(1-np.abs(ph))**1.0)*math.pi/2; th=np.linspace(0,2*math.pi,nu,endpoint=False)
    A,B=np.meshgrid(ph,th,indexing='ij'); X=h3[0]*sg(np.cos(A),e1)*sg(np.cos(B),e2); Y=h3[1]*sg(np.cos(A),e1)*sg(np.sin(B),e2); Z=h3[2]*sg(np.sin(A),e1)
    if fn: X,Y,Z=fn(X,Y,Z)
    vs=np.stack([X,Y,Z],-1).reshape(-1,3); top=vs[-nu:].mean(0); bot=vs[:nu].mean(0); vs=np.concatenate([vs,[bot],[top]]); k=nv*nu
    fs=[(j*nu+i,j*nu+(i+1)%nu,(j+1)*nu+(i+1)%nu,(j+1)*nu+i) for j in range(nv-1) for i in range(nu)]+[(k,(i+1)%nu,i) for i in range(nu)]+[(k+1,(nv-1)*nu+i,(nv-1)*nu+(i+1)%nu) for i in range(nu)]
    me=D.meshes.new(name); me.from_pydata(vs.tolist(),[],fs); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.materials.append(m); o=kid(link(D.objects.new(name,me)),par); o.location=c; return o
def bodyf(X,Y,Z):
    t=Z/.047; w=1-.085*(1-t)/2-.05*np.exp(-((t+.25)/.45)**2); Y=Y*w; X=np.where(X>0,X*(1-.10*(1-t)/2)+.0022*(1-(Y/.029)**2)*np.clip(1-t**4,0,1),X*.92); return X,Y,Z
body=shell('mic_body',(.0195,0,-.012),(.0165,.0290,.047),.24,.36,black,mic,bodyf)
def capsule_cut(name,cy,cz,w,h,x0,x1):
    r=h/2; P_=[(cy+(w/2-r)+r*math.cos(a),cz+r*math.sin(a)) for a in np.linspace(-math.pi/2,math.pi/2,9)]+[(cy-(w/2-r)+r*math.cos(a),cz+r*math.sin(a)) for a in np.linspace(math.pi/2,1.5*math.pi,9)]; n_=len(P_)
    return [(x0,*p) for p in P_]+[(x1,*p) for p in P_],[(i,(i+1)%n_,n_+(i+1)%n_,n_+i) for i in range(n_)]+[tuple(range(n_))[::-1],tuple(range(n_,2*n_))]
vs=[];fs_=[]
for i in range(8):
    z=.0225-i*.0046; w=.0400-.0075*abs((i-3.5)/3.5)**2.2; a_,b_=capsule_cut('s',0,z,w,.0025,.0080,.0290); k=len(vs); vs+=a_; fs_+=[tuple(q+k for q in f) for f in b_]
me=D.meshes.new('slots'); me.from_pydata(vs,[],fs_); me.validate(); cutr=kid(link(D.objects.new('slots',me)),mic); cutr.location=(.0195,0,-.012+.0060); cutr.hide_render=True; cutr.display_type='WIRE'
cav=box('cavity',(.0285,0,.0004),(.0110,.0430,.0400),black,0,mic); cav.hide_render=True; cav.display_type='WIRE'
bo=body.modifiers.new('cavity','BOOLEAN'); bo.operation='DIFFERENCE'; bo.object=cav; bo.solver='EXACT'
cl,nt,b=ntree('mic_cloth'); tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'],sp.inputs[0]); w_=[ma(nt,'ABSOLUTE',ma(nt,'SINE',ma(nt,'MULTIPLY',ma(nt,'ADD',sp.outputs[k],ma(nt,'MULTIPLY',nse(nt,90,2),.0008)),math.pi/.00072))) for k in(1,2)]
wv=ma(nt,'MINIMUM',w_[0],w_[1]); th=rng(nt,wv,.25,.62,1,0); lint_=rng(nt,nse(nt,130,5,.7),.50,.68,0,.7); nt.links.new(mixc(nt,lint_,mixc(nt,th,(.006,.006,.006),(.19,.18,.16)),(.26,.235,.19)),b.inputs['Base Color']); b.inputs['Roughness'].default_value=.5
bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.8; bp.inputs['Distance'].default_value=.0003; nt.links.new(th,bp.inputs['Height']); nt.links.new(bp.outputs[0],b.inputs['Normal'])
vs=[(float(.0318+.0008*math.cos(a_*2.6)*math.cos(b_*2.6)+.00025*math.sin(a_*9+b_*5)),float(a_*.0424),float(.0004+b_*.0394)) for b_ in np.linspace(-.5,.5,25) for a_ in np.linspace(-.5,.5,25)]
me=D.meshes.new('mic_clothm'); me.from_pydata(vs,[],[(j*25+i,j*25+i+1,(j+1)*25+i+1,(j+1)*25+i) for j in range(24) for i in range(24)]); me.polygons.foreach_set('use_smooth',[True]*576); me.materials.append(cl); kid(link(D.objects.new('mic_cloth',me)),mic)
bo=body.modifiers.new('slots','BOOLEAN'); bo.operation='DIFFERENCE'; bo.object=cutr; bo.solver='EXACT'
FF=.0195+.0165+.0010
rr=[];
for cx,cz,a0 in((.0185,.0165,0),(-.0185,.0165,90),(-.0185,-.0150,180),(.0185,-.0150,270)):
    for a in np.linspace(a0,a0+90,7): rr.append((FF+.0008-.0014*abs(cz)/.02,cx+.0045*math.cos(math.radians(a)),-.002+cz+.0045*math.sin(math.radians(a))))
wirep('lip',rr,.00055,black,mic,True)
def pttf(X,Y,Z): return X,Y+np.where(Y>0,.00045*np.sin(Z*2*math.pi/.0052)*np.clip(1.2-(Z/.019)**4,0,1)-.0016*np.exp(-(Z/.010)**2),0),Z
ptt=shell('mic_ptt',(.0195,.0290,-.001),(.0088,.0058,.0235),.32,.42,pttm,mic,pttf,96,120)
half=lambda f:0*(ease(HALF,HALF+7,f)-ease(HALF+11,HALF+16,f))
bake(ptt,'location',[.0290-.0030*(ease(TX-3,TX,f)-ease(OFF-1,OFF+3,f)+half(f)) for f in range(1,N+1)],1)
dome('mic_led',(FF-.0002,-.0160,.0262),.0021,.0016,None or lens_mat('m5_micled')[0],mic); RM=next(n for n in D.materials['m5_micled'].node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Emission Strength']; lathe('ledr',(FF-.0004,-.0160,.0262),[(0,.0034),(.0006,.0034),(.0010,.0030),(.0013,.0027),(.0012,.0023),(.0004,.0022)],steel,mic)
box('badge',(FF+.0004,0,-.0305),(.0010,.0300,.0085),alu,.0004,mic); small('PUSH TO TALK',(FF+.0010,0,-.0305),.0036,ink,mic); [screw((FF+.0002,s_*.0195,-.0440),.0020,mic,.4+s_) for s_ in(-1,1)]
tapem=mat('m5_masktape',(.40,.32,.17),.8); tr_=np.random.default_rng(5); nx,nz=25,9; jl,jr=tr_.uniform(-.0009,.0009,nz),tr_.uniform(-.0009,.0009,nz); vs=[(.0002-1.2*((i/(nx-1)-.5)*.025)**2+.00016*math.sin(i*1.9+j*.7)+(.011*max(0,i/(nx-1)-.9) if j<4 else 0),(i/(nx-1)-.5)*.025+(jl[j] if i==0 else jr[j] if i==nx-1 else 0),(j/(nz-1)-.5)*.0095) for j in range(nz) for i in range(nx)]
me=D.meshes.new('mtape'); me.from_pydata(vs,[],[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(nz-1) for i in range(nx-1)]); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.materials.append(tapem); tq=kid(link(D.objects.new('mtape',me)),mic); tq.location=(FF-.0004,.0015,-.0415); tq.rotation_euler=(.05,0,0); small('VAN 2',(FF+.0001,.0015,-.0415),.0080,mat('m5_pen',(.02,.03,.10),.7),mic,rot=(math.pi/2+.05,0,math.pi/2),font='LXGWWenKaiTC-Regular.ttf')
disc('knob_b',(.0010,0,0),.0075,.0045,steel,36,mic); disc('knob_s',(.0045,0,0),.0040,.006,steel,24,mic)
def relief(X,Y,Z): r=1-.28*(1-(Z/.016+1)/2)+.10*np.sign(np.sin(Z*2*math.pi/.0046)); return X*r,Y*r,Z
shell('relief',(.0195,0,-.068),(.0066,.0066,.0160),.2,1.0,rub,mic,relief,40,120)
TAIL=Vector((.0195,0,-.083))
REST=Vector((HK.x+.0145,HK.y,HK.z+.0035)); HOLD=Vector((-.385,.720,1.990))
HL=2.420-HOLD.z
def swing(f):
    if f<STOP: return 0.,0.
    a=b=0.
    for f0,A in((STOP,1.0),(312,.62),(OFF,.22)):
        g=f-f0
        if g>0: a+=.030*A*math.exp(-g/75)*math.sin(g*.163); b+=.185*A*math.exp(-g/58)*math.sin(g*.262)
    return a,b
def mpos(f):
    if f<UP: return REST.copy(),Vector((0,0,0))
    if f<BACK:
        a=ease(UP,UP+11,f); q0=max(0,min(1,(f-OUT+6)/(STOP-OUT+6))); u=.35*q0*q0*(3-2*q0)+.65*(q0**3*(q0*(6*q0-15)+10)*.45+.55*(q0-math.sin(2*math.pi*q0)/(2*math.pi))); mj=lambda a_,b_:(lambda q_:q_**3*(q_*(6*q_-15)+10))(max(0,min(1,(f-a_)/(b_-a_)))); s1,s2=mj(OUT-6,OUT+24),mj(OUT+32,STOP); u=lerp(u,.24*s1+.76*s2,.65*HANDHELD**.5); p=REST+Vector((.036*a,0,.024*a)); p=p.lerp(HOLD,u); p.x+=.11*math.sin(u*math.pi); p.z-=.03*math.sin(u*math.pi)
        t=f/30; w=ease(120,176,f); p.y+=HL*swing(f)[0]; p.z-=.0012*ease(TX-3,TX,f); p.x+=.010*math.sin(a*math.pi*.5)*ease(UP,UP+30,f); h_=half(f)/.52
        wr=math.sin(math.pi*s1)*.6+math.sin(math.pi*s2); hold_=ease(OUT+16,OUT+28,f)*(1-ease(OUT+32,OUT+46,f)); set_=math.exp(-max(0,f-STOP+8)/9)*math.sin(max(0,f-STOP+8)*.42)*(f>STOP-8); p+=Vector((.012*wr,0,.016*math.sin(math.pi*s2)-.009*hold_-.004*set_)); wr*=HANDHELD**.5; hold_*=HANDHELD; set_=0; tz=ease(OUT,OUT+20,f); p+=Vector((noise.noise((t*2.6,1,7)),noise.noise((t*2.3,2,7)),noise.noise((t*2.9,3,7))))*.0011*tz*HANDHELD*(f<STOP)
        lift=ease(STOP-14,STOP+10,f)-.45*ease(OFF-2,OFF+20,f)+.35*h_
        pull=ease(OUT-4,OUT+22,f)*(.80-.20*ease(STOP-10,STOP+4,f)); jit=lambda k_:noise.noise((t*3.1,k_,11))*.022*tz*HANDHELD*(f<STOP); return p,Vector((-pull+.10*hold_+.07*set_+jit(1)+swing(f)[1]+.035*h_+.06*a*(1-u)*math.sin((f-UP)*.21)*math.exp(-(f-UP)/16),-.22*math.sin(u*math.pi)-.06*w-.10*wr+jit(2),.34*u+.05*math.exp(-max(0,f-STOP)/60)*math.sin((f-STOP)*.11)*(f>=STOP)+.13*wr-.05*set_+jit(3)))
    p0,r0=mpos(BACK-1); p0=p0+Vector((.010,0,.013))*ease(BACK,BACK+9,f); sm=lambda a,b:(lambda q_:.45*q_+.55*q_*q_*(3-2*q_))(max(0,min(1,(f-a)/(b-a)))); u=.10*ease(BACK,BACK+26,f)+.90*ease(BACK+6,HANG-12,f)*.5+.90*sm(BACK+6,HANG-12)*.5; up=REST+Vector((.034,.0,.022)); p=p0.lerp(up,u); p.x+=.07*math.sin(u*math.pi); p.z-=.025*math.sin(u*math.pi); r=r0*(1-u); p=p.lerp(REST,ease(HANG-13,HANG,f))
    if f>=HANG: g=f-HANG; p.z-=.0042*math.exp(-g/4)*math.cos(g*1.15); r=Vector((.05*math.exp(-g/14)*math.sin(g*.42),0,0))
    return p,r
MP=[mpos(f) for f in range(1,N+1)]
hang=kid(link(D.objects.new('hang',None))); hang.location=(HOLD.x,HOLD.y,2.420)
wirep('mic_hanger',[(.0032,.0010,.004),(.0032,.0010,-.10),(.0036,.0022,-.24),(.0032,.0012,-HL+.060),(.0032,.0030,-HL+.030),(.0032,.0062,-HL+.012),(.0032,.0064,-HL-.001),(.0032,.0040,-HL-.0056),(.0032,0,-HL-.0064),(.0032,-.0042,-HL-.0052),(.0032,-.0066,-HL+.002),(.0036,-.0082,-HL+.010)],.00115,steel,hang)
for z_ in(.034,.0372,.0404,.0436): ring('mic_hanger_t',(.0032,.0022,-HL+z_),.0019,.0008,steel,hang).rotation_euler=(0,math.pi/2,0)
bake(hang,'rotation_euler',[(swing(f)[0] if f<BACK else swing(BACK)[0]+.035*math.exp(-(f-BACK)/40)*math.sin((f-BACK)*.17)) for f in range(1,N+1)],0)
for f,(p,r) in enumerate(MP,1): mic.location=p; mic.rotation_euler=r; mic.keyframe_insert('location',frame=f); mic.keyframe_insert('rotation_euler',frame=f)

cordm=plastic('cord_pvc',(.017,.017,.018),polish=.35,rough=(.30,.55),grain=1200,gr=.2); nt=cordm.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); ge=nt.nodes.new('ShaderNodeNewGeometry'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(ge.outputs['Normal'],sp.inputs[0]); du=ma(nt,'MULTIPLY',rng(nt,sp.outputs[2],.1,.9),rng(nt,nse(nt,75,6,.7),.40,.62,.05,.75)); old=b.inputs['Base Color'].links[0].from_socket; nt.links.new(mixc(nt,du,old,(.24,.215,.18)),b.inputs['Base Color'])
lint=mat('m5_lint',(.42,.38,.32),.95); TN=98; PP=18; M_=TN*PP; K_=8; CIR=.0325; q=np.linspace(0,1,M_); WR=.00150
LR=np.random.default_rng(19); NF=520; f_i=LR.integers(PP*2,M_-PP*2,NF); f_a=LR.uniform(0,2*np.pi,NF); f_l=LR.uniform(.0015,.0065,NF); f_v=LR.normal(size=(NF,2,3))
def cord(f):
    p,r=MP[f-1]; A=np.array(JK)+np.array((.012,0,0)); RT_=Euler(r).to_matrix(); B=np.array(p+RT_@TAIL); d=np.linalg.norm(B-A); sl=max(0,1-d/.80); drop=.012+.125*sl**1.3
    P1=A+np.array((.05,0,-drop*.9)); P2=B+np.array(RT_@Vector((0,0,-.030-.03*sl-drop*.55))); s=q[:,None]; C=(1-s)**3*A+3*(1-s)**2*s*P1+3*(1-s)*s*s*P2+s**3*B
    if f>=STOP-14: C[:,2]+=np.sin(q*np.pi)*.006*math.sin((f-STOP+14)*.95)*math.exp(-(f-STOP+14)/16)
    cs=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]); Lc=cs[-1]; C=np.stack([np.interp(q*Lc,cs,C[:,i]) for i in range(3)],1)
    rad=math.sqrt(max(.0024**2,(CIR**2-(Lc/TN)**2)/(4*math.pi**2))); rv=rad*np.clip(np.minimum(q,1-q)*TN/1.4,0,1); Tn=np.gradient(C,axis=0); Tn/=np.linalg.norm(Tn,axis=1)[:,None]; X=np.cross(Tn,np.array((.9,.25,.35))); X/=np.linalg.norm(X,axis=1)[:,None]; Y=np.cross(Tn,X); th=q*TN*2*np.pi
    H=C+X*(np.cos(th)*rv)[:,None]+Y*(np.sin(th)*rv)[:,None]; Tt=np.gradient(H,axis=0); Tt/=np.linalg.norm(Tt,axis=1)[:,None]+1e-9; ou=H-C+X*1e-7; n1=ou-Tt*(ou*Tt).sum(1)[:,None]; n1/=np.linalg.norm(n1,axis=1)[:,None]+1e-12; n2=np.cross(Tt,n1)
    tube=np.concatenate([H+WR*(n1*math.cos(2*math.pi*k/K_)+n2*math.sin(2*math.pi*k/K_)) for k in range(K_)])
    a=H[f_i]+WR*(n1[f_i]*np.cos(f_a)[:,None]+n2[f_i]*np.sin(f_a)[:,None]); o1=n1[f_i]*np.cos(f_a)[:,None]+n2[f_i]*np.sin(f_a)[:,None]; m_=a+(o1*.5+f_v[:,0]*.45)*f_l[:,None]*.5; e_=m_+(f_v[:,1]*.6+o1*.2)*f_l[:,None]*.5; w_=Tt[f_i]*.00004
    return np.concatenate([tube,a-w_,a+w_,m_-w_,m_+w_,e_]).astype(np.float32)
v0=cord(1); B0=M_*K_; fc=[(k*M_+i,k*M_+i+1,((k+1)%K_)*M_+i+1,((k+1)%K_)*M_+i) for k in range(K_) for i in range(M_-1)]; nf_=len(fc); fc+=[(B0+i,B0+NF+i,B0+3*NF+i,B0+2*NF+i) for i in range(NF)]+[(B0+2*NF+i,B0+3*NF+i,B0+4*NF+i) for i in range(NF)]
me=D.meshes.new('cord'); me.from_pydata(v0.tolist(),[],fc); me.polygons.foreach_set('use_smooth',[True]*len(fc)); me.materials.append(cordm); me.materials.append(lint); me.polygons.foreach_set('material_index',[0]*nf_+[1]*(2*NF)); cd_=kid(link(D.objects.new('cord',me))); cd_.shape_key_add(name='b')
fl=sorted({1,*range(UP-1,STOP+30,2),*range(STOP+36,BACK-3,8),*range(BACK-2,HANG+18,3),N}); ks=[(1,None)]
for f in fl[1:]: kb=cd_.shape_key_add(name=f'k{f}'); kb.data.foreach_set('co',cord(f).ravel()); ks.append((f,kb))
for j,(f,k) in enumerate(ks):
    if k is None: continue
    for g,v in [(ks[j-1][0],0),(f,1)]+([(ks[j+1][0],0)] if j+1<len(ks) else []): k.value=v; k.keyframe_insert('value',frame=g)
linear(me.shape_keys)

def ks_(sock,vals):
    for f,v in vals: sock.default_value=v; sock.keyframe_insert('default_value',frame=f)
on=[(1,0),(TX-1,0),(TX,1),(OFF-1,1),(OFF,.15),(OFF+4,0)]
ks_(RE,[(f,.008+2.4*v) for f,v in on]); ks_(RM,[(f,.008+4.4*v) for f,v in on])
for nm,par,loc,e in(('RED_tx',None,(FS+.030,LY,LZ),.050),('RED_mic',mic,(FF+.022,-.0160,.0262),.032)):
    ld=D.lights.new(nm,'POINT'); ld.color=(1,.022,.007); ld.shadow_soft_size=.003; lo=kid(link(D.objects.new(nm,ld)),par); lo.location=loc; lo.visible_camera=False; lo.visible_glossy=False
    for f,v in on: ld.energy=e*v; ld.keyframe_insert('energy',frame=f)
y=0; vals=[]
for f in range(1,N+1):
    hs=noise.noise(Vector((f*.23,1,2)))*.07+noise.noise(Vector((f*.71,5,2)))*.05
    t_=.10+hs*.8 if f<TX else ((.62+hs*2.2+.38*math.exp(-(f-TX)/5)) if f<OFF else .05+hs*.5); y+=(t_-y)*(.5 if t_>y else .20); vals.append(.78-1.56*y)
bake(nd,'rotation_euler',vals,0); ks_(ME,[(f,(.17-.07*v)) for f,v in on])

TAPES=ARC.tape_rack(van)
def rack2(z0,y0,keep):
    old=set(O); T2=ARC.tape_rack(van,years=(2007,2026),y0=y0,z0=z0,per_year=1); mid=z0+.1; up=[e for e in T2 if e.location.z>mid]; lo_=[e for e in T2 if e.location.z<=mid]
    for o in O:
        if o not in old and o.name.startswith('arc_board') and o.location.z<mid: o.hide_render=True
    return up,lo_
UPR,LOW=rack2(1.773,.935,1); TAPES+=UPR; LYING=[]
for k,e in enumerate(LOW):
    if k<6: e.location=(-.598+.004*(k%3),(.425,.585,.742,.985,1.140,1.300)[k],1.9290); e.rotation_euler=(-math.pi/2,0,0); LYING.append(e); TAPES.append(e)
    else:
        for ch in e.children: ch.hide_render=True
PRINTS=ARC.print_wall(van)
for o in [*PRINTS,*[o for o in O if o.name.startswith('arc_year')]]: o.location.x-=.0275
near_=[o for o in PRINTS if -.33<o.location.y<.14 and abs(o.location.z-1.80)<.13]
for o in near_: o.scale.z=.30
for i_,y_,z_,w_,a_ in((9,-.006,1.822,.172,-.05),(5,.165,1.800,.165,.07)):
    o=kid(ARC.photo(i_,w=w_,seed=70+i_)); o.location=(-.7982+.0003*i_/9,y_,z_); o.scale.z=.12; o.rotation_euler=(math.pi/2,a_,math.pi/2); PRINTS.append(o)
for k,o in enumerate(PRINTS):
    a0=o.rotation_euler[0]
    for f in range(1,N+1,6): o.rotation_euler[0]=a0+.010*math.sin(f/30*(1.1+k%5*.2)+k); o.keyframe_insert('rotation_euler',index=0,frame=f)

import random; TR=random.Random(19)
CS=[plastic(f'arc_pl{i}',c,edge=e,polish=.45,grain=1500,rough=(.13,.36),gr=.22,crk=.12) for i,(c,e) in enumerate((((.026,.026,.029),(.17,.165,.155)),((.055,.043,.034),(.22,.18,.14)),((.020,.032,.062),(.15,.18,.24)),((.080,.024,.019),(.28,.14,.11))))]
def oldpaper(name,col,stain):
    m,t,b=ntree(name); L=t.links.new; uv=t.nodes.new('ShaderNodeUVMap'); sp=t.nodes.new('ShaderNodeSeparateXYZ'); L(uv.outputs[0],sp.inputs[0])
    d=lambda s_:ma(t,'MINIMUM',s_,ma(t,'SUBTRACT',1,s_)); ed=ma(t,'MINIMUM',d(sp.outputs[0]),ma(t,'MULTIPLY',d(sp.outputs[1]),3.2)); n1=nse(t,55,6,.65); n2=nse(t,420,4,.7); e_=rng(t,ma(t,'ADD',ed,ma(t,'MULTIPLY',ma(t,'SUBTRACT',n1,.5),.30)),.0,.16,1,0)
    c=mixc(t,rng(t,n1,.35,.7,0,.6),col,tuple(v*.66 for v in col)); c=mixc(t,ma(t,'MULTIPLY',e_,.8),c,stain); cr=ma(t,'MULTIPLY',rng(t,ma(t,'ABSOLUTE',ma(t,'SUBTRACT',nse(t,26,2,.4,(1,.35,1.3),.6),.5)),.0,.010,1,0),rng(t,n1,.45,.60)); c=mixc(t,ma(t,'MULTIPLY',cr,.55),c,tuple(min(1,v*1.5) for v in col)); L(c,b.inputs['Base Color']); b.inputs['Roughness'].default_value=.78
    bp=t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.35; bp.inputs['Distance'].default_value=.0003; L(ma(t,'SUBTRACT',ma(t,'ADD',n1,ma(t,'MULTIPLY',n2,.25)),ma(t,'MULTIPLY',cr,1.2)),bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal']); return m
PL=[oldpaper('arc_pp0',(.44,.38,.26),(.20,.11,.04)),oldpaper('arc_pp1',(.50,.46,.37),(.24,.15,.07)),oldpaper('arc_pp2',(.36,.24,.11),(.14,.07,.03))]
def penm(name,a,b_,lo=.30,hi=.36):
    m,nt,b=ntree(name); nt.links.new(mixc(nt,rng(nt,nse(nt,300,4,.7),.40,.62),a,b_),b.inputs['Base Color']); nt.links.new(rng(nt,nse(nt,900,3,.7,(1,1,.25)),lo,hi,.25,1),b.inputs['Alpha']); b.inputs['Roughness'].default_value=.55; return m
MK,BP,RD,FD,PR_=penm('arc_pen_marker',(.010,.010,.012),(.030,.030,.034)),penm('arc_pen_blue',(.016,.026,.125),(.05,.07,.20),.38,.50),penm('arc_pen_red',(.26,.018,.014),(.34,.06,.04)),penm('arc_pen_faded',(.13,.085,.055),(.22,.16,.10),.40,.52),penm('arc_pen_print',(.012,.012,.012),(.03,.03,.03),.2,.25)
LX,LJ,MS,ZM,KL,NS='LXGWWenKaiTC-Regular.ttf','LiuJianMaoCao-Regular.ttf','MaShanZheng-Regular.ttf','ZhiMangXing-Regular.ttf','ZCOOLKuaiLe-Regular.ttf','NotoSansSC-Regular.otf'
HANDS=[(LX,BP,.90,.000),(ZM,MK,1.02,.016),(KL,MK,.88,.000),(LJ,BP,1.05,.004),(NS,PR_,.66,.000),(MS,MK,.98,.000),(LX,RD,.84,.010),(ZM,FD,1.0,.004),(LX,MK,.98,.022),(LJ,MK,1.04,.018),(KL,BP,.80,-.004)]
YH={y:HANDS[(i*4+i//3)%len(HANDS)] for i,y in enumerate(range(2007,2027))}
def label(o,w,h,r):
    nx,nz=7,15; vs=[];uv=[]; cy,cz=r.choice((-1,1)),r.choice((-1,1)); lift=r.choice((.0006,.0015,.0040)); jg=[r.uniform(-.0005,.0005) for _ in range(64)]
    for j in range(nz):
        for i in range(nx):
            u,v=i/(nx-1),j/(nz-1); q_=max(0,((u-.5)*cy+(v-.5)*cz*1.0)-.62)*2.6; vs.append((.0002+lift*q_*q_+.00012*math.sin(v*9+cy),(u-.5)*w+(jg[j] if i in(0,nx-1) else 0)-cy*q_*q_*.0015,(v-.5)*h+(jg[20+i] if j in(0,nz-1) else 0))); uv.append((u,v))
    me=D.meshes.new('arc_lab'); me.from_pydata(vs,[],[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(nz-1) for i in range(nx-1)]); l=me.uv_layers.new(name='UVMap')
    for k in me.loops: l.data[k.index].uv=uv[k.vertex_index]
    me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.materials.append(PL[r.choice((0,0,1,1,2))]); o.data=me
GAP={9}; FIT=[]
for k,e in enumerate(TAPES):
    if k in GAP:
        for ch in e.children: ch.hide_render=True
        continue
    pull=TR.choice((0,0,0,0,.004,.009,-.006)); e.location.x+=pull; e.rotation_euler=(e.rotation_euler.x+TR.gauss(0,.010)+(.075 if k-1 in GAP else -.06 if k+1 in GAP else 0),0,TR.gauss(0,.022)); yr=next((c_.data.body for c_ in e.children if c_.name.startswith('arc_txt') and len(c_.data.body)==4),'2007'); hand=YH[int(yr)]; hw=TR.uniform(.62,.80); hh=TR.uniform(.64,.80); tilt=TR.gauss(0,.045)
    for ch in e.children:
        n_=ch.name.split('.')[0]
        if n_=='arc_case':
            ch.data.materials[0]=CS[TR.randrange(4)]; b_=ch.modifiers.new('b','BEVEL'); b_.width=.0011; b_.segments=3; b_.limit_method='NONE'; b_.harden_normals=True; ch.data.polygons.foreach_set('use_smooth',[True]*6)
            x_=max(v.co.x for v in ch.data.vertices); zz=max(v.co.z for v in ch.data.vertices)
            y_=max(v.co.y for v in ch.data.vertices)
            for s_ in(-1,1): box('arc_seam',(ch.location.x+x_-.0007,s_*(y_-.0022),ch.location.z),(.0016,.0005,zz*1.96),ink,0,e)
            for z_ in(-zz+.0035,-zz+.0062,zz-.0035,zz-.0062,zz-.0089): fine('arc_seam_rib',(ch.location.x+x_+.0001,0,ch.location.z+z_),(.0013,y_*2-.0085,.0011),ch.data.materials[0],.0004,e,seg=2)
        elif n_=='arc_lab':
            V_=[v.co.copy() for v in ch.data.vertices]; w_=.0305*hw+.003; h_=(max(v.z for v in V_)-min(v.z for v in V_))*hh/.70*.86; label(ch,w_,h_,TR); ch.rotation_euler=(tilt,0,0); ch.location.x=.0534
            if TR.random()<.38:
                o2=kid(link(D.objects.new('arc_lab_old',ch.data)),e); label(o2,w_*TR.uniform(.95,1.12),h_*TR.uniform(.80,1.08),TR); o2.location=(.0531,TR.uniform(-.002,.002),ch.location.z+TR.uniform(-.008,.010)); o2.rotation_euler=(tilt+TR.gauss(0,.07),0,0); ch.location.x=.0538
        elif n_=='arc_txt':
            big=len(ch.data.body)==4; ch.data.materials.clear(); ch.data.materials.append(hand[1]); ch.data.font=T.font(hand[0]); ch.data.offset=ch.data.size*hand[3]*TR.uniform(.7,1.2)*(1 if big else .6); ch.rotation_euler.y=(-math.pi/2 if big else 0)+tilt+TR.gauss(0,.03); ch.location.x=.05425; ch.location.y=TR.uniform(-.0012,.0012)
            FIT.append((ch,TR.uniform(.056,.066)*hand[2] if big else .0085*TR.uniform(.8,1.15),.0205*hw/.7 if big else .02)); ch.location.z=.0765+TR.uniform(-.002,.004) if big else .036+TR.uniform(-.001,.002)
bpy.context.view_layer.update()
for ch,w_,h_ in FIT:
    k_=min(w_/max(1e-5,ch.dimensions.x),h_/max(1e-5,ch.dimensions.y)); ch.scale=(k_,k_*TR.uniform(.94,1.06),1)
for o in O:
    if o.name.startswith('arc_board'): b_=o.modifiers.new('b','BEVEL'); b_.width=.0014; b_.segments=3; b_.limit_method='NONE'

import s02_props as PR
for n_,p_,r_ in(('pencil_used',(-.585,.735,1.9475),1.30),('cassette',(-.600,.500,1.9470),.35)):
    PR.place(n_,p_,r_,parent=van)
PR.cable(van,[(-.70,.555,1.925),(-.61,.560,1.916),(-.566,.566,1.905),(-.556,.575,1.84),(-.553,.590,1.70),(-.560,.60,1.57)],r=.0017); PR.cable(van,[(-.70,.90,1.93),(-.60,.915,1.918),(-.560,.925,1.89),(-.553,.930,1.75),(-.56,.935,1.57)],r=.0025)
for n_ in('屏1','屏2'):
    if n_ in D.materials: next(x for x in D.materials[n_].node_tree.nodes if x.type=='BSDF_PRINCIPLED').inputs['Emission Strength'].default_value=.05

for m in [m for m in D.materials if m.name.startswith('arc_print')]:
    t=m.node_tree; b=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED'); old=b.inputs['Base Color'].links[0].from_socket; g=nse(t,2600,2,.7); mm=t.nodes.new('ShaderNodeMix'); mm.data_type='RGBA'; mm.blend_type='OVERLAY'; mm.inputs[0].default_value=.38; bc=t.nodes.new('ShaderNodeVectorMath'); bc.operation='SCALE'; bc.inputs['Scale'].default_value=2.1; t.links.new(old,bc.inputs[0]); t.links.new(bc.outputs[0],mm.inputs[6]); t.links.new(g,mm.inputs[7])
    t.links.new(mixc(t,rng(t,nse(t,22,5,.65),.52,.72,0,.35),mm.outputs[2],(.30,.22,.12)),b.inputs['Base Color'])

def lamp(nm,loc,to,e,sz,col,spread=1.5):
    ld=D.lights.new(nm,'AREA'); ld.size=sz; ld.energy=e; ld.color=col; ld.spread=spread; lo=kid(link(D.objects.new(nm,ld))); lo.location=loc; lo.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); lo.visible_camera=False; return lo
WARM=(1,.68,.38)
for o in O:
    if o.type=='LIGHT' and re.match(r'(sl\d*|flood)(\.|$)',o.name): o.hide_render=True
def only_not(lo,names,tag):
    c_=D.collections.new(tag); [c_.objects.link(o) for o in O if o.name.startswith(names)]; lo.light_linking.receiver_collection=c_
    for q_ in c_.collection_objects: q_.light_linking.link_state='EXCLUDE'
TAPE_=('arc_case','arc_lab','arc_txt','arc_board','arc_seam')
WALL=(*TAPE_,'arc_photo','arc_tape','arc_year','plate','梁','隔热','墙棉','箔胶带','便利贴')
DARK=(*TAPE_,'显示器','cassette','medical','pencil')
k1=lamp('KEY_hook',(-.655,.320,1.965),(-.755,.02,1.79),.62,.030,WARM); only_not(k1,WALL,'LL_hook')
k2=lamp('KEY_hookbg',(-.560,.300,2.000),(-.795,-.050,1.822),.085,.03,WARM,.32); only_not(k2,TAPE_,'LL_bg')
k3=lamp('KEY_mic',(-.610,.990,2.185),(HOLD.x,HOLD.y,1.98),3.4,.045,WARM); only_not(k3,DARK,'LL_mic')
kt=lamp('KEY_tape',(-.46,1.02,2.30),(-.66,.55,2.04),1.0,.05,WARM)
for f,e in((1,1.0),(286,1.0),(334,.38),(420,.38),(452,.4)): kt.data.energy=e; kt.data.keyframe_insert('energy',frame=f)
def strip(nm,loc,to,e,L_):
    o=lamp(nm,loc,to,e,.02,(.52,.74,1.0)); o.data.shape='RECTANGLE'; o.data.size=L_; o.data.size_y=.018; return o
only_not(strip('KEY_street',(-.545,.420,2.270),(HOLD.x,HOLD.y,HOLD.z),.9,.30),DARK,'LL_street')
only_not(strip('KEY_street2',(-.660,-.230,1.985),(-.755,.02,1.80),.06,.20),WALL,'LL_street2')
only_not(lamp('KEY_fill',(-.02,.36,2.16),(HOLD.x,HOLD.y,HOLD.z),.85,.30,(1,.86,.70)),(*WALL,*DARK,'radio'),'LL_fill')
low=lamp('KEY_low',(-.300,1.060,2.090),(-.55,.68,1.93),.16,.05,WARM); cl_=D.collections.new('LL_low'); [cl_.objects.link(ch) for e in LYING for ch in e.children]; low.light_linking.receiver_collection=cl_
lamp('KEY_edge',(-.46,.30,1.70),(HOLD.x,HOLD.y,1.97),.10,.12,(.40,.80,1))
for n_ in('灯_屏1','灯_屏2','灯_桌灯'):
    if n_ in O: O[n_].hide_render=True

def cp(f,u): v=cord(f)[:M_*K_].reshape(K_,M_,3).mean(0); i=int(u*(M_-1)); return Vector([float(x) for x in v[max(0,i-PP):i+PP].mean(0)])
def m0(f,dz=0,dy=0,dx=.03): p=MP[f-1][0]; return V(p.x+dx,p.y+dy,p.z+dz)
vc=lambda p,dz=0:V(p.x,p.y,p.z+dz)
K=[(1,V(-.205,.095,1.812),V(-.755,-.034,1.791),79),
   (36,V(-.216,.092,1.813),V(-.753,-.030,1.795),80),
]
P0,T0=V(-.226,.092,1.814),V(-.750,-.030,1.795)
def ms(f,dz=0,dy=0,dx=.03): q_=[MP[max(0,min(N-1,k_-1))][0] for k_ in range(f-13,f+14)]; p=sum(q_,Vector())/len(q_); return V(p.x+dx,p.y+dy,p.z+dz)
for f in range(56,169,8):
    k=ease(60,166,f); g=ease(66,110,f); w=ease(48,104,f); K.append((f,P0.lerp(ms(f,0,0,0)+Vector((-lerp(.530,.515,k),-lerp(.064,-.135,k),lerp(.006,-.004,k))),w),T0.lerp(ms(f,lerp(-.018,-.024,g),lerp(-.075,-.048,g)),w),lerp(81,80,k)))
K+=[(196,V(.095,.500,1.940),V(-.650,.645,2.020),83),(246,V(.105,.545,1.955),V(-.650,.688,2.030),83),(294,V(.115,.590,1.972),V(-.645,.705,2.036),84)]
for f,a_ in((330,0),(362,.05),(398,.12)): K.append((f,m0(f,0,0,0)+Vector((-(.630-.075*a_/.12),-(-.115-.03*a_/.12),.002)),m0(f,-.024+.006*a_/.12,-.026+.018*a_/.12),84+2*a_/.12))
for f in range(412,HANG+1,14):
    k=ease(398,HANG,f); g=.35*k+.65*(f-398)/(HANG-398); K.append((f,m0(f,0,0,0)+Vector((-lerp(.470,.535,g),-lerp(-.145,.080,g),lerp(.002,.012,g))),m0(f,lerp(-.014,-.012,g),lerp(0,-.018,g)),lerp(86,82,math.sin(g*math.pi)**2)+0*g))
K+=[(524,V(-.243,.100,1.819),V(-.752,.000,1.794),87),(540,V(-.256,.097,1.818),V(-.754,.002,1.794),90)]
K=sorted({k[0]:k for k in K}.values(),key=lambda k:k[0])
c=camera(K,N,shake=.45,seed=25)
F_=[(1,m0(1)),(20,m0(20))]+[(f,m0(f)) for f in range(26,171,6)]+[(198,V(-.667,.62,2.02)),(292,V(-.667,.68,2.03)),(320,m0(320))]+[(f,m0(f)) for f in range(326,537,8)]+[(540,m0(540))]

VI=van.matrix_world.inverted(); bpy.context.view_layer.update(); hid=0
for o in O:
    if o.hide_render or o.type in('LIGHT','CAMERA','EMPTY'): continue
    q_=o
    while q_.parent: q_=q_.parent
    if q_ is van or q_==van:
        if o.type!='MESH' or o.name.startswith(('mic','cord','cassette','arc','radio')): continue
        P_=[VI@o.matrix_world@Vector(c_) for c_ in o.bound_box]; lo_=[min(p[i] for p in P_) for i in range(3)]; hi_=[max(p[i] for p in P_) for i in range(3)]
        if not any(hi_[i]<a or lo_[i]>b for i,(a,b) in enumerate(((-1.1,.35),(-.65,1.75),(1.25,2.6)))): continue
    o.hide_render=True; hid+=1
print('S0205 不渲的物体',hid)
look.wear(.6,skip=('mic_','cord_','m5_lint','radio_','arc_pp','arc_pl','arc_pen'),bevel=0)
look.lowkey(key=['KEY_','RED_'],fill=.07); look.camera(c,focus=F_,frames=(1,N),fstop=5.6)
S.frame_set(1); print('S0205 keys',len(ks))

end("02-05",c)
