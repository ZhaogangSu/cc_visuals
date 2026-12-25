"""render script"""
import os,sys; H=os.path.dirname(os.path.abspath(__file__)); RT=os.path.abspath(os.path.join(H,'..','..')); sys.path.insert(0,os.path.join(RT,'lib'))
import bpy,bmesh,json,math,random
import numpy as np
from mathutils import Vector as V,Matrix,Euler,Quaternion,noise
from mathutils.bvhtree import BVHTree
import s05 as S,room05 as R,text3d as T
N=S.begin('05-06');D=bpy.data;SC=bpy.context.scene;f=S.f;rnd=random.Random(506);CHK=bool(os.environ.get('FILM_CHECK'))
R.setup(near=(-1.1,-1.2,.3,2.4),window=.35)
S.hide('钢琴','门厅','门厅地面','行李箱','购物袋','兰花','墙钟')
link=SC.collection.objects.link
SAID=S.said()
L1,L2,L3,L4=[(a,b) for a,b,_,_ in SAID];T1,T2,T3=L1[1],L2[1],L3[1]
HIT=16.17
def sm(a,b,x):
    u=min(1,max(0,(x-a)/(b-a)));return u*u*(3-2*u)
def ob(n,d,p=None,loc=(0,0,0)):
    o=D.objects.new(n,d);link(o);o.parent=p;o.location=loc;return o
def fkey(o,path,fn,frames,index=-1):
    for fr in frames:
        v=fn((fr-1)/30)
        if index<0:setattr(o,path,v)
        else:getattr(o,path)[index]=v
        o.keyframe_insert(path,index=index,frame=fr)
    T._interp(o,'LINEAR',path=path)
def bsdf(m):return next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
def newmat(name,col=(.8,.8,.8),rough=.5,**kw):
    m=D.materials.new(name);m.use_nodes=True;b=bsdf(m);b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough
    for k,v in kw.items():b.inputs[k.replace('_',' ')].default_value=v
    return m
def pmesh(name,vs,fs,mat=None):
    me=D.meshes.new(name);me.from_pydata([tuple(v) for v in vs],[],fs);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    if mat:me.materials.append(mat)
    return me

RUG=D.objects['羊毛地毯'];_bv=BVHTree.FromPolygons([RUG.matrix_world@v.co for v in RUG.data.vertices],[tuple(p.vertices) for p in RUG.data.polygons])
def ground(x,y):
    p,*_=_bv.ray_cast(V((x,y,.5)),V((0,0,-1)));return p.z if p else 0.
def verts(o):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()) if o.modifiers else o;me=e.data;a=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',a);return a.reshape(-1,3)
def hull(P):
    if len(P)>1500:P=P[::len(P)//1500]
    b=bmesh.new()
    for p in P:b.verts.new(p)
    bmesh.ops.convex_hull(b,input=b.verts);q=np.array([v.co for v in b.verts if v.link_faces]);b.free();return q
def settle(P,rot,com=None,sink=.0015,it=60):
    """render script"""
    h=hull(P);c=np.array(com if com is not None else P.mean(0));Q=np.array(rot.to_matrix() if hasattr(rot,'to_matrix') else rot);st=math.radians(8)
    E=lambda M:(M@c)[2]-(h@M.T)[:,2].min()
    e=E(Q)
    for _ in range(400):
        best=None
        for ax in((1,0,0),(0,1,0),(.707,.707,0),(.707,-.707,0)):
            for s in(st,-st):
                M=np.array(Matrix.Rotation(s,3,ax))@Q;x=E(M)
                if x<e-1e-7 and(best is None or x<best[0]):best=(x,M)
        if best:e,Q=best
        else:
            st*=.5
            if st<1e-4:break
    return Matrix(Q),-(h@Q.T)[:,2].min()-sink
def lay(o,P,x,y,rot,sink=.0015,com=None):
    M,z=settle(P,rot,com,sink);q=(np.array(M)@P.T).T;low=q[q[:,2]<q[:,2].min()+.004]
    g=max(ground(x+a[0],y+a[1]) for a in low[::max(1,len(low)//24)]);o.matrix_world=Matrix.Translation((x,y,g+z))@M.to_4x4();o['落地']=1;return o

RES=[]
try:RES=[e for e in json.load(open(os.path.join(RT,'takes','05-05','residue.json'),encoding='utf-8')) if isinstance(e,dict) and not (e.get('who') in S.CN.values() and len(e.get('ch',''))==1)]
except Exception as x:print('!! residue.json 读不到，全用兜底',x)
def kind(e):
    s=str(e.get('object') or e.get('ch') or '')+str(e.get('kind') or '')
    for k,w in(('cushion',('靠枕','靠垫','cushion','pillow')),('cork',('cork','塞','CORK')),('cup',('cup','薯条桶','银杯')),('fry',('fry','fries','薯')),('flute',('flute','FLUTE','香槟杯','酒杯')),('napkin',('napkin','餐巾'))):
        if any(q in s for q in w):return k
    return 'other'
GOT={}
for e in RES:
    if e.get('loc') and len(e['loc'])==3:GOT.setdefault(kind(e),[]).append(e)
FULL='fry' in GOT or len(RES)>6
FALL={'cushion':[{'object':'靠枕3','loc':(-1.62,-.72,.085),'rot':(0,0,.5)}],
 'cork':[{'object':'pr_cork','loc':(-1.8,.3,.026),'rot':(0,0,.7)}],
 'flute':[{'object':'FLUTE_1','loc':(-.93,.60,.05),'rot':(1.5708,0,2.2)}],
 'cup':[{'object':'pr_cup','loc':(-1.50,.42,.05),'rot':(1.5708,0,-.9)}],
 'napkin':[{'object':'pr_napkin','loc':(-.62,.10,.02),'rot':(0,0,.8)}]}
def items(k):
    if k in GOT:return GOT[k]
    if FULL and k not in('cushion','cork'):return []
    return FALL.get(k,[])
def rot(e):
    r=e.get('rot') or (0,0,0);return Quaternion(r) if len(r)==4 else Euler(r)
print('地上：',{k:len(v) for k,v in GOT.items()},'兜底：',[k for k in(*FALL,'fry') if k not in GOT and not(FULL and k not in('cushion','cork'))])
FLOOR=[]

e=items('cushion')[0];cu=D.objects.get(e.get('object') or '') or D.objects['靠枕3'];cu.modifiers.clear() if False else None
CP=verts(cu)*np.array(cu.matrix_world.to_scale());me=D.meshes.new('靠垫落地');src=cu.evaluated_get(bpy.context.evaluated_depsgraph_get()).data if cu.modifiers else cu.data
ext=np.ptp(CP,axis=0);thin=int(ext.argmin());R0=np.array(rot(e).to_matrix())
if abs((R0@np.eye(3)[thin])[2])<.7:R0=R0@np.array({0:Matrix.Rotation(math.pi/2,3,'Y'),1:Matrix.Rotation(math.pi/2,3,'X'),2:Matrix.Identity(3)}[thin])
Mc,_=settle(CP,Matrix(R0));W=(np.array(Mc)@(CP-CP.mean(0)).T).T;cx,cy=e['loc'][:2];lo=W[:,2].min();hi=np.ptp(W[:,2])
gz=ground(cx,cy)+.003;Z=W[:,2]-lo;SQ=.20*hi
flat=np.where(Z<SQ,(Z/SQ)**3*.006,Z-SQ+.006);W2=W.copy();W2[:,2]=flat;bul=1+.045*np.exp(-((Z-SQ)/(.25*hi))**2);W2[:,0]*=bul;W2[:,1]*=bul
CU=D.objects.new('靠垫05',src.copy());link(CU);cu.hide_render=cu.hide_viewport=True;CU.location=(cx,cy,gz);CU.data.vertices.foreach_set('co',W2.astype(np.float32).ravel());CU.data.update();CU['落地']=1
for sl,s0 in zip(CU.material_slots,cu.material_slots):sl.material=s0.material
CU.shape_key_add(name='塌');k1=CU.shape_key_add(name='鼓',from_mix=False);k2=CU.shape_key_add(name='歪',from_mix=False)
h01=np.clip(W2[:,2]/W2[:,2].max(),0,1);rr=np.hypot(W2[:,0],W2[:,1])/np.hypot(W2[:,0],W2[:,1]).max()
a=W2.copy();a[:,2]+=h01**1.3*(.030*(1-.6*rr));k1.data.foreach_set('co',a.astype(np.float32).ravel())
a=W2.copy();a[:,0]+=h01**1.6*.014;a[:,1]-=h01**1.6*.008;a[:,2]+=h01**1.5*.006*np.sin(W2[:,0]*14);k2.data.foreach_set('co',a.astype(np.float32).ravel())
SLUMP=8.15
def puff(t):
    if t<SLUMP:return .80-.012*t+.05*math.sin(t*9.2)*(1-sm(3,7,t))+.22*math.exp(-((t-SLUMP+.12)/.10)**2)
    u=t-SLUMP;return max(0,(.88*math.exp(-u*3.4)*(math.cos(u*13)*.25+.75))*(1-sm(1.0,1.75,u)))
def lean(t):
    A=.55*(1-sm(.5,7.2,t))+.75*math.exp(-((t-SLUMP)/.28)**2);return A*math.sin(t*15.5)*(1-sm(SLUMP+.5,SLUMP+1.4,t))
for kb,fn in((k1,puff),(k2,lean)):
    kb.slider_min=-2;kb.slider_max=2
    for fr in range(1,N+1,1):
        if fr>f(SLUMP+2):break
        kb.value=fn((fr-1)/30);kb.keyframe_insert('value',frame=fr)
T._interp(CU.data.shape_keys,'LINEAR');FLOOR.append(CU)

e=items('cork')[0];ck=D.objects.get('CORK_cork') or D.objects.get(e.get('object') or '');CKP=verts(ck)-verts(ck).mean(0);ck.data=ck.data.copy();ck.data.vertices.foreach_set('co',CKP.astype(np.float32).ravel());ck.data.update()
ax=int(np.ptp(CKP,axis=0).argmax());Mk,zk=settle(CKP,Euler((0,0,0)))
axv=np.array(Mk)@np.eye(3)[ax];Mk=Matrix.Rotation(-math.atan2(axv[1],axv[0]),3,'Z')@Mk
rad=float(np.median(np.sort(CKP[:,[i for i in range(3) if i!=ax]].std(1))[-50:])) or .014;rad=max(.011,float(np.ptp(CKP,axis=0)[[i for i in range(3) if i!=ax]].max())/2)
C0=V(e['loc'][:2]);cc=V((cx,cy));STOP2=T2-.55
side=V((C0-cc)).normalized() if (C0-cc).length>1e-3 else V((0,1));CE=C0+(V((-1.30,-.10))-C0)*min(1,.62/max(.01,(V((-1.30,-.10))-C0).length))
def ckpos(t):
    u=min(1,t/STOP2);s=1-(1-u)**2.1;d=CE-C0;n=V((-d.y,d.x));return C0+d*s+n*.16*math.sin(math.pi*s)*(1-.3*s),s
arc=[0];pp=ckpos(0)[0]
for fr in range(2,N+1):
    q=ckpos((fr-1)/30)[0];arc.append(arc[-1]+(q-pp).length);pp=q
ck.rotation_mode='QUATERNION';lq=None
for fr in range(1,f(STOP2)+22):
    t=(fr-1)/30;p,s=ckpos(t);p2,_=ckpos(min(STOP2,t+.05));p0,_=ckpos(max(0,min(STOP2,t+.05)-.1));dr=p2-p0;yaw=math.atan2(dr.y,dr.x)+math.pi/2 if dr.length>1e-6 else yaw
    back=.30*math.exp(-(t-STOP2)*5)*math.sin((t-STOP2)*17) if t>STOP2 else 0
    ph=arc[fr-1]/rad+back;M=Matrix.Rotation(yaw,3,'Z')@Matrix.Rotation(-ph,3,'X')@Mk;q=M.to_quaternion()
    if lq and lq.dot(q)<0:q=-q
    lq=q;z=-(CKP[::7]@np.array(M).T)[:,2].min();ck.location=(p.x,p.y,ground(p.x,p.y)+z-.0010);ck.rotation_quaternion=q;ck.keyframe_insert('location',frame=fr);ck.keyframe_insert('rotation_quaternion',frame=fr)
T._interp(ck,'LINEAR');FLOOR.append(ck)

def group_lay(root,e,mesh,drop=(),sink=.0015):
    """render script"""
    o=root;bpy.context.view_layer.update();inv=o.matrix_world.inverted();P=verts(mesh);P=np.array([(inv@mesh.matrix_world)@V(p) for p in P[::max(1,len(P)//4000)]]);M,z=settle(P,rot(e),None,sink);q=(np.array(M)@P.T).T;c=(q.min(0)+q.max(0))/2
    x,y=e['loc'][0],e['loc'][1]
    if e.get('_mid',1) and 'loc' in e and e not in RES:x-=c[0];y-=c[1]
    low=q[q[:,2]<q[:,2].min()+.003];g=max(ground(x+a[0],y+a[1]) for a in low[::max(1,len(low)//20)]);o.matrix_world=Matrix.Translation((x,y,g+z))@M.to_4x4()
    for d in drop:
        d.hide_render=d.hide_viewport=True
    FLOOR.append(mesh);mesh['落地']=1
for i,e in enumerate(items('flute')):
    n=str(e.get('object') or '');j=next((k for k in range(3) if n==f'FLUTE_{k}'),{'pr_flute':0,'pr_flute.002':1,'pr_flute.004':2}.get(n,1));r=R.FL[j][0]
    if e['loc'][2]>.3:continue
    gl=next(o for o in r.children_recursive if o.name.startswith('FLUTE_glass'));group_lay(r,e,gl,[o for o in r.children_recursive if o is not gl and not o.name.startswith('FLUTE_dew')])
for e in items('cup')[:1]:
    if e['loc'][2]>.3:continue
    o=D.objects['pr_cup'];M0=o.matrix_world.copy();o.parent=None;o.matrix_world=M0
    for n in('pr_fries.001','pr_fallen'):
        if D.objects.get(n):D.objects[n].hide_render=D.objects[n].hide_viewport=True
    group_lay(o,e,o)
for e in items('napkin')[:1]:
    if e['loc'][2]>.3:continue
    o=D.objects['pr_napkin'];m=next(c for c in o.children if c.type=='MESH');x,y=e['loc'][:2];o.matrix_world=Matrix.Translation((x,y,ground(x,y)-verts(m)[:,2].min()+.001))@rot(e).to_matrix().to_4x4();FLOOR.append(m);m['落地']=1

def frymat():
    m=newmat('薯条05',(.70,.40,.10),.42,Subsurface_Weight=.25,Subsurface_Scale=.003,Coat_Weight=.25,Coat_Roughness=.3);nt=m.node_tree;b=bsdf(m);L=nt.links;n=nt.nodes
    tc=n.new('ShaderNodeTexCoord');nz=n.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=140;nz.inputs['Detail'].default_value=5;L.new(tc.outputs['Object'],nz.inputs['Vector']);at=n.new('ShaderNodeAttribute');at.attribute_name='burn';oi=n.new('ShaderNodeObjectInfo')
    a=n.new('ShaderNodeMath');a.operation='MULTIPLY_ADD';L.new(nz.outputs[0],a.inputs[0]);a.inputs[1].default_value=.55;L.new(at.outputs['Fac'],a.inputs[2]);r=n.new('ShaderNodeValToRGB');L.new(a.outputs[0],r.inputs[0]);q=r.color_ramp.elements
    q[0].position=.16;q[0].color=(.80,.53,.17,1);q[1].position=.95;q[1].color=(.13,.045,.012,1);k=q.new(.5);k.color=(.60,.29,.055,1);hs=n.new('ShaderNodeHueSaturation');L.new(r.outputs[0],hs.inputs['Color']);mr=n.new('ShaderNodeMapRange');L.new(oi.outputs['Random'],mr.inputs[0]);mr.inputs[3].default_value=.72;mr.inputs[4].default_value=1.12;L.new(mr.outputs[0],hs.inputs['Value']);L.new(hs.outputs[0],b.inputs['Base Color'])
    bp=n.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.55;bp.inputs['Distance'].default_value=.0006;n2=n.new('ShaderNodeTexNoise');n2.inputs['Scale'].default_value=520;n2.inputs['Detail'].default_value=4;L.new(tc.outputs['Object'],n2.inputs['Vector']);L.new(n2.outputs[0],bp.inputs['Height']);L.new(bp.outputs[0],b.inputs['Normal']);rr=n.new('ShaderNodeMapRange');L.new(n2.outputs[0],rr.inputs[0]);rr.inputs[3].default_value=.22;rr.inputs[4].default_value=.62;L.new(rr.outputs[0],b.inputs['Roughness']);return m
FM=frymat();FRY=[]
for v in range(9):
    r=random.Random(700+v);Ln=r.uniform(.040,.078);w=r.uniform(.0078,.0098);hh=w*r.uniform(.85,1.05);cv=r.uniform(-.10,.10);nx,ny=26,6;vs=[];burn=[];tw=r.uniform(-.5,.5)
    ring=[(math.copysign(abs(math.cos(a))**.38,math.cos(a)),math.copysign(abs(math.sin(a))**.38,math.sin(a))) for a in[2*math.pi*(j+.5)/20 for j in range(20)]]
    for i in range(nx+1):
        u=i/nx*2-1;tp=(1-max(0,abs(u)-.90)/.10*.42)*(1+.10*noise.noise(V((u*2.3,v*3.1,0))));x=u*Ln/2;bend=cv*Ln*(1-u*u)
        for c,s in ring:
            y,z=c*w/2*tp,s*hh/2*tp;a=tw*u;y,z=y*math.cos(a)-z*math.sin(a),y*math.sin(a)+z*math.cos(a);d=noise.noise(V((x*190+v*9,y*230,z*230)))*.0007;rough=noise.noise(V((y*900,z*900,v)))*.0028*(1 if u>.97 else .4 if u<-.97 else 0)
            vs.append(V((x+rough,y*(1+d/w*2),z*(1+d/w*2)+bend)));burn.append(max(0,abs(u)-.72)*1.5+.25*max(0,abs(c)*abs(s)-.75))
    k=len(ring);fs=[(i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j) for i in range(nx) for j in range(k)]+[tuple(range(k))[::-1],tuple(range(nx*k,nx*k+k))];me=pmesh('薯条05',vs,fs,FM);me.attributes.new('burn','FLOAT','POINT').data.foreach_set('value',burn);FRY.append((me,np.array(vs)))
spots=[]
if 'fry' in GOT:
    for e in GOT['fry']:
        if e['loc'][2]<.25:spots.append((e['loc'][0],e['loc'][1],rot(e)))
elif not FULL:
    c=V((-1.36,.50))
    for i in range(46):
        d=abs(rnd.gauss(0,.30))+.05;a=math.radians(rnd.gauss(-35,48));spots.append((c.x+d*math.cos(a)*1.15,c.y+d*math.sin(a),Euler((rnd.uniform(0,6.28),0,rnd.uniform(0,6.28)))))
put=[]
def clear_of(x,y,r):
    for o in FLOOR:
        if o.name.startswith('薯条05'):continue
        b=[o.matrix_world@V(c) for c in o.bound_box]
        if min(p.x for p in b)-r<x<max(p.x for p in b)+r and min(p.y for p in b)-r<y<max(p.y for p in b)+r:return False
    return all((ckpos(t/4)[0]-V((x,y))).length>r+.02 for t in range(0,44))
bpy.context.view_layer.update()
for i,(x,y,r) in enumerate(spots):
    me,P=FRY[i%9];L_=np.ptp(P[:,0])
    if 'fry' not in GOT and (not clear_of(x,y,L_*.5) or any((V((x,y))-V(q)).length<(L_+l2)*.5*.62 for q,l2 in put)):continue
    o=lay(ob('薯条05',me),P,x,y,r,.0022);put.append(((x,y),L_));FLOOR.append(o)
sv,sf=[],[];r=random.Random(9)
for (x,y),l in put:
    for _ in range(5):
        a,b=x+r.gauss(0,.035),y+r.gauss(0,.035);s=r.choice((.0005,.0007,.0010,.0016));z=ground(a,b)+.004+s*.4;k=len(sv);sv+=[V((a,b,z))+V((r.uniform(.6,1.3)*c.x,r.uniform(.6,1.3)*c.y,r.uniform(.5,1)*c.z))*s for c in map(V,((1,0,0),(0,1,0),(-1,0,0),(0,-1,0),(0,0,1),(0,0,-1)))];sf+=[(k+a_,k+b_,k+c_) for a_,b_,c_ in((0,1,4),(1,2,4),(2,3,4),(3,0,4),(1,0,5),(2,1,5),(3,2,5),(0,3,5))]
if sv:ob('薯条渣',pmesh('薯条渣',sv,sf,newmat('薯条渣',(.55,.28,.07),.7)))
for e in GOT.get('other',[]):
    o=D.objects.get(str(e.get('object') or ''))
    if o:o.matrix_world=Matrix.LocRotScale(V(e['loc']),rot(e),o.matrix_world.to_scale());print('照放',o.name)
    else:print('!! residue 里这件没有对应的东西，跳过',e.get('object') or e.get('ch'))

TZ=.600;LP=R.part('PHONE','msglamp');LC=LP.matrix_world@(sum((V(q) for q in LP.bound_box),V())/8)
def lamp():
    o=LP;o.data=o.data.copy();me=o.data;lo=[min(v.co[i] for v in me.vertices) for i in range(3)];hi=[max(v.co[i] for v in me.vertices) for i in range(3)];c=V([(a+b)/2 for a,b in zip(lo,hi)]);print('红灯罩 毫米',[round((b-a)*1000,1) for a,b in zip(lo,hi)])
    m=newmat('红灯罩05',(.62,.012,.006),.16,Transmission_Weight=.72,IOR=1.49,Subsurface_Weight=.0,Coat_Weight=.6,Coat_Roughness=.05);nt=m.node_tree;n=nt.nodes;L=nt.links;b=bsdf(m)
    tc=n.new('ShaderNodeTexCoord');d=n.new('ShaderNodeVectorMath');d.operation='DISTANCE';L.new(tc.outputs['Object'],d.inputs[0]);d.inputs[1].default_value=c+V((0,0,-.0015));mr=n.new('ShaderNodeMapRange');mr.interpolation_type='SMOOTHERSTEP';L.new(d.outputs['Value'],mr.inputs[0]);mr.inputs[1].default_value=.0035;mr.inputs[2].default_value=.0125;mr.inputs[3].default_value=1;mr.inputs[4].default_value=.10
    pw=n.new('ShaderNodeValue');pw.name='亮';mu=n.new('ShaderNodeMath');mu.operation='MULTIPLY';L.new(mr.outputs[0],mu.inputs[0]);L.new(pw.outputs[0],mu.inputs[1]);b.inputs['Emission Color'].default_value=(1,.022,.008,1);L.new(mu.outputs[0],b.inputs['Emission Strength'])
    wv=n.new('ShaderNodeTexWave');wv.inputs['Scale'].default_value=190;wv.bands_direction='X';L.new(tc.outputs['Object'],wv.inputs['Vector']);bp=n.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.18;bp.inputs['Distance'].default_value=.0004;L.new(wv.outputs[0],bp.inputs['Height']);L.new(bp.outputs[0],b.inputs['Normal'])
    o.material_slots[0].material=m
    bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=24,v_segments=12,radius=.0017);bme=D.meshes.new('灯珠');bm.to_mesh(bme);bm.free();be=D.objects.new('灯珠05',bme);link(be);be.parent=o;be.location=c+V((0,0,-.0012));mb=D.materials.new('灯珠LOOK');mb.use_nodes=True;nt2=mb.node_tree;nt2.nodes.clear();em=nt2.nodes.new('ShaderNodeEmission');em.inputs[0].default_value=(1,.10,.035,1);nt2.links.new(em.outputs[0],nt2.nodes.new('ShaderNodeOutputMaterial').inputs[0]);bme.materials.append(mb);be.visible_shadow=False
    d=D.lights.new('红灯05','POINT');d.color=(1,.03,.012);d.shadow_soft_size=.005;g=ob('红灯05',d,None,LC+V((0,0,.012)));g.visible_camera=g.visible_glossy=g.visible_transmission=False
    def lvl(t):
        x=0
        for a,b_ in(L1,L2):x+=sm(a,a+.15,t)*(1-sm(b_-.2,b_,t))
        return 1-.16*x*(.5+.5*noise.noise(V((t*5.5,3.1,0)))+.35*noise.noise(V((t*11,8,0))))
    for fr in range(1,f(L2[1])+4,2):
        v=lvl((fr-1)/30);pw.outputs[0].default_value=.62*v;pw.outputs[0].keyframe_insert('default_value',frame=fr);em.inputs[1].default_value=7*v;em.inputs[1].keyframe_insert('default_value',frame=fr);d.energy=.011*v;d.keyframe_insert('energy',frame=fr)
lamp()

GP=V((-1.527,-2.598,TZ));SURF=.0305;RIM=.094
def cr(P,u):
    k=len(P)-1;x=u*k;i=min(k-1,int(x));t=x-i;g=lambda j:P[max(0,min(k,j))];return tuple(.5*(2*g(i)[a]+(g(i+1)[a]-g(i-1)[a])*t+(2*g(i-1)[a]-5*g(i)[a]+4*g(i+1)[a]-g(i+2)[a])*t*t+(3*g(i)[a]-g(i-1)[a]-3*g(i+1)[a]+g(i+2)[a])*t**3) for a in(0,1))
OUT=[(.0,.0006),(.018,.0004),(.0255,.0010),(.0325,.0060),(.0395,.0170),(.0428,.0300),(.0428,.0440),(.0402,.0600),(.0368,.0760),(.0338,RIM)]
prof=[cr(OUT,i/80) for i in range(81)]
def rout(z):return float(np.interp(z,[p[1] for p in prof[12:]],[p[0] for p in prof[12:]]))
def rin(z):return max(0.,rout(z)-.0012) if z>.012 else rout(.012)*math.sqrt(max(0,(z-.0062)/(.012-.0062)))*.97
def lathe(pts,seg=128,cap=True):
    vs=[];fs=[]
    for r,z in pts:vs+=[(r*math.cos(2*math.pi*i/seg),r*math.sin(2*math.pi*i/seg),z) for i in range(seg)]
    n=len(pts);fs=[(j*seg+i,j*seg+(i+1)%seg,(j+1)*seg+(i+1)%seg,(j+1)*seg+i) for j in range(n-1) for i in range(seg)]
    if cap:
        a=len(vs);vs+=[(0,0,pts[0][1]),(0,0,pts[-1][1])];fs+=[(a,(i+1)%seg,i) for i in range(seg)]+[(a+1,(n-1)*seg+i,(n-1)*seg+(i+1)%seg) for i in range(seg)]
    return vs,fs
def clear(name,ior,tint=(1,1,1),rough=0.,absorb=None,shadow=(.92,.92,.92)):
    """render script"""
    m=D.materials.new(name+'_LOOK玻璃');m.use_nodes=True;nt=m.node_tree;n=nt.nodes;L=nt.links;b=bsdf(m);out=next(x for x in n if x.type=='OUTPUT_MATERIAL');b.inputs['Base Color'].default_value=(*tint,1);b.inputs['Roughness'].default_value=rough;b.inputs['IOR'].default_value=ior;b.inputs['Transmission Weight'].default_value=1
    lp=n.new('ShaderNodeLightPath');tr=n.new('ShaderNodeBsdfTransparent');tr.inputs[0].default_value=(*shadow,1);mx=n.new('ShaderNodeMixShader');L.new(lp.outputs['Is Shadow Ray'],mx.inputs[0]);L.new(b.outputs[0],mx.inputs[1]);L.new(tr.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],out.inputs[0])
    if absorb:
        va=n.new('ShaderNodeVolumeAbsorption');va.inputs['Color'].default_value=(*absorb[0],1);va.inputs['Density'].default_value=absorb[1];L.new(va.outputs[0],out.inputs['Volume'])
    return m
MG=clear('矮酒杯',1.50);MW=clear('杯里香槟',1.343,absorb=((.93,.70,.26),34),shadow=(.95,.82,.52));MD=clear('水珠05',1.333)
CUP=D.objects.new('矮酒杯_根',None);link(CUP);CUP.location=GP
o_=[(r,z) for r,z in prof if r>.0005];top=o_[-1];lip=[(top[0]-.0006+.0006*math.cos(a),top[1]+.0006*math.sin(a)) for a in(.5,1.1,1.6,2.1,2.6)];in_=[(rin(z),z) for z in np.linspace(RIM-.0004,.0125,46)]+[(rin(z),z) for z in(.0110,.0095,.0082,.0072,.0066,.0063)]
v_,f_=lathe(o_+lip+in_);GL=ob('矮酒杯',pmesh('矮酒杯',v_,f_,MG),CUP)

wr=rin(SURF)+.00012;side=[(rin(z)+.00012,z) for z in(.0064,.0070,.0080,.0095,.0115,.0140,.0175,.0210,.0245,.0275,.0292)];men=lambda r:.0011*math.exp(-(wr-r)/.0011)
topr=[wr*(1-(i/56)**1.0) for i in range(57)][:-1];v_,f_=lathe(side+[(r,SURF+men(r)) for r in topr],160);WN=ob('杯里香槟',pmesh('杯里香槟',v_,f_,MW),CUP)
aT=WN.data.attributes.new('top','FLOAT','POINT');aT.data.foreach_set('value',[sm(0,.0012,(wr-math.hypot(x,y))) if z>.0300 else 0. for x,y,z in v_])
CAMDIR=V((-.70,.52)).normalized()
da=math.atan2(CAMDIR.y,CAMDIR.x)+math.pi-.62;DZ=.0800;DR=rin(DZ)
DP=V((math.cos(da)*(DR-.0023),math.sin(da)*(DR-.0023),0))

class G:
    """render script"""
    def __init__(s,name):s.t=D.node_groups.new(name,'GeometryNodeTree');s.t.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');s.t.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');s.i=s.t.nodes.new('NodeGroupInput');s.o=s.t.nodes.new('NodeGroupOutput');s.time=s.t.nodes.new('GeometryNodeInputSceneTime').outputs['Seconds'];s.time=s.m('SUBTRACT',s.time,1/30)
    def n(s,ty,**k):
        x=s.t.nodes.new(ty)
        for a,b in k.items():setattr(x,a,b)
        return x
    def set(s,sock,v):
        if hasattr(v,'is_output'):s.t.links.new(v,sock)
        else:sock.default_value=v
    def m(s,op,*a):
        x=s.n('ShaderNodeMath',operation=op)
        for i,v in enumerate(a):s.set(x.inputs[i],v)
        return x.outputs[0]
    def attr(s,name):
        x=s.n('GeometryNodeInputNamedAttribute',data_type='FLOAT');x.inputs['Name'].default_value=name;return x.outputs['Attribute']
    def xyz(s):p=s.n('GeometryNodeInputPosition');q=s.n('ShaderNodeSeparateXYZ');s.t.links.new(p.outputs[0],q.inputs[0]);return q.outputs
    def vec(s,x,y,z):
        c=s.n('ShaderNodeCombineXYZ')
        for i,v in enumerate((x,y,z)):s.set(c.inputs[i],v)
        return c.outputs[0]
    def val(s,name):x=s.n('ShaderNodeValue');x.name=name;return x.outputs[0]

g=G('酒面05');m=g.m;x,y,z=g.xyz();dist=lambda px,py:m('SQRT',m('ADD',m('POWER',m('SUBTRACT',x,px),2),m('POWER',m('SUBTRACT',y,py),2)))
A=g.val('细纹');r_=dist(0,0);t=g.time
w1=m('SINE',m('SUBTRACT',m('MULTIPLY',r_,2*math.pi/.0068),m('MULTIPLY',t,34.)));w2=m('SINE',m('ADD',m('ADD',m('MULTIPLY',x,620.),m('MULTIPLY',y,390.)),m('MULTIPLY',t,27.)));w3=m('SINE',m('SUBTRACT',m('MULTIPLY',y,810.),m('MULTIPLY',t,31.)))
fine=m('MULTIPLY',A,m('ADD',m('MULTIPLY',w1,.6),m('ADD',m('MULTIPLY',w2,.25),m('MULTIPLY',w3,.2))))
u=m('MAXIMUM',m('SUBTRACT',t,HIT),0.);on=m('GREATER_THAN',t,HIT)
def ring(px,py,amp):
    d=dist(px,py);e=m('SUBTRACT',d,m('MULTIPLY',u,.092));wid=m('ADD',.0042,m('MULTIPLY',u,.0085));en=m('EXPONENT',m('MULTIPLY',m('POWER',m('DIVIDE',e,wid),2),-1.));return m('MULTIPLY',m('MULTIPLY',m('COSINE',m('MULTIPLY',e,2*math.pi/.0078)),en),m('DIVIDE',amp,m('SQRT',m('ADD',1.,m('MULTIPLY',d,55.)))))
Pd=DP;im=V((DP.x,DP.y)).normalized()*(2*wr-V((DP.x,DP.y)).length)
rg=m('MULTIPLY',m('ADD',ring(Pd.x,Pd.y,.00046),ring(im.x,im.y,.00030)),m('EXPONENT',m('MULTIPLY',u,-1.35)))
d0=dist(Pd.x,Pd.y);pit=m('MULTIPLY',m('MULTIPLY',m('EXPONENT',m('MULTIPLY',m('POWER',m('DIVIDE',d0,.0026),2),-1.)),m('SINE',m('MULTIPLY',u,42.))),m('MULTIPLY',m('EXPONENT',m('MULTIPLY',u,-9.)),-.0022))
dz=m('MULTIPLY',m('ADD',fine,m('MULTIPLY',on,m('ADD',rg,pit))),g.attr('top'));sp=g.n('GeometryNodeSetPosition');g.t.links.new(g.i.outputs[0],sp.inputs['Geometry']);g.t.links.new(g.vec(0.,0.,dz),sp.inputs['Offset']);g.t.links.new(sp.outputs[0],g.o.inputs[0])
WN.modifiers.new('波','NODES').node_group=g.t
def fineA(t):
    a=0
    for (p,q),k in((L1,.8),(L2,1.),(L3,.75)):a=max(a,k*sm(p-.1,p+.25,t)*(1-sm(q-(.1 if q!=T3 else 2.0),q+(.7 if q!=T3 else 0),t)))
    a=max(a,.34*(1-sm(10.6,T3,t)));return .000115*a*(1+.35*math.sin(t*6.1)) if t<T3 else 0
for fr in range(1,f(T3)+3):A.default_value=fineA((fr-1)/30);A.keyframe_insert('default_value',frame=fr)
T._interp(g.t,'LINEAR')

r=random.Random(77);pts=[];at={k:[] for k in('gz','per','ph','die','rad')}
for i in range(150):
    a=r.uniform(0,2*math.pi);z=r.uniform(.0085,.0270);stuck=i<95
    rr=(rin(z)-.0004) if stuck else r.choice((.004,.013,.021,.029))*r.uniform(.96,1.04);q=r.random()
    die=L3[0]-1.2+(T3-L3[0]+1.05)*(q**.75);pts.append((rr*math.cos(a),rr*math.sin(a),z if stuck else .0085));at['gz'].append(z);at['per'].append(0 if stuck else r.uniform(.55,.95));at['ph'].append(r.random());at['die'].append(die);at['rad'].append(r.uniform(.00022,.00060) if stuck else r.uniform(.00020,.00036))
me=D.meshes.new('气泡05');me.from_pydata(pts,[],[])
for k,v in at.items():me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',v)
BB=ob('气泡05',me,CUP);g=G('气泡05');m=g.m;x,y,z=g.xyz();t=g.time;die,per,rad_=g.attr('die'),g.attr('per'),g.attr('rad');isr=m('GREATER_THAN',per,.01)
TOPZ=SURF-.0004;rise_s=m('MINIMUM',m('ADD',z,m('MULTIPLY',m('POWER',m('MAXIMUM',m('SUBTRACT',t,die),0.),1.6),.12)),TOPZ)
fr_=m('FRACT',m('ADD',m('DIVIDE',t,m('MAXIMUM',per,.1)),g.attr('ph')));rise_r=m('ADD',.0085,m('MULTIPLY',m('POWER',fr_,1.25),TOPZ-.0085))
zz=m('ADD',m('MULTIPLY',isr,rise_r),m('MULTIPLY',m('SUBTRACT',1.,isr),rise_s));sp=g.n('GeometryNodeSetPosition');g.t.links.new(g.i.outputs[0],sp.inputs['Geometry']);g.t.links.new(g.vec(x,y,zz),sp.inputs['Position'])
gone=m('ADD',m('MULTIPLY',isr,m('GREATER_THAN',t,die)),m('MULTIPLY',m('SUBTRACT',1.,isr),m('GREATER_THAN',t,m('ADD',die,.30))));dl=g.n('GeometryNodeDeleteGeometry',domain='POINT');g.t.links.new(sp.outputs[0],dl.inputs[0]);g.t.links.new(m('GREATER_THAN',m('ADD',gone,m('GREATER_THAN',t,T3)),.5),dl.inputs['Selection'])
ic=g.n('GeometryNodeMeshIcoSphere');ic.inputs['Radius'].default_value=1;ic.inputs['Subdivisions'].default_value=3;ss=g.n('GeometryNodeSetShadeSmooth');g.t.links.new(ic.outputs[0],ss.inputs[0]);MB=clear('气泡05',1/1.343);sm_=g.n('GeometryNodeSetMaterial');sm_.inputs['Material'].default_value=MB;g.t.links.new(ss.outputs[0],sm_.inputs[0])
ip=g.n('GeometryNodeInstanceOnPoints');g.t.links.new(dl.outputs[0],ip.inputs['Points']);g.t.links.new(sm_.outputs[0],ip.inputs['Instance']);g.t.links.new(m('MULTIPLY',rad_,m('ADD',.55,m('MULTIPLY',.45,m('ADD',fr_,m('SUBTRACT',1.,isr))))),ip.inputs['Scale']);g.t.links.new(ip.outputs[0],g.o.inputs[0]);BB.modifiers.new('泡','NODES').node_group=g.t

def beads():
    r=random.Random(31);vs,fs=[],[];b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=2,radius=1);U=[v.co.copy() for v in b.verts];F=[[v.index for v in q.verts] for q in b.faces];b.free();P=[]
    for i in range(900):
        z=r.uniform(.006,.0315)if r.random()<.93 else r.uniform(.03,.05);a=r.uniform(0,2*math.pi);s=min(.0015,.00028*math.exp(r.gauss(.35,.55)))*(1.15 if z<.016 else .8)
        if noise.noise(V((math.cos(a)*2.2,math.sin(a)*2.2,z*60)))<-.08:continue
        R_=rout(z);p=V((R_*math.cos(a),R_*math.sin(a),z))
        if any((p-q).length<(s+t_)*.92 for q,t_ in P):continue
        P.append((p,s));n=V((math.cos(a),math.sin(a),(rout(z-.001)-rout(z+.001))/.002)).normalized();t1=n.cross(V((0,0,1))).normalized();t2=t1.cross(n);k=len(vs)
        vs+=[p+(t1*c.x*(1+.12*math.sin(i))+t2*(c.y*(1.12 if c.y<0 else 1)))*s+n*(max(-.12,c.z)*s*.55) for c in U];fs+=[[k+q for q in w] for w in F]
    return pmesh('冷凝水',vs,fs,MD)
ob('冷凝水05',beads(),CUP)

b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=4,radius=1);me=D.meshes.new('水滴05');b.to_mesh(me);b.free();me.materials.append(MD);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));DR_=ob('水滴05',me,CUP);RD=.0021;FALLT=math.sqrt(2*(DZ-.0025-SURF)/9.81);LET=HIT-FALLT
for v in me.vertices:v.co.z=v.co.z if v.co.z<0 else v.co.z*1.0
nw=V((math.cos(da),math.sin(da),0))
def drop(t):
    if t<LET:
        k=.34+.66*sm(12.6,LET-.1,t)**1.2;sag=1+.50*sm(LET-1.0,LET,t);s=RD*k;return nw*(rin(DZ)-s*.72)+V((0,0,DZ-s*(sag-1)*.9-.0012*sm(LET-.8,LET,t))),(s*.92,s*.92,s*sag)
    u=t-LET;return V((DP.x,DP.y,DZ-.0025-.5*9.81*u*u)),(RD*.97,RD*.97,RD*(1.12 if u<.05 else 1.))
for fr in[*range(1,f(12),30),*range(f(12),f(HIT)+1)]:
    p,s=drop((fr-1)/30);DR_.location=p;DR_.scale=s;DR_.keyframe_insert('location',frame=fr);DR_.keyframe_insert('scale',frame=fr)
T._interp(DR_,'LINEAR')
for fr,h in((1,False),(f(HIT)+1,True)):DR_.hide_render=h;DR_.keyframe_insert('hide_render',frame=fr)
DR_.hide_render=False
dot=ob('水滴剩的',me,CUP,nw*(rin(DZ)-.0004)+V((0,0,DZ+.0005)));dot.scale=(.0009,.0009,.0011)

CH=D.objects['水晶吊灯'];c0=CH.location.copy();PV=V((c0.x,c0.y,3.21));ew=lambda t:(1-sm(.0,T1,t))**1.15*.92+.0
def sway(t):e=ew(t);return math.radians(2.6)*e*math.sin(2*math.pi*t/1.95+.6),math.radians(1.7)*e*math.sin(2*math.pi*t/2.05+2.1)
CH.rotation_mode='XYZ';rz=CH.rotation_euler.z
for fr in range(1,f(T1)+3):
    ax_,ay_=sway((fr-1)/30);M=Matrix.Rotation(ax_,3,'X')@Matrix.Rotation(ay_,3,'Y');CH.location=PV+M@(c0-PV);CH.rotation_euler=(M@Matrix.Rotation(rz,3,'Z')).to_euler();CH.keyframe_insert('location',frame=fr);CH.keyframe_insert('rotation_euler',frame=fr)
T._interp(CH,'LINEAR');r=random.Random(58);FR=list(range(1,f(T1)+4,3))
for o in D.collections['水晶吊灯'].objects:
    if not o.name.startswith(('坠中','坠大')):continue
    a=math.radians(r.uniform(3,7));hz=r.uniform(1.5,1.9);p_=r.uniform(0,6)
    for fr in FR:
        t_=(fr-1)/30;v=a*ew(t_)*math.sin(2*math.pi*hz*t_+p_);o.delta_rotation_euler=(v,v*.6,0);o.keyframe_insert('delta_rotation_euler',frame=fr)

def lit(o,pairs):
    d=o.data;e=d.energy
    for t_,v in pairs:d.energy=e*v;d.keyframe_insert('energy',frame=f(t_))
    return o
sp_=D.lights.new('灯影05','SPOT');sp_.energy=95;sp_.color=(1,.66,.34);sp_.shadow_soft_size=.012;sp_.spot_size=math.radians(125);sp_.spot_blend=.5;so=ob('灯影05',sp_,None,(c0.x,c0.y,2.80));so.visible_camera=False
lit(so,[(0,1),(T1,.80),(T2,.20),(11.4,0)])
k1_=lit(R.key(at=(-2.55,-1.75,.95),to=(-1.25,.15,.0),e=9.,size=(.14,.14)),[(0,1),(T1,.9),(T2,.42),(12.0,.04),(13.6,0)])
k2_=lit(R.key(at=(-1.02,-2.98,1.02),to=tuple(GP+V((0,0,.04))),e=1.15,size=(.05,.16),col=(1.,.70,.42)),[(0,.5),(9,1),(12.5,.8),(14.4,.42),(17,.36)])
k3_=lit(R.glow(at=(-1.33,-2.86,.80),to=tuple(GP+V((0,0,.02))),e=.10,size=(.06,.10)),[(0,1),(11,1),(14.4,.30),(17,.26)])
S.dim('灯_台灯',[(0,1),(T1,.9),(T2,.42),(T3,.10),(14.4,.03),(17,.02)])
S.dim('灯_窗引导',[(0,1),(10,.7),(14.4,.25),(17,.22)])
for g_ in('灯_壁灯','灯_画灯','灯_吊灯','灯_门厅'):S.dim(g_,[(0,1),(T1,.6),(T3,.05),(14.4,0)])

END=GP+V((CAMDIR.x*.455,CAMDIR.y*.455,.112))

KEY=[(0.,(-.62,1.36,.125),(-1.20,.12,.050),50,(-1.02,.62,.03),5.6),
 (3.0,(-.86,.92,.105),(-1.36,-.30,.075),50,(-1.18,.22,.03),5.6),
 (5.8,(-1.02,.50,.105),(-1.46,-.70,.085),50,(-1.45,-.52,.09),5.6),
 (8.3,(-1.10,.02,.125),(-1.50,-1.00,.110),50,(-1.46,-.62,.09),5.6),
 (10.1,(-1.17,-.72,.24),(-1.46,-2.45,.46),52,(-1.45,-2.52,.62),5.6),
 (11.8,(-1.48,-1.52,.60),(-1.46,-2.60,.640),58,(-1.52,-2.59,.64),7.1),
 (13.2,(-1.74,-2.04,.700),(-1.475,-2.605,.640),64,(-1.52,-2.60,.635),9.),
 (14.6,tuple(END+V((-.022,.028,.004))),(-1.4895,-2.614,.6425),68,(-1.512,-2.606,.64),11.),
 (17.,tuple(END),(-1.489,-2.615,.6425),69,(-1.512,-2.606,.64),11.)]
if FULL and os.path.exists(os.path.join(H,'path.json')):KEY=[tuple(k) for k in json.load(open(os.path.join(H,'path.json')))]
def bake_path():
    fr=np.arange(-40,N+41);t=np.clip((fr-1)/30,0,17);A=np.array([[*S._cr([(k[0],V(k[1])) for k in KEY],x),*S._cr([(k[0],V(k[2])) for k in KEY],x),*S._cr([(k[0],V(k[4])) for k in KEY],x),*S._cr([(k[0],V((k[3],k[5],0))) for k in KEY],x)[:2]] for x in t])
    s=17;w=np.exp(-.5*(np.arange(-40,41)/s)**2);w/=w.sum();B=np.stack([np.convolve(np.pad(A[:,i],40,mode='edge'),w,'valid') for i in range(A.shape[1])],1);return {int(a):b for a,b in zip(fr,B)}
PATH=bake_path();cd=D.cameras.new('CAM');cam=D.objects.new('CAM',cd);link(cam);SC.camera=cam;cd.clip_start=.01;cd.clip_end=5000;cd.dof.use_dof=True;cam.rotation_mode='QUATERNION';lq=None
for fr in range(0,N+2):
    a=PATH[fr];t_=(fr-1)/30;p,q,foc=V(a[:3]),V(a[3:6]),V(a[6:9]);sh=.34*(1-.80*sm(10.5,14.4,t_));n_=lambda k,sp:noise.noise(V((t_*sp+k*17.3+6,k*3.1,4.2)));dd=(q-p).length;w=.006*sh
    p=p+V((n_(1,.55),n_(2,.6),n_(3,.7)))*w*1.6+V((n_(4,2.1),n_(5,2.4),n_(6,2.7)))*w*.22;q=q+V((n_(7,.5),n_(8,.45),n_(9,.6)))*dd*w*1.2+V((n_(10,2.0),n_(11,2.2),n_(12,2.5)))*dd*w*.2
    r_=(q-p).to_track_quat('-Z','Y')@Quaternion((0,0,1),math.radians(n_(13,.4)*.5*sh))
    if lq and lq.dot(r_)<0:r_=-r_
    lq=r_;cam.location=p;cam.rotation_quaternion=r_;cam.keyframe_insert('location',frame=fr);cam.keyframe_insert('rotation_quaternion',frame=fr);cd.lens=a[9];cd.keyframe_insert('lens',frame=fr);cd.dof.focus_distance=max(.1,-(r_.inverted()@(foc-p)).z);cd.dof.keyframe_insert('focus_distance',frame=fr);cd.dof.aperture_fstop=a[10];cd.dof.keyframe_insert('aperture_fstop',frame=fr)
T._interp(cam,'LINEAR');T._interp(cd,'LINEAR');SC.frame_set(1)
if CHK:exec(open(os.path.join(H,'check.py'),encoding='utf-8').read())
R.done(cam)
