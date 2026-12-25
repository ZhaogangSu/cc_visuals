"""render script"""
import bpy,os,sys,math,random
import numpy as np
from mathutils import Vector as V,Matrix
H=os.path.dirname(os.path.abspath(__file__)); TEX=os.path.join(H,'tex'); O=bpy.data.objects; pi=math.pi
ALL=('walls','ceiling','floor','scraps','block','curtain','papers')
def _link(o,p=None): bpy.context.scene.collection.objects.link(o); o.parent=p; return o
class G:
    def __init__(s,m):
        m.use_nodes=True; s.m=m; s.N=m.node_tree.nodes; s.L=m.node_tree.links; s.p=next(n for n in s.N if n.type=='BSDF_PRINCIPLED').inputs; g=s.n('NewGeometry'); s.P=g.outputs['Position']; x=s.n('SeparateXYZ'); s.L.new(s.P,x.inputs[0]); s.X,s.Y,s.Z=x.outputs; s.geo=g
    def n(s,t,**k):
        q=s.N.new('ShaderNode'+t); [setattr(q,a,b) for a,b in k.items()]; return q
    def put(s,i,v):
        if hasattr(v,'links'): s.L.new(v,i)
        elif isinstance(v,tuple) and len(v)==3 and i.type=='RGBA': i.default_value=(*v,1)
        else: i.default_value=v
    def ma(s,op,a,b=0.,c=0.,cl=False):
        q=s.n('Math',operation=op,use_clamp=cl); [s.put(q.inputs[i],v) for i,v in enumerate((a,b,c))]; return q.outputs[0]
    def ramp(s,x,a,b,c=0.,d=1.): q=s.n('MapRange',interpolation_type='SMOOTHSTEP'); [s.put(q.inputs[i],v) for i,v in enumerate((x,a,b,c,d))]; return q.outputs[0]
    def mix(s,f,a,b,op='MIX'): q=s.n('Mix',data_type='RGBA',blend_type=op); s.put(q.inputs[0],f); s.put(q.inputs[6],a); s.put(q.inputs[7],b); return q.outputs[2]
    def mixv(s,f,a,b): q=s.n('Mix',data_type='VECTOR'); s.put(q.inputs[0],f); s.put(q.inputs[4],a); s.put(q.inputs[5],b); return q.outputs[1]
    def nz(s,sc,det=5,ro=.6,st=(1,1,1),dist=0.,v=None):
        m=s.n('Mapping'); m.inputs['Scale'].default_value=st; s.L.new(v or s.P,m.inputs[0]); q=s.n('TexNoise'); s.L.new(m.outputs[0],q.inputs['Vector'])
        for k,x in(('Scale',sc),('Detail',det),('Roughness',ro),('Distortion',dist)): q.inputs[k].default_value=x
        return q.outputs[0]
    def img(s,f,sc,data=False,v=None):
        m=s.n('Mapping'); m.inputs['Scale'].default_value=(sc,)*3; s.L.new(v or s.P,m.inputs[0]); q=s.n('TexImage',projection='BOX',projection_blend=.1); q.image=bpy.data.images.load(os.path.join(TEX,f),check_existing=True); s.L.new(m.outputs[0],q.inputs[0])
        if data: q.image.colorspace_settings.name='Non-Color'
        return q.outputs[0]
    def was(s,k): i=s.p[k]; return i.links[0].from_socket if i.is_linked else (tuple(i.default_value[:3]) if i.type=='RGBA' else i.default_value)
    def bump(s,h,d,st=1.,nr=None):
        q=s.n('Bump'); s.put(q.inputs['Height'],h); q.inputs['Distance'].default_value=d; q.inputs['Strength'].default_value=st
        if nr is not None and hasattr(nr,'links'): s.L.new(nr,q.inputs['Normal'])
        return q.outputs[0]
def walls(rust=((-4,3.2),(-4,7.2),(4,1.35),(4,4.4),(-1.05,12.5),(2.6,12.5))):
    m=bpy.data.materials['刷白的砖墙']
    if m.get('潮'): return m
    m['潮']=1; g=G(m); c,r,nr=g.was('Base Color'),g.was('Roughness'),g.was('Normal'); a=g.nz(1.1,6,.62,dist=.5); b=g.nz(5.5,7,.68,dist=.8); f=g.nz(38,4,.6)
    h=g.ma('ADD',g.ma('ADD',.42,g.ma('MULTIPLY',g.ma('SUBTRACT',a,.5),1.9)),g.ma('MULTIPLY',g.ma('SUBTRACT',b,.5),.45))
    d=g.ma('SUBTRACT',h,g.Z); damp=g.ramp(d,-.06,.30); tide=g.ma('MULTIPLY',g.ramp(g.ma('ABSOLUTE',d),.045,.008),g.ramp(b,.42,.6)); mold=g.ma('MULTIPLY',g.ramp(g.ma('ADD',f,g.ma('MULTIPLY',damp,.10)),.60,.70),g.ramp(d,-.25,.35))
    pl=g.ramp(g.ma('ADD',g.ma('ADD',b,g.ma('MULTIPLY',g.ma('SUBTRACT',a,.5),.5)),g.ma('MULTIPLY',damp,.07)),.625,.640); rim=g.ma('MULTIPLY',g.ramp(g.ma('ADD',g.ma('ADD',b,g.ma('MULTIPLY',g.ma('SUBTRACT',a,.5),.5)),g.ma('MULTIPLY',damp,.07)),.585,.63),g.ma('SUBTRACT',1,pl))
    base=g.mix(pl,g.mix(g.ma('MULTIPLY',rim,.35),c,(.62,.60,.54)),g.mix(.55,g.img('basement_dress_peeling_painted_wall_diff.jpg',.7),(.17,.145,.115)))
    st=0.
    for i,(x,y) in enumerate(rust):
        q=g.Y if abs(x)==4 else g.X; at=y if abs(x)==4 else x; side=g.ramp(g.ma('ABSOLUTE',g.ma('SUBTRACT',g.X if abs(x)==4 else g.Y,x if abs(x)==4 else y)),.25,.2)
        w=g.ma('ADD',q,g.ma('MULTIPLY',g.ma('SUBTRACT',g.nz(3,3,.5),.5),.16)); s_=g.ma('MULTIPLY',g.ma('MULTIPLY',g.ramp(g.ma('ABSOLUTE',g.ma('SUBTRACT',w,at)),.13,.01),side),g.ramp(g.nz(16,4,.6,(1,1,.05)),.38,.62)); st=g.ma('MAXIMUM',st,g.ma('MULTIPLY',s_,g.ramp(g.Z,.1,2.2,.25,1.)))
    base=g.mix(g.ma('MULTIPLY',st,.72),base,(.16,.075,.028)); base=g.mix(g.ma('MULTIPLY',damp,.86),base,g.mix(1.,base,(.36,.33,.24),'MULTIPLY')); base=g.mix(g.ma('MULTIPLY',tide,.55),base,(.55,.53,.47)); base=g.mix(g.ma('MULTIPLY',mold,.82),base,(.018,.022,.015))
    up=g.ramp(g.Z,1.7,2.4,1.,.55); base=g.mix(1.,base,(.80,.78,.70),'MULTIPLY'); q=g.n('Mix',data_type='RGBA',blend_type='MULTIPLY'); q.inputs[0].default_value=1; g.put(q.inputs[6],base); cb=g.n('CombineColor'); [g.put(cb.inputs[i],up) for i in range(3)]; g.put(q.inputs[7],cb.outputs[0])
    g.put(g.p['Base Color'],q.outputs[2]); g.put(g.p['Roughness'],g.ma('SUBTRACT',r,g.ma('MULTIPLY',damp,g.ma('MULTIPLY',f,.55)),cl=True)); hh=g.ma('ADD',g.ma('SUBTRACT',g.ma('MULTIPLY',rim,1.),g.ma('MULTIPLY',pl,1.)),g.ma('MULTIPLY',f,.12)); g.put(g.p['Normal'],g.bump(hh,.0045,.9,nr)); return m
def ceiling():
    m=bpy.data.materials['天花板']
    if m.get('潮'): return m
    m['潮']=1; g=G(m); c=g.was('Base Color'); a=g.nz(.75,5,.55,dist=.7); b=g.nz(7,6,.65); q=g.ma('ADD',a,g.ma('MULTIPLY',g.ma('SUBTRACT',b,.5),.07)); base=g.mix(g.ma('MULTIPLY',g.ramp(q,.52,.60),.5),c,(.16,.115,.06))
    for k in(.545,.575,.62): base=g.mix(g.ma('MULTIPLY',g.ramp(g.ma('ABSOLUTE',g.ma('SUBTRACT',q,k)),.006,.001),.6),base,(.10,.06,.028))
    g.put(g.p['Base Color'],g.mix(1.,base,(.62,.60,.54),'MULTIPLY')); return m
PUD=((1.42,1.42,.34,.55),(2.75,2.3,.42,.30),(.95,3.45,.40,.55),(.9,6.3,.45,.7),(-.55,8.3,.5,.35),(1.1,9.2,.30,.42))
def floor(puddles=PUD,drag=((2.05,.5,1.80,2.0),(2.05,.5,1.2,2.9),(1.9,1.0,1.3,4.8),(.6,3.5,.5,8.2))):
    m=bpy.data.materials['水泥地']
    if m.get('潮'): return m
    m['潮']=1; g=G(m); c,r,nr=g.was('Base Color'),g.was('Roughness'),g.was('Normal'); a=g.nz(1.6,5,.6,dist=.4); b=g.nz(9,5,.6); w=0.
    for x,y,rx,ry in puddles:
        dx=g.ma('DIVIDE',g.ma('SUBTRACT',g.X,x),rx); dy=g.ma('DIVIDE',g.ma('SUBTRACT',g.Y,y),ry); w=g.ma('MAXIMUM',w,g.ma('SUBTRACT',1.,g.ma('SQRT',g.ma('ADD',g.ma('MULTIPLY',dx,dx),g.ma('MULTIPLY',dy,dy)))))
    lv=g.ma('ADD',g.ma('ADD',w,g.ma('MULTIPLY',g.ma('SUBTRACT',a,.5),1.5)),g.ma('MULTIPLY',g.ma('SUBTRACT',b,.5),.28)); lv=g.ma('MULTIPLY',lv,g.ramp(w,0,.12)); pool=g.ramp(lv,.30,.335); wet=g.ramp(lv,.02,.30)
    sc=0.
    for i,(x0,y0,x1,y1) in enumerate(drag):
        L=math.hypot(x1-x0,y1-y0); ux,uy=(x1-x0)/L,(y1-y0)/L; al=g.ma('ADD',g.ma('MULTIPLY',g.ma('SUBTRACT',g.X,x0),ux),g.ma('MULTIPLY',g.ma('SUBTRACT',g.Y,y0),uy)); ac=g.ma('ADD',g.ma('ADD',g.ma('MULTIPLY',g.ma('SUBTRACT',g.X,x0),-uy),g.ma('MULTIPLY',g.ma('SUBTRACT',g.Y,y0),ux)),g.ma('MULTIPLY',g.ma('SINE',g.ma('ADD',g.ma('MULTIPLY',al,1.7),i*2.)),.05)); cv=g.n('CombineXYZ'); g.put(cv.inputs[0],ac); g.put(cv.inputs[1],al); g.put(cv.inputs[2],float(i*3)); fine=g.nz(1,4,.7,(170,1.6,1),v=cv.outputs[0])
        t=g.ramp(g.ma('ABSOLUTE',g.ma('SUBTRACT',g.ma('ABSOLUTE',ac),.17)),.045,.012); sc=g.ma('MAXIMUM',sc,g.ma('MULTIPLY',g.ma('MULTIPLY',g.ma('MULTIPLY',t,g.ramp(fine,.50,.62)),g.ramp(al,-.1,.15)),g.ramp(al,L+.1,L-.1)))
    oil=g.ma('MULTIPLY',g.ramp(g.nz(.55,5,.62,dist=.8),.52,.66),.55); base=g.mix(1.,c,(.60,.565,.50),'MULTIPLY'); base=g.mix(oil,base,(.022,.019,.015)); base=g.mix(g.ma('MULTIPLY',sc,.42),base,(.34,.33,.30)); base=g.mix(g.ma('MULTIPLY',wet,.80),base,g.mix(1.,base,(.30,.28,.24),'MULTIPLY')); g.put(g.p['Base Color'],base)
    ro=g.ma('SUBTRACT',r,g.ma('MULTIPLY',wet,.26),cl=True); q=g.n('Mix'); g.put(q.inputs[0],pool); g.put(q.inputs[2],ro); q.inputs[3].default_value=.035; g.put(g.p['Roughness'],q.outputs[0]); nn=g.bump(g.ma('MULTIPLY',sc,-1.),.0008,.8,nr); g.put(g.p['Normal'],g.mixv(pool,nn,g.geo.outputs['Normal'])); return m
SCR=((1.45,1.95,.35,.45,5),(2.1,2.7,.4,.3,4),(1.0,3.6,.4,.5,4),(.2,8.7,.7,.4,4))
def scraps(where=SCR):
    if H not in sys.path: sys.path.append(H)
    import cash
    out=[]
    for k,(x,y,rx,ry,n) in enumerate(where):
        r=random.Random(k+3)
        for i in range(n):
            o=cash.leaf(seed=i%5,size=r.uniform(.55,1.)); o.location=(x+r.uniform(-1,1)*rx,y+r.uniform(-1,1)*ry,o.location.z); o.rotation_euler.z=r.uniform(0,6.28); o.scale=(1,r.uniform(.7,1),r.uniform(.35,.7)); o.location.z*=.6; out.append(o)
        d=cash.mud(26,area=(rx*2,ry*2),center=(x,y),seed=k,z=.0005); out.append(d)
    return out
def _wood():
    m=bpy.data.materials.new('旧木案LOOK2'); g=G(m); ob=g.n('TexCoord').outputs['Object']; q=g.n('SeparateXYZ'); g.L.new(ob,q.inputs[0]); c=g.img('basement_dress_old_wood_floor_diff.jpg',1.6,v=ob); cut=g.nz(1,3,.6,(9,210,9),dist=.6,v=ob); cut2=g.nz(1,3,.6,(190,14,9),dist=.5,v=ob); k=g.ma('MAXIMUM',g.ramp(cut,.60,.66),g.ramp(cut2,.61,.67)); wet=g.ramp(g.nz(4.5,5,.6,v=ob),.46,.62)
    base=g.mix(1.,c,(.62,.52,.40),'MULTIPLY'); base=g.mix(g.ma('MULTIPLY',k,.65),base,(.05,.032,.018)); base=g.mix(g.ma('MULTIPLY',wet,.65),base,(.055,.036,.020)); g.put(g.p['Base Color'],base); g.put(g.p['Roughness'],g.ma('SUBTRACT',.78,g.ma('MULTIPLY',wet,.35))); g.put(g.p['Normal'],g.bump(g.ma('SUBTRACT',g.ma('MULTIPLY',g.img('basement_dress_old_wood_floor_disp.jpg',1.6,True,ob),.6),k),.0016,.9)); return m
def block(loc=(.05,5.95),rz=.2,size=(.95,.52,.80)):
    """render script"""
    r=np.random.RandomState(4); m=_wood(); root=_link(bpy.data.objects.new('旧木案',None)); X,Y,Z=size; nx,ny=60,36; th=.085; vs=[]; fs=[]
    I=lambda i,j,k:k*(nx+1)*(ny+1)+j*(nx+1)+i
    for k in(0,1):
        for j in range(ny+1):
            for i in range(nx+1):
                x=(i/nx-.5)*X; y=(j/ny-.5)*Y; e=min(X/2-abs(x),Y/2-abs(y)); z=Z-(0 if k else th); s=1 if k else -1
                if k: z-=.013*math.exp(-((x-.08)/.23)**2-((y+.02)/.14)**2)+.0022*math.sin(x*23+y*7)*math.sin(y*31)
                z-=s*max(0,.010-e)**2*70; w=1+.004*math.sin(x*19+y*13); vs.append((x*w,y*w,z))
    for j in range(ny):
        for i in range(nx): fs+=[(I(i,j,1),I(i+1,j,1),I(i+1,j+1,1),I(i,j+1,1)),(I(i,j+1,0),I(i+1,j+1,0),I(i+1,j,0),I(i,j,0))]
    for i in range(nx): fs+=[(I(i,0,0),I(i+1,0,0),I(i+1,0,1),I(i,0,1)),(I(i+1,ny,0),I(i,ny,0),I(i,ny,1),I(i+1,ny,1))]
    for j in range(ny): fs+=[(I(0,j+1,0),I(0,j,0),I(0,j,1),I(0,j+1,1)),(I(nx,j,0),I(nx,j+1,0),I(nx,j+1,1),I(nx,j,1))]
    me=bpy.data.meshes.new('旧木案面'); me.from_pydata(vs,[],fs); me.materials.append(m); me.polygons.foreach_set('use_smooth',[True]*len(fs)); _link(bpy.data.objects.new('旧木案面',me),root)
    def beam(sz,at,tilt=0):
        a,b,c=[q/2 for q in sz]; me=bpy.data.meshes.new('旧木案腿'); me.from_pydata([(i*a,j*b,k*c) for i in(-1,1) for j in(-1,1) for k in(-1,1)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); me.materials.append(m); o=_link(bpy.data.objects.new('旧木案腿',me),root); o.location=at; o.rotation_euler=(tilt,tilt*.6,0); b_=o.modifiers.new('B','BEVEL'); b_.width=.006; b_.segments=3
    for x in(-1,1):
        for y in(-1,1): beam((.070,.070,Z-th),(x*(X/2-.07),y*(Y/2-.065),(Z-th)/2),.004*x)
        beam((.035,Y-.16,.055),(x*(X/2-.07),0,.20))
    beam((X-.2,.035,.055),(0,-Y/2+.065,.22)); root.location=(*loc,0); root.rotation_euler.z=rz; return root
def curtain(loc=(-.75,6.2),w=1.3,rz=0.,top=2.28,bottom=.14,seed=2):
    """render script"""
    r=random.Random(seed); m=bpy.data.materials.new('塑料门帘glass'); g=G(m); ob=g.n('TexCoord').outputs['Object']; q=g.n('SeparateXYZ'); g.L.new(ob,q.inputs[0]); oi=g.n('ObjectInfo').outputs['Random']; s1=g.nz(1,4,.65,(75,20,2.2),dist=.4,v=ob); s2=g.nz(6,5,.6,v=ob); dirt=g.ma('MULTIPLY',g.ramp(q.outputs[2],-1.0,-2.1),g.ramp(s2,.30,.62,.35,1.)); sm=g.ma('MAXIMUM',g.ramp(s1,.52,.70),dirt)
    g.put(g.p['Base Color'],g.mix(dirt,g.mix(oi,(.86,.84,.70),(.80,.84,.76)),(.13,.10,.065))); g.put(g.p['Roughness'],g.ramp(sm,0,1,.16,.72)); g.put(g.p['Transmission Weight'],g.ma('SUBTRACT',.93,g.ma('MULTIPLY',dirt,.7))); g.p['IOR'].default_value=1.25; g.put(g.p['Normal'],g.bump(g.ma('ADD',g.nz(3,3,.5,v=ob),g.ma('MULTIPLY',s1,.25)),.006,.6))
    root=_link(bpy.data.objects.new('塑料门帘',None)); root.location=(*loc,top); root.rotation_euler.z=rz; out=[]; n=int(w/.165); Lh=top-bottom; nx,nz_=8,70
    for i in range(n+1):
        vs=[]; ph=r.uniform(0,6); bow=r.uniform(.006,.016)*(1 if r.random()<.75 else -1); ln=Lh*r.uniform(.965,1.0)
        for j in range(nz_+1):
            t=j/nz_
            for a in range(nx+1): u=a/nx*2-1; vs.append((u*.10*(1-.02*t),bow*(1-u*u)+t*t*.02*math.sin(ph)+.010*t*math.sin(t*5+ph)+.012*t*u*math.sin(ph*2+t*2),-t*ln+.004*math.sin(u*4+ph)*(j==nz_)))
        k=nx+1; me=bpy.data.meshes.new('门帘条'); me.from_pydata(vs,[],[(j*k+a,j*k+a+1,(j+1)*k+a+1,(j+1)*k+a) for j in range(nz_) for a in range(nx)]); me.materials.append(m); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); o=_link(bpy.data.objects.new('门帘条',me),root); o.location=((i-n/2)*.165,.006*(i%2),0); o.rotation_euler=(r.uniform(-.01,.01),0,r.uniform(-.05,.05)); s=o.modifiers.new('S','SOLIDIFY'); s.thickness=.002; out.append(o)
    me=bpy.data.meshes.new('门帘轨'); a,b,c=w/2+.05,.018,.03; me.from_pydata([(i*a,j*b,k*c) for i in(-1,1) for j in(-1,1) for k in(-1,1)],[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); me.materials.append(bpy.data.materials['镀锌']); _link(bpy.data.objects.new('门帘轨',me),root); return out
PAP=(('price',(3.985,2.25,1.50),'-x'),('cal',(3.985,2.75,1.58),'-x'),('price',(-.55,12.485,1.45),'-y'))
def papers(where=PAP):
    out=[]
    for n,(kind,at,face) in enumerate(where):
        m=bpy.data.materials.get('墙纸LOOK2_'+kind)
        if not m:
            m=bpy.data.materials.new('墙纸LOOK2_'+kind); g=G(m); t=g.n('TexImage'); t.image=bpy.data.images.load(f'{TEX}/basement_dress_{kind}.jpg',check_existing=True); uv=g.n('TexCoord').outputs['UV']; g.L.new(uv,t.inputs[0]); g.L.new(t.outputs[0],g.p['Base Color']); g.p['Roughness'].default_value=.82; g.put(g.p['Normal'],g.bump(g.nz(14,4,.6,v=g.n('TexCoord').outputs['Object']),.0016,.6))
        w,h=(.21,.29) if kind=='price' else (.17,.238); r=random.Random(n); N=24; vs=[]; uv=[]
        for j in range(N+1):
            for i in range(N+1):
                u,v=i/N,j/N; c1=max(0,(1-v)-.62)*max(0,u-.35); z=.0015+.0022*math.sin(u*5+n)*math.sin(v*4)+.26*c1**1.5*(1 if n%2==0 else .6)+.05*max(0,(1-v)-.7)**2; vs.append(((u-.5)*w,(v-.5)*h,z)); uv.append((u,v))
        k=N+1; me=bpy.data.meshes.new('墙上的纸'); me.from_pydata(vs,[],[(j*k+i,j*k+i+1,(j+1)*k+i+1,(j+1)*k+i) for j in range(N) for i in range(N)]); me.materials.append(m); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); l=me.uv_layers.new()
        for q in me.loops: l.data[q.index].uv=uv[q.vertex_index]
        o=_link(bpy.data.objects.new('墙上的纸_'+kind,me)); nrm={'-x':V((-1,0,0)),'+x':V((1,0,0)),'-y':V((0,-1,0)),'+y':V((0,1,0))}[face]; up=V((0,0,1)); xa=up.cross(nrm); o.matrix_world=Matrix.Translation(at)@Matrix((xa,up,nrm)).transposed().to_4x4()@Matrix.Rotation(r.uniform(-.05,.05),4,'Z'); out.append(o)
    return out
def dress(parts=ALL,puddles=PUD,curtain=None,block=None,papers=PAP,scraps=SCR):
    g=globals(); r={}
    if 'walls' in parts: r['walls']=g['walls']()
    if 'ceiling' in parts: r['ceiling']=g['ceiling']()
    if 'floor' in parts: r['floor']=g['floor'](puddles)
    if 'scraps' in parts: r['scraps']=g['scraps'](scraps)
    if 'block' in parts: r['block']=g['block'](*(( (block[0],block[1]),block[2]) if block else ()))
    if 'curtain' in parts: r['curtain']=g['curtain'](**(curtain or {}))
    if 'papers' in parts: r['papers']=g['papers'](papers)
    return r
build=dress
