"""render script"""
import bpy,math,os,random
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
D=bpy.data;TEX=os.path.join(os.path.dirname(os.path.abspath(__file__)),'tex23');_S={}
A,B,NN=.9,.4,7.
TILE=.16;CH=.036
def _ss(a,b,x):t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def _per(x,L,seed,lo,hi):
    r=np.random.RandomState(seed);k=np.arange(lo,hi);return sum(r.normal()*np.cos(2*np.pi*q*x/L+r.uniform(0,6.28)) for q in k)/math.sqrt(len(k)/2)
def _n2(x,y,seed,f):
    r=np.random.RandomState(seed);o=0
    for k in range(14):a=r.uniform(0,6.28);q=f*r.uniform(.5,1.5);o=o+np.cos(2*np.pi*q*(x*math.cos(a)+y*math.sin(a))+r.uniform(0,6.28))
    return o/math.sqrt(7)
def _unit(a):return a/np.maximum(1e-12,np.linalg.norm(a,axis=-1,keepdims=True))
def _catmull(P,n):
    P=np.asarray(P,float);P=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1)**.5)];out=[]
    for i in range(1,len(P)-2):
        x=np.linspace(t[i],t[i+1],n,endpoint=False)[:,None];p0,p1,p2,p3=P[i-1:i+3];t0,t1,t2,t3=t[i-1:i+3]
        a1=(t1-x)/(t1-t0)*p0+(x-t0)/(t1-t0)*p1;a2=(t2-x)/(t2-t1)*p1+(x-t1)/(t2-t1)*p2;a3=(t3-x)/(t3-t2)*p2+(x-t2)/(t3-t2)*p3
        b1=(t2-x)/(t2-t0)*a1+(x-t0)/(t2-t0)*a2;b2=(t3-x)/(t3-t1)*a2+(x-t1)/(t3-t1)*a3;out.append((t2-x)/(t2-t1)*b1+(x-t1)/(t2-t1)*b2)
    return np.vstack(out+[P[-2:-1]])

PROF=[(.046,.0),(.0455,.010),(.041,.019),(.036,.030),(.034,.067),(.0285,.303),(.0245,.480),(.0215,.528),(.0135,.5440),(.0045,.5535),(.0004,.5670),(.0005,.5800),(.0050,.5925),(.0130,.6012),(.0235,.6057),(.0350,.6068),(.0465,.6054),(.0570,.6010),(.0660,.5925),(.0725,.5800),(.0780,.5610),(.0885,.5000),(.1000,.4420),(.1175,.2820),(.1370,.1880),(.1660,.1300),(.2070,.1085),(.2500,.1040)]
def _ring(s,th,z=None):
    c,n=np.cos(th),np.sin(th);e=2/NN;x=(A-s)*np.sign(c)*np.abs(c)**e;y=(B-s)*np.sign(n)*np.abs(n)**e
    if z is not None:x=x+.125*_ss(.52,.13,z)*_ss(.42,.98,-x/(A-s))
    return x,y
def _spaced(lo,hi,step,dense):
    x=np.linspace(lo,hi,60001);d=np.full_like(x,1/step) if np.isscalar(step) else 1/np.interp(x,*step)
    for c,h,s in dense:w=_ss(h*1.6,h,np.abs(x-c));d=d+w*np.maximum(0,1/s-d)
    F=np.r_[0,np.cumsum((d[1:]+d[:-1])/2*np.diff(x))];n=int(math.ceil(F[-1]));return np.interp(np.linspace(0,F[-1],n+1),F,x)
class _NT:
    def __init__(s,t):s.t=t;s.N=t.nodes.new;s.L=t.links.new
    def put(s,x,k):
        if isinstance(x,(int,float)):k.default_value=x
        elif isinstance(x,tuple):k.default_value=(*x,1) if len(k.default_value)==4 else x
        else:s.L(x,k)
    def m(s,op,*a):
        q=s.N('ShaderNodeMath');q.operation=op
        for i,x in enumerate(a):s.put(x,q.inputs[i])
        return q.outputs[0]
    def add(s,*a):
        o=a[0]
        for x in a[1:]:o=s.m('ADD',o,x)
        return o
    def mul(s,*a):
        o=a[0]
        for x in a[1:]:o=s.m('MULTIPLY',o,x)
        return o
    def sat(s,x):q=s.m('ADD',x,0.);q.node.use_clamp=True;return q
    def r(s,v,a,b,c=0.,d=1.):
        q=s.N('ShaderNodeMapRange');q.interpolation_type='SMOOTHSTEP';s.L(v,q.inputs[0])
        for i,x in enumerate((a,b,c,d)):q.inputs[i+1].default_value=x
        return q.outputs[0]
    def noise(s,vec,sc,det=2,rough=.5,dist=0.,col=False):
        q=s.N('ShaderNodeTexNoise');q.inputs['Scale'].default_value=sc;q.inputs['Detail'].default_value=det;q.inputs['Roughness'].default_value=rough;q.inputs['Distortion'].default_value=dist;s.L(vec,q.inputs['Vector']);return q.outputs[1 if col else 0]
    def mix(s,f,a,b):
        q=s.N('ShaderNodeMix');q.data_type='RGBA';s.put(f,q.inputs[0]);s.put(a,q.inputs[6]);s.put(b,q.inputs[7]);return q.outputs[2]
    def vm(s,op,a,b,c=None,out=0):
        q=s.N('ShaderNodeVectorMath');q.operation=op;s.put(a,q.inputs[0]);s.put(b,q.inputs[1])
        if c is not None:s.put(c,q.inputs[2])
        return q.outputs[out]
    def sep(s,v):q=s.N('ShaderNodeSeparateXYZ');s.L(v,q.inputs[0]);return q.outputs
    def xyz(s,*a):
        q=s.N('ShaderNodeCombineXYZ')
        for i,v in enumerate(a):s.put(v,q.inputs[i])
        return q.outputs[0]
    def attr(s,n):q=s.N('ShaderNodeAttribute');q.attribute_name=n;return q.outputs['Fac']
    def img(s,f,vec,ext='REPEAT'):
        q=s.N('ShaderNodeTexImage');q.image=D.images.load(os.path.join(TEX,f),check_existing=True);q.image.colorspace_settings.name='Non-Color';q.extension=ext;s.L(vec,q.inputs[0]);return q.outputs[0]
    def rgb(s,c):q=s.N('ShaderNodeSeparateColor');s.L(c,q.inputs[0]);return q.outputs
    def map(s,v,sc,off=(0,0,0),rot=0.):
        q=s.N('ShaderNodeMapping');q.inputs['Scale'].default_value=(sc,)*3 if isinstance(sc,(int,float)) else sc;q.inputs['Location'].default_value=off;q.inputs['Rotation'].default_value=(0,0,rot);s.L(v,q.inputs[0]);return q.outputs[0]
def _newmat(n):
    m=D.materials.new(n);m.use_nodes=True
    for q in list(m.node_tree.nodes):m.node_tree.nodes.remove(q)
    return m,_NT(m.node_tree)
def _out(n,sh):o=n.N('ShaderNodeOutputMaterial');n.L(sh,o.inputs[0])
def _bump(n,h):b=n.N('ShaderNodeBump');b.inputs['Strength'].default_value=1;b.inputs['Distance'].default_value=1;n.L(h,b.inputs['Height']);return b.outputs[0]
def _enamel(chips,drain,zl,over,g):
    m,n=_newmat('旧搪瓷近景');P=n.N('ShaderNodeTexCoord').outputs['Object'];x,y,z=n.sep(P)[:3];q=n.N('ShaderNodeUVMap');q.uv_map='壁';uv=q.outputs[0];fl=n.attr('fl');ins=n.attr('ins');top=n.attr('top')
    flat=n.xyz(x,y,0.)
    def two(f,sc,rot=0.,off=(0,0,0)):
        a=n.img(f,n.map(uv,sc,off,rot));b=n.img(f,n.map(flat,sc,(.31,.17,0),rot+.5));return n.mix(fl,a,b)
    ck,halo,scour=n.rgb(two('p23_tub_craze.jpg',1/TILE))[:3];st=n.r(n.noise(P,11,7,.68,.6),.30,.74,.18,.62);stk=n.rgb(n.img('streaks_2k.jpg',n.map(uv,1/.40)))[0];scr=n.rgb(two('scratches_2k.jpg',1/.32,.0))[0]
    big=n.noise(P,5,3,.55);mid=n.noise(P,26,4,.6);fine=n.noise(P,240,4,.65);wob=n.vm('MULTIPLY_ADD',n.noise(P,60,3,.6,col=True),(.012,.012,.012),P);wz=n.m('SUBTRACT',n.sep(wob)[2],.006)

    zone=n.r(n.noise(P,7,3,.55),.40,.60,.12,1);ck=n.mul(ck,zone);halo=n.mul(halo,zone)

    def line(dz,w,k,s):d=n.m('ABSOLUTE',n.m('SUBTRACT',n.m('SUBTRACT',z,zl+dz),n.mul(n.m('SUBTRACT',n.noise(P,s,4,.7),.5),.007)));return n.mul(n.r(d,w*.25,w,k,0),n.r(n.noise(P,s*.7,3,.6),.32,.55,.25,1))
    tide=n.mul(ins,n.sat(n.add(line(.0015,.0028,1.,70),line(-.007,.0018,.6,90),line(-.0165,.0045,.7,45),line(-.038,.0030,.5,60),line(-.071,.006,.38,40))))
    film=n.mul(ins,n.r(wz,zl+.004,zl-.004),n.r(z,zl-.30,zl-.02,.15,1),n.r(n.add(n.mul(stk,1.1),n.mul(mid,.5)),.30,.62))
    def spots(sc,r0,off):
        w=n.vm('MULTIPLY_ADD',n.noise(P,sc*3.3,2,.5,col=True),(.16/sc,)*3,n.vm('ADD',n.mix(fl,uv,flat),off));v=n.N('ShaderNodeTexVoronoi');v.voronoi_dimensions='2D';v.inputs['Scale'].default_value=sc;n.L(w,v.inputs['Vector']);c=n.rgb(v.outputs['Color']);rr=n.m('MULTIPLY',c[0],r0);d=n.m('SUBTRACT',v.outputs['Distance'],rr)
        return n.mul(n.add(n.r(n.m('ABSOLUTE',d),.012,.045,1,0),n.r(d,-.10,0,.28,0)),n.r(c[1],.45,.52),n.r(rr,.05,.09))
    dry=n.m('MAXIMUM',spots(85,.36,(0,0,0)),spots(190,.33,(.3,.2,0)));dry=n.mul(dry,n.r(n.noise(P,16,2),.35,.65,.15,1))
    lime=n.sat(n.add(n.mul(tide,.95),n.mul(film,.42),n.mul(dry,.55)))

    a=np.array((.765,0.));d_=np.array(drain)-a;L=float(np.hypot(*d_));px=n.m('SUBTRACT',n.sep(wob)[0],a[0]+.006);py=n.m('SUBTRACT',n.sep(wob)[1],.006);t=n.r(n.mul(n.add(n.mul(px,float(d_[0])),n.mul(py,float(d_[1]))),1/L**2),0.,1.)
    t=n.m('DIVIDE',n.add(n.mul(px,float(d_[0])),n.mul(py,float(d_[1]))),L*L);t.node.use_clamp=True;dx=n.m('SUBTRACT',px,n.mul(t,float(d_[0])));dy=n.m('SUBTRACT',py,n.mul(t,float(d_[1])));drip=n.m('SQRT',n.add(n.mul(dx,dx),n.mul(dy,dy)))
    drip=n.mul(ins,n.r(n.m('SUBTRACT',drip,n.mul(mid,.022)),-.006,.012,1,0),n.r(z,.30,.22),n.r(t,.0,1.,1,.45))
    rd=n.m('SQRT',n.add(n.m('POWER',n.m('SUBTRACT',n.sep(wob)[0],drain[0]+.006),2.),n.m('POWER',n.m('SUBTRACT',n.sep(wob)[1],drain[1]+.006),2.)));rd=n.m('SUBTRACT',rd,n.mul(mid,.012));ringd=n.mul(fl,n.add(n.r(rd,.030,.040,.85,0),n.r(n.m('ABSOLUTE',n.m('SUBTRACT',rd,.047)),.001,.0055,.45,0),n.r(rd,.03,.10,.22,0)))
    oy=n.m('ABSOLUTE',n.add(n.sep(wob)[1],-.006));ov=n.mul(ins,n.r(x,.55,.70),n.r(oy,.006,.034,1,0),n.r(z,over-.02,over-.05),n.r(z,.14,over-.05,.35,1),n.r(n.noise(n.vm('MULTIPLY',n.vm('MULTIPLY_ADD',n.noise(P,22,3,.6,col=True),(0.,.030,0.),wob),(14.,95.,7.)),1,4,.7),.36,.72))
    tea=n.sat(n.mul(n.add(n.mul(drip,.75),ringd,n.mul(ov,.38)),g))

    sx=n.m('SUBTRACT',n.sep(wob)[0],.246);sy=n.add(n.sep(wob)[1],.355);se=n.m('SQRT',n.add(n.m('POWER',n.mul(sx,1/.046),2.),n.m('POWER',n.mul(sy,1/.021),2.)));se=n.add(se,n.mul(n.m('SUBTRACT',mid,.5),.9))
    soap=n.mul(ins,n.m('MAXIMUM',n.mul(n.r(se,.78,1.0,1,0),n.add(.35,n.r(se,.55,.95,0,.65))),n.mul(n.r(n.m('ABSOLUTE',n.add(sx,n.mul(n.m('SUBTRACT',mid,.5),.02))),.003,.016,.7,0),n.r(z,.44,.58),n.r(y,-.30,-.34),n.r(stk,.05,.2,.3,1))));soap=n.mul(soap,n.r(fine,.28,.50,.35,1),min(1.,g))

    wear=n.sat(n.add(n.mul(fl,.8),n.mul(top,n.r(big,.42,.62,.10,.65)),n.mul(ins,n.r(z,.40,.12,0,.35))));sw=n.mul(scour,n.add(.10,n.mul(wear,.75)));scratch=n.mul(n.r(scr,.06,.45),n.add(.22,n.mul(wear,.7)))

    hgt=iron=rust=None
    for (cu,cv,k,a) in chips:
        c=n.map(n.vm('SUBTRACT',uv,(cu,cv,0.)),1/CH,(0,0,0),a);cx,cy=n.sep(c)[:2];inb=n.mul(n.r(n.m('ABSOLUTE',cx),.47,.495,1,0),n.r(n.m('ABSOLUTE',cy),.47,.495,1,0));e=n.rgb(n.img('p23_tub_chips.png',n.xyz(n.mul(n.add(cx,.5+k),1/3),n.add(cy,.5),0.)))
        e=[n.mul(q,inb) for q in e[:3]]
        run=n.mul(n.r(n.m('ABSOLUTE',n.add(cx,n.mul(n.m('SUBTRACT',mid,.5),.10))),.02,.17,.55,0),n.r(cy,-.02,.10),n.r(cy,2.4,.1),n.r(stk,.03,.22,.25,1));e[2]=n.m('MAXIMUM',e[2],run)
        hgt,iron,rust=e if hgt is None else [n.m('MAXIMUM',p,q) for p,q in zip((hgt,iron,rust),e)]

    col=n.mix(n.r(big,.32,.68),(.735,.715,.655),(.70,.665,.585));col=n.mix(n.mul(n.r(st,.22,.50,1,0),.16*g),col,(.52,.46,.36))
    col=n.mix(n.mul(film,.50*g),col,(.50,.44,.335));col=n.mix(n.mul(tide,.80*g),col,n.mix(n.r(fine,.38,.62),(.29,.225,.135),(.60,.55,.45)));col=n.mix(n.mul(dry,.35),col,(.80,.79,.76))
    col=n.mix(n.mul(tea,.70),col,n.mix(n.r(mid,.40,.62),(.30,.155,.055),(.36,.31,.17)));col=n.mix(n.mul(ov,.12),col,(.20,.36,.29))
    col=n.mix(n.mul(halo,.75*g),col,(.38,.21,.08));col=n.mix(n.mul(ck,.86),col,(.115,.062,.03));col=n.mix(n.mul(scratch,.45),col,(.36,.345,.33));col=n.mix(n.mul(sw,.26),col,(.42,.405,.385))
    col=n.mix(n.mul(soap,.82),col,n.mix(fine,(.70,.66,.55),(.82,.79,.71)))
    if hgt:
        col=n.mix(n.mul(rust,n.m('SUBTRACT',1.,iron),.72),col,(.27,.105,.03));col=n.mix(n.mul(n.r(hgt,.03,.12),n.m('SUBTRACT',1.,iron)),col,(.60,.59,.55));col=n.mix(n.mul(n.r(hgt,.50,.60),n.m('SUBTRACT',1.,iron)),col,(.018,.021,.034))
        fe=n.mix(n.r(n.noise(P,900,4,.7),.40,.62),(.020,.017,.016),n.mix(n.noise(P,2200,2),(.21,.070,.020),(.085,.030,.013)));col=n.mix(iron,col,fe)

    ro=n.add(.055,n.mul(wear,.13),n.mul(n.r(st,.30,.55,0,.05),g),n.mul(sw,.35),n.mul(scratch,.35),n.mul(lime,.38*g),n.mul(tea,.10),n.mul(soap,.42),n.mul(mid,.03))
    if hgt:ro=n.add(ro,n.mul(iron,.6),n.mul(rust,.22))

    h=n.add(n.mul(n.noise(P,55,1,.4),75e-6),n.mul(n.noise(P,300,1.5,.45),13e-6),n.mul(tide,n.add(.5,fine),38e-6),n.mul(dry,9e-6),n.mul(film,fine,10e-6),n.mul(ck,-16e-6),n.mul(sw,-4e-6),n.mul(scratch,-7e-6),n.mul(soap,n.add(.4,n.mul(fine,1.1)),130e-6))
    if hgt:h=n.add(h,n.mul(iron,n.add(n.mul(n.noise(P,900,4,.7),160e-6),n.mul(n.noise(P,3000,2,.6),30e-6))))
    b=n.N('ShaderNodeBsdfPrincipled');n.L(col,b.inputs['Base Color']);n.L(n.m('MINIMUM',ro,.92),b.inputs['Roughness']);b.inputs['IOR'].default_value=1.52;n.L(_bump(n,h),b.inputs['Normal']);_out(n,b.outputs[0]);return m
def _metal(g):
    m,n=_newmat('旧镀镍黄铜');P=n.N('ShaderNodeTexCoord').outputs['Object'];k=n.attr('k');a=n.noise(P,140,4,.65);b_=n.noise(P,620,4,.7);c=n.noise(P,60,3,.5)
    worn=n.r(n.add(n.mul(k,.75),n.mul(a,.75)),.90,1.06);dirt=n.r(n.add(n.mul(k,-1.1),n.mul(b_,.7),n.mul(a,.35)),.12,.44);verd=n.mul(n.r(n.add(n.mul(k,-.8),n.mul(c,.9),n.mul(b_,.55)),.52,.68),.8*g);limes=n.r(n.noise(P,210,5,.75),.56,.70)
    scr=n.r(n.rgb(n.img('scratches_2k.jpg',n.map(P,1/.05)))[0],.04,.4)
    col=n.mix(n.r(a,.3,.7),(.60,.565,.50),(.50,.455,.375));col=n.mix(worn,col,n.mix(b_,(.60,.40,.155),(.44,.27,.10)));col=n.mix(n.mul(limes,.35),col,(.62,.60,.55));col=n.mix(n.mul(dirt,.88),col,(.050,.033,.018));col=n.mix(verd,col,n.mix(b_,(.085,.235,.185),(.27,.47,.38)))
    s=n.N('ShaderNodeBsdfPrincipled');n.L(col,s.inputs['Base Color']);n.L(n.sat(n.m('SUBTRACT',1.,n.add(verd,n.mul(dirt,.7),n.mul(limes,.4)))),s.inputs['Metallic']);n.L(n.sat(n.add(.13,n.mul(a,.16),n.mul(worn,.08),n.mul(dirt,.35),n.mul(verd,.6),n.mul(limes,.3),n.mul(scr,.2))),s.inputs['Roughness'])
    n.L(_bump(n,n.add(n.mul(a,20e-6),n.mul(b_,n.add(5e-6,n.mul(verd,110e-6),n.mul(dirt,45e-6))),n.mul(scr,-5e-6),n.mul(limes,14e-6))),s.inputs['Normal']);_out(n,s.outputs[0]);return m
def _simple(name,col,rough,bump=0.,sc=700):
    m,n=_newmat(name);P=n.N('ShaderNodeTexCoord').outputs['Object'];f=n.noise(P,sc,4,.65);s=n.N('ShaderNodeBsdfPrincipled');n.L(n.mix(f,tuple(c*.55 for c in col),tuple(min(1,c*1.4) for c in col)),s.inputs['Base Color']);s.inputs['Roughness'].default_value=rough
    if bump:n.L(_bump(n,n.mul(f,bump)),s.inputs['Normal'])
    _out(n,s.outputs[0]);return m
def _film():
    m,n=_newmat('皂泡膜');P=n.N('ShaderNodeTexCoord').outputs['Object'];lw=n.N('ShaderNodeFresnel');lw.inputs[0].default_value=1.33;f=n.sat(n.add(n.mul(lw.outputs[0],1.55),.012));tr=n.N('ShaderNodeBsdfTransparent');tr.inputs[0].default_value=(.965,.97,.97,1);gl=n.N('ShaderNodeBsdfGlossy');gl.inputs['Roughness'].default_value=.03
    n.L(n.mix(n.r(n.noise(P,260,2,.5,1.5),.35,.65),(1.,.90,.94),(.86,1.,.97)),gl.inputs[0]);x=n.N('ShaderNodeMixShader');n.L(f,x.inputs[0]);n.L(tr.outputs[0],x.inputs[1]);n.L(gl.outputs[0],x.inputs[2]);df=n.N('ShaderNodeBsdfTranslucent');df.inputs[0].default_value=(.86,.85,.80,1);d2=n.N('ShaderNodeBsdfDiffuse');d2.inputs[0].default_value=(.86,.85,.80,1);w=n.N('ShaderNodeAddShader');n.L(df.outputs[0],w.inputs[0]);n.L(d2.outputs[0],w.inputs[1]);y=n.N('ShaderNodeMixShader');n.L(n.add(.035,n.mul(lw.outputs[0],.22)),y.inputs[0]);n.L(x.outputs[0],y.inputs[1]);n.L(w.outputs[0],y.inputs[2]);_out(n,y.outputs[0]);return m
def _water():
    m,n=_newmat('缸水');P=n.N('ShaderNodeTexCoord').outputs['Object'];bp=_bump(n,n.add(n.mul(n.noise(P,14,2,.4),.00020),n.mul(n.noise(P,70,1,.4),.000012)));gl=n.N('ShaderNodeBsdfGlass');gl.inputs['IOR'].default_value=1.33;gl.inputs['Roughness'].default_value=0;gl.inputs[0].default_value=(.93,.97,.955,1);n.L(bp,gl.inputs['Normal'])
    df=n.N('ShaderNodeBsdfDiffuse');df.inputs[0].default_value=(.40,.46,.43,1);a=n.N('ShaderNodeMixShader');a.inputs[0].default_value=.12;n.L(gl.outputs[0],a.inputs[1]);n.L(df.outputs[0],a.inputs[2])
    tr=n.N('ShaderNodeBsdfTransparent');tr.inputs[0].default_value=(.80,.86,.84,1);lp=n.N('ShaderNodeLightPath');x=n.N('ShaderNodeMixShader');n.L(lp.outputs['Is Shadow Ray'],x.inputs[0]);n.L(a.outputs[0],x.inputs[1]);n.L(tr.outputs[0],x.inputs[2]);_out(n,x.outputs[0]);return m
def _mk(name,v,f,mat,root,k=None,smooth=True):
    me=D.meshes.new(name);v=np.asarray(v,np.float32).reshape(-1,3);me.from_pydata(v.tolist(),[],[tuple(map(int,q)) for q in f]);me.materials.append(mat);me.polygons.foreach_set('use_smooth',[smooth]*len(me.polygons))
    if k is not None:me.attributes.new('k','FLOAT','POINT').data.foreach_set('value',np.asarray(k,np.float32).ravel())
    me.update();o=D.objects.new(name,me);bpy.context.scene.collection.objects.link(o);o.parent=root;return o
def _gridf(nr,nc,wrap=True,o=0):
    j,i=np.mgrid[0:nr-1,0:nc if wrap else nc-1];i2=(i+1)%nc;return np.stack([j*nc+i,j*nc+i2,(j+1)*nc+i2,(j+1)*nc+i],-1).reshape(-1,4)+o
def _lathe(prof,n=128,wob=0.,seed=0):
    p=np.asarray(prof,float);a=np.linspace(0,2*np.pi,n,endpoint=False);r=p[:,:1]*np.ones(n)+wob*_per(a,2*np.pi,seed,2,9);return np.stack([r*np.cos(a),r*np.sin(a),p[:,1:2]+0*a+wob*.4*_per(a,2*np.pi,seed+1,3,14)],-1).reshape(-1,3),_gridf(len(p),n),np.repeat(p[:,2],n)
def _join(parts):
    vs,fs,ks=[],[],[];o=0
    for v,f,k in parts:vs.append(np.asarray(v,float));fs+=(np.asarray(f)+o).tolist();ks.append(np.asarray(k,float));o+=len(v)
    return np.vstack(vs),fs,np.concatenate(ks)
def _screw(R=.0040,H=.0014,rot=.6):
    a=np.linspace(0,2*np.pi,72,endpoint=False);r=np.r_[np.linspace(1,.9,5),np.linspace(.86,.03,20)]*R;q,rr=np.meshgrid(a,r);x,y=rr*np.cos(q),rr*np.sin(q);z=H*np.sqrt(np.clip(1-(rr/R)**2.6,0,1));w=np.abs(-x*math.sin(rot)+y*math.cos(rot));s=_ss(.00060,.00034,w);z=np.where(s>0,np.minimum(z,H*(1-s*.75)),z);return np.stack([x,y,z],-1).reshape(-1,3),_gridf(len(r),72),(.75-s*.75-.25*(rr>.93*R)).ravel()
def _tube(P,r,n=4):
    P=np.asarray(P,float);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];q=np.linspace(0,d[-1],max(8,int(d[-1]/.00036)));P=np.stack([_smooth(np.interp(q,d,P[:,i]),3) for i in range(3)],-1);T=_unit(np.gradient(P,axis=0));up=np.array((.31,.17,.93));N=_unit(np.cross(T,up));Bn=np.cross(T,N);a=np.linspace(0,2*np.pi,n,endpoint=False);t=np.minimum(1,np.minimum(np.arange(len(P)),np.arange(len(P))[::-1])/12+.3)[:,None,None]
    return (P[:,None]+r*t*(np.cos(a)[None,:,None]*N[:,None]+np.sin(a)[None,:,None]*Bn[:,None])).reshape(-1,3),_gridf(len(P),n)
def _smooth(a,s):
    k=np.exp(-.5*(np.arange(-3*s,3*s+1)/s)**2);k/=k.sum();return np.convolve(np.pad(a,3*s,'edge'),k,'valid')
def _body(at,drain,chips,root,line,grime,over):
    pr=_catmull(PROF,40);L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pr,axis=0),axis=1))];vtop=float(np.interp(1,[0,1],[0,L[np.argmax(pr[:,1])]]))
    th=np.linspace(0,2*np.pi,200001);rx,ry=_ring(.035,th);al=np.r_[0,np.cumsum(np.hypot(np.diff(rx),np.diff(ry)))];per=al[-1];su=round(per/TILE)*TILE/per

    C=[]
    ang=lambda x,y,s:float(th[np.argmin((_ring(s,th)[0]-x)**2+(_ring(s,th)[1]-y)**2)])
    for x,y,k,a in chips:
        x,y=x-at[0],y-at[1];best=min(np.linspace(0,.078,157),key=lambda s:np.min((_ring(s,th[::20])[0]-x)**2+(_ring(s,th[::20])[1]-y)**2));i=np.searchsorted(-0+L,vtop);sl=pr[:,0];ok=(L>L[np.argmin(sl)]-1e-9)&(pr[:,1]>.55);v=float(np.interp(best,sl[ok],L[ok]));C.append((float(np.interp(ang(x,y,best),th,al)),v,int(k),float(a)))
    U=_spaced(0,per,.0068,[(c[0],(.0045,.0025,.0085)[c[2]]*1.15,.00034) for c in C])[:-1]
    z_=pr[:,1];step=np.interp(L,[0,L[np.argmax(z_>.5)],L[np.argmax(z_>.55)],vtop-.03,vtop+.045,vtop+.10,L[-1]],[.03,.012,.0018,.0015,.0015,.009,.014])
    VV=_spaced(0,L[-1],(L,step),[(c[1],(.0045,.0025,.0085)[c[2]]*1.0,.00036) for c in C]);s=np.interp(VV,L,pr[:,0]);z=np.interp(VV,L,z_);tU=np.interp(U,al,th);nu=len(U)
    G=np.empty((len(VV),nu,3))
    for j in range(len(VV)):
        G[j,:,0],G[j,:,1]=_ring(s[j],tU,z[j] if VV[j]>vtop else None);G[j,:,2]=z[j]

    w=_ss(.50,.57,G[...,2]);uu=U[None,:]+0*G[...,0];vv=VV[:,None]+0*uu;G[...,2]+=w*(.00055*_per(uu,per,3,5,18)+.00016*_per(uu+vv,per,4,30,75));dr=w*(.0007*_per(uu,per,5,4,15)+.00022*_per(uu-vv*.6,per,6,30,80))*np.where(vv<vtop,-1,1)*_ss(.0,.02,np.abs(vv-vtop))
    c0=G[...,:2].copy();r0=np.hypot(c0[...,0]*B/A,c0[...,1]);G[...,0]-=dr*np.cos(tU);G[...,1]-=dr*np.sin(tU);lip=_ss(.030,.0,np.abs(vv-np.interp(.5435,z_[:int(np.argmax(z_))],L[:int(np.argmax(z_))])));G[...,2]-=lip*np.clip(.0006+.0011*_per(uu,per,8,40,130),0,.0034)
    inn=_ss(.0,.05,vv-vtop-.03);G[...,:2]*=1+(inn*(.00055*_n2(uu,vv,11,2.)))[...,None]/.5

    dc=np.array(drain);last=G[-1];ph=np.unwrap(np.arctan2(last[:,1]-dc[1],last[:,0]-dc[0]));R0=.0290;hole=np.stack([dc[0]+R0*np.cos(ph),dc[1]+R0*np.sin(ph)],-1);dist=np.hypot(*(last[:,:2]-hole).T)
    t=np.r_[.02,.06,.12,.20,.30,.41,.52,.63,.73,.81,.87];ends=np.array([.022,.0165,.0125,.0095,.0070,.0048,.0030,.0014,0.]);F=[]
    for q in range(len(t)+len(ends)):
        dd=dist*(1-t[q])+.024*t[q]**6 if q<len(t) else np.minimum(ends[q-len(t)],dist*(.10*(1-(q-len(t))/len(ends)))+ends[q-len(t)]*.0+np.minimum(ends[q-len(t)],dist))
        k=np.clip(1-dd/np.maximum(dist,1e-6),0,1)[:,None];p=last[:,:2]*(1-k)+hole*k;r=np.hypot(*(p-dc).T);kk=k[:,0];F.append(np.stack([p[:,0],p[:,1],last[:,2]*(1-_ss(0,.5,kk))+.1040*_ss(0,.5,kk)-.0040*_ss(0,1,kk)-.0032*np.exp(-np.maximum(0,r-R0)/.011)+.0004*_n2(p[:,0],p[:,1],15,4.)*_ss(0,.3,kk)],-1))
    F=np.array(F);nw=len(G);G=np.concatenate([G,F]);Vf=np.r_[VV,VV[-1]+np.arange(1,len(F)+1)*.01];nr=len(G)
    def normals(G):
        du=np.roll(G,-1,1)-np.roll(G,1,1);dv=np.gradient(G,axis=0);return _unit(np.cross(du,dv))
    N=normals(G);img=D.images.load(os.path.join(TEX,'p23_tub_chips.png'),check_existing=True);img.colorspace_settings.name='Non-Color';W_,H_=img.size;px=np.empty(W_*H_*4,np.float32);img.pixels.foreach_get(px);px=px.reshape(H_,W_,4)[...,0]
    for cu,cv,k,a in C:
        du=(uu-cu);dv=(vv-cv);X=(du*math.cos(a)-dv*math.sin(a))/CH;Y=(du*math.sin(a)+dv*math.cos(a))/CH;ok=(np.abs(X)<.49)&(np.abs(Y)<.49);fx=(X+.5+k)/3*W_-.5;fy=(Y+.5)*H_-.5;x0=np.clip(np.floor(fx).astype(int),0,W_-2);y0=np.clip(np.floor(fy).astype(int),0,H_-2);ax,ay=np.clip(fx-x0,0,1),np.clip(fy-y0,0,1)
        h=(px[y0,x0]*(1-ax)+px[y0,x0+1]*ax)*(1-ay)+(px[y0+1,x0]*(1-ax)+px[y0+1,x0+1]*ax)*ay;G[:nw]-=N[:nw]*(np.where(ok,h,0)*.0016)[...,None]
    N=normals(G);me=D.meshes.new('浴缸_近景');fc=_gridf(nr,nu);nf=len(fc);me.vertices.add(nr*nu);me.vertices.foreach_set('co',G.astype(np.float32).ravel());me.loops.add(nf*4);me.loops.foreach_set('vertex_index',fc.astype(np.int32).ravel());me.polygons.add(nf);me.polygons.foreach_set('loop_start',np.arange(0,nf*4,4,dtype=np.int32));me.polygons.foreach_set('use_smooth',np.ones(nf,bool))
    Uf=np.r_[U,per]*su;i=np.tile(np.arange(nu),nr-1);j=np.repeat(np.arange(nr-1),nu);uvs=np.stack([np.stack([Uf[i],Vf[j]],-1),np.stack([Uf[i+1],Vf[j]],-1),np.stack([Uf[i+1],Vf[j+1]],-1),np.stack([Uf[i],Vf[j+1]],-1)],1);me.uv_layers.new(name='壁').data.foreach_set('uv',uvs.astype(np.float32).ravel())
    row=lambda a:np.repeat(np.asarray(a,np.float32),nu);sv=np.r_[s,np.full(len(F),.3)];zz=np.r_[z,np.full(len(F),.1)]
    for nme,a in(('fl',np.r_[_ss(.150,.225,s)*(VV>vtop),np.ones(len(F))]),('ins',np.r_[_ss(vtop-.02,vtop+.004,VV),np.ones(len(F))]),('top',np.r_[_ss(.596,.605,z),np.zeros(len(F))])):me.attributes.new(nme,'FLOAT','POINT').data.foreach_set('value',row(a))
    me.update();me.validate();me.materials.append(_enamel([(c[0]*su,c[1],c[2],c[3]) for c in C],drain,line,over,grime))
    o=D.objects.get('浴缸体')
    if o:
        o.modifiers.clear();o.data=me;o.hide_render=o.hide_viewport=False
    else:o=D.objects.new('浴缸体',me);bpy.context.scene.collection.objects.link(o)
    o.parent=root;o.matrix_parent_inverse.identity();o.matrix_basis.identity()
    _S.update(G=G,N=N,U=U,per=per,V=VV,vtop=vtop,L=L,pr=pr,nw=nw,s=s,z=z,at=V(at),drain=dc,bvh=BVHTree.FromPolygons([tuple(p) for p in G.reshape(-1,3).tolist()],fc.tolist()));return o
def _waste(root,metal,hair,suds,grime):
    dx,dy=_S['drain'];ok=_ray(dx+.0372,dy,.3);zs=[_ray(dx+.0372*math.cos(a),dy+.0372*math.sin(a),.3)[0].z for a in np.linspace(0,6.2,9)];zd=float(np.mean(zs))+.0002;_S['zd']=zd;_S['top']=zd+.0008;r=random.Random(7);O=(dx,dy,zd);parts=[]
    fl=[(.0366,-.0012,0),(.0367,.0002,.15),(.0364,.0010,.6),(.0357,.0017,.9),(.0345,.0022,.8),(.0325,.0025,.6),(.0305,.0024,.55),(.0290,.0019,.6),(.0277,.0010,.75),(.0268,-.0003,.9),(.0262,-.0018,.7),(.0258,-.0040,.35),(.0256,-.008,.25),(.0252,-.016,.25),(.0246,-.026,.25),(.0243,-.032,.2)];p=_catmull(fl,4);parts.append(_lathe(p,160,.00005,2))
    hx,hy=.0021,.0021;c=[(math.copysign(1,math.cos(a))*abs(math.cos(a))**.55*hx,math.copysign(1,math.sin(a))*abs(math.sin(a))**.55*hy) for a in np.linspace(0,2*np.pi,28,endpoint=False)]
    for a in(.42,.42+math.pi/2):
        xs=np.linspace(-.0262,.0262,60);v=[];k=[]
        for x in xs:
            e=1+.55*math.exp(-(.0262-abs(x))/.0022)+.35*math.exp(-abs(x)/.004)
            for (u,w) in c:v.append((x*math.cos(a)-u*e*math.sin(a),x*math.sin(a)+u*e*math.cos(a),-.0034+w+.0006*(1-(x/.026)**2)));k.append(max(0,w/hy)*.95 if abs(x)<.024 else max(0,w/hy)*.4)
        parts.append((v,_gridf(len(xs),28)[:,::-1],k))
    parts.append((np.array([(0,0,-.0010)])+_screw(.0046,.0013,1.1)[0],*_screw(.0046,.0013,1.1)[1:]));v,f,k=_join(parts);_mk('下水口',v+np.array(O),f,metal,root,k)
    sl=_simple('下水口_黑垢',(.018,.015,.011),.32,.0002);v,f,k=_lathe([(.0239,-.030,0),(.0236,-.034,0),(.0225,-.046,0),(.0215,-.056,0),(.0120,-.0575,0),(.0002,-.058,0)],64,.0004,5);_mk('下水口_管',v+np.array(O),f,sl,root)
    a=np.linspace(0,2*np.pi,240,endpoint=False);q=np.linspace(0,np.pi,9);w=.0007+.00028*np.clip(_per(a,2*np.pi,21,1,9),-1.5,2.)+.00004*_per(a,2*np.pi,23,14,34);hh=.0006+.00012*np.clip(_per(a,2*np.pi,22,2,14),-1.5,2.);v=np.stack([(.0364+(1-np.cos(q))[:,None]*w)*np.cos(a),(.0364+(1-np.cos(q))[:,None]*w)*np.sin(a),np.sin(q)[:,None]*hh-.0004+0*a],-1).reshape(-1,3)
    _mk('下水口_油灰',v+np.array(O),_gridf(9,240)[:,::-1],_simple('旧油灰',(.20,.165,.105),.7,.00025,900),root)
    def H(x,y):
        R=math.hypot(x,y)
        if R>.0366:
            h=_ray(dx+x,dy+y,.35);return h[0].z-zd if h else 0
        if R>.0262:return float(np.interp(R,[.0262,.0277,.029,.0305,.0325,.0345,.0357,.0364],[-.0018,.001,.0019,.0024,.0025,.0022,.0017,.001]))
        for a in(.42,.42+math.pi/2):
            if abs(-x*math.sin(a)+y*math.cos(a))<.0022:return -.0007
        return -.009
    if hair:
        hm,n=_newmat('湿头发');s=n.N('ShaderNodeBsdfPrincipled');s.inputs['Base Color'].default_value=(.016,.009,.006,1);s.inputs['Roughness'].default_value=.22;s.inputs['Specular IOR Level'].default_value=.7;_out(n,s.outputs[0]);T=[];rad=.00004
        def lay(pts,wig,seed,sink=9):
            P=_catmull(pts,70);t=np.arange(len(P))/70;rs=np.random.RandomState(seed);P=P+wig*np.stack([_per(t,40.,seed,8,40),_per(t,40.,seed+1,8,40)],-1);h=np.array([H(*q) for q in P]);e=h.copy()
            for i in range(1,len(e)):e[i]=max(h[i],e[i-1]-.00022)
            for i in range(len(e)-2,-1,-1):e[i]=max(e[i],e[i+1]-.00022)
            e=np.maximum(_smooth(e,sink),h)+rad*1.05;return np.column_stack([P,e])
        def wrap(a,x0,x1,turns,seed,rr=.0027):
            t=np.linspace(0,1,int(60*turns));rs=np.random.RandomState(seed);x=x0+(x1-x0)*t+.0006*_per(t,2.,seed,2,12);q=2*np.pi*turns*t+rs.uniform(0,6);R=rr*(1+.10*_per(t,2.,seed+3,2,14));u,w=R*np.cos(q),R*np.sin(q);return np.stack([x*math.cos(a)-u*math.sin(a),x*math.sin(a)+u*math.cos(a),w-.0031],-1)
        s=1. if dx>-.3 else -1.
        A1=lay([(-.128,.030),(-.108,.041),(-.086,.033),(-.071,.014),(-.055,.010),(-.040,.012),(-.026,.004),(-.0137,-.0061)],.0011,3);W1=wrap(.42,-.0150,-.0055,3.6,4);T.append(np.vstack([A1[:-6],W1[4:]]))
        A2=lay([(.012,-.0705),(-.012,-.066),(-.034,-.051),(-.030,-.036),(-.012,-.030),(.004,-.024),(.012,-.0125),(.006,.002),(-.009,.009),(-.022,.021),(-.038,.030),(-.050,.046)],.0009,8);T.append(A2)
        A3=lay([(.060,.040),(.047,.049),(.032,.043),(.020,.036),(.006,.031),(-.004,.022),(-.0059,.0132)],.0008,14);T.append(np.vstack([A3[:-4],wrap(.42+math.pi/2,.0145,.004,4.3,15)]))
        for i in range(11):
            a=.42 if i<8 else .42+math.pi/2;x0=r.uniform(-.019,-.006);w=wrap(a,x0,x0+r.uniform(-.006,.008),r.uniform(1.4,3.6),30+i,r.uniform(.0025,.0044));e=w[-1];q=np.linspace(0,1,60)[:,None];d=np.array((r.gauss(0,.006),r.gauss(0,.006),-r.uniform(.006,.022)));T.append(np.vstack([w,e+d*q+np.array((1,-.6,.2))*.0022*np.sin(q*r.uniform(3,7))*q]))

        for i in range(3):
            q=r.uniform(0,6.28);c=np.array((.052*math.cos(q),.052*math.sin(q)));a_=r.uniform(0,6.28);P_=[]
            for k_ in range(6):P_.append(tuple(c));a_+=r.gauss(.35,.5);c=c+.011*np.array((math.cos(a_),math.sin(a_)))
            T.append(lay(P_,.0007,60+i))
        vs,fs=[],[];o=0
        for t in T:
            v,f=_tube(t,rad*r.uniform(.8,1.15));vs.append(v);fs+=(f+o).tolist();o+=len(v)
        _mk('下水口_头发',np.vstack(vs)+np.array(O),fs,hm,root)
    if suds:
        bub=[];n0=0
        for cx,cy,sp,cnt,big in((-.0195,-.0040,.0058,170,.0021),(-.0330,.0120,.0058,150,.0017),(.0215,.0190,.0042,70,.0012),(-.049,.0135,.0050,46,.0009),(-.026,-.0360,.0042,44,.0009)):
            for i in range(cnt*9):
                if n0>=cnt:break
                R=min(big,.00026*math.exp(r.gauss(.45,.75)));x,y=r.gauss(cx,sp),r.gauss(cy,sp*.8);h=H(x,y)
                if h<-.003:continue
                zc=h+R*.45
                for (X,Y,Z,Q) in bub:
                    d=math.hypot(X-x,Y-y)
                    if d<(Q+R)*.80 and abs(Z-zc)<(Q+R):
                        zc=Z+math.sqrt(max(0,((Q+R)*.80)**2-d*d)) if R<Q*1.1 else 9
                if zc-h<.0045:bub.append((x,y,zc,R));n0+=1
            n0=0
        a=np.linspace(0,2*np.pi,10,endpoint=False);e=np.linspace(-1.1,1.54,6);ball=np.stack([np.cos(e)[:,None]*np.cos(a),np.cos(e)[:,None]*np.sin(a),np.sin(e)[:,None]+0*a],-1).reshape(-1,3);f=_gridf(6,10);_mk('下水口_皂沫',np.vstack([ball*(R,R,R*r.uniform(.9,1.05))+np.array((x,y,z_)) for x,y,z_,R in bub])+np.array(O),np.vstack([f+i*60 for i in range(len(bub))]),_film(),root)
def _overflow(root,metal,z):
    p,nn=_inner(A-.05,z,'end');p.y=0;nn=V((nn.x,0,nn.z)).normalized();q=nn.to_track_quat('Z','Y');M=np.array(q.to_matrix());R=.036;a=np.linspace(0,2*np.pi,260,endpoint=False);r=np.r_[1.004,1.003,1.,.993,.982,.968,np.linspace(.95,.01,52)]*R;th,rr=np.meshgrid(a,r);x,y=rr*np.cos(th),rr*np.sin(th);h=np.interp(rr/R,[0,.6,.90,.968,.985,1.,1.004],[.0052,.0045,.0030,.0022,.0013,.0002,-.004]);k=np.interp(rr/R,[0,.93,.97,1.],[.5,.55,.95,.0])
    ho=[(0,0)]+[(.0142*math.cos(t),.0142*math.sin(t)) for t in np.arange(6)*math.pi/3]
    up=M.T@np.array((0,0,1.));ay=math.atan2(up[1],up[0]);sc=[(.0262*math.cos(ay+math.pi/2+i*math.pi),.0262*math.sin(ay+math.pi/2+i*math.pi)) for i in(0,1)]
    for hx,hy in ho:d=np.hypot(x-hx,y-hy);h=h-.0010*_ss(.0046,.0036,d)-.0060*_ss(.0036,.0029,d);k=np.where(d<.0034,0,np.where(d<.0047,np.maximum(k,.8),k));
    for hx,hy in sc:d=np.hypot(x-hx,y-hy);k=np.where(d<.0050,.12,k)
    parts=[(np.stack([x,y,h],-1).reshape(-1,3),_gridf(len(r),260),k.ravel())]
    for i,(hx,hy) in enumerate(sc):v,f,kk=_screw(.0040,.0016,(.35,1.9)[i]);parts.append((v+np.array((hx,hy,.0031)),f,kk))
    v,f,k=_join(parts);v=v@M.T+np.array(p+nn*.0006);_mk('溢水口',v,f,metal,root,k);_S['over']=(p+nn*.0055,nn)
    v=np.stack([.021*np.cos(a),.021*np.sin(a),0*a+.0012],-1);_mk('溢水口_黑',v@M.T+np.array(p),[tuple(range(len(a)))],_simple('溢水口_黑洞',(.004,.004,.004),.9),root);a=np.linspace(0,2*np.pi,200,endpoint=False);q=np.linspace(0,np.pi,7);w=.0007+.00022*np.clip(_per(a,2*np.pi,41,1,9),-1.5,2.);v=np.stack([(.0355+(1-np.cos(q))[:,None]*w)*np.cos(a),(.0355+(1-np.cos(q))[:,None]*w)*np.sin(a),np.sin(q)[:,None]*(.0008+.0001*_per(a,2*np.pi,42,2,14))],-1).reshape(-1,3);_mk('溢水口_油灰',v@M.T+np.array(p),_gridf(7,200)[:,::-1],D.materials['旧油灰'],root)
def _ray(x,y,z=1.):h=_S['bvh'].ray_cast(V((x,y,z)),V((0,0,-1)));return (h[0],h[1]) if h[0] else None
def _inner(x,z,side):
    G,nw=_S['G'],_S['nw'];j0=int(np.argmax(_S['z']));Z=G[j0:nw,:,2]
    if side=='end' or side=='head':i=0 if side=='end' else int(np.argmin(np.abs(G[j0,:,1])+(G[j0,:,0]>0)))
    else:
        j=j0+int(np.argmin(np.abs(Z.mean(1)-z)));q=np.abs(G[j,:,0]-x)+9*((G[j,:,1]>0)!=(side=='back'));i=int(np.argmin(q))
    d=Z[:,i];j=int(np.argmax(d<z));f=(d[j-1]-z)/max(1e-9,d[j-1]-d[j]);j+=j0;p=G[j-1,i]*(1-f)+G[j,i]*f;return V(p),V(_S['N'][j,i])
def _pool(level,root,mat):
    G,nw=_S['G'],_S['nw'];j0=int(np.argmax(_S['z']));Z=G[j0:nw,:,2];assert .125<level<.585,'水面高要在缸里'
    j=np.argmax(Z<level,axis=0);i=np.arange(G.shape[1]);f=((Z[j-1,i]-level)/(Z[j-1,i]-Z[j,i]))[:,None];E=(G[j0+j-1,i]*(1-f)+G[j0+j,i]*f)[:,:2];keep=np.r_[0,np.nonzero(np.diff(np.cumsum(np.hypot(*np.diff(np.vstack([E,E[:1]]),axis=0).T))//.0062))[0]+1];E=E[keep]
    c=np.array((.5*(E[:,0].min()+E[:,0].max()),0.));sk=np.column_stack([np.clip(E[:,0]-c[0],-.45,.45)+c[0],0*E[:,0]]);d=np.hypot(*(E-sk).T)[:,None];u=(sk-E)/d;v=[]
    off=[-.0012,0,.0004,.0009,.0015,.0024,.0036,.0052,.0075,.011,.018,.032,.055,.09,.14,.2]
    for o in off:v.append(np.column_stack([E+u*np.minimum(o,d*.97*min(1,.35+o*4)) if o>0 else E+u*o,np.full(len(E),level+.0021*math.exp(-max(o,0)/.0027))]))
    v.append(np.column_stack([sk,np.full(len(E),level)]));v=np.array(v);return _mk('缸水面',v.reshape(-1,3),_gridf(len(v),len(E)),mat or _water(),root)
def tub(level=None,at=(5.05,2.565,0.),drain=None,chips=None,hair=True,suds=True,line=None,grime=1.,water_mat=None):
    root=D.objects.new('浴缸23',None);bpy.context.scene.collection.objects.link(root);root.location=at;root.empty_display_size=.1
    dr=(.585,0.) if drain is None else (min(.60,max(-.50,drain[0]-at[0])),min(.10,max(-.10,drain[1]-at[1])))
    if chips is None:chips=[(at[0]-.0255,at[1]-.341,0,.3),(at[0]+.27+.075,at[1]-.372,2,-.2)]
    if '磕瓷' in D.objects:D.objects['磕瓷'].hide_render=D.objects['磕瓷'].hide_viewport=True
    zl=(line if line is not None else level if level else .5+at[2])-at[2];over=.497;_body(at,dr,chips,root,zl,grime,over);me=_metal(grime);_waste(root,me,hair,suds,grime);_overflow(root,me,over)
    if level:
        for n in('水面',):
            if n in D.objects:D.objects[n].hide_render=True
        _pool(level-at[2],root,water_mat)
    bpy.context.view_layer.update();return root
def _rim(i,t):
    s=.0004+t*.0721;j0=int(np.argmin(np.where(_S['z']>.55,_S['s'],9)));vv=float(np.interp(s,_S['s'][j0:_S['nw']],_S['V'][j0:_S['nw']]));jf=float(np.interp(vv,_S['V'],np.arange(len(_S['V']))));n=len(_S['U']);a,b=int(i)%n,(int(i)+1)%n;j=min(int(jf),_S['nw']-2);f,g=i-int(i),jf-j;L=lambda A:V((A[j,a]*(1-f)+A[j,b]*f)*(1-g)+(A[j+1,a]*(1-f)+A[j+1,b]*f)*g);n_=L(_S['N']).normalized();t_=V(_S['G'][j,b]-_S['G'][j,a]).normalized();return L(_S['G'])+_S['at'],n_,t_
def rim_point(u,t=.45):return _rim(float(np.interp((u%1.)*_S['per'],np.r_[_S['U'],_S['per']],np.arange(len(_S['U'])+1))),t)
def rim_at(x,side='front',t=.45):
    j=int(np.argmax(_S['z']));X=_S['G'][j,:,0]+_S['at'].x;Y=_S['G'][j,:,1];h=np.nonzero((Y>0)==(side=='back'))[0];o=h[np.argsort(X[h])];return _rim(float(np.interp(x,X[o],o)),t)
def inner_at(x,z,side='front'):p,n=_inner(x-_S['at'].x,z-_S['at'].z,side);return p+_S['at'],n
def surf(x,y):h=_ray(x-_S['at'].x,y-_S['at'].y);return (h[0]+_S['at'],h[1]) if h else None
def drain_center():return V((*_S['drain'],_S['zd']))+_S['at']
def overflow_center():return _S['over'][0]+_S['at'],_S['over'][1]
