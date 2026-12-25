"""render script"""
import bpy
import numpy as np
def build(y0=2.35,y1=5.63,z0=3.55,z1=6.95,step=.005,depth=.012,hole=(3.61,4.59,4.5,6.12),x=-8.6):
    im=bpy.data.images['red_brick_Displacement.jpg'];w,h=im.size;a=np.empty(w*h*im.channels,'f');im.pixels.foreach_get(a);a=a.reshape(h,w,im.channels)[...,0]
    Y=np.arange(y0,y1,step);Z=np.arange(z0,z1,step);u=(Y*.7142857)%1*w-.5;v=(Z*.7142857)%1*h-.5
    i=np.floor(u).astype(int);j=np.floor(v).astype(int);fu=(u-i)[:,None];fv=(v-j)[None,:];q=lambda i_,j_:a[(j_%h)[None,:],(i_%w)[:,None]]
    d=(q(i,j)*(1-fu)+q(i+1,j)*fu)*(1-fv)+(q(i,j+1)*(1-fu)+q(i+1,j+1)*fu)*fv;lo,hi=np.percentile(d,[4,92]);d=np.clip((d-lo)/(hi-lo),-.2,1.25)
    r=np.random.RandomState(5);n=lambda f:np.interp(Y,np.linspace(y0,y1,f),r.rand(f))[:,None]*.5+np.interp(Z,np.linspace(z0,z1,f),r.rand(f))[None,:]*.5
    e=np.minimum(np.minimum(Y-y0,y1-Y)[:,None],np.minimum(Z-z0,z1-Z)[None,:]);e=np.clip(e/.25,0,1)
    X=x+.0012+(d*depth+(n(9)-.5)*.006)*e-(1-e)*.004;ny,nz=len(Y),len(Z)
    V=np.stack(np.broadcast_arrays(X,Y[:,None],Z[None,:]),-1).reshape(-1,3).astype('f');I=np.arange(ny*nz).reshape(ny,nz);Q=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1)
    yc,zc=np.meshgrid(Y[:-1]+step/2,Z[:-1]+step/2,indexing='ij');Q=Q[~((yc>hole[0]-.002)&(yc<hole[1]+.002)&(zc>hole[2])&(zc<hole[3]))]
    me=bpy.data.meshes.new('brick_relief');me.vertices.add(len(V));me.vertices.foreach_set('co',V.ravel());me.loops.add(Q.size);me.loops.foreach_set('vertex_index',Q.ravel().astype('i'));me.polygons.add(len(Q));me.polygons.foreach_set('loop_start',np.arange(0,Q.size,4,dtype='i'));me.update(calc_edges=True);me.polygons.foreach_set('use_smooth',np.ones(len(Q),bool))
    me.materials.append(bpy.data.materials['砖_红']);o=bpy.data.objects.new('brick_relief',me);bpy.context.scene.collection.objects.link(o);return o

def age():
    """render script"""
    m=bpy.data.materials['砖_红'];nt=m.node_tree;n=nt.nodes;L=nt.links;b=n['Principled BSDF'];src=b.inputs['Base Color'].links[0].from_socket
    geo=n.new('ShaderNodeNewGeometry')
    def noise(sc,det=5,st=None):
        v=geo.outputs['Position']
        if st:mp=n.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=st;L.new(v,mp.inputs[0]);v=mp.outputs[0]
        x=n.new('ShaderNodeTexNoise');x.inputs['Scale'].default_value=sc;x.inputs['Detail'].default_value=det;L.new(v,x.inputs['Vector']);return x.outputs[0]
    def rng(x,a,b_,c,d):
        q=n.new('ShaderNodeMapRange');q.interpolation_type='SMOOTHSTEP';L.new(x,q.inputs[0])
        for i,v in enumerate((a,b_,c,d)):q.inputs[i+1].default_value=v
        return q.outputs[0]
    def mul(a,b_):
        q=n.new('ShaderNodeMath');q.operation='MULTIPLY';L.new(a,q.inputs[0])
        if isinstance(b_,(int,float)):q.inputs[1].default_value=b_
        else:L.new(b_,q.inputs[1])
        return q.outputs[0]
    v=mul(rng(noise(.8),.35,.68,.42,1.),mul(rng(noise(3.4,6,(1,1,.35)),.32,.66,.55,1.05),rng(noise(6.5,1,(1,1,2.9)),.33,.62,.62,1.08)))
    h=n.new('ShaderNodeHueSaturation');h.inputs['Hue'].default_value=.493;h.inputs['Saturation'].default_value=.72;L.new(v,h.inputs['Value']);L.new(src,h.inputs['Color'])
    s=n.new('ShaderNodeSeparateXYZ');L.new(geo.outputs['Normal'],s.inputs[0]);k=mul(rng(s.outputs[2],.30,.62,0,1),rng(noise(5,6),.42,.62,0,.9))
    x=n.new('ShaderNodeMix');x.data_type='RGBA';L.new(k,x.inputs[0]);L.new(h.outputs[0],x.inputs[6]);x.inputs[7].default_value=(.74,.76,.80,1);L.new(x.outputs[2],b.inputs['Base Color'])
