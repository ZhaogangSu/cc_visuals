"""render script"""
import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','lib'))
from kit07 import *
import text3d as T, look, numpy as np
N=480; sc=begin(N); sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=1.55; next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND').inputs[1].default_value=.035; next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND').inputs[0].default_value=(.050,.080,.125,1); O=D.objects; rng=np.random.default_rng(702); R=random.Random(702)

with D.libraries.load(os.path.join(ROOT,'sets','props_07-02.blend')) as (src,dst): dst.objects=['西装外套','酒瓶A','酒瓶B','酒瓶C']; dst.materials=['外套呢']
PR={o.name.split('.')[0]:o for o in dst.objects}; WOOL=dst.materials[0]
def put(name,loc,rz=0,scale=(1,1,1),parent=None,nm=None):
    o=PR[name].copy(); o.data=PR[name].data.copy() if nm else PR[name].data; o.name=nm or name; sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(0,0,rz); o.scale=scale; o.parent=parent; return o
SLAM=1.0; HIT=5.0; COAT=12.3; PING=[7.7,8.6,9.5,10.4,11.3]
fr=lambda t: int(round(F(t)))
linear=lambda o: [setattr(k,'interpolation','LINEAR') for c in fcurves(o) for k in c.keyframe_points]

piv=O['灯泡_摆轴']; W0=2*pi/BULB_PERIOD
def swing(t):
    x=.035*sin(W0*t); y=.02*sin(W0*t+1.1)
    for t0,ax,ay,tau in((SLAM+.03,.44,.13,4.2),(HIT+.03,.20,-.10,3.5),(COAT+.06,.06,.05,3.)):
        if t>t0: e=exp(-(t-t0)/tau); x+=ax*e*sin(W0*(t-t0)); y+=ay*e*sin(W0*(t-t0)+.5)-ay*e*.48*exp(-(t-t0)*8)
    return x,y
for f in range(0,N+2):
    piv.rotation_euler[0],piv.rotation_euler[1]=swing((f-1)/FPS)
    piv.keyframe_insert('rotation_euler',frame=f)
bulb=O['灯_裸灯泡'].data; bulb.color=BULB_COLOR; BW=46.
for o in O:
    if o.type=='LIGHT' and o.name!='灯_裸灯泡': o.data.energy=0; o.hide_render=True
PW_=[(0,1),(SLAM,1),(SLAM+.10,.42),(SLAM+.22,1.08),(SLAM+.36,.80),(SLAM+.52,1),(HIT,1),(HIT+.12,.45),(HIT+.24,1.06),(HIT+.40,.82),(HIT+.56,1)]
key(bulb,'energy',[(t,v*BW) for t,v in PW_]); be=bsdf(D.materials['裸灯泡'])['Emission Strength']; key(be,'default_value',[(t,v*v*26) for t,v in PW_])

key(O['地下室门_门轴'],'rotation_euler',[(0,radians(-50)),(.35,radians(-42)),(SLAM,0),(SLAM+.09,radians(-2.4)),(SLAM+.2,0),(SLAM+.27,radians(-.5)),(SLAM+.33,0)],idx=2)
for c in fcurves(O['地下室门_门轴']):
    for k in c.keyframe_points:
        if abs(k.co[0]-F(.35))<.1: k.interpolation='CUBIC'; k.easing='EASE_IN'

l=lamp('楼梯冷光','AREA',(3.02,5.35,1.95),0,(.62,.78,1),.16); l.rotation_euler=(Vector((2.75,2.6,.1))-l.location).to_track_quat('-Z','Y').to_euler(); l.visible_camera=False; key(l.data,'energy',[(0,95),(SLAM-.04,95),(SLAM+.04,0)])

def tube(name,P,r,m,par=None,n=10):
    cu=D.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=3; sp=cu.splines.new('NURBS'); sp.points.add(len(P)-1); sp.use_endpoint_u=True; sp.order_u=3
    for p,v in zip(sp.points,P): p.co=(*v,1)
    o=D.objects.new(name,cu); sc.collection.objects.link(o); cu.materials.append(m); o.parent=par; return o
hinge=O['地下室门_门轴']; iron2=mat('旧钥匙铁',(.16,.13,.10),.42,1,bump=.3,bscale=900,wear=.2); tagm=mat('旧纸牌',(.52,.42,.27),.9,bump=.3,bscale=500); cord=mat('细麻绳',(.34,.26,.16),.95)
ky=empty('钥匙',(.745,-.030,1.075),(0,0,0),hinge); tube('钥匙杆',[(0,.012,0),(0,-.010,0),(0,-.022,0)],.0026,iron2,ky)
tube('钥匙环',[(.0105*sin(a)*(.8 if cos(a)<0 else 1),-.032-.0115*cos(a),0) for a in [i*2*pi/20 for i in range(21)]],.0019,iron2,ky)
tg=empty('纸牌轴',(0,-.040,-.002),(0,0,0),ky); tube('麻绳',[(0,0,0),(.0015,.0012,-.012),(-.001,.0006,-.028),(0,0,-.040)],.0006,cord,tg)
bm=bmesh.new(); W_,H_=.026,.046; V_=[(-W_/2,-H_),(W_/2,-H_),(W_/2,-.008),(W_/2-.007,0),(-W_/2+.007,0),(-W_/2,-.008)]; bm.faces.new([bm.verts.new((x,.0012*sin(z*70),z-.036)) for x,z in V_]); me=D.meshes.new('纸牌'); bm.to_mesh(me); bm.free(); o=D.objects.new('纸牌',me); sc.collection.objects.link(o); me.materials.append(tagm); o.parent=tg; md=o.modifiers.new('厚','SOLIDIFY'); md.thickness=.0007
for f in range(1,fr(8)):
    t=(f-1)/FPS-SLAM; e=exp(-t*.8) if t>0 else 0
    tg.rotation_euler=(-.55*e*sin(max(0,t)*13.2)+(.30*smooth((t+.65)/.6) if t<=0 else 0),.38*e*sin(max(0,t)*11.1+.8)-.38*sin(.8)*exp(-max(0,t)*9)*(t>0),.5*e*sin(max(0,t)*5.)); tg.keyframe_insert('rotation_euler',frame=f)
    ky.rotation_euler=(0,.16*e*e*sin(max(0,t)*47),0); ky.keyframe_insert('rotation_euler',frame=f)

for o in O:
    if o.name.startswith('wooden_broom') and o.parent is None:
        r_=o.rotation_euler.copy()
        for f in range(fr(SLAM)-1,fr(SLAM)+24): t=(f-1)/FPS-SLAM; o.rotation_euler=(r_.x,r_.y+(.018*exp(-t*6)*sin(t*38) if t>0 else 0),r_.z); o.keyframe_insert('rotation_euler',frame=f)

CX,CY=3.02,1.0; me=O['楼板底'].data=O['楼板底'].data.copy(); Mb=O['楼板底'].matrix_world; bm=bmesh.new(); bm.from_mesh(me); g_=[]
for a,n_ in((2.84,(1,0,0)),(3.22,(1,0,0)),(CY-.12,(0,1,0)),(CY+.12,(0,1,0))): bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(a,a,0) if 0 else ((a,0,0) if n_[0] else (0,a,0)),plane_no=n_)
bmesh.ops.delete(bm,geom=[f for f in bm.faces if 2.84<(Mb@f.calc_center_median()).x<3.22 and CY-.12<(Mb@f.calc_center_median()).y<CY+.12],context='FACES'); bm.to_mesh(me); bm.free()
for o in O:
    if o.type in('MESH','CURVE') and ('蛛网' in o.name or '垂丝' in o.name):
        c=sum((o.matrix_world@Vector(q) for q in o.bound_box),Vector())/8
        if (c.xy-Vector((CX,CY))).length<.35: o.hide_render=True

for o in O:
    if o.name.startswith('wooden_broom') and o.parent is None: vis(o,None,12.0); o.hide_render=False; o.keyframe_insert('hide_render',frame=1)

dm=mat('落灰',(.62,.52,.38),.95); bsdf(dm)['Emission Color'].default_value=(1,.75,.45,1)
def dust(name,T0,ts,P,size,m=dm,t_end=None):
    """render script"""
    n=P.shape[1]; s=size*rng.uniform(.4,1.6,(n,1,1))*np.array([[1,.2,0],[-.6,.8,.1],[-.3,-.7,.6],[0,0,-.9]])[None]*rng.uniform(.6,1.4,(n,4,3)); V=(P[:,:,None,:]+s[None]).reshape(len(ts),-1,3)
    b=np.arange(n)[:,None,None]*4; fc=(b+np.array([[0,1,2],[0,3,1],[1,3,2],[2,3,0]])[None]).reshape(-1,3)
    me=D.meshes.new(name); me.from_pydata(V[0].tolist(),[],fc.tolist()); me.materials.append(m); o=D.objects.new(name,me); sc.collection.objects.link(o); o.shape_key_add(name='0')
    for k in range(1,len(ts)):
        q=o.shape_key_add(name=str(k)); q.data.foreach_set('co',V[k].astype('f').ravel())
        for j in(k-1,k,k+1):
            if j<len(ts): q.value=float(j==k); q.keyframe_insert('value',frame=F(ts[j]))
    for c in fcurves(me.shape_keys):
        for kp in c.keyframe_points: kp.interpolation='LINEAR'
    if T0 is not None: vis(o,T0,t_end)
    return o
def fall(p,v,ts,drag=3.,g=9.8,floor=.004,sw=.05):
    """render script"""
    n=len(p); vt=g/(drag*rng.uniform(.7,3.2,(n,1))); d=g/vt; ph=rng.uniform(0,6,(n,3)); OUT=[]
    for t in ts:
        t=t-ts[0]; e=(1-np.exp(-d*t))/d; q=p+v*e; q[:,2]-=(vt[:,0]*(t-e[:,0])); q[:,:2]+=sw*(np.sin(ph[:,:2]+t*1.7)-np.sin(ph[:,:2]))*min(1,t); q[:,2]=np.maximum(q[:,2],floor+ph[:,0]*.0004); OUT.append(q)
    return np.array(OUT)
U=lambda a,b,n: rng.uniform(a,b,n)
steps=lambda a,b,n: [a+(b-a)*(i/(n-1))**1.4 for i in range(n)]
n=420; ts=steps(.2,2.6,12); dust('缝口灰',.0,ts,fall(np.stack([U(2.86,3.20,n),U(1.12,1.55,n),U(2.05,2.16,n)],1),np.stack([U(-.1,.1,n),U(-.1,.1,n),U(-.3,0,n)],1),ts,5),.0016,t_end=3.2)
n=2200; ts=steps(SLAM,4.4,14); jx=.28+.5*rng.integers(3,9,n)+U(-.04,.04,n); dust('梁上落灰',SLAM,ts,fall(np.stack([jx,U(1.9,4.15,n),U(2.0,2.12,n)],1),np.stack([U(-.25,.25,n),U(-.3,.1,n),U(-.2,.1,n)],1),ts,4),.0015,t_end=5.2)
n=500; ts=[0,4,8,12,16.1]; b=np.stack([U(1.5,4.4,n),U(1.4,4.0,n),U(.3,2.,n)],1); dust('浮灰',None,ts,np.array([b+np.stack([.12*np.sin(t*.35+b[:,1]*9),.10*np.cos(t*.3+b[:,0]*7),-.012*t+.04*np.sin(t*.5+b[:,0]*5)],1) for t in ts]),.0007)
def burst(name,t0,cx,cy,w,h,n,z=.01,sp=1.5):
    s=U(0,4,n); a=np.where(s<1,U(-w,w,n),np.where(s<2,w,np.where(s<3,U(-w,w,n),-w))); b_=np.where(s<1,-h,np.where(s<2,U(-h,h,n),np.where(s<3,h,U(-h,h,n)))); d=np.stack([a/w,b_/h],1); k=U(.25,1,n)*sp
    ts=steps(t0,t0+1.9,11); dust(name,t0,ts,fall(np.stack([cx+a,cy+b_,np.full(n,z)],1),np.stack([d[:,0]*k+U(-.3,.3,n),d[:,1]*k+U(-.3,.3,n),U(.2,1.6,n)*sp*.75],1),ts,3.2),.0021)

HC=Vector((1.865,3.135)); TOPZ=.914
AX=Vector((.7071,.7071)); BY=Vector((-.7071,.7071)); C0=Vector((1.80,3.22)); FV=Vector((-.30,-.954)); RV=Vector((-.954,.30)); SP=lambda a,b,z=0: Vector((*(C0+RV*a+FV*b),z))
HC=SP(.035,-.060).xy
top=O['纸箱_cards.022']; bpy.context.view_layer.update(); LID=[top]+[o for o in top.children if o.type=='MESH']
UPZ=max((top.matrix_world@v.co).z for v in top.data.vertices)
FA=[a*2*pi/7+q for a,q in zip(range(7),(.1,-.22,.2,.05,-.15,.24,-.08))]
def dent(p,k,bulge):
    q=p.copy(); d=(p.xy-HC); rr=d.length; a=math.atan2(d.y,d.x)
    if p.z>UPZ-.05:
        w=smooth((p.z-UPZ+.05)/.03); c_=min(abs((a-f+pi)%(2*pi)-pi) for f in FA); fac=1-.30*min(1,c_/.42); R0=.115*fac+.012*sin(a*3+1)
        z_=max(0,1-rr/R0)**.85; lip=max(0,1-abs(rr-R0*1.10)/.026)*(.4+.6*(c_>.25)); q.z-=w*k*(z_+.16*max(0,1-rr/.24)-.10*lip); q.x-=d.x*z_*.06*w; q.y-=d.y*z_*.06*w
    zz=(p.z-.61)/(UPZ-.61); n=(p.xy-C0); L_=max(n.length,.05); h_=.70+.10*sin(a*3)+.05*sin(a*7+1); b=bulge*(max(0,1-abs(zz-h_)/.10)-.55*max(0,1-abs(zz-h_+.16)/.09)); q.x+=n.x/L_*b; q.y+=n.y/L_*b
    return q
for o in LID:
    o.data=o.data.copy(); M=o.matrix_world.copy(); Mi=M.inverted(); bm=bmesh.new(); bm.from_mesh(o.data)
    for _ in range(4):
        E_=[e for e in bm.edges if (M@e.verts[0].co-M@e.verts[1].co).length>.010 and all((M@v.co).z>UPZ-.06 for v in e.verts) and ((M@e.verts[0].co).xy-HC).length<.26]
        if E_: bmesh.ops.subdivide_edges(bm,edges=E_,cuts=1,use_grid_fill=True)
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4]); bm.to_mesh(o.data); bm.free(); o.shape_key_add(name='0')
    for nm_,k,b in(('凹',.056,.006),('留',.046,.0045)):
        q=o.shape_key_add(name=nm_)
        for i,v in enumerate(o.data.vertices): q.data[i].co=Mi@dent(M@v.co,k,b)
        key(q,'value',[(0,0),(HIT-.034,0),(HIT+.03,1),(HIT+.10,.35),(HIT+.17,0)] if nm_=='凹' else [(0,0),(HIT+.03,0),(HIT+.10,.65),(HIT+.17,1)])

for nme,am in(('纸箱_cards.021',.3),('纸箱_whisky.025',.7),('纸箱_cards.022',1.)):
    o=O[nme]; b=o.location.copy(); r0=o.rotation_euler.copy()
    for f in range(fr(HIT)-1,fr(HIT)+26):
        t=(f-1)/FPS-HIT; e=exp(-t*8)*sin(t*42) if t>0 else 0; st=smooth(t/.12); o.location=b+Vector((-.010*st*am+.004*e*am,.007*st*am,-.004*st*am*abs(e))); o.rotation_euler=(r0.x+.012*e*am,r0.y-.010*e*am,r0.z+.02*st*am+.008*e*am); o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_euler',frame=f)
def lathe(name,P,m,n=64,par=None,wob=None):
    V=[(((rr+(wob(2*pi*i/n,z) if wob else 0))*cos(2*pi*i/n)),((rr+(wob(2*pi*i/n,z) if wob else 0))*sin(2*pi*i/n)),z) for rr,z in P for i in range(n)]
    return meshobj(name,V,[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(P)-1) for i in range(n)],m,True,par)
def surface(name,R_,z,m,par,lam,amp,edge,nr=56,na=64):
    """render script"""
    V=[(0,0,z)]+[(R_*j/nr*cos(2*pi*i/na),R_*j/nr*sin(2*pi*i/na),z) for j in range(1,nr+1) for i in range(na)]
    Fq=[(0,1+i,1+(i+1)%na) for i in range(na)]+[(1+(j-1)*na+i,1+j*na+i,1+j*na+(i+1)%na,1+(j-1)*na+(i+1)%na) for j in range(1,nr) for i in range(na)]
    o=meshobj(name,V,Fq,m,True,par); o.shape_key_add(name='0')
    for nm_,fn in(('c',cos),('s',sin)):
        q=o.shape_key_add(name=nm_); q.slider_min=-1
        for i,v in enumerate(o.data.vertices): rr=v.co.xy.length; q.data[i].co=v.co+Vector((0,0,amp*fn(2*pi/lam*rr)*(.45+.55*exp(-rr/(R_*.5)))*(1-smooth((rr-R_*.9)/(R_*.1))*.7)))
    q=o.shape_key_add(name='歪'); q.slider_min=-1
    for i,v in enumerate(o.data.vertices): q.data[i].co=v.co+Vector((0,0,v.co.x*edge+.25*edge*v.co.y))
    return o
def ripple(o,ts_,A,hz,tilt=None):
    kb=o.data.shape_keys.key_blocks
    for f in range(fr(ts_[0]),fr(ts_[1])+1):
        t=(f-1)/FPS; a=min(1,A(t)); w=2*pi*hz*t
        for n_,v in(('c',a*cos(w)),('s',a*sin(w)),('歪',tilt(t) if tilt else 0)): kb[n_].value=v; kb[n_].keyframe_insert('value',frame=f)
gl=D.materials.new('厚玻璃'); I=bsdf(gl); I['Base Color'].default_value=(.97,.985,.98,1); I['Roughness'].default_value=.015; I['Transmission Weight'].default_value=1; I['IOR'].default_value=1.5
wk=D.materials.new('玻璃杯里的酒'); I=bsdf(wk); I['Base Color'].default_value=(.90,.52,.16,1); I['Roughness'].default_value=0; I['Transmission Weight'].default_value=1; I['IOR'].default_value=1.36
def glass(loc,fill,nm_):
    g=empty(nm_,loc); lathe('杯壁',[(.0004,.0022),(.026,.0020),(.031,.0),(.0345,.0012),(.0368,.005),(.0385,.030),(.0405,.080),(.0408,.0905),(.0402,.0922),(.0392,.0918),(.0386,.088),(.0368,.030),(.0345,.0175),(.030,.0145),(.0004,.0138)],gl,72,g)
    r1=lambda z: .0345+(z-.0175)/(.030-.0175)*(.0368-.0345) if z<.03 else .0368+(z-.03)/.058*.0018
    lathe('酒身',[(.0004,.0143),(.0298,.0149),(.0343,.0180)]+[(r1(z)-.0002,z) for z in(.022,.026,.03,fill)],wk,72,g); o=surface('酒面',r1(fill)-.0002,fill,wk,g,.0125,.0013,.16); return g,o
TZ=UPZ-.0012
g1,q1=glass(SP(-.100,.000,TZ),.040,'杯一'); g2,q2=glass(SP(.158,.010,TZ),.024,'杯二')
bt=[]
for i,(n_,a,b_,rz) in enumerate((('酒瓶B',.100,.078,2.2),('酒瓶A',.010,.128,2.9),('酒瓶C',-.078,.112,.9))): g=empty('瓶%d'%i,SP(a,b_,TZ),(0,0,rz)); put(n_,(0,0,0),0,parent=g); bt.append(g)
JUMP=[(bt[0],.62,1),(bt[1],.58,2),(bt[2],.44,5),(g1,.74,3),(g2,.55,4)]
for o in(q1,q2): ripple(o,(SLAM,7),lambda t: .75*exp(-(t-SLAM)*.75)+.10*noise.noise(Vector((t*2,1,1)))**2+(1.0*exp(-(t-HIT)*2.2) if t>=HIT else 0),3.0,lambda t: (.9*exp(-(t-HIT)*2.4)*sin((t-HIT)*17) if t>=HIT else .25*exp(-(t-SLAM)*1.2)*sin((t-SLAM)*17)))

dq=[]
for i in range(16):
    a=R.uniform(0,2*pi); v=Vector((cos(a)*R.uniform(.12,.42),sin(a)*R.uniform(.12,.42),R.uniform(.75,1.45))); p0=g1.location+Vector((cos(a)*.02,sin(a)*.02,.075)); rr=R.uniform(.0009,.0024); bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=2,radius=rr); me=D.meshes.new('酒滴'); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.materials.append(wk); o=D.objects.new('酒滴',me); sc.collection.objects.link(o)
    for f in range(fr(HIT)+1,fr(HIT)+22):
        t=(f-1)/FPS-HIT-.03; p=p0+v*t-Vector((0,0,4.9*t*t)); land=(p.xy-C0).length<.19 and p.z<TZ+rr*.4
        if land: o.location=(p.x,p.y,TZ+rr*.25); o.scale=(1.6,1.6,.4); o.keyframe_insert('location',frame=f); o.keyframe_insert('scale',frame=f); break
        o.location=p; o.scale=(1,1,1); o.keyframe_insert('location',frame=f); o.keyframe_insert('scale',frame=f)
    vis(o,HIT+.04)
def rattle(g,v0,sd,T_,amp,rest=(0,0,0),drop=0):
    """render script"""
    b=g.location.copy(); z0=g.rotation_euler.z; q=random.Random(sd); a=q.uniform(0,6); f0=q.uniform(7,10)
    for f in range(fr(T_)-1,fr(T_)+40):
        t=(f-1)/FPS-T_-.02; h=0
        if t>0:
            u=t; v=v0; T2=v/4.9
            while u>T2 and v>.05: u-=T2; v*=.42; T2=v/4.9
            h=max(0,v*u-4.9*u*u) if v>.05 else 0
        e=amp*exp(-max(0,t)*3.6)*sin(max(0,t)*2*pi*f0); k=smooth(t/.25); k2=smooth(t/.34)+.10*exp(-max(0,t)*5)*sin(max(0,t)*30)*(t>0)
        g.location=b+Vector((.010*k*cos(a)*amp/.09,.010*k*sin(a)*amp/.09,h+abs(e)*.030-drop*k2)); g.rotation_euler=(e*cos(a)+rest[0]*k2,e*sin(a)+rest[1]*k2,z0+.25*k*amp/.09+e*.5+rest[2]*k2); g.keyframe_insert('location',frame=f); g.keyframe_insert('rotation_euler',frame=f)
for g,v0,sd in JUMP:
    if g is bt[0]:
        d=(HC-g.location.xy).normalized()*.0+(bt[1].location.xy-g.location.xy).normalized(); th=.155; e_=Matrix.Rotation(th,3,Vector((-d.y,d.x,0))).to_euler(); rattle(g,v0,sd,HIT,.10,(e_.x,e_.y,0),.004)
    else: rattle(g,v0,sd,HIT,.10)
burst('箱上扬灰',HIT,HC.x,HC.y,.08,.08,620,z=UPZ+.008,sp=.6)
n=500; ts=steps(HIT+.05,HIT+2.4,10); jx=.28+.5*rng.integers(1,6,n)+U(-.04,.04,n); dust('梁上又落灰',HIT+.05,ts,fall(np.stack([jx,U(2.4,4.1,n),U(2.0,2.12,n)],1),np.stack([U(-.2,.2,n),U(-.2,.2,n),U(-.2,.1,n)],1),ts,4),.0013,t_end=8)

w_=O['依云水箱_Sal坐']; bpy.context.view_layer.update(); W_top=max((w_.matrix_world@v.co).z for v in w_.data.vertices if (((w_.matrix_world@v.co).xy-Vector((2.10,2.84))).length<.12))
BX=Vector((2.095,2.862,W_top)); QV=Matrix.Rotation(-pi/2,4,'Z')
import phones07
ph=phones07.phone('sal',pings=PING,loc=BX+Vector((0,0,.0394*sin(radians(62))+.0052)),rot=(radians(62),0,-pi/2+radians(5)),light=.012)
OUTW=lambda x,y,z=0: BX+QV@Vector((x,y,z))

hk=mat('湿手帕',(.62,.62,.60),.42,sss=.08,bump=.35,bscale=1400); nt=hk.node_tree; I=bsdf(hk); nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=16; rp=nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position=.42; rp.color_ramp.elements[1].position=.60; rp.color_ramp.elements[0].color=(.30,.31,.31,1); rp.color_ramp.elements[1].color=(.74,.73,.69,1); tc=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'],nz.inputs['Vector']); nt.links.new(nz.outputs[0],rp.inputs[0]); nt.links.new(rp.outputs[0],I['Base Color']); I['Coat Weight'].default_value=.25; I['Coat Roughness'].default_value=.2
G=90; V=[]
for j in range(G):
    for i in range(G):
        a=(i/(G-1)-.5)*2; b=(j/(G-1)-.5)*2; r=math.hypot(a,b); th=math.atan2(b,a); f1=noise.noise(Vector((a*1.7,b*1.7,3.1))); f2=noise.noise(Vector((a*3.9+f1,b*3.9,7.7)))
        c=.55+.45*r; x=a*.125*c+.010*f1; yy=b*.075*c+.010*f2
        z=.046*max(0,1-r*.95)**.8+.013*abs(sin(th*4.5+3*f1+r*4))*min(1,r*2)*(1.25-min(1.2,r))+.012*abs(f2)+.002
        V.append((x,yy,max(.0012,z)))
hko=meshobj('湿手帕',V,[(j*G+i,j*G+i+1,(j+1)*G+i+1,(j+1)*G+i) for j in range(G-1) for i in range(G-1)],hk,True); hko.location=OUTW(-.045,.074,.0005); hko.rotation_euler=(0,0,.75-pi/2); md=hko.modifiers.new('厚','SOLIDIFY'); md.thickness=.0012; md=hko.modifiers.new('细','SUBSURF'); md.levels=md.render_levels=1
wetm=mat('洇湿',(.05,.035,.022),.18); w_=meshobj('洇湿',[(.13*(1+.18*sin(3*a+1)+.08*sin(7*a))*cos(a),.085*(1+.2*sin(2*a)+.07*sin(9*a))*sin(a),0) for a in [i*2*pi/60 for i in range(60)]],[tuple(range(60))],wetm); w_.location=OUTW(-.035,.050,.0006); bsdf(wetm)['Alpha'].default_value=.6

pet=D.materials.new('瓶塑料'); I=bsdf(pet); I['Base Color'].default_value=(.93,.97,1,1); I['Roughness'].default_value=.04; I['Transmission Weight'].default_value=1; I['IOR'].default_value=1.12
WB=Vector((2.105,2.738,W_top+.0004)); wb=empty('水瓶',WB); RW=.0325; LV=.066
rib=lambda z: .0012*sin(z*330) if .02<z<.10 else 0
prof=[(.004,.004),(.022,.001),(.030,.003),(RW,.010)]+[(RW+rib(z),z) for z in [.014+.0022*i for i in range(42)]]+[(RW,.112),(.030,.124),(.022,.140),(.0145,.150),(.0125,.153),(.0125,.170),(.0135,.171),(.0135,.173),(.0118,.173)]
lathe('瓶身',prof,pet,par=wb); lathe('瓶口环',[(.0128,.152),(.0150,.152),(.0150,.155),(.0128,.155)],mat('蓝盖',(.10,.22,.52),.35),par=wb)
cap=lathe('瓶盖',[(.0003,.0),(.0143,.0),(.0145,.0004),(.0145,.0110),(.0135,.0124),(.0003,.0125)],D.materials['蓝盖'],72,None,lambda a,z: .00035*(1 if sin(a*36)>0 else -1) if .0002<z<.0115 else 0); cap.data.shade_flat(); cap.location=(1.995,2.772,W_top+.0003)
wat=D.materials.new('瓶里水'); I=bsdf(wat); I['Base Color'].default_value=(.82,.93,.97,1); I['Roughness'].default_value=.0; I['Transmission Weight'].default_value=1; I['IOR'].default_value=1.33
WR=RW-.0016; lathe('瓶里水',[(.0004,.005),(.028,.0045),(WR,.012),(WR,LV)],wat,64,wb); ws=surface('水面',WR,LV,wat,wb,.0082,.0012,.12)
tremor=lambda t: (.55+.45*noise.noise(Vector((t*1.7,3.3,0))))*smooth((t-5.0)/.4)+1.3*sum(exp(-(t-p)*4) for p in PING if t>=p)*.6
ripple(ws,(HIT,13),lambda t: tremor(t)*.8,3.1,lambda t: .8*exp(-(t-HIT)*2.5)*sin((t-HIT)*18))

b=ph.location.copy(); r0=ph.rotation_euler.copy()
for f in range(fr(HIT)-1,fr(13)):
    t=(f-1)/FPS; q=[noise.noise(Vector((t*13.,i*7.7,1.))) for i in range(6)]; bz=sum(exp(-(t-p)*9) for p in PING if t>=p); a=.55*tremor(t)+.9*bz; hop=.018*exp(-(t-HIT)*7)*abs(sin((t-HIT)*22)) if t>=HIT else 0
    ph.location=b+Vector((q[0]*.0011*a+.0004*bz*(-1)**f,q[1]*.0006*a,abs(q[2])*.0008*a+hop)); ph.rotation_euler=(r0.x+q[3]*.010*a-hop*2,r0.y+q[4]*.009*a,r0.z+q[5]*.013*a); ph.keyframe_insert('location',frame=f); ph.keyframe_insert('rotation_euler',frame=f)
rattle(wb,.35,9,HIT,.05)

def nz_(a,b,c=0.): return noise.noise(Vector((a,b,c)))
jk=PR['西装外套']; sc.collection.objects.link(jk); jk.name='外套_甩'; b0=jk.location.copy(); J0,J1=COAT-.36,COAT+.06
KB=jk.data.shape_keys.key_blocks; SF=[int(k.name[1:4]) for k in KB if k.name!='落定' ]; TT=[J1+(f-SF[0])/24. for f in SF]+[J1+5.2]
for n_,f in enumerate(SF):
    ks=[(TT[n_-1],0.)] if n_ else [(0,1.)]; ks+=[(TT[n_],1.),(TT[n_+1],0.)]; key(KB['落%03d'%f],'value',ks,interp='LINEAR')
for f in range(fr(J0)-1,fr(J1)+3):
    t=(f-1)/FPS; k=min(1,max(0,(t-J0)/(J1-J0))); s=(1-k)**1.25
    jk.location=b0+Vector((-1.2*s,.35*s,.30*s+.26*sin(pi*k)*(k<1))); jk.rotation_euler=(.9*s*s,.8*s,.8*s); jk.keyframe_insert('location',frame=f); jk.keyframe_insert('rotation_euler',frame=f)
a_=np.empty(len(jk.data.vertices)*3,np.float32); KB[0].data.foreach_get('co',a_); a_=a_.reshape(-1,3); CUF=b0+Vector(a_[a_[:,2].argmin()].tolist())-Vector((0,0,.002))
btn=mat('牛角扣',(.045,.028,.018),.22,coat=.5)
O['外套_水池'].hide_render=True; O['外套_水池'].hide_viewport=True
for o in O:
    if '抹布' in o.name and o.type=='MESH' and abs(sum((o.matrix_world@Vector(q)).x for q in o.bound_box)/8-4.12)<.15: o.hide_render=o.hide_viewport=True
vis(jk,J0)

n=260; ts=steps(COAT+.05,COAT+2,10); dust('外套抖灰',COAT+.05,ts,fall(np.stack([U(4.00,4.08,n),U(2.72,3.46,n),U(.5,.86,n)],1),np.stack([U(-.7,-.05,n),U(-.3,.3,n),U(-.1,.5,n)],1),ts,4),.0010)

wd=D.materials['湿地']; wf=D.materials['水晶杯'] if '水晶杯' in D.materials else wd; DROPS=[13.9,14.75,15.42]
pud=surface('滴水的水洼',.115,0,wd,None,.021,.0016,0); pud.location=(CUF.x,CUF.y,.0062)
ripple(pud,(13.5,16.05),lambda t: sum(min(1,(t-d-.21)*14)*exp(-(t-d-.21)*3.2) for d in DROPS if t>d+.21),4.2)
for d in DROPS:
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=3,radius=.0030); me=D.meshes.new('袖口水滴'); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.materials.append(wf); o=D.objects.new('袖口水滴',me); sc.collection.objects.link(o)
    for f in range(fr(d-.7),fr(d+.24)+1):
        t=(f-1)/FPS-d; g_=smooth((t+.7)/.7)
        o.location=CUF-Vector((0,0,.004*g_+(4.9*t*t if t>0 else 0))); q=.35+.65*g_; o.scale=(q,q,q*(1+.35*g_+(.5 if t>.02 else 0))); o.keyframe_insert('location',frame=f); o.keyframe_insert('scale',frame=f)
    vis(o,d-.7,d+.22)

for i in range(34):
    a=R.uniform(0,2*pi); rr=R.uniform(.036,.095)*(1 if R.random()<.7 else 1.25); c=Vector((WB.x+cos(a)*rr,WB.y+sin(a)*rr*.8,W_top+.0003)); l_=c.xy-Vector((2.12,2.85))
    if abs(l_.x+l_.y)/1.414>.195 or abs(l_.x-l_.y)/1.414>.145 or abs(c.y-BX.y)<.078 and abs(c.x-BX.x)<.03: continue
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=3,radius=1); k=R.uniform(.0010,.0036)
    for v in bm.verts: v.co.x*=1+.25*noise.noise(v.co*1.3+Vector((i,0,0))); v.co.z=max(0,v.co.z)*.45
    me=D.meshes.new('水珠'); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.materials.append(wat); o=D.objects.new('水珠',me); sc.collection.objects.link(o); o.location=c; o.scale=(k*R.uniform(.9,1.5),k,k*R.uniform(.7,1.1)); o.rotation_euler=(0,0,R.random()*6)
n_=72; V=[(rr*(1+.04*sin(5*a+j)+.05*nz_(cos(a)*2,sin(a)*2,j))*cos(a),rr*(1+.05*nz_(cos(a)*2,sin(a)*2,j+4))*sin(a),0) for j,rr in enumerate((.0295,.0365)) for a in [i*2*pi/n_ for i in range(n_)]]
o=meshobj('瓶底水印',V,[(i,(i+1)%n_,n_+(i+1)%n_,n_+i) for i in range(n_) if i%n_<58],wetm); o.location=(WB.x-.012,WB.y+.016,W_top+.0002)

CUTS=[78,129,201,360]
SEG=[
 dict(P=[(0,(CX,CY,2.62)),(.27,(CX,CY,2.50)),(.62,(CX,CY+.01,1.98)),(.98,(CX,CY+.03,1.66)),(1.6,(CX+.01,CY+.10,1.56)),(2.6,(CX+.03,CY+.20,1.52))],K=[(0,(2.93,4.2,1.72)),(.27,(2.93,4.2,1.66)),(.62,(2.93,4.2,1.42)),(.98,(2.93,4.2,1.30)),(2.6,(2.95,4.2,1.27))],L=[(0,50),(2.6,54)],F=[(0,(2.93,4.2,1.2))],S=4.),
 dict(P=[(2.6,(3.80,3.20,.985)),(4.3,(3.735,3.29,1.000))],K=[(2.6,(3.325,4.17,1.040)),(4.3,(3.335,4.17,1.030))],L=[(2.6,76),(4.3,80)],F=[(2.6,(3.34,4.15,1.02))],S=4.5),
 dict(P=[(4.3,(2.070,4.03,1.170)),(5.0,(2.060,4.00,1.160)),(6.7,(2.015,3.93,1.130))],K=[(4.3,(1.805,3.22,.965)),(6.7,(1.800,3.22,.950))],L=[(4.3,58),(6.7,61)],F=[(4.3,tuple(SP(-.02,-.01,.95)))],S=5.6),
 dict(P=[(6.7,(1.540,2.785,.615)),(9.5,(1.590,2.792,.598)),(12.0,(1.650,2.800,.575))],K=[(6.7,(2.095,2.825,.386)),(12.0,(2.095,2.828,.384))],L=[(6.7,60),(12.0,63)],F=[(6.7,(2.082,2.84,.385))],S=5.6),
 dict(P=[(12.0,(3.62,3.86,.90)),(13.4,(3.63,3.835,.84)),(14.6,(3.65,3.79,.58)),(15.4,(3.66,3.76,.38)),(16.05,(3.665,3.745,.29))],K=[(12.0,(4.075,3.10,.70)),(13.4,(4.065,3.13,.62)),(14.6,(4.04,3.18,.32)),(15.4,(CUF.x+.005,CUF.y,.09)),(16.05,(CUF.x,CUF.y,.04))],L=[(12.0,62),(16.,70)],F=[(12.0,(4.03,3.17,.66)),(13.6,(4.02,3.18,.56)),(15.0,(CUF.x,CUF.y,.22)),(16.05,(CUF.x,CUF.y,.02))],S=5.)]
def seg(f): return SEG[sum(f>c for c in CUTS)]
T_=[(f-1)/FPS for f in range(-1,N+4)]; g_=lambda k:[(t,(path(seg(round(F(t)))[k],t) if isinstance(seg(round(F(t)))[k],list) else seg(round(F(t)))[k])) for t in T_]; tup=lambda q:[(t,tuple(v)) for t,v in q]
cam=camera(N,tup(g_('P')),tup(g_('K')),g_('L'),g_('S'),tup(g_('F')),hand=.4,seed=2,sway=(.005,.28),bumps=((SLAM,.30),(HIT,.35),(COAT+.05,.12)))
for d_ in(cam,cam.data):
    for fc in fcurves(d_):
        for a in CUTS:
            v=fc.evaluate(a+1); u=fc.evaluate(a); n=fc.keyframe_points.insert(a+.5,v); n.interpolation='LINEAR'; n=fc.keyframe_points.insert(a,u); n.interpolation='CONSTANT'
blk=D.materials.new('黑'); blk.node_tree.nodes.clear(); e_=blk.node_tree.nodes.new('ShaderNodeEmission'); e_.inputs[0].default_value=(0,0,0,1); blk.node_tree.links.new(e_.outputs[0],blk.node_tree.nodes.new('ShaderNodeOutputMaterial').inputs[0])
bc=box('黑卡',(.2,.2,.0002),(0,0,-.012),blk,bev=0,parent=cam); vis(bc,0,8/30); bc.hide_render=False; bc.keyframe_insert('hide_render',frame=0); bc.keyframe_insert('hide_render',frame=1)

T.name_card('Anthony',start=fr(2.0),end=fr(5.0)-9)
T.speak('Anthony','灵车在哪儿？',en='Where is it?',start=fr(5.0),dur=42)
T.name_card('Sal',start=fr(7.0),end=fr(9.8))
T.speak('Sal','最新一次定位，灵车正往荷兰隧道开，\n又回曼哈顿来了。',en="The last ping has it heading for the Holland Tunnel. It's coming back to Manhattan.",start=fr(7.2),dur=138)
T.speak('Anthony','Dom 和 Joey 在后面追，差15分钟。',en='Dom and Joey are fifteen minutes behind it.',start=fr(12.4),dur=90)

look.wear(.6,skip=('wine_bottles','酒','蛛网','手机','裸灯泡','抹布'))
look.haze(.0065,box=((.02,.02,.02),(4.68,4.18,2.14)),color=(1,.97,.93))
T.finish(sc.camera)
