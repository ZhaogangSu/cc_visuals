
def _bvh(o):
    dg=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(dg);me=e.to_mesh();P=[e.matrix_world@v.co for v in me.vertices];b=BVHTree.FromPolygons(P,[tuple(p.vertices) for p in me.polygons]);e.to_mesh_clear();return b,P
SC.frame_set(1);bpy.context.view_layer.update();BV={}
for o in FLOOR:
    b,P=_bvh(o);BV[o.name]=b;gap=[p.z-ground(p.x,p.y) for p in P[::max(1,len(P)//3000)]];lo=min(gap)
    if not -.006<lo<.004 or o.type!='MESH':print('CHK !! 离地',o.name,'%.1f毫米'%(lo*1000),tuple(round(x,3) for x in o.matrix_world.translation))
print('CHK 落地件数',len(FLOOR))
nm=list(BV);bad=[(a,b,len(BV[a].overlap(BV[b]))) for i,a in enumerate(nm) for b in nm[i+1:] if BV[a].overlap(BV[b])];print('CHK 地上互相穿插',bad)
SC.frame_set(f(T2)+5);bk,_=_bvh(ck);print('CHK 瓶塞停下后碰到',[a for a in nm if a!=ck.name and bk.overlap(BV[a])],'停在',tuple(round(x,3) for x in ck.matrix_world.translation))
SC.frame_set(f(12));bc,_=_bvh(GL);print('CHK 酒杯碰到座机',[o.name for o in D.collections['PHONE'].all_objects if o.type=='MESH' and bc.overlap(_bvh(o)[0])],[o.name for o in(D.objects['灯座瓷'],D.objects['灯座木']) if bc.overlap(_bvh(o)[0])])

sys.path.insert(0,H);import solid as SO
for _m in RUG.modifiers:_m.show_viewport=False
_mv=[CU,ck];ST=SO.Tree(SO.around(skip=[o.name for o in _mv]));dirs=[]
for i in range(900):
    z=1-2*(i+.5)/900;a=i*2.39996;s_=math.sqrt(1-z*z);dirs.append(V((s_*math.cos(a),s_*math.sin(a),z)))
mn=(9,0,'');rows=[]
for fr in range(1,N+1,5):
    SC.frame_set(fr);MV=SO.Tree(_mv) if fr<f(SLUMP+2) else MV;p=cam.matrix_world.translation;best=(9,'')
    for d in dirs:
        for tr in(ST,MV):
            h=tr.cast(p,d,2)
            if h and h[0]<best[0]:best=h[:2]
    rows.append((fr,best))
    if best[0]<mn[0]:mn=(best[0],fr,best[1])
print('CHK 最近的东西 %.3f米 帧%d %s'%mn);print('CHK 净空',' '.join('%d:%.2f%s'%(a,b[0],b[1][:7]) for a,b in rows[::4]))
pp=[];
for fr in range(1,N+1):a=PATH[fr];pp.append(V(a[:3]))
v=[(pp[i+1]-pp[i]).length*30 for i in range(N-1)];ac=[abs(v[i+1]-v[i])*30 for i in range(N-2)];print('CHK 速度 米/秒',[round(v[min(N-2,int(k*30))],2) for k in range(17)],'最大加速度 %.2f'%max(ac))
