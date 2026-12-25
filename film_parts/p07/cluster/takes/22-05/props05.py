
import numpy as np,bmesh
from mathutils import noise as MN
from mathutils.bvhtree import BVHTree as BT
C=S.collection;r5=random.Random(505);bpy.context.view_layer.update()
def ob(n,v,f,m,smooth=True,mi=None,parent=None):
    me=bpy.data.meshes.new(n);me.from_pydata([tuple(x) for x in v],[],f);me.polygons.foreach_set('use_smooth',[smooth]*len(f))
    for q in (m if isinstance(m,(list,tuple)) else [m]): me.materials.append(q)
    if mi: me.polygons.foreach_set('material_index',mi)
    o=bpy.data.objects.new(n,me);C.objects.link(o);o.parent=parent;return o
def mt(n,rgb,rough,metal=0,**k):
    m=bpy.data.materials.new(n);m.use_nodes=True;P=m.node_tree.nodes['Principled BSDF'].inputs;P['Base Color'].default_value=(*rgb,1);P['Roughness'].default_value=rough;P['Metallic'].default_value=metal
    for a,b in k.items(): P[a.replace('_',' ')].default_value=b
    return m
def nd5(m,ty,**k):
    t=m.node_tree;n=t.nodes.new('ShaderNode'+ty);pr=('operation','data_type','blend_type','interpolation_type','image','attribute_name','feature')
    for a,b in k.items():
        if a in pr: setattr(n,a,b)
    for a,b in k.items():
        if a in pr: continue
        i=n.inputs[int(a[1:]) if a[0]=='_' else a]
        if isinstance(b,bpy.types.NodeSocket): t.links.new(b,i)
        else: i.default_value=b
    return n
def plug(m,a,b): m.node_tree.links.new(a,m.node_tree.nodes['Principled BSDF'].inputs[b])
def rp(m,x,a,b,c=0.,d=1.): return nd5(m,'MapRange',interpolation_type='SMOOTHSTEP',_0=x,_1=a,_2=b,_3=c,_4=d).outputs[0]
def mx(m,f,a,b,bt='MIX'): return nd5(m,'Mix',data_type='RGBA',blend_type=bt,_0=f,_6=a,_7=b).outputs[2]
def drop(x,y,hit):
    z=-9
    for b in hit:
        h=b.ray_cast(V((x,y,1.2)),V((0,0,-1)))
        if h[0]: z=max(z,h[0].z)
    return z
def tree(o): dg=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(dg);m=e.to_mesh();b=BT.FromPolygons([o.matrix_world@v.co for v in m.vertices],[p.vertices for p in m.polygons]);e.to_mesh_clear();return b

K.prop('newspaper',(-.055,.045,T0),7,replace=('报纸0','报纸1','报纸2','报纸3'))

o=D['可颂'];cz0=o.location.z;bpy.data.objects.remove(o)
cr5=K.prop('croissant',(.150,.0389,cz0),38);bpy.context.view_layer.update()
TB=[tree(D[n]) for n in('台布','桌面','碟','餐巾')]+[tree(o) for o in D if o.name.startswith('newspaper_0')]
for o in cr5.children:
    if '渣' in o.name:
        W=o.matrix_world.copy();p=W.translation;P=[W@v.co for v in o.data.vertices];lo=min(q.z for q in P);o.parent=None;o.matrix_world=Matrix.Translation((0,0,drop(p.x,p.y,TB)+.0002-lo+max(0,0)))@W

g=D['老花镜'];old=D['镜_round_spectacles'];M=g.matrix_world.inverted()@old.matrix_world;bm=bmesh.new();bm.from_mesh(old.data);bm.transform(M);left=set(bm.verts);arms=[];kill=[]
while left:
    st=[left.pop()];L=[]
    while st:
        v=st.pop();L.append(v)
        for e in v.link_edges:
            q=e.other_vert(v)
            if q in left: left.remove(q);st.append(q)
    if len(L)==603: arms.append([v.co.copy() for v in L])
    if len(L) in(603,1394,206): kill+=L
bmesh.ops.delete(bm,geom=kill,context='VERTS')
fm=mt('DS_镜框',(.035,.030,.028),.32,1.,Coat_Weight=.5,Coat_Roughness=.12);at=nd5(fm,'Attribute',attribute_name='worn').outputs['Fac'];oc=nd5(fm,'TexCoord').outputs['Object'];nz=nd5(fm,'TexNoise',Vector=oc,Scale=700.,Detail=6.,Roughness=.65).outputs[0]
wn=rp(fm,nd5(fm,'Math',operation='ADD',_0=at,_1=nd5(fm,'Math',operation='MULTIPLY',_0=nz,_1=.9).outputs[0]).outputs[0],.92,1.10);plug(fm,mx(fm,wn,(.040,.034,.031,1),(.80,.66,.42,1)),'Base Color');plug(fm,rp(fm,wn,0,1,.36,.16),'Roughness')
hm=mt('DS_镜腿套',(.055,.020,.010),.16,0,Coat_Weight=.6,Coat_Roughness=.05);sm5=mt('DS_镜螺丝',(.86,.84,.80),.14,1.);pad=mt('DS_鼻托',(.93,.90,.82),.12,0,Transmission_Weight=.85,IOR=1.45)
me=bpy.data.meshes.new('镜件');bm.to_mesh(me);bm.free();mi=[p.material_index for p in me.polygons];me.materials.clear();me.materials.append(sm5);me.materials.append(pad);me.polygons.foreach_set('material_index',mi);o=bpy.data.objects.new('镜件',me);C.objects.link(o);o.parent=g;bpy.data.objects.remove(old)
def sweep(n,P,wh,up,mat,closed=False,ns=14,worn=None,parent=g):
    P=[V(p) for p in P];N=len(P);v=[];f=[];w=[]
    for i,p in enumerate(P):
        a,b=(P[(i-1)%N],P[(i+1)%N]) if closed else (P[max(0,i-1)],P[min(N-1,i+1)]);t=(b-a).normalized();u=up(i) if callable(up) else V(up);u=(u-t*u.dot(t)).normalized();s=t.cross(u);hw,hh=wh(i/(N if closed else N-1))
        for k in range(ns): q=2*pi*k/ns;c_,s_=math.cos(q),math.sin(q);e=.72;x=abs(c_)**e*(1 if c_>0 else -1);y=abs(s_)**e*(1 if s_>0 else -1);v.append(p+s*x*hw+u*y*hh);w.append(worn(i/N,x,y) if worn else 0)
    for i in range(N if closed else N-1): f+=[(i*ns+k,i*ns+(k+1)%ns,((i+1)%N)*ns+(k+1)%ns,((i+1)%N)*ns+k) for k in range(ns)]
    if not closed: f+=[tuple(range(ns))[::-1],tuple(range((N-1)*ns,N*ns))]
    o=ob(n,v,f,mat,parent=parent);o.data.attributes.new('worn','FLOAT','POINT').data.foreach_set('value',w);return o
gm=mt('round_spectacles_glass_05',(.985,.995,.985),0.,0,Transmission_Weight=1.,IOR=1.52)
t=gm.node_tree;lp=nd5(gm,'LightPath');tr=nd5(gm,'BsdfTransparent',_0=(.90,.92,.90,1));ms=nd5(gm,'MixShader',_0=lp.outputs['Is Shadow Ray'],_1=t.nodes['Principled BSDF'].outputs[0],_2=tr.outputs[0]);t.links.new(ms.outputs[0],[n for n in t.nodes if n.type=='OUTPUT_MATERIAL'][0].inputs[0])
RL=.02145
for sd in(-1,1):
    cx,cz_=sd*.03325,.02315;rim=[(cx+RL*math.cos(2*pi*i/96)*1.004,.0014+.0009*math.cos(2*pi*i/96)**2,cz_+RL*math.sin(2*pi*i/96)*(.99+.012*math.cos(4*pi*i/96))) for i in range(96)]
    def wh(u,sd=sd): a=2*pi*u;return (.00085+.00035*math.sin(a)+.00022*max(0,sd*math.cos(a))+.00005*math.sin(a*7+sd),.00125+.00025*math.sin(a+.6))
    ctr=V((cx,.0014,cz_));sweep('镜圈',rim,lambda u:wh(u)[::-1],lambda i:(V(rim[i])-ctr),fm,True,16,lambda u,x,y,sd=sd:.30*max(0,y)**2+.42*max(0,abs(x)-.45)*max(0,y)+.35*math.exp(-((u-(.0 if sd>0 else .5))/.05)**2)+(.25 if math.sin(2*pi*u)<-.92 and y>.3 else 0))
    v=[];f=[];nr,na=16,72
    for fr in(0,1):
        k0=len(v);R_=(.065,.130)[fr];y0=(-.0022,.0004)[fr];v.append(V((cx,y0,cz_)))
        for i in range(1,nr+1):
            rr=RL*.985*i/nr;v+=[V((cx+rr*math.cos(2*pi*a/na),y0+R_-math.sqrt(R_*R_-rr*rr),cz_+rr*math.sin(2*pi*a/na))) for a in range(na)]
        q=[(k0,k0+1+a,k0+1+(a+1)%na) for a in range(na)]+[(k0+1+(i-1)*na+a,k0+1+i*na+a,k0+1+i*na+(a+1)%na,k0+1+(i-1)*na+(a+1)%na) for i in range(1,nr) for a in range(na)];f+=[x[::-1] for x in q] if fr else q
    e0=1+(nr-1)*na;h=1+nr*na;nf=len(f);f+=[(e0+a,h+e0+a,h+e0+(a+1)%na,e0+(a+1)%na) for a in range(na)];o=ob('镜片',v,f,gm,parent=g)
    for p in list(o.data.polygons)[nf:]: p.use_smooth=False
    b2=bmesh.new();b2.from_mesh(o.data);bmesh.ops.recalc_face_normals(b2,faces=b2.faces);b2.to_mesh(o.data);b2.free()

    A=[p for p in arms if (sum(q.x for q in p)>0)==(sd>0)][0];ys=np.linspace(min(p.y for p in A)+.001,max(p.y for p in A)-.0004,44);cl=[]
    for y in ys: q=[p for p in A if abs(p.y-y)<.0045] or sorted(A,key=lambda p:abs(p.y-y))[:8];cl.append(sum(q,V())/len(q))
    cl=[(cl[max(0,i-1)]+cl[i]*2+cl[min(43,i+1)])/4 for i in range(44)]
    def aw(u): return (.00062+.0002*math.exp(-u*9)+.00010*math.sin(u*9),.00078+.00125*math.exp(-(u/.10)**2)+.0002*u)
    sweep('镜腿',cl[:33],aw,(0,0,1),fm,False,14,lambda u,x,y:.40*max(0,y)**2+.30*abs(x)*max(0,y)+.35*math.exp(-u/.03)+.2*math.exp(-((u-.52)/.10)**2))
    sweep('镜腿套',cl[31:],lambda u:(.00105+.0006*math.sin(pi*min(1,u*.62+.05)),.00125+.0010*math.sin(pi*min(1,u*.62))),(0,0,1),hm,False,16)
    hx=sd*.0568;sweep('镜桩头',[(sd*(.0540+.0030*i/5),.0014+.0022*(i/5)**2,.0287) for i in range(6)],lambda u:(.0011-.0002*u,.0021-.0006*u),(0,0,1),fm,False,14,lambda u,x,y:.5*max(0,abs(y)-.5)+.45*max(0,abs(x)-.6))
    for k in range(3): sweep('铰链',[(hx-.0006*sd,.0040,.0287+(k-1)*.0013+d) for d in(-.0006,.0006)],lambda u,k=k:((.00085,.00085) if k!=1 else (.00078,.00078)),(0,1,0),sm5 if k==1 else fm,False,14,lambda u,x,y:.45*abs(x)+.2)
    sweep('铰链螺丝',[(hx-.0006*sd,.0040,.0287+d) for d in(.0019,.0023)],lambda u:(.0007,.0007),(0,1,0),sm5,False,14)
sweep('鼻梁',[(x*.0137,.0010-.0016*(1-x*x),.0312+.0040*(1-x*x)**.8) for x in np.linspace(-1,1,25)],lambda u:(.00085+.0006*abs(2*u-1)**3,.00075+.0007*abs(2*u-1)**2),(0,-1,.0),fm,False,14,lambda u,x,y:.42*max(0,y)+.40*math.exp(-((u-.5)/.16)**2))

sc=mt('DS_糖晶',(.97,.965,.95),.07,0,IOR=1.56,Transmission_Weight=.45);sb5=bpy.data.materials['DS_糖'];bpy.context.view_layer.update()
CO=((-1,-1,1),(1,-1,1),(-1,-1,1))
for i,n in enumerate(('方糖1','方糖2','方糖3')):
    o=D[n];Rm=o.matrix_world.to_3x3();c=max([V((a,b,d)) for a in(-1,1) for b in(-1,1) for d in(-1,1)],key=lambda q:(Rm@V((q.x*.0078,q.y*.0060,q.z*.0052)).normalized()).dot(V(CO[i]).normalized())+(.0));H_=V((.0078,.0060,.0052));cn=V((c.x/.0078,c.y/.0060,c.z/.0052)).normalized();top=abs(cn.x)*.0078+abs(cn.y)*.0060+abs(cn.z)*.0052;cut=top-(.0024,.0030,.0036)[i]
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=23,use_grid_fill=True)
    for v in bm.verts:
        q=v.co*2;w=V((q.x*H_.x,q.y*H_.y,q.z*H_.z));e=sorted(map(abs,q))[1];w*=1-.05*max(0,e-.88)/.12;d=w.dot(cn)-cut-.0005*MN.noise(w*700+V((i,0,0)))
        if d>0: w-=cn*d
        w-=w.normalized()*(.0009*max(0,MN.noise(w*260+V((i*3,1,1)))-.15)+.00025*(MN.noise(w*1400)+.5));v.co=w
    bm.normal_update();bmesh.ops.triangulate(bm,faces=bm.faces[:]);F=[(f.calc_area(),[v.co.copy() for v in f.verts],f.normal.copy()) for f in bm.faces];vv=[v.co.copy() for v in bm.verts];bm.verts.index_update();ff=[tuple(v.index for v in f.verts) for f in bm.faces];mi=[0]*len(ff);bm.free()
    for a,T_,nn in r5.choices(F,[f[0] for f in F],k=5200):
        u,w=r5.random(),r5.random()
        if u+w>1: u,w=1-u,1-w
        p=T_[0]+(T_[1]-T_[0])*u+(T_[2]-T_[0])*w;z=min(.00034,.00011*math.exp(r5.gauss(.35,.42)));Rq=Euler((r5.uniform(0,6),r5.uniform(0,6),r5.uniform(0,6))).to_matrix();k=len(vv);p=p+nn*z*r5.uniform(-.2,.7);vv+=[p+Rq@V((x*z,y*z*.85,q*z*.75)) for x in(-1,1) for y in(-1,1) for q in(-1,1)];ff+=[(k,k+1,k+3,k+2),(k+4,k+6,k+7,k+5),(k,k+4,k+5,k+1),(k+2,k+3,k+7,k+6),(k,k+2,k+6,k+4),(k+1,k+5,k+7,k+3)];mi+=[1]*6
    me=bpy.data.meshes.new(n);me.from_pydata([tuple(x) for x in vv],[],ff);me.materials.append(sb5);me.materials.append(sc);me.polygons.foreach_set('material_index',mi);o.data=me
D['糖粒'].data.materials.clear();D['糖粒'].data.materials.append(sc)

for n in('糖纸0','糖纸1'): bpy.data.objects.remove(D[n])
pm=mt('DS_糖纸印',(.9,.9,.88),.42,0,Coat_Weight=.25,Coat_Roughness=.25);im=bpy.data.images.load(ROOT+'/cluster/textures/22-05_sugar_packet.jpg');plug(pm,nd5(pm,'TexImage',image=im).outputs[0],'Base Color');pt=nd5(pm,'BsdfTranslucent',_0=(.8,.8,.77,1));t=pm.node_tree;ms=nd5(pm,'MixShader',_0=.16,_1=t.nodes['Principled BSDF'].outputs[0],_2=pt.outputs[0]);t.links.new(ms.outputs[0],[n for n in t.nodes if n.type=='OUTPUT_MATERIAL'][0].inputs[0])
def paper(n,x,y,a,u0,u1,tl,tr_,sd,lift):
    rr=random.Random(sd);PL=[(rr.random(),rr.random(),rr.gauss(0,1),rr.gauss(0,1)) for _ in range(26)];W_,H_=.054,.0342;nu=max(20,int(110*(u1-u0)));nv=66;vv=[];uv=[]
    for j in range(nv):
        for i in range(nu):
            v_=j/(nv-1);s=i/(nu-1);tear=lambda k:.10*MN.noise(V((v_*2.3,k,sd)))+.05*MN.noise(V((v_*9,k,sd)))+.018*MN.noise(V((v_*40,k,sd)));lo=u0+(.03+tear(1) if tl else 0);hi=u1-(.03+tear(5) if tr_ else 0);u=lo+(hi-lo)*s;X=(u-(u0+u1)/2)*W_;Y=(v_-.5)*H_
            cr=min(((u-p[0])*W_*p[2]+(v_-p[1])*H_*p[3])*.16+.30*math.hypot((u-p[0])*W_,(v_-p[1])*H_) for p in PL);fo=.0042*max(0,abs(v_-.5)-.27)/.23*(1 if sd%2 else .6)+.0011*math.exp(-((u-.36)/.012)**2)+.0010*math.exp(-((u-.68)/.012)**2);ed=lift*max(0,(u-u0)/(u1-u0)-.70)**2*11
            x_=x+X*math.cos(a)-Y*math.sin(a);y_=y+X*math.sin(a)+Y*math.cos(a);vv.append([x_,y_,cr+fo+ed]);uv.append((u,v_))
    mn=min(q[2] for q in vv)
    for q in vv: q[2]=max(q[2]-mn,0)+drop(q[0],q[1],TB[:2])+.0003
    f=[(j*nu+i,j*nu+i+1,(j+1)*nu+i+1,(j+1)*nu+i) for j in range(nv-1) for i in range(nu-1)];o=ob(n,vv,f,pm);l=o.data.uv_layers.new();l.data.foreach_set('uv',[c for q in f for i in q for c in uv[i]]);m=o.modifiers.new('厚','SOLIDIFY');m.thickness=.00007;return o
paper('糖纸0',.110,-.0935,math.radians(-9),.17,1.,1,0,7,.0030);paper('糖纸1',.153,-.066,math.radians(63),0.,.19,0,1,4,.002)

D['碟里茶'].hide_render=True
m=bpy.data.materials['DS_旧银'];m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.79,.78,.765,1)
for l in list(m.node_tree.links):
    if l.to_node.type=='BSDF_PRINCIPLED' and l.to_socket.name in('Base Color','Roughness'): m.node_tree.links.remove(l)
oc=nd5(m,'TexCoord').outputs['Object'];sz=nd5(m,'TexNoise',Vector=nd5(m,'Mapping',Vector=oc,Scale=(8,90,90)).outputs[0],Scale=22.,Detail=5.).outputs[0];plug(m,rp(m,sz,.35,.7,.085,.17),'Roughness')
sp5=D['勺'];sa=tree(D['碟'])
def gaps():
    bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();e=sp5.evaluated_get(dg);q=[9.,9.]
    for v in list(e.data.vertices)[::2]:
        p=sp5.matrix_world@v.co;h=sa.ray_cast(p+V((0,0,.05)),V((0,0,-1)))
        if h[0]: k=0 if v.co.x<.017 else 1;q[k]=min(q[k],p.z-h[0].z)
    return q
sp5.rotation_mode='XYZ'
for _ in range(14):
    a,b=gaps();sp5.location.z-=min(a,b)-.00004
    if abs(a-b)<.0001: break
    sp5.rotation_euler.y+=max(-.03,min(.03,(b-a)/.055))
print('## 匙子离碟 匙头 %.5f 匙柄 %.5f'%tuple(gaps()),sp5.rotation_euler[:])

wd5=D['窗棂1'].data.materials[0]
def bar(x0,x1,z0,z1):
    v=[(x,y,z) for x in(x0,x1) for y in(2.915,2.955) for z in(z0,z1)];ob('窗格',v,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],wd5,False)
for a in(-1.62,-.86,-.10):
    for k in range(1,4): bar(a+.19*k-.025,a+.19*k+.025,1.24,2.48)
for k in(1,2,4,5): bar(-1.62,.66,1.24+.2067*k-.024,1.24+.2067*k+.024)
for o in D:
    if o.name.startswith('灯_Chandelier'): o.visible_glossy=False

w0=bpy.data.materials['DS_窗外雪地'].node_tree.nodes['窗外亮度'].inputs[1].default_value;sw=bpy.data.materials.new('DS_南窗');sw.use_nodes=True;t=sw.node_tree;t.nodes.clear();em=t.nodes.new('ShaderNodeEmission');em.inputs[0].default_value=(.86,.93,1,1);em.inputs[1].default_value=w0*7;t.links.new(em.outputs[0],t.nodes.new('ShaderNodeOutputMaterial').inputs[0]);print('## 窗外亮度',w0)
v=[];f=[]
for i in range(2):
    for j in range(3): x=-1.12+i*.46;z=.96+j*.44;k=len(v);v+=[(x,-3.04,z),(x+.41,-3.04,z),(x+.41,-3.04,z+.39),(x,-3.04,z+.39)];f.append((k,k+1,k+2,k+3))
o=ob('南窗',v,f,sw,False);o.visible_diffuse=False;o.visible_camera=False;o.visible_volume_scatter=False;o.visible_shadow=False
def glaze():
    for n in('杯','碟','壶','壶盖','糖罐','糖罐盖'):
        for m in D[n].data.materials:
            for q in m.node_tree.nodes:
                if q.type=='BSDF_PRINCIPLED': q.inputs['Coat Weight'].default_value=1.;q.inputs['Coat Roughness'].default_value=.035;q.inputs['Coat IOR'].default_value=1.55
