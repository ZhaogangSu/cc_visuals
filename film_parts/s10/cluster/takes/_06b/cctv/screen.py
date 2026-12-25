"""render script"""
import bpy, json, os
HERE = os.path.dirname(os.path.abspath(__file__))

def screen_material(start_frame, end_frame, strength=2.2, name='监控屏'):
    J = json.load(open(os.path.join(HERE, 'cctv.json'), encoding='utf-8')); C, R, n = J['cols'], J['rows'], J['cells']
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links
    uv = N.new('ShaderNodeUVMap'); mp = N.new('ShaderNodeMapping'); uv.location.x = -800; mp.location.x = -600

    ex, ey = .5/J['cell_w'], .5/J['cell_h']
    mp.inputs['Scale'].default_value = ((1-2*ex)/C, (1-2*ey)/R, 1)
    loc = mp.inputs['Location']
    span = max(1, end_frame-start_frame+1); last = None
    for i in range(n):
        f = start_frame+int(i*span/n)
        loc.default_value = ((i % C+ex)/C, (R-1-i//C+ey)/R, 0)
        loc.keyframe_insert('default_value', frame=f)
    for la in nt.animation_data.action.layers:
        for st in la.strips:
            for cb in st.channelbags:
                for fc in cb.fcurves:
                    fc.extrapolation = 'CONSTANT'
                    for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
    tx = N.new('ShaderNodeTexImage'); tx.location.x = -400; tx.image = bpy.data.images.load(os.path.join(HERE, 'cctv.png'), check_existing=True)
    tx.image.colorspace_settings.name = 'sRGB'; tx.interpolation = 'Linear'; tx.extension = 'EXTEND'
    em = N.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = strength; out = N.new('ShaderNodeOutputMaterial'); out.location.x = 200
    L.new(uv.outputs['UV'], mp.inputs['Vector']); L.new(mp.outputs['Vector'], tx.inputs['Vector']); L.new(tx.outputs['Color'], em.inputs['Color']); L.new(em.outputs[0], out.inputs['Surface'])
    return m
