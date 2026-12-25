"""render script"""
import os,sys; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.abspath(os.path.join(H,'..','..','lib')))
import bpy,bmesh,math,random,json
import numpy as np
from mathutils import Vector as V,Matrix,noise
from mathutils.bvhtree import BVHTree
import s05 as S,room05 as R,text3d as T
D=bpy.data;sc=bpy.context.scene;rnd=random.Random(501)
N=S.begin('05-01');R.setup(near=(.8,-1.2,.46))
RING=[(8.0,8.95),(9.25,9.7)];PICK=9.7
def smooth(a,b,x):x=max(0,min(1,(x-a)/(b-a)));return x*x*(3-2*x)
def ring(t):
    """render script"""
    return max([0]+[min(1,(t-a)/.07) if t<=b else math.exp(-(t-b)*4.5) for a,b in RING if t>=a])
def link(o):sc.collection.objects.link(o);return o
def fr(o,path,f,v):setattr(o,path,v);o.keyframe_insert(path,frame=f)
def mesh(name,vs,fs,mat):
    me=D.meshes.new(name);me.from_pydata([tuple(map(float,v)) for v in vs],[],[tuple(map(int,q)) for q in fs]);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.materials.append(mat);return me

def leaf(at,rz):
    src=D.objects['卧室门'];new={}
    for o in [src,*src.children_recursive]:c=o.copy();link(c);new[o]=c
    for o,c in new.items():
        if o.parent in new:c.parent=new[o.parent];c.matrix_parent_inverse=o.matrix_parent_inverse.copy()
    r=new[src];r.location=at;r.rotation_mode='XYZ';r.rotation_euler=(0,0,rz);r.scale=(1,.9275/.88,2.388/2.18);r.name='t1_门扇';return r
leaf((4.6,-.9285,.006),0);DN=leaf((4.6,.9285,.006),math.pi)
for f in range(1,S.f(5.0)+1,2):
    t=(f-1)/30;a=2.0+6*smooth(.2,1.5,t)+62*smooth(1.1,3.3,t)+6*smooth(2.8,4.9,t)
    DN.rotation_euler.z=math.pi-math.radians(a);DN.keyframe_insert('rotation_euler',index=2,frame=f)

PIV=Matrix.Translation((1.55,.55,0));ROT=PIV@Matrix.Rotation(math.radians(66),4,'Z')@PIV.inverted()
for n in('扶手椅B','毛巾'):o=D.objects[n];o.matrix_world=ROT@o.matrix_world
bpy.context.view_layer.update()

def mat(name):
    m=D.materials.new(name);m.use_nodes=True;nt=m.node_tree;return m,nt,next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
class Nd:
    """render script"""
    def __init__(s,nt):s.nt=nt
    def new(s,k,**p):
        n=s.nt.nodes.new('ShaderNode'+k)
        for a,b in p.items():setattr(n,a,b)
        return n
    def put(s,n,i,v):
        if hasattr(v,'is_output'):s.nt.links.new(v,n.inputs[i])
        else:n.inputs[i].default_value=v
    def m(s,op,a,b=0.,c=None):
        n=s.new('Math',operation=op);s.put(n,0,a);s.put(n,1,b)
        if c is not None:s.put(n,2,c)
        return n.outputs[0]
    def step(s,x,a,b,c=0.,d=1.):
        n=s.new('MapRange',interpolation_type='SMOOTHSTEP')
        if a>b:a,b,c,d=b,a,d,c
        for i,v in enumerate((x,a,b,c,d)):s.put(n,i,v)
        return n.outputs[0]
    def noise(s,vec,scale,rot=0.,sc_=(1,1,1),detail=2.):
        mp=s.new('Mapping');s.put(mp,0,vec);mp.inputs['Rotation'].default_value=(0,0,rot);mp.inputs['Scale'].default_value=sc_
        n=s.new('TexNoise');s.put(n,'Vector',mp.outputs[0]);n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail;return n.outputs[0]
    def attr(s,name):return s.new('Attribute',attribute_name=name).outputs['Fac']
def paper():
    """render script"""
    m,nt,b,out=mat('t1_湿面膜');q=Nd(nt);uv=q.new('TexCoord').outputs['UV'];e=q.attr('边');h=q.attr('离桌')
    fib=q.m('ADD',q.noise(uv,1500,.45,(1,.09,1)),q.noise(uv,1300,-.62,(1,.10,1)));clump=q.noise(uv,260,.2,(1,.45,1),3);wet=q.noise(uv,55,0,(1,1,1),3)
    thick=q.step(q.m('MULTIPLY_ADD',clump,.55,q.m('MULTIPLY',fib,.35)),.42,.80)
    stuck=q.step(q.m('ADD',h,q.m('MULTIPLY',q.m('SUBTRACT',wet,.5),.004)),.0032,.0008)
    sep=q.new('SeparateXYZ');q.put(sep,0,uv);k=2*math.pi/.0021
    dots=q.m('MULTIPLY',q.m('SINE',q.m('MULTIPLY',q.m('ADD',sep.outputs[0],sep.outputs[1]),k*.7071)),q.m('SINE',q.m('MULTIPLY',q.m('SUBTRACT',sep.outputs[0],sep.outputs[1]),k*.7071)))
    band=q.m('MULTIPLY',q.step(e,.0012,.0020),q.step(e,.0062,.0052));press=q.m('MULTIPLY',band,q.step(dots,.05,.55))
    alpha=q.m('SUBTRACT',q.m('MULTIPLY_ADD',thick,.26,.64),q.m('MULTIPLY',stuck,.30));alpha=q.m('SUBTRACT',alpha,q.m('MULTIPLY',press,.16))
    b.inputs['Base Color'].default_value=(.80,.79,.75,1);b.inputs['IOR'].default_value=1.38;b.inputs['Coat IOR'].default_value=1.36;b.inputs['Coat Weight'].default_value=1.
    q.put(b,'Roughness',q.step(wet,.35,.65,.30,.52));q.put(b,'Coat Roughness',q.step(wet,.40,.62,.035,.20))
    hgt=q.m('ADD',q.m('MULTIPLY',fib,.35),q.m('MULTIPLY',clump,.8));hgt=q.m('ADD',q.m('MULTIPLY',hgt,q.step(wet,.40,.66,.30,1.)),q.m('MULTIPLY',press,-1.6))
    bp=q.new('Bump');bp.inputs['Strength'].default_value=.55;bp.inputs['Distance'].default_value=.00016;q.put(bp,'Height',hgt);q.put(b,'Normal',bp.outputs[0])
    b2=q.new('Bump');b2.inputs['Strength'].default_value=.35;b2.inputs['Distance'].default_value=.00016;q.put(b2,'Height',hgt);q.put(b,'Coat Normal',b2.outputs[0])
    tl=q.new('BsdfTranslucent');tl.inputs[0].default_value=(.86,.82,.74,1);q.put(tl,'Normal',bp.outputs[0]);tr=q.new('BsdfTransparent');tr.inputs[0].default_value=(.93,.92,.90,1)
    a=q.new('MixShader');a.inputs[0].default_value=.42;q.put(a,1,b.outputs[0]);q.put(a,2,tl.outputs[0]);x=q.new('MixShader');q.put(x,0,alpha);q.put(x,1,tr.outputs[0]);q.put(x,2,a.outputs[0]);q.put(out,0,x.outputs[0]);return m
def clear(name,ior,col=(1,1,1,1)):
    m,nt,b,_=mat(name)
    for k,v in(('Base Color',col),('Roughness',0.),('IOR',ior),('Transmission Weight',1.)):b.inputs[k].default_value=v
    return m
MP=paper();MG=clear('t1_精华水',1.37,(.98,.97,.93,1));MW=clear('t1_水珠',1.333)

def ball(sub):
    b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=sub,radius=1);r=np.array([v.co[:] for v in b.verts]),np.array([[v.index for v in f.verts] for f in b.faces]);b.free();return r
BV,BF=ball(3)
def beads(name,pts,mt):
    """render script"""
    vs=[];fs=[];k=0
    for p,n,r,fl in pts:
        n=V(n).normalized();M=n.to_track_quat('Z','Y').to_matrix();u=np.array(BV)
        w=1+.16*np.sin(u[:,0]*2.3+r*9e3)*np.cos(u[:,1]*1.9+r*7e3);u=u*np.stack([w,w*.92,np.where(u[:,2]>0,fl,fl*.25)],1)*r
        vs.append(u@np.array(M).T+np.array(p));fs.append(BF+k);k+=len(BV)
    return link(D.objects.new(name,mesh(name,np.concatenate(vs),np.concatenate(fs),mt)))
Z=np.load(os.path.join(H,'masks.npz'));MASK={};ALLP=[]
for n in('near','mid','dome'):
    v,f,uv,e,h=(Z[n+'_'+k] for k in('v','f','uv','e','h'));me=mesh('t1_面膜_'+n,v,f,MP);o=link(D.objects.new('t1_面膜_'+n,me));MASK[n]=o
    li=np.empty(len(me.loops),'i4');me.loops.foreach_get('vertex_index',li);me.uv_layers.new(name='UV').data.foreach_set('uv',uv[li].astype('f4').ravel())
    for a,x in(('边',e),('离桌',h)):me.attributes.new(a,'FLOAT','POINT').data.foreach_set('value',x.astype('f4'))
    s=o.modifiers.new('s','SUBSURF');s.levels=1;s.render_levels=2
    if n!='dome':ALLP.append(v[::7])
    nor=np.empty(len(v)*3,'f4');me.vertices.foreach_get('normal',nor);nor=nor.reshape(-1,3);r=random.Random(n);P=[]
    if nor[:,2].mean()<0:nor=-nor
    low=np.argsort(h+np.array([.006*noise.noise(V(p)*40) for p in v]))[:len(v)//2]
    for i in range(95 if n!='dome' else 45):
        j=int(r.choice(low)) if i%4 else r.randrange(len(v));a=.00035+.0016*r.random()**3.2;P.append((v[j]+nor[j]*a*.10,nor[j],a,.42))
    beads('t1_精华_'+n,P,MG)

TC=D.objects['亚麻桌布'];TC.data=TC.data.copy();mw=np.array(TC.matrix_world);co=np.empty(len(TC.data.vertices)*3,'f4');TC.data.vertices.foreach_get('co',co);co=co.reshape(-1,3)@mw[:3,:3].T+mw[:3,3]
A=np.concatenate(ALLP);near=np.abs(co-np.array((.93,-1.17,.46))).max(1)<.30;wt=np.zeros(len(co),'f4')
wt[near]=[1-min(1,max(0,(np.linalg.norm(A[:,:2]-p[:2],axis=1).min()-.004)/.022)) if p[2]>.44 else 0 for p in co[near]]
TC.data.attributes.new('洇','FLOAT','POINT').data.foreach_set('value',wt)
m=TC.data.materials[0].copy();TC.data.materials[0]=m;q=Nd(m.node_tree);b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');P_=q.new('NewGeometry').outputs['Position']
w=q.step(q.m('ADD',q.attr('洇'),q.m('MULTIPLY',q.m('SUBTRACT',q.noise(P_,60,0,(1,1,1),4),.5),.9)),.40,.62)
for k,mul in(('Base Color',.60),('Roughness',.55)):
    i=b.inputs[k];old=i.links[0].from_socket if i.links else None
    if k=='Base Color':
        x=q.new('Mix',data_type='RGBA',blend_type='MULTIPLY');q.put(x,0,w);q.put(x,6,old or tuple(i.default_value));x.inputs[7].default_value=(mul,mul*.98,mul*.94,1);q.put(b,k,x.outputs[2])
    else:q.put(b,k,q.m('MULTIPLY',old or i.default_value,q.step(w,0,1,1.,mul)))

def spoon():
    L=.132;n=28;m_=14;top=[];c=lambda x:(x-.5)
    for i in range(n+1):
        u=i/n;y=(u-.5)*L
        if u<.34:s=u/.34;wd=.0140*math.sin(math.pi*min(1,.06+.90*s))**.62;d=-.0050*math.sin(math.pi*s)**.8;z=.0052-.0012*s
        else:s=(u-.34)/.66;wd=.0022+.0045*s**2.2 if s<.93 else (.0061)*math.sqrt(max(.02,1-((s-.93)/.07)**2));d=.0006;z=.0040+.0075*math.sin(math.pi*min(1,s*1.02))**1.0*(1-s*.55)+.001*s
        if .30<u<.40:wd=max(.0024,wd*(1-.5*smooth(.30,.34,u)) if u<.34 else .0026)
        for j in range(m_+1):x=2*j/m_-1;top.append((wd*x,y,z+d*(1-x*x)))
    vs=top;fs=[(i*(m_+1)+j,i*(m_+1)+j+1,(i+1)*(m_+1)+j+1,(i+1)*(m_+1)+j) for i in range(n) for j in range(m_)]
    o=link(D.objects.new('t1_小勺',mesh('t1_小勺',vs,fs,D.materials['pr_silver'])));k=o.modifiers.new('厚','SOLIDIFY');k.thickness=.0011;k.offset=-1;s=o.modifiers.new('s','SUBSURF');s.levels=1;s.render_levels=2;return o
SP=spoon();SP.location=(.798,-1.005,.4602);SP.rotation_euler=(0,0,math.radians(172))

def tremble(o,amp,rot,seed):
    r=random.Random(seed);l=o.location.copy();e=o.rotation_euler.copy()
    for f in range(S.f(7.96),S.f(11.2)+1):
        a=ring((f-1)/30);a=0 if a<.01 else a
        o.location=l+V((r.uniform(-1,1)*amp*a,r.uniform(-1,1)*amp*a,r.random()*amp*.7*a));o.rotation_euler=(e.x+r.uniform(-1,1)*rot*a,e.y+r.uniform(-1,1)*rot*a,e.z+r.uniform(-1,1)*rot*.4*a)
        o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
tremble(SP,.00045,.016,1);tremble(D.objects['pr_fork'],.0003,.008,2);tremble(D.objects['pr_knife'],.0003,.006,3);tremble(R.PHONE,.00035,.002,4)
for i,a in enumerate((1.,.8,.9)):
    R.pulse(i,'ripple',[(0,.03),(7.9,.03)]+[((f-1)/30,.03+a*ring((f-1)/30)*math.cos(2*math.pi*4.6*((f-1)/30-8.0))) for f in range(S.f(8.0),S.f(11.4))]+[(11.5,.03)])

blink=[(0,0),(7.99,0)]
for t in(8.02,8.40,8.78,9.27,9.60):blink+=[(t,0),(t+.05,1.25),(t+.13,1.1),(t+.27,.03)]
blink=[x for x in blink if x[0]<PICK]+[(PICK,.0),(PICK+.10,1.15),(PICK+.5,.85),(14.5,.85)]
R.led(blink)
pl=D.materials['phone_led_LOOK'].node_tree.nodes;pb=next(n for n in pl if n.type=='BSDF_PRINCIPLED').inputs['Emission Strength']
for t,v in((0,0),(PICK,0),(PICK+.06,5.),(14.5,5.)):pb.default_value=v;pb.keyframe_insert('default_value',frame=S.f(t))

TW=D.objects['毛巾'];TW.data=TW.data.copy();m=TW.data.materials[0].copy();TW.data.materials[0]=m
pb=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
for k,v in(('Coat Weight',.35),('Coat Roughness',.28),('Sheen Weight',.15)):
    if not pb.inputs[k].links:pb.inputs[k].default_value=v
dg=bpy.context.evaluated_depsgraph_get();me=D.meshes.new_from_object(TW.evaluated_get(dg));me.transform(TW.matrix_world);TV=[v.co.copy() for v in me.vertices]
FRONT=[p for p in TV if (p-V((1.55,.55,p.z))).dot(V((.30,-1,0)))>0];HEM=[]
for p in sorted(FRONT,key=lambda p:p.z):
    if all((p.xy-h.xy).length>.028 for h in HEM) and p.z<min(x.z for x in FRONT if (x.xy-p.xy).length<.05)+.004:HEM.append(p)
def drop(name,r):
    """render script"""
    vs=np.array(BV)*r;u=np.clip(BV[:,2:],0,1);vs[:,:2]*=1-.55*u**1.3;vs[:,2:]*=1+.75*u;return link(D.objects.new(name,mesh(name,vs,BF,MW)))
HEM.sort(key=lambda p:-p.x);HERO=HEM[len(HEM)//2] if HEM else V((1.7,.1,.4))
for i,p in enumerate(HEM):
    if p is not HERO:o=drop('t1_挂珠',.0016+.0012*rnd.random());o.location=p-V((0,0,.0012))
FALL=4.35;o=drop('t1_落下的一滴',.0033);z0=HERO.z-.003;hit,l,*_=sc.ray_cast(dg,HERO-V((0,0,.02)),V((0,0,-1)));z1=l.z if hit else .02
for t,s in((0,.35),(3.2,.6),(4.0,.92),(FALL,1.)):fr(o,'scale',S.f(t),(s,s,s*(1+.25*(t==FALL))));fr(o,'location',S.f(t),(HERO.x,HERO.y,z0-.002*(t==FALL)))
f0=S.f(FALL);n=int(math.sqrt(2*(z0-z1)/9.81)*30)+1
for k in range(1,n+1):fr(o,'location',f0+k,(HERO.x,HERO.y,max(z1-.004,z0-.002-.5*9.81*(k/30)**2)));fr(o,'scale',f0+k,(1,1,1.02))
print('## 水滴',f0,'落地',f0+n,'从',tuple(HERO),'到',z1,'挂珠',len(HEM));fr(o,'scale',f0+n+1,(.0001,)*3);T._interp(o,'LINEAR')

E=json.load(open(os.path.join(H,'handover.json'),encoding='utf-8'));EP,SPK=V(E['camera']),V(E['target'])
cam=S.camera([
 (0.0,(6.05,.34,.075),(4.2,.10,.40),32,(4.75,.05,.02)),
 (1.4,(5.50,.31,.080),(3.6,.10,.44),32,(4.6,.05,.2)),
 (2.6,(4.66,.25,.150),(2.6,.05,.52),33,(3.0,.05,.4)),
 (3.5,(3.40,.05,.40),(1.80,.02,.60),36,(1.85,.15,.55)),
 (4.4,(2.42,-.20,.58),(1.50,-.05,.58),40,(1.75,.10,.50)),
 (5.2,(1.86,-.36,.64),(1.05,-.72,.54),44,(1.0,-1.0,.48)),
 (6.0,(1.50,-.46,.65),(.90,-1.08,.49),50,(.92,-1.08,.485)),
 (7.2,(1.29,-.53,.655),(.80,-1.18,.51),52,(.88,-1.12,.485)),
 (8.0,(1.14,-.565,.68),(.42,-1.36,.56),50,(.55,-1.40,.58)),
 (8.8,(.82,-.63,.73),(-.35,-1.85,.60),46,(-.3,-1.7,.6)),
 (9.7,(.22,-.78,.80),(-1.05,-2.42,.65),44,(-1.36,-2.65,.655)),
 (10.9,(-.45,-1.18,.83),(-1.33,-2.62,.65),48,(-1.38,-2.66,.655)),
 (12.1,(-.93,-1.78,.82),(-1.345,-2.67,.652),54,(-1.36,-2.68,.654)),
 (13.4,tuple(SPK+(EP-SPK)*1.42),tuple(SPK),60,tuple(SPK)),
 (14.5,tuple(EP),tuple(SPK),60,tuple(SPK))],shake=.35,fstop=5.6,roll=[(0,.8),(2.6,-.5),(5.2,.6),(9.0,-1.2),(12,-.4),(13.4,0),(14.5,0)],seed=8)
S.key(cam.data.dof,'aperture_fstop',[(0,4.),(5.2,4.),(6.2,5.6),(8.6,5.6),(9.8,4.),(12.4,5.),(14.5,5.6)])

def lamp(o,pairs):S.key(o.data,'energy',pairs)
for g in('灯_门厅',):S.dim(g,[(0,0)])
for n in('灯_台灯.005','灯_画灯.002'):D.objects[n].data.energy=0
lamp(R._area('门里的光',(2.7,.42,1.35),(5.2,.12,.02),1,(.10,.10),(1.,.60,.26)),[(0,9),(1.6,11),(2.8,7),(3.8,0),(14.5,0)])
lamp(R.key((.75,.05,1.25),(1.6,.12,.62),1),[(0,.4),(2.4,1.2),(3.6,3.2),(4.6,3.0),(5.8,.5),(6.4,0),(14.5,0)])
K=R.key((.10,-2.15,1.02),(.86,-1.16,.49),1);lamp(K,[(0,.3),(4.2,.8),(5.8,4.2),(7.9,4.0),(9.0,1.8),(10.6,.35),(14.5,.15)])
lamp(R.glow((-.30,-2.02,.64),(.40,-1.44,.58),1),[(0,.1),(5.4,.22),(7.0,.34),(8.9,.30),(10.4,.05),(14.5,.02)])
lamp(R.key((-1.95,-3.05,1.02),(-1.34,-2.66,.65),1),[(0,.15),(8.4,.3),(10.0,1.2),(12.6,1.5),(14.5,1.2)])
S.dim('灯_台灯',[(0,1),(5.0,.8),(7.9,.6),(9.6,.35),(14.5,.30)])
R.done(cam)
