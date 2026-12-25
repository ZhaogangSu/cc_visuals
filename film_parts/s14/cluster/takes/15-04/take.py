"""render script"""
import sys,os,math,random
HERE=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.dirname(HERE),os.path.join(HERE,'..','..','lib')]
import bpy,bmesh,time
_t=time.time()
def tick(n):
    if os.environ.get('TAKE_INFO'):print('INFO t',n,round(time.time()-_t,1),flush=True)
import s15kit as K,text3d as T,s15_look as LOOK,s15_dress as DR,s15_props as PR,s15_gap as GP,s15_yukonx as YX,s15_roses as RO
from mathutils import Vector,Matrix,Quaternion,Euler,noise
from mathutils.bvhtree import BVHTree
N=410;V=Vector;D=bpy.data;rad=math.radians;S=K.start(N);S.frame_set(1);K.snow_near(1.3)
for o in list(D.collections['火花'].all_objects):o.hide_render=True
H=K.hearse();Y=K.yukon();CAR=YX.apply(Y,dirt=1.1)
for n in('育空_气囊_主','育空_气囊_副','育空_侧气帘','育空_侧气帘.001','育空_白汽'):
    if n in D.objects:D.objects.remove(D.objects[n])
for n in('ROSE_0','ROSE_1','ROSE_2','ROSE_3'):D.objects[n].hide_render=True
def nz(*a):return noise.noise(V(a))

_K={};_O={}
def kk(o,path,f):
    v=getattr(o,path);i=o.as_pointer();_O[i]=o;_K.setdefault(i,{}).setdefault(path,{})[round(f)]=tuple(v) if hasattr(v,'__len__') else (float(v),)
def show(objs,a=None,b=None):
    for o in objs:
        d=[(0,True),(a,False)] if a is not None else [(0,False)]
        if b is not None:d+=[(b,True)]
        for path in('hide_render','hide_viewport'):_O[o.as_pointer()]=o;_K.setdefault(o.as_pointer(),{})[path]={f:(float(h),) for f,h in d}
def flush():
    for i,pp in _K.items():
        o=_O[i];ad=o.animation_data or o.animation_data_create()
        if not ad.action:ad.action=D.actions.new(o.name+'_动')
        for path,kv in pp.items():
            fs=sorted(kv);n=len(kv[fs[0]]);ip=0 if 'hide' in path else 1
            for c in range(n):
                fc=ad.action.fcurve_ensure_for_datablock(o,path,index=c) if n>1 or path in('location',) else ad.action.fcurve_ensure_for_datablock(o,path)
                fc.keyframe_points.clear();fc.keyframe_points.add(len(fs));fc.keyframe_points.foreach_set('co',[x for f in fs for x in(f,kv[f][c])]);fc.keyframe_points.foreach_set('interpolation',[ip]*len(fs));fc.update()
    _K.clear()

FB=300
def hv(f):
    return K.smooth([(0,16.8),(FB,16.6),(FB+26,11.2),(368,11.0),(392,13.4),(412,15.5)],f)
_y={N:-34.}
for f in range(N,-4,-1):_y[f-1]=_y[f]+hv(f-.5)/30
for f in range(N,N+5):_y[f+1]=_y[f]-hv(f+.5)/30
def tab(f):
    a=math.floor(f);return _y[a]+(_y[a+1]-_y[a])*(f-a)
hy=tab
def gap(f):return K.smooth([(-4,27),(100,25),(180,21.5),(240,18.2),(292,15.2),(330,10.6),(370,9.3),(N,9),(N+4,9)],f)
def yy(f):return hy(f)+gap(f)
FH=next(f for f in range(60,260) if yy(f)-1.0<109.5)
FC=FH-34
def hx(f):return K.smooth([(0,.6),(60,-.7),(120,.5),(180,-.5),(240,.35),(290,-.25),(306,.22),(322,-.10),(345,.04),(N,0)],f)
def yx(f):return K.smooth([(0,-.6),(30,-.1),(58,-1.1),(FH-68,-1.7),(FH-34,.55),(FH-16,3.95),(FH-1,6.10),(FH+6,6.19),(FH+23,6.19),(FH+34,5.3),(FH+54,3.2),(FH+82,1.2),(FH+108,-.1),(FH+136,.35),(330,-.15),(365,.05),(N,0)],f)
def head(xf,yf,f):return math.degrees(math.atan2(xf(f+2)-xf(f-2),yf(f-2)-yf(f+2)))
def lat(xf,f):return (xf(f+3)-2*xf(f)+xf(f-3))*100
CT=[f for f in range(FH,FH+60) if 93.0<yy(f)-.4<104.7 and yx(f)>6.12]

HIT=[(FC-3,.25,0,.010),(FC,.3,.1,.010),(FC+3,.9,2.6,.045),(FH,.6,-1.3,.040)]+[(f,.12,-.45*(1 if i%2 else .5),.010) for i,f in enumerate(CT[::5])]
def spr(f):
    p=r=z=0
    for t,a,b,_ in HIT:
        u=(f-t)/30
        if u>=0:q=math.exp(-u*6)*math.sin(u*17);p+=a*q*2.6;r+=b*q*1.8;z+=a*q*.03
    u=(f-(FB+6))/30
    p+=1.0*K.ease(u/.35)*(1-K.ease((u-.9)/.5)) if u>0 else 0
    return V((0,0,z+.006*nz(f*.33,1,7))),(p+.35*nz(f*.21,9,2),max(-4,min(4,-.55*lat(yx,f)))+r+.3*nz(f*.25,3,3),0)
def ypose(f):
    kick=sum(k*math.exp(-(f-t)/9)*math.sin((f-t)*.42) for t,k in((FC+3,-3.2),(FH,2.0)) if f>=t);sc=.35 if CT and CT[0]-2<=f<=CT[-1]+1 else 1
    return V((yx(f),yy(f),0)),(head(yx,yy,f)*1.1+kick*sc+.9*nz(f*.07,4,0)*sc)
K.path(Y,N,lambda f:(ypose(f)[0],(0,0,ypose(f)[1])));K.wheels(Y,N,lambda f:yy(0)-yy(f),.41)
SP=D.objects.new('簧上',None);S.collection.objects.link(SP);SP.parent=Y
for o in list(Y.children):
    if o is not SP and not o.name.startswith(('育空_轮_','yukon_steer_')):o.parent=SP;o.matrix_parent_inverse=Matrix()
K.path(SP,N,spr)
def eul(d):return Euler([rad(a) for a in d]).to_matrix().to_4x4()
def ymat(f):
    a,r=ypose(f);l,e=spr(f);return Matrix.Translation(a)@eul((0,0,r))@Matrix.Translation(l)@eul(e)
def brk(f):return K.ease((f-FB)/7)*(1-K.ease((f-372)/12))
K.path(H,N,lambda f:((hx(f),hy(f),.004*nz(f*.4,5,5)),(.25*nz(f*.2,1,1)+1.3*brk(f),max(-3,min(3,-.55*lat(hx,f))),head(hx,hy,f)*1.2+.7*nz(f*.06,8,1)+brk(f)*1.4*math.sin((f-FB)*.21)*math.exp(-max(0,f-FB)/28))))
def swap_hearse(root,OFF=.80):
    for o in list(root.children_recursive):D.objects.remove(o)
    with D.libraries.load(os.path.join(HERE,'..','..','hero','hearse.blend')) as(a,b):b.collections=['HERO_hearse']
    c=b.collections[0];S.collection.children.link(c);O={o.name.split('.')[0]:o for o in c.all_objects};h=O['HEARSE_ROOT'];h.parent=root;h.matrix_parent_inverse=Matrix();h.location=(0,OFF,0);h.rotation_euler=(0,0,math.pi)
    for k,v in dict(head=.55,drl=.8,tail=.8,brake=0.,plate=.5,salt=.45,wet=.75,dust=.10,wear=.35,frost=.35).items():h[k]=v
    for w in('FL','FR','RL','RR'):
        for f in range(0,N+2):O['WHEEL_'+w].rotation_euler=(-(hy(0)-hy(f))/.3815,0,0);kk(O['WHEEL_'+w],'rotation_euler',f)
    for f,v in((1,0.),(FB-1,0.),(FB+1,1.),(371,1.),(375,0.)):h['brake']=v;h.keyframe_insert('["brake"]',frame=f)
    return O
HO=swap_hearse(H)

def toss(o,f0,P,v,w,life,floor=.0,q0=None,drag=.02,e=.35,vis=True):
    P=V(P);v=V(v);w=V(w);Q=q0.copy() if q0 else Quaternion();o.rotation_mode='QUATERNION'
    for f in range(f0,min(N+1,f0+life)+1):
        o.location=P;o.rotation_quaternion=Q;kk(o,'location',f);kk(o,'rotation_quaternion',f)
        v=v*(1-drag);v.z-=9.8/30;P=P+v/30
        if P.z<floor and v.z<0:P.z=floor;v.z*=-e;v.x*=.72;v.y*=.72;w=w*.6
        a=w.length/30
        if a>1e-4:Q=Quaternion(w.normalized(),a)@Q
    K.linear(o)
    if vis:show([o],f0,min(N+1,f0+life))
def link(name,me,parent=None):
    o=D.objects.new(name,me);S.collection.objects.link(o);o.parent=parent;return o

tick('玫瑰糊满')

body=D.objects['育空_车身'];bm=bmesh.new();bm.from_mesh(body.data);tr=BVHTree.FromBMesh(bm);bm.free();R=random.Random(1504);NR=V((0,-.55,.835)).normalized()
CR=[];RO.use()
PM=[]
for i in range(6):q=RO.petal(i);PM.append(q.data);D.objects.remove(q)
for i in range(10):
    m=RO.rose_mesh(i).copy();m.name='压烂的玫瑰';a=V((i*3.7,i*1.3,0))
    for v in m.vertices:
        c=v.co
        if c.y<.05:
            k=K.ease((.05-c.y)/.05);d=V((noise.noise(c*34+a),noise.noise(c*34+a+V((9,0,0))),noise.noise(c*34+a+V((0,9,0)))))+V((noise.noise(c*95+a),noise.noise(c*95-a),0))*.4
            c=c+d*.0125*k;c.x*=1+.22*k;c.z*=1+(.22 if i%2 else -.1)*k;c.y=.02+(c.y-.02)*(1-(.50 if i%3 else .22)*k)
        v.co=c
    CR.append(m)
def wet(mt,dark,rough,coat):
    t=mt.node_tree;b=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED');P=b.inputs;src=P['Base Color'].links[0].from_socket if P['Base Color'].links else None
    tc=t.nodes.new('ShaderNodeTexCoord');oi=t.nodes.new('ShaderNodeObjectInfo');ad=t.nodes.new('ShaderNodeVectorMath');ad.operation='MULTIPLY_ADD';ad.inputs[1].default_value=(31,17,23);t.links.new(oi.outputs['Random'],ad.inputs[0]);t.links.new(tc.outputs['Object'],ad.inputs[2])
    def nn(sc,a,b_):
        n=t.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=7;n.inputs['Roughness'].default_value=.62;t.links.new(ad.outputs[0],n.inputs['Vector']);m=t.nodes.new('ShaderNodeMapRange');m.interpolation_type='SMOOTHSTEP';m.inputs[1].default_value=a;m.inputs[2].default_value=b_;t.links.new(n.outputs[0],m.inputs[0]);return m.outputs[0]
    def mx(f,a,b_,mode='MIX'):
        m=t.nodes.new('ShaderNodeMix');m.data_type='RGBA';m.blend_type=mode;A=[q for q in m.inputs if q.type=='RGBA'];F=m.inputs[0]
        if hasattr(f,'links'):t.links.new(f,F)
        else:F.default_value=f
        for q,x in zip(A,(a,b_)):
            if hasattr(x,'links'):t.links.new(x,q)
            else:q.default_value=(*x,1)
        return next(q for q in m.outputs if q.type=='RGBA')
    c=mx(1.0,src or tuple(P['Base Color'].default_value[:3]),dark,'MULTIPLY');c=mx(nn(38,.64,.80),c,(.36,.25,.13));c=mx(nn(13,.64,.90),c,(.55,.50,.38))
    c=mx(1.0,c,oi.outputs['Color'],'MULTIPLY');t.links.new(c,P['Base Color'])
    for n in t.nodes:
        if n.type=='BSDF_TRANSLUCENT':
            q=n.inputs['Color'];a=q.links[0].from_socket if q.links else tuple(q.default_value[:3]);t.links.new(mx(1.0,mx(1.0,a,dark,'MULTIPLY'),oi.outputs['Color'],'MULTIPLY'),q)
    for q in list(P['Roughness'].links):t.links.remove(q)
    P['Roughness'].default_value=rough;P['Coat Weight'].default_value=coat;P['Coat Roughness'].default_value=.10;P['Subsurface Weight'].default_value=.12;P['Subsurface Scale'].default_value=.004
    vz=t.nodes.new('ShaderNodeTexVoronoi');vz.inputs['Scale'].default_value=190;t.links.new(ad.outputs[0],vz.inputs['Vector']);mr=t.nodes.new('ShaderNodeMapRange');mr.interpolation_type='SMOOTHSTEP';mr.inputs[1].default_value=.42;mr.inputs[2].default_value=.05;t.links.new(vz.outputs[0],mr.inputs[0]);bu=t.nodes.new('ShaderNodeBump');bu.inputs['Strength'].default_value=.55;bu.inputs['Distance'].default_value=.0012;t.links.new(mr.outputs[0],bu.inputs['Height'])
    if P['Normal'].links:t.links.new(P['Normal'].links[0].from_socket,bu.inputs['Normal'])
    t.links.new(bu.outputs[0],P['Coat Normal']);t.links.new(bu.outputs[0],P['Normal'])
wet(D.materials['ROSE_petal'],(.97,.96,.93),.36,.5);wet(D.materials['ROSE_stem'],(.45,.45,.26),.40,.4)
def rose(i,name):
    o=D.objects.new(name,CR[i%10]);S.collection.objects.link(o);return o
GL=[];HD=[];SLP=math.atan2(.40,.60);WB=Quaternion((1,0,0),SLP);PIV=[(V((.60,-1.285,1.35)),.69,'L'),(V((-.05,-1.385,1.35)),.63,'R')]
def stick(x,y,store,lift=0,flat=.35):
    h=tr.ray_cast(V((x,y,2.7)),V((0,0,-1)))
    if h[0] is None or h[0].z<1.05:return
    n=h[1].copy();n=-n if n.z<0 else n
    t=n.cross(V((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1)))).normalized();t=(t+V((0,-.55,-.2))).normalized();b=(n*flat*2.2+t).normalized()
    e=rose(R.randrange(10),'糊窗花');e.parent=SP;e.rotation_mode='QUATERNION';q=(-b).to_track_quat('Y','Z')@Matrix.Rotation(R.uniform(0,6.28),4,'Y').to_quaternion()
    e.rotation_quaternion=q;e.location=h[0]+n*(.035+lift);e.scale=(R.uniform(1.0,1.32),R.uniform(.85,1.25),R.uniform(1.0,1.32));store.append((e,e.location.copy(),q.copy(),n));return e
def some(n,xr,yr,store,lift,flat):
    k=0
    while k<n:
        if stick(R.uniform(*xr),R.uniform(*yr),store,lift*(k%3),flat):k+=1
some(17,(-.06,.52),(-1.24,-.80),GL,.012,.5)
some(12,(-.66,-.12),(-1.24,-.84),GL,.012,.5)
some(18,(-.80,-.62),(-1.30,-.62),GL,.035,.5)
some(20,(-.62,.50),(-.68,-.56),GL,.03,.5)
some(7,(.60,.76),(-.86,-.62),GL,.02,.5)
k=0
while k<78:
    x=R.gauss(0,.46)
    if abs(x)<.92 and stick(x,-1.42-abs(R.gauss(0,.42)),HD,0,.4):k+=1
for i in range(8):stick(R.uniform(-.7,.7),R.uniform(-.5,.7),HD,0,.15)
_h=tr.ray_cast(V((.705,-1.09,2.7)),V((0,0,-1)));C0=_h[0].copy();OPEN=[]
for i,(dx,dy,l) in enumerate(((0,0,.075),(-.10,.05,.045),(.095,.045,.045),(.02,-.09,.045),(-.09,-.06,.035),(.11,-.055,.035),(.0,.115,.045))):
    e=rose(i,'开头花');e.parent=SP;b=(NR+V((dx*2.0,dy*1.2,0))).normalized();e.rotation_mode='QUATERNION';e.rotation_quaternion=(-b).to_track_quat('Y','Z')@Matrix.Rotation(i*1.3,4,'Y').to_quaternion()
    e.location=C0+NR*l+V((dx,dy*.84,dy*.55));e.scale=(1.35,)*3;GL.append((e,e.location.copy(),e.rotation_quaternion.copy(),NR))

def ph(f):return .3+(f/36 if f<60 else 60/36+(f-60)/23)
def wa(f):
    t=ph(f)%1;amp=.45+.55*K.ease((f-30)/60);j=.035*math.sin(f*2.9)*(1-K.ease((f-150)/60))
    return amp*(K.ease(t/.30)*.55+j if t<.30 else .55+j+.45*K.ease((t-.30)/.22) if t<.52 else 1-K.ease((t-.52)/.48))
def wg(f):return rad(88)-wa(f)*1.62
for i,(P0,ln,_) in enumerate(PIV):
    pv=D.objects.new('雨刷轴',None);S.collection.objects.link(pv);pv.parent=SP;pv.rotation_mode='QUATERNION';pv.location=P0+NR*.085
    for f in range(0,N+2):pv.rotation_quaternion=WB@Quaternion((0,0,1),wg(f));kk(pv,'rotation_quaternion',f)
    K.linear(pv);wp=CAR.O['yukon_wiper_'+_]
    for f in range(0,N+2):wp.rotation_euler=(0,0,-wa(f)*1.62-.02*i);kk(wp,'rotation_euler',f)
    for j in range(9):
        q=link('胶条花瓣',PM[(i*7+3)%6],pv);q.location=(.012+R.uniform(-.02,.02),ln*R.uniform(.25,1.0),R.uniform(-.01,.03));q.rotation_euler=[R.uniform(-1,1) for _ in range(3)];q.scale=(R.uniform(1.1,1.6),)*3
    for j,u in enumerate((.42,.66,.90) if i==0 else (.55,.85)):
        q=rose(j*3+1,'卡住的花');q.parent=pv;q.location=(.026,ln*u,-.050);q.rotation_mode='QUATERNION';q.rotation_quaternion=(V((-.5,.2*(j-1),-1))).to_track_quat('Y','Z');q.scale=(1.25,.62,1.1);q.color=(.8,.8,.78,1)

pm=D.materials.new('花浆');pm.use_nodes=True;nt=pm.node_tree;BS=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');BS.inputs['Base Color'].default_value=(.74,.73,.66,1);BS.inputs['Coat Weight'].default_value=.9;BS.inputs['Coat Roughness'].default_value=.05;BS.inputs['Roughness'].default_value=.22;BS.inputs['Subsurface Weight'].default_value=.2
uv=nt.nodes.new('ShaderNodeUVMap');uv.uv_map='UV';mp=nt.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(2.2,34,1);n1=nt.nodes.new('ShaderNodeTexNoise');n1.inputs['Detail'].default_value=6;n1.inputs['Scale'].default_value=1.6;n2=nt.nodes.new('ShaderNodeTexNoise');n2.inputs['Scale'].default_value=9;n2.inputs['Detail'].default_value=8
nt.links.new(uv.outputs[0],mp.inputs[0]);nt.links.new(mp.outputs[0],n1.inputs['Vector']);nt.links.new(uv.outputs[0],n2.inputs['Vector']);oi=nt.nodes.new('ShaderNodeObjectInfo')
def ma(op,a,b,cl=False):
    n=nt.nodes.new('ShaderNodeMath');n.operation=op;n.use_clamp=cl
    for i,x in enumerate((a,b)):
        if hasattr(x,'links'):nt.links.new(x,n.inputs[i])
        else:n.inputs[i].default_value=x
    return n.outputs[0]
sc=nt.nodes.new('ShaderNodeSeparateColor');nt.links.new(oi.outputs['Color'],sc.inputs[0]);sx=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(uv.outputs[0],sx.inputs[0])
bh=ma('MULTIPLY',ma('SUBTRACT',sc.outputs[0],sx.outputs[0]),ma('SUBTRACT',ma('MULTIPLY',sc.outputs[1],2.),1.));fresh=ma('MULTIPLY',ma('GREATER_THAN',bh,0.),ma('SUBTRACT',1.,ma('MULTIPLY',bh,3.2),True),True)
sm=ma('ADD',ma('MULTIPLY',n1.outputs[0],.62),ma('MULTIPLY',n2.outputs[0],.38));al=ma('MULTIPLY',ma('SUBTRACT',ma('ADD',sm,ma('MULTIPLY',oi.outputs['Alpha'],.42)),.62),6,True);al=ma('MULTIPLY',al,ma('SUBTRACT',1.,ma('MULTIPLY',fresh,sc.outputs[2]),True));nt.links.new(al,BS.inputs['Alpha'])
bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.5;bp.inputs['Distance'].default_value=.01;nt.links.new(sm,bp.inputs['Height']);nt.links.new(bp.outputs[0],BS.inputs['Normal'])
for P0,ln,_ in PIV:
    b2=bmesh.new();ul=b2.loops.layers.uv.new('UV');G=[];na,nr=40,16
    for a in range(na+1):
        row=[];g=rad(90)-rad(97)*a/na
        for r in range(nr+1):
            q=ln*(.14+.94*r/nr);w=P0+WB@(Quaternion((0,0,1),g)@V((0,q,0)));h=tr.ray_cast(w+NR*.5,-NR);p=h[0]+h[1]*(.007 if h[1].dot(NR)>0 else -.007) if h[0] and abs((h[0]-w).dot(NR))<.14 else w+NR*.01;row.append((b2.verts.new(p),(a/na,r/nr)))
        G.append(row)
    for a in range(na):
        for r in range(nr):
            c=[G[a][r],G[a+1][r],G[a+1][r+1],G[a][r+1]];fc=b2.faces.new([x[0] for x in c]);fc.smooth=True
            for lp,x in zip(fc.loops,c):lp[ul].uv=x[1]
    me=D.meshes.new('花浆');b2.to_mesh(me);b2.free();me.materials.append(pm);o=link('花浆',me,SP)
    ds=1.
    for f in range(0,N+2):
        d=wg(f+1)-wg(f-1);ds=1. if d<-1e-4 else 0. if d>1e-4 else ds;o.color=((rad(90)-wg(f))/rad(97),ds,.95-.45*K.ease((f-60)/60),K.smooth([(0,0),(24,.22),(50,.50),(95,.72),(140,1.0),(N,1.0)],f));kk(o,'color',f)

r=random.Random(77)
for P0,ln,_ in PIV:
    for i in range(95):
        edge=i%3;g=rad(90)-rad(97)*(r.random() if edge<2 else r.choice((-.01,1.02))+r.gauss(0,.02));q=ln*(1.05+abs(r.gauss(0,.035)) if edge<2 else r.uniform(.3,1.05));w=P0+WB@(Quaternion((0,0,1),g)@V((0,q,0)));h=tr.ray_cast(w+NR*.5,-NR)
        if h[0] is None or abs((h[0]-w).dot(NR))>.16:continue
        o=link('堆边花瓣',PM[(i*7+3)%6],SP);o.location=h[0]+NR*r.uniform(.006,.03);o.rotation_mode='QUATERNION';o.rotation_quaternion=NR.to_track_quat('Z','Y')@Euler((r.gauss(0,.6),r.gauss(0,.6),r.uniform(0,6.3))).to_quaternion();t=r.uniform(30,105);sc=r.uniform(.9,1.6)
        for f,k in((0,.001),(int(t),.001),(int(t)+2,sc)):o.scale=(k,)*3;kk(o,'scale',f)

wm=K.mat('水珠',(.96,.98,1),.02,0,**{'Transmission Weight':1.,'IOR':1.33})
def drops():
    r=random.Random(5);b0=bmesh.new();bmesh.ops.create_icosphere(b0,subdivisions=2,radius=1);bv=[v.co.copy() for v in b0.verts];b0.verts.index_update();bf=[tuple(v.index for v in fc.verts) for fc in b0.faces];b0.free();vs=[];fs=[];n=0
    while n<1500:
        x=r.uniform(-.76,.76);h=tr.ray_cast(V((x,r.uniform(-1.36,-.60),2.7)),V((0,0,-1)))
        if h[0] is None:continue
        sw=flat_dist(h[0])
        if sw and r.random()<.72:continue
        n+=1;nn=h[1] if h[1].z>0 else -h[1];a=.0009*math.exp(abs(r.gauss(0,.62)));run=r.uniform(3,13) if n%9==0 else r.uniform(1,1.5);q=nn.to_track_quat('Z','Y');k=len(vs);t=(V((r.gauss(0,.18),.83,.55))).normalized();u=nn.cross(t).normalized();t=u.cross(nn)
        for c in bv:
            wv_=1+.25*math.sin(c.y*7+n) if run>2 else 1;vs.append(h[0]+u*(c.x*a*wv_)+t*(c.y*a*run)+nn*(max(-.1,c.z)*a*.55))
        fs+=[tuple(i+k for i in fc) for fc in bf]
    me=D.meshes.new('水珠');me.from_pydata(vs,[],fs);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.materials.append(wm);link('水珠',me,SP)
def flat_dist(l):
    best=None
    for P0,ln,_ in PIV:
        u=WB.inverted()@(l-P0);r=math.hypot(u.x,u.y)/ln;g=math.atan2(-u.x,u.y)
        if .15<r<1.03 and rad(-8)<g<rad(92) and (best is None or r<best[0]):best=(r,g,P0,ln)
    return best
drops()
WIND=V((0,14.5,.6))
def carfly(e,f0,l,q,v,life,seed,n=None):
    r=random.Random(seed);P=l.copy();v=V(v);w=V((r.uniform(-9,9),r.uniform(-9,9),r.uniform(-9,9)));e.rotation_mode='QUATERNION'
    for f in range(f0,min(N+1,f0+life)+1):
        e.location=P;e.rotation_quaternion=Quaternion(w.normalized(),w.length*(f-f0)/30)@q;kk(e,'location',f);kk(e,'rotation_quaternion',f)
        v=v+(WIND-v)*.055;v.z-=7/30;P=P+v/30
LAST=300
for idx,(e,l,q,n) in enumerate(GL+HD):
    r=random.Random(idx);sd=r.uniform(0,99);sec=flat_dist(l) if idx<len(GL) else None;hood=l.y<-1.42 or l.y>-.55;off_f=None
    if sec:
        rr,g0,P0,ln=sec;hw=(.045+.05*r.random())/(rr*ln);G=g0;ahead_=G<wg(0);TR=[]
        for f in range(0,LAST+1):
            G=min(G,wg(f)-hw) if ahead_ else max(G,wg(f)+hw);w0=P0+WB@(Quaternion((0,0,1),G)@V((0,rr*ln,0)));h=tr.ray_cast(w0+NR*.5,-NR);TR.append((G,h[0]+NR*(.035+.025*r.random()*0+.03*(idx%3)) if h[0] and abs((h[0]-w0).dot(NR))<.2 else w0+NR*.04))
        if r.random()<.6:off_f=next((f for f in range(int(r.uniform(88,150)),LAST) if wg(f)<rad(8)),None)
    elif 1<=idx-(len(GL)-7)<=6 and idx<len(GL) and (idx-(len(GL)-7))%2:off_f=16+3*(idx-(len(GL)-7))
    elif hood and l.y<-1.5 and r.random()<.35:off_f=r.choice([FC+3,FC+4,FH,FH+1,FH+2])
    for f in range(0,(off_f or LAST)+1,2):
        off=n*(.006*nz(f*.5,sd,1));tw=.10*nz(f*.42,sd,2)
        if sec:
            g_,p_=TR[f];off=off+p_-l;rl=WB@(Quaternion((0,0,1),g_)@V((0,1,0)));near=math.exp(-((wg(f)-g_)/.35)**2);tw+=.25*near*nz(f*.9,sd,4)
        for t,a,b,_ in HIT:
            u=(f-t)/30
            if 0<u<.36:A=(a+abs(b)*.4)*(1 if hood else .4)*(.6+.5*nz(sd,t,0));off=off+n*max(0,A*(.95*u-2.65*u*u));tw+=A*.5*math.sin(u*17)
        e.location=l+off;e.rotation_quaternion=Quaternion(n,tw)@(Quaternion(rl,-(g_-sec[1])*sec[0]*1.6) if sec else Quaternion())@q;kk(e,'location',f);kk(e,'rotation_quaternion',f)
    dk=1. if idx==len(GL)-7 else r.uniform(.26,.62)
    for f,c_ in(((0,1.),(18,1.),(40,.5),(92,.5),(116,.95)) if idx>=len(GL)-7 and idx<len(GL) else ((0,dk),(92,dk),(116,.95))):c_=max(c_,dk) if dk==1 else c_;e.color=(c_,c_,c_*.98,1);kk(e,'color',f)
    if off_f:carfly(e,off_f+1,(e.location+n*.02) if sec else l+n*.03,(e.rotation_quaternion.copy() if sec else q),(r.uniform(-2.5,2.5),r.uniform(-1,1.5),r.uniform(2,4.5)),24,idx);show([e],None,off_f+25)
    K.linear(e)

tick('花瓣 ')

sd=0
def petal(f0,P,v,life,parent,wind,sc,seed):
    if f0<1 or f0>N:return
    r=random.Random(seed);o=link('碎花瓣',PM[seed%6],parent);a=[r.uniform(0,6.3) for _ in range(3)];w=[r.uniform(-9,9) for _ in range(3)];P=V(P);v=V(v);o.scale=(sc,)*3
    for f in range(f0,f0+life+1):
        o.location=P;o.rotation_euler=[a[i]+w[i]*(f-f0)/30 for i in range(3)];kk(o,'location',f);kk(o,'rotation_euler',f)
        v=v+(wind-v)*.085+V((r.gauss(0,.35),r.gauss(0,.35),r.gauss(0,.35)-.10));P=P+v/30
    K.linear(o);show([o],f0,f0+life)
WY=V((0,14.5,.6))
def onbody(x,y):h=tr.ray_cast(V((x,y,2.7)),V((0,0,-1)));return h[0] and h[0]+V((0,0,.08))
for t,a,b,_ in HIT[:4]:
    for i in range(int(16*(a+abs(b)*.5))):
        sd+=1;q=random.Random(sd);x=q.uniform(-.85,.85);h=onbody(x,q.uniform(-2.5,-.7))
        if h:petal(t+q.randrange(3),h,(x*2.2,q.uniform(-3.5,.5),q.uniform(1.5,4.2)),30,SP,WY,q.uniform(1.1,1.7),sd)
for i in range(150):
    sd+=1;q=random.Random(sd);h=onbody(q.uniform(-.8,.8),q.uniform(-1.4,-.6) if i%3 else q.uniform(-2.3,-1.4))
    if h:petal(2+int(i*2.0),h,(q.gauss(0,.9),q.uniform(-1,1),q.uniform(.5,2)),26,SP,WY,q.uniform(1.0,1.6),sd)
for i in range(95):
    sd+=1;q=random.Random(sd);petal(226+int(i*1.9),(q.uniform(-.6,.6),3.75,q.uniform(.9,1.6)),(q.gauss(0,1.2),3,q.uniform(-.5,1.6)),24,H,V((0,13.5,.3)),q.uniform(1.0,1.6),sd)

tick('锥桶')

orange=K.mat('锥桶橙',(.85,.16,.03),.55);band=K.mat('锥桶白',(.75,.75,.72),.4);blk=K.mat('锥桶底',(.02,.02,.02),.8)
b2=bmesh.new();prof=[(.17,.03,0),(.150,.10,0),(.118,.27,0),(.098,.38,1),(.080,.47,1),(.036,.70,0),(.028,.70,0)];rg=[]
for r,z,_ in prof:rg.append([b2.verts.new((r*math.cos(i*math.pi/12),r*math.sin(i*math.pi/12),z)) for i in range(24)])
for a in range(len(prof)-1):
    for i in range(24):fc=b2.faces.new((rg[a][i],rg[a][(i+1)%24],rg[a+1][(i+1)%24],rg[a+1][i]));fc.smooth=True;fc.material_index=1 if a in(2,3) and a==3 else 0
c=bmesh.ops.create_cube(b2,size=1)['verts']
for v in c:v.co=V((v.co.x*.40,v.co.y*.40,v.co.z*.03+.015))
for fc in {f for v in c for f in v.link_faces}:fc.material_index=2
cone=D.meshes.new('锥桶');b2.to_mesh(cone);b2.free();[cone.materials.append(m) for m in(orange,band,blk)]
for i,(df,dx) in enumerate(((-3,.62),(-1,-.15),(1,.45),(3,-.55),(-8,1.9),(9,2.2))):
    f0=FC+df;P=V((yx(f0)+dx,yy(f0)-2.92,.0));o=link('锥桶',cone);o.location=P;o.rotation_euler=(0,0,i);r=random.Random(70+i)
    if i<4:
        q=Euler((0,0,i)).to_quaternion();o.rotation_mode='QUATERNION';o.rotation_quaternion=q
        for f in(0,f0-1):o.location=P;kk(o,'location',f);kk(o,'rotation_quaternion',f)
        toss(o,f0,P+V((0,0,.05)),(dx*5+r.uniform(-1,1),-15-r.uniform(0,4),r.uniform(2.5,5.5)),(r.uniform(-14,-6),r.uniform(-6,6),r.uniform(-6,6)),60,.15,q,vis=False)
fb=FC+3;BP=V((yx(fb)-1.35,yy(fb)-3.6,0));bank=link('撞歪雪堆',D.meshes['雪堆1']);dm=bank.dimensions;sc=2.4/max(dm.x,dm.y);bank.scale=(sc,sc,sc*1.15);bank.location=BP
for f,p,r in((0,BP,(0,0,20)),(fb-1,BP,(0,0,20)),(fb+4,BP+V((-.75,-.9,-.05)),(-6,-13,48)),(fb+9,BP+V((-.95,-1.2,-.05)),(-5,-12,55))):
    bank.location=p;bank.rotation_euler=[rad(a) for a in r];kk(bank,'location',f);kk(bank,'rotation_euler',f)
K.linear(bank)
snow=K.mat('雪块',(.72,.74,.78),.9,**{'Subsurface Weight':.2});LM=[]
for i in range(4):
    b2=bmesh.new();bmesh.ops.create_icosphere(b2,subdivisions=2,radius=1)
    for v in b2.verts:v.co*=1+.55*nz(*(v.co*1.3+V((i*7,0,0))))
    for fc in b2.faces:fc.smooth=True
    me=D.meshes.new('雪块');b2.to_mesh(me);b2.free();me.materials.append(snow);LM.append(me)
def chunks(n,f0,P,vfn,s0,s1,seed,life=34):
    r=random.Random(seed)
    for i in range(n):
        o=link('雪块',LM[r.randrange(4)]);s=s0*(s1/s0)**(r.random()**1.8);o.scale=(s,s*r.uniform(.6,1),s*r.uniform(.6,1));toss(o,f0+r.randrange(4),P+V((r.uniform(-.6,.6),r.uniform(-.6,.6),r.uniform(.1,.7))),vfn(r),[r.uniform(-9,9) for _ in range(3)],life,.03,drag=.03 if s>.03 else .09,e=.1)
chunks(190,fb,BP+V((.5,0,0)),lambda r:(r.gauss(-1.0,2.6),r.uniform(-17,-5),abs(r.gauss(0,2.6))+1.0),.008,.12,5)

tick('蹭掉')

MP=V((7.12,109.5,1.44));mb=K.mat('镜壳黑',(.014,.014,.015),.35);mg=K.mat('镜面',(.75,.78,.8),.04,1);ORG=D.objects.new('货车镜',None);S.collection.objects.link(ORG);ORG.location=MP
K.box('镜头壳',(.27,.085,.36),mb,(0,0,0),.035,ORG);K.box('镜片',(.225,.006,.31),mg,(0,.0445,0),.002,ORG)
for z in(-.13,.15):K.box('镜杆',(.36,.022,.022),mb,(.26,-.01,z),.006)  .location=MP+V((.28,-.01,z))
ORG.rotation_mode='QUATERNION'
for f in(0,FH-1):ORG.location=MP;ORG.rotation_quaternion=(1,0,0,0);kk(ORG,'location',f);kk(ORG,'rotation_quaternion',f)
toss(ORG,FH,MP,(-3.6,-9.5,4.2),(7,-13,9),70,.10,vis=False)
r=random.Random(44)
for i in range(46):
    o=K.box('镜碎',(r.uniform(.01,.05),.003,r.uniform(.01,.05)),mg,(0,0,0),0);toss(o,FH+r.randrange(2),MP+V((r.uniform(-.1,.1),0,r.uniform(-.15,.15))),(r.uniform(-5,.5),r.uniform(-15,-3),r.uniform(0,4)),[r.uniform(-25,25) for _ in range(3)],30,.01)

ml=D.objects['育空_后视镜_L'];pv=D.objects.new('镜铰链',None);S.collection.objects.link(pv);pv.parent=SP;hp=V((.97,-.90,1.33));pv.location=hp;ml.parent=pv;ml.matrix_parent_inverse=Matrix();ml.location=-hp
for f,a in((0,0),(FH-1,0),(FH+1,74),(FH+4,62),(FH+7,68),(N,68)):pv.rotation_euler=(0,0,rad(a));kk(pv,'rotation_euler',f)
K.linear(pv)

sm_=K.mat('火星',(1,.45,.1),.5,0,38,(1,.36,.06));b2=bmesh.new();bmesh.ops.create_icosphere(b2,subdivisions=1,radius=1);sme=D.meshes.new('火星');b2.to_mesh(sme);b2.free();sme.materials.append(sm_)
r=random.Random(9);FX=7.24
def spark(f0,P,vy):
    o=link('火星',sme);s=r.uniform(.0022,.0055);v=V((-abs(r.gauss(0,2.6)),vy*r.uniform(.25,1.0),r.gauss(1.0,2.4)));q=v.to_track_quat('X','Z');o.rotation_mode='QUATERNION'
    life=r.randrange(7,19);P=V(P)
    for f in range(f0,f0+life+1):
        o.location=P;o.rotation_quaternion=v.to_track_quat('X','Z');g=1-.75*(f-f0)/life;o.scale=(s*g*(3+v.length*1.1),s*g,s*g)
        for p in('location','rotation_quaternion','scale'):kk(o,p,f)
        v=v*.965;v.z-=9.8/30;P=P+v/30
        if P.z<.02:P.z=.02;v.z=abs(v.z)*.45
        if P.x>FX-.01:P.x=FX-.01;v.x=-abs(v.x)*.4
    K.linear(o);show([o],f0,f0+life)
fl=K.light('火花光','POINT',(0,0,0),0,(1,.42,.12),.12);fl.parent=SP;fl.location=(1.25,-.9,.95)
K.key(fl.data,'energy',1,0)
for f in [FH,FH+1]+CT:
    vy=(yy(f+1)-yy(f-1))*15
    for i in range(26 if f>FH+1 else 40):spark(f,(FX if f>FH+1 else 7.12,yy(f)+r.uniform(-1.3,.6) if f>FH+1 else 109.5,r.choice((.72,.98,1.02))+r.gauss(0,.03) if f>FH+1 else 1.42),vy)
    K.key(fl.data,'energy',f,r.uniform(60,260))
K.key(fl.data,'energy',FH-1,0)
if CT:K.key(fl.data,'energy',CT[-1]+3,0)

tick('副驾车窗')

W0=FH+32
for f,d in((1,0),(W0,0),(W0+16,.50),(W0+18,.48),(W0+33,.48),(W0+36,.46),(W0+49,0),(N,0)):CAR.window(f,d)
dash=K.light('仪表台微光','POINT',(.25,-1.0,1.15),2.2,(.55,.75,1),.12,parent=SP)

tick('镜头 ')

PA=[(0,tuple(C0+NR*.23)),(6,tuple(C0+NR*.25)),(18,tuple(C0+NR*.42+V((.13,-.05,0)))),(50,(1.28,-1.50,1.71)),(84,(1.14,-1.56,1.68)),(FC-26,(.75,-3.5,1.52)),(FC-6,(-.95,-6.9,1.22)),(FC+12,(-1.5,-7.1,1.20)),(FH-3,(-2.25,-6.3,1.28)),(FH+16,(-2.6,-5.0,1.40)),(FH+34,(-3.25,-2.4,1.50)),(FH+62,(-3.05,-1.15,1.52)),(FH+88,(-2.65,-.35,1.62)),(FH+106,(-1.75,-.2,1.95)),(FH+126,(-.75,-.15,2.16)),(330,(-.25,-.25,2.20)),(370,(0,-.42,2.28)),(N,(0,-.50,2.35))]
PT=[(0,tuple(C0)),(18,tuple(C0+V((-.02,0,-.02)))),(50,(.30,-1.05,1.50)),(84,(.28,-1.08,1.49)),(FC-26,(.12,-1.25,1.42)),(FC-6,(.05,-2.2,1.12)),(FC+12,(-.05,-2.1,1.15)),(FH-3,(.62,-1.5,1.18)),(FH+16,(.60,-1.0,1.20)),(FH+34,(-.75,-.62,1.44)),(FH+60,(-.82,-.60,1.45)),(FH+82,(-.84,-.60,1.46))]
def lookw(f):return K.ease((f-FS)/62)
FS=FH+72
def ahead(f):
    a=V((hx(f),hy(f)+3.6,1.30));b=V((0,-53.5,1.62));return a.lerp(b,K.ease((f-322)/45))
def base(f):return V((yx(f)*(1-.05*K.ease((f-30)/25)),yy(f),0))
def early(f):return 1-K.ease((f-18)/22)
def pos(f):
    a=V(K.smooth(PA,f));e=early(f);return (base(f)+a)*(1-e)+(ymat(f)@a)*e if e>0 else base(f)+a
D0=[]
def tgt(f):
    a=V(K.smooth(PT,f));e=early(f);p=V((yx(f),yy(f),0))+a;p=p*(1-e)+(ymat(f)@a)*e if e>0 else p;w=lookw(f)
    if f<=FS:return p
    if not D0:D0.append((tgt(FS)-pos(FS)).normalized())
    q=pos(f);d0=D0[0];d1=(ahead(f)-q).normalized();d=Quaternion().slerp(d0.rotation_difference(d1),w)@d0;return q+d*((p-q).length*(1-w)+(ahead(f)-q).length*w)
def shk(f):return K.smooth([(0,.0002),(20,.0005),(50,.0010),(80,.0014),(FC,.0045),(FH+30,.0045),(FH+45,.0022),(FH+90,.003),(330,.005),(N,.005)],f)
mm=lambda f:K.smooth([(0,50),(20,52),(44,50),(84,52),(FC-26,56),(FC-6,60),(FH-3,56),(FH+16,56),(FH+36,68),(FH+76,70),(FH+100,50),(FH+122,58),(335,66),(365,62),(N,50)],f)
cam=K.camera(N,pos,tgt,mm,roll=lambda f:K.smooth([(0,3),(44,-1),(FC,.5),(FH,-1.2),(FH+30,.4),(FH+104,-1.5),(FH+130,0),(N,0)],f),shake=shk,shake_hz=2.6,seed=15)

FP=[(0,C0,1),(20,C0,1),(44,C0+NR*.05,1),(84,C0+NR*.05,1),(FC-26,V((.1,-1.3,1.45)),1),(FC-6,V((0,-2.4,1.1)),1),(FC+12,V((0,-2.4,1.1)),1),(FH-3,V((.95,-1.6,1.1)),1),(FH+16,V((1.0,-1.0,1.1)),1),(FH+34,V((-.84,-.5,1.5)),1),(FH+86,V((-.84,-.5,1.5)),1)]
def foc(f):
    k=[x for x in FP if x[0]<=f][-1];n=[x for x in FP if x[0]>f];a=k[1]
    if n:a=a.lerp(n[0][1],K.ease((f-k[0])/(n[0][0]-k[0])))
    d=(V((yx(f),yy(f),0))+a-pos(f)).length;w=K.ease((f-FH-90)/24);return max(.1,math.exp(math.log(d)*(1-w)+math.log((ahead(f)-pos(f)).length)*w))
dd=cam.data.dof;dd.use_dof=True;dd.aperture_ratio=1.33;dd.aperture_blades=0;cam.data.sensor_width=36
for f in range(0,N+2,2):
    z=foc(f);dd.focus_distance=z;dd.aperture_fstop=max(1.6,min(16,K.smooth([(0,.40),(44,.085),(84,.085),(FC,.32),(FH+40,.26),(FH+90,.3),(N,.5)],f)*mm(f)**2/(50*z)));dd.keyframe_insert('focus_distance',frame=f);dd.keyframe_insert('aperture_fstop',frame=f)

tick('灯 ')

kl=K.light('花面光','AREA',C0+NR*.9+V((.75,-.25,.35)),0,(1,.95,.88),(.5,.5),parent=SP);kl.rotation_mode='QUATERNION';kl.rotation_quaternion=(C0-kl.location).to_track_quat('-Z','Y')
for f,e in((0,150),(3,140),(10,55),(20,18),(34,2.5),(88,2.5)):K.key(kl.data,'energy',f,e)
K.key(kl.data,'energy',90,0)
def aimed(o,p):o.rotation_mode='QUATERNION';o.rotation_quaternion=(V(p)-o.location).to_track_quat('-Z','Y')
top=K.light('跟车路灯','AREA',(2.3,1.9,3.9),0,(1,.62,.28),(.9,.6),parent=Y);key=K.light('街灯冷白','AREA',(-3.5,-1.3,3.7),0,(.80,.90,1),(.55,.55),parent=Y);aimed(key,(0,-1.2,1.45));aimed(top,(0,-1.2,1.45))
for f in range(1,FH+130,2):
    p=abs(((yy(f)-4)%16.5)/16.5-.5)*2;K.key(top.data,'energy',f,(20+130*p**2)*K.ease((f-8)/22)*(1-K.ease((f-FH-90)/30)))
    p2=abs(((yy(f)+5)%33)/33-.5)*2;K.key(key.data,'energy',f,(300+420*p2**2)*K.ease((f-6)/16)*(1-.55*K.ease((f-W0+25)/25))*(1-K.ease((f-FH-90)/25)))
for sx in(-1,1):
    g=K.light('花缝漏光','AREA',(sx*.62,-2.62,1.10),9,(.90,.95,1),(.35,.10),parent=SP);aimed(g,(sx*.35,-1.5,1.55))
rim=K.light('主角花后光','SPOT',C0+V((-1.5,.75,1.05)),0,(.86,.93,1),.05,parent=SP,spot_size=rad(13),spot_blend=.6);aimed(rim,C0+NR*.05)
for f,e in((0,0),(14,0),(30,90),(92,90),(112,0)):K.key(rim.data,'energy',f,e)
r=random.Random(31);lm=[K.mat('对面的灯'+str(i),c,.5,0,90,c) for i,c in enumerate(((1,.55,.20),(.75,.88,1),(1,.72,.42)))]
for i in range(26):
    o=link('对面的灯',sme.copy());o.data.materials.clear();o.data.materials.append(lm[i%3]);k=r.uniform(.05,.10);o.scale=(k,)*3;o.location=(-r.uniform(8.0,10.5),yy(105)-4+(yy(18)-yy(105)+8)*(i+r.random())/26,r.choice((.9,1.5,2.3,3.4,4.2))+r.uniform(-.2,.2))
for m in lm:
    q=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED').inputs['Emission Strength']
    for f,e in((1,90),(96,90),(116,0)):q.default_value=e;q.keyframe_insert('default_value',frame=f)
side=K.light('车窗侧光','AREA',(-2.6,2.6,2.9),0,(.62,.80,1),(.8,.6),parent=Y);aimed(side,(-.85,-.5,1.45))
for f,e in((0,0),(W0-14,0),(W0+6,45),(W0+20,95),(W0+34,30),(W0+50,85),(W0+72,0)):K.key(side.data,'energy',f,e)
for o in Y.children_recursive:
    if o.type=='LIGHT' and '近光' in o.name:
        e=o.data.energy;K.key(o.data,'energy',1,e)
        for t in(fb,FH):
            for d,m in((-1,1),(0,.2),(2,1.2),(4,.5),(7,1)):K.key(o.data,'energy',t+d,e*m)
tick('街上的东')

flush()
LIGHT=bool(os.environ.get('TAKE_LIGHT'))
if not LIGHT:
    PR.road('hunts',16,-103,cam=cam,cars=[H,Y],budget=1.1e6);tick('路');GAP=os.path.exists(os.path.join(HERE,'..','..','sets','s15p_gap.blend'))
    if GAP:GP.apply()
    tick('缝');PR.dirty_trucks();tick('脏')
    DR.tyre_spray(Y,N,seed=3);DR.tyre_spray(H,N,seed=4);DR.drag_wake([H,Y],N,cam=cam);DR.sway(N,cars=[H,Y],cam=cam)
for t,a,b,s in HIT:T.shake_camera(cam,t,s*.55,5 if s<.02 else 9)
if not LIGHT:LOOK.apply('hunts',cam,rim=0,cones=.5)
else:D.objects['雪_亨茨角点'].hide_viewport=True

tick('字幕')

T.speak('Dom','别开枪！棺材上不许有洞！',en='No shooting! No holes in the coffin!',start=W0-2,dur=74,face=cam,loc=(0,0,1))
T.speak('Wilson','中间有条缝，不知道过不过得去。',en="There's a gap. I don't know if I fit.",start=322,dur=82,face=cam,loc=(0,0,1))
S.frame_set(1)
if os.environ.get('TAKE_INFO'):
    print('INFO FC',FC,'FH',FH,'CT',CT[:1],CT[-1:],'W0',W0)
    for f in(1,N):
        S.frame_set(f);m=cam.matrix_world;print('INFO',f,[round(v,3) for v in m.translation],'dir',[round(v,3) for v in m.to_3x3()@V((0,0,-1))],'mm',round(cam.data.lens,2),'hearse',[round(v,3) for v in H.matrix_world.translation],round(math.degrees(H.rotation_euler.z),2),'yukon',[round(v,3) for v in Y.matrix_world.translation])
T.finish(cam)
