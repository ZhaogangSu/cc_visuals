

import bpy,os,sys,math,random; ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../..')); sys.path.insert(0,ROOT+'/cluster/lib'); import s22 as K, text3d as T
from mathutils import Vector as V,Matrix,noise as mn
FR=K.init(330); CUT=(1,141,206,239,331); S=bpy.context.scene; D=bpy.data; C=S.collection; R=random.Random(2201); PI=math.pi
bpy.context.view_layer.update()

def link(o): C.objects.link(o); return o
def mesh(name,vs,fs,m,smooth=False):
    me=D.meshes.new(name); me.from_pydata(vs,[],fs); me.materials.append(m)
    if smooth: me.shade_smooth()
    return link(D.objects.new(name,me))
def box(name,a,b,m,bev=0):
    x,y,z=a;X,Y,Z=b
    o=mesh(name,[(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    if bev: q=o.modifiers.new('b','BEVEL');q.width=bev;q.segments=3
    return o
def keep_parent(o,p):
    w=o.matrix_world.copy(); o.parent=p; o.matrix_parent_inverse=p.matrix_world.inverted(); o.matrix_basis=w
def dup(name,loc,rz):
    src=D.objects[name]; mp={}
    for q in K.parts(name): n=q.copy(); link(n); mp[q]=n
    for q,n in mp.items():
        if q.parent in mp: n.parent=mp[q.parent]
    mp[src].location=loc; mp[src].rotation_euler=(0,0,rz); return mp[src]
def key(o,path,ks,idx=-1):
    for f,v in ks: setattr(o,path,v); o.keyframe_insert(path,frame=f)

K.off('门后挡光.001'); K.off('门链')
brass=D.materials['rm_旧黄铜']; paint=D.materials['rm_线脚漆']
wallm=K.mat('走廊墙纸',(.50,.33,.16),.7); nt=wallm.node_tree;N=nt.nodes;L=nt.links;p=N['Principled BSDF']
tc=N.new('ShaderNodeTexCoord');wv=N.new('ShaderNodeTexWave');wv.bands_direction='Y';wv.inputs['Scale'].default_value=4.2;L.new(tc.outputs['Object'],wv.inputs['Vector'])
rp=N.new('ShaderNodeValToRGB');rp.color_ramp.elements[0].position=.46;rp.color_ramp.elements[0].color=(.20,.115,.055,1);rp.color_ramp.elements[1].position=.54;rp.color_ramp.elements[1].color=(.15,.08,.038,1);L.new(wv.outputs['Color'],rp.inputs[0]);L.new(rp.outputs[0],p.inputs['Base Color'])
carp=K.mat('走廊地毯',(.16,.025,.02),.95); nt=carp.node_tree;N=nt.nodes;L=nt.links;p=N['Principled BSDF']
tc=N.new('ShaderNodeTexCoord');vo=N.new('ShaderNodeTexVoronoi');vo.feature='DISTANCE_TO_EDGE';vo.inputs['Scale'].default_value=5;vo.inputs['Randomness'].default_value=0;L.new(tc.outputs['Object'],vo.inputs['Vector'])
rp=N.new('ShaderNodeValToRGB');rp.color_ramp.elements[0].position=.05;rp.color_ramp.elements[0].color=(.42,.24,.08,1);rp.color_ramp.elements[1].position=.09;rp.color_ramp.elements[1].color=(.13,.018,.018,1);L.new(vo.outputs[0],rp.inputs[0]);L.new(rp.outputs[0],p.inputs['Base Color'])
nz=N.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=260;L.new(tc.outputs['Object'],nz.inputs['Vector']);bp=N.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.7;bp.inputs['Distance'].default_value=.004;L.new(nz.outputs[0],bp.inputs['Height']);L.new(bp.outputs[0],p.inputs['Normal'])
XW=9.75
box('廊地',(7.88,-3.2,-.06),(XW,3.2,-.004),carp); box('廊远墙',(XW,-3.2,-.06),(XW+.15,3.2,2.75),wallm); box('廊顶',(7.9,-3.2,2.7),(XW,3.2,2.8),paint)
for s in(-1,1): box('廊头',(7.8,3.2*s-.05,-.06),(XW+.1,3.2*s+.05,2.8),wallm); box('廊近墙',(7.8,min(1.6*s,3.2*s),-.06),(7.9,max(1.6*s,3.2*s),2.8),wallm)
box('廊外封',(7.9,-1.6,2.2),(7.92,1.6,2.75),wallm)
wal=K.mat('廊胡桃木',(.035,.016,.008),.42,coat=.15)
box('廊踢脚',(XW-.025,-3.2,0),(XW,3.2,.18),wal,.006); box('廊腰线',(XW-.035,-3.2,.88),(XW,3.2,.95),wal,.01); box('廊护墙',(XW-.012,-3.2,.18),(XW,3.2,.88),wal)
box('廊顶线',(XW-.09,-3.2,2.58),(XW,3.2,2.7),paint,.03)
box('铜门槛',(7.79,-.5,-.02),(7.90,.5,.004),brass,.003)
for y in(-1.0,1.25): dup('壁灯',(XW,y,1.72),PI*1.5)
def btext(s,h,loc,e=.012):
    c=D.curves.new('铜字','FONT');c.body=s;c.font=T.font('NotoSerifSC-Bold.otf');c.size=h;c.extrude=e;c.bevel_depth=.0025;c.bevel_resolution=2;c.align_x='CENTER';c.materials.append(brass)
    o=link(D.objects.new('铜字_'+s,c));o.location=loc;o.rotation_euler=(PI/2,0,-PI/2);return o
lac=K.mat('黑漆牌',(.012,.010,.009),.22,coat=.6); box('楼层牌',(XW-.022,-.62,1.13),(XW,.86,1.95),lac,.006); box('楼层牌边',(XW-.018,-.64,1.11),(XW-.001,.88,1.97),brass,.004)
btext('28层',.34,(XW-.036,.12,1.54),.013); btext('卡莱尔酒店',.165,(XW-.032,.12,1.24),.009)
warm=(1,.62,.32)
lc=K.area((9.35,.25,1.85),(6.6,.05,0),46,.42,warm,'廊灯'); lc2=K.area((8.9,.5,2.55),(XW,.12,1.4),13,.5,(1,.75,.48),'字灯')

st_=K.area((9.45,.30,.42),(6.4,.12,.0),2.2,.2,(1,.60,.28),'灯影'); st_.data.shape='RECTANGLE'; st_.data.size=.20; st_.data.size_y=.80; st_.visible_diffuse=False

lk=K.area((8.45,0,.30),(7.7,0,0),20,.5,(1,.58,.26),'门缝光'); lk.data.shape='RECTANGLE'; lk.data.size=1.0; lk.data.size_y=.18; lk.visible_glossy=False
for f in range(1,FR+1,2):
    lk.data.energy=45*(1+.05*K.noise(5,f*.25))+K.ev(f,[(1,20),(10,60),(18,48),(30,0),(40,0),(74,-36),(158,-30),(189,0)]); lk.data.keyframe_insert('energy',frame=f)
el=K.area((8.5,2.9,1.2),(8.3,-1,0),0,.8,(1,.80,.55),'电梯光'); key(el.data,'energy',[(1,20),(10,60),(20,48),(32,0)])

for n in('rm_黑大理石','rm_白大理石'):
    m=D.materials[n]; nt=m.node_tree; p=[q for q in nt.nodes if q.type=='BSDF_PRINCIPLED'][0]; i=p.inputs['Roughness']; a=i.links[0].from_socket; q=nt.nodes.new('ShaderNodeMath'); q.operation='MULTIPLY_ADD'; q.inputs[1].default_value=.8; q.inputs[2].default_value=.20; nt.links.new(a,q.inputs[0]); nt.links.new(q.outputs[0],i); p.inputs['Coat Weight'].default_value=.05

def blob_screw():
    me=D.meshes.get('钉头')
    if me: return me
    import bmesh
    b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=3,radius=1); me=D.meshes.new('钉头'); b.to_mesh(me); b.free(); me.materials.append(brass); me.shade_smooth(); return me

door=D.objects['房门']
for n in('猫眼','链座'): keep_parent(D.objects[n],door)
def door_a(f):
    a=K.ev(f,[(36,0),(40,1.5),(46,2.4),(72,78),(79,81),(116,79),(172,8),(182,2.2),(189,0)])
    return a
piv=[]
for n in('房门把手','房门把手.001'):
    h=D.objects[n]; e=link(D.objects.new('把手轴',None)); e.location=(h.matrix_world.translation.x if False else (7.697 if n=='房门把手' else 7.823),.42,1.026); bpy.context.view_layer.update(); keep_parent(e,door); bpy.context.view_layer.update(); keep_parent(h,e); piv.append(e)
kp=box('铜踢板',(7.7335,-.435,.030),(7.7378,.435,.172),D.materials['rm_旧黄铜'].copy(),.0012); kp.data.materials[0].name='踢板铜'; bpy.context.view_layer.update(); keep_parent(kp,door)
for y in(-.42,-.21,0,.21,.42):
    for z in(.042,.160): o=link(D.objects.new('踢板钉',blob_screw())); o.location=(7.7332,y,z); o.scale=(.0016,.0042,.0042); bpy.context.view_layer.update(); keep_parent(o,door)
bolt=box('锁舌',(7.752,.478,.895),(7.770,.500,.925),brass,.002); bpy.context.view_layer.update(); keep_parent(bolt,door)
base=door.rotation_euler.z; door.location.z+=.007
def hand_a(f): return K.ev(f,[(26,0),(31,.10),(33,.08),(38,.62),(50,.60),(62,0),(180,0),(185,.22),(190,0)])
for f in range(1,FR+1):
    door.rotation_euler.z=base+math.radians(door_a(f)); door.keyframe_insert('rotation_euler',index=2,frame=f)
    for e in piv: e.rotation_euler.x=hand_a(f); e.keyframe_insert('rotation_euler',index=0,frame=f)
    bolt.location.y=-.014*min(1,hand_a(f)/.5)+(0 if f<196 else 0); bolt.keyframe_insert('location',index=1,frame=f)

film=D.materials.new('化雪水'); film.use_nodes=True; nt=film.node_tree;N=nt.nodes;L=nt.links;N.clear()
def nd(t,**k):
    n=N.new('ShaderNode'+t)
    for a,b in k.items(): setattr(n,a,b)
    return n
def mt(op,a,b=None,cl=False):
    n=nd('Math',operation=op,use_clamp=cl)
    for i,x in enumerate((a,b)):
        if x is None: continue
        if isinstance(x,(int,float)): n.inputs[i].default_value=x
        else: L.new(x,n.inputs[i])
    return n.outputs[0]
out=nd('OutputMaterial'); oi=nd('ObjectInfo'); sp=nd('SeparateColor'); L.new(oi.outputs['Color'],sp.inputs[0])
at=nd('Attribute',attribute_name='fp'); sv=nd('SeparateXYZ'); L.new(at.outputs['Vector'],sv.inputs[0])
ed=nd('Attribute',attribute_name='ed'); grow=mt('MULTIPLY',mt('ADD',ed.outputs['Fac'],mt('MULTIPLY',sp.outputs[2],.013)),650,True)
rev=mt('MULTIPLY',mt('SUBTRACT',mt('MULTIPLY',sp.outputs[0],1.15),sv.outputs[0]),9,True)
cov=mt('MULTIPLY',mt('MULTIPLY',mt('MULTIPLY',sv.outputs[1],rev),grow),sp.outputs[1],True)
tr=nd('BsdfTransparent'); tt=nd('BsdfTransparent'); tt.inputs[0].default_value=(.74,.74,.73,1); gl=nd('BsdfGlossy'); gl.inputs['Roughness'].default_value=.035; gl.inputs['Color'].default_value=(1,1,1,1)
fr=nd('Fresnel'); fr.inputs[0].default_value=1.45; w=nd('MixShader'); L.new(mt('ADD',mt('MULTIPLY',fr.outputs[0],1.25),.03,True),w.inputs[0]); L.new(tt.outputs[0],w.inputs[1]); L.new(gl.outputs[0],w.inputs[2])
mud=nd('BsdfDiffuse'); mud.inputs[0].default_value=(.105,.095,.085,1); w2=nd('MixShader'); L.new(sv.outputs[2],w2.inputs[0]); L.new(w.outputs[0],w2.inputs[1]); L.new(mud.outputs[0],w2.inputs[2])
mx=nd('MixShader'); L.new(cov,mx.inputs[0]); L.new(tr.outputs[0],mx.inputs[1]); L.new(w2.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],out.inputs[0])

def ss(a,b,x): return K.smooth((x-a)/(b-a))
def fnz(x,y,s,sd): return mn.noise(V((x*s+sd*7.3,y*s-sd*3.1,sd*1.7)))
def sole(u,v):
    """render script"""
    if v<.078:
        hw=.0345*(math.sqrt(max(0,1-((.032-v)/.032)**2)) if v<.032 else 1); return min(hw-abs(u-.001),.078-v)
    if v<.108: return -1
    t=(v-.108)/.197
    if t>1: return -1
    hw=.030+.021*ss(0,.52,t); c=.004-.009*ss(.1,.6,t)+.002*ss(.6,1,t)
    if t>.58: hw*=math.sqrt(max(0,1-((t-.58)/.42)**2))**.85
    return min(hw-abs(u-c),v-.108)
def footprint(i,f,x,y,deg,side,wet,z=0.0):
    """render script"""
    G=.0025; nx,ny=56,134; idx={}; vs=[];fs=[];at_=[];ed_=[]
    for a in range(nx+1):
        for b in range(ny+1):
            u=(a-nx/2)*G; v=b*G-.014; e=.0022*fnz(u,v,70,i)+.0016*fnz(u,v,170,i+3)
            d=sole(u,v)+e
            lob=max(0,.35+fnz(u,v,42,i+41)*1.5); gap=u*0+(v>.078 and v<.108 and abs(u)<.03)
            sd=max(d,-min(abs(v-.078),abs(v-.108))-.004) if gap else d if d>-.9 else -min(1,max(-v,v-.305,abs(u)-.045,0))
            if sd<-.015: continue
            eg=sd if sd>0 else sd/max(.12,lob)
            n=.55*fnz(u,v,34,i+11)+.45*fnz(u,v,95,i+17)
            c=ss(-.16,.10,n+(wet-.45)*.85)
            if sd<=0: c=.55+.3*wet
            h=.0022*(.35+.65*wet)*(ss(0,.0045,d) if sd>0 else 0)*(.35+.65*c)+.00035*c*fnz(u,v,240,i)
            rim=ss(.0065,.0012,d) if sd>0 else 0; dirt=max(0,min(.85,rim*(.55+1.1*fnz(u,v,75,i+29))+max(0,fnz(u,v,330,i+31)-.30)*2.2))
            idx[a,b]=len(vs); vs.append((u*side,v-.15,.0005+h)); at_.append((max(0,v)/.305,c*(.45+.55*wet),dirt if sd>0 else .0)); ed_.append(eg)
    for a in range(nx):
        for b in range(ny):
            q=[(a,b),(a+1,b),(a+1,b+1),(a,b+1)]
            if all(k in idx for k in q): q=[idx[k] for k in q]; fs.append(q if side>0 else q[::-1])
    o=mesh('湿印%02d'%i,vs,fs,film,True); A=o.data.attributes.new('fp','FLOAT_VECTOR','POINT')
    A.data.foreach_set('vector',[c for q in at_ for c in q])
    E_=o.data.attributes.new('ed','FLOAT','POINT'); E_.data.foreach_set('value',ed_)
    o.location=(x,y,z); o.rotation_euler=(0,0,math.radians(deg)-PI/2); o.visible_shadow=False
    o.color=(0,1,0,1); o.keyframe_insert('color',frame=f-1)
    o.color=(.30,1,0,1); o.keyframe_insert('color',frame=f+1); o.color=(1,1,0,1); o.keyframe_insert('color',frame=f+7)
    o.color=(1,1,0,1); o.keyframe_insert('color',frame=f+8)
    for j in range(1,13): o.color=(1,1-.03*j,wet*(1-math.exp(-j*.42)),1); o.keyframe_insert('color',frame=f+8+j*12); K.hide(o,0,f-1)
    return o

STEPS=[(68,7.40,.15,181,1,1.0),(80,6.98,-.10,172,-1,1.0),(92,6.62,.10,168,1,1.0),(116,6.22,.53,150,-1,.92),(128,6.33,.74,146,1,.90)]
for i,st in enumerate(STEPS): footprint(i,*st)

snow=K.mat('雪渣',(.86,.90,.95),.35); snow.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value=.4; snow.node_tree.nodes['Principled BSDF'].inputs['Subsurface Radius'].default_value=(.004,.004,.005)
drop=D.materials.new('水珠'); drop.use_nodes=True; p=drop.node_tree.nodes['Principled BSDF']; p.inputs['Transmission Weight'].default_value=1; p.inputs['IOR'].default_value=1.33; p.inputs['Roughness'].default_value=.02
def blob(name,m,seed,rough,sharp=False):
    import bmesh
    b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=1 if sharp else 3 if rough else 2,radius=1)
    for v in b.verts:
        if rough: v.co*=1+.55*mn.noise(v.co*1.7+V((seed*9,0,0)))+.25*mn.noise(v.co*4+V((seed*5,0,0)))
    me=D.meshes.new(name); b.to_mesh(me); b.free(); me.materials.append(m)
    if not sharp: me.shade_smooth()
    return me
SN=[blob('雪渣%d'%k,snow,k,True) for k in range(4)]; DR=blob('水珠',drop,0,False)
for i,(f,x,y,deg,sd,wet) in enumerate(STEPS[:5]):
    a=math.radians(deg); fw=V((math.cos(a),math.sin(a),0)); rt=V((math.sin(a),-math.cos(a),0))
    for k in range(max(1,round(6*wet**3))):
        q=link(D.objects.new('雪',SN[R.randrange(4)])); r=R.uniform(.0011,.0024)*(.6+.5*wet); P=V((x,y,0))+fw*R.uniform(-.15,.17)+rt*R.choice((-1,1))*R.uniform(.045,.075); f0=f+R.randint(-1,4); h0=R.uniform(.02,.05); rr=[R.uniform(0,6) for _ in range(3)]
        for g in list(range(f0,f0+14))+list(range(f0+14,FR+1,20)):
            z=K.drop((g-f0)/30,h0); m_=1-.55*min(1,(g-f0)/200); q.location=(P.x,P.y,z+r*.45*m_); q.scale=(r*1.2,r,r*.75*m_); q.rotation_euler=(rr[0]+z*30,rr[1],rr[2]); q.keyframe_insert('location',frame=g); q.keyframe_insert('scale',frame=g); q.keyframe_insert('rotation_euler',frame=g)
        K.hide(q,0,f0-1)
    for k in range(round(7*wet)):
        q=link(D.objects.new('珠',DR)); r=R.uniform(.0012,.0026); th=R.uniform(0,2*PI); v0=V((math.cos(th),math.sin(th),0))*R.uniform(.15,.45); vz=R.uniform(.5,1.0); P=V((x,y,0))+fw*R.uniform(-.1,.14)+rt*R.choice((-1,1))*.045; tl=2*vz/9.8; f0=f+2
        for g in range(f0,f0+10):
            t=min(tl,(g-f0)/30); fl=1 if (g-f0)/30<tl else .35; q.location=P+v0*t+V((0,0,max(0,vz*t-4.9*t*t)+r*.6*fl)); q.scale=(r/fl**.5,r/fl**.5,r*fl); q.keyframe_insert('location',frame=g); q.keyframe_insert('scale',frame=g)
        K.hide(q,0,f0-1)

CP=K.prop('coat_chair',(5.80,1.02,0),-135,replace=('门厅椅','门厅大衣'))
if CP:
    SLOW=[(o,m) for o in CP.children for m in o.modifiers if m.type=='NODES' and o.name.startswith('大衣_')]
    for o,m in SLOW: m.show_viewport=False
    COAT='coat_chair'; ct_=next(o for o in CP.children if o.name.split('.')[0]=='大衣'); ak=ct_.data.shape_keys
    if ak and ak.animation_data:
        for l in ak.animation_data.action.layers:
            for st in l.strips:
                for b in st.channelbags:
                    for c in b.fcurves:
                        for k in c.keyframe_points: k.co.x+=132; k.handle_left.x+=132; k.handle_right.x+=132
else:
    COAT='门厅椅'
    coat=D.objects['门厅大衣']

    wool=D.materials.new('羊绒大衣呢'); wool.use_nodes=True; nt=wool.node_tree;N=nt.nodes;L=nt.links;p=N['Principled BSDF']
    for k,v in(('Roughness',.93),('Specular IOR Level',.12),('Sheen Weight',.55),('Sheen Roughness',.38),('Sheen Tint',(.62,.64,.70,1))): p.inputs[k].default_value=v
    tc=N.new('ShaderNodeTexCoord'); n1=N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=38; n1.inputs['Detail'].default_value=9; n1.inputs['Roughness'].default_value=.72; L.new(tc.outputs['Object'],n1.inputs['Vector'])
    rp=N.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position=.3; rp.color_ramp.elements[0].color=(.010,.010,.012,1); rp.color_ramp.elements[1].position=.75; rp.color_ramp.elements[1].color=(.040,.039,.042,1); L.new(n1.outputs[0],rp.inputs[0]); L.new(rp.outputs[0],p.inputs['Base Color'])
    n2=N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=620; n2.inputs['Detail'].default_value=4; mp=N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value=(0,.7,0); mp.inputs['Scale'].default_value=(1,1,.35); L.new(tc.outputs['Object'],mp.inputs[0]); L.new(mp.outputs[0],n2.inputs['Vector']); bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.9; bp.inputs['Distance'].default_value=.0011; L.new(n2.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],p.inputs['Normal'])
    def heavy(x,y,z):
        w=max(0,(.98-z)/.54)
        if w<=0: return (x,y,z)
        d=0
        for x0,sp,a in((5.36,.05,1),(5.515,-.02,.8),(5.66,.03,1.1)): d+=a*math.exp(-((x-x0-sp*w)/(.020+.022*w))**2)
        return (x+.012*w*math.sin((x-5.5)*9),y+.030*w**.8*d-.006*w,z-.030*w*w)
    def tailor():
        me=coat.data; vs=[heavy(*v.co) for v in me.vertices]; fs=[tuple(p.vertices) for p in me.polygons]; top=max((v[2] for v in vs if abs(v[0]-5.5)<.06),default=1.06); nb=len(fs)

        nu,pr=44,[(-.004,-.030),(-.003,.0),(.0,.026),(.004,.040),(.011,.044),(.019,.036),(.026,.016),(.031,-.006),(.034,-.026)]; b=len(vs)
        for i in range(nu+1):
            a=math.radians(-38+256*i/nu); e=abs(i/nu-.5)*2; cx,cy=math.cos(a),math.sin(a)
            for k,(o_,h) in enumerate(pr):
                rx=.088+o_*(1+.35*e); ry=.052+o_; drop=.030*e**3*(k/8)+.012*e*e; rx+=.006*math.sin(a*1.3+.5); drop+=.014*max(0,cx)*(k/8); vs.append((5.5+rx*cx+.0015*mn.noise(V((i*.3,k,1))),1.475+ry*cy,top-.004+h-drop+.002*mn.noise(V((i*.22,k*.5,4)))))
        n=len(pr); fs+=[(b+i*n+k,b+(i+1)*n+k,b+(i+1)*n+k+1,b+i*n+k+1) for i in range(nu) for k in range(n-1)]

        for sg in(-1,1):
            b=len(vs); nr,nl=28,60
            for j in range(nl+1):
                t=j/nl; z=1.018-.66*t; x=5.5+sg*(.250+.040*K.smooth(t*4)+.010*math.sin(t*3)-.018*t); y=1.478+.030*math.sin(t*2.6)+.012*sg*t; w=.074-.020*t; dd=.046-.012*t; w*=.45+.55*K.smooth(t*7); dd*=.55+.45*K.smooth(t*7)
                for q in range(nr):
                    a=2*PI*q/nr; f_=1+.10*mn.noise(V((math.cos(a)*1.1+sg*4,math.sin(a)*1.1,t*9)))+.12*math.sin(t*19+2.4*math.cos(a)+sg)*math.exp(-((t-.50)/.13)**2)+(.05 if t>.86 and t<.875 else 0); vs.append((x+w*f_*math.cos(a),y+dd*f_*math.sin(a),z+.010*math.cos(a)*sg))
            fs+=[(b+j*nr+q,b+j*nr+(q+1)%nr,b+(j+1)*nr+(q+1)%nr,b+(j+1)*nr+q)[::1 if True else -1] for j in range(nl) for q in range(nr)]
        m2=D.meshes.new('大衣'); m2.from_pydata(vs,[],fs); m2.materials.append(wool); m2.shade_smooth(); coat.data=m2
    tailor(); chair=D.objects['门厅椅']; keep_parent(coat,chair); chair.location=(5.46,1.0,0); chair.rotation_euler.z=math.radians(-97); bpy.context.view_layer.update(); coat.shape_key_add(name='B')
    FN=[]
    def sk(n,fn):
        FN.append((n,fn))
        s=coat.shape_key_add(name=n); s.slider_min=-2; s.slider_max=2
        for v in coat.data.vertices:
            c=v.co; w=max(0,(1.0-c.z)/.56); s.data[v.index].co=c+V(fn(c,w))
        return s
    s1=sk('摆',lambda c,w:(.075*w**1.3,0,-.010*w*w)); s2=sk('下摆拖',lambda c,w:(.055*w**3,.012*w**2,0)); s3=sk('波',lambda c,w:(.006*w*math.sin(c.z*26),.014*w*math.sin(c.z*17+c.x*9),0)); s4=sk('鼓',lambda c,w:(0,.05*w**1.2,0))
    for f in range(130,240):
        t=(f-118)/30; e=math.exp(-.42*max(0,t)); q=2*PI*.72
        for s,v in((s1,e*math.sin(q*t+1.2)),(s2,1.2*e*math.sin(q*t+.3)),(s3,e*math.sin(q*1.7*t)),(s4,.8*e*(.35+math.sin(q*.8*t+.5)))): s.value=v; s.keyframe_insert('value',frame=f)

if not CP:
    for q in coat.data.shape_keys.key_blocks[1:]: q.value=0
    S.frame_set(1); ev_=coat.evaluated_get(bpy.context.evaluated_depsgraph_get()); em=ev_.to_mesh(); em.calc_loop_triangles(); R2=random.Random(77); VV=[v.co.copy() for v in em.vertices]; NN=[v.normal.copy() for v in em.vertices]
    TR=[tuple(t.vertices) for t in em.loop_triangles if sum(VV[i].z for i in t.vertices)/3>.60]; AR=[((VV[b]-VV[a]).cross(VV[c]-VV[a])).length for a,b,c in TR]; hv=[];hf=[];hb=[]
    for a,b,c in R2.choices(TR,AR,k=52000):
        u,v=R2.random(),R2.random()
        if u+v>1: u,v=1-u,1-v
        P=VV[a]*(1-u-v)+VV[b]*u+VV[c]*v; n_=(NN[a]+NN[b]+NN[c]).normalized(); d_=(n_*R2.uniform(.25,1)+V((R2.gauss(0,.6),R2.gauss(0,.6),R2.gauss(-.25,.6)))).normalized(); L_=.0009*math.exp(R2.gauss(.55,.42)); s_=d_.cross(V((.3,.5,.8))).normalized()*.00006; cv=V((R2.gauss(0,.4),R2.gauss(0,.4),R2.gauss(0,.4)))*L_
        i=len(hv); hv+=[P-s_,P+s_,P+d_*L_*.6+cv*.2+s_*.7,P+d_*L_+cv]; hf+=[(i,i+1,i+2),(i,i+2,i+3)]; hb.append(P)
    ev_.to_mesh_clear(); hm=K.mat('羊绒毛',(.055,.054,.058),.9); fz=mesh('大衣绒',hv,hf,hm); fz.parent=coat.parent; fz.matrix_parent_inverse=coat.matrix_parent_inverse.copy(); fz.matrix_basis=coat.matrix_basis.copy(); fz.shape_key_add(name='B')
    for (nm,fn) in FN:
        k_=fz.shape_key_add(name=nm); k_.slider_min=-2; k_.slider_max=2; co=[]
        for i,P in enumerate(hb):
            d_=V(fn(P,max(0,(1.0-P.z)/.56)))
            for j in range(4): q=hv[i*4+j]+d_; co+=(q.x,q.y,q.z)
        k_.data.foreach_set('co',co)
        dr=k_.driver_add('value').driver; dr.type='SUM'; va=dr.variables.new(); va.targets[0].id_type='KEY'; va.targets[0].id=coat.data.shape_keys; va.targets[0].data_path='key_blocks["%s"].value'%nm

sc=D.materials.new('鱼鳞'); sc.use_nodes=True; nt=sc.node_tree;N=nt.nodes;L=nt.links;p=N['Principled BSDF']
for k,v in(('Base Color',(.80,.86,.90,1)),('Metallic',.80),('Roughness',.13),('Alpha',.60),('Coat Weight',.8),('Thin Film Thickness',430),('Thin Film IOR',1.45)):
    if k in p.inputs: p.inputs[k].default_value=v
tc=N.new('ShaderNodeTexCoord');wv=N.new('ShaderNodeTexWave');wv.wave_type='RINGS';wv.rings_direction='Z';wv.inputs['Scale'].default_value=9;wv.inputs['Distortion'].default_value=.6;L.new(tc.outputs['Object'],wv.inputs['Vector']);bp=N.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.35;bp.inputs['Distance'].default_value=.0006;L.new(wv.outputs[0],bp.inputs['Height']);L.new(bp.outputs[0],p.inputs['Normal'])
def scale_mesh(sd):
    """render script"""
    vs=[(0,0,0)];fs=[];n=84;rg=9
    for k_ in range(1,rg+1):
        for k in range(n):
            a=2*PI*k/n; c=math.cos(a); fr=max(0,-c); rad=1.0-.20*fr**2+(.055*abs(math.sin(a*8.5)) if c<-.35 else 0)+.02*math.sin(3*a+sd); q=k_/rg
            rad_=q*rad; z=-.17*rad_**2+.06*math.sin(2*a+sd)*rad_+(.020*abs(math.sin(a*8.5))*q if c<-.35 else 0)+.006*math.sin(q*40); vs.append((rad_*c*1.12,rad_*math.sin(a)*(1+.10*fr),z))
    for k in range(n): fs.append((0,1+k,1+(k+1)%n))
    for r_ in range(rg-1):
        for k in range(n): a=1+r_*n+k;b=1+r_*n+(k+1)%n; fs.append((a,a+n,b+n,b))
    return vs,fs
FALL=[(209,(6.10,1.07,.30),(6.045,.955),.0082,1.2)]
LIE=[((6.135,1.005),.0072,.4),((5.985,1.03),.0085,2.2)]
for i,(f0,a,b,r,ph) in enumerate(FALL):
    o=mesh('鱼鳞%d'%i,*scale_mesh(i),sc,True); o.scale=(r,r,r); a=V(a); b=V((b[0],b[1],0)); TT=.40
    for f in range(f0,FR+1):
        t=(f-f0)/30; u=min(1,t/TT)
        if t<TT:
            q=a.lerp(b,K.smooth(u)*.6+u*.4); q.z=a.z*(1-u**1.25); s=math.sin(ph+t*9.5); q+=V((.018*s,.015*math.cos(ph+t*8),0))*math.sin(PI*u); rot=V((1.1*math.sin(ph+t*9.5)+t*5,.9*math.cos(ph+t*8.1),ph+t*3)); last=rot
        else:
            s=t-TT; h=max(0,.62*s-4.9*s*s) if s<.1265 else max(0,.22*(s-.1265)-4.9*(s-.1265)**2); k=1-K.smooth(s/.30); c=b+V((.055,-.02,0))*(1-math.exp(-7*s)); q=V((c.x,c.y,h+r*.22+r*.55*k)); e=K.smooth(s/.28); tg=V((round(last.x/(2*PI))*2*PI+.05,.06,last.z+.5)); rot=last.lerp(tg,e); rot.x+=.10*math.exp(-6*max(0,s-.25))*math.sin(40*s)
        o.location=q; o.rotation_euler=rot; o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_euler',frame=f)
    K.hide(o,0,f0-1)
for i,((x,y),r,a) in enumerate(LIE): o=mesh('鱼鳞躺%d'%i,*scale_mesh(7+i),sc,True); o.scale=(r,r,r); o.location=(x,y,r*.22); o.rotation_euler=(.06,.05,a)

CR=[]; y=-.075; x=6.415
while y<.34: CR.append(V((x,y,0))); y+=.0035; x=6.425+.020*mn.noise(V((y*13,2.2,0)))+.007*mn.noise(V((y*60,5.1,0)))+.002*mn.noise(V((y*260,1.1,0)))
def ribbon(name,pts,wf,m,zf,rows=1):
    vs=[];fs=[];n=2*rows+1
    for i,p in enumerate(pts):
        t=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized(); nn=V((-t.y,t.x,0))
        for j in range(n): k=(j-rows)/rows; q=p+nn*k*wf(i,k); vs.append((q.x,q.y,zf(i,k)))
    for i in range(len(pts)-1):
        for j in range(n-1): a=i*n+j; fs.append((a+1,a,a+n,a+n+1))
    return mesh(name,vs,fs,m,True)
gr=K.mat('裂纹灰',(.055,.045,.036),.95)
ribbon('裂纹',CR,lambda i,k:  .00024+.0005*abs(mn.noise(V((i*.11,3,0)))),gr,lambda i,k:.00012)
for a0,sg in((38,1),(79,-1)):
    B=[CR[a0]]
    for j in range(17): B.append(B[-1]+V((sg*.0030+.0012*mn.noise(V((j*.5,a0,0))),.0016+.0018*mn.noise(V((j*.6,a0+9,0))),0)))
    ribbon('岔纹',B,lambda i,k:.00022*(1-i/18),gr,lambda i,k:.00011)
wr=ribbon('裂纹水',CR,lambda i,k:.0021+.0016*mn.noise(V((i*.10,8,k*1.3)))+.0012*mn.noise(V((i*.33,18,k*1.3))),film,lambda i,k:.0002+.0007*math.sqrt(max(0,1-k*k)),3)
nv=len(CR); A=wr.data.attributes.new('fp','FLOAT_VECTOR','POINT'); A.data.foreach_set('vector',[c for i in range(nv) for j in range(7) for c in (0,1 if 0<j<6 else .4,.25 if j in(0,6) else 0)])
i0=round((.10+.075)/.0035); E_=wr.data.attributes.new('ed','FLOAT','POINT'); E_.data.foreach_set('value',[-(abs(i-i0)*.0035*(1 if i<i0 else 1.7)+.004*abs(mn.noise(V((i*.3,j*.8,4)))))*.05 for i in range(nv) for j in range(7)])
wr.visible_shadow=False
for f in range(90,FR+1,2): wr.color=(1,1,K.ev(f,[(98,0),(116,.34),(141,.90),(200,1)]),1); wr.keyframe_insert('color',frame=f)
K.hide(wr,0,97)

salt=K.mat('融雪盐',(.72,.70,.66),.55); sand=K.mat('细沙',(.30,.24,.17),.85); GM=[blob('盐%d'%k,salt,20+k,True,True) for k in range(3)]+[blob('沙%d'%k,sand,30+k,True,True) for k in range(3)]
STEP_F=[(st[0],V((st[1],st[2],0))) for st in STEPS]
for k in range(95):
    if k<34: q=R.choice(CR); P=V((q.x+R.gauss(0,.022),q.y+R.gauss(0,.02),0))
    elif k<70: P=V((6.28+R.gauss(0,.004),R.uniform(-.2,.4),0)) if k%2 else V((R.uniform(6.1,6.9),R.gauss(0,.004),0))
    else: P=V((R.uniform(6.0,7.4),R.uniform(-.35,.45),0))
    rr=min(.0009,.00017*math.exp(R.gauss(.45,.6))); g=link(D.objects.new('沙粒',R.choice(GM))); g.scale=(rr*1.3,rr,rr*.62); g.location=(P.x,P.y,rr*.55); g.rotation_euler=[R.uniform(0,6) for _ in range(3)]
    if k<34 and rr<.0011:
        for f0,sp_ in STEP_F[1:4]:
            h=.0035*math.exp(-(sp_-P).length*2.2)*R.uniform(.3,1); tl=2*math.sqrt(2*h/9.8)
            for f in range(f0-1,f0+4): t=max(0,(f-f0)/30); g.location.z=rr*.55+(max(0,math.sqrt(2*9.8*h)*t-4.9*t*t) if t<tl else 0); g.keyframe_insert('location',index=2,frame=f)

for k in range(26):
    P=V((R.uniform(6.12,6.75),R.uniform(-.10,.36),0)); rr=.0011*math.exp(R.gauss(.35,.5)); g=link(D.objects.new('水珠躺',DR)); g.scale=(rr*1.25,rr*1.15,rr*.42); g.location=(P.x,P.y,rr*.16)

bpy.context.view_layer.update(); S.frame_set(CUT[1]); dg=bpy.context.evaluated_depsgraph_get()
coats={q.name for q in K.parts(COAT)}; MELT=[]
for k in range(0 if CP else 420):
    x=R.uniform(5.55,5.95); y=R.uniform(.72,1.36); hit,loc,nor,_,ob,_=S.ray_cast(dg,V((x,y,1.35)),V((0,0,-1)))
    if hit and ob.name in coats and loc.z>.62 and nor.z>.12: MELT.append((loc.copy(),nor.copy()))
for k,(loc,nor) in enumerate(MELT[:150]):
    wet_=k%3==0; rr=.0010*math.exp(R.gauss(.30,.45)); g=link(D.objects.new('肩雪',DR if wet_ else SN[k%4])); g.location=loc+nor*rr*.4; g.rotation_mode='QUATERNION'; g.rotation_quaternion=nor.to_track_quat('Z','Y')
    for f in(CUT[1],CUT[2]): m_=1-(.45 if not wet_ else -.12)*(f-CUT[1])/65*R.uniform(.5,1.3); g.scale=(rr*1.15*m_,rr*m_,rr*.8*m_); g.keyframe_insert('scale',frame=f)

bs=mesh('鱼鳞滑',*scale_mesh(3),sc,True); rs=.0085
PT=[]
for f in range(CUT[1],CUT[2]):
    u=K.ev(f,[(141,0),(158,.05),(172,.32),(180,.36),(196,1.0),(206,1.25)]); z=.93-.33*u; y=.985+.02*math.sin(u*5); S.frame_set(f); dg=bpy.context.evaluated_depsgraph_get()
    if CP:
        mw=CP.matrix_world; z=.80-.19*u; xl=.205+.035*u+.006*math.sin(u*7); hit,loc,nor,_,ob,_=S.ray_cast(dg,mw@V((xl,.62,z)),(mw.to_3x3()@V((0,-1,0))).normalized())
        if not hit or ob.name not in coats: loc,nor=PT[-1] if PT else (mw@V((xl,-.05,z)),mw.to_3x3()@V((0,1,0)))
    else:
        hit,loc,nor,_,ob,_=S.ray_cast(dg,V((6.35,y,z)),V((-1,.12,0)).normalized())
        if not hit or loc.x<5.6: loc,nor=PT[-1] if PT else (V((5.86,y,z)),V((1,0,0))); loc=V((loc.x,y,z))
    PT.append((loc.copy(),nor.copy()))
pq_=None
for i_,f in enumerate(range(CUT[1],CUT[2])):
    W_=[(math.exp(-(k/4)**2),PT[max(0,min(len(PT)-1,i_+k))]) for k in range(-9,10)]; sw=sum(w_ for w_,_ in W_)
    loc=sum((q[0]*w_ for w_,q in W_),V((0,0,0)))/sw
    if not CP: loc.y=PT[i_][0].y; loc.z=PT[i_][0].z
    nor=sum((q[1]*w_ for w_,q in W_),V((0,0,0))).normalized()
    bs.location=loc+nor*.0016; bs.rotation_mode='QUATERNION'; q=nor.to_track_quat('Z','Y')
    if pq_ and q.dot(pq_)<0: q=-q
    pq_=q.copy(); bs.rotation_quaternion=q; bs.scale=(rs,)*3
    bs.keyframe_insert('location',frame=f); bs.keyframe_insert('rotation_quaternion',frame=f)
bs.scale=(rs,)*3; K.hide(bs,0,CUT[1]-1); K.hide(bs,CUT[2],FR+1)

cam=K.camera(lens=75,fstop=4)
def fcs(o):
    a=o.animation_data.action if o.animation_data else None
    return [c for l in a.layers for st in l.strips for b in st.channelbags for c in b.fcurves] if a else []
PB=[(141,(6.86,.30,1.16),(5.62,1.08,.885),70),(166,(6.83,.32,1.12),(5.63,1.07,.86),70),(205,(6.78,.35,1.03),(5.65,1.04,.765),70)] if CP else [(141,(6.93,.40,1.12),(5.74,1.055,.965),70),(166,(6.86,.42,1.06),(5.76,1.05,.93),70),(205,(6.74,.46,.90),(5.79,1.03,.76),70)]
SEG=[
 (CUT[0],CUT[1],[(1,(5.80,.25,.066),(7.70,.045,.135),60),(44,(5.84,.24,.074),(7.70,.045,.120),60),(92,(5.93,.20,.158),(6.90,.055,.035),60),(140,(5.985,.17,.172),(6.72,.075,.022),60)],.22),
 (CUT[1],CUT[2],PB,.32),
 (CUT[2],CUT[3],[(206,(6.40,.675,.128),(6.052,.965,.024),90),(238,(6.375,.705,.108),(6.050,.950,.001),90)],.22),
 (CUT[3],CUT[4],[(239,(5.66,-.855,.86),(2.60,-.52,.76),60),(275,(5.05,-.80,.76),(2.50,-.49,.69),60),(330,(4.02,-.66,.62),(2.40,-.46,.61),60)],.55)]
from mathutils import Quaternion,Euler
for si,(a,b,ks,hd) in enumerate(SEG):
    F=[k[0] for k in ks];P=[V(k[1]) for k in ks];A_=[V(k[2]) for k in ks]
    for f in range(a,b):
        t=f/30;pp=K._spl(P,F,f)+V((K.noise(41+si,t*.5),K.noise(51+si,t*.55),K.noise(61+si,t*.6)))*.0035*hd;aa=K._spl(A_,F,f)
        q=(aa-pp).to_track_quat('-Z','Y')@Euler((.0016*hd*K.noise(71+si,t*.9),.0016*hd*K.noise(81+si,t*.8),.0025*hd*K.noise(91+si,t*.5))).to_quaternion()
        if f>a and q.dot(pq_)<0: q=-q
        pq_=q.copy(); cam.location=pp; cam.rotation_quaternion=q; cam.data.lens=ks[0][3]
        cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f);cam.data.keyframe_insert('lens',frame=f)
        hard=f==b-1
        for c in fcs(cam)+fcs(cam.data):
            if hard: c.keyframe_points[-1].interpolation='CONSTANT'
            else: c.keyframe_points[-1].interpolation='LINEAR'

def FB(f):
    return (CP.matrix_world@V((.17,-.05,.80))).lerp(PT[min(len(PT)-1,f-CUT[1])][0],K.smooth((f-160)/20))
def focus(f):
    if f<CUT[1]: return V((7.70,.05,.10)).lerp(V((6.60,.10,0)),K.smooth((f-46)/40)),K.ev(f,[(1,5.6),(46,5.6),(92,9),(140,9)])
    if f<CUT[2] and CP: return FB(f),8
    if f<CUT[2]: return V((5.84,.99,.955)).lerp(V((5.86,.99,.70)),K.smooth((f-160)/40)),8
    if f<CUT[3]: return V((6.05,.955,.004)),11
    return V((4.60,-.93,.8)).lerp(V((2.42,-.50,.50)),K.smooth((f-243)/26)),6.3
for f in range(1,FR+1):
    S.frame_set(f); pt,fs_=focus(f); d=cam.data.dof; d.focus_distance=max(.05,-(cam.matrix_world.inverted()@pt).z); d.aperture_fstop=fs_; d.keyframe_insert('focus_distance',frame=f); d.keyframe_insert('aperture_fstop',frame=f)
for c in fcs(cam.data):
    for k in c.keyframe_points:
        if round(k.co.x)+1 in CUT: k.interpolation='CONSTANT'
S.render.use_motion_blur=True; S.render.motion_blur_position='START'

K.prop('table_mess',(2.30,-.55,0),17,replace=('TABLE',))
K.shoes('sleep')

kb=K.kit('bucket')['bucket']; bpy.context.view_layer.update(); ks_=set(kb.children_recursive); old=next(o for o in D.objects if o.name.split('.')[0]=='pr_bucket' and o.type=='MESH' and o not in ks_); bb=[old.matrix_world@V(c) for c in old.bound_box]; kb.location=(sum(p.x for p in bb)/8,sum(p.y for p in bb)/8,min(p.z for p in bb))
silver=next(m for q in kb.children_recursive if q.type=='MESH' for m in q.data.materials if m and ('银' in m.name or 'silver' in m.name.lower())); silver.name='银_湿手印'
for q in list(D.objects):
    if q in ks_:
        if q.name.split('.')[0]=='pr_ice': q.hide_render=True
    elif q.name.split('.')[0] in('pr_bucket','pr_ice_bucket','pr_bottle','pr_wine','pr_cap','pr_ice'): q.hide_render=True
    elif q.name.split('.')[0] in('pr_cloche','pr_tray') and q.type=='MESH':
        q.data=q.data.copy()
        for i_,m in enumerate(q.data.materials):
            if m and 'silver' in m.name: q.data.materials[i_]=silver

for n_ in('rm_封面0','rm_封面2','rm_书页'):
    m=D.materials.get(n_)
    if not m: continue
    nt=m.node_tree; pb=next(q for q in nt.nodes if q.type=='BSDF_PRINCIPLED'); i_=pb.inputs['Base Color']
    if i_.links: hs=nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Value'].default_value=.22; nt.links.new(i_.links[0].from_socket,hs.inputs['Color']); nt.links.new(hs.outputs[0],i_)
    else: c=i_.default_value; i_.default_value=(c[0]*.22,c[1]*.22,c[2]*.22,1)

import s22_light as G
sun=G.day(cam,take='22-01',lamp='灯_台灯.002',warm=2.2,rest=.03); G.aim(CUT[3],at=(2.25,-.50,.45))
G.level(1,key=0,sky=.30); G.level(CUT[1],key=.22,sky=.5); G.level(CUT[2],key=.5,sky=.8); G.level(CUT[3],key=1,sky=1)
for q,pn,b in G._G['key']+G._G['sky']:
    for c in fcs(q) if hasattr(q,'animation_data') else []:
        for k in c.keyframe_points: k.interpolation='CONSTANT'
nt=S.world.node_tree
if nt.animation_data and nt.animation_data.action:
    for l in nt.animation_data.action.layers:
        for st in l.strips:
            for bg_ in st.channelbags:
                for c in bg_.fcurves:
                    for k in c.keyframe_points: k.interpolation='CONSTANT'
D.objects['灯_台灯.005'].data.energy=4.2

sh=D.objects['灯罩.002']; sh.data=sh.data.copy(); m=sh.data.materials[0].copy(); sh.data.materials[0]=m; nt=m.node_tree; ou=next(q for q in nt.nodes if q.type=='OUTPUT_MATERIAL' and q.inputs[0].links); ad=nt.nodes.new('ShaderNodeAddShader'); em_=nt.nodes.new('ShaderNodeEmission'); em_.inputs[0].default_value=(1,.50,.17,1); em_.inputs[1].default_value=.30; nt.links.new(ou.inputs[0].links[0].from_socket,ad.inputs[0]); nt.links.new(em_.outputs[0],ad.inputs[1]); nt.links.new(ad.outputs[0],ou.inputs[0])

rim=K.area((4.72,.35,1.25),(5.9,1.0,.7),0,.7,(.74,.88,1),'门洞雪光'); rim.data.shape='RECTANGLE'; rim.data.size=.9; rim.data.size_y=1.6
rc=D.collections.new('勾边只给大衣鱼鳞'); C.children.link(rc)
for q in [*K.parts(COAT),*[o for o in S.objects if o.name.startswith(('大衣绒','鱼鳞','肩雪','湿印','大理石','marble','水珠'))]]:
    if q.type=='MESH' and q.name not in rc.objects: rc.objects.link(q)
rim.light_linking.receiver_collection=rc

fr=K.area((7.45,-.62,1.55),(5.70,1.10,.80),0,.35,(1,.74,.48),'门外暖光'); fr.data.spread=1.6; fr.light_linking.receiver_collection=rc
for f,v in((1,0),(CUT[1],9),(CUT[2],3),(CUT[3],0)): fr.data.energy=v; fr.data.keyframe_insert('energy',frame=f)
for c in fcs(fr.data):
    for k in c.keyframe_points: k.interpolation='CONSTANT'
for f,v in((1,0),(CUT[1],16),(CUT[2],13),(CUT[3],0)): rim.data.energy=v; rim.data.keyframe_insert('energy',frame=f)
for c in fcs(rim.data):
    for k in c.keyframe_points: k.interpolation='CONSTANT'

for o_ in (lc,lc2,lk,el,st_,rim,fr,D.objects['灯_台灯.005']): G._mul(o_.data,2**(-.5-S.view_settings.exposure))

vs_=S.view_settings; E0=vs_.exposure
for f in range(1,FR+1):
    vs_.exposure=E0+(K.ev(f,[(239,.5),(256,1.9),(282,.1),(296,-.15)]) if f>=CUT[3] else 0); vs_.keyframe_insert('exposure',frame=f)
if CP:
    for o,m in SLOW: m.show_viewport=True
S.frame_set(1)
T.finish(cam)
