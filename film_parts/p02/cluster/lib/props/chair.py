"""render script"""
import bpy,os
from mathutils import Matrix
BLEND=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','sets','prop_chair.blend')
def swap(parent='翁老板的椅子',old='dining_chair_02',value=0.,lean=True):
    D=bpy.data;P=D.objects[parent]
    with D.libraries.load(os.path.normpath(BLEND)) as(a,b): b.objects=['翁老板旧皮椅']
    o=b.objects[0]
    for c in(P.users_collection or [bpy.context.scene.collection]): c.objects.link(o)
    q=D.objects.get(old);o.parent=P
    if q and q.parent==P: o.matrix_parent_inverse=q.matrix_parent_inverse.copy();o.matrix_basis=q.matrix_basis.copy()
    else: o.matrix_parent_inverse=Matrix();o.matrix_basis=Matrix()
    for c in P.children_recursive:
        if c!=o: c.hide_render=c.hide_viewport=True
    if q: q.hide_render=q.hide_viewport=True
    k=o.data.shape_keys;k.key_blocks['坐着'].value=value
    if lean:
        d=k.key_blocks['后仰'].driver_add('value').driver;d.type='AVERAGE';v=d.variables.new();v.name='s';t=v.targets[0];t.id_type='KEY';t.id=k;t.data_path='key_blocks["坐着"].value'
    return k.key_blocks['坐着']
