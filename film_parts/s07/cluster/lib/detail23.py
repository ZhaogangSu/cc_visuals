"""render script"""
from s23 import *
from s23 import _mat,_attr
import numpy as np,time
from mathutils.bvhtree import BVHTree
from mathutils.geometry import convex_hull_2d
SILL_Z=.803;WALL_Y=2.9874;PANE_Y=3.15;TIMES={}
def clear23(*names):
    for o in D.objects:
        if any(o.name.startswith('d_'+n) for n in names):o.hide_render=o.hide_viewport=True
def _timed(fn):
    def g(*a,**k):
        t=time.time();r=fn(*a,**k);n=sum(len(o.data.polygons) for o in r if o.type=='MESH');TIMES[fn.__name__]=(round(time.time()-t,2),n);print('D23',fn.__name__,round(time.time()-t,2),'s',n,'faces',flush=True);return r
    g.__doc__=fn.__doc__;g.__name__=fn.__name__;return g

def _mesh(name,v,f,mat,smooth=True,attrs=None):
    v=np.asarray(v,np.float32).reshape(-1,3);f=np.asarray(f,np.int32);k=f.shape[1] if len(f) else 4;me=D.meshes.new(name);me.vertices.add(len(v));me.vertices.foreach_set('co',v.ravel());me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel());me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,f.size,k,dtype=np.int32))
    me.polygons.foreach_set('use_smooth',np.full(len(f),smooth));
    for n,x in(attrs or {}).items():a=me.attributes.new(n,'FLOAT','POINT');a.data.foreach_set('value',np.asarray(x,np.float32))
    me.update(calc_edges=True)
    if mat:me.materials.append(mat)
    return link(D.objects.new(name,me))
def _unit(a):return a/np.maximum(1e-9,np.linalg.norm(a,axis=-1,keepdims=True))
def _domes(P,N,R,H=.55,seed=0,rings=4,seg=14,stretch=0.,sag=0.,wob=.16,closed=False,sink=.03):
    """render script"""
    r=np.random.RandomState(seed);P=np.asarray(P,float).reshape(-1,3);n=len(P);N=_unit(np.asarray(N,float).reshape(-1,3));R=np.broadcast_to(np.asarray(R,float),(n,));H=np.broadcast_to(np.asarray(H,float),(n,))
    if not n:return np.zeros((0,3)),np.zeros((0,4),int)
    dn=np.array([0,0,-1.])-N*(-N[:,2:3]);flat=np.linalg.norm(dn,axis=1)<.12;ra=r.rand(n)*6.283;dn[flat]=np.stack([np.cos(ra),np.sin(ra),0*ra],1)[flat];dn=_unit(dn-N*(dn*N).sum(1,keepdims=True));sd=np.cross(N,dn)
    th=np.arange(seg)/seg*2*np.pi;out=1+sum(wob/k**.9*r.randn(n,1)*np.cos(k*th[None]+r.rand(n,1)*6.283) for k in(2,3,4))*.6;st=1+np.broadcast_to(np.asarray(stretch,float),(n,))
    rho=np.sin(np.linspace(0,np.pi/2,rings+1))[1:];V_=[P+N*(R*H)[:,None]];Rc=(1+H*H)/(2*H)
    for q in rho:
        h=np.sqrt(np.maximum(0,Rc**2-q*q))-(Rc-H);c,s=np.cos(th),np.sin(th);u=out*q*c[None];w=out*q*s[None];hh=h[:,None]*(1+sag*c[None]*q)-(sink if q>.999 else 0);uu=np.where(u<0,u*st[:,None],u)+sag*.12*(1-q)
        V_.append((P[:,None]+R[:,None,None]*(dn[:,None]*uu[...,None]+sd[:,None]*w[...,None]+N[:,None]*hh[...,None])).reshape(-1,3))
    v=[V_[0]]+V_[1:];k=1+rings*seg+(1 if closed else 0);A=np.zeros((n,k,3));A[:,0]=v[0]
    for i in range(rings):A[:,1+i*seg:1+(i+1)*seg]=v[i+1].reshape(n,seg,3)
    F=[(0,1+j,1+(j+1)%seg,1+(j+1)%seg) for j in range(0)];j=np.arange(seg);j2=(j+1)%seg;T=[]
    for i in range(rings-1):a=1+i*seg;T.append(np.stack([a+j,a+seg+j,a+seg+j2,a+j2],1))
    jj=np.arange(0,seg,2);T.append(np.stack([0*jj,1+jj,1+(jj+1)%seg,1+(jj+2)%seg],1))
    if closed:A[:,-1]=P-N*(R*sink)[:,None];a=1+(rings-1)*seg;T.append(np.stack([0*jj+k-1,a+(jj+2)%seg,a+(jj+1)%seg,a+jj],1))
    T=np.concatenate(T);return A.reshape(-1,3),(T[None]+(np.arange(n)*k)[:,None,None]).reshape(-1,4)
def _join(L):
    v=[];f=[];o=0
    for a,b in L:
        if len(a):v.append(a);f.append(np.asarray(b)+o);o+=len(a)
    return (np.concatenate(v),np.concatenate(f)) if v else (np.zeros((0,3)),np.zeros((0,4),int))
def _beads(name,P,N,R,mat=None,seed=0,big=.0011,**k):
    """render script"""
    P,N,R=np.asarray(P),np.asarray(N),np.asarray(R)
    if not len(P):return []
    b=R>big;v,f=_join([_domes(P[b],N[b],R[b],seed=seed,rings=5,seg=20,**k),_domes(P[~b],N[~b],R[~b],seed=seed+1,rings=2,seg=8,**k)]);return [_mesh(name,v,f,mat or _water())]
def _water():return D.materials.get('水珠') or D.materials.get('wetdrop') or mat_water('wetdrop')
def _bvh(n):
    o=O(n);bpy.context.view_layer.update();e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();M=np.array(o.matrix_world);c=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',c);c=c.reshape(-1,3)@M[:3,:3].T+M[:3,3];f=[tuple(p.vertices) for p in me.polygons];e.to_mesh_clear();return BVHTree.FromPolygons([tuple(x) for x in c],f)
def _surface(o,n,seed,world=True):
    """render script"""
    r=np.random.RandomState(seed);e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();me.calc_loop_triangles();c=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',c);c=c.reshape(-1,3)
    if world:M=np.array(o.matrix_world);c=c@M[:3,:3].T+M[:3,3]
    t=np.empty(len(me.loop_triangles)*3,np.int32);me.loop_triangles.foreach_get('vertices',t);t=t.reshape(-1,3);e.to_mesh_clear();a,b,d=c[t[:,0]],c[t[:,1]],c[t[:,2]];x=np.cross(b-a,d-a);A=np.linalg.norm(x,axis=1)/2;k=r.choice(len(t),n,p=A/A.sum());u,w=r.rand(n,1),r.rand(n,1);s=u+w>1;u=np.where(s,1-u,u);w=np.where(s,1-w,w);return a[k]+u*(b-a)[k]+w*(d-a)[k],_unit(x[k]),A.sum()
def _noise2(x,y,seed,oct=3):
    """render script"""
    r=np.random.RandomState(seed);T=r.rand(256,256)*2-1;out=0;a=1;t=0
    for _ in range(oct):
        i,j=np.floor(x).astype(int),np.floor(y).astype(int);u,w=x-i,y-j;u,w=u*u*(3-2*u),w*w*(3-2*w);g=lambda p,q:T[p%256,q%256];out=out+a*((g(i,j)*(1-u)+g(i+1,j)*u)*(1-w)+(g(i,j+1)*(1-u)+g(i+1,j+1)*u)*w);t+=a;a*=.5;x,y=x*2.03+17.3,y*2.03+5.1
    return out/t*1.6
def _sheet(name,x0,x1,y0,y1,res,z,field,k,mat,hmax):
    """render script"""
    nx,ny=int((x1-x0)/res),int((y1-y0)/res);X,Y=np.meshgrid(x0+np.arange(nx+1)*res,y0+np.arange(ny+1)*res,indexing='ij');F=field(X,Y);h=np.where(F>0,hmax*(1-np.exp(-F*k/hmax)),F*k);w=F>0;c=w[:-1,:-1]|w[1:,:-1]|w[1:,1:]|w[:-1,1:];i,j=np.nonzero(c);q=lambda a,b:a*(ny+1)+b;f=np.stack([q(i,j),q(i+1,j),q(i+1,j+1),q(i,j+1)],1);u,iv=np.unique(f,return_inverse=True)
    if not len(f):return []
    v=np.stack([X.ravel()[u],Y.ravel()[u],z+h.ravel()[u]],1);return [_mesh(name,v,iv.reshape(-1,4),mat)]

def _nodes(m):t=m.node_tree;return t,t.nodes.new,t.links.new
def _op(N,L,op,a,b=None,c=None,clamp=False):
    n=N('ShaderNodeMath');n.operation=op;n.use_clamp=clamp
    for i,x in enumerate((a,b,c)):
        if x is None:continue
        if isinstance(x,(int,float)):n.inputs[i].default_value=x
        else:L(x,n.inputs[i])
    return n.outputs[0]
def _ns(N,L,vec,scale,detail=3,dist=0,map=None,rough=.5):
    if map:mp=N('ShaderNodeMapping');mp.inputs['Scale'].default_value=map[0];mp.inputs['Rotation'].default_value=map[1];L(vec,mp.inputs[0]);vec=mp.outputs[0]
    n=N('ShaderNodeTexNoise');n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail;n.inputs['Distortion'].default_value=dist;n.inputs['Roughness'].default_value=rough;L(vec,n.inputs['Vector']);return n.outputs[0]
def _rng(N,L,x,a,b,c=0.,d=1.):
    n=N('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';L(x,n.inputs[0])
    for i,q in zip((1,2,3,4),(a,b,c,d)):n.inputs[i].default_value=q
    return n.outputs[0]
def _vor(N,L,vec,scale,rnd_=1.):n=N('ShaderNodeTexVoronoi');n.inputs['Scale'].default_value=scale;n.inputs['Randomness'].default_value=rnd_;L(vec,n.inputs['Vector']);return n
def _bsdf(m):return next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
def _add(m,sock,fac,to):
    """render script"""
    t,N,L=_nodes(m);s=_bsdf(m).inputs[sock];old=s.links[0].from_socket if s.is_linked else None;c=s.type=='RGBA';n=N('ShaderNodeMix');n.data_type='RGBA' if c else 'FLOAT';I=[i for i in n.inputs if i.enabled];o=[x for x in n.outputs if x.enabled][0]
    if old:L(old,I[1])
    else:I[1].default_value=s.default_value
    I[2].default_value=(*to,1) if c else to;L(fac,I[0]);L(o,s)
def _bump(m,h,strength,dist):
    t,N,L=_nodes(m);b=_bsdf(m).inputs['Normal'];u=N('ShaderNodeBump');u.inputs['Strength'].default_value=strength;u.inputs['Distance'].default_value=dist;L(h,u.inputs['Height'])
    if b.is_linked:L(b.links[0].from_socket,u.inputs['Normal'])
    L(u.outputs[0],b)
def _once(m,tag):
    if not m or not m.use_nodes or m.get(tag) or not _bsdf(m):return False
    m[tag]=1;return True
def _obj(N):return N('ShaderNodeTexCoord').outputs['Object']
def _pos(N):return N('ShaderNodeNewGeometry').outputs['Position']
def _frame(N,L,m):
    """render script"""
    v=N('ShaderNodeValue');v.outputs[0].default_value=0.;v.outputs[0].keyframe_insert('default_value',frame=0);v.outputs[0].default_value=2000.;v.outputs[0].keyframe_insert('default_value',frame=2000);interp(m.node_tree);return v.outputs[0]
def _run_mat():
    """render script"""
    if 'run23' in D.materials:return D.materials['run23']
    m,t,N,L=_mat('run23');g=N('ShaderNodeBsdfGlass');g.inputs['IOR'].default_value=1.33;g.inputs['Roughness'].default_value=0;tr=N('ShaderNodeBsdfTransparent');lp=N('ShaderNodeLightPath');a=N('ShaderNodeAttribute');a.attribute_name='born';o=N('ShaderNodeOutputMaterial');mx=N('ShaderNodeMixShader')
    no=_op(N,L,'GREATER_THAN',a.outputs['Fac'],_frame(N,L,m));q=_op(N,L,'MAXIMUM',_op(N,L,'MAXIMUM',lp.outputs['Is Shadow Ray'],lp.outputs['Is Diffuse Ray']),no);L(q,mx.inputs[0]);L(g.outputs[0],mx.inputs[1]);L(tr.outputs[0],mx.inputs[2]);L(mx.outputs[0],o.inputs[0]);return m

def _runs(name,paths,seed,width=.0011,head=.0024,speed=.016,closed=False):
    """render script"""
    r=np.random.RandomState(seed);VV=[];FF=[];BB=[];off=0;out=[];info=[];end=S.frame_end;HM=_water()
    for n,(p,nn,f0) in enumerate(paths):
        p=np.asarray(p,float);nn=_unit(np.asarray(nn,float));d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];Ln=d[-1];wd=width*r.uniform(.75,1.25);hr=head*r.uniform(.8,1.2)
        fr=np.arange(f0,end+3);ph=r.rand()*60;v=np.array([max(0,noise.noise((f/23.+ph,n*3.7+seed,0)))**1.3*3.2+.12+.9*max(0,noise.noise((f/6.+ph,n*1.7,4))) for f in fr])*speed*r.uniform(.7,1.4)/FPS;s=np.minimum(np.r_[0,np.cumsum(v)[:-1]],Ln)
        m=max(8,int(Ln/.0016));u=np.linspace(0,Ln,m+1);Q=np.stack([np.interp(u,d,p[:,k]) for k in range(3)],1);NN=_unit(np.stack([np.interp(u,d,nn[:,k]) for k in range(3)],1));born=np.interp(u,s,fr,right=1e6);born[u>=s[-1]]=1e6;born=np.where(u<=1e-9,f0,born);tn=_unit(np.gradient(Q,axis=0));sd=np.cross(NN,tn)
        nz=np.array([noise.noise((x*170,n*5.1+seed,1))+.5*noise.noise((x*420,n*2.3,2)) for x in u]);w=wd*np.clip(.62+1.1*nz,.0,1.5);w=np.where(w<wd*.12,0,w)
        a=np.linspace(0,np.pi,7);K=len(a);R_=Q[:,None]+sd[:,None]*(w[:,None]*np.cos(a)[None])[...,None]+NN[:,None]*((w[:,None]*.42*np.sin(a)[None]-.00004)[...,None]);g=np.arange(m)[:,None]*K+np.arange(K-1)[None];keep=((w[:-1]>0)|(w[1:]>0))[:,None].repeat(K-1,1);g=g[keep];VV.append(R_.reshape(-1,3));FF.append(np.stack([g,g+1,g+K+1,g+K],1)+off);BB.append(np.repeat(born,K));off+=(m+1)*K
        nb=int(Ln*170);ib=r.randint(1,m,nb);rb=wd*r.uniform(.55,1.7,nb);v_,f_=_domes(Q[ib]+sd[ib]*(r.randn(nb,1)*wd*.5),NN[ib],rb,H=.5,seed=seed+n,rings=3,seg=12,stretch=.35);VV.append(v_);FF.append(f_+off);BB.append(np.repeat(born[ib],len(v_)//max(1,nb)));off+=len(v_);info.append((Q,born))
        if closed:pass
        hv,hf=_domes([(0,0,0)],[NN[0]],[hr],H=.62,seed=seed+90+n,rings=8,seg=28,stretch=1.1,sag=.38,wob=.05,closed=closed);h=_mesh(name+'_head',hv,hf,HM);out.append(h)
        loc=np.stack([np.interp(s,d,p[:,k]) for k in range(3)],1);a_=h.rotation_mode
        for f,l in zip(fr,loc):
            if f>=0:h.location=l;h.keyframe_insert('location',frame=int(f))
        interp(h)
        if f0>1:born_=born;h.hide_render=True;h.keyframe_insert('hide_render',frame=int(f0)-1);h.hide_render=False;h.keyframe_insert('hide_render',frame=int(f0))
    if VV:out.insert(0,_mesh(name+'_trail',np.concatenate(VV),np.concatenate(FF),_run_mat(),attrs={'born':np.concatenate(BB)}))
    return out,info
def _wiggle(x,z0,z1,seed,amp=.004,n=60):
    z=np.linspace(z0,z1,n);return x+np.array([noise.noise((q*9,seed*1.37,0))*amp+noise.noise((q*38,seed*2.1,3))*amp*.22 for q in z]),z

def _hair(name,P,col,rad=.000045):
    n='d_hairmat'+name
    m=D.materials.get(n)
    if not m:m=mat_solid(n,col,rough=.3)
    c=D.curves.new('d_hair',"CURVE");c.dimensions='3D';c.bevel_depth=rad;c.bevel_resolution=1;c.resolution_u=3;s=c.splines.new('NURBS');s.points.add(len(P)-1);s.use_endpoint_u=True
    for q,p in zip(s.points,P):q.co=(*p,1)
    c.materials.append(m);o=link(D.objects.new('d_hair',c));o['a']=1.;return o
def _strand(x,y,length,seed,curl=1.):
    """render script"""
    P=[];a=noise.noise((seed*3.3,1,1))*6;n=26
    for i in range(n):P.append((x,y));a+=(noise.noise((i*.17,seed*1.9,0))*1.1+.10*curl)*(length/.25);x+=math.cos(a)*length/n;y+=math.sin(a)*length/n
    return P
HAIR=dict(dark=(.012,.008,.006),brown=(.055,.022,.009),blond=(.42,.24,.09))

TEX=os.path.join(LIB,'tex23')
def _img(n,data=True):
    i=D.images.get(n) or D.images.load(os.path.join(TEX,n));i.name=n
    if data:i.colorspace_settings.name='Non-Color'
    return i
def _scan(N,L,n,vec,size,lo=None,hi=None,rot=0):
    """render script"""
    mp=N('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1/size,)*3;mp.inputs['Rotation'].default_value=(rot*.3,rot*.2,rot);L(vec,mp.inputs[0]);t=N('ShaderNodeTexImage');t.image=_img(n);t.projection='BOX';t.projection_blend=.25;L(mp.outputs[0],t.inputs[0]);return _rng(N,L,t.outputs[0],lo,hi) if lo is not None else t.outputs[0]
def _slabs(name,sgn_axis,w=.0016,d=.0010):
    """render script"""
    o=O(name);me=o.data;u=me.uv_layers[0].data;Vv=[];Ff=[];Uu=[];Mm=[]
    for p in me.polygons:
        P=[me.vertices[i].co.copy() for i in p.vertices];U=[V(u[i].uv) for i in p.loop_indices];n=len(P);nn=V(sgn_axis);N_=p.normal;rings=[]
        def off(t):
            Q=[]
            for i in range(n):
                a,b,c=P[i-1],P[i],P[(i+1)%n];e1=(b-a).normalized();e2=(c-b).normalized();n1=N_.cross(e1);n2=N_.cross(e2);k=n1+n2;k=k/max(.35,1+n1.dot(n2));x=b+k*t
                Q.append(x)
            return Q
        per=min((P[i]-P[i-1]).length for i in range(n));s_=min(1,per/(w*5));cen=sum(P,V())/n;uc=sum(U,V((0,0)))/n
        for t,h in((0,-d),(w*.35,-d*.28),(w,0)):
            Q=off(t*s_);k0=len(Vv)
            for i,q in enumerate(Q):
                l=(P[i]-cen).length;f=(q-P[i]).length/max(1e-6,l);Vv.append(q+nn*h);Uu.append(U[i]+(uc-U[i])*f)
            rings.append(k0)
        for a,b in zip(rings,rings[1:]):
            for i in range(n):j=(i+1)%n;Ff.append((a+i,a+j,b+j,b+i));Mm.append(p.material_index)
        Ff.append(tuple(rings[-1]+i for i in range(n)));Mm.append(p.material_index)
    m2=D.meshes.new(name+'_slab');m2.from_pydata(Vv,[],Ff);l=m2.uv_layers.new(name=me.uv_layers[0].name)
    for lp in m2.loops:l.data[lp.index].uv=Uu[lp.vertex_index]
    for m in me.materials:m2.materials.append(m)
    m2.polygons.foreach_set('material_index',Mm);m2.update();o.data=m2
def _tilt(m,amt):
    """render script"""
    t,N,L=_nodes(m);g=N('ShaderNodeNewGeometry');w=N('ShaderNodeTexWhiteNoise');w.noise_dimensions='1D';L(g.outputs['Random Per Island'],w.inputs['W']);a=N('ShaderNodeVectorMath');a.operation='SUBTRACT';L(w.outputs['Color'],a.inputs[0]);a.inputs[1].default_value=(.5,.5,.5);b=N('ShaderNodeVectorMath');b.operation='MULTIPLY_ADD';L(a.outputs[0],b.inputs[0]);b.inputs[1].default_value=(amt,)*3;L(g.outputs['Normal'],b.inputs[2]);c=N('ShaderNodeVectorMath');c.operation='NORMALIZE';L(b.outputs[0],c.inputs[0]);s=_bsdf(m).inputs['Normal'];old=s.links[0].from_socket if s.is_linked else None
    if not old:L(c.outputs[0],s)
    return g.outputs['Random Per Island']
def _tone(m,fac,lo,hi):
    """render script"""
    t,N,L=_nodes(m);s=_bsdf(m).inputs['Base Color'];x=N('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';I=[i for i in x.inputs if i.enabled];I[0].default_value=1.
    if s.is_linked:L(s.links[0].from_socket,I[1])
    else:I[1].default_value=s.default_value
    c=N('ShaderNodeCombineColor')
    for i in range(3):L(_rng(N,L,fac,0,1,lo[i],hi[i]),c.inputs[i])
    L(c.outputs[0],I[2]);L([o for o in x.outputs if o.enabled][0],s)
@_timed
def real_surfaces(amount=1.,slabs=True):
    """render script"""
    A=amount
    if slabs and not S.get('d23slab'):
        S['d23slab']=1
        for n,a in(('石墙北',(0,-1,0)),('石墙东',(-1,0,0)),('石墙南',(0,1,0)),('石墙西',(1,0,0)),('浴地砖',(0,0,1))):_slabs(n,a)
        bpy.context.view_layer.update()
    for n,im,ga,sat,val,ro,ti in(('白大理石_墙','marble_white_4k.jpg',1.75,.42,2.25,.13,.010),('大理石_地白','marble_white_4k.jpg',1.75,.55,1.95,.16,.016),('大理石_地黑','marble_black_2k.jpg',1.,.55,1.1,.14,.016)):
        m=D.materials[n]
        if not _once(m,'d23r'):continue
        t,N,L=_nodes(m);im_=next(x for x in t.nodes if x.type=='TEX_IMAGE');im_.image=_img(im,False);h=next(x for x in t.nodes if x.type=='HUE_SAT');h.inputs['Saturation'].default_value=sat;h.inputs['Value'].default_value=val;g=N('ShaderNodeGamma');g.inputs[1].default_value=ga;L(im_.outputs[0],g.inputs[0]);L(g.outputs[0],h.inputs['Color']);p=_pos(N);fl='地' in n;_bsdf(m).inputs['Roughness'].default_value=ro
        st=_scan(N,L,'stains_2k.jpg',p,1.3 if fl else 1.9,.26,.44);st2=_scan(N,L,'stains_2k.jpg',p,.47,.30,.46,1.1);sc=_scan(N,L,'scuffs_2k.jpg',p,.55 if fl else .8,.12,.45,.4);isl=_tilt(m,ti*A)
        _tone(m,isl,(.86,.86,.86),(1.05,1.04,1.02));_tone(m,_op(N,L,'MULTIPLY',st,1.),(1,1,1),(1-.16*A,1-.19*A,1-.25*A) if '黑' not in n else (1.5,1.45,1.35))
        if not fl:sk=_scan(N,L,'streaks_2k.jpg',p,1.1,.08,.24);_tone(m,sk,(1,1,1),(1-.10*A,1-.12*A,1-.16*A));_add(m,'Roughness',_op(N,L,'MULTIPLY',sk,.35*A),.40)
        f=_op(N,L,'MULTIPLY',_op(N,L,'ADD',_op(N,L,'MULTIPLY',st,.40),_op(N,L,'MULTIPLY',st2,.35)),A,clamp=True);_add(m,'Roughness',f,.46 if fl else .38);_add(m,'Roughness',_op(N,L,'MULTIPLY',sc,.55*A),.55)
        _bump(m,_ns(N,L,p,3.2,2),.35*A,.006);_bump(m,_op(N,L,'ADD',_op(N,L,'MULTIPLY',st2,-.4),_op(N,L,'MULTIPLY',sc,-1.)),.30*A,.0003)
    m=D.materials['白瓷']
    if _once(m,'d23r'):
        t,N,L=_nodes(m);p=_pos(N);_bsdf(m).inputs['Base Color'].default_value=(.80,.785,.735,1);_bsdf(m).inputs['Roughness'].default_value=.085;st=_scan(N,L,'stains_2k.jpg',p,.9,.27,.45);s=_scan(N,L,'scratches_2k.jpg',p,.32,.03,.16,.7);s2=_scan(N,L,'scuffs_2k.jpg',p,.42,.13,.5);pr=_scan(N,L,'prints_2k.jpg',p,.40,.08,.28,.3)
        _tone(m,st,(1,1,1),(1-.07*A,1-.10*A,1-.17*A));_add(m,'Roughness',_op(N,L,'MULTIPLY',_op(N,L,'ADD',_op(N,L,'MULTIPLY',st,.45),_op(N,L,'MULTIPLY',pr,.35)),.8*A,clamp=True),.36);_add(m,'Roughness',_op(N,L,'MULTIPLY',_op(N,L,'MAXIMUM',s,s2),.7*A),.50);_bump(m,_ns(N,L,p,7,2),.30*A,.005);_bump(m,_op(N,L,'MULTIPLY',_op(N,L,'MAXIMUM',s,s2),-1.),.25*A,.00015)
    m=D.materials['镀镍']
    if _once(m,'d23r'):
        t,N,L=_nodes(m);p=_obj(N);st=_scan(N,L,'stains_2k.jpg',p,.23,.27,.44);sc=_scan(N,L,'scuffs_2k.jpg',p,.17,.12,.45,.5);pr=_scan(N,L,'prints_2k.jpg',p,.16,.06,.26,.2);_bsdf(m).inputs['Roughness'].default_value=.075;_tone(m,st,(1,1,1),(1-.22*A,1-.26*A,1-.34*A));_add(m,'Roughness',_op(N,L,'MULTIPLY',_op(N,L,'ADD',_op(N,L,'MULTIPLY',st,.5),_op(N,L,'MULTIPLY',pr,.6)),.8*A,clamp=True),.34);_add(m,'Roughness',_op(N,L,'MULTIPLY',sc,.7*A),.48);_bump(m,_op(N,L,'ADD',_op(N,L,'MULTIPLY',st,-.6),_op(N,L,'MULTIPLY',sc,-1.)),.22*A,.00012);_bump(m,_ns(N,L,p,45,2),.12*A,.0006)
    m=D.materials['木作白漆']
    if _once(m,'d23r'):
        t,N,L=_nodes(m);p=_pos(N);st=_scan(N,L,'stains_2k.jpg',p,.8,.27,.45);sc=_scan(N,L,'scuffs_2k.jpg',p,.5,.13,.5);_tone(m,st,(1,1,1),(1-.13*A,1-.16*A,1-.24*A));_add(m,'Roughness',_op(N,L,'MULTIPLY',sc,.6*A),.62);_bump(m,sc,.2*A,.0003)
    return []
def scan(name,at,rz=0,scale=1.,rot=None):
    """render script"""
    n='scan_'+name;me=D.meshes.get(n)
    if not me:
        with D.libraries.load(os.path.join(TEX,'props_scan.blend')) as (a,b):b.meshes=[n]
        me=b.meshes[0]
    o=link(D.objects.new('d_scan_'+name,me));o.location=at;o.rotation_euler=rot or (0,0,math.radians(rz));o.scale=(scale,)*3;return o
@_timed
def scanned_props(sill=True,counter=True,floor=True,stool=True):
    """render script"""
    out=[];z=SILL_Z
    def swap(i,liq,n,s,rz,dx=0,dy=0):
        q='.%03d'%i if i else '';o=O('小瓶'+q);p=o.location;out.append(scan(n,(p.x+dx,p.y+dy,p.z),rz,s));hide(['小瓶'+q,'小瓶盖'+q]+([liq] if liq else []))
    if sill:swap(0,'瓶液','amber_e',.62,20,.004,-.006);swap(3,'瓶液.001','clear_b',.68,50);swap(7,'瓶液.002','amber_b',.72,100);swap(2,None,'amber_d',.86,-30);swap(5,None,'amber_a',.70,10);swap(8,None,'clear_c',.80,0,-.002,.006)
    if counter:
        swap(9,None,'amber_c',1.15,15);swap(10,None,'clear_d',.95,0);swap(11,'瓶液.003','amber_a',.95,70);hide('泵嘴.002');c=.8602
        out.extend([scan('succulent',(6.63,.24,c),40,.72),scan('candle',(5.02,.24,c),0,.72),scan('saucer',(5.92,.30,c),0,1.),scan('teacup',(5.922,.302,c+.006),205,1.)])
    if floor:out.append(scan('champagne',(6.24,2.86,.0022),35))
    if stool:
        q=[n for n in D.objects.keys() if n.startswith('脚凳')];hide(q);out.append(scan('stool',(6.625,2.62,.001),4,.773))
    return out

SILL_OBJ=['面霜罐','香水瓶','洗发水四瓶','软管霜','软管盖','软管霜.001','软管盖.001','软管霜.002','软管盖.002','棉签盒','香槟杯','小黄鸭','花露水瓶']+['小瓶']+['小瓶.%03d'%i for i in range(1,9)]
def _hulls():
    H=[];dg=bpy.context.evaluated_depsgraph_get()
    for o in S.objects:
        if o.type not in('MESH','CURVE') or o.hide_render or o.name.startswith(('d_','浴窗','steam','蒸汽','石','浴','外','water')):continue
        M=o.matrix_world;B=[M@V(c) for c in o.bound_box];x=[b.x for b in B];y=[b.y for b in B];z=[b.z for b in B]
        if max(x)<3.92 or min(x)>5.32 or max(y)<2.9 or min(y)>3.13 or min(z)>.812 or max(z)<.8 or max(x)-min(x)>.5:continue
        e=o.evaluated_get(dg);me=e.to_mesh();c=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',c);c=c.reshape(-1,3);W=np.array(M);c=c@W[:3,:3].T+W[:3,3];e.to_mesh_clear();c=c[c[:,2]<.814]
        for g in([c[(c[:,0]>=a)&(c[:,0]<b)] for a,b in zip(_sh_cuts(o)[:-1],_sh_cuts(o)[1:])] if o.name=='洗发水四瓶' else [c]):
            if len(g)<3:continue
            p=[(float(a),float(b)) for a,b in np.unique(np.round(g[:,:2],4),axis=0)]
            if len(p)>2:
                i=convex_hull_2d([V(q) for q in p])
                if len(i)>2:H.append(np.array([p[k] for k in i]))
    return H
def _sh_groups():
    me=O('洗发水四瓶').data;n=len(me.vertices);c=np.empty(n*3,np.float32);me.vertices.foreach_get('co',c);c=c.reshape(-1,3);mi=np.empty(len(me.polygons),np.int32);me.polygons.foreach_get('material_index',mi);tot=np.empty(len(me.polygons),np.int32);me.polygons.foreach_get('loop_total',tot);li=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',li);lm=np.repeat(mi,tot);cx=[]
    for k,m in enumerate(me.materials):
        if m.name.startswith('Bottle'):q=c[np.unique(li[lm==k])];cx.append(((q.min(0)+q.max(0))/2)[:2])
    return c,np.array(cx)
def _sh_cuts(o):c,x=_sh_groups();x=np.sort(x[:,0])+o.location.x;return [0,*((x[1:]+x[:-1])/2),99]
def _sd(H,X,Y,far=.03):
    """render script"""
    D_=np.full(X.shape,far)
    for h in H:
        m=(X>h[:,0].min()-far)&(X<h[:,0].max()+far)&(Y>h[:,1].min()-far)&(Y<h[:,1].max()+far)
        if not m.any():continue
        x,y=X[m],Y[m];a=h;b=np.roll(h,-1,0);e=b-a;d=np.full(x.shape,9.);ins=np.ones(x.shape,bool);ar=np.sum(a[:,0]*b[:,1]-b[:,0]*a[:,1])
        for (ax,ay),(ex,ey) in zip(a,e):
            t=np.clip(((x-ax)*ex+(y-ay)*ey)/max(1e-12,ex*ex+ey*ey),0,1);d=np.minimum(d,np.hypot(x-ax-t*ex,y-ay-t*ey));ins&=((ex*(y-ay)-ey*(x-ax))*np.sign(ar))>0
        D_[m]=np.minimum(D_[m],np.where(ins,-d,d))
    return D_
def _finger(m,amt=1.):
    """render script"""
    if not _once(m,'d23f'):return
    t,N,L=_nodes(m);p=_obj(N);v=_vor(N,L,p,42);sc=N('ShaderNodeSeparateColor');L(v.outputs['Color'],sc.inputs[0]);d=_op(N,L,'ADD',v.outputs['Distance'],_op(N,L,'MULTIPLY',_ns(N,L,p,130,2),.22));rid=_op(N,L,'MULTIPLY_ADD',_op(N,L,'SINE',_op(N,L,'MULTIPLY',d,300./2.1)),.5,.5)
    on=_op(N,L,'MULTIPLY',_op(N,L,'LESS_THAN',sc.outputs[0],.34),_rng(N,L,v.outputs['Distance'],.20,.34,1,0));pr=_op(N,L,'MULTIPLY',on,_op(N,L,'MULTIPLY_ADD',rid,.7,.3));sm_=_rng(N,L,_ns(N,L,p,38,4,.6),.5,.72);f=_op(N,L,'MULTIPLY',_op(N,L,'MAXIMUM',pr,_op(N,L,'MULTIPLY',sm_,.45)),amt,clamp=True);_add(m,'Roughness',f,.5)
def _swab(p,a,tip,seed):
    """render script"""
    c,s=math.cos(a),math.sin(a);Q=[];n=28;k=12;Lh=.0365
    for i in range(n+1):
        u=-1+2*i/n;x=u*Lh;e=abs(x)-(Lh-.013);r=.00115
        if e>0:t=e/.013;r=.00115+.0017*math.sin(min(1,t*1.25)*math.pi/2)*(1 if t<.72 else math.sqrt(max(0,1-((t-.72)/.28)**2)))
        for j in range(k):b=j/k*6.2832;w=1+(.13*noise.noise((x*600,j*1.7,seed)) if e>0 else 0);Q.append((p[0]+c*x-s*r*w*math.cos(b),p[1]+s*x+c*r*w*math.cos(b),p[2]+.0026+r*w*math.sin(b)))
    F=[(i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j) for i in range(n) for j in range(k)];o=_mesh('d_sill_swab',Q,F,D.materials['棉'])
    if tip:
        if 'd_smudge' not in D.materials:m=D.materials['棉'].copy();m.name='d_smudge';_bsdf(m).inputs['Base Color'].default_value=(.05,.035,.03,1)
        o.data.materials.append(D.materials['d_smudge']);q=np.zeros(len(F),np.int32);q[-k*5:]=1;o.data.polygons.foreach_set('material_index',q)
    return o
def _band(p,R,mat,seed,gather=True):
    """render script"""
    Q=[];F=[];n=170 if gather else 90;k=14 if gather else 8;r0=.0062 if gather else .0014
    for i in range(n):
        a=i/n*6.2832;rr=R*(1+.10*noise.noise((math.cos(a)*1.3,math.sin(a)*1.3,seed)));z=0 if gather else .0012+.0016*max(0,noise.noise((a*2,seed,1)))
        for j in range(k):
            b=j/k*6.2832;w=1+((.34*math.sin(i*2.1+3*math.sin(b+i*.21))+.32*noise.noise((i*.55,math.cos(b)*1.2,math.sin(b)*1.2+seed))) if gather else 0);w*=(1+.35*max(0,math.cos(b))) if gather else 1;Q.append((p[0]+math.cos(a)*(rr+r0*w*math.cos(b)),p[1]+math.sin(a)*(rr+r0*w*math.cos(b)),p[2]+z+max(0.0002,r0*.8+r0*w*math.sin(b))))
    F=[(i*k+j,((i+1)%n)*k+j,((i+1)%n)*k+(j+1)%k,i*k+(j+1)%k) for i in range(n) for j in range(k)];return _mesh('d_sill_tie',Q,F,mat)
def _pin(p,a,seed):
    """render script"""
    c=D.curves.new('d_sill_pin','CURVE');c.dimensions='3D';c.bevel_depth=.00055;c.bevel_resolution=2;L_=.046;W=[(L_*.5-i*L_/14,.0012+.0011*math.sin(i*1.35)*(3<i<11)) for i in range(15)]+[(-L_/2-.0011,0)]+[(-L_/2+i*L_*.94/8,-.0012) for i in range(9)];s=c.splines.new('NURBS');s.points.add(len(W)-1);s.use_endpoint_u=True;s.order_u=3
    for q,(x,y) in zip(s.points,W):q.co=(x,y,.0007,1)
    m=D.materials.get('d_pin') or mat_solid('d_pin',(.02,.014,.01),rough=.28,metal=.6);c.materials.append(m);o=link(D.objects.new('d_sill_pin',c));o.location=p;o.rotation_euler[2]=a;o['a']=1.;return o
def _cap(p,R,h,mat,rz=0,upside=True):
    """render script"""
    n=72;P=[(0,.0012),(R*.84,.0012),(R*.86,h*.95),(R*.93,h),(R,h*.93),(R,h*.1),(R*.94,0),(0,0)];Q=[];F=[]
    for r_,z in P:
        for j in range(n):b=j/n*6.2832;w=1-(.03*(j%3==0) if r_>.97*R else 0);z_=z if upside else h-z;Q.append((p[0]+r_*w*math.cos(b),p[1]+r_*w*math.sin(b),p[2]+z_))
    F=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(P)-1) for j in range(n)];o=_mesh('d_sill_cap',Q,F,mat,smooth=False);q=o.modifiers.new('b','BEVEL');q.width=.0002;q.segments=2;q.limit_method='ANGLE';return o
@_timed
def dress_sill(seed=5,amount=1.,nudge=1.,items=True,film=True,beads=True,prints=True,avoid=(),keep=()):
    """render script"""
    r=np.random.RandomState(seed);out=[];bpy.context.view_layer.update()
    if nudge:
        for n,a in(('软管霜',13),('软管霜.001',-17),('软管霜.002',9),('香水_把手',-7),('小黄鸭',-9)):
            if n not in keep and n in D.objects:O(n).rotation_euler.rotate_axis('Z',math.radians(a*nudge))
        for i in range(9):
            q='.%03d'%i if i else '';dx,dy=r.uniform(-.0025,.0025)*nudge,r.uniform(-.004,.002)*nudge
            if '小瓶'+q in keep:continue
            for n in('小瓶','小瓶盖'):O(n+q).location+=V((dx,dy,0))
            for b,l in((0,'瓶液'),(3,'瓶液.001'),(7,'瓶液.002')):
                if b==i:O(l).location+=V((dx,dy,0))
            if i==1:O('泵嘴').location+=V((dx,dy,0))
        if '洗发水四瓶' not in keep:
            c,x=_sh_groups();g=np.argmin(np.abs(c[:,0:1]-x[None,:,0]),1);A=np.radians(np.array([5,-6,3.5,-4])[:len(x)]*nudge)[g];X=x[g];dy=np.array([-.004,.002,-.006,.001])[:len(x)][g]*nudge;d=c[:,:2]-X;c[:,0],c[:,1]=X[:,0]+d[:,0]*np.cos(A)-d[:,1]*np.sin(A),X[:,1]+d[:,0]*np.sin(A)+d[:,1]*np.cos(A)+dy;me=O('洗发水四瓶').data;me.vertices.foreach_set('co',c.ravel());me.update()
        bpy.context.view_layer.update()
    H=_hulls();x0,x1,y0,y1=3.945,5.295,2.906,3.118;hit=lambda x,y:any((x-a)**2+(y-b)**2<q*q for a,b,q in avoid)
    if items:
        E=D.materials.get('发圈');pink=D.materials.get('d_tie') or mat_solid('d_tie',(.36,.09,.12),rough=.75);pink.use_nodes and _bump(pink,_ns(*_nodes(pink)[1:],_obj(_nodes(pink)[1]),900,3),.4,.0004)
        def place(rad,xa,xb,ya=2.915,yb=3.10):
            for _ in range(500):
                x,y=r.uniform(xa,xb),r.uniform(ya+rad*.5,yb);d=_sd(H,np.array([x]),np.array([y]),.06)[0]
                if d>rad and not hit(x,y):
                    t=np.arange(12)/12*6.283;H.append(np.stack([x+rad*.95*np.cos(t),y+rad*.95*np.sin(t)],1));return x,y
        def lay(ln,wd,xa,xb,ya=2.915,yb=3.10):
            for _ in range(900):
                x,y,a=r.uniform(xa,xb),r.uniform(ya,yb),r.uniform(0,3.14);t=np.linspace(-ln/2,ln/2,9);X,Y=x+t*np.cos(a),y+t*np.sin(a)
                if Y.min()>2.908 and (_sd(H,X,Y,.03)>wd).all() and not hit(x,y):
                    s,c=np.sin(a),np.cos(a);H.append(np.array([(x+u*ln/2*c-w*wd*s,y+u*ln/2*s+w*wd*c) for u,w in((-1,-1),(1,-1),(1,1),(-1,1))]));return x,y,a
        q=place(.030,4.18,5.25)
        if q:o=_band((*q,SILL_Z),.0205,pink,seed);o['a']=1.;out.append(o)
        q=place(.021,4.3,5.25)
        if q:out.append(_band((*q,SILL_Z),.0165,E,seed+3,False))
        for i,(a,b) in enumerate(((4.2,4.75),(4.3,4.9),(4.75,5.28))):
            q=lay(.074,.004,a,b)
            if q:out.append(_swab((q[0],q[1],SILL_Z),q[2],i==1,seed+i))
        for a,b in((3.99,4.6),(4.5,5.1),(4.8,5.28)):
            q=lay(.049,.003,a,b)
            if q:out.append(_pin((q[0],q[1],SILL_Z),q[2],seed))
        q=place(.014,4.15,4.8)
        if q:out.append(_cap((*q,SILL_Z),.0095,.0125,D.materials['盖#c9a45c'],0))
        for i,(x,y,l,c) in enumerate(((4.52,2.925,.24,'blond'),(4.93,2.918,.19,'dark'),(4.21,2.93,.15,'brown'))):
            P=[(a,min(3.11,max(2.902,b)),SILL_Z+.0003+.0012*abs(noise.noise((k*.4,i,0)))) for k,(a,b) in enumerate(_strand(x,y,l,seed+i*2.7))];out.append(_hair(c,P,HAIR[c]))
    lob=lambda X,Y:_noise2(X*34,Y*34,seed+1)+.35*_noise2(X*120,Y*120,seed+2,2)
    def field(X,Y):
        d=_sd(H,X,Y);n=lob(X,Y);wet=_noise2(X*7,Y*7,seed+4,2);f=.75*n+.75*wet-1.02+.16*amount;f=np.maximum(f,.55*np.exp(-((d-.0004)/.0016)**2)*(1+n)-.30+.35*wet)
        for a,b,R in RG:e=np.abs(np.hypot(X-a,Y-b)-R);an=np.arctan2(Y-b,X-a);f=np.maximum(f,.5*np.exp(-(e/.0011)**2)-.21+.30*_noise2(an*1.7+9*a,an*0+b*40,seed+7,2))
        f=np.where(d<-.002,-1,f);e=np.minimum.reduce([X-x0,x1-X,Y-y0,y1-Y]);f=np.minimum(f,(e-.002)*200)
        for a,b,q in avoid:f=np.minimum(f,(np.hypot(X-a,Y-b)-q)*200)
        return f
    RG=[(4.245,2.942,.0215),(4.345,2.95,.017),(4.56,3.045,.024),(4.735,2.945,.019),(4.955,2.93,.0225),(5.115,3.075,.020),(4.02,2.925,.018)]
    if film:out+=_sheet('d_sill_film',x0,x1,y0,y1,.0014,SILL_Z,field,.0016,_water(),.00055)
    if beads:
        n=int(5200*amount);x,y=r.uniform(x0+.004,x1-.004,n),r.uniform(y0,y1-.004,n);R=.00032*np.exp(r.rand(n)**2.6*2.35);R=np.minimum(R,.0034);d=_sd(H,x,y);dens=_noise2(x*11,y*11,seed+9,2);F=field(x,y);k=(d>R*1.25)&(F<-.10)&(dens+r.rand(n)*.9>.25);x,y,R=x[k],y[k],R[k];o_=np.argsort(-R);x,y,R=x[o_],y[o_],R[o_];ok=[];G={}
        for i in range(len(x)):
            c=(int(x[i]/.008),int(y[i]/.008))
            if all((x[i]-x[j])**2+(y[i]-y[j])**2>(R[i]+R[j])**2*1.05 for a in(-1,0,1) for b in(-1,0,1) for j in G.get((c[0]+a,c[1]+b),())) and not hit(x[i],y[i]):ok.append(i);G.setdefault(c,[]).append(i)
        x,y,R=x[ok],y[ok],R[ok];out+=_beads('d_sill_drops',np.stack([x,y,0*x+SILL_Z],1),np.tile([0,0,1.],(len(x),1)),R,seed=seed,H=.5,wob=.2)
        for i,n in enumerate(SILL_OBJ[:-1]):
            o=D.objects.get(n)
            if not o or o.hide_render or n in('小黄鸭','软管盖','软管盖.001','软管盖.002'):continue
            P,N,A=_surface(o,int(2600*amount),seed+i);c=np.array(sum((o.matrix_world@V(b) for b in o.bound_box),V())/8);
            if n=='洗发水四瓶':x=np.sort(_sh_groups()[1][:,0])+o.location.x;c=np.stack([x[np.argmin(np.abs(P[:,0:1]-x[None]),1)],np.full(len(P),c[1]),P[:,2]],1)
            z=(P[:,2]-SILL_Z)/max(.02,P[:,2].max()-SILL_Z);out_=((P-c)*N)[:,:2].sum(1)>.002*0;k=out_&(np.abs(N[:,2])<.5)&(r.rand(len(P))<.75*(1-.55*z)*min(1,A/.030+.18))&(_noise2(P[:,0]*45,P[:,2]*30,seed+i,2)+r.rand(len(P))*.8>.1);P,N=P[k],N[k]
            if not len(P):continue
            R=.00020*np.exp(r.rand(len(P))**2.2*1.75);q=_beads('d_sill_sweat',P,N,R,seed=seed+i,H=.62,wob=.1,stretch=.12,big=.0007)[0];q.parent=o;q.matrix_parent_inverse=o.matrix_world.inverted();out.append(q)
    if prints:
        for m in list(D.materials):
            if m.name.startswith(('瓶身#','软管#','面霜罐','银盖','Bottle0','BlackCap')):_finger(m,.8 if m.name.startswith(('Bottle','瓶身')) else 1.)
    return out

@_timed
def wet_marble(seed=3,amount=1.,runs=True,tub=True,avoid=(),haze=1.):
    """render script"""
    r=np.random.RandomState(seed);out=[];m=D.materials['白大理石_墙']
    if haze and _once(m,'d23w'):
        t,N,L=_nodes(m);p=_pos(N);a=_rng(N,L,_ns(N,L,p,1.7,4,.4),.40,.66);v=_vor(N,L,p,620);dm=_rng(N,L,v.outputs['Distance'],.10,.46,1,0);sc=N('ShaderNodeSeparateColor');L(v.outputs['Color'],sc.inputs[0]);dm=_op(N,L,'MULTIPLY',dm,_op(N,L,'MULTIPLY',_op(N,L,'GREATER_THAN',sc.outputs[0],.45),a));_add(m,'Roughness',_op(N,L,'MULTIPLY',a,.75*haze),.36);_bump(m,dm,.30*haze,.0004)
    hit=lambda x,z:any(a<=x<=b and c<=z<=d for a,b,c,d in avoid)
    n=int(15000*amount);P=[];Nn=[]
    x=r.uniform(3.47,7.03,n);z=r.uniform(.16,2.12,n);k=~((x>3.79)&(x<5.45)&(z>.755))&(_noise2(x*2.1,z*2.1,seed,3)+.55*np.exp(-((x-5.9)/.8)**2)+r.rand(n)*.9>.42);x,z=x[k],z[k];B=_bvh('石墙北')
    for a,b in zip(x,z):
        h=B.ray_cast(V((a,2.9,b)),V((0,1,0)),.2)
        if h[0] and not hit(a,b):P.append(h[0]);Nn.append((0,-1,0))
    n=int(6500*amount);y=r.uniform(1.0,2.97,n);z=r.uniform(.16,2.12,n);k=_noise2(y*2.3,z*2.3,seed+8,3)+.5*(y-2.2)+r.rand(n)*.9>.5;B=_bvh('石墙东')
    for a,b in zip(y[k],z[k]):
        h=B.ray_cast(V((6.9,a,b)),V((1,0,0)),.3)
        if h[0]:P.append(h[0]);Nn.append((-1,0,0))
    R=.00035*np.exp(r.rand(len(P))**2.4*1.75);out+=_beads('d_marble_beads',P,Nn,R,seed=seed,H=.52,stretch=.18,sag=.2,wob=.14)
    if runs:
        PP=[];end=S.frame_end
        for i,(x,z0,z1,f0) in enumerate(((5.62,1.98,.80,-150),(5.86,1.62,.72,-60),(6.17,1.9,.62,-210),(6.38,1.45,.40,20),(6.62,2.0,.5,-90),(5.52,1.30,.70,70),(3.63,1.75,.45,-120),(3.72,1.35,.5,45),(4.98,.755,.62,-20))):
            if hit(x,z0) or hit(x,(z0+z1)/2) or f0>=end:continue
            X,Z=_wiggle(x,z0,z1,seed+i);PP.append((np.stack([X,np.full(len(X),WALL_Y-.0001),Z],1),np.tile([0,-1.,0],(len(X),1)),f0))
        q,_=_runs('d_marble_run',PP,seed);out+=q
        X,Z=_wiggle(6.30,1.72,1.50,seed+77,.02,24);out.append(_hair('dark',[(a,WALL_Y-.0006,b) for a,b in zip(X,Z)],HAIR['dark']))
    if tub:
        B=_bvh('浴缸体');P=[];Nn=[];n=int(9000*amount);x=r.uniform(4.15,5.95,n);y=r.uniform(2.16,2.97,n);d=_noise2(x*6,y*6,seed+2,3)+.5*np.exp(-((x-5.85)/.25)**2)+r.rand(n)*.9
        for a,b,c in zip(x,y,d):
            if c<.35:continue
            h=B.ray_cast(V((a,b,1.5)),V((0,0,-1)),2)
            if h[0] and h[0].z>.515:P.append(h[0]);nn=h[1];Nn.append(nn if nn.z>0 else -nn)
        P=np.array(P);Nn=np.array(Nn);R=.00035*np.exp(r.rand(len(P))**2.4*2.2);out+=_beads('d_tub_drops',P,Nn,R,seed=seed+5,H=np.where(Nn[:,2]>.8,.42,.5)[0],stretch=.1,wob=.22)
        PP=[]
        for i,(x,f0) in enumerate(((4.62,-130),(4.93,-40),(5.21,-200),(5.55,35),(4.47,90))):
            if f0>=S.frame_end:continue
            X,Z=_wiggle(x,.575,.10,seed+20+i,.005);Q=[];K=[]
            for a,b in zip(X,Z):
                h=B.ray_cast(V((a,1.9,b)),V((0,1,0)),1)
                if h[0]:n_=h[1] if h[1].y<0 else -h[1];Q.append(h[0]);K.append(n_)
            if len(Q)>5:PP.append((np.array(Q),np.array(K),f0))
        q,_=_runs('d_tub_run',PP,seed+40);out+=q
        Q=[]
        for a,b in _strand(5.30,2.185,.26,seed+3.1,.4):
            h=B.ray_cast(V((a,max(2.172,min(2.215,b)),1.)),V((0,0,-1)),1)
            if h[0]:Q.append(h[0]+h[1]*.0003)
        out.append(_hair('brown',Q,HAIR['brown']))
    return out

@_timed
def wear(amount=1.):
    """render script"""
    A=amount
    m=D.materials['镀镍']
    if _once(m,'d23a'):
        t,N,L=_nodes(m);p=_obj(N);a=_rng(N,L,_ns(N,L,p,26,5,.5,rough=.6),.50,.70);v=_vor(N,L,p,210);sc=N('ShaderNodeSeparateColor');L(v.outputs['Color'],sc.inputs[0]);q=_op(N,L,'ADD',v.outputs['Distance'],_op(N,L,'MULTIPLY',_ns(N,L,p,900,2),.12));ring=_op(N,L,'MULTIPLY',_rng(N,L,q,.26,.36),_rng(N,L,q,.38,.44,1,0));sp=_op(N,L,'MULTIPLY',_op(N,L,'LESS_THAN',sc.outputs[0],.30),_op(N,L,'MAXIMUM',ring,_rng(N,L,q,.30,.40,.35,0)));g=_op(N,L,'MULTIPLY',a,_rng(N,L,_ns(N,L,p,420,3),.40,.62));f=_op(N,L,'MULTIPLY',_op(N,L,'MAXIMUM',sp,g),.8*A,clamp=True)
        _add(m,'Roughness',_op(N,L,'MAXIMUM',f,_op(N,L,'MULTIPLY',a,.28*A)),.42);_add(m,'Base Color',_op(N,L,'MULTIPLY',f,.6),(.78,.77,.73));_add(m,'Metallic',_op(N,L,'MULTIPLY',f,.75),0.);_bump(m,f,.25,.0002)
    m=D.materials['白瓷']
    if _once(m,'d23a'):
        t,N,L=_nodes(m);p=_pos(N);s=None
        for i,(sx,ang) in enumerate(((5,.3),(6,1.25),(4,2.2),(7,-.5))):
            x=_ns(N,L,p,1,2,map=((sx,1300 if i%2 else 900,sx*2),(0,0,ang)));x=_op(N,L,'MULTIPLY',_rng(N,L,x,.665,.70),_rng(N,L,_ns(N,L,p,9+i,2),.48,.62));s=_op(N,L,'MAXIMUM',s,x) if s else x
        v=_vor(N,L,p,150);sc=N('ShaderNodeSeparateColor');L(v.outputs['Color'],sc.inputs[0]);q=_op(N,L,'ADD',v.outputs['Distance'],_op(N,L,'MULTIPLY',_ns(N,L,p,500,2),.16));ring=_op(N,L,'MULTIPLY',_op(N,L,'MULTIPLY',_rng(N,L,q,.30,.37),_rng(N,L,q,.38,.45,1,0)),_op(N,L,'LESS_THAN',sc.outputs[1],.30));sm_=_rng(N,L,_ns(N,L,p,7,5,.8),.50,.74)
        xyz=N('ShaderNodeSeparateXYZ');L(p,xyz.inputs[0]);z=_op(N,L,'ADD',xyz.outputs[2],_op(N,L,'MULTIPLY',_op(N,L,'SUBTRACT',_ns(N,L,p,14,4),.5),.012));wl=_op(N,L,'MULTIPLY',_rng(N,L,z,.507,.512),_rng(N,L,z,.514,.530,1,0))
        f=_op(N,L,'MULTIPLY',_op(N,L,'MAXIMUM',_op(N,L,'MAXIMUM',_op(N,L,'MULTIPLY',s,.75),_op(N,L,'MULTIPLY',ring,.6)),_op(N,L,'MAXIMUM',_op(N,L,'MULTIPLY',sm_,.22),_op(N,L,'MULTIPLY',wl,.7))),A,clamp=True);_add(m,'Roughness',f,.45);_add(m,'Base Color',_op(N,L,'MULTIPLY',_op(N,L,'MAXIMUM',_op(N,L,'MULTIPLY',wl,.55),_op(N,L,'MULTIPLY',s,.10)),A),(.62,.58,.49));_add(m,'Base Color',_op(N,L,'MULTIPLY',sm_,.22*A),(.80,.77,.69))
    m=D.materials['填缝']
    if _once(m,'d23a'):
        t,N,L=_nodes(m);p=_pos(N);_add(m,'Base Color',_op(N,L,'MULTIPLY',_rng(N,L,_ns(N,L,p,3.1,5,.3),.42,.68),.75*A,clamp=True),(.10,.080,.060));_add(m,'Base Color',_op(N,L,'MULTIPLY',_rng(N,L,_ns(N,L,p,23,4),.55,.70),.6*A,clamp=True),(.46,.42,.36));_bump(m,_ns(N,L,p,700,3),.35,.0008)
    m=D.materials['木作白漆']
    if _once(m,'d23a'):
        t,N,L=_nodes(m);p=_pos(N);_add(m,'Base Color',_op(N,L,'MULTIPLY',_rng(N,L,_ns(N,L,p,5,5,.7),.50,.75),.45*A),(.66,.60,.49));_add(m,'Roughness',_rng(N,L,_ns(N,L,p,31,4),.45,.7),.55);_bump(m,_ns(N,L,p,1,3,map=((160,160,9),(0,0,0))),.12,.0006)
    return []

def _ferns(seed,z0,xs,xe,n,hmin,hmax,y):
    """render script"""
    r=random.Random(seed);Vv=[];Ff=[]
    def sl(x,z,a,l,w):
        c,s=math.cos(a),math.sin(a);k=len(Vv);Vv.extend([(x-s*w*.5,y,z+c*w*.5),(x+c*l*.35-s*w,y,z+s*l*.35+c*w),(x+c*l,y,z+s*l),(x+c*l*.35+s*w,y,z+s*l*.35-c*w),(x+s*w*.5,y,z-c*w*.5)]);Ff.extend([(k,k+1,k+2,k+2),(k,k+2,k+3,k+4)])
    for i in range(n):
        u=r.random();e=min(u,1-u);x=xs+(xe-xs)*u;Ln=r.uniform(hmin,hmax)*(1.7-1.9*min(.5,e*2.5));a=math.pi/2+r.uniform(-.75,.75);cv=r.uniform(-7,7);z=z0-.002;st=.0016;d=0
        while d<Ln:
            t=d/Ln;sl(x,z,a,st*1.9,.00032*(1-t*.7));bl=Ln*.42*math.sin(math.pi*min(1,.12+t))**.8*(1-t*.55)*r.uniform(.6,1.1)
            for sg in(-1,1):
                b=a+sg*(1.02+r.uniform(-.08,.08));q=0;bx,bz=x,z;bs=.0022;sl(bx,bz,b,bl,.00020)
                while q<bl:
                    o=.30*(bl-q)*r.uniform(.4,1.1);px,pz=bx+math.cos(b)*q,bz+math.sin(b)*q
                    if o>.0006:sl(px,pz,b+.98,o,.00012);sl(px,pz,b-.98,o,.00012)
                    q+=bs*r.uniform(.8,1.3)
            a+=cv*st+r.uniform(-.05,.05);x+=math.cos(a)*st;z+=math.sin(a)*st;d+=st*1.6;st=.0021
    return Vv,[tuple(f) for f in Ff]
@_timed
def window_frost(seed=7,amount=1.,frost=True,fog=True,runs=True,snow=1.):
    """render script"""
    r=np.random.RandomState(seed);out=[];y=PANE_Y-.0012;xa,xb,z0,z1=3.985,5.255,.873,1.588;info=[]
    if runs:
        PP=[]
        for i,(x,a,b,f0) in enumerate(((4.05,1.40,.876,-160),(4.235,1.12,.876,-30),(4.37,1.52,.876,-240),(4.585,1.25,.876,25),(4.71,1.46,.876,-110),(4.90,1.05,.876,60),(5.05,1.50,.876,-190),(5.19,1.22,.876,-70))):
            if f0<S.frame_end:X,Z=_wiggle(x,a,b,seed+i,.004);PP.append((np.stack([X,np.full(len(X),y-.0006),Z],1),np.tile([0,-1.,0],(len(X),1)),f0))
        q,info=_runs('d_frost_run',PP,seed+3,width=.0010,head=.0022,speed=.014,closed=True);out+=q
    if fog:
        nx,nz=560,110;X,Z=np.meshgrid(np.linspace(xa,xb,nx+1),z0+(np.linspace(0,1,nz+1)**1.25)*(z1-z0),indexing='ij');h=(Z-z0)/.20;e=np.minimum(X-xa,xb-X);a=np.exp(-(h/(1+.55*_noise2(X*6,Z*0+3,seed,3)+1.2*np.exp(-e/.05)))**1.6)*(.93+.10*_noise2(X*40,Z*40,seed+1,2))+.10*np.exp(-e/.03);a=np.clip(a*amount,0,1);born=np.full(X.shape,1e6)
        for Q,b in info:
            o_=np.argsort(Q[:,2]);cx=np.interp(Z,Q[o_,2],Q[o_,0]);cb=np.interp(Z,Q[o_,2],np.minimum(b[o_],1e6));w=np.abs(X-cx)<.0024*(1+.35*_noise2(Z*260,Z*0,seed+2,2));w&=Z<=Q[:,2].max();born=np.where(w,np.minimum(born,cb),born)
        m,t,N,L=_mat('d_fog');at=N('ShaderNodeAttribute');at.attribute_name='fog';bo=N('ShaderNodeAttribute');bo.attribute_name='born';clr=_rng(N,L,_op(N,L,'SUBTRACT',_frame(N,L,m),bo.outputs['Fac']),-1,3,1,.10);p=_pos(N);mb=_rng(N,L,_vor(N,L,p,900).outputs['Distance'],.15,.6,1.,.72);f=_op(N,L,'MULTIPLY',_op(N,L,'MULTIPLY',at.outputs['Fac'],mb),clr,clamp=True);tl=N('ShaderNodeBsdfTranslucent');tl.inputs[0].default_value=(.80,.86,.92,1);df=N('ShaderNodeBsdfDiffuse');df.inputs[0].default_value=(.75,.80,.85,1);mi=N('ShaderNodeMixShader');mi.inputs[0].default_value=.35;L(tl.outputs[0],mi.inputs[1]);L(df.outputs[0],mi.inputs[2]);tr=N('ShaderNodeBsdfTransparent');mx=N('ShaderNodeMixShader');lp=N('ShaderNodeLightPath');L(_op(N,L,'MULTIPLY',f,_op(N,L,'MAXIMUM',lp.outputs['Is Camera Ray'],.35)),mx.inputs[0]);L(tr.outputs[0],mx.inputs[1]);L(mi.outputs[0],mx.inputs[2]);o=N('ShaderNodeOutputMaterial');L(mx.outputs[0],o.inputs[0])
        k=(np.arange(nx)[:,None]*(nz+1)+np.arange(nz)[None]);kp=(a[:-1,:-1]+a[1:,1:])>.012;k=k[kp];out.append(_mesh('d_frost_fog',np.stack([X,np.full(X.shape,y),Z],-1).reshape(-1,3),np.stack([k,k+nz+1,k+nz+2,k+1],1),m,attrs={'fog':a.ravel(),'born':born.ravel()}))
        n=int(2600*amount);x=r.uniform(xa,xb,n);z=z0+.30*r.rand(n)**2.2;R=.0003*np.exp(r.rand(n)**2.3*1.8);out+=_beads('d_frost_beads',np.stack([x,0*x+y-.0003,z],1),np.tile([0,-1.,0],(n,1)),R,seed=seed,H=.5,stretch=.15,sag=.2,wob=.12,closed=True)
    if frost:
        v,f=_ferns(seed,z0,xa,xb,int(46*amount),.022,.062,y-.0002);m,t,N,L=_mat('d_ice');tl=N('ShaderNodeBsdfTranslucent');tl.inputs[0].default_value=(.90,.95,1,1);g=N('ShaderNodeBsdfGlossy');g.inputs['Roughness'].default_value=.22;g.inputs[0].default_value=(.9,.95,1,1);a=N('ShaderNodeMixShader');a.inputs[0].default_value=.35;L(tl.outputs[0],a.inputs[1]);L(g.outputs[0],a.inputs[2]);tr=N('ShaderNodeBsdfTransparent');b=N('ShaderNodeMixShader');b.inputs[0].default_value=.72;L(tr.outputs[0],b.inputs[1]);L(a.outputs[0],b.inputs[2]);o=N('ShaderNodeOutputMaterial');L(b.outputs[0],o.inputs[0]);out.append(_mesh('d_frost_ferns',v,f,m,smooth=False))
    if snow:out+=_snow(seed,snow)
    return out
def _snow(seed,amount):
    r=np.random.RandomState(seed+100);out=[];m=D.materials.get('d_flake')
    if not m:
        m,t,N,L=_mat('d_flake');d=N('ShaderNodeBsdfDiffuse');d.inputs[0].default_value=(.95,.97,1,1);tl=N('ShaderNodeBsdfTranslucent');tl.inputs[0].default_value=(.95,.97,1,1);a=N('ShaderNodeMixShader');L(d.outputs[0],a.inputs[1]);L(tl.outputs[0],a.inputs[2]);o=N('ShaderNodeOutputMaterial');L(a.outputs[0],o.inputs[0])
    T=S.frame_end/FPS;k=.8506;t_=(1+5**.5)/2;base=np.array([(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)],float);fc=np.array([(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)])
    for i,(ya,yb,sp,vis,sz) in enumerate(((3.62,4.5,.40,46,.0021),(4.5,6.5,.48,110,.0026),(6.5,10,.55,190,.0033),(10,17,.62,260,.0044),(17,30,.72,320,.0062))):
        ym=(ya+yb)/2;hw=.9+(yb-3.1)*.75;lo=1.35-(yb-2)*.62;hi=1.9+(yb-2)*.50;tr=sp*T;n=int(vis*amount*(hi-lo+tr)/(hi-lo));P=np.stack([r.uniform(4.62-hw,4.62+hw,n),r.uniform(ya,yb,n),r.uniform(lo,hi+tr,n)],1);R=sz*r.uniform(.55,1.35,(n,1,1));A=base[None]*R*r.uniform(.55,1.25,(n,6,1))
        q=r.randn(n,3,3);q,_=np.linalg.qr(q);v=(A@q+P[:,None]).reshape(-1,3);f=(fc[None]+(np.arange(n)*6)[:,None,None]).reshape(-1,3);o=_mesh('d_snow_%d'%i,v,f,m)
        for f_ in list(range(1,S.frame_end+1,12))+[S.frame_end+1]:
            t=(f_-1)/FPS;o.location=(.10*math.sin(t*.55+i*2)+.05*math.sin(t*1.3+i)-.05*t*(1+.2*i),.04*math.sin(t*.8+i),-sp*t+.035*math.sin(t*1.7+i*1.1));o.keyframe_insert('location',frame=f_)
        interp(o,'BEZIER');o.visible_shadow=o.visible_diffuse=False;out.append(o)
    return out

def _pile(name,o,n,seed,col,up=False,length=.0042,rad=.00034,lay=.55):
    """render script"""
    r=np.random.RandomState(seed);P,N,A=_surface(o,n,seed)
    if up:k=N[:,2]>.15;P,N=P[k],N[k]
    n=len(P);a=np.array([noise.noise((p[0]*9,p[1]*9,p[2]*9+seed)) for p in P])*5+r.randn(n)*.55;T=_unit(np.cross(N,np.tile([.31,.17,.93],(n,1))));B=np.cross(N,T);d=T*np.cos(a)[:,None]+B*np.sin(a)[:,None];L_=length*r.uniform(.7,1.25,(n,1));g=lay*r.uniform(.6,1.5,(n,1));tw=np.cross(N,d)*(r.randn(n,1)*.25);Q=np.stack([P-N*.0006,P+(N*.62+d*.22*g+tw*.5)*L_,P+(N*.86+d*.62*g+tw)*L_,P+(N*.60+d*1.0*g+tw*1.3)*L_,P+(N*.05+d*1.02*g+tw)*L_],1)
    h=D.hair_curves.new(name);h.add_curves([5]*n);h.attributes['position'].data.foreach_set('vector',Q.astype(np.float32).ravel());rr=h.attributes.get('radius') or h.attributes.new('radius','FLOAT','POINT');rr.data.foreach_set('value',np.tile(np.array([.9,1.1,1.15,1.05,.8])*rad,n).astype(np.float32))
    m=D.materials.get('d_terry')
    if not m:m=mat_solid('d_terry',col,rough=.95);b=_bsdf(m);b.inputs['Sheen Weight'].default_value=.35;b.inputs['Sheen Roughness'].default_value=.5
    h.materials.append(m);q=link(D.objects.new(name,h));q['a']=1.;return q
@_timed
def towels(seed=2,amount=1.,floor=True,hung=True,stack=True):
    """render script"""
    out=[];bpy.context.view_layer.update();c=(.80,.785,.74)
    if floor:out.append(_pile('d_towel_floor',O('踩过的厚毛巾'),int(230000*amount),seed,c,up=True))
    if hung:out.append(_pile('d_towel_hung',O('挂着的毛巾1'),int(150000*amount),seed+1,c,length=.0032,rad=.0003))
    if stack:
        for i,n in enumerate(('叠毛巾','叠毛巾.001')):out.append(_pile('d_towel_stack',O(n),int(60000*amount),seed+2+i,c,length=.0034,rad=.0003))
    return out

@_timed
def floor_wet(seed=4,amount=1.,drops=True,prints=False):
    """render script"""
    r=np.random.RandomState(seed);out=[]
    for n in('大理石_地白','大理石_地黑'):
        m=D.materials[n]
        if _once(m,'d23l'):
            t,N,L=_nodes(m);p=_pos(N);xyz=N('ShaderNodeSeparateXYZ');L(p,xyz.inputs[0]);low=_rng(N,L,xyz.outputs[2],.02,.03,1,0);w=_op(N,L,'ADD',_ns(N,L,p,2.3,5,.35),_op(N,L,'MULTIPLY',_rng(N,L,xyz.outputs[1],.9,2.1),.13));wet=_op(N,L,'MULTIPLY',_rng(N,L,w,.555,.575),amount,clamp=True);dull=_op(N,L,'MULTIPLY',_rng(N,L,_ns(N,L,p,6,6,.6),.35,.7),low);_add(m,'Roughness',_op(N,L,'MULTIPLY',dull,.75),.34);_add(m,'Roughness',_op(N,L,'MULTIPLY',wet,low),.012);_bump(m,_op(N,L,'ADD',_op(N,L,'MULTIPLY',wet,_op(N,L,'ADD',_ns(N,L,p,9,2),1.)),0.),.10,.004)
    if drops:
        n=int(2600*amount);x=r.uniform(3.7,6.6,n);y=r.uniform(.8,2.9,n);d=_noise2(x*3.1,y*3.1,seed,3)+.45*np.exp(-((y-1.95)/.45)**2)+r.rand(n)*.9;k=(d>.62)&~((x>4.42)&(x<5.42)&(y>1.43)&(y<2.17))&~((x>4.13)&(y>2.2)&(x<5.98));B=_bvh('浴地砖');P=[]
        for a,b in zip(x[k],y[k]):
            h=B.ray_cast(V((a,b,.05)),V((0,0,-1)),.1)
            if h[0]:P.append(h[0])
        R=.0007*np.exp(r.rand(len(P))**2.2*2.0);out+=_beads('d_floor_drops',P,np.tile([0,0,1.],(len(P),1)),R,seed=seed,H=.34,wob=.26)
    if prints:
        FT=[];x,y=4.72,1.42
        for i in range(8):FT.append((x+(-.055 if i%2 else .055)*.55,y+(.06 if i%2 else -.06),math.radians(200+r.uniform(-9,9)),i%2,1-.09*i));x-=.21;y-=.085
        def fld(X,Y):
            F=np.full(X.shape,-1.)
            for a,b,t,l,w in FT:
                u=(X-a)*math.cos(t)+(Y-b)*math.sin(t);v=(-(X-a)*math.sin(t)+(Y-b)*math.cos(t))*(1 if l else -1);g=lambda cu,cv,ru,rv:1-np.hypot((u-cu)/ru,(v-cv)/rv);q=np.maximum.reduce([g(-.075,0,.030,.024),g(.042,.004,.032,.036),g(-.02,-.018,.060,.013)]+[g(.094-.006*k*k*.6,.026-.0155*k,.0125-.0013*k,.0098-.0007*k) for k in range(5)]);F=np.maximum(F,q-.10-.45*(1-w)+.30*_noise2(X*70,Y*70,seed+3,3))
            return F
        out+=_sheet('d_floor_prints',3.45,4.85,.65,1.6,.003,.0021,fld,.0012,_water(),.00045)
    return out
def dress(surfaces=True,props=True,sill=True,marble=True,age=True,window=True,cloth=True,floor=True):
    """render script"""
    out=[]
    for on,fn in((surfaces,real_surfaces),(props,scanned_props),(sill,dress_sill),(marble,wet_marble),(age,wear),(window,window_frost),(cloth,towels),(floor,floor_wet)):
        if on:out+=fn()
    return out
