
import bpy,sys
D=bpy.data;a=sys.argv[sys.argv.index('--')+1:];bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene
def app(p,names=None):
    with D.libraries.load(p) as(x,y):y.collections=[c for c in x.collections if(names is None or c in names)];print('IN',p[-12:],x.collections)
    k=[c for c in y.collections if c];ch={d.name for c in k for d in c.children}
    for c in k:
        if c.name not in ch:S.collection.children.link(c)
app(a[0]);app(a[1],['CASKET','CASKET_CRANK','PHONE_CHEN','PETALS'])
for _ in range(3):D.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=a[2],compress=True)
import os;print('OUT',os.path.getsize(a[2])/1e6)
for o in D.objects:
    if not o.parent or 'ROOT' in o.name or 'DOOR' in o.name or 'HINGE' in o.name or o.type=='LIGHT' or 'EMPTY'==o.type:print('OBJ',o.name,o.type,[round(v,2) for v in o.matrix_world.translation],o.users_collection[0].name)
