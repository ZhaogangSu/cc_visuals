"""render script"""
import sys,os; ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..')); sys.path.insert(0,os.path.join(ROOT,'cluster/lib')); import text3d as T, s26 as H, look as LK
import bpy,bmesh,math,random
import numpy as np
from mathutils import Vector,noise
N=360; sc=H.setup(N); D=bpy.data; O=D.objects; R=random.Random(2605); V=Vector; rad=math.radians
def nz(f,s,k): return noise.noise(V((f*s,k*5.31,2.6)))
def link(o): sc.collection.objects.link(o); return o
def mat(name):
    m=D.materials.new(name); m.use_nodes=True; m.node_tree.nodes.clear(); return m,m.node_tree.nodes,m.node_tree.links
def M_(nt,op,a,b=None,c=None,clamp=False):
    n=nt.nodes.new('ShaderNodeMath'); n.operation=op; n.use_clamp=clamp
    for i,v in enumerate((a,b,c)):
        if v is None: continue
        if hasattr(v,'links'): nt.links.new(v,n.inputs[i])
        else: n.inputs[i].default_value=v
    return n.outputs[0]
def ramp(nt,v,a,b,lo=0,hi=1):
    n=nt.nodes.new('ShaderNodeMapRange'); n.interpolation_type='SMOOTHSTEP'; nt.links.new(v,n.inputs['Value'])
    for k,x in (('From Min',a),('From Max',b),('To Min',lo),('To Max',hi)):
        if hasattr(x,'links'): nt.links.new(x,n.inputs[k])
        else: n.inputs[k].default_value=x
    return n.outputs['Result']
def ksock(k,pairs,interp='BEZIER'):
    for f,v in pairs: k.default_value=v; k.keyframe_insert('default_value',frame=f)
    for fc in H.curves(k.id_data):
        if fc.data_path==k.path_from_id('default_value'):
            for q in fc.keyframe_points: q.interpolation=interp; q.handle_left_type=q.handle_right_type='AUTO_CLAMPED'
def mesh(name,P,F,m=None):
    me=D.meshes.new(name); me.from_pydata(P,[],F); me.update()
    if m: me.materials.append(m)
    return link(O.new(name,me))
def mix_(nt,f,a,b):
    n=nt.nodes.new('ShaderNodeMix'); n.data_type='RGBA'; nt.links.new(f,n.inputs[0])
    for i,v in((6,a),(7,b)):
        if hasattr(v,'links'): nt.links.new(v,n.inputs[i])
        else: n.inputs[i].default_value=v
    return n.outputs[2]

H.hide('站位','垃圾桶','胶条','甲油5.029','甲油8.028','甲油16.031','甲油18.034',col=False)
H.hide('馅饼车')
for o in O:
    if any(k in c.name for c in o.users_collection for k in('楼_对面','停的车','馅饼车','街两头','街具','公共汽车')): o.visible_shadow=False
sun=O['日_午后']; sun.animation_data_clear(); sun.rotation_mode='XYZ'; sun.rotation_euler=V((-.60,.62,-.50)).to_track_quat('-Z','Y').to_euler(); sun.data.angle=rad(.6); sun.data.color=(1.0,.76,.46); sun.data.energy=12
far=D.collections.new('街对面受光')
for o in O:
    if o.type=='MESH' and any(k in c.name for c in o.users_collection for k in('楼_对面','停的车','街两头','公共汽车')): far.objects.link(o)
s2=H.light('对街的太阳','SUN',(0,0,5),to=(-7,-5,2.6),energy=48,color=(1,.62,.30)); s2.data.angle=rad(.6); s2.light_linking.receiver_collection=far
O['店顶光'].data.color=(1,.80,.55); O['店顶光'].data.energy=55
off=D.materials.new('灭的灯盘'); off.use_nodes=True; off.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.35,.35,.33,1)
for n in('灯盘','灯盘.001','灯盘.003'): O[n].material_slots[0].link='OBJECT'; O[n].material_slots[0].material=off
ge=[n for n in D.materials['店灯盘'].node_tree.nodes if n.type=='EMISSION'][0]; ge.inputs['Color'].default_value=(1,.92,.80,1); ge.inputs['Strength'].default_value=4.0
for n in D.materials['橱窗玻璃'].node_tree.nodes:
    if n.type=='BSDF_TRANSPARENT': n.inputs['Color'].default_value=(.70,.67,.60,1)
    if n.type=='FRESNEL': n.inputs['IOR'].default_value=1.9
for n in('OPEN','OPEN壳'): O[n].location+=V((2.93,0,-.62))
O['门铃'].hide_render=O['门铃'].hide_viewport=True

hinge=O['门铰链']; hinge.animation_data_clear(); hinge.rotation_mode='XYZ'; hinge.rotation_euler=(0,0,0)
leaf=O['门扇']
hp,Nn,L=mat('玻璃的脏'); im=Nn.new('ShaderNodeTexImage'); im.image=D.images.load(os.path.join(ROOT,'cluster/takes/26-07/glass_dirt.png')); im.image.colorspace_settings.name='Non-Color'
df=Nn.new('ShaderNodeBsdfDiffuse'); tl=Nn.new('ShaderNodeBsdfTranslucent'); df.inputs[0].default_value=tl.inputs[0].default_value=(.9,.84,.74,1); ad=Nn.new('ShaderNodeMixShader'); mx=Nn.new('ShaderNodeMixShader'); L.new(df.outputs[0],ad.inputs[1]); L.new(tl.outputs[0],ad.inputs[2]); L.new(M_(hp.node_tree,'MULTIPLY',im.outputs[0],.22),mx.inputs[0]); L.new(Nn.new('ShaderNodeBsdfTransparent').outputs[0],mx.inputs[1]); L.new(ad.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],Nn.new('ShaderNodeOutputMaterial').inputs[0])
o=mesh('玻璃的脏',[(.08,-.022,.22),(.92,-.022,.22),(.92,-.022,2.02),(.08,-.022,2.02)],[(0,1,2,3)],hp); uv=o.data.uv_layers.new()
for i,c in enumerate(((0,0),(1,0),(1,1),(0,1))): uv.data[i].uv=c
o.parent=hinge; o.visible_shadow=False

H.key(O['公共汽车'],'location',[(1,-62),(N,-62+.235*(N-1))],'LINEAR',0)
for f,v in((1,0),(268,0),(272,.0026),(277,.0004),(282,.0016),(288,0),(N,0)): hinge.rotation_euler[2]=v; hinge.keyframe_insert('rotation_euler',index=2,frame=f)

X0,X1,Y0,Y1,st=-.6,3.6,-3.4,-.04,.0035; nx=int((X1-X0)/st); ny=int((Y1-Y0)/st); XX,YY=np.meshgrid(X0+(np.arange(nx)+.5)*st,Y0+(np.arange(ny)+.5)*st)
def fbm(scale,octs,seed):
    g=np.random.default_rng(seed); out=np.zeros_like(XX); amp=1; tot=0
    for k in range(octs):
        c=scale/2**k; gx=(XX-X0)/c; gy=(YY-Y0)/c; Q=g.random((int(gy.max())+3,int(gx.max())+3)); ix=gx.astype(int); iy=gy.astype(int); fx=gx-ix; fy=gy-iy; fx=fx*fx*(3-2*fx); fy=fy*fy*(3-2*fy)
        out+=amp*((Q[iy,ix]*(1-fx)+Q[iy,ix+1]*fx)*(1-fy)+(Q[iy+1,ix]*(1-fx)+Q[iy+1,ix+1]*fx)*fy); tot+=amp; amp*=.5
    return out/tot
def sm(a,b,v): t=np.clip((v-a)/(b-a),0,1); return t*t*(3-2*t)
r=np.hypot((XX-1.32)/1.0,(YY+1.72)/.62); r2=np.hypot((XX-1.75)/.62,(YY+.62)/.36)
lvl=np.maximum(1.0-r,.75-r2*.9)+1.15*(fbm(.42,6,3)-.5)+.10*(fbm(.05,3,9)-.5)
pud=sm(.10,.16,lvl); damp=np.maximum(sm(-.42,.10,lvl+.35*(fbm(.16,4,5)-.5)),.0)
prints=np.zeros_like(XX)
def shoe(cx,cy,a,left,k):
    """render script"""
    global prints
    x=XX-cx; y=YY-cy; ca,sa=math.cos(a),math.sin(a); v=x*ca+y*sa; u=(-x*sa+y*ca)*(1 if left else -1)
    w=np.interp(v,[-.150,-.13,-.09,-.02,.05,.10,.135,.150],[0,.028,.034,.022,.044,.046,.028,0]); e=np.abs(u-np.interp(v,[-.15,0,.08,.15],[0,.004,0,-.008]))-w
    t=.55+.45*np.sin((v+np.abs(u)*.8)*2*math.pi/.022); prints=np.maximum(prints,sm(.004,-.006,e)*np.where((v>-.05)&(v<.0),.25,1)*np.clip(t,0,1)*np.clip(fbm(.07,3,int(cx*977+cy*31)%9999)*2.4-.55,0,1)*k)
for x,y,a,l,k in((1.92,-.95,1.45,1,.9),(1.66,-.92,1.7,0,.95),(2.18,-1.32,-1.1,1,.55),(2.42,-1.62,-1.0,0,.5),(.92,-1.02,2.7,1,.6),(.55,-.94,2.9,0,.55),(.60,-1.30,.1,0,.45),(1.05,-1.22,.2,1,.45),(2.30,-1.05,2.2,0,.4)): shoe(x,y,a,l,k)
img=D.images.new('湿',nx,ny,float_buffer=True,is_data=True); buf=np.ones((ny,nx,4),np.float32); buf[...,0]=pud; buf[...,1]=damp; buf[...,2]=prints; img.pixels.foreach_set(buf.ravel()); img.update(); img.pack()
wm=O['人行道'].material_slots[0].material; nt=wm.node_tree; Nn,L=nt.nodes,nt.links; b=next(n for n in Nn if n.type=='BSDF_PRINCIPLED')
g=Nn.new('ShaderNodeNewGeometry'); mp=Nn.new('ShaderNodeMapping'); mp.inputs['Location'].default_value=(-X0/(X1-X0),-Y0/(Y1-Y0),0); mp.inputs['Scale'].default_value=(1/(X1-X0),1/(Y1-Y0),1); L.new(g.outputs['Position'],mp.inputs[0])
ti=Nn.new('ShaderNodeTexImage'); ti.image=img; ti.extension='CLIP'; ti.interpolation='Cubic'; L.new(mp.outputs[0],ti.inputs[0]); sp=Nn.new('ShaderNodeSeparateColor'); L.new(ti.outputs[0],sp.inputs[0]); PU,DA,PR=sp.outputs[:3]
def src(k): return b.inputs[k].links[0].from_socket if b.inputs[k].is_linked else b.inputs[k].default_value
wet=M_(nt,'MAXIMUM',M_(nt,'MULTIPLY',DA,.8),M_(nt,'MULTIPLY',PR,.75)); c0=src('Base Color')
gr=Nn.new('ShaderNodeTexNoise'); gr.inputs['Scale'].default_value=170; gr.inputs['Detail'].default_value=6; gr.inputs['Roughness'].default_value=.7; L.new(g.outputs['Position'],gr.inputs['Vector']); gm_=Nn.new('ShaderNodeMix'); gm_.data_type='RGBA'; gm_.blend_type='MULTIPLY'; gm_.inputs[0].default_value=1
(L.new(c0,gm_.inputs[6]) if hasattr(c0,'links') else setattr(gm_.inputs[6],'default_value',c0)); cg=Nn.new('ShaderNodeCombineColor'); gv=ramp(nt,gr.outputs[0],.34,.66,.52,1.35); [L.new(gv,cg.inputs[i]) for i in range(3)]; L.new(cg.outputs[0],gm_.inputs[7]); c0=gm_.outputs[2]; mul=Nn.new('ShaderNodeMix'); mul.data_type='RGBA'; mul.blend_type='MULTIPLY'; mul.inputs[0].default_value=1
if hasattr(c0,'links'): L.new(c0,mul.inputs[6])
else: mul.inputs[6].default_value=c0
mul.inputs[7].default_value=(.30,.29,.29,1); c1=mix_(nt,wet,c0,mul.outputs[2]); L.new(mix_(nt,PU,c1,(.012,.0115,.011,1)),b.inputs['Base Color'])
r0=src('Roughness'); r1=Nn.new('ShaderNodeMix'); L.new(wet,r1.inputs[0]); (L.new(r0,r1.inputs[2]) if hasattr(r0,'links') else setattr(r1.inputs[2],'default_value',r0)); r1.inputs[3].default_value=.26; r3=Nn.new('ShaderNodeMix'); L.new(PU,r3.inputs[0]); L.new(r1.outputs[0],r3.inputs[2]); r3.inputs[3].default_value=.012; L.new(r3.outputs[0],b.inputs['Roughness'])

tm=Nn.new('ShaderNodeValue'); ksock(tm.outputs[0],[(1,1/30),(N,N/30)],'LINEAR'); xy=Nn.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Position'],xy.inputs[0]); hsum=None
DRIP=[(9,1.10,-1.98),(37,1.62,-1.66),(66,1.20,-1.60),(84,1.78,-1.92)]
for f0,dx,dy in DRIP:
    a=M_(nt,'SUBTRACT',xy.outputs[0],dx); c=M_(nt,'SUBTRACT',xy.outputs[1],dy); rr=M_(nt,'SQRT',M_(nt,'ADD',M_(nt,'MULTIPLY',a,a),M_(nt,'MULTIPLY',c,c))); tt=M_(nt,'MAXIMUM',M_(nt,'SUBTRACT',tm.outputs[0],f0/30),0)
    q=M_(nt,'SUBTRACT',rr,M_(nt,'MULTIPLY',tt,.30)); wv=M_(nt,'SINE',M_(nt,'MULTIPLY',q,2*math.pi/.030)); en=M_(nt,'EXPONENT',M_(nt,'MULTIPLY',M_(nt,'MULTIPLY',q,q),-1/.045**2)); en=M_(nt,'MULTIPLY',en,M_(nt,'EXPONENT',M_(nt,'MULTIPLY',tt,-2.1))); en=M_(nt,'MULTIPLY',en,ramp(nt,tt,0,.05)); h=M_(nt,'MULTIPLY',wv,en); hsum=h if hsum is None else M_(nt,'ADD',hsum,h)
wn=Nn.new('ShaderNodeTexNoise'); wn.noise_dimensions='4D'; wn.inputs['Scale'].default_value=11; wn.inputs['Detail'].default_value=2; L.new(g.outputs['Position'],wn.inputs['Vector']); L.new(M_(nt,'MULTIPLY',tm.outputs[0],.7),wn.inputs['W'])
bp=Nn.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=1; bp.inputs['Distance'].default_value=1; L.new(M_(nt,'ADD',M_(nt,'MULTIPLY',hsum,.0011),M_(nt,'MULTIPLY',wn.outputs[0],.00055)),bp.inputs['Height'])
if b.inputs['Normal'].is_linked:
    n0=b.inputs['Normal'].links[0].from_socket; gb_=Nn.new('ShaderNodeBump'); gb_.inputs['Strength'].default_value=.6; gb_.inputs['Distance'].default_value=.0009; L.new(gr.outputs[0],gb_.inputs['Height']); L.new(n0,gb_.inputs['Normal']); n0=gb_.outputs[0]; mv=Nn.new('ShaderNodeMix'); mv.data_type='VECTOR'; L.new(PU,mv.inputs[0]); L.new(n0,mv.inputs[4]); L.new(bp.outputs[0],mv.inputs[5]); L.new(mv.outputs[1],b.inputs['Normal'])
else: L.new(bp.outputs[0],b.inputs['Normal'])
b.inputs['IOR'].default_value=1.55

wt,Nw,Lw=mat('水滴'); gb=Nw.new('ShaderNodeBsdfGlass'); gb.inputs['IOR'].default_value=1.33; gb.inputs['Roughness'].default_value=0; Lw.new(gb.outputs[0],Nw.new('ShaderNodeOutputMaterial').inputs[0])
bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=16,v_segments=10,radius=.0028); dm=D.meshes.new('水滴'); bm.to_mesh(dm); bm.free(); dm.materials.append(wt)
for p in dm.polygons: p.use_smooth=True
for i,(f0,dx,dy) in enumerate(DRIP):
    o=link(O.new('水滴%d'%i,dm)); o.scale=(.9,.9,1.5)
    for k in range(0,24):
        f=f0-23+k; t=k/30; z=2.92-.5*9.81*t*t if k<23 else -.03; o.location=(dx,dy,z)
        if f>=1: o.keyframe_insert('location',frame=f)
    H.linear(o)

sm_,Ns,Ls=mat('冰碴'); pb=Ns.new('ShaderNodeBsdfPrincipled'); pb.inputs['Base Color'].default_value=(.34,.34,.34,1); pb.inputs['Roughness'].default_value=.22; pb.inputs['Transmission Weight'].default_value=.55; pb.inputs['IOR'].default_value=1.31; Ls.new(pb.outputs[0],Ns.new('ShaderNodeOutputMaterial').inputs[0])
bm=bmesh.new(); cnt=0; ed=np.argwhere((lvl>.02)&(lvl<.12)&(XX>.3)&(XX<2.4)&(YY<-.9)); clus=[ed[R.randrange(len(ed))] for _ in range(7)]
while cnt<90:
    j,i=clus[int(R.random()**1.6*7)]; x=X0+i*st+R.gauss(0,.035); y=Y0+j*st+R.gauss(0,.035); s=.0015+.0075*R.random()**2.5; v=bmesh.ops.create_icosphere(bm,subdivisions=2,radius=s)['verts']; k=R.random()*99
    for q in v: n_=noise.noise(q.co/s*.9+V((k,0,0))); q.co*=1+.45*n_; q.co.z*=.6; q.co+=V((x,y,s*.32))
    cnt+=1
me=D.meshes.new('冰碴'); bm.to_mesh(me); bm.free(); me.materials.append(sm_); link(O.new('冰碴',me))

H.light('玻璃弹回来的太阳','SPOT',(3.1,-.45,1.35),to=(1.3,-1.8,0),energy=26,size=.004,color=(1,.72,.38)).data.spot_size=rad(50)

def breath(name,cx,cz,y,hx,hz,fog,drop,seed):
    m,Nn,L=mat(name); nt=m.node_tree; tc=Nn.new('ShaderNodeTexCoord'); P=tc.outputs['Object']; sp=Nn.new('ShaderNodeSeparateXYZ'); L.new(P,sp.inputs[0])
    n=Nn.new('ShaderNodeTexNoise'); n.noise_dimensions='4D'; n.inputs['W'].default_value=seed; n.inputs['Scale'].default_value=13; n.inputs['Detail'].default_value=8; n.inputs['Roughness'].default_value=.62; L.new(P,n.inputs['Vector'])
    r=M_(nt,'SQRT',M_(nt,'ADD',M_(nt,'POWER',M_(nt,'MULTIPLY',sp.outputs[0],.84),2),M_(nt,'POWER',M_(nt,'MULTIPLY',sp.outputs[2],1.16),2))); r=M_(nt,'ADD',r,M_(nt,'MULTIPLY_ADD',n.outputs[0],.10,-.05))
    A=Nn.new('ShaderNodeValue'); ksock(A.outputs[0],fog); B=Nn.new('ShaderNodeValue'); ksock(B.outputs[0],drop)
    ins=M_(nt,'SUBTRACT',A.outputs[0],r); film=ramp(nt,ins,-.012,.050,0,.36); film=M_(nt,'MULTIPLY',film,ramp(nt,ins,.045,.10,1,.80)); gn=Nn.new('ShaderNodeTexNoise'); gn.inputs['Scale'].default_value=420; gn.inputs['Detail'].default_value=2; L.new(P,gn.inputs['Vector']); film=M_(nt,'MULTIPLY',film,ramp(nt,gn.outputs[0],.32,.66,.55,1.15))
    w=Nn.new('ShaderNodeBsdfDiffuse'); tl=Nn.new('ShaderNodeBsdfTranslucent'); w.inputs[0].default_value=tl.inputs[0].default_value=(.60,.63,.66,1); mi=Nn.new('ShaderNodeMixShader'); L.new(w.outputs[0],mi.inputs[1]); L.new(tl.outputs[0],mi.inputs[2]); mm=Nn.new('ShaderNodeMixShader'); L.new(film,mm.inputs[0]); L.new(Nn.new('ShaderNodeBsdfTransparent').outputs[0],mm.inputs[1]); L.new(mi.outputs[0],mm.inputs[2]); sh=mm.outputs[0]
    wet=M_(nt,'SUBTRACT',B.outputs[0],r)
    for sc_,rmax,lo in((900,.40,.0),(430,.36,.45),(105,.30,.80)):
        vo=Nn.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value=sc_;
        if sc_<200: mq=Nn.new('ShaderNodeMapping'); mq.inputs['Scale'].default_value=(1,1,.42); L.new(P,mq.inputs[0]); L.new(mq.outputs[0],vo.inputs['Vector'])
        else: L.new(P,vo.inputs['Vector'])
        cs=Nn.new('ShaderNodeSeparateColor'); L.new(vo.outputs['Color'],cs.inputs[0])
        rd=M_(nt,'MULTIPLY',ramp(nt,cs.outputs[0],lo,1,0,rmax),ramp(nt,M_(nt,'SUBTRACT',wet,M_(nt,'MULTIPLY',cs.outputs[1],.035)),-.002,.012)); rd=M_(nt,'MULTIPLY',rd,ramp(nt,ins,.085,.020,.55,1) if sc_>200 else ramp(nt,sp.outputs[2],-.015,-.045))
        q=M_(nt,'DIVIDE',vo.outputs['Distance'],M_(nt,'MAXIMUM',rd,.001)); dome=M_(nt,'SQRT',M_(nt,'MAXIMUM',M_(nt,'SUBTRACT',1,M_(nt,'MULTIPLY',q,q)),0)); mk=M_(nt,'MULTIPLY',ramp(nt,q,1,.86),ramp(nt,rd,.03,.08))
        bp=Nn.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=1; bp.inputs['Distance'].default_value=.35/sc_; L.new(dome,bp.inputs['Height'])
        gl=Nn.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.03; gl.inputs[0].default_value=(1,1,1,1); L.new(bp.outputs[0],gl.inputs['Normal']); t2=Nn.new('ShaderNodeBsdfTransparent'); t2.inputs[0].default_value=(.62,.62,.62,1); fr=Nn.new('ShaderNodeMixShader'); L.new(ramp(nt,q,.0,1,.16,.75),fr.inputs[0]); L.new(t2.outputs[0],fr.inputs[1]); L.new(gl.outputs[0],fr.inputs[2])
        s2_=Nn.new('ShaderNodeMixShader'); L.new(mk,s2_.inputs[0]); L.new(sh,s2_.inputs[1]); L.new(fr.outputs[0],s2_.inputs[2]); sh=s2_.outputs[0]
    L.new(sh,Nn.new('ShaderNodeOutputMaterial').inputs[0]); ob=mesh(name,[(-hx,0,-hz),(hx,0,-hz),(hx,0,hz),(-hx,0,hz)],[(0,1,2,3)],m); ob.location=(cx-1.25,y-.03,cz); ob.parent=hinge; ob.visible_shadow=False; return ob
def puffs(L_,big):
    """render script"""
    A=[(1,-.09)]; B=[(1,-.09)]
    for i,(f,s) in enumerate(L_):
        nx_=L_[i+1][0] if i+1<len(L_) else 999
        for K,end,tail in((A,46,-.03),(B,88,-.07)):
            K+=[(f,max(K[-1][1] if f-K[-1][0]<3 else -.09,-.09) if i==0 else K[-1][1])]+[(f+7,big*s*.8),(f+14,big*s)]+([(f+20,big*s*.95)] if nx_>f+30 else [])
            t=min(f+end,nx_-2); K+=[(t,big*s+(tail-big*s)*(t-f-20)/(end-20))]
            if nx_>900: K+=[(t+30,-.09)]
    return A,B
a_,b_=puffs([(150,1),(192,.94),(231,.8)],.100); breath('哈气_门',1.565,1.545,.006,.215,.20,a_,b_,3)
a_,b_=puffs([(312,1)],.075); breath('哈气_把手',2.02,1.375,.0055,.09,.15,a_,b_,8)

m,Nn,L=mat('手机倒影'); nt=m.node_tree; tc=Nn.new('ShaderNodeTexCoord'); sp=Nn.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'],sp.inputs[0]); n=Nn.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=70; n.inputs['Detail'].default_value=5; L.new(tc.outputs['Object'],n.inputs['Vector'])
on=Nn.new('ShaderNodeValue'); LV=[(1,0),(168,0),(176,1),(236,1),(244,.3),(252,.3),(260,0),(N,0)]; ksock(on.outputs[0],LV)
v=M_(nt,'MULTIPLY',M_(nt,'MULTIPLY',ramp(nt,M_(nt,'ABSOLUTE',sp.outputs[0]),.024,.006),ramp(nt,M_(nt,'ABSOLUTE',sp.outputs[2]),.050,.018)),M_(nt,'MULTIPLY',on.outputs[0],ramp(nt,n.outputs[0],.28,.7,.3,1)))
e=Nn.new('ShaderNodeEmission'); e.inputs[0].default_value=(.60,.79,1,1); L.new(M_(nt,'MULTIPLY',v,.40),e.inputs[1]); a=Nn.new('ShaderNodeAddShader'); L.new(e.outputs[0],a.inputs[0]); L.new(Nn.new('ShaderNodeBsdfTransparent').outputs[0],a.inputs[1]); L.new(a.outputs[0],Nn.new('ShaderNodeOutputMaterial').inputs[0])
ph_=mesh('手机倒影',[(-.03,0,-.055),(.03,0,-.055),(.03,0,.055),(-.03,0,.055)],[(0,1,2,3)],m); ph_.visible_shadow=False
for f in range(1,N+1,3): ph_.location=(1.735+.010*nz(f,.03,41),.0045,1.435+.012*nz(f,.035,42)); ph_.rotation_euler=(0,.24+.10*nz(f,.025,43),0); ph_.keyframe_insert('location',frame=f); ph_.keyframe_insert('rotation_euler',frame=f)
pl=H.light('手机光','AREA',(1.78,-.24,1.36),(1.60,.02,1.52),energy=.25,size=.07,color=(.60,.79,1)); H.key(pl.data,'energy',[(f,.02+.23*v) for f,v in LV])

for i,n in enumerate(('价目表','价目表.001','价目表.002')):
    ob=O[n]; me=ob.data; X_=[v.co.x for v in me.vertices]; Z_=[v.co.z for v in me.vertices]; ax_=2 if max(Z_)-min(Z_)>.3 else 1
    ob.shape_key_add(name='Basis'); C=[v.co[ax_] for v in me.vertices]; lo,hi=min(C),max(C); wl,wh=min(X_),max(X_); I=ob.matrix_world.to_3x3().inverted(); inv=I@V((0,-1,0)); up=I@V((0,0,1))
    for side in(0,1):
        k=ob.shape_key_add(name='掀%d'%side)
        for v in me.vertices:
            t=max(0,1-(v.co[ax_]-lo)/((hi-lo)*.42)); s=(v.co.x-wl)/(wh-wl); s=s if side else 1-s; a=t*t*max(0,s*1.3-.3); k.data[v.index].co=v.co+inv*(.055*a)+up*(.014*a*a)
        for f in range(1,N+1,3): g_=.45+.9*nz(f,.045,i*3+side)+.5*nz(f,.16,i*3+side+9); k.value=max(0,min(1,g_*g_*1.4)); k.keyframe_insert('value',frame=f)
    ss=ob.modifiers.new('细分','SUBSURF'); ss.levels=ss.render_levels=2; ss.boundary_smooth='PRESERVE_CORNERS'
    for p in me.polygons: p.use_smooth=True

bpy.context.view_layer.update(); hv=[leaf.matrix_world@leaf.data.vertices[i].co for p in leaf.data.polygons if leaf.material_slots[p.material_index].material.name.startswith('镀铬') for i in p.vertices]
hx=sum(v.x for v in hv)/len(hv); print('PV 把手',[[round(q(v[i] for v in hv),3) for q in(min,max)] for i in range(3)]); HD=V((hx,-.075,1.20))
pos=[(1,(1.22,-2.78,.70)),(45,(1.27,-2.70,.70)),(84,(1.32,-2.52,.80)),(112,(1.36,-1.98,1.22)),(132,(1.42,-1.62,1.46)),(156,(1.86,-1.02,1.545)),(190,(1.84,-.90,1.55)),(228,(1.82,-.86,1.55)),
     (250,(1.90,-.90,1.50)),(272,(2.02,-.70,1.42)),(286,(1.98,-.84,1.44)),(302,(1.90,-1.06,1.47)),(318,(1.93,-1.00,1.46)),(342,(2.02,-.72,1.41)),(360,(2.05,-.62,1.385))]
look=[(1,(1.24,-1.88,0)),(45,(1.30,-1.80,0)),(80,(1.25,-1.55,.06)),(110,(.72,-.20,1.12)),(132,(.68,0,1.46)),(158,(1.54,0,1.53)),(190,(1.58,0,1.535)),(228,(1.60,0,1.53)),
     (250,(1.90,-.03,1.34)),(272,HD+V((-.03,0,.0))),(286,HD+V((-.04,0,.01))),(302,HD+V((-.07,0,.03))),(318,HD+V((-.06,0,.02))),(342,HD+V((-.03,0,0))),(360,HD+V((-.02,0,-.01)))]
cam=H.camera(N,pos,look,lens=[(1,50),(84,50),(132,48),(158,62),(250,60),(360,64)],shake=.9,seed=5)
ph=0; prev=None
for f in range(1,N+1):
    p=H.mono(pos,f); v=0 if prev is None else (p-prev).length*30; prev=p; k=min(1,v/1.0); ph+=math.pi*2*(.55+.45*k)/30*1.6
    cam.delta_location=(.007*k*math.sin(ph/2),.003*k*math.sin(ph/2+1),.012*k*math.sin(ph)); cam.keyframe_insert('delta_location',frame=f)
H.linear(cam); H.exposure([(1,.6),(N,.6)])
LK.wear(.6,skip=('哈气','手机','招牌','冰碴','人行道','OPEN','灯'))
E_=V((1.47,.006,1.56))
img_=lambda f:V((1.0,0,0))
LK.camera(cam,focus=[(1,(1.28,-1.80,-.45)),(70,(1.30,-1.80,-.45)),(104,(.75,-.1,1.2)),(132,(.68,0,1.46)),(156,E_),(234,E_),(262,HD),(N,HD)],depth=.10,frames=(1,N))

T.narr('Wilson Peralta 站在一家美甲店门口，已经站了20分钟。',18,146)
T.speak('Wilson','小雨小姐，她就在里面，我该说什么？',en="Miss Xiaoyu? She's in there. What do I say?",start=178,dur=106,end=292).leave(292)
T.finish(cam)
