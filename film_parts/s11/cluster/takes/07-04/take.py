"""render script"""

HITS=[round(f/30,4) for f in(60,83,105,126,146,166,185,203,220,236,252,267,282)]
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','lib')); from kit07 import *
import text3d as T_, look, cash07, phones07
N=390; S=begin(N); RZ=pi/2+.22; BASE=Vector((.78,1.62,.003)); MB=Matrix.Translation(BASE)@Matrix.Rotation(RZ,4,'Z')
root=empty('箱子坐标',BASE,(0,0,RZ)); W=lambda x,y,z: tuple(MB@Vector((x,y,z)))
OWN=[0.,.70,1.3333]; TE=[h-.10 for h in HITS]
def anim(o,path_,ks,idx=0,interp='BEZIER'):
    """render script"""
    ad=o.animation_data_create()
    if not ad.action: ad.action=D.actions.new(o.name+'_动')
    c=ad.action.fcurve_ensure_for_datablock(o,path_,index=idx); ks=sorted({round(F(t),2):float(v) for t,v in ks}.items()); c.keyframe_points.add(len(ks))
    c.keyframe_points.foreach_set('co',[q for k in ks for q in k])
    for k in c.keyframe_points: k.interpolation=interp; k.handle_left_type=k.handle_right_type='AUTO_CLAMPED'
    c.update()

bpy.context.view_layer.update()
for o in list(D.objects):
    if o.name.startswith('wooden_stool'): D.objects.remove(o)
    elif o.type in('MESH','CURVE','FONT') and max(o.dimensions)<1.2 and (sum((o.matrix_world@Vector(q) for q in o.bound_box),Vector())/8-BASE).length>1.9: o.hide_render=True

C=cash07.Cash(HITS)
def phone(t):
    """render script"""
    p,r=C.phone0(t); bz=sum(exp(-(t-a)*9)*sin((t-a)*130)*.00022 for a in OWN+TE if 0<=t-a<.5); sway=sum(.022*(-1)**k*exp(-(t-h)*9)*sin((t-h)*21) for k,h in enumerate(HITS) if 0<=t-h<.6)
    return (p[0]+bz,p[1],p[2]+LIFT),(r[0],0,sway+.03*sin(t*.55))
LIFT=.0025
import numpy as np

def top(i,t):
    p,_,M=C.pose(t); q=[p[i]+M[i]@np.array((x,y,0)) for x in(-.024,0,.024) for y in(-.062,-.03,0,.03,.062)]; h=C.surfs([v[0] for v in q],[v[1] for v in q],t); return max(b-v[2] for b,v in zip(h,q))<C.T[i]*.95
for k in range(1,13):
    c=[(n,i) for n,(kk,i,_) in enumerate(C.burst) if kk==k and C.pose(HITS[k]-.05)[0][i][0]<.045 and C.pose(HITS[k]-.05)[0][i][1]<.09 and top(i,HITS[k]-.05)]
    if c: n,i=min(c,key=lambda q: abs(C.pose(HITS[k]-.05)[0][q[1]][0]+.03)+abs(C.pose(HITS[k]-.05)[0][q[1]][1]+.02)); C.burst[n]=(k,i,HITS[k-1]+.04); C.t1[i]=HITS[k-1]+.04; print('查 提前走',k,i)
R=C.build(root,phone)
for o in R['捆']:
    cs=[c for c in fcurves(o) if c.data_path in('location','rotation_quaternion')]; far={k.co.x for c in cs if c.data_path=='location' and c.array_index<2 for k in c.keyframe_points if abs(k.co.y)>(.225,.172)[c.array_index]}
    if far:
        lo=min(far)
        for c in cs:
            for j in range(len(c.keyframe_points)-1,-1,-1):
                if c.keyframe_points[j].co.x>=lo and len(c.keyframe_points)>1: c.keyframe_points.remove(c.keyframe_points[j],fast=True)
            c.update()

im=D.images['票_色.jpg']; w_,h_=im.size; a_=np.empty(w_*h_*4,np.float32); im.pixels.foreach_get(a_); L_=a_.reshape(h_,w_,4)[...,:3].mean(2); g_=30; lo_=L_[:h_//g_*g_,:w_//g_*g_].reshape(h_//g_,g_,w_//g_,g_).mean((1,3))
ix=(np.arange(w_)+.5)/g_-.5; iy=(np.arange(h_)+.5)/g_-.5; up=np.stack([np.interp(ix,np.arange(lo_.shape[1]),r) for r in lo_]); jy=np.clip(iy,0,lo_.shape[0]-1); j0=np.minimum(jy.astype(int),lo_.shape[0]-2); up=up[j0]*(1-(jy-j0))[:,None]+up[j0+1]*(jy-j0)[:,None]
det=np.clip(1+(L_/np.maximum(up,.02)-1)*2.4,.35,1.22)*(up/up.mean())**.22; b_=np.ones((h_,w_,4),np.float32)
for j,(v,e) in enumerate(((.690,1.12),(.725,.92),(.645,1.06))): b_[...,j]=np.clip(v*det**e,0,1)
im2=D.images.new('票_灰绿',w_,h_); im2.pixels.foreach_set(b_.ravel()); im2.update()
for m in D.materials:
    if not m.node_tree: continue
    ns,lk=m.node_tree.nodes,m.node_tree.links
    if m.name.startswith('钞_'):
        for n in ns:
            if n.type=='TEX_IMAGE' and n.image==im: n.image=im2
            if n.type=='VALTORGB': n.color_ramp.elements[0].color=(.60,.57,.48,1)
            if n.type=='BUMP' and n.inputs['Distance'].default_value>.0008: n.inputs['Strength'].default_value=.30; n.inputs['Distance'].default_value=.0006
    b=next((n for n in ns if n.type=='BSDF_PRINCIPLED'),None); src=b.inputs['Base Color'].links[0].from_socket if b and b.inputs['Base Color'].links else None
    if not src: continue
    if m.name.startswith('钞_边'):
        tc=ns.new('ShaderNodeTexCoord'); mp=ns.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(22,22,2900); nz=ns.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=1; nz.inputs['Detail'].default_value=2; r=ns.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position,e[1].position=.36,.58; e[0].color=(.16,.16,.13,1); e[1].color=(.74,.74,.66,1); lk.new(tc.outputs['Object'],mp.inputs[0]); lk.new(mp.outputs[0],nz.inputs['Vector']); lk.new(nz.outputs[0],r.inputs[0]); lk.new(r.outputs[0],b.inputs['Base Color'])
    elif m.name.startswith(('报纸','箱板','胶带','纸带_扎')):
        h=ns.new('ShaderNodeHueSaturation'); h.inputs['Saturation'].default_value,h.inputs['Value'].default_value={'报':(.30,1.12),'箱':(.62,1.),'胶':(.55,.9),'纸':(.45,1.1)}[m.name[0]]; lk.new(src,h.inputs['Color']); lk.new(h.outputs[0],b.inputs['Base Color'])

rb=np.random.default_rng(31); XB=[]
for k in range(1,13):
    t0=HITS[k]+.03; t1=HITS[k]+.38; t2=HITS[k+1] if k<12 else 0
    if k==12: break
    for j in range(5):
        x0,y0=rb.uniform(-.15,.03),rb.uniform(-.11,.05); ang=rb.uniform(0,6.28); ln=rb.uniform(.075,.13); n=44; cv=rb.uniform(-1,1)*55; P=[]; x,y=x0,y0
        for q in range(n+1): P.append((x,y)); ang+=(cv+45*sin(q*.21+j*2.1))*ln/n; x=min(.19,max(-.19,x+cos(ang)*ln/n)); y=min(.14,max(-.14,y+sin(ang)*ln/n))
        h=C.surfs([v[0] for v in P],[v[1] for v in P],t1); h=np.array([h[max(0,q-3):q+4].max() for q in range(n+1)]); h=np.convolve(np.pad(h,3,'edge'),np.ones(7)/7,'valid')+.0012
        if min((v[0]-.106)**2+(v[1]-.03)**2 for v in P)<.055**2: continue
        V=[];U=[]
        for q in range(n+1):
            a,b=np.array(P[max(0,q-1)]),np.array(P[min(n,q+1)]); d=(b-a)/max(1e-6,np.hypot(*(b-a)))
            for v in range(6): c_,s_=cos(v*pi/3)*.0010,sin(v*pi/3)*.0007; V.append((P[q][0]-d[1]*c_,P[q][1]+d[0]*c_,h[q]+s_))
        o=meshobj('皮筋_添%d_%d'%(k,j),V,[(q*6+v,q*6+(v+1)%6,q*6+6+(v+1)%6,q*6+6+v) for q in range(n) for v in range(6)],D.materials['皮筋_%d'%rb.integers(3)],True,root); XB.append(o); z=rb.uniform(.03,.06)
        anim(o,'location',[(t0,.012),(t0+.08,z),(t0+.16,z*.6),(t0+.24,0),(t0+.28,.004),(t0+.33,0),(t2+.03,0),(t2+.13,-.035)],2,'LINEAR'); anim(o,'hide_render',[(0,1),((round(t0*30))/30,0),((round(t2*30)+4)/30,1)],0,'CONSTANT')
R['断皮筋']+=XB
PH=phones07.phone('anthony',app='bets',hits=OWN+TE,dim=12.35,off=12.84,parent=root,origin='center',scale=.94,bright=.80,light=.030)
for i in range(3):
    ks=[(f/30,phone(f/30)) for f in range(-1,N+2)]; anim(PH,'location',[(t,p[i]) for t,(p,_) in ks],i,'LINEAR'); anim(PH,'rotation_euler',[(t,r[i]) for t,(_,r) in ks],i,'LINEAR')

def rnd_(s): r=random.Random(s); return r
n3=lambda a,b,s=0: noise.noise(Vector((a,b,s+.37)))
def smoothline(P):
    P=[Vector((*p,0)) for p in P]
    if len(P)<3: return P
    for _ in range(3): P=[P[0]]+[q for a,b in zip(P,P[1:]) for q in(a.lerp(b,.25),a.lerp(b,.75))]+[P[-1]]
    return P

GL=[('翁',1.,['t',(.42,.97),(.30,.80),(.12,.66)],['t',(.56,.97),(.70,.80),(.92,.67)],['n',(.50,.81),(.34,.59),(.66,.61)],['n',(.60,.73),(.72,.55)],['t',(.12,.47),(.44,.48),(.43,.12),(.33,.05)],['n',(.20,.37),(.30,.29)],['t',(.12,.13),(.35,.25)],['t',(.54,.47),(.90,.49),(.89,.10),(.78,.02)],['n',(.62,.37),(.73,.29)],['t',(.54,.12),(.80,.25)]),
 ('老',1.,['n',(.25,.79),(.72,.82)],['n',(.48,.98),(.47,.60)],['n',(.06,.58),(.94,.62)],['t',(.86,.92),(.60,.58),(.36,.36),(.06,.18)],['t',(.76,.43),(.60,.33),(.38,.25)],['t',(.37,.43),(.36,.14),(.46,.04),(.82,.05),(.88,.21)]),
 ('板',1.,['n',(.04,.70),(.43,.73)],['n',(.24,.97),(.23,.01)],['t',(.23,.68),(.16,.45),(.02,.26)],['n',(.26,.56),(.40,.42)],['t',(.92,.95),(.72,.87),(.52,.84)],['t',(.53,.84),(.52,.45),(.40,.05)],['t',(.54,.58),(.87,.61),(.74,.32),(.46,.02)],['t',(.56,.45),(.72,.20),(.97,.02)]),
 ('的',1.,['t',(.27,.98),(.15,.79)],['n',(.10,.76),(.10,.10)],['n',(.10,.77),(.41,.79),(.41,.79),(.40,.09)],['n',(.11,.46),(.39,.47)],['n',(.11,.13),(.39,.14)],['t',(.65,.97),(.58,.78),(.48,.60)],['t',(.58,.76),(.92,.78),(.90,.30),(.85,.03),(.70,.10)],['n',(.62,.53),(.74,.36)]),
 ('钱',1.,['t',(.22,.97),(.15,.78),(.03,.62)],['n',(.16,.79),(.41,.81)],['n',(.10,.58),(.38,.60)],['n',(.04,.38),(.41,.40)],['t',(.22,.58),(.21,.06),(.21,.06),(.43,.22)],['n',(.50,.71),(.88,.78)],['n',(.46,.49),(.95,.56)],['t',(.62,.97),(.68,.55),(.80,.14),(.95,.02),(.97,.21)],['t',(.89,.43),(.72,.20),(.46,.03)],['n',(.78,.96),(.89,.86)]),
 (' ',.22),('1',.34,['t',(.02,.76),(.20,.97)],['n',(.20,.98),(.18,.02)]),('6',.52,['n',(.46,.96),(.22,.78),(.05,.42),(.10,.08),(.28,.0),(.46,.14),(.44,.36),(.26,.46),(.08,.32)]),('0',.52,['n',(.28,.97),(.08,.82),(.03,.45),(.12,.08),(.30,.01),(.48,.20),(.50,.60),(.40,.92),(.24,.97)]),
 ('万',1.,['n',(.05,.87),(.95,.90)],['t',(.42,.87),(.41,.55),(.30,.25),(.06,.02)],['t',(.40,.57),(.83,.60),(.82,.32),(.75,.02),(.56,.11)])]
SL,SW,EM=.214,.0325,.0216; SX,SY=.022,-.050; SROT=.045; r8=rnd_(17); lift=lambda x,y: .0011*sin(x*47+1)+.0008*n3(x*40,y*60,3)+.013*max(0,abs(x)/(SL/2)-.80)**1.6
_gx=np.linspace(-SL/2-.01,SL/2+.01,61); _f=np.array([max(float(C.floor(SX+x+dx,SY+x*SROT+dy)) for dx in(-.006,-.003,0,.003,.006) for dy in(-.018,-.012,-.006,0,.006,.012,.018)) for x in _gx]); _f=np.convolve(np.pad(_f,4,'edge'),np.ones(9)/9,'valid')
FL=lambda x: float(np.interp(x,_gx,_f))
def on(x,y,h):
    """render script"""
    X=SX+x*cos(SROT)-y*sin(SROT); Y=SY+x*sin(SROT)+y*cos(SROT); return (X,Y,FL(x)+.0024+lift(x,y)+h)
nx,ny=96,10; V=[];U=[]
for j in range(ny+1):
    for i in range(nx+1):
        x=(i/nx-.5)*SL; y=(j/ny-.5)*SW
        if i in(0,nx): x+=.0022*n3(j*.7,i,5)+.0012*n3(j*2.3,i,8)
        if j in(0,ny): y+=.00025*n3(i*.4,j,6)
        V.append(on(x,y,0)); U.append((x,y))
Fc=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]
def paper(name,c0,c1,c2):
    m=mat(name,c1,.86); nt=m.node_tree; L=nt.links; tc=nt.nodes.new('ShaderNodeTexCoord'); b=bsdf(m)
    def nz(sc,det): n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=det; n.inputs['Roughness'].default_value=.65; L.new(tc.outputs['Object'],n.inputs['Vector']); return n.outputs[0]
    r=nt.nodes.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position,e[1].position=.30,.68; e[0].color,e[1].color=(*c0,1),(*c1,1); q=e.new(.46); q.color=(*c2,1); L.new(nz(34,9),r.inputs[0]); L.new(r.outputs[0],b['Base Color'])
    bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.5; bp.inputs['Distance'].default_value=.0009; ad=nt.nodes.new('ShaderNodeMath'); ad.operation='MULTIPLY_ADD'; L.new(nz(1500,3),ad.inputs[0]); ad.inputs[1].default_value=.22; L.new(nz(110,6),ad.inputs[2]); L.new(ad.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],b['Normal']); return m
strap=meshobj('翁老板的纸带',V,Fc,paper('纸带_写字',(.50,.48,.42),(.86,.85,.80),(.78,.765,.71)),True,root); so=strap.modifiers.new('厚','SOLIDIFY'); so.thickness=.00018; so.offset=1
VI=[];FI=[]
def pen(P,w,tip):
    """render script"""
    P=smoothline(P); L=[0]
    for a,b in zip(P,P[1:]): L.append(L[-1]+(b-a).length)
    n=max(8,int(L[-1]/.00042)); sd=r8.random()*50; Q=[]
    for i in range(n+1):
        d=L[-1]*i/n; j=next((q for q in range(len(P)-1) if L[q+1]>=d-1e-9),len(P)-2); Q.append(P[j].lerp(P[j+1],(d-L[j])/max(1e-9,L[j+1]-L[j]))+Vector((.00016*n3(d*160,sd),.00016*n3(d*160,sd+5),0)))
    b0=len(VI); lay=.00034+.00002*(len(FI)%5)
    for i,c in enumerate(Q):
        T=(Q[min(n,i+1)]-Q[max(0,i-1)]).normalized(); N_=Vector((-T.y,T.x,0)); u=i/n; e=min(1,.55+i*.16)*(1+.22*exp(-(u/.10)**2)); e*=(1-.80*smooth((u-.62)/.38)) if tip=='t' else min(1,.6+(n-i)*.14)*(1+.14*exp(-((1-u)/.10)**2)); ww=w*e*(1+.10*n3(i*.21,sd,3))
        for k in(-1,0,1): q=c+N_*(ww/2*k+k*.00005*n3(i*1.7,sd+k,9)); VI.append(on(q.x,q.y,lay))
    for i in range(n):
        for k in(0,1): FI.append((b0+i*3+k+3,b0+i*3+k+4,b0+i*3+k+1,b0+i*3+k))
GP=.045; big=lambda g: 1.16 if g[0] in'160万' else 1.; x0=-(sum(g[1]*big(g) for g in GL)+GP*(len(GL)-1))*EM/2
for n_,g in enumerate(GL):
    dy=r8.gauss(0,.05)+.016*(n_-5); k=big(g)*r8.uniform(.90,1.07); ro=r8.gauss(.03,.055); hv=1.75 if big(g)>1 else 1.; ox=x0+g[1]*EM*k/2
    for rep in range(2 if hv>1 else 1):
        for st in g[2:]:
            Q=[((a-g[1]/2+.13*(b-.5)+r8.gauss(0,.020))*k,(b-.5+r8.gauss(0,.020))*k) for a,b in st[1:]]; e=r8.uniform(0,.06)
            if len(Q)>1 and st[0]=='t': d=(Q[-1][0]-Q[-2][0],Q[-1][1]-Q[-2][1]); Q[-1]=(Q[-1][0]+d[0]*(e+.10),Q[-1][1]+d[1]*(e+.10))
            pen([(ox+(x*cos(ro)-y*sin(ro))*EM,(x*sin(ro)+y*cos(ro)+dy)*EM) for x,y in Q],EM*r8.uniform(.078,.100)*hv*(.8 if rep else 1),st[0])
    x0+=(g[1]*big(g)+GP)*EM
M_pen=mat('纸带_记号笔墨',(.013,.012,.016),.42); meshobj('翁老板的字',VI,FI,M_pen,False,root)

piv=D.objects['灯泡_摆轴']; lx,ly,_z=W(-1.02,.42,0); piv.location=(lx,ly,2.15); lb=D.objects['灯_裸灯泡'].data; lb.color=BULB_COLOR; lb.energy=175
for i,(a,ph_,d) in enumerate(((.035,.0,1.),(.060,.6,1.))): anim(piv,'rotation_euler',[(f/30,a*exp(-f/30*.05)*sin(2*pi*f/30/BULB_PERIOD+ph_)) for f in range(0,393,3)],i)
cp=W(.95,-.38,1.30); cool=lamp('门缝冷光','AREA',cp,9.,(.50,.70,1.),.35); cool.rotation_euler=(Vector(cp)-Vector(W(0,0,.05))).to_track_quat('Z','Y').to_euler(); cool.data.shape='RECTANGLE'; cool.data.size=.06; cool.data.size_y=.9

def orb(L_,r,tilt,az): a=radians(az); q=radians(tilt); return W(L_[0]+r*sin(q)*sin(a),L_[1]-r*sin(q)*cos(a),L_[2]+r*cos(q))
Z=lambda p: (p[0],p[1],C.z(p[2]))
def onph(t,dx=-.045,dy=-.050,dz=-.010):
    """render script"""
    p=C.phone0(t)[0]; return (p[0]+dx,p[1]+dy,p[2]+dz)
CK=[(0,Z((-.135,.236,.365)),.30,42,-10),(.90,Z((-.004,.226,.355)),.50,40,-3),(1.40,Z((.030,.175,.335)),.52,43,4),(2.1,onph(2.6),.54,49,12),(3.7,onph(3.7),.51,57,20),(5.2,onph(5.2),.49,60,13),(6.8,onph(6.8),.47,60,-2),(8.2,onph(8.2),.455,58,-14),(9.35,onph(9.6,-.050,-.050),.445,54,-12),(10.05,(.022,-.040,.010),.42,50,-5),(10.75,(.022,-.036,.010),.385,53,0),(11.65,(.068,.052,.030),.265,67,-10)]
CP_=[(t,orb(l,r,a,z)) for t,l,r,a,z in CK]+[(12.25,W(.155,-.040,.056)),(12.75,W(.183,.070,.030)),(13.05,W(.197,.126,.020))]; Lk=[(q[0],W(*q[1])) for q in CK]+[(12.25,W(.178,.080,.022)),(12.75,W(.212,.156,.018)),(13.05,W(.220,.172,.015))]
LE=[(0,52),(1.4,50),(3.7,56),(6.8,58),(9.4,52),(10.1,50),(11.65,50),(12.25,42),(13.,40)]
def foc(t):
    """render script"""
    a=smooth((t-1.25)/.6); b=smooth((t-9.35)/.45); c=smooth((t-10.85)/.6); d=smooth((t-11.85)/.5); v=Vector(path(Lk,t)); p=phone(min(t,13.))[0]; ph=MB@Vector(p); m=MB@Vector((p[0]-.025,p[1]-.050,p[2]-.012)); return tuple(v.lerp(m,a).lerp(MB@Vector((SX,SY,.006)),b).lerp(ph,c).lerp(v,d))
FO=[(k/10,foc(k/10)) for k in range(132)]; FS=[(t,max(2.8 if t>11.7 else 4.,min(11.,(.075 if t<11.7 else .035)*path(LE,t)**2/(50*(Vector(p)-Vector(path(CP_,t))).length)))) for t,p in FO]
cam=camera(N,CP_,Lk,lens=LE,fstop=FS,focus=FO,roll=[(0,-3),(1.2,0),(3.7,2.5),(6.8,-2),(9.4,-1),(11.,1),(12.2,-2),(13.,-6)],hand=.35,seed=4,sway=(.004,.28),bumps=[(a,.05) for a in HITS]); cam.data.dof.aperture_ratio=1.33; cam.data.dof.aperture_blades=0

S.frame_set(120); Mp=PH.matrix_world; g0=Mp@Vector((-.022,.030,.0045)); nn_=(Mp.to_3x3()@Vector((0,0,1))).normalized(); vv=(g0-cam.matrix_world.translation).normalized(); rf=vv-2*vv.dot(nn_)*nn_; c0=g0+rf*.8; ux=(Mp.to_3x3()@Vector((1,.45,0))).normalized(); uy=rf.cross(ux).normalized(); ux=uy.cross(rf).normalized()
card=meshobj('门缝倒影',[tuple(c0+ux*a*.022+uy*b*.30) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))],[(0,1,2,3)],mat('门缝倒影',(0,0,0),1,emit=1.6,ecol=(.62,.76,1.))); card.visible_camera=card.visible_diffuse=card.visible_shadow=card.visible_volume_scatter=card.visible_transmission=False

def hits_screen(o,cam_l,Mi):
    """render script"""
    me=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data if o.data.shape_keys else o.data; M=Mi@o.matrix_world; vs=me.vertices; q=max(1,len(vs)//160)
    for v in list(vs)[::q]:
        p=M@v.co
        if p.z<=.0062: continue
        k=(p.z-.0041)/(p.z-cam_l.z) if p.z!=cam_l.z else 9
        if 0<k<1:
            h=p.lerp(cam_l,-(p.z-.0041)/(cam_l.z-p.z))
            if abs(h.x)<.0365 and abs(h.y)<.0765: return True
    return False
cut={}; bad=set()
for f in range(int(F(HITS[0]))-1,int(F(HITS[-1]))+20):
    act=[o for o in R['沓'] if o not in cut and not next(c for c in fcurves(o) if c.data_path=='hide_render').evaluate(f)>.5]; bs=[o for o in R['断皮筋'] if o not in bad and not next(c for c in fcurves(o) if c.data_path=='hide_render').evaluate(f)>.5]
    if not act and not bs: continue
    S.frame_set(f); Mi=PH.matrix_world.inverted(); cl=Mi@cam.matrix_world.translation
    for o in act:
        if hits_screen(o,cl,Mi): cut[o]=f
    for o in bs:
        if hits_screen(o,cl,Mi): bad.add(o)
S.frame_set(330); inv=(MB@Matrix.Translation((SX,SY,0))@Matrix.Rotation(SROT,4,'Z')).inverted(); dg=bpy.context.evaluated_depsgraph_get()
for o in R['断皮筋']+R['散']:
    me=o.evaluated_get(dg).data; M=inv@o.matrix_world
    if any(abs((M@v.co).x)<SL/2-.004 and abs((M@v.co).y)<SW/2 for v in me.vertices): bad.add(o)
def rehide(o,ks):
    for c in [c for c in fcurves(o) if c.data_path=='hide_render']:
        while len(c.keyframe_points): c.keyframe_points.remove(c.keyframe_points[0])
        c.keyframe_points.add(len(ks)); c.keyframe_points.foreach_set('co',[float(q) for k in ks for q in k]); [setattr(k,'interpolation','CONSTANT') for k in c.keyframe_points]; c.update()
for o,f in cut.items():
    c=next(c for c in fcurves(o) if c.data_path=='hide_render'); a=min([k.co.x for k in c.keyframe_points if k.co.y<.5] or [f]); rehide(o,[(0,1.),(a,0.),(f,1.)] if a<f else [(0,1.)])
bad|={o for o in R['散'] if o.name in('纸带_底4','纸带_底5','纸带_底6')}
for o in bad: D.objects.remove(o)
print('查 收短的钱沓',len(cut),'去掉的皮筋',len(bad),'还飞的',len(R['断皮筋'])+len(R['散'])-len(bad)); S.frame_set(1)
look.wear(.6,skip=(*cash07.SKIP,'记号笔')); look.haze(.010,box=((.02,.02,.01),(4.68,4.18,2.14))); look.lowkey(key=['裸灯泡','手机光','门缝冷光'],fill=.08)
T_.narr('这160万美元，是第八大道翁老板的',round(F(6.6)),round(F(10.4)))
T_.finish(cam)
