"""render script"""
import bpy,numpy as np,heapq,math
D=bpy.data; Z0=.7352; SRC=(.17,10.30); DRIP=.030; W_END=None
def _blur(a,s):
    r=max(1,int(3*s));k=np.exp(-.5*(np.arange(-r,r+1)/s)**2);k/=k.sum()
    for ax in(0,1):
        p=[(0,0),(0,0)];p[ax]=(r,r);b=np.pad(a,p,'edge');a=sum(w*np.take(b,np.arange(i,i+a.shape[ax]),ax) for i,w in enumerate(k))
    return a
def _samp(a,x,y,x0,y0,h):
    """render script"""
    u=np.clip((x-x0)/h,0,a.shape[1]-1.001);v=np.clip((y-y0)/h,0,a.shape[0]-1.001);i=u.astype(int);j=v.astype(int);u=u-i;v=v-j
    return (a[j,i]*(1-u)+a[j,i+1]*u)*(1-v)+(a[j+1,i]*(1-u)+a[j+1,i+1]*u)*v
def _noise(x,y,seed):
    r=np.random.default_rng(seed).normal(0,1,(64,64));X=np.mod(x,64);Y=np.mod(y,64);i=X.astype(int);j=Y.astype(int);u=X-i;v=Y-j;u=u*u*(3-2*u);v=v*v*(3-2*v);g=lambda a,b:r[b%64,a%64]
    return (g(i,j)*(1-u)+g(i+1,j)*u)*(1-v)+(g(i,j+1)*(1-u)+g(i+1,j+1)*u)*v
_EC={}
def edge(x,z=None):
    """render script"""
    from mathutils import Vector
    if 'e' not in _EC:
        dg=bpy.context.evaluated_depsgraph_get();_EC['e']=D.objects['桌板'].evaluated_get(dg);_EC['M']=_EC['e'].matrix_world.copy()
    e,M=_EC['e'],_EC['M'];I=M.inverted();f=lambda h:(M@e.ray_cast(I@Vector((x,9.5,h)),Vector((0,1,0)))[1]).y
    return f(.7347)+.0008,[f(h) for h in (z or ())]
class Field: pass
def field():
    """render script"""
    src=D.objects['茶水'];n=len(src.data.vertices);v=np.empty(n*3);src.data.vertices.foreach_get('co',v);v=v.reshape(-1,3);m=round(n**.5)
    x0,x1,y0,y1=v[:,0].min(),v[:,0].max(),v[:,1].min(),v[:,1].max();hs=(x1-x0)/(m-1);ys=(y1-y0)/(m-1);H=v[:,2].reshape(m,m)-v[:,2].min()
    h=.003;X=np.arange(-.30,.60,h);Y=np.arange(9.7425,10.47,h);gx,gy=np.meshgrid(X,Y)
    a=_samp(H/H.max(),gx,y0+(np.clip(gy,y0,y1)-y0)*hs/ys,x0,y0,hs);a[(gx<x0)|(gx>x1)|(gy>y1)]=0
    a=_blur(a,2.6)+.06*_noise(gx*22,gy*75,5)+.035*_noise(gx*60,gy*190,6)
    M=a>.5
    B=M.copy();B[1:-1,1:-1]=M[1:-1,1:-1]&M[2:,1:-1]&M[:-2,1:-1]&M[1:-1,2:]&M[1:-1,:-2];eb=np.argwhere(M&~B).astype(np.float32);P=np.argwhere(np.ones_like(M)).astype(np.float32)
    d=np.concatenate([np.sqrt(((P[i:i+4000,None]-eb[None])**2).sum(2).min(1)) for i in range(0,len(P),4000)]).reshape(M.shape)*h
    E=_blur(np.where(M,d+h*.5,-d+h*.5),1.0);ed=np.array([edge(x)[0] for x in X]);E=np.minimum(E,gy-ed[None]+.0012)

    ny,nx=M.shape;S=np.full(M.shape,9.);i0=int((SRC[1]-Y[0])/h);j0=int((SRC[0]-X[0])/h);S[i0,j0]=0;q=[(0,i0,j0)]
    slow=1+.35*np.clip(_noise(gx*14,gy*30,9),-1,2)*.6; nb=[(a_,b_,math.hypot(a_,b_)) for a_ in(-2,-1,0,1,2) for b_ in(-2,-1,0,1,2) if (a_,b_)!=(0,0) and math.gcd(a_,b_)==1]
    while q:
        s,i,j=heapq.heappop(q)
        if s>S[i,j]:continue
        for a_,b_,l in nb:
            k,w=i+a_,j+b_
            if 0<=k<ny and 0<=w<nx and (M[k,w]):
                t=s+l*h*max(.6,slow[k,w])
                if t<S[k,w]:S[k,w]=t;heapq.heappush(q,(t,k,w))

    for _ in range(14):
        z=S>8
        if not z.any():break
        p=np.pad(S,1,constant_values=9.);st=np.stack([p[1:-1,2:],p[1:-1,:-2],p[2:,1:-1],p[:-2,1:-1],p[2:,2:],p[:-2,:-2],p[2:,:-2],p[:-2,2:]]);ok=st<8;c=ok.sum(0);S=np.where(z&(c>0),(np.where(ok,st,0).sum(0)/np.maximum(c,1))+.002,S)
    S=np.where(S>8,3.,S);S=_blur(S,1.3)-.45*np.clip(E,0,.030)
    F=Field();F.X,F.Y,F.h,F.E,F.S=X,Y,h,E,S
    F.at=lambda a,x,y:_samp(a,np.asarray(x,float),np.asarray(y,float),X[0],Y[0],h)
    return F
def end_front(F):
    """render script"""
    y=edge(DRIP)[0];return float(F.at(F.S,DRIP,y+.004))+.016
def material(const=None):
    """render script"""
    m=D.materials.new('茶水_活' if const is None else '茶水_珠');m.use_nodes=True;t=m.node_tree;t.nodes.clear();N=t.nodes.new;L=t.links.new
    out=N('ShaderNodeOutputMaterial');at=N('ShaderNodeAttribute');at.attribute_name='thick';fr=N('ShaderNodeFresnel');fr.inputs[0].default_value=1.36
    pw=N('ShaderNodeVectorMath');pw.operation='SCALE';pw.inputs[0].default_value=(130,330,980);L(at.outputs['Fac'],pw.inputs[3])
    ex=N('ShaderNodeVectorMath');ex.operation='MULTIPLY';ex.inputs[1].default_value=(-1,-1,-1);L(pw.outputs[0],ex.inputs[0])
    sp=N('ShaderNodeSeparateXYZ');L(ex.outputs[0],sp.inputs[0]);co=N('ShaderNodeCombineColor')
    for i in range(3):
        e=N('ShaderNodeMath');e.operation='EXPONENT';L(sp.outputs[i],e.inputs[0]);L(e.outputs[0],co.inputs[i])
    rf=N('ShaderNodeBsdfRefraction');rf.inputs['IOR'].default_value=1.33;rf.inputs['Roughness'].default_value=0;L(co.outputs[0],rf.inputs['Color'])
    tr=N('ShaderNodeBsdfTransparent');L(co.outputs[0],tr.inputs[0])
    df=N('ShaderNodeBsdfDiffuse');df.inputs[0].default_value=(.42,.17,.035,1);bm=N('ShaderNodeMixShader');bm.inputs[0].default_value=.10;L(rf.outputs[0],bm.inputs[1]);L(df.outputs[0],bm.inputs[2])
    gl=N('ShaderNodeBsdfGlossy');gl.inputs['Roughness'].default_value=.015;gl.inputs[0].default_value=(1,1,1,1)
    a=N('ShaderNodeMixShader');L(fr.outputs[0],a.inputs[0]);L(bm.outputs[0],a.inputs[1]);L(gl.outputs[0],a.inputs[2])
    if const is not None:
        for l in list(at.outputs['Fac'].links):t.links.remove(l)
        pw.inputs[3].default_value=const
    lp=N('ShaderNodeLightPath');mx=N('ShaderNodeMath');mx.operation='MAXIMUM';L(lp.outputs['Is Shadow Ray'],mx.inputs[0]);L(lp.outputs['Is Diffuse Ray'],mx.inputs[1])
    b=N('ShaderNodeMixShader');L(mx.outputs[0],b.inputs[0]);L(a.outputs[0],b.inputs[1]);L(tr.outputs[0],b.inputs[2]);L(b.outputs[0],out.inputs[0]);return m
def build(front,rings=(),gain=((1,1),),speed=((1,0),),cell=.0011,name='茶水_活',mat=None,F=None):
    F=F or field();X=np.arange(F.X[0],F.X[-1],cell);Y=np.arange(max(9.7430,F.Y[0]),F.Y[-1],cell);gx,gy=np.meshgrid(X,Y);E=F.at(F.E,gx,gy);S=F.at(F.S,gx,gy)
    keep=E>-.004;ny,nx=keep.shape;q=(keep[1:,1:]|keep[:-1,1:]|keep[1:,:-1]|keep[:-1,:-1]);use=np.zeros_like(keep);use[1:,1:]|=q;use[:-1,1:]|=q;use[1:,:-1]|=q;use[:-1,:-1]|=q
    idx=np.full(keep.shape,-1,np.int32);idx[use]=np.arange(use.sum());j,i=np.nonzero(q);f=np.stack([idx[j,i],idx[j,i+1],idx[j+1,i+1],idx[j+1,i]],1)
    co=np.stack([gx[use],gy[use],np.full(use.sum(),Z0)],1).astype(np.float32)
    me=D.meshes.new(name);me.vertices.add(len(co));me.vertices.foreach_set('co',co.ravel());me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel());me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(len(f))*4);me.update(calc_edges=True);me.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
    hb=1+.16*_noise(gx*9,gy*16,31)+.08*_noise(gx*30,gy*60,32)
    for n,a in(('S',S),('E',E),('HB',hb)):me.attributes.new(n,'FLOAT','POINT').data.foreach_set('value',a[use].astype(np.float32))
    o=D.objects.new(name,me);bpy.context.scene.collection.objects.link(o);me.materials.append(mat or material())
    g=D.node_groups.new(name,'GeometryNodeTree');g.interface.new_socket('G',in_out='INPUT',socket_type='NodeSocketGeometry');g.interface.new_socket('G',in_out='OUTPUT',socket_type='NodeSocketGeometry');N=g.nodes.new;L=g.links.new
    gi,go=N('NodeGroupInput'),N('NodeGroupOutput')
    def val(nm,ks,kind='BEZIER'):
        n=N('ShaderNodeValue');n.name=nm
        for fr,v in ks:n.outputs[0].default_value=v;n.outputs[0].keyframe_insert('default_value',frame=fr)
        return n.outputs[0]
    def M(op,*a,clamp=False):
        n=N('ShaderNodeMath');n.operation=op;n.use_clamp=clamp
        for k,x in enumerate(a):
            if isinstance(x,(int,float)):n.inputs[k].default_value=x
            else:L(x,n.inputs[k])
        return n.outputs[0]
    def A(nm):
        n=N('GeometryNodeInputNamedAttribute');n.data_type='FLOAT';n.inputs[0].default_value=nm;return n.outputs[0]
    fr_,gn,sp=val('front',front),val('gain',gain),val('speed',speed);t=N('GeometryNodeInputSceneTime').outputs['Seconds']
    s,e=A('S'),A('E');lead=M('SUBTRACT',fr_,s);d=M('SMOOTH_MIN',lead,e,.006)
    qd=M('MULTIPLY',d,1/.0052,clamp=True);iq=M('SUBTRACT',1,qd);cap=M('SQRT',M('MAXIMUM',M('SUBTRACT',1,M('MULTIPLY',iq,iq)),0))
    pos=N('GeometryNodeInputPosition').outputs[0];sx=N('ShaderNodeSeparateXYZ');L(pos,sx.inputs[0])

    bump=M('EXPONENT',M('MULTIPLY',M('POWER',M('MULTIPLY',M('SUBTRACT',lead,.010),1/.009),2),-1));body=M('MULTIPLY',M('MULTIPLY',A('HB'),.0021),gn)
    wave=M('MULTIPLY',M('SINE',M('SUBTRACT',M('MULTIPLY',lead,310.),M('MULTIPLY',t,7.))),M('EXPONENT',M('MULTIPLY',M('MAXIMUM',lead,0),-14.)))
    nz=N('ShaderNodeTexNoise');nz.noise_dimensions='4D';nz.inputs['Scale'].default_value=1;nz.inputs['Detail'].default_value=2;mp=N('ShaderNodeVectorMath');mp.operation='MULTIPLY';mp.inputs[1].default_value=(48,66,1);L(pos,mp.inputs[0]);L(mp.outputs[0],nz.inputs['Vector']);L(M('MULTIPLY',t,2.6),nz.inputs['W'])
    rp=M('SUBTRACT',nz.outputs[0],.5);hh=M('ADD',body,M('MULTIPLY',M('ADD',M('ADD',M('MULTIPLY',bump,.0016),M('MULTIPLY',wave,.00022)),M('MULTIPLY',rp,.0021)),sp));hh=M('ADD',hh,M('MULTIPLY',rp,.00022))
    for x,y,f0 in rings:
        dx,dy=M('SUBTRACT',sx.outputs[0],x),M('SUBTRACT',sx.outputs[1],y);r=M('SQRT',M('ADD',M('MULTIPLY',dx,dx),M('MULTIPLY',dy,dy)));tt=M('MAXIMUM',M('SUBTRACT',t,f0/30),0)
        ph=M('SUBTRACT',r,M('MULTIPLY',tt,.17));w=M('MULTIPLY',M('SINE',M('MULTIPLY',ph,480.)),M('EXPONENT',M('MULTIPLY',M('POWER',M('MULTIPLY',ph,1/.016),2),-1)))
        hh=M('ADD',hh,M('MULTIPLY',M('MULTIPLY',w,M('EXPONENT',M('MULTIPLY',tt,-3.2))),.00042))
    h=M('MULTIPLY',hh,cap);dry=M('MULTIPLY',M('MINIMUM',d,0),.5);z=M('ADD',M('SUBTRACT',h,.00030),M('MAXIMUM',dry,-.002))
    cx=N('ShaderNodeCombineXYZ');L(z,cx.inputs[2]);se=N('GeometryNodeSetPosition');L(gi.outputs[0],se.inputs[0]);L(cx.outputs[0],se.inputs['Offset'])
    st=N('GeometryNodeStoreNamedAttribute');st.data_type='FLOAT';st.domain='POINT';st.inputs['Name'].default_value='thick';L(se.outputs[0],st.inputs[0]);L(h,st.inputs['Value']);L(st.outputs[0],go.inputs[0])
    md=o.modifiers.new('水','NODES');md.node_group=g;o.visible_shadow=True
    o['verts']=len(co);return o,F
def tongue(pts,seed=3,h=.003):
    """render script"""
    P=np.array(pts,float);x0,x1=P[:,0].min()-.09,P[:,0].max()+.05;y0,y1=P[:,1].min()-.08,P[:,1].max()+.09;X=np.arange(x0,x1,h);Y=np.arange(y0,y1,h);gx,gy=np.meshgrid(X,Y);E=np.full(gx.shape,-9.);S=np.zeros(gx.shape);acc=0
    for a,b in zip(P[:-1],P[1:]):
        d=b[:2]-a[:2];l=np.hypot(*d);t=((gx-a[0])*d[0]+(gy-a[1])*d[1])/l**2;c=np.clip(t,0,1);r=np.hypot(gx-a[0]-c*d[0],gy-a[1]-c*d[1]);e=a[2]+(b[2]-a[2])*c-r;m=e>E;E=np.where(m,e,E);S=np.where(m,acc+c*l+.35*r,S);acc+=l
    E=_blur(E+.0075*_noise(gx*26,gy*60,seed)+.0035*_noise(gx*70,gy*170,seed+1),1.);S=_blur(S+.008*_noise(gx*30,gy*30,seed+2),1.)
    F=Field();F.X,F.Y,F.h,F.E,F.S=X,Y,h,E,S;F.len=acc;F.at=lambda a,x,y:_samp(a,np.asarray(x,float),np.asarray(y,float),X[0],Y[0],h);return F
def final():
    """render script"""
    D.objects['茶水'].hide_render=True;F=field();return build([(1,end_front(F))])
