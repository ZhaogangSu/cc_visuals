import bpy,sys,os,numpy as np
D=bpy.data;sys.argv=sys.argv;exec(open('/root/w/ext/crates/src/v_all.py').read());bpy.context.view_layer.update();out={};names=[]
for i,o in enumerate([o for o in S.objects if o.type=='MESH' and o.data.name.startswith('菜筐_')]):
    m=o.data
    if m.name not in names:
        k=len(names);names.append(m.name);m.calc_loop_triangles();n=len(m.loop_triangles);a=np.empty(n*3,'i4');m.loop_triangles.foreach_get('vertices',a);b=np.empty(n*3,'i4');m.loop_triangles.foreach_get('loops',b);v=np.empty(len(m.vertices)*3,'f4');m.vertices.foreach_get('co',v);mi=np.empty(n,'i4');m.loop_triangles.foreach_get('material_index',mi);u=np.zeros(len(m.loops)*2,'f4')
        if m.uv_layers:m.uv_layers[0].data.foreach_get('uv',u)
        nn=np.empty(n*9,'f4');m.corner_normals;cn=np.empty(len(m.loops)*3,'f4');m.corner_normals.foreach_get('vector',cn)
        out.update({f'v{k}':v.reshape(-1,3),f'f{k}':a.reshape(-1,3),f'u{k}':u.reshape(-1,2)[b].reshape(-1,3,2),f'm{k}':mi,f'n{k}':cn.reshape(-1,3)[b].reshape(-1,3,3),f'mats{k}':np.array([x.name for x in m.materials])})
        for t in('sheet','age'):
            if t in m.attributes:q=np.empty(len(m.vertices),'f4');m.attributes[t].data.foreach_get('value',q);out[f'{t}{k}']=q
    out[f'o{i}']=np.array(o.matrix_world);out[f'i{i}']=names.index(m.name)
out['cams']=np.array([list(a)+list(t)+[mm] for a,t,mm,_ in C]);np.savez('/root/w/ext/crates/out/scene.npz',**out);print('好',len(names))
