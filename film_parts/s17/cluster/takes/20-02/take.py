import sys,os; ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../..')); sys.path.insert(0,ROOT+'/cluster/lib')
import bpy,math,random; import text3d as T, s20
from mathutils import Vector
N=510; sc=s20.begin(N,exposure=.9); O=bpy.data.objects; C=bpy.data.collections; R=random.Random(2002); CY=8.2
key=s20.key
def skey(sock,vals):
    """render script"""
    for f,v in vals: sock.default_value=v; sock.keyframe_insert('default_value',frame=f)
    T._interp(sock.id_data,'LINEAR',path=sock.path_from_id('default_value'))
def ease(o,path,f0,v0,f1,v1,ip='SINE',ea='EASE_IN_OUT',ix=-1):
    """render script"""
    for f,v in((f0,v0),(f1,v1)):
        if ix>=0: getattr(o,path)[ix]=v
        else: setattr(o,path,v)
        o.keyframe_insert(path,index=ix,frame=f)
    for fc in T._fc(o):
        if fc.data_path==path and (ix<0 or fc.array_index==ix):
            for k in fc.keyframe_points:
                if abs(k.co.x-f0)<.01: k.interpolation=ip; k.easing=ea
def show(obs,f0=None,f1=None):
    for o in obs:
        if f0:
            for f,v in((1,True),(f0,False)): o.hide_render=v; o.keyframe_insert('hide_render',frame=f)
        if f1: o.hide_render=False; o.keyframe_insert('hide_render',frame=1 if not f0 else f0); o.hide_render=True; o.keyframe_insert('hide_render',frame=f1)
        T._interp(o,'CONSTANT',path='hide_render')

s20.append('flip_s20.blend',['FLIP']); ph=O['FLIP']; ph.location=(-.170,-2.985,.70); ph.rotation_euler.z=.10
for p_,v_ in(('screen',-1),('lit',0.)): ph[p_]=v_; ph.keyframe_insert(f'["{p_}"]',frame=1)
s20.append('coffin_s20.blend',['寿板2']); O['寿板_根'].location=(0,CY,.36)
raw=bpy.data.objects.new('毛坯_根',None); sc.collection.objects.link(raw); raw.location=(0,-.80,.36); raw.rotation_euler.z=math.pi; RAW=[]
for n in('寿板_左帮','寿板_右帮','寿板_底','寿板_盖'):
    k=O[n].copy(); k.data=O[n].data.copy(); sc.collection.objects.link(k); k.parent=raw; RAW.append(k)
    for i,m in enumerate(k.data.materials):
        if m.name.startswith(('大漆','底漆')): k.data.materials[i]=bpy.data.materials['杉木_里子']
KS=s20.prop('key_slip',(.03,-2.87,.7022),(0,0,math.radians(5))); O['SLIP'].location=(0,0,0); O['KEY'].location=(.005,-.031,.0018); O['KEY'].rotation_euler.z=math.radians(4)
piv=O['货签_轴']; LP=piv.location.copy(); tag=O['TAG']; tag.parent=piv; tag.matrix_parent_inverse.identity(); TZ=-.066; tag.location=(0,0,TZ); tag.rotation_euler=(math.pi/2,0,0)
for n in('TAG_TWINE','TAG_TWINE_FUZZ'): O[n].hide_render=True
def cord(pts,rad=.0009):
    c=bpy.data.curves.new('签绳','CURVE'); c.dimensions='3D'; c.bevel_depth=rad; c.bevel_resolution=3; q=c.splines.new('BEZIER'); q.bezier_points.add(len(pts)-1)
    for b,p in zip(q.bezier_points,pts): b.co=p; b.handle_left_type=b.handle_right_type='AUTO'
    c.materials.append(bpy.data.materials['KEY_麻绳']); o=O.new('签绳',c); sc.collection.objects.link(o); o.parent=piv; return o
for sx,ex in((-1,-.048),(1,.053)):
    cord([(0,.012,.004),(sx*.004,.0125,-.006),(ex*.55,.010,TZ*.50),(ex*.96,.0075,TZ+.008),(ex,.004,TZ+.001),(ex,-.0068,TZ-.0005),(ex+sx*.0018,-.0078,TZ-.0030),(ex-sx*.0012,-.0072,TZ-.0042)])
cord([(0,-.0125,-.004),(0,-.0115,.007),(0,0,.0125),(0,.0115,.006),(0,.011,-.007),(0,0,-.0125),(0,-.0105,-.007),(.003,-.012,.004)],.0011)
O['货签_轴'].location=LP

cam=s20.camera(lens=50,fstop=4.)
SX,SY,SZ=.03,-2.5,.815
K=[(1,(-.262,-3.245,.838),(-.062,-2.89,.712),58,.335),(26,(-.200,-3.208,.842),(-.030,-2.88,.710),58,.35),(52,(-.050,-3.150,.836),(.022,-2.868,.708),58,.315),(72,(.010,-3.020,.814),(.030,-2.78,.760),48,.20),
   (88,(.030,-2.800,.803),(SX,-2.45,.806),38,.30),(100,(SX,-2.545,.813),(SX,-1.6,.818),32,1.),(112,(.022,-2.19,.812),(.01,0,.83),30,2.4),(130,(.012,-1.20,.815),(-.02,2.,.84),30,2.6),(146,(.05,-.16,.850),(-.10,4.,.82),32,1.8),
   (160,(.42,.66,.93),(-.24,5.,.80),35,2.),(178,(.62,1.78,.98),(-.30,6.4,.84),40,3.),(198,(1.12,3.10,1.03),(-.32,7.6,.84),44,4.4),(218,(1.85,4.45,1.08),(-.22,8.0,.86),46,3.9),(240,(2.36,5.25,1.10),(-.16,8.1,.84),46,3.1),
   (270,(2.66,5.90,1.08),(-.10,8.08,.82),47,2.7),(300,(2.72,6.05,1.06),(-.08,7.95,.84),48,2.55),(326,(2.40,5.45,1.10),(-.06,7.6,.88),47,2.6),(346,(1.70,4.70,1.16),(-.04,7.2,.95),46,2.75),   (368,(1.02,4.55,1.24),(-.02,6.95,1.10),48,3.15),(395,(.55,5.00,1.28),(LP.x,6.60,1.24),54,2.35),(425,(.25,5.52,1.285),(LP.x,LP.y,LP.z-.058),64,2.35),(455,(.09,5.87,1.275),(LP.x,LP.y,LP.z-.064),72,1.5),(510,(LP.x+.03,6.045,LP.z-.075),(LP.x+.004,LP.y,LP.z-.066),75,.46)]
ROLL=[(1,[0]),(340,[0]),(362,[-1.2]),(388,[1.7]),(414,[-1.4]),(440,[.8]),(466,[-.35]),(490,[.12]),(510,[0])]
s20.fly(cam,K,N,shake=.0008,rot=.05,seed=202,roll=ROLL)

def light(kind,n,loc,to,col,size=1.,sy=None,**kw):
    d=bpy.data.lights.new(n,kind); d.color=col; o=O.new(n,d); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    if kind=='AREA': d.shape='RECTANGLE' if sy else 'SQUARE'; d.size=size; d.size_y=sy or size
    else: d.shadow_soft_size=size
    for k,v in kw.items(): setattr(d,k,v)
    o.visible_camera=False; return o
def power(o,vals): key(o.data,'energy',vals)
COLD,WARM=(.72,.90,1.),(1.,.62,.30)
M_=((86,1),(106,0))
def market(o,e): power(o,[(1,e),(86,e),(106,0)])
a1=light('AREA','鱼市_灯管',(-.55,-2.62,1.75),(-.05,-2.95,.70),COLD,.05,1.1); a1.data.energy=7; fl=[(1,8)]; f=9; r=random.Random(5)
while f<78: fl+=[(f,8),(f+1,5.6),(f+2,8),(f+4,6.8),(f+5,8)]; f+=r.randint(19,31)
power(a1,fl+[(86,8),(106,0)])
a2=light('AREA','鱼市_正面',(.9,-4.2,1.9),(.0,-2.7,.75),(.80,.93,1.),.9,.5); market(a2,1.4)
a3=light('AREA','鱼市_低侧',(.75,-2.75,.86),(0,-2.95,.70),(1.,.86,.66),.10,.22); market(a3,.55)
a4=light('AREA','鱼市_远',(0,-2.4,3.),(0,-1.2,.4),COLD,3.,.4); market(a4,9)

O_=[light('POINT',f'灯泡_{i}',p,(0,0,0),WARM,.045) for i,p in enumerate(((-.9,3.,2.36),(1.5,9.9,2.26)))]
for o in C['鱼箱'].all_objects:
    if o.name.startswith('水珠'): o.visible_shadow=False
s1=light('SPOT','开口的光',(.35,3.6,2.5),(0,.1,.80),(1.,.70,.40),.12,spot_size=math.radians(34),spot_blend=.7); power(s1,[(100,0),(118,260),(140,420),(152,380),(168,0)])
w1=light('AREA','木房_轮廓',(3.2,8.0,2.35),(0,8.2,.9),(1.,.90,.78),3.6,.16); power(w1,[(110,0),(140,10),(222,24),(318,36),(334,20),(351,0)])
w3=light('AREA','木房_原木光',(1.7,2.6,2.8),(-.2,2.8,.6),(1.,.72,.46),1.2,.3); power(w3,[(100,0),(130,30),(240,30),(300,0)])
D=[d*100/116 for d in(18,15,13,12,10,9,8,7,6.5,6,6,5.5)]; COAT=[222.]
for d in D: COAT.append(COAT[-1]+d)
NT=[170,186,202,215]; NC=[334,343]
g1=light('SPOT','门缝日光',(-2.3,.42,1.55),(-.40,1.15,.63),(1.,.84,.62),.05,spot_size=math.radians(26),spot_blend=.35)
g2=light('SPOT','门口日光',(-2.5,5.0,2.0),(0,7.15,.80),(1.,.84,.62),.06,spot_size=math.radians(24),spot_blend=.5)
day=light('SPOT','窗外日光',(-8,8.3,4),(-2,8.3,1),(1.,.90,.78),.035,spot_size=math.radians(44),spot_blend=.25); day.rotation_mode='QUATERNION'
sky=bpy.data.materials['窗外天'].node_tree.nodes; skc,skv=sky['天色'].outputs[0],sky['天亮'].outputs[0]; O['窗外天'].visible_shadow=False
def sun(f,az,el,e,col,skyc,skye,lamp):
    """render script"""
    t=Vector((-.35,8.15,.75)); d=Vector((-math.cos(math.radians(el))*math.cos(math.radians(az)),math.cos(math.radians(el))*math.sin(math.radians(az)),math.sin(math.radians(el)))); day.location=t+d*8.
    q=(-d).to_track_quat('-Z','Y'); day.rotation_quaternion=q; day.data.energy=e; day.data.color=col
    for p in('location','rotation_quaternion'): day.keyframe_insert(p,frame=f)
    day.data.keyframe_insert('energy',frame=f); day.data.keyframe_insert('color',frame=f)
    skc.default_value=(*skyc,1); skc.keyframe_insert('default_value',frame=f); skv.default_value=skye; skv.keyframe_insert('default_value',frame=f)
    for g_,w_ in((g1,120 if f<222 else 0),(g2,40 if f<222 else 30)): g_.data.energy=w_*min(1.1,e/E0); g_.data.color=col; g_.data.keyframe_insert('energy',frame=f); g_.data.keyframe_insert('color',frame=f)
    for o in O_: o.data.energy=lamp; o.data.keyframe_insert('energy',frame=f)
MORN,NOON,DUSK,NIGHT=((1.,.80,.58),(.94,.90,.80)),((1.,.95,.88),(.86,.93,.97)),((1.,.70,.46),(.42,.50,.60)),((.45,.62,1.),(.10,.14,.22))
E0=6000; EC=3300
sun(96,-24,14,0,*MORN,0,0); sun(118,-24,14,E0*.8,*MORN,1.2,20); sun(150,-23,15,E0,*MORN,1.6,14); p=150
for n in NT:
    sun(n-6,17,15,E0*.8,*DUSK,1.3,16) if n>170 else sun(n-7,-8,20,E0*.95,*DUSK,1.3,16)
    sun(n-1,2,24,E0*.09,*NIGHT,.16,34); sun(n+1,2,24,E0*.09,*NIGHT,.16,34); sun(n+5,-20,17,E0,*MORN,1.5,14)
for i,d in enumerate(D):
    a=COAT[i]; k=max(.30,1-i*.075)
    def lv(v): return 1-(1-v)*k
    for u,az,el,e,(c,sc_),se,l in((.28,-4,27,1.,NOON,1.0,8),(.56,17,15,.75,DUSK,.7,16),(.76,2,24,.05,NIGHT,.10,30),(1.,-18,17,.62 if i<11 else 1.,MORN,.75,18)):
        sun(a+d*u,az*(.5+.5*k),el,EC*lv(e),c,sc_,1.5*lv(se),l*.6)
sun(328,14,15,E0*.26,*DUSK,.8,18)
for n in NC: sun(n-1,2,24,E0*.05,*NIGHT,.16,30); sun(n+1,2,24,E0*.05,*NIGHT,.16,30); sun(n+4.5,-12,18,E0*.16,*MORN,.5,20)
sun(353,2,24,0,*NIGHT,.02,0)

def sea(o,scale):
    d=o.data; d.use_nodes=True; nt=d.node_tree; e=next(n for n in nt.nodes if n.type=='EMISSION'); tc=nt.nodes.new('ShaderNodeTexCoord'); nz=nt.nodes.new('ShaderNodeTexNoise'); nz.noise_dimensions='4D'; nz.inputs['Scale'].default_value=scale; nz.inputs['Detail'].default_value=2; nz.inputs['Distortion'].default_value=1.2
    mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value=.42; mr.inputs[2].default_value=.66; mr.inputs[3].default_value=.12; mr.inputs[4].default_value=2.4
    nt.links.new(tc.outputs['Normal'],nz.inputs['Vector']); nt.links.new(nz.outputs[0],mr.inputs[0]); nt.links.new(mr.outputs[0],e.inputs['Strength'])
    skey(nz.inputs['W'],[(320,0),(460,3.4)])
b1=light('SPOT','海光',(-3.3,8.4,3.0),(.1,6.6,.95),(.20,.48,1.),.10,spot_size=math.radians(62),spot_blend=.7); power(b1,[(346,0),(356,600),(364,1100),(380,500),(398,1250),(416,480),(434,1000),(455,520),(480,620),(510,560)]); sea(b1,3.2)
for f in range(346,512,4): b1.location=(-3.3+1.1*math.sin((f-326)/12.5),8.4,3.0+.35*math.cos((f-326)/12.5)); b1.keyframe_insert('location',frame=f)
c1=light('AREA','舱灯',(1.75,6.05,1.95),(.0,6.6,1.15),(1.,.60,.28),.22); power(c1,[(348,0),(362,14),(400,16),(440,10),(510,8)])
for f in range(346,512,4): c1.location=(1.75+.16*math.sin((f-330)/12.5+1.1),6.05,1.95); c1.keyframe_insert('location',frame=f)
t1=light('AREA','货签_逆侧暖',(LP.x+.52,LP.y+.16,LP.z+.16),(LP.x,LP.y,LP.z-.07),(1.,.60,.28),.10,.16); power(t1,[(396,0),(430,1.),(510,.8)])
t3=light('AREA','货签_侧灯',(LP.x+.46,LP.y-.27,LP.z-.13),(LP.x-.01,LP.y,LP.z-.066),(1.,.74,.46),.09,.14); power(t3,[(396,0),(432,2.4),(470,2.9),(510,3.1)])
t2=light('AREA','货签_蓝',(LP.x-.60,LP.y-.05,LP.z+.22),(LP.x,LP.y,LP.z-.07),(.25,.52,1.),.10,.30); power(t2,[(396,0),(425,1.5),(441,.7),(457,1.4),(473,.7),(489,1.3),(510,.8)])

import look
hz=look.haze(.008,box=((-3.58,.34,.03),(3.58,13.,3.5)),color=(1.,.94,.86)); hz.name='浮尘'

mk=[o for o in C['鱼箱'].all_objects]; show(mk,f1=116)
ws=[o for n in('木匠房','原木') for o in C[n].objects if o.type!='EMPTY']; show(RAW,f1=172); show([o for o in KS.children_recursive if o.type!='EMPTY' and not o.name.startswith('TAG')],f1=116)
import ice; q=random.Random(77); PT=[]
def lump(x,y): return not(-.085<x<.145 and -2.965<y<-2.77) and not(-.235<x<-.105 and -3.11<y<-2.87)
def strew(n,f):
    P_=[]
    while len(P_)<n:
        x,y=f()
        if lump(x,y) and abs(x)<.44 and -3.36<y<-2.515: P_.append((x,y,.7004))
    return P_
back=lambda:(q.choice((q.gauss(-.29,.05),q.gauss(.25,.06),q.gauss(.06,.10))),-2.52-abs(q.gauss(0,.035))); loose=lambda:(q.uniform(-.42,.42),q.uniform(-3.3,-2.53))
for a_ in(ice.scatter(strew(46,back),(.009,.026),21),ice.scatter(strew(130,back),(.002,.008),22),ice.scatter(strew(16,loose),(.006,.016),23),ice.scatter(strew(60,loose),(.0015,.005),24)): ice.hide(a_,116)
show([o for o in [ph,*ph.children_recursive] if o.type!='EMPTY'],f1=116)
drop=bpy.data.meshes.new('水滴'); import bmesh; bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=2,radius=.0024); bm.to_mesh(drop); bm.free(); drop.materials.append(bpy.data.materials['水'])
for i,(x,y,f0) in enumerate(((-.075,-2.985,14),(.150,-2.74,33),(-.090,-2.70,47),(.115,-2.66,64),(-.05,-2.62,74))):
    o=O.new('水滴',drop); sc.collection.objects.link(o); o.scale=(1,1,1.7); ease(o,'location',f0,(x,y,1.22),f0+10,(x,y,.700),'QUAD','EASE_IN'); show([o],f0,f0+10)
    for k in range(6):
        q=O.new('水花',drop); sc.collection.objects.link(q); a=k*1.05+i; v=R.uniform(.10,.24); vz=R.uniform(.35,.7); g=R.uniform(.25,.5); q.scale=(g,g,g); show([q],f0+10,f0+10+int(vz/9.81*60)+1)
        for t in range(0,8): s_=t/30; q.location=(x+math.cos(a)*v*s_,y+math.sin(a)*v*s_,.700+max(0,vz*s_-4.9*s_*s_)); q.keyframe_insert('location',frame=f0+10+t)

sl=[O[f'原木_{i}'] for i in range(5)]
for i,o in enumerate(sl):
    z=o.location.z; x=o.location.x
    for f,dz,dx in((1,0,0),(NT[0]-.5,.024*i,(0,.012,-.02,.015,-.03)[i])): o.location=(x+dx,o.location.y,z+dz); o.keyframe_insert('location',frame=f)
    T._interp(o,'CONSTANT')
stk=[[o for o in C['原木'].objects if o.name.startswith(f'垫木_{k}')] for k in range(4)]
show([sl[4]],f1=NT[1]); show([sl[3]],f1=NT[2]); show(stk[3],NT[0],NT[1]); show(stk[2],NT[0],NT[2]); show(stk[0]+stk[1],NT[0],341); show([o for o in C['原木'].objects if not o.name.startswith(('原木_','垫木_'))]+sl[:3],f1=341)
show([O[n] for n in('寿板_底','寿板_榫')],NT[0]); show([O[n] for n in('寿板_左帮','寿板_右帮')],NT[1]); ends=[O[n] for n in('寿板_前挡_寿字','寿板_前挡_里','寿板_后挡','寿板_后挡_里','寿板_金寿')]; show(ends,NT[2]); show([O['寿板_盖']],NT[2])
o=O['寿板_盖']; d=Vector(o['推开方向'])
for f,k in((1,.62),(NT[3]-.5,0)): o.location=d*k; o.keyframe_insert('location',frame=f)
T._interp(o,'CONSTANT')
hp=[o for o in C['木匠房'].objects if o.name.startswith('地上刨花')]; R.shuffle(hp); a=len(hp)//4; show(hp[:a],NT[0],352); show(hp[a:2*a],NT[1],352)

t=COAT[0]; KF=[(1,0.),(t,0.)]
for i in range(12): KF.append((COAT[i+1],i+1.))
for m in ('大漆_朱红','大漆_朱红_寿字'):
    nt=bpy.data.materials[m].node_tree; skey(nt.nodes['上漆'].outputs[0],KF)
skey(bpy.data.materials['金箔_寿'].node_tree.nodes['金'].outputs[0],[(1,0),(300,0),(322,1.)])

for i in(0,1):
    o=O[f'漆面_{i}']; h=o['h']; key(o,'location',[(1,h*.86),(COAT[0]+4,h*.86)]+[(COAT[k+1],h*(.86-.066*(k+1))) for k in range(12)],2); key(o,'scale',[(1,1.),(COAT[0],1.),(COAT[12],.90)],0); key(o,'scale',[(1,1.),(COAT[0],1.),(COAT[12],.90)],1)

cr=[o for o in C['木箱'].objects if o.type!='EMPTY']; low=lambda o:(o.parent or o).name.split('.')[0]
g_=lambda n: NC[0] if n.startswith(('箱柱','箱托','箱底')) or (n[:3] in('箱右_','箱左_','箱后_','箱前_') and int(n[3:])<3) else NC[1]
show([o for o in cr if g_(low(o))==NC[0]],NC[0]); show([o for o in cr if g_(low(o))==NC[1]],NC[1])
for o in O:
    if o.name.startswith('寿板_矮板凳'): show([o],f1=NC[0])
show(list(C['船舱'].objects),352); show([o for o in C['木匠房'].all_objects if o.type!='EMPTY' and o not in set(hp[:2*a])],f1=352)

tg=O['货签_轴']
for f in range(400,512,2):
    s=(f-412)/30; yaw=3.6*math.exp(-1.05*max(0,s))*math.cos(1.9*max(0,s)) if s>0 else 3.6
    tg.rotation_euler=(.05*math.sin(2.3*s+1)*math.exp(-.25*max(0,s))-.02,.07*math.sin(2.9*s)*math.exp(-.3*max(0,s))+.012*math.sin(1.3*s),yaw+.03*math.sin(1.7*s)); tg.keyframe_insert('rotation_euler',frame=f)
show([o for o in C['货签'].all_objects if o.type!='EMPTY']+[o for o in O if o.name.startswith('签绳')]+[O[n] for n in('TAG_CARD','TAG_EYELET','TAG_EYELET_BACK')],352)

T.speak('翁老板','我有一口。',start=30,dur=65,loc=(0,0,0)).leave(95)
T.speak('翁老板','我60岁那年给自己备下的。',start=150,dur=90,loc=(0,0,0)).leave(240)
T.speak('翁老板','花了1.2万美元，一直寄放在第八大道的寿品店里。',start=340,dur=140,loc=(0,0,0)).leave(480)
look.wear(1.0,skip=('大漆','桶漆','KEY','ph_','黑','树皮','刨花','杉木','金箔','湿鱼箱板','箱板','箱前板','底漆','锈钉','窗外'))
look.camera(cam,focus=[(1,(.038,-2.90,.707)),(44,(.038,-2.90,.707)),(66,(.036,-2.90,.707)),(84,(.03,-2.5,.81)),(98,(.03,-2.4,.81)),(118,(0,.28,.8)),(146,(-.3,1.2,.7)),(158,(-.3,2.0,.7)),(182,(0,7.2,.85)),(326,(0,7.3,.85)),(370,(0,6.86,1.1)),(405,(0,6.8,1.15)),(428,tuple(LP+Vector((0,0,TZ)))),(510,tuple(LP+Vector((0,0,TZ))))],frames=(1,N))
for fc in T._fc(cam.data):
    if fc.data_path=='dof.aperture_fstop':
        for k in fc.keyframe_points:
            w=max(0.,min(1.,(k.co.x-34)/18)); k.co.y=10.+(k.co.y-10.)*w*w*(3-2*w)
        fc.update()
sc.frame_set(1)
T.finish(cam)
