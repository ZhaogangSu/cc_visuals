import bpy,sys
from mathutils import Vector
print('FILE',bpy.data.filepath)
def anc(o):
    a=[]
    while o.parent:o=o.parent;a.append(o.name)
    return '<'.join(a)
for c in bpy.data.collections:
    if not any(k in c.name for k in('房子','水管','钢板门','楼梯','灯','店','墙','街')):print('##',c.name,len(c.objects),'hide',c.hide_render);continue
    print('##',c.name,'hide',c.hide_render)
    for o in c.objects:
        if o.type in('MESH','CURVE','FONT'):
            b=[o.matrix_world@Vector(q) for q in o.bound_box];r=[round(f(p[i] for p in b),3) for f in(min,max) for i in range(3)]
            m=o.data;print('  ',o.name,o.type,r,'loc',[round(x,3) for x in o.matrix_world.translation],'v',len(m.vertices) if o.type=='MESH' else '-','uv',[u.name for u in m.uv_layers] if o.type=='MESH' else '-','mats',[s.material.name if s.material else None for s in o.material_slots],'mod',[q.type for q in o.modifiers],'P',anc(o),'users',m.users,'H' if o.hide_render else '', 'ANIM' if o.animation_data else '')
        else:print('  ',o.name,o.type,[round(x,3) for x in o.matrix_world.translation],[round(x,3) for x in o.rotation_euler],'P',anc(o), (o.data.type,round(o.data.energy,2),[round(q,2) for q in o.data.color],getattr(o.data,'size',0),getattr(o.data,'size_y',0)) if o.type=='LIGHT' else '','H' if o.hide_render else '')
