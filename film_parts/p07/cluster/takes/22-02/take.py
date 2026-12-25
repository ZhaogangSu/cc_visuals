"""render script"""
import bpy,os,sys,math,random; HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.abspath(os.path.join(HERE,'../../..')); sys.path[:0]=[ROOT+'/cluster/lib',HERE]; import s22 as K, text3d as T
from mathutils import Vector as V,Euler
FR=K.init(390);D=bpy.data;S=bpy.context.scene;R=random.Random(2202)
import layout22 as Y
from layout22 import P,at,hero_w,clamp

K.off('pr_pen',*['pr_paper.%03d'%i for i in range(1,13)])
if '杂志' in D.collections:
    for o in D.collections['杂志'].objects: o.hide_render=True
MAP=K.prop('map_letters',(0,-.45,.022),0)
if not MAP: import map22
else:
    for i,o in enumerate(sorted((q for q in MAP.children_recursive if q.name.startswith('MAP_SHEET')),key=lambda q:q.name)):
        if i not in(0,1,2,6,7,9,12,13): continue
        vs=o.data.vertices;c0=max(vs,key=lambda v:v.co.z).co.copy();o.shape_key_add(name='Basis');k=o.shape_key_add(name='风')
        for v in vs: d=(v.co.xy-c0.xy).length;k.data[v.index].co=v.co+V((0,0,.0022*max(0,1-d/.07)**2))
        for f in range(1,391,3): k.value=max(0,.45+.55*K.noise(60+i,f/30*.9));k.keyframe_insert('value',frame=f)
bpy.context.view_layer.update();PAPER=[q for q in(MAP.children_recursive if MAP else ()) if q.type=='MESH' and q.name.startswith(('MAP_SHEET','MAP_HERO','MAP_TORN'))]
def top(x,y,miss=.030):
    h=[]
    for q in PAPER:
        I=q.matrix_world.inverted();ok,co,_,_=q.ray_cast(I@V((x,y,.3)),(I.to_3x3()@V((0,0,-1))).normalized())
        if ok: h.append((q.matrix_world@co).z)
    return max(h,default=miss)
import desk22 as W
K.shoes('sleep')
try: import s22_cloth;(getattr(s22_cloth,'blanket',None) or s22_cloth.blankets)('sleep',1)
except Exception as e: print('毯子还没有',e)

bk=D.objects['pr_bucket.001'];pw=D.objects['pr_water.001'];WM=pw.data.materials[0];bpy.context.view_layer.update();bb=[bk.matrix_world@V(q) for q in bk.bound_box];bx=pw.matrix_world@(sum((V(q) for q in pw.bound_box),V())/8);WZ=.9340;MI=bk.matrix_world.inverted();rim=[]
for i in range(96):
    a=2*math.pi*i/96;d0=V((math.cos(a),math.sin(a),0));ok,co,_,_=bk.ray_cast(MI@V((bx.x,bx.y,WZ)),(MI.to_3x3()@d0).normalized());rim.append(((bk.matrix_world@co)-V((bx.x,bx.y,WZ))).length if ok else .118)
rim=[min(q,.135) for q in rim];wv=[(bx.x,bx.y,WZ)];wf=[]
for j in range(1,13):
    for i in range(96): a=2*math.pi*i/96;q=(rim[i]+.0004)*j/12;wv.append((bx.x+q*math.cos(a),bx.y+q*math.sin(a),WZ+(.0012 if j==12 else 0)))
for i in range(96):
    k=(i+1)%96;wf.append((0,1+i,1+k));wf+=[(1+j*96+i,1+(j+1)*96+i,1+(j+1)*96+k,1+j*96+k) for j in range(11)]
me=D.meshes.new('WATER_TOP');me.from_pydata(wv,[],wf);me.shade_smooth();me.materials.append(WM);wo=D.objects.new('WATER_TOP',me);S.collection.objects.link(wo);pw.hide_render=True;print('## 桶内半径',round(min(rim),3),round(max(rim),3))
w=WM;nt=w.node_tree;n=nt.nodes;L=nt.links;WC=(bx.x+.012,bx.y-.008,WZ)
def M(op,a,b=None):
    q=n.new('ShaderNodeMath');q.operation=op
    for i,x in enumerate((a,b)):
        if x is None: continue
        if isinstance(x,(int,float)): q.inputs[i].default_value=x
        else: L.new(x,q.inputs[i])
    return q.outputs[0]
g=n.new('ShaderNodeNewGeometry');vm=n.new('ShaderNodeVectorMath');vm.operation='DISTANCE';L.new(g.outputs['Position'],vm.inputs[0]);vm.inputs[1].default_value=WC;d=vm.outputs['Value']
ph=n.new('ShaderNodeValue');am=n.new('ShaderNodeValue');nn=n.new('ShaderNodeTexNoise');nn.noise_dimensions='4D';nn.inputs['Scale'].default_value=16;nn.inputs['Detail'].default_value=1;L.new(g.outputs['Position'],nn.inputs['Vector'])
DR=(97,117)
for f in range(80,135):
    ph.outputs[0].default_value=f*.62;am.outputs[0].default_value=sum(math.exp(-(f-a)/11) for a in DR if f>=a)+.05;nn.inputs['W'].default_value=f*.022
    for q in(ph.outputs[0],am.outputs[0],nn.inputs['W']): q.keyframe_insert('default_value',frame=f)
hgt=M('ADD',M('MULTIPLY',M('MULTIPLY',M('SINE',M('SUBTRACT',M('MULTIPLY',d,620),ph.outputs[0])),am.outputs[0]),M('EXPONENT',M('MULTIPLY',d,-16))),M('MULTIPLY',nn.outputs[0],.9))
bp=n.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.55;bp.inputs['Distance'].default_value=.0011;L.new(hgt,bp.inputs['Height']);L.new(bp.outputs[0],n['Principled BSDF'].inputs['Normal'])

cam=K.camera(lens=75,fstop=5.6)

def hand(seed,t,k):
    return V((K.noise(seed,t*.42),K.noise(seed+1,t*.46),K.noise(seed+2,t*.5)))*k
def ease(x): return x*x*x*(x*(6*x-15)+10)
LOG=[]
def shot(a,b,keys,hold=.0012,depth=.30,seed=1,roll=0,fmax=32):
    """render script"""
    F=[k[0]*100 for k in keys];Ps=[V(k[1]) for k in keys];As=[V(k[2]) for k in keys];Ls=[V((k[3],0,0)) for k in keys];Fs=[V(k[4]) for k in keys];pq=None;c=cam.data
    for f in [a-.49]+list(range(a,b+1))+[b+.49]:
        x=(f-a)/(b-a);x=clamp(x,-.02,1.02);u=100*(.30*x+.70*ease(clamp(x)));t=f/30
        p=K._spl(Ps,F,u)+hand(seed,t,hold);q_=K._spl(As,F,u)+hand(seed+9,t,hold*1.6);z=K._spl(Fs,F,u);l=K._spl(Ls,F,u).x
        q=(q_-p).to_track_quat('-Z','Y')@Euler((0,0,math.radians(roll+.25*K.noise(seed+5,t*.4)))).to_quaternion()
        if pq and pq.dot(q)<0: q=-q
        pq=q.copy();d=max(.05,(z-p).dot((q_-p).normalized()));cam.location=p;cam.rotation_quaternion=q;c.lens=l;c.dof.focus_distance=d;c.dof.aperture_fstop=max(1.8,min(fmax,depth*l*l/(2*.025*d*1000)))
        cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f);c.keyframe_insert('lens',frame=f);c.dof.keyframe_insert('focus_distance',frame=f);c.dof.keyframe_insert('aperture_fstop',frame=f)
def hw(u,v,z): p=hero_w(u,v);return (p.x,p.y,top(p.x,p.y)+z)
w_=(W.where('pr_wedge')+W.where('pr_wedge.001'))/2;c2,c5=W.cup(2),W.cup(4)
shot(1,34,[(0,(-2.150,-1.372,.868),(w_.x,w_.y,.792),62,(w_.x+.055,w_.y,.815)),(1,(-2.205,-1.362,.854),(w_.x,w_.y-.006,.796),66,(w_.x+.030,w_.y,.822))],seed=3,depth=.30,fmax=16)
shot(35,88,[(0,(-1.560,-1.770,.905),(-2.345,-1.545,.800),50,W.cup(0)),(.5,(-1.540,-1.620,.945),(-2.360,-1.500,.795),46,W.cup(1)),(1,(-1.600,-1.460,1.060),(-2.380,-1.480,.790),44,c2)],seed=11,depth=.55,fmax=11)
o_=V((bx.x,bx.y,0));bp_=lambda x,y,z:o_+V((x,y,z))
shot(89,128,[(0,bp_(.770,.270,1.045),bp_(.015,-.015,.925),70,bp_(.045,0,.950)),(1,bp_(.700,.270,1.200),bp_(.005,-.010,.925),72,bp_(0,-.015,WZ))],seed=23,depth=.34,fmax=14)
g=lambda s,z=0,o=0:(at(s,o).x,at(s,o).y,top(at(s,o).x,at(s,o).y)+z)
shot(129,212,[(0,(1.400,-1.150,.560),(.960,-1.050,.060),50,g(.225)),(.38,(1.300,-1.110,.330),(.80,-1.050,.030),52,g(.36)),(1,(1.090,-1.075,.270),(.705,-1.050,.030),56,g(.50))],seed=31,depth=.50,fmax=22)
shot(213,282,[(0,(-.455,-1.060,.270),(-.492,-.660,.030),58,g(2.025)),(1,(-.462,-.995,.245),(-.494,-.615,.030),60,g(2.04))],seed=41,depth=.50,fmax=22)
tear=D.objects.get('MAP_TEAR');tear=tuple(tear.matrix_world.translation) if tear else hw(.141,.185,.002)

shot(283,324,[(0,hw(.088,-.120,.165),hw(.093,.118,0),45,hw(.110,.110,0)),(1,hw(.094,-.098,.145),hw(.100,.122,0),47,hw(.120,.120,0))],seed=53,depth=.30,fmax=22)
shot(325,390,[(0,hw(.122,-.012,.058),hw(.139,.160,.001),80,hw(.140,.165,.001)),(.50,hw(.127,.008,.050),tear,85,tear),(1,hw(.127,.020,.054),hw(.118,.330,.028),76,hw(.122,.270,.010))],seed=59,depth=.42,fmax=45)
T.narr('地图是维多利亚画的，比她写给父亲的贺信工整得多。',140,280)

import s22_light as G
for m in D.materials:
    if m.node_tree and any(q in m.name for q in('hero_paper','map_paper','graphite','lead','paper_fibre','cedar','pencil_','rubber','drip')): m.node_tree.nodes.new('NodeFrame').name='LOOK'
G.day(cam,take='22-02');G.level(35,key=.62,sky=.75);G.level(89,key=1,sky=1)
def const(o,path,ks):
    for f,v in ks: setattr(o,path,v);o.keyframe_insert(path,frame=f)
    T._interp(o,'CONSTANT',path=path)
G.aim(129,at=(.70,-1.05,.03));G.level(129,window=2.5);G.aim(213,at=(-.49,-.50,.03));G.aim(283,at=(.15,-.33,.03))

for i,y in enumerate((-2.09,-1.21)):
    k=K.area((-4.44,y,1.18),(-2.75,-1.40,.80),1.5,.8,(.80,.91,1),'KEY_窗%d'%i);k.data.shape='RECTANGLE';k.data.size=.74;k.data.size_y=1.25;const(k.data,'energy',[(0,1.5),(128.5,0)])
for o in list(W.shadow_off(129)): const(o,'visible_shadow',[(0,True),(128.5,False)])
S.frame_set(1)
T.finish(cam)
