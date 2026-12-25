"""render script"""
import bpy,os,sys,math,random; ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../..')); sys.path.insert(0,ROOT+'/cluster/lib'); import numpy as np, look, s22 as K, text3d as T, s22_light as G
from mathutils import Vector as V,Matrix,Euler
FR=K.init(330);S=bpy.context.scene;D=bpy.data.objects;U=bpy.context.view_layer.update
D['pr_mini_phone'].location=(.70,-1.15,.03)
K.prop('slippers',replace=[n for n in('拖鞋','拖鞋.001','拖鞋.002','拖鞋.003') if n in D]);K.prop('shoes_wet')
for n,p_ in(('pr_paper.004',(1.35,.45,.027)),('pr_paper.003',(-.55,-1.55,.027))):
    if n in D: D[n].location=p_
K.shoes('row')
def put(n,x,y,a):
    if n in D: D[n].location=(x,y,.022);D[n].rotation_euler=(0,0,math.radians(a))

for n in('SLIPPERS_V','SLIPPERS_M','SLIPPERS_X'):
    if n in D: D[n].scale=(1.03,1,.74)
put('HIS_SHOES',.12,.15,-43);put('SLIPPERS_V',.31,-.05,128);put('SLIPPERS_M',-.10,.20,-75);put('SLIPPERS_X',-.17,.47,-150)
for n,p_ in(('pr_paper.007',(.62,.61,.027)),('pr_paper.012',(.95,-.12,.027)),('pr_paper.011',(-.62,-.35,.027))):
    if n in D: D[n].location=p_
try:
    import s22_cloth;bl=getattr(s22_cloth,'blanket',s22_cloth.blankets)('heap',1)
    for b_ in(bl if isinstance(bl,(list,tuple)) else [bl]): b_.location=b_.location+V((-.42,-.50,0))
except Exception as e: print('毯子堆还没到',e)

def seg(cam,a,b,keys,hand=.35,seed=1,fs=4):
    """render script"""
    Fk=[k[0] for k in keys];pq=None;FS=[a-.5]+list(range(a,b+1))+[b+.4]
    for f in FS:
        t=f/30;p,q_,z=(K._spl([V(k[i]) for k in keys],Fk,f) for i in(1,2,4));L=K._spl([V((k[3],0,0)) for k in keys],Fk,f).x
        p=p+V((K.noise(seed,t*.5),K.noise(seed+1,t*.55),K.noise(seed+2,t*.6)))*.004*hand
        q=(q_-p).to_track_quat('-Z','Y')@Euler((.0022*hand*K.noise(seed+3,t*.8),.0022*hand*K.noise(seed+4,t*.7),.003*hand*K.noise(seed+5,t*.5))).to_quaternion()
        if pq and pq.dot(q)<0: q=-q
        pq=q.copy();cam.location=p;cam.rotation_quaternion=q;c=cam.data;c.lens=L;d=c.dof;m=q.to_matrix();fd=max(.05,(z-p).dot(m@V((0,0,-1))));d.focus_distance=fd;d.aperture_fstop=fs;d.aperture_ratio=1.33
        for o,n in((cam,'location'),(cam,'rotation_quaternion'),(c,'lens'),(d,'focus_distance'),(d,'aperture_fstop')): o.keyframe_insert(n,frame=f)
def cuts(cam):
    for q in(cam,cam.data):
        for fc in T._fc(q):
            for k in fc.keyframe_points: k.interpolation='CONSTANT' if abs(k.co.x%1-.4)<.05 else 'LINEAR'
def strands(name,P,Nm,length,rad,m,curl=.5,seed=1,pts=6,jit=.35):
    """render script"""
    r=np.random.default_rng(seed);n=len(P);L=length*(1+jit*r.standard_normal(n)).clip(.35,2);d=r.standard_normal((n,3));d-=(d*Nm).sum(1)[:,None]*Nm;d/=np.linalg.norm(d,axis=1)[:,None]+1e-9
    h=bpy.data.hair_curves.new(name);h.add_curves([pts]*n);o=D.new(name,h);S.collection.objects.link(o);A=np.zeros((n,pts,3))
    e=np.cross(Nm,d)
    for i in range(pts):
        t=i/(pts-1);A[:,i]=P+Nm*(L*(t-.35*curl*t*t))[:,None]+d*(L*curl*.8*t*t)[:,None]+e*(L*.18*np.sin(t*5+r.uniform(0,6,n)))[:,None]
    h.position_data.foreach_set('vector',A.astype('f4').ravel());a=h.attributes.get('radius') or h.attributes.new('radius','FLOAT','POINT');a.data.foreach_set('value',np.tile(np.linspace(rad,rad*.45,pts),n).astype('f4'));h.materials.append(m);return o
def surf(objs,count,seed=1,keep=None):
    """render script"""
    U();dg=bpy.context.evaluated_depsgraph_get();Ps=[];Ns=[];As=[]
    for o in objs:
        e=o.evaluated_get(dg);me=e.to_mesh();me.calc_loop_triangles();v=np.empty(len(me.vertices)*3,'f4');me.vertices.foreach_get('co',v);v=v.reshape(-1,3);M=np.array(o.matrix_world);v=v@M[:3,:3].T+M[:3,3]
        t=np.empty(len(me.loop_triangles)*3,'i4');me.loop_triangles.foreach_get('vertices',t);v=v[t.reshape(-1,3)];e.to_mesh_clear();Ps.append(v)
    v=np.concatenate(Ps);n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);ar=np.linalg.norm(n,axis=1);n=n/(ar[:,None]+1e-12)
    if keep is not None: ar=ar*keep(v.mean(1),n)
    r=np.random.default_rng(seed);i=r.choice(len(v),count,p=ar/ar.sum());a,b=r.random((2,count));s=a+b>1;a[s],b[s]=1-a[s],1-b[s]
    return v[i,0]+(v[i,1]-v[i,0])*a[:,None]+(v[i,2]-v[i,0])*b[:,None],n[i]
def soft(name,loc,to,w,sx,sy,col,glossy=True,cam_=False,diffuse=True):
    d=bpy.data.lights.new(name,'AREA');d.shape='RECTANGLE';d.size=sx;d.size_y=sy;d.energy=w;d.color=col;o=D.new(name,d);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(V(to)-V(loc)).to_track_quat('-Z','Y').to_euler();o.visible_camera=cam_;o.visible_glossy=glossy;o.visible_diffuse=diffuse;return o
COLD=(.62,.80,1);AMB=(1,.56,.22)
def fiber(name,rgb):
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();o=nt.nodes.new('ShaderNodeOutputMaterial');mx=nt.nodes.new('ShaderNodeMixShader');mx.inputs[0].default_value=.45
    a=nt.nodes.new('ShaderNodeBsdfDiffuse');b=nt.nodes.new('ShaderNodeBsdfTranslucent');a.inputs[0].default_value=b.inputs[0].default_value=(*rgb,1);nt.links.new(a.outputs[0],mx.inputs[1]);nt.links.new(b.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],o.inputs[0]);return m

CA,CB=74,263

lamp=D['水晶吊灯'];U();old=D['坠大.040'];HP=old.matrix_world.translation.copy();old.hide_render=True
def facet(name,prof,seg,sq,m):
    vs=[];fs=[]
    for k,(r,z) in enumerate(prof):
        for i in range(seg): a=2*math.pi*(i+.5*(k%2))/seg;vs.append((r*math.cos(a)*sq,r*math.sin(a),z))
    for k in range(len(prof)-1):
        for i in range(seg):
            j=(i+1)%seg;a,b,c,d=k*seg+i,k*seg+j,(k+1)*seg+i,(k+1)*seg+j
            fs+=[(a,b,c),(b,d,c)] if k%2==0 else [(a,b,d),(a,d,c)]
    fs.append(tuple(range(seg)));fs.append(tuple((len(prof)-1)*seg+i for i in range(seg))[::-1])
    me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.validate();me.materials.append(m);o=D.new(name,me);S.collection.objects.link(o)
    import bmesh;bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
    q=o.modifiers.new('b','BEVEL');q.width=.00022;q.segments=2;q.limit_method='ANGLE';q.angle_limit=.1;return o
gm=bpy.data.materials.new('HERO_CRYSTAL');gm.use_nodes=True;nt=gm.node_tree;nt.nodes.clear();out=nt.nodes.new('ShaderNodeOutputMaterial');a0=nt.nodes.new('ShaderNodeAddShader');a1=nt.nodes.new('ShaderNodeAddShader')
sm=nt.nodes.new('ShaderNodeTexNoise');sm.inputs['Scale'].default_value=90;sm.inputs['Detail'].default_value=5;rr=nt.nodes.new('ShaderNodeMapRange');rr.inputs[1].default_value=.52;rr.inputs[2].default_value=.75;rr.inputs[3].default_value=.0;rr.inputs[4].default_value=.09;nt.links.new(sm.outputs[0],rr.inputs[0])
gs=[]
for c,ior in(((1,0,0,1),1.535),((0,1,0,1),1.56),((0,0,1,1),1.60)):
    g=nt.nodes.new('ShaderNodeBsdfGlass');g.inputs['Color'].default_value=c;g.inputs['IOR'].default_value=ior;nt.links.new(rr.outputs[0],g.inputs['Roughness']);gs.append(g)
nt.links.new(gs[0].outputs[0],a0.inputs[0]);nt.links.new(gs[1].outputs[0],a0.inputs[1]);nt.links.new(a0.outputs[0],a1.inputs[0]);nt.links.new(gs[2].outputs[0],a1.inputs[1]);nt.links.new(a1.outputs[0],out.inputs[0])
br=K.mat('hero_brass',(.42,.27,.10),.32,1)
piv=D.new('HERO',None);S.collection.objects.link(piv);piv.parent=lamp;piv.matrix_parent_inverse=lamp.matrix_world.inverted();piv.location=HP
bead=facet('HERO_BEAD',[(.003,.0085),(.0068,.0052),(.0082,0),(.0068,-.0052),(.003,-.0085)],8,.62,gm);bead.parent=piv;bead.location=(0,0,-.0135)
drop_=facet('HERO_DROP',[(.0032,0),(.0062,-.005),(.0100,-.014),(.0146,-.026),(.0178,-.038),(.0176,-.048),(.0138,-.058),(.0072,-.066),(.0016,-.0705)],10,.56,gm)
cr=K.prop('crystal_drop')
p2=D.new('HERO2',None);S.collection.objects.link(p2);p2.parent=piv;p2.location=(0,0,-.0245);drop_.parent=p2;drop_.location=(0,0,-.0035)
for par,z,R,rx in((piv,-.0015,.0033,0),(piv,-.0035,.0028,1.57),(p2,.0006,.0031,0),(p2,-.0024,.0030,1.57)):
    c=bpy.data.curves.new('RING','CURVE');c.dimensions='3D';c.bevel_depth=.00048;c.bevel_resolution=4;sp=c.splines.new('POLY');sp.points.add(27);sp.use_cyclic_u=True
    for i in range(28): a=2*math.pi*i/28;sp.points[i].co=(R*math.cos(a),0,R*math.sin(a),1)
    c.materials.append(br);o=D.new('RING',c);S.collection.objects.link(o);o.parent=par;o.location=(0,0,z);o.rotation_euler=(0,0,rx+.4)
if cr:
    K.off('HERO');cr.location=(0,0,0);U();bb=[o.matrix_world@V(q) for o in K.parts(cr) if o.type in('MESH','CURVE') for q in o.bound_box];cr.parent=p2;p2.location=(0,0,-.0005);cr.location=(0,0,-max(q.z for q in bb))
def swg(f,l=0):
    t=max(0,(f-l))/30;return .34*max(0,1-f/60)**1.5*math.sin(t*8.6+1.9)
K.bake(piv,1,64,lambda f:dict(rotation_euler=(swg(f),.45*swg(f,5),.0)))
K.bake(p2,1,FR,lambda f:dict(rotation_euler=(.6*swg(f,3),.3*swg(f,7),1.15+1.5*max(0,1-f/60)**1.4*math.sin(f/30*2.6)+.0*f)))
CMID=HP+V((0,0,-.058))
for i,o in enumerate([o for o in bpy.data.collections['水晶吊灯'].objects if o.name.startswith('坠') and o!=old]):
    r=random.Random(i);w1,w2,p1=r.uniform(7,11),r.uniform(6,10),r.uniform(0,6);b=o.rotation_euler.copy()
    K.bake(o,1,62,lambda f:dict(rotation_euler=(b.x+.2*max(0,1-f/40)**2*math.sin(f/30*w1+p1),b.y+.2*max(0,1-f/40)**2*math.sin(f/30*w2+p1),b.z)))

cam=K.camera(lens=100,fstop=4);PH=V((-1.285,-2.585,.655))
seg(cam,1,CA-1,[(1,HP+V((.80,.17,-.035)),CMID+V((0,.012,.004)),100,CMID),(CA,HP+V((.70,.145,-.048)),CMID+V((0,.006,.002)),100,CMID)],hand=.6,seed=6,fs=4)
seg(cam,CA,CB-1,[(CA,(1.25,1.18,.36),(.66,.64,.02),55,(.62,.60,.03)),(112,(1.235,1.17,.355),(.42,.45,.03),54,(.38,.40,.03)),(148,(1.21,1.15,.35),(.05,.205,.030),52,(.17,.20,.07)),(CB,(1.13,1.075,.33),(.04,.205,.035),52,(.16,.19,.07))],hand=.5,seed=16,fs=6.3)
seg(cam,CB,FR,[(CB,(-.70,-2.13,.79),PH+V((.012,.01,.018)),80,PH+V((.03,.0,.0))),(FR+1,(-.735,-2.165,.785),PH+V((.010,.01,.018)),82,PH+V((.03,.0,.0)))],hand=.8,seed=26,fs=8)
cuts(cam)

G.day(cam,take='22-07');G.level(2,window=.2);G.level(CA,window=.7);G.level(CB,key=.35)

a1=soft('A_COLD',HP+V((-.55,-.34,.02)),CMID,.7,.10,.55,COLD);a2=soft('A_WARM',HP+V((-.34,.34,-.16)),CMID,.35,.05,.22,AMB);a3=soft('A_RIM',HP+V((-.10,-.30,.34)),CMID,.35,.10,.10,COLD)
for o in(a1,a2,a3): K.hide(o,CA,FR)
for f in range(1,CA,2):
    a1.data.energy=.7*(1+.12*K.noise(3,f/30*.8));a1.data.keyframe_insert('energy',frame=f)

G.sun_patch([(CA,(-.75,-.35),0),(100,(-.50,-.12),.35),(165,(.08,.20),1.0),(CB-1,(.16,.24),1.0),(CB+1,(.16,.24),0)],radius=.42,crystals=0)

c1=soft('C_COLD',(-1.95,-2.05,1.02),PH,2.6,.30,.30,COLD);K.hide(c1,1,CB-1)
D['灯_台灯'].data.energy=.7

def spot(f): return V(K.ev(f,[(1,(.66,.63,.03)),(CA+10,(.66,.63,.03)),(144,(.19,.22,.07)),(FR,(.15,.20,.07))]))
SRC=CMID+V((0,0,-.05))
for n,c,dx in(('R',(1,.08,.02),-.030),('Y',(1,.55,.06),-.014),('G',(.08,1,.20),.006),('B',(.08,.18,1),.030)):
    l=bpy.data.lights.new('PRISM_'+n,'SPOT');l.color=c;l.spot_size=math.radians(3.0);l.spot_blend=.95;l.shadow_soft_size=.016;o=D.new('PRISM_'+n,l);S.collection.objects.link(o);o.scale=(.55,1.5,1);o.visible_camera=False;o.rotation_mode='QUATERNION'
    for f in range(CA-1,FR+1):
        sh=1+.10*K.noise(33,f/30*1.2);o.location=SRC;o.rotation_quaternion=(spot(f)+V((dx*.8*sh,-dx*.9,0))-SRC).to_track_quat('-Z','Y');o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f)
    for f,x in((CA,.5),(110,.9),(150,1.0),(CB,.8)): l.energy=165*x;l.keyframe_insert('energy',frame=f)
    K.hide(o,1,CA-1)

rug=[o for o in bpy.data.collections['地毯'].objects if o.type=='MESH'][0]
rg=np.random.default_rng(2)
def pile(n,cx,cy,sx,sy,L,seed):
    r=np.random.default_rng(seed);P=np.stack([cx+(r.random(n)-.5)*sx,cy+(r.random(n)-.5)*sy,np.full(n,.0185)],1);Nm=np.tile([0,0,1.],(n,1))+r.standard_normal((n,3))*.28;Nm/=np.linalg.norm(Nm,axis=1)[:,None]
    keep=np.ones(n,bool)
    for o in [q for nme in('SLIPPERS_V','SLIPPERS_M','SLIPPERS_X','HIS_SHOES') if nme in D for q in K.parts(nme) if q.type=='MESH']:
        b=np.array([o.matrix_world@V(c) for c in o.bound_box]);c_=b.mean(0)

        inv=np.array(o.matrix_world.inverted());lp=P@inv[:3,:3].T+inv[:3,3];bb=np.array(o.bound_box);lo,hi=bb.min(0),bb.max(0);mid=(lo+hi)/2;hf=(hi-lo)/2+1e-6;e=((lp-mid)/hf)[:,:2]
        if hf[0]<.09 and hf[1]<.2: keep&=(np.abs(e)**3).sum(1)>.95
    return P[keep],Nm[keep]
wool=fiber('RUG_FIBER',(.50,.47,.42));U()
for k,(n,cx,cy,sx,sy) in enumerate(((75000,.08,.22,1.15,1.1),(40000,.68,.66,.72,.72))): P,Nm=pile(n,cx,cy,sx,sy,.011,40+k);strands(f'RUG_PILE{k}',P,Nm,.0105,.00016,wool,curl=.75,seed=50+k,pts=5)

terry=fiber('TERRY',(.78,.76,.72))
for k,n in enumerate(('SLIPPERS_V','SLIPPERS_M','SLIPPERS_X')):
    if n in D:
        P,Nm=surf([q for q in K.parts(n) if q.type=='MESH' and not q.hide_render],16000,70+k);strands('TERRY_'+n,P,Nm,.0030,.00013,terry,curl=1.0,seed=80+k,pts=5)

r=random.Random(5);N=72;ph=[r.uniform(0,6.28) for _ in range(5)]
def rad(a): return 1+.16*math.sin(2*a+ph[0])+.10*math.sin(3*a+ph[1])+.06*math.sin(5*a+ph[2])+.03*math.sin(9*a+ph[3])
vs=[(0,0,.0035)];fs=[]
for k,(s,z) in enumerate(((.5,.0035),(.85,.0033),(.95,.0026),(1,.0))):
    for i in range(N): a=2*math.pi*i/N;vs.append((.105*s*rad(a)*math.cos(a),.075*s*rad(a)*math.sin(a),z))
for i in range(N): j=(i+1)%N;fs.append((0,1+i,1+j));fs+=[(1+k*N+i,1+(k+1)*N+i,1+(k+1)*N+j,1+k*N+j) for k in range(3)]
me=bpy.data.meshes.new('PUDDLE');me.from_pydata(vs,[],fs);me.shade_smooth();pd=D.new('PUDDLE',me);S.collection.objects.link(pd);pd.location=(.35,.36,.0275)
m=bpy.data.materials.new('PUDDLE');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();n=nt.nodes.new;L=nt.links.new
out=n('ShaderNodeOutputMaterial');mx=n('ShaderNodeMixShader');gl=n('ShaderNodeBsdfGlossy');gl.inputs['Roughness'].default_value=.012;tr=n('ShaderNodeBsdfTransparent');tr.inputs[0].default_value=(.40,.37,.33,1);fr=n('ShaderNodeFresnel');fr.inputs[0].default_value=1.6
tc=n('ShaderNodeTexCoord');wv=n('ShaderNodeTexWave');wv.wave_type='RINGS';wv.rings_direction='SPHERICAL';wv.inputs['Scale'].default_value=16;bp=n('ShaderNodeBump');bp.inputs['Distance'].default_value=.004
L(tc.outputs['Object'],wv.inputs['Vector']);L(wv.outputs[1],bp.inputs['Height']);L(bp.outputs[0],gl.inputs['Normal']);L(bp.outputs[0],fr.inputs['Normal']);L(fr.outputs[0],mx.inputs[0]);L(tr.outputs[0],mx.inputs[1]);L(gl.outputs[0],mx.inputs[2]);L(mx.outputs[0],out.inputs[0])
for f in range(1,FR+1):
    wv.inputs['Phase Offset'].default_value=-f*.35;wv.inputs['Phase Offset'].keyframe_insert('default_value',frame=f)
    bp.inputs['Strength'].default_value=.10*max(0,1-f/125)**2;bp.inputs['Strength'].keyframe_insert('default_value',frame=f)
me.materials.append(m)

D['pr_cord'].hide_render=True;U()
hs=D['pr_handset'];B=V((-1.215,-2.60,.628));hl=hs.location.copy();hm=hs.matrix_world.copy();hr=hs.rotation_euler.copy();up=hm.inverted().to_3x3()
par=hs.parent.matrix_world.inverted().to_3x3()
UPV=V((.20,.12,.95))
def lift(f): return K.ev(f,[(CB+7,0),(CB+16,1)])
_h=S.ray_cast(bpy.context.evaluated_depsgraph_get(),B+V((0,0,.02)),V((0,0,-1)))
if _h[0]: B=_h[1]+V((0,0,.003))
plg=mesh_cyl=bpy.data.meshes.new('PLUG');_v=[];_f=[]
for k,(rr_,zz) in enumerate(((.0068,-.004),(.0068,.0012),(.0058,.0022),(.0040,.0024),(.0036,.0095),(.0022,.0105))):
    for i in range(20): a=2*math.pi*i/20;_v.append((rr_*math.cos(a),rr_*math.sin(a),zz))
    if k: _f+=[((k-1)*20+i,(k-1)*20+(i+1)%20,k*20+(i+1)%20,k*20+i) for i in range(20)]
plg.from_pydata(_v,[],_f);plg.shade_smooth();plg.materials.append(K.mat('CORD_plug',(.03,.028,.025),.5));_o=D.new('CORD_PLUG',plg);S.collection.objects.link(_o);_o.location=B
END0=V((-1.262,-2.53,.668))
def end(f):
    s=lift(f);x=f-(CB+16);b=0 if x<0 else math.exp(-x*.16)*math.sin(x*1.15);slow=.012*K.noise(8,f/30*.8)*(f>CB+16)
    return END0+UPV*s*.62+V((.02*b+slow,.01*b,-.05*b+slow*.6+ (.03*K.smooth((f-CB-20)/25) if f>CB+20 else 0)))
for f in range(1,FR+1):
    s=lift(f);hs.location=hl+par@(end(f)-END0);hs.rotation_euler=(hr.x+s*.9,hr.y+s*.3,hr.z);hs.keyframe_insert('location',frame=f);hs.keyframe_insert('rotation_euler',frame=f)
K.hide(hs,CB+16,FR)
TN=62;SEG=14;RS=6;R=.0044;WR=.00125;cv=[];cf=[]
def cpt(i,Lz=1.0,bow=0):
    t=i/(TN*SEG);a=2*math.pi*i/SEG;e=min(1,t*16,(1-t)*16);return V((R*e*math.cos(a)+bow*math.sin(math.pi*t),R*e*math.sin(a),t*Lz))
def tube(Lz,bow):
    P=[cpt(i,Lz,bow) for i in range(TN*SEG+1)];o=[]
    for i,p in enumerate(P):
        d=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized();x=d.orthogonal().normalized() if i==0 else (px-d*px.dot(d)).normalized();px=x;y=d.cross(x)
        for k in range(RS): a=2*math.pi*k/RS;o.append(p+(x*math.cos(a)+y*math.sin(a))*WR)
    return o
VS=tube(.62,0);n_=TN*SEG+1
cf=[(i*RS+k,i*RS+(k+1)%RS,(i+1)*RS+(k+1)%RS,(i+1)*RS+k) for i in range(n_-1) for k in range(RS)]
cm=bpy.data.meshes.new('CORD');cm.from_pydata(VS,[],cf);cm.shade_smooth();cm.materials.append(D['pr_cord'].data.materials[0]);cd=D.new('CORD',cm);S.collection.objects.link(cd)
cd.shape_key_add(name='Basis');K1=cd.shape_key_add(name='bow');K2=cd.shape_key_add(name='short')
for i,p in enumerate(tube(.62,.10)): K1.data[i].co=p
for i,p in enumerate(tube(.10,0)): K2.data[i].co=p
cd.rotation_mode='QUATERNION'
for f in range(1,FR+1):
    a=end(f)-B;Ln=a.length;cd.location=B;cd.rotation_quaternion=V((0,0,1)).rotation_difference(a);x=f-(CB+16)
    K2.value=max(0,min(1,(.62-Ln)/.52));K1.value=(.55*(1-lift(f))*.5 if x<0 else .55*math.exp(-x*.10)*math.cos(x*1.7)+.03*K.noise(5,f/30*1.5))
    K1.slider_min=-1;cd.scale=(1,1,max(1,Ln/.62))
    for d,p in((cd,'location'),(cd,'rotation_quaternion'),(cd,'scale'),(K1,'value'),(K2,'value')): d.keyframe_insert(p,frame=f)

ph_=D['pr_desk_phone'];pl=ph_.location.copy();pr=ph_.rotation_euler.copy()
K.bake(ph_,CB-3,CB+40,lambda f:dict(location=pl+V((.006,.004,0))*K.spring((f-CB-15)/30,4,9),rotation_euler=(pr.x,pr.y,pr.z+.035*K.spring((f-CB-15)/30,4,8))))
ky=D['pr_key.005'];km=ky.data.materials[0].copy();ky.data=ky.data.copy();ky.data.materials[0]=km;p=next(x for x in km.node_tree.nodes if x.type=='BSDF_PRINCIPLED');p.inputs['Emission Color'].default_value=(1,.62,.18,1)
for f,x in((CB+17,0),(CB+20,0),(CB+22,9),(CB+34,9),(CB+37,2.5),(CB+42,9),(CB+66,9)): p.inputs['Emission Strength'].default_value=x;p.inputs['Emission Strength'].keyframe_insert('default_value',frame=f)

look.wear(.6,skip=('HERO','RUG_','TERRY','PUDDLE','CORD','pr_ph_ivory'))
iv=D['pr_phbody'].data.materials[0];nt=iv.node_tree;nt.nodes.clear();o_=nt.nodes.new('ShaderNodeOutputMaterial');p=nt.nodes.new('ShaderNodeBsdfPrincipled');nt.links.new(p.outputs[0],o_.inputs[0])
p.inputs['Base Color'].default_value=(.60,.49,.30,1);p.inputs['Subsurface Weight'].default_value=.12;p.inputs['Subsurface Radius'].default_value=(.004,.003,.0015)
def N_(t,sc,dt,st=None):
    n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=dt;g_=nt.nodes.new('ShaderNodeNewGeometry');nt.links.new(g_.outputs['Position'],n.inputs[0]);return n.outputs[0]
mr=nt.nodes.new('ShaderNodeMapRange');mr.inputs[1].default_value=.35;mr.inputs[2].default_value=.68;mr.inputs[3].default_value=.24;mr.inputs[4].default_value=.52;nt.links.new(N_('a',42,3),mr.inputs[0])
fw=nt.nodes.new('ShaderNodeTexWave');fw.wave_type='RINGS';fw.inputs['Scale'].default_value=420;fw.inputs['Distortion'].default_value=6;g_=nt.nodes.new('ShaderNodeNewGeometry');nt.links.new(g_.outputs['Position'],fw.inputs[0]);mm=nt.nodes.new('ShaderNodeMath');mm.operation='MULTIPLY_ADD';mm.inputs[1].default_value=.07;nt.links.new(fw.outputs[1],mm.inputs[0]);nt.links.new(mr.outputs[0],mm.inputs[2]);nt.links.new(mm.outputs[0],p.inputs['Roughness'])
bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.10;bp.inputs['Distance'].default_value=.0004;nt.links.new(N_('b',1500,2),bp.inputs['Height']);nt.links.new(bp.outputs[0],p.inputs['Normal'])
S.frame_set(1)
K.sub('他','是我不好。',at=78)
K.sub('他','先让我洗个澡。洗完了，从头讲给你们听。',at=130,frames=110)
K.sub('玛姬','不行，先吃饭。',at=276,frames=50)
T.finish(cam)
