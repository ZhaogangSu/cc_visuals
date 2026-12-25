"""render script"""
import bpy,math,random
import numpy as np
from mathutils import Vector,noise,kdtree
import st139 as S
def build(gob,gz,x0=-6.9,x1=-4.42,y0=1.7,y1=8.2,step=.0095):
    M=gob.matrix_world;me=gob.data;n=len(me.vertices);co=np.empty(n*3,'f');me.vertices.foreach_get('co',co);co=co.reshape(-1,3);col=np.empty(n*4,'f');me.color_attributes['地'].data.foreach_get('color',col);col=col.reshape(-1,4)
    k=np.where((co[:,0]>x0-.1)&(co[:,0]<x1+.1)&(co[:,1]>y0-.1)&(co[:,1]<y1+.1))[0];xs=np.unique(np.round(co[k,0],4));ys=np.unique(np.round(co[k,1],4))
    I=np.searchsorted(xs,np.round(co[k,0],4));J=np.searchsorted(ys,np.round(co[k,1],4));Z=np.zeros((len(xs),len(ys)));C=np.zeros((len(xs),len(ys),4));Z[I,J]=co[k,2];C[I,J]=col[k]
    X=np.arange(x0,x1,step);Y=np.arange(y0,y1,step);nx,ny=len(X),len(Y)
    def bil(A):
        u=np.clip(np.interp(X,xs,np.arange(len(xs))),0,len(xs)-1.001);v=np.clip(np.interp(Y,ys,np.arange(len(ys))),0,len(ys)-1.001);i=u.astype(int);j=v.astype(int);fu=(u-i)[:,None];fv=(v-j)[None,:]
        if A.ndim==3:fu=fu[...,None];fv=fv[...,None]
        return (A[i][:,j]*(1-fu)+A[i+1][:,j]*fu)*(1-fv)+(A[i][:,j+1]*(1-fu)+A[i+1][:,j+1]*fu)*fv
    z=bil(Z);c=bil(C);r=np.random.RandomState(8)
    def fn(f,seed):
        T=np.random.RandomState(seed).rand(512,512);u=X[:,None]*f+37;v=Y[None,:]*f+11;u,v=np.broadcast_arrays(u,v);i=np.floor(u).astype(int);j=np.floor(v).astype(int);a=u-i;b=v-j;a=a*a*(3-2*a);b=b*b*(3-2*b);q=lambda p,s:T[p%512,s%512];return (q(i,j)*(1-a)+q(i+1,j)*a)*(1-b)+(q(i,j+1)*(1-a)+q(i+1,j+1)*a)*b
    def cell(f,seed):
        R=np.random.RandomState(seed).rand(3,256,256);u=X[:,None]*f+90;v=Y[None,:]*f+40;u,v=np.broadcast_arrays(u,v);u=u+.5*fn(f*1.3,seed+1);v=v+.5*fn(f*1.3,seed+2);i=np.floor(u).astype(int);j=np.floor(v).astype(int);best=np.full(u.shape,9.);val=np.zeros(u.shape)
        for a in(-1,0,1):
            for b in(-1,0,1):
                p,s=(i+a)%256,(j+b)%256;d=np.hypot(i+a+R[0][p,s]-u,j+b+R[1][p,s]-v);m=d<best;val=np.where(m,R[2][p,s],val);best=np.where(m,d,best)
        return best,val
    bank=np.clip((z-.13)/.16,0,1);d=np.zeros_like(z)
    for f,am,s in((9,.012,1),(21,.007,2),(48,.0035,3),(110,.0016,4)):d+=am*(fn(f,s)-.5)*2
    for f,am,s in((7,.055,20),(15,.028,30),(34,.012,40)):
        e,v=cell(f,s);d+=bank*am*np.clip(1-e*1.25,0,1)**.5*(v>.45)*(.4+v*.6)
    d+=.0025*np.clip(cell(70,50)[0],0,1)-.001
    ed=np.minimum.reduce([X[:,None]-x0+0*z,x1-X[:,None]+0*z,Y[None,:]-y0+0*z,y1-Y[None,:]+0*z]);w=np.clip(ed/.12,0,1);z2=z+.006+d*w-(1-w)*.02
    c[...,2]=np.clip(c[...,2]+bank*.35*(fn(5,60)-.35)+.25*(fn(26,61)>.72),0,1)
    v=np.stack(np.broadcast_arrays(X[:,None],Y[None,:],z2),-1).reshape(-1,3);i=np.arange(nx*ny).reshape(nx,ny);q=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4)
    m2=bpy.data.meshes.new('kerb_snow');m2.vertices.add(len(v));m2.vertices.foreach_set('co',v.astype('f').ravel());m2.loops.add(q.size);m2.loops.foreach_set('vertex_index',q.ravel().astype('i'));m2.polygons.add(len(q));m2.polygons.foreach_set('loop_start',np.arange(0,q.size,4,dtype='i'));m2.update(calc_edges=True);m2.polygons.foreach_set('use_smooth',np.ones(len(q),bool))
    a=m2.color_attributes.new('地','FLOAT_COLOR','POINT');a.data.foreach_set('color',c.reshape(-1,4).astype('f').ravel());o=bpy.data.objects.new('kerb_snow',m2);bpy.context.scene.collection.objects.link(o);o.matrix_world=M;m2.materials.append(me.materials[0])

    rg=random.Random(3);cl=S.mat('snow_clod',(.62,.63,.65),.55,Subsurface_Weight=.25,Subsurface_Scale=.01);nt=cl.node_tree;n_=nt.nodes;tc=n_.new('ShaderNodeNewGeometry');nz=n_.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=30;nz.inputs['Detail'].default_value=8;mx=n_.new('ShaderNodeMix');mx.data_type='RGBA';mx.inputs[6].default_value=(.20,.18,.155,1);mx.inputs[7].default_value=(.72,.74,.77,1);nt.links.new(tc.outputs['Position'],nz.inputs['Vector']);mr=n_.new('ShaderNodeMapRange');mr.inputs[1].default_value=.36;mr.inputs[2].default_value=.56;nt.links.new(nz.outputs[0],mr.inputs[0]);nt.links.new(mr.outputs[0],mx.inputs[0]);nt.links.new(mx.outputs[2],n_['Principled BSDF'].inputs['Base Color']);bp=n_.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.8;bp.inputs['Distance'].default_value=.004;nt.links.new(nz.outputs[0],bp.inputs['Height']);nt.links.new(bp.outputs[0],n_['Principled BSDF'].inputs['Normal'])
    import bmesh
    ms=[]
    for s in range(7):
        bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=4,radius=1)
        P=[(Vector((rg.gauss(0,1),rg.gauss(0,1),rg.gauss(0,1))).normalized(),rg.uniform(.55,.95)) for _ in range(9)]
        for v_ in bm.verts:
            p=v_.co.copy()
            for nn,d_ in P:
                e=p.dot(nn)-d_
                if e>0:p-=nn*e*.92
            v_.co=p*(1+.10*noise.noise(p*2.2+Vector((s*7,0,0)))+.05*noise.noise(p*7)+.025*noise.noise(p*19))
        me_=bpy.data.meshes.new('clod');bm.to_mesh(me_);bm.free();me_.polygons.foreach_set('use_smooth',[True]*len(me_.polygons));me_.materials.append(cl);ms.append(me_)
    for i in range(230):
        x=-4.88+rg.gauss(0,.20)+(rg.uniform(-.9,0) if i%5==0 else 0);y=rg.uniform(1.8,8);r_=.008+.050*rg.random()**2.6
        if not(x0+.1<x<x1-.03):continue
        a=int((x-x0)/step);b=int((y-y0)/step);zz=(M@Vector((x,y,float(z2[min(a,nx-1),min(b,ny-1)])))).z
        k_=bpy.data.objects.new('clod',ms[i%7]);bpy.context.scene.collection.objects.link(k_);k_.location=(x,y,zz+r_*.25);k_.rotation_euler=[rg.uniform(0,6.3) for _ in range(3)];k_.scale=(r_,r_*rg.uniform(.7,1.1),r_*rg.uniform(.6,.95))
    return o
