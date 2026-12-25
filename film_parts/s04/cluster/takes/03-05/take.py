"""render script"""
import bpy,math,os,sys,random
from mathutils import Vector,Matrix,noise
HERE=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.join(HERE,'..','..','lib'),HERE]
import s03,path,road,bridge_fx as BFX
import text3d as T
D=bpy.data;N=420;S=s03.scene(N);R=random.Random(305);link=S.collection.objects.link
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(min(1,max(0,(x-a)/(b-a))));FR=list(range(-2,N+4));A=path.at;ZR=lambda x:.119-.0071*abs(x)
def bake(o,pa,frames,vals,index=None,kind='LINEAR'):
    """render script"""
    idx=[index] if index is not None else range(len(vals[0]));get=(lambda v,i:v) if index is not None else(lambda v,i:v[i]);single=index==-1
    if single:setattr(o,pa,vals[0]);o.keyframe_insert(pa,frame=frames[0])
    else:
        for i in idx:getattr(o,pa)[i]=get(vals[0],i);o.keyframe_insert(pa,index=i,frame=frames[0])
    en=bpy.types.Keyframe.bl_rna.properties['interpolation'].enum_items[kind].value
    for f in s03.curves(o):
        if f.data_path==pa and(single or f.array_index in idx):
            k=f.keyframe_points;k.add(len(frames)-len(k));k.foreach_set('co',[x for t,v in zip(frames,vals) for x in(t,get(v,f.array_index))]);k.foreach_set('interpolation',[en]*len(frames));f.update()

def old_hearse():
    """render script"""
    s03.hang_cabin(spec='屏幕仪表:.8,后厢垫光:.8');H=D.objects['HEARSE_ROOT'];H.animation_data_clear();H.rotation_mode='XYZ'
    bake(H,'location',FR,[(A(f).x,A(f).y,ZR(A(f).x)) for f in FR]);bake(H,'rotation_euler',FR,[(0,0,A(f).yaw) for f in FR])
    R1=next(o for o in H.children if o.type=='EMPTY' and o.name.startswith('HEARSE_ROOT'));PV=.42
    B=D.objects.new('车身摆',None);link(B);B.parent=R1;bake(B,'rotation_euler',FR,[(A(f).pitch,A(f).roll,0) for f in FR])
    bake(B,'location',FR,[(0,0,PV+.012*noise.noise((f*.45,3,1))+.006*noise.noise((f*1.3,8,1))) for f in FR])
    for o in list(R1.children)+[c for c in H.children if c!=R1]:
        if o!=B and not o.name.startswith('WHEEL') and o.name in S.objects and not o.hide_render:m=o.matrix_parent_inverse.copy();o.parent=B;o.matrix_parent_inverse=Matrix.Translation((0,0,-PV))@m
    for o in R1.children:
        if o.name.startswith('WHEEL'):o.animation_data_clear();o.rotation_mode='XYZ';fr=o.name.startswith('WHEEL_F');bake(o,'rotation_euler',FR,[(A(f).spin,0,A(f).steer if fr else 0) for f in FR])
    tail=D.materials['H_tail'].node_tree.nodes['Principled BSDF'].inputs;tail['Emission Color'].default_value=(1,.02,.008,1);es=tail['Emission Strength']
    for f in FR:es.default_value=1.6+15*A(f).brake;es.keyframe_insert('default_value',frame=f)
    for n in('H_gloss','H_plastic'):
        m=D.materials.get(n);q=next((x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'),None) if m else None
        if q:
            c=q.inputs['Base Color']
            for l in list(c.links):m.node_tree.links.remove(l)
            c.default_value=(.003,.003,.0035,1)
    for o in s03.objs('CABIN'):
        if not o.hide_render and o.type in('MESH','CURVE','FONT') and not o.name.startswith(('BODY','DOOR','WHEEL','前门玻璃','外后视镜')):
            for f,h in((1,False),(150,True)):o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
            s03.interp(o,'CONSTANT')
    return H,B,PV
HERO=os.path.join(HERE,'..','..','hero','hearse.blend')
def hearse():
    """render script"""
    if not os.path.exists(HERO):print('没有新外壳，用旧车');return old_hearse()
    H=D.objects['HEARSE_ROOT'];H.animation_data_clear();H.rotation_mode='XYZ';PV=.42
    for o in H.children_recursive:o.hide_render=o.hide_viewport=True
    bake(H,'location',FR,[(A(f).x,A(f).y,ZR(A(f).x)) for f in FR]);bake(H,'rotation_euler',FR,[(0,0,A(f).yaw) for f in FR])
    B=D.objects.new('车身摆',None);link(B);B.parent=H;bake(B,'rotation_euler',FR,[(A(f).pitch,A(f).roll,0) for f in FR])
    bake(B,'location',FR,[(0,0,PV+.012*noise.noise((f*.45,3,1))+.006*noise.noise((f*1.3,8,1))) for f in FR])
    M=Matrix.Translation((0,.675,0))@Matrix.Rotation(math.pi,4,'Z')
    with D.libraries.load(HERO,link=False) as(a,b):b.collections=['HERO_hearse','HERO_hearse_LOD']
    for c,lod in zip(b.collections,(0,1)):
        S.collection.children.link(c);O=list(c.all_objects);g=lambda n:next(o for o in O if o.name.split('.')[0]==n+('_LOD' if lod else ''))
        r=g('HEARSE_ROOT');y=g('HEARSE_BODY');r.parent=H;r.matrix_parent_inverse.identity();r.matrix_basis=M
        m=M@y.matrix_parent_inverse;y.parent=B;y.matrix_parent_inverse=Matrix.Translation((0,0,-PV))@m
        for w in('FL','FR','RL','RR'):
            o=g('WHEEL_'+w);o.rotation_mode='XYZ';bake(o,'rotation_euler',FR,[-A(f).spin for f in FR],0)
            if w[0]=='F':o=g('STEER_'+w);o.rotation_mode='XYZ';bake(o,'rotation_euler',FR,[A(f).steer*.88 for f in FR],2)
        for k,v in dict(head=.6,drl=.4,plate=.5,tail=.45,salt=.10,wet=.5,dust=.06,tint=.12).items():
            if k in r:r[k]=v
        if 'brake' in r:
            for f in FR:r['brake']=float(A(f).brake);r.keyframe_insert('["brake"]',frame=f)
        c.hide_render=c.hide_viewport=False
        for o in O:
            if o.type=='LIGHT':o.hide_render=o.hide_viewport=True;continue
            if o.type=='EMPTY' or(o.hide_render and not lod):continue
            for f,h in((1,bool(lod)),(150,not lod)):o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
            s03.interp(o,'CONSTANT')
    return H,B,PV
H,B,PV=hearse()

XZ=[(-20,(21.2,3.4)),(1,(21.2,3.4)),(60,(21.5,3.6)),(100,(25,5.8)),(140,(35.5,14.5)),(180,(54,29.5)),(230,(86,52)),(300,(135,87)),(360,(178,114)),(420,(215,135)),(450,(233,144))]
ACC=[(-20,0),(44,0),(80,.62),(120,1.),(215,1.),(265,.72),(310,.1),(345,-.30),(420,-.48)]
def flight(Y1=800.):
    ac={f:s03.spline(ACC,f)/900. for f in range(-20,N+6)};u=v=0.
    for f in range(2,N+1):v+=ac[f];u+=v
    y0=A(1).y+20.;v0=-A(1).v/30;k=(Y1-y0-v0*(N-1))/u;y,v=y0,v0;o={1:y0}
    for f in range(2,N+6):v+=k*ac[f];y+=v;o[f]=y
    for f in range(0,-21,-1):o[f]=y0+v0*(f-1)
    print('推力 %.2fg'%(k/9.81));return o
YY=flight();P=[(f,(*(lambda q:(q[0],YY[f],q[1]))(s03.spline(XZ,f)),)) for f in range(-20,N+6,2)]
LZ=lambda f:math.exp(s03.spline([(1,math.log(100)),(110,math.log(100)),(170,math.log(88)),(240,math.log(62)),(310,math.log(41)),(370,math.log(30)),(420,math.log(26))],f))
def track(f):
    k=range(-13,8);return sum((Vector((A(f+i).x,A(f+i).y,1.05)) for i in k),Vector())/len(k)
SX=[(1,.50),(150,.50),(215,.46),(290,.38),(360,.33),(420,.31)];SY=[(1,.47),(150,.47),(230,.46),(330,.49),(420,.50)]
def aim(f):
    p=s03.spline(P,f);d=track(f)+Vector((0,-1.2,.1))-p;az=math.atan2(d.x,-d.y);el=math.atan2(d.z,math.hypot(d.x,d.y));z=LZ(f)
    az-=math.atan((.5-s03.spline(SX,f))*36/z);el+=math.atan((.5-s03.spline(SY,f))*20.25/z);r=d.length;return p+Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)))*r
L=[(f,tuple(aim(f))) for f in range(-14,N+5,3)];Z=[(f,LZ(f)) for f in range(1,N+3,6)]
F=[(f,(track(f)-s03.spline(P,f)).length) for f in range(1,N+2,8)]
cam=s03.camera('CAM_0305',N,P,L,Z,focus=F,fstop=[(1,1.6),(60,1.6),(110,2.8),(200,2.8),(260,4)],roll=[(1,-.8),(60,1.),(120,-1.4),(190,-2.8),(270,1.2),(340,.6),(420,0)],hand=2.,seed=5)

def lampmat(name,soft=False):
    m=D.materials.new(name);m.use_nodes=True;m.node_tree.nodes.clear();q=BFX.G(m.node_tree);oi=q.t.nodes.new('ShaderNodeObjectInfo');r=q.v('LENGTH',q.n('ShaderNodeTexCoord','Object'));e_=q.m('MAXIMUM',q.m('SUBTRACT',1.,r),0.)
    s=q.m('MULTIPLY',q.m('POWER',e_,3.2),.10) if soft else q.m('MULTIPLY',q.m('EXPONENT',q.m('MULTIPLY',q.m('MULTIPLY',r,r),-4.6)),q.mr(r,.7,1.,1.,0.))
    a=q.n('ShaderNodeAddShader',i0=q.n('ShaderNodeEmission',Color=oi.outputs['Color'],Strength=q.m('MULTIPLY',s,oi.outputs['Alpha'])),i1=q.n('ShaderNodeBsdfTransparent'));q.t.links.new(a,q.t.nodes.new('ShaderNodeOutputMaterial').inputs[0]);m.cycles.emission_sampling='NONE';return m
def lampmesh(n,soft):
    m=D.meshes.new(n);m.from_pydata([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[],[(0,1,2,3)]);m.materials.append(lampmat(n,soft));return m
cm=lampmesh('车灯面',False);sm_=lampmesh('红光余晕',True);PX=lambda f:36/(LZ(min(N,max(1,f)))*960)
CP={f:s03.spline(P,f) for f in range(-2,N+4)}
def card(par,loc,col,r0,npx,gain,where,step=5,back=True,me=None):
    """render script"""
    o=D.objects.new('灯面',me or cm);link(o);o.parent=par;o.location=loc;c=o.constraints.new('COPY_ROTATION');c.target=cam;o.color=(*col,1)
    for a in('visible_shadow','visible_diffuse','visible_glossy','visible_volume_scatter'):setattr(o,a,False)
    fr=list(range(0,N+2,step))+[N+3];sc=[];gl=[]
    for f in fr:
        v=CP[f]-where(f);d=v.length;s=v.y if back else -v.y;sc.append((max(r0,(npx(f) if callable(npx) else npx)*PX(f)*d),)*3);gl.append(gain(f)*ss(.0,.35,s/d)*ss(20,90,d))
    bake(o,'scale',fr,sc);bake(o,'color',fr,gl,index=3);return o
hp=lambda f:Vector((A(f).x,A(f).y,1.))
late=lambda f:ss(200,340,f)
fb=lambda f:(3.+15*A(f).brake)*(1+2.2*late(f))
for sx in(-.70,.70):card(B,(sx,3.75,1.25-PV),(1,.02,.006),.13,lambda f:1.3+.9*late(f),fb,hp,1)
card(B,(0,3.80,1.55-PV),(1,.02,.006),.09,lambda f:1.1+3.3*late(f),lambda f:14*A(f).brake*(1+2.2*late(f))+7.*late(f),hp,1)
card(B,(0,3.90,1.3-PV),(1,.02,.006),.1,lambda f:2+20*late(f),lambda f:late(f)*(.8+3.2*A(f).brake),hp,1,me=sm_)
def light(name,kind,par,loc,rot,col,energy,**k):
    d=D.lights.new(name,kind);d.color=col
    for a,v in k.items():setattr(d,a,v)
    o=D.objects.new(name,d);link(o);o.parent=par;o.location=loc;o.rotation_euler=rot;o.visible_camera=False
    if callable(energy):bake(d,'energy',FR,[energy(f) for f in FR],index=-1)
    else:d.energy=energy
    return o
for sx in(-1,1):
    light('帘光','AREA',B,(sx*.70,2.0,1.74-PV),(0,0,0),(1,.62,.36),lambda f:5.*(1-ss(130,170,f)),shape='RECTANGLE',size=.04,size_y=1.7,spread=math.radians(120))
far=lambda f:1+9*ss(120,330,f)
light('刹车红','AREA',B,(0,3.74,1.2-PV),(math.radians(62),0,0),(1,.03,.01),lambda f:(5+170*A(f).brake)*far(f),shape='RECTANGLE',size=1.5,size_y=.25,spread=math.radians(150))

def redstreak():
    m=D.materials.new('红影');m.use_nodes=True;m.node_tree.nodes.clear();g=BFX.G(m.node_tree);k=g.xyz(g.n('ShaderNodeTexCoord','Object'));oi=g.t.nodes.new('ShaderNodeObjectInfo');q=g.xyz(g.n('ShaderNodeNewGeometry','Position'))
    ed=g.m('POWER',g.m('MAXIMUM',g.m('SUBTRACT',1.,g.m('ABSOLUTE',k[0])),0.),1.6);al=g.m('MULTIPLY',g.mr(k[1],0,.04),g.m('POWER',g.m('MAXIMUM',g.m('SUBTRACT',1.,k[1]),0.),1.5));nz=g.n('ShaderNodeTexNoise',Vector=g.comb(g.m('MULTIPLY',q[0],1.4),g.m('MULTIPLY',q[1],.35),0.),Scale=1.,Detail=3.)
    e=g.n('ShaderNodeEmission',Color=(1,.02,.006,1),Strength=g.m('MULTIPLY',g.m('MULTIPLY',ed,al),g.m('MULTIPLY',g.mr(nz,.32,.62,.25,1.),oi.outputs['Alpha'])));a=g.n('ShaderNodeAddShader',i0=e,i1=g.n('ShaderNodeBsdfTransparent'));g.t.links.new(a,g.t.nodes.new('ShaderNodeOutputMaterial').inputs[0]);m.cycles.emission_sampling='NONE'
    me=D.meshes.new('红影');me.from_pydata([(-1,0,0),(1,0,0),(1,1,0),(-1,1,0)],[],[(0,1,2,3)]);me.materials.append(m);o=D.objects.new('红影',me);link(o)
    for a_ in('visible_shadow','visible_diffuse','visible_glossy'):setattr(o,a_,False)
    lc,ro,sc,al=[],[],[],[]
    for f in FR:
        s=A(f);d=CP[f]-Vector((s.x,s.y,0));u=ss(110,330,f);lc.append((s.x-3.75*math.sin(s.yaw),s.y+3.75*math.cos(s.yaw),.155));ro.append((0,0,math.atan2(-d.x,d.y)));sc.append((1.1+1.5*u,10+75*u,1));al.append((.10+.9*s.brake)*(.25+5.5*u)*ss(60,150,f))
    bake(o,'location',FR,lc);bake(o,'rotation_euler',FR,ro);bake(o,'scale',FR,sc);bake(o,'color',FR,al,index=3)
redstreak()
for sx in(-.72,.72):light('灵车大灯','SPOT',B,(sx,-2.42,.8-PV),(math.radians(86),0,math.pi+sx*.03),(1,.9,.74),lambda f:1500*(1+2.2*ss(150,330,f)),spot_size=math.radians(58),spot_blend=.75,shadow_soft_size=.08)

def dup(src,name):
    e=D.objects.new(name,None);link(e)
    for c in D.objects[src].children:
        if c.type=='MESH':q=c.copy();link(q);q.parent=e
    return e
RED=(1,.03,.012);WHT=(1,.86,.66);AMB=(1,.33,.02)
half={'前车1':(2.55,.8),'前车2':(2.7,.8),'前车3':(2.55,.8),'后车1':(3.75,.9)}
def drive(e,src,x,y0,v,brk=None,lights=True,xf=None):
    y=[y0+v(0)*3/30.];
    for f in FR[1:]:y.append(y[-1]-v(f)/30.)
    ys=dict(zip(FR,y));e.animation_data_clear();e.rotation_euler=(0,0,0);X=xf or(lambda f:x+.10*noise.noise((f*.012,x,y0)))
    bake(e,'location',FR,[(X(f),ys[f],ZR(X(f))) for f in FR]);bake(e,'rotation_euler',FR,[math.atan2(X(f+1)-X(f-1),2*max(1.,v(f))/30.) for f in FR],index=2)
    hl,hw=half[src];w=lambda f:Vector((X(f),ys[f],1));b=brk or(lambda f:0)
    for sx in(-hw,hw):card(e,(sx,hl+.1,.85),RED,.08,1.0,lambda f:(.7+2.*b(f))*(1-.35*late(f)),w);card(e,(sx,-hl-.1,.75),WHT,.09,1.1,lambda f:3.-1.*late(f),w,back=False)
    return ys
ND=lambda f:20.2-9.*ss(24,110,f)-7.*ss(110,210,f)
NX=lambda f:-9.75-1.35*ss(16,46,f)
for m in {s_.material for o in [D.objects['前车2']]+list(D.objects['前车2'].children_recursive) for s_ in o.material_slots if s_.material}:
    for x in m.node_tree.nodes:
        if x.type=='HUE_SAT':x.inputs['Saturation'].default_value*=.8;x.inputs['Value'].default_value*=.28
        if x.type=='BSDF_PRINCIPLED':x.inputs['Emission Strength'].default_value*=.2
nb=D.objects['前车2'];ny=drive(nb,'前车2',-9.3,70.,ND,lambda f:ss(22,27,f)*(1-ss(108,120,f)),xf=NX)
hz=lambda f:(1. if f>44 and (f-44)%22<11 else 0.)
for sx in(-.85,.85):
    for yy in(-2.7,2.7):
        card(nb,(sx,yy*1.03,.85),AMB,.08,1.2,lambda f:(7-4.5*late(f))*hz(f),lambda f:Vector((NX(f),ny[f],1)),1,back=yy>0);light('双闪','POINT',nb,(sx*1.12,yy*1.05,.85),(0,0,0),AMB,lambda f:55*hz(f),shadow_soft_size=.06)

drive(D.objects['前车1'],'前车1',-2.5,-16,lambda f:25.5);drive(D.objects['前车3'],'前车3',-5.8,-48,lambda f:24.8)
slow=lambda f:20.2-12.5*ss(30,150,f)+3.*ss(330,420,f);bk=lambda f:ss(28,36,f)*(1-ss(112,126,f))
drive(D.objects['后车1'],'后车1',-9.3,152,slow,bk)
src=['前车3','前车1','前车2','前车1','前车3','后车1','前车2'];i=0
for y,x in((118,-2.5),(139,-5.8),(184,-2.5),(203,-9.3),(236,-5.8),(268,-2.5),(290,-9.3),(331,-5.8),(362,-2.5),(398,-9.3),(436,-5.8),(470,-9.3),(512,-2.5),(560,-5.8),(604,-9.3),(655,-2.5),(-66,-9.3),(-112,-2.5),(-150,-5.8),(-215,-9.3),(-262,-2.5),(-330,-5.8),(-396,-9.3),(-455,-2.5),(-530,-5.8),(-600,-9.3)):
    k=src[i%7];i+=1;lag=max(0,(y-118)*.16);drive(dup(k,f'同向{i}'),k,x,y,(lambda f,l=lag:slow(f-l)) if y>0 else(lambda f,q=24.8+(i%4)*.3:q),(lambda f,l=lag:bk(f-l)) if y>0 else None)
for i in range(16):
    e=D.objects.get(f'对向{i}')
    if not e:continue
    c={x.array_index:x for x in s03.curves(e) if x.data_path=='location'}
    for k in c[2].keyframe_points:k.co.y=ZR(c[0].evaluate(1))
    w=lambda f,c=c:Vector((c[0].evaluate(f),c[1].evaluate(f),1))
    if i==6 or any(abs(c[1].evaluate(f)-A(f).y)<135 for f in range(300,N+1,6)):
        for o in [e]+list(e.children_recursive):o.hide_render=o.hide_viewport=True
        continue
    for sx in(-.8,.8):card(e,(sx,2.75,.75),WHT,.09,1.1,lambda f:3.-1.*late(f),w);card(e,(sx,-2.75,.85),RED,.08,1.0,lambda f:.7,w,back=False)

def ruts(name,ay,lead):
    v=[];fc=[]
    for sx in(-.8,.8):
        b=len(v);F2=[f*.5 for f in range(-60,2*N+20)]
        for f in F2:
            s=A(f);c,q=math.cos(s.yaw),math.sin(s.yaw);n_=.012*noise.noise((f*.9,sx*7,ay))
            for w in(sx-.15+n_,sx+.15+n_):v.append((s.x+c*w-q*ay,s.y+q*w+c*ay,ZR(s.x+c*w-q*ay)+.011+.002*(ay>0)))
        fc+=[(b+2*i,b+2*i+1,b+2*i+3,b+2*i+2) for i in range(len(F2)-1)]
    m=D.meshes.new(name);m.from_pydata(v,[],fc);m.attributes.new('横','FLOAT','POINT').data.foreach_set('value',[(-1.,1.)[i%2] for i in range(len(v))]);o=D.objects.new(name,m);link(o);o.visible_shadow=False;mt=D.materials.new(name);mt.use_nodes=True;mt.node_tree.nodes.clear();g=BFX.G(mt.node_tree)
    ps=g.n('ShaderNodeNewGeometry','Position');y=g.xyz(ps)[1];h=g.value('车到哪了',[(f,A(f).y+ay) for f in range(0,N+2)]);BFX._linear(mt.node_tree)
    xs=g.xyz(ps)[0];u=g.m('ABSOLUTE',g.n('ShaderNodeAttribute','Factor',_set={'attribute_name':'横'}));nz=g.m('SUBTRACT',BFX._noise(g,ps,12.,3.),.5)
    ed=g.mr(g.m('ADD',u,g.m('MULTIPLY',nz,.7)),.55,.95,1.,0.);br=g.mr(BFX._noise(g,g.comb(g.m('MULTIPLY',xs,.5),g.m('MULTIPLY',y,.12),0.),1.,3.),.36,.56,.45,1.);al=g.m('MULTIPLY',g.m('MULTIPLY',g.m('GREATER_THAN',y,h),ed),br)
    b=g.n('ShaderNodeBsdfPrincipled',Base_Color=(.008,.008,.009,1),Roughness=.2);mx=g.n('ShaderNodeMixShader',i0=al,i1=g.n('ShaderNodeBsdfTransparent'),i2=b);g.t.links.new(mx,g.t.nodes.new('ShaderNodeOutputMaterial').inputs[0]);m.materials.append(mt)
ruts('车辙前',-1.425,0);ruts('车辙后',2.275,0)

r=random.Random(9);v=[];fc=[]
for i in range(26):
    c=Vector((r.gauss(0,.11),r.gauss(0,.16),r.gauss(0,.10)));s=.003+.010*r.random()**3;b=len(v);v+=[c+Vector(q)*s for q in((1,0,-.7),(-1,0,-.7),(0,1,.7),(0,-1,.7))];fc+=[(b,b+1,b+2),(b,b+3,b+1),(b,b+2,b+3),(b+1,b+3,b+2)]
wm=D.meshes.new('泥水点');wm.from_pydata(v,[],fc);wt=D.materials.new('泥水');wt.use_nodes=True;q=wt.node_tree.nodes['Principled BSDF'].inputs;q['Base Color'].default_value=(.42,.42,.43,1);q['Roughness'].default_value=.18;wm.materials.append(wt)
def mistmat():
    m=D.materials.new('水雾');m.use_nodes=True;m.node_tree.nodes.clear();g=BFX.G(m.node_tree);tc=g.n('ShaderNodeTexCoord','Object');oi=g.t.nodes.new('ShaderNodeObjectInfo');nz=g.n('ShaderNodeTexNoise',_set={'noise_dimensions':'4D'},Vector=tc,W=g.m('MULTIPLY',oi.outputs['Random'],50.),Scale=1.7,Detail=5.)
    a=g.m('MULTIPLY',g.m('POWER',g.m('MAXIMUM',g.m('SUBTRACT',1.,g.v('LENGTH',tc)),0.),1.3),g.mr(nz,.34,.72));a=g.m('MULTIPLY',a,oi.outputs['Alpha'])
    d=g.n('ShaderNodeMixShader',i0=.6,i1=g.n('ShaderNodeBsdfDiffuse',Color=(.8,.82,.85,1)),i2=g.n('ShaderNodeBsdfTranslucent',Color=(.8,.82,.85,1)));x=g.n('ShaderNodeMixShader',i0=a,i1=g.n('ShaderNodeBsdfTransparent'),i2=d);g.t.links.new(x,g.t.nodes.new('ShaderNodeOutputMaterial').inputs[0]);return m
mm=D.meshes.new('水雾片');mm.from_pydata([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[],[(0,1,2,3)]);mm.materials.append(mistmat())
WH=[(.835,-1.36),(-.835,-1.36),(.835,2.843),(-.835,2.843)];cnt=[0,0];f=-6.
while f<200:
    s=A(f);skid=min(1.6,abs(s.ay)/5.5+.9*s.brake);f+=.34/(.35+skid)
    k=R.randrange(4);wx,wy=WH[k];c,q=math.cos(s.yaw),math.sin(s.yaw);p0=Vector((s.x+c*wx-q*wy,s.y+q*wx+c*wy,.18));side=1 if wx>0 else -1
    out=side*R.uniform(.4,1.8)-math.copysign(1,s.ay)*skid*R.uniform(.4,2.6);vel=Vector((out,-s.v*R.uniform(.30,.62),R.uniform(.7,1.6)+1.5*skid*R.random()));t1=2*vel.z/9.8+.03;n=max(3,int(t1*30/2)+1)
    fr=[f+t1*30*i/n for i in range(n+1)];o=D.objects.new('泥水',wm);link(o);o.visible_shadow=False;o.rotation_euler=(R.uniform(0,6),R.uniform(0,6),R.uniform(0,6));bake(o,'location',fr,[p0+vel*((x-f)/30)+Vector((0,0,-4.9*((x-f)/30)**2)) for x in fr]);z=.35+.5*skid;bake(o,'scale',fr,[(z*(1+3.2*i/n),)*3 for i in range(n+1)]);s03.tin(o,math.ceil(f),int(fr[-1]));cnt[0]+=1
    if R.random()<.42+.3*skid and wy>0:
        life=R.uniform(16,30);fr=[f+life*i/6 for i in range(7)];o=D.objects.new('水雾',mm);link(o);o.visible_shadow=False;x=o.constraints.new('COPY_ROTATION');x.target=cam;v0=Vector((out*.5+.8,-s.v*.42,.75))
        bake(o,'location',fr,[p0+Vector((0,.3,.12))+v0*(.45*(1-math.exp(-(g-f)/13.5))) for g in fr]);bake(o,'scale',fr,[(.22+.95*(i/6)**.7*(.6+.5*skid),)*3 for i in range(7)]);am=min(.8,.24+.42*skid);bake(o,'color',fr,[am*min(1,i/1.2)*(1-i/6)**1.2 for i in range(7)],index=3);s03.tin(o,math.ceil(f),int(fr[-1]));cnt[1]+=1
print('泥水',*cnt)

import numpy as np
import numpy as np
BFX.all(cam,N,'sea');road.road();S.cycles.max_bounces=5

for o in D.objects:
    if o.name=='BFX_雪近':o.hide_render=o.hide_viewport=True
    if o.name=='BFX_雪中':
        for f,h in((0,False),(215,True)):o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
        s03.interp(o,'CONSTANT')

for o in D.objects:
    if o.name.startswith('BFX_晕') and o.type=='MESH':
        co=np.empty(len(o.data.vertices)*3,np.float32);o.data.vertices.foreach_get('co',co);co=co.reshape(-1,3);fa=(np.abs(co[:,0])>900)|(np.abs(co[:,1])>2200)
        for n,k,kf in(('c',(.6,.6,.6),(1.9,1.9,1.9)),('r',(.07,.42,1.),(.3,.33,1.))):
            at=o.data.attributes[n].data;q_=np.empty(len(at)*3,np.float32);at.foreach_get('vector',q_);at.foreach_set('vector',(q_.reshape(-1,3)*np.where(fa[:,None],np.array(kf,np.float32),np.array(k,np.float32))).ravel())
        m=o.data.materials[0];m.node_tree.nodes.clear();q=BFX.G(m.node_tree);r_=q.v('LENGTH',q.n('ShaderNodeAttribute','Vector',_set={'attribute_name':'k'}));s_=q.m('MULTIPLY',q.m('EXPONENT',q.m('MULTIPLY',q.m('MULTIPLY',r_,r_),-4.6)),q.mr(r_,.7,1.,1.,0.));s_=q.m('MULTIPLY',s_,q.m('EXPONENT',q.m('MULTIPLY',q.n('ShaderNodeCameraData','View Distance'),-BFX.FOG['dens'])))
        a_=q.n('ShaderNodeAddShader',i0=q.n('ShaderNodeEmission',Color=q.n('ShaderNodeAttribute','Color',_set={'attribute_name':'c'}),Strength=s_),i1=q.n('ShaderNodeBsdfTransparent'));q.t.links.new(a_,q.t.nodes.new('ShaderNodeOutputMaterial').inputs[0]);m.cycles.emission_sampling='NONE'
def tint(m,fn,spec=None):
    """render script"""
    for x in [x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED']:
        q=x.inputs['Base Color'];g=BFX.G(m.node_tree);c=q.links[0].from_socket if q.links else tuple(q.default_value)[:3];P=g.n('ShaderNodeNewGeometry','Position');k=fn(g,g.xyz(P),P)
        m.node_tree.links.new(BFX._mix(g,1.,c,g.comb(k,k,k) if not isinstance(k,float) else (k,k,k),'MULTIPLY'),q);x.inputs['Metallic'].default_value=0
        if spec is not None:x.inputs['Specular IOR Level'].default_value=spec
        yield g,x,P
for _ in tint(D.materials['吊索'],lambda g,p,P:.2,.1):pass
def dimmat(n,k):
    m=D.materials.get(n);kv=k if isinstance(k,list) else None;k=1. if kv else k
    for x in(list(m.node_tree.nodes) if m else []):
        if x.type=='EMISSION':
            q=x.inputs['Strength']
            if kv and not q.is_linked and q.default_value<=5:continue
            if kv:
                u=m.node_tree.nodes.new('ShaderNodeMath');u.operation='MULTIPLY';u.inputs[1].default_value=q.default_value
                if q.is_linked:m.node_tree.links.new(q.links[0].from_socket,u.inputs[1])
                m.node_tree.links.new(BFX.G(m.node_tree).value('压灯',kv),u.inputs[0]);m.node_tree.links.new(u.outputs[0],q);BFX._linear(m.node_tree);continue
            if q.is_linked:
                src=q.links[0].from_socket;u=m.node_tree.nodes.new('ShaderNodeMath');u.operation='MULTIPLY';u.inputs[1].default_value=k;m.node_tree.links.new(src,u.inputs[0]);m.node_tree.links.new(u.outputs[0],q)
            elif q.default_value>5:q.default_value*=k
for n,k in(('项链灯',[(1,.11),(200,.12),(330,.55)]),('桥灯头',.6),('下层灯',.5),('大灯面',.35),('尾灯',.2)):dimmat(n,k)
for c_,k in(('灯_桥路灯',.55),('灯_桥塔',.68)):
    for o in list(D.collections[c_].objects):
        if o and o.type=='LIGHT':
            o.data.energy*=k
            if c_=='灯_桥塔':
                e=o.data.energy
                for f,q in((1,1),(230,1),(380,1.55)):o.data.energy=e*q;o.data.keyframe_insert('energy',frame=f)
            if c_=='灯_桥路灯' and o.matrix_world.translation.x>0 and abs(o.matrix_world.translation.y)<330:
                e=o.data.energy
                for f,q in((1,.22),(130,.22),(290,1)):o.data.energy=e*q;o.data.keyframe_insert('energy',frame=f)
for o in D.objects:
    if o.name.startswith('BFX_倒影'):
        for m in o.data.materials:
            for x in list(m.node_tree.nodes):
                if x.type=='EMISSION' and not x.inputs['Strength'].is_linked:x.inputs['Strength'].default_value*=.22

for n in('BFX_倒影路灯','BFX_倒影引桥','BFX_倒影项链'):
    if n in D.objects:D.objects[n].hide_render=D.objects[n].hide_viewport=True
sea_=D.collections.new('不照海面')
for o in S.objects:
    if o.name.split('.')[0] in('海面','水面'):sea_.objects.link(o)
neck=D.collections.new('不照海面和主缆')
for o in S.objects:
    if o.name.split('.')[0] in('海面','水面','BFX_主缆','BFX_扶手索','主缆'):neck.objects.link(o)
for c_ in(sea_,neck):
    for x in c_.collection_objects:x.light_linking.link_state='EXCLUDE'
for o in S.objects:
    if o.type=='MESH' and any(s_.material and s_.material.name.split('.')[0]=='项链灯' for s_ in o.material_slots):o.light_linking.receiver_collection=neck
for o in S.objects:
    if(o.type=='LIGHT' and o.name.startswith(('桥灯','引桥灯')))or(o.type=='MESH' and any(s_.material and s_.material.name.split('.')[0] in('桥灯头','下层灯') for s_ in o.material_slots)):o.light_linking.receiver_collection=sea_

rim=lambda f:26+190*math.exp(-((((A(f).y-9)/30.48+.5)%1-.5)*30.48/5.5)**2)
lo=light('过灯杆','AREA',H,(-6.5,-9.5,7.5),(0,0,0),(1,.66,.34),rim,shape='RECTANGLE',size=7.,size_y=.35,spread=math.radians(70));lo.rotation_euler=(-(Vector((-6.5,-9.5,7.5))-Vector((0,.6,1.2)))).to_track_quat('-Z','Y').to_euler()

SHELL=[o for c in S.collection.children_recursive if c.name.startswith('HERO_hearse') for o in c.all_objects if o.type=='MESH']
for m in {s_.material for o in SHELL for s_ in o.material_slots if s_.material and s_.material.name.split('.')[0].replace('_LOD','')=='H_paint'}:
    for _,x,_ in tint(m,lambda g,p,P:.35):
        for n,v in(('Coat Weight',1.),('Coat Roughness',.05)):
            i=x.inputs[n]
            for l in list(i.links):m.node_tree.links.remove(l)
            i.default_value=v
only=D.collections.new('只照灵车')
for o in SHELL:only.objects.link(o)
sm=D.materials.new('路灯长影');sm.use_nodes=True;sm.node_tree.nodes.clear();g=BFX.G(sm.node_tree);st=g.value('亮',[(1,15.),(130,15.),(170,0.)]);sm.node_tree.links.new(g.n('ShaderNodeEmission',Color=(1.,.70,.40,1.),Strength=st),sm.node_tree.nodes.new('ShaderNodeOutputMaterial').inputs[0])
v=[];fc=[]
for k in range(-9,5):
    b=len(v);y=30.48*k;v+=[(5.6,y-4.2,8.6),(6.1,y-4.2,8.6),(6.1,y+4.2,8.6),(5.6,y+4.2,8.6)];fc.append((b,b+1,b+2,b+3))
me=D.meshes.new('路灯长影');me.from_pydata(v,[],fc);me.materials.append(sm);o=D.objects.new('路灯长影',me);link(o)
o.visible_camera=o.visible_diffuse=o.visible_shadow=o.visible_transmission=o.visible_volume_scatter=False;o.light_linking.receiver_collection=only
for f,h in((1,False),(170,True)):o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
s03.interp(o,'CONSTANT')

dk=D.materials.new('接地影');dk.use_nodes=True;dk.node_tree.nodes.clear();g=BFX.G(dk.node_tree);r_=g.v('LENGTH',g.n('ShaderNodeTexCoord','Object'));oi=g.t.nodes.new('ShaderNodeObjectInfo')
x=g.n('ShaderNodeMixShader',i0=g.m('MULTIPLY',g.mr(r_,.35,1.,1.,0.),oi.outputs['Alpha']),i1=g.n('ShaderNodeBsdfTransparent'),i2=g.n('ShaderNodeBsdfDiffuse',Color=(0,0,0,1)));dk.node_tree.links.new(x,g.t.nodes.new('ShaderNodeOutputMaterial').inputs[0])
me=D.meshes.new('接地影');me.from_pydata([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[],[(0,1,2,3)]);me.materials.append(dk)
for x_,y_,sx,sy,al,z_ in((0,.65,1.18,3.35,.88,.016),*[(q*.81,w,.30,.52,.99,.019) for q in(-1,1) for w in(-1.425,2.275)]):
    o=D.objects.new('接地影',me);link(o);o.parent=H;o.location=(x_,y_,z_);o.scale=(sx,sy,1);o.color=(0,0,0,al);o.visible_shadow=False
T.finish(cam)
