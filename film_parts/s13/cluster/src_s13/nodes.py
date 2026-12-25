"""render script"""
import bpy
TX='/root/w/shell/txs/'
IM={}
def img(n,data=True):
    if n not in IM:
        i=bpy.data.images.load(TX+n+'.webp');i.name='壳_'+n;i.colorspace_settings.name='Non-Color' if data else 'sRGB';i.pack();IM[n]=i
    return IM[n]
class Sh:
    def __init__(s,name):
        m=bpy.data.materials.new(name);m.use_nodes=True;m['done']=1;s.m=m;s.t=m.node_tree;s.N=s.t.nodes;s.L=s.t.links;s.P=s.N['Principled BSDF'];s.out=s.N['Material Output'];s.k=0
    def n(s,typ,**a):
        q=s.N.new(typ);s.k+=1;q.location=(-200*(s.k//8)-300,-180*(s.k%8))
        for k,v in a.items():setattr(q,k,v)
        return q
    def put(s,sock,v):
        if v is None:return
        if hasattr(v,'links') or isinstance(v,bpy.types.NodeSocket):s.L.new(v,sock)
        else:
            try:sock.default_value=v
            except Exception:sock.default_value=(*v,1) if len(v)==3 else v
    def M(s,op,a,b=None,c=None,clamp=False):
        q=s.n('ShaderNodeMath',operation=op,use_clamp=clamp)
        for i,v in enumerate((a,b,c)):s.put(q.inputs[i],v)
        return q.outputs[0]
    def add(s,*a):
        r=a[0]
        for x in a[1:]:r=s.M('ADD',r,x)
        return r
    def mul(s,*a):
        r=a[0]
        for x in a[1:]:r=s.M('MULTIPLY',r,x)
        return r
    def sub(s,a,b):return s.M('SUBTRACT',a,b)
    def mx(s,a,b):return s.M('MAXIMUM',a,b)
    def mn(s,a,b):return s.M('MINIMUM',a,b)
    def r(s,x,a,b,c=0.,d=1.,smooth=True):
        q=s.n('ShaderNodeMapRange');q.interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR';s.put(q.inputs[0],x)
        for i,v in enumerate((a,b,c,d)):s.put(q.inputs[i+1],v)
        return q.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        q=s.n('ShaderNodeMix',data_type='RGBA',blend_type=mode);s.put(q.inputs[0],f);s.put(q.inputs[6],a);s.put(q.inputs[7],b);return q.outputs[2]
    def mixf(s,f,a,b):
        q=s.n('ShaderNodeMix',data_type='FLOAT');s.put(q.inputs[0],f);s.put(q.inputs[2],a);s.put(q.inputs[3],b);return q.outputs[0]
    def scale(s,col,f):
        q=s.n('ShaderNodeVectorMath',operation='SCALE');s.put(q.inputs[0],col);s.put(q.inputs['Scale'],f);return q.outputs[0]
    def vadd(s,a,b):
        q=s.n('ShaderNodeVectorMath',operation='ADD');s.put(q.inputs[0],a);s.put(q.inputs[1],b);return q.outputs[0]
    def uv(s,name):return s.n('ShaderNodeUVMap',uv_map=name).outputs[0]
    def obj(s):return s.n('ShaderNodeTexCoord').outputs['Object']
    def pos(s):return s.n('ShaderNodeNewGeometry').outputs['Position']
    def map(s,v,sc=1.,loc=(0,0,0),rot=0.):
        q=s.n('ShaderNodeMapping');s.put(q.inputs[0],v);q.inputs['Scale'].default_value=(sc,sc,sc) if not hasattr(sc,'__len__') else sc;q.inputs['Location'].default_value=loc;q.inputs['Rotation'].default_value=(0,0,rot);return q.outputs[0]
    def tex(s,name,v,data=True,cubic=False,ext='REPEAT',box=0):
        q=s.n('ShaderNodeTexImage',image=img(name,data),extension=ext,interpolation='Cubic' if cubic else 'Linear')
        if box:q.projection='BOX';q.projection_blend=box
        s.put(q.inputs[0],v);return q.outputs[0]
    def rgb(s,c):
        q=s.n('ShaderNodeSeparateColor');s.put(q.inputs[0],c);return q.outputs[0],q.outputs[1],q.outputs[2]
    def xyz(s,c):
        q=s.n('ShaderNodeSeparateXYZ');s.put(q.inputs[0],c);return q.outputs[0],q.outputs[1],q.outputs[2]
    def comb(s,x=0,y=0,z=0):
        q=s.n('ShaderNodeCombineXYZ')
        for i,v in enumerate((x,y,z)):s.put(q.inputs[i],v)
        return q.outputs[0]
    def noise(s,v,sc,det=4,rough=.6,dist=0.,dim='3D',w=None):
        q=s.n('ShaderNodeTexNoise');q.noise_dimensions=dim
        if v is not None:s.put(q.inputs['Vector'],v)
        if w is not None:s.put(q.inputs['W'],w)
        q.inputs['Scale'].default_value=sc;q.inputs['Detail'].default_value=det;q.inputs['Roughness'].default_value=rough;q.inputs['Distortion'].default_value=dist;return q.outputs[0]
    def attr(s,name):
        q=s.n('ShaderNodeAttribute',attribute_name=name);return q.outputs['Color'],q.outputs['Alpha']
    def nmap(s,c,k=1.,uv='S'):
        q=s.n('ShaderNodeNormalMap',uv_map=uv);q.inputs[0].default_value=k;s.put(q.inputs[1],c);return q.outputs[0]
    def nadd(s,a,b,k=1.):
        q=s.n('ShaderNodeVectorMath',operation='MULTIPLY_ADD');s.put(q.inputs[0],s.vadd(b,(-.5,-.5,-1.)));q.inputs[1].default_value=(k,k,0);s.put(q.inputs[2],a);return q.outputs[0]
    def bump(s,h,dist,k=1.,n=None):
        q=s.n('ShaderNodeBump');q.inputs['Strength'].default_value=k;q.inputs['Distance'].default_value=dist;s.put(q.inputs['Height'],h);s.put(q.inputs['Normal'],n);return q.outputs[0]
    def edge(s,rad=.0025,samples=4):
        b=s.n('ShaderNodeBevel',samples=samples);b.inputs['Radius'].default_value=rad;g=s.n('ShaderNodeNewGeometry').outputs['Normal'];d=s.n('ShaderNodeVectorMath',operation='DOT_PRODUCT');s.put(d.inputs[0],b.outputs[0]);s.put(d.inputs[1],g);return s.r(d.outputs['Value'],.995,.86),b.outputs[0]
    def ao(s,d=.05,samples=4):
        q=s.n('ShaderNodeAmbientOcclusion',samples=samples);q.inputs['Distance'].default_value=d;return q.outputs['AO']
    def set(s,**k):
        for a,v in k.items():s.put(s.P.inputs[{'c':'Base Color','r':'Roughness','m':'Metallic','n':'Normal','spec':'Specular IOR Level'}.get(a,a)],v)
        return s.m
