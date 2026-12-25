import sys,os; R=R_=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0,R+'/cluster/lib'); from h19 import *
import bmesh
import numpy as np
S=begin('19-06');switch(19,'内');H_=heroes(hearse=(0,.73,0,180));HP=H_['hearse']
D=bpy.data;O=D.objects;
for n in('停车场','警车','门外东西','南门'):D.collections[n].hide_render=True
HR=HP['HEARSE_ROOT'];HR['tail']=.8;HR['salt']=.22;HR['wet']=.35;HR['dust']=.15;HR['wear']=.55
for n in('MIRROR_FL','MIRROR_FL_arm','MIRROR_FL_glass','MIRROR_FR','MIRROR_FR_arm','MIRROR_FR_glass'):HP[n].hide_render=HP[n].hide_viewport=True
rnd=random.Random(1906);N=lambda *p:noise.noise(Vector(p))
link=lambda o:S.collection.objects.link(o)
def mu(a,b,t):t=max(0,min(1,(t-a)/(b-a)));return t*t*(3-2*t)

flag=mesh('FLAG',[(4.6,-7,-.1),(4.6,4.4,-.1),(4.6,4.4,3.3),(4.6,-7,3.3)],[(0,1,2,3)],mat('旗黑',(.004,.004,.005),1))
for k in('camera','diffuse','shadow','transmission','volume_scatter'):setattr(flag,'visible_'+k,False)
dg=bpy.context.evaluated_depsgraph_get()
def surf(y,z):
    """render script"""
    b=None
    for n in('DOOR_FL_panel','DOOR_RL_panel','BODY_shell','FENDER_L'):
        o=HP[n];M=o.matrix_world;I=M.inverted();h,l,nn,i=o.ray_cast(I@Vector((3,y,z)),I.to_3x3()@Vector((-1,0,0)))
        if h:
            p=M@l
            if b is None or p.x>b[0].x:b=(p,(M.to_3x3()@nn).normalized())
    return b

h0=surf(-.615,1.100);STUB=h0[0].copy();NX_=Vector((.94,.10,.33)).normalized();UY=(Vector((0,1,0))-NX_*NX_.y).normalized();UZ=NX_.cross(UY)*-1
if UZ.z<0:UZ=-UZ
sp_=lambda a,r1,r2,h:STUB+UY*(math.cos(a)*r1)+UZ*(math.sin(a)*r2)+NX_*h
pl=mat('镜座塑料',(.013,.013,.014),.46,bump=.35,scale=260);nt=pl.node_tree;b=nt.nodes['Principled BSDF'];at=nt.nodes.new('ShaderNodeAttribute');at.attribute_name='rim';mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.inputs[6].default_value=(.013,.013,.014,1);mx.inputs[7].default_value=(.13,.13,.135,1);nt.links.new(at.outputs['Fac'],mx.inputs[0]);nt.links.new(mx.outputs[2],b.inputs['Base Color'])

n=96;V=[];rows=((1.05,-.012),(1.04,.003),(1.,.0075),(.93,.0105),(.60,.0125),(.45,.0130))
for k_,h_ in rows:
    for i in range(n):
        a=i/n*6.2832;q=(abs(math.cos(a))**3+abs(math.sin(a))**3)**(-1/3);V.append(sp_(a,.064*q*k_,.033*q*k_,h_))
o=mesh('镜座',V,[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(len(rows)-1) for i in range(n)],pl,smooth=True);o.data.attributes.new('rim','FLOAT','POINT')

n=150;nr=16;V=[];rim=[];q0=random.Random(41);sh=[(q0.uniform(0,6.28),q0.uniform(.10,.30),q0.uniform(.008,.026)) for _ in range(9)]
for k in range(nr+1):
    for i in range(n):
        a=i/n*6.2832;H=.016+.010*N(math.cos(a)*1.4,math.sin(a)*1.4,1)+.004*N(math.cos(a)*9,math.sin(a)*9,2)+.0016*N(i*.9,3,2)
        for c0,w0,h0_ in sh:
            d_=abs((a-c0+math.pi)%(2*math.pi)-math.pi)
            if d_<w0:H+=h0_*(1-d_/w0)
        H+=.012*max(0,-math.cos(a));t=k/nr;h_=.010+t*H;fl_=1+.10*t+(.10*N(math.cos(a)*3,math.sin(a)*3,7)*t*t);V.append(sp_(a,.0285*fl_,.0165*fl_,h_)+Vector((.0004*N(i*.7,k*.8,1),0,0)));rim.append(max(0,(t*H-(H-.0032))/.0032))
o=mesh('镜臂壳',V,[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(nr) for i in range(n)],pl,smooth=True);o.data.attributes.new('rim','FLOAT','POINT').data.foreach_set('value',rim);sd=o.modifiers.new('壁厚','SOLIDIFY');sd.thickness=.0026;sd.offset=-1

zn=mat('锌合金断面',(.42,.42,.43),.45,.9,bump=1.,scale=420);al=mat('锌合金',(.16,.16,.165),.55,.8,bump=.3,scale=120);n=40;V=[]
for k,(r_,h_) in enumerate(((.0115,.006),(.0110,.020),(.0104,.027))):
    for i in range(n):a=i/n*6.2832;V.append(sp_(a,r_*1.35,r_*.8,h_+(.0045*N(math.cos(a)*2,math.sin(a)*2,5) if k==2 else 0))+UY*.004)
mesh('支架',V,[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(2) for i in range(n)],al,smooth=True)
V=[];m_=9
for j in range(m_+1):
    for i in range(n):a=i/n*6.2832;r_=.0104*(1-j/m_);V.append(sp_(a,r_*1.35,r_*.8,.027+(.0045*N(math.cos(a)*2*(1-j/m_),math.sin(a)*2*(1-j/m_),5))+(.0022*N(i*1.7,j*2.3,9) if j else 0))+UY*.004)
mesh('支架断面',V,[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(m_) for i in range(n)],zn)
for a in(.2,3.0):
    o=lathe('镜座螺丝',[(.0001,.0022),(.0030,.0020),(.0036,.0012),(.0037,0)],al,sp_(a,.050,.018,.0118),24);o.rotation_mode='QUATERNION';o.rotation_quaternion=NX_.to_track_quat('Z','Y')

def wireat(pts,r_,m__,sway):
    cu=D.curves.new('断线','CURVE');cu.dimensions='3D';cu.bevel_depth=r_;cu.bevel_resolution=4;cu.resolution_u=16;sp=cu.splines.new('BEZIER');sp.bezier_points.add(len(pts)-1)
    for i,p in enumerate(pts):b=sp.bezier_points[i];b.co=p;b.handle_left_type=b.handle_right_type='AUTO'
    cu.materials.append(m__);o=D.objects.new('断线',cu);link(o);o.location=sp_(3.6,.006,.006,.022)
    for f in range(1,481,8):
        w=1.6*math.exp(-((f-112)/30)**2)+.35;o.rotation_euler=(.045*w*math.sin(f*.13+sway),.04*w*math.sin(f*.10+sway*2),0);o.keyframe_insert('rotation_euler',frame=f)
    return o
cop_=mat('铜丝',(.72,.32,.13),.3,1.)
for k,(col,dy,ln) in enumerate((((.20,.012,.010),-.006,.074),((.012,.022,.13),.003,.056),((.26,.20,.03),.010,.088),((.012,.012,.012),.001,.040))):
    P_=[Vector((-.010,0,0)),Vector((.020,dy*.6,-.002)),Vector((.034+.003*k,dy*1.5,-.022)),Vector((.032+.004*k,dy*2.6,-ln)),Vector((.028+.005*k,dy*3.2,-ln-.014))]
    wireat(P_,.00115 if k<3 else .0030,mat('线皮',col,.42,bump=.2,scale=300),k)
    if k<3:
        for q_ in range(5):e1=P_[-1];wireat([e1,e1+Vector((q0.uniform(-.0015,.0015),q0.uniform(-.0015,.0015),-.0035)),e1+Vector((q0.uniform(-.004,.004),q0.uniform(-.004,.004),-.0075))],.00016,cop_,k)

def half(n,cutx,sd,mt2=None):
    src=HP[n];me=src.data.copy();me.transform(src.matrix_world);bm=bmesh.new();bm.from_mesh(me);bmesh.ops.triangulate(bm,faces=bm.faces[:])
    crack=lambda v:v.co.x-cutx-.022*N(v.co.z*16,v.co.y*13,sd)-.007*N(v.co.z*70,v.co.y*60,sd+3)
    es=[e for e in bm.edges if crack(e.verts[0])*crack(e.verts[1])<0]
    for _ in range(3):
        es=[e for e in bm.edges if crack(e.verts[0])*crack(e.verts[1])<0 and e.calc_length()>.0025]
        if es:bmesh.ops.subdivide_edges(bm,edges=es,cuts=1);bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if crack(v)<0],context='VERTS');bm.verts.ensure_lookup_table();rim=[max(0,1-crack(v)/.004) for v in bm.verts];bm.to_mesh(me);bm.free()
    me.transform(Matrix.Translation((-cutx,.622,-1.206)));me.transform(Matrix.Rotation(math.radians(90),4,'Y'));me.transform(Matrix.Rotation(math.radians(62),4,'Z'))
    o=D.objects.new('吊着的'+n,me);link(o);o.data.attributes.new('rim','FLOAT','POINT').data.foreach_set('value',rim)
    if mt2:o.data.materials.append(mt2);sd_=o.modifiers.new('壁厚','SOLIDIFY');sd_.thickness=.0024;sd_.offset=-1;sd_.material_offset=1;sd_.material_offset_rim=1
    return o
HANG=O.new('吊线',None);link(HANG);HANG.location=sp_(3.6,.006,.006,.022);PIV=HANG.location
cb=wireat([Vector((-.012,0,0)),Vector((.022,.004,.002)),Vector((.052,.006,-.022)),Vector((.078,.004,-.070)),Vector((.080,.002,-.118)),Vector((.078,0,-.160))],.0034,mat('线皮',(.012,.012,.012),.5,bump=.3,scale=300),9);cb.animation_data_clear();cb.location=(0,0,0);cb.rotation_euler=(0,0,0);cb.parent=HANG
for o in(half('MIRROR_FL',1.025,4,pl),half('MIRROR_FL_glass',1.040,11)):o.parent=HANG;o.location=(.078,0,-.122)
for f in range(1,481,4):
    HANG.rotation_euler=(.050*math.sin(f*.105)+.018*math.sin(f*.19+1),.012*math.sin(f*.083+.6),.10*math.sin(f*.061));HANG.keyframe_insert('rotation_euler',frame=f)

def drag(name,c0,c1,rough,metal,bump,k=(1,3.,210.)):
    """render script"""
    m=mat(name,c0,rough,metal);nt=m.node_tree;b=nt.nodes['Principled BSDF'];L=nt.links.new;nn=nt.nodes.new
    ge=nn('ShaderNodeNewGeometry');mp=nn('ShaderNodeMapping');mp.inputs['Scale'].default_value=k;L(ge.outputs['Position'],mp.inputs[0]);n1=nn('ShaderNodeTexNoise');n1.inputs['Scale'].default_value=1.;n1.inputs['Detail'].default_value=9;n1.inputs['Roughness'].default_value=.72;L(mp.outputs[0],n1.inputs['Vector'])
    cr=nn('ShaderNodeValToRGB');e=cr.color_ramp.elements;e[0].position=.36;e[0].color=(*c1,1);e[1].position=.62;e[1].color=(*c0,1);L(n1.outputs[0],cr.inputs[0]);L(cr.outputs[0],b.inputs['Base Color'])
    mr=nn('ShaderNodeMapRange');mr.inputs[3].default_value=min(1,rough+.25);mr.inputs[4].default_value=max(.12,rough-.16);L(n1.outputs[0],mr.inputs[0]);L(mr.outputs[0],b.inputs['Roughness'])
    bp=nn('ShaderNodeBump');bp.inputs['Strength'].default_value=bump;bp.inputs['Distance'].default_value=.0012;L(n1.outputs[0],bp.inputs['Height']);L(bp.outputs[0],b.inputs['Normal']);return m
primer=drag('底漆',(.105,.100,.092),(.022,.021,.020),.82,0.,.7);steel=drag('铁皮',(.60,.585,.55),(.16,.145,.13),.36,1.,.9);rust=drag('锈点',(.11,.036,.012),(.035,.014,.007),.9,0.,.6,(1,9.,60.))
Y0,Y1=-.585,3.42
def zc(y):t=(y-Y0)/(Y1-Y0);return 1.052-.050*mu(0,.13,t)+.007*math.sin(y*3.1)+.005*N(y*5,3,1)+.012*mu(.7,1,t)
def env(y):t=(y-Y0)/(Y1-Y0);return mu(0,.05,t)*(1-mu(.8,1,t)*.93)
def band(name,mt,off,wid,cz=lambda y:0,step=.006,lift=.0009,gap=-9):
    V=[];F=[];pr=None;y=Y0
    while y<Y1:
        w=wid(y)*env(y);c=zc(y)+off+cz(y)
        if w<=.0002:pr=None;y+=step;continue
        r=[]
        for j in range(3):
            z=c+(j-1)*w+.0014*N(y*190,j*7,off*50);h=surf(y,z)
            if not h:break
            r.append(len(V));V.append(h[0]+h[1]*lift)
        if len(r)<3 or V[r[0]].x>1.0:pr=None;y+=step;continue
        if pr and abs(V[pr[0]].x-V[r[0]].x)<.012:F+=[(pr[j],pr[j+1],r[j+1],r[j]) for j in(0,1)]
        pr=r;y+=step
    return mesh(name,V,F,mt)
band('刮_底漆',primer,0,lambda y:.0125+.0035*N(y*3,1,0)+.0022*N(y*38,1,5)+.0022*N(y*150,1,9))
band('刮_铁皮',steel,.002,lambda y:.0052+.0042*N(y*2.6,9,0)+.0020*N(y*45,2,5)+.0018*N(y*170,2,7),lift=.0016)
band('刮_锈',rust,-.006,lambda y:-.0035+.010*N(y*23,4,2),lift=.0021)
for k,(o_,w) in enumerate(((.036,.0016),(.047,.0009),(-.031,.0017),(-.040,.001),(-.056,.0008),(.062,.0007))):
    band(f'刮_细{k}',steel if k%2 else primer,o_,lambda y,k=k,w=w:w*(1.1+2.2*N(y*4,k*9,3)),cz=lambda y,k=k:.012*N(y*1.7,k*5,1),lift=.0012)
for k in range(11):
    band(f'刮_丝{k}',steel if k%3 else primer,(k-5)*.0036+.0006*N(k*3.3,1,1),lambda y,k=k:.0002+.0016*N(y*2.2,k*5.1,8)+.0004*N(y*60,k,2),lift=.0013+.0001*(k%4))
flV=[];flF=[]
for i in range(620):
    y=rnd.uniform(Y0+.02,Y1-.25);sd=rnd.choice((-1,1));h=surf(y,zc(y)+sd*(.0125+.003*N(y*3,1,0))*env(y))
    if not h or h[0].x>1:continue
    a=rnd.uniform(.0022,.0075)*(1.5 if rnd.random()<.12 else 1);w=a*rnd.uniform(.5,1.3);curl=rnd.uniform(.7,1.7);al=Vector((0,1,0));up=h[1].cross(al).normalized();up=up if up.z*sd>0 else -up;c=h[0]+h[1]*.0012;b0=len(flV);sk=rnd.uniform(-.4,.4)*a;an=.25
    for j in range(4):
        t=j/3;hw=w*(1-.55*t)*.5;flV+=[c-al*(hw+sk*t),c+al*(hw-sk*t)];c=c+(up*math.cos(an)+h[1]*math.sin(an))*(a/3);an+=curl*.55
    flF+=[(b0+2*j,b0+2*j+1,b0+2*j+3,b0+2*j+2) for j in range(3)]
mesh('翘漆皮',flV,flF,mat('漆皮',(.03,.029,.028),.32,coat=.4))

for pm in [m for m in D.materials if m.name.startswith('H_paint')]:
    nt=pm.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');nn=nt.nodes.new;L=nt.links.new;old_=b.inputs['Base Color']
    def mm(op,a,bb,clamp=False):
        q_=nn('ShaderNodeMath');q_.operation=op;q_.use_clamp=clamp
        for i,v in enumerate((a,bb)):
            if isinstance(v,(int,float)):q_.inputs[i].default_value=v
            else:L(v,q_.inputs[i])
        return q_.outputs[0]
    def rmp(x,a,c,d0=0.,d1=1.):
        q_=nn('ShaderNodeMapRange');q_.interpolation_type='SMOOTHSTEP';L(x,q_.inputs[0])
        for i,v in enumerate((a,c,d0,d1)):q_.inputs[i+1].default_value=v
        return q_.outputs[0]
    def noi(scale,st,det=5,dis=0.):
        mp=nn('ShaderNodeMapping');mp.inputs['Scale'].default_value=st;L(ge.outputs['Position'],mp.inputs[0]);q_=nn('ShaderNodeTexNoise');q_.inputs['Scale'].default_value=scale;q_.inputs['Detail'].default_value=det;q_.inputs['Distortion'].default_value=dis;L(mp.outputs[0],q_.inputs['Vector']);return q_.outputs[0]
    ge=nn('ShaderNodeNewGeometry');sx=nn('ShaderNodeSeparateXYZ');L(ge.outputs['Position'],sx.inputs[0]);Z_=sx.outputs[2];Yy=sx.outputs[1]

    dz=mm('MULTIPLY',mm('SUBTRACT',Z_,1.004),1/.030);side=mm('MULTIPLY',rmp(sx.outputs[0],.82,.86),rmp(Yy,-.75,-.55));dent=mm('MULTIPLY',mm('POWER',2.718,mm('MULTIPLY',mm('MULTIPLY',dz,dz),-1.)),mm('ADD',.35,noi(4.5,(1,1,.5),3)));wob=noi(2.2,(1,1,1.4),2)
    bp=nn('ShaderNodeBump');bp.inputs['Strength'].default_value=1.;bp.inputs['Distance'].default_value=.0030;L(mm('MULTIPLY',side,mm('ADD',mm('MULTIPLY',dent,-1.),mm('MULTIPLY',wob,.05))),bp.inputs['Height'])
    if b.inputs['Normal'].is_linked:L(b.inputs['Normal'].links[0].from_socket,bp.inputs['Normal'])
    L(bp.outputs[0],b.inputs['Normal'])

sV=[];sF=[]
for i in range(1500):
    y=rnd.uniform(-1,3.5);z=.45+.5*rnd.random()**2.2;h=surf(y,z)
    if not h:continue
    a=rnd.uniform(.0008,.0028);t=h[1].cross(Vector((0,1,0))).normalized();b0=len(sV)
    sV+=[h[0]+h[1]*.0008+(Vector((0,1,0))*math.cos(k*1.047)+t*math.sin(k*1.047)*rnd.uniform(1,1.5))*a for k in range(6)];sF.append(tuple(range(b0,b0+6)))
mesh('盐点',sV,sF,mat('盐',(.30,.29,.27),.95))

_G={};_W19={}
def measure(ch,fname):
    """render script"""
    k=(ch,fname)
    if k not in _W19:
        def m(s):
            c=D.curves.new('_m','FONT');c.body=s;c.font=T.font(fname);c.size=1;o=D.objects.new('_m',c);me=D.meshes.new_from_object(o);x=[v.co.x for v in me.vertices];D.objects.remove(o);D.curves.remove(c);D.meshes.remove(me);return max(x)-min(x)
        _W19[k]=max(.05,m('H'+ch+'H')-m('HH'))*(1.08 if ord(ch)>=0x2E80 else 1.03)
    return _W19[k]
T._advance=measure
def glyph(ch,fn,extr,off,bev):
    k=(ch,fn,extr,off)
    if k not in _G:
        c=D.curves.new('g','FONT');c.body=ch;c.font=T.font(fn);c.size=1;c.extrude=extr;c.offset=off;c.bevel_depth=bev;c.bevel_resolution=1;c.resolution_u=5;c.align_x='CENTER'
        o=D.objects.new('g',c);me=D.meshes.new_from_object(o);D.objects.remove(o);D.curves.remove(c);_G[k]=me
    return _G[k]
def tube(name,pts,r,mt,cyc=False):
    cu=D.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=r;cu.bevel_resolution=4;sp=cu.splines.new('BEZIER');sp.bezier_points.add(len(pts)-1);sp.use_cyclic_u=cyc
    for i,p in enumerate(pts):b=sp.bezier_points[i];b.co=p;b.handle_left_type=b.handle_right_type='AUTO'
    cu.materials.append(mt);o=D.objects.new(name,cu);link(o);return o

sys.path.insert(0,R_+'/cluster/props');import puffer_jacket as PJ
HID=sec(5.15);BACK=sec(15.12);JK=PJ.make(loc=(1.66,4.42,0),rot=math.radians(108))
PJ.key(JK,'phone_glow',[(1,1.)]);PJ.douse(JK,HID)
PJ.key(JK,'phone_drop',[(BACK-10,1),(BACK+6,.15)]);PJ.key(JK,'sway',[(BACK-10,.12),(BACK,.30),(BACK+14,.05)])
PJ.key(JK,'phone_glow',[(BACK-1,0),(BACK+2,.40),(BACK+8,.32),(BACK+18,1.2),(480,1.2)])

sys.path.insert(0,R_+'/cluster/props');import wool_coat as WC
if not hasattr(WC,'bmesh'):WC.bmesh=bmesh
bf_=set(D.objects)
try:COAT=WC.make(pose='cart',loc=(.9,6.3,0),fuzz=.7,wet=1.)
except Exception as e_:
    for o in set(D.objects)-bf_:D.objects.remove(o)
    COAT=None;print('!!!! 19-06 大衣没接上：',repr(e_))

PC=Vector((2.70,6.04,.735));TILT=math.radians(14);YAW=math.pi+.10
PM=Matrix.Translation(PC)@Matrix.Rotation(YAW,4,'Z')@Matrix.Rotation(TILT,4,'X')
PW,PH_=.205,.270
def onpad(o):o.matrix_world=PM@o.matrix_basis;return o
paper=mat('纸',(.80,.79,.75),.85,bump=.12,scale=500);nt=paper.node_tree;b=nt.nodes['Principled BSDF'];tl=nt.nodes.new('ShaderNodeBsdfTranslucent');tl.inputs[0].default_value=(.8,.78,.70,1);mx=nt.nodes.new('ShaderNodeMixShader');mx.inputs[0].default_value=.22
nt.links.new(b.outputs[0],mx.inputs[1]);nt.links.new(tl.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],nt.nodes['Material Output'].inputs[0])
blue=mat('格线蓝',(.22,.42,.68),.8);redl=mat('边线红',(.70,.16,.15),.8);ink=mat('圆珠笔',(.012,.018,.10),.6)
hb=mat('硬纸板',(.17,.085,.035),.7,bump=.5,scale=120);chrome=mat('夹子铁',(.62,.62,.60),.28,1.,bump=.15,scale=80)
bw=PH_+.075
onpad(box('夹板',(0,.018,-.012),(PW+.030,bw,.004),hb,.0018))
for i in range(14):
    onpad(box('纸摞',(rnd.uniform(-.0008,.0008),rnd.uniform(-.001,.001),-.0098+i*.0006),(PW,PH_,.0005),paper,0))
def ruled(yy):return [y for y in yy]
LN=[PH_/2-.034-.0142*i for i in range(17)]
def pagegeo(textrows=()):
    """render script"""
    V=[];F=[];Mx=[];nx,ny=14,60
    for i in range(ny+1):
        for j in range(nx+1):V.append((-PW/2+PW*j/nx,PH_/2-PH_*i/ny,0.))
    F=[(i*(nx+1)+j,(i+1)*(nx+1)+j,(i+1)*(nx+1)+j+1,i*(nx+1)+j+1) for i in range(ny) for j in range(nx)];Mx=[0]*len(F)
    def strip(x0,x1,y0,y1,n,m,h,vert):
        k=len(V)
        for i in range(n+1):
            t=i/n
            if vert:V.extend([(x0,y0+(y1-y0)*t,h),(x1,y0+(y1-y0)*t,h)])
            else:V.extend([(x0+(x1-x0)*t,y0,h),(x0+(x1-x0)*t,y1,h)])
        for i in range(n):F.append((k+2*i,k+2*i+1,k+2*i+3,k+2*i+2));Mx.append(m)
    for y in LN:strip(-PW/2,PW/2,y-.00028,y+.00028,14,1,.00022,False)
    strip(-PW/2+.026,-PW/2+.0265,PH_/2,-PH_/2,60,2,.00026,True)
    for txt,fn,h,x,li in textrows:
        for ch in txt:
            f2=T._font_for(ch,fn);w=T._advance(ch,f2)*h
            if not ch.isspace():
                g=glyph(ch,f2,0,.004,0);k=len(V);V.extend([(x+w/2+v.co.x*h,LN[li]+.0022+v.co.y*h+.0006*N(x*300,li,1),.0004) for v in g.vertices]);
                for p in g.polygons:F.append(tuple(k+i for i in p.vertices));Mx.append(3)
            x+=w
    return V,F,Mx
def pageobj(name,geo):
    o=mesh(name,geo[0],geo[1],None)
    for m in(paper,blue,redl,ink):o.data.materials.append(m)
    o.data.polygons.foreach_set('material_index',geo[2]);return o
blank=onpad(pageobj('白页',pagegeo()));
for v in blank.data.vertices:v.co.z+=.0004*N(v.co.x*14,v.co.y*12,5)-.0011
PR,HW='NotoSerifSC-Bold.otf','LiuJianMaoCao-Regular.ttf';X0=-PW/2+.031
form=[('Interview',1),('Time',3),('Vehicle',5),('Mirrors',7),('Sides',9),('Driver',11),('Age',13)];hand=[('Fish / Kessler',1),('3:02 AM',3),('Hearse, black',5),('both gone',7),('both scraped',9)]
geo=pagegeo([(a+':',PR,.0125,X0,l) for a,l in form]+[(a,HW,.0205,X0+.062,l) for a,l in hand])

for cx,cy,rr in((X0+.066,LN[11]+.0035,.0011),(X0+.0685,LN[11]+.0028,.0006)):
    k0=len(geo[0]);geo[0].extend([(cx+rr*math.cos(a*.785)*(1+.25*N(a,1,2)),cy+rr*math.sin(a*.785),.0004) for a in range(8)]);geo[1].append(tuple(range(k0,k0+8)));geo[2].append(3)
page=onpad(pageobj('翻的一页',geo));page.shape_key_add(name='B')
for v in page.data.shape_keys.key_blocks['B'].data:v.co.z+=.0007*(1+N(v.co.x*13,v.co.y*11,3))
F0=sec(14.52);F1=sec(14.92);base=geo[0]
def bend(u):
    """render script"""
    n=80;ds=PH_/n;Y=[];y,z_=PH_/2,.0012;Y.append((y,z_,0.))
    for i in range(1,n+1):
        s=i/n;t=u*1.75-.75*(1-s)**1.2*(1-mu(.78,1,u));t=max(0,min(1,t)) if u<1 else 1
        th=(math.pi+TILT*.92*mu(.15,.4,s))*mu(0,1,t)-.35*math.sin(math.pi*u)*math.sin(math.pi*s)*mu(.45,.8,u)
        y+=-math.cos(th)*ds;z_+=math.sin(th)*ds;Y.append((y,z_,th))
    return Y
n=F1-F0+1;keys=[];B0=np.array(base);xb,yb,h_b=B0.T;qb=np.clip((PH_/2-yb)/PH_*80,0,80);ai=np.minimum(79,qb.astype(int));tb=qb-ai
for f in range(n):
    u=(f/(n-1))**1.5 if f<n-1 else 1.;Y=np.array(bend(u));k=page.shape_key_add(name=f'f{f}');keys.append(k);C_=Y[ai]*(1-tb)[:,None]+Y[ai+1]*tb[:,None];yy,zz,th=C_.T
    sk=.010*math.sin(math.pi*u)*(qb/80)*xb/PW
    rip=.0025*math.sin(math.pi*u)*np.sin(qb*.12+xb*30)
    k.data.foreach_set('co',np.stack([xb+sk*.5,yy+np.sin(th)*(h_b+rip)+sk,np.where(yy<PH_/2,np.maximum(zz,.0015),zz)+np.cos(th)*(h_b+rip)+sk],1).astype(np.float32).ravel())
page.data.shape_keys.use_relative=True
for i,k in enumerate(keys):
    for ff,v in((F0+i-1,0),(F0+i,1),(F0+i+1,0)):
        if i==n-1 and ff>F0+i:continue
        if ff>=0:k.value=v;k.keyframe_insert('value',frame=ff)
for fc in fcurves(page.data.shape_keys):
    for kp in fc.keyframe_points:kp.interpolation='LINEAR'

for i in range(15):
    a=[(-PW/2+.012+i*(PW-.024)/14,PH_/2-.006+.0085*math.cos(t*.7),-.0045+.0075*math.sin(t*.7)) for t in range(9)];onpad(tube('线圈',a,.0007,chrome,True))
onpad(box('夹子',(0,PH_/2+.030,-.004),(.10,.022,.010),chrome,.004));onpad(tube('夹子耳',[(-.045,PH_/2+.030,.001),(-.03,PH_/2+.046,.006),(.03,PH_/2+.046,.006),(.045,PH_/2+.030,.001)],.0022,chrome))
pen=lathe('圆珠笔',[(.0001,0),(.0008,.002),(.0032,.014),(.0038,.02),(.0038,.115),(.0030,.12),(.0022,.121),(.0022,.130),(.0001,.131)],mat('笔杆',(.02,.05,.22),.25,coat=.5));pr=O.new('笔根',None);link(pr);pr.matrix_world=PM;pen.parent=pr
pen.rotation_euler=(math.pi/2,0,.10);key(pen,'location',[(1,(PW/2+.007,.055,-.004)),(F1,(PW/2+.007,.055,-.004)),(F1+3,(PW/2+.010,.056,.009)),(F1+6,(PW/2+.013,.055,-.004)),(F1+9,(PW/2+.018,.054,.000)),(F1+13,(PW/2+.022,.053,-.006))])

crate=mat('鱼箱纸',(.34,.27,.19),.75,bump=.5,scale=35);wet=mat('鱼箱盖',(.30,.235,.165),.6,bump=.6,scale=22)
onpad(box('垫本子',(0,.14,-.052),(.19,.05,.066),hb,.004))

SC=('SC_carton','SC_carton_wet','SC_carton_flat','SC_rope_loose','SC_rope_coil','SC_gloves','SC_trashbag','SC_crate_fish','SC_crate_plastic_b','SC_broom','SC_stool_metal')
SRC={c.name.split('.')[0]:c.objects[0] for c in append('scan_19.blend',*SC)}
for k in SRC.values():k.hide_render=True
def put(n,x,y,z=0,rz=0.,s_=1.,rx=0.,ry=0.):
    o=SRC['SC_'+n].copy();link(o);o.hide_render=False;o.location=(x,y,z);o.rotation_mode='XYZ';o.rotation_euler=(rx,ry,rz);o.scale=[v*s_ for v in o.scale];return o
put('carton',2.73,5.98,.012,1.66);put('carton',2.75,5.99,.348,1.49)
put('carton_flat',3.15,5.45,.010,.6);put('carton_wet',3.38,6.15,.010,-.35);put('rope_loose',2.15,4.75,.012,.4);put('gloves',1.82,5.42,.012,2.2)
put('trashbag',.78,4.62,.008,.7);put('crate_fish',.62,5.02,.01,.25);put('crate_plastic_b',3.55,3.9,.01,.3);put('crate_plastic_b',3.52,3.92,.262,.12);put('carton_wet',3.62,3.95,.515,1.2,.9)
put('rope_coil',2.95,1.35,.012,1.1);put('carton_flat',1.35,-1.75,.012,.3);put('stool_metal',3.45,.55,.01,.4)
with D.libraries.load(ROOT+'/cluster/sets/scan_19.blend',link=False) as (a_,b_):b_.materials=['MAT_concrete_wet']
FX,FY,NX,NY=(.35,4.3),(-2.2,8.6),200,540
fl=mesh('湿地面',[(FX[0]+(FX[1]-FX[0])*i/NX,FY[0]+(FY[1]-FY[0])*j/NY,.009) for j in range(NY+1) for i in range(NX+1)],[(j*(NX+1)+i,j*(NX+1)+i+1,(j+1)*(NX+1)+i+1,(j+1)*(NX+1)+i) for j in range(NY) for i in range(NX)],b_.materials[0],smooth=True)

import look
for l in D.lights:
    if l.name.startswith('顶灯_') or l.name in('灵车右暖灯','鱼台暖灯'):l.energy*=.012
for n in S.world.node_tree.nodes:
    if n.type=='MIX':n.inputs[6].default_value=(.007,.009,.011,1);n.inputs[7].default_value=(.0015,.002,.0035,1)
for o in D.objects:
    for ms in o.material_slots:
        if ms.material and ms.material.name=='灯管_冷白':ms.link='OBJECT';ms.material=OFFT if 'OFFT' in globals() else globals().setdefault('OFFT',mat('灯管关了',(.35,.36,.36),.3))
S.view_settings.exposure=.45;S.view_settings.look='AgX - Medium High Contrast'

kl=light('大衣稳光','AREA',(1.75,7.75,1.9),9,(1,.78,.52),.30,at=(1.32,6.0,.70));kl.data.spread=math.radians(75);key(kl.data,'energy',[(1,0),(sec(7.9),0),(sec(8.7),9),(sec(9.8),9),(sec(11),2.2),(480,2.2)])
kr=light('大衣轮廓光','AREA',(-.2,5.0,2.5),5,(.80,.88,1),.4,at=(1.1,6.3,.85));kr.data.spread=math.radians(60);key(kr.data,'energy',[(1,0),(sec(7.9),0),(sec(8.7),5),(sec(9.8),5),(sec(11),1.5),(480,1.5)])
kp=light('本子侧光','AREA',(3.35,5.10,1.72),1.1,(1,.82,.58),.16,at=PC);kp.data.spread=math.radians(38);key(kp.data,'energy',[(1,0),(sec(12.2),0),(sec(13.7),1.1),(480,1.1)])
light('过道冷光','AREA',(2.2,-6.5,2.4),26,(.60,.76,1),.8,at=(1.4,3.,.4))

RT=[(0,(2.2,3.9,1.50),(1.2,2.6,1.65)),(.45,(2.0,3.7,1.46),(.90,2.25,1.22)),(.95,(1.75,3.05,1.36),(.93,1.85,1.03)),(1.5,(1.66,2.55,1.34),(.93,1.40,.99)),(1.95,(1.62,2.05,1.33),(.93,.88,1.00)),(2.25,(1.62,1.95,1.34),(.93,.98,1.01)),(2.8,(1.62,1.20,1.33),(.93,.12,1.00)),(3.25,(1.70,.75,1.36),(.92,-.38,1.03)),(3.6,(1.85,.42,1.40),(.955,-.60,1.075)),(4.35,(1.90,.40,1.41),(.955,-.60,1.075)),(4.7,(2.2,.42,1.44),(1.05,2.2,1.05)),(5.0,(2.5,.55,1.43),(1.62,4.34,.76)),(5.3,(2.80,.75,1.42),(1.60,4.34,.72)),(5.7,(3.10,1.90,1.36),(1.58,4.33,.74)),(6.1,(3.35,2.70,1.34),(1.58,4.33,.70)),(6.5,(3.50,3.15,1.28),(1.60,4.34,.68)),(7.0,(3.58,3.40,1.27),(1.68,4.40,.60)),(7.5,(3.60,3.45,1.24),(1.72,4.41,.55)),(8.1,(3.60,3.42,1.24),(1.72,4.41,.53)),(8.45,(3.60,3.35,1.25),(1.76,4.36,.36)),(9.0,(3.58,3.05,1.32),(1.68,4.38,.58)),(9.7,(3.56,2.70,1.38),(1.66,4.36,.66)),(10.2,(3.52,2.42,1.36),(1.74,4.24,.40)),(11.0,(3.55,2.4,1.33),(1.98,3.92,.04)),(11.9,(3.55,2.4,1.32),(2.02,3.80,0)),(12.4,(3.6,2.4,1.26),(2.04,3.55,0)),(12.95,(3.6,2.4,1.20),(2.10,3.36,0)),(13.15,(3.6,2.4,1.20),(1.98,3.42,0)),(13.35,(3.6,2.4,1.20),(2.20,3.32,0)),(13.55,(3.6,2.4,1.20),(2.09,3.38,0)),(16,(3.6,2.4,1.20),(2.09,3.38,0))]
from h19 import _cr
def still(K,k=1):
    o=[]
    for i,q in enumerate(K):
        same=lambda a,b:(Vector(a[k])-Vector(b[k])).length<1e-4
        if o and same(K[i-1],q) and q[0]-K[i-1][0]>.4:o+=[(K[i-1][0]+.12,*q[1:]),(q[0]-.12,*q[1:])]
        o.append(q)
    return o
RIG=O.new('手电',None);link(RIG);RIG.rotation_mode='QUATERNION'
b1=light('手电_芯','SPOT',(0,0,0),1,(1.,.95,.84),.010,angle=.20);b1.data.spot_blend=1.;b2=light('手电_边','SPOT',(0,0,0),1,(1.,.90,.74),.014,angle=.46);b2.data.spot_blend=.85
for o in(b1,b2):o.parent=RIG

def optic(o,kind):
    o.data.use_nodes=True;nt=o.data.node_tree;nt.nodes.clear();nn=nt.nodes.new;L=nt.links.new
    def lm(op,a,bb=0.):
        q_=nn('ShaderNodeMath');q_.operation=op
        for i,v in enumerate((a,bb)):
            if isinstance(v,(int,float)):q_.inputs[i].default_value=v
            else:L(v,q_.inputs[i])
        return q_.outputs[0]
    tc=nn('ShaderNodeTexCoord');sx=nn('ShaderNodeSeparateXYZ');L(tc.outputs['Normal'],sx.inputs[0])
    def nz(sc,det):q_=nn('ShaderNodeTexNoise');q_.inputs['Scale'].default_value=sc;q_.inputs['Detail'].default_value=det;L(tc.outputs['Normal'],q_.inputs['Vector']);return q_.outputs[0]
    rr=lm('DIVIDE',lm('SQRT',lm('ADD',lm('MULTIPLY',sx.outputs[0],sx.outputs[0]),lm('MULTIPLY',sx.outputs[1],sx.outputs[1]))),lm('MAXIMUM',lm('ABSOLUTE',sx.outputs[2]),.01))
    rr=lm('ADD',rr,lm('MULTIPLY',lm('SUBTRACT',nz(11,3),.5),.055))
    def ring(c0,w_):d_=lm('DIVIDE',lm('SUBTRACT',rr,c0),w_);return lm('POWER',2.718,lm('MULTIPLY',lm('MULTIPLY',d_,d_),-1.))
    dust=lm('SUBTRACT',1.,lm('MULTIPLY',lm('MINIMUM',lm('MULTIPLY',lm('MAXIMUM',lm('SUBTRACT',nz(70,2),.60),0.),9.),1.),.45))
    if kind=='芯':st=lm('ADD',lm('SUBTRACT',.85,lm('MULTIPLY',ring(0.,.034),.55)),lm('MULTIPLY',ring(.052,.016),.45))
    else:st=lm('ADD',lm('ADD',lm('MULTIPLY',ring(0.,.15),.75),lm('MULTIPLY',ring(.165,.022),.30)),.10)
    em=nn('ShaderNodeEmission');L(lm('MULTIPLY',st,dust),em.inputs['Strength']);L(em.outputs[0],nn('ShaderNodeOutputLight').inputs[0])
optic(b1,'芯');optic(b2,'边')
RT=still(RT,2);Ps=[(1+t*30,Vector(a)) for t,a,_ in RT];Pt=[(1+t*30,Vector(b_)) for t,_,b_ in RT]
STEP=[5.12,5.62]
for f in range(0,482):
    t=(f-1)/30;a=_cr(Ps,f);b_=_cr(Pt,f);lazy=.045*mu(.2,.8,t)*(1-mu(4.2,4.7,t))+.014+.022*mu(12.3,12.8,t)
    b_=b_+Vector((.0,N(t*1.3,2,1),N(t*1.5,7,1)))*lazy*2 if b_.z>.01 else b_+Vector((N(t*2.4,2,1),N(t*2.7,7,1),0))*lazy*2
    a=a+Vector((.012*N(t*1.1,3,4),.012*N(t*1.2,5,4),.02*N(t*.9,8,4)-.035*sum(math.exp(-((t-q_)/.05)**2) for q_ in STEP)))
    RIG.location=a;RIG.rotation_quaternion=(b_-a).to_track_quat('-Z','Y');RIG.keyframe_insert('location',frame=f);RIG.keyframe_insert('rotation_quaternion',frame=f)
for fc in fcurves(RIG):
    for k in fc.keyframe_points:k.interpolation='LINEAR'
OFF=sec(13.62)
def onoff(v):return[(1,v*.45),(sec(8.3),v*.45),(sec(10.2),v),(sec(13.12),v),(sec(13.12)+1,v*.35),(sec(13.12)+3,v),(OFF-5,v*.9),(OFF-4,v*.2),(OFF-2,v*.55),(OFF,0),(480,0)]
key(b1.data,'energy',onoff(620),'LINEAR');key(b2.data,'energy',onoff(330),'LINEAR')

RC=D.collections.new('勾边收光')
for o in list(JK.children_recursive)+[o for o in HP.values() if o.type=='MESH' and not o.hide_render]:RC.objects.link(o)
rim=light('勾边','AREA',(2.55,2.35,1.95),7,(.66,.80,1),.35,at=(1.45,4.2,.85));rim.light_linking.receiver_collection=RC;key(rim.data,'energy',[(1,0),(sec(9.4),0),(sec(11.),7),(480,7)])
look.haze(.014,box=((.2,-2.6,.01),(4.4,8.6,2.9)),color=(.95,.96,1),aniso=.45)

for nme,col,ph0 in(('红',(1,.05,.03),0),('蓝',(.04,.15,1),15)):
    l=light('扫_'+nme,'AREA',(3.9,10.5,2.8),1,col,1.2,at=(1.2,3.5,.8))
    for f in range(1+ph0-30,500,30):
        for d,v in((0,0),(3,5),(6,.8),(9,4.5),(13,0)):l.data.energy=v;l.data.keyframe_insert('energy',frame=f+d)

PW1=PM@Vector((X0+.05,LN[2],0))
camera([(0,(1.98,3.45,1.20)),(1.0,(1.86,2.65,1.12)),(2.0,(1.74,1.35,1.09)),(3.0,(1.67,-.05,1.10)),(3.7,(1.60,-1.02,1.13)),(4.4,(1.62,-1.28,1.13)),(5.3,(1.64,-.60,1.09)),(6.1,(1.62,.85,1.05)),(6.9,(1.62,2.05,1.01)),(7.6,(1.88,2.80,.90)),(8.3,(2.32,3.50,.84)),(9.2,(2.72,4.90,.98)),(10.1,(2.62,6.52,1.09)),(11.0,(2.40,7.58,1.14)),(11.7,(2.33,7.88,1.15)),(12.3,(2.34,7.84,1.16)),(13.1,(2.42,7.45,1.14)),(13.8,(2.58,6.95,1.09)),(14.35,(2.67,6.64,1.00)),(15.15,(2.69,6.58,1.00)),(16,(2.722,6.235,1.035))],
 still([(0,(.96,1.95,1.06)),(1.0,(.94,1.72,1.02)),(2.0,(.93,.92,1.005)),(3.0,(.93,.12,1.01)),(3.7,(.96,-.60,1.035)),(4.4,(.96,-.60,1.035)),(4.85,(.62,1.10,1.00)),(5.35,(1.54,4.33,.74)),(6.9,(1.57,4.34,.67)),(7.6,(1.66,4.38,.60)),(8.3,(1.73,4.42,.56)),(9.2,(1.36,5.75,.76)),(10.1,(1.44,5.35,.77)),(11.0,(1.64,4.45,.70)),(11.7,(1.68,4.35,.60)),(12.4,(1.72,4.25,.52)),(13.1,(2.05,4.85,.58)),(13.8,(2.47,5.74,.68)),(14.35,(2.57,5.84,.69)),(15.15,(2.49,5.62,.70)),(16,(2.698,6.033,.738))]),
 lens=[(0,42),(1.0,45),(2.0,46),(3.0,50),(3.65,62),(4.4,62),(5.0,58),(5.5,64),(6.9,80),(8.3,60),(9.2,50),(12.5,50),(13.75,54),(14.35,57),(15.1,46),(15.3,46),(16,50)],fstop=[(0,5.6),(3,6.6),(3.6,8),(4.4,8),(5.3,4.5),(6.9,6.3),(8.3,6.3),(9.2,4.5),(12,4),(13.7,9),(14.9,9),(15.2,5.6),(16,8)],hand=.21,seed=6,
 focus=still([(0,(.93,2.1,1.0)),(1.0,(.93,1.75,1.0)),(2.0,(.93,.92,1.0)),(3.0,(.93,.12,1.0)),(3.7,(.95,-.60,1.07)),(4.45,(.95,-.60,1.07)),(5.2,(1.54,4.27,.72)),(6.9,(1.54,4.27,.70)),(7.6,(1.66,4.31,.62)),(8.3,(1.70,4.33,.57)),(9.2,(1.36,5.75,.78)),(9.7,(1.40,5.5,.78)),(10.7,(1.70,4.6,.6)),(11.5,(1.72,4.5,.6)),(12.6,(2.0,3.6,0)),(13.25,(2.1,3.6,0)),(13.7,PW1),(14.85,PW1),(15.2,(1.8,4.8,.7)),(15.65,PC),(16,PC)]))

def say(who,zh_,en,a,b_):T.CUES.append({'k':'line','who':who,'zh':zh_,'en':en,'f0':sec(a),'f1':sec(b_)})
say('巡警','灵车是谁开过来的？','Who drove the hearse here?',1.0,3.0)
say('Rosalie','那个年轻人。他陪了我父亲一整夜。','That young man. He\'s been driving my father all night.',5.7,8.4)
say('巡警','女士，他才17岁。','Ma\'am, he\'s seventeen.',8.5,10.0)
say('Rosalie','他把人平平安安送到了。','He got him here in one piece.',10.1,12.0)
say('Rosalie','今天晚上这些大人，没有一个做得到。','Which is more than I can say for the adults.',12.1,15.2)
look.wear(1.0,skip=('纸','格线','边线','圆珠笔','刮','底漆','铁皮','锈'))
T.finish(S.camera)
