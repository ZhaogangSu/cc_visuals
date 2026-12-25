"""放在 take.py 前面跑：把链接来的主角道具网格变成景里自己的，拍摄脚本随便改。没有主角道具就什么也不做。"""
import sys as _s,os as _o;_s.path.append(_o.path.join(_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))),'.tools','py'))
import bpy,os,sys
if any(o.get('hero_data') for o in bpy.data.objects):
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import hero
    hero.fetch(bpy.data.filepath)
    if any(l.is_missing for l in bpy.data.libraries if '/hero/bin/' in l.filepath.replace(os.sep,'/')):
        for l in bpy.data.libraries:
            if os.path.exists(bpy.path.abspath(l.filepath)):l.reload()
    print('hero: %d meshes from cluster/hero/bin'%hero.local())
