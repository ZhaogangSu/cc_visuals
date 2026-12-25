"""render script"""
import os,sys; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[os.path.dirname(H),os.path.join(H,'..','..','lib'),os.path.join(H,'..','..','parts')]
import bpy,bmesh,math,random,lib24 as K,look,feather,pillow,chip,glasses,window24
import numpy as np
from mathutils import Vector as V, Quaternion as Q, Euler, Matrix, noise
S=bpy.context.scene; O=bpy.data.objects; sm=K.smooth; lerp=lambda a,b,u:a+(b-a)*u
HC,HP,HW=10,106,358
CH=V((.835,1.77,0)); PH=V((.41,1.47,.86)); TAB=.6885; CUP=V((1.725,2.625,TAB))
t=K.Take('24-17',ev=1.25,sun=(9,9,8),lamps=.55); N=t.n; rng=random.Random(2417)
FR=list(range(1,N+1))

def anim(o,frames,**ch):
    """render script"""
    if 'rotation_quaternion' in ch:
        o.rotation_mode='QUATERNION'; q=ch['rotation_quaternion']
        for i in range(1,len(q)):
            if q[i].dot(q[i-1])<0: q[i]=-q[i]
    for path,vals in ch.items():
        setattr(o,path,vals[0]); o.keyframe_insert(path,frame=frames[0])
        for fc in K.fcs(o):
            if fc.data_path!=path: continue
            kp=fc.keyframe_points; n=len(frames); kp.add(n-len(kp)); kp.foreach_set('co',[z for f,v in zip(frames,vals) for z in (f,v[fc.array_index])]); kp.foreach_set('interpolation',[1]*n); fc.update()
def vis(o,f0):
    o.hide_render=True; o.keyframe_insert('hide_render',frame=0); o.hide_render=False; o.keyframe_insert('hide_render',frame=f0)
def link(o): S.collection.objects.link(o); return o
def new(n,vs,fs,*ms,smooth=True,parent=None,loc=None):
    me=bpy.data.meshes.new(n); me.from_pydata([tuple(v) for v in vs],[],fs)
    for m in ms: me.materials.append(m)
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    o=link(bpy.data.objects.new(n,me)); o.parent=parent
    if loc is not None: o.location=loc
    return o
def lathe(n,prof,m,seg=64,**kw):
    """render script"""
    vs=[(r*math.cos(6.28318*i/seg),r*math.sin(6.28318*i/seg),z) for r,z in prof for i in range(seg)]; fs=[(j*seg+i,j*seg+(i+1)%seg,(j+1)*seg+(i+1)%seg,(j+1)*seg+i) for j in range(len(prof)-1) for i in range(seg)]
    return new(n,vs,fs,m,**kw)
def spots(m,scale,lo,hi,dark,rough=None):
    """render script"""
    nt=m.node_tree; Nn=nt.nodes; L=nt.links; p=next(n for n in Nn if n.type=='BSDF_PRINCIPLED'); tc=Nn.new('ShaderNodeTexCoord'); z=Nn.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=scale; z.inputs['Detail'].default_value=8; L.new(tc.outputs['Object'],z.inputs['Vector'])
    r=Nn.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=lo; r.color_ramp.elements[1].position=hi; b=tuple(p.inputs['Base Color'].default_value); r.color_ramp.elements[0].color=b; r.color_ramp.elements[1].color=(*dark,1); L.new(z.outputs[0],r.inputs[0]); L.new(r.outputs[0],p.inputs['Base Color'])

CORK=K.mat('杯垫皮',(.10,.045,.022),.55); spots(CORK,60,.4,.7,(.05,.02,.012)); K.bump(CORK,500,.25,.001)
def coaster(loc,parent=None,rz=0):
    o=lathe('杯垫',[(0,0),(.044,0),(.0465,.001),(.0475,.0025),(.0465,.004),(.0445,.0045),(.0435,.0038),(.0415,.0038),(.0405,.0045),(0,.0045)],CORK,loc=loc); o.rotation_euler.z=rz; return o
for n in('水杯左','水杯左水'): O[n].hide_render=True
CUPS=glasses.build(kinds=('soda','whisky','tooth','coffee'),pos={'soda':(-.012,2.527),'whisky':(0,2.625),'tooth':(-.004,2.722),'coffee':(.004,2.846)}); CUPS.location=(CUP.x,0,TAB)
glasses.ripple(CUPS,[(HW,.30)],end=N,speed=.6)
SURF=V((CUP.x,CUP.y,TAB+.052))
CS=coaster((.665,1.36,0),rz=.4)

for q in O['床头柜左台面'].modifiers:
    if q.type=='BEVEL': q.segments=14; q.width=max(q.width,.006)
def near_mat(name,objs,fn):
    m=bpy.data.materials[name].copy(); m.name=name+'_近'; nt=m.node_tree; p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); fn(nt,p)
    for o in objs:
        for sl in O[o].material_slots:
            if sl.material and sl.material.name==name: sl.link='OBJECT'; sl.material=m
def nmath(nt,op,a,b):
    n=nt.nodes.new('ShaderNodeMath'); n.operation=op
    for i,v in enumerate((a,b)):
        if hasattr(v,'node'): nt.links.new(v,n.inputs[i])
        else: n.inputs[i].default_value=v
    return n.outputs[0]
def addbump(nt,p,h,dist,strength=1):
    b=nt.nodes.new('ShaderNodeBump'); b.inputs['Distance'].default_value=dist; nt.links.new(h,b.inputs['Height'])
    if hasattr(strength,'node'): nt.links.new(strength,b.inputs['Strength'])
    else: b.inputs['Strength'].default_value=strength
    if p.inputs['Normal'].is_linked: nt.links.new(p.inputs['Normal'].links[0].from_socket,b.inputs['Normal'])
    nt.links.new(b.outputs[0],p.inputs['Normal'])
def walnut(nt,p):
    for n in nt.nodes:
        if n.type=='MAPPING': n.inputs['Scale'].default_value=[2.1*v for v in n.inputs['Scale'].default_value]
    tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(45,1900,900); nt.links.new(tc.outputs['Object'],mp.inputs[0]); z=nt.nodes.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=1; z.inputs['Detail'].default_value=3; nt.links.new(mp.outputs[0],z.inputs['Vector']); r=nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.30; r.color_ramp.elements[0].color=(.45,.42,.40,1); r.color_ramp.elements[1].position=.43; r.color_ramp.elements[1].color=(1,1,1,1); nt.links.new(z.outputs[0],r.inputs[0])
    x=nt.nodes.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=.8; nt.links.new(p.inputs['Base Color'].links[0].from_socket,x.inputs[6]); nt.links.new(r.outputs[0],x.inputs[7]); nt.links.new(x.outputs[2],p.inputs['Base Color']); addbump(nt,p,r.outputs[0],.00005,.6)
near_mat('胡桃木',['床头柜左台面'],walnut)
def weave(nt,p):
    tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'],sp.inputs[0]); z=nt.nodes.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=160; nt.links.new(tc.outputs['Object'],z.inputs['Vector']); w=nmath(nt,'MULTIPLY',z.outputs[0],2.2); s_=lambda a:nmath(nt,'SINE',nmath(nt,'ADD',nmath(nt,'MULTIPLY',a,8700),w),0)
    cd=nt.nodes.new('ShaderNodeCameraData'); mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value=.55; mr.inputs[2].default_value=1.1; mr.inputs[3].default_value=.55; mr.inputs[4].default_value=0; nt.links.new(cd.outputs['View Distance'],mr.inputs[0]); addbump(nt,p,nmath(nt,'MULTIPLY',s_(sp.outputs[0]),s_(sp.outputs[1])),.00008,mr.outputs[0])
near_mat(O['鹅绒被'].material_slots[0].material.name,['鹅绒被'],weave)
q=O['鹅绒被'].modifiers.new('近细分','SUBSURF'); q.levels=q.render_levels=1

CHIPS=[o for o in O if o.name.startswith('薯片.') and o.type=='MESH']; BAG=O['ctl_chips']; MOV={'水杯左','水杯左水'}|{o.name for o in CHIPS}|{o.name for o in BAG.children_recursive}|{CS.name}
bpy.context.view_layer.update(); DG=bpy.context.evaluated_depsgraph_get(); _g={}
def _bvh():
    """render script"""
    from mathutils.bvhtree import BVHTree
    vs=[];ps=[]
    for o in S.objects:
        if o.type not in('MESH','CURVE') or o.hide_render or o.name in MOV or o.name.startswith(('外_','steam','dust','天花','挂镜线','北墙','南墙','东墙','西墙','窗','帘')): continue
        bb=[o.matrix_world@V(c) for c in o.bound_box]
        if min(b.x for b in bb)>2.6 or max(b.x for b in bb)<-2.6 or max(b.y for b in bb)<.05 or min(b.z for b in bb)>1.19: continue
        e=o.evaluated_get(DG); m=e.to_mesh();
        if not m: continue
        n=len(vs); M=o.matrix_world; vs+=[M@v.co for v in m.vertices]; ps+=[tuple(n+k for k in p.vertices) for p in m.polygons]; e.to_mesh_clear()
    print('INFO 地形面数',len(ps)); return BVHTree.FromPolygons(vs,ps)
BV=_bvh()
def top(x,y):
    """render script"""
    k=(round(x*50),round(y*50))
    if k not in _g:
        p,n,_i,_d=BV.ray_cast(V((k[0]/50,k[1]/50,1.45)),V((0,0,-1)))
        if p is None: p,n=V((x,y,0)),V((0,0,1))
        _g[k]=(p.z,n if n.z>=0 else -n)
    return _g[k]
CH.z=K.ground(CH.x,CH.y)[0].z; CS.location.z=K.ground(.665,1.36)[0].z+.002
print('INFO 薯片落点',tuple(round(x,3) for x in CH))

for f,az,al,e,c in((1,9,9.5,9,(1,.68,.38)),(140,9,9.4,9,(1,.68,.38)),(185,11.6,9.2,9,(1,.66,.36)),(255,14,9.0,9.5,(1,.63,.33)),(N,14.8,8.7,9.5,(1,.60,.30))): t.sun(az,al,e,frame=f,color=c)
vs=S.view_settings
for f,e in((1,.5),(HP,.5),(HP+30,.2),(190,-.35),(275,-.25),(335,.6),(N,.7)): vs.exposure=e; vs.keyframe_insert('exposure',frame=f)

HK=[(3.62,(.47,1.55,.93)),(4.0,(.53,1.60,1.22)),(4.7,(.62,1.72,1.35)),(6.0,(.85,1.97,1.36)),(7.4,(1.20,2.20,1.30)),(8.8,(1.55,2.37,1.19)),(10.0,(1.785,2.47,1.06)),(11.0,(1.765,2.575,.925)),(HW/30-1/30,tuple(SURF+V((0,0,.004))))]
hts=[a for a,b in HK]; hps=[V(b) for a,b in HK]
def hero0(s): return K._cr(hps,hts,s)
def hero(f):
    s=(f-1)/30; p=hero0(s); T_=s-3.62; phi=6.283*T_/1.55+.6; am=sm(.5,1.6,T_)*(1-sm(10.3,11.45,s)); sw=math.sin(phi); A_=.055
    p+=V((.8*sw,-.6*sw,0))*A_*am+V((0,0,A_*.42*sw*sw*am)); w=max(0,(f-HW)/30)
    if f>=HW: p=SURF+V((.004*sm(0,2,w),-.003*sm(0,2,w),.0032+.0011*math.exp(-w/1.0)*math.sin(6.283*w/.30)))
    ax=V((.6,.8,0)); fl=sm(11.0,11.8,s)
    q=Q(ax,.85*sw*am)@Q(V((.8,-.6,0)),.35*math.sin(phi*.5)*am+(.30*(1-fl) if s>10 else .30*sm(5,10,s))+.05*math.exp(-w)*math.sin(6.283*w/.55)*(w>0))@Q((0,0,1),.4+.55*T_+(.0 if w==0 else -.35*(w-(1-math.exp(-w/1.2))*1.2)))@Q(V((.3,.9,.2)).normalized(),(1-sm(0,1.0,T_))*8*T_)
    return p,q

c0=CH+V((0,0,.006)); c1=tuple(c0)
L_=lambda s,d=(0,0,0):tuple(hero0(s)+V(d))

PK=[(0,(1.300,1.715,.820)),(1.7,(1.315,1.68,.830)),(2.9,(1.46,1.44,.91)),(3.55,(1.56,1.32,.975)),(4.2,(1.68,1.25,1.05)),(5.0,(1.72,1.28,1.13)),(6.2,(1.78,1.58,1.25)),(7.4,(2.00,1.90,1.24)),(8.8,(2.27,2.15,1.15)),(10.1,(2.47,2.37,1.03)),(11.8,(2.55,2.56,.905)),(13.97,(2.53,2.62,.885))]
XK=[(0,95,20),(1.7,92,20),(2.9,62,9),(3.55,52,6),(4.2,50,5),(5.0,64,6),(6.2,100,9),(7.4,116,10),(8.8,112,10),(10.1,80,9),(11.8,58,9),(13.97,57,9)]
AK=[(0,c1),(1.7,c1),(2.9,(.55,1.64,.785)),(3.55,(.45,1.56,.88)),(4.0,(.47,1.58,1.00))]; FK=[(0,c1),(1.7,c1),(2.9,(.60,1.68,.78)),(3.55,(.44,1.52,.88))]
_h=[hero(f)[0] for f in FR]
def avg(f,w): a=[_h[min(N,max(HP+6,k))-1] for k in range(f-w,f+w+1)]; return sum(a,V())/len(a)
END=V((1.72,2.690,.748)); CK=[]; ev=lambda T_,s:K._cr([V(b) for a,b in T_],[a for a,b in T_],s)
for s in [x*.25 for x in range(0,56)]+[13.97]:
    f=int(round(s*30))+1; p=ev(PK,s); x=ev([(a,(b,c,0)) for a,b,c in XK],s); w=sm(3.9,5.1,s); e=sm(10.2,11.9,s); a=ev(AK,min(s,4.0)); fo=ev(FK,min(s,3.55))
    if s>3.6: a=a.lerp(avg(f,14)+V((0,.005,-.022)),w).lerp(END,e); fo=fo.lerp(_h[f-1],sm(3.6,4.3,s))
    CK.append((s,tuple(p),tuple(a),x.x,x.y,tuple(fo)))
t.cam(CK,shake=.5)

c=t.camera; bump=lambda f:(lambda u:(1-math.exp(-u/.07))*math.exp(-u/.38))(max(0,(f-HP)/30)); w_=lambda f:6.283*2.4*max(0,(f-HP)/30)
anim(c,FR,delta_location=[V((.006*math.sin(w_(f)*.8),.004*math.sin(w_(f)*.6),-.020*math.sin(w_(f))))*bump(f) for f in FR])
CAMP=[p for p,q in t.path]

CHIP=chip.build(); snd=chip.drop(CHIP,HC,tuple(CH),ground=K.ground,yaw=.62); print('INFO 薯片',snd)

def fly(p0,v0,w0,r0,start,n,q0=None,flat=False,e=.28):
    p,v,q=p0.copy(),v0.copy(),(q0.copy() if q0 else Q()); w=w0.copy(); P=[p.copy()];R=[q.copy()]; dt=1/120; rest=None
    for k in range(1,n*4+1):
        if rest is None:
            v.z-=9.8*dt; v*=1-.5*dt; p=p+v*dt; q=Q(w.normalized(),w.length*dt)@q if w.length>1e-4 else q; g=top(p.x,p.y)[0]+r0
            if p.z<g:
                if g-p.z>.05: p-=v*dt; v.x*=-.3; v.y*=-.3
                else:
                    p.z=g
                    if abs(v.z)<.4: rest=k; nr=top(p.x,p.y)[1]; up=q@V((0,0,1)); qe=(up.rotation_difference(nr if up.z>=0 else -nr))@q; qs=q.copy()
                    else: v=V((v.x*.55,v.y*.55,-v.z*e)); w*=.5
        else: u=min(1,(k-rest)/20); q=qs.slerp(qe,sm(0,1,u))
        if k%4==0: P.append(p.copy()); R.append(q.copy())
    return P,R
def blast(p,a=1):
    """render script"""
    d=p-PH; d.z=0; r=max(.05,d.length); f=a*max(.15,1-r/.9); d.normalize(); return d*2.3*f+V((rng.uniform(-.3,.3),.5*f+rng.uniform(-.2,.2),rng.uniform(1.6,2.6)*f))
S.frame_set(HP-1); bpy.context.view_layer.update(); RI=CHIP.matrix_world.inverted()
for k_ in('a','b'):
    o=CHIP[k_]; M=o.matrix_world.copy(); P,Rr=fly(M.translation.copy(),blast(M.translation,.8),V([rng.uniform(-13,13) for _ in range(3)]),.004,HP,70,M.to_quaternion()); iq=RI.to_quaternion()
    for i,(p,q) in enumerate(zip(P,Rr)):
        o.location=RI@p; q=iq@q; q=q if i==0 or q.dot(lq)>=0 else -q; lq=q; o.rotation_quaternion=q; o.keyframe_insert('location',frame=HP-1+i); o.keyframe_insert('rotation_quaternion',frame=HP-1+i)
r=random.Random(6)
for o in list(CHIP['crumbs'].children):
    p0=o.matrix_world.translation.copy(); P,_=fly(p0,blast(p0,.8),V((3,2,1)),.001,HP,50)
    for i,p in enumerate(P): o.location=o.parent.matrix_world.inverted()@p; o.keyframe_insert('location',frame=HP-1+i)
S.frame_set(1); bpy.context.view_layer.update()

def hops(x,y):
    d=math.hypot(x-PH.x,y-PH.y); a2=.075/(1+4*d*d); T1=2*math.sqrt(2*a2/9.8); out=[]
    for f in FR:
        u=(f-HP-d*1.5)/30; h=0
        if 0<u<T1: h=4.9*u*(T1-u)
        elif T1<=u<T1*1.4: h=4.9*(u-T1)*(T1*1.4-u)
        out.append(h)
    return out
KN={'ctl_trayA':(-.6,1.44,.35),'ctl_trayB':(0,1.88,.4)}
for n,(x,y,k) in KN.items():
    o=O[n]; b=o.location.copy(); r=o.rotation_euler.copy(); h=hops(x,y); anim(o,FR[:200],location=[b+V((0,0,a*k)) for a in h[:200]],rotation_euler=[(r.x+a*.5*k,r.y-a*.5*k,r.z) for a in h[:200]])
for n in('蛋糕盘','熔岩蛋糕','熔岩蛋糕.001','熔岩蛋糕.002','熔岩蛋糕.003','流出来的浆','芯里的浆','甜品勺','菠菜碗','菠菜','用过的餐巾.001'):
    o=O[n]; h=hops(.24,1.05) if n not in('菠菜碗','菠菜','用过的餐巾.001') else hops(*((.07,1.1) if '菠' in n else (.72,1.66))); b=o.location.copy(); k=.6*(1.15 if '蛋糕' in n and n!='蛋糕盘' or n=='甜品勺' else 1); anim(o,FR[:200],location=[b+V((0,0,a*k)) for a in h[:200]])
def ring(f,per,dec):
    u=(f-HP-2)/30; return math.exp(-u/dec)*math.sin(6.283*u/per) if u>0 else 0
for n,a,per in(('汤碗汤',.11,.42),('小碗1汤',.10,.31),('冰水水',.13,.33)): anim(O[n],FR,rotation_euler=[(a*ring(f,per,1.1)+.006*math.sin(f*.21),a*.6*ring(f-3,per*1.07,1.1),0) for f in FR])
def pivot(names,P,rx,ry):
    P=V(P)
    for n in names:
        o=O[n]; M=o.matrix_world.copy(); loc=[];q=[]
        for f in FR: W=Matrix.Translation(P)@Euler((rx(f),ry(f),0)).to_matrix().to_4x4()@Matrix.Translation(-P)@M; loc.append(W.translation.copy()); q.append(W.to_quaternion())
        anim(o,FR,location=loc,rotation_quaternion=q)
for sd,x,y in(('左',1.58,2.74),('右',-1.60,2.76)):
    pivot([f'台灯{sd}拉链'],(x-.03,y-.02,1.11),lambda f:.40*ring(f,.62,3.2)+.02*math.sin(f*.17),lambda f:.30*ring(f-4,.66,3.2))
W24=window24.build(dusk=.75,sun=(14.5,7.0)); t.steam((.11,1.87,.80),n=4,strength=.4); t.dust((-1.4,.7,.8),(1.7,2.7,1.7),n=320,size=.0008)

b=BAG.location.copy(); bq=BAG.rotation_euler.to_quaternion(); e1=V((.60,2.02,0)); e1.z=K.ground(e1.x,e1.y)[0].z+.004; n=17; F_=[1]+[HP+k for k in range(n+12)]; P=[];R=[]
for f in F_:
    u=max(0,min(1,(f-HP)/n)); p=b.lerp(e1,u); T_=n/30; p.z=lerp(b.z,e1.z,u)+4.9*T_*T_*u*(1-u)*1.15+.05*math.sin(math.pi*u); k=f-HP-n
    if k>0: p.z+=.028*math.sin(math.pi*min(1,k/8)); p.x+=.02*min(1,k/8)
    P.append(p); R.append(Q((0,0,1),1.2*u)@Q(V((1,-.25,0)).normalized(),-6.283*u-(.16*math.sin(math.pi*min(1,max(0,k)/8))))@bq)
anim(BAG,F_,location=P,rotation_quaternion=R)
for o in CHIPS:
    M=o.matrix_world.copy(); bb=sum((M@V(c) for c in o.bound_box),V())/8; off=M.inverted()@bb; q0=M.to_quaternion(); s=M.to_scale(); P,R=fly(bb,blast(bb,1.2),V([rng.uniform(-16,16) for _ in range(3)]),.008,HP,80,q0); o.parent=None; o.matrix_world=M
    F_=[1]+[HP+k for k in range(len(P))]; anim(o,F_,location=[p-q@V([off[i]*s[i] for i in range(3)]) for p,q in zip([P[0]]+P,[R[0]]+R)],rotation_quaternion=[R[0]]+R)
p0=CS.location.copy(); P,R=fly(p0,V((-.25,1.7,2.3)),V((9,-4,7)),.003,HP,80,CS.rotation_euler.to_quaternion()); anim(CS,[1]+[HP+k for k in range(len(P))],location=[P[0]]+P,rotation_quaternion=[R[0]]+R)

PI=pillow.build(); pil=pillow.throw(PI,HP,at=(PH.x,PH.y,.75))

GR=feather.Ground(top,(-2.6,2.6),(.1,2.94),.03)
FC=np.array([hero(f)[0] for f in FR]); CA=np.array([tuple(c) for c in CAMP])
def bad(pos,birth,sc,f0):
    n=len(pos); fs=np.arange(n)+f0; c=CA[fs-1][:,None]; h=FC[fs-1][:,None]-c; q=pos-c; live=fs[:,None]>birth+5; d=np.linalg.norm(q,axis=-1); k=(q*h).sum(-1)/(h*h).sum(-1); off=np.linalg.norm(q-h*k[...,None],axis=-1); late=fs[:,None]>HP+30
    x=((d<.28)&live).any(0)|((k>.1)&(k<1.02)&(off<.045*k+.012)&late&live).any(0); e=pos[-1]; return x|((e[:,0]>1.62)&(e[:,0]<1.85)&(e[:,1]>2.44)&(e[:,1]<2.96))
SW=feather.swarm(GR,560,HP,N,pil,[dict(at=tuple(PH+V((.10,.04,-.02))),f=HP,U=5.0,R=.45,tau=.22,up=.65),dict(at=tuple(PH+V((.12,.05,0))),f=HP+11,U=2.2,R=.40,tau=.25,up=.9)],seed=11,reject=bad,births=(1,1,1,2,2,2,3,3,4,4,5,6,8,11,15,20))
fz=lambda i:np.linalg.norm(SW['pos'][max(0,int(SW['birth'][i])-HP+6)::4,i]-CA[HP-1+max(0,int(SW['birth'][i])-HP+6)::4][:len(SW['pos'][max(0,int(SW['birth'][i])-HP+6)::4,i])],axis=1).min()
near={i for i in range(len(SW['kind'])) if fz(i)<.62}; feather.place(SW,5,near)
HERO=feather.build('long',True,5); F_=list(range(HP+3,N+1)); h=[hero(f) for f in F_]; anim(HERO,F_,location=[a for a,b in h],rotation_quaternion=[b for a,b in h]); vis(HERO,HP+3)

SB=bpy.data.lights.new('太阳_羽毛','SUN'); SB.angle=.009; SB.color=(1,.70,.42); so=link(bpy.data.objects.new('太阳_羽毛',SB)); ts=O['太阳']
for f in range(HP,N+1,15): S.frame_set(f); so.rotation_mode='QUATERNION'; so.rotation_quaternion=ts.matrix_world.to_quaternion(); so.keyframe_insert('rotation_quaternion',frame=f)
S.frame_set(1)
hc=bpy.data.collections.new('只有羽毛'); hc.objects.link(HERO); so.light_linking.receiver_collection=hc; so.light_linking.blocker_collection=hc
for f,e in((1,0),(140,0),(172,2),(196,14),(300,13),(340,4),(HW,1.5)): SB.energy=e; SB.keyframe_insert('energy',frame=f)
print('INFO 羽毛',len(SW['kind']),'近景版',len(near))
look.wear(.7,skip=('埃及棉','床笠','被','羽','薯片','茶','牛奶','可乐','丝绸','灯罩','灯泡','天花','外_','steam','dust','汤','油','面条','feather','down'))
look.haze(.007,box=((-3.28,-2.98,.02),(3.28,2.98,3.03)),color=(1,.97,.92))
look.lowkey(key=['太阳','台灯左'],fill=.12)
t.subs()
K.T.finish(t.camera)
