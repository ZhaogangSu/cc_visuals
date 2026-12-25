"""render script"""
import bpy,math
from mathutils import Vector as V
from bpy_extras.object_utils import world_to_camera_view as wv
import builtins,functools;print=functools.partial(builtins.print,flush=True);g=globals();S=bpy.context.scene;C=S.camera;O=bpy.data.objects
def vis(p,names,f):
    dg=bpy.context.evaluated_depsgraph_get();a=C.matrix_world.translation;d=V(p)-a;L=d.length;d.normalize();q=a.copy();s=''
    for _ in range(12):
        hit,loc,n,i,o,m=S.ray_cast(dg,q,d,distance=L-(q-a).length)
        if not hit: return '通'
        if o.hide_render or o.name.startswith(('LOOK','S22','浮灰','TXT')) : q=loc+d*.0005;continue
        if any(o.name.startswith(k) for k in names) or (loc-V(p)).length<.02: return '通'
        return '挡:%s@%.2f'%(o.name,(loc-a).length)
def H(n): o=O.get(n);return o and [o,*o.children_recursive]
def box(n):
    P=[wv(S,C,o.matrix_world@V(c)) for o in H(n) if o.type in('MESH','CURVE') for c in o.bound_box];P=[p for p in P if p.z>0]
    return [round(x,2) for x in(min(p.x for p in P),max(p.x for p in P),min(p.y for p in P),max(p.y for p in P))] if P else None
import sys
T_=[(1,'tablet_screen'),(75,'tablet_screen'),(149,'tablet_screen'),(150,'STOOL_SEAT'),(200,'STOOL_SEAT'),(245,'stool_screw'),(289,'STOOL_WEAR'),(290,'TISSUE_BOX'),(335,'TISSUE_2'),(335,'TISSUE_1'),(370,'TISSUE_2'),(370,'TISSUE_1'),(419,'TISSUE_BOX'),(420,'卧室门'),(450,'TISSUE_3'),(570,'TISSUE_3')]
for f,n in T_:
    if not O.get(n): print('##',f,'没有',n);continue
    S.frame_set(f);P=[o.matrix_world@V(c) for o in H(n) if o.type in('MESH','CURVE') for c in o.bound_box];c=sum(P,V())/len(P);print('##',f,n,'框',box(n),'距',round((c-C.matrix_world.translation).length,2),vis(c,[n],f))
for f in(1,75,149):
    S.frame_set(f);p=wv(S,C,g['DOT']) if 'DOT' in g else None
    d=O['tablet_screen'].matrix_world@V((.0225,-.009,.0055));p=wv(S,C,d);print('## 蓝点',f,[round(x,2) for x in p],vis(d,['IPAD','pr_d'],f))
for o in O:
    pass
dg=bpy.context.evaluated_depsgraph_get()
for f in(1,149,200,289,335,419,450,570):
    S.frame_set(f);dg=bpy.context.evaluated_depsgraph_get();M=C.matrix_world;w=18/C.data.lens;R={}
    for i in range(-3,4):
        for j in range(-2,3):
            d=(M.to_3x3()@V((w*i/3.2,w*9/16*j/2.2,-1))).normalized();q=M.translation.copy()
            for _ in range(8):
                h,loc,n,ix,o,m=S.ray_cast(dg,q,d)
                if not h or not(o.hide_render or o.name.startswith(('LOOK','S22','浮灰'))): break
                q=loc+d*.0005
            k=o.name if h else '天';z=(loc-M.translation).length if h else 99;R.setdefault(k,[0,99]);R[k][0]+=1;R[k][1]=min(R[k][1],round(z,2))
    print('## 看见',f,sorted(((v[0],k,v[1]) for k,v in R.items()),reverse=True)[:12])
import text3d as T
_F={fc.array_index:fc for fc in T._fc(C) if fc.data_path=='location'};PO=[V([_F[i].evaluate(f) for i in range(3)]) for f in range(0,571)];mx=[(round((PO[f]-PO[f-1]).length*30,3),f) for f in range(2,571) if f not in(150,290,420)]
for a,b in((1,149),(151,289),(291,419),(421,570)): q=[v for v in mx if a<=v[1]<=b];print('## 速度 米/秒 段',a,'最快',max(q),'最慢',min(q),'头',q[0],'尾',q[-1])
for n in('KIT_table_root','KIT_bucket_root','tablet_root','pr_coffee.004','pr_napkin','STOOL','TISSUE_1','TISSUE_2','TISSUE_3','卧室门'):
    if O.get(n):
        P=[o.matrix_world@V(c) for o in H(n) if o.type in('MESH','CURVE') for c in o.bound_box];print('## 盒',n,[round(min(p[i] for p in P),3) for i in range(3)],[round(max(p[i] for p in P),3) for i in range(3)])
import s22_light as G
from mathutils.bvhtree import BVHTree as BT
def tris(ns):
    vs=[];fs=[];dg=bpy.context.evaluated_depsgraph_get()
    for o in ns:
        e=o.evaluated_get(dg);m=e.to_mesh();b=len(vs);vs+=[e.matrix_world@v.co for v in m.vertices];fs+=[[b+i for i in p.vertices] for p in m.polygons];e.to_mesh_clear()
    return vs,fs
bpy.context.scene.frame_set(40)
bk=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and any(c.name=='KIT_bucket' for c in o.users_collection)];tb=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and o.name.startswith('tablet_')]
A=BT.FromPolygons(*tris(bk));tv,tf=tris(tb);B=BT.FromPolygons(tv,tf);zs=[v.z for v in tv]
print('## 平板对桶 最近',min((A.find_nearest(v)[3] or 9) for v in tv),'相交',len(A.overlap(B)),'z',min(zs),max(zs),'件',[o.name for o in bk])
for q in(o for o in bpy.data.objects if o.name in('pr_coffee.004','pr_cup.006')): print('##',q.name,q.matrix_world.translation[:])
T3=O['TISSUE_3'].location.copy();T3.z=0;SB=(lambda r:r.location-V((-.108*math.sin(r.rotation_euler.z),.108*math.cos(r.rotation_euler.z),0)))(O['tablet_root']);NA=math.radians(45)
FLn=lambda a,b:V((SB.x+math.cos(NA-math.pi/2)*a+math.cos(NA)*b,SB.y+math.sin(NA-math.pi/2)*a+math.sin(NA)*b,.7505))
for nm,f,p,n in(('杯子朝屏幕',10,FLn(.09,-.045)+V((0,0,.05)),(-.7,.7,.2)),('桌面',10,FLn(.2,.1)+V((0,0,.002)),(0,0,1)),('杯子背窗沿',10,FLn(.125,-.045)+V((-.036,-.02,.05)),(-1,-.3,.3)),('凳面后沿',200,(-1.86,.11,.632),(-.3,.3,.9)),('凳面前沿',200,(-1.60,.03,.612),(.6,0,.8)),('螺杆背光侧',250,(-1.757,.062,.45),(-.7,.7,0)),('螺杆朝镜头',250,(-1.733,.05,.45),(1,0,0)),('纸巾1顶',330,(1.1,3.155,.845),(0,0,1)),('纸巾2灯侧',330,(1.355,3.115,.82),(-1,0,.3)),('纸巾2镜侧',330,(1.41,3.07,.82),(.3,-1,.3)),('纸巾3光侧',470,T3+V((.04,.017,.025)),(.9,.4,.2)),('纸巾3顶',470,T3+V((0,0,.048)),(0,0,1)),('纸巾3镜侧',470,T3+V((-.02,-.04,.02)),(-.4,-.9,.1)),('纸巾3镜侧末',565,T3+V((-.02,-.04,.02)),(-.4,-.9,.1)),('纸巾3前面地',470,T3+V((-.12,-.05,.004)),(0,0,1))):
    try: m=G.measure(V(p),V(n).normalized(),frame=f,rays=30);print('## 点',nm,f,{k:(round(v,3) if isinstance(v,float) else v) for k,v in m.items()})
    except Exception as e: print('## 点',nm,e)
try: G.report(C,[40,200,250,340,470,565],nx=5,ny=3,rays=10)
except Exception as e: print('## report',e)
