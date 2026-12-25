"""render script"""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','lib')); from kit07 import *
import text3d as T, look
import numpy as np
N=480; sc=begin(N); R=random.Random(701); TX,TY,TOP=-.35,4.4,5.765
SERIF='NotoSerifSC-Bold.otf'; SANS='NotoSansSC-Bold.otf'; END=472/FPS
MX,MY=-.86,4.80
SY=MY+.017

def ctr(o): return sum((o.matrix_world@Vector(b) for b in o.bound_box),Vector())/8
for o in list(D.objects):
    n=o.name
    if o.type!='MESH': continue
    c=ctr(o); x,y=c.x,c.y
    kill=n.startswith('DeckMate2')
    if c.z>5.7 and c.z<5.9:
        if n.startswith('牌'): kill|= abs(x-MX)<.06 and abs(y-4.87)<.03 or (-.7<x<-.45 and (y<4.1 or y>5.2))
        if n.startswith('筹码') and '盘' not in n: kill|= (-.75<x<-.25 and y<3.95) or (x<-.22 and 4.85<y<5.75)
    if n.startswith(('美钞','捆钞带')) or (n.startswith('搭着的西装') and y<4.5): kill=True
    if c.z>5.7 and c.z<5.9 and n.startswith('筹码') and '盘' not in n and x>-.12 and (y<3.95 or 4.98<y<5.42): kill=True
    if c.z>5.7 and c.z<5.9 and x>-.24 and 4.98<y<5.42 and n.startswith(('牌','雪茄','筹码')) and '盘' not in n: kill=True
    if kill: D.objects.remove(o)
def shift(names,dx,dy):
    for n in names:
        o=D.objects.get(n)
        if o: o.location.x+=dx; o.location.y+=dy
shift(('水晶杯.002','威士忌.002','杯垫.001'),.20,-.06)
for o in D.objects:
    if o.name.startswith('牌') and o.type=='MESH' and abs(o.location.x+.33)<.01: o.location.x-=.185
shift(('水晶杯.003','威士忌.003','杯垫.002'),-.33,-.04); D.objects.remove(D.objects['餐巾']); shift(('庄家钮',),-.09,.27); shift(('水晶杯.004','威士忌.004','杯垫.003'),.075,.06)
shift(('水晶烟灰缸.002','雪茄.002','雪茄灰.002','雪茄环.002','雪茄火.002'),.06,0)
for o in D.objects:
    if o.name.startswith('烟灰') and abs(ctr(o).x-.08)<.06 and abs(ctr(o).y-4.17)<.06: o.location.x+=.06
shift(('水晶杯.008','威士忌.008','杯垫.007'),.0,.16)

steel=mat('框钢',(.52,.51,.49),.26,1,wear=.12,bscale=900); blk=mat('机壳黑',(.013,.013,.014),.44,bump=.10,bscale=2600,wear=.12); dark=mat('井黑',(.010,.010,.011),.38,wear=.15,bscale=400)
rub=mat('滚轮胶',(.020,.019,.019),.72,bump=.2,bscale=1500); brass=mat('铜套',(.62,.40,.16),.3,1,wear=.1); ink=mat('丝印白',(.80,.78,.70),.55,emit=.9)

import chips07 as C
C.load(); CM={k:[C.mesh('筹码_%s_%d'%(k[1:],v)) for v in(0,1,3,4,5,0,1,4)] for k in('黑100','紫500','黄1000','红5','橙5000')}
for o in D.objects:
    if o.type=='MESH' and o.name.startswith('筹码') and o.name[2:].split('.')[0] in CM: o.data=CM[o.name[2:].split('.')[0]][R.randrange(8)]

with D.libraries.load(os.path.join(ROOT,'sets','props_07-01.blend')) as (a,b): b.objects=list(a.objects); b.materials=['台呢71']
PROP={o.name:o for o in b.objects}; vest=PROP['抓绒背心']
KC,KD,AS,AH,BACK=0,1,2,3,4
FACES=('KC','KD','AS','AH','背','KS','KH','AD','10S','9H','8C','7D','6S','5H','4C','3D')
def cardmesh(face,**k_): n=FACES[face]; return C.mesh('牌_'+n+('_平' if face<4 else ''))
for o in list(D.objects):
    if o.type!='MESH' or not o.name.startswith('牌') or not o.data.materials or o.data.materials[0].name!='纸牌': continue
    uv_=o.data.uv_layers[0].data; u=sum(l.uv[0] for l in uv_[:16])/16; v=1-sum(l.uv[1] for l in uv_[:16])/16; r_=int(v*5); o.data=C.mesh('牌_背') if r_>=4 else cardmesh((8,9,10,11)[(int(u*13)+r_)%4] if int(u*13) in(9,8,7,6) else (12,13,14,15)[int(u*13)%4])

Q2=C.land('KD',(-.066,3.716,TOP+.0002),-pi/2+.13,5.80); Q1=C.land('KC',(-.058,3.684,TOP+.0032),-pi/2-.05,5.90); Q1.rotation_euler.y=.040
Q3=C.land('AS',(-.494,4.985,TOP),.15,9.46); Q4=C.land('AH',(-.415,4.982,TOP+.0004),-.05,9.56)
def warp71(o,sx,sy,a1,a2):
    ks=o.data.shape_keys.key_blocks; n=len(o.data.vertices); r0=np.empty(n*3); ks[-1].data.foreach_get('co',r0); r0=r0.reshape(-1,3); p=((r0[:,0]/.0635*2-1)*sx+(r0[:,1]/.0445)*sy)/2
    dz=a1*np.clip(p+.10,0,None)**2.2+a2*np.clip(-p-.25,0,None)**2
    for k in ks: c=np.empty(n*3); k.data.foreach_get('co',c); c[2::3]+=dz; k.data.foreach_set('co',c)
warp71(Q2,-1,-1,.0050,.0008); warp71(Q1,1,-1,.0046,.0010); warp71(Q3,-1,-1,.0050,.0030); warp71(Q4,1,-1,.0042,.0034)
bk=cardmesh(9)
for i,(x,y,rz) in enumerate(((-.36,3.235,-.7),(-.345,3.245,-.95))):
    o=D.objects.new('医生的牌',bk); sc.collection.objects.link(o); o.location=(x,y,TOP+.001+i*.0006); o.rotation_euler=(pi,0,rz); o.location.z+=.0004

PA=(.140,3.140); eA,_A=C.tail(5.72,(*PA,TOP),pi/2)
eB,_B=C.tail(8.87,(-.015,5.225,TOP),pi)
for o in _B: vis(o,8.0,None,kids=False)
out=lambda u,p=3: 1-(1-min(1,max(0,u)))**p
P0_=C._sim('push')[0][0]; stacks=sorted({(round(PA[0]-p[1],3),round(PA[1]+p[0],3),0) for p in P0_[:98] if p[2]<.001})

o=D.objects.new('滚走的筹码',CM['黑100'][2]); sc.collection.objects.link(o); o.rotation_mode='QUATERNION'; r=.0198; q0=None
for f in range(int(F(9.2)),int(F(11.75))+1):
    t=(f-1)/FPS; u=out((t-9.2)/1.35,2); px=lerp(-.215,-.262,u)-.02*sin(pi*u); py=lerp(4.62,4.935,u); hd=pi/2+.35*u; roll=-u*.33/r; s_=min(1,max(0,(t-10.45)/1.2)); lean=lerp(.10,pi/2,s_**1.6)

    q=(Matrix.Rotation(hd+s_**1.7*11,4,'Z')@Matrix.Rotation(pi/2-lean,4,'X')@Matrix.Rotation(roll,4,'Z')).to_quaternion(); n_=q@Vector((0,0,1)); low=r*math.sqrt(max(0,1-n_.z**2)); o.location=Vector((px,py,TOP+.0011+low))
    if q0 and q0.dot(q)<0: q.negate()
    q0=q.copy(); o.rotation_quaternion=q; o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f)

sc.collection.objects.link(vest); vest.matrix_world=D.objects['椅_客人4'].matrix_world.copy()
s_=vest.modifiers.new('厚','SOLIDIFY'); s_.thickness=.0045; s_.offset=0; q=vest.modifiers.new('细','SUBSURF'); q.levels=q.render_levels=1
D.objects['台呢'].data.materials[0]=D.materials['台呢71']
D.materials['黑水晶'].name='黑晶'

def smoke(name,x,y,rz,w=.24,h=.42,seed=0,k=.5,col=(1,.80,.62)):
    m=D.materials.new('烟_'+name); nt=m.node_tree; nt.nodes.clear(); N_=nt.nodes.new; L=nt.links.new
    def M(op,a,b=None):
        n=N_('ShaderNodeMath'); n.operation=op
        for i_,v in enumerate((a,b)):
            if v is None: continue
            if isinstance(v,(int,float)): n.inputs[i_].default_value=v
            else: L(v,n.inputs[i_])
        return n.outputs[0]
    uv=N_('ShaderNodeTexCoord').outputs['UV']; sp=N_('ShaderNodeSeparateXYZ'); L(uv,sp.inputs[0]); X,Y=sp.outputs[0],sp.outputs[1]; tv=N_('ShaderNodeValue').outputs[0]; key(tv,'default_value',[(0,seed),(16,seed+16)],interp='LINEAR')
    def nz(sx,sy,sp_,w_,det=2.):
        c=N_('ShaderNodeCombineXYZ'); L(M('MULTIPLY',X,sx),c.inputs[0]); L(M('SUBTRACT',M('MULTIPLY',Y,sy),M('MULTIPLY',tv,sp_)),c.inputs[1]); n=N_('ShaderNodeTexNoise'); n.noise_dimensions='4D'; L(c.outputs[0],n.inputs['Vector']); L(M('ADD',M('MULTIPLY',tv,.12),w_),n.inputs['W']); n.inputs['Scale'].default_value=1; n.inputs['Detail'].default_value=det; return M('SUBTRACT',n.outputs[0],.5)

    d=M('ADD',M('MULTIPLY',nz(.3,4.6,.42,seed),1.15),M('MULTIPLY',nz(1.2,11,.8,seed+5),.42)); xx=M('SUBTRACT',M('SUBTRACT',X,.5),M('MULTIPLY',d,M('POWER',Y,.62))); ax=M('ABSOLUTE',xx)
    def tent(v,wd,p_): return M('POWER',M('MAXIMUM',M('SUBTRACT',1,M('DIVIDE',v,wd)),0),p_)
    env=tent(ax,M('ADD',.012,M('MULTIPLY',Y,.62)),1.4); core=M('MULTIPLY',tent(ax,M('ADD',.009,M('MULTIPLY',Y,.05)),1.6),tent(Y,.30,1.2))
    def silk(fx,fy,sp_,w_,e_):
        c=N_('ShaderNodeCombineXYZ'); L(M('MULTIPLY',M('DIVIDE',xx,M('ADD',.10,M('MULTIPLY',Y,1.1))),fx),c.inputs[0]); L(M('SUBTRACT',M('MULTIPLY',Y,fy),M('MULTIPLY',tv,sp_)),c.inputs[1]); n=N_('ShaderNodeTexNoise'); n.noise_dimensions='4D'; L(c.outputs[0],n.inputs['Vector']); L(M('ADD',M('MULTIPLY',tv,.16),w_),n.inputs['W']); n.inputs['Scale'].default_value=1; n.inputs['Detail'].default_value=1.2; return tent(M('ABSOLUTE',M('SUBTRACT',n.outputs[0],.5)),e_,2.)
    A=M('ADD',core,M('MULTIPLY',env,M('ADD',M('ADD',silk(2.2,5.,.5,seed+31,.055),M('MULTIPLY',silk(4.2,8.,.7,seed+47,.05),.6)),.13)))
    fade=M('MULTIPLY',M('MINIMUM',M('MULTIPLY',Y,14),1),M('POWER',M('MAXIMUM',M('SUBTRACT',1,Y),0),1.3)); A=M('MINIMUM',M('MULTIPLY',M('MULTIPLY',A,fade),k),.8)
    df=N_('ShaderNodeBsdfTranslucent'); df.inputs[0].default_value=(.9,.88,.85,1); d2=N_('ShaderNodeBsdfDiffuse'); d2.inputs[0].default_value=(.9,.88,.85,1); mx0=N_('ShaderNodeMixShader'); L(df.outputs[0],mx0.inputs[1]); L(d2.outputs[0],mx0.inputs[2]); em=N_('ShaderNodeEmission'); em.inputs[0].default_value=(*col,1); em.inputs[1].default_value=.10; ad=N_('ShaderNodeAddShader'); L(mx0.outputs[0],ad.inputs[0]); L(em.outputs[0],ad.inputs[1])
    tr=N_('ShaderNodeBsdfTransparent'); mx=N_('ShaderNodeMixShader'); L(A,mx.inputs[0]); L(tr.outputs[0],mx.inputs[1]); L(ad.outputs[0],mx.inputs[2]); L(mx.outputs[0],N_('ShaderNodeOutputMaterial').inputs[0])
    o=meshobj('烟_'+name,[(-w/2,0,0),(w/2,0,0),(w/2,0,h),(-w/2,0,h)],[(0,1,2,3)],m); u=o.data.uv_layers.new()
    for l,v in zip(u.data,((0,0),(1,0),(1,1),(0,1))): l.uv=v
    o.location=(x,y,TOP+.036); o.rotation_euler=(0,0,rz); o.visible_shadow=False; o.visible_diffuse=False; return o
smoke('球星',.145,4.17,pi/2,seed=3,k=.30); smoke('四分卫',.125,5.27,pi/2+.2,seed=11,k=.28); smoke('医生',-.165,3.205,pi/2-.35,seed=23,k=.28)

def smoothmesh(me,V,Fc,flat=False):
    n=D.meshes.new(me.name+'_细'); n.from_pydata(V,[],Fc); n.update(); n.materials.append(D.materials['黑晶']);
    if not flat: n.shade_smooth()
    return n
new_={}
for ro,z1,z2 in((.66,.17,.42),(.37,.68,.96)):
    ks=[(i,Vector(p)) for i,p in enumerate(((.09,0,z1),(.2,0,z1-.03),(ro*.55,0,z1-.09),(ro*.85,0,z1-.03),(ro,0,z1+.08),(ro,0,z2-.10)))]; NS,NC=150,30; pts=[path([(a,tuple(b)) for a,b in ks],5*i/NS) for i in range(NS+1)]; V=[];Fc=[]; tw=0
    for i,p in enumerate(pts):
        d=(pts[min(NS,i+1)]-pts[max(0,i-1)]).normalized(); up=Vector((0,1,0)); sd=d.cross(up).normalized(); u=i/NS; tw+=.20; r0=.0098*(1+.28*sin(pi*u)**2)
        for j in range(NC): a=2*pi*j/NC; r=r0*(.80+.20*abs(cos(2.5*(a)-0))**.55); V.append(p+(sd*cos(a+tw)+up*sin(a+tw))*r)
    Fc=[(i*NC+j,i*NC+(j+1)%NC,(i+1)*NC+(j+1)%NC,(i+1)*NC+j) for i in range(NS) for j in range(NC)]; new_[round(ro,2)]=(V,Fc)
arms={o.data for o in D.objects if o.name.startswith('灯臂')}
for me in arms:
    w=max(v.co.x for v in me.vertices); V,Fc=new_[.66 if w>.5 else .37]; n_me=smoothmesh(me,V,Fc)
    for o in D.objects:
        if o.data is me: o.data=n_me
def gem():
    V=[];Fc=[]
    def lens_(z0,z1,rs,n,fl):
        b=len(V); V.append((0,0,z0));
        for z,r,h in rs: V.extend([(r*cos(2*pi*(k+h*.5)/n),r*fl*sin(2*pi*(k+h*.5)/n),z) for k in range(n)])
        V.append((0,0,z1)); m=len(rs); Fc.extend([(b,b+1+(k+1)%n,b+1+k) for k in range(n)])
        for q in range(m-1):
            A,B=b+1+q*n,b+1+(q+1)*n
            for k in range(n):
                k1=(k+1)%n
                if rs[q][2]==0: Fc.extend([(A+k,A+k1,B+k),(A+k1,B+k1,B+k)])
                else: Fc.extend([(A+k,A+k1,B+k1),(A+k,B+k1,B+k)])
        e_=len(V)-1; A=b+1+(m-1)*n; Fc.extend([(A+k,A+(k+1)%n,e_) for k in range(n)])
    lens_(0,-.0165,[(-.0035,.0056,0),(-.0083,.0082,1),(-.0130,.0056,0)],8,.8); lens_(-.0185,-.081,[(-.0225,.0042,0),(-.0340,.0098,1),(-.0530,.0152,0),(-.0660,.0118,1),(-.0750,.0050,0)],10,.50); return V,Fc
gems={o.data for o in D.objects if o.name.startswith('水晶坠')}
for me in gems:
    n_me=smoothmesh(me,*gem(),flat=True)
    for o in D.objects:
        if o.data is me: o.data=n_me
AZ=lambda o: math.degrees(math.atan2(o.y-4.4,o.x+.35))%360
gone=[]
for o in list(D.objects):
    if not o.name.startswith(('灯','蜡','烛','水晶臂')) or o.type!='MESH': continue
    c=ctr(o); rr=math.hypot(c.x+.35,c.y-4.4); az=(math.degrees(o.matrix_world.to_euler().z)%360) if o.name.startswith('灯臂') else AZ(c)
    if c.z>6.9 and (o.name.startswith('灯臂') or rr>.3) and 126<az<166: gone.append(o.name); D.objects.remove(o)
print('CHK拿掉',gone)

bead=next(o for o in D.objects if o.name.startswith('水晶珠')); drop=next(o for o in D.objects if o.name.startswith('水晶坠'))
for a_,rr,zt,zb in((20,.21,7.62,7.02),(75,.25,7.55,6.92),(128,.20,7.66,7.16),(172,.27,7.58,6.86),(214,.22,7.60,7.08),(262,.26,7.52,6.90),(318,.23,7.64,7.12)):
    rr*=.74; zb-=.20; x,y=-.760+rr*cos(radians(a_)),4.682+rr*sin(radians(a_)); z=zt
    while z>zb: o=bead.copy(); sc.collection.objects.link(o); o.location=(x,y,z); o.rotation_euler=(R.random(),R.random(),R.random()); z-=.024
    for k_ in range(3): o=drop.copy(); sc.collection.objects.link(o); o.name='水晶坠_帘'; o.location=(x+.012*cos(k_*2.1),y+.012*sin(k_*2.1),zb+.10*k_); o.rotation_euler=(0,0,R.random()*6)
for i,(x,y) in enumerate(((-.52,4.86),(-1.02,4.60))): lamp('灯_水晶%d'%i,'POINT',(x,y,7.30),.9,(1,.70,.38),.012)

P0=Vector((-.766,4.678,0));
for o in D.objects:
    if o.name.startswith('水晶坠') and (Vector((o.location.x,o.location.y,0))-P0).length<.34:
        tp=max(0,(8.25-o.location.z)/1.05*1.7); b0=o.rotation_euler.copy(); ph=R.random()*6; am=R.uniform(.05,.11)
        for f in range(1,100,2):
            t=(f-1)/FPS-tp+.15; e=am*exp(-max(0,t)*.9)*sin(max(0,t)*9+ph*0) + .012*sin(f*.21+ph); o.rotation_euler=(b0.x+e,b0.y+e*.6,b0.z); o.keyframe_insert('rotation_euler',frame=f)

import shuffler07 as SH
ZB=TOP-.625
S_=SH.add((MX,MY,TOP)); cut=SH.cut_cloth(S_,['台呢','下注线'])
SH.lids(S_,[(12.02,0),(12.08,.0040),(12.60,.0034),(13.15,.043)])
rs=lamp('灯_机红缝','AREA',(MX,SY,TOP-.030),0,(1,.03,.01),.05,(pi,0,0)); rs.visible_camera=False; key(rs.data,'energy',[(12.02,0),(12.08,2.2),(12.75,1.8),(13.1,0)])
S_['灯_机读牌'].data.energy*=.4
bsdf(D.materials['SHF_冷白条_LOOK'])['Emission Strength'].default_value*=.25
SH.spin(S_,12.05,16.2,rps=2.6); SH.power(S_,[(12.02,0),(12.08,1),(15.58,1),(15.70,0)])
SH.iris(S_,[(12.5,.0135),(15.05,.0135),(15.21,.005),(15.33,.0065),(15.62,.003),(15.71,0)])
SH.fly(S_,13.25,15.1,seed=7,gap=(.24,.42),speed=(1.35,1.8))

ch=D.objects['椅_荷官']; ch.location=(-1.36,4.885,5.0); ch.rotation_euler.z=1.66
ch.data=ch.data.copy(); seat=D.materials['台呢71'].copy(); seat.name='椅面呢71'; ch.data.materials.append(seat)
next(n for n in seat.node_tree.nodes if n.type=='VECT_MATH').inputs[0].default_value=(.050,.017,.012)
for p_ in ch.data.polygons:
    if .385<p_.center.z<.52 and p_.normal.z>-.7: p_.material_index=len(ch.data.materials)-1
for q in [n for m_ in('小牛皮','红木') for n in D.materials[m_].node_tree.nodes]:
    if q.type=='MAPPING': q.inputs['Scale'].default_value=[v*2.4 for v in q.inputs['Scale'].default_value]
for n_ in('小牛皮扶手','桌圈木边'): q=D.objects[n_].modifiers.new('圆','SUBSURF'); q.levels=q.render_levels=2
bpy.context.view_layer.update(); PH=empty('同伙手机',(-1.215,4.862,5.60)); Mi=ch.matrix_world.inverted(); hit,loc,nrm,_=ch.ray_cast(Mi@Vector((-1.215,4.862,6.2)),Mi.to_3x3()@Vector((0,0,-1))); nrm=(ch.matrix_world.to_3x3().inverted().transposed()@nrm).normalized()
PH.location=ch.matrix_world@loc+Vector((0,0,.0098)); PH.rotation_euler=(Vector((0,0,1)).rotation_difference(Vector((0,0,1)).lerp(nrm,.6).normalized())@Euler((0,0,radians(16))).to_quaternion()).to_euler()
print('CHK 手机',hit,PH.location[:],nrm[:])
import phones07
PH.location=ch.matrix_world@loc+nrm*.0006; bpy.context.view_layer.update()
QB=phones07.phone('quarterback',loc=PH.location,rot=PH.rotation_euler,origin='back',scale=1.,on=12.06,scan=[(12.12,0),(12.5,1),(12.9,0),(13.2,1)])

rn=np.random.default_rng(71); dirtm=mat('烟灰屑',(.30,.29,.27),.95); fuzz=mat('绿绒毛',(.020,.082,.050),.95); lint=mat('棉絮',(.42,.42,.38),.95)
def hairs(name,x0,x1,y0,y1,n,m,L=(.0014,.0042),r=.000034,curl=.45,z=TOP):
    p=np.stack([rn.uniform(x0,x1,n),rn.uniform(y0,y1,n),np.full(n,z-.0002)],1); keep_=~((np.abs(p[:,0]-MX)<.10)&(np.abs(p[:,1]-MY)<.15)); p=p[keep_]; n=len(p)
    a=rn.uniform(0,2*pi,n); t=rn.uniform(.55,1.5,n); d=np.stack([np.cos(a)*np.sin(t),np.sin(a)*np.sin(t),np.cos(t)],1); ln=rn.uniform(*L,n)[:,None]; c=rn.normal(0,1,(n,3))*ln*curl*.5; c[:,2]=np.abs(c[:,2])*.5
    q=np.stack([p,p+d*ln*.35+c*.7,p+d*ln*.75+c,p+d*ln*.9+c*.4+np.stack([-np.sin(a),np.cos(a),0*a],1)*ln*.3],1); q[:,1:,2]=np.maximum(q[:,1:,2],z+.0001)
    cu=D.hair_curves.new(name); o=D.objects.new(name,cu); sc.collection.objects.link(o); cu.add_curves([4]*n); cu.points.foreach_set('position',q.astype(np.float32).ravel()); at=cu.attributes.new('radius','FLOAT','POINT'); at.data.foreach_set('value',np.tile(np.array([r,r,r*.8,r*.4],np.float32),n)); cu.materials.append(m); return o
hairs('绒_K',-.36,.14,3.46,3.98,210000,fuzz); hairs('绒_中',-.45,.12,3.98,4.72,130000,fuzz,L=(.0018,.0048),r=.000042); hairs('绒_A',-.66,-.12,4.72,5.30,230000,fuzz); hairs('绒_机',-1.0,-.60,4.55,5.02,60000,fuzz)
hairs('棉絮_',-.7,.2,3.4,5.3,260,lint,L=(.003,.011),r=.00003,curl=1.4)

for k in range(150):
    x,y=rn.uniform(-.62,.14),rn.uniform(3.45,5.28);
    if k<150: pass
pl=[(rn.uniform(-.62,.14),rn.uniform(3.45,5.28)) for _ in range(170)]; n=170*46; ctr_=np.repeat(np.array([(x,y,TOP+.0006) for x,y in pl]),46,0); rad=np.repeat(rn.uniform(.0004,.0011,170),46)[:,None]; q=ctr_[:,None,:]+rn.normal(0,1,(n,4,3))*rad[:,None,:]*.62; q[:,:,2]=np.maximum(q[:,:,2],TOP+.0001)
cu=D.hair_curves.new('起球'); o=D.objects.new('起球',cu); sc.collection.objects.link(o); cu.add_curves([4]*n); cu.points.foreach_set('position',q.astype(np.float32).ravel()); at=cu.attributes.new('radius','FLOAT','POINT'); at.data.foreach_set('value',np.full(n*4,.00004,np.float32)); cu.materials.append(fuzz)

dent=mat('压痕',(.004,.030,.018),.75)
for x,y,_ in stacks: ringpts=[(x+r*cos(2*pi*i/40),y+r*sin(2*pi*i/40),TOP+.00025) for r in(.0188,.0200) for i in range(40)]; meshobj('压痕',ringpts,[(i,(i+1)%40,40+(i+1)%40,40+i) for i in range(40)],dent)

V=[];Fc=[]
def crumb(x,y,r,z=TOP):
    b0=len(V); P_=[(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-.3)]; k=[R.uniform(.5,1.4) for _ in P_]; a=R.random()*6.3
    V.extend([(x+r*q*(p[0]*cos(a)-p[1]*sin(a)),y+r*q*(p[0]*sin(a)+p[1]*cos(a)),z+r*.3+r*q*p[2]*.6) for p,q in zip(P_,k)]); Fc.extend([(b0+a_,b0+b_,b0+c_) for a_,b_,c_ in((0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5))])
for cx,cy,sd,n in((.02,4.12,.05,230),(-.10,3.55,.09,150),(-.33,4.98,.08,130),(-.25,3.28,.05,150),(-.2,4.4,.35,320)):
    for _ in range(n): x,y=R.gauss(cx,sd),R.gauss(cy,sd); crumb(x,y,abs(R.gauss(.00035,.0004))+.00012)
meshobj('烟灰屑',V,Fc,dirtm)
def put(names,x,y,rz=0,z=0.,rx=0,ry=0,sc_=1.):
    e_=empty('摆',(x,y,TOP+z),(rx,ry,rz)); e_.scale=(sc_,)*3
    for k in names:
        o0=PROP[k]; o=o0.copy(); o.hide_render=False; sc.collection.objects.link(o); o.parent=e_
    return e_
def loz(k): PROP[k].location=(0,0,0)
put(['round_spectacles'],.075,3.985,2.4)
put(['vintage_lighter_body','vintage_lighter_hinge','vintage_lighter_hammer','vintage_lighter_flintstone'],.080,4.315,.7,z=.0072,rx=-pi/2)
loz('cigarette_case'); put(['cigarette_case'],.155,4.335,.5)
for k in('cigarette_case_cigarette_b','cigarette_case_cigarette_c'): loz(k)
for x,y,a in((.045,4.365,1.9),(.115,4.385,.3),(-.62,4.93,1.2)): put([R.choice(('cigarette_case_cigarette_b','cigarette_case_cigarette_c'))],x,y,a,z=.0042)
loz('stationery_supplies_pen_fancy'); put(['stationery_supplies_pen_fancy'],.02,4.86,2.2,z=.006)

mk=[cardmesh(k) for k in(9,12,8,14)]+[cardmesh(9)]
for i in range(17):
    o=D.objects.new('弃牌',mk[R.randrange(5)]); sc.collection.objects.link(o); up=R.random()<.12; o.location=(.045+R.gauss(0,.030),4.735+R.gauss(0,.034),TOP+.0012+i*.0013); o.rotation_euler=((0 if up else pi)+R.uniform(-.012,.012),R.uniform(-.012,.012),R.random()*6.3)
def loose(k,x,y,z=0,rx=0,ry=0): o=D.objects.new('散筹码',CM[k][R.randrange(4)]); sc.collection.objects.link(o); o.location=(x,y,TOP+.0008+z); o.rotation_euler=(rx,ry,R.random()*6.3); return o
def pile(k,x,y,n,lean=.0006):
    for j in range(n): loose(k,x+R.gauss(0,lean)+j*R.uniform(-.0002,.0003),y+R.gauss(0,lean),j*.00335)
for k,x,y,n in(('黑100',-.232,3.548,9),('红5',.070,3.845,11),('黄1000',.115,3.825,7),('黑100',.062,4.055,14),('紫500',.103,4.070,9),('橙5000',.080,4.02,5),('红5',-.10,3.33,8),('黑100',-.455,5.375,16),('紫500',-.410,5.395,11),('红5',-.265,5.09,12),('黄1000',-.300,5.410,6)): pile(k,x,y,n)
for k,x,y,n in(('黑100',-.322,3.742,34),('紫500',-.318,3.785,31),('黑100',-.364,4.430,27),('红5',-.322,4.424,25)): pile(k,x,y,n,.0008)
for _ in range(12): x,y=R.uniform(-.02,.14),R.uniform(3.95,5.05); loose(R.choice(list(CM)),x,y,0,0,0)
for x,y,k in((-.09,3.80,'紫500'),(-.255,3.60,'黄1000'),(-.62,5.02,'红5'),(-.58,4.90,'黑100')): loose(k,x,y,.0002)
def aim(o,p): o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()

for o in list(D.objects):
    if o.type!='LIGHT': continue
    n_=o.name
    if n_.startswith('灯_吊灯'):
        if n_ in('灯_吊灯000','灯_吊灯006','灯_吊灯012','灯_吊灯102'): o.data.energy=2.2
        else: D.objects.remove(o)
    elif n_.startswith(('灯_画灯','灯_台灯','灯_过道')): o.data.energy*=.05
bsdf(D.materials['灯罩布'])['Emission Strength'].default_value=.05
bsdf(D.materials['灯头亮'])['Emission Strength'].default_value=9 if any(n.type=='BSDF_PRINCIPLED' for n in D.materials['灯头亮'].node_tree.nodes) else 0
for c_ in fcurves(D.objects['灯_壁炉'].data):
    for k_ in c_.keyframe_points: k_.co.y*=.62; k_.handle_left.y*=.62; k_.handle_right.y*=.62
D.objects['灯_壁炉'].data.color=(1,.27,.06); D.objects['灯_炉内'].data.color=(1,.25,.05)
kl=lamp('灯_台面主光','SPOT',(TX+.10,TY+.02,6.98),38,(1,.74,.46),.085,(0,0,0),spot=72); kl.data.spot_blend=1; kl.visible_camera=False; kl.rotation_euler=(0,radians(3),0)
k2=lamp('灯_侧后主光','SPOT',(1.02,5.42,6.42),105,(1,.66,.36),.055,spot=66); k2.data.spot_blend=.85; k2.visible_camera=False; aim(k2,(-.28,4.32,TOP))
for n_,at,to in(('灯_照K',(.35,4.05,6.50),(-.055,3.662,TOP)),('灯_照A',(-.10,5.36,6.50),(-.455,4.985,TOP))):
    w0,w1,ta=(45,92,5.2) if 'K' in n_ else (38,125,8.1)
    o=lamp(n_,'SPOT',at,w0,(1,.80,.56),.035,spot=17); key(o.data,'energy',[(0,w0),(ta,w0),(ta+.6,w1)]); o.data.spot_blend=.9; o.visible_camera=False; aim(o,to)
for n_,at,to,w_ in(('灯_K背光',(.40,3.500,5.962),(-.03,3.66,TOP),7),('灯_A背光',(-.02,5.62,6.005),(-.47,5.08,TOP),15)):
    o=lamp(n_,'SPOT',at,w_,(1,.62,.30),.03,spot=44); o.data.spot_blend=1; o.visible_camera=False; aim(o,to)
o=lamp('灯_椅面','AREA',(-1.60,4.25,6.10),4.5,(1,.52,.24),.16); o.visible_camera=False; aim(o,tuple(PH.location))

POS=[(0,(-.766,4.678,8.10)),(1.1,(-.766,4.680,7.62)),(2.1,(-.752,4.690,6.86)),(2.9,(-.705,4.655,6.23)),(3.6,(-.615,4.440,5.925)),(4.3,(-.555,4.250,5.880)),(5.2,(-.505,4.080,5.868)),(5.85,(-.440,3.720,5.874)),(6.3,(-.420,3.664,5.888)),(7.0,(-.398,3.652,5.902)),(7.4,(-.393,3.658,5.908)),(8.2,(-.385,3.830,5.925)),(8.8,(-.340,4.110,5.908)),(9.35,(-.352,4.360,5.894)),(9.85,(-.418,4.585,5.905)),(10.3,(-.424,4.624,5.902)),(10.75,(-.426,4.630,5.902)),(11.15,(-.560,4.560,5.955)),(11.6,(-.880,4.455,6.075)),(11.95,(-1.080,4.490,6.100)),(12.2,(-1.100,4.515,6.092)),(12.65,(-1.100,4.655,5.990)),(12.95,(-1.070,4.700,5.985)),(13.28,(-.930,4.782,5.965)),(13.58,(MX+.002,SY-.002,5.800)),(13.95,(MX,SY,5.640)),(14.6,(MX,SY,5.420)),(15.12,(MX,SY,5.275)),(15.5,(MX,SY,5.200)),(16.1,(MX,SY,5.170))]
YAW=[(0,-14),(1.6,4),(2.9,4),(3.6,-13),(4.3,-5),(5.2,8),(5.85,5),(6.3,4),(7.0,3),(7.5,7),(8.2,31),(8.8,63),(9.4,91),(9.85,94),(10.75,94.3),(11.2,99),(11.65,88),(12.0,76),(12.2,76.5),(12.65,110),(12.95,108),(13.3,100),(13.7,92),(16.1,90)]
PIT=[(0,-66),(1.2,-74),(2.1,-62),(2.9,-30),(3.6,-8),(4.5,-4.5),(5.55,-3.5),(5.95,-9),(6.4,-16),(7.1,-18),(7.6,-18),(8.3,-20),(9.0,-16),(9.9,-18.5),(10.75,-18),(11.2,-24),(11.65,-44),(12.0,-54.5),(12.2,-55),(12.65,-67),(12.95,-70),(13.25,-77),(13.58,-88),(16.1,-89.4)]
ROL=[(0,-8),(1.8,5),(3.2,-2),(4.8,-2.5),(6.0,-2),(7.0,-1),(8.6,1),(10.,1),(11.4,0),(12.3,-4),(13.2,0),(14.2,12),(15.2,24),(16.1,30)]
LEN=[(0,34),(2.1,40),(2.9,48),(3.6,58),(5.5,62),(7.2,60),(8.5,52),(9.7,60),(10.6,62),(11.2,56),(11.65,40),(12.0,31.5),(12.2,32),(12.65,48),(12.95,48),(13.2,41),(13.6,28),(14.5,26),(15.2,28),(16.1,30)]
KP=(-.062,3.672,TOP+.001); AP_=(-.422,4.985,TOP+.001); PP=tuple(PH.location); EY=(MX,SY,ZB+.001)
FP=[(0,(-.35,4.45,TOP)),(2.0,(-.2,4.45,TOP)),(3.0,(-.10,4.50,TOP+.01)),(3.7,(-.10,4.50,TOP+.01)),(4.2,(.09,4.17,TOP+.03)),(5.25,(.09,4.17,TOP+.03)),(5.9,KP),(6.3,KP),(7.7,KP),(8.5,(-.17,4.40,TOP+.01)),(9.2,(-.30,4.90,TOP+.01)),(9.7,AP_),(10.7,AP_),(10.95,(-.42,5.12,TOP+.02)),(11.5,(MX,4.78,TOP)),(12.0,(-1.02,4.84,5.64)),(12.2,(-1.02,4.84,5.64)),(12.6,PP),(12.95,PP),(13.2,(MX,SY,5.74)),(13.6,(MX,SY,5.5)),(14.1,EY),(16.1,EY)]
DEP=[(0,.15),(1.7,.15),(2.5,.4),(3.5,.34),(6,.30),(7,.34),(9.8,.32),(11.6,.36),(12.4,.42),(13.4,.7),(14.4,.8),(15.3,.55),(16.1,.5)]
cd=D.cameras.new('镜头'); cam=D.objects.new('镜头',cd); sc.collection.objects.link(cam); sc.camera=cam; cd.sensor_width=36; cd.clip_start=.004; cd.clip_end=60; cd.dof.use_dof=True; cd.dof.aperture_blades=0; cd.dof.aperture_ratio=1.33; cam.rotation_mode='QUATERNION'; q0=None
BUMP=[(13.58,.30),(15.10,.10)]
for f in range(0,N+2):
    t=(f-1)/FPS; inn=smooth((t-12.9)/.6); a=shake(t,4)*lerp(.0065,.0012,inn); b_=shake(t,54); near=1-.62*smooth((t-3.3)/.6)*(1-smooth((t-11.2)/.5)); a=a*near; b_=b_*near; k=sum(e_*exp(-(t-tb)*7)*sin((t-tb)*46) for tb,e_ in BUMP if t>=tb)
    p=path(POS,t)+a+Vector((0,0,k*.006*(1-inn))); y=radians(path(YAW,t)+b_.x*.32); pi_=radians(path(PIT,t)+b_.y*.32+k*.35); ro=radians(path(ROL,t)+b_.z*.5+k*.3)
    q=Euler((pi/2+pi_,0,y-pi/2),'XYZ').to_quaternion()@Euler((0,0,ro)).to_quaternion()
    if q0 and q0.dot(q)<0: q.negate()
    q0=q.copy(); cam.location=p; cam.rotation_quaternion=q; cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_quaternion',frame=f)
    cd.lens=path(LEN,t); cd.keyframe_insert('lens',frame=f); z=max(.012,(path(FP,t)-p).dot(q@Vector((0,0,-1)))); cd.dof.aperture_fstop=max(1.8,min(22,path(DEP,t)*cd.lens**2/(50*z))); cd.dof.keyframe_insert('aperture_fstop',frame=f); cd.dof.focus_distance=z; cd.dof.keyframe_insert('focus_distance',frame=f)
if os.environ.get('CHK'):
    cut.hide_viewport=True; dg=bpy.context.evaluated_depsgraph_get()
    for f in range(1,473,4):
        sc.frame_set(f); dg.update(); p=cam.matrix_world.translation; m=9; w=''
        for i in range(160):
            z=1-2*(i+.5)/160; r=(1-z*z)**.5; hit,loc,_,_,ob,_=sc.ray_cast(dg,p,Vector((r*cos(i*2.4),r*sin(i*2.4),z)))
            if hit and not ob.name.startswith(('烟','黑盒','开口')) and (loc-p).length<m: m=(loc-p).length; w=ob.name
        if m<.06: print('CHK',f,round(m,3),w)
if os.environ.get('CHK'):
    from bpy_extras.object_utils import world_to_camera_view as w2c
    dg=bpy.context.evaluated_depsgraph_get(); lp=0
    for nm,o,pts,a,b_ in[(q.name,q,[(.005,-.04,0),(.058,-.04,0),(.058,.04,0),(.005,.04,0)],a,b_) for q,a,b_ in((Q1,160,205),(Q2,160,205),(Q3,250,305),(Q4,250,305))]+[('全推A',eA,[(.4,0,.01),(.5,-.08,.01),(.5,.05,.01),(.6,0,.01)],150,200),('全推B',eB,[(.4,0,.01),(.5,-.08,.01),(.5,.05,.01),(.6,0,.01)],240,310)]:
        L_=[]
        for f in range(a,b_,3):
            sc.frame_set(f); dg.update(); c0=cam.matrix_world.translation; n=0
            for p in pts:
                w=o.matrix_world@Vector(p); v=w2c(sc,cam,w)
                if not(0<v.x<1 and 0<v.y<1 and v.z>0): continue
                d=w-c0; hit,loc,_,_,ob,_=sc.ray_cast(dg,c0,d.normalized(),distance=d.length-.02)
                if not hit or ob.name.startswith(('全推','烟','翻_')): n+=1
            L_.append(f'{f}:{n}')
        print('CHK露',nm,' '.join(L_))
    for f in (345,352,358,362,367,373,380,386,392,398):
        sc.frame_set(f); dg.update(); c0=cam.matrix_world.translation; r_=[]
        for q in (PH.matrix_world@Vector((0,-.075,.012)),PH.matrix_world@Vector((0,.075,.012)),Vector((MX,SY,TOP+.004))):
            v=w2c(sc,cam,q); d=q-c0; hit,_,_,_,ob,_=sc.ray_cast(dg,c0+d.normalized()*.03,d.normalized(),distance=d.length-.045); r_.append((round(v.x,2),round(v.y,2),ob.name if hit else '露'))
        print('CHK机',f,r_)
    sc.frame_set(470); dg.update()
    def bx(o): c=[o.matrix_world@Vector(p) for p in o.bound_box]; return [min(v[i] for v in c) for i in range(3)],[max(v[i] for v in c) for i in range(3)]
    oth=[(o,bx(o)) for o in sc.objects if o.type=='MESH' and not o.hide_render and not o.name.startswith(('全推','烟','桌','台','压痕','绒','毛','下注','开口','洗牌机'))]; hit={}
    for nm,L_ in(('A',_A),('B',_B)):
        for c in L_:
            p=c.matrix_world.translation
            for o,(a,b_) in oth:
                if max(b_[0]-a[0],b_[1]-a[1])<.6 and a[0]-.017<p.x<b_[0]+.017 and a[1]-.017<p.y<b_[1]+.017 and a[2]<p.z+.003 and b_[2]>p.z+.0005: hit.setdefault((nm,o.name),0); hit[nm,o.name]+=1
    print('CHK压',{k:(v,[round(x,2) for x in ctr(D.objects[k[1]])]) for k,v in hit.items()})

bm_=D.materials.new('全黑'); nt=bm_.node_tree; nt.nodes.clear(); em=nt.nodes.new('ShaderNodeEmission'); em.inputs[1].default_value=0; nt.links.new(em.outputs[0],nt.nodes.new('ShaderNodeOutputMaterial').inputs[0])
o=box('黑片',(.05,.05,.0004),(0,0,-.0056),bm_,bev=0,parent=cam); o.hide_render=True; o.keyframe_insert('hide_render',frame=1); o.hide_render=False; o.keyframe_insert('hide_render',frame=473)
sc.frame_set(1)

T.note('自动洗牌机\n里面装着摄像头',at=(MX+.020,SY+.003,ZB+.004),to=(MX+.016,SY,ZB+.004),start=F(13.2),end=F(15.65),face=cam)
look.wear(.5,only=['台呢71','椅面呢71'],bevel=0); look.wear(.45,only=['黑晶'],bevel=0); look.wear(1.0,skip=('镜','虹膜','瞳孔','手机','绿绒','全黑','烟_','红','冷白','抓绒','棉絮','压痕')); look.haze(.010,box=((-3.25,.7,5.02),(2.9,8.35,8.95)))
sc.frame_set(1)
T.finish(sc.camera)
