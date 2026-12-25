"""render script"""
import os,sys,math,random
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','lib'))
import bpy,numpy as np
import s14 as Z,st139 as S,text3d as T,dress14 as DR
from mathutils import Vector,Matrix,noise
N=420;O=bpy.data.objects;sc=bpy.context.scene;car=Z.car
SINK=204;LIFT=262;PHONE=300;LOCK=372;BACK=392;TAKEN=300
cam=S.begin(N,.75,30);S.state(place=14,toyota='撞后',yukon=True,foil='whole',rear=0,snow=True)
S.hide('育空_弹孔')
for n in('iPhone_屏_来电','iPhone_字_来电_电量','iPhone_屏_锁屏'):S.hide(n)
S.hide('iPhone_屏_通话',False)
DR.cabin(beads=False,tissue=False)
ROOT=O['真灵车_根'];ROOT2=O['HEARSE_ROOT'];bpy.context.view_layer.update()
def child(o,parent,loc=(0,0,0),rot=(0,0,0)):
    if not o.users_collection:sc.collection.objects.link(o)
    o.parent=parent;o.location=loc;o.rotation_euler=rot;return o
H_=lambda K,f:S._hermite([(a,tuple(b)) for a,b in K],f)

def K(f,p,l,lens,foc=None,fs=2.8):
    return dict(f=f,pos=car(*p),look=car(*l),lens=lens,roll=0,focus=foc or (Vector(p)-Vector(l)).length,fstop=fs)
CAM=[K(1,(-.56,-.29,1.24),(.72,-.20,1.225),42),
 K(22,(-.50,-.32,1.225),(.60,-.29,1.20),49),
 K(44,(-.49,-.34,1.21),(.42,-.45,1.09),60),
 K(66,(-.48,-.36,1.21),(.03,-.415,1.245),66),
 K(86,(-.46,-.37,1.19),(.0,-.41,1.235),72),
 K(112,(-.52,-.405,1.0),(-.30,-.17,.83),52),
 K(126,(-.560,-.405,.915),(-.290,-.152,.812),58),
 K(148,(-.535,-.385,.895),(-.286,-.150,.815),66),
 K(172,(-.31,-.22,1.20),(-.03,.62,1.33),46),
 K(194,(-.07,-.03,1.43),(-.005,1.45,1.350),58),
 K(214,(-.040,.02,1.445),(.0,1.58,1.365),72),
 K(236,(-.36,-.22,1.32),(.75,-.11,1.39),48),
 K(262,(-.33,-.385,1.31),(.68,-.46,1.13),56),
 K(286,(-.31,-.425,1.295),(.645,-.595,.995),74),
 K(299,(-.305,-.415,1.29),(.62,-.57,.99),72),
 K(314,(-.30,-.07,1.17),(-.045,-.045,.715),58),
 K(324,(-.295,-.06,1.16),(-.045,-.045,.715),60),
 K(345,(-.31,-.415,1.295),(.64,-.59,.995),70),
 K(374,(-.29,-.435,1.285),(.645,-.60,.985),80),
 K(399,(-.550,-.400,.925),(-.292,-.155,.812),58),
 K(420,(-.515,-.365,.925),(-.284,-.150,.805),70)]
S.camera_path(cam,CAM,hand=1.0,seed=14)

def surf(name,V,F,mat,smooth=True,parent=None,loc=(0,0,0),rot=(0,0,0)):
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(map(float,v)) for v in V],[],F);me.materials.append(mat)
    if smooth:me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    return child(O.new(name,me),parent,loc,rot)
def nodes(name,col,rough=.9,**k):
    m=S.mat(name,col,rough,**k);nt=m.node_tree;return m,nt,nt.nodes['Principled BSDF']
def bump(nt,b,h,s,d):
    q=nt.nodes.new('ShaderNodeBump');q.inputs['Strength'].default_value=s;q.inputs['Distance'].default_value=d;nt.links.new(h,q.inputs['Height']);nt.links.new(q.outputs[0],b.inputs['Normal'])
seat=O['副驾座_座垫'];dg=bpy.context.evaluated_depsgraph_get()
def seatz(x,y):
    M=seat.matrix_world;Mi=M.inverted();h=seat.ray_cast(Mi@Vector(car(x,y,1.2)),Mi.to_3x3()@Vector((0,0,-1)));return (M@h[1]-Z.CAR).z if h[0] else .66
HERE=os.path.dirname(os.path.abspath(__file__));TEX=os.path.join(HERE,'..','..','tex','14')
def img(f,raw=False):
    i=bpy.data.images.load(os.path.abspath(os.path.join(TEX,f)),check_existing=True)
    if raw:i.colorspace_settings.name='Non-Color'
    return i
def scan(name,diff,nor=None,rough=None,arm=None,tint=None,ns=1.,scale=1.,sheen=0.,sat=1.,val=1.):
    m,nt,b=nodes(name,(.5,.5,.5),.85,Sheen_Weight=sheen);n=nt.nodes.new;L=nt.links.new;uv=n('ShaderNodeUVMap');mp=n('ShaderNodeMapping');mp.inputs['Scale'].default_value=(scale,scale,1);L(uv.outputs[0],mp.inputs[0])
    def tx(f,raw=True):q=n('ShaderNodeTexImage');q.image=img(f,raw);L(mp.outputs[0],q.inputs[0]);return q.outputs[0]
    h=n('ShaderNodeHueSaturation');h.inputs['Saturation'].default_value=sat;h.inputs['Value'].default_value=val;L(tx(diff,False),h.inputs['Color']);c=h.outputs[0]
    if tint:q=n('ShaderNodeMix');q.data_type='RGBA';q.blend_type='MULTIPLY';q.inputs[0].default_value=1;L(c,q.inputs[6]);q.inputs[7].default_value=(*tint,1);c=q.outputs[2]
    L(c,b.inputs['Base Color'])
    if nor:q=n('ShaderNodeNormalMap');q.inputs['Strength'].default_value=ns;L(tx(nor),q.inputs['Color']);L(q.outputs[0],b.inputs['Normal'])
    if rough:L(tx(rough),b.inputs['Roughness'])
    if arm:q=n('ShaderNodeSeparateColor');L(tx(arm),q.inputs[0]);L(q.outputs[1],b.inputs['Roughness']);L(q.outputs[2],b.inputs['Metallic'])
    return m
def uvmesh(name,V,F,UV,mat,parent,loc=(0,0,0),rot=(0,0,0)):
    """render script"""
    o=surf(name,V,F,mat,parent=parent,loc=loc,rot=rot);u=o.data.uv_layers.new(name='UVMap');u.data.foreach_set('uv',np.asarray(UV,'f').ravel());return o
LAB=13
BX,BY,BR=-.335,-.105,math.radians(-37);BZ=max(seatz(BX+dx,BY+dy) for dx in(-.08,0,.08) for dy in(-.06,0,.06))-.004
bag=child(O.new('外婆布包',None),ROOT,(BX,BY,BZ),(0,0,BR))
D_=np.load(os.path.join(HERE,'bag.npz'));co=D_['co'];nu,nv=int(D_['nu']),int(D_['nv']);PER,HH=.92,.27;TILE=.30
ging=scan('布包布','gingham_diff.jpg','gingham_nor.jpg','gingham_rough.jpg',ns=1.3,sheen=.25,tint=(.80,.70,.62));linen=scan('布包里','linen_diff.jpg','linen_nor.jpg',ns=1.2,sheen=.2,tint=(.62,.50,.42),sat=.35)
F=[];UV=[]
for j in range(nv):
    for i in range(nu):
        F.append((j*nu+i,j*nu+(i+1)%nu,(j+1)*nu+(i+1)%nu,(j+1)*nu+i))
        for di,dj in((0,0),(1,0),(1,1),(0,1)):UV.append(((i+di)/nu*PER/TILE,(j+dj)/nv*HH/TILE))
c0=nu*(nv+1)
for i in range(nu):F.append(((i+1)%nu,i,c0));UV+=[(0,0)]*3
o=uvmesh('布包_身',co,F,UV,ging,bag);o.data.materials.append(linen)
md=o.modifiers.new('sub','SUBSURF');md.levels=1;md.render_levels=2;md=o.modifiers.new('厚','SOLIDIFY');md.thickness=.0014;md.offset=-1;md.material_offset=1
G=co[:nu*(nv+1)].reshape(nv+1,nu,3);tu=np.roll(G,-1,1)-np.roll(G,1,1);tv=np.gradient(G,axis=0);NN=np.cross(tu,tv);NN/=np.linalg.norm(NN,axis=2)[...,None]+1e-9
def on(u,v,off=0.):
    """render script"""
    a=(u%1)*nu;b=min(v,.9999)*nv;i,j=int(a),int(b);x,y=a-i,b-j;w=[((1-x)*(1-y),j,i%nu),(x*(1-y),j,(i+1)%nu),((1-x)*y,j+1,i%nu),(x*y,j+1,(i+1)%nu)]
    return Vector(sum(k*(G[j_,i_]+NN[j_,i_]*off) for k,j_,i_ in w))

V=[];F=[];UV=[];m_=nu*2;rowv=[.905,.908,.93,.96,.985,1.];offs=[.0002,.0013,.0016,.0016,.0014,.0005]
for v,of in zip(rowv,offs):
    for i in range(m_):V.append(on(i/m_,v,of+.0003*noise.noise((i*.31,v*30,2))))
for j in range(len(rowv)-1):
    for i in range(m_):
        F.append((j*m_+i,j*m_+(i+1)%m_,(j+1)*m_+(i+1)%m_,(j+1)*m_+i))
        for di,dj in((0,0),(1,0),(1,1),(0,1)):UV.append(((i+di)/m_*PER/TILE+.13,(1-rowv[j+dj])*HH/TILE+.41))
o=uvmesh('布包_边',V,F,UV,ging,bag);md=o.modifiers.new('sub','SUBSURF');md.levels=0;md.render_levels=1
def capsules(name,segs,rad,mat,par):
    V=[];F=[];k=6
    for a,b in segs:
        a,b=Vector(a),Vector(b);d=(b-a);x=d.orthogonal().normalized();y=d.cross(x).normalized();b0=len(V)
        for t,r in((0,.3),(.18,1),(.82,1),(1,.3)):
            for i in range(k):an=6.2832*i/k;V.append(a+d*t+(x*math.cos(an)+y*math.sin(an))*rad*r)
        for j in range(3):
            for i in range(k):F.append((b0+j*k+i,b0+j*k+(i+1)%k,b0+(j+1)*k+(i+1)%k,b0+(j+1)*k+i))
    return surf(name,V,F,mat,parent=par)
thread=S.mat('缝线白',(.52,.46,.36),.8);n_=int(PER/.0042);capsules('布包_线',[(on(i/n_,.918+.0012*noise.noise((i*.2,0,0)),.0015),on((i+.62)/n_,.918+.0012*noise.noise((i*.2+.1,0,0)),.0015)) for i in range(n_)],.00034,thread,bag)

rl=random.Random(21);V=[];F=[]
for k in range(5200):
    u=rl.random();v=rl.uniform(.55,1.) if k%3 else rl.uniform(.96,1.);p=on(u,v,.0008);nn=(on(u,v,.002)-on(u,v,0)).normalized();d=(nn+Vector([rl.uniform(-.9,.9) for _ in range(3)])).normalized();L_=rl.uniform(.0012,.0045);side=d.orthogonal().normalized()*.00004;b0=len(V);bend=Vector([rl.uniform(-.5,.5) for _ in range(3)])*L_
    for t in(0,.5,1.):q=p+d*L_*t+bend*t*t;V+=[q-side*(1.2-t),q+side*(1.2-t)]
    F+=[(b0,b0+1,b0+3,b0+2),(b0+2,b0+3,b0+5,b0+4)]
o=surf('布包_绒',V,F,S.mat('绒毛',(.62,.52,.45),.9),False,bag);o.visible_shadow=False

def strip(name,pts,width,mat,side):
    """render script"""
    n_=90;P=[]
    ks=[(i/(len(pts)-1)*100,tuple(p)) for i,p in enumerate(pts)]
    for i in range(n_+1):P.append(Vector(S._hermite(ks,i/n_*100)))
    V=[];F=[];UV=[];m_=8;le=0
    for i in range(n_+1):
        t=(P[min(n_,i+1)]-P[max(0,i-1)]).normalized();w=side(i/n_);w=(w-t*w.dot(t)).normalized();nn=t.cross(w)
        for j in range(m_+1):
            a=j/m_-.5;V.append(P[i]+w*a*width+nn*(.0035*math.cos(a*math.pi)*math.sin(i*.09+1)+.0016*noise.noise((i*.12,a*3,5))))
    for i in range(n_):
        le2=le+(P[i+1]-P[i]).length
        for j in range(m_):
            q=i*(m_+1)+j;F.append((q,q+1,q+m_+2,q+m_+1));UV+=[(j/m_*width/TILE+.2,le/TILE),((j+1)/m_*width/TILE+.2,le/TILE),((j+1)/m_*width/TILE+.2,le2/TILE),(j/m_*width/TILE+.2,le2/TILE)]
        le=le2
    o=uvmesh(name,V,F,UV,mat,bag);md=o.modifiers.new('厚','SOLIDIFY');md.thickness=.0024;md.offset=0;md=o.modifiers.new('sub','SUBSURF');md.levels=1;md.render_levels=2;return o
uf=lambda x:(x+.33/2)/PER
A0,A1=on(uf(-.095),.80,.003),on(uf(-.095),.99,.004);B0,B1=on(uf(.005),.80,.003),on(uf(.005),.99,.004);zt=max(A1.z,B1.z)
wx=Vector((1,0,0))
strip('布包_带1',[A0,A1,A1+Vector((.010,-.012,.022)),(A1+B1)/2+Vector((-.004,-.040,.018)),B1+Vector((-.012,-.030,-.004)),B1+Vector((.004,-.014,-.022)),B0+Vector((0,-.004,.004)),B0+Vector((0,.002,-.012))],.024,ging,lambda t:Vector((1,.25*math.sin(t*3),.35*math.sin(t*6.28))))
ub=lambda x:(.33+.13+.33/2-x)/PER
C0_,C1_=on(ub(-.09),.82,.003),on(ub(-.09),.99,.004);E0,E1=on(ub(.075),.82,.003),on(ub(.075),.99,.004)
strip('布包_带2',[C0_,C1_,C1_+Vector((.012,.006,.045)),(C1_+E1)/2+Vector((-.01,.018,.078)),E1+Vector((-.014,.012,.050)),E1,E0],.024,ging,lambda t:Vector((1,.2,.2*math.sin(t*6.28))))

rim=G[-1];CX,CY=.066,float(rim[:,1].mean())-.004;ZR=float(rim[(abs(rim[:,0]-CX)<.03),2].min());x0,x1=rim[:,0].min()+.006,rim[:,0].max()-.006;y0,y1=rim[:,1].min()+.004,rim[:,1].max()-.004
V=[];F=[];UV=[];NX,NY=130,64
for j in range(NY):
    for i in range(NX):
        x=x0+(x1-x0)*i/(NX-1);y=y0+(y1-y0)*j/(NY-1);d=math.hypot(x-CX,(y-CY));a=math.atan2(y-CY,x-CX);q=noise.noise((x*13,y*15,1.3));f1=abs(noise.noise((x*21+q,y*17,5)));f2=abs(noise.noise((x*47,y*39+q*2,8)))
        z=ZR-.034+.018*q-.020*(f1**.6)+.012+.006*f2+.017*math.exp(-((d-.031)/.012)**2)*(1+.55*math.sin(a*3+1)+.3*math.sin(a*7))-.055*(1-min(1,max(0,(d-.019)/.012)))**1.5
        V.append((x,y,z))
for j in range(NY-1):
    for i in range(NX-1):
        F.append((j*NX+i,j*NX+i+1,(j+1)*NX+i+1,(j+1)*NX+i));UV+=[((i+a)/NX*.9,(j+b)/NY*.42) for a,b in((0,0),(1,0),(1,1),(0,1))]
o=uvmesh('布包_头巾',V,F,UV,scan('头巾','linen_diff.jpg','linen_nor.jpg',ns=1.3,sheen=.3,tint=(.55,.42,.62),sat=.6,val=.8),bag);md=o.modifiers.new('s','SUBSURF');md.levels=0;md.render_levels=1

Q=np.load(os.path.join(HERE,'can.npz'));KS=.70
can=child(O.new('喷雾罐',None),bag,(CX,CY,ZR-.044),(math.radians(-9),math.radians(8),math.radians(LAB)))
o=uvmesh('罐',Q['P']*KS,[tuple(int(k) for k in t) for t in Q['I']],Q['U'][Q['I'].ravel()],scan('罐','pepper_can_diff.jpg','pepper_can_nor.jpg',arm='pepper_can_arm.jpg'),can)
o.data.normals_split_custom_set_from_vertices([tuple(float(k) for k in v) for v in Q['N']]);P=[o]
for o in P:Z.show(o,TAKEN,False)

wood,nt,b=nodes('木珠',(.15,.055,.02),.30,Coat_Weight=.4);q=nt.nodes.new('ShaderNodeTexNoise');q.inputs['Scale'].default_value=160;tc=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(tc.outputs['Object'],q.inputs['Vector']);cr=nt.nodes.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].position=.3;cr.color_ramp.elements[0].color=(.06,.02,.008,1);cr.color_ramp.elements[1].position=.72;cr.color_ramp.elements[1].color=(.26,.105,.04,1);nt.links.new(q.outputs[0],cr.inputs[0]);nt.links.new(cr.outputs[0],b.inputs['Base Color'])
bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,radius=1);bead=bpy.context.object;bm=bead.data;O.remove(bead);bm.materials.append(wood);bm.polygons.foreach_set('use_smooth',[True]*len(bm.polygons))
cord=S.mat('珠绳',(.05,.03,.02),.9)
def string(name,pts,par,rad=.0007):
    cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=rad;s_=cu.splines.new('POLY');s_.points.add(len(pts)-1)
    for q,p in zip(s_.points,pts):q.co=(*p,1)
    cu.materials.append(cord);return child(O.new(name,cu),par)
pts=[];RB=.0062
for i in range(59):
    a=2*math.pi*i/59+.5;k=1+.22*noise.noise((math.cos(a)*1.6,math.sin(a)*1.6,2.));x=-.44+.075*k*math.cos(a)+.018*math.sin(2*a);y=-.27+.060*k*math.sin(a);big=i%11==0;r=RB*(1.35 if big else 1);p=(x,y,seatz(x,y)+r*.92);pts.append(p);o=child(O.new('木珠',bm),ROOT,p,(i*1.3,i*.7,0));o.scale=(r,r,r*.92)
string('珠绳1',pts+[pts[0]],ROOT)
HP=on(uf(.036),.995,.003);hang=child(O.new('念珠尾',None),bag,tuple(HP+Vector((0,-.004,.003))));z=0;hp=[(0,.012,.004)]
for i in range(9):
    r=RB*(1.35 if i in(0,4,8) else 1);z-=r*1.02;hp.append((0,-.004,z));o=child(O.new('木珠',bm),hang,(0,-.004,z),(i,i*.4,0));o.scale=(r,r,r*.95);z-=r*1.02
string('珠绳2',hp+[(0,-.004,z-.012)],hang);cz=z-.034
for nme,sx,sz,dz in(('竖',.0040,.0225,0),('横',.0125,.0036,.008)):
    bpy.ops.mesh.primitive_cube_add(size=2);o=bpy.context.object;o.name='木十字_'+nme;o.data.materials.append(wood);child(o,hang,(0,-.005,cz+dz));o.scale=(sx,.0030,sz);md=o.modifiers.new('b','BEVEL');md.width=.25;md.segments=2

def prop(n,loc,rot,parent):
    if not os.path.exists(os.path.join(HERE,'..','..','props',n+'.blend')) or not hasattr(Z,'prop'):return None
    return Z.prop(n,loc,rot,parent=parent)
_c=prop('pepper_can',(0,0,0),(0,0,0),can)
if _c:
    P[0].hide_render=True;P[0].animation_data_clear()
    for o in _c.children_recursive:
        if o.type!='EMPTY':Z.show(o,TAKEN,False)

BEAM=[(1,(1.06,.06,1.44),(.35,.06,1.42)),(8,(1.06,-.02,1.46),(.40,-.10,1.36)),(20,(1.05,-.14,1.54),(.42,-.36,1.17)),(30,(1.05,-.16,1.53),(.40,-.45,1.12)),(44,(1.05,-.18,1.53),(.37,-.46,1.10)),
 (54,(1.05,-.22,1.46),(.20,-.48,1.18)),(64,(1.05,-.25,1.385),(.0,-.42,1.25)),(86,(1.05,-.26,1.39),(-.01,-.42,1.235)),(96,(1.05,-.34,1.45),(-.12,-.34,1.05)),(107,(1.04,-.40,1.53),(-.38,-.26,.70)),(116,(1.03,-.42,1.52),(-.31,-.18,.79)),
 (127,(1.03,-.42,1.52),(-.28,-.15,.83)),(134,(1.03,-.41,1.52),(-.38,-.20,.74)),(142,(1.03,-.42,1.52),(-.28,-.15,.835)),(152,(1.03,-.42,1.52),(-.28,-.14,.83)),(163,(1.03,-.46,1.52),(-.34,.25,1.10)),(174,(1.03,-.54,1.50),(-.12,.62,1.30)),
 (182,(1.03,-.60,1.49),(.02,.62,1.37)),(200,(1.03,-.60,1.49),(.03,.62,1.37)),(SINK+3,(1.02,-.58,1.47),(.03,.62,1.33)),(222,(1.02,-.56,1.47),(.02,.62,1.35)),(236,(1.02,-.34,1.52),(.30,.10,.98)),(248,(1.03,-.22,1.55),(.36,-.10,.76)),
 (290,(1.03,-.22,1.55),(.33,-.13,.75)),(330,(1.03,-.20,1.55),(.37,-.05,.78)),(372,(1.04,-.24,1.55),(.34,-.12,.76)),(382,(1.04,-.34,1.54),(.05,-.16,.82)),(BACK+3,(1.03,-.41,1.52),(-.23,-.17,.76)),(405,(1.03,-.42,1.52),(-.30,-.16,.81)),(412,(1.03,-.42,1.52),(-.275,-.15,.82)),(420,(1.03,-.42,1.52),(-.285,-.15,.825))]
WARM=(1,.945,.85);ANG=19
bm_=S.light('手电','SPOT',(0,0,0),190,WARM,.014,blend=.45,angle=ANG);bm_.visible_camera=False;child(bm_,ROOT)
bm2=S.light('手电_后厢','SPOT',(0,0,0),0,WARM,.014,blend=.45,angle=58);child(bm2,ROOT);bm2.visible_camera=False
def shake(f,s):
    t=f/30;w=lambda k,q:noise.noise((t*k+s,q,s*3.1));return Vector((w(1.1,0),w(1.1,5),w(1.3,9)))*.7+Vector((w(3.7,0),w(3.7,5),w(4.1,9)))*.22
E2=[(1,(0,)),(172,(0,)),(180,(45,)),(222,(45,)),(230,(0,)),(420,(0,))]
AIM={}

_v=[(0,0,-.002)]+[(.021*math.cos(i*.2618),.021*math.sin(i*.2618),0) for i in range(24)];_m=bpy.data.meshes.new('手电_镜面');_m.from_pydata(_v,[],[(0,i+1,(i+1)%24+1) for i in range(24)])
_w=S.mat('手电_亮',(1,1,1),.5);_b=next(n for n in _w.node_tree.nodes if n.type=='BSDF_PRINCIPLED');_b.inputs['Emission Color'].default_value=(*WARM,1);_b.inputs['Emission Strength'].default_value=45;_m.materials.append(_w)
disc=child(O.new('手电_镜面',_m),ROOT);disc.visible_shadow=False;disc.rotation_mode='QUATERNION'
for f in range(1,N+1):
    p=Vector(H_([(k[0],k[1]) for k in BEAM],f))+shake(f,2.)*.030;t=Vector(H_([(k[0],k[2]) for k in BEAM],f))+shake(f,7.)*.045
    if f>=SINK:t.z-=.05*math.exp(-(f-SINK)/7)*math.sin((f-SINK)/2.6)
    q=(t-p).to_track_quat('-Z','Y');bm_.rotation_mode='QUATERNION';bm_.location=p;bm_.rotation_quaternion=q;bm_.keyframe_insert('location',frame=f);bm_.keyframe_insert('rotation_quaternion',frame=f);disc.location=p-(t-p).normalized()*.006;disc.rotation_quaternion=q;disc.keyframe_insert('location',frame=f);disc.keyframe_insert('rotation_quaternion',frame=f)
    p2=Vector((.33,1.98,1.63))+shake(f,2.)*.012;t2=Vector((-.02,1.50+.06*math.sin(f/19),1.36))+shake(f,7.)*.06;bm2.rotation_mode='QUATERNION';bm2.location=p2;bm2.rotation_quaternion=(t2-p2).to_track_quat('-Z','Y');bm2.keyframe_insert('location',frame=f);bm2.keyframe_insert('rotation_quaternion',frame=f)
    bm2.data.energy=max(0,H_(E2,f)[0]);bm2.data.keyframe_insert('energy',frame=f)
for o in(bm_,disc,bm2,bm2.data):S.linear(o)

r=random.Random(5);mote=S.mat('浮尘',(.8,.8,.78),.8);V=[];F=[]
for i in range(420):
    c=Vector((r.uniform(-.55,.6),r.uniform(-.75,.5),r.uniform(.75,1.6)));q=r.uniform(.00012,.00045);b0=len(V)
    for a in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):V.append(c+Vector(a)*q)
    F+=[(b0+a,b0+b,b0+c_) for a,b,c_ in((0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5))]
du=surf('浮尘',V,F,mote,False,ROOT)
for f in range(1,N+1,15):du.location=(.05*math.sin(f/70),.06*math.sin(f/90+1),.05*math.cos(f/60));du.keyframe_insert('location',frame=f)

def ring(f,f0,tau,per):
    t=f-f0;return math.sin(2*math.pi*t/per)*math.exp(-t/tau) if t>=0 else 0.
def lean(f):
    return 0. if f<SINK else (1-math.exp(-(f-SINK)/4.))+.45*ring(f,SINK,11,17)+.05*math.sin((f-SINK)/9.5)
B1,B2=ROOT.location.copy(),ROOT2.location.copy();glass=O['前门玻璃_左'];G0=glass.location.copy();card=O['圣卡_摆'];C0=card.rotation_euler.copy();mir=O['后视镜_转'];MR=mir.rotation_euler.copy();ct=O['圣卡_转'];CT=ct.rotation_euler.copy()
sw=.05;sv=0;TW=[(1,(.15,)),(46,(.30,)),(68,(1.02,)),(90,(1.12,)),(125,(.5,)),(420,(.35,))]
for f in range(1,N+1):
    k=lean(f);a=math.radians(.95)*k+.0003*math.sin(f/2.1)
    for o,b0 in((ROOT,B1),(ROOT2,B2)):o.location=b0+Vector((0,0,-.017*k));o.rotation_euler.y=a;o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
    v=.0016*ring(f,SINK,4,3.1)+.0006*ring(f,LOCK,3,3);glass.location=G0+Vector((-v,0,0));glass.keyframe_insert('location',frame=f)
    imp={1:.010,SINK:.055,SINK+9:-.03,LOCK:.008}.get(f,0);sv+=imp-.045*sw-.022*sv;sw+=sv
    card.rotation_euler=(C0.x+.02*math.sin(f/11),C0.y+sw,C0.z);card.keyframe_insert('rotation_euler',frame=f)
    ct.rotation_euler=(CT.x,CT.y,CT.z+H_(TW,f)[0]+.16*math.sin(f/19+.4)+sw);ct.keyframe_insert('rotation_euler',frame=f)
    mir.rotation_euler=(MR.x+.006*ring(f,SINK,6,4),MR.y,MR.z+.004*ring(f,SINK,6,3.4));mir.keyframe_insert('rotation_euler',frame=f)
    h=.05*math.sin(f/8.)*(.35 if f<380 else .5)+.34*math.exp(-max(0,f-380)/26)*math.sin((f-380)/4.6)*(f>380);hang.rotation_euler=(.03*math.sin(f/10)+.12*(h if f>380 else 0),h,0);hang.keyframe_insert('rotation_euler',frame=f)
for o in(ROOT,ROOT2,glass,card,ct,mir,hang):S.linear(o)

H=O['左门_内拉手'];hl=Vector((.655,-.668,.985))-Vector((.9,-.86,.8))
LK=[(1,(0,)),(LIFT,(0,)),(LIFT+5,(.13,)),(LIFT+9,(.09,)),(LIFT+17,(.55,)),(LIFT+22,(.60,)),(LIFT+29,(.97,)),(PHONE-6,(1.,)),(PHONE+5,(1.03,)),(PHONE+13,(.95,)),(341,(.93,)),(348,(.88,)),(362,(.42,)),(LOCK-3,(.12,)),(LOCK,(0,)),(LOCK+2,(.05,)),(LOCK+4,(0,)),(420,(0,))]
for f in range(LIFT-2,LOCK+8):
    v=H_(LK,f)[0]
    if LIFT+17<f<LOCK-6:v+=.022*math.sin(f*1.9)*math.sin(f*.37)+.014*math.sin(f*2.7)
    a=math.radians(29)*max(0,v);R=Matrix.Rotation(a,3,'Z');H.rotation_euler=(0,0,a);H.location=hl-R@hl;H.keyframe_insert('location',frame=f);H.keyframe_insert('rotation_euler',frame=f)
S.linear(H)

DR.frost('前门玻璃_左',[(1,.66),(SINK,.62),(SINK+4,.44),(260,.42),(N,.40)],reach=.13,seed=3,dens=1.5)
me=glass.data.copy();br=O.new('窗_白气',me);sc.collection.objects.link(br);br.parent=glass;br.location=(.002,0,.0007);me.materials.clear();br.visible_shadow=False
m=bpy.data.materials.new('窗_白气');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();n=nt.nodes.new;L=nt.links.new;me.materials.append(m)
def mt(op,a,b=None,cl=False):
    q=n('ShaderNodeMath');q.operation=op;q.use_clamp=cl
    for i,x in enumerate((a,b)):
        if x is None:continue
        if isinstance(x,(int,float)):q.inputs[i].default_value=x
        else:L(x,q.inputs[i])
    return q.outputs[0]
def nz(v,s,d=5,ds=0.):q=n('ShaderNodeTexNoise');q.inputs['Scale'].default_value=s;q.inputs['Detail'].default_value=d;q.inputs['Distortion'].default_value=ds;L(v,q.inputs['Vector']);return q.outputs[0]
tc=n('ShaderNodeTexCoord');x=n('ShaderNodeSeparateXYZ');L(tc.outputs['Object'],x.inputs[0]);rad=n('ShaderNodeValue');rad.name='rad'
dy=mt('SUBTRACT',x.outputs[1],-.08+.86);dz=mt('MULTIPLY',mt('SUBTRACT',x.outputs[2],1.41-.8),1.5);d=mt('SQRT',mt('ADD',mt('MULTIPLY',dy,dy),mt('MULTIPLY',dz,dz)))
s=mt('MULTIPLY',mt('SUBTRACT',rad.outputs[0],mt('ADD',d,mt('MULTIPLY',nz(tc.outputs['Object'],9,5,.4),.13))),6.5,True);al=mt('MULTIPLY',s,mt('ADD',mt('MULTIPLY',nz(tc.outputs['Object'],260,2),.45),.55),True)
out=n('ShaderNodeOutputMaterial');mx=n('ShaderNodeMixShader');tr=n('ShaderNodeBsdfTransparent');ad=n('ShaderNodeMixShader');di=n('ShaderNodeBsdfDiffuse');tl=n('ShaderNodeBsdfTranslucent');ad.inputs[0].default_value=.65
for q in(di,tl):q.inputs[0].default_value=(.84,.87,.92,1)
L(di.outputs[0],ad.inputs[1]);L(tl.outputs[0],ad.inputs[2]);L(mt('MULTIPLY',al,.80),mx.inputs[0]);L(tr.outputs[0],mx.inputs[1]);L(ad.outputs[0],mx.inputs[2]);L(mx.outputs[0],out.inputs[0])
S.key(rad.outputs[0],'default_value',[(1,-.2),(SINK+2,-.2),(SINK+15,.17),(SINK+25,.13),(SINK+38,.27),(SINK+50,.21),(SINK+64,.31),(SINK+78,.25),(SINK+92,.33),(SINK+110,.27),(SINK+124,.33),(SINK+150,.27),(SINK+165,.33),(420,.28)])
br.hide_render=False;Z.show(br,SINK)
ex=lambda f:max([max(0,1-abs(f-(SINK+c))/9.) for c in(9,33,59,87,119,160,196)]+[0]);DR.breath(car(1.18,-.02,1.33),N,dir=(-1,-.1,.35),level=ex,size=.055,length=.42,life=34,n=8,density=1.3,seed=4)

ice=S.mat('霜屑',(.85,.9,.97),.25,Transmission_Weight=.35);r=random.Random(8);FL=[]
for i in range(6):
    me=bpy.data.meshes.new(f'霜屑{i}');me.from_pydata([[r.uniform(-1,1),r.uniform(-1,1),r.uniform(-.3,.3)] for _ in range(4)],[],[(0,1,2),(0,2,3),(0,3,1)]);me.materials.append(ice);FL.append(me)
for i in range(70):
    o=child(O.new('霜屑',r.choice(FL)),ROOT);s=r.uniform(.0012,.0042);y=r.uniform(-.45,.25);z0=r.uniform(1.3,1.55);f0=SINK+r.random()*26 if i>18 else 1+r.random()*14;vy=r.uniform(-.2,.2);wx=r.uniform(.004,.014);w=[r.uniform(-9,9) for _ in range(3)]
    for q,k in((f0-1,0),(f0,s),(f0+14,s),(f0+15,0)):o.scale=(k,k,k);o.keyframe_insert('scale',frame=q)
    for t in range(0,16,3):tt=t/30;zc=z0-3.4*tt*tt;o.location=(.802-.385*(zc-1.2)+wx,y+vy*tt,zc);o.rotation_euler=[a*tt*2 for a in w];o.keyframe_insert('location',frame=f0+t);o.keyframe_insert('rotation_euler',frame=f0+t)
    S.linear(o)
DR.falling_snow(N,((.75,-1.2,.2),(2.6,4.0,3.2)),260,seed=3,avoid='hearse')

O['灯_灵车前排'].data.energy=.40;O['灯_后厢'].data.energy=1.6
def lit(name,p,E,color,size,look,keys=None):
    o=S.light(name,'AREA',(0,0,0),E,color,size,look=None);child(o,ROOT,p);o.rotation_euler=(Vector(look)-Vector(p)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False
    if keys:S.key(o.data,'energy',[(f,E*v) for f,v in keys])
    return o
na=S.light('窗外钠灯','SPOT',car(4.3,-1.25,3.75),900,(1,.50,.17),.06,look=car(.2,.0,1.02),blend=.35,angle=26);S.key(na.data,'energy',[(1,260),(SINK-2,260),(SINK+8,60),(N,60)])
lit('座椅反光',(.34,-.08,.80),4.5,(1,.86,.68),.22,(.62,-.55,1.0),[(1,.0),(236,0),(248,1),(374,1),(384,0),(420,0)])
lit('方向盘反光',(.42,-.36,1.12),.35,(1,.88,.72),.2,(.2,.3,1.4),[(1,0),(14,0),(26,1),(46,1),(56,0),(420,0)])
lit('门板轮廓光',(.60,.34,1.46),.9,(1,.55,.22),.05,(.70,-.55,.98),[(1,1),(18,1),(34,.25),(60,.0),(236,0),(420,0)])
lit('仪表轮廓光',(.16,-1.22,1.42),2.2,(1,.52,.19),.10,(.34,-.62,1.06),[(1,.3),(26,1),(52,1),(66,.15),(250,.15),(268,.4),(420,.4)])
lit('圣卡反光',(-.42,-.62,1.16),1.5,(1,.87,.70),.14,(.0,-.42,1.25),[(1,0),(54,0),(66,1),(88,1),(98,0),(420,0)])
lit('布包反光',(-.30,-.30,.72),.30,(1,.85,.68),.12,(-.33,-.12,.80),[(1,0),(102,0),(116,1),(152,1),(162,0),(388,0),(400,1),(420,1)])
pm=bpy.data.materials['N_手机_通话'].node_tree;pe=next(q for q in pm.nodes if q.type=='EMISSION').inputs['Strength'];pv=pe.default_value
WK=[(1,.05),(PHONE-1,.05),(PHONE+2,1.),(326,1.),(338,.30),(420,.12)];S.key(pe,'default_value',[(f,pv*v) for f,v in WK])
ph=O['手机漏光'];ph.hide_render=False;ph.data.color=(.80,.88,1.);S.key(ph.data,'energy',[(f,.55*v) for f,v in WK])
lit('手机照门',(-.02,.0,.86),2.2,(.80,.88,1.),.10,(.6,-.45,1.05),[(1,0),(PHONE-1,0),(PHONE+2,1),(328,.9),(340,.35),(372,.3),(420,.1)])

lit('乘客侧钠光',(-1.5,-.9,2.0),7.,(1,.46,.14),.35,(-.25,-.12,.9))

T.speak('Dom','剩下的交给我们，下车吧。',en="We'll take it from here. Get out of the car.",start=178,dur=80)
T.speak('小雨','千万不要开门。',en='Do not open that door.',start=304,dur=50)

import look
look.wear(1.0,skip=('手电','罐','绒毛','缝线','霜','白气'))
look.haze(.015,box=(car(-.80,-1.9,.35),car(.80,.62,1.80)))
look.haze(.003,box=((-7,-14,.02),(8.4,16,9)))
look.lowkey(key=['手电','窗外钠灯','座椅反光','方向盘反光','布包反光','圣卡反光','门板轮廓光','仪表轮廓光','手机','乘客侧钠光'],fill=.10)
A=lambda *p:Vector(car(*p))
look.camera(cam,depth=.22,frames=(1,N),focus=[(1,A(.74,-.12,1.38)),(26,A(.70,-.25,1.3)),(40,A(.41,-.46,1.12)),(50,A(.41,-.46,1.12)),(64,A(.0,-.42,1.26)),(92,A(.0,-.42,1.25)),(112,A(-.31,-.20,.80)),(124,A(-.288,-.155,.82)),(150,A(-.288,-.155,.82)),(176,A(.0,.6,1.35)),(186,A(.0,1.12,1.35)),(206,A(.0,1.60,1.38)),(220,A(.0,1.60,1.38)),(234,A(.73,-.1,1.39)),(252,A(.72,-.15,1.38)),(274,A(.645,-.60,.99)),(300,A(.645,-.60,.99)),(312,A(-.045,-.05,.72)),(326,A(-.045,-.05,.72)),(342,A(.645,-.60,.99)),(376,A(.645,-.60,.99)),(397,A(-.288,-.155,.81)),(420,A(-.288,-.155,.80))])
sc.frame_set(1)
T.finish(cam)
