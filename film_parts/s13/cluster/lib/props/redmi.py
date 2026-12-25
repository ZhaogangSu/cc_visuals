"""render script"""
import bpy,os,math,random,json
from mathutils import Vector,Matrix,Euler
D=bpy.data; TX=os.path.join(os.path.dirname(os.path.abspath(__file__)),'tex')+'/'; mm=.001
SPEC={'redmi':dict(w=76,h=165,t=8.5,r=9.5,sw=69.4,sh=154.2,sy=1.7,sr=6.5,base=1.2,film=(73.2,162.2),cols=720,ui=['拨号316','无人316','拨号317','无人317'],nits=240),
      'weng':dict(w=77,h=163.3,t=9.1,r=8.5,sw=68.2,sh=151.5,sy=1.6,sr=4,base=0,film=(74.6,160.4),cols=1080,ui=['来电','拨号'],nits=220)}
DOTS={'redmi':((694,720,746),357,6,(.41,.72,.68)),'weng':((688,714,740),336,6,(.55,.72,.86))}
def _coll(): return bpy.context.scene.collection
def _empty(n,par=None,loc=(0,0,0)):
    e=D.objects.new(n,None); e.empty_display_size=.02; _coll().objects.link(e); e.parent=par; e.location=loc; return e
def _mesh(n,V,F_,m,par,sharp=.55,uv=None):
    me=D.meshes.new(n); me.from_pydata(V,[],F_); me.materials.append(m); me.validate(); me.update(); o=D.objects.new(n,me); _coll().objects.link(o); o.parent=par; _fin(o,sharp,uv); return o
def _fin(o,sharp=.55,uv=None):
    me=o.data; me.shade_smooth(); me.set_sharp_from_angle(angle=sharp)
    if uv:
        l=me.uv_layers.get('UV') or me.uv_layers.new(name='UV'); w,h,cy=uv
        for q in me.loops: c=me.vertices[q.vertex_index].co; l.data[q.index].uv=(c.x/w+.5,(c.y-cy)/h+.5)
def _ol(w,h,r,cx=0,cy=0,n=12):
    r=max(r,.02); return [(cx+sx*(w/2-r)+r*math.cos(math.radians(a0+90*i/n)),cy+sy*(h/2-r)+r*math.sin(math.radians(a0+90*i/n))) for sx,sy,a0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)) for i in range(n+1)]
def _loft(n,w,h,r,prof,m,par,cx=0,cy=0,caps=(1,1),n_=12,bulge=0,**k):
    """render script"""
    V=[];F_=[]; q=4*(n_+1)
    for i,z in prof:
        P=_ol(w-2*i,h-2*i,r-i,cx,cy,n_)
        if bulge and i<0: P=[(x+bulge*c*math.copysign(.7,x),y+bulge*c*math.copysign(.7,y)) for x,y in P for c in[max(0,min(1,(abs(x)-w/2+r*1.4)/r))*max(0,min(1,(abs(y)-h/2+r*1.4)/r))*(-i/1.3)]]
        V+=[(x*mm,y*mm,z*mm) for x,y in P]
    for j in range(len(prof)-1): F_+=[(j*q+a,j*q+(a+1)%q,(j+1)*q+(a+1)%q,(j+1)*q+a) for a in range(q)]
    if caps[0]: F_.append(tuple(range(q))[::-1])
    if caps[1]: F_.append(tuple(range((len(prof)-1)*q,len(prof)*q)))
    return _mesh(n,V,F_,m,par,**k)
def _prism(P,M,a,b):
    """render script"""
    n=len(P); V=[M@Vector((x*mm,y*mm,z*mm)) for z in(a,b) for x,y in P]; return V,[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
def _cut(o,L,**k):
    V=[];F_=[]
    for v,f in L: b=len(V); V+=v; F_+=[tuple(i+b for i in q) for q in f]
    me=D.meshes.new('_刀'); me.from_pydata([tuple(v) for v in V],[],F_); me.update(); c=D.objects.new('_刀',me); _coll().objects.link(c); par=o.parent; o.parent=None
    m=o.modifiers.new('b','BOOLEAN'); m.operation='DIFFERENCE'; m.solver='EXACT'; m.use_self=False; m.object=c; bpy.context.view_layer.update()
    n=D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); old=o.data; o.modifiers.clear(); o.data=n; n.name=old.name; D.meshes.remove(old); D.objects.remove(c); D.meshes.remove(me); o.parent=par; _fin(o,**k); return o

_S=lambda y,z: Matrix.Translation((0,y*mm,z*mm))@Matrix.Rotation(math.pi/2,4,'X')
_T=lambda y,z: Matrix.Translation((0,y*mm,z*mm))@Matrix.Rotation(-math.pi/2,4,'X')

class _N:
    def __init__(s,name):
        s.m=D.materials.new('屏机_'+name); s.m.use_nodes=True; s.t=s.m.node_tree; s.t.nodes.clear(); s.out=s.t.nodes.new('ShaderNodeOutputMaterial')
    def n(s,k,inp=None,**a):
        x=s.t.nodes.new('ShaderNode'+k)
        for q,v in a.items(): setattr(x,q,v)
        for q,v in (inp or {}).items(): s.set(x.inputs[q],v)
        return x
    def set(s,i,v):
        if hasattr(v,'node'): s.t.links.new(v,i)
        else: i.default_value=v
    def M(s,op,a,b=0,c=0,clamp=False):
        x=s.n('Math',operation=op,use_clamp=clamp); [s.set(x.inputs[i],v) for i,v in enumerate((a,b,c))]; return x.outputs[0]
    def R(s,v,a,b,c=0,d=1): x=s.n('MapRange',{0:v,1:a,2:b,3:c,4:d},interpolation_type='SMOOTHSTEP'); return x.outputs[0]
    def noise(s,sc,det=4,ro=.6,vec=None,stretch=None):
        v=vec or s.n('TexCoord').outputs['Object']
        if stretch: v=s.n('Mapping',{0:v,3:stretch}).outputs[0]
        return s.n('TexNoise',{'Vector':v,'Scale':sc,'Detail':det,'Roughness':ro}).outputs[0]
    def mix(s,f,a,b,blend='MIX'):
        x=s.n('Mix',data_type='RGBA',blend_type=blend); s.set(x.inputs[0],f); s.set(x.inputs[6],a); s.set(x.inputs[7],b); return x.outputs[2]
    def ms(s,f,a,b): x=s.n('MixShader'); s.set(x.inputs[0],f); s.set(x.inputs[1],a); s.set(x.inputs[2],b); return x.outputs[0]
    def img(s,f,data=False,interp='Linear'):
        i=D.images.load(TX+f,check_existing=True); i.colorspace_settings.name='Non-Color' if data else 'sRGB'; x=s.n('TexImage',interpolation=interp,extension='EXTEND'); x.image=i; return x.outputs[0]
    def pbr(s,**k): x=s.n('BsdfPrincipled',{q.replace('_',' '):v for q,v in k.items()}); return x
    def done(s,x): s.t.links.new(x,s.out.inputs[0]); return s.m
def _c(*a): return (*a,1)
def _frame_mat(kind,w,h):
    """render script"""
    N=_N('边框_'+kind); o=N.n('TexCoord').outputs['Object']; sp=N.n('SeparateXYZ',{0:o}); ax=N.M('ABSOLUTE',sp.outputs[0]); ay=N.M('ABSOLUTE',sp.outputs[1])
    cor=N.M('MULTIPLY',N.R(ax,w*.36*mm,w*.5*mm),N.R(ay,h*.42*mm,h*.5*mm)); n=N.noise(420,5,.65); big=N.noise(60,4)
    k=1.25 if kind=='weng' else .45; wear=N.R(N.M('MULTIPLY_ADD',cor,.30*k,n),.62,.70); col=N.mix(big,_c(.030,.042,.062) if kind=='weng' else _c(.055,.085,.10),_c(.048,.060,.082) if kind=='weng' else _c(.085,.12,.135)); col=N.mix(wear,col,_c(.30,.29,.27))
    sc=N.noise(900,2,.5,None,(1,.03,1)); r=N.M('ADD',N.M('MULTIPLY',big,.25),N.M('MULTIPLY_ADD',wear,.25,.20)); r=N.M('ADD',r,N.M('MULTIPLY',N.R(sc,.6,.7),.15))
    b=N.n('Bump',{'Strength':.12,'Distance':.0002,'Height':N.noise(2600,2)}).outputs[0]; return N.done(N.pbr(Base_Color=col,Roughness=r,Metallic=.25,Normal=b).outputs[0])
def _ink():
    N=_N('黑玻璃'); return N.done(N.pbr(Base_Color=_c(.0035,.0035,.004),Roughness=N.M('MULTIPLY_ADD',N.noise(90,5),.10,.03),**{'Specular_IOR_Level':.35}).outputs[0])
def _plain(n,c,r=.5,**k):
    m=D.materials.get('屏机_'+n)
    if m: return m
    N=_N(n); return N.done(N.pbr(Base_Color=_c(*c),Roughness=N.M('MULTIPLY_ADD',N.noise(700,4),.25,r-.12),**k).outputs[0])
def _tpu():
    """render script"""
    N=_N('软壳'); a=N.noise(38,5,.62); sp=N.n('SeparateXYZ',{0:N.n('TexCoord').outputs['Object']}); ed=N.R(N.M('ABSOLUTE',sp.outputs[0]),.030,.0395); ed=N.M('MAXIMUM',ed,N.R(N.M('ABSOLUTE',sp.outputs[1]),.070,.084))
    y=N.M('MULTIPLY_ADD',ed,.45,N.M('MULTIPLY',a,.8),clamp=True); col=N.mix(y,_c(.93,.87,.66),_c(.80,.56,.20)); fine=N.noise(1500,3); sc=N.noise(700,2,.5,None,(1,.05,.3)); dirt=N.M('MULTIPLY',N.R(N.noise(260,5,.7),.52,.74),.45)
    ro=N.M('ADD',N.M('MULTIPLY_ADD',a,.22,.08),N.M('MULTIPLY',N.R(sc,.58,.7),.2)); bp=N.n('Bump',{'Strength':.25,'Distance':.0002,'Height':N.M('ADD',a,N.M('MULTIPLY',fine,.15))}).outputs[0]
    g=N.pbr(Base_Color=col,Roughness=ro,IOR=1.49,Normal=bp,**{'Transmission_Weight':1.}).outputs[0]
    d=N.n('AddShader',{0:N.n('BsdfDiffuse',{0:N.mix(dirt,_c(.40,.29,.11),_c(.10,.08,.055))}).outputs[0],1:N.n('BsdfTranslucent',{0:_c(.45,.31,.10)}).outputs[0]}).outputs[0]
    return N.done(N.ms(N.M('MULTIPLY_ADD',y,.22,N.M('MULTIPLY_ADD',dirt,.5,.12)),g,d))
def _film(kind):
    """render script"""
    N=_N('膜_'+kind); t=N.n('SeparateColor',{0:N.img(kind+'_膜.jpg',True)}); g,c,d=t.outputs; nm=None
    if kind=='redmi':
        s=N.n('SeparateColor',{0:N.img('redmi_膜_碎片.png',True,'Closest')}); v=N.n('CombineXYZ',{0:N.M('MULTIPLY',N.M('SUBTRACT',s.outputs[0],.502),.05),1:N.M('MULTIPLY',N.M('SUBTRACT',s.outputs[1],.502),.05)}).outputs[0]
        v=N.n('VectorTransform',{0:v},vector_type='VECTOR',convert_from='OBJECT',convert_to='WORLD').outputs[0]; a=N.n('VectorMath',{0:N.n('NewGeometry').outputs['Normal'],1:v},operation='ADD').outputs[0]; a=N.n('VectorMath',{0:a},operation='NORMALIZE').outputs[0]
        nm=N.n('Bump',{'Strength':.6,'Distance':.0001,'Height':c,'Normal':a}).outputs[0]
    k={'Normal':nm} if nm else {}; fr=N.n('Fresnel',{'IOR':1.5,**k}).outputs[0]
    sharp=N.n('BsdfGlossy',{0:_c(1,1,1),'Roughness':N.M('MULTIPLY_ADD',g,.10,.025),**k}).outputs[0]; soft=N.n('BsdfGlossy',{0:_c(.95,.97,1),'Roughness':.34,**k}).outputs[0]
    x=N.ms(fr,N.n('BsdfTransparent').outputs[0],N.ms(N.M('MULTIPLY',g,.75,clamp=True),sharp,soft)); x=N.ms(N.M('MULTIPLY',g,.045),x,N.n('BsdfDiffuse',{0:_c(.62,.60,.55)}).outputs[0])
    x=N.ms(N.M('MULTIPLY',d,.55,clamp=True),x,N.n('BsdfDiffuse',{0:_c(.36,.33,.28)}).outputs[0])
    if kind=='redmi': x=N.ms(N.M('MULTIPLY',c,.72,clamp=True),x,N.ms(.5,N.n('BsdfGlossy',{0:_c(.95,.97,1),'Roughness':.28}).outputs[0],N.n('BsdfDiffuse',{0:_c(.62,.66,.68)}).outputs[0]))
    return N.done(x)
def _screen(kind,S,rad,lens,width):
    """render script"""
    N=_N('发光_'+kind); uv=N.n('UVMap').outputs[0]; sel=N.n('Value',name='选',label='选').outputs[0]; bl=N.n('Value',name='亮',label='亮').outputs[0]; c=None
    for i,u in enumerate(S['ui']): t=N.img(f'{kind}_{u}.jpg'); c=t if c is None else N.mix(N.M('GREATER_THAN',sel,i-.5),c,t)
    lk=N.n('SeparateColor',{0:N.img(kind+'_漏光.png',True)}).outputs[0]; c=N.mix(1,c,N.mix(1,_c(.010,.0125,.018),lk,'MULTIPLY'),'ADD')

    cols=S['cols']; rows=round(cols*S['sh']/S['sw']); sp=N.n('SeparateXYZ',{0:uv}); fx=N.M('FRACT',N.M('MULTIPLY',sp.outputs[0],cols)); fy=N.M('FRACT',N.M('MULTIPLY',sp.outputs[1],rows)); gy=N.R(N.M('ABSOLUTE',N.M('SUBTRACT',fy,.5)),.47,.40)
    ch=[N.M('MULTIPLY',N.M('MULTIPLY',N.R(N.M('ABSOLUTE',N.M('SUBTRACT',fx,(i+.5)/3)),.155,.115),gy),1/(.27*.87)) for i in range(3)]
    pit=S['sw']*mm/cols; foot=36/lens/width; near,far=pit/3/foot,pit/1.8/foot; vz=N.n('CameraData').outputs['View Distance']; ga=N.R(vz,near,far,1,0); c=N.mix(ga,c,N.mix(1,c,N.n('CombineColor',{i:v for i,v in enumerate(ch)}).outputs[0],'MULTIPLY'))
    f=N.n('LayerWeight',{0:.5}).outputs['Facing']; lp=N.n('LightPath'); st=N.M('MULTIPLY',bl,N.M('MULTIPLY',rad,N.R(f,.25,.98,1,.30))); st=N.M('MULTIPLY',st,N.M('SUBTRACT',1,N.M('MAXIMUM',lp.outputs['Is Diffuse Ray'],lp.outputs['Is Volume Scatter Ray'])))
    b=N.pbr(Base_Color=_c(.006,.0065,.008),Roughness=.16,Emission_Color=c,Emission_Strength=st,**{'Specular_IOR_Level':.18}); m=N.done(b.outputs[0]); m.cycles.emission_sampling='NONE'; m['格']=(near,far); return m

def build(loc=(0,0,0),rz=0,kind='redmi',state=None,nits=None,K=125,lens=50,width=1920,crack=True,**k):
    if kind not in SPEC: raise ValueError(f'redmi.build：kind={kind!r} 还没做，现在有 {list(SPEC)}')
    if k: raise TypeError(f'redmi.build：不认识的参数 {list(k)}')
    S=dict(SPEC[kind]); w,h,t,r,b0=S['w'],S['h'],S['t'],S['r'],S['base']; z1=b0+t; nits=nits or S['nits']; rad=nits/K; R_=random.Random(7)
    e=_empty('手机_'+kind,None,loc); e.rotation_euler=(0,0,rz); B=_empty('身',e); red=kind=='redmi'
    fm=_frame_mat(kind,w,h); ink=_ink(); hole=_plain('孔里',(.004,.004,.004),.9); metal=_plain('金属件',(.42,.41,.39),.34,Metallic=1.)

    zs=b0+t*.42; fr=_loft('机身',w,h,r,[(2.6,b0),(1.3,b0+.22),(.55,b0+.75),(.12,b0+1.7),(0,b0+2.8),(0,zs-.10),(.13,zs-.06),(.13,zs+.06),(0,zs+.10),(0,z1-1.6),(.10,z1-1.0),(.34,z1-.72),(.62,z1-.66),(.70,z1-.95)],fm,B)
    zc=b0+t*.46; circ=lambda q,x=0,y=0,n=20:[(x+q*math.cos(6.2832*i/n),y+q*math.sin(6.2832*i/n)) for i in range(n)]
    L=[_prism(_ol(9.0,3.25,1.6,0,0,8),_S(-h/2,zc),-7,3)]+[_prism(circ(.62,x),_S(-h/2,zc),-3,3) for x in[14+2.35*i for i in range(6)]]+[_prism(circ(.5,-13),_S(-h/2,zc),-3,3),_prism(circ(1.78,20,0,28),_T(h/2,zc),-9,3),_prism(circ(.45,-6),_T(h/2,zc),-3,3)]
    _cut(fr,L)
    def bar(n,W,H,d,m,M,rr=.4): return _part(n,W,H,d,m,M,rr,B)
    _part('接口舌',6.7,.7,4.4,_plain('接口黑胶',(.012,.012,.013),.5),_S(-h/2+5.2,zc),.3,B)
    for s in(1,-1): _part('接口触点',5.6,.06,3.4,metal,_S(-h/2+4.6,zc+s*.38),.02,B)
    side=lambda y,sx:Matrix.Translation((sx*w/2*mm,y*mm,zc*mm))@Matrix.Rotation(sx*math.pi/2,4,'Y')@Matrix.Rotation(math.pi/2,4,'Z')
    if not red:
        for y,l in((16,9.5),(38,20)): _part('侧键',l,2.3,.45,fm,side(y,1),.9,B)
        _part('卡槽',16,2.9,.03,fm,side(45,-1),1.2,B)

    gl=_loft('玻璃',w-1.5,h-1.5,r-.75,[(0,z1-1.2),(0,z1-.42),(.10,z1-.22),(.36,z1-.06),(.85,z1)],ink,B); EY=h/2-(2.1 if red else 3.4); EW,EH=(13,.62) if red else (13.2,2.0); slot=_ol(EW,EH,EH/2-.01,0,EY,10)
    _cut(gl,[_prism(slot,Matrix.Identity(4),z1-1.1,z1+1)]); _grille(EW,EH,EY,z1-.62,B,metal,hole)
    q=_empty('听筒口',B,(0,EY*mm,z1*mm))

    sy=S['sy']; P=_ol(S['sw'],S['sh'],S['sr'],0,sy); sm=_screen(kind,S,rad,lens,width); zz=z1+.012
    sc=_mesh('屏',[(x*mm,y*mm,zz*mm) for x,y in P],[tuple(range(len(P)))],sm,B,uv=(S['sw']*mm,S['sh']*mm,sy*mm))
    top=sy+S['sh']/2
    if red: cy=top-4.1; _disc('前摄黑圈',2.15,cy,zz+.010,ink,B); _disc('前摄镜片',1.0,cy,zz+.016,_plain('镜片',(.004,.006,.014),.12),B)
    else:
        cy=top-2.3; V=[(6.4*mm,(top+.2)*mm),(-6.4*mm,(top+.2)*mm)]+[(x*mm,(top-.0-y)*mm) for x,y in[(-6.4,0),(-5.0,.25),(-3.9,1.1),(-3.1,2.6),(-2.2,3.9),(-1.1,4.65),(0,4.9),(1.1,4.65),(2.2,3.9),(3.1,2.6),(3.9,1.1),(5.0,.25),(6.4,0)]]
        _mesh('水滴',[(x,y,(zz+.010)*mm) for x,y in V],[tuple(range(len(V)))],ink,B); _disc('前摄镜片',1.15,cy,zz+.016,_plain('镜片',(.004,.006,.014),.12),B)

    fw,fh=S['film']; zf=z1+.03; fl=_loft('钢化膜',fw,fh,r-1.4,[(0,zf),(0,zf+.17),(.05,zf+.25),(.16,zf+.31),(.34,zf+.33)],_film(kind),B)
    L=[]
    if red and crack: x,y=fw/2,fh/2; L.append(_prism([(x+3,y+3),(x-3.9,y+3),(x-3.7,y-.1),(x-2.9,y-.9),(x-2.6,y-2.0),(x-1.3,y-2.7),(x-.9,y-4.1),(x-.2,y-5.6),(x+3,y-5.9)],Matrix.Identity(4),zf-1,zf+1))
    if EY+EH/2<fh/2-.5: L.append(_prism(_ol(EW+1.6,EH+1.5,(EH+1.5)/2-.01,0,EY,10),Matrix.Identity(4),zf-1,zf+1))
    elif red: L.append(_prism(_ol(EW+4,7,1.2,0,fh/2+1.6,6),Matrix.Identity(4),zf-1,zf+1))
    if L: _cut(fl,L,uv=(fw*mm,fh*mm,0))
    else: _fin(fl,uv=(fw*mm,fh*mm,0))
    import bmesh
    bm=bmesh.new(); bm.from_mesh(fl.data); bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.normal.z<-.9],context='FACES'); bm.to_mesh(fl.data); bm.free(); fl.visible_shadow=False

    ix,iy,iw,ih=(-w/2+15,h/2-21,19,30) if red else (0,h/2-26,15,28); bump=1.1
    lens_=_plain('镜片',(.004,.006,.014),.12); _loft('摄像头台',iw,ih,5,[(.5,b0-bump),(.12,b0-bump+.15),(0,b0-bump+.45),(0,b0+.3)],fm,B,ix,iy)
    for dx,dy,q in((-3.6,8.5,3.9),(-3.6,-1.0,3.4),(4.6,3.6,1.9)) if red else((0,7.5,4.2),(0,-3.5,3.2)):
        for n,q_,zz_,m_ in(('镜头圈',q,b0-bump-.06,metal),('镜头玻璃',q-.55,b0-bump-.07,lens_)): _disc(n,q_,iy+dy,zz_,m_,B,ix+dx,True)
    _disc('闪光灯',1.6,iy-10.5,b0-bump-.06,_plain('闪光灯',(.75,.70,.42),.3),B,ix+(0 if not red else 3),True)
    if red: _case(S,B,zc,(ix,iy,iw,ih),side)
    else:
        a=math.atan((bump+.07)/((iy-ih/2)-(-h/2+2.6))); B.rotation_euler=(a,0,0); y0=(-h/2+2.6)*mm; B.location=(0,y0-y0*math.cos(a),-y0*math.sin(a)); e['歪']=a

    l=D.lights.new('屏光','AREA'); l.shape='RECTANGLE'; l.size=S['sw']*mm; l.size_y=S['sh']*mm; l.spread=math.radians(165); o=D.objects.new('屏光',l); _coll().objects.link(o); o.parent=B; o.location=(0,sy*mm,(zf+.36)*mm); o.rotation_euler=(math.pi,0,0); o.visible_camera=False; o.visible_glossy=False; o.visible_transmission=False
    xs,ypx,q,col=DOTS[kind]; N=_N('点_'+kind); lp=N.n('LightPath'); dm=N.done(N.n('Emission',{0:_c(*col),1:rad}).outputs[0]); dm.cycles.emission_sampling='NONE'; px=S['sw']/1080; py=S['sh']/2400
    for i,x in enumerate(xs): o=_disc(f'点{i}',q*px,0,0,dm,B); o.location=((x*px-S['sw']/2)*mm,(top-ypx*py)*mm,(zz+.008)*mm); o.visible_diffuse=False; o.visible_shadow=False
    e['kind']=kind; e['nits']=nits; e['K']=K; e['屏材质']=sm.name; e['屏']=(S['sw'],S['sh'],sy,z1); e['半']=(w/2+(1.8 if red else 0),h/2+(1.8 if red else 0)); e['厚']=10.45 if red else t
    _set(e,state or('dial' if red else 'ring'),317); bpy.context.view_layer.update(); return e
def _part(n,W,H,d,m,M,rr,par):
    o=_loft(n,W,H,rr,[(0,-1),(0,d*.6),(min(rr,.18)*.35,d*.88),(min(rr,.18),d)],m,par,n_=5); o.data.transform(M); o.data.update(); return o
def _disc(n,q,y,z,m,par,x=0,down=False):
    c=40; V=[((x+q*math.cos(6.2832*i/c))*mm,(y+q*math.sin(6.2832*i/c))*mm,z*mm) for i in range(c)]; return _mesh(n,V,[tuple(range(c))[::-1 if down else 1]],m,par)
def _grille(W,H,cy,z,par,m,dark):
    """render script"""
    pit=.42; rad=.135; q=8; V=[];F_=[]; nx,ny=int(W/pit/2)+1,int(H/pit/2)+1
    for iy in range(-ny,ny+1):
        for ix in range(-nx,nx+1):
            X,Y=ix*pit,cy+iy*pit
            if abs(X)>W/2+.3 or abs(Y-cy)>H/2+.3: continue
            k=len(V); A=[6.2832*j/q for j in range(q)]
            for a in A: s=pit/2/max(abs(math.cos(a)),abs(math.sin(a))); V.append(((X+s*math.cos(a))*mm,(Y+s*math.sin(a))*mm,z*mm))
            for zz in(z,z-.2): V+=[((X+rad*math.cos(a))*mm,(Y+rad*math.sin(a))*mm,zz*mm) for a in A]
            F_+=[(k+j,k+(j+1)%q,k+q+(j+1)%q,k+q+j) for j in range(q)]+[(k+q+j,k+q+(j+1)%q,k+2*q+(j+1)%q,k+2*q+j) for j in range(q)]
    _mesh('听筒网',V,F_,m,par); a,b=W/2+.2,H/2+.2; _mesh('听筒底',[(x*mm,(cy+y)*mm,(z-.4)*mm) for x,y in((-a,-b),(a,-b),(a,b),(-a,b))],[(0,1,2,3)],dark,par)
def _case(S,B,zc,cam,side):
    w,h,r=S['w'],S['h'],S['r']; m=_tpu(); R_=random.Random(4)
    o=_loft('软壳',w,h,r,[(2.4,0),(1.1,.12),(.1,.5),(-.75,1.3),(-1.25,2.6),(-1.32,5.2),(-1.28,8.4),(-1.12,9.7),(-.85,10.22),(-.45,10.42),(-.05,10.36),(.22,10.12),(.24,9.80),(-.04,9.35),(-.07,8.6),(-.07,4.0),(.0,2.95),(.40,1.9),(1.15,1.36),(2.4,1.165)],m,B,bulge=1.0)
    ix,iy,iw,ih=cam; L=[_prism(_ol(13,6.2,2.6,0,.2,8),_S(-h/2,zc),-2.5,4),_prism(_ol(16.5,3.4,1.6,19.9,0,8),_S(-h/2,zc),-2.5,4),_prism(_ol(2.4,2.4,1.19,-13,0,6),_S(-h/2,zc),-2.5,4),_prism(_ol(7.4,5.6,2.7,20,0,8),_T(h/2,zc),-2.5,4),_prism(_ol(iw+1.6,ih+1.6,5.6,ix,iy,8),Matrix.Identity(4),-1,1.5)]
    _cut(o,L)
    for v in o.data.vertices:
        x,y,z=v.co/mm; k=max(0,(z-6)/4.4)
        if x>w/2-2: v.co.x+=.75*mm*k*math.exp(-((y+22)/26)**2)
        if x<-w/2+2: v.co.x-=.3*mm*k*math.exp(-((y-30)/20)**2)
        v.co.z+=k*mm*.10*(math.sin(y*.11+1)+math.sin(x*.19+y*.05))
    o.data.update(); o.visible_shadow=False
    for y,l in((16,11),(38,22)):
        p=_part('壳上按键',l,3.1,.75,m,side(y,1)@Matrix.Translation((0,0,1.25*mm)),1.3,B); p.visible_shadow=False
def place(old,kind='redmi',rest=True,press=.006,**k):
    """render script"""
    bpy.context.view_layer.update(); e=build(kind=kind,**k); M=old.matrix_world.normalized(); A=Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
    e.matrix_world=M@A@Matrix.Translation((0,0,-e['厚']/2*mm))
    for o in [old,*old.children_recursive]: o.hide_render=o.hide_viewport=True
    for o in bpy.context.scene.objects:
        if o.type=='LIGHT' and o.name.split('.')[0]==old.name+'光': o.hide_render=True
    bpy.context.view_layer.update()
    if rest:
        me=e.children_recursive; vis=[o.hide_viewport for o in me]
        for o in me: o.hide_viewport=True
        bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); M=e.matrix_world.copy(); n=(M.to_3x3()@Vector((0,0,1))).normalized(); w,h=e['半']; g=[]
        for i in range(-6,7):
            for j in range(-12,13):
                p=M@Vector((i/6*(w-3)*mm,j/12*(h-3)*mm,.012)); r=bpy.context.scene.ray_cast(dg,p,-n,distance=.15)
                if r[0]: g.append((r[1]-p).length-.012)
        for o,v in zip(me,vis): o.hide_viewport=v
        if g: e.location=e.location-n*(min(g)+press); e['落下']=min(g)+press
        bpy.context.view_layer.update()
    return e

_META=None
def _avg(kind,i):
    global _META
    if _META is None: _META=json.load(open(TX+'redmi_ui.json'))
    return Vector(_META[f"{kind}_{SPEC[kind]['ui'][i]}"])+Vector((.0025,.003,.0043))
def _idx(kind,st,n): u=SPEC[kind]['ui']; k={'dial':'拨号','miss':'无人','ring':'来电'}[st]+(str(n) if kind=='redmi' else ''); return u.index(k)
def _kid(e,n): return next(o for o in e.children_recursive if o.name.split('.')[0]==n)
def _watt(e,i):
    w,h,_,_=e['屏']; c=_avg(e['kind'],i); m=max(c); return math.pi*w*h*mm*mm*e['nits']/e['K']*m,c/m
def _set(e,st,n=317):
    nt=D.materials[e['屏材质']].node_tree.nodes; l=_kid(e,'屏光').data; i=0 if st=='off' else _idx(e['kind'],st,n); on=st!='off'
    nt['亮'].outputs[0].default_value=float(on); nt['选'].outputs[0].default_value=i; p,c=_watt(e,i); l.energy=p*on; l.color=c
    for k in range(3): _kid(e,f'点{k}').scale=(1,1,1) if st=='dial' else (0,0,0)
def _curves(idb):
    a=idb.animation_data
    return [f for ly in a.action.layers for s in ly.strips for b in s.channelbags for f in b.fcurves] if a and a.action else []
def show(e,keys,end=None):
    """render script"""
    keys=sorted((list(k)+[317])[:3] for k in keys); m=D.materials[e['屏材质']].node_tree; A,B_=m.nodes['亮'].outputs[0],m.nodes['选'].outputs[0]; l=_kid(e,'屏光').data; end=end or bpy.context.scene.frame_end; dots=[_kid(e,f'点{k}') for k in range(3)]
    def key(f,a,i):
        A.default_value=a; A.keyframe_insert('default_value',frame=f); p,c=_watt(e,i); l.energy=p*a; l.color=c; l.keyframe_insert('energy',frame=f); l.keyframe_insert('color',frame=f)
    def ui(f,i): B_.default_value=i; B_.keyframe_insert('default_value',frame=f)
    lev,i=0.,0; seg=[]
    for j,(f,st,n) in enumerate(keys):
        t={'off':0.,'dim':.22}.get(st,1.); ni=i if st in('off','dim') else _idx(e['kind'],st,n)
        if j: key(f-1,lev,i)
        if ni!=i or not j: ui(f,ni)
        if not j: key(f,t,ni)
        elif t>lev: key(f,lev+(t-lev)*.35,ni); key(f+2,t,ni)
        elif t<lev: key(f,lev,ni); key(f+3,t,ni)
        else: key(f,t,ni)
        lev,i=t,ni; seg.append((f,keys[j+1][0] if j+1<len(keys) else end+1,st))
    for o in dots:
        o.scale=(0,0,0); o.keyframe_insert('scale',frame=min(1,keys[0][0]))
    for a,b,st in seg:
        for k,o in enumerate(dots):
            q=[(a,0.)]
            if st=='dial':
                q=[]; f=a
                while f<b: q+=[(f,0.),(f+7+k*7,1.)]; f+=32
            for f,v in q:
                if f<b: o.scale=(v,)*3; o.keyframe_insert('scale',frame=f)
    for idb,kind in((m,None),(l,'LINEAR'),*((o,'CONSTANT') for o in dots)):
        for c in _curves(idb):
            for p in c.keyframe_points: p.interpolation=kind or('CONSTANT' if '"选"' in c.data_path else 'LINEAR')
    return e
def point(e,u,v,lift=0):
    """render script"""
    bpy.context.view_layer.update(); w,h,sy,z=e['屏']; M=_kid(e,'屏').matrix_world; return M@Vector(((u-.5)*w*mm,(sy+(.5-v)*h)*mm,(z+lift*1000)*mm)),(M.to_3x3()@Vector((0,0,1))).normalized()
def lux(e,p):
    p=Vector(p); q,n=point(e,.5,.5); d=p-q; l=_kid(e,'屏光').data; lum=sum(a*b for a,b in zip(l.color,(.2126,.7152,.0722))); I=l.energy*lum*e['K']/math.pi; return I*max(0,d.normalized().dot(n))/d.length_squared

def buzz(e,f0,f1,walls=(),drift=.0011,on=30,off=36,amp=.00016,heading=None,seed=1,fps=30):
    """render script"""
    b=_kid(e,'身'); R_=random.Random(seed); bpy.context.view_layer.update(); W=e.matrix_world.inverted(); base,rb=b.location.copy(),b.rotation_euler.copy(); hw,hh=[x*mm for x in e['半']]; ws=[]
    for p,n in walls: q=W@Vector((*p,e.matrix_world.translation.z)); v=W.to_3x3()@Vector((*n,0)); v=Vector((v.x,v.y)).normalized(); ws.append((Vector((q.x,q.y)),v))
    x=Vector((0,0)); a=0.; hd=R_.uniform(0,6.28) if heading is None else heading-e.matrix_world.to_euler().z; spin=R_.choice((-1,1))*math.radians(.7); ev=[]; touch=False
    b.location=base; b.rotation_euler=rb; b.keyframe_insert('location',frame=f0-1); b.keyframe_insert('rotation_euler',frame=f0-1)
    for f in range(f0,f1+1):
        c=(f-f0)%(on+off); act=c<on; j=Vector((0,0)); dz=ja=0.
        if act:
            if not c: ev.append(('手机在地上震一阵，嗡嗡带着塑料磕地的嗒嗒',round((f-1)/fps,2)))
            g=min(1,(c+1)/3,(on-c)/2); hd+=R_.gauss(0,.10); x+=Vector((math.cos(hd),math.sin(hd)))*drift/fps*g*R_.uniform(.4,1.6); a+=spin/fps*g*R_.uniform(.2,1.8); s=1 if f%2 else -1; j=Vector((s*amp*g*R_.uniform(.6,1),R_.gauss(0,amp*.4*g))); ja=math.radians(.05)*g*R_.gauss(0,1); dz=amp*.35*g*R_.random()
            hit=False
            for p,n in ws:
                cs=[Vector((sx*hw*math.cos(a)-sy*hh*math.sin(a),sx*hw*math.sin(a)+sy*hh*math.cos(a))) for sx in(-1,1) for sy in(-1,1)]; dd=[((x+q-p).dot(n),q) for q in cs]; pen,q=min(dd,key=lambda z:z[0])
                if pen<amp*1.1:
                    x+=n*(amp*1.1-pen); hit=True; h_=Vector((math.cos(hd),math.sin(hd))); h_=(h_-n*min(0,h_.dot(n))); hd=math.atan2(h_.y,h_.x) if h_.length>.05 else hd+1.; a-=math.copysign(min(.0006,abs(q.x*n.y-q.y*n.x)*.02),-(q.x*n.y-q.y*n.x))
            if hit and not touch: ev.append(('机身顶上筐边，声音变硬，带着筐一起响',round((f-1)/fps,2)))
            touch=hit
        elif c>on: continue
        b.location=base+Vector((x.x+j.x,x.y+j.y,dz)); b.rotation_euler=(rb.x,rb.y,rb.z+a+ja); b.keyframe_insert('location',frame=f); b.keyframe_insert('rotation_euler',frame=f)
    for c in _curves(b):
        for p in c.keyframe_points: p.interpolation='CONSTANT' if off else 'LINEAR'
    return ev
