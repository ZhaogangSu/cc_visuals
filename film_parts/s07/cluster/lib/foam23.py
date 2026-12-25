"""render script"""
from s23 import *
from s23 import _mat
import numpy as np
from mathutils.kdtree import KDTree
from mathutils import bvhtree
def _math(N,L,op,*a):
    q=N('ShaderNodeMath');q.operation=op
    for i,x in enumerate(a):
        if isinstance(x,(int,float)):q.inputs[i].default_value=x
        else:L(x,q.inputs[i])
    return q.outputs[0]
def _mr(N,L,v,a,b,c,d,smooth=True):
    q=N('ShaderNodeMapRange')
    if smooth:q.interpolation_type='SMOOTHSTEP'
    L(v,q.inputs[0])
    for i,x in enumerate((a,b,c,d)):q.inputs[i+1].default_value=x
    return q.outputs[0]
def mat_body(bubble=.0016,name=None,col=(.90,.94,.96)):
    """render script"""
    name=name or 'foam23_body_%d'%round(bubble*1e5)
    if name in D.materials:return D.materials[name]
    m,t,N,L=_mat(name);b=N('ShaderNodeBsdfPrincipled');I=b.inputs;I['Roughness'].default_value=.32;I['Subsurface Weight'].default_value=1;I['Subsurface Scale'].default_value=bubble*4;I['Subsurface Radius'].default_value=(.9,1,1.1);tc=N('ShaderNodeTexCoord');p=None;sh=None
    for k,st in((.55,.8),(1.5,.6)):
        w=N('ShaderNodeTexVoronoi');w.inputs['Scale'].default_value=k/bubble/2;L(tc.outputs['Object'],w.inputs['Vector']);e=N('ShaderNodeTexVoronoi');e.feature='DISTANCE_TO_EDGE';e.inputs['Scale'].default_value=k/bubble/2;L(tc.outputs['Object'],e.inputs['Vector'])
        u=N('ShaderNodeBump');u.invert=True;u.inputs['Strength'].default_value=st;u.inputs['Distance'].default_value=bubble/k;L(w.outputs['Distance'],u.inputs['Height'])
        if p:L(p.outputs[0],u.inputs['Normal'])
        p=u;s=_mr(N,L,e.outputs['Distance'],.0,.16,1,0);sh=_math(N,L,'MAXIMUM',sh,_math(N,L,'MULTIPLY',s,.7)) if sh else s
    mx=N('ShaderNodeMix');mx.data_type='RGBA';L(sh,mx.inputs[0]);mx.inputs[6].default_value=(col[0]*.70,col[1]*.76,col[2]*.80,1);mx.inputs[7].default_value=(.97,.98,.98,1);L(mx.outputs[2],I['Base Color']);L(p.outputs[0],I['Normal'])
    o=N('ShaderNodeOutputMaterial');L(b.outputs[0],o.inputs[0]);return m
def mat_film(name='foam23_film',gain=1.0):
    """render script"""
    if name in D.materials:return D.materials[name]
    m,t,N,L=_mat(name);A=lambda n:(lambda a:(setattr(a,'attribute_type','INSTANCER'),setattr(a,'attribute_name',n),a.outputs['Fac'])[2])(N('ShaderNodeAttribute'))
    r=A('r');lw=N('ShaderNodeLayerWeight');lw.inputs[0].default_value=.5;f=lw.outputs['Facing'];small=_mr(N,L,r,.0008,.0042,1,0)
    edge=_math(N,L,'POWER',f,_mr(N,L,small,0,1,5.5,2.0,False));al=_math(N,L,'MAXIMUM',_math(N,L,'MULTIPLY',edge,.85),_math(N,L,'MULTIPLY',small,.22))
    di=N('ShaderNodeBsdfDiffuse');di.inputs[0].default_value=(.95,.97,.98,1);tl=N('ShaderNodeBsdfTranslucent');tl.inputs[0].default_value=(.95,.98,1,1);w=N('ShaderNodeMixShader');w.inputs[0].default_value=.55;L(di.outputs[0],w.inputs[1]);L(tl.outputs[0],w.inputs[2]);tr=N('ShaderNodeBsdfTransparent');m1=N('ShaderNodeMixShader');L(al,m1.inputs[0]);L(tr.outputs[0],m1.inputs[1]);L(w.outputs[0],m1.inputs[2])
    tc=N('ShaderNodeTexCoord');no=N('ShaderNodeTexNoise');no.noise_dimensions='4D';no.inputs['Scale'].default_value=1.1;no.inputs['Distortion'].default_value=1.2;L(tc.outputs['Object'],no.inputs['Vector']);L(_math(N,L,'MULTIPLY',A('rk'),40),no.inputs['W'])
    ph=_math(N,L,'FRACT',_math(N,L,'ADD',_math(N,L,'MULTIPLY',no.outputs[0],2.2),_math(N,L,'MULTIPLY',f,1.6)));cr=N('ShaderNodeValToRGB');e=cr.color_ramp;e.elements[0].color=(.55,.95,1,1);e.elements[1].color=(.55,.95,1,1)
    for q,c in((.22,(.62,.62,1,1)),(.42,(1,.50,.86,1)),(.6,(1,.80,.42,1)),(.8,(.62,1,.62,1))):e.elements.new(q).color=c
    L(ph,cr.inputs[0]);hs=N('ShaderNodeHueSaturation');L(_mr(N,L,small,0,1,.95,.25,False),hs.inputs['Saturation']);hs.inputs['Value'].default_value=1.25;L(cr.outputs[0],hs.inputs['Color']);g=N('ShaderNodeBsdfGlossy');g.inputs['Roughness'].default_value=.03;L(hs.outputs[0],g.inputs[0])
    fr=N('ShaderNodeFresnel');fr.inputs[0].default_value=1.4;m2=N('ShaderNodeMixShader');L(_math(N,L,'MINIMUM',_math(N,L,'MULTIPLY',fr.outputs[0],2.2*gain),.9),m2.inputs[0]);L(m1.outputs[0],m2.inputs[1]);L(g.outputs[0],m2.inputs[2])
    lp=N('ShaderNodeLightPath');m3=N('ShaderNodeMixShader');L(lp.outputs['Is Shadow Ray'],m3.inputs[0]);L(m2.outputs[0],m3.inputs[1]);L(tr.outputs[0],m3.inputs[2]);o=N('ShaderNodeOutputMaterial');L(m3.outputs[0],o.inputs[0]);return m
def _eval(o):
    bpy.context.view_layer.update();return D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
def _melt(P,voxel,smooth):
    """render script"""
    me=D.meshes.new('_f');me.from_pydata([p[:3] for p in P],[],[]);me.attributes.new('r','FLOAT','POINT').data.foreach_set('value',[p[3] for p in P]);o=link(D.objects.new('_f',me));g=D.node_groups.new('_f','GeometryNodeTree')
    for io in('INPUT','OUTPUT'):g.interface.new_socket('Geometry',in_out=io,socket_type='NodeSocketGeometry')
    N=g.nodes.new;L=g.links.new;a=N('GeometryNodeInputNamedAttribute');a.data_type='FLOAT';a.inputs[0].default_value='r';mp=N('GeometryNodeMeshToPoints');L(N('NodeGroupInput').outputs[0],mp.inputs[0]);L(a.outputs[0],mp.inputs['Radius']);pv=N('GeometryNodePointsToVolume');L(mp.outputs[0],pv.inputs[0]);L(N('GeometryNodeInputRadius').outputs[0],pv.inputs['Radius'])
    for s in pv.inputs:
        if s.name=='Resolution Mode':s.default_value='Size'
        if s.name=='Voxel Size':s.default_value=voxel
    vm=N('GeometryNodeVolumeToMesh');L(pv.outputs[0],vm.inputs[0])
    for s in vm.inputs:
        if s.name=='Threshold':s.default_value=.3
    L(vm.outputs[0],N('NodeGroupOutput').inputs[0]);o.modifiers.new('g','NODES').node_group=g;q=o.modifiers.new('s','SMOOTH');q.iterations=smooth;q.factor=.6;out=_eval(o);D.objects.remove(o);D.node_groups.remove(g);D.meshes.remove(me);return out
def _tree():
    """render script"""
    g=D.node_groups.get('foam23')
    if g:return g
    g=D.node_groups.new('foam23','GeometryNodeTree');g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    for n,v in(('a',1.0),('H',.05),('br',.0016)):q=g.interface.new_socket(n,in_out='INPUT',socket_type='NodeSocketFloat');q.default_value=v
    g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');N=g.nodes.new;L=g.links.new;gi=N('NodeGroupInput');go=N('NodeGroupOutput');a=gi.outputs['a'];br=gi.outputs['br'];M=lambda *x:_math(N,L,*x)
    def at(n,ty='FLOAT'):q=N('GeometryNodeInputNamedAttribute');q.data_type=ty;q.inputs[0].default_value=n;return q.outputs[0]
    T=N('GeometryNodeInputSceneTime').outputs['Seconds'];po=N('GeometryNodeInputPosition').outputs[0];no=N('ShaderNodeTexNoise');no.noise_dimensions='4D';no.inputs['Scale'].default_value=16;no.inputs['Detail'].default_value=1;L(po,no.inputs['Vector']);L(M('MULTIPLY',T,.22),no.inputs['W']);s1=N('ShaderNodeVectorMath');s1.operation='SUBTRACT';L(no.outputs['Color'],s1.inputs[0]);s1.inputs[1].default_value=(.5,.5,.5);s2=N('ShaderNodeVectorMath');s2.operation='SCALE';L(s1.outputs[0],s2.inputs[0]);L(M('MULTIPLY',br,3.0),s2.inputs['Scale']);ad=N('ShaderNodeVectorMath');L(po,ad.inputs[0]);L(s2.outputs[0],ad.inputs[1])
    sp=N('ShaderNodeSeparateXYZ');L(ad.outputs[0],sp.inputs[0]);wide=_mr(N,L,a,0,1,1.10,1);flat=_mr(N,L,a,0,1,.12,1);sink=M('MULTIPLY',_mr(N,L,a,0,.45,-.20,0),gi.outputs['H']);cz=N('ShaderNodeCombineXYZ');L(M('MULTIPLY',sp.outputs[0],wide),cz.inputs[0]);L(M('MULTIPLY',sp.outputs[1],wide),cz.inputs[1]);L(M('ADD',M('MULTIPLY',sp.outputs[2],flat),sink),cz.inputs[2]);st=N('GeometryNodeSetPosition');L(gi.outputs[0],st.inputs[0]);L(cz.outputs[0],st.inputs['Position'])
    se=N('GeometryNodeSeparateGeometry');L(st.outputs[0],se.inputs[0]);cp=N('FunctionNodeCompare');cp.operation='GREATER_THAN';L(at('r'),cp.inputs[0]);cp.inputs[1].default_value=1e-5;L(cp.outputs[0],se.inputs[1]);pts,body=se.outputs[0],se.outputs[1]
    left=M('SUBTRACT',M('MULTIPLY',a,1.06),at('rk'));go1=M('MULTIPLY',_mr(N,L,left,0,.012,0,1),_mr(N,L,left,.012,.06,1.18,1));u=M('FRACT',M('ADD',M('MULTIPLY',T,at('sp')),at('ph')));lf=M('MULTIPLY',_mr(N,L,u,0,.10,.05,.80),M('MULTIPLY',_mr(N,L,u,.10,.985,1,1.35),M('LESS_THAN',u,.985)));lv=M('GREATER_THAN',at('sp'),1e-4);sc=M('MULTIPLY',at('r'),M('MULTIPLY',go1,M('ADD',M('MULTIPLY',lv,lf),M('SUBTRACT',1,lv))))
    dl=N('GeometryNodeDeleteGeometry');L(pts,dl.inputs[0]);c2=N('FunctionNodeCompare');c2.operation='LESS_THAN';L(sc,c2.inputs[0]);c2.inputs[1].default_value=2e-5;L(c2.outputs[0],dl.inputs[1]);ro=N('FunctionNodeAlignRotationToVector');ro.axis='Z';L(at('n','FLOAT_VECTOR'),ro.inputs['Vector']);jn=N('GeometryNodeJoinGeometry');pa=N('GeometryNodeMeshToPoints');L(dl.outputs[0],pa.inputs[0])
    for i,(seg,ri) in enumerate(((12,7),(28,16))):
        uv=N('GeometryNodeMeshUVSphere');uv.inputs[0].default_value=seg;uv.inputs[1].default_value=ri;uv.inputs[2].default_value=1;d=N('GeometryNodeDeleteGeometry');L(uv.outputs[0],d.inputs[0]);z=N('ShaderNodeSeparateXYZ');L(N('GeometryNodeInputPosition').outputs[0],z.inputs[0]);c=N('FunctionNodeCompare');c.operation='LESS_THAN';L(z.outputs[2],c.inputs[0]);c.inputs[1].default_value=-.45;L(c.outputs[0],d.inputs[1]);ss=N('GeometryNodeSetShadeSmooth');L(d.outputs[0],ss.inputs[0]);sm_=N('GeometryNodeSetMaterial');sm_.inputs['Material'].default_value=mat_film();L(ss.outputs[0],sm_.inputs[0])
        io=N('GeometryNodeInstanceOnPoints');L(pa.outputs[0],io.inputs[0]);c=N('FunctionNodeCompare');c.operation='GREATER_THAN' if i else 'LESS_EQUAL';L(at('r'),c.inputs[0]);L(M('MULTIPLY',br,1.9),c.inputs[1]);L(c.outputs[0],io.inputs['Selection']);L(sm_.outputs[0],io.inputs['Instance']);L(ro.outputs[0],io.inputs['Rotation']);L(sc,io.inputs['Scale']);L(io.outputs[0],jn.inputs[0])
    d=N('GeometryNodeDeleteGeometry');L(body,d.inputs[0]);c=N('FunctionNodeCompare');c.operation='LESS_THAN';L(a,c.inputs[0]);c.inputs[1].default_value=.004;L(c.outputs[0],d.inputs[1]);ss=N('GeometryNodeSetShadeSmooth');L(d.outputs[0],ss.inputs[0]);L(ss.outputs[0],jn.inputs[0]);L(jn.outputs[0],go.inputs[0]);return g
def _pack(V_,Nn,R,bubble,cover,big,area,zmin=None):
    """render script"""

    out=[];kd_all=[];i=0;nc=len(V_)
    for lo,hi,share,gap in((3.0,5.2,.10*big,.80),(1.7,3.0,.22*big,.78),(.95,1.7,.62,.74),(.55,.95,.60,.72)):
        rm=(lo+hi)/2*bubble;want=int(area*share*cover/(math.pi*rm*rm));T=[]
        if out:
            kd=KDTree(len(out))
            for j,q in enumerate(out):kd.insert(q[0],j)
            kd.balance()
        cell={};cs=2*hi*bubble;tries=0
        while len(T)<want and tries<want*4 and i<nc*6:
            c=V_[i%nc];n=Nn[i%nc];i+=1;tries+=1;r=bubble*(lo+(hi-lo)*R.random()**1.8);bad=False
            if zmin is not None and c[2]<zmin+r*.1:continue
            if out:
                for _,j,d in kd.find_range(c,r+5.2*bubble):
                    if d<gap*(r+out[j][2]):bad=True;break
            if bad:continue
            k=(int(c[0]//cs),int(c[1]//cs),int(c[2]//cs))
            for a in(-1,0,1):
                for b in(-1,0,1):
                    for e in(-1,0,1):
                        for q in cell.get((k[0]+a,k[1]+b,k[2]+e),()):
                            if (q[0][0]-c[0])**2+(q[0][1]-c[1])**2+(q[0][2]-c[2])**2<(gap*(r+q[2]))**2:bad=True;break
                        if bad:break
                    if bad:break
                if bad:break
            if bad:continue
            q=(c,n,r);T.append(q);cell.setdefault(k,[]).append(q)
        out+=T
    return out
def _build(name,bv,bf,B,origin,H,bubble,live,R):
    """render script"""
    n0=len(bv);o_=np.array(origin,dtype=np.float32);P=np.array([b[0] for b in B],dtype=np.float32).reshape(-1,3);vs=np.concatenate([bv.reshape(-1,3),P]) - o_;me=D.meshes.new(name);me.vertices.add(len(vs));me.vertices.foreach_set('co',vs.ravel())
    if len(bf):
        ls,lt,lv=bf;me.loops.add(len(lv));me.loops.foreach_set('vertex_index',lv);me.polygons.add(len(ls));me.polygons.foreach_set('loop_start',ls);me.polygons.foreach_set('use_smooth',np.ones(len(ls),bool))
    me.update(calc_edges=True);z=np.zeros(n0,np.float32);A=lambda n,v:me.attributes.new(n,'FLOAT','POINT').data.foreach_set('value',np.concatenate([z,np.array(v,dtype=np.float32)]))
    A('r',[b[2] for b in B]);A('rk',[R.random() for b in B]);A('ph',[R.random() for b in B]);A('sp',[1/R.uniform(4,11) if R.random()<live else 0 for b in B]);me.attributes.new('n','FLOAT_VECTOR','POINT').data.foreach_set('vector',np.concatenate([np.zeros(n0*3,np.float32),np.array([tuple(b[1]) for b in B],dtype=np.float32).ravel()]))
    me.materials.append(mat_body(bubble));me.materials.append(mat_film());o=link(D.objects.new(name,me));o.location=origin;o['a']=1.0;m=o.modifiers.new('foam','NODES');m.node_group=g=_tree();ids={s.name:s.identifier for s in g.interface.items_tree if s.in_out=='INPUT'}
    i=lambda n:getattr(m.properties.inputs,ids[n]);i('H').value=float(H);i('br').value=float(bubble);dr=i('a').driver_add('value').driver;dr.type='AVERAGE';v=dr.variables.new();v.targets[0].id=o;v.targets[0].data_path='["a"]';return o
def foam_blob(balls,seed=1,bubble=.0016,cover=1.0,big=1.0,live=.25,origin=None,voxel=None,smooth=7,water=None,name='foam'):
    """render script"""
    R=rnd(seed);P=[(*c,r) for c,r in balls];lo=[min(p[i]-p[3] for p in P) for i in range(3)];hi=[max(p[i]+p[3] for p in P) for i in range(3)];span=max(hi[0]-lo[0],hi[1]-lo[1],hi[2]-lo[2]);voxel=voxel or max(bubble*.75,span/110);me=_melt(P,voxel,smooth);n=len(me.vertices);v=np.empty(n*3,np.float32);me.vertices.foreach_get('co',v);v=v.reshape(-1,3)
    nm=np.empty(n*3,np.float32);me.vertices.foreach_get('normal',nm);nm=nm.reshape(-1,3);me.calc_loop_triangles();tn=len(me.loop_triangles);tv=np.empty(tn*3,np.int32);me.loop_triangles.foreach_get('vertices',tv);tv=tv.reshape(-1,3);p0,p1,p2=v[tv[:,0]],v[tv[:,1]],v[tv[:,2]];ar=np.linalg.norm(np.cross(p1-p0,p2-p0),axis=1)/2
    if water is not None:ar=ar*((p0[:,2]+p1[:,2]+p2[:,2])/3>water-.0005)
    area=float(ar.sum());G=np.random.default_rng(seed);nc=min(90000,int(6*area*cover/(math.pi*(bubble*.8)**2))+400);ix=G.choice(tn,nc,p=ar/ar.sum());a=np.sqrt(G.random(nc))[:,None];b=G.random(nc)[:,None];c=p0[ix]*(1-a)+p1[ix]*(a*(1-b))+p2[ix]*(a*b);cn=nm[tv[ix,0]];cn/=np.linalg.norm(cn,axis=1)[:,None]+1e-9;C=c.tolist();Cn=cn.tolist()
    B=_pack(C,Cn,R,bubble,cover,big,area,water);B=[(tuple(c[i]+n_[i]*r*.10 for i in range(3)),n_,r) for c,n_,r in B]
    v=v-nm*(bubble*.35);ls=np.empty(len(me.polygons),np.int32);me.polygons.foreach_get('loop_start',ls);lv=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',lv);D.meshes.remove(me);z0=water if water is not None else lo[2];origin=origin or ((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,z0);return _build(name,v,(ls,None,lv),B,origin,hi[2]-z0,bubble,live,R)
def _lumps(R,cx,cy,z,rad,h,n):
    """render script"""
    out=[];asp=R.uniform(.75,1.0);tw=R.uniform(0,math.pi)
    for i in range(n):
        d=math.sqrt((i+.5)/n)*.86;a=i*2.39996+R.uniform(-.35,.35);u,w=d*math.cos(a)*rad,d*math.sin(a)*rad*asp;x,y=u*math.cos(tw)-w*math.sin(tw),u*math.sin(tw)+w*math.cos(tw);top=h*(1-d**2.6)*R.uniform(.62,1.08)+h*.12;r=min(rad*R.uniform(.17,.30),max(h*.55,rad*.12));out.append(((cx+x,cy+y,z+max(top-r,-r*.35)),r))
        zz=top-r*1.7
        while zz>0:out.append(((cx+x*.96,cy+y*.96,z+zz),r*1.08));zz-=r*.9
        for j in range(5):
            t=R.uniform(0,6.283);e=R.uniform(.1,1.25);q=r*R.uniform(.28,.52);out.append(((cx+x+r*.86*math.cos(t)*math.sin(e),cy+y+r*.86*math.sin(t)*math.sin(e),z+max(top-r,-r*.35)+r*.86*math.cos(e)),q))
    return out
def _c3(c):return (c[0],c[1],c[2] if len(c)>2 else WATER_Z)
def foam_pile(centre,radius=.12,height=.05,seed=1,bubble=.0016,skirt=True,**k):
    R=rnd(seed*7+1);x,y,z=_c3(centre);B=_lumps(R,x,y,z,radius,height,max(6,int(7+radius/max(height,.01)*4)))
    if skirt:
        for i in range(int(5+radius*50)):
            a=R.uniform(0,6.283);d=radius*R.uniform(.98,1.22);q=R.uniform(.03,.09)*radius
            for j in range(3):B.append(((x+d*math.cos(a)+R.uniform(-1,1)*q,y+d*math.sin(a)+R.uniform(-1,1)*q,z-q*.3),q*R.uniform(.6,1)))
    return foam_blob(B,seed,bubble,origin=(x,y,z),water=z,name='foam_pile',**k)
def foam_shore(path,width=.05,height=.03,seed=1,bubble=.0016,gaps=.35,**k):
    R=rnd(seed*7+2);P=[V(_c3(p)) for p in path];B=[];s=0
    for a,b in zip(P,P[1:]):
        L_=(b-a).length;m=max(2,int(L_/(width*.22)));side=V((-(b-a).y,(b-a).x,0)).normalized()
        for i in range(m):
            p=a.lerp(b,(i+R.random())/m);q=noise.noise((s*4.2/ max(width*12,.2)+seed*3.7,seed,0))*.5+.5+.25*noise.noise((s*22,seed,4));s+=L_/m
            q=(q-gaps)/(1-gaps)
            if q<=0:continue
            q=min(1,q*1.5);w=width*(.35+.65*q);h=height*(.25+.85*q)
            for j in range(4):t=R.uniform(-.5,.5);r=min(w*R.uniform(.18,.34),h*.62);zt=h*(1-(2*t)**2*.8)*R.uniform(.7,1);B.append((tuple(p+side*(t*w)+V((R.uniform(-.2,.2)*w,0,max(zt-r,-r*.3)))),r)) or [B.append((tuple(p+side*(t*w)+V((0,0,zz))),r)) for zz in(max(0,zt-2*r),)]
            for j in range(3):t=R.uniform(-.6,.6);r=w*R.uniform(.06,.13);B.append((tuple(p+side*(t*w)+V((R.uniform(-.3,.3)*w,0,h*(1-min(1,abs(2*t))**2)*.9))),r))
    c=sum(P,V((0,0,0)))/len(P);return foam_blob(B or [(tuple(P[0]),width*.2)],seed,bubble,origin=tuple(c),water=P[0].z,name='foam_shore',**k)
def foam_raft(centre,radius=.05,seed=1,bubble=.0016,fill=.75,live=.25,big=1.6,**k):
    """render script"""
    R=rnd(seed*7+3);x,y,z=_c3(centre);C=[]
    for i in range(int(min(26000,radius**2/bubble**2*16))):
        a=R.uniform(0,6.283);d=radius*math.sqrt(R.random());p=(x+d*math.cos(a),y+d*math.sin(a));e=radius*(.72+.5*noise.noise((math.cos(a)*1.3+seed,math.sin(a)*1.3,seed*.7)))
        if d>e or noise.noise((p[0]*.55/radius*4+seed,p[1]*.55/radius*4,seed))>fill-.45:continue
        C.append((p[0],p[1],z))
    if not C:C=[(x,y,z)]
    B=_pack(C,[(0,0,1)]*len(C),R,bubble,1,big,math.pi*radius**2*.6);B=[((c[0],c[1],c[2]+r*.12),(R.gauss(0,.05),R.gauss(0,.05),1),r) for c,n,r in B];return _build('foam_raft',np.zeros((0,3),np.float32),(),B,(x,y,z),bubble*3,bubble,live,R)
def drift(o,move=(.03,.01),seed=1,turn=6,bob=.0012,f0=None,f1=None):
    """render script"""
    f0=f0 or S.frame_start;f1=f1 or S.frame_end;b=o.location.copy();rz=o.rotation_euler.z;n=lambda k,f:noise.noise((k*5.1+seed*2.3,f*.011,seed))
    for f in list(range(f0-12,f1+13,12)):
        u=(f-f0)/max(1,f1-f0);o.location=b+V((move[0]*u+.012*n(1,f),move[1]*u+.008*n(2,f),bob*math.sin(f*.09+seed*1.7)));o.rotation_euler.z=rz+math.radians(turn)*(u+1.2*n(3,f));o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',index=2,frame=f)
    for c in fcurves(o):
        if c.data_path=='location' or c.data_path=='rotation_euler':c.extrapolation='LINEAR'
    return o
def foam_scatter(xr,yr,n=9,keep=(),seed=1,size=(.05,.13),height=.38,bubble=.0018,rafts=1.0,move=(.03,.008),**k):
    """render script"""
    R=rnd(seed*7+4);H=[];out=[]
    for want,lo,hi,sort in((n,size[0],size[1],1),(int(n*2*rafts),size[0]*.35,size[0]*.9,0)):
        for i in range(want):
            for _ in range(60):
                r=lo+(hi-lo)*R.random()**1.6;x,y=R.uniform(*xr),R.uniform(*yr)
                if all(math.hypot(x-a,y-b)>c+r*1.1 for a,b,c in keep) and all(math.hypot(x-a,y-b)>(c+r)*.82 for a,b,c in H):
                    H.append((x,y,r));s=seed*100+len(H);o=foam_pile((x,y),r,r*height*R.uniform(.7,1.25),s,bubble,**k) if sort else foam_raft((x,y),r,s,bubble);out.append(drift(o,(move[0]*R.uniform(.7,1.2),move[1]*R.uniform(.5,1.4)),s,turn=R.uniform(-8,8)));break
    return out
