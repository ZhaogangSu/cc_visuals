"""render script"""
import bpy,math,os,random,json
from mathutils import Vector as V,Euler
D=bpy.data;HERE=os.path.join(os.path.dirname(os.path.abspath(__file__)),'breath');INFO=json.load(open(HERE+'/info.json'))
def _mat(s):
    n='哈气_水汽_%.2f'%s
    if n in D.materials:return D.materials[n]
    m=D.materials.new(n);m.use_nodes=True;t=m.node_tree;t.nodes.clear();o=t.nodes.new('ShaderNodeOutputMaterial');v=t.nodes.new('ShaderNodeVolumePrincipled');a=t.nodes.new('ShaderNodeAttribute');a.attribute_name='density';k=t.nodes.new('ShaderNodeMath');k.operation='MULTIPLY';k.inputs[1].default_value=26.*s
    v.inputs['Color'].default_value=(.97,.98,1,1);v.inputs['Anisotropy'].default_value=.62;v.inputs['Density Attribute'].default_value='';t.links.new(a.outputs['Fac'],k.inputs[0]);t.links.new(k.outputs[0],v.inputs['Density']);t.links.new(v.outputs[0],o.inputs['Volume']);return m
def puff(at,f0,kind='calm',yaw=0.,pitch=0.,s=1.,scale=1.,parent=None,drift=(0,0,0),seed=0):
    if kind=='calm':kind='calm1'
    i=INFO[kind];f0=int(f0);v=D.volumes.new('哈气');v.filepath=f'{HERE}/{kind}/{kind}_0001.vdb';v.is_sequence=True;v.frame_duration=i['n'];v.frame_start=f0;v.frame_offset=0;v.sequence_mode='CLIP'
    o=D.objects.new('哈气',v);bpy.context.scene.collection.objects.link(o);o.parent=parent;v.materials.append(_mat(s));o.visible_shadow=False
    r=random.Random(f'{seed}{f0}');q=r.uniform(.94,1.06)*scale;o.scale=(q*(-1 if r.random()<.5 else 1),q,q);o.rotation_euler=(math.radians(-pitch),0,math.radians(yaw));o.location=at
    for f,h in((f0-1,True),(f0,False),(f0+i['n'],True)):o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
    if any(drift):
        for f in(f0,f0+i['n']):o.location=V(at)+V(drift)*((f-f0)/30);o.keyframe_insert('location',frame=f)
        import text3d as T;T._interp(o,'LINEAR',path='location')
    return o
def breathe(at,f0,f1,period=84,holds=(),talks=(),seed=0,**k):
    r=random.Random(f'breathe{seed}');P=at if callable(at) else (lambda f:at);out=[];f=f0-r.randint(0,int(period*.6));busy=[(a-10,a+INFO['talk']['n']) for a in talks]+[tuple(h) for h in holds]
    while f<f1:
        b=[e for a,e in busy if a<=f<e]
        if b:f=max(b);continue
        out.append(puff(P(f),f,'calm',seed=seed,**k));f+=int(period*r.uniform(.88,1.12))
    return out+[puff(P(t),t,'talk',seed=seed,**k) for t in talks]
