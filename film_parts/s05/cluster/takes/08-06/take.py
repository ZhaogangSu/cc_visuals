"""render script"""
import sys,os;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'));import sc08 as K
import bpy,bmesh,math,random
import numpy as np
from mathutils import Vector,Euler,Matrix,noise
N=720;K.setup(N);S=K.S;O=bpy.data.objects;R=K.hearse();rnd=random.Random(806)
fr=lambda t:1+t*30
def lerp(a,b,u):return a+(b-a)*u
def ss(u):u=max(0,min(1,u));return u*u*(3-2*u)
def put(o,p=True):
    S.collection.objects.link(o)
    if p:o.parent=R
    return o
def key(o,path,f):o.keyframe_insert(path,frame=f)
def nz(t,k,s=1):return noise.noise(Vector((t*s,k*9.7,k*3.1)))
def hide(l,cam=True):
    l.visible_camera=l.visible_glossy=l.visible_transmission=False;return l

BR=[11.0]
for d in(.80,.70,.60,.52,.46,.43,.46,.52,.62,.78,1.0,1.3):BR.append(BR[-1]+d)
AMP=[.7,.9,1,1,1,1,1,.95,.85,.7,.5,.34,.2]
def sob(t):
    """render script"""
    return sum(a*min(1,(t-b)/.07)*math.exp(-(t-b)*3.6) for a,b in zip(AMP,BR) if t>b)

K.lamps(屏幕仪表=.12,手机=1,后厢垫光=.012)
K.state(curtain='留缝',phone='来电',roses='TILTED')
for o in O:
    if o.name.startswith('帘_') and '留缝' not in o.name:K.vis(o,False)
O['ROSES_TILTED_ROOT'].location.y-=.09;O['CASKET_ROOT'].location.y-=.016
K.hide_col('CASKET_FALSE_BOTTOM','CASKET_MATTRESS','CASKET_INTERIOR')
S.render.film_transparent=False
bg=K.outside('madison',.6,rz=math.pi/2)
for t,v in((0,.10),(13.5,.10),(15.5,.16),(20,.16),(22,.30),(24,.30)):bg.inputs[1].default_value=v;bg.inputs[1].keyframe_insert('default_value',frame=fr(t))

wt=S.world.node_tree;W=lambda t:wt.nodes.new('ShaderNode'+t);env=next(n for n in wt.nodes if n.type=='TEX_ENVIRONMENT');tc=W('TexCoord');sx=W('SeparateXYZ');wt.links.new(tc.outputs['Generated'],sx.inputs[0])
def ramp(a,b):
    m=W('MapRange');m.interpolation_type='SMOOTHSTEP';wt.links.new(sx.outputs[2],m.inputs[0]);m.inputs[1].default_value=a;m.inputs[2].default_value=b;return m.outputs[0]
def wmix(f,a,col):
    m=W('MixRGB');wt.links.new(f,m.inputs[0]);wt.links.new(a,m.inputs[1])
    if isinstance(col,tuple):m.inputs[2].default_value=(*col,1)
    else:wt.links.new(col,m.inputs[2])
    return m.outputs[0]
SKY=W('MixRGB');wt.links.new(ramp(.45,1.),SKY.inputs[0]);SKY.inputs[1].default_value=(.030,.021,.016,1);SKY.inputs[2].default_value=(.006,.006,.008,1)
gm=W('Gamma');sc_=W('SeparateColor');wt.links.new(env.outputs[0],sc_.inputs[0]);mx=W('Math');mx.operation='MAXIMUM';wt.links.new(sc_.outputs[0],mx.inputs[0]);wt.links.new(sc_.outputs[2],mx.inputs[1]);mi=W('Math');mi.operation='MINIMUM';wt.links.new(sc_.outputs[1],mi.inputs[0]);wt.links.new(mx.outputs[0],mi.inputs[1])
cc_=W('CombineColor');wt.links.new(sc_.outputs[0],cc_.inputs[0]);wt.links.new(mi.outputs[0],cc_.inputs[1]);wt.links.new(sc_.outputs[2],cc_.inputs[2]);wt.links.new(cc_.outputs[0],gm.inputs[0])
a=wmix(ramp(.40,.56),gm.outputs[0],SKY.outputs[0]);m=ramp(-.42,-.55);a=wmix(m,a,(.085,.055,.034));wt.links.new(a,bg.inputs[0])
for t,e in((0,.75),(5,.9),(7.5,1.6),(9,2.0),(11,2.0),(12.5,1.9),(15,1.9),(17,2.0),(20,2.0),(22,1.6),(24,1.6)):S.view_settings.exposure=e;S.view_settings.keyframe_insert('exposure',frame=fr(t))
SOD=(1,.46,.13)
hide(sd:=K.light('钠灯侧后','AREA',(3.4,1.5,3.3),14,SOD,.16,look=(.60,-.25,1.30)))
hide(se:=K.light('钠灯后窗','AREA',(-2.6,2.6,3.2),5,SOD,.20,look=(0,.2,1.2)))
hide(K.light('钠灯进后厢','AREA',(-.50,3.05,1.70),1.0,SOD,.07,look=(.06,1.55,1.40),parent=R))
for n,at,lk,e,sz in(('暗部前',(-.45,-.45,1.50),(.2,.5,.9),.05,.35),('暗部后',(-.40,1.6,1.72),(.2,1.7,1.0),.03,.5)):hide(K.light(n,'AREA',at,e,(.55,.72,1),sz,look=lk,parent=R))

sw=round(fr(1.36));p0=O['iPhone'].location.copy();ph=O['iPhone'];p0+=Vector((0,.010,.038))
ph.location=p0
for o in list(O):
    if o.name.startswith(('iPhone_屏_','iPhone_字_')):
        for on,pre in((1,'来电'),(0,'通话')):
            if pre in o.name:
                o.hide_viewport=False;o.hide_render=not on;key(o,'hide_render',1);o.hide_render=bool(on);key(o,'hide_render',sw)
ti=O['iPhone_字_通话_计时']
for i in range(7):
    o=ti.copy();o.data=ti.data.copy();o.data.body=f'0:0{i}';o.animation_data_clear();S.collection.objects.link(o)
    o.hide_render=True;key(o,'hide_render',1);o.hide_render=False;key(o,'hide_render',sw+i*30);o.hide_render=True;key(o,'hide_render',sw+i*30+(30 if i<6 else 700))
ti.animation_data_clear();ti.hide_render=True
pwr=lambda n,pts:[(O[n].__setitem__('screen_power',v),key(O[n],'["screen_power"]',fr(t))) for t,v in pts]
pwr('iPhone_屏_来电',((0,.8),(.42,.8),(.54,.10),(.70,.10),(.80,.8),(2,.8)));pwr('iPhone_屏_通话',((0,.7),(24,.7)))
for f in range(1,sw+4):
    a=.0006 if f<fr(.85) else 0
    ph.location=p0+Vector((a*(1 if f%2 else -1),a*rnd.uniform(-1,1),abs(a)*rnd.random()));key(ph,'location',f)
def emat(n,col,st):
    m=bpy.data.materials.new(n);m.use_nodes=True;t=m.node_tree;t.nodes.clear();e=t.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(*col,1);e.inputs[1].default_value=st;o=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(e.outputs[0],o.inputs[0]);return m,e.inputs[1]
def pill(n,w,h,m):
    me=bpy.data.meshes.new(n);v=[]
    for cx,a0 in((w/2-h/2,-90),(-w/2+h/2,90)):v+=[(cx+h/2*math.cos(math.radians(a0+a)),h/2*math.sin(math.radians(a0+a)),0) for a in range(0,181,12)]
    me.from_pydata(v,[],[tuple(range(len(v)))]);me.materials.append(m);o=O.new(n,me);S.collection.objects.link(o);o.parent=ph;return o
tr=pill('滑条',.0533,.0111,emat('滑条',(.165,.15,.24),.8)[0]);kn=pill('滑块',.0098,.0098,emat('滑块',(.92,.92,.95),.8)[0]);kd=pill('滑块绿',.0046,.0046,emat('滑块绿',(.05,.50,.12),.8)[0])
tr.location=(0,.0256,.0006);kd.parent=kn;kd.location=(0,0,.0001)
for f in range(1,sw+2):
    t=(f-1)/30;kn.location=(lerp(-.0211,.0211,ss((t-.90)/.36)),.0256,.0008);key(kn,'location',f)
for o in(tr,kn,kd):
    o.hide_render=True;key(o,'hide_render',1);o.hide_render=False;key(o,'hide_render',int(fr(.86)));o.hide_render=True;key(o,'hide_render',sw)
ring=[(1,1),(fr(.42),1),(fr(.54),.10),(fr(.70),.10),(fr(.80),1),(sw,1)]
K.pulse('手机漏光',[(f,2.0*k) for f,k in ring]+[(sw+4,3.),(N,3.)]);O['手机漏光'].data.color=(.80,.80,1)
WH=(.93,.95,1)
pc=hide(K.light('手机照玻璃','AREA',(.05,-.10,.95),0,WH,.10,look=(.74,-.28,1.36),parent=R));K.kf(pc.data,'energy',[(1,0),(sw,0),(fr(8),0),(fr(11),.35),(fr(15),.35),(fr(16),.12),(N,.12)])
pw=hide(K.light('手机白','AREA',(-.05,.03,.84),.0,WH,.12,look=(-.05,-.10,1.6),parent=R));K.kf(pw.data,'energy',[(f,.25*k) for f,k in ring]+[(sw+5,.75),(fr(8),.75),(fr(9.4),.22),(N,.22)])

def card(name,sd,n=5):
    w,h=420,640;Y,X=np.mgrid[0:h,0:w].astype('f4');x=X/w-.5;y=Y/w;g=np.random.default_rng(sd);C=np.stack([.075+.03*y,.035+.03*y,.03+.055*y],-1)*np.ones((h,w,1))
    d=np.hypot(x,y-1.02);a=np.arctan2(y-1.02,x);ray=.5+.5*np.sin(a*36+np.sin(a*7)*2)
    C+=np.exp(-((d-.235)/.010)**2)[...,None]*np.array((.75,.50,.16))+(np.exp(-(d/.20)**2)*.40+np.exp(-np.maximum(d-.24,0)/.12)*(d>.24)*ray*.22)[...,None]*np.array((.95,.66,.28))
    for k in range(n):
        cx=(k-(n-1)/2)*.155+g.uniform(-.015,.015);t=.30+.16*g.random()+.10*(1-abs(k-(n-1)/2)/3);m=(abs(x-cx)<.026+.004*np.sin(y*40+k))&(y<t)&(y>.07);C[m]=(np.array((.62,.52,.36))*(.30+.55*np.clip((y-t+.30)/.30,0,1))[...,None]*(1-.5*np.clip((x-cx)/.03,0,1))[...,None])[m]
        q=np.sqrt(((x-cx)/.014)**2+((y-t-.045)/.036)**2);C+=np.clip(1.3-q,0,1)[...,None]*np.array((1,.78,.36))+np.exp(-np.hypot(x-cx,y-t-.04)/.055)[...,None]*np.array((.50,.27,.08))
    e=np.minimum(np.minimum(x+.5,.5-x),np.minimum(y,h/w-y));C=np.where((e<.035)[...,None],np.array((.42,.30,.12)),C);C*=(.90+.12*g.random((h,w,1)));A=np.ones((h,w,4),'f4');A[...,:3]=np.clip(C,0,1);im=bpy.data.images.new(name,w,h);im.pixels.foreach_set(A.ravel());im.update();im.pack();return im
for mn,sd,n in(('N_圣卡正',4,5),('N_圣卡反',9,3)):
    im=card(mn+'_图',sd,n);k=0
    for x in bpy.data.materials[mn].node_tree.nodes:
        if x.type=='TEX_IMAGE' and any(l.to_socket.name=='Base Color' for l in x.outputs[0].links):x.image=im;k+=1
    print('圣卡换图',mn,k)

bpy.context.view_layer.update()
def dup(n,at,rot,sc=1):
    a=O[n];o=a.copy();S.collection.objects.link(o);b=[a.matrix_world@Vector(c) for c in a.bound_box];c=sum(b,Vector())/8;lo=min(v.z for v in b);c.z=lo
    o.parent=R;o.matrix_parent_inverse=Matrix();o.matrix_world=Matrix.Translation(at)@Euler(rot).to_matrix().to_4x4()@Matrix.Scale(sc,4)@Matrix.Translation(-c)@a.matrix_world;return o
for n,at,rt in(('硬币25分',(.012,.115,.7425),(.03,0,.4)),('硬币10分',(.034,.098,.7415),(0,.05,1)),('硬币1分',(-.062,.128,.742),(.04,0,2)),('硬币25分b',(.052,.150,.7435),(0,.03,.9)),('硬币1分',(.020,.106,.7445),(.10,.06,.2)),('硬币10分',(-.083,.100,.7385),(.03,-.10,1.4)),('硬币1分',(.022,-.020,.6625),(0,0,.4)),('小票',(.062,.215,.7435),(.05,-.04,1.2)),('小票',(-.070,.260,.7435),(.02,.07,-.5))):dup(n,at,rt)

bm_=hide(K.light('过缝光','SPOT',(-.02,-.05,1.52),0,WH,.02,look=(.05,1.62,1.40),parent=R,spot_size=math.radians(17),spot_blend=.35))
K.kf(bm_.data,'energy',[(f,4.*k) for f,k in ring]+[(sw+5,12.),(fr(8.3),9.),(fr(9.4),.45),(N,.45)])

def glint(t):
    return 0 if t<9.35 or t>11.25 else ss((t-9.35)/.14)*(.56+.44*math.cos((t-9.5)*2*math.pi/.58))*(1-ss((t-10.85)/.4))
sg_=bpy.data.materials['S16_slit_glow'].node_tree.nodes['SLIT_GLOW'].inputs;sg_['Radius'].default_value=.17;sg_['Color'].default_value=(.50,.74,1,1);sg_['Everywhere'].default_value=.012
SL=[K.light('底缝光_滚轴','AREA',(.05,.985,.812),0,(.50,.74,1),.30,look=(.03,.78,.66),parent=R,shape='RECTANGLE',size_y=.010),K.light('底缝光_帘脚','AREA',(.05,.96,.80),0,(.50,.74,1),.20,look=(.05,.60,.86),parent=R,shape='RECTANGLE',size_y=.012)]
for l in SL:hide(l)
for f in range(int(fr(9.2)),int(fr(11.4))):
    g=glint((f-1)/30);sg_['Strength'].default_value=.30*g;sg_['Strength'].keyframe_insert('default_value',frame=f)
    for l,e in zip(SL,(.16,.10)):l.data.energy=e*g;l.data.keyframe_insert('energy',frame=f)
for o in O:
    if '_头枕' in o.name:o.hide_render=True

for n in('帘_留缝_左','帘_留缝_右'):
    me=O[n].data
    for v in me.vertices:
        x,y,z=v.co;h_=max(0,min(1,(1.66-z)/.5));v.co.y+=h_*(.016*noise.noise(Vector((x*5.5,z*1.1,2)))+.006*noise.noise(Vector((x*19,z*2.6,5))));v.co.x+=h_*.016*noise.noise(Vector((x*4,z*1.7,8)))

from mathutils.bvhtree import BVHTree
bpy.context.view_layer.update()
BV=[BVHTree.FromPolygons([tuple(O[n].matrix_world@v.co) for v in O[n].data.vertices],[tuple(p.vertices) for p in O[n].data.polygons]) for n in('LID_HEAD_SHELL','LID_FOOT_SHELL')]
def lid(x,y):
    h=[a for b in BV for a in[b.ray_cast(Vector((x,y,2)),Vector((0,0,-1)))] if a[0]]
    return max(h,key=lambda a:a[0].z)[:2] if h else (None,None)
for mn in('S16_bronze_lid','S16_bronze'):
    m=bpy.data.materials.get(mn)
    if not m:continue
    nt=m.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');k=b.inputs['Base Color'];x=nt.nodes.new('ShaderNodeHueSaturation');x.inputs['Value'].default_value=.34
    if k.links:nt.links.new(k.links[0].from_socket,x.inputs['Color'])
    else:x.inputs['Color'].default_value=k.default_value
    nt.links.new(x.outputs[0],k);b.inputs['Coat Weight'].default_value=.8;b.inputs['Coat Roughness'].default_value=.09;b.inputs['Coat Tint'].default_value=(1,.86,.66,1)
for mn,k_ in(('ROSE_leaf',.32),('ROSE_fern',.30),('ROSE_euc_silver',.34),('ROSE_euc_willow',.34),('ROSE_stem',.4)):
    m=bpy.data.materials.get(mn)
    if not m:continue
    nt=m.node_tree
    for b in [n for n in nt.nodes if n.type in('BSDF_PRINCIPLED','BSDF_TRANSLUCENT','BSDF_DIFFUSE')]:
        k=b.inputs[0];x=nt.nodes.new('ShaderNodeHueSaturation');x.inputs['Value'].default_value=k_;x.inputs['Saturation'].default_value=.7
        if k.links:nt.links.new(k.links[0].from_socket,x.inputs['Color'])
        else:x.inputs['Color'].default_value=k.default_value
        nt.links.new(x.outputs[0],k)
CR=O['CASKET_ROOT'];Ci=CR.matrix_world.inverted();q=np.random.default_rng(83);V=[];F_=[];sg,rg=14,5;put_=[]
def bead(x,y,a,flat,el=1.,az=0.):
    """render script"""
    p,nn=lid(x,y)
    if p is None or nn.z<.12:return False
    dn=Vector((0,0,-1));dn=dn-nn*dn.dot(nn);w=dn.normalized() if dn.length>.02 else nn.cross(Vector((1,0,0))).normalized();t=nn.cross(w);g=q.uniform(0,6.28,3);n0=len(V);hh=a*flat;tail=.35*min(1,dn.length*2.2)
    for ri in range(rg+1):
        e=ri/rg*math.pi/2;rr_=a*math.cos(e)**.75 if ri<rg else 0;zz=hh*math.sin(e)
        for jj in range(sg if ri<rg else 1):
            b=6.2832*jj/sg;k=rr_*(1+.11*math.cos(2*b+g[0])+.07*math.cos(3*b+g[1])+.04*math.cos(5*b+g[2]));lw=k*math.cos(b);V.append(Ci@(p+nn*(zz*(1+tail*lw/max(a,1e-6)*.5)+.00002)+w*(lw*el+(a*tail*.35*math.sin(e)))+t*(k*math.sin(b)*(1-.18*(el-1)))))
    for ri in range(rg-1):
        for jj in range(sg):F_.append((n0+ri*sg+jj,n0+ri*sg+(jj+1)%sg,n0+(ri+1)*sg+(jj+1)%sg,n0+(ri+1)*sg+jj))
    for jj in range(sg):F_.append((n0+(rg-1)*sg+jj,n0+(rg-1)*sg+(jj+1)%sg,n0+rg*sg))
    F_.append(tuple(n0+jj for jj in reversed(range(sg))));return True
grid={}
def free(x,y,a,k=1.04):
    c=(int(x/.012),int(y/.012));return not any((x-u)**2+(y-w)**2<((a+b)*k)**2 for i in(-1,0,1) for j in(-1,0,1) for u,w,b in grid.get((c[0]+i,c[1]+j),()))
def add(x,y,a,flat,el=1.):
    if bead(x,y,a,flat,el):put_.append((x,y,a));grid.setdefault((int(x/.012),int(y/.012)),[]).append((x,y,a))

for i in range(26):
    x,y=q.uniform(-.31,.31),q.uniform(1.05,1.55);a=q.uniform(.0026,.0044);L=q.uniform(.02,.09);u=0
    while u<L:
        p,nn=lid(x,y)
        if p is None or nn.z<.15:break
        h=Vector((nn.x,nn.y));st=q.uniform(.0022,.0060);h=h.normalized() if h.length>.03 else Vector((0,-1));x+=h.x*st+q.normal(0,.0006);y+=h.y*st;u+=st
        if u<L and q.random()<.72:add(x,y,a*q.uniform(.16,.42),.45,q.uniform(1,1.5))
    add(x,y,a,.46,1.35)
for lo,hi,flat,n in((.0036,.0058,.36,150),(.0018,.0034,.46,1300),(.0006,.0016,.58,6500)):
    for i in range(n):
        x,y=q.uniform(-.335,.335),1.004+.60*q.random()**1.15;d=noise.noise(Vector((x*7,y*7,3)))+.35*noise.noise(Vector((x*23,y*23,9)))+.45*math.exp(-((x-.20)**2+(y-1.12)**2)/.022)
        if d<q.uniform(-.30,.40):continue
        a=lo+(hi-lo)*q.random()**1.8
        if free(x,y,a,.86 if q.random()<.12 else 1.06):add(x,y,a,flat*q.uniform(.85,1.15),q.uniform(1,1.18))
print('盖上水珠',len(put_))
me=bpy.data.meshes.new('盖上水珠');me.from_pydata(V,[],F_)
for p in me.polygons:p.use_smooth=len(p.vertices)<5
WM=bpy.data.materials['S16_water'].copy();WM.name='盖上水珠_water';b=next(n for n in WM.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs;b['Transmission Weight'].default_value=1;b['Roughness'].default_value=0;b['IOR'].default_value=1.333
me.materials.append(WM);o=O.new('盖上水珠',me);S.collection.objects.link(o);o.parent=CR
RH=sorted((o for o in bpy.data.collections['ROSES_TILTED'].all_objects if o.name.startswith('ROSE_0') and o.type=='MESH'),key=lambda o:o.name)
for i,x,y,rz in((0,-.20,1.44,.4),(1,.05,1.47,2.2),(5,.262,1.36,1.1)):
    o=put(O.new('落花',RH[i%len(RH)].data));e=Euler((-1.15,.25,rz)).to_matrix();a=np.empty(len(o.data.vertices)*3,'f');o.data.vertices.foreach_get('co',a);b=(a.reshape(-1,3)[::20]@np.array(e).T);p,nn=lid(x,y)
    k=min(float(c@np.array(nn)) for c in b);o.location=p-nn*(k+.002);o.rotation_euler=(-1.15,.25,rz)

COLDW=(.74,.86,1);AMB=(1,.62,.27)
def casket_t(l,e):K.kf(l.data,'energy',[(1,0),(fr(7.6),0),(fr(9),e),(fr(12.2),e),(fr(13.5),e*.15),(N,e*.15)])
def only(l,obs,n):
    """render script"""
    c=bpy.data.collections.get(n) or bpy.data.collections.new(n)
    for o in obs:
        if o.name not in c.objects:c.objects.link(o)
    l.light_linking.receiver_collection=c;return l
FLW=[o for o in bpy.data.collections['ROSES_TILTED'].all_objects if o.type=='MESH']+[O['LID_HEAD_SHELL'],O['LID_FOOT_SHELL']]+[o for o in O if o.name.startswith('落花')]
l=only(hide(K.light('花的冷轮廓','AREA',(.42,2.95,1.70),0,COLDW,.16,look=(-.03,1.33,1.35),parent=R)),FLW,'只照花和盖');l.data.spread=math.radians(40);l.visible_volume_scatter=False;casket_t(l,1.9)
l=hide(K.light('后窗冷光','AREA',(.42,2.95,1.70),0,COLDW,.16,look=(-.03,1.33,1.35),parent=R));l.data.spread=math.radians(40);casket_t(l,1.1)
for y,w_,e in((.98,.10,.010),(1.17,.16,.030),(1.36,.07,.006),(1.52,.20,.026),(1.80,.14,.010)):
    l=K.light('冷流光','AREA',(-.19+.05*math.sin(y*9),y,1.71),0,(.50,.72,1),.055,look=(-.05,y,1.34),parent=R,shape='RECTANGLE',size_y=w_);l.visible_camera=False;casket_t(l,e)
l=K.light('提杆光','AREA',(.30,.72,1.03),0,AMB,.03,look=(.05,1.02,1.01),parent=R,shape='RECTANGLE',size_y=.22);l.visible_camera=False;casket_t(l,.10)
l=K.light('肩线光','AREA',(.52,1.45,1.50),0,AMB,.03,look=(.30,1.35,1.27),parent=R,shape='RECTANGLE',size_y=.8);l.visible_camera=False;casket_t(l,.16)
CUR=[o for o in O if o.name.startswith(('帘_留缝','帘绒')) and o.type=='MESH']
l=only(hide(K.light('帘绒光_左','AREA',(-.42,.20,1.50),0,AMB,.05,look=(-.13,.60,1.25),parent=R)),CUR,'只照帘子');l.data.spread=math.radians(70);casket_t(l,.22)
l=only(hide(K.light('帘绒光_右','AREA',(.52,.20,1.54),0,COLDW,.05,look=(.20,.60,1.28),parent=R)),CUR,'只照帘子');casket_t(l,.34)
WET=[bpy.data.objects['盖上水珠']]+[O[n] for n in('DROPS_HEAD',) if n in O]
for k,(x,y,z,e) in enumerate(((-.20,1.30,1.69,.55),(.16,1.42,1.70,.45),(.30,1.27,1.67,.50),(.40,1.05,1.58,.25))):
    l=only(K.light(f'水珠亮点{k}','AREA',(x,y,z),0,AMB if k!=3 else COLDW,.035,look=(0,1.12,1.30),parent=R),WET,'只照水珠');l.visible_camera=l.visible_volume_scatter=False;casket_t(l,e)
for k,(x,e) in enumerate(((-.24,1.1),(.26,.8))):
    l=K.light(f'水珠透光{k}','AREA',(x,1.78,1.60),0,AMB,.20,look=(0,1.25,1.34),parent=R,shape='RECTANGLE',size_y=.30);l.visible_camera=l.visible_glossy=l.visible_diffuse=l.visible_volume_scatter=False;casket_t(l,e)

bm=bmesh.new();bmesh.ops.create_grid(bm,x_segments=7,y_segments=7,size=1)
for v in bm.verts:
    x,y=v.co.x,v.co.y;w=.75+.25*math.cos(y*1.7)-.22*max(0,-y);v.co=(x*w*math.sqrt(max(0,1-.42*y*y)),y*math.sqrt(max(0,1-.42*x*x))*1.05,.28*x*x+.22*y*y-.12*y)
me=bpy.data.meshes.new('花瓣');bm.to_mesh(me);bm.free()
for p in me.polygons:p.use_smooth=True
m=bpy.data.materials.new('花瓣');m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'].inputs;b['Base Color'].default_value=(.82,.76,.64,1);b['Roughness'].default_value=.55;b['Subsurface Weight'].default_value=.3;me.materials.append(m)
pe=put(O.new('花瓣',me));pe.scale=(.021,)*3;PA=Vector((.10,1.70,1.475));PB=Vector((.055,1.30,lid(.055,1.30)[0].z+.005))
for f in range(1,N+1):
    t=(f-1)/30;u=(t-9.95)/1.0
    if u<0:v=PA+Vector((0,0,.0));e=(1.0,.2,.5)
    elif u<1:
        s=math.sin(u*math.pi*2.2);v=PA.lerp(PB,u);v.z=lerp(PA.z,PB.z,u**1.5)+.012*math.sin(u*math.pi);v.x+=.045*s*(1-u*.8);e=(1.0*(1-u)+.9*math.sin(u*6)*(1-u),.2-.9*s*(1-u),.5+2.2*u)
    else:
        q=sob(t);v=PB+Vector((rnd.uniform(-1,1)*.0006*q,-.004*(1-math.exp(-(t-10.95)*3)),0));e=(.02+.05*math.exp(-(t-10.95)*5)*math.sin((t-10.95)*20)+rnd.uniform(-.05,.05)*q,.03,2.7)
    if f>1 and u<-.05:continue
    pe.location=v;pe.rotation_euler=e;key(pe,'location',f);key(pe,'rotation_euler',f)

for f in range(int(fr(10.8)),N+1):
    t=(f-1)/30;q=sob(t);R.location=(.0022*q*nz(t,1,7),.0025*q*nz(t,2,6),-.0035*q);R.rotation_euler=(.0016*q,.0026*q*nz(t,3,5),0);key(R,'location',f);key(R,'rotation_euler',f)
def rattle(n,axis,amp,sp,path='rotation_euler',idle=.10,every=1):
    o=O.get(n)
    if not o:return
    b=getattr(o,path).copy()
    for f in range(1,N+1,every):
        t=(f-1)/30;v=b.copy();v[axis]+=amp*(idle*nz(t,axis+5,.6)+sob(t)*nz(t,axis+6,sp));setattr(o,path,v);key(o,path,f)
rattle('圣卡_转',2,1.4,3.2,idle=.35);rattle('圣卡_摆',1,.40,2.6,idle=.2);rattle('方向盘_转',2,.05,5,idle=0);rattle('后视镜_转',0,.02,9,idle=0)
rattle('ROSES_TILTED_ROOT',0,.035,7,idle=.02);rattle('车钥匙',2,.12,8,idle=0)
for n in('硬币25分','硬币1分','硬币10分','硬币25分b'):rattle(n,2,.004,14,'location',idle=0)
for n,sg in(('帘_留缝_左',1),('帘_留缝_右',-1)):
    for suf in('','_环'):
        o=O[n+suf];x0=o.location.x
        for f in range(1,N+1,2):t=(f-1)/30;o.location.x=x0+sg*.075+sg*(.004*nz(t,3+sg,.7)+.012*sob(t)*nz(t,7+sg,4));key(o,'location',f)

for n,sg in(('帘_留缝_左',1),('帘_留缝_右',-1)):
    c=O[n];q=np.random.default_rng(5+sg);E_=[c.matrix_world@v.co for v in c.data.vertices];E_=[v for v in E_ if abs(v.x)<.118 and .95<v.z<1.62];V=[];F_=[]
    for i in range(2600):
        p=E_[q.integers(len(E_))]+Vector((0,q.uniform(-.002,.002),q.uniform(-.006,.006)));d=Vector((-sg*q.uniform(.3,1),q.uniform(-.9,.9),q.uniform(-.7,.5))).normalized();L=q.uniform(.0010,.0042);w=d.cross(Vector((q.normal(),q.normal(),q.normal()))).normalized()*.00007;m_=p+d*L*.55+Vector((0,0,-L*.12));e=p+d*L+Vector((0,0,-L*.35));k=len(V);V+=[p-w,p+w,m_-w*.8,m_+w*.8,e];F_+=[(k,k+1,k+3,k+2),(k+2,k+3,k+4)]
    me=bpy.data.meshes.new('帘绒');me.from_pydata(V,[],F_);m=bpy.data.materials.get('帘绒') or bpy.data.materials.new('帘绒');m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'].inputs;b['Base Color'].default_value=(.05,.045,.05,1);b['Roughness'].default_value=.6;me.materials.append(m)
    o=O.new('帘绒',me);S.collection.objects.link(o);o.parent=c;o.matrix_parent_inverse=c.matrix_world.inverted();bpy.data.collections['只照帘子'].objects.link(o)
    for z,tl in(((1.452,.35),(1.285,-.2)) if sg>0 else ((1.405,-.3),)):
        p=min(E_,key=lambda v:abs(v.z-z)+abs(v.x)*2);vs=[];fs=[]
        for i in range(36):
            for j in range(10):a_,b_=i*math.pi/18,j*math.pi/5;rr_=.0085+.0012*math.cos(b_);vs.append((rr_*math.cos(a_),.0012*math.sin(b_),rr_*math.sin(a_)-.0085));fs.append((i*10+j,i*10+(j+1)%10,(i+1)%36*10+(j+1)%10,(i+1)%36*10+j))
        me=bpy.data.meshes.new('帘环');me.from_pydata(vs,[],fs);me.polygons.foreach_set('use_smooth',[True]*len(fs));me.materials.append(bpy.data.materials['S16_gold']);g_=O.new('帘环',me);S.collection.objects.link(g_);g_.parent=c;g_.matrix_parent_inverse=c.matrix_world.inverted();g_.location=p+Vector((-sg*.002,-.004,.001));g_.rotation_euler=(.12,tl,.5*sg);bpy.data.collections['只照帘子'].objects.link(g_)

def flat(n,at,w,h,mat):
    me=bpy.data.meshes.new(n);me.from_pydata([(0,-w/2,-h/2),(0,w/2,-h/2),(0,w/2,h/2),(0,-w/2,h/2)],[],[(0,1,2,3)]);me.materials.append(mat);o=put(O.new(n,me),False);o.location=at;o.visible_shadow=False;o.visible_diffuse=False
    o.hide_render=False;key(o,'hide_render',1);o.hide_render=True;key(o,'hide_render',int(fr(15.2)));return o
dm=bpy.data.materials.new('对街暗墙');dm.use_nodes=True;dm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.030,.022,.018,1);dm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.9
flat('对街',(11.5,-3,5),60,14,dm)
sn_=bpy.data.materials.new('对街雪');sn_.use_nodes=True;sn_.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.10,.075,.055,1);flat('对街雪',(11.3,-3,-.2),60,1.6,sn_)
for i,(y,z,sz,c,e) in enumerate(((-1.9,2.9,.10,(1,.45,.12),26),(-4.3,2.75,.10,(1,.45,.12),20),(2.2,1.15,.05,(1,.05,.03),14),(2.65,1.13,.05,(1,.05,.03),14),(-.2,1.7,.16,(1,.62,.28),4),(-.75,1.62,.10,(1,.70,.40),3),(-5.8,1.9,.12,(.35,.60,1),5),(-3.0,1.35,.07,(1,.75,.45),6),(1.1,3.4,.12,(1,.5,.2),3))):flat(f'光斑{i}',(10.9,y,z),sz,sz*(1.5 if i in(4,5) else 1),emat(f'光斑{i}',c,e)[0])

class NT:
    def __init__(s,name):
        s.m=bpy.data.materials.new(name);s.m.use_nodes=True;s.t=s.m.node_tree;s.t.nodes.clear()
    def n(s,typ,inp={},**a):
        x=s.t.nodes.new('ShaderNode'+typ)
        for k,v in a.items():setattr(x,k,v)
        for k,v in inp.items():
            if isinstance(v,bpy.types.NodeSocket):s.t.links.new(v,x.inputs[k])
            else:x.inputs[k].default_value=v
        return x
    def ma(s,op,a,b=0.,c=None,clamp=False):
        i={0:a,1:b}
        if c is not None:i[2]=c
        return s.n('Math',i,operation=op,use_clamp=clamp).outputs[0]
    def val(s,pts):
        x=s.n('Value');v=x.outputs[0]
        for f,k in pts:v.default_value=k;v.keyframe_insert('default_value',frame=f)
        return v

_v={o.name:o.hide_render for o in O};BP=K.body(tail=.6,salt=.8,wet=1,head=0);SWB=int(fr(15.3))
def flip(o,a,b):
    o.hide_viewport=False;o.hide_render=a;key(o,'hide_render',1);o.hide_render=b;key(o,'hide_render',SWB)
OLD=[o for o in O if o.name in _v and o.hide_render and not _v[o.name] and o.type=='MESH' and not o.name.startswith('WINDSHIELD') and not o.name.startswith('WIPER_')]
for c in bpy.data.collections:
    if c.name in('灵车外壳','灵车外壳.001','外后视镜镜面'):c.hide_render=c.hide_viewport=False
for o in OLD:flip(o,False,True)
for k,o in BP.items():
    if o.type!='MESH':continue
    if o.hide_render or k in('GLASS_WS','SEAL_WS') or k.startswith(('WIPER_','CURTAIN_')):o.hide_render=o.hide_viewport=True
    else:flip(o,True,False)
print('换车壳',len(OLD),len(BP))

_c,_e=K.kit('glass',parent=R)
if _c:
    G=_c['api'].as_module();G.mount()
    for n in('WINDSHIELD','WINDSHIELD_FRIT','WINDSHIELD_COWL','WIPER_L','WIPER_R'):
        if n in O:O[n].hide_render=O[n].hide_viewport=True
    bm_f=lambda t:round(fr(t))
    ST=(.42,.62,.70,.74,.78,.78,.76,.74,.66,.58,.50,.42,.34)
    side=((-.30,.21),(-.24,.24),(-.35,.19),(-.20,.22),(-.31,.26),(-.26,.18),(-.37,.24),(-.18,.27),(-.30,.22),(-.25,.25),(-.33,.20),(-.22,.23),(-.29,.22))
    G.fog('GL_FOG_SIDE',[(bm_f(b),y,z,k,.13+.010*i) for i,(b,(y,z),k) in enumerate(zip(BR,side,ST))],base=[(1,0),(fr(11.2),0),(fr(13.5),.22),(fr(15),.40),(N,.40)],dry=.16,seed=11)
    ax_0,ay_0=G.aim()
    G.fog('GL_FOG',[(bm_f(b),ax_0+dx,ay_0+dy,k*.8,.17+.012*i) for i,(b,(dx,dy),k) in enumerate(zip(BR,((0,0),(-.06,.03),(.05,-.04),(-.12,.02),(.02,.06),(-.18,-.03),(-.05,.05),(-.25,.04),(-.10,-.05),(-.33,.0),(-.20,.05),(-.40,.02),(-.28,-.02)),ST))],base=[(1,0),(fr(11.5),.05),(fr(15.4),.62),(fr(17.4),.56),(fr(20),.36),(N,.36)],dry=.12,seed=6)
    G.snow([(1,1)],wind=(.05,0,-1.2));G.wipe(round(fr(17.2)),N,60,0.);G.slush([(1,.45),(fr(24),.9)])
l=K.light('雾后白','AREA',(.02,-.18,1.27),0,(1,.98,.94),.10,look=(.02,-1.4,1.5),parent=R);l.data.shape='DISK';l.visible_camera=l.visible_glossy=False;K.kf(l.data,'energy',[(1,0),(fr(15.0),0),(fr(16.5),.030),(N,.030)])

sm=NT('雪片');sm.n('OutputMaterial',{0:sm.n('AddShader',{0:sm.n('BsdfDiffuse',{'Color':(.9,.92,.95,1)}).outputs[0],1:sm.n('Emission',{'Color':(1,.72,.45,1),'Strength':.07}).outputs[0]}).outputs[0]});SM=sm.m
NB=NT('近雪');g=NB.n('TexCoord');q_=NB.n('VectorMath',{0:g.outputs['Object']},operation='LENGTH').outputs['Value'];al=NB.ma('MULTIPLY',NB.ma('SUBTRACT',1.,q_),3.2,clamp=True);al=NB.ma('MULTIPLY',al,NB.ma('ADD',.72,NB.ma('MULTIPLY',NB.ma('POWER',q_,5.),.6)))
NB.n('OutputMaterial',{0:NB.n('MixShader',{0:NB.ma('MULTIPLY',al,NB.ma('ADD',.10,NB.ma('MULTIPLY',NB.n('ObjectInfo').outputs['Random'],.22))),1:NB.n('BsdfTransparent').outputs[0],2:NB.n('Emission',{'Color':(1,.74,.50,1),'Strength':.16}).outputs[0]}).outputs[0]});NEAR=NB.m
def flakes(name,pts,rs):
    n=len(pts);base=np.array([(1,0,0),(-.5,.87,.1),(-.5,-.87,-.1),(.1,0,.55),(-.1,.1,-.55)],float);fc=np.array([(0,1,3),(1,2,3),(2,0,3),(1,0,4),(2,1,4),(0,2,4)])
    g=np.random.default_rng(8);A=g.uniform(0,6.28,(n,3));V=[]
    for p,r,a in zip(pts,rs,A):V.append((np.array(Euler(a).to_matrix())@base.T).T*r+p)
    V=np.concatenate(V);F=(fc[None]+np.arange(n)[:,None,None]*5).reshape(-1,3);me=bpy.data.meshes.new(name);me.from_pydata(V.tolist(),[],F.tolist());me.materials.append(SM);return me
gr=np.random.default_rng(806)
for k,(vz,sx) in enumerate(((.95,.10),(1.2,.16),(.8,-.06))):
    H=15+vz*24;P=gr.uniform((-6,-7,0),(8,9,H),(11000,3));over=(abs(P[:,0])<1.35)&(P[:,1]>-2.6)&(P[:,1]<4.1)
    P=P[(~over)|(P[:,2]>2.3+vz*24)];P=P[(np.hypot(P[:,0],P[:,1]+2.5)>.45)|(P[:,2]>3+vz*24)]
    o=put(O.new(f'雪_{k}',flakes(f'雪_{k}',P,gr.uniform(.0022,.0056,len(P)))),False);o.visible_shadow=False
    for f in range(1,N+1,10):t=(f-1)/30;o.location=(sx*math.sin(t*.5+k),.08*math.sin(t*.37+k*2),.3-vz*t);key(o,'location',f)
    K.fix(o)
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();be=BP['HOOD'].evaluated_get(dg);Bi=be.matrix_world.inverted()
for i in range(34):
    me=bpy.data.meshes.new('近雪');me.from_pydata([(math.cos(k*math.pi/24),math.sin(k*math.pi/24),0) for k in range(48)],[],[tuple(range(48))]);me.materials.append(NEAR);o=put(O.new(f'近雪_{i}',me),False);o.visible_shadow=o.visible_diffuse=o.visible_glossy=False
    t0=rnd.uniform(20.6,24.6);d=rnd.uniform(.55,2.2);sx=rnd.uniform(-.17,.17)*d;sz=rnd.uniform(-.08,.08)*d;e=math.radians(42);v=rnd.uniform(.55,.95);c0=Vector((.02+sx+.30*d*math.cos(e),-2.68+d*math.cos(e)*.95-sz*math.sin(e),1.785+d*math.sin(e)+sz*math.cos(e)))
    o.scale=(d*rnd.uniform(.004,.011)*(1 if i%5 else 1.6),)*3;o.rotation_euler=(c0-Vector((.02,-2.68,1.785))).to_track_quat('Z','Y').to_euler()
    for m in range(7):t=t0-1.2+m*.4;o.location=c0+Vector((.04*math.sin(t*2.1+i),.03*math.sin(t*1.7+i*2),-v*(t-t0)));key(o,'location',fr(t))
    K.fix(o)
fm=[flakes(f'落雪{i}',np.zeros((1,3)),[r]) for i,r in enumerate((.0030,.0042,.0055))]
n=0
for i in range(420):
    x=rnd.uniform(-.9,.9);y=rnd.uniform(-2.25,-1.22);t1=rnd.uniform(12.5,23)
    if y<-1.75 and abs(x)<.28:continue
    r,p,nn,_=be.ray_cast(Bi@Vector((x,y,2.6)),(Bi.to_3x3()@Vector((0,0,-1))).normalized())
    if not r:continue
    p=be.matrix_world@p;o=put(O.new(f'落雪_{i}',rnd.choice(fm)));v=rnd.uniform(.7,1.0);T1=fr(t1);dt=1.9/v*30;a=Vector((rnd.uniform(-.25,.25),rnd.uniform(-.2,.2),1.9))
    for m in range(6):u=m/5;o.location=p+a*(1-u)+Vector((.03*math.sin(u*7+i),0,.002));key(o,'location',T1-dt*(1-u))
    K.fix(o);glass=y>-1.05
    o.scale=(1,1,1);key(o,'scale',T1+(20 if glass else 60));o.scale=(.05,)*3;key(o,'scale',T1+(75 if glass else 400));n+=1

pm=BP['HOOD'].data.materials[0];nt=pm.node_tree
class N2(NT):
    def __init__(s,t):s.t=t
Q=N2(nt);out=next(x for x in nt.nodes if x.bl_idname=='ShaderNodeOutputMaterial');src=out.inputs[0].links[0].from_socket
g=Q.n('NewGeometry');xyz=Q.n('SeparateXYZ',{0:g.outputs['Position']}).outputs;nzz=Q.n('SeparateXYZ',{0:g.outputs['Normal']}).outputs[2]
n1=Q.n('TexNoise',{'Vector':g.outputs['Position'],'Scale':5.,'Detail':6.}).outputs[0];n2=Q.n('TexNoise',{'Vector':g.outputs['Position'],'Scale':130.,'Detail':2.}).outputs[0]
q=Q.ma('ADD',Q.ma('MULTIPLY',n1,.6),Q.ma('MULTIPLY',n2,.55));lv=Q.val([(1,.30),(fr(12),.38),(fr(24),.62)])
fa=Q.ma('MULTIPLY',Q.ma('SUBTRACT',Q.ma('ADD',q,lv),.98),5.,clamp=True);fa=Q.ma('MULTIPLY',fa,Q.ma('MULTIPLY',Q.ma('SUBTRACT',nzz,.8),8.,clamp=True));fa=Q.ma('MULTIPLY',fa,Q.ma('LESS_THAN',xyz[1],-1.0))
bp=Q.n('Bump',{'Height':q,'Strength':.6,'Distance':.02});wh=Q.n('BsdfDiffuse',{'Color':(.80,.83,.87,1),'Normal':bp.outputs[0]}).outputs[0]
nt.links.new(Q.n('MixShader',{0:fa,1:src,2:wh}).outputs[0],out.inputs[0])

hide(sh:=K.light('橱窗暖','AREA',(3.0,.6,3.6),0,SOD,.25,look=(0,-1.2,1.2)));K.kf(sh.data,'energy',[(fr(13.5),0),(fr(15.5),3.),(N,3.)])
hide(sk:=K.light('雪天','AREA',(-1.0,-2.6,4.2),0,(.62,.72,1),3.,look=(0,-1.2,1.2)));K.kf(sk.data,'energy',[(fr(13.5),0),(fr(15.5),.25),(N,.25)])

def tower():
    X0,Y0=12.,74.;FH=3.35;V=[];F=[];Mi=[]
    def box(a,b,m):
        n=len(V);V.extend([(x,y,z) for x in(a[0],b[0]) for y in(a[1],b[1]) for z in(a[2],b[2])]);F.extend([tuple(n+i for i in q) for q in((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3))]);Mi.extend([m]*6)
    def face(x0,y0,w,z0,nf,ax,cols):
        """render script"""
        p=lambda u,d,z:(x0+u,y0-d,z) if ax==0 else (x0-d,y0+u,z);cw=w/cols
        def bx(u0,u1,d,z1,z2,m):
            a,b=p(u0,-.3,z1),p(u1,d,z2);box([min(i,j) for i,j in zip(a,b)],[max(i,j) for i,j in zip(a,b)],m)
        for c in range(cols+1):q=(.95,.95,1.35,.95,.95,1.2)[c%6];bx(max(0,c*cw-q),min(w,c*cw+q),.38 if q<.8 else .6,z0,z0+nf*FH+.6,0)
        for f in range(nf):
            z=z0+f*FH;bx(0,w,.30,z,z+1.0,0);bx(0,w,.30,z+2.60,z+FH,0)
            for c in range(cols):
                u=c*cw+.95;q=cw-1.9;bx(u-.1,u+q+.1,.44,z+.90,z+1.02,0)
                gold=(ax==0 and (c,z0,f)==GW)
                if gold:
                    u0,u1=u-.42,u+q+.42;bx(u0,u1,.64,z+.75,z+2.85,2);bx(u0-.14,u0,.74,z+.62,z+3.0,0);bx(u1,u1+.14,.74,z+.62,z+3.0,0);bx(u0,u1,.74,z+2.85,z+3.0,0);bx(u0-.2,u1+.2,.72,z+.60,z+.75,0);bx((u0+u1)/2-.03,(u0+u1)/2+.03,.67,z+.75,z+2.85,5);bx(u0,u1,.67,z+2.22,z+2.27,5);out.append(p((u0+u1)/2,.64,z+1.8));continue
                g=2 if gold else (6 if rnd.random()<.030 else 1);bx(u,u+q,-.20,z+1.0,z+2.60,g)
                None if gold else bx(u+q*.5-.04,u+q*.5+.04,-.12,z+1.0,z+2.60,5)
                bx(u,u+q,-.12,z+2.05,z+2.11,5)
                if gold:out.append(p(u+q/2,-.2,z+1.8))
    def sn(a,b,y,z):
        x=a+rnd.uniform(0,2)
        while x<b:
            w_=rnd.uniform(.5,3.2);k=0
            while k<w_ and x+k<b:d=rnd.uniform(.25,.6);box((x+k,y+rnd.uniform(0,.12),z),(min(b,x+k+d),y+2,z+rnd.uniform(.04,.26)*math.sin(math.pi*min(1,(k+d*.5)/w_))**.5),3);k+=d
            x+=w_+rnd.uniform(.4,4.5)
    out=[];z1=21*FH;GW=(3,z1,4)
    box((X0,Y0,0),(X0+30,Y0+26,z1),0);face(X0,Y0,30,0,21,0,9);face(X0,Y0,26,0,21,1,8)
    box((X0-.6,Y0-.6,z1-.5),(X0+30.6,Y0+26.6,z1+.7),0);sn(X0-.5,X0+30.5,Y0-.5,z1+.7)
    box((X0+4,Y0+4,z1),(X0+26,Y0+22,z1+7*FH),0);face(X0+4,Y0+4,22,z1,7,0,7);face(X0+4,Y0+4,18,z1,7,1,6)
    zt=z1+7*FH;box((X0+3.4,Y0+3.4,zt),(X0+26.6,Y0+22.6,zt+1.1),0);sn(X0+3.5,X0+26.5,Y0+3.5,zt+1.1);box((X0+9,Y0+8,zt),(X0+21,Y0+18,zt+7),0);box((X0+11,Y0+10,zt+7),(X0+19,Y0+16,zt+11),0)
    me=bpy.data.meshes.new('酒店');me.from_pydata(V,[],F)
    def fade(M,sh):
        """render script"""
        g=M.n('NewGeometry');z=M.n('SeparateXYZ',{0:g.outputs['Position']}).outputs[2];k=M.n('MapRange',{0:z,1:16.,2:46.},interpolation_type='SMOOTHSTEP').outputs[0]
        hz=M.n('Emission',{'Color':(.030,.022,.018,1),'Strength':.30}).outputs[0];s2=M.n('MixShader',{0:.50,1:sh,2:hz}).outputs[0]
        M.n('OutputMaterial',{0:M.n('MixShader',{0:k,1:M.n('BsdfTransparent').outputs[0],2:s2}).outputs[0]});return M.m
    def pb(n,col,rough,nscale=None):
        M=NT(n);b=M.n('BsdfPrincipled',{'Base Color':(*col,1),'Roughness':rough})
        if nscale:
            t=M.n('TexNoise',{'Vector':M.n('NewGeometry').outputs['Position'],'Scale':nscale,'Detail':6.}).outputs[0];x=M.n('MixRGB',{0:t,1:(*[c*.45 for c in col],1),2:(*[c*1.5 for c in col],1)});M.t.links.new(x.outputs[0],b.inputs['Base Color'])
        return fade(M,b.outputs[0])
    GW_X=(out[0][0],0,out[0][2]);G=NT('金窗');g=G.n('NewGeometry');sp=G.n('SeparateXYZ',{0:g.outputs['Position']}).outputs
    ux=G.ma('SUBTRACT',sp[0],GW_X[0]);uz=G.ma('SUBTRACT',sp[2],GW_X[2]);ax_=G.ma('ABSOLUTE',G.ma('ADD',ux,G.ma('MULTIPLY',uz,.05)))
    cur=G.ma('MULTIPLY',G.ma('SUBTRACT',ax_,.17),16.,clamp=True)
    fo=G.ma('ADD',.66,G.ma('MULTIPLY',G.ma('SINE',G.ma('ADD',G.ma('MULTIPLY',ux,47.),G.ma('MULTIPLY',G.ma('SINE',G.ma('MULTIPLY',ux,19.)),1.6))),.34))
    dd=G.ma('ADD',G.ma('POWER',G.ma('ADD',ux,.25),2.),G.ma('POWER',G.ma('ADD',uz,-.05),2.));lamp=G.ma('EXPONENT',G.ma('MULTIPLY',dd,-2.4))
    a_=G.ma('MULTIPLY',fo,G.ma('ADD',.75,G.ma('MULTIPLY',lamp,2.6)));b_=G.ma('ADD',3.0,G.ma('MULTIPLY',lamp,8.))
    st=G.ma('ADD',G.ma('MULTIPLY',cur,a_),G.ma('MULTIPLY',G.ma('SUBTRACT',1.,cur),b_));col=G.n('MixRGB',{0:cur,1:(1,.68,.30,1),2:(1,.47,.12,1)}).outputs[0]
    G.n('OutputMaterial',{0:G.n('Emission',{'Color':col,'Strength':st}).outputs[0]})
    D_=NT('暗着的窗');g=D_.n('NewGeometry');wn=D_.n('TexWhiteNoise',{'Vector':D_.n('VectorMath',{0:D_.n('VectorMath',{0:g.outputs['Position'],1:(.33,.33,.30)},operation='MULTIPLY').outputs[0]},operation='FLOOR').outputs[0]}).outputs
    D_.n('OutputMaterial',{0:D_.n('Emission',{'Color':D_.n('MixRGB',{0:wn[0],1:(1,.50,.18,1),2:(.8,.6,.45,1)}).outputs[0],'Strength':.020}).outputs[0]})
    for m in(pb('酒店墙',(.020,.017,.015),.9,.35),pb('酒店黑窗',(.010,.012,.016),.12),G.m,pb('酒店雪',(.16,.165,.18),.9),pb('酒店窗帘',(.050,.045,.040),.6),pb('酒店窗框',(.02,.018,.016),.6),D_.m):me.materials.append(m)
    me.polygons.foreach_set('material_index',Mi);o=put(O.new('酒店',me),False);o.hide_render=True;key(o,'hide_render',1);o.hide_render=False;key(o,'hide_render',int(fr(16)));return Vector(out[0])
GOLD=tower()

H=NT('窗晕');g=H.n('TexCoord');r=H.ma('SUBTRACT',1.,H.n('VectorMath',{0:g.outputs['Object']},operation='LENGTH').outputs['Value'],clamp=True);H.n('OutputMaterial',{0:H.n('AddShader',{0:H.n('BsdfTransparent').outputs[0],1:H.n('Emission',{'Color':(1,.55,.18,1),'Strength':H.ma('MULTIPLY',H.ma('POWER',r,3.),.006)}).outputs[0]}).outputs[0]})
me=bpy.data.meshes.new('窗晕');me.from_pydata([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[],[(0,1,2,3)]);me.materials.append(H.m);ha=put(O.new('窗晕',me),False);ha.scale=(6,6,6);ha.location=GOLD+Vector((0,-1.4,0));ha.rotation_euler=(math.pi/2,0,0);ha.visible_shadow=ha.visible_diffuse=ha.visible_glossy=False
hide(K.light('窗台光','AREA',GOLD+Vector((0,-1.3,.1)),70,(1,.55,.18),1.6,look=GOLD+Vector((0,3,-.6))))
hide(tl:=K.light('楼脚街光','AREA',(0,45,12),500,(1,.46,.13),20,look=(26,76,55)));hide(tk:=K.light('楼侧冷光','AREA',(-30,40,110),70,(.55,.68,1),30,look=(24,76,70)))

E=(.0,-2.55,1.75);dg_=GOLD-Vector(E);AZ=math.degrees(math.atan2(dg_.x,dg_.y));EL=math.degrees(math.asin(dg_.z/dg_.length))
def aim(p,az,el,d=2.2):a,e=math.radians(az),math.radians(el);return tuple(Vector(p)+d*Vector((math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e))))
pos=[(0,(-.005,.345,1.13)),(1.4,(-.010,.34,1.12)),(3.4,(.010,.34,1.12)),(5.0,(-.05,.30,1.17)),(6.2,(-.19,.16,1.27)),(7.0,(-.26,.02,1.33)),(7.8,(-.275,-.15,1.355)),(8.6,(-.215,-.27,1.36)),(9.4,(-.178,-.32,1.365)),(10.5,(-.150,-.26,1.39)),(11.1,(-.152,-.235,1.395)),(11.9,(-.185,-.11,1.40)),(12.8,(-.225,-.03,1.395)),(13.7,(-.20,-.09,1.37)),(14.4,(-.215,-.32,1.355)),(14.95,(-.19,-.58,1.36)),(15.45,(-.16,-.90,1.47)),(16.2,(-.10,-1.55,1.69)),(17.2,(-.06,-2.10,1.83)),(19.8,(-.01,-2.42,1.84)),(22,(.0,-2.60,1.80)),(24,(.03,-2.76,1.77))]
P2=lambda t:K.spline([(a,Vector(b)) for a,b in pos],t)

def azel(p,q):d=Vector(q)-Vector(p);return math.degrees(math.atan2(d.x,d.y)),math.degrees(math.asin(d.z/d.length))
def at(t,q,wrap=False):a,e=azel(P2(t),q);return (t,a+360 if wrap and a<0 else a,e)
PH_=(-.040,-.030,.728)
AE=[at(0,PH_,1),at(1.4,PH_,1),at(3.4,(-.038,-.030,.735),1),at(5.0,(-.036,-.030,.745),1),at(6.2,(-.025,-.030,.80),1),(7.0,92,-31),(7.8,56,-15),(8.6,24,-12),at(9.4,(.075,1.0,1.075)),at(10.5,(.082,1.0,1.075)),at(11.1,(.095,1.0,1.09)),(11.9,42,-5),(12.8,86,-2),(13.7,101,-.5),(14.4,78,-3),(14.95,44,-3),at(15.45,(.12,.05,1.32)),at(16.2,(.03,-.42,1.33)),at(17.2,(.0,-.74,1.33)),at(19.7,(.0,-.78,1.35)),(20.6,1,1),(21.5,6,18),(22.5,AZ*.86,EL-9),(23.3,AZ-.7,EL-2.0),(24,AZ-.5,EL-1.2)]
look=[]
for i in range(0,241):
    t=i/10;a=K.spline([(x[0],Vector((x[1],x[2],0))) for x in AE],t);look.append((t,aim(P2(t),a.x,a.y,1.)))
lens=[(0,86),(1.4,88),(3.4,84),(5.0,68),(6.2,50),(7.0,40),(7.8,36),(8.6,33),(9.4,31.5),(10.5,32),(11.9,38),(12.8,46),(13.7,60),(14.4,38),(15.45,32),(17.2,54),(20,54),(21.3,46),(22.5,64),(24,100)]
foc=[(0,(-.047,-.035,.735)),(6.4,(-.047,-.03,.74)),(7.6,(.35,.2,1.0)),(8.3,(.02,.45,1.2)),(9.1,(0,1.10,1.25)),(9.55,(0,1.01,1.0)),(10.1,(.05,1.06,1.2)),(11.0,(.05,1.10,1.25)),(12.2,(.75,-.1,1.37)),(13.8,(.75,-.3,1.36)),(15,(.3,.2,1.3)),(16.2,(0,-.65,1.4)),(20.2,(0,-.65,1.4)),(21.3,(2,8,8)),(24,(6,20,22))]
cam=K.camera(N,pos,look,lens,foc,fstop=[(0,11),(5,9),(7,5),(8.6,6),(9.5,11),(11.1,11),(12,6),(12.5,6.3),(13.8,6.3),(15,3.5),(17,5),(20,4.5),(21.5,4),(24,5)],shake=.0028,rot=.18,seed=6)

K.T.speak('Wilson','喂？',en='Hello?',start=fr(1.4),dur=30)
K.T.speak('小雨','你好呀。我男朋友的手机在你那里。',en="Hi. You have my boyfriend's phone.",start=fr(3.6),dur=99)
K.T.speak('小雨','还有，别人的爸爸好像也在你那里。',en="And I think you also have somebody's dad.",start=fr(7.4),dur=102)
import look as LK_
LK_.wear(1.0,skip=('GL_','bronze','petal','rose','ROSE','gyp','green','黑绒','velvet','水珠','酒店','手机','滑','花瓣','雨刷','起雾','N_圣卡','N_仪表盘','N_中控屏','H_paint','H_glass','H_chrome','H_rubber'))
LK_.haze(.005,box=((-.56,-.60,.75),(.56,3.0,1.58)))
S.frame_set(1)
K.T.finish(K.S.camera)
