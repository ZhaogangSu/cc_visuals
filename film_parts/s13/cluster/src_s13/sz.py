import bpy
with bpy.data.libraries.load('/root/w/shell/s13_a_shell.blend') as (a,b):b.meshes=a.meshes;b.images=a.images
print('图',sum(i.packed_file.size for i in bpy.data.images if i.packed_file)/1e6)
for i in sorted((i for i in bpy.data.images if i.packed_file),key=lambda i:-i.packed_file.size)[:14]:print(i.name,i.packed_file.size//1000,i.file_format,i.use_fake_user)
for m in sorted(b.meshes,key=lambda m:-len(m.loops))[:22]:print(m.name,len(m.vertices),len(m.loops),[a.name for a in m.attributes])
print(sum(len(m.loops) for m in b.meshes))
import os
for k in('meshes','images'):
    x={d for d in getattr(bpy.data,k)};p=f'/root/w/shell/try/{k}.blend';bpy.data.libraries.write(p,x if k=='images' else {m for m in x},compress=True);print(k,os.path.getsize(p)/1e6)
p='/root/w/shell/try/m.blend'
for m in bpy.data.meshes:m.materials.clear()
bpy.data.libraries.write(p,set(bpy.data.meshes),compress=True);print('净网格',os.path.getsize(p)/1e6)
