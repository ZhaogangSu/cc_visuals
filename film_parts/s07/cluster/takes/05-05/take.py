"""render script"""
import os,sys;HERE=os.path.dirname(os.path.abspath(__file__));R_=os.path.abspath(os.path.join(HERE,'..','..'));sys.path[:0]=[os.path.join(R_,'lib'),HERE]
import bpy,math,random,json
import numpy as np
from mathutils import Vector as V,Quaternion as Q,Matrix,noise
import s05 as S,room05 as R,text3d as T
import mess,laugh
D=bpy.data;pi=math.pi;N=S.begin('05-05');sc=bpy.context.scene;TT=np.arange(N+1)/30
S.hide('钢琴','门厅','门厅地面','行李箱','购物袋','兰花')
R.setup(near=(.4,-1.45,.6),e=3.2);C1,C2=137,199
G=mess.build()
def ss(a,b,x):u=np.clip((np.asarray(x,float)-a)/(b-a),0,1);return u*u*(3-2*u)
def lin(K,t):return np.interp(t,[k[0] for k in K],[k[1] for k in K])
fc=mess.fcset

SHOT=[(1,C1,[(0,(.50,-.56,.660),(.37,-2.3,.60),38,(.374,-1.469,.60)),(1.0,(.47,-.58,.665),(.30,-2.3,.70),38,(.36,-1.75,.60)),(2.2,(.45,-.64,.74),(.31,-2.3,.60),42,(.34,-2.0,.60)),(3.3,(.42,-.82,.95),(.335,-2.36,.575),58,(.33,-2.38,.56)),(4.6,(.405,-.87,.97),(.330,-2.36,.575),62,(.33,-2.38,.56))]),
 (C1,C2,[(4.5,(.66,1.42,.86),(.22,-1.7,.95),32,(.2,-1.2,.7)),(4.85,(.66,1.44,.85),(.12,-1.4,1.25),32,(.1,-.9,1.4)),(5.35,(.67,1.50,.82),(.03,-.35,1.98),33,(0,-.35,2.0)),(5.95,(.67,1.54,.80),(.02,-.30,1.93),33,(0,-.3,1.9)),(6.7,(.66,1.56,.80),(-.02,-.30,1.55),33,(0,-.3,1.5))]),
 (C2,N+2,[(6.6,(1.115,-.800,.668),(.10,-1.515,.618),70,(.40,-1.44,.60)),(9.25,(1.075,-.830,.660),(.10,-1.515,.612),72,(.40,-1.44,.60)),(9.42,(1.078,-.826,.664),(.14,-1.52,.63),68,(.40,-1.44,.60)),(9.66,(1.085,-.80,.68),(.62,-1.85,.78),45,(1.0,-1.4,.8)),(9.82,(1.07,-.70,.66),(.70,-1.75,.80),38,(1.0,-1.1,.8)),(10.10,(.97,-.24,.42),(.05,-1.5,.62),32,(.2,-.8,.4)),(10.36,(.885,.17,.135),(-.9,-.85,.34),30,(.1,-.1,.1)),(10.56,(.87,.27,.20),(-1.5,-.80,.30),30,(.1,-.1,.1)),(10.76,(.862,.295,.160),(-1.72,-.73,.30),30,(.15,-.1,.05)),(11.1,(.86,.30,.165),(-1.75,-.72,.30),30,(.15,-.1,.05))])]
AMP=lambda t:float(lin([(0,.8),(.12,1),(2.1,.9),(2.6,.30),(4.3,.25),(4.55,1),(6.2,.8),(6.58,.5),(6.6,.05),(6.75,0),(9.27,0),(9.31,1.5),(9.8,1.2),(10.4,.5),(10.8,.15),(11.1,.05)],t))
ROLL=[(0,-1.2),(.5,1.6),(1.1,-1.3),(1.7,1.2),(2.4,-.5),(4.5,.3)],[(4.5,-1.6),(5.0,1.8),(5.5,-1.4),(6.0,1.0),(6.7,-.4)],[(6.6,-.3),(9.25,-.1),(9.45,-1.8),(9.75,4),(10.05,-15),(10.36,-9),(10.6,3),(10.8,-1.2),(11.1,0)]
cd=D.cameras.new('CAM');cam=mess.link(D.objects.new('CAM',cd));sc.camera=cam;cd.clip_start=.02;cd.clip_end=100;cd.dof.use_dof=True;cam.rotation_mode='QUATERNION'
CP=[];CQ=[];CL=[];CF=[];last=None;J=[j for j in laugh.JOLT]
def shot(f):return next(i for i,s in enumerate(SHOT) if f<s[1])
for f in range(1,N+2):
    t=(f-1)/30;i=shot(f);K=SHOT[i][2];g=lambda j:S._cr([(k[0],V(k[j]) if j!=3 else V((k[3],0,0))) for k in K],t);p,q,l,fo=g(1),g(2),g(3).x,g(4);d=(q-p).length;a=AMP(t);n=lambda k,sp:noise.noise(V((t*sp+k*17.3,k*3.1,3.5)))
    calm=.35 if i==2 and t<9.27 else 1;w=.006*calm;p=p+V((n(1,.55),n(2,.6),n(3,.7)))*w*1.6;q=q+V((n(7,.5),n(8,.45),n(9,.6)))*d*w*1.3
    ha=math.sin(2*pi*4.7*t+.6*math.sin(t*2.1))*(.6+.4*math.sin(2*pi*.8*t+.4))
    j=sum(x*math.exp(-(t-e)/.10)*math.sin((t-e)*46) for e,x in J if 0<t-e<.8)
    p=p+V((.0022*a*n(20,3.1),.002*a*n(21,2.7),.0042*a*ha+.0022*j));q=q+V((.016*a*n(22,2.9),0,(.011*a*ha+.007*j)))*d*(38/l)**.5*.62
    r=(q-p).to_track_quat('-Z','Y');rr=S._cr([(x,V((y,0,0))) for x,y in ROLL[i]],t).x+1.1*a*n(13,1.7);r=r@Q((0,0,1),math.radians(rr))
    if last and last.dot(r)<0:r=-r
    last=r;CP.append(tuple(p));CQ.append(tuple(r));CL.append(l);CF.append(max(.05,-(r.inverted()@(fo-p)).z))
fc(cam,'location',CP);fc(cam,'rotation_quaternion',CQ);fc(cd,'lens',CL);fc(cd.dof,'focus_distance',CF) if hasattr(cd.dof,'keyframe_insert') and False else None
cd.dof.focus_distance=CF[0];cd.dof.keyframe_insert('focus_distance',frame=1)
for path,vals in(('dof.focus_distance',CF),):
    for c in T._fc(cd):
        if c.data_path==path:
            k=c.keyframe_points;k.add(len(vals)-1);k.foreach_set('co',[x for i,v in enumerate(vals) for x in(i+1,v)]);k.foreach_set('interpolation',[1]*len(vals));c.update()
FS=[(1,5.0),(C1,4.0),(C2,5.6),(291,4.0)]
for f,v in FS:cd.dof.aperture_fstop=v;cd.dof.keyframe_insert('aperture_fstop',frame=f)
for idb in(cam,cd):
    for c in T._fc(idb):
        for k in c.keyframe_points:
            if int(k.co.x) in(C1-1,C2-1) or 'fstop' in c.data_path:k.interpolation='CONSTANT'

HIT=laugh.KICK['p2']+.5;hook=V((.1,-.15,3.02));EV=[(-1,.25,.2),(.95,.3,.25),(HIT,-1.2,6.5),(9.4,.8,.6)]
def ring(t,k,wf=2*pi*.56,tau=2.4):return sum(e[k]*math.exp(-(t-e[0])/tau)*math.sin(wf*(1 if k==1 else 1.05)*(t-e[0])) for e in EV if t>e[0])
ch=D.objects['水晶吊灯'];l0=ch.location.copy();q00=ch.matrix_basis.to_quaternion();A=[];B=[];SW=[]
for t in TT:ax,ay=math.radians(ring(t,2)),math.radians(ring(t,1));r=Q((1,0,0),ax)@Q((0,1,0),ay);SW.append((ax,ay));A.append(tuple(hook+r@(l0-hook)));B.append(tuple(r@q00))
ch.rotation_mode='QUATERNION';fc(ch,'location',A);fc(ch,'rotation_quaternion',B)
EN=np.array([.10+sum(a*math.exp(-(t-e)/tau) for e,a,tau in((0,.30,.8),(.95,.35,.8),(4.62,.3,.6),(HIT,1.15,1.1),(9.33,.45,.8)) if t>=e) for t in TT])
sw=np.array(SW)
for o in ch.children:
    if o.name[:2] not in('坠大','坠中'):continue
    r=random.Random(o.name);e0=o.rotation_euler.copy();f1,f2=r.uniform(1.6,2.6),r.uniform(1.6,2.6);p1,p2=r.uniform(0,6.3),r.uniform(0,6.3);a=r.uniform(.22,.48);o.animation_data_clear();o.delta_rotation_euler=(0,0,0)
    fc(o,'rotation_euler',np.stack([e0.x-sw[:,0]+a*EN*np.sin(2*pi*f1*TT+p1),e0.y-sw[:,1]+a*EN*np.sin(2*pi*f2*TT+p2),np.full(N+1,e0.z)],1))

S.dim('灯_吊灯',[(0,9)]);S.dim('灯_壁灯',[(0,2.2)]);S.dim('灯_画灯',[(0,1.6)])
def seg(o,K):
    e=o.data.energy
    for f,v in K:o.data.energy=e*v;o.data.keyframe_insert('energy',frame=f)
    for c in T._fc(o.data):
        for k in c.keyframe_points:k.interpolation='CONSTANT'
A_=[(1,1),(C1,0)];B_=[(1,0),(C1,1),(C2,0)];C_=[(1,0),(C2,1),(291,0)];E_=[(1,0),(291,1)]
k=R.key(at=(1.95,-2.15,1.45),to=(.30,-2.35,.50),e=10,size=(.22,.22));seg(k,A_)
seg(R.glow(at=(.02,-2.02,.78),to=(.374,-1.469,.58),e=.55),A_)
k=R.key(at=(-1.5,-2.3,2.35),to=(.05,-.3,2.0),e=20,size=(.18,.18));seg(k,B_)
k=R.key(at=(1.6,-2.4,1.4),to=(.3,-1.6,.6),e=8);seg(k,B_)
k=R.key(at=(-.45,-2.25,1.12),to=(.374,-1.46,.55),e=5);seg(k,C_)
seg(R.glow(at=(-.02,-1.98,.74),to=(.374,-1.469,.58),e=.42),C_)
k=R.key(at=(-1.6,1.2,.95),to=(.05,-.1,.05),e=9,size=(.2,.2));seg(k,E_)
k=R.key(at=(-.45,-2.25,1.12),to=(.374,-1.46,.55),e=5);seg(k,E_)

ld=D.lights.new('碎光','POINT');ld.shadow_soft_size=.003;ld.color=(1,.80,.50);ld.use_nodes=True;nt=ld.node_tree;X=nt.nodes;em=next(n for n in X if n.type=='EMISSION');L=nt.links.new
tc=X.new('ShaderNodeTexCoord');su=None;cs=None
for i,(sca,th,siz) in enumerate(((9,.70,.16),(17,.80,.19))):
    mp=X.new('ShaderNodeMapping');mp.inputs['Rotation'].default_value=(i*1.1,i*.7,.3);mp.inputs['Scale'].default_value=(1,1,.55 if i else 1.5);L(tc.outputs['Normal'],mp.inputs[0]);vo=X.new('ShaderNodeTexVoronoi');vo.inputs['Scale'].default_value=sca;L(mp.outputs[0],vo.inputs['Vector'])
    mr=X.new('ShaderNodeMapRange')
    for a,v in((1,siz),(2,siz*.35),(3,0),(4,1)):mr.inputs[a].default_value=v
    L(vo.outputs['Distance'],mr.inputs[0]);sp=X.new('ShaderNodeSeparateColor');L(vo.outputs['Color'],sp.inputs[0]);g=X.new('ShaderNodeMapRange');L(sp.outputs[0],g.inputs[0])
    for a,v in((1,th),(2,1),(3,0),(4,1.6 if i else 1)):g.inputs[a].default_value=v
    m=X.new('ShaderNodeMath');m.operation='MULTIPLY';L(mr.outputs[0],m.inputs[0]);L(g.outputs[0],m.inputs[1])
    if su:a=X.new('ShaderNodeMath');L(su,a.inputs[0]);L(m.outputs[0],a.inputs[1]);su=a.outputs[0]
    else:su=m.outputs[0]
L(su,em.inputs['Strength']);lo=mess.link(D.objects.new('碎光',ld));lo.location=(.1,-.15,2.10)
fc(lo,'rotation_euler',np.stack([sw[:,0]*4+.06*EN*np.sin(TT*12),sw[:,1]*4+.06*EN*np.sin(TT*10.3+1),sw[:,0]*2+TT*.03],1));fc(ld,'energy',90*np.clip(.35+EN*.75,0,1.25)*lin([(0,1),(6.6,1),(7.2,.45),(9.27,.45),(9.4,1),(10.6,.7),(11,.5)],TT))

said=[(a,b) for a,b,w,_ in S.said('他')][0]
def voice(t):
    u=t-said[0]
    if u<0 or t>said[1]:return 0
    if 0.95<u<1.10:return .1
    return max(.12,.55+.45*math.sin(2*pi*3.7*u))*(1-.25*u/2.6)
for i in range(3):
    r,_=R.flute(i);rn=random.Random(i);hz=3.3+.2*i;tx=[];ty=[]
    for t in TT:
        x=y=0
        for n_,(e,a) in enumerate(laugh.JOLT):
            if t>e:h=(n_*2.4+i)%6.28;w=a*7.5*math.exp(-(t-e)/.55)*math.sin(2*pi*hz*(t-e));x+=w*math.cos(h);y+=w*math.sin(h)
        q=laugh.L(t);x+=1.2*q*math.sin(2*pi*4.7*t+i);y+=1.0*q*math.sin(2*pi*4.1*t+i*2);tx.append(max(-10,min(10,x)));ty.append(max(-10,min(10,y)))
    fc(r,'["tilt_x"]',tx);fc(r,'["tilt_y"]',ty);fc(r,'["ripple"]',[min(1,.25*laugh.L(t)+.9*voice(t)) for t in TT]);r['speed']=1.0
R.led([(0,.5),(6.55,.5)]+[(6.6+k/15,.35+.95*voice(6.6+k/15)) for k in range(40)]+[(9.28,.5),(11,.5)])
import foam05
foam05.flutes(R,N);foam05.bottle(N,laugh.CORK)
R.done(cam,skip=('羽',),haze=.0045)
if os.environ.get('T05_WRITE'):
    sc.frame_set(N);bpy.context.view_layer.update();res={}
    def m4(o):return [[round(x,5) for x in r] for r in o.matrix_world]
    for o in[*[D.objects[n] for n in('pr_cup','pr_plate.001','pr_salt','pr_ketchup','pr_fork','pr_knife','pr_iphone','pr_w','pr_w.001','pr_w.002','pr_w.003','FLUTE_0','FLUTE_1','FLUTE_2','tablet_root','瓶塞')],*G['fries'],*G['feathers']]:
        b=[o.matrix_world@V(c) for c in o.bound_box] if o.type=='MESH' else [o.matrix_world.translation];res[o.name]=dict(matrix_world=m4(o),center=[round(sum(p[i] for p in b)/len(b),3) for i in range(3)])
    dg=bpy.context.evaluated_depsgraph_get()
    for n in('靠枕1','靠枕2','靠枕3'):
        o=D.objects[n];W=mess.wor(o,mess.co(o.evaluated_get(dg).data));res[n]=dict(center=[round(float(x),3) for x in W.mean(0)],lo=[round(float(x),3) for x in W.min(0)],hi=[round(float(x),3) for x in W.max(0)],note='形状变了，用 mess.build(still=True) 摆，不要只挪物体')
    json.dump({'用法':'sys.path 加 cluster/takes/05-05，import mess；R.setup(near=(.4,-1.45,.6)) 之后 mess.build(still=True)，全屋就是这一帧的样子','frame':N,'camera':dict(location=[round(x,4) for x in cam.matrix_world.translation],matrix_world=m4(cam),lens=round(cd.lens,2),look_at=[-1.75,-.72,.30],fstop=4.0,focus=round(cd.dof.focus_distance,3)),'吊灯':'还在小幅晃：绕 (.1,-.15,3.02) 约 %.1f 度'%math.degrees(abs(SW[-1][0])),'objects':res},open(os.path.join(HERE,'residue.json'),'w'),ensure_ascii=False,indent=1);sc.frame_set(1)
