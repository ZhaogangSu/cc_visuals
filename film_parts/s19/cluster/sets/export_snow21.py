"""render script"""
import bpy,os,sys,numpy as np
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H+'/../lib');import dress_cem21 as DC
D=bpy.data;out=os.path.join(H,'../../标尺/墓园雪.blend')
A=(-5.2,-3.2,-5.4,-3.4);R=DC.real_snow(area=A,mm=.005,grave=False,bits=False)
c=D.collections.new('墓园雪');K=[D.objects['碑顶雪_完整'],D.objects['碑顶雪_拂开']]+[o for o in R if o and o.name.startswith(('雪地_真','冰碴','草茎'))]
for o,n in zip(K,['雪_厚盖_完整','雪_厚盖_拂开']+['雪_地面2米' if o.name.startswith('雪地_真') else '雪_'+o.name for o in K[2:]]):
    w=o.matrix_world.copy();q=o.copy();q.data=o.data.copy();q.animation_data_clear();q.parent=None;q.matrix_world=w;q.name=n;q.hide_render=q.hide_viewport=False;q.modifiers.clear();c.objects.link(q)
    if n=='雪_地面2米' or n.startswith(('雪_冰碴','雪_草茎')):q.location.x+=4.2;q.location.y+=4.4
for n in('雪','雪地'):D.materials[n].use_fake_user=True
I={x.image for n in('雪','雪地') for x in D.materials[n].node_tree.nodes if x.type=='TEX_IMAGE' and x.image};print('@@贴图',[(i.name,tuple(i.size),bool(i.packed_file)) for i in I]);print('@@物体',[(o.name,len(o.data.polygons),tuple(round(v,2) for v in o.dimensions),[m.name for m in o.data.materials]) for o in c.objects])
print('@@驱动或库',[(n,[x.type for x in D.materials[n].node_tree.nodes if x.type=='GROUP']) for n in('雪','雪地')])
D.libraries.write(out,{c,D.materials['雪'],D.materials['雪地']},fake_user=True,compress=True);print('@@大小 %.1f'%(os.path.getsize(out)/1e6))
