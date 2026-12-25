"""render script"""
import bpy,sys,math
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view as W
S=bpy.context.scene;[setattr(m.node_group.nodes[n].outputs[0],'default_value',0) for o in bpy.data.objects for m in o.modifiers if m.name=='厚度细分流苏' for n in('绒毛每平方厘米',)];S.render.resolution_x=1920;S.render.resolution_y=1080;c=S.camera;t=sys.argv[-1]
def pts(o): return [o.matrix_world@V(q) for q in o.bound_box]
def show(n,f,obs):
    dg=bpy.context.evaluated_depsgraph_get();P=[p for o in obs for p in pts(o)]
    if not P: print('#',f,n,'没有');return
    w=[W(S,c,p) for p in P];m=sum(P,V())/len(P);o=c.matrix_world.translation;d=m-o;h=S.ray_cast(dg,o,d.normalized(),distance=d.length*.97)
    print('#',f,n,'画面',*(round(x,2) for x in(min(q.x for q in w),max(q.x for q in w),min(q.y for q in w),max(q.y for q in w))),'距',round(d.length,2),'挡住:'+h[4].name if h[0] and h[4] not in obs else '')
K=[1,60,118,119,186,187,214,245,300,360] if t=="22-03" else [1,4,5,9,14,24,57,58,80,105,106,150,200,270]
ph=[o for o in bpy.data.objects['PHONE22'].children_recursive if o.type=='MESH'];B=[o for o in bpy.data.objects if o.name.startswith(('BLANKET','毯占位'))]
for f in K:
    S.frame_set(f);print('## 帧',f,[round(x,2) for x in c.matrix_world.translation],'焦',round(c.data.lens),'光圈',round(c.data.dof.aperture_fstop,1),'对',round(c.data.dof.focus_distance,3));show('手机',f,ph)
    for n in('SLIPPERS_V','SLIPPERS_M','SLIPPERS_X'):
        o=bpy.data.objects.get(n)
        if o: show(n,f,[q for q in o.children_recursive if q.type=='MESH'])
    s=[o for o in bpy.data.objects if o.name.startswith('鱼鳞') and not o.hide_render]
    if s: show('鱼鳞',f,s)
    dg=bpy.context.evaluated_depsgraph_get();o=c.matrix_world.translation;q=c.matrix_world.to_3x3();r=[]
    for y in(.18,.09,0,-.09,-.18):
        l=''
        for x in(-.45,-.3,-.15,0,.15,.3,.45): h=S.ray_cast(dg,o,(q@V((x*36/c.data.lens,y*2*36/c.data.lens*.5625/.5625*.95,-1))).normalized());l+='%-9s%4.2f '%((h[4].name[:7] if h[0] else '-'),(h[1]-o).length if h[0] else 0)
        r.append(l)
    print('\n'.join(r))
p=None;mx=[]
for f in range(1,S.frame_end+1):
    S.frame_set(f);q=c.matrix_world.translation.copy()
    if p: mx.append(((q-p).length*30,f))
    p=q
print('## 最快',[(round(a,2),b) for a,b in sorted(mx)[-6:]])
