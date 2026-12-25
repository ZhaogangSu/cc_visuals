"""render script"""
import bpy,math,os
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
D=bpy.data;TEX=os.path.join(os.path.dirname(os.path.abspath(__file__)),'road_tex')
ROADS=('坚尼街路面','近段路面','远段路面','横街');WALKS=('人行道','人行道.001','人行道.002','人行道.003')
CAR_LANES=((-1.5,.79),)
TH=.024
GRID=.0033

def _h(i,j,s):
    n=(i.astype(np.int64)*374761393+j.astype(np.int64)*668265263+int(s)*974711)&0xffffffff;n=((n^(n>>13))*1274126177)&0xffffffff;return ((n^(n>>16))&0xffffff)/16777215.
def _vn(x,y,s):
    i,j=np.floor(x),np.floor(y);u,v=x-i,y-j;u=u*u*u*(u*(u*6-15)+10);v=v*v*v*(v*(v*6-15)+10);i,j=i.astype(np.int64),j.astype(np.int64)
    return (_h(i,j,s)*(1-u)+_h(i+1,j,s)*u)*(1-v)+(_h(i,j+1,s)*(1-u)+_h(i+1,j+1,s)*u)*v
def fbm(x,y,s=0,o=5,g=.5):
    t=a=0.;k=1.
    for q in range(o):t=t+k*_vn(x*2**q*(.8+.03*q)+y*2**q*.6+q*7.3,y*2**q*(.8+.03*q)-x*2**q*.6+q*3.1,s+q);a+=k;k*=g
    return t/a
def ss(x,a,b):t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)

def _img(n,cs='Non-Color'):
    k='ROAD_'+n;i=D.images.get(k)
    if not i:i=D.images.load(os.path.join(TEX,n));i.name=k;i.colorspace_settings.name=cs
    return i
class _B:
    """render script"""
    def __init__(s,m):s.t=m.node_tree;s.N=s.t.nodes;s.L=s.t.links
    def set(s,i,v):
        if v is None:return
        if hasattr(v,'links') and hasattr(v,'is_output'):s.L.new(v,i)
        else:i.default_value=v
    def m(s,op,a,b=None,c=None,clamp=False):
        n=s.N.new('ShaderNodeMath');n.operation=op;n.use_clamp=clamp
        for i,v in enumerate((a,b,c)):s.set(n.inputs[i],v)
        return n.outputs[0]
    def add(s,a,b):return s.m('ADD',a,b)
    def mul(s,a,b,c=False):return s.m('MULTIPLY',a,b,clamp=c)
    def sub(s,a,b):return s.m('SUBTRACT',a,b)
    def mad(s,a,b,c):return s.m('MULTIPLY_ADD',a,b,c)
    def inv(s,a):return s.m('SUBTRACT',1.,a)
    def ss(s,x,a,b,c=0.,d=1.):
        n=s.N.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP'
        for i,v in enumerate((x,a,b,c,d)):s.set(n.inputs[i],v)
        return n.outputs[0]
    def mix(s,f,a,b):
        n=s.N.new('ShaderNodeMix');s.set(n.inputs[0],f);s.set(n.inputs[2],a);s.set(n.inputs[3],b);return n.outputs[0]
    def mixc(s,f,a,b,mode='MIX'):
        n=s.N.new('ShaderNodeMix');n.data_type='RGBA';n.blend_type=mode;s.set(n.inputs[0],f);s.set(n.inputs[6],a);s.set(n.inputs[7],b);return n.outputs[2]
    def grey(s,v):n=s.N.new('ShaderNodeCombineColor');[s.set(n.inputs[i],v) for i in range(3)];return n.outputs[0]
    def scale(s,c,f):return s.vm('SCALE',c,f)
    def vm(s,op,a,b=None):
        n=s.N.new('ShaderNodeVectorMath');n.operation=op;s.set(n.inputs[0],a)
        if op=='SCALE':s.set(n.inputs['Scale'],b)
        elif b is not None:s.set(n.inputs[1],b)
        return n.outputs['Value' if op in('LENGTH','DOT_PRODUCT') else 'Vector']
    def xyz(s,v):n=s.N.new('ShaderNodeSeparateXYZ');s.set(n.inputs[0],v);return n.outputs
    def comb(s,x,y,z=0.):n=s.N.new('ShaderNodeCombineXYZ');[s.set(n.inputs[i],v) for i,v in enumerate((x,y,z))];return n.outputs[0]
    def noise(s,v,sc,det=3.,ro=.55):
        n=s.N.new('ShaderNodeTexNoise');n.noise_dimensions='2D';s.set(n.inputs['Vector'],v);n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;n.inputs['Roughness'].default_value=ro;return n.outputs[0]
    def tex(s,img,v,size,off=(0,0),cs='Non-Color',ext='REPEAT'):
        """render script"""
        n=s.N.new('ShaderNodeTexImage');n.image=_img(img,cs);n.extension=ext;w=s.vm('ADD',s.vm('MULTIPLY',v,(1/size,1/size,0)),(*off,0));s.L.new(w,n.inputs[0]);return n.outputs[0]
    def attr(s,name):n=s.N.new('ShaderNodeAttribute');n.attribute_name=name;return n
def street_mat(neon=1.,sss=.12,name='街面_雪',cars=False):
    """render script"""
    if name in D.materials:return D.materials[name]
    m=D.materials.new(name);m.use_nodes=True;b=_B(m);bs=m.node_tree.nodes['Principled BSDF'];geo=b.N.new('ShaderNodeNewGeometry');P=geo.outputs['Position'];x,y,_=b.xyz(P)
    st=b.attr('st')
    Pw=P;P=b.vm('ADD',P,b.vm('MULTIPLY',b.vm('SCALE',b.attr('nrm').outputs['Vector'],b.mul(b.attr('hz').outputs['Fac'],-1.25)),(1,1,0)))
    sc=b.N.new('ShaderNodeSeparateColor');b.L.new(st.outputs['Color'],sc.inputs[0]);cov1,press,wet=sc.outputs;dirt=st.outputs['Alpha']
    nr=b.attr('nrm').outputs['Vector'];own=b.m('GREATER_THAN',b.vm('LENGTH',nr),.5);ty=b.attr('tyre').outputs['Vector'];old=b.attr('snow').outputs['Fac']
    dirt=b.mul(dirt,own)
    cov=b.mix(own,b.ss(old,.10,.95),cov1)

    big=b.noise(P,.33,3.,.55);mid=b.noise(P,2.1,4.,.6);fin=b.noise(P,13.,3.,.6)

    ac=b.tex('asph_c.jpg',P,3.,cs='sRGB');an=b.tex('asph_n.jpg',P,3.);ax,ay,ah=b.xyz(an);tn=b.tex('tar_n.jpg',P,1.7);tx,tyy,th=b.xyz(tn)

    cell=b.vm('FLOOR',b.vm('MULTIPLY',P,(1/5.2,1/8.5,0)));wn=b.N.new('ShaderNodeTexWhiteNoise');wn.noise_dimensions='2D';b.L.new(cell,wn.inputs['Vector']);hv,hc=wn.outputs['Value'],b.xyz(wn.outputs['Color'])
    loc=b.vm('SUBTRACT',P,b.vm('MULTIPLY',b.vm('ADD',cell,(.5,.5,0)),(5.2,8.5,0)));lx,ly,_=b.xyz(loc);wob=b.mul(b.sub(mid,.5),.10)
    dx=b.sub(b.m('ABSOLUTE',b.mad(b.sub(hc[0],.5),-1.6,lx)),b.mad(hc[2],.9,.45));dy=b.sub(b.m('ABSOLUTE',b.mad(b.sub(hc[1],.5),-2.4,ly)),b.mad(hc[0],2.0,.7));pd=b.add(b.m('MAXIMUM',dx,dy),wob)
    has=b.m('LESS_THAN',hv,.55);patch=b.mul(b.ss(pd,.006,-.006),has);seal=b.mul(b.ss(b.m('ABSOLUTE',pd),.035,.022),has)
    acol=b.mixc(b.mul(patch,.75),b.mixc(1.,ac,(.95,.97,1.05,1),'MULTIPLY'),(.026,.027,.030,1));acol=b.mixc(b.mul(seal,.85),acol,(.010,.010,.011,1))
    acol=b.scale(acol,b.mad(big,.9,.55))
    flat=b.m('MAXIMUM',patch,seal);nx=b.mul(b.mix(flat,b.sub(ax,.5),b.mul(b.sub(tx,.5),.8)),1.9);ny=b.mul(b.mix(flat,b.sub(ay,.5),b.mul(b.sub(tyy,.5),.8)),1.9);ah=b.mix(flat,ah,b.mad(th,.35,.45))

    X=b.m('ABSOLUTE',x);Y=b.m('ABSOLUTE',y);on=b.mul(b.m('LESS_THAN',X,8.3),b.m('GREATER_THAN',Y,14.4))
    band=lambda v,c,h:b.ss(b.m('ABSOLUTE',b.sub(v,c)),h+.006,h-.006)
    dash=b.mul(b.m('LESS_THAN',b.m('FLOORED_MODULO',y,12.),3.),b.m('MAXIMUM',band(X,2.95,.055),band(X,5.9,.055)));stop=b.mul(band(Y,13.9,.16),b.m('LESS_THAN',X,8.3))
    zeb=b.mul(b.mul(band(Y,11.2,1.5),b.m('LESS_THAN',X,8.2)),b.ss(b.m('ABSOLUTE',b.sub(b.m('FLOORED_MODULO',x,1.22),.305)),.311,.299))
    white=b.m('MAXIMUM',b.m('MAXIMUM',b.mul(dash,on),stop),zeb);yel=b.mul(band(X,.13,.055),on)
    worn=b.ss(b.add(b.mad(mid,1.0,b.mul(big,.5)),b.mad(ah,.55,b.mul(fin,.35))),.98,1.26)
    keep=b.mul(b.inv(worn),b.inv(flat));white=b.mul(white,keep);yel=b.mul(yel,keep)
    acol=b.mixc(b.mul(white,.86),acol,(.46,.46,.44,1));acol=b.mixc(b.mul(yel,.86),acol,(.46,.25,.025,1))

    lev=b.add(b.mad(big,1.15,b.mul(mid,.35)),b.mad(ah,-.16,b.mul(fin,.05)));lev=b.add(lev,b.mul(wet,b.mad(fin,.55,.45)))

    wh=b.sub(b.m('ABSOLUTE',b.sub(b.m('ABSOLUTE',b.sub(X,2.95)),1.475)),.78);wheel=b.mul(b.ss(b.add(b.m('ABSOLUTE',wh),b.mul(b.sub(mid,.5),.35)),.24,.06),b.inv(own));lev=b.mad(wheel,.10,lev)
    a0=.83-.10*neon;pud=b.ss(lev,a0,a0+.035);film=b.ss(lev,a0-.30,a0-.06)
    arough=b.mix(film,b.mad(ah,-.12,.80),b.mad(ah,-.10,.30));arough=b.mix(pud,arough,.035)
    acol=b.scale(acol,b.mix(film,.85,.36));acol=b.mixc(b.mul(pud,.55),acol,(.006,.006,.007,1))
    k=b.mul(b.mix(film,1.,.62),b.inv(b.mul(pud,.97)))

    slc=b.tex('slush_c.jpg',P,1.35,cs='sRGB');sln=b.tex('slush_n.jpg',P,1.35);sx,sy,sh=b.xyz(sln);crc=b.tex('crust_c.jpg',P,1.1,(.3,.1),cs='sRGB');crn=b.tex('crust_n.jpg',P,1.1,(.3,.1));cx,cy,ch=b.xyz(crn);grn=b.tex('grain_n.jpg',P,.4);gx,gy,gh=b.xyz(grn)
    e=b.add(cov,b.add(b.mul(b.sub(sh,.42),b.mix(press,.55,.25)),b.add(b.mul(b.sub(mid,.5),.30),b.mul(b.sub(gh,.5),.12))))
    snow=b.mul(b.ss(e,.36,.50),b.ss(cov,.02,.12))
    pack=b.ss(e,.48,.74)
    fresh=b.mul(b.ss(b.add(e,b.mul(b.sub(fin,.5),.35)),.66,1.02),b.inv(b.mul(press,.85)));fresh=b.mul(fresh,b.inv(b.mul(dirt,.9)))
    grime=b.m('ADD',b.mul(b.ss(big,.62,.40),.55),dirt,clamp=True)
    slush=b.mixc(b.ss(sh,.2,.75),(.018,.017,.017,1),(.165,.168,.175,1));lum=b.xyz(slc)[1];top=b.ss(b.add(sh,b.mul(b.sub(fin,.5),.7)),.38,.72);packed=b.scale(b.mixc(.35,b.grey(b.mad(lum,.62,.06)),crc),1.05);packed=b.mixc(1.,packed,(.95,.99,1.07,1),'MULTIPLY')
    black=b.mixc(b.mul(top,b.mad(lum,.75,.10)),(.030,.030,.032,1),(.40,.415,.445,1));packed=b.mixc(grime,packed,black)
    hz=b.attr('hz').outputs['Fac'];bk=b.mul(b.ss(hz,.035,.06),own);face=b.ss(b.xyz(nr)[2],.93,.72);lay=b.add(b.noise(b.comb(b.mad(hz,27.,b.mad(mid,1.5,b.mul(big,2.))),b.mul(b.add(x,y),.9)),1.,2.,.5),b.add(b.mul(b.sub(fin,.5),.20),b.mul(b.sub(sh,.42),.12)))
    strat=b.mixc(b.ss(lay,.44,.51),(.022,.021,.020,1),b.mixc(b.ss(lay,.53,.62),(.13,.13,.135,1),(.62,.64,.67,1)));strat=b.scale(strat,b.mad(sh,.7,.6));packed=b.mixc(b.mul(b.mul(bk,face),.88),packed,strat)
    white_=b.scale(b.mixc(.35,(.80,.83,.88,1),slc),b.mul(b.mad(gh,.45,.70),b.mad(sh,.35,.80)))
    scol=b.mixc(pack,slush,packed);scol=b.mixc(fresh,scol,white_)
    srough=b.mix(pack,.20,b.mad(ch,.18,.30));srough=b.mix(bk,srough,.60);srough=b.mix(b.mul(bk,b.ss(mid,.56,.66)),srough,.20);srough=b.mix(fresh,srough,b.mix(b.ss(gh,.74,.84),.66,.16))
    snx=b.add(b.mul(b.sub(sx,.5),b.mix(fresh,1.2,.9)),b.add(b.mul(b.sub(cx,.5),b.mul(b.inv(fresh),.9)),b.mul(b.sub(gx,.5),b.mad(fresh,1.7,.5))))
    sny=b.add(b.mul(b.sub(sy,.5),b.mix(fresh,1.2,.9)),b.add(b.mul(b.sub(cy,.5),b.mul(b.inv(fresh),.9)),b.mul(b.sub(gy,.5),b.mad(fresh,1.7,.5))))
    s2x,s2y,_=b.xyz(b.tex('snow_n.jpg',P,2.));bg=b.mad(bk,1.9,1.);snx=b.mul(b.mad(b.mul(b.sub(s2x,.5),fresh),1.3,snx),bg);sny=b.mul(b.mad(b.mul(b.sub(s2y,.5),fresh),1.3,sny),bg)

    tu,tv,ts=b.xyz(ty);u=b.mix(own,b.m('DIVIDE',wh,.115),tu);v=b.mix(own,y,tv);ts=b.mix(own,b.mul(wheel,b.ss(b.noise(b.vm('MULTIPLY',P,(3.,.35,0)),1.,2.),.46,.66)),ts)
    tp=b.tex('tyre.jpg',b.comb(b.mad(u,.5,.5),b.mul(v,1/.46)),1.);inT=b.m('LESS_THAN',b.m('ABSOLUTE',u),1.);ridge=b.mul(b.mul(b.ss(b.add(b.xyz(tp)[0],b.mul(b.sub(mid,.5),.7)),.55,.35),ts),b.mul(inT,b.ss(b.add(sh,mid),.75,1.0)))
    snow2=b.m('MAXIMUM',snow,b.mul(ridge,.8));scol=b.mixc(b.mul(b.inv(snow),ridge),scol,(.12,.118,.115,1))

    gt=b.tex('grit.jpg',P,.7);sa,sd,_=b.xyz(gt);amt=b.ss(b.noise(P,1.3,2.),.42,.66)
    col=b.mixc(snow2,acol,scol);col=b.mixc(b.mul(sd,b.mad(amt,.65,.12)),col,(.065,.048,.032,1));col=b.mixc(b.mul(sa,b.mul(amt,.8)),col,(.62,.63,.64,1))
    rough=b.mix(snow2,arough,srough)
    nx=b.mix(snow2,b.mul(nx,k),snx);ny=b.mix(snow2,b.mul(ny,k),sny)
    base=b.N.new('ShaderNodeMix');base.data_type='VECTOR';b.set(base.inputs[0],b.mul(own,b.m('LESS_THAN',b.vm('LENGTH',nr),2.)));b.set(base.inputs[4],geo.outputs['Normal']);b.set(base.inputs[5],nr);base=base.outputs[1]
    lvl=b.N.new('ShaderNodeMix');lvl.data_type='VECTOR';b.set(lvl.inputs[0],b.mul(pud,b.inv(snow2)));b.set(lvl.inputs[4],base);lvl.inputs[5].default_value=(0,0,1);N=b.vm('NORMALIZE',b.vm('ADD',lvl.outputs[1],b.comb(nx,ny)))
    b.set(bs.inputs['Base Color'],col);b.set(bs.inputs['Roughness'],rough);b.set(bs.inputs['Normal'],N);bs.inputs['IOR'].default_value=1.36
    if sss:b.set(bs.inputs['Subsurface Weight'],b.mul(b.mul(snow2,b.mad(fresh,.7,.3)),sss));bs.inputs['Subsurface Radius'].default_value=(1.,.92,.85);bs.inputs['Subsurface Scale'].default_value=.006
    return m

_RD=[]
def _road(X,Y,z0=None):
    """render script"""
    a,b,c,d=X.min()-.3,X.max()+.3,Y.min()-.3,Y.max()+.3;vs=[];fs=[];sn=[];k=0
    for n in(*ROADS,*WALKS):
        o=D.objects.get(n)
        if not o:continue
        me=o.data;q=len(me.vertices);co=np.empty(q*3,np.float32);me.vertices.foreach_get('co',co);co=co.reshape(-1,3);M=np.array(o.matrix_world);co=co@M[:3,:3].T+M[:3,3]
        s=np.zeros(q,np.float32);at=me.attributes.get('snow')
        if at and at.domain=='POINT' and len(at.data)==q:at.data.foreach_get('value',s)
        p=len(me.polygons);ls=np.empty(p,np.int32);me.polygons.foreach_get('loop_start',ls);lt=np.empty(p,np.int32);me.polygons.foreach_get('loop_total',lt);cv=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',cv)
        for t in(3,4):
            f=cv[ls[lt==t][:,None]+np.arange(t)]
            if not len(f):continue
            c0=co[f];ok=(c0[...,0].max(1)>a)&(c0[...,0].min(1)<b)&(c0[...,1].max(1)>c)&(c0[...,1].min(1)<d);f=f[ok]
            u,i=np.unique(f,return_inverse=True);fs+=(i.reshape(-1,t)+k).tolist();vs.append(co[u]);sn.append(s[u]);k+=len(u)
    Z=np.zeros(X.shape,np.float32);Q=np.zeros(X.shape,np.float32)
    if not k:return Z,Q
    vs=np.concatenate(vs);sn=np.concatenate(sn);T=BVHTree.FromPolygons(vs.tolist(),fs);dn=V((0,0,-1));zf=Z.ravel();qf=Q.ravel()
    for i,(px,py) in enumerate(zip(X.ravel().tolist(),Y.ravel().tolist())):
        h=T.ray_cast(V((px,py,3.)),dn)
        if h[0]:
            zf[i]=h[0].z;f=fs[h[2]];w=1/(np.square(vs[f,0]-px)+np.square(vs[f,1]-py)+1e-6);qf[i]=(w*sn[f]).sum()/w.sum()
    return Z,Q
def _road_fast(X,Y,c):
    """render script"""
    k=max(1,round(.06/c))
    if k==1:return _road(X,Y)
    ny,nx=X.shape;gx=X[0,0]+np.arange(-(-nx//k)+1)*k*c;gy=Y[0,0]+np.arange(-(-ny//k)+1)*k*c;A=_road(*np.meshgrid(gx,gy));i=np.arange(nx);j=np.arange(ny);a,b=i//k,j//k;u=(i%k/k)[None];v=(j%k/k)[:,None]
    return [(q[b][:,a]*(1-u)+q[b][:,a+1]*u)*(1-v)+(q[b+1][:,a]*(1-u)+q[b+1][:,a+1]*u)*v for q in A]
_SH={}
def slush_h(X,Y,px):
    """render script"""
    k=max(1,int(px/(1.35/2048)))
    k=2**int(math.log2(k))
    if k not in _SH:
        i=_img('slush_n.jpg');w=i.size[0];a=np.empty(w*w*4,np.float32);i.pixels.foreach_get(a);a=a.reshape(w,w,4)[...,2];_SH[k]=a.reshape(w//k,k,w//k,k).mean((1,3))
    A=_SH[k];n=len(A);u=(X/1.35%1)*n-.5;v=(Y/1.35%1)*n-.5;i=np.floor(u).astype(int);j=np.floor(v).astype(int);p,q=u-i,v-j
    return (A[j%n,i%n]*(1-p)+A[j%n,(i+1)%n]*p)*(1-q)+(A[(j+1)%n,i%n]*(1-p)+A[(j+1)%n,(i+1)%n]*p)*q

def _col():
    c=D.collections.get('TAKE')
    if not c:c=D.collections.new('TAKE');bpy.context.scene.collection.children.link(c)
    return c
def _cutter():
    """render script"""
    g=D.node_groups.get('ROAD_CUT')
    if g:return g
    g=D.node_groups.new('ROAD_CUT','GeometryNodeTree');I=g.interface;I.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');I.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    i=g.nodes.new('NodeGroupInput');o=g.nodes.new('NodeGroupOutput');d=g.nodes.new('GeometryNodeDeleteGeometry');d.domain='FACE';a=g.nodes.new('GeometryNodeInputNamedAttribute');a.data_type='BOOLEAN';a.inputs['Name'].default_value='cut'
    g.links.new(i.outputs[0],d.inputs['Geometry']);g.links.new(next(s for s in a.outputs if s.name=='Attribute' and s.enabled),d.inputs['Selection']);g.links.new(d.outputs[0],o.inputs[0]);return g
FIELDS=('Z','T','W','I','P','K','NX','NY','U','R','TS')
def _mesh(name,X,Y,F,quads):
    n=X.size;me=D.meshes.new(name);me.vertices.add(n);co=np.stack([X,Y,F['Z']+F['T']],-1).astype(np.float32);me.vertices.foreach_set('co',co.ravel())
    q=len(quads);me.loops.add(q*4);me.loops.foreach_set('vertex_index',quads.ravel().astype(np.int32));me.polygons.add(q);me.polygons.foreach_set('loop_start',np.arange(0,q*4,4,dtype=np.int32));me.update(calc_edges=True);me.polygons.foreach_set('use_smooth',np.ones(q,bool))
    c=np.stack([np.clip(F['T']/TH,0,1.15)+F['K'],F['P'],F['W'],F['I']],-1).astype(np.float32);me.attributes.new('st','FLOAT_COLOR','POINT').data.foreach_set('color',c.ravel())
    l=1/np.sqrt(F['NX']**2+F['NY']**2+1);me.attributes.new('nrm','FLOAT_VECTOR','POINT').data.foreach_set('vector',np.stack([F['NX']*l,F['NY']*l,l],-1).astype(np.float32).ravel())
    me.attributes.new('hz','FLOAT','POINT').data.foreach_set('value',F['T'].astype(np.float32).ravel());me.attributes.new('tyre','FLOAT_VECTOR','POINT').data.foreach_set('vector',np.stack([F['U'],F['R'],F['TS']],-1).astype(np.float32).ravel());me.materials.append(street_mat());return me
PATCH=[]
class Patch:
    def __init__(s,x0,y0,nx,ny,c,F,visible=True):
        s.x0,s.y0,s.nx,s.ny,s.c,s.F=x0,y0,nx,ny,c,F;s.n=max(4,min(40,round(c/GRID)));s.kids={};s.cells={};s.objs={};s.of={};s.base=None;PATCH.append(s)
        if visible:
            Y,X=np.mgrid[0:ny+1,0:nx+1];w=nx+1;J,I=np.mgrid[0:ny,0:nx];a=(J*w+I).ravel();Q=np.stack([a,a+1,a+w+1,a+w],-1)
            me=_mesh('新雪',(x0+X*c).ravel(),(y0+Y*c).ravel(),{k:v.ravel() for k,v in F.items()},Q);me.attributes.new('cut','BOOLEAN','FACE');s.base=D.objects.new('新雪',me);_col().objects.link(s.base);s.base.modifiers.new('脚印口','NODES').node_group=_cutter()
    def inside(s,x,y,m=.35):return s.x0+m<x<s.x0+s.nx*s.c-m and s.y0+m<y<s.y0+s.ny*s.c-m
    def add(s,st):
        """render script"""
        c=s.c;i0,i1=int((st.box[0]-s.x0)/c),int((st.box[1]-s.x0)/c);j0,j1=int((st.box[2]-s.y0)/c),int((st.box[3]-s.y0)/c);i0,j0=max(i0,0),max(j0,0);i1,j1=min(i1,s.nx-1),min(j1,s.ny-1)
        J,I=np.mgrid[j0:j1+1,i0:i1+1];hit=st.reach(s.x0+(I+.5)*c,s.y0+(J+.5)*c,c*.72);new=[(int(i),int(j)) for i,j in zip(I[hit],J[hit])]
        if not new:return
        redo=set(new);dead=set()
        while 1:
            more={k for q in redo for k in s.of.get(q,())}-dead
            if not more:break
            dead|=more
            for k in more:redo|=set(s.objs[k][1])
        for k in dead:
            o,cs=s.objs.pop(k)
            for o in(*s.kids.pop(o.name,()),o):
                me=o.data;act=o.animation_data and o.animation_data.action;D.objects.remove(o);D.meshes.remove(me)
                if act:D.actions.remove(act)
            for q in cs:s.of[q].discard(k)
        cut=s.base and s.base.data.attributes['cut'].data
        for q in new:
            L=s.cells.setdefault(q,[]);L.append(st);L.sort(key=lambda a:(a.frame,a.id))
            if cut:cut[q[1]*s.nx+q[0]].value=True
        grp={}
        for q in redo:
            L=s.cells[q];ts=sorted({a.frame for a in L if a.frame>1});B=[1,*ts]
            for k,f in enumerate(B):
                done=tuple(a.id for a in L if a.frame<=f)
                if not done and s.base is None:continue
                key=(done,f,B[k+1] if k+1<len(B) else 0);grp.setdefault(key,[]).append(q)
        for key,cs in grp.items():
            k=(key,cs[0]) if (key in s.objs) else key;s.objs[k]=(s.build(key,cs),cs)
            for q in cs:s.of.setdefault(q,set()).add(k)
    def build(s,key,cs):
        done,f0,f1=key;C=np.array(cs);n=s.n if done else 1;i0,j0=C.min(0);i1,j1=C.max(0)+1;gx=np.arange((i1-i0)*n+1)/n;gy=np.arange((j1-j0)*n+1)/n
        a=np.minimum(gx.astype(int),i1-i0-1);b=np.minimum(gy.astype(int),j1-j0-1);u=(gx-a)[None];v=(gy-b)[:,None];F={}
        for k,A in s.F.items():
            A=A[j0:j1+1,i0:i1+1];F[k]=((A[b][:,a]*(1-u)+A[b][:,a+1]*u)*(1-v)+(A[b+1][:,a]*(1-u)+A[b+1][:,a+1]*u)*v).astype(np.float64)
        X,Y=np.meshgrid(s.x0+(i0+gx)*s.c,s.y0+(j0+gy)*s.c)
        if done:
            T0=F['T'].copy()
            for q in done:STEPS[q].press(X,Y,F)
            d=F['T']-T0;h=s.c/n;gy_,gx_=np.gradient(d,h);F['NX']-=np.clip(gx_,-2.5,2.5);F['NY']-=np.clip(gy_,-2.5,2.5)
            sl=np.hypot(gx_,gy_);wl=ss(sl,.35,1.2);t=F['T'];ra,rb=(fbm(X*130+t*260,Y*130-t*190,q+21+7*z,2,.7)-.5 for z in(0,1));ra[[0,-1]]=rb[[0,-1]]=0;ra[:,[0,-1]]=rb[:,[0,-1]]=0
            X=X+ra*wl*.0065;Y=Y+rb*wl*.0065;F['NX']+=ra*wl*1.6;F['NY']+=rb*wl*1.6
        W=X.shape[1];o=np.arange(n);ci=((C[:,0]-i0)[:,None]*n+o)[:,None,:];cj=((C[:,1]-j0)[:,None]*n+o)[:,:,None];a=(cj*W+ci).ravel();Q=np.stack([a,a+1,a+W+1,a+W],-1);ids,inv=np.unique(Q,return_inverse=True)
        me=_mesh('脚印雪',X.ravel()[ids],Y.ravel()[ids],{k:A.ravel()[ids] for k,A in F.items()},inv.reshape(-1,4));o=D.objects.new('脚印雪',me);_col().objects.link(o);show(o,f0,f1)
        if done:
            st=STEPS[done[-1]];x,y,r=st.bits();i=np.round((x-X[0,0])/h).astype(int);j=np.round((y-Y[0,0])/h).astype(int);ok=(i>=0)&(j>=0)&(i<X.shape[1])&(j<X.shape[0]);cc=set(cs);ok&=np.array([(int((a-s.x0)/s.c),int((b-s.y0)/s.c)) in cc for a,b in zip(x,y)],bool);i,j,x,y,r=i[ok],j[ok],x[ok],y[ok],r[ok]
            k=T0[j,i]>.004;i,j,x,y,r=i[k],j[k],x[k],y[k],r[k]
            if len(x):
                b=clods('脚印雪碎',x,y,(F['Z']+F['T'])[j,i]+r*.35,r,st.id,dirt=F['I'][j,i]*.45);show(b,f0,f1);s.kids.setdefault(o.name,[]).append(b)
        return o
def show(o,f0,f1):
    """render script"""
    K=([(0,True),(f0,False)] if f0>1 else [])+([(1,False)] if f0<=1 and f1 else [])+([(f1,True)] if f1 else [])
    for f,h in K:
        o.hide_render=o.hide_viewport=h
        for p in('hide_render','hide_viewport'):o.keyframe_insert(p,frame=f)
def _seg(X,Y,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];L=math.hypot(dx,dy);t=np.clip(((X-a[0])*dx+(Y-a[1])*dy)/L/L,0,1);ox,oy=X-a[0]-t*dx,Y-a[1]-t*dy;return (ox*-dy+oy*dx)/L,np.hypot(ox,oy),t*L
def fresh_snow(x0,x1,y0,y1,z=.012,cover=.62,seed=2,holes=(),step=.08,ruts=None,clean=()):
    """render script"""
    ar=(x1-x0)*(y1-y0);c=min(step,.02 if ar<300 else .04 if ar<700 else .06 if ar<1200 else .085);nx,ny=int(math.ceil((x1-x0)/c)),int(math.ceil((y1-y0)/c));Yg,Xg=np.mgrid[0:ny+1,0:nx+1];X=x0+Xg*c;Y=y0+Yg*c;Z,Q=_road_fast(X,Y,c)
    e=np.minimum(np.minimum(X-x0,X[0,-1]-X),np.minimum(Y-y0,Y[-1,0]-Y));q=fbm(X*.55,Y*.55,seed*13,5,.55);q=np.clip((q-.5)*1.9+.5,0,1);f2=fbm(X*2.4,Y*2.4,seed*13+50,4,.6);f3=fbm(X*9,Y*9,seed+90,3,.6)
    k=q+cover-1+(f2-.5)*.55;shg=slush_h(X,Y,c);T=.021*ss(k,-.22,.30)*(.62+.32*f3+.25*f2+.45*(shg-.30))
    fade=ss(e,.10,1.3);hole=np.ones_like(X)
    for hx,hy,a,b in holes:d=np.maximum(np.abs(X-hx)-a,np.abs(Y-hy)-b)+(f2-.5)*.45;hole*=ss(d,-.25,.30)
    old=np.clip((Q-.10)/.85,0,1);T=T*fade*hole+(1-fade)*TH*old*old*(3-2*old);W=np.zeros_like(X);W+=.30*ss(k,.10,-.25)*fade*hole;cl=ss(fbm(X*.8+5,Y*.6,seed+7,4,.6)+.10*(f3-.5),.53,.66)*ss(k,-.05,.25);I=(.62+.34*ss(f2,.40,.62)-.38*cl)*fade
    if clean:
        dc=np.full_like(X,9.)
        for pl in clean:
            for a,b in zip(pl[:-1],pl[1:]):dc=np.minimum(dc,_seg(X,Y,a,b)[1])
        cm=ss(dc+(f2-.5)*.55+(f3-.5)*.18,.66,.42)*fade*hole;T=T*(1-cm)+cm*(.0185+.006*f3+.004*shg);I=I*(1-cm*.97);W=W*(1-cm)
    else:cm=0.
    U=np.full_like(X,9.);R=np.zeros_like(X);TS=np.zeros_like(X);best=np.full_like(X,9.)
    if ruts is None:ruts=[[(cx+s*h,y0-1),(cx+s*h+.05,(y0+y1)/2),(cx+s*h-.02,y1+1)] for cx,h in CAR_LANES if x0<cx<x1 for s in(-1,1)]
    for i,pl in enumerate(ruts):
        run=0.
        for a,b in zip(pl[:-1],pl[1:]):
            o,d,t=_seg(X,Y,a,b);o=o+(fbm(Y*.22+i*9,X*0+i,seed+3,2)-.5)*.16;L=math.hypot(b[0]-a[0],b[1]-a[1]);w=(d<.9)&(np.abs(o)<best);best=np.where(w,np.abs(o),best);U=np.where(w,o/.115,U);R=np.where(w,run+t,R);run+=L
    sg=fbm(X*1.3,Y*.6,seed+31,3);d=np.maximum(0,best+np.where(best<.6,(f3-.5)*.075+(f2-.5)*.06,0))
    berm=np.exp(-((d-.165)/.045)**2)*(.35+1.1*f3)*(.4+sg)*fade;inr=ss(d,.135,.095)*(1-cm);berm=berm*(1-cm);T=T*(1-inr*.94*fade)+berm*(.022+.55*T)*(.5+1.1*shg);W=np.maximum(W,inr*fade*(.55+.55*sg));I=np.maximum(I,np.clip(berm*1.2+inr*.5,0,.9));TS=ss(d,.16,.12)*(1-cm)*fade*ss(sg,.30,.52);R=np.where(TS>0,R,0)
    U=np.where(np.abs(U)<2.4,U,2.4*np.sign(U))
    rr=ss(e,0,c*1.01);Zt=Z+.004*rr-.008*(1-rr)+T;gy,gx=np.gradient(Zt,c)
    T=np.maximum(T,0);F=dict(Z=Z+.004*rr-.008*(1-rr),T=T,W=W,I=I,P=.25*ss(sg,.45,.7),K=np.zeros_like(X),NX=-gx,NY=-gy,U=U,R=R,TS=TS);p=Patch(x0,y0,nx,ny,c,F);G=np.random.default_rng(seed+77);n=int(min(ar,420)*150);i=G.integers(1,nx,n);j=G.integers(1,ny,n);w=ss(T[j,i],.003,.02)*(.12+.5*(f2[j,i]>.55))+np.clip(berm[j,i],0,1)*1.6;k=G.uniform(0,1,n)<w*.8;i,j=i[k],j[k]
    dx,dy=G.uniform(-.5,.5,(2,len(i)));rr=.0016+.0095*G.uniform(0,1,len(i))**4;zz=(F['Z']+T)[j,i]-F['NX'][j,i]*dx*c-F['NY'][j,i]*dy*c
    if len(i):clods('新雪碎',X[j,i]+dx*c,Y[j,i]+dy*c,zz+rr*.3,rr,seed,dirt=I[j,i]*.6,press=.3*(G.uniform(0,1,len(i))<.3))
    return p.base

STEPS={};_LAST={};KINDS=('运动鞋','皮鞋','工靴');_SO=[]
def _sole():
    if not _SO:
        i=_img('sole.png');w,h=i.size;a=np.empty(w*h*4,np.float32);i.pixels.foreach_get(a);a=a.reshape(h,w,4)[...,:3];_SO.append([a[:,k*480:(k+1)*480] for k in range(3)])
    return _SO[0]
def _ico():
    t=(1+5**.5)/2;v=np.array([(-1,t,0),(1,t,0),(-1,-t,0),(1,-t,0),(0,-1,t),(0,1,t),(0,-1,-t),(0,1,-t),(t,0,-1),(t,0,1),(-t,0,-1),(-t,0,1)],float);v/=np.linalg.norm(v[0])
    f=np.array([(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]);return v,f
def clods(name,x,y,z,r,seed,dirt=0.,press=0.,facet=False):
    """render script"""
    v,f=_ico();k=len(x);R=np.random.default_rng(seed);j=v[None]*(1+R.uniform(-.38,.38,(k,12,1)))*R.uniform(.6,1.15,(k,1,3))*np.array([1,1,.8]);t=R.uniform(0,6.283,k)[:,None];j=np.stack([j[...,0]*np.cos(t)-j[...,1]*np.sin(t),j[...,0]*np.sin(t)+j[...,1]*np.cos(t),j[...,2]],-1);nn=j/np.linalg.norm(j,axis=-1,keepdims=True)
    co=j*np.asarray(r)[:,None,None]+np.stack([x,y,z],-1)[:,None];me=D.meshes.new(name);me.from_pydata(co.reshape(-1,3).tolist(),[],(f[None]+np.arange(k)[:,None,None]*12).reshape(-1,3).tolist());me.polygons.foreach_set('use_smooth',np.full(k*20,not facet));nn=nn*(3. if facet else 1.)
    c=np.ones((k,12,4));c[...,0]=1.12;c[...,1]=np.reshape(press,(-1,1));c[...,2]=0;c[...,3]=np.reshape(dirt,(-1,1));me.attributes.new('st','FLOAT_COLOR','POINT').data.foreach_set('color',c.astype(np.float32).ravel());me.attributes.new('nrm','FLOAT_VECTOR','POINT').data.foreach_set('vector',nn.astype(np.float32).ravel());me.materials.append(street_mat());o=D.objects.new(name,me);_col().objects.link(o);return o
class Step:
    def __init__(s,x,y,h,frame,left,scale,drag,kind,depth):
        s.id=len(STEPS);STEPS[s.id]=s;s.x,s.y,s.h,s.frame,s.s,s.sc,s.drag,s.kind=x,y,h,max(1,int(frame)),1 if left else -1,scale,drag,kind;R=np.random.default_rng(s.id*7919+11)
        s.depth=depth if depth is not None else float(R.choice([.95,.85,.7,.5],p=[.35,.3,.22,.13]));s.tilt=R.uniform(-.25,.25,2);s.wet=float(R.uniform(.35,1.));s.c,s.sn=math.cos(h),math.sin(h);r=.24*scale+.06;P=[(x,y,r)]
        if drag:P.append((x-s.sn*(.14+drag)*scale,y+s.c*(.14+drag)*scale,.14))
        s.box=(min(p[0]-p[2] for p in P),max(p[0]+p[2] for p in P),min(p[1]-p[2] for p in P),max(p[1]+p[2] for p in P))
    def local(s,X,Y):dx,dy=X-s.x,Y-s.y;return (dx*s.c+dy*s.sn)*s.s/s.sc,(-dx*s.sn+dy*s.c)/s.sc
    def look(s,a,b):
        A=_sole()[s.kind];u=np.clip((a*1000+120)*2-.5,0,478.99);v=np.clip((b*1000+215)*2-.5,0,858.99);i,j=u.astype(int),v.astype(int);p,q=(u-i)[...,None],(v-j)[...,None];o=(A[j,i]*(1-p)+A[j,i+1]*p)*(1-q)+(A[j+1,i]*(1-p)+A[j+1,i+1]*p)*q
        out=(np.abs(a)>.118)|(np.abs(b)>.213);return np.where(out,0,o[...,0]),np.where(out,.2,(o[...,2]-.5)*.110)
    def bits(s):
        """render script"""
        R=np.random.default_rng(s.id*131+5);n=900;a=R.uniform(-.085,.085,n);b=R.uniform(-.20,.185,n);sd=s.look(a,b)[1];w=np.where(sd>0,np.exp(-((sd-.007)/.010)**2)*(.26+.22*(b<-.09)),.03)*(.5+.5*s.depth);k=R.uniform(0,1,n)<w;a,b=a[k]*s.s*s.sc,b[k]*s.sc
        return s.x+a*s.c-b*s.sn,s.y+a*s.sn+b*s.c,.0013+.0075*R.uniform(0,1,len(a))**2.8
    def reach(s,X,Y,m):
        a,b=s.local(X,Y);r=s.look(a,b)[1]<.0535
        if m>.032:r|=(np.abs(a)<.075+m)&(np.abs(b)<.175+m)
        if s.drag:r|=(np.abs(a)<.07+m)&(b>.1)&(b<.18+s.drag+m)
        return r
    def press(s,X,Y,F):
        a,b=s.local(X,Y);tr,sd=s.look(a,b);T=F['T'];n1=fbm(X*70,Y*70,s.id+5,3,.6);n2=fbm(X*28,Y*28,s.id+9,3,.6);edge=sd+(n1-.5)*.0035+(n2-.5)*.009
        has=ss(T,.002,.010);n3=fbm(X*9+s.id,Y*9,s.id+3,2);n4=fbm(X*150,Y*150,s.id+15,2,.6);near=ss(sd,.026,.012)
        ins=ss(edge,.0105*(.45+n2),-.0060)
        p=1-.35*np.exp(-((b-.03)/.045)**2)+s.tilt[0]*a*6+s.tilt[1]*b*2;p=np.clip(p*s.depth,0,1)
        low=T*(1-p)*.55+(.0022+.0026*n2)*has;groove=np.minimum(T*.88,low+.0045+.10*T)*(.88+.24*n2);inT=low+(groove-low)*(1-ss(tr,.1,.9))+(n4-.5)*.0009*has
        melt=ss(n3+.25*n2,.62,.76)*ss(p,.55,.85)*(.35+.65*s.wet)
        stick=(1-tr)*ss(n2,.42,.6)*(1-has)*.005
        N=T*(1-ins)+(np.minimum(inT,T)*(1-melt*ss(tr,.2,.8)*.93)+stick)*ins
        rim=np.exp(-((edge-.010)/.0075)**2)*ss(n2,.30,.75)*(1-ins)*.50*T*s.depth;crumb=ss(n4*.5+n1*.5,.54,.68)*ss(sd,.026,.006)*ss(edge,-.006,.002)*.0050*has*s.depth
        N=N+rim+crumb+((slush_h(X,Y,.003)-slush_h(X,Y,.02))*.014+(n4-.5)*.0014)*near*has*(1-ins*.6)
        F['K']=F['K']+ins*((1-tr)*(1-has)*.36*ss(n2,.40,.58)+has*np.clip(.50-N/TH,0,.5)*(1-melt));F['W']=np.maximum(F['W']*(1-near*.3),ins*(melt*.8+.12*s.wet));F['P']=np.maximum(F['P'],ins);F['I']=np.clip(F['I']*(1-ins*.30-.45*ss(rim+crumb,.0015,.006))+ins*(.08+.45*melt)*s.wet,0,1);F['TS']=F['TS']*(1-near);T=N
        if s.drag:
            L=s.drag;t=np.clip((b-.10)/(L+.05),0,1);w=.036*(1-.55*t)*(.75+.5*n2);c0=.012*np.sin(t*5+s.id);dd=np.abs(a-c0);on=ss(b,.095,.125)*ss(b,L+.17,L+.10);tg=ss(dd,w+.006,w-.006)*on;st=.55+.45*ss(np.abs(((a+n2*.01)/.011)%1-.5),.1,.35)
            be=np.exp(-((dd-w-.010)/.008)**2)*on*(.3+n2)*.4*T;T=T*(1-tg*(1-.22*t)*st)+be;F['W']=np.maximum(F['W'],tg*.85);F['I']=np.maximum(F['I'],ss(dd,w+.045,w)*on*.9);F['P']=np.maximum(F['P'],tg*.8)
        F['T']=np.maximum(T,0)
def _patch(x,y,m=.35):
    for p in reversed(PATCH):
        if p.inside(x,y,m):return p
    c=.04;n=30;x0,y0=x-n*c/2,y-n*c/2;Yg,Xg=np.mgrid[0:n+1,0:n+1];X,Y=x0+Xg*c,y0+Yg*c;Z,Q=_road(X,Y);old=np.clip((Q-.10)/.85,0,1);o=np.zeros_like(X);gy,gx=np.gradient(Z,c)
    return Patch(x0,y0,n,n,c,dict(Z=Z+.003,T=TH*old*old*(3-2*old)*.999,W=o,I=o,P=o,K=o,NX=-gx,NY=-gy,U=o+2.4,R=o,TS=o),visible=False)
def step(x,y,heading,frame,left=True,z=.032,scale=1.,drag=0.,kind=None,depth=None):
    """render script"""
    if kind is None:
        L=_LAST
        if not L or math.hypot(x-L['x'],y-L['y'])>1.15 or frame<L['f']:L['k']=(L.get('k',-1)+1);L['sc']=1+.05*math.sin(L['k']*2.4)
        L.update(x=x,y=y,f=frame);k=(0,2,1,0,2)[L['k']%5];scale*=L['sc']
    else:k=KINDS.index(kind) if isinstance(kind,str) else int(kind)
    s=Step(x,y,heading,frame,left,scale,drag,k,depth);_patch(x,y,min(.35,.3+drag)).add(s)
    o=D.objects.new('脚印',None);o.location=(x,y,0);o.empty_display_size=.05;_col().objects.link(o);return o

def manhole(x,y,rot=0.,dz=.004):
    """render script"""
    m=D.materials.get('井盖铁_雪')
    if not m:
        m=D.materials.new('井盖铁_雪');m.use_nodes=True;b=_B(m);bs=m.node_tree.nodes['Principled BSDF'];geo=b.N.new('ShaderNodeNewGeometry');P=geo.outputs['Position'];h=b.attr('h').outputs['Fac'];n=b.noise(P,9.,4.,.65);f=b.noise(P,90.,3.,.6);an=b.xyz(b.tex('tar_n.jpg',P,.8))
        wear=b.ss(b.mad(f,.35,h),.95,1.15);wt=b.ss(b.mad(h,-.45,n),.10,.22)
        b.set(bs.inputs['Base Color'],b.mixc(wear,b.mixc(b.ss(n,.45,.7),(.018,.017,.016,1),(.055,.030,.017,1)),(.10,.10,.105,1)));b.set(bs.inputs['Metallic'],b.mad(wear,.6,.2));b.set(bs.inputs['Roughness'],b.mix(wt,b.mix(wear,.62,.34),.06));b.set(bs.inputs['Normal'],b.vm('NORMALIZE',b.vm('ADD',geo.outputs['Normal'],b.comb(b.mul(b.sub(an[0],.5),.9),b.mul(b.sub(an[1],.5),.9)))))
    i=_img('cover.jpg');w=i.size[0];a=np.empty(w*w*4,np.float32);i.pixels.foreach_get(a);a=a.reshape(w,w,4);n=234;q=np.linspace(-.35,.35,n);X,Y=np.meshgrid(q,q);ix=np.clip(((q+.35)/.7*w).astype(int),0,w-1);H=a[ix][:,ix,0];r=np.hypot(X,Y);z=float(_road(np.array([[x]]),np.array([[y]]))[0][0,0])
    k=r<.347;id_=-np.ones(n*n,int);id_[k.ravel()]=np.arange(k.sum());v=np.stack([X[k],Y[k],H[k]*.007-.003],-1);g=np.arange(n*n).reshape(n,n);Q=np.stack([g[:-1,:-1],g[:-1,1:],g[1:,1:],g[1:,:-1]],-1).reshape(-1,4);Q=id_[Q];Q=Q[(Q>=0).all(1)]
    me=D.meshes.new('井盖');me.from_pydata(v.tolist(),[],Q.tolist());me.polygons.foreach_set('use_smooth',np.ones(len(Q),bool));me.attributes.new('h','FLOAT','POINT').data.foreach_set('value',H[k].astype(np.float32));me.materials.append(m);o=D.objects.new('井盖_路',me);_col().objects.link(o);o.location=(x,y,z+dz);o.rotation_euler[2]=rot;return o
def _blocks(X,Y,c,seed):
    """render script"""
    gx,gy=X/c,Y/c;I,J=np.floor(gx).astype(np.int64),np.floor(gy).astype(np.int64);b1=np.full_like(X,9.);b2=np.full_like(X,9.);ci=I.copy();cj=J.copy()
    for a in(-1,0,1):
        for b in(-1,0,1):
            i,j=I+a,J+b;d=np.hypot(gx-i-.15-.7*_h(i,j,seed),gy-j-.15-.7*_h(i,j,seed+1));n=d<b1;b2=np.where(n,b1,np.minimum(b2,d));ci=np.where(n,i,ci);cj=np.where(n,j,cj);b1=np.where(n,d,b1)
    return [_h(ci,cj,seed+k) for k in(2,3,4,5)],(b2-b1)*c,gx-ci-.5,gy-cj-.5
def snowbank(path,width=.42,height=.22,seed=1,gaps=(),c=.018):
    """render script"""
    P=np.array(path,float);w=width;m=w+.55;x0,x1=P[:,0].min()-m,P[:,0].max()+m;y0,y1=P[:,1].min()-.2,P[:,1].max()+.2;X,Y=np.meshgrid(np.arange(x0,x1,c),np.arange(y0,y1,c));d=np.full_like(X,9.);R=np.zeros_like(X);run=0.
    for a,b in zip(P[:-1],P[1:]):_,q,t=_seg(X,Y,a,b);k=q<d;d=np.where(k,q,d);R=np.where(k,run+t,R);run+=math.hypot(*(b-a))
    lo=fbm(R*.45,R*0+seed,seed+3,3,.6);lo=np.clip((lo-.5)*1.8+.5,0,1);f2=fbm(X*2.6,Y*2.6,seed+11,3,.5);f3=fbm(X*13,Y*13,seed+17,3,.55);sh=slush_h(X,Y,c)
    B,be,bx,by=_blocks(X+(f2-.5)*.10,Y+(f3-.5)*.03,.27,seed+40);g=ss(np.minimum(Y-y0,y1-Y),.1,.8)
    for a,b in gaps:g=g*ss(np.maximum(a-Y,Y-b)+(f2-.5)*.7,-.05,.5)
    half=w*(.40+.75*lo)*(.25+.75*g)+(B[0]-.5)*.13+(f2-.5)*.14+(f3-.5)*.018;steep=1.5+1.6*B[1]
    topz=height*(.45+.85*lo)*g*(1+(B[2]-.5)*.42)+(B[0]-.5)*.05*bx+(B[3]-.5)*.06*by+(f2-.5)*.05;an=(B[1]-.5)*1.6;pit=.030+.022*B[2];sc=np.abs(((bx*np.cos(an)+by*np.sin(an))*.27/pit+f3*.5)%1-.5)*2;T=np.minimum(topz,(half-d)*steep)-.011*ss(sc,.55,1.)*ss(B[0],.25,.5)*ss(f3,.30,.50)-.026*ss(be,.022,.0)*ss(B[3],.2,.6)
    G=np.random.default_rng(seed+5);so=_sole()
    for _ in range(int(run*.9)):
        r=G.uniform(0,run);q=0
        for a,b in zip(P[:-1],P[1:]):
            L=math.hypot(*(b-a))
            if r<=q+L:ct=a+(b-a)*(r-q)/L;break
            q+=L
        st=Step.__new__(Step);st.x,st.y=ct[0]+G.uniform(-.13,.13),ct[1];st.s,st.sc,st.kind=G.choice([-1,1]),1.,int(G.integers(0,3));h=G.uniform(0,6.28);st.c,st.sn=math.cos(h),math.sin(h);i0,j0=int((st.x-x0)/c),int((st.y-y0)/c);q_=int(.24/c);W_=slice(max(0,j0-q_),j0+q_+1),slice(max(0,i0-q_),i0+q_+1);tr,sd=st.look(*st.local(X[W_],Y[W_]));T[W_]-=ss(sd,.012,-.008)*G.uniform(.015,.045)*(.75+.25*tr)
    T=T+((sh-.4)*.022+(f3-.5)*.030+(fbm(X*38,Y*38,seed+61,2)-.5)*.012)*ss(T,.01,.05)
    for ax in(0,1):T=(np.roll(T,1,ax)+2*T+np.roll(T,-1,ax))/4
    crust=.007*ss(d,half+.20,half-.02)*ss(f2,.38,.62)*g;T=np.maximum(np.maximum(T,crust),0)
    Z,Q=_road_fast(X,Y,c)
    for ax in(0,1):Z=np.maximum(Z,np.maximum(np.roll(Z,2,ax),np.roll(Z,-2,ax)))
    for ax in(0,1):Z=sum(np.take(Z,np.clip(np.arange(Z.shape[ax])+k,0,Z.shape[ax]-1),ax) for k in range(-4,5))/9
    skirt=ss(d,half+.42*g,half+.20*g)*ss(g,.05,.3);keep=(skirt>.02)|(T>.002);Z=Z+.005*ss(skirt,0,.35)-.02*ss(skirt,.25,0);Zt=Z+T;gy,gx=np.gradient(Zt,c);o=np.zeros_like(X)
    top=ss(T/height,.55,.95);I=np.clip(.95-.50*top*ss(f2,.42,.58)+.1*(f3-.5),0,1);Wt=np.where(T<.01,skirt*(.55+.6*f2),.25)
    F=dict(Z=Z,T=T,W=Wt,I=I,P=o,K=np.where(T>.012,.35,0.),NX=-gx,NY=-gy,U=o+2.4,R=o,TS=o);W=X.shape[1];J,Ii=np.mgrid[0:X.shape[0]-1,0:W-1];a=(J*W+Ii).ravel();Qd=np.stack([a,a+1,a+W+1,a+W],-1);k=keep.ravel()[Qd].any(1);ids,inv=np.unique(Qd[k],return_inverse=True)
    me=_mesh('路边雪堆',X.ravel()[ids],Y.ravel()[ids],{k:v.ravel()[ids] for k,v in F.items()},inv.reshape(-1,4));ob=D.objects.new('路边雪堆',me);_col().objects.link(ob)
    n=int(run*60);j=G.integers(0,X.shape[0],n);i=G.integers(0,W,n);p=(G.uniform(0,1,n)<np.exp(-((d[j,i]-half[j,i]-.05)/.09)**2)*g[j,i]);i,j=i[p],j[p];rr=.005+.030*G.uniform(0,1,len(i))**3
    if len(i):clods('路边雪块',X[j,i],Y[j,i],Zt[j,i]+rr*.3,rr,seed,dirt=G.uniform(.45,.95,len(i)))
    n=int(run*(2600 if c<.03 else 500));j=G.integers(0,X.shape[0],n);i=G.integers(0,W,n);p=(T[j,i]>.03)&(G.uniform(0,1,n)<ss(fbm(X[j,i]*4,Y[j,i]*4,seed+71,3),.38,.62));i,j=i[p],j[p];rr=(.0022 if c<.03 else .005)+.015*G.uniform(0,1,len(i))**3.5
    if len(i):clods('路边雪冰碴',X[j,i],Y[j,i],Zt[j,i]-rr*.15,rr,seed+1,dirt=np.where(G.uniform(0,1,len(i))<.30,.05,G.uniform(.5,1.,len(i))),facet=True)
    return ob
BANKS=(([(-8.15,14.6),(-8.2,28.9)],.012),([(-8.1,36.6),(-8.1,62)],.04),([(-8.2,-62),(-8.1,-30)],.04),([(-8.1,-30),(-8.2,-14.6)],.012),([(8.2,-62),(8.15,-14.6)],.04),([(8.15,14.6),(8.2,62)],.04))
def apply_street(neon=1.,sss=.12,manholes=((-3.6,16.4),(1.3,-6.2)),banks=BANKS):
    """render script"""
    m=D.materials.get('街面_雪') or street_mat(neon,sss)
    for n in ROADS:
        o=D.objects.get(n)
        if o:
            for i in range(len(o.material_slots)):o.data.materials[i]=m
    if banks and D.objects.get('雪堆'):D.objects['雪堆'].hide_render=True
    if not D.objects.get('路边雪堆'):
        for i,(p,c) in enumerate(banks):snowbank(p,seed=3+i*7,c=c)
    for i,p in enumerate(manholes if not D.objects.get('井盖_路') else ()):manhole(*p,rot=i*1.1+.3)
    return m
