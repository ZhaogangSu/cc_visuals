
class G_:
    def __init__(s,name):
        s.m=bpy.data.materials.new(name+SUF); s.m.use_nodes=True; s.t=s.m.node_tree; s.p=next(n for n in s.t.nodes if n.type=='BSDF_PRINCIPLED'); s.c={}
    def n(s,typ,inp=None,**kw):
        x=s.t.nodes.new('ShaderNode'+typ)
        for k,v in kw.items(): setattr(x,k,v)
        for k,v in (inp or {}).items(): s.set(x,k,v)
        return x
    def set(s,x,k,v):
        i=x.inputs[k]
        if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,i)
        else: i.default_value=(*v,1) if isinstance(v,tuple) and len(v)==3 and i.type=='RGBA' else v
    def P(s,**kw):
        for k,v in kw.items(): s.set(s.p,k.replace('_',' '),v)
    def f(s,op,a,b=0.,clamp=False):
        x=s.n('Math',operation=op,use_clamp=clamp); s.set(x,0,a); s.set(x,1,b); return x.outputs[0]
    def add(s,*a):
        o=a[0]
        for b in a[1:]: o=s.f('ADD',o,b)
        return o
    def mul(s,*a):
        o=a[0]
        for b in a[1:]: o=s.f('MULTIPLY',o,b)
        return o
    def sub(s,a,b): return s.f('SUBTRACT',a,b)
    def mr(s,x,a,b,c=0.,d=1.,k='SMOOTHSTEP'):
        m=s.n('MapRange',interpolation_type=k,clamp=True)
        for i,v in enumerate((x,a,b,c,d)): s.set(m,i,v)
        return m.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        x=s.n('Mix',data_type='RGBA',blend_type=mode); s.set(x,0,f)
        for k,v in((6,a),(7,b)): s.set(x,k,(*v,1) if isinstance(v,tuple) and len(v)==3 else v)
        return x.outputs[2]
    def fm(s,f,a,b): return s.add(s.mul(a,s.sub(1.,f)),s.mul(b,f))
    def uv(s,n):
        if n not in s.c: s.c[n]=s.n('UVMap',uv_map=n).outputs[0]
        return s.c[n]
    def obj(s):
        if 'o' not in s.c:
            s.c['o']=s.n('TexCoord').outputs['Object']
            if HERO: s.c['o']=s.n('Mapping',{'Vector':s.c['o'],'Scale':(-1,-1,1)}).outputs[0]
        return s.c['o']
    def map(s,v,sc): return s.n('Mapping',{'Vector':v,'Scale':sc}).outputs[0]
    def noise(s,v,scale,det=2.,rough=.5,dist=0.): return s.n('TexNoise',{'Vector':v,'Scale':scale,'Detail':det,'Roughness':rough,'Distortion':dist}).outputs[0]
    def tex(s,fn,v,data=True,ext='REPEAT',cubic=False):
        i=bpy.data.images.load(TX+fn,check_existing=True); i.name='coffin_'+fn.rsplit('.',1)[0]+SUF
        if data: i.colorspace_settings.name='Non-Color'
        x=s.n('TexImage',{'Vector':v},extension=ext,interpolation='Cubic' if cubic else 'Linear'); x.image=i; return x.outputs[0]
    def sep(s,v,t='SeparateColor'): return s.n(t,{0:v}).outputs
    def val(s,n,v): x=s.n('Value'); x.name=x.label=n; x.outputs[0].default_value=v; return x.outputs[0]
    def bump(s,h,n=None):
        x=s.n('Bump',{'Height':h,'Strength':1.,'Distance':1.})
        if n is not None: s.set(x,'Normal',n)
        return x.outputs[0]
def plain(name,c,r=.6): g=G_(name); g.P(Base_Color=c,Roughness=r); return g.m
def cedar_nodes(g,tag,adze):
    """render script"""
    w=g.uv('木'); c=g.tex(f'cedar_{tag}.jpg',w,False,'MIRROR'); h=g.mul(g.sub(g.tex(f'cedar_{tag}_h.jpg',w,True,'MIRROR'),.502),.0017); r=g.tex(f'cedar_{tag}_r.jpg',w,True,'MIRROR'); o=g.obj()
    if adze:
        a=g.map(o,(17,7.,17)); wv=g.n('VectorMath',{0:a,1:g.n('TexNoise',{'Vector':o,'Scale':6.}).outputs[1]},operation='ADD').outputs[0]
        v=g.n('TexVoronoi',feature='SMOOTH_F1'); g.set(v,'Vector',wv); g.set(v,'Randomness',.85); g.set(v,'Smoothness',.12); d=v.outputs[0]; h=g.add(h,g.mul(g.f('POWER',d,2.),g.mr(g.noise(o,3.3,3.),.38,.62,.0004,.0015))); c=g.mix(g.mr(d,.35,.8,0,.2),c,(.60,.40,.23),'MULTIPLY')
    return c,h,r
def dust_nodes(g,D,wipe=None):
    """render script"""
    up=g.sep(g.n('NewGeometry').outputs['Normal'],'SeparateXYZ')[2]; o=g.obj(); a=g.mr(up,-.05,.85,.05,1.); b=g.mr(g.noise(o,2.2,3.,.5),.30,.68,.70,1.); f=g.mr(g.noise(o,1100,2.,.7),.30,.72,.55,1.3)
    d=g.mul(a,b,f,g.f('POWER',D,1.35)); return d if wipe is None else g.mul(d,g.sub(1.,wipe))
def cedar(name,tag,adze,old=False):
    g=G_(name); c,h,r=cedar_nodes(g,tag,adze); o=g.obj(); c=g.mix(1.,c,g.mix(g.mr(g.noise(o,2.2,5.,.6),.35,.7),(.80,.74,.66),(1.05,1.02,.98)),'MULTIPLY')
    if old:
        c=g.mix(1.,c,(.30,.22,.17),'MULTIPLY'); c=g.mix(g.mr(g.noise(o,14,6.,.7),.5,.72,0,.6),c,(.045,.034,.026)); w=g.mr(g.n('NewGeometry').outputs['Pointiness'],.52,.60); c=g.mix(g.mul(w,.5),c,(.30,.19,.11)); h=g.add(h,g.mul(g.noise(o,60,4.,.6),.0009)); ro=g.mr(g.noise(o,9,4.,.6),.3,.7,.38,.72)
    else: ro=g.fm(r,g.mr(g.noise(o,40,3.,.6),.3,.7,.50,.68),.16)
    D=g.val('灰量',.25 if old else .12); d=dust_nodes(g,D); c=g.mix(g.mul(d,.75),c,(.36,.32,.27))
    g.P(Base_Color=c,Roughness=g.add(ro,g.mul(d,.3)),Normal=g.bump(h),Specular_IOR_Level=.38); return g.m
def under():
    g=G_('底漆_哑红'); o=g.map(g.obj(),(9,.8,9)); g.P(Base_Color=g.mix(g.mr(g.noise(o,3,6.,.65),.3,.7),(.075,.012,.009),(.16,.018,.012)),Roughness=.62,Normal=g.bump(g.mul(g.noise(o,14,5.,.6),.0012))); return g.m
def lacquer(name,shou=False):
    g=G_(name); A=g.uv('UVMap'); m=g.map(A,(2.2,4.3,1)); o=g.obj(); oy=g.sep(o,'SeparateXYZ')
    D=g.val('灰量',.12); K=g.val('上漆',12.); SL=g.val('袖痕',0.); PT=g.n('NewGeometry').outputs['Pointiness']
    H=g.mul(g.sub(g.tex('atlas_h.png',A,True,'EXTEND',True),.5),.003); JO,SM,PO=g.sep(g.tex('atlas_m.jpg',A,True,'EXTEND'))[:3]

    hair=g.noise(g.map(m,(5,170,1)),1.,3.,.6); lap=g.noise(g.map(m,(1.2,13,1)),1.,2.,.5); fr=g.f('FRACT',K)
    yy=g.add(oy[1],g.mul(g.sub(hair,.5),.07),g.mul(g.sub(lap,.5),.42)); dd=g.sub(g.add(-1.32,g.mul(fr,2.64)),yy); wetm=g.mr(dd,0.,.012); T=g.f('MINIMUM',g.add(g.f('FLOOR',K),wetm),12.)
    fresh=g.mul(wetm,g.mr(dd,.10,1.2,1.,0.),g.f('GREATER_THAN',fr,.0005))

    comb=g.mul(hair,.000026); wave=g.mul(g.noise(m,9.,1.5,.45),.0011); scr=g.tex('scratch.jpg',g.map(m,(2,2,1)))
    skin=g.add(H,g.mul(g.noise(m,430,1.,.4),.000011),comb,g.mul(g.noise(g.map(m,(2.4,46,1)),1.,2.),.00020),g.mul(g.noise(g.map(m,(1.1,21,1)),1.,1.),.00045),wave,g.mul(scr,-.000007),g.mul(fresh,hair,.00022))
    rc,rh,_=cedar_nodes(g,'side',False); rc=g.mix(g.mul(JO,.75),rc,(.16,.085,.045),'MULTIPLY')
    if not shou:
        ax=g.sep(A,'SeparateXYZ'); en=g.mul(g.f('GREATER_THAN',ax[1],3.0/4.3),g.sub(1.,g.mul(g.f('GREATER_THAN',ax[1],3.595/4.3),g.f('LESS_THAN',ax[0],1.33/2.2))))
        rad=g.add(g.f('SQRT',g.add(g.f('POWER',oy[0],2.),g.f('POWER',g.sub(oy[2],.40),2.))),g.mul(g.noise(o,5,3.),.03)); eg=g.mix(g.mr(g.f('FRACT',g.mul(rad,235.)),.45,.95),(.52,.31,.16),(.27,.125,.055)); eg=g.mix(g.mr(g.noise(g.map(o,(30,30,4)),14,4.,.7),.35,.7,0,.35),eg,(.20,.10,.05)); rc=g.mix(en,rc,eg)

    big=g.noise(o,2.6,4.,.6); br=g.noise(g.map(m,(1.6,14,1)),1.,3.,.55); fig=g.n('RGBToBW',{0:rc}).outputs[0]
    deep=g.mix(g.mr(g.add(g.mul(big,.5),g.mul(br,.5)),.36,.64),(.088,.0026,.0020),(.142,.0042,.0028)); deep=g.mix(g.mr(fig,.18,.48,.16,0.),deep,(.050,.0024,.0020))
    deep=g.mix(g.mul(JO,.62),deep,(.022,.0020,.0018)); deep=g.mix(g.mul(PO,.55),deep,(.045,.0020,.0018))
    deep=g.mix(g.mul(g.mr(PT,.53,.63),g.mr(g.noise(o,34,4.,.65),.42,.64),.65),deep,(.24,.016,.008))
    thin=g.mix(1.,rc,(.50,.085,.035),'MULTIPLY'); mid=g.mix(g.mr(br,.3,.7),(.20,.018,.010),(.33,.035,.016))
    c=g.mix(g.mr(T,.0,1.,0.,.80,'LINEAR'),rc,thin); c=g.mix(g.mr(T,1.,5.,0.,.92,'LINEAR'),c,mid); c=g.mix(g.mr(T,4.,12.,0.,1.,'LINEAR'),c,deep); c=g.mix(g.mul(fresh,.45),c,g.mix(1.,c,(.50,.40,.40),'MULTIPLY'))

    sl=g.mul(SL,g.mr(oy[1],-.78,-.72),g.mr(oy[1],.27,.33,1.,0.),g.mr(g.f('ABSOLUTE',g.add(oy[0],-.255,g.mul(oy[1],.05),g.mul(g.noise(o,3.,2.),-.04))),.045,.062,1.,0.),g.mr(g.noise(g.map(o,(60,1.5,60)),1.,3.),.30,.42,.75,1.))
    wipe=g.f('MAXIMUM',g.f('MINIMUM',g.mul(SM,1.25),1.),sl); lint=g.mul(g.mr(g.noise(o,260,1.,.4),.765,.80),g.f('MINIMUM',g.mul(D,2.5),1.))
    d=g.f('MINIMUM',g.add(g.mul(dust_nodes(g,D,wipe),g.mr(T,9.,12.)),g.mul(JO,D,.5),g.mul(lint,.7)),.92); c=g.mix(g.mul(d,.85),c,(.33,.285,.24))
    gl=g.mr(T,1.,12.,0.,1.,'LINEAR'); hz=g.mr(g.noise(o,5.5,5.,.65,.8),.40,.72)
    cw=g.mul(g.f('MAXIMUM',g.mr(gl,.05,.95),fresh),g.sub(1.,g.mul(d,.55))); cr=g.add(.010,g.mul(hz,.008),g.mul(SM,.12),g.mul(scr,.05),g.mul(d,.45)); cr=g.fm(fresh,g.fm(g.mr(T,.5,10.),.30,cr),.02)
    ro=g.fm(fresh,g.add(g.fm(g.mr(T,.0,3.,0.,1.,'LINEAR'),.62,g.mr(gl,.1,1.,.42,.38)),g.mul(d,.35)),.12)
    bn=g.bump(g.add(g.mul(rh,g.mr(T,.0,6.,1.,.05,'LINEAR')),H,g.mul(JO,g.mr(T,.0,5.,-.0006,0.,'LINEAR')),g.mul(fresh,hair,.00025)))
    g.P(Base_Color=c,Roughness=ro,Normal=bn,Specular_IOR_Level=g.mr(T,2.,12.,.32,.08,'LINEAR'),Coat_Weight=cw,Coat_Roughness=cr,Coat_IOR=1.54,Coat_Normal=g.bump(skin),Coat_Tint=(1.,.86,.80)); return g.m
def goldleaf(name):
    """render script"""
    g=G_(name); q=g.uv('UVMap'); D=g.val('灰量',.12); GV=g.val('金',1.); Q=g.sep(g.tex('gold_m.jpg',q,True,'EXTEND')); od=g.tex('gold_o.png',q,True,'EXTEND'); od.node.interpolation='Closest'; on=g.mr(g.sub(g.mul(GV,1.12),od),.0,.05)
    au=g.mul(g.mr(Q[0],.35,.65),on); d=g.mul(dust_nodes(g,D),.8); c=g.mix(on,(.20,.030,.014),g.tex('gold_c.jpg',q,False,'EXTEND')); c=g.mix(g.mul(d,.6),c,(.33,.285,.24))
    h=g.mul(g.tex('gold_h.png',q,True,'EXTEND',True),.0008); n=g.bump(g.add(h,g.mul(g.noise(q,900,3.,.7),.000006)))
    rv=g.n('TexWhiteNoise',{'W':g.mul(od,917.3)},noise_dimensions='1D').outputs[1]; tilt=g.n('VectorMath',{0:rv,1:(.5,.5,.5)},operation='SUBTRACT').outputs[0]
    n=g.n('VectorMath',{0:g.n('VectorMath',{0:tilt,1:(.13,.13,.13)},operation='MULTIPLY').outputs[0],1:n},operation='ADD').outputs[0]; n=g.n('VectorMath',{0:n},operation='NORMALIZE').outputs[0]
    g.P(Base_Color=c,Metallic=g.mul(au,g.sub(1.,g.mul(d,.5))),Roughness=g.fm(au,.5,g.add(Q[1],g.mul(d,.35))),Normal=n,Specular_IOR_Level=.3,Alpha=g.mr(GV,0.,.04))
    r=g.n('BsdfAnisotropic',{'Color':c,'Roughness':.6,'Normal':n}); mx=g.n('MixShader',{0:g.mul(au,.35,g.sub(1.,d))}); out=next(x for x in g.t.nodes if x.type=='OUTPUT_MATERIAL')
    g.t.links.new(g.p.outputs[0],mx.inputs[1]); g.t.links.new(r.outputs[0],mx.inputs[2]); g.t.links.new(mx.outputs[0],out.inputs[0]); return g.m
