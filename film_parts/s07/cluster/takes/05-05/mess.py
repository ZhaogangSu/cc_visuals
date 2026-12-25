"""render script"""
import bpy,os,math,random
import numpy as np
from mathutils import Vector as V,Matrix,Quaternion as Q
import text3d as T
HERE=os.path.dirname(os.path.abspath(__file__));D=bpy.data;NF=331
def link(o):bpy.context.scene.collection.objects.link(o);return o
def fcset(idb,path,vals,frames=None,interp=1):
    """render script"""
    a=np.asarray(vals,float);a=a[:,None] if a.ndim==1 else a;F=np.arange(1,len(a)+1) if frames is None else np.asarray(frames)
    x=a[0] if a.shape[1]>1 else a[0,0];idb_set(idb,path,x);idb.keyframe_insert(path,frame=int(F[0]))
    for fc in T._fc(idb):
        if fc.data_path!=path:continue
        k=fc.keyframe_points;k.add(len(F)-len(k));co=np.empty(len(F)*2);co[::2]=F;co[1::2]=a[:,fc.array_index if a.shape[1]>1 else 0];k.foreach_set('co',co);k.foreach_set('interpolation',np.full(len(F),interp));fc.update()
def idb_set(idb,path,x):
    if path[0]=='[':idb[path[2:-2]]=float(x)
    else:setattr(idb,path,bool(x) if path[:4]=='hide' else x)
def pose(o,P,Qw,still):
    """render script"""
    o.rotation_mode='QUATERNION'
    if still:o.location=P[-1];o.rotation_quaternion=Qw[-1];return
    q=Qw.copy();s=np.sign(np.einsum('ij,ij->i',q[1:],q[:-1]));s[s==0]=1;q[1:]*=np.cumprod(s)[:,None];fcset(o,'location',P);fcset(o,'rotation_quaternion',q)
def absolute(o,X,frames):
    """render script"""
    me=o.data
    if len(X)==1:me.vertices.foreach_set('co',X[0].astype(np.float32).ravel());me.update();return
    for i in range(len(X)):o.shape_key_add(name=str(i),from_mix=False)
    sk=me.shape_keys
    for i,k in enumerate(sk.key_blocks):k.data.foreach_set('co',X[i].astype(np.float32).ravel());k.interpolation='KEY_LINEAR'
    sk.use_relative=False;fcset(sk,'eval_time',[k.frame for k in sk.key_blocks],frames)
def baked(o,lv=1):
    """render script"""
    for m in o.modifiers:
        if m.type=='SUBSURF':m.levels=lv
    bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();me=D.meshes.new_from_object(o.evaluated_get(dg),depsgraph=dg);o.modifiers.clear();o.data=me;return o
def co(me):
    a=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',a);return a.reshape(-1,3)
def loc(o,W):M=np.array(o.matrix_world.inverted());return W@M[:3,:3].T+M[:3,3]
def wor(o,L):M=np.array(o.matrix_world);return L@M[:3,:3].T+M[:3,3]
SOFT={}
def near(A,B,k=4):
    """render script"""
    from mathutils.kdtree import KDTree
    t=KDTree(len(A))
    for i,p in enumerate(A):t.insert(p,i)
    t.balance();I=np.zeros((len(B),k),int);R=np.zeros((len(B),k))
    for j,p in enumerate(B):
        for m,(c,i,d) in enumerate(t.find_n(p,k)):I[j,m]=i;R[j,m]=d
    return I,R
def follow(o,srcs,still,reach=None,step=1):
    """render script"""
    if o.type=='CURVE':
        dg=bpy.context.evaluated_depsgraph_get();me=D.meshes.new_from_object(o.evaluated_get(dg));n=D.objects.new(o.name+'_网',me);o.users_collection[0].objects.link(n);n.matrix_world=o.matrix_world.copy();o.hide_render=o.hide_viewport=True;o=n
    else:o.data=o.data.copy()
    bpy.context.view_layer.update();X0=wor(o,co(o.data));F=np.arange(0,NF,step) if not still else np.array([NF-2]);dv=0;ws=0
    for s in srcs:
        x0,d=SOFT[s];I,Rr=near(x0,X0);w=1/(Rr+1e-3)**2;w/=w.sum(1,keepdims=True);g=np.exp(-(Rr[:,0]/reach)**2) if reach else np.ones(len(X0));g=g.astype(np.float32);
        dd=sum(d[F][:,I[:,m]]*w[None,:,m,None].astype(np.float32) for m in range(I.shape[1]));dv=dv+dd*(g*g)[None,:,None];ws=ws+g
    X=X0[None]+dv/np.maximum(ws,1)[None,:,None];X=np.stack([loc(o,x) for x in X]);absolute(o,X,F+1);return o
def soft(still=False):
    for n in('坐垫0','坐垫1','坐垫2','靠垫0','靠垫1','靠垫2','靠枕1','靠枕2','靠枕3'):
        z=np.load(os.path.join(HERE,f'o_{n}.npz'));u=float(z['u']);d=np.cumsum(z['d'].astype(np.int32),0).astype(np.float32)*u;x0=z['x0'];o=baked(D.objects[n]);bpy.context.view_layer.update();e=np.abs(wor(o,co(o.data))-x0).max()
        if e>.004:print('## 对不上',n,e)
        SOFT[n]=(x0,d)
        if n[:2]=='靠枕':
            seat={'靠枕1':'坐垫0','靠枕2':'坐垫2','靠枕3':'坐垫0'}[n];a,b=SOFT[seat];c=x0.mean(0);low=x0[x0[:,2]<x0[:,2].min()+.06].mean(0);w=np.exp(-((a[:,0]-low[0])**2+(a[:,1]-low[1])**2)/.13**2)*(a[:,2]>.44);w/=w.sum();h=np.einsum('fnk,n->fk',b,w);move=np.abs(d).reshape(NF,-1).max(1)>1e-3;f1=int(np.argmax(move)) if move.any() else NF
            y=v=0;r=np.zeros(NF)
            for f in range(NF):
                for _ in range(8):
                    g=h[f,2]+.0
                    a_=-9.81 if y>g+.001 else (g-y)*900-v*22;v+=a_/240;y+=v/240
                r[f]=y
            amp=np.ones(NF);amp[max(0,f1-3):]=np.interp(np.arange(NF-max(0,f1-3)),[0,3],[1,0]);r*=amp*.8;tl=r*1.6
            d=d.copy();L=x0-low;d[:,:,2]+=r[:,None]-tl[:,None]*L[None,:,1]*.8;d[:,:,1]+=tl[:,None]*L[None,:,2]*.8;SOFT[n]=(x0,d)
        F=np.arange(NF) if not still else np.array([NF-2]);M=np.array(o.matrix_world.inverted());X=(x0[None]+d[F])@M[:3,:3].T.astype(np.float32)+M[:3,3].astype(np.float32);absolute(o,X,F+1)
        m=o.modifiers.new('细','SUBSURF');m.levels=0;m.render_levels=1
    for i in range(3):
        follow(D.objects[f'坐垫{i}滚边'],[f'坐垫{i}'],still);follow(D.objects[f'靠垫{i}滚边'],[f'靠垫{i}'],still)
    b=D.objects['羊绒毯'];follow(b,['坐垫0','靠垫0'],still,reach=.07,step=1)
def on_seat(name,seat,still,x,y,rx,ry):
    """render script"""
    o=D.objects[name];a,b=SOFT[seat];top=a[:,2]>.47;cor=[]
    for sx,sy in((-1,-1),(1,-1),(-1,1),(1,1)):
        w=np.exp(-((a[:,0]-x-sx*rx*.7)**2+(a[:,1]-y-sy*ry*.7)**2)/.05**2)*top;cor.append(np.einsum('fn,n->f',b[:,:,2],w/w.sum()))
    c=np.array(cor);g=np.maximum(c.mean(0),np.sort(c,0)[2]);sx_=((c[1]+c[3])-(c[0]+c[2]))/(2.8*rx);sy_=((c[2]+c[3])-(c[0]+c[1]))/(2.8*ry);y_=g[0];v=0;Z=np.zeros(NF);A=np.zeros((NF,2));ax=ay=vx=vy=0
    for f in range(NF):
        for k in range(16):
            t=f+k/16;i=min(NF-2,int(t));u=t-i;G=g[i]*(1-u)+g[i+1]*u;gv=(g[i+1]-g[i])*30;v-=9.81/480;y_+=v/480;tx,ty=sx_[f],sy_[f];on=y_<=G
            if on:y_=G;v=max(v,gv*.85) if gv>0 else gv
            kk=1500 if on else 0;vx+=((tx-ax)*kk-vx*(45 if on else 1))/480;vy+=((ty-ay)*kk-vy*(45 if on else 1))/480;ax+=vx/480;ay+=vy/480
        Z[f]=y_;A[f]=ax,ay
    M=o.matrix_world.copy();p0,q0,_=M.decompose();P=np.array([(p0.x,p0.y,p0.z+z+.002) for z in Z]);W=np.array([tuple(Q((1,0,0),float(np.clip(b_,-.5,.5)))@Q((0,1,0),float(-np.clip(a_,-.5,.5)))@q0) for a_,b_ in A]);o.parent=None;pose(o,P,W,still)
def rel(z,n):
    i=list(z['names']).index(n);return z['P'][:,i,:3].astype(float),z['P'][:,i,3:].astype(float)
def carry(o,p,q,still,c0=None):
    """render script"""
    M=o.matrix_world.copy();l0,r0,s0=M.decompose();q0=Q(q[0]);o.parent=None;o.matrix_world=M;P=[];W=[]
    for a,b in zip(p,q):
        r=Q(b)@q0.inverted();P.append(r@(l0-V(p[0]))+V(a));W.append(r@r0)
    pose(o,np.array([tuple(x) for x in P]),np.array([tuple(x) for x in W]),still)
def rigid(still=False,flutes=None):
    z=np.load(os.path.join(HERE,'rigid.npz'));B=dict(cup=['pr_cup'],plate=['pr_plate.001','pr_crumb.001','pr_fallen'],salt=['pr_salt'],ketchup=['pr_ketchup'],fork=['pr_fork'],knife=['pr_knife'],iphone=['pr_iphone'])
    for w in('pr_w','pr_w.001','pr_w.002','pr_w.003'):B[w]=[w]
    for i in range(3):B[f'flute{i}']=[f'FLUTE_{i}']
    bpy.context.view_layer.update()
    for n,L in B.items():
        p,q=rel(z,n)
        for o in L:carry(D.objects[o],p,q,still)

    src=D.objects['pr_fries.001'];W=wor(src,co(src.data));V_=z['fryv'];I=z['fry'];sm=src.data;uv=sm.uv_layers.active;src.hide_render=src.hide_viewport=True;D.objects['pr_sprinkle'].hide_render=D.objects['pr_sprinkle'].hide_viewport=True;own=np.full(len(W),-1);own[V_]=I;pol=[[] for _ in range(I.max()+1)]
    for f in sm.polygons:
        k=own[f.vertices[0]]
        if k>=0:pol[k].append(f)
    FR=[]
    for i,fs in enumerate(pol):
        vs=V_[I==i];ix={int(a):b for b,a in enumerate(vs)};p,q=rel(z,f'fry{i}');c=p[0]*0+W[vs].mean(0);me=D.meshes.new(f'薯条{i}');me.from_pydata((W[vs]-c).tolist(),[],[[ix[a] for a in f.vertices] for f in fs])
        for m in sm.materials:me.materials.append(m)
        me.polygons.foreach_set('use_smooth',[f.use_smooth for f in fs]);me.polygons.foreach_set('material_index',[f.material_index for f in fs])
        if uv:
            u=me.uv_layers.new(name=uv.name);u.data.foreach_set('uv',[x for f in fs for l in f.loop_indices for x in uv.data[l].uv])
        o=link(D.objects.new(f'薯条{i}',me));o.location=c;bpy.context.view_layer.update();carry(o,p,q,still);b=o.modifiers.new('b','BEVEL');b.width=.0009;b.segments=2;FR.append(o)

    k=D.objects['CORK_cork'];X=wor(k,co(k.data));c=X.mean(0);u,s,vt=np.linalg.svd(X-c,full_matrices=False);vt[2]*=np.sign(np.linalg.det(vt));Y=(X-c)@np.array([vt[1],vt[2],vt[0]]).T;me=k.data.copy();me.vertices.foreach_set('co',Y.astype(np.float32).ravel());k.data=me;k.matrix_world=Matrix();p,q=rel(z,'cork');bpy.context.view_layer.update();pose(k,p,q,still);k.name='瓶塞'
    f0=int(round(4.98*30))+1
    if not still:
        Y2=Y.copy();w=np.clip((.004-Y[:,2])/.008,0,1);r=np.hypot(Y[:,0],Y[:,1]);Y2[:,:2]*=(1-w*(1-.0083/np.maximum(r,.0083).max()*1.0))[:,None];m2=me.copy();m2.vertices.foreach_set('co',Y2.astype(np.float32).ravel());j=link(D.objects.new('瓶塞_塞着',m2));j.location=p[0]
        for o,a in((k,(1,0)),(j,(0,1))):
            for path in('hide_render','hide_viewport'):
                fcset(o,path,[float(a[0]),float(a[1])],[1,f0+1],0)
    return dict(fries=FR,cork=k,z=z)
def plume(seed,L=.075):
    r=random.Random(seed);v=[];f=[];m=[]
    def ax(u):return V((0,(u-.5)*L,.10*L*(4*(u-.5)**2)-.10*L*.33+.0*u)),(.22*(u-.5))
    def strip(P,w,mi):
        b=len(v)
        for i,(p,n) in enumerate(P):
            k=w*(1-.75*i/(len(P)-1));v.extend([p-n*k,p+n*k])
        for i in range(len(P)-1):f.append((b+2*i,b+2*i+1,b+2*i+3,b+2*i+2));m.append(mi)
    strip([(ax(i/12)[0]+V((.0009*math.sin(i),0,0)),V((1,0,0))) for i in range(13)],.00055*L/.075,1)
    for s in(-1,1):
        gap=[r.uniform(.3,.9) for _ in range(3)]
        for j in range(74):
            u=.16+.83*j/73;p=ax(u)[0];down=u<.36;W=L*(.21*math.sin(math.pi*min(1,(u-.06)/.94)**.8)**.7+.012)*(r.uniform(.8,1.25) if down else r.uniform(.94,1.03));an=(.95 if down else .62)+r.gauss(0,.05 if not down else .28)+sum(.14*math.exp(-((u-g)/.02)**2) for g in gap);P=[]
            for i in range(5):
                q=i/4;d=W*q;x=s*d*math.sin(an+.25*q);y=d*math.cos(an+.25*q)*.8;z=.30*d*q*(.5 if not down else 0)+(r.gauss(0,.0011)*q if not down else r.gauss(0,.004)*q);P.append((p+V((x,y,z)),V((0,1,0))))
            strip(P,(.00058 if not down else .00022)*L/.075,0)
    me=D.meshes.new(f'羽毛_{seed}');me.from_pydata(v,[],f);me.polygons.foreach_set('material_index',m);me.polygons.foreach_set('use_smooth',[True]*len(f));return me
def feathers(still=False):
    z=np.load(os.path.join(HERE,'feather.npz'));mt=D.materials.new('羽毛_LOOK');mt.use_nodes=True;nt=mt.node_tree;nt.nodes.clear();d=nt.nodes.new('ShaderNodeBsdfDiffuse');d.inputs[0].default_value=(.86,.83,.77,1);t=nt.nodes.new('ShaderNodeBsdfTranslucent');t.inputs[0].default_value=(.88,.82,.72,1);x=nt.nodes.new('ShaderNodeMixShader');x.inputs[0].default_value=.45;nt.links.new(d.outputs[0],x.inputs[1]);nt.links.new(t.outputs[0],x.inputs[2]);nt.links.new(x.outputs[0],nt.nodes.new('ShaderNodeOutputMaterial').inputs[0])
    m2=D.materials.new('羽轴_LOOK');m2.use_nodes=True;b=m2.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(.80,.72,.55,1);b.inputs['Roughness'].default_value=.35;ms=[plume(i) for i in range(5)]
    for me in ms:me.materials.append(mt);me.materials.append(m2)
    P,Qx,S=z['P'].astype(float),z['Q'].astype(float),z['S'];f0=int(float(z['t0'])*30)+1;out=[]
    for i in range(P.shape[1]):
        o=link(D.objects.new(f'羽毛{i}',ms[i%5]));o.scale=[float(S[i])]*3;p=P[:,i]+np.array([0,0,.004]);pose(o,p,Qx[:,i][:,[3,0,1,2]],still);out.append(o)
        if not still:
            for path in('hide_render','hide_viewport'):fcset(o,path,[1.,0.],[1,f0+1],0)
    return out
def build(still=False):
    soft(still);on_seat('tablet_root','坐垫1',still,.33,-2.38,.15,.12);r=rigid(still);r['feathers']=feathers(still)
    for n in('dt_发圈',):
        if n in D.objects:on_seat(n,'坐垫2',still,-.665,-2.325,.035,.035)
    return r
