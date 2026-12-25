"""render script"""
import bpy,math,os,random
import numpy as np
from mathutils import Vector as V,Matrix,noise
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))));HERE=R+'/lib/props09/';TEX=HERE+'tex/';D=bpy.data;O=D.objects;FPS=30
XW=12.2;LOC=(12.38,23.76,94.0);YH=.90;ZB,ZT=.06,2.66
_W={}
def ns(x,y=0.,z=0.):return noise.noise(V((x+.137,y+.271,z+.419)))
def ss(a,b,x):x=max(0.,min(1.,(x-a)/(b-a)));return x*x*(3-2*x)

class Q:
    """render script"""
    def __init__(s,name):s.m=D.materials.new(name);s.t=s.m.node_tree;s.b=s.t.nodes['Principled BSDF'];s.o=next(x for x in s.t.nodes if x.type=='OUTPUT_MATERIAL')
    def n(s,t,I={},**k):
        x=s.t.nodes.new(t)
        for a,v in k.items():setattr(x,a,v)
        for i,v in I.items():s.i(x.inputs[i],v)
        return x
    def i(s,k,v):
        if hasattr(v,'outputs'):v=v.outputs[0]
        if isinstance(v,bpy.types.NodeSocket):s.t.links.new(v,k)
        elif isinstance(v,tuple) and k.type=='RGBA':k.default_value=(*v[:3],1)
        else:k.default_value=v
    def f(s,op,a,b=0.,c=0.):return s.n('ShaderNodeMath',{0:a,1:b,2:c},operation=op).outputs[0]
    def r(s,v,a,b,c=0.,d=1.):return s.n('ShaderNodeMapRange',{0:v,1:a,2:b,3:c,4:d},interpolation_type='SMOOTHSTEP').outputs[0]
    def v(s,op,a,b=(0.,0.,0.)):
        x=s.n('ShaderNodeVectorMath',{0:a},operation=op);s.i(x.inputs['Scale' if op=='SCALE' else 1],b);return x.outputs['Value' if op in('LENGTH','DOT_PRODUCT','DISTANCE') else 0]
    def mix(s,f,a,b):return s.n('ShaderNodeMix',{0:f,6:a,7:b},data_type='RGBA').outputs[2]
    def ms(s,f,a,b):return s.n('ShaderNodeMixShader',{0:f,1:a,2:b}).outputs[0]
    def noise(s,p,sc,d=4,r=.55,st=None,col=False):
        if st:p=s.v('MULTIPLY',p,st)
        return s.n('ShaderNodeTexNoise',{'Vector':p,'Scale':sc,'Detail':d,'Roughness':r}).outputs[1 if col else 0]
    def xyz(s,v):return s.n('ShaderNodeSeparateXYZ',{0:v}).outputs
    def root(s):return s.n('ShaderNodeTexCoord',object=_W['根']).outputs['Object']
    def nz(s):return s.xyz(s.n('ShaderNodeNewGeometry').outputs['Normal'])
    def img(s,p,data=True):
        i=D.images.load(p,check_existing=True);i.colorspace_settings.name='Non-Color' if data else 'sRGB';return s.n('ShaderNodeTexImage',{0:s.n('ShaderNodeUVMap').outputs[0]},image=i,extension='EXTEND').outputs[0]
    def set(s,**k):
        for a,v in k.items():s.i(s.b.inputs[a.replace('_',' ')],v)
    def bump(s,h,dist=1.,st=.8):s.i(s.b.inputs['Normal'],s.n('ShaderNodeBump',{'Height':h,'Distance':dist,'Strength':st}))
def _put(o,par=True):
    _W['集'].objects.link(o)
    if par:o.parent=_W['根']
    return o
def mesh(n,v,F,m,uv=None,smooth=False,par=True):
    me=D.meshes.new(n);me.from_pydata(v,[],F)
    for x in(m if isinstance(m,(list,tuple)) else [m]):me.materials.append(x)
    if uv:
        l=me.uv_layers.new(name='UVMap').data;k=0
        for f in F:
            for i in f:l[k].uv=uv[i];k+=1
    if smooth:me.polygons.foreach_set('use_smooth',[True]*len(F))
    me.update();return _put(O.new(n,me),par)
def grid(n,nu,nv,fn,m,smooth=True,flip=False):
    v=[fn(i/(nu-1),j/(nv-1)) for j in range(nv) for i in range(nu)];F=[(j*nu+i,j*nu+i+1,(j+1)*nu+i+1,(j+1)*nu+i) for j in range(nv-1) for i in range(nu-1)]
    return mesh(n,v,[f[::-1] for f in F] if flip else F,m,smooth=smooth)
def stone(n,x0,x1,y0,y1,z0,z1,m,bev=.007,cell=.03,rough=.0012,seed=0,slope=0.):
    """render script"""
    import bmesh
    b=bmesh.new();bmesh.ops.create_cube(b,size=1.)
    for q in b.verts:q.co=V(((x0+x1)/2+q.co.x*(x1-x0),(y0+y1)/2+q.co.y*(y1-y0),(z0+z1)/2+q.co.z*(z1-z0)))
    bmesh.ops.bevel(b,geom=b.edges[:],offset=bev,segments=2,affect='EDGES',profile=.6)
    for ax in range(3):
        L=(x1-x0,y1-y0,z1-z0)[ax];k=max(0,min(60,int(L/cell)))
        for i in range(1,k):
            c=V((x0,y0,z0));c[ax]+=L*i/k;no=V((0,0,0));no[ax]=1;bmesh.ops.bisect_plane(b,geom=b.verts[:]+b.edges[:]+b.faces[:],plane_co=c,plane_no=no)
    b.normal_update()
    for q in b.verts:
        p=q.co;e=sorted((min(p.x-x0,x1-p.x),min(p.y-y0,y1-p.y),min(p.z-z0,z1-p.z)))[1];d=ns(p.x*21+seed,p.y*21,p.z*21)*rough
        if e<bev*1.6:d-=max(0.,ns(p.y*9+seed*3.1,p.z*9,p.x*9)-.22)*.035
        q.co=p+q.normal*d
        if slope:q.co.z-=slope*(x1-q.co.x)/(x1-x0)*ss(z0,z1,q.co.z)
    me=D.meshes.new(n);b.to_mesh(me);b.free();me.materials.append(m);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));o=_put(O.new(n,me));return o
def tube(n,P,r,m,seg=10):
    v=[];F=[];k=len(P);r=r if hasattr(r,'__len__') else [r]*k
    for i,p in enumerate(P):
        t=(V(P[min(k-1,i+1)])-V(P[max(0,i-1)])).normalized();a=t.orthogonal().normalized();b=t.cross(a)
        v+=[tuple(V(p)+(a*math.cos(j*math.tau/seg)+b*math.sin(j*math.tau/seg))*r[i]) for j in range(seg)]
    for i in range(k-1):F+=[(i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j) for j in range(seg)]
    F+=[tuple(range(seg))[::-1],tuple(range((k-1)*seg,k*seg))];return mesh(n,v,F,m,smooth=True)

def m_stone():
    q=Q('窗_石灰石LOOK');p=q.root();x,y,z=q.xyz(p);a=q.noise(p,2.3,6,.6);b=q.noise(p,38.,5,.7);st=q.noise(p,1.,5,.6,(1.,26.,1.1))
    c=q.mix(q.r(a,.3,.7),(.27,.235,.185),(.37,.335,.275));soot=q.f('MULTIPLY',q.r(st,.44,.70),q.r(a,.25,.65,.35,1.));c=q.mix(q.f('MULTIPLY',soot,.72),c,(.060,.052,.044))
    up=q.nz()[2];c=q.mix(q.r(up,-.2,-.9,0.,.7),c,(.05,.044,.038))
    rust=q.f('MULTIPLY',q.r(q.f('ABSOLUTE',q.f('SUBTRACT',q.f('ABSOLUTE',y),.94)),.07,.0),q.f('MULTIPLY',q.r(st,.4,.6),q.r(z,.6,-.1)));c=q.mix(q.f('MULTIPLY',rust,.55),c,(.16,.07,.028))
    s=q.f('MULTIPLY',q.r(q.f('ADD',up,q.f('MULTIPLY_ADD',b,.9,-.45)),.25,.75),.85);c=q.mix(s,c,(.72,.75,.80))
    q.set(Base_Color=c,Roughness=q.f('MULTIPLY_ADD',soot,-.25,.90));q.bump(q.f('ADD',q.f('MULTIPLY',b,.0035),q.f('MULTIPLY',q.noise(p,150.,3,.7),.0012)));return q.m
def m_snow():
    q=Q('窗_雪');p=q.root();a=q.noise(p,5.,6,.6);b=q.noise(p,60.,5,.7);c=q.mix(a,(.70,.73,.79),(.86,.88,.92));sp=q.r(q.noise(p,240.,1),.76,.80);c=q.mix(q.f('MULTIPLY',sp,.5),c,(.10,.09,.08))
    q.set(Base_Color=c,Roughness=.72,Subsurface_Weight=.35,Subsurface_Scale=.012);q.b.inputs['Subsurface Radius'].default_value=(.6,.8,1.)
    q.bump(q.f('ADD',q.f('MULTIPLY',a,.012),q.f('ADD',q.f('MULTIPLY',b,.0035),q.f('MULTIPLY',q.noise(p,300.,2),.0011))));return q.m
def m_ice():
    q=Q('窗_冰雪LOOK');g=q.n('ShaderNodeBsdfGlossy',{0:(.95,.97,1.),'Roughness':.06});p=q.root();bp=q.n('ShaderNodeBump',{'Height':q.noise(p,40.,4),'Distance':.006,'Strength':.7});q.i(g.inputs['Normal'],bp)
    a=q.ms(q.f('MULTIPLY_ADD',q.noise(p,14.,4),.5,.05),q.n('ShaderNodeBsdfTransparent',{0:(.82,.89,.93)}),q.n('ShaderNodeBsdfTranslucent',{0:(.62,.72,.80)}));q.i(q.o.inputs[0],q.ms(q.f('MULTIPLY_ADD',q.n('ShaderNodeFresnel',{0:1.6}),.9,.08),a,g));return q.m
def m_paint():
    """render script"""
    q=Q('窗_老漆LOOK');p=q.root();x,y,z=q.xyz(p);out=q.r(x,-.010,-.020);cl=(.79,.765,.71)
    a=q.noise(p,7.,8,.68);b=q.noise(p,55.,4,.6);low=q.r(z,.75,.08);fl=q.f('ADD',q.f('ADD',a,q.f('MULTIPLY',low,.13)),q.f('MULTIPLY_ADD',b,.10,-.05))
    bare=q.f('MULTIPLY',q.r(fl,.600,.612),out);edge=q.f('MULTIPLY',q.f('SUBTRACT',q.r(fl,.560,.604),q.r(fl,.600,.612)),out)
    ck=q.n('ShaderNodeTexVoronoi',{'Vector':q.v('MULTIPLY',q.v('ADD',p,q.v('SCALE',q.noise(p,30.,3,col=True),.02)),(60.,60.,17.)),'Scale':1.},feature='DISTANCE_TO_EDGE').outputs[0];crack=q.f('MULTIPLY',q.f('MULTIPLY',q.r(ck,.05,.012),out),q.r(a,.40,.56))
    st=q.noise(p,1.,4,.6,(1.,90.,2.2));run=0.
    for h in(.42,1.36,2.36):run=q.f('MAXIMUM',run,q.f('MULTIPLY',q.r(z,h+.02,h-.01),q.r(z,h-.55,h-.02)))
    run=q.f('MULTIPLY',q.f('MULTIPLY',run,q.r(q.f('ABSOLUTE',y),.835,.875)),q.f('MULTIPLY',q.r(st,.38,.62),out))
    c=q.mix(q.f('MULTIPLY',out,q.f('MULTIPLY_ADD',q.noise(p,1.,5,.6,(4.,40.,1.5)),.7,.25)),cl,(.36,.335,.29));c=q.mix(q.f('MULTIPLY',crack,.85),c,(.07,.055,.04));c=q.mix(q.f('MULTIPLY',edge,.55),c,(.22,.12,.06))
    c=q.mix(bare,c,q.mix(q.r(b,.35,.65),(.035,.030,.028),(.15,.062,.024)));c=q.mix(q.f('MULTIPLY',run,.8),c,(.20,.085,.030))
    q.set(Base_Color=c,Roughness=q.f('MULTIPLY_ADD',out,.28,.34));q.bump(q.f('ADD',q.f('ADD',q.f('MULTIPLY',bare,-.0009),q.f('MULTIPLY',edge,.0005)),q.f('ADD',q.f('MULTIPLY',crack,-.0004),q.f('MULTIPLY',b,.00025))),1.,1.);return q.m
def m_putty():
    q=Q('窗_腻子LOOK');p=q.root();a=q.noise(p,24.,5,.7);c=q.mix(q.r(a,.55,.62),(.34,.315,.27),(.11,.10,.085));q.set(Base_Color=c,Roughness=.8);q.bump(a,.004);return q.m
def m_metal(n,c,r=.4):
    q=Q(n);p=q.root();a=q.noise(p,30.,5,.7);q.set(Base_Color=q.mix(q.r(a,.5,.68),c,tuple(v*.25 for v in c)),Metallic=1.,Roughness=q.f('MULTIPLY_ADD',a,.4,r-.15));return q.m
NB=4
def m_pane(kind,tag=None,wet=1.):
    """render script"""
    q=Q(f'窗玻璃_{kind}{tag or ""}');p=q.root();x,y,z=q.xyz(p);ge=q.n('ShaderNodeNewGeometry');N0=ge.outputs['True Normal'];tr=q.n('ShaderNodeBsdfTransparent',{0:(.955,.968,.960)}).outputs[0]
    sd=(3. if kind=='内' else 41.)+(ord(tag[-1]) if tag else 0)
    def wav(k,off,am,til):
        c=q.n('ShaderNodeTexNoise',{'Vector':q.v('ADD',p,(off,off*1.7,off*.6)),'Scale':1.5,'Detail':2.,'Roughness':.35}).outputs[1];c2=q.n('ShaderNodeTexNoise',{'Vector':q.v('ADD',p,(off,off,off*2.6)),'Scale':7.,'Detail':1.}).outputs[1]
        d=q.v('ADD',q.v('SCALE',q.v('SUBTRACT',c,(.5,.5,.5)),am),q.v('SCALE',q.v('SUBTRACT',c2,(.5,.5,.5)),am*.10));return q.v('NORMALIZE',q.v('ADD',N0,q.v('ADD',d,til)))
    fr=q.n('ShaderNodeFresnel',{0:q.n('ShaderNodeMix',{0:ge.outputs['Backfacing'],2:1.5,3:1/1.5},data_type='FLOAT').outputs[0]}).outputs[0]
    t=(.0010,-.0016) if kind=='内' else(-.0022,.0012);sh=tr
    for k,(am,til) in enumerate(((.011,(0.,t[0],t[1])),(.014,(0.,-t[1]*.7,t[0]*.9)))):sh=q.ms(fr,sh,q.n('ShaderNodeBsdfGlossy',{0:(1.,1.,1.),'Roughness':0.,'Normal':wav(k,sd+k*9.3,am,til)}).outputs[0])
    fogk=0.
    if kind=='内':
        c=q.n('ShaderNodeSeparateColor',{0:q.img(TEX+f'hw_{tag}_n.png')}).outputs;f0=q.xyz(q.img(TEX+f'hw_{tag}_f.jpg'))[0]
        W_=q.n('ShaderNodeValue');W_.name='水汽';W_.outputs[0].default_value=wet;w=W_.outputs[0];fog=q.f('MULTIPLY',f0,q.f('MULTIPLY',w,.62));br=0.
        nn=q.f('SUBTRACT',q.noise(p,9.,6,.62),.5);n3=q.noise(p,130.,2,.6)
        for i in range(NB):
            vs=[]
            for a,d_ in(('y',0.),('z',0.),('r',.1),('a',0.)):e=q.n('ShaderNodeValue');e.name=f'哈气{i}_{a}';e.outputs[0].default_value=d_;vs.append(e.outputs[0])
            dy=q.f('SUBTRACT',y,vs[0]);dz=q.f('MULTIPLY',q.f('SUBTRACT',z,vs[1]),1.18);d=q.f('SQRT',q.f('ADD',q.f('MULTIPLY',dy,dy),q.f('MULTIPLY',dz,dz)));d=q.f('ADD',d,q.f('MULTIPLY',nn,.11))
            k=q.f('MULTIPLY',q.r(q.f('DIVIDE',d,q.f('MAXIMUM',vs[2],.001)),1.,.30),vs[3]);br=q.f('SUBTRACT',q.f('ADD',br,k),q.f('MULTIPLY',br,k))
        br=q.f('MULTIPLY',br,q.f('MULTIPLY_ADD',n3,.5,.72));fog=q.f('MINIMUM',q.f('MAXIMUM',fog,br),.93)
        tl=q.n('ShaderNodeBsdfTranslucent',{0:(.86,.88,.90)});rf=q.n('ShaderNodeBsdfRefraction',{0:(.97,.98,1.),'Roughness':.42,'IOR':1.15});df=q.n('ShaderNodeBsdfDiffuse',{0:(.80,.82,.84)})
        sh=q.ms(fog,sh,q.ms(.40,q.ms(.5,tl,df),rf));fogk=fog

        lat=q.n('ShaderNodeCombineXYZ',{0:0.,1:q.f('MULTIPLY_ADD',c[0],2.,-1.0039),2:q.f('MULTIPLY_ADD',c[1],2.,-1.0039)}).outputs[0];lw=q.n('ShaderNodeVectorTransform',{0:lat},vector_type='VECTOR',convert_from='OBJECT',convert_to='WORLD').outputs[0]
        l2=q.f('MINIMUM',q.v('DOT_PRODUCT',lat,lat),.93);N=q.v('NORMALIZE',q.v('ADD',lw,q.v('SCALE',N0,q.f('SQRT',q.f('SUBTRACT',1.,l2)))))
        io=q.n('ShaderNodeMix',{0:ge.outputs['Backfacing'],2:1.5,3:1/1.5},data_type='FLOAT').outputs[0];wa=q.n('ShaderNodeBsdfRefraction',{0:(.97,.985,.98),'Roughness':0.,'IOR':io,'Normal':N});gs=q.n('ShaderNodeBsdfGlossy',{0:(1.,1.,1.),'Roughness':.02,'Normal':N})
        fw=q.f('MULTIPLY_ADD',q.f('POWER',l2,3.),.22,.03);sh=q.ms(q.f('MULTIPLY',c[2],q.r(w,.02,.25)),sh,q.ms(fw,wa,gs))
    else:
        e=q.f('MINIMUM',q.f('ABSOLUTE',q.f('SUBTRACT',q.f('ABSOLUTE',y),.032)),q.f('ABSOLUTE',q.f('SUBTRACT',q.f('ABSOLUTE',y),.85)));bz=q.f('MINIMUM',q.f('ABSOLUTE',q.f('SUBTRACT',z,.155)),q.f('ABSOLUTE',q.f('SUBTRACT',z,2.108)))
        w1=q.noise(p,16.,8,.72);w2=q.n('ShaderNodeTexNoise',{'Vector':q.v('MULTIPLY',p,(1.,1.,1.)),'Scale':34.,'Detail':6.,'Roughness':.7,'Distortion':2.2}).outputs[0]
        d=q.f('ADD',q.f('MULTIPLY',q.f('MULTIPLY',e,bz),26.),q.f('MULTIPLY_ADD',w1,.55,-.24));fro=q.f('MULTIPLY',q.r(q.f('ADD',d,q.f('MULTIPLY_ADD',w2,.5,-.25)),.24,.02),.78)
        pow_=q.f('MULTIPLY',q.r(q.f('ADD',bz,q.f('MULTIPLY_ADD',w1,.16,-.08)),.040,.0),.95);sp=q.f('MULTIPLY',q.r(q.noise(p,210.,1),.705,.73),q.r(q.noise(p,2.2,3),.42,.66,.15,.9));k=q.f('MAXIMUM',q.f('MAXIMUM',fro,pow_),sp)
        grime=q.f('MULTIPLY',q.r(q.noise(p,1.,5,.65,(1.,20.,.9)),.48,.80),.10);k=q.f('MINIMUM',q.f('ADD',k,grime),.96);fogk=k
        sh=q.ms(k,sh,q.ms(.5,q.n('ShaderNodeBsdfDiffuse',{0:(.80,.84,.90)}),q.n('ShaderNodeBsdfTranslucent',{0:(.74,.80,.88)})))
    sw=q.n('ShaderNodeCombineColor',{i:q.f('MULTIPLY_ADD',fogk,-.40,.93) for i in range(3)}).outputs[0]
    q.i(q.o.inputs[0],q.ms(q.n('ShaderNodeLightPath').outputs['Is Shadow Ray'],sh,q.n('ShaderNodeBsdfTransparent',{0:sw})));return q.m
def m_velvet():
    q=Q('窗_深灰丝绒LOOK');p=q.root();u,v,_=q.xyz(q.n('ShaderNodeUVMap').outputs[0]);uv=q.n('ShaderNodeUVMap').outputs[0];nap=q.noise(uv,2.6,6,.62,(1.,.6,1.));fib=q.noise(uv,900.,2,.6,(1.,.35,1.));cr=q.noise(uv,14.,4,.6,(1.,.25,1.))
    c=q.mix(nap,(.026,.027,.032),(.050,.052,.060));hem=q.r(q.f('ABSOLUTE',q.f('SUBTRACT',v,.105)),.0022,.0006);c=q.mix(q.f('MULTIPLY',hem,.6),c,(.01,.01,.011))
    q.set(Base_Color=c,Roughness=.92,Sheen_Weight=q.f('MULTIPLY_ADD',nap,.7,.35),Sheen_Roughness=.32,Sheen_Tint=(.62,.64,.72),Specular_IOR_Level=.18)
    q.bump(q.f('ADD',q.f('ADD',q.f('MULTIPLY',fib,.0009),q.f('MULTIPLY',cr,.0045)),q.f('MULTIPLY',hem,-.0012)),1.,.7);return q.m

def _cut(loc):
    """render script"""
    w=O.get('楼房_墙和线脚')
    if not w:return
    wm=w.data;C=np.empty(len(wm.polygons)*3,np.float32);wm.polygons.foreach_get('center',C);C=C.reshape(-1,3);hm=None;hit=0
    for y,z in((40.05,93.91),(40.05,96.42),(22.13,95.21),(25.39,95.21)):
        I=np.where((abs(C[:,0]-XW)<.02)&(abs(C[:,1]-y)<.1)&(abs(C[:,2]-z)<.1))[0]
        if len(I)!=1:continue
        p=wm.polygons[int(I[0])];hm=wm.materials[p.material_index];hit+=1
        for j in p.vertices:wm.vertices[j].co=(XW+3,24,60)
    if hit!=4:print('hero_window：外墙那一格没找全',hit)
    if not hm:return
    a=O['窗户_1'].data
    for v in a.vertices:
        if abs(v.co.x-XW)<.05 and abs(v.co.y-23.76)<.1 and abs(v.co.z-94.34)<.1:a.attributes['sc'].data[v.index].vector=(1e-4,)*3
    ya,yb,za,zb=loc[1]-YH-.02,loc[1]+YH+.02,loc[2]+.0,loc[2]+ZT+.02;v=[];F=[];uv=[]
    def q(y0,y1,z0,z1):
        if y1-y0<1e-4 or z1-z0<1e-4:return
        n=len(v);v.extend([(XW,y1,z0),(XW,y0,z0),(XW,y0,z1),(XW,y1,z1)]);F.append((n,n+1,n+2,n+3));uv.extend([(83.2-y1,z0),(83.2-y0,z0),(83.2-y0,z1),(83.2-y1,z1)])
    lo,s0,h0,hi=93.49,94.34,96.09,96.76

    for a_,b_ in((lo,min(za,s0)),(max(zb,h0),hi)):q(9.1,71.,a_,b_)
    for a_,b_ in((min(za,s0),s0),(h0,max(zb,h0))):
        if b_>a_:q(9.1,ya,a_,b_);q(yb,71.,a_,b_)
    q(21.353,ya,s0,h0);q(yb,26.168,s0,h0)
    mesh('外墙补',v,F,hm,uv=uv,par=False)
def _outside(spikes):
    st,sn,ic=_W['石'],_W['雪'],_W['冰'];xw=XW-LOC[0]

    H=[.0,.50,1.06,1.60,2.17,2.68]
    for s in(-1,1):
        mesh('窗套灰缝',*_bx(xw-.030,.0,*sorted((s*(YH+.004),s*(YH+.165))),0.,2.86),_W['腻子'])
        for i in range(5):
            wd=.185 if i%2 else .160;stone('窗套石',xw-.048-(.004*(i%2)),.012,*sorted((s*(YH-.001*(i%3)),s*(YH+wd))),H[i]+.003,H[i+1]-.003,st,seed=i*7+s)
    e=[-1.085,-.66,-.20,.20,.66,1.085]
    for i in range(5):stone('楣石',xw-(.075 if i==2 else .050),.012,e[i]+.003,e[i+1]-.003,2.685,2.99 if i==2 else 2.92,st,seed=40+i)
    stone('滴水',xw-.125,xw+.02,-1.16,1.16,2.925,2.985,st,seed=51,slope=.018);stone('滴水托',xw-.085,xw+.02,-1.12,1.12,2.895,2.926,st,seed=52)
    stone('窗台石',xw-.150,-.014,-1.17,1.17,-.115,.030,st,bev=.010,seed=61,slope=.022)

    x0,x1=-.046,xw-.165;pro=[(0.,.10),(.02,.30),(.05,.62),(.12,.93),(.30,1.),(.52,.97),(.70,.90),(.84,.76),(.93,.55),(.985,.28),(1.01,.02),(.99,-.16),(.94,-.24)]
    def f(u,v):
        k=v*(len(pro)-1);i=min(int(k),len(pro)-2);t=k-i;d=pro[i][0]*(1-t)+pro[i+1][0]*t;h=pro[i][1]*(1-t)+pro[i+1][1]*t;y=(u*2-1)*1.165;a=abs(y)
        hh=.088+.055*ss(.35,.93,a)*(1-d*.7)+.030*ns(y*1.7,1.)+.016*ns(y*5.3,d*2.)-.030*ss(.55,.2,abs(y-.32));hh*=1-.75*ss(1.09,1.165,a)
        x=x0+(x1-x0)*d+.016*ns(y*3.1,7.,d)*d+.007*ns(y*11.,3.,d*3)*d;base=.018-.020*d
        return (x,y,base+hh*h+(.006*ns(y*13,x*13,2.)+.0035*ns(y*37,x*37,5.))*min(1.,max(0.,h)*2))
    grid('窗台雪',420,48,f,sn)

    def g(u,v):
        y=(u*2-1)*1.15;w=.018+.022*max(0.,ns(y*6,9.)+.35);return (x1+.010-.012*math.sin(v*math.pi)-.004*ns(y*20,v*3),y,.012-(w+.02)*v*(1+.4*ns(y*17,3.)))
    grid('窗台冰壳',260,8,g,ic);r=random.Random(28)
    for i in range(15):
        y=r.uniform(-1.1,1.1);l=.02+.15*r.random()**2.4;R_=.0035+.022*l;b=r.uniform(-.005,.005);tube('窗台冰柱',[(x1+.012+.002*ns(i,k),y+b*k/6,.0-l*k/6) for k in range(7)],[R_*(1-k/6)**.8*(1+.14*math.sin(k*2.6+i))+.0007 for k in range(7)],ic,8)

    def cap(n,y0,y1,z,xa,xb,h,sd,nu=160):
        def f(u,v):
            a=v*math.pi;y=y0+(y1-y0)*u;e=min(1.,min(u,1-u)*(y1-y0)/.03)**.5;k=h*(1+.45*ns(y*4+sd,sd)+.25*ns(y*13,sd))*e;return (xb+(xa-xb)*(.5-.5*math.cos(a))*(1+.05*ns(y*9,sd)),y,z+k*math.sin(a)**.6+.002*ns(y*40,v*9,sd))
        grid(n,nu,14,f,sn)
    cap('滴水雪',-1.165,1.165,2.975,xw-.135,xw+.0,.070,3.)
    for s in(-1,1):
        a,b=sorted((s*.034,s*.848));cap('窗棂雪',a,b,.150,-.046,-.0185,.030,5.+s,120);cap('窗棂雪',a,b,2.105,-.046,-.0185,.016,8.+s,120)
        def cr(u,v,s=s):
            a=u*.13;h=.15*(1-u)**2.2*(1+.4*ns(u*5,s));return (-.0185-.020*(1-u)*math.sin(v*math.pi/2),s*(.848-a),.152+h*(1-v)+.012*(1-v)*ns(u*9,v*4,s))
        grid('窗角雪',24,10,cr,sn)
    if spikes:
        m=m_metal('窗_不锈钢针',(.5,.5,.5),.3)
        for i in range(44):
            y=-1.08+i*.05;l=random.Random(i).uniform(-.03,.03)
            for s in(-1,0,1):tube('防鸽针',[(xw-.06,y,.03),(xw-.06+s*.045,y+l,.185)],.0009,m,5)
def _bx(x0,x1,y0,y1,z0,z1):return [(x,y,z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
LITES=[('低1',-.850,-.032,.150,2.060),('低2',.032,.850,.150,2.060),('高',-.850,-.032,2.100,2.610),('高',.032,.850,2.100,2.610)]
def _panes(wet,lites=LITES):
    M={};mo=m_pane('外')
    for tag,y0,y1,z0,z1 in lites:
        if tag not in M:M[tag]=m_pane('内',tag,wet)
        uv=[(0,0),(1,0),(1,1),(0,1)] if not(tag=='高' and y0>0) else [(1,0),(0,0),(0,1),(1,1)]
        if uv[0][0]:uv=[(0,0),(1,0),(1,1),(0,1)]
        for n,x,m in(('玻璃_内',-.002,M[tag]),('玻璃_外',-.018,mo)):
            o=mesh(n,[(x,y0,z0),(x,y1,z0),(x,y1,z1),(x,y0,z1)],[(0,1,2,3)],m,uv);o['格']=tag

        k=.0125;xa,xb=-.0185,-.0315
        for (ya,za),(yb,zb),(dy,dz) in(((y0,z0),(y1,z0),(0,1)),((y0,z1),(y1,z1),(0,-1)),((y0,z0),(y0,z1),(1,0)),((y1,z0),(y1,z1),(-1,0))):
            L=max(2,int((abs(yb-ya)+abs(zb-za))/.02))
            def f(u,v,ya=ya,za=za,yb=yb,zb=zb,dy=dy,dz=dz):
                t=k*(1-v)*(1+.12*ns((ya+(yb-ya)*u)*30,(za+(zb-za)*u)*30));return (xa+(xb-xa)*v,ya+(yb-ya)*u+dy*t,za+(zb-za)*u+dz*t)
            grid('腻子',L,2,f,_W['腻子'],smooth=False)
    _W['内材']=list(M.values());_W['外材']=mo
NOT=('pr_bucket','pr_ice','pr_dew','pr_runs','pr_water','pr_foil','pr_label','pr_stopper','pr_wine','pr_champagne','pr_bottle','pr_ipad','pr_flute','pr_foam')
KW=V((-4.62,-1.65,0.))
def _load(path,cols):
    with D.libraries.load(path,link=False) as (a,b):b.collections=[c for c in cols if c in a.collections]
    return {c.name.split('.')[0]:c for c in b.collections}
def _kit(room,outside):
    """render script"""
    K=_load(R+'/hero/carlyle_kit.blend',['KIT_window']+(['KIT_table','KIT_light'] if room else []));T=Matrix.Translation(-KW);bpy.context.view_layer.update()
    pa=_W['漆']
    def take(o,ob=None):

        M=o.matrix_basis.copy();q=o
        while q.parent:M=q.parent.matrix_basis@q.matrix_parent_inverse@M;q=q.parent
        n=O.new('窗_'+o.name,ob or o.data)
        for m in o.modifiers:
            if m.type=='WEIGHTED_NORMAL':n.modifiers.new(m.name,m.type)
        _put(n);n.matrix_parent_inverse=Matrix();n.matrix_basis=T@M;return n
    for o in list(K['KIT_window'].objects):
        if o.type!='MESH' or o.name.startswith(('玻璃','窗帘环')):continue
        if o.name.startswith('外窗台'):continue
        n=take(o)
        if n.data.materials and n.data.materials[0] and n.data.materials[0].name.startswith('rm_线脚漆'):n.data=n.data.copy();n.data.materials[0]=pa
    if room:

        for s_ in(-1,1):
            stone('窗_里口',.026,.118,*sorted((s_*.902,s_*1.75)),-.02,3.05,pa,bev=.004,cell=.3,rough=.0002);stone('窗_门套线',.10,.128,*sorted((s_*.905,s_*.995)),.0,2.76,pa,bev=.008,cell=.3,rough=.0002)
        stone('窗_里口',.026,.118,-1.75,1.75,2.665,3.05,pa,bev=.004,cell=.3,rough=.0002);stone('窗_门套线',.10,.128,-.995,.995,2.67,2.76,pa,bev=.008,cell=.3,rough=.0002);stone('窗_里口',.026,.12,-1.75,1.75,-.05,.030,pa,bev=.004,cell=.3,rough=.0002)
        for o in K['KIT_table'].objects:
            if o.type=='MESH':take(o)
        o=next(o for o in K['KIT_light'].objects if o.name.startswith('KEY_warm'));n=take(o,o.data.copy());n.name='窗_主光';_W['主光']=n;n.data.energy*=_W['k'];n.visible_camera=False
        p=HERE+'hero_window_room.blend'
        if os.path.exists(p):
            for o in list(_load(p,['窗里的屋'])['窗里的屋'].objects):
                if not o.name[2:].startswith(NOT):take(o)

        v,F=_bx(4.72,7.7,-1.6,1.6,0.,3.05);v=[tuple(V(a)-KW) for a in v];q=Q('窗_门厅墙');q.set(Base_Color=(.30,.25,.19),Roughness=.8);mesh('窗_门厅',v,F[1:],q.m)
        l=D.lights.new('窗_门厅光','POINT');l.energy=1.2*_W['k'];l.color=(1.,.72,.44);l.shadow_soft_size=.15;_put(O.new('窗_门厅光',l)).location=V((6.2,-.9,2.5))-KW
        l=D.lights.new('窗_台灯光','POINT');l.energy=9.*_W['k'];l.color=(1.,.66,.36);l.shadow_soft_size=.05;n=_put(O.new('窗_台灯光',l));n.location=V((-1.50,-2.81,1.11))-KW;_W['台灯光']=n
def _curtains():
    ve=m_velvet();br=m_metal('窗_旧黄铜',(.62,.40,.16),.35);_W['帘']=[];tube('窗帘杆',[(.30,-1.27,2.872),(.30,1.27,2.872)],.0125,br,14)
    for k,s in((1,-1),(2,1)):
        z=np.load(HERE+f'hero_window_curtain_{k}.npz');P=z['V'].astype(np.float32);nv,nu=[int(x) for x in z['shape']];Y=P[...,1].copy();P[...,1]=s*(1.262-Y);P[...,0]+=.30;P[...,2]+=.045
        F=[(j*nu+i,j*nu+i+1,(j+1)*nu+i+1,(j+1)*nu+i) for j in range(nv-1) for i in range(nu-1)];uv=[(i*.019,(nv-1-j)*.019) for j in range(nv) for i in range(nu)]
        o=mesh('丝绒窗帘_'+('南' if s<0 else '北'),P[0].tolist(),F if s>0 else [f[::-1] for f in F],ve,uv,True);me=o.data
        for a in range(len(P)):b=o.shape_key_add(name=f'{a:02d}');b.data.foreach_set('co',P[a].ravel());b.interpolation='KEY_LINEAR'
        me.shape_keys.use_relative=False;K=[b.frame for b in me.shape_keys.key_blocks];me.shape_keys.eval_time=K[0]
        sd=o.modifiers.new('厚','SOLIDIFY');sd.thickness=.0035;sd.offset=0;sb=o.modifiers.new('细','SUBSURF');sb.levels=0;sb.render_levels=1
        rg=[]
        for i in range(z['ring'].shape[1]):
            bpy_=D.meshes.get('窗帘环_')
            if not bpy_:
                v=[];F_=[]
                for a in range(28):
                    for b in range(8):t=a*math.tau/28;h=b*math.tau/8;v.append(((.021+.0024*math.cos(h))*math.cos(t),.0024*math.sin(h),(.021+.0024*math.cos(h))*math.sin(t)))
                for a in range(28):
                    for b in range(8):F_.append((a*8+b,a*8+(b+1)%8,(a+1)%28*8+(b+1)%8,(a+1)%28*8+b))
                bpy_=D.meshes.new('窗帘环_');bpy_.from_pydata(v,[],F_);bpy_.materials.append(br);bpy_.polygons.foreach_set('use_smooth',[True]*len(F_))
            q=_put(O.new('窗帘环_'+str(i),bpy_));q.rotation_euler=(0,0,(ns(i*3.3,k)*.5));q.location=(.30,s*(1.262-float(z['ring'][0][i])),2.866);rg.append(q)
        _W['帘'].append(dict(o=o,t=z['t'].astype(float),ring=z['ring'].astype(float),K=K,s=s,环=rg))
def _lin(ID):
    a=ID.animation_data and ID.animation_data.action
    if a:
        for l in a.layers:
            for st in l.strips:
                for b in st.channelbags:
                    for c in b.fcurves:
                        for k in c.keyframe_points:k.interpolation='LINEAR'

def build(side='outside',loc=None,cam=None,dist=1.,ev=None,wet=None,curtain=None,room=None,spikes=False,cut=True,spill=1.,at=(-.40,.80),rot=0.):
    S=bpy.context.scene;_W.clear();out=side=='outside';loc=tuple(loc or LOC);c=D.collections.new('28层的窗_'+side);S.collection.children.link(c);_W.update(集=c,侧=side,k=2**(2.25-(S.view_settings.exposure if ev is None else ev)))
    r=O.new('窗_根',None);r.empty_display_size=.2;c.objects.link(r);_W['根']=r;_W.update(石=m_stone(),雪=m_snow(),冰=m_ice(),漆=m_paint(),腻子=m_putty())
    if out:
        r.location=loc;r.rotation_euler=(0,0,rot);bpy.context.view_layer.update()
        if cut:_cut(loc)
        room=True if room is None else room;_kit(room,True);_panes(.8 if wet is None else wet);_outside(spikes)
        if curtain is not False:_curtains()

        ir=m_metal('窗_旧铁LOOK',(.16,.13,.11),.55)
        for s in(-1,1):
            for z in(.42,1.36,2.36):tube('合页',[(-.050,s*.872,z-.045),(-.050,s*.872,z+.045)],.0075,ir,10);tube('合页头',[(-.050,s*.872,z+.044),(-.050,s*.872,z+.056)],[.0085,.004],ir,10)
        if room:
            l=D.lights.new('窗_涌光','AREA');l.shape='RECTANGLE';l.size,l.size_y=1.7,2.0;l.energy=16.*_W['k']*spill;l.color=(1.,.62,.32);o=_put(O.new('窗_涌光',l));o.location=(.78,0.,1.45);o.rotation_euler=(0,math.radians(90),0);o.visible_camera=False;o.visible_glossy=False;_W['涌光']=o
            sp=O.get('套房窗光')
            if sp:sp.hide_render=True

        e=O.new('窗_平板位',None);e.empty_display_size=.1;_put(e);e.location=(1.72,.27,.7515);e.rotation_euler=(0,0,-math.pi/2-.05);_W['平板位']=e
    else:

        assert cam,'side=inside 要传 cam';r.parent=cam;r.matrix_parent_inverse=Matrix();r.matrix_basis=Matrix(((0,1,0,-at[0]),(0,0,1,-at[1]),(1,0,0,-dist),(0,0,0,1)));_W.update(cam=cam,dist=dist,at=at);bpy.context.view_layer.update()
        _kit(False,False);_panes(.55 if wet is None else wet)
        for o in list(c.objects):
            if o.name.startswith(('窗_杆头','窗_内窗台')):O.remove(o)

        l=D.lights.new('窗_屋里光','AREA');l.size=.5;l.energy=.35*_W['k'];l.color=(1.,.62,.32);o=_put(O.new('窗_屋里光',l));o.location=(1.6,-1.6,1.5);o.rotation_euler=(V((0,-.2,.9))-V(o.location)).to_track_quat('-Z','Y').to_euler();o.visible_glossy=False;o.light_linking.receiver_collection=c;_W['屋里光']=o

        q=Q('窗_灯罩倒影LOOK');p=q.n('ShaderNodeTexCoord').outputs['Object'];x,y,z=q.xyz(p);e=q.f('MULTIPLY',q.r(z,.27,.02,.35,1.),q.f('MULTIPLY_ADD',q.noise(p,30.,3),.3,.85));e=q.f('MULTIPLY',e,q.f('MULTIPLY',q.f('MULTIPLY',q.r(z,.0,.07),q.r(z,.26,.17)),q.r(q.n('ShaderNodeLayerWeight',{0:.5}).outputs['Facing'],.95,.35)));v_=q.n('ShaderNodeValue');v_.name='亮';v_.outputs[0].default_value=1.
        q.i(q.o.inputs[0],q.n('ShaderNodeEmission',{0:q.mix(q.r(z,.25,.05),(1.,.42,.13),(1.,.62,.30)),1:q.f('MULTIPLY',q.f('MULTIPLY',e,v_.outputs[0]),.30*_W['k'])}));q.m.cycles.emission_sampling='NONE';_W['倒影材']=q.m
        n=48;v=[(rr*math.cos(i*math.tau/n),rr*math.sin(i*math.tau/n),h) for rr,h in((.29,0.),(.17,.26)) for i in range(n)];o=mesh('窗_灯罩倒影',v,[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],q.m,smooth=True);o.location=(4.2,at[0]+.95,at[1]+.32)
        for k in('visible_camera','visible_diffuse','visible_shadow','visible_transmission'):setattr(o,k,False)
        _W['灯罩']=o
    bpy.context.view_layer.update();print('28层的窗',side,len(c.objects),'件',sum(len(o.data.polygons) for o in c.objects if o.type=='MESH'),'面');return _W
def _set_time(c,st):
    x=float(np.interp(st,c['t'],np.arange(len(c['t']))));i=min(int(x),len(c['K'])-2);return c['K'][i]+(c['K'][i+1]-c['K'][i])*(x-i),[float(np.interp(st,c['t'],c['ring'][:,j])) for j in range(c['ring'].shape[1])]
def open_curtain(f0,f1,lag=2.):
    """render script"""
    G=.8
    for c in _W['帘']:
        a=f0+(lag if c['s']>0 else 0.);T=(f1-f0)/FPS;ks=c['o'].data.shape_keys;last=int(a+(T+c['t'][-1]-G)*FPS)+2
        for f in range(int(f0)-2,last+1):
            t=(f-a)/FPS;st=0. if t<=0 else t*G/T if t<T else G+t-T;e,rg=_set_time(c,min(st,c['t'][-1]));ks.eval_time=e;ks.keyframe_insert('eval_time',frame=f)
            for q,y in zip(c['环'],rg):q.location.y=c['s']*(1.262-y);q.keyframe_insert('location',index=1,frame=f)
        _lin(ks)
        for q in c['环']:_lin(q)
def set_curtain(x):
    """render script"""
    for c in _W['帘']:
        e,rg=_set_time(c,c['t'][-1] if x>=1 else x*.8);c['o'].data.shape_keys.eval_time=e
        for q,y in zip(c['环'],rg):q.location.y=c['s']*(1.262-y)
def breath(frames,at=None,amount=.72):
    """render script"""
    f0,f1=frames;ins=_W['侧']=='inside'
    if at is None:at=[(-.34,.06,.105,0),(.16,-.12,.090,-9),(-.02,.42,.080,14)] if ins else [(-.52,1.46,.13,0),(-.24,1.54,.12,-6),(.30,1.42,.12,10)]
    if ins:
        c=_W['cam'].data;S=bpy.context.scene;S.frame_set(int(f0));w=_W['dist']*c.sensor_width/c.lens/2;h=w*S.render.resolution_y/S.render.resolution_x;at=[(_W['at'][0]+a*w,_W['at'][1]+b*h,r,d) for a,b,r,d in at]
    for m in _W['内材']:
        N=m.node_tree.nodes
        for i,(y,z,r,d) in enumerate(at[:NB]):
            N[f'哈气{i}_y'].outputs[0].default_value=y;N[f'哈气{i}_z'].outputs[0].default_value=z;a_=N[f'哈气{i}_a'].outputs[0];r_=N[f'哈气{i}_r'].outputs[0];n=24
            for k in range(n+1):
                u=k/n;f=f0+max(0,d)*(1-u)*0+(f1+d*(1 if d<0 else 0)-f0)*u;q=max(0.,(f-f0-max(0,d))/max(1.,f1+min(0,d)-f0-max(0,d)));r_.default_value=r*(1.25-.95*q**1.15);r_.keyframe_insert('default_value',frame=f);a_.default_value=amount*(1-q)**.65 if q<1 else 0.;a_.keyframe_insert('default_value',frame=f)
        _lin(m.node_tree)
def wet(K):
    """render script"""
    for m in _W['内材']:
        o=m.node_tree.nodes['水汽'].outputs[0]
        for f,v in K:o.default_value=v;o.keyframe_insert('default_value',frame=f)
def lamp(K):
    """render script"""
    o=_W['倒影材'].node_tree.nodes['亮'].outputs[0]
    for f,v in K:o.default_value=v;o.keyframe_insert('default_value',frame=f)
def tablet(**k):
    """render script"""
    from props09 import tablet as TB
    bpy.context.view_layer.update();M=_W['平板位'].matrix_world;return TB.build(tuple(M.translation),(0,0,M.to_euler().z),**k)
