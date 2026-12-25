"""render script"""
import bpy,math,os,sys
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import hearse_spec as SP
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
def geo(o,M=None):
    me=o.data;n=len(me.vertices);v=np.empty(n*3,'f');me.vertices.foreach_get('co',v);W=np.array(o.matrix_world if M is None else M);v=v.reshape(-1,3)@W[:3,:3].T+W[:3,3];return v,[tuple(p.vertices) for p in me.polygons]
def tree(L):
    V=[];F=[];own=[];n=0
    for o in L:
        v,f=geo(o)
        if not f:continue
        V.append(v);F+=[tuple(i+n for i in q) for q in f];own+=[o.name]*len(f);n+=len(v)
    V=np.vstack(V);return BVHTree.FromPolygons([Vector(p) for p in V.tolist()],F),V,own,F
SKIP=('water','mud','drop','salt','drip')
def under(r):
    o=[];q=[r]
    while q:x=q.pop();q+=x.children;o+= [x] if x.type=='MESH' and not any(s in x.name.lower() for s in SKIP) else []
    return o
def hits(A,B,top=6):
    """render script"""
    p=A[0].overlap(B[0]);c={}
    for i,j in p:
        k=(A[2][i],B[2][j]);e=c.setdefault(k,[0,None]);e[0]+=1
        if e[1] is None:e[1]=A[1][list(A[3][i])].mean(0).round(3).tolist()
    return dict(sorted(c.items(),key=lambda t:-t[1][0])[:top])
def run(col):
    import hearse_body as HB
    D=bpy.data.objects;up=bpy.context.view_layer.update;up();ms=[o for o in col.all_objects if o.type=='MESH' and not any(s in o.name.lower() for s in SKIP)];res={}
    for o in ms:
        v,_=geo(o)
        if not np.isfinite(v).all():print('!! 坏点',o.name)
    doors={k:under(D[k]) for k in HB.OPEN};base={}
    for k,L in doors.items():
        S_=set(L);rest=tree([o for o in ms if o not in S_ and not o.name.startswith(('CURTAIN','GLASS_WS'))]);e=D[k];r0=e.rotation_euler.z;first=None;allh={}
        for a in np.linspace(0,HB.OPEN[k],36):
            e.rotation_euler.z=r0+math.radians(a);up();h=hits(tree(L),rest)
            for q,(n,p) in h.items():
                if q not in allh:allh[q]=[round(float(a),1),round(float(a),1),n,p]
                allh[q][1]=round(float(a),1);allh[q][2]=max(allh[q][2],n)
        e.rotation_euler.z=r0;up();print(f'—— {k}：{"不碰" if not allh else ""}')
        for q,w in sorted(allh.items(),key=lambda t:-t[1][2])[:14]:print('   ',q[0],'×',q[1],f'{w[0]}°–{w[1]}° 最多 {w[2]} 对面，在',w[3])
        res[k]=allh
    for k in('FL','FR','RL','RR'):
        L=[o for o in under(D['WHEEL_'+k])];S_=set(L);w=np.vstack([geo(o)[0] for o in L]);c=w.mean(0);rest=tree([o for o in ms if o not in S_ and np.linalg.norm(np.array(o.matrix_world.translation)-c)<9 and ((lambda g:(g.min(0)<w.max(0)+.3).all() and (g.max(0)>w.min(0)-.3).all())(geo(o)[0]))]);allh={}
        for st in((-34,-17,0,17,34) if k[0]=='F' else (0,)):
            if k[0]=='F':D['STEER_'+k].rotation_euler.z=math.radians(st)
            if k[0]=='F':up();rest=tree([o for o in ms if o not in S_ and ((lambda g:(g.min(0)<w.max(0)+.3).all() and (g.max(0)>w.min(0)-.3).all())(geo(o)[0]))])
            for rr in(0,20):
                D['WHEEL_'+k].rotation_euler.x=math.radians(rr);up()
                for q,(n,p) in hits(tree(L),rest).items():
                    if 'KNUCKLE' in q[1].upper():continue
                    allh.setdefault(q,[st,n,p])
        if k[0]=='F':D['STEER_'+k].rotation_euler.z=0
        D['WHEEL_'+k].rotation_euler.x=0;up();print(f'—— WHEEL_{k}：{"不刮" if not allh else ""}')
        for q,w_ in allh.items():print('   ',q,w_)

    D['DOOR_REAR'].rotation_euler.z=math.radians(-105);up();T=tree([o for o in ms if not o.name.startswith('CURTAIN')]);bad=set()
    for y1 in np.linspace(-3.4,-.72,24):
        x=.36;z0,z1=.752,1.352;y0=y1-2.13+2.13 if False else y1-0;yy=(y1-2.13,y1) if False else (y0-2.13+0,y0)

        v=[Vector((sx*x,yq,zq)) for sx in(-1,1) for yq in yy for zq in(z0,z1)];f=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)];b=BVHTree.FromPolygons(v,f)
        for i,j in b.overlap(T[0]):bad.add(T[2][j])
    D['DOOR_REAR'].rotation_euler.z=0;up();print('—— 棺材',f'碰到 {bad}' if bad else '推得进去（前端到 y=-.72，尾端 -2.85），尾门关得上');return res
HIDE=('WINDSHIELD','DOOR_GLASS','WIPER_','DOOR_FRAME','DOOR_SEAL','A_PILLAR_SEAL','CURTAIN_SIDE')
def cabin(path):
    """render script"""
    H=[o for o in bpy.data.collections['HERO_hearse'].all_objects if o.type=='MESH' and not any(s in o.name.lower() for s in SKIP)]
    with bpy.data.libraries.load(path) as (a,b):b.collections=['HERO_cabin']
    c=b.collections[0];bpy.context.scene.collection.children.link(c);bpy.context.view_layer.update();C=[o for o in c.all_objects if o.type=='MESH' and len(o.data.polygons) and not o.hide_render];vis=[o for o in C if not o.name.split('.')[0].startswith(HIDE)]
    print('车内物体',len(C),'叠用时留下',len(vis));near=[o for o in H if not o.name.startswith(('TYRE','RIM','HF_','HR_'))];TH=tree(near)
    for o in vis:
        for q,(n,p) in hits(tree([o]),TH,3).items():print('  互穿',q[0],'×',q[1],n,'对面，在',p)
    A=tree(vis+H);own={o.name for o in H};eye=next((o for o in c.all_objects if o.name.startswith('MOUNT_driver_eye')),None);E=eye.matrix_world.translation.copy() if eye else Vector((-.385,.95,1.25));print('驾驶位',tuple(round(v,3) for v in E))
    G=('GLASS_','SEAL_','WINDSHIELD')
    def shoot(E,dirs,out):
        """render script"""
        seen={};leak=[];n=0
        for d in dirs:
            p=E;thru=False;hit=None
            for _ in range(60):
                h=A[0].ray_cast(p,d)
                if h[0] is None:break
                k=A[2][h[2]]
                if k.startswith('GLASS_'):thru=True;p=h[0]+d*.0008;continue
                hit=(k,h[0]);break
            if out and not thru:continue
            n+=1
            if hit is None:
                if not thru:leak.append(d)
                continue
            if thru and not out:continue
            if hit[0] in own:e=seen.setdefault(hit[0],[0,np.full(3,9.),np.full(3,-9.)]);e[0]+=1;v=np.array(hit[1]);e[1]=np.minimum(e[1],v);e[2]=np.maximum(e[2],v)
        return n,seen,leak
    sph=[Vector((math.cos(e)*math.cos(a),math.cos(e)*math.sin(a),math.sin(e))) for e in np.radians(np.arange(-55,88,1.25)) for a in np.radians(np.arange(0,360,1.25))]
    def fan(E,T,w):
        f=(Vector(T)-Vector(E)).normalized();r=f.cross(Vector((0,0,1))).normalized();u=r.cross(f);return [(f+r*x+u*y).normalized() for x in np.linspace(-w,w,170) for y in np.linspace(-w,w,170)]
    V=[('驾驶位往外',E,sph,False),('副驾位往外',Vector((-E.x,E.y,E.z)),sph,False),('后厢中间往外',Vector((0,-1.3,1.45)),sph,False)]+[(n,Vector(e),fan(e,t,w),True) for n,e,t,w in(('右前窗外往里',(2.2,.9,1.45),(.0,.9,1.2),.45),('左前窗外往里',(-2.2,.9,1.45),(0,.9,1.2),.45),('右后门窗外往里',(2.2,-.2,1.5),(0,-.2,1.3),.4),('右长侧窗外往里',(2.6,-1.7,1.5),(0,-1.7,1.35),.5),('风挡外往里',(.5,3.9,1.7),(0,1.0,1.25),.4),('尾窗外往里',(.2,-4.6,1.5),(0,-2,1.35),.3))]
    for nm,E_,dirs,out in V:
        n,seen,leak=shoot(E_,dirs,out);print(f'—— {nm}：{n} 条射线，漏光 {len(leak)} 条',[(round(math.degrees(math.atan2(d.y,d.x))),round(math.degrees(math.asin(d.z)))) for d in leak[::max(1,len(leak)//10)]] if leak else '')
        for k,(q,a,b) in sorted(seen.items(),key=lambda t:-t[1][0])[:12]:print(f'     露出车壳件 {k} {q/n*100:.2f}% 在 {a.round(2)}~{b.round(2)}')
    import hearse_surface as S
    D=[o for o in vis if o.name.startswith('仪表台_上')];v=np.vstack([geo(o)[0] for o in D]);m=np.abs(v[:,0])<.7;v=v[m];z=S.ws_z(v[:,0],v[:,1]);g=(z-v[:,2])*.89;i=g.argmin();print('仪表台上面到风挡外表面最近',round(g[i]*1000),'毫米，在',v[i].round(3),'；台面最高 z',v[:,2].max().round(3),'发动机盖后沿 z',float(S.top(0.,1.895)[0]).__round__(3))
if __name__=='__main__' and '车内' in sys.argv:cabin('/home/user/vrcg/cluster/hero/hearse_cabin.blend')
elif __name__=='__main__':run(bpy.data.collections['HERO_hearse'])
