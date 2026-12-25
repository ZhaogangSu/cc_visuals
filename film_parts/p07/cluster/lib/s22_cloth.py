"""render script"""
import bpy,os,json,math,struct
import numpy as np
from mathutils import Vector,Matrix,Euler
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../..'));CA=os.path.join(ROOT,'cluster','cache')
def _meta(): return json.load(open(CA+'/22_cloth.json'))
def _pc2(p,which=None):
    with open(p,'rb') as h: _,_,n,_,_,m=struct.unpack('<12siiffi',h.read(32));A=np.fromfile(h,'<f4',n*m*3)
    return A.reshape(m,n,3)

TX=os.path.join(ROOT,'cluster','textures','wool')
BASE=(.235,.205,.168);DARK=(.024,.040,.033);OAT=(.56,.495,.39);CHECK=.100;SIZE=(1.8,2.4)
class _G:
    """render script"""
    def __init__(s,t): s.t=t;s.L=t.links.new
    def N(s,typ,**k):
        n=s.t.nodes.new(typ)
        for a,b in k.items(): setattr(n,a,b)
        return n
    def put(s,sock,v):
        if hasattr(v,'is_output'): s.L(v,sock)
        elif v is not None: sock.default_value=v
    def m(s,op,a,b=None,c=None,clamp=False):
        q=s.N('ShaderNodeMath',operation=op,use_clamp=clamp)
        for i,v in enumerate((a,b,c)): s.put(q.inputs[i],v)
        return q.outputs[0]
    def v(s,op,a,b=None,scale=None):
        q=s.N('ShaderNodeVectorMath',operation=op);s.put(q.inputs[0],a);s.put(q.inputs[1],b)
        if scale is not None: s.put(q.inputs['Scale'],scale)
        return q.outputs['Value'] if op in('LENGTH','DOT_PRODUCT') else q.outputs[0]
    def noise(s,vec,scale,detail=2,rough=.5,color=False):
        q=s.N('ShaderNodeTexNoise');s.put(q.inputs['Vector'],vec);q.inputs['Scale'].default_value=scale;q.inputs['Detail'].default_value=detail;q.inputs['Roughness'].default_value=rough;return q.outputs[1 if color else 0]
    def ramp(s,x,a,b,c=0.,d=1.):
        q=s.N('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');s.put(q.inputs[0],x)
        for i,w in enumerate((a,b,c,d)): s.put(q.inputs[i+1],w)
        return q.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        q=s.N('ShaderNodeMix',data_type='RGBA',blend_type=mode);I=[x for x in q.inputs if x.enabled]
        for x,w in zip(I,(f,a,b)): s.put(x,w if hasattr(w,'is_output') or isinstance(w,(int,float)) else (*w,1))
        return [x for x in q.outputs if x.enabled][0]
def _img(n,srgb=False):
    im=bpy.data.images.load(os.path.join(TX,n),check_existing=True);im.colorspace_settings.name='sRGB' if srgb else 'Non-Color';return im
def _color(g,uv,twill=True):
    """render script"""
    c=g.mix(g.noise(uv,6,3),[x*.86 for x in BASE],[x*1.14 for x in BASE]);sp=g.N('ShaderNodeSeparateXYZ');g.L(g.v('ADD',uv,g.v('SCALE',g.v('SUBTRACT',g.noise(uv,520,2,color=True),(.5,.5,.5)),scale=.0026)),sp.inputs[0]);Y=[]
    for i in(0,1):
        q=g.m('MULTIPLY',g.m('FRACT',g.m('DIVIDE',g.m('ADD',sp.outputs[i],1.037),CHECK)),CHECK);y=c
        for at,w,col,k in((.022,.0095,DARK,.96),(.0445,.0016,DARK,.85),(.070,.0017,OAT,.80)):
            y=g.mix(g.m('MULTIPLY',g.ramp(g.m('ABSOLUTE',g.m('SUBTRACT',q,at)),w+.0008,w-.0008),k),y,col)
        Y.append(y)
    d=g.m('SINE',g.m('MULTIPLY',g.m('ADD',sp.outputs[0],sp.outputs[1]),2*math.pi/.0046))
    return g.mix(g.ramp(d,-.45,.45),Y[0],Y[1])
def _material():
    n='羊绒_面';m=bpy.data.materials.get(n)
    if m: return m
    m=bpy.data.materials.new(n)
    if not m.node_tree: m.use_nodes=True
    g=_G(m.node_tree);p=m.node_tree.nodes['Principled BSDF'];uv=g.N('ShaderNodeUVMap',uv_map='UVMap').outputs[0]
    scan='poly_wool_herringbone';mp=g.N('ShaderNodeMapping');g.L(uv,mp.inputs[0]);r=1/.272;mp.inputs['Scale'].default_value=(r,r,1);mp.inputs['Location'].default_value=(.13,.41,0)
    def tex(suf): q=g.N('ShaderNodeTexImage');q.image=_img(scan+suf);g.L(mp.outputs[0],q.inputs[0]);return q.outputs[0]
    tone=g.m('MULTIPLY',tex('_tone.jpg'),2.5);tone=g.m('ADD',g.m('MULTIPLY',tone,.85),.15)
    heather=g.m('ADD',g.m('MULTIPLY',g.noise(uv,900,3,.7),.7),.65)
    c=_color(g,uv);c=g.v('SCALE',c,scale=g.m('MULTIPLY',tone,heather))

    vo=g.N('ShaderNodeTexVoronoi');vo.inputs['Scale'].default_value=120;g.L(g.v('ADD',uv,g.v('SCALE',g.noise(uv,300,2,color=True),scale=.004)),vo.inputs['Vector']);sc=g.N('ShaderNodeSeparateColor');g.L(vo.outputs['Color'],sc.inputs[0])
    rad=g.m('ADD',g.m('MULTIPLY',sc.outputs[0],.42),-.12);pill=g.m('MULTIPLY',g.ramp(g.m('SUBTRACT',rad,vo.outputs['Distance']),0,.16),g.ramp(g.noise(uv,8,3),.50,.64))
    c=g.mix(g.m('MULTIPLY',pill,.35),c,[min(1,x*1.35+.02) for x in BASE]);g.L(c,p.inputs['Base Color'])
    p.inputs['Roughness'].default_value=.95;p.inputs['Specular IOR Level'].default_value=.10;p.inputs['Sheen Weight'].default_value=.30;p.inputs['Sheen Roughness'].default_value=.45;p.inputs['Sheen Tint'].default_value=(*[min(1,x*.8+.18) for x in BASE],1)
    nm=g.N('ShaderNodeNormalMap',uv_map='UVMap');g.L(tex('_nor.jpg'),nm.inputs['Color']);nm.inputs['Strength'].default_value=1.8
    h=g.m('ADD',g.m('MULTIPLY',tex('_disp.jpg'),1.1),g.m('ADD',g.m('MULTIPLY',pill,.9),g.m('MULTIPLY',g.noise(uv,1500,3,.75),.35)))
    bp=g.N('ShaderNodeBump');bp.inputs['Strength'].default_value=1.;bp.inputs['Distance'].default_value=.0011;g.L(h,bp.inputs['Height']);g.L(nm.outputs[0],bp.inputs['Normal']);g.L(bp.outputs[0],p.inputs['Normal'])
    m.diffuse_color=(*BASE,1);return m
def _hairmat(yarn=False):
    n='羊绒_'+('穗子' if yarn else '绒毛');m=bpy.data.materials.get(n)
    if m: return m
    m=bpy.data.materials.new(n)
    if not m.node_tree: m.use_nodes=True
    t=m.node_tree;g=_G(t);t.nodes.remove(t.nodes['Principled BSDF']);out=t.nodes['Material Output'];hr=g.N('ShaderNodeHairInfo').outputs['Random']
    if yarn: c=g.mix(hr,[x*.72 for x in BASE],[x*1.25 for x in BASE]);f=.30
    else: at=g.N('ShaderNodeAttribute',attribute_name='uvw');c=g.v('SCALE',_color(g,at.outputs['Vector']),scale=g.m('ADD',g.m('MULTIPLY',hr,.8),.85));f=.52
    d=g.N('ShaderNodeBsdfDiffuse');tr=g.N('ShaderNodeBsdfTranslucent');g.L(c,d.inputs[0]);g.L(g.v('POWER',c,(.8,.8,.8)),tr.inputs[0]);a=g.N('ShaderNodeMixShader');a.inputs[0].default_value=f;g.L(d.outputs[0],a.inputs[1]);g.L(tr.outputs[0],a.inputs[2])
    gl=g.N('ShaderNodeBsdfHair',component='Reflection');gl.inputs['RoughnessU'].default_value=.35;gl.inputs['RoughnessV'].default_value=.6;gl.inputs[0].default_value=(1,.96,.9,1);b=g.N('ShaderNodeMixShader');b.inputs[0].default_value=.07;g.L(a.outputs[0],b.inputs[1]);g.L(gl.outputs[0],b.inputs[2]);g.L(b.outputs[0],out.inputs[0]);return m

class _GG(_G):
    def cap(s,geo,val): q=s.N('GeometryNodeCaptureAttribute',domain='POINT');s.L(geo,q.inputs[0]);q.capture_items.new('FLOAT','v');s.L(val,q.inputs[1]);return q.outputs[0],q.outputs[1]
    def attr(s,name,typ='FLOAT_VECTOR'): q=s.N('GeometryNodeInputNamedAttribute',data_type=typ);q.inputs[0].default_value=name;return q.outputs[0]
    def setpos(s,geo,pos=None,off=None):
        q=s.N('GeometryNodeSetPosition');s.L(geo,q.inputs['Geometry'])
        if pos is not None:s.L(pos,q.inputs['Position'])
        if off is not None:s.L(off,q.inputs['Offset'])
        return q.outputs[0]
    def store(s,geo,name,val,typ='FLOAT_VECTOR',dom='POINT',sel=None):
        q=s.N('GeometryNodeStoreNamedAttribute',data_type=typ,domain=dom);q.inputs['Name'].default_value=name;s.L(geo,q.inputs[0]);s.put([x for x in q.inputs if x.enabled and x.name=='Value'][0],val)
        if sel is not None:s.L(sel,q.inputs['Selection'])
        return q.outputs[0]
    def rnd(s,a,b,seed,typ='FLOAT'): q=s.N('FunctionNodeRandomValue',data_type=typ);I=[x for x in q.inputs if x.enabled];I[0].default_value=a;I[1].default_value=b;I[-1].default_value=seed;return [x for x in q.outputs if x.enabled][0]
    def setmat(s,geo,mat): q=s.N('GeometryNodeSetMaterial');s.L(geo,q.inputs[0]);q.inputs['Material'].default_value=mat;return q.outputs[0]
    def join(s,*G):
        q=s.N('GeometryNodeJoinGeometry')
        for x in G:s.L(x,q.inputs[0])
        return q.outputs[0]
    def split(s,geo):
        """render script"""
        cm=s.N('FunctionNodeCompare',data_type='INT',operation='EQUAL');I=[x for x in cm.inputs if x.enabled];s.L(s.N('GeometryNodeInputMeshEdgeNeighbors').outputs[0],I[0]);I[1].default_value=0
        se=s.N('GeometryNodeSeparateGeometry',domain='EDGE');s.L(geo,se.inputs[0]);s.L([x for x in cm.outputs if x.enabled][0],se.inputs[1]);return se.outputs[0],se.outputs[1]
def _tree(n):
    t=bpy.data.node_groups.new(n,'GeometryNodeTree')
    for w in('INPUT','OUTPUT'): t.interface.new_socket('Geometry',in_out=w,socket_type='NodeSocketGeometry')
    g=_GG(t);return t,g,g.N('NodeGroupInput').outputs[0],g.N('NodeGroupOutput').inputs[0]
def _gn(thick,subdiv,pin=None):
    """render script"""
    n='羊绒毯_面_%d%s'%(subdiv,'_夹手机' if pin else '');t=bpy.data.node_groups.get(n)
    if t: return t
    t,g,gi,go=_tree(n);N=g.N;L=g.L;fr,body=g.split(gi);rest=g.attr('rest');nor=N('GeometryNodeInputNormal').outputs[0]
    s1=N('GeometryNodeSubdivisionSurface');L(body,s1.inputs['Mesh']);s1.inputs['Level'].default_value=1

    ri=g.m('ABSOLUTE',g.m('SUBTRACT',g.noise(rest,9,2,.55),.5));ri=g.m('MULTIPLY',g.ramp(ri,.055,0.),g.ramp(g.noise(rest,3.3,1),.42,.62))
    wv=g.m('ADD',g.m('MULTIPLY',g.m('SUBTRACT',g.noise(rest,17,2,.5),.5),.0075),g.m('MULTIPLY',ri,.0022));
    if pin:
        dv=g.v('SUBTRACT',rest,(pin[0],pin[1],0.));L_=g.v('LENGTH',dv);sx=N('ShaderNodeSeparateXYZ');L(dv,sx.inputs[0]);th=g.m('ARCTAN2',sx.outputs[1],sx.outputs[0]);th=g.m('ADD',g.m('MULTIPLY',th,5.),g.m('MULTIPLY',g.noise(rest,11,1),5.))
        fo=g.m('MULTIPLY',g.m('MULTIPLY',g.m('POWER',g.m('MULTIPLY_ADD',g.m('SINE',th),.5,.5),1.6),g.m('MULTIPLY',g.ramp(L_,.012,.034),g.ramp(L_,.125,.040))),.0105);wv=g.m('ADD',g.m('ADD',wv,fo),g.m('MULTIPLY',g.ramp(L_,.036,.004),-.0045))
    mid=g.setpos(s1.outputs[0],off=g.v('SCALE',nor,scale=wv))
    b0=g.setpos(mid,off=g.v('SCALE',nor,scale=-thick/2));ex=N('GeometryNodeExtrudeMesh');ex.inputs['Offset Scale'].default_value=thick;ex.inputs['Individual'].default_value=False;L(b0,ex.inputs['Mesh']);fl=N('GeometryNodeFlipFaces');L(b0,fl.inputs[0])

    U=g.v('SCALE',rest,scale=.2);top=g.store(ex.outputs['Mesh'],'uvs',(.97,.97,0.),dom='CORNER');top=g.store(top,'uvs',U,dom='CORNER',sel=ex.outputs['Top']);bot=g.store(fl.outputs[0],'uvs',g.v('ADD',U,(.45,0.,0.)),dom='CORNER')
    s2=N('GeometryNodeSubdivisionSurface');L(g.join(top,bot),s2.inputs['Mesh']);s2.inputs['Level'].default_value=max(0,subdiv-1);sm=N('GeometryNodeSetShadeSmooth');L(s2.outputs[0],sm.inputs[0]);L(g.join(g.setmat(sm.outputs[0],_material()),fr),go);return t
def _gn_fur(o):
    """render script"""
    t,g,gi,go=_tree('羊绒毯_毛');N=g.N;L=g.L;oi=N('GeometryNodeObjectInfo',transform_space='RELATIVE');oi.inputs[0].default_value=o;fr,body=g.split(oi.outputs['Geometry']);rest=g.attr('rest');nor=N('GeometryNodeInputNormal').outputs[0];sf=N('GeometryNodeSplineParameter').outputs['Factor'];val={}
    for nm,d in(('绒毛每平方厘米',3.),('绒毛长',.005),('绒毛粗',.000038)): q=N('ShaderNodeValue',name=nm);q.outputs[0].default_value=d;val[nm]=q.outputs[0]

    mc=N('GeometryNodeMeshToCurve');L(fr,mc.inputs[0]);ss=N('GeometryNodeCurveSplineType',spline_type='CATMULL_ROM');L(mc.outputs[0],ss.inputs[0]);rs=N('GeometryNodeResampleCurve');L(ss.outputs[0],rs.inputs[0]);rs.inputs['Count'].default_value=20
    ge=g.store(g.store(rs.outputs[0],'cn',nor),'ct',N('GeometryNodeInputTangent').outputs[0]);no,ta,_f=g.attr('cn'),g.attr('ct'),g.attr('tip','FLOAT')
    du=N('GeometryNodeDuplicateElements',domain='SPLINE');du.inputs['Amount'].default_value=14;L(ge,du.inputs[0]);di=du.outputs['Duplicate Index'];bi=g.v('CROSS_PRODUCT',ta,no)
    R=g.m('ADD',g.m('MULTIPLY',g.ramp(_f,.16,.10),g.ramp(_f,0,.05,.0010,.0016)),g.m('ADD',g.m('MULTIPLY',g.ramp(_f,.72,1.05),.0032),.0019));R=g.m('MULTIPLY',R,g.m('ADD',g.m('MULTIPLY',g.m('FRACT',g.m('MULTIPLY',di,.618)),.55),.5))
    an=g.m('ADD',g.m('MULTIPLY',di,2.3998),g.m('MULTIPLY',_f,23.));of=g.v('ADD',g.v('SCALE',no,scale=g.m('MULTIPLY',g.m('COSINE',an),R)),g.v('SCALE',bi,scale=g.m('MULTIPLY',g.m('SINE',an),R)))
    of=g.v('ADD',of,g.v('SCALE',g.v('SUBTRACT',g.noise(g.v('ADD',rest,g.v('SCALE',(1.,2.3,.7),scale=di)),90,1,color=True),(.5,.5,.5)),scale=g.m('MULTIPLY',_f,.006)))
    y=g.setpos(du.outputs[0],off=of);cr=N('GeometryNodeSetCurveRadius');L(y,cr.inputs[0]);cr.inputs['Radius'].default_value=.00055;G2=g.setmat(cr.outputs[0],_hairmat(True))

    sx=N('ShaderNodeSeparateXYZ');L(g.attr('uvs'),sx.inputs[0]);se=N('GeometryNodeSeparateGeometry',domain='FACE');L(body,se.inputs[0]);L(g.m('LESS_THAN',sx.outputs[0],.41),se.inputs[1])
    dp=N('GeometryNodeDistributePointsOnFaces',distribute_method='RANDOM');L(g.setpos(se.outputs[0],pos=rest),dp.inputs['Mesh']);L(g.m('MULTIPLY',g.m('MULTIPLY',val['绒毛每平方厘米'],10000.),g.attr('fuzz','FLOAT')),dp.inputs['Density']);dp.inputs['Seed'].default_value=22
    pt=g.store(dp.outputs['Points'],'uvw',N('GeometryNodeInputPosition').outputs[0]);pt=g.store(pt,'fz',g.attr('fuzz','FLOAT'),'FLOAT');src=g.store(body,'nn',nor)
    sd=N('ShaderNodeCombineXYZ');L(g.m('MULTIPLY',g.m('GREATER_THAN',g.rnd(0.,1.,3),.5),.45),sd.inputs[0]);suv=g.v('ADD',g.v('SCALE',g.attr('uvw'),scale=.2),sd.outputs[0])
    def samp(v):
        q=N('GeometryNodeSampleUVSurface',data_type='FLOAT_VECTOR');I={x.name:x for x in q.inputs if x.enabled};L(src,I['Mesh']);L(v,I['Value']);L(g.attr('uvs'),I['UV Map']);L(suv,I['Sample UV']);return [x for x in q.outputs if x.enabled][0]
    P=samp(N('GeometryNodeInputPosition').outputs[0]);NN=g.v('NORMALIZE',samp(g.attr('nn')))
    pt=g.store(pt,'n',NN);pt=g.setpos(pt,pos=g.v('ADD',P,g.v('SCALE',NN,scale=-.0003)))
    pt=g.store(pt,'len',g.m('MULTIPLY',val['绒毛长'],g.m('ADD',g.m('ADD',.40,g.m('MULTIPLY',g.rnd(0.,1.,5),.8)),g.m('MULTIPLY',g.m('GREATER_THAN',g.rnd(0.,1.,6),.97),1.5))),'FLOAT');pt=g.store(pt,'rv',g.rnd((-1,-1,-1),(1,1,1),9,'FLOAT_VECTOR'))
    ln=N('GeometryNodeCurvePrimitiveLine');ln.inputs['End'].default_value=(0,0,.001);rl=N('GeometryNodeResampleCurve');L(ln.outputs[0],rl.inputs[0]);rl.inputs['Count'].default_value=5
    c0,hf=g.cap(rl.outputs[0],sf);io=N('GeometryNodeInstanceOnPoints');L(pt,io.inputs['Points']);L(c0,io.inputs['Instance']);re=N('GeometryNodeRealizeInstances');L(io.outputs[0],re.inputs[0]);nn,rr,le=g.attr('n'),g.attr('rv'),g.attr('len','FLOAT')
    dirv=g.v('NORMALIZE',g.v('ADD',nn,g.v('SCALE',rr,scale=1.05)));s1=g.m('MULTIPLY',hf,le);curl=g.v('SCALE',g.v('CROSS_PRODUCT',dirv,rr),scale=g.m('MULTIPLY',g.m('MULTIPLY',g.m('SINE',g.m('MULTIPLY',hf,4.2)),le),.33));fall=g.v('SCALE',nn,scale=g.m('MULTIPLY',g.m('MULTIPLY',hf,s1),-.38))
    off=g.v('ADD',g.v('ADD',g.v('SCALE',dirv,scale=s1),curl),g.v('ADD',fall,g.v('SCALE',(0.,0.,-1.),scale=g.m('MULTIPLY',hf,.001))))
    hp=g.setpos(re.outputs[0],off=off);hc=N('GeometryNodeSetCurveRadius');L(hp,hc.inputs[0]);thin=g.m('POWER',g.m('MAXIMUM',g.attr('fz','FLOAT'),.02),-.4);L(g.m('MULTIPLY',g.m('MULTIPLY',val['绒毛粗'],thin),g.m('SUBTRACT',1.,g.m('MULTIPLY',hf,.75))),hc.inputs['Radius'])
    L(g.join(G2,g.setmat(hc.outputs[0],_hairmat())),go);return t

def _topo(M):
    """render script"""
    nx,ny,fr,dx=M['nx'],M['ny'],M['fringe'],M['dx'];F=[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(fr,ny-1-fr) for i in range(nx-1)]
    E=[(j*nx+i,(j+1)*nx+i) for j in [*range(fr),*range(ny-1-fr,ny-1)] for i in range(nx)];j,i=np.divmod(np.arange(nx*ny),nx);U=[np.stack([i*dx,j*dx],1)];T=[np.maximum(np.maximum(fr-j,j-(ny-1-fr)),0)/fr];n=nx*ny
    if M.get('extra'):
        for a in(0,1):
            for c in range(nx-1): E+=[(n+q,n+q+1) for q in range(fr)];n+=fr+1
            q=np.arange(fr+1);v=np.where(a==0,fr-q,ny-1-fr+q)*dx;c=np.repeat(np.arange(nx-1)+.5,fr+1)*dx;U.append(np.stack([c,np.tile(v,nx-1)],1));T.append(np.tile(q/fr,nx-1))
    return E,F,np.concatenate(U).astype(np.float32),np.concatenate(T).astype(np.float32)
def _object(co,M,thick,subdiv):
    E,F,uv,tip=_topo(M);me=bpy.data.meshes.new('BLANKET');me.from_pydata(co.tolist(),E,F)
    lp=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',lp);me.uv_layers.new(name='UVMap').uv.foreach_set('vector',uv[lp].ravel());me.materials.append(_material());me.shade_smooth();A=me.attributes
    A.new('rest','FLOAT_VECTOR','POINT').data.foreach_set('vector',np.concatenate([uv,uv[:,:1]*0],1).ravel());A.new('tip','FLOAT','POINT').data.foreach_set('value',tip);A.new('fuzz','FLOAT','POINT').data.foreach_set('value',np.ones(len(uv),np.float32))
    o=bpy.data.objects.get('BLANKET')
    if o: bpy.data.objects.remove(o)
    o=bpy.data.objects.new('BLANKET',me);bpy.context.scene.collection.objects.link(o);return o

def _key(owner,path,a,b,fn):
    for f in range(a,b+1): setattr(owner,path,fn(f));owner.keyframe_insert(path,frame=f)

def breath_time(f,start=1,stop=None):
    """render script"""
    t=float(f)
    if stop is not None and t>stop: x=min(t-stop,14.);t=stop+x-x*x/28.
    return (t-start)/30.
def _weights(M,sec,phase=0.):
    W=[]
    for i,p in enumerate(M['periods']):
        for h in(1,2):
            a=2*math.pi*h*(sec+phase)*30/p;W+= [math.cos(a),math.sin(a)]
    return W

def _linear(*X):
    for x in X:
        ac=x and x.animation_data and x.animation_data.action
        for l in(ac.layers if ac else ()):
            for st in l.strips:
                for bag in st.channelbags:
                    for fc in bag.fcurves:
                        for kp in fc.keyframe_points: kp.interpolation='LINEAR'
def blanket(clip='sleep',start=1,stop=None,settle=False,amp=1.,subdiv=2,thick=.0075,phase=0.):
    M=_meta();end=bpy.context.scene.frame_end+2;old=bpy.data.objects.get('羊绒毯')
    if old: old.hide_render=True;old.hide_viewport=True
    if clip=='sleep':
        A=_pc2(CA+'/22_sleep.pc2');o=_object(A[0],M,thick,subdiv);o.shape_key_add(name='静');ks=[]
        for i in range(1,len(A)): q=o.shape_key_add(name='呼吸%02d'%i);q.data.foreach_set('co',(A[0]+A[i]).ravel());q.slider_min=-4;q.slider_max=4;ks.append(q)
        for f in range(-1,(end if stop is None else min(end,stop+16))+1):
            for q,w in zip(ks,_weights(M,breath_time(f,start,stop),phase)): q.value=w*amp;q.keyframe_insert('value',frame=f)
    else:
        path=CA+'/22_throw.pc2';A=_pc2(path);o=_object(A[-1],M,thick,subdiv)
        if clip=='throw' or settle:
            md=o.modifiers.new('缓存','MESH_CACHE');md.cache_format='PC2';md.filepath=path;md.time_mode='FRAME';md.play_mode='CUSTOM';md.interpolation='LINEAR'
            _key(md,'eval_frame',min(0,start-1),min(end,start+(270 if clip=='throw' else 61)),lambda f:_index(clip,settle,f,start,M['throw_frames']))
    g=o.modifiers.new('厚度细皱','NODES');g.node_group=_gn(thick,subdiv,M['phone'].get('uv') if clip=='sleep' and M.get('phone') else None);h=bpy.data.hair_curves.new('BLANKET_FUR');h=bpy.data.objects.new('BLANKET_FUR',h);bpy.context.scene.collection.objects.link(h);h.parent=o;h.modifiers.new('绒毛流苏','NODES').node_group=_gn_fur(o);o['s22']=json.dumps(dict(clip=clip,start=start,stop=stop,settle=settle,amp=amp,phase=phase));_set(o,3.);_linear(o,o.data.shape_keys);return o
def blankets(*a,**k): return [blanket(*a,**k)]

def positions(o,f):
    """render script"""
    M=_meta();c=json.loads(o['s22'])
    if c['clip']=='sleep': A=_pc2(CA+'/22_sleep.pc2');P=A[0]+np.tensordot(np.array(_weights(M,breath_time(f,c['start'],c['stop']),c['phase']),np.float32)*c['amp'],A[1:],1)
    else:
        A=_pc2(CA+'/22_throw.pc2');x=min(len(A)-1.,max(0.,_index(c['clip'],c['settle'],f,c['start'],M['throw_frames'])));i=min(int(x),len(A)-2);P=A[i]+(A[i+1]-A[i])*(x-i)
    return P[:M['ny']*M['nx']].reshape(M['ny'],M['nx'],3)
def surface(o,f,u,v,lift=.004):
    """render script"""
    P=positions(o,f);y=v*(P.shape[0]-1);x=u*(P.shape[1]-1);j=min(int(y),P.shape[0]-2);i=min(int(x),P.shape[1]-2);a,b=y-j,x-i
    p=(P[j,i]*(1-a)*(1-b)+P[j+1,i]*a*(1-b)+P[j,i+1]*(1-a)*b+P[j+1,i+1]*a*b);n=np.cross(P[j,i+1]-P[j,i]+P[j+1,i+1]-P[j+1,i],P[j+1,i]-P[j,i]+P[j+1,i+1]-P[j,i+1]);n/=np.linalg.norm(n)+1e-9;n=n if n[2]>0 else -n
    return Vector((p+n*lift).tolist()),Vector(n.tolist())
def fur(B,cam,frames=(1,120),samples=7,total=1500000,length=.0050,dmax=110.):
    """render script"""
    B=B if isinstance(B,(list,tuple)) else [B];S=bpy.context.scene;now=S.frame_current;fs=list(frames) if len(frames)>2 else [int(round(x)) for x in np.linspace(frames[0],frames[-1],samples)];M=_meta();W=[np.zeros((M['ny'],M['nx']),np.float32) for _ in B]
    off=[m for o in B for q in(o,_furob(o)) for m in q.modifiers if m.show_viewport]
    for m in off: m.show_viewport=False
    try:
        for f in fs:
            S.frame_set(f);w2c=np.array(cam.matrix_world.normalized().inverted());tx=cam.data.sensor_width/2/cam.data.lens;ty=tx*S.render.resolution_y/S.render.resolution_x
            for o,w in zip(B,W):
                q=positions(o,f)@w2c[:3,:3].T+w2c[:3,3];d=np.maximum(-q[...,2],1e-3);seen=(q[...,2]<0)&(abs(q[...,0])<d*tx*1.12+.05)&(abs(q[...,1])<d*ty*1.12+.05);np.maximum(w,np.where(seen,np.clip((.42/(d*50/cam.data.lens))**2,.03,1),0),out=w)
    finally:
        for m in off: m.show_viewport=True
        S.frame_set(now)
    area=sum(float(w.sum()) for w in W)*(M['dx']*100)**2;dens=min(dmax,total/max(area,1))
    for o,w in zip(B,W):
        v=o.data.attributes['fuzz'].data;a=np.zeros(len(v),np.float32);a[:w.size]=w.ravel();v.foreach_set('value',a);o.data.update_tag();_set(o,dens,length)
    print('## 绒毛 每平方厘米 %.1f 根，共约 %d 根'%(dens,dens*area));return dens
def _furob(o): return next(c for c in o.children if c.name.startswith('BLANKET_FUR'))
def _set(o,dens,length=.0050,rad=.000038):
    h=_furob(o);t=h.modifiers[0].node_group
    for n,v in(('绒毛每平方厘米',dens),('绒毛长',length),('绒毛粗',rad)): t.nodes[n].outputs[0].default_value=v
    o.update_tag();h.update_tag()
def _index(clip,settle,f,start,T):
    X=range(len(T))
    if clip=='throw': return float(np.interp(f-start+1,T,X))
    return float(np.interp(74+196*(1-(1-min(1,max(0,(f-start)/60)))**2.6),T,X)) if settle else len(T)-1.

_P=json.load(open(CA+'/22_cloth.json')).get('phone') if os.path.exists(CA+'/22_cloth.json') else None
PHONE_SLEEP=(tuple(_P['loc']),tuple(_P['rot'])) if _P else ((1.0,-2.3,.66),(0,0,0))
def phone(obj,a=1,b=None,start=1,stop=None,amp=1.,phase=0.):
    """render script"""
    o=bpy.data.objects[obj] if isinstance(obj,str) else obj;M=_meta();A=_pc2(CA+'/22_sleep.pc2');idx=_P['verts'] if _P else [0];D=A[1:,idx].mean(1);o.rotation_mode='XYZ';o.rotation_euler=PHONE_SLEEP[1]
    for f in range(a,(b or bpy.context.scene.frame_end+1)+1):
        o.location=Vector(PHONE_SLEEP[0])+Vector((np.array(_weights(M,breath_time(f,start,stop),phase))@D*amp).tolist());o.keyframe_insert('location',frame=f)
    o.keyframe_insert('rotation_euler',frame=a);return o
