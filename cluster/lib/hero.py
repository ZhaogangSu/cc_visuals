"""主角道具：取来、摆进景里、出新版时一条命令重换（位置、动画、换过的屏幕图都留着）。见 主角道具.md
  B="blender -b --factory-startup cluster/sets/X.blend --python-exit-code 1 -P cluster/lib/hero.py --"
  $B add hearse --at 0,3,0 --rotz 90 --replace "OldHearse*"    取最新的灵车摆进来；--replace 把旧占位删掉（没写 --at 就摆在第一个旧物体的位置和朝向）
  $B add yukon --name yukon_2 --at 4,9,0 --lod                 同一样可以摆好几份，各起一个名；--lod 用低面数的
  $B refresh                                                   这个景里所有主角道具换成最新版并存盘（08:00 定稿后跑这一条）
  $B list                                                      看景里有哪些、是不是最新
  自己的建景脚本里也能用：import hero; h=hero.add('casket',at=(0,0,.6)); h['Lid'] 就是盖子（按道具 .md 里的部件名取）; hero.done()
重换规则：部件按原名一一对上。你挪过、转过、做过动画、加过约束、藏起来的都搬到新的上；没动过的用新版自己的。
挂在道具上的别的东西（雪、花、镜头）继续挂着。换过的贴图（手机屏幕）也搬。直接改过道具材质的节点不会搬，请另做一层。
存盘时在旁边写 X.hero.json，记下用的是哪一版，合包时核对全片是同一版。
存盘后景里不带道具的网格，只指着 cluster/hero/bin/<道具>.<版本>.blend（不用推，合包会放好；全片每版只有一份），所以景不会变大。
你改过的网格、带形态键的网格照旧存在景里。拍摄脚本要改道具网格的话，在 take.py 前面加 -P cluster/lib/hero_local.py（film.py 和正式渲染都会自动加）。"""
import bpy,sys,os,json,math,fnmatch,hashlib,re,shutil,subprocess as sp
import numpy as np
from mathutils import Matrix,Vector
C=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));ROOT=os.path.dirname(C)
HERO={'hearse':('s18','hearse.blend','HERO_hearse'),'cabin':('s04','hearse_cabin.blend','HERO_cabin'),'casket':('s15','casket.blend','HERO_casket'),'roses':('s16','roses.blend','HERO_roses'),'blackphone':('s07','blackphone.blend','HERO_blackphone'),
      'cupphone':('s08','cupphone.blend','HERO_cupphone'),'tablet':('s08','cupphone.blend','HERO_tablet'),'yukon':('s14','yukon.blend','HERO_yukon'),'mints':('s19','mints.blend','HERO_mints'),'shouban':('s17','shouban.blend','HERO_shouban')}
def repo():
    """取素材用单独的临时仓库，不动你自己的仓库"""
    d=os.path.join(ROOT,sp.run(['git','rev-parse','--git-common-dir'],cwd=ROOT,capture_output=True,text=True).stdout.strip() or '.git','film-fetch.git')
    if not os.path.isdir(d):
        u=sp.run(['git','remote','get-url','origin'],cwd=ROOT,capture_output=True,text=True).stdout.strip();sp.run(['git','init','-q','--bare',d+'.new']);sp.run(['git','-C',d+'.new','remote','add','origin',u])
        try:os.replace(d+'.new',d)
        except OSError:pass
    return d
_r=[]
def git(*a):
    if not _r:_r.append(repo())
    r=sp.run(['git','-c','core.quotepath=off','-C',_r[0],*a],capture_output=True);return r.stdout if r.returncode==0 else None
_got={}
def get(what):
    """最新的道具文件和它的版本号"""
    b,f,_=HERO[what]
    if f in _got:return _got[f]
    r=f'refs/remotes/origin/claude/film-{b}';git('fetch','-q','--depth=1','--filter=blob:none','origin',f'+refs/heads/claude/film-{b}:{r}');h=git('rev-parse','-q','--verify',f'{r}:cluster/hero/{f}');p=f'{C}/hero/{f}'
    if h:
        h=h.decode().strip();cur=git('hash-object',os.path.abspath(p)) if os.path.exists(p) else b''
        if (cur or b'').decode().strip()!=h:
            d=git('cat-file','blob',h)
            if not d:raise RuntimeError('取不到 '+f)
            os.makedirs(f'{C}/hero',exist_ok=True)
            with open(p+'.part','wb') as o:o.write(d)
            os.replace(p+'.part',p)
    elif os.path.exists(p):h=git('hash-object',os.path.abspath(p)).decode().strip()
    else:raise RuntimeError(f'claude/film-{b} 还没有推 cluster/hero/{f}')
    _got[f]=(p,h);return p,h
class Part(dict):
    def __missing__(s,k):raise KeyError(f'这个道具没有部件 {k}，有：{sorted(s)}')
def colls():return [c for c in bpy.data.collections if c.get('hero') and not c.library]
def parts(c):return Part({o['hero_part']:o for o in c.all_objects if o.get('hero_part')})
flat=lambda m:[round(v,6) for r in m for v in r]
def images(m):return {n.name:n.image.name if n.image else '' for n in m.node_tree.nodes if n.type=='TEX_IMAGE'} if m and m.node_tree else {}
def binfile(p,sha):
    """这一版道具的固定存放处；返回文件名"""
    if not re.fullmatch('[0-9a-f]{40}',sha or ''):return ''
    n=f'{os.path.basename(p)[:-6]}.{sha[:8]}.blend';q=f'{C}/hero/bin/{n}'
    if not os.path.exists(q):
        os.makedirs(os.path.dirname(q),exist_ok=True);shutil.copyfile(p,q+'.part');os.replace(q+'.part',q)
    return n
def _sum(m):
    h=hashlib.md5(repr((len(m.vertices),len(m.edges),len(m.polygons),len(m.loops),len(m.materials),sorted((a.name,a.data_type,a.domain) for a in m.attributes),[g.name for g in m.uv_layers])).encode())
    for d,k,n,t in((m.vertices,'co',3,'f'),(m.loops,'vertex_index',1,'i'),(m.polygons,'material_index',1,'i')):
        x=np.empty(len(d)*n,t);d.foreach_get(k,x);h.update(x.tobytes())
    for l in m.uv_layers:x=np.empty(len(l.uv)*2,'f');l.uv.foreach_get('vector',x);h.update(x.tobytes())
    return h.hexdigest()
def slim(path):
    """没改过的道具网格换成指向 hero/bin 的链接"""
    F={}
    for m in list(bpy.data.meshes):
        if m.library or not m.get('hero_file') or not m.users or m.shape_keys or m.animation_data or len(m.vertices)<500 or not os.path.exists(f"{C}/hero/bin/{m['hero_file']}") or _sum(m)!=m['hero_sum']:continue
        F.setdefault(m['hero_file'],[]).append(m)
    n=0
    for f,M in F.items():
        q=f'{C}/hero/bin/{f}'
        with bpy.data.libraries.load(q,link=True) as (s,d):
            M=[m for m in M if m['hero_mesh'] in s.meshes];d.meshes=[m['hero_mesh'] for m in M]
        for m,l in zip(M,d.meshes):
            if not l or len(l.vertices)!=len(m.vertices):continue
            U=[(o,[x.material for x in o.material_slots]) for o in bpy.data.objects if o.data==m]
            l0=m.name;m.user_remap(l);n+=1
            for o,X in U:
                o['hero_data']=json.dumps([l0,f,m['hero_mesh'],m['hero_sum']])
                for x,t in zip(o.material_slots,X):x.link='OBJECT';x.material=t
            bpy.data.meshes.remove(m)
    return n
def local():
    """链接来的道具网格变回景里自己的，跟没拆过一样；找不到文件就报错"""
    G={}
    for o in bpy.data.objects:
        if o.get('hero_data') and o.type in('MESH','EMPTY'):
            if o.data is None or (o.data.library and o.data.is_missing):raise RuntimeError(f'{o.name} 缺主角道具文件 cluster/hero/bin/{json.loads(o["hero_data"])[1]}：跑 gather.py（各台自己的机器上跑 hero.py -- fetch）')
            if o.data.library:G.setdefault(o.data,[]).append(o)
    for l,U in G.items():
        nm,f,k,h=json.loads(U[0]['hero_data']);X=[[(x.material) for x in o.material_slots] for o in U];m=l.copy();m.name=nm;l.user_remap(m);m['hero_mesh']=k;m['hero_file']=f;m['hero_sum']=h
        for i in range(len(m.materials)):
            t=[x[i] for x in X];m.materials[i]=t[0]
            for o,x in zip(U,t):
                if x==t[0]:o.material_slots[i].material=None;o.material_slots[i].link='DATA'
    for o in [o for o in bpy.data.objects if o.get('hero_data')]:del o['hero_data']
    if G:
        bpy.data.orphans_purge(do_local_ids=False,do_linked_ids=True,do_recursive=True)
        for l in list(bpy.data.libraries):
            if '/hero/bin/' in l.filepath.replace(os.sep,'/') and not l.users_id:bpy.data.libraries.remove(l)
    return len(G)
def fetch(blend=None):
    """按 X.hero.json 把景要的那几版道具取到 hero/bin"""
    import glob
    for j in [os.path.splitext(blend)[0]+'.hero.json'] if blend else glob.glob(f'{C}/sets/*.hero.json'):
        for v in json.load(open(j,encoding='utf-8')).values() if os.path.exists(j) else ():
            b,f,_=HERO[v['hero']];q=f"{C}/hero/bin/{f[:-6]}.{v['sha'][:8]}.blend"
            if os.path.exists(q) or len(v['sha'])!=40:continue
            get(v['hero']);d=git('cat-file','blob',v['sha'])
            if d is None:git('fetch','-q','origin',v['sha']);d=git('cat-file','blob',v['sha'])
            if d is None:print('取不到',f,v['sha'][:8]);continue
            os.makedirs(os.path.dirname(q),exist_ok=True);open(q+'.part','wb').write(d);os.replace(q+'.part',q);print('fetched',os.path.relpath(q,ROOT))
def _load(what,lod):
    p,sha=get(what);cn=HERO[what][2]
    with bpy.data.libraries.load(p,link=False) as (s,d):
        if lod:cn=next((x for x in(cn+'_LOD',what+'_LOD','_LOD') if x in s.collections),None) or next((x for x in s.collections if x.endswith('_LOD') and what in x.lower()),None)
        if cn not in s.collections:raise RuntimeError(f'{os.path.basename(p)} 里没有集合 {cn or "_LOD"}，有：{list(s.collections)}')
        names=list(s.objects);mats=list(s.materials);ms=list(s.meshes);d.collections=[cn];d.objects=list(names);d.materials=list(mats);d.meshes=list(ms)
    c=d.collections[0];keep=set(c.all_objects)
    for n,o in zip(names,d.objects):
        if o in keep:o['hero_part']=n;o['hero_rest']=flat(o.matrix_basis)
        elif o:
            up=any(o==x.parent for x in keep)
            if up:raise RuntimeError(f'道具 {what} 的部件挂在集合外的物体 {n} 上，请告诉做道具的那台')
            bpy.data.objects.remove(o)
    for n,m in zip(mats,d.materials):
        if m:m['hero_mat']=n;m['hero_img']=json.dumps(images(m),ensure_ascii=False)
    for n,m in zip(ms,d.meshes):
        if m and m.users:m['hero_mesh']=n;m['hero_sum']=_sum(m);m['hero_file']=binfile(p,sha)
    c['hero']=what;c['hero_sha']=sha;c['hero_lod']=bool(lod);return c
def roots(c):
    s=set(c.all_objects);return [o for o in s if o.parent not in s]
def add(what,name=None,at=None,rotz=0,matrix=None,replace=None,parent=None,lod=False):
    """摆一份；返回 {部件名: 物体}"""
    name=name or what;local()
    if any(c.get('hero_as')==name for c in colls()):raise RuntimeError(f'景里已有 {name}，换新版用 refresh，再摆一份请另起名字')
    old=[o for o in bpy.context.scene.objects if replace and fnmatch.fnmatch(o.name,replace)]
    if replace and not old:raise RuntimeError('没有叫这个的旧物体：'+replace)
    c=_load(what,lod);c['hero_as']=name;c.name='HERO_'+name+('_LOD' if lod else '');bpy.context.scene.collection.children.link(c)
    if matrix is None:
        if at is not None or not old:matrix=Matrix.Translation(Vector(at or (0,0,0)))@Matrix.Rotation(math.radians(rotz),4,'Z')
        else:
            bpy.context.view_layer.update();o=next((o for o in old if o.parent not in old),old[0]);l,r,_=o.matrix_world.decompose();matrix=Matrix.LocRotScale(l,r,None)@Matrix.Rotation(math.radians(rotz),4,'Z')
    bpy.context.view_layer.update()
    for o in roots(c):
        w=o.matrix_world.copy()
        if parent:o.parent=parent;o.matrix_parent_inverse=Matrix()
        o.matrix_basis=matrix@w
    if old:
        s=set(old);ext=[o for o in bpy.data.objects if o.parent in s and o not in s]
        if ext:print('  注意：这些东西原来挂在旧占位上，现在没有了父物体（位置不变）：',[o.name for o in ext][:12])
        bpy.context.view_layer.update();W=[(o,o.matrix_world.copy()) for o in ext]
        an=[o.name for o in old if o.animation_data and o.animation_data.action]
        if an:print('  注意：旧占位上有动画，要自己接到新的部件上：',an[:12])
        for o in old:bpy.data.objects.remove(o)
        for o,w in W:o.matrix_world=w
    print(f'hero: {name} <- {HERO[what][1]} {c["hero_sha"][:8]}，部件 {sorted(parts(c))[:40]}');return parts(c)
def _anim(a,b):
    """a 上的动画搬到 b"""
    s=getattr(a,'animation_data',None)
    if not s:return 0
    d=b.animation_data or b.animation_data_create();n=0
    if s.action:
        d.action=s.action;n+=1
        try:d.action_slot=s.action_slot
        except Exception:pass
        for k in('action_blend_type','action_influence','action_extrapolation'):setattr(d,k,getattr(s,k))
    have={(f.data_path,f.array_index) for f in d.drivers}
    for f in s.drivers:
        if (f.data_path,f.array_index) not in have:d.drivers.from_existing(src_driver=f);n+=1
    if len(s.nla_tracks):print('  注意：',a.name,'有 NLA 轨，没有搬，请先并成普通动作')
    return n
def refresh(only=None,force=False):
    done=[];local()
    for c in colls():
        w=c['hero']
        if only and w not in only and c.get('hero_as') not in only:continue
        if get(w)[1]==c['hero_sha'] and not force:print(f'hero: {c.get("hero_as")} 已是最新 {c["hero_sha"][:8]}');continue
        bpy.context.view_layer.update();old=parts(c);nm=c.name;sha0=c['hero_sha'];N=_load(w,c.get('hero_lod'));new=parts(N);N['hero_as']=c.get('hero_as',w);mv=an=0
        gone=[k for k in old if k not in new]
        if gone:print(f'  注意：新版 {w} 没有这些部件了：{gone}，挂在上面的动画和东西会丢')
        rm={bpy.data.materials.get(s.material.name) for o in old.values() for s in o.material_slots if s.material}
        for k,o in old.items():
            if k not in new:continue
            n=new[k];an+=_anim(o,n);moved=flat(o.matrix_basis)!=[round(v,6) for v in o.get('hero_rest',[])] or (o.animation_data and o.animation_data.action)
            inside=o.parent and o.parent.get('hero_part') and o.parent.name in c.all_objects
            if not inside:n.parent=o.parent;n.parent_type=o.parent_type;n.parent_bone=o.parent_bone;n.matrix_parent_inverse=o.matrix_parent_inverse.copy()
            if moved or not inside:
                n.rotation_mode=o.rotation_mode
                for q in('location','rotation_euler','rotation_quaternion','rotation_axis_angle','scale','delta_location','delta_rotation_euler','delta_scale'):setattr(n,q,getattr(o,q))
                mv+=1
            for q in('hide_render','hide_viewport','visible_camera','visible_shadow','visible_glossy','visible_diffuse','visible_transmission','pass_index'):setattr(n,q,getattr(o,q))
            nc={x.name for x in n.constraints}
            for x in o.constraints:
                if x.name not in nc:n.constraints.copy(x)
            for q in o.keys():
                if q not in('hero_part','hero_rest') and q not in n.keys():
                    try:n[q]=o[q]
                    except Exception:pass
            if o.data and n.data and o.data!=n.data and type(o.data)==type(n.data):
                an+=_anim(o.data,n.data)
                ok,nk=getattr(o.data,'shape_keys',None),getattr(n.data,'shape_keys',None)
                if ok and nk:an+=_anim(ok,nk)
        NM={s.material['hero_mat']:s.material for o in new.values() for s in o.material_slots if s.material and s.material.get('hero_mat')}
        MM=[]
        for m in rm:
            t=NM.get(m.get('hero_mat')) if m else None
            if not t or t==m:continue
            MM.append((m,t))
            was=json.loads(m.get('hero_img','{}'));now=images(m)
            for k,i in now.items():
                if i!=was.get(k) and k in t.node_tree.nodes:t.node_tree.nodes[k].image=bpy.data.images.get(i);print(f'  换过的贴图搬过去：{m["hero_mat"]} / {i}')
            an+=_anim(m,t)
            if m.node_tree and t.node_tree:an+=_anim(m.node_tree,t.node_tree)
            if [x.name for x in m.node_tree.nodes if x.name not in t.node_tree.nodes]:print(f'  注意：材质 {m["hero_mat"]} 里多出来的节点没有搬')
        for k,o in old.items():         # 别处指着旧部件的（父子、约束、焦点、驱动）都改指新的
            if k in new:o.user_remap(new[k])
        for o in bpy.data.objects:
            if o.instance_collection==c:o.instance_collection=N
        for p in [s.collection for s in bpy.data.scenes]+list(bpy.data.collections):
            if c.name in p.children and p.children[c.name]==c:
                if N.name not in p.children:p.children.link(N)
                p.children.unlink(c)
        nn={k:o.name for k,o in old.items()};dead=[o for o in old.values()]
        for x in list(c.children_recursive):bpy.data.collections.remove(x)
        bpy.data.collections.remove(c)
        for o in dead:bpy.data.objects.remove(o)
        for m,t in MM:
            q=m.name
            if not any(s.material==m for o in bpy.data.objects for s in o.material_slots):m.name=q+'_old';t.name=q
        for k,o in new.items():
            if k in nn:o.name=nn[k]
        N.name=nm;done.append(N['hero_as']);print(f'hero: {N["hero_as"]} {sha0[:8]} -> {N["hero_sha"][:8]}，{len(new)} 个部件，留住 {mv} 个位置、{an} 处动画')
    return done
def share():
    """同一样道具摆了几份：网格和材质共用一份，省内存"""
    f={}
    for c in colls():
        for k,o in parts(c).items():
            q=(c['hero_sha'],bool(c.get('hero_lod')),k)
            if o.data and q in f and f[q].type==o.type and o.type=='MESH' and o.data!=f[q].data and not o.data.animation_data and not o.data.shape_keys and all(images(s.material)==json.loads(s.material.get('hero_img','{}')) for s in o.material_slots if s.material):o.data=f[q].data
            else:f.setdefault(q,o)
def used():return {c.get('hero_as',c['hero']):dict(hero=c['hero'],sha=c['hero_sha'],lod=bool(c.get('hero_lod'))) for c in colls()}
def done(path=None):
    """存盘，并写 X.hero.json"""
    share();path=path or bpy.data.filepath;bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
    bpy.ops.file.pack_all();n=slim(path);bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
    for l in bpy.data.libraries:
        b=os.path.basename(l.filepath.replace('\\','/'))
        if '/hero/bin/' in l.filepath.replace(os.sep,'/'):l.filepath='//'+os.path.relpath(f'{C}/hero/bin/{b}',os.path.dirname(os.path.abspath(path))).replace(os.sep,'/')
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(path),compress=True,relative_remap=False)
    for x in(path+'1',):
        if os.path.exists(x):os.unlink(x)
    if n:local();print(f'  {n} 个道具网格放在 cluster/hero/bin，景里只留指针')
    json.dump(used(),open(os.path.splitext(path)[0]+'.hero.json','w',encoding='utf-8'),indent=1);print('saved',path,f'{os.path.getsize(path)/1e6:.1f} MB'+('   超过 90 MB，推不上去' if os.path.getsize(path)>90e6 else ''))
if __name__=='__main__' and '--' in sys.argv:
    import argparse
    P=argparse.ArgumentParser(prog='hero.py',description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);P.add_argument('do',choices=['add','refresh','list','fetch']);P.add_argument('what',nargs='*');P.add_argument('--name');P.add_argument('--at');P.add_argument('--rotz',type=float,default=0);P.add_argument('--replace');P.add_argument('--parent');P.add_argument('--lod',action='store_true');P.add_argument('--force',action='store_true');P.add_argument('--out')
    a=P.parse_args([x.replace('--at=','--at=') for x in sys.argv[sys.argv.index('--')+1:]])
    if a.do=='fetch':fetch()
    elif a.do=='list':
        for c in colls():
            try:new=get(c['hero'])[1]
            except RuntimeError as e:new='';print(' ',e)
            print(c.get('hero_as'),c['hero'],c['hero_sha'][:8],'最新' if new==c['hero_sha'] else f'有新版 {new[:8]}',sorted(parts(c)))
    elif a.do=='add':
        for w in a.what:
            if w not in HERO:sys.exit(f'没有 {w}，有：{list(HERO)}')
            add(w,name=a.name,at=tuple(map(float,a.at.split(','))) if a.at else None,rotz=a.rotz,replace=a.replace,parent=bpy.data.objects[a.parent] if a.parent else None,lod=a.lod)
        done(a.out)
    elif refresh(a.what or None,a.force):done(a.out)
    else:
        json.dump(used(),open(os.path.splitext(bpy.data.filepath)[0]+'.hero.json','w',encoding='utf-8'),indent=1)
