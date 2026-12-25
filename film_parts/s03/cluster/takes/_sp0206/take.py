import os
F=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../02-06/take.py'); __file__=F
exec(compile(open(F).read(),F,'exec'))
def _v(s,d=None):
    f=s.frame_current; c=s.cycles; hz=bpy.data.objects['LOOK_HAZE']
    hz.hide_render=(f==370)
    c.denoising_input_passes='RGB' if f==371 else 'RGB_ALBEDO_NORMAL'
    c.denoising_prefilter='NONE' if f==372 else 'ACCURATE'
    for m in bpy.data.materials:
        for n in(m.node_tree.nodes if m.node_tree else []):
            if n.name=='LOOK': n.inputs['Amount'].default_value=0 if f==373 else 1
    print('变',f,hz.hide_render,c.denoising_input_passes,c.denoising_prefilter)
bpy.app.handlers.frame_change_post.append(_v)
