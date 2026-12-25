"""render script"""
import bpy, bmesh, math, random
from mathutils import Vector as V, Matrix, Euler
import s16 as K, text3d as T
def beads_alive(bd,R):
    """render script"""
    import numpy as np
    D=bpy.data; o=D.objects['ROSARY_BEADS']; me=o.data; M=D.objects['ROSARY_ROOT'].matrix_world.inverted()@o.matrix_world; n=len(me.vertices); co=np.empty(n*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); off=np.array(M.translation); C=bd[:,:3]-off
    best=np.zeros(n,int); dist=np.full(n,9.)
    for i,c in enumerate(C):
        d=np.linalg.norm(co-c,axis=1); k=d<dist; best[k]=i; dist[k]=d[k]
    ok=dist<bd[best,3]*1.25; rs=np.random.RandomState(1607); m=len(C); sc=np.clip(rs.normal(.93,.055,m),.78,1.03); ov=rs.normal(0,.035,(m,3)); ton=np.clip(rs.normal(.95,.26,m),.42,1.65); red=rs.normal(0,.10,m)
    s=sc[best][:,None]*(1+ov[best]); new=C[best]+(co-C[best])*s; new[:,2]-=bd[best,3]*(1-sc[best])*.8; co[ok]=new[ok]; me.vertices.foreach_set('co',co.ravel()); me.update()
    a=me.attributes.new('tone','FLOAT_COLOR','POINT'); q=np.ones((n,4)); q[:,0]=np.where(ok,ton[best]*(1+red[best]*.6),1); q[:,1]=np.where(ok,ton[best],1); q[:,2]=np.where(ok,ton[best]*(1-red[best]),1); a.data.foreach_set('color',q.ravel())
    nt=D.materials['S16B_BEAD_WOOD'].node_tree; b=nt.nodes['Principled BSDF']; x=nt.nodes.new('ShaderNodeVectorMath'); x.operation='MULTIPLY'; at=nt.nodes.new('ShaderNodeAttribute'); at.attribute_name='tone'; nt.links.new(at.outputs['Color'],x.inputs[1]); c=b.inputs['Base Color']
    if c.is_linked: nt.links.new(c.links[0].from_socket,x.inputs[0])
    else: x.inputs[0].default_value=c.default_value[:3]
    nt.links.new(x.outputs[0],c)
    bm=bmesh.new(); k_=0
    for i in range(m-1):
        g=np.linalg.norm(C[i+1]-C[i])
        if g<(bd[i,3]+bd[i+1,3])*1.6: p=(C[i]+C[i+1])/2; bmesh.ops.create_icosphere(bm,subdivisions=2,radius=.00125,matrix=Matrix.LocRotScale(V(p)-V((0,0,.0003)),Euler((R.uniform(0,3),R.uniform(0,3),0)),V((1,R.uniform(.75,1),R.uniform(.8,1.1))))); k_+=1
    for f in bm.faces: f.smooth=True
    kn=D.meshes.new('KNOTS_16_07'); bm.to_mesh(kn); bm.free(); cord=D.materials.new('CORD_16_07'); cord.use_nodes=True; p=cord.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value=(.13,.075,.04,1); p.inputs['Roughness'].default_value=.85; kn.materials.append(cord)
    w=D.objects.new('KNOTS_16_07',kn); o.users_collection[0].objects.link(w); w.parent=o.parent; w.matrix_parent_inverse=o.matrix_parent_inverse.copy(); w.matrix_basis=o.matrix_basis.copy(); print('BEADS',m,'varied,',int(ok.sum()),'of',n,'points;',k_,'knots')
def glasses_and_rosary(start_frame):
    D=bpy.data; S=bpy.context.scene
    sn=D.materials.new('SNOW_LID'); sn.use_nodes=True; p=sn.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value=(.95,.97,1,1); p.inputs['Roughness'].default_value=.6
    D.objects['THROW'].hide_render=True
    CR=D.objects['CASKET_ROOT']
    import numpy as np
    from mathutils.bvhtree import BVHTree
    CR=D.objects['CASKET_ROOT']; bpy.context.view_layer.update(); CM=CR.matrix_world.copy(); O=start_frame-292; END=S.frame_end
    LAST=max(420,min(470,END-O)); R=random.Random(1607)
    K.append('props_1607.blend',['ROSARY','GLASSES']); D.objects['ROSARY_ROOT'].parent=CR
    lid=D.objects['LID_FOOT_SHELL']; bm=bmesh.new(); bm.from_object(lid,bpy.context.evaluated_depsgraph_get()); bm.transform(CM.inverted()@lid.matrix_world); bvh=BVHTree.FromBMesh(bm); bm.free()
    def Z(x,y): h=bvh.ray_cast(V((x,y,2)),V((0,0,-1))); return h[0].z if h[0] else -9
    GX=.0015; gx=np.arange(-.30,.3001,GX); gy=np.arange(.50,1.04,GX)
    cs=6; low=np.array([[Z(x,y) for x in gx[::cs]] for y in gy[::cs]]); HF=np.array([np.interp(gx,gx[::cs],r) for r in low]); HF=np.array([np.interp(gy,gy[::cs],HF[:,k]) for k in range(len(gx))]).T
    XX,YY=np.meshgrid(gx,gy); bd=np.array(D.objects['ROSARY_ROOT']['beads']).reshape(-1,4)
    for x,y,z,r in bd:
        q=r*r-(XX-x)**2-(YY-y)**2; HF=np.where(q>0,np.maximum(HF,z+np.sqrt(np.maximum(q,0))),HF)
    def hf(P):
        u=np.clip((P[:,0]-gx[0])/GX,0,len(gx)-1.01); v=np.clip((P[:,1]-gy[0])/GX,0,len(gy)-1.01); i=u.astype(int); j=v.astype(int); a=u-i; b=v-j
        return HF[j,i]*(1-a)*(1-b)+HF[j,i+1]*a*(1-b)+HF[j+1,i]*(1-a)*b+HF[j+1,i+1]*a*b
    GR=D.objects['GLASSES_ROOT']; GR.parent=CR; GR.rotation_mode='XYZ'; yaw=-.30
    def ground(px,py): return Z(px,py)
    g0=V((-.083,.835,0)); g0.z=ground(g0.x,g0.y)-.0002; bk=V((g0.x-math.sin(-yaw)*-.128,g0.y-.128*math.cos(yaw),0)); pitch=math.atan2(ground(bk.x,bk.y)-g0.z,.128)

    CP=[V((-.0335,-.0022,.0002)),V((.0335,-.0022,.0002)),V((-.0648,-.1377,.0002)),V((.0648,-.1377,.0002))]; rimc=[V((sg*.0335+.0252*math.cos(a),-.0025,.0190+.0188*math.sin(a))) for sg in(-1,1) for a in np.linspace(math.pi*1.1,math.pi*1.9,17)]
    roll=0.; pit=-pitch; gap=lambda q:(lambda w:w.z-Z(w.x,w.y))(Matrix.LocRotScale(g0,Euler((pit,roll,yaw)),None)@q)
    for _ in range(12):
        a,b,c,d=(gap(q) for q in CP); roll+=.7*(b-a)/.067; pit+=.7*((c+d)-(a+b))/2/.1355; g0.z-=min(gap(q) for q in rimc)+.0002
    ends=[gap(CP[2]),gap(CP[3])]; print('GLASSES rest: rims',[round(gap(q)*1000,2) for q in CP[:2]],'tips',[round(q*1000,2) for q in ends],'mm; roll',round(math.degrees(roll),2),'pitch',round(math.degrees(pit),2))
    for sg,g_ in zip((-1,1),ends):
        T_=Matrix.Translation(V((0,-.011,.029))); T_=T_@Matrix.Rotation((g_+.0002)/.127,4,'X')@T_.inverted()
        for o in GR.children_recursive:
            if o.name.split('.')[0] in('TEMPLE','TIP','CHAIN_LOOP'):
                c=sum((o.matrix_basis@V(q) for q in o.bound_box),V())/8
                if c.x*sg>0: o.matrix_basis=T_@o.matrix_basis
        k_='tipL' if sg<0 else 'tipR'; GR[k_]=list(T_@V(GR[k_]))
    bpy.context.view_layer.update()

    gold=D.materials['S16B_GLASSES_GOLD']; dark=D.materials.new('SLOT_16_07'); dark.use_nodes=True; dark.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.004,.003,.002,1)
    for sg in(-1,1):
        for kind,loc,rad,dep in(('cyl',(sg*.0655,-.0110,.0320),.00115,.0009),('box',(sg*.0655,-.0110,.03247),.0009,.00015),('ball',(sg*.0088,.0004,.0262),.00085,0)):
            if kind=='cyl': bpy.ops.mesh.primitive_cylinder_add(radius=rad,depth=dep,vertices=24)
            elif kind=='box': bpy.ops.mesh.primitive_cube_add(size=1); bpy.context.object.scale=(.0019,.00035,dep)
            else: bpy.ops.mesh.primitive_uv_sphere_add(radius=rad,segments=16,ring_count=8)
            o=bpy.context.object; o.name='SCREW_16_07'; o.location=(0,0,0); o.parent=GR; o.location=loc; o.data.materials.append(dark if kind=='box' else gold)
            if kind=='box': o.rotation_euler.z=.6*sg
    beads_alive(bd,R)
    LAND=334; ROT=V((pit,roll,yaw))
    def gpose(x):
        t=min(1,max(0,(x-292)/(LAND-292))); e=1-(1-t)**2.6; p=g0+V((-.17,.09,.21))*(1-e); r=ROT+V((.30*(1-e),-.22*(1-e),-.35*(1-e)))
        if x>LAND: k=x-LAND; d=math.exp(-k/5); r=r+V((.012*d*math.sin(k*.9),.010*d*math.sin(k*1.1),0));
        return Matrix.LocRotScale(p,Euler(r),None)
    for x in range(280,372):
        m=gpose(x); GR.location=m.translation; GR.rotation_euler=m.to_euler(); GR.keyframe_insert('location',frame=x+O); GR.keyframe_insert('rotation_euler',frame=x+O)
    for o in GR.children_recursive:
        for x,q in((290,True),(291,False)): o.hide_render=q; o.keyframe_insert('hide_render',frame=x+O)
    tL=V(GR['tipL']); tR=V(GR['tipR'])

    NN=158; SEG=.0046; P=np.zeros((NN,3)); REL=366; mid=NN//2
    def hold(x):
        m=gpose(x); a=m.translation+V((-.035,-.02,.19)); b=V((.060,.765,Z(.06,.765)+.200)); c=V((.082,.800,Z(.08,.80)+.180)); sm=lambda t:(lambda q:q*q*(3-2*q))(min(1,max(0,t)))
        return a.lerp(b,sm((x-318)/30)).lerp(c,sm((x-346)/20))
    m=gpose(286); A=np.array(m@tL); B=np.array(m@tR); Hh=np.array(hold(286))
    for i in range(NN): t=i/mid if i<=mid else (NN-1-i)/(NN-1-mid); P[i]=(A if i<=mid else B)*(1-t)+Hh*t+np.array((0,0,-.05*math.sin(math.pi*t)))
    Q=P.copy(); track={}; sub=10; dt=1/30/sub
    for x in range(262,LAST+1):
        for s_ in range(sub):
            xx=x-1+(s_+1)/sub; m=gpose(max(286,xx)); a=np.array(m@tL); b=np.array(m@tR); h=np.array(hold(max(286,xx)))
            vel=(P-Q)*.994; Q=P.copy(); P=P+vel; P[:,2]-=9.81*dt*dt
            for it in range(26):
                for o_ in(0,1):
                    d=P[o_+1::2]-P[o_:-1:2][:len(P[o_+1::2])]; l=np.linalg.norm(d,axis=1)[:,None]+1e-9; c=d*(1-SEG/l)*.5; n=len(d); P[o_:-1:2][:n]+=c; P[o_+1::2]-=c
                P[0]=a; P[-1]=b
                if xx<REL: P[mid]=h
            g=hf(P)+.0011; low_=P[:,2]<g; P[low_,2]=g[low_]; Q[low_]=P[low_]-(P[low_]-Q[low_])*np.array((.55,.55,.0)); P[0]=a; P[-1]=b
        track[x]=P.copy()
    cu=D.curves.new('CHAIN_16_07','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.00105; cu.bevel_resolution=2; sp=cu.splines.new('POLY'); SUBP=6; M_=(NN-1)*SUBP+1; sp.points.add(M_-1)
    sp.points.foreach_set('radius',[(1.0 if i%SUBP in(0,1,SUBP-1) else .34) if i%2 or 1 else 1 for i in range(M_)])
    cu.materials.append(D.materials['S16B_GLASSES_GOLD']); ch=D.objects.new('CHAIN_16_07',cu); S.collection.objects.link(ch); ch.parent=CR
    fr=list(range(284,LAST+1)); u=np.arange(M_)/SUBP; idx=np.arange(NN); arr=np.array([[np.interp(u,idx,track[x][:,k]) for k in range(3)] for x in fr])
    sp.points.foreach_set('co',np.concatenate([arr[0].T,np.ones((M_,1))],1).ravel())
    sp.points[0].keyframe_insert('co',frame=fr[0]+O); act=cu.animation_data.action; bag=[b for l in act.layers for st_ in l.strips for b in st_.channelbags][0]
    for fc in list(bag.fcurves): bag.fcurves.remove(fc)
    for i in range(M_):
        for k in range(3):
            fc=bag.fcurves.new(f'splines[0].points[{i}].co',index=k); fc.keyframe_points.add(len(fr)); co=np.empty(len(fr)*2); co[0::2]=np.array(fr)+O; co[1::2]=arr[:,k,i]; fc.keyframe_points.foreach_set('co',co); fc.keyframe_points.foreach_set('interpolation',[1]*len(fr)); fc.update()
    for x,q in((290,True),(291,False)): ch.hide_render=q; ch.keyframe_insert('hide_render',frame=x+O)

    lm=D.materials.new('LENS_16_07'); lm.use_nodes=True; nt=lm.node_tree; N=nt.nodes; N.clear(); LK=nt.links.new; nn=lambda t:N.new('ShaderNode'+t)
    o_=nn('OutputMaterial'); tr=nn('BsdfTransparent'); tr.inputs[0].default_value=(.97,.98,.97,1); gs=nn('BsdfGlossy'); gs.inputs['Roughness'].default_value=.02; fz=nn('Fresnel'); fz.inputs[0].default_value=1.5; m1=nn('MixShader'); LK(fz.outputs[0],m1.inputs[0]); LK(tr.outputs[0],m1.inputs[1]); LK(gs.outputs[0],m1.inputs[2])
    fg=nn('BsdfTranslucent'); fg.inputs[0].default_value=(.9,.92,.95,1); fd=nn('BsdfDiffuse'); fd.inputs[0].default_value=(.8,.84,.9,1); ad=nn('MixShader'); ad.inputs[0].default_value=.45; LK(fg.outputs[0],ad.inputs[1]); LK(fd.outputs[0],ad.inputs[2])
    tc=nn('TexCoord'); nz=nn('TexNoise'); nz.inputs['Scale'].default_value=55; nz.inputs['Detail'].default_value=5; LK(tc.outputs['Object'],nz.inputs['Vector']); sx=nn('SeparateXYZ'); LK(tc.outputs['Object'],sx.inputs[0])
    mr=nn('MapRange'); mr.inputs[1].default_value=.38; mr.inputs[2].default_value=.72; LK(nz.outputs[0],mr.inputs[0]); hz=nn('MapRange'); hz.inputs[1].default_value=.038; hz.inputs[2].default_value=.004; hz.inputs[3].default_value=.25; LK(sx.outputs[2],hz.inputs[0])
    fv=nn('Value'); mu=nn('Math'); mu.operation='MULTIPLY'; LK(mr.outputs[0],mu.inputs[0]); LK(hz.outputs[0],mu.inputs[1]); mv=nn('Math'); mv.operation='MULTIPLY'; LK(mu.outputs[0],mv.inputs[0]); LK(fv.outputs[0],mv.inputs[1])
    for x,q in((300,1.0),(345,.85),(450,.38)): fv.outputs[0].default_value=q; fv.outputs[0].keyframe_insert('default_value',frame=x+O)
    m2=nn('MixShader'); LK(mv.outputs[0],m2.inputs[0]); LK(m1.outputs[0],m2.inputs[1]); LK(ad.outputs[0],m2.inputs[2]); LK(m2.outputs[0],o_.inputs[0])
    water=D.materials.get('S16_WATER') or K._water(); dr=[]
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1,segments=16,ring_count=10,location=(0,0,-5)); bead=bpy.context.object; bead.hide_render=True; bead.data.materials.append(water)
    for q in bead.data.polygons: q.use_smooth=True
    for nme,sg in(('LENS_L',-1),('LENS_R',1)):
        o=D.objects[nme]; o.data.materials.clear(); o.data.materials.append(lm)
        for i in range(22):
            an=R.uniform(0,6.28); rr=R.uniform(.05,.86)**.7; x=sg*.0335+.0225*rr*math.cos(an); z=.0195+.0165*rr*math.sin(an); r=R.choice([.0005,.0007,.0009,.0012,.0016])
            w=D.objects.new('DROP_16_07',bead.data); S.collection.objects.link(w); w.parent=GR; w.location=(x,-(x*x)*2.2+.0014,z); w.scale=(r,r*.55,r*R.uniform(1,1.25)); dr.append((w,r,z))
            for a_,q in((290,True),(291,False)): w.hide_render=q; w.keyframe_insert('hide_render',frame=a_+O)
            if r>=.0012 and z>.012:
                s0=R.randint(350,410); z1=max(.0035,z-R.uniform(.010,.022))
                for a_,q in((s0,z),(s0+9,z-(z-z1)*.18),(s0+22,z-(z-z1)*.30),(s0+40,z1)): w.location.z=q; w.keyframe_insert('location',frame=a_+O)
    for i in range(16):
        sg=R.choice((-1,1)); an=R.uniform(.5,2.6); r=R.uniform(.0006,.0013); x=sg*.0335+.0245*math.cos(an); z=.0195+.0178*math.sin(an)
        w=D.objects.new('GRAIN_16_07',bead.data); S.collection.objects.link(w); w.parent=GR; w.location=(x,-(x*x)*2.2,z+.0006); w.scale=(r,r,r*.8); w.material_slots[0].link='OBJECT'; w.material_slots[0].material=sn
        for a_,q in((290,True),(291,False)): w.hide_render=q; w.keyframe_insert('hide_render',frame=a_+O)
    S.frame_set(S.frame_start)
    return {'glasses':GR,'rosary':D.objects['ROSARY_ROOT'],'chain':ch,'target':CM@V((-.008,.765,.602)),'land':LAND+O,'release':REL+O}
