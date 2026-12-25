"""render script"""
import bpy,os,math,random
import numpy as np
from mathutils import Vector,Matrix,Euler,noise
O=bpy.data.objects;C=bpy.data.collections
TEX=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'tex','14')

def nodes(name):
    m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree;t.nodes.clear();return m,t
def nn(t,kind,ins=None,**kw):
    n=t.nodes.new(kind)
    for k,v in kw.items():setattr(n,k,v)
    for k,v in (ins or {}).items():
        if isinstance(v,bpy.types.NodeSocket):t.links.new(v,n.inputs[k])
        else:n.inputs[k].default_value=v
    return n
def M(t,op,a,b=0.,c=0.,clamp=False):return nn(t,'ShaderNodeMath',{0:a,1:b,2:c},operation=op,use_clamp=clamp).outputs[0]
def ramp(t,x,a,b,lo=0.,hi=1.):return nn(t,'ShaderNodeMapRange',{0:x,1:a,2:b,3:lo,4:hi},interpolation_type='SMOOTHSTEP').outputs[0]
def out(t,sh):nn(t,'ShaderNodeOutputMaterial',{0:sh})
def mix(t,f,a,b,mode='MIX'):return nn(t,'ShaderNodeMixRGB',{0:f,1:a,2:b},blend_type=mode).outputs[0]
def img(name,data=True):
    f=os.path.join(TEX,name);i=bpy.data.images.load(f,check_existing=True)
    if data:i.colorspace_settings.name='Non-Color'
    return i

def ss(a,b,x):
    u=np.clip((x-a)/(b-a),0,1);return u*u*(3-2*u)
def _lattice(seed,n=256):return np.random.default_rng(seed).random((n,n))
_LT={}
def vnoise(x,y,scale,seed=0,octaves=4,rough=.55):
    """render script"""
    r=np.zeros_like(x);a=1.;s=0.
    for o in range(octaves):
        k=seed*7+o
        if k not in _LT:_LT[k]=_lattice(k)
        L=_LT[k];u=x*scale*2**o+17.3*o;v=y*scale*2**o+5.1*o;i=np.floor(u).astype(int);j=np.floor(v).astype(int);fu=u-i;fv=v-j;fu=fu*fu*(3-2*fu);fv=fv*fv*(3-2*fv)
        g=lambda p,q:L[(j+q)%256,(i+p)%256]
        r+=a*((g(0,0)*(1-fu)+g(1,0)*fu)*(1-fv)+(g(0,1)*(1-fu)+g(1,1)*fu)*fv);s+=a;a*=rough
    return r/s
_DP={}
def disp(name,x,y,tile,step):
    """render script"""
    k=(name,step)
    if k not in _DP:
        i=img(name);w,h=i.size;a=np.empty(w*h*4,np.float32);i.pixels.foreach_get(a);a=a.reshape(h,w,4)[...,0];q=max(1,int(round(step/(tile/w))));q=2**int(round(math.log2(q)));a=a.reshape(h//q,q,w//q,q).mean((1,3));a=(a-a.mean())/(a.std()*4)+.5;_DP[k]=a
    a=_DP[k];h,w=a.shape;u=x/tile*w-.5;v=y/tile*h-.5;i=np.floor(u).astype(int);j=np.floor(v).astype(int);fu=u-i;fv=v-j;g=lambda p,q:a[(j+q)%h,(i+p)%w]
    return (g(0,0)*(1-fu)+g(1,0)*fu)*(1-fv)+(g(0,1)*(1-fu)+g(1,1)*fu)*fv
RUTS=((-1.05,.17,1.),(.66,.17,1.),(-1.50,.13,.55),(.20,.13,.55),(1.08,.10,.35))
def zones(x,y,z):
    """render script"""
    road=1-ss(1.95,2.45,np.abs(x));pack=np.zeros_like(x);sl=np.zeros_like(x);uu=np.zeros_like(x)
    for k,(c,w,d) in enumerate(RUTS):
        wob=.16*(vnoise(y*0+k*9.,y,.16,31+k,2)-.5)+.05*(vnoise(y*0+k*3.,y,.9,41+k,2)-.5);e=.05*(vnoise(x,y,3.,51,3)-.5);q=(np.abs(x-c-wob)+e)/w;brk=ss(.26,.5,vnoise(x,y,.55,61+k,3)+.45*d-.18)
        p=(1-ss(.8,1.12,q))*d**.5*brk;uu=np.where(p>pack,(x-c-wob)/w,uu);pack=np.maximum(pack,p);sl=np.maximum(sl,ss(.95,1.2,q)*(1-ss(1.35,2.1,q))*brk*(.45+.55*d))
    sl=np.clip(sl*(1-pack)*ss(.25,.6,vnoise(x,y,1.3,71,4))*1.35,0,1)
    gut=ss(1.7,2.2,np.abs(x))*(1-ss(4.35,4.9,np.abs(x)));sl=np.maximum(sl,gut*.75*ss(.35,.62,vnoise(x,y,.9,72,4)))
    wet=ss(.46,.62,vnoise(x,y,.75,81,5)+.10*pack+.05*sl)
    return road,pack*road,np.clip(sl,0,1),wet,uu
def _base():
    o=O['街面_近'];n=len(o.data.vertices);a=np.empty(n*3,np.float32);o.data.vertices.foreach_get('co',a);a=a.reshape(-1,3);o_=np.lexsort((np.round(a[:,0],3),np.round(a[:,1],3)));g=a[o_].reshape(721,357,3);return o,a,g[...,2]
def _bil(g,x,y):
    u=np.clip((x+8.9)/.05,0,355.999);v=np.clip((y+16.)/.05,0,719.999);i=u.astype(int);j=v.astype(int);fu=u-i;fv=v-j;return (g[j,i]*(1-fu)+g[j,i+1]*fu)*(1-fv)+(g[j+1,i]*(1-fu)+g[j+1,i+1]*fu)*fv
def height(g,gs,x,y,step):
    z0=_bil(g,x,y);zs=_bil(gs,x,y);road,p,sl,wet,uu=zones(x,y,z0)
    prof=.066+.014*(vnoise(x,y,.8,11,3)-.5)-.034*p+.017*sl+.005*ss(.3,.7,vnoise(x,y,4.,12,3))*(1-p)
    loose=(disp('snow_01_disp.jpg',x,y,2.,step)-.5)*.013+(disp('snow_02_disp.jpg',x+.7,y,2.6,step)-.5)*.012
    chunk=(disp('snow_03_disp.jpg',x,y,1.4,step)-.45)*.030
    tar=(disp('asphalt_snow_disp.jpg',x,y,2.,step)-.5)*.006
    d=loose*(1-p)*(1-.6*sl)+chunk*sl+tar*p
    if step<.012:d=d-.0045*p*_tread(uu,y)*ss(.4,.6,vnoise(x,y,1.1,91,3))
    near=np.exp(-(((x-1.42)/.30)**2+((y-1.72)/.34)**2)**2);h=np.where(road>0,prof*road+zs*(1-road),zs);h=h*(1-near)+.072*near+d*(1-.55*near)
    return np.maximum(h,.004+tar),p,sl,wet,uu
def _tread(u,y):
    v=np.abs(((y*21+np.abs(u)*1.5)%1)-.5)*2;return ss(.45,.62,v)*(1-ss(.9,1.,np.abs(u)))*(ss(.05,.10,np.abs(np.abs(u)-.33)))

def ground_material(wet=.5):
    if '真雪地' in bpy.data.materials:return bpy.data.materials['真雪地']
    m,t=nodes('真雪地');uv=nn(t,'ShaderNodeUVMap',uv_map='UVMap').outputs[0];P=nn(t,'ShaderNodeNewGeometry').outputs['Position'];A=nn(t,'ShaderNodeAttribute',attribute_name='rg');sp=nn(t,'ShaderNodeSeparateColor',{0:A.outputs['Color']});pk,sl,wt=sp.outputs
    ru=nn(t,'ShaderNodeAttribute',attribute_name='ru').outputs['Fac'];ob=nn(t,'ShaderNodeSeparateColor',{0:nn(t,'ShaderNodeObjectInfo').outputs['Color']}).outputs[0]
    pr=M(t,'MULTIPLY',nn(t,'ShaderNodeAttribute',attribute_name='pr').outputs['Fac'],ob);rm=M(t,'MULTIPLY',nn(t,'ShaderNodeAttribute',attribute_name='rm').outputs['Fac'],ob);pk=M(t,'MAXIMUM',pk,M(t,'MULTIPLY',pr,.74));wt=M(t,'ADD',wt,M(t,'MULTIPLY',pr,.35))
    def tx(n,s,data=True,off=0.):
        mp=nn(t,'ShaderNodeMapping',{'Vector':uv,'Scale':(s,s,s),'Location':(off,off*1.7,0)});return nn(t,'ShaderNodeTexImage',{0:mp.outputs[0]},image=img(n,data)).outputs[0]
    S1,S2,S3,S4=.5,.385,.715,.5
    ns=lambda s,d=5.,r=.6:nn(t,'ShaderNodeTexNoise',{'Vector':P,'Scale':s,'Detail':d,'Roughness':r}).outputs[0]
    big=ns(.9);mid=ns(5.);fin=ns(46.,4.);mic=ns(420.,2.)
    d1,d3,d4=tx('snow_01_disp.jpg',S1),tx('snow_03_disp.jpg',S3),tx('asphalt_snow_disp.jpg',S4)

    slm=ramp(t,M(t,'ADD',sl,M(t,'MULTIPLY',M(t,'SUBTRACT',d3,.5),.9)),.30,.62);pkm=ramp(t,M(t,'ADD',pk,M(t,'MULTIPLY',M(t,'SUBTRACT',fin,.5),.7)),.38,.62)
    bare=M(t,'MULTIPLY',pkm,ramp(t,M(t,'ADD',M(t,'ADD',M(t,'MULTIPLY',mid,.55),M(t,'MULTIPLY',big,.6)),M(t,'MULTIPLY',M(t,'SUBTRACT',d4,.5),.5)),.56,.66))
    wet_=M(t,'MULTIPLY',ramp(t,M(t,'ADD',wt,M(t,'MULTIPLY',M(t,'SUBTRACT',mid,.5),.9)),.95-.7*wet,1.15-.7*wet),M(t,'MAXIMUM',M(t,'MAXIMUM',bare,M(t,'MULTIPLY',pkm,.75)),M(t,'MULTIPLY',slm,.55)))

    loose=mix(t,ramp(t,big,.35,.65),tx('snow_01_diff.jpg',S1,False),tx('snow_02_diff.jpg',S2,False));loose=mix(t,1.,loose,(.86,.87,.90,1),'MULTIPLY')
    grime=M(t,'MULTIPLY',ramp(t,M(t,'ADD',M(t,'MULTIPLY',mid,.5),M(t,'MULTIPLY',big,.5)),.44,.66),.5);loose=mix(t,grime,loose,(.24,.22,.20,1));loose=mix(t,M(t,'MULTIPLY',ramp(t,fin,.66,.74),.55),loose,(.05,.045,.04,1))
    slc=mix(t,.72,tx('snow_03_diff.jpg',S3,False),(.30,.275,.25,1),'MULTIPLY');slc=mix(t,ramp(t,d3,.35,.8),mix(t,.7,slc,(.05,.045,.042,1)),slc)
    pack=mix(t,1.,tx('snow_01_diff.jpg',S1*1.7,False),(.40,.41,.43,1),'MULTIPLY');pack=mix(t,ramp(t,mid,.42,.62,0,.6),pack,(.07,.068,.068,1))
    tar=mix(t,1.,tx('asphalt_snow_diff.jpg',S4,False),(.30,.29,.29,1),'MULTIPLY')
    c=mix(t,pkm,loose,pack);c=mix(t,bare,c,tar);c=mix(t,M(t,'MULTIPLY',slm,.95),c,slc);c=mix(t,M(t,'MULTIPLY',wet_,.72),c,mix(t,1.,c,(.28,.28,.29,1),'MULTIPLY'))

    r=mix(t,pkm,(.82,)*3+(1,),nn(t,'ShaderNodeCombineColor',{0:M(t,'ADD',.36,M(t,'MULTIPLY',fin,.42))}).outputs[0]);r=nn(t,'ShaderNodeSeparateColor',{0:r}).outputs[0]
    r=M(t,'ADD',M(t,'MULTIPLY',r,M(t,'SUBTRACT',1.,slm)),M(t,'MULTIPLY',slm,.62));r=M(t,'ADD',M(t,'MULTIPLY',r,M(t,'SUBTRACT',1.,wet_)),M(t,'MULTIPLY',wet_,M(t,'ADD',.06,M(t,'MULTIPLY',fin,.18))))

    n1=tx('snow_01_nor.jpg',S1);n2=tx('snow_02_nor.jpg',S2);n3=tx('snow_03_nor.jpg',S3);n4=tx('asphalt_snow_nor.jpg',S4);nc=mix(t,ramp(t,big,.35,.65),n1,n2);nc=mix(t,bare,nc,n4);nc=mix(t,slm,nc,n3)
    nm=nn(t,'ShaderNodeNormalMap',{'Strength':M(t,'SUBTRACT',.85,M(t,'MULTIPLY',wet_,.60)),'Color':nc},uv_map='UVMap').outputs[0]
    y=nn(t,'ShaderNodeSeparateXYZ',{0:P}).outputs[1];au=M(t,'ABSOLUTE',ru);tv=M(t,'MULTIPLY',M(t,'ABSOLUTE',M(t,'SUBTRACT',M(t,'FLOORED_MODULO',M(t,'ADD',M(t,'MULTIPLY',y,21.),M(t,'MULTIPLY',au,1.5)),1.),.5)),2.)
    tread=M(t,'MULTIPLY',M(t,'MULTIPLY',ramp(t,tv,.45,.62),pkm),M(t,'MULTIPLY',ramp(t,ns(1.1,3.),.42,.6),ramp(t,au,.98,.88)))
    gr=ns(170.,3.,.7);h=M(t,'ADD',M(t,'ADD',M(t,'MULTIPLY',fin,.22),M(t,'ADD',M(t,'MULTIPLY',mic,.16),M(t,'MULTIPLY',gr,.34))),M(t,'MULTIPLY',tread,-.55));h=M(t,'MULTIPLY',h,M(t,'SUBTRACT',1.,M(t,'MULTIPLY',wet_,.85)))
    bp=nn(t,'ShaderNodeBump',{'Height':h,'Strength':.75,'Distance':.010,'Normal':nm}).outputs[0]
    b=nn(t,'ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':r,'Normal':bp,'Specular IOR Level':.35});ds=M(t,'MULTIPLY',M(t,'SUBTRACT',1.,M(t,'MAXIMUM',M(t,'MAXIMUM',bare,wet_),slm)),.35)
    t.links.new(M(t,'MULTIPLY',ds,2.2),b.inputs['Subsurface Weight']);b.inputs['Subsurface Radius'].default_value=(1.,1.15,1.4);b.inputs['Subsurface Scale'].default_value=.012
    out(t,b.outputs[0]);return m
def _attrs(me,x,y,p,sl,wet,uu):
    n=len(me.vertices);c=np.ones((n,4),np.float32);c[:,0],c[:,1],c[:,2]=p,sl,wet
    for k in('rg','ru'):
        if k in me.attributes:me.attributes.remove(me.attributes[k])
    me.attributes.new('rg','FLOAT_COLOR','POINT').data.foreach_set('color',c.ravel());me.attributes.new('ru','FLOAT','POINT').data.foreach_set('value',uu.astype(np.float32))
    if 'UVMap' not in me.uv_layers:me.uv_layers.new(name='UVMap')
    li=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',li);uv=np.stack([x[li],y[li]],1).astype(np.float32);me.uv_layers['UVMap'].data.foreach_set('uv',uv.ravel())
def grid_mesh(name,X,Y,Zz,mat,smooth=True):
    ny,nx=X.shape;me=bpy.data.meshes.new(name);n=nx*ny;f=(nx-1)*(ny-1);me.vertices.add(n);me.vertices.foreach_set('co',np.stack([X,Y,Zz],-1).astype(np.float32).ravel());me.loops.add(f*4);me.polygons.add(f)
    a=(np.arange(ny-1)[:,None]*nx+np.arange(nx-1)[None]).ravel();me.loops.foreach_set('vertex_index',np.stack([a,a+1,a+nx+1,a+nx],1).astype(np.int32).ravel());me.polygons.foreach_set('loop_start',(np.arange(f)*4).astype(np.int32));me.update(calc_edges=True);me.polygons.foreach_set('use_smooth',np.full(f,smooth));me.materials.append(mat);return me
AREA=(-4.55,-8.,5.5,13.)
def real_ground(detail=(.3,.4,2.4,3.4),wet=.5,crumbs=9000,step=.03,fine=.008):
    if '真地面' in O:return O['真地面']
    mat=ground_material(wet);o,a,g=_base();gs=g.copy();rs=np.abs(np.linspace(-8.9,8.9,357))<4.5
    for _ in range(4):
        b=gs.copy();b[1:-1,1:-1]=(gs[1:-1,1:-1]*2+gs[:-2,1:-1]+gs[2:,1:-1]+gs[1:-1,:-2]+gs[1:-1,2:])/6;gs=np.where(rs[None],b,gs)
    for q in O:
        if q.type=='MESH' and q.name.startswith('街面'):
            me=q.data;n=len(me.vertices);v=np.empty(n*3,np.float32);me.vertices.foreach_get('co',v);v=v.reshape(-1,3);mw=np.array(q.matrix_world);w=v@mw[:3,:3].T+mw[:3,3];_,p,sl,we,uu=zones(w[:,0],w[:,1],w[:,2]);_attrs(me,w[:,0],w[:,1],p,sl,we,uu)
            for i in range(len(me.materials)):me.materials[i]=mat
    x0,y0,x1,y1=AREA
    def axis(a0,a1,d0,d1):
        if d0 is None:return np.arange(a0,a1+step/2,step)
        return np.concatenate([np.arange(a0,d0,step),np.arange(d0,d1,fine),np.arange(d1,a1+step/2,step)])
    dx=(detail[0],detail[2]) if detail else(None,None);dy=(detail[1],detail[3]) if detail else(None,None);xs,ys=axis(x0,x1,*dx),axis(y0,y1,*dy);X,Y=np.meshgrid(xs,ys)
    H,p,sl,we,uu=height(g,gs,X,Y,.03)
    if detail:
        i0,i1=np.searchsorted(xs,dx);j0,j1=np.searchsorted(ys,dy);k=np.s_[j0:j1,i0:i1];h2=height(g,gs,X[k],Y[k],fine)[0];ed=np.minimum(np.minimum(X[k]-dx[0],dx[1]-X[k]),np.minimum(Y[k]-dy[0],dy[1]-Y[k]));w=ss(0,.15,ed);H[k]=H[k]*(1-w)+h2*w
    zb=_bil(g,X,Y);ed=np.minimum(np.minimum(X-x0,x1-X),np.minimum(Y-y0,y1-Y));w=ss(0,.5,ed);H=H*w+zb*(1-w)
    me=grid_mesh('真地面',X,Y,H,mat);_attrs(me,X.ravel(),Y.ravel(),p.ravel(),sl.ravel(),we.ravel(),uu.ravel());globals().__setitem__('_GH',(xs,ys,H));G=O.new('真地面',me);bpy.context.scene.collection.objects.link(G)
    ins=(a[:,0]>x0+.06)&(a[:,0]<x1-.06)&(a[:,1]>y0+.06)&(a[:,1]<y1-.06);a[ins,2]=-.35;o.data.vertices.foreach_set('co',a.ravel());o.data.update()
    if crumbs:_crumbs(crumbs,g,gs)
    bpy.context.view_layer.update();return G
def _crumbs(n,g,gs,seed=14):
    """render script"""
    import bmesh
    r=np.random.default_rng(seed);x=r.uniform(-2.6,2.6,n*8);y=r.uniform(-7.5,12.5,n*8);_,p,sl,we,uu=zones(x,y,x*0);d=np.exp(-(((x-1.4)/1.3)**2+((y-1.8)/2.6)**2));keep=r.random(n*8)<(.03+.75*sl+.12*p)*(.25+.75*d);x,y,sl=x[keep][:n],y[keep][:n],sl[keep][:n];n=len(x)
    H=height(g,gs,x,y,.03)[0];bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1);V=np.array([v.co for v in bm.verts]);F=np.array([[v.index for v in f.verts] for f in bm.faces]);bm.free();k=len(V)
    s=(.0025+.022*r.random(n)**4.5*(.4+sl))[:,None,None]*np.stack([r.uniform(.6,1.4,n),r.uniform(.6,1.4,n),r.uniform(.4,.9,n)],1)[:,None,:];v=V[None]*s*r.uniform(.62,1.25,(n,k,1));a=r.uniform(0,6.28,n);c,q=np.cos(a),np.sin(a);v=np.stack([v[...,0]*c[:,None]-v[...,1]*q[:,None],v[...,0]*q[:,None]+v[...,1]*c[:,None],v[...,2]],-1);v+=np.stack([x,y,H+s[:,0,2]*.25],1)[:,None]
    me=bpy.data.meshes.new('碎冰碴');f=(F[None]+(np.arange(n)*k)[:,None,None]).reshape(-1,3);me.vertices.add(n*k);me.vertices.foreach_set('co',v.astype(np.float32).ravel());me.loops.add(f.size);me.polygons.add(len(f));me.loops.foreach_set('vertex_index',f.astype(np.int32).ravel());me.polygons.foreach_set('loop_start',(np.arange(len(f))*3).astype(np.int32));me.update(calc_edges=True)
    m,t=nodes('碎冰碴');rn=nn(t,'ShaderNodeNewGeometry').outputs['Random Per Island'];col=mix(t,ramp(t,rn,.2,.8),(.10,.095,.09,1),(.55,.57,.6,1));b=nn(t,'ShaderNodeBsdfPrincipled',{'Base Color':col,'Roughness':M(t,'ADD',.12,M(t,'MULTIPLY',rn,.5))});tl=nn(t,'ShaderNodeBsdfTranslucent',{0:col});out(t,nn(t,'ShaderNodeMixShader',{0:.3,1:b.outputs[0],2:tl.outputs[0]}).outputs[0]);me.materials.append(m)
    o=O.new('碎冰碴',me);bpy.context.scene.collection.objects.link(o);return o

_GH=None;_PRESSED=[]
def _ground_h(x,y):
    """render script"""
    xs,ys,H=_GH;i=np.clip(np.searchsorted(xs,x)-1,0,len(xs)-2);j=np.clip(np.searchsorted(ys,y)-1,0,len(ys)-2);u=np.clip((x-xs[i])/(xs[i+1]-xs[i]),0,1);v=np.clip((y-ys[j])/(ys[j+1]-ys[j]),0,1)
    return (H[j,i]*(1-u)+H[j,i+1]*u)*(1-v)+(H[j+1,i]*(1-u)+H[j+1,i+1]*u)*v
def _sink(x,y,mask,by=.07):
    """render script"""
    o=O.get('真地面')
    if not o:return
    xs,ys,H=_GH;me=o.data;n=len(me.vertices);z=np.empty(n*3,np.float32);me.vertices.foreach_get('co',z);z=z.reshape(-1,3);nx=len(xs);i=np.abs(xs[None]-x[mask][:,None]).argmin(1) if mask.sum()<4e4 else np.searchsorted(xs,x[mask]);j=np.searchsorted(ys,y[mask]);j=np.clip(j,1,len(ys)-1);j=np.where(np.abs(ys[j-1]-y[mask])<np.abs(ys[j]-y[mask]),j-1,j)
    ok=(np.abs(xs[i]-x[mask])<.009+.5*np.gradient(xs)[i]*0+.007)&(np.abs(ys[j]-y[mask])<.016);k=np.unique(j[ok]*nx+i[ok]);z[k,2]=np.minimum(z[k,2],H.ravel()[k]-by);me.vertices.foreach_set('co',z.ravel());me.update()
def level(points,r=.30):
    """render script"""
    if _GH is None or '真地面' not in O:return
    xs,ys,H=_GH;o=O['真地面'];me=o.data
    if not _LV:
        _LV['H']=H.copy();_LV['w']=np.zeros_like(H);xu=np.arange(xs[0],xs[-1],.05);yu=np.arange(ys[0],ys[-1],.05);G=_ground_h(*np.meshgrid(xu,yu))
        for _ in range(26):Q=np.pad(G,1,'edge');G=(Q[:-2,1:-1]+Q[2:,1:-1]+Q[1:-1,:-2]+Q[1:-1,2:]+4*Q[1:-1,1:-1])/8
        iu=np.clip(np.interp(xs,xu,np.arange(len(xu))),0,len(xu)-1.001);ju=np.clip(np.interp(ys,yu,np.arange(len(yu))),0,len(yu)-1.001);a=iu.astype(int);b=ju.astype(int);fa=(iu-a)[None];fb=(ju-b)[:,None];g=lambda p,q:G[b+q][:,a+p]
        X,Y=np.meshgrid(xs,ys);_LV['S']=np.maximum(((g(0,0)*(1-fa)+g(1,0)*fa)*(1-fb)+(g(0,1)*(1-fa)+g(1,1)*fa)*fb),.052)+.006*(vnoise(X,Y,2.3,78,2)-.5)+.0030*(vnoise(X,Y,26.,79,3)-.5)+.009*(disp('snow_02_disp.jpg',X,Y,2.6,.03)-.5)+.008*(disp('snow_01_disp.jpg',X,Y,2.,.008)-.5)
    w=_LV['w'];X0=0
    for x,y in points:
        i0,i1=np.searchsorted(xs,(x-r*1.5,x+r*1.5));j0,j1=np.searchsorted(ys,(y-r*1.5,y+r*1.5));A,B=np.meshgrid(xs[i0:i1],ys[j0:j1]);d=np.hypot(A-x,B-y)+.10*(vnoise(A,B,4.,77,3)-.5);w[j0:j1,i0:i1]=np.maximum(w[j0:j1,i0:i1],.94*(1-ss(r*.85,r*1.35,d)))
    bank=1-ss(.13,.22,_LV['H']);k=w*bank;H[:]=_LV['H']*(1-k)+_LV['S']*k;n=H.size;c=np.empty(n*3,np.float32);me.vertices.foreach_get('co',c);c=c.reshape(-1,3);z=c[:,2];sunk=z<_LV.get('last',_LV['H']).ravel()-.02;z[~sunk]=H.ravel()[~sunk];me.vertices.foreach_set('co',c.ravel());_LV['last']=H.copy()
    a=np.empty(n*4,np.float32);me.attributes['rg'].data.foreach_get('color',a);a=a.reshape(-1,4)
    if 'rg' not in _LV:_LV['rg']=a.copy()
    a[:,:3]=_LV['rg'][:,:3]*(1-k.ravel()[:,None]*np.array([.97,.95,.9]));me.attributes['rg'].data.foreach_set('color',a.ravel().astype(np.float32));me.update();bpy.context.view_layer.update()
_LV={}
def _zones_at(X,Y,H):
    """render script"""
    z=list(zones(X,Y,H))
    if _LV:
        xs,ys,_=_GH;i=np.clip(np.searchsorted(xs,X),0,len(xs)-1);j=np.clip(np.searchsorted(ys,Y),0,len(ys)-1);k=_LV['w'][j,i];z[1]=z[1]*(1-.97*k);z[2]=z[2]*(1-.95*k);z[3]=z[3]*(1-.9*k)
    return z
def _boot(s,t,size,kind):
    """render script"""
    q=np.clip(t/size,-.5,.5);k=.88 if kind=='sneaker' else 1.;w=size*k*(.092*np.exp(-(np.abs(q+.37)/.165)**2.6)+.128*np.exp(-(np.abs(q-.20)/.255)**2.4)+.064);cx=size*(.034*np.sin((q+.12)*3.3)-.012);r=w-np.abs(s-cx);ends=.5*size-np.abs(t);c=.13*size
    d=np.where((r<c)&(ends<c),c-np.hypot(np.clip(c-r,0,None),np.clip(c-ends,0,None)),np.minimum(r,ends));u=(s-cx)/np.maximum(w,1e-3);au=np.abs(u);arch=ss(-.235,-.205,q)*(1-ss(-.10,-.05,q))
    if kind=='sneaker':lug=ss(.35,.6,np.abs(((t*88+2.2*np.sin(s*150))%1)-.5)*2)
    else:
        bar=ss(.34,.50,np.abs(((t*30+.55*au*np.sign(q+.15))%1)-.5)*2);lug=bar*ss(.04,.10,np.abs(au-.30))*ss(.0,.012,d)
    dep=1.-.50*arch+.10*np.exp(-((q+.38)/.10)**2)+.08*np.exp(-((q-.30)/.12)**2);return d,np.clip(lug*(1-arch),0,1),dep
def _patch(name,X,Y,d,relief,depth,skirt=.075,rim=.010,seed=1,frames=None,static=False,fall=None,dep=None):
    """render script"""
    H=_ground_h(X,Y);ins=ss(-.002,.0045,d);floor=(H*ins).sum()/max(ins.sum(),1e-6);dp=min(depth,max(.006,floor-.012));dfac=1. if dep is None else dep;n1=vnoise(X,Y,38.,seed+200,3);n2=vnoise(X,Y,9.,seed+230,3);o_=np.clip(-d,0,None)
    prs=floor-dp*dfac+.18*(H-floor)+.0058*relief+.0016*(n1-.5);cr=ss(.36,.62,n2);ridge=rim*((.22+1.1*cr*(.5+n1))*np.exp(-(np.maximum(o_-.004,0)/.0085)**1.5)+.22*np.exp(-(o_/.028)**2));P1=prs*ins+(H+ridge)*(1-ins);P1=np.where(d<-(skirt-.004),H,P1);z0=H+.0001+.0006*ss(-skirt,-skirt+.03,d);z1=P1+.0007
    if fall is not None:z1=z0+(z1-z0)*fall
    ny,nx=X.shape;ox,oy=float(X.mean()),float(Y.mean());oz=float(np.median(H));me=grid_mesh(name,X-ox,Y-oy,z0-oz,ground_material());Hx=X.ravel();Hy=Y.ravel()
    _,p,sl,we,uu=_zones_at(X,Y,H);_attrs(me,Hx,Hy,p.ravel(),sl.ravel(),we.ravel(),uu.ravel());me.attributes.new('pr','FLOAT','POINT').data.foreach_set('value',(ins*(1-.45*relief)*(fall if fall is not None else 1)).astype(np.float32).ravel());me.attributes.new('rm','FLOAT','POINT').data.foreach_set('value',np.clip(ridge/rim,0,1).astype(np.float32).ravel())
    import bmesh
    bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table();far=(d.ravel()<-skirt);bmesh.ops.delete(bm,geom=[bm.verts[i] for i in np.nonzero(far)[0]],context='VERTS');keep=~far;bm.to_mesh(me);bm.free()
    o=O.new(name,me);bpy.context.scene.collection.objects.link(o);o.location=(ox,oy,oz);o.shape_key_add(name='Basis');k=o.shape_key_add(name='press');k.data.foreach_set('co',np.stack([X-ox,Y-oy,z1-oz],-1).reshape(-1,3)[keep].astype(np.float32).ravel())
    if static or not frames or frames[1]<=1:k.value=1;o.color=(1,1,1,1)
    else:
        import st139 as S
        for f,v in((frames[0],0.),(frames[1],1.)):k.value=v;k.keyframe_insert('value',frame=f);o.color=(v,1,1,1);o.keyframe_insert('color',frame=f)
        S.linear(o);S.linear(me.shape_keys)
    return o,d
def footprint(x,y,yaw,size=.31,kind='boot',frame=1,seed=1,depth=None,smear=0.):
    """render script"""
    st=.0045;a=np.arange(-.150,.1501,st);b=np.arange(-size/2-.080-smear,size/2+.081,st);A,B=np.meshgrid(a,b);c,s=math.cos(yaw),math.sin(yaw);X=x+A*c-B*s;Y=y+A*s+B*c;A=A*(1 if seed%2 else -1)
    d,l,dep=_boot(A,B,size,kind)
    if smear:
        for q in np.linspace(.15,1,8):d2,_,p2=_boot(A,B+smear*q,size,kind);l=np.where(d2>d,l*.2,l);dep=np.where(d2>d,.75-.35*q,dep);d=np.maximum(d,d2)
    o,d=_patch(f'foot_{seed}',X,Y,d,l,depth or(.034 if kind=='boot' else .024),seed=seed%40,rim=.011 if kind=='boot' else .008,frames=(frame,frame+3),dep=dep);_PRESSED.append((X,Y,d));return o
def commit():
    """render script"""
    if not _PRESSED:return
    xs,ys,_=_GH;gx,gy=[],[]
    for X,Y,d in _PRESSED:
        x0,x1,y0,y1=X.min(),X.max(),Y.min(),Y.max();i=np.nonzero((xs>=x0)&(xs<=x1))[0];j=np.nonzero((ys>=y0)&(ys<=y1))[0]
        if not len(i) or not len(j):continue
        A,B=np.meshgrid(xs[i],ys[j]);m=d>-.024;px,py=X[m],Y[m]
        cu=np.round(px/.008).astype(int);cv=np.round(py/.008).astype(int);cell=set()
        for a in(-1,0,1):
            for b in(-1,0,1):cell|=set(zip((cu+a).tolist(),(cv+b).tolist()))
        for u,v in zip(A.ravel(),B.ravel()):
            if (int(round(u/.008)),int(round(v/.008))) in cell:gx.append(u);gy.append(v)
    _PRESSED.clear();gx,gy=np.array(gx),np.array(gy)
    if len(gx):_sink(gx,gy,np.ones(len(gx),bool))
    bpy.context.view_layer.update()
def drag(path,width,f0,f1,depth=.035,wetfloor=True,seed=3,seglen=.24):
    """render script"""
    P=[Vector(p) for p in path];pts=[]
    for i in range(len(P)-1):
        a,b,c,e=P[max(0,i-1)],P[i],P[i+1],P[min(len(P)-1,i+2)];n=max(2,int((c-b).length/.012))
        for j in range(n):u=j/n;pts.append(.5*((2*b)+(c-a)*u+(2*a-5*b+4*c-e)*u*u+(3*b-a-3*c+e)*u**3))
    pts.append(P[-1]);pts=np.array(pts);sg=np.r_[0,np.cumsum(np.hypot(*np.diff(pts,axis=0).T))];L=sg[-1];ns=max(1,int(round(L/seglen)));res=[];half=width/2
    s=np.linspace(0,L,ns*24+1);cx=np.interp(s,sg,pts[:,0]);cy=np.interp(s,sg,pts[:,1]);tx=np.gradient(cx);ty=np.gradient(cy);q=np.hypot(tx,ty);tx/=q;ty/=q;v=np.arange(-half-.08,half+.081,.009)
    for k in range(ns):
        i=np.arange(k*24,k*24+25);Sg,V=np.meshgrid(s[i],v,indexing='ij');X=cx[i][:,None]-ty[i][:,None]*V;Y=cy[i][:,None]+tx[i][:,None]*V;w=half*(.86+.34*(vnoise(Sg,Sg*0,3.,seed+300,3)))
        d=w-np.abs(V);end=np.minimum(Sg,L-Sg);d=np.where(end<half*.7,np.minimum(d,half*.7-np.hypot(np.clip(half*.7-end,0,None),np.clip(half*.7-(w-np.abs(V)),0,None))),d);gro=ss(.35,.7,vnoise(V,Sg*.06,26.,seed+310,2))*ss(0,.02,d)
        f=f0+(f1-f0)*k/ns;o,d=_patch(f'drag_{seed}_{k}',X,Y,d,gro,depth,rim=.022,seed=seed+k%5,frames=(f,f+max(2,(f1-f0)/ns*1.3)));_PRESSED.append((X,Y,d));res.append(o)
    commit();return res
def orange_stain(level=1.,center=(1.45,2.0),r=.75,seed=4):
    """render script"""
    import st139 as S
    x=np.arange(center[0]-r*1.25,center[0]+r*1.25,.018);y=np.arange(center[1]-r*1.9,center[1]+r*1.9,.018);X,Y=np.meshgrid(x,y);Zz=_ground_h(X,Y) if _GH else np.array([[S.ground(u,w,1.) for u in x] for w in y]);mat=orange_material(center,r);me=grid_mesh('ORANGE_SNOW',X,Y,Zz+.0014,mat);_attrs(me,X.ravel(),Y.ravel(),*(q.ravel() for q in zones(X,Y,Zz)[1:]))
    o=O.new('ORANGE_SNOW',me);bpy.context.scene.collection.objects.link(o);o.color=(1,1,1,level);o.visible_shadow=False;return o
def orange_material(center,r):
    m=ground_material().copy();m.name='雪_橙';t=m.node_tree;b=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED');ou=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL');cl=b.inputs['Base Color'].links[0].from_socket;rg=b.inputs['Roughness'].links[0].from_socket
    P=nn(t,'ShaderNodeNewGeometry').outputs['Position'];d=nn(t,'ShaderNodeVectorMath',{0:nn(t,'ShaderNodeMapping',{'Vector':P,'Location':(-center[0]/(r*1.0),-center[1]/(r*1.55),0),'Scale':(1/(r*1.0),1/(r*1.55),0)}).outputs[0]},operation='LENGTH').outputs['Value'];N=lambda s,q=5.:nn(t,'ShaderNodeTexNoise',{'Vector':P,'Scale':s,'Detail':q,'Roughness':.62}).outputs[0]
    fall_=M(t,'SUBTRACT',M(t,'ADD',M(t,'SUBTRACT',1.,d),M(t,'MULTIPLY',M(t,'SUBTRACT',N(3.2),.5),1.5)),.0);core=ramp(t,fall_,.45,.95);mist=M(t,'MULTIPLY',ramp(t,fall_,.02,.65),ramp(t,N(95.,3.),.40,.66))
    vo=nn(t,'ShaderNodeTexVoronoi',{'Vector':P,'Scale':46.}).outputs['Distance'];drop=M(t,'MULTIPLY',ramp(t,vo,.23,.12),M(t,'MULTIPLY',ramp(t,fall_,-.05,.5),ramp(t,N(17.),.5,.62)));a=M(t,'MAXIMUM',M(t,'MULTIPLY',core,.80),M(t,'MAXIMUM',M(t,'MULTIPLY',mist,.62),M(t,'MULTIPLY',drop,.9)))
    a=M(t,'MULTIPLY',M(t,'MULTIPLY',a,ramp(t,d,1.25,1.0)),nn(t,'ShaderNodeObjectInfo').outputs['Alpha']);col=mix(t,1.,cl,(1.,.36,.055,1),'MULTIPLY');col=mix(t,M(t,'MULTIPLY',core,.45),col,(.33,.075,.006,1));t.links.new(col,b.inputs['Base Color']);t.links.new(M(t,'MULTIPLY',rg,M(t,'SUBTRACT',1.,M(t,'MULTIPLY',core,.6))),b.inputs['Roughness'])
    t.links.new(nn(t,'ShaderNodeMixShader',{0:a,1:nn(t,'ShaderNodeBsdfTransparent').outputs[0],2:b.outputs[0]}).outputs[0],ou.inputs[0]);return m

def _gn_ballistic():
    if '真_弹道' in bpy.data.node_groups:return bpy.data.node_groups['真_弹道']
    t=bpy.data.node_groups.new('真_弹道','GeometryNodeTree');t.is_modifier=True
    t.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');t.interface.new_socket('粒',in_out='INPUT',socket_type='NodeSocketObject');t.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    I=nn(t,'NodeGroupInput');A=lambda n,k='FLOAT':nn(t,'GeometryNodeInputNamedAttribute',{'Name':n},data_type=k).outputs['Attribute'];V=lambda op,a,i,b:nn(t,'ShaderNodeVectorMath',{0:a,i:b},operation=op).outputs[0]
    rel=M(t,'SUBTRACT',nn(t,'GeometryNodeInputSceneTime').outputs['Seconds'],A('t0'));life=A('life');live=M(t,'MULTIPLY',M(t,'GREATER_THAN',rel,0.),M(t,'LESS_THAN',rel,life));fly=M(t,'MAXIMUM',M(t,'MINIMUM',rel,A('land')),0.)
    v=A('v','FLOAT_VECTOR');g=nn(t,'ShaderNodeCombineXYZ',{2:-9.81}).outputs[0];p=nn(t,'GeometryNodeInputPosition').outputs[0];pos=V('ADD',V('ADD',p,1,V('SCALE',v,'Scale',fly)),1,V('SCALE',g,'Scale',M(t,'MULTIPLY',M(t,'MULTIPLY',fly,fly),.5)))
    rot=nn(t,'FunctionNodeEulerToRotation',{0:V('ADD',A('sp','FLOAT_VECTOR'),1,V('SCALE',A('w','FLOAT_VECTOR'),'Scale',fly))}).outputs[0];sz=M(t,'MULTIPLY',A('size'),M(t,'MAXIMUM',live,.001));geo=nn(t,'GeometryNodeSetPosition',{'Geometry':I.outputs[0],'Position':pos}).outputs[0]
    ins=nn(t,'GeometryNodeInstanceOnPoints',{'Points':geo,'Instance':nn(t,'GeometryNodeObjectInfo',{0:I.outputs[1]}).outputs['Geometry'],'Rotation':rot,'Scale':nn(t,'ShaderNodeCombineXYZ',{0:sz,1:sz,2:M(t,'MULTIPLY',sz,A('st'))}).outputs[0]}).outputs[0];nn(t,'NodeGroupOutput',{0:ins});return t
def _grain():
    if '真_冰粒' in O:return O['真_冰粒']
    import bmesh
    m,t=nodes('真_冰粒');d=nn(t,'ShaderNodeBsdfDiffuse',{0:(.80,.84,.90,1)});tl=nn(t,'ShaderNodeBsdfTranslucent',{0:(.84,.88,.94,1)});g=nn(t,'ShaderNodeBsdfAnisotropic',{0:(1,1,1,1),'Roughness':.16});out(t,nn(t,'ShaderNodeMixShader',{0:.2,1:nn(t,'ShaderNodeMixShader',{0:.5,1:d.outputs[0],2:tl.outputs[0]}).outputs[0],2:g.outputs[0]}).outputs[0])
    bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1);r=random.Random(1)
    for v in bm.verts:v.co*=r.uniform(.55,1.35)
    me=bpy.data.meshes.new('真_冰粒');bm.to_mesh(me);bm.free();me.materials.append(m);o=O.new('真_冰粒',me);bpy.context.scene.collection.objects.link(o);o.hide_render=True;o.location=(0,0,-20);return o
def grains(name,P,shadow=True):
    """render script"""
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(q['p']) for q in P],[],[])
    for k,d in(('t0',0),('life',1),('land',None),('size',.01),('st',1)):me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',[float(q.get(k,q.get('life',1) if d is None else d)) for q in P])
    for k in('v','sp','w'):me.attributes.new(k,'FLOAT_VECTOR','POINT').data.foreach_set('vector',[float(x) for q in P for x in q.get(k,(0,0,0))])
    o=O.new(name,me);bpy.context.scene.collection.objects.link(o);m=o.modifiers.new('弹道','NODES');g=_gn_ballistic();m.node_group=g;sid=[i.identifier for i in g.interface.items_tree if i.name=='粒'][0]
    try:m[sid]=_grain()
    except Exception:getattr(m.properties.inputs,sid).value=_grain()
    o.visible_shadow=shadow;return o
def _keyvis(o,pairs):
    for f,h in pairs:o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
    import st139 as S
    for c in S.curves(o):
        if c.data_path=='hide_render':
            for k in c.keyframe_points:k.interpolation='CONSTANT'
def _lin(o):
    import st139 as S
    for c in S.curves(o):
        if c.data_path!='hide_render':
            for k in c.keyframe_points:k.interpolation='LINEAR'

def ice_material():
    if '真_清冰' in bpy.data.materials:return bpy.data.materials['真_清冰']
    m,t=nodes('真_清冰');P=nn(t,'ShaderNodeNewGeometry').outputs['Position'];n1=nn(t,'ShaderNodeTexNoise',{'Vector':P,'Scale':38.,'Detail':4.}).outputs[0];n2=nn(t,'ShaderNodeTexNoise',{'Vector':P,'Scale':13.,'Detail':6.}).outputs[0]
    gl=nn(t,'ShaderNodeBsdfGlass',{0:(.95,.985,1,1),'Roughness':.015,'IOR':1.31,'Normal':nn(t,'ShaderNodeBump',{'Height':n1,'Strength':.25,'Distance':.004}).outputs[0]})
    milk=nn(t,'ShaderNodeMixShader',{0:.6,1:nn(t,'ShaderNodeBsdfDiffuse',{0:(.72,.80,.88,1)}).outputs[0],2:nn(t,'ShaderNodeBsdfTranslucent',{0:(.8,.87,.95,1)}).outputs[0]});a=nn(t,'ShaderNodeMixShader',{0:ramp(t,n2,.58,.80,.02,.42),1:gl.outputs[0],2:milk.outputs[0]})
    out(t,nn(t,'ShaderNodeMixShader',{0:nn(t,'ShaderNodeLightPath').outputs['Is Shadow Ray'],1:a.outputs[0],2:nn(t,'ShaderNodeBsdfTransparent',{0:(.92,.96,1,1)}).outputs[0]}).outputs[0]);return m
def _ice_h(x,y):
    """render script"""
    e=np.sqrt((x/.17)**2+((y+.05)/.27)**2);e=e+.22*(vnoise(x+3,y+3,13.,401,3)-.5);b=np.clip(1-np.clip(e,0,2)**3.2,0,1);body=np.exp(-(np.abs(x)/.058)**2.6)*np.where((y>-.17)&(y<.15),1.,np.exp(-((np.abs(y+.01)-.16)/.045)**2))
    return b*(.030+.052*body+.024*(vnoise(x+5,y+5,17.,411,3)-.45)+.010*(vnoise(x+5,y+5,48.,421,2)-.5))
def _solid(nx,ny,x0,x1,y0,y1,cut=.0008):
    """render script"""
    X,Y=np.meshgrid(np.linspace(x0,x1,nx),np.linspace(y0,y1,ny));H=np.maximum(_ice_h(X,Y),0);n=nx*ny;V=np.concatenate([np.stack([X,Y,H],-1).reshape(-1,3),np.stack([X,Y,H*0-.004],-1).reshape(-1,3)]);F=[];h=H.ravel()
    for j in range(ny-1):
        for i in range(nx-1):
            a=j*nx+i;q=(a,a+1,a+nx+1,a+nx)
            if max(h[k] for k in q)>cut:F.append(q);F.append(tuple(n+k for k in reversed(q)))
    E={(a,b) for f in F for a,b in zip(f,f[1:]+f[:1])};F+=[(b,a,a+n,b+n) for a,b in E if a<n and b<n and (b,a) not in E];u=sorted({k for f in F for k in f});ix={k:i for i,k in enumerate(u)};return V[u],[tuple(ix[k] for k in f) for f in F]
STEPS=((0,.02),(.10,.10),(.16,.24),(.28,.30),(.34,.47),(.46,.52),(.52,.69),(.66,.73),(.72,.88),(.86,.92),(1.,1.))
def ice_torch(root,frames=(100,290),hit=None,bubbles=1500,icicles=26,seed=21):
    """render script"""
    import st139 as S
    sc=bpy.context.scene;sc.cycles.transmission_bounces=max(6,sc.cycles.transmission_bounces);sc.cycles.max_bounces=max(8,sc.cycles.max_bounces);bpy.context.view_layer.update();mw=root.matrix_world;L=mw.translation.copy();yaw=mw.to_euler().z;f0,f1=frames;q=random.Random(seed)
    gz=min(S.ground(L.x+a,L.y+b,L.z-.032) or L.z-.035 for a in(-.05,0,.05) for b in(-.12,0,.12));gz=max(gz,L.z-.045);B=Matrix.Translation((L.x,L.y,gz-.003))@Matrix.Rotation(yaw,4,'Z');top=L.z+.030-gz;k0=min(1.45,max(.8,(top+.012)/.088))
    V,F=_solid(88,120,-.22,.22,-.36,.27);ice=S.mesh('手电_冰壳',V,F,ice_material(),True);ice.matrix_world=B
    def lev(f):
        if f1<=f0:return 1.
        u=max(0,min(1,(f-f0)/(f1-f0)))
        for (a,x),(b,y) in zip(STEPS,STEPS[1:]):
            if u<=b:w=(u-a)/(b-a);return x+(y-x)*w*w*(3-2*w)
        return 1.
    fr=range(int(f0),int(f1)+1,2) if f1>f0 else (1,)
    for f in fr:k=lev(f);w=.62+.38*min(1,k*1.35);ice.scale=(w,w,k*k0);ice.keyframe_insert('scale',frame=f)
    _lin(ice)
    VV,FF=[],[];
    for i in range(icicles):
        y=q.uniform(-.13,.13);sd=q.choice((-1,1));rad=.027 if y<-.07 else .019;a=q.uniform(-.15,.75);x=sd*rad*math.cos(a);z=L.z-gz-rad*math.sin(a);ln=min(z-.002,q.uniform(.012,.034));r0=q.uniform(.0016,.0038);b=len(VV);n=8;lvl=5
        for j in range(lvl+1):
            u=j/lvl;rr=r0*(1.25*(1-u)**.7+.18)*(1+.22*math.sin(j*2.3+i))
            for m in range(n):t=6.283*m/n;VV.append((x+sd*.004*u+rr*math.cos(t),y+rr*math.sin(t),z-ln*u))
        FF+=[(b+j*n+m,b+j*n+(m+1)%n,b+(j+1)*n+(m+1)%n,b+(j+1)*n+m) for j in range(lvl) for m in range(n)];FF+=[tuple(b+m for m in range(n)),tuple(b+lvl*n+m for m in reversed(range(n)))]
    dr=S.mesh('手电_冰挂',VV,FF,ice_material(),True);dr.matrix_world=B;dr.scale=(1,1,1)
    if f1>f0:
        zt=L.z-gz;dr.shape_key_add(name='Basis');k=dr.shape_key_add(name='短');k.data.foreach_set('co',[c for i,v in enumerate(VV) for c in (v[0]*.98,v[1],VV[(i//48)*48][2]-.001+(v[2]-VV[(i//48)*48][2])*.05)])
        for f,v in((f0,1.),(f0+(f1-f0)*.7,0.)):k.value=v;k.keyframe_insert('value',frame=f)
        S.linear(dr.data.shape_keys)
    P=[];end=(hit or 100000)/30
    for i in range(bubbles*3):
        if len(P)>=bubbles:break
        if i%3:t=q.uniform(0,.17);x,y=q.gauss(0,.016+.30*t),-.145-t
        else:x,y=q.gauss(0,.07),q.gauss(-.05,.11)
        h=float(_ice_h(np.array([x]),np.array([y]))[0])*k0
        if h<.010 or(abs(x)<.034 and -.15<y<.14):continue
        z=q.uniform(.06,.92)*h;ff=next((f for f in fr if lev(f)*h>z+.002),None)
        if ff is None:continue
        p=B@Vector((x,y,z));P.append(dict(p=p,t0=(ff if f1>f0 else -30)/30,life=9999 if not hit else max(.01,end-(ff if f1>f0 else -30)/30),land=0,size=q.choice((.0005,.0007,.0009,.0014)),st=q.choice((1,1,1.4,6.)),sp=(q.uniform(-.5,.5),q.uniform(-.5,.5),0)))
    bu=grains('手电_冰里气泡',P,False);vis=[(0,True),(int(f0),False)] if f1>f0 else [(0,False)]
    if hit:vis.append((hit,True))
    _keyvis(ice,vis);_keyvis(dr,vis);return dict(ice=ice,drips=dr,bubbles=bu,matrix=B,z=gz,k=k0)
def crush_torch(torch,frame,ice=None,again=None,seed=77,pieces=34,chips=700):
    """render script"""
    import st139 as S,bmesh
    root,spot,lens=torch;r=random.Random(seed);e0,l0=spot.data.energy,lens.default_value;N=bpy.context.scene.frame_end;bpy.context.view_layer.update();L=root.matrix_world.translation.copy();R0=root.rotation_euler.copy();P0=root.location.copy()
    for f,k in((frame-1,1.),(frame,2.0),(frame+1,.10),(frame+2,.70),(frame+3,.05),(frame+4,.25),(frame+6,0.)):spot.data.energy=e0*k;spot.data.keyframe_insert('energy',frame=f);lens.default_value=l0*k;lens.keyframe_insert('default_value',frame=f)
    S.linear(spot.data);S.linear(lens.id_data)
    st=[(frame-1,(1,1,1),0,0),(frame+1,(1.32,1.02,.45),-.020,.22)]+([(again-1,(1.32,1.02,.45),-.020,.22),(again+1,(1.5,1.03,.28),-.027,-.15)] if again else [])
    for f,s,dz,y in st:
        root.scale=s;root.location=P0+Vector((0,0,dz));root.rotation_euler=(R0.x,R0.y+y,R0.z+y*.5)
        for p in('scale','location','rotation_euler'):root.keyframe_insert(p,frame=f)
    _lin(root);gz=ice['z'] if ice else L.z-.036;res=[]
    if ice:
        V,F=_solid(26,34,-.21,.21,-.35,.26,.004);bm=bmesh.new();vv=[bm.verts.new((x,y,z*ice['k'])) for x,y,z in V]
        for f in F:
            try:bm.faces.new([vv[k] for k in f])
            except ValueError:pass
        Ls=[bm]
        while len(Ls)<pieces:
            Ls.sort(key=lambda b:-sum(f.calc_area() for f in b.faces));b=Ls.pop(0);c=sum((v.co for v in b.verts),Vector())/len(b.verts)+Vector((r.gauss(0,.015),r.gauss(0,.015),0));a=r.uniform(0,6.28);no=Vector((math.cos(a),math.sin(a),r.uniform(-.5,.5))).normalized();got=0
            for sg in(1,-1):
                d=b.copy();q=bmesh.ops.bisect_plane(d,geom=d.verts[:]+d.edges[:]+d.faces[:],dist=1e-5,plane_co=c,plane_no=no*sg,clear_outer=True);ed=[x for x in q['geom_cut'] if isinstance(x,bmesh.types.BMEdge)]
                if ed:bmesh.ops.holes_fill(d,edges=ed,sides=0)
                if len(d.verts)>5:Ls.append(d);got+=1
            b.free()
            if not got:break
        yw=ice['matrix'].to_3x3()
        for j,b in enumerate(Ls):
            c=sum((v.co for v in b.verts),Vector())/len(b.verts);bmesh.ops.translate(b,verts=b.verts,vec=-c);me=bpy.data.meshes.new(f'手电_碎冰{j}');b.to_mesh(me);b.free();me.materials.append(ice_material());o=O.new(me.name,me);bpy.context.scene.collection.objects.link(o);res.append(o)
            p0=ice['matrix']@c;d=yw@Vector((c.x,c.y,0));d=d.normalized() if d.length>1e-3 else Vector((1,0,0));v=d*r.uniform(.4,2.1)+Vector((r.gauss(0,.3),r.uniform(0,1.6),r.uniform(.25,1.9)));w=[r.uniform(-14,14) for _ in range(3)];tf=2*v.z/9.81;y0=yw.to_euler().z
            for ff in range(frame-1,frame+int(tf*1.6*30)+3):
                a=max(0,(ff-frame)/30);u=min(a,tf);b2=max(0,min(tf*.55,a-tf));z=p0.z+v.z*u-4.905*u*u+(v.z*.275*b2-4.905*b2*b2*.5 if b2 else 0);o.location=(p0.x+v.x*(u+.35*b2),p0.y+v.y*(u+.35*b2),max(gz+.008,z));o.rotation_euler=(w[0]*(u+.4*b2),w[1]*(u+.4*b2),y0+w[2]*(u+.4*b2));o.keyframe_insert('location',frame=ff);o.keyframe_insert('rotation_euler',frame=ff)
            _lin(o);_keyvis(o,[(0,True),(frame,False)])
    P=[]
    for f,n in((frame,chips),(again,chips//4)):
        if not f:continue
        for _ in range(n):
            a=r.uniform(0,6.283);sp=abs(r.gauss(0,1.5));vz=r.uniform(.2,1.)*r.uniform(.4,2.6);P.append(dict(p=(L.x+r.gauss(0,.06),L.y+r.gauss(0,.09),gz+r.uniform(.005,.05)),v=(math.cos(a)*sp,math.sin(a)*sp+.5,vz),t0=(f+r.random()*1.2)/30,land=2*vz/9.81,life=9999,size=.0008+.0055*r.random()**3,sp=[r.uniform(-3,3) for _ in range(3)],w=[r.uniform(-20,20) for _ in range(3)]))
    res.append(grains('手电_冰碴',P));return res

def yukon_leaves(f0,hit=None,torch=None,ice=None,doors=(),root='育空_ROOT',wheels=('育空_轮_FL','育空_轮_FR','育空_轮_RL','育空_轮_RR'),axles=(-1.701,1.373),track=.866,radius=.411,spray=True,seed=5):
    """render script"""
    import st139 as S,s14 as Z
    sc=bpy.context.scene;N=sc.frame_end;Y=O[root] if isinstance(root,str) else root;Y0=Y.location.copy();R0=Y.rotation_euler.copy();hit=hit or f0+84;T=torch[0].matrix_world.translation if torch else Vector(Z.TORCH_REST[0]);sub=8;dt=1/30/sub
    ss_=lambda u:(lambda t:t*t*(3-2*t))(max(0,min(1,u)));U=[0.];v=0.;AC=[]
    for i in range((N+4)*sub):t=i*dt-f0/30;a=0 if t<=0 else (.22+.78*ss_((t-.25)/.75))*(1-.55*ss_((t-2.6)/2.5));AC.append(a);v+=a*dt;U.append(U[-1]+v*dt)
    need=Y0.y+axles[1]-T.y;A=need/U[hit*sub];s=lambda f:A*U[max(0,min(len(U)-1,int(round(f*sub))))];s1=Y0.y+axles[0]-T.y;s2=need;front=next((f for f in range(f0,N+400) if f*sub<len(U) and s(f)>=s1),None)
    psi=lambda q:-.050*ss_((q-1.)/4.)*(1-ss_((q-s2-.5)/5.5))+.012*ss_((q-s2-2.)/4.)*(1-ss_((q-s2-7.)/6.));x2=T.x-(Y0.x+track)+axles[1]*math.sin(psi(s2));x1=T.x-.31-(Y0.x+track)-(-axles[0])*math.sin(psi(s1))
    def dx(q):
        if q<=s1:return x1*ss_(q/s1)**1.0
        if q<=s2:u=(q-s1)/(s2-s1);return x1+(x2-x1)*(3*u*u-2*u**3)
        return x2-(x2+.05)*ss_((q-s2-.6)/9.)
    th=thv=ro=rov=zz=zv=0.;W=[];ev=[]
    for i,d in enumerate(doors):ev.append((d-9,-1 if i==0 else 1,1.0 if i else .75));
    for i in range((N+3)*sub):
        f=i/sub;acc=AC[min(i,len(AC)-1)]*A;tgt=-min(.028,.0052*acc);roll=0.;sink=0.;kick=0.
        for d,sd,m in ev:u=ss_((f-d)/4.);roll+=sd*.011*m*u;sink-=.012*m*u;kick+=sd*.9*m*(9<=f-d<9.13)
        lat=(dx(s(f+1))-2*dx(s(f))+dx(s(f-1)))*900 if f>f0 else 0.;roll+=max(-.02,min(.02,.004*lat))
        thv+=(150*(tgt-th)-9*thv)*dt;th+=thv*dt;rov+=(170*(roll-ro)-8*rov+kick*4)*dt;ro+=rov*dt;zv+=(190*(sink-zz)-11*zv)*dt;zz+=zv*dt
        if i%sub==0:W.append((th,ro,zz))
    r=random.Random(seed);ph=[0.,0.];VS=lambda f:(s(f+.5)-s(f-.5))*30
    for f in range(0,N+2):
        q=s(f);p,ro_,z=W[f];vv=VS(f);idle=.0009*math.sin(f*2.41)+.0005*math.sin(f*3.7);b=.0035*min(1,vv/3)*(noise.noise((q*.9,seed,0))+.6*noise.noise((q*2.7,seed,4)))
        if front:b+=.0
        z+=idle+b+.030*math.exp(-((f-hit)/1.3)**2);Y.location=(Y0.x+dx(q),Y0.y-q,Y0.z+z);sk=math.exp(-((f-hit)/1.3)**2)
        Y.rotation_euler=(R0.x+p+.010*sk,R0.y+ro_-.014*sk,R0.z+psi(q));Y.keyframe_insert('location',frame=f);Y.keyframe_insert('rotation_euler',frame=f);spin=(2.2+5.2*(1-ss_((f-f0-10)/26.)))*ss_((f-f0+1)/3.)*(1-ss_((f-f0-22)/22.));ph[0]+=vv/30/radius;ph[1]+=(vv+spin*radius*2.2)/30/radius
        for i,n in enumerate(wheels):
            w=O.get(n) if isinstance(n,str) else n
            if w:w.rotation_euler.x=ph[i//2];w.keyframe_insert('rotation_euler',index=0,frame=f)
    S.linear(Y)
    for n in wheels:
        if (O.get(n) if isinstance(n,str) else n):S.linear(O[n] if isinstance(n,str) else n)
    if torch:crush_torch(torch,hit,ice)
    if spray:
        P=[]
        for f in range(max(1,f0),N+1):
            q=s(f);vv=VS(f);spin=1-ss_((f-f0-14)/26.);n=int(26*spin+10*min(1,vv/5))
            for sd in(-1,1):
                c=math.cos(psi(q));k=math.sin(psi(q));bx=Y0.x+dx(q)+sd*track*c-axles[1]*k;by=Y0.y-q+axles[1]*c+sd*track*k
                for _ in range(n):
                    vz=r.uniform(.3,1.)*r.uniform(.5,2.6);P.append(dict(p=(bx+r.uniform(-.12,.12),by+r.uniform(.05,.30),.05),v=(r.gauss(0,.35),r.uniform(.5,1.)*(1.2+4.6*spin)-vv*.25,vz),t0=(f+r.random())/30,land=2*vz/9.81,life=9999 if r.random()<.35 else 2*vz/9.81,size=.0012+.0085*r.random()**3,sp=[r.uniform(-3,3) for _ in range(3)],w=[r.uniform(-15,15) for _ in range(3)]))
        grains('车轮_冰泥',P)
    return dict(hit=hit,front=front,pos=lambda f:(Y0.x+dx(s(f)),Y0.y-s(f)),speed=VS)
