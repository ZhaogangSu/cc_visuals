
import sys,os;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../lib'))
from kit21 import *
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import props21 as P, dress_church21 as DC, look
N=420;setup(N,0);S.view_settings.look='AgX - Medium High Contrast';R=random.Random(2102)
DRUM=(60,90,120);T0=121
GASP=384
row_y=lambda n:DC.pew('左',n)[0]
WIND=lambda y:150+(y-7.7)/.885*2.4
def curve(ob,path,fn,a=1,b=N,index=-1):
    for f in range(a,b+1):
        v=fn(f)
        if index>=0:getattr(ob,path)[index]=v
        else:setattr(ob,path,v)
        ob.keyframe_insert(path,frame=f,index=index)
def thump(f):return sum(math.exp(-(f-d)/5.) for d in DRUM if f>=d)
def suck(f):return lerp([(1,0),(GASP-1,0),(GASP+4,1),(GASP+9,.45),(GASP+16,0),(N,0)],f)
def shiver(f,ph,w=1.3):return math.exp(-(f-GASP)/4.)*math.sin((f-GASP)*w+ph) if f>=GASP else 0
def mat(n):
    m=D.materials.new(n);m.use_nodes=True;m.node_tree.nodes.clear();return m,m.node_tree.nodes,m.node_tree.links

CAMY=[(1,29.10),(120,29.02),(170,28.98),(200,28.93),(216,28.25),(236,26.0),(265,21.2),(300,14.8),(335,8.9),(362,5.55),(382,3.92),(395,2.74),(406,2.32),(420,2.173)]
CAMZ=[(1,.628),(50,.611),(122,.606),(170,.640),(200,.660),(212,.80),(224,.93),(240,1.12),(256,1.24),(276,1.185),(300,1.155),(338,1.145),(352,1.15),(385,1.0),(420,1.0)]
CAMX=[(1,-.004),(120,-.020),(200,-.02),(222,.02),(238,.35),(256,1.15),(280,2.2),(300,2.35),(336,2.3),(350,1.95),(366,1.25),(382,.72),(395,.47),(408,.42),(420,.42)]
LENS=[(1,41),(120,42),(150,45),(200,50),(250,46),(330,50),(362,47),(384,40),(400,43),(420,47)]
pos=[(f,(lerp(CAMX,f),lerp(CAMY,f),lerp(CAMZ,f))) for f in range(1,N+1,3)]+[(N,(.42,2.173,1.0))]
FRONT=1.033
def cof(f):
    t=(f-1)/30;s=t-.045*math.sin(2*math.pi*t);dz,dx=lock_step(f);return Vector((dx,1.42-.4*(419/30)+.4*s-1.075,.52+dz))
def pitch(deg,f):y=lerp(CAMY,f);return lerp(CAMZ,f)+y*math.tan(math.radians(deg))
PIT=[(1,-7.8),(110,-7.4),(150,-5.2),(200,-1.9),(240,.2),(290,1.2),(330,2.8)]
aim=[(f,(lerp([(1,2.0),(122,2.4),(160,1.7),(200,.05),(330,0)],f),0,pitch(lerp(PIT,f),f))) for f in range(1,318,5)]+[(331,(.15,0,2.52)),(341,(.28,0,2.42)),(348,(.40,.3,2.22)),(356,(.42,.4,2.0)),(364,(.36,.6,1.76)),(373,(.26,.75,1.60)),(384,(.12,.9,1.41)),(392,(.04,1.01,1.17)),(402,(.02,1.12,.985)),(420,(.035,1.378,.965))]
def focus(f):
    d=lerp(CAMY,f)-(cof(f).y+FRONT)
    if f>=378:d=math.hypot(d,lerp(CAMX,f))-lerp([(378,0),(405,.05),(N,.05)],f)
    return d if f>=350 else lerp([(1,.415),(60,.385),(85,.365),(121,.335),(136,20),(170,17),(196,7),(215,7),(300,9),(350,lerp(CAMY,350)-cof(350).y-FRONT)],f)
cam=camera(N,pos,aim,lens=LENS,fstop=2.8,focus=[(f,focus(f)) for f in range(1,N+1)],shake=.35,seed=22)
FST=[(1,8),(121,8),(140,11),(204,11),(232,2.8),(260,2.4),(360,2.6),(400,2.0),(N,1.9)]
curve(cam.data.dof,'aperture_fstop',lambda f:lerp(FST,f))
C0=D.objects['COFFIN'];C0.rotation_mode='XYZ';
for o in list(C0.children_recursive):
    if any(k in o.name for k in('抬杠','杠头','绳','红布')):o.hide_render=True
for f in range(1,N+1):
    C0.location=cof(f);C0.keyframe_insert('location',frame=f)
    C0.rotation_euler=(0,.006*math.sin(math.pi*(f-1)/30),math.pi);C0.keyframe_insert('rotation_euler',frame=f)

blk=D.meshes.new('LEGSHADOW');blk.from_pydata([(x,y,z) for x in(-.4,.4) for y in(-1.,1.) for z in(-.53,.1)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)])
bo=D.objects.new('LEGSHADOW',blk);S.collection.objects.link(bo);bo.parent=C0
for q in('camera','diffuse','glossy','transmission','volume_scatter'):setattr(bo,'visible_'+q,False)

ANG=[(1,0),(121,0),(126,1.2),(131,2.0),(146,32),(162,82),(174,101),(184,104.6),(192,104),(N,104)]
curve(D.objects['橡木门_左'],'rotation_euler',lambda f:-math.radians(lerp(ANG,f-1)),index=2);curve(D.objects['橡木门_右'],'rotation_euler',lambda f:math.radians(lerp(ANG,f)),index=2)
gap=lambda f:max(0,1.5-1.49*math.cos(math.radians(min(90,lerp(ANG,f)))))

REACH=[(1,1.5),(126,1.5),(140,6),(158,17),(176,31),(N,37)]
tanel=lambda f:3.25/lerp(REACH,f)
sun=D.objects['太阳'];sun.rotation_mode='XYZ';sun.data.energy=70;sun.data.angle=.03
curve(sun,'rotation_euler',lambda f:(math.pi/2-math.atan(tanel(f)),0,-.012))
near_=lambda f:lerp([(1,0),(262,0),(306,1),(N,1)],f)
sunB=sun.copy();sunB.data=sun.data.copy();sunB.name='太阳_远';S.collection.objects.link(sunB)
curve(sun.data,'energy',lambda f:70*near_(f));curve(sunB.data,'energy',lambda f:70*(1-near_(f)))
bc=D.collections.new('远影不算');[bc.objects.link(o) for o in C0.children_recursive if o.type=='MESH'];sunB.light_linking.blocker_collection=bc
for q in bc.collection_objects:q.light_linking.link_state='EXCLUDE'
for o in D.collections['街道'].objects:o.visible_shadow=False

G=D.node_groups.new('BEAM','ShaderNodeTree');G.interface.new_socket('Out',in_out='OUTPUT',socket_type='NodeSocketFloat');G.interface.new_socket('Beam',in_out='OUTPUT',socket_type='NodeSocketFloat')
gn,gl=G.nodes,G.links
def val(n,fn):
    v=gn.new('ShaderNodeValue');v.name=n
    for f in range(1,N+1):v.outputs[0].default_value=fn(f);v.outputs[0].keyframe_insert('default_value',frame=f)
    return v.outputs[0]
def M(op,a,b=0,c=0,clamp=False):
    m=gn.new('ShaderNodeMath');m.operation=op;m.use_clamp=clamp
    for i,x in enumerate((a,b,c)):
        if hasattr(x,'links') or hasattr(x,'node'):gl.new(x,m.inputs[i])
        else:m.inputs[i].default_value=x
    return m.outputs[0]
geo=gn.new('ShaderNodeNewGeometry');sx=gn.new('ShaderNodeSeparateXYZ');gl.new(geo.outputs['Position'],sx.inputs[0]);X,Y,Z=sx.outputs
tn=val('tan',tanel);w=val('w',gap);st=val('str',lambda f:lerp([(1,0),(122,0),(140,1.2),(176,2.2),(215,2.0),(300,1.1),(360,.6),(N,.35)],f));tm=val('t',lambda f:f/30)
top=M('SUBTRACT',3.25,M('MULTIPLY',Y,tn))
inz=M('MULTIPLY',M('SUBTRACT',top,Z),2.2,clamp=True)
inx=M('MULTIPLY',M('SUBTRACT',w,M('ABSOLUTE',X)),3.,clamp=True)
cv=gn.new('ShaderNodeCombineXYZ');gl.new(M('ADD',M('MULTIPLY',X,2.6),M('MULTIPLY',tm,.05)),cv.inputs[0]);gl.new(M('ADD',M('MULTIPLY',Y,.10),M('MULTIPLY',tm,-.12)),cv.inputs[1]);gl.new(M('MULTIPLY',M('ADD',Z,M('MULTIPLY',Y,tn)),1.7),cv.inputs[2])
nz=gn.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=1.;nz.inputs['Detail'].default_value=2;gl.new(cv.outputs[0],nz.inputs['Vector'])
str_=M('ADD',.25,M('MULTIPLY',M('MULTIPLY',M('SUBTRACT',nz.outputs[0],.36),3.2,clamp=True),1.5))
near=M('ADD',.55,M('MULTIPLY',M('POWER',2.718,M('MULTIPLY',M('MAXIMUM',Y,0),-.16)),2.2))
veil=M('MULTIPLY',M('MULTIPLY',M('SUBTRACT',.55,Y),3.,clamp=True),val('veil',lambda f:lerp([(1,0),(130,0),(170,45),(250,42),(330,34),(385,34),(N,28)],f)))
body=M('MULTIPLY',M('MULTIPLY',M('MULTIPLY',inz,str_),near),st)
tot=M('MULTIPLY',inx,veil)
go=gn.new('NodeGroupOutput');gl.new(tot,go.inputs[0]);gl.new(M('MULTIPLY',inx,body),go.inputs[1]);
HAZE=.055
m,n,l=mat('HAZE');out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission');em.inputs[0].default_value=(1,.86,.64,1);g=n.new('ShaderNodeGroup');g.node_tree=G
mu=n.new('ShaderNodeMath');mu.operation='MULTIPLY';mu.inputs[1].default_value=HAZE;l.new(g.outputs[0],mu.inputs[0]);l.new(mu.outputs[0],em.inputs[1]);l.new(em.outputs[0],out.inputs['Volume'])
def box(name,a,b,m):
    v=[(x,y,z) for x in(a[0],b[0]) for y in(a[1],b[1]) for z in(a[2],b[2])]
    me=D.meshes.new(name);me.from_pydata(v,[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]);me.materials.append(m);o=D.objects.new(name,me);S.collection.objects.link(o);return o
hz=box('HAZE',(-1.49,-2.2,.021),(1.49,1.0,3.3),m);hz.visible_shadow=False;hz.visible_diffuse=False
for f,v in((1,True),(122,False)):hz.hide_render=v;hz.keyframe_insert('hide_render',frame=f)

m,n,l=mat('MOTE');out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission');em.inputs[0].default_value=(1,.88,.68,1);tr=n.new('ShaderNodeBsdfTransparent');mx=n.new('ShaderNodeMixShader');g=n.new('ShaderNodeGroup');g.node_tree=G
mu=n.new('ShaderNodeMath');mu.operation='MULTIPLY';mu.inputs[1].default_value=6.;mu.use_clamp=False;l.new(g.outputs[1],mu.inputs[0]);l.new(mu.outputs[0],em.inputs[1])
gt=n.new('ShaderNodeMath');gt.operation='GREATER_THAN';gt.inputs[1].default_value=.02;l.new(g.outputs[1],gt.inputs[0]);l.new(gt.outputs[0],mx.inputs[0]);l.new(tr.outputs[0],mx.inputs[1]);l.new(em.outputs[0],mx.inputs[2]);l.new(mx.outputs[0],out.inputs[0])
for k in range(9):
    vs=[];fs=[]
    for i in range(170):
        c=Vector((R.uniform(-1.45,1.45),1.2+27.6*R.random(),R.uniform(.1,2.9)));r=R.uniform(.0006,.0019);b=len(vs)
        vs+=[c+Vector(d)*r for d in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))]
        fs+=[(b+a,b+e,b+h) for a,e,h in((0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5))]
    me=D.meshes.new('MOTE');me.from_pydata(vs,[],fs);me.materials.append(m);o=D.objects.new('MOTE%d'%k,me);S.collection.objects.link(o);o.visible_shadow=False;o.visible_diffuse=False;o.visible_glossy=False
    a,b,c=[R.uniform(0,6.28) for _ in range(3)];q=R.uniform(.5,1.1)
    for f in range(1,N+1,2):
        t=f/30;o.location=(.10*math.sin(t*q+a),.10*t*q-.2+.08*math.sin(t*.8*q+b)+.22*suck(f)*q,.05*math.sin(t*.9*q+c)-.012*t);o.keyframe_insert('location',frame=f)

m,n,l=mat('SEAM');out=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission');em.inputs[0].default_value=(1,.9,.74,1);l.new(em.outputs[0],out.inputs[0])
SE=[(1,9),(120,11),(130,24),(145,0),(N,0)]
def seam(f):return lerp(SE,f)*(1+.10*math.sin(f*.23)*math.sin(f*.071)+.22*thump(f))
curve(em.inputs[1],'default_value',seam,1,146)
me=D.meshes.new('SEAM');me.from_pydata([(-1.46,.10,.002),(1.46,.10,.002),(1.46,.10,.026),(-1.46,.10,.026)],[],[(0,1,2,3)]);me.materials.append(m);so=D.objects.new('SEAM',me);S.collection.objects.link(so)
for f,v in((1,False),(146,True)):so.hide_render=v;so.keyframe_insert('hide_render',frame=f)

import hero21 as H
for q in('pew_wood','lacquer','carpet','stone_floor'):
    if hasattr(H,q):getattr(H,q)(**(dict(prints=0,scratches=0,dust=0,brush=0,peel=0,deep=1.,snow=.85,drops=.7) if q=='lacquer' else {}))

for n in('花牌','_花原型'):
    for o in list(D.collections[n].all_objects):
        if o:o.hide_render=True
for n in('外龛圣母','圣母像','圣安东尼像','圣心像','圣心小像'):D.objects[n].hide_render=True
for o in D.collections['街道'].objects:
    if o.name.startswith(('邻屋','光树','路灯')):o.hide_render=True

dim=lambda f:lerp([(1,.1),(300,.1),(N,.3)],f)
for i,o in enumerate(list(D.collections['灯_内景'].objects)+list(D.collections['灯_彩窗'].objects)):
    if o.type=='LIGHT':
        e=o.data.energy;o.data=o.data.copy();hang=o.name.startswith('吊灯光')
        curve(o.data,'energy',lambda f:e*dim(f)*(1-.25*thump(f)*hang))
for m in D.materials:
    if m.name.startswith('彩窗') or m.name=='玫瑰窗':
        for b in [x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED']:
            e=b.inputs['Emission Strength']
            if e.is_linked:
                q=m.node_tree.nodes.new('ShaderNodeMath');q.operation='MULTIPLY';q.inputs[1].default_value=.22;m.node_tree.links.new(e.links[0].from_socket,q.inputs[0]);m.node_tree.links.new(q.outputs[0],e)
            else:e.default_value*=.22
b=next(x for x in D.materials['灯罩'].node_tree.nodes if x.type=='BSDF_PRINCIPLED').inputs['Emission Strength'];curve(b,'default_value',lambda f:3.2*.16*(1-.25*thump(f)))
for i,o in enumerate(o for o in D.collections['灯具'].objects if o.name.startswith('吊灯')):
    z0,x0=o.location.z,o.location.x
    for f in range(1,150):
        a=sum(math.exp(-(f-d-1)/9.)*math.sin((f-d)*1.15+i*.7) for d in DRUM if f>=d);o.location.x=x0+.012*a;o.location.z=z0+.007*a;o.keyframe_insert('location',frame=f)

import aisle_candles as AC
AC.build(rows=range(3,24,2),beats=DRUM,wind=WIND,gasp=GASP,energy=5.5)

b=P.bier((0,27.9,0));P.wind(b,[(1,0),(196,0),(204,.95),(214,.6),(224,.85),(250,.3),(290,.05)])
WX,WY=.108,28.69

def cloth(name,col,white):
    m=D.materials.new('HERO_'+name);m.use_nodes=True;nt=m.node_tree;A=nt.nodes.new;L=nt.links.new;b=next(x for x in nt.nodes if x.type=='BSDF_PRINCIPLED');tc=A('ShaderNodeTexCoord')
    def ma(op,a,b_=0,c=False):
        k=A('ShaderNodeMath');k.operation=op;k.use_clamp=c
        for i_,v in enumerate((a,b_)):
            if hasattr(v,'is_output'):L(v,k.inputs[i_])
            else:k.inputs[i_].default_value=v
        return k.outputs[0]
    sp=A('ShaderNodeSeparateXYZ');L(tc.outputs['Object'],sp.inputs[0]);wv_=ma('ADD',ma('SINE',ma('MULTIPLY',ma('ADD',sp.outputs[0],sp.outputs[2]),7800.)),ma('SINE',ma('MULTIPLY',ma('ADD',sp.outputs[1],sp.outputs[2]),7000.)))
    nz=A('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=38;nz.inputs['Detail'].default_value=7;L(tc.outputs['Object'],nz.inputs['Vector'])
    bv=A('ShaderNodeBevel');bv.samples=6;bv.inputs['Radius'].default_value=.0030;ge=A('ShaderNodeNewGeometry');dt=A('ShaderNodeVectorMath');dt.operation='DOT_PRODUCT';L(bv.outputs[0],dt.inputs[0]);L(ge.outputs['True Normal'],dt.inputs[1])
    edge=ma('MULTIPLY',ma('MULTIPLY',ma('SUBTRACT',1.,dt.outputs['Value']),7.),ma('MULTIPLY',ma('SUBTRACT',nz.outputs[0],.36),4.,True),True)
    mx=A('ShaderNodeMix');mx.data_type='RGBA';L(edge,mx.inputs[0]);mx.inputs[7].default_value=(*white,1);hv=A('ShaderNodeHueSaturation');hv.inputs['Color'].default_value=(*col,1);L(ma('ADD',.55,ma('MULTIPLY',nz.outputs[0],.9)),hv.inputs['Value']);L(hv.outputs[0],mx.inputs[6]);L(mx.outputs[2],b.inputs['Base Color'])
    b.inputs['Roughness'].default_value=.72;b.inputs['Sheen Weight'].default_value=.15;b.inputs['Specular IOR Level'].default_value=.3
    bp=A('ShaderNodeBump');bp.inputs['Strength'].default_value=.5;bp.inputs['Distance'].default_value=.00025;L(ma('ADD',ma('MULTIPLY',wv_,.35),nz.outputs[0]),bp.inputs['Height']);L(bp.outputs[0],b.inputs['Normal']);return m
pg=P._mat('HERO_书芯',(.52,.42,.27),.85);pt=pg.node_tree;pb_=next(x for x in pt.nodes if x.type=='BSDF_PRINCIPLED');tc=pt.nodes.new('ShaderNodeTexCoord');mp=pt.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(6,6,2600);nz=pt.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=1.;nz.inputs['Detail'].default_value=3;bp=pt.nodes.new('ShaderNodeBump');bp.inputs['Distance'].default_value=.0004;bp.inputs['Strength'].default_value=.9
for a_,b_ in((tc.outputs['Object'],mp.inputs[0]),(mp.outputs[0],nz.inputs['Vector']),(nz.outputs[0],bp.inputs['Height']),(bp.outputs[0],pb_.inputs['Normal'])):pt.links.new(a_,b_)
hv=pt.nodes.new('ShaderNodeHueSaturation');hv.inputs['Color'].default_value=(.52,.42,.27,1);ad=pt.nodes.new('ShaderNodeMath');ad.operation='MULTIPLY_ADD';ad.inputs[1].default_value=1.3;ad.inputs[2].default_value=.25;pt.links.new(nz.outputs[0],ad.inputs[0]);pt.links.new(ad.outputs[0],hv.inputs['Value']);pt.links.new(hv.outputs[0],pb_.inputs['Base Color'])
def book(loc,rz,m,W=.124,H=.184,T_=.025):
    root=D.objects.new('合着的书',None);S.collection.objects.link(root);root.location=loc;root.rotation_euler=(0,0,rz);t=.003
    def part(a,b_,mt,bw,warp=0):
        nx_,ny_=(14,18) if warp else (1,1);V=[];F=[];o0=(nx_+1)*(ny_+1)
        for z in(a[2],b_[2]):
            for j_ in range(ny_+1):
                for i_ in range(nx_+1):
                    x=a[0]+(b_[0]-a[0])*i_/nx_;y=a[1]+(b_[1]-a[1])*j_/ny_;V.append((x,y,z+warp*((x/W)**2+.7*(y/H)**2*4*max(0,x/W+.5))))
        for k_ in(0,1):
            for j_ in range(ny_):
                for i_ in range(nx_):
                    q=[k_*o0+j_*(nx_+1)+i_+d for d in(0,1,nx_+2,nx_+1)];F.append(q if k_ else q[::-1])
        rim=[i_ for i_ in range(nx_)]+[nx_+j_*(nx_+1) for j_ in range(ny_)]+[ny_*(nx_+1)+i_ for i_ in range(nx_,0,-1)]+[j_*(nx_+1) for j_ in range(ny_,0,-1)]
        F+=[(rim[i_],rim[(i_+1)%len(rim)],rim[(i_+1)%len(rim)]+o0,rim[i_]+o0) for i_ in range(len(rim))]
        me=D.meshes.new('书件');me.from_pydata(V,[],F);me.materials.append(mt);me.shade_smooth();o=D.objects.new('书件',me);S.collection.objects.link(o);o.parent=root
        if bw:q=o.modifiers.new('b','BEVEL');q.width=bw;q.segments=4;q.limit_method='ANGLE';q.angle_limit=.6
        return o
    part((-W/2,-H/2,0),(W/2,H/2,t),m,.0011,.0004);part((-W/2,-H/2,T_-t),(W/2,H/2,T_),m,.0011,.0010)
    part((-W/2+.004,-H/2+.004,t),(W/2-.004,H/2-.004,T_-t),pg,0)

    V=[];n_=14
    for y in(-H/2+.0004,H/2-.0004):
        for k_ in range(n_+1):
            a=math.pi*k_/n_;V.append((-W/2+.002-.0052*math.sin(a),y,T_/2-(T_/2-.0006)*math.cos(a)))
    me=D.meshes.new('书脊');me.from_pydata(V,[],[(k_,k_+1,n_+2+k_,n_+1+k_) for k_ in range(n_)]);me.materials.append(m);me.shade_smooth();o=D.objects.new('书脊',me);S.collection.objects.link(o);o.parent=root;q=o.modifiers.new('s','SOLIDIFY');q.thickness=.0016;return root
book((WX+.012,WY-.111,.5004),.03,cloth('书布黑',(.022,.018,.017),(.20,.16,.12)));book((WX+.006,WY-.113,.5256),-.06,cloth('书布红',(.085,.008,.008),(.42,.27,.20)))
w=P.pocket_watch((WX,WY,.5236),(math.radians(62),0,math.pi-.10),h=9,m=29,s0=60-(T0-1)/30,chain=False,lid=100)
mh=w.hands[1];mh.animation_data_clear();m0=-2*math.pi*9.5
curve(mh,'rotation_euler',lambda f:m0+math.radians(lerp([(1,6),(T0-1,6),(T0+1,-.7),(T0+3,.25),(T0+5,0),(N,0)],f,False)),index=2)
silver=P._mat('旧银',(.62,.58,.50),.24,1,bump=.10,scale=90,rvar=.12);BX,BY,WZ=-.048,28.50,.5694
me=D.meshes.new('圣水碗');n_=96;PR=[(.0001,.0),(.034,.0),(.038,.002),(.038,.006),(.030,.011),(.026,.016),(.034,.021),(.058,.030),(.076,.044),(.084,.060),(.0862,.0668),(.0885,.0682),(.0890,.0700),(.0875,.0712),(.0850,.0700),(.0815,.058),(.072,.044),(.050,.031),(.0001,.027)]
me.from_pydata([(r*(1+.004*math.sin(a*7+z*90)*(z>.02))*math.cos(a),r*(1+.004*math.sin(a*7+z*90)*(z>.02))*math.sin(a),z) for r,z in PR for a in[2*math.pi*k/n_ for k in range(n_)]],[],[(j*n_+k,j*n_+(k+1)%n_,(j+1)*n_+(k+1)%n_,(j+1)*n_+k) for j in range(len(PR)-1) for k in range(n_)])
me.shade_smooth();me.materials.append(silver);bw=D.objects.new('圣水碗',me);S.collection.objects.link(bw);bw.location=(BX,BY,.5)

nr,na=70,120;me=D.meshes.new('圣水');vs=[(0,0,0)]+[(.0838*(j/nr)*math.cos(2*math.pi*k/na),.0838*(j/nr)*math.sin(2*math.pi*k/na),0) for j in range(1,nr+1) for k in range(na)]
me.from_pydata(vs,[],[(0,1+k,1+(k+1)%na) for k in range(na)]+[(1+j*na+k,1+(j+1)*na+k,1+(j+1)*na+(k+1)%na,1+j*na+(k+1)%na) for j in range(nr-1) for k in range(na)]);me.shade_smooth()
wm=D.materials.new('圣水');wm.use_nodes=True;pb=next(x for x in wm.node_tree.nodes if x.type=='BSDF_PRINCIPLED').inputs;pb['Base Color'].default_value=(.02,.022,.02,1);pb['Roughness'].default_value=.02;pb['IOR'].default_value=1.33;pb['Specular IOR Level'].default_value=.8;me.materials.append(wm)
wo=D.objects.new('圣水',me);S.collection.objects.link(wo);wo.location=(BX,BY,WZ)
for d,h in((60,.0008),(90,.0009),(120,.0011),(203,.0011)):
    q=wo.modifiers.new('鼓%d'%d,'WAVE');q.use_normal=False;q.use_cyclic=True;q.time_offset=d;q.lifetime=26;q.damping_time=22;q.speed=.0042;q.width=.017;q.narrowness=150;q.height=h;q.falloff_radius=.10

nx,ny=150,260;vs=[]
def fold(x,y):
    h=0
    for a,o,wd,am in((.35,.10,.018,.016),(.9,.21,.012,.011),(-.22,-.16,.022,.014),(-.7,-.24,.013,.012),(1.15,28.36,.018,.012),(.12,.265,.012,.012),(-1.0,28.2,.026,.013),(.6,28.44,.011,.008),(-.5,28.80,.012,.009),(.1,-.02,.014,.007)):
        if o<1:u=(x-o)-(y-28.5)*a*.6+.020*noise.noise((y*5,o*30,1))
        else:u=(y-o)-x*a*.35+.018*noise.noise((x*6,o,2))
        h+=am*math.exp(-(u/wd)**2)*max(0,.55+1.1*noise.noise((x*4+o,y*4,3)))
    h*=.62;h+=.0012*noise.noise((x*16,y*16,4))+.0005*noise.noise((x*50,y*50,5))
    k=1
    for cx,cy,rad in((BX,BY,.055),(WX,WY-.07,.12)):k*=1-math.exp(-(max(0,math.hypot(x-cx,y-cy)-rad)/.03)**2) if math.hypot(x-cx,y-cy)>rad else 0
    e=min(1,(.316-abs(x))/.03)*min(1,(28.90-y)/.03,(y-27.6)/.1);return max(0,h)*k*max(0,e)
for j in range(ny+1):
    for i in range(nx+1):
        x=-.316+.632*i/nx;y=27.6+1.30*j/ny;vs.append((x,y,.5003+fold(x,y)))
me=D.meshes.new('绒褶');me.from_pydata(vs,[],[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]);me.shade_smooth()
vm=D.materials['P21_黑绒'].copy();vm.name='HERO_黑绒面';q=next(x for x in vm.node_tree.nodes if x.type=='BSDF_PRINCIPLED').inputs;q['Sheen Weight'].default_value=.12;q['Sheen Roughness'].default_value=.22;q['Sheen Tint'].default_value=(.42,.38,.42,1)
q['Specular IOR Level'].default_value=.15
me.materials.append(vm);vo=D.objects.new('绒褶',me);S.collection.objects.link(vo)

lm=P._mat('线头',(.34,.31,.27),.9);LV=[];LF=[]
for k in range(260):
    x=R.uniform(-.30,.30);y=R.uniform(28.2,28.88);a=R.uniform(0,6.28);n=1 if k>45 else 7;l=R.uniform(.0008,.0016) if n>1 else R.uniform(.0002,.0005);wd=.00006 if n>1 else l*.5;cu=R.uniform(-.5,.5);z=.5009+fold(x,y);b0=len(LV)
    for q in range(n+1):
        dx,dy=math.cos(a),math.sin(a);LV+=[(x-dy*wd,y+dx*wd,z+.0003*math.sin(q)),(x+dy*wd,y-dx*wd,z+.0003*math.sin(q)+wd)];x+=dx*l;y+=dy*l;a+=cu
    LF+=[(b0+2*q,b0+2*q+1,b0+2*q+3,b0+2*q+2) for q in range(n)]
me=D.meshes.new('线头');me.from_pydata(LV,[],LF);me.materials.append(lm);S.collection.objects.link(D.objects.new('线头',me))

VS={('左',21),('右',20),('右',16),('左',14),('左',9),('右',7)}
def passing(y):return next((f for f in range(190,N) if lerp(CAMY,f)-y<3.2),N)
for n in range(1,24):
    for sd,sg in(('左',-1),('右',1)):
        if (n+(sg>0))%2 or (sd,n) in VS:continue
        y,x0,x1=DC.pew(sd,n);bx=sg*R.uniform(1.40,1.50);q=DC.missal((bx,y+.012,DC.TOP+.090*math.sin(1.12)),R.uniform(-.16,.16),R.randrange(99),tilt=1.12+R.uniform(-.12,.08));t=WIND(y)+R.uniform(-1,1)
        DC.missal_flutter(q,t if n>=12 else max(t,passing(y)-34),R.uniform(.9,1.15))
for n in range(4,19):
    if n%2:continue
    y=DC.pew('右',n)[0];q=DC.missal((R.uniform(2.95,3.35),y+.012,DC.TOP+.090*math.sin(1.12)),R.uniform(-.16,.16),R.randrange(99),tilt=1.12);DC.missal_flutter(q,max(WIND(y),passing(y)-40),1.)
VE=[]
for sd,n,x in(('左',21,1.60),('右',20,3.0),('右',16,3.15),('左',14,1.56),('左',9,1.58),('右',7,3.1)):
    y=DC.pew(sd,n)[0];v=DC.veil(((-1 if sd=='左' else 1)*x,y,DC.TOP),0,n%3);DC.veil_blow(v,WIND(y) if n>=12 else max(WIND(y),passing(y)-26))
avoid=[(sd,n,-2.4,-1.2) if sd=='左' else (sd,n,1.2,3.7) for sd in'左右' for n in range(1,24)]
if hasattr(DC,'pew_things'):DC.pew_things(8,27.6,density=.45,avoid=avoid,only={'大衣','貂皮帽','礼帽','拐杖'},seed=22)

def chair(x,y,rz):
    m=D.materials['橡木'];root=D.objects.new('CHAIR',None);S.collection.objects.link(root);root.location=(x,y,0);root.rotation_euler=(0,0,rz)
    def bar(a,b,w=.028,t=.02):
        a,b=Vector(a),Vector(b);o=box('BAR',(-w/2,-t/2,0),(w/2,t/2,(b-a).length),m);o.location=a;o.rotation_mode='QUATERNION';o.rotation_quaternion=(b-a).to_track_quat('Z','Y');o.parent=root
        bv=o.modifiers.new('b','BEVEL');bv.width=.004;bv.segments=2
    for q in(-.2,.2):bar((q,.2,0),(q,-.2,.86));bar((q*.88,-.22,0),(q*.88,.16,.45))
    for z in(.62,.70,.83):bar((-.21,-.2+(.86-z)*.465,z),(.21,-.2+(.86-z)*.465,z),.02,.055)
    for i in range(6):bar((-.19,-.16+i*.062,.45),(.19,-.16+i*.062,.45),.016,.05)
for i,(x,y,rz) in enumerate(((1.86,3.4,-1.1),)):
    chair(x,y,rz);k=Vector((-.03,-.19,0));k.rotate(__import__('mathutils').Euler((0,0,rz)))
    DC.swing(DC.rosary((x+k.x,y+k.y,.868),rz,'short',i),GASP,.30,period=9,decay=5,seed=i*1.3)
    DC.hat_bump(DC.mink_hat((x,y+.02,.462),.4+i),GASP,(0,1),.16,.1)

al=D.lights.new('祭坛烛','POINT');al.color=(1,.50,.20);al.shadow_soft_size=.03;ao=D.objects.new('祭坛烛',al);S.collection.objects.link(ao);ao.location=(.95,29.25,1.12);ao.visible_camera=False
curve(al,'energy',lambda f:12.*(1+.10*noise.noise((f*.13,3.3,0))+.05*noise.noise((f*.4,9.3,0))+.45*DC.beat_env(f,DRUM))*lerp([(1,1),(200,1),(212,.35),(N,.3)],f))

kl=D.lights.new('左后烛','AREA');kl.shape='DISK';kl.size=.10;kl.color=(1,.55,.22);ko=D.objects.new('左后烛',kl);S.collection.objects.link(ko);ko.location=(.86,27.85,.80);ko.visible_camera=False
ko.rotation_euler=(Vector((.02,28.6,.5))-ko.location).to_track_quat('-Z','Y').to_euler()
curve(kl,'energy',lambda f:4.6*(1+.12*noise.noise((f*.12,5.3,0))+.5*DC.beat_env(f,DRUM))*lerp([(1,1),(190,1),(210,.3),(N,.1)],f))
def area(name,loc,rot,sx_,sy,col,fn,glossy=True):
    d=D.lights.new(name,'AREA');d.shape='RECTANGLE';d.size=sx_;d.size_y=sy;d.color=col;o=D.objects.new(name,d);S.collection.objects.link(o);o.location=loc;o.rotation_euler=rot;o.visible_camera=False;o.visible_glossy=glossy;o.visible_volume_scatter=False
    curve(d,'energy',fn);return o
area('SEAMLIGHT',(0,.16,.03),(math.radians(84),0,0),2.9,.03,(1,.88,.7),lambda f:seam(f)*.7 if f<146 else 0)

tgt=Vector((0,1.35,1.05));lp=Vector((-2.7,2.55,1.75))
area('SIDEWINDOW',lp,(tgt-lp).to_track_quat('-Z','Y').to_euler(),.55,1.7,(1,.88,.70),lambda f:lerp([(1,0),(346,0),(372,18),(396,70),(N,90)],f)*(1-.30*suck(f)))
lp=Vector((.6,7.5,2.0));area('ALTAR',lp,(tgt-lp).to_track_quat('-Z','Y').to_euler(),1.2,.5,(1,.55,.24),lambda f:lerp([(1,0),(290,0),(340,9),(400,13),(N,15)],f)*(1-.35*suck(f)),glossy=False)
exposure([(1,.95),(120,.95),(140,.85),(166,.3),(184,-1.2),(205,-1.95),(250,-2.4),(310,-2.4),(350,-2.0),(382,-1.3),(GASP+4,-1.55),(402,-1.0),(N,-.85)])
S.cycles.transparent_max_bounces=max(S.cycles.transparent_max_bounces,24)

for m in D.materials:
    if '红毯' in m.name:
        for q in m.node_tree.nodes:
            if q.type=='BSDF_PRINCIPLED':q.inputs['Specular IOR Level'].default_value=.04;q.inputs['Sheen Weight'].default_value=0;q.inputs['Coat Weight'].default_value=0
look.wear(1.,skip=('红毯','HERO','漆','金箔','杉木','HAZE','MOTE','SEAM','表','珐琅','蓝钢','火'))
hz2=look.haze(.0042,box=((-1.62,-.1,.01),(1.62,11.2,3.6)),color=(1,.97,.92),aniso=.62)
hq=next(x for x in hz2.data.materials[0].node_tree.nodes if x.type=='PRINCIPLED_VOLUME').inputs['Density'];curve(hq,'default_value',lambda f:lerp([(1,.0060),(230,.0060),(300,.0026),(335,.0010),(N,.0006)],f))
import text3d as T
if hasattr(T,'finish'):T.finish(cam)
