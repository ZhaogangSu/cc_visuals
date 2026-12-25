"""render script"""
import bpy,os
class T:
    def __init__(s,name):
        s.m=bpy.data.materials.new(name)
        try:s.m.use_nodes=True
        except Exception:pass
        s.t=s.m.node_tree;s.t.nodes.clear()
    def n(s,typ,ins=None,out=0,name=None,**kw):
        q=s.t.nodes.new(typ)
        for k,v in kw.items():setattr(q,k,v)
        if name:q.name=q.label=name
        for k,v in (ins or {}).items():s.set(q.inputs[k],v)
        s.last=q;return q.outputs[out]
    def set(s,i,v):
        if isinstance(v,bpy.types.NodeSocket):s.t.links.new(v,i)
        else:
            if hasattr(i.default_value,'__len__') and not hasattr(v,'__len__'):v=(v,)*len(i.default_value)
            i.default_value=v
    def m_(s,op,a,b=None,c=None,cl=False):
        q=s.t.nodes.new('ShaderNodeMath');q.operation=op;q.use_clamp=cl
        for i,x in enumerate((a,b,c)):
            if x is not None:s.set(q.inputs[i],x)
        return q.outputs[0]
    def add(s,a,b,cl=False):return s.m_('ADD',a,b,cl=cl)
    def sub(s,a,b,cl=False):return s.m_('SUBTRACT',a,b,cl=cl)
    def mul(s,a,b,cl=False):return s.m_('MULTIPLY',a,b,cl=cl)
    def mx(s,a,b):return s.m_('MAXIMUM',a,b)
    def mn(s,a,b):return s.m_('MINIMUM',a,b)
    def r(s,v,a,b,c=0.,d=1.,smooth=True):
        if a>b:a,b,c,d=b,a,d,c
        q=s.t.nodes.new('ShaderNodeMapRange');q.interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR';s.set(q.inputs[0],v)
        for i,x in enumerate((a,b,c,d)):s.set(q.inputs[1+i],x)
        return q.outputs[0]
    def v(s,op,a,b=None,out=0,**k):
        q=s.t.nodes.new('ShaderNodeVectorMath');q.operation=op;s.set(q.inputs[0],a)
        if b is not None:s.set(q.inputs[1],b)
        if 'scale' in k:s.set(q.inputs['Scale'],k['scale'])
        return q.outputs['Value'] if op in('DISTANCE','LENGTH','DOT_PRODUCT') else q.outputs[0]
    def noise(s,p,sc,d=4.,ro=.55,dist=0.):return s.n('ShaderNodeTexNoise',{'Vector':p,'Scale':sc,'Detail':d,'Roughness':ro,'Distortion':dist})
    def mix(s,f,a,b):
        q=s.t.nodes.new('ShaderNodeMix');q.data_type='RGBA';s.set(q.inputs[0],f);s.set(q.inputs[6],a if not isinstance(a,tuple) else (*a[:3],1));s.set(q.inputs[7],b if not isinstance(b,tuple) else (*b[:3],1));return q.outputs[2]
    def obj(s):return s.n('ShaderNodeTexCoord',out='Object')if 0 else s.t.nodes.new('ShaderNodeTexCoord').outputs['Object']
    def attr(s,n,vec=False):q=s.t.nodes.new('ShaderNodeAttribute');q.attribute_name=n;return q.outputs['Vector' if vec else 'Fac']
    def sep(s,v):q=s.t.nodes.new('ShaderNodeSeparateXYZ');s.set(q.inputs[0],v);return q.outputs
    def tex(s,im,vec,sc=1.,box=True,ext='REPEAT'):
        if sc!=1.:vec=s.v('MULTIPLY',vec,(sc,sc,sc) if not hasattr(sc,'__len__') else sc)
        q=s.t.nodes.new('ShaderNodeTexImage');q.image=im;q.extension=ext
        if box:q.projection='BOX';q.projection_blend=.25
        s.set(q.inputs[0],vec);return q.outputs[0]
    def bump(s,h,st=.5,dist=.001,nor=None):
        d={'Height':h,'Strength':st,'Distance':dist}
        if nor is not None:d['Normal']=nor
        return s.n('ShaderNodeBump',d)
    def up(s,a=.15,b=.9):return s.r(s.sep(s.t.nodes.new('ShaderNodeNewGeometry').outputs['Normal'])[2],a,b)
    def bsdf(s,**k):
        q=s.t.nodes.new('ShaderNodeBsdfPrincipled')
        for a,v in k.items():s.set(q.inputs[a.replace('_',' ')],(*v[:3],1) if isinstance(v,tuple) and len(v)==3 and 'Color' in a else v)
        return q.outputs[0]
    def out(s,sh,disp=None):
        q=s.t.nodes.new('ShaderNodeOutputMaterial');s.t.links.new(sh,q.inputs[0]);return s.m
def image(path,name,color=False):
    im=bpy.data.images.load(path);im.name=name;im.colorspace_settings.name='sRGB' if color else 'Non-Color';im.pack();im.filepath='';return im
def obj(name,V,F,mats,par,col,loc=(0,0,0),smooth=True,mi=None,auto=None):
    import numpy as np
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(map(float,v)) for v in V],[],[tuple(map(int,f)) for f in F])
    for m in(mats if isinstance(mats,(list,tuple)) else [mats]):me.materials.append(m)
    if mi is not None:me.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
    me.polygons.foreach_set('use_smooth',[smooth]*len(me.polygons));me.update()
    if auto is not None:me.set_sharp_from_angle(angle=auto)
    o=bpy.data.objects.new(name,me);col.objects.link(o);o.parent=par;o.location=loc;return o
