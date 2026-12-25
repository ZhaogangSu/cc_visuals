"""render script"""
import bpy,math,numpy as np
from mathutils import Vector,Matrix,Quaternion
import s12kit as K

SRC=(.098,10.318)
DISH=(.057,10.294)
W_=Vector((-.62,-.78,0)).normalized()
POR='粗瓷碟';RD,HD=.031,.012;Z=.7362
def puddle_r(a):
    """render script"""
    a=np.asarray(a,float);lob=np.exp(-((np.angle(np.exp(1j*(a-math.radians(222)))))/.75)**2);l2=np.exp(-((np.angle(np.exp(1j*(a-math.radians(282)))))/.42)**2)
    return .046+.118*lob+.038*l2+.0045*np.sin(5*a+1)+.003*np.sin(11*a+2)+.0018*np.sin(23*a)
def puddle_t(x,y):
    """render script"""
    dx,dy=np.asarray(x)-SRC[0],np.asarray(y)-SRC[1];q=np.hypot(dx,dy)/puddle_r(np.arctan2(dy,dx))+.02*np.sin(x*310+y*140)+.015*np.sin(y*420-x*170)
    return np.where(q<.97,-38-34*np.log(np.clip(1-q/1.02,1e-3,1)),1e6)
def tea_spill(off=0,name='泼出来的茶',lip=None):
    """render script"""
    import s12liquid as W
    s=W.spill(name,(*SRC,.75),-38-off,frames=10**7,radius=puddle_r,law=lambda n:1.02*(1-math.exp(-max(n,0)/34)),spread=112,recede=.035,avoid=[(.17,10.37,.0565)],grain=(1,0),strength=1.4,beads=8,seed=1205,z=.7350,lip=lip,live=(1,700))
    s['puddle'].visible_shadow=True;return s['puddle']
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
def _por():return K.mat(POR,(.62,.66,.62),.22,coat=.4)
def _dish(off):
    """render script"""
    sd=saucer('盐碟',RD,HD,_por());sd.rotation_mode='QUATERNION';ax=Vector((0,0,1)).cross(W_);V=[v.co.copy() for v in sd.data.vertices]
    F=[-4,-3,-1,2,5,8,11,13,16,19,22,26];A=[0,0,20,62,104,143,170,181,175,179.5,176.5,177.5];G=[0,0,.004,.015,.024,.031,.035,.036,.037,.037,.037,.037]
    for f in range(-4,28):
        a=float(np.interp(f,F,A));d=float(np.interp(f,F,G));q=Quaternion(ax,math.radians(a));t=(f+1)/11;hop=.013*4*t*(1-t) if 0<t<1 else 0;lo=min((q@v).z for v in V)

        c=q@Vector((0,0,HD*.45));sd.location=Vector((*DISH,0))+W_*d-Vector((c.x,c.y,0))+Vector((0,0,Z-lo+hop+(.0009 if f>12 else 0)));sd.rotation_quaternion=q
        sd.keyframe_insert('location',frame=f-off);sd.keyframe_insert('rotation_quaternion',frame=f-off)
    K.interp(sd);return sd
def _salt(off):
    O=bpy.data.objects;r=np.random.default_rng(1205)

    M=15000;a=r.uniform(0,2*math.pi,M);rr=RD*.72*np.sqrt(r.random(M));p0=np.c_[DISH[0]+rr*np.cos(a),DISH[1]+rr*np.sin(a),Z+.005+r.random(M)*.007*(1-(rr/RD)**2)]
    wa=math.atan2(W_.y,W_.x);u_=r.random(M);sig=np.where(u_<.72,.42,.95);ang=wa+r.normal(0,1,M)*sig;dist=np.where(u_<.72,.022+np.abs(r.normal(0,.030,M)),.02+r.gamma(1.6,.030,M));lump=1+.25*np.sin(ang*9+1)+.15*np.sin(ang*21);dist*=lump
    rest=np.c_[DISH[0]+W_.x*.022+np.cos(ang)*dist,DISH[1]+W_.y*.022+np.sin(ang)*dist,np.zeros(M)];s=np.clip(r.lognormal(math.log(.00078),.30,M),.0004,.0018)
    pl=(np.abs(rest[:,0]+.09)<.063)&(np.abs(rest[:,1]-10.30)<.083);rest[pl,2]=.0072
    clean=np.hypot(rest[:,0]+.27,rest[:,1]-9.93)<.17;cell={};order=np.argsort(dist)[::-1]
    for i in order:
        c=(int(rest[i,0]/.0025),int(rest[i,1]/.0025));q=cell.get(c,0);cell[c]=q+1;rest[i,2]+=Z+s[i]*.42+(q//5)*.0007
    s[clean]=0
    roll=r.uniform(.12,.4,M);p1=rest.copy();p1[:,:2]=rest[:,:2]-(rest[:,:2]-p0[:,:2])*roll[:,None];T0=r.uniform(-2,6,M)-dist*12;D=r.uniform(4,8,M)+dist*45;B=5+dist*110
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
    return so
def _peanuts():
    O=bpy.data.objects;r=np.random.default_rng(1206);por=_por()

    pd=saucer('花生碟',.040,.014,por);pd.location=(-.215,10.335,Z);pm=K.mat('花生',(.44,.24,.10),.6);pt=pm.node_tree;nz=pt.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=260;bp=pt.nodes.new('ShaderNodeBump');bp.inputs['Distance'].default_value=.0008;pt.links.new(nz.outputs[0],bp.inputs['Height']);pt.links.new(bp.outputs[0],pt.nodes['Principled BSDF'].inputs['Normal'])
    prof=[(.0003,-.0145)]+[(.0062*math.sqrt(max(0,1-(z/.0145)**2))*(1-.22*math.exp(-(z/.0035)**2)),z) for z in np.linspace(-.0135,.0135,13)]+[(.0003,.0145)];P0=None
    for i in range(17):
        o=lathe('花生',prof,pm,14) if P0 is None else O.new('花生',P0)
        if P0 is None:P0=o.data
        else:bpy.context.scene.collection.objects.link(o)
        a=i*2.4;q=.024*math.sqrt((i%11)/11);o.location=(-.215+q*math.cos(a),10.335+q*math.sin(a),Z+.011+(.009 if i>10 else 0));o.rotation_euler=(math.pi/2+r.normal(0,.2),r.uniform(0,3),r.uniform(0,6.28));o.scale=(1,1,r.uniform(.8,1.05))
    return pd
def dishes():
    """render script"""
    return dict(dish=_dish(-10**6),salt=_salt(-10**6),peanuts=_peanuts())
def _lid(off):
    """render script"""
    O=bpy.data.objects;lid,bowl=O['盖碗_盖'],O['盖碗'];bpy.context.view_layer.update()
    vb=np.array([bowl.matrix_world@v.co for v in bowl.data.vertices]);bc=np.array([.17,10.37]);zt=vb[:,2].max();R=np.hypot(*(vb[vb[:,2]>zt-.002][:,:2]-bc).T).max()
    vl=np.array([lid.matrix_world@v.co for v in lid.data.vertices]);lc=(vl.min(0)+vl.max(0))/2;rad=np.hypot(vl[:,0]-lc[0],vl[:,1]-lc[1]);rl=rad.max();z0=vl[rad>rl*.985][:,2].min();lid.data=lid.data.copy();lid.data.transform(Matrix.Translation((-lc[0],-lc[1],-z0))@lid.matrix_world);lid.data.update();lid.parent=None;lid.matrix_world=Matrix.Identity(4)
    az=math.radians(214);u=Vector((math.cos(az),math.sin(az),0));up=Vector((0,0,1));side=up.cross(u);H=zt-Z-.0008;E=Vector((*bc,zt))+u*R;tm=math.asin(min(1,H/(2*rl*.985)));tr=math.asin(min(1,H/(2*rl*.945)));SET=52
    print('盖碗沿',R,zt,'盖',rl,z0,'靠着的角度',math.degrees(tr),'下沿离碗心',R+H/math.tan(tr),'滑到最远',R+H/math.tan(tm))
    def M(th):n=u*math.sin(th)+up*math.cos(th);return Matrix((side,n.cross(side),n)).transposed().to_quaternion()
    M0=M(0).inverted();lid.rotation_mode='QUATERNION';lid.animation_data_clear();ph=0;q0=None;dg=math.radians
    lean=lambda th:H/math.sin(th)-rl
    for f in range(-43,SET+4):
        dz=0;a=0
        if f<=-37:
            k=min(max((f+42)/5,0),1);s=-R+(R-.003)*k*k*(3-2*k);th=dg(9)*k*k;dz=(z0-zt)*(1-k)+.006*4*k*(1-k)
        elif f<=-13:
            t=(f+37)/24;th=dg(9-2*t)*math.cos(2*math.pi*t*2.75)*(1+.25*t)+dg(3)*t;s=-.003+.004*t
        elif f<=-5:
            t=((f+13)/8)**1.8;t0=dg(3)+dg(8.75)*math.cos(2*math.pi*2.75);t1=dg(62);th=t0+(t1-t0)*t;s=.001+(lean(t1)-.001)*t;E_=s*math.sin(th)+rl*math.sin(th)-H;dz=max(0,E_)
        elif f<=-2:t=((f+5)/3);th=dg(62)+(tm-dg(62))*t;s=lean(th)
        elif f<=3:t=(f+2)/5;th=tm+(tr-tm)*t*(2-t);s=lean(th)
        else:th=tr;s=lean(th)
        q=Quaternion()
        if f>-5:
            g=min(max(f/SET,0),1);A=dg(11)*min(1,(f+5)/4)*(1-g)**1.15;ph+=2*math.pi*(3.2+7.5*g**1.6)/30
            if f<SET:a=A*math.sin(ph);th+=A*.30*abs(math.sin(ph));s=lean(th)
        e=u*math.cos(th)-up*math.sin(th);c=E+e*s;C=c+e*rl
        if a:q=Quaternion(e,-a)@Quaternion(up,a*.25);dz+=rl*abs(math.sin(a))*.75;c=C+q@(c-C)
        Q=q@M(th)@M0
        if q0 and Q.dot(q0)<0:Q.negate()
        q0=Q.copy();lid.location=c+up*dz;lid.rotation_quaternion=Q;lid.keyframe_insert('location',frame=f-off);lid.keyframe_insert('rotation_quaternion',frame=f-off)
    K.interp(lid);return lid
def mess(off=0,frames=420,lip=None):
    """render script"""
    lid=_lid(off)
    return dict(lid=lid,bowl=bpy.data.objects['盖碗'],tea=tea_spill(off,lip=lip),dish=_dish(off),salt=_salt(off),peanuts=_peanuts())
