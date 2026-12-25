"""render script"""
import sys,os; R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0,R+'/cluster/lib'); from dress19 import *; import look
S=begin('19-01'); switch(19,'外前'); END=S.frame_end; GZ=-.03; D=bpy.data; pi=math.pi
rnd=random.Random(1901); COL=S.collection
exp=math.exp
T_BURST=1.8
T_SL,D_SL=4.12,.93
TY0,TY1=56.75,60.42; TX0,TX1=.02,-.10

for n in('软帘1.5','西门牌','出口牌'):
    if n in D.objects: D.objects[n].hide_render=True
for n in('Benny摊','Benny隔板','冷风机','墙上东西','金枪鱼台','旗鱼台','碎冰筐_枪坑','警戒带','龙虾_爬','撞翻的空箱','坐的鱼箱_19场','白大褂铺车','叉车','分镜机位','市场圆钟','龙虾箱'):
    if n in D.collections: show(n,False)
for o in list(D.collections['码箱'].objects)+list(D.collections['地上东西'].objects)+list(D.collections['灯_吊灯'].objects):
    if o.location.y<14: o.hide_render=True

def node(nt,t,**k):
    n=nt.nodes.new(t)
    for a,b in k.items(): setattr(n,a,b)
    return n
def linear(o,path=None):
    for fc in fcurves(o):
        if path and fc.data_path!=path: continue
        for k in fc.keyframe_points: k.interpolation='LINEAR'
def const(o,path):
    for fc in fcurves(o):
        if fc.data_path==path:
            for k in fc.keyframe_points: k.interpolation='CONSTANT'
def born(o,f):
    """render script"""
    o.hide_render=True; o.keyframe_insert('hide_render',frame=0); o.hide_render=False; o.keyframe_insert('hide_render',frame=max(1,int(f))); const(o,'hide_render')
def smooth(a,b,x):
    x=min(1,max(0,(x-a)/(b-a))); return x*x*(3-2*x)

wet=mat('压实湿冰',(.035,.034,.036),.12,coat=.6,bump=.25,scale=30)
snowm=mat('翻起的雪',(.72,.74,.78),.75,bump=.6,scale=90)
steel=mat('镀锌钢',(.42,.44,.46),.38,1.,bump=.15,scale=25)
black=mat('保险杠黑塑料',(.012,.012,.013),.45,bump=.2,scale=120)
rubber=mat('轮胎',(.01,.01,.01),.8,bump=.3,scale=60)
under=mat('底盘锈泥',(.03,.024,.02),.85,bump=.5,scale=18)
SC=[]
for i,(c,r) in enumerate((((.86,.88,.9),.12),((.75,.82,.88),.18),((.9,.82,.8),.15))):
    m=mat(f'鱼鳞{i}',c,r,.92,coat=1.); SC.append(m)

def pvc():
    m=D.materials.new('PVC门帘'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); L=nt.links
    out=node(nt,'ShaderNodeOutputMaterial'); mx=node(nt,'ShaderNodeMixShader'); mx2=node(nt,'ShaderNodeMixShader')
    tr=node(nt,'ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.80,.90,.90,1)
    tl=node(nt,'ShaderNodeBsdfTranslucent'); df=node(nt,'ShaderNodeBsdfDiffuse'); add=node(nt,'ShaderNodeMixShader'); add.inputs[0].default_value=.45
    gl=node(nt,'ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.16; fr=node(nt,'ShaderNodeFresnel'); fr.inputs[0].default_value=1.45
    uv=node(nt,'ShaderNodeTexCoord'); sep=node(nt,'ShaderNodeSeparateXYZ'); L.new(uv.outputs['UV'],sep.inputs[0]); oi=node(nt,'ShaderNodeObjectInfo')
    ad=node(nt,'ShaderNodeVectorMath'); ad.operation='ADD'; L.new(uv.outputs['UV'],ad.inputs[0]); L.new(oi.outputs['Random'],ad.inputs[1]); yel=node(nt,'ShaderNodeValToRGB'); yel.color_ramp.elements[0].color=(.66,.60,.38,1); yel.color_ramp.elements[1].color=(.74,.76,.66,1); L.new(oi.outputs['Random'],yel.inputs[0]); L.new(yel.outputs[0],tr.inputs[0])
    mp=node(nt,'ShaderNodeMapping'); mp.inputs['Scale'].default_value=(26,1.6,1); L.new(ad.outputs[0],mp.inputs[0])
    n1=node(nt,'ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=5; n1.inputs['Detail'].default_value=9; L.new(mp.outputs[0],n1.inputs['Vector'])
    mp2=node(nt,'ShaderNodeMapping'); mp2.inputs['Scale'].default_value=(2.2,16,1); L.new(ad.outputs[0],mp2.inputs[0])
    n2=node(nt,'ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=2.2; n2.inputs['Detail'].default_value=7; L.new(mp2.outputs[0],n2.inputs['Vector'])
    r1=node(nt,'ShaderNodeMapRange'); r1.inputs[1].default_value=.46; r1.inputs[2].default_value=.72; r1.inputs[3].default_value=.34; r1.inputs[4].default_value=.75; L.new(n1.outputs[0],r1.inputs[0])

    ru=node(nt,'ShaderNodeValToRGB'); e=ru.color_ramp.elements; e[0].position=0; e[0].color=(.85,.85,.85,1); e[1].position=1; e[1].color=(.12,.12,.12,1)
    for p,v in((.07,.7),(.13,.38),(.28,.55),(.45,.42),(.6,.16)): q=e.new(p); q.color=(v,v,v,1)
    L.new(sep.outputs['Y'],ru.inputs[0])
    mu=node(nt,'ShaderNodeMath'); mu.operation='MULTIPLY_ADD'; L.new(ru.outputs[0],mu.inputs[0]); L.new(n2.outputs[0],mu.inputs[1]); L.new(r1.outputs[0],mu.inputs[2]); mu.use_clamp=True
    mm=node(nt,'ShaderNodeMath'); mm.operation='MULTIPLY'; mm.inputs[1].default_value=.86; L.new(mu.outputs[0],mm.inputs[0])
    dirt=node(nt,'ShaderNodeValToRGB'); e=dirt.color_ramp.elements; e[0].position=.0; e[0].color=(.20,.18,.14,1); e[1].position=.22; e[1].color=(.66,.63,.48,1); L.new(sep.outputs['Y'],dirt.inputs[0])
    for x in(tl,df): L.new(dirt.outputs[0],x.inputs[0])
    L.new(df.outputs[0],add.inputs[1]); L.new(tl.outputs[0],add.inputs[2])
    L.new(mm.outputs[0],mx.inputs[0]); L.new(tr.outputs[0],mx.inputs[1]); L.new(add.outputs[0],mx.inputs[2])
    L.new(fr.outputs[0],mx2.inputs[0]); L.new(mx.outputs[0],mx2.inputs[1]); L.new(gl.outputs[0],mx2.inputs[2]); L.new(mx2.outputs[0],out.inputs[0]); return m
PV=pvc(); HT=4.52; NS=17; SEG=26; YC=48.02
ice=mat('帘脚冰',(.72,.80,.86),.10,ior=1.31,bump=.5,scale=60); ice.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value=.55
rust=mat('帘轨锈钢',(.16,.12,.09),.6,.8,bump=.4,scale=40)
box('帘轨',(0,YC,HT+.02),(6.5,.05,.07),rust)
for i in range(27): box(f'帘夹{i}',(-3.12+i*.24+rnd.uniform(-.02,.02),YC+.035,HT-.02),(.05,.012,.075),rust,.002,(0,rnd.uniform(-.09,.09),0))
KICK=[(T_BURST,1.22,1.05)]
GAP={1:.26,2:.10,4:1.15,6:.20,9:.34,12:.12,13:.62,15:.24}
for i in range(NS):
    r=random.Random(100+i); x=-3.02+i*.377+r.uniform(-.05,.05); w=r.choice((.40,.40,.44,.36)); L0=HT+.03-GAP.get(i,.05+r.uniform(0,.05)); curl=r.uniform(-.09,.12); slant=r.uniform(-.03,.05); lean=r.uniform(-.012,.012)
    if i==7: continue
    V=[];F=[];MI=[];UV=[]
    for k in range(SEG+1):
        s=k/SEG
        for a in range(7):
            u=a/6-.5; tear=(.035*math.sin(a*2.3+i)+slant*u*2 if k==SEG else 0); V.append((u*w+lean*s*L0,.035*math.cos(u*2.6)*(.3+.7*s)-.03+curl*s**3*(u*2)**2+.018*math.sin(s*9+i)*s,-L0*s+tear)); UV.append((u+.5,1-s))
    for k in range(SEG):
        for a in range(6): q=k*7+a; F.append((q,q+1,q+8,q+7)); MI.append(0)
    for c in range(int(w/.028)):
        u=(c+r.uniform(.1,.9))/(w/.028)-.5; hh=r.random()**2*.13+.02; rr=r.uniform(.007,.017); z0=-L0+r.uniform(-.01,.10)*r.random(); b=len(V); yb=.035*math.cos(u*2.6)-.03+curl*(u*2)**2+.018*math.sin(9+i)
        for t_,q_ in((-.5,.35),(-.15,.9),(.1,1.),(.45,.62),(.8,.3),(1.,.04)):
            for a in range(6): V.append((u*w+lean*L0+rr*q_*1.5*math.cos(a*pi/3+c),yb+rr*q_*math.sin(a*pi/3+c),z0-hh*t_)); UV.append((u+.5,.0))
        for t_ in range(5):
            for a in range(6): F.append((b+t_*6+a,b+t_*6+(a+1)%6,b+t_*6+6+(a+1)%6,b+t_*6+6+a)); MI.append(1)
    o=mesh(f'帘{i:02d}',V,F,PV,smooth=True,loc=(x,YC+(.022 if i%2 else -.010)+r.uniform(-.006,.006),HT)); o.data.materials.append(ice); o.data.polygons.foreach_set('material_index',MI); uvl=o.data.uv_layers.new(name='UV')
    for li,l in enumerate(o.data.loops): uvl.data[li].uv=UV[l.vertex_index]
    o.shape_key_add(name='Basis')
    for nm,fn in(('弯',lambda s:s*s-.55*s),('抖',lambda s:math.sin(s*2.5*pi)*s),('拧',None)):
        kb=o.shape_key_add(name=nm); kb.slider_min=-3; kb.slider_max=3
        for vi,v in enumerate(o.data.vertices):
            s=-v.co.z/L0; kb.data[vi].co=v.co+(Vector((0,fn(s),0)) if fn else Vector((0,v.co.x*s*1.4,0)))
    K=o.data.shape_keys; per=3.1+r.uniform(-.25,.25); ph=r.uniform(0,6)
    for f in range(0,END+3):
        t=f/30; th=.022*math.sin(t*1.7+i*.45)+.012*math.sin(t*2.9+ph); bend=.05*math.sin(t*2.1+i*.5); fl=.012*math.sin(t*7+ph); tw=.10*math.sin(t*1.3+ph)
        for ti,am,wd in KICK:
            A=am*exp(-(abs(x-(-.1 if ti<3 else -.7))/wd)**2*.55)*(1+.12*math.sin(i*2.7)); q=t-ti-abs(x)*.045
            if q>0:
                up=min(1,q/.17); up=up*(2-up); d=exp(-q/5.2); th+=A*up*d*math.cos(2*pi*max(0,q-.17)/per)
                bend+=A*(-1.3*math.sin(2*pi*q/.95)*exp(-q/.7)); fl+=A*.42*math.sin(2*pi*q/.33+i)*exp(-q/.55); tw+=A*.9*math.sin(2*pi*q/.8+ph)*exp(-q/1.1)
        o.rotation_euler=(max(-.55,th),0,0); o.keyframe_insert('rotation_euler',index=0,frame=f)
        for kb,v in zip(K.key_blocks[1:],(bend,fl,tw)): kb.value=v; kb.keyframe_insert('value',frame=f)
    linear(o); linear(K)

def disc(name,r,m,n=9,cup=.18):
    V=[(0,0,-cup*r)]+[(r*math.cos(2*pi*i/n)*(1+.10*math.sin(3*i)),r*.86*math.sin(2*pi*i/n),0) for i in range(n)]; me=D.meshes.new(name); me.from_pydata(V,[],[(0,1+i,1+(i+1)%n) for i in range(n)]); me.materials.append(m)
    for p in me.polygons:p.use_smooth=True
    return me
SCALE=[disc(f'鳞{i}',.013+.0045*i,SC[i%3]) for i in range(4)]
def lump(name,r,seed):
    q=random.Random(seed); V=[Vector(v).normalized()*r*q.uniform(.6,1.25) for v in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1),(1,1,1),(-1,1,1),(1,-1,1),(-1,-1,1),(1,1,-1),(-1,1,-1),(1,-1,-1),(-1,-1,-1))]
    import bmesh; b=bmesh.new(); [b.verts.new(v) for v in V]; bmesh.ops.convex_hull(b,input=b.verts); me=D.meshes.new(name); b.to_mesh(me); b.free(); me.materials.append(snowm); return me
LUMP=[lump(f'雪粒{i}',.006+.007*i,i) for i in range(4)]
def fly(me,p,v,t0,q,drag=.0,g=9.8,ground=GZ+.004,flat=True,spin=16,vis0=True):
    """render script"""
    o=D.objects.new('fly',me); COL.objects.link(o); p=Vector(p); v=Vector(v); h=max(.02,p.z-ground); T_=(v.z+math.sqrt(v.z*v.z+2*g*h))/g; f0=1+t0*30; n=max(3,min(9,int(T_*30/4)+2))
    k=drag; X=lambda t:(1-exp(-k*t))/k if k else t
    e0=Euler([q.uniform(0,6.3) for _ in range(3)]); ax=[q.uniform(-spin,spin) for _ in range(3)]
    for i in range(n+1):
        t=T_*i/n; o.location=(p.x+v.x*X(t),p.y+v.y*X(t),max(ground,p.z+v.z*t-g*t*t/2)); o.keyframe_insert('location',frame=f0+t*30)
        o.rotation_euler=[e0[a]+ax[a]*t for a in range(3)]
        if i==n and flat: o.rotation_euler=[2*pi*round(o.rotation_euler[a]/2/pi)+q.uniform(-.28,.28) for a in(0,1)]+[o.rotation_euler[2]]
        o.keyframe_insert('rotation_euler',frame=f0+t*30)
    linear(o); born(o,math.floor(f0)); return o
q=random.Random(7)
for i in range(2400):
    a=q.gauss(0,.30); sp=q.uniform(3.5,11.5); up=q.uniform(.6,5.2)
    fly(SCALE[int(q.random()**1.4*4)],(q.gauss(-.05,.55),YC+.15,q.uniform(.5,2.3)),(sp*math.sin(a)+.2,sp*math.cos(a),up),T_BURST+.05+q.expovariate(5.5),q,drag=.35,g=8.2,spin=26)
def splash(c,t,n,pw=2.4,rad=.3,seed=0):
    q=random.Random(seed+n)
    for i in range(n):
        a=q.uniform(0,2*pi); s=pw*q.uniform(.25,1); fly(LUMP[int(q.random()**1.8*4)],(c[0]+rad*q.uniform(-1,1),c[1]+.12*q.uniform(-1,1),GZ+.02),(s*math.cos(a)*.8,s*math.sin(a)*.8+.3,s*q.uniform(.5,1.35)),t+q.uniform(0,.03),q,flat=False,spin=9)

def sole(name):
    def ring(cx,cy,a,b,n,off,z,sq=0): return [Vector((cx+(a+off)*math.cos(2*pi*i/n)*(1+sq*math.sin(2*pi*i/n)),cy+(b+off)*math.sin(2*pi*i/n),z)) for i in range(n)]
    V=[];F=[];M=[];N=28; q=random.Random(name)
    for cx,cy,a,b,sq in((0,.075,.046,.105,.10),(0,-.105,.034,.040,0)):
        rows=[ring(cx,cy,a,b,N,o,z,sq) for o,z in((-.006,.0035),(0,.004),(.006,.013),(.013,.019),(.024,.010),(.045,.0005))]; s=len(V)
        for ri,rw in enumerate(rows):
            for i,v in enumerate(rw):
                if ri>2: v=v+Vector((q.uniform(-.006,.006),q.uniform(-.006,.006),q.uniform(-.004,.005)*(ri<5)))
                V.append(v)
        F.append(tuple(range(s,s+N))); M.append(0)
        for r in range(5):
            for i in range(N): F.append((s+r*N+i,s+r*N+(i+1)%N,s+(r+1)*N+(i+1)%N,s+(r+1)*N+i)); M.append(0 if r<1 else 1)
    me=D.meshes.new(name); me.from_pydata(V,[],F); me.materials.append(wet); me.materials.append(snowm); me.polygons.foreach_set('material_index',M); me.polygons.foreach_set('use_smooth',[True]*len(F)); return me
SOLE=sole('鞋印L'); q=random.Random(3)
STEP=[]; t=1.97; y=49.0; sd=1
for k in range(11):
    STEP.append((t,.02+sd*(.11+.004*k)+.10*math.sin(y*.8)*(1-k/11),y,sd,k)); t+=.33-.019*k; y+=.78-.006*k; sd=-sd
for t,x,y,sd,k in STEP:
    o=D.objects.new(f'脚印{k}',SOLE); COL.objects.link(o); o.location=(x,y,GZ); o.rotation_euler=(0,0,sd*-(.12+.02*k)+q.uniform(-.1,.1)); f=sec(t)
    ln=1.08*(1+.05*max(0,k-6))
    for ff,z in((f-1,.02),(f+1,1.25),(f+4,1)): o.scale=(1.08*sd,ln,z); o.keyframe_insert('scale',frame=ff)
    linear(o); born(o,f); splash((x,y+.05),t,20+3*k,1.8+.13*k,.06,seed=k)

def slide(u): return 1-(1-min(1,max(0,u)))**2.15
NX,NY=150,360; X0,X1,Y0,Y1=-1.12,1.0,56.2,61.25; KD=.135; NSTG=15
nz=lambda x,y,k,o=0: noise.noise(Vector((x*k+3.1,y*k+o,.7)))
def cx(y): u=(y-TY0)/(TY1-TY0); return TX0+(TX1-TX0)*u+.035*math.sin(u*4.2)
def height(x,y,s,grow):
    """render script"""
    edge=min((x-X0)/.35,(X1-x)/.35,(y-Y0)/.5,(Y1-y)/.45); cov=smooth(-.05,.55,edge*.9+.55*nz(x,y,2.1)+.25*nz(x,y,6))
    h=.026+.012*nz(x,y,3)+.006*nz(x,y,11)+.003*nz(x,y,34); h=h*cov-.006*(1-cov)
    if s<=TY0: return h
    pile=0
    for sd in(-1,1):
        ya=min(y,s); d=abs(x-cx(ya)-sd*KD); e=y-s; w=.062+.008*nz(x*0+sd,y,5)
        if e<0:
            fade=smooth(TY0-.02,TY0+.25,y); inn=1-smooth(w-.012,w+.012,d); h=h*(1-inn*fade)+(.0022+.0016*nz(x,y,40))*inn*fade
            b=math.exp(-((d-w-.032)/.024)**2); h+=fade*b*(.020+.016*nz(x,y,9)+.012*nz(x,y,24))*(1 if cov>.2 else .5)
        g=grow; r=math.hypot((x-cx(s)-sd*KD)/1.15,(e-.055)/.8); pile=max(pile,g*.082*math.exp(-(r/.085)**2)*(1+.55*nz(x,y,13)+.35*nz(x,y,29)))
    e=y-s; ridge=grow*.050*math.exp(-((e-.075-.25*(x-cx(s))**2)/.042)**2)*math.exp(-((x-cx(s))/.25)**4)*(1+.6*nz(x,y,15)+.35*nz(x,y,33))
    return max(h,0 if e>.0 else h)+max(pile,ridge) if e>-.10 else h+max(0,pile*.6)
XS=[X0+(X1-X0)*i/(NX-1) for i in range(NX)]; YS=[Y0+(Y1-Y0)*j/(NY-1) for j in range(NY)]
def state(k):
    u=k/NSTG; s=TY0+(TY1-TY0)*slide(u) if k else -1; g=.25+.75*slide(u)
    return [height(x,y,s,g) for y in YS for x in XS]
V0=state(0); F=[(j*NX+i,j*NX+i+1,(j+1)*NX+i+1,(j+1)*NX+i) for j in range(NY-1) for i in range(NX-1)]
def snowpatch():
    m=mat('薄雪',(.62,.65,.70),.62,bump=.35,scale=160); nt=m.node_tree; b=nt.nodes['Principled BSDF']; g=node(nt,'ShaderNodeNewGeometry'); sp=node(nt,'ShaderNodeSeparateXYZ'); nt.links.new(g.outputs['Position'],sp.inputs[0])
    n=node(nt,'ShaderNodeTexNoise'); n.inputs['Scale'].default_value=9; n.inputs['Detail'].default_value=7; nt.links.new(g.outputs['Position'],n.inputs['Vector'])
    a=node(nt,'ShaderNodeMath',operation='MULTIPLY_ADD'); a.inputs[1].default_value=.010; a.inputs[2].default_value=GZ+.001; nt.links.new(n.outputs[0],a.inputs[0])
    mr=node(nt,'ShaderNodeMath',operation='SUBTRACT'); nt.links.new(sp.outputs['Z'],mr.inputs[0]); nt.links.new(a.outputs[0],mr.inputs[1])
    rp=node(nt,'ShaderNodeMapRange'); rp.inputs[1].default_value=0; rp.inputs[2].default_value=.006; nt.links.new(mr.outputs[0],rp.inputs[0])
    dirt=node(nt,'ShaderNodeMix',data_type='RGBA'); dirt.inputs[6].default_value=(.36,.34,.32,1); dirt.inputs[7].default_value=(.74,.77,.82,1); r2=node(nt,'ShaderNodeMapRange'); r2.inputs[1].default_value=.35; r2.inputs[2].default_value=.6; nt.links.new(n.outputs[0],r2.inputs[0]); nt.links.new(r2.outputs[0],dirt.inputs[0])
    mx=node(nt,'ShaderNodeMix',data_type='RGBA'); mx.inputs[6].default_value=(.022,.022,.025,1); nt.links.new(rp.outputs[0],mx.inputs[0]); nt.links.new(dirt.outputs[2],mx.inputs[7]); nt.links.new(mx.outputs[2],b.inputs['Base Color'])
    rr=node(nt,'ShaderNodeMapRange'); rr.inputs[3].default_value=.07; rr.inputs[4].default_value=.68; nt.links.new(rp.outputs[0],rr.inputs[0]); nt.links.new(rr.outputs[0],b.inputs['Roughness'])
    b.inputs['Subsurface Weight'].default_value=.12; b.inputs['Subsurface Radius'].default_value=(.01,.012,.015); return m
patch=mesh('滑痕雪',[(XS[i%NX],YS[i//NX],GZ+h) for i,h in enumerate(V0)],F,snowpatch(),smooth=True)
patch.shape_key_add(name='Basis'); f0=1+T_SL*30
for k in range(1,NSTG+1):
    kb=patch.shape_key_add(name=f's{k}'); st=state(k); co=[]
    for i,h in enumerate(st): co+=[XS[i%NX],YS[i//NX],GZ+h]
    kb.data.foreach_set('co',co); f=f0+D_SL*30*k/NSTG; w=D_SL*30/NSTG
    for ff,v in((f-w,0),(f,1))+(((f+w,0),) if k<NSTG else ()): kb.value=v; kb.keyframe_insert('value',frame=ff)
linear(patch.data.shape_keys)
def kpos(u): y=TY0+(TY1-TY0)*slide(u); return Vector((cx(y),y))
for i in range(15):
    u=i/15; c=kpos(u); v=(1-u)**1.15
    q=random.Random(500+i)
    for sd in(-1,1):
        for _ in range(int(9+22*v)):
            a=q.gauss(0,.55); sp=(1.0+3.2*v)*q.uniform(.4,1); fly(LUMP[int(q.random()**2*4)],(c.x+sd*KD+q.uniform(-.05,.05),c.y+.05,GZ+.03),(sp*math.sin(a)+sd*.5*v,sp*math.cos(a),q.uniform(.4,1.9)*(.5+v)),T_SL+D_SL*u,q,flat=False,spin=9)
q=random.Random(41); END2=kpos(1)
for i in range(150):
    u=q.uniform(0,1.05); c=kpos(u); sp=2.6*(1-min(1,u))**1.1+q.uniform(.1,.7); a=q.gauss(0,.6)
    fly(SCALE[int(q.random()**2*4)],(c.x+q.gauss(0,.14),c.y-.1,q.uniform(.15,.8)),(sp*math.sin(a),sp*math.cos(a),q.uniform(-.2,1.3)),T_SL+D_SL*min(1,u)+q.uniform(0,.35),q,drag=.5,g=6.5,spin=22,ground=GZ+.006)
for i in range(46):
    fly(SCALE[int(q.random()*3)],(END2.x+q.gauss(0,.2),END2.y+q.uniform(-.05,.1),q.uniform(.3,1.1)),(q.gauss(-.05,.22),q.uniform(.05,.55),q.uniform(0,.8)),5.0+q.random()**2*1.6,q,drag=.9,g=5.0,spin=18,ground=GZ+.006)

def horn():
    m=mat('牛角扣',(.05,.028,.016),.2,coat=.7,bump=.08,scale=300); nt=m.node_tree; b=nt.nodes['Principled BSDF']; tc=node(nt,'ShaderNodeTexCoord'); mp=node(nt,'ShaderNodeMapping'); mp.inputs['Scale'].default_value=(40,160,40); w=node(nt,'ShaderNodeTexNoise'); w.inputs['Scale'].default_value=1; w.inputs['Detail'].default_value=5; cr=node(nt,'ShaderNodeValToRGB'); e=cr.color_ramp.elements; e[0].position=.35; e[0].color=(.02,.010,.006,1); e[1].position=.7; e[1].color=(.30,.17,.085,1)
    nt.links.new(tc.outputs['Object'],mp.inputs[0]); nt.links.new(mp.outputs[0],w.inputs['Vector']); nt.links.new(w.outputs[0],cr.inputs[0]); nt.links.new(cr.outputs[0],b.inputs['Base Color']); return m
Rb=.0175; hm=horn(); but=lathe('扣子',[(0,-.0018),(.013,-.0020),(.0160,-.0012),(Rb,.0004),(.0170,.0022),(.0155,.0028),(.0135,.0022),(.0125,.0008),(.0,.0004)],hm,n=48)
hol=mat('扣眼',(.002,.002,.002),.9); thr=mat('线头',(.03,.03,.035),.9)
for a in range(4):
    h=lathe('扣眼',[(0,.00055),(.0017,.00055),(.0019,.0012),(.0023,.0010)],hol,n=14); h.parent=but; h.location=(.0036*math.cos(a*pi/2+.78),.0036*math.sin(a*pi/2+.78),0.0001)
for a,(dx,dy) in enumerate(((.012,.006),(-.010,.009),(.005,-.013))):
    c=D.curves.new('线','CURVE'); c.dimensions='3D'; c.bevel_depth=.00033; c.materials.append(thr); sp=c.splines.new('BEZIER'); sp.bezier_points.add(3)
    for bp,(x,y,z) in zip(sp.bezier_points,((.0025*(1 if dx>0 else -1),.0025,.0008),(dx*.4,dy*.5,.006),(dx,dy,.0055),(dx*1.4,dy*1.1,.002+.003*a))): bp.co=(x,y,z); bp.handle_left_type=bp.handle_right_type='AUTO'
    o=D.objects.new('线',c); COL.objects.link(o); o.parent=but
BP=Vector((.13,60.80)); but.rotation_mode='QUATERNION'
tb0,tb1,tb2=4.72,5.22,7.35; qb=None
for f in range(int(tb0*30),int(tb2*30)+3):
    t=f/30
    if t<tb1:
        u=(t-tb0)/(tb1-tb0); a=Vector((.10,60.05)).lerp(BP+Vector((0,-.02)),u); z=GZ+.30*(1-u)+.34*4*u*(1-u)*.6+Rb; Q=Euler((14*u,3*u,9*u)).to_quaternion(); p=Vector((a.x,a.y,z)); Q1=Q
    else:
        u=min(1,(t-tb1)/(tb2-tb1)); th=1.25*(1-u)**.62; ph=9*(t-tb1)+13*u**3*(tb2-tb1); r_=.045*(1-u)**1.4; c=BP+Vector((r_*math.cos(ph*.35),r_*math.sin(ph*.35)))
        Q=Euler((0,0,ph)).to_quaternion()@Euler((th,0,0)).to_quaternion()@Euler((0,0,-ph*.86)).to_quaternion(); p=Vector((c.x,c.y,GZ+.0025+Rb*math.sin(th)))
    if qb and qb.dot(Q)<0: Q.negate()
    qb=Q; but.location=p; but.rotation_quaternion=Q; but.keyframe_insert('location',frame=f+1); but.keyframe_insert('rotation_quaternion',frame=f+1)
linear(but)
for o in [but]+list(but.children): born(o,int(tb0*30)+1)

box('保险杠',(-.5,63.98,.50),(1.95,.20,.24),black,.05); box('保险杠下唇',(-.5,63.95,.345),(1.7,.14,.06),black,.02); box('车牌框',(-.5,63.87,.50),(.33,.012,.17),steel,.004)
box('水箱护板',(-.5,64.6,.36),(1.3,.95,.03),under,.01); box('横梁',(-.5,65.15,.33),(1.5,.12,.10),under,.02); box('发动机罩底',(-.5,65.6,.55),(1.9,3.2,.03),under)
for x in(-1.34,.34):
    w=lathe('前轮',[(.18,-.11),(.30,-.115),(.335,-.09),(.345,-.05),(.345,.05),(.335,.09),(.30,.115),(.18,.11)],rubber,loc=(x,65.0,GZ+.335)); w.rotation_euler=(0,pi/2,0)
q=random.Random(9)
for i in range(7):
    x=-1.25+i*.25+q.uniform(-.08,.08); l=q.uniform(.04,.12); lathe('冰溜',[(.009,0),(.007,-l*.5),(.0015,-l)],mat('冰',(.9,.95,1),.05,trans=1.,ior=1.31) if 'ICE' not in globals() else ICE,loc=(x,63.90,.318),n=10); ICE=D.materials['冰']

lot(S,skip=('windows','cars','trucks','cones','door')); grade(S,'lot')
for n in('门里漏光','壁灯1'): D.objects[n].hide_render=True
look.lowkey(key=(),fill=.10)
for n in('钠灯0',): D.objects[n].data.energy*=2.2
dl=light('门里主光','AREA',(0,45.6,2.0),520,(.80,.92,1.),5.8,at=(0,60,.6)); dl.data.shape='RECTANGLE'; dl.data.size_y=3.4; dl.data.spread=2.4
look.haze(.0055,((-9,44,-.02),(9,66,6.5)),color=(.93,.95,1),aniso=.6)

snow((0,57.5,GZ),(22,17,7),5200,1.15,(.42,.16),(.003,.007),seed=191)

TP=Vector((-1.35,62.75,1.42))
def track(t):
    """render script"""
    if t<STEP[0][0]: return Vector((0,48.6,1.1))
    for a,b in zip(STEP,STEP[1:]):
        if a[0]<=t<b[0]: u=(t-a[0])/(b[0]-a[0]); y=a[2]+(b[2]-a[2])*u; return Vector((.02,y,1.0*(1-smooth(49,55,y))))
    if t<T_SL: u=(t-STEP[-1][0])/(T_SL-STEP[-1][0]); return Vector((.02,STEP[-1][2]+(TY0-STEP[-1][2])*min(1,max(0,u)),0))
    c=kpos((t-T_SL)/D_SL); return Vector((c.x,c.y+.08,0))
BUT3=Vector((.05,60.62,0))
def aimat(t):
    A=Vector((3.6,48.3,1.7)); B=Vector((2.9,48.3,1.2))
    if t<T_BURST+.13: return A.lerp(B,smooth(.6,1.8,t))
    if t<5.6:
        c=track(t-.17); w=smooth(T_BURST+.13,T_BURST+.42,t); over=.9*math.sin(min(1,(t-T_BURST-.13)/.7)*pi)*(1-w*.3)
        return B.lerp(c+Vector((-over*(t<2.8),0,over*.5*(t<2.8))),w)
    c0=track(5.6)
    K=[(5.6,c0),(6.6,BUT3),(8.2,Vector((-.03,60.52,0))),(9.55,Vector((-.05,60.5,0))),(10.25,Vector((-.05,60.45,0))),(11.1,Vector((.0,58.4,0))),(12.0,Vector((.05,53.5,0))),(12.75,Vector((.0,48.2,.9))),(13.6,Vector((-.5,48,1.5))),(15.7,Vector((-.1,48,1.35)))]
    for (a,p),(b,r_) in zip(K,K[1:]):
        if t<=b: return p.lerp(r_,smooth(a,b,t) if b-a>1.1 else (t-a)/(b-a))
    return K[-1][1]
def amp(t):
    k=.55+.65*smooth(1.8,2.3,t)-.35*smooth(5.4,8,t); return k*(1-.93*smooth(9.95,10.05,t)*(1-smooth(10.55,10.9,t)))*(1-.45*smooth(12.8,15,t))
trc=light('手电','SPOT',TP,2300,(.86,.94,1.),.012,angle=.17); trc.data.spot_blend=.35; spl=light('手电散光','SPOT',TP,300,(.80,.90,1.),.02,angle=.62); spl.data.spot_blend=1.
for o in(trc,spl): o.rotation_mode='QUATERNION'
for f in range(0,END+3):
    t=f/30; k=amp(t); n1=lambda a,h: noise.noise(Vector((t*h,a,3.3)))
    p=TP+Vector((n1(1,1.3)*.05,n1(2,1.3)*.03,n1(3,1.7)*.04)); d=(aimat(t)-p).normalized(); sdv=d.cross(Vector((0,0,1))).normalized(); upv=sdv.cross(d)
    d=(d+sdv*k*(.030*n1(4,9.5)+.020*n1(5,4))+upv*k*(.026*n1(6,10.5)+.016*n1(7,4.4))).normalized(); on=t>.75
    for o,ax in((trc,'-Z'),(spl,'-Z')): o.location=p; o.rotation_quaternion=d.to_track_quat(ax,'Y'); o.keyframe_insert('location',frame=f+1); o.keyframe_insert('rotation_quaternion',frame=f+1)
for o in(trc,spl): linear(o); born(o,sec(.82))
for o in(trc,spl): o.visible_glossy=True
key(trc.data,'energy',[(1,900),(sec(3.3),700),(sec(5.1),85),(sec(10.2),85),(sec(12.6),650)],'LINEAR'); key(spl.data,'energy',[(1,110),(sec(3.3),80),(sec(5.1),9),(sec(10.2),9),(sec(12.6),80)],'LINEAR')

cam=camera(
 [(0,(-.55,65.75,.13)),(.8,(-.52,65.0,.135)),(1.7,(-.40,63.6,.20)),(2.4,(-.32,62.85,.30)),(3.8,(-.30,62.45,.42)),(4.5,(-.28,62.42,.46)),(5.1,(-.24,62.62,.54)),(6.2,(-.12,62.35,.46)),(7.6,(.02,62.02,.33)),(9.4,(.10,61.92,.27)),(10.4,(.10,61.95,.28)),(11.8,(.03,62.12,.42)),(13.2,(-.08,62.25,.50)),(15.6,(-.16,62.45,.47))],
 [(0,(-.45,50,.75)),(1.2,(-.3,49,1.1)),(2.0,(-.1,49,1.45)),(3.0,(-.08,51,1.0)),(3.9,(-.08,55,.50)),(4.6,(-.09,58.6,.16)),(5.15,(-.09,60.3,.02)),(6.2,(-.03,60.55,.01)),(7.6,(.05,60.66,.01)),(9.6,(.03,60.55,.03)),(10.5,(.0,60.0,.08)),(11.5,(.0,57.2,.35)),(12.7,(-.02,52,1.0)),(13.6,(-.04,49.5,1.45)),(15.6,(-.02,48.5,1.55))],
 lens=[(0,50),(4.2,50),(5.1,52),(7.6,65),(9.6,65),(12,52),(15.6,55)],
 focus=[(0,(-.5,56,0)),(1.9,(-.1,49,1)),(3.2,(0,53,0)),(4.4,(0,58,0)),(5.1,(-.1,60.4,0)),(6.2,(.1,60.7,0)),(10.0,(.08,60.7,0)),(11.4,(0,59,0)),(12.8,(0,50,1)),(15.6,(0,48.2,1))],
 fstop=[(0,2.8),(3.6,2.8),(5.1,6.3),(9.8,6.3),(12.2,2.8)],hand=.8,seed=191,roll=[(0,0),(1.5,.02),(3,-.012),(5.0,.03),(7,.0),(11.5,-.012),(15.6,.0)])
T.shake_camera(cam,sec(T_BURST+.03),.012,9); T.shake_camera(cam,sec(4.95),.02,9,seed=8)

hid=dict(loc=(0,40,-5),rot=(pi/2,0,pi),light=False)
T.speak('Priya','联邦调查局！不许动！',en="FBI! Don't move!",start=sec(2.6),dur=60,**hid)
T.speak('Anthony','哎哟，谢天谢地。',en='Oh, thank God.',start=sec(5.6),dur=48,**hid)
T.speak('Anthony','我要求保护性羁押。那个中国人是我杀的。',en='I want protective custody. I killed the Chinese guy.',start=sec(7.6),dur=104,**hid)
T.name_card('Priya',start=sec(2.7),end=sec(5.2),loc=(0,40,-5)); T.name_card('Anthony',start=sec(5.8),end=sec(8.8),loc=(0,40,-5))
S.frame_set(1)
look.wear(1.0,skip=('鱼鳞','帘脚冰','薄雪','牛角'))
T.finish(S.camera)
