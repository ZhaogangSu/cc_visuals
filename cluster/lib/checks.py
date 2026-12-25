"""Scene checks shared by preview.py and bake.py (inside Blender)."""
import bpy,os,re
PEOPLE=re.compile(r'\b(human|body|smplx?|mpfb|makehuman|mannequin|skeleton|eyelash|eyebrow)\b|人体|人偶|遗体|全身',re.I)
BONES=re.compile(r'thigh|clavicle|spine|pelvis|left_?hip|upper_?arm|fore_?arm',re.I)
def people(o):
    """单说 body 不算（车身、瓶身、机身都叫 body）；要名字、材质、贴图名里另有人体词，或挂着人体骨架"""
    a=[re.sub(r'[_.]',' ',n) for n in [o.name,o.data.name]+[s.material.name for s in o.material_slots if s.material]]
    for s in o.material_slots:
        t=s.material and s.material.node_tree
        if t:a+=[re.sub(r'[_.]',' ',n.image.name) for n in t.nodes if n.type=='TEX_IMAGE' and n.image]
    if any(m[0].lower()!='body' for n in a for m in PEOPLE.finditer(n)) or any(re.search(r'\b(fe)?male\b|\b(wo)?man\b|\bperson\b',n,re.I) for n in a[:2]):return True
    return any(m.type=='ARMATURE' and m.object and m.object.type=='ARMATURE' and sum(bool(BONES.search(b.name)) for b in m.object.data.bones)>=3 for m in o.modifiers)
_src={}
def in_script(p):
    """这张图是 take.py 或 lib 里按路径现读的（换台机器照样找得到），不是存死在 blend 里的"""
    r=p.replace('\\','/').split('/cluster/')[0]+'/cluster'
    if r not in _src:
        import glob
        t=''
        for f in glob.glob(r+'/takes/**/*.py',recursive=True)+glob.glob(r+'/lib*/**/*.py',recursive=True):
            try:t+=open(f,encoding='utf-8',errors='ignore').read()
            except OSError:pass
        _src[r]=t
    b=os.path.basename(p);return b in _src[r] or os.path.basename(os.path.dirname(p)) in _src[r].replace('cluster/sets','')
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
            elif inside and im.filepath[:2]!='//' and not in_script(p):bad.append(f'贴图存的是绝对路径 absolute path: {im.name}: {im.filepath}')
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
        if o.type=='MESH' and people(o):bad.append(f'像是人体，要删掉？ {o.name}')
    if s.rigidbody_world and s.rigidbody_world.collection and s.rigidbody_world.collection.objects and not s.rigidbody_world.point_cache.is_baked:bad.append('刚体没烘焙')
    return list(dict.fromkeys(bad))
