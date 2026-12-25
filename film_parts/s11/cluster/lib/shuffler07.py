"""render script"""
import bpy, os, math, random
from mathutils import Vector
from kit07 import key, vis, F
SETS=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','sets')
SY=.017; EYE=(0,SY,-.625); RA,RP=.0140,.0190
PATH=[(0,(.10,-.16,.24)),(.18,(.035,-.035,.12)),(.30,(.002,SY-.002,.035)),(.45,(0,SY,-.125)),(.66,(0,SY,-.345)),(.82,(0,SY,-.490)),(.93,(0,SY,-.565)),(1,(0,SY,-.595))]
def add(loc=(0,0,0),rot=0,lights=True):
    with bpy.data.libraries.load(os.path.join(SETS,'props_shuffler.blend')) as (a,b): b.objects=list(a.objects)
    S={}
    for n,o in zip(a.objects if not isinstance(a.objects[0],str) else [o.name.split('.')[0] for o in b.objects],b.objects):
        S[n if isinstance(n,str) else o.name]=o
        if o.type=='LIGHT' and not lights: bpy.data.objects.remove(o); S.pop(n); continue
        bpy.context.scene.collection.objects.link(o)
    r=S['洗牌机']; r.location=loc; r.rotation_euler=(0,0,rot); bpy.context.view_layer.update(); return S
def path_world(S): m=S['洗牌机'].matrix_world; return [(t,m@Vector(p)) for t,p in PATH]
def cut_cloth(S,names):
    from kit07 import box
    r=S['洗牌机']; c=box('洗牌机开口',(.159,.289,.3),(0,0,0),None,bev=0); c.parent=r; c.hide_render=True; c.display_type='WIRE'
    for n in names: q=bpy.data.objects[n].modifiers.new('洗牌机开口','BOOLEAN'); q.object=c; q.operation='DIFFERENCE'; q.solver='EXACT'
    return c
def lids(S,ks):
    for n,s in(('眼皮_南',-1),('眼皮_北',1)): y=S[n].location.y; key(S[n],'location',[(t,y+s*min(d,.043)) for t,d in ks],1)
def spin(S,t0,t1,rps=2.6):
    for o in S.values():
        if o.get('spin'): key(o,'rotation_euler',[(t0,0),(t1,o['spin']*rps*math.tau*(t1-t0))],1,'LINEAR')
def theta(r): return 2*math.asin(max(0,min(1,(RA-r)/(2*RP))))
def iris(S,ks):
    for i in range(9): key(S['叶轴_%d'%i],'rotation_euler',[(t,theta(r-.0004)) for t,r in ks],2)
def power(S,ks):
    m=next(m.material for m in S['红圈灯珠'].material_slots); s=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Emission Strength']; e=s.default_value; key(s,'default_value',[(t,e*k) for t,k in ks],interp='LINEAR')
    for n in('灯_机红圈','灯_机红叶1','灯_机红叶2','灯_机镜光1','灯_机镜光2','灯_机镜光3'):
        if n in S: e=S[n].data.energy; key(S[n].data,'energy',[(t,e*k) for t,k in ks],interp='LINEAR')
def fly(S,t0,t1,seed=1,gap=(.075,.125),speed=(.95,1.35)):
    """render script"""
    R=random.Random(seed); src=[o for n,o in S.items() if n.startswith('飞牌_')]; r=S['洗牌机']; out=[]
    for s in(-1,1):
        t=t0+(.05 if s>0 else 0)
        while t<t1:
            o=bpy.data.objects.new('飞牌',R.choice(src).data); bpy.context.scene.collection.objects.link(o); o.parent=r; o.rotation_mode='YXZ'; x=s*R.uniform(.0445,.0475); y=SY+R.uniform(-.0015,.0015); v=R.uniform(*speed); du=(.575-.070)/v; a=-s*(math.pi/2-R.uniform(.02,.10)); o.rotation_euler=(0,a,0); o.location=(x,y,-.575)
            key(o,'location',[(t,(x,y,-.575)),(t+du,(x,y,-.070))],interp='LINEAR'); key(o,'rotation_euler',[(t,a),(t+du*.5,a+s*R.uniform(-.05,.08)),(t+du,a)],1); vis(o,t,t+du); out.append(o); t+=R.uniform(*gap)
    return out
