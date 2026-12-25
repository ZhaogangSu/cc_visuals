"""render script"""
import bpy,sys,os,math,numpy as np
from mathutils import Vector as V
H=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.abspath(H+'/../../..');TX=ROOT+'/cluster/textures/wool/'
A=sys.argv[sys.argv.index('--')+1:];Z=np.load(A[0]);SW=np.load(A[1])['S'] if len(A)>1 and os.path.exists(A[1]) else None
K_MODES=32;HAIR=int(os.environ.get('HAIR',48000))
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
S=bpy.context.scene;D=bpy.data;S.render.fps=30;NAME='coat_chair';col=D.collections.new(NAME);S.collection.children.link(col);root=D.objects.new(NAME,None);root.empty_display_size=.2;col.objects.link(root);rng=np.random.default_rng(22)
def put(o): col.objects.link(o);o.parent=root;return o

with D.libraries.load(A[2]) as (a,b): b.objects=[n for n in a.objects]
ch=[o for o in b.objects if o and o.type=='MESH'][0];ch.name='椅';put(ch);ch.rotation_euler=(0,0,math.pi)
cn=ch.data.materials[0].node_tree
for n in cn.nodes:
    if n.type=='BSDF_PRINCIPLED':
        for k in('Base Color','Roughness'):
            l=n.inputs[k].links
            if l:
                s0=l[0].from_socket
                if k=='Base Color': m=cn.nodes.new('ShaderNodeHueSaturation');m.inputs['Value'].default_value=.62;m.inputs['Saturation'].default_value=.85;cn.links.new(s0,m.inputs['Color']);cn.links.new(m.outputs[0],n.inputs[k])
                else: m=cn.nodes.new('ShaderNodeMapRange');m.inputs['To Min'].default_value=.34;m.inputs['To Max'].default_value=.95;cn.links.new(s0,m.inputs[0]);cn.links.new(m.outputs[0],n.inputs[k])

class NT:
    def __init__(s,m): m.use_nodes=True;s.t=m.node_tree;s.n=s.t.nodes;s.l=s.t.links;s.p=next(x for x in s.n if x.type=='BSDF_PRINCIPLED')
    def N(s,t,_i=None,**k):
        x=s.n.new('ShaderNode'+t)
        for a,b in k.items(): setattr(x,a,b)
        for a,b in(_i or {}).items():
            if isinstance(b,bpy.types.NodeSocket): s.l.new(b,x.inputs[a])
            else: x.inputs[a].default_value=b
        return x
    def M(s,op,a,b=0.,c=0.,clamp=False): return s.N('Math',{0:a,1:b,2:c},operation=op,use_clamp=clamp).outputs[0]
    def at(s,n,o='Fac'): return s.N('Attribute',attribute_name=n).outputs[o]
    def mix(s,f,a,b): x=s.N('Mix',{0:f},data_type='RGBA');[s.l.new(q,x.inputs[i]) if isinstance(q,bpy.types.NodeSocket) else setattr(x.inputs[i],'default_value',q) for i,q in((6,a),(7,b))];return x.outputs[2]
    def rng(s,v,a,b,c=0.,d=1.,smooth=True): return s.N('MapRange',{0:v,1:a,2:b,3:c,4:d},interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR').outputs[0]
    def noise(s,vec,sc,det=4,rough=.55): return s.N('TexNoise',{'Vector':vec,'Scale':sc,'Detail':det,'Roughness':rough}).outputs[0]
def img(f,nc): i=D.images.load(TX+f,check_existing=True);i.colorspace_settings.name='Non-Color' if nc else 'sRGB';return i
def new(n): return D.materials.new(n)

wool=new('羊绒大衣呢');g=NT(wool);p=g.p;uv=g.N('UVMap',uv_map='呢').outputs[0]
mp=g.N('Mapping',{'Vector':uv,'Scale':(1/.274,1/.274,1)}).outputs[0]
tone=g.N('TexImage',{'Vector':mp});tone.image=img('caban_tone.jpg',True);nor=g.N('TexImage',{'Vector':mp});nor.image=img('caban_nor.jpg',True);dsp=g.N('TexImage',{'Vector':mp});dsp.image=img('caban_disp.jpg',True)
t=g.rng(tone.outputs[0],.16,.68,smooth=False)
big=g.noise(uv,5.5,4);mel=g.noise(uv,900,2,.8)
base=g.mix(t,(.0065,.0068,.0085,1),(.040,.040,.046,1));base=g.mix(g.rng(mel,.60,.74,0,.35),base,(.12,.12,.125,1));base=g.mix(g.rng(big,.35,.7,0,.28),base,(.020,.019,.020,1))
wet=g.at('wet');wn=g.M('ADD',wet,g.M('MULTIPLY',g.M('SUBTRACT',g.noise(uv,24,5,.62),.5),1.0));W=g.rng(wn,.44,.62)
hem=g.at('hem')
tide=g.M('ADD',hem,g.M('MULTIPLY',g.M('SUBTRACT',g.noise(uv,16,6,.62),.5),.11))
hw=g.rng(tide,.050,.085,1,0);W=g.M('MAXIMUM',W,g.M('MULTIPLY',hw,.9))
base=g.mix(g.M('MULTIPLY',W,.62),base,(.0022,.0022,.0026,1))
sl=g.M('MULTIPLY',g.rng(tide,.074,.086),g.rng(tide,.088,.112,1,0));grain=g.rng(g.noise(uv,420,4,.7),.44,.64);salt=g.M('MULTIPLY',sl,g.M('MULTIPLY',grain,g.rng(g.noise(uv,11,3),.38,.60)))
spl=g.N('TexVoronoi',{'Vector':uv,'Scale':95.,'Randomness':1.});sp=g.M('MULTIPLY',g.M('LESS_THAN',g.M('ADD',spl.outputs['Distance'],g.M('MULTIPLY',g.noise(uv,300,3),.16)),.235),g.M('GREATER_THAN',g.M('ADD',g.N('SeparateColor',{0:spl.outputs['Color']}).outputs[0],g.M('MULTIPLY',hem,-2.2)),.62))
mud=g.M('MULTIPLY',g.M('MULTIPLY',sp,grain),g.at('out'))
base=g.mix(g.M('MULTIPLY',mud,.55),base,(.13,.105,.080,1));base=g.mix(g.M('MULTIPLY',salt,.55),base,(.42,.42,.42,1))
seam=g.at('seam');base=g.mix(g.M('MULTIPLY',seam,.65),base,(.002,.002,.0025,1))
nm=g.N('NormalMap',{'Color':nor.outputs[0],'Strength':1.3},uv_map='呢')
hgt=g.M('ADD',g.M('MULTIPLY',dsp.outputs[0],.0009),g.M('ADD',g.M('MULTIPLY',g.noise(uv,1500,3,.7),.00035),g.M('MULTIPLY',seam,-.0014)));hgt=g.M('ADD',hgt,g.M('MULTIPLY',salt,.0004))
bp=g.N('Bump',{'Height':hgt,'Normal':nm.outputs[0],'Strength':.9,'Distance':1.0})
g.l.new(base,p.inputs['Base Color']);g.l.new(bp.outputs[0],p.inputs['Normal'])
g.l.new(g.rng(W,0,1,.96,.90,False),p.inputs['Roughness']);p.inputs['Specular IOR Level'].default_value=.10
g.l.new(g.M('MULTIPLY',g.rng(W,0,1,.42,.10,False),1.),p.inputs['Sheen Weight']);p.inputs['Sheen Roughness'].default_value=.42;p.inputs['Sheen Tint'].default_value=(.50,.52,.58,1)

lin=new('羊绒大衣里子');q=NT(lin);p=q.p;uv=q.N('UVMap',uv_map='呢').outputs[0];rot=q.N('Mapping',{'Vector':uv,'Rotation':(0,0,.9)}).outputs[0]
wv=q.N('TexWave',{'Vector':rot,'Scale':330.,'Distortion':.4});n1=q.noise(uv,40,4)
c=q.mix(q.rng(n1,.3,.7),(.030,.0052,.0075,1),(.044,.0085,.011,1));fc=q.rng(q.at('facing'),.45,.55)
q.l.new(q.mix(fc,c,(.016,.016,.019,1)),p.inputs['Base Color']);q.l.new(q.rng(fc,0,1,.40,.95,False),p.inputs['Roughness']);q.l.new(q.rng(fc,0,1,.42,.1,False),p.inputs['Specular IOR Level']);p.inputs['Anisotropic'].default_value=.45
q.l.new(q.M('MULTIPLY',fc,.4),p.inputs['Sheen Weight'])
h=q.M('ADD',q.M('MULTIPLY',wv.outputs[1],.00006),q.M('ADD',q.M('MULTIPLY',q.noise(uv,26,3),.0016),q.M('MULTIPLY',q.noise(uv,1200,3,.7),q.M('MULTIPLY',fc,.0004))));b_=q.N('Bump',{'Height':h,'Strength':.7,'Distance':1.});q.l.new(b_.outputs[0],p.inputs['Normal'])

horn=new('羊绒大衣牛角扣');q=NT(horn);p=q.p;ob=q.N('TexCoord').outputs['Object'];q.l.new(q.mix(q.rng(q.noise(ob,160,5),.42,.66),(.010,.008,.007,1),(.055,.038,.026,1)),p.inputs['Base Color']);p.inputs['Roughness'].default_value=.36;q.l.new(q.N('Bump',{'Height':q.noise(ob,900,4),'Strength':.25,'Distance':.0003}).outputs[0],p.inputs['Normal'])
fur=new('羊绒大衣毛边');q=NT(fur);p=q.p;r=q.at('rnd');q.l.new(q.mix(q.rng(r,.86,.93),(.030,.030,.035,1),(.16,.16,.17,1)),p.inputs['Base Color']);p.inputs['Roughness'].default_value=.95;p.inputs['Specular IOR Level'].default_value=.1;p.inputs['Transmission Weight'].default_value=0.
def water(n,ior=1.333):
    m=new(n);m.use_nodes=True;t=m.node_tree;N=t.nodes;L=t.links;N.clear();o=N.new('ShaderNodeOutputMaterial');gl=N.new('ShaderNodeBsdfGlossy');gl.inputs['Roughness'].default_value=.02;rf=N.new('ShaderNodeBsdfRefraction');rf.inputs['IOR'].default_value=ior;rf.inputs['Roughness'].default_value=.0;fr=N.new('ShaderNodeFresnel');fr.inputs['IOR'].default_value=ior;mx=N.new('ShaderNodeMixShader');L.new(fr.outputs[0],mx.inputs[0]);L.new(rf.outputs[0],mx.inputs[1]);L.new(gl.outputs[0],mx.inputs[2])
    tr=N.new('ShaderNodeBsdfTransparent');lp=N.new('ShaderNodeLightPath');m2=N.new('ShaderNodeMixShader');L.new(lp.outputs['Is Shadow Ray'],m2.inputs[0]);L.new(mx.outputs[0],m2.inputs[1]);L.new(tr.outputs[0],m2.inputs[2]);L.new(m2.outputs[0],o.inputs[0]);return m
drop=water('湿_雪化的水珠')
snow=new('湿_化着的雪粒');q=NT(snow);p=q.p
for k,v in(('Base Color',(.80,.86,.92,1)),('Roughness',.28),('Subsurface Weight',.7),('Subsurface Scale',.0012),('Subsurface Radius',(1,1,1)),('Transmission Weight',.35),('IOR',1.31),('Coat Weight',.5),('Coat Roughness',.05)): p.inputs[k].default_value=v
fish=new('大衣上的鱼鳞');q=NT(fish);p=q.p;au=q.N('UVMap',uv_map='鳞').outputs[0];rad=q.N('VectorMath',{0:au},operation='LENGTH').outputs['Value'];ring=q.N('Math',{0:q.M('MULTIPLY',q.M('ADD',rad,q.M('MULTIPLY',q.noise(au,3,3),.05)),150)},operation='SINE').outputs[0]
for k,v in(('Base Color',(.72,.78,.82,1)),('Metallic',.55),('Roughness',.20),('Coat Weight',.6),('Coat Roughness',.08),('Thin Film Thickness',380.),('Thin Film IOR',1.5)): p.inputs[k].default_value=v
q.l.new(q.rng(q.M('ADD',rad,q.M('MULTIPLY',q.noise(au,5,4),.25)),.25,1.1,.78,.42),p.inputs['Alpha']);q.l.new(q.N('Bump',{'Height':ring,'Strength':.35,'Distance':.00006}).outputs[0],p.inputs['Normal'])

X=Z['P'].astype(np.float64);F=Z['F'];Q=Z['Q'];PID=Z['pid'];n=len(X);GR,GL,UR,UL,B,BU,CO,SR,SL=[Z[k] for k in('GR','GL','UR','UL','B','BU','CO','SR','SL')]

_a=[[] for _ in range(n)]
for f in F:
    for k in range(4): _a[f[k]].append(f[(k+1)%4]);_a[f[(k+1)%4]].append(f[k])
_a=[sorted(set(a)) for a in _a];_w=max(map(len,_a));_J=np.array([a+[i]*(_w-len(a)) for i,a in enumerate(_a)]);_b=np.array([len(a)<4 for a in _a])
def relax(A):
    for it in range(4):
        k_=np.full(n,.30 if it<2 else 0.);k_[CO.ravel()]=.4;k_[Z['CR']]=.4;k_[_b]*=.35;A=A+(A[_J].mean(1)-A)*k_[:,None]
    return A
if SW is not None:
    T_=np.arange(len(SW));g_=np.exp(-.5*((T_[:,None]-T_[None])/1.3)**2);g_/=g_.sum(1,keepdims=True);rest=SW[-12:].mean(0).astype(np.float64);SW=np.tensordot(g_,SW.astype(np.float64),1);e_=np.clip((len(SW)-1-T_)/25,0,1);e_=e_*e_*(3-2*e_);SW=rest+(SW-rest)*e_[:,None,None];SW=np.stack([relax(a) for a in SW]);X=SW[-1].copy()
else: X=relax(X)
me=D.meshes.new('大衣');me.from_pydata(X,[],F.tolist());me.materials.append(wool);me.materials.append(lin);me.shade_smooth();coat=put(D.objects.new('大衣',me))
off=np.array([[0,0],[.37,.11],[.81,.43],[.13,.57],[.63,.29],[.21,.77]]);uvl=me.uv_layers.new(name='呢');uvl.data.foreach_set('uv',(Q+off[PID][:,None]).ravel())
def attr(ob,nm,v,t='FLOAT'): a=ob.data.attributes.new(nm,t,'POINT');a.data.foreach_set('value' if t in('FLOAT','INT') else 'vector',np.asarray(v).ravel())
fac=np.zeros(n);seam=np.zeros(n);hem=np.full(n,.5);W0=np.zeros(n)
for G in(GR,GL): fac[G[:,:9]]=1;hem[G]=np.minimum(hem[G],(np.arange(G.shape[0])/62*.77)[:,None]);seam[G[:,-1]]=1
for G in(UR,UL): fac[G[:,:17]]=1
fac[CO]=1;fac[BU[-5:]]=1
hem[B]=np.minimum(hem[B],(np.arange(B.shape[0])/62*.77)[:,None]);cb=B.shape[1]//2;seam[B[:,cb]]=1;seam[BU[:,BU.shape[1]//2]]=1
for G in(UR,UL): seam[G[:,-1]]=1;seam[G[-1,14:]]=1
for G in(SR,SL): seam[G[0]]=1;fac[G[-5:]]=1
seam[CO[0]]=1;hem[SR]=.5;hem[SL]=.5
me.calc_loop_triangles();NV=np.zeros((n,3));me.vertices.foreach_get('co',np.zeros(n*3));vn=np.zeros(n*3);me.vertex_normals.foreach_get('vector',vn);NV=vn.reshape(-1,3)

W0=np.clip((np.abs(NV[:,2])-.25)/.5,0,1)*np.clip((X[:,2]-.78)/.12,0,1)
ad=[[] for _ in range(n)]
for f in F:
    for k in range(4): ad[f[k]].append(f[(k+1)%4]);ad[f[(k+1)%4]].append(f[k])
for _ in range(9): W0=np.array([.45*W0[i]+.55*np.mean(W0[ad[i]]) for i in range(n)])
W0=np.clip(W0*1.25,0,1)
for nm,v in(('facing',fac),('seam',seam),('hem',hem),('wet',W0*.85),('out',np.ones(n))): attr(coat,nm,v)
ACT=[]
if SW is not None:
    DD=(SW-SW[-1]).reshape(len(SW),-1).astype(np.float64);w,U=np.linalg.eigh(DD@DD.T);o_=np.argsort(-w)[:K_MODES];U=U[:,o_];MO=U.T@DD;er=np.abs(U@MO-DD).max();print('## 余动 最大位移毫米',round(np.abs(DD).max()*1e3,1),'形态键',K_MODES,'最大误差毫米',round(er*1e3,2))
    coat.shape_key_add(name='落稳')
    for k in range(K_MODES):
        s=max(abs(U[:,k]).max(),1e-9);sk=coat.shape_key_add(name='晃%02d'%k);sk.slider_min=-1;sk.slider_max=1;sk.data.foreach_set('co',(X+MO[k].reshape(-1,3)*s).astype(np.float32).ravel())
        vals=U[:,k]/s
        for f,v in enumerate(vals): sk.value=float(v);sk.keyframe_insert('value',frame=f+1)
    act=me.shape_keys.animation_data.action;act.name='大衣_晃到停'
    S.frame_set(len(SW)+1)
    for k in me.shape_keys.key_blocks[1:]: k.value=0
sb=coat.modifiers.new('细分','SUBSURF');sb.levels=1;sb.render_levels=1;sb.use_limit_surface=True
so=coat.modifiers.new('厚','SOLIDIFY');so.thickness=.0030;so.offset=-1;so.material_offset=1;so.material_offset_rim=0;so.use_even_offset=False
coat.update_tag();S.frame_set(200)
dg=bpy.context.evaluated_depsgraph_get();ev=coat.evaluated_get(dg);em=ev.to_mesh();em.calc_loop_triangles();ne=len(em.vertices);EV=np.zeros(ne*3);em.vertices.foreach_get('co',EV);EV=EV.reshape(-1,3);EN=np.zeros(ne*3);em.vertex_normals.foreach_get('vector',EN);EN=EN.reshape(-1,3);TR=np.array([t.vertices for t in em.loop_triangles]);TF=np.array([t.polygon_index for t in em.loop_triangles]);nf=len(em.polygons)
EA={k:np.zeros(ne) for k in('facing','wet','hem')}
for k in EA: em.attributes[k].data.foreach_get('value',EA[k])
UVe=np.zeros(len(em.loops)*2);em.uv_layers['呢'].data.foreach_get('uv',UVe);UVe=UVe.reshape(-1,2);TL=np.array([t.loops for t in em.loop_triangles]);nout=4*len(F)
outer=TF<nout;PE=PID[np.minimum(TF//4,len(F)-1)];print('## 大衣 成品面',nf,'外层',nout)
ar=np.linalg.norm(np.cross(EV[TR[:,1]]-EV[TR[:,0]],EV[TR[:,2]]-EV[TR[:,0]]),axis=1)/2;tn=np.cross(EV[TR[:,1]]-EV[TR[:,0]],EV[TR[:,2]]-EV[TR[:,0]]);tn/=np.linalg.norm(tn,axis=1)[:,None]+1e-12;tc=EV[TR].mean(1)
ev.to_mesh_clear()

from mathutils.bvhtree import BVHTree
ct=[];cv=[]
for o in(ch,):
    e=o.evaluated_get(dg);m=e.to_mesh();mw=o.matrix_world;cv+=[tuple(mw@v.co) for v in m.vertices];m.calc_loop_triangles();ct+=[tuple(t.vertices) for t in m.loop_triangles];e.to_mesh_clear()
BT=BVHTree.FromPolygons([tuple(v) for v in EV]+cv,[tuple(t) for t in TR.tolist()]+[tuple(i+ne for i in t) for t in ct])
def free(pp,nn,dist): return BT.ray_cast(V(pp)+V(nn)*.0006,V(nn),dist)[0] is None

def follow():
    t=D.node_groups.new('跟着大衣','GeometryNodeTree');t.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');t.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    N=t.nodes;L=t.links;I=N.new('NodeGroupInput');O=N.new('NodeGroupOutput');oi=N.new('GeometryNodeObjectInfo');oi.transform_space='RELATIVE';oi.inputs['Object'].default_value=coat;P_=N.new('GeometryNodeInputPosition');No=N.new('GeometryNodeInputNormal')
    def na(n_,ty): x=N.new('GeometryNodeInputNamedAttribute');x.data_type=ty;x.inputs[0].default_value=n_;return x.outputs[0]
    bw=N.new('ShaderNodeSeparateXYZ');L.new(na('bw','FLOAT_VECTOR'),bw.inputs[0])
    def acc(f):
        s=None
        for k in range(3):
            si=N.new('GeometryNodeSampleIndex');si.data_type='FLOAT_VECTOR';si.domain='POINT';L.new(oi.outputs['Geometry'],si.inputs['Geometry']);L.new(f,si.inputs['Value']);L.new(na('i%d'%k,'INT'),si.inputs['Index']);sc=N.new('ShaderNodeVectorMath');sc.operation='SCALE';L.new(si.outputs[0],sc.inputs[0]);L.new(bw.outputs[k],sc.inputs['Scale'])
            if s: a=N.new('ShaderNodeVectorMath');L.new(s,a.inputs[0]);L.new(sc.outputs[0],a.inputs[1]);s=a.outputs[0]
            else: s=sc.outputs[0]
        return s
    nn=N.new('ShaderNodeVectorMath');nn.operation='NORMALIZE';L.new(acc(No.outputs[0]),nn.inputs[0]);sc=N.new('ShaderNodeVectorMath');sc.operation='SCALE';L.new(nn.outputs[0],sc.inputs[0]);L.new(na('ht','FLOAT'),sc.inputs['Scale']);a=N.new('ShaderNodeVectorMath');L.new(acc(P_.outputs[0]),a.inputs[0]);L.new(sc.outputs[0],a.inputs[1]);b=N.new('ShaderNodeVectorMath');L.new(a.outputs[0],b.inputs[0]);L.new(na('off','FLOAT_VECTOR'),b.inputs[1])
    sp_=N.new('GeometryNodeSetPosition');L.new(I.outputs[0],sp_.inputs['Geometry']);L.new(b.outputs[0],sp_.inputs['Position']);L.new(sp_.outputs[0],O.inputs[0]);return t
FOL=follow()
def stick(name,tri,bw,ht,offv,faces,mats,midx=None,smooth=True,extra=()):
    """render script"""
    tri=np.asarray(tri);bw=np.asarray(bw);nn=(EN[TR[tri]]*bw[...,None]).sum(1);nn/=np.linalg.norm(nn,axis=1)[:,None]+1e-12;pos=(EV[TR[tri]]*bw[...,None]).sum(1)+nn*np.asarray(ht)[:,None]+offv
    m=D.meshes.new(name);m.from_pydata(pos,[],faces if isinstance(faces,list) else faces.tolist())
    for x in mats: m.materials.append(x)
    if midx is not None: m.polygons.foreach_set('material_index',midx)
    if smooth: m.shade_smooth()
    o=put(D.objects.new(name,m))
    for k in range(3): attr(o,'i%d'%k,TR[tri][:,k],'INT')
    attr(o,'bw',bw,'FLOAT_VECTOR');attr(o,'ht',ht);attr(o,'off',offv,'FLOAT_VECTOR')
    for nm,v in extra: attr(o,nm,v)
    md=o.modifiers.new('跟着大衣','NODES');md.node_group=FOL;return o
def rb(k): a=rng.random((k,2));s=a.sum(1)>1;a[s]=1-a[s];return np.c_[1-a.sum(1),a]

cand=np.where((outer|(EA['facing'][TR].mean(1)>.5))&(tc[:,2]>.05))[0];cand=np.array([i for i in cand if free(tc[i],tn[i],.004)])
pk=rng.choice(cand,HAIR,p=ar[cand]/ar[cand].sum());bw=rb(HAIR);nn=tn[pk];wt=EA['wet'][TR[pk]].mean(1);L_=.0011*np.exp(rng.normal(.25,.45,HAIR))*(1-.45*np.clip(wt*1.3,0,1));tg=rng.normal(0,1,(HAIR,3));tg[:,2]-=.55;dr=nn*rng.uniform(.25,1.1,HAIR)[:,None]+tg*.62;dr/=np.linalg.norm(dr,axis=1)[:,None];sd=np.cross(dr,rng.normal(0,1,(HAIR,3)));sd/=np.linalg.norm(sd,axis=1)[:,None];cu=rng.normal(0,.45,(HAIR,3))*L_[:,None];w_=.000030*rng.uniform(.7,1.5,HAIR)[:,None]
O4=np.stack([-sd*w_-nn*.0003,sd*w_-nn*.0003,dr*L_[:,None]*.6+cu*.25+sd*w_*.6,dr*L_[:,None]+cu],1).reshape(-1,3);i0=np.arange(HAIR)[:,None]*4;fa=np.concatenate([i0+[0,1,2],i0+[0,2,3]]);stick('大衣_绒',np.repeat(pk,4),np.repeat(bw,4,0),np.zeros(HAIR*4),O4,fa,[fur],extra=[('rnd',np.repeat(rng.random(HAIR),4))])

import bmesh
def ico(k): bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=k,radius=1);v=np.array([x.co for x in bm.verts]);f=np.array([[x.index for x in q.verts] for q in bm.faces]);bm.free();return v,f
IV,IF=ico(2)
up=np.where((tn[:,2]>.10)&(tc[:,2]>.70)&outer)[0];up=np.array([i for i in up if free(tc[i],(0,0,1),1.) and free(tc[i],tn[i],.02)]);pw=ar[up]*np.clip(tn[up,2],.05,1)**1.2*np.clip((tc[up,2]-.68)/.2,.02,1);nd,ns=600,150
pk=rng.choice(up,nd+ns,p=pw/pw.sum());bw=rb(nd+ns);tri=[];BW=[];HT=[];OF=[];FA=[];MI=[];b0=0
for k in range(nd+ns):
    N_=tn[pk[k]];e1=np.cross(N_,[.3,.8,.5]);e1/=np.linalg.norm(e1);e2=np.cross(N_,e1)
    if k<nd: r=min(.0021,.00050*math.exp(rng.normal(.25,.55)));v=IV*[1,1,.86];v=v.copy();v[:,2]=np.maximum(v[:,2],-.55);lift=.50;asp=(rng.uniform(.9,1.15),rng.uniform(.9,1.15))
    else:
        r=min(.0026,.00085*math.exp(rng.normal(.2,.42)));ph=rng.uniform(0,9,3);v=IV*(1+.26*np.sin(IV@[3.1,2.2,1.7]*1.9+ph[0])+.18*np.sin(IV@[-2.3,4.1,2.9]*2.3+ph[1])+.10*np.sin(IV@[6.,-5.,7.]+ph[2]))[:,None]*[1,1,.72];lift=.42;asp=(1.1,.9)
    tri+= [pk[k]]*len(v);BW+=[bw[k]]*len(v);HT+=[r*lift]*len(v);OF.append((v[:,:1]*e1*asp[0]+v[:,1:2]*e2*asp[1]+v[:,2:]*N_)*r);FA.append(IF+b0);MI+=[0 if k<nd else 1]*len(IF);b0+=len(v)
stick('大衣_水雪',tri,BW,HT,np.concatenate(OF),np.concatenate(FA),[drop,snow],MI)

def scale_mesh():
    vs=[(0,0,0)];n_,rg=48,6
    for j in range(1,rg+1):
        for k in range(n_):
            a=2*math.pi*k/n_;c=math.cos(a);fr=max(0,-c);r=(1-.22*fr**2+(.05*abs(math.sin(a*8.5)) if c<-.35 else 0))*j/rg;vs.append((r*c*1.1,r*math.sin(a),0))
    f=[(0,1+k,1+(k+1)%n_) for k in range(n_)]
    for j in range(rg-1):
        for k in range(n_): a=1+j*n_+k;b=1+j*n_+(k+1)%n_;f+=[(a,a+n_,b+n_),(a,b+n_,b)]
    return np.array(vs),np.array(f)
FV,FF=scale_mesh()
view=np.array([.55,.80,.25]);view/=np.linalg.norm(view)
def spots(mask,k):
    c=np.where(mask&outer&(tn@view>.45))[0];c=np.array([i for i in c if free(tc[i],tn[i],.05) and free(tc[i],view,1.2)]);out=[]
    if not len(c): return out
    for _ in range(400):
        i=rng.choice(c,p=ar[c]/ar[c].sum())
        if all(np.linalg.norm(tc[i]-tc[j])>.022 for j in out): out.append(i)
        if len(out)==k: break
    return out
loopv=UVe[TL].mean(1)-off[PE];cuff=((PE==3)|(PE==4))&(loopv[:,1]<-.44);hm=(EA['hem'][TR].mean(1)<.16)&(PE<3);sc_=spots(cuff,4)+spots(hm,3)+spots((PE<3)&(tc[:,2]>.6)&(tc[:,2]<.85)&(loopv[:,1]>.3),1);print('## 鱼鳞',[tuple(tc[i].round(3)) for i in sc_])
tri=[];BW=[];HT=[];OF=[];FA=[];UV_=[];b0=0
for i in sc_:
    r=rng.uniform(.0042,.0068);N_=tn[i];a=rng.uniform(0,6.28);e1=np.cross(N_,[.3,.8,.5]);e1/=np.linalg.norm(e1);e2=np.cross(N_,e1);d1=e1*math.cos(a)+e2*math.sin(a);d2=np.cross(N_,d1);q=(FV**2).sum(1);z=.0012/r*.6+.11*q+.10*FV[:,0]*FV[:,1]+.22*np.clip(FV[:,0]-.3,0,1)*rng.uniform(.3,1)
    tri+=[i]*len(FV);BW+=[(1/3,)*3]*len(FV);HT+=[0]*len(FV);OF.append((FV[:,:1]*d1+FV[:,1:2]*d2+z[:,None]*N_)*r);FA.append(FF+b0);UV_.append(FV[:,:2]);b0+=len(FV)
if tri:
    o=stick('大衣_鳞',tri,BW,HT,np.concatenate(OF),np.concatenate(FA),[fish]);u=o.data.uv_layers.new(name='鳞');vi=np.zeros(len(o.data.loops),int);o.data.loops.foreach_get('vertex_index',vi);u.data.foreach_set('uv',np.concatenate(UV_)[vi].ravel())

TUV=UVe[TL]
def locate(pid,xy):
    c=np.where(outer&(PE==pid))[0];a=TUV[c]-off[pid];p_=np.asarray(xy);d=(a[:,1,1]-a[:,2,1])*(a[:,0,0]-a[:,2,0])+(a[:,2,0]-a[:,1,0])*(a[:,0,1]-a[:,2,1]);d=np.where(abs(d)<1e-12,1e-12,d)
    u=((a[:,1,1]-a[:,2,1])*(p_[0]-a[:,2,0])+(a[:,2,0]-a[:,1,0])*(p_[1]-a[:,2,1]))/d;v=((a[:,2,1]-a[:,0,1])*(p_[0]-a[:,2,0])+(a[:,0,0]-a[:,2,0])*(p_[1]-a[:,2,1]))/d;w=1-u-v;k=np.argmax(np.minimum(np.minimum(u,v),w));b=np.clip([u[k],v[k],w[k]],0,1);return c[k],b/b.sum()

nx,ny=33,12
for pid,sg in((1,1),(2,-1)):
    tri=[];BW=[];HT=[];uv_=[];fa=[]
    for top in(1,0):
        for j in range(ny+1):
            for i in range(nx+1):
                a,b=i/nx,j/ny;x=.070+.165*a;y=.400+.014*a-.058*b;e=min(a*.165,(1-a)*.165,(1-b)*.058)
                if b>.6:
                    for s_ in(0,1):
                        dx=(a if s_==0 else 1-a)*.165;dy=(1-b)*.058
                        if dx<.018 and dy<.018:
                            q_=np.array([.018-dx,.018-dy]);m_=max(q_);l_=np.linalg.norm(q_)
                            if l_>1e-9: q_=q_*(m_/l_);x=.070+.165*((.018-q_[0])/.165 if s_==0 else 1-(.018-q_[0])/.165);y=.400+.014*a-(.058-(.018-q_[1]))
                k,w=locate(pid,(x,y));tri.append(k);BW.append(w);curl=.0030*b**2*(1+.6*math.sin(a*5+pid));HT.append((.0014+curl) if not top else .0014+curl+.0032*min(1,max(0,e)/.0022)**.5+(-.0022 if b==0 else 0));uv_.append((x+.3,y+.2))
    m_=(nx+1)*(ny+1);g_=lambda i,j,t:(0 if t else m_)+j*(nx+1)+i
    for j in range(ny):
        for i in range(nx): fa+=[(g_(i,j,1),g_(i+1,j,1),g_(i+1,j+1,1),g_(i,j+1,1))[::-sg],(g_(i,j,0),g_(i+1,j,0),g_(i+1,j+1,0),g_(i,j+1,0))[::sg]]
    bd=[(i,0) for i in range(nx)]+[(nx,j) for j in range(ny)]+[(i,ny) for i in range(nx,0,-1)]+[(0,j) for j in range(ny,0,-1)]
    for a_,b_ in zip(bd,bd[1:]+bd[:1]): fa.append((g_(*a_,1),g_(*b_,1),g_(*b_,0),g_(*a_,0))[::sg])
    K_=len(tri);o=stick('大衣_袋盖%d'%pid,tri,BW,HT,np.zeros((K_,3)),fa,[wool],extra=[('hem',np.full(K_,.5)),('wet',np.zeros(K_)),('out',np.ones(K_)),('facing',np.zeros(K_)),('seam',np.array([0.]*K_))]);u=o.data.uv_layers.new(name='呢');vi=np.zeros(len(o.data.loops),int);o.data.loops.foreach_get('vertex_index',vi);u.data.foreach_set('uv',np.array(uv_)[vi].ravel())

PR=[(0,.20),(.30,.19),(.55,.21),(.72,.30),(.88,.33),(.97,.27),(1,.17),(.96,.05),(.80,.0),(0,.0)];nr=40
def button():
    v=[];f=[]
    for r_,h in PR:
        for k in range(nr): a=2*math.pi*k/nr;v.append((r_*math.cos(a),r_*math.sin(a),h))
    for j in range(len(PR)-1):
        for k in range(nr): f.append((j*nr+k,(j+1)*nr+k,(j+1)*nr+(k+1)%nr,j*nr+(k+1)%nr))
    mi=[0]*len(f)
    for (x0,y0),(x1,y1) in(((-.15,-.15),(.15,.15)),((-.15,.15),(.15,-.15))):
        d=np.array([x1-x0,y1-y0]);d=d/np.linalg.norm(d);s=np.array([-d[1],d[0]])
        for o_ in(-.045,.0,.045):
            b=len(v)
            for t in np.linspace(0,1,7):
                q=np.array([x0,y0])*(1-t)+np.array([x1,y1])*t+s*o_;h=.185+.075*math.sin(math.pi*t)**.5
                for a in range(6): v.append((q[0]+s[0]*.026*math.cos(a*math.pi/3),q[1]+s[1]*.026*math.cos(a*math.pi/3),h+.026*math.sin(a*math.pi/3)))
            for i in range(6):
                for a in range(6): f.append((b+i*6+a,b+i*6+(a+1)%6,b+i*6+6+(a+1)%6,b+i*6+6+a));mi.append(1)
    return np.array(v),f,mi
BV,BF,BM=button();tri=[];BW=[];HT=[];OF=[];FA=[];MI=[];b0=0
spec=[(1,(.0,.535),.0115),(1,(.0,.415),.0115),(1,(.0,.295),.0115)]+[(p_,(.31*.77,-(.56-.030-.021*k)),.0078) for p_ in(3,4) for k in range(3)]
for pid,xy,r in spec:
    k,w=locate(pid,xy);N_=tn[k];e1=np.cross(N_,[.13,.2,.9]);e1/=np.linalg.norm(e1);e2=np.cross(N_,e1)
    tri+=[k]*len(BV);BW+=[w]*len(BV);HT+=[.0012]*len(BV);OF.append((BV[:,:1]*e1+BV[:,1:2]*e2+BV[:,2:]*N_)*r);FA+=[tuple(i+b0 for i in f) for f in BF];MI+=BM;b0+=len(BV)
thr=new('羊绒大衣扣线');NT(thr).p.inputs['Base Color'].default_value=(.012,.012,.014,1);stick('大衣_扣子',tri,BW,HT,np.concatenate(OF),FA,[horn,thr],MI)

for o in col.all_objects:
    if o.type=='MESH': print('##',o.name,len(o.data.vertices),'点',len(o.data.polygons),'面')
S.frame_set(1);dg.update()
for i in D.images:
    if i.users and i.source=='FILE' and not i.packed_file:
        try: i.pack()
        except Exception as e: print('## 没打包',i.name,e)
OUT=os.environ.get('OUT',ROOT+'/cluster/props/coat_chair.blend')
D.libraries.write(OUT,{col},compress=True,fake_user=True);print('## 存',OUT,round(os.path.getsize(OUT)/1e6,1),'MB',[(i.name,tuple(i.size)) for i in D.images if i.users])
