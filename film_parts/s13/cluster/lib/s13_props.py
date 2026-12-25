"""render script"""
import bpy,math
from mathutils import Matrix,Vector
D=bpy.data
def _curves(i):
    a=i.animation_data and i.animation_data.action
    return [c for l in a.layers for s in l.strips for b in s.channelbags for c in b.fcurves] if a else []
def gun_crate(at=(.80,11.72,.60),rot=0,pistol=None,light=4.5):
    """render script"""
    import s12kit as K,dress13 as Q
    B=K.bring('s13_a_props.blend',collection='枪箱');r=B['枪箱_根'];r.location=at;r.rotation_euler=(0,0,math.radians(rot))
    g=pistol or Q.pistol((0,0),0,0);v=list(r['枪位']);g.parent=r;g.matrix_parent_inverse=Matrix();g.matrix_basis=Matrix([v[i*4:i*4+4] for i in range(4)])
    out=dict(gun=g,paper=B['盖着的报纸'],root=r,crate=B['旧水果木箱'],pile=B['一沓旧报纸'],mug=B['搪瓷缸'],cards=B['翻扣着的扑克'],matches=B['火柴盒'],light=None)
    if light:

        l=D.lights.new('枪边光','AREA');l.shape='RECTANGLE';l.size,l.size_y=.34,.07;l.energy=light;l.color=(.86,.96,1);l.spread=math.radians(64);o=D.objects.new('枪边光',l);bpy.context.scene.collection.objects.link(o)
        p,t=Vector((.14,.20,.80)),Vector((.03,-.01,.06));o.parent=r;o.location=p;o.rotation_euler=(t-p).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;out['light']=o
    return out
def _screen(who):
    """render script"""
    o=D.objects[who+'的手机_屏'];t=o.data.materials[0].node_tree;v=t.nodes.get('亮') or t.nodes.get('LEVEL')
    if not v:raise RuntimeError('先调 K.look()：它把手机换成新的，才有屏幕可亮')
    e=next((c for c in D.objects[who+'的手机'].children if c.get('手机')),None)
    if not e:return o,t,v.outputs[0],None,0
    from props import redmi as PH
    l=next(c for c in e.children_recursive if c.type=='LIGHT');w,h=e['屏'][0]*.001,e['屏'][1]*.001;c=[.0302+.0025,.0315+.003,.0367+.0043];m=max(c)
    l.data.color=[x/m for x in c];return o,t,v.outputs[0],l.data,math.pi*w*h*e['nits']/e['K']*m
def phone_on(frames_keys,who='翁老板',nits=1.,flip=False,hold=240,dim=.28,off=90):
    """render script"""
    o,t,s,l,W=_screen(who)
    if isinstance(frames_keys,(int,float)):
        f=int(frames_keys);k=[(f,1),(f+hold,1),(f+hold+10,dim),(f+hold+10+off,dim),(f+hold+16+off,0)]
    else:k=sorted((int(f),float(v)) for f,v in frames_keys)
    if not k:raise ValueError('phone_on 至少要一个关键帧')
    if k[0][1]>0 and k[0][0]>1:k=[(1,0),(k[0][0]-1,0),(k[0][0]+3,k[0][1])]+[q for q in k[1:] if q[0]>k[0][0]+3]
    for f,v in k:
        s.default_value=v*nits;s.keyframe_insert('default_value',frame=f)
        if l:l.energy=W*v*nits;l.keyframe_insert('energy',frame=f)
    for i in(t,l):
        for c in _curves(i) if i else ():
            for p in c.keyframe_points:p.interpolation='LINEAR'
    if flip:phone_flip(who)
    return o
def _parts(who):
    p=D.objects[who+'的手机'];return [p]+[c for c in p.children_recursive if c.type in('MESH','LIGHT')]
def phone_flip(who='翁老板'):
    """render script"""
    p=D.objects[who+'的手机'];R=Matrix.Rotation(math.pi,4,'Z');p.data.transform(R)
    for c in p.children:c.matrix_basis=c.matrix_parent_inverse.inverted()@R@c.matrix_parent_inverse@c.matrix_basis
def phone_vis(keys,who='翁老板'):
    """render script"""
    import s12kit as K
    for o in _parts(who):K.vis(o,keys)
def chair_sink(keys=None,up=None,down=None):
    """render script"""
    sk=D.objects['dining_chair_02'].data.shape_keys
    if not sk or '坐下' not in sk.key_blocks:raise RuntimeError('先调 K.look()：它才把椅子换成新的')
    k=list(keys or [])
    if down is not None:k+=[(down,0),(down+5,.75),(down+10,1.14),(down+17,.95),(down+26,1.02),(down+45,1)]
    if up is not None:k+=[(up,1),(up+4,.62),(up+9,.22),(up+14,.06),(up+19,.15),(up+40,.09),(up+100,.03),(up+170,0)]
    b=sk.key_blocks['坐下']
    if not k:raise ValueError('chair_sink 要给 keys、up 或 down')
    for f,v in sorted(k):b.value=v;b.keyframe_insert('value',frame=f)
    return b
