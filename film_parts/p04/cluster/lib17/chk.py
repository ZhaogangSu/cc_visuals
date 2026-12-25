

import bpy,sys,os,math,json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as wc
a=sys.argv[sys.argv.index('--')+1:];tk=a[0];want=a[1] if len(a)>1 else ''
exec(compile(open(tk,encoding='utf8').read(),tk,'exec'),dict(__name__='__main__',__file__=os.path.abspath(tk)))
S=bpy.context.scene;N=S.frame_end;C=S.camera;J=json.load(open(os.path.join(os.path.dirname(tk),'take.json')));P=lambda *x:print('#',*x)
P('frames',N,'take.json',J['frames'],'' if N==J['frames'] else 'BAD: differ')
pos=[];rot=[];
for f in range(1,N+1): S.frame_set(f);m=C.matrix_world;pos.append(m.translation.copy());rot.append(m.to_quaternion())
v=[(pos[i+1]-pos[i]).length*30 for i in range(N-1)];w=[math.degrees(min(rot[i].rotation_difference(rot[i+1]).angle,2*math.pi-rot[i].rotation_difference(rot[i+1]).angle))*30 for i in range(N-1)];ac=[abs(v[i+1]-v[i])*30 for i in range(N-2)]
P('camera speed m/s by second:',' '.join(f'{sum(v[i:i+30])/len(v[i:i+30]):.2f}' for i in range(0,N-1,30)));P('turn deg/s by second:',' '.join(f'{sum(w[i:i+30])/len(w[i:i+30]):.0f}' for i in range(0,N-1,30)))
k=max(range(N-2),key=lambda i:ac[i]);P(f'max accel {ac[k]:.1f} m/s2 at frame {k+1}','BAD jerk' if ac[k]>6 else '');k=max(range(N-1),key=lambda i:w[i]);P(f'max turn {w[k]:.0f} deg/s at frame {k+1}','BAD whip' if w[k]>70 else '')
st=[i//30 for i in range(0,N-30,30) if max(v[i:i+30])<.002 and max(w[i:i+30])<.15];P('seconds where the camera stands dead still:',st or 'none')
fr=[int(x) for x in want.split(',')] if want else [1+round((N-1)*i/11) for i in range(12)]
near={}
for o in S.objects:
    if 'haze' in o.name.lower() or o.hide_render or any(c.hide_render for c in o.users_collection):
        try: o.hide_set(True)
        except Exception: pass
for f in fr:
    S.frame_set(f);dg=bpy.context.evaluated_depsgraph_get();m=C.matrix_world;o=m.translation;fd=C.data.dof.focus_distance;fs=C.data.dof.aperture_fstop;L=C.data.lens
    hits=[];
    vf=C.data.view_frame(scene=S);tr,br,bl,tl=[Vector(x) for x in vf]
    for iy in range(9):
        for ix in range(16):
            u,t=(ix+.5)/16,(iy+.5)/9;d=m.to_3x3()@(tl.lerp(tr,u).lerp(bl.lerp(br,u),t));d.normalize();h,loc,_,_,ob,_=S.ray_cast(dg,o+d*.002,d,distance=200)
            z=(loc-o).dot(m.to_3x3()@Vector((0,0,-1))) if h else None;hits.append((ob.name if h else 'NOTHING',z))
    c={};
    for n,z in hits: c.setdefault(n,[]).append(z)
    top=sorted(c.items(),key=lambda x:-len(x[1]))[:6];zs=[z for _,z in hits if z];mid=[hits[iy*16+ix][1] for iy in(3,4,5) for ix in range(6,10) if hits[iy*16+ix][1]]
    dof=2*fs*.000025*fd*fd/(L/1000)**2 if L else 0;insh=sum(1 for z in zs if abs(z-fd)<dof)/144
    P(f'f{f} {L:.0f}mm f/{fs:.1f} focus {fd:.2f}m sharp zone +-{dof/2:.3f}m, {insh*100:.0f}% of picture sharp; nearest {min(zs) if zs else 0:.2f}m; centre {sorted(mid)[len(mid)//2] if mid else 0:.2f}m |',', '.join(f'{n} {len(q)*100//144}%' for n,q in top),'| BAD focus on nothing' if insh<.03 else '','| BAD lens inside something' if zs and min(zs)<.012 else '')
    for n,z in hits:
        if z and z<1.5: near[n]=min(near.get(n,9),z)
P('near objects (<1.5 m): name, nearest, faces, largest texture')
for n,z in sorted(near.items(),key=lambda x:x[1])[:40]:
    o=bpy.data.objects.get(n)
    if not o or o.type!='MESH': continue
    T=[max(q.image.size[:]) for ms in o.material_slots if ms.material and ms.material.node_tree for q in ms.material.node_tree.nodes if q.type=='TEX_IMAGE' and q.image];F=len(o.data.polygons);P(f'   {n} {z:.2f}m faces {F} texture {max(T) if T else "none"}','COARSE' if F<300 and not T else '')
P('lights on:',', '.join(f'{o.name}={o.data.energy:.0f}W' for o in S.objects if o.type=='LIGHT' and not o.hide_render and o.data.energy>0 and not any(c.hide_render for c in o.users_collection))[:900])
T=sys.modules.get('text3d')
for c in (T.CUES if T else []):
    z=c.get('zh') or '';d=(c['f1']-c['f0'])/30;need=max(1.3,len(z)/6+.6);nxt=min([q['f0'] for q in T.CUES if q['f0']>c['f0']]+[N]);P(f"subtitle {c['f0']/30:.1f}s {c.get('who','narr')} {z[:30]} needs {need:.1f}s has {(nxt-c['f0'])/30:.1f}s",'BAD too short' if (nxt-c['f0'])/30<need else '')
P('objects',len(S.objects),'render-visible faces ~',sum(len(o.data.polygons) for o in S.objects if o.type=='MESH' and not o.hide_render and not any(c.hide_render for c in o.users_collection)))
