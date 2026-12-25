"""render script"""
import bpy,os,sys,math
L=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[L,os.path.join(L,'..','props_src')]
import swap_casket as C
def casket():
    C.swap();return bpy.data.objects['CASKET_ROOT']
def roses(state='TILTED',**kw):
    import roses as R
    for n in('ROSES_FULL','ROSES_TILTED'):
        c=bpy.data.collections.get(n)
        if c:
            for o in list(c.all_objects):o.hide_render=o.hide_viewport=True
            c.hide_render=c.hide_viewport=True
    if 'ROSES_ROOT' not in bpy.data.objects:
        with bpy.data.libraries.load(os.path.join(L,'..','hero','roses.blend')) as (a,b):b.collections=['HERO_roses','HERO_petals']
        for c in b.collections:bpy.context.scene.collection.children.link(c)
    r=bpy.data.objects['ROSES_ROOT'];r.parent=bpy.data.objects['CASKET_ROOT'];r.matrix_parent_inverse.identity();r.location=(0,0,.6065);r.rotation_euler=(0,0,math.pi)
    bpy.context.view_layer.update();R.roses_state(r,state,**kw);return r
def hearse(loc=None,mark=True):
    """render script"""
    D=bpy.data;O=D.objects;S=bpy.context.scene;old=O['HEARSE_ROOT'];old.name='HEARSE_ROOT_OLD'
    for n in('灵车外壳','HEARSE','灵车_附','车门内板'):
        c=D.collections.get(n)
        if c:
            for o in list(c.all_objects):
                if o.type in('MESH','CURVE','LIGHT') and not any(k in o.name for k in('CASKET','后厢','ROSE','FRAME')):o.hide_render=o.hide_viewport=True
    for n in('BODY','DOOR_FL','DOOR_FR','DOOR_REAR','WHEEL_FL','WHEEL_FR','WHEEL_RL','WHEEL_RR'):
        if n in O:O[n].name=n+'_OLD'
    with D.libraries.load(os.path.join(L,'..','hero','hearse.blend')) as (a,b):b.collections=['HERO_hearse']
    c=b.collections[0];S.collection.children.link(c);r=O['HEARSE_ROOT'];r.parent=old;r.matrix_parent_inverse.identity();r.location=loc or (0,REAR,0);r.rotation_euler=(0,0,math.pi)
    bpy.context.view_layer.update();return r
REAR=0.6
