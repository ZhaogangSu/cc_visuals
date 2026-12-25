"""render script"""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','lib')); from kit07 import *; import text3d as TX, look as LK, hero
import numpy as np
from mathutils.bvhtree import BVHTree
N=300; s=begin(N); R=random.Random(706); O=D.objects; Z0=.598; H=hero.parts(next(c for c in hero.colls() if c['hero']=='casket'))
def each(o,f0,f1,fn,paths=('location','rotation_euler')):
    """render script"""
    for f in range(f0,f1+1):
        fn((f-1)/FPS)
        for p in paths: o.keyframe_insert(p,frame=f)
    for c in fcurves(o):
        for k in c.keyframe_points: k.interpolation='LINEAR'
def show(o,a,b): vis(o,a,b,kids=False)
def sm(a,b,t): return smooth((t-a)/(b-a))
def cl(x): return max(0.,min(1.,x))
bpy.context.view_layer.update(); RIG={}
for p in('CASKET_ROOT','PINE_BOARD_ROOT','MATTRESS_ROOT'):
    e=RIG[p]=D.objects.new('跟着_'+{'C':'底座','P':'木板','M':'褥子'}[p[0]],None); s.collection.objects.link(e)
    if p=='CASKET_ROOT': e.matrix_world=H[p].matrix_world.copy()
    else: e.parent=RIG['CASKET_ROOT']; e.location=H[p].location
def under(o,p): o.parent=RIG[p]; o.matrix_parent_inverse=Matrix(); return o
def follow(p): q,e=H[p],RIG[p]; e.location=q.location; e.rotation_euler=q.rotation_euler; e.scale=q.scale
for n,p in(('夹层里的黑','CASKET_ROOT'),('锯末','PINE_BOARD_ROOT')): under(O[n],p)
def copy(n,name=None):
    q=O[n].copy(); q.name=name or n[3:]; q.hide_render=False; q.animation_data_clear(); s.collection.objects.link(q); return q

def warm(t): return sm(.10,1.15,t)**1.6*(1-.22*exp(-((t-.62)/.06)**2))
T_=[i/FPS for i in range(0,38)]
def fade(o,path,e): key(o,path,[(t,e*warm(t)) for t in T_],interp='LINEAR')
fade(O['灯_工作灯'].data,'energy',60); fade(O['灯_工作灯余光'].data,'energy',2); fade(O['灯_窗光'].data,'energy',6); fade(O['灯_门缝'].data,'energy',3)
fade(bsdf(D.materials['灯泡光1'])['Emission Strength'],'default_value',40); fade(bsdf(D.materials['走廊光'])['Emission Strength'],'default_value',1.4); fade(s.world.node_tree.nodes['Background'].inputs[1],'default_value',.01)

for i,(v,dx) in enumerate(((.95,.35),(.70,.22))): key(O[f'落雪{i}'],'location',[(0,(0,0,-1.5)),(10,(dx,0,-1.5-v*10))],interp='LINEAR')

PB=H['PINE_BOARD_ROOT']; pz=PB.location.z; HW=.276
def slide(t): return .205*(1-.07*sm(1.95,2.2,t)-.40*sm(2.25,2.68,t)-.53*sm(2.78,3.20,t))
def board(t):
    a=slide(t); th=math.atan2(.158,.62-a)*(1-cl((t-3.14)/.16)**2)+radians(.3)*exp(-((t-3.36)/.03)**2)
    PB.rotation_euler=(0,-th,0); PB.location=(-HW+a+HW*cos(th),0,pz+HW*sin(th))
each(PB,1,110,board); each(RIG['PINE_BOARD_ROOT'],1,110,lambda t:(board(t),follow('PINE_BOARD_ROOT')))

BN=H['BOARD_NAILS']; bm=bmesh.new(); bm.from_mesh(BN.data); bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.x<0],context='VERTS'); me=D.meshes.new('开口边钉子'); bm.to_mesh(me); bm.free()
for m in BN.data.materials: me.materials.append(m)
q=D.objects.new('开口边钉子',me); s.collection.objects.link(q); under(q,'PINE_BOARD_ROOT'); BN.hide_render=True
HIT=[(3.88,3.99),(4.38,4.47),(4.68,4.80),(5.28,5.37)]; NY=[0,.2325,.465,.6975]
CH=[]
for i,y in enumerate(NY+[-.93,-.6975,-.465,-.2325,.93]):
    a,b_=HIT[i%4]; n=under(copy('原件_钉子',f'钉子{i}'),'PINE_BOARD_ROOT'); x=-.257+R.uniform(-.0015,.0015); yy=y+R.uniform(-.003,.003); h=.022+R.uniform(-.003,.004); lx,ly=R.uniform(-.13,.13),R.uniform(-.10,.10)
    def nail(t):
        k=.84*cl((t-a)/.045)+.16*cl((t-b_)/.045); n.location=(x,yy,.0092+h*(1-k)); n.rotation_euler=(lx*(1-k),ly*(1-k),0)
    each(n,round(F(a))-1,round(F(b_))+3,nail)
    if i>3: continue
    for j in range(26):
        q=under(copy(f'原件_木屑{R.randrange(5)}',f'木屑{i}_{j}'),'PINE_BOARD_ROOT'); t0=(b_ if j%5<2 else a)+.02; an=R.uniform(0,2*pi); v=R.uniform(.05,.24); vx,vy,vz=cos(an)*v+.05,sin(an)*v,R.uniform(.25,.95); sc=R.uniform(.35,1.1)*(.6 if j%3 else 1); sp=[R.uniform(-22,22) for _ in range(3)]; r0=[R.uniform(0,6) for _ in range(3)]; TT=2*vz/9.8; q.scale=(sc,)*3
        def chip(t):
            u=cl((t-t0)/TT)*TT; w=max(0,min(.12,t-t0-TT)); fly=t-t0<TT
            q.location=(max(-.268,x+vx*(u+w*.5)),yy+vy*(u+w*.5),.0096+vz*u-4.9*u*u+max(0,.25*w-2.1*w*w)); q.rotation_euler=[r+k*u for r,k in zip(r0,sp)] if fly else (r0[0]*.05,r0[1]*.05,r0[2])
        each(q,round(F(t0))-1,min(N,round(F(t0+TT+.14))),chip); show(q,t0-.01,None); CH.append(q)

VX,VY=.977,.279; nx,ny=360,118; gx,gy=np.meshgrid(np.linspace(-VX,VX,nx+1),np.linspace(-VY,VY,ny+1),indexing='ij'); rg=np.random.default_rng(706)
FO=[(rg.uniform(-.75,.85) if i>7 else rg.uniform(.1,.8),rg.uniform(-.24,.24),rg.normal(.15,.55),rg.uniform(.008,.020),rg.uniform(.10,.26),rg.uniform(.6,1.4),rg.uniform(0,6),rg.uniform(4.,9.),rg.uniform(0,.3)) for i in range(30)]
def folds(x,y,calm):
    """render script"""
    z=np.zeros_like(x)
    for cx,cy,ph,w,L,a,p,q,lag in FO:
        c=np.clip(calm*1.3-lag,0,1); dx,dy=x-cx,y-cy; d=dx*np.cos(ph)+dy*np.sin(ph)+.016*np.sin(dy*q*2+p)+.007*np.sin(dy*q*5+p*2)+.05*(1-c)*np.sin(p); l=-dx*np.sin(ph)+dy*np.cos(ph); ww=w*(1+.9*c)
        z+=a*(.0225*(1-c)**1.5+.0012)*np.exp(-np.abs(d/ww)**1.7)*np.exp(-(l/L)**4)
    return z
edge=np.minimum(VX-abs(gx),VY-abs(gy)); T0,TF=5.05,.88
def cloth(t):
    r_=np.sqrt((gx-.55)**2*.55+(gy-.10)**2*3.2); u=(t-T0-.17*r_-.02*np.sin(gx*7+1))/TF; h=1.0*np.clip(1-u,0,1.25)**1.35; air=np.clip(h*5,0,1)
    calm=float(sm(5.95,6.75,t)); a=np.clip(u-1,0,None)*TF
    wav=.040*np.sin(gx*8.5-t*8+1.2*np.sin(gy*8+t*3))+.026*np.sin(gx*15+gy*13+t*6+2)+.016*np.sin(gy*27-t*9+gx*5)
    bil=.045*np.exp(-a*6.0)*np.sin(np.clip(a*8,0,pi))*(.5+.5*np.sin(gx*9+gy*8-t*4))
    z=h+air*wav*(.35+.65*air)+air*.045+bil*(1-air)+folds(gx,gy,calm)*(1-.25*air)*np.clip(edge/.02,.15,1)
    g=1-.075*air-.014*(1-calm)*(1-air); x=gx*g+air*.022*np.sin(gy*11+t*4+gx*3); y=gy*(1-.10*air)+air*.02*np.sin(gx*7-t*5)
    return np.stack([-y,x,np.maximum(z,-.0008)],-1).reshape(-1,3).astype(np.float32)
idx=np.arange((nx+1)*(ny+1)).reshape(nx+1,ny+1); fc=np.stack([idx[:-1,:-1],idx[1:,:-1],idx[1:,1:],idx[:-1,1:]],-1).reshape(-1,4)
VS=H['VELVET_SHEET']; CL=meshobj('天鹅绒_落下',cloth(9.).tolist(),fc.tolist(),VS.data.materials[0],True); under(CL,'CASKET_ROOT'); CL.location=VS.location; VS.hide_render=True; CL.shape_key_add(name='底')
FR=list(range(151,208)); CF=[]
for i,f in enumerate(FR):
    k=CL.shape_key_add(name=f'第{f}帧',from_mix=False); k.data.foreach_set('co',cloth((f-1)/FPS).ravel()); k.value=0
    for g,v in((FR[i-1] if i else f-1,1. if not i else 0.),(f,1.),(FR[i+1] if i+1<len(FR) else f+1,0. if i+1<len(FR) else 1.)): k.value=v; k.keyframe_insert('value',frame=g)
for c in fcurves(CL.data.shape_keys):
    for k in c.keyframe_points: k.interpolation='LINEAR'
show(CL,(151-1)/FPS,None)
for q in CH+[O['锯末']]: show(q,(HIT[int(q.name[2])][0]+.01 if q.name.startswith('木屑') else 0),6.6)

TK=sorted([o for k,o in H.items() if k.startswith('TACK_')],key=lambda o:-o.location.y)
for i,o in enumerate(TK):
    z=o.location.z; r0=o.rotation_euler.copy(); t0=6.02+.42*i/len(TK)+R.uniform(-.02,.02); ax,ay=R.uniform(-.8,.8),R.uniform(-.8,.8); xy=o.location.copy()
    def tack(t):
        u=1-cl((t-t0)/.14); o.location=(xy.x,xy.y,z+.30*u*(2-u)+.0022*sin(pi*cl((t-t0-.14)/.07))); o.rotation_euler=(r0.x+ax*u,r0.y+ay*u,r0.z)
    each(o,round(F(t0))-1,round(F(t0+.24)),tack); show(o,t0,None)

MR=H['MATTRESS_ROOT']; mz=MR.location.z; MT=H['MATTRESS']; bv=BVHTree.FromPolygons([v.co for v in MT.data.vertices],[p.vertices for p in MT.data.polygons])
def matt(t): u=cl((t-6.18)/.47); MR.location=(MR.location.x,MR.location.y,mz+.95*(1-u)**1.2); v=max(0,t-6.65); MR.scale=(1,1,1-.055*exp(-v*9)*cos(v*24)*(t>=6.65))
each(MR,round(F(5.9)),round(F(7.3)),matt,('location','scale')); each(RIG['MATTRESS_ROOT'],round(F(5.9)),round(F(7.3)),lambda t:(matt(t),follow('MATTRESS_ROOT')),('location','scale'))
for q in(MT,H['PILLOW']): show(q,6.17,None)
def top(x,y):
    h=bv.ray_cast(Vector((x,y,.6))-MT.location,Vector((0,0,-1)))[0]; return (h.z if h else .36)+MT.location.z
CX,CY=.045,.50; C=[Vector((CX-.150,CY+.085,0)),Vector((CX-.110,CY+.060,0)),Vector((CX-.075,CY+.030,0))]
for i in range(41):
    a=-pi*.42+i/40*2*pi*.985; k=1+.10*sin(3*a+1)+.07*sin(5*a+.4); C.append(Vector((CX+.012+sin(a)*.066*k,CY+cos(a)*.118*k,0)))
Q=[]
for i in range(len(C)-1):
    p0,p1,p2,p3=C[max(0,i-1)],C[i],C[i+1],C[min(len(C)-1,i+2)]
    for j in range(24): u=j/24; Q.append(.5*((2*p1)+(p2-p0)*u+(2*p0-5*p1+4*p2-p3)*u*u+(3*p1-p0-3*p2+p3)*u**3))
Ls=[0.]
for a,b_ in zip(Q,Q[1:]): Ls.append(Ls[-1]+(b_-a).length)
LT=Ls[-1]
def onv(l,rad):
    l=max(0,min(LT-1e-6,l)); i=min(len(Q)-2,int(np.searchsorted(Ls,l,side='right'))-1); p=Q[i].lerp(Q[i+1],(l-Ls[i])/max(1e-9,Ls[i+1]-Ls[i])); return Vector((p.x,p.y,top(p.x,p.y)+rad*.8))
l=.0; k=0; items=[('原件_十字',.0,.0022)]; l=.012
while l<LT-.004:
    big=k in(0,4) or (k>5 and (k-5)%11==0)
    if k==5: items.append(('原件_圣牌',l+.004,.0016)); l+=.0165
    items.append(('原件_大珠' if big else '原件_珠',l+(.0062 if big else .0046),.0052 if big else .0038)); st=(.0162 if big else .0112); items.append(('原件_链环',l+st-.0014,.0022)); l+=st; k+=1
for i,(nm,l,rad) in enumerate(items):
    o=under(copy(nm,f'念珠{i}'),'MATTRESS_ROOT'); o.rotation_mode='QUATERNION'; o.location=onv(l,rad); d=(onv(l+.004,rad)-onv(l-.004,rad)); d=d.normalized() if d.length>1e-6 else Vector((1,0,0))
    if nm in('原件_十字','原件_圣牌'):
        up=Vector((0,0,1)); zz=(up-d*up.dot(d)).normalized(); o.rotation_quaternion=(Matrix((d,zz.cross(d),zz)) if nm=='原件_圣牌' else Matrix((zz.cross(d),zz,d))).transposed().to_quaternion()
    else: o.rotation_quaternion=d.to_track_quat('Z','X')@Euler((0,0,R.uniform(-.5,.5))).to_quaternion()
    show(o,6.17,None)

def lid(o,t0,t1):
    def f(t): u=cl((t-t0)/(t1-t0)); k=.12*smooth(u/.45)+.88*(u*u*(3-2*u))**1.35; o.rotation_euler=(0,-1.75*(1-min(1,k))-radians(.22)*exp(-((t-t1-.05)/.04)**2)*(t>t1),0)
    f(0); each(o,round(F(t0))-1,round(F(t1+.3)),f,('rotation_euler',))
lid(H['LID_FOOT_HINGE'],6.12,7.12); lid(H['LID_HEAD_HINGE'],6.38,7.40)

AX=O['工作灯_轴']
def swing(t): u=max(0,t-7.40); a=radians(9)*sin(2*pi*u/2.0)*exp(-u*.15)*sm(0,.4,u); AX.rotation_euler=(-.25*a,a,0)
each(AX,round(F(7.3)),N,swing,('rotation_euler',))

PL=Vector((.9515,0,Z0+.541))
pos=[(0,(.78,-.170,.800)),(.6,(.785,-.110,.802)),(1.15,(.80,.030,.822)),(1.5,(.82,.150,.915)),(1.95,(1.06,-.04,1.21)),(2.4,(1.46,-.40,1.385)),(2.85,(1.53,-.46,1.40)),(3.3,(1.42,-.37,1.32)),(3.9,(1.20,-.20,1.185)),(4.7,(1.13,-.155,1.145)),(5.3,(1.17,-.19,1.165)),(5.8,(1.56,-.50,1.33)),(6.3,(2.00,-.88,1.50)),(6.7,(1.97,-.80,1.48)),(7.15,(1.66,-.40,1.34)),(7.6,(1.39,-.13,1.245)),(8.4,(1.285,-.075,1.235)),(10.05,(1.225,-.03,1.232))]
PL=Vector((.9515,0,Z0+.541))
yaw=[(0,16),(.6,17),(1.15,24),(1.55,40),(1.95,57),(2.4,66),(2.85,67)]; pit=[(0,14),(.6,15),(1.15,13),(1.55,2),(1.95,-13),(2.4,-20.5),(2.85,-21)]
look=[(i*.05,path(pos,i*.05)+Vector((-sin(radians(path(yaw,i*.05)))*cos(radians(path(pit,i*.05))),cos(radians(path(yaw,i*.05)))*cos(radians(path(pit,i*.05))),sin(radians(path(pit,i*.05)))))*1.25) for i in range(0,58)]+[(3.3,(.40,.10,.92)),(3.9,(.42,.19,.915)),(4.7,(.46,.205,.910)),(5.3,(.46,.18,.92)),(5.8,(.38,.04,.95)),(6.3,(.30,.0,.965)),(6.7,(.40,.0,.99)),(7.15,(.78,.0,1.09)),(7.6,PL),(10.05,PL)]
foc=[(0,(.70,.30,.90)),(1.15,(.70,.30,.93)),(1.5,(.60,.33,1.0)),(1.95,(.60,.27,.95)),(2.5,(.70,.18,.92)),(3.3,(.40,.22,.90)),(3.88,(.0,.257,.90)),(4.38,(.2325,.257,.90)),(4.70,(.465,.257,.90)),(5.28,(.6975,.257,.90)),(5.8,(.62,.0,.92)),(6.7,(.55,-.03,.96)),(7.1,(.90,.0,1.12)),(7.4,PL),(10,PL)]
cam=camera(N,pos,look,lens=[(0,38),(1.5,30),(2.0,30),(2.4,32),(2.85,33),(3.9,46),(4.7,52),(5.3,50),(5.8,40),(6.3,37),(6.9,46),(7.5,68),(8.4,76),(10,80)],fstop=[(0,3.5),(1.5,4),(2.4,5),(3.7,4.5),(4.8,4.5),(5.8,3.5),(6.8,3.5),(7.4,8),(10,9)],focus=foc,hand=1,seed=6,sway=(.0018,.16),bumps=[(3.31,.10)]+[(b,.035) for a,b in HIT]+[(7.12,.03),(7.41,.05)])
LK.wear(.6,skip=('棺内','天鹅绒','走廊','灯泡','念珠','木屑','夜空','S16_'))
LK.haze(.006,box=((-3.29,-4.69,.01),(3.49,2.34,3.09)))
s.view_settings.exposure=2.3
TX.narr('24个小时以后，他躺在这口棺材的下面一层。',31,151)
TX.finish(bpy.context.scene.camera)
