
import os,sys; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[os.path.dirname(H),os.path.join(H,'..','..','lib'),os.path.join(H,'..','..','parts')]
import bpy,math,random,lib24 as K, numpy as np
from mathutils import Vector as V, Quaternion, Euler, noise
O=bpy.data.objects; sc=bpy.context.scene; F=K.F; col=sc.collection.objects
t=K.Take('24-20',ev=2.05)
ss=lambda a,b,x: (lambda q:q*q*(3-2*q))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))

O['羊绒毯'].location.z-=5
K.show('ctl_blanket','手机_床头','黑色小手机','水杯左','水杯左水',vis=False)
for o in O:
    if o.name.startswith('叠毛巾') or ('床上碎东西' in [c.name.strip() for c in o.users_collection] and not o.name.startswith(('用过的餐巾','面包屑'))): o.hide_render=True
K.put('ctl_trayA',(.36,.32,.485)); K.put('ctl_trayB',(-.33,.29,.48))

q=O['鹅绒被']; M=q.matrix_world; Mi=M.inverted(); vq=q.vertex_groups.new(name='收角24')
for v in q.data.vertices:
    w=M@v.co; k=min(1,max(0,(w.y-1.75)/.35)); lim=1.075-.055*k
    if abs(w.x)>lim: w.x=math.copysign(lim+(abs(w.x)-lim)*.15,w.x); v.co=Mi@w
    vq.add([v.index],float(ss(.90,1.0,abs(w.x)))*k,'REPLACE')
q.data.polygons.foreach_set('use_smooth',[True]*len(q.data.polygons)); sm=q.modifiers.new('收角抹平','SMOOTH'); sm.vertex_group='收角24'; sm.factor=.5; sm.iterations=90; sm=q.modifiers.new('收角细分','SUBSURF'); sm.levels=0; sm.render_levels=1

bpy.context.view_layer.update()
for o in O:
    if o.type=='MESH' and not o.name.startswith('外_') and min((o.matrix_world@V(b)).x for b in o.bound_box)>=2.6: o.visible_camera=False

for f,az,alt,e,c in((1,6,7.0,6.5,(1,.56,.27)),(270,4.5,6.4,6.5,(1,.53,.24)),(340,3,5.8,6.0,(1,.50,.21)),(420,2,5.2,4.2,(1,.42,.15))): t.sun(az,alt,e,frame=f,color=c)
O['台灯左灯泡'].hide_render=True; O['台灯左_灯'].hide_render=True; O['台灯右_灯'].data.energy*=.55
O['太阳'].data.angle=math.radians(.8)
wn=sc.world.node_tree; sky=next(n for n in wn.nodes if n.type=='TEX_SKY'); sky.sun_elevation=math.radians(3.2); sky.sun_rotation=math.radians(268)
if hasattr(sky,'sun_disc'): sky.sun_disc=False
bg=wn.nodes['日'].inputs['Strength']
for f,v in((1,.24),(340,.22),(420,.15)): bg.default_value=v; bg.keyframe_insert('default_value',frame=f)
for n in('光口_西0','光口_西1'):
    d=O[n].data; d.color=(.40,.62,1)
    for f,v in((1,5.0),(340,5.0),(420,4.2)): d.energy=v; d.keyframe_insert('energy',frame=f)
import window24
WN=window24.build(dusk=1.0,sun=(1.2,5.4),grime=.40,fog=.30,clouds=1.0)
for f,alt in((1,5.0),(340,3.9),(420,2.9)): window24.key(WN,f,alt=alt)
for f,gn in((1,.34),(340,.34),(420,.30)): window24.key(WN,f,gain=gn)

rg=random.Random(2420); COVER=F(4.75)
bpy.context.view_layer.update()
def lie(o,x,y,rz,up=.004,tilt=.0):
    g,n=K.ground(x,y,1.6,('鹅绒被','床笠')); n=(n+V((rg.uniform(-tilt,tilt),rg.uniform(-tilt,tilt),0))).normalized(); o.parent=None; o.rotation_mode='QUATERNION'; o.location=g+n*up; o.rotation_quaternion=V((0,0,1)).rotation_difference(n)@Quaternion((0,0,1),rz); return o
hide=[]
K.show('ctl_chips',vis=False)

import cloche as CLO
under=[]
def meshes(o): return [q for q in o.children_recursive if q.type=='MESH']
cl=CLO.build(mist=0,napkin=False,shakers=False,sauce=False); cl.location=(.20,1.985,.757); cl.rotation_euler=(0,0,math.radians(-14)); under+=meshes(cl)
def clone(n,x,y,z,rz=0,k=1.):
    a=O[n]; o=bpy.data.objects.new(n+'_24',a.data); col.link(o); M=a.matrix_world.copy(); P_=[M@V(b) for b in a.bound_box]; c=V([(min(p[i] for p in P_)+max(p[i] for p in P_))/2 for i in range(3)]); c.z=min(p.z for p in P_)
    from mathutils import Matrix as Mx
    o.matrix_world=Mx.Translation((x,y,z))@Mx.Rotation(rz,4,'Z')@Mx.Scale(k,4)@Mx.Translation(-c)@M; return o
under.append(clone('银托盘A',-.52,1.50,.757,.10)); under.append(clone('碗盖',-.44,1.52,.764));
def lathe(n,pr,mats,seg=192,k=5):
    """render script"""
    p=np.array(pr); p=np.concatenate([2*p[:1]-p[1:2],p,2*p[-1:]-p[-2:-1]]); Z=[]
    for i in range(1,len(p)-2):
        for t_ in np.arange(k)/k: Z.append(.5*(2*p[i]+(p[i+1]-p[i-1])*t_+(2*p[i-1]-5*p[i]+4*p[i+1]-p[i+2])*t_**2+(3*p[i]-p[i-1]-3*p[i+1]+p[i+2])*t_**3))
    Z.append(p[-2]); Z=np.array(Z); Z[:,0]=np.maximum(Z[:,0],.0002); a=np.arange(seg)*2*math.pi/seg; w=1+.0025*np.sin(2*a+1)
    vs_=np.stack([np.outer(Z[:,0],np.cos(a)*w),np.outer(Z[:,0],np.sin(a)*w),np.repeat(Z[:,1:],seg,1)],-1).reshape(-1,3); i,j=np.mgrid[0:len(Z)-1,0:seg]; j2=(j+1)%seg; q=np.stack([i*seg+j,i*seg+j2,(i+1)*seg+j2,(i+1)*seg+j],-1).reshape(-1,4)
    me=bpy.data.meshes.new(n); me.from_pydata(vs_.tolist(),[],q.tolist()); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); [me.materials.append(m_) for m_ in mats]; o=bpy.data.objects.new(n,me); col.link(o); return o
cz=bpy.data.materials['餐瓷']; gd=K.mat('瓷金边_24',(.78,.52,.20),.24,metal=1.) if 'metal' in K.mat.__code__.co_varnames else K.mat('瓷金边_24',(.70,.46,.18),.22,coat=.4)
o=lathe('汤碗_24',[(0,.0060),(.030,.0060),(.034,0),(.038,0),(.040,.0065),(.066,.017),(.094,.043),(.110,.074),(.1165,.092),(.1182,.0945),(.1172,.0962),(.1145,.0945),(.106,.074),(.090,.046),(.062,.022),(.030,.0115),(0,.0105)],[cz]); o.location=(.56,1.27,.757); under.append(o)
PLT=[]
for x_,y_,z_,k_ in((.765,2.150,.757,1.),(.772,2.158,.7655,.965)):
    o=lathe('盘_24',[(0,.0045),(.070,.0045),(.074,0),(.079,0),(.081,.0045),(.100,.0085),(.118,.0160),(.1345,.0205),(.1362,.0220),(.1345,.0232),(.117,.0195),(.099,.0125),(.086,.0085),(.050,.0078),(0,.0076)],[cz,gd]); o.location=(x_,y_,z_); o.scale=(k_,)*3; PLT.append(o)
    for p_ in o.data.polygons:
        if .1295<math.hypot(p_.center.x,p_.center.y)<.1330 and p_.center.z>.0205: p_.material_index=1
fk=bpy.data.objects.new('叉24',None); col.link(fk); F_=[q for q in O if q.name.startswith('叉A.') and q.type=='MESH']; M0=O['叉A'].matrix_world.inverted()
for q_ in F_: o=bpy.data.objects.new('叉24_',q_.data); col.link(o); o.parent=fk; o.matrix_parent_inverse.identity(); o.matrix_basis=M0@q_.matrix_world
fk.location=(.815,2.165,.796); fk.rotation_euler=(0,math.radians(3),math.radians(-62)); PLT+=list(fk.children)
def bottle():
    pr=[(0,.012),(.020,.010),(.030,.002),(.0345,0),(.0372,.003),(.038,.010),(.038,.180),(.0368,.194),(.031,.212),(.021,.226),(.0158,.238),(.0145,.252),(.0142,.284),(.0158,.286),(.0160,.294),(.0148,.297),(.0095,.297),(.0093,.250)]
    Z=[]; [Z.append(tuple(np.array(a)*(1-t_)+np.array(b)*t_)) for a,b in zip(pr,pr[1:]) for t_ in(0,.34,.67)]; Z.append(pr[-1]); n=72; vs_=[(q[0]*math.cos(a),q[0]*math.sin(a),q[1]) for q in Z for a in np.arange(n)*2*math.pi/n]; me=bpy.data.meshes.new('酒瓶'); me.from_pydata(vs_,[],[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(Z)-1) for j in range(n)]); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.materials.append(K.mat('瓶玻璃_24',(.012,.022,.012),.08,coat=.6)); me.materials.append(K.mat('酒标_24',(.62,.57,.46),.75))
    for p_ in me.polygons:
        c=p_.center
        if .060<c.z<.150 and c.x>-.030 and abs(math.hypot(c.x,c.y)-.038)<.002: p_.material_index=1
    o=bpy.data.objects.new('酒瓶24',me); col.link(o); return o
bo=bottle(); bo.location=(.13,1.37,.795); bo.rotation_euler=(math.radians(-90),0,math.radians(-13)); under.append(bo)
hide+=[o for o in O if o.name.startswith(('薯片.','用过的餐巾','面包屑')) or o.name=='薯片']
for i in range(16):
    c=K.dup('薯片'); a=rg.uniform(0,6.3); r=.08+.30*rg.random()**1.2; lie(c,max(-.8,min(.92,.66+r*math.cos(a))),max(1.0,min(1.95,1.72+r*math.sin(a)*.9)),rg.uniform(0,6),.010,.35); c.hide_render=False; k=rg.uniform(.75,1.1); c.scale=(k,k,k); hide.append(c)
import feather as FE
def feather(x,y,k,near=False):
    c=FE.build(rg.choice(('long','short','short','flat','tuft')) if not near else 'long',near=near,seed=rg.randrange(4)); lie(c,x,y,rg.uniform(0,6.3),.004,.25); c.scale=(.8*k,)*3; return c
for i in range(46): hide.append(feather(rg.uniform(-.9,.95),rg.uniform(1.05,2.36),rg.uniform(.8,1.25)))
K.show('ctl_pillow0','ctl_pillow1',vis=False)
import pillow as PL
for x_,y_,rx,rz,sd in((.405,2.650,27,-4,1),(-.385,2.640,23,5,2)):
    p_=PL.build(seed=sd); fl_=sd==2; p_.rotation_mode='XYZ'; p_.location=(x_,y_,.768+.24*math.sin(math.radians(rx))*.60); p_.rotation_euler=(math.radians(-rx if fl_ else rx),0,math.radians(rz+(180 if fl_ else 0))); PLW=p_['body']; PLW.name='枕24_%d'%sd
    if PLW.data.shape_keys: PLW.shape_key_clear()
    n_=len(PLW.data.vertices); q_=np.zeros(n_*3,np.float32); PLW.data.vertices.foreach_get('co',q_); q_=q_.reshape(-1,3); q_[:,2]*=.80; q_[:,2]-=.10*(np.abs(q_[:,0])/.375)**2.2*.35; hd=np.exp(-((q_[:,0]-.04)/.13)**2-((q_[:,1]+(-.02 if fl_ else .02))/.10)**2); q_[:,2]-=np.where(q_[:,2]>0,.028,0)*hd; PLW.data.vertices.foreach_set('co',q_.ravel()); PLW.data.update()
bpy.context.view_layer.update()
for x,y in((.42,2.60),(-.30,2.62),(.62,2.70)):
    c=feather(x,2.3,1.4); g=K.ground(x,y,1.7,('枕24_1','枕24_2'))[0]; c.location=g+V((0,0,.004))
PH=(.700,1.990,.10)
with bpy.data.libraries.load(os.path.join(H,'..','..','hero','blackphone.blend'),link=False) as (a_,b_): b_.collections=['HERO_blackphone']; b_.images=[i for i in a_.images if i.startswith('BP_')]
sc.collection.children.link(b_.collections[0]); ph=O['blackphone_root']; ph['lcd']=0.; ph.rotation_mode='XYZ'; _g=max(K.ground(PH[0]+a,1.961,1.6,('鹅绒被','床笠'))[0].z for a in(-.015,0,.015)); _a=math.asin(min(.6,(.7885-_g.real)/.066)); ph.location=(PH[0],PH[1],_g+.0325*math.sin(_a)+.001); ph.rotation_euler=(_a,0,PH[2])
hide+=[o for o in b_.collections[0].all_objects if o.type=='MESH']
yl,bk,st=K.mat('卷尺黄',(.75,.42,.02),.42,coat=.3),K.mat('卷尺黑',(.018,.018,.02),.6),K.mat('卷尺带',(.80,.60,.10),.35)
tp=bpy.data.objects.new('卷尺',None); col.link(tp); K.box('尺壳',(.072,.066,.034),yl,(0,0,.018),parent=tp,bev=.008); K.box('尺箍',(.074,.03,.036),bk,(0,.012,.018),parent=tp,bev=.007); K.box('尺带',(.30,.024,.0012),st,(-.185,-.018,.004),parent=tp,bev=0); K.box('尺钩',(.002,.026,.012),bk,(-.336,-.018,.002),parent=tp,bev=0)
lie(tp,-.10,1.12,.5,.003); hide+=list(tp.children_recursive)
bpy.context.view_layer.update()

X0,X1,Y0,Y1,PX=-1.26,1.26,.78,2.52,.006; NX,NY=int((X1-X0)/PX),int((Y1-Y0)/PX)
def conv(a,s,ax,mode='edge'):
    r=max(1,int(s*3)); k=np.exp(-.5*(np.arange(-r,r+1)/s)**2); k/=k.sum(); p=[(0,0)]*a.ndim; p[ax]=(r,r); b=np.pad(a,p,mode=mode); n=a.shape[ax]
    return sum(k[i]*np.take(b,range(i,i+n),axis=ax) for i in range(2*r+1))
blur=lambda a,s: conv(conv(a,s,0),s,1)
hump=np.zeros((NY,NX)); dg=bpy.context.evaluated_depsgraph_get()
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
for o in hide+under+PLT:
    if o.type!='MESH' or o.name.startswith(('羽毛','面包屑')): continue
    e=o.evaluated_get(dg); me=e.to_mesh(); n=len(me.vertices); co=np.zeros(n*3); me.vertices.foreach_get('co',co); M=np.array(o.matrix_world); co=co.reshape(-1,3)@M[:3,:3].T+M[:3,3]; me.calc_loop_triangles(); tr=np.zeros(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('vertices',tr); e.to_mesh_clear()
    c=co[tr].reshape(-1,3,3); q=np.concatenate([co,c.mean(1)]+[c[:,0]*(1-a-b)+c[:,1]*a+c[:,2]*b for a in np.linspace(0,1,9) for b in np.linspace(0,1,9) if a+b<=1 and len(c)<400])
    i=((q[:,0]-X0)/PX).astype(int); j=((q[:,1]-Y0)/PX).astype(int); ok=(i>=0)&(i<NX)&(j>=0)&(j<NY); np.maximum.at(hump,(j[ok],i[ok]),q[ok,2]-.752 if not o.name.startswith('薯片') or o.name=='薯片袋' else (q[ok,2]-.752)*1.25)
hump=np.clip(hump,0,.215)
if os.environ.get('CLOTH_DUMP'): np.savez(os.environ['CLOTH_DUMP'],hump=hump,g=np.array([[max(K.ground(max(-1.02,min(1.02,-1.3+i*.02)),.66+j*.02,1.6,('鹅绒被','床笠'))[0].z,K.ground(-1.3+i*.02,.66+j*.02,1.6,('枕24_1','枕24_2'))[0].z if .66+j*.02>2.43 else 0) for i in range(131)] for j in range(100)]))
gm=np.zeros((NY,NX)); yy,xx=np.mgrid[0:NY,0:NX]; a_=xx*PX+X0-PH[0]; b_=yy*PX+Y0-PH[1]; u_=a_*math.cos(PH[2])+b_*math.sin(PH[2]); v_=-a_*math.sin(PH[2])+b_*math.cos(PH[2]); gm[(abs(u_)<.013)&(abs(v_-.012)<.012)]=1; gm[(abs(u_)<.013)&(abs(v_+.016)<.012)]=.35
glow=(blur(gm,1.4)*1.3+blur(gm,5)*2.2+blur(gm,12)*3.0)[...,None]*np.array((.66,1.0,.86))
def image(n,rgb):
    i=bpy.data.images.new(n,NX,NY,alpha=True,float_buffer=True); i.colorspace_settings.name='Non-Color'; px=np.ones((NY,NX,4),np.float32); px[...,:3]=rgb; i.pixels.foreach_set(px.ravel()); i.pack(); return i
img=image('BLK_GLOW',glow)

import lzma
raw=open(os.path.join(H,'cloth.xz'),'rb').read(); nf,NV,NU=(int(x) for x in np.frombuffer(raw[:12],np.int32)); D=np.frombuffer(lzma.decompress(raw[12:]),np.uint8).reshape(2,-1).T.copy().view(np.int16).reshape(nf,NV,NU,3).copy()
D[1]+=D[0]
for i in range(2,nf): D[i]+=2*D[i-1]-D[i-2]
CL=D.astype(np.float32)*1e-4; h_=.012; us=(np.arange(NU)-(NU-1)/2)*h_; vs=np.arange(NV)*h_
def cloth(fr): u=min(max((fr-1)/2,0),nf-1.001); i=int(u); return CL[i]*(1-(u-i))+CL[i+1]*(u-i)

G=.02; HN=(int(2.6/G),int(2.2/G))
def hmap(fr):
    c=cloth(fr).reshape(-1,3); m=np.full((HN[1],HN[0]),-1.,np.float32); i=((c[:,0]+1.3)/G).astype(int); j=((c[:,1]-.6)/G).astype(int); ok=(i>=0)&(i<HN[0])&(j>=0)&(j<HN[1]); np.maximum.at(m,(j[ok],i[ok]),c[ok,2]); return m
HM=[hmap(1+2*i) for i in range(nf)]
def over(fr,x,y): m=HM[int(min(nf-1,max(0,(fr-1)//2)))]; i,j=int((x+1.3)/G),int((y-.6)/G); return float(m[max(0,j-1):j+2,max(0,i-1):i+2].max()) if 0<=i<HN[0] and 0<=j<HN[1] else -1.
def covered(o):
    """render script"""
    P_=[o.matrix_world@V(b) for b in o.bound_box]; c=sum(P_,V())/8; zt=max(p.z for p in P_); q=[over(1+2*k,c.x,c.y) for k in range(nf)]
    return next((1+2*k for k in range(nf) if c.z-.014<q[k]<zt+.03 and min(q[k:k+20])>c.z-.02),None)
for o in hide+under:
    f=covered(o) or COVER+30
    for q,v in((1,o.hide_render or f<=2),(max(2,f+2),True)): o.hide_render=v; o.keyframe_insert('hide_render',frame=q)
print('手机上面的毯子',[round(over(264,PH[0]+a,PH[1]+b),3) for a in(-.04,0,.04) for b in(-.05,0,.05)],'盘子',[(round(.84+.12*math.cos(a),2),round(2.155+.12*math.sin(a),2),round(over(264,.77+.12*math.cos(a),2.155+.12*math.sin(a)),3)) for a in np.arange(8)*math.pi/4])
KN=[F(9.60),F(9.95),F(10.30)]; HOP=np.array([0,.55,1,.82,.42,.06,-.16,-.10,.03,.05,0,0]); KC=(.30,1.72)
def hop(fr,r):
    d=np.zeros_like(r)
    for k in KN: d+=np.interp(fr-k+1-r/.11*.3,np.arange(len(HOP)),HOP,left=0,right=0)
    return d
fin=cloth(1+2*nf); rf=np.hypot(fin[...,0]-KC[0],fin[...,1]-KC[1])
def pose(fr):
    c=cloth(fr).copy()
    if fr>=KN[0]-2: c[...,2]+=(hop(fr,rf)*(.020*np.exp(-(rf/.42)**2)+.004))*ss(.70,.76,c[...,2])
    c[...,0]+=np.sign(c[...,0])*.014*ss(.98,1.08,np.abs(c[...,0])); return c.reshape(-1,3).astype(np.float32)
frs=list(range(1,2*nf,2))+[286]+list(range(287,326))+[420]
R,U=NV,NU; idx=np.arange(R*U).reshape(R,U); q=np.stack([idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]],-1).reshape(-1,4)
me=bpy.data.meshes.new('毯子24'); me.from_pydata(pose(1).tolist(),[],q[:,::-1].tolist()); uv=me.uv_layers.new(name='UVMap'); li=np.zeros(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',li); uv.data.foreach_set('uv',np.stack([us[li%U],vs[li//U]],-1).astype(np.float32).ravel())
me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); BL=bpy.data.objects.new('毯子24',me); col.link(BL)
rest=np.stack([us[idx.ravel()%U],vs[idx.ravel()//U],np.zeros(R*U)],-1).astype(np.float32); me.vertices.foreach_set('co',rest.ravel()); BL.shape_key_add(name='b',from_mix=False)
for f in frs:
    kb=BL.shape_key_add(name=f'f{f}',from_mix=False); kb.data.foreach_set('co',pose(f).ravel()); kb.interpolation='KEY_LINEAR'
sk=me.shape_keys; sk.use_relative=False
for i,f in enumerate(frs): sk.eval_time=sk.key_blocks[i+1].frame; sk.keyframe_insert('eval_time',frame=f)
for c in K.fcs(sk):
    for k in c.keyframe_points: k.interpolation='LINEAR'

vg=BL.vertex_groups.new(name='绒'); W_=(ss(-.35,.15,us)[None,:]*(1-.55*ss(.45,1.0,vs))[:,None]).ravel()
for k in range(1,11):
    sel=np.nonzero(np.round(W_*10)==k)[0]
    if len(sel): vg.add(sel.tolist(),k/10,'REPLACE')
BL.modifiers.new('绒毛','PARTICLE_SYSTEM'); ps=BL.particle_systems[0]; P=ps.settings; ps.seed=20; P.type='HAIR'; P.count=260000; P.hair_length=.0085; P.hair_step=3; P.render_step=2; P.display_step=2; P.emit_from='FACE'; P.use_modifier_stack=False; P.distribution='RAND'
P.use_advanced_hair=True; ps.vertex_group_density='绒'; P.brownian_factor=.0; P.factor_random=.0; P.root_radius=1.0; P.tip_radius=.25; P.radius_scale=.00007; P.child_type='NONE'
su=BL.modifiers.new('细','SUBSURF'); su.levels=0; su.render_levels=2; so=BL.modifiers.new('厚','SOLIDIFY'); so.thickness=.006; so.offset=-1

def wool():
    """render script"""
    g=bpy.data.node_groups.new('羊绒色24','ShaderNodeTree'); g.interface.new_socket('Color',in_out='OUTPUT',socket_type='NodeSocketColor'); N=g.nodes; L=g.links; o=N.new('NodeGroupOutput'); u=N.new('ShaderNodeUVMap'); u.uv_map='UVMap'; x=N.new('ShaderNodeSeparateXYZ'); L.new(u.outputs[0],x.inputs[0])
    def M(op,*a):
        q=N.new('ShaderNodeMath'); q.operation=op
        for i,v in enumerate(a):
            if isinstance(v,(int,float)): q.inputs[i].default_value=v
            else: L.new(v,q.inputs[i])
        return q.outputs[0]
    def mix(f,a,b):
        q=N.new('ShaderNodeMix'); q.data_type='RGBA'; L.new(f,q.inputs[0])
        for i,v in((6,a),(7,b)):
            if isinstance(v,tuple): q.inputs[i].default_value=(*v,1)
            else: L.new(v,q.inputs[i])
        return q.outputs[2]
    z=N.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=160; L.new(u.outputs[0],z.inputs['Vector']); jz=M('MULTIPLY',M('SUBTRACT',z.outputs[0],.5),.0030)
    U,W=M('ADD',x.outputs[0],jz),M('ADD',x.outputs[1],jz); line=lambda c,p,off,w: M('LESS_THAN',M('ABSOLUTE',M('SUBTRACT',M('PINGPONG',M('ADD',c,off),p/2),p/4)) if False else M('PINGPONG',M('ADD',c,off),p/2),w/2)
    a=M('MAXIMUM',line(U,.17,.0,.0085),line(W,.17,.03,.0085)); b=M('MAXIMUM',line(U,.17,.014,.0032),line(W,.17,.044,.0032))
    c=mix(M('MULTIPLY',a,.72),(.150,.140,.134),(.52,.45,.35)); c=mix(M('MULTIPLY',b,.75),c,(.24,.060,.030))
    e=M('MINIMUM',M('SUBTRACT',1.464,M('ABSOLUTE',U)),M('ABSOLUTE',M('SUBTRACT',W,.120))); band=M('LESS_THAN',e,.045); c=mix(M('MULTIPLY',band,.9),c,(.47,.40,.31))
    st=M('MULTIPLY',M('LESS_THAN',M('ABSOLUTE',M('SUBTRACT',e,.043)),.006),M('LESS_THAN',M('PINGPONG',M('ADD',U,W),.0065),.0020)); c=mix(st,c,(.10,.055,.035))
    tw=M('MULTIPLY_ADD',M('SINE',M('MULTIPLY',M('ADD',U,W),1250.)),.10,1.0); h=N.new('ShaderNodeHueSaturation'); L.new(c,h.inputs['Color']); L.new(tw,h.inputs['Value']); L.new(h.outputs[0],o.inputs[0]); return g
m=bpy.data.materials['羊绒毯'].copy(); m.name='羊绒毯_透光'; nt=m.node_tree; N=nt.nodes; Lk=nt.links; pb=N['Principled BSDF']; pb.inputs['Sheen Weight'].default_value=.22; pb.inputs['Sheen Roughness'].default_value=.45; pb.inputs['Sheen Tint'].default_value=(1,.86,.7,1)
hs=N['Hue/Saturation/Value']; tint=N.new('ShaderNodeMix'); tint.data_type='RGBA'; tint.blend_type='MULTIPLY'; tint.inputs[0].default_value=1; Lk.new(hs.outputs[0],tint.inputs[6]); tint.inputs[7].default_value=(.42,.40,.41,1); Lk.new(tint.outputs[2],pb.inputs['Base Color'])
tc=N['Texture Coordinate']; mp=N.new('ShaderNodeMapping'); mp.vector_type='POINT'; mp.inputs['Location'].default_value=(-X0/(X1-X0),-Y0/(Y1-Y0),0); mp.inputs['Scale'].default_value=(1/(X1-X0),1/(Y1-Y0),1); gp=N.new('ShaderNodeNewGeometry'); Lk.new(gp.outputs['Position'],mp.inputs[0])
ig=N.new('ShaderNodeTexImage'); ig.image=img; ig.extension='CLIP'; Lk.new(mp.outputs[0],ig.inputs[0]);
gv=N.new('ShaderNodeValue'); gv.name='GLOW'; bw=N.new('ShaderNodeRGBToBW'); Lk.new(N['Image Texture'].outputs[0],bw.inputs[0]); mr=N.new('ShaderNodeMapRange'); mr.inputs[1].default_value=.05; mr.inputs[2].default_value=.6; mr.inputs[3].default_value=.55; mr.inputs[4].default_value=1.35; Lk.new(bw.outputs[0],mr.inputs[0])
mu=N.new('ShaderNodeMath'); mu.operation='MULTIPLY'; Lk.new(gv.outputs[0],mu.inputs[0]); Lk.new(mr.outputs[0],mu.inputs[1]); Lk.new(ig.outputs[0],pb.inputs['Emission Color']); Lk.new(mu.outputs[0],pb.inputs['Emission Strength'])
gv.outputs[0].default_value=0
uvn=N.new('ShaderNodeUVMap'); uvn.uv_map='UVMap'
def nz_(sc,det,stretch):
    q=N.new('ShaderNodeMapping'); q.inputs['Scale'].default_value=stretch; Lk.new(uvn.outputs[0],q.inputs[0]); z=N.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=sc; z.inputs['Detail'].default_value=det; z.inputs['Roughness'].default_value=.7; Lk.new(q.outputs[0],z.inputs['Vector']); return z.outputs[0]
fa_,fb_,cl_=nz_(420,4,(1,.35,1)),nz_(420,4,(.35,1,1)),nz_(14,5,(1,1,1))
ad_=N.new('ShaderNodeMath'); ad_.operation='ADD'; Lk.new(fa_,ad_.inputs[0]); Lk.new(fb_,ad_.inputs[1])
b1=N.new('ShaderNodeBump'); b1.inputs['Strength'].default_value=.55; b1.inputs['Distance'].default_value=.0022; Lk.new(ad_.outputs[0],b1.inputs['Height']); b2=N.new('ShaderNodeBump'); b2.inputs['Strength'].default_value=.12; b2.inputs['Distance'].default_value=.006; Lk.new(cl_,b2.inputs['Height']); Lk.new(b1.outputs[0],b2.inputs['Normal']); Lk.new(b2.outputs[0],pb.inputs['Normal'])
ma=N.new('ShaderNodeMapRange'); ma.inputs[1].default_value=.75; ma.inputs[2].default_value=1.25; ma.inputs[3].default_value=.72; ma.inputs[4].default_value=1.30; Lk.new(ad_.outputs[0],ma.inputs[0]); hv=N.new('ShaderNodeHueSaturation'); hv.inputs['Color'].default_value=(.085,.080,.080,1); WG=wool(); q=N.new('ShaderNodeGroup'); q.node_tree=WG; Lk.new(q.outputs[0],hv.inputs['Color']); Lk.new(ma.outputs[0],hv.inputs['Value']); Lk.new(hv.outputs[0],pb.inputs['Base Color'])
me.materials.append(m)
hm=bpy.data.materials.new('绒毛_羊绒'); hm.use_nodes=True; q=hm.node_tree; q.nodes.clear(); hb=q.nodes.new('ShaderNodeBsdfHairPrincipled'); hb.model='CHIANG'; hb.parametrization='COLOR'; hb.inputs['Color'].default_value=(.17,.155,.145,1); q_=q.nodes.new('ShaderNodeGroup'); q_.node_tree=WG; q.links.new(q_.outputs[0],hb.inputs['Color']); hb.inputs['Roughness'].default_value=.45; hb.inputs['Radial Roughness'].default_value=.6; ho=q.nodes.new('ShaderNodeOutputMaterial'); q.links.new(hb.outputs[0],ho.inputs[0]); me.materials.append(hm); P.material=2
g=gv.outputs[0]
for f,v in((1,0),(388,0),(390,2.6),(396,2.3),(399,2.7),(407,2.5),(411,.5),(413,0),(420,0)): g.default_value=v; g.keyframe_insert('default_value',frame=f)

for n_ in('书1','书2'): O[n_].location.y-=.015
bpy.context.view_layer.update(); TB=max((O['床头柜左台面'].matrix_world@V(b)).z for b in O['床头柜左台面'].bound_box); GX_,GY_,GZ=1.405,2.552,max((q.matrix_world@V(b)).z for q in O['书2'].children for b in q.bound_box)
import glasses
GR=glasses.build(pos={'whisky':(0,0),'coffee':(1.655-GX_,2.525-GY_),'soda':(1.285-GX_,2.835-GY_),'tooth':(1.735-GX_,2.865-GY_)}); GR.location=(GX_,GY_,GZ)
for k in('coffee','soda','tooth'): GR[k].location.z=TB-GZ
glasses.ripple(GR,[(KN[0],1.6),(KN[1],1.3),(KN[2],1.8)],end=420,speed=.62,amp=.6)
ld=bpy.data.lights.new('杯后光','AREA'); ld.shape='RECTANGLE'; ld.size=.16; ld.size_y=.42; ld.color=(1,.60,.26); lo=bpy.data.objects.new('杯后光',ld); col.link(lo); lo.location=(GX_-.55,GY_-.42,GZ+.30); lo.rotation_mode='QUATERNION'; lo.rotation_quaternion=(V((GX_,GY_,GZ+.04))-lo.location).to_track_quat('-Z','Y')
lo.visible_camera=False; lo.visible_glossy=False; lo.visible_diffuse=True
for f,v in((225,0),(262,.55),(322,.55),(350,0)): ld.energy=v; ld.keyframe_insert('energy',frame=f)
def ng(name):
    m=bpy.data.materials.new(name); m.use_nodes=True; m.node_tree.nodes.clear(); return m,m.node_tree.nodes,m.node_tree.links
def mth(op,a,b=0,c=0):
    q=N_.new('ShaderNodeMath'); q.operation=op
    for i,v in enumerate((a,b,c)):
        if isinstance(v,(int,float)): q.inputs[i].default_value=v
        else: L_.new(v,q.inputs[i])
    return q.outputs[0]

CX,CY,CP=.38,.14,.0006; cn=(int(CY/CP),int(CX/CP)); ca=np.zeros(cn)
for y0 in np.linspace(-.0405,.0405,2600):
    x_=-math.sqrt(.0406**2-y0*y0); d=np.array([1.,0]); p=np.array([x_,y0])
    def refr(d,n,e): c=-d@n; return e*d+(e*c-math.sqrt(max(0,1-e*e*(1-c*c))))*n
    d=refr(d,p/.0406,1/1.34); L0=-2*(p@d); p=p+d*L0; d=refr(d,-p/.0406,1.34) if 1-1.34**2*(1-(d@(p/.0406))**2)>0 else None
    if d is None: continue
    tt=np.arange(0,CX,CP*.7); qx=p[0]+d[0]*tt; qy=p[1]+d[1]*tt; i=((qx)/CP).astype(int); j=((qy+CY/2)/CP).astype(int); ok=(i>=0)&(i<cn[1])&(j>=0)&(j<cn[0]); np.add.at(ca,(j[ok],i[ok]),1)
ca=blur(ca/2600*.081/CP/1.4,1.3); ca=np.minimum(ca,14); xx_=np.arange(cn[1])*CP; ca*=np.exp(-xx_/.16)[None,:]
ci=bpy.data.images.new('CAUST',cn[1],cn[0],alpha=True,float_buffer=True); ci.colorspace_settings.name='Non-Color'; px=np.ones((*cn,4),np.float32); px[...,:3]=ca[...,None]; ci.pixels.foreach_set(px.ravel()); ci.pack()
cm,N_,L_=ng('焦散24'); o_=N_.new('ShaderNodeOutputMaterial'); em=N_.new('ShaderNodeEmission'); tb=N_.new('ShaderNodeBsdfTransparent'); ads=N_.new('ShaderNodeAddShader'); im=N_.new('ShaderNodeTexImage'); im.image=ci; im.extension='CLIP'; uv_=N_.new('ShaderNodeUVMap'); uv_.uv_map='UVMap'
nz1=N_.new('ShaderNodeTexNoise'); nz1.noise_dimensions='4D'; nz1.inputs['Scale'].default_value=16; vm=N_.new('ShaderNodeVectorMath'); vm.operation='MULTIPLY_ADD'; L_.new(nz1.outputs[1],vm.inputs[0]); L_.new(uv_.outputs[0],nz1.inputs['Vector']); L_.new(uv_.outputs[0],vm.inputs[2]); wob=N_.new('ShaderNodeValue'); L_.new(wob.outputs[0],vm.inputs[1]); L_.new(vm.outputs[0],im.inputs[0])
em.inputs[0].default_value=(1,.50,.18,1); L_.new(im.outputs[0],em.inputs[1]) if False else None; cs=N_.new('ShaderNodeRGBToBW'); L_.new(im.outputs[0],cs.inputs[0]); L_.new(mth('MULTIPLY',cs.outputs[0],.050),em.inputs[1]); L_.new(em.outputs[0],ads.inputs[0]); L_.new(tb.outputs[0],ads.inputs[1]); L_.new(ads.outputs[0],o_.inputs[0])
for f in range(1,421,2):
    a=.004+sum(.05*math.exp(-(f-k)/10) for k in KN if f>=k); wob.outputs[0].default_value=a; wob.outputs[0].keyframe_insert('default_value',frame=f); nz1.inputs['W'].default_value=f*.045; nz1.inputs['W'].keyframe_insert('default_value',frame=f)
for a_,b_,z_ in((0,.074,GZ),(.098,CX,TB)):
    q=bpy.data.meshes.new('焦散'); q.from_pydata([(a_,-CY/2,0),(b_,-CY/2,0),(b_,CY/2,0),(a_,CY/2,0)],[],[(0,1,2,3)]); u=q.uv_layers.new(name='UVMap')
    for i,c in enumerate(((a_/CX,0),(b_/CX,0),(b_/CX,1),(a_/CX,1))): u.data[i].uv=c
    q.materials.append(cm); o=bpy.data.objects.new('焦散',q); col.link(o); o.location=(GX_,GY_,z_+.0006); o.rotation_euler.z=math.radians(4); o.visible_shadow=False; o.visible_diffuse=False

for i in range(7):
    c=K.dup('薯片'); c.parent=None; k=rg.uniform(.12,.34); c.scale=(k,k,k); c.rotation_euler=(rg.uniform(-.3,.3),rg.uniform(-.3,.3),rg.uniform(0,6)); c.location=(rg.uniform(1.28,1.66),rg.uniform(2.495,2.68),TB+.004*k+.001); c.hide_render=c.location.x<1.52
FT=FE.build('short',near=True,seed=4); FT.rotation_mode='XYZ'; FT.location=(1.545,2.520,TB+.002); FT.rotation_euler=(.15,-.05,2.2)
for f in range(KN[0]-1,KN[-1]+10): d=sum(max(0,4*((f-k-.2)/6)*(1-(f-k-.2)/6)) for k in KN if 0<f-k<6); FT.location.z=TB+.002+.004*d; FT.rotation_euler.z=2.2+.10*sum(min(1,max(0,(f-k)/5)) for k in KN); FT.keyframe_insert('location',frame=f); FT.keyframe_insert('rotation_euler',frame=f)

with bpy.data.libraries.load(os.path.join(H,'..','..','hero','mints.blend'),link=False) as (a_,b_): b_.collections=['HERO_mints']
sc.collection.children.link(b_.collections[0]); MT=O['HERO_mints_ROOT']; MT.rotation_mode='XYZ'; MT.location=(1.424,2.672,GZ); MT.rotation_euler=(0,0,math.radians(-40))
kb_=O['mints_尾巴'].data.shape_keys.key_blocks
for f in range(KN[0]-1,KN[-1]+22):
    u,v_=0.,0.
    for k,g_ in zip(KN,(.26,.20,.32)):
        d=f-k-.6
        if d>0: u+=g_*math.exp(-d/3.6)*math.sin(d*1.9); v_+=.5*g_*math.exp(-d/3.0)*math.sin(d*2.5+.8)
    for nm,v in(('上下',u),('左右',v_*.6)): kb_[nm].value=v; kb_[nm].keyframe_insert('value',frame=f)

def top(x,y): return over(2*nf,x,y)+.006
def fly(x0,y0,x1,y1,t0,t1,h,k,seed):
    """render script"""
    k0=next((2*i+1 for i in range(nf) if over(2*i+1,x0,y0+.02)>.70 or over(2*i+1,x0,y0-.10)>.80),F(t0)); t0=max(.2,(k0-4)/30)
    r=random.Random(seed); o=feather(x0,y0,k,near=(k==1.3)); q0=o.rotation_quaternion.copy(); p0=o.location.copy(); z1=top(x1,y1); a=r.uniform(0,6.3); q1=Quaternion((0,0,1),a); f0,f1=F(t0),F(t1)
    for f in range(f0,f1+1,2):
        u=(f-f0)/(f1-f0); w=u*u*(3-2*u); up=min(1,u/.28); up=up*(2-up); dn=max(0,(u-.28)/.72)
        z=p0.z+h*up if u<.28 else (p0.z+h)*(1-dn)+z1*dn; s_=math.sin(u*9+seed)*.07*math.sin(math.pi*u)
        X_,Y_=p0.x*(1-w)+x1*w+s_,p0.y*(1-w)+y1*w+.6*s_; o.location=(X_,Y_,max(z+abs(s_)*.35,over(f,X_,Y_)+.02*min(1,8*u)*min(1,(1-u)*6)+.006)); rk=Euler((.7*math.cos(u*9+seed)*math.sin(math.pi*u),.5*math.sin(u*7+seed)*math.sin(math.pi*u),0)).to_quaternion(); o.rotation_quaternion=rk@q0.slerp(q1,w)
        o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f)
    return o
HX,HY=.78,2.25
FL=[(fly(.50,1.72,HX,HY,2.35,6.3,.34,1.3,3),HX,HY)]
for i,(x0,y0,x1,y1,t0,t1,h) in enumerate(((.10,1.55,.05,1.30,1.7,4.9,.30),(-.35,1.70,-.50,1.62,2.1,5.6,.26),(.72,1.45,.40,1.55,1.5,5.2,.22),(-.05,2.0,.18,1.95,2.9,6.8,.38),(.30,2.12,.52,2.02,3.2,7.4,.30),(-.6,2.05,-.30,2.1,3.3,6.1,.2))): FL.append((fly(x0,y0,x1,y1,t0,t1,h,1.15,11+i),x1,y1))
for i,(o,x,y) in enumerate(FL):
    z=o.location.z; r=math.hypot(x-KC[0],y-KC[1]); b=0; q0=o.rotation_quaternion.copy()
    for f in range(KN[0]-2,KN[-1]+16):
        s_=sum(max(0,(lambda d:4*d*(1-d))((f-k-.3)/9)) if 0<f-k-.3<9 else 0 for k in KN); lo=float(hop(f,np.array([r]))[0])*.020*math.exp(-(r/.42)**2)
        o.location.z=z+max(lo,0)+.045*s_*math.exp(-(r/.8)**2); tw=sum(1 for k in KN if f>k+9)*.5+.5*min(1,max(0,s_)); o.rotation_quaternion=Euler((.5*s_,.35*s_,.25*tw*(1 if i%2 else -1))).to_quaternion()@q0
        o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f)

GL=(GX_,GY_-.01,GZ+.050)
PTH=[(0,(1.95,1.06,1.10),(.62,1.62,.79),62,(.68,1.80,.80)),(1.7,(1.93,1.10,1.10),(.57,1.78,.80),62,(.68,1.90,.80)),(3.1,(1.90,1.20,1.10),(.44,2.05,.82),62,(.60,2.02,.82)),(4.6,(1.86,1.34,1.08),(.36,2.42,.85),62,(.62,2.40,.82)),(7.0,(1.88,1.62,1.05),(.30,2.56,.86),66,(.52,2.52,.86)),
     (9.0,(2.06,2.715,.935),(GX_-.05,GY_-.040,GZ+.070),85,GL),(10.7,(2.08,2.703,.938),(GX_-.05,GY_-.044,GZ+.071),83,GL),(12.0,(2.92,2.28,1.18),(.80,2.02,.80),62,(.95,2.0,.80)),(14,(4.45,1.66,1.98),(-.2,1.66,.90),52,(.75,1.78,.80))]
c=t.cam([(a,p,l,mm,8,fo) for a,p,l,mm,fo in PTH],shake=.55)
c.data.dof.aperture_ratio=1.33
def fst(tt,z): return float(np.interp(tt,[0,4.6,7,8.9,10.7,12,14],[4.0,4.0,4.0,9,9,4.5,4.0]))
for fc in K.fcs(c.data):
    if fc.data_path.endswith('aperture_fstop'):
        for k in fc.keyframe_points: v=fst((k.co.x-1)/30,0); k.co.y=v; k.handle_left.y=v; k.handle_right.y=v
t.dust((-1.6,.6,.80),(2.0,2.8,1.6),260,.0006)
t.subs(1.0,3.1)
import look
look.wear(.22,skip=('墙纸','床箱','丝绸','帘','毛巾','down','凳绒','棉','床笠','羊绒','绒毛','down','灯罩','枕','羽','外_','dust','尺','落日','焦散','日','天光','W24'))
look.haze(.007,box=((-3.25,-2.95,.02),(3.25,2.95,3.0)),color=(.93,.96,1))
look.lowkey(key=['太阳','台灯右','杯后光','光口_西'],fill=.10)
K.T.finish(t.camera)
