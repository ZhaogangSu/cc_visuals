"""render script"""
import bpy,os,math
H=os.path.dirname(os.path.abspath(__file__)); A=os.path.join(H,'../props/rosado/'); D=bpy.data; O=D.objects
def im(f,data=False):
    i=D.images.get(f)
    if i: D.images.remove(i)
    i=D.images.load(os.path.abspath(A+f)); i.name=f; i.pack()
    if data: i.colorspace_settings.name='Non-Color'
    return i

leaf=O['门扇']
if not leaf.get('收过'): leaf.scale.x*=.934; leaf.location.x+=.033; leaf['收过']=1

O['营业'].location.x=1.44; O['营业'].location.z=1.36

for n in('ROSADO贴膜','花贴膜'):
    if n in O: D.objects.remove(O[n])
m=D.materials.get('贴膜_玻璃上') or D.materials.new('贴膜_玻璃上'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); N,L=nt.nodes,nt.links
b=N.new('ShaderNodeBsdfPrincipled'); o=N.new('ShaderNodeOutputMaterial'); L.new(b.outputs[0],o.inputs[0]); t=N.new('ShaderNodeTexImage'); t.image=im('shop_vinyl.png'); t.extension='CLIP'; L.new(t.outputs[0],b.inputs['Base Color']); L.new(t.outputs[1],b.inputs['Alpha']); b.inputs['Roughness'].default_value=.38
u=N.new('ShaderNodeTexImage'); u.image=im('shop_vinyl_bubbles.png',True); bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.9; bp.inputs['Distance'].default_value=.0006; L.new(u.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal'])
W,Hh=.45,.20; nx,ny=135,60; P=[];U=[]
for j in range(ny+1):
    for i in range(nx+1):
        a,c=i/nx,j/ny; x=(a-.5)*W; z=(c-.5)*Hh; d=math.hypot((a-.0)*W,(c-.16)*Hh); k=max(0,1-d/.062); P.append((x+.006*k*k,-.0215*k**1.8-.0002,z+.010*k*k)); U.append((a,c))
F=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]
me=D.meshes.new('ROSADO贴膜'); me.from_pydata(P,[],F); uv=me.uv_layers.new(name='UVMap')
for l in me.loops: uv.data[l.index].uv=U[l.vertex_index]
for p in me.polygons: p.use_smooth=True
me.materials.append(m); ob=O.new('ROSADO贴膜',me); D.collections['美甲店门'].objects.link(ob); ob.parent=O['门铰链']; ob.location=(1.715-1.25,.0005,1.755)

m=D.materials.get('贴膜_花_玻璃上') or D.materials.new('贴膜_花_玻璃上'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); N,L=nt.nodes,nt.links
b=N.new('ShaderNodeBsdfPrincipled'); L.new(b.outputs[0],N.new('ShaderNodeOutputMaterial').inputs[0]); t=N.new('ShaderNodeTexImage'); t.image=im('shop_flower.png'); t.extension='CLIP'; L.new(t.outputs[0],b.inputs['Base Color']); L.new(t.outputs[1],b.inputs['Alpha']); b.inputs['Roughness'].default_value=.38; u=N.new('ShaderNodeTexImage'); u.image=D.images['shop_vinyl_bubbles.png']; bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.9; bp.inputs['Distance'].default_value=.0006; L.new(u.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],b.inputs['Normal'])
me=D.meshes.new('花贴膜'); q=.17; me.from_pydata([(-q,0,-q),(q,0,-q),(q,0,q),(-q,0,q)],[],[(0,1,2,3)]); uv=me.uv_layers.new(name='UVMap')
for i,c in enumerate(((0,0),(1,0),(1,1),(0,1))): uv.data[i].uv=c
me.materials.append(m); ob=O.new('花贴膜',me); D.collections['美甲店门'].objects.link(ob); ob.parent=O['门铰链']; ob.location=(1.75-1.25,.0003,1.20)

s=O['招牌面']; m=s.material_slots[0].material; m.name='招牌_rosado'; nt=m.node_tree; nt.nodes.clear(); N,L=nt.nodes,nt.links
b=N.new('ShaderNodeBsdfPrincipled'); o=N.new('ShaderNodeOutputMaterial'); L.new(b.outputs[0],o.inputs[0]); t=N.new('ShaderNodeTexImage'); t.image=im('shop_sign.jpg'); L.new(t.outputs[0],b.inputs['Base Color']); b.inputs['Roughness'].default_value=.32
u=N.new('ShaderNodeTexImage'); u.image=im('shop_sign_tubes.png',True); mu=N.new('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=.55; L.new(u.outputs[0],mu.inputs[0]); L.new(mu.outputs[0],b.inputs['Emission Strength']); L.new(t.outputs[0],b.inputs['Emission Color'])
i=D.images.get('awn_nail.png')
for i in [i for i in D.images if 'awn_nail' in i.name]: D.images.remove(i)
bad=[i.name for i in D.images if i.source=='FILE' and not i.packed_file]; print('PV unpacked',bad)
T=os.path.join(H,'nail_salon.blend'); bpy.context.preferences.filepaths.save_version=0; bpy.ops.wm.save_as_mainfile(filepath=T+'.tmp',compress=True,copy=True); assert os.path.getsize(T+'.tmp')<90e6; os.replace(T+'.tmp',T); print('PV saved',os.path.getsize(T))
