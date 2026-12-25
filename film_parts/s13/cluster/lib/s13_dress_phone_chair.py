"""render script"""
import bpy,os,sys,math
from mathutils import Matrix
WHERE='basement'

CLOCK={'12-01':(1,39,0),'12-02':(1,39,30),'12-03':(1,40,0),'12-04':(1,40,16),'12-05':(1,40,38),'12-06':(1,40,52),
       '12-52':(1,14,0),'12-53':(1,14,28),'12-54':(1,14,52),'12-55':(1,15,13),'12-56':(1,15,45),'12-57':(1,16,10)}
def _take():
    """render script"""
    P=[a for a in sys.argv if a.endswith('take.py')];f=sys._getframe()
    while f:P.append(f.f_code.co_filename);f=f.f_back
    for p in P:
        if os.path.basename(p)=='take.py':return os.path.basename(os.path.dirname(os.path.abspath(p)))
    return ''
def _swap(o,new):
    old=o.data;o.modifiers.clear();o.data=new.data;bpy.data.objects.remove(new)
    if not old.users:bpy.data.meshes.remove(old)
def _weng(ui):
    from props import redmi as PH
    O=bpy.data.objects;ph,sc=O['翁老板的手机'],O['翁老板的手机_屏']
    e=PH.build(kind='weng',state='ring');e.parent=ph;e.matrix_parent_inverse=Matrix();e.matrix_basis=Matrix.Rotation(math.pi,4,'Z');bpy.context.view_layer.update()
    kid=lambda n:next(o for o in e.children_recursive if o.name.split('.')[0]==n);I=ph.matrix_world.inverted()
    b=kid('机身');me=b.data;me.transform(I@b.matrix_world);O.remove(b);old=ph.data;ph.modifiers.clear();ph.data=me
    s=kid('屏');A=I@s.matrix_world;z=s.data.vertices[0].co.z;cy=sum(v.co.y for v in s.data.vertices)/len(s.data.vertices)
    F=A@Matrix.Translation((0,cy,z-.0006))@Matrix.Rotation(math.pi,4,'Z');me=s.data;me.transform(F.inverted()@A);O.remove(s);sc.modifiers.clear();sc.data=me;sc.matrix_parent_inverse=Matrix();sc.matrix_basis=F
    sc.visible_shadow=False
    for n in bpy.data.materials[e['屏材质']].node_tree.nodes:
        if n.type=='TEX_IMAGE' and n.image and n.image.name.startswith('weng_来电'):n.image=ui
    e['手机']=1;PH._set(e,'off')
def _clock():
    if '塑料钟' not in bpy.data.objects or '挂钟_新' in bpy.data.objects:return
    from props import clock as CK
    e=CK.dress();CK.run(e,*CLOCK.get(_take(),(1,40,0)),frames=bpy.context.scene.frame_end)
def apply():
    import s12kit as K
    O=bpy.data.objects;_clock()
    if '翁老板的手机' not in O or any(c.get('手机') for c in O['翁老板的手机'].children):return
    B=K.bring('s13_a_props.blend',objects=('新_佟瑶的手机','新_佟瑶的手机_屏'),materials=('屏_翁老板_界面',))
    for n in('佟瑶的手机_屏','佟瑶的手机'):_swap(O[n],B['新_'+n])
    _weng(B['屏_翁老板_界面'].node_tree.nodes['界面'].image)
