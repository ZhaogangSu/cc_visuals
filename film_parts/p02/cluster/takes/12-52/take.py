
import sys,os,math,random,json
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,os.path.join(HERE,'..','..','lib'));sys.path.insert(0,HERE)
import bpy,p02
import numpy as np
SETS=os.path.join(HERE,'..','..','sets')
from mathutils import Vector,Matrix,Quaternion
from p02 import sm,fbm,key,FPS
def path(ks,t): return p02.path([(a,tuple(b)+((0,) if len(b)==1 else ())) for a,b in ks],t)
D=bpy.data;C=bpy.context

TM=p02.times('12-52');N=TM['frames'];END=N/FPS;LN=TM['lines'];EV=TM['events']
S=p02.setup(N)
def link(o,p=None):
    S.collection.objects.link(o)
    if p: o.parent=p
    return o

def mat(name,base=(.8,.8,.8),rough=.4,metal=0,emit=0,ec=None,coat=0):
    m=D.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*base,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    b.inputs['Coat Weight'].default_value=coat
    b.inputs['Emission Color'].default_value=(*(ec or base),1);b.inputs['Emission Strength'].default_value=emit;return m
import text3d as T
ZF=T.font('NotoSansSC-Regular.otf');ZB=T.font('NotoSansSC-Bold.otf')

C1=Vector((-.27,9.93,.7355));C2=Vector((.55,9.94,.7355))
AVOID=[(C1.x,C1.y,.085),(C2.x,C2.y,.075),(.63,9.88,.115),(.70,9.84,.075),(.73,10.10,.17),(.15,10.15,.105),(-.09,10.30,.105),(.80,9.86,.07),(.95,9.80,.09),(1.08,9.82,.10)]
TW=p02.dress(avoid=AVOID,money=True)
for m_ in D.materials:
    if m_.name.startswith('皮筋_旧'):
        b_=m_.node_tree.nodes['Principled BSDF'];b_.inputs['Base Color'].default_value=(.20,.11,.035,1);b_.inputs['Subsurface Weight'].default_value=0.
for o in[D.objects['茶盘'],*D.objects['茶盘'].children]:
    if o.type!='MESH':continue
    for sl in o.material_slots:
        m_=sl.material
        if not m_ or not m_.name.startswith('茶具_竹') or m_.get('压深'):continue
        nt=m_.node_tree;b_=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');i_=b_.inputs['Base Color'];src=i_.links[0].from_socket;mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.inputs[0].default_value=1.;nt.links.new(src,mx.inputs[6]);mx.inputs[7].default_value=(.20,.115,.080,1);nt.links.new(mx.outputs[2],i_);m_['压深']=1
from props import redmi as RM
def phone(old,tag):
    o=D.objects[old];C.view_layer.update();e=RM.build((o.matrix_world.translation.x,o.matrix_world.translation.y,.7352),o.matrix_world.to_euler().z,kind='weng',state='off',lens=60);RM._kid(e,'身').scale.z*=.88
    C.view_layer.update()
    for n in(old,old+'_屏'): D.objects[n].hide_render=D.objects[n].hide_viewport=True
    e.name=tag+'手机';RM._kid(e,'机身').name=tag+'机身';C.view_layer.update();q=RM._kid(e,'屏');M_=q.matrix_world.copy();c,_=RM.point(e,.5,.5);M_.translation=c;return e,M_@Matrix.Translation((0,0,.00003))
EW_,LM_=phone('翁老板的手机','翁')
from props import tongphone as TP
ET_=TP.place(D.objects['佟瑶的手机'],lens=50,width=1920,lint=False);TP.show(ET_,[(1,'off')],end=N)
ET_.name='佟瑶手机';RM._kid(ET_,'机身').name='佟瑶机身';C.view_layer.update();P0=RM._kid(ET_,'屏').matrix_world.copy();P0.translation=TP.point(ET_,.5,.5)[0];P0=P0@Matrix.Translation((0,0,.00003))
K=40.;W=.0682;SH=.07575;h=.0185;NR=27
yc=-.010
FAR=Vector((60,0,0))
C0=Matrix.Translation(FAR)@Matrix.Scale(K,4)
R=random.Random(1212)
def fill():
    out=[(24,58),(23,57),(22,59),(21,58)]
    ab=[24*60+58,23*60+57,22*60+59,21*60+58];last=-1*60+2
    m=ab[-1];k=NR-len(ab);tgt=-58;st=(m-tgt)/k
    for j in range(1,k+1): ab.append(tgt if j==k else round(m-st*j+R.uniform(-1.4,1.4)))
    return ab
AB=fill();assert len(AB)==NR and all(56<=a-b<=63 for a,b in zip(AB,AB[1:])),[a-b for a,b in zip(AB,AB[1:])]
AB=AB[::-1]
def lab(a): d=30+a//1440;m=a%1440;return '%02d:%02d'%(m//60,m%60),{29:'12月29日 星期二',30:'12月30日 星期三',31:'12月31日 星期四'}[d]
RC=.0072
def uimat(name,col,st,clip,dirt=False):
    m=D.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();n=nt.nodes.new;L=nt.links.new
    def M(op,a,b=None):
        q=n('ShaderNodeMath');q.operation=op
        for i,v in enumerate((a,b)):
            if v is None: continue
            if hasattr(v,'links'):L(v,q.inputs[i])
            else:q.inputs[i].default_value=v
        return q.outputs[0]
    def mul(a,b):
        x=n('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=1
        for i,v in((6,a),(7,b)):
            if hasattr(v,'links'):L(v,x.inputs[i])
            else:x.inputs[i].default_value=v
        return x.outputs[2]
    def rng(x,*k):
        q=n('ShaderNodeMapRange');q.interpolation_type='SMOOTHSTEP';L(x,q.inputs[0])
        for i,v in enumerate(k):q.inputs[i+1].default_value=v
        return q.outputs[0]
    oi=n('ShaderNodeObjectInfo');c=mul((*col,1),oi.outputs['Color']);e=n('ShaderNodeEmission');e.inputs[1].default_value=st;out=n('ShaderNodeOutputMaterial')
    lc=n('ShaderNodeTexCoord');ls=n('ShaderNodeSeparateXYZ');L(lc.outputs['Object'],ls.inputs[0]);cd_=n('ShaderNodeCameraData');k_=1 if clip else K
    near=rng(cd_.outputs['View Distance'],.018*k_,.048*k_,1.,0.)
    PX=.00020;fx=M('FRACT',M('ADD',M('DIVIDE',ls.outputs[0],PX),1000.));fy=M('FRACT',M('ADD',M('DIVIDE',ls.outputs[1],PX),1000.))
    cb=n('ShaderNodeCombineColor')
    for i in range(3): L(M('MULTIPLY',M('LESS_THAN',M('ABSOLUTE',M('SUBTRACT',fx,(i+.5)/3)),.135),3.3),cb.inputs[i])
    gy=M('LESS_THAN',M('ABSOLUTE',M('SUBTRACT',fy,.5)),.43);sx=n('ShaderNodeVectorMath');sx.operation='SCALE';L(cb.outputs[0],sx.inputs[0]);L(gy,sx.inputs['Scale'])
    pm=n('ShaderNodeMix');pm.data_type='RGBA';L(M('MULTIPLY',near,.13),pm.inputs[0]);pm.inputs[6].default_value=(1,1,1,1);L(sx.outputs[0],pm.inputs[7]);c=mul(c,pm.outputs[2])
    if dirt:
        ad=n('ShaderNodeVectorMath');ad.operation='ADD';tx=n('ShaderNodeAttribute');tx.attribute_type='OBJECT';tx.attribute_name='uv_shift';L(tx.outputs['Vector'],ad.inputs[0]);L(lc.outputs['Object'],ad.inputs[1])
        def noi(sc,d):
            q=n('ShaderNodeTexNoise');q.inputs['Scale'].default_value=sc;q.inputs['Detail'].default_value=d;L(ad.outputs[0],q.inputs[0]);return q.outputs[0]
        sp=rng(noi(1500,2),.70,.76,1.,.42);wv=n('ShaderNodeTexWave');wv.wave_type='RINGS';wv.inputs['Scale'].default_value=620;wv.inputs['Distortion'].default_value=5;wv.inputs['Detail'].default_value=1;wv.inputs['Detail Scale'].default_value=.6;L(ad.outputs[0],wv.inputs[0])
        f=M('MULTIPLY',sp,M('SUBTRACT',1.,M('MULTIPLY',wv.outputs['Fac'],rng(noi(75,2),.50,.66,0.,.17))));g_=n('ShaderNodeCombineColor')
        for i in range(3):L(f,g_.inputs[i])
        c=mul(c,g_.outputs[0])
    L(c,e.inputs[0]);sh=e.outputs[0]
    if clip:
        g=n('ShaderNodeBsdfGlossy');g.inputs['Roughness'].default_value=.05;ms=n('ShaderNodeMixShader');ms.inputs[0].default_value=.045;ms.name='反光';L(sh,ms.inputs[1]);L(g.outputs[0],ms.inputs[2])
        tc=n('ShaderNodeTexCoord');tc.object=LR if clip==3 else UR;sp=n('ShaderNodeSeparateXYZ');L(tc.outputs['Object'],sp.inputs[0])
        qx=M('MAXIMUM',M('SUBTRACT',M('ABSOLUTE',sp.outputs[0]),W/2-RC-.0004),0.);qy=M('MAXIMUM',M('SUBTRACT',M('ABSOLUTE',sp.outputs[1]),SH-RC-.0004),0.)
        f=M('LESS_THAN',M('SQRT',M('ADD',M('MULTIPLY',qx,qx),M('MULTIPLY',qy,qy))),RC)
        if clip==1: f=M('MULTIPLY',f,M('LESS_THAN',sp.outputs[1],TOP))
        t=n('ShaderNodeBsdfTransparent');mm=n('ShaderNodeMixShader');L(f,mm.inputs[0]);L(t.outputs[0],mm.inputs[1]);L(ms.outputs[0],mm.inputs[2]);sh=mm.outputs[0]
    L(sh,out.inputs[0]);return m
TOP=yc+h/2+h
TOP=.0518
UR=link(D.objects.new('屏根',None));UR.matrix_world=P0
LR=link(D.objects.new('锁屏根',None));LR.matrix_world=LM_
CR=link(D.objects.new('廊根',None));CR.matrix_world=C0
PAN=(.026,.030,.038);INK=(.86,.90,.95);RED=(1.,.035,.028);GR=(.30,.34,.40)
def uiset(clip):
    s='屏' if clip else '廊';return {'板':uimat(s+'_板',PAN,.80,clip,True),'墨':uimat(s+'_墨',INK,1.,clip),'红':uimat(s+'_红',RED,1.15,clip),'灰':uimat(s+'_灰',GR,1.,clip),'绿':uimat(s+'_绿',(.08,.85,.30),1.,clip)}
UM={1:uiset(1),0:uiset(0)}
def slab(w,hh,d,name):
    me=D.meshes.new(name);x,y=w/2,hh/2;b=.0004
    v=[(-x+b,-y+b,0),(x-b,-y+b,0),(x-b,y-b,0),(-x+b,y-b,0),(-x+b,-y+b,-d),(x-b,-y+b,-d),(x-b,y-b,-d),(-x+b,y-b,-d)]
    me.from_pydata(v,[],[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]);return me
SL=slab(W,h,.0005,'行板')
_t={}
def txt(s,size,m,bold=0,right=False):
    k=(s,size,m,bold,right)
    if k not in _t:
        c=D.curves.new('界面字','FONT');c.body=s;c.font=ZB if bold else ZF;c.size=size;c.fill_mode='FRONT';c.align_x='RIGHT' if right else 'LEFT';_t[k]=c
    return _t[k]
def mkrow(i,clip,parent):
    E=link(D.objects.new('行%02d_%s'%(i,'屏' if clip else '廊'),None),parent);U=UM[clip];obs=[]
    def add(data,x,y,z,m):
        o=link(D.objects.new('行件',data),E);o.location=(x,y,z)
        if not o.material_slots: data.materials.append(U[m])
        o.material_slots[0].link='OBJECT';o.material_slots[0].material=U[m];obs.append(o);return o
    q=add(SL,0,0,0,'板');q['uv_shift']=((i*.618)%1*.9,(i*.377)%1*.9,0.)
    if i==NR and not clip:
        add(txt('表哥',.0082,'墨',.012),-.0298,.0008,.00004,'墨');add(txt('呼叫中',.0056,'绿',.008),-.0295,-.0066,.00004,'绿')
        for j in range(3): add(txt('.'+' '*j,.0066,'绿',.01),-.0122+j*.0020,-.0066,.00004,'绿')
    if i<NR:
        z=.00004;add(txt('表哥',.0070,'墨',.006),-.0298,.0010,z,'墨');add(txt('未接通',.0045,'红',.004),-.0296,-.0062,z,'红')
        add(txt(lab(AB[i])[0],.0062,'墨',0,True),.0300,-.0022,z,'墨')
    return E,obs

T_bump=EV['Richie放下茶杯_茶荡出来']
K1,B1,B2,G2=LN
T_ph1=B2['end']-.7;T_off=B2['end']+.15
T_on=G2['start']+.05
T_sw=EV['扎进屏幕']+.40;T_dive=T_on+.10;T_top=T_on+1.35

prow=[mkrow(i,1,UR) for i in range(NR)]
VT=(TOP-h/2-(yc-h/2))/h;V0=NR-1-VT
def S5(u): u=max(0.,min(1.,u));return u*u*u*(u*(u*6-15)+10)
def scr(t):
    return (V0-.75)*(1-S5((t-T_on-.55)/.95))+.75*(1-S5((t-T_on-.95)/1.75))
y0=yc-h/2
f1=int(T_sw*FPS)+2
for f in range(max(1,int((T_on-.3)*FPS)),f1+1):
    t=(f-1)/FPS;s=scr(t)
    for i,(E,ob) in enumerate(prow): E.location=(0,y0+i*h-s*h,.0002);E.keyframe_insert('location',frame=f)
on=[(0,0.),(T_on,0.),(T_on+.07,.55),(T_on+.13,.4),(T_on+.3,1.)]
def fcs(idb):
    a=idb.animation_data and idb.animation_data.action
    return [fc for l in a.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves] if a else []
def lum(o,ks):
    for t,v in ks:o.color=(v,v,v,1);o.keyframe_insert('color',frame=1+t*FPS)
bg=link(D.objects.new('屏底',slab(W,2*SH,.0002,'屏底')),UR);bg.location=(0,0,.0001);HMC=(.016,.018,.023);hm=uimat('屏_标题',HMC,.8,2);bg.data.materials.append(hm);lum(bg,on)
hd=[link(D.objects.new('标题',txt('最近通话',.0078,'墨',.02)),UR)]
hd[0].location=(-.0300,.0578,.0003)
for o in hd:o.data.materials.append(UM[0]['墨']);lum(o,on)
for E,ob in prow:
    for o in ob: lum(o,on)
nt=hm.node_tree;gl=next(n for n in nt.nodes if n.type=='BSDF_GLOSSY');tc=nt.nodes.new('ShaderNodeTexCoord');no=nt.nodes.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=55;no.inputs['Detail'].default_value=5;no.inputs['Distortion'].default_value=.8;nt.links.new(tc.outputs['Object'],no.inputs[0])
q=nt.nodes.new('ShaderNodeMapRange');q.interpolation_type='SMOOTHSTEP';nt.links.new(no.outputs[0],q.inputs[0])
for i,v in enumerate((.48,.68,.05,.32)):q.inputs[i+1].default_value=v
nt.links.new(q.outputs[0],gl.inputs['Roughness'])
cut=1+T_sw*FPS
cut=math.floor(cut)+.5;T_sw=(cut-1)/FPS
g=UM[1]
for m in [*g.values(),hm]:
    x=m.node_tree.nodes['反光'].inputs[0]
    for t,v in((0,0.),):x.default_value=v;x.keyframe_insert('default_value',frame=1+t*FPS)

T_fl=23.;T_st=26.35;Y_fl=.020;Y_st=.425
_a,_b=.01,3.
for _ in range(60):
    k_=(_a+_b)/2
    if .030*(math.exp(k_*(T_st-T_fl))-1)/k_<Y_st-Y_fl:_a=k_
    else:_b=k_
KV=(_a+_b)/2
ENT=[(T_dive-1,.55,20.,-.070),(T_top,.285,26.,-.004),(20.45,.190,31.,-.002),(21.05,.140,35.,-.003),(T_sw,.036,44.,0.)]
def cy(t):
    if t<T_fl:return path([(a,(y-z*math.tan(math.radians(f)),)) for a,z,f,y in ENT]+[(T_sw+.5,(-.0145,)),(T_sw+1.05,(.0020,)),(T_fl-.3,(.0112,)),(T_fl,(Y_fl,)),(T_fl+.3,(Y_fl+.0101,))],t)[0]
    if t<T_st:return Y_fl+.030*(math.exp(KV*(t-T_fl))-1)/KV
    u=t-T_st;return Y_st+.0042*math.exp(-u*11)*math.sin(u*34)
def cz(t):
    z=math.exp(path([(a,(math.log(z),)) for a,z,f,y in ENT]+[(T_sw+.5,(math.log(.0135),)),(T_sw+1.05,(math.log(.0062),)),(T_fl-.1,(math.log(.0042),)),(T_fl+1.5,(math.log(.0038),)),(T_st,(math.log(.0038),)),(T_st+3,(math.log(.0038),))],t)[0])
    return z+(.024-z)*sm(max(0.,min(1.,(t-T_st)/.55)))
def cph(t): p=path([(a,(f,)) for a,z,f,y in ENT]+[(T_sw+.5,(60,)),(T_sw+1.05,(73,)),(T_fl-.1,(79.5,)),(T_fl+1.5,(80.5,)),(T_st,(80.5,)),(T_st+3,(80.5,))],t)[0];return p+(63.0-p)*sm(max(0.,min(1.,(t-T_st)/.55)))
def cxr(t): return path([(T_dive-1,(0.,0.)),(T_top,(-.001,0.)),(20.45,(-.003,0.)),(21.05,(-.008,0.)),(T_sw,(-.0165,0.)),(T_sw+.5,(-.0165,1.)),(T_sw+1.2,(-.010,1.5)),(T_fl+2,(-.011,-2.2)),(T_st,(-.008,-1.2)),(T_st+.8,(0.,0.)),(END+1,(0.,0.))],t)
def on_lum(o,ks): lum(o,ks)
crow=[mkrow(i,0,CR) for i in range(NR+1)]
for i,(E,ob) in enumerate(crow):
    E.location=(0,y0+i*h,.0002)
    if i<NR:ks=[(T_sw-2,1.),(T_st,1.),(T_st+.55,.14 if i==NR-1 else .05)]
    else:
        ks=[(T_sw-1,.35),(T_st-.1,.45),(T_st+.06,1.),(T_st+.45,.85),(T_st+.60,.40),(27.05,.40),(27.21,1.),(END+.5,.9)]
        for j,o in enumerate(ob[-3:]):
            t=T_st-1.2*3;o.scale=(0,0,0);o.keyframe_insert('scale',frame=1)
            while t<END+1:
                for u,v_ in((0,0),(.24*(j+1),1),(1.10,0)):o.scale=(v_,)*3;o.keyframe_insert('scale',frame=1+(t+u)*FPS)
                t+=1.2
            for fc in fcs(o):
                for k in fc.keyframe_points:k.interpolation='CONSTANT'
    for o in ob:lum(o,ks)
def gm(name,V,F,m,p=None,smooth=True):
    me=D.meshes.new(name);me.from_pydata([tuple(v) for v in V],[],F);me.materials.append(m)
    if smooth:me.shade_smooth()
    return link(D.objects.new(name,me),p)
def rect(name,x0,y_0,x1,y1,z,m,p): return gm(name,[(x0,y_0,z),(x1,y_0,z),(x1,y1,z),(x0,y1,z)],[(0,1,2,3)],m,p)
YE=3.2;rect('廊_屏底',-W/2,-SH,W/2,YE,.0001,uimat('廊_标题',HMC,.8,0),CR)
bk=mat('廊_黑边',(.004,.004,.005),.25);rect('廊_黑边',-.0374,-.2,.0374,YE,0.,bk,CR)

def glassmat():
    m=D.materials.new('廊_玻璃');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();n=nt.nodes.new;L=nt.links.new
    def M(op,a,b=None):
        q=n('ShaderNodeMath');q.operation=op
        for i,v in enumerate((a,b)):
            if v is None:continue
            if hasattr(v,'links'):L(v,q.inputs[i])
            else:q.inputs[i].default_value=v
        return q.outputs[0]
    def rng(x,*k):
        q=n('ShaderNodeMapRange');q.interpolation_type='SMOOTHSTEP';L(x,q.inputs[0])
        for i,v in enumerate(k):q.inputs[i+1].default_value=v
        return q.outputs[0]
    tc=n('ShaderNodeTexCoord')
    def noi(sc,d):
        q=n('ShaderNodeTexNoise');q.inputs['Scale'].default_value=sc;q.inputs['Detail'].default_value=d;L(tc.outputs['Object'],q.inputs[0]);return q.outputs[0]
    vo=n('ShaderNodeTexVoronoi');vo.voronoi_dimensions='2D';vo.inputs['Scale'].default_value=36;L(tc.outputs['Object'],vo.inputs['Vector']);sc=n('ShaderNodeSeparateColor');L(vo.outputs['Color'],sc.inputs[0])
    ds=vo.outputs['Distance'];rid=M('SINE',M('ADD',M('MULTIPLY',ds,2*math.pi*36/.55*.5*2),M('MULTIPLY',noi(110,2),9.)))
    msk=M('MULTIPLY',M('MULTIPLY',rng(ds,.20,.34,1.,0.),rng(sc.outputs[0],.42,.50,0.,1.)),rng(noi(260,3),.36,.56,.15,1.));fp=M('MULTIPLY',msk,rng(rid,-.35,.45,0.,1.));sm_=rng(noi(38,4),.48,.70,0.,1.)
    dirt=M('MINIMUM',M('ADD',M('MULTIPLY',fp,.75),M('MULTIPLY',sm_,.35)),1.)
    cc=n('ShaderNodeCombineColor');f=M('SUBTRACT',1.,M('MULTIPLY',dirt,.26))
    for i in range(3):L(f,cc.inputs[i])
    tr=n('ShaderNodeBsdfTransparent');L(cc.outputs[0],tr.inputs[0]);gl=n('ShaderNodeBsdfGlossy');L(M('ADD',.045,M('MULTIPLY',dirt,.26)),gl.inputs['Roughness'])
    bp=n('ShaderNodeBump');bp.inputs['Strength'].default_value=1.;bp.inputs['Distance'].default_value=.020;L(M('ADD',noi(22,1),M('MULTIPLY',noi(75,1),.10)),bp.inputs['Height']);L(bp.outputs[0],gl.inputs['Normal'])
    fz=n('ShaderNodeFresnel');fz.inputs[0].default_value=1.45;x=n('ShaderNodeMixShader');L(M('MINIMUM',fz.outputs[0],.42),x.inputs[0]);L(tr.outputs[0],x.inputs[1]);L(gl.outputs[0],x.inputs[2])
    df=n('ShaderNodeBsdfDiffuse');df.inputs[0].default_value=(.7,.72,.75,1);x2=n('ShaderNodeMixShader');L(M('MULTIPLY',dirt,.05),x2.inputs[0]);L(x.outputs[0],x2.inputs[1]);L(df.outputs[0],x2.inputs[2])
    lp=n('ShaderNodeLightPath');t0=n('ShaderNodeBsdfTransparent');x3=n('ShaderNodeMixShader');L(lp.outputs['Is Shadow Ray'],x3.inputs[0]);L(x2.outputs[0],x3.inputs[1]);L(t0.outputs[0],x3.inputs[2]);o=n('ShaderNodeOutputMaterial');L(x3.outputs[0],o.inputs[0]);return m
ZG=.00053;GL=rect('廊_玻璃',-.0374,-.2,.0374,YE,ZG,glassmat(),CR)

R=random.Random(5212);DM=mat('廊_尘',(.62,.60,.56),.8);HM_=mat('廊_绒',(.70,.68,.64),.7)
_o=[(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)];_f=[(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)]
def dust(n,ya,yb,za,zb,r0,r1,skip=None):
    V=[];F=[]
    for _ in range(n):
        x,y,z=R.uniform(-.036,.036),R.uniform(ya,yb),R.uniform(za,zb);r=math.exp(R.uniform(math.log(r0),math.log(r1)))
        if skip and skip(x,y,z):continue
        b=len(V);q=[r*R.uniform(.6,1.3) for _ in range(3)];V+=[(x+a*q[0],y+c*q[1],z+d*q[2]+(r*.8 if not skip else 0)) for a,c,d in _o];F+=[tuple(b+i for i in t) for t in _f]
    return V,F
def tube(P,r):
    V=[];F=[];n=5
    for i,p in enumerate(P):
        d=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized();u=d.cross(Vector((0,0,1)));u=u.normalized() if u.length>1e-6 else Vector((1,0,0));w=u.cross(d);V+=[p+(u*math.cos(6.2832*j/n)+w*math.sin(6.2832*j/n))*r for j in range(n)]
    F=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(P)-1) for j in range(n)];return V,F
def lint(n,ya,yb):
    V=[];F=[]
    for _ in range(n):
        p=Vector((R.uniform(-.031,.031),R.uniform(ya,yb),ZG+.00005));a=R.uniform(0,6.28);l=R.uniform(.0018,.0058);cv=R.uniform(-1.8,1.8);hh=R.uniform(.0001,.0006);P=[]
        for i in range(17):P.append(p+Vector((0,0,hh*math.sin(math.pi*i/16)*abs(math.sin(i*.7+a)))));a+=cv/16+R.gauss(0,.14);p=p+Vector((math.cos(a),math.sin(a),0))*l/16
        v,f=tube(P,R.uniform(.000007,.000013));b=len(V);V+=v;F+=[tuple(b+i for i in q) for q in f]
    return V,F
LIT=[];Ya,Yb=-.070,.050
def shared(name,VF,m):
    a=gm(name,*VF,m,CR);LIT.append(a);b=link(D.objects.new(name+'_机',a.data),UR)
    for f,v in((1,True),(1+14.5*FPS,False),(math.floor(cut)+1,True)):b.hide_render=v;b.keyframe_insert('hide_render',frame=f)
shared('廊_灰',dust(420,Ya,Yb,ZG,ZG,.000011,.000055),DM);shared('廊_绒',lint(7,Ya,Yb),HM_)
LIT.append(gm('廊_灰远',*dust(3400,Yb,.62,ZG,ZG,.000011,.000060),DM,CR));LIT.append(gm('廊_绒远',*lint(34,Yb,.60),HM_,CR))
clear=lambda x,y,z:abs(x-cxr(T_fl+1)[0])<.0045 and z<.0085
LIT.append(gm('廊_浮灰',*dust(900,-.02,.60,.0016,.024,.000012,.000040,clear),DM,CR))

rl=mat('廊_边框',(.40,.24,.22),.36);pr=[(.0373,-.0004),(.0373,.0007),(.0376,.00115),(.0381,.0013),(.0387,.0011),(.0391,.0005),(.0392,-.0010),(.0392,-.0070),(.0384,-.0083)]
FRM=[]
for sx in(-1,1):
    V=[(sx*x,y,z) for y in(-.2,YE) for x,z in pr];k=len(pr);FRM.append(gm('廊_边框',V,[(i,i+1,k+i+1,k+i) if sx>0 else (i+1,i,k+i,k+i+1) for i in range(k-1)],rl,CR))
wd=mat('廊_木',(.09,.016,.007),.42);nt=wd.node_tree;tc=nt.nodes.new('ShaderNodeTexCoord');mp=nt.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(60,7,1);no=nt.nodes.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=1.;no.inputs['Detail'].default_value=6;cr=nt.nodes.new('ShaderNodeValToRGB')
cr.color_ramp.elements[0].position=.3;cr.color_ramp.elements[0].color=(.022,.004,.002,1);cr.color_ramp.elements[1].position=.72;cr.color_ramp.elements[1].color=(.17,.034,.013,1)
nt.links.new(tc.outputs['Object'],mp.inputs[0]);nt.links.new(mp.outputs[0],no.inputs[0]);nt.links.new(no.outputs[0],cr.inputs[0]);nt.links.new(cr.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color'])
FRM.append(rect('廊_桌',-1.4,-.5,1.4,4.,-.0085,wd,CR))

def emi(name,c,e):
    m=D.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();q=nt.nodes.new('ShaderNodeEmission');q.inputs[0].default_value=(*c,1);q.inputs[1].default_value=e;o=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(q.outputs[0],o.inputs[0]);return m
X_,Y_0,Y_1,Z_0,Z_1=1.5,-.6,4.2,-.03,1.6
gm('廊_黑房',[(x,y,z) for z in(Z_0,Z_1) for x,y in((-X_,Y_0),(X_,Y_0),(X_,Y_1),(-X_,Y_1))],[(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],emi('廊_黑',(.0035,.0026,.0022),1.),CR,False)
def glow(name,loc,L,r,c,e,kind='管',flat=None,seed=0):
    X,Y=L+r*1.05,r*1.05;z_=[(-X,0,-Y),(X,0,-Y),(X,0,Y),(-X,0,Y)]
    m=D.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();n=nt.nodes.new;K_=nt.links.new
    def M(op,a,b=None):
        q=n('ShaderNodeMath');q.operation=op
        for i,v in enumerate((a,b)):
            if v is None:continue
            if hasattr(v,'links'):K_(v,q.inputs[i])
            else:q.inputs[i].default_value=v
        return q.outputs[0]
    def rg(x,*k):
        q=n('ShaderNodeMapRange');q.interpolation_type='SMOOTHSTEP';K_(x,q.inputs[0])
        for i,v in enumerate(k):q.inputs[i+1].default_value=v
        return q.outputs[0]
    tc=n('ShaderNodeTexCoord');sp=n('ShaderNodeSeparateXYZ');K_(tc.outputs['Object'],sp.inputs[0]);x,y=sp.outputs[0],sp.outputs[2]
    ns=n('ShaderNodeTexNoise');ns.noise_dimensions='1D';ns.inputs['Detail'].default_value=2;K_(M('ADD',M('MULTIPLY',x,3.2/max(L,r)),seed*7.3),ns.inputs['W'])
    ex=M('MAXIMUM',M('SUBTRACT',M('ABSOLUTE',x),L),0.);yy=M('DIVIDE',y,rg(ns.outputs[0],.36,.64,.42,1.)) if flat is not None else y
    d=M('DIVIDE',M('SQRT',M('ADD',M('MULTIPLY',ex,ex),M('MULTIPLY',yy,yy))),r)
    f=rg(d,.30,1.,1.,0.) if flat is not None else rg(d,.62,1.,1.,0.)
    if flat is not None:f=M('MULTIPLY',f,M('MULTIPLY',rg(M('DIVIDE',M('ABSOLUTE',x),L),.55,1.05,1.,0.),rg(ns.outputs[0],.30,.55,.35,1.)))
    if kind=='笼':
        f=M('MULTIPLY',f,M('MULTIPLY',rg(M('ABSOLUTE',M('ADD',y,r*.12)),r*.10,r*.95,1.,.28),M('ADD',.82,M('MULTIPLY',M('SINE',M('MULTIPLY',x,15./r)),.18))))
    em=n('ShaderNodeEmission');em.inputs[0].default_value=(*c,1);K_(M('MULTIPLY',f,e),em.inputs[1]);tr=n('ShaderNodeBsdfTransparent');ad=n('ShaderNodeAddShader');K_(em.outputs[0],ad.inputs[0]);K_(tr.outputs[0],ad.inputs[1]);o=n('ShaderNodeOutputMaterial');K_(ad.outputs[0],o.inputs[0])
    o=gm(name,z_,[(0,1,2,3)],m,CR,False);o.location=loc;o.visible_diffuse=False;o.visible_shadow=False
    if kind=='笼':o.scale=(1.12,1,.92)
    if flat is not None:o.rotation_euler=(math.pi/2,0,flat);o.visible_camera=False
    return o
COOL=(.80,.95,.90)
for i,(x,y,z,L_,r_,e,ro) in enumerate(((-.40,3.0,.50,.36,.020,.34,.05),(.62,3.4,.44,.30,.016,.20,.04),(.02,3.9,.40,.20,.011,.11,.03))):glow('廊_远处灯管%d'%i,(x,y,z),L_,r_,COOL,e).rotation_euler.y=ro
for i,(x,y,z,r_,e) in enumerate(((-.98,2.9,.235,.085,.20),(-.60,3.5,.205,.058,.13),(.36,3.1,.215,.072,.17),(.98,2.7,.270,.100,.12),(.72,3.8,.175,.040,.09))):glow('廊_远处灯笼%d'%i,(x,y,z),.0,r_,(1.,.085,.022),e,'笼')

def group(name,obs):
    c=D.collections.new(name)
    for o in obs:c.objects.link(o)
    return c
def alight(name,x,y,z,sx,sy,rad,col,rot=(0,0,0)):
    l=D.lights.new(name,'AREA');l.shape='RECTANGLE';l.size=sx*K;l.size_y=sy*K;l.energy=rad*math.pi*sx*sy*K*K;l.color=col;o=link(D.objects.new(name,l));o.location=C0@Vector((x,y,z));o.rotation_euler=rot;o.visible_camera=False;return o
UP=alight('廊_屏光',0,.32,.0004,.064,.76,1.5,(1.,.80,.76),(math.pi,0,0));UP.visible_glossy=UP.visible_transmission=False;UP.light_linking.receiver_collection=group('屏照的',LIT+FRM[:2])

glow('廊_灯管影0',(.050,.36,.150),.115,.0068,(.86,.96,.93),1.5,flat=math.radians(24),seed=1)
glow('廊_灯管影1',(.115,1.02,.170),.150,.0080,(.86,.96,.93),1.1,flat=math.radians(17),seed=2)
l=D.lights.new('廊_侧光','SUN');l.energy=.55;l.angle=.12;l.color=(1.,.62,.36);o=link(D.objects.new('廊_侧光',l));o.location=FAR;o.rotation_euler=Vector((-.75,.55,.42)).to_track_quat('Z','Y').to_euler();o.light_linking.receiver_collection=group('侧光照的',LIT+FRM)

c0,c1=B2['start'],B2['end'];b1=B1['end']
POS=[(-2,(1.178,9.763,.861)),(0,(1.166,9.773,.861)),(4.5,(1.135,9.795,.861)),(T_bump-.5,(1.098,9.812,.863)),(T_bump+1.4,(1.076,9.812,.867)),(b1-.2,(1.062,9.803,.868)),(c0+.3,(.985,9.740,.895)),(c0+2.,(.58,9.56,1.03)),(T_off,(.44,9.58,1.08)),(T_top,(.20,10.02,1.12)),(T_top+2,(.15,10.15,1.12))]
LOOK=[(-2,(.40,9.905,.757)),(0,(.40,9.906,.757)),(4.5,(.42,9.914,.756)),(T_bump-.5,(.46,9.922,.752)),(T_bump+1.4,(.47,9.924,.742)),(b1-.2,(.45,9.93,.736)),(c0+.3,(.36,9.95,.744)),(c0+2.,(.05,10.16,.722)),(T_off,(.04,10.18,.715)),(T_top,(.15,10.15,.735)),(T_top+2,(.15,10.15,.744))]
F1=tuple(C1+Vector((.02,0,.035)));F2=tuple(C2+Vector((.022,-.012,.034)))
FOC=[(-1,F1),(T_bump-1.9,F1),(T_bump-1.2,F2),(T_bump+.5,F2),(T_bump+1.4,(.602,9.908,.744)),(T_bump+2.6,(.602,9.908,.744)),(T_bump+3.1,F1),(c0+.5,F1),(c0+1.6,(.03,10.22,.745)),(T_off,(.03,10.22,.745)),(T_top,(.15,10.15,.745))]
def hold(ks,t):
    if t<=ks[0][0]:return Vector(ks[0][1])
    for (a,p_),(b,q_) in zip(ks,ks[1:]):
        if t<=b:return Vector(p_).lerp(Vector(q_),sm((t-a)/(b-a)))
    return Vector(ks[-1][1])
LENS=[(-1,(75,)),(T_bump-.5,(72,)),(b1,(71,)),(c0+2.,(60,)),(T_dive,(58,)),(T_top,(50,)),(T_sw,(50,)),(T_sw+1.1,(29,)),(T_sw+2.,(24,)),(T_st,(24,)),(T_st+.75,(28,)),(END+1,(28,))]
cd=D.cameras.new('CAM');co=link(D.objects.new('CAM',cd));S.camera=co;co.rotation_mode='QUATERNION';cd.sensor_width=36;cd.clip_start=.004;cd.clip_end=400;cd.dof.use_dof=True
NZ=[fbm(N+2,.45,121+i) for i in range(6)];qq=[None]
def pose_at(t,cor):
    i=max(0,min(N-1,int(round(t*FPS))));nz=[x[i] for x in NZ];Mw=C0 if cor else P0
    x,ro=cxr(t)[:2];z=cz(t);ph=cph(t);amp=min(.0060,z*.05);still=1-.85*sm(max(0.,min(1.,(t-T_st)/.5)));amp*=still
    wob=Quaternion((1,0,0),math.radians(nz[3]*.22*still))@Quaternion((0,1,0),math.radians(nz[4]*.22*still))@Quaternion((0,0,1),math.radians(nz[5]*.4*still))
    p1=Mw@Vector((x+nz[0]*amp*.6,cy(t)+nz[1]*amp*.6,z+nz[2]*amp*.25))
    q1=Mw.to_quaternion()@Quaternion((1,0,0),math.radians(ph))@Quaternion((0,0,1),math.radians(ro))@wob
    fd=z/math.cos(math.radians(ph))
    if cor:return p1,q1,fd*K
    w=sm((t-T_dive+.1)/(T_top-T_dive+.1))
    if w<1:
        a=path(POS,t);l=path(LOOK,t);q0=(l-a).to_track_quat('-Z','Y')@wob;jl=math.exp(-(t-T_bump)*9)*math.sin((t-T_bump)*60)*.0016 if t>T_bump else 0;a=a+Vector(nz[:3])*.0035+Vector((0,0,jl))
        if q0.dot(q1)<0:q1.negate()
        p1=a.lerp(p1,w);q1=q0.slerp(q1,w);fd=(q0.inverted()@(hold(FOC,t)-a)).z*-1*(1-w)+fd*w
    return p1,q1,max(.01,fd)
def aper(t): return path([(T_sw,(2.27,)),(T_sw+.5,(1.0,)),(T_sw+1.2,(.50,)),(T_fl,(.38,)),(T_st,(.38,)),(T_st+.7,(1.1,)),(END+2,(1.1,))],t)[0]
def put(t,fr,cor):
    p,q,fd=pose_at(t,cor)
    if qq[0] and not (cor and fr==cut+.002) and qq[0].dot(q)<0:q.negate()
    qq[0]=q.copy();co.location=p;co.rotation_quaternion=q;cd.lens=path(LENS,t)[0];cd.dof.focus_distance=fd
    dp=path([(-1,(.050,)),(c0,(.050,)),(c0+2.,(.075,)),(T_dive,(.10,)),(T_top,(.16,)),(T_sw,(.3,))],t)[0]
    cd.dof.aperture_ratio=1.33;cd.dof.aperture_fstop=cd.lens/(aper(t)*K) if cor else max(1.4,min(22,dp*cd.lens**2/(50*fd)))
    for o,a in((co,'location'),(co,'rotation_quaternion'),(cd,'lens'),(cd.dof,'focus_distance'),(cd.dof,'aperture_fstop')):o.keyframe_insert(a,frame=fr)
for f in range(0,N+2):
    t=(f-1)/FPS;put(t,f,f>cut)
    if f==int(cut): put(T_sw,cut-.002,False);put(T_sw,cut+.002,True)
for idb in(co,cd):
    for fc in fcs(idb):
        for k in fc.keyframe_points:k.interpolation='CONSTANT' if abs(k.co.x-(cut-.002))<1e-4 else 'LINEAR'

fr=lambda t:1+t*FPS
class E:
    def __init__(s,nt,so): s.nt=nt;s.s=so
    def op(s,o,*a,r=False):
        n=s.nt.nodes.new('ShaderNodeMath');n.operation=o
        for i,x in enumerate(((a[0],s) if r else (s,)+a)):
            if isinstance(x,E): s.nt.links.new(x.s,n.inputs[i])
            else: n.inputs[i].default_value=x
        return E(s.nt,n.outputs[0])
    def __add__(s,o): return s.op('ADD',o)
    __radd__=__add__
    def __mul__(s,o): return s.op('MULTIPLY',o)
    __rmul__=__mul__
    def __sub__(s,o): return s.op('SUBTRACT',o)
    def __rsub__(s,o): return s.op('SUBTRACT',o,r=True)
    def __truediv__(s,o): return s.op('DIVIDE',o)
    def sin(s): return s.op('SINE')
    def cos(s): return s.op('COSINE')
    def exp(s): return s.op('EXPONENT',r=False) if False else s.op('POWER',math.e,r=True)
    def clamp(s): return s.op('MAXIMUM',0.).op('MINIMUM',1.)
    def ss(s,a,b):
        n=s.nt.nodes.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';s.nt.links.new(s.s,n.inputs[0]);n.inputs[1].default_value=a;n.inputs[2].default_value=b;return E(s.nt,n.outputs[0])
def mt(name):
    m=D.materials.new(name);m.use_nodes=True;m.node_tree.nodes.clear();return m,m.node_tree
def val(nt,ks,lin=True):
    n=nt.nodes.new('ShaderNodeValue');so=n.outputs[0]
    for t,v in ks: so.default_value=v;so.keyframe_insert('default_value',frame=1+t*FPS)
    if lin:
        for l in nt.animation_data.action.layers:
            for st in l.strips:
                for cb in st.channelbags:
                    for fc in cb.fcurves:
                        if fc.data_path==so.path_from_id('default_value'):
                            for k in fc.keyframe_points:k.interpolation='LINEAR'
    return E(nt,so)
def outp(nt,sh,): o=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(sh,o.inputs[0]);return o
def mesh(name,v,f,m=None,smooth=True,uv=None):
    me=D.meshes.new(name);me.from_pydata([tuple(map(float,x)) for x in v],[],f);me.validate()
    if uv is not None:
        u=me.uv_layers.new()
        for l in me.loops:u.data[l.index].uv=uv[l.vertex_index]
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    o=D.objects.new(name,me);S.collection.objects.link(o)
    if m: me.materials.append(m)
    return o

def vapor(k,az,w,h,seed,st):
    m,nt=mt('热气%d'%k);L=nt.links.new;uv=nt.nodes.new('ShaderNodeTexCoord');s=nt.nodes.new('ShaderNodeSeparateXYZ');L(uv.outputs['UV'],s.inputs[0]);u,v=E(nt,s.outputs[0]),E(nt,s.outputs[1])
    tt=val(nt,[(0,0.),(END,END)]);cb=nt.nodes.new('ShaderNodeCombineXYZ')
    sway=(v*5.+seed-tt*1.1).sin()*.09*v+(v*11.+seed*2-tt*1.9).sin()*.035*v
    U=u-.5+sway;L((U*2.6+seed).s,cb.inputs[0]);L((v.op('POWER',.8)*1.5-tt*.34).s,cb.inputs[1]);L((tt*.10+seed*3.1).s,cb.inputs[2])
    no=nt.nodes.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=2.1;no.inputs['Detail'].default_value=1.;no.inputs['Distortion'].default_value=.55;L(cb.outputs[0],no.inputs[0]);n=E(nt,no.outputs[0])
    wisp=n.ss(.40,.82).op('POWER',1.3)
    wd=v*.30+.20;env=((U/wd)*(U/wd)*-2.2).exp();ey=v.ss(0.,.10)*(1.-v.ss(.35,1.))
    gone=(v+.4).ss(.0,.28)
    fac=(wisp*env*ey*gone*st).clamp();em=nt.nodes.new('ShaderNodeEmission');em.inputs[0].default_value=(.86,.90,.95,1);em.inputs[1].default_value=.6
    t=nt.nodes.new('ShaderNodeBsdfTransparent');x=nt.nodes.new('ShaderNodeMixShader');L(fac.s,x.inputs[0]);L(t.outputs[0],x.inputs[1]);L(em.outputs[0],x.inputs[2]);outp(nt,x.outputs[0])
    o=mesh('热气%d'%k,[(-w/2,0,0),(w/2,0,0),(w/2,0,h),(-w/2,0,h)],[(0,1,2,3)],m,uv=[(0,0),(1,0),(1,1),(0,1)]);o.visible_shadow=False;o.visible_diffuse=False;return o
def num(m,name): return next(n for n in m.node_tree.nodes if n.name==name).outputs[0]
def bring(f,cols=(),mats=()):
    with D.libraries.load(os.path.join(SETS,f)) as (s,t): t.collections=[c for c in cols if c in s.collections];t.materials=[m for m in mats if m in s.materials]
    for c in t.collections: S.collection.children.link(c)
for n in('茶杯_客1','茶杯_客2'):
    for o in[D.objects[n],*D.objects[n].children_recursive]:o.hide_render=o.hide_viewport=True
bring('cup_p02.blend',('茶杯','散茶'));O=D.objects
O['账本2'].location+=Vector((.030,.062,-.0121))
TW.ripple(int(fr(T_bump)),only=['盖碗','茶杯3','茶杯4','茶杯5','公道杯'],amp=.0004)
R=random.Random(77)
for i in range(5):
    a,r=R.gauss(1.1,.35),R.gauss(.066,.012);o=O['散茶叶%d'%i];o.location=C1+Vector((r*math.cos(a),r*math.sin(a),0));o.rotation_euler.z=R.uniform(0,6.28)
o=O['散茉莉'];o.location=C1+Vector((.058*math.cos(-.437),.058*math.sin(-.437),.0014));o.rotation_euler=(.35,-.2,1.)

R1_=O['茶杯_根'];mp_={}
for o in list(D.collections['茶杯'].objects):
    q=o.copy();q.name='R_'+o.name;S.collection.objects.link(q);mp_[o]=q
    if o.name=='茶杯_茶面':q.data=o.data.copy()
for o,q in mp_.items():
    if o.parent:q.parent=mp_[o.parent]
R2_=mp_[R1_];R1_.location=C1;R1_.rotation_euler.z=0;R2_.location=C2;R2_.rotation_mode='XYZ';R2_.rotation_euler=(0,0,2.1);P2=lambda n:mp_[O[n]]

me_=O['茶杯_杯身'].data;n_=len(me_.vertices);co_=np.empty(n_*3,np.float32);me_.vertices.foreach_get('co',co_);co_=co_.reshape(-1,3);r_=np.hypot(co_[:,0],co_[:,1]);ex_=np.interp(co_[:,2],(.0396,.0412,.0422,.0432,.0442,.0450),(0,.0001,.00027,.0005,.00078,.0008))*.62;co_[:,:2]*=(1-ex_/np.maximum(r_,1e-6))[:,None];me_.vertices.foreach_set('co',co_.ravel());me_.update()
TEA=.0395;t1=O['茶杯_茶面'];t2=P2('茶杯_茶面');m1=t1.data.materials[0];m2=m1.copy();t2.data.materials[0]=m2
num(m1,'抖').default_value=.05
def fl_(o,a,r,rot,dz): o.rotation_mode='XYZ';o.location=(r*math.cos(a),r*math.sin(a),TEA+dz);o.rotation_euler=rot
AZE=math.radians(-113);PI=math.pi
FL=(('茶杯_茉莉大',AZE+.9,.0100,(.10,-.06,.3),.0008),('茶杯_茉莉小',AZE+PI-1.,.0180,(-.16,.12,1.9),.0006),('茶杯_漂叶1',AZE+PI-.35,.0205,(0,0,AZE+4.5),.0001),('茶杯_漂叶2',AZE+.75,.0215,(.1,0,AZE+2.2),.0001),('茶杯_漂瓣',AZE-1.,.0195,(0,0,.4),.0003))
for n,a,r,ro,dz in FL: fl_(O[n],a,r,ro,dz)

t2.shape_key_add(name='平');n_=len(t2.data.vertices);co_=np.zeros(n_*3,np.float32);t2.data.vertices.foreach_get('co',co_);co_=co_.reshape(-1,3);SK={}
for k,ax in(('晃x',0),('晃y',1)):
    q=t2.shape_key_add(name=k);q.slider_min=-2;q.slider_max=2;z=co_.copy();u=co_[:,ax]/.029;z[:,2]+=.0052*u*(1-.25*u*u)+.0010*np.cos(co_[:,1-ax]/.029*4)*u;q.data.foreach_set('co',z.ravel());SK[k]=q
q=t2.shape_key_add(name='低');z=co_.copy();z[:,2]-=.0022;q.data.foreach_set('co',z.ravel());key(q,'value',[(0,0.),(T_bump,0.),(T_bump+.15,1.)])
def slosh(t):
    u=t-T_bump+.10
    if u<0:return .012*math.sin(t*9.1),.010*math.sin(t*7.3)
    e=math.exp(-u*.62)*min(1,u*14);k=.05*math.exp(-u*.1);return e*.75*math.sin(u*2*PI*3.86+.7)+k*math.sin(t*19),e*1.25*math.sin(u*2*PI*3.93)+k*math.sin(t*23)
R=random.Random(5)
FL2=[(P2(n),a+R.uniform(1.5,3),r*R.uniform(.8,1.05),ro,dz) for n,a,r,ro,dz in FL if n in('茶杯_茉莉小','茶杯_漂叶1')]
for n in('茶杯_茉莉大','茶杯_漂瓣','茶杯_漂叶2'):P2(n).hide_render=P2(n).hide_viewport=True
mc=mat('碎茶叶',(.045,.050,.016),.45)

ml_=mat('水_泡开的叶',(.12,.13,.030),.38,coat=.35);nt=ml_.node_tree;b=nt.nodes['Principled BSDF'];b.inputs['Subsurface Weight'].default_value=.25;b.inputs['Subsurface Radius'].default_value=(.4,.6,.1);b.inputs['Subsurface Scale'].default_value=.0008
no=nt.nodes.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=420;no.inputs['Detail'].default_value=4;tc=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(tc.outputs['Object'],no.inputs[0]);cr=nt.nodes.new('ShaderNodeValToRGB');nt.links.new(no.outputs[0],cr.inputs[0]);nt.links.new(cr.outputs[0],b.inputs['Base Color'])
cr.color_ramp.elements[0].position=.34;cr.color_ramp.elements[0].color=(.055,.062,.014,1);cr.color_ramp.elements[1].position=.68;cr.color_ramp.elements[1].color=(.21,.20,.050,1)
def leaf_(L,w,a0,p0,curl,seed,V,F):
    rr=random.Random(seed);nu,nv=22,9;b=len(V);ca,sa=math.cos(a0),math.sin(a0);bend=rr.uniform(-.5,.5);ph=rr.uniform(0,6)
    for i in range(nu+1):
        u=i/nu;hw=w/2*max(.02,math.sin(PI*u**.82))**.85*(1+.05*(i%2));x=L*u;yb=bend*L*.35*u*u
        for j in range(nv):
            q=j/(nv-1)*2-1;y=yb+q*hw;z=curl*L*u*u*.30+abs(q)**1.5*hw*.28+.00022*math.sin(9*u+ph+q*2)-(.00010 if abs(q)<.05 else 0);V.append((p0[0]+x*ca-y*sa,p0[1]+x*sa+y*ca,p0[2]+z))
    F+=[(b+i*nv+j,b+(i+1)*nv+j,b+(i+1)*nv+j+1,b+i*nv+j+1) for i in range(nu) for j in range(nv-1)]
def leaves_(name,L):
    V=[];F=[]
    for k in L:leaf_(*k,V,F)
    q=mesh(name,V,F,ml_);q.modifiers.new('厚','SOLIDIFY').thickness=.00022;q.parent=R2_;return q
P2('茶杯_茉莉小').hide_render=P2('茶杯_茉莉小').hide_viewport=True;FL2=[x for x in FL2 if x[0]!=P2('茶杯_茉莉小')]
FL2.append((leaves_('泡开的叶0',[(.0150,.0056,.55,(-.002,.0005,0),.10,3),(.0125,.0046,-.75,(-.002,-.0005,0),.16,4),(.0095,.0017,-.05,(-.002,0,.0002),.10,5),(.0080,.0009,PI+.15,(-.0015,0,0),-.10,6)]),2.2,.0050,(.03,-.04,.7),.0000))
FL2.append((leaves_('泡开的叶1',[(.0135,.0050,0,(-.0067,0,0),.08,7)]),4.6,.0165,(.05,.03,2.6),.0000));FL2.append((leaves_('泡开的叶2',[(.0110,.0040,0,(-.0055,0,0),-.05,8)]),.4,.0175,(-.04,.05,1.2),-.0003))
for i in range(18):
    l=R.uniform(.0009,.0026);w=l*R.uniform(.25,.6);k_=R.uniform(-.3,.3)*l
    q=mesh('碎茶叶%d'%i,[(-l/2,-w*.3,0),(-l*.1,-w/2,k_*.5),(l/2,-w*.1,0),(l*.3,w/2,k_),(-l*.35,w*.4,.0002)],[(0,1,2,3,4)],mc);q.parent=R2_;FL2.append((q,R.uniform(0,6.28),.0268*math.sqrt(R.uniform(.05,1)),(R.gauss(0,.12),R.gauss(0,.12),R.uniform(0,6.28)),.0002))
for f in range(1,int(fr(T_off))+1):
    t=(f-1)/FPS;sx,sy=slosh(t)
    for k,v in(('晃x',sx),('晃y',sy)): SK[k].value=v;SK[k].keyframe_insert('value',frame=f)
    dr=.8*(1-math.exp(-max(0,t-T_bump)*.8))+.02*t
    for o,a,r,ro,dz in FL2:
        x,y=r*math.cos(a+dr),r*math.sin(a+dr);fl_(o,a+dr,r,(ro[0]+sy*.16,ro[1]-sx*.16,ro[2]+dr*1.4),dz+.0052*(sx*x+sy*y)/.029);o.location.z-=.0022*min(1,max(0,(t-T_bump)/.15));o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
key(num(m2,'抖'),'default_value',[(0,.9),(T_bump-.1,.9),(T_bump,4.5),(T_bump+2.5,2.4),(T_bump+6,1.6)])
for i,(t0,st) in enumerate(((T_bump+.02,.0011),(T_bump+.42,.0007))):
    key(num(m2,'圈%d半径'%(i+1)),'default_value',[(t0,0.),(t0+1.3,.055)]);key(num(m2,'圈%d强度'%(i+1)),'default_value',[(0,0.),(t0-.03,0.),(t0+.04,st),(t0+.8,st*.4),(t0+1.4,0.)])

def cup_at(t):
    a=t-T_bump+.16;z=0;rx=ry=0;m=Vector((0,0,0))
    if a>0:
        if a<.16: u=a/.16;z=.011*math.sin(PI*u)**.8;rx=math.radians(-9)*math.sin(PI*u*.55);m=Vector((.004,-.006,0))*u
        else:
            a-=.16;k=math.radians(7)*math.exp(-a*3.6);ph=a*(21+a*10);rx=-k*math.cos(ph);ry=k*math.sin(ph);z=.019*abs(math.sin(k));m=Vector((.004,-.006,0))
    return C2+m+Vector((0,0,z)),(rx,ry,2.1)
import tea
R2_.location,R2_.rotation_euler=cup_at(T_bump+9)
SPL=tea.slosh(R2_,T_bump,az=-.60,down=-.66,z=.7351,ml=12.,creep=.075,dx=.0006,name='泼茶_');PUD=SPL['摊'];PUD.scale.z=1.35;PUD.name='茶滩';WALL=SPL['壁']
for f in range(int(fr(T_bump-.3)),int(fr(T_bump+2.2))+1):
    R2_.location,R2_.rotation_euler=cup_at((f-1)/FPS);R2_.keyframe_insert('location',frame=f);R2_.keyframe_insert('rotation_euler',frame=f)

m,nt=mt('水_壁上茶');n=nt.nodes.new;L_=nt.links.new
tc=n('ShaderNodeTexCoord');a_=n('ShaderNodeSeparateXYZ');L_(tc.outputs['Object'],a_.inputs[0]);cb=n('ShaderNodeCombineXYZ');ng=n('ShaderNodeMath');ng.operation='MULTIPLY';ng.inputs[1].default_value=-1;L_(a_.outputs[1],ng.inputs[0]);L_(ng.outputs[0],cb.inputs[0]);L_(a_.outputs[0],cb.inputs[1])
nz=n('ShaderNodeVectorMath');nz.operation='NORMALIZE';L_(cb.outputs[0],nz.inputs[0]);dt_=n('ShaderNodeVectorMath');dt_.operation='DOT_PRODUCT';L_(nz.outputs[0],dt_.inputs[0]);L_(tc.outputs['Normal'],dt_.inputs[1])
ab=n('ShaderNodeMath');ab.operation='ABSOLUTE';L_(dt_.outputs['Value'],ab.inputs[0]);ed=n('ShaderNodeMapRange');ed.interpolation_type='SMOOTHSTEP';L_(ab.outputs[0],ed.inputs[0]);ed.inputs[1].default_value=.22;ed.inputs[2].default_value=.60
cx=n('ShaderNodeMix');cx.data_type='RGBA';L_(ed.outputs[0],cx.inputs[0]);cx.inputs[6].default_value=(.985,.965,.90,1);cx.inputs[7].default_value=(.90,.81,.63,1)
tr=n('ShaderNodeBsdfTransparent');L_(cx.outputs[2],tr.inputs[0]);gl=n('ShaderNodeBsdfGlossy');gl.inputs['Roughness'].default_value=.03;fz=n('ShaderNodeFresnel');fz.inputs[0].default_value=1.333
x=n('ShaderNodeMixShader');L_(fz.outputs[0],x.inputs[0]);L_(tr.outputs[0],x.inputs[1]);L_(gl.outputs[0],x.inputs[2])
lp=n('ShaderNodeLightPath');t0_=n('ShaderNodeBsdfTransparent');t0_.inputs[0].default_value=(.98,.95,.86,1);x2=n('ShaderNodeMixShader');L_(lp.outputs['Is Shadow Ray'],x2.inputs[0]);L_(x.outputs[0],x2.inputs[1]);L_(t0_.outputs[0],x2.inputs[2]);outp(nt,x2.outputs[0]);WALL.data.materials[0]=m

cb_=P2('茶杯_杯身');mk=O['茶杯_杯身'].data.materials[0].copy();mk.name='旧瓷杯_茶渍';cb_.material_slots[0].link='OBJECT';cb_.material_slots[0].material=mk;nt=mk.node_tree;b=next(q for q in nt.nodes if q.type=='BSDF_PRINCIPLED');src=b.inputs['Base Color'].links[0].from_socket
tc=nt.nodes.new('ShaderNodeTexCoord');s_=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(tc.outputs['Object'],s_.inputs[0]);nn=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(tc.outputs['Normal'],nn.inputs[0]);X,Y,Z,NX,NY=[E(nt,q) for q in(*s_.outputs[:3],*nn.outputs[:2])]
def nz_(sc,det=3):
    q=nt.nodes.new('ShaderNodeTexNoise');q.inputs['Scale'].default_value=sc;q.inputs['Detail'].default_value=det;nt.links.new(tc.outputs['Object'],q.inputs[0]);return E(nt,q.outputs[0])
inn=(X*NX+Y*NY).ss(.0002,-.0002);wz=Z+(nz_(70)-.5)*.0022;ring=inn*(wz.ss(.0392,.0399)*(1.-wz.ss(.0402,.0414))*.62+wz.ss(.0385,.0399)*(1.-wz.ss(.0400,.0428))*.22)*nz_(160).ss(.25,.6)
ad_=-1.02-2.1;tx=X*(-math.sin(ad_))+Y*math.cos(ad_)+(Z*170.).sin()*.0006+(Z*410.+1.).sin()*.00022;out_=(X*math.cos(ad_)+Y*math.sin(ad_)).ss(.004,.010)*(1.-inn);hw=(Z.ss(.012,.044))*.0007+.00050+(1.-Z.ss(.0125,.0165))*.0006
q=(tx*tx).op('SQRT')/hw;run=out_*Z.ss(.0112,.0122)*((1.-q.ss(.80,1.05))*.20+q.ss(.50,.88)*(1.-q.ss(.90,1.12))*.48)*nz_(300).ss(.2,.55)
x=nt.nodes.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';nt.links.new((ring+run).clamp().s,x.inputs[0]);nt.links.new(src,x.inputs[6]);x.inputs[7].default_value=(.50,.27,.10,1);nt.links.new(x.outputs[2],b.inputs['Base Color'])

nt=PUD.data.materials[0].node_tree;ou=next(q for q in nt.nodes if q.type=='OUTPUT_MATERIAL');src=ou.inputs[0].links[0].from_socket;gl=nt.nodes.new('ShaderNodeBsdfGlossy');gl.inputs['Roughness'].default_value=.0;lp=nt.nodes.new('ShaderNodeLightPath');k_=nt.nodes.new('ShaderNodeMath');k_.operation='MULTIPLY';k_.inputs[1].default_value=.14;nt.links.new(lp.outputs['Is Camera Ray'],k_.inputs[0])
x=nt.nodes.new('ShaderNodeMixShader');nt.links.new(k_.outputs[0],x.inputs[0]);nt.links.new(src,x.inputs[1]);nt.links.new(gl.outputs[0],x.inputs[2]);nt.links.new(x.outputs[0],ou.inputs[0])

m=mat('瓜子壳',(.62,.54,.42),.6);nt=m.node_tree;b=nt.nodes['Principled BSDF'];tc=nt.nodes.new('ShaderNodeTexCoord');sx_=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(tc.outputs['Object'],sx_.inputs[0])
wv=nt.nodes.new('ShaderNodeMath');wv.operation='MULTIPLY';nt.links.new(sx_.outputs[1],wv.inputs[0]);wv.inputs[1].default_value=2600;sn=nt.nodes.new('ShaderNodeMath');sn.operation='SINE';nt.links.new(wv.outputs[0],sn.inputs[0]);rp=nt.nodes.new('ShaderNodeValToRGB');rp.color_ramp.elements[0].position=.25;rp.color_ramp.elements[1].position=.75
rp.color_ramp.elements[0].color=(.035,.028,.022,1);rp.color_ramp.elements[1].color=(.42,.37,.29,1);b.inputs['Roughness'].default_value=.72;b.inputs['Specular IOR Level'].default_value=.2;nt.links.new(sn.outputs[0],rp.inputs[0]);nt.links.new(rp.outputs[0],b.inputs['Base Color']);SHM=m
R=random.Random(31);SHD=[];SHL=[]
for v in range(6):
    V=[];nu,nv=14,9;ln=R.uniform(.0105,.013);wd=ln*R.uniform(.44,.52);bend=R.uniform(.1,.5)
    for i in range(nu+1):
        u=i/nu;w=wd/2*(math.sin(PI*u**.72))**.75 if 0<i<nu else .00012
        for j in range(nv): a=PI*j/(nv-1);V.append(((u-.5)*ln,-w*math.cos(a),.0019*math.sin(a)*(w/(wd/2))**.6+bend*.002*math.sin(PI*u)+R.uniform(-.00008,.00008)))
    F=[(i*nv+j,i*nv+j+1,(i+1)*nv+j+1,(i+1)*nv+j) for i in range(nu) for j in range(nv-1)];me=D.meshes.new('壳%d'%v);me.from_pydata(V,[],F);me.materials.append(SHM);me.shade_smooth();SHD.append(me)
for i in range(64):
    gx,gy=(R.gauss(.648,.024),R.gauss(9.857,.016)) if i<46 else (R.uniform(.50,.80),R.uniform(9.79,9.90))
    if gy<9.785 or math.hypot(gx-.55,gy-9.94)<.045: continue
    o=link(D.objects.new('瓜子壳%d'%i,SHD[i%6]));o.modifiers.new('厚','SOLIDIFY').thickness=.00028;z=.7354+(R.uniform(.0,.0065)*math.exp(-((gx-.648)**2+(gy-9.857)**2)/.0008) if i<46 else 0)
    ro=(R.choice((0,PI))+R.gauss(0,.35),R.gauss(0,.3),R.uniform(0,6.28));o.location=(gx,gy,z+(.0018 if abs(ro[0])>1.6 else 0));o.rotation_euler=ro
    hp=R.uniform(.001,.004);p=o.location.copy()
    for t,k in((T_bump-.02,0),(T_bump+.05,1),(T_bump+.11,0)):o.location=p+Vector((.001*k,0,hp*k));o.keyframe_insert('location',frame=fr(t))
    SHL.append(o);o.location=p

C.view_layer.update();MP=np.array(PUD.matrix_world);nv_=len(PUD.data.vertices);pos_=[np.array(o.location) for o in SHL];org_=[p.copy() for p in pos_];fl0=[0.]*len(SHL)
for kb in PUD.data.shape_keys.key_blocks:
    f=int(kb.name.split('.')[0]);t=(f-1)/FPS
    if t<T_bump+.12 or t>T_ph1:continue
    a=np.empty(nv_*3,np.float32);kb.data.foreach_get('co',a);a=a.reshape(-1,3);a=(a[a[:,2]>.0002]@MP[:3,:3].T+MP[:3,3])[:,:2]
    if not len(a):continue
    for i,o in enumerate(SHL):
        p=pos_[i];d_=np.hypot(*(a-p[:2]).T);hit=False
        for _ in range(10):
            if d_.min()>.0042:break
            v=p[:2]-a[d_<.0105].mean(0);l=np.hypot(*v)
            if l<.0012:v=np.array((.8,-.6));l=1.
            p[:2]+=v/l*.0009;hit=True;d_=np.hypot(*(a-p[:2]).T)
        fl0[i]+=((.0014 if d_.min()<.0022 else 0)-fl0[i])*.4;o.location=(p[0],p[1],org_[i][2]+fl0[i]);o.keyframe_insert('location',frame=f)
        if hit:o.rotation_euler.z+=.05*(1 if i%2 else -1)*min(1,2/(1+i%5))
        o.keyframe_insert('rotation_euler',frame=f)
NPUSH=sum(1 for p,q in zip(pos_,org_) if np.hypot(*(p-q)[:2])>.002)

for cc,ph in((C1,0),(C2,3)):
    for k,(dd,w,h_,sd,st) in enumerate(((.004,.062,.055,1.3+ph,.16),(-.010,.075,.11,4.7+ph,.30),(-.020,.085,.135,8.2+ph,.30))):
        o=vapor(k,0,w,h_,sd,st);o.location=cc+Vector((dd,0,TEA+.001))
        for i in range(0,int(c0+4)):
            v=path(POS,i)-cc;o.rotation_euler=(0,0,math.atan2(v.y,v.x)+PI/2);o.keyframe_insert('rotation_euler',frame=fr(i))

C.view_layer.update();lid_,bwl=O['盖碗_盖'],O['盖碗'];wv_=lambda o:np.array([o.matrix_world@v.co for v in o.data.vertices])
vb=wv_(bwl);bc_=np.array(bwl.matrix_world.translation)[:2];zt=vb[:,2].max();Rb=np.hypot(*(vb[vb[:,2]>zt-.002][:,:2]-bc_).T).max()
vl=wv_(lid_);lc=(vl.min(0)+vl.max(0))/2;rad=np.hypot(vl[:,0]-lc[0],vl[:,1]-lc[1]);rl_=rad.max();z0_=vl[rad>rl_*.985][:,2].min()
az_,th_=math.radians(214),math.radians(47);u_=Vector((math.cos(az_),math.sin(az_),0));up_=Vector((0,0,1));H_l=zt-.7352;Cc=Vector((bc_[0],bc_[1],.7360))+u_*(Rb+H_l/math.tan(th_)+.001)
dd_=-u_*math.cos(th_)+up_*math.sin(th_);sd_=up_.cross(u_);nn_=u_*math.sin(th_)+up_*math.cos(th_)
lid_.matrix_world=Matrix.Translation(Cc+dd_*rl_)@Matrix((sd_,nn_.cross(sd_),nn_)).transposed().to_4x4()@Matrix.Translation((-lc[0],-lc[1],-z0_))@lid_.matrix_world
SRC=(.098,10.318)
def puddle_r(a):
    lob=np.exp(-((np.angle(np.exp(1j*(a-math.radians(222)))))/.75)**2);l2=np.exp(-((np.angle(np.exp(1j*(a-math.radians(282)))))/.42)**2)
    return .046+.118*lob+.038*l2+.0045*np.sin(5*a+1)+.003*np.sin(11*a+2)+.0018*np.sin(23*a)
def film_mesh(name,X,Y,d,zf,m,TH,LAM):
    n,k=X.shape;h_=np.where(d>0,TH*(1-np.exp(-np.maximum(d,0)/LAM)),d*TH/LAM);h_=np.maximum(h_,-.0008);ok=(d>-.0016);ok=ok[:-1,:-1]&ok[1:,:-1]&ok[:-1,1:]&ok[1:,1:];i,j=np.nonzero(ok);b=i*k+j;Fq=np.c_[b,b+k,b+k+1,b+1]
    us,inv=np.unique(Fq,return_inverse=True);o=mesh(name,np.c_[X.ravel()[us],Y.ravel()[us],h_.ravel()[us]].tolist(),inv.reshape(-1,4).tolist(),m);o.location.z=zf;return o
X_g,Y_g=np.meshgrid(np.arange(-.09,.20,.0009),np.arange(10.14,10.41,.0009),indexing='ij');q_=np.hypot(X_g-SRC[0],Y_g-SRC[1]);d_g=(puddle_r(np.arctan2(Y_g-SRC[1],X_g-SRC[0]))-q_)*.8
for M_,hw,hh_ in((P0,.0400,.0825),(LM_,.0395,.0830)):
    I_=np.array(M_.inverted());lx=I_[0,0]*X_g+I_[0,1]*Y_g+I_[0,2]*.7352+I_[0,3];ly=I_[1,0]*X_g+I_[1,1]*Y_g+I_[1,2]*.7352+I_[1,3];ax_,ay_=np.abs(lx)-hw,np.abs(ly)-hh_
    d_g=np.minimum(d_g,np.hypot(np.maximum(ax_,0),np.maximum(ay_,0))+np.minimum(np.maximum(ax_,ay_),0))
SPB=film_mesh('水_泼盖碗',X_g,Y_g,d_g,.7351,tea.water('水_泼盖碗',True),.0019,.0018)

from mathutils.bvhtree import BVHTree
tr_=O['茶盘'];vt=[tr_.matrix_world@v.co for v in tr_.data.vertices];bv=BVHTree.FromPolygons(vt,[tuple(p.vertices) for p in tr_.data.polygons]);tc_=(.285,10.262);X_g,Y_g=np.meshgrid(np.arange(-.050,.055,.0010)+tc_[0],np.arange(-.040,.042,.0010)+tc_[1],indexing='ij')
def hz(x,y):
    r_=bv.ray_cast(Vector((x,y,.82)),Vector((0,0,-1)));return r_[0].z if r_[0] else -1
Zt=np.vectorize(hz)(X_g,Y_g);ztop=np.percentile(Zt[Zt>0],85);a_g=np.arctan2(Y_g-tc_[1],X_g-tc_[0]);d_g=.030*(1+.16*np.sin(2*a_g+.6)+.10*np.sin(3*a_g+2)+.05*np.sin(7*a_g))-np.hypot(X_g-tc_[0],Y_g-tc_[1])
gap=Zt<ztop-.0007;nr_=np.ones_like(gap)
for r_ in(1,):gp=np.pad(gap,1);near_=gp[:-2,1:-1]|gp[2:,1:-1]|gp[1:-1,:-2]|gp[1:-1,2:]
d_g=np.where(gap,-.01,np.where(near_,np.minimum(d_g,.0004),np.minimum(d_g,.0030)));SPT=film_mesh('水_泼茶盘',X_g,Y_g,d_g,float(ztop)+.0001,tea.water('水_泼茶盘',True),.0011,.0010)
bt=Vector((bc_[0],bc_[1],.7352+.046))
for k,(w,h_,sd,st) in enumerate(((.060,.060,6.1,.13),(.078,.125,9.4,.24))):
    o=vapor(10+k,0,w,h_,sd,st);o.location=bt
    for i in range(0,int(c0+5)):
        v=path(POS,i)-bt;o.rotation_euler=(0,0,math.atan2(v.y,v.x)+PI/2);o.keyframe_insert('rotation_euler',frame=fr(i))

LK=link(D.objects.new('锁屏',slab(W,2*SH,.0002,'锁屏')),LR);LK.data.materials.append(uimat('锁屏底',(.020,.024,.032),1.0,3))
dt=link(D.objects.new('锁屏字',txt('正在关机',.0066,'墨',.01)),LR);dt.location=(-.0132,-.003,.0003);dt.data.materials.append(uimat('锁屏字',(.8,.9,1.),1.1,3))
ks=[(0,0.),(T_ph1,0.),(T_ph1+.07,.8),(T_ph1+.2,1.),(T_off-.20,1.),(T_off-.05,.25),(T_off,0.)];lum(LK,ks);lum(dt,ks)
for o in(LK,dt):
    for t_,v in((0,0),(T_ph1-.01,1),(T_off,0)):o.scale=(v,)*3;o.keyframe_insert('scale',frame=fr(t_))
    for fc in fcs(o):
        if fc.data_path=='scale':
            for k in fc.keyframe_points:k.interpolation='CONSTANT'

KL,WL=p02.film(None,glow=False,skip=('茉莉','热气','屏','廊','锁','水_','旧瓷杯'));fk=fbm(N,5,71,2)
e0=KL.data.energy

fm_,nt=mt('旗_半透');gp=nt.nodes.new('ShaderNodeNewGeometry');sp=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(gp.outputs['Position'],sp.inputs[0]);mr=[]
for ax,a_,b_ in((1,10.34,10.70),(0,-.17,.22)):
    q=nt.nodes.new('ShaderNodeMapRange');q.interpolation_type='SMOOTHSTEP';nt.links.new(sp.outputs[ax],q.inputs[0]);q.inputs[1].default_value=a_;q.inputs[2].default_value=b_;mr.append(q)
pr_=nt.nodes.new('ShaderNodeMath');pr_.operation='MULTIPLY';nt.links.new(mr[0].outputs[0],pr_.inputs[0]);nt.links.new(mr[1].outputs[0],pr_.inputs[1])
ma=nt.nodes.new('ShaderNodeMath');ma.operation='MULTIPLY_ADD';nt.links.new(pr_.outputs[0],ma.inputs[0]);ma.inputs[1].default_value=-.55;ma.inputs[2].default_value=1.
tr=nt.nodes.new('ShaderNodeBsdfTransparent');nt.links.new(ma.outputs[0],tr.inputs[0]);outp(nt,tr.outputs[0])
FLAG=mesh('挡光旗',[(-.18,10.34,1.09),(.95,10.34,1.09),(.95,10.82,1.09),(-.18,10.82,1.09)],[(0,1,2,3)],fm_);FLAG.visible_camera=False
for f in range(1,int(fr(T_sw))+3,3): KL.data.energy=e0*(1+.05*fk[f-1])*(1-.58*sm(max(0.,min(1.,((f-1)/FPS-14.5)/1.6))));KL.data.keyframe_insert('energy',frame=f)
w0=WL.data.energy

WL.visible_glossy=False;ar=WL.data.size**2;ld=D.lights.new('暖光倒影','AREA');ld.shape='RECTANGLE';ld.size=.62;ld.size_y=.50;ld.color=WL.data.color;SFT=link(D.objects.new('暖光倒影',ld));SFT.matrix_world=WL.matrix_world.copy()
SFT.location=WL.location;SFT.rotation_euler=WL.rotation_euler;SFT.visible_camera=False;SFT.visible_diffuse=False;SFT.visible_volume_scatter=False;ld.use_nodes=True;nt=ld.node_tree
em=next(q for q in nt.nodes if q.type=='EMISSION');ge=nt.nodes.new('ShaderNodeNewGeometry');sb=nt.nodes.new('ShaderNodeVectorMath');sb.operation='SUBTRACT';sb.inputs[1].default_value=(.5,.5,0);nt.links.new(ge.outputs['Parametric'],sb.inputs[0]);sc=nt.nodes.new('ShaderNodeVectorMath');sc.operation='MULTIPLY';sc.inputs[1].default_value=(1,1,0);nt.links.new(sb.outputs[0],sc.inputs[0]);le=nt.nodes.new('ShaderNodeVectorMath');le.operation='LENGTH';nt.links.new(sc.outputs[0],le.inputs[0])
mr_=nt.nodes.new('ShaderNodeMapRange');mr_.interpolation_type='SMOOTHERSTEP';nt.links.new(le.outputs['Value'],mr_.inputs[0])
for i,v in enumerate((0.,.5,1.,0.)):mr_.inputs[i+1].default_value=v
nt.links.new(mr_.outputs[0],em.inputs['Strength']);sf0=.5*w0/ar*ld.size*ld.size_y
for i in range(9):u=i/8;ld.energy=sf0*(1-.80*sm(u));ld.keyframe_insert('energy',frame=fr(11.7+1.2*u))

ld=D.lights.new('照水边','AREA');ld.shape='RECTANGLE';ld.size=1.30;ld.size_y=.075;ld.energy=8.;ld.color=(1.,.90,.74);RIM=link(D.objects.new('照水边',ld));RIM.location=(-.50,9.86,1.36);RIM.rotation_mode='QUATERNION'
z_=(RIM.location-Vector((.62,9.89,.737))).normalized();x_=Vector((0,1,0));x_=(x_-z_*x_.dot(z_)).normalized();y_=z_.cross(x_);RIM.rotation_quaternion=Matrix((x_,y_,z_)).transposed().to_quaternion()
RIM.visible_camera=False;RIM.visible_diffuse=False;RIM.visible_volume_scatter=False;lc_=D.collections.new('只照茶水')
for o in SPL.values():lc_.objects.link(o)
RIM.light_linking.receiver_collection=lc_
for t,v in((T_bump-.05,0.),(T_bump+.1,1.),(14.5,1.),(15.5,0.)):ld.energy=8.*v;ld.keyframe_insert('energy',frame=fr(t))
for i in range(9):u=i/8;WL.data.energy=w0*(1-.78*sm(u));WL.data.keyframe_insert('energy',frame=fr(14.5+1.6*u))

def mirror(M,t,y=11.02):
    c_=M.translation;v=path(POS,t)-c_;n_=(M.to_3x3()@Vector((0,0,1))).normalized();r_=2*v.dot(n_)*n_-v;return c_+r_*((y-c_.y)/r_.y)
ma_,mb_=mirror(P0,T_ph1+.5),mirror(LM_,T_ph1+.5);x_=(ma_-mb_).normalized();mid=(ma_+mb_)/2;z_=(mid-Vector((.03,10.22,.745))).normalized();z_=(z_-x_*z_.dot(x_)).normalized();y_=z_.cross(x_)
ld=D.lights.new('屏上反光','AREA');ld.shape='RECTANGLE';ld.size=(ma_-mb_).length+.55;ld.size_y=.011;ld.color=(.86,.95,.93);ST_L=link(D.objects.new('屏上反光',ld));ST_L.matrix_world=Matrix.Translation(mid)@Matrix((x_,y_,z_)).transposed().to_4x4()
lc_=D.collections.new('只照手机')
for o in[*ET_.children_recursive,*EW_.children_recursive,bg,LK]:
    if o.type=='MESH' and any(k in o.name for k in('玻璃','屏','膜','面板','黑圈','镜片')) and '镜头' not in o.name:lc_.objects.link(o)
ST_L.light_linking.receiver_collection=lc_

KC=mesh('反光黑卡',[(-.75,-.22,0),(.75,-.22,0),(.75,.22,0),(-.75,.22,0)],[(0,1,2,3)],mat('卡_黑',(0,0,0),1.));KC.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=0.
KC.visible_camera=KC.visible_diffuse=KC.visible_shadow=KC.visible_transmission=KC.visible_volume_scatter=False
for t,x,hid in((0,-1.7,True),(14.4,-1.7,True),(14.43,-1.7,False),(15.4,.05,False)):
    KC.location=(x,10.96,1.555);KC.keyframe_insert('location',frame=fr(t));KC.hide_render=hid;KC.keyframe_insert('hide_render',frame=fr(t))
KC.hide_render=True;KC.keyframe_insert('hide_render',frame=math.floor(cut)+1)
ST_L.visible_camera=False;ST_L.visible_diffuse=False;ST_L.visible_volume_scatter=False
for t,v in((0,0.),(14.5,0.),(15.8,1.),(T_dive+.2,1.),(T_dive+.9,0.)):ld.energy=.275*v;ld.keyframe_insert('energy',frame=fr(t))

tb=O['桌板'];tp=sorted([(p.x,p.y) for p in(tb.matrix_world@v.co for v in tb.data.vertices) if p.z>.73 and p.y<10.2]);tp=np.array(tp);xs=np.linspace(tp[0,0],tp[-1,0],1100);ks_=[(a,(b_,)) for a,b_ in tp];ys=np.array([path(ks_,a)[0] for a in xs])
nx_,ny_=np.gradient(ys),-np.gradient(xs);l_=np.hypot(nx_,ny_);nx_/=l_;ny_/=l_;arc_=np.r_[0,np.cumsum(np.hypot(np.diff(xs),np.diff(ys)))]
PF=np.array([(-.0125,.73506),(-.006,.73495),(0.,.7342),(.005,.7326),(.0095,.7300),(.0135,.7262),(.0165,.7212),(.0185,.7150),(.0195,.7075),(.0190,.6990),(.0172,.6900),(.0140,.6800),(.0100,.6690),(.0050,.6560)]);rg_=np.random.default_rng(9);V=[];nk=len(PF)
gr=[sum(a_*np.sin(arc_*w_+p_) for a_,w_,p_ in zip((.0016,.0011,.0007,.0004),rg_.uniform(18,220,4),rg_.uniform(0,6.28,4))) for _ in range(nk)]
for k,(o_,z_) in enumerate(PF):
    g_=min(1.,max(0.,(k-2)/4));off=o_+g_*(.6*gr[max(0,k-1)]+.6*gr[k]);V.append(np.c_[xs+nx_*off,ys+ny_*off,np.full_like(xs,z_)+g_*.0006*np.sin(arc_*61+k)])
n_=len(xs);V=np.concatenate(V);F=[(k*n_+i,k*n_+i+1,(k+1)*n_+i+1,(k+1)*n_+i) for k in range(nk-1) for i in range(n_-1)]
em_=mat('水_桌沿木',(.08,.025,.010),.34,coat=.30);nt=em_.node_tree;b=nt.nodes['Principled BSDF'];b.inputs['Coat Roughness'].default_value=.16;uv_=nt.nodes.new('ShaderNodeTexCoord');mp=nt.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(9,1,170);nt.links.new(uv_.outputs['Object'],mp.inputs[0]);no=nt.nodes.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=1.;no.inputs['Detail'].default_value=6;no.inputs['Distortion'].default_value=.6;nt.links.new(mp.outputs[0],no.inputs[0])
cr=nt.nodes.new('ShaderNodeValToRGB');nt.links.new(no.outputs[0],cr.inputs[0]);nt.links.new(cr.outputs[0],b.inputs['Base Color']);cr.color_ramp.elements[0].position=.36;cr.color_ramp.elements[0].color=(.018,.0055,.003,1);cr.color_ramp.elements[1].position=.66;cr.color_ramp.elements[1].color=(.17,.050,.020,1)
bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.5;bp.inputs['Distance'].default_value=.0012;nt.links.new(no.outputs[0],bp.inputs['Height']);nt.links.new(bp.outputs[0],b.inputs['Normal'])
EDG=mesh('桌沿老木',V.tolist(),F,D.materials['扫描_桌面']);EDG.data.materials.append(em_);EDG.data.polygons.foreach_set('material_index',[0 if i<2*(n_-1) else 1 for i in range(len(F))])
if sum(p.normal.z for p in EDG.data.polygons)<0:EDG.data.flip_normals()
ld=D.lights.new('桌沿边光','AREA');ld.shape='RECTANGLE';ld.size=1.1;ld.size_y=.22;ld.energy=3.;ld.color=(1.,.74,.48);o=link(D.objects.new('桌沿边光',ld));o.location=(-2.3,9.10,1.12);o.rotation_euler=(o.location-Vector((.2,9.76,.73))).to_track_quat('Z','Y').to_euler();o.visible_camera=False;o.visible_volume_scatter=False
lc_=D.collections.new('只照桌沿');lc_.objects.link(EDG);o.light_linking.receiver_collection=lc_

bz=[o for o in S.objects if o.name.startswith('皮筋')]
for o in bz:o.scale.z=.35
for o in S.objects:
    if o.name.startswith('杯底印') and len(o.data.vertices):
        q=sum((v.co for v in o.data.vertices),Vector())/len(o.data.vertices)
        if any(math.hypot(q.x-b.location.x,q.y-b.location.y)<.065 for b in bz):o.hide_render=o.hide_viewport=True

def root(o):
    while o.parent:o=o.parent
    return o
def vis(o,a):
    for fr,v in((0,not a),(math.floor(cut)+1,a)):o.hide_render=v;o.keyframe_insert('hide_render',frame=fr)
C.view_layer.update()
for o in list(S.objects):
    if o.type in('EMPTY','CAMERA') : continue
    far=root(o).matrix_world.translation.x>30 or (False) or o.name.startswith('廊_')
    if far: vis(o,False)
    elif o.type=='LIGHT' or (o.type=='MESH' and not o.hide_render) or o.type=='FONT':
        if o.animation_data and any(fc.data_path=='hide_render' for fc in fcs(o)): continue
        vis(o,True)
for o in S.objects:
    if o.name in('廊_黑房','廊_桌'):
        for f,v in((1,True),(math.floor(cut)+1,False)):o.hide_viewport=v;o.keyframe_insert('hide_viewport',frame=f)
p02.subs('12-52',co)
