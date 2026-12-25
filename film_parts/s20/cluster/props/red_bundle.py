"""render script"""
import bpy,bmesh,sys,os,math,numpy as np
from mathutils import Vector,Matrix
HERE=os.path.dirname(os.path.abspath(__file__)); a=sys.argv[sys.argv.index('--')+1:]; TEX=a[0]; OUT=a[1]
D=np.load(a[2] if len(a)>2 else HERE+'/red_bundle_cloth.npz')
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; rng=np.random.default_rng(4)
HX,HY,HZ,W=.13,.10,.20,1.10

def img(n,cs=True):
    i=bpy.data.images.get(n) or bpy.data.images.load(f'{TEX}/{n}'); i.colorspace_settings.name='sRGB' if cs else 'Non-Color'; return i
class M:
    def __init__(s,name):
        s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.t.nodes.clear(); s.out=s.n('ShaderNodeOutputMaterial'); s.b=s.n('ShaderNodeBsdfPrincipled'); s.l(s.b.outputs[0],s.out.inputs[0])
    def n(s,t,**k):
        n=s.t.nodes.new(t)
        for q,v in k.items(): setattr(n,q,v)
        return n
    def l(s,a,b): s.t.links.new(a,b)
    def put(s,i,v): s.l(v,i) if hasattr(v,'is_linked') else setattr(i,'default_value',v)
    def math(s,op,a,b=0,c=0,clamp=False):
        n=s.n('ShaderNodeMath',operation=op,use_clamp=clamp); [s.put(n.inputs[i],v) for i,v in enumerate((a,b,c))]; return n.outputs[0]
    def mr(s,v,a,b,c=0,d=1,smooth=False):
        n=s.n('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR'); [s.put(n.inputs[i],x) for i,x in enumerate((v,a,b,c,d))]; return n.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        n=s.n('ShaderNodeMix',data_type='RGBA',blend_type=mode); E={x.name:x for x in n.inputs if x.enabled}; s.put(E['Factor'],f); s.put(E['A'],a); s.put(E['B'],b); return [x for x in n.outputs if x.enabled][0]
    def tex(s,im,uv,scale=None):
        if scale: q=s.n('ShaderNodeMapping'); s.l(uv,q.inputs[0]); q.inputs[3].default_value=(*scale,1); uv=q.outputs[0]
        n=s.n('ShaderNodeTexImage',image=im); s.l(uv,n.inputs[0]); return n
    def sep(s,c): n=s.n('ShaderNodeSeparateColor'); s.l(c,n.inputs[0]); return n.outputs
    def uv(s,name): return s.n('ShaderNodeUVMap',uv_map=name).outputs[0]
    def attr(s,name): return s.n('ShaderNodeAttribute',attribute_name=name).outputs[2]
    def nmap(s,im,uv,scale,strength,name):
        t=s.tex(im,uv,scale); n=s.n('ShaderNodeNormalMap',uv_map=name); s.l(t.outputs[0],n.inputs[1]); s.put(n.inputs[0],strength); return n.outputs[0]
def srgb(h): c=[int(h[i:i+2],16)/255 for i in (0,2,4)]; return (*[x/12.92 if x<.04045 else ((x+.055)/1.055)**2.4 for x in c],1)

def cloth_mat():
    m=M('red_cotton'); w=m.uv('weave'); c=m.uv('cloth'); TS=1/.046
    k=m.sep(m.tex(img('rb_weave_mask.jpg',False),w,(TS,TS)).outputs[0]); g=m.sep(m.tex(img('rb_cloth.jpg',False),c).outputs[0])
    ao=m.attr('ao'); wear=m.attr('wear')
    col=m.mix(m.mr(g[0],.2,.8),srgb('650A10'),srgb('870F14'))
    col=m.mix(m.mr(wear,.45,1.0,0,.40,True),col,srgb('9C2A26'))
    col=m.mix(m.mr(g[2],.45,1.0,0,.22,True),col,srgb('8F2D2A'))
    col=m.mix(1.0,col,m.mr(k[1],0,1,.72,1.28),'MULTIPLY')
    col=m.mix(1.0,col,m.mr(k[0],.0,.75,.42,1.06),'MULTIPLY')
    col=m.mix(1.0,col,m.mr(k[2],.1,.9,.86,1.14),'MULTIPLY')
    col=m.mix(1.0,col,m.mr(ao,0,.55,.62,1.0),'MULTIPLY')
    b=m.b; m.l(col,b.inputs['Base Color']); m.l(m.mr(k[2],0,1,.78,.95),b.inputs['Roughness']); b.inputs['Specular IOR Level'].default_value=.32
    b.inputs['Sheen Weight'].default_value=.20; b.inputs['Sheen Roughness'].default_value=.42; b.inputs['Sheen Tint'].default_value=srgb('E08070')
    n1=m.nmap(img('rb_weave_nor.jpg',False),w,(TS,TS),1.0,'weave'); bp=m.n('ShaderNodeBump'); bp.inputs['Strength'].default_value=1; bp.inputs['Distance'].default_value=.0016; m.l(g[1],bp.inputs['Height']); m.l(n1,bp.inputs['Normal']); m.l(bp.outputs[0],b.inputs['Normal'])
    tr=m.n('ShaderNodeBsdfTranslucent'); m.l(col,tr.inputs[0]); m.l(n1,tr.inputs[1]); mx=m.n('ShaderNodeMixShader'); mx.inputs[0].default_value=.10; m.l(b.outputs[0],mx.inputs[1]); m.l(tr.outputs[0],mx.inputs[2]); m.l(mx.outputs[0],m.out.inputs[0]); return m.m
def fibre_mat(name,h,rough=.8):
    m=M(name); m.b.inputs['Base Color'].default_value=srgb(h); m.b.inputs['Roughness'].default_value=rough; m.b.inputs['Sheen Weight'].default_value=.3
    r=m.n('ShaderNodeObjectInfo').outputs['Random']; hs=m.n('ShaderNodeHueSaturation'); hs.inputs['Color'].default_value=srgb(h); m.l(m.mr(r,0,1,.75,1.35),hs.inputs['Value']); m.l(hs.outputs[0],m.b.inputs['Base Color']); return m.m
def wood_mat():
    m=M('box_wood'); g=m.n('ShaderNodeTexCoord').outputs['Object']; q=m.n('ShaderNodeMapping'); q.inputs[3].default_value=(4,60,60); m.l(g,q.inputs[0]); n=m.n('ShaderNodeTexNoise'); n.inputs['Detail'].default_value=8; m.l(q.outputs[0],n.inputs[0]); m.l(m.mix(m.mr(n.outputs[0],.35,.65),srgb('2A130B'),srgb('4A2516')),m.b.inputs['Base Color']); m.b.inputs['Roughness'].default_value=.4; m.b.inputs['Coat Weight'].default_value=.4; return m.m
def belt_mat():
    m=M('belt_webbing'); u=m.uv('UVMap'); k=m.sep(m.tex(img('rb_belt_mask.jpg',False),u).outputs[0]); g=m.n('ShaderNodeTexCoord').outputs['Object']; n=m.n('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=38; n.inputs['Detail'].default_value=6; m.l(g,n.inputs[0])
    c=m.mix(m.mr(k[1],.2,.8),srgb('1B212B'),srgb('303946')); c=m.mix(1,c,m.mr(k[0],0,.9,.35,1.15),'MULTIPLY'); c=m.mix(m.mr(n.outputs[0],.52,.72,0,.22),c,srgb('55565A')); m.l(c,m.b.inputs['Base Color']); m.b.inputs['Roughness'].default_value=.62; m.b.inputs['Sheen Weight'].default_value=.18; m.b.inputs['Sheen Roughness'].default_value=.35; m.b.inputs['Specular IOR Level'].default_value=.45
    m.l(m.nmap(img('rb_belt_nor.jpg',False),u,None,1.0,'UVMap'),m.b.inputs['Normal']); return m.m
def metal_mat(name,base,rough,k=1.):
    m=M(name); g=m.n('ShaderNodeTexCoord').outputs['Object']; t=m.n('ShaderNodeTexImage',image=img('rb_metal.jpg',False),projection='BOX',projection_blend=.2); q=m.n('ShaderNodeMapping'); q.inputs[3].default_value=(14,14,14); m.l(g,q.inputs[0]); m.l(q.outputs[0],t.inputs[0]); s=m.sep(t.outputs[0])
    ge=m.n('ShaderNodeNewGeometry'); pt=ge.outputs['Pointiness']; aon=m.n('ShaderNodeAmbientOcclusion'); aon.inputs['Distance'].default_value=.003; aon.samples=4; dirt=m.math('MULTIPLY',m.mr(aon.outputs['AO'],.35,.95,1,0),m.mr(s[2],.2,.6,.4,1))
    c=m.mix(m.math('MULTIPLY',dirt,.5),srgb(base),srgb('1A1613')); m.l(c,m.b.inputs['Base Color']); m.l(m.mr(dirt,0,1,1,.6),m.b.inputs['Metallic']); r=m.math('ADD',m.mr(s[0],.2,.8,rough*.6,rough*1.5),m.math('MULTIPLY',s[1],.22)); m.l(m.math('ADD',r,m.math('MULTIPLY',dirt,.3)),m.b.inputs['Roughness'])
    b=m.n('ShaderNodeBump'); b.inputs['Strength'].default_value=.35*k; b.inputs['Distance'].default_value=.00006; b.invert=True; m.l(s[1],b.inputs['Height']); m.l(b.outputs[0],m.b.inputs['Normal']); return m.m
MC=cloth_mat(); MF=fibre_mat('red_fibre','A02A24'); MT=fibre_mat('red_thread','85191A'); MW=wood_mat(); MB=belt_mat(); MM=metal_mat('buckle_metal','C9C7C2',.24); MD=metal_mat('buckle_plate','A9A8A5',.36)

def obj(name,data,col,mat=None,parent=None):
    o=bpy.data.objects.new(name,data); col.objects.link(o)
    if mat: data.materials.append(mat)
    if parent: o.parent=parent
    return o
def smooth(P,it,lam):
    for _ in range(it):
        Q=P.copy(); Q[1:-1]+=P[:-2]+P[2:]; w=np.ones((*P.shape[:2],1)); w[1:-1]+=2; Q[:,1:-1]+=P[:,:-2]+P[:,2:]; w[:,1:-1]+=2; P=P*(1-lam)+lam*Q/w
    return P
def fuzz_group(mat):
    """render script"""
    g=bpy.data.node_groups.new('cotton_fuzz','GeometryNodeTree'); g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    s=g.interface.new_socket('Density per m2',in_out='INPUT',socket_type='NodeSocketFloat'); s.default_value=130000
    N=lambda t,**k:[(n:=g.nodes.new(t)),[setattr(n,a,b) for a,b in k.items()]][0]; L=g.links.new
    i=N('NodeGroupInput');o=N('NodeGroupOutput'); d=N('GeometryNodeDistributePointsOnFaces'); L(i.outputs[0],d.inputs['Mesh']); at=N('GeometryNodeInputNamedAttribute',data_type='FLOAT'); at.inputs[0].default_value='ao'; mu=N('ShaderNodeMath',operation='MULTIPLY'); mr=N('ShaderNodeMapRange'); L(at.outputs[0],mr.inputs[0]); mr.inputs[1].default_value=.12; mr.inputs[2].default_value=.45; L(mr.outputs[0],mu.inputs[0]); L(i.outputs[1],mu.inputs[1]); L(mu.outputs[0],d.inputs['Density'])
    q=N('GeometryNodeCurvePrimitiveBezierSegment'); q.inputs[0].default_value=5; pts=((0,0,0),(.00010,0,.00035),(.00045,.0001,.00055),(.00085,-.0001,.00030))
    for k,p in zip((1,2,3,4),pts): q.inputs[k].default_value=p
    q.mode='POSITION'; rd=N('GeometryNodeSetCurveRadius'); L(q.outputs[0],rd.inputs[0]); rd.inputs['Radius'].default_value=.0000065; sm=N('GeometryNodeSetMaterial'); sm.inputs['Material'].default_value=mat; L(rd.outputs[0],sm.inputs[0])
    ip=N('GeometryNodeInstanceOnPoints'); L(d.outputs[0],ip.inputs[0]); L(sm.outputs[0],ip.inputs['Instance']); ro=N('FunctionNodeRandomValue',data_type='FLOAT_VECTOR'); ro.inputs[0].default_value=(-.5,-.5,0); ro.inputs[1].default_value=(.5,.5,6.283); al=N('FunctionNodeRotateRotation',rotation_space='LOCAL'); L(d.outputs['Rotation'],al.inputs[0]); L(ro.outputs[0],al.inputs[1]); L(al.outputs[0],ip.inputs['Rotation']); sr=N('FunctionNodeRandomValue',data_type='FLOAT'); sr.inputs['Min'].default_value=.35; sr.inputs['Max'].default_value=1.7; L(sr.outputs[0],ip.inputs['Scale'])
    j=N('GeometryNodeJoinGeometry'); L(ip.outputs[0],j.inputs[0]); L(i.outputs[0],j.inputs[0]); L(j.outputs[0],o.inputs[0]); return g
FG=fuzz_group(MF)
def cloth(key,col,name):
    P=smooth(D[key].astype('f8'),int(D['smooth']),.5); n=P.shape[0]; h=W/(n-1); V=P.reshape(-1,3); q=np.arange(n*n).reshape(n,n); F=np.stack([q[:-1,:-1],q[:-1,1:],q[1:,1:],q[1:,:-1]],-1).reshape(-1,4)
    me=bpy.data.meshes.new(name); me.vertices.add(n*n); me.vertices.foreach_set('co',V.astype('f4').ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,F.size,4)); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth',np.ones(len(F),bool))
    J,I=np.mgrid[0:n,0:n]; me.uv_layers.new(name='weave'); me.uv_layers.new(name='cloth')
    me.uv_layers['cloth'].data.foreach_set('uv',np.stack([I/(n-1),J/(n-1)],-1).reshape(-1,2)[F.ravel()].astype('f4').ravel())

    wx=D['wx'].reshape(-1); wy=D['wy'].reshape(-1); me.uv_layers['weave'].data.foreach_set('uv',np.stack([wx,wy],-1)[F.ravel()].astype('f4').ravel())

    gu=np.gradient(P,axis=1); gv=np.gradient(P,axis=0); N=np.cross(gu,gv); N/=np.linalg.norm(N,axis=2,keepdims=True)+1e-12
    ao=np.clip(smooth(D[key+'_ao'].astype('f8')[...,None],2,.5)[...,0],0,1)
    lap=np.zeros((n,n,3)); S=smooth(P,3,.6); r=2; lap[r:-r,r:-r]=S[:-2*r,r:-r]+S[2*r:,r:-r]+S[r:-r,:-2*r]+S[r:-r,2*r:]-4*S[r:-r,r:-r]; cur=np.linalg.norm(lap,axis=2)/(4*r*r*h*h)
    out=np.linalg.norm(lap,axis=2)>0; wear=np.clip(cur/260,0,1)*np.clip(ao*1.6,0,1)
    for nm,A in (('ao',ao),('wear',smooth(wear[...,None],1,.5)[...,0])): at=me.attributes.new(nm,'FLOAT','POINT'); at.data.foreach_set('value',A.astype('f4').ravel())
    o=obj(name,me,col,MC); s=o.modifiers.new('subdivision','SUBSURF'); s.levels=0; s.render_levels=1; s.use_limit_surface=False; f=o.modifiers.new('fuzz','NODES'); f.node_group=FG; f.show_viewport=False

    cu=[];ra=[]; side=[(P[0],P[1]),(P[-1],P[-2]),(P[:,0],P[:,1]),(P[:,-1],P[:,-2])]
    for e,(A,B) in enumerate(side):
        arc=np.arange(n)*h; cnt=int(W/.00055); wv=.5+.5*np.sin(np.linspace(0,1,cnt)*rng.uniform(20,40)+e)*np.sin(np.linspace(0,1,cnt)*61+e)
        for k in range(cnt):
            t=(k+rng.uniform(-.4,.4))/cnt*(n-1); t=min(max(t,0),n-1.001); i=int(t); f=t-i; p=A[i]*(1-f)+A[i+1]*f; b=B[i]*(1-f)+B[i+1]*f; d=p-b; d/=np.linalg.norm(d)+1e-9; tg=A[i+1]-A[i]; tg/=np.linalg.norm(tg)+1e-9; nn=np.cross(d,tg); L=.0009+.0024*wv[k]*rng.random()**1.3; long=rng.random()<.010
            if long: L=rng.uniform(.008,.022)
            s1=rng.normal(0,.35);s2=rng.normal(0,.45); c1=rng.normal(0,.5);c2=rng.normal(0,.5); q0=p-d*.0012+nn*.00005; m=8 if long else 4; pts=[q0]; v=d+tg*s1+nn*s2
            for z in range(1,m): v=v+(tg*c1+nn*c2)*(1.6/m)+np.array((0,0,-.9 if long else -.25))*(1.5/m); v/=np.linalg.norm(v); pts.append(pts[-1]+v*L/(m-1)+(np.array((0,0,max(0,.0006-pts[-1][2])))))
            cu.append(pts); ra.append(rng.uniform(.00007,.00012) if rng.random()<.6 else .00004)
    hc=bpy.data.hair_curves.new(name+'_fray'); hc.add_curves([len(c) for c in cu]); hc.points.foreach_set('position',np.concatenate([np.array(c) for c in cu]).astype('f4').ravel()); hc.points.foreach_set('radius',np.concatenate([np.linspace(1,.35,len(c))*r for c,r in zip(cu,ra)]).astype('f4')); obj(name+'_fray',hc,col,MT,o)
    print(name,'verts',n*n,'bbox',V.min(0).round(4),V.max(0).round(4),'fray',len(cu),'ao',ao.mean().round(3)); return o,P
def box(col,name,par):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); bmesh.ops.scale(bm,vec=(2*HX-.007,2*HY-.007,HZ-.006),verts=bm.verts); bmesh.ops.translate(bm,vec=(0,0,HZ/2+.001),verts=bm.verts); bmesh.ops.bevel(bm,geom=bm.edges[:],offset=.005,segments=4,profile=.5,affect='EDGES'); me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.shade_smooth(); return obj(name,me,col,MW,par)
def coll(n): c=bpy.data.collections.new(n); sc.collection.children.link(c); return c
def root(col,n): e=bpy.data.objects.new(n,None); e.empty_display_size=.05; col.objects.link(e); return e
c1=coll('red_bundle'); r1=root(c1,'red_bundle_root'); o1,P1=cloth('plain',c1,'red_cloth'); o1.parent=r1; box(c1,'urn_box',r1)
if 'belted' in D:
    sys.path.insert(0,HERE); import red_bundle_belt as RB
    c2=coll('red_bundle_belted'); r2=root(c2,'red_bundle_belted_root'); o2,P2=cloth('belted',c2,'red_cloth_belted'); o2.parent=r2; box(c2,'urn_box_belted',r2); RB.build(P2,c2,r2,MB,MM,MD,obj,(HX,HY,HZ)); c2.hide_render=True

T=coll('test_stage'); me=bpy.data.meshes.new('table'); me.from_pydata([(-3,-3,0),(3,-3,0),(3,3,0),(-3,3,0)],[],[(0,1,2,3)]); m=M('table'); g=m.n('ShaderNodeTexCoord').outputs['Object']; n=m.n('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=9; n.inputs['Detail'].default_value=9; m.l(g,n.inputs[0]); m.l(m.mr(n.outputs[0],.3,.7,.28,.5),m.b.inputs['Roughness']); m.b.inputs['Base Color'].default_value=(.022,.017,.014,1); obj('table',me,T,m.m)
def area(n,loc,at,sx,sy,w,c): l=bpy.data.lights.new(n,'AREA'); l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.energy=w; l.color=c; o=obj(n,l,T); o.location=loc; o.rotation_euler=(Vector(at)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
area('key_window',(-1.10,-.02,.62),(0,0,.13),.30,.40,7.5,(1,.87,.72)); area('rim_cold',(.75,1.0,.60),(0,0,.17),.15,.5,3.2,(.55,.72,1)); area('fill',(.8,-1.6,.9),(0,0,.1),1.2,1.2,1.3,(1,.86,.74))
w=bpy.data.worlds.new('dark'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.004,.0045,.006,1)
def cam(n,loc,at,lens,f):
    c=bpy.data.cameras.new(n); c.lens=lens; c.dof.use_dof=True; c.dof.aperture_fstop=f; o=obj(n,c,T); o.location=loc; o.rotation_euler=(Vector(at)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); c.dof.focus_distance=(Vector(at)-Vector(loc)).length; return o
CAMS=[cam('cam_whole',(.50,-1.05,.40),(0,0,.125),85,8),cam('cam_knot',(.26,-.50,.42),(.0,-.02,.225),90,11),cam('cam_side',(-.92,-.55,.23),(0,0,.125),85,8),cam('cam_hem',(-.40,-.44,.29),(-.07,-.09,.17),100,11),cam('cam_belt',(.30,-1.10,.30),(0,-.05,.125),85,8),cam('cam_buckle',(.10,-.50,.24),(.0,-.1,.105),90,11)]
sc.frame_start=1; sc.frame_end=6
for i,c in enumerate(CAMS): k=sc.timeline_markers.new(c.name,frame=i+1); k.camera=c
sc.camera=CAMS[0]
if 'belted' in D:
    for c,fr in ((c1,((1,False),(5,True))),(c2,((1,True),(5,False)))):
        for o in c.all_objects:
            pass
    def swap(s,*_):
        pass
sc.render.engine='CYCLES'; sc.cycles.samples=64; sc.cycles.use_denoising=True; sc.render.resolution_x=1920; sc.render.resolution_y=1080; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=2.5; sc.render.film_transparent=False; sc.unit_settings.system='METRIC'
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True); print('saved',OUT,round(os.path.getsize(OUT)/1e6,1),'MB')
