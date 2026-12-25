"""render script"""
import bpy,math,os,random,bmesh
import numpy as np
from mathutils import Vector,Matrix,Euler
D=bpy.data;rad=math.radians
BLEND=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','sets','s15_props.blend')
NAMES=['铁桶1','铁桶2','铁桶3','火炉桶','轮胎','轮毂','垃圾袋','纸箱','塑料筐1','塑料筐3','水泥墩1','水泥墩2','垃圾桶','木箱1','木箱2','锈罐','水泥袋','营养土袋','营养土袋平','塑料桶','塑料箱','铁丝网','消防栓','木栅','大水瓶','清洁剂桶','铁架','盖布的车','石头','石块']
def _link(o,parent=None):
    c=D.collections.get('真东西')
    if not c:c=D.collections.new('真东西');bpy.context.scene.collection.children.link(c)
    c.objects.link(o)
    if parent:o.parent=parent
    return o
def _img(n):
    i=D.images.get(n)
    if not i:
        with D.libraries.load(BLEND) as (a,b):b.images=[n]
        i=D.images[n]
    return i

class X:
    t=None
    def __init__(s,k):s.k=k
    def _(s,op,b=None,c=None,cl=False):
        n=X.t.nodes.new('ShaderNodeMath');n.operation=op;n.hide=True;n.use_clamp=cl
        for i,v in enumerate((s,b,c)):
            if v is None:continue
            if isinstance(v,X):X.t.links.new(v.k,n.inputs[i])
            else:n.inputs[i].default_value=v
        return X(n.outputs[0])
    def __add__(s,o):return s._('ADD',o)
    def __sub__(s,o):return s._('SUBTRACT',o)
    def __mul__(s,o):return s._('MULTIPLY',o)
    def __truediv__(s,o):return s._('DIVIDE',o)
    def __rsub__(s,o):return s*-1+o
    __radd__=__add__;__rmul__=__mul__
    def max(s,o):return s._('MAXIMUM',o)
    def min(s,o):return s._('MINIMUM',o)
    def abs(s):return s._('ABSOLUTE')
    def exp(s):return s._('EXPONENT')
    def pow(s,o):return s._('POWER',o)
    def sat(s):return s.max(0).min(1)
    def step(s,a,b):q=((s-a)/(b-a)).sat();return q*q*(q*-2+3)
def _n(kind,ins=None,**kw):
    n=X.t.nodes.new(kind);n.hide=True
    for k,v in kw.items():setattr(n,k,v)
    for k,v in (ins or {}).items():
        s=n.inputs[k]
        if isinstance(v,X):X.t.links.new(v.k,s)
        elif isinstance(v,(int,float)) and s.type in('RGBA','VECTOR'):s.default_value=(v,)*len(s.default_value)
        else:s.default_value=v
    return n
def _xyz(v):n=_n('ShaderNodeSeparateXYZ',{0:v});return [X(o) for o in n.outputs]
def _vec(a,b,c=0.):return X(_n('ShaderNodeCombineXYZ',{0:a,1:b,2:c}).outputs[0])
def _noise(v,scale=1,detail=3,rough=.55,dist=0):n=_n('ShaderNodeTexNoise',{'Vector':v,'Scale':scale,'Detail':detail,'Roughness':rough,'Distortion':dist});return X(n.outputs[0])
def _tex(name,v):n=_n('ShaderNodeTexImage',{0:v});n.image=_img(name);return X(n.outputs[0])
def _mix(f,a,b):
    n=_n('ShaderNodeMix',data_type='RGBA');I=[i for i in n.inputs if i.type=='RGBA'];L=X.t.links.new
    L(f.k,n.inputs[0]) if isinstance(f,X) else setattr(n.inputs[0],'default_value',f)
    for s,v in zip(I,(a,b)):
        if isinstance(v,X):L(v.k,s)
        else:s.default_value=(*v,1) if len(v)==3 else v
    return X(next(o for o in n.outputs if o.type=='RGBA'))
def _mul(a,b):return X(_n('ShaderNodeVectorMath',{0:a,1:b},operation='MULTIPLY').outputs[0])
def _wm(v,sc,off=(0,0,0),rot=0):return X(_n('ShaderNodeMapping',{0:v,1:off,2:(0,0,rot),3:(sc,sc,sc) if isinstance(sc,(int,float)) else sc}).outputs[0])

_H={}
def _hmap(n):
    if n not in _H:
        i=_img(n);w,h=i.size;a=np.empty(w*h*i.channels,np.float32);i.pixels.foreach_get(a);a=a.reshape(h,w,i.channels)[:,:,0]
        a=(a+np.roll(a,1,0)+np.roll(a,1,1)+np.roll(np.roll(a,1,0),1,1))/4;lo,hi=np.percentile(a,(1,99));_H[n]=np.clip((a-lo)/(hi-lo),0,1)
    return _H[n]
def _samp(n,x,y,tile,rot=0.):
    a=_hmap(n);h,w=a.shape;c,s=math.cos(rot),math.sin(rot);u=((x*c-y*s)/tile%1)*w;v=((x*s+y*c)/tile%1)*h
    i=np.floor(u).astype(np.int32);j=np.floor(v).astype(np.int32);fu=(u-i).astype(np.float32);fv=(v-j).astype(np.float32);i%=w;j%=h;i1=(i+1)%w;j1=(j+1)%h
    return (a[j,i]*(1-fu)+a[j,i1]*fu)*(1-fv)+(a[j1,i]*(1-fu)+a[j1,i1]*fu)*fv
_LAT=np.random.RandomState(15).rand(256,256).astype(np.float32)
def _fb(x,y,size,seed=0,octv=4,gain=.5):
    r=0.;amp=1.;tot=0.
    for o in range(octv):
        u=x/size*2**o+seed*17.31+o*5.7;v=y/size*2**o+seed*9.17+o*3.3;i=np.floor(u).astype(np.int64);j=np.floor(v).astype(np.int64);fu=u-i;fv=v-j;fu=fu*fu*(3-2*fu);fv=fv*fv*(3-2*fv);i&=255;j&=255;i1=(i+1)&255;j1=(j+1)&255
        r=r+amp*((_LAT[j,i]*(1-fu)+_LAT[j,i1]*fu)*(1-fv)+(_LAT[j1,i]*(1-fu)+_LAT[j1,i1]*fu)*fv);tot+=amp;amp*=gain
    return (r/tot).astype(np.float32)
def _ss(a,b,t):q=np.clip((t-a)/(b-a),0,1);return q*q*(3-2*q)
def _xform(o,frames,step=2):
    """render script"""
    ad=o.animation_data;out=[];fcs=[]
    if ad and ad.action:
        for l in ad.action.layers:
            for st in l.strips:
                for b in st.channelbags:fcs+=[f for f in b.fcurves if b.slot==ad.action_slot or True]
    S=bpy.context.scene;R=range(S.frame_start,S.frame_end+1,step)
    if o.parent is None and not o.constraints and fcs:
        g={(f.data_path,f.array_index):f for f in fcs};q=o.rotation_mode=='QUATERNION'
        for f in R:
            v=lambda p,i,d:g[(p,i)].evaluate(f) if (p,i) in g else d
            loc=Vector([v('location',i,o.location[i]) for i in range(3)]);rot=(None if q else Euler([v('rotation_euler',i,o.rotation_euler[i]) for i in range(3)],o.rotation_mode if len(o.rotation_mode)==3 else 'XYZ'))
            out.append(Matrix.Translation(loc)@(rot.to_matrix().to_4x4() if rot else Matrix.Identity(4)))
    else:
        c=S.frame_current
        for f in list(R)[::3]:S.frame_set(f);out.append(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.copy())
        S.frame_set(c)
    return out
ST={'bruckner':dict(x=4.75,cover=.36,thick=.020,old=[(-1.7,.22,1),(1.75,.3,2),(-1.2,.35,3)],main=-1.7,dirt=.80),
    'hunts':dict(x=7.7,cover=.80,thick=.036,old=[(0,.18,1),(.35,.5,2),(-3.3,.5,3),(3.4,.45,4),(-.5,.7,5)],main=0.,dirt=.52)}
def _surface(C,x,y,tr,fine,x0,x1,ya,yb):
    """render script"""
    asp=(_samp('P_沥青_高',x,y,2.6)-.6)*.009+(_fb(x,y,3.1,2,2)-.5)*.012
    big=_fb(x,y,2.6,3);mid=_fb(x,y,.55,4);sm=_fb(x,y,.14,5,3)
    rut=np.zeros_like(x);berm=np.zeros_like(x);side=np.full_like(x,9.)
    for xs,w in tr:
        d=np.abs(x-xs(y)+(mid-.5)*.05);rut=np.maximum(rut,w*np.exp(-(d/.135)**4));berm=np.maximum(berm,w*np.exp(-((d-.225)/.075)**2));side=np.minimum(side,d)
    cover=_ss(1-C['cover']-.16,1-C['cover']+.13,big*.66+mid*.34+.10*(berm-rut))
    t=C['thick']*cover*(.45+1.1*mid);c=_samp('P_碎雪_高',x,y,1.15,.4);s2=_samp('P_净雪_高',x,y,1.9,1.1)
    t=t*(1-.90*rut)+.022*berm*cover*(.35+mid)+cover*((c-.4)*(.007+.026*berm+.018*_ss(.55,.75,_fb(x,y,.9,8,3)))+(s2-.5)*.011)*(1-.75*rut)
    mt=_samp('P_泥辙_高',x,y,2.0,.03);t+=rut*cover*(mt-.35)*.013
    if fine:
        dx=np.zeros_like(x)
        for xs,w in tr[:2]:
            d=x-xs(y);k=np.exp(-(d/.115)**6);q=(y/.034+np.abs(d)*9)%1;t+=k*cover*.0045*(_ss(.0,.16,q)*(1-_ss(.5,.66,q))-.5)*(mid>.42)

    g=_fb(x,y,.055,11,2);t+=.018*_ss(.70,.86,g)*(.25+.75*np.clip(berm+cover*.4,0,1))*(1-.8*rut)
    t=np.maximum(t,0);snow=_ss(.0015,.0085,t);z=.007+asp+t
    lvl=.0065+.007*(_fb(x,y,2.1,13,2)-.5);pud=_ss(.0,.0022,lvl-z)*(1-snow);z=np.maximum(z,lvl-.0006*(1-pud))
    wet=np.clip(_ss(.40,.62,_fb(x,y,1.3,14))*.75+pud+.35*rut,0,1)
    dirt=np.clip(C['dirt']+.55*(big-.5)+.42*rut+.25*berm-.9*(t-C['thick']*.8)/C['thick']*.35+.5*(sm-.5),0,1)
    e=np.minimum(np.minimum(x-x0,x1-x),np.minimum(y-ya,yb-y));z-=.10*(1-_ss(.02,.38,e+.30*(mid-.5)))
    return z,snow,wet,dirt,pud
def _roadmat():
    m=D.materials.get('P_近景路面')
    if m:return m
    m=D.materials.new('P_近景路面');m.use_nodes=True;X.t=t=m.node_tree;L=t.links.new;b=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED')
    pos=X(_n('ShaderNodeNewGeometry').outputs['Position']);at=lambda n:X(_n('ShaderNodeAttribute',attribute_name=n).outputs['Fac'])
    snow,wet,dirt,pud=at('雪'),at('湿'),at('脏'),at('洼')
    ua=_wm(pos,1/2.6);uc=_wm(pos,1/1.15,rot=.4);us=_wm(pos,1/1.9,rot=1.1);hc=_tex('P_碎雪_高',uc);ns=_noise(pos,7,5)
    f=(snow+(hc-.36)*.55*(1-(snow-.5).abs()*2)+(ns-.5)*.5*(1-(snow-.5).abs()*2)).step(.36,.62)
    asp=_mix(wet*.72,_tex('P_沥青_色',ua),(0,0,0));asp=_mix(_noise(pos,1.1,4).step(.45,.75)*.35,asp,(.05,.045,.04))

    d2=(dirt+(_noise(pos,3.2,6,.65)-.5)*.9).sat();gr=_noise(pos,95,2).step(.60,.72)*d2
    sn=_mul(_mix(d2,(.80,.82,.86),(.175,.150,.125)),_mix(.55,(1,1,1),_tex('P_净雪_色',us)));sn=_mix(gr*.75,sn,(.035,.028,.022))
    ice=_noise(pos,2.3,3).step(.55,.7)*wet
    L(_mix(f,asp,sn).k,b.inputs['Base Color'])
    ra=(_tex('P_沥青_糙',ua)*(1-wet*.55)*(1-pud))+pud*.035;rs=(_tex('P_净雪_糙',us)*.35+.52)*(1-ice*.55);L((ra*(1-f)+rs*f).k,b.inputs['Roughness'])
    b.inputs['Specular IOR Level'].default_value=.5
    def nm(n,uv,k):q=_n('ShaderNodeNormalMap',{1:_tex(n,uv)},space='TANGENT',uv_map='UVMap');(L(k.k,q.inputs[0]) if isinstance(k,X) else setattr(q.inputs[0],'default_value',k));return X(q.outputs[0])
    N=_mix(f,nm('P_沥青_法',ua,(1-pud)*(1-wet*.3)*1.1),nm('P_碎雪_法',uc,.75));bp=_n('ShaderNodeBump',{'Height':_noise(pos,170,3)*f*.5+hc*f*.2,'Normal':N});bp.inputs['Strength'].default_value=.5;bp.inputs['Distance'].default_value=.004
    L(bp.outputs[0],b.inputs['Normal']);return m
def _attrs(me,d):
    for k,v in d.items():a=me.attributes.new(k,'FLOAT','POINT');a.data.foreach_set('value',np.asarray(v,np.float32))
def road(st,y0,y1,cam=None,cars=(),budget=2.2e6,x=None,snow=None,dirt=None,chunks=1.):
    """render script"""
    C=dict(ST[st]);C.update({k:v for k,v in(('cover',snow),('dirt',dirt)) if v is not None});x0,x1=x or(-C['x'],C['x']);ya,yb=min(y0,y1),max(y0,y1);R=random.Random(1500)

    tr=[]
    for r in cars:
        M=_xform(r,None);w=.83 if 'HEARSE' in r.name or '灵车' in r.name else .87
        for sx in(-w,w):
            P=sorted((q.y,q.x) for m in M for q in(m@Vector((sx,1.0,0)),));Y=np.array([p[0] for p in P]);Xs=np.array([p[1] for p in P])
            if Y[-1]-Y[0]<3:continue
            tr.append(((lambda y,Y=Y,Xs=Xs:np.interp(y,Y,Xs)),1.))
    for c,wob,sd in C['old']:
        for sx in(-.84,.84):tr.append(((lambda y,c=c,wob=wob,sd=sd,sx=sx:c+sx+wob*(np.sin(y*.043+sd*2.1)+.6*np.sin(y*.101+sd*4.7))),.75 if cars else 1.))

    cp=None
    if cam:cp=np.array([m.translation[:] for m in _xform(cam,None)],np.float32)
    T=2.;nx=max(1,round((x1-x0)/T));ny=max(1,round((yb-ya)/T));TX=(x1-x0)/nx;TY=(yb-ya)/ny;lev={}
    for i in range(nx):
        for j in range(ny):
            cx,cy=x0+(i+.5)*TX,ya+(j+.5)*TY
            d=2. if cp is None else float(np.sqrt(np.maximum(np.abs(cp[:,0]-cx)-TX/2,0)**2+np.maximum(np.abs(cp[:,1]-cy)-TY/2,0)**2+cp[:,2]**2).min());lev[i,j]=1 if d<1.6 else 1.7 if d<3.2 else 3 if d<7 else 6 if d<16 else 12
    q=sum(TX*TY/l**2 for l in lev.values());h0=max(.0065,math.sqrt(q/budget));VV=[];FF=[];A=[[],[],[],[]];UV=[];off=0
    for (i,j),l in lev.items():
        n=max(4,int(math.ceil(TX/(h0*l))));m=max(4,int(math.ceil(TY/(h0*l))));gx=x0+(i+np.arange(-1,n+2).clip(0,n)/n)*TX;gy=ya+(j+np.arange(-1,m+2).clip(0,m)/m)*TY;XX,YY=np.meshgrid(gx,gy);XX=XX.ravel();YY=YY.ravel()
        z,s,w,dd,pu=_surface(C,XX,YY,tr,h0*l<.016,x0,x1,ya,yb);W=n+3;Hh=m+3;ii,jj=np.meshgrid(np.arange(W),np.arange(Hh));sk=((ii==0)|(ii==W-1)|(jj==0)|(jj==Hh-1)).ravel();z=np.where(sk,z-.05,z)
        VV.append(np.stack([XX,YY,z],1).astype(np.float32));a=(jj[:-1,:-1]*W+ii[:-1,:-1]).ravel()+off;FF.append(np.stack([a,a+1,a+W+1,a+W],1));off+=W*Hh
        for k,v in zip(A,(s,w,dd,pu)):k.append(v)
    V=np.concatenate(VV);F=np.concatenate(FF).astype(np.int32);me=D.meshes.new('P_近景路面');me.vertices.add(len(V));me.vertices.foreach_set('co',V.ravel());me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.ravel());me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,F.size,4,dtype=np.int32));me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth',np.ones(len(F),bool));_attrs(me,dict(zip(('雪','湿','脏','洼'),(np.concatenate(a) for a in A))));uv=me.uv_layers.new(name='UVMap');uv.data.foreach_set('uv',V[F.ravel()][:,:2].ravel());me.materials.append(_roadmat());out=[_link(D.objects.new('P_近景路面',me))]

    for o in D.objects:
        if o.name.startswith('路面_') and o.type=='MESH' and o.users_scene:
            n=len(o.data.vertices);a=np.empty(n*3,np.float32);o.data.vertices.foreach_get('co',a);a=a.reshape(-1,3);k=(a[:,0]>x0+.45)&(a[:,0]<x1-.45)&(a[:,1]>ya+.45)&(a[:,1]<yb-.45);a[k,2]=np.minimum(a[k,2],-.04);o.data.vertices.foreach_set('co',a.ravel());o.data.update()

    rs=np.random.RandomState(77);N=int(min(26000,(yb-ya)*70)*chunks)
    if N:
        bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1);iv=np.array([v.co[:] for v in bm.verts],np.float32);ifc=np.array([[v.index for v in f.verts] for f in bm.faces],np.int32);bm.free();K=[]
        for k in range(12):
            v=iv.copy()
            for _ in range(7):
                n=rs.normal(size=3);n/=np.linalg.norm(n);h=rs.uniform(.35,.8);d=v@n;v-=np.outer(np.maximum(d-h,0),n)
            K.append(v*rs.uniform(.6,1.2,3)+rs.normal(0,.03,v.shape))
        py=rs.uniform(ya+.5,yb-.5,N);ti=rs.randint(0,len(tr),N);px=np.empty(N)
        for k,(xs,w) in enumerate(tr):s=ti==k;px[s]=xs(py[s])
        fr=rs.rand(N)<.35;px=np.where(fr,rs.uniform(x0+.5,x1-.5,N),px+np.sign(rs.rand(N)-.5)*(.20+np.abs(rs.normal(0,.11,N))));s=(px>x0+.5)&(px<x1-.5);px,py=px[s],py[s];N=len(px)
        sz=np.minimum(.0045*rs.rand(N)**-.62,.038);z,sn,_,dd,_=_surface(C,px,py,tr,False,x0,x1,ya,yb);n=len(iv);V=np.empty((N,n,3),np.float32)
        for i in range(N):
            a=rs.uniform(0,6.283);ca,sa=math.cos(a),math.sin(a);v=K[i%12]*sz[i];V[i,:,0]=v[:,0]*ca-v[:,1]*sa+px[i];V[i,:,1]=v[:,0]*sa+v[:,1]*ca+py[i];V[i,:,2]=v[:,2]*.75+z[i]+sz[i]*.35
        V=V.reshape(-1,3);F=(ifc[None]+np.arange(N)[:,None,None]*n).reshape(-1,3);me=D.meshes.new('P_冰碴');me.vertices.add(len(V));me.vertices.foreach_set('co',V.ravel());me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.ravel());me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,F.size,3,dtype=np.int32));me.update(calc_edges=True)
        _attrs(me,{'雪':np.ones(len(V)),'湿':np.repeat(rs.rand(N),n),'脏':np.repeat(np.clip(dd+rs.uniform(-.35,.25,N),0,1),n),'洼':np.zeros(len(V))});uv=me.uv_layers.new(name='UVMap');uv.data.foreach_set('uv',V[F.ravel()][:,:2].ravel());me.materials.append(_roadmat());out.append(_link(D.objects.new('P_冰碴',me)))
    print(f'# P.road {st} y {ya}..{yb}  顶点 {len(out[0].data.vertices)/1e6:.2f} 百万  最细 {h0*1000:.0f} 毫米');return out

def _over(m,mask,col,rough=.8,coat=True):
    """render script"""
    L=X.t.links.new;b=next(n for n in X.t.nodes if n.type=='BSDF_PRINCIPLED')
    def cur(s):return X(s.links[0].from_socket) if s.is_linked else (tuple(s.default_value) if s.type=='RGBA' else s.default_value)
    s=b.inputs['Base Color'];L(_mix(mask,cur(s),col).k,s)
    for n,v in(('Roughness',rough),('Metallic',0.),('Coat Weight',0.)):
        s=b.inputs[n];c=cur(s)
        if n!='Roughness' and not isinstance(c,X) and c==v:continue
        L(((1-mask)*c+mask*v).k,s)
    e=b.inputs['Emission Strength']
    if e.is_linked or e.default_value>0:L(((1-mask*.6)*cur(e)).k,e)
CAR={'灵车':dict(front=-1.36,rear=2.84,back=3.55,nose=-2.2,wide=.86,ws=(1.11,.46,.78,.60)),'育空':dict(front=-1.62,rear=1.58,back=2.45,nose=-2.7,wide=.94,ws=(1.20,.56,.84,.68))}
def _carmask(root,C,amt):
    v=X(_n('ShaderNodeTexCoord',object=root).outputs['Object']);x,y,z=_xyz(v);blot=_noise(v,2.4,5,.6);fine=_noise(v,17,4,.7)
    low=1-(z+(blot-.5)*.55+(fine-.5)*.12).step(.30,1.02)
    def arch(yc):
        d=((y-yc-.10)*(y-yc-.10)*.55+(z-.42)*(z-.42))._('SQRT');return (1-(d+(blot-.5)*.25).step(.40,.86))*x.abs().step(.45,.70)
    rear=(y+(z-1)*-.25+(blot-.5)*.5).step(C['back']-.45,C['back']+.05)*(1-(z+(fine-.5)*.3).step(.95,1.55))
    ar=arch(C['front']).max(arch(C['rear']));run=_noise(_vec(y*13,x*13,z*.55),1,2).step(.56,.70)*(1-low*.4)
    film=(low*.80).max(ar*.92).max(rear*.80)+.10+blot*.10;film=film*(fine*.55+.72)*(1-run*.45)
    vo=_n('ShaderNodeTexVoronoi',{'Vector':v,'Scale':62});vr=_xyz(X(vo.outputs['Color']))[0];v2=_n('ShaderNodeTexVoronoi',{'Vector':_vec(x,y*.45,z),'Scale':24});vs=_xyz(X(v2.outputs['Color']))[0]
    w=(low*.55+ar*.8+rear*.5).sat();dots=((X(vo.outputs['Distance'])<0) if False else (1-X(vo.outputs['Distance']).step(.16,.30))*vr.step(.93,.95)*0+(1-(X(vo.outputs['Distance'])/(vr*.32+.02)).step(.8,1.1))*((w*.75+.06)-_xyz(X(vo.outputs['Color']))[1]).step(-.02,.02))
    big=(1-(X(v2.outputs['Distance'])/(vs*.26+.03)).step(.75,1.1))*((w*.42)-_xyz(X(v2.outputs['Color']))[1]).step(-.02,.02)
    spots=dots.max(big);crust=(1-(z+(fine-.5)*.16+(blot-.5)*.14).step(.24,.36))*x.abs().step(.5,.72);crust=crust.max((ar-.72).step(0,.18)*(fine.step(.45,.6))*.8)
    return v,x,y,z,film.sat()*amt,(spots*amt).sat(),(crust*amt).sat(),blot,fine
def dirty_car(root,amount=1.,frost=1.,crust=True):
    """render script"""
    kind='育空' if root.name.startswith('育空') else '灵车';C=CAR[kind];ms=set()
    for o in [root]+list(root.children_recursive):
        if o.type=='MESH':ms|={m for m in o.data.materials if m}
    skip=('H_interior','H_velvet','H_headcloth','H_leather','H_wood','H_cluster','H_center','H_deck','H_domelamp','H_steel','育空_内饰','弹孔','玻璃','TXT','P_','LOOK','气囊','PETAL','KIT')
    for m in sorted(ms,key=lambda m:m.name):
        if m.name.startswith(skip) or m.get('p_dirty') or not m.node_tree:continue
        X.t=t=m.node_tree;ou=next((n for n in t.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output),None)
        if not ou or not ou.inputs[0].is_linked:continue
        src=ou.inputs[0].links[0].from_node;gl=any(k in m.name for k in('glass','tint','风挡','黑膜'));lens=any(k in m.name for k in('lens','灯罩','whitelamp','tail','大灯','尾灯','红罩','日行灯','amber','琥珀'))
        v,x,y,z,film,spots,crs,blot,fine=_carmask(root,C,amount*(.62 if lens else 1))
        salt=_mix(blot.step(.35,.7),(.30,.285,.265),(.105,.088,.070));col=_mix(spots*.85,salt,(.055,.043,.032));col=_mix(crs,col,_mix(fine.step(.4,.7),(.62,.64,.68),(.20,.18,.16)))
        if src.type=='BSDF_PRINCIPLED':
            wh='rubber' in m.name or '轮胎' in m.name or 'rim' in m.name or '哑银' in m.name
            mk=((film*(.78 if wh else 1)).max(spots*.92)).max(crs*(0 if wh else 1)).sat();_over(m,mk,col,.82)
        elif gl:
            z0,h,w0,w1=C['ws'];q=((z-z0)/h).sat();fr=(y).step(.15,-.1);e=x.abs()/(q*(w1-w0)+w0);rag=(_noise(v,9,6,.7,.8)-.5)*.42+(_noise(v,60,4,.7)-.5)*.16
            f=((e+rag).step(.80,1.0)).max((q*-1+.20+rag*.55).step(0,.16)).max((q+rag*.5).step(.90,1.06)*.8)*fr*x.abs().step(.90,.80);sf=(q*-1+.16+rag*.4).step(0,.14)*(1-fr*x.abs().step(.9,.8))*.8
            mk=((f.max(sf))*frost).max(film*.30).max(spots*.75).sat()*.93
            if '黑膜' in m.name or 'tint' in m.name:mk=(film*.75).max(spots*.85).max(sf*frost).sat()*.9
            bd=_n('ShaderNodeBsdfDiffuse',{0:_mix((f.max(sf)*frost).step(.2,.6),col,(.58,.63,.70))});tl=_n('ShaderNodeBsdfTranslucent',{0:(.45,.5,.56,1)});ad=_n('ShaderNodeMixShader',{0:.35});t.links.new(bd.outputs[0],ad.inputs[1]);t.links.new(tl.outputs[0],ad.inputs[2])
            mx=_n('ShaderNodeMixShader',{0:mk});t.links.new(src.outputs[0],mx.inputs[1]);t.links.new(ad.outputs[0],mx.inputs[2]);t.links.new(mx.outputs[0],ou.inputs[0])
        else:continue
        m['p_dirty']=1
    if not crust:return []

    rs=np.random.RandomState(9);inv=None;pts=[];nor=[];wt=[]
    for o in root.children_recursive:
        if o.type!='MESH' or not(o.name.startswith(('BODY','DOOR_','育空_车身'))):continue
        M=root.matrix_world.inverted()@o.matrix_world;n=len(o.data.polygons);c=np.empty(n*3,np.float32);a=np.empty(n,np.float32);nn=np.empty(n*3,np.float32);o.data.polygons.foreach_get('center',c);o.data.polygons.foreach_get('area',a);o.data.polygons.foreach_get('normal',nn)
        R_=np.array(M.to_3x3());c=c.reshape(-1,3)@R_.T+np.array(M.translation);nn=nn.reshape(-1,3)@R_.T;s=(np.abs(c[:,0])>C['wide']-.16)&(c[:,2]>.17)&(c[:,2]<.46)&(nn[:,0]*np.sign(c[:,0])>.15)
        ar=np.minimum(np.hypot(c[:,1]-C['front'],c[:,2]-.38),np.hypot(c[:,1]-C['rear'],c[:,2]-.38));w=np.where(c[:,2]<.36,1.,0.)+1.8*np.exp(-((ar-.44)/.05)**2);pts.append(c[s]);nor.append(nn[s]);wt.append((np.maximum(a,2e-5)*w)[s])
    if not pts or not sum(len(p) for p in pts):return []
    P=np.concatenate(pts);Nn=np.concatenate(nor);w=np.concatenate(wt).astype(np.float64);w/=w.sum();N=int(1500*amount);ix=rs.choice(len(P),N,p=w);bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1);iv=np.array([q.co[:] for q in bm.verts],np.float32);ifc=np.array([[q.index for q in f.verts] for f in bm.faces],np.int32);bm.free();n=len(iv)
    sz=np.minimum(.007*rs.rand(N)**-.5,.030);V=np.empty((N,n,3),np.float32)
    for i,k in enumerate(ix):
        j=iv*(1+.30*(_fb(iv[:,0]*3+i,iv[:,1]*3+iv[:,2]*2,1.,1,2)-.5)[:,None]*2)*sz[i];j[:,1]*=1.7;j[:,2]*=rs.uniform(.7,1.5);j[:,0]*=.55;V[i]=j+P[k]+Nn[k]*sz[i]*.12+np.array([0,rs.normal(0,.012),rs.normal(0,.006)])
    me=D.meshes.new('P_雪壳');me.from_pydata(V.reshape(-1,3).tolist(),[],(ifc[None]+np.arange(N)[:,None,None]*n).reshape(-1,3).tolist());me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
    m=D.materials.get('P_雪壳')
    if not m:
        m=D.materials.new('P_雪壳');m.use_nodes=True;X.t=m.node_tree;b=next(q for q in X.t.nodes if q.type=='BSDF_PRINCIPLED');v=X(_n('ShaderNodeTexCoord').outputs['Object']);q=_noise(v,9,5,.65).step(.35,.68);X.t.links.new(_mix(q,(.50,.51,.53),(.13,.11,.09)).k,b.inputs['Base Color']);b.inputs['Roughness'].default_value=.62;bp=_n('ShaderNodeBump',{'Height':_noise(v,240,3)});bp.inputs['Distance'].default_value=.003;X.t.links.new(bp.outputs[0],b.inputs['Normal'])
    me.materials.append(m);o=_link(D.objects.new('P_雪壳_'+kind,me),root);return [o]
def dirty_trucks(amount=1.):
    """render script"""
    for m in D.materials:
        if m.get('p_dirty') or not m.users or not m.name.startswith(('挂车蒙皮','侧裙铁皮','裙边铝','卡车_铝','挂车_不锈钢','卡车_漆')) or not m.node_tree:continue
        X.t=t=m.node_tree;b=next((n for n in t.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if not b:continue
        sk=m.name.startswith(('侧裙','裙边'));v=X(_n('ShaderNodeTexCoord').outputs['Object']);x,y,z=_xyz(v);p=_vec(y+x,z);blot=_noise(v,.9,6,.62);fine=_noise(v,11,5,.7)
        bot=1-(z+(blot-.5)*1.1).step(.35 if sk else 1.05,1.25 if sk else 2.7)
        run=_noise(_vec((y+x)*7.5,0,z*.22),1,4,.6);runs=run.step(.53,.72)*(.35+bot*.65);seam=(((y/1.219)._('FRACT')-.5).abs()).step(.470,.497)
        rust=(blot*.55+fine*.45+bot*.13+seam*.10).step(.60,.70)*(.35+bot*.65);drip=(_noise(_vec((y+x)*26,1,z*.45),1,3).step(.60,.74)*(seam*.8+rust*.4+bot*.35)).sat()
        scr=(_noise(_vec((y+x)*.55,2,z*34),1,5,.75).step(.655,.70)*_noise(_vec((y+x)*.7,5,z*2.4),1,2).step(.50,.62)).sat()
        grime=(bot*.55+runs*.42+blot*.16).sat()*amount;_over(m,grime,_mix(fine.step(.3,.7),(.085,.072,.058),(.17,.155,.135)),.78)
        _over(m,(scr*.8*amount).sat(),(.23,.225,.22),.42);_over(m,((rust*.92).max(drip*.62)*amount).sat(),_mul(_tex('P_锈_色',_wm(p,.8)),(1.25,1.05,.95)),.88)
        s=b.inputs['Normal'];h=_noise(_vec(y*1.15+x,3,z*1.5),1,2)*1.0+scr*-.05+rust*.06;bp=_n('ShaderNodeBump',{'Height':h});bp.inputs['Strength'].default_value=.55*amount;bp.inputs['Distance'].default_value=.055
        if s.is_linked:t.links.new(s.links[0].from_socket,bp.inputs['Normal'])
        t.links.new(bp.outputs[0],s);m['p_dirty']=1

def _asset(n):
    c=D.collections.get('P_'+n)
    if c:return c
    with D.libraries.load(BLEND) as (a,b):b.collections=['P_'+n]
    c=D.collections['P_'+n];S=bpy.context.scene
    for o in c.objects:
        for m in (o.data.materials if o.type=='MESH' else []):
            if not m or m.get('p_dirty') or not m.node_tree or '网' in n:continue
            b=next((q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED'),None)
            if not b:continue
            X.t=m.node_tree;g=_n('ShaderNodeNewGeometry');nz=_xyz(X(g.outputs['Normal']))[2];pos=X(g.outputs['Position']);k=_noise(pos,6,5,.65);pz=_xyz(pos)[2]
            _over(m,((1-(pz+(k-.5)*.3).step(.02,.40))*.62+k.step(.4,.8)*.25).sat(),(.075,.062,.050),.85)
            am=X(_n('ShaderNodeAttribute',attribute_name='P_snow',attribute_type='INSTANCER').outputs['Fac']);_over(m,((nz+(k-.5)*.75).step(.56,.80)*am).sat(),_mix(k.step(.45,.75),(.66,.68,.72),(.30,.27,.24)),.72);m['p_dirty']=1
    return c
def put(name,loc,rot=0.,tip=0.,scale=1.,snow=.8,lean=0.):
    """render script"""
    c=_asset(name);o=D.objects.new('P_'+name,None);o.instance_type='COLLECTION';o.instance_collection=c;_link(o);o.empty_display_size=.1;sx,sy,sz=c['size'] if 'size' in c else(.5,.5,.5);o.rotation_euler=(rad(tip),rad(lean),rad(rot));o.scale=(scale,)*3
    z=math.sin(rad(abs(tip)))*sy/2*scale if tip else 0;o.location=(loc[0],loc[1],(loc[2] if len(loc)>2 else 0)+z);o['P_snow']=float(snow);return o
KIND={'垃圾':(['垃圾袋']*7+['纸箱']*4+['塑料筐1','塑料筐3','塑料箱','大水瓶','大水瓶','清洁剂桶','锈罐','营养土袋','木箱1'],14),'工地':(['水泥墩2','水泥墩1','水泥袋','水泥袋','铁桶1','木箱2','石块','石块','石头','石头','石头','木栅','塑料桶'],13),
 '轮胎':(['轮胎']*8+['轮毂','轮毂','铁桶2','塑料桶','锈罐','锈罐'],13),'箱子':(['木箱1','木箱2','木箱2','塑料筐1','塑料筐3','塑料筐3','塑料箱','纸箱','纸箱','纸箱'],10),'桶':(['铁桶1','铁桶2','铁桶3','铁桶3','火炉桶','塑料桶','锈罐','垃圾桶'],8)}
def pile(at,kind='垃圾',seed=1,n=None,radius=.95,z=0.,snow=.75):
    """render script"""
    L,m=KIND[kind];n=n or m;R=random.Random(f'{seed}{kind}{at}');pick=[L[i] for i in R.sample(range(len(L)),min(n,len(L)))]+[R.choice(L) for _ in range(max(0,n-len(L)))];S={k:_asset(k)['size'] for k in set(pick)};pick.sort(key=lambda k:-S[k][0]*S[k][1]*S[k][2]);P=[];out=[]
    for k in pick:
        sx,sy,sz=S[k];tip=0;lean=R.gauss(0,4)
        if k in('轮胎','轮毂'):tip=90 if R.random()<.75 else R.uniform(-14,14)
        elif k in('铁桶1','铁桶2','铁桶3','塑料桶','垃圾桶','锈罐','大水瓶','清洁剂桶','木箱1','塑料筐3','塑料筐1') and R.random()<.38:tip=90
        elif k=='木栅':tip=90
        r=max(sx,sy if not tip else sz)*.42;hh=sy if tip>45 else sz;best=None
        for _ in range(60):
            a=R.uniform(0,6.283);d=radius*math.sqrt(R.random())*(1.15 if len(P)<4 else .95);x,y=at[0]+d*math.cos(a),at[1]+d*math.sin(a);top=max([h for px,py,pr,h in P if math.hypot(px-x,py-y)<(pr+r)*.72] or [0]);q=top+R.random()*.12+(.0 if top==0 else .04)
            if best is None or q<best[0]:best=(q,x,y,top)
        _,x,y,top=best
        if top>1.1:continue
        if top>0:lean+=R.uniform(-16,16)
        out.append(put(k,(x,y,z+top*.93-.012),R.uniform(0,360),tip,R.uniform(.94,1.06),snow*R.uniform(.4,1.1),lean));P.append((x,y,r,top+hh))
    return out
