"""render script"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector as V, Matrix as M, noise
PH,AC=sys.argv[sys.argv.index('--')+1:][:2]; pi=math.pi; HERE=os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_homefile(use_empty=True); D=bpy.data; S=bpy.context.scene
def col(n):
    c=D.collections.get(n)
    if not c: c=D.collections.new(n); S.collection.children.link(c); c.use_fake_user=True
    return c

def bring(i,cname,parts=None,skip=(),name=None,scale=1):
    """render script"""
    before=set(D.objects); bpy.ops.import_scene.gltf(filepath=f'{PH}/{i}/'+[f for f in os.listdir(f'{PH}/{i}') if f.endswith('.gltf')][0]); new=[o for o in D.objects if o not in before]
    ms=[o for o in new if o.type=='MESH' and (not parts or any(p in o.name for p in parts)) and not any(s in o.name for s in skip)]
    assert ms,(i,[o.name for o in new])
    b=bmesh.new(); mats=[]; uv=b.loops.layers.uv.new('UVMap')
    for o in ms:
        t=bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world); ul=t.loops.layers.uv.active; base=[]
        for s in o.material_slots:
            if s.material not in mats: mats.append(s.material)
            base.append(mats.index(s.material))
        vm={v:b.verts.new(v.co) for v in t.verts}
        for f in t.faces:
            try: g=b.faces.new([vm[v] for v in f.verts])
            except ValueError: continue
            g.smooth=f.smooth; g.material_index=base[f.material_index] if base else 0
            if ul:
                for a,c in zip(g.loops,f.loops): a[uv].uv=c[ul].uv
        t.free()
    if scale!=1: bmesh.ops.scale(b,vec=(scale,)*3,verts=b.verts)
    co=[v.co for v in b.verts]; lo=V([min(q[k] for q in co) for k in range(3)]); hi=V([max(q[k] for q in co) for k in range(3)])
    bmesh.ops.translate(b,verts=b.verts,vec=(-(lo.x+hi.x)/2,-(lo.y+hi.y)/2,-lo.z)); bmesh.ops.remove_doubles(b,verts=b.verts,dist=1e-6)
    n='SCAN_'+(name or cname); m=D.meshes.new(n); b.to_mesh(m); b.free()
    for k in mats: m.materials.append(k)
    m.set_sharp_from_angle(angle=math.radians(40)); o=D.objects.new(n,m); col('SCAN_'+cname).objects.link(o); print('SCAN',n,[round(x,3) for x in hi-lo],len(m.vertices),[q.name for q in new if q.type=='MESH'][:9])
    for q in new: D.objects.remove(q)
    return o
bring('wooden_crate_01','wood_crate'); bring('wooden_crate_01','wood_crate_open',skip=('lid','latch')); bring('wooden_crate_02','wood_crate_long',skip=('lid',)); bring('wooden_crate_02','wood_lid',parts=('lid',))
bring('plastic_crate_01','plastic_crate_a'); bring('plastic_crate_02','plastic_crate_b'); bring('plastic_crate_03','plastic_crate_c'); bring('industrial_pastic_container','tote',skip=('lid',))
bring('wooden_bucket_01','wood_bucket'); bring('wooden_bucket_02','wood_tub'); bring('cardboard_box_01','carton'); bring('wooden_cutting_board','cutting_board'); bring('fish_knife','knife')
bring('hand_truck','hand_truck'); bring('worn_metal_rack','metal_rack'); bring('steel_frame_shelves_01','steel_shelves',scale=.1); bring('tool_cart','tool_cart'); bring('metal_tool_chest','tool_chest')
bring('hanging_industrial_lamp','lamp_enamel'); bring('caged_hanging_light','lamp_caged'); bring('mounted_fluorescent_lights','lamp_tubes')
bring('metal_jug','jug'); bring('pot_enamel_01','enamel_pot'); bring('can_rusted','can_rusted'); bring('russian_food_cans_01','fish_tin'); bring('plastic_bottle_gallon','gallon'); bring('plastic_jerrycan','jerrycan'); bring('bleach_bottle','bleach')
bring('clipboard','clipboard'); bring('medical_tape','tape_roll'); bring('hatchet','hatchet'); bring('pliers','pliers'); bring('crowbar_01','crowbar'); bring('rusted_spade_01','spade'); bring('wooden_broom','broom')
bring('garden_gloves_01','gloves'); bring('rubber_boots','boots',parts=('dirt',)); bring('trashbag','trashbag'); bring('wicker_basket_01','basket'); bring('folding_wooden_stool','stool'); bring('WetFloorSign_01','wet_sign')
for m in D.materials: m.name='SCANMAT_'+m.name

def tex(folder,what,cs):
    f=next(x for x in os.listdir(f'{AC}/{folder}') if what in x); im=D.images.load(f'{AC}/{folder}/{f}',check_existing=True); im.colorspace_settings.name=cs; return im
class N:
    def __init__(s,name):
        s.m=D.materials.new(name); s.m.use_nodes=True; s.nt=s.m.node_tree; s.b=s.nt.nodes['Principled BSDF']; s.P=s.b.inputs; s.tc=s.n('TexCoord').outputs['Object']
    def n(s,t,**k):
        q=s.nt.nodes.new('ShaderNode'+t)
        for a,b in k.items(): setattr(q,a,b)
        return q
    def l(s,a,b): s.nt.links.new(a,b)
    def map(s,sc,loc=(0,0,0)):
        q=s.n('Mapping'); q.inputs['Scale'].default_value=sc if hasattr(sc,'__len__') else (sc,)*3; q.inputs['Location'].default_value=loc; s.l(s.tc,q.inputs[0]); return q.outputs[0]
    def noise(s,sc,det=5,rough=.6,dist=0,st=(1,1,1)):
        q=s.n('TexNoise'); q.inputs['Scale'].default_value=sc; q.inputs['Detail'].default_value=det; q.inputs['Roughness'].default_value=rough; q.inputs['Distortion'].default_value=dist; s.l(s.map(st),q.inputs['Vector']); return q.outputs[0]
    def img(s,im,sc):
        q=s.n('TexImage',image=im,projection='BOX'); q.projection_blend=.15; s.l(s.map(sc),q.inputs[0]); return q.outputs[0]
    def rng(s,x,a,b,c,d):
        q=s.n('MapRange',interpolation_type='SMOOTHSTEP'); s.l(x,q.inputs[0])
        for i,v in enumerate((a,b,c,d)): q.inputs[i+1].default_value=v
        return q.outputs[0]
    def math(s,op,a,b):
        q=s.n('Math',operation=op,use_clamp=op!='SUBTRACT')
        for i,v in enumerate((a,b)):
            if hasattr(v,'links'): s.l(v,q.inputs[i])
            else: q.inputs[i].default_value=v
        return q.outputs[0]
    def mix(s,f,a,b):
        q=s.n('Mix',data_type='RGBA');
        for k,v in((0,f),(6,a),(7,b)):
            if hasattr(v,'links'): s.l(v,q.inputs[k])
            else: q.inputs[k].default_value=v if k==0 else (*v,1)
        return q.outputs[2]
    def bump(s,h,st,dist,prev=None):
        q=s.n('Bump'); q.inputs['Strength'].default_value=st; q.inputs['Distance'].default_value=dist; s.l(h,q.inputs['Height'])
        if prev: s.l(prev,q.inputs['Normal'])
        return q.outputs[0]
def steel(name,tint=(.50,.50,.49),rough=(.22,.52),scale=1.4,stain=.5):
    """render script"""
    s=N(name); br=s.img(tex('Metal009','Color','sRGB'),scale); rr=s.img(tex('Metal009','Roughness','Non-Color'),scale)
    big=s.noise(3.1,6,.65,.8); drip=s.noise(7,5,.6,.4,(1,1,.16)); sc1=s.noise(18,2,.5,.0,(1,38,1)); sc2=s.noise(15,2,.5,.0,(30,1.4,4)); spots=s.noise(46,3,.55)
    c=s.mix(.55,tint,br); c=s.mix(s.rng(big,.40,.70,0,stain*.8),c,(.19,.17,.14)); c=s.mix(s.rng(sc1,.60,.70,0,.45),c,(.16,.155,.15)); c=s.mix(s.rng(drip,.55,.70,0,stain*.5),c,(.66,.66,.63)); c=s.mix(s.rng(spots,.66,.74,0,stain),c,(.17,.12,.075)); s.l(c,s.P['Base Color']); s.P['Metallic'].default_value=1
    a=s.rng(big,.3,.72,rough[0],rough[1]); a=s.math('ADD',a,s.rng(sc1,.62,.72,0,.16)); a=s.math('ADD',a,s.rng(drip,.52,.70,0,.20)); a=s.math('ADD',a,s.math('MULTIPLY',rr,.10)); film=s.rng(s.noise(2.4,7,.62,1.2),.53,.56,0,1); q=s.n('Mix'); s.l(film,q.inputs[0]); s.l(a,q.inputs[2]); q.inputs[3].default_value=.065; s.l(q.outputs[0],s.P['Roughness'])
    h=s.bump(s.noise(1.6,2,.4),.35,.012); h=s.bump(s.math('ADD',s.rng(sc1,.63,.70,0,.5),s.rng(sc2,.64,.70,0,.5)),.22,.0006,h); s.l(h,s.P['Normal']); return s.m
def coat(name,c1,c2,rust=(.10,.035,.012),chip=.60,rough=(.25,.55),metal=0,bumpd=.0008):
    """render script"""
    s=N(name); big=s.noise(4,6,.65,.6); ch=s.noise(11,8,.72,.3); g=s.noise(90,4,.6)
    k=s.rng(ch,chip,chip+.025,0,1); c=s.mix(s.rng(big,.35,.7,0,1),c1,c2); c=s.mix(k,c,rust); s.l(c,s.P['Base Color']); s.l(s.math('ADD',s.rng(big,.3,.7,*rough),s.math('MULTIPLY',k,.4)),s.P['Roughness'])
    inv=s.math('SUBTRACT',1.0,k); s.l(s.bump(g,.12,.0004,s.bump(inv,.6,bumpd)),s.P['Normal']); s.P['Metallic'].default_value=metal; return s.m
def plain(name,c,rough=.5,metal=0,v=.12):
    s=N(name); s.l(s.mix(s.rng(s.noise(8,6),.35,.7,0,1),c,tuple(x*(1-v*3) for x in c)),s.P['Base Color']); s.l(s.rng(s.noise(14,5),.3,.7,max(.03,rough-v),min(1,rough+v)),s.P['Roughness']); s.P['Metallic'].default_value=metal; return s.m
STEEL=steel('SCANMAT_STEEL'); PAN=steel('SCANMAT_GALV',(.42,.43,.44),(.34,.62),1.0,.8); CHROME=steel('SCANMAT_CHROME',(.60,.60,.60),(.10,.30),2.2,.35)
IRON=coat('SCANMAT_IRONPAINT',(.055,.075,.062),(.028,.036,.032),chip=.585,rough=(.30,.55)); CREAM=coat('SCANMAT_ENAMEL',(.72,.68,.56),(.58,.52,.38),chip=.665,rough=(.16,.40)); GREY=coat('SCANMAT_GREYPAINT',(.30,.32,.32),(.20,.21,.205),chip=.62)
WHITE=coat('SCANMAT_HDPE',(.70,.70,.66),(.52,.50,.43),(.32,.29,.22),.60,(.35,.6)); RUB=plain('SCANMAT_RUBBER',(.022,.022,.023),.65); INK=plain('SCANMAT_INK',(.012,.012,.013),.5); RED=plain('SCANMAT_RED',(.50,.02,.012),.35); WELD=plain('SCANMAT_WELD',(.26,.235,.20),.42,1,.15); LABEL=plain('SCANMAT_LABEL',(.72,.71,.66),.45)
w=N('SCANMAT_water_drop'); w.P['Base Color'].default_value=(1,1,1,1); w.P['Roughness'].default_value=.02; w.P['Transmission Weight'].default_value=1; w.P['IOR'].default_value=1.33; DROP=w.m
g=N('SCANMAT_glass_dial'); g.P['Base Color'].default_value=(1,1,1,1); g.P['Roughness'].default_value=.04; g.P['Transmission Weight'].default_value=1; g.P['IOR'].default_value=1.01; g.P['Coat Weight'].default_value=1; g.P['Coat Roughness'].default_value=.05; GLASS=g.m
e=N('SCANMAT_screen_led'); e.P['Base Color'].default_value=(.02,0,0,1); e.P['Emission Color'].default_value=(1,.03,.01,1); e.P['Emission Strength'].default_value=6; LED=e.m

s=N('SCANMAT_PALLET'); uvn=s.n('TexCoord').outputs['UV']; T_={}
for what,cs in(('Color','sRGB'),('Roughness','Non-Color'),('NormalGL','Non-Color')): q=s.n('TexImage',image=tex('rough_wood',what,cs)); s.l(uvn,q.inputs[0]); T_[what]=q.outputs[0]
wet=s.noise(2.3,6,.65,.7); c=s.mix(.45,(.20,.18,.155),T_['Color']); c=s.mix(s.rng(wet,.42,.68,0,.75),c,(.045,.036,.028)); s.l(c,s.P['Base Color']); s.l(s.math('SUBTRACT',T_['Roughness'],s.rng(wet,.45,.7,0,.42)),s.P['Roughness']); nm=s.n('NormalMap'); nm.inputs[0].default_value=1; s.l(T_['NormalGL'],nm.inputs[1]); s.l(nm.outputs[0],s.P['Normal']); WOOD=s.m
NAIL=plain('SCANMAT_NAIL',(.12,.06,.035),.7,.8); BLUE=coat('SCANMAT_BLUEDRUM',(.018,.075,.24),(.035,.10,.22),(.11,.14,.17),.575,(.32,.6))
t=N('SCANMAT_water_tank'); t.P['Base Color'].default_value=(.012,.016,.015,1); t.P['Roughness'].default_value=.03; t.P['Specular IOR Level'].default_value=.5; t.l(t.bump(t.noise(9,3,.5,.6),.25,.01),t.P['Normal']); TANK=t.m

s=N('SCANMAT_CUTBOARD'); a1=s.noise(9,2,.5,0,(1,46,1)); a2=s.noise(8,2,.5,.1,(40,1.6,1)); a3=s.img(tex('Metal009','Color','Non-Color'),(.9,1.4,1)); bl=s.noise(3.2,7,.66,1.1); pt=s.noise(24,5,.6)
sc=s.math('MAXIMUM',s.rng(a1,.62,.69,0,1),s.rng(a2,.63,.70,0,1)); c=s.mix(s.rng(pt,.35,.7,0,1),(.70,.68,.60),(.55,.52,.44)); c=s.mix(s.rng(bl,.56,.66,0,.62),c,(.30,.035,.022)); c=s.mix(s.math('MULTIPLY',sc,.6),c,(.24,.10,.07)); s.l(c,s.P['Base Color']); s.l(s.math('SUBTRACT',.52,s.rng(bl,.52,.64,0,.38)),s.P['Roughness']); s.l(s.bump(s.math('SUBTRACT',1.0,sc),.55,.0012,s.bump(a3,.15,.0006)),s.P['Normal']); BOARD=s.m
MATS=[STEEL,PAN,CHROME,IRON,CREAM,GREY,WHITE,RUB,INK,RED,WELD,LABEL,DROP,GLASS,LED,WOOD,NAIL,BLUE,TANK,BOARD]; ST,GA,CR,IR,EN,GR,WH,RB,IK,RD,WD,LB,DR,GL,LE,WO,NA,BL,TK,BD=range(20)

class B:
    def __init__(s,seed=1): s.b=bmesh.new(); s.r=random.Random(seed); s.uv=s.b.loops.layers.uv.new('UVMap')
    def face(s,vs,mi):
        try: f=s.b.faces.new(vs); f.material_index=mi; f.smooth=True
        except ValueError: pass
    def sweep(s,L,W,rad,prof,mi,cap0=False,cap1=False,seg=7,c=(0,0),jit=0):
        """render script"""
        rings=[]
        for ins,z in prof:
            a,b2=L/2-ins,W/2-ins; r=max(.0005,min(rad-ins if rad-ins>.001 else .001,a,b2)); ring=[]
            for q,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
                for k in range(seg+1):
                    t=pi/2*(q+k/seg); p=V((c[0]+sx*(a-r)+r*math.cos(t),c[1]+sy*(b2-r)+r*math.sin(t),z))
                    if jit: p+=V((noise.noise(p*3),noise.noise(p*3+V((9,0,0))),noise.noise(p*4+V((0,7,0)))))*jit
                    ring.append(s.b.verts.new(p))
            rings.append(ring)
        n=len(rings[0])
        for a,b2 in zip(rings,rings[1:]):
            for i in range(n): s.face((a[i],a[(i+1)%n],b2[(i+1)%n],b2[i]),mi)
        if cap0: s.face(rings[0][::-1],mi)
        if cap1: s.face(rings[-1],mi)
    def rbox(s,c,d,r,mi,rz=0):
        """render script"""
        k=len(s.b.verts); h=d[2]; s.sweep(d[0],d[1],r,[(r,0),(r*.3,r*.3),(0,r),(0,h-r),(r*.3,h-r*.3),(r,h)],mi,True,True,4); s.b.verts.ensure_lookup_table(); X=M.Translation((c[0],c[1],c[2]-h/2))@M.Rotation(rz,4,'Z')
        for v in s.b.verts[k:]: v.co=X@v.co
        return k
    def lathe(s,prof,mi,at=M(),n=48,cap=False):
        R=[[s.b.verts.new(at@V((max(r,1e-5)*math.cos(2*pi*i/n),max(r,1e-5)*math.sin(2*pi*i/n),z))) for i in range(n)] for r,z in prof]
        for a,b2 in zip(R,R[1:]):
            for i in range(n): s.face((a[i],a[(i+1)%n],b2[(i+1)%n],b2[i]),mi)
        if cap: s.face(R[0][::-1],mi); s.face(R[-1],mi)
    def tube(s,pts,r,mi,n=12,cap=True):
        pts=[V(p) for p in pts]; R=[]; up=None
        for i,p in enumerate(pts):
            d=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
            if up is None: up=d.orthogonal().normalized()
            x=(up-d*up.dot(d)).normalized(); up=x; y=d.cross(x); rr=r[i] if hasattr(r,'__len__') else r; R.append([s.b.verts.new(p+(x*math.cos(2*pi*k/n)+y*math.sin(2*pi*k/n))*rr) for k in range(n)])
        for a,b2 in zip(R,R[1:]):
            for i in range(n): s.face((a[i],a[(i+1)%n],b2[(i+1)%n],b2[i]),mi)
        if cap: s.face(R[0][::-1],mi); s.face(R[-1],mi)
    def weld(s,c,r,ax='Z',n=30,square=False):
        """render script"""
        P=[];
        for i in range(n+1): t=2*pi*i/n; q=V((math.cos(t)*r,math.sin(t)*r,s.r.uniform(-.0006,.0006))); q=M.Rotation(pi/2,3,ax)@q if ax!='Z' else q; P.append(V(c)+q)
        s.tube(P,[.0030+.0011*((i%2)-.5)+s.r.uniform(-.0004,.0004) for i in range(n+1)],WD,7,False)
    def bolt(s,c,nrm,r=.006,mi=CR):
        q=V(nrm).to_track_quat('Z','Y').to_matrix().to_4x4(); X=M.Translation(c)@q@M.Rotation(s.r.uniform(0,1),4,'Z'); s.lathe([(r*1.6,0),(r*1.6,.0012),(r*1.5,.0016)],mi,X,20,True); s.lathe([(r,.0016),(r,.0055),(r*.85,.0066)],mi,X,6,True)
    def drops(s,n,x0,x1,y0,y1,z,rmin=.0012,rmax=.0045):
        """render script"""
        k=0; t=0
        while k<n and t<n*30:
            t+=1; x=s.r.uniform(x0,x1); y=s.r.uniform(y0,y1)
            if noise.noise(V((x*5,y*5,z*3+1)))<s.r.uniform(-.05,.35): continue
            r=rmin+(rmax-rmin)*s.r.random()**3; ex=s.r.uniform(.8,1.25); a=s.r.uniform(0,pi); X=M.Translation((x,y,z))@M.Rotation(a,4,'Z')@M.Diagonal((ex,1/ex,1,1)); s.lathe([(r,0),(r*.96,r*.22),(r*.72,r*.42),(r*.36,r*.52),(.00001,r*.55)],DR,X,9); k+=1
    def text(s,body,size,X,mi,depth=.0003):
        c=D.curves.new('t','FONT'); c.body=body; c.size=size; c.align_x='CENTER'; c.align_y='CENTER'; c.extrude=depth; c.resolution_u=3; c.font=FONT; o=D.objects.new('t',c); S.collection.objects.link(o); bpy.context.view_layer.update()
        m=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); vs=[s.b.verts.new(X@v.co) for v in m.vertices]
        for p in m.polygons:
            try: f=s.b.faces.new([vs[i] for i in p.vertices]); f.material_index=mi
            except ValueError: pass
        D.objects.remove(o); D.curves.remove(c)
    def done(s,name,dent=0):
        if dent:
            for v in s.b.verts: p=v.co; v.co=p+V((noise.noise(p*7),noise.noise(p*7+V((5,0,0))),noise.noise(p*6+V((0,5,0)))))*dent
        bmesh.ops.recalc_face_normals(s.b,faces=s.b.faces); m=D.meshes.new('SWAP_'+name); s.b.to_mesh(m); s.b.free()
        for k in MATS: m.materials.append(k)
        m.set_sharp_from_angle(angle=math.radians(38)); o=D.objects.new('SWAP_'+name,m); col('SCAN_swap').objects.link(o); print('SWAP',name,len(m.vertices),[round(x,3) for x in o.dimensions]); return o
FONT=D.fonts.load(os.path.join(os.path.dirname(HERE),'fonts','NotoSansSC-Bold.otf'))
def leg(b,x,y,h,r,foot=True):
    b.tube([(x,y,.055 if foot else 0),(x,y,h)],r,ST,20)
    if foot: b.lathe([(r*.72,.055),(r*.72,.034),(r*1.0,.028),(r*1.25,.010),(r*1.2,.0),(.001,.0)],RB,M.Translation((x,y,0)),20); b.lathe([(r*1.06,.050),(r*1.10,.054),(r*1.10,.066),(r*1.04,.070)],CR,M.Translation((x,y,0)),20)
def table(name,L,W,H,seed,shelf=None,rim=0,nd=420):
    """render script"""
    b=B(seed); t=[(.030,H-.040),(.030,H-.046),(.012,H-.046),(.004,H-.042),(0,H-.034),(0,H-.010),(.0028,H-.0028),(.010,H),]
    if rim: t=t[:5]+[(0,H-.006),(.002,H+.003),(.006,H+.006),(.011,H+.003),(.016,H-.004),(.03,H-.006)]
    zt=H-.006 if rim else H; b.sweep(L,W,.022,t,ST,cap1=True,seg=6)
    for y in(-1,1): b.rbox((0,y*W*.27,H-.060),(L-.14,.07,.038),.006,ST)
    for x in(-L*.30,0,L*.30): b.rbox((x,0,H-.058),(.055,W-.10,.034),.006,ST)
    lx,ly=L/2-.055,W/2-.055
    for sx in(-1,1):
        for sy in(-1,1): leg(b,sx*lx,sy*ly,H-.045,.0205); b.weld((sx*lx,sy*ly,H-.047),.0215); b.rbox((sx*lx,sy*ly,H-.050),(.085,.085,.006),.002,ST)
    z=shelf or .24; b.sweep(2*lx+.03,2*ly+.03,.012,[(.02,z-.032),(.004,z-.032),(0,z-.028),(0,z-.004),(.004,z),(.012,z)],GA,cap1=True,seg=4,jit=.0012)
    for sx in(-1,1):
        for sy in(-1,1): b.weld((sx*lx,sy*ly,z+.002),.0215)
    b.drops(nd,-L/2+.02,L/2-.02,-W/2+.02,W/2-.02,zt); b.drops(nd//5,-lx,lx,-ly,ly,z); return b
def basin(name,seed=4):
    """render script"""
    b=B(seed); L,W=2.43,1.13
    b.sweep(L,W,.045,[(.012,.892),(.004,.894),(0,.902),(0,.914),(.004,.922),(.012,.926),(.024,.9262),(.034,.922),(.039,.914),(.041,.900),(.043,.812),(.049,.797),(.062,.788),(.080,.786)],ST,cap1=True,seg=8,jit=.0009)
    b.sweep(L-.066,W-.066,.032,[(0,.905),(.0,.79),(.012,.777),(.05,.773)],ST,cap0=False,cap1=True,seg=6)
    for sx in(-1,1):
        for sy in(-1,1):
            x,y=sx*1.12,sy*.47; leg(b,x,y,.775,.021); b.weld((x,y,.766),.0225); b.rbox((x,y,.770),(.10,.10,.006),.002,ST)
            b.tube([(x-sx*.02,y,.60),(x-sx*.17,y,.768)],.0085,ST,10); b.weld((x-sx*.021,y,.602),.0105,'Y',16)
            b.weld((x,y,.232),.0225); b.weld((x,y,.208),.0225)
    for sx in(-1,1): b.tube([(sx*1.12,-.47,.22),(sx*1.12,.47,.22)],.0135,ST,14)
    b.tube([(-1.12,.47,.22),(1.12,.47,.22)],.0135,ST,14); b.tube([(-1.12,-.47,.22),(1.12,-.47,.22)],.0135,ST,14)
    for i in range(23): x=-1.06+i*2.12/22; b.tube([(x,-.47,.2375),(x,.47,.2375)],.0032,CR,6)
    b.lathe([(.042,.774),(.042,.752),(.030,.745),(.024,.735),(.024,.60),(.001,.60)],CR,M.Translation((.82,.18,0)),24); b.tube([(.82,.18,.60),(.82,.19,.50),(.80,.26,.34),(.78,.30,.20),(.80,.29,.06),(.83,.20,.02)],.017,RB,12)
    b.rbox((-.55,-W/2+.030,.852),(.13,.0025,.045),.0008,LB); X=M.Translation((-.55,-W/2+.0283,.852))@M.Rotation(pi/2,4,'X'); b.text('BENNY T.  UNIT 117',.0105,X@M.Translation((0,.008,0)),IK); b.text('HUNTS POINT   BRONX NY',.0078,X@M.Translation((0,-.010,0)),IK)
    for i in range(170):
        side=b.r.random()<.7; sg=b.r.choice((-1,1)); r=.0010+.003*b.r.random()**2; z=b.r.uniform(.80,.892)
        p=V((b.r.uniform(-1.15,1.15),sg*(W/2-.033),z)) if side else V((sg*(L/2-.033),b.r.uniform(-.5,.5),z)); q=V((0,sg,0) if side else (sg,0,0)).to_track_quat('Z','Y').to_matrix().to_4x4(); b.lathe([(r,0),(r*.9,r*.3),(r*.5,r*.6),(.00001,r*.65)],DR,M.Translation(p)@q@M.Diagonal((1,1.25,1,1)),8)
    for y in(-W/2+.018,W/2-.018): b.drops(110,-1.18,1.18,y-.007,y+.007,.9262,.001,.0032)
    return b
basin('x').done('不锈钢冰槽',.0004)
table('t',3.0,1.52,.86,11,.25,1,700).done('金枪鱼钢台',.0005); table('c',2.5,.95,.66,12,.24,0,380).done('棺材钢台',.0005); table('s',2.7,.95,.84,13,.24,1,460).done('旗鱼钢台',.0005)

b=B(24); b.lathe([(.001,.004),(.110,.004),(.118,.0),(.124,.004),(.1275,.05),(.133,.17),(.1375,.262),(.1455,.264),(.1465,.272),(.139,.276),(.1395,.292),(.1465,.295),(.1475,.303),(.1405,.307),(.142,.352),(.1475,.356),(.149,.364),(.146,.371),(.140,.369),(.138,.355),(.131,.17),(.122,.012),(.001,.010)],WH,n=56)
for sx in(-1,1): b.lathe([(.013,-.002),(.013,.006),(.009,.009)],WH,M.Translation((sx*.146,0,.318))@M.Rotation(sx*pi/2,4,'Y'),18,True)
P=[(-.153,0,.318),(-.158,.004,.305)]+[(-.158*math.cos(t),.018+.050*math.sin(t),.305-.158*math.sin(t)) for t in [pi*i/20 for i in range(1,20)]]+[(.158,.004,.305),(.153,0,.318)]; b.tube(P,.0021,GA,8); b.tube([(x,.068,.147+.0004*x) for x in(-.045,-.043,0,.043,.045)],[.007,.0095,.0095,.0095,.007],WH,14); b.done('白桶',.0006)

b=B(25); b.sweep(2.05,.72,.030,[(.012,.782),(.003,.784),(0,.789),(.003,.7945),(.009,.795),(.013,.788),(.018,.752),(.030,.744),(.05,.743)],ST,cap1=True,seg=7,jit=.001); b.sweep(2.016,.686,.028,[(0,.785),(.004,.742),(.03,.735)],ST,cap1=True,seg=6)
for sx in(-1,1):
    for sy in(-1,1):
        x,y=sx*.92,sy*.29; b.tube([(x,y,.150),(x,y,.736)],.0165,ST,18); b.weld((x,y,.730),.0178); b.weld((x,y,.262),.0178); b.rbox((x,y,.150),(.082,.070,.006),.002,GA)
        for s2 in(-1,1): b.rbox((x-.006,y+s2*.022,.098),(.040,.004,.104),.0015,GA)
        b.lathe([(.013,-.0195),(.050,-.0165),(.061,-.015),(.0645,-.009),(.0645,.009),(.061,.015),(.050,.0165),(.013,.0195)],RB,M.Translation((x-.010,y,.0650))@M.Rotation(pi/2,4,'X'),32,True); b.bolt((x-.010,y-.024,.065),(0,-1,0),.0055); b.bolt((x-.010,y+.024,.065),(0,1,0),.0055)
for sy in(-1,1): b.tube([(-.92,sy*.29,.26),(.92,sy*.29,.26)],.0125,ST,14); b.tube([(.985,sy*.29,.735),(1.02,sy*.29,.80),(1.09,sy*.29,.93),(1.125,sy*.282,.985),(1.14,sy*.25,1.002),(1.14,0,1.002)],.0145,ST,16); b.weld((.985,sy*.29,.742),.0160)
for sx in(-1,1): b.tube([(sx*.92,-.29,.26),(sx*.92,.29,.26)],.0125,ST,14)
b.sweep(1.84,.58,.012,[(.02,.262),(0,.264),(0,.280),(.006,.284)],GA,cap1=True,seg=4,jit=.0015); b.drops(420,-.98,.98,-.32,.32,.743); b.done('运鱼推车')

def plank(b,c,L,W,T,rz,seed):
    """render script"""
    r=random.Random(seed); n,k=15,5; X=M.Translation(c)@M.Rotation(rz+r.uniform(-.012,.012),4,'Z'); u0,v0=r.random(),r.random(); tw=r.uniform(-.004,.004); bow=r.uniform(-.004,.004); G=[]
    chip=[r.uniform(0,.012) if r.random()<.5 else 0 for _ in range(2)]
    for sd in(1,-1):
        g=[]
        for i in range(n):
            t=i/(n-1)*2-1; row=[]
            for j in range(k):
                s_=j/(k-1)*2-1; p=V((t*L/2,s_*W/2,sd*T/2)); q=V((p.x*9+seed,p.y*20,sd))
                e=max(0,abs(t)-.9)*10; p.x-=math.copysign(e*(chip[t>0]*max(0,noise.noise(V((s_*3,seed,t)))+.6)),t); p.y+=noise.noise(V((p.x*6,s_,seed)))*.0022*(1 if abs(s_)>.9 else 0)
                if abs(s_)>.9: p.z-=sd*(.0012+.0016*abs(noise.noise(q)))
                p.z+=tw*t*s_+bow*(1-t*t)+noise.noise(q)*.0007; row.append(b.b.verts.new(X@p))
            g.append(row)
        G.append(g)
    def F(vs,uvs):
        f=b.b.faces.new(vs); f.material_index=WO; f.smooth=True
        for l,uv in zip(f.loops,uvs): l[b.uv].uv=(v0+uv[1],u0+uv[0])
    s1=.9
    for sd,g in enumerate(G):
        for i in range(n-1):
            for j in range(k-1): vs=(g[i][j],g[i+1][j],g[i+1][j+1],g[i][j+1]); F(vs,[(a/(n-1)*L*s1,c2/(k-1)*W*s1+sd*.3) for a,c2 in((i,j),(i+1,j),(i+1,j+1),(i,j+1))])
    a,z=G
    for i in range(n-1):
        for j in(0,k-1): F((a[i][j],a[i+1][j],z[i+1][j],z[i][j]),[(i/(n-1)*L*s1,.7),((i+1)/(n-1)*L*s1,.7),((i+1)/(n-1)*L*s1,.7+T*s1),(i/(n-1)*L*s1,.7+T*s1)])
    for i in(0,n-1):
        for j in range(k-1): F((a[i][j],a[i][j+1],z[i][j+1],z[i][j]),[(.1,j*W/4),(.1,(j+1)*W/4),(.1+T,(j+1)*W/4),(.1+T,j*W/4)])
b=B(31)
for i in range(7): plank(b,(0,-.5+i/6,.1335),1.196,.110 if i%2 else .092,.020,0,40+i)
for i in range(3): plank(b,(-.555+i*.555,0,.0725),1.092,.038,.100,pi/2,50+i)
for i in(0,3,6): plank(b,(0,-.495+i*.99/6,.0125),1.190,.098,.018,0,60+i)
for i in range(7):
    for x in(-.555,0,.555):
        for k in(-1,1): b.lathe([(.0042,.0),(.0040,.0009),(.00001,.0012)],NA,M.Translation((x+b.r.uniform(-.008,.008),-.5+i/6+k*.026+b.r.uniform(-.006,.006),.1432)),8)
b.done('托盘')
b=B(32); b.lathe([(.001,.012),(.255,.012),(.272,.0),(.284,.006),(.287,.03),(.292,.20),(.2925,.285),(.299,.292),(.299,.312),(.2925,.319),(.293,.45),(.2925,.555),(.299,.562),(.299,.582),(.2925,.589),(.290,.70),(.284,.800),(.277,.835),(.279,.850),(.289,.853),(.292,.862),(.289,.873),(.279,.878),(.270,.873),(.268,.860),(.270,.835),(.279,.795),(.283,.70),(.284,.5)],BL,n=64); b.lathe([(.284,.704),(.15,.704),(.00001,.704)],TK,n=48); b.done('蓝桶',.0022)
b=B(33); b.sweep(2.84,1.38,.018,[(.006,.8605),(0,.864),(0,.891),(.0015,.8955),(.006,.8975)],BD,cap0=True,cap1=True,seg=5,jit=.0009); b.drops(260,-1.38,1.38,-.66,.66,.8975,.001,.004); b.done('大砧板')

def rockice(seed):
    r=random.Random(seed); b=bmesh.new()
    for i in range(13): b.verts.new(V((r.gauss(0,1),r.gauss(0,1),r.gauss(0,.8))).normalized()*r.uniform(.7,1.0)*.018)
    h=bmesh.ops.convex_hull(b,input=b.verts); bmesh.ops.delete(b,geom=[g for g in h['geom_interior'] if isinstance(g,bmesh.types.BMVert)],context='VERTS'); bmesh.ops.bevel(b,geom=b.edges[:],offset=.0014,segments=2,affect='EDGES'); m=D.meshes.new(f'SCAN_ice_{seed}'); b.to_mesh(m); b.free()
    for p in m.polygons: p.use_smooth=True
    return m
s=N('SCANMAT_water_ice'); s.P['Base Color'].default_value=(.93,.97,1,1); s.P['Transmission Weight'].default_value=.88; s.P['IOR'].default_value=1.31; s.l(s.rng(s.noise(70,4),.4,.65,.03,.38),s.P['Roughness']); s.l(s.bump(s.noise(120,3),.4,.0008),s.P['Normal']); ICE=s.m
for i in range(5): m=rockice(i); m.materials.append(ICE); col('SCAN_ice_lumps').objects.link(D.objects.new(m.name,m))

s=N('SCANMAT_water_slush'); s.l(s.mix(s.rng(s.noise(26,6,.65),.36,.64,0,1),(.80,.86,.90),(.42,.50,.55)),s.P['Base Color']); s.l(s.rng(s.noise(55,4),.4,.62,.10,.55),s.P['Roughness']); s.P['Transmission Weight'].default_value=.35; s.P['IOR'].default_value=1.31; s.P['Subsurface Weight'].default_value=.35; s.P['Subsurface Radius'].default_value=(.012,.016,.020); s.P['Subsurface Scale'].default_value=1
v=s.n('TexVoronoi'); v.inputs['Scale'].default_value=170; s.l(s.tc,v.inputs['Vector']); s.l(s.bump(v.outputs['Distance'],.75,.004),s.P['Normal']); SLUSH=s.m
fm=D.materials.new('SCANMAT_water_film'); fm.use_nodes=True; nt=fm.node_tree; nt.nodes.clear(); O=nt.nodes.new('ShaderNodeOutputMaterial'); mx=nt.nodes.new('ShaderNodeMixShader'); tr=nt.nodes.new('ShaderNodeBsdfTransparent'); gl=nt.nodes.new('ShaderNodeBsdfGlossy'); fr=nt.nodes.new('ShaderNodeFresnel'); tr.inputs[0].default_value=(.62,.64,.65,1); gl.inputs['Roughness'].default_value=.025; fr.inputs[0].default_value=1.36
nt.links.new(fr.outputs[0],mx.inputs[0]); nt.links.new(tr.outputs[0],mx.inputs[1]); nt.links.new(gl.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],O.inputs[0])
def melt(name,rx,ry,h,seed,n=230):
    r=random.Random(seed); o=V((seed*4.3,seed*2.1,0)); vs=[];fs=[];mi=[]
    C=[(r.gauss(0,.20)*rx,r.gauss(0,.20)*ry,r.uniform(.30,.52)*min(rx,ry),r.uniform(.55,1)) for _ in range(r.randint(3,5))]
    st=[(r.uniform(-.95,.95)*rx,r.uniform(-.95,.95)*ry,r.uniform(.03,.075)) for _ in range(9)]
    def hz(x,y):
        p=V((x,y,0)); b=max(a*max(0,1-math.hypot(x-cx,y-cy)/R)**.8 for cx,cy,R,a in C); q=.62+.55*noise.noise(p*13+o)+.32*noise.noise(p*34+o)+.18*noise.noise(p*90+o); return h*(b*q-.10)
    def film(x,y):
        p=V((x,y,0)); w=noise.noise(p*4.5+o)*.34+noise.noise(p*12+o)*.13; b=max(max(1.35-math.hypot(x-cx,y-cy)/R for cx,cy,R,a in C),max(1-math.hypot(x-X,y-Y)/q for X,Y,q in st)*.9); return .0034*min(1,max(-1,(b+w-.12)*2.2))
    def field(f,k,m,lim):
        idx={}; X=1.45
        for i in range(k):
            for j in range(k):
                x,y=(i/(k-1)*2-1)*rx*X,(j/(k-1)*2-1)*ry*X; idx[i,j]=(x,y,f(x,y))
        id2={}
        for i in range(k-1):
            for j in range(k-1):
                q=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
                if max(idx[a][2] for a in q)<lim: continue
                for a in q:
                    if a not in id2: id2[a]=len(vs); vs.append(idx[a])
                fs.append([id2[a] for a in q]); mi.append(m)
    field(film,84,2,-.0004); field(hz,84,0,-.0008)
    def lump(x,y,z,s_):
        b=bmesh.new(); f=V((r.uniform(.7,1.3),r.uniform(.6,1.1),r.uniform(.5,.9)))
        for _ in range(9 if s_<.008 else 14): v_=V((r.gauss(0,1),r.gauss(0,1),r.gauss(0,1))).normalized()*r.uniform(.75,1); b.verts.new(V((v_.x*f.x,v_.y*f.y,v_.z*f.z))*s_/2)
        bmesh.ops.convex_hull(b,input=b.verts); b.verts.ensure_lookup_table(); used=[v_ for v_ in b.verts if v_.link_faces]; ix={v_:len(vs)+k for k,v_ in enumerate(used)}; e=M.Rotation(r.uniform(0,6),3,'Z')@M.Rotation(r.uniform(-.7,.7),3,'X')
        for v_ in used: vs.append(tuple(e@v_.co+V((x,y,z+s_*f.z*.28))))
        for f_ in b.faces: fs.append([ix[v_] for v_ in f_.verts]); mi.append(1)
        b.free()
    for k in range(n):
        s_=min(.030,.0034*(1-r.random())**(-1/1.55)); cx,cy,R,a=r.choice(C); d=abs(r.gauss(0,.50 if s_<.009 else .36))*R*1.25; t=r.uniform(0,2*pi); x,y=cx+d*math.cos(t),cy+d*math.sin(t); lump(x,y,max(0,hz(x,y)),s_)
    for X,Y,q in st:
        for _ in range(r.randint(1,4)): lump(X+r.gauss(0,q*.35),Y+r.gauss(0,q*.35),.001,r.uniform(.005,.024))
    m=D.meshes.new('SWAP_'+name); m.from_pydata(vs,[],fs);
    for k in(SLUSH,ICE,fm): m.materials.append(k)
    for p,k in zip(m.polygons,mi): p.material_index=k; p.use_smooth=k!=1
    m.update(); col('SCAN_swap').objects.link(D.objects.new('SWAP_'+name,m)); print('SWAP',name,len(m.vertices))
melt('冰堆0',.29,.235,.055,61); melt('冰堆1',.23,.17,.050,62,190); melt('冰堆2',.48,.39,.042,63,330); melt('冰堆3',.42,.39,.080,64,420)
s=N('SCANMAT_ROPE'); uvn=s.n('TexCoord').outputs['UV'];
for what,cs,inp in(('Color','sRGB','Base Color'),('Roughness','Non-Color','Roughness')):
    q=s.n('TexImage',image=tex('Rope001',what,cs)); mp=s.n('Mapping'); s.l(uvn,mp.inputs[0]); s.l(mp.outputs[0],q.inputs[0]); s.l(q.outputs[0],s.P[inp])
q=s.n('TexImage',image=tex('Rope001','NormalGL','Non-Color')); s.l(uvn,q.inputs[0]); nm=s.n('NormalMap'); nm.inputs[0].default_value=1; s.l(q.outputs[0],nm.inputs[1]); s.l(nm.outputs[0],s.P['Normal'])
r=random.Random(5); b=bmesh.new(); uv=b.loops.layers.uv.new('UVMap'); R=[]; pts=[]
for i in range(620):
    t=i/620*2*pi*8.6; rr=.145+.035*math.sin(t*.37)+.012*math.sin(t*2.3+1); z=.010+.0135*(t/(2*pi))*.62+.006*math.sin(t*1.7); pts.append(V((rr*math.cos(t)*(1+.10*math.sin(t*.21)),rr*math.sin(t),max(.0088,z))))
e=pts[-1]; pts+=[e+V((.05*k*.4,.03*k*.35,-min(e.z-.0088,.012*k))) for k in range(1,14)]
for i,p in enumerate(pts):
    d=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized(); x=V((0,0,1)).cross(d).normalized(); y=d.cross(x); R.append([b.verts.new(p+(x*math.cos(2*pi*k/10)+y*math.sin(2*pi*k/10))*.0085*(1+.08*math.cos(3*(2*pi*k/10)+i*.9))) for k in range(10)])
for i in range(len(R)-1):
    for k in range(10):
        f=b.faces.new((R[i][k],R[i][(k+1)%10],R[i+1][(k+1)%10],R[i+1][k])); f.smooth=True
        for lp,(a,c) in zip(f.loops,((i,k),(i,k+1),(i+1,k+1),(i+1,k))): lp[uv].uv=(a*.10,c/10*.35)
m=D.meshes.new('SCAN_rope'); b.to_mesh(m); b.free(); m.materials.append(s.m); col('SCAN_rope').objects.link(D.objects.new('SCAN_rope',m))

s=N('SCANMAT_BURLAP'); c=s.img(tex('Fabric061','Color','sRGB'),4); dirt=s.noise(6,6,.65,.8); s.l(s.mix(s.rng(dirt,.40,.66,.05,.88),s.mix(.55,c,(.20,.135,.07)),(.050,.038,.024)),s.P['Base Color']); s.l(s.rng(dirt,.4,.68,.92,.42),s.P['Roughness']); h=s.img(tex('Fabric061','Displacement' if any('Displ' in f for f in os.listdir(AC+'/Fabric061')) else 'Color','Non-Color'),4); s.l(s.bump(h,.5,.0015),s.P['Normal'])
def rag(name,L,W,seed,h=.05):
    n,k=70,50; o=V((seed*3.1,seed*1.7,0)); vs=[];fs=[]
    for i in range(n):
        for j in range(k):
            u,v=i/(n-1)-.5,j/(k-1)-.5; p=V((u*L,v*W,0)); a=noise.noise(p*7+o); c2=noise.noise(p*15+o*2); f=max(0,1-(2*max(abs(u),abs(v)))**4); z=.003+h*(abs(a)**.8*.9+.25*abs(c2))*(.25+.75*f); vs.append((u*L*(.80+.10*a),v*W*(.80+.12*c2),z))
    for i in range(n-1):
        for j in range(k-1): fs.append((i*k+j,(i+1)*k+j,(i+1)*k+j+1,i*k+j+1))
    m=D.meshes.new(name); m.from_pydata(vs,[],fs); m.materials.append(s.m)
    for p in m.polygons: p.use_smooth=True
    ob=D.objects.new(name,m); md=ob.modifiers.new('s','SOLIDIFY'); md.thickness=.0025; md.offset=0; col('SCAN_burlap').objects.link(ob)
rag('SCAN_burlap',.75,.50,1,.075); rag('SCAN_rag',.42,.34,2,.05)

sys.path.insert(0,os.path.join(os.path.dirname(HERE),'lib'))
import look; look.wear(.8,skip=('STEEL','GALV','CHROME'),bevel=0)
for m in D.materials:
    if m.node_tree and not m.node_tree.nodes.get('LOOK'): m.node_tree.nodes.new('ShaderNodeValue').name='LOOK'
for im in list(D.images):
    if not im.users: D.images.remove(im); continue
    if im.source=='FILE': im.name='SCANIMG_'+im.name; im.pack()
for w in list(D.worlds): D.worlds.remove(w)
bpy.ops.outliner.orphans_purge(do_recursive=True)
p=os.path.join(HERE,'market_scans.blend'); bpy.ops.wm.save_as_mainfile(filepath=p,compress=True); print('SAVED',round(os.path.getsize(p)/1e6,1),'MB',len(D.images),'images')
