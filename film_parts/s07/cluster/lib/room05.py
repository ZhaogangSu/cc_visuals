"""render script"""
import bpy,math,os
from mathutils import Vector as V,Matrix
import s05 as S
HERE=os.path.dirname(os.path.abspath(__file__));P=os.path.join(HERE,'..','sets','props');D=bpy.data
PHONE=None;FL=[];_led=[]
AT=[((.374,-1.469,.456),.98),((-.208,-1.385,.456),1.17),((.712,-1.401,.456),1.25)]
def _kill(*roots):
    for n in roots:
        r=D.objects.get(n)
        if r:
            for o in [*r.children_recursive,r]:D.objects.remove(o)
def _load(f,*cols):
    with D.libraries.load(os.path.join(P,f),link=False) as (a,b):b.collections=list(cols)
    out=[]
    for c in b.collections:bpy.context.scene.collection.children.link(c);out.append(c)
    return out
def _root(c,at,rz,name):
    """render script"""
    top=[o for o in c.objects if o.parent is None];r=D.objects.new(name,None);r.empty_display_size=.03;c.objects.link(r)
    for o in top:o.parent=r
    r.location=at;r.rotation_euler=(0,0,rz);return r
def part(col,n):return next((o for o in D.collections[col].all_objects if o.name.split('.')[0]==col+'_'+n),None)
def setup(near=(.35,-1.4,.5),e=3.2,lamps=.055,ev=2.25,props=True,sconce=.035,window=.3,detail=True,side=None):
    global PHONE,FL
    s=bpy.context.scene;S.mood(ev=ev,吊灯=.012,壁灯=sconce,画灯=.05,台灯=lamps,门厅=.03);S.dim('灯_窗引导',[(0,window)])
    s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
    if detail:
        import s05_detail as DT;DT.apply(near=near,phone=False,mini=False,bubbles=False,haze=False,drops=False)
    if props:
        _kill('pr_desk_phone','pr_ice_bucket','pr_champagne','pr_cork','pr_flute','pr_flute.002','pr_flute.004')
        c,=_load('phone_s16.blend','PHONE');PHONE=D.objects['PHONE'];PHONE.location=(-1.32,-2.62,.602);PHONE.rotation_euler=(0,0,2.79)
        l=part('PHONE','line')
        if l:D.objects.remove(l)
        s.cycles.transmission_bounces=max(16,s.cycles.transmission_bounces);s.cycles.max_bounces=max(16,s.cycles.max_bounces)
        bo,bu,ck,fl=_load('champagne_s16.blend','BOTTLE','BUCKET','CORKBITS','FLUTE')
        _root(bu,(-.125,-1.132,.459),.3,'BUCKET_root');_root(bo,(.042,-1.028,.457),.35,'BOTTLE_root')
        for o in list(ck.objects):
            if o.name.split('.')[0]!='CORK_cork':D.objects.remove(o)
        k=ck.objects[0];b=[k.matrix_world@V(q) for q in k.bound_box];cc=sum(b,V())/8;k.data=k.data.copy();k.data.transform(k.matrix_world);k.matrix_world=Matrix();k.data.transform(Matrix.Translation(-V((cc.x,cc.y,min(q.z for q in b)))));k.location=(.111,-1.346,.456);k.rotation_euler=(0,0,.7)
        FL=[]
        for i,(at,rz) in enumerate(AT):
            c=fl if i==0 else _load('champagne_s16.blend','FLUTE')[0];r=next(o for o in c.objects if o.type=='EMPTY');r.location=at;r.rotation_euler=(0,0,rz);r.name=f'FLUTE_{i}';FL.append((r,next(o for o in c.objects if o.name.startswith('WINE'))))
    bpy.context.view_layer.update()
def flute(i):return FL[i]
def pulse(i,prop,pairs):
    r=FL[i][0]
    for t,v in pairs:r[prop]=float(v);r.keyframe_insert(f'["{prop}"]',frame=S.f(t))
def _area(name,at,to,e,size,col,only_through=False,spread=2.6):
    d=D.lights.new(name,'AREA');d.energy=e;d.color=col;d.shape='RECTANGLE';d.size,d.size_y=size;d.spread=spread;o=D.objects.new(name,d);bpy.context.scene.collection.objects.link(o);o.location=at;o.rotation_euler=(V(to)-V(at)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False
    if only_through:o.visible_glossy=False
    return o
def key(at,to,e=4.2,col=(1.,.60,.26),size=(.16,.16)):return _area('主光05',at,to,e,size,col)
def glow(at,to,e=.3,size=(.17,.55),col=(1.,.70,.36)):return _area('酒光05',at,to,e,size,col,True)
def led(pairs):
    o=part('PHONE','msglamp');p=o.matrix_world@(sum((V(q) for q in o.bound_box),V())/8);m=o.data.materials[0];b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');b.inputs['Emission Color'].default_value=(1,.05,.02,1);k=b.inputs['Emission Strength']
    d=D.lights.new('红灯05','POINT');d.color=(1,.05,.02);d.shadow_soft_size=.004;g=D.objects.new('红灯05',d);g.location=p+V((0,0,.016));bpy.context.scene.collection.objects.link(g)
    for t,v in pairs:
        k.default_value=9*v;k.keyframe_insert('default_value',frame=S.f(t));d.energy=.05*v;d.keyframe_insert('energy',frame=S.f(t))
    return g
def done(cam,wear=.6,haze=.0035,focus=None,skip=()):
    import look
    look.wear(wear,skip=('phone_','CH_','LOOK',*skip))
    if haze:look.haze(haze,box=((-5,-3.6,0),(4.5,3.4,2.9)))
    S.subs(cam)
