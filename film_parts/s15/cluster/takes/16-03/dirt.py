
import numpy as np
from mathutils import Euler
RD=random.Random(77)
def M_(n,col,rough,**k):
    m=D.materials.new(n); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value=(*col,1); p.inputs['Roughness'].default_value=rough
    for a,v in k.items(): p.inputs[a.replace('_',' ')].default_value=v
    return m
def add(n,vs,fs,m,parent=None,smooth=True):
    me=D.meshes.new(n); me.from_pydata([tuple(v) for v in vs],[],fs); me.materials.append(m); o=D.objects.new(n,me); S.collection.objects.link(o); o.parent=parent
    if smooth:
        for q in me.polygons: q.use_smooth=True
    return o
WAT=K._water()

def caps(n,items,m,parent=None):
    vs=[];fs=[]
    for p,nn,r,h,st in items:
        q=nn.to_track_quat('Z','Y'); b=len(vs); se,ri=12,4; ph=RD.uniform(0,6.28)
        for i in range(ri+1):
            a=i/ri*math.pi/2
            for j in range(se): t=j/se*2*math.pi; k=1+.13*math.sin(2*t+ph)+.07*math.sin(3*t+ph*2); vs.append(p+q@V((r*k*math.cos(a)*math.cos(t),r*k*st*math.cos(a)*math.sin(t),h*math.sin(a))))
        for i in range(ri):
            for j in range(se): fs.append((b+i*se+j,b+i*se+(j+1)%se,b+(i+1)*se+(j+1)%se,b+(i+1)*se+j))
    return add(n,vs,fs,m,parent)
def puddle(n,x,y,z,rx,ry,h=.0014,seed=0,m=None):
    vs=[(x,y,z+h)];fs=[];N1=72
    for ring,(k,zz) in enumerate(((.55,h),(.88,h),(.97,h*.75),(1.0,0))):
        for i in range(N1):
            t=i/N1*2*math.pi; r=1+.55*noise.noise(V((math.cos(t)*1.1+seed*3.1,math.sin(t)*1.1,seed)))+.2*noise.noise(V((math.cos(t)*3+seed,math.sin(t)*3,2))); vs.append((x+rx*r*k*math.cos(t),y+ry*r*k*math.sin(t),z+zz))
    fs+=[(0,1+i,1+(i+1)%N1) for i in range(N1)]
    for a in range(3): fs+=[(1+a*N1+i,1+(a+1)*N1+i,1+(a+1)*N1+(i+1)%N1,1+a*N1+(i+1)%N1) for i in range(N1)]
    return add(n,vs,fs,m or WAT)
FZ=.7535
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
def down(x,y,z=1.2):
    h,l,n,_,o,_m=S.ray_cast(dg,V((x,y,z)),V((0,0,-1))); return (l,n,o) if h else None

for i,(x,y,a,b) in enumerate(((-.40,3.42,.085,.045),(.10,3.40,.12,.035),(-.10,3.47,.05,.025),(-.52,3.28,.035,.05),(.34,3.32,.07,.04))): puddle('PUD_16_03',x,y,FZ+.0008,a,b,seed=i+1)
caps('FLOORDROPS',[(V((RD.uniform(-.6,.5),RD.uniform(3.15,3.55),FZ+.0008)),V((0,0,1)),r,r*.35,1) for r in [RD.choice((.0012,.002,.003,.0045)) for _ in range(90)]],WAT)
pap=M_('NAPKIN_16_03',(.74,.72,.67),.95); pap.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value=0
def napkin(x,y,w,rot,seed,amp):
    n=44; vs=[];fs=[]
    for j in range(n+1):
        for i in range(n+1):
            u,v=i/n-.5,j/n-.5; d=abs(noise.noise(V((u*5+seed,v*5,1))))*1.6+abs(noise.noise(V((u*11+seed,v*9,4))))*.7+abs(noise.noise(V((u*26,v*24,seed))))*.22; sh=1-.35*amp*20*0
            c=math.cos(rot);s_=math.sin(rot); X=w*(u+.10*noise.noise(V((u*4,v*4,seed+9)))); Y=w*.8*(v+.12*noise.noise(V((u*4+7,v*4,seed+9)))); vs.append((x+X*c-Y*s_,y+X*s_+Y*c,FZ+.001+amp*d))
    fs=[(j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i) for j in range(n) for i in range(n)]
    return add('NAPKIN_16_03',vs,fs,pap)
napkin(.13,3.30,.13,.5,3,.022)
mud=M_('MUD_16_03',(.045,.034,.024),.75)
def sole(x,y,rot,seed):
    vs=[];fs=[]; c,s_=math.cos(rot),math.sin(rot); r=random.Random(seed)
    for k in range(520):
        v=r.uniform(-.14,.14); half=.042 if v>.0 else (.030 if v>-.05 else .034)
        half*=math.sqrt(max(0,1-max(0,(v-.08)/.062)**2)) if v>.08 else (math.sqrt(max(0,1-max(0,(-v-.10)/.042)**2)) if v<-.10 else 1); u=r.uniform(-half,half)
        if (v*62)%1<.36 or (-.052<v<-.012 and r.random()<.8) or noise.noise(V((u*34+seed,v*22,3)))<-.10: continue
        a=r.uniform(0,3);b=len(vs);R_=r.uniform(.0016,.0046)
        for i in range(7): t=a+i*.8976; q=R_*r.uniform(.6,1.2); X=u+q*1.5*math.cos(t);Y=v+q*.7*math.sin(t); vs.append((x+X*c-Y*s_,y+X*s_+Y*c,FZ+.0008+(.0007 if i%2 else .0002)))
        fs.append(tuple(range(b,b+7)))
    add('SOLE_16_03',vs,fs,mud,smooth=False)
sole(-.43,3.36,.35,1)

def rot_petals():
    m=D.materials.new('PETAL_OLD'); m.use_nodes=True; nt=m.node_tree; p=nt.nodes['Principled BSDF']; at=nt.nodes.new('ShaderNodeAttribute'); at.attribute_name='edge'; nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=130; nz.inputs['Detail'].default_value=6; tc=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'],nz.inputs['Vector'])
    a=nt.nodes.new('ShaderNodeMath'); a.operation='MULTIPLY_ADD'; nt.links.new(nz.outputs[0],a.inputs[0]); a.inputs[1].default_value=1.5; nt.links.new(at.outputs['Fac'],a.inputs[2]); cr=nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(a.outputs[0],cr.inputs[0]); e=cr.color_ramp.elements; e[0].position=.80; e[0].color=(.66,.57,.43,1); e[1].position=1.0; e[1].color=(.085,.036,.014,1); k=e.new(.90); k.color=(.42,.26,.12,1)
    mp=nt.nodes.new('ShaderNodeMapRange'); mp.inputs[2].default_value=2.0; nt.links.new(a.outputs[0],mp.inputs[0]); nt.links.new(mp.outputs[0],cr.inputs[0]);
    for q,t in((0,.42),(1,.60),(2,.80)): cr.color_ramp.elements[q].position=t
    nt.links.new(cr.outputs[0],p.inputs['Base Color']); p.inputs['Roughness'].default_value=.55; p.inputs['Subsurface Weight'].default_value=.25; p.inputs['Subsurface Radius'].default_value=(.004,.002,.001); p.inputs['Subsurface Scale'].default_value=.5
    b=nt.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value=.5; b.inputs['Distance'].default_value=.0006; w=nt.nodes.new('ShaderNodeTexNoise'); w.inputs['Scale'].default_value=420; mpp=nt.nodes.new('ShaderNodeMapping'); mpp.inputs['Scale'].default_value=(1,.12,1); nt.links.new(tc.outputs['Object'],mpp.inputs[0]); nt.links.new(mpp.outputs[0],w.inputs['Vector']); nt.links.new(w.outputs[0],b.inputs['Height']); nt.links.new(b.outputs[0],p.inputs['Normal']); m.use_backface_culling=False
    for me in {o.data for o in D.objects if o.name.startswith('PET_16_03')}:
        bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-6); bmesh.ops.subdivide_edges(bm,edges=bm.edges,cuts=1,use_grid_fill=True); sd=RD.uniform(0,50); c=sum((v.co for v in bm.verts),V())/len(bm.verts); far=max((v.co-c).length for v in bm.verts)
        lay=bm.verts.layers.float.new('edge')
        for v in bm.verts:
            d=(v.co-c)/far; v[lay]=min(1,d.length**3*(1.0+.5*noise.noise(V((d.x*2+sd,d.y*2,1))))); v.co.z=v.co.z*.6+far*(.42*d.length**2+.10*noise.noise(V((d.x*1.6+sd,d.y*1.6,0)))+.035*noise.noise(V((d.x*7+sd,d.y*2,5))))
        bm.to_mesh(me); bm.free(); me.materials.clear(); me.materials.append(m)
        for q in me.polygons: q.use_smooth=True
rot_petals()
for i,(x,y,z) in enumerate(((-.135,3.262,.760),(-.33,3.285,.759),(-.29,3.262,.762),(.115,3.33,.772))): petal(i+3,(x,y,z),(RD.uniform(-.25,.25),RD.uniform(-.25,.25),RD.uniform(0,6.28)),1.05)

gr=M_('STEM_16_03',(.045,.075,.022),.55); nt=gr.node_tree; p=nt.nodes['Principled BSDF']; n_=nt.nodes.new('ShaderNodeTexNoise'); n_.inputs['Scale'].default_value=60; n_.inputs['Detail'].default_value=6; tc=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'],n_.inputs['Vector']); cr=nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(n_.outputs[0],cr.inputs[0]); cr.color_ramp.elements[0].position=.35; cr.color_ramp.elements[0].color=(.030,.055,.014,1); cr.color_ramp.elements[1].position=.68; cr.color_ramp.elements[1].color=(.11,.065,.028,1); nt.links.new(cr.outputs[0],p.inputs['Base Color'])
th=M_('THORN_16_03',(.16,.055,.030),.4); torn=M_('TORN_16_03',(.42,.40,.24),.8)
def stem(b,dirn,L,seed):
    r=random.Random(seed); P=[]; p0=V(b); d=V(dirn).normalized(); n=26
    for i in range(n): P.append((p0.copy(),d.copy())); d=(d+V((r.uniform(-.10,.10),r.uniform(-.10,.10),-.012+r.uniform(-.05,.05)))*(2.2 if i%6==5 else .55)).normalized(); p0+=d*L/n
    vs=[];fs=[];se=10
    for i,(c,dd) in enumerate(P):
        q=dd.to_track_quat('Z','Y'); rad=.0046*(1-.30*i/n)*(1.35 if i%6==5 else 1)
        for j in range(se): t=j/se*6.2832; vs.append(c+q@V((rad*math.cos(t),rad*math.sin(t),0)))
    fs=[(i*se+j,i*se+(j+1)%se,(i+1)*se+(j+1)%se,(i+1)*se+j) for i in range(n-1) for j in range(se)]; add('STEM_16_03',vs,fs,gr)
    vs=[];fs=[]
    for k in range(int(L*55)):
        i=r.randint(2,n-3); c,dd=P[i]; o_=(dd.orthogonal().normalized()); o_.rotate(Matrix.Rotation(r.uniform(0,6.28),3,dd)); h=r.uniform(.0060,.0105); w=h*.42; sd=dd.cross(o_); b0=len(vs); c=c+dd*r.uniform(-.004,.004)
        for a in range(6): t=a/6*6.2832; vs.append(c+o_*.0034+dd*w*1.5*math.cos(t)+sd*w*.55*math.sin(t))
        vs.append(c+o_*(.0034+h)-dd*h*.55); fs+=[(b0+a,b0+(a+1)%6,b0+6) for a in range(6)]
    add('THORNS_16_03',vs,fs,th)
    c,dd=P[-1]; q=dd.to_track_quat('Z','Y'); vs=[];fs=[]
    for a in range(9):
        t=a/9*6.2832; b0=len(vs); rr=.0033; h=r.uniform(.004,.020); w=.0008; e=q@V((math.cos(t),math.sin(t),0)); g=q@V((-math.sin(t),math.cos(t),0)); vs+=[c+e*rr+g*w,c+e*rr-g*w,c+e*(rr*.4),c+e*rr*r.uniform(.6,2.4)+dd*h]; fs+=[(b0,b0+1,b0+3),(b0+1,b0+2,b0+3),(b0+2,b0,b0+3)]
    add('TORN_16_03',vs,fs,torn)
for i in range(9):
    a=RD.uniform(-1.25,1.25); up_=RD.uniform(.22,.95); stem((RD.uniform(-.05,.11),RD.uniform(2.22,2.42),1.385+RD.uniform(0,.03)),(math.sin(a)*.8,.55*math.cos(a)+.12,up_),RD.uniform(.17,.33),i*7+3)
stem((-.02,2.55,1.372),(.55,.75,.02),.24,200); stem((-.12,2.72,1.362),(-.6,.55,.0),.17,201)

crk=M_('CRACK_16_03',(.9,.95,1),.15); crk.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.10; crk.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(.8,.85,.9,1)
def crack(P,r):
    cu_=D.curves.new('CRACK','CURVE'); cu_.dimensions='3D'; cu_.bevel_depth=r; sp_=cu_.splines.new('POLY'); sp_.points.add(len(P)-1)
    for i,(q,c) in enumerate(zip(sp_.points,P)): q.co=(*c,1); q.radius=(1-i/len(P))*.85+.15
    cu_.materials.append(crk); o=D.objects.new('CRACK_16_03',cu_); S.collection.objects.link(o); o.parent=TL
Wg=W; gyf=gy-.0006
def walk(x,z,a,L_,seed,depth=0):
    r=random.Random(seed); P=[(x,gyf,z)]; n=max(4,int(L_/.006))
    for i in range(n):
        a+=r.gauss(0,.055)+(r.uniform(-.35,.35) if r.random()<.07 else 0); x+=math.cos(a)*L_/n; z+=math.sin(a)*L_/n
        if abs(x-gx)>Wg/2-.001 or not gz0+.001<z<gz1-.001: break
        P.append((x,gyf,z))
        if depth<2 and r.random()<.09: walk(x,z,a+r.choice((-1,1))*r.uniform(.35,.8),L_*r.uniform(.25,.5),seed*3+i,depth+1)
    if len(P)>2: crack(P,.00022 if depth==0 else .00014)
c0=(gx+Wg/2-.012,gz0+.030)
for i,(a,l) in enumerate(((2.35,.20),(1.75,.13),(2.95,.12),(3.9,.05),(1.15,.05),(-.9,.035))): walk(c0[0],c0[1],a,l,31+i)
caps('GLASSDROPS',[(V((gx+RD.uniform(-.49,.49)*Wg,gyf,RD.uniform(gz0+.003,gz1-.02))),V((0,-1,0)),r,r*.45,RD.uniform(1,1.35)) for r in [RD.choice((.0006,.0009,.0013,.0019,.0027)) for _ in range(75)]],WAT,TL)
fp=D.materials.new('FINGER_16_03'); fp.use_nodes=True; nt=fp.node_tree; N2=nt.nodes; N2.clear(); L2=nt.links.new; a_=N2.new('ShaderNodeOutputMaterial'); mx_=N2.new('ShaderNodeMixShader'); t_=N2.new('ShaderNodeBsdfTransparent'); d_=N2.new('ShaderNodeBsdfGlossy'); d_.inputs['Roughness'].default_value=.42; d_.inputs[0].default_value=(.75,.72,.68,1); tc=N2.new('ShaderNodeTexCoord')
wv_=N2.new('ShaderNodeTexWave'); wv_.wave_type='RINGS'; wv_.inputs['Scale'].default_value=2.6; wv_.inputs['Distortion'].default_value=3.2; wv_.inputs['Detail'].default_value=1; L2(tc.outputs['UV'],wv_.inputs['Vector']); gd=N2.new('ShaderNodeVectorMath'); gd.operation='DISTANCE'; gd.inputs[1].default_value=(.5,.5,0); L2(tc.outputs['UV'],gd.inputs[0]); mr_=N2.new('ShaderNodeMapRange'); mr_.interpolation_type='SMOOTHSTEP'; mr_.inputs[1].default_value=.5; mr_.inputs[2].default_value=.30; mr_.inputs[4].default_value=.34; L2(gd.outputs['Value'],mr_.inputs[0]); mu_=N2.new('ShaderNodeMath'); mu_.operation='MULTIPLY'; L2(mr_.outputs[0],mu_.inputs[0]); L2(wv_.outputs['Fac'],mu_.inputs[1]); L2(mu_.outputs[0],mx_.inputs[0]); L2(t_.outputs[0],mx_.inputs[1]); L2(d_.outputs[0],mx_.inputs[2]); L2(mx_.outputs[0],a_.inputs[0])
for x,z,w_,h_,ro in((-.075,.150,.013,.019,.35),(-.083,.128,.013,.020,.45),(-.084,.105,.013,.019,.55),(-.079,.084,.011,.016,.7),(-.030,.052,.017,.022,-.5),(.06,.21,.013,.018,-.2)):
    c,s_=math.cos(ro),math.sin(ro); vs=[(gx+x+(a*w_*c-b*h_*s_)/1.0,gyf-.0002,gz0+z+(a*w_*s_+b*h_*c)) for a,b in((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))]; o=add('FINGER_16_03',vs,[(0,1,2,3)],fp,TL,False); uv=o.data.uv_layers.new()
    for l,q in zip(uv.data,((0,0),(1,0),(1,1),(0,1))): l.uv=q

sc_m=M_('SCALE_16_03',(.62,.66,.66),.18,Coat_Weight=1.0,Transmission_Weight=.25); it1=[];it2=[]; sv=[];sf=[]
S.frame_set(20); bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); GI=gl.matrix_world.inverted()
for k in range(420):
    x,y=RD.uniform(-1.62,-1.20),RD.uniform(5.76,6.18); h=down(x,y)
    if not h: continue
    p_,n_v,_o=h; onglove=_o.name.startswith('GLOVE_LIMP')
    if p_.z>.80 or n_v.z<.25: continue
    if RD.random()<(.86 if onglove else .70): r=RD.choice((.0008,.0012,.0018,.0026)); it=(it1 if onglove else it2); it.append((p_,n_v,r,r*.42,1))
    else:
        r=RD.uniform(.0025,.0048); q=(n_v+V((RD.uniform(-.3,.3),RD.uniform(-.3,.3),0))).normalized().to_track_quat('Z','Y'); b=len(sv); a=RD.uniform(0,6.28); sv.append(p_+n_v*.0011)
        for i in range(12): t=a+i/12*6.2832; sv.append(p_+n_v*.0005+q@V((r*math.cos(t),r*.86*math.sin(t),.0004*math.sin(3*t))))
        sf+=[(b,b+1+i,b+1+(i+1)%12) for i in range(12)]
S.frame_set(1); bpy.context.view_layer.update()
o=caps('GLOVEDROPS',it1,WAT); o.parent=gl; o.matrix_parent_inverse=GI
caps('TABLEDROPS',it2,WAT); add('SCALES_16_03',sv,sf,sc_m)
for i,(x,y,a,b) in enumerate(((-1.33,6.10,.09,.035),(-1.56,5.86,.05,.07),(-1.12,5.92,.05,.03))): puddle('TPUD_16_03',x,y,.6705,a,b,.0011,i+20)

