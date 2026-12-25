"""render script"""
import bpy,bmesh,math,random,sys,os,traceback
import numpy as np
from mathutils import Vector as V,Matrix,Euler,noise as N3
from mathutils.bvhtree import BVHTree
D=bpy.data;S=bpy.context.scene;A_=sys.argv[sys.argv.index('--')+1:];OUT=A_[0];ONLY=A_[1].split(',') if len(A_)>1 and A_[1] else None;PI=math.pi;R=random.Random(2212)
if S.get('d22'): raise SystemExit('这份已经加过细节：请从 set.py 的原景跑')
S['d22']=1;C=D.collections.new('细节22');S.collection.children.link(C);up=bpy.context.view_layer.update;up();TB=D.objects['TABLE']
def link(o,par=None): C.objects.link(o);o.parent=par;return o
def mesh(n,vs,fs,m,smooth=True,par=None):
    me=D.meshes.new(n);me.from_pydata([tuple(v) for v in vs],[],fs)
    for q in (m if isinstance(m,list) else [m]): me.materials.append(q)
    if smooth and fs: me.shade_smooth()
    return link(D.objects.new(n,me),par)
def emp(n,loc=(0,0,0),rz=0,par=None): o=link(D.objects.new(n,None),par);o.empty_display_size=.05;o.location=loc;o.rotation_euler[2]=rz;return o
def M(n,rgb,r=.5,me=0,**k):
    m=D.materials.new(n);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*rgb,1);p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=me
    for a,b in k.items(): p.inputs[a.replace('_',' ')].default_value=b
    return m
class NT:
    def __init__(s,m): s.t=m.node_tree;s.p=next((n for n in s.t.nodes if n.type=='BSDF_PRINCIPLED'),None)
    def n(s,typ,**k):
        q=s.t.nodes.new(typ)
        for a,b in k.items(): setattr(q,a,b)
        return q
    def set(s,q,i,v):
        if v is None: return
        if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,q.inputs[i])
        else: q.inputs[i].default_value=v
    def m(s,op,a,b=None,c=None,cl=False):
        q=s.n('ShaderNodeMath',operation=op,use_clamp=cl)
        for i,v in enumerate((a,b,c)): s.set(q,i,v)
        return q.outputs[0]
    def noise(s,vec,sc,det=4,rough=.55,dist=0,out=0):
        q=s.n('ShaderNodeTexNoise');s.set(q,'Vector',vec);q.inputs['Scale'].default_value=sc;q.inputs['Detail'].default_value=det;q.inputs['Roughness'].default_value=rough;q.inputs['Distortion'].default_value=dist;return q.outputs[out]
    def edge(s,vec,sc,rnd=1.): q=s.n('ShaderNodeTexVoronoi',feature='DISTANCE_TO_EDGE');s.set(q,0,vec);q.inputs['Scale'].default_value=sc;q.inputs['Randomness'].default_value=rnd;return q.outputs[0]
    def map(s,v,a,b,c=0.,d=1.,sm=True):
        q=s.n('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP' if sm else 'LINEAR')
        for i,x in enumerate((v,a,b,c,d)): s.set(q,i,x)
        return q.outputs[0]
    def mix(s,f,a,b,bt='MIX'):
        q=s.n('ShaderNodeMix',data_type='RGBA',blend_type=bt);s.set(q,0,f);s.set(q,6,a if isinstance(a,bpy.types.NodeSocket) else (*a,1));s.set(q,7,b if isinstance(b,bpy.types.NodeSocket) else (*b,1));return q.outputs[2]
    def crd(s,k='Object'): return s.n('ShaderNodeTexCoord').outputs[k]
    def geo(s,k): return s.n('ShaderNodeNewGeometry').outputs[k]
    def scale(s,v,xyz,rot=(0,0,0)): q=s.n('ShaderNodeMapping');s.set(q,0,v);q.inputs['Scale'].default_value=xyz;q.inputs['Rotation'].default_value=rot;return q.outputs[0]
    def get(s,k):
        i=s.p.inputs[k];return i.links[0].from_socket if i.is_linked else (tuple(i.default_value)[:3] if hasattr(i.default_value,'__len__') else i.default_value)
    def put(s,k,v): s.set(s.p,k,v)
    def bump(s,h,dist,st=1.):
        q=s.n('ShaderNodeBump');q.inputs['Distance'].default_value=dist;q.inputs['Strength'].default_value=st;s.set(q,'Height',h);i=s.p.inputs['Normal']
        if i.is_linked: s.t.links.new(i.links[0].from_socket,q.inputs['Normal'])
        s.t.links.new(q.outputs[0],i)
    def xyz(s,v): q=s.n('ShaderNodeSeparateXYZ');s.set(q,0,v);return q.outputs
    def attr(s,name): q=s.n('ShaderNodeAttribute');q.attribute_name=name;return q.outputs['Fac']
    def val(s,name,v): q=s.n('ShaderNodeValue');q.name=q.label=name;q.outputs[0].default_value=v;return q.outputs[0]
def vcol(o,name,vals): o.data.attributes.new(name,'FLOAT','POINT').data.foreach_set('value',np.asarray(vals,np.float32))
def try_(f):
    if ONLY and f.__name__ not in ONLY: return
    try: f();print('## 好',f.__name__,flush=True)
    except Exception: print('## 坏',f.__name__);traceback.print_exc()
def bvh(o):
    dg=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(dg);me=e.to_mesh();mw=o.matrix_world;b=BVHTree.FromPolygons([mw@v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons]);e.to_mesh_clear();return b
def rug_h(x,y): x-=.25;y+=.95;return .018+.0035*N3.noise(V((x*2.2,y*2.2,2)))+.012*max(0,N3.noise(V((x*.9,y*.9,8)))-.35)+.0005
def drop_z(x,y,z0): up();h=S.ray_cast(bpy.context.evaluated_depsgraph_get(),V((x,y,z0)),V((0,0,-1)));return h[1].z if h[0] else None
def tube(vs,fs,P,r,n=8,cap=True):
    P=[V(p) for p in P];i0=len(vs);k=len(P);r=r if isinstance(r,(list,tuple)) else [r]*k;T=[(P[min(i+1,k-1)]-P[max(i-1,0)]).normalized() for i in range(k)];nn=T[0].orthogonal().normalized()
    for i in range(k):
        nn=(nn-T[i]*nn.dot(T[i])).normalized();bb=T[i].cross(nn);vs.extend(P[i]+(nn*math.cos(2*PI*j/n)+bb*math.sin(2*PI*j/n))*r[i] for j in range(n))
    fs+=[(i0+i*n+j,i0+i*n+(j+1)%n,i0+(i+1)*n+(j+1)%n,i0+(i+1)*n+j) for i in range(k-1) for j in range(n)]
    if cap: fs+=[tuple(i0+j for j in range(n))[::-1],tuple(i0+(k-1)*n+j for j in range(n))]
def ip(x,ks):
    xs=[k[0] for k in ks];ys=[k[1] for k in ks]
    if x<=xs[0]: return ys[0]
    if x>=xs[-1]: return ys[-1]
    i=max(j for j in range(len(xs)) if xs[j]<=x);i=min(i,len(xs)-2);h=xs[i+1]-xs[i];t=(x-xs[i])/h
    d=lambda j:(ys[min(j+1,len(ys)-1)]-ys[max(j-1,0)])/(xs[min(j+1,len(xs)-1)]-xs[max(j-1,0)])
    return ys[i]*(2*t**3-3*t*t+1)+d(i)*h*(t**3-2*t*t+t)+ys[i+1]*(3*t*t-2*t**3)+d(i+1)*h*(t**3-t*t)
def srf(n,m,off=0): return [(off+i*m+j,off+(i+1)*m+j,off+(i+1)*m+j+1,off+i*m+j+1) for i in range(n-1) for j in range(m-1)]
g2=lambda a,b:math.exp(-(a*a+b*b))

SW=[(0,.004),(.015,.016),(.05,.027),(.13,.0355),(.28,.0365),(.42,.0365),(.56,.0415),(.70,.0475),(.80,.0470),(.89,.0395),(.955,.0265),(.985,.0155),(1,.004)]
def terry():
    if 'd22_毛圈布' in D.materials: return
    m=M('d22_毛圈布',(.80,.775,.72),.95,Sheen_Weight=.35,Sheen_Roughness=.5);t=NT(m);p=t.crd();at=t.attr('dirt');c=t.mix(t.map(t.noise(p,60,5),.35,.7),(.83,.81,.765),(.70,.67,.61));c=t.mix(t.m('MULTIPLY',at,t.map(t.noise(p,95,4),.25,.7,.45,1)),c,(.36,.31,.25));oil=t.attr('oil');c=t.mix(t.m('MULTIPLY',oil,t.map(t.noise(p,140,4),.3,.6,.4,1)),c,(.55,.13,.03));t.put('Base Color',c);t.bump(t.edge(p,560),.0012,-1. if False else 1.);t.bump(t.noise(p,900,3),.0006,.7)
    s=M('d22_鞋底胶',(.50,.46,.39),.75);t=NT(s);p=t.crd();t.put('Base Color',t.mix(t.map(t.noise(p,45,5),.35,.7),(.52,.48,.41),(.22,.19,.16)));w=t.n('ShaderNodeTexWave',bands_direction='Y');t.set(w,0,p);w.inputs['Scale'].default_value=75;t.bump(w.outputs[1],.0007,.6)

    vs=[];fs=[];rr=random.Random(2)
    for k in range(7):
        a=rr.uniform(0,6.28);ox,oy=rr.uniform(-.0011,.0011),rr.uniform(-.0011,.0011);h=rr.uniform(.0013,.0021);w=.00030;P=[(-.45,0),(-.55,.6),(0,1.),(.55,.6),(.45,0)];i0=len(vs);lx=rr.uniform(-.0006,.0006)
        for x,z in P:
            for s_ in(-1,1): vs.append((ox+(x*.0011)*math.cos(a)-s_*w*math.sin(a)+lx*z,oy+(x*.0011)*math.sin(a)+s_*w*math.cos(a),z*h-.0002))
        fs+=[(i0+2*i,i0+2*i+1,i0+2*i+3,i0+2*i+2) for i in range(4)]
    q=mesh('d22_毛圈',vs,fs,m);q.hide_render=True;q.hide_viewport=False;q.location=(0,0,-5)
    g=D.node_groups.new('d22_毛圈布','GeometryNodeTree');g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');N=g.nodes.new;K=g.links.new
    i=N('NodeGroupInput');o=N('NodeGroupOutput');d=N('GeometryNodeDistributePointsOnFaces');d.inputs['Density'].default_value=210000;ob=N('GeometryNodeObjectInfo');ob.inputs[0].default_value=q;ob.inputs['As Instance'].default_value=True;n=N('GeometryNodeInstanceOnPoints');rv=N('FunctionNodeRandomValue');rv.data_type='FLOAT_VECTOR';rv.inputs[1].default_value=(.5,.5,6.28);rv.inputs[0].default_value=(-.5,-.5,0);rr_=N('FunctionNodeRotateRotation');rr_.rotation_space='LOCAL';K(d.outputs['Rotation'],rr_.inputs[0]);K(rv.outputs[0],rr_.inputs[1]);j=N('GeometryNodeJoinGeometry')
    K(i.outputs[0],d.inputs[0]);K(d.outputs[0],n.inputs['Points']);K(ob.outputs['Geometry'],n.inputs['Instance']);K(rr_.outputs[0],n.inputs['Rotation']);K(n.outputs[0],j.inputs[0]);K(i.outputs[0],j.inputs[0]);K(j.outputs[0],o.inputs[0])
def slipper(par,name,L,side,seed,worn=.5,oil=0,flat=0.):
    """render script"""
    k=L/.262;rg=random.Random(seed);cx=lambda s:side*.0065*math.sin(PI*min(1,s*1.05))*(1 if s>.3 else .6);hw=lambda s:ip(s,SW)*k**.6;e=emp(name,par=par);mt=D.materials['d22_毛圈布'];ms=D.materials['d22_鞋底胶'];n=64
    rows=[(.5-.5*math.cos(PI*i/(n-1)))*.55+.45*i/(n-1) for i in range(n)]
    def loft(nm,sec,m,attrs=None):
        vs=[];q=len(sec(0.5));dd=[];oo=[]
        for s in rows:
            for x,z,*a in sec(s): vs.append((cx(s)+x,(s-.5)*L,z));dd.append(a[0] if a else 0);oo.append(a[1] if len(a)>1 else 0)
        fs=[(i*q+j,i*q+(j+1)%q,(i+1)*q+(j+1)%q,(i+1)*q+j) for i in range(n-1) for j in range(q)]+[tuple(range(q))[::-1],tuple((n-1)*q+j for j in range(q))];o=mesh(nm,vs,fs,m,True,e);vcol(o,'dirt',dd);vcol(o,'oil',oo);return o
    def curl(s): return .004*max(0,(s-.9)/.1)**2+.0025*max(0,(.06-s)/.06)**2
    def sole(s):
        w=hw(s);c=curl(s);return [(-w+.002,c),(w-.002,c),(w,.0015+c),(w+.0003,.0045+c),(w-.0005,.0062+c),(-w+.0005,.0062+c),(-w-.0003,.0045+c),(-w,.0015+c)]
    def top(s,u):
        d=.0044*g2((s-.13)/.095,u/.75)+.0046*g2((s-.705)/.085,(u+side*.15)/.85)+.0016*g2((s-.42)/.2,(u-side*.55)/.4)
        for a,b,r_ in((-.55,.885,.24),(-.18,.915,.17),(.1,.905,.15),(.36,.885,.15),(.6,.855,.15)): d+=.0024*g2((s-b)/.024,(u*side*-1-a*-1 if False else u-a*side)/r_)
        return d*(.6+.8*worn)
    def pad(s):
        w=hw(s)*.985;c=curl(s)+.0060;P=[(-w,c),(w,c),(w+.0012,c+.0025),(w+.0004,c+.0055)]
        for j in range(17): u=1-2*(j+.5)/17;d=top(s,u);P.append((u*w*.96,c+.0076-d+.0006*N3.noise(V((u*4,s*22,seed))),min(1,d*105*(.35+.65*worn))*1.0,0))
        return P+[(-w-.0004,c+.0055),(-w-.0012,c+.0025)]
    loft('拖鞋底',sole,ms);p=loft('拖鞋垫',pad,mt)

    q=27;m_=26;vs=[];dd=[];oo=[]
    HS=[(.40,.060),(.52,.055),(.64,.047),(.76,.040),(.86,.034),(.93,.027),(.975,.018),(1.0,.0085)]
    def pt(i,j):
        a=PI*j/(q-1);sa=max(0.,math.sin(a));s0=.47+.055*sa**2;s=s0+(1.004-s0)*(i/(m_-1))**.92;w=hw(min(s,.999))*1.045+.0012;co=math.cos(a);x=w*math.copysign(abs(co)**.72,co);z=ip(s,HS)*k**.4*sa**.62
        dip=flat*g2((s-.63)/.13,(co+.25*side)/.55);z*=(1-.62*dip);z+=sa*(.0022*math.sin(s*88+seed+co*2)*g2((s-.66)/.10,0)*(1+flat)+.0042*N3.noise(V((x*26,s*9,seed)))+.002*N3.noise(V((x*70,s*26,seed))))
        x+=.004*flat*sa*side*g2((s-.6)/.2,0);return (cx(min(s,1))+x,(s-.5)*L,.0068+curl(min(s,1))+max(0,z)),s,sa
    for i in range(m_):
        for j in range(q): v,s,sa=pt(i,j);vs.append(v);dd.append(worn*(.55*max(0,1-sa*2.2)+.35*max(0,(s-.9)/.1)));oo.append(oil*max(0,g2((s-.72)/.05,(j/(q-1)-.42)/.09)*1.2+g2((s-.80)/.02,(j/(q-1)-.53)/.03)+g2((s-.655)/.014,(j/(q-1)-.60)/.022)))
    o=mesh('拖鞋面',vs,srf(m_,q),mt,True,e);vcol(o,'dirt',dd);vcol(o,'oil',oo);x=o.modifiers.new('t','SOLIDIFY');x.thickness=.0042;x.offset=-1 if False else 0;x=o.modifiers.new('s','SUBSURF');x.levels=x.render_levels=1
    vv=[];ff=[];tube(vv,ff,[V(pt(0,j)[0])+V((0,-.0008,.0002)) for j in range(q)],.0031,10);b=mesh('拖鞋滚边',vv,ff,D.materials['d22_滚边'],True,e)
    for ob in(p,o): x=ob.modifiers.new('毛圈','NODES');x.node_group=D.node_groups['d22_毛圈布']
    return e
def slippers():
    for o in list(D.collections['拖鞋'].objects): D.objects.remove(o)
    terry();m=M('d22_滚边',(.74,.71,.65),.8,Sheen_Weight=.3);t=NT(m);t.bump(t.noise(t.crd(),1100,2),.0004,.8)
    for n,p,a in(('SLIPPERS_V',(1.12,-1.86,.022),8),('SLIPPERS_M',(.42,-1.72,.022),-35),('SLIPPERS_X',(-.42,-1.84,.022),-4)):
        r=emp(n,p,math.radians(a))
        if n[-1]=='V': q=[slipper(r,'V左',.255,-1,1,.35,0,.15),slipper(r,'V右',.255,1,2,.35,0,.25)];q[0].location=(-.060,-.004,0);q[1].location=(.062,.006,0);q[1].rotation_euler[2]=-.07
        elif n[-1]=='M':
            q=[slipper(r,'M左',.272,-1,3,.8,0,.75),slipper(r,'M右',.272,1,4,.8,0,.45)];q[1].location=(.075,.02,0);q[1].rotation_euler[2]=-.20

            q[0].rotation_mode='XYZ';q[0].rotation_euler=(.03,math.radians(-97),.42);up();z=min((q[0].matrix_world@V(v.co)).z for c in q[0].children for v in c.data.vertices)-r.matrix_world.translation.z;q[0].location=(-.055,-.03,-z)
        else: q=[slipper(r,'X左',.238,-1,5,.6,1,.5),slipper(r,'X右',.238,1,6,.6,0,.35)];q[0].location=(-.057,.012,0);q[1].location=(.060,-.010,0);q[0].rotation_euler[2]=-.20;q[1].rotation_euler[2]=.16

OW=[(0,.006),(.012,.017),(.04,.0275),(.11,.0345),(.24,.0335),(.38,.0335),(.52,.0405),(.66,.0480),(.76,.0485),(.86,.0420),(.94,.0290),(.98,.0170),(1,.005)]
def scale_fish(par,loc,rot,r=.0045):
    m=D.materials.get('d22_鱼鳞')
    if not m: m=M('d22_鱼鳞',(.70,.74,.76),.16,.55,Coat_Weight=1,Coat_Roughness=.05);t=NT(m);m.node_tree.nodes['Principled BSDF'].inputs['Thin Film Thickness'].default_value=420;w=t.n('ShaderNodeTexWave',wave_type='RINGS',rings_direction='Z');t.set(w,0,t.crd());w.inputs['Scale'].default_value=420;t.bump(w.outputs[1],.00006,.7)
    vs=[(0,0,.0009)];n=26
    for q in(.35,.7,1): vs+=[(r*q*math.cos(2*PI*i/n)*(1+.10*math.cos(2*PI*i/n)),r*q*math.sin(2*PI*i/n)*.9,.0009*(1-q*q)+.0002*math.sin(6*PI*i/n)*q) for i in range(n)]
    fs=[(0,1+i,1+(i+1)%n) for i in range(n)]+[(1+k*n+i,1+(k+1)*n+i,1+(k+1)*n+(i+1)%n,1+k*n+(i+1)%n) for k in range(2) for i in range(n)];o=mesh('鱼鳞',vs,fs,m,True,par);o.location=loc;o.rotation_euler=rot;return o
def shoe(par,name,side,seed,L=.302):
    e=emp(name,par=par);n=90;hw=lambda s:ip(s,OW);cx=lambda s:side*.008*math.sin(PI*min(1,s))*(1 if s>.35 else .5)+side*-.004*max(0,(s-.8)/.2);le=D.materials['d22_黑皮'];so=D.materials['d22_大底'];rows=[(.5-.5*math.cos(PI*i/(n-1)))*.5+.5*i/(n-1) for i in range(n)]
    zb=lambda s:ip(s,[(0,.0290),(.2,.0285),(.30,.0265),(.45,.0170),(.58,.0100),(.85,.0100),(1,.0165)])

    vs=[];fs=[]
    def loft(sec,m,nm):
        vs=[];q=len(sec(.5))
        for s in rows: vs+=[(cx(s)+x,(s-.5)*L,z) for x,z in sec(s)]
        return mesh(nm,vs,[(i*q+j,i*q+(j+1)%q,(i+1)*q+(j+1)%q,(i+1)*q+j) for i in range(n-1) for j in range(q)]+[tuple(range(q))[::-1],tuple((n-1)*q+j for j in range(q))],m,True,e)
    def sec(s):
        w=hw(s)+.0042;z=zb(s);t=.0062;b=z-t if s>.27 else 0
        if .255<s<.285: b=(z-t)*(s-.255)/.03
        return [(-w+.0015,b),(w-.0015,b),(w,b+.001),(w*(.985 if s<.27 else 1),z-t),(w+.0006,z-t+.0008),(w+.0006,z-.001),(w-.001,z),(-w+.001,z),(-w-.0006,z-.001),(-w-.0006,z-t+.0008),(-w*(.985 if s<.27 else 1),z-t),(-w,b+.001)]
    o=loft(sec,so,'皮鞋大底');o.data.set_sharp_from_angle(angle=.7)
    vv=[];ff=[]
    for i in range(150):
        s=.30+.70*(i%75)/75;sg=1 if i<75 else -1;s2=min(.999,s+.0055);z=zb(s)+.0004;tube(vv,ff,[(cx(s)+sg*(hw(s)+.0025),(s-.5)*L,z),(cx(s2)+sg*(hw(s2)+.0025),(s2-.5)*L,zb(s2)+.0004)],.00045,5)
    mesh('皮鞋线脚',vv,ff,D.materials['d22_鞋线'],True,e)

    TOP=[(.50,.094),(.56,.083),(.64,.070),(.72,.059),(.80,.052),(.88,.046),(.94,.037),(.98,.024),(1,.006)];COL=[(0,.066),(.06,.069),(.16,.060),(.28,.0535),(.38,.0600),(.46,.074),(.51,.089)];no,ni=9,8;vs=[];salt=[];cr=[]
    for s in rows:
        w=hw(s);z0=zb(s)-.0005;sec_=[]
        if s<.505:
            H=ip(s,COL);wt=w*ip(s,[(0,.70),(.1,.74),(.3,.80),(.5,.66)])
            for j in range(no): t=j/(no-1);sec_.append((w*(1+.055*math.sin(PI*t))*(1-t)+wt*t*(1+.03*math.sin(PI*t)),z0+H*t))
            sec_[-1]=(wt,z0+H-.0012);sec_.append((wt-.0022,z0+H+.0006))
            for j in range(1,ni): t=j/(ni-1);sec_.append(((wt-.0042)*(1-t*.1) if t<.62 else (wt-.0042)*.9*(1-(t-.62)/.38*.93),z0+H-.001-(H-.006)*min(1,t/.62)*min(1,max(0,(s-.010)/.022))**.7))
        else:
            H=ip(s,TOP);m_=no+ni
            for j in range(m_): a=PI/2*j/(m_-1);sec_.append((w*math.cos(a)**.62 if j<m_-1 else 0.0,z0+H*math.sin(a)**.80))
        half=sec_;full=[(x,z) for x,z in half]+[(-x,z) for x,z in half[::-1][(1 if half[-1][0]==0 else 0):]]
        if len(full)<2*(no+ni): full.insert(no+ni,(0,half[-1][1]))
        for x,z in full:
            h=z-z0;f=max(0,g2((s-.665)/.035,0));z+=(.0016*math.sin(s*L*900+x*60)*f*min(1,h/.03))+.0012*N3.noise(V((x*40,s*14,seed)))*min(1,h/.02);x+=.0012*N3.noise(V((s*16,h*40,seed+side)))*(1 if abs(x)>.004 else 0)
            vs.append((cx(s)+x,(s-.5)*L,z));salt.append(max(0,1-abs(h-.0085-.006*N3.noise(V((s*9,x*20,seed*2))))/.0075)*(.6+.8*max(0,N3.noise(V((s*13,x*30,seed+4)))+.35)));cr.append(f)
    q=2*(no+ni);fs=[(i*q+j,i*q+j+1,(i+1)*q+j+1,(i+1)*q+j) for i in range(n-1) for j in range(q-1)]+[tuple(range(q))[::-1],tuple((n-1)*q+j for j in range(q))];o=mesh('皮鞋帮',vs,fs,le,True,e);vcol(o,'salt',np.clip(salt,0,1));me=o.data;x=o.modifiers.new('s','SUBSURF');x.levels=x.render_levels=1
    tp=lambda s,u:(lambda a:V((cx(s)+math.copysign(hw(s)*max(0,math.cos(a))**.62,u),(s-.5)*L,zb(s)+ip(s,TOP)*math.sin(a)**.80)))(PI/2*(1-min(1,abs(u))))

    vv=[];ff=[];tube(vv,ff,[tp(.815+.012*(1-abs(u))**1,u)+V((0,0,.0003)) for u in np.linspace(-.93,.93,41)],.0010,6);tube(vv,ff,[tp(.803+.012*(1-abs(u)),u)+V((0,0,.0002)) for u in np.linspace(-.93,.93,41)],.0005,5);mesh('皮鞋横缝',vv,ff,le,True,e)
    for sg in(-1,1):
        nu,nv=16,9;P=[tp(.512+.150*i/(nu-1)*(1-.12*(j/(nv-1))**2),sg*(.10+.52*j/(nv-1)*(1-.25*i/(nu-1))))+V((0,0,.0016)) for i in range(nu) for j in range(nv)];o=mesh('皮鞋耳',P,srf(nu,nv),le,True,e);x=o.modifiers.new('t','SOLIDIFY');x.thickness=.0030;x.offset=0;x=o.modifiers.new('b','BEVEL');x.width=.0007;x.segments=2
    nu,nv=14,9;P=[]
    for i in range(nu):
        s=.60-.135*i/(nu-1);b=ip(max(s,.505),TOP)+(.010 if s<.505 else 0)*0+max(0,.505-s)*.42
        for j in range(nv): u=(j/(nv-1)-.5)*2;P.append((cx(s)+u*.020,(s-.5)*L,zb(s)+b+.0012-.007*u*u+.0009*math.sin(s*160)))
    o=mesh('皮鞋舌',P,srf(nu,nv),le,True,e);x=o.modifiers.new('t','SOLIDIFY');x.thickness=.0032
    vv=[];ff=[];lc=D.materials['d22_鞋带'];ey=[]
    for r_ in range(5):
        s=.525+.029*r_;a,b=tp(s,-.20),tp(s,.20);ey+=[a,b];mid=(a+b)/2+V((0,0,.0045));tube(vv,ff,[a+V((0,0,.001)),a.lerp(mid,.35)+V((0,0,.0042)),mid,b.lerp(mid,.35)+V((0,0,.0042)),b+V((0,0,.001))],.00145,7)
        if r_<4: c=tp(s+.029,.2);tube(vv,ff,[a+V((0,0,.001)),a.lerp(c,.5)+V((0,0,.0030)),c+V((0,0,.001))],.00130,7)
    k0=tp(.522,0)+V((0,-.002,.0085));rb=random.Random(seed)
    def fall(P): return [V((p.x,p.y,max(p.z,.0018))) for p in P]
    for sg in(-1,1):
        tube(vv,ff,[k0,k0+V((sg*.012,.004,.007)),k0+V((sg*.030,.010,.004)),k0+V((sg*.041,.014,-.010)),k0+V((sg*.036,.004,-.013)),k0+V((sg*.018,-.002,-.002)),k0],.0014,7)
        y=.020+.02*rb.random();sx=cx(.6)+sg*(hw(.6)+.012+.01*rb.random());tube(vv,ff,fall([k0,k0+V((sg*.014,.010,.002)),k0+V((sg*.030,.022,-.016)),k0+V((sg*.044,.026,-.040)),V((sx+sg*.004,k0.y+.035,.012)),V((sx+sg*.012,k0.y+.05+y,.0018)),V((sx+sg*.006,k0.y+.075+y,.0018))]),.0013,7)
    tube(vv,ff,[k0+V((-.005,0,.0005)),k0+V((0,.001,.0025)),k0+V((.005,0,.0005))],.0030,8);mesh('皮鞋带',vv,ff,lc,True,e)

    up();b=BVHTree.FromPolygons([v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons]);vv=[];ff=[];rd=random.Random(seed+9)
    for k in range(260):
        s=rd.uniform(.03,.985);sg=rd.choice((-1,1));o_=V((cx(s)+sg*.09,(s-.5)*L,rd.uniform(.02,.11)));h=b.ray_cast(o_,(V((cx(s),(s-.5)*L,.03))-o_).normalized())
        if not h[0] or h[1].z<-.2: continue
        nn=h[1] if h[1].dot(o_-h[0])>0 else -h[1];c=h[0]+nn*.0005;r=min(.0030,.0006+rd.expovariate(1300));u=nn.orthogonal().normalized();w=nn.cross(u);i0=len(vv);q=10
        for rr,hh in((1,0),(.88,.34),(.5,.58)): vv+=[c+(u*math.cos(2*PI*i/q)+w*math.sin(2*PI*i/q))*r*rr+nn*r*hh for i in range(q)]
        vv.append(c+nn*r*.65);ff+=[(i0+j*q+i,i0+j*q+(i+1)%q,i0+(j+1)*q+(i+1)%q,i0+(j+1)*q+i) for j in range(2) for i in range(q)]+[(i0+2*q+i,i0+2*q+(i+1)%q,i0+3*q) for i in range(q)]
    mesh('皮鞋水珠',vv,ff,D.materials['d22_水'],True,e);return e,b,tp
def puddle(n,cx,cy,r,seed,m,z0,asp=1.,rot=0,na=96,wob=.30,par=None):
    vs=[];pf=((1,0),(.992,.0006),(.975,.0011),(.94,.0015),(.7,.0017),(.05,.0017))
    for q,h in pf:
        for i in range(na): a=2*PI*i/na;rr=r*q*(1+wob*N3.noise(V((math.cos(a)*1.4+seed,math.sin(a)*1.4,seed*.37)))+wob*.5*N3.noise(V((math.cos(a)*4+seed,math.sin(a)*4,3))));x,y=rr*math.cos(a)*asp,rr*math.sin(a);vs.append((cx+x*math.cos(rot)-y*math.sin(rot),cy+x*math.sin(rot)+y*math.cos(rot),z0+h))
    k=len(pf);fs=[(j*na+i,j*na+(i+1)%na,(j+1)*na+(i+1)%na,(j+1)*na+i) for j in range(k-1) for i in range(na)]+[tuple((k-1)*na+i for i in range(na))];return mesh(n,vs,fs,m,True,par)
def water():
    m=D.materials.get('d22_水')
    if not m:
        m=M('d22_水',(1,1,1),.02);t=NT(m);out=next(n for n in t.t.nodes if n.type=='OUTPUT_MATERIAL');tr=t.n('ShaderNodeBsdfTransparent');tr.inputs[0].default_value=(.80,.79,.76,1);gl=t.n('ShaderNodeBsdfGlossy');gl.inputs['Roughness'].default_value=.02;fr=t.n('ShaderNodeFresnel');fr.inputs[0].default_value=1.4;x=t.n('ShaderNodeMixShader');t.set(x,0,t.m('MULTIPLY',t.m('SUBTRACT',1,t.geo('Backfacing')),fr.outputs[0]))
        for i,q in((1,tr),(2,gl)): t.t.links.new(q.outputs[0],x.inputs[i])
        t.t.links.new(x.outputs[0],out.inputs[0])
    return m
def his_shoes():
    water();le=M('d22_黑皮',(.013,.012,.012),.24,Coat_Weight=.55,Coat_Roughness=.10,Specular_IOR_Level=.6);t=NT(le);p=t.crd();sa=t.m('MULTIPLY',t.attr('salt'),t.map(t.noise(p,90,5,.7),.36,.62));c=t.mix(t.map(t.noise(p,26,5),.45,.75),(.012,.011,.011),(.040,.034,.029));t.put('Base Color',t.mix(sa,c,(.60,.59,.56)));t.put('Roughness',t.m('ADD',t.map(t.noise(p,18,4),.35,.7,.13,.36),t.m('MULTIPLY',sa,.5),None,True));t.put('Coat Weight',t.m('MULTIPLY',t.m('SUBTRACT',1,sa),.55));t.bump(t.edge(p,900),.00012,.5);t.bump(t.noise(t.scale(p,(1,5,1)),30,4),.0009,.45)
    so=M('d22_大底',(.020,.017,.015),.45);t=NT(so);p=t.crd();s=t.xyz(p)[2];t.put('Base Color',t.mix(t.m('MULTIPLY',t.map(t.noise(p,60,5,.65),.42,.62),t.map(s,.030,.004,.3,.9)),(.020,.017,.015),(.40,.38,.35)));M('d22_鞋线',(.16,.13,.09),.6);la=M('d22_鞋带',(.016,.015,.015),.55);t=NT(la);t.bump(t.edge(t.crd(),1500),.0003,.8)
    r=emp('HIS_SHOES',(.10,.28,.022),PI);a,_,_=shoe(r,'他左',-1,21);a.location=(-.068,.010,0);a.rotation_euler[2]=.12;b,bt,tp=shoe(r,'他右',1,22);b.location=(.070,-.016,0);b.rotation_euler[2]=-.17
    q=tp(.90,.35);h=bt.find_nearest(q);nn=h[1] if h[1].z>0 else -h[1];scale_fish(b,h[0]+nn*.0006,nn.to_track_quat('Z','Y').to_euler());bt2=a;q=tp(.70,.62);h=bt.find_nearest(q);nn=h[1] if h[1].z>0 else -h[1];scale_fish(b,h[0]+nn*.0006,nn.to_track_quat('Z','X').to_euler(),.0038)
    w=water();puddle('鞋下化水',.012,-.05,.105,3.3,w,.0018,1.25,.4,par=r);puddle('鞋下化水',.150,.075,.022,7.1,w,.0022,1.3,1.,par=r);puddle('鞋下化水',-.145,-.10,.016,5.2,w,.0022,1.1,2.,par=r)

def crumple(seed,mat_,loc,R0=.031,size=(.184,.267),soft=False,name='d22_纸团'):
    g=random.Random(seed);b=bmesh.new();nx,ny=14,20;uv=b.loops.layers.uv.new();W,H=size;vs=[[b.verts.new(((i/nx-.5)*W,(j/ny-.5)*H,0)) for i in range(nx+1)] for j in range(ny+1)]
    for j in range(ny):
        for i in range(nx):
            fc=b.faces.new((vs[j][i],vs[j][i+1],vs[j+1][i+1],vs[j+1][i]))
            for l,(a,d) in zip(fc.loops,((i,j),(i+1,j),(i+1,j+1),(i,j+1))): l[uv].uv=(a/nx,d/ny)
    def fold(n,d,ang):
        bmesh.ops.bisect_plane(b,geom=b.verts[:]+b.edges[:]+b.faces[:],dist=1e-5,plane_co=n*d,plane_no=n)
        for v in b.verts:
            s=v.co.dot(n)-d
            if s>1e-6: v.co-=n*(2*s)*ang
    for k in range(46):
        n=V((g.gauss(0,1),g.gauss(0,1),g.gauss(0,.55 if k<16 else 1))).normalized();ext=max(v.co.dot(n) for v in b.verts);d=R0*g.uniform(.84,1.18) if k>15 else max(R0*g.uniform(.8,1.15),ext*g.uniform(.35,.7))
        if ext>d*1.01:
            if len(b.verts)<5200: fold(n,d,g.uniform(.70 if soft else .74,.92 if soft else 1.))
            else:
                for v in b.verts:
                    s=v.co.dot(n)-d
                    if s>0: v.co-=n*2*s
        if k<16:
            for v in b.verts: v.co+=N3.noise_vector(v.co*28+V((k*3,seed,0)))*(.0052 if soft else .0035)
    for v in b.verts: v.co+=N3.noise_vector(v.co*60+V((seed,0,0)))*(.0032 if soft else .0022)
    if soft:
        L_=b.loops.layers.uv.active;c0=[(0,0),(1,0),(1,1),(0,1)][seed%4]
        for v in b.verts:
            if v.link_loops:
                q=v.link_loops[0][L_].uv;d=math.hypot(q.x-c0[0],q.y-c0[1])
                if d<.30: v.co+=(v.co.normalized()+V((0,0,.25)))*R0*.95*(1-d/.30)**1.3
        for _ in range(1): bmesh.ops.smooth_vert(b,verts=b.verts[:],factor=.35,use_axis_x=True,use_axis_y=True,use_axis_z=True)
    me=D.meshes.new(name);b.to_mesh(me);b.free();me.transform(Euler((g.uniform(0,6),g.uniform(0,6),0)).to_matrix().to_4x4());me.materials.append(mat_);cx=sum((v.co for v in me.vertices),V())/len(me.vertices);z=min(v.co.z for v in me.vertices);me.transform(Matrix.Translation((-cx.x,-cx.y,-z)))
    if soft:
        for v in me.vertices:
            if v.co.z<.007: v.co.z*=.35
    me.shade_smooth()
    if not soft: me.set_sharp_from_angle(angle=math.radians(24))
    o=link(D.objects.new(name,me));o.location=loc;s=o.modifiers.new('s','SOLIDIFY');s.thickness=.00024;s.offset=0;return o
def tissues():
    m=M('d22_纸巾',(.90,.895,.88),.9,Sheen_Weight=.15);t=NT(m);p=t.crd();wet=t.map(t.noise(p,34,4),.50,.60);c=t.mix(wet,(.90,.895,.88),(.60,.60,.585));t.put('Base Color',c);t.put('Roughness',t.m('SUBTRACT',.9,t.m('MULTIPLY',wet,.4)));t.bump(t.edge(p,700),.0003,.8);out=next(n for n in t.t.nodes if n.type=='OUTPUT_MATERIAL');tr=t.n('ShaderNodeBsdfTranslucent');t.set(tr,0,c);x=t.n('ShaderNodeMixShader');t.set(x,0,t.m('MULTIPLY_ADD',wet,.18,.34));t.t.links.new(t.p.outputs[0],x.inputs[1]);t.t.links.new(tr.outputs[0],x.inputs[2]);t.t.links.new(x.outputs[0],out.inputs[0])
    for i,(x_,y,z0,r) in enumerate(((1.105,3.155,1.02,.024),(1.405,3.115,1.02,.028),(4.20,2.25,.5,.026))):
        z=drop_z(x_,y,z0) or (.791 if i<2 else 0);print('## 纸巾落点',i+1,round(z,4));crumple(61+i*7,m,(x_,y,z+.0003),r,(.20,.21),True,f'TISSUE_{i+1}')

    z=drop_z(1.56,3.17,1.02) or .791;r=emp('TISSUE_BOX',(1.56,3.17,z+.0003),.22);cd=M('d22_纸巾盒',(.55,.60,.60),.55);t=NT(cd);p=t.crd();s=t.xyz(p);w=t.n('ShaderNodeTexWave',bands_direction='DIAGONAL');t.set(w,0,p);w.inputs['Scale'].default_value=26;t.put('Base Color',t.mix(t.map(w.outputs[1],.86,.93),t.mix(t.map(t.noise(p,40,4),.3,.7),(.33,.42,.43),(.38,.47,.47)),(.70,.70,.66)));ins=M('d22_盒里',(.42,.36,.28),.9)
    a=.0575;h=.124;n=40;ov=[(.040*math.cos(2*PI*i/n),.017*math.sin(2*PI*i/n)) for i in range(n)]
    def sq(q): c,s=math.cos(2*PI*q/n),math.sin(2*PI*q/n);k=1/max(abs(c),abs(s));return (a*c*k,a*s*k)
    vs=[(x,y,h-.0015*(math.hypot(x,y)<.05)) for x,y in ov]+[(*sq(i),h) for i in range(n)]+[(*[c*(1.012+.01*N3.noise(V((i*.3,1,0)))) for c in sq(i)],h*.5) for i in range(n)]+[(*sq(i),0) for i in range(n)];fs=[(j*n+i,(j+1)*n+i,(j+1)*n+(i+1)%n,j*n+(i+1)%n) for j in range(3) for i in range(n)]+[tuple(3*n+i for i in range(n))[::-1]];o=mesh('纸巾盒',vs,fs,[cd,ins],False,r);x=o.modifiers.new('t','SOLIDIFY');x.thickness=.0009;x.offset=-1 if False else 1;x.material_offset=0
    fl=M('d22_盒口膜',(.85,.87,.88),.12,Alpha=.22);vs=[]
    for i in range(n):
        x,y=ov[i];sl=.0035*(1+1.6*N3.noise(V((i*.35,3,0))));vs+=[(x*1.08,y*1.12,h-.0022),(x*.9,math.copysign(max(sl,abs(y)*.45),y if y else 1)*(1 if abs(x)<.034 else .4),h-.006-.004*N3.noise(V((i*.5,9,0))))]
    mesh('纸巾盒膜',vs,[(2*i,2*i+1,2*((i+1)%n)+1,2*((i+1)%n)) for i in range(n)],fl,True,r)
    vs=[(-.022+.044*i/14,.002*math.sin(i*.9)+.0025*(j-1),h-.012+j*.010+(.006*N3.noise(V((i*.6,j,5))) if j==2 else 0)) for i in range(15) for j in range(3)];mesh('纸巾碎边',vs,srf(15,3),m,True,r)

def ipad():
    dv=D.objects['pr_dev'];w,h=.2816-.017,.2155-.017;r=.0095;n=8;q=[(sx*(w/2-r)+r*math.cos(a0+PI/2*i/(n-1)),sy*(h/2-r)+r*math.sin(a0+PI/2*i/(n-1))) for sx,sy,a0 in((1,1,0),(-1,1,PI/2),(-1,-1,PI),(1,-1,1.5*PI)) for i in range(n)];o=mesh('IPAD_SCREEN',[(x,y,.0051+.00022) for x,y in q],[tuple(range(len(q)))],mm:=M('ipad_map',(0,0,0),.10,Specular_IOR_Level=.5),False,dv);ul=o.data.uv_layers.new()
    for l in o.data.loops: v=o.data.vertices[l.vertex_index].co;ul.data[l.index].uv=(v.x/w+.5,v.y/h+.5)
    t=NT(mm);uv=t.crd('UV');asp=w/h;p=t.scale(uv,(asp,1,1));al=t.val('alive',1.);pu=t.val('pulse',.5);pw=t.val('power',1.)
    wob=t.n('ShaderNodeVectorMath',operation='MULTIPLY_ADD');t.set(wob,0,t.noise(p,2.2,2,out=1));wob.inputs[1].default_value=(.10,.10,0);t.set(wob,2,p);pp=wob.outputs[0]
    def road(vec,sc,wd,rnd=.75): return t.map(t.edge(vec,sc,rnd),wd,wd*.55)
    def grid(sc,rot,wd,asp_):
        s=t.xyz(t.scale(pp,(sc,sc*asp_,1),(0,0,rot)));f=lambda v:t.m('ABSOLUTE',t.m('SUBTRACT',t.m('FRACT',v),.5));return t.map(t.m('MAXIMUM',f(s[0]),t.m('MULTIPLY_ADD',f(s[1]),1.,.5*(1-1/1)) ),.5-wd,.5-wd*.4)
    reg=t.map(t.noise(p,1.6,1),.47,.49);small=t.mix(reg,(0,0,0),(1,1,1));g1=grid(15,.42,.055,.42);g2_=grid(13,-.18,.05,.5);loc=t.m('ADD',t.m('MULTIPLY',g1,reg),t.m('MULTIPLY',g2_,t.m('SUBTRACT',1,reg)))
    main=road(pp,3.1,.016);hw_=road(t.scale(pp,(1,1,1),(0,0,.8)),1.35,.013,.9);wat=t.map(t.m('ADD',t.xyz(pp)[0],t.m('MULTIPLY',t.noise(p,3,3),.35)),1.27,1.285);park=t.map(t.noise(p,2.7,2),.63,.64)
    c=t.mix(park,(.010,.014,.022),(.008,.026,.020));c=t.mix(t.m('MULTIPLY',loc,.75),c,(.022,.031,.048));c=t.mix(main,c,(.055,.075,.105));c=t.mix(hw_,c,(.23,.17,.075));c=t.mix(wat,c,(.004,.018,.045))

    ctr=(.585*asp,.455);dd=t.n('ShaderNodeVectorMath',operation='DISTANCE');t.set(dd,0,p);dd.inputs[1].default_value=(*ctr,0);r_=dd.outputs['Value'];dot=t.map(r_,.0165,.0150);rim=t.map(r_,.0225,.0210)
    col=t.mix(al,(.20,.215,.235),(.035,.26,1.));hr=t.m('MULTIPLY_ADD',pu,.055,.028);halo=t.m('MULTIPLY',t.map(t.m('SUBTRACT',r_,hr),.0015,-.0015),t.m('MULTIPLY',pu,.30));ring=t.m('MULTIPLY',t.map(t.m('ABSOLUTE',t.m('SUBTRACT',r_,hr)),.0032,.0008),pu)
    c=t.mix(halo,c,col);c=t.mix(ring,c,col);c=t.mix(rim,c,(.72,.76,.82));c=t.mix(dot,c,col)

    s=t.xyz(uv);f=lambda a,b,c_,d:t.m('MULTIPLY',t.m('MULTIPLY',t.m('GREATER_THAN',s[0],a),t.m('LESS_THAN',s[0],b)),t.m('MULTIPLY',t.m('GREATER_THAN',s[1],c_),t.m('LESS_THAN',s[1],d)))
    c=t.mix(f(.035,.30,.885,.955),c,(.040,.046,.058));c=t.mix(f(.055,.19,.912,.926),c,(.22,.24,.27));c=t.mix(f(.85,.955,.055,.060),c,(.25,.27,.30));t.put('Emission Color',c);t.put('Emission Strength',t.m('MULTIPLY',pw,1.5));t.put('Roughness',t.map(t.noise(uv,7,6,.65),.35,.7,.06,.30))

def stool_wear():
    m=M('d22_磨痕',(.17,.135,.10),.95);t=NT(m);p=t.crd();t.put('Alpha',t.m('MULTIPLY',t.attr('a'),t.map(t.noise(p,42,5,.7),.30,.62,.18,1.)));t.put('Base Color',t.mix(t.map(t.noise(p,30,4),.35,.7),(.24,.19,.14),(.075,.06,.05)));na,nr=160,13;vs=[];al=[]
    for j in range(nr):
        for i in range(na): u=j/(nr-1);a=2*PI*i/na;r=.172+.086*u+.006*N3.noise(V((math.cos(a)*2,math.sin(a)*2,1)));vs.append((r*math.cos(a),r*math.sin(a),.0028+.0006*N3.noise(V((math.cos(a)*9,math.sin(a)*9,u*3)))));al.append(math.sin(PI*u)**.6*(.80+.45*N3.noise(V((math.cos(a)*1.8,math.sin(a)*1.8,7)))))
    o=mesh('STOOL_WEAR',vs,[(j*na+i,(j+1)*na+i,(j+1)*na+(i+1)%na,j*na+(i+1)%na) for j in range(nr-1) for i in range(na)],m);o.location=(-1.75,.05,.022);vcol(o,'a',np.clip(al,0,1));o.visible_shadow=False

    wm=M('d22_毛球',(.62,.56,.47),.95);vs=[];fs=[]
    for k in range(150):
        a=R.uniform(0,6.28);r=(.268+abs(R.gauss(0,.016))) if k%4 else .165-abs(R.gauss(0,.012));c=V((r*math.cos(a),r*math.sin(a),.0052));s=R.uniform(.0008,.0030);P=[c+V((R.gauss(0,s),R.gauss(0,s),abs(R.gauss(0,s*.6)))) for _ in range(6)];tube(vs,fs,P,[.0002+.0007*s/.003*R.random() for _ in P],5)
    mesh('STOOL_WEAR_毛球',vs,fs,wm,True,o)
for f in(slippers,his_shoes,tissues,ipad,stool_wear): try_(f)
B=os.path.join(os.path.dirname(os.path.abspath(__file__)),'detail_living22_b.py')
if os.path.exists(B): exec(compile(open(B,encoding='utf-8').read(),B,'exec'))
up()
for i in D.images:
    if i.source=='FILE' and not i.packed_file and i.users:
        try: i.pack()
        except Exception as e: print('## 没打包',i.name,e)
print('## 没打包的',[i.name for i in D.images if not i.packed_file and i.source=='FILE' and i.users])
tmp=OUT+'.tmp';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=tmp,compress=True,copy=True,relative_remap=False);os.replace(tmp,OUT);print('## MB',round(os.path.getsize(OUT)/1e6,1),flush=True)
