"""render script"""
import bpy,os,sys,hashlib
from mathutils import Vector as V
D=bpy.data;HERO=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/hero/casket.blend'
def _old():
    r=D.objects.get('CASKET_ROOT')
    if r is None or (r.parent and r.parent.name.startswith('HERO_CASKET')):return None,[]
    return r,[r]+list(r.children_recursive)
def _col(name):
    c=D.collections.get(name);return c
def _visible_flags(names):
    return {n:(D.collections[n].hide_render,D.collections[n].hide_viewport) for n in names if n in D.collections}
def swap(blend=None,lod=False,crank=None):
    S=bpy.context.scene;root,tree=_old();blend=blend or HERO
    r=D.objects.get('CASKET_ROOT')
    if r and (r.get('hero_part') or root is None):print('CASKET is the hero one already');return r
    sfx='~old';MINE={'CASKET','CASKET_CRANK'};names=set()
    for n in list(MINE):
        c=D.collections.get(n)
        if c:names|={n}|{k.name for k in c.children_recursive}
    flags=_visible_flags(names);own=set()
    for n in names:own|=set(D.collections[n].objects)
    crk=D.objects.get('CRANK')
    if root:own|={o for o in tree if o.users_collection and any(c.name in names for c in o.users_collection)}|{root}
    if crk:own.add(crk)
    parents=[c for c in[S.collection,*S.collection.children_recursive] if root and any(k.name=='CASKET' for k in c.children)] or [S.collection]
    keep=[(o,o.name) for o in own]
    for o in own:o.name=o.name+sfx
    for n in names:D.collections[n].name=n+sfx
    om={s.material for o in own if o.type=='MESH' for s in o.material_slots if s.material}
    for m in om:m.name=m.name+sfx
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import hero
    d=open(blend,'rb').read();sha=hashlib.sha1(b'blob %d\0'%len(d)+d).hexdigest();del d;was=hero._got.get('casket.blend');hero._got['casket.blend']=(blend,sha)
    for l in([False,True] if lod else[False]):
        c=hero._load('casket',l);c['hero_as']='casket'+('_far' if l else '');parents[0].children.link(c)
    if was:hero._got['casket.blend']=was
    else:hero._got.pop('casket.blend')
    top=D.objects['HERO_CASKET'];new=D.objects['CASKET_ROOT'];lost=[]
    extra=[(o,o.parent) for o in D.objects if o.parent in own and o not in own]
    for o,n in keep:
        q=D.objects.get(n)
        if q is None or q is o:
            if not n.startswith(('DROPS_',)):lost.append(n)
            continue
        q.rotation_mode=o.rotation_mode
        if o.animation_data:
            a=o.animation_data;b=q.animation_data_create()
            if a.action:
                b.action=a.action
                if getattr(a,'action_slot',None):b.action_slot=a.action_slot
            for t in a.nla_tracks:
                k=b.nla_tracks.new();k.name=t.name
                for s in t.strips:
                    z=k.strips.new(s.name,int(s.frame_start),s.action);z.frame_end=s.frame_end;z.blend_type=s.blend_type;z.extrapolation=s.extrapolation
            for d in a.drivers:b.drivers.from_existing(src_driver=d)
        for c in o.constraints:q.constraints.copy(c)
        if n!='CRANK' or o.parent in own:
            q.matrix_basis=o.matrix_basis.copy()
        q.hide_render=o.hide_render;q.hide_viewport=o.hide_viewport
        ka=getattr(o.data,'shape_keys',None);kb=getattr(q.data,'shape_keys',None) if q.data else None
        if ka and kb:
            for k in ka.key_blocks:
                if k.name in kb.key_blocks:kb.key_blocks[k.name].value=k.value
            if ka.animation_data and ka.animation_data.action:kb.animation_data_create().action=ka.animation_data.action
    if root:
        new.parent=root.parent;new.parent_type=root.parent_type;new.parent_bone=root.parent_bone;new.matrix_parent_inverse=root.matrix_parent_inverse.copy();new.matrix_basis=root.matrix_basis.copy();D.objects.remove(top)
    old2new={o:D.objects.get(n) for o,n in keep}
    for o,p in extra:
        q=old2new.get(p);inv=o.matrix_parent_inverse.copy()
        if q:o.parent=q;o.matrix_parent_inverse=inv
    for o in D.objects:
        for c in o.constraints:
            if getattr(c,'target',None) in old2new and old2new[c.target]:c.target=old2new[c.target]
        for m in o.modifiers:
            for p in('object','target'):
                if getattr(m,p,None) in old2new and old2new[getattr(m,p)]:setattr(m,p,old2new[getattr(m,p)])
    for m in D.materials:
        if m.node_tree:
            for n in m.node_tree.nodes:
                if n.type=='TEX_COORD' and n.object in old2new:n.object=old2new[n.object]
    for n,(a,b) in flags.items():
        if n in D.collections:D.collections[n].hide_render=a;D.collections[n].hide_viewport=b
    if crank is not None and 'CASKET_CRANK' in D.collections:D.collections['CASKET_CRANK'].hide_render=not crank
    for o in own:
        try:D.objects.remove(o)
        except ReferenceError:pass
    for n in names:
        c=D.collections.get(n+sfx)
        if c:D.collections.remove(c)
    for me in[m for m in D.meshes if not m.users]:D.meshes.remove(me)
    for m in om:
        if not m.users:D.materials.remove(m)
        else:m.name=m.name.replace(sfx,'_before')
    bpy.context.view_layer.update();print('CASKET swapped, moved',len(keep),'re-parented',len(extra),'no counterpart:',sorted(lost));return D.objects['CASKET_ROOT']
def _local(p):
    bpy.context.view_layer.update();return D.objects['CASKET_ROOT'].matrix_world.inverted()@V(p)
def _put(node,frame,**k):
    for n,v in k.items():
        if v is None:continue
        s=node.inputs[n.capitalize()];s.default_value=v
        if frame is not None:s.keyframe_insert('default_value',frame=frame)
def breath(frame,point,radius=.16,strength=1.,slot=1):
    """render script"""
    n=D.materials['S16_bronze_lid'].node_tree.nodes['BREATH' if slot==1 else f'BREATH_{slot}'];_put(n,frame,position=_local(point) if point is not None else None,radius=radius,strength=strength)
def slit_glow(frame,strength,point=None,radius=None,color=None,everywhere=None):
    n=D.materials['S16_slit_glow'].node_tree.nodes['SLIT_GLOW'];_put(n,frame,position=_local(point) if point is not None else None,radius=radius,strength=strength,color=(*color,1) if color else None,everywhere=everywhere)
