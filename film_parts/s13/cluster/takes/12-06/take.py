

import bpy,sys,os,math,numpy as np
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'));sys.path.insert(0,os.path.join(ROOT,'lib'))
import s12kit as K
from mathutils import Vector,Matrix,Quaternion

SRC=(.098,10.318)
DISH=(.020,10.232)
def puddle_r(a):
    """render script"""
    a=np.asarray(a,float);lob=np.exp(-((np.angle(np.exp(1j*(a-math.radians(222)))))/.75)**2);l2=np.exp(-((np.angle(np.exp(1j*(a-math.radians(282)))))/.42)**2)
    return .046+.118*lob+.038*l2+.0045*np.sin(5*a+1)+.003*np.sin(11*a+2)+.0018*np.sin(23*a)
def puddle_t(x,y):
    """render script"""
    dx,dy=np.asarray(x)-SRC[0],np.asarray(y)-SRC[1];q=np.hypot(dx,dy)/puddle_r(np.arctan2(dy,dx))+.02*np.sin(x*310+y*140)+.015*np.sin(y*420-x*170)
    return np.where(q<.97,-26-34*np.log(np.clip(1-q/1.02,1e-3,1)),1e6)
def _m(t,op,a,b=None,c=None):
    n=t.nodes.new('ShaderNodeMath');n.operation=op
    for i,v in enumerate((a,b,c)):
        if v is None:continue
        if isinstance(v,(int,float)):n.inputs[i].default_value=v
        else:t.links.new(v,n.inputs[i])
    return n.outputs[0]
def _attr(me,n,q):
    q=np.asarray(q,'f4');v=q.ndim==2;me.attributes.new(n,'FLOAT_VECTOR' if v else 'FLOAT','POINT').data.foreach_set('vector' if v else 'value',q.ravel())
def _gn(name):
    g=bpy.data.node_groups.new(name,'GeometryNodeTree');g.interface.new_socket('G',in_out='INPUT',socket_type='NodeSocketGeometry');g.interface.new_socket('G',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    def at(n,v=False):
        x=g.nodes.new('GeometryNodeInputNamedAttribute');x.data_type='FLOAT_VECTOR' if v else 'FLOAT';x.inputs['Name'].default_value=n;return x.outputs['Attribute']
    def vm(op,a,b):
        n=g.nodes.new('ShaderNodeVectorMath');n.operation=op;g.links.new(a,n.inputs[0]);g.links.new(b,n.inputs['Scale' if op=='SCALE' else 1]);return n.outputs[0]
    def xyz(*q):
        n=g.nodes.new('ShaderNodeCombineXYZ')
        for k,v in enumerate(q):
            if not isinstance(v,(int,float)):g.links.new(v,n.inputs[k])
        return n.outputs[0]
    def sat(a):return _m(g,'MINIMUM',_m(g,'MAXIMUM',a,0.),1.)
    return g,at,vm,xyz,sat
def salt_grains():
    import bmesh
    m=bpy.data.materials.new('盐');m.use_nodes=True;t=m.node_tree;p=t.nodes['Principled BSDF'].inputs;p['Base Color'].default_value=(.90,.91,.92,1);p['IOR'].default_value=1.54;p['Transmission Weight'].default_value=.25;p['Coat Weight'].default_value=.6;p['Coat Roughness'].default_value=.03
    i=t.nodes.new('ShaderNodeObjectInfo');r=t.nodes.new('ShaderNodeMapRange');r.inputs[3].default_value=.04;r.inputs[4].default_value=.45;t.links.new(i.outputs['Random'],r.inputs[0]);t.links.new(r.outputs[0],p['Roughness']);L=[]
    for k,(s,b) in enumerate((((1,1,1),.13),((1.15,.8,.9),.2),((.8,1.25,.65),.09))):
        B=bmesh.new();bmesh.ops.create_cube(B,size=1);bmesh.ops.bevel(B,geom=B.edges[:],offset=b,segments=1,affect='EDGES')
        for v in B.verts:v.co=[v.co[a]*s[a] for a in range(3)]
        me=bpy.data.meshes.new(f'盐粒{k}');B.to_mesh(me);B.free();me.materials.append(m);L.append(bpy.data.objects.new(f'盐粒{k}',me))
    return L
def lathe(name,prof,m,n=64):
    vs=[(r*math.cos(2*math.pi*j/n),r*math.sin(2*math.pi*j/n),z) for r,z in prof for j in range(n)];k=len(prof)
    return K.mesh(name,vs,[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(k-1) for j in range(n)]+[tuple(range(n))[::-1]],m,smooth=True)
def saucer(name,r,h,m):return lathe(name,[(r*.02,.0022),(r*.55,.0022),(r*.62,0),(r*.68,.0),(r*.80,h*.45),(r,h),(r*1.01,h+.0008),(r*.985,h+.0012),(r*.76,h*.52),(r*.60,.0045),(r*.02,.0042)],m)
def mess(off=0,frames=420):
    """render script"""
    O=bpy.data.objects;r=np.random.default_rng(1205);Z=.7362

    lid,bowl=O['盖碗_盖'],O['盖碗']
    vb=np.array([bowl.matrix_world@v.co for v in bowl.data.vertices]);bc=np.array([.17,10.37]);zt=vb[:,2].max();R=np.hypot(*(vb[vb[:,2]>zt-.002][:,:2]-bc).T).max()
    vl=np.array([lid.matrix_world@v.co for v in lid.data.vertices]);lc=(vl.min(0)+vl.max(0))/2;rad=np.hypot(vl[:,0]-lc[0],vl[:,1]-lc[1]);rl=rad.max();z0=vl[rad>rl*.985][:,2].min();lid.data=lid.data.copy();lid.data.transform(Matrix.Translation((-lc[0],-lc[1],-z0))@lid.matrix_world);lid.data.update();lid.parent=None;lid.matrix_world=Matrix.Identity(4)
    print('盖碗沿',R,zt,'盖',rl,z0)
    az=math.radians(214);u=Vector((math.cos(az),math.sin(az),0));th=math.radians(47);H=zt-Z;C=Vector((bc[0],bc[1],Z+.0008))+u*(R+H/math.tan(th)+.001);side=Vector((0,0,1)).cross(u);SET=52
    lid.rotation_mode='QUATERNION';ph=0;q0=None
    for f in range(-6,SET+4):
        s=min(max(f/SET,0),1);A=math.radians(11)*(1-s)**1.15;ph+=2*math.pi*(3.2+7.5*s**1.6)/30;a=A*math.sin(ph) if f<SET else 0;b=A*.35*abs(math.sin(ph)) if f<SET else 0
        d=(-u*math.cos(th+b)+Vector((0,0,1))*math.sin(th+b));q=Quaternion(d,a)@Quaternion(Vector((0,0,1)),a*.25);nn=u*math.sin(th+b)+Vector((0,0,1))*math.cos(th+b)
        M=Matrix((side,nn.cross(side),nn)).transposed().to_quaternion();Q=q@M;lift=rl*abs(math.sin(a))*.75
        if q0 and Q.dot(q0)<0:Q.negate()
        q0=Q.copy();lid.rotation_quaternion=Q;lid.location=C+q@d*rl+Vector((0,0,lift));lid.keyframe_insert('location',frame=f-off);lid.keyframe_insert('rotation_quaternion',frame=f-off)
    K.interp(lid)

    n=230;x=np.linspace(-.075,.185,n);y=np.linspace(10.16,10.40,n);X,Y=np.meshgrid(x,y);T=puddle_t(X,Y);keep=T<1e5;keep=keep[:-1,:-1]&keep[1:,:-1]&keep[:-1,1:]&keep[1:,1:];j,i=np.nonzero(keep);base=j*n+i
    F=np.c_[base,base+1,base+n+1,base+n];us,inv=np.unique(F,return_inverse=True);me=bpy.data.meshes.new('泼出来的茶');me.from_pydata(np.c_[X.ravel()[us],Y.ravel()[us],np.full(len(us),Z-.0004)].tolist(),[],inv.reshape(-1,4).tolist());_attr(me,'T',T.ravel()[us])
    q=np.hypot(X-SRC[0],Y-SRC[1])/puddle_r(np.arctan2(Y-SRC[1],X-SRC[0]));_attr(me,'edge',np.sqrt(np.clip((1-q.ravel()[us])/.16,0,1)));me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    m=bpy.data.materials.new('泼茶');m.use_nodes=True;t=m.node_tree;t.nodes.clear();nd,L=t.nodes.new,t.links.new;tr=nd('ShaderNodeBsdfTransparent');tr.inputs[0].default_value=(.50,.27,.10,1);gl=nd('ShaderNodeBsdfGlossy');gl.inputs['Roughness'].default_value=.03;fr=nd('ShaderNodeFresnel');fr.inputs[0].default_value=1.4;mx=nd('ShaderNodeMixShader');L(fr.outputs[0],mx.inputs[0]);L(tr.outputs[0],mx.inputs[1]);L(gl.outputs[0],mx.inputs[2])
    nz=nd('ShaderNodeTexNoise');nz.noise_dimensions='4D';nz.inputs['Scale'].default_value=55;tc=nd('ShaderNodeTexCoord');L(tc.outputs['Object'],nz.inputs['Vector']);bp=nd('ShaderNodeBump');bp.inputs['Distance'].default_value=.0006;L(nz.outputs[0],bp.inputs['Height']);L(bp.outputs[0],gl.inputs['Normal'])
    for f,w in ((1,0),(frames,frames/30*1.6)):nz.inputs['W'].default_value=w;nz.inputs['W'].keyframe_insert('default_value',frame=f)
    K.interp(t);L(mx.outputs[0],nd('ShaderNodeOutputMaterial').inputs[0]);me.materials.append(m);po=O.new('泼出来的茶',me);bpy.context.scene.collection.objects.link(po);po.visible_shadow=False
    g,at,vm,xyz,sat=_gn('漫开');N,Lk=g.nodes.new,g.links.new;fr=_m(g,'ADD',N('GeometryNodeInputSceneTime').outputs['Frame'],float(off));age=_m(g,'SUBTRACT',fr,at('T'));k=_m(g,'SQRT',sat(_m(g,'DIVIDE',age,9.)))

    h=_m(g,'MULTIPLY',_m(g,'MULTIPLY',k,_m(g,'MINIMUM',at('edge'),1.)),.0019);sp=N('GeometryNodeSetPosition');de=N('GeometryNodeDeleteGeometry');Lk(N('NodeGroupInput').outputs[0],de.inputs[0]);Lk(_m(g,'LESS_THAN',age,-.5),de.inputs[1]);Lk(de.outputs[0],sp.inputs[0]);Lk(xyz(0,0,h),sp.inputs['Offset']);Lk(sp.outputs[0],N('NodeGroupOutput').inputs[0]);po.modifiers.new('漫开','NODES').node_group=g

    por=K.mat('粗瓷碟',(.62,.66,.62),.22,coat=.4);rd=.031;hd=.012;sd=saucer('盐碟',rd,hd,por);sd.rotation_mode='QUATERNION';w=Vector((-.62,-.78,0)).normalized();ax=Vector((0,0,1)).cross(w)
    for f,(dd,zz,an) in ((-8,(0,0,0)),(-5,(.002,.002,12)),(-1,(.010,.018,48)),(4,(.020,.022,84)),(9,(.026,.024,104)),(14,(.029,.0165,140)),(18,(.031,.0145,152)),(23,(.031,.0145,147)),(28,(.031,.0145,150))):
        sd.location=Vector((*DISH,Z))+w*dd+Vector((0,0,zz));sd.rotation_quaternion=Quaternion(ax,math.radians(an));sd.keyframe_insert('location',frame=f-off);sd.keyframe_insert('rotation_quaternion',frame=f-off)

    M=15000;a=r.uniform(0,2*math.pi,M);rr=rd*.72*np.sqrt(r.random(M));p0=np.c_[DISH[0]+rr*np.cos(a),DISH[1]+rr*np.sin(a),Z+.005+r.random(M)*.007*(1-(rr/rd)**2)]
    wa=math.atan2(w.y,w.x);u_=r.random(M);sig=np.where(u_<.72,.42,.95);ang=wa+r.normal(0,1,M)*sig;dist=np.where(u_<.72,.022+np.abs(r.normal(0,.030,M)),.02+r.gamma(1.6,.030,M));lump=1+.25*np.sin(ang*9+1)+.15*np.sin(ang*21);dist*=lump
    rest=np.c_[DISH[0]+w.x*.012+np.cos(ang)*dist,DISH[1]+w.y*.012+np.sin(ang)*dist,np.zeros(M)];s=np.clip(r.lognormal(math.log(.00078),.30,M),.0004,.0018)
    pl=(np.abs(rest[:,0]+.09)<.063)&(np.abs(rest[:,1]-10.30)<.083);rest[pl,2]=.0072
    clean=np.hypot(rest[:,0]+.27,rest[:,1]-9.93)<.17;cell={};order=np.argsort(dist)[::-1]
    for i in order:
        c=(int(rest[i,0]/.0025),int(rest[i,1]/.0025));q=cell.get(c,0);cell[c]=q+1;rest[i,2]+=Z+s[i]*.42+(q//5)*.0007
    s[clean]=0
    roll=r.uniform(.12,.4,M);p1=rest.copy();p1[:,:2]=rest[:,:2]-(rest[:,:2]-p0[:,:2])*roll[:,None];T0=r.uniform(-5,11,M)-dist*30;D=r.uniform(4,8,M)+dist*45;B=5+dist*110
    TW=puddle_t(rest[:,0],rest[:,1]);TW=np.where(TW<1e5,np.maximum(TW,T0+D+B)+r.uniform(2,14,M),1e6);life=r.uniform(14,95,M)*(s/.00078)
    vel=np.zeros((M,3));me=bpy.data.meshes.new('撒了的盐');me.vertices.add(M);me.vertices.foreach_set('co',p0.astype('f4').ravel())
    for n_,q in (('d1',p1-p0),('d2',rest-p1),('rot',r.uniform(0,6.28,(M,3))),('spin',r.normal(0,5,(M,3))),('T',T0),('D',D),('B',B),('hop',.006+dist*r.uniform(.05,.35,M)),('s',s),('TW',TW),('life',life),('fl',(TW<1e5)*r.normal(.6,.3,M))):_attr(me,n_,q)
    so=O.new('撒了的盐',me);bpy.context.scene.collection.objects.link(so);g,at,vm,xyz,sat=_gn('撒盐');N,Lk=g.nodes.new,g.links.new;fr=_m(g,'ADD',N('GeometryNodeInputSceneTime').outputs['Frame'],float(off))
    tau=_m(g,'SUBTRACT',fr,at('T'));A=sat(_m(g,'DIVIDE',tau,at('D')));Bq=sat(_m(g,'DIVIDE',_m(g,'SUBTRACT',tau,at('D')),at('B')));iv=_m(g,'SUBTRACT',1.,Bq);Be=_m(g,'SUBTRACT',1.,_m(g,'MULTIPLY',iv,iv));wet=_m(g,'MAXIMUM',_m(g,'SUBTRACT',fr,at('TW')),0.)
    o_=vm('ADD',vm('SCALE',at('d1',1),A),vm('SCALE',at('d2',1),Be));o_=vm('ADD',o_,xyz(0,0,_m(g,'MULTIPLY',at('hop'),_m(g,'MULTIPLY',_m(g,'MULTIPLY',A,_m(g,'SUBTRACT',1.,A)),4.))))

    diss=sat(_m(g,'DIVIDE',wet,at('life')));dr=_m(g,'MULTIPLY',_m(g,'MULTIPLY',diss,at('fl')),.011);o_=vm('ADD',o_,xyz(_m(g,'MULTIPLY',dr,-.7),_m(g,'MULTIPLY',dr,-.7),0));sc=_m(g,'MULTIPLY',at('s'),_m(g,'POWER',_m(g,'SUBTRACT',1.,diss),.6))
    sp=N('GeometryNodeSetPosition');Lk(N('NodeGroupInput').outputs[0],sp.inputs[0]);Lk(o_,sp.inputs['Offset']);jn=N('GeometryNodeJoinGeometry')
    for G in salt_grains():
        i=N('GeometryNodeObjectInfo');i.inputs['Object'].default_value=G;i.inputs['As Instance'].default_value=True;Lk(i.outputs['Geometry'],jn.inputs[0])
    p=N('GeometryNodeMeshToPoints');Lk(sp.outputs[0],p.inputs[0]);q=N('GeometryNodeInstanceOnPoints');Lk(p.outputs[0],q.inputs['Points']);Lk(jn.outputs[0],q.inputs['Instance']);q.inputs['Pick Instance'].default_value=True
    Lk(vm('ADD',at('rot',1),vm('SCALE',at('spin',1),_m(g,'ADD',A,Be))),q.inputs['Rotation']);Lk(sc,q.inputs['Scale']);Lk(q.outputs[0],N('NodeGroupOutput').inputs[0]);so.modifiers.new('盐','NODES').node_group=g

    pd=saucer('花生碟',.040,.014,por);pd.location=(-.215,10.335,Z);pm=K.mat('花生',(.44,.24,.10),.6);pt=pm.node_tree;nz=pt.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=260;bp=pt.nodes.new('ShaderNodeBump');bp.inputs['Distance'].default_value=.0008;pt.links.new(nz.outputs[0],bp.inputs['Height']);pt.links.new(bp.outputs[0],pt.nodes['Principled BSDF'].inputs['Normal'])
    prof=[(.0003,-.0145)]+[(.0062*math.sqrt(max(0,1-(z/.0145)**2))*(1-.22*math.exp(-(z/.0035)**2)),z) for z in np.linspace(-.0135,.0135,13)]+[(.0003,.0145)];P0=None
    for i in range(17):
        o=lathe('花生',prof,pm,14) if P0 is None else O.new('花生',P0)
        if P0 is None:P0=o.data
        else:bpy.context.scene.collection.objects.link(o)
        a=i*2.4;q=.024*math.sqrt((i%11)/11);o.location=(-.215+q*math.cos(a),10.335+q*math.sin(a),Z+.011+(.009 if i>10 else 0));o.rotation_euler=(math.pi/2+r.normal(0,.2),r.uniform(0,3),r.uniform(0,6.28));o.scale=(1,1,r.uniform(.8,1.05))
    return dict(lid=lid,bowl=bowl,dish=sd,salt=so,tea=po)

N=480;S=K.start(N,exposure=.25);O=bpy.data.objects;C=S.collection;TOP=.7355;f_=np.arange(1,N+1.);T_=(f_-1)/30
TRAY_SWAP=398
L0=K.look(N,table=1.15)
MS=mess(off=419,frames=N)
STREAMS=[]

def dense(P,ds=.001,smooth=0):
    """render script"""
    P=np.asarray(P,float);P=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]);out=[]
    for i in range(1,len(P)-2):
        a,b,c,d=P[i-1:i+3];tt=lambda u,v:max(np.linalg.norm(v-u)**.5,1e-6)
        t0=0;t1=t0+tt(a,b);t2=t1+tt(b,c);t3=t2+tt(c,d);t=np.linspace(t1,t2,200,endpoint=False)[:,None]
        A1=(t1-t)/(t1-t0)*a+(t-t0)/(t1-t0)*b;A2=(t2-t)/(t2-t1)*b+(t-t1)/(t2-t1)*c;A3=(t3-t)/(t3-t2)*c+(t-t2)/(t3-t2)*d
        B1=(t2-t)/(t2-t0)*A1+(t-t0)/(t2-t0)*A2;B2=(t3-t)/(t3-t1)*A2+(t-t1)/(t3-t1)*A3;out.append((t2-t)/(t2-t1)*B1+(t-t1)/(t2-t1)*B2)
    X=np.vstack(out+[P[-2:-1]]);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(X,axis=0),axis=1))];q=np.arange(0,s[-1],ds);return np.stack([np.interp(q,s,X[:,k]) for k in range(3)],1)
Z=TOP
MAIN=[(.066,10.318,Z),(.053,10.355,Z),(.030,10.386,Z),(-.008,10.406,Z),(-.05,10.412,Z),(-.095,10.404,Z),(-.130,10.378,Z),(-.147,10.335,Z),(-.159,10.28,Z),(-.166,10.215,Z),(-.145,10.155,Z),(-.095,10.108,Z),(-.035,10.062,Z),
      (.02,10.022,Z),(.08,10.000,Z),(.145,10.000,Z),(.22,10.024,Z),(.305,10.07,Z),(.365,10.125,Z),(.397,10.185,Z),(.397,10.235,Z),(.365,10.265,Z),(.30,10.272,Z),(.213,10.264,Z),(.13,10.262,Z),(.05,10.262,Z),(-.002,10.265,Z),(-.050,10.268,Z)]
PRE=[(.092,10.262,Z),(.080,10.288,Z)]
R=dense(MAIN);LEN=(len(R)-1)*.001
def s_at(x,y,lo=0,hi=9):
    i=np.arange(len(R));d=np.hypot(R[:,0]-x,R[:,1]-y)+(~((i*.001>=lo)&(i*.001<=hi)))*9;return float(np.argmin(d))*.001
S_IN=s_at(.392,10.172,1.0);S_OUT=s_at(.213,10.264,1.3);S_CUP=s_at(.085,9.999,.4,1.1);print('手机',s_at(-.159,10.28),'茶杯',S_CUP);print('全长',round(LEN,3),'进洞',S_IN,'出洞',S_OUT)
def at(P,s):
    s=np.atleast_1d(s)/.001;i=np.clip(s.astype(int),0,len(P)-2);t=(s-i)[:,None];return P[i]*(1-t)+P[i+1]*t
def sm(P,w):
    k=np.exp(-np.linspace(-2.5,2.5,2*w+1)**2);k/=k.sum();Q=np.vstack([P[0]+(P[0]-P[1])*np.arange(w,0,-1)[:,None],P,P[-1]+(P[-1]-P[-2])*np.arange(1,w+1)[:,None]]);return np.stack([np.convolve(Q[:,a],k,'valid') for a in range(3)],1)

q=lambda *a:np.array(a)
camK=q((0,-.045),(1.0,.025),(2.0,.085),(3.0,.125),(4.2,.175),(5.0,.26),(6.2,.46),(7.3,S_CUP-.085),(8.4,S_CUP+.065),(9.6,S_CUP+.175),(10.7,S_IN-.105),(11.35,S_IN-.015),(11.7,S_IN+.04),(12.55,S_OUT-.012),(13.0,S_OUT+.05))
sc=K._spline(camK[:,0],camK[:,1:],np.minimum(T_,13.0))[:,0]
gap=np.interp(T_,(0,1,2,3,4.4,5.6,11,12.2,13),(.070,.100,.13,.165,.185,.125,.115,.115,.12))
hd=sc+gap+.0035*K.noise(N,5,1.6)+.002*K.noise(N,6,4)
e0=int(12.4*30);t=np.clip((f_-1-e0)/60,0,1);hd[e0:]=(hd[e0]+(LEN-.004-hd[e0])*(1-(1-t)**2.6))[e0:]
hd=np.maximum.accumulate(hd)

def water_mat():
    m=bpy.data.materials.new('茶水_活的');m.use_nodes=True;t=m.node_tree;t.nodes.clear();n=t.nodes.new;L=t.links.new
    o=n('ShaderNodeOutputMaterial');g=n('ShaderNodeBsdfGlass');g.inputs['Color'].default_value=(.95,.84,.66,1);g.inputs['IOR'].default_value=1.333;g.inputs['Roughness'].default_value=0
    tr=n('ShaderNodeBsdfTransparent');tr.inputs[0].default_value=(.86,.72,.55,1);lp=n('ShaderNodeLightPath');mx=n('ShaderNodeMixShader');L(lp.outputs['Is Shadow Ray'],mx.inputs[0]);L(g.outputs[0],mx.inputs[1]);L(tr.outputs[0],mx.inputs[2]);L(mx.outputs[0],o.inputs[0]);return m
WM=water_mat()
def group():
    """render script"""
    g=bpy.data.node_groups.new('水头','GeometryNodeTree');g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');return g
def stream(name,P,W,H,head,start_flat=False,ln=1.35,seed=0,M=25,shiver=None):
    """render script"""
    n=len(P);r=np.random.default_rng(seed);s=np.arange(n)*.001
    def wob(hz,sd):
        v=np.random.default_rng(sd).normal(0,1,int(s[-1]*hz)+8);x=s*hz+2;i=x.astype(int);t=x-i;t=t*t*(3-2*t);return v[i]*(1-t)+v[i+1]*t
    T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1)[:,None];sd=np.stack([-T[:,1],T[:,0],0*T[:,0]],1);sd/=np.linalg.norm(sd,axis=1)[:,None];up=np.cross(T,sd)
    w=W*np.clip(1+.16*wob(28,seed+1)+.10*wob(70,seed+2),.6,1.5);h=H*np.clip(1+.07*wob(30,seed+3),.8,1.25);off=.0012*wob(22,seed+4)
    w*=np.clip(s/.012,0,1)**.5
    P=P+sd*off[:,None]
    rail=K.mesh(name+'_路',[tuple(p) for p in P],[]);rail.hide_render=True;me=rail.data
    for k,v in(('side',sd),('up',up),('whn',np.stack([w,h,0*w],1))):me.attributes.new(k,'FLOAT_VECTOR','POINT').data.foreach_set('vector',v.astype('f4').ravel())
    L=s[-1];tt=[0];d=.00025
    while tt[-1]<L+.02:tt.append(tt[-1]+d);d=min(d*1.06,.0016)
    tt=np.array(tt);u=np.sin(np.linspace(-1,1,M)*math.pi/2);NR=len(tt);A,B=np.meshgrid(tt,u,indexing='ij')
    vs=np.stack([A.ravel(),B.ravel(),0*A.ravel()],1);idx=np.arange(NR*M).reshape(NR,M);fs=np.stack([idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]],-1).reshape(-1,4)
    o=K.mesh(name,[tuple(v) for v in vs],[tuple(int(i) for i in f) for f in fs],WM,smooth=True)
    e=bpy.data.objects.new(name+'_头',None);C.objects.link(e);sh=shiver if shiver is not None else np.zeros(N)
    for i in range(N):e.location=(head[i],sh[i],0);e.keyframe_insert('location',frame=i+1)
    K.interp(e)
    g=group();n_=g.nodes.new;lk=g.links.new
    def M_(op,*a):
        x=n_('ShaderNodeMath');x.operation=op
        for i,v in enumerate(a):
            if isinstance(v,(int,float)):x.inputs[i].default_value=v
            else:lk(v,x.inputs[i])
        return x.outputs[0]
    def V_(op,a,b):
        x=n_('ShaderNodeVectorMath');x.operation=op;lk(a,x.inputs[0]);lk(b,x.inputs['Scale' if op=='SCALE' else 1]);return x.outputs[0]
    def ex(t,c,wd):
        z=M_('DIVIDE',M_('SUBTRACT',t,c),wd);return M_('EXPONENT',M_('MULTIPLY',M_('MULTIPLY',z,z),-1.))
    gi=n_('NodeGroupInput');go=n_('NodeGroupOutput');ps=n_('GeometryNodeInputPosition');sx=n_('ShaderNodeSeparateXYZ');lk(ps.outputs[0],sx.inputs[0]);t,uu=sx.outputs[0],sx.outputs[1]
    oh=n_('GeometryNodeObjectInfo');oh.inputs[0].default_value=e;hx=n_('ShaderNodeSeparateXYZ');lk(oh.outputs['Location'],hx.inputs[0]);hh,shv=hx.outputs[0],hx.outputs[1]
    ra=n_('GeometryNodeObjectInfo');ra.inputs[0].default_value=rail;ss=M_('MINIMUM',M_('MAXIMUM',M_('SUBTRACT',hh,t),0.),L-.0011);ix=M_('DIVIDE',ss,.001);fl=M_('FLOOR',ix);fr=M_('SUBTRACT',ix,fl)
    def samp(attr):
        res=[]
        for k in(0.,1.):
            x=n_('GeometryNodeSampleIndex');x.data_type='FLOAT_VECTOR';x.domain='POINT';x.clamp=True;lk(ra.outputs['Geometry'],x.inputs['Geometry'])
            if attr:a=n_('GeometryNodeInputNamedAttribute');a.data_type='FLOAT_VECTOR';a.inputs['Name'].default_value=attr
            else:a=n_('GeometryNodeInputPosition')
            val=[i for i in x.inputs if i.name=='Value' and i.enabled][0];lk(a.outputs[0],val);lk(M_('ADD',fl,k),x.inputs['Index']);res.append([i for i in x.outputs if i.enabled][0])
        d=V_('SUBTRACT',res[1],res[0]);return V_('ADD',res[0],V_('SCALE',d,fr))
    P0,sd_,up_,wh=samp(None),samp('side'),samp('up'),samp('whn');wx=n_('ShaderNodeSeparateXYZ');lk(wh,wx.inputs[0])
    qn=M_('SUBTRACT',1.,M_('MINIMUM',M_('DIVIDE',t,W*ln),1.));nose=M_('SQRT',M_('MAXIMUM',M_('SUBTRACT',1.,M_('MULTIPLY',qn,qn)),0.))
    blob=ex(t,W*1.7,W*1.6);grown=M_('MINIMUM',M_('MAXIMUM',M_('MULTIPLY',hh,80.),0.),1.)
    tm=n_('GeometryNodeInputSceneTime');nz=n_('ShaderNodeTexNoise');nz.noise_dimensions='2D';cx=n_('ShaderNodeCombineXYZ');lk(M_('MULTIPLY',ss,170.),cx.inputs[0]);lk(M_('MULTIPLY',tm.outputs['Seconds'],3.2),cx.inputs[1]);lk(cx.outputs[0],nz.inputs['Vector']);nz.inputs['Scale'].default_value=1;nz.inputs['Detail'].default_value=1;rip=M_('SUBTRACT',nz.outputs[0],.5)
    wd=M_('MULTIPLY',M_('MULTIPLY',M_('MULTIPLY',wx.outputs[0],nose),grown),M_('ADD',M_('ADD',.84,M_('MULTIPLY',blob,.36)),M_('MULTIPLY',shv,blob)))
    ht=M_('MULTIPLY',M_('MULTIPLY',M_('MULTIPLY',wx.outputs[1],M_('POWER',nose,1.15)),grown),M_('ADD',M_('ADD',M_('ADD',.80,M_('MULTIPLY',blob,.42)),M_('MULTIPLY',rip,.42)),M_('MULTIPLY',M_('MULTIPLY',shv,blob),-1.6)))
    prof=M_('POWER',M_('MAXIMUM',M_('SUBTRACT',1.,M_('POWER',M_('ABSOLUTE',uu),2.5)),0.),.58)
    pos=V_('ADD',V_('ADD',P0,V_('SCALE',sd_,M_('MULTIPLY',uu,wd))),V_('SCALE',up_,M_('SUBTRACT',M_('MULTIPLY',ht,prof),.00015)))
    sp=n_('GeometryNodeSetPosition');lk(gi.outputs[0],sp.inputs[0]);lk(pos,sp.inputs['Position']);lk(sp.outputs[0],go.inputs[0]);md=o.modifiers.new('水','NODES');md.node_group=g;STREAMS.append((P,np.asarray(head),W));return o,P
shv=np.where(T_>13.2,.075*np.sin(2*np.pi*4.1*T_)*np.exp(-np.clip(T_-13.2,0,9)*.45)+.02*K.noise(N,77,5),.02*K.noise(N,78,4))
main,RP=stream('水道',R,.0088,.0036,hd,seed=11,shiver=shv)

def fork(name,s0,pts,delay,dur,W,seed):
    a=R[int(s0*1000)];P=dense([tuple(a)]+[(x,y,Z) for x,y in pts]);L=(len(P)-1)*.001;f0=int(np.argmax(hd>s0+.01))+int(delay*30);t=np.clip((np.arange(N)-f0)/(dur*30),0,1);h=np.where(np.arange(N)<f0,-.01,(1-(1-t)**2.2)*(L-.003)+.001*K.noise(N,seed,2));return stream(name,P,W,W*.40,h,seed=seed,M=17,shiver=.03*K.noise(N,seed+1,4))
fork('岔1',s_at(-.05,10.412,0,.5),[(-.080,10.426),(-.120,10.434),(-.165,10.430)],.05,2.2,.0050,31)
fork('岔2',s_at(-.166,10.215,.2,.8),[(-.188,10.18),(-.222,10.150),(-.246,10.110),(-.245,10.060)],.0,2.6,.0056,41)
fork('岔3',s_at(.18,10.010,.6,1.1),[(.215,9.992),(.255,9.970),(.300,9.960),(.345,9.968)],.0,2.6,.0056,51)

def drops():
    r=np.random.default_rng(9);vs=[];fs=[]
    for i in range(150):
        s=r.uniform(.12,LEN-.02);p=R[int(s*1000)];T=R[min(int(s*1000)+3,len(R)-1)]-p;n=np.array([-T[1],T[0]]);n/=np.linalg.norm(n)+1e-9;d=r.choice([-1,1])*r.uniform(.013,.045)**1.;c=p[:2]+n*d
        if S_IN-.02<s<S_OUT+.02 or (abs(c[0]+.09)<.075 and abs(c[1]-10.3)<.09):continue
        if np.min(np.hypot(R[:,0]-c[0],R[:,1]-c[1]))<.0125:continue
        a=r.uniform(.0006,.0026);b0=len(vs)
        for j in range(5):
            z=math.cos(j/5*math.pi/2);rr=math.sin((j/5)**1*math.pi/2) if j else 0
            for k in range(12):vs.append((c[0]+a*math.cos(k*math.pi/6)*(1-(j/5)**2.4),c[1]+a*r.uniform(.99,1.01)*math.sin(k*math.pi/6)*(1-(j/5)**2.4),Z-.0001+a*.62*(1-(1-(j/5))**2)))
        for j in range(4):
            for k in range(12):fs.append((b0+j*12+k,b0+j*12+(k+1)%12,b0+(j+1)*12+(k+1)%12,b0+(j+1)*12+k))
        fs.append(tuple(range(b0+48,b0+60)))
    K.mesh('小水珠',vs,fs,WM,smooth=True)
drops()

def wood():
    m=O['桌板'].material_slots[0].material;t=m.node_tree;n=t.nodes.new;L=t.links.new;p=t.nodes['Principled BSDF'];tc=t.nodes['Texture Coordinate'].outputs['Object']
    def noise(scale,vec=(1,1,1),det=3,rot=0):
        mp=n('ShaderNodeMapping');mp.inputs['Scale'].default_value=vec;mp.inputs['Rotation'].default_value=(0,0,rot);L(tc,mp.inputs[0]);x=n('ShaderNodeTexNoise');x.inputs['Scale'].default_value=scale;x.inputs['Detail'].default_value=det;L(mp.outputs[0],x.inputs['Vector']);return x.outputs[0]
    def rng(a,*v):
        x=n('ShaderNodeMapRange')
        for i,k in enumerate(v):x.inputs[i+1].default_value=k
        L(a,x.inputs[0]);return x.outputs[0]
    def ma(op,a,b):
        x=n('ShaderNodeMath');x.operation=op
        for i,k in enumerate((a,b)):
            if isinstance(k,(int,float)):x.inputs[i].default_value=k
            else:L(k,x.inputs[i])
        return x.outputs[0]
    pore=rng(noise(1,(55,1500,1500),2),.60,.70,0,1);fib=noise(1,(18,620,620),4);scr=ma('ADD',rng(noise(1,(9,1100,900),1,.5),.70,.725,0,1),rng(noise(1,(7,900,900),1,-1.1),.72,.74,0,1));dust=rng(noise(900,det=2),.70,.80,0,1);smear=rng(noise(26,det=5),.42,.68,0,1)
    old=p.inputs['Base Color'].links[0].from_socket;mx=n('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';L(rng(ma('MULTIPLY',pore,1.),0,1,0,.75),mx.inputs[0]);L(old,mx.inputs[6]);mx.inputs[7].default_value=(.16,.09,.07,1)
    m2=n('ShaderNodeMix');m2.data_type='RGBA';m2.blend_type='MULTIPLY';m2.inputs[0].default_value=.55;L(mx.outputs[2],m2.inputs[6]);cr=n('ShaderNodeCombineColor');v=rng(fib,.3,.7,.55,1.35)
    for i in range(3):L(v,cr.inputs[i])
    L(cr.outputs[0],m2.inputs[7]);m3=n('ShaderNodeMix');m3.data_type='RGBA';L(rng(ma('MAXIMUM',dust,ma('MULTIPLY',scr,.35)),0,1,0,.30),m3.inputs[0]);L(m2.outputs[2],m3.inputs[6]);m3.inputs[7].default_value=(.42,.36,.31,1);L(m3.outputs[2],p.inputs['Base Color'])
    cr0=p.inputs['Coat Roughness'].links[0].from_socket;L(ma('ADD',cr0,ma('ADD',ma('MULTIPLY',smear,.10),ma('MULTIPLY',dust,.3))),p.inputs['Coat Roughness']);L(rng(fib,.3,.7,.22,.42),p.inputs['Roughness'])
    b=n('ShaderNodeBump');b.inputs['Strength'].default_value=.45;b.inputs['Distance'].default_value=.00025;L(ma('SUBTRACT',ma('MULTIPLY',fib,.5),ma('ADD',pore,ma('MULTIPLY',scr,.6))),b.inputs['Height']);L(b.outputs[0],p.inputs['Normal']);b2=n('ShaderNodeBump');b2.inputs['Strength'].default_value=.22;b2.inputs['Distance'].default_value=.0002;L(ma('MULTIPLY',scr,-1.),b2.inputs['Height']);L(b2.outputs[0],p.inputs['Coat Normal'])
_t=O['桌板'].material_slots[0].material
if _t.name.startswith('缅甸花梨木') and not _t.get('done') and _t.node_tree.nodes.get('Principled BSDF') and _t.node_tree.nodes['Principled BSDF'].inputs['Coat Roughness'].is_linked:wood()
else:print('桌面已换新材质，跳过微距补丁')

def ring(x,y,r,seed,w=.0016,a=.75):
    m=bpy.data.materials.new('旧茶渍');m.use_nodes=True;t=m.node_tree;p=t.nodes['Principled BSDF'].inputs;p['Base Color'].default_value=(.022,.008,.004,1);p['Roughness'].default_value=.4
    nz=t.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=90;nz.inputs['Detail'].default_value=4;mr=t.nodes.new('ShaderNodeMapRange')
    for i,v in enumerate((.34,.62,0,a)):mr.inputs[i+1].default_value=v
    tc=t.nodes.new('ShaderNodeTexCoord');t.links.new(tc.outputs['Object'],nz.inputs['Vector']);t.links.new(nz.outputs[0],mr.inputs[0]);t.links.new(mr.outputs[0],p['Alpha'])
    g=np.random.default_rng(seed);n=96;ph=g.uniform(0,6,3);vs=[]
    for i in range(n):
        q=2*math.pi*i/n;k=1+.006*math.sin(2*q+ph[0]);ww=w*(1+.5*math.sin(3*q+ph[1])+.3*math.sin(7*q+ph[2]));vs+=[((r*k-ww)*math.cos(q),(r*k-ww)*math.sin(q),0),((r*k+ww*.4)*math.cos(q),(r*k+ww*.4)*math.sin(q),0)]
    o=K.mesh('旧茶渍圈',vs,[(2*i,2*i+1,(2*i+3)%(2*n),(2*i+2)%(2*n)) for i in range(n)],m);o.location=(x,y,Z+.00012+seed*1e-6)
for i,(x,y,r) in enumerate(((-.125,10.118,.030),(-.012,10.082,.036),(.255,10.075,.038),(.33,10.02,.033),(.17,9.90,.036),(-.255,10.36,.033),(.10,10.215,.030))):ring(x,y,r,i+1)

def crumbs():
    r=np.random.default_rng(21);vs=[];fs=[];mi=[]
    for i in range(500):
        s=r.uniform(.1,LEN);p=R[int(s*1000)-1];a=r.uniform(0,6.28);d=abs(r.normal(0,.05))+.010;c=(p[0]+d*math.cos(a),p[1]+d*math.sin(a))
        if np.min(np.hypot(R[:,0]-c[0],R[:,1]-c[1]))<.0105 or not(9.76<c[1]<10.65) or (abs(c[0]+.09)<.07 and abs(c[1]-10.3)<.085):continue
        k=r.integers(3);L=(r.uniform(.00012,.0003),r.uniform(.0004,.0010),r.uniform(.0005,.0014))[k];w=(L,L*.35,L*.10)[k];h=(L,L*.3,.00006)[k];q=r.uniform(0,3.14);X=np.array((math.cos(q),math.sin(q)));Y=np.array((-X[1],X[0]));b=len(vs)
        for z in(0,h):
            for u,v in((-1,-1),(1,-1),(1,1),(-1,1)):x=np.array(c)+X*u*L*r.uniform(.7,1)+Y*v*w*r.uniform(.7,1);vs.append((x[0],x[1],Z+z))
        for f in((4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):fs.append(tuple(b+j for j in f));mi.append(k)
    o=K.mesh('碎屑',vs,fs,K.mat('灰粒',(.55,.52,.47),.8));o.data.materials.append(K.mat('茶末',(.05,.028,.014),.6));o.data.materials.append(K.mat('纤维',(.6,.6,.58),.8));o.data.polygons.foreach_set('material_index',mi)
crumbs()

lf=[(-.0052,0,0),(-.002,.0016,.0004),(.002,.0018,.0006),(.0058,.0002,.0012),(.002,-.0014,.0004),(-.002,-.0015,0)];leaf=K.mesh('茶叶',lf,[(0,1,5),(1,2,4,5),(2,3,4)],K.mat('泡开的茶叶',(.06,.05,.012),.35,coat=.6));leaf.rotation_mode='XYZ'
sl=np.maximum(hd-.024-.004*K.noise(N,91,.7),.004);PL=at(RP,sl);DL=at(RP,sl+.004)-PL;la=np.unwrap(np.arctan2(DL[:,1],DL[:,0]))+.55*K.noise(N,92,.6)
for i in range(N):leaf.location=(PL[i,0]+.0022*math.sin(i*.04),PL[i,1],PL[i,2]+.0037);leaf.rotation_euler=(.12*math.sin(i*.21),.1*math.sin(i*.17),la[i]);leaf.keyframe_insert('location',frame=i+1);leaf.keyframe_insert('rotation_euler',frame=i+1)
K.interp(leaf)

tray=O['茶盘'];tun=tray.copy();tun.data=tray.data.copy();tun.name='茶盘_有洞';C.objects.link(tun)
import bmesh
B=bmesh.new();B.from_mesh(tun.data);B.verts.ensure_lookup_table();bmesh.ops.delete(B,geom=[B.verts[i] for i in range(56)],context='VERTS');B.to_mesh(tun.data);B.free()
IM=tray.matrix_world.inverted();dark=K.mat('盘底旧竹',(.035,.016,.008),.55)
def box(name,x0,x1,y0,y1,z0,z1,m,M=None):
    v=[(x,y,z) for z in(z0,z1) for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1))];o=K.mesh(name,v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    if M:o.matrix_world=M
    return o
pin=IM@Vector((.392,10.172,Z));pou=IM@Vector((.213,10.264,Z));hx,hy=.23,.14;tb=tray.material_slots[0].material;G=.034
skirt=[box('盘脚',a,b,c,d,.0002,.0282,dark,tray.matrix_world.copy()) for a,b,c,d in((-hx+.002,pin.x-G,-hy+.002,-hy+.012),(pin.x+G,hx-.002,-hy+.002,-hy+.012),(-hx+.002,hx-.002,hy-.012,hy-.002),(hx-.012,hx-.002,-hy+.012,hy-.012),(-hx+.002,-hx+.012,-hy+.012,pou.y-G*.85),(-hx+.002,-hx+.012,pou.y+G*.85,hy-.012))]
gx=(IM@Vector((.2675,10.186,.77))).x;ls=bpy.data.materials.new('竹缝漏光');ls.use_nodes=True;t=ls.node_tree;t.nodes.clear();e_=t.nodes.new('ShaderNodeEmission');e_.inputs[0].default_value=(.90,1,.93,1);e_.inputs[1].default_value=14.;bk=t.nodes.new('ShaderNodeBsdfDiffuse');bk.inputs[0].default_value=(.01,.006,.003,1);ge=t.nodes.new('ShaderNodeNewGeometry');ms=t.nodes.new('ShaderNodeMixShader');ou=t.nodes.new('ShaderNodeOutputMaterial')
t.links.new(ge.outputs['Backfacing'],ms.inputs[0]);t.links.new(bk.outputs[0],ms.inputs[1]);t.links.new(e_.outputs[0],ms.inputs[2]);t.links.new(ms.outputs[0],ou.inputs[0])
kk=[k for k in range(-1,16)];edge=[gx+.031*k for k in kk];edge=[min(max(x,-hx+.004),hx-.004) for x in edge]
for a,b in zip(edge,edge[1:]):
    if b-a>.004:skirt.append(box('盘底板',a+.0011,b-.0011,-hy+.004,hy-.004,.0245,.0279,dark,tray.matrix_world.copy()))
for i,x in enumerate(edge[1:-1]):
    o=K.mesh('竹缝',[(x-.0014,-hy+.02,.0281),(x+.0014,-hy+.02,.0281),(x+.0014,hy-.02,.0281),(x-.0014,hy-.02,.0281)],[(0,1,2,3)],ls);o.matrix_world=tray.matrix_world.copy();skirt.append(o)
K.vis(tray,[(1,False),(TRAY_SWAP,True)])
for o in [tun]+skirt:K.vis(o,[(1,True),(TRAY_SWAP,False)])

ph=O['翁老板的手机_屏'];ui=bpy.data.objects.new('屏幕内容',None);C.objects.link(ui);ui.matrix_world=ph.matrix_world.normalized()@Matrix.Translation((0,0,.0007))@Matrix.Rotation(math.pi,4,'Z')
def em(name,c,e):return K.mat(name,(0,0,0),.3,emit=e,emit_color=c)
bg,wh,gy,gr=em('屏_底',(.030,.045,.075),1.),em('屏_白',(.95,.97,1),2.6),em('屏_灰',(.5,.56,.64),1.2),em('屏_绿',(.10,.75,.28),1.8)
def pl(x0,x1,y0,y1,z,m):
    o=K.mesh('屏块',[(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],[(0,1,2,3)],m);o.parent=ui;return o
def tx(s,x,y,z,size,m,f='NotoSansSC-Regular.otf',al='CENTER'):
    c=bpy.data.curves.new('屏字','FONT');c.body=s;c.font=K.font(f);c.size=size;c.align_x=al;o=bpy.data.objects.new('屏字',c);C.objects.link(o);c.materials.append(m);o.parent=ui;o.location=(x,y,z);return o
pl(-.0315,.0315,-.0690,.0690,0,bg);tx('最近通话',0,.048,.0001,.0072,gy);pl(-.027,.027,.0415,.0418,.0001,gy)
tx('Anthony',0,.020,.0001,.0150,wh,'NotoSansSC-Bold.otf');tx('Laviano',0,.0035,.0001,.0150,wh,'NotoSansSC-Bold.otf');tx('来电',0,-.0125,.0001,.0085,gy)
n=40;gc=K.mesh('屏块',[(.0085*math.cos(2*math.pi*i/n),-.040+.0085*math.sin(2*math.pi*i/n),.0001) for i in range(n)],[tuple(range(n))],gr);gc.parent=ui;
for x0,x1,y0,y1 in((-.0042,.0042,.0012,.0030),(-.0052,-.0024,-.0020,.0030),(.0024,.0052,-.0020,.0030)):
    b=pl(x0,x1,y0,y1,.0002,wh);b.location=(0,-.0403,0);b.rotation_euler.z=math.radians(38)
for m,e in((bg,1.),(wh,2.6),(gy,1.2),(gr,1.8)):
    s_=m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    for f,k in((1,.0),(22,.0),(27,1),(418,1),(432,.35),(447,.35),(452,0)):s_.default_value=e*k;s_.keyframe_insert('default_value',frame=f)
glow=bpy.data.lights.new('手机光','AREA');glow.shape='RECTANGLE';glow.size,glow.size_y=.06,.13;glow.color=(.62,.76,1);go_=bpy.data.objects.new('手机光',glow);C.objects.link(go_);go_.matrix_world=ph.matrix_world.normalized()@Matrix.Translation((0,0,.003))@Matrix.Rotation(math.pi,4,'X');go_.visible_camera=False;go_.visible_glossy=False;go_.visible_transmission=False
K.key(glow,'energy',[(1,0),(22,0),(27,.045),(418,.045),(432,.015),(447,.015),(452,0)],'LINEAR')

def salt():
    me=MS['salt'].data;n=len(me.vertices);v3=lambda k:(lambda a:(me.attributes[k].data.foreach_get('vector',a),a.reshape(-1,3))[1])(np.empty(n*3,'f4'));f1=lambda k:(lambda a:(me.attributes[k].data.foreach_get('value',a),a)[1])(np.empty(n,'f4'))
    co=np.empty(n*3,'f4');me.vertices.foreach_get('co',co);P=co.reshape(-1,3)+v3('d1')+v3('d2');TW=f1('TW');life=f1('life');r=np.random.default_rng(3);nh=0
    for R_,h,W in STREAMS:
        c=R_[::3];I=np.where(((P>c.min(0)-.02)&(P<c.max(0)+.02)).all(1)&(TW>1e5))[0]
        if not len(I):continue
        d=np.linalg.norm(P[I,None,:2]-c[None,:,:2],axis=2);j=d.argmin(1);m=d[np.arange(len(I)),j];hit=m<W*1.25+r.uniform(-.0006,.0014,len(I));f=np.searchsorted(np.maximum.accumulate(h),j*.003+.002)+1.;ok=hit&(f<=N);TW[I[ok]]=f[ok]+419;life[I[ok]]=r.uniform(8,50,ok.sum())*(1+(m[ok]>W*.9));nh+=ok.sum()
    me.attributes['TW'].data.foreach_set('value',TW);me.attributes['life'].data.foreach_set('value',life);print('水化掉的盐',nh)
salt()

A0=dense(PRE+MAIN[:3]);kA=int(np.argmin(np.hypot(*(A0-R[0])[:,:2].T)));A0=A0[:kA];CP=sm(np.vstack([np.array([A0[0]+(A0[0]-A0[8])/8*k for k in range(120-len(A0),0,-1)]).reshape(-1,3),A0,R]),26);cs=lambda s:at(CP,np.asarray(s)+.12)
ch=np.interp(T_,(0,1.0,1.8,2.7,4.4,5.4,6.2,10.4,11.2,11.6,12.4,13.0),(.034,.034,.046,.075,.078,.050,.029,.0265,.0190,.0125,.0125,.018));k=np.hanning(25);k/=k.sum();ch=np.convolve(np.pad(ch,12,'edge'),k,'valid')
cp=cs(sc);cp[:,2]+=ch
lk=cs(sc+.135);lk[:,2]+=np.interp(T_,(0,.8,1.5,3.4,4,5,6,9.8,10.4,11.0,11.4,12.5),(-.004,.006,.010,.010,.004,.004,.013,.014,.018,.016,.0095,.012))
wp=np.interp(T_,(1.3,2.4,4.3,5.6),(0,1,1,0));wp=np.convolve(np.pad(wp,12,'edge'),k,'valid')[:,None];lk=lk*(1-.80*wp)+np.array((-.105,10.255,.748))*.80*wp;W2=np.hanning(21);W2/=W2.sum();lk=np.stack([np.convolve(np.pad(lk[:,a],10,'edge'),W2,'valid') for a in range(3)],1)
E0=int(12.6*30);keys=[]
foc=np.interp(T_,(0,1,1.6,3.4,3.9,4.7,5.6,11.6,12.2,13),(.075,.10,.13,.13,.125,.12,.13,.12,.10,.13))
for i in range(0,E0,6):
    d=lk[i]-cp[i];d/=np.linalg.norm(d);keys.append((i+1,tuple(cp[i]),tuple(cp[i]+d*.135),26.,tuple(cp[i]+d*foc[i])))
keys+=[(392,(.095,10.205,.790),(-.030,10.272,.748),26,(-.05,10.268,.738)),(406,(.040,9.99,.900),(-.045,10.275,.755),28,(-.05,10.268,.738)),(423,(-.105,9.60,1.066),(-.030,10.38,.80),31,(-.05,10.3,.75)),(439,(-.255,9.19,1.19),(.075,10.72,.93),34,(.03,10.5,.8)),(454,(-.354,8.873,1.249),(.142,10.96,1.037),35,(.15,10.8,.95)),(480,(-.35,8.90,1.25),(.15,11.0,1.05),35,(.15,10.8,1.0))]
shk=np.interp(f_,(1,E0,430,470),(.07,.07,.3,.5));shk[-12:]*=np.linspace(1,.2,12)
cam=K.camera(N,keys,shake=shk,fstop=11,seed=6);cam.data.clip_start=.003
for f,v in((1,11.),(E0+10,11.),(430,5.6),(456,3.2)):cam.data.dof.aperture_fstop=v;cam.data.dof.keyframe_insert('aperture_fstop',frame=f)
def campos(t):
    return cs(np.interp(t,T_,sc))[0]

def surf(o,nm,ripple,seed=0):
    bpy.context.view_layer.update();i=[k for k,m in enumerate(o.data.materials) if m and '茶汤' in m.name];v=np.array([o.matrix_world@q.co for q in o.data.vertices])
    if i:v=np.array([o.matrix_world@o.data.vertices[j].co for p in o.data.polygons if p.material_index==i[0] for j in p.vertices]);r=np.ptp(v[:,0])/2;z=v[:,2].max()+.0003
    else:r=np.ptp(v[:,0])/2*.868;z=v[:,2].min()+np.ptp(v[:,2])*.71
    c=(v.min(0)+v.max(0))/2;return K.tea('茶面_'+nm,(c[0],c[1],z),float(r),N,ripple,(),seed)
DARK=352;a=R[int(S_CUP*1000)+4]-R[int(S_CUP*1000)-4];a/=np.linalg.norm(a);nv=np.array((-a[1],a[0]))
for nm,sd_,x in(('茶杯3',1,.0545),('茶杯4',-1,.0565)):
    o=O[nm];c=o.copy();C.objects.link(c);c.parent=None;p=R[int(S_CUP*1000)][:2]+nv*sd_*x+a[:2]*(.004*sd_);c.matrix_world=Matrix.Translation((p[0],p[1],Z))@Matrix.Rotation(1.1*sd_,4,'Z');K.tremble(c,N,amp=.00015,seed=60+sd_);K.vis(c,[(1,True),(DARK,False)]);K.vis(surf(c,nm,1.2),[(1,True),(DARK,False)]);K.vis(o,[(1,False),(DARK,True)])
    K.steam('杯气'+nm,(p[0],p[1],Z+.030),h=.12,r=.022,density=9,frames=N,seed=20+sd_,amount=[(1,1),(DARK-2,1),(DARK,0)])

surf(O['盖碗'],'盖碗',1.3);surf(O['茶杯_客2'],'客2',1.);surf(O['茶杯_客1'],'客1',0)
for n_,s_ in(('盖碗',3),('公道杯',5),('佟瑶的手机',7)):K.tremble(O[n_],N,.00025,s_)
O['茶渍圈'].hide_render=True

for zh,a_,b_ in(('第一句，打电话给您的人是 Anthony Laviano，对不对？',.3,5.3),('他告诉您，是我们两个人害了您外甥，拿走了钱，',5.4,9.5),('还告诉您我们坐什么车，',9.6,11.65),('走哪条隧道。',11.75,13.45)):K.T.speak('他',zh,start=K.F(a_),dur=int((b_-a_)*30),light=False)

K.key(L0.data,'energy',[(1,L0.data.energy*.5),(338,L0.data.energy*.5),(368,L0.data.energy)])
lm=bpy.data.materials.new('路灯');lm.use_nodes=True;t=lm.node_tree;t.nodes.clear();e_=t.nodes.new('ShaderNodeEmission');e_.inputs[0].default_value=(.86,.95,1,1);ou=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(e_.outputs[0],ou.inputs[0])
for f,v in((1,14.),(350,14.),(376,0)):e_.inputs[1].default_value=v;e_.inputs[1].keyframe_insert('default_value',frame=f)
for i,s in enumerate(np.arange(.06,S_IN+.02,.115)):
    p=cs(s)[0];d=cs(s+.01)[0]-cs(s-.01)[0];a=math.atan2(d[1],d[0])+math.pi/2
    b=box('路灯',-.06,.06,-.003,.003,0,.004,lm);b.location=(p[0],p[1],Z+.135);b.rotation_euler.z=a;b.visible_camera=False;b.visible_diffuse=False;b.visible_shadow=False;K.vis(b,[(1,True),(378,False)])

def spot(name,at_,to,e,size,c,keys):
    l=bpy.data.lights.new(name,'AREA');l.size=size;l.color=c;o=bpy.data.objects.new(name,l);C.objects.link(o);o.location=at_;o.rotation_euler=(Vector(to)-Vector(at_)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;K.key(l,'energy',[(f,e*k) for f,k in keys])
spot('掠光',(-.75,10.95,1.02),(.05,10.1,.74),4.5,.25,(.80,.90,1),[(1,1),(345,1),(378,.0)])
spot('暖光',(.95,9.55,.98),(.1,10.1,.74),1.3,.2,(1,.72,.45),[(1,1),(345,1),(378,.0)])

for i,(p,q_) in enumerate((((.17,10.37,.800),.9),((-.27,9.93,.768),.8),((.55,9.94,.768),.7))):K.steam(f'热气{i}',p,h=.15,r=.024,density=8*q_,frames=N,seed=i*3+1)
spot('侧逆光',(.95,11.75,1.75),(-.05,10.15,.76),6,.16,(1,.90,.76),[(1,.25),(338,.25),(368,1)])
for m in bpy.data.materials:
    if m.name.startswith(('屏_','路灯','竹缝','旧茶渍','茶水_','盐','灰粒','茶末','纤维')) or m.name=='缅甸花梨木':m['done']=1
K.done(cam)
