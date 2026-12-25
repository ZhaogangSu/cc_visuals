"""render script"""
import bpy,sys,math,numpy as np,random
from mathutils import Vector as V,Matrix,noise as MN
JPG,OUT=sys.argv[sys.argv.index('--')+1:][:2];D=bpy.data;T0=.763;S=bpy.context.scene
W=(Matrix.Translation((-.055,.045,T0))@Matrix.Rotation(math.radians(7),4,'Z')).inverted()
root=D.objects.new('newspaper',None);root.empty_display_size=.05;c=D.collections.new('newspaper');S.collection.children.link(c);c.objects.link(root)
im=D.images.load(JPG);im.name='newspaper_page';im.pack()
m=D.materials['DS_新闻纸']
for n in m.node_tree.nodes:
    if n.type=='TEX_IMAGE': n.image=im
r=random.Random(5);NX,NY=70,110;K=3

pts=[(r.random(),r.random(),r.gauss(0,1),r.gauss(0,1)) for _ in range(46)];Px=np.array([p[0] for p in pts]);Py=np.array([p[1] for p in pts]);Ga=np.array([p[2] for p in pts]);Gb=np.array([p[3] for p in pts])
def crumple(u,v):
    d=np.hypot((u[...,None]-Px)*.285,(v[...,None]-Py)*.342);h=(Ga*(u[...,None]-Px)*.285+Gb*(v[...,None]-Py)*.342)*.050+d*.055
    s=np.sort(h,-1);return s[...,0]
for k in range(4):
    o=D.objects['报纸%d'%k];o.modifiers.clear();P=np.array([v.co for v in o.data.vertices],'f8').reshape(NY,NX,3)
    if k==0:
        f=lambda A,ax:np.stack([np.apply_along_axis(lambda y:np.interp(np.linspace(0,1,(len(y)-1)*K+1),np.linspace(0,1,len(y)),y),ax,A[...,i]) for i in range(3)],-1);P=f(f(P,0),1)
    ny,nx=P.shape[:2];v,u=np.meshgrid(np.linspace(0,1,ny),np.linspace(0,1,nx),indexing='ij')
    if k==0:
        h=crumple(u,v);h-=h.min();h=np.clip(h,0,None);h*=.0011/np.percentile(h,95);P[...,2]+=h
        e=np.minimum(np.minimum(u,1-u)*.285,np.minimum(v,1-v)*.342);P[...,2]+=np.exp(-e/.004)*.0006*np.sin(u*31+v*47)
    q=np.c_[P.reshape(-1,3),np.ones(nx*ny)]@np.array(W@o.matrix_world).T
    v0=[0,.3,.1,.2][k];me=D.meshes.new('newspaper_%d'%k);i=np.arange((ny-1)*nx).reshape(ny-1,nx)[:,:-1].ravel();F=np.stack([i,i+nx,i+nx+1,i+1],1);me.from_pydata(q[:,:3].tolist(),[],F.tolist())
    ul=me.uv_layers.new(name='UVMap');a=F.ravel();ul.data.foreach_set('uv',np.stack([(a%nx)/(nx-1),1-(v0+(a//nx)/(ny-1)*.62)],1).astype('f').ravel());me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.materials.append(m)
    n=D.objects.new('newspaper_%d'%k,me);c.objects.link(n);n.parent=root;t=n.modifiers.new('厚','SOLIDIFY');t.thickness=.00012
    print('##',n.name,q[:,:3].min(0).round(4),q[:,:3].max(0).round(4))

for n in m.node_tree.nodes: print('##',n.type,n.name,[tuple(i.default_value) if hasattr(i.default_value,'__len__') else i.default_value for i in n.inputs if hasattr(i,'default_value')][:3])
L=m.node_tree;tc=[n for n in L.nodes if n.type=='TEX_COORD'][0];mp=L.nodes.new('ShaderNodeMapping');Wi=W.inverted();mp.inputs['Location'].default_value=Wi.to_translation();mp.inputs['Rotation'].default_value=Wi.to_euler()
for l in list(L.links):
    if l.from_node==tc and l.from_socket.name=='Object': L.links.new(mp.outputs[0],l.to_socket)
L.links.new(tc.outputs['Object'],mp.inputs[0])
c.asset_mark() if 0 else None
D.libraries.write(OUT,{c},fake_user=True,compress=True);print('## 存',OUT)
