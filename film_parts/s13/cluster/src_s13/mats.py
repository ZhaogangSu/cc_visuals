"""render script"""
import bpy
D=bpy.data
class G:
    def __init__(s,name):
        old=D.materials.get(name)
        if old:D.materials.remove(old)
        s.m=D.materials.new(name);s.m.use_nodes=True;s.m['done']=1;s.m.use_fake_user=True;s.t=s.m.node_tree;s.P=s.t.nodes['Principled BSDF'];s.p=s.P.inputs;s.out=s.t.nodes['Material Output'];s.tc=None
    def N(s,k):return s.t.nodes.new('ShaderNode'+k)
    def L(s,a,b):s.t.links.new(a,b)
    def put(s,v,i):
        if hasattr(v,'is_output'):s.L(v,i)
        elif isinstance(v,(tuple,list)) and i.type=='RGBA' and len(v)==3:i.default_value=(*v,1)
        else:i.default_value=v
    def set(s,**k):
        for a,v in k.items():s.put(v,s.p[a.replace('_',' ')])
    def M(s,op,a,b=None,c=None,clamp=False):
        n=s.N('Math');n.operation=op;n.use_clamp=clamp
        for i,v in enumerate((a,b,c)):
            if v is not None:s.put(v,n.inputs[i])
        return n.outputs[0]
    def mul(s,*a):
        r=a[0]
        for x in a[1:]:r=s.M('MULTIPLY',r,x)
        return r
    def add(s,*a):
        r=a[0]
        for x in a[1:]:r=s.M('ADD',r,x)
        return r
    def sat(s,a):return s.M('ADD',a,0.,clamp=True)
    def ramp(s,x,a,b,c=0.,d=1.,smooth=True):
        m=s.N('MapRange');m.interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR';s.put(x,m.inputs[0])
        for i,v in enumerate((a,b,c,d)):s.put(v,m.inputs[i+1])
        return m.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        m=s.N('Mix');m.data_type='RGBA';m.blend_type=mode;s.put(f,m.inputs[0]);s.put(a,m.inputs[6]);s.put(b,m.inputs[7]);return m.outputs[2]
    def attr(s,n,vec=False,kind='GEOMETRY'):
        a=s.N('Attribute');a.attribute_name=n;a.attribute_type=kind;return a.outputs['Vector' if vec else 'Fac']
    def rnd(s):
        if not hasattr(s,'_oi'):s._oi=s.N('ObjectInfo')
        return s._oi.outputs['Random']
    def ocol(s):s.rnd();return s._oi.outputs['Color']
    def co(s):
        """render script"""
        if s.tc is None:
            t=s.N('TexCoord');a=s.N('VectorMath');a.operation='MULTIPLY_ADD';s.L(s.rnd(),a.inputs[0]);a.inputs[1].default_value=(37,19,53);s.L(t.outputs['Object'],a.inputs[2]);s.tc=a.outputs[0];s.raw=t.outputs['Object']
        return s.tc
    def noise(s,sc,det=4,rough=.6,dist=0,stretch=None,vec=None,rot=(0,0,0)):
        n=s.N('TexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;n.inputs['Roughness'].default_value=rough;n.inputs['Distortion'].default_value=dist;v=vec or s.co()
        if stretch:m=s.N('Mapping');m.inputs['Scale'].default_value=stretch;m.inputs['Rotation'].default_value=rot;s.L(v,m.inputs[0]);v=m.outputs[0]
        s.L(v,n.inputs['Vector']);return n.outputs[0]
    def xyz(s,v):q=s.N('SeparateXYZ');s.L(v,q.inputs[0]);return q.outputs
    def geo(s,n):
        if not hasattr(s,'_g'):s._g=s.N('NewGeometry')
        return s._g.outputs[n]
    def uv(s):return s.N('UVMap').outputs[0]
    def img(s,im,vec=None,cs='sRGB'):
        n=s.N('TexImage');n.image=im;im.colorspace_settings.name=cs
        if vec:s.L(vec,n.inputs[0])
        return n
    def bump(s,h,dist,strength=1.,normal=None):
        b=s.N('Bump');b.inputs['Distance'].default_value=dist;b.inputs['Strength'].default_value=strength;s.put(h,b.inputs['Height'])
        if normal:s.L(normal,b.inputs['Normal'])
        return b.outputs[0]
def plastic():
    for name,broken in(('周转筐_塑料',0),('周转筐_断口',1)):
        g=G(name);c=g.ocol();g.co();z=g.xyz(g.raw)[2];ao=g.attr('ao');ex=g.attr('ex');pt=g.geo('Pointiness');up=g.xyz(g.geo('Normal'))[2]
        big=g.noise(4.2,2,.6,.5);mid=g.noise(23,3,.65,.4);fine=g.noise(210,2,.6);streak=g.noise(13,2,.6,.3,(1,1,.10));scr=g.noise(60,2,.55,0,(.10,.10,2.6));scr2=g.noise(75,2,.5,0,(1,1,.10),rot=(.5,.4,0))

        col=g.mix(g.mul(g.ramp(big,.35,.75),.30),c,(.62,.52,.42));col=g.mix(g.ramp(mid,.3,.75,0,.22),col,(.03,.025,.02))

        edge=g.ramp(pt,.505,.56);prot=g.ramp(ex,.0035,.0085)
        w=g.sat(g.add(g.mul(edge,g.ramp(mid,.36,.62,.08,.95)),g.mul(prot,g.ramp(scr,.56,.70),.75),g.mul(prot,g.ramp(scr2,.63,.74),.6)))
        w=g.mul(w,g.ramp(big,.28,.6,.35,1.));col=g.mix(g.mul(w,.62),col,(.66,.61,.54))

        gr=g.sat(g.mul(g.ramp(ao,.80,.42),g.ramp(mid,.25,.6,.45,1.)));col=g.mix(g.mul(gr,.86),col,(.022,.017,.012))

        low=g.ramp(z,.16,.0,.0,.34);led=g.mul(g.ramp(up,.6,.95),.12);mu=g.sat(g.ramp(g.add(g.noise(31,4,.7,.8),low,led,g.mul(g.ramp(big,.4,.7),.10)),.70,.80))
        dr=g.mul(g.ramp(streak,.52,.68),g.ramp(z,.24,.05,.1,.55));col=g.mix(g.mul(dr,.55),col,(.105,.080,.055));col=g.mix(g.mul(mu,.90),col,g.mix(fine,(.13,.098,.066),(.25,.20,.145)))

        du=g.mul(g.ramp(up,.5,.95),g.ramp(big,.3,.7,.12,.45));col=g.mix(du,col,(.19,.17,.145))
        r=g.add(.40,g.mul(g.ramp(big,.3,.7),.14),g.mul(w,.18),g.mul(gr,.3),g.mul(mu,.5),g.mul(du,.4),g.mul(g.add(mid,-.5),.25))
        h=g.add(g.mul(mu,1.),g.mul(mu,fine,.9),g.mul(w,fine,.35),g.mul(fine,.10))
        if broken:col=g.mix(.55,g.mix(.35,c,(.8,.72,.6)),col);r=.75;h=g.noise(420,5,.7)
        g.set(Base_Color=col,Roughness=g.sat(r),Normal=g.bump(h,.00045 if not broken else .0008,.9));g.p['Specular IOR Level'].default_value=.45
def labels():
    g=G('旧标签');v=g.uv();x=g.xyz(v);n=g.noise(5,6,.65,.6,vec=v);n2=g.noise(38,5,.7,vec=v)
    def box(a):return g.mul(g.ramp(x[0],0,a),g.ramp(x[0],1,1-a),g.ramp(x[1],0,a),g.ramp(x[1],1,1-a))
    paper=g.ramp(g.add(n,g.mul(n2,.16),g.mul(box(.05),.22)),.66,.675);ply=g.ramp(g.add(n,g.mul(n2,.2)),.60,.63)
    col=g.mix(ply,(.36,.29,.20),(.62,.58,.49));col=g.mix(g.ramp(n2,.4,.72,0,.65),col,(.17,.13,.09))

    bar=g.mul(g.ramp(x[1],.74,.76),g.ramp(x[1],.92,.90),g.ramp(n2,.62,.45));col=g.mix(g.mul(bar,.5),col,(.33,.05,.035))
    g.set(Base_Color=col,Roughness=.85,Alpha=paper,Normal=g.bump(g.add(g.mul(n2,.4),ply),.0002))
    g=G('残胶');v=g.uv();x=g.xyz(v);n=g.noise(6,6,.7,.9,vec=v);n2=g.noise(55,5,.75,vec=v)
    b=g.mul(g.ramp(x[0],0,.09),g.ramp(x[0],1,.91),g.ramp(x[1],0,.12),g.ramp(x[1],1,.88));rim=g.M('SUBTRACT',1.,g.mul(g.ramp(x[0],.03,.16),g.ramp(x[0],.97,.84),g.ramp(x[1],.04,.2),g.ramp(x[1],.96,.8)))
    a=g.mul(b,g.ramp(g.add(n,g.mul(n2,.30),g.mul(rim,.20)),.56,.76,0,.88));g.set(Base_Color=g.mix(g.ramp(n2,.35,.65),(.055,.042,.030),(.24,.20,.15)),Roughness=g.ramp(n2,.4,.6,.35,.9),Alpha=a,Normal=g.bump(n2,.00025))
    g=G('封箱胶带残');v=g.uv();n=g.noise(5,5,.6,.5,(1,6,1),vec=v);n2=g.noise(44,4,.7,vec=v);g.set(Base_Color=g.mix(g.ramp(n2,.45,.7,0,.7),(.36,.22,.085),(.10,.075,.05)),Roughness=g.ramp(n,.4,.6,.12,.4),Alpha=g.ramp(n,.36,.40,0,.80),Normal=g.bump(n,.0006))
def money(front,back):
    g=G('旧钞');v=g.uv();i1=g.img(front,v);i2=g.img(back,v);sh=g.attr('sheet');side=g.attr('side');c=g.mix(g.geo('Backfacing'),i1.outputs[0],i1.outputs[0]);c=g.mix(g.ramp(sh,.47,.53),i1.outputs[0],i2.outputs[0])
    n=g.noise(38,3,.65,.4);n2=g.noise(420,2,.6);n3=g.noise(9,2,.6)

    hs=g.N('HueSaturation');g.L(c,hs.inputs['Color']);sf=g.M('FRACT',g.mul(sh,17.31));sg=g.M('FRACT',g.mul(sh,41.7));g.put(g.add(.80,g.mul(sf,.34),g.mul(g.rnd(),.12)),hs.inputs['Value']);g.put(g.add(.55,g.mul(sg,.7)),hs.inputs['Saturation']);c=hs.outputs[0]
    c=g.mix(g.add(.08,g.mul(sg,.26)),c,(.50,.41,.25));c=g.mix(g.mul(g.ramp(n,.42,.74),.42),c,(.13,.105,.07))

    e=g.mix(sf,(.47,.45,.35),(.66,.62,.50));e=g.mix(g.ramp(sg,.62,1.,0,.75),e,(.20,.24,.17));e=g.mix(g.ramp(n,.36,.70,.05,.62),e,(.12,.095,.062));e=g.mix(g.ramp(n3,.45,.7,0,.35),e,(.30,.23,.14))
    g.set(Base_Color=g.mix(side,c,e),Roughness=g.add(.72,g.mul(n,.22)),Normal=g.bump(g.add(g.mul(n2,.5),g.mul(n,.5)),.00016));g.p['Specular IOR Level'].default_value=.25;g.p['Sheen Weight'].default_value=.08
    for k,(nm,col) in enumerate((('旧橡皮筋_褐',(.36,.17,.05)),('旧橡皮筋_红',(.36,.025,.018)),('旧橡皮筋_蓝',(.03,.09,.20)))):
        g=G(nm);n=g.noise(90,4,.65);n2=g.noise(600,3,.7);g.set(Base_Color=g.mix(g.ramp(n,.4,.7,0,.55),col,(.09,.07,.045)),Roughness=g.add(.45,g.mul(n,.3)),Normal=g.bump(n2,.0001),Subsurface_Weight=.25,Subsurface_Scale=1.);g.p['Subsurface Radius'].default_value=(.0015,.0006,.0003)
def straw():
    g=G('稻草');n=g.noise(120,5,.7,0,(1,1,.2));r=g.attr('sheet');c=g.mix(r,(.42,.29,.11),(.60,.47,.22));c=g.mix(g.ramp(n,.45,.7,0,.75),c,(.16,.10,.045));g.set(Base_Color=c,Roughness=.62,Normal=g.bump(n,.0004))
    g=G('捆菜胶带');n=g.noise(60,4,.6,.4,(1,1,3));g.set(Base_Color=g.mix(g.ramp(n,.45,.7,0,.35),(.42,.018,.02),(.16,.05,.035)),Roughness=g.ramp(n,.3,.7,.16,.42),Normal=g.bump(n,.0006),Coat_Weight=.3)
def drops():
    g=G('菜上水珠');g.set(Base_Color=(1,1,1),Roughness=.02,Transmission_Weight=1.,IOR=1.33)
