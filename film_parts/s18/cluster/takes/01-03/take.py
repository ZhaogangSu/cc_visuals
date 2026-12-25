"""render script"""
import bpy,sys,os,math,random
import numpy as np
from mathutils import Vector as V,Matrix,Euler,Quaternion
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,os.path.join(HERE,'..','..','lib'))
import fx01 as fx, text3d as T, look, dress_rooms as dr
D=bpy.data;O=fx.O;pi=math.pi
N=510
CUT=100
OY=7.95
F_HIT=284
F_SNAP=302
S=fx.init(N,ev=.55)
R=random.Random(103)

YC={0:8.71}
_v=0.
for f in range(1,N+3):
    if f<272:_v=.0100+.0010*fx.wob(f/30*1.1,4)
    elif f<F_HIT:_v*=.86
    elif f<F_SNAP:_v=.0002
    elif f<F_SNAP+5:_v=.021
    else:_v+=((.0070+.0062*fx.smooth((f-F_SNAP-5)/70))-_v)*.25
    YC[f]=YC[f-1]-_v
yc=lambda f:YC[max(0,min(N+2,int(round(f))))]
def when(y):return next((f for f in range(N+3) if YC[f]<=y),N+99)
AX=.72;TX=.300;WR=.075;WD=.034
def prop(name):
    """render script"""
    p=os.path.join(HERE,'..','..','sets','props',name+'.blend')
    if not os.path.exists(p):return {}
    with D.libraries.load(p,link=False) as (a,b):b.collections=[name] if name in a.collections else []
    if not b.collections:return {}
    c=b.collections[0];S.collection.children.link(c);return {o.name:o for o in c.all_objects}
YTOY=yc(F_HIT)-AX-.112

fx.hide('立花0*','立花1*','立花2*','花圈0*','立花4*','椅_00[3-4]','CASKET_INTERIOR','CASKET_MATTRESS','CASKET_FALSE_BOTTOM','花篮和盆','低花')
for n in('LID_FOOT_BUTTONS','LID_FOOT_PUFF','LID_FOOT_TUFT','LID_HEAD_BUTTONS','LID_HEAD_PUFF','LID_HEAD_TUFT','CASKET_INNER_WALL'):fx.hide(n)

OFF={'灯B_花墙':34,'灯B_壁灯3':70,'灯B_壁灯1':104,'灯B_中间':140}
def off(id,path,f,base,to=0.):

    fx.key(id,path,[(1,base),(f-3,base),(f-2,base*.35),(f,base*1.08),(f+1,base*.30),(f+5,base*.07),(f+12,base*to)],interp='LINEAR')
for n,f in OFF.items():
    l=O(n).data;off(l,'energy',f,l.energy)
def dim_by_y(obj,matname,cuts):
    """render script"""
    m=D.materials[matname].copy();m.name=matname+'_01-03'
    for s in O(obj).material_slots:
        if s.material and s.material.name==matname:s.material=m
    nt=m.node_tree;b=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None) or next(n for n in nt.nodes if n.type=='EMISSION')
    k='Emission Strength' if b.type=='BSDF_PRINCIPLED' else 'Strength';inp=b.inputs[k];base=inp.default_value
    g=nt.nodes.new('ShaderNodeNewGeometry');sp=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(g.outputs['Position'],sp.inputs[0]);tot=None
    old=inp.links[0].from_socket if inp.is_linked else None
    def M(op,a,b2):
        n=nt.nodes.new('ShaderNodeMath');n.operation=op
        for i,x in enumerate((a,b2)):
            if isinstance(x,(int,float)):n.inputs[i].default_value=x
            else:nt.links.new(x,n.inputs[i])
        return n
    for y0,y1,f in cuts:
        a=M('MULTIPLY',M('GREATER_THAN',sp.outputs[1],y0).outputs[0],M('LESS_THAN',sp.outputs[1],y1).outputs[0])
        e=M('MULTIPLY',a.outputs[0],1.)
        if f:off(e.inputs[1],'default_value',f,1.)
        tot=e.outputs[0] if tot is None else M('ADD',tot,e.outputs[0]).outputs[0]
    nt.links.new(M('MULTIPLY',tot,old if old else base).outputs[0],inp)
dim_by_y('筒灯','筒灯',[(-1,3.2,None),(3.2,8.0,140),(8.0,13,34)])
dim_by_y('壁灯','灯罩布',[(-1,6.5,None),(6.5,9,104),(9,13,70)])

for n,c_ in(('灯B_花墙',(.80,.90,1.)),('灯A_火炬0',(.74,.86,1.)),('灯A_火炬1',(.74,.86,1.)),('灯B_吊灯',(1.,.70,.40)),('灯B_前厅',(1.,.74,.46))):O(n).data.color=c_
for n in('灯A_火炬0','灯A_火炬1'):O(n).data.energy*=.8
_m=D.materials['酒红地毯'];_b=fx.bsdf(_m);_l=_b.inputs['Base Color'].links[0].from_socket;_h=_m.node_tree.nodes.new('ShaderNodeHueSaturation');_h.inputs['Saturation'].default_value=1.12;_h.inputs['Value'].default_value=.62;_m.node_tree.links.new(_l,_h.inputs['Color']);_m.node_tree.links.new(_h.outputs[0],_b.inputs['Base Color'])
for i in(0,1):off(O(f'灯A_棺材粉{i}').data,'energy',52+i*3,O(f'灯A_棺材粉{i}').data.energy,.10)

def nt_tools(nt):
    def nd(t,**k):
        n=nt.nodes.new(t)
        for a,b in k.items():setattr(n,a,b)
        return n
    def M(op,a,b=None,c=None,clamp=False):
        n=nd('ShaderNodeMath',operation=op);n.use_clamp=clamp
        for i,x in enumerate((a,b,c)):
            if x is None:continue
            if isinstance(x,(int,float)):n.inputs[i].default_value=x
            else:nt.links.new(x,n.inputs[i])
        return n.outputs[0]
    return nd,M
def ss(a,b,x):
    t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def shoe(p,x,y,ang,left):
    """render script"""
    c,s=math.cos(ang),math.sin(ang);u=(p[:,0]-x)*c+(p[:,1]-y)*s;v=-(p[:,0]-x)*s+(p[:,1]-y)*c;v=v-(1 if left else -1)*.010*np.sin(u*9)
    w=np.interp(u,[-.155,-.14,-.10,-.06,-.01,.05,.10,.14,.158],[.0,.024,.034,.031,.028,.043,.045,.030,.0])
    d=w-np.abs(v);ins=ss(-.006,.007,d)*((u>-.156)&(u<.159))
    dep=np.where(u<-.052,.021,np.where(u<.0,.011,.031+.05*np.clip(u-.05,0,.1)))
    rim=np.exp(-((np.hypot(np.maximum(np.abs(u)-.13,0),np.maximum(np.abs(v)-.040,0))-.018)/.014)**2)
    return -ins*dep+rim*.005*(1-ins)
def skid(p,x,y,ang,left,sl):
    """render script"""
    c,s=math.cos(ang),math.sin(ang);o=np.zeros(len(p))
    for k in range(9):
        t=k/8;q=shoe(p,x+c*sl*(1-t),y+s*sl*(1-t),ang+(1-t)*.10*(1 if left else -1),left)*(.50+.04*k if k<8 else 1.25);o=np.where(q<0,np.minimum(o,q),np.where(o<0,o,np.maximum(o,q)))
    u=(p[:,0]-x)*c+(p[:,1]-y)*s;v=-(p[:,0]-x)*s+(p[:,1]-y)*c;return np.where(o<-.003,o,o+.013*np.exp(-((u+.178)/.016)**2-(v/.040)**2))
STEPS=[]
for man,(mx,ph) in enumerate(((-.150,0),(.155,14))):
    k=0;f=-40+ph
    while f<N:
        if not(F_HIT-2<=f<=F_SNAP+3):
            y=(yc(f) if f>0 else YC[0]-.0100*f)+AX+.60+R.uniform(-.02,.02);l=k%2==0
            STEPS.append((mx+(.052 if l else -.052)+R.uniform(-.012,.012),y,-pi/2+R.uniform(-.09,.09)+(.10 if l else -.10),l,max(f,CUT-5),0));k+=1
        f+=29 if f<F_SNAP else 24
R6=random.Random(61)
for sd in(1,-1):
    for y in(-.66,.02,.70):
        for l in(0,1):STEPS.append((sd*(.545+R6.uniform(-.02,.02)),OY+y+(.105 if l==(sd<0) else -.105)+R6.uniform(-.025,.025),(pi if sd>0 else 0)+R6.uniform(-.22,.22),l,-50,R6.uniform(.045,.13)))
base=O('地毯');me=base.data;cm=me.materials[0]
X0,X1,Y0,Y1=-.95,.95,2.05,9.80
bx=[v.co.x for v in me.vertices];by=[v.co.y for v in me.vertices];a0,a1,b0,b1=min(bx),max(bx),min(by),max(by);z=me.vertices[0].co.z
q=[(a0,b0,z),(a1,b0,z),(a1,Y0,z),(a0,Y0,z),(X0,Y0,z),(X1,Y0,z),(X1,Y1,z),(X0,Y1,z),(a0,Y1,z),(a1,Y1,z),(a1,b1,z),(a0,b1,z)]
m=D.meshes.new('地毯_框');m.from_pydata(q,[],[(0,1,2,5,4,3),(3,4,7,8),(5,2,9,6),(8,7,6,9,10,11)]);m.materials.append(cm);base.data=m
rs=np.random.RandomState(7)
gn=D.node_groups.new('压地毯','GeometryNodeTree');gn.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');gn.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
def build_press():
    nd,M=nt_tools(gn);L=gn.links;gi=nd('NodeGroupInput');go=nd('NodeGroupOutput');at=lambda n:next(o for o in (lambda k:(k.inputs[0].__setattr__('default_value',n),k)[1])(nd('GeometryNodeInputNamedAttribute',data_type='FLOAT')).outputs if o.enabled)
    val=nd('ShaderNodeValue').outputs[0];val.node.label='棺材中心Y'
    fx.key(val,'default_value',[(0,30.),(CUT-.6,30.)]+[(CUT-.4,YC[CUT])]+[(f,YC[f]) for f in range(CUT,N+3)],interp='LINEAR')
    fr=nd('GeometryNodeInputSceneTime').outputs['Frame'];px,py=at('gx'),at('gy');ax=M('ABSOLUTE',px)
    def step(e0,e1,x):
        n=nd('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');L.new(x,n.inputs[0]);n.inputs[1].default_value,n.inputs[2].default_value,n.inputs[3].default_value,n.inputs[4].default_value=e0,e1,0,1;return n.outputs[0]
    d=M('ABSOLUTE',M('SUBTRACT',ax,TX))
    prof=M('SUBTRACT',1.,step(.022,.040,d))
    rim=M('MULTIPLY',step(.030,.048,d),M('SUBTRACT',1.,step(.048,.082,d)))
    def passed(off):return step(-.062,-.004,M('SUBTRACT',py,M('ADD',val,off)))
    p1,p2=passed(-AX),passed(AX);back=M('MULTIPLY',step(.05,.55,M('SUBTRACT',py,M('ADD',val,-AX))),M('SUBTRACT',1.,p2));deep=M('SUBTRACT',M('ADD',M('MULTIPLY',p1,WD*.90),M('MULTIPLY',p2,WD*.18)),M('ADD',M('MULTIPLY',back,WD*.17),M('MULTIPLY',step(.05,.6,M('SUBTRACT',py,M('ADD',val,AX))),WD*.10)))
    g=M('SUBTRACT',M('MULTIPLY',M('ADD',p1,M('MULTIPLY',p2,.35)),M('MULTIPLY',rim,.0085)),M('MULTIPLY',prof,deep))
    def dip(off):
        a=M('SUBTRACT',py,M('ADD',val,off));r2=M('ADD',M('MULTIPLY',a,a),M('MULTIPLY',d,d));return M('MULTIPLY',M('EXPONENT',M('MULTIPLY',r2,-38.)),.0075)
    g=M('SUBTRACT',g,M('ADD',dip(-AX),dip(AX)))
    k=step(0.,5.,M('SUBTRACT',fr,at('pf')))
    k2=M('MULTIPLY',k,at('pd'));tot=M('MINIMUM',M('ADD',g,k2),M('MAXIMUM',g,k2)) if False else M('ADD',g,k2)

    edge=at('edge');tot=M('MULTIPLY',tot,edge)
    sq=M('SUBTRACT',1.,M('MULTIPLY',M('MINIMUM',1.,M('MULTIPLY',M('ABSOLUTE',M('MINIMUM',tot,0.)),32.)),.72));lift=M('MULTIPLY',at('tip'),sq)
    co=nd('ShaderNodeCombineXYZ');L.new(M('ADD',tot,lift),co.inputs[2]);sp=nd('GeometryNodeSetPosition');L.new(gi.outputs[0],sp.inputs['Geometry']);L.new(co.outputs[0],sp.inputs['Offset']);L.new(sp.outputs[0],go.inputs[0])
build_press()
def press(name,ve,fa,gxy,tip,smooth):
    m=D.meshes.new(name);m.from_pydata(ve.tolist(),[],fa.tolist());m.materials.append(cm)
    pd=np.zeros(len(gxy));pf=np.full(len(gxy),1e4)

    cx,cy=np.abs(gxy[:,0]),np.abs(gxy[:,1]-OY);bx_=(1-ss(.292,.312,cx))*(1-ss(1.005,1.03,cy));pd=-.0125*bx_;pf=np.where(bx_>.02,-50.,pf)
    for x,y,a,l,f,sl in STEPS:
        i=np.where((np.abs(gxy[:,0]-x)<.34)&(np.abs(gxy[:,1]-y)<.26))[0]
        if len(i):
            dz=skid(gxy[i],x,y,a,l,-sl) if sl else shoe(gxy[i],x,y,a,l);o=np.abs(dz)>np.abs(pd[i]);pd[i]=np.where(o,dz,pd[i]);pf[i]=np.where(o&(np.abs(dz)>.0004),f,pf[i])
    e=np.minimum(np.minimum(gxy[:,0]-X0,X1-gxy[:,0]),np.minimum(gxy[:,1]-Y0,Y1-gxy[:,1]))
    for n,a in(('gx',gxy[:,0]),('gy',gxy[:,1]),('pd',pd),('pf',pf),('tip',tip),('edge',np.clip(e/.05,0,1))):m.attributes.new(n,'FLOAT','POINT').data.foreach_set('value',a.astype('f'))
    if smooth:m.polygons.foreach_set('use_smooth',[True]*len(m.polygons))
    o=fx.link(D.objects.new(name,m));o.modifiers.new('压','NODES').node_group=gn;return o
ST=.0070;nx=int(round((X1-X0)/ST))+1;ny=int(round((Y1-Y0)/ST))+1
gx,gy=np.meshgrid(np.linspace(X0,X1,nx),np.linspace(Y0,Y1,ny));P=np.c_[gx.ravel(),gy.ravel()]
idx=np.arange(nx*ny).reshape(ny,nx);faces=np.stack([idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]],-1).reshape(-1,4)
edge=np.minimum(np.minimum(P[:,0]-X0,X1-P[:,0]),np.minimum(P[:,1]-Y0,Y1-P[:,1]))
press('地毯_软',np.c_[P,z+(rs.rand(len(P))-.5)*.0018*np.clip(edge/.03,0,1)],faces,P,np.zeros(len(P)),True)

HP=.0125;wl=dr._carpet_mat((.105,.0095,.020),HP,1.,1.)
TUFT=D.collections.new('绒簇')
for t in range(5):
    vs=[];fs=[];q_=random.Random(t)
    for k in range(15):
        a=q_.uniform(0,6.283);r=.0011*math.sqrt(q_.random());L_=.0128*q_.uniform(.80,1.12);lean=q_.uniform(.0004,.0032);la=a+q_.uniform(-.9,.9);w=q_.uniform(.00016,.00026);wa=q_.uniform(0,6.283);cu_=q_.uniform(-.0007,.0007)
        for j in range(5):
            s=j/4;c_=V((r*math.cos(a)+lean*s*s*math.cos(la)+cu_*math.sin(s*7),r*math.sin(a)+lean*s*s*math.sin(la)+cu_*math.cos(s*6),L_*s));d_=V((math.cos(wa+s*2.2),math.sin(wa+s*2.2),0))*w*(1-.55*s);vs+=[tuple(c_-d_),tuple(c_+d_)]
            if j:n0=len(vs)-4;fs.append((n0,n0+1,n0+3,n0+2))
    m_=D.meshes.new(f'绒簇{t}');m_.from_pydata(vs,[],fs);m_.materials.append(wl);m_.shade_smooth();m_.attributes.new('yr','FLOAT','POINT').data.foreach_set('value',np.repeat(np.random.RandomState(t).rand(15),10).astype('f4'));TUFT.objects.link(D.objects.new(f'绒簇{t}',m_))
def wool(x0,x1,y0,y1,step,sc=1.):
    g=np.stack(np.meshgrid(np.arange(x0,x1,step),np.arange(y0,y1,step)),-1).reshape(-1,2);g=g+(rs.rand(*g.shape)-.5)*step*.9
    v=np.c_[g,np.zeros(len(g))];o=press('绒毛',v,np.zeros((0,3),int),g,np.zeros(len(g)),False)
    ng=D.node_groups.new('种绒','GeometryNodeTree');ng.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    nd,M=nt_tools(ng);L=ng.links;gi=nd('NodeGroupInput');go=nd('NodeGroupOutput');m2p=nd('GeometryNodeMeshToPoints');L.new(gi.outputs[0],m2p.inputs['Mesh'])
    ci=nd('GeometryNodeCollectionInfo');ci.inputs['Collection'].default_value=TUFT;ci.inputs['Separate Children'].default_value=True;ci.inputs['Reset Children'].default_value=True
    ip=nd('GeometryNodeInstanceOnPoints');st_=nd('GeometryNodeStoreNamedAttribute',data_type='FLOAT',domain='POINT');st_.inputs['Name'].default_value='pr';L.new(m2p.outputs[0],st_.inputs['Geometry']);L.new(st_.outputs[0],ip.inputs['Points']);L.new(ci.outputs[0],ip.inputs['Instance']);ip.inputs['Pick Instance'].default_value=True
    ps=nd('GeometryNodeInputPosition');sx=nd('ShaderNodeSeparateXYZ');L.new(ps.outputs[0],sx.inputs[0]);dep=M('MINIMUM',1.,M('MULTIPLY',M('MAXIMUM',0.,M('SUBTRACT',0.,sx.outputs[2])),36.))
    L.new(dep,next(i for i in st_.inputs if i.name=='Value' and i.enabled))
    def rv(lo,hi,s):
        n=nd('FunctionNodeRandomValue',data_type='FLOAT');fl=[x for x in n.inputs if x.type=='VALUE' and x.enabled];fl[0].default_value,fl[1].default_value=lo,hi;n.inputs['Seed'].default_value=s;return next(x for x in n.outputs if x.enabled)
    rt=nd('ShaderNodeCombineXYZ');L.new(M('ADD',rv(-.22,.22,1),M('MULTIPLY',dep,M('ADD',.95,rv(-.35,.35,4)))),rt.inputs[0]);L.new(M('ADD',rv(-.22,.22,2),M('MULTIPLY',dep,rv(-.5,.5,5))),rt.inputs[1])
    e2=nd('FunctionNodeEulerToRotation');L.new(rt.outputs[0],e2.inputs[0]);L.new(e2.outputs[0],ip.inputs['Rotation'])
    sv=nd('ShaderNodeCombineXYZ');L.new(M('MULTIPLY',rv(.85,1.2,3),sc),sv.inputs[0]);L.new(M('MULTIPLY',rv(.85,1.2,6),sc),sv.inputs[1]);L.new(M('MULTIPLY',M('SUBTRACT',1.,M('MULTIPLY',dep,.42)),rv(.86,1.14,7)),sv.inputs[2]);L.new(sv.outputs[0],ip.inputs['Scale'])
    L.new(ip.outputs[0],go.inputs[0]);o.modifiers.new('绒','NODES').node_group=ng;return o
wool(-.18,.90,4.28,9.12,.0031,1.15)
wool(-.90,-.18,4.28,9.12,.0050,1.8)
TUFT.hide_render=False
b_=S.collection
if TUFT.name not in b_.children:b_.children.link(TUFT)
next(x for x in bpy.context.view_layer.layer_collection.children if x.collection==TUFT).exclude=True

BIG=D.collections.new('绒大片');b_.children.link(BIG)
for i in range(3):m_=dr._fibre_patch(.12,HP,.0027,8,30+i);m_.materials.append(wl);BIG.objects.link(D.objects.new(f'绒大片{i}',m_))
next(x for x in bpy.context.view_layer.layer_collection.children if x.collection==BIG).exclude=True
g_=np.stack(np.meshgrid(np.arange(-4.44,4.5,.12),np.arange(2.06,11.96,.12)),-1).reshape(-1,2);g_=g_[~((g_[:,0]>-.90)&(g_[:,0]<.90)&(g_[:,1]>4.28)&(g_[:,1]<9.12))]
m_=D.meshes.new('绒大片点');m_.from_pydata(np.c_[g_,np.zeros(len(g_))].tolist(),[],[]);o_=fx.link(D.objects.new('绒大片点',m_))
ng_=D.node_groups.new('铺大片','GeometryNodeTree')
for d_ in('INPUT','OUTPUT'):ng_.interface.new_socket('Geometry',in_out=d_,socket_type='NodeSocketGeometry')
nd_,_=nt_tools(ng_);gi_,go_,ci_,ip_=nd_('NodeGroupInput'),nd_('NodeGroupOutput'),nd_('GeometryNodeCollectionInfo'),nd_('GeometryNodeInstanceOnPoints');mp_=nd_('GeometryNodeMeshToPoints')
ci_.inputs['Collection'].default_value=BIG;ci_.inputs['Separate Children'].default_value=True;ci_.inputs['Reset Children'].default_value=True;ip_.inputs['Pick Instance'].default_value=True
ng_.links.new(gi_.outputs[0],mp_.inputs['Mesh']);ng_.links.new(mp_.outputs[0],ip_.inputs['Points']);ng_.links.new(ci_.outputs[0],ip_.inputs['Instance']);ng_.links.new(ip_.outputs[0],go_.inputs[0]);o_.modifiers.new('铺','NODES').node_group=ng_

cart=fx.link(D.objects.new('推车',None));fx.key(cart,'location',[(f,YC[f]) for f in range(0,N+3)],1,'LINEAR')
def rattle(f):
    h=.0011*fx.wob(f/30*6,2)
    if F_HIT<=f<F_SNAP:h+=.0007*math.sin(f*2.1)*(f-F_HIT)/18
    return h
F_REAR=when(YTOY-AX)
def tilt(f):
    a=0
    for f0,s in((F_SNAP,-1),(F_REAR,1)):
        t=f-f0
        if -3<=t<26:a+=s*.0125*(math.sin(pi*min(1,max(0,(t+3)/12)))+.35*math.exp(-max(0,t-9)/5)*math.sin(max(0,t-9)*1.5)*(t>9))
    return a
steel=fx.mat('镀铬钢',(.62,.61,.60),.20,1);_nt=steel.node_tree;_nd,_M=nt_tools(_nt);_tc=_nd('ShaderNodeTexCoord');_mp=_nd('ShaderNodeMapping');_mp.inputs['Scale'].default_value=(90,6,90);_nz=_nd('ShaderNodeTexNoise');_nz.inputs['Detail'].default_value=6;_n2=_nd('ShaderNodeTexNoise');_n2.inputs['Scale'].default_value=9;_n2.inputs['Detail'].default_value=5
_nt.links.new(_tc.outputs['Object'],_mp.inputs[0]);_nt.links.new(_mp.outputs[0],_nz.inputs['Vector']);_nt.links.new(_tc.outputs['Object'],_n2.inputs['Vector']);_nt.links.new(_M('ADD',.06,_M('ADD',_M('MULTIPLY',_M('POWER',_nz.outputs[0],3.),.22),_M('MULTIPLY',_M('POWER',_n2.outputs[0],2.),.50))),fx.bsdf(steel).inputs['Roughness'])
rub=fx.mat('黑橡胶',(.018,.017,.017),.62);dark=fx.mat('铸铁',(.10,.10,.11),.42,.8);brass=D.materials['黄铜']
body=fx.link(D.objects.new('推车身',None));body.parent=cart
CK=O('HERO_CASKET');seat=fx.link(D.objects.new('棺材座',None));CK.parent=seat;CK.matrix_parent_inverse=Matrix.Identity(4);CK.location=(0,0,.535);CK.rotation_mode='XYZ';CK.rotation_euler=(0,0,0)
for f in range(0,N+3):
    j=.0016*fx.wob(f/30*5,8);body.location.z=-.010+rattle(f)+.6*abs(tilt(f));body.rotation_euler=(tilt(f),.0022*fx.wob(f/30*2.1,5)+j*.5,0);body.keyframe_insert('location',frame=f);body.keyframe_insert('rotation_euler',frame=f)
fx.linear(body)
def dropped(f):
    return .030*(1-(f/9)**2) if f<9 else .0035*math.exp(-(f-9)/4)*abs(math.sin((f-9)*.9))
for f in [*range(0,CUT),CUT-.55,CUT-.45,*range(CUT,N+3)]:
    if f<CUT-.5:h=dropped(f);seat.location=(0,OY,-.535+h*.5);seat.rotation_euler=(h/2.,0,0)
    else:
        q=int(round(f)) if f>=CUT else CUT;S_=body.animation_data
        z_=-.010+rattle(q)+.6*abs(tilt(q));j=.0016*fx.wob(q/30*5,8);seat.location=(0,YC[q],z_);seat.rotation_euler=(tilt(q),.0022*fx.wob(q/30*2.1,5)+j*.5,0)
    seat.keyframe_insert('location',frame=f);seat.keyframe_insert('rotation_euler',frame=f)
fx.linear(seat)

def bar(n,ax,sg,ph):
    o=O(n);o.rotation_mode='XYZ';b0=o.rotation_euler[ax]
    for f in range(0,N+3):
        if f<CUT:t=f-10-ph;a=.95*(1-(max(0,f-ph)/10)**2) if t<0 else .20*math.exp(-t/11)*abs(math.sin(t*.62))
        else:t=f-F_SNAP;a=.010*abs(fx.wob(f/30*5,ph))+(.16*math.exp(-t/9)*abs(math.sin(t*.7)) if t>0 else 0)
        o.rotation_euler[ax]=b0+sg*a;o.keyframe_insert('rotation_euler',index=ax,frame=f)
    fx.linear(o)
bar('HANDLE_HINGE',1,1,2);bar('HANDLE_FOOT',0,1,0);bar('HANDLE_OPEN',1,-1,1)

RT=O('ROSES_ROOT');RT.rotation_mode='XYZ';r0=RT.location.copy()
for f in range(0,N+3):
    t=f-9;u=f-F_HIT;v=f-F_SNAP;d=math.exp(-t/7)*math.sin(t*1.1) if 0<=t<CUT-9 else 0;w=math.exp(-v/7)*math.sin(v*1.2) if v>=0 else 0
    RT.location=r0+V((0,-.075*fx.smooth(u/9)-.035*fx.smooth(v/6),.004*abs(d)+.005*abs(w)));RT.rotation_euler=(.006*d+.008*w,.010*d,.045*fx.smooth(u/9));RT.keyframe_insert('location',frame=f);RT.keyframe_insert('rotation_euler',frame=f)
fx.linear(RT)
for i,o in enumerate(sorted((o for o in RT.children_recursive if o.name.split('_')[0] in('FERN','SILVER','WILLOW','LEAF') and abs(o.location.x)>.22),key=lambda o:o.name)):
    if i%2:continue
    o.rotation_mode='XYZ' if o.rotation_mode=='AXIS_ANGLE' else o.rotation_mode;o.delta_rotation_euler=(0,0,0)
    if o.rotation_mode=='QUATERNION':e=o.rotation_quaternion.to_euler('XYZ');o.rotation_mode='XYZ';o.rotation_euler=e
    for f in range(0,N+3,3):
        t=f-9 if f<CUT else f-F_SNAP;a=.012*fx.wob(f/30*3,i)+(.10*math.exp(-t/9)*math.sin(t*1.0+i) if t>=0 else 0);o.delta_rotation_euler=(a,a*.6,0);o.keyframe_insert('delta_rotation_euler',frame=f)
def tube(name,pts,r,mt,parent,n=12,bend=None):
    """render script"""
    def ring(P_):
        o=[]
        for i,p in enumerate(P_):
            t=(P_[min(i+1,len(P_)-1)]-P_[max(i-1,0)]).normalized();a=t.cross(V((1,0,0)));a=a.normalized() if a.length>.1 else V((0,1,0));b=t.cross(a)
            o+=[tuple(p+a*r*math.cos(k/n*2*pi)+b*r*math.sin(k/n*2*pi)) for k in range(n)]
        return o
    P_=[V(p) for p in pts];vs=ring(P_);fs=[(i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k) for i in range(len(P_)-1) for k in range(n)]+[tuple(range(n))[::-1],tuple((len(P_)-1)*n+k for k in range(n))]
    m=D.meshes.new(name);m.from_pydata(vs,[],fs);m.materials.append(mt);m.polygons.foreach_set('use_smooth',[True]*len(fs));o=fx.link(D.objects.new(name,m));o.parent=parent
    if bend:
        o.shape_key_add(name='直',from_mix=False);k=o.shape_key_add(name='弯',from_mix=False);L=len(P_)-1
        for i,c_ in enumerate(ring([p+V(bend)*math.sin(pi*i/L) for i,p in enumerate(P_)])):k.data[i].co=c_
        k.slider_max=2.
        for f in range(0,N+3,2):
            v_=1.+.10*fx.wob(f/30*3,3)+(.75*fx.smooth((f-F_HIT+4)/16) if f<F_SNAP else .75*math.exp(-(f-F_SNAP)/3)*math.cos((f-F_SNAP)*.9))
            k.value=v_;k.keyframe_insert('value',frame=f)
    return o
def cyl(name,c,r,w,mt,parent,axis='X',seg=40,bev=.006):
    pr=[(0,-w/2),(r-bev,-w/2),(r-bev*.3,-w/2+bev*.3),(r,-w/2+bev),(r,w/2-bev),(r-bev*.3,w/2-bev*.3),(r-bev,w/2),(0,w/2)];vs=[];K=len(pr)
    for i in range(seg):
        a=i/seg*2*pi
        for rr,x in pr:
            p=(x,rr*math.cos(a),rr*math.sin(a));vs.append(p if axis=='X' else (p[1],p[0],p[2]))
    fs=[(i*K+k,((i+1)%seg)*K+k,((i+1)%seg)*K+k+1,i*K+k+1) for i in range(seg) for k in range(K-1)]
    m=D.meshes.new(name);m.from_pydata(vs,[],fs);m.materials.append(mt);m.validate();m.polygons.foreach_set('use_smooth',[True]*len(m.polygons));o=fx.link(D.objects.new(name,m));o.location=c;o.parent=parent;return o
seg=[i/14 for i in range(15)]
for s in(-1,1):
    for d_,xo in((1,0.),(-1,.030)):
        a=V((s*(TX-.035)-s*xo,d_*AX,.150));b=V((s*(TX-.035)-s*xo,-d_*(AX-.06),.505))
        tube('X腿',[a.lerp(b,t) for t in seg],.0135,steel,body,bend=(s*.010,0,-.030))
    cyl('X轴销',(s*(TX-.05),0,.327),.026,.075,dark,body,bev=.004)
    tube('上梁',[(s*(TX-.035),-1.0+2.0*t,.515) for t in seg],.0150,steel,body,bend=(0,0,-.006))
    tube('下拉杆',[(s*(TX-.035),-AX+2*AX*t,.160) for t in seg],.0085,steel,body,bend=(0,0,-.012))
for y in(-AX,AX):tube('横档',[(-TX+.03+(2*TX-.06)*t,y,.163) for t in seg],.0115,steel,body,bend=(0,0,-.010))
for y in(-.98,-.33,.33,.98):tube('托杆',[(-.33+.66*t,y,.521) for t in seg],.0125,rub if abs(y)<.9 else steel,body)
with D.libraries.load(os.path.join(HERE,'..','..','sets','props_0103.blend'),link=False) as (a_,b_):b_.objects=['CASTER_WHEEL','CASTER_FORK']
PW,PF=b_.objects;WS=WR/.080
_m=PF.data.materials[0].copy();_m.name='旧镀铬';PF.data.materials[0]=_m;_b=fx.bsdf(_m);_l=_b.inputs['Base Color'].links[0].from_socket;_h=_m.node_tree.nodes.new('ShaderNodeHueSaturation');_h.inputs['Saturation'].default_value=.18;_h.inputs['Value'].default_value=2.6;_m.node_tree.links.new(_l,_h.inputs['Color']);_m.node_tree.links.new(_h.outputs[0],_b.inputs['Base Color'])
for l in list(_b.inputs['Metallic'].links):_m.node_tree.links.remove(l)
_b.inputs['Metallic'].default_value=1.
WZ=WR-WD-.0075
CART_WHEELS=[]
for sx in(-1,1):
    for sy in(-1,1):
        hub=fx.link(D.objects.new('轮架',None));hub.parent=cart;hub.location=(sx*TX,sy*AX,WZ)
        w=fx.link(PW.copy());w.parent=hub;w.location=(0,0,0);w.scale=(WS,)*3;w.rotation_mode='XYZ';w.rotation_euler=(0,0,0)
        fk=fx.link(PF.copy());fk.parent=hub;fk.location=(0,0,0);fk.scale=(WS,)*3;fk.rotation_euler=(0,0,0)
        tube('立柱',[(0,-.048,.105),(0,-.048,.135),(0,-.010,.170)],.014,steel,hub)
        F0=F_SNAP if sy<0 else F_REAR
        for f in range(0,N+3):
            w.rotation_euler.x=(YC[0]-YC[f])/WR;w.keyframe_insert('rotation_euler',index=0,frame=f)
            t=f-F0;up=0
            if sx>0:
                up=(.030 if sy<0 else .019)*fx.smooth((t+3)/5)*(1-fx.smooth((t-7)/7)) if -3<=t<16 else 0
                if sy<0 and F_HIT<=f<F_SNAP-3:up=.003*(f-F_HIT)/16
            sk=.030*fx.wob(f/30*2.6,sx+2*sy)+.022*fx.wob(f/30*9,sx*3+sy)
            if sx>0 and sy<0:sk+=(.30*fx.smooth((f-F_HIT)/14)+.012*math.sin(f*2.3)*fx.smooth((f-F_HIT)/8)) if F_HIT<=f<F_SNAP else (.30*math.exp(-(f-F_SNAP)/5)*math.cos((f-F_SNAP)*.55) if f>=F_SNAP else 0)
            hub.rotation_euler=(0,sx*.045,sk);hub.keyframe_insert('rotation_euler',frame=f)
            hub.location.z=WZ+rattle(f)*.6+up;hub.keyframe_insert('location',index=2,frame=f)
        fx.linear(w);fx.linear(hub);CART_WHEELS.append(hub)

def put(me,p,d,s,name='花',parent=None):
    o=fx.link(D.objects.new(name,me));o.location=p;o.rotation_mode='QUATERNION';o.rotation_quaternion=V(d).to_track_quat('Z','Y')@Euler((0,0,R.uniform(0,6.28))).to_quaternion();o.scale=(s,)*3;o.parent=parent;return o

HR=sorted((o for o in D.objects if o.name.startswith('ROSE_') and o.type=='MESH' and o.get('open') is not None),key=lambda o:-o['open']);print('玫瑰',len(HR))
def lone(k,p,d,name='落地玫瑰'):
    o=fx.link(HR[k].copy());o.name=name;o.parent=None;o.animation_data_clear();o.matrix_world=Matrix.Translation(p)@V(d).to_track_quat('Z','Y').to_matrix().to_4x4();return o
lone(30,(.47,6.68,.040),(.5,-.7,.35));lone(75,(.80,7.62,.034),(.2,-.8,.5));lone(110,(.62,6.42,.036),(-.6,-.3,.6))

def shiver(o,amp,seed,axis=0,fr=1.9,dec=12,frame=F_SNAP,n=54,idle=0.):
    b=o.rotation_euler[axis]
    for f in ([0] if not idle else range(0,frame,6)):o.rotation_euler[axis]=b+idle*fx.wob(f/30*1.3,seed);o.keyframe_insert('rotation_euler',index=axis,frame=f)
    for f in range(frame,frame+n,1):
        t=f-frame;o.rotation_euler[axis]=b+amp*math.sin(t/30*2*pi*fr*(1.6))*math.exp(-t/dec)+idle*fx.wob(f/30*1.3,seed)*min(1,t/20);o.keyframe_insert('rotation_euler',index=axis,frame=f)
    if idle:
        for f in range(frame+n,N+6,6):o.rotation_euler[axis]=b+idle*fx.wob(f/30*1.3,seed);o.keyframe_insert('rotation_euler',index=axis,frame=f)
    fx.linear(o)
for i,n in enumerate(['花牌_POP','花牌_空椅子','花牌_马蹄铁','立花0','立花1','立花6','立花7','立花8']):
    if n in D.objects:shiver(O(n),.010,i,0,1.9+.13*i,9)
hang=fx.link(D.objects.new('吊灯挂点',None));hang.location=(0,4.4,3.3)
for n in('吊灯','吊灯火苗','灯B_吊灯'):
    o=O(n);o.parent=hang;o.matrix_parent_inverse=Matrix.Translation((0,-4.4,-3.3))
shiver(hang,.045,1,1,.7,30,n=120,idle=.006)
gl=fx.mat('坠子玻璃',(1,.96,.93),.02,trans=1.,ior=1.52)
pv=[(0,0,0)];pv+=[(.0075*math.cos(a*pi/3),.0075*math.sin(a*pi/3),-.014) for a in range(6)]+[(.0045*math.cos(a*pi/3),.0045*math.sin(a*pi/3),-.062) for a in range(6)]+[(0,0,-.075)]
pf=[(0,1+a,1+(a+1)%6) for a in range(6)]+[(1+a,7+a,7+(a+1)%6,1+(a+1)%6) for a in range(6)]+[(7+a,13,7+(a+1)%6) for a in range(6)]
pr=D.meshes.new('坠子');pr.from_pydata(pv,[],[tuple(reversed(f)) for f in pf]);pr.materials.append(gl)
for i in range(26):
    a=i/26*2*pi;r=.30 if i%2 else .19;o=fx.link(D.objects.new(f'坠子{i:02d}',pr));o.parent=hang;o.location=(r*math.cos(a),r*math.sin(a),-1.02 if i%2 else -1.10);o.rotation_euler.z=a;o.scale=(1.3,)*3
    shiver(o,R.uniform(.28,.5)*R.choice((-1,1)),i*3,1,1.5+R.uniform(-.25,.25),22,n=80,idle=.07)

TK=dr.toy_truck(at=(TX,YTOY,.010),rot=.16,hit=F_HIT,snap=F_SNAP);toy=TK[0];toy.rotation_mode='XYZ'
for f in range(0,F_SNAP+9):
    t=max(0,min(1,(f-F_HIT)/(F_SNAP-F_HIT)));a=.0009*t*math.sin(f*2.7) if f<F_SNAP else 0
    toy.location=(TX+a,YTOY-.012*fx.smooth(t*1.4),.010-.024*fx.smooth((f-F_SNAP+1)/3));toy.rotation_euler=(.10*fx.smooth(t) if f<F_SNAP else 0,a*6,.16+.05*t);toy.keyframe_insert('location',frame=f);toy.keyframe_insert('rotation_euler',frame=f)
fx.linear(toy)
pmats=[toy.data.materials[0],toy.data.materials[1]]

for i in range(26):
    s=R.uniform(.0025,.0085);vs=[(R.uniform(-1,1)*s,R.uniform(-1,1)*s,zz) for zz in(0,.0016) for _ in(0,)]
    ring_=[(s*R.uniform(.5,1.1)*math.cos(k*1.257),s*R.uniform(.4,1.)*math.sin(k*1.257)) for k in range(5)];vs=[(x,y,zz) for zz in(0,.0018) for x,y in ring_]
    m=D.meshes.new('碎片');m.from_pydata(vs,[],[(4,3,2,1,0),(5,6,7,8,9)]+[(k,(k+1)%5,5+(k+1)%5,5+k) for k in range(5)]);m.materials.append(pmats[0 if i%3 else -1]);o=fx.link(D.objects.new('碎片',m))
    a=R.uniform(-2.2,1.3);sp=R.uniform(.25,1.25);vz=R.uniform(.5,1.5);p0=V((TX+R.uniform(-.05,.05),YTOY+R.uniform(-.04,.03),.03));w0=V([R.uniform(-22,22) for _ in range(3)])
    T1=2*vz/9.8+.03
    for f in range(F_SNAP,F_SNAP+34):
        t=(f-F_SNAP)/30;b=min(t,T1);zz=max(.013,p0.z+vz*b-4.9*b*b);sl=sp*b+(sp*.06*(1-math.exp(-(t-T1)*9)) if t>T1 else 0);o.location=(p0.x+math.cos(a)*sl,p0.y+math.sin(a)*sl,zz if t<T1 else .0135);k=min(1,max(0,(t-T1)*8));o.rotation_euler=(w0.x*b*(1-k),w0.y*b*(1-k)+.2*k,w0.z*b);o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
    o.hide_render=True;o.keyframe_insert('hide_render',frame=0);o.hide_render=False;o.keyframe_insert('hide_render',frame=F_SNAP);fx.linear(o)

def lathe(name,pr,mt,n=64):
    vs=[(r_*math.cos(i/n*2*pi),r_*math.sin(i/n*2*pi),z_) for r_,z_ in pr for i in range(n)];fs=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(pr)-1) for i in range(n)]
    m=D.meshes.new(name);m.from_pydata(vs,[],fs);m.materials.append(mt);m.shade_smooth();return fx.link(D.objects.new(name,m))
cupg=lathe('水杯',[(.0004,0),(.024,0),(.0262,.0015),(.0272,.005),(.0330,.088),(.0328,.0895),(.0318,.0895),(.0312,.088),(.0255,.011),(.023,.0085),(.0004,.0078)],fx.mat('杯玻璃',(.97,.99,.98),.015,trans=1.,ior=1.5))
RN=34;rr=[.0004+(.0294-.0004)*i/RN for i in range(RN+1)];wm=fx.mat('杯中水',(.98,.99,1.),0.,trans=1.,ior=1.333)
wat=lathe('杯里的水',[(.0004,.0086),(.0228,.0092),(.0252,.0116),(.0294,.058)]+[(r_,.058) for r_ in rr[::-1][1:]],wm);nk=64
wat.shape_key_add(name='平',from_mix=False);KS=[wat.shape_key_add(name=n,from_mix=False) for n in('波甲','波乙')]
for j,r_ in enumerate(rr[::-1][1:]):
    for q,fn in zip(KS,(math.cos,math.sin)):
        for i in range(nk):c_=q.data[(4+j)*nk+i];c_.co.z=.058+.0016*fn(r_*620)*(1-(r_/.0294)**4)
for q in KS:q.slider_min=-1.5;q.slider_max=1.5
F_REAR_=when(YTOY-AX)
for f in range(CUT,N+3):
    A=.05+.55*fx.smooth((f-F_HIT)/3)*math.exp(-max(0,f-F_HIT)/16)*(f>=F_HIT)+(1.25*math.exp(-(f-F_SNAP)/26) if f>=F_SNAP else .30*fx.smooth((f-F_HIT-5)/10)*(f>=F_HIT))+(.7*math.exp(-(f-F_REAR_)/20) if f>=F_REAR_ else 0)
    for q,fn in zip(KS,(math.cos,math.sin)):q.value=min(1.4,A)*fn(f*.95);q.keyframe_insert('value',frame=f)
for o in(cupg,wat):o.location=(.185,4.955,.0105);o.rotation_euler=(.03,-.02,0)
for o in(cupg,wat):o.hide_render=True;o.keyframe_insert('hide_render',frame=0);o.hide_render=False;o.keyframe_insert('hide_render',frame=CUT)

FW=lambda f:yc(f)-AX
RW=lambda f:yc(f)+AX
PATH=[(90,(.90,FW(90)-.50,.115)),(104,(.87,FW(104)-.50,.118)),(120,(.80,6.30,.150)),(160,(.76,6.18,.215)),(200,(.78,5.98,.250)),(226,(.84,5.62,.36)),(250,(.86,5.02,.34)),(272,(.83,4.70,.160)),(300,(.80,4.62,.115)),(330,(.81,4.54,.125)),(372,(.84,4.42,.200)),(420,(.86,4.34,.262)),(470,(.85,4.33,.285)),(530,(.82,4.36,.300))]
LOOK=[(90,(.27,FW(90)+.02,.084)),(104,(.26,FW(104)+.05,.090)),(122,(.25,FW(122)+.20,.110)),(160,(.27,RW(160)-.02,.075)),(200,(.27,RW(200)+.02,.070)),(226,(.33,6.55,.52)),(250,(.34,5.86,.66)),(272,(.31,5.14,.11)),(300,(.305,5.045,.056)),(330,(.31,5.00,.045)),(372,(.41,4.90,.010)),(420,(.425,4.875,.000)),(470,(.420,4.880,.000)),(530,(.410,4.895,.002))]
LENS=[(90,58),(104,60),(130,70),(200,78),(236,52),(272,68),(300,80),(330,76),(380,64),(530,68)]
cam=fx.camera(N,PATH,LOOK,lens=LENS,focus=1.,fstop=4,shake=.34,seed=11,roll=[(1,-.012),(160,.012),(300,-.014),(530,.006)])

P0=[(-20,(.86,5.62,.50)),(1,(.86,5.66,.485)),(50,(.87,5.80,.43)),(120,(.88,6.02,.36))]
L0=[(-20,(.36,7.20,.27)),(1,(.36,7.20,.265)),(50,(.42,7.24,.19)),(120,(.47,7.28,.10))]
def cutlast(o,paths):
    for k_ in paths:o.keyframe_insert(k_[0],frame=k_[1])
_q=[]
for f in [*range(0,CUT),CUT-.55]:
    p=fx.hermite(P0,f)+V((fx.wob(f/30,3),fx.wob(f/30,4),fx.wob(f/30,5)))*.0022;q=(fx.hermite(L0,f)-p).to_track_quat('-Z','Y');cam.location=p;cam.rotation_quaternion=q;cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f);cam.data.lens=40+f*.05;cam.data.keyframe_insert('lens',frame=f)
S.frame_set(CUT)
for f in(CUT-.45,):cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f);cam.data.keyframe_insert('lens',frame=f)
fx.linear(cam);fx.linear(cam.data)
T.shake_camera(cam,9,.0022,7);T.shake_camera(cam,F_SNAP,.0030,9)
FOC=[]
FOC=[(1,V((.40,7.05,.20))),(CUT-1,V((.50,7.20,.05)))]
for f in range(CUT,N+1,3):
    k=lambda a,b:fx.smooth((f-a)/(b-a))
    p=V((TX+.02,FW(f)-.02,.075));p=p.lerp(V((TX+.02,RW(f)-.03,.070)),k(100,138));p=p.lerp(V((.37,fx.hermite(LOOK,f)[1],.62)),k(206,226));p=p.lerp(V((TX+.02,YTOY-.02,.05)),k(248,270));p=p.lerp(V((.50,4.805,.05)),k(338,372));FOC.append((f,p))

key=fx.area('主光',(-1,8,.7),(.3,7.5,0),.30,95,(1.,.60,.30));key.visible_camera=False
top=fx.area('侧上暖',(1.7,8,2.5),(.35,7.5,.7),.26,34,(1.,.66,.36),size_y=1.5);top.visible_camera=False
for f in [*range(0,CUT-2,6),CUT-1,CUT-.55,CUT-.45,CUT,*range(CUT+2,N+3,6)]:
    L_=fx.hermite(LOOK,f) if f>=CUT-.5 else V((.42,7.35,.1));kk=fx.smooth((f-215)/60);yy=L_[1]
    if f<CUT-.5:W_=((key,V((-1.05,9.15,1.25)),V((.45,7.3,.10))),(top,V((1.75,8.7,1.55)),V((.42,7.3,.10))))
    else:W_=None
    for o,p,t in W_ or ((key,V((-.92,yy+.62,.60)),V((.32,yy,.04))),(top,V((1.75,yy-.35,2.35)),V((.36,yy+.1,.55)))):
        o.location=p;o.rotation_euler=(t-p).to_track_quat('-Z','Y').to_euler();o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)

for i,(y,w_) in enumerate(((4.6,9),(6.0,9),(7.6,7))):l_=fx.area(f'硬光{i}',(1.95,y,1.35),(.35,y-.1,.6),.035,w_,(1.,.70,.42),size_y=.42);l_.visible_camera=False
cold=fx.area('门缝冷',(.1,1.2,.9),(.3,5.,.1),.5,9,(.52,.70,1.));cold.visible_camera=False
wl2=fx.area('壁灯照地',(1.35,4.15,1.15),(.45,4.9,.03),.16,3.2,(1,.72,.46));wl2.visible_camera=False

def petal(name,m,L=.030,W=.026,curl=.4):
    vs=[];fs=[];tt=[];n=7
    for j in range(n):
        for i in range(n):
            u=i/(n-1)*2-1;v=j/(n-1);w=W/2*math.sin(pi*min(1,v*.86+.10))**.6;vs.append((u*w,(v-.5)*L,curl*(u*u*w*.8+(v-.45)**2*L*.9)+.0008*math.sin(9*u+5*v)));tt.append(.35+.6*v)
    for j in range(n-1):
        for i in range(n-1):a=j*n+i;fs.append((a,a+1,a+n+1,a+n))
    me=D.meshes.new(name);me.from_pydata(vs,[],fs);me.materials.append(m);a=me.attributes.new('t','FLOAT','POINT');a.data.foreach_set('value',tt);me.polygons.foreach_set('use_smooth',[True]*len(fs));return me
PET=[dr.petal()[0].data]*3;D.objects['白玫瑰花瓣'].hide_render=True
def fall(me,p,f0,zend=.012,vz=.42,seed=0,push=(0,0),s=1.):
    """render script"""
    o=fx.link(D.objects.new('落瓣',me));o.scale=(s,)*3;r=random.Random(seed);A=r.uniform(.05,.10);w=r.uniform(4.2,5.8);ph=r.uniform(0,6.28);a=r.uniform(0,6.28);z0=r.uniform(0,6.28)
    T_=(p[2]-zend)/vz
    for k in range(0,int(T_*30)+4,2):
        t=min(k/30,T_);g=min(1,t*4);h=math.sin(w*t+ph)-math.sin(ph);e=min(1,(T_-t)*5)
        o.location=(p[0]+A*h*math.cos(a)+push[0]*t,p[1]+A*h*math.sin(a)+push[1]*t,p[2]-vz*t+.018*abs(math.cos(w*t+ph))*g*e)
        o.rotation_euler=(.9*math.cos(w*t+ph)*g*e,.6*math.sin(w*t*.8+ph)*e,z0+1.4*t);o.keyframe_insert('location',frame=f0+k);o.keyframe_insert('rotation_euler',frame=f0+k)
    fx.linear(o)
    if f0>1:
        o.hide_render=True;o.keyframe_insert('hide_render',frame=0);o.hide_render=False;o.keyframe_insert('hide_render',frame=f0)
    return o
for i,(x,y,zc,f) in enumerate([(.62,7.32,.42,-14),(.50,6.98,.62,14),(.70,6.72,.70,42),(.40,7.35,.75,150),(.60,6.95,.60,176)]):fall(PET[i%2],(x,y,zc),f,seed=20+i,vz=.30)

hero=fx.link(D.objects.new('主角花瓣',PET[1]));hero.parent=body;hero.scale=(1.,)*3
hy=5.95-yc(238)
S.frame_set(238);_dg=bpy.context.evaluated_depsgraph_get();_h=S.ray_cast(_dg,V((.352,5.95,.92)),V((0,0,-1)),distance=.4);print('花瓣落在',_h[4].name if _h[0] else None,tuple(_h[1]))
A0=V((.40,hy+.10,1.02));A1=V((.352,hy,(_h[1].z if _h[0] else .72)+.008+.010))
for f in range(196,242,2):
    t=(f-196)/44;e=min(1,(1-t)*5);h=math.sin(t*9);p=A0.lerp(A1,t);p.x+=.045*abs(h)*e;p.y+=.03*h*e;hero.location=p;hero.rotation_euler=(.7*math.cos(t*9)*e+.15,.5*h*e+.35,2.*t);hero.keyframe_insert('location',frame=f);hero.keyframe_insert('rotation_euler',frame=f)
hero.location=A1;fx.linear(hero)
for i in range(22):
    o=fx.link(D.objects.new('地上花瓣',PET[i%2]));o.scale=(R.uniform(.6,.95),)*3;o.location=(R.uniform(.42,.76),R.uniform(5.35,8.3),.013);o.rotation_euler=(R.uniform(-.3,.3),R.uniform(-.3,.3),R.uniform(0,6.28))
fall(PET[1],(.60,4.99,.62),334,seed=130,vz=.36,zend=.016,s=1.1)

paper=fx.mat('卡纸',(.80,.76,.67),.62);ink=fx.mat('印墨',(.025,.022,.03),.6);gold=fx.mat('烫金',(.55,.36,.10),.3,1);red=fx.mat('印红',(.33,.02,.03),.6)
tiss=fx.mat('纸巾',(.88,.88,.86),.9)
def slab(name,w,h,m,bend=.0,th=.0009):
    n=9;vs=[];fs=[]
    for k in(0,1):
        for j in range(n):
            for i in range(n):u=i/(n-1)-.5;v=j/(n-1)-.5;vs.append((u*w,v*h,bend*(u*u*4)*w+k*th))
    for j in range(n-1):
        for i in range(n-1):a=j*n+i;b=a+n*n;fs+=[(b,b+1,b+n+1,b+n),(a+n,a+n+1,a+1,a)]
    rim=[j for j in range(n)]+[n*j+n-1 for j in range(1,n)]+[n*n-1-j for j in range(1,n)]+[n*(n-1-j) for j in range(1,n-1)]
    for a,b in zip(rim,rim[1:]+rim[:1]):fs.append((a,b,b+n*n,a+n*n))
    me=D.meshes.new(name);me.from_pydata(vs,[],fs);me.materials.append(m);return me
def words(txt,size,m,parent,loc,fontname='NotoSerifSC-Regular.otf',align='CENTER'):
    c=D.curves.new('印字','FONT');c.body=txt;c.font=T.font(fontname);c.size=size;c.align_x=align;c.extrude=.00006;c.materials.append(m);o=fx.link(D.objects.new('印字_'+txt[:8],c));o.parent=parent;o.location=loc;return o

card=fx.link(D.objects.new('护理卡',slab('护理卡',.150,.100,paper,.010,.0007)));card.rotation_mode='QUATERNION'
Z_=lambda x,z_:z_+.010*(x/.150)**2*4*.150
def bent(o):
    bpy.context.view_layer.update();m_=D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));n_=fx.link(D.objects.new(o.name,m_));n_.parent=card;n_.location=(0,0,0)
    for v in m_.vertices:x=v.co.x+o.location.x;v.co=(x,v.co.y+o.location.y,v.co.z+.00086+.010*(x/.150)**2*4*.150)
    D.objects.remove(o)
_w=words
def words(*a):bent(_w(*a))
words('Carmelo Bonfiglio',.0150,ink,card,(0,.020,.0011),'NotoSerifSC-Bold.otf')
words('91',.0150,ink,card,(0,.0015,.0011),'NotoSerifSC-Bold.otf')
words('110 lb / 50 kg',.0195,ink,card,(0,-.0305,.0013),'NotoSerifSC-Bold.otf')
for w,h,x,y in((.0020,.016,0,.0405),(.0095,.0020,0,.0425),(.120,.0003,0,.0145),(.120,.0003,0,-.0085),(.120,.0006,0,-.0395)):
    me_=D.meshes.new('线');nn=9;me_.from_pydata([(x+(i/(nn-1)-.5)*w,y+s*h/2,.0009+.010*((x+(i/(nn-1)-.5)*w)/.150)**2*4*.150) for s in(-1,1) for i in range(nn)],[],[(i,i+1,i+1+nn,i+nn) for i in range(nn-1)]);me_.materials.append(gold if h>.001 and w<.02 else ink);o=fx.link(D.objects.new('线',me_));o.parent=card
def basis(nrm,up):
    n_=V(nrm).normalized();y_=(V(up)-n_*V(up).dot(n_)).normalized();x_=y_.cross(n_);return Matrix((x_,y_,n_)).transposed().to_quaternion()
end=V((.505,4.812,.040));vc=V(fx.hermite(PATH,480));hd=V((end.x-vc.x,end.y-vc.y,0)).normalized();qe=basis(V((0,0,1))-hd*.95,hd)@Quaternion((0,0,1),.10)
qs=basis((.85,-.25,.4),(-.3,.1,1))
def ck(f,p,q):
    if card.rotation_quaternion.dot(q)<0:q=-q
    card.location=p;card.rotation_quaternion=q;card.keyframe_insert('location',frame=f);card.keyframe_insert('rotation_quaternion',frame=f)
F0,F1=F_SNAP+4,F_SNAP+38
ck(0,V((.40,5.02,.66)),qs)
for t,p,e in((0,(.42,5.00,.64),(0,0,0)),(.2,(.50,4.95,.56),(.5,.3,.2)),(.42,(.60,4.88,.40),(-.6,.5,.1)),(.62,(.47,4.84,.25),(.5,-.5,-.1)),(.82,(.53,4.82,.11),(-.25,.2,.05))):ck(F0+t*(F1-F0),V(p),qs.slerp(qe,t)@Euler(e).to_quaternion())
ck(F1,end,qe);ck(F1+3,end+V((0,0,.004)),qe@Quaternion((1,0,0),.05));ck(F1+7,end,qe)
for t in range(0,16):ck(F_REAR+t,end+V((0,0,.0016*math.exp(-t/4)*math.sin(t*1.7))),qe@Quaternion((1,0,0),.03*math.exp(-t/4)*math.sin(t*1.5)))
fx.linear(card)

T.speak('抬棺材的人','我的天，他生前都吃了什么？','Jesus Christ. What did he eat?',start=30,dur=76)
s=T.speak('Sal','棺材是实心青铜的，本来就重。',"It's solid bronze. It's supposed to be heavy.",start=312,dur=80)
T.name_card('Sal',start=312,end=392,above=s)
T.narr('Mel 去世前，瘦得只剩110磅，不到50公斤。',398,505)

for o in cart.children_recursive:
    o.hide_render=True;o.keyframe_insert('hide_render',frame=0);o.hide_render=False;o.keyframe_insert('hide_render',frame=CUT)
print('后轮碾过',F_REAR,'终点',yc(N),'玩具',YTOY)
dr.dust((.1,6.2,.45),(2.2,5.5,.9),count=700,r=.0007,glow=.05)
look.lowkey(key=['硬光','主光','侧上暖','门缝冷','壁灯照地'],fill=.13)
look.wear(.6,skip=('ROSE','杯','S16','hc_','地毯','绒','瓣','叶','纸','印','烫','玩','Yellow','Blue','tool_cart','旧镀铬','镀铬钢','DR_','车','铁皮','真绒','卡纸'))
look.haze(.012,box=((-4.4,1.,.0),(4.4,11.9,3.2)),color=(1,.95,.90))
look.camera(cam,focus=FOC,depth=.26,frames=(1,N))
for f in range(CUT-7,CUT+7):
    S.frame_set(f);p_=(FOC[0][1].lerp(FOC[1][1],fx.smooth((f-1)/(CUT-2))) if f<CUT else next(v for g,v in reversed(FOC) if g<=f));d_=cam.data.dof;z_=max(.05,-(cam.matrix_world.inverted()@p_).z);d_.focus_distance=z_;d_.aperture_fstop=max(1.4,min(22,.26*cam.data.lens**2/(50*z_)));d_.keyframe_insert('focus_distance',frame=f);d_.keyframe_insert('aperture_fstop',frame=f)
S.frame_set(1)
T.finish(cam)
