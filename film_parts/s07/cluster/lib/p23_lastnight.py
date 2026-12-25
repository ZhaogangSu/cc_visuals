"""render script"""
import bpy,os,math
from mathutils import Vector as V,Matrix
R=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
def _fuzz(hit,O,n=14000,seed=4):
    """render script"""
    import random;r=random.Random(seed);vs=[];fs=[]
    for _ in range(n):
        a=r.uniform(0,6.283);d=.17*r.random()**.6;h=hit(O.x+math.cos(a)*d,O.y+math.sin(a)*d*1.3)
        if not h:continue
        p,nr=h[0]-h[1]*.0003,h[1]*(1 if h[1].z>0 else -1);t=r.uniform(0,6.283);sd=V((math.cos(t),math.sin(t),0));L=r.uniform(.0015,.0052);cu=r.uniform(-1.4,1.4);w=r.uniform(.000022,.00004);b0=len(vs);K=5
        for k in range(K+1):
            u=k/K;c=p+nr*(L*.45*math.sin(u*2.2))+(sd*math.cos(cu*u)+sd.cross(nr)*math.sin(cu*u))*(L*u);ww=w*(1-.75*u)
            for q in range(3):g=q*2.0944;vs.append(c+(sd.cross(nr)*math.cos(g)+nr*math.sin(g))*ww)
            if k:
                for q in range(3):A=b0+(k-1)*3;fs.append((A+q,A+(q+1)%3,A+3+(q+1)%3,A+3+q))
    me=bpy.data.meshes.new('绒毛');me.from_pydata(vs,[],fs);m=bpy.data.materials.new('绒毛');m.use_nodes=True;b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=(.40,.30,.21,1);b.inputs['Roughness'].default_value=.6;b.inputs['Transmission Weight'].default_value=.25;me.materials.append(m);return bpy.data.objects.new('绒毛',me)
class _C:
    def pt(s,x,y,z=0):return s.M@V((x,y,z))
def corner(at=(40,0,0),lamp=.22,key=.12,screen='BP_idle_156',rot=2.75):
    D=bpy.data;S=bpy.context.scene;c=_C();O=V((1.695,-2.45,0))
    with D.libraries.load(R+'/sets/lastnight_corner.blend',link=False) as (a,b):b.collections=['昨夜一角']
    col=b.collections[0];S.collection.children.link(col);bpy.context.view_layer.update()
    from mathutils.bvhtree import BVHTree
    dg=bpy.context.evaluated_depsgraph_get();TR=[]
    for o in col.objects:
        if o.name.startswith(('沙发扶手','羊绒毯')) and '滚边' not in o.name:
            e=o.evaluated_get(dg);m=e.to_mesh();W=o.matrix_world;TR.append(BVHTree.FromPolygons([W@v.co for v in m.vertices],[tuple(f.vertices) for f in m.polygons]));e.to_mesh_clear()
        if o.name.startswith('ArmChair'):o.hide_render=True
    def hit(x,y):
        r=[t.ray_cast(V((x,y,1.2)),V((0,0,-1))) for t in TR];return max((q for q in r if q[0]),key=lambda q:q[0].z,default=None)
    r3=Matrix.Rotation(rot,3,'Z');zs=[];[zs.append(h[0].z) for i in range(-2,3) for j in range(-3,4) for h in [hit(*(O+r3@V((i*.008,j*.0095,0))).xy)] if h];O.z=max(zs)-.0012
    for o in col.objects:
        if o.name.startswith('羊绒毯'):
            for m in {q.material for q in o.material_slots if q.material}:
                for n in m.node_tree.nodes:
                    if n.type=='TEX_IMAGE':
                        l=n.inputs['Vector'].links;t=m.node_tree;x=t.nodes.new('ShaderNodeVectorMath');x.operation='SCALE';x.inputs['Scale'].default_value=1.5
                        if l:t.links.new(l[0].from_socket,x.inputs[0])
                        else:t.links.new(t.nodes.new('ShaderNodeTexCoord').outputs['UV'],x.inputs[0])
                        t.links.new(x.outputs[0],n.inputs['Vector'])
    fuzz=_fuzz(hit,O);col.objects.link(fuzz)
    T=Matrix.Translation(V(at)-O);c.M=Matrix.Translation(V(at));c.objects=list(col.objects)
    for o in col.objects:o.matrix_world=T@o.matrix_world
    with D.libraries.load(R+'/hero/blackphone.blend',link=False) as (a,b):b.collections=['HERO_blackphone'];b.images=[i for i in a.images if i.startswith('BP_')] if screen!='blackphone_LCD' else []
    h=b.collections[0];S.collection.children.link(h);c.phone=next(o for o in h.objects if o.name.startswith('blackphone_root'));c.phone.location=at;c.phone.rotation_euler=(0,0,rot);c.objects+=list(h.objects)
    if screen!='blackphone_LCD':
        for o in h.objects:
            for m in (o.data.materials if o.type=='MESH' else ()):
                for n in m.node_tree.nodes:
                    if n.type=='TEX_IMAGE' and n.image and n.image.name.startswith(('BP_','blackphone_LCD')):n.image=next(i for i in b.images if i.name.startswith(screen))
    l=D.lights.new('昨夜_台灯','POINT');l.energy=lamp;l.color=(1.,.62,.30);l.shadow_soft_size=.045;c.lamp=D.objects.new('昨夜_台灯',l);S.collection.objects.link(c.lamp);c.lamp.location=T@V((2.19,-2.81,1.11));c.objects.append(c.lamp)
    k=D.lights.new('昨夜_掠光','AREA');k.energy=key;k.size=.10;k.color=(1.,.60,.27);k.spread=1.2;c.key_light=D.objects.new('昨夜_掠光',k);S.collection.objects.link(c.key_light);c.key_light.location=c.M@V((.44,-.30,.17));c.key_light.rotation_euler=(V((0,0,0))-V((.44,-.30,.17))).to_track_quat('-Z','Y').to_euler();c.objects.append(c.key_light)
    bpy.context.view_layer.update();c.screen=c.phone.matrix_world@V((0,.0175,.0107));c.key=c.phone.matrix_world@V((-.0103,.0016,.0111));return c
