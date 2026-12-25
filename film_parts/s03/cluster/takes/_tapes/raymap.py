"""render script"""
import bpy,sys,os,math,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); a=sys.argv[sys.argv.index('--')+1:]; exec(compile(open(HERE+'/take.py').read(),HERE+'/take.py','exec'),{'__file__':HERE+'/take.py','__name__':'t'})
from mathutils import Vector
from mathutils.bvhtree import BVHTree
S=bpy.context.scene; bpy.context.view_layer.update(); OUT='/tmp/claude-0/s/411154111414/scratchpad/'; W=int(a[1]); H=W*9//16; import s02_tapes as TP
V=[];F=[];M=[];C=[];U=[];n=0
for o in S.objects:
    if o.type!='MESH': continue
    me=o.data; mt=np.array(o.matrix_world); v=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',v); v=v.reshape(-1,3)@mt[:3,:3].T+mt[:3,3]; V.append(v); at=me.color_attributes.get('tp_c'); c=np.ones((len(v),4))*.2
    if at: b=np.empty(len(v)*4,'float32'); at.data.foreach_get('color',b); c=b.reshape(-1,4)
    C.append(c); ul=me.uv_layers.active; uv=np.zeros((len(v),2))
    if ul: q=np.empty(len(me.loops)*2,'float32'); ul.data.foreach_get('uv',q); i=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',i); uv[i]=q.reshape(-1,2)
    U.append(uv); ms=[TP.MATS.index(m.name) if m.name in TP.MATS else -1 for m in me.materials]
    for p in me.polygons: t=[x+n for x in p.vertices]; k=ms[p.material_index]; [(F.append((t[0],t[j],t[j+1])),M.append(k)) for j in range(1,len(t)-1)]
    n+=len(v)
V=np.vstack(V);C=np.vstack(C);U=np.vstack(U); T=BVHTree.FromPolygons(V.tolist(),F); FA=np.array(F); print('tris',len(F))
for f in a[0].split():
    S.frame_set(int(f)); c=S.camera; mw=c.matrix_world; o0=mw.translation.copy(); R=mw.to_3x3(); L=c.data.lens; key=bpy.data.objects['key'].matrix_world.translation.copy(); B=np.zeros((H,W,13),'float32')
    for y in range(H):
        for x in range(W):
            d=(R@Vector(((x+.5)/W-.5,(.5-(y+.5)/H)*9/16,-L/36))).normalized(); o=o0.copy()
            for _ in range(5):
                p,nn,i,_d=T.ray_cast(o,d)
                if p is None or M[i]!=5: break
                o=p+d*.0001
            if p is None: continue
            t=FA[i]; A=V[t]; e0,e1=A[1]-A[0],A[2]-A[0]; w=np.array(p)-A[0]; a00,a01,a11,b0,b1=e0@e0,e0@e1,e1@e1,w@e0,w@e1; de=a00*a11-a01*a01 or 1e-12; s,r=(a11*b0-a01*b1)/de,(a00*b1-a01*b0)/de; uv=U[t[0]]*(1-s-r)+U[t[1]]*s+U[t[2]]*r; k=key-p; dl=k.length; k/=dl; h=T.ray_cast(p+nn*.0004*(1 if nn@k>0 else -1),k,dl)[0] if nn@k*(-(nn@d))>0 else p
            B[y,x]=(M[i]+2,*uv,*nn,*C[t[0]][:3],0 if h else abs(nn@k)/dl/dl,*p)
    np.savez_compressed(f'{OUT}rm_{f}.npz',B=B); print('frame',f)
sys.stdout.flush()
