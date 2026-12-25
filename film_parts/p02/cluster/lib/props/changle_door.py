"""render script"""
import bpy,os,math,random,numpy as np
from mathutils import Vector,Matrix,Quaternion
import bmesh
TX=os.path.join(os.path.dirname(os.path.abspath(__file__)),'tex'); D=bpy.data; pi=math.pi; S_=lambda:bpy.context.scene
_DOOR={}
_LAST=None; FPS=30.; W,HT=2.0,2.51
HOLE=[(2.222,1.863),(2.229,1.762),(2.270,1.748),(2.299,1.738),(2.387,1.657),(2.469,1.691),(2.556,1.736),(2.558,1.738),(2.607,1.811),(2.617,1.905),(2.592,1.999),(2.545,2.050),(2.541,2.054),(2.492,2.094),(2.384,2.119),(2.296,2.093),(2.262,2.063),(2.243,2.045),(2.216,1.947)]

def _img(p,data=False): i=D.images.load(os.path.join(TX,p),check_existing=True); i.colorspace_settings.name='Non-Color' if data else 'sRGB'; return i
class _T:
    def __init__(s,name): s.m=D.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.N=s.t.nodes.new; s.L=s.t.links.new; s.b=s.t.nodes['Principled BSDF']; s.out=s.t.nodes['Material Output']
    def math(s,op,a,b=0.,c=None,clamp=False):
        n=s.N('ShaderNodeMath'); n.operation=op; n.use_clamp=clamp
        for i,v in enumerate((a,b,c)):
            if v is None: continue
            if hasattr(v,'links'): s.L(v,n.inputs[i])
            else: n.inputs[i].default_value=v
        return n.outputs[0]
    def rng(s,x,a,b,c=0.,d=1.):
        n=s.N('ShaderNodeMapRange'); s.L(x,n.inputs[0])
        for i,v in enumerate((a,b,c,d)): n.inputs[i+1].default_value=v
        return n.outputs[0]
    def noise(s,vec,scale,det=4,rough=.6,stretch=None):
        if stretch: mp=s.N('ShaderNodeMapping'); mp.inputs['Scale'].default_value=stretch; s.L(vec,mp.inputs[0]); vec=mp.outputs[0]
        n=s.N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=det; n.inputs['Roughness'].default_value=rough; s.L(vec,n.inputs['Vector']); return n.outputs[0]
    def mix(s,f,a,b):
        n=s.N('ShaderNodeMix'); n.data_type='RGBA'
        for i,v in((0,f),(6,a),(7,b)):
            if hasattr(v,'links'): s.L(v,n.inputs[i])
            else: n.inputs[i].default_value=v if i==0 else (*v,1)
        return n.outputs[2]
def steel(axis='Z',name='不锈钢',col=(.50,.49,.465),dirt=1.):
    """render script"""
    nm=f'CLD_{name}_{axis}'; m=D.materials.get(nm)
    if m: return m
    T=_T(nm); tc=T.N('ShaderNodeTexCoord').outputs; P=tc['Object']; tx=T.N('ShaderNodeTexImage'); tx.image=_img('cldoor_map.jpg',True); T.L(tc['UV'],tx.inputs[0]); sp=T.N('ShaderNodeSeparateColor'); T.L(tx.outputs[0],sp.inputs[0]); gr,oil,ru=sp.outputs
    st={'Z':(1,1,.012),'X':(.012,1,1)}[axis]; hair=T.noise(P,900,2,.5,st); mid=T.noise(P,120,3,.6,st); big=T.noise(P,5,5,.6); fine=T.noise(P,260,4,.7)
    g=T.rng(T.math('MULTIPLY_ADD',fine,.35,T.math('MULTIPLY',gr,dirt)),.20,1.0); rust=T.rng(T.math('MULTIPLY_ADD',fine,.45,ru),.42,.80)
    c=T.mix(T.rng(big,.3,.7),col,tuple(q*.80 for q in col)); c=T.mix(T.math('MULTIPLY',T.rng(hair,.35,.65),.22),c,(.30,.29,.27)); c=T.mix(T.math('MULTIPLY',oil,.38,clamp=True),c,(.26,.235,.20)); c=T.mix(T.math('MULTIPLY',g,.78,clamp=True),c,(.115,.100,.082)); rc=T.mix(T.rng(fine,.35,.65),(.055,.022,.009),(.26,.095,.028)); c=T.mix(rust,c,rc); T.L(c,T.b.inputs['Base Color'])
    T.L(T.math('SUBTRACT',1.,T.math('MAXIMUM',rust,T.math('MULTIPLY',g,.85)),clamp=True),T.b.inputs['Metallic'])
    r=T.math('ADD',T.rng(mid,.3,.7,.24,.38),T.math('MULTIPLY',oil,.20)); r=T.math('ADD',r,T.math('MULTIPLY',g,.36)); r=T.math('MAXIMUM',r,T.math('MULTIPLY',rust,.92),clamp=True); T.L(r,T.b.inputs['Roughness']); T.b.inputs['Anisotropic'].default_value=.45
    h=T.math('ADD',T.math('MULTIPLY',hair,.10),T.math('MULTIPLY',rust,T.math('MULTIPLY',fine,1.6))); h=T.math('ADD',h,T.math('MULTIPLY',g,T.math('MULTIPLY',fine,.5))); h=T.math('ADD',h,T.math('MULTIPLY',big,1.4)); b=T.N('ShaderNodeBump'); b.inputs['Strength'].default_value=.55; b.inputs['Distance'].default_value=.0009; T.L(h,b.inputs['Height']); T.L(b.outputs[0],T.b.inputs['Normal']); return T.m
def plain(name,col,rough=.5,metal=0.,worn=(.45,.42,.36),amt=.5,emit=0):
    nm='CLD_'+name; m=D.materials.get(nm)
    if m: return m
    T=_T(nm); P=T.N('ShaderNodeTexCoord').outputs['Object']; n=T.noise(P,34,6,.65); f=T.noise(P,310,3,.6); pt=T.N('ShaderNodeNewGeometry').outputs['Pointiness']; e=T.rng(pt,.515,.56); k=T.math('MULTIPLY',T.rng(n,.42,.68),amt); c=T.mix(k,col,tuple(q*.45 for q in col)); c=T.mix(T.math('MULTIPLY',e,.8),c,worn); T.L(c,T.b.inputs['Base Color']); T.b.inputs['Metallic'].default_value=metal; T.L(T.rng(n,.25,.75,max(.05,rough-.13),min(1,rough+.18)),T.b.inputs['Roughness']); b=T.N('ShaderNodeBump'); b.inputs['Strength'].default_value=.35; b.inputs['Distance'].default_value=.0004; T.L(f,b.inputs['Height']); T.L(b.outputs[0],T.b.inputs['Normal'])
    if emit: T.b.inputs['Emission Color'].default_value=(.8,.88,1,1); T.b.inputs['Emission Strength'].default_value=emit
    return T.m
def frosted():
    m=D.materials.get('CLD_毛玻璃')
    if m: return m
    T=_T('CLD_毛玻璃'); t=T.t; tc=T.N('ShaderNodeTexCoord').outputs; tx=T.N('ShaderNodeTexImage'); tx.image=_img('cldoor_map.jpg',True); T.L(tc['UV'],tx.inputs[0]); sp=T.N('ShaderNodeSeparateColor'); T.L(tx.outputs[0],sp.inputs[0]); P=tc['Object']
    v=T.N('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value=210; T.L(P,v.inputs['Vector']); b=T.N('ShaderNodeBump'); b.inputs['Strength'].default_value=.6; b.inputs['Distance'].default_value=.0010; T.L(v.outputs['Distance'],b.inputs['Height'])
    T.L(T.mix(T.math('MULTIPLY',sp.outputs[0],.9,clamp=True),(.74,.80,.79),(.30,.275,.23)),T.b.inputs['Base Color']); T.b.inputs['Transmission Weight'].default_value=.55; T.b.inputs['Roughness'].default_value=.36; T.b.inputs['IOR'].default_value=1.45; T.L(b.outputs[0],T.b.inputs['Normal'])
    tl=T.N('ShaderNodeBsdfTranslucent'); T.L(T.mix(sp.outputs[0],(.66,.72,.72),(.26,.24,.20)),tl.inputs[0]); a=T.N('ShaderNodeMixShader'); a.inputs[0].default_value=.55; T.L(T.b.outputs[0],a.inputs[1]); T.L(tl.outputs[0],a.inputs[2])
    lp=T.N('ShaderNodeLightPath'); tr=T.N('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.42,.46,.46,1); q=T.N('ShaderNodeMixShader'); T.L(lp.outputs['Is Shadow Ray'],q.inputs[0]); T.L(a.outputs[0],q.inputs[1]); T.L(tr.outputs[0],q.inputs[2]); T.L(q.outputs[0],T.out.inputs[0]); return T.m
def redpaper(n):
    m=D.materials.get('CLD_红纸_'+n)
    if m: return m
    T=_T('CLD_红纸_'+n); tx=T.N('ShaderNodeTexImage'); tx.image=_img(f'cldoor_red_{n}.png'); tc=T.N('ShaderNodeTexCoord').outputs; T.L(tc['UV'],tx.inputs[0]); hs=T.N('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value=.80; hs.inputs['Value'].default_value=.66; T.L(tx.outputs[0],hs.inputs['Color']); T.L(hs.outputs[0],T.b.inputs['Base Color']); T.L(tx.outputs[1],T.b.inputs['Alpha']); T.b.inputs['Roughness'].default_value=.86
    f=T.noise(tc['Object'],70,6,.65); w=T.noise(tc['Object'],16,4,.55,(1,1,.4)); b=T.N('ShaderNodeBump'); b.inputs['Strength'].default_value=.8; b.inputs['Distance'].default_value=.0022; T.L(T.math('ADD',T.math('MULTIPLY',f,.25),w),b.inputs['Height']); T.L(b.outputs[0],T.b.inputs['Normal']); return T.m

def _add(name,V,F,m,par,smooth=False,uv=None):
    """render script"""
    off=par['at'] if par and 'at' in par else (0,0,0); me=D.meshes.new('CLD_'+name); me.from_pydata([(a-off[0],b-off[1],c-off[2]) for a,b,c in V],[],F); me.update(); me.materials.append(m); o=D.objects.new('CLD_'+name,me); S_().collection.objects.link(o); o.parent=par
    u=me.uv_layers.new(); vi=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',vi); A=np.array(V,np.float32); Q=np.array(uv,np.float32) if uv is not None else np.stack([(A[:,0]+1)/2,A[:,2]/HT],-1); u.data.foreach_set('uv',Q[vi].ravel())
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    return o
def _box(x0,x1,y0,y1,z0,z1,b=.002,seg=2):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); M=Matrix.Diagonal((x1-x0,y1-y0,z1-z0,1)); M.translation=((x0+x1)/2,(y0+y1)/2,(z0+z1)/2); bm.transform(M)
    if b: bmesh.ops.bevel(bm,geom=bm.edges[:]+bm.verts[:],offset=min(b,.45*min(x1-x0,y1-y0,z1-z0)),segments=seg,profile=.5,affect='EDGES')
    bm.verts.index_update(); V=[tuple(v.co) for v in bm.verts]; F=[tuple(v.index for v in f.verts) for f in bm.faces]; bm.free(); return V,F
def _tube(pts,r,n=14,cap=True):
    """render script"""
    P=[Vector(p) for p in pts]; V=[];F=[]; up=None
    for i,p in enumerate(P):
        t=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized(); up=(up-t*up.dot(t)).normalized() if up else t.orthogonal().normalized(); w=t.cross(up); q=r[i] if hasattr(r,'__len__') else r; V+=[tuple(p+q*(up*math.cos(2*pi*k/n)+w*math.sin(2*pi*k/n))) for k in range(n)]
    F=[(j*n+k,j*n+(k+1)%n,(j+1)*n+(k+1)%n,(j+1)*n+k) for j in range(len(P)-1) for k in range(n)]
    if cap: F+=[tuple(range(n))[::-1],tuple(range((len(P)-1)*n,len(P)*n))]
    return V,F
def _join(L):
    V=[];F=[]
    for v,f in L: b=len(V); V+=list(v); F+=[tuple(i+b for i in q) for q in f]
    return V,F
def _lathe(c,prof,n=28):
    """render script"""
    V=[(c[0]+r*math.cos(2*pi*k/n),c[1]+y,c[2]+r*math.sin(2*pi*k/n)) for y,r in prof for k in range(n)]; F=[(j*n+k,(j+1)*n+k,(j+1)*n+(k+1)%n,j*n+(k+1)%n) for j in range(len(prof)-1) for k in range(n)]; return V,F+[tuple(range((len(prof)-1)*n,len(prof)*n))[::-1]]
def _emp(name,at,par):
    e=D.objects.new('CLD_'+name,None); e.empty_display_size=.04; S_().collection.objects.link(e); o=par['at'] if par and 'at' in par else (0,0,0); e.location=[a-b for a,b in zip(at,o)]; e['at']=list(at); e.parent=par; return e
def _smoothby(o,a=40):
    me=o.data; me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(a)); return o
def _bead(a,b,seed,r=.0028):
    """render script"""
    R=random.Random(seed); a,b=Vector(a),Vector(b); n=max(8,int((b-a).length/.0022)); return _tube([a.lerp(b,i/n)+Vector((R.gauss(0,.0004),0,R.gauss(0,.0004))) for i in range(n+1)],[r*(.75+.35*abs(math.sin(i*1.05)))*R.uniform(.85,1.15) for i in range(n+1)],8)
def _screw(c,r=.0045,slot=0.,h=.0022):
    V,F=_lathe(c,[(0,r),(h*.4,r),(h*.85,r*.80),(h,r*.55),(h,r*.02)],18); return V,F
def _panel(name,x0,x1,z0,z1,par,m):
    """render script"""
    nx,nz_=int((x1-x0)/.0065),int((z1-z0)/.0065); U,V=np.meshgrid(np.linspace(0,1,nx+1),np.linspace(0,1,nz_+1)); X=x0+U*(x1-x0); Z=z0+V*(z1-z0); dx=np.minimum(X-x0,x1-X); dz=np.minimum(Z-z0,z1-Z); d=np.minimum(dx,dz); sm=lambda t:np.clip(t,0,1)**2*(3-2*np.clip(t,0,1)); rib=lambda q,c,w:sm(1-np.abs(q-c)/w)
    cx,cz=(x0+x1)/2,(z0+z1)/2; dm=(np.abs(X-cx)/.21+np.abs(Z-cz)/.27); h=.006*rib(d,.055,.020)+.0045*rib(d,.105,.014)+.007*sm((1-dm)*4)-.004*sm((.72-dm)*5)+.004*rib(np.hypot(X-cx,Z-cz),.085,.016); inn=sm(d/.10)
    r=np.random.default_rng(int(abs(x0)*1000)); dent=np.zeros_like(X)
    for _ in range(9): a,b,q=r.uniform(x0+.06,x1-.06),r.uniform(z0+.05,z1-.15),r.uniform(.015,.06); dent-=r.uniform(.0008,.0032)*np.exp(-((X-a)**2+(Z-b)**2)/q**2)
    h=h+inn*(dent+.0012*np.sin(X*17+1)*np.sin(Z*13)); Y=.004+h; n=nx+1; P=np.stack([X,Y,Z],-1).reshape(-1,3); F=[(j*n+i,(j+1)*n+i,(j+1)*n+i+1,j*n+i+1) for j in range(nz_) for i in range(nx)]
    o=_add(name,P.tolist(),F,m,par,True); at=np.array(par['at']); o.shape_key_add(name='Basis')
    for k,A in(('鼓',np.sin(pi*U)*np.sin(pi*V)),('扭',np.sin(2*pi*U)*np.sin(pi*V)),('折',np.sin(pi*U)*np.sin(2*pi*V))): s=o.shape_key_add(name=k); s.slider_min,s.slider_max=-3,3; Q=P-at; Q[:,1]+=.010*A.ravel(); s.data.foreach_set('co',Q.astype(np.float32).ravel())
    return o
def _paper(n,cx,cz,w,h,y,par,rot=0,loose=(1,1),amp=.02,seed=1):
    """render script"""
    nx,nz_=max(10,int(w/.008)),max(10,int(h/.008)); U,V=np.meshgrid(np.linspace(0,1,nx+1),np.linspace(0,1,nz_+1)); r=np.random.default_rng(seed); a=(U-.5)*w; b=(V-.5)*h; c,s=math.cos(rot),math.sin(rot); X=cx+a*c-b*s; Z=cz+a*s+b*c; bub=sum(q*np.sin(U*k1*w*22+p1)*np.sin(V*k2*h*22+p2) for q,k1,k2,p1,p2 in((.0007,1,1.3,r.random()*6,r.random()*6),(.0004,2.1,2.7,r.random()*6,r.random()*6)))
    lu=U if loose[0]>0 else 1-U; lv=V if loose[1]>0 else 1-V; lift=np.clip((lu*w+lv*h-(w+h)*.70)/(.30*(w+h)),0,1)**2; f=lambda g:np.stack([X-lift*amp*g*.35*loose[0],y+.0012+np.abs(bub)*1.0+lift*amp*g,Z-lift*amp*g*.25*loose[1]],-1).reshape(-1,3)
    P=f(1.); k=nx+1; F=[(j*k+i,(j+1)*k+i,(j+1)*k+i+1,j*k+i+1) for j in range(nz_) for i in range(nx)]; o=_add('红纸_'+n,P.tolist(),F,redpaper(n),par,True,np.stack([1-U,V],-1).reshape(-1,2).tolist()); o.shape_key_add(name='Basis'); s_=o.shape_key_add(name='抖'); s_.slider_min,s_.slider_max=-1,3; s_.data.foreach_set('co',(f(2.2)-np.array(par['at'])).astype(np.float32).ravel()); return o
def build(loc=(0,0,0),rz=0,hole=False,light=True,papers=True,name=None):
    global _LAST
    R=D.objects.new('CLD_长乐防盗门',None); R.empty_display_size=.2; S_().collection.objects.link(R); R['at']=[0,0,0]; sz,sx=steel('Z'),steel('X'); dk=plain('铸铁件',(.10,.098,.092),.42,.85,(.45,.43,.40)); br=plain('旧黄铜',(.36,.25,.10),.34,1.,(.62,.47,.22)); P={}
    def add(nm,L,m,par,ang=35): V,F=_join(L); return _smoothby(_add(nm,V,F,m,par),ang)

    add('门框_竖',[_box(s*.955-.045,s*.955+.045,-.05,.06,-.03,HT,.004,3) for s in(-1,1)]+[_box(*sorted((s*.910,s*.898)),-.05,-.024,.0,1.9,.0015) for s in(-1,1)],sz,R); add('门框_横',[_box(-.9105,.9105,-.046,.056,2.41,HT,.004,3),_box(-.9105,.9105,-.046,.056,1.892,1.96,.004,3)],sx,R); add('门槛条',[_box(-.91,.91,-.045,.045,-.028,.0015,.0015)],sx,R)
    add('框焊缝',[_bead((s*.909,.057,z0),(s*.909,.057,z1),7+int(z0*10)+s) for s in(-1,1) for z0,z1 in((2.415,2.505),(1.897,1.955))],sz,R)

    L=[];N=[]; rn=random.Random(3)
    for s in(-1,1):
        for z in(.35,1.2,2.05):
            c=(s*.957+rn.gauss(0,.002),.0600,z+rn.gauss(0,.003)); L.append(_box(c[0]-.030,c[0]+.030,.0595,.0630,c[2]-.026,c[2]+.026,.0012)); N.append(_lathe((c[0],.063,c[2]),[(0,.0112),(.0016,.0112),(.0020,.0104),(.0020,.004)],26)); a=rn.random(); r_=.0098; hexa=[(c[0]+r_*math.cos(a+k*pi/3),c[2]+r_*math.sin(a+k*pi/3)) for k in range(6)]; ch=[(c[0]+r_*.86*math.cos(a+k*pi/3),c[2]+r_*.86*math.sin(a+k*pi/3)) for k in range(6)]; V=[(x,.0648,y) for x,y in hexa]+[(x,.0718,y) for x,y in hexa]+[(x,.0730,y) for x,y in ch]; N.append((V,[(j*6+k,(j+1)*6+k,(j+1)*6+(k+1)%6,j*6+(k+1)%6) for j in(0,1) for k in range(6)]+[tuple(range(12,18))[::-1]])); N.append(_lathe((c[0],.072,c[2]),[(q*.00075,.0050 if q%2 else .0043) for q in range(rn.randint(12,22))]+[(.0170,.0036)] if rn.random()<.6 else [(q*.00075,.0050 if q%2 else .0043) for q in range(9)],18))
    add('膨胀螺丝_耳',L,sz,R); add('膨胀螺丝',N,plain('锈螺丝',(.17,.10,.06),.72,.55,(.34,.30,.26),.8),R)

    add('气窗_栏杆',[_tube([(-.78+.13*i,0,1.95),(-.78+.13*i,0,2.42)],.008,16) for i in range(13)],sz,R); V,F=_box(-.912,.912,.028,.032,1.955,2.415,0); _add('气窗_玻璃',V,F,frosted(),R)

    for nm,s in(('左',-1),('右',1)):
        lf=_emp(nm+'扇',(s*.91,0,0),R); P[nm+'扇']=lf; X=lambda a:s*a; bx=lambda a,b,*q:_box(*sorted((s*a,s*b)),*q)
        add('门梃_'+nm,[bx(.008,.098,-.020,.020,.012,1.888,.003,3),bx(.820,.908,-.020,.020,.012,1.888,.003,3)],sz,lf); add('横梃_'+nm,[bx(.0975,.8205,-.0165,.0165,.012,.092,.003,3),bx(.0975,.8205,-.0165,.0165,.892,1.010,.003,3),bx(.0975,.8205,-.0165,.0165,1.800,1.888,.003,3)],sx,lf)
        B=[_bead((s*a,.0185,z0),(s*a,.0185,z1),int(a*99)+int(z0*31)) for a in(.098,.820) for z0,z1 in((.02,.088),(.896,1.006),(1.804,1.884))]; add('焊缝_'+nm,B,sz,lf)
        P['板'+nm]=_panel('门板_'+nm,*sorted((s*.095,s*.823)),.088,.896,lf,sz)
        add('压条_'+nm,[bx(.098,.108,.0040,.0145,.092,.892,.0015),bx(.810,.820,.0040,.0145,.092,.892,.0015),bx(.108,.810,.0040,.0145,.092,.102,.0015),bx(.108,.810,.0040,.0145,.882,.892,.0015)],sz,lf)
        add('横档_'+nm,[bx(.09,.825,-.0075,.0075,z,z+.015,.0015) for z in(1.192,1.672)],sx,lf)
        for i in range(6):
            x=s*(.201+(5-i)*.1032) if s<0 else .201+i*.1032; zs=[1.0+.81*k/54 for k in range(55)]; V,F=_tube([(x,0,z) for z in zs],.009,18); o=_smoothby(_add(f'栏杆_{nm}_{i+1}',V,F,sz,lf)); P[f'杆{nm}{i+1}']=o
            if s>0 and 1<=i<=4:
                ax=(-.028,-.105,.105,.028)[i-1]; o.shape_key_add(name='Basis'); k=o.shape_key_add(name='弯'); k.slider_max=2; at=lf['at']; k.data.foreach_set('co',np.array([(a-at[0]+ax*math.exp(-((c-1.415)/.15)**2),b-at[1]-.034*math.exp(-((c-1.415)/.17)**2)*(1 if abs(ax)>.05 else .5),c-at[2]) for a,b,c in V],np.float32).ravel())

        x0,x1=sorted((s*.09,s*.828))
        if s>0 and hole:
            H=[(a-1.95,c-.49) for a,c in HOLE][::-1]; cx,cz=.459,1.415; O_=[]
            for a,c in H:
                dx,dz=a-cx,c-cz; t=min(((x1 if dx>0 else x0)-cx)/dx if dx else 9,((1.808 if dz>0 else 1.0)-cz)/dz if dz else 9); O_.append((cx+dx*t,cz+dz*t))
            I=[(a,c) for a,c in H]; n=len(H); cor=[(x0,1.0),(x1,1.0),(x1,1.808),(x0,1.808)]; V=[];F=[]
            for y in(.028,.032): V+=[(a,y,c) for a,c in I]+[(a,y,c) for a,c in O_]
            for i in range(n):
                j=(i+1)%n; F+=[(i,j,n+j,n+i),(2*n+i,3*n+i,3*n+j,2*n+j),(i,2*n+i,2*n+j,j)]
                A,B_=O_[i],O_[j]
                if abs(A[0]-B_[0])>1e-5 and abs(A[1]-B_[1])>1e-5:
                    q=min(cor,key=lambda k:math.hypot(k[0]-A[0],k[1]-A[1])+math.hypot(k[0]-B_[0],k[1]-B_[1])); b=len(V); V+=[(q[0],.028,q[1]),(q[0],.032,q[1])]; F+=[(n+i,n+j,b),(3*n+j,3*n+i,b+1)]
            _add('玻璃_右',V,F,frosted(),lf)
        else: V,F=_box(x0,x1,.028,.032,1.0,1.808,0); _add('玻璃_'+nm,V,F,frosted(),lf)
        add('玻璃压条_'+nm,[_box(x0,x1,.0165,.036,1.0,1.012,.0012),_box(x0,x1,.0165,.036,1.797,1.809,.0012)],sx,lf); add('玻璃压条竖_'+nm,[_box(x0,x0+.011,.020,.036,1.012,1.797,.0012),_box(x1-.011,x1,.020,.036,1.012,1.797,.0012)],sz,lf)
        add('合页_'+nm,[_tube([(s*.909,.026,z-.05),(s*.909,.026,z-.0175)],.009,18) for z in(.27,.97,1.67)]+[_tube([(s*.909,.026,z-.0165),(s*.909,.026,z+.0165)],.009,18) for z in(.27,.97,1.67)]+[_tube([(s*.909,.026,z+.0175),(s*.909,.026,z+.05),(s*.909,.026,z+.056)],[.009,.009,.004],18) for z in(.27,.97,1.67)],dk,lf)
        add('外拉手_'+nm,[_tube([(s*.053,-.02,.96),(s*.053,-.068,.965),(s*.053,-.074,.99),(s*.053,-.074,1.32),(s*.053,-.068,1.345),(s*.053,-.02,1.35)],.011,14)],sz,lf)
    L_,R_=P['左扇'],P['右扇']

    pt=plain('锁盒烤漆',(.135,.128,.115),.40,.25,(.44,.42,.38),.7); add('锁盒',[_box(-.112,-.016,.0195,.0475,.845,.995,.006,4),_box(-.106,-.022,.0470,.0490,.851,.989,.0012)],pt,L_)
    SC=[_screw((x,.0490,z)) for x in(-.099,-.029) for z in(.858,.982)]; add('锁盒螺丝',SC,dk,L_); add('锁盒螺丝口',[_box(-.099-.0038,-.099+.0038,.0509,.0514,.858-.0005,.858+.0005,0),_box(-.0295,-.0285,.0509,.0514,.978,.986,0),_box(-.0996,-.0984,.0509,.0514,.978,.986,0),_box(-.033,-.025,.0509,.0514,.8575,.8585,0)],plain('缝黑',(.006,.006,.006),.9),L_)
    add('锁旋钮',[_lathe((-.066,.049,.945),[(0,.0200),(.003,.0200),(.004,.0155),(.012,.0145),(.013,.0135),(.013,.001)],40),_box(-.0705,-.0615,.060,.079,.930,.960,.004,3)],br,L_); add('锁拨片',[_box(-.090,-.044,.0490,.0500,.884,.900,.0004),_box(-.074,-.062,.0495,.0600,.886,.898,.002)],dk,L_)
    cu=D.curves.new('CLD_锁牌','FONT'); cu.body='闽固'; fp=os.path.join(TX,'..','..','..','fonts','NotoSansSC-Bold.otf'); cu.font=D.fonts.load(fp,check_existing=True); cu.size=.0115; cu.extrude=.0004; cu.align_x='CENTER'; cu.materials.append(pt); t=D.objects.new('CLD_锁牌',cu); S_().collection.objects.link(t); t.parent=L_; t.location=(-.066+.91,.0491,.866); t.rotation_euler=(pi/2,0,pi)
    add('锁扣',[_box(.013,.052,.0195,.0225,.850,.990,.001),_box(.030,.052,.0215,.0450,.866,.974,.004,3)],pt,R_); add('锁扣螺丝',[_screw((.0215,.0225,z)) for z in(.857,.983)],dk,R_)
    b=P['锁舌']=_emp('锁舌',(-.016,.034,.925),R); add('锁舌_方',[_box(-.020,.034,.0275,.0405,.898,.922,.0015),_box(-.020,.026,.0285,.0395,.936,.956,.004,3)],steel('X','锁舌钢',(.60,.59,.56),.5),b)

    pin=P['插销']=_emp('插销',(.0,.034,.700),R); V=[_tube([(-.115,.034,.700),(.092,.034,.700),(.098,.034,.700)],[.0062,.0062,.0035],20),_tube([(-.070,.034,.700),(-.070,.052,.694),(-.070,.066,.690)],[.0045,.0045,.0055],14)]; add('插销杆',V,steel('X','锁舌钢',(.60,.59,.56),.5),pin)
    for q,par in(((-.100,-.034),L_),((.040,.076),R_)):
        x0,x1=q; add('插销座',[_box(x0-.012,x1+.012,.0195,.0218,.676,.724,.0008)]+[_tube([(x,.0215,.688),(x,.034,.689),(x,.0425,.694),(x,.0440,.700),(x,.0425,.706),(x,.034,.711),(x,.0215,.712)],.0024,10) for x in(x0,x1)],dk,par); add('插销座螺丝',[_screw((x,.0218,z),.0036) for x in(x0-.004,x1+.004) for z in(.680,.720)],dk,par)
    lk=P['挂锁']=_emp('挂锁',(-.086,.036,.6935),pin); add('挂锁梁',[_tube([(-.0975,.036,.664)]+[(-.086+.0115*math.cos(a),.036,.682+.0115*math.sin(a)) for a in np.linspace(pi,0,13)]+[(-.0745,.036,.664)],.0027,12)],steel('Z','锁舌钢',(.60,.59,.56),.5),lk); add('挂锁身',[_box(-.1045,-.0675,.0285,.0435,.634,.665,.004,4)],br,lk)

    add('地插销',[_tube([(.055,.030,-.012),(.055,.030,.300)],.0055,16),_tube([(.055,.030,.255),(.055,.050,.255),(.055,.056,.246)],.0040,12)]+[_box(.036,.074,.0195,.0215,z-.018,z+.018,.0008) for z in(.07,.19,.29)]+[_tube([(.045,.0205,z),(.046,.034,z),(.055,.0385,z),(.064,.034,z),(.065,.0205,z)],.0026,10) for z in(.07,.19,.29)],dk,R_)

    add('猫眼',[_lathe((-.055,.0195,1.420),[(0,.0125),(.0025,.0125),(.0040,.0112),(.0045,.0078),(.0030,.0070)],36)],br,L_); g=plain('猫眼玻璃',(.02,.028,.03),.06,0.,(.02,.03,.03),0.,.9); add('猫眼镜片',[_lathe((-.055,.0215,1.420),[(0,.0070),(.0012,.0052),(.0016,.0028),(.0017,.0001)],28)],g,L_)
    cv=P['猫眼盖']=_emp('猫眼盖',(-.055,.0250,1.4345),L_); add('猫眼盖片',[_lathe((-.055,.0252,1.419),[(0,.0105),(.0008,.0108),(.0014,.0100),(.0014,.001)],30),_tube([(-.060,.0252,1.4345),(-.050,.0252,1.4345)],.0014,10)],br,cv); cv.rotation_euler=(0,1.95,0)

    a,b_=Vector((-.105,.038,1.140)),Vector((.098,.038,1.140)); add('链座_左',[_box(-.122,-.088,.0195,.0225,1.115,1.165,.001),_box(-.112,-.098,.0220,.0400,1.133,1.147,.002)],dk,L_); add('链座_右',[_box(.081,.115,.0195,.0225,1.115,1.165,.001),_box(.091,.105,.0220,.0400,1.133,1.147,.002)],dk,R_); ch=P['门链']=_emp('门链',(-.003,.038,1.140),R); n=17; pts=[]
    f=lambda u:Vector((a.x+(b_.x-a.x)*u,.038,1.140-.072*(1-(2*u-1)**2))); L=[]
    for i in range(n):
        u=(i+.5)/n; t=(f(u+.02)-f(u-.02)).normalized(); up=Vector((0,1,0)) if i%2 else t.cross(Vector((0,1,0))); L.append(_tube([f(u)+t*(.0098*math.cos(q)+(.0018 if math.cos(q)>0 else -.0018))+up*.0050*math.sin(q) for q in np.linspace(0,2*pi,19)],.0014,8,False))
    add('链环',L,steel('X','锁舌钢',(.60,.59,.56),.5),ch,80)

    if papers:
        P['纸']=[_paper('fu',-.46,.55,.33,.33,.0165,L_,pi/4+.03,(1,1),.022,1),_paper('l',.956,1.52,.080,.40,.0605,R,.012,(-1,-1),.016,2),_paper('r',-.956,1.50,.080,.40,.0605,R,-.008,(1,1),.014,3),_paper('h',.10,2.460,.34,.080,.0565,R,.01,(1,-1),.012,4)]

    if light:
        for nm,at,sx_,sy_,e,rot in(('缝光_中',(0,-.030,1.0),.012,1.80,2.2,(-pi/2,0,0)),('缝光_底',(0,-.030,.006),1.76,.009,2.6,(-pi/2,0,0))):
            l=D.lights.new('CLD_'+nm,'AREA'); l.shape='RECTANGLE'; l.size,l.size_y=sx_,sy_; l.energy=e; l.color=(.86,.93,1.); o=D.objects.new('CLD_'+nm,l); S_().collection.objects.link(o); o.parent=R; o.location=at; o.rotation_euler=(pi/2,0,0); o.rotation_euler=Vector((0,1,0)).to_track_quat('-Z','Z').to_euler(); o.visible_camera=False
    R.location=loc; R.rotation_euler=(0,0,rz); _DOOR[R.name]=dict(hits=[],P=P,rest={k:(o.location.copy(),tuple(o.rotation_euler)) for k,o in P.items() if hasattr(o,'location')}); _LAST=R; return R

def _set(idb,path,index,fr,val):
    kw={'index':index} if index>=0 else {}; idb.keyframe_insert(path,frame=int(fr[0]),**kw); full=path
    if hasattr(idb,'id_data') and idb.id_data!=idb: full=idb.path_from_id(path); idb=idb.id_data
    act=idb.animation_data.action
    for l in act.layers:
        for s in l.strips:
            for b in s.channelbags:
                for c in b.fcurves:
                    if c.data_path==full and (index<0 or c.array_index==index):
                        kp=c.keyframe_points; kp.clear(); kp.add(len(fr)); kp.foreach_set('co',np.stack([fr,val],-1).astype(np.float32).ravel()); kp.foreach_set('interpolation',np.ones(len(fr),np.int32)); c.update(); return
def ring(t,hz,tau,ph=0.): return np.where(t>=0,np.exp(-np.clip(t,0,None)/tau)*np.sin(2*pi*hz*np.clip(t,0,None)+ph),0.)
def _bake(root):
    q=_DOOR[root.name]; P,H,rs=q['P'],sorted(q['hits'],key=lambda h:h['f']),q['rest']
    if not H: return
    fr=np.arange(min(h['f'] for h in H)-1,max(h['f'] for h in H)+75).astype(float); T=lambda h:(fr-h['f'])/FPS; z=np.zeros(len(fr))
    phi={'左':z.copy(),'右':z.copy()}; M={(s,k):z.copy() for s in'左右' for k in('鼓','扭','折')}; bolt=z.copy(); bz=z.copy(); creep=z.copy(); lock=z.copy(); chain=z.copy(); chz=z.copy(); flap=z.copy(); pap=z.copy(); fx=z.copy()
    for h in H:
        a,t,s=h['a'],T(h),h['side']; o='右' if s=='左' else '左'; x,y=h['at']; sg=-1 if s=='左' else 1; u,v=min(1,max(0,(abs(x)-.095)/.728)),min(1,max(0,(y-.09)/.80)); arm=.45+.65*(1-abs(abs(x)-.0)/.91)
        phi[s]+=.0095*a*arm*ring(t,7.4,.15); phi[o]+=.0050*a*arm*ring(t-1/60,7.4,.13); on=1. if y<.95 else .42
        M[s,'鼓']+=on*.75*a*(.45+.55*math.sin(pi*u)*math.sin(pi*v))*ring(t,9.,.13); M[s,'扭']+=on*.42*a*(math.sin(2*pi*u) or .1)*sg*ring(t,13.5,.055); M[s,'折']+=on*.42*a*(math.sin(2*pi*v)+.15)*ring(t,13.5,.055); M[o,'鼓']+=.22*a*ring(t-1/60,9.,.11)
        bolt-=.0026*a*np.where(t>=0,np.abs(ring(t,6.5,.10,.5)),0); bz+=.0011*a*ring(t,12.,.09); creep+=.0007*a*np.clip(t*12,0,1); lock+=.34*a*ring(t,2.6,.65); chain+=.30*a*ring(t,1.9,.75); chz+=.05*a*ring(t,5.5,.25); flap+=.55*a*ring(t,3.3,.32); pap+=a*np.abs(ring(t,5.2,.28)); fx+=.0007*a*ring(t,11.,.07)
    lim=.0052; phi={s:np.where(p>0,lim*2.1*np.tanh(p/(lim*2.1)),lim*np.tanh(p/lim)) for s,p in phi.items()}
    _set(P['左扇'],'rotation_euler',2,fr,phi['左']); _set(P['右扇'],'rotation_euler',2,fr,-phi['右'])
    ey=.9*(phi['左']+phi['右'])/2
    for s in'左右':
        kb=P['板'+s].data.shape_keys.key_blocks
        for k in('鼓','扭','折'): _set(kb[k],'value',-1,fr,np.clip(M[s,k],-1.6,1.6))
    b=rs['锁舌'][0]; _set(P['锁舌'],'location',0,fr,b.x+np.maximum(bolt,-.009)); _set(P['锁舌'],'location',1,fr,b.y+.9*phi['左']); _set(P['锁舌'],'location',2,fr,b.z+bz)
    b=rs['插销'][0]; _set(P['插销'],'location',0,fr,b.x-np.minimum(creep,.018)); _set(P['插销'],'location',1,fr,b.y+ey); _set(P['插销'],'location',2,fr,b.z-.8*bz); _set(P['插销'],'rotation_euler',0,fr,.16*chz*4)
    _set(P['挂锁'],'rotation_euler',0,fr,np.clip(lock*.35,-.10,.5)); _set(P['挂锁'],'rotation_euler',1,fr,np.clip(lock,-.7,.7)); _set(P['门链'],'location',1,fr,rs['门链'][0].y+ey); _set(P['门链'],'rotation_euler',0,fr,np.maximum(chain,-.16)); _set(P['门链'],'location',2,fr,rs['门链'][0].z+.02*chz)
    _set(P['猫眼盖'],'rotation_euler',1,fr,rs['猫眼盖'][1][1]+np.clip(flap,-.9,.9));
    for i,o in enumerate(P.get('纸',())): _set(o.data.shape_keys.key_blocks['抖'],'value',-1,fr,np.clip((1. if i==0 else .6)*pap+.06*np.sin(fr*.21+i),0,1.6))
    for k,b in((0,root['x0']),(1,root['y0'])): _set(root,'location',k,fr,b+(fx if k else .3*fx))
def _dust(root,h):
    """render script"""
    f,a=h['f'],h['a']; R=random.Random(f*13+int(a*10)); r=np.random.default_rng(f); M=plain('墙灰',(.50,.485,.45),.95,0.,(.5,.5,.46),.2); x0=h['at'][0]
    def src(n):
        s=r.choice(4,n,p=(.42,.33,.15,.10)); x=np.where(r.random(n)<.55,r.normal(x0,.22,n),r.uniform(-.93,.93,n)).clip(-.95,.95); zz=np.array([2.512,1.962,1.012,.898])[s]; y=np.where(s==0,r.uniform(.05,.16,n),np.array([.05,.056,.0185,.0175])[s])+r.uniform(0,.006,n); return x,y,zz
    for nm,n,vt,sz_,dr in(('细',int(420*a),.32,(.00025,.0007),.11),('砂',int(150*a),1.5,(.0005,.0016),.05)):
        if n<4: continue
        x,y,zz=src(n); s=r.uniform(*sz_,n); k=r.uniform(.6,1.35,n); off=np.array([(1,0,-.6),(-.6,.8,-.5),(-.5,-.8,-.4),(0,.1,1)]); V=(np.stack([x,y,zz],-1)[:,None]+s[:,None,None]*off[None]).reshape(-1,3); F=[(4*i+p,4*i+q,4*i+w) for i in range(n) for p,q,w in((0,2,1),(0,1,3),(1,2,3),(2,0,3))]; o=_add(f'灰_{nm}_{f}',V.tolist(),F,M,root); o.shape_key_add(name='Basis'); sk=o.shape_key_add(name='落'); L=np.stack([r.normal(0,dr,n),np.abs(r.normal(.10,dr,n)),-k],-1); sk.data.foreach_set('co',(V+np.repeat(L,4,0)).astype(np.float32).ravel()); sk.slider_max=10
        t1=2.51/.6; T=np.arange(0,int(min(150 if nm=='细' else 50,FPS*(t1/vt)))+1); t=T/FPS; g=vt*t-vt*vt/9.81*(1-np.exp(-9.81*t/vt)); _set(sk,'value',-1,T+f,np.minimum(g,9.9)); _vis(o,f,f+int(T[-1])); o.visible_shadow=False
    n=int(round(5*a+R.random()*2)); x,y,zz=src(max(1,n)); at=Vector((0,0,0)); u=r.uniform(.05,.40,max(1,n))
    for i in range(n):
        s=R.uniform(.0025,.0085)*(1.25 if a>1 else 1); m=6; ang=[2*pi*j/m+R.uniform(-.3,.3) for j in range(m)]; rr=[s*R.uniform(.5,1.1) for _ in ang]; th=s*R.uniform(.12,.25); V=[(q*math.cos(b),q*math.sin(b),R.gauss(0,th*.3)) for b,q in zip(ang,rr)]+[(q*.9*math.cos(b),q*.9*math.sin(b),th) for b,q in zip(ang,rr)]; F=[tuple(range(m))[::-1],tuple(range(m,2*m))]+[(j,(j+1)%m,m+(j+1)%m,m+j) for j in range(m)]; o=_add(f'墙皮_{f}_{i}',V,F,M,root); vt=2.1; z0=float(zz[i]); f1=f+R.randint(0,3); sp=[R.uniform(-14,14) for _ in range(3)]; vx=R.gauss(0,.12); T=0; ks=[]
        while T<60:
            t=T/FPS; z=z0+.004-(vt*t-vt*vt/9.81*(1-math.exp(-9.81*t/vt)))
            if z<.003: break
            ks.append((f1+T,(float(x[i])+vx*t,float(y[i])+float(u[i])*.5*(1-math.exp(-t/.5))+.01,z),[q*t for q in sp])); T+=1
        ks.append((f1+T,(ks[-1][1][0],ks[-1][1][1]+.004,.0015),[0,0,ks[-1][2][2]])); tb=ks[-1]; ks.append((f1+T+2,(tb[1][0]+vx*.10,tb[1][1]+.02,.010),[.8,.5,tb[2][2]+1])); ks.append((f1+T+5,(tb[1][0]+vx*.2,tb[1][1]+.035,.0012),[0,0,tb[2][2]+1.6])); fr=np.array([k[0] for k in ks],float)
        for c in range(3): _set(o,'location',c,fr,np.array([k[1][c] for k in ks])); _set(o,'rotation_euler',c,fr,np.array([k[2][c] for k in ks]))
        _vis(o,f1,None)
def _vis(o,a,b):
    for q,v in((min(1,a-1),True),(a,False))+(((b,True),) if b else ()):
        o.hide_render=o.hide_viewport=v; o.keyframe_insert('hide_render',frame=q); o.keyframe_insert('hide_viewport',frame=q)
def pound(frame,strength=1.,at=None,side=None,door=None,dust=True,bake=True):
    """render script"""
    root=door or _LAST; q=_DOOR[root.name]; R=random.Random(int(frame)*7+1)
    if 'x0' not in root: root['x0'],root['y0']=root.location.x,root.location.y
    side=side or ('左' if at and at[0]<0 else '右' if at else R.choice('左右')); at=at or ((-1 if side=='左' else 1)*R.uniform(.12,.55),R.choice((R.uniform(.45,.86),R.uniform(.60,.88),1.0))); h=dict(f=int(frame),a=float(strength),at=at,side=side); q['hits'].append(h)
    if dust and strength>=.35: _dust(root,h)
    if bake: _bake(root)
    return h
def pounds(hits,door=None,dust=True):
    for i,(f,a) in enumerate(hits): pound(f,a,side='右左'[i%2],door=door,dust=dust,bake=False)
    _bake(door or _LAST)
def bend(ks,door=None):
    P=_DOOR[(door or _LAST).name]['P']; fr=np.array([k[0] for k in ks],float); v=np.array([k[1] for k in ks],float)
    for i in range(2,6): _set(P[f'杆右{i}'].data.shape_keys.key_blocks['弯'],'value',-1,fr,v)
OLD=('门框','门梃','门板','栏杆_','横','压花','毛玻璃_','网_杆0.008_8_旧不锈钢管','网_杆0.014_10_旧不锈钢管','网_杆0.01_8_旧不锈钢管','锁盒','锁扣','锁舌','链座','网_链环','网_锁钮')
def fit_1304(hits=None,loc=(1.95,.08,.49),**k):
    old=[]
    for o in D.objects:
        n=o.name
        if not n.startswith('CLD_') and n.startswith(OLD) and o.type in('MESH','CURVE'):
            x,y=(sum((o.matrix_world@Vector(c))[i] for c in o.bound_box)/8 for i in(0,1))
            if .9<x<3. and -.1<y<.2: old.append(o)
    d=build(loc,0,hole=True,**k); b=D.objects.get('栏杆_1_3'); a=b and b.data.shape_keys and b.data.shape_keys.animation_data; c=None
    if a and a.action: c=next((c for l in a.action.layers for s in l.strips for g in s.channelbags for c in g.fcurves if '弯' in c.data_path),None)
    if c: bend([tuple(p.co) for p in c.keyframe_points],d)
    else: bend([(1,.18),(189,.18),(191,1.1),(194,1)],d)
    for o in old:
        o.animation_data and [setattr(q,'mute',True) for l in (o.animation_data.action.layers if o.animation_data.action else ()) for s in l.strips for g in s.channelbags for q in g.fcurves if 'hide' in q.data_path]; o.hide_render=o.hide_viewport=True
    if hits: pounds(hits,d)
    print('长乐门：藏掉旧件',len(old)); return d
