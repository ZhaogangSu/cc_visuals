"""render script"""
import bpy,sys,math,random,os,bmesh
import numpy as np
from mathutils import Vector as V,Matrix,Euler,noise as MN
from mathutils.bvhtree import BVHTree as BT
A,OUT=sys.argv[sys.argv.index('--')+1:][:2];pi=math.pi;T0=.763
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
for c in (bpy.data.meshes,bpy.data.materials,bpy.data.lights,bpy.data.cameras):
    for x in list(c): c.remove(x)
S=bpy.context.scene;C=S.collection;rnd=random.Random(27)
def link(n,d,m=None):
    o=bpy.data.objects.new(n,d);C.objects.link(o)
    if m: d.materials.append(m)
    return o
def mesh(n,v,f,m=None,smooth=True):
    me=bpy.data.meshes.new(n);me.from_pydata([tuple(x) for x in v],[],f);me.update()
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    return link(n,me,m)
def img(p,data=False,name=None):
    i=bpy.data.images.load(p);i.name=name or os.path.basename(p)
    if data: i.colorspace_settings.name='Non-Color'
    return i
def mat(n,rgb=(.5,.5,.5),rough=.5,metal=0,**k):
    m=bpy.data.materials.new(n);m.use_nodes=True;P=m.node_tree.nodes['Principled BSDF'].inputs;P['Base Color'].default_value=(*rgb,1);P['Roughness'].default_value=rough;P['Metallic'].default_value=metal
    for a,b in k.items(): P[a.replace('_',' ')].default_value=b
    return m
class NT:
    def __init__(s,m): s.t=m.node_tree;s.N=s.t.nodes;s.p=s.N['Principled BSDF']
    def n(s,t,**k):
        x=s.N.new('ShaderNode'+t);props=('operation','data_type','blend_type','interpolation_type','projection','image','extension')
        for a,b in k.items():
            if a in props: setattr(x,a,b)
        for a,b in k.items():
            if a in props: continue
            i=x.inputs[int(a[1:]) if a[0]=='_' else a.replace('_',' ')]
            if isinstance(b,bpy.types.NodeSocket): s.t.links.new(b,i)
            else: i.default_value=b
        return x
    def l(s,a,b): s.t.links.new(a,b)
    def m(s,op,a,b=0): return s.n('Math',operation=op,_0=a,_1=b).outputs[0]
    def mix(s,f,a,b,bt='MIX'):
        x=s.n('Mix',data_type='RGBA',blend_type=bt,_0=f)
        for i,v in((6,a),(7,b)):
            if isinstance(v,bpy.types.NodeSocket): s.l(v,x.inputs[i])
            else: x.inputs[i].default_value=(*v,1)
        return x.outputs[2]
    def ramp(s,x,a,b,c=0,d=1): return s.n('MapRange',interpolation_type='SMOOTHSTEP',_0=x,_1=a,_2=b,_3=c,_4=d).outputs[0]
def bring(i,f=None,only=None):
    p=f'{A}/{i}/{f or i}.blend'
    with bpy.data.libraries.load(p,link=False) as (a,b): b.objects=[n for n in a.objects if not only or n in only]
    r=[]
    for o in b.objects:
        if o and o.type=='MESH': C.objects.link(o);r.append(o)
        elif o: bpy.data.objects.remove(o)
    bpy.context.view_layer.update();return r
def small(tag,rep):
    for m in bpy.data.materials:
        if not m.node_tree: continue
        for n in m.node_tree.nodes:
            if n.type=='TEX_IMAGE' and n.image and tag in n.image.filepath and any(q in n.image.filepath for q in rep):
                n.image=img(f'{A}/{tag}/textures/'+os.path.basename(n.image.filepath.replace('\\','/')).replace('_4k','_2k'),1)
def ap(o,M):
    o.parent=None;W=M@o.matrix_world;o.data=o.data.copy() if o.data.users>1 else o.data;o.data.transform(W);o.matrix_world=Matrix()

tb=bring('round_wooden_table_01');R=.53;TC=V((-.05,-.38));k=R/.70
top=max((o.matrix_world@v.co).z for o in tb for v in o.data.vertices)
for o in tb: ap(o,Matrix.Translation((TC.x,TC.y,T0-top*k-.0004))@Matrix.Scale(k,4));o.name='桌_'+o.name
wm=mat('DS_老木桌面',rough=.4,Coat_Weight=.25,Coat_Roughness=.22);q=NT(wm);tc=q.n('TexCoord').outputs['Object'];mp=q.n('Mapping',Vector=tc,Scale=(1.55,1.55,1.55),Rotation=(0,0,1.35)).outputs[0]
d=q.n('TexImage',image=img(f'{A}/wood_table_worn/textures/wood_table_worn_diff_2k.jpg'),Vector=mp);q.l(q.mix(.45,d.outputs[0],(.30,.17,.10),'MULTIPLY'),q.p.inputs['Base Color'])
r=q.n('TexImage',image=img(f'{A}/x05/wood_table_worn_rough_2k.jpg',1),Vector=mp);q.l(q.m('MULTIPLY',r.outputs[0],.72),q.p.inputs['Roughness']);nm=q.n('NormalMap',Color=q.n('TexImage',image=img(f'{A}/x05/wood_table_worn_nor_gl_2k.jpg',1),Vector=mp).outputs[0],Strength=.9);q.l(nm.outputs[0],q.p.inputs['Normal'])
n=160;mesh('桌面',[(TC.x,TC.y,T0)]+[(TC.x+(R*.985)*math.cos(2*pi*i/n),TC.y+(R*.985)*math.sin(2*pi*i/n),T0) for i in range(n)],[(0,1+i,1+(i+1)%n) for i in range(n)],wm)

lm=mat('DS_旧亚麻',rough=.92,Sheen_Weight=.25);q=NT(lm);uv=q.n('TexCoord').outputs['UV'];mp=q.n('Mapping',Vector=uv,Scale=(3.4,3.4,1)).outputs[0]
d=q.n('TexImage',image=img(f'{A}/x05/linen_diff.jpg'),Vector=mp).outputs[0];g=q.n('HueSaturation',Color=d,Saturation=.0,Value=1.0).outputs[0];col=q.mix(1.0,g,(.86,.79,.66),'MULTIPLY');oc=q.n('TexCoord').outputs['Object'];nz=q.n('TexNoise',Vector=oc,Scale=9.,Detail=7.).outputs[0];col=q.mix(q.ramp(nz,.50,.72,0,.30),col,(.40,.31,.20))
def polar(q,oc,x,y):
    s=q.n('SeparateXYZ',Vector=oc);dx=q.m('SUBTRACT',s.outputs[0],x);dy=q.m('SUBTRACT',s.outputs[1],y);return q.m('SQRT',q.m('ADD',q.m('MULTIPLY',dx,dx),q.m('MULTIPLY',dy,dy)))
def stain(col,x,y,r,w,a,c=(.22,.105,.035)):
    wob=q.m('ADD',polar(q,oc,x,y),q.m('MULTIPLY',q.m('SUBTRACT',q.n('TexNoise',Vector=oc,Scale=38.,Detail=5.).outputs[0],.5),r*.7))
    edge=q.ramp(q.m('ABSOLUTE',q.m('SUBTRACT',wob,r)),0,w,a,0);ins=q.ramp(wob,r*.9,r,a*.28,0);return q.mix(q.m('MAXIMUM',edge,ins),col,c)
col=stain(col,.112,-.118,.019,.0032,.62);col=stain(col,.071,-.145,.007,.002,.55);col=stain(col,.20,.0,.036,.003,.35);q.l(col,q.p.inputs['Base Color'])
q.l(q.n('NormalMap',Color=q.n('TexImage',image=img(f'{A}/x05/linen_nor.jpg',1),Vector=mp).outputs[0],Strength=1.15).outputs[0],q.p.inputs['Normal'])
def flat(x,y): return 1-max(0,min(1,(math.hypot(x,y)-.080)/.05))
RD=[]
for i in range(26): a=rnd.uniform(0,pi);RD.append((rnd.uniform(-.30,.45),rnd.uniform(-.34,.17),math.cos(a),math.sin(a),rnd.uniform(.05,.16),rnd.uniform(.0035,.009),rnd.uniform(.0010,.0042)))
def cz(x,y):
    z=.0016+.0016*(MN.noise(V((x*9,y*9,3)))+.5)+.0011*MN.noise(V((x*26,y*26,8)))
    for cx,cy,c,s,l,w,h in RD:
        u=(x-cx)*c+(y-cy)*s;v=-(x-cx)*s+(y-cy)*c+.018*math.sin(u*17+cx*40);z+=h*math.exp(-(v/w)**2)*math.exp(-(u/l)**4)
    f=flat(x,y);return max(.0004,z*(1-f)+.0012*f)
CA=math.radians(-24);CO=V((.17,-.07));HL=.36
def cloth(u,v):
    p=V(((u*math.cos(CA)-v*math.sin(CA)),(u*math.sin(CA)+v*math.cos(CA))))+CO;c1=max(0,.0022*(1-abs(u)/.006))+max(0,.0020*(1-abs(v+.02)/.006));z=cz(p.x,p.y)+c1*(1-flat(p.x,p.y));e=(p-TC).length-(R-.004)
    if e>0:
        n=(p-TC).normalized();rr=.010;b=min(e/rr,pi/2);x=TC+n*(R-.004+rr*math.sin(b)+max(0,e-rr*pi/2)*(.10+.10*math.sin(math.atan2(n.y,n.x)*26)));z+=-rr*(1-math.cos(b))-max(0,e-rr*pi/2)*.98;return V((x.x,x.y,T0+z))
    return V((p.x,p.y,T0+z))
n=300;vs=[]
for j in range(n):
    for i in range(n): u=(i/(n-1)*2-1)*HL;v=(j/(n-1)*2-1)*HL;vs.append(cloth(u+.003*MN.noise(V((v*14,1,2))),v+.003*MN.noise(V((u*14,5,2)))))
def setuv(o,fn):
    l=o.data.uv_layers.new();idx=np.empty(len(o.data.loops),int);o.data.loops.foreach_get('vertex_index',idx);l.data.foreach_set('uv',np.asarray(fn(idx),dtype='f').T.ravel())
def gf(nx,ny): return [(j*nx+i,j*nx+i+1,j*nx+nx+i+1,j*nx+nx+i) for j in range(ny-1) for i in range(nx-1)]
cl=mesh('台布',vs,gf(n,n),lm);setuv(cl,lambda k:((k%n)/(n-1),(k//n)/(n-1)));m=cl.modifiers.new('厚','SOLIDIFY');m.thickness=.0009;m.offset=1
hem=[]
for s in range(4):
    for i in range(140): t=(i/140*2-1)*HL;u,v=((t,-HL),(HL,t),(-t,HL),(-HL,-t))[s];hem.append(cloth(u,v)+V((0,0,.0012)))
c=bpy.data.curves.new('台布边','CURVE');c.dimensions='3D';c.bevel_depth=.0014;sp=c.splines.new('POLY');sp.points.add(len(hem)-1);sp.use_cyclic_u=True
for p,h in zip(sp.points,hem): p.co=(*h,1)
link('台布边',c,lm)
def ground(x,y):
    a=(V((x,y))-CO);u=a.x*math.cos(CA)+a.y*math.sin(CA);v=-a.x*math.sin(CA)+a.y*math.cos(CA);return T0+(cz(x,y)+.0009 if abs(u)<HL and abs(v)<HL else 0)

PW,PH=.285,.551
nw=mat('DS_新闻纸',rough=.88);q=NT(nw);ti=q.n('TexImage',image=img(f'{A}/news.jpg')).outputs[0];oc=q.n('TexCoord').outputs['Object']
rr_=polar(q,oc,-.118,-.128);an=q.n('TexNoise',Vector=oc,Scale=22.,Detail=4.).outputs[0];col=q.mix(q.m('MULTIPLY',q.ramp(q.m('ABSOLUTE',q.m('SUBTRACT',rr_,.0225)),.0004,.0021,.75,0),q.ramp(an,.36,.56)),ti,(.30,.16,.06));q.l(col,q.p.inputs['Base Color']);q.l(q.n('Bump',Strength=.22,Distance=.0006,Height=q.n('TexNoise',Vector=oc,Scale=420.,Detail=3.).outputs[0]).outputs[0],q.p.inputs['Normal'])
NA=math.radians(7);NO=V((-.055,.045));VS=.62
def sheet(k,dx,dy,rot,lift,v0=0.):
    nx,ny=70,110;vv=[];a=NA+rot
    for j in range(ny):
        for i in range(nx):
            s_=i/(nx-1);t=j/(ny-1);x=(s_-1)*PW+dx;y=-t*PH*VS+dy;p=NO+V((x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a)));e=max(0,(s_-.86)/.14);ty=max(0,1-t/.13)
            w=.0010*math.sin(9*s_+5*t+k)+.0014*MN.noise(V((s_*5,t*7,k)))+.0075*e**2*(ty**1.5)+.0016*e**2+.0020*math.exp(-((t-.47)/.012)**2)
            vv.append((p.x,p.y,ground(p.x,p.y)*.35+(T0+.0016)*.65+lift+w))
    o=mesh(f'报纸{k}',vv,[f[::-1] for f in gf(nx,ny)],nw);setuv(o,lambda q_:((q_%nx)/(nx-1),1-(v0+(q_//nx)/(ny-1)*VS)));o.modifiers.new('厚','SOLIDIFY').thickness=.00012;return o
sheet(0,0,0,0,.0048);sheet(1,.0045,-.003,.010,.0034,.3);sheet(2,-.003,.0035,-.007,.0022,.1);sheet(3,.007,.002,.018,.0010,.2)
def on_news(x,y):
    p=V((x,y))-NO;u=p.x*math.cos(NA)+p.y*math.sin(NA);v=-p.x*math.sin(NA)+p.y*math.cos(NA);return -PW<u<0 and -PH*VS<v<0

ts={o.name:o for o in bring('tea_set_01')};small('tea_set_01',('rough','metal'))
def tea(n): return ts.pop([k for k in ts if k.startswith(n)][0])
def put(o,x,y,rz,s=1,z=None,name=None):
    M=o.matrix_world.copy();lo=min((M@v.co).z for v in o.data.vertices);cx=M.translation.copy();o.parent=None;o.data.transform(Matrix.Translation((-cx.x,-cx.y,-lo))@M);o.matrix_world=Matrix();o.location=(x,y,ground(x,y) if z is None else z);o.rotation_euler=(0,0,rz);o.scale=(s,)*3
    if name: o.name=name
    return o
for k_ in [k_ for k_ in ts if 'lid' in k_]: pass
lidz=min((ts[k_].matrix_world@v.co).z for k_ in ts if k_.startswith('tea_set_01_teapot_01_lid') for v in ts[k_].data.vertices)-min((ts[k_].matrix_world@v.co).z for k_ in ts if k_.startswith('tea_set_01_teapot_01') and 'lid' not in k_ for v in ts[k_].data.vertices)
sau=put(tea('tea_set_01_saucer_circular_03'),0,0,.6,1,T0+.0022,'碟')
cup=put(tea('tea_set_01_cup_small_01'),0,0,0,1,None,'杯')
bv=BT.FromPolygons([v.co for v in cup.data.vertices],[p.vertices for p in cup.data.polygons]);rim=max(v.co.z for v in cup.data.vertices);TL=rim-.0085
def rad_at(z):
    r=[]
    for k in range(48):
        a=2*pi*k/48;h=bv.ray_cast(V((0,0,z)),V((math.cos(a),math.sin(a),0)))
        if h[0]: r.append(h[3])
    return sorted(r)
rr=rad_at(TL);RT=rr[len(rr)//2]
fo=[v.co.xy.length for v in cup.data.vertices if v.co.z<.0012];FR=max(fo);sb=BT.FromPolygons([v.co for v in sau.data.vertices],[p.vertices for p in sau.data.polygons])
hz=[(sb.ray_cast(V((FR*math.cos(a),FR*math.sin(a),.1)),V((0,0,-1)))[0] or V((0,0,.003))).z for a in [2*pi*i/24 for i in range(24)]];h0=max(hz)
print('## 杯口高 %.4f 茶面 %.4f 茶半径 %.4f (%.4f..%.4f) 圈足半径 %.4f 碟心高 %.4f..%.4f'%(rim,TL,RT,rr[0],rr[-1],FR,min(hz),max(hz)),[round(rad_at(z)[24],4) for z in(.02,.035,.05,.058)])
CZ=T0+.0022+h0+.0001;cup.location=(0,0,CZ);cup.rotation_euler=(0,0,math.radians(-128))
S['cup_z']=CZ;S['tea_l']=TL;S['tea_r']=RT;S['foot_r']=FR

def J(n,x): N_=60;return sum(math.cos(n*t-x*math.sin(t)) for t in [pi*(i+.5)/N_ for i in range(N_)])/N_
MODES=[(0,3.8317,'r1'),(0,7.0156,'r2'),(0,10.1735,'r3'),(0,13.3237,'r4'),(0,16.4706,'r5'),(1,1.8412,'x1'),(1,1.8412,'y1'),(1,5.3314,'x2'),(1,5.3314,'y2'),(2,3.0542,'c1')]
nr,na=70,144;rad=[RT*1.004*(i/nr) for i in range(1,nr+1)];vv=[V((0,0,0))]+[V((r*math.cos(2*pi*a/na),r*math.sin(2*pi*a/na),.0008*max(0,(r/RT-.965)/.035)**2)) for r in rad for a in range(na)]
ff=[(0,1+a,1+(a+1)%na) for a in range(na)]+[(1+i*na+a,1+(i+1)*na+a,1+(i+1)*na+(a+1)%na,1+i*na+(a+1)%na) for i in range(nr-1) for a in range(na)]
tm2=mat('DS_红茶_水',(.09,.018,.003),.012,IOR=1.34);q=NT(tm2);ln=q.n('VectorMath',operation='LENGTH',_0=q.n('TexCoord').outputs['Object']).outputs['Value'];e=q.ramp(ln,RT*.62,RT*1.0);q.l(q.mix(e,(.060,.010,.0015),(.36,.10,.014)),q.p.inputs['Base Color'])
te=mesh('茶面',vv,ff,tm2);te.shape_key_add(name='平')
for n_,k_,nm_ in MODES:
    sk=te.shape_key_add(name=nm_);prof=[J(n_,k_*r/RT) for r in rad];c0=J(n_,0);arr=[0,0,c0*.001]
    for i,r in enumerate(rad):
        for a in range(na): t=2*pi*a/na;g=1 if n_==0 else (math.sin(t*n_) if nm_[0]=='y' else math.cos(t*n_));b=vv[1+i*na+a];arr+=[b.x,b.y,b.z+prof[i]*g*.001]
    sk.data.foreach_set('co',arr);sk.slider_min=-10;sk.slider_max=10;sk.value=0
te.parent=cup;te.location=(0,0,TL)

pd=mat('DS_洒出的茶_水',(.20,.055,.010),.02,IOR=1.34,Alpha=.62);PR=FR+.0125;vv=[V((.004,-.002,0))]
for r,z in((.6,.0009),(.9,.0007),(1.0,-.0006)): vv+=[V((math.cos(2*pi*a/60),math.sin(2*pi*a/60),0))*(PR+.0035*MN.noise(V((math.cos(2*pi*a/60)*1.6,math.sin(2*pi*a/60)*1.6,4))))*r+V((.004,-.002,z)) for a in range(60)]
pu=mesh('碟里茶',vv,[(0,1+a,1+(a+1)%60) for a in range(60)]+[(1+60*i+a,61+60*i+a,61+60*i+(a+1)%60,1+60*i+(a+1)%60) for i in range(2) for a in range(60)],pd);pu.parent=sau
pu.location=(0,0,(sb.ray_cast(V((PR*.8,0,.1)),V((0,0,-1)))[0] or V((0,0,.004))).z+.0006)

sm=mat('DS_旧银',(.72,.69,.63),.20,1);q=NT(sm);oc=q.n('TexCoord').outputs['Object'];nz=q.n('TexNoise',Vector=q.n('Mapping',Vector=oc,Scale=(6,60,60)).outputs[0],Scale=14.,Detail=6.).outputs[0];q.l(q.ramp(nz,.3,.7,.13,.34),q.p.inputs['Roughness']);q.l(q.mix(q.ramp(q.n('TexNoise',Vector=oc,Scale=45.,Detail=6.).outputs[0],.52,.70,0,.7),(.74,.71,.65),(.20,.145,.085)),q.p.inputs['Base Color'])
ST=[(-.0190,.0005,.0004),(-.0182,.0050,-.0010),(-.0150,.0090,-.0026),(-.0090,.0117,-.0039),(-.0010,.0122,-.0041),(.0070,.0103,-.0033),(.0130,.0070,-.0016),(.0175,.0036,.0010),(.0220,.0023,.0034),(.0320,.0021,.0060),(.0500,.0022,.0078),(.0720,.0030,.0070),(.0900,.0044,.0054),(.1010,.0052,.0044),(.1060,.0040,.0041),(.1078,.0008,.0040)]
nk=13;vv=[]
for x,w,z in ST:
    for i in range(nk): s_=i/(nk-1)*2-1;vv.append((x,w*s_,z*(1-s_*s_)+.0004*s_*s_ if x<.0165 else z+.0006*(1-s_*s_)))
spn=mesh('勺',vv,gf(nk,len(ST)),sm);m=spn.modifiers.new('厚','SOLIDIFY');m.thickness=.0013;m.offset=0;m=spn.modifiers.new('滑','SUBSURF');m.render_levels=3;m.levels=2
def rest(o,B,step=.0002):
    bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();ev=o.evaluated_get(dg);me=ev.to_mesh();P=[o.matrix_world@v.co for v in me.vertices];g=9
    for p in P[::3]:
        h=B.ray_cast(p+V((0,0,.05)),V((0,0,-1)))
        if h[0]: g=min(g,p.z-h[0].z)
    ev.to_mesh_clear();return g
bpy.context.view_layer.update();SB=BT.FromPolygons([sau.matrix_world.to_translation()+Matrix.Rotation(.6,3,'Z')@v.co for v in sau.data.vertices],[p.vertices for p in sau.data.polygons])
spn.location=(.020,-.050,T0+.03);spn.rotation_euler=(.10,.10,math.radians(12));g=rest(spn,SB);spn.location.z-=g-.0002;print('## 勺落差',g)

lid=put(tea('tea_set_01_teapot_01_lid'),-.195,.065,2.5,name='壶盖');p2=put(tea('tea_set_01_teapot_01'),-.195,.065,2.5,name='壶');lid.location.z=p2.location.z+lidz
ld=put(tea('tea_set_01_sugar_cup_01_lid'),.305,-.01,.3,name='糖罐盖');sg=put(tea('tea_set_01_sugar_cup_01'),.235,-.075,1.0,name='糖罐')
for o in ts.values(): bpy.data.objects.remove(o)

sug=mat('DS_糖',(.90,.88,.84),.75,Subsurface_Weight=.35,Subsurface_Scale=1.);sug.node_tree.nodes['Principled BSDF'].inputs['Subsurface Radius'].default_value=(.0025,.0022,.0018)
q=NT(sug);oc=q.n('TexCoord').outputs['Object'];q.l(q.n('Bump',Strength=.9,Distance=.0005,Height=q.n('TexVoronoi',Vector=oc,Scale=1500.).outputs['Distance']).outputs[0],q.p.inputs['Normal'])
def cube(n,x,y,z,rx,ry,rz,sd):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=13,use_grid_fill=True)
    for v in bm.verts:
        c=v.co*2;e=sorted(map(abs,c))[1];w=V((c.x*.0078,c.y*.0060,c.z*.0052));k=1-.035*max(0,e-.80)/.2-(.10 if min(map(abs,c))>.8 else 0);w*=k;w+=V((MN.noise(w*900+V((sd,0,0))),MN.noise(w*900+V((0,sd,0))),MN.noise(w*900+V((0,0,sd)))))*.00042+w.normalized()*(-.0016*max(0,MN.noise(w*170+V((sd*3,1,1)))-.18));v.co=w
    me=bpy.data.meshes.new(n);bm.to_mesh(me);bm.free();me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));o=link(n,me,sug);o.location=(x,y,z);o.rotation_euler=(rx,ry,rz);return o
cube('方糖1',.094,-.062,ground(.094,-.062)+.0058,0,0,.5,1);cube('方糖2',.114,-.047,ground(.114,-.047)+.0064,pi/2,.0,-.35,2);cube('方糖3',.104,-.055,ground(.104,-.054)+.0172,.12,-.08,1.1,3)
for i in range(4): cube('方糖罐里%d'%i,.235+rnd.uniform(-.018,.018),-.075+rnd.uniform(-.018,.018),sg.location.z+.055+.006*i,rnd.uniform(-1,1),rnd.uniform(-1,1),rnd.uniform(0,3),10+i)
def scatter(n,pts,m):
    v=[];f=[]
    for p,s,fl in pts:
        k=len(v);bm=bmesh.new()
        for _ in range(9): a=V((rnd.gauss(0,1),rnd.gauss(0,1),rnd.gauss(0,1))).normalized()*rnd.uniform(.6,1.15);bm.verts.new((a.x*s,a.y*s,a.z*s*fl))
        h=bmesh.ops.convex_hull(bm,input=bm.verts[:]);bm.verts.index_update();lo=min(x.co.z for x in bm.verts);v+=[(p[0]+x.co.x,p[1]+x.co.y,p[2]+x.co.z-lo) for x in bm.verts];f+=[tuple(k+x.index for x in g.verts) for g in bm.faces];bm.free()
    return mesh(n,v,f,m,False)
def gz(x,y): return ground(x,y) if not on_news(x,y) else T0+.0077
P=[]
for i in range(420): x,y=.103+rnd.gauss(0,.017),-.066+rnd.gauss(0,.013);P.append(((x,y,gz(x,y)),rnd.uniform(.00022,.0005),1))
scatter('糖粒',P,sug)

cr=bring('croissant')[0];small('croissant',('rough','nor'))
cr=put(cr,0,0,0,1,0,'可颂');cr.location=(0,0,0);inn=mat('DS_可颂芯',(.80,.60,.31),.85,Subsurface_Weight=.3);q=NT(inn);q.p.inputs['Subsurface Radius'].default_value=(.004,.0025,.001);oc=q.n('TexCoord').outputs['Object'];vo=q.n('TexVoronoi',Vector=q.n('Mapping',Vector=oc,Scale=(1,2.2,2.2)).outputs[0],Scale=210.).outputs['Distance'];q.l(q.mix(q.ramp(vo,.15,.6),(.36,.19,.065),(.86,.68,.38)),q.p.inputs['Base Color']);q.l(q.n('Bump',Strength=1.,Distance=.003,Height=vo).outputs[0],q.p.inputs['Normal'])
x0=min(v.co.x for v in cr.data.vertices);tip=[v.co for v in cr.data.vertices if v.co.x<x0+.014];ty=sum(p.y for p in tip)/len(tip);tz=sum(p.z for p in tip)/len(tip);cm=bpy.data.meshes.new('咬');bm=bmesh.new()
for a,b,c_ in((.006,-.013,-.006),(.013,.002,.004),(.007,.015,.010),(.009,.000,.022),(.003,.010,-.010)): bmesh.ops.create_icosphere(bm,subdivisions=4,radius=.0155,matrix=Matrix.Translation((x0+a,ty+b,tz+c_)))
for v in bm.verts: v.co+=V((MN.noise(v.co*320),MN.noise(v.co*320+V((9,0,0))),MN.noise(v.co*320+V((0,9,0)))))*.0012
bm.to_mesh(cm);bm.free();cm.materials.append(inn);bi=link('咬',cm);m=cr.modifiers.new('咬','BOOLEAN');m.object=bi;m.solver='EXACT';m.operation='DIFFERENCE';m.use_self=True;m.material_mode='TRANSFER'
bpy.context.view_layer.update();me=bpy.data.meshes.new_from_object(cr.evaluated_get(bpy.context.evaluated_depsgraph_get()));cr.modifiers.clear();cr.data=me;bpy.data.objects.remove(bi);print('## 可颂材质',[m and m.name for m in me.materials],len(me.polygons),'芯面数',sum(p.material_index==1 for p in me.polygons))
cr.location=(.158,.045,ground(.158,.045)+.002);cr.rotation_euler=(0,0,math.radians(38))
crm=mat('DS_酥皮屑',(.56,.27,.075),.6);P=[]
for i in range(170):
    x,y=.088+rnd.gauss(0,.030),.012+rnd.gauss(0,.036)
    if math.hypot(x,y)<.077: continue
    P.append(((x,y,gz(x,y)),rnd.choice((.0005,.0007,.0009,.0013,.0021)),rnd.choice((.25,.5,1))))
for i in range(26): x,y=-.09+rnd.gauss(0,.04),-.07+rnd.gauss(0,.05);P.append(((x,y,gz(x,y)),rnd.uniform(.0004,.0010),.5)) if math.hypot(x,y)>.077 else 0
scatter('酥皮屑',P,crm)

n=130;vv=[]
for j in range(n):
    for i in range(n):
        u=(i/(n-1)*2-1)*.075;v=(j/(n-1)*2-1)*.075;a=.55;x=.208+u*math.cos(a)-v*math.sin(a);y=.050+u*math.sin(a)+v*math.cos(a);r_=math.hypot(u,v)/.075;w=max(0,r_-.45);z=.0018+w*(.010*abs(MN.noise(V((u*34,v*34,2))))+.017*max(0,MN.noise(V((u*17,v*17,6))))+.004);ca,sa=math.cos(math.radians(38)),math.sin(math.radians(38));al=max(-.10,min(.09,(x-.158)*ca+(y-.045)*sa));ds=math.hypot(x-.158-al*ca,y-.045-al*sa);z=.0012+(z-.0012)*(.06+.94*max(0,min(1,(ds-.036)/.022)));vv.append((x+.006*MN.noise(V((u*20,v*20,9)))*r_,y,ground(x,y)+z*1.25))
o=mesh('餐巾',vv,gf(n,n),lm);setuv(o,lambda k:((k%n)/(n-1)*.3,(k//n)/(n-1)*.3));o.modifiers.new('厚','SOLIDIFY').thickness=.0008

wp=mat('DS_糖纸',(.86,.86,.84),.55);n=34
for k,(x,y,a) in enumerate(((.128,-.084,.4),(.152,-.045,1.9))):
    vv=[]
    for j in range(n):
        for i in range(n): u=(i/(n-1)-.5)*.036;v=(j/(n-1)-.5)*.030;z=.0004+.0075*abs(MN.noise(V((u*85,v*85,k*7+1))))+9*abs(u)*abs(v);vv.append((x+(u*math.cos(a)-v*math.sin(a))*.9,y+(u*math.sin(a)+v*math.cos(a))*.9,ground(x,y)+z))
    mesh('糖纸%d'%k,vv,gf(n,n),wp,False).modifiers.new('厚','SOLIDIFY').thickness=.0001

sp_=bring('round_spectacles');gl=bpy.data.objects.new('老花镜',None);C.objects.link(gl);lo=min((o.matrix_world@v.co).z for o in sp_ for v in o.data.vertices)
for o in sp_: ap(o,Matrix.Translation((0,0,-lo)));o.parent=gl;o.name='镜_'+o.name
gl.location=(-.128,-.045,T0+.0072);gl.rotation_euler=(0,0,math.radians(203))

pc=bring('stationery_supplies','stationery_supplies_2k',['stationery_supplies_pencil_new_a'])
if pc: pc=put(pc[0],-.10,-.150,math.radians(196),z=T0+.0082,name='铅笔')

out=bpy.data.materials.new('DS_窗外雪地');out.use_nodes=True;nt=out.node_tree;nt.nodes.clear();e=nt.nodes.new('ShaderNodeEmission');e.name='窗外亮度';e.inputs[1].default_value=5.5;ti=nt.nodes.new('ShaderNodeTexImage');nt.links.new(ti.outputs[0],e.inputs[0]);nt.links.new(e.outputs[0],nt.nodes.new('ShaderNodeOutputMaterial').inputs[0])
h=bpy.data.images.load(f'{A}/snowy_park_01/snowy_park_01.hdr');w_,h_=h.size;px=np.empty(w_*h_*4,'f');h.pixels.foreach_get(px);px=px.reshape(h_,w_,4)[int(h_*.36):int(h_*.74),int(w_*.30):int(w_*.62),:3];px=px/np.percentile(px.mean(2),90);px=np.clip(px,0,1.4)/1.4;g_=px.mean(2,keepdims=True);px=(g_*.75+px*.25)*np.array([.86,.94,1.0]);px=.22+.78*px;H_,W_=px.shape[:2];oi=bpy.data.images.new('窗外',W_,H_);bpy.data.images.remove(h)
sr=np.where(px<=.0031308,px*12.92,1.055*np.power(np.maximum(px,1e-6),1/2.4)-.055);oi.pixels.foreach_set(np.dstack([sr,np.ones((H_,W_))]).astype('f').ravel());oi.pack();ti.image=oi
o=mesh('窗外',[(-3.2,4.2,-.6),(2.6,4.2,-.6),(2.6,4.2,3.6),(-3.2,4.2,3.6)],[(0,1,2,3)],out,False);setuv(o,lambda k:(np.isin(k,(1,2)).astype('f'),np.isin(k,(2,3)).astype('f')))
fm=mat('DS_窗框',(.55,.54,.51),.45);ir=mat('DS_阳台铁',(.03,.03,.034),.6,.5);dk=mat('DS_暗墙',(.10,.095,.09),.9);fl=mat('DS_地板',(.055,.026,.013),.22);sn=mat('DS_栏杆雪',(.9,.93,.97),.8)
def box(n,a,b,m):
    x,y,z=a;X,Y,Z=b;return mesh(n,[(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m,False)
WY=2.9
for i,x in enumerate((-1.62,-.86,-.10,.66)): box('窗棂%d'%i,(x-.035,WY,0),(x+.035,WY+.07,2.7),fm)
for i,z in enumerate((.0,.62,1.24,1.86,2.48)): box('窗横%d'%i,(-1.65,WY+.01,z-(.0 if i==0 else .018)),(.70,WY+.06,z+(.16 if i==0 else .018)),fm)
for i in range(22): box('栏杆%d'%i,(-1.9+i*.13,3.6,0),(-1.9+i*.13+.018,3.618,.98),ir)
box('栏杆扶手',(-2,3.58,.98),(1.2,3.64,1.02),ir);box('扶手雪',(-2,3.57,1.02),(1.2,3.65,1.075),sn)
box('墙左',(-3.4,WY,0),(-1.65,WY+.2,3.1),dk);box('墙右',(.70,WY,0),(3,WY+.2,3.1),dk);box('墙上',(-1.65,WY,2.7),(.70,WY+.2,3.1),dk);box('天花',(-3.4,-3,3.05),(3,WY,3.1),dk);box('地',(-3.4,-3,-.05),(3,WY,0),fl);box('西墙',(-3.5,-3,0),(-3.4,WY,3.1),dk);box('东墙',(3,-3,0),(3.1,WY,3.1),dk);box('南墙',(-3.4,-3.1,0),(3,-3,3.1),dk)
cu=mat('DS_窗帘',(.13,.085,.06),.9,Sheen_Weight=.5);nx=420;Z_=[0,.4,.9,1.4,2.0,2.72]
def curtain(n,x0,x1,ph,k):
    vv=[]
    for z in Z_:
        for i in range(nx): t=i/(nx-1);a=2*pi*k*t+ph;vv.append((x0+(x1-x0)*t+.018*math.sin(a*.5+z*.8)+.012*math.sin(a),WY-.13+.050*math.sin(a+.25*math.sin(z*1.3+t*9))+.018*math.sin(a*.37+z),z))
    mesh(n,vv,gf(nx,len(Z_)),cu)
curtain('窗帘右',.33,1.30,0,9);curtain('窗帘左',-2.15,-1.32,1,8)
ch=bring('Chandelier_03');ce=bpy.data.objects.new('27吊灯',None);C.objects.link(ce);ce.location=(.02,2.15,2.18)
for o in ch: ap(o,Matrix.Scale(.72,4));o.parent=ce;o.name='灯_'+o.name

d=bpy.data.lights.new('DS_雪光','AREA');d.shape='RECTANGLE';d.size=1.5;d.size_y=2.0;d.energy=95;d.color=(.80,.90,1);o=link('DS_雪光',d);o.location=(-1.25,2.55,1.55);o.rotation_euler=(V((0,0,.80))-o.location).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;o.visible_glossy=False
d=bpy.data.lights.new('DS_屋里暖','AREA');d.size=.5;d.energy=1.6;d.color=(1,.62,.32);o=link('DS_屋里暖',d);o.location=(1.5,-.9,1.35);o.rotation_euler=(V((0,0,.80))-o.location).to_track_quat('-Z','Y').to_euler();o.visible_camera=False
w=bpy.data.worlds.new('黑');S.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[1].default_value=0
S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast';S.view_settings.exposure=0
for m in list(bpy.data.materials):
    if not m.users: bpy.data.materials.remove(m)
bpy.data.orphans_purge(do_recursive=True)
for i in list(bpy.data.images):
    b=os.path.splitext(os.path.basename(i.filepath.replace('\\','/')))[0];p=f'{A}/x05/{b}.jpg'
    if b and os.path.exists(p) and not i.filepath.endswith('x05/'+b+'.jpg'): j=img(p,i.colorspace_settings.name=='Non-Color');i.user_remap(j)
for i in list(bpy.data.images):
    if i.filepath.endswith('.exr') and i.users:
        w_,h_=i.size;b=np.empty(w_*h_*4,'f');i.pixels.foreach_get(b);f=os.path.join(bpy.app.tempdir,os.path.basename(i.filepath)[:-4]+'.jpg');j=bpy.data.images.new('t',w_,h_);j.colorspace_settings.name='Non-Color';j.pixels.foreach_set(b);j.filepath_raw=f;j.file_format='JPEG';j.save(quality=92);bpy.data.images.remove(j);i.user_remap(img(f,1))
bpy.data.orphans_purge(do_recursive=True)
for i in bpy.data.images:
    if i.source=='FILE' and not i.packed_file: i.pack()
print('## 图',[(i.name,tuple(i.size),i.packed_file.size//1000 if i.packed_file else 0) for i in bpy.data.images]);print('## 物',len(bpy.data.objects),sum(len(m.polygons) for m in bpy.data.meshes))
bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True);print('## 存',os.path.getsize(OUT)/1e6,'MB')
