
TEX=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else os.path.join(os.path.dirname(os.path.abspath(__file__)),'tex')
OUTB=os.path.join(os.path.dirname(os.path.abspath(__file__)),'xray_lane.blend')
bpy.ops.wm.read_factory_settings(use_empty=True); SC=bpy.context.scene; SC.unit_settings.system='METRIC'
R=random.Random(2611); rng=np.random.default_rng(2611)
ROOT=D.collections.new('xray_lane'); SC.collection.children.link(ROOT); SUB={}
def sub(n):
    if n not in SUB: SUB[n]=D.collections.new('xl_'+n); ROOT.children.link(SUB[n])
    return SUB[n]
def link(o,c): sub(c).objects.link(o); return o
def empty(n,c,loc=(0,0,0),size=.1,kind='PLAIN_AXES',parent=None):
    o=link(D.objects.new(n,None),c); o.location=loc; o.empty_display_size=size; o.empty_display_type=kind; o.parent=parent; return o
def mesh(n,v,f,mat,c,uv=None,smooth=True,loc=(0,0,0),parent=None,sharp=None,mats=None,mi=None):
    me=D.meshes.new(n); me.from_pydata([tuple(map(float,p)) for p in v],[],[tuple(map(int,q)) for q in f]); me.materials.append(mat) if mats is None else [me.materials.append(m) for m in mats]
    if mi is not None: me.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
    if uv is not None:
        u=me.uv_layers.new(name='UV'); li=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',li); u.data.foreach_set('uv',np.asarray(uv,np.float32)[li].ravel())
    me.polygons.foreach_set('use_smooth',np.full(len(me.polygons),smooth)); me.validate(); me.update()
    if smooth and sharp: me.set_sharp_from_angle(angle=math.radians(sharp))
    o=link(D.objects.new(n,me),c); o.location=loc; o.parent=parent; return o
def frombm(n,bm,mat,c,smooth=True,sharp=35,loc=(0,0,0),parent=None):
    me=D.meshes.new(n); bm.normal_update(); bm.to_mesh(me); bm.free(); me.materials.append(mat); me.polygons.foreach_set('use_smooth',np.full(len(me.polygons),smooth)); smooth and me.set_sharp_from_angle(angle=math.radians(sharp)); o=link(D.objects.new(n,me),c); o.location=loc; o.parent=parent; return o
def box(n,a,b,mat,c,bev=.0015,seg=2,**k):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1)
    for v in bm.verts: v.co=Vector([(a[i]+b[i])/2+v.co[i]*(b[i]-a[i]) for i in range(3)])
    if bev: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=min(bev,*[(b[i]-a[i])*.45 for i in range(3)]),segments=seg,affect='EDGES')
    return frombm(n,bm,mat,c,**k)
def rrect(x0,x1,z0,z1,r,n=6):
    p=[]
    for cx,cz,a0 in ((x1-r,z0+r,-90),(x1-r,z1-r,0),(x0+r,z1-r,90),(x0+r,z0+r,180)):
        for k in range(n+1): a=math.radians(a0+90*k/n); p.append((cx+r*math.cos(a),cz+r*math.sin(a)))
    return p
def loft(loops,closed=True,cap0=False,cap1=False,flip=False):
    n=len(loops[0]); v=[p for l in loops for p in l]; f=[]
    for j in range(len(loops)-1):
        for i in range(n if closed else n-1): a=j*n+i; b=j*n+(i+1)%n; f.append((a,b,b+n,a+n))
    if cap0: f.append(tuple(range(n))[::-1])
    if cap1: f.append(tuple((len(loops)-1)*n+i for i in range(n)))
    return v,([q[::-1] for q in f] if flip else f)
def join(parts):
    V=[];F_=[]
    for v,f in parts: o=len(V); V+=list(v); F_+=[tuple(i+o for i in q) for q in f]
    return V,F_
def tube(P,r,k=6,cap=True):
    """render script"""
    P=[Vector(p) for p in P]; L=[]; up=Vector((0,0,1)); T0=(P[1]-P[0]).normalized(); u=T0.cross(up); u=u.normalized() if u.length>1e-4 else Vector((1,0,0))
    for i,p in enumerate(P):
        t=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized(); u=(u-t*u.dot(t)).normalized(); w=t.cross(u); q=r[i] if hasattr(r,'__len__') else r; L.append([p+(u*math.cos(2*pi*a/k)+w*math.sin(2*pi*a/k))*q for a in range(k)])
    return loft(L,cap0=cap,cap1=cap,flip=False)
def lathe(prof,k=32,axis='z'):
    L=[]
    for r,z in prof: L.append([(r*math.cos(2*pi*a/k),r*math.sin(2*pi*a/k),z) if axis=='z' else ((z,r*math.cos(2*pi*a/k),r*math.sin(2*pi*a/k))) for a in range(k)])
    return loft(L)

IM={}
def img(n):
    if n not in IM: IM[n]=D.images.load(f'{TEX}/{n}.jpg'); IM[n].colorspace_settings.name='Non-Color'
    return IM[n]
class M:
    def __init__(s,name):
        s.m=D.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.t.nodes.clear(); s.out=s.n('ShaderNodeOutputMaterial'); s.x=0
    def n(s,t,I=None,**k):
        q=s.t.nodes.new(t)
        for a,v in k.items(): setattr(q,a,v)
        for a,v in (I or {}).items(): s.set(q.inputs[a],v)
        return q
    def set(s,i,v):
        if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,i)
        elif isinstance(v,bpy.types.Node): s.t.links.new(v.outputs[0],i)
        else: i.default_value=((*v,1) if i.type=='RGBA' and len(v)==3 else v) if hasattr(v,'__len__') else v
    def ma(s,op,a,b=0.,c=0.,clamp=False):
        q=s.n('ShaderNodeMath',operation=op,use_clamp=clamp)
        for i,v in zip(q.inputs,(a,b,c)): s.set(i,v)
        return q.outputs[0]
    def mul(s,a,b): return s.ma('MULTIPLY',a,b)
    def add(s,a,b,c=True): return s.ma('ADD',a,b,clamp=c)
    def step(s,x,a,b,lo=0.,hi=1.): q=s.n('ShaderNodeMapRange',{0:x,1:a,2:b,3:lo,4:hi},interpolation_type='SMOOTHSTEP'); return q.outputs[0]
    def mix(s,f,a,b): q=s.n('ShaderNodeMix',data_type='RGBA'); s.set(q.inputs[0],f); s.set(q.inputs[6],a); s.set(q.inputs[7],b); return q.outputs[2]
    def fmix(s,f,a,b): q=s.n('ShaderNodeMix',data_type='FLOAT'); s.set(q.inputs[0],f); s.set(q.inputs[2],a); s.set(q.inputs[3],b); return q.outputs[0]
    def obj(s): return s.n('ShaderNodeTexCoord').outputs['Object']
    def uv(s): return s.n('ShaderNodeTexCoord').outputs['UV']
    def map(s,co,scale=(1,1,1),loc=(0,0,0),rot=(0,0,0)): return s.n('ShaderNodeMapping',{0:co,1:loc,2:rot,3:scale}).outputs[0]
    def tex(s,name,co,scale=1.,rot=(0,0,0),loc=(0,0,0),box=.25,ext='REPEAT'):
        sc=scale if hasattr(scale,'__len__') else (scale,)*3; q=s.n('ShaderNodeTexImage',{0:s.map(co,sc,loc,rot)},image=img(name),extension=ext)
        if box is not None: q.projection='BOX'; q.projection_blend=box
        return q.outputs[0]
    def rgb(s,c): q=s.n('ShaderNodeSeparateColor',{0:c}); return q.outputs[0],q.outputs[1],q.outputs[2]
    def noise(s,co,scale,detail=4.,rough=.55,st=(1,1,1),loc=(0,0,0),dist=0.): return s.n('ShaderNodeTexNoise',{0:s.map(co,st,loc),'Scale':scale,'Detail':detail,'Roughness':rough,'Distortion':dist}).outputs[0]
    def bump(s,h,dist,strength=1.,nor=None):
        q=s.n('ShaderNodeBump',{'Height':h,'Distance':dist,'Strength':strength}); nor is not None and s.set(q.inputs['Normal'],nor); return q.outputs[0]
    def ao(s,d=.02,samples=4,inside=False): return s.n('ShaderNodeAmbientOcclusion',{'Distance':d},samples=samples,inside=inside).outputs[1]
    def edge(s,r=.0015,co=None,nscale=350,lo=.02,hi=.22):
        """render script"""
        b=s.n('ShaderNodeBevel',{0:r},samples=4).outputs[0]; g=s.n('ShaderNodeNewGeometry').outputs['Normal']; d=s.n('ShaderNodeVectorMath',{0:b,1:g},operation='DOT_PRODUCT').outputs['Value']; e=s.ma('SUBTRACT',1.,d); return s.step(s.mul(e,s.noise(co or s.obj(),nscale,3)),lo*.25,hi*.25)
    def up(s): return s.step(s.n('ShaderNodeSeparateXYZ',{0:s.n('ShaderNodeNewGeometry').outputs['Normal']}).outputs[2],.55,.98)
    def pbr(s,**k):
        q=s.n('ShaderNodeBsdfPrincipled',{a.replace('_',' '):v for a,v in k.items()}); s.t.links.new(q.outputs[0],s.out.inputs[0]); return q
    def done(s): return s.m
def simple(name,col,rough=.5,metal=0.,bumpscale=0,bd=.0002,**k):
    m=M(name); o=m.obj(); d=m.rgb(m.tex('mask_dirt',o,3.1)); r=m.add(m.mul(m.ma('SUBTRACT',d[1],.4),.25),rough); kk=dict(Base_Color=m.mix(m.mul(d[1],.35),col,tuple(c*.45+.02 for c in col)),Roughness=r,Metallic=metal,**k)
    if bumpscale: kk['Normal']=m.bump(m.noise(o,bumpscale,2),bd)
    m.pbr(**kk); return m.done()
def mat_belt():
    m=M('XL_belt_rubber'); uv=m.uv(); s=m.n('ShaderNodeSeparateXYZ',{0:uv}); x,v=s.outputs[0],s.outputs[1]
    c=m.n('ShaderNodeCombineXYZ',{0:m.add(m.ma('DIVIDE',x,2*BW),.5,False),1:m.ma('DIVIDE',v,LOOP/4.5)}).outputs[0]; W,G,B=m.rgb(m.tex('belt_wear',c,box=None))
    jv=m.ma('SUBTRACT',m.ma('FLOORED_MODULO',m.add(v,LOOP/2,False),LOOP),LOOP/2); jc=m.n('ShaderNodeCombineXYZ',{0:m.add(m.ma('DIVIDE',x,2*BW),.5,False),1:m.add(m.ma('DIVIDE',jv,.257),.5,False)}).outputs[0]; JF,JG,JD=m.rgb(m.tex('belt_joint',jc,box=None,ext='CLIP'))
    we=m.tex('belt_weave',uv,1/.046,box=None); we2=m.noise(uv,1400,2); weav=m.mul(we,m.ma('SUBTRACT',1.,m.mul(JF,.80)))
    dust=m.noise(uv,34,5,.65); valley=m.step(we,.62,.18)
    lite=m.mul(W,m.add(.45,m.mul(we,.9),False)); col=m.mix(m.step(lite,.13,.95),(.0075,.0078,.0082),(.115,.113,.108)); col=m.mix(m.mul(m.mul(valley,m.step(dust,.44,.72)),.55),col,(.105,.098,.088)); col=m.mix(m.mul(JD,.55),col,(.15,.145,.135)); col=m.mix(m.mul(JF,.35),col,(.012,.012,.013))
    h=m.add(m.mul(weav,.55),m.mul(we2,.05),False); n=m.bump(h,.00034); n=m.bump(G,.0011,1.,n); n=m.bump(m.mul(JG,-1.),.0007,1.,n)
    r=m.add(m.add(m.fmix(we,.72,.50),m.mul(m.ma('SUBTRACT',B,.55),-.25),False),m.mul(W,.18),False); r=m.fmix(JF,r,.36); m.pbr(Base_Color=col,Roughness=r,Normal=n,Specular_IOR_Level=.42); return m.done()
def mat_belt_edge():
    m=M('XL_belt_edge'); o=m.uv(); n=m.noise(o,500,3,st=(1,.25,1)); m.pbr(Base_Color=m.mix(m.step(n,.35,.7),(.03,.03,.031),(.16,.155,.145)),Roughness=.85,Normal=m.bump(n,.0005)); return m.done()
def mat_steel(name='XL_stainless',along=1,rough=.30,col=(.56,.555,.54),dirt=1.):
    m=M(name); o=m.obj(); st=[260,260,260]; st[along]=6; g=m.noise(o,1.,3,.6,st=tuple(st)); st2=[900,900,900]; st2[along]=14; g2=m.noise(o,1.,2,.6,st=tuple(st2)); rot=(0,0,0) if along==0 else (0,0,pi/2)
    a,b,c=m.rgb(m.tex('mask_scratch',o,2.6,rot)); a2,b2,_=m.rgb(m.tex('mask_scratch',o,5.3,rot,(.31,.17,.4))); fp,gr,du=m.rgb(m.tex('mask_dirt',o,3.7,(0,.2,.4)))
    big=m.noise(o,7,4); ao=m.step(m.ao(.012),.95,.35); sc=m.add(m.mul(a,.6),m.mul(b2,.7)); e=m.edge(.0012,o)
    cc=m.mix(m.mul(g,.5),col,tuple(x*.72 for x in col)); cc=m.mix(m.mul(m.add(m.mul(ao,.8),m.mul(m.step(m.mul(gr,big),.25,.55),.35)),dirt),cc,(.10,.088,.072)); cc=m.mix(m.mul(sc,.35),cc,(.75,.75,.74))
    r=m.add(m.add(rough,m.mul(m.ma('SUBTRACT',g,.5),.26),False),m.add(m.mul(fp,.22),m.mul(gr,.16))); r=m.add(r,m.mul(ao,.25)); n=m.bump(m.add(m.mul(g2,.5),m.mul(g,.5),False),.00007); n=m.bump(m.add(m.mul(sc,-1.),m.mul(m.noise(o,16,2),6.),False),.00010,1.,n)
    m.pbr(Base_Color=cc,Metallic=m.ma('SUBTRACT',1.,m.mul(ao,.5)),Roughness=r,Normal=n,Anisotropic=.45); return m.done()
def mat_roller():
    m=M('XL_roller_steel'); uv=m.uv(); r0=m.n('ShaderNodeObjectInfo').outputs['Random']; loc=m.n('ShaderNodeCombineXYZ',{0:m.mul(r0,7.),1:m.mul(r0,3.)}); o=m.n('ShaderNodeVectorMath',{0:uv,1:loc},operation='ADD').outputs[0]
    g=m.noise(o,1.,3,.6,st=(420,9,1)); a,b,c=m.rgb(m.tex('mask_scratch',o,2.2,box=None)); a2,b2,c2=m.rgb(m.tex('mask_scratch',o,3.7,(0,0,pi/2),box=None)); fp,gr,du=m.rgb(m.tex('mask_dirt',o,2.9,box=None))
    ring=m.noise(o,1.,3,.7,st=(60,.4,1)); sc=m.add(m.mul(a2,.8),m.mul(b,.6)); band=m.step(ring,.46,.72); cc=m.mix(m.mul(g,.45),(.57,.565,.55),(.40,.395,.38)); cc=m.mix(m.mul(m.mul(gr,band),.55),cc,(.11,.10,.085)); cc=m.mix(m.mul(sc,.3),cc,(.76,.76,.75))
    r=m.add(m.add(.20,m.mul(g,.16),False),m.add(m.mul(band,.16),m.add(m.mul(fp,.16),m.mul(gr,.14)))); n=m.bump(g,.00005); n=m.bump(m.add(m.mul(sc,-.8),m.mul(m.noise(o,26,2,st=(1,1,1)),5.),False),.00012,1.,n); m.pbr(Base_Color=cc,Metallic=1.,Roughness=r,Normal=n,Anisotropic=.5); return m.done()
def mat_powder(name,col,scuff=1.,peel=.00006):
    m=M(name); o=m.obj(); a,b,c=m.rgb(m.tex('mask_scratch',o,1.7,(0,0,0),(.2,.4,.1))); a2,b2,c2=m.rgb(m.tex('mask_scratch',o,3.9,(.3,.5,1.1))); fp,gr,du=m.rgb(m.tex('mask_dirt',o,1.9)); z=m.n('ShaderNodeSeparateXYZ',{0:o}).outputs[2]
    ao=m.step(m.ao(.018),.97,.40); e=m.edge(.0022,o,260); low=m.step(z,1.12,.74); hit=m.mul(m.step(m.noise(o,9,5,.6),.52,.68),low); black=m.mul(m.mul(m.add(m.mul(b,.9),m.mul(a2,.5)),hit),scuff)
    peelh=m.add(m.noise(o,620,2,.4),m.mul(m.noise(o,190,2),.7),False); chip=m.step(m.add(e,m.mul(m.step(m.noise(o,140,3),.70,.74),low)),.45,.55)
    cc=m.mix(m.mul(m.step(gr,.35,.9),.22),col,tuple(x*.55 for x in col)); cc=m.mix(m.mul(m.noise(o,3.5,3),.25),cc,tuple(x*y for x,y in zip(col,(.86,.82,.72)))); cc=m.mix(m.mul(black,.8),cc,(.02,.02,.021)); cc=m.mix(m.mul(ao,.60),cc,(.055,.048,.040)); cc=m.mix(m.mul(m.add(c2,a),m.mul(low,.30)),cc,tuple(min(1,x*1.3) for x in col))
    prim=m.step(chip,.3,.9); cc=m.mix(prim,cc,(.23,.225,.215)); r=m.add(m.add(.40,m.mul(gr,.16),False),m.add(m.mul(fp,.14),m.mul(ao,.2))); n=m.bump(peelh,peel); n=m.bump(m.add(m.mul(prim,-1.),m.mul(m.add(b,c2),-.25),False),.00018,1.,n)
    m.pbr(Base_Color=cc,Roughness=r,Metallic=m.mul(prim,.7),Normal=n,Coat_Weight=m.mul(m.ma('SUBTRACT',1.,prim),.15),Coat_Roughness=.35); return m.done()
def mat_vinyl():
    m=M('XL_lead_vinyl'); uv=m.uv(); oi=m.n('ShaderNodeObjectInfo').outputs['Random']; W,G,B=m.rgb(m.tex('strip_dirt',uv,box=None)); o=m.map(uv,(.56,.6,1)); gr=m.tex('vinyl_grain',o,9.,box=None); gr2=m.noise(o,1500,2); du=m.noise(o,14,5,.65)
    base=m.mix(oi,(.026,.027,.030),(.044,.045,.048)); cc=m.mix(m.step(W,.10,.80),base,(.27,.265,.25)); cc=m.mix(m.mul(m.step(B,.2,.8),.35),cc,(.080,.071,.058)); cc=m.mix(m.mul(m.step(gr,.52,.35),m.mul(m.step(du,.45,.7),.4)),cc,(.095,.09,.082))
    n=m.bump(m.add(gr,m.mul(gr2,.12),False),.00030); n=m.bump(G,.0008,1.,n); n=m.bump(m.noise(o,11,3),.0028,1.,n); r=m.add(m.fmix(gr,.60,.42),m.add(m.mul(W,.18),m.mul(m.ma('SUBTRACT',.4,B),.12),False)); m.pbr(Base_Color=cc,Roughness=r,Normal=n,Specular_IOR_Level=.45); return m.done()
def mat_vinyl_edge():
    m=M('XL_lead_vinyl_cut'); o=m.obj(); n=m.noise(o,420,3,st=(1,1,1)); m.pbr(Base_Color=m.mix(m.step(n,.35,.65),(.11,.11,.115),(.27,.27,.275)),Roughness=.7,Metallic=.15,Normal=m.bump(n,.0004)); return m.done()
def mat_bin():
    m=M('XL_bin_plastic'); o=m.obj(); a,b,c=m.rgb(m.tex('mask_scratch',o,2.1,(0,0,.3),(.1,.2,.3))); a2,b2,c2=m.rgb(m.tex('mask_scratch',o,3.3,(.1,.2,1.9))); a3,b3,c3=m.rgb(m.tex('mask_scratch',o,5.7,(1.1,.2,.7),(.4,.6,.2))); fp,gr,du=m.rgb(m.tex('mask_dirt',o,2.7,(0,.3,.2)))
    ao=m.step(m.ao(.03),.95,.45); e=m.edge(.004,o,90,.03,.4); u=m.up(); sc=m.add(m.add(m.mul(a,.7),m.mul(b2,.9)),m.add(m.mul(c,.7),m.mul(c3,.45))); big=m.noise(o,6,4,.6); base=m.mix(big,(.145,.150,.156),(.185,.190,.195))
    white=m.add(m.mul(sc,m.add(.30,m.mul(u,.45),False)),m.mul(e,.45)); cc=m.mix(m.mul(white,.75),base,(.46,.465,.46)); cc=m.mix(m.mul(m.mul(b3,m.step(m.noise(o,8,3),.5,.62)),.8),cc,(.018,.018,.019)); cc=m.mix(m.add(m.mul(ao,.55),m.mul(m.mul(m.step(gr,.4,.8),u),.25)),cc,(.050,.044,.036)); cc=m.mix(m.mul(m.step(du,.35,.8),m.mul(u,.4)),cc,(.36,.35,.33))
    rim=m.step(m.n('ShaderNodeSeparateXYZ',{0:o}).outputs[2],.090,.111); gm=m.step(m.noise(o,34,6,.72),.47,.66); cc=m.mix(m.mul(m.mul(rim,gm),.72),cc,(.030,.028,.026)); cc=m.mix(m.mul(m.mul(rim,m.step(m.noise(o,1.,4,.7,st=(260,40,200)),.56,.70)),.55),cc,(.40,.40,.39))
    g=m.noise(o,1900,2,.5); n=m.bump(g,.00009); n=m.bump(m.mul(sc,-1.),.00022,1.,n); n=m.bump(m.noise(o,12,2),.0009,1.,n); r=m.add(m.add(.38,m.mul(white,.22),False),m.add(m.mul(fp,.14),m.mul(ao,.2))); m.pbr(Base_Color=cc,Roughness=r,Normal=n,Subsurface_Weight=.06,Subsurface_Radius=(.004,.004,.004),Subsurface_Scale=.5); return m.done()
def mat_film():
    m=M('XL_clear_film'); uv=m.uv(); a,b,c=m.rgb(m.tex('mask_scratch',uv,2.4,box=None)); a2,b2,c2=m.rgb(m.tex('mask_scratch',uv,3.6,(0,0,1.2),(.3,.1,0),box=None)); fp,gr,du=m.rgb(m.tex('mask_dirt',uv,3.3,(0,0,.5),box=None)); sc=m.add(m.add(m.mul(a,.35),m.mul(b2,.8)),m.add(m.mul(c,.9),m.mul(c2,.6)))
    tr=m.n('ShaderNodeBsdfTransparent',{0:(.955,.965,.968)}); r=m.add(m.add(.055,m.mul(fp,.22),False),m.mul(gr,.05)); nn=m.bump(m.add(m.noise(uv,45,3),m.mul(sc,-.05),False),.0011); gl=m.n('ShaderNodeBsdfGlossy',{'Roughness':r,'Normal':nn}); fr=m.n('ShaderNodeFresnel',{0:1.52,1:nn}); mx=m.n('ShaderNodeMixShader',{0:m.mul(fr.outputs[0],1.75),1:tr,2:gl})
    df=m.n('ShaderNodeBsdfDiffuse',{0:(.80,.82,.83)}); df2=m.n('ShaderNodeBsdfTranslucent',{0:(.80,.82,.83)}); ds=m.n('ShaderNodeMixShader',{0:.4,1:df,2:df2}); f=m.add(m.add(.018,m.mul(sc,.34),False),m.add(m.mul(fp,.045),m.mul(m.step(du,.45,.9),.22))); mm=m.n('ShaderNodeMixShader',{0:f,1:mx,2:ds}); m.t.links.new(mm.outputs[0],m.out.inputs[0]); return m.done()
def mat_paper(name,ink=None,page=None,cs=1.,cr=1.,ci=.8):
    m=M(name); uv=m.uv(); h,rd,fi=m.rgb(m.tex('crease',uv,(cs,cs,1),box=None)); base=(.78,.775,.755) if page is None else m.tex(page,uv,box=None)
    if page is not None: q=m.n('ShaderNodeGamma',{0:base,1:2.2}); base=q.outputs[0]
    fp,gr,du=m.rgb(m.tex('mask_dirt',uv,1.3,box=None)); cc=m.mix(m.mul(gr,.10),base,(.50,.45,.36)); cc=m.mix(m.mul(rd,.22),cc,(.42,.40,.36)); fz=m.noise(uv,240,3); r=.82
    n=m.bump(fz,.00012); n=m.bump(h,.0035*cr,1.,n)
    if ink:
        i=m.tex(ink,uv,box=None,ext='CLIP'); i=m.mul(i,m.ma('SUBTRACT',1.,m.mul(m.step(rd,.45,.95),.75))); cc=m.mix(m.mul(i,.965),cc,(.012,.012,.013)); r=m.fmix(i,.82,.40); n=m.bump(i,.00003,1.,n)
    p=m.pbr(Base_Color=cc,Roughness=r,Normal=n,Specular_IOR_Level=.3); tl=m.n('ShaderNodeBsdfTranslucent',{0:cc}); mx=m.n('ShaderNodeMixShader',{0:.16,1:p.outputs[0],2:tl.outputs[0]}); m.t.links.new(mx.outputs[0],m.out.inputs[0]); return m.done()
def mat_labels():
    m=M('XL_labels'); uv=m.uv(); q=m.n('ShaderNodeGamma',{0:m.tex('labels',uv,box=None),1:2.2}).outputs[0]; o=m.obj(); a,b,c=m.rgb(m.tex('mask_scratch',o,4.1)); fp,gr,du=m.rgb(m.tex('mask_dirt',o,4.)); cc=m.mix(m.mul(m.step(gr,.3,.9),.3),q,(.12,.10,.08)); cc=m.mix(m.mul(b,.5),cc,(.42,.41,.39)); m.pbr(Base_Color=cc,Roughness=m.add(.34,m.add(m.mul(fp,.2),m.mul(gr,.2)),False),Normal=m.bump(m.add(m.mul(b,-1.),m.mul(m.noise(o,60,2),.5),False),.00015)); return m.done()
def mat_tape():
    m=M('XL_warning_tape'); uv=m.uv(); y,g,d=m.rgb(m.tex('tape',uv,box=None)); c=m.mix(y,(.016,.016,.017),(.60,.36,.018)); c=m.mix(m.mul(d,.50),c,(.10,.085,.06)); p=m.n('ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':m.add(.36,m.mul(d,.3),False),'Normal':m.bump(g,.00025)}); mx=m.n('ShaderNodeMixShader',{0:m.step(g,.3,.6),1:m.n('ShaderNodeBsdfTransparent').outputs[0],2:p.outputs[0]}); m.t.links.new(mx.outputs[0],m.out.inputs[0]); return m.done()
def mat_fabric():
    m=M('XL_chair_fabric'); o=m.obj(); h,ao,c=m.rgb(m.tex('fabric_h',o,1/.16,box=.15)); big=m.noise(o,5,4); fp,gr,du=m.rgb(m.tex('mask_dirt',o,2.2)); z=m.n('ShaderNodeSeparateXYZ',{0:o}); worn=m.mul(m.step(m.noise(o,9,4,.6),.40,.66),m.step(m.n('ShaderNodeSeparateXYZ',{0:m.n('ShaderNodeNewGeometry').outputs['Normal']}).outputs[2],-.1,.8)); me=m.noise(o,900,2)
    cc=m.mix(me,(.020,.052,.125),(.040,.090,.190)); cc=m.mix(m.mul(m.step(h,.35,.75),.45),cc,(.075,.135,.235)); cc=m.mix(m.mul(worn,.45),cc,(.130,.165,.215)); cc=m.mix(m.mul(m.step(m.mul(gr,big),.22,.5),.45),cc,(.030,.035,.048)); cc=m.mix(m.mul(m.ma('SUBTRACT',1.,ao),.7),cc,(.006,.010,.022)); lint=m.step(m.noise(o,310,2,st=(1,.35,1)),.735,.77); cc=m.mix(m.mul(lint,.6),cc,(.35,.35,.34))
    n=m.bump(h,.0010); n=m.bump(m.noise(o,14,3),.0030,1.,n); m.pbr(Base_Color=cc,Roughness=.88,Normal=n,Sheen_Weight=.35,Sheen_Roughness=.45,Sheen_Tint=(.5,.62,.8),Specular_IOR_Level=.2); return m.done()
def mat_plain(name,col,rough=.45,g=1500,bd=.00010,wear=.5):
    m=M(name); o=m.obj(); a,b,c=m.rgb(m.tex('mask_scratch',o,3.3,(.2,.4,.6))); fp,gr,du=m.rgb(m.tex('mask_dirt',o,3.)); ao=m.step(m.ao(.012),.95,.4); u=m.up(); e=m.edge(.0015,o,200)
    lt=tuple(min(1,x*2.2+.05) for x in col); cc=m.mix(m.mul(m.add(m.add(m.mul(b,.6),m.mul(c,.5)),m.mul(e,.5)),wear),col,lt); cc=m.mix(m.mul(m.add(m.step(du,.4,.9),.25),m.mul(u,.35)),cc,(.22,.21,.19)); cc=m.mix(m.mul(ao,.4),cc,(.05,.044,.036)); n=m.bump(m.noise(o,g,2),bd); n=m.bump(m.mul(m.add(b,c),-1.),.00012,1.,n); m.pbr(Base_Color=cc,Roughness=m.add(rough,m.add(m.mul(gr,.15),m.mul(fp,.12)),False),Normal=n); return m.done()
RUB=mat_belt(); RUBE=mat_belt_edge(); STEEL=mat_steel(); STEELX=mat_steel('XL_stainless_x',0,.26); ROLL=mat_roller(); HOODM=mat_steel('XL_hood_stainless',2,.33,(.50,.505,.505),1.25); POW=mat_powder('XL_powder_coat',(.50,.505,.49)); POWIN=mat_powder('XL_tunnel_lining',(.20,.205,.205),1.2,.00004); VIN=mat_vinyl(); VINE=mat_vinyl_edge(); BIN=mat_bin(); FILM=mat_film(); LAB=mat_labels(); TAPE=mat_tape(); FAB=mat_fabric()
BLK=mat_plain('XL_black_plastic',(.012,.012,.013),.42); NYL=mat_plain('XL_chair_nylon',(.014,.014,.015),.48,900,.00016); RUBB=mat_plain('XL_soft_rubber',(.017,.017,.018),.62,1200,.0001); LINT=simple('XL_lint',(.42,.40,.36),.95); LINTD=simple('XL_lint_dark',(.05,.055,.075),.95); CRUMB=simple('XL_grit',(.20,.17,.13),.9,bumpscale=900); FRAY=simple('XL_fray_thread',(.10,.098,.092),.9); LENS=simple('XL_sensor_lens',(.09,.004,.004),.08); CARBON=simple('XL_detector_window',(.010,.010,.011),.30); RIV=mat_steel('XL_fastener',0,.34,(.50,.49,.47),1.)
PAP=mat_paper('XL_label_paper','slip_ink'); PG0=mat_paper('XL_page_0',None,'paper0',.8,.35); PG1=mat_paper('XL_page_1',None,'paper1',.8,.35); CLIPM=mat_paper('XL_scrap_paper',None,None,2.,1.2); BTAPE=simple('XL_packing_tape',(.30,.17,.060),.22,Transmission_Weight=.25); CTAPE=M('XL_clear_tape');
_g=CTAPE.n('ShaderNodeBsdfGlossy',{'Roughness':.12,'Normal':CTAPE.bump(CTAPE.noise(CTAPE.uv(),70,3),.0010)}); _f=CTAPE.n('ShaderNodeFresnel',{0:1.5}); _x=CTAPE.n('ShaderNodeMixShader',{0:CTAPE.mul(_f.outputs[0],1.8),1:CTAPE.n('ShaderNodeBsdfTransparent',{0:(.93,.925,.89)}).outputs[0],2:_g.outputs[0]}); _y=CTAPE.n('ShaderNodeMixShader',{0:CTAPE.add(.02,CTAPE.mul(CTAPE.step(CTAPE.noise(CTAPE.uv(),130,3),.5,.7),.10)),1:_x.outputs[0],2:CTAPE.n('ShaderNodeBsdfDiffuse',{0:(.75,.73,.66)}).outputs[0]}); CTAPE.t.links.new(_y.outputs[0],CTAPE.out.inputs[0]); CTAPE=CTAPE.done()

RUN=empty('XL_run','belt',(0,0,ZB),.15,'SINGLE_ARROW'); JO=empty('XL_joint','belt',(0,-.45,0),.05,'CUBE',RUN)
def loop_group():
    g=D.node_groups.new('XL_belt_loop','GeometryNodeTree'); I=g.interface; I.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); I.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');
    n=g.nodes; l=g.links.new; gi=n.new('NodeGroupInput'); go=n.new('NodeGroupOutput'); oi=n.new('GeometryNodeObjectInfo'); oi.transform_space='ORIGINAL'; oi.inputs[0].default_value=JO
    def ma(op,a,b=0.,c=0.):
        q=n.new('ShaderNodeMath'); q.operation=op
        for i,v in zip(q.inputs,(a,b,c)): l(v,i) if isinstance(v,bpy.types.NodeSocket) else setattr(i,'default_value',v)
        return q.outputs[0]
    def cl(x,a,b): return ma('MINIMUM',ma('MAXIMUM',x,a),b)
    P=n.new('GeometryNodeInputPosition'); s=n.new('ShaderNodeSeparateXYZ'); l(P.outputs[0],s.inputs[0]); r=n.new('ShaderNodeSeparateXYZ'); l(oi.outputs['Location'],r.inputs[0])
    A=2*Y0;C=pi*RO; q=ma('FLOORED_MODULO',ma('ADD',ma('ADD',s.outputs[1],r.outputs[1]),Y0),LOOP)
    a=ma('ADD',cl(ma('DIVIDE',ma('SUBTRACT',q,A),RO),0,pi),cl(ma('DIVIDE',ma('SUBTRACT',q,2*A+C),RO),0,pi)); yc=ma('ADD',-Y0,ma('SUBTRACT',cl(q,0,A),cl(ma('SUBTRACT',q,A+C),0,A))); rr=ma('ADD',s.outputs[2],RO)
    y=ma('ADD',yc,ma('MULTIPLY',ma('SINE',a),rr)); z=ma('ADD',ma('MULTIPLY',ma('COSINE',a),rr),ZB-RO); c=n.new('ShaderNodeCombineXYZ'); l(s.outputs[0],c.inputs[0]); l(y,c.inputs[1]); l(z,c.inputs[2]); sp=n.new('GeometryNodeSetPosition'); l(gi.outputs[0],sp.inputs[0]); l(c.outputs[0],sp.inputs['Position']); l(sp.outputs[0],go.inputs[0]); return g
GN=loop_group()
def looped(o):
    m=o.modifiers.new('XL_loop','NODES'); m.node_group=GN; return o
def nz(*p): return noise.noise(Vector(p))
ns=1860; xs=[-BW+.0,-BW+.0006,-BW+.004]+[-BW+.02+i*(2*BW-.04)/12 for i in range(13)]+[BW-.004,BW-.0006,BW]; k=len(xs); V=[];U=[]
def hh(x,s):
    w=2*pi*s/LOOP; c=(math.cos(w)*1.5,math.sin(w)*1.5); e=max(0,(abs(x)-.27)/.073); return .00035*nz(c[0]*9,c[1]*9,x*5)+.0011*e*e*max(0,nz(c[0]*6,c[1]*6,math.copysign(3,x))+.25)
for j in range(ns+1):
    s=LOOP*j/ns; w=2*pi*(j%ns)/ns; c=(math.cos(w)*1.5,math.sin(w)*1.5)
    for sgn in (1,-1):
        for i,x in enumerate(xs if sgn>0 else xs[::-1]):
            ed=.0006*nz(c[0]*160,c[1]*160,math.copysign(5,x))+.0010*nz(c[0]*22,c[1]*22,math.copysign(9,x)); e=(i in(0,k-1)); xx=x+(ed if abs(x)>BW-.005 else 0); h=hh(x,LOOP*(j%ns)/ns); z=h-(.0007 if e else 0) if sgn>0 else h-TH+(.0004 if e else 0); V.append((xx,s,z)); U.append((xx,s))
F_=[];mi=[];m2=2*k
for j in range(ns):
    for i in range(m2): a=j*m2+i;b=j*m2+(i+1)%m2; F_.append((a,b,b+m2,a+m2)); mi.append(1 if i in (0,k-2,k-1,m2-1) or i>=k else 0)
BELT=looped(mesh('XL_belt',V,F_,None,'belt',uv=U,mats=[RUB,RUBE],mi=mi,sharp=50))

def fibre(x,y,L,r,curl,lift=.0006,k=3,n=9):
    a=R.uniform(0,2*pi); P=[]; p=Vector((x,y,r)); c=R.gauss(0,curl);
    for i in range(n): P.append(p.copy()); a+=c/n+R.gauss(0,.22); p=p+Vector((math.cos(a),math.sin(a),0))*L/n; p.z=r+lift*max(0,math.sin(pi*i/n+R.gauss(0,.2)))*R.random()
    return tube(P,r,k)
A_=[];B_=[];C_=[];E_=[]
for i in range(560): (A_ if R.random()<.68 else B_).append(fibre(R.uniform(-.335,.335),R.uniform(0,LOOP),R.choice([.004,.006,.009,.014,.022]),R.uniform(.00003,.00008),R.choice([.5,2,5,9]),.0012))
for i in range(26):
    x,y=R.uniform(-.32,.32),R.uniform(0,LOOP)
    for q in range(16): (A_ if i%3 else B_).append(fibre(x+R.gauss(0,.0012),y+R.gauss(0,.0014),.006,.00004,14,.0016))
for i in range(900):
    r=R.choice([.00015,.0002,.0003,.0004,.0006])*R.uniform(.7,1.4); x,y=(R.uniform(-.337,.337),R.uniform(0,LOOP)) ; v=[(x+r*R.uniform(.6,1.2)*a,y+r*R.uniform(.6,1.3)*b,max(0,r*(c+.6)*R.uniform(.7,1.1))) for a,b,c in ((1,0,0),(0,1,0),(-1,0,0),(0,-1,0),(0,0,1),(0,0,-1))]; C_.append((v,[(0,1,4),(1,2,4),(2,3,4),(3,0,4),(1,0,5),(2,1,5),(3,2,5),(0,3,5)]))
for i in range(2300):
    sd=R.choice([-1,1]); y=R.uniform(0,LOOP); d=nz(y*7,sd*3,0);
    if d<R.uniform(-.35,.45): continue
    L=R.gammavariate(1.6,.0011)*(1+3*max(0,d)); a=R.gauss(0,.9); p=Vector((sd*(BW-.0006),y,-TH*R.uniform(.15,.75))); P=[]
    for q in range(5): P.append(p.copy()); a+=R.gauss(0,.3); p=p+Vector((sd*math.cos(a),math.sin(a),R.gauss(0,.35)))*L/4
    E_.append(tube(P,R.uniform(.00005,.00011),3))
for n_,p_,m_ in (('XL_belt_lint',A_,LINT),('XL_belt_lint_dark',B_,LINTD),('XL_belt_grit',C_,CRUMB),('XL_belt_fray',E_,FRAY)): v,f=join(p_); looped(mesh(n_,v,f,m_,'belt'))
def sheet(w,h,nx,ny,fz,x0=0,y0=0,rot=0,jag=0,seed=0):
    V=[];U=[];c,s=math.cos(rot),math.sin(rot)
    for j in range(ny+1):
        for i in range(nx+1):
            u,v=i/nx-.5,j/ny-.5; x,y=u*w,v*h
            if jag and j in(0,ny): y+=jag*(nz(i*.9,seed,j)+.6*nz(i*3.1,seed,j))
            V.append((x0+x*c-y*s,y0+x*s+y*c,fz(u,v))); U.append((u+.5,v+.5))
    return V,[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)],U
for q,(x,y,w,h,rot,mt,cu) in enumerate(((.205,.62,.048,.085,.1,BTAPE,.006),(-.24,2.05,.048,.05,1.2,CTAPE,.004),(.03,3.33,.024,.07,-.5,BTAPE,.003),(-.13,4.72,.048,.11,.05,CTAPE,.007),(.28,5.9,.030,.022,.7,CLIPM,.004),(-.07,.28,.018,.027,2.1,CLIPM,.003),(-.29,7.4,.048,.06,-.2,BTAPE,.005),(.16,8.3,.026,.017,.4,CLIPM,.003))):
    v,f,u=sheet(w,h,14,18,lambda a,b:.00025+.00012*nz(a*9,b*9,q)+cu*max(0,(a*.8+b)-.42)**1.5*4+cu*.5*max(0,(-a+b*.4)-.52)*3,x,y,rot,.004,q); o=mesh(f'XL_belt_scrap_{q}',v,f,mt,'belt',uv=u); looped(o)
SOL=lambda o,t,off=0,rim=None:(lambda m:(setattr(m,'thickness',t),setattr(m,'offset',off),rim is not None and setattr(m,'material_offset_rim',rim)))(o.modifiers.new('thick','SOLIDIFY'))
for o in sub('belt').objects:
    if o.name.startswith('XL_belt_scrap') and o.data.materials[0]==CLIPM: SOL(o,.00012)

box('XL_slider_bed',(-XW+.004,-Y0+.05,.7435),(XW-.004,Y0-.05,ZB-TH-.0006),STEEL,'belt',.001)
for i,y in enumerate((-Y0,Y0)): v,f=lathe([(0,-.352),(RO-TH-.001,-.352),(RO-TH-.0004,-.350),(RO-TH-.0004,.350),(RO-TH-.001,.352),(0,.352)],40,'x'); mesh(f'XL_nose_roller_{i}',v,f,STEELX,'belt',loc=(0,y,ZB-RO),sharp=40)
def channel(n,y0,y1,sx,xi,xo,z0,z1,seed,c,dents=5,ret=.018,t=.0018):
    """render script"""
    r=.003; pts=[(xi+t,z1-.016),(xi,z1-.0155)]+[(xi+r-r*math.cos(a),z1-r+r*math.sin(a)) for a in np.linspace(0,pi/2,5)]+[(xi+(xo-xi)*q,z1) for q in (.25,.5,.75)]+[(xo-r+r*math.sin(a),z1-r+r*math.cos(a)) for a in np.linspace(0,pi/2,5)]+[(xo,z1+(z0-z1)*q) for q in (.15,.3,.45,.6,.75,.9)]+[(xo-r+r*math.cos(a),z0+r-r*math.sin(a)) for a in np.linspace(0,pi/2,4)]+[(xo-ret,z0)]
    ny=max(4,int((y1-y0)/.008)); rr=random.Random(seed); DN=[(rr.uniform(y0,y1),rr.choice(['top','web','edge','edge']),rr.uniform(.012,.05),rr.uniform(.0006,.0032)) for _ in range(dents)]; V=[]
    for j in range(ny+1):
        y=y0+(y1-y0)*j/ny
        for x,z in pts:
            dx=dz=0
            for dy,kd,w,a in DN:
                g=math.exp(-((y-dy)/w)**2)
                if kd=='top': dz-=a*.6*g*math.exp(-((x-(xi+xo)/2)/.018)**2)
                elif kd=='web': dx-=a*g*math.exp(-((z-(z0+z1)/2)/.03)**2)
                else: q=math.exp(-(((x-xo)**2+(z-z1)**2)/.012**2)); dx-=a*g*q; dz-=a*g*q
            w=.0005*nz(y*3,seed,x*20); V.append((sx*(x+dx+w*.5),y,z+dz+w))
    n_=len(pts); F_=[(j*n_+i,j*n_+i+1,(j+1)*n_+i+1,(j+1)*n_+i) for j in range(ny) for i in range(n_-1)]; F_=[q if sx>0 else q[::-1] for q in F_]; F_=[q[::-1] for q in F_]; o=mesh(n,V,F_,STEEL,c,sharp=60); SOL(o,t,-1); return o
def screw(p,nor,r=.0045,c='machine',kind='torx',mat=None,h=.0026):
    prof=[(r*1.55,0),(r*1.55,.0007),(r*1.5,.0009),(r*1.02,.0009),(r,.0011),(r*.97,h*.75),(r*.78,h),(r*.46,h*1.04)]; v,f=lathe(prof,20); kk=6 if kind!='slot' else 4; hole=[]; L=[]
    ring=[(r*.46*math.cos(2*pi*a/20),r*.46*math.sin(2*pi*a/20)) for a in range(20)]; rec=[(q[0]*(.80+.18*math.cos(6*2*pi*a/20)),q[1]*(.80+.18*math.cos(6*2*pi*a/20))) for a,q in enumerate(ring)]; v2,f2=loft([[(x,y,h*1.04) for x,y in ring],[(x,y,h*1.02) for x,y in rec],[(x*.97,y*.97,h*.25) for x,y in rec]],cap1=True); v,f=join([(v,f),(v2,f2)]); q=Vector(nor).to_track_quat('Z','Y').to_matrix()@Matrix.Rotation(R.uniform(0,6),3,'Z')@Matrix.Rotation(R.gauss(0,.02),3,'X'); return [tuple(q@Vector(a)+Vector(p)) for a in v],f
SCR=[]
for e,(a,b) in enumerate(((-2.335,-1.7535),(1.7535,2.335))):
    for sx in (-1,1):
        channel(f'XL_side_guide_{e}{"LR"[sx>0]}',a,b,sx,.352,.440,.602,.7625,10*e+sx+3,'belt',7)
        for y in np.linspace(a+.05,b-.05,4): SCR.append(screw((sx*.402,y,.7626),(0,0,1)))
        for y in np.linspace(a+.08,b-.08,3): SCR.append(screw((sx*.4400,y,.66),(sx,0,0)))
for sx in (-1,1):
    for i in range(3): channel(f'XL_edge_guard_{i}{"LR"[sx>0]}',-1.70+i*1.135,-1.70+i*1.135+1.131,sx,.336,.3585,.768,.790,30+i*2+sx,'machine',4,.004,.0012)

def ring(r_,y): return [(x,y,z) for x,z in r_]
def hood(sy,tag):
    """render script"""
    O=lambda i,r:rrect(-.44+i,.44-i,.660+i,1.460-i,r); IN=lambda i,r:rrect(-.352-i,.352+i,.6985-i,1.330+i,r); fl=sy>0
    L=[ring(O(.0018,.012),-1.698),ring(O(0,.014),-1.7),ring(O(0,.014),-1.744),ring(O(.0005,.0137),-1.7470),ring(O(.0018,.0128),-1.7492),ring(O(.0040,.011),-1.7500),ring(IN(.0040,.010),-1.7500),ring(IN(.0018,.0085),-1.7492),ring(IN(.0005,.0075),-1.7470),ring(IN(0,.007),-1.744),ring(IN(0,.007),-1.722),ring(IN(.0015,.007),-1.722)]
    v,f=loft([[ (x,-sy*y,z) for x,y,z in l] for l in L],flip=not fl); mesh(f'XL_bezel_{tag}',v,f,HOODM,'machine',sharp=55)
    ys=[-1.6965,-1.694]+[-1.694+.0495*i for i in range(1,11)]+[-1.152]; v,f=loft([[(x,-sy*y,z) for x,y,z in ring(O(0,.014) if i else O(.002,.012),y)] for i,y in enumerate(ys)],flip=not fl)
    v=[(x+(.0016*nz(x*3,y*5,z*3) if abs(x)>.43 else 0),y,z) for x,y,z in v]; mesh(f'XL_hood_{tag}',v,f,HOODM,'machine',sharp=55)
    v,f=loft([[(x,-sy*y,z) for x,y,z in ring(O(.004,.010),y)] for y in (-1.705,-1.69)],flip=not fl); mesh(f'XL_hood_gap_{tag}',v,f,BLK,'machine')
    for sx in (-1,1):
        for z in (.700,.950,1.250,1.430): SCR.append(screw((sx*.418,sy*1.7502,z),(0,sy,0)))
    for x in (-.25,0,.25): SCR.append(screw((x,sy*1.7502,1.432),(0,sy,0)))
hood(-1,'in'); hood(1,'out')
def bodyL(i,y): return ring(rrect(-.55+i,.55-i,.620+i,1.750-i,.020-i*.5,8),y)
def hole(i,y):  return ring(rrect(-.42-i,.42+i,.655-i,1.445+i,.010,8),y)
v,f=loft([hole(0,-1.15),bodyL(.006,-1.15),bodyL(.0018,-1.1482),bodyL(0,-1.144),bodyL(0,-.4015),bodyL(.0025,-.400),bodyL(.0025,-.398),bodyL(0,-.3965),bodyL(0,.3965),bodyL(.0025,.398),bodyL(.0025,.400),bodyL(0,.4015),bodyL(0,1.144),bodyL(.0018,1.1482),bodyL(.006,1.15),hole(0,1.15)],flip=True); mesh('XL_body',v,f,POW,'machine',sharp=55)

W0=XW; ZT=1.362; yb=[-1.722,-1.60,-1.06,-.37]; yb=yb+[.25,.85,1.45,1.722]
RIVS=[]
for i in range(len(yb)-1):
    a,b=yb[i]+.0008,yb[i+1]-.0008
    if i==3: a=-.262
    for sx in (-1,1):
        V=[];ny,nzq=max(3,int((b-a)/.06)),9
        for j in range(ny+1):
            for q in range(nzq+1): y=a+(b-a)*j/ny; z=.70+(ZT-.70)*q/nzq; V.append((sx*(W0+.0016*(i%2)+.0011*nz(y*4,z*4,sx+i)*math.sin(pi*j/ny)*math.sin(pi*q/nzq)),y,z))
        F_=[(j*(nzq+1)+q,j*(nzq+1)+q+1,(j+1)*(nzq+1)+q+1,(j+1)*(nzq+1)+q) for j in range(ny) for q in range(nzq)]; o=mesh(f'XL_lining_{i}{"LR"[sx>0]}',V,F_ if sx<0 else [q[::-1] for q in F_],POWIN,'machine'); SOL(o,.0014,-1); o.data.flip_normals() if False else None
        for y in ((a+.018,b-.018) if b-a>.2 else (a+.05,)):
            for z in (.825,.98,1.14,1.31): RIVS.append(((sx*(W0-.0002),y,z),(-sx,0,0)))
    V=[(x,y,ZT+.0012*nz(x*5,y*5,i)) for y in (a,(a+b)/2,b) for x in np.linspace(-W0,W0,9)]; o=mesh(f'XL_ceiling_{i}',V,[(j*9+q,(j+1)*9+q,(j+1)*9+q+1,j*9+q+1) for j in range(2) for q in range(8)],POWIN,'machine'); SOL(o,.0014,-1)
    for x in (-.30,-.1,.1,.30): RIVS.append(((x,b-.018,ZT-.0004),(0,0,-1)))
P_=[]
for p,nr in RIVS:
    v,f=lathe([(.0052,-.0002),(.0050,.0008),(.0040,.0017),(.0022,.0021),(.0012,.0021),(.0010,.0012),(0,.0012)],14); q=Vector(nr).to_track_quat('Z','Y').to_matrix(); P_.append(([tuple(q@Vector(a)+Vector(p)) for a in v],f))
v,f=join(P_); mesh('XL_rivets',v,f,RIV,'machine',sharp=50)
SY=-.316
for sx in (-1,1):
    box(f'XL_detector_window_{"LR"[sx>0]}',(min(sx*.3595,sx*.368),SY-.030,.76),(max(sx*.3595,sx*.368),SY+.030,ZT),CARBON,'machine',.0005)
    for y in (SY-.0545,SY+.030): box('XL_detector_frame',(min(sx*.3555,sx*.362),y,.76),(max(sx*.3555,sx*.362),y+.0245,ZT),STEEL,'machine',.0012)
box('XL_detector_window_top',(-W0,SY-.030,ZT-.0005),(W0,SY+.030,ZT+.008),CARBON,'machine',.0005)
for y in (SY-.0545,SY+.030): box('XL_detector_frame_top',(-W0+.004,y,ZT-.0045),(W0-.004,y+.0245,ZT+.002),STEELX,'machine',.0012)
for sy in (-1.42,-.70,.62,1.42):
    for sx in (-1,1):
        v,f=lathe([(0,.012),(.0062,.012),(.0072,.0112),(.0072,0),(.0125,0)],24); q=Vector((-sx,0,0)).to_track_quat('Z','Y').to_matrix(); mesh('XL_barrier',[tuple(q@Vector(a)+Vector((sx*(W0-.0005),sy,.842))) for a in v],f,BLK,'machine',sharp=35); v,f=lathe([(0,.0138),(.002,.0136),(.0040,.0128),(.0052,.0117)],20); mesh('XL_barrier_lens',[tuple(q@Vector(a)+Vector((sx*(W0-.0005),sy,.842))) for a in v],f,LENS,'machine')
        v,f=lathe([(.0125,0),(.0125,.004),(.0118,.0045),(.0074,.0045)],6); mesh('XL_barrier_nut',[tuple(q@Vector(a)+Vector((sx*(W0-.0005),sy,.842))) for a in v],f,RIV,'machine',smooth=False)
v,f=tube([(W0-.010+.0015*nz(y*3,1,1),y,ZT-.012+.004*nz(y*2.2,4,0)) for y in np.linspace(-1.40,1.40,90)],.0032,10); mesh('XL_cable',v,f,BLK,'machine')
for y in np.linspace(-1.3,1.3,7): box('XL_cable_clip',(W0-.0205,y-.004,ZT-.021),(W0+.001,y+.004,ZT+.001),BLK,'machine',.0025)

for sy in (-1,1):
    for dy in (-.0135,.0095): box('XL_curtain_clamp',(-.352,sy*CY+dy,1.334),(.352,sy*CY+dy+.004,ZT-.002),STEELX,'machine',.0006)
    for x in np.linspace(-.32,.32,8): SCR.append(screw((x,sy*CY-.0136,1.348),(0,-1,0),.0036)); SCR.append(screw((x,sy*CY+.0136,1.348),(0,1,0),.0036))
v,f=join(SCR); mesh('XL_screws',v,f,RIV,'machine',sharp=38)

def decal(n,cx,cz,w,uvb,sy,rot=0,wob=.0003,mat=None,h=None,y=1.7506,peel=0):
    a,b,c,d=uvb; h=h or w*(d-b)*1024/((c-a)*2048); nx,nzq=max(6,int(w/.012)),max(4,int(h/.012)); V=[];U=[]
    for j in range(nzq+1):
        for i in range(nx+1):
            u,v=i/nx,j/nzq; x,z=(u-.5)*w,(v-.5)*h; cr,sr=math.cos(rot),math.sin(rot); l=wob*(.6+nz(x*40,z*40,cx*9))+peel*max(0,u+v-1.72)**1.5*8; V.append((-sy*(cx+x*cr-z*sr) if 0 else (cx+(x*cr-z*sr)*(1 if sy<0 else -1)),sy*(y+l*.6+.0001),cz+x*sr+z*cr)); U.append((a+(c-a)*u,b+(d-b)*v))
    F_=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(nzq) for i in range(nx)]; return mesh(n,V,F_,mat or LAB,'machine',uv=U)
pxv=lambda x0,y0,x1,y1:(x0/2048,1-y1/1024,x1/2048,1-y0/1024)
for sy,t in ((-1,'in'),(1,'out')):
    decal('XL_label_caution_'+t,-.185 if sy<0 else .19,1.3945,.0800,pxv(0,0,1023,699),sy,.012,peel=.004); decal('XL_label_hands_'+t,.12,1.392,.142,pxv(1040,0,2039,329),sy,-.008,peel=.003)
decal('XL_label_asset',.3985,.868,.052,pxv(0,720,459,959),-1,.05,peel=.005); decal('XL_label_arrow',-.3965,.90,.058,pxv(500,720,999,959),-1,-.03)
decal('XL_plate_rating',.02,1.392,.0,pxv(1040,350,1839,799),1) if 0 else None
T0=0
for sy,t in ((-1,'in'),(1,'out')):
    for i,(cx,cz,L,vert) in enumerate(((-.3790,1.085,.42,1),(.3795,1.160,.32,1),(-.17,1.3465,.33,0),(.19,1.3462,.29,0))):
        w=.024; nl=max(8,int(L/.01)); V=[];U=[];sk=R.gauss(0,.0016)
        for j in range(nl+1):
            for q in range(4):
                a=(j/nl-.5)*L+(.0025*nz(q*2.,i,sy) if j in(0,nl) else 0); b=(q/3-.5)*w; l=.00022+.0002*nz(a*50,b*60,i)+(.0045*max(0,(j/nl-.93)/.07)**2 if i in (0,3) else 0); x,z=(cx+b+sk*j/nl,cz+a) if vert else (cx+a,cz+b+sk*j/nl); V.append((x,sy*(1.7504+l),z)); U.append((T0+a/.6+.5,.5+b/.05*.96))
        T0+=.37; F_=[(j*4+q,j*4+q+1,(j+1)*4+q+1,(j+1)*4+q) for j in range(nl) for q in range(3)]; mesh(f'XL_tape_{t}_{i}',V,F_,TAPE,'machine',uv=U)

def strips(w,sy):
    k=0
    for lay in (0,1):
        W_=[(-.3505+i*.1403,-.3505+i*.1403+.1387) for i in range(5)] if lay==0 else [(-.3505,-.2820)]+[(-.2805+i*.1403,-.2805+i*.1403+.1387) for i in range(4)]+[(.2812,.3505)]
        for a,b in W_:
            r=random.Random(f'{w}{k}'); x=np.linspace(a,b,NI); L=SL+r.uniform(-.006,.004); q=r.randrange(4); fl=r.random()<.5; ju=np.linspace(0,1,NJ)[:,None]; iu=np.linspace(-1,1,NI)[None]
            c=r.choice([-1,1])*r.uniform(.004,.016)*np.clip((ju-.72)/.28,0,1)**2+r.uniform(-.010,.010)*iu*ju**1.5+r.uniform(-.007,.007)*iu**2*np.clip((ju-.35)/.65,0,1)+r.uniform(-.012,.012)*np.clip((ju-.8)/.2,0,1)**2*np.clip(iu*r.choice([-1,1]),0,1)+.0028*np.sin(ju*r.uniform(5,9)+r.uniform(0,6))*np.sign(iu)*iu*iu*ju
            y=sy*CY+(-.0036 if lay==0 else .0036); V=[(x[i],y,CZ-L*j/(NJ-1)) for j in range(NJ) for i in range(NI)]; U=[((q+.012+.976*((1-i/(NI-1)) if fl else i/(NI-1))*(1 if b-a>.1 else .49))/4,1-L*j/(NJ-1)/.612) for j in range(NJ) for i in range(NI)]
            F_=[(j*NI+i,(j+1)*NI+i,(j+1)*NI+i+1,j*NI+i+1) for j in range(NJ-1) for i in range(NI-1)]; o=mesh(f'XL_strip_{w}_{k:02d}',V,F_,None,'curtains',uv=U,mats=[VIN,VINE]); o['x']=[float(v) for v in x]; o['y']=float(y); o['layer']=lay; o['length']=float(L); o['curl']=[float(v) for v in c.ravel()]
            m=o.modifiers.new('sub','SUBSURF'); m.levels=1; m.render_levels=3; m.boundary_smooth='PRESERVE_CORNERS'; SOL(o,.0025,0,1); m=o.modifiers.new('bev','BEVEL'); m.width=.0004; m.segments=2; m.angle_limit=math.radians(60); k+=1
strips('in',-1); strips('out',1)

RV=[]
for q in range(4):
    prof=[(.0058,-.3478),(.0155,-.3478),(.0165,-.3470),(.0200,-.3470),(.0212,-.3462),(.0216,-.3440),(.0232,-.3428),(.0244,-.3424),(.0250,-.3416)]+[(.0250-(0 if i in(0,24) else .00035*max(0,nz(i*.7,q*3,1))),-.3400+.68*i/24) for i in range(25)]+[(.0250,.3416),(.0244,.3424),(.0232,.3428),(.0216,.3440),(.0212,.3462),(.0200,.3470),(.0165,.3470),(.0155,.3478),(.0058,.3478)]
    kk=48; v,f=lathe(prof,kk,'x'); U=[(a/kk*.157+q*.13,z) for r,z in prof for a in range(kk)]; DN=[(R.uniform(-.3,.3),R.uniform(0,6.28),R.uniform(.008,.03),R.uniform(.0004,.0016)) for _ in range(4)]
    vv=[]
    for x,y,z in v:
        r=math.hypot(y,z)
        if r>.0245:
            a=math.atan2(z,y)
            for dx,da,w,d in DN: e=(a-da+pi)%(2*pi)-pi; g=d*math.exp(-((x-dx)/w)**2-(e*.025/w)**2); y*=1-g/r; z*=1-g/r
        vv.append((x,y,z))
    o=mesh(f'XL_roller_{q}',vv,f,ROLL,'rollers',uv=U,sharp=40); RV.append(o.data); D.objects.remove(o)
AX=[]
def table(tag,ys,y0,y1):
    for y in ys:
        o=link(D.objects.new(f'XL_roller_{tag}',RV[R.randrange(4)]),'rollers'); o.location=(R.uniform(-.0008,.0008),y,.7205+R.uniform(-.0006,.0004)); o.rotation_euler=(R.uniform(0,6.28),0,R.gauss(0,.0012))
        v,f=lathe([(.0052,-.3660),(.0055,-.3657),(.0055,.3657),(.0052,.3660)],6,'x'); AX.append(([(a,b+y,c+.7205) for a,b,c in v],f+[tuple(range(5,-1,-1)),tuple(range(18,24))]))
    for sx in (-1,1): channel(f'XL_table_rail_{tag}{"LR"[sx>0]}',y0,y1,sx,.352,.392,.652,.7680,R.randrange(99),'rollers',16)
table('in',[-7.155+i*.075 for i in range(64)],-7.20,-2.345); table('out',[2.395+i*.075 for i in range(56)],2.345,6.60)
v,f=join(AX); mesh('XL_roller_axles',v,f,RIV,'rollers',smooth=False)

def rr2(a,b,r,z,n=9,m=16):
    P=[]
    for cx,cy,a0,ex,ey in ((a-r,-b+r,-90,0,1),(a-r,b-r,0,-1,0),(-a+r,b-r,90,0,-1),(-a+r,-b+r,180,1,0)):
        for k in range(n+1): t=math.radians(a0+90*k/n); P.append((cx+r*math.cos(t),cy+r*math.sin(t),z))
        L=2*((b if ex==0 else a)-r); p=P[-1]
        for k in range(1,m): P.append((p[0]+ex*L*k/m,p[1]+ey*L*k/m,z))
    return P
BINE=empty('XL_bin','bin',(0,0,0),.1,'CUBE',RUN)
SEC=[(.060,.0016),(.044,.0008),(.0385,0),(.0350,.0010),(.0325,.0045),(.0318,.0080),(.0225,.052),(.0125,.0980),(.0118,.1000),(.0095,.1008),(.0050,.1008),(.0036,.1000),(.0032,.0945),(.0026,.0936),(.0008,.0936),(0,.0945),(0,.1105),(.0006,.1132),(.0020,.1146),(.0040,.1150),(.0110,.1150),(.0136,.1144),(.0150,.1130),(.0158,.1105),(.0258,.055),(.0346,.0110),(.0362,.0070),(.0392,.0045),(.0440,.0036),(.060,.0034),(.100,.0032),(.150,.0034)]
def warp(p):
    x,y,z=p; e=z/.115; return (x+.0016*e*nz(x*4,y*4,2)+math.copysign(.0035,x)*-e*max(0,1-(y/.3)**2),y+.0014*e*nz(x*5,y*5,7)+math.copysign(.0020,y)*-e*max(0,1-(x/.22)**2),z+.0010*nz(x*6,y*6,1)*(.3+e))
v,f=loft([[warp(p) for p in rr2(.22-d,.30-d,max(.012,.058-d),z)] for d,z in SEC],cap0=True,cap1=True,flip=False); o=mesh('XL_bin_shell',v,f,BIN,'bin',sharp=62,parent=BINE)
P_=[]
for sx,sy,L in ((1,0,.30),(-1,0,.30),(0,1,.22),(0,-1,.22)):
    for t in np.linspace(-.62,.62,7):
        for_=lambda d,s,z:((sx*(.22-d),t*L+s,z) if sx else (t*L+s,sy*(.30-d),z)); a=.0010; q=[for_(.0135,-a,.1005),for_(.0135,a,.1005),for_(.0042,a,.1005),for_(.0042,-a,.1005),for_(.0205,-a,.060),for_(.0205,a,.060),for_(.0195,a,.060),for_(.0195,-a,.060)]; P_.append(([warp(p) for p in q],[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]))
v,f=join(P_); o=mesh('XL_bin_ribs',v,f,BIN,'bin',smooth=False,parent=BINE); bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free()
v,f=lathe([(.0045,.00345),(.0043,.0040),(.0030,.0042),(.0016,.0036),(0,.0037)],24); mesh('XL_bin_gate_mark',v,f,BIN,'bin',parent=BINE,loc=(.012,-.02,.0001))

FO=empty('XL_folder','folder',(0,-.52,0),.1,'CUBE',RUN); FO.rotation_euler=(0,0,math.radians(-4)); FW,FH=.240,.325
def fz(u,v,base,puff,seed,amp=.0013):
    e=min(1,(.5-abs(u))/.07)*min(1,(.5-abs(v))/.05); e=max(0,e); e=e*e*(3-2*e); return base+puff*e+amp*nz(u*3.2,v*4,seed)*e+.0006*nz(u*11,v*13,seed)*e+.0028*max(0,(abs(u)+abs(v)-.86)/.14)**2*(1 if u*v>0 else .4)
v,f,u=sheet(FW,FH,44,58,lambda a,b:fz(a,b,.0003,0.,1,.0002)); mesh('XL_folder_back',v,f,FILM,'folder',uv=[(p[0],p[1]) for p in v],parent=FO)
for i in range(5):
    w,h=(.2159,.2794); rot=R.gauss(0,.012); v,f,u=sheet(w,h,24,30,lambda a,b,i=i:.0012+.00042*i+.0006*(nz(a*2+i,b*2.2,i)+.6)+.0022*max(0,a+b-.86)**2*20*(i==4),R.gauss(0,.002),-.006+R.gauss(0,.0025),rot); mesh(f'XL_page_{i}',v,f,PG0 if i in(4,1) else PG1,'folder',uv=u,parent=FO)
def front(a,b):
    return fz(a,b,.0008,.0046,2)
v,f,u=sheet(FW,FH*.93,44,56,lambda a,b:front(a,b*.93-.035)); v=[(x,y-FH*.035,z) for x,y,z in v]; v=[(x,y+(-.016*math.exp(-((x)/.022)**4) if y>FH*.42 else 0)*(max(0,(y-FH*.40)/(FH*.03)) if y<FH*.43 else 1),z) for x,y,z in v]; mesh('XL_folder_front',v,f,FILM,'folder',uv=[(p[0]+.4,p[1]+.3) for p in v],parent=FO)

def flap():
    V=[];U=[];nx,ns_=40,34; Lf=.088; r=.0030
    for j in range(ns_+1):
        s=(pi*r+Lf)*j/ns_
        for i in range(nx+1):
            a=i/nx-.5; b=0
            if s<pi*r: t=s/r; y=FH/2+math.sin(t)*r; z=.0003+r-r*math.cos(t)
            else: q=(s-pi*r)/Lf; y=FH/2-q*Lf*(1-.10*(2*abs(a))**4); z=.0003+2*r+.0012*math.sin(pi*q)+.0010*nz(a*4,q*3,5)+.0050*max(0,q-.75)**2*(1+2*abs(a));
            zf=front(a,y/FH) if y<FH*.46 else 0; V.append((a*FW*(1-.05*max(0,(s-pi*r)/Lf)**3),y,max(z,zf+.0010))); U.append((V[-1][0]+.9,V[-1][1]+.1))
    return V,[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ns_) for i in range(nx)],U
v,f,u=flap(); mesh('XL_folder_flap',v,f,FILM,'folder',uv=u,parent=FO)
WELD=simple('XL_folder_weld',(.62,.64,.65),.30,Transmission_Weight=.6)
for x0,y0,x1,y1 in ((-FW/2+.0022,-FH/2+.002,-FW/2+.0022,FH/2-.004),(FW/2-.0022,-FH/2+.002,FW/2-.0022,FH/2-.004),(-FW/2+.002,-FH/2+.0022,FW/2-.002,-FH/2+.0022)):
    P=[(x0+(x1-x0)*t,y0+(y1-y0)*t,.00075+.0003*nz(t*9,x0*9,y0*9)) for t in np.linspace(0,1,70)]; v,f=tube(P,.00065,6); v=[(x,y,.0006+(z-.0006)*.6) for x,y,z in v]; mesh('XL_folder_weld',v,f,WELD,'folder',parent=FO)
SNAP=simple('XL_snap',(.70,.71,.70),.28,Transmission_Weight=.35,IOR=1.49); zs=.0095
v,f=lathe([(0,.0024),(.0022,.0024),(.0028,.0019),(.0034,.0024),(.0052,.0026),(.0060,.0022),(.0063,.0012),(.0061,.0002),(.0058,0)],32); mesh('XL_folder_snap',v,f,SNAP,'folder',parent=FO,loc=(.002,FH/2-.076,zs-.0004),sharp=40)

CR=np.asarray(img('crease').pixels[:],np.float32).reshape(1024,2048,4)[...,0]
def slipz(u,v):
    h=CR[min(1023,max(0,int((v+.5)*1023))),min(2047,max(0,int((u+.5)*2047)))]; return .0004+.0050*float(h)+.012*max(0,u+(-v)*.9-.66)**2*4
SX,SY_=-.002,-.050; SW,SH=.150,.075; sr=math.radians(1.6)
v,f,u=sheet(SW,SH,150,76,slipz,SX,SY_,sr); v=[(x,y,z+max(0,front(x/FW,y/FH))) for x,y,z in v]; o=mesh('XL_name_slip',v,f,PAP,'folder',uv=u,parent=FO); SOL(o,.0001,0)
for q,(tx,rt) in enumerate(((-.045,.03),(.048,-.05))):
    v,f,u=sheet(.019,.036,12,24,lambda a,b:0,SX+tx,SY_+SH/2+.002,sr+rt,.0012,q+3); vv=[]
    for x,y,z in v:
        cu=(x-SX)*math.cos(sr)+(y-SY_)*math.sin(sr),-(x-SX)*math.sin(sr)+(y-SY_)*math.cos(sr); b_=front(x/FW,y/FH); on=1/(1+math.exp((cu[1]-SH/2)/.0009)); vv.append((x,y,b_+.0003+on*(slipz(max(-.5,min(.5,cu[0]/SW)),max(-.5,min(.5,cu[1]/SH)))+.0002)))
    mesh('XL_slip_tape',vv,f,CTAPE,'folder',uv=u,parent=FO)

CH=empty('XL_chair','chair',(-1.75,-.45,0),.3); TU=empty('XL_chair_turn','chair',(0,0,0),.4,'ARROWS',CH); TU.rotation_euler.z=math.radians(28); CHR=mat_steel('XL_chair_chrome',2,.12,(.62,.62,.61),.6)
def cush(outline,prof,rings,shape):
    """render script"""
    n=128; O=[outline(2*pi*i/n) for i in range(n)]; L=[]; zt=prof[-1][1]
    def ins(p,d): l=math.hypot(*p); return (p[0]*(1-d/l),p[1]*(1-d/l))
    for d,z in prof: L.append([shape(*ins(p,d),z) for p in O])
    d0=prof[-1][0]
    for s in rings: L.append([shape(*(q*s for q in ins(p,d0)),zt) for p in O])
    return loft(L,cap0=True,cap1=True)
def sq(a,b,e): return lambda t:(a*math.copysign(abs(math.cos(t))**e,math.cos(t)),b*math.copysign(abs(math.sin(t))**e,math.sin(t)))
RG=[1-i/22 for i in range(1,22)]+[.02]
def seatf(x,y,z):
    e=max(0,min(1,z/.082)); fr=max(0,(-y-.10)/.14); w=e*(-.034*fr*fr-.013*(math.exp(-((x-.095)/.075)**2-((y-.03)/.10)**2)+math.exp(-((x+.095)/.075)**2-((y-.03)/.10)**2))+.007*(abs(x)/.24)**2+.0035*nz(x*7,y*7,1)+.0022*nz(x*19,y*9,4)); rim=1 if z<.062 and z>.012 else 0
    return (x+.0012*rim*nz(x*30,y*30,z*50),y+.0012*rim*nz(x*30,y*30,z*50+9),z+w-(.016*fr*fr if z<.03 else 0))
OS=sq(.245,.235,.62); v,f=cush(OS,[(.030,-.002),(.012,0),(.004,.004),(.0015,.010),(.004,.0135),(.0012,.0175),(0,.028),(0,.045),(.004,.058),(.012,.068),(.024,.0755),(.042,.080),(.062,.082)],RG,seatf); mesh('XL_chair_seat',v,f,FAB,'chair',parent=TU,loc=(0,-.02,.420))
v,f=tube([seatf(*(q*1.0 for q in OS(2*pi*i/160)),.0145) for i in range(161)],.0034,8,False); mesh('XL_chair_piping',v,f,FAB,'chair',parent=TU,loc=(0,-.02,.420))
v,f=cush(sq(.236,.226,.62),[(.10,-.030),(.045,-.028),(.022,-.020),(.008,-.006),(.002,.001),(.004,.004)],[.9],lambda x,y,z:(x,y,z-(.016*max(0,(-y-.10)/.14)**2))); mesh('XL_chair_pan',v,f,NYL,'chair',parent=TU,loc=(0,-.02,.420),sharp=40)
def backf(s=1):
    def g(x,y,z):
        w=.0030*nz(x*7,y*6,11)-.006*math.exp(-((x)/.12)**2-((y-.02)/.16)**2) if z>.05 else 0; d=z+w; yy=.060*(x/.22)**2*1.0-.030*math.exp(-((y+.11)/.13)**2)+.05*(y+.25)*.55; return (x,yy*-1*-1-d*1.0,y)
    return g
BO=lambda t:(lambda x,y:(x*(1-.10*max(0,-y/.25)-.05*max(0,y/.25)**2),y))(*sq(.222,.250,.60)(t))
v,f=cush(BO,[(.030,-.002),(.010,0),(.003,.005),(.0012,.010),(.004,.0125),(.001,.016),(0,.024),(.002,.036),(.010,.047),(.024,.055),(.045,.058)],RG,backf()); mesh('XL_chair_back',v,f,FAB,'chair',parent=TU,loc=(0,.232,.795))
gb=backf(); v,f=tube([gb(*BO(2*pi*i/160),.0135) for i in range(161)],.0032,8,False); mesh('XL_chair_back_piping',v,f,FAB,'chair',parent=TU,loc=(0,.232,.795))
v,f=cush(BO,[(.004,.004),(.001,.001),(.002,-.006),(.010,-.016),(.028,-.024),(.060,-.028)],RG,lambda x,y,z:gb(x,y,z)); v=v; o=mesh('XL_chair_back_shell',v,[q[::-1] for q in f],NYL,'chair',parent=TU,loc=(0,.232,.795),sharp=45)
def flat(P,w,t,mat,n):
    """render script"""
    P=[Vector(p) for p in P]; L=[]
    for i,p in enumerate(P): T=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized(); N=Vector((0,-T.z,T.y)); L.append([p+Vector((a,0,0))+N*b for a,b in rrect(-w/2,w/2,-t/2,t/2,t*.42,4)])
    v,f=loft(L,cap0=True,cap1=True); return mesh(n,v,f,mat,'chair',parent=TU,sharp=45)
bz=lambda A,B,C,DD,n=26:[tuple((1-t)**3*A[i]+3*(1-t)**2*t*B[i]+3*(1-t)*t*t*C[i]+t**3*DD[i] for i in range(3)) for t in np.linspace(0,1,n)]
flat(bz((0,.03,.402),(0,.24,.398),(0,.315,.40),(0,.300,.60))+[(0,.293,.66),(0,.288,.72),(0,.285,.80)],.062,.0085,NYL,'XL_chair_bar')
box('XL_chair_mechanism',(-.075,-.13,.352),(.075,.085,.398),NYL,'chair',.010,3,parent=TU); box('XL_chair_mechanism_plate',(-.10,-.15,.392),(.10,.13,.3975),BLK,'chair',.0015,parent=TU)
v,f=tube(bz((.05,-.03,.378),(.16,-.03,.380),(.20,-.03,.372),(.265,-.035,.362),18),.0045,10); mesh('XL_chair_lever',v,f,CHR,'chair',parent=TU); v,f=lathe([(.0045,0),(.009,.002),(.0105,.010),(.0100,.045),(.0075,.054),(0,.056)],20); q=Vector((.98,-.08,-.16)).to_track_quat('Z','Y').to_matrix(); mesh('XL_chair_lever_knob',[tuple(q@Vector(a)) for a in v],f,RUBB,'chair',parent=TU,loc=(.250,-.033,.3645))
v,f=lathe([(.030,-.020),(.034,-.018),(.035,.012),(.033,.018),(.012,.018)],36); mesh('XL_chair_tension_knob',v,f,NYL,'chair',parent=TU,loc=(0,-.085,.335),sharp=30)
for sx in (-1,1):
    v,f=tube(bz((sx*.12,-.01,.402),(sx*.31,-.01,.398),(sx*.290,-.005,.46),(sx*.283,.0,.645),24),.0135,14); c=[(x,(y+.005)*1+ (y+.005)*.9,z) for x,y,z in v]; mesh('XL_chair_arm',c,f,NYL,'chair',parent=TU)
    v,f=cush(sq(.043,.125,.72),[(.012,-.004),(.003,-.002),(0,.005),(0,.012),(.003,.019),(.009,.0235),(.017,.0255)],[.8,.55,.3,.05],lambda x,y,z:(x,y,z+.004*(y/.125)**2)); mesh('XL_chair_armpad',v,f,RUBB,'chair',parent=TU,loc=(sx*.283,-.005,.648))

v,f=lathe([(.0140,.20),(.0140,.356)],36); mesh('XL_chair_piston',v,f,CHR,'chair',parent=TU)
v,f=lathe([(.0215,.335),(.0222,.336),(.0222,.255),(.0250,.254),(.0250,.185),(.0282,.184),(.0282,.105),(.0310,.104),(.0318,.098)],36); mesh('XL_chair_sleeve',v,f,NYL,'chair',parent=CH,sharp=30)
v,f=lathe([(.0,.050),(.030,.050),(.044,.056),(.050,.066),(.050,.096),(.044,.106),(.032,.110),(.026,.110)],48); mesh('XL_chair_hub',v,f,NYL,'chair',parent=CH,sharp=40)
def wheel(): return lathe([(.004,-.0105),(.016,-.0105),(.0175,-.0085),(.0215,-.0085),(.0235,-.0095),(.0250,-.0060),(.0252,.0),(.0250,.0060),(.0235,.0095),(.0215,.0100),(.0120,.0110),(.0,.0112)],36,'x')
for i in range(5):
    a=2*pi*i/5+.31; M3=Matrix.Rotation(a,3,'Z'); L=[]
    for t in np.linspace(0,1,14): x=.034+t*.274; w=.030-.010*t; hgt=.030-.012*t; z=.092-.020*t-.012*t*t; L.append([tuple(M3@Vector((x,p,z+q))) for p,q in rrect(-w,w,-hgt*.95,hgt*.62,.008,5)])
    for s_ in (.95,.80,.45): L.append([tuple(M3@Vector((.308+.020*math.sqrt(1-s_*s_)*1.0,p*s_,.060+(q)*s_))) for p,q in rrect(-.020,.020,-.0171,.0112,.008,5)])
    v,f=loft(L,cap1=True); mesh('XL_chair_leg',v,f,NYL,'chair',parent=CH,sharp=50)
    ca=R.uniform(0,6.28); cp=M3@Vector((.300,0,0)); q=Matrix.Rotation(ca,3,'Z'); off=q@Vector((0,.014,0)); PT=[]
    for sx in (-1,1): v,f=wheel(); PT.append(([tuple(q@Vector((x*sx+sx*.0165,y,z+.0252))+cp+off) for x,y,z in v],f if sx>0 else [k_[::-1] for k_ in f]))
    v,f=join(PT); mesh('XL_chair_wheels',v,f,BLK,'chair',parent=CH,sharp=32)
    L=[[tuple(q@Vector((x,(.0275+d)*math.cos(t),.0252+(.0275+d)*math.sin(t)))+cp+off) for x,d in ((-.0055,0),(-.0055,.0015),(-.019,.0010),(-.019,.0030),(0,.0046),(.019,.0030),(.019,.0010),(.0055,.0015),(.0055,0))] for t in np.linspace(.15,2.6,18)]; v,f=loft(L,closed=True,cap0=True,cap1=True); mesh('XL_chair_caster_hood',v,f,NYL,'chair',parent=CH,sharp=50)
    v,f=lathe([(.0055,.040),(.0055,.062),(.0095,.062),(.0095,.050)],16); mesh('XL_chair_stem',[(x+cp.x,y+cp.y,z) for x,y,z in v],f,CHR,'chair',parent=CH)
for o in sub('chair').objects:
    if o.type=='MESH' and o.data.materials[0] in (FAB,NYL,RUBB):
        bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free()
        if o.data.materials[0]==FAB and 'piping' not in o.name: m=o.modifiers.new('sub','SUBSURF'); m.levels=0; m.render_levels=1

MO=empty('XL_monitor','monitor',(-.735,-1.600,1.185),.15); MO.rotation_euler=(math.radians(-4),0,math.radians(9)); mw,mh=.476,.268
def mloops(L): return [[(x,y,z) for x,z in rrect(-a,a,-b,b,r_,6)] for a,b,y,r_ in L]
v,f=loft(mloops([(mw/2-.0005,mh/2-.0005,.0035,.002),(mw/2,mh/2,0,.002),(mw/2+.013,mh/2+.013,-.0015,.006),(mw/2+.0155,mh/2+.0155,.0005,.008),(mw/2+.0165,mh/2+.0165,.004,.009),(mw/2+.0165,mh/2+.0165,.018,.009),(mw/2-.01,mh/2-.02,.034,.02),(.13,.09,.048,.02)]),cap1=True); mesh('XL_monitor_case',v,f,BLK,'monitor',parent=MO,sharp=40)
sm=M('XL_monitor_screen'); uv=sm.uv(); im_=sm.n('ShaderNodeGamma',{0:sm.tex('screen',uv,box=None),1:2.2}).outputs[0]; fp,gr,du=sm.rgb(sm.tex('mask_dirt',uv,1.6,box=None)); sm.pbr(Base_Color=(.006,.006,.007),Roughness=.42,Specular_IOR_Level=.12,Emission_Color=im_,Emission_Strength=1.6); SCRN=sm.done()
mesh('XL_monitor_panel',[(-mw/2,.0034,-mh/2),(mw/2,.0034,-mh/2),(mw/2,.0034,mh/2),(-mw/2,.0034,mh/2)],[(0,1,2,3)],SCRN,'monitor',uv=[(0,0),(1,0),(1,1),(0,1)],parent=MO)
box('XL_monitor_led',(mw/2-.03,-.0022,-mh/2-.0095),(mw/2-.022,-.0010,-mh/2-.0075),simple('XL_led',(.1,.8,.3),.3,Emission_Color=(.15,1,.35,1),Emission_Strength=3),'monitor',.0003,parent=MO)
v,f=tube([(0,.046,0),(0,.085,-.01),(.05,.12,-.05),(.16,.14,-.07),(.297,.150,-.07)],.0155,16); mesh('XL_monitor_arm',v,f,BLK,'monitor',parent=MO,sharp=50)
v,f=tube([(.10,.055,-.10),(.13,.085,-.16),(.17,.12,-.19),(.24,.145,-.16),(.292,.15,-.12)],.0035,8); mesh('XL_monitor_cable',v,f,BLK,'monitor',parent=MO)
exec(compile(open(os.path.join(os.path.dirname(OUTB),'xray_lane_stage.py')).read(),'xray_lane_stage.py','exec'))
t=D.texts.new('xray_lane.py'); t.write(open(os.path.join(os.path.dirname(OUTB),'xray_lane.py')).read())
r_=SC.render; r_.engine='CYCLES'; SC.cycles.samples=64; SC.cycles.use_denoising=True; SC.cycles.max_bounces=10; SC.cycles.transparent_max_bounces=32; SC.cycles.sample_clamp_indirect=4; SC.cycles.caustics_reflective=SC.cycles.caustics_refractive=False; r_.use_motion_blur=True; r_.motion_blur_shutter=.5
SC.view_settings.view_transform='AgX'; SC.view_settings.look='AgX - Medium High Contrast'; SC.view_settings.exposure=1.6
for g_ in list(D.images): g_.pack()
D.orphans_purge(do_recursive=True); bpy.context.preferences.filepaths.save_version=0; bpy.ops.wm.save_as_mainfile(filepath=OUTB,compress=True); print('SAVED',os.path.getsize(OUTB)/1e6,'MB')
