"""render script"""
import bpy,sys,os,math,numpy as np
from mathutils import Matrix
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
from spec import P,ORDER
SH,TX,OUT=sys.argv[sys.argv.index('--')+1:][:3];Z=np.load(SH);D=bpy.data;bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene;C=D.collections.new('papers');S.collection.children.link(C)
def mat(n,img,data,back=False,trans=.16,gloss=.35):
    m=D.materials.new(n);m.use_nodes=True;t=m.node_tree;N=t.nodes;l=t.links.new;p=N['Principled BSDF'];I=p.inputs
    def tex(f,nc=False):
        x=N.new('ShaderNodeTexImage');f=TX+'/'+f;x.image=D.images.load(f,check_existing=True);x.extension='EXTEND';x.interpolation='Cubic'
        if nc:x.image.colorspace_settings.name='Non-Color'
        return x
    c=tex(img);d=tex(data,True);sp=N.new('ShaderNodeSeparateColor');l(d.outputs[0],sp.inputs[0]);l(c.outputs[0],I['Base Color']);l(sp.outputs[1],I['Roughness']);I['Specular IOR Level'].default_value=gloss
    co=N.new('ShaderNodeTexCoord');f=N.new('ShaderNodeTexNoise');f.inputs['Scale'].default_value=2600;f.inputs['Detail'].default_value=3;mp=N.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1,.45,1);l(co.outputs['Object'],mp.inputs[0]);l(mp.outputs[0],f.inputs['Vector'])
    b0=N.new('ShaderNodeBump');b0.inputs['Distance'].default_value=.00005;b0.inputs['Strength'].default_value=.35;l(f.outputs[0],b0.inputs['Height']);b=N.new('ShaderNodeBump');b.invert=back;b.inputs['Distance'].default_value=.00042;b.inputs['Strength'].default_value=.8;l(sp.outputs[0],b.inputs['Height']);l(b0.outputs[0],b.inputs['Normal']);l(b.outputs[0],I['Normal'])
    tr=N.new('ShaderNodeBsdfTranslucent');l(c.outputs[0],tr.inputs[0]);l(b.outputs[0],tr.inputs['Normal']);mx=N.new('ShaderNodeMixShader');ma=N.new('ShaderNodeMath');ma.operation='MULTIPLY_ADD';l(sp.outputs[2],ma.inputs[0]);ma.inputs[1].default_value=.22;ma.inputs[2].default_value=trans;l(ma.outputs[0],mx.inputs[0]);l(p.outputs[0],mx.inputs[1]);l(tr.outputs[0],mx.inputs[2]);l(mx.outputs[0],N['Material Output'].inputs[0]);return m
edge=D.materials.new('纸边');edge.use_nodes=True;edge.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.62,.59,.51,1);edge.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.9
steel=D.materials.new('订书钉');steel.use_nodes=True;i=steel.node_tree.nodes['Principled BSDF'].inputs;i['Base Color'].default_value=(.52,.51,.49,1);i['Metallic'].default_value=1;i['Roughness'].default_value=.34
def nrm(p):
    n=np.cross(np.gradient(p,axis=0),np.gradient(p,axis=1));n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-12;return n*np.sign(n[...,2].mean())
def solid(p,t):n=nrm(p);return np.concatenate([(p+n*t).reshape(-1,3),p.reshape(-1,3)])
def topo(ny,nx,o,m):
    i=np.arange(ny*nx).reshape(ny,nx)
    q=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4);n=ny*nx;r=np.concatenate([i[0,::-1],i[1:,0],i[-1,1:],i[-2:0:-1,-1]]);e=np.stack([r,np.roll(r,1),np.roll(r,1)+n,r+n],-1)
    return np.concatenate([q,q[:,::-1]+n,e])+o,np.concatenate([np.full(len(q),m),np.full(len(q),m+1),np.full(len(e),2)]),n
def staple(p,t):
    """render script"""
    c=np.array([13-P['homework']['w']/2,P['homework']['h']/2-9.5])/1000;a=.62;u=np.array([math.cos(a),math.sin(a)]);g=p.reshape(-1,3);hz=lambda q:g[np.argmin(((g[:,:2]-q)**2).sum(1)),2]
    A,B=c-u*.006,c+u*.006;r=.00025;za,zb=hz(A)+t+r,hz(B)+t+r;zc=max(hz(c)+t+r,(za+zb)/2);w=[(*A,za-.0009),(*(A+u*.0001),za-.0001),(*(A+u*.0004),za+.00005),(*c,zc+.00005),(*(B-u*.0004),zb+.00005),(*(B-u*.0001),zb-.0001),(*B,zb-.0009)];w=np.array(w);T=np.gradient(w,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True);s=np.array([-u[1],u[0],0]);V=[]
    for q,k in zip(w,T):
        o=np.cross(k,s)
        for j in range(10):f=j*math.pi/5;V.append(q+s*r*1.15*math.cos(f)+o*r*math.sin(f))
    F=[(i*10+j,i*10+(j+1)%10,i*10+10+(j+1)%10,i*10+10+j) for i in range(6) for j in range(10)];return np.array(V),np.array(F)
UVN='UVMap'
for n in ORDER:
    parts=['homework','paper2'] if n=='homework' else [n];t=P[n]['t']/1000;V={k:[] for k in('','_wind','_flat')};F=[];M=[];U=[];o=0
    for j,q in enumerate(parts):
        ny,nx=Z[q].shape[:2];f,m,k=topo(ny,nx,o,0 if j==0 else 3);m=np.where((m==2)|((j>0)&(m==5)),2,m)
        for x in V:V[x].append(solid(Z[q+x] if q+x in Z else Z[q],t))
        F.append(f);M.append(m);uv=Z[q+'_uv'].reshape(-1,2);U.append(np.concatenate([uv,uv])[f.reshape(-1)-o]);o+=2*k
    if n=='homework':
        for x in V:v,f=staple(Z[n+x],t);V[x].append(v)
        F.append(f+o);M.append(np.full(len(f),5));U.append(np.zeros((len(f)*4,2)))
    V={x:np.concatenate(v) for x,v in V.items()};F=np.concatenate(F);M=np.concatenate(M);U=np.concatenate(U);name='paper_'+n
    me=D.meshes.new(name);me.from_pydata(np.round(V[''],6).tolist(),[],F.tolist())
    for q in parts:me.materials.append(mat(q+'_正',q+'.jpg',q+'_d.jpg',gloss=.5 if q=='magazine' else .3,trans=.10 if q=='magazine' else .16));me.materials.append(mat(q+'_背',q+'_b.jpg',q+'_d.jpg',True));len(me.materials)==2 and me.materials.append(edge)
    if n=='homework':me.materials.append(steel)
    me.polygons.foreach_set('material_index',M.astype('i4'));ul=me.uv_layers.new(name=UVN);ul.data.foreach_set('uv',U.astype('f4').ravel())
    me.polygons.foreach_set('use_smooth',(M!=2));me.update()
    ob=D.objects.new(name,me);C.objects.link(ob);ob.location=P[n]['loc'];ob.rotation_euler=P[n]['rot']
    ob.shape_key_add(name='Basis',from_mix=False)
    for x,nm in(('_wind','风'),('_flat','平放')):kb=ob.shape_key_add(name=nm,from_mix=False);kb.data.foreach_set('co',np.round(V[x],6).astype('f4').ravel());kb.slider_min=-1 if x=='_wind' else 0;kb.slider_max=1;kb.value=0
    ob['尺寸mm']=f"{P[n]['w']}x{P[n]['h']}";print(name,len(me.vertices),len(me.polygons))
for i in D.images:i.pack()
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True,relative_remap=False);print('MB',os.path.getsize(OUT)/1e6)
