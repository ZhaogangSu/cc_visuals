"""render script"""
import bpy,bmesh,math
from mathutils import Vector as V,noise as N
def _bark(src):
    m=src.copy();m.name='桌板_自然边';nt=m.node_tree;L=nt.links.new
    b=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not b: return m
    for k in ('Coat Weight','Specular IOR Level','Coat Normal'):
        for l in list(b.inputs[k].links): nt.links.remove(l)
    b.inputs['Coat Weight'].default_value=0;b.inputs['Specular IOR Level'].default_value=.35
    g=nt.nodes.new('ShaderNodeNewGeometry');mp=nt.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(9,9,75)
    n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=2.2;n.inputs['Detail'].default_value=8;n.inputs['Roughness'].default_value=.68
    r=nt.nodes.new('ShaderNodeValToRGB');e=r.color_ramp.elements;e[0].position=.30;e[0].color=(.012,.005,.003,1);e[1].position=.74;e[1].color=(.20,.085,.040,1);q=e.new(.52);q.color=(.070,.026,.013,1)
    h=nt.nodes.new('ShaderNodeMapRange');h.inputs[3].default_value=.42;h.inputs[4].default_value=.80
    bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.55;bp.inputs['Distance'].default_value=.0016
    L(g.outputs['Position'],mp.inputs[0]);L(mp.outputs[0],n.inputs[0]);L(n.outputs[0],r.inputs[0]);L(n.outputs[0],h.inputs[0]);L(n.outputs[0],bp.inputs['Height'])
    L(r.outputs[0],b.inputs['Base Color']);L(h.outputs[0],b.inputs['Roughness']);L(bp.outputs[0],b.inputs['Normal'])
    return m
def edge(name='桌板',depth=.013):
    o=bpy.data.objects.get(name)
    if not o or o.get('自然边'): return
    o['自然边']=1;o.data=o.data.copy();me=o.data
    me.materials.append(_bark(o.material_slots[0].material));k=len(me.materials)-1
    M=o.matrix_world;R=M.to_3x3();bm=bmesh.new();bm.from_mesh(me);bm.normal_update()
    side=[f for f in bm.faces if abs((R@f.normal).normalized().z)<.5]
    for f in side: f.material_index=k
    S=set(side);up=lambda e:abs(((R@(e.verts[1].co-e.verts[0].co)).normalized()).z)>.6
    bmesh.ops.subdivide_edges(bm,edges=list({e for f in side for e in f.edges if up(e)}),cuts=7,use_grid_fill=True)
    bm.faces.ensure_lookup_table();side=[f for f in bm.faces if f.material_index==k]
    for _ in range(3):
        side=[f for f in bm.faces if f.material_index==k];hz=[e for e in {e for f in side for e in f.edges} if not up(e) and e.calc_length()>.012]
        if not hz: break
        bmesh.ops.subdivide_edges(bm,edges=hz,cuts=1,use_grid_fill=True)
    bm.normal_update();side=[f for f in bm.faces if f.material_index==k];vs={v for f in side for v in f.verts}
    zs=[(M@v.co).z for v in vs];z0,z1=min(zs),max(zs);mv=[]
    for v in vs:
        w=M@v.co;t=(z1-w.z)/max(z1-z0,1e-6)
        if t<.02: continue
        nn=sum((f.normal for f in v.link_faces if f.material_index==k),V());nn=(R@nn);nn.z=0
        if nn.length<1e-6: continue
        nn.normalize();p=w*V((1,1,1)).length*0+w
        a=N.noise(V((p.x*7,p.y*7,p.z*14)));b=N.noise(V((p.x*28,p.y*28,p.z*46+7)));c=N.noise(V((p.x*3,p.y*3,2.)))
        d=-(t**1.6)*(.022+.010*c)+math.sin(min(t*1.4,1)*math.pi)*depth*(.45+.55*c)*.6+min(t/.15,1)*(a*.0055+b*.0022)
        mv.append((v,M.inverted()@(w+nn*d)))
    for v,q in mv: v.co=q
    for f in side: f.smooth=True
    bm.to_mesh(me);bm.free();me.update()
    for m in o.modifiers:
        if m.type=='BEVEL': m.width=min(m.width,.0035);m.segments=3;m.limit_method='ANGLE';m.angle_limit=math.radians(50)
    print('>>桌板自然边',len(me.polygons))
