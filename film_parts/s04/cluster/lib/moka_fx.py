"""render script"""
import bpy
from mathutils import Matrix,Vector
D=bpy.data
def swap(old='摩卡壶',plate=True,heat=1.,**k):
    import s03
    bpy.context.view_layer.update();e=D.objects.get(old);m=e.matrix_world.copy() if e else Matrix()
    if e:
        for o in(e,*e.children_recursive):o.hide_render=o.hide_viewport=True
        l=D.objects.get(old+'盖')
        if l:l.name=old+'盖_旧'
    loc=m.translation+Vector((0,0,.006 if plate else 0));k.setdefault('loc',loc);k.setdefault('rot',m.to_euler());root,O=s03.prop('moka',**k)
    O['moka_盖'].name=old+'盖';O[old+'盖']=O['moka_盖']
    for o in(O['moka_炉'],*O['moka_炉'].children_recursive):o.hide_render=o.hide_viewport=not plate
    D.materials['铸铁盘'].node_tree.nodes['热'].outputs[0].default_value=heat
    return root,O
def steam(root,strength,frames,cam,key=None,wind=(-.07,-.05,0),height=.36,**k):
    import steam_fx
    for o in D.objects:
        if o.name.startswith('汽_摩卡'):o.hide_render=o.hide_viewport=True
    bpy.context.view_layer.update();p=next(o for o in root.children_recursive if o.name.startswith('moka_汽口')).matrix_world.translation
    return steam_fx.steam(p,frames,strength,wind,height=height,key=key,cam=cam,tag='壶',**k)
