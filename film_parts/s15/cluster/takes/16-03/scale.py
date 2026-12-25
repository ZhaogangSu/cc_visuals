
def dress_scale():
    o=sc_; o.data=o.data.copy(); me=o.data
    bm=bmesh.new(); bm.from_mesh(me); st=[i for i,m in enumerate(me.materials) if m and m.name.startswith('不锈钢')]
    ed={e for q in bm.faces if q.material_index in st for e in q.edges}; bmesh.ops.subdivide_edges(bm,edges=list(ed),cuts=9,use_grid_fill=True)
    for v in bm.verts:
        if v.co.z>.155 and any(q.material_index in st for q in v.link_faces):
            for c,r,a in((V((.184,-.06,.217)),.055,.013),(V((.184,.115,.217)),.035,.007),(V((-.05,.164,.217)),.05,.009)):
                k=math.exp(-((v.co-c).length/r)**2); v.co+=V((-c.x*.6 if abs(c.x)>.1 else 0,-c.y*.6 if abs(c.y)>.13 else 0,-.6*.18)).normalized()*a*k
            v.co+=V((noise.noise(v.co*14),noise.noise(v.co*14+V((5,5,5))),noise.noise(v.co*11+V((9,0,0)))))*.0016
    bm.to_mesh(me); bm.free()
    cx,cz=.0,.085; ink=M_('DIAL_INK',(.018,.016,.014),.7); X0=.1362
    def put(ob): S.collection.objects.link(ob); ob.parent=o; return ob
    vs=[];fs=[]
    for k in range(100):
        a=math.pi/2-k/100*2*math.pi; L_=.0085 if k%5==0 else .0045; w=.00055 if k%5==0 else .00028; r1=.0555; e=V((0,math.cos(a),math.sin(a))); g=V((0,-math.sin(a),math.cos(a))); b=len(vs); c=V((X0,cx,cz)); vs+=[c+e*r1+g*w,c+e*r1-g*w,c+e*(r1-L_)-g*w,c+e*(r1-L_)+g*w]; fs.append((b,b+1,b+2,b+3))
    t=add('DIAL_TICKS',vs,fs,ink,o,False)
    def txt(s_,y,z,h):
        cu_=D.curves.new('DIAL_T','FONT'); cu_.body=s_; cu_.size=h; cu_.align_x='CENTER'; cu_.align_y='CENTER'; cu_.font=T.font('NotoSansSC-Bold.otf'); cu_.materials.append(ink); q=put(D.objects.new('DIAL_T',cu_)); q.location=(X0,y,z); q.rotation_euler=(math.pi/2,0,math.pi/2)
    for k in range(10): a=math.pi/2-k/10*2*math.pi; txt(str(k*2),cx+math.cos(a)*.0385,cz+math.sin(a)*.0385,.0135)
    txt('LB',cx,cz-.018,.0105); txt('NO SPRINGS  HONEST WEIGHT'[12:],cx,cz+.0185,.0052)
    gm=M_('DIAL_GLASS_YELLOW',(.95,.80,.48),.08); p=gm.node_tree.nodes['Principled BSDF']; p.inputs['Transmission Weight'].default_value=1; p.inputs['IOR'].default_value=1.46
    vs=[(.1445,cx,cz)];fs=[];n=64
    for r_,x_ in((.03,.1440),(.052,.1424),(.0605,.1398)): vs+=[(x_,cx+r_*math.cos(i/n*6.28319),cz+r_*math.sin(i/n*6.28319)) for i in range(n)]
    fs+=[(0,1+i,1+(i+1)%n) for i in range(n)]
    for a in range(2): fs+=[(1+a*n+i,1+(a+1)*n+i,1+(a+1)*n+(i+1)%n,1+a*n+(i+1)%n) for i in range(n)]
    g=add('DIAL_GLASS',vs,fs,gm,o); s_=g.modifiers.new('s','SOLIDIFY'); s_.thickness=.0016
    dirt_=M_('DIAL_DIRT',(.10,.075,.045),.9); vs=[];fs=[]; r_=random.Random(8)
    for k in range(260): a=r_.uniform(0,6.28); q=.0555-abs(r_.gauss(0,.006)); R_=r_.uniform(.0004,.0016); b=len(vs); vs+=[(X0+.0004,cx+q*math.cos(a)+R_*math.cos(j*1.2566)*r_.uniform(.5,1.3),cz+q*math.sin(a)+R_*math.sin(j*1.2566)*r_.uniform(.5,1.3)) for j in range(5)]; fs.append(tuple(range(b,b+5)))
    add('DIAL_DIRT',vs,fs,dirt_,o,False)
    bpy.context.view_layer.update(); dg_=bpy.context.evaluated_depsgraph_get(); c=o.matrix_world@V((.02,.02,.5)); h=S.ray_cast(dg_,c,V((0,0,-1)))
    if h[0]:
        z=h[1].z; puddle('PAN_WATER',c.x,c.y,z+.0012,.105,.09,.0016,41); caps('PAN_DROPS',[(V((c.x+RD.uniform(-.13,.13),c.y+RD.uniform(-.11,.11),z+.0012)),V((0,0,1)),r,r*.4,1) for r in [RD.choice((.0012,.002,.003)) for _ in range(40)]],WAT)
