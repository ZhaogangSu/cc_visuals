"""Preflight one take on CPU, before burning GPU hours; no rendering.  预检一镜，不渲。

  blender -b --factory-startup cluster/sets/X.blend --python-exit-code 1 -P cluster/takes/05-03/take.py -P cluster/lib/bake.py -- 05-03

Steps through the take, runs checks.py, writes cluster/work/check/05-03.json.
"""
import bpy,sys,os,json,argparse,hashlib
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import tk,checks
A=argparse.ArgumentParser();A.add_argument('take');a=A.parse_args(sys.argv[sys.argv.index('--')+1:])
J=tk.take(a.take);N=J['frames'];s=bpy.context.scene;bad=checks.scene(J);sig=[]
for i in range(9):
    f=round(1+(N-1)*i/8);s.frame_set(f);d=bpy.context.evaluated_depsgraph_get();c=s.camera.evaluated_get(d) if s.camera else None
    m=[round(v,4) for r in c.matrix_world for v in r] if c else []
    if any(v!=v or abs(v)>1e6 for v in m):bad.append(f'第{f}帧机位坏了 camera matrix invalid')
    sig.append(m)
if len(sig)>1 and all(x==sig[0] for x in sig):bad.append('镜头从头到尾没动 camera never moves')
live=bool(bpy.app.handlers.frame_change_pre or bpy.app.handlers.frame_change_post or bpy.app.handlers.render_pre or bpy.app.handlers.depsgraph_update_post)
tri=0
d=bpy.context.evaluated_depsgraph_get()
for o in d.object_instances:
    try:
        if o.object.type=='MESH' and not o.is_instance:tri+=len(o.object.data.polygons)
    except Exception:pass
tex=sum(im.size[0]*im.size[1]*(4 if not im.is_float else 16) for im in bpy.data.images if im.users and im.source!='GENERATED')/1e9
if tex>7:bad.append(f'贴图合计约 {tex:.1f}GB，可能超过 10GB 显存 textures may not fit')
o=os.path.join(tk.WORK,'check');os.makedirs(o,exist_ok=True)
json.dump(dict(take=a.take,frames=N,polygons=tri,texture_gb=round(tex,2),live_python=live,cams=hashlib.md5(json.dumps(sig).encode()).hexdigest(),warnings=bad),open(os.path.join(o,a.take+'.json'),'w'),ensure_ascii=False,indent=1)
print(f'[bake] {a.take} {N} frames, {tri/1e6:.2f}M polys, textures {tex:.2f}GB','LIVE' if live else '')
for b in bad:print('[bake]',a.take,'WARN',b)
