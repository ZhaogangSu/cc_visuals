"""render script"""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','lib'))
from kit07 import *
import text3d as T, look
import numpy as np
N=840; s=begin(N); O=D.objects; rnd=random.Random(707)

def say(who,a,b,zh,en): T.speak(who,zh,en=en,start=round(F(a)),dur=round((b-a)*FPS))
say('Sal',.5,2.9,'那个中国老头那边怎么办？','And the old Chinese guy?')
say('Anthony',3.1,4.8,'那边我有办法。','I got an idea about that.')
say('Anthony',5.8,7.1,'翁老板吗？','Mr. Weng?')
say('Anthony',7.3,10.8,'我是 Anthony。这件事我心里特别难受。',"It's Anthony. Listen, I feel sick about this.")
say('Anthony',11.0,13.4,'是谁害了您外甥，我查出来了。','I found out who hurt your nephew.')
say('Anthony',13.6,15.0,'是我们自己人，',"It's one of ours.")
say('Anthony',15.1,17.3,'给老爷子开车的 Richie。',"Richie, the old man's driver.")

say('Anthony',19.6,23.0,'还有一个谁都不认识的人。您的钱也是他们拿的。','Him and some guy nobody knows. They took your money, too.')
say('Anthony',23.2,27.1,'他们开一辆白色的林肯，从纽瓦克回来，走荷兰隧道。',"They're in a white Lincoln, coming back from Newark through the Holland Tunnel.")

if os.path.exists(os.path.join(ROOT,'sets','props_oranges.blend')):
    import oranges07; oranges07.put_oranges()
for n in ('power_box_01','烟管箍.001','外套_水池','cleaner_tin_01'):
    if n in O: O[n].hide_render=True
KNOT=Vector((2.575,.575,1.025)); PH=Vector((2.775,.590,.83)); NM=Vector((2.757,.548,.831))

import shadow07
SH=shadow07.build(N); bulb=SH['lamp']; piv=SH['pivot']; bulb.data.energy=106

import phones07
ph=phones07.phone('anthony',app='call',on=4.4,talk=5.6,off=27.2,loc=(2.775,.590,.8215),rot=(0,0,radians(158)),origin='back',light=.1)

def clamp(x): return min(1,max(0,x))
CX_,EDGE=2.945,.712; bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
def top(x,y):
    h=s.ray_cast(dg,Vector((x,y,.90)),Vector((0,0,-1))); return h[1].z if h[0] else 0
EDGE=max([y for y in (.66+q*.001 for q in range(90)) if top(CX_,y)>.812],default=EDGE); ZT=max(top(CX_,EDGE-.02),top(CX_,EDGE-.035)); R0=.0039; print('[07-07] 灶沿',EDGE,ZT)
def tubey(name,y0,y1,r,m,n=10,rough_=0,sd=1,droop=0,a0=0,bend=1):
    """render script"""
    g=np.random.RandomState(sd); M=28; V=[]; Fc=[]; w=g.normal(0,1,(n+1,M)); w=(w+np.roll(w,1,1)+np.roll(w,-1,1)+np.roll(w,1,0))/2
    for i_ in range(n+1):
        k=i_/n; y=y0+(y1-y0)*k; rr=r*(1-.35*k**6 if rough_ else 1)
        for j in range(M): a=2*pi*j/M; q=rr+rough_*w[i_,j]; V.append((q*cos(a)+bend*(.0016*sin((y+.047)*48)+.0005*sin(y*260)),y+rough_*.8*w[i_,(j+9)%M]*(i_ in(0,n)),q*sin(a)-droop*max(0,(y-a0)/.01)**1.8+bend*(.0011*sin((y+.047)*75)-.0004)))
    for i_ in range(n):
        for j in range(M): Fc.append((i_*M+j,i_*M+(j+1)%M,(i_+1)*M+(j+1)%M,(i_+1)*M+j))
    Fc+=[tuple(range(M)),tuple(range(n*M,(n+1)*M))[::-1]]; o=meshobj(name,V,Fc,m,True); o.data.set_sharp_from_angle(angle=radians(50)); return o
def ramp(m,scale,cols,det=5):
    """render script"""
    nt=m.node_tree; I=bsdf(m); tc=nt.nodes.new('ShaderNodeTexCoord'); nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=scale; nz.inputs['Detail'].default_value=det; cr=nt.nodes.new('ShaderNodeValToRGB'); E=cr.color_ramp.elements
    E[0].position,E[1].position=.36,.64; E[0].color,E[1].color=(*cols[0],1),(*cols[1],1); nt.links.new(tc.outputs['Object'],nz.inputs['Vector']); nt.links.new(nz.outputs[0],cr.inputs[0]); nt.links.new(cr.outputs[0],I['Base Color']); return cr
ashm=mat('烟_灰',(.4,.4,.4),.95,bump=.8,bscale=900); ramp(ashm,420,((.075,.070,.066),(.50,.485,.46)))
paper=mat('烟_纸',(.72,.69,.62),.8,sss=.25,bump=.25,bscale=1800); cork=mat('烟_滤嘴纸',(.45,.23,.08),.6); ramp(cork,700,((.30,.13,.035),(.52,.29,.11))); burn=mat('烟_焦边',(.030,.017,.010),.9,bump=.6,bscale=1500)
emb=mat('烟_火头',(.03,.012,.008),.9,0,6,(1,.16,.02),bump=.8,bscale=1200); er=ramp(emb,900,((.0,.0,.0),(1,.17,.02))); emb.node_tree.links.new(er.outputs[0],bsdf(emb)['Emission Color'])
BY=EDGE-.004
cig=empty('烟',(CX_,BY,ZT+R0+.0004)); L1=.0135
for o in (tubey('烟_滤嘴',-.047,-.026,R0+.00012,cork,8),tubey('烟_烟身',-.026,L1-.0016,R0,paper,30,.00010,8),tubey('烟_焦圈',L1-.0018,L1+.0002,R0*.985,burn,3,.00012,3),tubey('烟_火',L1,L1+.0022,R0*.93,emb,4,.00022,4)): o.parent=cig
A2=tubey('烟灰_长',L1+.0020,L1+.0190,R0*.92,ashm,26,.00034,5,.0010,L1); A1=tubey('烟灰_头',L1+.0190,L1+.0300,R0*.88,ashm,18,.00036,6,.0010,L1)
BR=((A1,1.55,.0245),(A2,3.12,.0105))
rn=random.Random(7)
def tremor(t):
    """render script"""
    e=.35+sum(exp(-abs(t-c)*(16 if t<c else 7)) for c in (.45,.95,1.50,1.95,2.32,2.62,2.86,3.06,3.3)); e*=1-clamp((t-4.2)/1.2)
    return e*(.55*sin(t*47)+.45*sin(t*71+1)),e*(.6*sin(t*53+2)+.4*sin(t*83))
def cpose(t):
    a,b=tremor(t); return Matrix.Translation((CX_,BY,ZT+R0+.0004+abs(a)*.00025))@Euler((radians(.8+.75*a),0,radians(-7+.55*b))).to_matrix().to_4x4()
for o in (cig,A1,A2): o.rotation_mode='QUATERNION'
def setk(o,M,f): o.location=M.to_translation(); o.rotation_quaternion=M.to_quaternion(); o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f)
for f in range(1,166):
    t=(f-1)/FPS; M=cpose(t); setk(cig,M,f)
    for i_,(o,tb,cy) in enumerate(BR):
        if t<=tb:
            ta=tremor(t-.045); sg=clamp((t-tb+.5)/.5)**2*.13+.030*(1+i_*.6)*ta[0]; setk(o,M@Matrix.Translation((0,L1+.002,0))@Matrix.Rotation(-sg,4,'X')@Matrix.Rotation(.028*ta[1],4,'Z')@Matrix.Translation((0,-L1-.002,0)),f)
        else:
            d=t-tb; M0=cpose(tb); c=M0@Vector((0,L1+cy,-.001)); r=(M0.to_3x3().to_4x4()@Matrix.Rotation(-.10-d*(7+3*i_),4,'X')@Matrix.Rotation(d*2.2,4,'Z')); p=c+Vector((.02*d,.05*d,-4.9*d*d)); setk(o,Matrix.Translation(p)@r@Matrix.Translation((0,-L1-cy,.001)),f)
def gone(o,t):
    """render script"""
    for f,v in ((0,False),(round(F(t)),True)): o.hide_render=v; o.keyframe_insert('hide_render',frame=f)
for o,tb,cy in BR: gone(o,tb+.42)

fl=tubey('烟灰屑_样',-.0005,.0005,.00055,ashm,3,.00022,9); fm=fl.data; O.remove(fl)
for i_ in range(26):
    tb=BR[i_%2][1]; o=O.new('烟灰屑',fm); s.collection.objects.link(o); k=rn.uniform(.4,1.25); o.scale=(k,)*3; o.rotation_euler=[rn.uniform(0,6) for _ in range(3)]; t0=tb+rn.uniform(0,.10); c=cpose(tb)@Vector((rn.gauss(0,.002),L1+.003+rn.random()*.012,-.002)); vt=rn.uniform(.25,.8); vx,vy=rn.gauss(0,.025),rn.gauss(.01,.025)
    for q in range(0,22): d=q/FPS; y=vt*(d-vt/9.8*(1-exp(-d*9.8/vt))); o.location=c+Vector((vx*d,vy*d,-y)); o.keyframe_insert('location',frame=F(t0)+q)
    vis(o,t0,t0+.7)

old=tubey('烟灰_掉的',-.0045,.0045,R0*.86,ashm,14,.00045,11,0,0,.4); old.location=(CX_+.021,BY-.012,ZT+R0*.70); old.rotation_euler=(.03,.4,1.05)
for i_ in range(70):
    o=O.new('烟灰末',fm); s.collection.objects.link(o); k=rn.uniform(.25,1.0); o.scale=(k,k,k*.6); x=CX_+rn.gauss(.012,.012); y=min(EDGE-.004,BY-abs(rn.gauss(.002,.014))); o.location=(x,y,ZT+.0003); o.rotation_euler=(0,0,rn.uniform(0,6))

bi=bsdf(emb)['Emission Strength']
for t,v in ((0,1.1),(1.5,1.1),(1.7,1.9),(2.6,1.2),(3.10,1.2),(3.2,3.),(4.0,1.8),(5.5,.5),(8,0)): bi.default_value=v; bi.keyframe_insert('default_value',frame=F(t))

def smoke(name,sd,h,amp,al):
    nR,M=170,12; V=[]; Fc=[]
    for i_ in range(nR+1):
        k=i_/nR; r=.0007+.0052*k**1.2
        for j in range(M): a=2*pi*j/M; V.append((r*cos(a),r*.45*sin(a),h*k))
    for i_ in range(nR):
        for j in range(M): Fc.append((i_*M+j,i_*M+(j+1)%M,(i_+1)*M+(j+1)%M,(i_+1)*M+j))
    m=D.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); L_=nt.links.new; nn=nt.nodes.new
    out=nn('ShaderNodeOutputMaterial'); mx=nn('ShaderNodeMixShader'); tr=nn('ShaderNodeBsdfTransparent'); tl=nn('ShaderNodeBsdfTranslucent'); tl.inputs[0].default_value=(.86,.88,.92,1); lw=nn('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5
    tc=nn('ShaderNodeTexCoord'); sp=nn('ShaderNodeSeparateXYZ'); fd=nn('ShaderNodeValToRGB'); fd.color_ramp.elements[0].color=(.2,.2,.2,1); fd.color_ramp.elements[1].color=(0,0,0,1); e=fd.color_ramp.elements.new(.12); e.color=(1,1,1,1); e=fd.color_ramp.elements.new(.45); e.color=(.45,.45,.45,1)
    a=nn('ShaderNodeMath'); a.operation='SUBTRACT'; a.inputs[0].default_value=1; b=nn('ShaderNodeMath'); b.operation='POWER'; b.inputs[1].default_value=1.6; c=nn('ShaderNodeMath'); c.operation='MULTIPLY'; g=nn('ShaderNodeMath'); g.operation='MULTIPLY'
    L_(lw.outputs['Facing'],a.inputs[1]); L_(a.outputs[0],b.inputs[0]); L_(tc.outputs['Generated'],sp.inputs[0]); L_(sp.outputs[2],fd.inputs[0]); L_(b.outputs[0],c.inputs[0]); L_(fd.outputs[0],c.inputs[1]); L_(c.outputs[0],g.inputs[0]); L_(g.outputs[0],mx.inputs[0]); L_(tr.outputs[0],mx.inputs[1]); L_(tl.outputs[0],mx.inputs[2]); L_(mx.outputs[0],out.inputs[0])
    for t,v in ((0,al),(4.0,al),(5.3,0)): g.inputs[1].default_value=v; g.inputs[1].keyframe_insert('default_value',frame=F(t))
    o=meshobj(name,V,Fc,m,True); o.location=(CX_+.002,BY+L1+.001,ZT+R0+.004); o.visible_shadow=False; vg=o.vertex_groups.new(name='h')
    for i_ in range(nR+1): vg.add(range(i_*M,(i_+1)*M),max(0,(i_/nR-.10)/.9)**1.5,'REPLACE')
    for ax,q,sc in (('X',0,.055),('Y',1,.065),('X',2,.018)):
        tx=D.textures.new(f'{name}{q}','CLOUDS'); tx.noise_scale=sc; e=empty(f'{name}风{q}',(sd+q*.7,sd*.3,0)); e.keyframe_insert('location',frame=1); e.location.z=.17*6; e.keyframe_insert('location',frame=181)
        for fc in fcurves(e):
            for kp in fc.keyframe_points: kp.interpolation='LINEAR'
        md=o.modifiers.new(f'飘{q}','DISPLACE'); md.texture=tx; md.texture_coords='OBJECT'; md.texture_coords_object=e; md.direction=ax; md.space='GLOBAL'; md.mid_level=.5; md.vertex_group='h'; md.strength=amp*(1 if q<2 else .25)
    gone(o,5.4); return o
smoke('烟缕A',3.1,.30,.10,.42); smoke('烟缕B',3.16,.26,.12,.26)

CG=Vector((CX_,BY+.004,ZT+.012))
POS=[(0,CG+Vector((.335,.105,.034))),(2.9,CG+Vector((.300,.110,.038))),(3.9,(3.20,.90,.99)),(5.0,(2.925,.845,1.255)),(7.3,(2.930,.855,1.250)),(9.4,(3.02,1.36,1.00)),(11.8,(2.50,2.20,.95)),(14.8,(1.78,2.78,.84)),(18,(1.36,2.84,.80)),(20.4,(1.33,2.70,.80)),(21.8,(1.72,2.48,.86)),(23.4,(2.55,1.90,.99)),(25.0,(3.20,1.16,1.06)),(26.5,(3.16,.70,1.03)),(27.3,(3.11,.54,1.005)),(28.05,(3.095,.51,1.0))]
LOOK=[(0,CG+Vector((-.01,.012,.006))),(2.9,CG+Vector((0,.014,.000))),(3.9,(2.84,.62,.85)),(5.0,(2.755,.575,.835)),(7.3,(2.752,.575,.835)),(9.4,(2.46,.35,1.02)),(11.8,(2.10,.1,1.10)),(14.8,(1.62,0,1.32)),(18,(1.44,0,1.36)),(20.4,(1.42,0,1.36)),(21.8,(1.72,0,1.27)),(23.3,(2.28,.3,1.10)),(25.0,(2.56,.55,.99)),(26.5,(2.575,.578,.968)),(28.05,(2.575,.583,.970))]
POS=[(a,tuple(b)) for a,b in POS]; LOOK=[(a,tuple(b)) for a,b in LOOK]
W0=(1.4,0,1.45); LENS=[(0,80),(2.8,80),(4.0,60),(5.0,62),(7.3,61),(9.6,48),(12,48),(16.5,40),(21.8,40),(23.3,42),(25,50),(27.2,56),(28,57)]
cam=camera(N,POS,LOOK,lens=LENS,hand=.6,seed=77,sway=(.004,.14))

look.lowkey(key=['灯_裸灯泡','手机冷光'],fill=.02)

bk=mat('黑旗布',(.002,.002,.002),1); fg=meshobj('黑旗_西',[(2.44,1.02,-.55),(2.44,3.3,-.55),(2.44,3.3,.55),(2.44,1.02,.55)],[(0,1,2,3)],bk)
for a in ('visible_camera','visible_glossy','visible_diffuse','visible_transmission','visible_volume_scatter'): setattr(fg,a,False)
key(bulb.data,'energy',[(0,106),(6.15,106),(6.5,58),(11.1,58),(11.4,50),(14.4,54),(17.6,104),(23.8,106),(26.8,230),(28,230)])
key(fg,'location',[(0,(0,0,2.75)),(23.6,(0,0,2.75)),(26.2,(0,0,1.60)),(28,(0,0,1.60))])
look.wear(.6,skip=('手机','地下室墙','烟')); look.haze(.008,box=((.02,.02,.02),(4.68,4.18,2.14)))
FZ=[(0,CG+Vector((0,.012,0))),(3.3,CG+Vector((0,.012,0))),(4.6,NM),(7.6,NM),(9.4,W0),(21.8,W0),(24.2,KNOT-Vector((0,0,.05))),(28,KNOT-Vector((-.02,.02,.05)))]
look.camera(cam,focus=[(round(F(t)),tuple(p)) for t,p in FZ],depth=.16,frames=(1,N))
for c in fcurves(cam.data):
    if c.data_path=='dof.aperture_fstop':
        for kp in c.keyframe_points: v=min(8,max(2.8,kp.co.y)); kp.co.y=kp.handle_left.y=kp.handle_right.y=v
s.frame_set(1)
T.finish(cam)
