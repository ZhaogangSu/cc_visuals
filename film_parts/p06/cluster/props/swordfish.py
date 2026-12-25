"""render script"""
import bpy, math, os
import numpy as np
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'swordfish')
pi=math.pi
def ss(a,b,x):
    t=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return t*t*(3-2*t)
def pchip(xs,ys,x):
    xs=np.asarray(xs,float); ys=np.asarray(ys,float)
    if xs[0]>xs[-1]: xs=xs[::-1]; ys=ys[::-1]
    h=np.diff(xs); d=np.diff(ys)/h; m=np.zeros_like(ys); m[0]=d[0]; m[-1]=d[-1]
    for i in range(1,len(xs)-1):
        if d[i-1]*d[i]>0: w1=2*h[i]+h[i-1]; w2=h[i]+2*h[i-1]; m[i]=(w1+w2)/(w1/d[i-1]+w2/d[i])
    x=np.clip(np.asarray(x,float),xs[0],xs[-1]); i=np.clip(np.searchsorted(xs,x)-1,0,len(h)-1); t=(x-xs[i])/h[i]
    return (2*t**3-3*t*t+1)*ys[i]+(t**3-2*t*t+t)*h[i]*m[i]+(-2*t**3+3*t*t)*ys[i+1]+(t**3-t*t)*h[i]*m[i+1]

T=np.array([(1.85,.0025,-.0025,.0035,1.6),(1.80,.004,-.004,.010,1.6),(1.60,.0055,-.0055,.018,1.6),(1.30,.008,-.008,.027,1.6),(1.12,.013,-.011,.034,1.7),(1.02,.022,-.016,.041,1.8),
 (.93,.044,-.026,.054,2),(.84,.076,-.050,.072,2),(.74,.115,-.112,.093,2),(.62,.158,-.160,.116,2),(.50,.186,-.185,.133,2),(.30,.204,-.185,.145,2),(0,.199,-.185,.146,2),(-.30,.170,-.185,.126,2),
 (-.50,.140,-.183,.100,2),(-.62,.113,-.128,.078,2),(-.80,.078,-.080,.058,2),(-.95,.050,-.050,.041,2),(-1.045,.031,-.031,.030,2),(-1.10,.028,-.028,.018,2),(-1.14,.010,-.010,.006,2)])
def col(i,x): return pchip(T[:,0],T[:,i],x)
def bc(x): return pchip([-.56,-.40,-.20,.0,.07,.14,.20,.30,.45,.58],[-.036,-.043,-.040,-.022,-.005,0,-.006,-.027,-.035,-.014],x)
def cutwin(x): return ss(-.555,-.50,x)*(1-ss(.50,.555,x))
def rnd1(x,seed,f):
    r=np.random.RandomState(seed); return sum(np.sin(x*f*(k+1)*1.37+r.rand()*6.28)*r.uniform(.4,1)/(k+1) for k in range(5))/1.7
def ridgew(x): return ss(-.475,-.462,x)*(1-ss(.095,.14,x))+.94*ss(.165,.215,x)*(1-ss(.462,.475,x))
def gapo(x): return cutwin(x)*np.clip(.0027+.0015*rnd1(x,3,23)+.0007*rnd1(x,8,90),.0006,1)
def gapi(x,show=1.0): return (.0002+(.0086*(.25+.75*show))*ss(.104,.140,x)*(1-ss(.150,.184,x)))*cutwin(x)
def surf0(x,th):
    """render script"""
    top,bot,w,n=(col(i,x) for i in (1,2,3,4)); m=(top+bot)*.25; c=np.cos(th); s=np.sin(th); e=2/n
    c=np.sign(c)*np.abs(c)**e; s=np.sign(s)*np.abs(s)**e
    return np.where(c>0,m-(m-bot)*c,m-(top-m)*c), w*s
EYE=(.845,1.62)
def disp(x,th,b):
    """render script"""
    d=np.zeros_like(b); S=lambda c,s,v:np.exp(-((v-c)/s)**2); thw=np.mod(th+pi,2*pi)-pi; ven=np.abs(thw)<1

    q=np.clip(np.abs(b)/.0228,0,1); prof=np.where(q<.42,np.sqrt(np.clip(1-(q*.95)**2,0,1)),0); k=math.sqrt(1-(.42*.95)**2); prof=np.where(q<.42,prof,k*(1-ss(.42,1,q)))
    d+=ven*prof*.0125*ridgew(x)

    a0=np.cos(th); d+=.020*np.exp(-(a0/.22)**2)*ss(-1.10,-1.03,x)*(1-ss(-.95,-.84,x))

    for x0,sl,dp in((-.905,.018,.0042),(-.919,-.010,.0032)):
        u=(x-x0-sl*np.cos(th+.6))/.0062; d+=-dp*np.exp(-u*u)+dp*.35*np.exp(-((np.abs(u)-1.9)/.7)**2)

    r=np.hypot(x-EYE[0],(np.abs(thw)-EYE[1])*.072); d+=-.0135*(1-ss(.026,.036,r))+.0032*np.exp(-((r-.041)/.0055)**2)-.0028*np.exp(-((r-.054)/.008)**2)

    side=np.exp(-((np.abs(thw)-1.15)/.55)**2); d+=side*(-.0040*S(.745,.010,x+.03*np.cos(2*thw))+.004*S(.70,.03,x)-.0030*S(.655,.006,x+.02*np.cos(3*thw)))

    d+=.0022*np.sin(x*9+np.sin(th*2)*1.3)*np.sin(th*3+x*4)*ss(-.95,-.6,x)*(1-ss(.5,.75,x))
    for x0,t0,rr,dp in((-.12,.62,.035,.0035),(-.30,1.15,.05,.005),(.24,1.75,.06,.005),(-.52,1.5,.04,.004)): d+=-dp*np.exp(-(((x-x0)/rr)**2+((thw-t0)*.14/rr)**2))
    return d
RT=np.array([(1.9,.5),(1,8),(.84,9.5),(.5,12.5),(.2,14),(-.3,13.5),(-.7,8.5),(-1.05,3),(-1.5,2)])
def rho(x): return np.radians(pchip(RT[:,0],RT[:,1],x))
_z=None
def zc(x):
    global _z
    if _z is None:
        xs=np.linspace(-1.05,.9,120); th=np.linspace(0,2*pi,240); a,b=surf0(xs[:,None]*np.ones((1,240)),th[None]*np.ones((120,1))); r=rho(xs)[:,None]
        z=-(-a*np.sin(r)+b*np.cos(r)).min(1)-.010*ss(-.8,-.3,xs)*(1-ss(.5,.8,xs)); xs=np.r_[-1.6,-1.25,xs,1.25,1.85,2]; z=np.r_[.024,.026,z,.058,.012,.01]
        k=np.r_[np.arange(0,len(xs),12)]; _z=(xs[k],z[k])
    return pchip(_z[0],_z[1],x)
def W(x,a,b):
    """render script"""
    x,a,b=np.broadcast_arrays(np.asarray(x,float),a,b); r=rho(x); y=a*np.cos(r)+b*np.sin(r); z=-a*np.sin(r)+b*np.cos(r)+zc(x)
    k=.006; z=np.where(z<k*4,k*np.log1p(np.exp(np.clip(z/k,-40,40))),z); return np.stack([x,y,z],-1)
def nrm(P):
    du=np.gradient(P,axis=0); dv=np.gradient(P,axis=1); n=np.cross(du,dv); return n/(np.linalg.norm(n,axis=-1,keepdims=True)+1e-12)
def mesh(name,V,F,mats=(),uv=None,smooth=True,uv2=None,attr=None,root=None,mi=None):
    V=np.asarray(V,float).reshape(-1,3); F=np.asarray(F,int); me=bpy.data.meshes.new(name); k=F.shape[1]
    me.vertices.add(len(V)); me.vertices.foreach_set('co',V.ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,F.size,k))
    for nm,u in(('UV',uv),('HERO',uv2)):
        if u is not None: l=me.uv_layers.new(name=nm); l.data.foreach_set('uv',np.asarray(u,float).reshape(-1,2)[F.ravel()].ravel())
    if attr:
        for nm,v in attr.items(): q=me.attributes.new(nm,'FLOAT','POINT'); q.data.foreach_set('value',np.asarray(v,float).ravel())
    for m in mats: me.materials.append(m)
    if mi is not None: me.polygons.foreach_set('material_index',mi)
    me.update(calc_edges=True); me.validate(); me.polygons.foreach_set('use_smooth',np.full(len(me.polygons),smooth)); me.update()
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
    if root: o.parent=root
    return o
def gridF(n,m,closed=False,off=0,flip=False):
    i,j=np.meshgrid(np.arange(n-1),np.arange(m if closed else m-1),indexing='ij'); j2=(j+1)%m; f=np.stack([i*m+j,(i+1)*m+j,(i+1)*m+j2,i*m+j2],-1).reshape(-1,4)+off
    return f[:,::-1] if flip else f

class NT:
    def __init__(s,name):
        m=bpy.data.materials.new(name); m.use_nodes=True; s.m=m; s.N=m.node_tree.nodes; s.L=m.node_tree.links; s.N.clear(); s.out=s.N.new('ShaderNodeOutputMaterial')
    def put(s,sock,v):
        if hasattr(v,'links'): s.L.new(v,sock)
        elif v is not None: sock.default_value=(*v,1) if isinstance(v,tuple) and len(v)==3 and sock.type=='RGBA' else v
    def M(s,op,a,b=None,c=None,clamp=False):
        n=s.N.new('ShaderNodeMath'); n.operation=op; n.use_clamp=clamp
        for i,v in enumerate((a,b,c)): s.put(n.inputs[i],v)
        return n.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        n=s.N.new('ShaderNodeMix'); n.data_type='RGBA'; n.blend_type=mode; s.put(n.inputs[0],f); s.put(n.inputs[6],a); s.put(n.inputs[7],b); return n.outputs[2]
    def rng(s,x,a,b,c=0.,d=1.):
        n=s.N.new('ShaderNodeMapRange'); n.interpolation_type='SMOOTHSTEP'; s.put(n.inputs[0],x)
        for i,v in enumerate((a,b,c,d)): s.put(n.inputs[i+1],v)
        return n.outputs[0]
    def co(s,sc=(1,1,1),k='Object',uv=None):
        if uv: t=s.N.new('ShaderNodeUVMap'); t.uv_map=uv; o=t.outputs[0]
        else: t=s.N.new('ShaderNodeTexCoord'); o=t.outputs[k]
        if sc==(1,1,1): return o
        p=s.N.new('ShaderNodeMapping'); p.inputs['Scale'].default_value=sc; s.L.new(o,p.inputs[0]); return p.outputs[0]
    def noise(s,v,sc,det=4,rough=.55,dist=0,out=0):
        n=s.N.new('ShaderNodeTexNoise'); s.put(n.inputs['Vector'],v)
        for k,q in(('Scale',sc),('Detail',det),('Roughness',rough),('Distortion',dist)): n.inputs[k].default_value=q
        return n.outputs[out]
    def vor(s,v,sc,feat='F1'):
        n=s.N.new('ShaderNodeTexVoronoi'); n.feature=feat; s.put(n.inputs['Vector'],v); n.inputs['Scale'].default_value=sc; return n.outputs[0]
    def img(s,f,uv,data=False,ext='REPEAT'):
        n=s.N.new('ShaderNodeTexImage'); n.image=image(f,data); n.extension=ext; s.L.new(uv,n.inputs[0]); return n.outputs[0]
    def bump(s,h,dist,nor=None,strength=1.):
        n=s.N.new('ShaderNodeBump'); s.put(n.inputs['Height'],h); n.inputs['Distance'].default_value=dist; n.inputs['Strength'].default_value=strength; s.put(n.inputs['Normal'],nor); return n.outputs[0]
    def sep(s,c): n=s.N.new('ShaderNodeSeparateColor'); s.L.new(c,n.inputs[0]); return n.outputs
    def pbr(s,**k):
        p=s.N.new('ShaderNodeBsdfPrincipled')
        for a,v in k.items(): s.put(p.inputs[a.replace('_',' ')],v)
        return p.outputs[0]
    def attr(s,n): a=s.N.new('ShaderNodeAttribute'); a.attribute_name=n; return a.outputs['Fac']
    def end(s,sh): s.L.new(sh,s.out.inputs[0]); return s.m
def image(f,data=False):
    p=os.path.join(D,f); i=bpy.data.images.get('SF_'+f)
    if i: return i
    i=bpy.data.images.load(p); i.name='SF_'+f; i.colorspace_settings.name='Non-Color' if data else 'sRGB'; i.pack(); return i
def wetcoat(t,o,amt=1.):
    """render script"""
    big=t.noise(o,14,3,.5,.8); film=t.rng(big,.30,.62); lump=t.noise(o,95,2,.5,.6); bead=t.rng(t.vor(o,260),.33,.10)
    beadm=t.M('MULTIPLY',bead,t.rng(t.noise(o,33,2),.50,.62)); h=t.M('ADD',t.M('MULTIPLY',film,.35),t.M('ADD',t.M('MULTIPLY',lump,.45),t.M('MULTIPLY',beadm,.0)))
    return film,t.bump(h,.0006*amt)
def m_skin():
    t=NT('SF_SKIN_LOOK'); u=t.co(uv='UV'); h=t.co(uv='HERO'); o=t.co()
    x,y,_=t.sep_xyz(h) if hasattr(t,'sep_xyz') else (lambda n:(t.L.new(h,n.inputs[0]),n.outputs)[1])(t.N.new('ShaderNodeSeparateXYZ'))
    e=.04; ins=t.M('MULTIPLY',t.M('MULTIPLY',t.rng(x,0,e),t.rng(x,1,1-e)),t.M('MULTIPLY',t.rng(y,.18,.27),t.rng(y,.82,.73)))
    c=t.mix(ins,t.img('body_col.jpg',u),t.img('hero_col.jpg',h)); d=t.mix(ins,t.img('body_dat.jpg',u,True),t.img('hero_dat.jpg',h,True)); R=t.sep(d)
    fine=t.noise(t.co((18,90,90)),9,5,.65,.4); mic=t.noise(o,1500,2,.6); hat=t.noise(t.co((60,300,300)),6,3,.6)
    c=t.mix(.32,c,t.mix(fine,(.30,.30,.30),(.72,.72,.72)),'OVERLAY'); c=t.mix(.10,c,t.mix(mic,(.2,.2,.2),(.8,.8,.8)),'OVERLAY')
    film,cn=wetcoat(t,o); n=t.bump(R[0],.0009); n=t.bump(hat,.00010,n); n=t.bump(mic,.00002,n)
    ro=t.M('ADD',t.M('MULTIPLY',R[1],.72),t.M('MULTIPLY',mic,.05)); lum=R[2]
    return t.end(t.pbr(Base_Color=c,Metallic=t.M('MULTIPLY',lum,.26),Roughness=ro,Normal=n,Coat_Weight=t.M('ADD',.65,t.M('MULTIPLY',film,.35)),Coat_Roughness=t.M('SUBTRACT',.13,t.M('MULTIPLY',film,.095)),Coat_IOR=1.36,Coat_Normal=cn,
        Subsurface_Weight=.12,Subsurface_Radius=(.004,.002,.0015),Subsurface_Scale=1.0,Specular_IOR_Level=.45))
def m_meat():
    t=NT('SF_MEAT_LOOK'); u=t.co(uv='UV'); o=t.co(); c=t.img('cut_col.jpg',u); f=t.noise(o,700,4,.6,.5); g=t.noise(o,150,3,.6,1.2)
    c=t.mix(.5,c,t.mix(f,(.3,.28,.28),(.75,.72,.72)),'OVERLAY'); n=t.bump(g,.0012); n=t.bump(f,.0003,n); _,cn=wetcoat(t,o,.6)
    return t.end(t.pbr(Base_Color=c,Roughness=.38,Normal=n,Coat_Weight=1.,Coat_Roughness=.05,Coat_IOR=1.36,Coat_Normal=cn,Subsurface_Weight=.75,Subsurface_Radius=(.0045,.0016,.0011),Subsurface_Scale=1.0))
def m_fin():
    t=NT('SF_FIN_LOOK'); o=t.co(); u=t.co(uv='UV'); s=(lambda n:(t.L.new(u,n.inputs[0]),n.outputs)[1])(t.N.new('ShaderNodeSeparateXYZ'))
    k=t.M('MULTIPLY',s[1],t.M('SUBTRACT',1.,t.M('MULTIPLY',s[0],.75))); ray=t.M('POWER',t.M('ABSOLUTE',t.M('SINE',t.M('MULTIPLY',k,t.attr('rays')))),.6); st=t.noise(t.co((2,60,1),uv='UV'),3,5,.65,.6); b=t.noise(o,26,5,.62,1.); f=t.noise(o,900,3)
    c=t.mix(t.rng(b,.35,.72),(.010,.011,.014),(.060,.050,.042)); c=t.mix(t.M('MULTIPLY',t.rng(st,.56,.74),.55),c,(.21,.18,.155)); wear=t.M('MULTIPLY',t.rng(t.attr('edge'),.90,1.0),t.rng(b,.3,.6)); c=t.mix(wear,c,(.27,.22,.19)); c=t.mix(t.M('MULTIPLY',t.rng(ray,.75,.15),.45),c,(.12,.10,.088))
    n=t.bump(ray,.0005); n=t.bump(st,.0008,n); n=t.bump(f,.00008,n); film,cn=wetcoat(t,o)
    p=t.pbr(Base_Color=c,Roughness=t.M('ADD',.30,t.M('MULTIPLY',b,.25)),Normal=n,Coat_Weight=t.M('ADD',.35,t.M('MULTIPLY',film,.65)),Coat_Roughness=.07,Coat_IOR=1.36,Coat_Normal=cn)
    return t.end(p)
def m_eye():
    t=NT('SF_EYE_LOOK'); r=t.attr('r'); o=t.co(); nz=t.noise(o,230,4,.6,.5); rr=t.M('ADD',r,t.M('MULTIPLY',t.M('SUBTRACT',nz,.5),.05))
    c=t.mix(t.rng(rr,.66,.70),(.003,.012,.034),(.20,.24,.28)); c=t.mix(t.rng(rr,.73,.86),c,(.035,.037,.042)); c=t.mix(t.M('MULTIPLY',t.rng(rr,.86,.98),t.rng(nz,.3,.6)),c,(.17,.075,.065))
    return t.end(t.pbr(Base_Color=c,Metallic=t.rng(rr,.66,.71,0,.6),Roughness=.30,Coat_Weight=.6,Coat_Roughness=.08))
def m_thin(name,ior,haze=0.,tint=(1,1,1)):
    """render script"""
    t=NT(name); g=t.N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.018; tr=t.N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(*tint,1)
    n=t.bump(t.noise(t.co(),60,2,.5,.4),.0005); t.L.new(n,g.inputs['Normal']); ge=t.N.new('ShaderNodeNewGeometry'); dt=t.N.new('ShaderNodeVectorMath'); dt.operation='DOT_PRODUCT'; t.L.new(n,dt.inputs[0]); t.L.new(ge.outputs['Incoming'],dt.inputs[1]); f0=((ior-1)/(ior+1))**2; f=t.M('ADD',f0,t.M('MULTIPLY',1-f0,t.M('POWER',t.M('SUBTRACT',1.,t.M('ABSOLUTE',dt.outputs['Value'])),5.)),clamp=True); base=tr.outputs[0]
    if haze:
        d=t.N.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=(.42,.50,.56,1); m=t.N.new('ShaderNodeMixShader'); t.put(m.inputs[0],t.M('MULTIPLY',t.rng(t.noise(t.co(),45,4,.6,.8),.3,.75),haze)); t.L.new(base,m.inputs[1]); t.L.new(d.outputs[0],m.inputs[2]); base=m.outputs[0]
    m=t.N.new('ShaderNodeMixShader'); t.L.new(f,m.inputs[0]); t.L.new(base,m.inputs[1]); t.L.new(g.outputs[0],m.inputs[2]); return t.end(m.outputs[0])
def m_clear(name,ior,rough=0.,tint=(1,1,1),bump=0):
    t=NT(name); p=t.pbr(Base_Color=tint,Transmission_Weight=1.,IOR=ior,Roughness=rough,Normal=t.bump(t.noise(t.co(),220,3),bump) if bump else None); tr=t.N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(*[.92*q for q in tint],1)
    l=t.N.new('ShaderNodeLightPath'); m=t.N.new('ShaderNodeMixShader'); t.L.new(l.outputs['Is Shadow Ray'],m.inputs[0]); t.L.new(p,m.inputs[1]); t.L.new(tr.outputs[0],m.inputs[2]); return t.end(m.outputs[0])
def m_steel():
    t=NT('SF_BLUED_LOOK'); o=t.co(); s=t.noise(t.co((12,900,900)),1,4,.6); w=t.noise(o,90,4,.6,.8); e=t.attr('edge'); f=t.noise(o,1800,2)
    c=t.mix(t.rng(w,.35,.7),(.022,.030,.050),(.045,.050,.066)); worn=t.M('MULTIPLY',e,t.rng(w,.25,.55)); c=t.mix(worn,c,(.34,.33,.32)); c=t.mix(t.M('MULTIPLY',t.rng(w,.60,.74),.6),c,(.055,.030,.020))
    film,cn=wetcoat(t,o,.45); n=t.bump(s,.00005); n=t.bump(f,.00001,n)
    return t.end(t.pbr(Base_Color=c,Metallic=1.,Roughness=t.M('ADD',.20,t.M('MULTIPLY',s,.16)),Normal=n,Coat_Weight=t.M('ADD',.3,t.M('MULTIPLY',film,.7)),Coat_Roughness=.03,Coat_IOR=1.36,Coat_Normal=cn))
def m_memb():
    t=NT('SF_MEMBRANE_LOOK'); o=t.co(); f=t.noise(t.co((60,300,300)),5,4,.6); c=t.mix(f,(.62,.52,.49),(.80,.76,.73)); n=t.bump(f,.0003); p=t.pbr(Base_Color=c,Roughness=.25,Normal=n,Coat_Weight=1.,Coat_Roughness=.05); tl=t.N.new('ShaderNodeBsdfTranslucent'); t.L.new(c,tl.inputs[0]); tr=t.N.new('ShaderNodeBsdfTransparent')
    a=t.N.new('ShaderNodeMixShader'); a.inputs[0].default_value=.4; t.L.new(p,a.inputs[1]); t.L.new(tl.outputs[0],a.inputs[2]); m=t.N.new('ShaderNodeMixShader'); t.put(m.inputs[0],t.rng(f,.3,.7,.15,.60)); t.L.new(a.outputs[0],m.inputs[1]); t.L.new(tr.outputs[0],m.inputs[2]); return t.end(m.outputs[0])
def m_dark(): t=NT('SF_DARK_LOOK'); return t.end(t.pbr(Base_Color=(.006,.0045,.0045),Roughness=.5))
def m_scale():
    t=NT('SF_SCALE_LOOK'); o=t.co(uv='UV'); n=t.N.new('ShaderNodeTexWave'); n.wave_type='RINGS'; n.rings_direction='SPHERICAL'; mp=t.N.new('ShaderNodeMapping'); mp.inputs['Location'].default_value=(-.5,-.25,0); t.L.new(o,mp.inputs[0]); t.L.new(mp.outputs[0],n.inputs[0]); n.inputs['Scale'].default_value=9
    p=t.pbr(Base_Color=(.62,.63,.60),Metallic=.55,Roughness=.22,Normal=t.bump(n.outputs[1],.00006),Coat_Weight=1.,Coat_Roughness=.04,Thin_Film_Thickness=420.,Thin_Film_IOR=1.45); tr=t.N.new('ShaderNodeBsdfTransparent'); m=t.N.new('ShaderNodeMixShader'); m.inputs[0].default_value=.35; t.L.new(p,m.inputs[1]); t.L.new(tr.outputs[0],m.inputs[2]); return t.end(m.outputs[0])
def m_tag():
    t=NT('SF_TAG_LOOK'); u=t.co(uv='UV'); o=t.co(); c=t.img('tag_col.jpg',u); f=t.noise(o,900,4,.6); wet=t.sep(t.img('tag_dat.jpg',u,True)); n=t.bump(f,.00012); n=t.bump(wet[0],.0006,n)
    d=t.pbr(Base_Color=c,Roughness=t.M('SUBTRACT',.78,t.M('MULTIPLY',wet[1],.5)),Normal=n,Coat_Weight=t.M('MULTIPLY',wet[1],.5),Coat_Roughness=.12); tl=t.N.new('ShaderNodeBsdfTranslucent'); t.L.new(c,tl.inputs[0]); m=t.N.new('ShaderNodeMixShader'); m.inputs[0].default_value=.22; t.L.new(d,m.inputs[1]); t.L.new(tl.outputs[0],m.inputs[2]); return t.end(m.outputs[0])
def m_wire(): t=NT('SF_WIRE_LOOK'); w=t.noise(t.co(),300,3); return t.end(t.pbr(Base_Color=t.mix(t.rng(w,.45,.7),(.40,.39,.37),(.16,.085,.045)),Metallic=.9,Roughness=t.M('ADD',.25,t.M('MULTIPLY',w,.3))))

def stations():
    a=np.linspace(-1.14,1.85,6000); d=np.full_like(a,.0070);
    for x0,x1,s in((-.02,.24,.0021),(-.22,.42,.0034),(.79,.90,.0022),(-.95,-.875,.0014),(-.56,.56,.0038)): d=np.minimum(d,s+(.0066-s)*(1-ss(x0-.03,x0,a)*(1-ss(x1,x1+.03,a))))
    d=d+.006*ss(1.1,1.4,a)*(1-ss(1.78,1.84,a)); c=np.r_[0,np.cumsum(.5*(1/d[1:]+1/d[:-1])*np.diff(a))]; n=int(c[-1]); return np.interp(np.linspace(0,c[-1],n),c,a)
XOP=.555
def body_grid(show):
    xs=stations(); i=np.searchsorted(xs,XOP); fl=[(XOP+.0012,.0052),(XOP,.0042),(XOP+.0004,.0022),(XOP+.008,-.002),(XOP+.016,-.008),(XOP+.010,-.013),(XOP-.004,-.011),(XOP-.013,-.005)]; keep=(xs<XOP-.02)|(xs>XOP+.004)
    xl=xs[keep]; j=np.searchsorted(xl,XOP); X=np.r_[xl[:j],[p[0] for p in fl][::-1],xl[j:]]; Dr=np.r_[np.zeros(j),[p[1] for p in fl][::-1],.0052*np.exp(-((xl[j:]-XOP)/.03))]
    m=205; t=np.linspace(0,1,m); f=t-.62*np.sin(2*pi*t)/(2*pi); X=X[:,None]*np.ones((1,m)); th=2*pi*f[None]*np.ones_like(X)
    sh=.085*(np.cos(th)**2)*np.exp(-((X-XOP)/.15)**2)+.016*np.sin(3*th)*np.exp(-((X-XOP)/.12)**2); base=X.copy(); X=X+sh
    win=ss(.30,.62,np.minimum(th,2*pi-th))*(1-ss(2.05,2.5,np.minimum(th,2*pi-th)))

    flat=np.interp(np.arange(len(base)),[0,j-1,j+len(fl),len(base)-1],[0,1,2,3]); k0,k1=j-1,j+len(fl); lin=np.linspace(0,1,k1-k0+1)[:,None]; X[k0:k1+1]=win[k0:k1+1]*X[k0:k1+1]+(1-win[k0:k1+1])*(X[k0]*(1-lin)+X[k1]*lin)
    w=col(3,X); th=th+(bc(X)/np.maximum(w,.03))*cutwin(X)
    return X,th,Dr[:,None]*win
def body(root,mats,show):
    X,th,Dr=body_grid(show); a,b=surf0(X,th); P=np.stack([X,a,b],-1); n=nrm(P)
    if (n[len(X)//2,51]*np.array([0,0,1])).sum()<0: n=-n
    d=disp(X,th,b)+Dr; P=P+n*d[...,None]

    t=np.linspace(0,1,X.shape[1]); s=np.where(t<.5,1,-1)[None]; up=s>0; gi=gapi(X,show); go=np.where(up,gapo(X)*np.clip(1.15+.75*rnd1(X,71,19)+.30*rnd1(X,72,130),.25,3),gapo(X)*np.clip(1.75+.85*rnd1(X,73,15)+.35*rnd1(X,74,110),.3,4)); H=go+gi; c0=bc(X); dist=np.abs(b-c0); near=np.minimum(np.abs(th-(bc(X)/np.maximum(col(3,X),.03))*cutwin(X)),2*pi-np.abs(th))<1.2
    k=np.exp(-dist/.030)*near; b2=P[...,2]+s*H*k; lip=.0016*np.exp(-((dist-.007)/.007)**2)*cutwin(X)*near-.0012*np.exp(-(dist/.0025)**2)*cutwin(X)*near; lum=np.where(up,.0013*rnd1(X,81,46)+.0008*rnd1(X,82,150),.0009*rnd1(X,83,40)+.0006*rnd1(X,84,170)); pk=.0007*np.sin(X*520+6*rnd1(X,85,20))*np.clip(rnd1(X,86,16),0,1)
    lip=lip+(lum*np.exp(-(dist/.016)**2)+pk*np.exp(-((dist-.008)/.008)**2))*cutwin(X)*near; P[...,2]=b2; P[...,1]-=lip
    Q=W(P[...,0],P[...,1],P[...,2]); V=(X+1.15)/3.05; uv=np.stack([V,th/(2*pi)],-1)
    thw=np.where(np.broadcast_to(t[None],th.shape)>.5,th-2*pi,th); hv=np.stack([(X+.30)/.85,(b/ .34)+.5],-1); far=np.abs(thw)>1.25; hv[far]=(-1,-1)
    F=gridF(*X.shape); o=mesh('SF_BODY',Q,F,[mats['skin']],uv,uv2=hv,root=root)

    sel=np.where((X[:,0]>-.556)&(X[:,0]<.556))[0]; dep=np.r_[0,.0006,.0014,.0024,.0034,.0046,.006,.0075,.009,.011,.014,.018,.023,.028,.031,.034,.036]; nd=len(dep); Vs=[];Us=[];Fs=[]
    for side,jj in((1,0),(-1,X.shape[1]-1)):
        E=P[sel,jj]; x=E[:,0]; g0=go[sel,jj]; g1=gi[sel,0]; hh=[]
        amp=.0012*rnd1(x,21 if side>0 else 34,61)
        for d in dep:
            q=ss(0,.0085,d); h=g1+g0*(1-q)+(.0009*math.sin(min(d/.0085,1)*pi))*0-.0 ; h=h+amp*math.exp(-((d-.005)/.004)**2)*np.minimum(g0/.004,1); h=h+max(0,d-.028)*3.0; h=np.maximum(h,.0001); blend=min(d/.0006,1)
            bb=(E[:,2])*(1-blend)+(bc(x)+side*h)*blend if d<.0006 else bc(x)+side*np.minimum(h,np.abs(E[:,2]-bc(x))+(.0005 if d<.028 else 1)); hh.append(np.stack([x,E[:,1]+d,bb],-1))
        G=np.stack(hh,1); G=W(G[...,0],G[...,1],G[...,2]); Fs.append(gridF(len(sel),nd,off=len(sel)*nd*len(Vs),flip=side>0)); Vs.append(G.reshape(-1,3)); Us.append(np.stack([np.repeat(((x+.56)/1.12)[:,None],nd,1),(0 if side>0 else .5)+.5*np.repeat((dep/.037)[None],len(sel),0)],-1).reshape(-1,2))
    mesh('SF_CUT',np.concatenate(Vs),np.concatenate(Fs),[mats['meat']],np.concatenate(Us),root=root)

    Vs=[];Us=[];Fs=[]; nq=7
    for side,jj,sd in((1,0,51),(-1,X.shape[1]-1,77)):
        E=P[sel,jj]; x=np.linspace(-.50,.50,1500); ea=np.interp(x,E[:,0],E[:,1]); eb=np.interp(x,E[:,0],E[:,2]); w=np.clip(.0016+.0030*rnd1(x,sd,38)+.0012*rnd1(x,sd+1,210)+.0005*rnd1(x,sd+2,900),.0002,.0075)*cutwin(x)*(1 if side>0 else .7); q=np.linspace(0,1,nq)[None]; ww=w[:,None]
        a=ea[:,None]+.0014*(1-q)-ww*.42*np.sin(q*2.2)*(.7+.5*rnd1(x,sd+5,120)[:,None])+.0012*q*q; bb=eb[:,None]-side*(ww*q*.95); Vs.append(W(x[:,None],a,bb).reshape(-1,3)); Us.append(np.stack([x[:,None]*np.ones_like(q),q*np.ones_like(ww)],-1).reshape(-1,2)); Fs.append(gridF(1500,nq,off=1500*nq*len(Fs)))
    mesh('SF_MEMBRANE',np.concatenate(Vs),np.concatenate(Fs),[mats['memb']],np.concatenate(Us),root=root)
    return Q,nrm(Q),X,th,b
def fin(name,L,Tr,root,mats,mode='plane',th0=.007,rays=22,span=160,chord=22,seed=1,curl=0.,jag=.0048,surf=None):
    s=np.linspace(0,1,span); L=np.array(L,float); Tr=np.array(Tr,float); p=lambda A,k:pchip(np.linspace(0,1,len(A)),A[:,k],s); l=np.stack([p(L,0),p(L,1)],-1); t=np.stack([p(Tr,0),p(Tr,1)],-1); r=np.random.RandomState(seed)
    kk=(1-.75*s)*rays; fr=kk%1; ident=np.floor(kk).astype(int)+2; tear=np.where(r.rand(rays+6)<.22,r.uniform(1.6,4.2,rays+6),r.uniform(.35,.9,rays+6))[ident]; saw=jag*tear*(1-np.abs(2*fr-1)**np.where(tear>1.5,.8,2.5))*ss(.04,.2,s); cut=np.abs(rnd1(s,seed,17))*jag*.5*ss(.05,.3,s); c=np.linspace(0,1,chord); ln=np.linalg.norm(t-l,axis=1); q=1-np.clip((cut+saw)/np.maximum(ln,.01),0,.45); c2=c[None]*q[:,None]
    G=l[:,None]*(1-c2[...,None])+t[:,None]*c2[...,None]; h=th0*(1-.78*s[:,None])*np.clip(np.minimum((c/.10)**.5,1),0,1)*(1-.86*c)**.8*np.minimum(1,((1-s[:,None])/.02+.05))
    ray=.00055*np.cos(c*rays*2*pi)*ss(.02,.15,c)*(1-.5*s[:,None]); wav=(ln/ln.max())[:,None]*(curl*(s[:,None]**2)*(c-.3)+.004*np.sin(c*7+s[:,None]*5+seed))*s[:,None]**.5
    out=[]
    for sg in(1,-1):
        bb=wav+sg*(h+ray*(h>.0006)+.0003)
        if surf is None: V=W(G[...,0],G[...,1],bb)
        else: V=surf(G[...,0],G[...,1],bb,s[:,None]*np.ones_like(c2))
        out.append(V)
    n=span*chord; F=[gridF(span,chord),gridF(span,chord,off=n,flip=True)]
    for a0 in(np.arange(span)*chord,np.arange(span)*chord+chord-1,(span-1)*chord+np.arange(chord)): F.append(np.stack([a0[:-1],a0[1:],a0[1:]+n,a0[:-1]+n],-1))
    uv=np.stack([s[:,None]*np.ones_like(c2),c[None]*np.ones_like(c2)],-1); uv=np.concatenate([uv.reshape(-1,2)]*2); ed=np.maximum(c[None]*np.ones_like(c2),s[:,None]*np.ones_like(c2)*.97); return mesh(name,np.concatenate([o.reshape(-1,3) for o in out]),np.concatenate(F),[mats['fin']],uv,attr={'edge':np.concatenate([ed.ravel()]*2),'rays':np.full(2*n,rays*pi)},root=root)
def sweep(name,pts,r,mat,root,k=8,attr=None):
    P=np.asarray(pts,float); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]+1e-12; u=np.array([.3,.5,.8]); V=[]
    for p,t in zip(P,T): u=u-t*(u@t); u/=np.linalg.norm(u); v=np.cross(t,u); an=np.arange(k)*2*pi/k; V.append(p+r*(np.cos(an)[:,None]*u+np.sin(an)[:,None]*v))
    return mesh(name,np.concatenate(V),gridF(len(P),k,True),[mat],root=root)
def spline(C,n):
    C=np.asarray(C,float); t=np.linspace(0,1,len(C)); s=np.linspace(0,1,n); return np.stack([pchip(t,C[:,i],s) for i in range(3)],-1)
def jaw(root,mats):
    x=np.linspace(.70,1.075,72)[:,None]*np.ones((1,50)); th=np.linspace(0,2*pi,50)[None]*np.ones((72,1)); xs=[.70,.76,.84,.93,1.02,1.06,1.075]
    top=pchip(xs,[-.055,-.052,-.042,-.027,-.019,-.018,-.0195],x); bot=pchip(xs,[-.128,-.108,-.080,-.052,-.029,-.023,-.0205],x); w=pchip(xs,[.074,.080,.066,.043,.019,.009,.001],x)
    c=np.cos(th); m=(top+bot)/2+.004; a=np.where(c>0,m-(m-bot)*c,m-(top-m)*np.abs(c)**.5); b=w*np.sign(np.sin(th))*np.abs(np.sin(th))**.9; Q=W(x,a,b); return mesh('SF_JAW',Q,gridF(72,50),[mats['skin']],np.stack([(x+1.15)/3.05,th/(2*pi)],-1),uv2=np.full((72*50,2),-1.),root=root)
def eye(root,mats,Q,N,X,th):
    i,j=np.unravel_index(np.argmin((X-EYE[0])**2+((th-EYE[1])*.07)**2),X.shape); c=Q[i,j]; n=N[i,j]; n=n if n[2]>0 else -n; n=n/np.linalg.norm(n); u=np.cross([0,1,0],n); u/=np.linalg.norm(u); v=np.cross(n,u)
    for nm,R,rim,dz,mt in(('SF_EYE',.0355,.0345,-.0215,'eye'),('SF_CORNEA',.036,.0350,-.0155,'cornea')):
        k=26; m=72; q=np.linspace(0,1,k)[:,None]; an=np.linspace(0,2*pi,m,endpoint=False)[None]; r=q*rim; h=(np.sqrt(np.maximum(R**2-r**2,0))*.62 if nm=='SF_CORNEA' else np.sqrt(np.maximum(R**2-r**2,0))*.50*ss(-.2,.55,q)+.002)
        h=h-(.0022*np.exp(-(((r*np.cos(an)-.007)/.010)**2+((r*np.sin(an)+.006)/.007)**2)) if nm=='SF_CORNEA' else 0); P=c+(r*np.cos(an))[...,None]*u+(r*np.sin(an))[...,None]*v+((h+dz+.0135)*np.ones_like(an*r))[...,None]*n-n*.0055
        mesh(nm,P,gridF(k,m,True),[mats[mt]],attr={'r':q*np.ones_like(an)},root=root)
def vn2(x,y): return .5+.25*(math.sin(x*1.7+y*2.3)+math.sin(x*2.9-y*1.1+2)+.6*math.sin(x*6.1+y*5.3))
def cap(k=4,m=9):
    q=np.linspace(0,1,k)[:,None]*pi/2; an=np.linspace(0,2*pi,m,endpoint=False)[None]; return np.stack([np.sin(q)*np.cos(an),np.sin(q)*np.sin(an),np.cos(q)*np.ones_like(an)],-1).reshape(-1,3),gridF(k,m,True)
def trickle(root,mats,Q,N,X):
    m=X.shape[1]; Vs=[];Fs=[]; r=np.random.RandomState(12)
    for x0,w0,n0 in((.172,.0021,62),(-.062,.0013,44),(-.205,.0009,20)):
        k=150; u=np.linspace(0,1,k); jf=m-1.6-u*n0; x=x0+.006*np.sin(u*5+x0*40)+.0022*np.sin(u*17+x0*9)-.010*u*u; L=[]
        for a,j in zip(x,jf):
            j0=int(j); f=j-j0; q=[]
            for jj in(j0,min(j0+1,m-1)): i=np.searchsorted(X[:,jj],a); i=min(max(i,1),len(X)-1); g=(a-X[i-1,jj])/(X[i,jj]-X[i-1,jj]+1e-12); q.append((Q[i-1,jj]*(1-g)+Q[i,jj]*g,N[i-1,jj]*(1-g)+N[i,jj]*g))
            L.append((q[0][0]*(1-f)+q[1][0]*f,q[0][1]*(1-f)+q[1][1]*f))
        p=np.array([a for a,_ in L]); n=np.array([b for _,b in L]); n/=np.linalg.norm(n,axis=1)[:,None]; w=w0*(1+.35*np.sin(u*23+x0)+.25*np.sin(u*51))*ss(0,.03,u)*(1-.35*u)+w0*1.1*np.exp(-((u-.965)/.022)**2); w*=np.sqrt(np.clip((1-u)/.02,0,1)); t=np.gradient(p,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; sd=np.cross(n,t); c=np.linspace(-1,1,9)
        G=p[:,None]+sd[:,None]*(w[:,None]*c[None])[...,None]+n[:,None]*((w[:,None]*.42*np.sqrt(1-c[None]**2))-.0001)[...,None]; Fs.append(gridF(k,9,off=len(Vs)*k*9)); Vs.append(G.reshape(-1,3))
    mesh('SF_TRICKLE',np.concatenate(Vs),np.concatenate(Fs),[mats['trick']],root=root)
def drops(root,mats,Q,N,X,th,b,n=2200):
    r=np.random.RandomState(5); caps=(cap(4,11),cap(3,8)); used=[]; Vs=[];Fs=[]; nv=0; I,J=X.shape; up=N[...,2].mean()>0; cnt=0
    wx=np.where((X[:,0]>-1.)&(X[:,0]<.95))[0]; cl=[(r.choice(wx),r.randint(4,130),r.uniform(6,26)) for _ in range(34)]
    for _ in range(n*4):
        if cnt>=n: break
        fine_=cnt>=380
        if fine_:
            i=int(np.searchsorted(X[:,0],np.clip(r.normal(.06,.20),-.45,.50))); j=int(r.uniform(-46,84));
            if 0<=i<I and vn2(X[i,j%J]*31,j*.16)<.50: continue
        else:
            c=cl[r.randint(len(cl))]; i=int(c[0]+r.normal()*c[2]); j=int(c[1]+r.normal()*c[2]*.8)
            if r.rand()<.35: i=r.choice(wx); j=r.randint(3,130)
        if not(0<=i<I and (2<j<137 or -47<j<-2)): continue
        j=j%J
        if abs(X[i,j]-.555-.08*math.cos(th[i,j])**2)<.05 or (abs(X[i,j]-.292)<.066 and .4<th[i,j]<1.02): continue
        if math.hypot(X[i,j]-EYE[0],(th[i,j]-EYE[1])*.07)<.05: continue
        p=Q[i,j]; nn=N[i,j]; V,F=caps[int(fine_)]
        if nn[2]<-.75: continue
        s=min(.0008+r.gamma(1.5,.00055),.0036) if not fine_ else min(.00035+r.gamma(1.5,.00028),.0018); u=np.cross([0,1.,.1],nn); u/=np.linalg.norm(u); v=np.cross(nn,u); g=1+min(s*90,.5)*(1-abs(nn[2])); vv=V*np.array([s*r.uniform(.85,1.15),s*g,s*r.uniform(.38,.55)]); an=V[:,0]*0; vv[:,0]*=1+.12*np.sin(V[:,1]*3+r.rand()*6)
        if used and min((p[0]-q0)**2+(p[1]-q1)**2+(p[2]-q2)**2-((s+s2)*1.5)**2 for q0,q1,q2,s2 in used)<0: continue
        used.append((*p,s)); Vs.append(p+vv[:,0:1]*u+vv[:,1:2]*v+(vv[:,2:3]-.00008)*nn); Fs.append(F+nv); nv+=len(V); cnt+=1
    mesh('SF_DROPS',np.concatenate(Vs),np.concatenate(Fs),[mats['drop']],root=root)
def tube(root,mats,show):
    ro,ri,LL=.0105,.0092,.21; a=np.arange(64)*2*pi/64; prof=[(-LL,ro),(-.06,ro),(-.004,ro),(-.0009,ro),(-.0003,ro-.0002),(0,ro-.0005),(0,ri+.0004),(-.0003,ri),(-.012,ri),(-.05,ri),(-.09,ri),(-.09,.0001)]
    V=np.array([[(x,r*math.cos(q),r*math.sin(q)) for q in a] for x,r in prof]); ed=np.array([0,0,.0,.25,1,1,1,.6,0,0,0,0])[:,None]*np.ones((1,64)); F=gridF(len(prof),64,True,flip=True); mi=(np.repeat(np.arange(len(prof)-1),64)>=8).astype(int)
    o=mesh('SF_TUBE',V,F,[mats['steel'],mats['dark']],attr={'edge':ed},root=root,mi=mi)
    r=float(rho(.15)); p=W(.154,float(col(2,.154))+.0098,0.); q=W(.05,float(col(2,.05))+.0128,0.); import mathutils; d=mathutils.Vector(p-q).normalized(); y=mathutils.Vector((0,math.cos(r),-math.sin(r))); z=d.cross(y).normalized(); y=z.cross(d); M=mathutils.Matrix((d,y,z)).transposed().to_4x4(); M.translation=mathutils.Vector(p)+y*(1-show)*.040-d*(1-show)*.05; o.matrix_local=M

    k=9; q=np.linspace(0,1,k)[:,None]; an=np.linspace(0,2*pi,28,endpoint=False)[None]; rr=q*.0043*(1+.05*np.cos(3*an)+.015*np.cos(7*an)); sx=rr*np.cos(an)*1.12; sz=rr*np.sin(an); t0=sz/ro+.62; lift=.00035+.0013*np.clip(sx/.0043,0,1)**2
    P=np.stack([sx-.021,-(ro+lift)*np.cos(t0),(ro+lift)*np.sin(t0)],-1); s=mesh('SF_SCALE',P,gridF(k,28,True),[mats['scale']],np.stack([sx/.01+.5,sz/.01+.5],-1),root=o); so=s.modifiers.new('t','SOLIDIFY'); so.thickness=.00018
    return o
def at(Q,N,X,th,x,t):
    i,j=np.unravel_index(np.argmin((X-x)**2+((th-t)*.13)**2),X.shape); return Q[i,j],N[i,j]
def tag(root,mats,Q,N,X,th):
    p,_=at(Q,N,X,th,.292,.70); n=np.mean([at(Q,N,X,th,.292+dx,.70+dt)[1] for dx in(-.05,0,.05) for dt in(-.2,0,.2)],0); n/=np.linalg.norm(n); u=np.array([1.,0,0]); u-=n*(u@n); u/=np.linalg.norm(u); v=np.cross(n,u); an=math.radians(-9); U=u*math.cos(an)+v*math.sin(an); V=-u*math.sin(an)+v*math.cos(an)
    w,h=.112,.058; nx,ny=57,31; s=np.linspace(-1,1,nx)[:,None]*np.ones((1,ny)); q=np.linspace(-1,1,ny)[None]*np.ones((nx,1)); cx=np.where(np.abs(q)>.55,(np.abs(q)-.55)*.24*ss(.6,1,s),0); sx=s*w/2; sx=np.where(s>.6,sx-cx*w/2,sx); R=[]
    G=p+sx[...,None]*U+(q*h/2)[...,None]*V

    sel=(np.abs(X-.292)<.10)&(np.abs(th-.70)<.8); B=Q[sel]; bh=(B-p)@n; bu=(B-p)@U; bv=(B-p)@V; A=np.stack([np.ones_like(bu),bu,bv,bu*bu,bu*bv,bv*bv],-1); cf=np.linalg.lstsq(A,bh,rcond=None)[0]
    def clear(gu,gv):
        o=np.zeros_like(gu)
        for i in range(gu.shape[0]):
            d2=(bu[None]-gu[i][:,None])**2+(bv[None]-gv[i][:,None])**2; k=np.argsort(d2,1)[:,:6]; o[i]=bh[k].max(1)
        return o
    gu,gv=sx,q*h/2; hh=cf[0]+cf[1]*gu+cf[2]*gv+cf[3]*gu**2+cf[4]*gu*gv+cf[5]*gv**2; hh=hh+.0022+.0110*ss(.2,1,-s)*ss(-.6,1,-q)**1.5+.0018*np.sin(s*4+q*2)+.004*ss(.5,1,s)+.0060*ss(.1,1,q); hh=np.maximum(hh,.0012+clear(sx,q*h/2)); G=G+hh[...,None]*n
    o=mesh('SF_TAG',G,gridF(nx,ny),[mats['tag']],np.stack([s*.5+.5,q*.5+.5],-1),root=root); so=o.modifiers.new('t','SOLIDIFY'); so.thickness=.00035
    e=G[int(nx*.945),ny//2]; g,gn=at(Q,N,X,th,.60,.78); pts=[]
    C=[e-n*.0015,e-n*.001+U*.004,e+n*.004+U*.007,e+n*.006+U*.016+V*.004,at(Q,N,X,th,.42,.80)[0]+n*.006,at(Q,N,X,th,.49,.74)[0]+n*.009,at(Q,N,X,th,.55,.78)[0]+gn*.009,g+gn*.009,g+gn*.004+np.array([.006,0,0]),g-gn*.006]; m=spline(C,220); l=np.linspace(0,1,220)[:,None]; ph=l*pi*46; tw=.0011*ss(.12,.2,l)*(1-ss(.78,.9,l))
    for k,sg in((0,1),(1,-1)): sweep('SF_WIRE'+('' if k==0 else '2'),m+tw*sg*(np.cos(ph)*V+np.sin(ph)*n)+(1-ss(0,.12,l))*sg*V*.0022*np.sin(np.clip(l/.12,0,1)*pi),.00055,mats['wire'],root)
    t=np.linspace(0,2*pi,30);
    for dz in(.0004,-.0008): sweep('SF_EYELET',e+n*dz+.0034*(np.cos(t)[:,None]*U+np.sin(t)[:,None]*V),.0008,mats['wire'],root)
def film(root,mats):
    r=np.random.RandomState(9); xs=np.arange(-1.35,1.25,.0115); ys=np.arange(-.46,.44,.0115); X,Y=np.meshgrid(xs,ys,indexing='ij'); f=np.zeros_like(X)
    for k in range(26): fr=2.2*1.28**(k/2.2); a=r.rand()*6.28; f+=np.sin(fr*(X*math.cos(a)+Y*math.sin(a))*2+r.rand()*6.28)/fr**.8
    f/=f.std(); body=1.7*np.exp(-((Y+.12)/.20)**2)*np.exp(-(X/1.1)**4); g=f*.55+body-.75; h=.0013*np.sqrt(np.clip(g/.35,0,1)*(2-np.clip(g/.35,0,1))); idx=np.full(X.shape,-1); F=gridF(*X.shape); ok=(g.ravel()[F]>-.02).any(1); F=F[ok]; u,inv=np.unique(F,return_inverse=True); V=np.stack([X,Y,h+.0002],-1).reshape(-1,3)[u]
    mesh('SF_FILM',V,inv.reshape(-1,4),[mats['film']],root=root)
    import bmesh; Vv=[]
    for k in range(7):
        bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1); v=np.array([p.co for p in bm.verts]); F0=np.array([[q.index for q in f.verts] for f in bm.faces]); bm.free()
        for _ in range(9): d=r.normal(size=3); d/=np.linalg.norm(d); o=v@d; c=r.uniform(.42,.8); v=v-np.maximum(o-c,0)[:,None]*d
        Vv.append(v*np.array([1,r.uniform(.6,1),r.uniform(.45,.8)]))
    A=[[],[]];B=[[],[]]; c=[0,0]; cl=[(r.uniform(-.9,1.0),r.uniform(-.40,-.20)) for _ in range(13)]
    for k in range(230):
        q=cl[r.randint(13)]; x=q[0]+r.normal()*.06; y=q[1]+r.normal()*.035; s=min(.0022+r.gamma(1.5,.0026),.015); a=r.rand()*6.28; v=Vv[r.randint(7)]*s; v=np.stack([v[:,0]*math.cos(a)-v[:,1]*math.sin(a),v[:,0]*math.sin(a)+v[:,1]*math.cos(a),v[:,2]],-1); v[:,2]-=v[:,2].min()+.0002; m=int(k%23==0)
        if y>-.17: continue
        A[m].append(v+np.array([x,y,0])); B[m].append(F0+c[m]*len(v)); c[m]+=1
    for m,nm in((0,'SF_ICE'),(1,'SF_ICE_PINK')): mesh(nm,np.concatenate(A[m]),np.concatenate(B[m]),[mats['ice' if m==0 else 'icep']],smooth=False,root=root)
def make(loc=(0,0,0),rot=(0,0,0),show=1.0,film=True,name='SWORDFISH',**kw):
    if isinstance(rot,(int,float)): rot=(0,0,rot)
    root=bpy.data.objects.new(name,None); bpy.context.scene.collection.objects.link(root); root.empty_display_size=.2
    M=dict(skin=m_skin(),meat=m_meat(),memb=m_memb(),fin=m_fin(),eye=m_eye(),cornea=m_thin('SF_CORNEA_LOOK',1.376,.10),drop=m_clear('SF_DROP_LOOK',1.333),trick=m_clear('SF_TRICKLE_LOOK',1.335,0.,(.97,.875,.855)),film=m_thin('SF_FILM_LOOK',1.333,0,(.985,.975,.97)),ice=m_clear('SF_ICE_LOOK',1.31,.09,(.95,.98,1),.0007),icep=m_clear('SF_ICE_P_LOOK',1.31,.12,(.96,.80,.78),.0007),steel=m_steel(),dark=m_dark(),scale=m_scale(),tag=m_tag(),wire=m_wire())
    Q,N,X,th,b=body(root,M,show)
    if N[len(X)//2,51,2]<0: N=-N
    jaw(root,M); eye(root,M,Q,N,X,th); tube(root,M,show)
    f=globals()['fin']
    f('SF_FIN_DORSAL',[(.60,.155),(.505,.29),(.405,.41),(.29,.50),(.17,.545)],[(.35,.185),(.385,.25),(.345,.345),(.268,.445),(.168,.543)],root,M,th0=.0095,rays=30,seed=2,curl=-.02)
    f('SF_FIN_TAIL_UP',[(-1.03,.022),(-1.11,.095),(-1.225,.215),(-1.325,.32),(-1.41,.385)],[(-1.165,-.012),(-1.185,.085),(-1.262,.205),(-1.352,.315),(-1.412,.384)],root,M,th0=.012,rays=20,seed=3,curl=.03)
    f('SF_FIN_TAIL_LO',[(-1.03,-.022),(-1.11,-.095),(-1.22,-.21),(-1.315,-.31),(-1.39,-.37)],[(-1.165,.012),(-1.182,-.085),(-1.257,-.20),(-1.34,-.305),(-1.392,-.369)],root,M,th0=.012,rays=20,seed=4,curl=.05)
    f('SF_FIN_ANAL',[(-.575,-.118),(-.665,-.20),(-.76,-.262),(-.85,-.288)],[(-.735,-.085),(-.752,-.155),(-.795,-.222),(-.851,-.287)],root,M,th0=.007,rays=16,seed=5,curl=.05)
    f('SF_FIN_DORSAL2',[(-.885,.055),(-.925,.088),(-.975,.105)],[(-.955,.042),(-.955,.07),(-.976,.104)],root,M,th0=.0045,rays=6,seed=6,span=90,chord=14,jag=.003); f('SF_FIN_ANAL2',[(-.865,-.058),(-.905,-.092),(-.955,-.11)],[(-.94,-.045),(-.938,-.072),(-.956,-.109)],root,M,th0=.0045,rays=6,seed=7,span=90,chord=14,jag=.003)
    def onbody(x,t,h,s):
        a,bb=surf0(x,t); P=np.stack([x,a,bb],-1); n=nrm(P); n=np.where((n[...,2:]<0),-n,n); P=P+n*(h+.006+disp(x,t,bb)+.016*ss(.45,1,s))[...,None]; return W(P[...,0],P[...,1],P[...,2])
    f('SF_FIN_PECT',[(.535,1.18),(.44,1.52),(.32,1.75),(.20,1.90),(.10,1.97)],[(.47,.98),(.385,1.24),(.29,1.50),(.19,1.76),(.101,1.965)],root,M,th0=.0055,rays=18,seed=8,curl=.0,surf=onbody)
    f('SF_FIN_PECT_LO',[(.53,-.10),(.47,-.20),(.38,-.265),(.28,-.305),(.18,-.325)],[(.44,-.10),(.39,-.18),(.325,-.232),(.25,-.282),(.181,-.324)],root,M,th0=.0055,rays=18,seed=9,surf=lambda x,y,h,s:np.stack([x,y,.014+h+.010*np.sin(s*3)],-1))
    tag(root,M,Q,N,X,th); drops(root,M,Q,N,X,th,b); trickle(root,M,Q,N,X)
    if film: globals()['film'](root,M)
    i=np.argmin(np.abs(X[:,0]-.06)); j=np.argmin(np.where(th[i]<2,np.abs(b[i]),9)); root['ridge']=[float(v) for v in Q[i,j]]
    root.location=loc; root.rotation_euler=rot; return root
