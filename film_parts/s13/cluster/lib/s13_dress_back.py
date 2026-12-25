"""render script"""
WHERE='basement'
def _fit(o,src):
    """render script"""
    import numpy as np
    def co(me):
        v=np.empty(len(me.vertices)*3,'f4');me.vertices.foreach_get('co',v);return v.reshape(-1,3)
    a=co(o.data);b=co(src);me=src.copy();s=(a.max(0)-a.min(0))/(b.max(0)-b.min(0))
    if s[0]<=0 or a.shape[0]<3:return
    me.vertices.foreach_set('co',((b-b.min(0))*s+a.min(0)).astype('f4').ravel());me.update();o.modifiers.clear();o.data=me
def _wall(o):
    """render script"""
    s=o.material_slots[0]
    if s.material.name.startswith('后墙_'):return
    m=s.material.copy();m.name='后墙_旧';s.material=m;t=m.node_tree;p=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED');i=p.inputs['Base Color'];n=t.nodes.new;L=t.links.new
    if not i.is_linked:return
    old=i.links[0].from_socket;g=n('ShaderNodeNewGeometry');x=n('ShaderNodeSeparateXYZ');L(g.outputs['Position'],x.inputs[0])
    def ma(op,a,b=0.,c=0.):
        q=n('ShaderNodeMath');q.operation=op
        for k,v in enumerate((a,b,c)):
            if hasattr(v,'links'):L(v,q.inputs[k])
            else:q.inputs[k].default_value=v
        return q.outputs[0]
    def noise(sc,vec,det=5):
        mp=n('ShaderNodeMapping');mp.inputs['Scale'].default_value=vec;L(g.outputs['Position'],mp.inputs[0]);q=n('ShaderNodeTexNoise');q.inputs['Scale'].default_value=sc;q.inputs['Detail'].default_value=det;q.inputs['Roughness'].default_value=.62;L(mp.outputs[0],q.inputs['Vector']);return q.outputs[0]
    def ss(v,a,b,c=0.,d=1.):
        q=n('ShaderNodeMapRange');q.interpolation_type='SMOOTHSTEP';L(v,q.inputs[0])
        for k,w in enumerate((a,b,c,d)):q.inputs[k+1].default_value=w
        return q.outputs[0]
    X,Z=x.outputs[0],x.outputs[2];big=noise(1.6,(1,1,1));fine=noise(9,(1,1,1));drip=noise(1,(17,17,.55),4)
    h=ma('ADD',Z,ma('MULTIPLY_ADD',big,-1.5,.75));damp=ss(ma('ADD',h,ma('MULTIPLY',fine,.25)),1.05,.35)
    edge=ma('MULTIPLY',ma('SUBTRACT',1.,ss(ma('ABSOLUTE',ma('SUBTRACT',ma('ADD',h,ma('MULTIPLY',fine,.25)),1.0)),.0,.05)),.5)
    run=ma('MULTIPLY',ss(drip,.56,.72),ss(ma('ADD',Z,ma('MULTIPLY',big,.8)),1.2,2.5))
    dx=ma('DIVIDE',ma('ADD',X,1.55),ma('MULTIPLY_ADD',Z,.22,.12));soot=ma('MULTIPLY',ma('EXPONENT',ma('MULTIPLY',ma('MULTIPLY',dx,dx),-1.)),ma('MULTIPLY',ss(Z,.35,.6),ss(Z,2.3,.7)))
    def mix(f,a,c):
        q=n('ShaderNodeMix');q.data_type='RGBA';q.blend_type='MULTIPLY';L(f,q.inputs[0]);L(a,q.inputs[6]);q.inputs[7].default_value=(*c,1);return q.outputs[2]
    c=mix(ma('MULTIPLY',damp,.85),old,(.34,.30,.24));c=mix(edge,c,(.50,.40,.26));c=mix(ma('MULTIPLY',run,.8),c,(.38,.27,.16));c=mix(ma('MULTIPLY',soot,.9),c,(.13,.11,.10));c=mix(ss(big,.42,.68,.0,.55),c,(.55,.50,.40));L(c,i)
def apply():
    import bpy,s12kit as K
    if '后景陈设' in bpy.data.collections:return
    B=K.bring('s13_a_back.blend',collection='后景陈设');O=bpy.data.objects
    st,bx=B['陈_换_凳'],B['陈_换_箱']
    for n in('凳子_客1','凳子_客2'):
        if n in O:_fit(O[n],st.data)
    for n in('纸箱.035','纸箱.036','纸箱.037','纸箱.038','纸箱.039','纸箱.040','纸箱.034'):
        if n in O:_fit(O[n],bx.data)
    for o in(st,bx,O.get('陈_挂着的围裙'),O.get('陈_钉子')):
        if o:O.remove(o)
    m=bpy.data.materials.get('陈_红灯珠')
    if m:m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=9
    if '陈_后墙小夜灯' in O:O['陈_后墙小夜灯'].data.energy=.6
    if '后墙' in O:_wall(O['后墙'])
    return B
