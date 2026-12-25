"""render script"""
import bpy,sys,os
K,OUT=sys.argv[sys.argv.index('--')+1:][:2];D=bpy.data;O=D.objects;C=D.collections;SC=bpy.context.scene;H=os.path.dirname(os.path.abspath(__file__))
def kill(n):
    c=C.get(n)
    if not c:return
    for o in list(c.all_objects):D.objects.remove(o)
    for x in list(c.children_recursive):C.remove(x)
    C.remove(c)
def app(f,names,parent=None):
    before=set(O.keys());
    with D.libraries.load(f'{H}/{f}',link=False) as (a,b):b.collections=[n for n in names if n in a.collections];miss=[n for n in names if n not in a.collections]
    if miss:print('缺',miss)
    new=[]
    for c in b.collections:SC.collection.children.link(c);new+=[o for o in c.all_objects if o]
    s=set(new);tmp=set()
    for o in new:
        p=o.parent
        if p is not None and p not in s:
            base=p.name.split('.')[0];q=next((O[n] for n in(base,base+'.001') if n in O and n in before and O[n] in keep_roots),None)
            tmp.add(p)
            if q:mpi=o.matrix_parent_inverse.copy();o.parent=q;o.matrix_parent_inverse=mpi
            else:print('没有爹',o.name,p.name)
        elif p is None and parent:o.parent=parent
    for p in tmp:
        if p.name not in before:
            try:D.objects.remove(p)
            except Exception as e:print(e)
    return new
for n in('ROSES_TILTED','摆位_11','PHOTO_FRAME','快餐店','楼道','外婆家','灯_快餐店','灯_楼道','灯_外婆家'):kill(n)
if K=='car':
    R=O['真灵车_根']
    def under(o):
        while o:
            if o is R:return True
            o=o.parent
    keep_roots={o for o in O if under(o)}
    app('cabin.blend',['中控台','中控屏','空调面板','副仪表台','杯架','车钥匙','仪表','后视镜','地板','圣卡','iPhone','玻璃雾气','灵车外壳.001','灯_屏幕仪表','灯_手机','灯_顶灯'],R)
keep_roots=set()
app('s14.blend',['育空','育空_弹孔','灯_育空','白汽']);O['育空_ROOT'].location=(-.2,11.24,.03)
for n in('灯_育空大灯-1','灯_育空大灯1'):
    if n in O:D.objects.remove(O[n])
sys.path.insert(0,'/home/user/vrcg/cluster/lib');import st139 as T
T.state(place=14,rear=0,toyota='撞后',snow=True,yukon=True)
if K=='car':
    for n in('杂货店','灯_杂货店'):kill(n)
    for o in list(O):
        if '帘_拉开' in o.name or o.name.startswith('橘猫'):D.objects.remove(o)
by={}
for i in list(D.images):
    b=i.name.rsplit('.',1)[0] if i.name[-3:].isdigit() else i.name
    if i.packed_file:
        k=(b,i.packed_file.size)
        if k in by:i.user_remap(by[k])
        else:by[k]=i
for o in list(O):
    if o.type=='MESH' and o.name.startswith(('自行车','脚垫','侧帘','杂货店','帘_','drops','DROPS','风挡_水珠','街面_南','街面_路口','街面_北','BODY.001_')) and len(o.data.vertices)>12000 and not o.data.get('减'):
        me=o.data;us=[x for x in O if x.data==me];md=o.modifiers.new('d','DECIMATE');md.ratio=.3;dg=bpy.context.evaluated_depsgraph_get();n=D.meshes.new_from_object(o.evaluated_get(dg));o.modifiers.remove(md);n['减']=1
        for x in us:x.data=n
import tempfile
for i in list(D.images):
    if i.packed_file and i.packed_file.size>900000 and i.users and (i.name.startswith('noise') or max(i.size)>=2048) and i.channels>=3:
        w,h=i.size
        if max(w,h)>=2048 and not i.name.startswith(('asphalt','factory','red_bricks')):i.scale(w//2,h//2)
        cs=i.colorspace_settings.name;p=tempfile.mktemp(suffix='.jpg');i.file_format='JPEG';i.save(filepath=p,quality=88);i.unpack(method='REMOVE') if i.packed_file else 0;i.filepath=p;i.source='FILE';i.reload();i.colorspace_settings.name=cs;i.pack()
SC.camera=None
for c in[o for o in O if o.type=='CAMERA']:D.objects.remove(c)
for _ in range(3):D.orphans_purge(do_recursive=True)
bpy.ops.file.pack_all()
print('缺图',[i.name for i in D.images if i.source=='FILE' and not i.packed_file])
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True);print('SAVED',OUT,os.path.getsize(OUT)/1e6,len(O))
