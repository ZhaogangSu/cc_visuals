"""render script"""
import bpy,math,os
import numpy as np
from mathutils import Vector,Matrix
import dress14 as D
O=bpy.data.objects;PRE='AIR_';DIR=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'props','air14')
SHUT=1/48;G=9.81

def _name(s):return PRE+s
def _keep(s):
    s=bpy.context.scene.cycles;s.transparent_max_bounces=max(s.transparent_max_bounces,24)
def _link(name,data,parent=None):
    c=bpy.data.collections.get('空气14')
    if not c:c=bpy.data.collections.new('空气14');bpy.context.scene.collection.children.link(c)
    o=O.new(_name(name),data);c.objects.link(o);o.parent=parent;return o
def _group(name):
    g=bpy.data.node_groups.new(_name(name),'GeometryNodeTree')
    for io in('INPUT','OUTPUT'):g.interface.new_socket('G',in_out=io,socket_type='NodeSocketGeometry')
    return g,D._T(g)
def _value(g,t,name,F,V,const=False):
    """render script"""
    s=t.n('ShaderNodeValue');n=t.last;n.name=name;D._curve(g,f'nodes["{name}"].outputs[0].default_value',0,F,V,const);return s
def _sc(t,v,f):
    s=t.v('SCALE',v);k=s.node.inputs['Scale']
    if isinstance(f,(int,float)):k.default_value=f
    else:t.t.links.new(f,k)
    return s
def _at(t,name,ty='FLOAT'):return t.n('GeometryNodeInputNamedAttribute',{'Name':name},data_type=ty)
def _store(t,geo,name,val):return t.n('GeometryNodeStoreNamedAttribute',{'Geometry':geo,'Name':name,'Value':val},data_type='FLOAT',domain='POINT')
def _drop(t,geo,keep):
    """render script"""
    return t.n('GeometryNodeDeleteGeometry',{'Geometry':geo,'Selection':t.n('FunctionNodeCompare',{0:keep,1:1e-4},data_type='FLOAT',operation='LESS_THAN')},domain='POINT',mode='ALL')
def _finish(ob,g,geo):
    o=g.nodes.new('NodeGroupOutput');g.links.new(geo,o.inputs[0]);m=ob.modifiers.new('空气','NODES');m.node_group=g;return ob
def _merge(tmpl,kind,size):
    """render script"""
    TV=np.stack([v for v,_ in tmpl]);TF=np.stack([f for _,f in tmpl]);n=len(kind);k=TV.shape[1];s=np.asarray(size,float)
    return (TV[kind]*s[:,None,None]).reshape(-1,3),(TF[kind]+np.arange(n)[:,None,None]*k).reshape(-1,TF.shape[2]),k
def _smear(t,off,vel,size,v_scale):
    """render script"""
    sm=_sc(t,vel,v_scale);L=t.v('LENGTH',sm,out=1);u=t.v('NORMALIZE',sm);a=t.m('DIVIDE',t.v('DOT_PRODUCT',off,u,out=1),t.m('MAXIMUM',size,1e-5));a=t.m('MINIMUM',t.m('MAXIMUM',a,-1.),1.)
    return t.v('ADD',off,_sc(t,u,t.m('MULTIPLY',a,t.m('MULTIPLY',L,.5)))),t.m('DIVIDE',size,t.m('ADD',size,t.m('MULTIPLY',L,.30)))
def _aim(d):
    """render script"""
    x=Vector(d).normalized();up=Vector((0,0,1)) if abs(x.z)<.98 else Vector((0,1,0));y=up.cross(x).normalized();return Matrix((x,y,x.cross(y))).transposed()
def _unit(r,n):
    v=r.normal(0,1,(n,3));return v/np.linalg.norm(v,axis=1)[:,None]

def _m_flake(t):
    al=t.attr('al');n=t.pos();nz=t.noise(n,900.,2.);b=t.bump(nz,.35,.0006)
    c=(.90,.93,.97,1);s=t.n('ShaderNodeMixShader',{0:.42,1:t.n('ShaderNodeBsdfDiffuse',{'Color':c,'Normal':b}),2:t.n('ShaderNodeBsdfTranslucent',{'Color':c})})
    s=t.n('ShaderNodeMixShader',{0:.10,1:s,2:t.n('ShaderNodeBsdfGlossy',{'Color':(1,1,1,1),'Roughness':.22})});return t.n('ShaderNodeMixShader',{0:al,1:t.n('ShaderNodeBsdfTransparent'),2:s})
def _m_drop(t):
    """render script"""
    al=t.attr('al');s=t.n('ShaderNodeMixShader',{0:.45,1:t.n('ShaderNodeBsdfTranslucent',{'Color':(.86,.92,.96,1)}),2:t.n('ShaderNodeBsdfGlossy',{'Color':(1,1,1,1),'Roughness':.12})});return t.n('ShaderNodeMixShader',{0:al,1:t.n('ShaderNodeBsdfTransparent'),2:s})
def _m_core(t):
    """render script"""
    p=t.attr('q',1);a=t.noise(p,3.2,6.,.62);b=t.noise(p,11.,4.,.6);al=t.attr('al');h=t.m('ADD',t.m('MULTIPLY',a,.7),t.m('MULTIPLY',b,.3));cut=t.r(t.m('ADD',h,al),.92,1.06);bu=t.bump(h,.9,.03)
    c=t.mix(t.r(b,.35,.65),(.45,.52,.56,1),(.86,.90,.93,1));s=t.n('ShaderNodeMixShader',{0:.55,1:t.n('ShaderNodeBsdfDiffuse',{'Color':c,'Normal':bu}),2:t.n('ShaderNodeBsdfTranslucent',{'Color':c,'Normal':bu})})
    fr=t.n('ShaderNodeFresnel',{'IOR':1.33,'Normal':bu});s=t.n('ShaderNodeMixShader',{0:t.m('ADD',fr,.05),1:s,2:t.n('ShaderNodeBsdfGlossy',{'Color':(1,1,1,1),'Roughness':.10,'Normal':bu})});return t.n('ShaderNodeMixShader',{0:cut,1:t.n('ShaderNodeBsdfTransparent'),2:s})
def _m_ice(t):
    p=t.pos();n=t.noise(p,260.,3.);return t.bsdf(Base_Color=(.80,.86,.90,1),Roughness=t.r(n,.3,.7,.04,.20),Transmission_Weight=.75,IOR=1.31,Normal=t.bump(n,.25,.0008))
def _m_glaze(t):
    p=t.pos();n=t.noise(p,38.,5.);k=t.attr('al');a=t.r(t.m('ADD',n,t.m('MULTIPLY',k,.55)),.62,.80);b=t.bump(n,.5,.002)
    return t.n('ShaderNodeMixShader',{0:t.m('MULTIPLY',a,.55),1:t.n('ShaderNodeBsdfTransparent'),2:t.n('ShaderNodeBsdfGlossy',{'Color':(.9,.95,1,1),'Roughness':.09,'Normal':b})})
def _mat(name,build):
    m=bpy.data.materials.get(_name(name))
    if m:return m
    m=bpy.data.materials.new(_name(name))
    try:m.use_nodes=True
    except Exception:pass
    m.node_tree.nodes.clear();t=D._T(m.node_tree);t.out(build(t));return m
def _vapour(name,F,L,color=(.93,.95,.98),aniso=.45):
    """render script"""
    m=bpy.data.materials.new(_name(name))
    try:m.use_nodes=True
    except Exception:pass
    m.node_tree.nodes.clear();t=D._T(m.node_tree);k=_value(m.node_tree,t,'浓淡',F,L);d=t.m('MULTIPLY',t.attr('density'),k);sh=t.n('ShaderNodeVolumeScatter',{'Color':(*color,1),'Density':d,'Anisotropy':aniso});m.node_tree.links.new(sh,m.node_tree.nodes.new('ShaderNodeOutputMaterial').inputs['Volume']);return m

_LEN={}
def _count(kind):
    if kind not in _LEN:
        d=os.path.join(DIR,kind);_LEN[kind]=len([p for p in os.listdir(d) if p.endswith('.vdb')]) if os.path.isdir(d) else 0
        if not _LEN[kind]:print('air14: 没有',d,'，先跑 props/src/air14_bake.py')
    return _LEN[kind]
def _clip(name,kind,index,level,frames,parent=None,sigma=10.,aniso=.45,color=(.93,.95,.98)):
    """render script"""
    F=np.arange(0,frames+2);on=(np.asarray(index)>0)&(np.asarray(level)>1e-3);me=bpy.data.meshes.new(_name(name));ob=_link(name,me,parent);m=_vapour(name,F,np.asarray(level,float)*sigma,color,aniso);me.materials.append(m)
    g,t=_group(name);i=_value(g,t,'第几个',F,np.maximum(index,1),True);s=t.n('FunctionNodeValueToString',{0:i});j=t.n('GeometryNodeStringJoin');J=t.last
    for x in(t.n('FunctionNodeInputString',None,0,string='.vdb'),s,t.n('FunctionNodeInputString',None,0,string=os.path.join(DIR,kind,kind+'_'))):g.links.new(x,J.inputs['Strings'])
    v=t.n('GeometryNodeImportVDB',{0:j});_finish(ob,g,t.n('GeometryNodeSetMaterial',{'Geometry':v,'Material':m}))
    k=np.flatnonzero(np.diff(on.astype(int)))+1;K=np.unique(np.concatenate([[0],k]));D._curve(ob,'hide_render',0,F[K],(~on[K]).astype(float),True);D._curve(ob,'hide_viewport',0,F[K],(~on[K]).astype(float),True)
    ob.visible_shadow=False;return ob
def _loop(kind,name,loc,dirn,frames,start,speed,density,size,level,parent,seed,sigma,aniso=.45):
    n=_count(kind)
    if not n or density<=0:return None
    F,T=D._clock(speed,frames);r=np.random.default_rng(seed);ph=int(r.integers(0,n));lv=D._fn(level);L=np.array([max(0.,lv(int(f))) for f in F])*density
    if start is not None:t0=T[min(int(start),len(T)-1)];L*=D._ss(T-t0,0,.9)
    ob=_clip(f'{name}_{seed}',kind,1+(np.floor(T*30+1e-4).astype(int)+ph)%n,L,frames,parent,sigma/size,aniso);d=Vector(dirn);ob.matrix_basis=Matrix.Translation(loc)@_aim((d.x,d.y,0) if kind in('steam','creep','wake') and abs(d.x)+abs(d.y)>1e-4 else d).to_4x4()@Matrix.Diagonal((size,size*(1 if r.random()<.5 else -1),size,1));return ob
def steam(loc,frames,dirn=(1,0,0),start=None,speed=1.,density=1.,size=1.,level=1.,parent=None,seed=1):return _loop('steam','水汽',loc,dirn,frames,start,speed,density,size,level,parent,seed,3.2)
def exhaust(loc,dirn,frames,start=None,speed=1.,density=1.,size=1.,level=1.,parent=None,seed=1):return _loop('exhaust','尾气',loc,dirn,frames,start,speed,density,size,level,parent,seed,4.)
def underbody(loc,dirn,frames,start=None,speed=1.,density=1.,size=1.,level=1.,parent=None,seed=1):return _loop('creep','车底汽',loc,dirn,frames,start,speed,density,size,level,parent,seed,2.6)
def breath(loc,dirn,start,every=60,count=1,frames=None,speed=1.,density=1.,size=1.,parent=None,seed=1):
    N=frames or bpy.context.scene.frame_end;kinds=[k for k in('breath1','breath2') if _count(k)];res=[]
    if not kinds or density<=0:return res
    F,T=D._clock(speed,N);n=min(_count(k) for k in kinds);every=max(1,every);m=max(1,min(count,math.ceil((n+1)/every)));r=np.random.default_rng(seed*31+7);R=_aim(dirn)
    B=[(start+j*every,r.uniform(0,6.28),r.uniform(.88,1.12),r.uniform(.75,1.1),Vector(r.normal(0,.09,3))) for j in range(count)]
    for q in range(m):
        ix=np.zeros(len(F),int);lv=np.zeros(len(F));mine=B[q::m];ob=None;kind=kinds[q%len(kinds)];Rk=[]
        for f0,roll,s,l,dv in mine:
            if f0>N:continue
            a=np.floor((T-T[int(max(0,f0))])*30+1e-4).astype(int)+1+(0 if f0>=0 else -int(f0));k=(F>=f0)&(a>=1)&(a<=n);ix[k]=a[k];lv[k]=l*density;Rk.append((max(0,f0),roll,s,dv))
        if not Rk:continue
        ob=_clip(f'哈气_{seed}_{q}',kind,ix,lv,N,parent,11./size,.55);ob.location=loc;ob.rotation_mode='QUATERNION';K=[k[0] for k in Rk]

        Q=[(_aim(Vector(R.col[0])+dv)@Matrix.Rotation(.5*math.sin(ro),3,'X')).to_quaternion() for _,ro,_,dv in Rk]
        for i in range(4):D._curve(ob,'rotation_quaternion',i,K,[x[i] for x in Q],True)
        for i in range(3):D._curve(ob,'scale',i,K,[size*s*((-1 if math.cos(ro)<0 else 1) if i==1 else 1) for _,ro,s,_ in Rk],True)
        res.append(ob)
    return res

def _dendrite(r,arms=6):
    """render script"""
    V=[];F=[]
    for a in range(arms):
        an=a*math.pi/3+r.normal(0,.05);L=r.uniform(.75,1.);c,s=math.cos(an),math.sin(an);w=.075
        def pt(x,y):return (c*x-s*y,s*x+c*y,r.uniform(-.03,.03))
        o=len(V);V+=[pt(0,-w),pt(L,0),pt(0,w)];F.append((o,o+1,o+2))
        for u,l in((.38,.40),(.66,.26)):
            for sd in(1,-1):
                if u>.5 and sd<0:continue
                o=len(V);x0=L*u;V+=[pt(x0-.05,0),pt(x0+l*.6,sd*l),pt(x0+.09,0)];F.append((o,o+1,o+2))
    return np.array(V),np.array(F)
def _aggregate(r,n):
    """render script"""
    V=[];F=[];o=0;c=np.zeros(3)
    for i in range(n):
        v,f=_dendrite(r);R=D._rot(r,1,1.1)[0];c=c*.55+r.normal(0,.42,3)*(i>0);v=v@R.T*r.uniform(.45,.85)+c;V.append(v);F.append(f+o);o+=len(v)
    V=np.concatenate(V);V-=V.mean(0);return V/np.percentile(np.linalg.norm(V,axis=1),97),np.concatenate(F)
def _chip(r):
    """render script"""
    V=[];F=[]
    for q in range(2):
        R=D._rot(r,1)[0];o=len(V);an=np.arange(6)*math.pi/3+r.uniform(-.25,.25,6);w=np.where(np.arange(6)%2,r.uniform(.35,.6),1.)*r.uniform(.7,1.,6);P=np.stack([np.cos(an)*w,np.sin(an)*w,0*an],-1)@R.T+r.normal(0,.12,3);V+=list(P);F+=[(o,o+1,o+2),(o,o+2,o+3),(o,o+3,o+4),(o,o+4,o+5)]
    return np.array(V),np.array(F)
LAYERS={
 'near':((.18,2.2),   900,  (.0022,.0060),  2.7),
 'mid': ((2.0,9.),   9000,  (.0024,.0062), 10.5),
 'far': ((8.,28.),  30000,  (.0045,.0085), 32.)}
def snowfall(frames,cam,layers=('near','mid','far'),speed=1.,amount=1.,wind=(.35,-.2),seed=1,avoid=(),gust=.75,size=1.):
    r=np.random.default_rng(seed);_keep(0);A={k:[] for k in('c','ax','w','ph','vt','box','d0','d1','rs','sz')};VV=[];FF=[];o=0;lay=(layers,) if isinstance(layers,str) else layers
    for l in lay:
        (a,b),n,(s0,s1),L=LAYERS[l];n=max(1,int(n*amount));tm=[_aggregate(r,5) for _ in range(9)] if l=='near' else [_chip(r) for _ in range(12)] if l=='mid' else [(np.array([(-1,-.5,0),(.2,-1,.3),(1,.4,0),(-.3,1,-.2)])*.8,np.array([(0,1,2),(0,2,3)]))]
        u=r.random(n);sz=(s0+(s1-s0)*u**2.2)*size;V,F,k=_merge(tm,r.integers(0,len(tm),n),sz);rep=lambda x:np.repeat(np.asarray(x,np.float32),k,0)
        q=dict(c=r.random((n,3))*L,ax=_unit(r,n),w=r.uniform(1.,4.2,n)*r.choice((-1,1),n),ph=r.uniform(0,6.28,n),vt=.8+.7*np.clip(u**.6+r.normal(0,.12,n),0,1),box=np.full(n,L),d0=np.full(n,a),d1=np.full(n,b),rs=r.random(n),sz=sz)
        for i in A:A[i].append(rep(q[i]))
        VV.append(V);FF.append(F+o);o+=len(V)
    A={k:np.concatenate(v) for k,v in A.items()};me=D._mesh('雪',np.concatenate(VV),np.concatenate(FF),_mat('雪花',_m_flake),smooth=False,attrs={k:('FLOAT_VECTOR' if v.ndim==2 else 'FLOAT',v) for k,v in A.items()});ob=_link(f'雪_{seed}',me)
    g,t=_group(f'雪_{seed}');Fr,T=D._clock(speed,frames);sp=D._fn(speed);T_=_value(g,t,'钟',Fr,T+40.);S_=_value(g,t,'快门',Fr,[abs(sp(int(f)))*SHUT for f in Fr])
    gi=t.n('NodeGroupInput');at=lambda n:_at(t,n);vt=at('vt');ph=at('ph');w=at('w');box=at('box');sz=at('sz');rs=at('rs')
    ci=t.n('GeometryNodeObjectInfo',{0:cam},transform_space='ORIGINAL');CN=t.last;cp=CN.outputs['Location'];cr=CN.outputs['Rotation']
    ax=lambda v:t.n('ShaderNodeVectorRotate',{'Vector':v,'Rotation':cr},rotation_type='EULER_XYZ')
    fw=ax((0,0,-1));rt=ax((1,0,0));up=ax((0,1,0))

    vel=t.n('ShaderNodeCombineXYZ',{0:wind[0],1:wind[1],2:t.m('MULTIPLY',vt,-1.)});p=t.v('ADD',_at(t,'c','FLOAT_VECTOR'),_sc(t,vel,T_));mid=t.v('ADD',cp,_sc(t,fw,t.m('MULTIPLY',box,.44)))
    hb=t.n('ShaderNodeCombineXYZ',{0:t.m('MULTIPLY',box,.5),1:t.m('MULTIPLY',box,.5),2:t.m('MULTIPLY',box,.5)});p=t.v('WRAP',p,t.v('ADD',mid,hb));g.links.new(t.v('SUBTRACT',mid,hb),p.node.inputs[2])

    def eddy(k,e,am,om):return _sc(t,e,t.m('MULTIPLY',t.m('SINE',t.m('ADD',t.v('DOT_PRODUCT',p,k,out=1),t.m('MULTIPLY',T_,om))),am))
    d=t.v('ADD',eddy((1.1,.9,1.0),(.7,-.75,-.095),.17,1.1),eddy((-.8,1.5,.9),(.82,.52,-.14),.13,-1.5));d=t.v('ADD',d,eddy((3.8,-2.6,4.2),(.45,.88,.137),.045,2.6));d=t.v('ADD',d,eddy((1.7,.4,-2.2),(.66,.55,.61),.10,1.9))
    fl=t.m('ADD',t.m('MULTIPLY',T_,w),ph);sw=t.n('ShaderNodeCombineXYZ',{0:t.m('MULTIPLY',t.m('SINE',fl),.022),1:t.m('MULTIPLY',t.m('COSINE',t.m('MULTIPLY',fl,.83)),.022),2:t.m('MULTIPLY',t.m('SINE',t.m('MULTIPLY',fl,2.)),.006)});p=t.v('ADD',t.v('ADD',p,d),sw)

    c=bpy.data.cameras[cam.data.name];L0=c.lens;ad=c.animation_data
    if ad and ad.action:
        from bpy_extras import anim_utils
        for ly in ad.action.layers:
            for st in ly.strips:
                for bg in st.channelbags:
                    for fc in bg.fcurves:
                        if fc.data_path=='lens':L0=min(k.co[1] for k in fc.keyframe_points)
    R_=bpy.context.scene.render;tx=c.sensor_width/2/L0;ty=tx*R_.resolution_y/R_.resolution_x
    q=t.v('SUBTRACT',p,cp);z=t.v('DOT_PRODUCT',q,fw,out=1);hx=t.m('ABSOLUTE',t.v('DOT_PRODUCT',q,rt,out=1));hy=t.m('ABSOLUTE',t.v('DOT_PRODUCT',q,up,out=1));mg=.05
    k=t.m('MULTIPLY',t.r(t.m('SUBTRACT',t.m('ADD',t.m('MULTIPLY',z,tx*1.06),mg),hx),0.,.03),t.r(t.m('SUBTRACT',t.m('ADD',t.m('MULTIPLY',z,ty*1.06),mg),hy),0.,.03))

    e0,e1=at('d0'),at('d1');j=t.m('ADD',.86,t.m('MULTIPLY',rs,.28));k=t.m('MULTIPLY',k,t.m('MULTIPLY',t.m('GREATER_THAN',z,t.m('MULTIPLY',e0,j)),t.m('LESS_THAN',z,t.m('MULTIPLY',e1,j))))

    if gust>0:
        nz=t.noise(t.v('SUBTRACT',p,_sc(t,(wind[0]*2.2,wind[1]*2.2,-.7),T_)),.42,2.,.55);den=t.r(nz,.36,.66,1.-gust,1.);k=t.m('MULTIPLY',k,t.r(t.m('SUBTRACT',den,rs),-.02,.05))
    for b in(avoid if not isinstance(avoid,str) else [avoid]):
        if b=='hearse':b=((-1.05,.95,.25),(.65,5.8,1.98))
        pp=p
        if len(b)==3:t.n('GeometryNodeObjectInfo',{0:b[0]},transform_space='ORIGINAL');pp=t.n('FunctionNodeTransformPoint',{0:p,1:t.n('FunctionNodeInvertMatrix',{0:t.last.outputs['Transform']})});b=b[1:]
        lo,hi=np.minimum(b[0],b[1]).astype(float),np.maximum(b[0],b[1]).astype(float);x=t.v('SUBTRACT',t.v('ABSOLUTE',t.v('SUBTRACT',pp,tuple((lo+hi)/2))),tuple((hi-lo)/2));s=t.n('ShaderNodeSeparateXYZ',{0:x}).node;k=t.m('MULTIPLY',k,t.r(t.m('MAXIMUM',s.outputs[0],t.m('MAXIMUM',s.outputs[1],s.outputs[2])),0.,.04))
    off=t.n('ShaderNodeVectorRotate',{'Vector':t.n('GeometryNodeInputPosition'),'Axis':_at(t,'ax','FLOAT_VECTOR'),'Angle':fl},rotation_type='AXIS_ANGLE');off,al=_smear(t,off,vel,sz,S_)

    geo=_store(t,_store(t,gi,'k',k),'al',al);geo=t.n('GeometryNodeSetPosition',{'Geometry':geo,'Position':t.v('ADD',p,_sc(t,off,k))})
    ob.visible_shadow=False;return _finish(ob,g,_drop(t,geo,at('k')))

def _octa():return np.array([(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)],float),np.array([(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)])
def _blob(r,sub=1,rag=.3):
    V,F=D._ico(sub);V=V*(1+rag*np.sin(V@r.normal(0,3,(3,1))+r.uniform(0,6)));V=V*r.uniform(.6,1.15,3);return V,F
def _membrane(r,n=5):
    """render script"""
    x,y=np.meshgrid(np.linspace(-1,1,n),np.linspace(-1,1,n));q=np.hypot(x,y);a=np.arctan2(y,x);w=1+.38*np.sin(a*3+r.uniform(0,6))+.22*np.sin(a*5+r.uniform(0,6));V=np.stack([x*w*.95,y*w*r.uniform(.35,.6),.45*np.sin(x*r.uniform(1,3)+r.uniform(0,6))+.3*np.sin(y*3+r.uniform(0,6))],-1).reshape(-1,3);f=D._grid(n,n);return V/1.3,np.concatenate([f[:,[0,1,2]],f[:,[0,2,3]]])
def _ballistic(name,tmpl,kind,p0,v0,k,tb,life,size,Fr,T,spd,mat,period=0.,t_on=0.,t_off=1e6,wind=(0,0),g=G,parent=None,spin=3.,smear=1.,seed=1,delay=None):
    """render script"""
    n=len(p0);r=np.random.default_rng(seed+99);V,F,c=_merge(tmpl,kind,size);rep=lambda x:np.repeat(np.asarray(x,np.float32),c,0);k=np.asarray(k,float);vT=np.stack([np.full(n,wind[0]),np.full(n,wind[1]),-g/k],-1)
    me=D._mesh(name,V,F,mat,attrs={'p0':('FLOAT_VECTOR',rep(p0)),'s0':('FLOAT',rep(np.zeros(n) if delay is None else delay)),'dv':('FLOAT_VECTOR',rep(v0-vT)),'vT':('FLOAT_VECTOR',rep(vT)),'ax':('FLOAT_VECTOR',rep(_unit(r,n))),'kk':('FLOAT',rep(k)),'tb':('FLOAT',rep(tb)),'lf':('FLOAT',rep(life)),'w':('FLOAT',rep(r.normal(0,spin,n))),'sz':('FLOAT',rep(size))})
    ob=_link(name,me,parent);gr,t=_group(name);T_=_value(gr,t,'钟',Fr,T);S_=_value(gr,t,'快门',Fr,np.abs(spd)*SHUT*smear);at=lambda q,v=False:_at(t,q,'FLOAT_VECTOR' if v else 'FLOAT')
    gi=t.n('NodeGroupInput');tb=at('tb');kk=at('kk');sz=at('sz');lf=at('lf');a=t.m('SUBTRACT',T_,tb)
    if period:a=t.m('FLOORED_MODULO',a,period)
    born=t.m('SUBTRACT',t.m('SUBTRACT',T_,a),at('s0'));ok=t.m('MULTIPLY',t.m('MULTIPLY',t.m('LESS_THAN',a,lf),t.m('GREATER_THAN',a,-1e-5)),t.m('MULTIPLY',t.m('GREATER_THAN',born,t_on-1e-4),t.m('LESS_THAN',born,t_off)))
    e=t.m('EXPONENT',t.m('MULTIPLY',t.m('MULTIPLY',kk,a),-1.));dv=at('dv',1);vT_=at('vT',1);p=t.v('ADD',at('p0',1),t.v('ADD',_sc(t,dv,t.m('DIVIDE',t.m('SUBTRACT',1.,e),kk)),_sc(t,vT_,a)));vel=t.v('ADD',_sc(t,dv,e),vT_)
    off=t.n('ShaderNodeVectorRotate',{'Vector':t.n('GeometryNodeInputPosition'),'Axis':at('ax',1),'Angle':t.m('MULTIPLY',a,at('w'))},rotation_type='AXIS_ANGLE');off,al=_smear(t,off,vel,sz,S_);f=t.r(t.m('SUBTRACT',lf,a),0.,.06)
    geo=_store(t,_store(t,gi,'k',ok),'al',t.m('MULTIPLY',al,f));geo=t.n('GeometryNodeSetPosition',{'Geometry':geo,'Position':t.v('ADD',p,off)});ob.visible_shadow=False;return _finish(ob,gr,_drop(t,geo,at('k')))
def _vterm(d):
    """render script"""
    return np.interp(np.asarray(d)*1000,(.1,.3,.5,1.,1.5,2.,3.,4.,5.,8.),(.27,1.17,2.06,4.03,5.41,6.49,8.06,8.83,9.09,9.17))

def wheel_spray(path,dirn,frames,level=1.,speed=1.,grains=3500,density=1.,size=1.,seed=1):
    pt=path if callable(path) else (lambda f:path);lv=D._fn(level);Fr,T=D._clock(speed,frames);sp=np.array([D._fn(speed)(int(f)) for f in Fr]);r=np.random.default_rng(seed);P=np.array([pt(int(f)) for f in Fr],float);L=np.array([max(0.,min(1.5,lv(int(f)))) for f in Fr]);R=np.array(_aim((dirn[0],dirn[1],0)));res=[]

    S=np.zeros(len(L));x=L[0]
    for i,l in enumerate(L):x=l if l>x else x+(l-x)*.07*min(1.,abs(sp[i]));S[i]=x
    if density>0 and _count('wake'):
        n=_count('wake');ob=_clip(f'雪粉雾_{seed}','wake',1+(np.floor(T*30+1e-4).astype(int)+7*seed)%n,S*density,frames,None,2.4/size,.40);v=np.gradient(P@R[:,0]);v=np.clip(-v*30,0,9);st=1+v*.16
        for i in range(3):D._curve(ob,'location',i,Fr,P[:,i])
        ob.rotation_euler=_aim((dirn[0],dirn[1],0)).to_euler();q=size*(.55+.45*np.clip(S,0,1))
        for i in range(3):D._curve(ob,'scale',i,Fr,q*(st if i==0 else 1.))
        res.append(ob)
    if grains and L.max()>0:
        w=L*np.maximum(np.abs(sp),.0);w/=max(w.sum(),1e-9);f=r.choice(len(Fr),grains,p=w)+r.random(grains);tb=np.interp(f,Fr,T);l=np.interp(f,Fr,L);p=np.stack([np.interp(f,Fr,P[:,i]) for i in range(3)],-1)

        th=np.abs(r.normal(.34,.24,grains));ph=r.normal(0,.20,grains);v=(1.6+4.6*r.random(grains)**.7)*(.45+.55*l);V=np.stack([v*np.cos(th)*np.cos(ph),v*np.sin(ph),v*np.sin(th)],-1)@R.T;d=.0008+.0045*r.random(grains)**4;k=G/(.7+2.2*(d/.005)**.5)
        p=p+np.stack([r.uniform(-.06,.08,grains),r.normal(0,.08,grains),r.uniform(.01,.10,grains)],-1)@R.T;a=np.linspace(0,1.8,60)[None];z=p[:,2:]+(V[:,2:]+G/k[:,None])*(1-np.exp(-k[:,None]*a))/k[:,None]-G/k[:,None]*a;z0=np.interp(f,Fr,P[:,2])[:,None];hit=z<z0;life=np.where(hit.any(1),a[0][hit.argmax(1)],1.8)+.01
        tm=[_blob(r,1,.35) for _ in range(6)];res.append(_ballistic(f'雪粒_{seed}',tm,r.integers(0,6,grains),p,V,k,tb,life,d*.5*size,Fr,T,sp,_mat('雪花',_m_flake),seed=seed))
    return res

def _launch(h,k):
    """render script"""
    lo,hi=0.,80.
    for _ in range(60):
        v=(lo+hi)/2;top=v/k-G/k**2*math.log(1+k*v/G);lo,hi=(v,hi) if top<h else (lo,v)
    return v
def hydrant_jet(origin,start,frames,dirn=(-.12,-.09,1),height=9.,speed=1.,drops=9000,density=1.,stop=None,seed=1):
    r=np.random.default_rng(seed);org=np.array(origin,float);d=np.array(dirn,float);d/=np.linalg.norm(d);K=.14;v0=_launch(height/d[2],K);Fr,T=D._clock(speed,frames);sp=np.array([D._fn(speed)(int(f)) for f in Fr]);t0=T[min(int(start),len(T)-1)];t1=T[min(int(stop),len(T)-1)] if stop else 1e6;res={}
    ux=np.cross(d,(0,1,0));ux/=np.linalg.norm(ux);uy=np.cross(d,ux);wind=(.7,-.4)
    def core(s):
        s=np.asarray(s,float)[:,None];e=np.exp(-K*s);vT=np.array([0,0,-G/K]);return org+(d*v0-vT)*(1-e)/K+vT*s,(d*v0-vT)*e+vT
    TOP=math.log(1+K*v0*d[2]/G)/K

    nu,nh=28,150;u=np.linspace(0,2*math.pi,nu+1)[:-1];s=np.linspace(0,TOP*.97,nh)**1.0;C,VV=core(s);uu,ss=np.meshgrid(u,s);rad=.033+.052*(s/TOP)**.8+.13*(s/TOP)**2.5
    P=C[:,None]+rad[:,None,None]*(np.cos(uu)[...,None]*ux+np.sin(uu)[...,None]*uy);i=np.arange(nu*nh).reshape(nh,nu);F=np.stack([i[:-1],np.roll(i,-1,1)[:-1],np.roll(i,-1,1)[1:],i[1:]],-1).reshape(-1,4)
    me=D._mesh('水柱芯',P.reshape(-1,3),F,_mat('水柱芯',_m_core),attrs={'s':('FLOAT',ss.ravel()),'n':('FLOAT_VECTOR',(np.cos(uu)[...,None]*ux+np.sin(uu)[...,None]*uy).reshape(-1,3)),'rd':('FLOAT',np.repeat(rad,nu))});ob=_link(f'水柱芯_{seed}',me);g,t=_group('水柱芯');T_=_value(g,t,'钟',Fr,T-t0);gi=t.n('NodeGroupInput');s_=_at(t,'s');rd=_at(t,'rd');em=t.m('SUBTRACT',T_,s_)
    lab=t.v('ADD',_sc(t,_at(t,'n','FLOAT_VECTOR'),.55),t.n('ShaderNodeCombineXYZ',{2:t.m('MULTIPLY',em,9.)}));n1=t.m('SUBTRACT',t.noise(lab,1.2,4.,.6),.5);n2=t.m('SUBTRACT',t.noise(lab,4.5,3.,.6),.5);grow=t.r(s_,.02,1.,.25,2.6,False)
    sway=lambda q:t.m('MULTIPLY',t.m('SUBTRACT',t.noise(t.n('ShaderNodeCombineXYZ',{0:q,2:em}),1.7,2.),.5),t.m('MULTIPLY',s_,.62));pos=t.v('ADD',t.n('GeometryNodeInputPosition'),t.v('ADD',_sc(t,_at(t,'n','FLOAT_VECTOR'),t.m('MULTIPLY',t.m('MULTIPLY',rd,grow),t.m('ADD',t.m('MULTIPLY',n1,1.7),t.m('MULTIPLY',n2,.9)))),t.v('ADD',_sc(t,tuple(ux),sway(3.)),_sc(t,tuple(uy),sway(11.)))))
    al=t.m('MULTIPLY',t.r(s_,TOP*.12,TOP*.92,1.,.18,False),t.r(em,0.,.05));al=t.m('ADD',al,t.m('MULTIPLY',t.m('LESS_THAN',em,.45),t.m('MULTIPLY',n1,1.1)));alive=t.m('MULTIPLY',t.m('GREATER_THAN',em,0.),t.m('LESS_THAN',em,t1-t0));geo=_store(t,gi,'k',alive);geo=t.n('GeometryNodeSetPosition',{'Geometry':geo,'Position':pos});geo=_store(t,geo,'al',al)
    geo=t.n('GeometryNodeStoreNamedAttribute',{'Geometry':geo,'Name':'q','Value':lab},data_type='FLOAT_VECTOR',domain='POINT');res['core']=_finish(ob,g,_drop(t,geo,_at(t,'k')))

    def shed(n,smax,spread,dmin,dmax,pw):
        s=np.sort(r.uniform(.03,smax,n));P,V=core(s);a=r.uniform(0,6.28,n);o=np.cos(a)[:,None]*ux+np.sin(a)[:,None]*uy;q=(.03+.06*(s/TOP)+.12*(s/TOP)**2.5)[:,None];jig=np.interp(s,(0,TOP),(.3,1.))[:,None];V=V*r.uniform(.80,1.03,(n,1))+o*np.abs(r.normal(0,spread,(n,1)))*jig+r.normal(0,spread*.3,(n,3));return s,P+o*q,V,dmin+(dmax-dmin)*r.random(n)**pw
    def fall(P,V,k):
        a=np.linspace(0,4.5,120)[None];vt=G/k[:,None];z=P[:,2:]+(V[:,2:]+vt)*(1-np.exp(-k[:,None]*a))/k[:,None]-vt*a;h=z<.03;return np.where(h.any(1),a[0][h.argmax(1)],4.5)
    n=max(40,drops//12);s,P,V,z=shed(n,TOP*.85,.55,.022,.085,2.);k=np.full(n,.35);per=1.1;tb=t0+r.uniform(0,per,n);life=np.minimum(r.uniform(.12,.42,n),fall(P,V,k));tm=[_membrane(r) for _ in range(10)]
    res['sheets']=_ballistic(f'水片_{seed}',tm,r.integers(0,10,n),P,V,k,tb+s,life,z,Fr,T,sp,_mat('水滴',_m_drop),period=per,t_on=t0,t_off=t1,delay=s,wind=wind,spin=5.,seed=seed,smear=.6)

    n=drops;s,P,V,z=shed(n,TOP*1.02,.85,.0012,.0085,2.6);up=s>TOP*.75;V[up,:2]+=r.normal(0,.9,(up.sum(),2));k=G/_vterm(z);life=fall(P,V,k);per=float(np.percentile(life,97));tb=t0+r.uniform(0,per,n);tm=[_octa()]
    res['drops']=_ballistic(f'水滴_{seed}',tm,np.zeros(n,int),P,V,k,tb+s,life,z*.75,Fr,T,sp,_mat('水滴',_m_drop),period=per,t_on=t0,t_off=t1,delay=s,wind=wind,seed=seed+1)

    if density>0 and _count('geyser'):
        m=_count('geyser');fr=np.floor((T-t0)*30+1e-4).astype(int)+1;ix=np.where(fr<=m,np.maximum(fr,0),_GEY0+(fr-_GEY0)%(m-_GEY0+1));lv=np.where(T<=t1,1.,np.clip(1-(T-t1)/1.5,0,1));q=height/9.;ob=_clip(f'水雾_{seed}','geyser',ix,lv*density,frames,None,.55/q,.5);ob.matrix_basis=Matrix.Translation(org)@Vector((0,0,1)).rotation_difference(Vector(d)).to_matrix().to_4x4()@Matrix.Rotation(math.atan2(wind[1],wind[0]),4,'Z')@Matrix.Diagonal((q,q,q,1));res['mist']=ob
    return res
_GEY0=101

def _crown(r,n=9):
    """render script"""
    m=n*2;a=np.arange(m)*math.pi/n+r.normal(0,.05,m);tip=np.arange(m)%2==0;h=np.where(tip,r.uniform(.75,1.15,m),r.uniform(.35,.5,m));q=np.where(tip,1.15,.92);ring=lambda rad,z:np.stack([np.cos(a)*rad,np.sin(a)*rad,z*np.ones(m)],-1)
    V=np.concatenate([ring(.62,0),ring(.80*np.ones(m),h*.5),ring(q,h)]);F=[]
    for j in range(2):
        for i in range(m):x,y=j*m+i,j*m+(i+1)%m;F+=[(x,y,y+m),(x,y+m,x+m)]
    return V,np.array(F)
def _stamp(name,tmpl,kind,P,size,t0,grow,Fr,T,mat,hold=0.,zs=1.,smooth=True):
    """render script"""
    n=len(P);V,F,c=_merge(tmpl,kind,size);rep=lambda x:np.repeat(np.asarray(x,np.float32),c,0);me=D._mesh(name,V,F,mat,smooth=smooth,attrs={'p0':('FLOAT_VECTOR',rep(P)),'tb':('FLOAT',rep(t0))});ob=_link(name,me);g,t=_group(name);T_=_value(g,t,'钟',Fr,T);gi=t.n('NodeGroupInput');a=t.m('SUBTRACT',T_,_at(t,'tb'));u=t.r(a,0.,grow,.45 if hold else .7,1.,False);ok=t.m('GREATER_THAN',a,-1e-5);zz=u
    if hold:ok=t.m('MULTIPLY',ok,t.m('LESS_THAN',a,grow+hold));zz=t.m('SINE',t.r(a,-.012,grow+hold,.15,3.1,False));al=t.r(a,grow*.5,grow+hold,.8,.15)
    else:al=t.r(a,0.,grow*4,.6,1.)
    off=t.v('MULTIPLY',t.n('GeometryNodeInputPosition'),t.n('ShaderNodeCombineXYZ',{0:u,1:u,2:t.m('MULTIPLY',zz,zs)}));geo=_store(t,gi,'k',ok);geo=t.n('GeometryNodeSetPosition',{'Geometry':geo,'Position':t.v('ADD',_at(t,'p0','FLOAT_VECTOR'),off)});geo=_store(t,geo,'al',al);ob.visible_shadow=False;return _finish(ob,g,_drop(t,geo,_at(t,'k')))
def ice_rain(box,start,frames,surfaces=None,rate=260.,speed=1.,wind=(.5,-.3),stop=None,seed=1,cap=14000):
    r=np.random.default_rng(seed);a=np.minimum(*box).astype(float);b=np.maximum(*box).astype(float);Fr,T=D._clock(speed,frames);sp=np.array([D._fn(speed)(int(f)) for f in Fr]);t0=T[min(max(0,int(start)),len(T)-1)];t1=T[min(int(stop),len(T)-1)] if stop else T[-1]
    pre=.8 if start<=1 else 0.;n=int(min(cap,rate*(b[0]-a[0])*(b[1]-a[1])*max(.05,t1-t0+pre)));xy=r.uniform(a[:2],b[:2],(n,2));ti=r.uniform(t0-pre,t1,n)
    z=np.full(n,a[2]);best=np.full(n,-1e9)
    for (x0,y0,x1,y1),h in(surfaces or []):
        q=(xy[:,0]>=min(x0,x1))&(xy[:,0]<=max(x0,x1))&(xy[:,1]>=min(y0,y1))&(xy[:,1]<=max(y0,y1));hh=np.broadcast_to(np.asarray(h(xy[:,0],xy[:,1]) if callable(h) else h,float),(n,));q&=hh>best;best=np.where(q,hh,best)
    z=np.where(best>-1e8,best,z);d=.0011+.0024*r.random(n)**2.2;vt=_vterm(d);L=np.maximum(b[2]-z,.05)/vt;hit=np.column_stack([xy,z]);v=np.column_stack([np.full(n,wind[0])+r.normal(0,.12,n),np.full(n,wind[1])+r.normal(0,.12,n),-vt]);res={}
    k=G/vt;res['drops']=_ballistic(f'冻雨_{seed}',[_octa()],np.zeros(n,int),hit-v*L[:,None],v,k,ti-L,L,d*.5,Fr,T,sp,_mat('水滴',_m_drop),wind=wind,seed=seed)
    res['crowns']=_stamp(f'溅冠_{seed}',[_crown(r,8) for i in range(6)],r.integers(0,6,n),hit+(0,0,.0004),d*2.6,ti,.034,Fr,T,_mat('水滴',_m_drop),hold=.066)

    m=n*3;i=np.repeat(np.arange(n),3);an=r.uniform(0,6.28,m);v=r.uniform(.35,1.1,m);V=np.column_stack([np.cos(an)*v*.7,np.sin(an)*v*.7,v*r.uniform(.7,1.5,m)]);dd=d[i]*r.uniform(.12,.34,m);res['beads']=_ballistic(f'溅珠_{seed}',[_octa()],np.zeros(m,int),hit[i]+(0,0,.001),V,G/_vterm(dd),ti[i]+.01,2*V[:,2]/G*.93,np.maximum(dd*.5,.00022),Fr,T,sp,_mat('水滴',_m_drop),seed=seed+2)

    f=[];
    for _ in range(8):
        V_,F_=D._ico(2);V_=V_*(1+.16*np.sin(V_@r.normal(0,2.4,(3,1))+r.uniform(0,6)));V_[:,2]=np.maximum(V_[:,2],-.1)*.42;f.append((V_,F_))
    k=r.random(n)<min(1.,3500/n);res['glaze']=_stamp(f'冻珠_{seed}',f,r.integers(0,8,k.sum()),hit[k],d[k]*r.uniform(.7,1.25,k.sum()),ti[k],.05,Fr,T,_mat('冻珠',_m_ice));return res
