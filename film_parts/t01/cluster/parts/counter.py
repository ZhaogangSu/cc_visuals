"""render script"""
import bpy,math,os,random
import numpy as np
from mathutils import Vector as V,Matrix,Euler
H=os.path.dirname(os.path.abspath(__file__)); TEX=os.path.join(H,'tex'); pi=math.pi; ST={}
RATE=.5
def state(r): return ST[r.name]
def _img(n,cs='sRGB'):
    p=os.path.join(TEX,n)
    if not os.path.exists(p): return None
    i=bpy.data.images.load(p,check_existing=True); i.colorspace_settings.name=cs; return i
class G:
    def __init__(s,name):
        s.m=bpy.data.materials.new('钞机屏_'+name); s.m.use_nodes=True; s.N=s.m.node_tree.nodes; s.L=s.m.node_tree.links; s.b=next(n for n in s.N if n.type=='BSDF_PRINCIPLED'); s.p=s.b.inputs; s.out=next(n for n in s.N if n.type=='OUTPUT_MATERIAL'); tc=s.n('TexCoord'); s.ob=tc.outputs['Object']; s.uv=tc.outputs['UV']; oi=s.n('ObjectInfo'); s.rnd=oi.outputs['Random']
        q=s.n('VectorMath'); q.operation='ADD'; s.L.new(s.ob,q.inputs[0]); cb=s.n('CombineXYZ'); s.L.new(s.rnd,cb.inputs[0]); s.L.new(s.rnd,cb.inputs[2]); s.L.new(cb.outputs[0],q.inputs[1]); s.v=q.outputs[0]
    def n(s,t): return s.N.new('ShaderNode'+t)
    def put(s,v,i):
        if isinstance(v,(int,float)): i.default_value=v
        elif isinstance(v,tuple): i.default_value=(*v,1)
        else: s.L.new(v,i)
    def ma(s,op,a,b=0.,clamp=False):
        q=s.n('Math'); q.operation=op; q.use_clamp=clamp; s.put(a,q.inputs[0]); s.put(b,q.inputs[1]); return q.outputs[0]
    def mul(s,*a):
        r=a[0]
        for x in a[1:]: r=s.ma('MULTIPLY',r,x)
        return r
    def mix(s,f,a,b): q=s.n('Mix'); q.data_type='RGBA'; s.put(f,q.inputs[0]); s.put(a,q.inputs[6]); s.put(b,q.inputs[7]); return q.outputs[2]
    def nz(s,sc,det=4,ro=.6,st=None,dist=0):
        q=s.n('TexNoise'); q.inputs['Scale'].default_value=sc; q.inputs['Detail'].default_value=det; q.inputs['Roughness'].default_value=ro; q.inputs['Distortion'].default_value=dist; v=s.v
        if st: m=s.n('Mapping'); m.inputs['Scale'].default_value=st; m.inputs['Rotation'].default_value=(.2,.4,.7); s.L.new(v,m.inputs[0]); v=m.outputs[0]
        s.L.new(v,q.inputs['Vector']); return q.outputs[0]
    def ramp(s,x,a,b,c=0.,d=1.): q=s.n('MapRange'); q.interpolation_type='SMOOTHSTEP'; s.put(x,q.inputs[0]); [setattr(q.inputs[i+1],'default_value',v) for i,v in enumerate((a,b,c,d))]; return q.outputs[0]
    def bump(s,h,st,d,nrm=None):
        q=s.n('Bump'); q.inputs['Strength'].default_value=st; q.inputs['Distance'].default_value=d; s.L.new(h,q.inputs['Height'])
        if nrm: s.L.new(nrm,q.inputs['Normal'])
        return q.outputs[0]
    def ao(s,d,k=6): q=s.n('AmbientOcclusion'); q.samples=k; q.inputs['Distance'].default_value=d; return q.outputs['AO']
    def bev(s,r): q=s.n('Bevel'); q.samples=6; q.inputs[0].default_value=r; return q.outputs[0]
    def edge(s,r):
        ge=s.n('NewGeometry'); d=s.n('VectorMath'); d.operation='DOT_PRODUCT'; s.L.new(s.bev(r),d.inputs[0]); s.L.new(ge.outputs['Normal'],d.inputs[1]); return s.ramp(d.outputs['Value'],.985,.86)
    def up(s): ge=s.n('NewGeometry'); q=s.n('SeparateXYZ'); s.L.new(ge.outputs['Normal'],q.inputs[0]); return q.outputs[2]
    def xyz(s): q=s.n('SeparateXYZ'); s.L.new(s.ob,q.inputs[0]); return q.outputs
def plastic(name,base,yellow,rough=.42,grime=1.,vents=False):
    g=G(name); x,y,z=g.xyz(); big=g.nz(11,5,.6,None,.6); mid=g.nz(46,5,.65); fine=g.nz(300,3,.6); sc=g.nz(60,2,.5,(1,46,1)); sc2=g.nz(44,2,.5,(38,1,3)); up=g.up()
    yf=g.ma('ADD',g.ramp(big,.30,.70,.15,.75),g.mul(g.ramp(up,.0,.8),.35)); c=g.mix(yf,base,yellow)
    hand=g.mul(g.ramp(mid,.46,.70),g.ramp(big,.35,.6),.62*grime); c=g.mix(hand,c,(.13,.095,.055))
    crev=g.mul(g.ramp(g.ao(.010),.82,.30),g.ramp(mid,.25,.6,.45,1.),.88*grime); c=g.mix(crev,c,(.030,.023,.015))
    ed=g.mul(g.edge(.0011),g.ramp(mid,.42,.58)); c=g.mix(g.mul(ed,.55),c,(.70,.66,.55))
    s1=g.ma('MAXIMUM',g.ramp(sc,.655,.70),g.ramp(sc2,.665,.71)); s1=g.mul(s1,g.ramp(big,.42,.62)); c=g.mix(g.mul(s1,.38),c,(.66,.62,.52))
    dust=g.mul(g.ramp(up,.35,.95),g.ramp(mid,.30,.62,.25,.75),g.ramp(big,.3,.6,.3,1.));
    if vents:
        vm=g.mul(g.ramp(g.ma('ABSOLUTE',g.ma('SUBTRACT',y,.070)),.046,.026),g.ramp(z,.030,.046),g.ramp(z,.150,.080)); lint=g.nz(210,4,.7,(1,1,.22)); dust=g.ma('MAXIMUM',dust,g.mul(vm,g.ramp(lint,.40,.62,.15,.95)))
    c=g.mix(g.mul(dust,.62),c,(.235,.215,.18)); g.L.new(c,g.p['Base Color'])
    r=g.ma('ADD',rough,g.mul(g.ma('SUBTRACT',mid,.5),.34)); r=g.ma('ADD',r,g.mul(dust,.35)); r=g.ma('SUBTRACT',r,g.mul(g.ramp(big,.55,.72),.14)); g.L.new(g.ma('MAXIMUM',r,.12),g.p['Roughness']); g.p['Subsurface Weight'].default_value=.04; g.p['Subsurface Scale'].default_value=.002; g.p['IOR'].default_value=1.46
    g.L.new(g.bump(g.nz(1500,2,.5),.10,.0002,g.bump(g.ma('ADD',g.mul(s1,-1.),g.mul(fine,.12)),.25,.0003,g.bev(.0007))),g.p['Normal']); return g.m
def plain(name,c1,c2,rough=.5,metal=0,sc=60,bump=.2,dust=.5,coat=0):
    g=G(name); n=g.nz(sc,5,.65); c=g.mix(g.ramp(n,.38,.66),c1,c2); c=g.mix(g.mul(g.ramp(g.ao(.006),.75,.3),.6),c,(.02,.015,.01)); d=g.mul(g.ramp(g.up(),.3,.95),g.ramp(g.nz(35,4,.6),.35,.65),dust); c=g.mix(d,c,(.22,.20,.17)); g.L.new(c,g.p['Base Color']); g.L.new(g.ma('ADD',rough,g.ma('ADD',g.mul(g.ma('SUBTRACT',n,.5),.3),g.mul(d,.4)),True),g.p['Roughness']); g.p['Metallic'].default_value=metal; g.p['Coat Weight'].default_value=coat; g.L.new(g.bump(g.nz(sc*9,3,.6),bump,.0003,g.bev(.0006)),g.p['Normal']); return g.m
def mats():
    M={}
    M['shell']=plastic('壳',(.40,.385,.335),(.40,.315,.165),.44,1.,True); M['head']=M['shell']; M['dark']=plastic('黑塑料',(.030,.030,.031),(.048,.043,.036),.46,.6)
    M['rubber']=plain('胶轮',(.022,.021,.020),(.055,.050,.043),.72,0,90,.4,.35); M['steel']=plain('钢轴',(.55,.54,.52),(.33,.30,.26),.30,1,70,.12,.25); M['pit']=plain('里头',(.006,.006,.006),(.014,.012,.010),.85,0,40,.1,.5)

    g=G('面膜'); i=g.n('TexImage'); i.image=_img('counter_labels.jpg','Non-Color'); g.L.new(g.uv,i.inputs[0]); n=g.nz(40,5,.65); f=g.nz(14,4,.6); c=g.mix(g.ramp(n,.35,.7),(.040,.047,.055),(.062,.066,.066)); c=g.mix(g.mul(i.outputs[0],.85),c,(.60,.58,.50)); d=g.mul(g.ramp(n,.45,.7),.30); c=g.mix(d,c,(.17,.15,.12)); c=g.mix(g.mul(g.ramp(g.ao(.004),.8,.35),.8),c,(.10,.075,.045)); g.L.new(c,g.p['Base Color']); g.L.new(g.ma('ADD',.26,g.mul(g.ramp(f,.35,.65),.30)),g.p['Roughness']); g.L.new(g.bump(g.nz(700,2,.5),.06,.0002,g.bev(.0005)),g.p['Normal']); M['film']=g.m
    g=G('烟色窗'); n=g.nz(60,5,.65,None,1.); g.p['Base Color'].default_value=(.010,.011,.012,1); g.L.new(g.ma('ADD',.05,g.mul(g.ramp(n,.45,.72),.26)),g.p['Roughness']); sc=g.nz(70,2,.5,(1,60,1)); g.L.new(g.bump(g.ramp(sc,.64,.70),.10,.0002,g.bev(.0004)),g.p['Normal']); M['window']=g.m
    def key(n,a,b):
        g=G(n); ge=g.n('SeparateXYZ'); g.L.new(g.uv,ge.inputs[0]); u=g.ma('SUBTRACT',ge.outputs[0],.5); v=g.ma('SUBTRACT',ge.outputs[1],.45); r=g.ma('SQRT',g.ma('ADD',g.mul(u,u),g.mul(v,v))); nn=g.nz(170,4,.65); w=g.mul(g.ramp(g.ma('ADD',r,g.mul(g.ma('SUBTRACT',nn,.5),.35)),.40,.14),.80); c=g.mix(w,a,b); c=g.mix(g.mul(g.ramp(g.ao(.004),.85,.35),.9),c,(.022,.017,.011)); g.L.new(c,g.p['Base Color']); g.L.new(g.ma('SUBTRACT',.50,g.mul(w,.28)),g.p['Roughness']); g.L.new(g.bump(nn,.12,.0003,g.bev(.0008)),g.p['Normal']); return g.m
    M['key']=key('键灰',(.30,.29,.265),(.58,.565,.52)); M['keyg']=key('键绿',(.035,.16,.075),(.42,.50,.40))
    g=G('票子'); im=_img('cash_front.jpg'); n=g.nz(24,4,.6)
    if im: i=g.n('TexImage'); i.image=im; g.L.new(g.uv,i.inputs[0]); c=i.outputs[0]
    else: c=(.44,.47,.38)
    c=g.mix(g.mul(g.ramp(n,.40,.70),.38),c,(.25,.21,.13)); g.L.new(c,g.p['Base Color']); g.p['Roughness'].default_value=.78; g.L.new(g.bump(g.ma('ADD',g.nz(70,4,.6),g.nz(500,2)),.25,.0006),g.p['Normal']); tl=g.n('BsdfTranslucent'); g.put(c,tl.inputs[0]); mx=g.n('MixShader'); mx.inputs[0].default_value=.22; g.L.new(g.b.outputs[0],mx.inputs[1]); g.L.new(tl.outputs[0],mx.inputs[2]); g.L.new(mx.outputs[0],g.out.inputs[0]); M['note']=g.m
    g=G('票边'); w=g.nz(30,3,.6,(1,1,60)); g.L.new(g.mix(g.ramp(w,.35,.65),(.46,.46,.38),(.25,.235,.17)),g.p['Base Color']); g.p['Roughness'].default_value=.85; M['noteedge']=g.m
    g=G('贴纸'); i=g.n('TexImage'); i.image=_img('counter_stickers.jpg'); g.L.new(g.uv,i.inputs[0]); n=g.nz(60,5,.65); c=g.mix(g.mul(g.ramp(n,.42,.68),.35),i.outputs[0],(.22,.17,.10)); g.L.new(c,g.p['Base Color']); g.p['Roughness'].default_value=.55; g.L.new(g.bump(n,.35,.0006),g.p['Normal']); M['sticker']=g.m

    g=G('残胶'); sp=g.n('SeparateXYZ'); g.L.new(g.uv,sp.inputs[0]); n=g.nz(95,5,.7); n2=g.nz(420,3,.6); f=g.ma('MINIMUM',g.ma('SUBTRACT',.5,g.ma('ABSOLUTE',g.ma('SUBTRACT',sp.outputs[0],.5))),g.ma('SUBTRACT',.5,g.ma('ABSOLUTE',g.ma('SUBTRACT',sp.outputs[1],.5)))); a=g.mul(g.ramp(g.ma('ADD',f,g.mul(g.ma('SUBTRACT',n,.52),.9)),.02,.10),g.ramp(n2,.30,.55,.35,.85)); g.L.new(g.mix(g.ramp(n,.4,.65),(.20,.145,.065),(.09,.07,.045)),g.p['Base Color']); g.L.new(a,g.p['Alpha']); g.p['Roughness'].default_value=.36; g.L.new(g.bump(n2,.5,.0004),g.p['Normal']); M['glue']=g.m
    M['cord']=plain('线',(.020,.020,.021),(.05,.045,.04),.55,0,40,.1,.5); return M
def _link(o,p): bpy.context.scene.collection.objects.link(o); o.parent=p; return o
def _obj(n,vs,fs,m,p,smooth=True,bev=0,seg=3,uvs=None):
    me=bpy.data.meshes.new(n); me.from_pydata([tuple(v) for v in vs],[],fs)
    for a in(m if isinstance(m,(list,tuple)) else [m]): me.materials.append(a)
    if uvs is not None:
        uv=me.uv_layers.new(name='UVMap')
        for l in me.loops: uv.data[l.index].uv=uvs[l.vertex_index]
    me.polygons.foreach_set('use_smooth',[smooth]*len(me.polygons)); o=_link(bpy.data.objects.new(n,me),p)
    if bev: b=o.modifiers.new('B','BEVEL'); b.width=bev; b.segments=seg; b.limit_method='ANGLE'; b.angle_limit=math.radians(35); b.harden_normals=False; w=o.modifiers.new('W','WEIGHTED_NORMAL'); w.keep_sharp=False
    return o
def fillet(P,r,k=5):
    out=[]; n=len(P)
    for i in range(n):
        a,b,c=[V(P[j%n]) for j in(i-1,i,i+1)]; rr=r[i] if isinstance(r,(list,tuple)) else r; u=(a-b); w=(c-b); d=min(rr,u.length*.45,w.length*.45); p,q=b+u.normalized()*d,b+w.normalized()*d
        for j in range(k+1): t=j/k; out.append((1-t)**2*p+2*t*(1-t)*b+t*t*q)
    return out
def prism(n,P,x0,x1,m,par,r=.004,bev=.0025,seg=4):
    q=fillet(P,r); k=len(q); vs=[(x0,p.x,p.y) for p in q]+[(x1,p.x,p.y) for p in q]; area=sum(q[i].x*q[(i+1)%k].y-q[(i+1)%k].x*q[i].y for i in range(k)); fs=[(i,(i+1)%k,k+(i+1)%k,k+i) for i in range(k)]+[tuple(range(k-1,-1,-1)),tuple(range(k,2*k))]
    if area<0: fs=[f[::-1] for f in fs]
    return _obj(n,vs,fs,m,par,bev=bev,seg=seg)
def cyl(n,p0,p1,r,m,par,seg=40,bev=.0008,ridge=0):
    p0,p1=V(p0),V(p1); q=V((0,0,1)).rotation_difference(p1-p0); vs=[]
    for z in(p0,p1):
        for i in range(seg): a=2*pi*i/seg; rr=r*(1-ridge*(i%2)); vs.append(z+q@V((rr*math.cos(a),rr*math.sin(a),0)))
    return _obj(n,vs,[(i,(i+1)%seg,seg+(i+1)%seg,seg+i) for i in range(seg)]+[tuple(range(seg-1,-1,-1)),tuple(range(seg,2*seg))],m,par,bev=bev,seg=2)
def rbox(n,w,h,d,m,par,M,r=.002,bev=.0006):
    q=fillet([(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)],r,6); k=len(q); vs=[(p.x,p.y,0) for p in q]+[(p.x,p.y,d) for p in q]; o=_obj(n,vs,[(i,(i+1)%k,k+(i+1)%k,k+i) for i in range(k)]+[tuple(range(k-1,-1,-1)),tuple(range(k,2*k))],m,par,bev=bev,seg=3,uvs=[(v[0]/w+.5,v[1]/h+.5) for v in vs]); o.matrix_local=M; return o
def sheets(n,num,dz,m,par,rnd,jit=.0012,nx=10,ny=4,curl=.003):
    """render script"""
    vs=[];fs=[];uv=[]
    for i in range(num):
        ox,oy,ro=rnd.gauss(0,jit),rnd.gauss(0,jit*.8),rnd.gauss(0,.006); ph=rnd.uniform(0,6); cc=curl*rnd.uniform(.1,1)*(i/num)**2; b=len(vs); fl=rnd.random()<.5
        for a in range(ny+1):
            for c in range(nx+1):
                u,v=c/nx-.5,a/ny-.5; x,y=u*.156,v*.066; z=i*dz+.00025*math.sin(u*9+ph)*math.cos(v*5+ph)*min(1,i/8)+cc*(abs(u)*2)**5; vs.append((x*math.cos(ro)-y*math.sin(ro)+ox,x*math.sin(ro)+y*math.cos(ro)+oy,z)); uv.append((u+.5,v+.5) if fl else (.5-u,.5-v))
        fs+=[(b+a*(nx+1)+c,b+a*(nx+1)+c+1,b+(a+1)*(nx+1)+c+1,b+(a+1)*(nx+1)+c) for a in range(ny) for c in range(nx)]
    return _obj(n,vs,fs,m,par,uvs=uv)
SEG=[((.12,1.0),(.88,1.0)),((1.,.95),(1.,.55)),((1.,.45),(1.,.05)),((.12,.0),(.88,.0)),((0.,.45),(0.,.05)),((0.,.95),(0.,.55)),((.12,.5),(.88,.5))]; BITS=(63,6,91,79,102,109,125,7,127,111)
def digits(n,num,h,m,par,M,off=0):
    vs=[];fs=[];uv=[]; w=h*.52; t=h*.062; sl=.10
    for d in range(num):
        x0=(num-1-d-(num-1)/2)*h*.86
        for s,(a,b) in enumerate(SEG):
            a,b=V((a[0]*w,a[1]*h)),V((b[0]*w,b[1]*h)); e=(b-a).normalized(); p=V((-e.y,e.x)); a=a+e*t*.5; b=b-e*t*.5; k=len(vs)
            for q in(a,a+e*t+p*t,b-e*t+p*t,b,b-e*t-p*t,a+e*t-p*t): vs.append((x0+q.x-w/2+(q.y-h/2)*sl,q.y-h/2,0)); uv.append(((d+.5+off)/8,(s+.5)/8))
            fs.append(tuple(range(k+5,k-1,-1)))
    o=_obj(n,vs,fs,m,par,False,uvs=uv); o.matrix_local=M
    if o.data.polygons[0].normal.z<0: o.data.flip_normals()
    return o
def digitmat(col,name):
    g=G(name); sp=g.n('SeparateXYZ'); g.L.new(g.uv,sp.inputs[0]); pl=g.ma('FLOOR',g.mul(sp.outputs[0],8.)); sg=g.ma('FLOOR',g.mul(sp.outputs[1],8.)); c=g.n('Value'); on=g.n('Value'); c.outputs[0].default_value=0; on.outputs[0].default_value=1
    num=g.ma('FLOOR',g.ma('ADD',c.outputs[0],.001)); q=g.ma('FLOOR',g.ma('ADD',g.ma('DIVIDE',num,g.ma('POWER',10.,pl)),.0005)); dg=g.ma('MODULO',q,10.); mask=0.
    for i,b in enumerate(BITS): k=g.n('Math'); k.operation='COMPARE'; g.put(dg,k.inputs[0]); k.inputs[1].default_value=i; k.inputs[2].default_value=.3; mask=g.ma('ADD',mask,g.mul(k.outputs[0],float(b)))
    bit=g.ma('MODULO',g.ma('FLOOR',g.ma('ADD',g.ma('DIVIDE',mask,g.ma('POWER',2.,sg)),.0005)),2.); lead=g.ma('MAXIMUM',g.ma('GREATER_THAN',q,.5),g.ma('LESS_THAN',pl,.5)); lit=g.mul(bit,lead,on.outputs[0]); g.p['Base Color'].default_value=(.016,.018,.018,1); g.p['Roughness'].default_value=.3; g.p['Emission Color'].default_value=(*col,1); g.L.new(g.mul(lit,2.1),g.p['Emission Strength']); return g.m,c.outputs[0],on.outputs[0]
U_=V((0,.0550,.0535)).normalized(); N_=V((0,-U_.z,U_.y)); C_=V((0,-.0510,.1628))
def slope(x,v,lift=0.): m=Matrix((( 1,0,0),(0,U_.y,N_.y),(0,U_.z,N_.z))).to_4x4(); m.translation=C_+V((x,0,0))+U_*v+N_*lift; return m
SF=math.radians(-24); SQ=Euler((SF,0,0)).to_matrix(); SC=V((0,-.0655,.0455))
HQ=Euler((math.radians(43),0,0)).to_matrix(); HC=V((0,.060,.2055))
_M=None
def build(seed=0,stickers=(0,2),cable=.5,stack=24,hopper=70,green=(.10,1,.38),digit=(.16,1,.62),note=None):
    global _M
    R=random.Random(4100+seed);
    if _M is None or 'shell' not in _M or _M['shell'].name not in bpy.data.materials: _M=mats()
    M=_M; root=_link(bpy.data.objects.new(f'COUNTER{seed}',None),None); B=_link(bpy.data.objects.new('BODY',None),root)
    cheek=[(-.104,.012),(-.121,.020),(-.126,.052),(-.110,.068),(-.084,.094),(-.0865,.122),(-.081,.1385),(-.0245,.1935),(.010,.2045),(.050,.224),(.108,.268),(.1225,.262),(.119,.212),(.1245,.150),(.1245,.020),(.114,.012)]
    for sx in(-1,1):
        o=prism('侧壳',cheek,min(sx*.1115,sx*.140),max(sx*.1115,sx*.140),M['shell'],B,.007,.0045,5)
        cv=[];cf=[]
        for i in range(9):
            y=.034+i*.009; b=len(cv); a=.35
            for x in(sx*.136,sx*.150):
                for dy,dz in((-.0016,-.017),(.0016,-.017),(.0016,.017),(-.0016,.017)): cv.append((x,y+dy+dz*a,.064+dz))
            q=[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]; cf+=[tuple(b+j for j in f) for f in q]
        cut=_obj('CUT',cv,cf,M['pit'],B,False); bpy.context.view_layer.update(); cut.data.materials[0]=M['pit']
        import bmesh; bm=bmesh.new(); bm.from_mesh(cut.data); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(cut.data); bm.free()
        k=o.modifiers.new('孔','BOOLEAN'); k.object=cut; k.solver='EXACT'; k.material_mode='TRANSFER' if hasattr(k,'material_mode') else k.material_mode; o.modifiers.move(len(o.modifiers)-1,1); cut.hide_render=True; cut.hide_viewport=False; cut.display_type='WIRE'
        for y,z in((-.092,.040),(.104,.036),(.100,.222)): cyl('螺丝窝',(sx*.1398,y,z),(sx*.1403,y,z),.0046,M['pit'],B,24,0); cyl('螺丝',(sx*.1402,y,z),(sx*.1409,y,z),.0034,M['steel'],B,24,.0004); a=R.uniform(0,3); [rbox('十字',.0044,.0009,.0002,M['pit'],B,Matrix.Translation((sx*.14095,y,z))@Euler((a+j*pi/2,0,0)).to_matrix().to_4x4()@Euler((0,sx*pi/2,0)).to_matrix().to_4x4(),.0002,0) for j in(0,1)]
    prism('机头',[(-.083,.123),(-.0798,.1355),(-.0235,.1905),(.004,.2005),(.013,.194),(.006,.170),(-.012,.146),(-.034,.1225)],-.1108,.1108,M['shell'],B,.0035,.0012,3)
    prism('后身',[(.032,.150),(.044,.176),(.112,.2405),(.1215,.232),(.1225,.150),(.1225,.022),(.110,.014),(.040,.014),(.032,.030)],-.1108,.1108,M['shell'],B,.004,.0012,3)
    prism('底座',[(-.112,.013),(-.1195,.020),(-.1205,.050),(-.114,.0585),(-.104,.0565),(-.0235,.0205),(-.018,.013)],-.1108,.1108,M['shell'],B,.0035,.0012,3)
    prism('内胆',[(-.018,.016),(-.018,.112),(-.010,.140),(.030,.150),(.030,.016)],-.1104,.1104,M['pit'],B,.002,.0005,2)
    prism('挡票板',[(-.0215,.021),(-.0225,.096),(-.018,.106),(-.0165,.106),(-.0165,.021)],-.092,.092,M['dark'],B,.001,.0006,2)
    for x in(-.072,.0,.072): o=rbox('托板筋',.004,.082,.0022,M['shell'],B,Matrix.Translation(SC+V((x,0,0))-SQ@V((0,0,.0035)))@SQ.to_4x4(),.0012,.0006)

    for i,x in enumerate((-.041,.041)):
        W=_link(bpy.data.objects.new(f'wheel{i}',None),B); W.location=(x,-.004,.086); cyl('轮毂',(-.0065,0,0),(.0065,0,0),.0105,M['dark'],W,64)
        for k in range(10):
            a=2*pi*k/10; vs=[];
            for j in range(9): u=j/8; r=.009+.0235*u; q=a+.95*u*u; th=.0013*(1-.45*u); e=V((-math.sin(q),math.cos(q))); c=V((r*math.cos(q),r*math.sin(q))); vs+=[(-.0055,*(c+e*th)),(.0055,*(c+e*th)),(.0055,*(c-e*th)),(-.0055,*(c-e*th))]
            _obj('胶片',vs,[(4*j+p,4*j+(p+1)%4,4*j+4+(p+1)%4,4*j+4+p) for j in range(8) for p in range(4)]+[(32,33,34,35)],M['rubber'],W)
    cyl('轴',(-.108,-.004,.086),(.108,-.004,.086),.003,M['steel'],B,56)

    for x in(-.060,.0,.060): cyl('搓轮',(x-.011,.0225,.1645),(x+.011,.0225,.1645),.0128,M['rubber'],B,56,.0008,.05)
    cyl('轴',(-.110,.0225,.1645),(.110,.0225,.1645),.0032,M['steel'],B,56)
    for x in(-.0915,.0915): o=rbox('挡块',.010,.050,.018,M['dark'],B,Matrix.Translation(V((x,0,0))+HC+HQ@V((0,-.004,.0005)))@HQ.to_4x4(),.003,.0015)
    cyl('旋钮',(.0,.1215,.205),(.0,.1335,.205),.0095,M['dark'],B,48,.0012,.08)

    film=rbox('面膜',.214,.064,.0005,M['film'],B,slope(0,.0005,.0002),.004,.0002)
    rbox('显示窗',.122,.032,.0014,M['window'],B,slope(-.036,.0005,.0005),.003,.0005)
    dm,cnt,on=digitmat(digit,f'数字{seed}'); digits('张数',4,.0165,dm,B,slope(-.052,.0005,.00205)); dm2,c2,on2=digitmat(digit,f'预置{seed}'); c2.default_value=100; digits('预置数',3,.0095,dm2,B,slope(.006,-.0025,.00205))
    for i,(x,y) in enumerate(((1500,120),(1660,120),(1820,120),(1500,290),(1660,290),(1820,290))): rbox('键',.0118,.0072,.0024,M['key'],B,slope(x/1e4-.107,.032-(y+22)/1e4,.0006)@Euler((R.uniform(-.02,.02),R.uniform(-.02,.02),R.uniform(-.015,.015))).to_matrix().to_4x4(),.0022,.0007)
    rbox('启动键',.030,.0100,.0030,M['keyg'],B,slope(.071,-.0165,.0006)@Euler((.02,.015,0)).to_matrix().to_4x4(),.0035,.0009)

    g=G(f'灯{seed}'); g.p['Base Color'].default_value=(.08,.10,.09,1); g.p['Roughness'].default_value=.22; g.p['Emission Color'].default_value=(*green,1); g.p['Emission Strength'].default_value=12; P=slope(.094,.0125,.0006); vs=[];fs=[]
    for a in range(7):
        for b in range(24): t=a/6*pi/2; r=.0027*math.cos(t)+1e-5; vs.append((r*math.cos(2*pi*b/24),r*math.sin(2*pi*b/24),.0026*math.sin(t)))
    fs=[(a*24+b,a*24+(b+1)%24,(a+1)*24+(b+1)%24,(a+1)*24+b) for a in range(6) for b in range(24)]; led=_obj('led',vs,fs,g.m,B); led.matrix_local=P; cyl('灯圈',P@V((0,0,-.0002)),P@V((0,0,.0007)),.0036,M['steel'],B,32,.0003)
    ld=bpy.data.lights.new('屏光','POINT'); ld.energy=.10; ld.color=green; ld.shadow_soft_size=.02; ld.use_shadow=True; lo=_link(bpy.data.objects.new('glow',ld),B); lo.location=slope(-.01,-.005,.045).translation; lo.visible_camera=False; lo.visible_glossy=False

    st=sheets('stack',max(6,stack),.00020,[M['note']],B,R,.0014); st.location=SC; st.rotation_euler=(SF,0,0); hp=sheets('hop',max(4,hopper),.00022,[M['note']],B,R,.0011); hp.matrix_local=Matrix.Translation(HC+HQ@V((0,.002,.0012)))@HQ.to_4x4(); hp.hide_render=not hopper; st.hide_render=not stack
    FL=[]
    for i in range(4):
        nx,ny=14,6; vs=[(( a/nx-.5)*.156,(b/ny-.5)*.066,.0045*((b/ny-.5)*2)**2+.0022*math.sin(a/nx*5+i*2)*(b/ny-.3)-.0035*((a/nx-.5)*2)**2) for b in range(ny+1) for a in range(nx+1)]; o=_obj(f'fly{i}' if i<3 else 'jam',vs,[(b*(nx+1)+a,b*(nx+1)+a+1,(b+1)*(nx+1)+a+1,(b+1)*(nx+1)+a) for b in range(ny) for a in range(nx)],M['note'],B,uvs=[(a/nx,b/ny) for b in range(ny+1) for a in range(nx+1)]); o.rotation_mode='XYZ'; FL.append(o); o.hide_render=True
    FL[3].location=(.004,-.0700,.0985); FL[3].rotation_euler=(math.radians(-22),.03,.10)

    AT=((0,.75,.5,1.),(.5,.75,1.,1.),(0,0+.0,.5,.5),(.5,0,1.,.5)); PL={0:(.044,.022,Matrix.Translation((-.070,-.1213,.0345))@Euler((pi/2+.03,0,R.uniform(-.0,.0))).to_matrix().to_4x4()@Euler((0,0,R.uniform(-.07,.07))).to_matrix().to_4x4()),1:(.046,.023,Matrix.Translation((.060,-.0085,.1976))@Euler((.35,0,R.uniform(-.06,.06))).to_matrix().to_4x4()),2:(.050,.050,Matrix.Translation((-.1406,-.020,.110))@Euler((pi/2,0,-pi/2)).to_matrix().to_4x4()@Euler((0,0,R.uniform(-.09,.09))).to_matrix().to_4x4()),3:(.05,.05,Matrix.Translation((.05,.1232,.11))@Euler((pi/2,0,pi)).to_matrix().to_4x4())}
    def decal(n,w,h,M4,m,uv,curl=.0):
        k=10; vs=[];uu=[]
        for b in range(k+1):
            for a in range(k+1): u,v=a/k,b/k; e=max(0,u+v-1.45); vs.append(((u-.5)*w,(v-.5)*h,.00015+curl*e*e*18)); uu.append((uv[0]+(uv[2]-uv[0])*u,uv[1]+(uv[3]-uv[1])*v))
        o=_obj(n,vs,[(b*(k+1)+a,b*(k+1)+a+1,(b+1)*(k+1)+a+1,(b+1)*(k+1)+a) for b in range(k) for a in range(k)],m,B,uvs=uu); o.matrix_local=M4; return o
    for i in stickers: w,h,m4=PL[i]; decal('贴纸',w,h,m4,M['sticker'],AT[i],.0016)
    decal('残胶',.052,.017,Matrix.Translation((.052,-.1213,.036))@Euler((pi/2+.03,0,0)).to_matrix().to_4x4()@Euler((0,0,R.uniform(-.15,.15))).to_matrix().to_4x4(),M['glue'],(0,0,1,1)); decal('残胶',.040,.016,Matrix.Translation((.1406,R.uniform(-.03,.01),R.uniform(.10,.14)))@Euler((pi/2,0,pi/2)).to_matrix().to_4x4()@Euler((0,0,R.uniform(-.8,.8))).to_matrix().to_4x4(),M['glue'],(0,0,1,1))
    for x in(-.105,.105):
        for y in(-.092,.102): cyl('脚',(x,y,0),(x,y,.0135),.0105,M['rubber'],B,32,.0015)
    rbox('电源座',.027,.020,.004,M['dark'],B,Matrix.Translation((-.075,.1222,.045))@Euler((-pi/2,0,0)).to_matrix().to_4x4(),.002,.0006); rbox('开关',.013,.019,.0045,M['dark'],B,Matrix.Translation((-.045,.1222,.045))@Euler((-pi/2+.12,0,0)).to_matrix().to_4x4(),.0015,.0008)
    if cable:
        c=bpy.data.curves.new('电源线','CURVE'); c.dimensions='3D'; c.bevel_depth=.0033; c.bevel_resolution=8; sp=c.splines.new('NURBS'); pts=[(-.075,.125,.045),(-.075,.152,.045),(-.078,.172,.030),(-.070,.190,.0045),(-.030,.215,.0036)]+[(-.03+R.uniform(-.05,.05)+.10*math.sin(i*1.3),.215+cable*(i+1)/6*.55,.0036) for i in range(6)]; sp.points.add(len(pts)-1); [setattr(p,'co',(*q,1)) for p,q in zip(sp.points,pts)]; sp.use_endpoint_u=True; sp.order_u=4; c.materials.append(M['cord']); _link(bpy.data.objects.new('电源线',c),root); cyl('插头',(-.075,.126,.045),(-.075,.150,.045),.0085,M['dark'],root,24,.002)
    ST[root.name]=dict(R=R,body=B,wheels=[c for c in B.children if c.name.startswith('wheel')],fly=FL[:3],jam=FL[3],stack=st,hop=hp,ledmat=g,ledc=g.p['Emission Color'],lede=g.p['Emission Strength'],glow=ld,count=cnt,on=[on,on2],green=green,n0=max(6,stack))
    return root
def _k(s,ks,lin=False):
    for f,v in ks: s.default_value=v; s.keyframe_insert('default_value',frame=f)
def _fcs(idb):
    a=idb.animation_data;
    if not a or not a.action: return []
    return [f for l in a.action.layers for st in l.strips for b in st.channelbags if b.slot==a.action_slot for f in b.fcurves]
def _interp(idb,kind,path=None):
    for f in _fcs(idb):
        if path is None or path in f.data_path:
            for k in f.keyframe_points: k.interpolation=kind
def run(root,end,stop=None,start=1,count0=None):
    s=ST[root.name]; R=s['R']; B=s['body']; last=min(stop or 10**9,end); count0=R.randint(140,820) if count0 is None else count0; n0=s['n0']; full=n0+int((last-start)*RATE)+2

    f=start; ks=[]
    while f<=last: ks.append((f,count0+int((f-start)*RATE))); f+=2
    _k(s['count'],ks); _interp(s['ledmat'].m.node_tree,'LINEAR'); nt=s['count'].node.id_data; _interp(nt,'CONSTANT')

    st=s['stack']; hp=s['hop']; r1=1+min(4.2,(last-start)*RATE/n0*.55)
    for f,v in((start,1),(last,r1)): st.scale=(1,1,v); st.keyframe_insert('scale',frame=f)
    for f,v in((start,1),(last,max(.25,1-(last-start)*RATE/900))): hp.scale=(1,1,v); hp.keyframe_insert('scale',frame=f)
    _interp(st,'LINEAR'); _interp(hp,'LINEAR'); top=lambda f:SC+SQ@V((0,0,n0*.00020*(1+(r1-1)*max(0,min(1,(f-start)/max(1,last-start))))+.0016))

    P0=V((0,-.0215,.1165)); P1=V((0,-.043,.0985)); T=(-1.32,-.80)
    def pose(o,u,f,j):
        e=top(f)+V((j[0],j[1],0)); u=max(0,min(1,u)); q=(1-u)**2*P0+2*u*(1-u)*P1+u*u*e; o.location=q; o.rotation_euler=((1-u)**2*T[0]+2*u*(1-u)*T[1]+u*u*SF,j[2]*u,j[3]*u+j[4]*(1-u))
    def ky(o,f): o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_euler',frame=f)
    for i,o in enumerate(s['fly']):
        o.hide_render=False; f=start-6+i*2+.5
        while f<last:
            j=(R.gauss(0,.0016),R.gauss(0,.0012),R.gauss(0,.02),R.gauss(0,.025),R.gauss(0,.05))
            for d in(0,1,2,3): pose(o,d/3,f+d,j); ky(o,f+d)
            ky(o,f+5.9); f+=6
        _interp(o,'LINEAR')
    for w in s['wheels']:
        w.rotation_euler.x=0; w.keyframe_insert('rotation_euler',index=0,frame=start); v=.314; a=v*(last-start); w.rotation_euler.x=a; w.keyframe_insert('rotation_euler',index=0,frame=last)
        if stop:
            for d in range(1,17): a+=v*(1-d/17)**1.4; w.rotation_euler.x=a; w.keyframe_insert('rotation_euler',index=0,frame=stop+d)
        _interp(w,'LINEAR')
    for f in range(start,last+1,1): B.location=(R.uniform(-1,1)*.00012,R.uniform(-1,1)*.00012,abs(R.uniform(-1,1))*.00010); B.keyframe_insert('location',frame=f)
    if stop:
        for d in range(1,15): B.location=(0,-.0011*math.exp(-d/3.5)*math.cos(d*1.5),0); B.rotation_euler.x=.006*math.exp(-d/3.5)*math.sin(d*1.5); B.keyframe_insert('location',frame=stop+d); B.keyframe_insert('rotation_euler',frame=stop+d)
        B.rotation_euler.x=0; B.keyframe_insert('rotation_euler',frame=stop)
        g=(*s['green'],1); r=(1,.045,.015,1); _k(s['ledc'],[(start,g),(stop,g),(stop+1,r)]); _k(s['lede'],[(start,12),(stop,12),(stop+1,17),(stop+14,17),(stop+16,0)]); _interp(s['ledmat'].m.node_tree,'LINEAR')
        for o in s['on']: _k(o,[(start,1),(stop+7,1),(stop+8,.12),(stop+9,.8),(stop+10,0)]); _interp(o.node.id_data,'CONSTANT')
        l=s['glow']
        for f,c,e in((start,s['green'],.10),(stop,s['green'],.10),(stop+1,(1,.06,.02),.06),(stop+14,(1,.06,.02),.06),(stop+16,(1,.06,.02),0)): l.color=c; l.energy=e; l.keyframe_insert('color',frame=f); l.keyframe_insert('energy',frame=f)
    return root
def off(root):
    s=ST[root.name]; s['lede'].default_value=0; s['glow'].energy=0
    for o in s['on']: o.default_value=0
    return root
def jam(root,on=True): j=ST[root.name]['jam']; j.hide_render=not on; return j
