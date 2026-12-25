
import bpy, math, random
from mathutils import Vector as V, Matrix
bpy.ops.wm.read_factory_settings(use_empty=True); D=bpy.data; R=random.Random(4)
m=D.materials.new('S16_CURLER_PINK'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF'].inputs
b['Base Color'].default_value=(.90,.16,.36,1); b['Roughness'].default_value=.34; b['Subsurface Weight'].default_value=.30; b['Subsurface Radius'].default_value=(.004,.002,.002); b['IOR'].default_value=1.49
nt=m.node_tree; g_=nt.nodes.new; K_=nt.links.new; tc=g_('ShaderNodeTexCoord')
def nz(sc,sx,det): mp=g_('ShaderNodeMapping'); mp.inputs['Scale'].default_value=sx; K_(tc.outputs['Object'],mp.inputs[0]); n=g_('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=det; K_(mp.outputs[0],n.inputs[0]); return n.outputs[0]
def rng(x,a,b_,c,d): q=g_('ShaderNodeMapRange'); K_(x,q.inputs[0]); [setattr(q.inputs[i+1],'default_value',k) for i,k in enumerate((a,b_,c,d))]; return q.outputs[0]
gr=nz(140,(1,1,1),8); sc_=nz(900,(.06,1,1),3); K_(rng(gr,.35,.7,.26,.72),b['Roughness'])
mx=g_('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs[6].default_value=(1.0,.46,.62,1); mx.inputs[7].default_value=(.72,.36,.44,1); K_(rng(gr,.52,.74,0,.75),mx.inputs[0]); sx_=g_('ShaderNodeSeparateXYZ'); K_(tc.outputs['Object'],sx_.inputs[0]); ab=g_('ShaderNodeMath'); ab.operation='ABSOLUTE'; K_(sx_.outputs[0],ab.inputs[0])
def mul_(a,c): q=g_('ShaderNodeMath'); q.operation='MULTIPLY'; K_(a,q.inputs[0]); K_(c,q.inputs[1]); return q.outputs[0]
def mix_(c,fac,col): q=g_('ShaderNodeMix'); q.data_type='RGBA'; K_(fac,q.inputs[0]); K_(c,q.inputs[6]); q.inputs[7].default_value=col; return q.outputs[2]
g2=nz(420,(1,1,1),6); c_=mix_(mx.outputs[2],mul_(rng(ab.outputs[0],.0285,.0312,0,1),rng(g2,.44,.56,0,.85)),(.93,.80,.80,1)); band=mul_(rng(ab.outputs[0],.0215,.0270,0,1),rng(ab.outputs[0],.0290,.0275,0,1)); c_=mix_(c_,mul_(band,rng(gr,.40,.62,.1,.8)),(.16,.12,.11,1)); K_(c_,b['Base Color'])
bu=g_('ShaderNodeBump'); bu.inputs['Strength'].default_value=.35; bu.inputs['Distance'].default_value=.0002; K_(sc_,bu.inputs['Height']); K_(bu.outputs[0],b['Normal'])
r,L=.0165,.060; v=[];f=[]
def tube(p,q,rad,n=5,rad2=None):
    p,q=V(p),V(q); d=(q-p).normalized(); a=d.orthogonal().normalized(); c=d.cross(a); i=len(v); rad2=rad if rad2 is None else rad2
    for P,rr in((p,rad),(q,rad2)):
        for k in range(n): t=2*math.pi*k/n; v.append(P+(a*math.cos(t)+c*math.sin(t))*rr)
    for k in range(n): f.append((i+k,i+(k+1)%n,i+n+(k+1)%n,i+n+k))
    f.append(tuple(i+n+k for k in range(n))); f.append(tuple(i+k for k in reversed(range(n))))
def ring(x,rad,minor,n=48,mn=7):
    i=len(v)
    for a in range(n):
        A=2*math.pi*a/n
        for c in range(mn): C=2*math.pi*c/mn; q=rad+minor*math.cos(C); v.append(V((x+minor*math.sin(C)*1.3,q*math.cos(A),q*math.sin(A))))
    for a in range(n):
        for c in range(mn): f.append((i+a*mn+c,i+a*mn+(c+1)%mn,i+((a+1)%n)*mn+(c+1)%mn,i+((a+1)%n)*mn+c))
P=lambda x,A,q=r: (x,q*math.cos(A),q*math.sin(A))
NB=12
for x in(-L/2,L/2): ring(x,r+.0008,.0019)
for k in range(1,9): ring(-L/2+L*k/9,r,.0008,36,5)
for k in range(NB):
    A=2*math.pi*k/NB
    if k==4: tube(P(-L/2,A),P(-.006,A+.05),.0010,6); tube(P(.007,A-.03),P(L/2,A),.0010,6); continue
    tube(P(-L/2,A),P(L/2,A),.0010,6)
for k in range(NB):
    A=2*math.pi*k/NB
    for j in range(18):
        x=-L/2+L*(j+.5)/18
        if R.random()<.13 or (k==4 and 6<j<12): continue
        t=A+R.uniform(-.05,.05); tube(P(x,A,r+.0005),P(x+R.uniform(-.0006,.0006),t,.0200),.00042,4,.00022)
nf=len(f)
def hair(turns,x0,x1,ph,tail,seed):
    q=random.Random(seed); P_=[]; n=int(turns*26)
    for i in range(n+1): u=i/n; t=ph+turns*2*math.pi*u; rr=.0186+.0012*math.sin(t*1.7+seed); P_.append(V((x0+(x1-x0)*u+.0012*math.sin(t*.7),rr*math.cos(t),rr*math.sin(t))))
    d=(P_[-1]-P_[-2]).normalized()
    for i in range(1,24): d=(d+V((q.uniform(-.09,.12),q.uniform(-.14,.14),q.uniform(-.14,.14)))).normalized(); P_.append(P_[-1]+d*tail/24)
    for a,b_ in zip(P_,P_[1:]): tube(a,b_,.00015,5)
hair(3.2,-.017,.009,.4,.060,1); hair(2.1,.020,.004,2.2,.045,2); hair(1.4,-.024,-.012,4.1,.070,5)
me=D.meshes.new('CURLER'); me.from_pydata(v,[],f); me.materials.append(m)
h=D.materials.new('S16_HAIR_WHITE'); h.use_nodes=True; hb=h.node_tree.nodes['Principled BSDF'].inputs; hb['Base Color'].default_value=(.82,.80,.76,1); hb['Roughness'].default_value=.28; me.materials.append(h)
for p in me.polygons: p.use_smooth=True; p.material_index=1 if p.index>=nf else 0
o=D.objects.new('CURLER',me); c=D.collections.new('CURLER'); bpy.context.scene.collection.children.link(c); c.objects.link(o); c.asset_mark() if False else None
print('CURLER',len(v),o.dimensions[:],[round(max(abs(q[i]) for q in v),4) for i in range(3)])
D.libraries.write('/home/user/vrcg/cluster/sets/props_curler.blend',{c},fake_user=True,compress=True)
