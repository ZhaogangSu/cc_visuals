"""render script"""
import bpy,sys,os,math,random
import numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.abspath(os.path.join(HERE,'..','..'))
sys.path[:0]=[os.path.join(ROOT,'lib'),HERE]
import s12kit as K, text3d as T, s13kit as X, dress13 as Q, sim, tea
import time as _t; _t0=_t.time(); FR=420; D=bpy.data; S=K.start(FR); X.state(spilled=True); COL=S.collection
fr=lambda t:1+t*30; Z=.735; rnd=random.Random(1303); clamp=lambda x,a=0.,b=1.:max(a,min(b,x)); sm=lambda x:(lambda q:q*q*(3-2*q))(clamp(x)); F=lambda *a:Vector(a)

W,H=.160,.215; SP=.066; N=8; P0=Vector((-.150,9.845)); PH0,PH1=134.,106.; SB=SP*7; GAP=[.071,.057,.075,.062,.069,.054,.074]; SS=[sum(GAP[:k]) for k in range(N)]
_ds=.001; _tab=[]; p=P0.copy()
for i in range(1200):
    ph=math.radians(PH0+(PH1-PH0)*clamp(i*_ds/SB)); _tab.append((p.copy(),ph)); p=p+Vector((math.cos(ph),math.sin(ph)))*_ds
def road(s,lat=0,z=0):
    """render script"""
    if s<0: ph=math.radians(PH0); q=P0+Vector((math.cos(ph),math.sin(ph)))*s
    else: q,ph=_tab[min(1199,int(s/_ds))]
    return Vector((q.x+lat*math.sin(ph),q.y-lat*math.cos(ph),Z+z)),ph
R=lambda s,lat=0,z=0:road(s,lat,z)[0]

def nodes(m): m.use_nodes=True; return m.node_tree.nodes,m.node_tree.links
def img(n,data=False):
    i=D.images.load(os.path.join(HERE,n),check_existing=True)
    if data: i.colorspace_settings.name='Non-Color'
    return i
class G:
    """render script"""
    def __init__(s,m): s.n,s.l=nodes(m)
    def N(s,t,**k):
        n=s.n.new(t)
        for a,v in k.items(): setattr(n,a,v)
        return n
    def L(s,a,b): s.l.new(a,b)
    def M(s,op,*a,clamp=False):
        n=s.N('ShaderNodeMath',operation=op); n.use_clamp=clamp
        for i,x in enumerate(a):
            if isinstance(x,(int,float)): n.inputs[i].default_value=x
            else: s.L(x,n.inputs[i])
        return n.outputs[0]
    def mix(s,f,a,b,blend='MIX'):
        n=s.N('ShaderNodeMix',data_type='RGBA',blend_type=blend)
        for i,x in((0,f),(6,a),(7,b)):
            if isinstance(x,(int,float)): n.inputs[i].default_value=x
            elif isinstance(x,tuple): n.inputs[i].default_value=(*x,1)
            else: s.L(x,n.inputs[i])
        return n.outputs[2]
    def gray(s,x): c=s.N('ShaderNodeCombineColor'); [s.L(x,c.inputs[i]) for i in range(3)]; return c.outputs[0]
    def noise(s,v,sc,det=3,ds=0,xy=None):
        if xy: mp=s.N('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(*xy,1); s.L(v,mp.inputs[0]); v=mp.outputs[0]
        n=s.N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=det; n.inputs['Distortion'].default_value=ds; s.L(v,n.inputs['Vector']); return n
def paper(k,wet=None):
    """render script"""
    m=D.materials.new(f'表格{k}_TXT'); g=G(m); b=g.n['Principled BSDF']; uv=g.N('ShaderNodeUVMap').outputs[0]; sp=g.N('ShaderNodeSeparateXYZ'); g.L(uv,sp.inputs[0]); vec=uv; w=None
    if wet:
        big,mid,fib=g.noise(uv,1,2,0,(5,7)).outputs[0],g.noise(uv,1,4,.6,(28,36)).outputs[0],g.noise(uv,1,6,2.4,(230,170)).outputs[0]
        fv=g.N('ShaderNodeValue'); fv.name='湿到哪'
        for f,v in wet: fv.outputs[0].default_value=v; fv.outputs[0].keyframe_insert('default_value',frame=f)
        d=g.M('MULTIPLY',g.M('SUBTRACT',1.,sp.outputs[0]),W); d=g.M('ADD',d,g.M('MULTIPLY',g.M('ABSOLUTE',g.M('SUBTRACT',sp.outputs[1],.79)),.09)); d=g.M('ADD',d,g.M('MULTIPLY',g.M('SUBTRACT',big,.5),.034)); d=g.M('ADD',d,g.M('MULTIPLY',g.M('SUBTRACT',mid,.5),.013)); d=g.M('ADD',d,g.M('MULTIPLY',g.M('SUBTRACT',fib,.5),.0050))
        d=g.M('SUBTRACT',fv.outputs[0],d); w=g.M('MULTIPLY',g.M('ADD',d,.0006),1/.0022,clamp=True); rim=g.M('EXPONENT',g.M('MULTIPLY',g.M('POWER',g.M('MULTIPLY',g.M('SUBTRACT',d,.0012),1/.0011),2.),-1.))
        of=g.N('ShaderNodeVectorMath',operation='SUBTRACT'); g.L(g.noise(uv,1,3,1,(420,560)).outputs['Color'],of.inputs[0]); of.inputs[1].default_value=(.5,.5,.5); sc=g.N('ShaderNodeVectorMath',operation='SCALE'); g.L(of.outputs[0],sc.inputs[0]); g.L(g.M('MULTIPLY',w,.0006),sc.inputs[3]); ad=g.N('ShaderNodeVectorMath',operation='ADD'); g.L(uv,ad.inputs[0]); g.L(sc.outputs[0],ad.inputs[1]); vec=ad.outputs[0]
    def T_(n,data=False,v=vec): t=g.N('ShaderNodeTexImage'); t.image=img(n,data); t.interpolation='Cubic'; t.extension='EXTEND'; g.L(v,t.inputs[0]); return t
    col=T_(f'form{k}.jpg').outputs[0]
    if k==8:
        mp=g.N('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(160/40,215/22,1); mp.inputs['Location'].default_value=(-92/40,-(215-58)/22,0); g.L(vec,mp.inputs[0]); a=T_('addr.jpg',v=mp.outputs[0]); s2=g.N('ShaderNodeSeparateXYZ'); g.L(mp.outputs[0],s2.inputs[0])
        e=lambda q:g.M('MULTIPLY',g.M('MULTIPLY',q,14.,clamp=True),g.M('MULTIPLY',g.M('SUBTRACT',1.,q),14.,clamp=True)); col=g.mix(PM:=g.M('MULTIPLY',e(s2.outputs[0]),e(s2.outputs[1])),col,g.mix(w,a.outputs[0],T_('addr_wet.jpg',v=mp.outputs[0]).outputs[0]) if w else a.outputs[0])
    col=g.mix(1.,col,(.80,.80,.80),'MULTIPLY'); th=T_('thick.jpg',True).outputs[0]; pulp=g.gray(g.M('ADD',.80,g.M('MULTIPLY',th,.40)) if k<8 else g.M('ADD',.93,g.M('MULTIPLY',th,.14)))
    if w: col=g.mix(w,col,g.mix(1.,g.mix(1.,col,(.70,.50,.29),'MULTIPLY'),g.gray(g.M('ADD',.86,g.M('MULTIPLY',fib,.28))),'MULTIPLY')); col=g.mix(g.M('MULTIPLY',rim,.70),col,g.mix(1.,col,(.50,.30,.13),'MULTIPLY'))
    back=g.mix(.22,(.62,.60,.55),col); ge=g.N('ShaderNodeNewGeometry'); g.L(g.mix(ge.outputs['Backfacing'],col,back),b.inputs['Base Color'])
    bp=g.N('ShaderNodeBump'); bp.inputs['Strength'].default_value=.75; bp.inputs['Distance'].default_value=.00035; rh=T_('relief.jpg',True).outputs[0]; rh=g.mix(PM,rh,g.mix(1.,T_('addr_relief.jpg',True,mp.outputs[0]).outputs[0],(.30,.30,.30),'MULTIPLY')) if k==8 else rh; g.L(rh,bp.inputs['Height']); g.L(bp.outputs[0],b.inputs['Normal'])
    b.inputs['Roughness'].default_value=.82; b.inputs['Specular IOR Level'].default_value=.28
    tr=g.N('ShaderNodeBsdfTranslucent'); g.L(g.mix(1.,g.mix(1.,col,pulp,'MULTIPLY'),(1.,.93,.80),'MULTIPLY'),tr.inputs[0]); g.L(bp.outputs[0],tr.inputs['Normal']); mx=g.N('ShaderNodeMixShader'); mx.inputs[0].default_value=.47
    if w: g.L(g.M('SUBTRACT',.82,g.M('MULTIPLY',w,.52)),b.inputs['Roughness']); g.L(g.M('MULTIPLY',w,.55),b.inputs['Coat Weight']); b.inputs['Coat Roughness'].default_value=.16; g.L(g.M('ADD',.47,g.M('MULTIPLY',w,.10)),mx.inputs[0]); g.L(g.M('ADD',.75,g.M('MULTIPLY',w,.25)),bp.inputs['Strength'])
    g.L(b.outputs[0],mx.inputs[1]); g.L(tr.outputs[0],mx.inputs[2])

    ho=None
    for y in(.32,.68): q=g.M('LESS_THAN',g.M('SQRT',g.M('ADD',g.M('POWER',g.M('MULTIPLY',g.M('SUBTRACT',sp.outputs[0],.043),W),2.),g.M('POWER',g.M('MULTIPLY',g.M('SUBTRACT',sp.outputs[1],y),H),2.))),.0029); ho=q if ho is None else g.M('MAXIMUM',ho,q)
    tp=g.N('ShaderNodeBsdfTransparent'); m2=g.N('ShaderNodeMixShader'); g.L(ho,m2.inputs[0]); g.L(mx.outputs[0],m2.inputs[1]); g.L(tp.outputs[0],m2.inputs[2]); g.L(m2.outputs[0],g.n['Material Output'].inputs[0]); return m
def sheet(k,m):
    """render script"""
    r=random.Random(k*7+1); nx,nz=44,58; a,b,c,e=[r.uniform(0,6.28) for _ in range(4)]; V=[];FL=[];UV=[];dog=r.choice((-1,1)); da=r.uniform(.6,1.2)
    lobe=lambda t,w: math.sqrt(t*t+w*w)-w
    for j in range(nz+1):
        for i in range(nx+1):
            u,v=i/nx*2-1,j/nz; x,z=u*W/2,v*H
            y=-.115*lobe(x,.006)+.0011*math.sin(u*3.1+a)*math.sin(v*4.2+b)+.0007*math.sin(u*7+v*5+c)-.0035*(abs(u)**3)*(v**2)*(1+.6*math.sin(e+u))
            t=max(0,dog*u*W/2+z-(W/2+H)+.030)/.030; y-=.012*da*t**1.6
            V.append((x,y,z)); UV.append((i/nx,v))
    FL=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(nz) for i in range(nx)]
    me=D.meshes.new(f'表格{k}'); me.from_pydata(V,[],FL); me.materials.append(m); u_=me.uv_layers.new(name='UV'); u_.data.foreach_set('uv',[q for l in me.loops for q in UV[l.vertex_index]]); me.shade_smooth(); o=D.objects.new(f'表格{k}',me); COL.objects.link(o)
    o.shape_key_add(name='Basis'); s1=o.shape_key_add(name='弯'); s2=o.shape_key_add(name='平')
    for s_ in(s1,s2): s_.slider_min=-3; s_.slider_max=3
    for q,(x,y,z) in enumerate(V):
        s1.data[q].co=(x,y-.014*(z/H)**2*(1+.5*x/W),z); u,v=x/W*2,z/H
        s2.data[q].co=(x,-.0006-.0016*max(0,abs(u)-.55)**2*8*(1+.6*math.sin(e+u))-.0022*max(0,v-.82)**2*30*(1+.5*math.sin(a+u*2))*(1. if k<8 else .35)-.00035*(1+math.sin(u*5+a)*math.sin(v*6+b)),z)
    return o
J_=None; FORMS=[]
T0=7.35; GE=1.05; LAST=[88.9]*7+[90.]; STAND=[1.6,-1.2,3.0,-.8,2.4,.2,3.2,.5]
fall,HIT,SLAP=sim.simulate(N,H,GAP,T0,GE,LAST,stand=STAND,push=1.2); print('MSG 碰上',[round(x or 0,2) for x in HIT],'拍下',[round(x or 0,2) for x in SLAP])
TS=[(f-1)/30 for f in range(1,FR+1)]; BLOW=SLAP[7]-.03; J=SLAP[7]; WETT=J+.95
WETK=[(1,-.05),(fr(WETT),-.02),(fr(WETT+.5),.012),(fr(WETT+1.3),.036),(fr(13.0),.052),(FR,.061)]
def curve(o,path,vals,index=0):
    """render script"""
    o.animation_data_create(); a=o.animation_data.action or D.actions.new(o.name); o.animation_data.action=a
    o.keyframe_insert(path,index=index,frame=1) if index>=0 else o.keyframe_insert(path,frame=1)
    c=[c for c in K.curves(o) if c.data_path==path and (index<0 or c.array_index==index)][0]; n=len(vals); c.keyframe_points.add(n-len(c.keyframe_points)); c.keyframe_points.foreach_set('co',[x for i,v in enumerate(vals) for x in(i+1,v)]); c.keyframe_points.foreach_set('interpolation',[1]*n); c.update()
for k in range(N):
    q,ph=road(SS[k]); base=D.objects.new(f'表格{k+1}_脚',None); COL.objects.link(base); base.location=(q.x,q.y,Z+.0006); base.rotation_euler=(0,0,ph-math.pi/2+math.radians((0,6.5,-5.2,3.0,-7.4,5.6,-2.4,0)[k])); base.empty_display_size=.02
    o=sheet(k+1,paper(k+1,WETK if k==7 else None)); o.parent=base; o.location.x=(0,.013,-.009,.007,-.014,.010,-.006,0)[k]; FORMS.append(o)
    r=random.Random(k); ph=r.uniform(0,6); th=[]
    for t in TS:
        i=round((t-T0)*30); x=STAND[k]+(.35*math.sin(t*1.9+ph)+.18*math.sin(t*4.3+ph*2))*sm((T0-t)/.5)
        th.append(math.degrees(fall[min(i,len(fall)-1)][0][k]) if i>=0 else x)
    curve(o,'rotation_euler',[-math.radians(v) for v in th],0)
    b=bv=0.; bow=[]; flat=[]; sub=20; dt=1/30/sub; acc=[0]+[(th[i+1]-2*th[i]+th[i-1])*900 for i in range(1,FR-1)]+[0]
    for i in range(FR):
        for _ in range(sub): bv+=(-(30**2)*b-2*.14*30*bv+clamp(acc[i],-9000,9000)*.10+(14*math.sin(TS[i]*5.1+ph)))*dt; b+=bv*dt
        fl=sm((th[i]-45)/42); flat.append(fl); bow.append(clamp(b,-1.3*(1-fl)-.02*fl,1.3))
    curve(o.data.shape_keys,'key_blocks["弯"].value',bow,-1); curve(o.data.shape_keys,'key_blocks["平"].value',flat,-1)
    if k in(0,2,4,6):
        c=D.curves.new('订书钉','CURVE'); c.dimensions='3D'; c.bevel_depth=.00028; s_=c.splines.new('POLY'); s_.points.add(3)
        for i,(x,y,z) in enumerate(((-.0058,.0006,0),(-.0055,-.0005,.0001),(.0055,-.0005,-.0001),(.0058,.0006,0))): s_.points[i].co=(x,y,z,1)
        c.materials.append(K.mat('订书钉',(.30,.17,.09),.62,.7)); st=D.objects.new('订书钉',c); COL.objects.link(st); st.parent=o; st.location=(-W/2+.014,-.0088,H-.012); st.rotation_euler=(0,.5+.2*k,-.11)

for n in('湿纸巾_佟瑶铺的','桌沿水滴','桌沿水滴.001','桌沿水滴.002','纸巾盒','纸巾','plastic_thermos','翁老板的手机','翁老板的手机_屏'): X.hide(n)
bpy.context.view_layer.update()
def move(n,x,y):
    o=D.objects.get(n)
    if o: c=o.matrix_world.translation.copy(); d=Vector((x-c.x,y-c.y,0)); o.location=o.location+d; return d
move('茶杯_客1',-.62,9.98); d=move('烟灰缸',-.60,10.16)
for o in D.objects:
    if o.name.startswith('烟头') and d: o.location=o.location+d
Q.floor() if hasattr(Q,'floor') else None
Q.table(avoid=[(*R(s)[:2],.10) for s in np.arange(0,.80,.06)]+[(.40,9.96,.11),(-.30,10.34,.09),(.17,9.78,.05)]); GUN=Q.pistol((.40,9.96),2.30)

def lacquer():
    """render script"""
    m=D.materials.new('漆木盒_TXT'); g=G(m); b=g.n['Principled BSDF']; o=g.N('ShaderNodeTexCoord').outputs['Object']; mp=g.N('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(5.,34.,34.); mp.inputs['Location'].default_value=(.31,.7,.23); mp.inputs['Rotation'].default_value=(0,.06,0); g.L(o,mp.inputs[0])
    big=g.noise(mp.outputs[0],1.,2,1.1).outputs[0]; ring=g.M('ADD',.5,g.M('MULTIPLY',g.M('SINE',g.M('MULTIPLY',big,34.)),.5)); fine=g.noise(o,1,5,.3,None); mp2=g.N('ShaderNodeMapping'); mp2.inputs['Scale'].default_value=(60.,1500.,1500.); g.L(o,mp2.inputs[0]); g.L(mp2.outputs[0],fine.inputs['Vector']); pore=fine.outputs[0]
    t=g.M('ADD',g.M('MULTIPLY',g.M('POWER',ring,1.6),.62),g.M('MULTIPLY',g.M('SUBTRACT',pore,.5),.45),clamp=True); col=g.mix(t,(.020,.008,.0045),(.135,.046,.018)); col=g.mix(g.M('MULTIPLY',g.noise(o,14,2).outputs[0],.55),col,(.016,.006,.004))
    bv=g.N('ShaderNodeBevel'); bv.samples=4; bv.inputs[0].default_value=.0022; ge=g.N('ShaderNodeNewGeometry'); dt=g.N('ShaderNodeVectorMath',operation='DOT_PRODUCT'); g.L(bv.outputs[0],dt.inputs[0]); g.L(ge.outputs['True Normal'],dt.inputs[1]); ed=g.M('MULTIPLY',g.M('SUBTRACT',.992,dt.outputs['Value']),14.,clamp=True)
    w=g.M('MULTIPLY',ed,g.M('MULTIPLY',g.M('SUBTRACT',g.noise(o,55,4,.5).outputs[0],.40),4.,clamp=True)); g.L(g.mix(g.M('MULTIPLY',w,.75),col,(.30,.135,.055)),b.inputs['Base Color'])
    ru=g.noise(o,26,4).outputs[0]; g.L(g.M('ADD',.24,g.M('MULTIPLY',ru,.30)),b.inputs['Roughness']); b.inputs['Coat Weight'].default_value=.6; g.L(g.M('ADD',.05,g.M('MULTIPLY',ru,.22)),b.inputs['Coat Roughness'])
    bp=g.N('ShaderNodeBump'); bp.inputs['Strength'].default_value=.35; bp.inputs['Distance'].default_value=.0002; g.L(pore,bp.inputs['Height']); g.L(bp.outputs[0],b.inputs['Normal']); return m
WOOD=lacquer()
def block(name,sx,sy,sz,at,par,m,bev=.0022):
    v=[(x*sx/2,y*sy/2,z*sz) for z in(0,1) for x,y in((-1,-1),(1,-1),(1,1),(-1,1))]; o=K.mesh(name,v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m); o.parent=par; o.location=at; b=o.modifiers.new('倒角','BEVEL'); b.width=bev; b.segments=3; o.data.shade_smooth(); w=o.modifiers.new('n','WEIGHTED_NORMAL'); return o
SX,SY,SZ=.162,.104,.092; q,ph=road(SB+H+.010+SY/2+.006); URN=D.objects.new('骨灰盒',None); COL.objects.link(URN); URN.location=(q.x,q.y,Z+.0005); URN.rotation_euler.z=ph-math.pi/2+.02
block('盒底座',SX+.010,SY+.010,.010,(0,0,0),URN,WOOD); block('盒身',SX,SY,SZ-.012,(0,0,.010),URN,WOOD); block('盒盖',SX+.012,SY+.012,.017,(0,0,SZ-.0005),URN,WOOD,.004); LID=SZ+.0165
def brass():
    """render script"""
    m=D.materials.new('旧黄铜_TXT'); g=G(m); b=g.n['Principled BSDF']; o=g.N('ShaderNodeTexCoord').outputs['Object']; sp=g.N('ShaderNodeSeparateXYZ'); g.L(o,sp.inputs[0]); cb=g.N('ShaderNodeCombineXYZ'); g.L(g.M('ADD',g.M('MULTIPLY',sp.outputs[0],1/.064),.5),cb.inputs[0]); g.L(g.M('MULTIPLY',sp.outputs[2],1/.022),cb.inputs[1])
    t=g.N('ShaderNodeTexImage'); t.image=img('plaque.png',True); t.interpolation='Cubic'; t.extension='EXTEND'; g.L(cb.outputs[0],t.inputs[0]); c=g.N('ShaderNodeSeparateColor'); g.L(t.outputs[0],c.inputs[0]); dep,dirt,rub=c.outputs
    col=g.mix(rub,(.40,.235,.085),(.80,.56,.24)); g.L(g.mix(g.M('MULTIPLY',dirt,.96),col,(.012,.008,.005)),b.inputs['Base Color']); g.L(g.M('SUBTRACT',1.,g.M('MULTIPLY',dirt,.95)),b.inputs['Metallic'])
    g.L(g.M('ADD',g.M('SUBTRACT',.40,g.M('MULTIPLY',rub,.18)),g.M('MULTIPLY',dirt,.45)),b.inputs['Roughness']); bp=g.N('ShaderNodeBump'); bp.invert=True; bp.inputs['Strength'].default_value=1.; bp.inputs['Distance'].default_value=.0005; g.L(dep,bp.inputs['Height']); g.L(bp.outputs[0],b.inputs['Normal']); return m
BR=brass(); pl=block('铜名牌',.064,.0015,.022,(0,-SY/2-.00075,.036),URN,BR,.00045)
for sx in(-1,1):
    n_,rr=14,.0017; V=[(rr*math.cos(6.2832*i/20)*math.cos(a),-.55*rr*math.sin(a),rr*math.sin(6.2832*i/20)*math.cos(a)) for a in [1.5708*q/6 for q in range(6)] for i in range(20)]+[(0,-.55*rr,0)]
    fs=[(q*20+i,(q+1)*20+i,(q+1)*20+(i+1)%20,q*20+(i+1)%20) for q in range(5) for i in range(20)]+[(100+i,120,100+(i+1)%20) for i in range(20)]
    o=K.mesh('铜钉',V,fs,K.mat('铜钉_TXT',(.62,.40,.16),.27,1.)); o.parent=URN; o.location=(sx*.0274,-SY/2-.00148,.047); o.data.shade_smooth()
def dust_layer():
    n=60; L0,L1=SX+.004,SY+.004; v=[((i/n-.5)*L0,(j/n-.5)*L1,0) for j in range(n+1) for i in range(n+1)]; f=[(j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i) for j in range(n) for i in range(n)]
    m=D.materials.new('盖上的灰_TXT'); Nn,L=nodes(m); b=Nn['Principled BSDF']; b.inputs['Base Color'].default_value=(.30,.28,.255,1); b.inputs['Roughness'].default_value=1; b.inputs['Specular IOR Level'].default_value=0
    tc=Nn.new('ShaderNodeTexCoord'); sp=Nn.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'],sp.inputs[0])
    def noise(sc,det): z=Nn.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=sc; z.inputs['Detail'].default_value=det; L.new(tc.outputs['Object'],z.inputs['Vector']); return z.outputs[0]
    def mt(op,a,b=None,c=None):
        z=Nn.new('ShaderNodeMath'); z.operation=op
        for i,x in enumerate((a,b,c)):
            if x is None: continue
            if isinstance(x,(int,float)): z.inputs[i].default_value=x
            else: L.new(x,z.inputs[i])
        return z

    big,fine=noise(26,3),noise(420,3); front=mt('ADD',sp.outputs[1],mt('MULTIPLY',mt('SUBTRACT',big,.5).outputs[0],.11).outputs[0]); side=mt('MULTIPLY',mt('ABSOLUTE',sp.outputs[0]).outputs[0],.55); front=mt('ADD',front.outputs[0],side.outputs[0]); th=mt('SUBTRACT',front.outputs[0],0.); th.name='前线'
    mr=Nn.new('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHSTEP'; mr.inputs[1].default_value=-.006; mr.inputs[2].default_value=.010; mr.inputs[3].default_value=.07; mr.inputs[4].default_value=1; L.new(th.outputs[0],mr.inputs[0])
    fm=Nn.new('ShaderNodeMapRange'); fm.inputs[1].default_value=.32; fm.inputs[2].default_value=.62; fm.inputs[3].default_value=.28; fm.inputs[4].default_value=.88; L.new(fine,fm.inputs[0]); al=mt('MULTIPLY',mr.outputs[0],fm.outputs[0]); L.new(al.outputs[0],b.inputs['Alpha'])
    bp=Nn.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.6; bp.inputs['Distance'].default_value=.0006; L.new(fine,bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal'])
    for kf,x in((1,-.2),(fr(BLOW),-.11),(fr(BLOW+.25),-.035),(fr(BLOW+.8),.030),(fr(BLOW+1.9),.074)): th.inputs[1].default_value=x; th.inputs[1].keyframe_insert('default_value',frame=kf)
    o=K.mesh('盖上的灰',v,f,m); o.parent=URN; o.location=(0,0,LID+.0004); return o
dust_layer()

Q8=FORMS[7].parent.matrix_basis; pe=lambda u,v,z=0:Q8@Vector((u*W/2,v*H,z))
WC=Q8@Vector((.0332,.1679,.001)); AP=road(SB)[1]; along=Vector((math.cos(AP),math.sin(AP),0)); right=Vector((math.sin(AP),-math.cos(AP),0)); up=F(0,0,1)
CAMK=[(0.,F(.800,9.480,.885),F(.365,9.955,.752),62),(1.1,F(.735,9.425,.880),F(.300,9.930,.758),62),
 (2.1,F(.560,9.345,.890),F(.085,9.835,.772),66),(3.4,R(-.60,.030,.165),R(0,-.010,.135),78),(4.6,R(-.485,.012,.152),R(0,-.004,.143),92),
 (5.5,R(-.440,.004,.150),R(0,.004,.142),98),(6.15,R(-.470,.030,.310),R(.06,.0,.180),84),(6.95,R(-.465,.055,.455),R(.25,.0,.170),71),
 (8.1,R(-.400,.090,.455),R(.36,.0,.125),68),(9.0,R(-.240,.110,.440),R(.54,.0,.080),68),(9.8,R(-.020,.100,.390),R(.70,.0,.050),70),
 (10.7,R(.150,.085,.335),R(SB+.235,.004,.035),74),(11.8,WC-along*.150+right*.022+up*.185,WC+along*.012+right*.008,86),(12.8,WC-along*.098+right*.008+up*.120,WC+right*.003,96),(13.97,WC-along*.046+up*.082,WC,100)]
cam=K.camera(FR,[(fr(a),tuple(b),tuple(c),d) for a,b,c,d in CAMK],shake=.22,fstop=5.6,seed=133)
for ly in cam.data.animation_data.action.layers:
    for st in ly.strips:
        for bg in st.channelbags:
            for c in [c for c in bg.fcurves if 'dof' in c.data_path]: bg.fcurves.remove(c)
top=lambda k:R(SS[k],.0,.196)
FOCUS=[(1,F(.36,9.93,.76)),(int(fr(1.2)),F(.36,9.93,.76)),(int(fr(2.0)),F(.17,9.77,.735)),(int(fr(2.5)),F(.17,9.77,.735)),(int(fr(3.3)),R(0,0,.16)),(int(fr(5.7)),R(0,0,.14)),(int(fr(6.1)),top(0)),(int(fr(7.35)),top(7)),(int(fr(7.95)),top(1)),(int(fr(8.6)),R(.20,0,.12)),(int(fr(9.4)),R(SB+.10,0,.05)),(int(fr(9.9)),URN.location+F(0,-.05,.07)),(int(fr(10.6)),URN.location+F(0,-.05,.07)),(int(fr(11.4)),WC),(FR,WC)]

T.speak('他','怎么送？',start=10,dur=42,light=False)
T.speak('他','没有死亡证明，连一只骨灰盒都过不了海关。',start=int(fr(T0+.1)),dur=120,light=False)

bw=D.objects['桌板']; bpy.context.view_layer.update(); bvh=BVHTree.FromObject(bw,bpy.context.evaluated_depsgraph_get()); inv=bw.matrix_world.inverted()
def edge(x,z=.722):
    h=bvh.ray_cast(inv@Vector((x,9.4,z)),(inv.to_3x3()@Vector((0,1,0))).normalized()); return (bw.matrix_world@h[0]).y if h[0] else 9.75
TEA=D.materials.get('茶水膜') and None or K.mat('茶滴',(.92,.56,.17),.03,trans=1.); TEA.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value=1.33
def blob(name,m,n=20,j=14):
    vs=[(0,0,1)]+[(math.sin(math.pi*a/j)*math.cos(2*math.pi*b/n),math.sin(math.pi*a/j)*math.sin(2*math.pi*b/n),math.cos(math.pi*a/j)) for a in range(1,j) for b in range(n)]+[(0,0,-1)]; e=len(vs)-1
    fs=[(0,1+b,1+(b+1)%n) for b in range(n)]+[(1+a*n+b,1+(a+1)*n+b,1+(a+1)*n+(b+1)%n,1+a*n+(b+1)%n) for a in range(j-2) for b in range(n)]+[(e,1+(j-2)*n+(b+1)%n,1+(j-2)*n+b) for b in range(n)]; return K.mesh(name,vs,fs,m,True)
for x,offs,seed in((.178,(.33,1.05,1.75,2.7),1),(.152,(.70,1.45,2.5),2)):
    y=edge(x)-.0025; rim=blob('沿上挂着的水',TEA); z0=.7225
    ks=[]
    for i,t in enumerate(TS):
        nx=next((o_ for o_ in offs if o_>t),None); pv=max([o_ for o_ in offs if o_<=t],default=-.8); g=clamp((t-pv)/((nx or pv+1.0)-pv)); ks.append((.0034+.0024*g**1.5,.0040+.0074*g**3 if nx else .0040+.002*g))
    curve(rim,'scale',[a for a,b in ks],0); curve(rim,'scale',[a for a,b in ks],1); curve(rim,'scale',[b for a,b in ks],2); curve(rim,'location',[z0-b*.75 for a,b in ks],2); rim.location.x,rim.location.y=x,y
    for t0 in offs:
        o=blob('滴',TEA); zz=[];sx=[];sz=[]
        for t in TS:
            u=t-t0; zz.append(z0-.013-4.9*max(u,0)**2); on=0<=u<.375; k=1+.5*math.exp(-u*14)*math.cos(u*60) if on else 1; sx.append(.0050/math.sqrt(k) if on else 0); sz.append(.0050*k if on else 0)
        o.location=(x,y,z0); curve(o,'location',zz,2); curve(o,'scale',sx,0); curve(o,'scale',sx,1); curve(o,'scale',sz,2)
X.hide('茶水'); tea.final()
q0,q1=pe(1.10,.70),pe(1.06,.82); TG=tea.tongue([(-.215,10.300,.022),(q0.x+.02,q0.y,.026),(q1.x+.004,q1.y-.006,.034)])
tea.build([(1,-.05),(fr(J),-.05),(fr(J+.15),.02),(fr(J+.9),TG.len*.75),(fr(J+1.7),TG.len+.03),(FR,TG.len+.05)],gain=[(fr(J),1.5),(fr(J+1.),1.1),(FR,.9)],speed=[(fr(J),1.6),(fr(J+1.),1.),(fr(J+2.2),.35),(FR,.2)],cell=.0011,name='又跑出去的茶',F=TG)

ico=blob('尘',K.mat('纸毛_TXT',(.80,.77,.70),.95),6,4); ico.hide_render=True; ico.hide_viewport=True
gray=blob('灰',K.mat('盒灰_TXT',(.50,.48,.45),1.),6,4); gray.hide_render=True; gray.hide_viewport=True; ash=blob('烟灰片',K.mat('烟灰片_TXT',(.23,.225,.22),1.),6,4); ash.hide_render=True; ash.hide_viewport=True
def keys(o,path,index,fs,vs):
    """render script"""
    if not o.animation_data or not o.animation_data.action: o.keyframe_insert('location',index=0,frame=fs[0])
    c=next((c for c in K.curves(o) if c.data_path==path and c.array_index==index),None)
    if c is None: o.keyframe_insert(path,index=index,frame=fs[0]); c=next(c for c in K.curves(o) if c.data_path==path and c.array_index==index)
    c.keyframe_points.add(len(fs)-len(c.keyframe_points)); c.keyframe_points.foreach_set('co',[x for p_ in zip(fs,vs) for x in p_]); c.keyframe_points.foreach_set('interpolation',[1]*len(fs)); c.update()
def mote(src,p0,v0,t0,r,life,shape=(1,1,1),drag=5.,grav=.5,floor=Z+.0008):
    o=D.objects.new(src.name+'·',src.data); COL.objects.link(o); o.rotation_euler=[rnd.uniform(0,3) for _ in range(3)]; p,v=Vector(p0),Vector(v0); f0=int(fr(t0)); a=rnd.uniform(0,6); f=f0; fs=[f0]; P=[p.copy()]; end=min(FR,f0+life*30)
    while f<end:
        for _ in range(6): v+=(Vector((.06*math.sin(a+f*.3),.06*math.cos(a+f*.23),-grav))-v*drag)*(1/60); p+=v*(1/60)
        f+=3
        if p.z<floor: p.z=floor; v=Vector()
        fs.append(f); P.append(p.copy())
    for i in range(3): keys(o,'location',i,fs,[q[i] for q in P])
    lie=v.length<1e-6
    for i in range(3): keys(o,'scale',i,[f0,f0+1,max(f0+2,f-8),max(f0+3,f)],[0,r*shape[i],r*shape[i],r*shape[i] if lie else 0])
for k in range(N):
    q,ph=road(SS[k]); d=Vector((math.cos(ph),math.sin(ph),0)); n=Vector((d.y,-d.x,0)); t=SLAP[k]
    for i in range(12 if k<7 else 40):
        lat=rnd.uniform(-1,1)*W/2; side=1 if lat>0 else -1; front=k==7 and i<24; b=q+d*(H*rnd.uniform(.35,1.0) if not front else H)+n*(lat if front else side*W/2); b.z=Z+.003
        v=(d*rnd.uniform(.5,1.5)+n*lat*4 if front else n*side*rnd.uniform(.25,1.0)+d*rnd.uniform(-.1,.5))+Vector((0,0,rnd.uniform(.12,.75)))
        mote(ico,b,v,t+rnd.uniform(-.06,.03),rnd.uniform(.00022,.0006),rnd.uniform(.9,2.4),(1,rnd.uniform(.4,3.),.5))
UM=URN.matrix_basis
for i in range(130):
    u=rnd.random()**1.2; lp=Vector((rnd.uniform(-.5,.5)*SX,(u-.5)*SY,LID+.001)); t=BLOW+.06+u*.42+rnd.uniform(0,.10); v=UM.to_3x3()@Vector((rnd.uniform(-.25,.25)+lp.x*2,rnd.uniform(.35,1.1),rnd.uniform(.15,.75)))
    mote(gray,UM@lp,v,t,rnd.uniform(.00025,.00075),rnd.uniform(1.2,2.8),(1,rnd.uniform(.6,1.6),.7),drag=4.2,grav=.22)
ac=Vector((-.60,10.16,Z+.028))
for i in range(14): mote(ash,ac+Vector((rnd.uniform(-.03,.03),rnd.uniform(-.03,.03),0)),(rnd.uniform(-.5,.0),rnd.uniform(-.6,-.1),rnd.uniform(.4,.9)),SLAP[3]+rnd.uniform(0,.2),rnd.uniform(.0008,.0017),2.2,(1,1.3,.15),drag=3.5,grav=.35)
def puff(name,mw,t0,size,grow,vel,dens,life=1.7,seed=0):
    """render script"""
    m=D.materials.new(name); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); Nn=t.nodes.new;L=t.links.new; out=Nn('ShaderNodeOutputMaterial'); v=Nn('ShaderNodeVolumePrincipled'); v.inputs['Color'].default_value=(.80,.77,.72,1); v.inputs['Anisotropy'].default_value=.3; L(v.outputs[0],out.inputs['Volume'])
    tc=Nn('ShaderNodeTexCoord'); ln=Nn('ShaderNodeVectorMath'); ln.operation='LENGTH'; L(tc.outputs['Object'],ln.inputs[0]); no=Nn('ShaderNodeTexNoise'); no.noise_dimensions='4D'; no.inputs['Scale'].default_value=1.7; no.inputs['Detail'].default_value=4; no.inputs['Distortion'].default_value=1.1; L(tc.outputs['Object'],no.inputs['Vector'])
    a=Nn('ShaderNodeMapRange'); a.inputs[1].default_value=.44; a.inputs[2].default_value=.72; L(no.outputs[0],a.inputs[0]); b=Nn('ShaderNodeMapRange'); b.interpolation_type='SMOOTHSTEP'; b.inputs[1].default_value=.35; b.inputs[2].default_value=1.; b.inputs[3].default_value=1; b.inputs[4].default_value=0; L(ln.outputs['Value'],b.inputs[0])
    c=Nn('ShaderNodeMath'); c.operation='MULTIPLY'; L(a.outputs[0],c.inputs[0]); L(b.outputs[0],c.inputs[1]); g=Nn('ShaderNodeMath'); g.operation='MULTIPLY'; L(c.outputs[0],g.inputs[0]); L(g.outputs[0],v.inputs['Density'])
    o=blob(name,m); o.visible_shadow=False; o.rotation_euler=mw.to_euler(); p0=mw.translation; vw=mw.to_3x3()@Vector(vel); f0=fr(t0)
    for u in (0,.12,.3,.6,1.):
        f=f0+u*life*30; e=1-math.exp(-3.2*u); g.inputs[1].default_value=dens*(0 if u==0 or u==1 else (1.,.62,.24)[(.12,.3,.6).index(u)]); g.inputs[1].keyframe_insert('default_value',frame=f); no.inputs['W'].default_value=seed+u*1.6; no.inputs['W'].keyframe_insert('default_value',frame=f)
        o.location=p0+vw*e; o.keyframe_insert('location',frame=f); o.scale=[a_*(1+(b_-1)*e) for a_,b_ in zip(size,grow)]; o.keyframe_insert('scale',frame=f)
    K.vis(o,[(1,False),(int(f0),True),(int(f0+life*30)+1,False)])
puff('盖上吹起的灰',UM@Matrix.Translation((0,.0,LID+.012)),BLOW+.05,(.085,.05,.010),(1.5,2.4,4.6),(0,.10,.045),120,2.0,3)
q8=Q8
puff('拍起的纸灰',q8@Matrix.Translation((0,H*.93,.008)),SLAP[7]-.02,(.10,.045,.008),(1.25,1.5,3.),(0,.015,.010),70,1.3,8)

for n in('盖碗盖_扣着','茶杯_客1'):
    o=D.objects.get(n)
    if o:
        z=o.location.z
        for t,h in((SLAP[7],.0022),):
            for j,q in enumerate((0,.8,1,.7,0,.25,0)): o.location.z=z+h*q; o.keyframe_insert('location',index=2,frame=fr(t)+j)
T.shake_camera(cam,int(fr(SLAP[7])),.0028,9)

TUBE,HANG=Q.tube(); Q.warm()
curve(HANG,'rotation_euler',[math.radians(.9*math.exp(-t/7)*math.sin(t*2.6)+(0 if t<J else 1.1*math.exp(-(t-J)/3)*math.sin((t-J)*2.6))) for t in TS],0)

_o=D.collections.new('只照第一张'); _o.objects.link(FORMS[0]); _b=D.collections.new('挡光的'); [_b.objects.link(o) for o in(FORMS[0],GUN if hasattr(GUN,'name') else URN) if o.name not in _b.objects]
_l=D.lights.new('纸背透光','AREA'); _l.shape='RECTANGLE'; _l.size=.5; _l.size_y=.10; _l.energy=7; _l.color=(.95,.95,.86); LB=D.objects.new('纸背透光',_l); COL.objects.link(LB); LB.visible_camera=False
_p=R(.62,-.16,.62); LB.location=_p; LB.rotation_euler=(R(0,0,.13)-_p).to_track_quat('-Z','Y').to_euler(); LB.light_linking.receiver_collection=_o; LB.light_linking.blocker_collection=_b

_u=D.collections.new('只照盒子'); [_u.objects.link(o) for o in URN.children]
_l=D.lights.new('盒前小灯','AREA'); _l.shape='DISK'; _l.size=.03; _l.energy=.55; _l.color=(1.,.80,.56); LU=D.objects.new('盒前小灯',_l); COL.objects.link(LU); LU.visible_camera=False
_p=URN.matrix_basis@F(-.34,-.30,.30); LU.location=_p; LU.rotation_euler=(URN.matrix_basis@F(0,-.05,.05)-_p).to_track_quat('-Z','Y').to_euler(); LU.light_linking.receiver_collection=_u
Q.finish(cam,FOCUS,FR,keys=['纸背透光','盒前小灯'],depth=.15)
import time as _t; print('MSG 用时 %.1f'%(_t.time()-_t0))
if '--proj' in sys.argv:
    from bpy_extras.object_utils import world_to_camera_view as wv
    s0=lambda x,z:FORMS[0].matrix_world@Vector((x,-.115*(math.sqrt(x*x+3.6e-5)-.006)-.0025,z)); tt=lambda k:FORMS[k].matrix_world@Vector((0,-.003,.1965))
    L=[('枪',lambda:F(.40,9.96,.765),(0,.7,1.4)),('滴',lambda:F(.178,9.757,.715),(1.4,1.8,2.1,2.5)),('姓名',lambda:s0(-.02,.170),(3.4,4.6,5.5)),('死因线',lambda:s0(.003,.1495),(3.4,4.6,5.5)),('签字线',lambda:s0(.003,.128),(3.4,4.6,5.5))]+[(f'抬头{k+1}',lambda k=k:tt(k),(6.3,6.8,7.2,7.6,8.1)) for k in range(8)]+[('盒',lambda:URN.location+URN.matrix_basis.to_3x3()@F(0,-SY/2-.004,.07),(8.4,9,9.6,10.2,10.7,11.2)),('长乐',lambda:WC+up*.0015,(9.8,10.7,11.3,11.8,12.8,13.9))]
    for n,p,ts in L:
        for t in ts:
            S.frame_set(int(fr(t))); dg=bpy.context.evaluated_depsgraph_get(); q=p(); w=wv(S,cam,q); o=cam.matrix_world.translation; d=q-o; h=S.ray_cast(dg,o,d.normalized(),distance=max(.01,d.length-.004)); m=d.length*36/cam.data.lens
            while h[0] and h[4].name.startswith(('LOOK','盖上吹','拍起','尘','灰')): h=S.ray_cast(dg,h[1]+d.normalized()*.0005,d.normalized(),distance=max(.001,(q-h[1]).length-.005))
            print('MSG',n,t,'x %.2f y %.2f 距 %.2f 画宽 %.3f f/%.0f'%(w.x,w.y,d.length,m,cam.data.dof.aperture_fstop),'挡:'+h[4].name if h[0] else '')
    P=np.array([[c.evaluate(f) for c in K.curves(cam) if c.data_path=='location'] for f in range(1,FR+1)]); v=np.linalg.norm(np.diff(P,axis=0),axis=1)*30; v_=np.convolve(v,np.ones(5)/5,'same'); print('MSG 机速 m/s',[round(float(x),2) for x in v_[10::15]],'最大加速度 %.2f'%np.abs(np.diff(v_[3:-3])*30).max())
T.finish(cam)
