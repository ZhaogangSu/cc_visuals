

import bpy,math
def window(图,强=1.2,底光=.16,转=0):
    bpy.context.scene.render.film_transparent=False
    w=bpy.data.worlds.new('窗外');bpy.context.scene.world=w;w.use_nodes=True;t=w.node_tree;t.nodes.clear();n=t.nodes.new;L=t.links.new
    out=n('ShaderNodeOutputWorld');mix=n('ShaderNodeMixShader');bg=n('ShaderNodeBackground');amb=n('ShaderNodeBackground');env=n('ShaderNodeTexEnvironment');mp=n('ShaderNodeMapping');tc=n('ShaderNodeTexCoord');lp=n('ShaderNodeLightPath')
    env.image=bpy.data.images.load(bpy.path.abspath(图) if 图.startswith('//') else __import__('os').path.abspath(图));mp.inputs['Rotation'].default_value[2]=math.pi/2-转
    bg.inputs[1].default_value=强;amb.inputs[0].default_value=(.10,.12,.17,1);amb.inputs[1].default_value=底光
    L(tc.outputs['Generated'],mp.inputs[0]);L(mp.outputs[0],env.inputs[0]);L(env.outputs[0],bg.inputs[0])
    L(lp.outputs['Is Diffuse Ray'],mix.inputs[0]);L(bg.outputs[0],mix.inputs[1]);L(amb.outputs[0],mix.inputs[2]);L(mix.outputs[0],out.inputs[0]);return w

def lamps(写):
    g={k:float(v) for k,v in(x.split(':') for x in 写.split(',') if x)}
    for c in bpy.data.collections:
        if not c.name.startswith('灯_'):continue
        for o in c.objects:
            if o and o.type=='LIGHT':
                e=o.get('e0',o.data.energy);o['e0']=e;m=g.get(c.name[2:],0);o.data.energy=e*m;o.hide_render=m==0
