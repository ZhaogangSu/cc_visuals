"""render script"""
import bpy,math,os
import numpy as np
from mathutils import Vector as V,Matrix,Euler
TEX=os.path.join(os.path.dirname(os.path.abspath(__file__)),'tex23');TAU=math.tau
sm=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
RB=26.7;MOUTH=166.;CAPZ=147.6;CAPH=25.4
OUT=[(0,4.6),(6,4.3),(11,3.2),(15,1.6),(17.6,.45),(19.6,.02),(21.2,.12),(23.4,1.05),(25.2,2.9),(26.2,5.4),(26.62,8.5),(26.7,13),(26.7,60),(26.7,99),(26.5,105),(25.9,110.5),(24.6,117),(22.4,124.5),(19.3,132),(16.4,138.2),(14.3,142.6),(13.6,144.4),(14.1,145.0),(14.35,145.8),(14.1,146.6),(12.9,147.2),(12.35,148.2),(12.3,151),(12.3,163),(12.15,164.6),(11.5,165.6),(10.6,166),(9.7,165.7),(9.1,164.8)]
INN=[(0,9.9),(6,9.4),(12,8.0),(17,6.6),(20.5,6.5),(22.6,7.6),(23.8,10.2),(24.25,14),(24.4,22),(24.4,60),(24.3,99),(24.0,105),(23.3,110.5),(21.9,117),(19.7,124.5),(16.7,132),(13.7,138.2),(11.4,142.6),(10.1,146),(9.3,150),(9.0,155),(9.0,163),(9.1,164.8)]
def _smooth(P,step):
    """render script"""
    P=np.array(P,float);Q=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]);o=[]
    for i in range(1,len(Q)-2):
        p0,p1,p2,p3=Q[i-1:i+3];d=[max(1e-6,np.linalg.norm(b-a))**.5 for a,b in((p0,p1),(p1,p2),(p2,p3))];t0,t1,t2,t3=0,d[0],d[0]+d[1],sum(d);t=np.linspace(t1,t2,24,endpoint=False)[:,None]
        A1=(t1-t)/(t1-t0)*p0+(t-t0)/(t1-t0)*p1;A2=(t2-t)/(t2-t1)*p1+(t-t1)/(t2-t1)*p2;A3=(t3-t)/(t3-t2)*p2+(t-t2)/(t3-t2)*p3
        B1=(t2-t)/(t2-t0)*A1+(t-t0)/(t2-t0)*A2;B2=(t3-t)/(t3-t1)*A2+(t-t1)/(t3-t1)*A3;o.append((t2-t)/(t2-t1)*B1+(t-t1)/(t2-t1)*B2)
    o=np.vstack(o+[P[-1:]]);s=np.r_[0,np.cumsum(np.hypot(*np.diff(o,axis=0).T))];n=max(8,int(s[-1]/step));u=np.linspace(0,s[-1],n+1);return np.c_[np.interp(u,s,o[:,0]),np.interp(u,s,o[:,1])]
_OP,_IP=_smooth(OUT,.25),_smooth(INN,.25)
def rout(z):q=_OP[(_OP[:,1]>9)&(_OP[:,1]<165)];return np.interp(z,q[:,1],q[:,0])
def rinn(z):q=_IP[_IP[:,1]>9.95];return np.interp(z,q[:,1],q[:,0])
def _sines(P,wl,seed,n=14):
    """render script"""
    r=np.random.default_rng(seed);d=r.standard_normal((n,3));d/=np.linalg.norm(d,axis=1)[:,None];w=TAU/wl*r.uniform(.6,1.5,n);return np.sin((P@(d*w[:,None]).T)+r.uniform(0,TAU,n)).sum(1)/math.sqrt(n/2)
def _mesh(name,co,faces,mats,mi=None,smooth=True):
    """render script"""
    me=bpy.data.meshes.new(name);F=np.asarray(faces,np.int32);tri=F[:,3]<0;cnt=np.where(tri,3,4);loops=F[F>=0]
    me.vertices.add(len(co));me.vertices.foreach_set('co',(np.asarray(co,np.float64)/1000).astype(np.float32).ravel());me.loops.add(len(loops));me.loops.foreach_set('vertex_index',loops);me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.r_[0,np.cumsum(cnt)[:-1]].astype(np.int32))
    for m in mats:me.materials.append(m)
    if mi is not None:me.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
    me.update(calc_edges=True);me.validate();me.polygons.foreach_set('use_smooth',np.full(len(me.polygons),smooth));return me
def _obj(name,me,root,at=(0,0,0)):
    o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);o.parent=root;o.location=V(at)/1000;return o
def _strip(n,m,off=0,flip=False,close=True):
    """render script"""
    i,k=np.mgrid[0:n-1,0:m if close else m-1];k1=(k+1)%m;q=np.stack([i*m+k,i*m+k1,(i+1)*m+k1,(i+1)*m+k],-1).reshape(-1,4)+off;return q[:,::-1] if flip else q
def _float(me,name,v):a=me.attributes.new(name,'FLOAT','POINT');a.data.foreach_set('value',np.asarray(v,np.float32))

class NT:
    def __init__(s,m):s.t=m if hasattr(m,'nodes') else m.node_tree
    def n(s,k,out=0,ins=None,**p):
        x=s.t.nodes.new(k)
        for a,b in p.items():setattr(x,a,b)
        for a,b in(ins or {}).items():
            if b is None:continue
            if hasattr(b,'is_output'):s.t.links.new(b,x.inputs[a])
            else:x.inputs[a].default_value=b
        return x.outputs[out] if out is not None else x
    def m(s,op,*a):return s.n('ShaderNodeMath',ins=dict(enumerate(a)),operation=op)
    def v(s,op,*a,out=0):return s.n('ShaderNodeVectorMath',out,ins=dict(enumerate(a)),operation=op)
    def mr(s,x,a,b,c=0.,d=1.):return s.n('ShaderNodeMapRange',ins={0:x,1:a,2:b,3:c,4:d},interpolation_type='SMOOTHSTEP')
    def attr(s,n,typ='GEOMETRY',out='Fac'):return s.n('ShaderNodeAttribute',out,attribute_name=n,attribute_type=typ)
    def noise(s,co,sc,det=3,dist=0,ro=.5):return s.n('ShaderNodeTexNoise',ins={'Vector':co,'Scale':sc,'Detail':det,'Distortion':dist,'Roughness':ro})
    def img(s,f,co,data=False,out=0,**k):
        im=bpy.data.images.load(os.path.join(TEX,f),check_existing=True)
        if data:im.colorspace_settings.name='Non-Color'
        return s.n('ShaderNodeTexImage',out,ins={0:co},image=im,**k)
    def bump(s,h,dist,st=1.,nrm=None):return s.n('ShaderNodeBump',ins={'Height':h,'Distance':dist,'Strength':st,'Normal':nrm})
    def absorb(s,T,L,ln):
        """render script"""
        k=s.m('DIVIDE',ln,L);return s.n('ShaderNodeCombineColor',ins={i:s.m('POWER',float(T[i]),k) for i in range(3)})
def _new(n):
    m=bpy.data.materials.new(n);m.use_nodes=True;m.node_tree.nodes.clear();return m,NT(m)
def _clear(t,ior,col,shadow,rough=0.,nrm=None,skip=None):
    """render script"""
    lp=t.n('ShaderNodeLightPath',None);g=t.n('ShaderNodeBsdfGlass',ins={'Color':col,'IOR':ior,'Roughness':rough,'Normal':nrm},distribution='GGX')
    f=t.m('MAXIMUM',t.m('MAXIMUM',lp.outputs['Is Shadow Ray'],lp.outputs['Is Diffuse Ray']),t.m('GREATER_THAN',lp.outputs['Ray Depth'],12.))
    s=t.n('ShaderNodeMixShader',ins={0:f,1:g,2:t.n('ShaderNodeBsdfTransparent',ins={0:shadow})})
    if skip is not None:s=t.n('ShaderNodeMixShader',ins={0:skip,1:s,2:t.n('ShaderNodeBsdfTransparent',ins={0:col})})
    t.n('ShaderNodeOutputMaterial',None,ins={0:s});return lp
GT,GL=(.17,.71,.33),.0085
LT,LL=(.70,.91,.50),.048
def _back(t,ln_col):
    """render script"""
    return t.n('ShaderNodeMix',2,ins={0:t.n('ShaderNodeNewGeometry','Backfacing'),6:(1,1,1,1),7:ln_col},data_type='RGBA')
def _cos(t):g=t.n('ShaderNodeNewGeometry',None);return t.m('ABSOLUTE',t.v('DOT_PRODUCT',g.outputs['Normal'],g.outputs['Incoming'],out=1))
def _scale(t,c,f):return t.v('SCALE',c) if f is None else t.n('ShaderNodeVectorMath',ins={0:c,3:f},operation='SCALE')
def mat_outer(cheap):
    m,t=_new('六神_玻璃外');lp=t.n('ShaderNodeLightPath','Ray Length');cs=_cos(t);lq=t.attr('lq');low=t.mr(lq,.0004,-.0004)
    sh=t.absorb(GT,GL,t.m('DIVIDE',.0022,t.m('MAXIMUM',cs,.16)));foc=t.m('ADD',t.m('MULTIPLY',low,t.m('SUBTRACT',t.mr(cs,.25,1.,.35,1.42),1.)),1.);sh=_scale(t,sh,foc)
    if cheap:
        g=t.n('ShaderNodeBsdfGlass',ins={'Color':_back(t,t.absorb([a*b for a,b in zip(GT,LT)],.052,lp)),'IOR':1.40,'Roughness':.02})
        thin=t.n('ShaderNodeMixShader',ins={0:t.n('ShaderNodeFresnel',ins={0:1.6}),1:t.n('ShaderNodeBsdfTransparent',ins={0:t.absorb(GT,GL,t.m('DIVIDE',.0022,t.m('MAXIMUM',cs,.2)))}),2:t.n('ShaderNodeBsdfGlossy',ins={'Roughness':.03,'Color':(1,1,1,1)})})
        L=t.n('ShaderNodeLightPath',None);s=t.n('ShaderNodeMixShader',ins={0:low,1:thin,2:g});s=t.n('ShaderNodeMixShader',ins={0:t.m('MAXIMUM',L.outputs['Is Shadow Ray'],L.outputs['Is Diffuse Ray']),1:s,2:t.n('ShaderNodeBsdfTransparent',ins={0:sh})});t.n('ShaderNodeOutputMaterial',None,ins={0:s});return m
    uv=t.n('ShaderNodeUVMap',uv_map='UV');co=t.n('ShaderNodeTexCoord','Object')
    pr=t.n('ShaderNodeSeparateColor',ins={0:t.img('prints_2k.jpg',uv,True)});big=t.noise(co,28.,4,.8)
    pm=t.m('MULTIPLY',t.mr(pr,.16,.52),t.mr(big,.44,.62,.10,1.))
    st=t.n('ShaderNodeSeparateColor',ins={0:t.img('streaks_2k.jpg',uv,True)});pm=t.m('ADD',pm,t.m('MULTIPLY',t.mr(st,.12,.5),.22))
    wet=t.attr('wet','OBJECT');cell=t.n('ShaderNodeTexVoronoi',ins={'Vector':co,'Scale':2600.});clr=t.attr('track')
    fog=t.m('MULTIPLY',t.m('MULTIPLY',wet,t.m('SUBTRACT',1.,clr)),t.m('MULTIPLY',t.mr(t.noise(co,45.,5,.6),.40,.60),t.mr(lq,.012,-.006,.18,1.)))
    ro=t.m('ADD',t.m('MULTIPLY',pm,.20),t.m('MULTIPLY',fog,.17))
    n1=t.bump(t.noise(co,420.,2),.00002,.5);n2=t.bump(pr,.000012,t.m('MULTIPLY',pm,.8),n1);n3=t.bump(cell,.00014,t.m('MULTIPLY',fog,.55),n2)
    _clear(t,1.52,_back(t,t.absorb(GT,GL,lp)),sh,ro,n3,skip=t.m('MULTIPLY',t.attr('glued'),t.n('ShaderNodeNewGeometry','Backfacing')));return m
def mat_inner():
    m,t=_new('六神_玻璃内');lp=t.n('ShaderNodeLightPath','Ray Length');cs=_cos(t);lq=t.attr('lq');low=t.m('LESS_THAN',lq,0.);bf=t.n('ShaderNodeNewGeometry','Backfacing');co=t.n('ShaderNodeTexCoord','Object')
    ior=t.n('ShaderNodeMix',ins={0:low,2:1.52,3:1.52/1.36})
    inside=t.n('ShaderNodeMix',2,ins={0:low,6:(1,1,1,1),7:t.absorb(LT,LL,lp)},data_type='RGBA');c=t.n('ShaderNodeMix',2,ins={0:bf,6:inside,7:t.absorb(GT,GL,lp)},data_type='RGBA')
    sh=t.n('ShaderNodeMix',2,ins={0:low,6:(1,1,1,1),7:t.absorb(LT,LL,t.m('MULTIPLY',cs,.024))},data_type='RGBA')
    film=t.n('ShaderNodeMapping',ins={0:co,'Scale':(1,1,.22)});h=t.noise(film,210.,2,.5);wetline=t.m('MULTIPLY',t.mr(lq,.030,.0005),t.m('SUBTRACT',1.,low))
    _clear(t,ior,c,sh,0.,t.bump(t.mr(h,.45,.72),.00035,t.m('MULTIPLY',wetline,.55)));return m
def mat_liquid(cheap=False):
    m,t=_new('六神_液面');lp=t.n('ShaderNodeLightPath','Ray Length');_clear(t,1.36,_back(t,t.absorb(LT,LL,lp)),(1,1,1,1));return m
def mat_simple(name,ior,col=(1,1,1,1)):m,t=_new(name);_clear(t,ior,col,(.93,.95,.94,1));return m
def mat_paper():
    m,t=_new('六神_纸标');uv=t.n('ShaderNodeUVMap',uv_map='UV');c=t.img('liushen_label.jpg',uv);k=t.n('ShaderNodeSeparateColor',None,ins={0:t.img('liushen_mask.jpg',uv,True)});co=t.n('ShaderNodeTexCoord','Object')
    bare,stain,ink=k.outputs;fib=t.noise(co,1700.,3);ro=t.m('ADD',t.m('ADD',.58,t.m('MULTIPLY',bare,.32)),t.m('MULTIPLY',ink,-.16))
    h=t.m('ADD',t.m('MULTIPLY',fib,t.m('ADD',.35,t.m('MULTIPLY',bare,.9))),t.m('ADD',t.m('MULTIPLY',bare,-1.),t.m('MULTIPLY',ink,.12)));nb=t.bump(h,.00006,.9)
    bf=t.n('ShaderNodeNewGeometry','Backfacing');bk=t.n('ShaderNodeMix',2,ins={0:.16,6:(.70,.66,.54,1),7:c},data_type='RGBA');col=t.n('ShaderNodeMix',2,ins={0:bf,6:c,7:bk},data_type='RGBA')
    p=t.n('ShaderNodeBsdfPrincipled',ins={'Base Color':col,'Roughness':ro,'Specular IOR Level':.35,'Normal':nb});tr=t.n('ShaderNodeBsdfTranslucent',ins={0:t.v('MULTIPLY',c,(.95,.85,.65)),1:nb})
    t.n('ShaderNodeOutputMaterial',None,ins={0:t.n('ShaderNodeMixShader',ins={0:.20,1:p,2:tr})});return m
def mat_cap():
    m,t=_new('六神_盖');co=t.n('ShaderNodeTexCoord','Object');w=t.attr('worn');sc=t.n('ShaderNodeSeparateColor',ins={0:t.img('scratches_2k.jpg',t.n('ShaderNodeMapping',ins={0:t.n('ShaderNodeUVMap',uv_map='UV'),'Scale':(2,1,1)}),True)})
    a=t.noise(co,180.,6);b=t.noise(co,60.,4,.6);wear=t.m('MULTIPLY',w,t.mr(a,.36,.62));dirt=t.m('MULTIPLY',t.attr('groove'),t.mr(b,.30,.62,.25,.85))
    c=t.n('ShaderNodeMix',2,ins={0:wear,6:(.008,.150,.055,1),7:(.10,.34,.18,1)},data_type='RGBA');c=t.n('ShaderNodeMix',2,ins={0:t.m('MULTIPLY',dirt,.62),6:c,7:(.030,.042,.024,1)},data_type='RGBA');c=t.n('ShaderNodeMix',2,ins={0:t.m('MULTIPLY',t.mr(sc,.25,.8),.35),6:c,7:(.16,.36,.22,1)},data_type='RGBA')
    ro=t.m('ADD',t.m('ADD',.27,t.m('MULTIPLY',b,.16)),t.m('ADD',t.m('MULTIPLY',wear,.22),t.m('MULTIPLY',dirt,.28)))
    p=t.n('ShaderNodeBsdfPrincipled',ins={'Base Color':c,'Roughness':ro,'IOR':1.5,'Subsurface Weight':.18,'Subsurface Scale':.0012,'Subsurface Radius':(.3,1.,.4),'Normal':t.bump(t.m('ADD',t.noise(co,900.,3),t.m('MULTIPLY',sc,-.8)),.00005,.45)});t.n('ShaderNodeOutputMaterial',None,ins={0:p});return m
def mat_plain(name,col,ro):m,t=_new(name);t.n('ShaderNodeOutputMaterial',None,ins={0:t.n('ShaderNodeBsdfPrincipled',ins={'Base Color':(*col,1),'Roughness':ro})});return m

B0=np.array([0,0,60.])
FILLS=(0.,.15,.3,.45,.6,.8,1.);CN=33;C0,C1=-75.,115.
_tab=None
def _table():
    """render script"""
    global _tab
    if _tab is None:
        z=np.arange(6.2,MOUTH,.8);q=_IP;P,W=[],[]
        R=rinn(z);fl=np.interp(z,q[:16,1][::-1],q[:16,0][::-1])
        a=(np.arange(420)*2.399963);u=np.sqrt((np.arange(420)+.5)/420)
        floor=lambda r:np.interp(r,q[:np.argmax(q[:,0]>20.5),0],q[:np.argmax(q[:,0]>20.5),1])
        for zz in z:
            Rr=np.interp(zz,q[q[:,1]>6.55][:,1],np.maximum.accumulate(q[q[:,1]>6.55][:,0])) if zz<24 else rinn(zz)
            r=u*Rr;ok=(zz>floor(r));P.append(np.c_[r*np.cos(a),r*np.sin(a),np.full(420,zz)][ok]);W.append(np.full(ok.sum(),math.pi*Rr*Rr/420*.8))
        P=np.vstack(P)-B0;W=np.concatenate(W);_tab=np.zeros((len(FILLS),CN))
        for j,c in enumerate(np.linspace(-1,1,CN)):
            s=P@np.array([math.sqrt(1-c*c),0,c]);o=np.argsort(s);cw=np.cumsum(W[o]);_tab[:,j]=np.interp([f*195000 for f in FILLS],cw,s[o])
        _table.full=W.sum()/1000
    return _tab
def _levels(t,root,lift):
    """render script"""
    oi=t.n('GeometryNodeObjectInfo',None,ins={'Object':root},transform_space='ORIGINAL')
    up=t.n('FunctionNodeRotateVector',ins={0:(0,0,1),1:t.n('FunctionNodeInvertRotation',ins={0:oi.outputs['Rotation']})})
    gi=t.n('NodeGroupInput',None);up=t.v('NORMALIZE',t.v('ADD',up,t.n('ShaderNodeCombineXYZ',ins={0:gi.outputs['SloshX'],1:gi.outputs['SloshY']})))
    x=t.m('MULTIPLY_ADD',t.n('ShaderNodeSeparateXYZ','Z',ins={0:up}),.5,.5);T=_table();r=None
    for i,f in enumerate(FILLS):
        fc=t.n('ShaderNodeFloatCurve',None,ins={'Factor':1.,'Value':x});c=fc.mapping.curves[0]
        while len(c.points)<CN:c.points.new(.5,.5)
        for p,(a,b) in zip(c.points,zip(np.linspace(0,1,CN),(T[i]-C0)/(C1-C0))):p.location=(a,b)
        fc.mapping.update()
        r=fc.outputs[0] if r is None else t.n('ShaderNodeMix',ins={0:t.n('ShaderNodeMapRange',ins={0:gi.outputs['Fill'],1:FILLS[i-1],2:f}),2:r,3:fc.outputs[0]})
    return up,t.m('MULTIPLY',t.m('MULTIPLY_ADD',r,C1-C0,C0),.001),gi
def _group(name,root):
    g=bpy.data.node_groups.new(name,'GeometryNodeTree');I=g.interface;I.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');I.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    for k in('Fill','SloshX','SloshY'):I.new_socket(k,in_out='INPUT',socket_type='NodeSocketFloat')
    return g,NT(g)
MEN,MLEN=.0012,.0013
def _attach(o,root,g):
    md=o.modifiers.new('液','NODES');md.node_group=g
    for s in g.interface.items_tree:
        if s.in_out=='INPUT' and s.name in('Fill','SloshX','SloshY'):
            k={'Fill':'fill','SloshX':'slosh_x','SloshY':'slosh_y'}[s.name];q=getattr(md.properties.inputs,s.identifier);q.value=float(root[k]);d=q.driver_add('value').driver;d.type='AVERAGE';v=d.variables.new();v.targets[0].id=root;v.targets[0].data_path='["%s"]'%k
def gn_mark(root):
    """render script"""
    g,t=_group('六神_量液面',root);up,c,gi=_levels(t,root,0);d=t.v('DOT_PRODUCT',t.v('SUBTRACT',t.n('GeometryNodeInputPosition'),tuple(B0/1000)),up,out=1)
    st=t.n('GeometryNodeStoreNamedAttribute',ins={'Geometry':gi.outputs[0],'Name':'lq','Value':t.m('SUBTRACT',t.m('SUBTRACT',d,c),MEN)},data_type='FLOAT',domain='POINT');t.n('NodeGroupOutput',None,ins={0:st});return g
def gn_surf(root,glass):
    """render script"""
    g,t=_group('六神_液面',root);up,c,gi=_levels(t,root,0);A=lambda n:t.n('GeometryNodeInputNamedAttribute',ins={'Name':n},data_type='FLOAT')
    q=t.n('FunctionNodeAlignRotationToVector',ins={'Vector':up},axis='Z');an=A('ang');dr=t.n('FunctionNodeRotateVector',ins={0:t.n('ShaderNodeCombineXYZ',ins={0:t.m('COSINE',an),1:t.m('SINE',an)}),1:q})
    An=t.v('MULTIPLY',up,(.23,.23,1.));ctr=t.v('ADD',tuple(B0/1000),t.n('ShaderNodeVectorMath',ins={0:An,3:t.m('DIVIDE',c,t.v('DOT_PRODUCT',up,An,out=1))},operation='SCALE'));oi=t.n('GeometryNodeObjectInfo','Geometry',ins={'Object':glass},transform_space='ORIGINAL')
    rc=t.n('GeometryNodeRaycast',None,ins={'Target Geometry':oi,'Source Position':ctr,'Ray Direction':dr,'Ray Length':.2});dz=t.n('ShaderNodeSeparateXYZ','Z',ins={0:dr});cz=t.n('ShaderNodeSeparateXYZ','Z',ins={0:ctr})
    lim=t.m('DIVIDE',t.m('SUBTRACT',(MOUTH-.4)/1000,cz),t.m('MAXIMUM',dz,.0001));hit=t.n('GeometryNodeSwitch',ins={0:rc.outputs['Is Hit'],1:.2,2:t.m('ADD',rc.outputs['Hit Distance'],.00004)},input_type='FLOAT');D=t.m('MAXIMUM',t.m('MINIMUM',hit,lim),0.)
    back=t.m('MINIMUM',A('dist'),t.m('MULTIPLY',D,A('frac')));z=t.m('MULTIPLY',t.m('EXPONENT',t.m('DIVIDE',back,-MLEN)),MEN)
    pos=t.v('ADD',t.v('ADD',ctr,t.n('ShaderNodeVectorMath',ins={0:dr,3:t.m('SUBTRACT',D,back)},operation='SCALE')),t.n('ShaderNodeVectorMath',ins={0:up,3:z},operation='SCALE'))
    t.n('NodeGroupOutput',None,ins={0:t.n('GeometryNodeSetPosition',ins={'Geometry':gi.outputs[0],'Position':pos})});return g

def _angles(m):
    """render script"""
    a=np.linspace(0,TAU,m,endpoint=False);return a-.42*np.sin(2*a)/2*1. if m>100 else a
def build_glass(cheap,mats,gluef):
    m=48 if cheap else 384;a=_angles(m);ca,sa=np.cos(a),np.sin(a)
    if cheap:
        P=_smooth(OUT,2.2);P=P[P[:,1]>=0];P[0,0]=.05
        k=len(P);co=np.stack([P[:,:1]*ca,P[:,:1]*sa,np.repeat(P[:,1:],m,1)],-1).reshape(-1,3);co=np.vstack([co,[0,0,163.]]);top=(k-1)*m;F=np.vstack([_strip(k,m),[[top+i,top+(i+1)%m,k*m,-1] for i in range(m)],[[(i+1)%m,i,0,-1] for i in range(1,m-1)]]);return _mesh('六神_玻璃',co,F,mats),co
    PO,PI=_smooth(OUT,.62),_smooth(INN,.75)
    def dense(P,z0,z1,st):
        i=(P[:,1]>z0)&(P[:,1]<z1)&(np.arange(len(P))<len(P)*.93);k=np.where(i)[0];z=np.arange(P[k[0],1],P[k[-1],1],st);return np.vstack([P[:k[0]],np.c_[np.interp(z,P[k,1],P[k,0]),z],P[k[-1]:]])
    PO=dense(PO,148.4,163.8,.22);PO[0,0]=PI[0,0]=.03
    def ring(P):return np.stack([P[:,:1]*ca,P[:,:1]*sa,np.repeat(P[:,1:],m,1)],-1).reshape(-1,3)
    O_,I_=ring(PO),ring(PI);AN=np.tile(a,len(PO));r,z=np.hypot(O_[:,0],O_[:,1]),O_[:,2].copy();rad=np.c_[np.cos(AN),np.sin(AN)]
    body=sm(z,6,16)*(1-sm(z,136,146))
    d=body*(.045*_sines(O_,34,1)+.016*_sines(O_*[1,1,.45],10,2)+.0035*_sines(O_,3.2,3))+body*.10*np.cos(2*AN+.6)
    s=np.minimum(np.abs(np.angle(np.exp(1j*AN))),np.abs(np.angle(np.exp(1j*(AN-math.pi)))))*r
    seam=(.085+.03*_sines(O_[:,[2,2,2]],9,4))*np.exp(-(s/.17)**2)+.05*sm(s,.5,.0)*np.sign(np.sin(AN));d+=seam*sm(z,1.5,4)*(1-sm(z,144,147)*.45)*(z<163)
    th=(AN-1.1)%TAU;TH=0
    for k in range(3):
        t_=(th+k*TAU)/TAU;zc=151.6+5.0*t_;env=sm(t_,0,.10)*(1-sm(t_,1.55,1.68));TH=np.maximum(TH,env*np.exp(-(np.abs(z-zc)/1.0)**2.6))
    d+=1.05*TH*(r<13.6)*(z>148)
    kn=np.exp(-((r-20)/1.9)**4)*(z<1.2);d2=-.16*kn*(.5+.5*np.cos(AN*96+.35*(r-20)))**2
    O_[:,:2]+=rad*d[:,None];O_[:,2]-=d2-(.05*_sines(O_,14,6))*(z<5)*(r<17)
    AI=np.tile(a,len(PI));zi=I_[:,2];w=(.17*_sines(I_*[1,1,.6],30,11)+.05*_sines(I_*[1,1,.5],11,12))*sm(zi,9,18)*(1-.7*sm(zi,135,150))+.35*np.cos(AI-2.2)*sm(zi,8,30)*(1-sm(zi,100,140))
    I_[:,:2]+=np.c_[np.cos(AI),np.sin(AI)]*w[:,None];I_[:,2]+=(.35*_sines(I_,17,13)+.12*_sines(I_,7,14))*(zi<12)*(np.hypot(I_[:,0],I_[:,1])<19)
    I_[-m:]=O_[-m:];no,ni=len(PO),len(PI);co=np.vstack([O_,I_[:-m]]);Fo=_strip(no,m);Fi=_strip(ni,m,flip=True);Fi=np.where(Fi>=(ni-1)*m,Fi-(ni-1)*m+(no-1)*m-no*m,Fi)+no*m
    cap=lambda off,fl:np.array([[off,off+i+1,off+i,-1] if not fl else [off,off+i,off+i+1,-1] for i in range(1,m-1)])
    F=np.vstack([Fo,cap(0,False),Fi,cap(no*m,True)]);mi=np.r_[np.zeros(len(Fo)+m-2),np.ones(len(Fi)+m-2)]
    me=_mesh('六神_玻璃',co,F,mats,mi);uv=me.uv_layers.new(name='UV');li=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',li)
    A=np.arctan2(co[:,1],co[:,0])/TAU;U=A[li]*2;pl=np.empty(len(me.polygons),np.int32);me.polygons.foreach_get('loop_start',pl);pid=np.repeat(np.arange(len(pl)),np.diff(np.r_[pl,len(li)]));mx=np.maximum.reduceat(U,pl)[pid];U=np.where(mx-U>1,U+2,U)
    uv.data.foreach_set('uv',np.c_[U,co[li,2]/84].astype(np.float32).ravel());gl=np.zeros(len(co),np.float32);gl[:no*m]=gluef(AN,z,O_);_float(me,'glued',gl);return me,co[:no*m].reshape(no,m,3)
LW,LZ0,LZ1=68.,27.,95.
def label_height():return np.load(os.path.join(TEX,'liushen_h.npy')).astype(np.float64)[::-1]
def _bil(H,u,v):
    n=H.shape[0]-1;x,y=np.clip(u,0,1)*n,np.clip(v,0,1)*n;i,j=np.minimum(x.astype(int),n-1),np.minimum(y.astype(int),n-1);f,g=x-i,y-j;return (H[j,i]*(1-f)+H[j,i+1]*f)*(1-g)+(H[j+1,i]*(1-f)+H[j+1,i+1]*f)*g
def _curl(u,v):
    """render script"""
    x,y=u*68,v*68;c=np.clip((23-(68-x)*.80-y)/23,0,1);d=np.clip((10-x*.9-(68-y))/10,0,1);e=np.clip(1-(68-x)/3.2,0,1)*sm(y,26,38)*(1-sm(y,44,60));return c,d,e
def lift(u,v):c,d,e=_curl(u,v);x,y=u*68,v*68;f=np.clip((8-x-y)/8,0,1);g=np.clip((9-(68-x)-(68-y)*.9)/9,0,1);return 6.8*c**2.1+2.2*d**2+.75*e**1.6+1.5*f**1.8+1.8*g**1.8
def build_label(mats,cheap,surf):
    n=40 if cheap else 230;u,v=np.meshgrid(np.linspace(0,1,n+1),np.linspace(0,1,n+1));H=label_height();ed=np.minimum.reduce([u,v,1-u,1-v])*68
    X=np.stack([u*68,v*68,0*u],-1).reshape(-1,3);jag=lambda s,w:(w*(.6*_sines(X,7,s)+.4*_sines(X,1.6,s+1)+.3*_sines(X,.55,s+2))).reshape(u.shape)
    k=np.exp(-ed/1.2);dx=(np.where(u<.5,1,-1)*(np.minimum(u,1-u)*68<4)*k*(.35+jag(21,.42)));dy=(np.where(v<.5,1,-1)*(np.minimum(v,1-v)*68<4)*k*(.30+jag(31,.40)))
    cr=np.clip((np.hypot(u*68-68,v*68-68)-0)/2.2,0,1);dx-=(1-cr)*1.3;dy-=(1-cr)*1.0
    h=np.maximum(_bil(H,u,v),0)*1.25+lift(u,v);z=LZ0+v*68+dy;an=-math.pi/2+math.radians(1.1)*0+(u*68-34+dx)/RB+ (v-.5)*68*math.tan(math.radians(.9))/RB;z=z+(u-.5)*68*math.tan(math.radians(.9))
    c,_,_=_curl(u,v);q=c**1.7;an=an-q*5.5/RB;z=z+q*4.6
    def base(an,z):return RB+.11*np.cos(2*an+.6)
    def pos(off):r=base(an,z)+h+.13+off;return np.stack([r*np.cos(an),r*np.sin(an),z],-1).reshape(-1,3)
    T=pos(0);w=n+1;F=_strip(w,w,close=False)
    b=np.r_[np.arange(w),np.arange(1,w)*w+n,(n*w+np.arange(n-1,-1,-1)),np.arange(n-1,0,-1)*w];co=np.vstack([T,T[b],pos(-.11)[b]]);L=len(b);i=np.arange(L);j=(i+1)%L;o=w*w
    F=np.vstack([F,np.stack([o+i,o+L+i,o+L+j,o+j],-1)]);me=_mesh('六神_纸标',co,F,mats,np.r_[np.zeros(n*n),np.ones(L)]);uv=me.uv_layers.new(name='UV');li=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',li)
    UV=np.c_[(u).ravel(),(v).ravel()];UV=np.vstack([UV,UV[b],UV[b]]);uv.data.foreach_set('uv',UV[li].astype(np.float32).ravel());return me
def glue_mask(an,z,O_):
    t=math.tan(math.radians(.9));x=((an+math.pi/2+math.pi)%TAU-math.pi)*RB;y=z-LZ0-34;u,v=(x-y*t+34)/68,(y-x*t+34)/68;ok=(u>.02)&(u<.98)&(v>.02)&(v<.98);H=np.maximum(_bil(label_height(),u,v),0)+lift(np.clip(u,0,1),np.clip(v,0,1));return np.where(ok,1-sm(H,.05,.11),0)
def build_cap(cheap,mats):
    m=72 if cheap else 720;a=np.linspace(0,TAU,m,endpoint=False);R,Hh=14.9,CAPH
    P=[(R-1.5,1.2),(R-1.35,.25),(R-1.0,0),(R-.35,0),(R-.08,.18),(R,.5),(R,2.1),(R-.1,2.35),(R-.42,2.5),(R-.42,2.75),(R-.1,2.95),(R-.04,3.3)]+[(R-.04-.012*k,3.3+k*(Hh-6.2)/16) for k in range(1,17)]+[(R-.30,Hh-2.4),(R-.62,Hh-1.5),(R-1.15,Hh-.72),(R-1.9,Hh-.22),(R-2.9,Hh-.02),(R-4,Hh),(R-4.5,Hh-.10),(R-5,Hh-.32),(R-6.5,Hh-.36),(3,Hh-.30),(1.7,Hh-.30),(1.35,Hh-.16),(1.1,Hh-.12),(.9,Hh-.24),(.02,Hh-.24)]
    if cheap:P=[p for i,p in enumerate(P) if i in(0,2,3,5,12,28,30,32,34,42)]
    P=np.array(P);n=len(P);r,z=np.repeat(P[:,0],m),np.repeat(P[:,1],m);A=np.tile(a,n);rib=.5+.5*np.cos(72*A);side=sm(z,3.1,4.0)*(1-sm(z,Hh-2.6,Hh-1.4))*(r>R-1);prof=np.clip(rib*1.7-.25,0,1)**.8
    rr=r-(0 if cheap else .46)*side*(1-prof);Q=np.stack([rr*np.cos(A),rr*np.sin(A),z],-1)
    if not cheap:Q[:,2]+=.05*_sines(Q,16,71)*(r<R-3)*(z>5);Q[:,:2]*=(1+.0016*np.cos(2*A+1)+.0009*_sines(Q,12,72))[:,None]
    ip=np.array([(R-1.5,1.2),(R-1.7,3),(R-1.75,Hh-3.2),(R-2.3,Hh-2.4),(.02,Hh-2.4)]) if cheap else np.array([(R-1.5,1.2),(R-1.7,2.2)]+[(R-1.75,2.2+.35*k) for k in range(1,56)]+[(R-1.8,Hh-3.2),(R-2.3,Hh-2.4),(R-6,Hh-2.4),(.02,Hh-2.4)])
    k=len(ip);ir,iz=np.repeat(ip[:,0],m),np.repeat(ip[:,1],m);IA=np.tile(a,k);t_=((IA+2)%TAU)/TAU;TH=0
    for q in range(3):zc=4.6+5*(t_+q);TH=np.maximum(TH,np.exp(-(np.abs(iz-zc)/.85)**2.6)*sm(t_+q,0,.1)*(1-sm(t_+q,2.1,2.25)))
    if not cheap:ir=ir-.75*TH*(iz<Hh-4)*(iz>2.5)
    I_=np.stack([ir*np.cos(IA),ir*np.sin(IA),iz],-1);co=np.vstack([Q,I_]);F=np.vstack([_strip(n,m),_strip(k,m,n*m,flip=True)]);mi=np.r_[np.zeros((n-1)*m),np.zeros((k-2)*m),np.ones(m)]
    me=_mesh('六神_盖',co,F,mats,mi);uv=me.uv_layers.new(name='UV');li=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',li);AA=np.r_[A,IA]/TAU;uv.data.foreach_set('uv',np.c_[AA[li],co[li,2]/90+np.hypot(co[li,0],co[li,1])/90].astype(np.float32).ravel())
    g=np.r_[side*(1-prof)+np.exp(-((z-2.6)/.3)**2)*(r>R-1),np.zeros(len(I_))];w=np.r_[np.clip(sm(z,Hh-3.2,Hh-1.0)*(r>R-2.4)+.75*side*sm(prof,.9,1)+.6*(z<.4)*(r>R-.6),0,1),np.zeros(len(I_))];_float(me,'groove',np.clip(g,0,1));_float(me,'worn',w);return me
_ICO=None
def _dome():
    """render script"""
    global _ICO
    if _ICO is None:
        P=[(0,0,1.)];F=[]
        for j,t in enumerate(np.radians([18,38,58,75,90])):P+=[(math.sin(t)*math.cos(TAU*k/14),math.sin(t)*math.sin(TAU*k/14),math.cos(t)) for k in range(14)]
        P+=[(1.02*math.cos(TAU*k/14),1.02*math.sin(TAU*k/14),-.12) for k in range(14)];P.append((0,0,-.12));P=np.array(P)
        F=[(0,1+k,1+(k+1)%14,-1) for k in range(14)]+[tuple(x) for x in _strip(6,14,1)]+[(85,71+(k+1)%14,71+k,-1) for k in range(14)];_ICO=(P,np.array(F))
    return _ICO
def build_drops(grid,wet,seed,mat):
    """render script"""
    r=np.random.default_rng(seed);no,m,_=grid.shape;zz=grid[:,0,2];body=np.where((np.hypot(grid[:,0,0],grid[:,0,1])>14.3)&(zz>4))[0]
    N=int(5200*wet);R=np.clip(.13*(1-r.random(N))**(-1/2.1),.13,1.75);R=np.sort(R)[::-1];z=5+r.random(N)*136;an=r.random(N)*TAU;nz=_sines(np.c_[np.cos(an)*26,np.sin(an)*26,z],22,seed+5);keep=(nz>-.75+.5*(z>112))|(R>1.2);R,z,an=R[keep],z[keep],an[keep]

    runs=[]
    for k in range(int(5*wet)):zt=r.uniform(75,128);runs.append((r.uniform(0,TAU),zt,zt-r.uniform(24,62),r.uniform(1.15,1.6),r.uniform(0,9)))
    lab=lambda a,z:glue_mask(a,z,None)
    W=lambda a0,z,p:a0+(.9*np.sin(z*.13+p)+.35*np.sin(z*.41+2*p))/RB
    cell={};S=[]
    for q,(a0,z0,z1,rd,p) in enumerate(runs):
        S.append((W(a0,z1,p),z1,rd*1.08,1.35));zc=z1+3
        while zc<z0:S.append((W(a0,zc,p)+r.normal(0,.12)/RB,zc,rd*r.uniform(.16,.36),1.15));zc+=r.uniform(1.6,5.5)
    nr=len(S);S+=[(a,z_,s,1.+.22*sm(s,.7,1.6)) for a,z_,s in zip(an,z,R)];K=[]
    for q,(a,z_,s,e) in enumerate(S):
        rr=float(rout(z_));x,y=a%TAU*rr,z_
        if q>=nr:
            if any(abs(((a-W(a0,z_,p)+math.pi)%TAU-math.pi)*rr)<rd*.95 and z1-1<z_<z0 for a0,z0,z1,rd,p in runs):continue
            u=lab(np.array([a]),np.array([z_]))[0]
            if u>.02 and (s>1.0 or r.random()<.80):continue
            if u<=.02 and -1.75<((a+math.pi/2+math.pi)%TAU-math.pi)*RB/20<1.75 and LZ0-1<z_<LZ1+1:continue
        i,j=int(x//4),int(z_//4)
        if any((x-X)**2+(z_-Y)**2<(1.02*(s+Q))**2 for di in(-1,0,1) for dj in(-1,0,1) for X,Y,Q in cell.get((i+di,j+dj),())):continue
        cell.setdefault((i,j),[]).append((x,z_,s));K.append((a,z_,s,e))
    P,F=_dome();n=len(P);K=np.array(K);M=len(K);a,z_,s,e=K.T;ph=r.uniform(0,TAU,(M,2));T=np.arctan2(P[:,1],P[:,0])[None];irr=1+(.05+.10*sm(s,.3,1.2))[:,None]*np.sin(2*T+ph[:,:1])+.05*np.sin(3*T+ph[:,1:])
    lx=P[None,:,0]*irr*s[:,None];ly=P[None,:,1]*irr*s[:,None];ly=np.where(ly>0,ly*(e[:,None]**1.5),ly);lx=lx*np.where(P[None,:,1]>0,1-.35*(e[:,None]-1)*P[None,:,1]*1.6,1);sag=(e-1)[:,None]*.5*np.clip(-P[None,:,1],-1,1)
    h=P[None,:,2]*s[:,None]*(.50-.10*sm(s,.6,1.6))[:,None]*(1+sag*np.clip(P[None,:,2],0,1));Z=z_[:,None]+ly;aa=a[:,None]+lx/rout(z_)[:,None]

    gi=np.interp(Z.ravel(),zz[body],body);ai=np.unwrap(np.arctan2(grid[body[0],:,1],grid[body[0],:,0]));o=np.argsort(ai%TAU);gk=np.interp(aa.ravel()%TAU,(ai%TAU)[o],np.arange(m),period=TAU).round().astype(int)%m;gr=np.hypot(grid[...,0],grid[...,1])[:,o];i0=np.minimum(gi.astype(int),no-2);f=gi-i0;rad=gr[i0,gk]*(1-f)+gr[i0+1,gk]*f
    on=lab(aa.ravel(),Z.ravel())>.02;rad=np.where(on,rad+.12,rad)
    rad=rad+h.ravel()-.02;co=np.c_[rad*np.cos(aa.ravel()),rad*np.sin(aa.ravel()),Z.ravel()];FF=(F[None]+np.arange(M)[:,None,None]*n);FF=np.where(np.broadcast_to(F[None]<0,FF.shape),-1,FF).reshape(-1,4)
    A=np.arctan2(grid[...,1],grid[...,0]);G=np.zeros(grid.shape[:2])
    for a0,z0,z1,rd,p in runs:
        zg=grid[...,2];d=np.abs((A-W(a0,zg,p)+math.pi)%TAU-math.pi)*RB;G=np.maximum(G,(1-sm(d,rd*.7,rd*1.0))*(zg>z1)*(1-sm(zg,z0,z0+2)))
    return _mesh('六神_水珠',co,FF,[mat]),G,M
def build_bubbles(mat,seed=5):
    r=np.random.default_rng(seed);P,F=_dome();C,A=[],[]
    t=np.linspace(0,math.pi,9);p=np.linspace(0,TAU,12,endpoint=False);S=np.stack([np.sin(t)[:,None]*np.cos(p),np.sin(t)[:,None]*np.sin(p),np.repeat(np.cos(t)[:,None],12,1)],-1).reshape(-1,3);f=_strip(9,12)[:,::-1]
    for k in range(26):
        s=r.uniform(.07,.17) if k<21 else r.uniform(.2,.34);z=r.uniform(14,128);a=r.uniform(0,TAU);q=S*[s,s*.8,s*r.uniform(1.2,3.4)];rr=float(rout(z)-1.15);tl=r.normal(0,.12);q=np.c_[q[:,0]+q[:,2]*tl,q[:,1],q[:,2]]
        co=np.c_[(rr+q[:,1])*math.cos(a)-q[:,0]*math.sin(a),(rr+q[:,1])*math.sin(a)+q[:,0]*math.cos(a),z+q[:,2]];C.append(co);A.append(f+k*len(S))
    for k in range(6):
        s=r.uniform(.12,.4);a,rr=r.uniform(0,TAU),r.uniform(3,14);co=S*[s,s,s*.7]+[rr*math.cos(a),rr*math.sin(a),6.6 if rr<8 else 5.];C.append(co);A.append(f+(26+k)*len(S))
    return _mesh('六神_气泡',np.vstack(C),np.vstack(A),[mat])
def build_surf(mats,cheap):
    m=64 if cheap else 256;d=np.array([0,.12,.28,.5,.8,1.2,1.7,2.4,3.4,5,8,99.] if not cheap else [0,.4,1.2,3,99.]);f=np.array([0,.02,.045,.08,.12,.17,.23,.30,.38,.5,.7,1.]) if not cheap else np.array([0,.06,.2,.4,1.]);n=len(d);a=np.linspace(0,TAU,m,endpoint=False)
    A,D,K=np.tile(a,n),np.repeat(d,m),np.repeat(f,m);co=np.c_[np.cos(A)*(1-K)*20,np.sin(A)*(1-K)*20,K*0+80];co[-m:,:2]*=1e-3;F=_strip(n,m);me=_mesh('六神_液面',co,F,mats);_float(me,'ang',A);_float(me,'dist',D/1000);_float(me,'frac',K);return me

_cache={}
def liushen(at=(0,0,0),rot=(0,0,0),fill=.7,cap='loose',wet=1.0,cheap=False,seed=1,name='六神'):
    """render script"""
    S=bpy.context.scene;C=S.cycles;C.max_bounces=max(C.max_bounces,16);C.transmission_bounces=max(C.transmission_bounces,14);C.glossy_bounces=max(C.glossy_bounces,6);C.transparent_max_bounces=max(C.transparent_max_bounces,12)
    R=bpy.data.objects.new(name,None);S.collection.objects.link(R);R.empty_display_size=.03;R.location=at;R.rotation_euler=rot
    for k,v,a,b in(('fill',fill,0.,1.),('slosh_x',0.,-1.,1.),('slosh_y',0.,-1.,1.),('wet',float(wet),0.,1.)):R[k]=float(v);R.id_properties_ui(k).update(min=a,max=b)
    K=_cache.setdefault('c' if cheap else 'n',{})
    def M(k,f):
        try:K[k].name
        except Exception:K[k]=f()
        return K[k]
    if cheap:me,_=build_glass(True,[M('外',lambda:mat_outer(True))],None);grid=None
    else:me,grid=build_glass(False,[M('外',lambda:mat_outer(False)),M('内',mat_inner)],glue_mask)
    G=_obj('六神_玻璃',me,R);_attach(G,R,gn_mark(R));P_=M('纸',mat_paper);E=M('纸边',lambda:mat_plain('六神_纸边',(.66,.60,.47),.9));_obj('六神_纸标',build_label([P_,E],cheap,None),R)
    if not cheap:
        track=np.zeros(len(me.vertices),np.float32)
        if wet>0:dm,tr,n=build_drops(grid,wet,100+seed,M('珠',lambda:mat_simple('六神_水珠',1.333)));_obj('六神_水珠',dm,R);track[:tr.size]=tr.ravel()
        _float(me,'track',track);G['wet']=float(wet);v=G.driver_add('["wet"]').driver;v.type='AVERAGE';x=v.variables.new();x.targets[0].id=R;x.targets[0].data_path='["wet"]'
        _obj('六神_气泡',build_bubbles(M('泡',lambda:mat_simple('六神_气泡',1/1.52))),R)
    Q=_obj('六神_液面',build_surf([M('液',mat_liquid)],cheap),R);_attach(Q,R,gn_surf(R,G))
    c=_obj('六神_盖',build_cap(cheap,[M('盖',mat_cap),M('垫',lambda:mat_plain('六神_盖垫',(.72,.72,.66),.6))]),R)
    if cap=='on':c.location=(0,0,CAPZ/1000);c.rotation_euler=(0,0,.4)
    elif cap=='loose':
        q=Matrix.Rotation(math.radians(4),4,V((math.cos(1.25),math.sin(1.25),0)))@Matrix.Rotation(1.9,4,'Z');c.matrix_local=Matrix.Translation(V((.35,-.2,CAPZ+4.6))/1000)@q
    else:c.location=(.052,-.012,CAPH/1000);c.rotation_euler=(math.pi,0,.7)
    return R
def part(R,k):
    """render script"""
    return next((o for o in R.children if o.name.startswith('六神_'+k)),None)
def uncap(R):
    """render script"""
    bpy.context.view_layer.update();c=part(R,'盖');m=c.matrix_world.copy();c.parent=None;c.matrix_world=m;return c
make=lambda fill=.7,tilt=0.,**k:liushen(rot=(0,tilt,0),fill=fill,**k)
