"""render script"""
import bpy,math,os
import numpy as np
from mathutils import Vector,Matrix
O=bpy.data.objects
TEX=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'tex','14')
MANHOLE=(1.0,-4.0)
PRE='DR_'

def _list(x):
    if isinstance(x,dict):return [o for v in x.values() for o in _list(v)]
    if isinstance(x,(list,tuple)):return [o for v in x for o in _list(v)]
    return [x] if x else []
def off(objs,h=True):
    for o in _list(objs):
        o.hide_render=h
        for c in o.children:c.hide_render=h
def _coll():
    c=bpy.data.collections.get('补景14')
    if not c:c=bpy.data.collections.new('补景14');bpy.context.scene.collection.children.link(c)
    return c
def _obj(name,data,parent=None,loc=(0,0,0)):
    o=O.new(PRE+name,data);_coll().objects.link(o);o.location=loc
    if parent:o.parent=parent
    return o
def _mesh(name,V,F,mats=(),midx=None,smooth=True,attrs=None):
    """render script"""
    me=bpy.data.meshes.new(PRE+name);V=np.asarray(V,np.float32);F=[np.asarray(f,np.int32) for f in (F if isinstance(F,list) else [F]) if len(f)]
    me.vertices.add(len(V));me.vertices.foreach_set('co',V.ravel())
    if F:
        L=np.concatenate([f.ravel() for f in F]);T=np.concatenate([np.full(len(f),f.shape[1],np.int32) for f in F])
        me.loops.add(len(L));me.loops.foreach_set('vertex_index',L);me.polygons.add(len(T));me.polygons.foreach_set('loop_start',np.concatenate([[0],np.cumsum(T)[:-1]]).astype(np.int32))
        if midx is not None:me.polygons.foreach_set('material_index',np.asarray(midx,np.int32))
    for k,(ty,a) in (attrs or {}).items():
        at=me.attributes.new(k,ty,'POINT');at.data.foreach_set('vector' if ty=='FLOAT_VECTOR' else 'value',np.asarray(a,np.float32).ravel())
    for m in (mats if isinstance(mats,(list,tuple)) else [mats]):me.materials.append(m)
    me.update(calc_edges=True)
    if smooth and F:me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
    return me
def _grid(nx,ny):
    i=np.arange(nx*ny).reshape(ny,nx);return np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4)
def _scatter(tv,tf,P,R,S):
    """render script"""
    S=np.asarray(S,np.float32);S=S[:,None].repeat(3,1) if S.ndim==1 else S
    V=np.einsum('nij,nkj->nki',R,tv[None]*S[:,None,:])+P[:,None,:];n=len(P)
    return V.reshape(-1,3),(tf[None]+np.arange(n)[:,None,None]*len(tv)).reshape(-1,tf.shape[1])
def _rot(r,n,tilt=math.pi):
    """render script"""
    a,b,c=r.uniform(0,2*math.pi,n),r.uniform(0,2*math.pi,n),r.uniform(-tilt,tilt,n);z=np.zeros(n);o=np.ones(n)
    def Rz(t):return np.stack([np.cos(t),-np.sin(t),z,np.sin(t),np.cos(t),z,z,z,o],-1).reshape(-1,3,3)
    Rx=np.stack([o,z,z,z,np.cos(c),-np.sin(c),z,np.sin(c),np.cos(c)],-1).reshape(-1,3,3);return Rz(b)@Rx@Rz(a)
def _ico(sub=1):
    import bmesh
    b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=sub,radius=1);V=np.array([v.co[:] for v in b.verts],np.float32);F=np.array([[v.index for v in f.verts] for f in b.faces],np.int32);b.free();return V,F
def _n2(x,y,s=0):
    """render script"""
    t=0;a=.55
    for o in range(3):
        xi,yi=np.floor(x),np.floor(y);fx,fy=x-xi,y-yi;fx=fx*fx*(3-2*fx);fy=fy*fy*(3-2*fy)
        h=lambda i,j:np.modf(np.abs(np.sin((xi+i)*127.1+(yi+j)*311.7+s*74.7+o*13.3)*43758.5453))[0]
        t=t+a*((h(0,0)*(1-fx)+h(1,0)*fx)*(1-fy)+(h(0,1)*(1-fx)+h(1,1)*fx)*fy);x=x*2.13+5.2;y=y*2.13+1.7;a*=.5
    return t/.96
def _ss(x,a,b):t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
_G={}
def ground(x,y):
    """render script"""
    if 'z' not in _G:
        me=O['街面_近'].data;V=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',V);V=V.reshape(-1,3);z=np.zeros((721,357),np.float32);z[np.rint((V[:,1]+16)/.05).astype(int).clip(0,720),np.rint((V[:,0]+8.9)/.05).astype(int).clip(0,356)]=V[:,2];_G['z']=z
    z=_G['z'];u=np.clip((np.asarray(x,float)+8.9)/.05,0,355.99);v=np.clip((np.asarray(y,float)+16)/.05,0,719.99);i=u.astype(int);j=v.astype(int);a=u-i;b=v-j
    return (z[j,i]*(1-a)+z[j,i+1]*a)*(1-b)+(z[j+1,i]*(1-a)+z[j+1,i+1]*a)*b
def _curve(idb,path,idx,F,V,const=False):
    """render script"""
    if not idb.animation_data:idb.animation_data_create()
    ad=idb.animation_data
    if not ad.action:ad.action=bpy.data.actions.new(PRE+idb.name)
    fc=ad.action.fcurve_ensure_for_datablock(idb,path,index=idx);fc.keyframe_points.clear();fc.keyframe_points.add(len(F))
    fc.keyframe_points.foreach_set('co',np.stack([np.asarray(F,np.float32),np.asarray(V,np.float32)],-1).ravel())
    fc.keyframe_points.foreach_set('interpolation',[0 if const else 1]*len(F));fc.update()
def _fn(v):
    if callable(v):return v
    if isinstance(v,(int,float)):return lambda f:float(v)
    K=sorted(v);return lambda f:float(np.interp(f,[k[0] for k in K],[k[1] for k in K]))
def _clock(speed,frames):
    """render script"""
    sp=_fn(speed);s=np.array([sp(f) for f in range(0,frames+2)],float)/30;return np.arange(0,frames+2),np.concatenate([[0],np.cumsum((s[1:]+s[:-1])/2)])
class _T:
    """render script"""
    def __init__(s,tree):s.t=tree
    def n(s,kind,ins=None,out=0,**props):
        d=s.t.nodes.new(kind)
        for k,v in props.items():setattr(d,k,v)
        for k,v in (ins or {}).items():
            if isinstance(v,bpy.types.NodeSocket):s.t.links.new(v,d.inputs[k])
            else:d.inputs[k].default_value=v
        s.last=d;return d.outputs[out] if len(d.outputs) else None
    def m(s,op,a,b=0.,c=0.):return s.n('ShaderNodeMath',{0:a,1:b,2:c},operation=op)
    def v(s,op,a,b=(0,0,0),c=None,out=0):return s.n('ShaderNodeVectorMath',{0:a,1:b,2:c or (0,0,0)},out,operation=op)
    def r(s,x,a,b,c=0.,d=1.,smooth=True):return s.n('ShaderNodeMapRange',{0:x,1:a,2:b,3:c,4:d},interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR')
    def noise(s,vec,scale,detail=4.,rough=.5,w=None):
        i={'Vector':vec,'Scale':scale,'Detail':detail,'Roughness':rough}
        if w is not None:i['W']=w
        return s.n('ShaderNodeTexNoise',i,noise_dimensions='4D' if w is not None else '3D')
    def mix(s,f,a,b):return s.n('ShaderNodeMix',{0:f,6:a,7:b},2,data_type='RGBA')
    def attr(s,name,out=2):return s.n('ShaderNodeAttribute',None,out,attribute_name=name)
    def pos(s):return s.n('ShaderNodeNewGeometry')
    def obj(s):return s.n('ShaderNodeTexCoord',None,3)
    def tex(s,file,vec,scale=1.,box=True,ext='REPEAT',color=False):
        """render script"""
        v=s.n('ShaderNodeMapping',{0:vec,3:(scale,)*3}) if scale!=1. else vec
        o=s.n('ShaderNodeTexImage',{0:v},projection='BOX' if box else 'FLAT',extension=ext)
        if box:s.last.projection_blend=.25
        im=bpy.data.images.load(os.path.join(TEX,file),check_existing=True);s.last.image=im
        try:im.colorspace_settings.name='sRGB' if color else 'Non-Color'
        except Exception:pass
        return o
    def up(s,a=.35,b=.95):
        s.n('ShaderNodeSeparateXYZ',{0:s.n('ShaderNodeNewGeometry',None,1)});return s.r(s.last.outputs[2],a,b)
    def bump(s,h,strength=.4,dist=.005):return s.n('ShaderNodeBump',{'Height':h,'Strength':strength,'Distance':dist})
    def bsdf(s,**k):return s.n('ShaderNodeBsdfPrincipled',{a.replace('_',' '):v for a,v in k.items()})
    def out(s,sh):s.t.links.new(sh,s.t.nodes.new('ShaderNodeOutputMaterial').inputs[0])
def _mat(name,build):
    m=bpy.data.materials.get(PRE+name)
    if m:return m
    m=bpy.data.materials.new(PRE+name)
    try:m.use_nodes=True
    except Exception:pass
    m.node_tree.nodes.clear();t=_T(m.node_tree);t.out(build(t));return m
def _simple(name,col,rough=.6,**k):return _mat(name,lambda t:t.bsdf(Base_Color=(*col,1),Roughness=rough,**k))

def _m_ice(t):
    p=t.pos();d=t.attr('dep');st=t.v('MULTIPLY',p,(1,.12,1));n1=t.noise(st,9.,6.);n2=t.noise(p,60.,4.);cr=t.n('ShaderNodeTexVoronoi',{'Vector':p,'Scale':7.},feature='DISTANCE_TO_EDGE')
    crack=t.m('MULTIPLY',t.r(cr,0.,.018,1.,0.),t.r(t.noise(p,3.),.5,.62));dirt=t.r(n1,.40,.66)
    col=t.mix(dirt,(.018,.019,.021,1),(.10,.10,.105,1));col=t.mix(t.m('MULTIPLY',crack,.6),col,(.45,.47,.50,1))
    rough=t.r(n1,.38,.68,.05,.38);al=t.m('MULTIPLY',t.r(d,0.,.009),t.r(dirt,0.,1.,.93,.62));b=t.bump(t.m('ADD',t.m('MULTIPLY',n2,.25),n1),.22,.004)
    return t.bsdf(Base_Color=col,Roughness=rough,IOR=1.31,Alpha=al,Normal=b,Coat_Weight=.5,Coat_Roughness=.04)
def _m_slush(t):
    p=t.pos();m=t.attr('m');n=t.noise(p,30.,7.,.62);g=t.noise(p,160.,3.);col=t.mix(t.r(n,.35,.65),(.028,.024,.020,1),(.17,.16,.150,1));col=t.mix(t.m('MULTIPLY',t.r(g,.58,.7),.5),col,(.42,.42,.43,1))
    return t.bsdf(Base_Color=col,Roughness=t.r(n,.35,.62,.10,.55),Alpha=t.r(t.m('ADD',m,t.m('MULTIPLY',t.m('SUBTRACT',n,.5),.9)),.22,.5),Normal=t.bump(n,.7,.012),IOR=1.33)
def _m_crumb(t):
    p=t.pos();n=t.noise(p,45.,5.);r=t.n('ShaderNodeNewGeometry',None,8);col=t.mix(t.r(n,.35,.7),(.62,.65,.69,1),(.16,.15,.145,1));col=t.mix(t.m('MULTIPLY',r,.55),col,(.10,.105,.11,1))
    return t.bsdf(Base_Color=col,Roughness=t.r(n,.3,.7,.15,.6),IOR=1.31,Normal=t.bump(n,.5,.006),Subsurface_Weight=.25,Subsurface_Scale=.02)
def _m_clear(t):
    """render script"""
    p=t.pos();n=t.noise(t.v('MULTIPLY',p,(1,1,.35)),60.,4.);b=t.bump(n,.35,.004);gl=t.n('ShaderNodeBsdfGlossy',{'Color':(1,1,1,1),'Roughness':.06,'Normal':b})
    tr=t.n('ShaderNodeBsdfTransparent',{0:(.86,.90,.93,1)});tl=t.n('ShaderNodeBsdfTranslucent',{'Color':(.80,.86,.92,1),'Normal':b});df=t.n('ShaderNodeBsdfDiffuse',{'Color':(.72,.77,.82,1),'Normal':b})
    body=t.n('ShaderNodeMixShader',{0:t.r(n,.35,.7,.25,.62),1:tr,2:t.n('ShaderNodeMixShader',{0:.45,1:tl,2:df})});return t.n('ShaderNodeMixShader',{0:t.r(t.n('ShaderNodeLayerWeight',{0:.35},1),0.,1.,.10,.75),1:body,2:gl})
def _m_frostwall(t):
    p=t.pos();m=t.attr('m');n=t.noise(p,16.,8.,.7);g=t.noise(p,140.,4.,.7);a=t.r(t.m('ADD',t.m('MULTIPLY',m,.62),t.m('MULTIPLY',n,.62)),.62,.86)
    return t.bsdf(Base_Color=(.74,.78,.84,1),Roughness=.45,Alpha=t.m('MULTIPLY',a,t.r(g,.36,.62,.25,.95)),Normal=t.bump(g,.6,.004))
def _m_receipt_img(file):
    def b(t):
        c=t.tex(file,t.attr('uv',1),box=False,ext='EXTEND',color=True);p=t.obj();cr=t.noise(p,38.,5.);return t.bsdf(Base_Color=t.mix(t.r(cr,.5,.72,0.,.25),c,(.30,.27,.22,1)),Roughness=.5,Normal=t.bump(cr,.35,.002),Subsurface_Weight=.12,Subsurface_Scale=.002)
    return b
def _m_receipt(t):
    u=t.attr('uv',1);s=t.n('ShaderNodeSeparateXYZ',{0:u});x,y=s,t.last.outputs[1];row=t.m('FRACT',t.m('MULTIPLY',y,26.));cell=t.n('ShaderNodeCombineXYZ',{0:t.m('FLOOR',t.m('MULTIPLY',x,30.)),1:t.m('FLOOR',t.m('MULTIPLY',y,26.)),2:3.})
    w=t.n('ShaderNodeTexWhiteNoise',{0:cell});ink=t.m('MULTIPLY',t.m('MULTIPLY',t.m('GREATER_THAN',w,.42),t.m('GREATER_THAN',row,.45)),t.m('MULTIPLY',t.m('GREATER_THAN',x,.12),t.m('LESS_THAN',x,.86)))
    st=t.r(t.noise(t.pos(),40.),.5,.7);col=t.mix(t.m('MULTIPLY',ink,.62),t.mix(st,(.74,.73,.70,1),(.42,.40,.36,1)),(.10,.10,.13,1));return t.bsdf(Base_Color=col,Roughness=.7)
def _m_cup(t):
    p=t.obj();c=t.tex('cup_wrap.jpg',t.attr('uv',1),box=False,color=True);n=t.noise(p,55.,6.);col=t.mix(t.r(n,.55,.8,0.,.35),c,(.26,.19,.12,1));return t.bsdf(Base_Color=col,Roughness=t.r(n,.3,.7,.38,.55),Normal=t.bump(t.noise(p,900.,2.),.10,.0004),Subsurface_Weight=.1,Subsurface_Scale=.002)
def _m_puff(t):
    g=t.pos();no=t.last.outputs[1];inc=t.last.outputs[4];back=t.last.outputs[6];fac=t.m('ABSOLUTE',t.v('DOT_PRODUCT',no,inc,out=1));oi=t.n('ShaderNodeObjectInfo',None,1);rnd=t.last.outputs[5];oc=t.n('ShaderNodeTexCoord',None,3)
    w=t.m('MULTIPLY',rnd,40.);n=t.noise(oc,1.7,5.,.58,w);n2=t.noise(oc,4.5,3.,.5,w);d=t.m('MULTIPLY',t.r(n,.36,.68,.0,1.),t.r(n2,.2,.7,.45,1.));dens=t.m('MULTIPLY',t.m('MULTIPLY',t.m('POWER',fac,1.7),d),oi)
    al=t.m('SUBTRACT',1.,t.m('EXPONENT',t.m('MULTIPLY',dens,-1.)));al=t.m('MULTIPLY',al,t.m('SUBTRACT',1.,back));b=t.bump(n,.5,.05)
    sh=t.n('ShaderNodeMixShader',{0:.5,1:t.n('ShaderNodeBsdfDiffuse',{'Color':(.86,.88,.91,1),'Normal':b}),2:t.n('ShaderNodeBsdfTranslucent',{'Color':(.86,.88,.91,1),'Normal':b})});return t.n('ShaderNodeMixShader',{0:al,1:t.n('ShaderNodeBsdfTransparent'),2:sh})
def _m_flake(t):
    a=t.n('ShaderNodeBsdfDiffuse',{'Color':(.92,.94,.97,1)});b=t.n('ShaderNodeBsdfTranslucent',{'Color':(.92,.94,.97,1)});return t.n('ShaderNodeMixShader',{0:.45,1:a,2:b})

def _icicle(rings=7,sides=7):
    t=np.linspace(0,1,rings);a=np.arange(sides)*2*math.pi/sides;V=[]
    for k in t:
        r=(1-k)**.75*(1+.10*math.sin(k*23)) if k<1 else .02;V.append(np.stack([np.cos(a)*r+.25*k*k,np.sin(a)*r,np.full(sides,-k)],-1))
    F=[(i*sides+j,(i+1)*sides+j,(i+1)*sides+(j+1)%sides,i*sides+(j+1)%sides) for i in range(rings-1) for j in range(sides)];return np.concatenate(V).astype(np.float32),np.array(F)
def _icicles(name,P,L,r,parent=None,inv=None):
    P=np.asarray(P,float);n=len(P);L=np.asarray(L,float);tv,tf=_icicle();S=np.stack([.0035+L*.045]*2+[L],-1)
    V,F=_scatter(tv,tf,P,_rot(r,n,.05),S)
    if parent:M=np.array(parent.matrix_world.inverted());V=V@M[:3,:3].T+M[:3,3]
    return _obj(name,_mesh(name,V,F,_mat('冰溜',_m_clear)),parent)
def _runs(r,a,b,step,lmax):
    """render script"""
    n=max(2,int(abs(b-a)/step));s=np.linspace(a,b,n)+r.uniform(-.4,.4,n)*step;k=_n2(s*2.3,s*0+3.3,int(r.integers(99)));L=lmax*np.clip((k-.38)*2.6,0,1)**1.6*r.uniform(.35,1.,n);q=L>.012;return s[q],L[q]
def street(level=1,frames=None,seed=14,steam=True,ground_=False):
    bpy.context.view_layer.update();r=np.random.default_rng(seed);D={};frames=frames or bpy.context.scene.frame_end
    if ground_:_ground_bits(D,r,level)
    mx,my=MANHOLE;gz=float(np.percentile(ground(mx+np.linspace(-.3,.3,13)[None],my+np.linspace(-.3,.3,13)[:,None]),80))+.004
    if steam:D['steam']=[breath((mx,my,gz+.01),frames,dir=(.1,-.05,1),size=.17,length=1.5,life=105,n=10,density=.55,wind=(.22,-.12),seed=seed)]

    P=[];L=[]
    for sx,y0,y1,zz in ((-1,.25,4.95,(4.14,7.14,10.14)),(-1,-11.75,-7.05,(4.14,7.14)),(1,-1.85,2.85,(4.14,7.14,10.14)),(-1,10.95,15.65,(4.14,7.14))):
        for z in zz:
            for xx,lm in ((7.52,.42),(7.9,.22),(8.3,.26)):
                y,l=_runs(r,y0,y1,.045/level,lm);P.append(np.stack([np.full(len(y),sx*xx)+r.normal(0,.008,len(y)),y,np.full(len(y),z+.012)],-1));L.append(l)
    D['icicles']=[_icicles('冰溜子',np.concatenate(P),np.concatenate(L),r)]

    D['car_icicles']=[]
    for name,par in (('车_SUV_-1',None),('车_掀背_5',None),('车_轿车C_10',None),('车_丰田_整','丰田_根')):
        if name in O:
            o=_car_ice(O[name],O[par] if par else None,r,level)
            if o:D['car_icicles'].append(o)

    D['bags']=[];src=O.get('垃圾袋.016') or O.get('垃圾袋')
    if src:
        for i,(x,y,dz,a,s) in enumerate(((4.72,1.35,-.30,.5,1.),(4.80,6.3,-.26,2.1,.9),(-4.82,2.05,-.24,3.6,.95),(4.70,-4.2,-.28,4.4,1.),(-4.85,7.1,-.30,1.2,.85))):
            o=_obj(f'露角垃圾袋{i}',src.data);z0=min(v[2] for v in src.bound_box);cx=sum(v[0] for v in src.bound_box)/8;cy=sum(v[1] for v in src.bound_box)/8;o.scale=(s,)*3;o.rotation_euler=(.35*math.sin(i*2.1),.3*math.cos(i*1.7),a);o.location=Vector((x,y,float(ground(x,y))+dz))-(o.rotation_euler.to_matrix()@Vector((cx*s,cy*s,z0*s)));D['bags'].append(o)

    V=[];F=[];M=[];o=0
    for sx,a,b in ((-1,-8,-4.7),(-1,-2.1,11.9),(1,-8,-1.1),(1,2.0,14)):
        Y,H=np.meshgrid(np.arange(a,b,.10),np.linspace(0,1,9));top=.32+.35*_n2(Y*.9,Y*0,int(a*3)%17);m=(1-H)**.8*np.clip(np.minimum(Y-a,b-Y)*3,0,1);V.append(np.stack([np.full(Y.shape,sx*8.592),Y,.15+H*top],-1).reshape(-1,3));F.append(_grid(Y.shape[1],9)+o);M.append(m.ravel());o+=m.size
    D['frost']=[_obj('墙根霜',_mesh('墙根霜',np.concatenate(V),np.concatenate(F),_mat('墙霜',_m_frostwall),attrs={'m':('FLOAT',np.concatenate(M))}))]
    return D
def _ground_bits(D,r,level):

    D['ice']=[]
    for k,(x0,x1) in enumerate(((-1.25,.15),(.45,1.65))):
        X,Y=np.meshgrid(np.arange(x0,x1,.028),np.arange(-8,14.01,.045));g=ground(X,Y);lv=np.percentile(g,22,axis=1);ker=np.exp(-np.linspace(-2.5,2.5,41)**2);ker/=ker.sum();lv=np.convolve(np.pad(lv,20,'edge'),ker,'valid')
        Z=lv[:,None]+.012+.012*(_n2(X*.8,Y*.5,5+k)-.5);Z=np.minimum(Z,g+.017);dep=Z-g;f=_grid(X.shape[1],X.shape[0]);f=f[(dep.ravel()[f]>-.004).any(1)]
        D['ice'].append(_obj(f'冰面{k}',_mesh(f'冰面{k}',np.stack([X,Y,Z],-1).reshape(-1,3),f,_mat('冰面',_m_ice),attrs={'dep':('FLOAT',dep)})))

    V=[];F=[];M=[];o=0;spots=[(1.75,-.9,.5),(1.35,5.2,.42),(-1.75,3.2,.45),(4.35,3.4,.40),(4.45,-1.2,.5),(-2.05,-1.7,.5),(1.0,-4.0,.75),(.1,7.4,.5),(2.1,7.6,.55),(4.4,8.6,.6),(-1.9,8.9,.5),(2.2,-5.4,.6),(-.4,-6.6,.7),(4.6,11.2,.55),(1.7,11.8,.5)]
    for i,(x,y,R) in enumerate(spots):
        q=np.arange(-R,R+.001,.026);X,Y=np.meshgrid(q,q*1.5);rr=np.hypot(X,Y/1.5)/R;m=np.clip(1-rr,0,1)*1.25*(.55+.8*_n2(X*4+i*7,Y*3,i));X=X+x;Y=Y+y;lum=_n2(X*16,Y*16,3+i);h=.017*_ss(m,.1,.6)*(.25+1.1*_ss(lum,.3,.8));f=_grid(len(q),len(q));m=m.ravel();f=f[(m[f]>.02).any(1)]
        V.append(np.stack([X,Y,ground(X,Y)+.0015+np.minimum(h,.018)],-1).reshape(-1,3));F.append(f+o);M.append(m);o+=len(m)
    D['slush']=[_obj('雪泥',_mesh('雪泥',np.concatenate(V),np.concatenate(F),_mat('雪泥',_m_slush),attrs={'m':('FLOAT',np.concatenate(M))}))]

    tv,tf=_ico(1);tv=tv*r.uniform(.62,1.12,(len(tv),1));n=int(1500*level);side=r.random(n)<.6;x=np.where(side,4.42+r.normal(0,.13,n),-4.5+r.normal(0,.10,n));y=r.uniform(-8,14,n);y=np.where(r.random(n)<.6,np.round(y/1.7)*1.7+r.normal(0,.28,n),y);s=.006+.030*r.random(n)**3.2
    n2=int(700*level);x2=np.where(r.random(n2)<.5,2.45+r.normal(0,.10,n2),-2.1+r.normal(0,.10,n2));y2=r.uniform(-8,14,n2);s2=.004+.012*r.random(n2)**2.5;x=np.concatenate([x,x2]);y=np.concatenate([y,y2]);s=np.concatenate([s,s2]);S=s[:,None]*r.uniform(.55,1.2,(len(s),3))
    v,f=_scatter(tv.astype(np.float32),tf,np.stack([x,y,ground(x,y)+s*.25],-1),_rot(r,len(x)),S);D['crumbs']=[_obj('碎冰',_mesh('碎冰',v,f,_mat('碎冰',_m_crumb),smooth=False))]

    tv=np.array([(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)],np.float32);tf=np.array([(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)]);n=int(7000*level)
    c=np.stack([r.uniform(-1.8,2.6,46),r.uniform(-7,13,46)],-1);k=r.integers(0,46,n);p=c[k]+r.normal(0,1,(n,2))*np.array([.22,.45])*r.uniform(.4,1.4,(n,1));s=r.uniform(.0011,.0030,n)
    v,f=_scatter(tv,tf,np.stack([p[:,0],p[:,1],ground(p[:,0],p[:,1])+s*.6+.001],-1),_rot(r,n),s);D['salt']=[_obj('融雪盐',_mesh('融雪盐',v,f,_simple('盐',(.80,.82,.84),.25,IOR=1.54,Subsurface_Weight=.3,Subsurface_Scale=.003),smooth=False))]

    mx,my=MANHOLE;gz=float(np.percentile(ground(mx+np.linspace(-.3,.3,13)[None],my+np.linspace(-.3,.3,13)[:,None]),80))+.004;D['manhole']=[_obj('井盖',_manhole(),loc=(mx,my,gz))]

    D['litter']=_litter(r,level)
def _manhole():
    nr=[0,.262,.268,.280,.286,.318,.326,.33];z=[.004,.004,.010,.010,.000,.000,.006,-.05];N=48;V=[(0,0,z[0])]+[(R*math.cos(2*math.pi*i/N),R*math.sin(2*math.pi*i/N),h) for R,h in zip(nr[1:],z[1:]) for i in range(N)]
    F3=[(0,1+i,1+(i+1)%N) for i in range(N)];F4=[(1+k*N+i,1+(k+1)*N+i,1+(k+1)*N+(i+1)%N,1+k*N+(i+1)%N) for k in range(len(nr)-2) for i in range(N)];V=[np.array(V,np.float32)];F4=[np.array(F4)];o=len(V[0])
    q=np.arange(-.23,.231,.046);X,Y=np.meshgrid(q,q);k=np.hypot(X,Y).ravel()<.243;P=np.stack([X.ravel()[k],Y.ravel()[k],np.full(k.sum(),.004)],-1)
    b=np.array([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0),(-.8,-.8,1),(.8,-.8,1),(.8,.8,1),(-.8,.8,1)],np.float32);bf=np.array([(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)]);v,f=_scatter(b,bf,P,np.repeat(np.eye(3)[None],len(P),0),np.tile([.0155,.0155,.006],(len(P),1)));V.append(v);F4.append(f+o)
    def m(t):
        p=t.pos();n=t.noise(p,22.,6.);z=t.n('ShaderNodeSeparateXYZ',{0:t.n('ShaderNodeTexCoord',None,3)});h=t.last.outputs[2];wet=t.r(h,.004,.010);col=t.mix(t.r(n,.4,.65),(.030,.026,.024,1),(.09,.055,.035,1));return t.bsdf(Base_Color=col,Metallic=t.r(wet,0.,1.,.3,.85),Roughness=t.r(n,.35,.65,.14,.42),Normal=t.bump(n,.3,.003))
    return _mesh('井盖',np.concatenate(V),[np.array(F3),np.concatenate(F4)],_mat('铸铁湿',m),smooth=False)
def _cupmesh(name,h=.095,r0=.029,r1=.041,flat=False,seed=0):
    N=36;Kz=[0,.004,.03,.1,.2,.35,.5,.65,.8,.92,.97,1.];V=[];U=[]
    prof=[(r0+(r1-r0)*k,h*k) for k in Kz]+[(r1+.0022,h-.0005),(r1+.0026,h+.0016),(r1+.0008,h+.0026),(r1-.0012,h+.001)]+[(r0+(r1-r0)*k-.0012,h*k) for k in (.9,.6,.3,.06)]
    for R,z in prof:
        for i in range(N):a=2*math.pi*i/N;V.append((R*math.cos(a),R*math.sin(a),z));U.append((i/N,z/h,0))
    F=[(k*N+i,k*N+(i+1)%N,(k+1)*N+(i+1)%N,(k+1)*N+i) for k in range(len(prof)-1) for i in range(N)];e=len(prof)-1;V+=[(0,0,prof[-1][1]),(0,0,.001)];U+=[(0,0,0)]*2;F3=[(e*N+i,e*N+(i+1)%N,len(V)-2) for i in range(N)]+[(i,(i+1)%N,len(V)-1) for i in range(N)]
    V=np.array(V,np.float32)
    if flat:
        x,y,z=V[:,2]-h/2,V[:,0],V[:,1];rr=np.abs(y)/r1;w=_n2(x*60+seed*9,y*60,seed);thick=.0035+.0045*_ss(1-rr,0,1)*(.4+w);V=np.stack([x+.006*np.sin(y*70+seed),y*1.42,np.sign(z)*np.minimum(np.abs(z),1)*0+np.clip(z/r1,-1,1)*thick+.008+.004*np.sin(x*55+seed*2)],-1)
    return _mesh(name,V,[np.array(F),np.array(F3)],_mat('纸杯',_m_cup),attrs={'uv':('FLOAT_VECTOR',U)})
def _receipt(name,seed,L=.13,W=.057):
    X,Y=np.meshgrid(np.linspace(0,1,9),np.linspace(0,1,34));c=_n2(X*2+seed*5,Y*5,seed);z=.0015+.007*np.clip(np.abs(Y-.5)*2-.45,0,1)**1.5*(1+seed%2)+.006*(c-.4)*np.sin(Y*9+X*2+seed);z=np.maximum(z,.0008);V=np.stack([(X-.5)*W,(Y-.5)*L+.004*np.sin(X*3),z],-1).reshape(-1,3)
    return _mesh(name,V,_grid(9,34),_mat('小票',_m_receipt),attrs={'uv':('FLOAT_VECTOR',np.stack([X,1-Y,X*0],-1))})
def _litter(r,level):
    R=[];cups=[_cupmesh(f'压扁纸杯{i}',flat=True,seed=i+1) for i in range(3)];rec=[_receipt(f'小票{i}',i,.10+.03*i) for i in range(3)]
    A=[(0,1.92,.35),(1,-1.75,4.6),(2,4.35,5.1),(0,2.35,-3.2),(1,.55,9.6),(2,-2.0,-5.2),(0,4.5,-6.),(1,2.2,12.2)];B=[(0,1.62,1.15),(1,1.95,4.15),(2,-1.55,1.1),(0,4.3,2.2),(1,.2,-2.6),(2,1.4,8.3),(0,-1.8,6.8),(1,2.3,-1.9),(2,4.4,9.7)]
    for L,G,nm in ((A,cups,'杯'),(B,rec,'票')):
        for i,(k,x,y) in enumerate(L[:max(2,int(len(L)*min(level,1)))]):
            e=.04;gx=float(ground(x+e,y)-ground(x-e,y))/(2*e);gy=float(ground(x,y+e)-ground(x,y-e))/(2*e);q=Vector((-gx,-gy,1)).to_track_quat('Z','Y').to_matrix().to_4x4();o=_obj(f'{nm}{i}',G[k]);o.matrix_world=Matrix.Translation((x,y,float(ground(x,y))+.001))@q@Matrix.Rotation(r.uniform(0,6.28),4,'Z');R.append(o)
    return R
def _car_ice(car,parent,r,level):
    me=car.data;W=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',W);M=np.array((parent.matrix_world@car.matrix_parent_inverse@car.matrix_basis) if parent else car.matrix_world);W=W.reshape(-1,3)@M[:3,:3].T+M[:3,3];lo,hi=W.min(0),W.max(0);P=[];L=[]
    b=np.floor((W[:,1]-lo[1])/.05).astype(int)
    for sd in (1,-1):
        x=W[:,0]*sd;body=W[:,2]>.17
        for i in range(2,b.max()-1):
            q=(np.abs(b-i)<=1);z=W[q,2]
            if not len(z) or z.min()<.14:continue
            xx=x[q];e=xx.max()-.10;c=(xx>e);zz=z[c].min()
            if zz>.5:continue
            j=np.where(c)[0][z[c].argmin()];P.append((xx[j]*sd,W[q][j,1]+r.uniform(-.02,.02),zz+.004));L.append(0)
    if not P:return
    P=np.array(P);k=_n2(P[:,1]*2.1,P[:,0],7);n=len(P);l=.15*np.clip((k-.36)*2.4,0,1)**1.4*r.uniform(.35,1.,n);l=np.minimum(l,np.maximum(P[:,2]-ground(P[:,0],P[:,1])-.03,.01));X=[P];LL=[l]
    P2=P+np.array([0,.022,0]);X.append(P2);LL.append(l*r.uniform(.2,.75,n));P=np.concatenate(X);l=np.concatenate(LL);q=l>.012
    return _icicles('车冰溜_'+car.name,P[q],l[q],r,parent)

def falling_snow(frames,box,n=500,speed=lambda f:1.0,seed=1,size=.007,wind=(.25,-.15),avoid=None):
    r=np.random.default_rng(seed);a=np.array(box[0],float);b=np.array(box[1],float);a,b=np.minimum(a,b),np.maximum(a,b)

    K=6;vs=[]
    for q in range(8):
        tv=[];tf=[]
        for d in range(3):
            c=r.normal(0,.35,3)*(d>0);R=_rot(r,1)[0];o=len(tv);rad=r.uniform(.45,1.,K*2)*np.where(np.arange(K*2)%2,.55,1.);an=np.arange(K*2)*math.pi/K+r.uniform(-.15,.15,K*2);tv.append(c);tv+=[c+R@np.array([math.cos(t)*w,math.sin(t)*w,r.uniform(-.15,.15)]) for t,w in zip(an,rad)];tf+=[(o,o+1+i,o+1+(i+1)%(K*2)) for i in range(K*2)]
        vs.append((np.array(tv,np.float32),np.array(tf)))
    k=len(vs[0][0]);kind=r.integers(0,8,n);TV=np.stack([v for v,_ in vs]);s=size*np.exp(r.normal(0,.35,n)).clip(.45,2.2);off_=(TV[kind]*s[:,None,None]).reshape(-1,3);F=(vs[0][1][None]+np.arange(n)[:,None,None]*k).reshape(-1,3)
    rep=lambda x:np.repeat(np.asarray(x,np.float32),k,0);vel=np.stack([wind[0]+r.normal(0,.10,n),wind[1]+r.normal(0,.10,n),-(.75+.45*r.random(n))*(s/size)**.3],-1);ax=r.normal(0,1,(n,3));ax/=np.linalg.norm(ax,axis=1)[:,None]
    me=_mesh('大雪片',off_,F,_mat('雪片',_m_flake),attrs={'c':('FLOAT_VECTOR',rep(r.uniform(a,b,(n,3)))),'v':('FLOAT_VECTOR',rep(vel)),'ax':('FLOAT_VECTOR',rep(ax)),'w':('FLOAT',rep(r.uniform(1.2,4.5,n))),'ph':('FLOAT',rep(r.uniform(0,6.28,n)))})
    ob=_obj(f'大雪片_{seed}',me);ng=bpy.data.node_groups.new(PRE+'飘',"GeometryNodeTree");ng.interface.new_socket('G',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket('G',in_out='OUTPUT',socket_type='NodeSocketGeometry');t=_T(ng)
    at=lambda nm,ty='FLOAT_VECTOR':t.n('GeometryNodeInputNamedAttribute',{'Name':nm},data_type=ty);gi=t.n('NodeGroupInput');T=t.n('ShaderNodeValue');tn=t.last;w=at('w','FLOAT');ph=at('ph','FLOAT')
    sc=t.v('SCALE',at('v'));ng.links.new(T,sc.node.inputs['Scale']);p=t.v('ADD',at('c'),sc)
    wt=t.m('ADD',t.m('MULTIPLY',T,t.m('MULTIPLY',w,.55)),ph);sw=t.n('ShaderNodeCombineXYZ',{0:t.m('MULTIPLY',t.m('SINE',wt),.055),1:t.m('MULTIPLY',t.m('COSINE',t.m('MULTIPLY',wt,.83)),.055),2:t.m('MULTIPLY',t.m('SINE',t.m('MULTIPLY',wt,2.)),.012)});p=t.v('WRAP',t.v('ADD',p,sw),tuple(b),tuple(a))
    mid=(a+b)/2;half=(b-a)/2;e=t.v('SUBTRACT',tuple(half),t.v('ABSOLUTE',t.v('SUBTRACT',p,tuple(mid))));s1=t.n('ShaderNodeSeparateXYZ',{0:e});ed=t.m('MINIMUM',s1,t.m('MINIMUM',s1.node.outputs[1],s1.node.outputs[2]));fade=t.r(ed,.015,.10)
    if avoid=='hearse':avoid=[((-1.05,.95,.25),(.65,5.8,1.98))]
    for lo,hi in (avoid or []):
        lo,hi=np.array(lo,float),np.array(hi,float);q=t.v('SUBTRACT',t.v('ABSOLUTE',t.v('SUBTRACT',p,tuple((lo+hi)/2))),tuple((hi-lo)/2));z=t.n('ShaderNodeSeparateXYZ',{0:q}).node;fade=t.m('MULTIPLY',fade,t.r(t.m('MAXIMUM',z.outputs[0],t.m('MAXIMUM',z.outputs[1],z.outputs[2])),0.,.05))
    ro=t.n('ShaderNodeVectorRotate',{'Vector':t.n('GeometryNodeInputPosition'),'Axis':at('ax'),'Angle':t.m('ADD',t.m('MULTIPLY',T,w),ph)},rotation_type='AXIS_ANGLE');rs=t.v('SCALE',ro);ng.links.new(fade,rs.node.inputs['Scale'])
    g=t.n('GeometryNodeSetPosition',{'Geometry':gi,'Position':t.v('ADD',p,rs)});go=ng.nodes.new('NodeGroupOutput');ng.links.new(g,go.inputs[0]);m=ob.modifiers.new('飘','NODES');m.node_group=ng
    Fr,Tm=_clock(speed,frames);_curve(ng,f'nodes["{tn.name}"].outputs[0].default_value',0,Fr,Tm+20.);return ob

def _puffs():
    R=[]
    for i in range(4):
        n=PRE+f'汽团{i}'
        if n not in bpy.data.meshes:
            V,F=_ico(4);r=np.random.default_rng(50+i);d=0
            for k in range(14):
                c=r.normal(0,1,3);c/=np.linalg.norm(c);d=d+r.uniform(.10,.30)*np.exp(-((V-c)**2).sum(1)/r.uniform(.08,.4))
            _mesh(f'汽团{i}',V*(.72+d)[:,None],F,_mat('白汽',_m_puff))
        R.append(bpy.data.meshes[n])
    return R
def breath(loc,frames,dir=(0,0,1),start=1,speed=lambda f:1.0,level=lambda f:1.0,size=.16,length=1.3,life=60,n=9,density=1.,wind=(.12,-.1),parent=None,seed=1):
    c=bpy.context.scene.cycles;c.transparent_max_bounces=max(c.transparent_max_bounces,32)
    r=np.random.default_rng(seed*7+1);root=_obj(f'白汽_{seed}',None,parent,loc);root.empty_display_size=.05;M=_puffs();d=np.array(dir,float);d/=np.linalg.norm(d);lv=_fn(level)
    Fr,T=_clock(speed,frames);T=T*30-T[min(start,len(T)-1)]*30+life*1.0;L=np.array([max(0.,lv(int(f))) for f in Fr]);up=np.array([0,0,1.])
    for i in range(n):
        o=_obj(f'汽{seed}_{i}',M[i%4],root);o.color=(0,1,1,1);u=T/life-i/n;k=np.floor(u);a=u-k;h=lambda q,s:np.modf(np.abs(np.sin(k*12.9898+i*78.233+q*37.7+seed*3.1)*43758.5453))[0]*2*s-s
        bt=np.interp((k+i/n)*life,T,Fr) if T[-1]>T[0] else np.full(len(T),start);born=np.interp(bt,Fr,L);alive=((k+i/n)*life>=(life-.01 if start>1 else 0))
        e=1-(1-a)**1.8;P=d[None]*(e*length)[:,None]+up*(.35*length*a**1.6)[:,None]*(1-abs(d[2]))+np.array([wind[0],wind[1],0])*(a**1.5*length)[:,None]+np.stack([h(1,1),h(2,1),h(3,.6)],-1)*(size*.75*a**.6)[:,None]
        sz=size*(.55+2.1*a**.75)*(1+h(4,.25));den=density*born*2.6*_ss(a,0,.10)*(1-_ss(a,.35,1.))**1.2*alive;q=np.unique(np.concatenate([np.arange(0,len(Fr),2),np.where(np.diff(k)!=0)[0],np.where(np.diff(k)!=0)[0]+1,[len(Fr)-1]]))
        if (np.abs(np.diff(T))<.2).any():q=np.arange(len(Fr))
        for j in range(3):_curve(o,'location',j,Fr[q],P[q,j]);_curve(o,'scale',j,Fr[q],sz[q]*(1.,1.12,.9)[j]);_curve(o,'rotation_euler',j,Fr[q],(h(5+j,3.1)+a*h(8+j,1.5))[q])
        _curve(o,'color',0,Fr[q],den[q]);o.visible_shadow=False
    return root

def _hull(P):
    P=P[np.lexsort((P[:,1],P[:,0]))];H=[]
    for S in (P,P[::-1]):
        b=[]
        for p in S:
            while len(b)>1 and (b[-1][0]-b[-2][0])*(p[1]-b[-2][1])-(b[-1][1]-b[-2][1])*(p[0]-b[-2][0])<=0:b.pop()
            b.append(p)
        H+=b[:-1]
    return np.array(H)
def _strokes(x,y,a,c,L,t0,vel,wt,maps,ppm):
    """render script"""
    T,G=maps;h,w=T.shape;x,y,a,c,L,t0=[np.asarray(q,np.float32) for q in (x,y,a,c,L,t0)];m=(L*ppm).astype(int)+1;E=np.cumsum(m);cut=[0]+[int(np.searchsorted(E,q)) for q in range(2000000,int(E[-1]),2000000)]+[len(x)]
    for i,j in zip(cut[:-1],cut[1:]):
        if j<=i:continue
        k=np.repeat(np.arange(i,j),m[i:j]);s=((np.arange(len(k))-np.repeat(np.cumsum(m[i:j])-m[i:j],m[i:j]))/ppm).astype(np.float32);A=a[k]+c[k]*s*.5;xi=((x[k]+s*np.cos(A))*ppm).astype(np.int32);yi=((y[k]+s*np.sin(A))*ppm).astype(np.int32);q=(xi>=0)&(yi>=0)&(xi<w)&(yi<h);id=(yi*w+xi)[q]
        np.minimum.at(T.ravel(),id,(t0[k]+s/vel)[q].astype(np.float32));np.maximum.at(G.ravel(),id,(wt*(1-.75*s/np.maximum(L[k],1e-6)))[q].astype(np.float32))
def _ferns(hull,w,h,ppm,seed,reach):
    r=np.random.default_rng(seed);T=np.full((h,w),9.,np.float32);G=np.zeros((h,w),np.float32);e=np.roll(hull,-1,0)-hull;le=np.hypot(*e.T);n=int(le.sum()/.016);s=np.sort(r.uniform(0,le.sum(),n));cu=np.concatenate([[0],np.cumsum(le)]);k=np.clip(np.searchsorted(cu,s)-1,0,len(le)-1);u=(s-cu[k])/le[k];P=hull[k]+e[k]*u[:,None];nr=np.stack([-e[k,1],e[k,0]],-1)/le[k,None]
    a=np.arctan2(nr[:,1],nr[:,0])+r.normal(0,.55,n);L=reach*np.clip(np.exp(r.normal(-.75,.5,n)),.12,1.);c=r.normal(0,3.2,n);t0=r.uniform(0,.12,n);v=reach/.88;_strokes(P[:,0],P[:,1],a,c,L,t0,v,1.,(T,G),ppm)
    def branch(x,y,a,c,L,t0,gap,ratio,ang,wt):
        m=(L/gap).astype(int).clip(1);i=np.repeat(np.arange(len(L)),m*2);j=np.arange(len(i))-np.repeat(np.cumsum(m*2)-m*2,m*2);sd=np.where(j%2,1,-1);j=j//2;s=(j+.6+r.uniform(-.25,.25,len(j)))*gap;A=a[i]+c[i]*s*.5;X=x[i]+s*np.cos(A);Y=y[i]+s*np.sin(A);l=ratio*(L[i]-s).clip(0)*r.uniform(.45,1.1,len(j))+gap*.6;b=(a[i]+c[i]*s+sd*(ang+r.normal(0,.08,len(j))),-sd*r.uniform(1,9,len(j)),l,t0[i]+s/v)
        _strokes(X,Y,b[0],b[1],l,b[3],v,wt,(T,G),ppm);return X,Y,*b
    b=branch(P[:,0],P[:,1],a,c,L,t0,.0042,.42,.95,.8);q=b[4]>.004;branch(*[z[q] for z in b],.0021,.34,.9,.55)
    B=G.copy()
    for _ in range(1):
        p=np.pad(B,1);B=np.maximum(B,.5*np.maximum(np.maximum(p[:-2,1:-1],p[2:,1:-1]),np.maximum(p[1:-1,:-2],p[1:-1,2:])));p=np.pad(T,1,constant_values=9.);T=np.minimum(T,np.minimum(np.minimum(p[:-2,1:-1],p[2:,1:-1]),np.minimum(p[1:-1,:-2],p[1:-1,2:]))+.004)

    st=8;gx,gy=np.meshgrid((np.arange(0,w+st,st))/ppm,(np.arange(0,h+st,st))/ppm);D=np.full(gx.shape,9.)
    for i in range(len(hull)):
        if le[i]>1e-5:D=np.minimum(D,np.abs((gx-hull[i,0])*-e[i,1]+(gy-hull[i,1])*e[i,0])/le[i])
    yy,xx=np.mgrid[0:h,0:w];fx,fy=(xx%st)/st,(yy%st)/st;i,j=xx//st,yy//st;D=(D[j,i]*(1-fx)+D[j,i+1]*fx)*(1-fy)+(D[j+1,i]*(1-fx)+D[j+1,i+1]*fx)*fy
    return np.minimum(T,1.),B,np.minimum(D/reach,1.).astype(np.float32)
def _image(name,R,G,B):
    h,w=R.shape;im=bpy.data.images.new(PRE+name,w,h,alpha=False,float_buffer=True);im.colorspace_settings.name='Non-Color';a=np.ones((h,w,4),np.float32);a[:,:,0]=R;a[:,:,1]=G;a[:,:,2]=B;im.pixels.foreach_set(a.ravel());im.update();return im
def frost(target,amount=.5,frames=None,seed=1,reach=.22,off=.0008,dens=1.):
    if isinstance(target,str):target=O[target]
    if isinstance(target,bpy.types.Object):me=target.data.copy();me.materials.clear();par=target
    else:
        c=[Vector(p) for p in target];g=np.linspace(0,1,9);X,Y=np.meshgrid(g,g);C=np.array([p[:] for p in c],float);V=(C[0]*((1-X)*(1-Y))[...,None]+C[1]*(X*(1-Y))[...,None]+C[2]*(X*Y)[...,None]+C[3]*((1-X)*Y)[...,None]).reshape(-1,3);me=_mesh('霜面',V,_grid(9,9));par=None
    me.name=PRE+'霜';n=len(me.vertices);V=np.empty(n*3,np.float32);me.vertices.foreach_get('co',V);V=V.reshape(-1,3);N=np.empty(n*3,np.float32);me.vertices.foreach_get('normal',N);me.vertices.foreach_set('co',(V+N.reshape(-1,3)*off).ravel())
    c=V.mean(0);_,_,ax=np.linalg.svd(V-c,full_matrices=False);uv=(V-c)@ax[:2].T;lo=uv.min(0)-.002;uv=uv-lo;size=uv.max(0)+.002;ppm=min(1500.,1500./size.max());w,h=[int(q*ppm)+1 for q in size];hull=_hull(uv);T,G,D=_ferns(hull,w,h,ppm,seed,reach)
    at=me.attributes.new('fuv','FLOAT_VECTOR','POINT');at.data.foreach_set('vector',np.stack([uv[:,0]*ppm/w,uv[:,1]*ppm/h,uv[:,0]*0],-1).astype(np.float32).ravel());im=_image(f'霜{seed}',T,G,D);m=bpy.data.materials.new(PRE+'霜花')
    try:m.use_nodes=True
    except Exception:pass
    m.node_tree.nodes.clear();t=_T(m.node_tree);p=t.v('MULTIPLY',t.attr('fuv',1),(w/ppm,h/ppm,1));tx=t.n('ShaderNodeTexImage',{0:t.attr('fuv',1)},extension='EXTEND');t.last.image=im;s=t.n('ShaderNodeSeparateColor',{0:tx}).node;A=t.n('ShaderNodeValue');vn=t.last;A=t.m('MULTIPLY',A,1.04)
    fine=t.noise(p,900.,3.);big=t.noise(p,22.,6.,.6);gr=t.r(t.m('SUBTRACT',A,s.outputs[0]),-.005,.05);fern=t.m('MULTIPLY',t.m('MULTIPLY',s.outputs[1],gr),t.r(fine,.3,.62,.55,1.1))
    hz=t.r(t.m('SUBTRACT',t.m('MULTIPLY',A,.62),t.m('ADD',s.outputs[2],t.m('MULTIPLY',t.m('SUBTRACT',big,.5),.55))),-.03,.30);haze=t.m('MULTIPLY',hz,t.r(fine,.35,.7,.10,.62));al=t.m('MINIMUM',t.m('MULTIPLY',t.m('MAXIMUM',t.m('MULTIPLY',fern,.92),t.m('ADD',haze,t.m('MULTIPLY',fern,.35))),dens),.97)
    b=t.bump(t.m('ADD',s.outputs[1],t.m('MULTIPLY',fine,.4)),.6,.0008);body=t.n('ShaderNodeMixShader',{0:.45,1:t.n('ShaderNodeBsdfDiffuse',{'Color':(.86,.90,.95,1),'Normal':b}),2:t.n('ShaderNodeBsdfTranslucent',{'Color':(.86,.90,.95,1),'Normal':b})});body=t.n('ShaderNodeMixShader',{0:.12,1:body,2:t.n('ShaderNodeBsdfGlossy',{'Roughness':.25,'Normal':b})})
    t.out(t.n('ShaderNodeMixShader',{0:al,1:t.n('ShaderNodeBsdfTransparent'),2:body}));me.materials.append(m)
    if len(me.polygons):me.polygons.foreach_set('material_index',np.zeros(len(me.polygons),np.int32))
    o=_obj('霜花',me,par);o.visible_shadow=False;frames=frames or bpy.context.scene.frame_end;f=_fn(amount);Fr=np.arange(0,frames+2);Va=np.array([f(int(q)) for q in Fr],float);vn.outputs[0].default_value=Va[1]
    if np.ptp(Va)>1e-6:_curve(m.node_tree,f'nodes["{vn.name}"].outputs[0].default_value',0,Fr,Va)
    return o

_B={}
def _drop(ob,x,y,z=1.6,default=None):
    """render script"""
    if ob.name not in _B:
        from mathutils.bvhtree import BVHTree
        me=ob.data;V=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',V);M=np.array(ob.matrix_local);V=V.reshape(-1,3)@M[:3,:3].T+M[:3,3];_B[ob.name]=BVHTree.FromPolygons(V.tolist(),[tuple(p.vertices) for p in me.polygons])
    h=_B[ob.name].ray_cast(Vector((x,y,z)),Vector((0,0,-1)));return h[0].z if h[0] else default

def _m_leather(k,base=(.026,.022,.020),polish=0.,grain=1.):
    def b(t):
        p=t.obj();h=t.tex('leather014_h.jpg',p,2.7);sc=t.r(t.tex('leather014_r.jpg',p,2.7),.575,.76);g=t.tex('leather033_g.jpg',p,4.3);h2=t.tex('leather033_h.jpg',p,4.3);n=t.noise(p,5.,5.,.6)
        worn=t.m('MULTIPLY',t.r(n,.40,.66),min(1.,.75*k));crack=t.m('MULTIPLY',t.r(g,.27,.50),worn);dust=t.m('MULTIPLY',t.m('MULTIPLY',t.up(),t.r(t.tex('dust014_a.jpg',p,3.1),.25,.8)),.16*k)
        col=t.mix(t.m('MULTIPLY',crack,.62),(*base,1),(.150,.112,.080,1));col=t.mix(t.m('MULTIPLY',sc,.42*k),col,(.190,.150,.115,1));col=t.mix(dust,col,(.24,.22,.19,1))
        pol=t.m('MULTIPLY',t.r(t.noise(p,9.,4.),.42,.60),polish);ro=t.m('ADD',t.m('ADD',t.r(n,.3,.7,.34,.50),t.m('MULTIPLY',crack,.24)),t.m('SUBTRACT',t.m('MULTIPLY',sc,.18),t.m('MULTIPLY',pol,.24)))
        vor=t.n('ShaderNodeTexVoronoi',{'Vector':p,'Scale':620.},feature='F1');hh=t.m('ADD',t.m('ADD',t.m('MULTIPLY',h,1.),t.m('MULTIPLY',t.m('MULTIPLY',h2,worn),.16)),t.m('MULTIPLY',vor,.028*grain))
        return t.bsdf(Base_Color=col,Roughness=t.m('MAXIMUM',ro,.14),Specular_IOR_Level=.45,Normal=t.bump(hh,.75,.0045))
    return b
def _m_plastic(k,base=(.020,.0195,.019),scuff=False,grain=.9):
    def b(t):
        p=t.obj();a=t.tex('scratch003_a.jpg',p,3.3);a2=t.tex('scratch003_a.jpg',p,7.1);d=t.tex('dust014_a.jpg',p,2.3);li=t.tex('lint013_a.jpg',p,5.2);n=t.noise(p,6.,6.,.6);scr=t.m('MINIMUM',t.m('MULTIPLY',t.m('ADD',a,t.m('MULTIPLY',a2,.6)),t.r(n,.38,.62,.5*k,2.2*k)),1.);col=t.mix(t.r(n,.35,.7),(*base,1),tuple(q*1.6 for q in base)+(1,));col=t.mix(t.m('MULTIPLY',scr,.55),col,(.23,.22,.205,1));ro=t.m('ADD',t.r(n,.3,.7,.36,.58),t.m('MULTIPLY',scr,.25))
        if scuff:
            s=t.n('ShaderNodeSeparateXYZ',{0:p}).node;st=t.noise(t.v('MULTIPLY',p,(1,5.,46.)),3.,6.,.68);low=t.r(s.outputs[2],.46,.66,1.,0.);m=t.m('MULTIPLY',t.r(st,.53,.70),low);col=t.mix(t.m('MULTIPLY',m,.5*k),col,(.30,.285,.26,1));mud=t.m('MULTIPLY',t.r(t.noise(p,24.,7.,.65),.48,.66),t.r(s.outputs[2],.43,.58,1.,0.));col=t.mix(t.m('MULTIPLY',mud,.7*k),col,(.155,.135,.112,1));ro=t.m('ADD',ro,t.m('MULTIPLY',mud,.3))
        du=t.m('MULTIPLY',t.m('ADD',t.m('MULTIPLY',t.up(),t.r(d,.12,.75)),t.m('MULTIPLY',t.r(d,.45,.9),.10)),.40*k);col=t.mix(du,col,(.27,.25,.22,1));col=t.mix(t.m('MULTIPLY',t.m('MULTIPLY',li,t.up(.5,.95)),.55*k),col,(.45,.43,.39,1))
        vor=t.n('ShaderNodeTexVoronoi',{'Vector':p,'Scale':950.},feature='F1');return t.bsdf(Base_Color=col,Roughness=t.m('ADD',ro,t.m('MULTIPLY',du,.6)),Specular_IOR_Level=.4,Normal=t.bump(t.m('SUBTRACT',t.m('MULTIPLY',vor,.22*grain),t.m('MULTIPLY',scr,.35)),.5,.0008))
    return b
def _m_piano(k):
    def b(t):
        p=t.obj();f=t.tex('finger009_a.jpg',p,7.);a=t.tex('scratch003_a.jpg',p,9.);d=t.r(t.tex('dust014_a.jpg',p,4.),.2,.8);li=t.tex('lint013_a.jpg',p,8.);n=t.noise(p,14.);f=t.m('MULTIPLY',f,t.r(n,.35,.6,.35,1.5));col=t.mix(t.m('MULTIPLY',f,.14*k),(.005,.005,.006,1),(.35,.34,.32,1));col=t.mix(t.m('MULTIPLY',t.m('ADD',t.m('MULTIPLY',d,.16),t.m('MULTIPLY',li,.6)),k),col,(.34,.32,.29,1));return t.bsdf(Base_Color=col,Roughness=t.m('ADD',t.m('ADD',.05,t.m('MULTIPLY',f,.55*k)),t.m('ADD',t.m('MULTIPLY',a,.35*k),t.m('MULTIPLY',d,.08))),Coat_Weight=0.)
    return b
def _salt(t,p,k,s=7.5):
    """render script"""
    n=t.noise(p,s,6.,.62);w=t.noise(p,s*2.6,5.);f=t.noise(p,160.,3.,.7);ln=lambda c,w_:t.r(t.m('ABSOLUTE',t.m('SUBTRACT',n,c)),0.,w_,1.,0.);l=t.m('MAXIMUM',ln(.50,.016),t.m('MULTIPLY',ln(.555,.010),.7));fill=t.m('MULTIPLY',t.r(n,.50,.62),.22);return t.m('MULTIPLY',t.m('MULTIPLY',t.m('MAXIMUM',l,fill),t.r(w,.36,.60)),t.m('MULTIPLY',t.r(f,.30,.62,.35,1.),.85*k)),n
def _m_mat(k):
    def b(t):
        p=t.obj();sa,n=_salt(t,p,k);d=t.tex('dust014_a.jpg',p,3.);mud=t.r(t.noise(p,19.,7.,.66),.44,.64);col=t.mix(t.m('MULTIPLY',mud,.65*k),(.020,.019,.018,1),(.105,.088,.070,1));col=t.mix(t.m('MULTIPLY',t.r(d,.3,.85),.28*k),col,(.22,.20,.17,1));col=t.mix(sa,col,(.62,.61,.59,1));g=t.noise(p,330.,4.,.7);return t.bsdf(Base_Color=col,Roughness=t.m('ADD',t.r(n,.38,.50,.28,.68),t.m('MULTIPLY',sa,.2)),Normal=t.bump(t.m('ADD',g,t.m('MULTIPLY',mud,.6)),.55,.0012))
    return b
def _carpet(m,k):
    N=m.node_tree;P=next((d for d in N.nodes if d.type=='BSDF_PRINCIPLED'),None)
    if not P or N.nodes.get('DR'):return
    t=_T(N);p=t.obj();sa,_=_salt(t,p,k,5.);li=t.tex('lint013_a.jpg',p,4.4);d=t.tex('dust014_a.jpg',p,2.2);i=P.inputs['Base Color'];c=i.links[0].from_socket if i.is_linked else tuple(i.default_value);c=t.mix(t.m('MULTIPLY',t.r(d,.3,.9),.20*k),c,(.17,.145,.115,1));c=t.mix(t.m('MULTIPLY',sa,.75),c,(.50,.49,.47,1));c=t.mix(t.m('MULTIPLY',li,.75*k),c,(.42,.39,.34,1));t.last.name='DR';N.links.new(c,i)
def _surfaces(k):
    def redo(names,build):
        for m in bpy.data.materials:
            if m.users and m.name.split('.')[0] in names:m.node_tree.nodes.clear();t=_T(m.node_tree);t.out(build(t))
    redo(('N_座椅皮',),_m_leather(k));redo(('N_方向盘皮',),_m_leather(k*1.15,(.020,.017,.015),1.));redo(('N_黑皮',),_m_leather(k*.55,(.022,.020,.019),.15))
    door=[O[n].data for n in ('左门_下','右门_下') if n in O]
    redo(('N_软塑',),_m_plastic(k));redo(('N_黑塑料','N_黑塑料细'),_m_plastic(k*.85));redo(('N_钢琴黑',),_m_piano(k));redo(('N_脚垫胶',),_m_mat(k))
    if door:
        m=_mat('门板下',_m_plastic(k*1.2,(.021,.020,.019),True))
        for d in door:
            for i in range(len(d.materials)):d.materials[i]=m
    for m in bpy.data.materials:
        if m.users and m.name.split('.')[0]=='N_地毯':_carpet(m,k)
def _glassmarks(ob,k,hand=None,inside=-.0004,seed=0):
    """render script"""
    me=ob.data.copy();me.name=PRE+'玻璃手印';me.materials.clear();n=len(me.vertices);V=np.empty(n*3,np.float32);me.vertices.foreach_get('co',V);V=V.reshape(-1,3);N=np.empty(n*3,np.float32);me.vertices.foreach_get('normal',N);me.vertices.foreach_set('co',(V+N.reshape(-1,3)*inside).ravel());e=np.ptp(V,0)
    if e[0]>e[1]*.9:uv=np.stack([V[:,0],(V[:,1]-V[:,1].min())*1.15,V[:,0]*0],-1)
    else:uv=np.stack([V[:,1],V[:,2],V[:,0]*0],-1)
    me.attributes.new('fuv','FLOAT_VECTOR','POINT').data.foreach_set('vector',uv.astype(np.float32).ravel())
    m=bpy.data.materials.new(PRE+'手印油')
    try:m.use_nodes=True
    except Exception:pass
    m.node_tree.nodes.clear();t=_T(m.node_tree);u=t.attr('fuv',1);f=t.tex('finger009_a.jpg',t.v('ADD',u,(.31*seed,.17*seed,0)),5.6,box=False);n1=t.noise(u,4.2,3.);f=t.m('MULTIPLY',f,t.r(n1,.46,.66));w=t.noise(t.n('ShaderNodeMapping',{0:u,2:(0,0,.35),3:(1.2,34.,1)}),4.,5.,.62);wipe=t.m('MULTIPLY',t.r(w,.48,.72),t.r(t.noise(u,2.6,2.),.50,.64));a=t.m('ADD',t.m('MULTIPLY',f,.34),t.m('MULTIPLY',wipe,.085));a=t.m('ADD',a,t.m('MULTIPLY',t.tex('dust014_a.jpg',u,2.,box=False),.022))
    if hand:
        y,z,an,sz=hand;mp=t.n('ShaderNodeMapping',{0:u,1:(y,z,0),2:(0,0,an),3:(sz,sz,1)},vector_type='TEXTURE');hv=t.v('ADD',mp,(.5,.5,0));h=t.tex('hand004_a.jpg',hv,box=False,ext='CLIP');a=t.m('MAXIMUM',a,t.m('MULTIPLY',h,t.r(t.noise(u,60.,5.),.3,.7,.22,.46)))
    a=t.m('MINIMUM',t.m('MULTIPLY',a,k),.8);sh=t.n('ShaderNodeMixShader',{0:.55,1:t.n('ShaderNodeBsdfDiffuse',{'Color':(.62,.63,.63,1)}),2:t.n('ShaderNodeBsdfTranslucent',{'Color':(.70,.71,.72,1)})});t.out(t.n('ShaderNodeMixShader',{0:a,1:t.n('ShaderNodeBsdfTransparent'),2:sh}));me.materials.append(m);me.polygons.foreach_set('material_index',np.zeros(len(me.polygons),np.int32));o=_obj('玻璃手印_'+ob.name,me,ob);o.visible_shadow=False;return o
def _tube(P,r,sides=10):
    P=np.asarray(P,float);T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1)[:,None];up=np.array([.13,.2,.97]);A=np.cross(T,up);A/=np.linalg.norm(A,axis=1)[:,None];B=np.cross(T,A);a=np.arange(sides)*2*math.pi/sides;V=(P[:,None]+r*(np.cos(a)[None,:,None]*A[:,None]+np.sin(a)[None,:,None]*B[:,None])).reshape(-1,3);n=len(P)
    return V,np.array([(i*sides+j,i*sides+(j+1)%sides,(i+1)*sides+(j+1)%sides,(i+1)*sides+j) for i in range(n-1) for j in range(sides)])
def _smooth(K,m=16):
    """render script"""
    K=[np.array(k,float) for k in K];K=[2*K[0]-K[1]]+K+[2*K[-1]-K[-2]];out=[]
    for a,b,c,d in zip(K,K[1:],K[2:],K[3:]):
        for u in np.linspace(0,1,m,endpoint=False):out.append(.5*(2*b+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u**3))
    return np.array(out+[K[-2]])
def _paper(name,file,L,W,curl,seed):
    X,Y=np.meshgrid(np.linspace(0,1,17),np.linspace(0,1,49));c=_n2(X*3+seed*5,Y*7,seed)-.5;e=np.abs(Y-.5)*2;z=curl*e**2.4+.0035*c*(1-.5*e)+.0016*np.sin(Y*31)*(np.abs(Y-.38)<.05);V=np.stack([(X-.5)*W+.0015*np.sin(Y*7+seed),(Y-.5)*L*(1-.10*curl/.02),z],-1).reshape(-1,3)
    return _mesh(name,V,_grid(17,49),_mat(name,_m_receipt_img(file)),attrs={'uv':('FLOAT_VECTOR',np.stack([X,Y,X*0],-1))})
def cabin(cup=True,tissue=True,beads=True,dust=True,snow=True,windshield=.35,surfaces=1.0,glass=1.0,stuff=True):
    R=O.get('真灵车_根')
    if not R or '仪表台_上软包' not in O:return {}
    bpy.context.view_layer.update();r=np.random.default_rng(5);D={}
    if surfaces:_surfaces(surfaces)
    if cup:
        o=_obj('纸杯',_cupmesh('杯架纸杯'),R,(-.047,-.130,.603));o.rotation_euler=(.03,-.04,1.1);D['cup']=[o,_obj('杯盖',_lid(),o)]
    if tissue:
        V,F=_ico(5);d=_n2(V[:,0]*2.6+9,V[:,1]*2.6+V[:,2]*1.9,3);d2=np.abs(_n2(V[:,0]*4+V[:,2]*3,V[:,1]*4+2,8)-.5);d3=np.abs(_n2(V[:,0]*9+V[:,2]*7,V[:,1]*9-V[:,2]*4,5)-.5);V=V*(.74+1.0*np.abs(d-.5)-.75*d2-.28*d3)[:,None]*np.array([.031,.026,.021]);me=_mesh('揉纸巾',V,F,_mat('纸巾',lambda t:t.bsdf(Base_Color=t.mix(t.r(t.noise(t.obj(),70.,4.),.56,.70),(.70,.69,.66,1),(.30,.20,.12,1)),Roughness=.95,Subsurface_Weight=.25,Subsurface_Scale=.004,Normal=t.bump(t.noise(t.obj(),420.,4.),.4,.0008))));s=O.get('副驾座_座垫');D['tissue']=[]
        for i,(x,y,a) in enumerate(((-.36,-.12,.4),(-.29,-.20,2.2))):
            z=_drop(s,x,y,default=.67) if s else .67;o=_obj(f'揉纸巾{i}',me,R,(x,y,z+.011));o.rotation_euler=(.4*i,.3,a);o.scale=(1-.2*i,)*3;D['tissue'].append(o)
    if beads:D['beads']=[_beads(R)]
    if dust:D['dust']=[_dust(R)]
    if snow:D['snow']=_cabsnow(R,r)
    if glass:
        D['glass']=[]
        for n,h,sd in (('前门玻璃_右',(.60,.585,-.18,.205),1),('前门玻璃_左',None,2),('风挡_雾气和油膜',None,3)):
            if n in O:D['glass'].append(_glassmarks(O[n],glass*(.6 if sd==3 else 1),h,seed=sd))
    if stuff:D.update(_stuff(R,r))
    if windshield and '风挡_雾气和油膜' in O:D['windshield']=[frost('风挡_雾气和油膜',windshield,seed=9,reach=.30,off=-.0012,dens=.8)]
    return D
def _lid():
    h=.095;pr=[(.0436,h-.006),(.0440,h-.002),(.0440,h+.0015),(.0428,h+.0035),(.0412,h+.0040),(.0398,h+.0068),(.0386,h+.0105),(.0372,h+.0112),(.0350,h+.0108),(.0338,h+.0080),(.0325,h+.0062),(.0300,h+.0058),(.0150,h+.0062)];N=48;V=[(q*math.cos(2*math.pi*i/N),q*math.sin(2*math.pi*i/N),z) for q,z in pr for i in range(N)];F=[(k*N+i,k*N+(i+1)%N,(k+1)*N+(i+1)%N,(k+1)*N+i) for k in range(len(pr)-1) for i in range(N)];c=len(V);V.append((0,0,h+.0062));e=(len(pr)-1)*N;T=[(e+i,e+(i+1)%N,c) for i in range(N)]
    o=len(V);V.append((0,.0262,h+.0066));V+=[(.0052*math.cos(2*math.pi*i/20),.0262+.0024*math.sin(2*math.pi*i/20),h+.0066) for i in range(20)];T2=[(o,o+1+i,o+1+(i+1)%20) for i in range(20)]
    def m(t):p=t.obj();n=t.noise(p,30.,6.);f=t.tex('finger009_a.jpg',p,8.);s=t.r(t.noise(p,75.,4.),.60,.72);return t.bsdf(Base_Color=t.mix(t.m('MULTIPLY',s,.55),(.66,.655,.64,1),(.20,.11,.05,1)),Roughness=t.m('ADD',t.r(n,.3,.7,.22,.38),t.m('MULTIPLY',f,.3)),Subsurface_Weight=.3,Subsurface_Scale=.004,Normal=t.bump(n,.12,.0015))
    return _mesh('杯盖',V,[np.array(F),np.array(T+T2)],[_mat('杯盖',m),_simple('杯孔',(.004,.003,.002),.5)],midx=[0]*(len(F)+len(T))+[1]*len(T2))
def _stuff(R,r):
    D={};con=[O[n] for n in ('副仪表台','副仪表台_面板') if n in O];zc=lambda x,y,d=.662:max(_drop(o,x,y,1.0,0.) for o in con) or d;dash=O['仪表台_上软包'];seat=O.get('副驾座_座垫')
    a=_obj('收据_熟食店',_paper('收据a','receipt_a.jpg',.118,.064,.016,2),R,(-.455,-.215,(_drop(seat,-.455,-.215,default=.67) if seat else .67)+.0035));a.rotation_euler=(.03,-.05,.55);b=_obj('收据_停车',_paper('收据b','receipt_b.jpg',.098,.064,.010,5),R,(-.27,-1.005,_drop(dash,-.27,-1.005,1.4,1.13)+.004));b.rotation_euler=(-.10,.02,2.75);D['receipts']=[a,b]

    K=[(-.030,-.690,.8135),(-.030,-.655,.8125),(-.026,-.628,.790),(.004,-.603,.722)];K+=[(x,y,zc(x,y)+.0021) for x,y in ((.052,-.545),(.084,-.455),(.066,-.372),(.074,-.285),(.040,-.232),(-.006,-.196),(.004,-.110))]+[(-.012,-.062,.668),(-.020,-.052,.640),(-.024,-.050,.612)]
    V,F=_tube(_smooth(K),.00165);c=lambda t:t.bsdf(Base_Color=t.mix(t.r(t.noise(t.obj(),26.,6.),.42,.66),(.58,.57,.54,1),(.20,.18,.155,1)),Roughness=.48,Subsurface_Weight=.15,Subsurface_Scale=.002);o=_obj('充电线',_mesh('充电线',V,F,_mat('线皮',c)),R);bx=np.array([(x,y,z) for y,s in ((-.684,1.),(-.6835,1.12),(-.669,1.12),(-.6665,1.),(-.650,.52)) for x,z in [(math.copysign(abs(math.cos(q))**.5,math.cos(q))*.0062*s-.030,math.copysign(abs(math.sin(q))**.5,math.sin(q))*.0034*s+.8135) for q in np.arange(16)*2*math.pi/16]]);D['cable']=[o,_obj('插头',_mesh('插头',bx,np.array([(i*16+j,i*16+(j+1)%16,(i+1)*16+(j+1)%16,(i+1)*16+j) for i in range(4) for j in range(16)]),_mat('线皮',c)),R)]
    D['coins']=[]
    for i,(n,x,y) in enumerate((('硬币25分',-.082,-.385),('硬币1分',-.055,-.398),('硬币10分',-.070,-.415),('硬币25分',-.092,-.432),('硬币1分',.093,-.150),('硬币25分b',-.300,-.905),('硬币1分',-.268,-.893))):
        if n in O:
            o=_obj(f'散钱{i}',O[n].data,R,(x,y,(zc(x,y) if y>-.6 else _drop(dash,x,y,1.4,1.146))+.0004));o.rotation_euler=(0,0,i*1.9);D['coins'].append(o)
    P=[]
    for ob,x0,x1,y0,y1,n in ((con[0],-.12,.12,-.62,.03,170),(O['脚垫_右'],-.56,-.19,-.80,-.38,420),(O['脚垫_左'],.19,.56,-.80,-.38,420),(seat,-.58,-.20,-.36,.02,60),(O.get('驾驶座_座垫'),.20,.58,-.36,.02,40)):
        if ob is None:continue
        for x,y in np.stack([r.uniform(x0,x1,n),r.uniform(y0,y1,n)],-1):
            z=_drop(ob,x,y,.95 if ob in con else .74 if '座' in ob.name else .62)
            if z:P.append((x,y,z+.0003))
    V,F=_ico(1);V=V*np.random.default_rng(1).uniform(.6,1.15,(len(V),1));n=len(P);v,f=_scatter(V.astype(np.float32),F,np.array(P),_rot(r,n),(.0004+.0016*r.random(n)**3)[:,None]*r.uniform(.5,1.2,(n,3)))
    def m(t):rn=t.n('ShaderNodeNewGeometry',None,8);c=t.mix(t.r(rn,.55,.56,smooth=False),(.11,.085,.060,1),(.58,.56,.52,1));c=t.mix(t.r(rn,.80,.81,smooth=False),c,(.33,.18,.075,1));return t.bsdf(Base_Color=c,Roughness=.8)
    D['crumbs']=[_obj('碎屑',_mesh('碎屑',v,f,_mat('碎屑',m),smooth=False),R)];return D
def _beads(R):

    arm=O['右门_扶手'];X=-.612;Y=-.505;top=max((_drop(arm,X+d,Y,default=.885) for d in (-.01,0,.01,.02)));top=max(top,.80);n=33;rb=.0056
    t=np.linspace(0,1,400);a=2*math.pi*t;P=np.stack([.030*(1-np.cos(a))/2,.034*np.sin(a)*(1-.45*(1-np.cos(a))/2),np.zeros(400)],-1)
    drop=_ss((1-np.cos(a))/2,.28,1.)*.155;P[:,0]=np.minimum(.036,P[:,0]*1.35);P[:,2]=rb-drop-(np.clip(P[:,0]-.012,0,1)*.4);L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]);q=np.linspace(0,L[-1],n,endpoint=False);C=np.stack([np.interp(q,L,P[:,i]) for i in range(3)],-1)
    low=C[:,2].argmin();tail=[C[low]+np.array([0,0,-.013-.0105*i]) for i in range(3)];C=np.concatenate([C,tail]);V,F=_ico(3);rs=np.random.default_rng(2);S=np.full(len(C),rb);S[low]=rb*1.45;S[-1]=rb*.8;v,f=_scatter(V,F,C,_rot(rs,len(C)),S)

    ts=np.linspace(0,1,14);tv=[];tf=[]
    for i in range(16):
        a=i*2.4;b=C[-1]+np.array([0,0,-.004]);o=len(tv)
        for k in ts:
            c=b+np.array([math.cos(a)*.0045*k**.6,math.sin(a)*.0045*k**.6,-.034*k]);tv+=[c+np.array([.0004,0,0]),c-np.array([.0004,0,0])]
        tf+=[(o+2*k,o+2*k+1,o+2*k+3,o+2*k+2) for k in range(13)]
    def wood(t):
        p=t.n('ShaderNodeTexCoord',None,3);rn=t.n('ShaderNodeNewGeometry',None,8);n=t.noise(t.v('MULTIPLY',p,(1,1,5)),260.,5.);col=t.mix(t.r(n,.3,.7),(.045,.017,.007,1),(.17,.070,.026,1));col=t.mix(t.m('MULTIPLY',rn,.45),col,(.028,.010,.005,1));return t.bsdf(Base_Color=col,Roughness=.28,Coat_Weight=.35,Coat_Roughness=.18)
    F_=[f,np.array(tf)+len(v)];me=_mesh('木念珠',np.concatenate([v,np.array(tv)]),F_,[_mat('珠木',wood),_simple('穗子',(.10,.012,.010),.8)],midx=[0]*len(f)+[1]*len(tf));return _obj('木念珠',me,R,(X,Y,top))
def _dust(R):
    ob=O['仪表台_上软包'];nx,ny=72,20;X,Y=np.meshgrid(np.linspace(-.64,-.10,nx),np.linspace(-.985,-.765,ny));Z=np.array([_drop(ob,x,y,1.4,1.14) for x,y in zip(X.ravel(),Y.ravel())]).reshape(X.shape)+.0007;ppm=1700.;w,h=int(.54*ppm),int(.22*ppm);r=np.random.default_rng(3);yy,xx=np.mgrid[0:h,0:w]/ppm;keep=np.ones((h,w),np.float32)
    def tip(x,y,a,wx=.0072,wy=.0095,s=1.):
        u=(xx-x)*math.cos(a)+(yy-y)*math.sin(a);v=-(xx-x)*math.sin(a)+(yy-y)*math.cos(a);d=np.hypot(u/wx,v/wy);ridge=.5+.5*np.sin((np.hypot(u*1.15,v-.004)+.0006*np.sin(u*500))*2*math.pi/.0011);return s*(1-_ss(d,.75,1.05))*(.55+.45*ridge)
    for i,(dx,dy,a) in enumerate(((0,0,.2),(.021,.012,.08),(.042,.011,-.05),(.061,-.002,-.2))):keep-=tip(.300+dx,.112+dy,a)
    keep-=tip(.262,.052,.9,.009,.012)
    for x0,y0,x1,y1,wd in ((.10,.135,.215,.150,.0075),(.098,.118,.200,.128,.007)):
        L=math.hypot(x1-x0,y1-y0);u=((xx-x0)*(x1-x0)+(yy-y0)*(y1-y0))/L;v=np.abs((xx-x0)*-(y1-y0)+(yy-y0)*(x1-x0))/L;v=v+.0016*np.sin(u*60);k=(1-_ss(v,wd*.75,wd))*_ss(u,-wd,0)*(1-_ss(u,L-.004,L+.004));keep-=k*(.8+.2*np.sin(v*9000));keep+=.8*np.exp(-((v-wd)/.0012)**2)*(u>0)*(u<L)*.6
    im=_image('浮灰',np.clip(keep,0,1.6)/1.6,keep*0,keep*0)
    def m(t):
        uv=t.attr('uv',1);tx=t.n('ShaderNodeTexImage',{0:uv},extension='EXTEND');t.last.image=im;k=t.m('MULTIPLY',t.n('ShaderNodeSeparateColor',{0:tx}),1.6);p=t.obj();n=t.noise(p,14.,6.);g=t.tex('dust014_a.jpg',p,3.7);s=t.n('ShaderNodeSeparateXYZ',{0:uv}).node;ed=t.m('MULTIPLY',t.r(s.outputs[0],0.,.12),t.m('MULTIPLY',t.r(s.outputs[0],.88,1.,1.,0.),t.m('MULTIPLY',t.r(s.outputs[1],0.,.18),t.r(s.outputs[1],.86,1.,1.,0.))))
        return t.bsdf(Base_Color=(.36,.34,.31,1),Roughness=1.,Specular_IOR_Level=.05,Alpha=t.m('MULTIPLY',t.m('MULTIPLY',k,ed),t.m('MULTIPLY',t.r(n,.3,.7,.22,.62),t.r(g,.05,.65,.25,1.))))
    return _obj('仪表台浮灰',_mesh('仪表台浮灰',np.stack([X,Y,Z],-1).reshape(-1,3),_grid(nx,ny),_mat('浮灰',m),attrs={'uv':('FLOAT_VECTOR',np.stack([(X+.64)/.54,(Y+.985)/.22,X*0],-1))}),R)
def _cabsnow(R,r):
    out=[]

    ob=O.get('脚垫_右');car=O.get('地毯');q=np.arange(-1,1.001,.045);X,Y=np.meshgrid(q*.155-.375,q*.19-.585);rr=np.hypot(X+.375,(Y+.585)*.8)/.15;b=1-rr+.55*(_n2(X*22,Y*22,4)-.5);z0=np.array([_drop(ob,x,y,.62,.41) for x,y in zip(X.ravel(),Y.ravel())]).reshape(X.shape);lv=np.percentile(z0,70)+.0035;me=_mesh('雪水摊',np.stack([X,Y,np.maximum(z0+.0006,lv*0+np.minimum(lv,z0+.004))],-1).reshape(-1,3),_grid(len(q),len(q)),_mat('雪水',lambda t:t.bsdf(Base_Color=(.020,.017,.014,1),Roughness=t.r(t.noise(t.pos(),30.),.3,.7,.02,.10),IOR=1.33,Alpha=t.r(t.attr('b'),.05,.22,0.,.72),Normal=t.bump(t.noise(t.pos(),18.),.12,.004))),attrs={'b':('FLOAT',b)});out.append(_obj('雪水摊',me,R))
    snow=bpy.data.materials.get('雪') or _simple('雪',(.7,.72,.75))
    def lump(name,cx,cy,sx,sy,hh,zf,seed,n=34):
        q=np.linspace(-1,1,n);A,B=np.meshgrid(q,q);k=np.clip(1-np.hypot(A,B)**2*(.75+.7*_n2(A*2+seed,B*2,seed)),-.12,1);H=np.sign(k)*np.abs(k)**.6*(.55+.75*_n2(A*4+3,B*4+seed,seed+1));x,y=cx+A*sx,cy+B*sy;z=np.array([zf(u,v) for u,v in zip(x.ravel(),y.ravel())]).reshape(x.shape)+H*hh;out.append(_obj(name,_mesh(name,np.stack([x,y,z],-1).reshape(-1,3),_grid(n,n),snow),R))
    lump('残雪块',-.405,-.60,.050,.034,.017,lambda x,y:_drop(ob,x,y,.62,.41),2);lump('残雪块b',-.325,-.52,.027,.022,.010,lambda x,y:_drop(ob,x,y,.62,.41),6,22)
    zc=lambda x,y:_drop(car,x,y,.62,.44)
    for i,(s,y,l) in enumerate(((-1,-.60,.15),(1,-.55,.17),(-1,-.37,.07))):lump(f'门槛雪{i}',s*.655,y,.022,l,.012,zc,8+i,30)
    return out
