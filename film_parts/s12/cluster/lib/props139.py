"""render script"""
import bpy,os
D=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'props')
def _load(n):
    c=bpy.data.collections.get(n)
    if c:return c
    with bpy.data.libraries.load(os.path.join(D,n+'.blend'),link=False) as (a,b):b.collections=[n]
    return b.collections[0]
def put(n,loc=(0,0,0),rot=(0,0,0),scale=1,name=None):
    c=_load(n);o=bpy.data.objects.new(name or 'P_'+n,None);o.instance_type='COLLECTION';o.instance_collection=c;o.empty_display_size=.05
    bpy.context.scene.collection.objects.link(o);o.location=loc;o.rotation_euler=rot;o.scale=(scale,)*3;return o
def take(n,loc=(0,0,0),rot=(0,0,0),scale=1):
    src=_load(n);m={};r=bpy.data.objects.new('P_'+n,None);r.empty_display_size=.05;bpy.context.scene.collection.objects.link(r)
    for o in src.all_objects:
        k=o.copy();m[o]=k;bpy.context.scene.collection.objects.link(k)
        if k.type in('MESH','CURVE') and k.data.users>1 and k.data.shape_keys:k.data=k.data.copy()
    for o,k in m.items():
        if o.parent in m:k.parent=m[o.parent]
        else:k.parent=r
        for q in k.modifiers:
            for a in('object','mirror_object','target'):
                if getattr(q,a,None) in m:setattr(q,a,m[getattr(q,a)])
    r.location=loc;r.rotation_euler=rot;r.scale=(scale,)*3;return {'root':r,**{o.name:k for o,k in m.items()}}
