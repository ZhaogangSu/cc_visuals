"""render script"""
import bpy,math,os
try: from hearse_spec import *
except ImportError:
    import sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from hearse_spec import *

CTRL='HEARSE_ctrl'
KNOBS={'salt':0.,'wet':0.,'dust':.3,'wear':.5,'frost':.07,'tint':.20}

HANDLES=((.43,.93),(-.51,.93))

class S:
    def __init__(s,g,o): s.g=g;s.o=o
    def _m(s,op,b=None,c=None,clamp=False): return s.g.math(op,s,b,c,clamp)
    def __add__(s,b): return s._m('ADD',b)
    __radd__=__add__
    def __sub__(s,b): return s._m('SUBTRACT',b)
    def __rsub__(s,b): return s.g.math('SUBTRACT',b,s)
    def __mul__(s,b): return s._m('MULTIPLY',b)
    __rmul__=__mul__
    def __truediv__(s,b): return s._m('DIVIDE',b)
    def __neg__(s): return s._m('MULTIPLY',-1.)
    def __pow__(s,b): return s._m('POWER',b)
    def gt(s,b): return s._m('GREATER_THAN',b)
    def lt(s,b): return s._m('LESS_THAN',b)
    def abs(s): return s._m('ABSOLUTE')
    def exp(s): return s._m('EXPONENT')
    def sqrt(s): return s.max(0.)._m('SQRT')
    def sin(s): return s._m('SINE')
    def min(s,b): return s._m('MINIMUM',b)
    def max(s,b): return s._m('MAXIMUM',b)
    def sat(s): return s._m('ADD',0.,None,True)
    def ss(s,a,b,lo=0.,hi=1.):
        if a>b: a,b,lo,hi=b,a,hi,lo
        n=s.g.n('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP')
        for i,v in enumerate((s,a,b,lo,hi)): s.g.put(n.inputs[i],v)
        return S(s.g,n.outputs[0])
class G:
    def __init__(g,t): g.t=t; g.x=0
    def n(g,k,**kw):
        n=g.t.nodes.new(k); g.x+=1; n.location=((g.x%12)*180-2400,-(g.x//12)*260)
        for a,b in kw.items(): setattr(n,a,b)
        return n
    def put(g,sock,v):
        if v is None: return
        if isinstance(v,S): g.t.links.new(v.o,sock)
        elif isinstance(v,(tuple,list)) and sock.type=='RGBA' and len(v)==3: sock.default_value=(*v,1)
        else: sock.default_value=v
    def math(g,op,a,b=None,c=None,clamp=False):
        n=g.n('ShaderNodeMath',operation=op,use_clamp=clamp)
        for i,v in enumerate((a,b,c)): g.put(n.inputs[i],v)
        return S(g,n.outputs[0])
    def vec(g,x,y,z):
        n=g.n('ShaderNodeCombineXYZ')
        for i,v in enumerate((x,y,z)): g.put(n.inputs[i],v)
        return S(g,n.outputs[0])
    def vm(g,op,a,b=None,out=0,scale=None):
        n=g.n('ShaderNodeVectorMath',operation=op); g.put(n.inputs[0],a); g.put(n.inputs[1],b)
        if scale is not None: g.put(n.inputs['Scale'],scale)
        return S(g,n.outputs[out])
    def sep(g,v):
        n=g.n('ShaderNodeSeparateXYZ'); g.put(n.inputs[0],v); return [S(g,o) for o in n.outputs]
    def noise(g,v,scale,det=2.,rough=.5,dist=0.,col=False,w=None):
        n=g.n('ShaderNodeTexNoise')
        if w is not None: n.noise_dimensions='1D'; g.put(n.inputs['W'],w)
        else: g.put(n.inputs['Vector'],v)
        for k,x in (('Scale',scale),('Detail',det),('Roughness',rough),('Distortion',dist)): g.put(n.inputs[k],x)
        return S(g,n.outputs[1 if col else 0])
    def vor(g,v,scale,feat='F1',rnd=1.,smooth=.3):
        n=g.n('ShaderNodeTexVoronoi',feature=feat); g.put(n.inputs['Vector'],v); g.put(n.inputs['Scale'],scale); n.inputs['Randomness'].default_value=rnd
        if feat=='DISTANCE_TO_EDGE': return S(g,n.outputs['Distance'])/scale,None
        r=g.n('ShaderNodeSeparateColor'); g.t.links.new(n.outputs['Color'],r.inputs[0])
        return S(g,n.outputs['Distance'])/scale,[S(g,o) for o in r.outputs]
    def mix(g,f,a,b):
        n=g.n('ShaderNodeMix',data_type='FLOAT'); n.clamp_factor=True
        g.put(n.inputs[0],f);g.put(n.inputs[2],a);g.put(n.inputs[3],b); return S(g,n.outputs[0])
    def mixc(g,f,a,b,mode='MIX'):
        n=g.n('ShaderNodeMix',data_type='RGBA',blend_type=mode)
        g.put(n.inputs[0],f);g.put(n.inputs[6],a);g.put(n.inputs[7],b); return S(g,n.outputs[2])
    def attr(g,name,kind='GEOMETRY',out='Fac'):
        n=g.n('ShaderNodeAttribute',attribute_type=kind,attribute_name=name); return S(g,n.outputs[out])
    def bump(g,h,normal=None,filt=.3):
        n=g.n('ShaderNodeBump'); n.inputs['Strength'].default_value=1; n.inputs['Distance'].default_value=1; n.inputs['Filter Width'].default_value=filt
        g.put(n.inputs['Height'],h); g.put(n.inputs['Normal'],normal); return S(g,n.outputs[0])
    def bsdf(g,**kw):
        n=g.n('ShaderNodeBsdfPrincipled')
        for k,v in kw.items(): g.put(n.inputs[k.replace('_',' ')],v)
        return S(g,n.outputs[0])
    def glass(g,col,ior,rough,normal):
        n=g.n('ShaderNodeBsdfGlass'); g.put(n.inputs['Color'],col); g.put(n.inputs['IOR'],ior); g.put(n.inputs['Roughness'],rough); g.put(n.inputs['Normal'],normal); return S(g,n.outputs[0])
    def dif(g,col,normal=None):
        n=g.n('ShaderNodeBsdfDiffuse'); g.put(n.inputs[0],col); n.inputs[1].default_value=.6
        if normal: g.put(n.inputs['Normal'],normal)
        return S(g,n.outputs[0])
    def mixs(g,f,a,b):
        n=g.n('ShaderNodeMixShader'); g.put(n.inputs[0],f); g.put(n.inputs[1],a); g.put(n.inputs[2],b); return S(g,n.outputs[0])
    def lp(g,k):
        if not hasattr(g,'_lp'): g._lp=g.n('ShaderNodeLightPath')
        return S(g,g._lp.outputs[k])
    def out(g,s,vol=None):
        n=g.n('ShaderNodeOutputMaterial'); g.t.links.new(s.o,n.inputs[0])
        if vol: g.t.links.new(vol.o,n.inputs[1])

    def car(g):
        """render script"""
        tc=g.n('ShaderNodeTexCoord'); o=S(g,tc.outputs['Object'])
        a=g.vm('ADD',o,g.attr('h_ofs','OBJECT','Vector'))
        n=g.n('ShaderNodeMix',data_type='VECTOR'); g.put(n.inputs[0],g.attr('h_baked','OBJECT')); g.put(n.inputs[4],a); g.put(n.inputs[5],g.attr('h_pos','GEOMETRY','Vector'))
        P=S(g,n.outputs[1]); return P,*g.sep(P),*g.sep(S(g,tc.outputs['Normal']))
    def knob(g,k):
        if not hasattr(g,'_kn'): g._kn=g.n('ShaderNodeGroup'); g._kn.node_tree=ctrl()
        return S(g,g._kn.outputs[k])

def hand_img(n=1536):
    """render script"""
    im=bpy.data.images.get('H_handprint')
    if im: return im
    import numpy as np
    R=np.random.default_rng(7); y,x=np.mgrid[0:n,0:n]/n; x=x-.5; y=y-.5
    def fbm(f,o=4):
        s=np.zeros((n,n));a=1.
        for _ in range(o):
            m=int(f)+2; G=R.random((m,m)); u=np.linspace(0,m-1.001,n); i=u.astype(int); t=u-i; t=t*t*(3-2*t); A=G[i]*(1-t)[:,None]+G[i+1]*t[:,None]; s+=a*(A[:,i]*(1-t)+A[:,i+1]*t); a*=.55; f*=2.1
        return (s-s.min())/(s.max()-s.min())
    w1,w2,w3=fbm(6),fbm(14),fbm(70,3); M=np.zeros((n,n))
    def pad(cx,cy,a,b,ang,k,whorl=True):
        c,s=np.cos(ang),np.sin(ang); u=(x-cx)*c+(y-cy)*s; v=-(x-cx)*s+(y-cy)*c; q=(u/a)**2+(v/b)**2+(w2-.5)*.9; m=np.clip((1.-q)*1.7,0,1)
        rd=(np.hypot(u*1.35+(w2-.5)*.022,v+.010) if whorl else u*.8+v*.45)+(w1-.5)*(.035 if whorl else .16); r=.5+.5*np.sin(rd*2*np.pi/.0022)
        return m*k*(.40+.60*np.clip(r*1.7-.35,0,1))*np.clip(w3*1.9-.35,0,1)
    base=np.array([0.,-.13])
    for ang,l,wd in ((-.34,.40,.031),(-.10,.475,.034),(.10,.455,.033),(.33,.365,.027)):
        d=np.array([np.sin(ang),np.cos(ang)])
        for f,L,k in ((.62,.044,.45),(.80,.040,.6),(1.,.052,1.)): p=base+d*l*f+np.array([0,.055]); M=np.maximum(M,pad(p[0],p[1],wd,L,-ang,k,f==1.))
    M=np.maximum(M,pad(-.275,.005,.040,.062,.95,.95)); M=np.maximum(M,pad(-.205,-.085,.042,.055,.95,.4,False))
    M=np.maximum(M,pad(-.115,-.215,.085,.125,.45,.62,False)); M=np.maximum(M,pad(.110,-.215,.070,.135,-.2,.55,False)); M=np.maximum(M,pad(.0,-.065,.150,.045,.05,.6,False))
    sl=np.zeros_like(M);a=M.copy()
    for k in range(1,40): sl=np.maximum(sl,np.roll(a,-k*2,0)*(1-k/40)*.30)
    M=np.clip(np.maximum(M,sl*(.4+w3))*np.clip((.5-np.maximum(abs(x),abs(y)))/.03,0,1),0,1)
    px=np.ones((n,n,4),'f'); px[...,:3]=M[...,None]; im=bpy.data.images.new('H_handprint',n,n); im.colorspace_settings.name='Non-Color'; im.pixels.foreach_set(px.ravel()); im.file_format='JPEG'
    import tempfile,os; f=os.path.join(tempfile.mkdtemp(),'H_handprint.jpg'); im.filepath_raw=f; im.save(); im.pack(); im.source='FILE'; return im
def ctrl():
    t=bpy.data.node_groups.get(CTRL)
    if t: return t
    t=bpy.data.node_groups.new(CTRL,'ShaderNodeTree'); o=t.nodes.new('NodeGroupOutput')
    for i,(k,v) in enumerate(KNOBS.items()):
        t.interface.new_socket(k,in_out='OUTPUT',socket_type='NodeSocketFloat')
        n=t.nodes.new('ShaderNodeValue'); n.name=n.label=k; n.outputs[0].default_value=v; n.location=(-300,-i*110); t.links.new(n.outputs[0],o.inputs[k])
    return t
def link_ctrl(root):
    """render script"""
    t=ctrl(); old=root.get('h_knobs')!=5; root['h_knobs']=5; refresh()
    if old and not root.get('cabin'): root['cabin']=.15
    for k,v in KNOBS.items():
        if old or k not in root: root[k]=float(v)
        root.id_properties_ui(k).update(min=0.,max=1.,soft_min=0.,soft_max=1.)
        s=t.nodes[k].outputs[0]; s.driver_remove('default_value'); d=s.driver_add('default_value').driver
        d.type='AVERAGE'; q=d.variables.new(); q.type='SINGLE_PROP'; q.targets[0].id=root; q.targets[0].data_path='["%s"]'%k
    root.update_tag()
def finish(col):
    """render script"""
    bpy.context.view_layer.update()
    root=bpy.data.objects.get(ROOT); inv=root.matrix_world.inverted() if root else None; done=set()
    for o in col.all_objects:
        if o.type not in('MESH','CURVE','FONT','SURFACE'): continue
        M=(inv@o.matrix_world) if inv else o.matrix_world; R=M.to_3x3(); plain=all(abs(R[i][j]-(i==j))<1e-4 for i in range(3) for j in range(3))
        if plain or o.type!='MESH' or o.data.name in done: o['h_ofs']=list(M.translation); o['h_baked']=0.
        else:
            import numpy as np
            me=o.data; n=len(me.vertices); v=np.empty(n*3,'f'); me.vertices.foreach_get('co',v); v=v.reshape(-1,3)@np.array(R,'f').T+np.array(M.translation,'f')
            a=me.attributes.get('h_pos') or me.attributes.new('h_pos','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',v.ravel()); o['h_baked']=1.; o['h_ofs']=[0.,0.,0.]; done.add(me.name)

def f_salt(g,P,x,y,z,nz):
    """render script"""
    big=g.noise(P,3.1,4,.62); st=g.noise(g.vm('MULTIPLY',P,(9.,9.,1.6)),1.,3,.6); s=g.knob('salt')
    h=z+(big-.5)*(s*.30+.05)+(st-.5)*(s*.16+.03); low=((s*.50+.40-h)/(s*.42+.14)).sat()**1.6
    tail=y.ss(-2.82,-3.02)*z.ss(1.55,.55)*s*.55
    def fan(ax):
        d=(ax-.36)-y; return d.ss(-.04,.05)*(d*(-4.2+s*2.4)).exp()*((s*.42+.50-(z+(st-.5)*.2-d*.12))/.30).sat()
    spray=(fan(AXF)+fan(AXR)).min(1.)
    return ((low*(s*1.5+.20)+tail+spray*(s*1.5+.16))*(.35+big*1.3)).min(1.),spray,big,st
def f_specks(g,P,scale,r,keep):
    """render script"""
    d,c=g.vor(P,scale); R=(c[1]**3.*.85+.15)*r; return c[0].lt(keep)*(d/R).ss(1.,.72),d/R,c
def f_rings(g,P,scale,r,keep):
    """render script"""
    d,c=g.vor(P,scale); q=d/((c[1]*.7+.3)*r); on=c[0].lt(keep)
    return on*(q.ss(.80,.95)*q.ss(1.06,.97)+q.ss(1.,.9)*.16),on*q.ss(1.,.9)
def f_drops(g,P,nz):
    """render script"""
    w=g.knob('wet'); wob=g.vm('ADD',P,g.vm('SCALE',g.noise(P,120.,1,col=True),scale=.004)); h=None;m=None
    for sc,r,kp in ((230.,.0021,.75),(75.,.0052,.42)):
        d,c=g.vor(wob,sc); R=(c[1]*.7+.3)*r; q=(1.-(d/R)**2.).max(0.); a=c[0].lt(w*kp)*q.sqrt()*R*.42; b=c[0].lt(w*kp)*(d/R).ss(1.,.93)
        h=a if h is None else h.max(a); m=b if m is None else m.max(b)
    return h,m

def _paint(g):
    P,x,y,z,nx,ny,nz=g.car(); wear=g.knob('wear'); dustk=g.knob('dust')

    peel=g.noise(P,430.,1.,.45)*5.2e-6+g.noise(P,120.,1.,.4)*1.5e-5

    sw=None
    for sc,fr in ((9.,900.),(17.,1500.)):
        d,c=g.vor(g.vm('ADD',P,g.vm('SCALE',g.noise(P,6.,1,col=True),scale=.05)),sc)
        l=g.noise(None,fr,1.,.6,w=d+c[0]*3.).ss(.60,.72)*(c[1]*.8+.2); sw=l if sw is None else sw+l
    swirl=sw*wear*-1.5e-6

    front=y.ss(2.35,2.95)*z.ss(1.12,.75)+y.ss(1.2,2.7)*nz.ss(.6,.9)*.16
    salt,spray,big,st=f_salt(g,P,x,y,z,nz)
    prob=((front*.010+spray*.010)*wear*2.+.00015); chip,cq,cc=f_specks(g,g.vm('ADD',P,g.vm('SCALE',g.noise(P,900.,1,col=True),scale=.0011)),150.,.0011,prob)

    nail=None
    ax=x.abs()
    for hy,hz in HANDLES:
        dy=y-hy; dz=z-hz; r=((dy*dy)*138.+(dz*dz)*490.).sqrt(); m=r.ss(1.15,.35)
        nail=m if nail is None else nail+m
    u=y+(z-.93)*.35+(z-.93)*(z-.93)*2.; ln=g.noise(g.vec(u*1.,z*.05,0.),1300.,1.,.5).ss(.66,.74)*g.noise(g.vec(u,z,3.),55.,2.).ss(.5,.62)
    nail=nail*ln*ax.gt(.75)*wear

    up=nz.ss(-.2,.9); fine=g.noise(P,1500.,2.,.7); cloud=g.noise(P,2.3,5.,.65)
    ring,ringin=f_rings(g,P,62.,.0062,dustk*(up*.22+.05)*cloud.ss(.52,.66))
    flat=nz.ss(.45,.96); hem=z.ss(.52,.30)
    dust=dustk*(flat*.17+hem*.13+.004)*(cloud.ss(.25,.70)*.9+.25)*(fine*1.6)

    wz=g.vm('ADD',P,g.vm('SCALE',g.vm('SUBTRACT',g.noise(P,260.,2.,.6,col=True),(.5,.5,.5)),scale=.0045)); patch=g.noise(P,13.,4.,.65).ss(.36,.68)
    dens=((z-.30).max(0.)*(-13.+g.knob('salt')*8.)).exp()*z.lt(1.25)*(patch*.85+.15)*(g.knob('salt')*1.6+.42).min(1.6)*(1.-nz.ss(.3,.8))
    s1,_,_=f_specks(g,P,1100.,.00045,dens*.34); s2,_,_=f_specks(g,wz,330.,.0014,dens*.17); s3,_,_=f_specks(g,g.vm('MULTIPLY',wz,(1.,1.,.72)),95.,.0036,dens*.075)
    run,_,_=f_specks(g,g.vm('MULTIPLY',wz,(1.,1.,.085)),120.,.0016,dens*.16); run=run*st.ss(.40,.66)*.30
    sp=s1.max(s2).max(s3)*(fine*.9+.45)
    dh,dm=f_drops(g,P,nz)
    film=(salt*(.42+fine*.75)*.72+(sp*.72).max(run)+dust+ring*.05).min(.93)*(1.-dm*.8)
    chipm=chip*(1.-dm)
    dirtc=g.mixc(spray*.7+big*.25,(.33,.335,.34),(.17,.155,.135))
    base=g.mixc(film,(.0055,.0055,.0062),dirtc); base=g.mixc(chipm,base,g.mixc(cc[2].gt(.6),(.30,.30,.29),(.10,.045,.022))); base=g.mixc(nail*.35,base,(.16,.16,.16))
    n_coat=g.bump(peel+swirl+nail*-2.5e-6+dh-chipm*7e-5+film*fine*1.5e-5+sp*(fine*5e-5+2e-5))
    n_base=g.bump(g.noise(P,700.,1.)*4e-6-chipm*7e-5)
    coat=((1.-chipm)*(1.-film.ss(.25,.9)*.93)).sat()
    g.out(g.bsdf(Base_Color=base,Roughness=g.mix(film,.36,.85),IOR=1.5,Specular_IOR_Level=g.mix(film,.06,.3),Coat_Weight=coat,Coat_IOR=1.52,
        Coat_Roughness=(film*.42+sp*.30+wear*.008+.004).min(.8)*(1.-dm),Coat_Normal=n_coat,Normal=n_base))
def _chrome(g):
    P,x,y,z,nx,ny,nz=g.car(); wear=g.knob('wear'); salt,spray,big,st=f_salt(g,P,x,y,z,nz)
    clus=g.noise(P,14.,3.,.6).ss(.48,.72); pit,pq,pc=f_specks(g,g.vm('ADD',P,g.vm('SCALE',g.noise(P,1500.,1,col=True),scale=.0006)),520.,.00055,(clus*.30+.012)*wear*z.ss(1.6,.3,.45,1.))
    bloom=g.noise(P,60.,3.).ss(.55,.75)*clus*wear
    ring,_=f_rings(g,P,85.,.0048,g.knob('dust')*.30); fine=g.noise(P,1200.,2.,.7); dh,dm=f_drops(g,P,nz)
    film=(salt*(.35+fine*.6)*.6+ring*.06+g.knob('dust')*.012*fine).min(.85)*(1.-dm*.85); hair=g.noise(g.vm('MULTIPLY',P,(1.,.03,1.)),2600.,1.).ss(.62,.75)
    col=g.mixc(bloom*.35,(.552,.556,.560),(.40,.37,.33)); col=g.mixc(pit,col,(.05,.032,.022)); d=film.max(pit*.9)
    n=g.bump(g.noise(P,45.,1.)*7e-6-pit*6e-5-hair*wear*8e-7+dh)
    m=g.bsdf(Base_Color=col,Metallic=1.,Roughness=(film*.4+bloom*.16+pit*.5+wear*.02+.018).min(.8),Normal=n)
    g.out(g.mixs(film*.8,m,g.dif((.34,.34,.34),n)))
def _rubber(g,tyre=False):
    P,x,y,z,nx,ny,nz=g.car(); salt,spray,big,st=f_salt(g,P,x,y,z,nz); age=g.noise(P,11.,5.,.65).ss(.35,.75); fine=g.noise(P,900.,2.,.65)
    d,_=g.vor(g.vm('MULTIPLY',P,(1.,1.,2.2)),260.,'DISTANCE_TO_EDGE'); crack=(d/.00012).ss(1.,.2)*age*g.knob('wear')
    if tyre: salt=((g.knob('salt')*.95+.07)*(.35+g.noise(P,17.,4.,.65)*1.1)).min(1.)
    film=(salt*(.4+fine*.7)*(.62 if tyre else .55)+age*g.knob('dust')*.10).min(.85)
    c=g.mixc(age*.8,(.0125,.0125,.013),(.036,.035,.034)); c=g.mixc(film,c,(.27,.265,.255))
    g.out(g.bsdf(Base_Color=c,Roughness=g.mix(film,.52 if tyre else .47,.9)+age*.12,Specular_IOR_Level=.42,Sheen_Weight=.05,Normal=g.bump(fine*(5e-5 if tyre else 1.6e-5)-crack*8e-5)))
def _plastic(g):
    P,x,y,z,nx,ny,nz=g.car(); salt,spray,big,st=f_salt(g,P,x,y,z,nz); d,c=g.vor(P,1050.,'SMOOTH_F1'); fine=g.noise(P,900.,2.,.65); fade=g.noise(P,5.,4.).ss(.4,.7)*nz.ss(-.2,.8)
    dh,dm=f_drops(g,P,nz); film=(salt*(.4+fine*.7)*.62+g.knob('dust')*.02*fine).min(.85)*(1.-dm*.7)
    b=g.mixc(fade*.6,(.015,.015,.0155),(.040,.040,.041)); b=g.mixc(film,b,(.30,.30,.295))
    g.out(g.bsdf(Base_Color=b,Roughness=g.mix(film,.44,.88)*(1.-dm*.8),Specular_IOR_Level=.45,Normal=g.bump(d*-.11+fine*6e-6+dh)))
def _lens(g,red):
    """render script"""
    P,x,y,z,nx,ny,nz=g.car(); salt,spray,big,st=f_salt(g,P,x,y,z,nz); fine=g.noise(P,1000.,2.,.7); wear=g.knob('wear')
    haze=g.noise(P,8.,4.).ss(.4,.75)*wear; scr=g.noise(g.vm('MULTIPLY',P,(1.,.06,.5)),2100.,1.).ss(.64,.75)*wear; dh,dm=f_drops(g,P,nz)
    tint=(.72,.012,.008) if red else (.965,.965,.945)
    n=g.bump(g.noise(P,55.,1.)*6e-6-scr*1.2e-6+dh); film=(salt*(.3+fine*.6)*.5+g.knob('dust')*.012*fine).min(.7)*(1.-dm*.8)
    a=g.glass(tint,1.49 if red else 1.58,haze*.03+.004,n)
    tr=g.n('ShaderNodeBsdfTransparent'); g.put(tr.inputs[0],(.80,.03,.02) if red else (.94,.94,.93))
    a=g.mixs(g.lp('Is Shadow Ray').max(g.lp('Is Diffuse Ray')),a,S(g,tr.outputs[0]))
    g.out(g.mixs(film,a,g.dif((.34,.34,.34))))
def _alloy(g):
    P,x,y,z,nx,ny,nz=g.car(); fine=g.noise(P,900.,2.,.7); cl=g.noise(P,13.,4.,.65); s=g.knob('salt'); wear=g.knob('wear')
    fl,fc=g.vor(P,2600.); film=((s*.75+.06)*(.25+cl*1.0)*(.5+fine*.7)).min(.85); chip,_,_=f_specks(g,P,190.,.0009,wear*.02); dh,dm=f_drops(g,P,nz); film=film*(1.-dm*.7)
    c=g.mixc(film,(.42,.425,.43),(.13,.115,.10)); c=g.mixc(chip,c,(.08,.075,.07))
    g.out(g.bsdf(Base_Color=c,Metallic=(1.-film*.95)*(1.-chip*.6),Roughness=g.mix(film,fc[0]*.12+.26,.8),Coat_Weight=1.-film.ss(.2,.8),Coat_Roughness=film*.4+.03,
        Coat_Normal=g.bump(g.noise(P,300.,1.)*4e-6+dh-chip*5e-5),Normal=g.bump(fc[1]*2.2e-6-chip*5e-5)))
def _glass(g,kind):
    """render script"""
    P,x,y,z,nx,ny,nz=g.car(); has=g.attr('g_has'); inn=g.attr('g_in')
    e=g.mix(has,1.,g.attr('g_edge')); uv=g.attr('g_uv','GEOMETRY','Vector'); fine=g.noise(P,1100.,2.,.7); cloud=g.noise(P,4.5,5.,.65); dustk=g.knob('dust')

    band=g.attr('g_band'); ux,uy,_=g.sep(uv); p=.0034; row=g.math('FLOOR',uy/p);
    fx=g.math('FRACT',ux/p+g.math('MODULO',row.abs(),2.)*.5)-.5; fy=g.math('FRACT',uy/p)-.5; q=(fx*fx+fy*fy).sqrt(); t=((e-band)/.020).sat()
    dots=q.lt(.62-t*.50)*t.lt(.99); frit=inn.gt(.5)*has*(e.lt(band)).max(dots*band.gt(.001))
    outf=1.-inn.gt(.5)

    salt,spray,big,st=f_salt(g,P,x,y,z,nz); corner=e.ss(.16,.01)
    ring,_=f_rings(g,P,70.,.0052,dustk*.28*cloud.ss(.4,.6)); film=dustk*(.008+corner*.05)*(cloud*1.5)+ring*.05+g.knob('salt')*(corner*.12+.03)*(.4+fine)
    if kind=='wind':
        sw=g.attr('g_wipe'); film=film+g.knob('salt')*(.07+fine*.09)*cloud*1.6*(1.-(sw+(cloud-.5)*.05).ss(-.055,.045))
        arc=g.noise(None,420.,2.,.6,w=g.attr('g_wr')).ss(.60,.74)*sw.ss(0.,.06)*.018*(dustk+.2); film=film+arc
    im=g.n('ShaderNodeTexImage',extension='CLIP'); im.image=hand_img(); g.put(im.inputs[0],g.attr('g_hand','GEOMETRY','Vector')); grease=S(g,im.outputs[0])*has*inn.ss(.4,.1)*(dustk*.8+.4)
    film=film+grease*.05

    fk=g.knob('frost'); fu,fv,fw=g.sep(g.attr('g_fr','GEOMETRY','Vector')); fr=(fu*fu+fv*fv).sqrt(); fa=g.math('ARCTAN2',fv,fu)+g.noise(P,26.,2.)*.35; fl=g.math('LOGARITHM',fr+.012,2.718)
    def ridge(u,v,k): return (1.-(g.noise(g.vec(u,v,fw*7.3+k),1.,3.,.6)-.5).abs()*k).sat()
    main=ridge(fa*17.,fl*1.5,9.); barb=ridge((fa+fl*.8)*34.,(fa-fl)*4.,8.).max(ridge((fa-fl*.8)*34.,(fa+fl)*4.,8.)); fine2=g.noise(P,700.,2.,.7)
    reach=fk*.34*(.45+g.noise(g.vec(fa*5.,fw*3.,1.),1.,2.)*1.1)+.0005; fade=(1.-fr*fw/reach).sat()**1.4*has*fk.gt(.005)
    ice=fade*(.10+main*.55+barb*.40+fine2*.18).min(1.)
    dh,dm=f_drops(g,P,nz); m=(film*outf*(1.-dm*.7)).min(.8)
    n=g.bump(outf*(dh+g.noise(P,30.,1.)*5e-6)+ice*2.5e-4*outf)
    tr=g.n('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.955,.965,.96,1)
    gl=g.glass((1,1,1),1.52,(ice*.55*outf+grease*.10).min(.6),n)
    gl=g.mixs(g.lp('Is Shadow Ray').max(g.lp('Is Diffuse Ray')),gl,S(g,tr.outputs[0]))
    gl=g.mixs(m,gl,g.dif((.36,.365,.37)))
    gl=g.mixs((ice*.62*outf).min(.62),gl,g.dif((.80,.84,.88),n))
    gl=g.mixs(frit,gl,g.dif((.008,.008,.008)))
    v=g.n('ShaderNodeVolumeAbsorption')
    if kind=='dark': v.inputs[0].default_value=(.10,.17,.145,1); g.put(v.inputs[1],g.knob('tint')*800.+8.)
    else: v.inputs[0].default_value=(.30,.86,.62,1); v.inputs[1].default_value=13.
    g.out(gl,S(g,v.outputs[0]))
def _curtain(g):
    """render script"""
    P,x,y,z,nx,ny,nz=g.car(); nap=g.noise(g.vm('MULTIPLY',P,(1.,1.,.16)),85.,4.,.6); w=g.noise(P,2400.,1.,.6); cl=g.noise(P,6.,4.)
    c=g.mixc(nap*.8,(.088,.0058,.0135),(.205,.0135,.029)); c=g.mixc(cl.ss(.5,.8)*.25+g.knob('dust')*.05,c,(.20,.085,.08))
    b=g.bsdf(Base_Color=c,Roughness=.82,Specular_IOR_Level=.18,Sheen_Weight=.55,Sheen_Roughness=.35,Sheen_Tint=(.85,.35,.38),Normal=g.bump(w*1.3e-4+nap*5e-4))
    tl=g.n('ShaderNodeBsdfTranslucent'); g.put(tl.inputs[0],g.mixc(.5,c,(.30,.02,.025))); g.out(g.mixs(.22,b,S(g,tl.outputs[0])))
_B={'H_paint':_paint,'H_chrome':_chrome,'H_rubber':_rubber,'H_tyre':lambda g:_rubber(g,True),'H_plastic':_plastic,'H_lens_red':lambda g:_lens(g,True),'H_lens_clear':lambda g:_lens(g,False),
 'H_alloy':_alloy,'H_glass_clear':lambda g:_glass(g,'clear'),'H_glass_dark':lambda g:_glass(g,'dark'),'H_glass_wind':lambda g:_glass(g,'wind'),'H_curtain':_curtain}
_V={'H_paint':(.004,.004,.005),'H_chrome':(.6,.6,.6),'H_lens_red':(.5,.01,.01),'H_glass_dark':(.02,.03,.03),'H_glass_clear':(.7,.8,.78),'H_glass_wind':(.7,.8,.78),'H_curtain':(.12,.01,.02),'H_alloy':(.4,.4,.4),'H_lens_clear':(.8,.8,.8)}
def _ver():
    import zlib; return '%08x'%zlib.crc32(open(os.path.abspath(__file__),'rb').read())
def refresh():
    """render script"""
    for m in list(bpy.data.materials):
        if m.name in _B and m.get('h_v') and m['h_v']!=_ver(): mat(m.name)
def mat(name):
    """render script"""
    v=_ver(); m=bpy.data.materials.get(name)
    if m and m.get('h_v')==v: return m
    m=m or bpy.data.materials.new(name)
    if m.node_tree is None: m.use_nodes=True
    m.node_tree.nodes.clear(); _B[name](G(m.node_tree)); m['h_v']=v; m.diffuse_color=(*_V.get(name,(.02,.02,.02)),1); return m
