"""render script"""
import bpy,math
from mathutils import Vector as V
S=bpy.context.scene;D=bpy.data
COLD=(.72,.86,1.0);PALE=(.86,.94,1.0);WARM=(1.0,.60,.30)

MOOD={'day':  (1.05,.120,4.0, 30,  3000, 2.0,  .5, 5.0, 3.5, .52),
      'mirror':(1.10,.120,4.0,30,  1800, 1.5,  .8, 4.0, 5.0, .55),
      'door': (1.10,.070,2.0, 10,   500,  .6,  .5, 1.2, 1.6, .50)}
def _light(name,kind,at,to,e,col,size=None,spread=None,cone=None,glossy=True):
    o=D.objects.get(name)
    if o is None:o=D.objects.new(name,D.lights.new(name,kind));S.collection.objects.link(o)
    d=o.data;d.energy=e;d.color=col;o.location=at;o.rotation_euler=(V(to)-V(at)).to_track_quat('-Z','Y').to_euler()
    if kind=='AREA':d.shape='RECTANGLE';d.size,d.size_y=size;d.spread=math.radians(spread)
    if kind=='SPOT':d.spot_size=math.radians(cone);d.spot_blend=.25;d.shadow_soft_size=size
    o.visible_camera=o.visible_transmission=False;
    o.visible_glossy=glossy;return o
def darken(mat,v,tint=(1,1,1)):
    """render script"""
    m=D.materials.get(mat)
    if not m:return
    t=m.node_tree
    for b in[n for n in t.nodes if n.type=='BSDF_PRINCIPLED']:
        s=b.inputs['Base Color'];key='压暗23_'+b.name;n=t.nodes.get(key)
        if n is None:
            n=t.nodes.new('ShaderNodeVectorMath');n.name=key;n.operation='MULTIPLY'
            if s.is_linked:t.links.new(s.links[0].from_socket,n.inputs[0])
            else:n.inputs[0].default_value=s.default_value[:3]
            t.links.new(n.outputs[0],s)
        n.inputs[1].default_value=[v*c for c in tint]
def _shade(mat,e,col=None):
    m=D.materials.get(mat)
    if m:
        for n in m.node_tree.nodes:
            if n.type=='BSDF_PRINCIPLED':
                n.inputs['Emission Strength'].default_value=e
                if col:n.inputs['Emission Color'].default_value=(*col,1)
def look(mood='day',k=1.0):
    ex,sky,sun,key,beam,rim,fill,lamp,shade,wall=MOOD[mood];vs=S.view_settings
    vs.view_transform='AgX';vs.look='AgX - Medium High Contrast';vs.exposure=ex+math.log2(max(k,1e-3));vs.gamma=1
    S.world.node_tree.nodes['日'].inputs['Strength'].default_value=sky;D.objects['太阳'].data.energy=sun
    L={}
    L['窗_主光']=_light('窗_主光','AREA',(4.62,3.30,1.85),(4.95,1.7,.45),key,COLD,(1.35,1.5),110)
    L['窗_束光']=_light('窗_束光','SPOT',(2.74,6.70,5.60),(5.0,2.2,.80),beam,PALE,.05,cone=24,glossy=False)
    L['窗_缸逆光']=_light('窗_缸逆光','AREA',(4.75,2.86,1.35),(5.1,2.3,.5),rim,COLD,(1.1,.10),120)
    L['屋_冷补']=_light('屋_冷补','AREA',(5.6,1.2,2.75),(5.4,1.3,0),fill,(.55,.70,1.0),(2.2,1.6),180,glossy=False)
    for n in('浴_壁灯0','浴_壁灯1'):
        o=D.objects[n];o.data.energy=lamp;o.data.color=WARM;L[n]=o
    D.objects['浴_顶灯'].data.energy=0;L['浴_顶灯']=D.objects['浴_顶灯'];L['太阳']=D.objects['太阳'];_shade('奶白灯罩',0);_shade('磨砂灯罩',shade,(1,.55,.25))
    for m in('白大理石_墙','大理石_地白'):darken(m,wall,(.95,.98,1.0))
    darken('木作白漆',wall+.12);darken('白瓷',.86)
    return L
