"""render script"""
import bpy,bmesh,math,os,sys
import numpy as np
from mathutils import Vector as V, noise, Matrix
from mathutils.bvhtree import BVHTree
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(H,'..','..','lib'));K=6.0
import s05 as S,room05 as R
S.begin('05-01');R.setup(near=(.8,-1.2,.46),detail=False)
def field(x,y):
    """render script"""
    n=lambda s,a:noise.noise(V((x*s,y*s,a)))
    w=.096*(1-.16*max(0,-y/.115)**2);e=((abs(x)/w)**2.4+(abs(y)/.117)**2.3)**(1/2.35)-1
    f=e*.1+.0012*n(60,1)
    def el(cx,cy,a,b,r=0):
        c,s=math.cos(r),math.sin(r);u=(x-cx)*c+(y-cy)*s;v=-(x-cx)*s+(y-cy)*c
        return -(math.sqrt((u/a)**2+(v/b)**2)-1)*min(a,b)
    f=max(f,el(-.037,.030,.021,.0105,.10),el(.037,.030,.021,.0105,-.10),el(0,-.056,.027,.0095))
    f=max(f,min(el(0,-.012,.0175,.018),-(y+.016)+.0),)
    for sx in(-1,1):
        for cy,l in((.058,.030),(-.006,.026),(-.070,.030)):
            u=sx*x-(w-l);f=max(f,min(u*.5,.0002+u*.045-abs(y-cy+.12*u)))
    return f
def face(x,y):
    """render script"""
    g=lambda cx,cy,a,b:math.exp(-((x-cx)/a)**2-((y-cy)/b)**2)
    z=-.030*(abs(x)/.09)**2.3-.012*(max(0,y-.03)/.085)**2-.016*(max(0,-y-.045)/.07)**2
    r=max(0,min(1,(.052-y)/.066)) if y>-.014 else max(0,1-(-.014-y)/.013)
    z+=.021*r*math.exp(-(x/(.0085+.006*r))**2)
    z+=.0045*(g(-.034,.049,.022,.009)+g(.034,.049,.022,.009))-.0050*(g(-.035,.030,.018,.010)+g(.035,.030,.018,.010))
    z+=.0050*(g(-.050,-.006,.022,.022)+g(.050,-.006,.022,.022))+.0045*g(0,-.056,.024,.013)-.0035*g(0,-.076,.022,.007)+.0060*g(0,-.095,.022,.014)
    return z
def sheet(name):
    d=.0023;nx,ny=92,108;bm=bmesh.new();g={}
    for j in range(ny+1):
        for i in range(nx+1):
            x=(i-nx/2+(.5 if j%2 else 0)*0)*d;y=(j-ny/2)*d;g[i,j]=(x,y)
    vs={}
    def vv(k):
        if k not in vs:vs[k]=bm.verts.new((*g[k],0))
        return vs[k]
    for j in range(ny):
        for i in range(nx):
            q=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)];cx=sum(g[k][0] for k in q)/4;cy=sum(g[k][1] for k in q)/4
            if field(cx,cy)<0:bm.faces.new([vv(k) for k in q])
    for _ in range(3):
        for v in bm.verts:
            if v.is_boundary:
                x,y=v.co.x,v.co.y;f=field(x,y);h=4e-4;gx=(field(x+h,y)-field(x-h,y))/2/h;gy=(field(x,y+h)-field(x,y-h))/2/h;L=max(gx*gx+gy*gy,1e-3)
                v.co.x-=max(-d*.4,min(d*.4,f*gx/L));v.co.y-=max(-d*.4,min(d*.4,f*gy/L))
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
    me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free();return me
sc=bpy.context.scene;sc.frame_set(1);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
S0=V((.85,-1.22,.455));C=[];near=lambda p:(p.xy-S0.xy).length<.42 and p.z>.40
for n in('亚麻桌布','茶几面','pr_tray.001','pr_plate','pr_maskbag','pr_cloche.001','FLUTE_glass.002'):
    o=bpy.data.objects[n];me=bpy.data.meshes.new_from_object(o.evaluated_get(dg));me.transform(o.matrix_world);b=bmesh.new();b.from_mesh(me)
    bmesh.ops.delete(b,geom=[v for v in b.verts if not near(v.co)],context='VERTS');b.to_mesh(me);b.free();me.transform(Matrix.Scale(K,4)@Matrix.Translation(-S0));print('## 碰',n,len(me.polygons),flush=True);C.append(me)
for o in list(bpy.data.objects):bpy.data.objects.remove(o)
bv=[]
for me in C:
    o=bpy.data.objects.new('C',me);sc.collection.objects.link(o);o.modifiers.new('c','COLLISION');o.collision.thickness_outer=.006;o.collision.thickness_inner=.05;o.collision.cloth_friction=40;o.collision.damping=.9
    bv.append(BVHTree.FromPolygons([v.co.copy() for v in me.vertices],[p.vertices[:] for p in me.polygons]))

P=[('near',(.900,-1.085,.492),205,(.05,-.03),1.6),('mid',(.965,-1.262,.500),158,(-.04,.10),1.1),('dome',(.900,-1.500,.735),232,(.10,.06),.35)]
M=[]
for i,(n,l,up,t,bend) in enumerate(P):
    me=sheet(n);uv=np.array([v.co[:2] for v in me.vertices],'f4');ed=np.array([-field(v.co.x,v.co.y) for v in me.vertices],'f4');o=bpy.data.objects.new(n,me);sc.collection.objects.link(o)
    for v in me.vertices:
        x,y=v.co.x,v.co.y;q=noise.noise(V((x*26,y*26,i*9)))
        v.co.z=face(x,y)+.0016*noise.noise(V((x*70+y*30,y*22,i*9+4)))*(1+2*max(0,abs(x)/.09-.5))+.0022*q
        v.co.x=x*(.955+.03*q)
    me.transform(Matrix.Scale(K,4)@Matrix.Translation(V(l)-S0)@Matrix.Rotation(math.radians(up-90),4,'Z')@Matrix.Rotation(t[0],4,'X')@Matrix.Rotation(t[1],4,'Y'))
    m=o.modifiers.new('cl','CLOTH');c=m.settings;c.quality=7;c.mass=.10;c.tension_stiffness=c.compression_stiffness=30;c.shear_stiffness=12;c.bending_model='ANGULAR';c.bending_stiffness=bend;c.bending_damping=1.;c.tension_damping=c.compression_damping=15;c.air_damping=3
    k=m.collision_settings;k.collision_quality=3;k.distance_min=.004;k.use_self_collision=False;k.friction=40
    m.point_cache.frame_end=46;M.append((o,uv,ed))
for f in range(1,47):sc.frame_set(f);print('##f',f,flush=True) if f%10==0 else 0
dg=bpy.context.evaluated_depsgraph_get();out={}
for o,uv,ed in M:
    e=o.evaluated_get(dg).data;L=[v.co.copy() for v in e.vertices];h=np.array([min((b.find_nearest(p)[3] or 9) for b in bv)/K for p in L],'f4');co=np.array([(p/K+S0)[:] for p in L],'f4')
    out[o.name+'_v']=co;out[o.name+'_f']=np.array([p.vertices[:] for p in o.data.polygons],'i4');out[o.name+'_uv']=uv;out[o.name+'_e']=ed;out[o.name+'_h']=h
    print('##',o.name,len(co),co.min(0).round(3),co.max(0).round(3),'离桌面',np.percentile(h,[0,25,50,75,95,100]).round(4))
np.savez_compressed(os.path.join(H,'masks.npz'),**out)
