"""render script"""
import bpy,os,re
PEOPLE=re.compile(r'\b(human|body|smplx?|mpfb|makehuman|mannequin|skeleton|eyelash|eyebrow)\b|人体|人偶|遗体|全身',re.I)
def scene(J):
    bad=[];s=bpy.context.scene
    if not s.camera:bad.append('没有机位 no camera')
    if J.get('frames',0)<1:bad.append('take.json 的 frames 不对')
    if s.frame_end not in(250,J['frames']):bad.append(f"场景 frame_end={s.frame_end}，take.json 写 {J['frames']}（以 take.json 为准）")
    for im in bpy.data.images:
        if im.source in('FILE','SEQUENCE','MOVIE','TILED') and im.users and not im.packed_file and not im.packed_files:
            p=bpy.path.abspath(im.filepath,library=im.library)
            ok=os.path.exists(p.replace('<UDIM>','1001'));inside='/cluster/' in p.replace('\\','/')
            if not ok:bad.append(f'缺贴图 missing image {im.name}: {im.filepath}')
            elif not inside:bad.append(f'贴图没打包，指着 cluster/ 外面 image not packed: {im.name}: {p}')
    for f in bpy.data.fonts:
        if f.filepath not in('','<builtin>') and not f.packed_file and f.users and not(os.path.exists(bpy.path.abspath(f.filepath)) and '/cluster/' in bpy.path.abspath(f.filepath)):bad.append(f'字体没打包 font not packed: {f.name}: {f.filepath}')
    for l in bpy.data.libraries:
        p=bpy.path.abspath(l.filepath)
        if not os.path.exists(p):bad.append(f'缺外部库 missing library {l.filepath}')
        elif '/cluster/' not in p:bad.append(f'外部库在 cluster/ 外面 {p}')
    if getattr(bpy.data,'texts',None):
        for v in bpy.data.volumes:
            p=bpy.path.abspath(v.filepath)
            if v.users and not v.packed_file and not(os.path.exists(p.replace('#','0')) or v.is_sequence):bad.append(f'缺体积文件 {v.filepath}')
    for o in s.objects:
        if o.hide_render:continue
        for m in o.modifiers:
            if m.type in('CLOTH','SOFT_BODY','FLUID','DYNAMIC_PAINT') and m.show_render:bad.append(f'{o.name} 有没烘焙的模拟 {m.type}')
        if o.particle_systems:
            for p in o.particle_systems:
                if p.settings.type=='EMITTER' and not p.point_cache.is_baked:bad.append(f'{o.name} 粒子没烘焙，断点续渲会对不上')
        if o.type=='MESH' and (PEOPLE.search(o.name.replace('_',' ').replace('.',' ')) or PEOPLE.search(o.data.name.replace('_',' ').replace('.',' '))):bad.append(f'像是人体，要删掉？ {o.name}')
    if s.rigidbody_world and s.rigidbody_world.collection and s.rigidbody_world.collection.objects and not s.rigidbody_world.point_cache.is_baked:bad.append('刚体没烘焙')
    return list(dict.fromkeys(bad))
