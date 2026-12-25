"""render script"""
import bpy,bmesh,math,os
import numpy as np
from mathutils import Vector
D=bpy.data;TEX=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','tex','bridge')
WIND=(9.5,3.0,-1.6);SEA=-76.
def _S():return bpy.context.scene
def _col():
    c=D.collections.get('BRIDGE_FX')
    if not c:c=D.collections.new('BRIDGE_FX');_S().collection.children.link(c)
    return c
def _drop(pre):
    for o in [o for o in D.objects if o.name.startswith(pre)]:D.objects.remove(o,do_unlink=True)
    for g in [g for g in D.node_groups if g.name.startswith(pre)]:D.node_groups.remove(g)
def _mat(n):
    m=D.materials.get(n)
    if not m:m=D.materials.new(n);m.use_nodes=True
    return m
def _hide(col):
    c=D.collections.get(col)
    if c:c.hide_render=c.hide_viewport=True
def _linear(idb):
    a=idb.animation_data and idb.animation_data.action
    if not a:return
    for l in a.layers:
        for s in l.strips:
            for b in s.channelbags:
                for f in b.fcurves:
                    for k in f.keyframe_points:k.interpolation='LINEAR'
                    f.extrapolation='LINEAR'
class G:
    """render script"""
    def __init__(s,tree):s.t=tree;s.sh=tree.type=='SHADER'
    def put(s,sock,v):
        if hasattr(v,'is_output'):s.t.links.new(v,sock)
        elif v is not None:
            try:sock.default_value=v
            except Exception:sock.default_value=(v,)*3
    def n(s,typ,_out=0,_set=None,**kw):
        x=s.t.nodes.new(typ)
        for k,v in(_set or {}).items():setattr(x,k,v)
        for k,v in kw.items():
            k=k.replace('_',' ');s.put(x.inputs[int(k[1:])] if k[0]=='i' and k[1:].isdigit() else x.inputs[k],v)
        return x.outputs[_out] if _out is not None else x
    def m(s,op,a,b=None,c=None):return s.n('ShaderNodeMath',_set={'operation':op},i0=a,i1=b,i2=c)
    def v(s,op,a,b=None,scale=None):
        x=s.t.nodes.new('ShaderNodeVectorMath');x.operation=op;s.put(x.inputs[0],a)
        if b is not None:s.put(x.inputs[1],b)
        if scale is not None:s.put(x.inputs['Scale'],scale)
        return x.outputs['Value' if op in('LENGTH','DOT_PRODUCT','DISTANCE') else 'Vector']
    def mr(s,x,a,b,c=0.,d=1.,smooth=True):
        n=s.t.nodes.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR'
        for i,q in enumerate((x,a,b,c,d)):s.put(n.inputs[i],q)
        return n.outputs[0]
    def xyz(s,v):x=s.n('ShaderNodeSeparateXYZ',None,i0=v);return x.outputs
    def comb(s,a,b,c):return s.n('ShaderNodeCombineXYZ',i0=a,i1=b,i2=c)
    def value(s,name,keys):
        x=s.t.nodes.new('ShaderNodeValue');x.name=x.label=name
        for f,q in keys:x.outputs[0].default_value=q;x.outputs[0].keyframe_insert('default_value',frame=f)
        return x.outputs[0]
def _clock(frames,clock):
    c=clock or(lambda f:f/30.);fs=list(range(-1,frames+3)) if clock else [0,frames+1];return [(f,float(c(f))) for f in fs]

def water(frames,wind=WIND,clock=None,chop=1.,rough=1.):
    """render script"""
    m=D.materials['海水'];t=m.node_tree
    if t.animation_data:t.animation_data_clear()
    t.nodes.clear();g=G(t);T=g.value('T',_clock(frames,clock));_linear(t)
    P=g.n('ShaderNodeNewGeometry','Position');dist=g.n('ShaderNodeCameraData','View Distance')
    w=Vector((wind[0],wind[1],0)).normalized();ang=math.atan2(w.y,w.x)
    def layer(scale,speed,turn,stretch,evolve,detail,rough_):
        a=ang+turn;dx=Vector((math.cos(a),math.sin(a),0));dy=Vector((-math.sin(a),math.cos(a),0))
        u=g.m('SUBTRACT',g.v('DOT_PRODUCT',P,dx),g.m('MULTIPLY',T,speed));v_=g.m('MULTIPLY',g.v('DOT_PRODUCT',P,dy),stretch)
        return g.n('ShaderNodeTexNoise',_set={'noise_dimensions':'4D'},Vector=g.comb(u,v_,0.),W=g.m('MULTIPLY',T,evolve),Scale=scale,Detail=detail,Roughness=rough_)
    A=layer(.034,6.5,.15,.42,.10,2.,.45);A2=layer(.052,5.,-.55,.55,.13,1.,.4)
    B=layer(.17,3.2,-.25,.5,.35,2.,.5);C=layer(.95,1.4,.35,.6,.9,2.,.55)
    fa=g.mr(dist,150,1300,1,.22);fb=g.mr(dist,200,1200,1,.07);vz=g.m('ABSOLUTE',g.xyz(g.n('ShaderNodeNewGeometry','Incoming'))[2]);fa=g.m('MAXIMUM',fa,g.mr(vz,.10,.40,0.,1.));fb=g.m('MAXIMUM',fb,g.mr(vz,.10,.40,0.,.85));fc=g.mr(dist,60,420,1,0)
    gust=g.n('ShaderNodeTexNoise',_set={'noise_dimensions':'3D'},Vector=g.v('ADD',P,g.v('SCALE',tuple(-7.*x for x in w),scale=T)),Scale=.0042,Detail=2.)
    gu=g.mr(gust,.36,.64,.55,1.35)
    h=g.m('MULTIPLY',g.m('ADD',g.m('MULTIPLY',A,.95*chop),g.m('MULTIPLY',A2,.55*chop)),fa)
    h=g.m('ADD',h,g.m('MULTIPLY',g.m('MULTIPLY',B,.40*chop),g.m('MULTIPLY',fb,gu)));h=g.m('ADD',h,g.m('MULTIPLY',g.m('MULTIPLY',C,.085*chop),g.m('MULTIPLY',fc,gu)))
    bump=g.n('ShaderNodeBump',Height=h,Strength=1.,Distance=1.)
    r=g.m('ADD',g.m('MULTIPLY',g.m('SUBTRACT',1.,fc),.05),g.m('MULTIPLY',g.m('SUBTRACT',1.,fb),.02));r=g.m('MULTIPLY',g.m('ADD',.11,r),g.m('MULTIPLY',g.mr(gu,.55,1.35,.82,1.15),rough))
    b=t.nodes.new('ShaderNodeBsdfPrincipled');b.inputs['Base Color'].default_value=(.0035,.0065,.0085,1);b.inputs['IOR'].default_value=1.334
    g.put(b.inputs['Roughness'],r);g.put(b.inputs['Normal'],bump)

    cr=g.m('MULTIPLY',g.mr(B,.63,.74),g.m('MULTIPLY',g.mr(A,.52,.62),g.mr(C,.42,.6)));cr=g.m('MULTIPLY',cr,g.mr(gu,.7,1.2))
    fo=g.n('ShaderNodeBsdfDiffuse',Color=(.55,.6,.62,1));fe=g.n('ShaderNodeEmission',Color=(.6,.75,.85,1),Strength=.012);fo=g.n('ShaderNodeAddShader',i0=fo,i1=fe)
    mx=g.n('ShaderNodeMixShader',i0=g.m('MULTIPLY',cr,.55),i1=b.outputs[0],i2=fo)
    out=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(mx,out.inputs[0]);m.cycles.emission_sampling='NONE'
    if m.get('雾'):del m['雾'];_fogmat(m)
    return m

def _islands(o,mat=None,label=False):
    """render script"""
    me=o.data;nl=len(me.loops);lv=np.empty(nl,np.int64);me.loops.foreach_get('vertex_index',lv);np_=len(me.polygons);ls=np.empty(np_,np.int64);lt=np.empty(np_,np.int64);mi=np.empty(np_,np.int64)
    me.polygons.foreach_get('loop_start',ls);me.polygons.foreach_get('loop_total',lt);me.polygons.foreach_get('material_index',mi)
    co=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',co);co=co.reshape(-1,3)
    k=[i for i,x in enumerate(me.materials) if x and x.name==mat] if mat else None;keep=np.isin(mi,k) if mat else np.ones(np_,bool)
    pid=np.repeat(np.arange(np_),lt);sel=keep[pid];v=lv[sel];first=lv[ls][pid][sel];lab=np.arange(len(co))
    while True:
        a=np.minimum(lab[v],lab[first]);new=lab.copy();np.minimum.at(new,v,a);np.minimum.at(new,first,a);new=new[new]
        if (new==lab).all():break
        lab=new
    u,inv=np.unique(lab[np.unique(v)],return_inverse=True);vs=np.unique(v);c=np.zeros((len(u),3));n=np.bincount(inv)
    for i in range(3):c[:,i]=np.bincount(inv,co[vs,i])/n
    M=np.array(o.matrix_world);c=c@M[:3,:3].T+M[:3,3]
    return (c,vs,inv) if label else c
def _merge(p,cell):
    """render script"""
    if not len(p):return p
    _,i=np.unique(np.round(p/cell).astype(int),axis=0,return_inverse=True);i=i.ravel();n=np.bincount(i);return np.stack([np.bincount(i,p[:,k])/n for k in range(3)],1)
def lamps_of_bridge():
    """render script"""
    bpy.context.view_layer.update();r={};O=D.objects
    if '项链灯' in O:r['项链']=_islands(O['项链灯'])
    q=[tuple(o.matrix_world.translation) for o in O if o.type=='LIGHT' and o.name.startswith('桥灯_')];r['路灯']=np.array(q) if q else np.zeros((0,3))
    if '引桥' in O:r['引桥']=_merge(_islands(O['引桥'],'桥灯头'),2.)
    r['红灯']=np.concatenate([_islands(o,'航空红灯') for o in O if o.name.startswith('桥塔') and o.type=='MESH'] or [np.zeros((0,3))])
    for i,n in enumerate(('岸钠','岸白','岸冷')):
        if f'岸灯{i}' in O:r[n]=_islands(O[f'岸灯{i}'])
    for n in('船暖','船白'):
        if 'BFX_'+n in O:r[n]=_islands(O['BFX_'+n])
    return r

FOG=dict(color=(.0062,.0062,.0066),dens=1/5200.,cap=.86)
def _fogmat(m):
    if m.get('雾') and m.node_tree and m.node_tree.nodes.get('BFX雾色'):m.node_tree.nodes['BFX雾色'].inputs[0].default_value=(*FOG['color'],1);return
    if m.get('雾') or not m.node_tree:return
    t=m.node_tree;out=next((n for n in t.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output),None)
    if not out or not out.inputs[0].links:return
    src=out.inputs[0].links[0].from_socket;g=G(t);d=g.n('ShaderNodeCameraData','View Distance')
    f=g.m('MULTIPLY',g.m('SUBTRACT',1.,g.m('EXPONENT',g.m('MULTIPLY',d,-FOG['dens']))),FOG['cap'])
    lp=g.t.nodes.new('ShaderNodeLightPath');f=g.m('MULTIPLY',f,g.m('MAXIMUM',lp.outputs['Is Camera Ray'],lp.outputs['Is Glossy Ray']))
    e=g.n('ShaderNodeEmission',Color=(*FOG['color'],1),Strength=1.);e.node.name='BFX雾色';x=g.n('ShaderNodeMixShader',i0=f,i1=src,i2=e);t.links.new(x,out.inputs[0])
    lit=any(n.type=='EMISSION' and n!=e.node or n.type=='BSDF_PRINCIPLED' and (n.inputs['Emission Strength'].is_linked or n.inputs['Emission Strength'].default_value>0) for n in t.nodes)
    if not lit:m.cycles.emission_sampling='NONE'
    m['雾']=1
def _camnodes(g,cam):
    x=g.t.nodes.new('GeometryNodeObjectInfo');x.transform_space='ORIGINAL';x.inputs['Object'].default_value=cam;rot=x.outputs['Rotation'];p=x.outputs['Location']
    ax=lambda v:g.n('FunctionNodeRotateVector',Vector=v,Rotation=rot);return p,ax((1.,0,0)),ax((0,1.,0)),ax((0,0,-1.))
def _gn(name,o):
    t=D.node_groups.new(name,'GeometryNodeTree');t.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');t.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    md=o.modifiers.new(name,'NODES');md.node_group=t;g=G(t);return g,t.nodes.new('NodeGroupInput').outputs[0],t.nodes.new('NodeGroupOutput').inputs[0]
def _attr(me,name,arr,typ='FLOAT_VECTOR'):
    a=me.attributes.new(name,typ,'POINT');a.data.foreach_set('vector' if typ=='FLOAT_VECTOR' else 'value',np.asarray(arr,np.float32).ravel())
def _read(g,name,typ='FLOAT_VECTOR'):return g.n('GeometryNodeInputNamedAttribute',_set={'data_type':typ},Name=name)
def haze(cam,frames,mode='sea',glare=1.,mirror=None):
    """render script"""
    _drop('BFX_晕灯')
    for o in D.objects:
        if o.name.startswith(('桥灯晕','项链灯晕')):o.hide_render=o.hide_viewport=True
    for c in('桥_路面','桥_桥身','灯_项链','桥_缆索','桥_桥塔','桥_引桥','桥_指示牌','远景','车流'):
        for o in list(D.collections[c].all_objects) if c in D.collections else []:
            if o and o.type=='MESH':
                for m in o.data.materials:
                    if m:_fogmat(m)
    L=lamps_of_bridge();sea=mode=='sea'

    K={'项链':((.62,.90,1.),  (.85 if sea else 1.5), 2.6,.0042),'路灯':((1.,.66,.36), 2.0,3.4,.0042),'引桥':((1.,.66,.36),1.5,3.4,.0040),'红灯':((1.,.05,.02),3.2,5.,.0070),
       '岸钠':((1.,.46,.15),.26,4.,.0021),'岸白':((1.,.74,.48),.22,4.,.0021),'岸冷':((.66,.84,1.),.40,4.,.0021),'船暖':((1.,.72,.42),.9,3.,.0030),'船白':((.9,.96,1.),1.3,3.,.0036)}
    pos=[];col=[];rad=[]
    for i,(k,p) in enumerate(L.items()):
        if not len(p) or k not in K:continue
        c,gain,r0,ra=K[k];n=len(p);rg=np.random.default_rng(40+i);j=rg.uniform(.72,1.22,(n,1));pos.append(p);cc=np.tile(np.array(c)[None],(n,1))
        if k=='项链' and _NECK and len(_NECK['c'])==n:cc=_NECK['c'];j=np.ones((n,1))
        if k in('路灯','引桥'):
            ch=[_lampchar(round(q[1]/30.48),1 if q[0]>0 else -1) for q in p];cc=np.array([_bb(a)*b for a,b in ch]);j=np.ones((n,1))
        if k in _SHORE and len(_SHORE[k])==n:
            q=_SHORE[k];pos[-1]=q[:,:3];col.append(q[:,3:6]*2.1);rad.append(np.array([[r0,ra*1.9,0]])*q[:,6:7]);continue
        col.append(cc*gain*j);rad.append(np.tile([[r0,ra,0]],(n,1))*(.75+.35*j))
    S=_S();S.cycles.transparent_max_bounces=max(96,S.cycles.transparent_max_bounces)
    return _cards('BFX_晕灯',cam,np.concatenate(pos),np.concatenate(col),np.concatenate(rad),glare,mirror if mirror is not None else not sea)
def _cards(name,cam,pos,col,rad,glare=1.,mirror=False,vel=None,clock=None,frames=0,root=None,gain=None,span=1040.):
    n=len(pos);crn=np.tile(np.array([[-1,-1,0],[1,-1,0],[1,1,0],[-1,1,0]],float),(n,1));me=D.meshes.new(name);me.from_pydata(np.repeat(pos,4,0).tolist(),[],np.arange(n*4).reshape(-1,4).tolist())
    _attr(me,'k',crn);_attr(me,'c',np.repeat(col,4,0));_attr(me,'r',np.repeat(rad,4,0));o=D.objects.new(name,me);_col().objects.link(o)
    o.visible_shadow=o.visible_diffuse=False;o.visible_glossy=bool(mirror);o.visible_transmission=True;o.cycles.use_motion_blur=False
    g,gi,go=_gn(name,o);cp,rt,up,fw=_camnodes(g,cam);P=g.n('GeometryNodeInputPosition')
    if vel is not None:
        _attr(me,'vy',np.repeat(vel,4),'FLOAT');T=g.value('T',_clock(frames,clock));_linear(g.t);x=g.xyz(P);y=g.m('ADD',x[1],g.m('MULTIPLY',_read(g,'vy','FLOAT'),T));P=g.comb(x[0],g.m('WRAP',y,span,-span),x[2])
    if root is not None:
        oi=g.t.nodes.new('GeometryNodeObjectInfo');oi.transform_space='ORIGINAL';oi.inputs['Object'].default_value=root;P=g.n('FunctionNodeTransformPoint',Vector=P,Transform=oi.outputs['Transform'])
    to=g.v('SUBTRACT',cp,P);d=g.v('LENGTH',to);k=g.xyz(_read(g,'k'));r=g.xyz(_read(g,'r'))
    R=g.m('ADD',g.m('MULTIPLY',r[0],g.mr(d,2,40,.35,1.)),g.m('MULTIPLY',g.m('MULTIPLY',r[1],glare),d))
    off=g.v('ADD',g.v('SCALE',rt,scale=g.m('MULTIPLY',k[0],R)),g.v('SCALE',up,scale=g.m('MULTIPLY',k[1],R)));near=g.v('SCALE',g.v('NORMALIZE',to),scale=g.m('MINIMUM',g.m('MULTIPLY',d,.05),1.2 if vel is None and root is None else 26.))
    front=g.v('DOT_PRODUCT',g.v('NORMALIZE',g.v('SCALE',to,scale=-1.)),fw);sp=gi
    if gain:
        gv=g.value('GAIN',gain);_linear(g.t);sp=g.n('GeometryNodeStoreNamedAttribute',_set={'data_type':'FLOAT_VECTOR','domain':'POINT'},Geometry=sp,Name='c',Value=g.v('SCALE',_read(g,'c'),scale=gv))
    if vel is not None:
        toy=g.xyz(g.v('NORMALIZE',to))[1];face=g.m('MULTIPLY',toy,r[2]);sp=g.n('GeometryNodeStoreNamedAttribute',_set={'data_type':'FLOAT_VECTOR','domain':'POINT'},Geometry=sp,Name='c',Value=g.v('SCALE',_read(g,'c'),scale=g.mr(face,-.25,.6,.0,1.)))
    sp=g.n('GeometryNodeSetPosition',Geometry=sp,Position=g.v('ADD',P,g.v('ADD',off,near)))
    if not o.visible_glossy:sp=g.n('GeometryNodeDeleteGeometry',_set={'domain':'FACE'},Geometry=sp,Selection=g.n('FunctionNodeCompare',_set={'data_type':'FLOAT','operation':'LESS_THAN'},A=front,B=.05))
    m=_mat('BFX_晕');m.node_tree.nodes.clear();me.materials.append(m);g.put(go,g.n('GeometryNodeSetMaterial',Geometry=sp,Material=m))
    q=G(m.node_tree);kk=q.n('ShaderNodeAttribute','Vector',_set={'attribute_name':'k'});cc=q.n('ShaderNodeAttribute','Color',_set={'attribute_name':'c'});r=q.v('LENGTH',kk);d=q.n('ShaderNodeCameraData','View Distance')
    edge=q.m('MAXIMUM',q.m('SUBTRACT',1.,r),0.);core=q.m('EXPONENT',q.m('MULTIPLY',q.m('MULTIPLY',r,r),-26.));tail=q.m('MULTIPLY',q.m('POWER',edge,2.6),.11);core=q.m('MULTIPLY',core,q.mr(r,.8,1.,1.,0.))
    s=q.m('MULTIPLY',q.m('ADD',core,tail),q.m('EXPONENT',q.m('MULTIPLY',d,-FOG['dens'])));s=q.m('MULTIPLY',s,q.mr(d,3,60,.25,1.))
    e=q.n('ShaderNodeEmission',Color=cc,Strength=s);tr=q.n('ShaderNodeBsdfTransparent');a=q.n('ShaderNodeAddShader',i0=e,i1=tr);q.t.links.new(a,q.t.nodes.new('ShaderNodeOutputMaterial').inputs[0]);m.cycles.emission_sampling='NONE';return o

def snow(cam,frames,wind=WIND,mode='sea',clock=None,car='HEARSE_ROOT',amount=1.,bright=1.):
    """render script"""
    _drop('BFX_雪');_hide('雪')
    kc=_clock(frames,clock);c=clock or(lambda f:f/30.);kr=[(f,(c(f+.5)-c(f-.5))*30.) for f,_ in kc]
    z=min([cam.data.lens]+[k.co[1] for a in [cam.data.animation_data and cam.data.animation_data.action] if a for l in a.layers for s in l.strips for b in s.channelbags for f in b.fcurves if f.data_path=='lens' for k in f.keyframe_points]);half=math.atan(18/z*1.15)
    root=D.objects.get(car) if car else None

    LAY=[('近',7.,  700, .0040,.0110,1e9,.22),('中',44.,20000,.0055,.0120,14.,.36),('远',260.,20000,.0070,.0140,16.,.42)]
    m=_mat('BFX_雪');m.node_tree.nodes.clear();q=G(m.node_tree);L_=q.n('ShaderNodeAttribute','Color',_set={'attribute_name':'lum'});q.t.links.new(q.n('ShaderNodeEmission',Color=L_,Strength=bright*(7. if mode=='car' else 4.)),q.t.nodes.new('ShaderNodeOutputMaterial').inputs[0]);m.cycles.emission_sampling='NONE'
    res=[]
    for li,(nm,L,N,r0,r1,d0,fwd) in enumerate(LAY):
        N=int(N*amount);rg=np.random.default_rng(3300+li);K=7 if li==0 else 4
        th=np.arange(K-(K==7))/(K-(K==7))*2*np.pi;ring=np.stack([np.cos(th),np.sin(th),0*th],1)
        if K==7:ring=np.concatenate([[[0,0,0]],ring]);F=[(0,1+i,1+(i+1)%6) for i in range(6)]
        else:F=[(0,1,2),(0,2,3)]
        off=ring[None]*rg.uniform(.45,1.25,(N,K,1))+rg.normal(0,.22,(N,K,3));siz=r0+(r1-r0)*rg.random((N,1,1))**2.2;off=off*siz
        ct=rg.random((N,3));ax=rg.normal(size=(N,3));ax/=np.linalg.norm(ax,axis=1,keepdims=True);vj=rg.normal(0,1,(N,3))*np.array([.10,.10,.05])*np.linalg.norm(wind);vj[:,2]-=rg.uniform(0,.9,N);mis=np.stack([rg.uniform(-9,9,N),rg.uniform(0,6.28,N),rg.uniform(.5,1.4,N)],1)
        me=D.meshes.new('BFX_雪'+nm);fa=(np.array(F)[None]+np.arange(N)[:,None,None]*K).reshape(-1,3);me.from_pydata(np.repeat(ct*L,K,0).tolist(),[],fa.tolist())
        for k,a in(('o',off.reshape(-1,3)),('ce',np.repeat(ct,K,0)),('ax',np.repeat(ax,K,0)),('vj',np.repeat(vj,K,0)),('mi',np.repeat(mis,K,0))):_attr(me,k,a)
        o=D.objects.new('BFX_雪'+nm,me);_col().objects.link(o);me.materials.append(m);o.visible_shadow=o.visible_diffuse=False;o.visible_glossy=li<2 and mode=='car'
        g,gi,go=_gn('BFX_雪'+nm,o);T=g.value('T',kc);RT=g.value('RATE',kr);_linear(g.t);cp,rt,up,fw=_camnodes(g,cam);mi=g.xyz(_read(g,'mi'))
        vel=g.v('ADD',tuple(wind),_read(g,'vj'));ph=g.m('ADD',g.m('MULTIPLY',T,2.6),mi[1]);amp=.10 if li==0 else .3
        sw=g.comb(g.m('MULTIPLY',g.m('COSINE',ph),amp*.5),g.m('MULTIPLY',g.m('SINE',ph),amp),g.m('MULTIPLY',g.m('SINE',g.m('ADD',ph,1.3)),amp*.7))
        dsw=g.comb(g.m('MULTIPLY',g.m('SINE',ph),-amp*1.3),g.m('MULTIPLY',g.m('COSINE',ph),amp*2.6),g.m('MULTIPLY',g.m('COSINE',g.m('ADD',ph,1.3)),amp*1.82))
        p=g.v('ADD',g.v('ADD',g.v('SCALE',_read(g,'ce'),scale=L),g.v('SCALE',vel,scale=T)),sw);C=g.v('ADD',cp,g.v('SCALE',fw,scale=L*fwd));rel=g.v('SCALE',g.v('SUBTRACT',p,C),scale=1/L)
        w=g.v('SUBTRACT',rel,g.v('FLOOR',g.v('ADD',rel,(.5,.5,.5))));aw=g.xyz(g.v('ABSOLUTE',w));e=g.m('SUBTRACT',.5,g.m('MAXIMUM',g.m('MAXIMUM',aw[0],aw[1]),aw[2]));pos=g.v('ADD',C,g.v('SCALE',w,scale=L))
        rc=g.v('SUBTRACT',pos,cp);d=g.v('LENGTH',rc);sc=g.m('MULTIPLY',g.mr(e,0.,.09),g.m('MAXIMUM',1.,g.m('DIVIDE',d,d0)));sc=g.m('MULTIPLY',sc,g.mr(d,.25,.6) if li==0 else g.mr(d,(3.,18.)[li-1],(6.,34.)[li-1]))
        x=g.xyz(pos);sc=g.m('MULTIPLY',sc,g.mr(x[2],SEA,SEA+3))
        keep=g.m('GREATER_THAN',sc,.02);cosv=g.v('DOT_PRODUCT',g.v('NORMALIZE',rc),fw)
        if not o.visible_glossy:keep=g.m('MULTIPLY',keep,g.m('GREATER_THAN',cosv,math.cos(min(1.5,half+.16))))
        if root:
            oi=g.t.nodes.new('GeometryNodeObjectInfo');oi.transform_space='ORIGINAL';oi.inputs['Object'].default_value=root;inv=g.n('FunctionNodeInvertMatrix',Matrix=oi.outputs['Transform']);lo=g.xyz(g.n('FunctionNodeTransformPoint',Vector=pos,Transform=inv))
            side=g.m('LESS_THAN',g.m('ABSOLUTE',lo[0]),1.12);top=g.m('LESS_THAN',lo[2],1.98);y0=g.m('ADD',-1.72,g.m('MULTIPLY',g.m('MAXIMUM',g.m('SUBTRACT',lo[2],1.),0.),1.2));cabin=g.m('MULTIPLY',g.m('MULTIPLY',side,top),g.m('MULTIPLY',g.m('GREATER_THAN',lo[1],y0),g.m('LESS_THAN',lo[1],4.)))
            hood=g.m('MULTIPLY',g.m('MULTIPLY',side,g.m('LESS_THAN',lo[2],1.2)),g.m('MULTIPLY',g.m('GREATER_THAN',lo[1],-2.5),g.m('LESS_THAN',lo[1],4.)));keep=g.m('MULTIPLY',keep,g.m('SUBTRACT',1.,g.m('MAXIMUM',cabin,hood)))
            fy=g.m('SUBTRACT',-2.3,lo[1]);hd=g.m('DIVIDE',9.,g.m('ADD',g.m('MULTIPLY',fy,fy),14.));wid=g.m('ADD',.9,g.m('MULTIPLY',g.m('MAXIMUM',fy,0.),.30));beam=g.m('MULTIPLY',g.m('MULTIPLY',hd,g.m('GREATER_THAN',fy,0.)),g.m('MULTIPLY',g.mr(g.m('DIVIDE',g.m('ABSOLUTE',lo[0]),wid),.6,1.3,1.,0.),g.mr(g.m('SUBTRACT',lo[2],g.m('MULTIPLY',fy,.05)),.7,1.7,1.,.05)))
        else:beam=0.

        yy=g.m('SUBTRACT',x[1],g.m('MULTIPLY',g.m('ROUND',g.m('DIVIDE',x[1],30.48)),30.48));xx=g.m('SUBTRACT',g.m('ABSOLUTE',x[0]),10.4);zz=g.m('SUBTRACT',9.3,x[2]);r2=g.m('ADD',g.m('ADD',g.m('MULTIPLY',xx,xx),g.m('MULTIPLY',yy,yy)),g.m('MULTIPLY',zz,zz))
        lamp=g.m('MULTIPLY',g.m('DIVIDE',34.,g.m('ADD',r2,9.)),g.mr(g.m('DIVIDE',zz,g.m('SQRT',g.m('ADD',r2,.01))),-.15,.55,.06,1.));lamp=g.m('MULTIPLY',lamp,g.m('LESS_THAN',g.m('ABSOLUTE',x[1]),1040.))
        deck=g.m('DIVIDE',.22,g.m('ADD',1.,g.m('MULTIPLY',g.m('POWER',g.m('DIVIDE',g.m('MAXIMUM',g.m('SUBTRACT',g.m('ABSOLUTE',x[0]),16.),0.),45.),2.),1.)))
        lum=g.v('ADD',g.v('SCALE',(1.,.72,.44),scale=g.m('MULTIPLY',g.m('MINIMUM',lamp,2.2),.55)),g.v('SCALE',(1.,.90,.74),scale=beam));lum=g.v('ADD',lum,g.v('SCALE',(.75,.88,1.),scale=g.m('MULTIPLY',g.m('ADD',deck,.075),.55)));lum=g.v('SCALE',lum,scale=mi[2])
        vv=g.v('SCALE',g.v('ADD',vel,dsw),scale=RT)
        x_=g.n('GeometryNodeDeleteGeometry',_set={'domain':'POINT'},Geometry=gi,Selection=g.n('FunctionNodeCompare',_set={'data_type':'FLOAT','operation':'LESS_THAN'},A=keep,B=.5))

        ro=g.n('ShaderNodeVectorRotate',_set={'rotation_type':'AXIS_ANGLE'},Vector=g.v('SCALE',_read(g,'o'),scale=sc),Axis=_read(g,'ax'),Angle=g.m('MULTIPLY',mi[0],T))
        x_=g.n('GeometryNodeStoreNamedAttribute',_set={'data_type':'FLOAT_VECTOR','domain':'POINT'},Geometry=x_,Name='velocity',Value=vv);x_=g.n('GeometryNodeStoreNamedAttribute',_set={'data_type':'FLOAT_VECTOR','domain':'POINT'},Geometry=x_,Name='lum',Value=lum)
        g.put(go,g.n('GeometryNodeSetPosition',Geometry=x_,Position=g.v('ADD',pos,ro)));res.append(o)
    return res

V=20.32
def _img(g,file,vec,data=False,box=False):
    p=os.path.normpath(os.path.join(TEX,file));im=D.images.load(p,check_existing=True)
    if data:im.colorspace_settings.name='Non-Color'
    x=g.t.nodes.new('ShaderNodeTexImage');x.image=im;g.put(x.inputs[0],vec)
    if box:x.projection='BOX';x.projection_blend=.25
    return x.outputs[0]
def _mix(g,f,a,b,mode='MIX'):
    x=g.t.nodes.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type=mode;g.put(x.inputs[0],f)
    for i,v in((6,a),(7,b)):g.put(x.inputs[i],(*v,1.) if isinstance(v,tuple) and len(v)==3 else v)
    return x.outputs[2]
def _noise(g,vec,scale,detail=3.,rough=.55):return g.n('ShaderNodeTexNoise',Vector=vec,Scale=scale,Detail=detail,Roughness=rough)
def road(wetness=1.,snow_=1.):
    """render script"""
    m=D.materials['桥面雪泥'];t=m.node_tree;at=next((n.attribute_name for n in t.nodes if n.type=='ATTRIBUTE'),m.get('雪属性',''));m['雪属性']=at;t.nodes.clear();g=G(t)
    if m.get('雾'):del m['雾']
    P=g.n('ShaderNodeNewGeometry','Position');x=g.xyz(P);X,Y=x[0],x[1];mul=lambda a,b:g.m('MULTIPLY',a,b);add=lambda a,b:g.m('ADD',a,b);sub=lambda a,b:g.m('SUBTRACT',a,b);ab=lambda a:g.m('ABSOLUTE',a);lt=lambda a,b:g.m('LESS_THAN',a,b)
    u1=g.v('SCALE',P,scale=1/3.1);u2=g.v('ADD',g.v('SCALE',g.n('ShaderNodeVectorRotate',_set={'rotation_type':'Z_AXIS'},Vector=P,Angle=.9),scale=1/4.7),(.37,.61,0.))
    k=g.mr(_noise(g,P,.23),.42,.58);A=_mix(g,k,_img(g,'asphalt_02_diffuse.jpg',u1),_img(g,'asphalt_02_diffuse.jpg',u2));Rg=_mix(g,k,_img(g,'asphalt_02_rough.jpg',u1,True),_img(g,'asphalt_02_rough.jpg',u2,True));H=_mix(g,k,_img(g,'asphalt_02_displacement.jpg',u1,True),_img(g,'asphalt_02_displacement.jpg',u2,True))
    H=g.xyz(H)[0];Rg=g.xyz(Rg)[0];big=_noise(g,P,.11,4.);mid=_noise(g,P,.9,5.,.65);fine=_noise(g,P,17.,3.)

    ax=ab(X);lane=g.m('MINIMUM',g.m('MINIMUM',ab(sub(ax,2.5)),ab(sub(ax,5.8))),ab(sub(ax,9.3)));wob=mul(sub(_noise(g,g.comb(0.,Y,0.),.05,1.),.5),.5);rut=g.mr(ab(sub(add(lane,wob),.85)),.10,.48,1.,0.)
    col=_mix(g,1.,A,(.40,.41,.43),'MULTIPLY');col=_mix(g,mul(g.mr(big,.35,.7),.45),col,(.030,.030,.032));col=_mix(g,mul(rut,.25),col,(.050,.050,.052))

    li=g.m('FLOOR',g.m('DIVIDE',add(X,14.2),3.4));cy=g.m('FLOOR',g.m('DIVIDE',Y,17.));wn=g.n('ShaderNodeTexWhiteNoise',None,_set={'noise_dimensions':'3D'},Vector=g.comb(li,cy,3.));rr=g.xyz(wn.outputs['Color']);fy=sub(g.m('DIVIDE',Y,17.),cy);fx=sub(g.m('DIVIDE',add(X,14.2),3.4),li);jit=mul(sub(mid,.5),.03)
    dx=sub(ab(sub(add(fx,jit),.5)),g.mr(rr[1],0,1,.20,.46));dy=sub(ab(sub(add(fy,mul(jit,.3)),.5)),g.mr(rr[2],0,1,.05,.40));dd=g.m('MAXIMUM',mul(dx,3.4),mul(dy,17.));on=lt(wn.outputs['Value'],.24);patch=mul(on,g.mr(dd,-.01,.01,1.,0.));seam=mul(on,g.mr(ab(dd),.02,.06,1.,0.))
    col=_mix(g,mul(patch,.75),col,(.020,.020,.022))

    cr=ab(sub(_noise(g,g.v('MULTIPLY',P,(1.,.35,1.)),.16,3.,.5),.5));tar=g.m('MAXIMUM',mul(g.mr(cr,.0014,.0030,1.,0.),g.mr(big,.5,.55)),seam);col=_mix(g,mul(tar,.9),col,(.006,.006,.007))

    dash=lt(g.m('MODULO',add(Y,12192.),12.192),3.05);ln=lambda c,w:g.mr(ab(sub(ax,c)),w,w+.012,1.,0.);line=add(add(ln(11.1,.06),ln(.9,.06)),mul(dash,add(ln(7.5,.06),ln(4.1,.06))));line=mul(line,mul(g.mr(add(mul(H,.5),mul(mid,.6)),.42,.62),.8));col=_mix(g,line,col,(.42,.42,.39))

    jy=ab(sub(g.m('MODULO',add(Y,30.48*400+15.24),30.48),15.24));joint=lt(jy,.17);gap=mul(joint,lt(ab(sub(jy,mul(g.m('PINGPONG',X,.09),.9))),.013))

    salt=mul(mul(g.mr(mid,.44,.72),g.mr(H,.35,.75)),sub(1.,mul(rut,.75)));salt=mul(salt,.42);col=_mix(g,salt,col,(.30,.30,.30))

    w=add(add(mul(_noise(g,g.v('MULTIPLY',P,(1.,.45,1.)),.42,4.,.6),1.),mul(rut,.10)),mul(sub(.5,H),.18));pud=g.mr(w,.555-.03*wetness,.64-.03*wetness);damp=g.mr(w,.40-.05*wetness,.56-.03*wetness);pud=mul(pud,sub(1.,mul(joint,.7)))
    col=_mix(g,mul(damp,.45),col,_mix(g,1.,col,(.30,.30,.32),'MULTIPLY'))
    r=add(mul(Rg,.55),.28);r=g.mr(damp,0,1,r,add(.20,mul(fine,.16)),False);r=g.mr(pud,0,1,r,.055,False);r=g.mr(tar,0,1,r,.24,False)
    col=_mix(g,joint,col,(.10,.095,.09));col=_mix(g,gap,col,(.002,.002,.002));r=g.mr(joint,0,1,r,add(.22,mul(mid,.35)),False)

    sn=g.n('ShaderNodeAttribute','Factor',_set={'attribute_name':at}) if at else 0.;S1=_img(g,'snow_03_diffuse.jpg',g.v('SCALE',P,scale=1/1.7));SH=g.xyz(_img(g,'snow_03_displacement.jpg',g.v('SCALE',P,scale=1/1.7),True))[0]
    sv=add(mul(sn,snow_),mul(sub(add(mul(SH,.6),mul(mid,.7)),.62),.55));sm=g.mr(sv,.24,.46);sc=_mix(g,1.,S1,(.80,.82,.86),'MULTIPLY');dirt=g.mr(sv,.30,1.05,.90,.18);sc=_mix(g,mul(dirt,g.mr(mid,.3,.62,.55,1.)),sc,(.055,.050,.046));col=_mix(g,sm,col,sc);r=g.mr(sm,0,1,r,g.mr(dirt,.2,.9,.62,.32),False)
    h=add(mul(H,mul(.016,sub(1.,mul(pud,.93)))),mul(patch,.006));h=add(h,mul(gap,-.03));h=add(h,mul(tar,.003));h=g.mr(sm,0,1,h,add(.012,mul(SH,.055)),False);h=add(h,mul(mul(pud,fine),.0004))
    b=t.nodes.new('ShaderNodeBsdfPrincipled');t.links.new(col,b.inputs['Base Color']);g.put(b.inputs['Roughness'],r);b.inputs['IOR'].default_value=1.42;g.put(b.inputs['Metallic'],mul(joint,.6));g.put(b.inputs['Normal'],g.n('ShaderNodeBump',Height=h,Strength=.9,Distance=1.))
    t.links.new(b.outputs[0],t.nodes.new('ShaderNodeOutputMaterial').inputs[0]);m.cycles.emission_sampling='NONE';_fogmat(m);return m
wet=lambda k=1.:road(k)
def steel():
    """render script"""
    for n,ru,scale in(('桥钢',.30,1/2.6),('栏杆钢',.55,1/1.1),('灯杆',.42,1/.9),('吊索',.35,1/.8),('主缆',.30,1/1.6)):
        m=D.materials.get(n)
        if not m or m.get('BFX锈'):continue
        t=m.node_tree;b=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED');g=G(t);P=g.n('ShaderNodeNewGeometry','Position');mul=lambda a,c:g.m('MULTIPLY',a,c)
        bc=b.inputs['Base Color'];src=bc.links[0].from_socket if bc.links else tuple(bc.default_value)[:3];rs=b.inputs['Roughness'];r0=rs.links[0].from_socket if rs.links else rs.default_value
        T_=_img(g,'rusty_metal_04_diffuse.jpg',g.v('SCALE',P,scale=scale),box=True);RR=g.xyz(_img(g,'rusty_metal_04_rough.jpg',g.v('SCALE',P,scale=scale),True,True))[0]
        q=_noise(g,P,.55,6.,.68);drip=_noise(g,g.v('MULTIPLY',P,(3.5,3.5,.22)),1.,4.,.6);f=mul(g.mr(g.m('ADD',mul(q,.65),mul(drip,.35)),.60-.22*ru,.70-.18*ru),.92)
        c=_mix(g,mul(g.mr(drip,.48,.72),.55),src,(.022,.020,.018));c=_mix(g,f,c,_mix(g,1.,T_,(.75,.62,.55),'MULTIPLY'));t.links.new(c,bc);g.put(rs,g.mr(f,0,1,r0,g.m('ADD',mul(RR,.4),.45),False))
        if n in('桥钢','栏杆钢'):
            x=g.xyz(P);w=lambda a,s_:g.m('SUBTRACT',g.m('PINGPONG',a,s_/2),s_/4);u=w(g.m('ADD',x[0],x[1]),.16);v_=g.m('MINIMUM',g.m('ABSOLUTE',g.m('SUBTRACT',g.m('MODULO',g.m('ADD',x[2],800.),1.9),.10)),g.m('ABSOLUTE',g.m('SUBTRACT',g.m('MODULO',g.m('ADD',x[2],800.),1.9),.24)))
            d=g.m('SQRT',g.m('ADD',mul(u,u),mul(v_,v_)));riv=g.mr(d,.012,.024,1.,0.);bp=next((k for k in t.nodes if k.type=='BUMP'),None);nb=g.n('ShaderNodeBump',Height=riv,Strength=.8,Distance=.012)
            if bp and b.inputs['Normal'].links:t.links.new(b.inputs['Normal'].links[0].from_socket,nb.node.inputs['Normal'])
            t.links.new(nb,b.inputs['Normal'])
        m['BFX锈']=1
def traffic(cam,frames,clock=None,clear=(-5.8,),gap=26.,hearse=None,mode='sea',seed=3,glare=1.):
    """render script"""
    _drop('BFX_车');S=_S();c=clock or(lambda f:f/30.);H=D.objects.get('HEARSE_ROOT')
    if hearse is None:
        fc=[f for l in H.animation_data.action.layers for s in l.strips for b in s.channelbags for f in b.fcurves if f.data_path=='location' and f.array_index==1] if H and H.animation_data else [];hearse=(lambda f:fc[0].evaluate(f)) if fc else (lambda f:91.4-V*(f-1)/30)
    y1=hearse(1);rg=np.random.default_rng(seed);protos=[n[:-3] for n in D.objects.keys() if n.endswith('_车身') and n.startswith(('前车','后车'))]
    for n in list(D.objects.keys()):
        if n.startswith(('前车','后车')):D.objects[n].hide_render=D.objects[n].hide_viewport=True
    out={};pos=[];col=[];rad=[];vel=[];t1=c(1)
    def add(x,y,s):
        pn=protos[int(rg.integers(len(protos)))];src=[o for o in D.objects if o.parent==D.objects[pn]];e=D.objects.new(f'BFX_车{len(out):02d}',None);_col().objects.link(e);e.rotation_euler=(0,0,0 if s<0 else math.pi)
        for f in((0,frames+1) if not clock else range(0,frames+2)):e.location=(x,y+s*V*(c(f)-t1),0);e.keyframe_insert('location',frame=f)
        _linear(e)
        for o in src:
            k=D.objects.new(f'BFX_车{len(out):02d}_{o.name}',o.data);_col().objects.link(k);k.parent=e;k.matrix_local=o.matrix_local.copy()
        out[e.name]=e;lamp(x,y,s)
    def lamp(x,y,s):
        for dx in(-.75,.75):
            for ey,cc,gn,rr in((2.5,(1.,.90,.74),2.4,.0042),(-2.5,(1.,.045,.015),.8,.0030)):
                f=s*(1 if ey>0 else -1);pos.append((x+dx,y+s*ey-s*V*t1,.85));vel.append(s*V);col.append(np.array(cc)*gn);rad.append((.9,rr,f))
    for lane in(-9.3,-5.8,-2.5):
        y=-1000.+rg.uniform(0,40)
        while y<1000:
            d=abs(y-y1)
            if not(lane in clear and d<150 or lane not in clear and d<gap):add(lane,y,-1)
            y+=rg.uniform(62,150)
    for o in [o for o in D.objects if o.type=='EMPTY' and o.name.startswith('对向')]:
        fc=[f for l in o.animation_data.action.layers for s in l.strips for b in s.channelbags for f in b.fcurves if f.data_path=='location' and f.array_index==1]
        if clock is None and fc:lamp(o.location.x,fc[0].evaluate(1),1)
    _drop('BFX_晕车');_cards('BFX_晕车',cam,np.array(pos),np.array(col),np.array(rad),glare,mode=='car',vel=np.array(vel),clock=clock,frames=frames,span=1100.);return out
TAIL=((-.70,3.60,1.28),(.70,3.60,1.28))
def tail(cam,frames,brake,root='HEARSE_ROOT',pos=TAIL,power=70.,glare=1.):
    """render script"""
    _drop('BFX_尾');_drop('BFX_晕尾');H=D.objects[root];fs=range(0,frames+2);lv=[(f,.16+.84*float(brake(f))) for f in fs]
    for i,p in enumerate(pos):
        l=D.lights.new(f'BFX_尾{i}','AREA');l.shape='RECTANGLE';l.size=.14;l.size_y=.34;l.color=(1.,.03,.012);l.spread=math.radians(150);o=D.objects.new(l.name,l);_col().objects.link(o);o.parent=H;o.location=(p[0],p[1]+.06,p[2]);o.rotation_euler=(math.radians(72),0,0);o.visible_camera=False
        for f,v in lv:l.energy=power*v;l.keyframe_insert('energy',frame=f)
        _linear(l)
    return _cards('BFX_晕尾',cam,np.array(pos,float)+np.array([0,.1,0]),np.array([[1.,.035,.012]]*len(pos))*4.2,np.array([[.8,.0075,0]]*len(pos)),glare,False,root=H,gain=lv)

def _obj(name,V,F,mats,mi=None,uv=None):
    me=D.meshes.new(name);me.from_pydata(np.asarray(V,float).tolist(),[],[tuple(f) for f in F])
    for m in mats:me.materials.append(m)
    if mi is not None:me.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
    if uv is not None:_attr(me,'缆长',uv,'FLOAT')
    o=D.objects.new(name,me);_col().objects.link(o);return o
def _boxv(c,ax,h):
    """render script"""
    return np.array([c+ax[0]*h[0]*x+ax[1]*h[1]*y+ax[2]*h[2]*z for x in(-1,1) for y in(-1,1) for z in(-1,1)])
_BF=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
def cables():
    """render script"""
    src=D.objects.get('主缆')
    if not src:return
    _drop('BFX_主缆');_drop('BFX_缆箍');_drop('BFX_扶手索')
    if 'BFX缆' not in D.meshes:
        k=src.data.copy();k.name='BFX缆';k.use_fake_user=True
    me=D.meshes['BFX缆'];tmp=D.objects.new('BFX_临',me);C=[]
    c_,vs,inv=_islands(tmp,'主缆',True);co=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',co);co=co.reshape(-1,3)
    for i in range(len(c_)):
        q=co[vs[inv==i]];q=q[np.argsort(q[:,1])]
        if len(q)<500:continue
        x0=(q[:,0].min()+q[:,0].max())/2;hy=np.histogram(q[:,1],bins=np.arange(q[:,1].min()-2,q[:,1].max()+4,1.));g=[];cur=[q[0]]
        for a in q[1:]:
            if a[1]-cur[-1][1]>1.5:g.append(np.mean(cur,0));cur=[a]
            else:cur.append(a)
        g.append(np.mean(cur,0));g=np.array(g);g[:,0]=x0;C.append(g)
    D.objects.remove(tmp)
    bm=bmesh.new();bm.from_mesh(me);kk=[i for i,m in enumerate(me.materials) if m and m.name.split('.')[0]!='吊索'];bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.material_index in kk],context='FACES');n_=src.data.copy() if src.data is me else src.data;bm.to_mesh(n_);bm.free();src.data=n_
    RAD=.456;V=[];F=[];U=[];nb=0;HV=[];HF=[];BV=[];BF=[];BI=[]
    ys=np.arange(-64.5,65)*15.24
    def tube(P,r,k,VV,FF,U_=None):
        t=np.gradient(P,axis=0);t/=np.linalg.norm(t,axis=1)[:,None];sx=np.array([1.,0,0]);up=np.cross(sx,t);b=len(VV) if not VV else sum(len(a) for a in VV);a=np.arange(k)/k*2*np.pi
        VV.append((P[:,None]+r*(np.cos(a)[None,:,None]*sx+np.sin(a)[None,:,None]*up[:,None])).reshape(-1,3));m=len(P)
        i,j=np.meshgrid(np.arange(m-1),np.arange(k),indexing='ij');i=i.ravel();j=j.ravel();FF.append(np.stack([b+i*k+j,b+i*k+(j+1)%k,b+(i+1)*k+(j+1)%k,b+(i+1)*k+j],1))
        if U_ is not None:L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];U_.append(np.repeat(L,k))
    for g in C:
        y=np.unique(np.r_[np.arange(g[0,1],g[-1,1],3.81),g[-1,1]]);z=np.interp(y,g[:,1],g[:,2]);P=np.stack([np.full(len(y),g[0,0]),y,z],1);tube(P,RAD,24,V,F,U)
        for sd in(-.40,.40):
            yy=np.unique(np.r_[np.arange(g[0,1]+3,g[-1,1]-3,3.81)]);u=((yy/15.24+.5)%1)-.5;zz=np.interp(yy,g[:,1],g[:,2])+RAD+1.02-.10*(1-(2*u)**2);tube(np.stack([np.full(len(yy),g[0,0]+sd),yy,zz],1),.016,5,HV,HF)
        for y0 in ys:
            if not g[0,1]+4<y0<g[-1,1]-4 or min(abs(y0-649),abs(y0+649))<6:continue
            z0=np.interp(y0,g[:,1],g[:,2]);t=np.array([0,2.,np.interp(y0+1,g[:,1],g[:,2])-np.interp(y0-1,g[:,1],g[:,2])]);t/=np.linalg.norm(t);sx=np.array([1.,0,0]);up=np.cross(sx,t);c=np.array([g[0,0],y0,z0]);A3=np.stack([sx,t,up])
            hl=.40+.9*abs(t[2])
            def put(vv,ff,mi):
                b=sum(len(a) for a in BV);BV.append(vv);BF.extend([tuple(b+i for i in f) for f in ff]);BI.extend([mi]*len(ff))
            K=20;a=np.arange(K)/K*2*np.pi;prof=[(-hl,.470),(-hl,.505),(-.27,.505),(-.25,.545),(-.19,.545),(-.17,.505),(.17,.505),(.19,.545),(.25,.545),(.27,.505),(hl,.505),(hl,.470)]
            put(np.concatenate([c+t*l+r*(np.cos(a)[:,None]*sx+np.sin(a)[:,None]*up) for l,r in prof]),[(i*K+j,i*K+(j+1)%K,(i+1)*K+(j+1)%K,(i+1)*K+j) for i in range(len(prof)-1) for j in range(K)],0)
            for sg in(-1,1):
                for zz in(-.045,.045):put(_boxv(c+sx*sg*.575+up*zz,A3,(.075,hl*.97,.032)),_BF,0)
                nbolt=max(3,int(hl*2/.20))
                for l in np.linspace(-hl*.84,hl*.84,nbolt):put(_boxv(c+sx*sg*.60+t*l,A3,(.021,.021,.135)),_BF,1)
                put(_boxv(c+sx*sg*.40+np.array([0,0,RAD+.50]),np.eye(3),(.017,.017,.56)),_BF,1)
    m=D.materials['主缆'];t=m.node_tree;t.nodes.clear();g=G(t);mul=lambda a,b:g.m('MULTIPLY',a,b)
    if m.get('雾'):del m['雾']
    P=g.n('ShaderNodeNewGeometry','Position');x=g.xyz(P);l=g.n('ShaderNodeAttribute','Factor',_set={'attribute_name':'缆长'});seg=g.n('ShaderNodeTexWhiteNoise',None,_set={'noise_dimensions':'2D'},Vector=g.comb(g.m('FLOOR',g.m('DIVIDE',l,1.27)),g.m('ROUND',x[0]),0.)).outputs['Value']
    seam=g.mr(g.m('PINGPONG',l,.635),.0,.03,1.,0.);fil=g.n('ShaderNodeTexNoise',_set={'noise_dimensions':'1D'},W=l,Scale=9.,Detail=6.,Roughness=.85);gr=_noise(g,g.v('MULTIPLY',P,(2.,.5,2.)),1.,5.,.65);wire=g.m('PINGPONG',l,.011)
    dk=g.m('ADD',g.m('ADD',.55,mul(seg,.35)),mul(fil,.5));c=_mix(g,g.mr(gr,.45,.68),(.013,.0135,.0145),(.005,.0048,.0045));c=_mix(g,1.,c,g.comb(dk,dk,dk),'MULTIPLY');c=_mix(g,mul(seam,.8),c,(.004,.004,.004));nz=g.xyz(g.n('ShaderNodeNewGeometry','Normal'))[2]
    c=_mix(g,mul(g.mr(nz,.90,.99),g.mr(gr,.60,.66)),c,(.05,.053,.058))
    b=t.nodes.new('ShaderNodeBsdfPrincipled');t.links.new(c,b.inputs['Base Color']);g.put(b.inputs['Roughness'],g.m('ADD',.38,mul(gr,.3)));g.put(b.inputs['Specular IOR Level'],g.mr(gr,.50,.62,.015,.16))
    h=g.m('ADD',g.m('ADD',mul(wire,.35),mul(fil,.006)),mul(seam,-.004));g.put(b.inputs['Normal'],g.n('ShaderNodeBump',Height=h,Strength=.9,Distance=1.));t.links.new(b.outputs[0],t.nodes.new('ShaderNodeOutputMaterial').inputs[0]);m.cycles.emission_sampling='NONE'
    hm=[]
    for n,cl,mt,ro in(('缆箍件',(.020,.0205,.022),0.,.55),('缆螺栓',(.030,.028,.026),.3,.5)):
        k=_mat(n);t=k.node_tree;t.nodes.clear();g=G(t);P=g.n('ShaderNodeNewGeometry','Position');q=_noise(g,P,2.3,5.,.7);b=t.nodes.new('ShaderNodeBsdfPrincipled');t.links.new(_mix(g,g.mr(q,.54,.64),cl,(.045,.020,.010)),b.inputs['Base Color']);b.inputs['Metallic'].default_value=mt;b.inputs['Specular IOR Level'].default_value=.12;g.put(b.inputs['Roughness'],g.mr(q,.3,.7,ro-.1,.8));t.links.new(b.outputs[0],t.nodes.new('ShaderNodeOutputMaterial').inputs[0]);k.cycles.emission_sampling='NONE'
        if k.get('雾'):del k['雾']
        hm.append(k)
    for k in(m,*hm):_fogmat(k)
    o=_obj('BFX_主缆',np.concatenate(V),np.concatenate(F).tolist(),[m],uv=np.concatenate(U));o.data.shade_smooth();h_=_obj('BFX_缆箍',np.concatenate(BV),BF,hm,BI);r=_obj('BFX_扶手索',np.concatenate(HV),np.concatenate(HF).tolist(),[hm[1]]);r.data.shade_smooth();return o,h_,r
def towers():
    """render script"""
    _drop('BFX_塔');T_=[o for o in D.objects if o.name.startswith('桥塔') and o.type=='MESH']
    if not T_:return
    m=_mat('BFX塔钢');t=m.node_tree;t.nodes.clear();g=G(t);mul=lambda a,b:g.m('MULTIPLY',a,b);sub=lambda a,b:g.m('SUBTRACT',a,b);ab=lambda a:g.m('ABSOLUTE',a);md=lambda a,b:g.m('MODULO',a,b)
    if m.get('雾'):del m['雾']
    P=g.n('ShaderNodeNewGeometry','Position');x,y,z=g.xyz(P);N=g.xyz(g.n('ShaderNodeNewGeometry','True Normal'));side=g.m('GREATER_THAN',ab(N[0]),ab(N[1]));z8=g.m('ADD',z,822.);u=g.m('ADD',g.mr(side,0,1,x,y,False),800.)
    e=lambda v,p,w0,w1:g.mr(sub(p/2,ab(sub(md(v,p),p/2))),w0,w1,1.,0.)
    J=g.mr(sub(ab(sub(md(g.m('ADD',z8,6.85),13.7),6.85)),.42),.0,.30,1.,0.);j2=e(z8,4.5667,.02,.08);jv=e(g.m('ADD',u,mul(g.m('FLOOR',g.m('DIVIDE',z8,4.5667)),0.)),2.74,.012,.045)
    cell=g.n('ShaderNodeTexWhiteNoise',None,_set={'noise_dimensions':'3D'},Vector=g.comb(g.m('FLOOR',g.m('DIVIDE',z8,4.5667)),g.m('FLOOR',g.m('DIVIDE',u,2.74)),g.m('ROUND',g.m('ADD',mul(N[0],2.),N[1]))));tone=g.mr(cell.outputs['Value'],0,1,.58,1.22,False)

    dz=sub(13.7/6,ab(sub(md(z8,4.5667),4.5667/2)));rz=g.m('MINIMUM',ab(sub(dz,.12)),ab(sub(dz,.27)));ru=sub(g.m('PINGPONG',u,.075),.0375);du=sub(1.37,ab(sub(md(u,2.74),1.37)));rv=ab(sub(du,.12));rw=sub(g.m('PINGPONG',z8,.075),.0375)
    riv=g.m('MAXIMUM',g.mr(g.m('SQRT',g.m('ADD',mul(ru,ru),mul(rz,rz))),.014,.026,1.,0.),g.mr(g.m('SQRT',g.m('ADD',mul(rw,rw),mul(rv,rv))),.014,.026,1.,0.))

    hu=sub(ab(sub(md(u,2.74),1.37)),.42);hz=sub(ab(sub(md(z8,4.5667),1.7)),.78);hd=g.m('MAXIMUM',hu,hz);on=g.m('LESS_THAN',g.xyz(cell.outputs['Color'])[1],.085);hole=mul(on,g.mr(hd,-.02,.02,1.,0.));rim=mul(on,g.mr(ab(sub(hd,.07)),.04,.08,1.,0.))

    under=g.mr(sub(1.,g.m('DIVIDE',md(z8,13.7),13.7)),0,.75,1.,.28);dr=_noise(g,g.comb(mul(x,.75),mul(y,.75),mul(z,.028)),1.,7.,.70);d2=_noise(g,g.comb(mul(x,.35),mul(y,.35),mul(z,.02)),1.,3.,.6);st=mul(mul(g.mr(dr,.46,.66),under),g.mr(d2,.38,.6,.35,1.));big=_noise(g,P,.05,4.,.6)
    c=_mix(g,g.mr(big,.35,.65),(.125,.129,.127),(.075,.079,.081));c=_mix(g,1.,c,g.comb(tone,tone,tone),'MULTIPLY');c=_mix(g,mul(st,.88),c,(.018,.016,.013));T1=_img(g,'rusty_metal_04_diffuse.jpg',g.v('SCALE',P,scale=.30),box=True);ru_=mul(g.mr(g.m('ADD',mul(dr,.55),mul(_noise(g,P,.8,6.,.7),.45)),.545,.60),under);c=_mix(g,mul(ru_,.75),c,_mix(g,1.,T1,(.55,.42,.34),'MULTIPLY'))
    ln=g.m('MAXIMUM',g.m('MAXIMUM',mul(J,.62),mul(j2,.75)),mul(jv,.62));c=_mix(g,ln,c,(.012,.011,.010));c=_mix(g,mul(rim,.5),c,(.20,.20,.19));c=_mix(g,hole,c,(.003,.003,.003))
    low=g.mr(z,-64.,-40.,1.,0.);c=_mix(g,mul(low,g.mr(dr,.3,.6,.4,1.)),c,(.020,.021,.017))
    b=t.nodes.new('ShaderNodeBsdfPrincipled');t.links.new(c,b.inputs['Base Color']);g.put(b.inputs['Roughness'],g.mr(st,0,1,.58,.40,False));b.inputs['Specular IOR Level'].default_value=.3
    h=g.m('ADD',mul(riv,.012),g.m('ADD',mul(ln,-.012),mul(rim,.03)));g.put(b.inputs['Normal'],g.n('ShaderNodeBump',Height=h,Strength=1.,Distance=1.));t.links.new(b.outputs[0],t.nodes.new('ShaderNodeOutputMaterial').inputs[0]);m.cycles.emission_sampling='NONE';_fogmat(m)
    kd=_mat('BFX塔件');t=kd.node_tree;t.nodes.clear();b=t.nodes.new('ShaderNodeBsdfPrincipled');b.inputs['Base Color'].default_value=(.07,.072,.07,1);b.inputs['Roughness'].default_value=.6;t.links.new(b.outputs[0],t.nodes.new('ShaderNodeOutputMaterial').inputs[0]);kd.cycles.emission_sampling='NONE';kd['雾']=0;_fogmat(kd)
    for ob in T_:
        for sl in ob.material_slots:
            if sl.material and sl.material.name.split('.')[0] in('桥钢','塔钢'):sl.link='OBJECT';sl.material=m
        me=ob.data;M=np.array(ob.matrix_world);co=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',co);co=co.reshape(-1,3)@M[:3,:3].T+M[:3,3];ed=np.empty(len(me.edges)*2,np.int64);me.edges.foreach_get('vertices',ed);ed=ed.reshape(-1,2);yc=co[:,1].mean();V=[];F=[];I=[]
        def put(vv,ff,mi=0):b=sum(len(a) for a in V);V.append(np.asarray(vv));F.extend([tuple(b+i for i in f) for f in ff]);I.extend([mi]*len(ff))
        def ring(zz,sg):
            a,b_=co[ed[:,0]],co[ed[:,1]];k=((a[:,2]-zz)*(b_[:,2]-zz)<0)&(np.abs(a[:,2]-b_[:,2])>100);a,b_=a[k],b_[k];f=((zz-a[:,2])/(b_[:,2]-a[:,2]))[:,None];q=a+(b_-a)*f;q=q[(q[:,0]*sg>0)][:,:2]
            if len(q)<4:return None
            q=np.unique(q.round(2),axis=0);c=(q.min(0)+q.max(0))/2;w=(q.max(0)-q.min(0))/2;return c,w,q[np.argsort(np.arctan2(q[:,1]-c[1],q[:,0]-c[0]))]
        def belt(zz,sg,out,hh,mi=0):
            r=ring(zz,sg)
            if r is None:return
            c,w,q=r;ext=(np.abs(q-c)/w).max(1)>.86;q=q[ext];o=c+(q-c)*(1+out/w);n=len(q);put(np.concatenate([np.c_[q*1.,np.full(n,zz-hh)],np.c_[o,np.full(n,zz-hh)],np.c_[o,np.full(n,zz+hh)],np.c_[q*1.,np.full(n,zz+hh)]]),[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(3) for j in range(n)],mi);return c,w
        E=np.eye(3)
        for sg in(-1,1):
            for k in range(-5,10):
                zz=k*13.7
                if -66<zz<129:belt(zz,sg,.13,.42)
            r=belt(-3.4,sg,1.5,.10,1)
            if r:
                c,w=r;q=w+1.42
                for hh in(.55,1.1):
                    for a in(-1,1):put(_boxv(np.array([c[0],c[1]+a*q[1],-3.3+hh]),E,(q[0],.03,.03)),_BF,1);put(_boxv(np.array([c[0]+a*q[0],c[1],-3.3+hh]),E,(.03,q[1],.03)),_BF,1)
                for a in np.linspace(-1,1,7):
                    for d in(-1,1):put(_boxv(np.array([c[0]+a*q[0],c[1]+d*q[1],-2.75]),E,(.03,.03,.55)),_BF,1);put(_boxv(np.array([c[0]+d*q[0],c[1]+a*q[1],-2.75]),E,(.03,.03,.55)),_BF,1)
            for xx in(15.55,18.3):
                put(_boxv(np.array([sg*xx,yc,133.9]),E,(.95,2.7,.9)),_BF,1);put(_boxv(np.array([sg*xx,yc,134.95]),E,(.75,2.0,.18)),_BF,1)
            put(_boxv(np.array([sg*16.9,yc+3.1,136.2]),E,(.05,.05,3.2)),_BF,1)
            for hh in(.55,1.1):
                for a in(-1,1):put(_boxv(np.array([sg*16.9,yc+a*4.6,133+hh]),E,(4.4,.03,.03)),_BF,1);put(_boxv(np.array([sg*16.9+a*4.4,yc,133+hh]),E,(.03,4.6,.03)),_BF,1)
            for a in np.linspace(-1,1,8):
                for d in(-1,1):put(_boxv(np.array([sg*16.9+a*4.4,yc+d*4.6,133.55]),E,(.03,.03,.55)),_BF,1)
            r0,r1=ring(0.,sg),ring(125.,sg)
            if r0 and r1:
                for zz in np.arange(2,125,1.2):
                    f=zz/125;c=r0[0]*(1-f)+r1[0]*f;w=r0[1]*(1-f)+r1[1]*f;X=c[0]-sg*(w[0]+.35);put(_boxv(np.array([X,yc+1.6,zz]),E,(.40,.42,.035)),_BF,1)
                for d in(-.40,.40):
                    a=np.array([r0[0][0]-sg*(r0[1][0]+.72),yc+1.6+d,2.]);b_=np.array([r1[0][0]-sg*(r1[1][0]+.72),yc+1.6+d,125.]);put(np.array([p_+np.array([dx,dy,0]) for p_ in(a,b_) for dx in(-.03,.03) for dy in(-.03,.03)]),[(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)],1)
        _obj('BFX_塔件'+ob.name[2:],np.concatenate(V),F,[m,kd],I)

    for o in list(D.collections['灯_桥塔'].objects) if '灯_桥塔' in D.collections else []:
        if '侧' in o.name:
            d=Vector((-math.copysign(1,o.location.x)*math.cos(.92),0,math.sin(.92)));o.rotation_mode='XYZ';o.rotation_euler=d.to_track_quat('-Z','Y').to_euler();o.data.spot_size=1.9;o.data.spot_blend=1.
_SHORE={}
def shore(seed=35):
    """render script"""
    if '岸灯0' not in D.objects or D.objects['岸灯0'].data.name.startswith('岸灯网'):return
    O=[D.objects[f'岸灯{i}'] for i in range(3)]
    if 'BFX岸原' not in D.meshes:
        p=np.concatenate([np.c_[_islands(o),np.full(len(_islands(o)),i)] for i,o in enumerate(O)]);k=D.meshes.new('BFX岸原');k.from_pydata(p[:,:3].tolist(),[],[]);k.use_fake_user=True
    k=D.meshes['BFX岸原'];P=np.empty(len(k.vertices)*3);k.vertices.foreach_get('co',P);P=P.reshape(-1,3);r=np.random.default_rng(seed);new=[[],[],[]]
    from mathutils import noise
    NA,WARM,LED=(1.,.42,.12),(1.,.70,.40),(.72,.88,1.);RED,GRN=(1.,.06,.03),(.15,1.,.55)
    put=lambda k,p,g_,s_,c:new[k].append((*p,*(np.array(c)*g_),s_))
    lit=lambda p:noise.noise(Vector((p[0]/900+3,p[1]/520,p[2]/200+.7)))+.35*noise.noise(Vector((p[0]/260,p[1]/170,5.)))
    L=np.array([lit(p) for p in P]);A=P[L>-.06]
    for p in A:
        if r.random()<.50:u=r.random();put(0,p,min(1.5,.16*math.exp(r.normal(0,1.))),r.uniform(.42,.75),NA if u<.55 else WARM if u<.86 else LED)
    for i in range(70):
        a=A[r.integers(len(A))];n=int(r.integers(9,34));st=r.uniform(30,48);shoreline=i<26;th=math.pi/2+r.normal(0,.10 if shoreline else .8);z=(SEA+r.uniform(6,11)) if shoreline else a[2];gz=0 if shoreline else r.uniform(-.004,.010);g_=r.uniform(.22,.6);c=NA if r.random()<.72 else LED
        for j in range(n):
            if r.random()<.94:put(0,(a[0]+math.cos(th)*st*j,a[1]+math.sin(th)*st*j,z+gz*st*j),g_*r.uniform(.8,1.2),.52,c)
    for _ in range(80):
        a=A[r.integers(len(A))];w,h=int(r.integers(3,9)),int(r.integers(3,15));g_=r.uniform(.07,.22);cw=WARM if r.random()<.75 else LED
        for i in range(w):
            for j in range(h):
                if r.random()<.33:put(1,(a[0],a[1]+i*6.5,a[2]+3+j*3.6),g_*r.uniform(.4,1.6),.34,cw if r.random()<.85 else (WARM if cw is LED else LED))
    for _ in range(16):put(2,A[r.integers(len(A))]+np.array((3.,3.,8.)),r.uniform(1.3,2.8),r.uniform(1.4,2.4),LED if r.random()<.5 else WARM)
    for c,n in((RED,11),(GRN,6)):
        for _ in range(n):put(2,A[r.integers(len(A))]+np.array((1.,5.,r.uniform(4,40))),r.uniform(.5,1.1),.75,c)
    cube=np.array([[x,y,z] for x in(-1,1) for y in(-1,1) for z in(-1,1)],float)*.35
    for i,o in enumerate(O):
        q=np.array(new[i]);me=D.meshes.new(f'BFX岸{i}');Mi=np.array(o.matrix_world.inverted());pw=(q[:,None,:3]+cube[None]).reshape(-1,3)@Mi[:3,:3].T+Mi[:3,3];me.from_pydata(pw.tolist(),[],(np.arange(len(q))[:,None,None]*8+np.array(_BF)[None]).reshape(-1,4).tolist())
        for m in o.data.materials:me.materials.append(m)
        o.data=me;o.visible_camera=False;_SHORE[('岸钠','岸白','岸冷')[i]]=q
    return {k:len(v) for k,v in _SHORE.items()}
DEAD=((-2,1),(4,-1),(-9,-1),(13,1),(-17,1),(21,-1),(27,1),(-26,-1))
def _bb(k):
    """render script"""
    k/=100.;r=1. if k<=66 else 1.293*(k-60)**-.1332;gr=(.39008*math.log(k)-.63184) if k<=66 else 1.1299*(k-60)**-.0755;b=1. if k>=66 else 0. if k<=19 else .5432*math.log(k-10)-1.19625
    c=np.clip(np.array([r,gr,b]),0,1)**2.2;return c/c.max()
def _lampchar(i,s_):
    """render script"""
    r=np.random.default_rng((i+500)*2+(s_>0));u=r.random();k=r.uniform(2050,2500) if u<.72 else r.uniform(3000,3500) if u<.9 else r.uniform(4200,5000)
    return k,0. if (i,s_) in DEAD else r.uniform(.55,1.15)
def _strength(mat,v,color=None):
    m=D.materials.get(mat)
    if m:
        for n in m.node_tree.nodes:
            if n.type=='EMISSION' and not n.name.startswith('Emission.0'):
                if not n.inputs['Strength'].is_linked:n.inputs['Strength'].default_value=v
                if color:n.inputs['Color'].default_value=(*color,1)
                break
def _lampmats(neck,head):
    """render script"""
    o=D.objects.get('项链灯')
    if o:
        c,vs,inv=_islands(o,None,True);r=np.random.default_rng(77);n=len(c);kt=r.uniform(4300,6500,n);amp=r.uniform(.5,1.1,n);amp[r.random(n)<.035]=0;cl=np.array([_bb(k)*np.array([.80,1.,.97]) for k in kt])*amp[:,None];A=np.zeros((len(o.data.vertices),3));A[vs]=cl[inv]
        if 'BFX色' in o.data.attributes:o.data.attributes.remove(o.data.attributes['BFX色'])
        _attr(o.data,'BFX色',A);_NECK['c']=cl;_NECK['p']=c;m=D.materials['项链灯'];t=m.node_tree;t.nodes.clear();g=G(t)
        if m.get('雾'):del m['雾']
        lp=t.nodes.new('ShaderNodeLightPath');t.links.new(g.n('ShaderNodeEmission',Color=g.n('ShaderNodeAttribute','Color',_set={'attribute_name':'BFX色'}),Strength=g.mr(lp.outputs['Is Camera Ray'],0,1,neck,9.,False)),t.nodes.new('ShaderNodeOutputMaterial').inputs[0])
    m=D.materials.get('桥灯头')
    if m:
        t=m.node_tree;t.nodes.clear();g=G(t);lp=t.nodes.new('ShaderNodeLightPath')
        if m.get('雾'):del m['雾']
        x=g.xyz(g.n('ShaderNodeNewGeometry','Position'));i=g.m('ROUND',g.m('DIVIDE',x[1],30.48));sd=g.m('SIGN',x[0]);dead=0.
        for a,b_ in DEAD:dead=g.m('ADD',dead,g.m('MULTIPLY',g.m('COMPARE',i,float(a),.1),g.m('COMPARE',sd,float(b_),.1)))
        wn=g.n('ShaderNodeTexWhiteNoise',None,_set={'noise_dimensions':'3D'},Vector=g.comb(i,sd,1.));k=g.n('ShaderNodeBlackbody',Temperature=g.mr(wn.outputs['Value'],.7,1.,2250.,4200.));st=g.m('MULTIPLY',g.mr(lp.outputs['Is Camera Ray'],0,1,head,14.,False),g.m('SUBTRACT',1.,g.m('MINIMUM',dead,1.)))
        t.links.new(g.n('ShaderNodeEmission',Color=k,Strength=st),t.nodes.new('ShaderNodeOutputMaterial').inputs[0])
    for o in [o for o in D.objects if o.type=='LIGHT' and o.name.startswith('桥灯_')]:
        if o.data.users>1:o.data=o.data.copy()
        w=o.matrix_world.translation;k,a=_lampchar(round(w.y/30.48),1 if w.x>0 else -1);e=o.get('e0',o.data.energy);o['e0']=e;o.data.energy=e*a;o.data.color=_bb(k);o.hide_render=a==0
_NECK={}
def sky(level=.30):
    """render script"""
    w=_S().world;t=w.node_tree;b=next(n for n in t.nodes if n.type=='BACKGROUND');g=G(t);s_=b.inputs['Color'];x=t.nodes.get('BFX天')
    if not x and s_.links:
        src=s_.links[0].from_socket;x=t.nodes.new('ShaderNodeMix');x.name='BFX天';x.data_type='RGBA';x.blend_type='MIX';x.inputs[0].default_value=.75;t.links.new(src,x.inputs[6]);bw=t.nodes.new('ShaderNodeRGBToBW');t.links.new(src,bw.inputs[0]);mu=t.nodes.new('ShaderNodeMix');mu.data_type='RGBA';mu.blend_type='MULTIPLY';mu.inputs[0].default_value=1.;t.links.new(bw.outputs[0],mu.inputs[6]);mu.inputs[7].default_value=(1.04,1.,.97,1);t.links.new(mu.outputs[2],x.inputs[7]);t.links.new(x.outputs[2],s_)
    b.inputs['Strength'].default_value=level
def _ships():
    """render script"""
    _drop('BFX_船');bpy.context.view_layer.update();pts={'船暖':[],'船白':[]};rg=np.random.default_rng(9)
    for o in [o for o in D.objects if o.name.startswith('货轮') and o.type=='MESH']:
        co=np.array([o.matrix_world@v.co for v in o.data.vertices]);c=co.mean(0);q=co[:,:2]-c[:2];w,V=np.linalg.eigh(q.T@q);ax=V[:,1];s=q@ax;a,b=s.min(),s.max();nr=V[:,0];hw=np.abs(q@nr).max();zt=co[:,2].max();dk=SEA+14
        at=lambda u,v,z:(c[0]+ax[0]*u+nr[0]*v*hw,c[1]+ax[1]*u+nr[1]*v*hw,z)
        for u in np.linspace(a*.94,b*.94,9):
            for v in(-.9,.9):pts['船暖'].append(at(u,v,dk+rg.uniform(0,3)))
        pts['船白']+=[at(a*.96,0,zt+9),at(b*.96,0,dk+16)]
        mi=[p for p in o.data.polygons if o.data.materials[p.material_index].name=='船楼']
        if mi:
            h=np.mean([o.matrix_world@p.center for p in mi],0)
            for k in range(14):pts['船暖' if k%3 else '船白'].append((h[0]+rg.uniform(-8,8),h[1]+rg.uniform(-8,8),rg.uniform(dk+4,zt+2)))
    for n,p in pts.items():
        if p:_beads('BFX_'+n,p,.9,(1,.72,.42) if n=='船暖' else (.9,.96,1),60. if n=='船暖' else 110.)
def _refl(on):
    """render script"""
    _drop('BFX_倒影')
    if not on:return
    L=lamps_of_bridge();sg=lambda p:np.where(p[:,:1]>=0,1.,-1.)
    for n,k,r,c,e,dx,dz in(('项链','项链',.8,(.62,.90,1.),80.,0,0),('路灯','路灯',1.1,(1.,.62,.32),300.,6.5,1.),('引桥','引桥',1.1,(1.,.62,.32),200.,4.,1.),('红灯','红灯',1.5,(1.,.05,.02),130.,0,1.)):
        p=L.get(k)
        if p is None or not len(p):continue
        p=p.copy();p[:,:1]+=sg(p)*dx;p[:,2]+=dz;o=_beads('BFX_倒影'+n,p,r,c,e);o.visible_camera=o.visible_diffuse=o.visible_transmission=False
def _beads(name,p,r,c,e):
    V=[];F=[]
    for q in p:
        b=len(V);V+=[tuple(np.array(q)+np.array(d)*r) for d in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))];F+=[tuple(b+i for i in f) for f in((0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5))]
    me=D.meshes.new(name);me.from_pydata(V,[],F);m=_mat(name);t=m.node_tree;t.nodes.clear();g=G(t);t.links.new(g.n('ShaderNodeEmission',Color=(*c,1),Strength=e),t.nodes.new('ShaderNodeOutputMaterial').inputs[0]);me.materials.append(m)
    o=D.objects.new(name,me);_col().objects.link(o);o.visible_shadow=False;return o
def grade(mode='sea',exposure=None):
    """render script"""
    S=_S();sea=mode=='sea';_ships();_refl(sea)
    sky(.30);_lampmats(700. if sea else 420.,900.);steel();cables();towers();shore();_strength('下层灯',90. if sea else 60.,(1.,.66,.36));_strength('航空红灯',900.)
    for i,n in enumerate(('岸灯钠','岸灯白','岸灯冷')):_strength(n,(16,12,12)[i] if sea else (9,7,7)[i])
    for o in list(D.collections['灯_桥塔'].objects) if '灯_桥塔' in D.collections else []:
        e=o.get('e0',o.data.energy);o['e0']=e;o.data.energy=e*((2.0 if '侧' in o.name else 2.0) if sea else 1.1);o.data.color=(1.,.80,.58) if '侧' in o.name else (1.,.88,.72)
    S.view_settings.exposure=exposure if exposure is not None else (.35 if sea else .75);S.cycles.sample_clamp_indirect=6
def all(cam,frames,mode='sea',clock=None,wind=WIND,exposure=None,car='HEARSE_ROOT'):
    grade(mode,exposure);wet();water(frames,wind,clock);haze(cam,frames,mode);snow(cam,frames,wind,mode,clock,car)
