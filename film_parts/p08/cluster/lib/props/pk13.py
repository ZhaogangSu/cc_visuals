"""render script"""
import bpy,bmesh,os,math,random
from mathutils import Vector,Matrix
from mathutils.geometry import delaunay_2d_cdt
D=bpy.data; TX=os.path.join(os.path.dirname(os.path.abspath(__file__)),'tex')+'/'; mm=.001; TAU=math.tau
def coll(): return bpy.context.scene.collection
def empty(n,par=None,loc=(0,0,0),rz=0):
    e=D.objects.new(n,None); e.empty_display_size=.02; coll().objects.link(e); e.parent=par; e.location=loc; e.rotation_euler=(0,0,rz); return e
def rr(w,h,r,cx=0,cy=0,n=6,ys=()):
    """render script"""
    P=[]; r=max(r,.01)
    for sx,sy,a0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        P+=[(cx+sx*(w/2-r)+r*math.cos(math.radians(a0+90*i/n)),cy+sy*(h/2-r)+r*math.sin(math.radians(a0+90*i/n))) for i in range(n+1)]
        if ys and sy==1 and sx==-1: P+=[(cx-w/2,y) for y in sorted(ys,reverse=True) if abs(y-cy)<h/2-r-.05]
    if ys: P+=[(cx+w/2,y) for y in sorted(ys) if abs(y-cy)<h/2-r-.05]
    return P
def circ(r,n=48,cx=0,cy=0,a0=0): return [(cx+r*math.cos(a0+TAU*i/n),cy+r*math.sin(a0+TAU*i/n)) for i in range(n)]
def inside(p,P):
    x,y=p; c=False; j=len(P)-1
    for i in range(len(P)):
        if (P[i][1]>y)!=(P[j][1]>y) and x<(P[j][0]-P[i][0])*(y-P[i][1])/(P[j][1]-P[i][1])+P[i][0]: c=not c
        j=i
    return c
class B:
    """render script"""
    def __init__(s): s.V=[];s.F=[];s.M=[];s.S=[]
    def add(s,V,F,m=0,sm=True): b=len(s.V); s.V+=[tuple(v) for v in V]; s.F+=[tuple(i+b for i in f) for f in F]; s.M+=[m]*len(F); s.S+=[sm]*len(F); return s
    def loft(s,R,m=0,caps=(0,0),flip=False,sm=True):
        q=len(R[0]); V=[v for r in R for v in r]; F=[(j*q+a,j*q+(a+1)%q,(j+1)*q+(a+1)%q,(j+1)*q+a) for j in range(len(R)-1) for a in range(q)]
        if caps[0]: F.append(tuple(range(q))[::-1])
        if caps[1]: F.append(tuple(range((len(R)-1)*q,len(R)*q)))
        return s.add(V,[f[::-1] for f in F] if flip else F,m,sm)
    def plate(s,out,holes=(),z=lambda x,y:0,m=0,cuts=(),flip=False):
        """render script"""
        P=[];E=[]
        for L in(out,*holes): b=len(P); P+=[Vector(p[:2]) for p in L]; E+=[(b+i,b+(i+1)%len(L)) for i in range(len(L))]
        for y in cuts: b=len(P); xs=[p[0] for p in out]; P+=[Vector((min(xs)-1,y)),Vector((max(xs)+1,y))]; E.append((b,b+1))
        v,e,f,*_=delaunay_2d_cdt(P,E,[],0,1e-5); F=[]
        for t in f:
            c=sum((v[i] for i in t),Vector((0,0)))/len(t)
            if inside(c,out) and not any(inside(c,h) for h in holes): F.append(tuple(t)[::-1] if flip else tuple(t))
        return s.add([(p.x,p.y,z(p.x,p.y)) for p in v],F,m)
    def box(s,a,b,m=0,bev=.4,M=None):
        bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1)
        for v in bm.verts: v.co=Vector([(a[i]+b[i])/2+v.co[i]*(b[i]-a[i]) for i in range(3)])
        if bev: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=min(bev,min(abs(b[i]-a[i]) for i in range(3))*.4),segments=2,affect='EDGES',profile=.6)
        bm.verts.index_update(); V=[(M@v.co if M else v.co) for v in bm.verts]; F=[tuple(v.index for v in f.verts) for f in bm.faces]; bm.free(); return s.add(V,F,m)
    def lathe(s,P,n=48,c=(0,0,0),m=0,M=None,caps=(1,1),flip=False):
        """render script"""
        R=[[Vector((r*math.cos(TAU*i/n)+c[0],r*math.sin(TAU*i/n)+c[1],z+c[2])) for i in range(n)] for r,z in P]
        if M: R=[[M@v for v in r] for r in R]
        return s.loft(R,m,caps,flip)
    def pipe(s,P,r=1,n=8,m=0,cyc=False):
        P=[Vector(p) for p in P]; R=[]; k=len(P); up=None
        for i,p in enumerate(P):
            t=((P[(i+1)%k] if cyc or i<k-1 else p)-(P[i-1] if cyc or i else p)).normalized()
            u=(up-t*up.dot(t)).normalized() if up is not None and (up-t*up.dot(t)).length>1e-4 else t.orthogonal().normalized(); up=u; v=t.cross(u); R.append([p+r*(u*math.cos(TAU*a/n)+v*math.sin(TAU*a/n)) for a in range(n)])
        if cyc: R.append(R[0]); return s.loft(R,m)
        return s.loft(R,m,(1,1))
    def obj(s,name,mats,par=None,org=(0,0,0),uv=None,ang=.6,weld=.004,loc=None,wn=True):
        """render script"""
        me=D.meshes.new(name); me.from_pydata([((x-org[0])*mm,(y-org[1])*mm,(z-org[2])*mm) for x,y,z in s.V],[],s.F)
        for m in(mats if isinstance(mats,(list,tuple)) else [mats]): me.materials.append(m)
        me.polygons.foreach_set('material_index',s.M); me.polygons.foreach_set('use_smooth',s.S)
        bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=weld*mm); bmesh.ops.dissolve_degenerate(bm,edges=bm.edges,dist=weld*mm*.5); bm.to_mesh(me); bm.free()
        o=D.objects.new(name,me); coll().objects.link(o); o.parent=par; o.location=[c*mm for c in(loc or org)]; me.set_sharp_from_angle(angle=ang)
        if uv:
            l=me.uv_layers.new(name='UV'); f=uv if callable(uv) else (lambda x,y,z:((x-uv[2])/uv[0]+.5,(y-uv[3])/uv[1]+.5))
            for q in me.loops: c=me.vertices[q.vertex_index].co; l.data[q.index].uv=f(c.x/mm+org[0],c.y/mm+org[1],c.z/mm+org[2])
        if wn: w=o.modifiers.new('n','WEIGHTED_NORMAL'); w.keep_sharp=True
        return o

def img(p,data=False):
    i=D.images.load(p if os.path.isabs(p) else TX+p,check_existing=True); i.colorspace_settings.name='Non-Color' if data else 'sRGB'; return i
class N:
    """render script"""
    def __init__(s,name):
        s.m=D.materials.new('LOOK'+name); s.m.use_nodes=True; s.t=s.m.node_tree; s.b=s.t.nodes['Principled BSDF']; s.out=s.t.nodes['Material Output']; s.tc=s.n('TexCoord'); s.g=s.n('NewGeometry')
    def n(s,k,**p):
        q=s.t.nodes.new('ShaderNode'+k)
        for a,v in p.items(): setattr(q,a,v)
        return q
    def l(s,a,b):
        if hasattr(a,'links'): s.t.links.new(a,b)
        elif isinstance(a,(tuple,list)) and b.type=='RGBA': b.default_value=(*a[:3],1)
        else: b.default_value=a
    def M(s,op,a,b=0,c=0,clamp=False):
        q=s.n('Math',operation=op,use_clamp=clamp)
        for i,v in enumerate((a,b,c)): s.l(v,q.inputs[i])
        return q.outputs[0]
    def R(s,x,a,b,c=0,d=1):
        q=s.n('MapRange',interpolation_type='SMOOTHSTEP'); s.l(x,q.inputs[0])
        for i,v in enumerate((a,b,c,d)): s.l(v,q.inputs[i+1])
        return q.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        q=s.n('Mix',data_type='RGBA',blend_type=mode); s.l(f,q.inputs[0]); s.l(a,q.inputs[6]); s.l(b,q.inputs[7]); return q.outputs[2]
    def map(s,scale=1,rot=(0,0,0),src='Object',loc=(0,0,0)):
        q=s.n('Mapping'); s.t.links.new(s.tc.outputs[src],q.inputs[0]); q.inputs['Scale'].default_value=(scale,)*3 if not isinstance(scale,tuple) else scale; q.inputs['Rotation'].default_value=rot; q.inputs['Location'].default_value=loc; return q.outputs[0]
    def noise(s,sc,det=4,rough=.6,dist=0,v=None):
        q=s.n('TexNoise'); s.l(v or s.tc.outputs['Object'],q.inputs['Vector'])
        for k,x in(('Scale',sc),('Detail',det),('Roughness',rough),('Distortion',dist)): q.inputs[k].default_value=x
        return q.outputs[0]
    def tex(s,p,data=False,uv=True,size=None,rot=0,ext='EXTEND'):
        q=s.n('TexImage',image=img(p,data));
        if uv: s.t.links.new(s.tc.outputs['UV'],q.inputs[0]); q.extension=ext
        else: q.projection='BOX'; q.projection_blend=.15; s.t.links.new(s.map(1/size,(0,0,rot)),q.inputs[0])
        return q.outputs[0]
    def sep(s,x): q=s.n('SeparateColor'); s.t.links.new(x,q.inputs[0]); return q.outputs
    def nz(s,world=False): q=s.n('SeparateXYZ'); s.t.links.new(s.g.outputs['Normal'] if world else s.tc.outputs['Normal'],q.inputs[0]); return q.outputs[2]
    def P(s,**k):
        for a,v in k.items(): s.l(v,s.b.inputs[a.replace('_',' ')])
        return s
def worn(name,col=(.4,.4,.38),rough=.5,tex=None,rtex=None,facing=True,grain=(2600,.12),edge=(.35,(.62,.60,.55)),dirt=.75,dirtc=(.030,.022,.014),finger=-.16,dust=.35,scratch=.10,gsize=.13,metal=0,var=.16,sss=0,edger=.5,ao=5,seed=0,**kw):
    """render script"""
    s=N(name); c=col
    if tex:
        t=s.tex(tex); c=s.mix(s.R(s.nz(),.35,.62),col,t) if facing else t
    big=s.noise(14+seed,5,.62,.7); fine=s.noise(90,4,.65,.3); G=s.sep(s.tex('pk_grime.jpg',True,False,gsize,.4+seed))
    q=s.n('HueSaturation'); s.l(c,q.inputs['Color']); s.l(s.R(big,.25,.75,1-var,1+var*.6),q.inputs['Value']); c=q.outputs[0]
    bv=s.n('Bevel',samples=6); bv.inputs['Radius'].default_value=edger*mm; dp=s.n('VectorMath',operation='DOT_PRODUCT'); s.l(bv.outputs[0],dp.inputs[0]); s.l(s.g.outputs['Normal'],dp.inputs[1]); ed=s.R(dp.outputs['Value'],.995,.86)
    cx=s.M('MULTIPLY',ed,s.R(s.g.outputs['Pointiness'],.49,.52)) if False else ed; ed=s.M('MULTIPLY',cx,s.R(fine,.40,.62,.1,1)); c=s.mix(s.M('MULTIPLY',ed,edge[0]),c,edge[1])
    a=s.n('AmbientOcclusion',samples=6); a.inputs['Distance'].default_value=ao*mm; cr=s.M('MULTIPLY',s.R(a.outputs['AO'],.88,.35),s.R(fine,.25,.6,.45,1)); c=s.mix(s.M('MULTIPLY',cr,dirt),c,dirtc)
    up=s.R(s.nz(True),.45,.95); du=s.M('MULTIPLY',up,s.M('ADD',s.M('MULTIPLY',s.R(big,.4,.7,.12,.5),s.R(fine,.3,.7,.4,1)),s.M('MULTIPLY',G[2],.8)),clamp=True); du=s.M('MULTIPLY',du,dust); c=s.mix(du,c,(.24,.215,.18))
    r=s.tex(rtex,True) if rtex else rough
    if rtex and facing: r=s.n_mixf(s.R(s.nz(),.35,.62),rough,r) if hasattr(s,'n_mixf') else s.M('ADD',s.M('MULTIPLY',r,s.R(s.nz(),.35,.62)),s.M('MULTIPLY',rough,s.R(s.nz(),.62,.35)))
    r=s.M('ADD',r,s.M('MULTIPLY',s.M('SUBTRACT',big,.5),.28)); r=s.M('ADD',r,s.M('MULTIPLY',G[0],finger)); r=s.M('ADD',r,s.M('MULTIPLY',G[1],.12)); r=s.M('ADD',r,s.M('MULTIPLY',du,.5)); r=s.M('SUBTRACT',r,s.M('MULTIPLY',ed,.12)); r=s.M('MAXIMUM',s.M('MINIMUM',r,.98),.06)
    h=s.n('Bump'); h.inputs['Distance'].default_value=.00025; h.inputs['Strength'].default_value=1; s.l(s.M('SUBTRACT',s.M('MULTIPLY',s.noise(grain[0],2,.5),grain[1]),s.M('MULTIPLY',G[1],scratch)),h.inputs['Height']); s.l(bv.outputs[0],h.inputs['Normal'])
    s.P(Base_Color=c,Roughness=r,Metallic=metal,Normal=h.outputs[0])
    if sss: s.b.inputs['Subsurface Weight'].default_value=sss; s.b.inputs['Subsurface Radius'].default_value=(.0016,.0011,.0007); s.b.inputs['Subsurface Scale'].default_value=1
    for k,v in kw.items(): s.l(v,s.b.inputs[k.replace('_',' ')])
    return s.m
def clear(name,tint=(.95,.94,.88),rough=.06,dust=.10,finger=.22,scratch=.16,gsize=.16,rim=None,ior=1.49,bump=.12,seed=0):
    """render script"""
    s=N(name); t=s.t; t.nodes.remove(s.b); G=s.sep(s.tex('pk_grime.jpg',True,False,gsize,.7+seed)); big=s.noise(9+seed,5,.6,.8)
    tr=s.n('BsdfTransparent'); c=tint
    if rim:
        q=s.n('VectorMath',operation='LENGTH'); fl=s.n('VectorMath',operation='MULTIPLY'); s.l(s.tc.outputs['Object'],fl.inputs[0]); fl.inputs[1].default_value=(1,1,0); s.l(fl.outputs[0],q.inputs[0]); c=s.mix(s.M('MULTIPLY',s.R(q.outputs['Value'],rim[0]*mm,rim[1]*mm),s.R(big,.3,.7,.6,1)),tint,rim[2])
    s.l(c,tr.inputs[0]); gl=s.n('BsdfGlossy'); s.l(s.M('ADD',rough,s.M('ADD',s.M('MULTIPLY',G[0],finger),s.M('MULTIPLY',G[1],.25))),gl.inputs['Roughness'])
    h=s.n('Bump'); h.inputs['Distance'].default_value=.0002; h.inputs['Strength'].default_value=1; s.l(s.M('SUBTRACT',s.M('MULTIPLY',s.noise(60,2,.5),bump),s.M('MULTIPLY',G[1],scratch)),h.inputs['Height']); s.l(h.outputs[0],gl.inputs['Normal'])
    fr=s.n('Fresnel'); fr.inputs[0].default_value=ior; s.l(h.outputs[0],fr.inputs['Normal']); a=s.n('MixShader'); s.l(s.M('MULTIPLY',fr.outputs[0],s.M('SUBTRACT',1,s.g.outputs['Backfacing'])),a.inputs[0]); s.l(tr.outputs[0],a.inputs[1]); s.l(gl.outputs[0],a.inputs[2])
    df=s.n('BsdfDiffuse'); s.l((.42,.38,.31),df.inputs[0]); d=s.M('MULTIPLY',s.M('ADD',s.M('ADD',s.M('MULTIPLY',G[2],1.2),s.M('MULTIPLY',s.R(big,.4,.75),.5)),s.M('MULTIPLY',G[0],.35)),dust,clamp=True); b=s.n('MixShader'); s.l(d,b.inputs[0]); s.l(a.outputs[0],b.inputs[1]); s.l(df.outputs[0],b.inputs[2]); s.l(b.outputs[0],s.out.inputs['Surface']); return s.m
def flat(name,col,rough=.6,metal=0,**kw):
    m=D.materials.get('LOOK'+name)
    if m: return m
    s=N(name); s.l(s.mix(s.noise(60,3),tuple(c*.75 for c in col),tuple(min(1,c*1.2) for c in col)),s.b.inputs['Base Color']); s.l(s.R(s.noise(45,4),.3,.7,max(.05,rough-.12),min(1,rough+.12)),s.b.inputs['Roughness']); s.b.inputs['Metallic'].default_value=metal
    for k,v in kw.items(): s.l(v,s.b.inputs[k.replace('_',' ')])
    return s.m
def once(name,f):
    """render script"""
    return D.materials.get('LOOK'+name) or f()

def keys(o,path,fr,vals,kind=1):
    """render script"""
    vals=[tuple(v) if hasattr(v,'__len__') else (v,) for v in vals]; ad=o.animation_data_create()
    if not ad.action: ad.action=D.actions.new(o.name)
    for i in range(len(vals[0])):
        c=ad.action.fcurve_ensure_for_datablock(o,path,index=i); c.keyframe_points.clear(); c.keyframe_points.add(len(fr)); c.keyframe_points.foreach_set('co',[x for f,v in zip(fr,vals) for x in(f,v[i])]); c.keyframe_points.foreach_set('interpolation',[kind]*len(fr)); c.update()
def onkeys(o,ev):
    """render script"""
    for p in('hide_render','hide_viewport'): keys(o,p,[f for f,_ in ev],[0 if v else 1 for _,v in ev],0)
def report(e):
    """render script"""
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); P=[];nf=0
    for o in e.children_recursive:
        if o.type!='MESH' or o.hide_render: continue
        ev=o.evaluated_get(dg); me=ev.to_mesh(); q=[e.matrix_world.inverted()@o.matrix_world@v.co for v in me.vertices]; P+=q; nf+=len(me.polygons)
        bm=bmesh.new(); bm.from_mesh(o.data); bad=[x for x in bm.edges if len(x.link_faces)>2]; op=sum(len(x.link_faces)==1 for x in bm.edges); z=sum(f.calc_area()<1e-13 for f in bm.faces); bm.free()
        if bad or z or op: print('查',o.name,'面',len(me.polygons),'多面边',len(bad),'敞口边',op,'零面积',z)
    lo=[min(p[i] for p in P)/mm for i in range(3)]; hi=[max(p[i] for p in P)/mm for i in range(3)]
    print('查 总尺寸',[round(b-a,1) for a,b in zip(lo,hi)],'底面离0',round(lo[2],3),'毫米，面数',nf,'物体',len(e.children_recursive))
