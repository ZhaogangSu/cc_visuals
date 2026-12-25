import sys,os; R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0,R+'/cluster/lib'); from h19 import *
import h19,look,bmesh
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
S=begin('19-07');D=bpy.data
switch(19,'内')
for c in('停车场','警车','东门','南门','门外东西','旗鱼台','碎冰筐_枪坑','龙虾箱','龙虾_爬','分镜机位','灯光_面包车大灯','Benny隔板','西门'):
    if c in D.collections: show(c,False)
CK=heroes()['casket']
for n in('LID_HEAD_HINGE','LID_FOOT_HINGE'):CK[n].rotation_euler=(0,0,0)
for n,o in list(CK.items()):
    if n.startswith(('LINING','THROW','MATTRESS','PILLOW','PINE','BOARD','VELVET','TACK','LID_HEAD_PUFF','LID_HEAD_TUFT','LID_HEAD_BUTT','LID_FOOT_PUFF','LID_FOOT_TUFT','LID_FOOT_BUTT','CASKET_INNER')):o.hide_render=o.hide_viewport=True
rs=np.random.RandomState(1907);rr=random.Random(1907)

NB=D.objects.new('NB',None);S.collection.objects.link(NB);NB.location=(3.4,10.8,1.0085)
NB.rotation_euler=(0,0,math.atan2(6.3-10.8,-1.55-3.4)-math.pi/2)
NB.empty_display_size=.05;bpy.context.view_layer.update();MW=NB.matrix_world.copy()
def P(o,par=NB): o.parent=par;return o
W,H=.215,.285
ROW0,PIT=.108,.0092
row=lambda i:ROW0-PIT*i
def U(x,y):
    x=np.asarray(x,float);y=np.asarray(y,float)
    z=.00022*np.sin(x*95+y*31)+.00018*np.sin(y*71-x*40+1.)+.00012*np.sin(x*33+y*120)
    return z+.017*np.clip((x-y-.176)/.070,0,1.2)**2+.006*np.clip((-x-y-.205)/.045,0,1)**2
def key1(sock,kv,interp='LINEAR'):
    nt=sock.id_data
    for f,v in kv: sock.default_value=v;sock.keyframe_insert('default_value',frame=f)
    ad=nt.animation_data
    for fc in fcurves(nt):
        if fc.data_path==sock.path_from_id('default_value'):
            for q in fc.keyframe_points:q.interpolation=interp
class N:
    """render script"""
    def __init__(s,m): m.use_nodes=True;s.m=m;s.t=m.node_tree;s.b=s.t.nodes.get('Principled BSDF');s.out=s.t.nodes['Material Output']
    def n(s,kind,**kw):
        x=s.t.nodes.new('ShaderNode'+kind)
        for a,v in kw.items():setattr(x,a,v)
        return x
    def l(s,a,b): s.t.links.new(a,b)
    def put(s,sock,v):
        if isinstance(v,(int,float)):sock.default_value=v
        elif isinstance(v,tuple):sock.default_value=(*v,1) if len(v)==3 and len(sock.default_value)==4 else v
        else:s.l(v,sock)
    def m2(s,op,a,b=0.,c=0.,clamp=False):
        x=s.n('Math',operation=op,use_clamp=clamp);s.put(x.inputs[0],a);s.put(x.inputs[1],b);s.put(x.inputs[2],c);return x.outputs[0]
    def rng(s,v,a,b,c=0.,d=1.,smooth=True):
        x=s.n('MapRange',interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR');[s.put(x.inputs[i],q) for i,q in enumerate((v,a,b,c,d))];return x.outputs[0]
    def mix(s,f,a,b):
        x=s.n('Mix',data_type='RGBA');s.put(x.inputs[0],f);s.put(x.inputs[6],a);s.put(x.inputs[7],b);return x.outputs[2]
    def at(s,name): x=s.n('Attribute',attribute_name=name);return x.outputs['Fac']
    def noise(s,scale,detail=4,vec=None,dim='3D',w=None,rough=.55,dist=0.):
        x=s.n('TexNoise',noise_dimensions=dim);x.inputs['Scale'].default_value=scale;x.inputs['Detail'].default_value=detail;x.inputs['Roughness'].default_value=rough;x.inputs['Distortion'].default_value=dist
        if vec is None: vec=s.n('TexCoord').outputs['Object']
        s.l(vec,x.inputs['Vector'])
        if w is not None:s.put(x.inputs['W'],w)
        return x.outputs[0]
    def frame(s):
        """render script"""
        if not hasattr(s,'_f'):
            x=s.n('Value');key1(x.outputs[0],[(0,0.),(600,600.)]);s._f=x.outputs[0]
        return s._f
    def val(s,kv,interp='BEZIER'): x=s.n('Value');key1(x.outputs[0],kv,interp);return x.outputs[0]
def material(name): m=D.materials.new(name);m.use_nodes=True;return N(m)
def attr(o,name,v): a=o.data.attributes.new(name,'FLOAT','POINT');a.data.foreach_set('value',np.asarray(v,dtype=np.float32))
def npmesh(name,V,F,mt=None,smooth=True):
    me=D.meshes.new(name);V=np.asarray(V,np.float32);F=np.asarray(F,np.int32);k=F.shape[1]
    me.vertices.add(len(V));me.vertices.foreach_set('co',V.ravel());me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.ravel())
    me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,F.size,k,dtype=np.int32));me.update(calc_edges=True)
    if smooth:me.polygons.foreach_set('use_smooth',np.ones(len(F),bool))
    o=D.objects.new(name,me);S.collection.objects.link(o)
    if mt:me.materials.append(mt)
    return P(o)
def grid(nx,ny):
    i=np.arange((nx-1)*(ny-1));r=i//(nx-1);c=i%(nx-1);a=r*nx+c;return np.stack([a,a+1,a+nx+1,a+nx],1)

g=material('白纸');co=g.n('TexCoord').outputs['Object'];sx=g.n('SeparateXYZ');g.l(co,sx.inputs[0])
wob=g.m2('MULTIPLY',g.m2('SUBTRACT',g.noise(300,2,co),.5),.00005)
yy=g.m2('ADD',g.m2('ADD',sx.outputs[1],-ROW0),wob);fr=g.m2('ABSOLUTE',g.m2('WRAP',yy,PIT/2,-PIT/2))
ink=g.rng(fr,.00012,.00020,1,0);ink=g.m2('MULTIPLY',ink,g.rng(g.noise(4200,3,co),.32,.55,.25,.85))
ink=g.m2('MULTIPLY',ink,g.rng(sx.outputs[1],ROW0+.003,ROW0+.004,1,0))
red=g.rng(g.m2('ABSOLUTE',g.m2('ADD',sx.outputs[0],.0985)),.00014,.00022,.7,0)
mot=g.noise(900,5,co);base=g.mix(g.rng(mot,.3,.7),(.66,.64,.58),(.74,.72,.66))

gr=g.rng(g.noise(38,4,co,rough=.6,dist=.8),.56,.70);sp=g.n('TexVoronoi');sp.inputs['Scale'].default_value=62;g.l(co,sp.inputs['Vector']);spn=g.n('SeparateColor');g.l(sp.outputs['Color'],spn.inputs[0])
sdot=g.m2('MULTIPLY',g.rng(g.m2('ADD',sp.outputs['Distance'],g.m2('MULTIPLY',g.m2('SUBTRACT',g.noise(1500,3,co),.5),.05)),g.m2('MULTIPLY',spn.outputs[1],.13),g.m2('ADD',g.m2('MULTIPLY',spn.outputs[1],.13),.02),1,0),g.m2('GREATER_THAN',spn.outputs[0],.90))
base=g.mix(g.m2('MULTIPLY',gr,.30),base,(.52,.46,.34));base=g.mix(g.m2('MULTIPLY',sdot,.55),base,(.30,.17,.07))
g.put(g.b.inputs['Base Color'],g.mix(red,g.mix(ink,base,(.16,.40,.70)),(.75,.25,.25)))
g.b.inputs['Roughness'].default_value=.82;g.b.inputs['Specular IOR Level'].default_value=.25
st=g.n('Mapping');st.inputs['Scale'].default_value=(1,.33,1);g.l(co,st.inputs[0])
h1=g.noise(5200,4,st.outputs[0],dist=1.2);st2=g.n('Mapping');st2.inputs['Scale'].default_value=(.3,1,1);st2.inputs['Rotation'].default_value=(0,0,.5);g.l(co,st2.inputs[0]);h2=g.noise(4300,4,st2.outputs[0],dist=1.5)
hh=g.m2('ADD',g.m2('ADD',h1,h2),g.m2('MULTIPLY',g.noise(700,3,co),1.6))
bp=g.n('Bump');bp.inputs['Strength'].default_value=.55;bp.inputs['Distance'].default_value=.00006;g.l(hh,bp.inputs['Height']);g.l(bp.outputs[0],g.b.inputs['Normal'])
PAPER=g.m
nx,ny=216,286;X,Y=np.meshgrid(np.linspace(-W/2,W/2,nx),np.linspace(-H/2,H/2,ny));X=X.ravel();Y=Y.ravel()
npmesh('PAGE',np.stack([X,Y,U(X,Y)],1),grid(nx,ny),PAPER)

n=95000;fx=rs.uniform(-W/2,W/2,n);fy=rs.uniform(-H/2,H/2,n);an=rs.uniform(0,2*np.pi,n);ln=rs.gamma(3,.00026,n);wd=rs.uniform(.000005,.000013,n);cv=rs.normal(0,1.1,n);up=np.where(rs.rand(n)<.12,rs.uniform(.00004,.00022,n),.00001)
Vs=[];q=np.linspace(-.5,.5,5)
for t in q:
    a=an+cv*t;px=fx+np.cos(a)*ln*t;py=fy+np.sin(a)*ln*t;z=U(px,py)+.000012+up*(1-(2*t)**2)
    for s in(-1,1):Vs.append(np.stack([px-np.sin(an)*wd*s,py+np.cos(an)*wd*s,z],1))
Vs=np.stack(Vs,1).reshape(-1,3);b=np.arange(n)[:,None]*10;F=np.concatenate([np.concatenate([b+2*i,b+2*i+1,b+2*i+3,b+2*i+2],1) for i in range(4)])
fm=mat('纸纤维',(.76,.74,.68),.7);npmesh('FIBRE',Vs,F,fm)

edge=material('纸边');ez=edge.n('SeparateXYZ');edge.l(edge.n('TexCoord').outputs['Object'],ez.inputs[0]);w=edge.m2('SINE',edge.m2('MULTIPLY',ez.outputs[2],9000));edge.put(edge.b.inputs['Base Color'],edge.mix(edge.rng(w,-1,1),(.55,.54,.50),(.82,.81,.77)))
P(box('STACK',(0,0,-.0052),(W-.001,H-.001,.0095),edge.m,.0004));P(box('COVER',(0,-.001,-.0112),(W+.006,H+.006,.0022),mat('本子底',(.05,.035,.025),.6,bump=.3,scale=900),.0008))
wire=mat('线圈',(.55,.56,.58),.25,1.);hole=mat('孔',(.03,.03,.03),.9)
for i in range(30):
    x=-W/2+.008+i*(W-.016)/29;V=[];F=[];r=.0065;a0=.00055
    for u in range(25):
        a=2*math.pi*u/24;c=Vector((x+(.0018*u/24),H/2+.001+r*math.cos(a),-.004+r*math.sin(a)))
        for v in range(8):
            b=2*math.pi*v/8;V.append(c+Vector((a0*math.sin(b),a0*math.cos(b)*math.cos(a),a0*math.cos(b)*math.sin(a))))
        if u<24:F+=[(u*8+v,u*8+(v+1)%8,u*8+8+(v+1)%8,u*8+8+v) for v in range(8)]
    P(mesh('COIL',V,F,wire,smooth=True))
    P(lathe('HOLE',[(0,.0004),(.0018,.0004)],hole,(x,H/2-.0062,float(U(x,H/2-.006))),16))
gf=material('泡沫箱');cf=gf.n('TexCoord').outputs['Object'];vo=gf.n('TexVoronoi');vo.inputs['Scale'].default_value=300;gf.l(cf,vo.inputs['Vector']);vc=gf.n('SeparateColor');gf.l(vo.outputs['Color'],vc.inputs[0]);nb=gf.noise(9,6,cf,rough=.65)
gf.put(gf.b.inputs['Base Color'],gf.mix(gf.rng(nb,.42,.70),gf.mix(vc.outputs[0],(.60,.61,.60),(.70,.71,.69)),(.30,.27,.21)));gf.put(gf.b.inputs['Roughness'],gf.rng(gf.noise(14,4,cf),.40,.60,.28,.8))
bf=gf.n('Bump');bf.inputs['Strength'].default_value=.8;bf.inputs['Distance'].default_value=.0010;gf.l(gf.m2('ADD',gf.m2('MULTIPLY',vo.outputs['Distance'],-1.),gf.m2('MULTIPLY',nb,2.2)),bf.inputs['Height']);gf.l(bf.outputs[0],gf.b.inputs['Normal']);foam=gf.m;tape=mat('封箱带',(.30,.45,.62),.25,coat=.6)
LT=-.0123
for i,(z,dx,dy,rz) in enumerate(((LT-.001,0,.0,.05),(LT-.336,.012,-.01,-.03),(LT-.671,-.01,.008,.06))):
    P(box(f'LID{i}',(dx,dy,z-.018),(.64,.46,.038),foam,.009,(0,0,rz)));P(box(f'BOX{i}',(dx,dy,z-.04-.143),(.61,.43,.286),foam,.012,(0,0,rz)))
    P(box(f'TAPE{i}',(dx+.215,dy,z-.018),(.05,.464,.0386),tape,.009,(0,0,rz)))

dv=mat('水珠',(.95,.98,1),.02,trans=1.,ior=1.33)
for i in range(130):
    x,y=rr.uniform(-.30,.30),rr.uniform(-.215,.215)
    if abs(x)<W/2+.012 and abs(y)<H/2+.016:continue
    r=rr.uniform(.0012,.0042);o=P(lathe('DROP',[(r,0),(r*.96,r*.22),(r*.75,r*.42),(r*.4,r*.52),(0,r*.55)],dv,(x,y,LT),14));o.scale=(rr.uniform(.8,1.3),rr.uniform(.8,1.2),1)

pen=D.objects.new('PEN',None);S.collection.objects.link(pen);P(pen)
pb=mat('笔杆',(.012,.03,.10),.18,coat=.8);pm=mat('笔金属',(.75,.76,.78),.16,1.)
def onpen(o): o.parent=pen;o.rotation_euler=(math.pi/2,0,0);return o
onpen(lathe('PENB',[(.0034,-.062),(.0046,-.05),(.0048,-.01),(.0048,.055),(.0046,.0555)],pb,n=6));onpen(lathe('PENT',[(0,-.076),(.0004,-.0757),(.0006,-.073),(.0012,-.071),(.0034,-.0622)],pm,n=32));onpen(lathe('PENC',[(.005,.055),(.0052,.056),(.0052,.0625),(.004,.0632),(.0026,.0635),(.0026,.072),(0,.0725)],pm,n=32))
P(box('CLIP',(0,0,0),(.0028,.036,.0012),pm,.0005),pen).location=(0,-.036,.0064)
pen.rotation_mode='XYZ'

def inkmat(name,col=(.012,.022,.085),halo=False,dent=None):
    g=material(name);f=g.frame();age=g.m2('SUBTRACT',f,g.at('w'));co=g.n('TexCoord').outputs['Object']
    a=g.rng(age,0,1.5 if not halo else 16);n=g.m2('ADD',g.m2('MULTIPLY',g.noise(3800,3,co),.6),g.m2('MULTIPLY',g.noise(260,2,co),.4))
    if dent: a=dent
    elif halo: a=g.m2('MULTIPLY',a,g.rng(n,.42,.62,0,.34))
    else: a=g.m2('MULTIPLY',a,g.rng(n,.36,.50,.38,1.))
    wet=g.rng(age,4,46,1,0);g.put(g.b.inputs['Base Color'],g.mix(wet,col,tuple(c*.55 for c in col)));g.put(g.b.inputs['Roughness'],g.rng(age,4,40,.10,.62))
    g.b.inputs['Specular IOR Level'].default_value=.22
    tr=g.n('BsdfTransparent');mx=g.n('MixShader');g.put(mx.inputs[0],a);g.l(tr.outputs[0],mx.inputs[1]);g.l(g.b.outputs[0],mx.inputs[2]);g.l(mx.outputs[0],g.out.inputs[0]);return g.m
def prep(jobs):
    """render script"""
    sc=D.scenes.new('_tmp');todo={};objs=[]
    def mk(body,fn,off):
        c=D.curves.new('_g','FONT');c.body=body;c.font=T.font(fn);c.size=1;c.offset=off;c.resolution_u=5;o=D.objects.new('_g',c);sc.collection.objects.link(o);objs.append(o);return o
    for txt,fn,off in jobs:
        for ch in set(txt)-set(' 　\n'):
            f2=T._font_for(ch,fn);todo.setdefault(('G',f2,ch,off),None)
            if off is None or ord(ch)<0x2E80: todo.setdefault(('W',f2,ch),None)
        for ch in ' 　':todo.setdefault(('W',fn,ch),None)
    for k_ in todo:
        if k_[0]=='G' and k_[3] is not None:todo[k_]=mk(k_[2],k_[1],k_[3])
        elif k_[0]=='W' and not(ord(k_[2])>=0x2E80 and k_[2] not in '“”‘’'):todo[k_]=(mk('H'+k_[2]+'H',k_[1],0),mk('HH',k_[1],0))
    vl=sc.view_layers[0];vl.update();dg=vl.depsgraph
    for k_,o in todo.items():
        if o is None:continue
        if k_[0]=='G':
            e=o.evaluated_get(dg);me=e.to_mesh();CACHE[f'G_{k_[1]}_{ord(k_[2])}_{k_[3]}']=([v.co[:2] for v in me.vertices],[tuple(p.vertices) for p in me.polygons]);e.to_mesh_clear()
        else:T._W[(k_[2],k_[1])]=max(.05,o[0].evaluated_get(dg).dimensions.x-o[1].evaluated_get(dg).dimensions.x)
    for o in objs:c=o.data;D.objects.remove(o);D.curves.remove(c)
    D.scenes.remove(sc)
CACHE={}
STRIKE=[];ENDX={}
def write(lines,mt,size=.0068,fn='MaShanZheng-Regular.ttf',off=0.,lift=.00005,name='INK',shift=(0,0),jit=1.,pen_=False):
    """render script"""
    V=[];F=[];Wt=[];R=random.Random(77);dg=bpy.context.evaluated_depsgraph_get()
    for li,(txt,x,y0,t0,dur) in enumerate(lines):
        st0=None;x_0=x
        y0=row(y0) if isinstance(y0,int) else y0;fr=T.char_frames(txt,1+t0*FPS,dur*FPS);step=dur*FPS/max(1,len(txt))
        for ch,f in zip(txt,fr):
            if ch=='~':
                if st0 is None:st0=x
                else:STRIKE.append((st0,x,y0));st0=None
                continue
            f2=T._font_for(ch,fn);adv=T._advance(ch,f2)*size*(1. if ord(ch)<0x2E80 else .93);q_=(x-x_0)*42+li*9.7;fast=noise.noise(Vector((q_*.55,li*3.3,1)));sp=R.uniform(-.05,.05)*jit;dy=(R.uniform(-.0002,.0002)+.0007*noise.noise(Vector((q_*.5,li*5.1,6))))*jit*size/.0068;sc=size*(1+.10*noise.noise(Vector((q_,li*2.1,3)))+R.uniform(-.05,.05));shr=.10+.16*fast+R.uniform(-.05,.05);sxx=1+.13*fast+R.uniform(-.06,.06);syy=1-.08*fast+R.uniform(-.05,.05);adv*=1+.13*fast;wa,wb=R.uniform(0,6),R.uniform(0,6)
            if ch in ' 　':x+=size*(.32 if ch==' ' else .75);continue
            kk=f'G_{f2}_{ord(ch)}_{off}'
            vs,fs=CACHE[kk];b=len(V);ca,sa=math.cos(sp),math.sin(sp)
            g0=len(V)
            for vx,vy in vs:
                vx,vy=(vx+shr*vy)*sxx+.016*math.sin(5*vy+wa),vy*syy+.016*math.sin(6*vx+wb)
                px=x+(vx*ca-vy*sa)*sc+shift[0];py=y0+size*.10+dy+(vx*sa+vy*ca)*sc+shift[1];V.append((px,py,0));Wt.append(f+min(step,5)*(.55*vx+.45*(1-vy)))
            F+=[tuple(b+i for i in q) for q in fs]
            if pen_ and ch.isalnum():
                pts=V[g0:];a_=min(pts,key=lambda q:q[0]-q[1]*.55);z_=max(pts,key=lambda q:q[0]-q[1]*(.5 if R.random()<.7 else -.4));u_=size/.0088
                if R.random()<.62:
                    r_=R.uniform(.00017,.00031)*u_;b=len(V);V.append((a_[0]+.0001,a_[1]-.0001,0));Wt.append(f)
                    for k_ in range(11):t_=k_*2*math.pi/11;q_r=r_*(1+R.uniform(-.28,.28));V.append((a_[0]+.0001+q_r*math.cos(t_)*1.25,a_[1]-.0001+q_r*math.sin(t_),0));Wt.append(f)
                    F+=[(b,b+1+k_,b+1+(k_+1)%11) for k_ in range(11)]
                if R.random()<.70:
                    ln_=R.uniform(.0005,.0014)*u_*(1.7 if fast>.15 else 1.);hd=R.uniform(-.25,.75);cv_=R.uniform(-1.,1.4);b=len(V);px_,py_=z_[0]-.00012,z_[1]
                    for k_ in range(8):
                        t_=k_/7;h_=hd+cv_*t_;wd_=.000105*u_*(1-t_)**.8+.000012;V.append((px_-math.sin(h_)*wd_,py_+math.cos(h_)*wd_,0));V.append((px_+math.sin(h_)*wd_,py_-math.cos(h_)*wd_,0));Wt+=[f,f];px_+=math.cos(h_)*ln_/7;py_+=math.sin(h_)*ln_/7
                        if k_:c_=b+2*k_;F.append((c_-2,c_-1,c_+1,c_))
            x+=adv;ENDX[(name,li)]=x
    A=np.array(V);A[:,2]=U(A[:,0],A[:,1])+lift;o=mesh(name,A.tolist(),F,mt);attr(o,'w',Wt);o.visible_shadow=False;P(o);return o
L0=-.0930;FN='LiuJianMaoCao-Regular.ttf';BASE=13
NOTES=['12/31/2026  2:53 AM  Fulton Fish Market, Bronx','11:05 PM  A. Laviano leaves the club, 13th Ave','blk GMC Yukon, plate LVN 88, west on 278','~11:20~ 11:35 PM  Fusco + Costa at yard, Newark',
 'Kessler Auto Recycling, Doremus Ave','hearse already gone. missed by ~20~ 15 min','hearse: blk, plate BNF 91, no right mirror','11:58 PM  phone rings inside the casket, 1st time',
 '~Broome~ Canal St, by the steam stack. 40 sec','who heard it: the kid ~who took~ driving, 17','12:27 AM  Madison Ave, going north, snow','1:10 AM  white Lincoln, plate RP 62, to Brooklyn','name:                Carlyle Hotel',
 'Basement, 8th Ave -  one cup of jasmine tea.']
REC=[(t,L0+.0012*math.sin(i*2.3),i,-60,.1) for i,t in enumerate(NOTES)]
OLD=[('Who drove the hearse',-.080,-.0330,-60,.1),('young man  seventeen',-.050,-.0520,-60,.1),('here in one piece',-.075,-.0700,-60,.1),('Rosalie B  daughter',-.040,-.0980,-60,.1)]
rt=''.join(NOTES);ot=''.join(r_[0] for r_ in OLD)
prep([(rt,FN,.011),(rt,FN,.013),(ot,FN,.02)])
IK=inkmat('圆珠笔',(.012,.026,.17));write(REC,IK,.0088,FN,off=.011,name='INK',pen_=True)

PX,PY=ENDX[('INK',BASE)]+.0015,row(BASE)-.0012;TH=-2.50;dr_=Vector((-math.sin(TH),math.cos(TH),0));pen.location=(PX+dr_.x*.076,PY+dr_.y*.076,.0050)
for f_ in range(1,S.frame_end+2,2):
    s_=f_/FPS;k_=math.exp(-max(0,s_-3.)*.55)*math.sin(s_*4.4);pen.rotation_euler=(-.004,.5+.40*k_,TH+math.pi+.012*k_);pen.keyframe_insert('rotation_euler',frame=f_)

V=[];F=[];rs_=random.Random(5)
for x0,x1,y in STRIKE:
    y+=.0088*.36;pts=[];m_=5
    for q in range(m_):
        a,b_=(x0-.0006,x1+.0008) if q%2==0 else (x1+.0004,x0-.0003)
        for i in range(10):t=i/10;pts.append(Vector((a+(b_-a)*t,y+(q-2)*.00042+.0005*noise.noise(Vector((t*3,q*4.4,y*900)))+(.0006*(t-.5)),0)))
    for i,p in enumerate(pts):
        d=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]);n_=Vector((-d.y,d.x,0)).normalized()*.00017*(1+.4*noise.noise(p*2500));V+=[p+n_,p-n_]
        if i:b=len(V)-4;F.append((b,b+1,b+3,b+2))
A=np.array([v[:] for v in V]);A[:,2]=U(A[:,0],A[:,1])+.00006;o=mesh('STRIKE',A.tolist(),F,IK);attr(o,'w',np.full(len(V),-900.));o.visible_shadow=False;P(o)
for nm,cc,al,sh in(('压a',(.10,.09,.08),.30,(.00002,.00016)),('压b',(1,.97,.88),.42,(-.00002,-.00018))): write(REC,inkmat(nm,cc,dent=al),.0088,FN,off=.013,name=nm,lift=.00003,shift=sh,pen_=True)

for nm,cc,al,sh in(('DENTa',(.42,.43,.47),.20,(-.00010,.00008)),('DENTb',(1,1,1),.35,(.00010,-.00008))): write(OLD,inkmat(nm,cc,dent=al),.0095,FN,off=.02,name=nm,lift=.00002 if nm=='DENTa' else .00003,shift=sh)

def field(name,segs,inside,x0,x1,y0,y1,cell,mt,lift=.00006):
    nx,ny=int((x1-x0)/cell)+1,int((y1-y0)/cell)+1;X,Y=np.meshgrid(np.linspace(x0,x1,nx),np.linspace(y0,y1,ny));X=X.ravel();Y=Y.ravel();kd=KDTree(len(segs))
    for i,p in enumerate(segs):kd.insert((p[0],p[1],0),i)
    kd.balance();d=np.array([kd.find((x,y,0))[2] for x,y in zip(X,Y)]);d=np.where([inside(x,y) for x,y in zip(X,Y)],d,-d)
    keep=d>-.0024;F=grid(nx,ny);F=F[keep[F].any(1)];o=npmesh(name,np.stack([X,Y,U(X,Y)+lift],1),F,mt);attr(o,'sd',d*1000);attr(o,'u',(X-x0)/(x1-x0));o.visible_shadow=False;return o
def dense(poly,cell):
    out=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        n=max(1,int(math.hypot(b[0]-a[0],b[1]-a[1])/cell));out+=[(a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n) for i in range(n)]
    return out
def inpoly(polys):
    def f(x,y):
        c=False
        for p in polys:
            for (ax,ay),(bx,by) in zip(p,p[1:]+p[:1]):
                if (ay>y)!=(by>y) and x<(bx-ax)*(y-ay)/(by-ay)+ax:c=not c
        return c
    return f
def bleed(name,t_in,t_full,t_dry,t_gone,smax,stag=.35,col=(.008,.016,.070),rough_edge=.55):
    """render script"""
    g=material(name);f=g.frame();sd=g.at('sd');u=g.at('u');co=g.n('TexCoord').outputs['Object']
    n1=g.noise(1100,5,co,rough=.62);n2=g.noise(5200,3,co);n=g.m2('ADD',g.m2('MULTIPLY',g.m2('SUBTRACT',n1,.5),rough_edge*2.4),g.m2('MULTIPLY',g.m2('SUBTRACT',n2,.5),rough_edge*.7))
    s=lambda a,b,st:g.rng(g.m2('SUBTRACT',f,g.m2('MULTIPLY',u,st*(b-a)*FPS)),1+a*FPS,1+(b-st*(b-a))*FPS)
    p=s(t_in,t_full,stag);d=s(t_dry,t_gone,stag*.7)
    th=g.m2('ADD',g.m2('MULTIPLY',g.m2('SUBTRACT',1.,p),smax*1.25),g.m2('MULTIPLY',d,smax*1.35))
    e=g.m2('SUBTRACT',g.m2('ADD',sd,n),th);core=g.rng(e,-.05,.10);on=g.rng(p,0,.06)
    halo=g.m2('MULTIPLY',g.rng(e,-1.5,.0),g.m2('MULTIPLY',g.rng(n1,.36,.66,.12,.5),g.m2('SUBTRACT',1.,d)))
    left=g.rng(d,.35,1.,1,0);rim=g.m2('MULTIPLY',g.m2('MULTIPLY',g.rng(e,.0,.35,1,0),core),d)
    a=g.m2('MULTIPLY',g.m2('MULTIPLY',g.m2('MAXIMUM',g.m2('MULTIPLY',core,g.rng(n2,.2,.5,.86,1.)),halo),on),left)
    c=g.mix(d,g.mix(core,(.10,.16,.42),col),(.22,.28,.46));c=g.mix(rim,c,(.03,.05,.18))
    g.put(g.b.inputs['Base Color'],c);g.put(g.b.inputs['Roughness'],g.rng(d,0,.3,.09,.75))
    b=g.n('Bump');b.inputs['Strength'].default_value=.5;b.inputs['Distance'].default_value=.0002;g.l(g.m2('MULTIPLY',core,g.m2('SUBTRACT',1.,d)),b.inputs['Height']);g.l(b.outputs[0],g.b.inputs['Normal'])
    tr=g.n('BsdfTransparent');mx=g.n('MixShader');g.put(mx.inputs[0],a);g.l(tr.outputs[0],mx.inputs[1]);g.l(g.b.outputs[0],mx.inputs[2]);g.l(mx.outputs[0],g.out.inputs[0]);return g.m
def bigtext(name,txt,cx,cy,size,mt,cell=.00016,fn='MaShanZheng-Regular.ttf'):
    c=D.curves.new('_b','FONT');c.body=txt;c.font=T.font(fn);c.size=size;c.align_x='CENTER';c.space_character=1.04;c.offset=size*.008;o=D.objects.new('_b',c);S.collection.objects.link(o);bpy.context.view_layer.update()
    me=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();V=[Vector((v.co.x+cx,v.co.y+cy,0)) for v in me.vertices];Fs=[tuple(p.vertices) for p in me.polygons];cnt={}

    key_=lambda i:(round(V[i].x*2e6),round(V[i].y*2e6))
    for q in Fs:
        for a,b in zip(q,q[1:]+q[:1]):k=tuple(sorted((key_(a),key_(b))));cnt.setdefault(k,[0,V[a],V[b]]);cnt[k][0]+=1
    seg=[]
    for n_,a,b in cnt.values():
        if n_==1:
            m=max(1,int((b-a).length/(cell*.5)));seg+=[a.lerp(b,i/m)[:2] for i in range(m)]
    bv=BVHTree.FromPolygons(V,Fs);D.objects.remove(o);D.curves.remove(c);xs=[v.x for v in V];ys=[v.y for v in V];m=.0025
    return field(name,seg,lambda x,y:bv.ray_cast(Vector((x,y,1)),Vector((0,0,-1)))[0] is not None,min(xs)-m,max(xs)+m,min(ys)-m,max(ys)+m,cell,mt)

cx,cy=-.0635,row(12)+.0026;bl=[(cx+(.0092+.0024*noise.noise(Vector((math.cos(a)*1.6,math.sin(a)*1.6,4))))*math.cos(a),cy+(.0050+.0018*noise.noise(Vector((math.cos(a)*2,math.sin(a)*2,9))))*math.sin(a)) for a in [i*2*math.pi/120 for i in range(120)]]
g=material('墨滴');sd=g.at('sd');co=g.n('TexCoord').outputs['Object']
n1=g.noise(620,6,co,rough=.68,dist=1.2);n2=g.noise(2600,4,co,dist=2.);n3=g.noise(170,3,co)
e=g.m2('ADD',sd,g.m2('ADD',g.m2('MULTIPLY',g.m2('SUBTRACT',n1,.5),2.7),g.m2('MULTIPLY',g.m2('SUBTRACT',n2,.5),1.8)))
body=g.rng(e,-.35,.55);feather=g.m2('MULTIPLY',g.rng(e,-2.0,.2),.34);a=g.m2('MULTIPLY',g.m2('MAXIMUM',g.m2('MULTIPLY',body,g.rng(n3,.3,.7,.90,1.)),feather),g.rng(sd,-2.2,-1.2))
pool=g.m2('MULTIPLY',g.rng(g.m2('ADD',sd,g.m2('MULTIPLY',g.m2('SUBTRACT',n3,.5),3.)),1.2,2.3),body)
g.put(g.b.inputs['Base Color'],g.mix(pool,g.mix(body,(.11,.17,.42),(.014,.026,.135)),(.006,.008,.034)));g.put(g.b.inputs['Roughness'],g.mix(pool,(.90,)*3,(.72,)*3));g.b.inputs['Specular IOR Level'].default_value=.02
sx=g.n('SeparateXYZ');g.l(co,sx.inputs[0]);px,py=g.m2('SUBTRACT',sx.outputs[0],cx+.0021),g.m2('SUBTRACT',sx.outputs[1],cy+.0005);rad=g.m2('MULTIPLY',g.m2('SQRT',g.m2('ADD',g.m2('MULTIPLY',px,px),g.m2('MULTIPLY',g.m2('MULTIPLY',py,py),3.2))),1000);rad=g.m2('ADD',rad,g.m2('MULTIPLY',g.m2('SUBTRACT',n2,.5),.9))
rim=g.m2('MULTIPLY',g.rng(rad,.45,.70),g.rng(rad,.75,1.25,1,0));hgt=g.m2('ADD',g.m2('MULTIPLY',rim,1.),g.m2('ADD',g.m2('MULTIPLY',g.rng(rad,.2,.6,-1.4,0),1.),g.m2('MULTIPLY',n1,.35)))
b=g.n('Bump');b.inputs['Strength'].default_value=.5;b.inputs['Distance'].default_value=.00012;g.l(hgt,b.inputs['Height']);g.l(b.outputs[0],g.b.inputs['Normal'])
tr=g.n('BsdfTransparent');mx=g.n('MixShader');g.put(mx.inputs[0],a);g.l(tr.outputs[0],mx.inputs[1]);g.l(g.b.outputs[0],mx.inputs[2]);g.l(mx.outputs[0],g.out.inputs[0])
field('BLOT',dense(bl,.0002),inpoly([bl]),cx-.0150,cx+.0150,cy-.0100,cy+.0100,.0002,g.m)

CX,CY=.158,-.050;CR=.0205;CZ=LT
cup=D.objects.new('CUP',None);S.collection.objects.link(cup);P(cup);cup.location=(CX,CY,CZ)
RX,RY=.074,-.088
g=material('茶印');co=g.n('TexCoord').outputs['Object'];sx=g.n('SeparateXYZ');g.l(co,sx.inputs[0]);n1=g.noise(420,5,co);n2=g.noise(3000,3,co)
dx,dy=g.m2('SUBTRACT',sx.outputs[0],RX),g.m2('SUBTRACT',sx.outputs[1],RY);rad=g.m2('SQRT',g.m2('ADD',g.m2('MULTIPLY',dx,dx),g.m2('MULTIPLY',dy,dy)));rad=g.m2('ADD',rad,g.m2('MULTIPLY',g.m2('SUBTRACT',n1,.5),.0022))
ang=g.m2('ARCTAN2',dy,dx);p=.86
sweep=g.rng(g.m2('SUBTRACT',g.m2('MULTIPLY',1.,p*1.25),g.m2('ADD',g.m2('DIVIDE',ang,2*math.pi),.5)),0,.12)
d_=g.m2('ABSOLUTE',g.m2('SUBTRACT',rad,CR));ring=g.rng(d_,.0007,.0017,1,0);rim=g.m2('MULTIPLY',g.rng(g.m2('ABSOLUTE',g.m2('SUBTRACT',d_,.0013)),.0,.0004,1,0),.75)
a=g.m2('MULTIPLY',g.m2('MAXIMUM',g.m2('MULTIPLY',ring,g.rng(n1,.35,.6,.38,.72)),g.m2('MULTIPLY',rim,g.rng(n2,.3,.6,.3,1))),sweep)
inn=g.m2('MULTIPLY',g.rng(rad,CR-.001,CR,.10,0),sweep);a=g.m2('MAXIMUM',a,inn)
g.b.inputs['Base Color'].default_value=(.40,.19,.045,1);g.b.inputs['Roughness'].default_value=.06;g.b.inputs['Coat Weight'].default_value=.6
tr=g.n('BsdfTransparent');mx=g.n('MixShader');g.put(mx.inputs[0],a);g.l(tr.outputs[0],mx.inputs[1]);g.l(g.b.outputs[0],mx.inputs[2]);g.l(mx.outputs[0],g.out.inputs[0])
X,Y=np.meshgrid(np.linspace(RX-.03,RX+.03,61),np.linspace(RY-.03,RY+.03,61));X=X.ravel();Y=Y.ravel();npmesh('RING',np.stack([X,Y,U(X,Y)+.00007],1),grid(61,61),g.m).visible_shadow=False

prof=[(.0165,.0012),(.0190,.0),(.0205,.0001),(.0210,.0016),(.0212,.0046),(.0232,.0064),(.0275,.0105),(.0316,.0170),(.0343,.0250),(.0358,.0335),(.0366,.0410),(.0372,.0462),(.0373,.0474),(.0370,.0480),(.0364,.0479),(.0359,.0470),(.0352,.0410),(.0342,.0335),(.0326,.0255),(.0298,.0180),(.0256,.0122),(.0200,.0088),(.0120,.0074),(.0004,.0070)]
NS=160;CHIP=-2.05
g=material('白瓷');co=g.n('TexCoord').outputs['Object'];n=g.noise(160,4,co);q=1.;sz=g.n('SeparateXYZ');g.l(co,sz.inputs[0]);zz_=g.m2('ADD',sz.outputs[2],g.m2('MULTIPLY',g.m2('SUBTRACT',g.noise(110,4,co),.5),.0030))
por=g.mix(g.rng(n,.35,.7),(.70,.70,.665),(.78,.775,.74));ins_=g.at('ins')
st1=g.rng(g.m2('ABSOLUTE',g.m2('SUBTRACT',zz_,.0402)),.0002,.0010,1,0);st2=g.rng(zz_,.036,.043,.45,0);dr=g.m2('MULTIPLY',g.rng(g.noise(230,2,co),.60,.70),g.rng(zz_,.041,.047,.5,.1))
stn=g.m2('MULTIPLY',g.m2('MAXIMUM',g.m2('MAXIMUM',g.m2('MULTIPLY',st1,.75),st2),dr),ins_);POT=g.mix(stn,por,(.33,.17,.055));foot=g.rng(zz_,.0,.007,.45,0);POT=g.mix(foot,POT,(.26,.19,.11));POT=g.mix(g.at('chip'),POT,(.47,.38,.27))
g.put(g.b.inputs['Base Color'],POT);g.b.inputs['Roughness'].default_value=.07;g.b.inputs['Coat Weight'].default_value=.5;g.b.inputs['Coat Roughness'].default_value=.03
g.b.inputs['Subsurface Weight'].default_value=.55;g.b.inputs['Subsurface Radius'].default_value=(.004,.003,.002);g.b.inputs['Subsurface Scale'].default_value=1.
g.put(g.b.inputs['Transmission Weight'],g.m2('MULTIPLY',0.,.7));g.b.inputs['IOR'].default_value=1.45
b=g.n('Bump');b.inputs['Strength'].default_value=.12;b.inputs['Distance'].default_value=.0004;g.l(n,b.inputs['Height']);g.l(b.outputs[0],g.b.inputs['Normal'])
CUP=P(lathe('CUPM',prof,g.m,n=NS),cup);chip=[];ins=[]
for i,v in enumerate(CUP.data.vertices):
    k_,a_=divmod(i,NS);a_=a_*2*math.pi/NS;d=(a_-CHIP+math.pi)%(2*math.pi)-math.pi;w_=max(0,1-(d/.085)**2)*(1 if 10<=k_<=16 else 0);w_*=.75+.5*noise.noise(Vector((a_*40,k_,2)))
    if w_>0:v.co.z-=.0026*w_*(1 if 11<=k_<=15 else .45);v.co.x*=1-.012*w_;v.co.y*=1-.012*w_
    chip.append(min(1,w_*1.6));ins.append(1. if k_>=15 else 0.)
    r_=1+.0045*math.sin(2*a_+.7)+.0025*math.sin(3*a_);v.co.x*=r_;v.co.y*=r_;v.co.z+=.0004*math.sin(2*a_+1.9)*(v.co.z/.048)
attr(CUP,'chip',chip);attr(CUP,'ins',ins)

TZ=.0385
def rin(z):
    q=[(b,a) for a,b in prof[15:]][::-1]
    for (z0,r0),(z1,r1) in zip(q,q[1:]):
        if z0<=z<=z1:return r0+(r1-r0)*(z-z0)/max(1e-9,z1-z0)
    return prof[15][0]
DROP_T=10.5;FXY=(-.004,.003)
g=material('茶汤');co=g.n('TexCoord').outputs['Object'];f=g.frame();sx=g.n('SeparateXYZ');g.l(co,sx.inputs[0])
g.b.inputs['Base Color'].default_value=(.86,.50,.11,1);g.b.inputs['Transmission Weight'].default_value=1.;g.b.inputs['IOR'].default_value=1.33;g.b.inputs['Roughness'].default_value=.0
R_=rin(TZ)*.9985
rad0=g.m2('MULTIPLY',g.m2('SQRT',g.m2('ADD',g.m2('MULTIPLY',sx.outputs[0],sx.outputs[0]),g.m2('MULTIPLY',sx.outputs[1],sx.outputs[1]))),R_)
ax,ay=g.m2('SUBTRACT',g.m2('MULTIPLY',sx.outputs[0],R_),FXY[0]),g.m2('SUBTRACT',g.m2('MULTIPLY',sx.outputs[1],R_),FXY[1]);rad=g.m2('SQRT',g.m2('ADD',g.m2('MULTIPLY',ax,ax),g.m2('MULTIPLY',ay,ay)))
age=g.m2('DIVIDE',g.m2('SUBTRACT',f,1+DROP_T*FPS),FPS)
rad=g.m2('ADD',rad,g.m2('MULTIPLY',g.m2('SUBTRACT',g.noise(1.7,2,co,'4D',g.m2('MULTIPLY',f,.02)),.5),.0022))
ct=g.m2('MULTIPLY',age,.040);q=g.m2('SUBTRACT',rad,ct)
rip=g.m2('MULTIPLY',g.m2('MULTIPLY',g.m2('SINE',g.m2('MULTIPLY',q,1000)),g.m2('MULTIPLY',g.rng(g.m2('ABSOLUTE',g.m2('ADD',q,.006)),.001,.0105,1,0),g.rng(rad,.004,.036,1.,.35))),g.val([(sec(DROP_T)-1,0.),(sec(DROP_T)+1,1.),(sec(DROP_T+.5),.8),(sec(DROP_T+1.),.25),(sec(DROP_T+1.4),0.)]))
uvm=g.n('Mapping');uvm.inputs['Scale'].default_value=(R_,R_,R_);g.l(co,uvm.inputs[0])
n=g.noise(70,1.2,uvm.outputs[0],'4D',g.m2('MULTIPLY',f,.030));amp=g.val([(1,.10),(sec(7.2),.22),(sec(8.4),.075),(sec(DROP_T)-2,.060),(sec(DROP_T)+4,.42),(sec(11.5),.16),(sec(12.4),.08),(sec(15),.07)])
hgt=g.m2('ADD',g.m2('MULTIPLY',rip,.00016),g.m2('MULTIPLY',g.m2('MULTIPLY',n,amp),.0011));b=g.n('Bump');b.inputs['Strength'].default_value=1.;b.inputs['Distance'].default_value=1.
g.l(hgt,b.inputs['Height']);g.l(b.outputs[0],g.b.inputs['Normal'])
gs=g.n('BsdfAnisotropic');gs.inputs['Roughness'].default_value=.035;gs.inputs['Color'].default_value=(.86,.72,.50,1);g.l(b.outputs[0],gs.inputs['Normal'])
fac=g.val([(1,.10),(sec(6.6),.10),(sec(7.7),.80),(sec(DROP_T),.80),(sec(DROP_T+.42),.60),(sec(DROP_T+.95),.10),(sec(15),.06)]);mr=g.n('MixShader');rn=g.m2('ADD',g.m2('MULTIPLY',rad0,1/R_),g.m2('MULTIPLY',g.m2('SUBTRACT',n,.5),.9));g.l(g.m2('MULTIPLY',fac,g.rng(rn,.52,.98,1.,.30)),mr.inputs[0]);g.l(g.b.outputs[0],mr.inputs[1]);g.l(gs.outputs[0],mr.inputs[2])
lp=g.n('LightPath');tr=g.n('BsdfTransparent');tr.inputs[0].default_value=(.95,.78,.36,1);mx=g.n('MixShader');g.l(lp.outputs['Is Shadow Ray'],mx.inputs[0]);g.l(mr.outputs[0],mx.inputs[1]);g.l(tr.outputs[0],mx.inputs[2]);g.l(mx.outputs[0],g.out.inputs[0])
tea=P(lathe('TEA',[(1-i/16,0) for i in range(16)]+[(.002,0)],g.m,n=NS),cup);tea.location.z=TZ;tea.scale=(R_,R_,1)

sys.path.insert(0,ROOT+'/cluster/props');import jasmine
f0=sec(DROP_T);flo=jasmine.make((FXY[0],FXY[1],TZ),-.9);flo.parent=cup;jasmine.pond(flo,tea);jasmine.drift(flo,f0,sec(13.0),to=(.0045,.0020),turn=1.5)

dm=mat('茶珠',(.95,.75,.35),.0,trans=1.,ior=1.33)
for i in range(7):
    a=rr.uniform(0,6.28);sp=rr.uniform(.05,.11);vz=rr.uniform(.34,.62);r=rr.uniform(.0005,.0012);o=lathe('SPL',[(r*math.sin(math.pi*k_/8)+1e-6,-r*math.cos(math.pi*k_/8)) for k_ in range(9)],dm,n=12);o.parent=cup;T_=2*vz/9.8
    for k_ in range(0,6):
        t=T_*k_/5;o.location=(FXY[0]+math.cos(a)*(sp*t+.003),FXY[1]+math.sin(a)*(sp*t+.003),TZ+vz*t-4.9*t*t);o.keyframe_insert('location',frame=f0+1+t*FPS)
    for f_,v in((1,True),(f0+1,False),(f0+2+int(T_*FPS),True)):o.hide_render=v;o.keyframe_insert('hide_render',frame=f_)

for i in range(6):
    g=material(f'热气{i}');uv=g.n('Attribute',attribute_name='uvw').outputs['Vector'];f=g.frame();mp=g.n('Mapping');mp.inputs['Scale'].default_value=(1.25,1.5,1);g.l(uv,mp.inputs[0])
    cb=g.n('CombineXYZ');g.put(cb.inputs[1],g.m2('MULTIPLY',f,-.050-.005*(i%4)));cb.inputs[2].default_value=i*3.7;ad=g.n('VectorMath',operation='ADD');g.l(mp.outputs[0],ad.inputs[0]);g.l(cb.outputs[0],ad.inputs[1])
    n=g.noise(2.1,3.5,ad.outputs[0],'4D',g.m2('MULTIPLY',f,.010),.5,2.4);sx=g.n('SeparateXYZ');g.l(uv,sx.inputs[0]);vv=sx.outputs[1]
    wis=g.m2('POWER',g.rng(g.m2('ABSOLUTE',g.m2('SUBTRACT',n,.5)),.0,.075,1,0),1.6)
    env=g.m2('MULTIPLY',g.m2('MULTIPLY',g.rng(vv,.01,.18),g.rng(vv,.22,.92,1,0)),g.m2('MULTIPLY',g.rng(g.m2('ABSOLUTE',sx.outputs[0]),.0,.85,1,0),g.rng(g.noise(.9,2,ad.outputs[0]),.42,.62)))
    on=g.val([(1,.8),(sec(7),.6),(sec(8),.16),(sec(10.6),.12),(sec(13.0),.10),(sec(14.0),1.1)]);rise=1.
    a=g.m2('MULTIPLY',g.m2('MULTIPLY',wis,env),g.m2('MULTIPLY',on,g.m2('MULTIPLY',rise,.060)))
    df=g.n('BsdfTranslucent');df.inputs[0].default_value=(1,1,1,1);tr=g.n('BsdfTransparent');mx=g.n('MixShader');g.put(mx.inputs[0],a);g.l(tr.outputs[0],mx.inputs[1]);g.l(df.outputs[0],mx.inputs[2]);g.l(mx.outputs[0],g.out.inputs[0])
    ns,nv=13,25;Vv=[];UVW=[];ph=rr.uniform(0,6);yo=-.028+i*.007
    for b_ in range(nv):
        v_=b_/(nv-1)
        for a_ in range(ns):
            u_=2*a_/(ns-1)-1;Vv.append((u_*(.030+.040*v_)+.012*v_*math.sin(ph+3*v_),yo*(1+.7*v_)+.010*math.sin(ph+4*u_+3*v_)+.028*v_,TZ+.0006+.100*v_));UVW.append((u_,v_,i*.37))
    o=npmesh(f'STEAM{i}',Vv,grid(ns,nv),g.m);o.parent=cup;o.visible_shadow=o.visible_glossy=o.visible_transmission=False;at=o.data.attributes.new('uvw','FLOAT_VECTOR','POINT');at.data.foreach_set('vector',np.array(UVW,np.float32).ravel())

WX,WY=.082,.060;wt=D.objects.new('WATCH',None);S.collection.objects.link(wt);P(wt);wt.location=(WX,WY,float(U(WX,WY))+.0012);wt.rotation_euler=(0,0,.50)
stl=mat('表壳',(.62,.63,.65),.20,1.,bump=.06,scale=700);dial=mat('表盘',(.86,.86,.82),.45);blk=mat('表黑',(.015,.015,.017),.35);redm=mat('秒针',(.65,.03,.02),.3);lea=mat('表带',(.045,.022,.012),.55,bump=.5,scale=700)
def ow(o): o.parent=wt;return o
ow(lathe('CASE',[(0,0),(.0165,0),(.0182,.0012),(.0190,.0030),(.0190,.0058),(.0182,.0072),(.0170,.0078),(.0164,.0077),(.0160,.0068),(.0159,.0060)],stl,n=96));ow(lathe('DIAL',[(0,.0058),(.0161,.0058)],dial,n=64))
gl=material('表蒙');tr=gl.n('BsdfTransparent');gs=gl.n('BsdfAnisotropic');gs.inputs['Roughness'].default_value=.02;fr_n=gl.n('Fresnel');fr_n.inputs[0].default_value=1.45;mx=gl.n('MixShader');gl.l(fr_n.outputs[0],mx.inputs[0]);gl.l(tr.outputs[0],mx.inputs[1]);gl.l(gs.outputs[0],mx.inputs[2]);gl.l(mx.outputs[0],gl.out.inputs[0])
ow(lathe('GLASS',[(.0163,.0077),(.012,.0082),(.006,.0084),(.0002,.00845)],gl.m,n=64)).visible_shadow=False
for i in range(60):
    a=i*math.pi/30;L5=i%5==0;r=.0148 if L5 else .0153;ow(box('TICK',(r*math.sin(a),r*math.cos(a),.0060),(.0007 if L5 else .00022,.0021 if L5 else .0010,.0002),blk,0,(0,0,-a)))
for h_ in range(1,13):
    a=h_*math.pi/6;c=D.curves.new('NUM','FONT');c.body=str(h_);c.font=T.font('NotoSansSC-Bold.otf');c.size=.0036;c.align_x='CENTER';c.align_y='CENTER';c.materials.append(blk);o=D.objects.new('NUM',c);S.collection.objects.link(o);ow(o);o.location=(.0116*math.sin(a),.0116*math.cos(a),.00595)
def hand(nm,l,w_,z,m_):
    return ow(mesh(nm,[(-w_,-l*.18,0),(w_,-l*.18,0),(w_*.75,l*.8,0),(0,l,0),(-w_*.75,l*.8,0)]+[(-w_,-l*.18,.0002),(w_,-l*.18,.0002),(w_*.75,l*.8,.0002),(0,l,.0002),(-w_*.75,l*.8,.0002)],[(4,3,2,1,0),(5,6,7,8,9)]+[(i,(i+1)%5,5+(i+1)%5,5+i) for i in range(5)],m_,loc=(0,0,z)))
hh_,mm_,ss_=hand('HH',.0078,.00062,.0062,blk),hand('HM',.0126,.00045,.0065,blk),hand('HS',.0135,.00014,.0069,redm);ow(lathe('CAPW',[(.0009,.0060),(.0009,.0073),(0,.0074)],stl,n=20))
def clk(f):
    t=min(1,max(0,((f-1)/FPS-.3)/4.6));t=t*t*(3-2*t);return 2*60+53+20*t
for f in range(1,S.frame_end+2):
    m_=clk(f);hh_.rotation_euler.z=-m_*math.pi/360;mm_.rotation_euler.z=-m_*math.pi/30;ss_.rotation_euler.z=-(m_-173)*2*math.pi*.35-(int((f-1)/30))*math.pi/30
    for o in(hh_,mm_,ss_):o.keyframe_insert('rotation_euler',index=2,frame=f)
for o in(hh_,mm_,ss_):
    for fc in fcurves(o):
        for k_ in fc.keyframe_points:k_.interpolation='LINEAR'
ow(lathe('CROWN',[(0,0),(.0021,0),(.0021,.0028),(0,.003)],stl,(.019,0,.0036),24)).rotation_euler=(0,math.pi/2,0)
for sgn in(1,-1):
    V=[];Fq=[];n_=22
    for j in range(n_):
        t=j/(n_-1);y=sgn*(.0165+.066*t);z=.0034+.0035*math.sin(t*2.6)-.0028*t;w_=.0088-.0016*t
        V+=[(-w_,y,z),(w_,y,z),(w_,y,z+.0021),(-w_,y,z+.0021)]
        if j:b=4*j;Fq+=[(b-4+i,b-4+(i+1)%4,b+(i+1)%4,b+i) for i in range(4)]
    Fq+=[(0,1,2,3),(4*n_-1,4*n_-2,4*n_-3,4*n_-4)];ow(mesh('STRAP',V,Fq,lea,smooth=False,bevel=.0006))
    for x in(-.0092,.0092):ow(box('LUG',(x,sgn*.0178,.0034),(.0026,.0075,.0040),stl,.0008))

for o in D.collections['市场圆钟'].objects:
    if '时针' in o.name or '分针' in o.name:
        for f in range(1,S.frame_end+2,2):m_=clk(f);o.rotation_euler.y=m_*math.pi/360 if '时针' in o.name else (m_%60)*math.pi/30+(2*math.pi if m_>=180 else 0);o.keyframe_insert('rotation_euler',index=1,frame=f)

PIT_=math.radians(45);dc,ds=math.cos(PIT_),math.sin(PIT_);RL=2.0
bas=D.objects.new('BASEMENT',None);S.collection.objects.link(bas);cw=Vector((CX,CY,CZ+TZ))
bas.matrix_world=MW@Matrix(((1,0,0,cw.x),(0,dc,ds,cw.y+dc*RL),(0,ds,-dc,cw.z+ds*RL),(0,0,0,1)))
rm=D.objects.new('BROOM',None);S.collection.objects.link(rm);rm.parent=bas;rm.rotation_euler=(math.radians(60),0,0);rm.location=(0,0,.115)
BO=[]
def B(o,par=None): o.parent=par or rm;o.visible_camera=False;o.visible_diffuse=False;o.visible_transmission=False;BO.append(o);return o
wall=mat('地下室墙',(.10,.115,.095),.9,bump=.6,scale=14);tbl=mat('花梨桌',(.17,.125,.090),.50,coat=.05,bump=.15,scale=9)
B(box('BWALL',(0,1.70,.25),(2.4,.04,1.6),wall,0));B(box('BWL',(-1.2,.4,.2),(.04,2.6,1.6),wall,0));B(box('BWR',(1.2,.4,.2),(.04,2.6,1.6),wall,0));B(box('BCEIL',(0,.1,.86),(1.8,1.3,.04),wall,0));B(box('BTAB',(0,.50,-.165),(2.2,2.0,.05),tbl,.006))
gm1=material('桌枪');gm1.b.inputs['Base Color'].default_value=(.012,.012,.014,1);gm1.b.inputs['Roughness'].default_value=.55;gm1.b.inputs['Metallic'].default_value=.6
def gun(a,b,k_,loc,rz):
    c=D.curves.new('GUN','CURVE');c.dimensions='2D';c.fill_mode='BOTH';c.extrude=.010;c.bevel_depth=.0025;c.bevel_resolution=1
    for pl in(a,b):
        sp=c.splines.new('POLY');sp.points.add(len(pl)-1);sp.use_cyclic_u=True
        for q_,(x,y) in zip(sp.points,pl):q_.co=((x-.5)*k_,(y-.3)*k_,0,1)
    c.materials.append(gm1.m);o=D.objects.new('GUN',c);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(0,0,rz);return B(o)
G1=[(0,.60),(.03,.66),(.10,.67),(.12,.70),(.15,.67),(.95,.67),(.97,.71),(1.0,.67),(1.02,.66),(1.02,.50),(.99,.47),(.72,.46),(.70,.42),(.69,.30),(.64,.25),(.47,.25),(.42,.27),(.38,.10),(.36,-.06),(.08,-.06),(.09,.05),(.14,.30),(.13,.42),(.05,.47),(.0,.50)]
G1h=[(.45,.42),(.62,.42),(.63,.33),(.60,.30),(.47,.30),(.46,.34)]
G2=[(0,.58),(.04,.65),(.92,.65),(.95,.60),(.95,.47),(.90,.44),(.69,.44),(.68,.28),(.62,.23),(.45,.23),(.41,.26),(.36,.06),(.35,-.02),(.07,-.02),(.08,.06),(.14,.30),(.12,.42),(.02,.47)]
G2h=[(.44,.40),(.60,.40),(.61,.31),(.58,.28),(.46,.28),(.45,.32)]
gun(G1,G1h,.262,(-.098,-.070,-.1265),.10)
g=material('假钞');co=g.n('TexCoord').outputs['Object'];sx=g.n('SeparateXYZ');g.l(co,sx.inputs[0]);ly=g.rng(g.m2('SINE',g.m2('MULTIPLY',sx.outputs[2],5200)),-.4,.8);nz_=g.noise(130,3,co)
gn=g.n('NewGeometry');sn=g.n('SeparateXYZ');g.l(gn.outputs['Normal'],sn.inputs[0]);brd=g.m2('MAXIMUM',g.rng(g.m2('ABSOLUTE',sx.outputs[0]),.062,.064),g.rng(g.m2('ABSOLUTE',sx.outputs[1]),.022,.024))
g.put(g.b.inputs['Base Color'],g.mix(brd,g.mix(g.rng(nz_,.4,.6),(.30,.34,.26),(.38,.41,.33)),g.mix(ly,(.085,.135,.085),(.33,.38,.28))));g.b.inputs['Roughness'].default_value=.7
band=mat('纸条',(.86,.85,.80),.6)
c0=box('_c',(0,0,0),(.156,.066,.0125),g.m,.0015);b0=box('_b',(0,0,0),(.030,.0672,.0133),band,.0010);cm,bm=c0.data,b0.data;D.objects.remove(c0);D.objects.remove(b0)
def bundle(x,y,z,rz):
    for me in(cm,bm):o=D.objects.new('CASH',me);S.collection.objects.link(o);o.location=(x,y,z);o.rotation_euler=(0,0,rz);B(o)
bundle(.120,-.060,-.1335,.06);bundle(.128,.012,-.1335,-.05);bundle(.122,-.022,-.1200,.20)
sw=D.objects.new('SWING',None);S.collection.objects.link(sw);sw.parent=rm;sw.location=(-.24,.12,1.19)
bl_=mat('灯泡',(1.,.74,.36),.2,emit=16.);wr=mat('电线',(.01,.01,.01),.5)
B(lathe('BULB',[(1e-5,-.036),(.012,-.033),(.021,-.022),(.024,-.008),(.021,.008),(.013,.022),(.010,.034)],bl_,(0,0,-.800),32),sw);B(lathe('SOCK',[(.0125,.030),(.0135,.032),(.0135,.062),(.004,.070),(.0022,.074),(.0022,.800)],wr,(0,0,-.800),20),sw)
bp_=light('BULBL','POINT',(0,0,0),30,(1.,.78,.54),.02);bp_.parent=sw;bp_.location=(0,-.03,-.815);bp_.visible_glossy=False
for f in range(sec(6),sec(11.2),3):
    s_=f/FPS;sw.rotation_euler=(.05*math.sin(s_*3.3),.15*math.sin(s_*3.3+.6),0);sw.keyframe_insert('rotation_euler',frame=f)
OFF=sec(DROP_T+.72)
for o in BO+[bp_]:
    for f,v in((1,True),(sec(6.4),False),(OFF,True)):o.hide_render=v;o.keyframe_insert('hide_render',frame=f)

wl=lambda p:tuple(MW@Vector(p))
LP_=Vector((-.150,.385,.125));LA=Vector((.03,.0,-.02))
rake=light('RAKE','AREA',wl(LP_+(LA-LP_).normalized()*.012),2.4,(1.,.60,.28),.055,wl(LA));rake.data.shape='DISK'
shade=mat('灯罩',(.02,.045,.03),.35,.6);shin=mat('灯罩里',(.75,.62,.42),.4);bulb=mat('台灯泡',(1.,.62,.26),.3,emit=7.)
lm=D.objects.new('LAMP',None);S.collection.objects.link(lm);P(lm);lm.location=LP_;lm.rotation_mode='QUATERNION';lm.rotation_quaternion=(LA-LP_).to_track_quat('Z','Y')
for o in(lathe('SHADE',[(.052,.022),(.0535,.022),(.050,.010),(.036,-.020),(.020,-.038),(.016,-.060),(0,-.062)],shade),lathe('SHADEIN',[(.0515,.0215),(.048,.010),(.034,-.018),(.0,-.030)],shin),lathe('LBULB',[(1e-5,.006),(.012,.003),(.018,-.008),(.012,-.022),(0,-.028)],bulb)):o.parent=lm;o.visible_shadow=o.visible_camera=False
cu=D.curves.new('NECK','CURVE');cu.dimensions='3D';cu.bevel_depth=.0045;sp=cu.splines.new('BEZIER');sp.bezier_points.add(2)
for b_,p_ in zip(sp.bezier_points,(LP_-(LA-LP_).normalized()*.058,LP_+Vector((-.09,.10,.06)),Vector((-.24,.20,-.03)))):b_.co=p_;b_.handle_left_type=b_.handle_right_type='AUTO'
cu.materials.append(shade);o=D.objects.new('NECK',cu);S.collection.objects.link(o);P(o);o.visible_camera=False
for o in S.objects:
    if o.name in('SHADE','SHADEIN','NECK'):
        for f,v in((1,False),(sec(6.4),True)):o.hide_render=v;o.keyframe_insert('hide_render',frame=f)
warm=light('WARM','AREA',wl((CX-.11,CY+.27,.31)),.42,(1.,.74,.48),.055,wl((CX,CY,CZ+TZ)));warm.visible_glossy=False
fill=light('BACK','AREA',wl((.42,-.42,.42)),.12,(.80,.91,1.),.30,wl((.08,-.04,.02)));fill.visible_glossy=False

cold=light('COLD','AREA',(-3.3,4.0,3.2),330,(.70,.93,1.),1.1,(-1.5,6.4,1.0));cold.visible_glossy=True
h19_w=D.worlds['夜']
for n_ in h19_w.node_tree.nodes:
    if n_.type=='MIX':n_.inputs[6].default_value=(.020,.026,.030,1);n_.inputs[7].default_value=(.004,.005,.007,1)

def tube(name,pts,r,mt,cyc=False,loc=(0,0,0)):
    c=D.curves.new(name,'CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=3;c.resolution_u=8;sp=c.splines.new('BEZIER');sp.bezier_points.add(len(pts)-1);sp.use_cyclic_u=cyc
    for b_,p_ in zip(sp.bezier_points,pts):b_.co=p_;b_.handle_left_type=b_.handle_right_type='AUTO'
    c.materials.append(mt);o=D.objects.new(name,c);S.collection.objects.link(o);o.location=loc;return P(o)
tube('BAND',[((.030+.007*math.sin(3*a+.6))*math.cos(a),(.020+.006*math.cos(2*a))*math.sin(a),.0010+.0011*max(0,math.sin(5*a))) for a in [i*2*math.pi/18 for i in range(18)]],.00085,mat('橡皮筋',(.42,.20,.07),.55),True,(.165,.045,LT))
tube('CLIPW',[(0,0,0),(.0,.021,0),(.0035,.0245,0),(.007,.021,0),(.007,-.002,.0003),(.0040,-.005,.0006),(.0012,-.002,.0008),(.0012,.017,.0008),(.0035,.0195,.0008),(.0056,.017,.0008),(.0056,.003,.0008)],.00045,wire,False,(.148,-.118,LT+.0005)).rotation_euler=(0,0,.9)
sc_=material('鱼鳞片');sc_.b.inputs['Base Color'].default_value=(.62,.66,.66,1);sc_.b.inputs['Roughness'].default_value=.18;sc_.b.inputs['Metallic'].default_value=.35;sc_.b.inputs['Alpha'].default_value=.55;sc_.b.inputs['Coat Weight'].default_value=.6
for i in range(34):
    x,y=rr.uniform(.115,.27),rr.uniform(-.19,.16);r_=rr.uniform(.0014,.0032)
    if math.hypot(x-CX,y-CY)<.028:continue
    o=P(lathe('SCALE',[(r_,.0004),(r_*.6,.00012),(1e-5,0)],sc_.m,(x,y,LT+.0002),12));o.scale=(1,rr.uniform(.75,1.05),1);o.rotation_euler=(rr.uniform(-.12,.12),rr.uniform(-.12,.12),rr.uniform(0,6))

cm_=mat('面包屑',(.50,.29,.11),.85,bump=.6,scale=900);cm2=mat('面包屑白',(.72,.60,.42),.9,bump=.6,scale=900)
for i in range(30):
    c_=[(-.052,.071),(-.052,.071),(.121,-.108)][i%3];x,y=c_[0]+rr.gauss(0,.0045)*(1+2.2*(i%7==0)),c_[1]+rr.gauss(0,.0032)*(1+2.2*(i%7==0))
    if -.05<y<-.004 and x<.07:continue
    r_=.00014+.00125*rr.random()**3.6;bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=2,radius=r_);sd_=rr.uniform(0,99)
    for v in bm.verts:v.co*=1+.75*noise.noise(v.co*(1.4/r_)+Vector((sd_,0,0)));v.co.z*=.7
    me=D.meshes.new('CRUMB');bm.to_mesh(me);bm.free();me.materials.append(cm_ if i%3 else cm2);o=D.objects.new('CRUMB',me);S.collection.objects.link(o);P(o)
    z=float(U(x,y)) if abs(x)<W/2 and abs(y)<H/2 else CZ;o.location=(x,y,z+r_*.45);o.rotation_euler=(rr.uniform(0,6),0,rr.uniform(0,6))

g=material('窗光');co=g.n('TexCoord').outputs['Generated'];sx=g.n('SeparateXYZ');g.l(co,sx.inputs[0])
a=g.m2('MULTIPLY',g.rng(g.m2('ABSOLUTE',g.m2('SUBTRACT',sx.outputs[0],.5)),.08,.5,1,0),g.rng(g.m2('ABSOLUTE',g.m2('SUBTRACT',sx.outputs[1],.5)),.12,.5,1,0))
em=g.n('Emission');em.inputs[0].default_value=(1.,.93,.82,1);g.put(em.inputs[1],g.m2('MULTIPLY',a,2.2));tr=g.n('BsdfTransparent');mx=g.n('MixShader');g.put(mx.inputs[0],a);g.l(tr.outputs[0],mx.inputs[1]);g.l(em.outputs[0],mx.inputs[2]);g.l(mx.outputs[0],g.out.inputs[0])
o=P(npmesh('WINREF',[(-.17,-.85,0),(.17,-.85,0),(-.17,.85,0),(.17,.85,0)],[(0,1,3,2)],g.m));o.location=(CX+.95,CY+2.35,CZ+1.55);o.rotation_mode='QUATERNION';o.rotation_quaternion=(Vector((CX,CY,CZ))-o.location).to_track_quat('Z','Y')
o.visible_camera=o.visible_diffuse=o.visible_shadow=o.visible_transmission=False
for f,v in((1,True),(OFF,False)):o.hide_render=v;o.keyframe_insert('hide_render',frame=f)

def cam(K):
    """render script"""
    c=D.cameras.new('CAM');o=D.objects.new('CAM',c);S.collection.objects.link(o);S.camera=o;c.sensor_width=36;c.clip_start,c.clip_end=.002,200;c.dof.use_dof=True;c.dof.aperture_blades=7;o.rotation_mode='QUATERNION'
    col=lambda i:[(1+k_[0]*FPS,Vector(k_[i]) if isinstance(k_[i],tuple) else float(k_[i])) for k_ in K]
    PP,LL,ZZ,AA,RR=col(1),col(2),col(3),col(5),col(6);FF=[(1+k_[0]*FPS,Vector(k_[4] or k_[2])) for k_ in K];cr=h19._cr;q0=None
    def foc(f,dist):
        i=max([k_ for k_ in range(len(FF)) if FF[k_][0]<=f] or [0]);j=min(i+1,len(FF)-1);a,b=1/dist(FF[i][1]),1/dist(FF[j][1]);t=0 if i==j else min(1,max(0,(f-FF[i][0])/(FF[j][0]-FF[i][0])));t=t*t*(3-2*t);return 1/(a+(b-a)*t)
    for f in range(0,S.frame_end+2):
        s=f/FPS;nz=lambda k_,r:noise.noise(Vector((s*r,k_*7.3+7,.5)))+.5*noise.noise(Vector((s*r*2.7,k_*3.1+7,2.5)))
        p=cr(PP,f);l=cr(LL,f);dist=(l-p).length;am=min(dist,.3)*.012;p=p+Vector([nz(k_,.8)*am for k_ in range(3)]);p.z=max(p.z,.009)
        d=l-p;q=d.to_track_quat('-Z','Y')@Euler((nz(4,.9)*.005,nz(5,.9)*.005,nz(6,.6)*.006+cr(RR,f))).to_quaternion();q=MW.to_quaternion()@q
        if q0 and q0.dot(q)<0:q.negate()
        q0=q;o.location=MW@p;o.rotation_quaternion=q;c.lens=cr(ZZ,f);fw=q@Vector((0,0,-1));c.dof.focus_distance=foc(f,lambda v:max(.03,(MW@v-o.location).dot(fw)));c.dof.aperture_fstop=cr(AA,f)
        o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f)
        for k_ in('lens','dof.focus_distance','dof.aperture_fstop'):c.keyframe_insert(k_,frame=f)
    for d in(o,c):
        for fc in fcurves(d):
            for k_ in fc.keyframe_points:k_.interpolation='LINEAR'
    return o
FAR=(CX,CY+dc*RL,CZ+TZ-ds*RL)
TS=(CX,CY,CZ+TZ)
def tele(t,off,lk,mm,fo,fs,ro,base):
    k_=mm/base;return (t,tuple(lk[i]+off[i]*k_ for i in range(3)),lk,mm,fo,fs,ro)
C=cam([tele(0.0,(-.046,-.040,.0200),(-.050,.072,0),90,None,16,-.06,32),
     tele(1.2,(-.050,-.040,.0135),(-.022,.076,0),90,None,17,-.08,31),
     tele(2.4,(-.040,-.040,.0170),(.018,.060,0),90,None,16,-.03,31),
     tele(3.3,(-.026,-.044,.0320),(.068,.054,.002),85,(.070,.054,.004),14,.02,34),
     tele(4.3,(-.006,-.046,.0400),(-.030,.012,0),90,None,18,.0,35),
     tele(4.95,(.000,-.050,.0440),(-.050,-.0085,0),95,(-.050,-.0110,0),16,.02,36),
     tele(5.55,(.000,-.050,.0440),(-.015,-.0085,0),95,(-.015,-.0110,0),18,.01,36),
     tele(6.40,(.000,-.050,.0440),(-.009,-.0085,0),95,(-.010,-.0110,0),18,.0,36),
     tele(6.95,(-.010,-.068,.0560),(.128,-.040,.004),92,(.128,-.045,.015),18,-.04,42),
     tele(7.7,(.000,-.098,.0980),TS,100,TS,24,.0,60),
     tele(8.4,(.001,-.096,.0960),TS,100,FAR,36,.01,62),
     tele(10.35,(-.001,-.094,.0940),TS,100,FAR,36,-.01,64),
     tele(10.75,(-.001,-.094,.0930),TS,100,TS,28,.0,64),
     tele(11.9,(-.014,-.088,.066),(CX+.001,CY+.004,CZ+TZ),98,(CX,CY+.001,CZ+TZ+.001),20,.02,74),
     tele(12.9,(-.022,-.088,.056),(CX+.001,CY+.003,CZ+TZ+.001),98,(CX,CY+.003,CZ+TZ+.002),20,.03,76),
     (14.2,(.116,-.264,.068),(.118,-.045,.053),58,(CX-.012,CY-.030,.034),17,.0),
     (15.0,(.112,-.300,.062),(.106,-.045,.055),52,(CX-.015,CY-.033,.034),16,.0)])
look.lowkey(key=['RAKE','WARM','BACK','COLD','BULBL'],fill=.035)
e_=bp_.data.energy
for f_,v in((OFF-12,e_),(OFF,0.)):bp_.data.energy=v;bp_.data.keyframe_insert('energy',frame=f_)
w_=warm.data.energy
for f_,k_ in((OFF-8,1.),(sec(12.1),2.1),(sec(13.9),2.1),(sec(15),1.2)):warm.data.energy=w_*k_;warm.data.keyframe_insert('energy',frame=f_)
look.wear(1.0,skip=('茉莉','白纸','圆珠笔','墨','DENT','压','茶','花','瓷','纤维','假钞','灯','热气','泡沫箱','水珠','面包','鳞','橡皮','表','纸条'))
look.haze(.012,box=((-9,-5,.02),(1.1,9.0,3.6)))
T.narr('地下室里的钱和枪，他一个字都没提。',sec(6.9),sec(10.45))
T.speak('他','有位先生，请我喝了一杯茉莉花茶。',start=sec(11.4),dur=93,end=sec(14.5),light=False)
S.frame_set(1)
T.finish(S.camera)
