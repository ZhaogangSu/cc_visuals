"""render script"""
import sys,os
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'..','lib'));import bpy,numpy as np
for o in list(bpy.data.objects):bpy.data.objects.remove(o)
for c in list(bpy.data.collections):bpy.data.collections.remove(c)
import props23 as P
from props23 import D,V,MM,KEYS,FACE
SC=bpy.context.scene;hero=D.collections.new('HERO_blackphone');lod=D.collections.new('HERO_blackphone_LOD')
for c in(hero,lod):SC.collection.children.link(c)
p=P.black_phone((0,0,0),name='blackphone');root=p.root;root.name='blackphone_root'
def home(co):
    """render script"""
    x,y=co.x/MM,co.y/MM;k=min(KEYS,key=lambda k:max(abs(x-KEYS[k][0])/KEYS[k][2],abs(y-KEYS[k][1])/KEYS[k][3]))
    if abs(x)<5.3 and abs(y-1.5)<2.8:return 'pad'
    return k if max(abs(x-KEYS[k][0])/KEYS[k][2],abs(y-KEYS[k][1])/KEYS[k][3])<=.53 else 'base'
name=lambda k:'blackphone_key_'+{'*':'star','#':'hash'}.get(k,k)
hubs={}
def hub(k):
    if k not in hubs:
        e=D.objects.new(name(k),None);SC.collection.objects.link(e);e.parent=root;cx,cy=KEYS[k][:2] if k in KEYS else (0,1.5);e.location=(cx*MM,cy*MM,FACE*MM);e.empty_display_size=.003;hubs[k]=e
    return hubs[k]
def split(o,keep_base_mats=()):
    me=o.data;G={}
    for f in me.polygons:k='base' if f.material_index in keep_base_mats else home(f.center);G.setdefault(k,[]).append(f.index)
    co=np.array([v.co for v in me.vertices]);ed=me.attributes.get('edge');ev=np.empty(len(co));ed and ed.data.foreach_get('value',ev)
    for k,F in G.items():
        vi=sorted({v for i in F for v in me.polygons[i].vertices});ix={v:i for i,v in enumerate(vi)};m=D.meshes.new(o.name+'_'+k);m.from_pydata(co[vi].tolist(),[],[[ix[v] for v in me.polygons[i].vertices] for i in F])
        for s in me.materials:m.materials.append(s)
        m.polygons.foreach_set('material_index',[me.polygons[i].material_index for i in F]);m.polygons.foreach_set('use_smooth',[me.polygons[i].use_smooth for i in F])
        if ed:a=m.attributes.new('edge','FLOAT','POINT');a.data.foreach_set('value',ev[vi])
        q=D.objects.new(m.name,m);SC.collection.objects.link(q)
        for n in('lcd','dry','a'):
            if n in o:q[n]=o[n]
        if k=='base':q.parent=root
        else:
            q.parent=hub(k);q.matrix_parent_inverse=hub(k).matrix_basis.inverted()
    D.objects.remove(o)
body,win,disp,ear,keys,lab,*ic=p.parts
split(keys,(1,));split(lab);[split(o) for o in ic];disp.name='blackphone_screen';body.name='blackphone_body';win.name='blackphone_window';ear.name='blackphone_earpiece'
root['lcd']=1.0;root.id_properties_ui('lcd').update(min=0,max=1,soft_min=0,soft_max=1,description='screen and key backlight, 0 off .. 1 on')
for o in [root,*root.children_recursive]:
    if o is not root and o.type=='MESH':
        o['lcd']=1.0;d=o.driver_add('["lcd"]').driver;d.type='AVERAGE';v=d.variables.new();v.targets[0].id=root;v.targets[0].data_path='["lcd"]'
im=D.images['lcd23'];im.name='blackphone_LCD'
for o in [root,*root.children_recursive]:
    for c in list(o.users_collection):c.objects.unlink(o)
    hero.objects.link(o)

import bmesh
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();L=D.objects.new('blackphone_LOD_root',None);lod.objects.link(L)
for o in(body,win,disp,*[q for q in root.children_recursive if q.type=='MESH' and ('键盘' in q.name)]):
    m=o.data.copy()
    b=bmesh.new();b.from_mesh(m);bmesh.ops.remove_doubles(b,verts=b.verts,dist=.00005);b.to_mesh(m);b.free();q=D.objects.new('LOD_'+o.name,m);lod.objects.link(q);q.parent=L
    if len(m.polygons)>150:
        r=q.modifiers.new('d','DECIMATE');r.ratio=max(.06,110/len(m.polygons));bpy.context.view_layer.update();e=D.meshes.new_from_object(q.evaluated_get(bpy.context.evaluated_depsgraph_get()));q.modifiers.clear();q.data=e
    q['lcd']=1.0;q['dry']=1.0
lod.hide_render=True;lod.hide_viewport=True
for k in('idle_330','idle_156','idle_155','idle_029'):
    pass
for f in sorted(os.listdir(H+'/blackphone_screens')):
    if f.endswith('.png'):i=D.images.load(H+'/blackphone_screens/'+f);i.name='BP_'+f[:-4];i.colorspace_settings.name='Non-Color';i.pack();i.use_fake_user=True
im.pixels[:]=D.images['BP_idle_156'].pixels[:];im.update();im.pack();im.use_fake_user=True
for o in list(D.objects):
    if not o.users_collection:D.objects.remove(o)
D.orphans_purge(do_recursive=True)
for f in D.fonts:
    if f.filepath and not f.packed_file and f.filepath!='<builtin>':f.pack()
n=lambda c:sum(len(o.data.polygons) for o in c.objects if o.type=='MESH');bb=[o.matrix_world@V(q) for o in hero.objects if o.type=='MESH' for q in o.bound_box]
print('HERO faces',n(hero),'LOD',n(lod),'size mm',[round((max(v[i] for v in bb)-min(v[i] for v in bb))*1000,1) for i in range(3)],'min z',min(v.z for v in bb));print('HERO parts',[o.name for o in hero.objects if o.type=='EMPTY'])
bpy.ops.wm.save_as_mainfile(filepath=H+'/blackphone.blend',compress=True)
