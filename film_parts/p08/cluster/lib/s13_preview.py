"""render script"""
import bpy,sys
a=sys.argv[sys.argv.index('--')+1:]; S=bpy.context.scene; r=S.render
r.engine='CYCLES'; S.cycles.device='CPU'; S.cycles.samples=int(a[2]) if len(a)>2 else 12; S.cycles.use_adaptive_sampling=True; S.cycles.use_denoising=True
S.cycles.max_bounces=5; S.cycles.diffuse_bounces=2; S.cycles.glossy_bounces=3; S.cycles.transmission_bounces=4; S.cycles.volume_bounces=0
r.resolution_x,r.resolution_y,r.resolution_percentage=320,180,100; r.image_settings.file_format='PNG'; r.threads_mode='FIXED'; r.threads=2; r.use_persistent_data=True
fr=[int(x) for x in a[1].split(',')] if a[1]!='auto' else [round(1+(S.frame_end-1)*i/5) for i in range(6)]
print('CAM',S.camera and S.camera.name,'END',S.frame_end)
T=sys.modules.get('text3d')
pass
for f in fr:
    S.frame_set(f); r.filepath=f'{a[0]}/{f:04d}.png'; bpy.ops.render.render(write_still=True)
