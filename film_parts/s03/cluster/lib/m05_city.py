"""render script"""
import bpy,math,os,random
import numpy as np
from mathutils import Vector as V,Matrix,noise as mnoise
D=bpy.data;HERE=os.path.dirname(os.path.abspath(__file__));DATA=os.path.join(HERE,'m05_data')
WZ=-41.;LZ=-37.6;BB=(-6600,5600,-4600,4600);MAP=(250.,-60.,5200.,3900.);SPD=2600.;RISE=.8
WARM=(1.,.50,.17);COOL=(.72,.86,1.)
_o={}
def _col():
    c=D.collections.get('MC')
    if not c:c=D.collections.new('MC');bpy.context.scene.collection.children.link(c)
    return c
def obj(name,me,root):
    o=D.objects.new('MC_'+name,me);_col().objects.link(o);o.parent=root;return o
def npmesh(name,v,loops,starts,mat,uv=None,at=None,mi=None,mats=None,smooth=False):
    """render script"""
    me=D.meshes.new('MC_'+name);v=np.asarray(v,'f');loops=np.asarray(loops,'i');starts=np.asarray(starts,'i')
    me.vertices.add(len(v));me.vertices.foreach_set('co',v.ravel());me.loops.add(len(loops));me.loops.foreach_set('vertex_index',loops);me.polygons.add(len(starts));me.polygons.foreach_set('loop_start',starts)
    if uv is not None:me.uv_layers.new(name='UVMap').uv.foreach_set('vector',np.asarray(uv,'f').ravel())
    for k,a in(at or {}).items():me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',np.asarray(a,'f'))
    for m in(mats or [mat]):me.materials.append(m)
    if mi is not None:me.polygons.foreach_set('material_index',np.asarray(mi,'i'))
    me.polygons.foreach_set('use_smooth',np.full(len(starts),smooth,bool));me.update(calc_edges=True);me.validate();return me
class Q:
    """render script"""
    def __init__(s):s.v=[];s.l=[];s.s=[];s.uv=[];s.m=[];s.at=[];s.n=0;s.nl=0
    def add(s,v,faces,uv=None,m=0,a=0.):
        s.v+=v;k=0
        for i,f in enumerate(faces):
            s.s.append(s.nl);s.l+=[j+s.n for j in f];s.nl+=len(f);s.m.append(m[i] if isinstance(m,(list,tuple)) else m)
            s.uv+=uv[i] if uv else [(0,0)]*len(f)
        s.at+=[a]*len(v);s.n+=len(v)
    def box(s,x,y,z,a,b,h,rz=0.,m=0,at=0.,uv=False):
        c,q=math.cos(rz),math.sin(rz);P=[(-a/2,-b/2),(a/2,-b/2),(a/2,b/2),(-a/2,b/2)];v=[(x+p*c-r*q,y+p*q+r*c,zz) for zz in(z,z+h) for p,r in P]
        W=[a,b,a,b];uvs=[[(0,0),(w,0),(w,h),(0,h)] for w in W]+[[(0,-9)]*4] if uv else None
        s.add(v,[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],uvs,m,at)
    def bar(s,p,q,w,d=None,m=0,at=0.):
        p,q=V(p),V(q);d=d or w;t=(q-p).normalized();a=t.cross(V((0,0,1)));a=(a if a.length>.01 else V((1,0,0))).normalized();b=t.cross(a);v=[tuple(c+a*i*w/2+b*j*d/2) for c in(p,q) for i,j in((-1,-1),(1,-1),(1,1),(-1,1))]
        s.add(v,[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(3,2,1,0),(4,5,6,7)],None,m,at)
    def mesh(s,name,mats,smooth=False):return npmesh(name,s.v,s.l,s.s,None,uv=s.uv,at={'rv':s.at},mi=s.m,mats=mats,smooth=smooth)

class N:
    def __init__(s,name,root,tree=None):
        if tree is None:s.m=D.materials.new('LOOK_MC_'+name);s.m.use_nodes=True;s.t=s.m.node_tree;s.t.nodes.clear();s.o=s.n('OutputMaterial')
        else:s.t=tree
        tc=s.n('TexCoord');tc.object=root;s.p=tc.outputs['Object'];x=s.n('SeparateXYZ');s.lk(s.p,x.inputs[0]);s.x,s.y,s.z=x.outputs;s.root=root
    def n(s,k,**p):
        x=s.t.nodes.new('ShaderNode'+k)
        for a,b in p.items():setattr(x,a,b)
        return x
    def lk(s,v,i):
        if isinstance(v,bpy.types.NodeSocket):s.t.links.new(v,i)
        elif v is not None:i.default_value=v
    def f(s,op,a,b=None,c=None,cl=False):
        x=s.n('Math',operation=op,use_clamp=cl)
        for i,v in enumerate((a,b,c)):
            if v is not None:s.lk(v,x.inputs[i])
        return x.outputs[0]
    def mul(s,*a):
        r=a[0]
        for b in a[1:]:r=s.f('MULTIPLY',r,b)
        return r
    def add(s,*a):
        r=a[0]
        for b in a[1:]:r=s.f('ADD',r,b)
        return r
    def ss(s,x,a,b,c=0.,d=1.):
        m=s.n('MapRange',interpolation_type='SMOOTHSTEP')
        for i,v in enumerate((x,a,b,c,d)):s.lk(v,m.inputs[i])
        return m.outputs[0]
    def noise(s,sc,det=4,ro=.55,st=None,v=None):
        v=v or s.p
        if st:mp=s.n('Mapping');s.lk(v,mp.inputs[0]);mp.inputs['Scale'].default_value=st;v=mp.outputs[0]
        n=s.n('TexNoise');s.lk(v,n.inputs['Vector']);n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;n.inputs['Roughness'].default_value=ro;return n.outputs[0]
    def mix(s,f,a,b):
        m=s.n('Mix',data_type='RGBA');s.lk(f,m.inputs[0])
        for v,i in((a,6),(b,7)):s.lk((*v,1.) if isinstance(v,tuple) else v,m.inputs[i])
        return m.outputs[2]
    def attr(s,n):return s.n('Attribute',attribute_name=n).outputs['Fac']
    def nz(s):
        x=s.n('SeparateXYZ');s.lk(s.n('NewGeometry').outputs['Normal'],x.inputs[0]);return x.outputs[2]
    def bump(s,h,d,st=.8):b=s.n('Bump');b.inputs['Distance'].default_value=d;b.inputs['Strength'].default_value=st;s.lk(h,b.inputs['Height']);return b.outputs[0]
    def bsdf(s,col,ro,me=0.,nrm=None,em=None,st=None,**k):
        b=s.n('BsdfPrincipled');s.lk((*col,1.) if isinstance(col,tuple) else col,b.inputs['Base Color']);s.lk(ro,b.inputs['Roughness']);s.lk(me,b.inputs['Metallic'])
        if nrm is not None:s.lk(nrm,b.inputs['Normal'])
        if em is not None:s.lk((*em,1.) if isinstance(em,tuple) else em,b.inputs['Emission Color']);s.lk(st,b.inputs['Emission Strength'])
        for a,v in k.items():s.lk(v,b.inputs[a.replace('_',' ')])
        return b.outputs[0]
    def out(s,sh,mapmix=True):
        if mapmix:
            g=s.n('Group');g.node_tree=_o['mapmix'];s.t.links.new(sh,g.inputs[0]);sh=g.outputs[0]
        s.t.links.new(sh,s.o.inputs[0]);return s.m
def _glow(s,k=1.):
    """render script"""
    X0,X1,Y0,Y1=BB;cx=s.n('CombineXYZ');s.lk(s.f('DIVIDE',s.f('SUBTRACT',s.x,X0),X1-X0),cx.inputs[0]);s.lk(s.f('DIVIDE',s.f('SUBTRACT',s.y,Y0),Y1-Y0),cx.inputs[1])
    im=s.n('TexImage',extension='CLIP');im.image=D.images.load(DATA+'/m05_glow.png',check_existing=True);im.image.colorspace_settings.name='Non-Color';s.lk(cx.outputs[0],im.inputs[0])
    q=s.n('SeparateColor');s.lk(im.outputs[0],q.inputs[0]);w=s.f('POWER',q.outputs[0],2.);c=s.f('POWER',q.outputs[1],2.);t=s.add(w,c)
    return s.mix(s.f('DIVIDE',c,s.f('MAXIMUM',t,1e-4)),WARM,COOL),s.mul(t,k)
def _mapmix(root,t0,c,power):
    g=D.node_groups.new('MC_MAPMIX','ShaderNodeTree');g.interface.new_socket('S',in_out='INPUT',socket_type='NodeSocketShader');g.interface.new_socket('S',in_out='OUTPUT',socket_type='NodeSocketShader')
    s=N('',root,g);gi=g.nodes.new('NodeGroupInput');go=g.nodes.new('NodeGroupOutput')
    ck=s.n('Value');o=ck.outputs[0];o.default_value=0;o.keyframe_insert('default_value',frame=1);o.default_value=20.;o.keyframe_insert('default_value',frame=601)
    from bpy_extras import anim_utils
    for ly in g.animation_data.action.layers:
        for st in ly.strips:
            for b in st.channelbags:
                for fc in b.fcurves:
                    for k in fc.keyframe_points:k.interpolation='LINEAR'
    d=s.f('SQRT',s.add(s.f('POWER',s.f('SUBTRACT',s.x,c[0]),2.),s.f('POWER',s.f('SUBTRACT',s.y,c[1]),2.)));u=s.f('SUBTRACT',s.f('SUBTRACT',o,t0-.12),s.f('DIVIDE',d,SPD));fac=s.ss(u,0.,.75)
    cx=s.n('CombineXYZ');s.lk(s.add(s.f('DIVIDE',s.f('SUBTRACT',s.x,MAP[0]),MAP[2]),.5),cx.inputs[0]);s.lk(s.add(s.f('DIVIDE',s.f('SUBTRACT',s.y,MAP[1]),MAP[3]),.5),cx.inputs[1])
    im=s.n('TexImage',extension='CLIP');im.image=D.images.load(DATA+'/m05_map.png',check_existing=True);s.lk(cx.outputs[0],im.inputs[0])
    e=s.n('Emission');s.lk(im.outputs[0],e.inputs[0]);e.inputs[1].default_value=power;_o['mappower']=e.inputs[1]
    m=s.n('MixShader');s.lk(fac,m.inputs[0]);g.links.new(e.outputs[0],m.inputs[1]);g.links.new(gi.outputs[0],m.inputs[2]);g.links.new(m.outputs[0],go.inputs[0]);return g
def _mats(root):
    M={}

    s=N('water',root);a=s.noise(.030,4,.55,(1.,.6,1.));b=s.noise(.16,3,.5,(1.,.55,1.));k=s.noise(.006,4,.6)
    M['water']=s.out(s.bsdf((.004,.007,.010),s.ss(k,.35,.7,.055,.20),0.,s.bump(s.add(a,s.mul(b,.22)),1.6,.75),Specular_IOR_Level=.6))

    s=N('land',root);big=s.noise(.004,5,.6);mid=s.noise(.022,6,.62);fine=s.noise(.16,5,.7);gr=s.noise(1.3,3,.7);sn=s.ss(s.add(s.mul(big,.35),s.mul(mid,.45),s.mul(fine,.25)),.42,.56)
    base=s.mix(s.ss(mid,.35,.65),(.060,.050,.034),(.032,.036,.022));base=s.mix(s.ss(gr,.5,.75,0.,.6),base,(.11,.085,.05));col=s.mix(s.mul(sn,s.ss(gr,.25,.55,.55,1.)),base,(.60,.61,.63))
    glue=s.mul(s.ss(s.noise(.05,3,.5),.66,.70),.5);side=s.ss(s.nz(),.5,.2);ply=s.ss(s.f('PINGPONG',s.mul(s.add(s.z,s.mul(s.noise(.02,2),.5)),1.),.55),.18,.30);wood=s.mix(ply,(.17,.095,.042),(.34,.21,.105));wood=s.mix(s.ss(s.noise(.4,4,.6,(1,1,.1)),.4,.7),wood,(.10,.062,.032));col=s.mix(side,col,wood)
    gc,gs=_glow(s,.62);em=s.n('Mix',data_type='RGBA',blend_type='MULTIPLY');em.inputs[0].default_value=1.;s.lk(gc,em.inputs[6]);s.lk(col,em.inputs[7])
    M['land']=s.out(s.bsdf(col,s.f('SUBTRACT',s.ss(fine,.3,.7,.8,.95),glue),0.,s.bump(s.add(s.mul(fine,1.),s.mul(gr,.5),s.mul(sn,.8)),.9,.9),em.outputs[2],s.mul(gs,1.)))

    s=N('road',root);u=s.n('SeparateXYZ');s.lk(s.n('UVMap').outputs[0],u.inputs[0]);v=s.f('ABSOLUTE',u.outputs[1]);n1=s.noise(.11,5,.65);n2=s.noise(.9,4,.7);sn=s.ss(s.add(s.mul(v,.55),s.mul(n1,.7),s.mul(n2,.25)),.80,1.02);col=s.mix(s.ss(n2,.3,.7),(.035,.034,.033),(.062,.060,.058));col=s.mix(sn,col,(.52,.52,.53))
    gc,gs=_glow(s,.75);em=s.n('Mix',data_type='RGBA',blend_type='MULTIPLY');em.inputs[0].default_value=1.;s.lk(gc,em.inputs[6]);s.lk(s.mix(.12,col,(.5,.5,.5)),em.inputs[7])
    M['road']=s.out(s.bsdf(col,s.ss(n1,.35,.65,.38,.8),0.,s.bump(n2,.15),em.outputs[2],s.mul(gs,1.)))

    s=N('bld',root);rv=s.attr('rv');uv=s.n('SeparateXYZ');s.lk(s.n('UVMap').outputs[0],uv.inputs[0]);U,H=uv.outputs[0],uv.outputs[1];wall=s.ss(s.nz(),.4,.2)
    cu,ch=3.4,3.5;fu=s.f('FRACT',s.f('DIVIDE',U,cu));fh=s.f('FRACT',s.f('DIVIDE',H,ch));w=s.mul(s.ss(s.f('ABSOLUTE',s.f('SUBTRACT',fu,.5)),.30,.27),s.ss(s.f('ABSOLUTE',s.f('SUBTRACT',fh,.52)),.27,.24),s.f('GREATER_THAN',H,.4),wall)
    cb=s.n('CombineXYZ');s.lk(s.f('FLOOR',s.f('DIVIDE',U,cu)),cb.inputs[0]);s.lk(s.f('FLOOR',s.f('DIVIDE',H,ch)),cb.inputs[1]);s.lk(s.mul(rv,913.),cb.inputs[2]);wn=s.n('TexWhiteNoise',noise_dimensions='3D');s.lk(cb.outputs[0],wn.inputs[0]);r1=wn.outputs[0]
    lit=s.f('GREATER_THAN',s.mul(rv,.42),r1);wc=s.n('SeparateColor');s.lk(wn.outputs[1],wc.inputs[0]);tint=s.mix(s.f('GREATER_THAN',wc.outputs[1],.80),(1.,.52,.18),(.80,.90,1.));tint=s.mix(s.mul(wc.outputs[2],.5),tint,(1.,.70,.36));bright=s.mul(w,lit,s.ss(wc.outputs[0],0.,1.,.25,1.5))
    n1=s.noise(.07,5,.6);n2=s.noise(.8,5,.65);st=s.noise(.5,4,.6,(1,1,.12));pal=s.f('FRACT',s.mul(rv,7.31));col=s.mix(pal,(.33,.29,.24),(.17,.11,.085));col=s.mix(s.ss(s.f('FRACT',s.mul(rv,3.77)),.6,.62),col,(.27,.28,.29));col=s.mix(s.mul(s.ss(st,.45,.75),.55),col,(.05,.045,.04));col=s.mix(s.mul(w,.92),col,(.012,.013,.015))
    roof=s.mix(s.ss(s.add(s.mul(n1,.5),s.mul(n2,.5)),.40,.55),(.055,.055,.058),(.64,.65,.67));col=s.mix(s.ss(s.nz(),.15,.35),col,roof)
    gc,gs=_glow(s,.55);up=s.f('EXPONENT',s.mul(s.f('SUBTRACT',s.z,LZ),-.13));em=s.n('Mix',data_type='RGBA',blend_type='MULTIPLY');em.inputs[0].default_value=1.;s.lk(gc,em.inputs[6]);s.lk(col,em.inputs[7])
    e2=s.n('Mix',data_type='RGBA');s.lk(s.f('MINIMUM',s.mul(bright,4.),1.),e2.inputs[0]);s.lk(em.outputs[2],e2.inputs[6]);s.lk(tint,e2.inputs[7])
    M['bld']=s.out(s.bsdf(col,s.ss(n2,.3,.7,.5,.85),0.,s.bump(s.add(s.mul(n2,.4),s.mul(w,-1.)),.25,.7),e2.outputs[2],s.add(s.mul(gs,up),s.mul(bright,.42))))

    s=N('tree',root);n=s.noise(.9,4,.7);r=s.n('ObjectInfo').outputs['Random'];col=s.mix(r,(.030,.026,.014),(.050,.036,.020));col=s.mix(s.ss(n,.4,.7),col,(.085,.062,.036));col=s.mix(s.mul(s.ss(s.nz(),.35,.85),s.ss(n,.38,.56)),col,(.66,.67,.69));gc,gs=_glow(s,.40);em=s.n('Mix',data_type='RGBA',blend_type='MULTIPLY');em.inputs[0].default_value=1.;s.lk(gc,em.inputs[6]);s.lk(col,em.inputs[7])
    M['tree']=s.out(s.bsdf(col,.9,0.,s.bump(n,1.2),em.outputs[2],gs))

    def paint(k,a,b=None):
        s=N(k,root);n=s.noise(.25,5,.62);st=s.noise(.7,4,.6,(1,1,.10));f=s.noise(1.5,4,.7);rv=s.attr('rv');col=a if b is None else s.mix(rv,a,b);col=s.mix(s.mul(s.ss(st,.5,.75),.6),col,(.09,.05,.03));col=s.mix(s.mul(s.ss(s.nz(),.6,.95),s.ss(s.add(s.mul(n,.6),s.mul(f,.4)),.40,.54)),col,(.64,.65,.67));gc,gs=_glow(s,.4);em=s.n('Mix',data_type='RGBA',blend_type='MULTIPLY');em.inputs[0].default_value=1.;s.lk(gc,em.inputs[6]);s.lk(col,em.inputs[7])
        return s.out(s.bsdf(col,s.ss(n,.3,.7,.35,.6),0.,s.bump(f,.12,.5),em.outputs[2],gs))
    M['tank']=paint('tank',(.50,.49,.46),(.33,.34,.34));M['steel']=paint('steel',(.045,.06,.07));M['crane']=paint('crane',(.10,.20,.30),(.42,.42,.40))
    for i,c in enumerate(((.24,.045,.03),(.035,.09,.18),(.30,.30,.28),(.27,.13,.03),(.05,.13,.08))):M[f'box{i}']=paint(f'box{i}',c)
    def em(k,col,st,sample=False):
        s=N(k,root);e=s.n('Emission');e.inputs[0].default_value=(*col,1);e.inputs[1].default_value=st;m=s.out(e.outputs[0],False)
        if not sample:m.cycles.emission_sampling='NONE'
        return m
    M['warm']=em('bulb_warm',WARM,7.);M['cool']=em('bulb_cool',COOL,7.);M['red']=em('bulb_red',(1.,.03,.01),9.);M['tail']=em('car_tail',(1.,.03,.01),5.);M['head']=em('car_head',(1.,.86,.62),9.)
    return M

def _curve(g,t0,inst=False):
    nn=g.nodes;L=g.links
    def m(op,a,b=None,c=None,cl=False):
        x=nn.new('ShaderNodeMath');x.operation=op;x.use_clamp=cl
        for i,v in enumerate((a,b,c)):
            if isinstance(v,bpy.types.NodeSocket):L.new(v,x.inputs[i])
            elif v is not None:x.inputs[i].default_value=v
        return x.outputs[0]
    fr=nn.new('GeometryNodeInputSceneTime').outputs['Frame'];at=nn.new('GeometryNodeInputNamedAttribute');at.data_type='FLOAT';at.inputs['Name'].default_value='dl';dl=next(o for o in at.outputs if o.enabled and o.name=='Attribute')
    u=m('DIVIDE',m('SUBTRACT',m('SUBTRACT',m('DIVIDE',m('SUBTRACT',fr,1.),30.),t0),dl),RISE,cl=True);w=m('SUBTRACT',u,1.);c1=1.4
    return m('MAXIMUM',m('ADD',m('ADD',m('MULTIPLY',m('POWER',w,3.),c1+1.),m('MULTIPLY',m('MULTIPLY',w,w),c1)),1.),.0015),m
def _gn_mesh(t0,z0):
    g=D.node_groups.new('MC_RISE','GeometryNodeTree');g.interface.new_socket('G',in_out='INPUT',socket_type='NodeSocketGeometry');g.interface.new_socket('G',in_out='OUTPUT',socket_type='NodeSocketGeometry');nn=g.nodes;L=g.links;gi=nn.new('NodeGroupInput');go=nn.new('NodeGroupOutput')
    k,m=_curve(g,t0);p=nn.new('GeometryNodeInputPosition');s=nn.new('ShaderNodeSeparateXYZ');L.new(p.outputs[0],s.inputs[0]);c=nn.new('ShaderNodeCombineXYZ');L.new(s.outputs[0],c.inputs[0]);L.new(s.outputs[1],c.inputs[1]);L.new(m('ADD',m('MULTIPLY',m('SUBTRACT',s.outputs[2],z0),k),z0),c.inputs[2]);sp=nn.new('GeometryNodeSetPosition');L.new(gi.outputs[0],sp.inputs[0]);L.new(c.outputs[0],sp.inputs['Position']);L.new(sp.outputs[0],go.inputs[0]);return g
def _gn_inst(name,t0,src):
    """render script"""
    g=D.node_groups.new(name,'GeometryNodeTree');g.interface.new_socket('G',in_out='INPUT',socket_type='NodeSocketGeometry');g.interface.new_socket('G',in_out='OUTPUT',socket_type='NodeSocketGeometry');nn=g.nodes;L=g.links;gi=nn.new('NodeGroupInput');go=nn.new('NodeGroupOutput')
    def A(n):
        a=nn.new('GeometryNodeInputNamedAttribute');a.data_type='FLOAT';a.inputs['Name'].default_value=n;return next(o for o in a.outputs if o.enabled and o.name=='Attribute')
    ci=nn.new('GeometryNodeCollectionInfo');ci.inputs['Collection'].default_value=src;ci.inputs['Separate Children'].default_value=True;ci.inputs['Reset Children'].default_value=True
    io=nn.new('GeometryNodeInstanceOnPoints');m2=nn.new('GeometryNodeMeshToPoints');L.new(gi.outputs[0],m2.inputs[0]);L.new(m2.outputs[0],io.inputs['Points']);L.new(ci.outputs[0],io.inputs['Instance']);io.inputs['Pick Instance'].default_value=True
    ix=nn.new('ShaderNodeMath');ix.operation='MODULO';L.new(nn.new('GeometryNodeInputIndex').outputs[0],ix.inputs[0]);ix.inputs[1].default_value=float(len(src.objects));L.new(ix.outputs[0],io.inputs['Instance Index'])
    cr=nn.new('ShaderNodeCombineXYZ');L.new(A('rz'),cr.inputs[2]);L.new(cr.outputs[0],io.inputs['Rotation']);sc=A('sc');cs=nn.new('ShaderNodeCombineXYZ');L.new(sc,cs.inputs[0]);L.new(sc,cs.inputs[1])
    if t0 is None:L.new(sc,cs.inputs[2])
    else:k,m=_curve(g,t0);L.new(m('MULTIPLY',sc,k),cs.inputs[2])
    L.new(cs.outputs[0],io.inputs['Scale']);L.new(io.outputs[0],go.inputs[0]);return g
def keyhide(o,pairs):
    for f,h in pairs:o.hide_render=h;o.keyframe_insert('hide_render',frame=f);
def two(name,me,root,t0,dl_at,fs):
    """render script"""
    a=obj(name+'_rise',me,root);md=a.modifiers.new('RISE','NODES');md.node_group=_o['rise'];keyhide(a,[(1,False),(fs,True)]);b=obj(name,me,root);keyhide(b,[(1,True),(fs,False)]);return a,b

def build(root,t0=1.25,c=(850.,0.),power=.5,fs=150,seed=503,bulbs=True):
    G=np.load(DATA+'/m05_geo.npz');R=random.Random(seed);rn=np.random.default_rng(seed);_o.clear();_o['mapmix']=_mapmix(root,t0,c,power);M=_mats(root);_o['M']=M;_o['rise']=_gn_mesh(t0,LZ);DL=lambda x,y:np.hypot(np.asarray(x)-c[0],np.asarray(y)-c[1])/SPD
    X0,X1,Y0,Y1=BB
    obj('water',npmesh('water',[(X0,Y0,WZ),(X1,Y0,WZ),(X1,Y1,WZ),(X0,Y1,WZ)],[0,1,2,3],[0],M['water']),root)

    LG=D.objects.new('MC_landroot',None);_col().objects.link(LG);LG.parent=root;LG.location=(0,0,WZ)
    v=G['land_v'];f=G['land_f'];a=v[f];cr=(a[:,1,0]-a[:,0,0])*(a[:,2,1]-a[:,0,1])-(a[:,1,1]-a[:,0,1])*(a[:,2,0]-a[:,0,0]);f=np.where(cr[:,None]>0,f,f[:,::-1]);h=LZ-WZ
    obj('land',npmesh('land',np.c_[v,np.full(len(v),h)],f.ravel(),np.arange(len(f))*3,M['land']),LG)
    P=G['shore'];n=G['shore_n'];V_=[];Lp=[];k=0;i=0
    for m in n:
        p=P[i:i+m];i+=m;q=m-1;V_+= [np.c_[p,np.full(m,-.6)],np.c_[p,np.full(m,h)]];j=np.arange(q);Lp.append(np.stack([k+j,k+j+1,k+m+j+1,k+m+j],1));k+=2*m
    Lp=np.vstack(Lp);obj('shore',npmesh('shore',np.vstack(V_),Lp.ravel(),np.arange(len(Lp))*4,M['land']),LG)
    from s05 import f as F
    for t,z in((0,.002),(t0,.002),(t0+.45,1.12),(t0+.75,1.)):LG.scale=(1,1,z);LG.keyframe_insert('scale',index=2,frame=F(t))

    WD={'motorway':(7.5,.34),'trunk':(7,.32),'primary':(6,.30),'secondary':(5,.28),'tertiary':(4.5,.26),'minor':(3.6,.22),'service':(2.2,.18),'rail':(1.6,.24)};V_=[];UV=[];Lp=[];k=0
    for kd,(w,z) in WD.items():
        P=G['rd_'+kd];i=0
        for m in G['rdn_'+kd]:
            p=P[i:i+m];i+=m
            if m<2:continue
            d=np.gradient(p,axis=0);d/=np.maximum(np.hypot(d[:,0],d[:,1]),1e-6)[:,None];nn=np.c_[-d[:,1],d[:,0]]*w;V_+=[np.c_[p-nn,np.full(m,h+z)],np.c_[p+nn,np.full(m,h+z)]];s=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];j=np.arange(m-1);Lp.append(np.stack([k+j,k+j+1,k+m+j+1,k+m+j],1));UV.append(np.stack([np.c_[s[:-1],-np.ones(m-1)],np.c_[s[1:],-np.ones(m-1)],np.c_[s[1:],np.ones(m-1)],np.c_[s[:-1],np.ones(m-1)]],1));k+=2*m
    Lp=np.vstack(Lp);obj('roads',npmesh('roads',np.vstack(V_),Lp.ravel(),np.arange(len(Lp))*4,M['road'],uv=np.concatenate(UV).reshape(-1,2)),LG)

    q=Q();DLs=[];P=G['b_v'];i=0
    for m,hh in zip(G['b_n'],G['b_h']):
        p=P[i:i+m];i+=m;m=int(m);v=[(x,y,LZ-.2) for x,y in p]+[(x,y,LZ+hh) for x,y in p];s=0;uv=[];fc=[]
        for j in range(m):
            jj=(j+1)%m;L=math.dist(p[j],p[jj]);uv.append([(s,0),(s+L,0),(s+L,hh),(s,hh)]);s+=L;fc.append((j,jj,m+jj,m+j))
        fc.append(tuple(range(m,2*m)));uv.append([(0,-9)]*m);n0=q.n;rv=R.random();q.add(v,fc,uv,0,rv);cx,cy=p.mean(0);dx,dy=np.ptp(p,axis=0)
        if dx*dy>700 and math.hypot(cx,cy)<3200:
            for _ in range(min(9,int(dx*dy/700)+1)):
                x,y=cx+R.uniform(-.28,.28)*dx,cy+R.uniform(-.28,.28)*dy;q.box(x,y,LZ+hh-.1,R.uniform(2,6),R.uniform(2,5),R.uniform(1.2,3.2),R.random()*3,0,.0)
        DLs+=[math.hypot(cx-c[0],cy-c[1])/SPD+R.uniform(0,.12)]*(q.n-n0)
    me=q.mesh('blds',[M['bld']]);me.attributes.new('dl','FLOAT','POINT').data.foreach_set('value',np.array(DLs,'f'));two('blds',me,root,t0,None,fs)
    q=Q();DLs=[]
    for x,y,a,d,w,hh in G['house']:
        ca,sa=math.cos(a),math.sin(a);T=lambda u,v,z:(x+u*ca-v*sa,y+u*sa+v*ca,z);u,v=w/2,d/2;z0,z1,z2=LZ-.2,LZ+hh,LZ+hh+R.uniform(2.,3.4);o=.45
        if R.random()<.5:u,v,ca,sa=v,u,-sa,ca
        B=[T(-u,-v,z0),T(u,-v,z0),T(u,v,z0),T(-u,v,z0),T(-u,-v,z1),T(u,-v,z1),T(u,v,z1),T(-u,v,z1),T(-u,0,z2),T(u,0,z2)];k=.28
        Rf=[T(-u-o,-v-o,z1-.35),T(u+o,-v-o,z1-.35),T(u+o,0,z2+k),T(-u-o,0,z2+k),T(u+o,v+o,z1-.35),T(-u-o,v+o,z1-.35)];rv=R.random();H=hh
        n0=q.n;q.add(B,[(0,1,5,4),(2,3,7,6),(1,2,6,9,5),(3,0,4,8,7)],[[(0,0),(2*u,0),(2*u,H),(0,H)],[(0,0),(2*u,0),(2*u,H),(0,H)],[(0,0),(2*v,0),(2*v,H),(v,H+2),(0,H)],[(0,0),(2*v,0),(2*v,H),(v,H+2),(0,H)]],0,rv);q.add(Rf,[(0,1,2,3),(3,2,4,5)],[[(0,-9)]*4]*2,0,rv)
        if R.random()<.4:p=T(R.uniform(-.5,.5)*u,R.uniform(.1,.3)*v,0);q.box(p[0],p[1],z1+.5,.8,.8,z2-z1+.6,a,0,rv)
        DLs+=[math.hypot(x-c[0],y-c[1])/SPD+R.uniform(0,.15)]*(q.n-n0)
    me=q.mesh('houses',[M['bld']]);me.attributes.new('dl','FLOAT','POINT').data.foreach_set('value',np.array(DLs,'f'));two('houses',me,root,t0,None,fs)

    q=Q();DLs=[];red=Q();wl=Q()
    def mark(x,y,n0):DLs.extend([math.hypot(x-c[0],y-c[1])/SPD]*(q.n-n0))
    for x,y,r,hh in G['tank']:
        n0=q.n;K=28;v=[(x+r*math.cos(2*math.pi*j/K),y+r*math.sin(2*math.pi*j/K),z) for z in(LZ-.2,LZ+hh) for j in range(K)]+[(x+r*.96*math.cos(2*math.pi*j/K),y+r*.96*math.sin(2*math.pi*j/K),LZ+hh+.02) for j in range(K)]+[(x,y,LZ+hh+r*.10)];rv=R.random()
        q.add(v,[(j,(j+1)%K,K+(j+1)%K,K+j) for j in range(K)]+[(K+j,K+(j+1)%K,2*K+(j+1)%K,2*K+j) for j in range(K)]+[(2*K+j,2*K+(j+1)%K,3*K) for j in range(K)],None,0,rv)
        for j in range(14):
            w=j/14*2.2+rv*6;q.box(x+(r+.6)*math.cos(w),y+(r+.6)*math.sin(w),LZ+j/14*hh,1.4,1.0,.25,w,1,rv)
        mark(x,y,n0)
        if R.random()<.5:wl.box(x+r*.8,y,LZ+hh+1.6,.8,.8,.8)
    for i in range(24):
        for j in range(26):
            x,y=300+i*17.5+(i//4)*14,520+j*14.5+(j//5)*18
            if R.random()<.18:continue
            nh=R.choice((1,2,3,3,4));n0=q.n
            for l in range(nh):q.box(x+R.uniform(-.2,.2),y+R.uniform(-.2,.2),LZ+.2+l*2.65,12.2,2.45,2.6,R.gauss(0,.004),3+R.randrange(5),0.);
            for w in(1,2):
                for l in range(R.choice((nh,max(1,nh-1)))):q.box(x,y+w*2.6,LZ+.2+l*2.65,12.2,2.45,2.6,R.gauss(0,.004),3+R.randrange(5),0.)
            mark(x,y,n0)
    for i,y in enumerate((560,660,765,900,1010,1120)):
        x=228+R.uniform(-3,3);n0=q.n;rv=float(i%2);z=LZ;up=i in(1,4)
        for sx in(0,28):
            for sy in(-9,9):q.bar((x+sx,y+sy,z),(x+sx,y+sy,z+46),1.6,m=2,at=rv)
            q.bar((x+sx,y-9,z+12),(x+sx,y+9,z+12),1.4,m=2,at=rv);q.bar((x+sx,y-9,z+45),(x+sx,y+9,z+45),1.8,m=2,at=rv)
        for sy in(-9,9):q.bar((x,y+sy,z+12),(x+28,y+sy,z+12),1.3,m=2,at=rv);q.bar((x,y+sy,z+12),(x+28,y+sy,z+45),1.,m=2,at=rv)
        for sy in(-3.5,3.5):
            q.bar((x-2,y+sy,z+47),(x+48,y+sy,z+47),1.3,2.2,m=2,at=rv);tip=(x-14,y+sy,z+98) if up else(x-58,y+sy,z+47);q.bar((x-2,y+sy,z+47),tip,1.2,2.,m=2,at=rv);q.bar((x+2,y+sy,z+46),(x+6,y+sy*.6,z+72),1.2,m=2,at=rv);q.bar((x+6,y+sy*.6,z+72),(x+46,y+sy,z+48),.6,m=2,at=rv)
            if not up:q.bar((x+6,y+sy*.6,z+72),(x-40,y+sy,z+48),.5,m=2,at=rv)
        q.box(x+36,y,z+48,14,8,6,0,2,rv);red.box(x+6,y,z+73,1.3,1.3,1.3);red.box(*((x-14,y,z+99) if up else(x-58,y,z+49)),1.3,1.3,1.3)
        for k in range(5):wl.box(x-46+k*20 if not up else x+k*9,y+4,z+45.4,1.,1.,.7)
        mark(x,y,n0)
    yb=373.;xa,xb=-160.,62.;n0=q.n
    for tx in(xa,xb):
        for sx in(-6,6):
            for sy in(-6,6):q.bar((tx+sx,yb+sy,WZ),(tx+sx,yb+sy,WZ+67),1.4,m=1)
        for l in range(8):
            z0,z1=WZ+3+l*8,WZ+11+l*8
            for A,B in(((-6,-6),(6,-6)),((6,-6),(6,6)),((6,6),(-6,6)),((-6,6),(-6,-6))):q.bar((tx+A[0],yb+A[1],z1),(tx+B[0],yb+B[1],z1),.7,m=1);q.bar((tx+A[0],yb+A[1],z0),(tx+B[0],yb+B[1],z1),.5,m=1)
        q.box(tx,yb,WZ+67,17,16,3,0,1);red.box(tx,yb,WZ+71,1.4,1.4,1.4);q.box(tx,yb,WZ-1,20,20,5,0,0)
    zs=WZ+42
    for sy in(-5,5):
        for z in(0,11):q.bar((xa+7,yb+sy,zs+z),(xb-7,yb+sy,zs+z),1.2,m=1)
        for k in range(16):
            w=(xb-xa-14)/16;x=xa+7+k*w;q.bar((x,yb+sy,zs),(x,yb+sy,zs+11),.7,m=1);q.bar((x,yb+sy,zs+(0 if k<8 else 11)),(x+w,yb+sy,zs+(11 if k<8 else 0)),.6,m=1)
    q.bar((xa+7,yb,zs),(xb-7,yb,zs),9,1.,m=1)
    for x0,x1 in((-430,xa-8),(xb+8,330)):
        q.bar((x0,yb,WZ+9),(x1,yb,WZ+9),7,2.4,m=1);x=x0+12
        while x<x1:q.box(x,yb,WZ-1,3,8,9,0,0);x+=30
    red.box((xa+xb)/2,yb-5.5,zs+3,1.5,1.5,1.5);mark(0,yb,n0)
    me=q.mesh('port',[M['tank'],M['steel'],M['crane'],*[M[f'box{i}'] for i in range(5)]]);me.attributes.new('dl','FLOAT','POINT').data.foreach_set('value',np.array(DLs,'f'));two('port',me,root,t0,None,fs)

    src=D.collections.new('MC_treesrc');near=[]
    def tuft(k,sub):
        import bmesh;b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=sub,radius=1.)
        for p in b.verts:c_=p.co.copy();n=mnoise.noise(c_*1.6+V((k*9,0,0)))*.42+mnoise.noise(c_*4.1+V((0,k*7,0)))*.30;p.co=c_*(1+n);p.co.z=p.co.z*(1.05+.1*k)+.75
        m=D.meshes.new(f'MC_tuft{k}');b.to_mesh(m);b.free();m.materials.append(M['tree']);m.polygons.foreach_set('use_smooth',[True]*len(m.polygons));o=D.objects.new(f'MC_tuft{k}',m);src.objects.link(o)
    for k in range(5):tuft(k,2)
    T_=G['tree'];r=np.hypot(T_[:,0],T_[:,1]);T_=T_[(r<1500)|(rn.random(len(r))<np.clip(1.35-r/3200,.10,1))];T_=np.r_[T_,G['bush']];nb=len(G['bush']);nt=len(T_);sc=rn.uniform(1.9,4.0,nt)*rn.choice([.8,1.,1.25],nt);sc[nt-nb:]=rn.uniform(.9,1.9,nb)
    me=D.meshes.new('MC_treepts');me.vertices.add(nt);me.vertices.foreach_set('co',np.c_[T_,np.full(nt,LZ)].astype('f').ravel())
    for k,a in(('sc',sc),('rz',rn.uniform(0,6.28,nt)),('dl',DL(T_[:,0],T_[:,1])+rn.uniform(0,.2,nt))):me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',a.astype('f'))
    for nm,tt,hd in(('trees_rise',t0,[(1,False),(fs,True)]),('trees',None,[(1,True),(fs,False)])):o=obj(nm,me,root);md=o.modifiers.new('T','NODES');md.node_group=_gn_inst('MC_'+nm,tt,src);keyhide(o,hd)

    if bulbs:
        P=G['lamp'];r=np.hypot(P[:,0],P[:,1]);P=P[(r<3800)|(rn.random(len(P))<.6)]
        for k,mk,sel in(('warm','warm',P[:,4]<7),('cool','cool',P[:,4]==7)):
            p=P[sel];z=LZ+np.where(p[:,4]<3,10.5,np.where(p[:,4]==7,13.,8.))+rn.uniform(-.4,.4,len(p));s=np.where(p[:,4]<3,.75,.6);o8=np.array([(1,0,0),(0,1,0),(-1,0,0),(0,-1,0),(0,0,1),(0,0,-1)]);v=(np.c_[p[:,0]+p[:,2]*1.5,p[:,1]+p[:,3]*1.5,z][:,None]+o8[None]*s[:,None,None]).reshape(-1,3);fc=np.array([(0,1,4),(1,2,4),(2,3,4),(3,0,4),(1,0,5),(2,1,5),(3,2,5),(0,3,5)]);Lp=(fc[None]+np.arange(len(p))[:,None,None]*6).reshape(-1,3);me=npmesh('bulb_'+k,v,Lp.ravel(),np.arange(len(Lp))*3,M[mk],at={'dl':np.repeat(DL(p[:,0],p[:,1])+.3,6)});two('bulb_'+k,me,root,t0,None,fs)
    for nm,qq,mk in(('red',red,'red'),('white',wl,'cool')):me=qq.mesh('lt_'+nm,[M[mk]]);v=np.empty(qq.n*3,'f');me.vertices.foreach_get('co',v);v=v.reshape(-1,3);me.attributes.new('dl','FLOAT','POINT').data.foreach_set('value',(DL(v[:,0],v[:,1])).astype('f'));two('lt_'+nm,me,root,t0,None,fs)
    return M
