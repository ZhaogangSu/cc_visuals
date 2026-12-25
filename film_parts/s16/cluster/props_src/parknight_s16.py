"""render script"""
import bpy, math, os, sys, numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));OUT=os.environ.get('PK_OUT') or os.path.join(os.path.dirname(HERE),'sets','props','parknight_s16.blend')
G=-95.;EYE=np.array([-10.,-4.,2.]);NW=8
R=np.random.default_rng(761231)
U=lambda a,b:float(R.uniform(a,b))
def pick(*a):return a[int(R.integers(len(a)))]
def YS(s):return (s-76)*80-25.
def HW(s):return 15. if s in(57,72,79,86,96) else 8.8

def lights(frame,apply=True,seed=3):
    """render script"""
    t=(frame-1)/30.;d={}

    PLAN=[(1,[(2.2,0)]),(0,[(3.9,1)]),(1,[(6.8,.0)]),(0,[(1.1,1),(9.6,0)]),(1,[(8.3,.25)]),(.2,[(5.2,1)]),(0,[(11.4,1)]),(1,[(12.7,0),(17.,1)])]
    for k,(v,ev) in enumerate(PLAN):
        for s,x in ev:
            if t>=s:v=x
        d[f'w{k+1}']=float(v)
    n=lambda f,p:math.sin(t*f+p+seed)*math.sin(t*f*1.73+p*2.1+1.3*seed)
    cut=math.sin(math.floor(t/1.7+.3)*12.9898)*43758.5453%1
    d['tv']=.45+.45*cut+.12*n(9.,.4);c=t%64
    d['sigA']=1. if c<34 else 0.;d['sigB']=1.-d['sigA'];d['beacon']=.12+.88*max(0,math.sin(t*2*math.pi/2.6))**3
    if apply:
        for o in bpy.data.objects:
            if o.name.startswith('ext_雪夜_') and 'w1' in o.keys():
                for k,v in d.items():o[k]=v
                o.update_tag()
    return d
def animate(f0=1,f1=900,step=2):
    for f in range(f0,f1+1,step):
        d=lights(f)
        for o in bpy.data.objects:
            if o.name.startswith('ext_雪夜_') and 'w1' in o.keys():
                for k,v in d.items():
                    p=_LAST.get((o.name,k))
                    if p is None or abs(p-v)>1e-3 or f+step>f1:o.keyframe_insert(f'["{k}"]',frame=f);_LAST[o.name,k]=v
                    elif k!='tv' and k!='beacon':pass
    _LAST.clear()
    for o in bpy.data.objects:
        if o.name.startswith('ext_雪夜_') and o.animation_data and o.animation_data.action:
            for c in _curves(o.animation_data.action):
                for q in c.keyframe_points:q.interpolation='CONSTANT' if 'tv' not in c.data_path and 'beacon' not in c.data_path else 'LINEAR'
_LAST={}
def _curves(a):
    if getattr(a,'layers',None):return [c for l in a.layers for st in l.strips for b in st.channelbags for c in b.fcurves]
    return list(getattr(a,'fcurves',[]))
def attach(path=None,scene=None,black_world=True):
    s=scene or bpy.context.scene
    with bpy.data.libraries.load(path or OUT) as (a,b):b.collections=['PARKNIGHT']
    c=b.collections[0];s.collection.children.link(c)
    if s.camera:s.camera.data.clip_end=max(s.camera.data.clip_end,12000)
    if black_world and s.world and s.world.use_nodes:
        for n in s.world.node_tree.nodes:
            if n.type=='BACKGROUND':
                for l in list(n.inputs[0].links)+list(n.inputs[1].links):s.world.node_tree.links.remove(l)
                n.inputs[0].default_value=(0,0,0,1);n.inputs[1].default_value=0
    return c
def air(color=(.0030,.0033,.0038),length=2700.):
    """render script"""
    g=bpy.data.node_groups['ext_雪夜_AIR'];g.nodes['col'].inputs[0].default_value=(*color,1);g.nodes['len'].outputs[0].default_value=length

class V:
    def __init__(s,t,k):s.t,s.k=t,k
    def _m(s,op,*a,clamp=False):
        n=s.t.nodes.new('ShaderNodeMath');n.operation=op;n.use_clamp=clamp
        for i,x in enumerate((s,)+a):
            if isinstance(x,V):s.t.links.new(x.k,n.inputs[i])
            else:n.inputs[i].default_value=x
        return V(s.t,n.outputs[0])
    def __add__(s,o):return s._m('ADD',o)
    __radd__=__add__
    def __mul__(s,o):return s._m('MULTIPLY',o)
    __rmul__=__mul__
    def __sub__(s,o):return s._m('SUBTRACT',o)
    def __rsub__(s,o):return (s*-1)+o
    def __truediv__(s,o):return s._m('DIVIDE',o)
    def __rtruediv__(s,o):return s._m('POWER',-1.)*o
    def __gt__(s,o):return s._m('GREATER_THAN',o)
    def __lt__(s,o):return s._m('LESS_THAN',o)
    def __pow__(s,o):return s._m('POWER',o)
    def max(s,o):return s._m('MAXIMUM',o)
    def min(s,o):return s._m('MINIMUM',o)
    def abs(s):return s._m('ABSOLUTE')
    def sin(s):return s._m('SINE')
    def frac(s):return s._m('FRACT')
    def floor(s):return s._m('FLOOR')
    def exp(s):return s._m('EXPONENT')
    def sat(s):return s._m('ADD',0.,clamp=True)
    def step(s,a,b):
        n=s.t.nodes.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';s.t.links.new(s.k,n.inputs[0]);n.inputs[1].default_value=a;n.inputs[2].default_value=b;return V(s.t,n.outputs[0])
def mix(t,f,a,b):
    n=t.nodes.new('ShaderNodeMix');n.data_type='RGBA'
    for i,x in((0,f),(6,a),(7,b)):
        if isinstance(x,V):t.links.new(x.k,n.inputs[i])
        elif i==0:n.inputs[i].default_value=x
        else:n.inputs[i].default_value=(*x,1)
    return V(t,n.outputs[2])
def scale(t,c,f):
    n=t.nodes.new('ShaderNodeVectorMath');n.operation='SCALE'
    if isinstance(c,V):t.links.new(c.k,n.inputs[0])
    else:n.inputs[0].default_value=c
    if isinstance(f,V):t.links.new(f.k,n.inputs[3])
    else:n.inputs[3].default_value=f
    return V(t,n.outputs[0])
def vadd(t,a,b):
    n=t.nodes.new('ShaderNodeVectorMath');n.operation='ADD';t.links.new(a.k,n.inputs[0]);t.links.new(b.k,n.inputs[1]);return V(t,n.outputs[0])
def attr(t,name):
    n=t.nodes.new('ShaderNodeAttribute');n.attribute_name=name;s=t.nodes.new('ShaderNodeSeparateColor');t.links.new(n.outputs['Color'],s.inputs[0])
    return V(t,n.outputs['Color']),V(t,s.outputs[0]),V(t,s.outputs[1]),V(t,s.outputs[2]),V(t,n.outputs['Alpha'])
def prop(t,name):
    n=t.nodes.new('ShaderNodeAttribute');n.attribute_type='OBJECT';n.attribute_name=name;return V(t,n.outputs['Fac'])
def xyz(t,sock):
    s=t.nodes.new('ShaderNodeSeparateXYZ');t.links.new(sock,s.inputs[0]);return [V(t,o) for o in s.outputs]
def comb(t,*a):
    n=t.nodes.new('ShaderNodeCombineXYZ')
    for i,x in enumerate(a):
        if isinstance(x,V):t.links.new(x.k,n.inputs[i])
        else:n.inputs[i].default_value=x
    return n.outputs[0]
def objco(t):
    n=t.nodes.get('tc') or t.nodes.new('ShaderNodeTexCoord');n.name='tc';return n.outputs['Object']
def nrm(t):objco(t);return xyz(t,t.nodes['tc'].outputs['Normal'])
def noise(t,sc,vec=None,detail=3,stretch=None,rough=.5):
    n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=detail;n.inputs['Roughness'].default_value=rough
    vec=vec or objco(t)
    if stretch:
        m=t.nodes.new('ShaderNodeMapping');m.inputs['Scale'].default_value=stretch;t.links.new(vec,m.inputs[0]);vec=m.outputs[0]
    t.links.new(vec,n.inputs['Vector']);return V(t,n.outputs[0])
def air_group():
    """render script"""
    g=bpy.data.node_groups.new('ext_雪夜_AIR','ShaderNodeTree');I=g.interface;I.new_socket('S',in_out='INPUT',socket_type='NodeSocketShader');I.new_socket('S',in_out='OUTPUT',socket_type='NodeSocketShader')
    N=g.nodes;gi=N.new('NodeGroupInput');go=N.new('NodeGroupOutput');cd=N.new('ShaderNodeCameraData');ln=N.new('ShaderNodeValue');ln.name='len';ln.outputs[0].default_value=2700.
    f=1-(V(g,cd.outputs['View Distance'])/V(g,ln.outputs[0])*-1).exp();e=N.new('ShaderNodeEmission');e.name='col';e.inputs[0].default_value=(.0030,.0033,.0038,1);x=N.new('ShaderNodeMixShader');g.links.new(f.k,x.inputs[0]);g.links.new(gi.outputs[0],x.inputs[1]);g.links.new(e.outputs[0],x.inputs[2]);g.links.new(x.outputs[0],go.inputs[0]);return g
def newmat(name):
    m=bpy.data.materials.new('ext_雪夜_'+name);m.use_nodes=True;m.cycles.emission_sampling='NONE';t=m.node_tree;t.nodes.clear();o=t.nodes.new('ShaderNodeOutputMaterial');a=t.nodes.new('ShaderNodeGroup');a.node_tree=AIR;t.links.new(a.outputs[0],o.inputs[0]);return m,t,a
def princ(t,o,**k):
    b=t.nodes.new('ShaderNodeBsdfPrincipled');t.links.new(b.outputs[0],o.inputs[0])
    for a,x in k.items():
        i=b.inputs[a.replace('_',' ')]
        if isinstance(x,V):t.links.new(x.k,i)
        else:i.default_value=x
    return b
def bump(t,b,h,dist,st=.6):
    p=t.nodes.new('ShaderNodeBump');p.inputs['Distance'].default_value=dist;p.inputs['Strength'].default_value=st;t.links.new(h.k,p.inputs['Height']);t.links.new(p.outputs[0],b.inputs['Normal'])
SNOW=(.78,.80,.83);AMBIENT=.013
def groups(t,a):
    """render script"""
    k=a*16;s=(k<.5)
    for i,n in enumerate(['w1','w2','w3','w4','w5','w6','w7','w8','tv','sigA','sigB','beacon']):s=s+((k-(i+1)).abs()<.5)*prop(t,n)
    return s

def mat_wall():
    m,t,o=newmat('墙');c,_,_,_,sn=attr(t,'col');nz=nrm(t)[2]
    big=noise(t,.07,detail=3);streak=noise(t,.8,stretch=(1.4,1.4,.07),detail=3);fine=noise(t,2.4,detail=3,rough=.65);blk=noise(t,.31,detail=1)
    tone=(big-.5)*.55+(streak-.5)*.75+(fine-.5)*.35+(blk-.5)*.25+.92
    base=scale(t,c,tone.max(.25));sootd=(1-streak.step(.52,.72)*.35);base=scale(t,base,sootd)
    pure=(sn>.985);patch=noise(t,.27,detail=5,rough=.62);drift=noise(t,.9,stretch=(1,.4,1),detail=3)
    f=(nz>.45)*((patch*1.35+drift*.45+sn*1.15-1.02).step(.10,.34))*(sn>.01);f=f.max(pure)
    snc=scale(t,mix(t,patch.step(.45,.62)*.35,SNOW,(.60,.60,.61)),drift*.25+.80)
    b=princ(t,o,Base_Color=mix(t,f,base,snc),Roughness=.86);b.inputs['Specular IOR Level'].default_value=.3
    bump(t,b,(drift*.9+patch)*f+fine*(1-f)*.10,.25,.55);return m
def mat_window():
    """render script"""
    m,t,o=newmat('窗');uvn=t.nodes.new('ShaderNodeAttribute');uvn.attribute_name='uv';u,v,_=xyz(t,uvn.outputs['Vector']);Nx,Ny,_=nrm(t)
    g=t.nodes.new('ShaderNodeNewGeometry');vt=t.nodes.new('ShaderNodeVectorTransform');vt.vector_type='VECTOR';vt.convert_from='WORLD';vt.convert_to='OBJECT';t.links.new(g.outputs['Incoming'],vt.inputs[0]);vn=t.nodes.new('ShaderNodeVectorMath');vn.operation='NORMALIZE';t.links.new(vt.outputs[0],vn.inputs[0]);Ix,Iy,Iz=xyz(t,vn.outputs[0])
    w1,_,_,_,grp=attr(t,'w1');_,cl,cr,sh,rnd=attr(t,'w2');_,ww,wh,kind,mun=attr(t,'w3')
    r=lambda k:(rnd*k).frac()
    dt=(Ix*Ny-Iy*Nx);dz=Iz*-1;dn=(Ix*Nx+Iy*Ny).max(.03);x0=u*ww;z0=v*wh+.8;a=r(5.1)*2.4+.4;D=r(17.3)*3.2+2.8;HT=2.75
    tb=D/dn;tz=((dz<0)*z0+(1-(dz<0))*(HT-z0).max(.02))/dz.abs().max(.001);ts=((dt>0)*(ww+a-x0)+(1-(dt>0))*(x0+a))/dt.abs().max(.001);tt=tb.min(tz).min(ts)
    hx,hz,hd=x0+dt*tt,z0+dz*tt,dn*tt;flo=(tz<tb.min(ts))*(dz<0);cei=(tz<tb.min(ts))*(dz>0);back=(tb<ts.min(tz))
    lx=r(7.3)*2.6-.7;ld=r(13.7)*(D-.9)+.5;lz=r(23.9)*.5+1.25
    dx,dzz,dd=hx-lx,hz-lz,hd-ld;fall=1.25/(dx*dx+dzz*dzz+dd*dd+.32)+.055
    over=(r(31.7)<.35);fall=fall*(1-over*.55)+over*(.34+cei*.25)
    tl=ld/dn;qx,qz=x0+dt*tl-lx,z0+dz*tl-lz;shade=(((qx/.20)*(qx/.20)+(qz/.16)*(qz/.16))*-1).exp()*(1-over)*(tl<tt+.3)*4.5
    pic=back*((hx-r(3.3)*2).abs()<r(9.7)*.4+.25)*((hz-1.65).abs()<.38);door=back*((hx-r(41.)*3-.5).abs()<.42)*(hz<2.05)
    fn=noise(t,1.3,comb(t,hx,hd+rnd*90,0.),detail=2);sofa=(hz<fn*1.5+.15)*(hd>.6)
    room=fall*(1-flo*.62)*(1-pic*.6)*(1-door*(r(53.)<.5)*.75+door*(r(53.)>.8)*1.2)*(1-sofa*.72)
    tint=mix(t,r(61.),(1,.93,.82),(.80,.90,.78));tint=mix(t,(r(67.)<.25),tint,(1,.62,.48))

    cur=(u<cl).max((1-u)<cr);fold=(u*ww*31+rnd*40+(v*3).sin()*.4).sin()*.24+.76;shd=((1-v)<sh);ven=(kind>.55)*(kind<.75);slat=((v*wh*19).frac()<.55);cov=cur.max(shd);hot=(((u*ww-lx)*(u*ww-lx)*.9+(v*wh+.8-lz)*(v*wh+.8-lz)*1.6)*-1).exp();covl=fold*(r(71.)*.30+.05)*(hot*1.9+.35)
    lum=(1-cov)*(room+shade)+cov*covl;lum=lum*(1-ven*slat*.72)
    sheer=(r(83.)<.28)*(1-cov);lum=lum*(1-sheer*.55)+sheer*fold*.16
    col=scale(t,mix(t,cov,tint,mix(t,(r(91.)<.22),mix(t,r(191.),(1,.90,.74),(.86,.66,.44)),mix(t,(r(141.)<.5),(.95,.34,.22),(.42,.62,.50)))),lum)

    txm=(kind>.85);tp=.75/dn;px,pz=x0+dt*tp-ww*.5,z0+dz*tp;intr=txm*(px.abs()<(2.25-pz).max(0)*.34)*(pz<2.25);vo=t.nodes.new('ShaderNodeTexVoronoi');vo.inputs['Scale'].default_value=7.5;t.links.new(comb(t,px,pz,rnd*50),vo.inputs['Vector']);dot=(V(t,vo.outputs['Distance'])<.24)
    lc=mix(t,(r(97.)<.6),V(t,vo.outputs['Color']),(1,.62,.25));col=mix(t,intr*(1-cov),col,scale(t,lc,dot*3.2+.03))
    e=scale(t,w1,groups(t,grp));mul=t.nodes.new('ShaderNodeVectorMath');mul.operation='MULTIPLY';t.links.new(e.k,mul.inputs[0]);t.links.new(col.k,mul.inputs[1]);e=V(t,mul.outputs[0])
    fw=.052/ww;fh=.05/wh;fr=((u<fw).max((1-u)<fw)).max((v<fh*1.4).max(v>1-fh)).max(((v-.5).abs()<fh*.5)*(mun<.75)).max(((u-.5).abs()<fw*.45)*(mun>.42)).max(((v-.76).abs()<fh*.4)*(mun>.75))
    lite=((v*(4 if False else 6)).frac()<.05).max((u*3).frac()<.05)*(v>.5)*(mun<.16);fr=fr.max(lite)
    dirt=noise(t,.8,detail=3)
    bc=mix(t,fr,mix(t,cov,(.016,.018,.020),(.30,.27,.22)),mix(t,(r(29.)<.3),(.20,.19,.17),(.035,.04,.038)))
    b=princ(t,o,Base_Color=bc,Roughness=fr*.45+dirt*.10+.02,Emission_Color=scale(t,e,(1-fr)*GAIN(t)),Emission_Strength=1.);return m
def GAIN(t):
    n=t.nodes.get('gain')
    if not n:n=t.nodes.new('ShaderNodeGroup');n.name='gain';n.node_tree=bpy.data.node_groups['ext_雪夜_GAIN']
    return V(t,n.outputs[0])
def mat_lamp():
    m,t,o=newmat('灯头');c,_,_,_,a=attr(t,'w1');e=t.nodes.new('ShaderNodeEmission');t.links.new(scale(t,c,groups(t,a)*GAIN(t)*10).k,e.inputs[0]);t.links.new(e.outputs[0],o.inputs[0]);return m
def mat_steam():
    m,t,o=newmat('汽');uvn=t.nodes.new('ShaderNodeAttribute');uvn.attribute_name='uv';u,v,_=xyz(t,uvn.outputs['Vector']);rnd=attr(t,'w2')[4];T=attr(t,'time')[4] if False else V(t,_at(t,'time'))
    cx=v**1.35*(.42+(T*.37+rnd*9).sin()*.05)+.16+(v*7-T*.9+rnd*30).sin()*.03*v;wd=v**.8*.24+.022
    q=(u-cx)/wd;n=noise(t,1.,comb(t,u*5.5+rnd*70,v*5.-T*.55,T*.12+rnd*11),detail=6,rough=.62);n2=noise(t,1.,comb(t,u*14+rnd*20,v*12-T*1.2,T*.3),detail=4)
    al=((1-q*q*.8+(n-.5)*2.4).sat().step(.08,.95))*(1-v).max(0)**1.25*(n2*.7+.45)*(v*22).sat()*.9
    d=t.nodes.new('ShaderNodeBsdfDiffuse');l=t.nodes.new('ShaderNodeBsdfTranslucent');d.inputs[0].default_value=l.inputs[0].default_value=(.85,.86,.88,1);x=t.nodes.new('ShaderNodeMixShader');t.links.new(d.outputs[0],x.inputs[1]);t.links.new(l.outputs[0],x.inputs[2]);em=t.nodes.new('ShaderNodeEmission');em.inputs[0].default_value=(.0060,.0064,.0068,1);ad=t.nodes.new('ShaderNodeAddShader');t.links.new(x.outputs[0],ad.inputs[0]);t.links.new(em.outputs[0],ad.inputs[1]);x=ad
    tr=t.nodes.new('ShaderNodeBsdfTransparent');y=t.nodes.new('ShaderNodeMixShader');t.links.new(al.k,y.inputs[0]);t.links.new(tr.outputs[0],y.inputs[1]);t.links.new(x.outputs[0],y.inputs[2]);t.links.new(y.outputs[0],t.nodes['Material Output'].inputs[0]);return m
def _at(t,n):
    a=t.nodes.new('ShaderNodeAttribute');a.attribute_name=n;return a.outputs['Fac']
def mat_tree():
    m,t,o=newmat('树');nz=nrm(t)[2];c,_,_,_,hold=attr(t,'col');oi=t.nodes.new('ShaderNodeObjectInfo');r=V(t,oi.outputs['Random']);n=noise(t,1.3,detail=3);bark=noise(t,3.,stretch=(3,3,.7),detail=2)
    f=nz.step(.15,.65)*(n+hold*.55+r*.18).step(.62,.92)*.85
    princ(t,o,Base_Color=mix(t,f,scale(t,c,bark*.7+r*.5+.45),SNOW),Roughness=.92);return m
def mat_park(i1,i2):
    m,t,o=newmat('公园雪地');uvn=t.nodes.new('ShaderNodeAttribute');uvn.attribute_name='uv'
    def img(i):
        n=t.nodes.new('ShaderNodeTexImage');n.image=i;n.extension='EXTEND';n.interpolation='Cubic' if i is i2 else 'Linear';t.links.new(uvn.outputs['Vector'],n.inputs[0]);s=t.nodes.new('ShaderNodeSeparateColor');t.links.new(n.outputs[0],s.inputs[0]);return [V(t,x) for x in s.outputs[:3]]
    road,path,lk=img(i1);lake=lk.step(.492,.514);pool,wear,wood=img(i2)
    n=noise(t,.16,detail=4);dr=noise(t,.045,detail=4,stretch=(1,.45,1));fn=noise(t,.8,detail=3)
    sn=scale(t,SNOW,(dr-.5)*.22+(n-.5)*.16+.93)
    sn=mix(t,wood*(n*.8+fn*.5).step(.50,.85)*.55,sn,(.17,.14,.11))
    sn=mix(t,wear*(fn*.6+n*.5).step(.32,.62)*.62,sn,(.43,.43,.45))
    c=mix(t,path*(.62+n*.3),sn,(.25,.24,.235));c=mix(t,road*(.70+(dr-.5)*.6).sat(),c,(.095,.093,.092))
    sw=noise(t,.020,detail=5,stretch=(1,.32,1),rough=.6);crk=noise(t,.05,detail=2);rim=1-(lk+(dr-.5)*.12).step(.54,.62);ice=(sw+n*.10).step(.50,.60)*(1-rim*.94)
    icec=mix(t,ice,mix(t,crk.step(.4,.65),(.010,.014,.018),(.034,.042,.048)),(.52,.54,.57));c=mix(t,lake,c,icec)
    b=princ(t,o,Base_Color=c,Roughness=(1-lake*(1-ice))*.70+.16)
    em=scale(t,c,pool*GAIN(t));em2=t.nodes.new('ShaderNodeVectorMath');em2.operation='MULTIPLY';t.links.new(em.k,em2.inputs[0]);em2.inputs[1].default_value=(.30,.146,.048);t.links.new(em2.outputs[0],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=1
    bump(t,b,(n*.7+dr*1.6+fn*.15+wear*fn*.5)*(1-lake*.94)-path*.35-road*.5,.55,.6);return m
def mat_cloud():
    m,t,o=newmat('云底');P=objco(t);X,Y,Z=xyz(t,P);d=(X*X+Y*Y)._m('SQRT')

    big=noise(t,.0016,detail=3,rough=.5);sm=noise(t,.0075,detail=6,rough=.58);cl=(big*.5+sm*.6).step(.34,.76)
    far=d.step(300,6000);south=(Y*-1).step(200,3200);lp=t.nodes.new('ShaderNodeLightPath');dif=V(t,lp.outputs['Is Diffuse Ray'])
    g=(far*.0024+far*south*.0026+.0006)*(big*.16+.92);g=g*(1-dif)+dif*AMBIENT*xyz(t,t.nodes.new('ShaderNodeNewGeometry').outputs['Incoming'])[2].abs().step(.07,.26)
    e=scale(t,mix(t,dif,mix(t,d.step(2500,6700),(.66,.83,1),(1,.78,.56)),(.66,.83,1)),g*GAIN(t));alb=mix(t,cl,(.30,.30,.305),(.62,.61,.60));b=t.nodes.new('ShaderNodeBsdfDiffuse');t.links.new(alb.k,b.inputs[0]);em=t.nodes.new('ShaderNodeEmission');t.links.new(e.k,em.inputs[0]);ad=t.nodes.new('ShaderNodeAddShader');t.links.new(b.outputs[0],ad.inputs[0]);t.links.new(em.outputs[0],ad.inputs[1])
    p=t.nodes.new('ShaderNodeBump');p.inputs['Distance'].default_value=14;p.inputs['Strength'].default_value=.6;t.links.new((big*1.2+sm*.8).k,p.inputs['Height']);t.links.new(p.outputs[0],b.inputs['Normal'])
    t.links.new(ad.outputs[0],t.nodes['Material Output'].inputs[0]);return m
def mat_car():
    m,t,o=newmat('车');c,_,_,_,sn=attr(t,'col');nz=nrm(t)[2];n=noise(t,1.6,detail=3);f=(sn>.985).max(nz.step(.5,.8)*(n+sn*.8-.6).step(.2,.4)*(sn>.05));princ(t,o,Base_Color=mix(t,f,c,SNOW),Roughness=f*.5+.32);return m
def mat_road():
    """render script"""
    m,t,o=newmat('路面');uvn=t.nodes.new('ShaderNodeAttribute');uvn.attribute_name='uv';u,v,_=xyz(t,uvn.outputs['Vector']);_,W,L,ln,sd=attr(t,'w1');x=u*W*100;y=v*L*10000
    lo=noise(t,1.,comb(t,y*.025,sd*40,0.),detail=2);wx=x+(lo-.5)*1.1;q=((wx-ln*50)/3.1).frac()*3.1-1.55
    n=noise(t,.55,detail=5,rough=.65);st=noise(t,1.,comb(t,x*2.2,y*.16,sd*30),detail=4,rough=.6);tr=1-((q.abs()-.78).abs()+(st-.5)*.55).step(.17,.46)
    ed=x.min(W*100-x);slu=((1-tr)*(st*.9+n*.75-.42).step(.16,.50)).max(1-(ed+(n-.5)*1.6).step(.5,1.5));pud=noise(t,.18,detail=3).step(.55,.66)*(1-slu)
    c=mix(t,slu,mix(t,n,(.010,.0105,.012),(.030,.030,.031)),mix(t,st,(.17,.165,.16),(.40,.40,.41)))
    r=slu*.52+(1-slu)*(1-pud)*(n*.22+.12)+.055;b=princ(t,o,Base_Color=c,Roughness=r);b.inputs['IOR'].default_value=1.38;bump(t,b,slu*(n*.6+.5)+n*.04,.06,.5);return m
def mat_beam():
    m,t,o=newmat('车灯光');uvn=t.nodes.new('ShaderNodeAttribute');uvn.attribute_name='uv';u,v,_=xyz(t,uvn.outputs['Vector']);f=(((u-.5)/(v*.32+.10))**2*-1).exp()*(1-v).max(0)**1.6*(v*9).sat();e=t.nodes.new('ShaderNodeEmission');t.links.new(scale(t,(.13,.115,.085),f*GAIN(t)).k,e.inputs[0]);tr=t.nodes.new('ShaderNodeBsdfTransparent');ad=t.nodes.new('ShaderNodeAddShader');t.links.new(e.outputs[0],ad.inputs[0]);t.links.new(tr.outputs[0],ad.inputs[1]);t.links.new(ad.outputs[0],t.nodes['Material Output'].inputs[0]);return m

WALL,GLASS,LAMP,STEAM,ROAD=0,1,2,3,4
Q_=[512.]
def raw_mesh(name,P,F,mats,smooth=False):
    P=np.round(np.asarray(P,np.float64).reshape(-1,3)*Q_[0]).astype(np.float32)/np.float32(Q_[0]);F=np.asarray(F,np.int32).reshape(-1,4);me=bpy.data.meshes.new('ext_雪夜_'+name);me.vertices.add(len(P));me.vertices.foreach_set('co',P.ravel());n=len(F)
    me.loops.add(n*4);me.loops.foreach_set('vertex_index',F.ravel());me.polygons.add(n);me.polygons.foreach_set('loop_start',np.arange(0,n*4,4,dtype=np.int32));me.update(calc_edges=True)
    for m in mats:me.materials.append(m)
    if smooth:me.polygons.foreach_set('use_smooth',np.ones(n,bool))
    return me
def put_col(me,C,dom='FACE'):
    C=np.clip(np.asarray(C,np.float32),0,1);me.attributes.new('col','BYTE_COLOR',dom).data.foreach_set('color',C.ravel())
def quads(name,P,W,mat,c):
    """render script"""
    n=len(P);P=np.round(P.astype(np.float64)*Q_[0]).astype(np.float32)/np.float32(Q_[0]);me=bpy.data.meshes.new('ext_雪夜_'+name);me.vertices.add(n);me.vertices.foreach_set('co',P[:,0].ravel())
    for i in(1,2,3):me.attributes.new(f'p{i}','FLOAT_VECTOR','POINT').data.foreach_set('vector',P[:,i].ravel())
    for k,w in W.items():me.attributes.new(k,'BYTE_COLOR' if k=='col' else 'FLOAT_COLOR','POINT').data.foreach_set('color',np.clip(w,0,8 if k!='col' else 1).astype(np.float32).ravel())
    me.materials.append(mat);o=bpy.data.objects.new(me.name,me);c.objects.link(o);COUNT[me.name]=n
    g,gi,go=gn(o,'面_'+name);L=g.links.new;N=g.nodes.new
    def st(geo,k,v,ty='FLOAT_VECTOR',dom='POINT'):
        q=N('GeometryNodeStoreNamedAttribute');q.data_type=ty;q.domain=dom;q.inputs['Name'].default_value=k;L(geo,q.inputs['Geometry']);L(v,next(x for x in q.inputs if x.name=='Value' and x.enabled));return q.outputs[0]
    def na_(k):q=N('GeometryNodeInputNamedAttribute');q.data_type='FLOAT_VECTOR';q.inputs[0].default_value=k;return next(x for x in q.outputs if x.enabled and x.name=='Attribute')
    pos=N('GeometryNodeInputPosition').outputs[0];geo=st(gi,'p0',pos);gr=N('GeometryNodeMeshGrid')
    for k,v in(('Size X',1.),('Size Y',1.),('Vertices X',2),('Vertices Y',2)):gr.inputs[k].default_value=v
    ad=N('ShaderNodeVectorMath');ad.operation='ADD';L(pos,ad.inputs[0]);ad.inputs[1].default_value=(.5,.5,0);sq=st(gr.outputs[0],'uv',ad.outputs[0]);m2=N('GeometryNodeMeshToPoints');L(geo,m2.inputs[0]);ip=N('GeometryNodeInstanceOnPoints');L(m2.outputs[0],ip.inputs['Points']);L(sq,ip.inputs['Instance']);rl=N('GeometryNodeRealizeInstances');L(ip.outputs[0],rl.inputs[0])
    u,v,_=xyz(g,na_('uv'));P_=[xyz(g,na_(f'p{i}')) for i in range(4)];w=[(1-u)*(1-v),u*(1-v),u*v,(1-u)*v];co=[w[0]*P_[0][a]+w[1]*P_[1][a]+w[2]*P_[2][a]+w[3]*P_[3][a] for a in range(3)]
    sp=N('GeometryNodeSetPosition');L(rl.outputs[0],sp.inputs['Geometry']);L(comb(g,*co),sp.inputs['Position']);geo=sp.outputs[0]
    for k in range(4):q=N('GeometryNodeRemoveAttribute');L(geo,q.inputs[0]);q.inputs['Name'].default_value=f'p{k}';geo=q.outputs[0]
    sf=N('GeometryNodeSetShadeSmooth');L(geo,sf.inputs[0]);sf.inputs['Shade Smooth'].default_value=False;sm=N('GeometryNodeSetMaterial');L(sf.outputs[0],sm.inputs['Geometry']);sm.inputs['Material'].default_value=mat;L(sm.outputs[0],go);return o
class Acc:
    def __init__(s):s.P=[[] for _ in range(5)];s.C=[];s.W=[[] for _ in range(5)];s.n=[0]*5
    def q(s,P,col=(.4,.4,.4,.6),m=WALL,w1=None,w2=None,w3=None):
        P=np.asarray(P,np.float32).reshape(-1,4,3);n=len(P)
        if not n:return
        s.P[m].append(P);s.n[m]+=n
        if m==WALL:s.C.append(np.broadcast_to(np.asarray(col,np.float32),(n,4)).astype(np.float32))
        else:s.W[m].append(np.stack([np.broadcast_to(np.asarray((0,0,0,0) if w is None else w,np.float32),(n,4)) for w in(w1,w2,w3)],1))
    def box(s,x0,x1,y0,y1,z0,z1,col,yaw=0,m=WALL,w1=None,taper=0,bot=False):
        a,b=x0+taper,x1-taper;c,d=y0+taper,y1-taper;v=np.array([[x0,y0,z0],[x1,y0,z0],[x1,y1,z0],[x0,y1,z0],[a,c,z1],[b,c,z1],[b,d,z1],[a,d,z1]],np.float32)
        if yaw:k=np.array([(x0+x1)/2,(y0+y1)/2]);cs,sn=math.cos(yaw),math.sin(yaw);q=v[:,:2]-k;v[:,0]=q[:,0]*cs-q[:,1]*sn+k[0];v[:,1]=q[:,0]*sn+q[:,1]*cs+k[1]
        F=[[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7],[4,5,6,7]]+([[3,2,1,0]] if bot else []);s.q(v[F],col,m,w1=w1)
    def cyl(s,x,y,z0,z1,r0,r1,col,n=12,cap=True,m=WALL,w1=None,vary=0):
        a=np.linspace(0,2*np.pi,n+1);c,sn=np.cos(a),np.sin(a);p=lambda r,z:np.stack([x+r*c,y+r*sn,np.full(n+1,z)],1);A,B=p(r0,z0),p(r1,z1);cc=np.tile(np.array(col,float),(n,1))
        if vary:cc[:,:3]*=R.uniform(1-vary,1+vary,(n,1))
        s.q(np.stack([A[:-1],A[1:],B[1:],B[:-1]],1),cc,m,w1=w1)
        if cap and r1>.02:k=np.broadcast_to(np.array([x,y,z1]),(n,3));s.q(np.stack([B[:-1],B[1:],k,k],1),col,m,w1=w1)
    def beam(s,a,b,r,col):
        a,b=np.array(a,float),np.array(b,float);d=b-a;d/=np.linalg.norm(d)+1e-9;u=np.cross(d,[0,0,1] if abs(d[2])<.9 else [1,0,0]);u/=np.linalg.norm(u);w=np.cross(d,u);k=[u*r,w*r,-u*r,-w*r];s.q([[a+k[i],a+k[(i+1)%4],b+k[(i+1)%4],b+k[i]] for i in range(4)],col)
    def make(s,tag,mats,c):
        for m,nm in enumerate(('墙','窗','灯头','汽','路面')):
            if not s.P[m]:continue
            P=np.concatenate(s.P[m]);n=len(P);W={}
            if m==WALL:W['col']=np.concatenate(s.C)
            else:
                w=np.concatenate(s.W[m]);w=w if m==LAMP else np.round(w*512)/512
                for i,k in enumerate(('w1','w2','w3')):
                    if m!=LAMP or not i:W[k]=w[:,i]
            o=quads(f'{nm}_{tag}',P,W,mats[m],c)
            if m in(GLASS,LAMP):
                for k,v in lights(1,False).items():o[k]=v
            if m==STEAM:o.visible_shadow=False;steam_time(o)
        s.P=[[] for _ in range(5)];s.C=[];s.W=[[] for _ in range(5)]
COUNT={}
A=Acc();LIGHTS=[];PARK_L=[];TR=[];CARS=[];PARKED=[];MOUND=[];VENTS=[]
def light(x,y,z,col,e,r=.15):LIGHTS.append((x,y,z,col,e,r))
SOD=(1,.47,.14);LED=(1,.66,.36);COOL=(.86,.93,1)

LIME,BUFF,TAN,RED,BROWN,GREY,WHITE,DKBR=(.42,.385,.32),(.33,.25,.165),(.36,.29,.21),(.17,.075,.052),(.12,.07,.052),(.27,.26,.245),(.44,.43,.40),(.10,.062,.046)
TEMPS=np.array([(1,.50,.18),(1,.58,.26),(1,.67,.36),(1,.77,.52),(1,.90,.78),(.80,1.,.90),(.42,.60,1.)]);TP=np.array([.15,.22,.23,.17,.14,.065,.025])
def style(col=None,**k):
    s=dict(col=col or pick(LIME,BUFF,TAN,RED,GREY,BUFF,TAN),bw=U(2.4,3.8),ww=U(.95,1.45),wh=U(1.5,1.95),fh=U(3.,3.5),sill=U(.7,.95),pair=R.random()<.4,lit=U(.20,.36),rec=U(.18,.34),band=int(R.integers(4,9)),pier=R.random()<.2,mun=U(0,1),gain=U(.7,1.3),blank=0.,ac=R.random()<.55,base=int(R.integers(2,4)),crown=R.random()<.6,hood=R.random()<.45,quoin=R.random()<.3);s.update(k)
    c=np.array(s['col'])*U(.78,1.12)*R.uniform(.96,1.04,3);s['col']=tuple(c);s['trim']=tuple(np.array(LIME)*U(.75,1.05)) if R.random()<.7 else tuple(c*1.15);return s
def facade(o,n,L,z0,z1,s,lod):
    """render script"""
    n=np.array([*n,0.]);t=np.array([-n[1],n[0],0.]);o=np.array([o[0],o[1],0.]);k=np.array([0,0,1.]);col=(*s['col'],.55);H=z1-z0;mid=o+t*L/2
    P=lambda a,z,d:o+t*np.asarray(a)[...,None]+k*np.asarray(z)[...,None]-n*np.asarray(d)[...,None]
    def quad(a0,a1,b0,b1,d0,d1=None,d2=None,d3=None):
        d1=d0 if d1 is None else d1;d2=d0 if d2 is None else d2;d3=d0 if d3 is None else d3;z=np.zeros_like(a0+b0+0.);return np.stack([P(a0+z,b0+z,d0+z),P(a1+z,b0+z,d1+z),P(a1+z,b1+z,d2+z),P(a0+z,b1+z,d3+z)],-2)
    v=mid+k*z1-EYE
    if n@v>25. or H<2.2 or L<2:A.q(quad(np.array([0.]),np.array([L]),np.array([z0]),np.array([z1]),0.),col);return
    nb=max(1,int(round(L/s['bw'])));nf=max(1,int(round(H/s['fh'])));bw=L/nb;fh=H/nf;j,i=np.meshgrid(np.arange(nf),np.arange(nb),indexing='ij');i=i.ravel();j=j.ravel();N=len(i);rb=np.random.default_rng(int(abs(o[0]*31+o[1]*77+z0*13+n[0]*5+n[1]*11)*10)%2**31)
    has=np.ones(N,bool)
    if s['blank']:has=rb.random(nb)[i]>s['blank']
    grounded=abs(z0-G)<.5;stone=(j<s['base'])&grounded|((j>=nf-1)&s['crown']&(nf>7));C=np.where(stone[:,None],np.array([*s['trim'],.55]),np.array(col))
    a0=i*bw;b0=z0+j*fh
    if (~has).any():
        for q in np.flatnonzero(~has[:nb]):A.q(quad(np.array([q*bw]),np.array([(q+1)*bw]),np.array([z0]),np.array([z1]),0.),col)
    i,j,a0,b0,C=i[has],j[has],a0[has],b0[has],C[has];N=len(i)
    if not N:return
    small=rb.random(nb)<.2;cw=np.minimum(np.where(small,s['ww']*.62,s['ww']*rb.uniform(.95,1.45,nb)),bw*.78)[i];cs=np.where(cw<s['ww']*.7,s['sill']+.3,s['sill']);off=(rb.random(nb)-.5)[i]*(bw-cw)*.35
    if s['pair']:off=np.where(i%2==0,1,-1)*(bw-cw)*.32
    wa=a0+(bw-cw)/2+off;wb=wa+cw;ha=b0+np.minimum(cs,fh*.3);hb=np.minimum(ha+s['wh'],b0+fh-.3);r=s['rec'] if lod else -.02;z=0.
    if lod:
        A.q(quad(a0,wa,b0,b0+fh,0.),C);A.q(quad(wb,a0+bw,b0,b0+fh,0.),C);sp=C*np.array([.86,.86,.86,1]) if s['pier'] else C;A.q(quad(wa,wb,b0,ha,0.),sp);A.q(quad(wa,wb,hb,b0+fh,0.),sp)
        A.q(quad(wa,wb,ha,ha,0.,0.,r,r),(*s['trim'],.95));A.q(quad(wa,wa,ha,hb,0.,r,r,0.),C);A.q(quad(wb,wb,ha,hb,r,0.,0.,r),C)
    else:
        for q in range(nf):A.q(quad(np.array([0.]),np.array([L]),np.array([z0+q*fh]),np.array([z0+(q+1)*fh]),0.),col if not(q<s['base'] and grounded) else (*s['trim'],.55))
    if lod>1:
        tr=(*s['trim'],.9);A.q(quad(wa,wb,hb,hb,r,r,0.,0.),C);A.q(quad(wa-.1,wb+.1,ha-.15,ha,-.09),tr);A.q(quad(wa-.1,wb+.1,ha,ha,-.09,-.09,.03,.03),(.8,.82,.85,1.))
        if s['hood']:h=(j%3!=1);A.q(quad(wa-.18,wb+.18,hb+.02,hb+.30,-.10)[h],tr);A.q(quad(wa-.18,wb+.18,hb+.30,hb+.30,-.10,-.10,0.,0.)[h],(*s['trim'],1.))
        else:A.q(quad(wa-.12,wb+.12,hb,hb+.24,-.02),tr)
        if s['quoin'] and L>6:
            for e in(0.,L-.55):y=np.arange(z0,z1-.4,.8);A.q(quad(np.full(len(y),e),np.full(len(y),e+.55),y,y+.42,-.04),tr)

    g=rb.integers(1,5);gid=(j*977+(i+j%3)//max(g,1));_,gi=np.unique(gid,return_inverse=True);ng=gi.max()+1;rb=np.random.default_rng(int(abs(o[0]*31+o[1]*77+z0*13+n[0]*5+n[1]*11)*10)%2**31+5)
    lit=(rb.random(ng)<s['lit']*1.12)[gi]&(rb.random(N)<.86);T=TEMPS[rb.choice(7,ng,p=TP)][gi]*rb.uniform(.9,1.1,(N,3));lev=np.array([.055,.14,.30,.62,1.35])[rb.choice(5,ng,p=[.24,.28,.27,.15,.06])];e=lev[gi]*np.exp(rb.normal(0,.42,N))*s['gain'];e=np.clip(e,.02,2.2)
    if nb>5 and rb.random()<.35:st=(i==rb.integers(nb));lit=lit|(st&(rb.random(N)<.9));T[st]=(1,.78,.50);e[st]=.20*s['gain']
    kd=rb.random(N);kd=np.where(rb.random(N)<(.05 if lod else .03),.95,kd*.80);grp=np.zeros(N);x=rb.random(N);grp=np.where((x<.05)&lit,9/16,grp);T[grp>.5]=(.42,.60,1.);e=np.where(grp>.5,.30,e)
    ch=rb.random(N)<.030;grp=np.where(ch,rb.integers(1,NW+1,N)/16,grp);on=lit|ch
    w1=np.concatenate([T*(e*on)[:,None]*1.25,grp[:,None]*on[:,None]],1);rr=rb.random(N)*.85;cl=np.where(rr<.60,rb.uniform(.05,.38,N),0);cr=np.where((rr<.50)|(rr>.9),rb.uniform(.05,.38,N),0);cl=np.where(rr<.10,1.,cl);sh=np.where(rb.random(N)<.46,rb.choice([.10,.18,.27,.38,.52,.66,.86],N),0.);tilt=rb.normal(0,.007,(N,4)) if lod else np.zeros((N,4))
    A.q(quad(wa,wb,ha,hb,r+tilt[:,0],r+tilt[:,1],r+tilt[:,2],r+tilt[:,3]),m=GLASS,w1=w1,w2=np.stack([cl,cr,sh,rb.random(N)],1),w3=np.stack([wb-wa,hb-ha,kd,np.clip(s['mun']+rb.normal(0,.05,N),0,1)],1))
    if s['ac'] and lod>1:
        for q in np.flatnonzero((rb.random(N)<.10)&(cw>.8)):c=P(np.array([(wa[q]+wb[q])/2]),np.array([ha[q]]),np.array([-.12]))[0];A.box(c[0]-.32,c[0]+.32,c[1]-.32,c[1]+.32,c[2],c[2]+.40,(.38,.37,.34,1.));A.box(c[0]-.3,c[0]+.3,c[1]-.3,c[1]+.3,c[2]+.4,c[2]+.47,(.8,.82,.85,1),taper=.05)
    def strip(za,zb,d,c):
        a,b=np.array([-d]),np.array([L+d]);za,zb=np.array([za]),np.array([zb]);A.q(quad(a,b,za,zb,-d),(*c,.9));A.q(quad(a,b,zb,zb,-d,-d,0.,0.),(*c,1. if lod>1 else .95));A.q(quad(a,b,za,za,0.,0.,-d,-d),(*c,.5))
    if lod:
        for f in range(1,nf):
            if (f==s['base'] and grounded) or (f>s['base'] and f%s['band']==0) or (f==nf-1 and s['crown']):strip(z0+f*fh-.22,z0+f*fh+.16,.18,s['trim'])
        if s['pier'] and nb>2:
            for q in range(0,nb+1):x=np.array([min(max(q*bw-.25,0),L-.5)]);A.q(quad(x,x+.5,np.array([z0]),np.array([z1]),-.24),col);A.q(quad(x,x,np.array([z0]),np.array([z1]),0.,-.24,-.24,0.),col);A.q(quad(x+.5,x+.5,np.array([z0]),np.array([z1]),-.24,0.,0.,-.24),col)
def cap(a,b,z,w,h):
    """render script"""
    a,b=np.array(a,float),np.array(b,float);L=np.linalg.norm(b-a)
    if L<.5:return
    n=max(2,int(L/.9));u=(b-a)/L;v=np.array([-u[1],u[0]]);s=np.linspace(0,L,n+1);ph=R.uniform(0,9,4);H=h*(.72+.22*np.sin(s*.9+ph[0])+.16*np.sin(s*2.3+ph[1])+.12*np.sin(s*5.1+ph[2]))*np.clip(np.minimum(s,L-s)/.5+.25,0,1);H=np.where(R.random(n+1)<.05,H*.25,H);W=w/2*(1+.12*np.sin(s*1.7+ph[3]))
    c=a+u*s[:,None];rows=[np.column_stack([c+v*(W*k)[:,None],z+H*q]) for k,q in((-1.,0),(-.98,.55),(-.45,1.),(.40,.93),(.96,.45),(1.,0))]
    for p,q in zip(rows[:-1],rows[1:]):A.q(np.stack([p[:-1],q[:-1],q[1:],p[1:]],1)[:,::-1],(.8,.82,.85,1.))
def bank(a,b):
    """render script"""
    a,b=np.array(a,float),np.array(b,float);L=np.linalg.norm(b-a)
    if L<1.5:return
    far=np.linalg.norm((a+b)/2-EYE[:2]);n=max(3,int(L/(.8 if far<330 else 1.6 if far<700 else 4.)));u=(b-a)/L;v=np.array([-u[1],u[0]]);s=np.linspace(0,L,n+1);h=(U(.30,.60)*(1+.22*np.sin(s*1.3+U(0,6))+.16*np.sin(s*3.1+U(0,6)))+R.normal(0,.05,n+1))*np.clip(np.minimum(s,L-s)/.9+.12,0,1);w=(U(.55,.95)+R.normal(0,.07,n+1))*np.clip(np.minimum(s,L-s)/1.2+.35,0,1);c=a+u*s[:,None]+v*R.normal(0,.08,(n+1,1))
    rows=[np.column_stack([c+v*((w*k)+R.normal(0,.05,n+1))[:,None],G+.01+h*q]) for k,q in((-1.,0),(-.62,.72),(-.05,1.),(.55,.66),(1.,0))]
    for i,(p,q) in enumerate(zip(rows[:-1],rows[1:])):g=R.uniform(.20,.46,(n,1))*(.8 if i in(0,3) else 1.15);A.q(np.stack([p[:-1],q[:-1],q[1:],p[1:]],1)[:,::-1],np.concatenate([g,g*.985,g*.96,np.full((n,1),.30)],1))
def mass(x0,x1,y0,y1,z0,z1,s,lod,sides=None,cornice=.6,parapet=1.1,roof=True,back=None):
    zt=z1+parapet;sd=sides or s;facade((x1,y0),(1,0),y1-y0,z0,z1,back or s,lod);facade((x0,y1),(-1,0),y1-y0,z0,z1,s,lod);facade((x0,y0),(0,-1),x1-x0,z0,z1,sd,lod);facade((x1,y1),(0,1),x1-x0,z0,z1,sd,lod)
    if not roof:return
    c=(*s['col'],.6);w=.34;tr=(*s['trim'],.95);A.q([[(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]],(*pick((.05,.05,.05),(.10,.095,.09),(.13,.125,.12)),U(.66,.97)))
    for a in((x0,x1,y0,y0+w),(x0,x1,y1-w,y1),(x0,x0+w,y0+w,y1-w),(x1-w,x1,y0+w,y1-w)):A.box(*a,z1-.02,zt,c)
    if lod>1:
        for a in((x0-.05,x1+.05,y0-.05,y0+w+.05),(x0-.05,x1+.05,y1-w-.05,y1+.05),(x0-.05,x0+w+.05,y0+w,y1-w),(x1-w-.05,x1+.05,y0+w,y1-w)):A.box(*a,zt,zt+.12,tr)
        h=U(.12,.30);cap((x0,y0+w/2),(x1,y0+w/2),zt+.12,w*1.1,h);cap((x0,y1-w/2),(x1,y1-w/2),zt+.12,w*1.1,h);cap((x0+w/2,y0+w),(x0+w/2,y1-w),zt+.12,w*1.1,h);cap((x1-w/2,y0+w),(x1-w/2,y1-w),zt+.12,w*1.1,h)
        if (x1-x0)*(y1-y0)>70:
            q=U(1.2,3);n=max(3,int((y1-y0)/1.5));y=np.linspace(y0+w,y1-w,n+1);h=.55*np.abs(np.sin(y*.5+U(0,6)))+.12;P1=np.stack([np.full(n+1,x0+w),y,z1+h],1);P2=np.stack([x0+w+q*(.7+.3*np.sin(y)),y,np.full(n+1,z1+.02)],1);A.q(np.stack([P1[:-1],P2[:-1],P2[1:],P1[1:]],1),(.8,.82,.85,1))
    if cornice and lod:
        d=cornice
        for sg,X in((1,x1),(-1,x0)):
            for q,(zA,zB) in((1.,(z1-.42,z1+.10)),(.62,(z1-.75,z1-.42)),(.30,(z1-1.15,z1-.75))):a=(X-.01,X+d*q) if sg>0 else (X-d*q,X+.01);A.box(*a,y0-d*q*.5,y1+d*q*.5,zA,zB,tr,bot=True)
            if lod>1:
                y=np.arange(y0+.2,y1-.3,1.05)
                for v in y:a=(X,X+d*.85) if sg>0 else (X-d*.85,X);A.box(*a,v,v+.3,z1-.72,z1-.42,(*s['trim'],.4),bot=True)
                cap((X+sg*d*.5,y0),(X+sg*d*.5,y1),z1+.10,d*.85,.16)
        for sg,Y in((1,y1),(-1,y0)):a=(Y,Y+d*.8) if sg>0 else (Y-d*.8,Y);A.box(x0,x1,*a,z1-.42,z1+.10,tr,bot=True)
def tank(x,y,z,s=1.,lod=2):
    """render script"""
    r,h,l=1.75*s*U(.88,1.15),3.4*s*U(.9,1.15),U(2.4,5.5);w=(*pick((.10,.068,.045),(.15,.12,.095),(.07,.056,.047)),.9);st=(.045,.040,.040,.8);X=lambda q,f=.85:(x+r*f*math.cos(q),y+r*f*math.sin(q));yaw=U(0,1.5)
    for a in range(4):
        q=yaw+a*math.pi/2;b=q+math.pi/2;A.box(X(q)[0]-.09,X(q)[0]+.09,X(q)[1]-.09,X(q)[1]+.09,z,z+l,st);A.beam((*X(q),z+l*.5),(*X(b),z+l*.5),.05,st)
        for zz in(0,.5):A.beam((*X(q),z+l*zz+.1),(*X(b),z+l*(zz+.5)-.1),.03,st);A.beam((*X(b),z+l*zz+.1),(*X(q),z+l*(zz+.5)-.1),.03,st)
    for q in np.linspace(-.8,.8,5):A.box(x+q*r-.08,x+q*r+.08,y-r,y+r,z+l,z+l+.22,st,bot=True)
    n=26 if lod>1 else 12;A.cyl(x,y,z+l+.22,z+l+.30,r*1.04,r*1.04,w,n);A.cyl(x,y,z+l+.30,z+l+h,r,r*.94,w,n,vary=.28)
    for f in(.08,.16,.26,.38,.52,.68,.86):A.cyl(x,y,z+l+.3+h*f*.9,z+l+.35+h*f*.9,r*(1.012-.06*f),r*(1.012-.06*f),st,n,False)
    zc=z+l+h;A.cyl(x,y,zc-.05,zc,r*1.10,r*1.10,(.09,.08,.075,.9),n);A.cyl(x,y,zc,zc+r*.55,r*1.10,.10,(.10,.09,.085,1.),n);A.cyl(x,y,zc+r*.5,zc+r*.72,.16,.10,(.12,.12,.12,1.),8)
    a=yaw+.6;p=(x+r*1.10*math.cos(a),y+r*1.10*math.sin(a))
    if lod>1:
        for q in(-.2,.2):A.beam((p[0]-q*math.sin(a),p[1]+q*math.cos(a),z),(p[0]-q*math.sin(a),p[1]+q*math.cos(a),zc+.4),.022,st)
        for zz in np.arange(z+.3,zc,.33):A.beam((p[0]+.2*math.sin(a),p[1]-.2*math.cos(a),zz),(p[0]-.2*math.sin(a),p[1]+.2*math.cos(a),zz),.014,st)
    A.cyl(x+U(-.3,.3),y+U(-.3,.3),z,z+l+.2,.16,.16,(.30,.29,.27,.4),8,False)
def steam(x,y,z,s=None):
    s=s or U(5,11);VENTS.append((x,y,z));d=np.array([-(y-EYE[1]),x-EYE[0],0.]);d/=np.linalg.norm(d)
    if d[1]>0:d=-d
    p=np.array([x,y,z]);a=p-d*s*.16;A.q([[a,a+d*s,a+d*s+[0,0,s*1.05],a+[0,0,s*1.05]]],m=STEAM,w2=(0,0,0,R.random()))
def rail(x0,x1,y0,y1,z,c=(.03,.03,.03,.4)):
    for p,q in(((x0,y0),(x1,y0)),((x1,y0),(x1,y1)),((x1,y1),(x0,y1)),((x0,y1),(x0,y0))):
        for h in(.5,1.05):A.beam((*p,z+h),(*q,z+h),.022,c)
        L=math.dist(p,q)
        for f in np.linspace(0,1,max(2,int(L/1.4)+1)):x,y=p[0]+(q[0]-p[0])*f,p[1]+(q[1]-p[1])*f;A.beam((x,y,z),(x,y,z+1.05),.022,c)
def clutter(x0,x1,y0,y1,z,s,lod,lamp=True):
    """render script"""
    W,D=x1-x0,y1-y0;m=1.
    if W<3.5 or D<3.5:return
    rx=lambda w:U(x0+m,max(x0+m+.01,x1-m-w));ry=lambda w:U(y0+m,max(y0+m+.01,y1-m-w));area=W*D;big=area>240
    if big:
        w,d,h=min(W*.45,U(6,11)),min(D*.45,U(6,13)),U(3.2,6.5);x,y=rx(w),ry(d);b=style(tuple(np.array(s['col'])*.92),lit=.10,blank=.55,ac=False,hood=False,quoin=False,base=0);mass(x,x+w,y,y+d,z,z+h,b,lod,cornice=0,parapet=U(.3,.9))
        if R.random()<.8:tank(x+w/2+U(-1,1),y+d/2+U(-1,1),z+h,lod=lod)
        if R.random()<.35:tank(rx(4)+2,ry(4)+2,z,lod=lod)
        if R.random()<.7:A.beam((x+.5,y+.5,z+h),(x+.5,y+.5,z+h+U(3,7)),.03,(.1,.1,.1,.5))
    elif R.random()<(.14 if area<130 else .45):tank(U(x0+2.4,max(x0+2.5,x1-2.4)),U(y0+2.4,max(y0+2.5,y1-2.4)),z,.85,lod)
    w,d,bh=2.4,U(3,4.4),U(2.5,3.1);x,y=rx(w),ry(d);A.box(x,x+w,y,y+d,z,z+bh,(*[c*.9 for c in s['col']],.9));A.box(x-.1,x+w+.1,y-.1,y+d+.1,z+bh,z+bh+.14,(*s['trim'],.95));A.box(x+w,x+w+.04,y+.6,y+1.5,z+.1,z+2.1,(.07,.075,.075,0))
    if lamp and R.random()<.30:c=pick(SOD,LED,LED,COOL);A.box(x+w+.05,x+w+.2,y+.9,y+1.15,z+2.25,z+2.38,0,m=LAMP,w1=(*[q*.35 for q in c],0));lod>1 and light(x+w+.7,y+1,z+2.3,c,U(3,9))
    if lod<2:
        for _ in range(int(R.integers(1,4))):ox,oy=rx(2),ry(2);A.box(ox,ox+U(1,3),oy,oy+U(1,3),z,z+U(.8,2),(.25,.25,.25,.9))
        return
    for _ in range(int(min(12,area/50)*U(.5,1.3))):
        ox,oy=rx(4),ry(1.2);c=U(.22,.42)
        for q in range(int(R.integers(1,4))):
            a=ox+q*1.25
            if a+1<x1-.5:h=U(.75,1.);A.box(a,a+.95,oy,oy+.9,z+.25,z+.25+h,(c,c,c*.97,.5));A.box(a+.03,a+.92,oy+.03,oy+.87,z+.25+h,z+.25+h+U(.05,.16),(.8,.82,.85,1),taper=.07);A.box(a+.05,a+.15,oy,oy+.9,z,z+.25,(.05,.05,.05,0));A.box(a+.8,a+.9,oy,oy+.9,z,z+.25,(.05,.05,.05,0))
    if area>150:
        for _ in range(int(R.integers(1,3))):
            ox,oy=rx(5),ry(2.4);h=U(1.4,2.2);c=U(.24,.38);e=ox+U(3,5);A.box(ox,e,oy,oy+2.2,z+.4,z+.4+h,(c,c,c,.7));q=ox
            while q<e-.1:A.box(q,q+.04,oy-.02,oy+2.22,z+.4,z+.42+h,(c*.6,)*3+(.3,));q+=1.1
            A.cyl(ox+1.1,oy+1.1,z+.4+h,z+.7+h,.75,.75,(c*.8,)*3+(.2,),16);A.cyl(ox+1.1,oy+1.1,z+.7+h,z+.71+h,.68,.68,(.03,.03,.03,0),16);a=ox-U(1.5,4);A.box(a,ox,oy+.7,oy+1.4,z+.6,z+1.3,(c*1.1,)*3+(.8,));A.box(a,a+.7,oy+.7,oy+1.4,z,z+.6,(c*1.1,)*3+(.3,))
            if R.random()<.45:steam(ox+1.1,oy+1.1,z+.7+h,U(6,11))
    for _ in range(int(area/90)):
        ox,oy=rx(8),ry(6);L=U(3,8);c=U(.08,.24);v=R.random()<.5;A.box(ox,min(ox+(L if v else .2),x1-.5),oy,min(oy+(.2 if v else L),y1-.5),z+.18,z+.38,(c,c,c,.85))
    for _ in range(int(area/60)):
        n=9;a=np.linspace(0,2*np.pi,n+1);ox,oy=rx(1),ry(1);q=U(.35,1.5)*R.uniform(.6,1.2,n+1);q[-1]=q[0];P=np.stack([np.clip(ox+q*np.cos(a),x0+.4,x1-.4),np.clip(oy+q*np.sin(a),y0+.4,y1-.4),np.full(n+1,z+.02)],1);k=np.broadcast_to([ox,oy,z+.02],(n,3));A.q(np.stack([P[:-1],P[1:],k,k],1),(.035,.035,.036,0.))
    if R.random()<.55:
        px,py=x+w+.6,y+1;tx,ty=rx(1),ry(1);n=int(math.dist((px,py),(tx,ty))/.68)
        for q in range(n):f=q/max(1,n);a,b=px+(tx-px)*f+.12*(-1)**q+.4*math.sin(f*5),py+(ty-py)*f+.4*math.sin(f*4)+.10*(-1)**q;A.box(a-.14,a+.14,b-.08,b+.08,z+.015,z+.022,(.30,.30,.32,0))
    if area>220:q=U(.3,.7);A.box(x0+W*q,x0+W*q+.35,y0+.3,y1-.3,z,z+.9,(*s['col'],.9));cap((x0+W*q+.17,y0+.4),(x0+W*q+.17,y1-.4),z+.9,.36,.2)
    for _ in range(int(R.integers(1,4))):
        w,d=U(1,2.6),U(1.2,3);ox,oy=rx(w),ry(d);lit=R.random()<.2;A.box(ox,ox+w,oy,oy+d,z,z+.35,(.16,.16,.16,.9));A.box(ox+.08,ox+w-.08,oy+.08,oy+d-.08,z+.35,z+.6,(.05,.055,.06,.70),taper=.25,m=LAMP if lit else WALL,w1=(.022,.014,.007,0))
    for _ in range(int(R.integers(3,8)+area/60)):ox,oy=rx(.3),ry(.3);h=U(.4,1.6);A.cyl(ox,oy,z,z+h,.08,.08,(.14,.13,.125,1.),7);A.cyl(ox,oy,z+h,z+h+.16,.16,.13,(.17,.17,.17,1.),7)
    for _ in range(int(R.integers(0,3))):
        ox,oy=rx(1),ry(1);A.cyl(ox,oy,z,z+.7,.28,.28,(.25,.25,.25,.5),10,False);A.cyl(ox,oy,z+.7,z+1.,.52,.46,(.28,.28,.28,.5),12);A.cyl(ox,oy,z+1.,z+1.2,.46,.12,(.28,.28,.28,1.),12)
        if R.random()<.16:steam(ox,oy,z+1.,U(4,8))
    for _ in range(int(R.integers(1,3))):
        yy=pick(y0+.05,y1-1.);ox=rx(1.6);h=U(1.8,3.6);w=U(1,1.9);A.box(ox,ox+w,yy,yy+.95,z,z+h,(*[c*.8 for c in s['col']],.5));A.box(ox-.08,ox+w+.08,yy-.08,yy+1.03,z+h-.25,z+h,(*s['trim'],1.))
        for q in range(int(w/.5)):A.cyl(ox+.3+q*.5,yy+.45,z+h,z+h+.55,.15,.13,(.20,.09,.055,1.),9)
        if R.random()<.16:steam(ox+.5,yy+.4,z+h+.5)
    if R.random()<.25 and area>90:
        ox,oy=rx(5),ry(4);a,b=min(ox+5,x1-.6),min(oy+4,y1-.6);A.box(ox,a,oy,b,z,z+.15,(.13,.09,.06,.75));rail(ox,a,oy,b,z+.15)
        for q in range(4):p,r=U(ox+.3,a-.6),oy+pick(.2,(b-oy)-.7);A.box(p,p+.5,r,r+.5,z+.15,z+.65,(.12,.07,.05,1.));[A.beam((p+.25,r+.25,z+.6),(p+.25+U(-.5,.5),r+.25+U(-.5,.5),z+U(1.2,2.2)),.012,(.05,.035,.025,.3)) for _ in range(7)]
def fire_escape(x,y0,z0,z1,fh):
    c=(.022,.020,.020,.75);z=z0+fh;k=0
    while z<z1-1:
        A.box(x,x+1.15,y0,y0+3.4,z,z+.05,c,bot=True)
        for q in(.5,1.):
            for a,b in(((x+1.15,y0,z+q),(x+1.15,y0+3.4,z+q)),((x,y0,z+q),(x+1.15,y0,z+q)),((x,y0+3.4,z+q),(x+1.15,y0+3.4,z+q))):A.beam(a,b,.022,c)
        for q in np.linspace(0,3.4,14):A.beam((x+1.15,y0+q,z),(x+1.15,y0+q,z+1),.012,c)
        cap((x+1.0,y0+.1),(x+1.0,y0+3.3),z+.05,.28,.10);a,b=(y0+.4,y0+3) if k%2 else (y0+3,y0+.4)
        if z+fh<z1-1:
            for q in(.35,.85):A.beam((x+q,a,z),(x+q,b,z+fh),.035,c)
            for q in np.linspace(.05,.95,10):A.box(x+.35,x+.85,a+(b-a)*q-.1,a+(b-a)*q+.1,z+fh*q,z+fh*q+.03,(.025,.025,.025,1.))
        else:
            for q in(.4,.8):A.beam((x+q,y0+3.,z),(x+q-.2,y0+3.,z1+1.6),.02,c)
        z+=fh;k+=1
def apartment(x0,x1,y0,y1,fl,lod,base=G,col=None,st=None,setb=None):
    s=st or style(col);fh=s['fh'];z=base;h=fl*fh;sd=dict(s,blank=.5 if R.random()<.5 else 0.)
    if setb is None:setb=int(R.choice([0,1,2,3],p=[.36,.30,.22,.12]))
    z1=z+h-setb*1.6*fh;mass(x0,x1,y0,y1,z,z1,s,lod,sd)
    if lod and y1-y0>18 and R.random()<.5:
        w=U(4.5,7);ss=dict(s,quoin=True)
        for a in(y0,y1-w):facade((x0-.45,a+w),(-1,0),w,z,z1,ss,lod);facade((x1+.45,a),(1,0),w,z,z1,ss,lod);[A.box(X0,X1,a,a+w,z1-1.2,z1+1.5,(*s['trim'],.9)) for X0,X1 in((x0-.8,x0+.3),(x1-.3,x1+.8))];[A.q([[(X,b,z),(Y,b,z),(Y,b,z1),(X,b,z1)]],(*s['col'],.5)) for b in(a,a+w) for X,Y in((x0-.45,x0),(x1,x1+.45))]
    if setb==0:clutter(x0,x1,y0,y1,z1,s,lod)
    X0,X1,Y0,Y1=x0,x1,y0,y1
    for i in range(setb):
        if lod>1:
            for q in range(5):a=U(y0+1,y1-2);A.box(X1-1.3,X1-.75,a,a+.8,z1,z1+U(.5,.8),(.07,.06,.05,1.));[A.beam((X1-1.,a+.4,z1+.6),(X1-1.+U(-.4,.4),a+.4+U(-.4,.4),z1+U(1.3,2.4)),.012,(.05,.035,.025,.3)) for _ in range(8)]
        z=z1;x0+=U(1.5,4.5);x1-=U(2.,5);y0+=U(1.,5);y1-=U(1.,5);z1=z+pick(1,2,2,3)*fh
        if x1-x0<7 or y1-y0<7:break
        mass(x0,x1,y0,y1,z,z1,s,lod,s,cornice=.35)
        if i==setb-1:clutter(x0,x1,y0,y1,z1,s,lod)
    return s
def townhouse(x0,x1,y0,y1,front,lod):
    fl=int(R.choice([4,5,5,5,6]));s=style(pick(BROWN,BROWN,LIME,RED,LIME,GREY,WHITE,DKBR),bw=(x1-x0)/3.,ww=U(.95,1.15),wh=U(1.6,2.1),fh=U(3.2,3.7),pair=False,pier=False,base=1,crown=False,quoin=False);h=fl*s['fh'];b=y0+(0 if front<0 else U(0,3));e=y1-(0 if front>0 else U(0,3));z1=G+h
    mass(x0,x1,b,e,G,z1,dict(s,blank=1.,col=tuple(np.array(pick(RED,TAN,GREY,DKBR))*.8)),lod,s,cornice=0,parapet=U(.4,1.));f=e if front>0 else b
    A.box(x0,x1,f-(0 if front>0 else .7),f+(.7 if front>0 else 0),z1-.7,z1+.1,(*s['trim'],.9),bot=True)
    if R.random()<.35:
        A.box(x0+.02,x1-.02,b+.1,e-.1,z1,z1+2.9,(.055,.055,.06,.75),taper=1.1);q=f-front*.9
        for a in(x0+(x1-x0)*.28,x0+(x1-x0)*.72):A.box(a-.6,a+.6,min(q,q-front*1.6),max(q,q-front*1.6),z1+.4,z1+2.2,(*s['trim'],.9));A.box(a-.75,a+.75,min(q+front*.1,q-front*1.7),max(q+front*.1,q-front*1.7),z1+2.2,z1+2.6,(.06,.06,.065,1),taper=.2)
        for a in(x0+.1,x1-1.):A.box(a,a+.9,ym_(b,e)-.8,ym_(b,e)+.8,z1,z1+4.4,(*[c*.8 for c in RED],.8))
    elif R.random()<.13:
        A.box(x0+.4,x1-.4,b+4,e-5,z1,z1+2.7,(.22,.22,.22,.95));L=e-b-9.6
        if L>2:w=(.45,.27,.12,0) if R.random()<.5 else (0,0,0,0);A.q([[(x1-.38,b+4.3,z1+.4),(x1-.38,e-5.3,z1+.4),(x1-.38,e-5.3,z1+2.3),(x1-.38,b+4.3,z1+2.3)]],m=GLASS,w1=w,w2=(0,.2,.1,R.random()),w3=(L,1.9,0,1))
    else:clutter(x0,x1,b,e,z1,s,lod)
ym_=lambda a,b:(a+b)/2
def lamp(x,y,z=G,h=9,e=170,c=SOD,arm=(0,0),r=.2,g=.8,real=True):
    st=(.04,.04,.04,.3);A.cyl(x,y,z,z+h,.10,.055,st,6,False);X,Y=x+arm[0],y+arm[1]
    if arm!=(0,0):A.beam((x,y,z+h),(X,Y,z+h+.25),.04,st)
    A.cyl(X,Y,z+h-.02,z+h+.18,r,r*.7,0,8,m=LAMP,w1=(*[q*g for q in c],0))
    if real:light(X,Y,z+h-.25,c,e)

SPEC=dict(
 elm   =(20,.26,(7,7,6,5,4),(.42,.55,.7,.8,.8),(1.15,.52,.52,.55,.55),(.10,.02,-.02,-.10,-.16),.12,(.055,.045,.036),0),
 plane =(21,.30,(8,6,6,5,4),(.75,.75,.8,.8,.8),(.85,.52,.52,.5,.5),(.10,.06,.04,0,0),.17,(.17,.155,.125),0),
 oak   =(17,.22,(9,7,6,5,4),(1.05,.85,.85,.85,.9),(.82,.50,.50,.5,.45),(.06,.08,.05,.04,0),.24,(.050,.040,.033),0),
 pinoak=(18,.12,(26,6,5,4,3),(1.25,.7,.75,.8,.8),(.36,.45,.5,.5,.5),(.0,-.02,0,0,0),.10,(.045,.038,.032),1),
 locust=(16,.28,(7,6,5,5,4),(.70,.9,.9,.9,.9),(.90,.55,.55,.5,.5),(.08,.05,.06,.05,0),.28,(.046,.040,.036),0),
 beech =(16,.10,(20,7,6,5,3),(1.15,.75,.8,.8,.8),(.55,.48,.5,.5,.5),(.03,.05,.03,0,0),.14,(.135,.130,.122),1),
 willow=(13,.24,(8,7,7,6,3),(.85,.8,.7,.6,.4),(.85,.55,.7,.9,.8),(.08,-.05,-.28,-.55,-.6),.16,(.075,.058,.030),0),
 ash   =(22,.34,(9,5,5,5,4),(.50,.65,.8,.85,.9),(.70,.50,.55,.5,.5),(.16,.12,.08,.05,0),.13,(.070,.064,.056),1),
 shrub =(3.4,.03,(9,5,4,3,2),(.6,.6,.7,.8,.8),(1.3,.55,.6,.6,.5),(.06,.05,.02,0,0),.22,(.050,.036,.028),0),
 cherry=(9,.18,(8,7,6,5,3),(1.0,.75,.75,.8,.8),(1.05,.5,.5,.5,.5),(.05,.05,.02,0,-.06),.20,(.052,.034,.030),0))
TWO=['oak','elm','locust']
def tree(name,seed,sp,mat,lod):
    H,clear,nc,ang,ratio,up,wob,bark,leader=SPEC[sp];r=np.random.default_rng(seed);seg=[]
    nc=list(nc);levels=6 if lod else 5
    if not lod:nc[3]=max(3,nc[3]-1)
    TL=H*(.92 if leader else clear+.12);P=np.zeros((1,3));D=np.array([[r.normal(0,.04),r.normal(0,.04),1.]]);D/=np.linalg.norm(D);L=np.array([TL]);rad=np.array([H*.0195])
    for lv in range(levels):
        n=len(P);k=(7 if leader else 4,5,4,3,2,1)[lv] if lod else (4,3,2,2,1,1)[lv];pts=np.zeros((n,k+1,3));dr=np.zeros((n,k,3));pts[:,0]=P;d=D.copy();u_=up[lv-1] if lv else 0.
        for q in range(k):
            d=d+r.normal(0,wob*(.35 if lv==0 else 1)*(3/k)**.5,(n,3));d[:,2]+=u_;d/=np.linalg.norm(d,axis=1)[:,None];dr[:,q]=d;pts[:,q+1]=pts[:,q]+d*(L/k)[:,None]
        tip=.30 if lv else (.25 if leader else .62);R0=rad[:,None]*(1-(1-tip)*np.arange(k+1)/k)
        for q in range(k):seg.append((pts[:,q],pts[:,q+1],R0[:,q],R0[:,q+1],np.full(n,lv)))
        if lv==levels-1:break
        c=nc[lv];I=np.repeat(np.arange(n),c);m=len(I);st=((clear/.92 if leader else .72) if lv==0 else .22);f=st+(1-st)*((np.tile(np.arange(c),n)+r.random(m))/c);f=np.minimum(f,.995);kk=np.minimum((f*k).astype(int),k-1);w=f*k-kk;b=pts[I,kk]+(pts[I,kk+1]-pts[I,kk])*w[:,None];d=dr[I,kk]
        az=np.tile(np.arange(c),n)*2.4+r.uniform(0,6.3,n)[I]+r.normal(0,.5,m);sp_=ang[lv]*r.uniform(.65,1.3,m);uu=np.cross(d,[.31,.52,.79]);uu/=np.linalg.norm(uu,axis=1)[:,None];ww=np.cross(d,uu);e=d*np.cos(sp_)[:,None]+(uu*np.cos(az)[:,None]+ww*np.sin(az)[:,None])*np.sin(sp_)[:,None]
        bl=(H*.62 if lv==0 and not leader else L[I]);nl=bl*ratio[lv]*r.uniform(.55,1.2,m)*(1-(.68 if leader and lv==0 else .35)*(f-st)/(1-st));nr=np.maximum(R0[I,kk]*r.uniform(.42,.66,m),(.0075 if lod else .017)*(1.35 if lv<levels-2 else 1))
        P,D,L,rad=b,e,nl,nr
    a,b,ra,rb,lv=[np.concatenate([s[i] for s in seg]) for i in range(5)];d=b-a;d/=np.linalg.norm(d,axis=1)[:,None]+1e-9;uu=np.cross(d,[.31,.52,.79]);uu/=np.linalg.norm(uu,axis=1)[:,None];ww=np.cross(d,uu);n=len(a);V_=[]
    for p,q in((a,ra),(b,rb)):
        for k in range(3):t=k*2.0944+.5;V_.append(p+(uu*math.cos(t)+ww*math.sin(t))*q[:,None])
    V_=np.stack(V_,1).reshape(-1,3);base=np.arange(n)[:,None]*6;F=np.concatenate([base+np.array([k,(k+1)%3,(k+1)%3+3,k+3]) for k in range(3)]);me=raw_mesh(name,V_,F,[mat])
    hold=np.tile(np.array([.55,1.,.95,.75,.45,.28])[lv],3);col=np.concatenate([np.tile(np.array(bark)*(1. if lod else 1.1),(len(F),1)),hold[:,None]],1);put_col(me,col);return me
def conifer(name,seed,mat,H=14):
    r=np.random.default_rng(seed);Q=[];C=[];n=0
    z=np.sort(r.uniform(.10,1,190)**.9)*H
    for h in z:
        a=r.uniform(0,6.28);L=(1-h/H)*H*.26*r.uniform(.7,1.15)+.25;d=np.array([math.cos(a),math.sin(a),0]);w=np.array([-d[1],d[0],0])
        for k in range(9):
            f=(k+r.random())/9;p=d*L*f+[0,0,h-L*f*f*.38+L*.10*f];s=L*.34*(1-f*.55)*r.uniform(.7,1.2)
            for sg in(-1,1):q=p+w*sg*s+d*s*.45+[0,0,-s*r.uniform(.15,.5)];e=(d*.5-w*sg*.3)*s*.42;Q.append([p-e*.3,p+e*.5,q+e*.6,q-e*.2]);C.append((.018,.030,.018,.95))
    A2=np.array(Q);tr=[];
    for k in range(5):t0,t1=k*1.2566,(k+1)*1.2566;tr.append([[.17*math.cos(t0),.17*math.sin(t0),0],[.17*math.cos(t1),.17*math.sin(t1),0],[.02*math.cos(t1),.02*math.sin(t1),H],[.02*math.cos(t0),.02*math.sin(t0),H]]);C.append((.05,.038,.03,.2))
    P=np.concatenate([A2,np.array(tr)]);me=raw_mesh(name,P,np.arange(len(P)*4),[mat]);put_col(me,C);return me

def mound_mesh(name,seed,mat):
    """render script"""
    r=np.random.default_rng(700+seed);n=14;a=np.linspace(0,2*np.pi,n+1)[:-1];lob=1+.22*np.sin(a*2+r.uniform(0,6))+.12*np.sin(a*3+r.uniform(0,6));rows=[]
    for rad,z in((.30,-.02),(.52,.20),(.85,.36),(1.35,.27),(1.95,.08),(2.5,-.12)):rows.append(np.stack([rad*lob*np.cos(a)*(1+r.normal(0,.03,n)),rad*lob*np.sin(a)*(1+r.normal(0,.03,n)),z+r.normal(0,.03,n)+.08*np.cos(a-1)],1))
    P=np.concatenate(rows);F=[(i*n+j,(i+1)*n+j,(i+1)*n+(j+1)%n,i*n+(j+1)%n) for i in range(5) for j in range(n)];me=raw_mesh(name,P,F,[mat],True);put_col(me,[(.045,.036,.028,0) if i==0 else (.8,.82,.85,1) for i in range(5) for j in range(n)]);return me

PX0,PX1,PY0,PY1=-1010.,-210.,-1380.,1720.;PR=.5
def ell(X,Y,cx,cy,a,b,rot=0):
    c,s=math.cos(rot),math.sin(rot);x,y=X-cx,Y-cy;return ((x*c+y*s)/a)**2+((-x*s+y*c)/b)**2
def wob(X,Y):return .17*np.sin(X*.047+Y*.031)+.14*np.sin(X*.019-Y*.063+1)+.09*np.sin(X*.13+2)+.08*np.sin(Y*.11)+.05*np.sin(X*.23+Y*.17)
def lakef(X,Y):
    """render script"""
    E=[ell(X,Y,-800,-185,118,62,.22),ell(X,Y,-895,-40,42,105,.18),ell(X,Y,-655,-135,72,34,-.32),ell(X,Y,-575,-85,36,46,.4),ell(X,Y,-720,-150,52,22,-.2)];k=5.
    f=-np.log(sum(np.exp(-k*np.minimum(e,6)) for e in E))/k+wob(X,Y)-1;f=np.maximum(f,1-ell(X,Y,-838,-178,17,11)-.2*np.sin(X*.3))
    b=(np.abs((X+292)/27)**2.6+np.abs((Y+112)/56)**2.6)-1;t=ell(X,Y,-600,322,92,21,.10)+wob(X,Y)*.8-1;r=ell(X,Y,-600,1190,255,320)+wob(X,Y)*.35-1;return np.minimum.reduce([f,b,t,r])
def lawnf(X,Y):return np.minimum.reduce([ell(X,Y,-600,480,98,120),ell(X,Y,-800,-620,115,125),ell(X,Y,-345,120,38,62,.2),ell(X,Y,-890,560,36,80),ell(X,Y,-410,-440,42,60),ell(X,Y,-470,-235,48,30),ell(X,Y,-400,-20,30,42)])+wob(X,Y)*.55-1
def clump(X,Y):
    """render script"""
    f=np.sin(X*.031+1.7*np.sin(Y*.013+.6))*np.sin(Y*.027-1.3*np.sin(X*.017))+.7*np.sin(X*.071+Y*.043+2*np.sin(Y*.03))+.45*np.sin(X*.15-Y*.11)*np.sin(Y*.17+X*.05);return np.clip(.5+f*.62,0,1)**1.3
def hgt(X,Y):
    f=lakef(X,Y);h=2.6*np.sin(X*.017+Y*.011)+2.1*np.sin(Y*.023-X*.009+2)+1.2*np.sin(X*.06)*np.sin(Y*.05)+3.;r=6.5*np.exp(-ell(X,Y,-690,60,120,110))*(1+.5*np.sin(X*.09)*np.sin(Y*.08));v=11*np.exp(-ell(X,Y,-668,276,42,20)**2);c=6*np.exp(-ell(X,Y,-330,115,46,60))
    e=np.clip((np.minimum(X-PX0,PX1-X))/25,0,1);return np.where(f<.03,-1.3,-1.3+np.clip(f/.35,0,1)**.7*(1.3+(h+r+v+c)*e))
WAYS={}
def curve(P,step=2.):
    P=np.array(P,float);t=np.linspace(0,len(P)-1,int(np.linalg.norm(np.diff(P,axis=0),axis=1).sum()/step)+2);i=np.minimum(t.astype(int),len(P)-2);f=(t-i)[:,None];g=lambda k:P[np.clip(k,0,len(P)-1)];a,b,c,d=g(i-1),g(i),g(i+1),g(i+2);return .5*((2*b)+(c-a)*f+(2*a-5*b+4*c-d)*f**2+(3*b-a-3*c+d)*f**3)
def park(c,mtree):
    w,h=int((PX1-PX0)/PR),int((PY1-PY0)/PR);M=np.zeros((h,w,4),np.float32);M[...,3]=1;w2,h2=w//3,h//3;M2=np.zeros((h2,w2,4),np.float32);M2[...,3]=1;P2=PR*3
    def stamp(I,pr,x,y,rad,ch,f):
        q=int(rad/pr)+2;ix,iy=int((x-PX0)/pr),int((y-PY0)/pr);a,b,cc,d=max(ix-q,0),min(ix+q,I.shape[1]),max(iy-q,0),min(iy+q,I.shape[0])
        if b<=a or d<=cc:return
        Y,X=np.mgrid[cc:d,a:b];e=np.hypot((X+.5)*pr+PX0-x,(Y+.5)*pr+PY0-y);I[cc:d,a:b,ch]=f(I[cc:d,a:b,ch],e)
    def way(P,wd,ch,ls,cl=SOD,keep=True):
        Q=curve(P);D=U(0,ls) if ls else 0
        if keep and (lakef(Q[:,0],Q[:,1])<.06).any():return None
        for x,y in Q:stamp(M,PR,x,y,wd/2+1,ch,lambda I,e:np.maximum(I,np.clip((wd/2-e)/.7+.5,0,1)))
        for k in range(1,len(Q)):
            D+=2.
            if ls and D>ls:
                D=U(-5,5);d=Q[k]-Q[k-1];nn=np.array([-d[1],d[0]])/(np.linalg.norm(d)+1e-6)*(wd/2+.9)*pick(-1,1);x,y=Q[k]+nn
                if not(PX0+3<x<PX1-3 and PY0<y<PY1) or lakef(x,y)<.05 or any(abs(x-a)+abs(y-b)<17 for a,b,_ in PARK_L):continue
                PARK_L.append((x,y,cl if R.random()<.86 else pick(LED,COOL)))
        return Q
    E_=[(-300,-1380),(-330,-1000),(-290,-700),(-345,-420),(-352,-240),(-368,-100),(-352,60),(-392,220),(-385,350),(-350,700),(-310,1000),(-290,1500),(-310,1720)];W_=[(-900,-1380),(-930,-1000),(-905,-700),(-930,-430),(-965,-250),(-962,0),(-935,180),(-945,420),(-905,700),(-930,1000),(-930,1500),(-920,1720)]
    WAYS['E']=way(E_,9,0,36,keep=False);WAYS['W']=way(W_,9,0,36,keep=False);WAYS['X72']=way([(-345,-420),(-430,-352),(-520,-325),(-640,-306),(-760,-320),(-860,-335),(-935,-395)],9,0,30,keep=False)
    WAYS['T79']=way([(PX1,200),(-330,212),(-480,232),(-640,246),(-800,236),(PX0,210)],8,0,60,keep=False);way([(PX1,-760),(-400,-790),(-650,-740),(PX0,-770)],8,0,60,keep=False);way([(PX1,785),(-420,800),(-700,790),(PX0,775)],8,0,60,keep=False)
    way([(-229,-1300),(-224,-300),(-229,0),(-224,300)],3.5,1,30,keep=False);way([(-224,680),(-228,1100),(-226,1700)],3.5,1,36,keep=False);way([(-994,-1300),(-988,-300),(-994,0),(-988,300),(-994,1700)],3.5,1,34,keep=False)
    a=np.linspace(0,2*np.pi,30);way(np.stack([-292+36*np.cos(a),-112+66*np.sin(a)],1),4,1,24);way(np.stack([-612+16*np.cos(a),-268+16*np.sin(a)],1),13,1,26,keep=False)
    way([(-520,-900),(-545,-700),(-575,-520),(-606,-330)],11,1,22,keep=False)
    way(np.stack([-600+112*np.cos(a),480+136*np.sin(a)],1),3.2,1,34);way(np.stack([-600+272*np.cos(a),1190+338*np.sin(a)],1),3,1,36)
    N=[];tr=0
    while len(N)<118 and tr<6000:
        tr+=1;p=(U(-975,-240),U(-1150,1000))
        if lakef(*p)>.12 and lawnf(*p)>-.35 and all(math.dist(p,q)>58 for q in N):N.append(p)
    done=set()
    for i,p in enumerate(N):
        for j in np.argsort([math.dist(p,q) for q in N])[1:4]:
            if (min(i,j),max(i,j)) in done:continue
            done.add((min(i,j),max(i,j)));q=N[j];d=np.array(q)-p;nn=np.array([-d[1],d[0]]);b=U(-.34,.34);b2=b*U(-.6,1.);way([p,np.array(p)+d*.33+nn*b,np.array(p)+d*.67+nn*b2,q],U(2.4,3.6),1,U(31,44))

    yy=(np.arange(h2)+.5)*P2+PY0;xx=(np.arange(w2)+.5)*P2+PX0;X,Y=np.meshgrid(xx,yy);cl=.5+.5*np.sin(X*.021+1.3*np.sin(Y*.017))*np.sin(Y*.019+X*.006);M2[...,2]=np.clip((lawnf(X,Y)+.15)*3,0,1)*np.clip(cl*1.5,0,1)
    for _ in range(46):
        x,y=U(-960,-240),U(-900,900);b=U(0,6.3);L=U(50,150)
        for q in curve([(x,y),(x+L*.5*math.cos(b),y+L*.5*math.sin(b)+U(-9,9)),(x+L*math.cos(b),y+L*math.sin(b))],1.5):stamp(M2,P2,*q,1.6,1,lambda I,e:np.maximum(I,np.clip(1.5-e/1.5,0,1)))
    for _ in range(26):
        x,y=U(-345,-318),U(80,150)
        for q in curve([(x,y),(x-20,y+U(-7,7)),(x-46,y+U(-12,12))],1.5):stamp(M2,P2,*q,1.2,1,lambda I,e:np.maximum(I,np.clip(1.2-e/1.4,0,1)*.8))
    real=[];hh=hgt(np.array([p[0] for p in PARK_L]),np.array([p[1] for p in PARK_L]))
    for (x,y,cl_),z in zip(PARK_L,hh):
        near=math.hypot(x,y)<690 and x<-.62*abs(y);z=G+float(z);H=U(3.9,4.5)
        if abs(y)>1.1*abs(x)+150:near=False
        A.cyl(x,y,z,z+H,.075,.05,(.025,.03,.026,.2),6,False);A.cyl(x,y,z+H-.02,z+H+.32,.13,.21,0,8,m=LAMP,w1=(*[q*U(.55,.95) for q in cl_],0));A.cyl(x,y,z+H+.32,z+H+.45,.24,.05,(.03,.035,.03,1.),8)
        if near:light(x,y,z+H-.15,cl_,U(120,230),.16)
        else:
            k=U(.8,1.);stamp(M2,P2,x,y,40,0,lambda I,e:np.minimum(I+k*.8/(1+(e/5.2)**2)**1.5,1))
    yy=(np.arange(h)+.5)*PR+PY0;xx=(np.arange(w)+.5)*PR+PX0
    for k in range(0,h,400):
        X,Y=np.meshgrid(xx,yy[k:k+400]);lf=lakef(X,Y);lk=np.clip(-lf*20+.5,0,1).astype(np.float32);M[k:k+400,:,2]=np.clip(.5-lf,0,1);M[k:k+400,:,:2]*=(1-lk)[...,None]
    I=[]
    for nm,m in(('图1',M),('图2',M2)):
        i=bpy.data.images.new('ext_雪夜_'+nm,m.shape[1],m.shape[0],alpha=False);i.colorspace_settings.name='Non-Color';i.pixels.foreach_set(m.ravel());i.file_format='PNG';p=os.path.join(TMP,nm+'.png');i.filepath_raw=p;i.save();bpy.data.images.remove(i);i=bpy.data.images.load(p);i.name='ext_雪夜_'+nm;i.colorspace_settings.name='Non-Color';i.pack();I.append(i)
    nx,ny=200,620;gx=np.linspace(PX0,PX1,nx+1);gy=np.linspace(PY0,PY1,ny+1);GX,GY=np.meshgrid(gx,gy);v=np.stack([GX,GY,G+hgt(GX,GY)],-1).reshape(-1,3);k=(np.arange(ny)[:,None]*(nx+1)+np.arange(nx)[None]).ravel();f=np.stack([k,k+1,k+nx+2,k+nx+1],1)
    me=raw_mesh('公园',v,f,[mat_park(*I)],True);l=me.uv_layers.new(name='uv');uv=np.stack([(v[:,0]-PX0)/(PX1-PX0),(v[:,1]-PY0)/(PY1-PY0)],1)[f.ravel()];l.data.foreach_set('uv',uv.astype(np.float32).ravel());c.objects.link(bpy.data.objects.new(me.name,me));COUNT[me.name]=len(f)

    n=60000;xs=R.uniform(PX0+4,PX1-4,n);ys=R.uniform(-1370,1700,n);cl=.5+.5*np.sin(xs*.021+1.3*np.sin(ys*.017))*np.sin(ys*.019+xs*.006);ok=(lakef(xs,ys)>.07)&((lawnf(xs,ys)>0)|(R.random(n)<.02))&(R.random(n)<.05+1.6*clump(xs,ys)*(.35+.65*cl))&~((xs>-352)&(ys>300)&(ys<675))
    ix=((xs-PX0)/PR).astype(int);iy=((ys-PY0)/PR).astype(int);ok&=(M[iy,ix,0]+M[iy,ix,1])<.1;ok&=(-xs>.16*np.abs(ys))&(R.random(n)<np.clip(1.5-np.hypot(xs,ys)/1400,.22,1))
    cell={};keep=[]
    for q in np.flatnonzero(ok):
        a,b=int(xs[q]//4.5),int(ys[q]//4.5)
        if (a,b) in cell:continue
        cell[a,b]=1;keep.append(q)
    xs,ys=xs[keep],ys[keep];ok=np.ones(len(xs),bool)
    for a,b,_ in PARK_L:
        d=-np.array([a,b])/math.hypot(a,b);s=(xs-a)*d[0]+(ys-b)*d[1];l=np.abs((xs-a)*d[1]-(ys-b)*d[0]);ok&=~((s>-2)&(s<24)&(l<3.6)&(R.random(len(xs))<.8))
    r_=np.hypot(xs,ys);shore=np.zeros(len(xs),bool);glade=shore.copy()
    for q in(12,30,50,70,90,110):f=1+q/r_;shore|=lakef(xs*f,ys*f)<0;glade|=(q<=70)&(lawnf(xs*f,ys*f)<0)
    ok=ok&(~shore|(R.random(len(xs))<.17))&(~glade|(R.random(len(xs))<.45));small=shore[ok];xs,ys=xs[ok],ys[ok];zz=hgt(xs,ys);grove=np.sin(xs*.013+2)*np.sin(ys*.016+1)
    for x,y,z,g,sm in zip(xs,ys,zz,grove,small):
        far=math.hypot(x,y)>640;edge=x>-250
        sp='elm' if edge or (abs(x+560)<45 and -900<y<-330) else str(R.choice(['oak','pinoak','plane','locust','elm','cherry','conifer','beech','ash','shrub','willow'],p=[.24,.07,.10,.12,.09,.08,.04,.09,.07,.10,0.] if g<.3 else [.14,.07,.07,.08,.05,.08,.30,.05,.05,.11,0.] if g>.72 else [.10,.12,.15,.13,.08,.10,.03,.09,.12,.08,0.]))
        if sm and R.random()<.30:sp='willow'
        elif sm and R.random()<.4:sp='shrub'
        k=float(np.clip(R.lognormal(-.10,.26),.38,1.42))*(.72 if sm and sp not in('willow','shrub') else 1);far=far and sp not in('willow','shrub')
        if not far and sp!='shrub':MOUND.append((x,y,z+G,k*(1.25 if sp!='conifer' else 1.6)))
        TR.append((sp,far,x,y,G+z-.15,U(-.05,.05),U(-.05,.05),U(0,6.3),k*U(.9,1.12),k*U(.9,1.12),k))
    for _ in range(90):
        x,y=U(-950,-250),U(-800,800)
        if lakef(x,y)<.2 or lawnf(x,y)<.1:continue
        z=G+float(hgt(np.array(x),np.array(y)))
        for _ in range(int(R.integers(2,6))):s=U(1,4.5);a,b=x+U(-5,5),y+U(-5,5);A.box(a-s,a+s,b-s*.7,b+s*.7,z-1.5,z+s*U(.2,.5),(.075,.073,.07,.80),yaw=U(0,3),taper=s*U(.2,.4))
    park_buildings()
def zat(x,y):return G+float(hgt(np.array(float(x)),np.array(float(y))))
def park_buildings():
    z=zat(-668,276);st=(.20,.195,.18,.8)
    A.box(-684,-655,268,285,z-3,z+4,st);A.box(-676,-662,271,282,z+4,z+10,st);A.cyl(-664,280,z+3,z+18,2.6,2.5,st,12);A.cyl(-664,280,z+18,z+22.5,2.9,.1,(.07,.08,.075,.9),12)
    for q in np.arange(-683,-656,1.6):A.box(q,q+.8,284.4,285,z+4,z+4.8,st)
    A.box(-661.9,-661.8,275,276,z+6,z+7.6,0,m=LAMP,w1=(.07,.042,.018,0));light(-657,278,z+1.5,LED,160,.4)
    z=zat(-532,-88);A.box(-540,-528,-112,-62,z,z+4.2,(.28,.15,.10,.7));A.box(-541.5,-526.5,-113.5,-60.5,z+4.2,z+8,(.09,.11,.10,.97),taper=4.5);A.box(-536,-532,-91,-83,z+6,z+10.5,(.09,.11,.10,.9),taper=1)
    y=np.arange(-109,-65,4.);A.q([[(-527.9,a,z+.9),(-527.9,a+2.7,z+.9),(-527.9,a+2.7,z+3.3),(-527.9,a,z+3.3)] for a in y],m=GLASS,w1=(.62,.36,.15,0),w2=np.stack([np.zeros(len(y)),np.zeros(len(y)),np.zeros(len(y)),R.random(len(y))],1),w3=(2.7,2.4,0,.9));light(-524,-87,z+3,LED,90,1.)
    zb=G+1.2;p=np.linspace(0,1,17)
    for a,b in zip(p[:-1],p[1:]):
        f=lambda t:(-712+t*6,-190+t*62,zb+2.6*math.sin(t*math.pi));u,v=f(a),f(b);A.q([[(u[0]-2.2,u[1],u[2]),(u[0]+2.2,u[1],u[2]),(v[0]+2.2,v[1],v[2]),(v[0]-2.2,v[1],v[2])]],(.8,.82,.85,1.))
        for s in(-2.2,2.2):A.q([[(u[0]+s,u[1],u[2]-.7),(v[0]+s,v[1],v[2]-.7),(v[0]+s,v[1],v[2]+1.05),(u[0]+s,u[1],u[2]+1.05)]],(.36,.35,.32,.5))
    z=zat(-612,-268);A.cyl(-612,-268,z-.3,z+.7,9.5,9.5,(.33,.31,.27,.9),32);A.cyl(-612,-268,z+.7,z+4.5,1.2,.7,(.2,.2,.18,.9),12);A.cyl(-612,-268,z+4.5,z+4.9,2.4,2.4,(.2,.2,.18,1.),16);A.cyl(-612,-268,z+4.9,z+7.8,.5,.15,(.07,.09,.08,.6),8)
    s=style(LIME,fh=7,wh=3.6,ww=1.9,bw=6,lit=.05,base=0,crown=False,hood=True,blank=0.,pair=False);mass(-345,-226,330,655,G,G+21,s,1,cornice=1.2)
    for _ in range(26):x,y=U(-336,-250),U(338,630);A.box(x,x+U(8,20),y,y+U(8,22),G+21,G+21+U(2,5),(*pick(LIME,GREY),.93),taper=U(.5,2.5))
    for y in(452,532):[A.cyl(-224.5,y+q,G+3,G+18,.9,.8,(*LIME,.5),12) for q in(-7,-3.5,3.5,7)]
    for y in np.arange(345,650,26):light(-216,y,G+2,(1,.80,.55),130,.3)
    x=-392;z=zat(x,330);A.box(x-.9,x+.9,329,331,z,z+19,(.26,.22,.19,.3),taper=.35);light(x+4,330,z+1,LED,60)

def car_mesh(name,kind,moving,mats):
    global A;keep=A;A=Acc();c=dict(black=(.012,.012,.014),grey=(.20,.20,.21),white=(.42,.42,.42),taxi=(.46,.25,.012),suv=(.02,.022,.03),red=(.13,.014,.012),bus=(.40,.42,.45))[kind];sn=.25 if moving else .97
    def loft(st,col):
        for p,q in zip(st[:-1],st[1:]):
            f=lambda s:[(s[0],-s[1],s[3]),(s[0],s[1],s[3]),(s[0],s[2],s[4]),(s[0],-s[2],s[4])];a,b=f(p),f(q)
            for i in(1,2,3):A.q([[a[i],b[i],b[(i+1)%4],a[(i+1)%4]]],col)
        for s in(st[0],st[-1]):A.q([[(s[0],-s[1],s[3]),(s[0],s[1],s[3]),(s[0],s[2],s[4]),(s[0],-s[2],s[4])]],col)
    if kind=='bus':
        L=12.2;loft([(-6.1,1.25,1.2,.35,2.9),(-5.9,1.3,1.25,.3,3.1),(5.9,1.3,1.25,.3,3.1),(6.1,1.22,1.15,.35,2.9)],(*c,sn));[A.q([[(-5.6,s*1.31,1.3),(5.6,s*1.31,1.3),(5.6,s*1.29,2.5),(-5.6,s*1.29,2.5)]],m=LAMP,w1=(.05,.055,.05,0)) for s in(-1,1)]
    else:
        L=4.8;t=.18 if kind=='suv' else 0
        loft([(-2.38,.78,.70,.42,.80),(-2.2,.88,.80,.32,.98+t),(-1.3,.92,.84,.28,1.02+t),(.95,.92,.84,.28,.98+t),(2.0,.90,.78,.30,.82+t),(2.36,.74,.64,.40,.68+t)],(*c,sn));loft([(-1.95+.25*(t>0),.78,.60,.98+t,1.02+t),(-1.25-.4*(t>0),.80,.62,.98+t,1.42+t*2),(.05,.80,.62,.98+t,1.44+t*2),(.95,.78,.62,.96+t,1.0+t)],(.012,.013,.015,sn*.9));loft([(-1.2,.58,.56,1.42+t*2,1.46+t*2),(.05,.58,.56,1.44+t*2,1.47+t*2)],(*c,sn))
        if kind=='taxi':A.box(-.45,-.2,-.35,.35,1.47,1.62,0,m=LAMP,w1=(.10,.07,.03,0))
        if not moving:A.box(-1.35,.35,-.60,.60,1.44+t*2,1.58+t*2,(.8,.82,.85,1),taper=.14);A.box(1.0,2.2,-.74,.74,.86+t,1.02+t,(.8,.82,.85,1),taper=.16);A.box(-2.25,-1.6,-.72,.72,.98+t,1.10+t,(.8,.82,.85,1),taper=.12)
        for x in(-1.42,1.45):
            for y in(-.86,.86):
                a=np.linspace(0,6.2832,11);p=np.stack([x+.33*np.cos(a),np.full(11,y+(.07 if y>0 else -.07)),.33+.33*np.sin(a)],1);k=np.broadcast_to([x,y+(.07 if y>0 else -.07),.33],(10,3));A.q(np.stack([p[:-1],p[1:],k,k],1),(.012,.012,.012,.02))
    if moving:
        f=L/2-.05;b=2.6*(kind=='bus')
        for y in(-.62,.62):A.box(f-.10,f+.07,y-.16,y+.16,.60,.75,0,m=LAMP,w1=(1.1,1.,.84,0));A.box(-f-.07,-f+.08,y-.17,y+.17,.72,.86,0,m=LAMP,w1=(.55,.012,.006,0))
        A.q([[(f,-2.6,.02),(f,2.6,.02),(f+17,5.5,.02),(f+17,-5.5,.02)]],m=STEAM)
    P,C,M,W=[],[],[],[]
    for m in(WALL,LAMP,STEAM):
        if not A.P[m]:continue
        p=np.concatenate(A.P[m]);n=len(p);P.append(p);M+= [{WALL:0,LAMP:1,STEAM:2}[m]]*n;C.append(np.concatenate(A.C) if m==WALL else np.zeros((n,4)));W.append(np.zeros((n,4)) if m!=LAMP else np.concatenate(A.W[m])[:,0])
    P=np.concatenate(P);me=raw_mesh(name,P,np.arange(len(P)*4),mats);put_col(me,np.concatenate(C));me.polygons.foreach_set('material_index',np.array(M,np.int32));me.attributes.new('w1','FLOAT_COLOR','FACE').data.foreach_set('color',np.concatenate(W).astype(np.float32).ravel());l=me.uv_layers.new(name='uv');l.data.foreach_set('uv',np.tile(np.array([0,0,1,0,1,1,0,1],np.float32),len(P)));A=keep;return me
def lane(p,q,n,v,kinds=('black','grey','white','taxi','suv','taxi','black','red')):
    """render script"""
    p,q=np.array(p,float),np.array(q,float);L=np.linalg.norm(q-p);d=(q-p)/L;o=np.sort(R.uniform(0,L,n));o=o[np.concatenate([[True],np.diff(o)>11])]
    for x in o:CARS.append((pick(*kinds),*p,*d,L,x,v))
def streets():
    A.q([[(-7000,-7000,G-.35),(5000,-7000,G-.35),(5000,7000,G-.35),(-7000,7000,G-.35)]],(.10,.10,.10,.70));slush=(.115,.112,.11,.0);kerb=(.24,.235,.23,.93)
    def road(x0,x1,y0,y1,along,walk=3.6):
        W_=(x1-x0) if along=='y' else (y1-y0);L_=(y1-y0) if along=='y' else (x1-x0);zr=G+(.004 if along=='y' else 0.);w=(W_/100,L_/10000,.031 if along=='y' else (W_/2)/50,R.random())
        A.q([[(x0,y0,zr),(x1,y0,zr),(x1,y1,zr),(x0,y1,zr)]] if along=='y' else [[(x1,y0,zr),(x1,y1,zr),(x0,y1,zr),(x0,y0,zr)]],m=ROAD,w1=w)
        for a,b in(((x0-walk,x0),(x1,x1+walk)) if along=='y' else ((y0-walk,y0),(y1,y1+walk))):
            bx=(a,b,y0,y1) if along=='y' else (x0,x1,a,b);A.box(*bx,G-.2,G+.15,kerb)
        for k in(0,1):
            if along=='y':
                X=(x0-.35,x1+.35)[k];y=y0
                while y<y1:
                    e=y+U(9,34)
                    if not any(abs((y+e)/2-YS(s_))<HW(s_)+(e-y)/2-2 for s_ in range(58,97)):bank((X,y),(X,min(e,y1)))
                    y=e+U(.8,3.5)
            else:
                Y=(y0-.35,y1+.35)[k];x=x0
                while x<x1:e=x+U(6,24);bank((x,Y),(min(e,x1),Y));x=e+U(.8,3.)
    road(-33,-18,-1500,1700,'y',4.5);road(-208,-192,-1500,1700,'y',4.);road(-1034,-1016,-1500,1900,'y',4.)
    for s in range(60,96):
        y=YS(s);hw=HW(s)-3.8
        if -1300<y<1500:road(-188,-37.5,y-hw,y+hw,'x')
        if abs(y)<760:
            for x in np.arange(-176,-44,33):
                g=1 if int(x)%2 else -1;lamp(x,y+g*(hw+1),h=8.5,e=U(80,140),c=SOD if R.random()<.55 else LED,arm=(0,-2*g),g=.55)
            for x in np.arange(-183,-42,6.2):
                for q in(-1,1):
                    if R.random()<.8:PARKED.append((x+U(-.3,.3),y+q*(hw-1.1),G,0 if q>0 else math.pi))
            for x in np.arange(-170,-45,11):
                for q in(-1,1):
                    if R.random()<.6:k=U(.36,.58);TR.append((pick('pinoak','locust','cherry','plane'),False,x+U(-2,2),y+q*(hw+1.3),G,0,0,U(0,6),k,k,k))
            k=6 if abs(s-76)<4 else 3;lane((-188,y,G),(-38,y,G),k,4.2) if s%2 else lane((-38,y,G),(-188,y,G),k,4.2)
    for y in np.arange(-1200,1500,32.):
        rl=abs(y)<900
        for x,a in((-17,-2.4),(-34,2.4)):lamp(x,y+U(-2,2),h=9.5,e=U(110,170),c=SOD if R.random()<.5 else LED,arm=(a,0),g=.6,real=abs(y)<520)
        lamp(-190.5,y+9,h=9,e=150,c=SOD,arm=(-2.4,0),g=.7,real=rl);lamp(-209.5,y,h=9,e=150,c=SOD,arm=(2.4,0),g=.7,real=rl);lamp(-1014.5,y,h=9,e=280,c=SOD if R.random()<.7 else LED,arm=(-2.4,0),g=.8,real=rl);lamp(-1036,y+15,h=9,e=280,c=SOD if R.random()<.7 else LED,arm=(2.4,0),g=.8,real=abs(y)<650)
        for x in(-31.8,-19.2,-206.8,-1032.8,-1017.3):
            for q in(-10,-4,3,10):
                if R.random()<.72:PARKED.append((x,y+q,G,math.pi/2))
    for x,n in((-203.5,60),(-200,68),(-196.5,52)):lane((x,1650,G),(x,-1450,G),n,6.2+.5*(x%2))
    lane((-198.2,1650,G),(-198.2,-1450,G),5,4.8,('bus',));[lane((x,-1450,G),(x,1650,G),n,6.) for x,n in((-28,30),(-24.5,34),(-22,16))]
    lane((-1027.5,1800,G),(-1027.5,-1450,G),46,7.);lane((-1021.5,-1450,G),(-1021.5,1800,G),46,7.)
    q=WAYS['T79']
    for a,b,s in((0,.5,-1),(.5,1,-1),(0,.5,1),(.5,1,1)):
        p0,p1=q[int(a*(len(q)-1))],q[int(b*(len(q)-1))];p0,p1=(p0,p1) if s>0 else (p1,p0);lane((p0[0],p0[1]+s*1.8,G+1.9),(p1[0],p1[1]+s*1.8,G+1.9),6,8.)
    for s in range(62,96):
        for X in(-35,-190,-210,-1036):
            y=YS(s)+HW(s)-2;A.cyl(X,y,G,G+4.6,.07,.07,(.04,.04,.03,.5),6)
            for z,c,g in((4.35,(1,.05,.03),'A'),(3.65,(.10,1,.50),'B')):
                k=(10 if (g=='A')==(s%2==0) else 11)/16;A.box(X-.16,X+.16,y-.16,y+.16,G+z,G+z+.28,0,m=LAMP,w1=(*[q*.45 for q in c],k))
    A.box(-211.6,-211.,-1380,325,G,G+1.2,(.16,.155,.15,.8));cap((-211.3,-1380),(-211.3,325),G+1.2,.6,.22);A.box(-1011.6,-1011.,-1380,1720,G,G+1.2,(.16,.155,.15,.95))
def shops(y0,y1,X=-37.5):
    y=y0+.6
    while y<y1-3:
        w=min(U(4,9),y1-y-.4);c=np.array(pick((1,.84,.62),(1,.74,.46),(.95,.97,1),(1,.66,.34)))*U(.25,.9)
        if R.random()<.85:A.q([[(X+.05,y+.3,G+.6),(X+.05,y+w-.3,G+.6),(X+.05,y+w-.3,G+3.5),(X+.05,y+.3,G+3.5)]],m=GLASS,w1=(*c,0),w2=(0,0,0,R.random()),w3=(w,2.9,0,.9));light(X+1.2,y+w/2,G+2.4,tuple(c/c.max()),U(8,22),.6)
        A.box(X,X+1.1,y+.2,y+w-.2,G+3.7,G+3.85,(*pick((.02,.02,.02),(.03,.06,.04),(.08,.015,.015),(.2,.19,.17)),.97),bot=True);y+=w
FIX={(76,0):('low',),(76,1):15,(75,0):('low',),(75,1):('low',),(77,0):13,(77,1):16,(74,0):15,(74,1):12,(78,0):('low',),(73,1):14,(73,0):11}
def near_blocks():
    for s in range(64,94):
        ya,yb=YS(s)+HW(s),YS(s+1)-HW(s+1);ym=(ya+yb)/2;dm=abs(ym);lod=2 if dm<340 else 1 if dm<900 else 0;y=ya
        while y<yb-5:
            tall=R.random()<.28 and dm>45;w=U(19,31) if tall else U(8,16)
            if yb-(y+w)<7:w=yb-y
            d=U(22,30)
            if tall:apartment(-38-d,-38,y,y+w-.05,int(R.integers(10,16)),lod)
            else:
                fl=int(R.integers(4,7));st=style(pick(RED,BUFF,LIME,GREY,BROWN,WHITE),base=1,crown=False);z=G+fl*st['fh']+1;mass(-38-d,-38,y,y+w-.05,G,z,st,lod,dict(st,blank=.85));clutter(-38-d,-38,y,y+w-.05,z,st,lod)
                if R.random()<.45 and lod>1:fire_escape(-38+.02,y+U(1,max(1.1,w-5)),G+4,z,st['fh'])
            if lod>1:shops(y,y+w)
            y+=w
        for front,a,b in((-1,ya,ya+U(17,20)),(1,yb-U(17,20),yb)):
            x=-69.
            while x>-146:
                w=U(5.2,7.6)
                if R.random()<.08 and x>-125:w=U(14,19);apartment(x-w,x-.05,a,b,int(R.integers(8,13)),lod)
                else:
                    townhouse(x-w,x-.05,a,b,front,lod)
                x-=w
        for x in np.arange(-145,-70,6.4):
            if R.random()<.7:A.box(x,x+.2,ya+U(18,25),yb-U(18,25),G,G+U(1.6,2.4),(*pick((.11,.07,.055),(.16,.14,.10),(.2,.19,.18)),1.))
            for a,b in((ya+18,ya+18+U(2,6)),(yb-18-U(2,6),yb-18)):
                if R.random()<.6:h=U(3.2,8);A.box(x,x+U(3.5,6),a,b,G,G+h,(*pick(RED,TAN,BROWN,GREY),.9))
            if lod>1 and R.random()<.8:k=U(.45,.85);TR.append((pick('elm','locust','cherry','oak'),False,x+2,ym+U(-7,7),G,0,0,U(0,6),k,k,k))
            if lod>1 and R.random()<.16:light(x+3,ym+pick(-9,9),G+3,(1,.66,.36),U(8,24))

        for h,(a,b) in enumerate(((ya,ym-.4),(ym+.4,yb))):
            f=FIX.get((s,h));xs=-187.5
            if s==76 and h==0:
                st=style(LIME,wh=2.3,fh=4.1,ww=1.4,hood=True,quoin=True,base=1);mass(xs,-158,a,a+11,G,G+16.5,st,2,cornice=.9);clutter(xs,-158,a,a+11,G+16.5,st,2);A.box(xs,xs+.5,a+11,b,G,G+1.1,(*LIME,.9));cap((xs+.25,a+11),(xs+.25,b),G+1.1,.5,.2);A.q([[(xs+.5,a+11,G+.3),(-150,a+11,G+.3),(-150,b,G+.3),(xs+.5,b,G+.3)]],(.8,.82,.85,1));[TR.append(('cherry',False,U(-182,-156),U(a+14,b-2),G+.2,0,0,U(0,6),.55,.55,.5)) for _ in range(4)];continue
            if f==('low',) or (f is None and R.random()<.16) or s==70:st=style(LIME,wh=2.3,fh=4.1,ww=1.4,hood=True,quoin=True,base=1);H=16.5+4.1*int(R.integers(0,2));mass(xs,-152,a,b,G,G+H,st,lod,cornice=1.);A.box(xs+1,-153,a+1,b-1,G+H,G+H+3.4,(.055,.06,.062,.8),taper=1.7);clutter(xs+6,-158,a+5,b-5,G+H+3.4,st,lod)
            else:apartment(xs,xs+U(29,37),a,b,f or int(R.integers(11,17)),lod,st=style(pick(LIME,LIME,BUFF,TAN,TAN,GREY),fh=U(3.15,3.45),base=3,crown=True,lit=U(.24,.36)))

def ring(cx,cy,z0,z1,rr,n,r,col):[A.cyl(cx+rr*math.cos(a),cy+rr*math.sin(a),z0,z1,r,r*.88,col,7,False) for a in np.linspace(0,2*np.pi,n+1)[:-1]]
def tower(x0,x1,y0,y1,z,h,s,top):
    w=min(x1-x0,y1-y0);cx,cy=(x0+x1)/2,(y0+y1)/2;t=(*s['trim'],.8);cu=(.10,.17,.145,.6);mass(x0,x1,y0,y1,z,z+h,s,1,cornice=.5)
    if top=='temple':
        z1=z+h;A.box(cx-w*.40,cx+w*.40,cy-w*.40,cy+w*.40,z1,z1+3.4,t);[A.cyl(cx+a*w*.44,cy+b*w*.44,z1,z1+4.4,.75,.12,t,8) for a in(-1,1) for b in(-1,1)];A.cyl(cx,cy,z1+3.4,z1+5.,w*.36,w*.36,t,20);A.cyl(cx,cy,z1+5,z1+11.2,w*.20,w*.20,t,14);ring(cx,cy,z1+5,z1+11.2,w*.305,12,.42,t);A.cyl(cx,cy,z1+11.2,z1+12.4,w*.36,w*.34,t,20);A.cyl(cx,cy,z1+12.4,z1+14,w*.27,w*.25,t,16);A.cyl(cx,cy,z1+14,z1+17.5,w*.14,w*.14,t,10);ring(cx,cy,z1+14,z1+17.5,w*.19,8,.25,t);A.cyl(cx,cy,z1+17.5,z1+20.5,w*.22,.35,cu,14);A.cyl(cx,cy,z1+20.5,z1+24,.3,.06,cu,6)
        for a in(.0,1.2,-1.2):light(cx+w*.42*math.cos(a),cy+w*.42*math.sin(a),z1+6,(1,.70,.38),150,.3)
        light(cx+w*.25,cy,z1+15,(1,.74,.42),70,.2);H=z1+24
    elif top=='pyramid':
        z1=z+h;A.box(cx-w*.44,cx+w*.44,cy-w*.44,cy+w*.44,z1,z1+4.4,t);[A.cyl(cx+a*w*.42,cy+b*w*.42,z1,z1+6.5,.7,.1,t,8) for a in(-1,1) for b in(-1,1)]
        for q in(-.22,0,.22):A.box(cx+w*.44,cx+w*.445,cy+q*w-.6,cy+q*w+.6,z1+.8,z1+3.4,0,m=LAMP,w1=(.05,.028,.011,0))
        n=8;A.cyl(cx,cy,z1+4.4,z1+8,w*.47,w*.30,cu,n);A.cyl(cx,cy,z1+8,z1+12.5,w*.30,w*.12,cu,n);A.cyl(cx,cy,z1+12.5,z1+15,w*.13,w*.13,t,8);A.cyl(cx,cy,z1+15,z1+19.5,w*.14,.08,cu,8);light(cx+w*.7,cy,z1+2,(1,.72,.42),170,.3);H=z1+19.5
    elif top=='deco':
        z1=z+h
        for i in range(4):q=w*(.46-.085*i);A.box(cx-q,cx+q,cy-q*1.05,cy+q*1.05,z1+i*2.7,z1+(i+1)*2.7,t);[A.box(cx+q,cx+q+.45,cy+g*q-.4,cy+g*q+.4,z1+i*2.7-3,z1+(i+1)*2.7+.8,t) for g in(-.85,-.5,-.17,.17,.5,.85)]
        light(cx+w*.8,cy,z1-1,(1,.76,.48),120,.3);H=z1+11.5
    else:clutter(x0,x1,y0,y1,z+h,s,1);H=z+h+6
    if R.random()<.4 or h>60:A.cyl(cx,cy,H,H+.6,.35,.3,0,6,m=LAMP,w1=(.45,.02,.012,12/16))
def cpw():
    x1=-1040.;S=lambda c,**k:style(c,**{**dict(lit=U(.24,.38),bw=U(2.7,3.5),ww=U(1.2,1.6),wh=U(1.65,1.95),fh=U(3.05,3.35),gain=U(1.,1.7),base=3,crown=True),**k});done=set()
    def twin(s,c,h,tw,th,top):
        ya,yb=YS(s)+HW(s),YS(s+1)-HW(s+1);st=S(c);mass(x1-52,x1,ya,yb,G,G+h,st,1,cornice=.8);z=G+h
        for i,(dx,hh) in enumerate(((3,6.4),(6,6.4))):mass(x1-48+i,x1-dx,ya+2+2*i,yb-2-2*i,z,z+hh,st,1,cornice=.35);z+=hh
        for a in(ya+5,yb-5-tw):tower(x1-9-tw,x1-9,a,a+tw,z,th*.72,st,'flat') if False else tower(x1-9-tw,x1-9,a,a+tw,z,th,st,top)
        clutter(x1-46,x1-10,ya+tw+7,yb-tw-7,z,st,1);done.add(s)
    twin(74,TAN,54,15,37,'temple');twin(71,BUFF,56,15,36,'deco');twin(62,BUFF,58,14,34,'deco');twin(90,TAN,54,14,38,'pyramid')
    ya,yb=YS(81)+HW(81),YS(82)-HW(82);st=S(TAN);mass(x1-55,x1,ya,yb,G,G+60,st,1,cornice=.8);z=G+60;mass(x1-52,x1-3,ya+3,yb-3,z,z+6.5,st,1,cornice=.4);z+=6.5;tower(x1-19,x1-4,ya+4,ya+19,z,13,st,'pyramid');tower(x1-19,x1-4,yb-19,yb-4,z,13,st,'pyramid');tower(x1-52,x1-37,yb-19,yb-4,z,15,st,'pyramid');done.add(81)
    ya,yb=YS(72)+HW(72),YS(73)-HW(73);st=S(BUFF,fh=4.1,wh=2.4,bw=3.4,crown=False);mass(x1-55,x1,ya,yb,G,G+25,st,1,cornice=.9)
    dk=(.055,.058,.060,.72);A.box(x1-54,x1-1,ya+1,yb-1,G+25,G+35,dk,taper=6.5)
    for y in(ya+5,ym_(ya,yb),yb-5):A.box(x1-13,x1+.4,y-4.6,y+4.6,G+25,G+31,(*BUFF,.5));A.q([[(x1+.4,y-4.6,G+31),(x1+.4,y+4.6,G+31),(x1+.4,y+.3,G+39),(x1+.4,y-.3,G+39)]],(*BUFF,.5));[A.q([[(x1+.4,y+g*4.6,G+31),(x1-13,y+g*4.6,G+31),(x1-13,y,G+39),(x1+.4,y,G+39)]],dk) for g in(-1,1)];[A.q([[(x1+.45,y+q,z),(x1+.45,y+q+1.2,z),(x1+.45,y+q+1.2,z+2.2),(x1+.45,y+q,z+2.2)]],m=GLASS,w1=(*[k*U(0,.6)*(R.random()<.5) for k in(1,.62,.3)],0),w2=(.2,.2,.1,R.random()),w3=(1.2,2.2,0,.5)) for q in(-3,-.6,1.8) for z in(G+27.5,)]
    for y in np.linspace(ya+11,yb-11,5):A.box(x1-6,x1-2,y-1.1,y+1.1,G+26,G+29.5,(*BUFF,.6));A.box(x1-6.4,x1-1.8,y-1.4,y+1.4,G+29.5,G+32,dk,taper=1.1)
    for y in np.linspace(ya+3,yb-3,7):A.box(x1-15,x1-13.4,y,y+2.2,G+30,G+41,(*RED,.8));A.box(x1-15.2,x1-13.2,y-.2,y+2.4,G+40,G+40.6,(*BUFF,.9))
    done.add(72)
    for s_ in(73,75):
        ya,yb=YS(s_)+HW(s_),YS(s_+1)-HW(s_+1);st=S(pick(LIME,RED),base=2);H=38;mass(x1-48,x1,ya,yb,G,G+H,st,1,cornice=1.1);A.box(x1-47,x1-1,ya+1,yb-1,G+H,G+H+7,dk,taper=3.2)
        for y in np.arange(ya+4,yb-4,5.5):A.box(x1-5,x1-.6,y-1,y+1,G+H+.6,G+H+3.8,(*st['trim'],.8));A.cyl(x1-2.8,y,G+H+3.8,G+H+4.6,1.4,.3,dk,8);A.q([[(x1-.55,y-.6,G+H+1),(x1-.55,y+.6,G+H+1),(x1-.55,y+.6,G+H+3.2),(x1-.55,y-.6,G+H+3.2)]],m=GLASS,w1=(*[k*U(.1,.5)*(R.random()<.35) for k in(1,.62,.3)],0),w2=(.2,.2,.2,R.random()),w3=(1.2,2.2,0,.5))
        clutter(x1-40,x1-10,ya+8,yb-8,G+H+7,st,1);done.add(s_)
    ya,yb=YS(76)+9,YS(77)-9;st=S(LIME,fh=6,wh=3,ww=1.8,bw=5,lit=.05);mass(x1-55,x1-2,ya,yb,G,G+18,st,1,cornice=1.);A.box(x1-50,x1-8,ya+6,yb-6,G+18,G+23,(*LIME,.9),taper=1);done.add(76)
    ya,yb=YS(77)+9,YS(81)-9;st=S(BROWN,fh=6.5,wh=3.6,ww=2.2,bw=6,lit=.05,crown=False);mass(x1-120,x1-22,ya+10,yb-10,G,G+24,st,1,cornice=1.);ym=(ya+yb)/2;A.box(x1-40,x1-12,ym-22,ym+22,G,G+31,(*LIME,.9));A.box(x1-12,x1-11.8,ym-8,ym+8,G+3,G+23,(.04,.035,.03,0));A.box(x1-12,x1-10.5,ym-22,ym+22,G+25.5,G+27,(*LIME,1.))
    for q in(-20.5,-15,-10,10,15,20.5):A.cyl(x1-10,ym+q,G+3,G+24,1.,.85,(*LIME,.5),10);A.box(x1-11.2,x1-8.8,ym+q-1.4,ym+q+1.4,G+24,G+25.5,(*LIME,1.))
    A.box(x1-12,x1-3,ym-24,ym+24,G,G+2.6,(*LIME,1.));[(A.cyl(x1-24,y,G+20,G+31,5,5,(*BROWN,.5),12),A.cyl(x1-24,y,G+31,G+41,5.6,.2,(.09,.06,.05,.6),12)) for y in(ya+13,yb-13)];[light(x1-6,ym+q,G+4,(1,.72,.40),260,.4) for q in(-14,0,14)];light(x1-70,yb+4,G+12,(.55,.70,1),500,3.);done.update(range(77,81))
    for s in range(60,97):
        if s in done:continue
        ya,yb=YS(s)+HW(s),YS(s+1)-HW(s+1);n=int(R.choice([1,2,2,3]));e=np.linspace(ya,yb,n+1)
        for a,b in zip(e[:-1],e[1:]):fl=int(R.choice([8,12,14,15,16,17,19,23],p=[.10,.12,.18,.22,.18,.1,.06,.04]));apartment(x1-U(30,50),x1-U(0,1.5),a,b-.1,fl,1,st=S(pick(TAN,BUFF,LIME,TAN,RED,GREY,WHITE,BUFF)))
    for _ in range(430):
        x,y=U(-2250,-1105),U(-1700,2300)
        if -x<.09*abs(y):continue
        fl=int(np.clip(R.lognormal(2.3,.5),4,38));w,d=U(16,34),U(16,30);st=S(pick(TAN,BUFF,RED,GREY,WHITE,BROWN),lit=U(.16,.32),bw=U(3,4.4),crown=False,gain=U(.7,1.2));mass(x-d,x,y,y+w,G,G+fl*3.1,st,0,cornice=0);fl>7 and clutter(x-d,x,y,y+w,G+fl*3.1,st,0)
        if fl>24:A.cyl(x-d/2,y+w/2,G+fl*3.1+8,G+fl*3.1+8.7,.35,.35,0,6,m=LAMP,w1=(.5,.02,.012,12/16))
    n=260;y=R.uniform(-4500,4500,n);z=G+R.uniform(6,30,n);x=np.full(n,-3600.);r=R.uniform(.6,1.4,n);A.q(np.stack([np.stack([x,y+a*r,z+b*r],1) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))],1),m=LAMP,w1=np.concatenate([np.array([SOD,LED,COOL])[R.choice(3,n,p=[.5,.4,.1])]*R.uniform(.01,.06,(n,1)),np.zeros((n,1))],1))
    y=np.linspace(-5000,5000,160);h=G+52+16*np.sin(y*.0019)+9*np.sin(y*.006+1)+R.normal(0,2.5,160);A.q(np.stack([np.stack([np.full(159,-3640.),y[:-1],np.full(159,G)],1),np.stack([np.full(159,-3640.),y[1:],np.full(159,G)],1),np.stack([np.full(159,-3640.),y[1:],h[1:]],1),np.stack([np.full(159,-3640.),y[:-1],h[:-1]],1)],1),(.05,.05,.05,.3))
def midtown():
    gl=(.045,.055,.065)
    def sup(x,y,w,d,h,c=gl,lit=.18):
        g=c is gl;st=style(c,bw=2.6,ww=2.1 if g else 1.4,wh=2.6 if g else 1.8,fh=3.9,sill=.6,rec=.08,lit=lit,pier=not g,band=99,pair=False,gain=1.,base=0,crown=False);n=int(R.integers(2,5));z=G
        for i in range(n):q=1-.11*i;hh=h/n;mass(x-w/2*q,x+w/2*q,y-d/2*q,y+d/2*q,z,z+hh,st,0,cornice=0,roof=i==n-1);z+=hh
        if z>100:[A.cyl(x+a*w*.3,y+d*.3,z+1,z+2,.6,.5,0,6,m=LAMP,w1=(.6,.02,.012,12/16)) for a in(-1,1)]
        if R.random()<.3:c=np.array(pick((1,.7,.4),(.8,.9,1),(1,.55,.25)))*U(.02,.07);A.box(x-w*.36,x+w*.36,y+d*.38,y+d*.385,z-5,z,0,m=LAMP,w1=(*c,0))
    for a in((-640,-1520,24,30,470),(-470,-1530,18,26,433),(-540,-1560,26,40,306),(-690,-1440,24,40,288,LIME),(-905,-1500,34,40,229),(-955,-1505,34,40,229),(-300,-1560,30,34,240),(-380,-1660,34,40,215)):sup(*a)
    for _ in range(110):
        x,y=U(-1500,-140),U(-3000,-1430)
        if -x<.10*abs(y):continue
        sup(x,y,U(20,48),U(20,48),float(np.clip(R.lognormal(4.5,.42),35,270)),pick(gl,GREY,LIME,BUFF,DKBR,gl),U(.08,.24))
    for a in np.arange(-1000,-215,31.):st=style(pick(LIME,BUFF,TAN),lit=.26);h=U(45,110);mass(a,a+30.5,-1435,-1400,G,G+h,st,0);clutter(a,a+30.5,-1435,-1400,G+h,st,0)
def east():
    """render script"""
    for x0 in(0,38,92,150,215,290):
        y=78. if x0<92 else -200.
        while y<1150:
            w=U(17,34);lod=1 if y<420 and x0<60 else 0
            if not any(abs(YS(s)-(y+w/2))<w/2+HW(s) for s in range(74,92)):apartment(x0-5 if x0==0 else x0,x0+U(24,32),y,y+w-.6,int(np.clip(R.normal(11 if x0<92 else 17,5),5,34)),lod)
            y+=w+U(0,3)
    st=style(BUFF,lit=.28);mass(-5.5,3,-12,46,G,G+44,st,2,cornice=.5,roof=True)

def sky(c,mat):
    Rm=6800.;nr,na=26,72;r=np.concatenate([[0],np.geomspace(60,Rm,nr-1)]);a=np.linspace(0,2*np.pi,na+1)[:-1];P=[];RR,AA=np.meshgrid(r,a,indexing='ij');X,Y=RR*np.cos(AA)-300,RR*np.sin(AA);Z=G+345+14*np.sin(X*.004+Y*.002)+10*np.sin(Y*.007-X*.003+1)+6*np.sin(X*.013+Y*.017);Z=np.concatenate([Z,np.full((1,na),G-30.)]);X=np.concatenate([X,X[-1:]]);Y=np.concatenate([Y,Y[-1:]])
    v=np.stack([X,Y,Z],-1).reshape(-1,3);n=nr+1;i=(np.arange(n-1)[:,None]*na+np.arange(na)[None]);j=(np.arange(n-1)[:,None]*na+(np.arange(na)[None]+1)%na);F=np.stack([i,j,j+na,i+na],-1).reshape(-1,4);me=raw_mesh('云底',v,F,[mat],True);o=bpy.data.objects.new(me.name,me);c.objects.link(o);o.visible_shadow=False;COUNT[me.name]=len(F)

def gn(o,name):
    g=bpy.data.node_groups.new('ext_雪夜_'+name,'GeometryNodeTree');g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');i=g.nodes.new('NodeGroupInput');u=g.nodes.new('NodeGroupOutput');o.modifiers.new(name,'NODES').node_group=g;return g,i.outputs[0],u.inputs[0]
def na(g,name,vec=False):
    n=g.nodes.new('GeometryNodeInputNamedAttribute');n.data_type='FLOAT_VECTOR' if vec else 'FLOAT';n.inputs[0].default_value=name;k=next(x for x in n.outputs if x.enabled and x.name=='Attribute');return xyz(g,k) if vec else V(g,k)
def secs(g):return V(g,g.nodes.new('GeometryNodeInputSceneTime').outputs['Seconds'])
def steam_time(o):
    g,i,u=gn(o,'汽_时间');n=g.nodes.new('GeometryNodeStoreNamedAttribute');n.data_type='FLOAT';n.domain='POINT';n.inputs['Name'].default_value='time';g.links.new(i,n.inputs['Geometry']);g.links.new(secs(g).k,next(q for q in n.inputs if q.name=='Value' and q.enabled));g.links.new(n.outputs[0],u)
def inst(name,src,P,c,ro,sc,move=None):
    me=bpy.data.meshes.new('ext_雪夜_'+name);me.vertices.add(len(P));me.vertices.foreach_set('co',np.asarray(P,np.float32).ravel())
    for k,d in {**dict(ro=ro,sc=sc),**(move or {})}.items():
        d=np.asarray(d,np.float32);v=d.ndim==2;me.attributes.new(k,'FLOAT_VECTOR' if v else 'FLOAT','POINT').data.foreach_set('vector' if v else 'value',d.ravel())
    o=bpy.data.objects.new(me.name,me);c.objects.link(o);g,gi,go=gn(o,name);L=g.links.new;geo=gi
    if move:
        s=((na(g,'off')+na(g,'spd')*secs(g))/na(g,'len')).frac()*na(g,'len');d=na(g,'dir',1);sp=g.nodes.new('GeometryNodeSetPosition');L(gi,sp.inputs['Geometry']);L(comb(g,*[q*s for q in d]),sp.inputs['Offset']);geo=sp.outputs[0]
    m=g.nodes.new('GeometryNodeMeshToPoints');L(geo,m.inputs[0]);ip=g.nodes.new('GeometryNodeInstanceOnPoints');L(m.outputs[0],ip.inputs['Points']);oi=g.nodes.new('GeometryNodeObjectInfo');oi.inputs['Object'].default_value=src;oi.inputs['As Instance'].default_value=True;L(oi.outputs['Geometry'],ip.inputs['Instance']);e=g.nodes.new('FunctionNodeEulerToRotation');L(comb(g,*na(g,'ro',1)),e.inputs[0]);L(e.outputs[0],ip.inputs['Rotation']);L(comb(g,*na(g,'sc',1)),ip.inputs['Scale']);L(ip.outputs[0],go);return o

def build():
    global A,AIR,TMP
    import tempfile;TMP=tempfile.mkdtemp();bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.render.fps=30;root=bpy.data.collections.new('PARKNIGHT');s.collection.children.link(root)
    def sub(n):c=bpy.data.collections.new('PN_'+n);root.children.link(c);return c
    cS,cP,cT,cN,cW,cE,cC,cL,cX=[sub(n) for n in('天','公园','树','近处','对岸','东边','车','灯','原件')]
    AIR=air_group();g=bpy.data.node_groups.new('ext_雪夜_GAIN','ShaderNodeTree');g.interface.new_socket('v',in_out='OUTPUT',socket_type='NodeSocketFloat');v=g.nodes.new('ShaderNodeValue');v.name='v';v.outputs[0].default_value=1.;g.links.new(v.outputs[0],g.nodes.new('NodeGroupOutput').inputs[0])
    ms=[mat_wall(),mat_window(),mat_lamp(),mat_steam(),mat_road()];mt=mat_tree();sky(cS,mat_cloud())
    park(cP,mt);A.make('公园',ms,cP);streets();near_blocks()
    for x,y,z,q in((-60,-70,-62,9),(-95,30,-74,11),(-165,62,-44,12),(-130,-130,-72,9),(-27,-31,G,13),(-29,49,G,11),(-199,-36,G,12)):steam(x,y,z,q)
    V__=[v for v in VENTS if v[2]>G+5 and 60<math.hypot(v[0],v[1])<260 and abs(v[1])<-.75*v[0]]
    for (x,y,z) in V__[:14]:steam(x,y,z,U(9,14));light(x+1.8,y+.9,z+1.,pick(SOD,LED,LED),U(25,50),.12)
    A.make('近处',ms,cN);Q_[0]=128.;cpw();midtown();A.make('对岸',ms,cW);east();A.make('东边',ms,cE);Q_[0]=1024.
    src={}
    def source(k,me):
        o=bpy.data.objects.new(me.name,me);cX.objects.link(o);o.hide_render=o.hide_viewport=True;o.location=(0,0,-400);src[k]=o;COUNT[me.name]=len(me.polygons)
    for i,sp in enumerate(SPEC):
        for v in range(2 if sp in TWO else 1):source((sp,0,v),tree(f'树_{sp}{v}',90+i*7+v,sp,mt,1))
        source((sp,1,0),tree(f'树远_{sp}',90+i*7,sp,mt,0))
    for v in range(2):source(('conifer',0,v),conifer(f'树_松{v}',300+v,mt,13+3*v));src[('conifer',1,v)]=src[('conifer',0,v)]
    a=np.array([t[1:] for t in TR],float);nm=np.array([t[0] for t in TR]);var=R.integers(0,2,len(TR))*(np.isin(nm,TWO)&(a[:,0]==0)|(nm=='conifer'))
    for k,o in src.items():
        q=(nm==k[0])&(a[:,0]==k[1])&(var==k[2])
        if q.any():inst(f'树丛_{k[0]}{k[1]}{k[2]}',o,a[q,1:4],cT,a[q,4:7],a[q,7:10])
    b=np.array(MOUND);kk=R.integers(0,3,len(b))
    for i in range(3):source(('mound',i),mound_mesh(f'根雪{i}',i,ms[0]));q=b[kk==i];inst(f'树根雪{i}',src['mound',i],q[:,:3],cT,np.stack([0*q[:,0],0*q[:,0],R.uniform(0,6.3,len(q))],1),np.stack([q[:,3]*R.uniform(.7,1.3,len(q)),q[:,3]*R.uniform(.7,1.3,len(q)),q[:,3]*R.uniform(.6,1.2,len(q))],1))
    mc=[mat_car(),ms[2],mat_beam()];cars=np.array([c[1:] for c in CARS],float);cn=np.array([c[0] for c in CARS])
    for k in('black','grey','white','taxi','suv','red','bus'):
        source(('car',k),car_mesh('车_'+k,k,True,mc));q=cn==k;b=cars[q]
        if len(b):o=inst('车流_'+k,src['car',k],b[:,:3],cC,np.stack([0*b[:,0],0*b[:,0],np.arctan2(b[:,4],b[:,3])],1),np.ones((len(b),3)),dict(dir=b[:,3:6],len=b[:,6],off=b[:,7],spd=b[:,8]))
    pk=np.array(PARKED);kk=R.integers(0,4,len(pk))
    for i,k in enumerate(('black','grey','suv','white')):source(('parked',k),car_mesh('停车_'+k,k,False,mc));b=pk[kk==i];inst('停着_'+k,src['parked',k],b[:,:3],cC,np.stack([0*b[:,0],0*b[:,0],b[:,3]],1),np.ones((len(b),3)))
    ld={}
    for x,y,z,col,e,r in LIGHTS:
        if x<-1150 or abs(y)>1000:continue
        k=(tuple(round(q,2) for q in col),round(math.log(e)*4),r)
        if k not in ld:l=bpy.data.lights.new('ext_雪夜_灯','POINT');l.color=col;l.energy=math.exp(k[1]/4);l.shadow_soft_size=r;ld[k]=l
        o=bpy.data.objects.new('ext_雪夜_灯',ld[k]);o.location=(x,y,z);o.visible_camera=False;o.visible_glossy=r!=.16;cL.objects.link(o)
    animate(1,600,3)
    for k in(root,*root.children):k['note']='see cluster/props_src/parknight_s16.py'
    os.makedirs(os.path.dirname(OUT),exist_ok=True);bpy.ops.outliner.orphans_purge(do_recursive=True);bpy.ops.file.pack_all();bpy.context.preferences.filepaths.save_version=0;tmp=OUT[:-6]+'_tmp.blend';bpy.ops.wm.save_as_mainfile(filepath=tmp,compress=True);os.replace(tmp,OUT)
    for k,v in COUNT.items():print('N',k,v)
    print('TOTAL faces before instancing',sum(COUNT.values()),'trees',len(TR),'cars',len(CARS),len(PARKED),'lights',len(cL.objects),'park lamps',len(PARK_L),'windows',sum(v for k,v in COUNT.items() if '_窗_' in k),'MB',round(os.path.getsize(OUT)/1e6,1))
if __name__=='__main__':build()
