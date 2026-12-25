
import bpy,sys,os,math,random,json
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,os.path.join(HERE,'..','..','lib'));import p02
from p02 import D,FPS,fbm,sm
def path(ks,t):
    return p02.path([(a,tuple(v)+(0,)*(3-len(v))) for a,v in ks],t)
from mathutils import Vector as V3,Matrix,Quaternion
TM=p02.times('12-55');N=TM['frames'];END=N/FPS;EV=TM['events'];S=p02.setup(N);S.render.motion_blur_shutter=.35
for n in('盖碗','盖碗_盖'):D.objects[n].data.name='旧茶具'
TW=p02.dress(avoid=[(.15,10.15,.115),(-.09,10.30,.115)])
import blueline;blueline.paint()
gran=TM['lines'][0];T_UP=EV['接通'];T_K=EV['贴到棺材上_轻碰'];T_W=EV['翁老板手机拨出'];T_RING=EV['铃声响起'];T_IN=EV['进听筒'];T_SN=EV['雪夜']-.35
T_BZ=EV['青铜'];T_WD=EV['木板'];T_OLD=EV['缎子'];T_PR=T_OLD+.85
T_LID=T_BZ-.75
T_CL=EV['布纹']-.2
PER=.68
FA=int(round(T_IN*FPS))+1
print('PV 时刻',[round(x,2) for x in(T_UP,T_W,T_IN,T_SN,T_LID,T_BZ,T_WD,T_OLD,T_PR,T_CL,END)])
C=S.collection
def link(o,p=None):C.objects.link(o);o.parent=p;return o
def onoff(o,ks):
    for t,v in ks:o.hide_render=not v;o.keyframe_insert('hide_render',frame=max(0,round(t*FPS)+1))
def lin(idb,kind='LINEAR'):
    a=idb.animation_data and idb.animation_data.action
    if a:
        for fc in [fc for l in a.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves]:
            for k in fc.keyframe_points:k.interpolation=kind
def mat(n,col=(0,0,0),rough=.5,metal=0,em=None,es=0,**k):
    m=D.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    if em:b.inputs['Emission Color'].default_value=(*em,1);b.inputs['Emission Strength'].default_value=es
    return m

def prop(name,at,stand,rot=(0,0,0)):
    f=os.path.join(HERE,'..','..','sets',name+'.blend')
    with D.libraries.load(f,link=False) as (a,b):b.collections=[name]
    c=b.collections[0];C.children.link(c);e=link(D.objects.new(name+'_ROOT',None));e.location=at;e.rotation_euler=rot
    for o in c.all_objects:
        if not o.parent:o.parent=e
    for o in stand:D.objects.remove(o)
    return e,c
SET=os.path.join(HERE,'..','..','sets','snow_p02.blend')
with D.libraries.load(SET,link=False) as (a,b):b.collections=['SNOW_P02'];b.materials=['CF_bronze_cut','CF_bronze_inside'];b.images=[n for n in a.images if n.startswith(('lid_','weng_'))]
CF=b.collections[0];C.children.link(CF);IM={i.name.split('.')[0]:i for i in b.images if i};R=D.objects['CF_ROOT'];O=V3((60,0,0));R.location=O;CUT=-.30
cf=lambda p:O+V3(p)
OLDTOP=('CF_LID','CF_FRONT','CF_SNOW','CF_GRAINS','CF_CRUMBS','CF_DROPS','CF_PETAL','CF_ROSARY')
def hero(kind,file=None,coll=None):
    """render script"""
    import bmesh;from mathutils.bvhtree import BVHTree
    file=os.path.join(HERE,'..','..','hero',file or kind+'.blend');coll=coll or 'HERO_'+kind
    with D.libraries.load(file,link=False) as (a,b):
        if coll in a.collections:b.collections=[coll]
    if not b.collections:return False
    c=b.collections[0];C.children.link(c);e=link(D.objects.new('HERO_'+kind+'_AT',None));obs=list(c.all_objects)
    for o in obs:
        if not o.parent or o.parent not in obs:o.parent=e
    if kind=='casket':e.rotation_euler.z=math.pi
    bpy.context.view_layer.update()
    if kind!='casket':return e,obs
    dg=bpy.context.evaluated_depsgraph_get();T_=[]
    for o in obs:
        if o.type!='MESH' or o.hide_render:continue
        m=o.evaluated_get(dg).to_mesh();P=[o.matrix_world@v.co for v in m.vertices]
        if P:T_.append((o,BVHTree.FromPolygons(P,[tuple(p.vertices) for p in m.polygons])))
    def top(x,y):
        h=[(q[0].z,o) for o,t in T_ for q in [t.ray_cast(V3((x,y,3)),V3((0,0,-1)))] if q[0]];return max(h,key=lambda k:k[0]) if h else (None,None)
    lids={top(x/20,y/10)[1] for x in range(-5,6) for y in range(-9,10)}-{None};z0=top(0,CUT)[0];e.location=cf((0,0,.6065-z0))
    old=lambda x,y:.4830+.1235*(1-min(1,abs(x)/.3265)**2.5)*(1-min(1,abs(y)/1.0265)**8)
    def dz(x,y):
        q=top(x,y)[0];return 0. if q is None else q-z0+.6065-old(x,y)
    from functools import lru_cache
    G_=lru_cache(None)(lambda i,j:dz(i*.01,j*.01))
    def dzi(x,y):
        i,j=math.floor(x/.01),math.floor(y/.01);u,v=x/.01-i,y/.01-j;return (G_(i,j)*(1-u)+G_(i+1,j)*u)*(1-v)+(G_(i,j+1)*(1-u)+G_(i+1,j+1)*u)*v
    for o in CF.objects:
        if o.type=='MESH' and o.name.startswith(('CF_SNOW','CF_FRONT_SNOW','CF_GRAINS','CF_CRUMBS','CF_DROPS','CF_PETAL','CF_ROSARY')):
            for v in o.data.vertices:v.co.z+=dzi(v.co.x,v.co.y)
    k=dzi(.018,-.125)
    for o in CF.objects:
        if o.name.startswith('CF_PHONE_'):o.location.z+=k
    bz=D.materials['CF_bronze_cut'];pr=D.materials['CF_bronze_inside']
    for o in lids:
        for back in(True,False):
            me=bpy.data.meshes.new_from_object(o.evaluated_get(dg));me.transform(o.matrix_world);b_=bmesh.new();b_.from_mesh(me);bmesh.ops.bisect_plane(b_,geom=b_.verts[:]+b_.edges[:]+b_.faces[:],plane_co=(0,CUT,0),plane_no=(0,1,0),clear_inner=back,clear_outer=not back,dist=1e-6)
            if not b_.verts:b_.free();continue
            b_.to_mesh(me);b_.free();n=link(D.objects.new(('CF_LID_BACK_H' if back else 'CF_FRONT_LID_H'),me),R);n.location.z=.6065-z0;CF.objects.link(n)
            if back:
                k_=len(me.materials);me.materials.append(pr);me.materials.append(bz);m=n.modifiers.new('厚','SOLIDIFY');m.thickness=.003;m.offset=-1;m.material_offset=k_;m.material_offset_rim=k_+1;m.use_even_offset=True
        D.objects.remove(o)
    for o in list(CF.objects):
        if o.name in('CF_LID_BACK','CF_FRONT_LID','CF_LID_FOOT','CF_LID_HEADER') or o.name.startswith('CF_OUT_') and o.name!='CF_OUT_GROUND':D.objects.remove(o)
    left=[o for o in obs if o.name in D.objects and o.type!='EMPTY'] if False else [o for o in c.all_objects if o.type!='EMPTY']
    return e,left

from props import tongphone as TP
from props import redmi as PH
SY=.1515/2053;TOP=.0016+.1515/2
def phone(old,img0,img1,name,nits):
    o=D.objects[old];r=o.rotation_euler.z;p=o.location.copy()
    for q in(o,D.objects[old+'_屏']):q.hide_render=q.hide_viewport=True
    e=PH.build(p,r,'weng',nits=nits,lens=78);e.name=name;m=D.materials[e['屏材质']].node_tree
    t=[n for n in m.nodes if n.type=='TEX_IMAGE' and n.image and ('来电' in n.image.name or '拨号' in n.image.name)]
    for n in t:n.image=IM[img0 if '来电' in n.image.name else img1]
    if len(t)<2:print('PV !! 手机屏没换上',old,[n.image.name for n in m.nodes if n.type=='TEX_IMAGE' and n.image])
    return e
pT=TP.place(D.objects['佟瑶的手机'],lens=78);pT.name='佟瑶手机';pT.rotation_mode='XYZ'
pW=phone('翁老板的手机','weng_card','weng_call','翁手机',230)
TP.show(pT,[(1,'dialnum'),(round(T_UP*FPS)+1,'talknum',0)],end=FA);PH.show(pW,[(1,'off'),(round((T_W-2.55)*FPS)+1,'ring'),(round((T_W+.12)*FPS)+1,'dial')],end=FA)
kid=lambda e,n:next(o for o in e.children_recursive if o.name.split('.')[0]==n)
bT,bW=kid(pT,'身'),kid(pW,'身');mouth=kid(pT,'听筒口');kid(pT,'机身').name='佟瑶手机_壳';kid(pW,'机身').name='翁手机_壳'
FT=D.fonts.load(os.path.join(HERE,'..','..','fonts','NotoSansSC-Bold.otf'));FT.pack()
for n,p in(('茶杯_客1',(-.27,9.93,.7355)),('茶杯_客2',(.55,9.94,.7355))):
    o=D.objects.get(n)
    if o:
        for q in(o,*o.children_recursive):q.hide_render=q.hide_viewport=True
    with D.libraries.load(os.path.join(HERE,'..','..','sets','cup_p02.blend'),link=False) as (a,b):b.collections=['茶杯']
    c=b.collections[0];C.children.link(c);r=next(o for o in c.all_objects if o.name.startswith('茶杯_根'));r.location=p;r.rotation_euler.z=p[0]*9
for m in D.materials:
    if m.name.startswith('屏机_膜') and m.node_tree:
        for n in m.node_tree.nodes:
            if n.type=='MATH' and n.operation=='MULTIPLY':
                for k in n.inputs:
                    if abs(k.default_value-.75)<1e-4:k.default_value=.30
                    elif abs(k.default_value-.045)<1e-4:k.default_value=.015
for m in[D.materials['扫描_桌面']]:
    for n in m.node_tree.nodes:
        if n.type=='BUMP':n.inputs['Strength'].default_value*=.16
green=mat('屏字绿',em=(.32,.85,.52),es=1.5);ZS=.009125
def flat(txt,size,par,loc,m,name='屏字'):
    c=D.curves.new(name,'FONT');c.body=txt;c.size=size;c.align_x='CENTER';c.align_y='CENTER';c.materials.append(m);c.font=FT
    o=link(D.objects.new(name,c),par);o.location=loc;o.visible_shadow=False;return o

RB=random.Random(1255)
def loud(t):
    v=.05
    if gran['start']-.1<t<gran['end']-.2:v=.30+.62*abs(math.sin(t*9.1)*math.sin(t*3.3+.6))
    if T_UP<t<gran['start']:v=.16
    if gran['end']+.6<t<T_K-1.2:v=.09+.10*abs(math.sin(t*4.4))
    if T_K-.03<=t<T_K+.7:v=max(v,1.*math.exp(-(t-T_K)/.16))
    if t>=T_RING:
        u=((t-T_RING)/PER)%1.;w=((t-T_RING)/PER*2)%1.;v=min(1.,.16+min(1.,(t-T_RING)/.5)*(.75*math.exp(-u*4.2)+.28*math.exp(-w*5)))
    return v
def bars(par,x0,y0,z,w,h,ta,tb,seed):
    me=D.meshes.new('音量条');me.from_pydata([(-.5,-.5,0),(.5,-.5,0),(.5,.5,0),(-.5,.5,0)],[],[(0,1,2,3)]);me.materials.append(green);r=random.Random(seed);n=21
    for i in range(n):
        o=link(D.objects.new('音量条',me),par);e=math.exp(-((i-10)/6.5)**2);o.location=(x0+(i-10)*w/n,y0,z);o.visible_shadow=False;p=0.
        for f in range(int(ta*FPS)+1,int(tb*FPS)+2,2):
            k=loud((f-1)/FPS)*(.35+.65*e)*r.uniform(.45,1.1);p=max(k,p*.62);o.scale=(w/n*.52,max(w/n*.5,h*p),1);o.keyframe_insert('scale',frame=f)
        onoff(o,[(-1,False),(ta,True)])
bars(bT,0,-.0078,pT['屏'][3]*.001+.00003,.050,.012,T_UP,T_IN,1)

q=pT.location.copy();r0=pT.rotation_euler.z
def jig(t,a,n=9):
    for i in range(n):
        k=a*(1-i/(n-1))*(-1)**i;pT.location=q+V3((k*.6,k,abs(k)*.4));pT.rotation_euler.z=r0+k*2.;pT.keyframe_insert('location',frame=round(t*FPS)+1+i);pT.keyframe_insert('rotation_euler',frame=round(t*FPS)+1+i)
pT.keyframe_insert('location',frame=1);pT.keyframe_insert('rotation_euler',frame=1);jig(T_K,.0011)

wh=mat('按下的圈',em=(1,1,1),es=3.)
def tap(x,y,t):
    c=D.curves.new('圈','CURVE');c.dimensions='3D';c.bevel_depth=.00028;s_=c.splines.new('POLY');s_.points.add(39);s_.use_cyclic_u=True;c.materials.append(wh)
    for i,p_ in enumerate(s_.points):p_.co=(.0052*math.cos(i*math.pi/20),.0052*math.sin(i*math.pi/20),0,1)
    o=link(D.objects.new('圈',c),bW);o.location=(x,y,ZS);o.visible_shadow=False
    for dt,k,b_ in((0,.35,.00055),(.12,1.,.0004),(.42,1.75,.00002)):
        o.scale=(k,k,1);o.keyframe_insert('scale',frame=1+(t+dt)*FPS);c.bevel_depth=b_;c.keyframe_insert('bevel_depth',frame=1+(t+dt)*FPS)
    onoff(o,[(-1,False),(t,True),(t+.42,False)])
BY=TOP-1230*SY;tap(.0290,BY-.0145,T_W-1.05);tap(.004,BY+.001,T_W)
qw=pW.location.copy();rw=pW.rotation_euler.z;pW.keyframe_insert('location',frame=1);pW.keyframe_insert('rotation_euler',frame=1)
for t_,a in((T_W-2.55,.0016),(T_W-1.05,.0022),(T_W,.0010)):
    pW.keyframe_insert('location',frame=t_*FPS);pW.keyframe_insert('rotation_euler',frame=t_*FPS);pW.location+=V3((a*.7,a,0));pW.rotation_euler.z-=a*7;pW.keyframe_insert('location',frame=t_*FPS+4);pW.keyframe_insert('rotation_euler',frame=t_*FPS+4)
bpy.context.view_layer.update()
GR=.00062
HOLE=mouth.matrix_world@V3((0,0,-GR));print('PV 听筒',tuple(HOLE))

Wp=pW.matrix_world.translation
A_pos=[(-1.5,(.262,9.990,.985)),(T_UP,(.222,9.955,.968)),(T_UP+3,(.175,9.948,.955)),(T_K,(.150,9.965,.948)),(T_K+3.2,(.075,9.965,.985)),(T_W-.9,(-.040,10.02,.985)),(T_W+.9,(-.052,10.045,.965)),
       (T_RING-.25,(.050,10.045,.945)),(T_RING+.45,(.108,10.105,.880)),(T_IN-.42,HOLE+V3((-.003,-.026,.056))),(T_IN-.16,HOLE+V3((0,-.0010,.0085))),(T_IN,HOLE+V3((0,0,-.00006))),(T_IN+.4,HOLE+V3((0,0,-.01)))]
A_look=[(-1.5,(.150,10.150,.743)),(T_UP,(.146,10.158,.743)),(T_UP+3,(.140,10.165,.744)),(T_K,(.132,10.172,.744)),(T_K+3.2,(.045,10.215,.744)),(T_W-.9,(-.080,10.280,.744)),(T_W+.9,(-.072,10.280,.744)),(T_RING-.25,(.085,10.205,.744)),(T_RING+.45,(.128,10.190,.744)),(T_IN-.42,HOLE),(T_IN,HOLE+V3((0,.0001,-.002))),(T_IN+.4,HOLE+V3((0,.0001,-.02)))]
def low(v,k):
    y=v.y*(1+.30*k);return V3((v.x,y,v.z*(1-k)+math.hypot(v.x,y)*math.tan(math.radians(19))*k))
A_look=[(t,tuple(V3(l)+V3((0,.010,0))) if t<T_RING-.1 else l) for t,l in A_look]
A_lens=[(0,(78,)),(T_IN+1,(78,))]
A_pos=[(t,p if t>T_IN-.5 else tuple(path(A_look,t)+low(V3(p)-path(A_look,t),1-sm((t-T_RING)/.6))*1.78)) for t,p in A_pos]

B_pos=[(T_SN-.8,cf((.10,-.66,2.55))),(T_SN,cf((.085,-.62,1.85))),(T_SN+.5,cf((.072,-.575,1.36))),(T_SN+.95,cf((.060,-.535,1.075))),(T_SN+1.45,cf((.048,-.495,.905))),(T_SN+1.9,cf((.036,-.462,.785))),(T_SN+2.3,cf((.025,-.448,.690))),(T_BZ,cf((.012,-.449,.6035))),(T_BZ+.6,cf((.011,-.449,.586))),(T_WD,cf((.010,-.448,.5665))),(T_OLD,cf((.004,-.452,.528))),(T_OLD+.45,cf((.0,-.455,.470))),(T_PR,cf((.0,-.452,.400))),(T_CL-.12,cf((-.004,-.40,.355))),(T_CL+.45,cf((-.008,-.352,.340))),(T_CL+1.2,cf((-.008,-.346,.332))),(END+2.,cf((-.004,-.345,.312)))]
B_dir=[(T_SN-.8,(-74,)),(T_SN,(-69,)),(T_SN+.5,(-62,)),(T_SN+.95,(-54,)),(T_SN+1.45,(-43,)),(T_SN+1.9,(-31,)),(T_SN+2.3,(-18,)),(T_BZ,(-4,)),(T_OLD,(-4,)),(T_PR-.2,(-9,)),(T_CL-.12,(-60,)),(T_CL+.45,(-86,)),(END+3,(-87,))]
B_yaw=[(T_SN-1.5,(16,)),(T_SN,(13,)),(T_LID-.5,(6,)),(T_BZ,(3,)),(T_WD,(0,)),(T_OLD+.4,(-3,)),(T_CL,(-2,)),(END+2,(1.5,))]
B_lens=[(T_SN,(55,)),(T_LID,(58,)),(T_BZ,(62,)),(T_PR,(62,)),(T_CL+.5,(50,)),(END,(51,))]
B_foc=[(T_SN-.8,(2.1,)),(T_SN,(1.34,)),(T_SN+.5,(.87,)),(T_SN+.95,(.62,)),(T_SN+1.45,(.475,)),(T_SN+1.9,(.38,)),(T_SN+2.3,(.31,)),(T_BZ-.1,(.165,)),(T_BZ,(.150,)),(T_WD,(.148,)),(T_OLD-.2,(.153,)),(T_OLD+.35,(.19,)),(T_PR,(.16,)),(T_CL-.12,(.35,)),(T_CL+.45,(.339,)),(T_CL+1.2,(.331,)),(END+2,(.311,))]
def camera():
    c=D.cameras.new('CAM');o=link(D.objects.new('CAM',c));S.camera=o;c.clip_start=.00008;c.clip_end=200;c.sensor_width=36;c.dof.use_dof=True;o.rotation_mode='QUATERNION';nz=[fbm(N,.42,150+i) for i in range(6)];q0=None
    for f in range(1,N+1):
        t=(f-1)/FPS;i=f-1
        if f<FA:
            p=path(A_pos,t);l=path(A_look,t);near=(p-HOLE).length;u=sm((t-T_IN+.60)/.35);a_=sm((.13-near)/.07);l=l.lerp(HOLE+V3((0,0,-.0035)),a_)
            z_=(p-l).normalized();p=HOLE+V3(((p-HOLE).x*sm((near-.0015)/.03),(p-HOLE).y*sm((near-.0015)/.03),(p-HOLE).z));z_=(p-l).normalized();x_=(V3((0,0,1))*(1-u)+V3((0,1,0))*u).cross(z_).normalized();q=Matrix((x_,z_.cross(x_),z_)).transposed().to_quaternion();amp=min(1.,near/.5)**1.5;d=(l-p).length;lens=path(A_lens,t)[0];d=min(d,near) if t>T_IN-.9 else d;fs=max(1.8,.26*lens**2/(50*max(d,.0004)*1000));fs=fs*(1+.6*sm((t-T_IN+.9)/.5));fs=max(fs,22*(1-sm((t-T_IN+.55)/.45)))
        else:
            p=path(B_pos,t);pi,ya=math.radians(path(B_dir,t)[0]),math.radians(path(B_yaw,t)[0]);q=Quaternion((0,0,1),ya)@Quaternion((1,0,0),math.pi/2+pi);d=path(B_foc,t)[0];amp=min(1.,d/.5)*(.8-.68*sm((t-T_CL+.3)/1.));lens=path(B_lens,t)[0];fs=max(1.8,(.34 if t>T_BZ-.5 else .30)*lens**2/(50*d*1000))
        p=p+V3([nz[k][i] for k in range(3)])*.009*amp
        r=[nz[3+k][i]*(0 if amp<=.02 else .45 if f<FA else .45-.40*sm((t-T_CL+.3)/1.)) for k in range(3)];q=q@Quaternion((1,0,0),math.radians(r[0]))@Quaternion((0,1,0),math.radians(r[1]))@Quaternion((0,0,1),math.radians(r[2]))
        if q0 and q0.dot(q)<0:q.negate()
        q0=q;o.location=p;o.rotation_quaternion=q;c.lens=lens;c.dof.focus_distance=max(.0003,d);c.dof.aperture_fstop=fs
        o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f);c.keyframe_insert('lens',frame=f);c.dof.keyframe_insert('focus_distance',frame=f);c.dof.keyframe_insert('aperture_fstop',frame=f)
    lin(o);lin(c)
    for idb in(o,c):
        for fc in [fc for l in idb.animation_data.action.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves]:
            for k in fc.keyframe_points:
                if round(k.co.x)==FA-1:k.interpolation='CONSTANT'
    return o
CAM=camera()
def campose(t):
    p=path(A_pos,t);q=(path(A_look,t)-p).to_track_quat('-Z','Y');return p,q

NEW=[]
def light(n,kind,loc,e,col=(1,1,1),size=.2,rot=None,to=None,sy=None,**k):
    l=D.lights.new(n,kind);l.energy=e;l.color=col
    if kind=='AREA':
        l.size=size
        if sy:l.shape='RECTANGLE';l.size_y=sy
    elif kind!='SUN':l.shadow_soft_size=size
    for a,v in k.items():setattr(l,a,v)
    o=link(D.objects.new(n,l));o.location=loc;NEW.append(o)
    if to is not None:o.rotation_euler=(V3(to)-V3(loc)).to_track_quat('-Z','Y').to_euler()
    return o
NL=[]
street=light('街灯',"AREA",cf((1.5,1.25,1.75)),36,(1.,.61,.31),.22,to=cf((0,-.1,.6)));NL.append(street)
sky=light('雪夜天光',"AREA",cf((-1.0,-.8,3.0)),5,(.34,.56,1.),2.2,to=cf((0,0,.6)));NL.append(sky)
hz=light('双闪',"AREA",cf((-1.6,1.3,1.1)),0,(1.,.40,.06),.25,to=cf((0,0,.6)));NL.append(hz)
fall=lambda a:[(T_SN-.4,0),(T_SN+1.6,a),(T_LID+.1,a),(T_BZ+.15,a*.25),(T_WD-.2,a*.03),(T_WD+.4,0)]
p02.key(street.data,'energy',fall(36));p02.key(sky.data,'energy',fall(17))
t=T_SN-.2
while t<T_LID+.6:
    for a,e in((0,0),(.07,9),(.34,9),(.46,0)):hz.data.energy=e*sm((t+a-T_SN)/1.2);hz.data.keyframe_insert('energy',frame=1+(t+a)*FPS)
    t+=.86
sec=light('切面光',"AREA",(0,0,0),0,(.80,.89,1.),.10);sec.parent=CAM;sec.location=(-.115,.075,.015);sec.rotation_euler=V3((.10,-.075,-.115)).to_track_quat('-Z','Y').to_euler();NL.append(sec)
p02.key(sec.data,'energy',[(T_LID-.5,0),(T_BZ-.1,.014),(T_WD,.007),(T_OLD,.004),(T_PR-.1,.002),(T_CL-.2,0)]);sec.data.color=(.45,.66,1.)
leak=light('漏下来的光',"AREA",cf((.035,CUT-.007,.640)),0,(.24,.50,1.),.030,to=cf((.0,CUT+.004,.50)),spread=math.radians(110));leak.visible_camera=False;NL.append(leak)
p02.key(leak.data,'energy',[(T_LID-.3,0),(T_BZ,.035),(T_WD,.055),(T_OLD,.07),(T_PR+.3,.035),(T_CL,0)])

PULSE=[];t=T_RING;per=PER*3
while t<END-1.6:PULSE.append(t);t+=per
def pulse(x):
    v=0.
    for p in PULSE:
        u=x-p
        if 0<=u<per*1.6:v=max(v,sm(u/.20)*(1-sm((u-.34)/.95)))
    return v
def drive(idb,prop,fn,a,b):
    for f in range(int(a*FPS)+1,int(b*FPS)+2):setattr(idb,prop,fn((f-1)/FPS));idb.keyframe_insert(prop,frame=f)
void=light('帘后光',"AREA",cf((.03,-.14,.405)),0,(.24,.50,1.),.14,to=cf((0,-.26,.50)));NL.append(void)
side=light('缝里光',"AREA",cf((.0195,-.24,.548)),0,(.16,.42,1.),.02,to=cf((.0195,-.29,.578)));NL.append(side)
g=lambda x:sm((x-T_LID)/.7)
drive(void.data,'energy',lambda x:g(x)*(.10+.95*pulse(x))*.14*(1-sm((x-T_PR)/.5)),T_LID,T_CL+.5)
drive(side.data,'energy',lambda x:g(x)*(.12+.95*pulse(x))*.022*(1-sm((x-T_OLD)/.5)),T_LID,T_CL+.5)
cl=light('布上微光',"AREA",cf((-.225,-.185,.125)),0,(.62,.79,1.),.07,to=cf((-.03,-.345,0)),spread=math.radians(95));NL.append(cl)
p02.key(cl.data,'energy',[(T_PR,0),(T_CL+.5,.010),(END-1.3,.008),(END-.62,0)])
pk=light('口袋漫光',"AREA",cf((-.034,-.405,.128)),0,(.50,.74,1.),.030,to=cf((-.034,-.322,.066)),spread=math.radians(120));NL.append(pk)
drive(pk.data,'energy',lambda x:(.03+.97*pulse(x))*.0065*sm((x-T_PR)/.6)*(1-sm((x-END+1.2)/.6)),T_PR-.2,END+.1)
for o in list(CF.objects):
    if o.type!='EMPTY' and not o.name.startswith(('CF_OUT_','CF_PHONE',*OLDTOP)):D.objects.remove(o)
LE,LC=prop('prop_layers',cf((0,CUT,.6065)),[]);LYO=list(LC.all_objects);CLOTH=next(o for o in LYO if o.name.startswith('CLOTH'));CLOTH.location=(0,-.03,-.6065)
for o in LYO:
    if o.type=='EMPTY':continue
    if o.name.startswith(('LAYERS_BRONZE','LAYERS_ICE','LAYERS_FROST')):o.hide_render=True
    elif o is CLOTH:onoff(o,[(-1,False),(T_PR-.3,True)])
    else:onoff(o,[(-1,False),(T_LID-.75,True),(T_CL+.6,False)])
glow=D.materials['LY_cloth'].node_tree.nodes['GLOW'].outputs[0]
drive(glow,'default_value',lambda x:(.015+.80*pulse(x))*sm((x-T_PR)/.6)*(1-sm((x-END+1.2)/.6)),T_PR-.2,END+.1)
kb=CLOTH.data.shape_keys.key_blocks['BUZZ'];rb=random.Random(5)
drive(kb,'value',lambda x:pulse(x)*(.6*math.sin(x*FPS*2.6)+.4*rb.uniform(-1,1)),T_PR,END+.1)
for o in NL:onoff(o,[(-1,False),(T_IN,True)])
HC=hero('casket')
gone=lambda o:o.hide_render or any(c.hide_render for c in o.users_collection)
for o in HC[1]:
    if not gone(o):onoff(o,[(-1,False),(T_IN,True),(T_LID-.75,False)])
m=D.materials['CF_snow'];nt=m.node_tree;b_=nt.nodes['Principled BSDF'];lk=b_.inputs['Base Color'].links[0].from_socket
mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.inputs[0].default_value=.62;nt.links.new(lk,mx.inputs[6]);mx.inputs[7].default_value=(.88,.94,1.,1);nt.links.new(mx.outputs[2],b_.inputs['Base Color'])
tc=nt.nodes.new('ShaderNodeTexCoord');vo=nt.nodes.new('ShaderNodeTexVoronoi');vo.inputs['Scale'].default_value=420;nt.links.new(tc.outputs['Object'],vo.inputs['Vector']);sp=nt.nodes.new('ShaderNodeSeparateColor');nt.links.new(vo.outputs['Color'],sp.inputs[0])
def mth(op,a,b):
    q=nt.nodes.new('ShaderNodeMath');q.operation=op
    for k,v in enumerate((a,b)):
        if isinstance(v,(int,float)):q.inputs[k].default_value=v
        else:nt.links.new(v,q.inputs[k])
    return q.outputs[0]
glint=mth('MULTIPLY',mth('GREATER_THAN',sp.outputs[0],.982),mth('LESS_THAN',vo.outputs['Distance'],.20));b_.inputs['Emission Color'].default_value=(.80,.90,1.,1)
gs=mth('MULTIPLY',glint,1.);nt.links.new(gs,b_.inputs['Emission Strength']);p02.key(gs.node.inputs[1],'default_value',[(T_SN-.4,0),(T_SN+1.6,1.1),(T_LID+.1,1.1),(T_BZ-.1,0)])
PP=D.objects['CF_PHONE_POS'];cup,CP=hero('cupphone')
cup.parent=PP;cup.location=(0,0,.0010);cup.rotation_euler.x=math.radians(.96)
for o in CP:
    if o.type!='EMPTY':onoff(o,[(-1,False),(T_IN,True),(T_WD,False)])
cs=D.objects['cupphone_screen'];cs.data.materials[0].node_tree.nodes['SCREEN'].image=IM['lid_talk'];cs['screen_power']=.75
for o in CF.objects:
    if o.type=='EMPTY':continue
    if o.name.startswith('CF_FRONT_'):onoff(o,[(-1,False),(T_IN,True),(T_LID-.75,False)])
    elif o.name.startswith('CF_OUT_') or o.name.startswith('CF_LID_FOOT') or o.name=='CF_LID_HEADER':onoff(o,[(-1,False),(T_IN,True),(T_WD,False)])
    elif o.name.startswith(OLDTOP):onoff(o,[(-1,False),(T_IN,True),(T_OLD,False)])
    elif o.name.startswith('CF_PHONE'):onoff(o,[(-1,False),(T_IN,True),(T_WD,False)])
    else:onoff(o,[(-1,False),(T_LID-.75,True),(T_CL+.6,False)])

def snowfall(n=420):
    R_=random.Random(12150);me=D.meshes.new('雪片');vs=[];fs=[]
    for k in range(3):
        a0=k*math.pi/3
        for i in range(6):
            a=i*math.pi/3+.2*k;r=1+.35*R_.uniform(-1,1);vs.append((math.cos(a)*r*math.cos(a0),math.sin(a)*r,math.cos(a)*r*math.sin(a0)))
        fs.append(tuple(range(k*6,k*6+6)))
    me.from_pydata(vs,[],fs);m=mat('雪片',(.92,.95,1.),.6);b=m.node_tree.nodes['Principled BSDF'];b.inputs['Subsurface Weight'].default_value=0;me.materials.append(m)
    b.inputs['Emission Color'].default_value=(.62,.76,1.,1);p02.key(b.inputs['Emission Strength'],'default_value',[(T_IN,.9),(T_SN+.8,.55),(T_SN+1.7,.12),(T_LID,.03)])
    f0,f1=FA-2,int((T_BZ+.3)*FPS)
    cam=[(f,path(B_pos,(f-1)/FPS)) for f in range(f0,f1,8)]
    for i in range(n):
        o=link(D.objects.new('雪片',me));zc=R_.uniform(.62,3.6);x,y=R_.gauss(.05,.36+.12*zc),R_.gauss(-.1,.30+.10*zc);v=R_.uniform(.55,1.0);s=.00075*math.exp(R_.gauss(0,.42));o.scale=(s*1.6,)*3;ph,fr,am=R_.uniform(0,6.28),R_.uniform(1.2,3.),R_.uniform(.008,.03);r0=[R_.uniform(0,6.28) for _ in range(3)]
        for f in list(range(f0,f1,8))+[f1]:
            tt=(f-f0)/FPS;z=zc-v*tt;o.location=cf((x+am*math.sin(ph+fr*tt)+.05*tt,y+am*math.cos(ph*1.3+fr*tt),z));o.rotation_euler=(r0[0]+tt*fr,r0[1]+tt*.7,r0[2]);o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
            if z<.58:break
        lin(o)
        if any((V3(c_)-cf((x,y,zc-v*(f-f0)/FPS))).length<.42 for f,c_ in cam):D.objects.remove(o);continue

        zl=.600;tl=(zc-zl)/v
        onoff(o,[(-1,False),(T_IN,True),(min((f0-1)/FPS+tl,T_BZ+.3),False)])
snowfall()

sy=.1426/1974
for i in range(int(T_IN-T_UP),int(T_WD-T_UP)+2):
    o=flat('通话中 00:%02d'%i,.0067,cup,(0,.0713-835*sy,.0079),green);onoff(o,[(-1,False),(max(T_IN,T_UP+i),True),(T_UP+i+1,False)])
bars(cup,0,.0713-1010*sy,.0079,.049,.0122,T_IN,T_WD,2)

before={o.name for o in S.objects}
for o in NEW:o.hide_render=o.hide_render
hold=[(o,o.data.energy) for o in NEW]
MY=[o.name for o in NEW];ens={}
import look
_lk=look.lowkey
look.lowkey=lambda key=(),fill=.12:_lk(key=[*key,*MY],fill=fill)
K,W=p02.film(None,n=N,skip=('LY_','蓝线瓷','扫描_桌面','CF_','S16_','按下','屏'))
look.lowkey=_lk
K.data.energy*=.42;W.data.energy*=.22
kc=D.materials.new('卡_黑');kc.use_nodes=True;kb_=kc.node_tree.nodes['Principled BSDF'];kb_.inputs['Base Color'].default_value=(0,0,0,1);kb_.inputs['Roughness'].default_value=1;kb_.inputs['Specular IOR Level'].default_value=0
me=D.meshes.new('反光黑卡');me.from_pydata([(-.75,-.22,0),(.75,-.22,0),(.75,.22,0),(-.75,.22,0)],[],[(0,1,2,3)]);me.materials.append(kc);KC=link(D.objects.new('反光黑卡',me));KC.location=(.05,10.96,1.555)
KC.visible_camera=KC.visible_diffuse=KC.visible_shadow=KC.visible_transmission=KC.visible_volume_scatter=False
for o in [o for o in S.objects if (o.type=='LIGHT' and o not in NEW and not o.hide_render) or o.name.startswith('LOOK_HAZE')]:onoff(o,[(-1,True),(T_IN+.02,False)])
for o in[o for o in S.objects if o.type in('MESH','CURVE','FONT') and not o.hide_render and abs(o.matrix_world.translation.x)<30 and o.name not in CF.all_objects and o not in NEW]:
    q=o
    while q.parent:q=q.parent
    if q.name=='CAM' or q.name.startswith(('CF_','HERO_','prop_layers')) or (o.animation_data and o.animation_data.action and any('hide_render' in fc.data_path for l in o.animation_data.action.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves)):continue
    onoff(o,[(-1,True),(T_IN+.04,False)])
p02.subs('12-55',CAM)
