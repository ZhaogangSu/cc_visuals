"""render script"""
import bpy,sys,math,random; import numpy as np
from mathutils import Vector,Matrix,Euler
stool,out=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; col=s.collection
with bpy.data.libraries.load(stool) as(a,b): b.objects=['painted_wooden_stool']
st=b.objects[0]; col.objects.link(st); st.location=(0,0,0)
h=.026
def inside(x,y):
    if 0<=y<=1.02:
        w=np.interp(y,[0,.45,.72,.80,.98,1.02],[.355,.315,.300,.305,.150,.085])
        if abs(x)<=w: return 1

    ax,ay,bx,by=.25,.885,.80,.60; X=abs(x); L2=(bx-ax)**2+(by-ay)**2; t=((X-ax)*(bx-ax)+(y-ay)*(by-ay))/L2
    if 0<=t<=1:
        d=abs((X-ax)*(by-ay)-(y-ay)*(bx-ax))/math.sqrt(L2)
        if d<=.125-.030*t: return 2
    return 0
gx=np.arange(-34,35); gy=np.arange(0,41); idx={}; P=[]; T=[]
for j in gy:
    for i in gx:
        k=inside(i*h,j*h)
        if k: idx[i,j]=len(P); P.append((i*h,j*h)); T.append(k)
n=len(P); F=[]
for (i,j),a in idx.items():
    q=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
    if all(c in idx for c in q): F.append([idx[c] for c in q])
from collections import Counter
E=Counter(tuple(sorted((f[k],f[(k+1)%4]))) for f in F for k in range(4)); bd={v for e,c in E.items() if c==1 for v in e}
def opening(v):
    x,y=P[v]; return y<h*.6 or (abs(x)<.10 and y>.99) or (abs(x)-.25)*(.55)+(.885-y)*(.285)>.93*(.55**2+.285**2)
V=[(x,y,.012 if i not in bd else .002) for i,(x,y) in enumerate(P)]+[(x,y,-.012 if i not in bd else -.002) for i,(x,y) in enumerate(P)]
faces=[tuple(f) for f in F]+[tuple(n+v for v in reversed(f)) for f in F]
sew=[(v,n+v) for v in bd if not opening(v)]; used={v for f in faces for v in f}
me=bpy.data.meshes.new('COAT_LIN'); me.from_pydata(V,sew,faces); uv=me.uv_layers.new(name='UVMap')
for l in me.loops: v=l.vertex_index; x,y=P[v%n]; uv.data[l.index].uv=(x+.9+(2 if v>=n else 0),y)
at=me.attributes.new('pat','FLOAT_VECTOR','POINT')
for v in range(2*n): at.data[v].vector=(P[v%n][0],P[v%n][1],float(v>=n))
o=bpy.data.objects.new('COAT_LIN',me); col.objects.link(o)
import bmesh
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS'); bm.to_mesh(me); bm.free()

rnd=random.Random(3); M=Matrix.Translation((.03,-.02,.80))@Euler((math.radians(9),math.radians(-13),math.radians(38))).to_matrix().to_4x4()@Matrix.Translation((0,-.62,0));
for v in me.vertices:
    p=v.co.copy(); p.z+=.045*math.sin(p.x*7+1)+.05*math.sin(p.y*6)+.02*math.sin(p.x*17+p.y*13); v.co=M@p
fl=bpy.data.meshes.new('fl'); fl.from_pydata([(-3,-3,0),(3,-3,0),(3,3,0),(-3,3,0)],[],[(0,1,2,3)]); fo=bpy.data.objects.new('fl',fl); col.objects.link(fo)
for q,t in((st,.004),(fo,.006)): m=q.modifiers.new('c','COLLISION'); q.collision.thickness_outer=t; q.collision.cloth_friction=28; q.collision.damping=.6
c=o.modifiers.new('cloth','CLOTH'); S=c.settings; S.quality=5; S.mass=.55; S.air_damping=2.; S.tension_stiffness=22; S.compression_stiffness=14; S.shear_stiffness=8; S.bending_model='ANGULAR'; S.bending_stiffness=3.2; S.bending_damping=.8; S.tension_damping=8; S.compression_damping=8
S.use_sewing_springs=True; S.sewing_force_max=6; S.use_pressure=True; S.uniform_pressure_force=.55; S.pressure_factor=1
C=c.collision_settings; C.collision_quality=2; C.distance_min=.008; C.use_self_collision=True; C.self_distance_min=.006; C.self_friction=12
c.point_cache.frame_end=60; s.frame_end=60
for f in range(1,61): s.frame_set(f); print("F",f,flush=True) if f%10==0 else None
dg=bpy.context.evaluated_depsgraph_get(); ev=o.evaluated_get(dg); m2=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=dg); o.modifiers.clear(); o.data=m2; m2.name='COAT_LIN'
bm=bmesh.new(); bm.from_mesh(m2); bmesh.ops.delete(bm,geom=[e for e in bm.edges if not e.link_faces],context='EDGES'); bmesh.ops.remove_doubles(bm,verts=[v for v in bm.verts if v.is_boundary],dist=.018); bm.to_mesh(m2); bm.free()
z=[v.co.z for v in m2.vertices]; X=[v.co.x for v in m2.vertices]; Y=[v.co.y for v in m2.vertices]; print('coat',len(m2.vertices),'x',min(X),max(X),'y',min(Y),max(Y),'z',min(z),max(z))
bpy.data.objects.remove(fo); bpy.ops.wm.save_as_mainfile(filepath=out,compress=True)
