"""render script"""
import bpy, os
from mathutils import Matrix
BLEND=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'sets','props_oranges.blend'); COL='那袋橘子_新'; VER=3
def one_orange(loc,rot=(0,0,0),name='单只橘子',shape=0,scene=None):
    """render script"""
    s=scene or bpy.context.scene; D=bpy.data; e=D.objects.new(name,None); s.collection.objects.link(e); e.empty_display_size=.01; me,st=D.meshes.get('橘子皮%d'%shape),D.meshes.get('果蒂')
    if not (me and st):
        with D.libraries.load(BLEND,link=False) as (a,b): b.meshes=['橘子皮%d'%shape,'果蒂']
        me,st=b.meshes
    for n,m in ((name+'_皮',me),(name+'_果蒂',st)): o=D.objects.new(n,m); s.collection.objects.link(o); o.parent=e
    e.location=loc; e.rotation_euler=rot; return e
def put_oranges(scene=None):
    s=scene or bpy.context.scene; D=bpy.data; root=D.objects['那袋橘子']; col=D.collections.get(COL)
    if col and col.get('版本',0)<VER:
        for o in list(col.objects): D.objects.remove(o)
        D.collections.remove(col); col=None
        for c in (D.meshes,D.materials):
            for x in [x for x in c if not x.users and x.name.startswith(('红塑料袋','结','橘子皮','果蒂','干叶','蜜橘皮','干橘叶_深绿'))]: c.remove(x)
    if not col:
        for o in [o for o in root.children_recursive if not o.name.startswith('旧_')]:
            m=o.matrix_world.copy(); n=o.name; o.name='旧_'+n; o.parent=None; o.matrix_world=m; o.hide_render=o.hide_viewport=True
        with D.libraries.load(BLEND,link=False) as (a,b): b.collections=[COL]
        col=b.collections[0]; col['版本']=VER; s.collection.children.link(col)
        for o in col.objects:
            if o.parent is None: o.parent=root; o.matrix_parent_inverse=Matrix()
    bpy.context.view_layer.update(); w=lambda n: D.objects[n].matrix_world.translation.copy()
    return {'袋':w('焦点_袋'),'结':w('焦点_结'),'缝':w('焦点_缝'),'物体':list(col.objects)}
