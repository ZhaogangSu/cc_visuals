"""render script"""
import bpy,sys,os,zlib,struct
import numpy as np
C=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D=bpy.data;PX,SNOW=sys.argv[sys.argv.index('--')+1:][:2]
for o in list(D.objects):D.objects.remove(o)
def png16(a,p):
    h,w=a.shape;q=(np.clip(a,0,1)*65535).astype('>u2');raw=b''.join(b'\0'+q[i].tobytes() for i in range(h-1,-1,-1));ch=lambda t,d:struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d))
    open(p,'wb').write(b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',w,h,16,0,0,0,0))+ch(b'IDAT',zlib.compress(raw,9))+ch(b'IEND',b''))
with D.libraries.load(SNOW) as(a,b):b.materials=['雪地']
sm=b.materials[0];sm.name='S7_雪地';sm.use_fake_user=True
i=D.images['扫_雪净_高'];n=i.size[0];p=np.empty(n*n*4,'f');i.pixels.foreach_get(p);p=p.reshape(n,n,4)[:,:,0].reshape(n//2,2,n//2,2).mean((1,3));png16(p,PX+'/sn_h.png')
def load(f,cs):
    i=D.images.load(os.path.join(PX,f));i.name='S7_'+f.rsplit('.',1)[0];i.colorspace_settings.name=cs;i.pack();i.filepath='';i.use_fake_user=True;return i
SW={'扫_泥_糙':'mud_r.jpg','扫_泥_色':'mud_c.jpg','扫_泥_高':'mud_h.jpg','扫_雪脏_色':'sd_c.jpg','扫_雪脏_高':'sd_h.jpg','扫_雪净_高':'sn_h.png','泥_色.jpg':'mud2_c.jpg','雪_高.png':'sn0_h.png'}
for q in sm.node_tree.nodes:
    if q.type=='TEX_IMAGE':
        o=q.image;q.image=D.images.get('S7_'+SW[o.name].rsplit('.',1)[0]) or load(SW[o.name],o.colorspace_settings.name)
for k in SW:D.images.remove(D.images[k])
for f,cs in(('s3_disp.png','Non-Color'),('wa_diff.jpg','sRGB'),('wa_disp.png','Non-Color'),('wa_nor.jpg','Non-Color'),('wa_rough.jpg','Non-Color')):load(f,cs)
with D.libraries.load(C+'/hero/roses.blend') as(a,b):b.objects=['PETAL_01','PETAL_11','PETAL_13','PETAL_03']
for o in b.objects:o.name='S7_'+o.name;bpy.context.scene.collection.objects.link(o)
v=D.images['ROSE_petal_vein_bruise_crease'];v.scale(1536,1536);v.file_format='JPEG';v.pack()
D.orphans_purge(do_recursive=True);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=C+'/sets/props_0107.blend',compress=True)
for i in D.images:print('IMG',i.name,i.size[:],i.packed_file and len(i.packed_file.data))
