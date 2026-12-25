"""render script"""
import bpy,os,sys
if any(o.get('hero_data') for o in bpy.data.objects):
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import hero
    hero.fetch(bpy.data.filepath)
    if any(l.is_missing for l in bpy.data.libraries if '/hero/bin/' in l.filepath.replace(os.sep,'/')):
        for l in bpy.data.libraries:
            if os.path.exists(bpy.path.abspath(l.filepath)):l.reload()
    print('hero: %d meshes from cluster/hero/bin'%hero.local())
