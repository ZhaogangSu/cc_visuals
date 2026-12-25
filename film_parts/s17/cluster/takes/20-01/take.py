import sys,os; ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../..')); sys.path.insert(0,ROOT+'/cluster/lib')
import bpy,bmesh,math,random,numpy as np; import text3d as T, s20, look, ice; from mathutils import Vector,Matrix,Euler
HERE=ROOT+'/cluster/takes/20-01/'
N,C2,C3=345,46,138; S=s20.begin(N); D=bpy.data; R=random.Random(2001)
exec(D.texts["market_switch"].as_string(),globals()); 场(20,'内')
_显('白大褂铺车',False); _显('空台秤手套',False); _显('坐的空箱',False); _环境((.016,.018,.021),(.004,.0045,.006))
for n in('鱼箱_翁老板坐','鱼箱_Rosalie坐'): D.objects[n].hide_render=True
DX=-.90
link=S.collection.objects.link
def mesh(name,bm,mat=None,smooth=False):
    me=D.meshes.new(name); bm.to_mesh(me); bm.free(); o=D.objects.new(name,me); link(o)
    if mat: me.materials.append(mat)
    if smooth:
        for p in me.polygons: p.use_smooth=True
    return o
def box(name,lo,hi,mat,bev=.004,seg=2,parent=None):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1)
    for v in bm.verts: v.co=Vector([lo[i]+(v.co[i]+.5)*(hi[i]-lo[i]) for i in range(3)])
    if bev: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bev,segments=seg,affect='EDGES')
    o=mesh(name,bm,mat,True); o.parent=parent; return o
def pbr(name,col,rough=.5,metal=0,coat=0,emit=0):
    m=D.materials.new(name); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF'].inputs
    p['Base Color'].default_value=(*col,1); p['Roughness'].default_value=rough; p['Metallic'].default_value=metal; p['Coat Weight'].default_value=coat
    if emit: p['Emission Color'].default_value=(*col,1); p['Emission Strength'].default_value=emit
    return m
def linear(o):
    for fc in T._fc(o):
        for k in fc.keyframe_points: k.interpolation='LINEAR'
def constant(o):
    for fc in T._fc(o):
        for k in fc.keyframe_points: k.interpolation='CONSTANT'
def empty(n,loc,parent=None):
    o=D.objects.new(n,None); link(o); o.location=loc; o.parent=parent; return o
smooth=lambda u:(lambda x:x*x*(3-2*x))(min(1,max(0,u)))

s20.append('props_2001.blend',['CRATE','HERO_casket'])
import hero; hero.fetch(ROOT+'/cluster/sets/props_2001.blend'); hero.local()
for c in D.collections['HERO_casket'].children_recursive:
    if c.name.split('.')[0] in('CASKET_THROW','CASKET_FALSE_BOTTOM','CASKET_MATTRESS','CASKET_INTERIOR','CASKET_CRANK','CASKET_TAG'):
        for o in list(c.all_objects): o.hide_render=o.hide_viewport=True

D.objects['警戒带'].hide_render=True
tm=D.materials['警戒带'].copy(); nt=tm.node_tree; img=next(n for n in nt.nodes if n.type=='TEX_IMAGE'); src=img.inputs[0].links[0].from_socket
g=nt.nodes.new('ShaderNodeNewGeometry'); mp=nt.nodes.new('ShaderNodeVectorMath'); mp.operation='MULTIPLY'; mp.inputs[1].default_value=(-1,1,1); mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='VECTOR'
nt.links.new(src,mp.inputs[0]); nt.links.new(g.outputs['Backfacing'],mx.inputs[0]); nt.links.new(src,mx.inputs[4]); nt.links.new(mp.outputs[0],mx.inputs[5]); nt.links.new(mx.outputs[1],img.inputs[0])
def ribbon(name,keys,waves,u0=0,step=.012,envelope=None,seed=1):
    """render script"""
    P=[]
    n=len(keys)
    for i in range(n-1):
        a=[Vector(keys[max(0,min(n-1,i+k))][0]) for k in(-1,0,1,2)]; wa,wb=Vector(keys[i][1]),Vector(keys[i+1][1]); m=max(2,int((a[2]-a[1]).length/step))
        for j in range(m+(i==n-2)):
            t=j/m; p=.5*((2*a[1])+(a[2]-a[0])*t+(2*a[0]-5*a[1]+4*a[2]-a[3])*t*t+(3*a[1]-a[0]-3*a[2]+a[3])*t**3); P.append((p,wa.lerp(wb,smooth(t))))
    bm=bmesh.new(); uv=bm.loops.layers.uv.new('UVMap'); V=[]; s=0; Ls=[]; Ns=[]
    C=5
    for i,(p,w) in enumerate(P):
        t=(P[min(i+1,len(P)-1)][0]-P[max(i-1,0)][0]).normalized(); w=(w-t*w.dot(t)).normalized(); nn=t.cross(w); s+=(p-P[i-1][0]).length if i else 0
        V.append([bm.verts.new(p+w*(.076*(k/(C-1)-.5))) for k in range(C)]); Ls.append(s); Ns.append(nn)
    for i in range(len(V)-1):
        for k in range(C-1):
            f=bm.faces.new((V[i][k],V[i+1][k],V[i+1][k+1],V[i][k+1])); f.smooth=True
            for l,(ii,kk) in zip(f.loops,((i,k),(i+1,k),(i+1,k+1),(i,k+1))): l[uv].uv=(u0+Ls[ii]*.83,kk/(C-1))
    o=mesh(name,bm,tm); o.shape_key_add(name='b'); env=envelope or (lambda x:math.sin(math.pi*x)**.6 if 0<x<1 else 0); r=random.Random(seed)
    for wi,(a,wl,per) in enumerate(waves):
        ph=r.uniform(0,6.28)
        for q in range(2):
            sk=o.shape_key_add(name=f'w{wi}{q}'); sk.slider_min=-1.5; sk.slider_max=1.5
            for i in range(len(V)):
                x=6.283*Ls[i]/wl; e=env(Ls[i]/s)*a
                for k in range(C):
                    d=e*math.sin(x+(k-2)*.22+q*math.pi/2); sk.data[i*C+k].co=sk.data[i*C+k].co+Ns[i]*d+Vector((0,0,.25*d*math.sin(k)))
            for f in range(0,N+3,2):
                gust=.65+.35*math.sin(f/41+ph)+.25*math.sin(f/17+2*ph); sk.value=(math.cos if q==0 else math.sin)(6.283*f/per+ph)*gust*(1 if q==0 else -1); sk.keyframe_insert('value',frame=f)
    return o
Z=(0,0,1); P1=(-2.35,4.735,.985); P2=(-2.40,7.95,.975); P3=(.04,7.88,.985); P4=(.12+DX,4.665,.995)
pm=D.objects['带子立杆']; pm.data=pm.data.copy()
for v in pm.data.vertices:
    if v.co.x>-.1 and v.co.y<5: v.co.x+=DX
def sag(a,b,d,n=5): return [(tuple(a[i]+(b[i]-a[i])*t for i in(0,1))+(a[2]+(b[2]-a[2])*t-4*d*t*(1-t),),Z) for t in[k/(n-1) for k in range(n)]]
ribbon('tape_front',sag(P1,P4,.10),[(.020,.62,19),(.008,.23,9)],u0=.62,seed=3)
ribbon('tape_left',sag(P2,P1,.13),[(.020,.7,31),(.007,.27,13)],u0=.1,seed=4)
ribbon('tape_back',sag(P3,P2,.12),[(.020,.7,29),(.007,.27,14)],u0=.4,seed=5)
ribbon('tape_right',sag(P4,P3,.12),[(.022,.7,27),(.008,.25,11)],u0=.3,seed=6)
Y=(0,1,0)
ribbon('tape_loose',[((p[0]+DX,*p[1:]),w) for p,w in [((.10,4.655,.985),Z),((.17,4.64,.90),(.75,0,.65)),((.26,4.62,.66),(.95,.1,.25)),((.37,4.60,.43),(.8,.5,.3)),((.50,4.585,.338),(.15,1,.05)),((.565,4.55,.330),Y),((.62,4.525,.335),(0,1,.1)),((.665,4.50,.352),(.05,1,.2)),((.69,4.485,.372),(.1,1,.3))]],
    [(.026,.40,15),(.010,.17,7)],u0=.05,seed=7,envelope=lambda x:(math.sin(math.pi*min(1,x/.68))*1.1 if x<.68 else 1.0*max(0,(x-.86)/.14)))
for i,(x,y) in enumerate(((-2.35,4.75),(-2.38,7.95),(.02,7.85),(.12+DX,4.70))):
    for k in range(2):
        bm=bmesh.new(); uv=bm.loops.layers.uv.new('UVMap'); bmesh.ops.create_cone(bm,segments=28,radius1=.0275+.002*k,radius2=.0262+.002*k,depth=.076,cap_ends=False,matrix=Matrix.Translation((x,y,.985+.012*k))@Euler((.10-.17*k,.06,0)).to_matrix().to_4x4())
        for f in bm.faces:
            for l in f.loops: l[uv].uv=(.0,.03 if l.vert.co.z<.985 else .97)
        mesh('tape_turn',bm,tm,True)

q=D.objects['CRATE_ROOT']; q.location=(.90+DX,4.75,-.1312); q.scale=(.92,1,1)
for m in{m for o in D.collections['CRATE'].objects if o.type=='MESH' for m in o.data.materials}:
    nt=m.node_tree; p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED').inputs; l=p['Base Color'].links[0].from_socket; g=nt.nodes.new('ShaderNodeHueSaturation'); g.inputs['Value'].default_value=.20; g.inputs['Saturation'].default_value=.75; nt.links.new(l,g.inputs['Color']); tc=nt.nodes.new('ShaderNodeTexCoord'); mp_=nt.nodes.new('ShaderNodeMapping'); mp_.inputs['Scale'].default_value=(14,420,420); gr=nt.nodes.new('ShaderNodeTexNoise'); gr.inputs['Scale'].default_value=1; gr.inputs['Detail'].default_value=6
    rm=nt.nodes.new('ShaderNodeMapRange'); rm.inputs[1].default_value=.32; rm.inputs[2].default_value=.62; rm.inputs[3].default_value=.45; rm.inputs[4].default_value=1.2; ml=nt.nodes.new('ShaderNodeVectorMath'); ml.operation='SCALE'; bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.35; bp.inputs['Distance'].default_value=.0004
    nt.links.new(tc.outputs['Object'],mp_.inputs[0]); nt.links.new(mp_.outputs[0],gr.inputs['Vector']); nt.links.new(gr.outputs[0],rm.inputs[0]); nt.links.new(g.outputs[0],ml.inputs[0]); nt.links.new(rm.outputs[0],ml.inputs['Scale']); nt.links.new(ml.outputs[0],p['Base Color']); nt.links.new(gr.outputs[0],bp.inputs['Height'])
    if p['Normal'].links: nt.links.new(p['Normal'].links[0].from_socket,bp.inputs['Normal'])
    nt.links.new(bp.outputs[0],p['Normal']); p['Coat Weight'].default_value=.55; p['Coat Roughness'].default_value=.10

CT=.3225
s20.append('flip_s20.blend',['FLIP']); ph=D.objects['FLIP']; hinge=D.objects['FLIP_HINGE']
def rbox(name,lo,hi,mat,rad,bev,parent):
    """render script"""
    bm=bmesh.new(); V=[]
    for cx,cy,a0 in((hi[0]-rad,hi[1]-rad,0),(lo[0]+rad,hi[1]-rad,90),(lo[0]+rad,lo[1]+rad,180),(hi[0]-rad,lo[1]+rad,270)):
        for k in range(9): a=math.radians(a0+k*90/8); V.append(bm.verts.new((cx+rad*math.cos(a),cy+rad*math.sin(a),lo[2])))
    f=bm.faces.new(V); e=bmesh.ops.extrude_face_region(bm,geom=[f]); top=[v for v in e['geom'] if isinstance(v,bmesh.types.BMVert)]
    for v in top: v.co.z=hi[2]
    bm.normal_update(); bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    if bev: bmesh.ops.bevel(bm,geom=[e for e in bm.edges if e.calc_face_angle(0)>1.2],offset=bev,segments=3,affect='EDGES')
    o=mesh(name,bm,mat,True); o.parent=parent
    m=o.modifiers.new('wn','WEIGHTED_NORMAL'); return o
NA,OFF=94,124
def picture(name,file,emit=0,rough=.5,coat=0):
    m=pbr(name,(1,1,1),rough,0,coat); nt=m.node_tree; b=nt.nodes['Principled BSDF']; im=nt.nodes.new('ShaderNodeTexImage'); im.image=D.images.load(HERE+'tex/'+file,check_existing=True); im.extension='EXTEND'
    nt.links.new(im.outputs[0],b.inputs['Emission Color' if emit else 'Base Color'])
    if emit: b.inputs['Base Color'].default_value=(.004,.005,.007,1); b.inputs['Emission Strength'].default_value=emit
    return m
def quad(name,pts,mat,parent=None):
    bm=bmesh.new(); uv=bm.loops.layers.uv.new('UVMap'); f=bm.faces.new([bm.verts.new(p) for p in pts])
    for l,u in zip(f.loops,((0,0),(1,0),(1,1),(0,1))): l[uv].uv=u
    o=mesh(name,bm,mat); o.parent=parent; return o
def show(o,a,b):
    for fr,h in((a-1,True),(a,False),(b,True)):
        if fr>=1 or h is False: o.hide_render=h; o.keyframe_insert('hide_render',frame=max(1,fr))
    constant(o)
for f,i in [(max(1,NA-30*(9-i)),i) for i in range(9)]+[(NA,9),(OFF,-1)]: ph['screen']=i; ph.keyframe_insert('["screen"]',frame=f)
for f,v in((1,1),(NA-2,1),(NA,.25),(NA+3,1),(NA+16,1),(NA+20,.40),(OFF-2,.36),(OFF,0)): ph['lit']=float(v); ph.keyframe_insert('["lit"]',frame=f)
for fc in T._fc(ph):
    if 'screen' in fc.data_path:
        for k in fc.keyframe_points: k.interpolation='CONSTANT'
ld=D.lights.new('ph_glow','AREA'); ld.size=.04; lo=D.objects.new('ph_glow',ld); link(lo); lo.parent=hinge; lo.location=(0,.045,.004); lo.rotation_euler=(math.pi,0,0); lo.visible_camera=False
for fr,v,c in((1,.030,(.25,.6,1)),(NA-3,.030,(.25,.6,1)),(NA+2,.022,(1,.45,.35)),(NA+20,.008,(1,.45,.35)),(OFF-3,.008,(1,.45,.35)),(OFF,0,(1,.45,.35))): ld.energy=v; ld.color=c; ld.keyframe_insert('energy',frame=fr); ld.keyframe_insert('color',frame=fr)
ph.location=(.958+DX,4.645,CT); ph.rotation_euler=(0,0,.10)

bpy.context.view_layer.update()
from mathutils.bvhtree import BVHTree
vs,ps=[],[]
for n in('CASKET_BODY','CASKET_BEAD','LID_HEAD_SHELL','LID_FOOT_SHELL','LID_HEAD_FLANGE','LID_FOOT_FLANGE'):
    o=D.objects[n]; k=len(vs); vs+=[o.matrix_world@v.co for v in o.data.vertices]; ps+=[[k+i for i in p.vertices] for p in o.data.polygons]
BV=BVHTree.FromPolygons(vs,ps); SEAM=.66+.438
sealm=picture('evidence_seal','seal.png',0,.33,.25); nt=sealm.node_tree; nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=38; nz.inputs['Detail'].default_value=3; bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.35; bp.inputs['Distance'].default_value=.0016; tc=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'],nz.inputs['Vector']); nt.links.new(nz.outputs[0],bp.inputs['Height']); nt.links.new(bp.outputs[0],nt.nodes['Principled BSDF'].inputs['Normal'])
def profile(c,d):
    """render script"""
    Q=[]
    for k in range(-52,63,2):
        a=math.radians(k); w=d*math.cos(a)+Vector((0,0,math.sin(a))); h=BV.ray_cast(c+w*1.2,-w,1.2)
        if h[0]: q=h[0]-c; Q.append((q.dot(d),q.z))
    H=[]
    for q in Q:
        while len(H)>1 and (H[-1][0]-H[-2][0])*(q[1]-H[-2][1])-(H[-1][1]-H[-2][1])*(q[0]-H[-2][0])<0: H.pop()
        H.append(q)
    L=[0]
    for i in range(1,len(H)): L.append(L[-1]+math.dist(H[i],H[i-1]))
    s0=next((L[i]+(L[i+1]-L[i])*(-H[i][1])/(H[i+1][1]-H[i][1]) for i in range(len(H)-1) if H[i][1]<=0<H[i+1][1]),0)
    def at(s_):
        s_=min(max(s_+s0,0),L[-1]); i=max(k for k in range(len(L)-1) if L[k]<=s_+1e-9); u=(s_-L[i])/max(1e-6,L[i+1]-L[i]); return H[i][0]+(H[i+1][0]-H[i][0])*u,H[i][1]+(H[i+1][1]-H[i][1])*u
    return at
def seal(o,d,length,along,skew=0,shift=0,u0=0,wd=.058):
    """render script"""
    d=Vector(d); t=Vector((0,0,1)).cross(d); o=Vector((*o,SEAM)); nl,nw=int(length/.008),6; pr={}; bm=bmesh.new(); uv=bm.loops.layers.uv.new('UVMap'); G=[]
    for i in range(nl+1):
        row=[]
        for j in range(nw+1):
            l=(i/nl-.5)*length; w=(j/nw-.5)*wd; tt,ss=(l-skew*w,w+skew*l) if along else (-w+skew*l,l+shift)
            if along: ss+=shift
            key=round(tt,3)
            if key not in pr: pr[key]=profile(o+t*tt-d*.10,d)
            x,z=pr[key](ss); row.append(bm.verts.new(o+t*tt-d*.10+d*(x+.0014)+Vector((0,0,z+.0006))))
        G.append(row)
    for i in range(nl):
        for j in range(nw):
            f=bm.faces.new((G[i][j],G[i+1][j],G[i+1][j+1],G[i][j+1])); f.smooth=True
            for lo_,(a,b) in zip(f.loops,((i,j),(i+1,j),(i+1,j+1),(i,j+1))): lo_[uv].uv=(u0+a/nl*length/.31,b/nw)
    me_=mesh('evidence_seal',bm,sealm); return me_
sealm.node_tree.nodes['Image Texture'].extension='REPEAT'
ey=5.25; seal((-1.55,ey),(0,-1,0),.42,True,.035,.002); seal((-1.70,ey),(0,-1,0),.27,False,.10,.03,.33); seal((-1.36,ey),(0,-1,0),.25,False,-.07,.01,.1)
sx_=-1.20; seal((sx_,6.30),(1,0,0),.62,True,-.012,.0); seal((sx_,5.72),(1,0,0),.29,False,.08,.03); seal((sx_,6.86),(1,0,0),.29,False,-.05,.02,.4); seal((sx_,6.32),(1,0,0),.27,False,.04,.02,.2)

bk=empty('BOOK',(.822+DX,4.690,CT)); bk.rotation_euler=(0,0,math.radians(7))
def leaf(sg,mat):
    bm=bmesh.new(); uv=bm.loops.layers.uv.new('UVMap'); n=18; W_,H_=.074,.118; top=[]; z=lambda u:.0035+.0072*math.sin(math.pi*min(1,u*1.02))**.55*(1-.45*u)*(1 if sg<0 else .72)
    for i in range(n+1):
        u=i/n; top.append([bm.verts.new((sg*u*W_,(v-.5)*H_,z(u)+(.0035*max(0,u-.75)/.25*max(0,v-.7)/.3 if sg>0 else 0))) for v in(0,.35,.7,.85,1)])
    vv=(0,.35,.7,.85,1)
    for i in range(n):
        for k in range(4):
            q=[(i,k),(i+1,k),(i+1,k+1),(i,k+1)]; f=bm.faces.new([top[a][b] for a,b in(q if sg>0 else q[::-1])]); f.smooth=True
            for l in f.loops:
                a,b=next((a,b) for a in(i,i+1) for b in(k,k+1) if top[a][b] is l.vert); l[uv].uv=(a/n if sg>0 else 1-a/n,vv[b])
    o=mesh('book_page',bm,mat); o.parent=bk
    bm=bmesh.new(); lo_=[bm.verts.new((sg*i/n*W_,-.5*H_,.0014)) for i in range(n+1)]; up=[bm.verts.new((sg*i/n*W_,-.5*H_,z(i/n)-.0002)) for i in range(n+1)]
    for i in range(n): bm.faces.new((lo_[i],lo_[i+1],up[i+1],up[i]))
    a=[bm.verts.new((sg*W_,y*H_,zz)) for y,zz in((-.5,.0014),(.5,.0014),(.5,z(1)-.0002),(-.5,z(1)-.0002))]; bm.faces.new(a); mesh('book_block',bm,paper).parent=bk
paper=pbr('paper_edge',(.62,.57,.46),.9); leaf(1,picture('page_r','page_r.png',0,.75)); leaf(-1,picture('page_l','page_l.png',0,.75))
rbox('book_cover',(-.0785,-.0625,.0),(.0785,.0625,.0014),pbr('book_cover',(.016,.014,.014),.42,0,.2),.006,0,bk)
pen=empty('PEN',(.041,-.028,.0142),bk); pen.rotation_euler=(0,math.radians(1.5),math.radians(24))
def rod(name,x0,x1,r0,r1,mat,parent,seg=24):
    bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=seg,radius1=r0,radius2=r1,depth=x1-x0,matrix=Matrix.Translation(((x0+x1)/2,0,0))@Euler((0,math.pi/2,0)).to_matrix().to_4x4()); o=mesh(name,bm,mat,seg>8); o.parent=parent; return o
clear=pbr('pen_clear',(.85,.90,.95),.08); clear.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value=.9; blue=pbr('pen_blue',(.012,.028,.22),.3)
rod('pen',-.055,.060,.0036,.0036,clear,pen,6); rod('pen',-.054,.055,.0012,.0012,blue,pen); rod('pen',-.066,-.055,.0011,.0033,pbr('pen_brass',(.75,.55,.25),.25,1),pen); rod('pen',.0602,.0665,.0037,.0033,blue,pen)

CX,CY=.90,6.30
cart=empty('CART',(CX,CY,0)); co=D.objects['运鱼推车']; mw=Matrix.Translation(co.location)@co.rotation_euler.to_matrix().to_4x4()
bm=bmesh.new(); bm.from_mesh(co.data); bm.verts.ensure_lookup_table(); seen=set(); kill=[]
for v in bm.verts:
    if v in seen: continue
    st=[v]; isl=[v]; seen.add(v)
    while st:
        for e in st.pop().link_edges:
            for w in e.verts:
                if w not in seen: seen.add(w); st.append(w); isl.append(w)
    if max((mw@w.co).z for w in isl)<.145: kill+=isl
bmesh.ops.delete(bm,geom=kill,context='VERTS'); inv=mw.inverted()
bmesh.ops.bevel(bm,geom=[e for e in bm.edges if e.is_manifold and e.calc_face_angle(0)>1.2 and e.calc_length()>.3],offset=.003,segments=2,affect='EDGES')
me=co.data.copy(); bm.to_mesh(me); bm.free(); co.data=me; co.parent=cart; co.matrix_parent_inverse=Matrix.Translation((-CX,-CY,0))
sst=D.materials['不锈钢'].copy(); P=next(n for n in sst.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); p=P.inputs; p['Coat Weight'].default_value=.5; p['Coat Roughness'].default_value=.06; p['Metallic'].default_value=1
if p['Base Color'].links:
    a_=p['Base Color'].links[0].from_socket; hs=sst.node_tree.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Value'].default_value=.72; sst.node_tree.links.new(a_,hs.inputs['Color']); sst.node_tree.links.new(hs.outputs[0],p['Base Color'])
for l in list(p['Roughness'].links): sst.node_tree.links.remove(l)
p['Roughness'].default_value=.30
for i,m in enumerate(me.materials):
    if m and m.name.startswith('不锈钢'): me.materials[i]=sst
DECK=.7515
rub=pbr('caster_rubber',(.030,.030,.032),.62); zinc=D.materials['镀锌']; hubm=pbr('caster_hub',(.42,.43,.44),.35,1); fleck=pbr('caster_fleck',(.62,.60,.55),.7)
casters=[]
for x,y,a in((.29,-.92,8),(.29,.92,-14),(-.29,-.92,20),(-.29,.92,5)):
    q=empty('CASTER',(x,y,0),cart); q.rotation_euler=(0,0,math.radians(a)); rod('caster_stem',.108,.150,.0125,.0125,zinc,q).rotation_euler=(0,-math.pi/2,0)
    rbox('caster_plate',(-.021,-.024,.108),(.021,.040,.113),zinc,.010,.001,q); ty=.026
    for sx in(-1,1):
        bm=bmesh.new(); v=[bm.verts.new((sx*(.0185+dx),yy,zz)) for dx in(0,.003) for yy,zz in((-.018,.110),(.036,.110),(ty+.012,.046),(ty,.038),(ty-.012,.046))]
        bm.faces.new(v[:5]); bm.faces.new(v[5:][::-1])
        for k in range(5): bm.faces.new((v[k],v[(k+1)%5],v[5+(k+1)%5],v[5+k]))
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces); mesh('caster_cheek',bm,zinc).parent=q
    w=empty('WHEEL',(0,ty,.050),q); prof=((.0,.0125),(.030,.0125),(.0315,.0145),(.046,.0145),(.0492,.011),(.050,.005),(.050,-.005),(.0492,-.011),(.046,-.0145),(.0315,-.0145),(.030,-.0125),(.0,-.0125)); bm=bmesh.new(); ring=[]
    for k in range(40): t=k/40*6.2832; ring.append([bm.verts.new((h,r_*math.cos(t),r_*math.sin(t))) for r_,h in prof[1:-1]])
    for k in range(40):
        for j in range(len(ring[0])-1): f=bm.faces.new((ring[k][j],ring[(k+1)%40][j],ring[(k+1)%40][j+1],ring[k][j+1])); f.material_index=0 if 1<=j<=7 else 1; f.smooth=True
    bm.faces.new([r_[0] for r_ in ring]).material_index=1; bm.faces.new([r_[-1] for r_ in ring][::-1]).material_index=1; bmesh.ops.recalc_face_normals(bm,faces=bm.faces); o=mesh('caster_wheel',bm,rub); o.data.materials.append(hubm); o.parent=w
    rod('caster_bolt',-.0225,.0225,.006,.006,zinc,w,6)
    for k in range(3): o=box('caster_fleck',(.0140,.018,-.004),(.0150,.026,.004),rub if k else fleck,0,1,w); o.rotation_euler=(k*2.1,0,0)
    casters.append((q,w,a))

fm=D.materials.new('water_film'); fm.use_nodes=True; nt=fm.node_tree; nt.nodes.clear(); A=nt.nodes.new; lk=nt.links.new
out=A('ShaderNodeOutputMaterial'); mi=A('ShaderNodeMixShader'); tr=A('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.80,.83,.84,1); gl=A('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.015; gl.inputs['Color'].default_value=(.85,.9,.92,1); nz=A('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=5; nz.inputs['Detail'].default_value=5; mr=A('ShaderNodeMapRange'); mr.inputs[1].default_value=.49; mr.inputs[2].default_value=.53; mr.inputs[4].default_value=1; fr_=A('ShaderNodeFresnel'); fr_.inputs[0].default_value=1.5; mt=A('ShaderNodeMath'); mt.operation='MULTIPLY'; cl=A('ShaderNodeBsdfTransparent'); mj=A('ShaderNodeMixShader')
tc=A('ShaderNodeTexCoord'); lk(tc.outputs['Object'],nz.inputs['Vector']); lk(nz.outputs[0],mr.inputs[0]); lk(fr_.outputs[0],mi.inputs[0]); lk(tr.outputs[0],mi.inputs[1]); lk(gl.outputs[0],mi.inputs[2]); lk(mr.outputs[0],mj.inputs[0]); lk(cl.outputs[0],mj.inputs[1]); lk(mi.outputs[0],mj.inputs[2]); lk(mj.outputs[0],out.inputs[0])
quad('water',((-.33,-1.0,DECK+.0012),(.352,-1.0,DECK+.0012),(.352,1.0,DECK+.0012),(-.33,1.0,DECK+.0012)),fm,cart)

icem=pbr('ice_bed',(.55,.64,.69),.30,0,.5); bit=pbr('ice_bit',(.66,.76,.81),.10,0,.3); q=bit.node_tree.nodes['Principled BSDF'].inputs; q['Transmission Weight'].default_value=.45; q['IOR'].default_value=1.31
def chunk(bm,c,s,r):
    ret=bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1); M=Matrix.Translation(c)@Euler([r.uniform(0,6.28) for _ in range(3)]).to_matrix().to_4x4()@Matrix.Diagonal((s*r.uniform(.5,1.1),s*r.uniform(.6,1.3),s*r.uniform(.35,.8),1))
    for v in ret['verts']: v.co=M@(v.co*r.uniform(.72,1.12))
def rel(o,p):
    o.parent=p; return o
rel(ice.region((.64,1.96),.046,loc=(.015,0,DECK),seed=11,melt=.75,tris=260000,edge=.05,shape=lambda x,y:np.where(y>-.10,.42,.62+.38*np.clip((-.10-y)/.25,0,1))),cart)
CR=(.90+DX,4.75)
ice.region((.62,.17),.040,loc=(CR[0]-.12,4.905,CT),seed=21,melt=.7,tris=120000,size=(.006,.028)); ice.region((.20,.30),.034,loc=(CR[0]-.355,4.70,CT),seed=22,melt=.7,tris=60000,size=(.006,.026))
ice.scatter([(R.uniform(-.28,.16),R.uniform(4.53,4.84),CT+.0005) for k in range(90)],size=(.0015,.006),seed=23)
ice.region((1.5,.8),.05,loc=(CR[0]-.1,5.35,0),seed=24,melt=.8,tris=60000)
bead=pbr('water_bead',(.95,.98,1),.0); q=bead.node_tree.nodes['Principled BSDF'].inputs; q['Transmission Weight'].default_value=1; q['IOR'].default_value=1.33
def beads(name,n,spot,z,parent=None):
    bm=bmesh.new()
    for k in range(n):
        x,y=spot(); q=.0009+.0032*R.random()**3; bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1,matrix=Matrix.Translation((x,y,z+q*.12))@Matrix.Diagonal((q*R.uniform(.85,1.3),q,q*.55,1)))
    mesh(name,bm,bead,True).parent=parent
def on_crate():
    while True:
        x,y=R.uniform(-.44,.46),R.uniform(4.515,4.985)
        if not(-.165<x<.01 and 4.62<y<4.76) and not(.03<x<.085 and 4.60<y<4.70): return x,y
beads('crate_beads',620,on_crate,CT); quad('crate_water',((-.45,4.515,CT+.0006),(.47,4.515,CT+.0006),(.47,4.985,CT+.0006),(-.45,4.985,CT+.0006)),fm)
beads('steel_beads',900,lambda:(R.uniform(-.30,.35),R.uniform(-1,1)),DECK+.0008,cart)
sc=pbr('fish_scale',(.62,.66,.70),.16,.55,.8); bm=bmesh.new()
for k in range(420):
    cx_,cy_=R.choice(((.10,-.35),(.18,.25),(-.05,.45),(.20,-.72))); x,y=max(-.32,min(.35,R.gauss(cx_,.10))),max(-.99,min(.99,R.gauss(cy_,.20))); bmesh.ops.create_circle(bm,cap_ends=True,segments=9,radius=R.uniform(.0018,.0042),matrix=Matrix.Translation((x,y,DECK+.0024+R.uniform(0,.0012)))@Euler((R.uniform(-.25,.25),R.uniform(-.25,.25),R.uniform(0,6))).to_matrix().to_4x4())
mesh('fish_scales',bm,sc).parent=cart

tag=empty('TAG',(.366,-.70,.742),cart); tm_=picture('fish_tag','tag.png',0,.42,.5); quad('fish_tag',((.004,-.095,-.146),(.004,.095,-.146),(.004,.095,-.030),(.004,-.095,-.030)),tm_,tag); quad('fish_tag_back',((.0025,-.0955,-.1465),(.0025,.0955,-.1465),(.0025,.0955,-.0295),(.0025,-.0955,-.0295)),pbr('tag_edge',(.70,.62,.30),.5),tag)
for y in(-.075,.075): o=rod('tag_wire',0,.036,.0009,.0009,zinc,tag,8); o.rotation_euler=(0,math.radians(82),0); o.location=(0,y,.002)

s20.append('coat_s20.blend',['COAT19']); coat=D.objects['黑大衣_cart']; coat.location=(CX,CY,0)
def breeze(root,keys):
    for o in root.children_recursive:
        m=o.modifiers.get('风')
        if not m: continue
        i=getattr(m.properties.inputs,next(q.identifier for q in m.node_group.interface.items_tree if q.name=='风'))
        for f,v in keys: i.value=v; i.keyframe_insert('value',frame=f)
breeze(coat,((C3-20,.15),(C3+60,.35),(C3+120,.2),(N,.45)))
r=random.Random(5)
def osc(t,per,dec): return math.exp(-t/dec)*math.sin(6.2832*t/per) if t>0 else 0
W0=262
for i,(q,w,a) in enumerate(casters):
    if i!=1: continue
    for f in [1]+list(range(W0,N+2)):
        t=f-W0; k=34*smooth(t/38)+2.2*osc(t-38,16,12); q.rotation_euler=(0,0,math.radians(a+k)); q.keyframe_insert('rotation_euler',frame=f); w.rotation_euler=(-math.radians(k)*.026/.050,0,0); w.keyframe_insert('rotation_euler',frame=f)
for f in range(1,N+2,2): tag.rotation_euler=(math.radians(1.2*math.sin(f/13)),math.radians(-max(0,2.2+1.6*math.sin(f/19))),0); tag.keyframe_insert('rotation_euler',frame=f)

wat=pbr('water',(.9,.95,.97),.02); P=wat.node_tree.nodes['Principled BSDF'].inputs; P['Transmission Weight'].default_value=1; P['IOR'].default_value=1.33
bm=bmesh.new(); bm.faces.new([bm.verts.new((1.27+(.20+.05*math.sin(3*t+1)+.03*math.sin(7*t))*math.cos(t),6.22+(.95+.10*math.sin(4*t)+.06*math.sin(9*t+2))*math.sin(t),.0022)) for t in[k/140*6.2832 for k in range(140)]])
pdm=fm.copy(); nt=pdm.node_tree; q=next(n for n in nt.nodes if n.type=='MAP_RANGE'); q.inputs[1].default_value=.36; q.inputs[2].default_value=.40; next(n for n in nt.nodes if n.type=='BSDF_TRANSPARENT').inputs[0].default_value=(.9,.92,.93,1); mesh('puddle',bm,pdm)
DR=[]
for x0,y,z0,per,ph0 in((.364,-.52,DECK-.022,37,3),(.364,-.12,DECK-.022,23,11),(.42,.945,.250,41,38),(.362,.03,.186,31,22),(.364,-.88,DECK-.022,53,30)):
    f0=C3+ph0; DR.append([])
    while f0<N:
        cx_,cy_=CX+x0,CY+y; bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=2,radius=.0052); o=mesh('drip',bm,wat,True)
        for f,sz,z in((f0-14,0,z0),(f0-13,.25,z0),(f0-1,1,z0-.004)): o.scale=(sz*.8,sz*.8,sz*1.25); o.location=(cx_,cy_,z); o.keyframe_insert('scale',frame=f); o.keyframe_insert('location',frame=f)
        for t in range(0,13):
            z=z0-.004-.5*9.81/900*t*t
            if z<.004: break
            o.location=(cx_,cy_,z); o.scale=(.72,.72,1.5); o.keyframe_insert('location',frame=f0+t); o.keyframe_insert('scale',frame=f0+t)
        o.scale=(0,0,0); o.keyframe_insert('scale',frame=f0+t); o.location=(cx_,cy_,.004); o.keyframe_insert('location',frame=f0+t); linear(o)
        DR[-1].append(f0+t)
        for w_ in(0,5):
            bpy_ring=bmesh.new(); V=[[bpy_ring.verts.new(((1+.07*a)*math.cos(k/40*6.2832),(1+.07*a)*math.sin(k/40*6.2832),h)) for a,h in((-1,0),(0,1),(1,0))] for k in range(40)]
            for k in range(40):
                for a in(0,1): bpy_ring.faces.new((V[k][a],V[(k+1)%40][a],V[(k+1)%40][a+1],V[k][a+1]))
            o=mesh('ring',bpy_ring,wat,True); o.location=(cx_,cy_,.0024); b_=f0+t+w_
            for f,sr,sh in((b_-1,0,0),(b_,.006,.0035),(b_+7,.045,.0016),(b_+20,.095,0)): o.scale=(sr,sr,sh); o.keyframe_insert('scale',frame=f)
        f0+=per+r.choice((-3,0,2,5))

KEEP={'大棚','棺材台','运鱼推车','警戒带','码箱','地上东西','灯光'}
def walk(c,keep):
    for k in c.children:
        if k.name.startswith(('HERO_','CASKET','COAT','CRATE','FLIP','LOOK','ICE')): continue
        q=keep or k.name in KEEP
        if not q: k.hide_render=True
        else: walk(k,q)
walk(S.collection,False)
bpy.context.view_layer.update()
for n in('码箱','地上东西'):
    for o in [x for x in D.collections[n].all_objects if x]:
        p=o.matrix_world@(sum((Vector(b) for b in o.bound_box),Vector())/8) if o.type=='MESH' else o.matrix_world.translation
        if not(-5<p.x<5 and 3<p.y<(30 if n=='码箱' else 12)): o.hide_render=True
for o in S.objects:
    if o.name.startswith(('S16_','LOOK_BULB','LOOK_LITTER')): o.hide_render=True
for m in D.materials:
    if m.name.startswith(('灯管','灯箱')) and m.node_tree:
        nt=m.node_tree; o_=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'); k=nt.nodes.new('ShaderNodeBsdfDiffuse'); k.inputs[0].default_value=(.05,.05,.05,1); nt.links.new(k.outputs[0],o_.inputs[0])

for o in S.objects:
    if o.type=='LIGHT' and o.name not in('ph_glow','鱼台暖灯'): o.hide_render=True
D.objects['鱼台暖灯'].hide_render=False; D.objects['鱼台暖灯'].data.energy=26
def lamp(name,at,to,w,size,col=(.78,.92,1),spread=150):
    ld=D.lights.new(name,'AREA'); ld.shape='RECTANGLE'; ld.size,ld.size_y=size; ld.energy=w; ld.color=col; ld.spread=math.radians(spread); lo=D.objects.new(name,ld); link(lo); lo.location=at; lo.rotation_euler=(Vector(to)-Vector(at)).to_track_quat('-Z','X').to_euler(); lo.visible_camera=False; return lo
lamp('KEY_lid_edge',(-.70,8.30,1.72),(-1.52,5.55,1.20),34,(.60,.07),spread=70)
lamp('KEY_seal',(-2.95,4.60,1.62),(-1.50,5.25,1.09),7,(.20,.06),spread=60)
lamp('KEY_crate',(-.62,5.95,.98),(.0,4.72,.33),2.6,(.30,.05),spread=90)
kc=[lamp('KEY_cart',(-.55,8.35,1.95),(1.15,6.75,.70),40,(.90,.06),spread=80),lamp('RIM_cart',(.10,4.70,1.55),(1.1,6.3,.70),7,(.30,.05),(1,.70,.40),spread=80)]
for lo in kc:
    lo.hide_render=True; lo.keyframe_insert('hide_render',frame=1); lo.hide_render=False; lo.keyframe_insert('hide_render',frame=C3); constant(lo)
r=random.Random(9)
for k in range(19):
    c=((.75,.92,1),(1,.62,.28),(.85,.97,1),(1,.72,.40))[k%4] if k!=5 else (1,.03,.02); y=r.uniform(19,42); bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=2,radius=r.uniform(.035,.07)); mesh('far_lamp',bm,pbr(f'far_lamp{k}',c,.5,0,0,r.uniform(14,42))).location=(r.uniform(-.40,.30)*y,y,r.uniform(.8,3.2))

for k in range(16):
    c=((.75,.92,1),(1,.62,.28),(.85,.97,1),(1,.72,.40))[k%4]; x=-r.uniform(8,14); bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=2,radius=r.uniform(.018,.034)); mesh('far_lamp',bm,pbr(f'far_lampW{k}',c,.5,0,0,r.uniform(10,30))).location=(x,6.8+(x-3)*r.uniform(-.42,.42),r.uniform(1.0,3.0))

heavy=[o for o in S.objects if o.type in('MESH','CURVES') and not o.hide_viewport]
for o in heavy: o.hide_viewport=True
def shot(name,f0,f1,keys,focus,depth,seed):
    c=s20.camera(name,lens=50,fstop=2.8); s20.fly(c,keys,N,shake=.0014,rot=.04,seed=seed); S.timeline_markers.new(name,frame=f0).camera=c; S.camera=c
    look.camera(c,focus=focus,depth=depth,frames=(max(1,f0-2),min(N,f1+2))); return c
seal_pt=(-1.50,5.235,1.10); pp=(.054,4.690,.360)
look.wear(.6,only=['caster_plate','caster_hub','tag_edge'])
look.haze(.005,box=((-7,2.2,0),(5,15,4.2)))
c1=shot('CAM_casket',1,C2-1,[(-6,(-1.06,4.10,.985),(-1.44,5.50,1.060),44),(20,(-1.12,4.14,1.000),(-1.47,5.50,1.060),44),(C2+4,(-1.18,4.18,1.015),(-1.49,5.50,1.060),44)],[(1,seal_pt)],.30,21)
c2=shot('CAM_phone',C2,C3-1,[(C2-6,(-.030,4.200,.640),(-.004,4.692,.352),58),(90,(-.012,4.255,.585),(.008,4.694,.352),60),(C3+6,(.006,4.290,.550),(.016,4.694,.352),62)],[(1,pp)],.17,22)
c3=shot('CAM_cart',C3,N,[(C3-6,(2.05,6.52,1.16),(1.02,7.14,.83),58),(C3+30,(2.16,6.45,1.12),(1.05,7.08,.80),56),(215,(2.62,6.28,.86),(1.10,6.86,.58),48),(265,(2.92,6.24,.66),(1.12,6.82,.42),44),(305,(2.98,6.28,.60),(1.12,6.84,.36),44),(N+6,(2.94,6.33,.58),(1.12,6.87,.36),45)],[(C3,(1.16,7.05,.84)),(170,(1.18,7.02,.82)),(225,(1.28,6.95,.60)),(265,(1.30,7.20,.20)),(N,(1.28,7.20,.15))],.26,23)
S.camera=c1
for o in heavy: o.hide_viewport=False

T.narr('Richie 打了11个电话，天亮以前买不到一口棺材。',25,148)
T.speak('Richie','我好不容易把他找回来了，难道要用运鱼的推车把他推进教堂？',en="I found him, and now I'm gonna bring him to church on a fish cart?",start=163,dur=156,loc=(0,0,0)).leave(319)
S.frame_set(1)
if os.environ.get('FILM_SUBS')=='1':
    import json; json.dump(DR,open(HERE+'drips.json','w'))
T.finish(c1)
