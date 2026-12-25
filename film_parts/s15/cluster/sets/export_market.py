
import bpy,sys,os
D=bpy.data;R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for c in('站位','机位'):
    k=D.collections.get(c)
    for o in list(k.objects):D.objects.remove(o)
    D.collections.remove(k)
T='# In a take:  exec(bpy.data.texts["market_switch"].as_string(), globals())   then  场(17,"后")\n'+open(R+'/s15/开关.py').read()
t=D.texts.new('market_switch');t.write(T)
exec(T);场(16,'前')
for _ in range(3):D.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1],compress=True)
print('OUT',os.path.getsize(sys.argv[-1])/1e6,[i.name for i in D.images if i.source=='FILE' and not i.packed_file])
