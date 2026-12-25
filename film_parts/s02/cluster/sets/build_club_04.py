"""render script"""
import bpy, sys, math
D = bpy.data; C = D.collections; S = bpy.context.scene
def kill(c):
    for k in list(c.children): kill(k)
    for o in list(c.objects): D.objects.remove(o, do_unlink=True)
    D.collections.remove(c)
for n in ('状态_01', '状态_01_Mel杯倒扣', '烟_04', '灯_04-05补光', '试看机位'):
    if n in C: kill(C[n])
for n in ('状态_04', '状态_Mel杯倒满', '道具_霰弹和车钥匙_04-20'): C[n].hide_render = C[n].hide_viewport = False
D.objects['地面']['wet'] = 1.; D.objects['地面'].update_tag()
for n, v in (('CLOCK_hour', (10+50/60)/12), ('CLOCK_minute', 50/60)): D.objects[n].rotation_euler = (0, v*2*math.pi, 0)
S.render.fps = 30; S.frame_start = 1; S.frame_set(1)
bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1], compress=True)
