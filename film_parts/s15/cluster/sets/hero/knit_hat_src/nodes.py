
class NT:
    """render script"""
    def __init__(s,t): s.t=t; s.x=0
    def n(s,ty,inp=(),out=0,**props):
        q=s.t.nodes.new(ty); s.x+=1; q.location=((s.x%40)*190,-(s.x//40)*320)
        for k,v in props.items(): setattr(q,k,v)
        it=inp.items() if isinstance(inp,dict) else enumerate(inp)
        for k,v in it:
            if v is None: continue
            sk=[i for i in q.inputs if i.enabled][k] if isinstance(k,int) else next(i for i in q.inputs if i.name==k and i.enabled)
            if hasattr(v,'is_output'): s.t.links.new(v,sk)
            else: sk.default_value=v
        if out is None: return q
        return next(a for a in q.outputs if a.name==out and a.enabled) if isinstance(out,str) else [a for a in q.outputs if a.enabled][out]
    def m(s,op,a,b=None,c=None,clamp=False): return s.n('ShaderNodeMath',[a,b,c] if c is not None else ([a,b] if b is not None else [a]),operation=op,use_clamp=clamp)
    def v(s,op,a,b=None,c=None):
        if op=='SCALE': return s.n('ShaderNodeVectorMath',{'Vector':a,'Scale':b},operation=op)
        return s.n('ShaderNodeVectorMath',[a,b,c] if c is not None else ([a,b] if b is not None else [a]),operation=op,out='Value' if op in('LENGTH','DOT_PRODUCT','DISTANCE') else 0)
    def ramp(s,x,a,b,c=0.,d=1.): return s.n('ShaderNodeMapRange',{'Value':x,'From Min':a,'From Max':b,'To Min':c,'To Max':d},interpolation_type='SMOOTHSTEP')

def mat(n):
    m=D.materials.new(n); m.use_nodes=True; m.node_tree.nodes.clear(); return m,NT(m.node_tree)
def mixc(t,f,a,b,blend='MIX'):
    q=t.t.nodes.new('ShaderNodeMix'); q.data_type='RGBA'; q.blend_type=blend
    for sk,v in((q.inputs[0],f),(q.inputs[6],a),(q.inputs[7],b)):
        if hasattr(v,'is_output'): t.t.links.new(v,sk)
        else: sk.default_value=v
    return q.outputs[2]
def wool_masks(t):
    a=t.n('ShaderNodeAttribute',attribute_name='mask',out=None); c=t.n('ShaderNodeSeparateColor',[a.outputs['Color']],out=None); al=a.outputs['Alpha']; return c.outputs[0],c.outputs[1],c.outputs[2],al
NAVY=(.0085,.0145,.040,1); OLD=(.034,.050,.090,1)
def wool():
    m,t=mat('HAT_WOOL'); wear,wet,salt,fade=wool_masks(t); ci=t.n('ShaderNodeHairInfo',out=None); rnd=ci.outputs['Random']; pos=t.n('ShaderNodeTexCoord',out='Object')
    fib=t.n('ShaderNodeTexNoise',{'Vector':pos,'Scale':2600.,'Detail':2.},out=0); big=t.n('ShaderNodeTexNoise',{'Vector':pos,'Scale':90.,'Detail':3.},out=0)
    c=mixc(t,t.m('MULTIPLY',t.ramp(fade,.35,1.),.85),NAVY,OLD); c=mixc(t,t.m('MULTIPLY',t.ramp(fib,.35,.75),.45),c,(.030,.044,.085,1))
    c=mixc(t,t.m('MULTIPLY',t.ramp(big,.62,.8),.22),c,(.030,.026,.020,1))
    crust=t.m('MULTIPLY',t.ramp(salt,.15,.9),t.ramp(fib,.36,.60),clamp=True); c=mixc(t,t.m('MULTIPLY',crust,.62),c,(.40,.42,.43,1)); c=mixc(t,t.m('MULTIPLY',wet,.62),c,(.0028,.0042,.0095,1))
    bp=t.n('ShaderNodeBump',{'Height':fib,'Strength':.55,'Distance':.00012},out=0)
    b=t.n('ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':t.m('SUBTRACT',.86,t.m('MULTIPLY',wet,.42)),'Normal':bp,'Specular IOR Level':t.m('ADD',.22,t.m('MULTIPLY',wet,.35)),'Sheen Weight':t.m('MULTIPLY',t.m('SUBTRACT',1.,wet),.35),'Sheen Roughness':.45,'Sheen Tint':(.55,.68,1,1)},out=0)
    t.n('ShaderNodeOutputMaterial',{'Surface':b},out=None); return m
def fuzz():
    m,t=mat('HAT_FUZZ'); wear,wet,salt,fade=wool_masks(t); ci=t.n('ShaderNodeHairInfo',out=None); rnd=ci.outputs['Random']
    c=mixc(t,t.ramp(fade,.3,1.),(.020,.034,.085,1),(.060,.085,.150,1)); c=mixc(t,t.m('MULTIPLY',rnd,.55),c,(.10,.14,.22,1)); c=mixc(t,t.m('GREATER_THAN',rnd,.985),c,(.55,.53,.48,1))
    c=mixc(t,t.m('MULTIPLY',salt,.5),c,(.50,.52,.54,1)); c=mixc(t,t.m('MULTIPLY',wet,.55),c,(.008,.012,.026,1))
    h=t.n('ShaderNodeBsdfHairPrincipled',{'Color':c,'Roughness':.34,'Radial Roughness':.42,'IOR':1.55,'Random Roughness':.3},out=0); t.n('ShaderNodeOutputMaterial',{'Surface':h},out=None); return m
def salt_m():
    m,t=mat('HAT_SALT'); b=t.n('ShaderNodeBsdfPrincipled',{'Base Color':(.78,.80,.82,1),'Roughness':.28,'Subsurface Weight':.0,'Transmission Weight':.35,'IOR':1.54},out=0); t.n('ShaderNodeOutputMaterial',{'Surface':b},out=None); return m
def ice_m():
    m,t=mat('HAT_ICE'); n=t.n('ShaderNodeTexNoise',{'Vector':t.n('ShaderNodeTexCoord',out='Object'),'Scale':2.3,'Detail':3.},out=0); bp=t.n('ShaderNodeBump',{'Height':n,'Strength':.12,'Distance':.3},out=0)
    b=t.n('ShaderNodeBsdfPrincipled',{'Base Color':(.95,.98,1,1),'Roughness':t.ramp(n,.45,.7,.02,.22),'Transmission Weight':1.,'IOR':1.31,'Normal':bp},out=0); t.n('ShaderNodeOutputMaterial',{'Surface':b},out=None); return m
def scale_m():
    m,t=mat('HAT_FISH_SCALE'); p=t.n('ShaderNodeTexCoord',out='Object'); off=t.v('SUBTRACT',p,(0.,-.30,0.)); w=t.n('ShaderNodeTexNoise',{'Vector':p,'Scale':3.,'Detail':2.},out=0)
    r=t.m('ADD',t.v('LENGTH',off),t.m('MULTIPLY',w,.10)); ring=t.m('SINE',t.m('MULTIPLY',r,150.)); x=t.n('ShaderNodeSeparateXYZ',[off],out=None); an=t.m('ARCTAN2',x.outputs[0],x.outputs[1]); rad=t.m('MULTIPLY',t.m('SINE',t.m('MULTIPLY',an,46.)),t.ramp(x.outputs[1],.0,-.3))
    bp=t.n('ShaderNodeBump',{'Height':t.m('ADD',ring,rad),'Strength':.22,'Distance':.012},out=0)
    b=t.n('ShaderNodeBsdfPrincipled',{'Base Color':(.66,.69,.70,1),'Roughness':.20,'Transmission Weight':.45,'IOR':1.5,'Normal':bp,'Coat Weight':.8,'Coat Roughness':.05,'Thin Film Thickness':t.m('ADD',330.,t.m('MULTIPLY',w,260.)),'Thin Film IOR':1.42,'Subsurface Weight':0.},out=0)
    tr=t.n('ShaderNodeBsdfTransparent',{'Color':(.90,.93,.95,1)},out=0); mx=t.n('ShaderNodeMixShader',[t.m('ADD',.24,t.m('MULTIPLY',t.ramp(w,.4,.7),.2)),b,tr],out=0); t.n('ShaderNodeOutputMaterial',{'Surface':mx},out=None); return m
M_WOOL,M_FUZZ,M_SALT,M_ICE,M_SCALE=wool(),fuzz(),salt_m(),ice_m(),scale_m()

def proto(n,V_,F_,mt,smooth):
    me=D.meshes.new(n); me.from_pydata([tuple(map(float,v)) for v in V_],[],F_); me.materials.append(mt); me.polygons.foreach_set('use_smooth',[smooth]*len(me.polygons)); me.update(); return D.objects.new(n,me)
import bmesh
def ico(n,sub,mt,f,smooth=True):
    b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=sub,radius=1.); r=np.random.default_rng(len(n)+sub)
    P_=np.array([v.co for v in b.verts]); P_=f(P_,r); F_=[[v.index for v in q.verts] for q in b.faces]; b.free(); return proto(n,P_,F_,mt,smooth)
def cube(p,r): c=np.abs(p).max(1,keepdims=True); return p/c*np.array([1,.8,.65])*.8+r.normal(size=p.shape)*.10
SALT=ico('HAT_salt_grain',1,M_SALT,cube,False); BEAD=ico('HAT_ice_bead',3,M_ICE,lambda p,r:p*np.array([1,1,.82])*(1+.05*np.sin(p@r.normal(size=(3,1))*3)),True)
rg=np.linspace(0,1,9)[1:]; an=np.linspace(0,2*np.pi,40,endpoint=False); sv=[(0,0,0)]
for r_ in rg:
    for t_ in an: q_=r_*(1+.035*np.cos(3*t_+.6)+.02*np.sin(7*t_)); x_,y_=q_*np.cos(t_)*.5,q_*np.sin(t_)*.46; sv.append((x_,y_,-.42*x_*x_-.18*y_*y_+.012*np.sin(6*t_)*r_**3+.07*max(0,x_+y_-.42)))
sf=[(0,1+i,1+(i+1)%40) for i in range(40)]+[(1+a*40+i,1+(a+1)*40+i,1+(a+1)*40+(i+1)%40,1+a*40+(i+1)%40) for a in range(7) for i in range(40)]
SCALE=proto('HAT_fish_scale',sv,sf,M_SCALE,True)

def tree_(name,n_lay,n_fly):
    ng=D.node_groups.new(name,'GeometryNodeTree'); ng.is_modifier=True; I=ng.interface
    I.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    for n,d,lo,hi in(('Settle',1.,0.,1.),('Fuzz',1.,0.,1.),('Laid fibres',1.,0.,1.)): q=I.new_socket(n,in_out='INPUT',socket_type='NodeSocketFloat'); q.default_value=d; q.min_value=lo; q.max_value=hi
    I.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry'); t=NT(ng); gi=t.n('NodeGroupInput',out=None); geo,settle,kf,kl=gi.outputs[:4]
    at=lambda n,ty='FLOAT':t.n('GeometryNodeInputNamedAttribute',{'Name':n},data_type=ty)
    nrm=lambda:t.v('NORMALIZE',t.n('ShaderNodeMix',{'Factor':settle,'A':at('n0','FLOAT_VECTOR'),'B':at('n1','FLOAT_VECTOR')},data_type='VECTOR'))
    sel=lambda k:t.n('FunctionNodeCompare',{'A':at('kind','INT'),'B':k},data_type='INT',operation='EQUAL')
    mt=lambda g,m_:t.n('GeometryNodeSetMaterial',{'Geometry':g,'Material':m_})
    idx=t.n('GeometryNodeInputIndex')

    cur=t.n('GeometryNodeMeshToCurve',{'Mesh':geo,'Selection':sel(0)}); T_=t.n('GeometryNodeInputTangent'); N_=nrm(); d=t.v('DOT_PRODUCT',N_,T_); Np=t.v('NORMALIZE',t.v('SUBTRACT',N_,t.v('SCALE',T_,d))); Bp=t.v('CROSS_PRODUCT',T_,Np)
    dup=t.n('GeometryNodeDuplicateElements',{'Geometry':t.n('GeometryNodeStoreNamedAttribute',{'Geometry':t.n('GeometryNodeStoreNamedAttribute',{'Geometry':cur,'Name':'fN','Value':Np},data_type='FLOAT_VECTOR',domain='POINT'),'Name':'fB','Value':Bp},data_type='FLOAT_VECTOR',domain='POINT'),'Amount':4},domain='SPLINE',out=None)
    ph=t.m('ADD',at('ang'),t.m('MULTIPLY',dup.outputs[1],math.pi/2)); wob=t.n('ShaderNodeTexNoise',{'Vector':t.n('ShaderNodeCombineXYZ',[t.m('MULTIPLY',idx,.11),t.m('MULTIPLY',dup.outputs[1],7.7),0.]),'Scale':1.,'Detail':2.},out=0); ph=t.m('ADD',ph,t.m('MULTIPLY',t.m('SUBTRACT',wob,.5),.9))
    rad=t.m('MULTIPLY',at('size'),t.m('ADD',.555,t.m('MULTIPLY',at('splay'),1.5)))
    off=t.v('ADD',t.v('SCALE',at('fN','FLOAT_VECTOR'),t.m('COSINE',ph)),t.v('SCALE',at('fB','FLOAT_VECTOR'),t.m('SINE',ph)))
    ply=t.n('GeometryNodeSetPosition',{'Geometry':dup.outputs[0],'Offset':t.v('SCALE',off,rad)})
    ply=t.n('GeometryNodeSetCurveRadius',{'Curve':ply,'Radius':t.m('MULTIPLY',at('size'),t.m('SUBTRACT',t.m('ADD',.40,t.m('MULTIPLY',wob,.14)),t.m('MULTIPLY',at('splay'),.22)))})
    ply=mt(ply,M_WOOL)
    for a_ in('n0','n1','tab','kind','fN','fB','size','ang','splay'): ply=t.n('GeometryNodeRemoveAttribute',{'Geometry':ply,'Name':a_})

    def sample(a,ty,i): return t.n('GeometryNodeSampleIndex',{'Geometry':geo,'Value':a,'Index':i},data_type=ty,domain='POINT',clamp=True)
    def rnd(lo,hi,seed,ident): return t.n('FunctionNodeRandomValue',{'Min':lo,'Max':hi,'ID':ident,'Seed':seed},data_type='FLOAT')
    def fibres(count,K,seed,fly,amt):
        one=t.n('GeometryNodeResampleCurve',{'Curve':t.n('GeometryNodeCurvePrimitiveLine'),'Count':K}); pc=t.n('GeometryNodeDuplicateElements',{'Geometry':one,'Amount':t.n('FunctionNodeFloatToInt',[t.m('MULTIPLY',float(count),amt)])},domain='SPLINE',out=0); fi=t.n('FunctionNodeIntegerMath',[idx,K],operation='DIVIDE_FLOOR'); k_=t.n('FunctionNodeIntegerMath',[idx,K],operation='MODULO'); e=t.m('DIVIDE',k_,float(K-1))
        i0=sample(at('tab','INT'),'INT',t.n('FunctionNodeRandomValue',{'Min':0,'Max':NC-1,'ID':fi,'Seed':seed},data_type='INT')); ln=rnd(1.2,4.6,seed+1,fi) if not fly else rnd(.0,.9,seed+1,fi); dr=t.m('SUBTRACT',t.m('MULTIPLY',t.m('GREATER_THAN',rnd(0.,1.,seed+2,fi),.5),2.),1.)
        s=t.m('ADD',t.m('ADD',t.n('FunctionNodeRandomValue',{'Min':0.,'Max':1.,'ID':fi,'Seed':seed+3},data_type='FLOAT'),i0),t.m('MULTIPLY',t.m('MULTIPLY',e,ln),dr)); s=t.m('MAXIMUM',t.m('MINIMUM',s,float(NC-2)),1.); a=t.m('FLOOR',s); fr=t.m('SUBTRACT',s,a); ia=t.n('FunctionNodeFloatToInt',[a]); ib=t.n('FunctionNodeIntegerMath',[ia,1],operation='ADD')
        pos=t.n('GeometryNodeInputPosition'); pa,pb=sample(pos,'FLOAT_VECTOR',ia),sample(pos,'FLOAT_VECTOR',ib); p=t.n('ShaderNodeMix',{'Factor':fr,'A':pa,'B':pb},data_type='VECTOR'); tg=t.v('NORMALIZE',t.v('SUBTRACT',pb,pa)); n_=sample(nrm(),'FLOAT_VECTOR',ia)
        n1=t.v('NORMALIZE',t.v('SUBTRACT',n_,t.v('SCALE',tg,t.v('DOT_PRODUCT',n_,tg)))); b1=t.v('CROSS_PRODUCT',tg,n1); R_=sample(at('size'),'FLOAT',ia); an=t.m('ADD',sample(at('ang'),'FLOAT',ia),t.m('MULTIPLY',fr,.8)); phi=rnd(0.,6.2832,seed+4,fi)
        mk=sample(at('mask','FLOAT_COLOR'),'FLOAT_COLOR',i0); wetf=t.n('FunctionNodeSeparateColor',[mk],out=None).outputs[1]
        nz=t.n('ShaderNodeTexNoise',{'Vector':t.n('ShaderNodeCombineXYZ',[t.m('MULTIPLY',fi,3.71),t.m('MULTIPLY',k_,.42 if fly else .5),float(seed)]),'Scale':1.,'Detail':1.},out=1); nz=t.v('SUBTRACT',nz,(.5,.5,.5))
        if not fly:
            an=t.m('ADD',t.m('ADD',an,phi),t.m('MULTIPLY',e,rnd(-1.1,1.1,seed+5,fi))); lift=t.m('MULTIPLY',R_,t.m('ADD',rnd(.80,1.10,seed+6,fi),t.m('MULTIPLY',t.m('MULTIPLY',e,e),rnd(-.12,.42,seed+7,fi))))
            q=t.v('ADD',p,t.v('SCALE',t.v('ADD',t.v('SCALE',n1,t.m('COSINE',an)),t.v('SCALE',b1,t.m('SINE',an))),lift)); q=t.v('ADD',q,t.v('SCALE',nz,.00035)); r0=t.m('MULTIPLY',rnd(.014,.030,seed+8,fi),.001)
        else:
            an=t.m('ADD',an,phi); out=t.v('ADD',t.v('SCALE',n1,t.m('COSINE',an)),t.v('SCALE',b1,t.m('SINE',an))); L_=t.m('MULTIPLY',t.m('POWER',rnd(.10,1.,seed+9,fi),2.6),.0070); L_=t.m('MULTIPLY',t.m('ADD',L_,.0006),t.m('SUBTRACT',1.,t.m('MULTIPLY',wetf,.62)))
            dir_=t.v('NORMALIZE',t.v('ADD',t.v('ADD',out,t.v('SCALE',tg,rnd(-1.3,1.3,seed+10,fi))),t.v('SCALE',t.n('FunctionNodeRandomValue',{'Min':(-1.,-1.,-1.),'Max':(1.,1.,1.),'ID':fi,'Seed':seed+11},data_type='FLOAT_VECTOR'),.5)))
            root=t.v('ADD',p,t.v('SCALE',out,t.m('MULTIPLY',R_,.92))); q=t.v('ADD',root,t.v('SCALE',dir_,t.m('MULTIPLY',L_,e))); q=t.v('ADD',q,t.v('SCALE',nz,t.m('MULTIPLY',L_,t.m('MULTIPLY',e,2.3)))); q=t.v('ADD',q,t.n('ShaderNodeCombineXYZ',[0.,0.,t.m('MULTIPLY',t.m('MULTIPLY',e,e),t.m('MULTIPLY',L_,-.16))]))
            r0=t.m('MULTIPLY',rnd(.010,.022,seed+8,fi),.001)
        g=t.n('GeometryNodeSetPosition',{'Geometry':pc,'Position':q}); g=t.n('GeometryNodeStoreNamedAttribute',{'Geometry':g,'Name':'mask','Value':mk},data_type='FLOAT_COLOR',domain='POINT'); g=t.n('GeometryNodeStoreNamedAttribute',{'Geometry':g,'Name':'radius','Value':t.m('MULTIPLY',r0,t.m('SUBTRACT',1.,t.m('MULTIPLY',e,.55)))},data_type='FLOAT',domain='POINT')
        return mt(g,M_FUZZ)
    lay=fibres(n_lay,4,100,False,kl); fly=fibres(n_fly,6,200,True,kf)

    K=12; hc=34; pc=t.n('GeometryNodePoints',{'Count':K*hc}); fi=t.n('FunctionNodeIntegerMath',[idx,K],operation='DIVIDE_FLOOR'); k_=t.n('FunctionNodeIntegerMath',[idx,K],operation='MODULO')
    nz=t.v('SUBTRACT',t.n('ShaderNodeTexNoise',{'Vector':t.n('ShaderNodeCombineXYZ',[t.m('MULTIPLY',fi,5.13),t.m('MULTIPLY',k_,.33),2.]),'Scale':1.,'Detail':1.},out=1),(.5,.5,.5)); q=t.v('SCALE',t.v('NORMALIZE',nz),t.m('ADD',.72,t.m('MULTIPLY',t.n('FunctionNodeRandomValue',{'Min':0.,'Max':1.,'ID':idx,'Seed':5},data_type='FLOAT'),.38)))
    g=t.n('GeometryNodeSetPosition',{'Geometry':pc,'Position':q}); g=t.n('GeometryNodeStoreNamedAttribute',{'Geometry':g,'Name':'radius','Value':.030},data_type='FLOAT',domain='POINT'); pill=mt(t.n('GeometryNodePointsToCurves',{'Points':g,'Curve Group ID':fi,'Weight':k_}),M_FUZZ)
    core=mt(t.n('GeometryNodeMeshIcoSphere',{'Radius':.78,'Subdivisions':2}),M_WOOL); pill=t.n('GeometryNodeJoinGeometry',[pill]); jn=pill.node; t.t.links.new(core,jn.inputs[0])
    def scatter(k,inst,flat=(1.,1.,1.)):
        rot=t.n('FunctionNodeAlignRotationToVector',{'Vector':nrm()},axis='Z'); rot=t.n('FunctionNodeRotateRotation',{'Rotation':rot,'Rotate By':t.n('FunctionNodeAxisAngleToRotation',{'Axis':(0.,0.,1.),'Angle':at('ang')})},rotation_space='LOCAL')
        return t.n('GeometryNodeInstanceOnPoints',{'Points':t.n('GeometryNodeMeshToPoints',{'Mesh':geo,'Selection':sel(k)}),'Instance':inst,'Rotation':rot,'Scale':t.v('SCALE',flat,at('size'))})
    obj=lambda o_:t.n('GeometryNodeObjectInfo',{'Object':o_},out='Geometry')
    parts=[ply,lay,fly,scatter(1,pill,(1.,.85,.75)),scatter(2,obj(SALT)),scatter(3,obj(BEAD)),scatter(4,obj(SCALE),(10.5,10.5,10.5))]
    def join(g):
        j=t.n('GeometryNodeJoinGeometry',[g[0]],out=None)
        for x in g[1:]: t.t.links.new(x,j.inputs[0])
        return j.outputs[0]
    hair=join(parts[:3]); rr_=t.n('GeometryNodeFieldOnDomain',{'Value':t.n('GeometryNodeInputRadius')},data_type='FLOAT',domain='CURVE')
    hair=t.n('GeometryNodeSetMaterial',{'Geometry':hair,'Selection':t.m('GREATER_THAN',rr_,.00006),'Material':M_WOOL})
    t.n('NodeGroupOutput',[join([hair]+parts[3:])],out=None); return ng
NG=tree_('HAT_KNIT',430000,95000)
def add_mod(ob,ng):
    md=ob.modifiers.new('KNIT','NODES'); md.node_group=ng; ident=next(i.identifier for i in ng.interface.items_tree if i.name=='Settle')
    f=ob.driver_add(f'modifiers["KNIT"].properties.inputs.{ident}.value').driver; f.type='AVERAGE'; v=f.variables.new(); v.type='SINGLE_PROP'; v.targets[0].id_type='KEY'; v.targets[0].id=ob.data.shape_keys; v.targets[0].data_path='key_blocks["Settle"].value'; return md
add_mod(o,NG); m.materials.append(M_WOOL); m.materials.append(M_FUZZ)
