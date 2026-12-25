"""render script"""
from doors import *
X0, X1, Y0, Y1, RES = -18., 8., -100., 50., .05
J = V((-2.75, 1.9))
def ss(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def grid():
    nx, ny = int((X1 - X0) / RES), int((Y1 - Y0) / RES); return np.meshgrid(X0 + (np.arange(nx) + .5) * RES, Y0 + (np.arange(ny) + .5) * RES)
def seg(X, Y, a, b, w0, w1):
    """render script"""
    a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.hypot(*d); d /= L; u = (X - a[0]) * d[0] + (Y - a[1]) * d[1]; v = np.abs((X - a[0]) * d[1] - (Y - a[1]) * d[0]); w = w0 + (w1 - w0) * np.clip(u / L, 0, 1); return np.minimum(np.minimum(u, L - u), w / 2 - v), u, (X - a[0]) * d[1] - (Y - a[1]) * d[0]
def road(name, I, dirv, color, strength, angle, S_, opening, level, props, sway=0.):
    """render script"""
    d = V(dirv).normalized(); H = 14.; off = -d * (H / -d.z); ny, nx = I.shape; im = D.images.new(name, nx, ny, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Non-Color'; px = np.ones((ny, nx, 4), np.float32); px[..., 0] = I; px[..., 1] = S_; px[..., 2] = 0; px[0, :, 0] = px[-1, :, 0] = 0; px[:, 0, 0] = px[:, -1, 0] = 0; im.pixels.foreach_set(px.ravel())
    me = D.meshes.new(name); B = 200.; me.from_pydata([(x + off.x, y + off.y, H) for x, y in ((X0 - B, Y0 - B), (X1 + B, Y0 - B), (X1 + B, Y1 + B), (X0 - B, Y1 + B))], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(name='UV')
    for l, (x, y) in zip(uv.data, ((X0 - B, Y0 - B), (X1 + B, Y0 - B), (X1 + B, Y1 + B), (X0 - B, Y1 + B))): l.uv = ((x - X0) / (X1 - X0), (y - Y0) / (Y1 - Y0))
    m = D.materials.new('GOBO_water_' + name); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links; N.clear(); o = N.new('ShaderNodeOutputMaterial'); t = N.new('ShaderNodeTexImage'); t.image = im; t.extension = 'CLIP'; u = N.new('ShaderNodeUVMap'); L.new(u.outputs[0], t.inputs[0]); sp = N.new('ShaderNodeSeparateColor'); L.new(t.outputs[0], sp.inputs[0]); mr = N.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; L.new(sp.outputs[1], mr.inputs[0]); mr.inputs[3].default_value = 1; mr.inputs[4].default_value = 0
    for t_, v in opening:
        for i, q in ((1, v), (2, v + .02)): mr.inputs[i].default_value = q; mr.inputs[i].keyframe_insert('default_value', frame=fr(t_))
    lin(m.node_tree); mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L.new(sp.outputs[0], mu.inputs[0]); L.new(mr.outputs[0], mu.inputs[1]); tr = N.new('ShaderNodeBsdfTransparent'); L.new(mu.outputs[0], tr.inputs[0]); L.new(tr.outputs[0], o.inputs[0]); me.materials.append(m)
    g = D.objects.new(name, me); S.collection.objects.link(g); [setattr(g, k, False) for k in ('visible_camera', 'visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter')]
    if sway: bake(g, lambda t: dict(loc=(sway * (math.sin(t * 1.25) + .5 * math.sin(t * 2.3 + 1)), 0, 0)), step=3)
    l = D.lights.new(name, 'SUN'); l.color = color; l.angle = rad(angle); so = D.objects.new(name + '_SUN', l); S.collection.objects.link(so); so.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); anim(l, 'energy', [(t_, strength * k) for t_, k in level]); c = D.collections.new(name + '_BLK'); c.objects.link(g); [c.children.link(D.collections[n]) for n in props if n in D.collections]; so.light_linking.blocker_collection = c; return so, c
