"""render script"""
import bpy,bmesh,math,random,os,sys,numpy as np,time
from mathutils import Vector as V, Matrix, geometry
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
pi=math.pi;T0=time.time()
HERE=os.path.dirname(os.path.abspath(__file__));CL=os.path.dirname(HERE);SRC=CL+'/sets/hearse_casket.blend'
a_=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [];OUT=a_[0] if a_ else HERE+'/casket.blend'
bpy.ops.wm.read_factory_settings(use_empty=True);D=bpy.data;S=bpy.context.scene;R=random.Random(86);rg=np.random.default_rng(1935)
with D.libraries.load(SRC) as(x,y):y.collections=['CASKET','CASKET_CRANK']
def tick(s):print('T',round(time.time()-T0,1),s,flush=True)

TOP=D.collections.new('HERO_casket');S.collection.children.link(TOP)
for c in('CASKET','CASKET_CRANK'):TOP.children.link(D.collections[c])
wd=D.collections['CASKET_WATERDROPS']
for o in list(wd.objects):D.objects.remove(o)
D.collections.remove(wd)
O=D.objects;CR=O['CASKET_ROOT'];HC=O.get('HERO_CASKET') or D.objects.new('HERO_CASKET',None);TOP.objects.link(HC);HC.empty_display_size=.3
CR.parent=HC;CR.location=(0,0,0);CR.rotation_euler=(0,0,pi)
CSH,CHA,CLH,CLF=[D.collections['CASKET_'+n] for n in('SHELL','HANDLES','LID_HEAD','LID_FOOT')]
def link(o,col,par=None):
    col.objects.link(o)
    if par:o.parent=par
    return o
def mesh(name,vs,fs,m,smooth=True,mi=None):
    me=D.meshes.new(name);me.from_pydata([tuple(map(float,v)) for v in vs],[],[tuple(map(int,f)) for f in fs])
    for x in(m if isinstance(m,(list,tuple)) else[m]):me.materials.append(x)
    me.polygons.foreach_set('use_smooth',[smooth]*len(me.polygons))
    if mi is not None:me.polygons.foreach_set('material_index',mi)
    me.update();return me
def swap(name,me):
    o=O[name];old=o.data;o.data=me;me.name=name
    if not old.users:D.meshes.remove(old)
    return o
class B:
    """render script"""
    def __init__(s):s.v=[];s.f=[];s.m=[]
    def add(s,v,f,m=0,fn=None):
        b=len(s.v);s.v+=[tuple(fn(*p)) if fn else tuple(p) for p in v];s.f+=[tuple(b+i for i in q) for q in f];s.m+=[m]*len(f);return s
    def mesh(s,name,mats,smooth=True,bevel=None):
        me=mesh(name,s.v,s.f,mats,smooth,s.m);bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
        try:me.set_sharp_from_angle(angle=math.radians(38))
        except Exception as e:print('sharp',e)
        return me
def loft(rings,closed=True,cap=(False,False),flip=False):
    n=len(rings);m=len(rings[0]);v=[p for r in rings for p in r];f=[]
    for i in range(n-1):
        for j in range(m if closed else m-1):
            k=(j+1)%m;q=(i*m+j,i*m+k,(i+1)*m+k,(i+1)*m+j);f.append(q[::-1] if flip else q)
    if cap[0]:f.append(tuple(range(m))[::-1])
    if cap[1]:f.append(tuple(range((n-1)*m,n*m)))
    return v,f
def lathe(prof,n=48,cap=(False,False)):
    """render script"""
    return loft([[(r*math.cos(2*pi*j/n),r*math.sin(2*pi*j/n),h) for j in range(n)] for r,h in prof],True,cap)

def blurwrap(a,sx,sy=None):
    sy=sx if sy is None else sy;h,w=a.shape;fx=np.fft.rfftfreq(w)[None];fy=np.fft.fftfreq(h)[:,None]
    return np.fft.irfft2(np.fft.rfft2(a)*np.exp(-2*pi*pi*((fx*sx)**2+(fy*sy)**2)),s=a.shape).astype(np.float32)
def norm(a,lo=.5,hi=99.5):
    p,q=np.percentile(a[::7,::7],[lo,hi]);return np.clip((a-p)/(q-p),0,1)
def cloud(n,s):
    a=sum(norm(blurwrap(rg.random((n,n)).astype(np.float32),s/2**k),.01,99.99)*.5**k for k in range(4));return norm(a,.1,99.9)
def stamp(img,cx,cy,patch,mode='max'):
    h,w=patch.shape;n=img.shape[0];ys=(np.arange(h)+int(cy)-h//2)%n;xs=(np.arange(w)+int(cx)-w//2)%n;ix=np.ix_(ys,xs)
    img[ix]=np.maximum(img[ix],patch) if mode=='max' else img[ix]+patch
def finger(ppm,ang,press):
    """render script"""
    r=int(15*ppm);y,x=np.mgrid[-r:r,-r:r].astype(np.float32)/ppm;c,s=math.cos(ang),math.sin(ang);u=x*c+y*s;v=-x*s+y*c
    w=8.2*rg.uniform(.85,1.1);h=11*rg.uniform(.8,1.12);k=rg.uniform(-.6,.6);core=(rg.uniform(-1.5,1.5),rg.uniform(-3,1))
    nx=blurwrap(rg.random(x.shape).astype(np.float32),2.2*ppm);nx=(nx-nx.mean())/nx.std()
    q=np.sqrt((u-core[0]+k*np.maximum(v-core[1],0)*.5)**2*1.25+((v-core[1])*np.where(v<core[1],1,.62))**2)+nx*.42
    rid=.5+.5*np.sin(q*2*pi/.52);d=np.sqrt((u/w)**2+(v/h)**2);mask=np.clip((1.02-d)*6,0,1)*np.clip(.62+.33*nx+press*.35,.1,1)
    por=blurwrap(rg.random(x.shape).astype(np.float32),.22*ppm);por=np.clip((por-por.mean())/por.std()*.25+.85,0,1)
    return (mask*(.30+.70*np.clip(rid*1.5-.22,0,1))*por*press).astype(np.float32)
def smear(ppm,ang,L,W,press):
    r=int((L/2+8)*ppm);y,x=np.mgrid[-r:r,-r:r].astype(np.float32)/ppm;c,s=math.cos(ang),math.sin(ang);u=x*c+y*s;v=-x*s+y*c+.0025*(x*c+y*s)**2
    k=128;st=np.interp((v/W+1)*k/2,np.arange(k),blurwrap(np.tile(rg.random((1,k)).astype(np.float32),(4,1)),.9,.1)[0]);st=(st-st.min())/(st.max()-st.min()+1e-6)
    return (press*np.clip((1-np.abs(v/W))*3,0,1)*np.clip((u/L+.5)*5,0,1)*np.clip((.5-u/L),0,1)*(.25+.75*st)).astype(np.float32)
def drop(ppm,r):
    q=int(r*1.6*ppm)+3;y,x=np.mgrid[-q:q,-q:q].astype(np.float32)/ppm;t=np.arctan2(y,x);d=np.hypot(x,y)/(r*(1+.07*np.sin(2*t+rg.uniform(0,6))+.05*np.sin(3*t+rg.uniform(0,6))+.02*np.sin(7*t+rg.uniform(0,6))))
    e=np.exp(-((d-.96)/(.05+.10/r))**2);inner=np.where(d<.96,.16+.18*d**4+.25*np.exp(-((d-.72)/.05)**2)*rg.uniform(0,.8),0);return (np.clip(e*(.65+.35*np.sin(t+rg.uniform(0,6)))+inner,0,1)*rg.uniform(.35,1)).astype(np.float32)
def line(img,x0,y0,ang,L,w,a,bend=0):
    n=int(L*2)+2;s=np.linspace(0,1,n);th=ang+bend*(s-.5);x=x0+np.cumsum(np.cos(th))*L/n;y=y0+np.cumsum(np.sin(th))*L/n;N=img.shape[0]
    amp=a*np.clip(np.sin(pi*s)*3,0,1)*np.clip(.75+.35*np.sin(s*rg.uniform(4,30)+rg.uniform(0,6)),.2,1);k=max(1,int(math.ceil(w)))
    for j in range(-k,k+1):
        q=np.clip(1-abs(j)/w,0,1)
        if q>0:
            xi=x-np.sin(ang)*j;yi=y+np.cos(ang)*j;fx=np.floor(xi);fy=np.floor(yi)
            for dx in(0,1):
                for dy in(0,1):
                    ww=(1-abs(xi-fx-dx))*(1-abs(yi-fy-dy));np.maximum.at(img,((fy+dy).astype(int)%N,(fx+dx).astype(int)%N),(amp*q*ww**.7).astype(np.float32))
def image(name,arr,q=92,col=False):
    h,w=arr.shape[:2];im=D.images.new(name,w,h,alpha=False);px=np.ones((h,w,4),np.float32);px[...,:3]=arr if arr.ndim==3 else arr[...,None]
    im.pixels.foreach_set(np.flipud(px).ravel());p=os.path.join(bpy.app.tempdir,name);S.render.image_settings.file_format='JPEG';S.render.image_settings.quality=q;S.render.image_settings.color_mode='RGB' if arr.ndim==3 else 'BW'
    im.filepath_raw=p;im.file_format='JPEG';im.save(filepath=p,quality=q);D.images.remove(im);im=D.images.load(p);im.name=name;im.colorspace_settings.name='sRGB' if col else 'Non-Color';im.pack();print('IMG',name,w,h,im.packed_file.size//1024,'KB');return im
def map_marks(n=4096,size=.70):
    """render script"""
    ppm=n/size/1000;P=np.zeros((n,n),np.float32);W=P.copy();C=P.copy()
    for _ in range(15):
        cx,cy=rg.uniform(0,n,2);a=rg.uniform(0,2*pi);pr=rg.uniform(.35,1)
        for i in range(4):
            o=(i-1.5)*21*ppm;dy=(-3,3,2,-6)[i]*ppm;stamp(P,cx+o*math.cos(a)-dy*math.sin(a),cy+o*math.sin(a)+dy*math.cos(a),finger(ppm,a+(i-1.5)*.10+rg.normal(0,.06),pr*rg.uniform(.55,1.05)))
        if rg.random()<.5:stamp(P,cx-62*ppm*math.cos(a),cy-62*ppm*math.sin(a),finger(ppm,a+.7,pr))
    for _ in range(26):stamp(P,*rg.uniform(0,n,2),finger(ppm,rg.uniform(0,2*pi),rg.uniform(.25,.9)))
    for _ in range(34):stamp(P,*rg.uniform(0,n,2),smear(ppm,rg.uniform(0,2*pi),rg.uniform(25,95),rg.uniform(4,15),rg.uniform(.15,.5)))
    c=cloud(n,160);P=np.clip(P*(.55+.45*c)+.10*np.clip(c-.45,0,1)*cloud(n,30),0,1)
    den=cloud(n,300)
    for _ in range(2600):
        x,y=rg.uniform(0,n,2)
        if den[int(y),int(x)]>.42+rg.random()*.25:stamp(W,x,y,drop(ppm,.5+rg.gamma(1.6,.9)))
    for _ in range(9):stamp(W,*rg.uniform(0,n,2),drop(ppm,rg.uniform(9,22))*.6)
    d2=cloud(n,220)
    for _ in range(5200):
        x,y=rg.uniform(0,n,2)
        if d2[int(y),int(x)]>.30+rg.random()*.35:line(C,x,y,rg.normal(0,.35) if rg.random()<.7 else rg.uniform(0,pi),rg.gamma(2,14)*ppm,rg.uniform(.6,1.1),rg.uniform(.08,.34),rg.normal(0,.25))
    for _ in range(150):line(C,*rg.uniform(0,n,2),rg.normal(.1,.5),rg.uniform(20,160)*ppm,rg.uniform(1,1.9),rg.uniform(.45,1),rg.normal(0,.12))
    for _ in range(240):
        x,y=rg.uniform(0,n,2);line(C,x,y,rg.uniform(0,pi),rg.uniform(1,4)*ppm,rg.uniform(1.2,3),rg.uniform(.5,1))
    return np.dstack([P,W,C])
def map_brush(n=2048):
    """render script"""
    a=0
    for L,t,k in((210,.55,1.0),(70,.7,.8),(420,.9,.35),(26,.5,.35)):
        q=blurwrap(rg.standard_normal((n,n)).astype(np.float32),L,t);a=a+q/q.std()*k
    a/=a.std();return np.clip(.5+a*.17,0,1)
def map_cloth(n=1024):
    """render script"""
    a=blurwrap(rg.standard_normal((n,n)).astype(np.float32),2.4,1.2);b=blurwrap(rg.standard_normal((n,n)).astype(np.float32),26,14);c=blurwrap(rg.standard_normal((n,n)).astype(np.float32),.8)
    return np.clip(.5+.11*a/a.std()+.12*b/b.std()+.05*c/c.std(),0,1)
IM_M=image('hc_marks.jpg',map_marks(),90);tick('marks')
IM_B=image('hc_brush.jpg',map_brush(),90);IM_C=image('hc_cloth.jpg',map_cloth(),88);tick('brush')

class NT:
    def __init__(s,nt):s.t=nt;s.N=nt.nodes;s.L=nt.links
    def n(s,k,*ins,out=0,**at):
        x=s.N.new('ShaderNode'+k)
        for a,v in at.items():setattr(x,a,v)
        for i,v in enumerate(ins):s.put(x.inputs[i],v)
        return x.outputs[out] if out is not None else x
    def put(s,sock,v):
        if v is None:return
        if hasattr(v,'links') and hasattr(v,'is_output'):s.L.new(v,sock)
        else:sock.default_value=v
    def m(s,op,a,b=None,c=None,clamp=False):return s.n('Math',a,b,c,operation=op,use_clamp=clamp)
    def add(s,a,b):return s.m('ADD',a,b)
    def mul(s,a,b):return s.m('MULTIPLY',a,b)
    def sub(s,a,b):return s.m('SUBTRACT',a,b)
    def ramp(s,x,a,b,c=0.,d=1.,smooth=True):return s.n('MapRange',x,a,b,c,d,interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR')
    def mix(s,f,a,b,col=True,mode='MIX'):
        x=s.N.new('ShaderNodeMix');x.data_type='RGBA' if col else 'FLOAT'
        if col:x.blend_type=mode
        i,j,o=(6,7,2) if col else(2,3,0);s.put(x.inputs[0],f);s.put(x.inputs[i],(*a,1) if col and isinstance(a,tuple) and len(a)==3 else a);s.put(x.inputs[j],(*b,1) if col and isinstance(b,tuple) and len(b)==3 else b);return x.outputs[o]
    def noise(s,vec,sc,det=4,rough=.55,dist=0,st=None,rot=(0,0,0)):
        if st:vec=s.n('Mapping',vec,(0,0,0),rot,st)
        x=s.n('TexNoise',vec,out=None);x.inputs['Scale'].default_value=sc;x.inputs['Detail'].default_value=det;x.inputs['Roughness'].default_value=rough;x.inputs['Distortion'].default_value=dist;return x.outputs[0]
    def img(s,im,vec,box=False,interp='Linear'):
        x=s.n('TexImage',vec,out=None,image=im,interpolation=interp)
        if box:x.projection='BOX';x.projection_blend=.25
        return x.outputs[0]
def material(name):
    old=D.materials.get(name)
    if old:old.name=name+'_old'
    m=D.materials.new(name);m.use_nodes=True;n=NT(m.node_tree);p=n.N['Principled BSDF']
    g=n.N.new('NodeFrame');g.name='LOOK';g.label='already worn: look.wear() leaves this material alone'
    if old:old.user_remap(m);D.materials.remove(old)
    return m,n,p
def group(name,ins,outs):
    g=D.node_groups.new(name,'ShaderNodeTree')
    for k,t,d in ins:
        s=g.interface.new_socket(k,in_out='INPUT',socket_type='NodeSocket'+t)
        if d is not None:s.default_value=d
    for k,t in outs:g.interface.new_socket(k,in_out='OUTPUT',socket_type='NodeSocket'+t)
    n=NT(g);return g,n,n.N.new('NodeGroupInput').outputs,n.N.new('NodeGroupOutput').inputs

GB,g,I,Q=group('BREATH',[('Position','Vector',(0,.55,.60)),('Radius','Float',.16),('Strength','Float',0.),('Soft','Float',.95),('Drops','Float',.5)],[('Mask','Float'),('Drops','Float')])
P_=g.n('VectorMath',g.n('TexCoord',out=3),(-.351,0,.437),operation='ADD')
dv=g.n('VectorMath',P_,I['Position'],operation='SUBTRACT');dl=g.n('VectorMath',dv,out=1,operation='LENGTH')
fall=g.sub(1.,g.m('DIVIDE',dl,g.m('MAXIMUM',I['Radius'],.001)));nz=g.add(g.mul(g.noise(P_,11,6,.68),.7),g.mul(g.noise(P_,60,4,.7),.3));nf=g.noise(P_,420,2,.6)
e=g.add(fall,g.mul(g.sub(nz,.5),.95));e=g.sub(e,g.mul(g.sub(1.,I['Strength']),1.05));mk=g.n('MapRange',e,0.,I['Soft'],0.,1.,interpolation_type='SMOOTHSTEP')
mk=g.mul(mk,g.m('MULTIPLY',I['Strength'],1.6,clamp=True));vo=g.n('TexVoronoi',P_,out=None);vo.inputs['Scale'].default_value=430;v2=g.n('TexVoronoi',P_,out=None);v2.inputs['Scale'].default_value=190;sel=g.ramp(g.n('SeparateColor',v2.outputs['Color']),.52,.56);dr=g.m('MAXIMUM',g.mul(g.ramp(vo.outputs[0],.36,.10),.6),g.mul(g.ramp(v2.outputs[0],.34,.12),sel));dr=g.mul(dr,g.ramp(mk,.45,.85))
edge=g.ramp(mk,.75,.15);mk2=g.mul(mk,g.sub(1.,g.mul(g.mul(edge,I['Drops']),g.ramp(nf,.42,.60))));g.put(Q['Mask'],mk2);g.put(Q['Drops'],g.mul(dr,mk2))

def bronze(name,breath=False,shade=True):
    """render script"""
    m,n,p=material(name);uv=n.n('UVMap',uv_map='BRUSH');ob=n.n('TexCoord',out=3);geo=n.n('NewGeometry',out=None)
    gr=n.img(IM_B,n.n('Mapping',uv,(0,0,0),(0,0,0),(6.3,11.,1)));gr2=n.img(IM_B,n.n('Mapping',uv,(.37,.61,0),(0,0,0),(3.7,23.,1)));gr=n.mix(.45,gr,gr2,False)
    mk=n.n('SeparateColor',n.img(IM_M,n.n('Mapping',uv,(.13,.29,0),(0,0,0),(1/.7,1/.7,1))),out=None).outputs
    mk2=n.n('SeparateColor',n.img(IM_M,n.n('Mapping',uv,(.57,.11,0),(0,0,.42),(1/.83,1/.83,1))),out=None).outputs
    big=n.noise(ob,2.1,4,.6);mid=n.noise(ob,11,5,.62);z=n.n('SeparateXYZ',ob,out=2)
    sh=n.n('Attribute',attribute_name='SHADE',out=2) if shade else 0.
    sh=n.m('MULTIPLY_ADD',n.sub(mid,.5),.35,sh);sh=n.m('MAXIMUM',n.m('MINIMUM',sh,1.),0.)
    ao=n.n('AmbientOcclusion',out=None,samples=5);ao.inputs['Distance'].default_value=.020;cre=n.ramp(ao.outputs['AO'],.93,.42);cre=n.mul(cre,n.ramp(mid,.25,.62,.55,1.))
    bv=n.n('Bevel',out=None,samples=6);bv.inputs['Radius'].default_value=.0024;edg=n.n('VectorMath',bv.outputs[0],geo.outputs['Normal'],out=1,operation='DOT_PRODUCT');edg=n.mul(n.ramp(edg,.985,.80),n.ramp(n.noise(ob,8.5,5,.65),.38,.62,.15,1.))
    c=n.mix(n.ramp(big,.3,.7),(.455,.305,.165),(.53,.365,.205));c=n.mix(n.mul(sh,.80),c,(.088,.060,.041));c=n.mix(n.mul(n.ramp(gr,.62,.30),.09),c,(.085,.056,.035))
    touch=0.
    if not breath:
        q=n.n('SeparateXYZ',ob,out=None).outputs;y=n.m('ABSOLUTE',n.sub(n.m('ABSOLUTE',n.sub(n.m('ABSOLUTE',q[1]),.345)),.345));d=n.m('SQRT',n.add(n.m('POWER',n.mul(y,.75),2.),n.m('POWER',n.sub(q[2],.285),2.)));d=n.m('MULTIPLY_ADD',n.sub(n.noise(ob,9,5,.65),.5),.17,d)
        touch=n.ramp(d,.185,.045);c=n.mix(n.mul(touch,.42),c,(.62,.445,.265))
    c=n.mix(n.mul(edg,.75),c,(.66,.475,.285));c=n.mix(n.mul(cre,.92),c,(.0068,.0070,.0074))
    prints=n.mul(n.m('MAXIMUM',mk[0],n.mul(mk2[0],.7)),n.m('MAXIMUM',n.ramp(n.noise(ob,3.3,3),.40,.58,.12,1.),touch));rings=n.mul(n.m('MAXIMUM',mk[1],n.mul(mk2[1],.6)),n.ramp(n.noise(ob,2.7,3,.6),.44,.60,.05,1.))
    upv=n.n('SeparateXYZ',geo.outputs['Normal'],out=2);side=n.ramp(n.m('ABSOLUTE',upv),.75,.35)
    run=n.mul(n.mul(n.ramp(n.noise(ob,1,4,.6,.3,(58,58,2.4)),.60,.72),n.ramp(n.noise(ob,4.3,3),.44,.62)),side)
    scr=n.mul(mk[2],n.ramp(n.noise(ob,3.9,3),.36,.60,.45,.85));dust=n.mul(n.ramp(upv,.6,.97),n.mul(n.ramp(mid,.35,.75,.25,1.),.05))
    film=n.m('ADD',n.mul(rings,.30),n.mul(run,.16),clamp=True)
    c=n.mix(n.add(film,dust),c,(.33,.30,.255));c=n.mix(n.mul(scr,.28),c,(.58,.43,.27))
    n.put(p.inputs['Base Color'],c);n.put(p.inputs['Metallic'],n.sub(1.,n.m('ADD',n.mul(film,.7),n.mul(cre,.6),clamp=True)))
    r=n.m('MULTIPLY_ADD',n.sub(gr,.5),.25,.18);r=n.add(r,n.mul(n.sub(mid,.5),.20));r=n.add(r,n.mul(n.sub(big,.5),.22));r=n.sub(r,n.mul(edg,.06));r=n.add(r,n.mul(cre,.35));r=n.sub(r,n.mul(touch,.05));n.put(p.inputs['Roughness'],n.m('ADD',r,n.mul(film,.3),clamp=True))
    p.inputs['Anisotropic'].default_value=.72;p.inputs['Anisotropic Rotation'].default_value=.25;n.put(p.inputs['Tangent'],n.n('Tangent',direction_type='UV_MAP',uv_map='BRUSH'))
    bp=n.n('Bump',out=None);bp.inputs['Strength'].default_value=.55;bp.inputs['Distance'].default_value=.00007;n.put(bp.inputs['Height'],gr);wv=n.n('Bump',out=None);wv.inputs['Strength'].default_value=.4;wv.inputs['Distance'].default_value=.0011;n.put(wv.inputs['Height'],n.noise(ob,6.3,3,.5));n.put(wv.inputs['Normal'],bv.outputs[0]);nn=wv.outputs[0]
    if not breath:
        w=n.n('SeparateXYZ',n.n('VectorMath',geo.outputs['Normal'],operation='ABSOLUTE',out=0),out=None).outputs;en=n.m('GREATER_THAN',w[1],w[0]);pq=n.n('SeparateXYZ',ob,out=None).outputs
        hu=n.mix(en,n.sub(n.m('ABSOLUTE',pq[1]),.905),n.sub(n.m('ABSOLUTE',pq[0]),.225),False);hv=n.sub(n.m('ABSOLUTE',n.sub(pq[2],.2475)),.088)
        d=n.sub(n.m('SQRT',n.add(n.m('POWER',n.m('MAXIMUM',hu,0.),2.),n.m('POWER',n.m('MAXIMUM',hv,0.),2.))),.026);st=n.m('MULTIPLY_ADD',n.ramp(d,-.007,.007),.0042,n.mul(n.noise(ob,5.2,2,.4,0,(1,.45,1.6)),.0035))
        pr=n.n('Bump',out=None);pr.inputs['Strength'].default_value=1.;pr.inputs['Distance'].default_value=1.;n.put(pr.inputs['Height'],st);n.put(pr.inputs['Normal'],nn);nn=pr.outputs[0]
    n.put(bp.inputs['Normal'],nn);n.put(p.inputs['Normal'],bp.outputs[0])

    ch=n.m('MULTIPLY_ADD',n.noise(ob,130,2,.5),.10,n.mul(n.noise(ob,7,2,.4),1.5));cb=n.n('Bump',out=None);cb.inputs['Strength'].default_value=.30;cb.inputs['Distance'].default_value=.0009;n.put(cb.inputs['Height'],ch);n.put(cb.inputs['Normal'],bv.outputs[0])
    cs=n.n('Bump',out=None,invert=True);cs.inputs['Strength'].default_value=.45;cs.inputs['Distance'].default_value=.00005;n.put(cs.inputs['Height'],n.sub(scr,n.mul(n.add(prints,rings),.12)));n.put(cs.inputs['Normal'],cb.outputs[0]);n.put(p.inputs['Coat Normal'],cs.outputs[0])
    n.put(p.inputs['Coat Weight'],n.sub(1.,n.mul(cre,.8)));cr=n.m('MULTIPLY_ADD',n.ramp(mid,.35,.7),.05,.035);cr=n.add(cr,n.mul(prints,.26));cr=n.add(cr,n.mul(film,.55));cr=n.add(cr,n.mul(scr,.12));cr=n.add(cr,n.mul(dust,2.));n.put(p.inputs['Coat Roughness'],n.m('MINIMUM',cr,.8));p.inputs['Coat IOR'].default_value=1.5
    if breath:
        ks=[]
        for i in range(3):x=n.n('Group',out=None,node_tree=GB);x.name=x.label='BREATH'+('' if i==0 else f'_{i+1}');ks.append((x.outputs['Mask'],x.outputs['Drops']))
        k=n.m('MAXIMUM',n.m('MAXIMUM',ks[0][0],ks[1][0]),ks[2][0]);dr=n.m('MAXIMUM',n.m('MAXIMUM',ks[0][1],ks[1][1]),ks[2][1])
        f=n.N.new('ShaderNodeBsdfPrincipled');f.name='FOG';f.inputs['Base Color'].default_value=(.60,.62,.64,1);f.inputs['Metallic'].default_value=.25;n.put(f.inputs['Roughness'],n.sub(.66,n.mul(dr,.25)))
        fb=n.n('Bump',out=None);fb.inputs['Strength'].default_value=.4;fb.inputs['Distance'].default_value=.0002;n.put(fb.inputs['Height'],dr);n.put(f.inputs['Normal'],fb.outputs[0])
        mx=n.n('MixShader',n.mul(n.mul(k,.52),n.sub(1.,n.mul(dr,.75))),p.outputs[0],f.outputs[0]);n.L.new(mx,next(x for x in n.N if x.type=='OUTPUT_MATERIAL').inputs[0])
    return m
def plated(name,lo,hi,r0,r1,wear=.0,coat=.35,dark=(.0070,.0068,.0066),grip=False):
    """render script"""
    m,n,p=material(name);ob=n.n('TexCoord',out=3);geo=n.n('NewGeometry',out=None)
    ao=n.n('AmbientOcclusion',out=None,samples=5);ao.inputs['Distance'].default_value=.009;cre=n.ramp(ao.outputs['AO'],.93,.40)
    mid=n.noise(ob,26,5,.6);mk=n.n('SeparateColor',n.img(IM_M,n.n('Mapping',ob,(.21,.43,.1),(0,0,0),(1/.45,)*3),True),out=None).outputs
    pt=n.ramp(geo.outputs['Pointiness'],.49,.545);hand=n.noise(ob,3.1,3);pol=n.m('MULTIPLY',n.add(n.mul(pt,.55),n.ramp(hand,.34,.60,.2,1.)),wear,clamp=True)
    if grip:
        y=n.m('ABSOLUTE',n.n('SeparateXYZ',ob,out=None).outputs[1]);g_=0.
        for a_,w_ in((0.,.075),(.345,.17),(.69,.075)):g_=n.m('MAXIMUM',g_,n.ramp(n.m('ABSOLUTE',n.sub(y,a_)),w_,w_*.35))
        g_=n.m('MAXIMUM',g_,n.ramp(y,.80,.84));g_=n.mul(g_,n.ramp(n.noise(ob,17,5,.65),.30,.55,.35,1.));pol=n.m('MAXIMUM',n.mul(pol,.55),g_)
    c=n.mix(pol,lo,hi);c=n.mix(n.mul(n.ramp(mid,.45,.75),.5),c,tuple(v*.55 for v in lo));c=n.mix(n.mul(cre,.94),c,dark);film=n.mul(mk[1],n.ramp(hand,.5,.65,.0,.4));c=n.mix(film,c,(.33,.30,.255));n.put(p.inputs['Base Color'],c)
    r=n.mix(pol,r0,r1,False);r=n.add(r,n.mul(n.sub(mid,.5),.22));r=n.add(r,n.mul(mk[0],.24));r=n.add(r,n.mul(cre,.4));r=n.add(r,n.mul(film,.4));n.put(p.inputs['Roughness'],n.m('MAXIMUM',n.m('MINIMUM',r,.95),.07))
    n.put(p.inputs['Metallic'],n.sub(1.,n.m('ADD',n.mul(cre,.55),n.mul(film,.7),clamp=True)))
    hs=n.m('MULTIPLY_ADD',n.noise(ob,210,3),.35,n.sub(n.mul(n.noise(ob,38,3),.8),n.mul(mk[2],.8)));bp=n.n('Bump',out=None);bp.inputs['Strength'].default_value=.35;bp.inputs['Distance'].default_value=.00016;n.put(bp.inputs['Height'],hs)
    bv=n.n('Bevel',out=None,samples=4);bv.inputs['Radius'].default_value=.0006;n.put(bp.inputs['Normal'],bv.outputs[0]);n.put(p.inputs['Normal'],bp.outputs[0]);p.inputs['Coat Weight'].default_value=coat;p.inputs['Coat Roughness'].default_value=.08
    return m
def plain(name,col,rough,metal=0.,dust=.0,sc=60,bump=.0002,var=.25):
    m,n,p=material(name);ob=n.n('TexCoord',out=3);a=n.noise(ob,sc,5,.6);b=n.noise(ob,7,3);c=n.mix(n.ramp(a,.3,.7),tuple(v*(1-var) for v in col),tuple(v*(1+var) for v in col))
    if dust:c=n.mix(n.mul(n.ramp(b,.35,.7),dust),c,(.22,.20,.17))
    n.put(p.inputs['Base Color'],c);n.put(p.inputs['Roughness'],n.m('MULTIPLY_ADD',n.sub(a,.5),.25,rough));p.inputs['Metallic'].default_value=metal
    bp=n.n('Bump',out=None);bp.inputs['Strength'].default_value=.5;bp.inputs['Distance'].default_value=bump;n.put(bp.inputs['Height'],a);n.put(p.inputs['Normal'],bp.outputs[0]);return m
BR=bronze('S16_bronze');BL=bronze('S16_bronze_lid',True)
GO=plated('S16_gold',(.165,.104,.055),(.42,.285,.155),.36,.20,.55);GH=plated('S16_gold_handle',(.175,.110,.058),(.64,.465,.275),.36,.125,1.,.0,grip=True)
RU=plain('S16_rubber',(.013,.013,.0135),.62,0,.22,90,.00015);SC=plated('S16_gold_screw',(.20,.130,.070),(.54,.385,.22),.38,.2,.8,0.);CH=plain('S16_channel',(.006,.0045,.0035),.85)
ST=plated('S16_steel',(.20,.195,.19),(.55,.54,.52),.38,.17,.8,0.,(.012,.010,.008));GR=plain('S16_crank_grip',(.018,.017,.016),.42,0,.12,140,.0004)
IN=plated('S16_bronze_in',(.095,.058,.033),(.19,.122,.070),.62,.45,.4,0.)

GS,g,I,Q=group('SLIT_GLOW',[('Position','Vector',(-.075,1.04,.0655)),('Radius','Float',.10),('Strength','Float',0.),('Color','Color',(.50,.74,1,1)),('Everywhere','Float',0.)],[('Emission','Shader')])
dl=g.n('VectorMath',g.n('VectorMath',g.n('TexCoord',out=3),I['Position'],operation='SUBTRACT'),out=1,operation='LENGTH');q=g.m('DIVIDE',dl,g.m('MAXIMUM',I['Radius'],.001))
f=g.m('EXPONENT',g.mul(g.mul(q,q),-2.));f=g.m('MAXIMUM',f,I['Everywhere']);f=g.mul(f,g.ramp(g.noise(g.n('TexCoord',out=3),70,3),.3,.62,.35,1.));em=g.n('Emission',I['Color'],g.mul(g.mul(f,I['Strength']),14.));dk=g.n('BsdfDiffuse',(.004,.003,.002,1));g.L.new(g.n('AddShader',em,dk),Q[0])
SG,n,p=material('S16_slit_glow');n.N.remove(p);x=n.n('Group',out=None,node_tree=GS);x.name=x.label='SLIT_GLOW';n.L.new(x.outputs[0],next(q for q in n.N if q.type=='OUTPUT_MATERIAL').inputs[0]);tick('materials')

def coords(o):
    a=np.empty(len(o.data.vertices)*3,np.float32);o.data.vertices.foreach_get('co',a);return a.reshape(-1,3)
BO=O['CASKET_BODY'];bc=coords(BO)
def ring(z,tol=3e-5):
    zs=np.unique(np.round(bc[np.hypot(bc[:,0]/.345,bc[:,1]/1.045)>.75][:,2],4));z=zs[np.argmin(abs(zs-z))];p=bc[abs(bc[:,2]-z)<tol*2][:,:2].astype(float)
    a=np.arctan2(p[:,1]*.0+np.sign(p[:,1])*np.maximum(abs(p[:,1])-.72,0)+p[:,1]*.02,p[:,0]);p=p[np.argsort(a)];keep=[0]
    for i in range(1,len(p)):
        if np.hypot(*(p[i]-p[keep[-1]]))>1e-5:keep.append(i)
    return p[keep],float(z)
def dense(p,step=.012):
    q=[]
    for i in range(len(p)):
        a,b=p[i],p[(i+1)%len(p)];k=max(1,int(math.ceil(np.hypot(*(b-a))/step)));q+=[a+(b-a)*t/k for t in range(k)]
    return np.array(q)
def nrm(p):
    d=np.roll(p,-1,0)-np.roll(p,1,0);d/=np.hypot(d[:,0],d[:,1])[:,None];return np.stack([d[:,1],-d[:,0]],1)
rt,zt=ring(.4130);rt=dense(rt);assert len(rt)>150,len(rt)
def band(p,prof,flip=False,z0=0):
    """render script"""
    N_=nrm(p);return loft([[(*(p[i]+N_[i]*o),z0+z) for i in range(len(p))] for o,z in prof],True,(False,False),flip)
prof=bc[(abs(bc[:,1]-.2039)<3e-4)&(bc[:,0]<0)];prof=prof[np.argsort(prof[:,2])];PZ=prof[:,2].astype(float);PX=-prof[:,0].astype(float)
def W(z):return float(np.interp(z,PZ,PX))

bm=bmesh.new();bm.from_mesh(BO.data)
def cut(z=None,x=None,f=None):
    fs=[q for q in bm.faces if f(q.calc_center_median())];g_=fs+list({e for q in fs for e in q.edges})+list({v for q in fs for v in q.verts})
    bmesh.ops.bisect_plane(bm,geom=g_,dist=1e-7,plane_co=(x or 0,0,z or 0),plane_no=(0,0,1) if x is None else(1,0,0))
ZS0,ZS1=.0640,.0668
for z in(ZS0,ZS1):cut(z=z,f=lambda c:.045<c.z<.085)
bmesh.ops.delete(bm,geom=[q for q in bm.faces if ZS0<q.calc_center_median().z<ZS1],context='FACES')
KH=((.15,.345),(-.19,.345))
for hx,hz in KH:
    for d in(-.0092,.0092):cut(x=hx+d,f=lambda c:c.y>.95 and .325<c.z<.365 and abs(c.x-hx)<.07);cut(z=hz+d,f=lambda c:c.y>.95 and .325<c.z<.365 and abs(c.x-hx)<.07)
    bmesh.ops.delete(bm,geom=[q for q in bm.faces if q.calc_center_median().y>.95 and abs(q.calc_center_median().x-hx)<.0091 and abs(q.calc_center_median().z-hz)<.0091],context='FACES')
bm.to_mesh(BO.data);bm.free();bc=coords(BO)
ps=dense(ring(.0660)[0]);zc=(ZS0+ZS1)/2
lip=B();lip.add(*band(ps,[(.0001,ZS0),(-.0001,ZS0+.0003),(-.0005,ZS0+.0005),(-.0012,ZS0+.0006),(-.0052,ZS0+.0006)]));lip.add(*band(ps,[(.0001,ZS1),(-.0001,ZS1-.0003),(-.0005,ZS1-.0005),(-.0012,ZS1-.0006),(-.0052,ZS1-.0006)],True))
o=D.objects.new('CASKET_SLIT_LIPS',lip.mesh('CASKET_SLIT_LIPS',[CH,GO]));link(o,CSH,CR)
me=o.data;me.polygons.foreach_set('material_index',[1 if abs(q.center.z-zc)>.00095 else 0 for q in me.polygons])
v,f=band(ps,[(-.0050,ZS0+.0004),(-.0050,ZS1-.0004)]);o=D.objects.new('CASKET_SLIT_GLOW',mesh('CASKET_SLIT_GLOW',v,f,SG));link(o,CSH,CR)

rp=dense(rt,.004);seg=np.hypot(*(np.roll(rp,-1,0)-rp).T);arc=np.concatenate([[0],np.cumsum(seg)[:-1]]);PER=seg.sum()
kd=KDTree(len(rp));[kd.insert((*p,0),i) for i,p in enumerate(rp)];kd.balance()
def brush_uv(o,off,lid):
    me=o.data;c=coords(o);w=c+np.array(off,np.float32);nv=len(c);idx=np.array([kd.find((float(p[0]),float(p[1]),0))[1] for p in w]);tn=(np.roll(rp,-1,0)-np.roll(rp,1,0))[idx];tn/=np.hypot(*tn.T)[:,None]
    per=arc[idx]+((w[:,:2]-rp[idx])*tn).sum(1)
    for l in list(me.uv_layers):me.uv_layers.remove(l)
    uv=me.uv_layers.new(name='BRUSH');nl=len(me.loops);li=np.empty(nl,np.int32);me.loops.foreach_get('vertex_index',li);ls=np.empty(len(me.polygons),np.int32);lt=ls.copy();me.polygons.foreach_get('loop_start',ls);me.polygons.foreach_get('loop_total',lt);pid=np.repeat(np.arange(len(ls)),lt)
    pc=np.add.reduceat(c[li],ls)/lt[:,None];U=per[li].copy();first=U[ls][pid];U-=PER*np.round((U-first)/PER)
    if lid:
        z=c[:,2];X=w[:,0];s=np.zeros(nv);xs=np.linspace(0,.33,200);zz=np.interp(.351-xs,LX,LZ);al=np.concatenate([[0],np.cumsum(np.hypot(np.diff(xs),np.diff(zz)))]);s=np.sign(X)*np.interp(abs(X),xs,al)
        crown=(pc[:,2]>.0458)[pid];Vv=np.where(crown,s[li],1.3+z[li]*1.);U=np.where(crown,w[li,1]+3.,U)
        rim=np.clip((c[:,2]-.046)/.075,0,1);sh=1-rim*rim*(3-2*rim);sh=np.where(c[:,2]<.046,.62,sh*.95);dseam=abs(w[:,1]-.03);sh=np.maximum(sh,.55*np.exp(-(dseam/.018)**2)*(c[:,2]>.046))
    else:
        z=c[:,2];k=np.argsort(PZ);al=np.concatenate([[0],np.cumsum(np.hypot(np.diff(PZ),np.diff(PX)))]);Vv=np.interp(z,PZ,al)[li];sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
        sh=np.maximum(np.maximum(sm(.17,.105,z)*.95,sm(.33,.395,z)*.85)*(z>.098),.45*sm(.030,.0,z)+.45*sm(.07,.093,z)*(z<.098));sh=np.where(z>.398,.5,sh)
    curv=abs(np.roll(nrm(rp),-3,0)-np.roll(nrm(rp),3,0)).sum(1)[idx];sh=np.clip(sh+.35*np.clip(curv*6,0,1)*(sh<.8),0,1)
    uv.data.foreach_set('uv',np.stack([U,Vv],1).astype(np.float32).ravel());at=me.attributes.new('SHADE','FLOAT','POINT');at.data.foreach_set('value',sh.astype(np.float32))
lc=coords(O['LID_FOOT_SHELL']);q=lc[(abs(lc[:,1]-.40)<.011)&(lc[:,2]>.0455)&(lc[:,0]<.3515)];q=q[np.argsort(q[:,0])];LX=q[:,0].astype(float);LZ=q[:,2].astype(float)
brush_uv(BO,(0,0,0),False)
for n_ in('HEAD','FOOT'):brush_uv(O[f'LID_{n_}_SHELL'],(-.351,0,0),True)
tick('shell')

pg=dense(rt,.010);N_=nrm(pg);wob=[1+.10*math.sin(i*.21)+.06*math.sin(i*.67) for i in range(len(pg))];gp=[(-.0030,-.0065),(-.0005,-.0068),(.0004,-.0062),(.0004,-.0052),(-.0010,-.0044),(-.0016,-.0030),(-.0010,-.0010),(-.0022,.0003),(-.0050,.0008),(-.0085,.0008),(-.0115,.0),(-.0130,-.0020),(-.0128,-.0045),(-.0115,-.0062),(-.0150,-.0066)]
rings=[[(*(pg[i]+N_[i]*(a-.0078+.0007*(wob[i]-1)*8*(b>-.004))),.4360+b*(1 if b<-.004 else 1.)+(.00025*(wob[i]-1)*8 if b>-.002 else 0)) for a,b in gp] for i in range(len(pg))]
v,f=loft(rings+[rings[0]],False);o=swap('CASKET_GASKET',mesh('CASKET_GASKET',v,f,RU));o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons))

def frame(side):
    """render script"""
    if side=='HINGE':return lambda o,a,z:(-o,-a,z)
    if side=='OPEN':return lambda o,a,z:(o,a,z)
    if side=='FOOT':return lambda o,a,z:(-a,o+.70,z)
    return lambda o,a,z:(a,-o-.70,z)
PIV=(.3215,.3000);BAR=(.3410,.2220)
def stadium(p0,r0,p1,r1,n=14):
    a=math.atan2(p1[1]-p0[1],p1[0]-p0[0]);return [(p1[0]+r1*math.cos(a-pi/2+pi*i/n),p1[1]+r1*math.sin(a-pi/2+pi*i/n)) for i in range(n+1)]+[(p0[0]+r0*math.cos(a+pi/2+pi*i/n),p0[1]+r0*math.sin(a+pi/2+pi*i/n)) for i in range(n+1)]
def slab(b,p0,r0,p1,r1,a0,a1,fn,m=0,bev=.0012):
    rs=[];H=[(a0,bev),(a0+bev*.3,bev*.3),(a0+bev,0),(a1-bev,0),(a1-bev*.3,bev*.3),(a1,bev)]
    for a,i in H:rs.append([(x,a,z) for x,z in stadium(p0,r0-i,p1,r1-i)])
    b.add(*loft(rs,True,(True,True)),m,fn)
def turned(b,prof,c,fn,m=0,n=56,axis='along'):
    """render script"""
    v,f=lathe(prof,n,(True,True))
    if axis=='along':b.add([(c[0]+x,z,c[1]+y) for x,y,z in v],f,m,fn)
def oval_screw(b,o,a,z,r,fn,m,ang,tilt=0.,h=.0011,slot=.00042):
    xs=sorted({*[-r*math.cos(pi*i/16) for i in range(17)],-slot,slot,-slot*.8,slot*.8});ny=11;P=[];F=[]
    for x in xs:
        hy=math.sqrt(max(0,r*r-x*x))
        for j in range(ny):
            y=hy*(2*j/(ny-1)-1);q=min(1,math.hypot(x,y)/r);d=h*(1-q**2.6)-(.0009 if abs(x)<slot*.9 else 0);X=x*math.cos(ang)-y*math.sin(ang);Y=x*math.sin(ang)+y*math.cos(ang);P.append((o+d-Y*tilt,a+X,z+Y))
    for i in range(len(xs)-1):
        for j in range(ny-1):F.append((i*ny+j,i*ny+j+1,(i+1)*ny+j+1,(i+1)*ny+j))
    b.add(P,F,m,fn)
    v,f=lathe([(r*1.02,.0004),(r*1.04,-.0010),(r*.9,-.0040)],28);b.add([(o+q[2],a+q[0],z+q[1]) for q in v],f,m,fn)
def escutcheon(b,ac,fn):
    hw,hh,zc_=.074,.0465,.2925;pr=[(0,.0050),(.25,.0050),(.45,.0048),(.60,.0043),(.70,.0036),(.755,.0026),(.775,.0019),(.80,.0017),(.845,.0017),(.862,.0022),(.880,.0029),(.905,.0033),(.945,.0033),(.968,.0029),(.985,.0021),(.996,.0010),(1.,-.0020)];n=120;rs=[]
    for r,h in pr:
        row=[]
        for j in range(n):
            t=2*pi*j/n;c,s=math.cos(t),math.sin(t);e=2/3.4;x=math.copysign(abs(c)**e,c)*r;y=math.copysign(abs(s)**e,s)*r;y*=1-.10*x*x;z=zc_+hh*y;row.append((W(z)+h,ac+hw*x,z))
        rs.append(row)
    b.add(*loft(rs[1:],True,(True,False)),0,fn)
    for x in(-1,1):
        for y in(-1,1):z=zc_+y*hh*.60;oval_screw(b,W(z)+.0030,ac+x*hw*.76,z,.0036,fn,1,R.uniform(0,pi),-(W(z+.005)-W(z-.005))/.01)
def bezier(p,n):
    a,b_,c,d=[np.array(q,float) for q in p];t=np.linspace(0,1,n)[:,None];return (1-t)**3*a+3*(1-t)**2*t*b_+3*(1-t)*t*t*c+t**3*d
def arm(b,ac,fn):
    """render script"""
    P=bezier(((PIV[0],PIV[1]-.004),(PIV[0]+.0095,PIV[1]-.028),(BAR[0]+.0085,BAR[1]+.046),(BAR[0],BAR[1]+.010)),16);rs=[]
    for i,p in enumerate(P):
        d=P[min(15,i+1)]-P[max(0,i-1)];d/=np.hypot(*d);nx=np.array([d[1],-d[0]]);t=i/15;w=.0034+.0022*t+.0011*math.cos(t*2*pi);h=.0066-.0021*math.sin(pi*t)
        rs.append([(p[0]+nx[0]*h*math.copysign(abs(math.cos(a))**.6,math.cos(a)),ac+w*math.copysign(abs(math.sin(a))**.6,math.sin(a)),p[1]+nx[1]*h*math.copysign(abs(math.cos(a))**.6,math.cos(a))) for a in[2*pi*k/20 for k in range(20)]])
    b.add(*loft(rs,True,(True,True)),0,fn)
    turned(b,[(.0060,ac-.0042),(.0080,ac-.0040),(.0085,ac-.0030),(.0085,ac+.0030),(.0080,ac+.0040),(.0060,ac+.0042)],PIV,fn,0,36)
    turned(b,[(.0140,ac-.0105),(.0163,ac-.0100),(.0172,ac-.0085),(.0172,ac-.0062),(.0166,ac-.0055),(.0178,ac-.0040),(.0181,ac),(.0178,ac+.0040),(.0166,ac+.0055),(.0172,ac+.0062),(.0172,ac+.0085),(.0163,ac+.0100),(.0140,ac+.0105)],BAR,fn)
fixed=B()
SIDES={'HINGE':(.845,(-.70,0,.70)),'OPEN':(.845,(-.70,0,.70)),'FOOT':(.115,(0,)),'HEAD':(.115,(0,))}
for sd,(H,lugs) in SIDES.items():
    fn=frame(sd);b=B()
    for l in lugs:
        escutcheon(fixed,l,fn)
        for e in(-.052,.052):
            a=l+e
            for k in(-1,1):slab(fixed,(W(.300)+.001,.2985),.0140,PIV,.0086,a+k*.0072-.0024,a+k*.0072+.0024,fn)
            turned(fixed,[(.0012,a-.0122),(.0036,a-.0116),(.0044,a-.0104),(.0044,a-.0096),(.0033,a-.0095),(.0033,a+.0095),(.0044,a+.0096),(.0044,a+.0104),(.0036,a+.0116),(.0012,a+.0122)],PIV,fn,1,20);arm(b,a,fn)
    r=.0130;cap=[(H-.0310,r),(H-.0305,r+.0014),(H-.0290,.0150),(H-.0270,.0150),(H-.0255,r+.0014),(H-.0250,r-.0004),(H-.0235,r-.0004),(H-.0225,.0142),(H-.0190,.0149),(H-.0140,.0150),(H-.0090,.0146),(H-.0050,.0132),(H-.0022,.0104),(H-.0006,.0062),(H,.0010)]
    mid=[(t,r) for t in np.linspace(-(H-.034),H-.034,int(H*2/.02))];pr=[(-t,q) for t,q in reversed(cap)]+mid+cap;turned(b,[(q,t) for t,q in pr],BAR,fn,0,64)
    pv=V(fn(PIV[0],0,PIV[1]));me=b.mesh('HANDLE_'+sd,[GH]);me.transform(Matrix.Translation(-pv));o=D.objects.new('HANDLE_'+sd,me);link(o,CHA,CR);o.location=pv
    o['用法']={'HINGE':'rotation_euler.y 0 -> +1.1 lifts the bar','OPEN':'rotation_euler.y 0 -> -1.1 lifts the bar','FOOT':'rotation_euler.x 0 -> +1.1 lifts the bar','HEAD':'rotation_euler.x 0 -> -1.1 lifts the bar'}[sd]
swap('CASKET_HANDLE_BARS',fixed.mesh('CASKET_HANDLE_BARS',[GO,SC]))

b=B();kf=lambda hx,hz:(lambda x,y,z:(hx-x,z,hz+y));K1=kf(*KH[0]);n=72
b.add(*lathe([(.0172,.9980),(.0172,1.0146),(.0168,1.0158),(.0158,1.0165),(.0149,1.0166),(.0146,1.0160),(.0142,1.0160),(.0139,1.0167),(.0128,1.0173),(.0108,1.0173),(.0099,1.0169),(.0093,1.0160)],n),0,K1)
rs=[];pit=.00125
for i in range(8*8+1):
    row=[]
    for j in range(n):h=1.0160-i*pit/8;ph=((1.0160-h)/pit+j/n)%1;tri=abs(ph*2-1);row.append(((.0082+.0011*tri)*math.cos(2*pi*j/n),(.0082+.0011*tri)*math.sin(2*pi*j/n),h))
    rs.append(row)
b.add(*loft(rs),0,K1);hx_=lambda r,h:[(lambda a:(r/math.cos(((a+pi/6)%(pi/3))-pi/6)*math.cos(a),r/math.cos(((a+pi/6)%(pi/3))-pi/6)*math.sin(a),h))(2*pi*j/n) for j in range(n)]
cir=lambda r,h:[(r*math.cos(2*pi*j/n),r*math.sin(2*pi*j/n),h) for j in range(n)]
b.add(*loft([cir(.0094,1.0061),cir(.0072,1.0060)]),1,K1);b.add(*loft([cir(.0072,1.0060),hx_(.0056,1.0052),hx_(.00525,1.0045),hx_(.0052,.9900)]),2,K1);b.add(*loft([hx_(.0052,.9900),cir(.0001,.9895)]),1,K1)
K2=kf(*KH[1]);b.add(*lathe([(.0172,.9980),(.0172,1.0146),(.0168,1.0158),(.0158,1.0165),(.0149,1.0166),(.0140,1.0162),(.0136,1.0150)],n),0,K2)
xs=sorted({*[-.0134*math.cos(pi*i/24) for i in range(25)],-.0010,.0010,-.00085,.00085});P=[];F=[];ny=25
for x in xs:
    hy=math.sqrt(max(0,.0134**2-x*x))
    for j in range(ny):y=hy*(2*j/(ny-1)-1);q=math.hypot(x,y)/.0134;c,s=math.cos(.35),math.sin(.35);P.append((x*c-y*s,x*s+y*c,1.0150+.0026*max(0,1-q**4)**.6-(.0020 if abs(x)<.0009 and abs(y)<.0115 else 0)))
for i in range(len(xs)-1):
    for j in range(ny-1):F.append((i*ny+j,i*ny+j+1,(i+1)*ny+j+1,(i+1)*ny+j))
b.add(P,F,0,K2)
for k in(K1,K2):
    v,f=loft([[((.0174+.0011*math.cos(a))*math.cos(2*pi*j/n),(.0174+.0011*math.cos(a))*math.sin(2*pi*j/n),1.0) for j in range(n)] for a in[2*pi*i/10 for i in range(11)]]);w_=[]
    for i in range(11):
        a=2*pi*i/10
        for j in range(n):x,y,_=v[i*n+j];w_.append((x,y,.70+W(.345+y)+.0011*math.sin(a)))
    b.add(w_,f,1,k)
swap('CASKET_KEYHOLE',b.mesh('CASKET_KEYHOLE',[GO,RU,ST]))

b=B();fh,fo,ff,fd=[frame(s) for s in('HINGE','OPEN','FOOT','HEAD')]
for fn in(fh,fo):
    for i in range(9):y=-.85+.22*i;oval_screw(b,W(.042)-.0001,y if fn is fo else -y,.042,.0052,fn,0,R.uniform(0,pi),0,.0013+(.0015 if i==3 and fn is fo else 0),.00055)
for fn in(ff,fd):
    for x in(-.24,-.08,.08,.24):oval_screw(b,W(.042)-.0001,x,.042,.0052,fn,0,R.uniform(0,pi),0,.0013,.00055)
o=D.objects.new('CASKET_SCREWS',b.mesh('CASKET_SCREWS',[SC]));link(o,CSH,CR)

b=B()
def rod(P,rad,hexa,m,nn=36):
    rs=[];T=None
    for i,p in enumerate(P):
        d=(P[min(len(P)-1,i+1)]-P[max(0,i-1)]);d/=np.linalg.norm(d);u=np.array([1.,0,0]);w=np.cross(d,u);w/=np.linalg.norm(w);r=rad[i] if hasattr(rad,'__len__') else rad
        rs.append([tuple(p+(u*math.cos(a)+w*math.sin(a))*(r/math.cos(((a+pi/6)%(pi/3))-pi/6)*(1-.03*(abs(((a+pi/6)%(pi/3))-pi/6)>.50)) if hexa else r)) for a in[2*pi*k/nn for k in range(nn)]])
    b.add(*loft(rs,True,(True,True)),m)
def fil(p0,c,p1,r,k=8):
    p0,c,p1=[np.array(q,float) for q in(p0,c,p1)];a=(p0-c)/np.linalg.norm(p0-c)*r+c;e=(p1-c)/np.linalg.norm(p1-c)*r+c;return[(1-t)**2*a+2*(1-t)*t*c+t*t*e for t in np.linspace(0,1,k)]
path=[np.array((0,0.,0)),np.array((0,.0018,0)),np.array((0,.04,0))]+fil((0,.04,0),(0,.112,0),(0,.112,.078),.014)+fil((0,.112,0),(0,.112,.077),(0,.19,.077),.012)+[np.array((0,.194,.077))]
rod(path,[.0036]+[.0048]*(len(path)-1),True,0)
gv=[(.0052,.1255),(.0074,.1262),(.0080,.1280),(.0080,.1300),(.0072,.1312),(.0070,.1330)]+[(.0078+.0018*math.sin(pi*t)+(.00045 if k%2 else 0),.1335+.050*t) for k,t in enumerate(np.linspace(0,1,34))]+[(.0072,.1845),(.0082,.1862),(.0082,.1885),(.0070,.1900),(.0040,.1905)]
v,f=lathe(gv,40);b.add([(x,z,.077+y) for x,y,z in v],f,1);v,f=lathe([(.0062,.1905),(.0066,.1912),(.0060,.1945),(.0030,.1960),(.0001,.1962)],24);b.add([(x,z,.077+y) for x,y,z in v],f,0)
o=swap('CRANK',b.mesh('CRANK',[ST,GR]));o.parent=O['KEYHOLE_POS'];o.location=(0,.06,0);o.rotation_euler=(0,0,0);o.matrix_parent_inverse=Matrix();D.collections['CASKET_CRANK'].hide_render=True;tick('hardware')

LF=O['LID_FOOT_SHELL'];bv=BVHTree.FromObject(LF,bpy.context.evaluated_depsgraph_get()) if False else None
bm=bmesh.new();bm.from_mesh(LF.data);bv=BVHTree.FromBMesh(bm);bm.free()
pc,nn,_,_=bv.ray_cast(V((.351,.952,1)),V((0,0,-1)))
if nn.z<0:nn=-nn
X_=V((-1,0,0));Y_=nn.cross(X_).normalized();PM=Matrix((X_,Y_,nn)).transposed().to_4x4();PM.translation=pc-nn*.0003;print('PLATE',pc[:],nn[:])
def rrect(w,h,r,n=8):return[(sx*(w/2-r)+r*math.cos(a0+pi/2*i/n),sy*(h/2-r)+r*math.sin(a0+pi/2*i/n)) for sx,sy,a0 in((1,1,0),(-1,1,pi/2),(-1,-1,pi),(1,-1,3*pi/2)) for i in range(n+1)]
b=B();w_,h_=.112,.036;rs=[]
for i,z in((0,-.0012),(0,.0008),(.0003,.0012),(.0008,.0014),(.0022,.0014),(.0026,.0011),(.0030,.0011),(.0034,.0013)):rs.append([(x,y,z) for x,y in rrect(w_-2*i,h_-2*i,max(.0005,.0040-i))])
b.add(*loft(rs,True,(False,True)));me=b.mesh('NAMEPLATE',[plated('S16_gold_plate',(.29,.195,.105),(.53,.375,.21),.27,.16,.7)]);o=D.objects.new('NAMEPLATE',me);link(o,CLF,O['LID_FOOT_HINGE']);o.matrix_local=PM
INK=plain('S16_engrave',(.010,.007,.005),.7);FS=D.fonts.load(CL+'/fonts/FilmSerif.ttf')
def text(name,body,size,mt,par,M,col,font=FS,space=1.05,off=0.,align='CENTER'):
    c=D.curves.new(name,'FONT');c.body=body;c.font=font;c.size=size;c.align_x=align;c.align_y='CENTER';c.space_character=space;c.offset=off;c.resolution_u=5;t=D.objects.new(name,c);S.collection.objects.link(t);bpy.context.view_layer.update();me=D.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get()));D.objects.remove(t);D.curves.remove(c)
    me.materials.clear();me.materials.append(mt);o=D.objects.new(name,me);link(o,col,par);o.matrix_local=M;return o
text('NAMEPLATE_NAME','Carmelo Bonfiglio',.0122,INK,O['LID_FOOT_HINGE'],PM@Matrix.Translation((0,.0050,.00136)),CLF);text('NAMEPLATE_DATES','1935 — 2026',.0078,INK,O['LID_FOOT_HINGE'],PM@Matrix.Translation((0,-.0082,.00136)),CLF,space=1.12)
CT=D.collections.new('CASKET_TAG');D.collections['CASKET'].children.link(CT)
def tagpt(u,v_,lift=.00035):
    z=.186+v_;c=max(0,(u/.045+v_/.026-1.25));return V((.183-u,.70+W(z)+lift+.006*c*c,z))
nu,nv_=41,25;vs=[tagpt((i/(nu-1)-.5)*.090,(j/(nv_-1)-.5)*.054) for i in range(nu) for j in range(nv_)];fs=[(i*nv_+j,(i+1)*nv_+j,(i+1)*nv_+j+1,i*nv_+j+1) for i in range(nu-1) for j in range(nv_-1)]
PA=plain('S16_paper',(.62,.60,.53),.72,0,.18,40,.00012,.05);tg=D.objects.new('TAG_FUNERAL_HOME',mesh('TAG_FUNERAL_HOME',vs,fs,PA));link(tg,CT,CR)
HW=D.fonts.load(CL+'/fonts/ZhiMangXing-Regular.ttf');IK=plain('S16_tag_ink',(.012,.014,.035),.55);PR=plain('S16_tag_print',(.03,.03,.032),.6)
for nm,tx,sz,mt,u,v_,fo_ in(('TAG_NAME','Mel Bonfiglio',.0150,IK,0,-.004,HW),('TAG_PRINT','FUNERAL HOME',.0060,PR,0,.0190,FS),('TAG_PRINT2','86TH STREET   BROOKLYN, N.Y.',.0034,PR,0,.0135,FS)):
    o=text(nm,tx,sz,mt,CR,Matrix(),CT,fo_)
    for q in o.data.vertices:q.co=tagpt(q.co.x+u,q.co.y+v_,.00055)
v=[];f=[]
for y in(.0098,-.0165,-.0205):k=len(v);v+=[tagpt(-.040+.08*i/20,y+s*.00015,.00055) for i in range(21) for s in(-1,1)];f+=[(k+2*i,k+2*i+2,k+2*i+3,k+2*i+1) for i in range(20)]
o=D.objects.new('TAG_RULES',mesh('TAG_RULES',v,f,PR));link(o,CT,CR);tick('plates')

def velvet(name,base=(.745,.722,.668),satin=.25,scale=8.3):
    m,n,p=material(name);ob=n.n('TexCoord',out=3);va=n.N.new('ShaderNodeValue');va.name=va.label='SATIN';va.outputs[0].default_value=satin;sa=va.outputs[0]
    t=n.img(IM_C,n.n('Mapping',ob,(0,0,0),(0,0,.3),(scale,)*3),True);big=n.noise(ob,9,4,.6);lay=n.ramp(n.noise(ob,16,3,.5,1.2),.44,.56)
    ao=n.n('AmbientOcclusion',out=None,samples=4);ao.inputs['Distance'].default_value=.018;cr=n.ramp(ao.outputs['AO'],.85,.25)
    c=n.mix(n.ramp(t,.25,.75),tuple(v*.86 for v in base),tuple(min(1,v*1.10) for v in base));c=n.mix(n.mul(lay,.22),c,tuple(v*.80 for v in base));c=n.mix(n.mul(cr,.55),c,(base[0]*.60,base[1]*.55,base[2]*.49));c=n.mix(n.mul(n.ramp(big,.55,.8),.12),c,(.52,.48,.41));n.put(p.inputs['Base Color'],c)
    n.put(p.inputs['Roughness'],n.mix(sa,.90,n.m('MULTIPLY_ADD',n.sub(t,.5),.3,.42),False));p.inputs['Sheen Tint'].default_value=(1,.985,.95,1);n.put(p.inputs['Sheen Weight'],n.mix(sa,.65,.25,False));n.put(p.inputs['Sheen Roughness'],n.mix(lay,.28,.42,False));n.put(p.inputs['Specular IOR Level'],n.mix(sa,.12,.60,False))
    p.inputs['Subsurface Weight'].default_value=.0
    bp=n.n('Bump',out=None);bp.inputs['Strength'].default_value=.55;bp.inputs['Distance'].default_value=.0007;n.put(bp.inputs['Height'],t);n.put(p.inputs['Normal'],bp.outputs[0]);return m
VE=velvet('S16_velvet_ivory');velvet('S16_velvet_flat',satin=.10)
def fold(ph):
    return np.abs(np.sin(ph))**.62
def gathers(L,lo,hi,seed):
    r=np.random.default_rng(seed);w=[];s=0
    while s<L:q=r.uniform(lo,hi)*(1.5 if r.random()<.12 else 1);w.append(q);s+=q
    w=np.array(w)*L/s;e=np.concatenate([[0],np.cumsum(w)]);n=int(L*2.2);return e,r.uniform(.38,1.22,len(w)),r.normal(0,1.5,len(w)),[(r.uniform(0,L),r.uniform(.025,.075),r.choice((-1,1))*r.uniform(.015,.045)) for _ in range(n)]
def shirr(u,v,L,g):
    """render script"""
    e,am,ln=g[:3];U=u+.0035*np.sin(v*5+u*40)+.004*np.sin(v*9+u*17)
    for c_,w_,k_ in g[3]:q=np.exp(-(((u-c_+L/2)%L-L/2)/w_)**2);U=U+q*k_*(v-.5)*(1+.5*np.sin(v*6+c_*9))
    U=U%L;i=np.clip(np.searchsorted(e,U,'right')-1,0,len(am)-1);t=(U-e[i])/(e[i+1]-e[i]);t=np.clip(t+.10*np.tanh(ln[i])*np.sin(v*pi)*t*(1-t)*4,0,1);return am[i]*np.sin(pi*t)**.55*(1-.28*np.clip(np.sin(v*7+ln[i]*3),0,1))
def side_lining():
    p=dense(rt,.0014);N_=nrm(p);sg=np.hypot(*(np.roll(p,-1,0)-p).T);u=np.concatenate([[0],np.cumsum(sg)[:-1]]);L=sg.sum();g=gathers(L,.0105,.0215,5)

    pr=np.array([(-.0265,.4290,.0),(-.0290,.4315,.0006),(-.0335,.4329,.0014),(-.0390,.4329,.0020),(-.0440,.4298,.0024),(-.0475,.4270,.0024),(-.0490,.4215,.0016),(-.0480,.4170,.0008),(-.0500,.4130,.0016),(-.0550,.4070,.0036),(-.0590,.3970,.0050),(-.0625,.3800,.0062),(-.0655,.3600,.0068),(-.0680,.3400,.0066),(-.0690,.3200,.0056),(-.0690,.3020,.0040)])
    k=np.linspace(0,len(pr)-1,46);q=np.stack([np.interp(k,range(len(pr)),pr[:,i]) for i in range(3)],1);rs=[]
    q[:,:2]=np.stack([np.convolve(np.pad(q[:,i],2,'edge'),[.1,.2,.4,.2,.1],'valid') for i in range(2)],1)
    for j,(o_,z,h) in enumerate(q):
        v=j/45;d=o_-(shirr(u,np.full_like(u,v),L,g)-.35)*h;d=d+.0012*np.sin(u*9+v*4)*(v>.3);zz=z-.0022*np.sin(u*3.1)*max(0,v-.2)+(shirr(u,np.full_like(u,v),L,g)-.5)*h*.35*(v<.2);rs.append(np.column_stack([p+N_*d[:,None],zz]))
    v,f=loft([[tuple(x) for x in r] for r in rs],True,(False,False),True);return v,f
v,f=side_lining();swap('LINING_SIDES',mesh('LINING_SIDES',v,f,VE))

v,f=[],[]
pc_=dense(rt,.006);Nn=nrm(pc_);cs=[(-.0495+.0021*math.cos(a),.4183+.0021*math.sin(a)) for a in[2*pi*i/10 for i in range(10)]]
v,f=band(pc_,cs+[cs[0]]);VC=velvet('S16_satin_cord',(.74,.705,.63),.95,14.);o=D.objects.new('LINING_CORD',mesh('LINING_CORD',v,f,VC));link(o,D.collections['CASKET_INTERIOR'],CR)
def tufted(name,xs,ys,z0,par,col,sd,A=.098,Bq=.112,H=.020):
    """render script"""
    r=np.random.default_rng(sd);x0,x1=xs;y0,y1=ys;nx=int((x1-x0)/.0021);ny=int((y1-y0)/.0021);X,Y=np.meshgrid(np.linspace(x0,x1,nx),np.linspace(y0,y1,ny),indexing='ij');cx=(x0+x1)/2;cy=(y0+y1)/2;X0_,Y0_=X,Y;ph=r.uniform(0,6.28,6);wx=lambda x,y:.0042*np.sin(y*21+ph[0]+x*9)+.0026*np.sin(y*47+x*31+ph[1]);wy=lambda x,y:.0045*np.sin(x*23+ph[2]+y*7)+.0028*np.sin(x*51-y*29+ph[3]);X,Y=X+wx(X0_,Y0_),Y+wy(X0_,Y0_)
    a=(X-cx)/A+(Y-cy)/Bq;b=(X-cx)/A-(Y-cy)/Bq;fa,fb=a-np.floor(a),b-np.floor(b);ia,ib=np.floor(a).astype(int),np.floor(b).astype(int);h=lambda i,j,s:np.modf(np.abs(np.sin(i*12.9898+j*78.233+s*37.7)*43758.5453))[0]
    pil=(np.sin(pi*fa)*np.sin(pi*fb));Hc=H*(.88+.24*h(ia,ib,1))
    lean=.35*(h(ia,ib,7)-.5)*np.sin(2*pi*fa)+.35*(h(ia,ib,8)-.5)*np.sin(2*pi*fb);z=Hc*np.clip(pil,0,1)**.42*(1+lean)
    da=np.minimum(fa,1-fa)*A*.7;db=np.minimum(fb,1-fb)*A*.7;na,nb=np.round(a).astype(int),np.round(b).astype(int);dx=X-(cx+(na+nb)/2*A);dy=Y-(cy+(na-nb)/2*Bq);d=np.hypot(dx,dy);th=np.arctan2(dy,dx)
    for m_,k in((5,1.),(9,.7),(13,.4)):z+=.0017*k*np.cos(m_*th+6.28*h(na,nb,m_))*np.exp(-d/.024)*np.clip(d/.010,0,1)
    lay=np.exp(-(np.minimum(da,db)/.0035)**2);z-=.0022*lay*np.clip(d/.02,0,1)*(.6+.8*h(na,nb,3))
    z-=.004*np.exp(-(d/.008)**2);z+=.0008*np.sin(X*61+Y*23)+.0006*np.sin(Y*83-X*31)
    X,Y=X0_,Y0_;ed=np.minimum(np.minimum(X-x0,x1-X),np.minimum(Y-y0,y1-Y));z=z*np.clip(ed/.022,0,1)**.5-.004*(1-np.clip(ed/.012,0,1))
    P=np.stack([X,Y,z0-z],-1).reshape(-1,3);F=[(i*ny+j,(i+1)*ny+j,(i+1)*ny+j+1,i*ny+j+1) for i in range(nx-1) for j in range(ny-1)]
    bt=B();i0=int(max(abs(x0-cx)/A,abs(y0-cy)/Bq))*2+3
    for i in range(-i0,i0):
        for j in range(-i0,i0):
            bx,by=cx+(i+j)/2*A,cy+(i-j)/2*Bq;bx,by=bx-float(wx(bx,by)),by-float(wy(bx,by))
            if x0+.022<bx<x1-.022 and y0+.022<by<y1-.022:
                rr=.0074;vv,ff=lathe([(rr*.55,-.0035),(rr*.96,-.0018),(rr,0),(rr*.93,.0016),(rr*.75,.0031),(rr*.45,.0042),(.0004,.0046)],24,(False,True));tx,ty=r.normal(0,.10,2);bt.add([(bx+p,by+q,z0-.0002-(w+p*tx+q*ty)) for p,q,w in vv],ff)
    o=swap(name+'_TUFT',mesh(name+'_TUFT',P,F,VE));o=swap(name+'_BUTTONS',bt.mesh(name+'_BUTTONS',[VE]));return
def lidz(x):return float(np.interp(.351-abs(x-.351),LX,LZ))
def border(name,x0,x1,y0,y1,zin,ends,sd,seam):
    """render script"""
    outer=[];r=.085
    X0,X1=.026,.676;YE=1.024*ends;YS=seam
    def rr(xa,xb,ya,yb,ra):
        q=[];yo,yi=(yb,ya) if ends>0 else(ya,yb);s=ends
        cs=[(xb-ra,yo-s*ra,0),(xa+ra,yo-s*ra,pi/2)];pts=[(xb,yi)]
        for cx,cy,a0 in cs:pts+=[(cx+ra*math.cos(a0+pi/2*i/10),cy+s*ra*math.sin(a0+pi/2*i/10)) for i in range(11)]
        pts+=[(xa,yi)];return dense(np.array(pts),.0016)
    ya,yb=(YS,YE) if ends>0 else(YE,YS);p=rr(X0,X1,ya,yb,.085);sg=np.hypot(*(np.roll(p,-1,0)-p).T);u=np.concatenate([[0],np.cumsum(sg)[:-1]]);L=sg.sum();g=gathers(L,.012,.026,sd)
    c=np.array([(x0+x1)/2,(y0+y1)/2]);qx=np.clip(p[:,0],x0,x1);qy=np.clip(p[:,1],y0,y1);corner=np.stack([qx,qy],1);nin=corner-p;w=np.hypot(*nin.T);rows=34;rs=[]
    for j in range(rows):
        t=j/(rows-1);q=p+nin*(t**.9)[...] if False else p+nin*t**.9;zb=.0055+(zin-.0055)*math.sin(t*pi/2)**.85;bul=.020*math.sin(pi*t)**.8
        hgt=.0068*math.sin(pi*min(1,t*1.02))**.45+.0006;z=zb-bul-(shirr(u*(1),np.full_like(u,t),L,g)-.4)*hgt;z=np.minimum(z,zb+.002)
        z=np.where(t<.04,np.maximum(z,.0045),z);rs.append(np.column_stack([q,z]))
    v,f=loft([[tuple(x) for x in r_] for r_ in rs],True);swap(name+'_PUFF',mesh(name+'_PUFF',v,f,VE))
PX_=(.128,.574);ZP=.078
for n_,ys,e,sm_,sd in(('HEAD',(-.925,-.108),-1,.004,11),('FOOT',(.136,.925),1,.056,12)):
    tufted('LID_'+n_,PX_,ys,ZP,None,None,sd);border('LID_'+n_,*PX_,*ys,ZP+.001,e,sd,sm_)
o=O['THROW'];md=o.modifiers.new('d','DECIMATE');md.ratio=.30;bpy.context.view_layer.update();m2=D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));o.modifiers.clear();swap('THROW',m2)
tick('cloth')

e=D.objects.new('DOUBLE_BOTTOM_POS',None);link(e,D.collections['CASKET_FALSE_BOTTOM'],CR);e.location=(0,0,.030);e.empty_display_size=.2;e['用法']='floor of the hidden space, middle: another man lay here, head to -Y'

LOD=D.collections.new('HERO_casket_LOD');S.collection.children.link(LOD);LR=D.objects.new('HERO_CASKET_LOD',None);LOD.objects.link(LR);LC=D.objects.new('CASKET_ROOT_LOD',None);LOD.objects.link(LC);LC.parent=LR;LC.rotation_euler=(0,0,pi)
def flat(name,col,r,met):
    m=D.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*col,1);p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=met;p.inputs['Coat Weight'].default_value=met;p.inputs['Coat Roughness'].default_value=.06;f=m.node_tree.nodes.new('NodeFrame');f.name='LOOK';return m
LB,LD,LI=flat('S16_bronze_lod',(.33,.18,.08),.33,1),flat('S16_gold_lod',(.34,.20,.09),.26,1),flat('S16_velvet_lod',(.72,.66,.54),.85,0)
def low(srcs,name,par,mt,ratio,inv=None):
    bm=bmesh.new()
    for s in srcs:
        o=O[s];t=o.data.copy();t.transform(o.matrix_local if inv else Matrix());bm.from_mesh(t);D.meshes.remove(t)
    me=D.meshes.new(name);bm.to_mesh(me);bm.free();me.materials.clear();me.materials.append(mt);me.polygons.foreach_set('material_index',[0]*len(me.polygons));o=D.objects.new(name,me);link(o,LOD,par);md=o.modifiers.new('d','DECIMATE');md.ratio=ratio;bpy.context.view_layer.update();m2=D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));o.modifiers.clear();o.data=m2;D.meshes.remove(me);m2.name=name;return o
low(['CASKET_BODY'],'CASKET_BODY_LOD',LC,LB,.06);low(['HANDLE_'+k for k in SIDES]+['CASKET_HANDLE_BARS'],'CASKET_HANDLES_LOD',LC,LD,.07,True);low(['CASKET_INNER_WALL','LINING_SIDES'],'CASKET_LINING_LOD',LC,LI,.02)
for n_ in('HEAD','FOOT'):
    h=O[f'LID_{n_}_HINGE'];e=D.objects.new(h.name+'_LOD',None);link(e,LOD,LC);e.location=h.location;low([f'LID_{n_}_SHELL'],f'LID_{n_}_SHELL_LOD',e,LB,.06);low([f'LID_{n_}_PUFF'],f'LID_{n_}_PUFF_LOD',e,LI,.05)
print('LOD faces',sum(len(o.data.polygons) for o in LOD.objects if o.type=='MESH'));LOD.hide_render=True;tick('lod')

for c in(TOP,LOD):c.asset_mark() if False else None
bpy.context.preferences.filepaths.save_version=0;D.collections['CASKET_THROW'].hide_render=True;D.objects['PINE_BOARD_ROOT']['用法']='lift from +X edge, turns about its -X edge'
for _ in range(3):D.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)
for l in list(D.libraries):D.libraries.remove(l)
S.render.image_settings.color_mode='RGB';S.render.image_settings.file_format='PNG';bpy.context.view_layer.update();bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True);D.use_autopack=False
print('OUT',OUT,round(os.path.getsize(OUT)/1e6,1),'MB  faces',sum(len(o.data.polygons) for o in TOP.all_objects if o.type=='MESH'),'images',[(i.name,i.size[:]) for i in D.images])
