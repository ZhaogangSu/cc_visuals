"""render script"""
import bpy,sys,math,random,bmesh,numpy as np
from mathutils import Vector as V,Matrix,noise as MN
from mathutils.bvhtree import BVHTree as BT
from mathutils.geometry import barycentric_transform as bct
A,OUT=sys.argv[sys.argv.index('--')+1:][:2];D=bpy.data;S=bpy.context.scene;pi=math.pi;R=random.Random(8)
for o in list(D.objects): D.objects.remove(o)
with D.libraries.load(A+'/croissant/croissant.blend',link=False) as (a,b): b.objects=list(a.objects)
src=next(o for o in b.objects if o and o.type=='MESH');C=D.collections.new('croissant');S.collection.children.link(C);root=D.objects.new('croissant',None);root.empty_display_size=.04;C.objects.link(root)
S.collection.objects.link(src);bpy.context.view_layer.update();M=src.matrix_world.copy();lo=min((M@v.co).z for v in src.data.vertices);t=M.translation
bm=bmesh.new();bm.from_mesh(src.data);bm.transform(Matrix.Translation((-t.x,-t.y,-lo))@M);bmesh.ops.triangulate(bm,faces=bm.faces[:]);uv=bm.loops.layers.uv.active
bm.verts.ensure_lookup_table();x0=min(v.co.x for v in bm.verts);XC=x0+.027
fn=lambda p,s,k=0:MN.noise(V((p[0]*s+k*7.3,p[1]*s-k*3.1,p[2]*s+k)))

def outline(x):
    q=bm.copy();g=bmesh.ops.bisect_plane(q,geom=q.verts[:]+q.edges[:]+q.faces[:],plane_co=(x,0,0),plane_no=(1,0,0));P=[e.co.copy() for e in g['geom_cut'] if isinstance(e,bmesh.types.BMVert)];q.free();return P
o0=outline(XC);yc=(min(p.y for p in o0)+max(p.y for p in o0))/2;zc=(min(p.z for p in o0)+max(p.z for p in o0))/2;print('## 断面',len(o0),'宽',max(p.y for p in o0)-min(p.y for p in o0),'高',max(p.z for p in o0)-min(p.z for p in o0))
NT_=180;XS=[XC-.006+.004*i for i in range(9)];RAD=[]
bv=BT.FromBMesh(bm)
for x in XS:
    row=[]
    P=outline(x);cy=(min(p.y for p in P)+max(p.y for p in P))/2;cz=(min(p.z for p in P)+max(p.z for p in P))/2
    for k in range(NT_):
        a=2*pi*k/NT_;h=bv.ray_cast(V((x,cy,cz)),V((0,math.cos(a),math.sin(a))));row.append(h[3] if h[0] else .01)
    row=np.array(row);row=np.convolve(np.r_[row[-2:],row,row[:2]],np.ones(5)/5,'valid');RAD.append((cy,cz,row))
def skin(x,a):
    f=max(0,min(len(XS)-1.001,(x-XS[0])/.004));i=int(f);f-=i;k=(a/(2*pi)*NT_)%NT_;j=int(k);g=k-j;j2=(j+1)%NT_;r=lambda q:q[2][j]*(1-g)+q[2][j2]*g
    A_,B_=RAD[i],RAD[i+1];return A_[0]*(1-f)+B_[0]*f,A_[1]*(1-f)+B_[1]*f,r(A_)*(1-f)+r(B_)*f
def bite(y,z):
    u=(y-yc)/.02;w=(z-zc)/.014;d=min(1.6,u*u+w*w);b=XC+.0060*(1-d*.72)+.0045*u*.6-.002*w
    b=max(b,XC+.0025-abs(math.sin((y-yc)*190+.6))*.0024) if d>.5 else b
    return b+.0016*fn((0,y,z),150,1)+.0008*fn((0,y,z),420,2)
def jag(y,z): return .0011*fn((0,y,z),700,3)+.0006*fn((0,y,z),1700,4)

for it in range(5):
    lim=(.0011 if it>2 else .0022);E=[e for e in bm.edges if e.calc_length()>lim*1.35 and any(XC-.007<v.co.x<XC+.013 for v in e.verts)]
    if E: bmesh.ops.subdivide_edges(bm,edges=E,cuts=1);bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
E=[e for e in bm.edges if e.calc_length()>.0024];bmesh.ops.subdivide_edges(bm,edges=E,cuts=1);bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
fine=[e for e in bm.edges if e.calc_length()>.0005 and all(abs(v.co.x-bite(v.co.y,v.co.z))<.0032 for v in e.verts)];bmesh.ops.subdivide_edges(bm,edges=fine,cuts=1);bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
whole=bm.copy()
bm.normal_update()
for v in bm.verts:
    p=v.co;v.co=p+v.normal*(.00042*fn((p.x*1.,p.y*2.4,p.z*2.4),130,5)+.00020*fn(p,520,6))
kill=[f for f in bm.faces if (lambda c:c.x<bite(c.y,c.z)+jag(c.y,c.z))(f.calc_center_median())];bmesh.ops.delete(bm,geom=kill,context='FACES')

seen=set();best=[]
for f in bm.faces:
    if f in seen: continue
    st=[f];seen.add(f);cur=[]
    while st:
        g=st.pop();cur.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h not in seen: seen.add(h);st.append(h)
    if len(cur)>len(best): best=cur
bs=set(best);bmesh.ops.delete(bm,geom=[f for f in bm.faces if f not in bs],context='FACES');bm.normal_update()
bm.verts.index_update();burn={}
for i,(k,m_) in enumerate(((0,.00030),(1,.0011))):
    ed=[e for e in bm.edges if e.is_boundary and all(v.co.x<XC+.016 for v in e.verts)];N={v:v.normal.copy() for e in ed for v in e.verts};g=bmesh.ops.extrude_edge_only(bm,edges=ed)['geom'];nv=[q for q in g if isinstance(q,bmesh.types.BMVert)]
    for f in [q for q in g if isinstance(q,bmesh.types.BMFace)]: f.material_index=1
    for v in nv: a=math.atan2(v.co.z-zc,v.co.y-yc);n=V((0,math.cos(a),math.sin(a)));v.co+=-n*m_+V((.0002 if k==0 else .0016,0,0))
me=D.meshes.new('croissant_皮');bm.to_mesh(me)
at=me.attributes.new('burn','FLOAT','POINT')
at.data.foreach_set('value',[max(0,1-abs(v.co.x-bite(v.co.y,v.co.z))/.0022)*(.55+.9*max(0,fn(v.co,240,8)+.35)) if v.co.x<XC+.015 else 0. for v in me.vertices]);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))

TURN=5.3;per=170;nk=int(TURN*per);DP=11;vv=[];ff=[];age=[];tk=[]
def layer_s(q): u=max(0,q)/TURN;return .970-.88*u**1.05
def bend(s,a,x):
    d=.05*math.sin(3*a+s*4)+.13*fn((math.cos(a)*s,math.sin(a)*s,x*60),2.6,9)+.10*fn((math.cos(a)*s,math.sin(a)*s,x*90),4.2,10)
    return s+d*math.sin(pi*min(1,s))*1.0
def pos(s,a,x):
    cy,cz,r=skin(x,a);s=bend(s,a,x);return V((x,cy+math.cos(a)*r*s,cz+math.sin(a)*r*s))
for i in range(nk+1):
    q=i/per;a=2*pi*q;s=layer_s(q);p=pos(s,a,XC);xb=bite(p.y,p.z);c=int(q)
    rag=.0009*fn((math.cos(a)*3+q*2.1,math.sin(a)*3,c),1.9,11)+.0005*fn((math.cos(a)*9,math.sin(a)*9,q*3),1.6,12)+.00022*fn((q*31,2,c),1.3,13)
    if fn((q*2.3,5,1),1.,14)>.28: rag-=.0022*(fn((q*2.3,5,1),1.,14)-.28)/.2
    xf=xb+rag+(0 if s<.9 else .0004)
    for j in range(DP):
        t_=j/(DP-1);x=xf+.013*t_**1.4;p=pos(s,a,x);cur=(1-t_)**6*.0007*fn((q*5,1,c),1.,15);cy,cz,_=skin(x,a);n=V((0,math.cos(a),math.sin(a)));vv.append(p+n*cur)
        age.append(max(0,min(1,(1-t_)**9*.62*(.5+1.2*max(0,fn((q*7,3,c),1.,16)+.3))+max(0,s-.80)*2.2)));tk.append(.35+.65*(.5+.5*fn((q*6,9,c),1.,17)))
    if i:
        for j in range(DP-1): k=i*DP+j;ff.append((k-DP,k-DP+1,k+1,k))
def add_web(q0,q1_off,sl,rec,dep,w):
    k0=len(vv);nu,nw=6,7
    for i in range(nu):
        for j in range(nw):
            u=i/(nu-1);t_=j/(nw-1);q=q0+q1_off*u+sl*u;s=layer_s(q0+u);a=2*pi*(q0+sl*(u+.35*math.sin(pi*u)*(1 if rec>.0012 else -1)))
            p=pos(s,a,XC);xb=bite(p.y,p.z)+rec+.0016*math.sin(pi*u)+.0006*fn((u*3,q0*9,1),1.5,18);x=xb+dep*t_;vv.append(pos(s,a,x));age.append(.10*(1-t_));tk.append(w*(.45+.9*abs(u-.5)*2))
            if i and j: k=k0+i*nw+j;ff.append((k-nw-1,k-nw,k,k-1))
for c in range(int(TURN)-1):
    n=[15,14,11,8,5,3][c]
    for i in range(n): add_web(c+(i+R.uniform(-.35,.35))/n,0,R.uniform(-.035,.035),R.uniform(.0005,.0034),R.uniform(.004,.009),R.uniform(.35,.8))
k0=len(vv)
for i in range(9):
    for j in range(48): a=2*pi*j/48;s=.98*(1-i/8);vv.append(pos(max(.001,s),a,XC+.0165-.002*fn((math.cos(a)*s*6,math.sin(a)*s*6,2),1.5,19)));age.append(.55);tk.append(.6)
for i in range(8):
    for j in range(48): a_=k0+i*48+j;b_=k0+i*48+(j+1)%48;ff.append((a_,b_,b_+48,a_+48))
mi=D.meshes.new('croissant_芯');mi.from_pydata([tuple(p) for p in vv],[],ff);mi.attributes.new('burn','FLOAT','POINT').data.foreach_set('value',age);mi.polygons.foreach_set('use_smooth',[True]*len(ff))

def img(p,data): i=D.images.load(p);i.pack();i.name=p.split('/')[-1];i.colorspace_settings.name='Non-Color' if data else 'sRGB';return i
def newmat(n):
    m=D.materials.new(n);m.use_nodes=True;t=m.node_tree;return m,t,t.nodes['Principled BSDF'].inputs
def nd(t,ty,**k):
    n=t.nodes.new('ShaderNode'+ty)
    for a,b in k.items():
        if a[0]!='_' and hasattr(n,a) and not isinstance(b,bpy.types.NodeSocket): setattr(n,a,b)
    for a,b in k.items():
        if a[0]=='_' or a in n.inputs:
            i=n.inputs[int(a[1:]) if a[0]=='_' else a]
            if isinstance(b,bpy.types.NodeSocket): t.links.new(b,i)
            else: i.default_value=b
    return n
def ramp(t,x,a,b,c=0.,d=1.): return nd(t,'MapRange',interpolation_type='SMOOTHSTEP',_0=x,_1=a,_2=b,_3=c,_4=d).outputs[0]
def mix(t,f,a,b,bt='MIX'): return nd(t,'Mix',data_type='RGBA',blend_type=bt,_0=f,_6=a,_7=b).outputs[2]
mc,t,p=newmat('croissant_外皮');im=img(sys.argv[-1]+'/c_diff.jpg',0);nm=img(sys.argv[-1]+'/c_nor.jpg',1);rg=img(sys.argv[-1]+'/c_rough.jpg',1)
oc=nd(t,'TexCoord').outputs['Object'];at=nd(t,'Attribute',attribute_name='burn').outputs['Fac'];col=nd(t,'TexImage',image=im).outputs[0]
n1=nd(t,'TexNoise',Vector=nd(t,'Mapping',Vector=oc,Scale=(.6,1.5,1.5)).outputs[0],Scale=60.,Detail=7.,Roughness=.62).outputs[0];up=nd(t,'SeparateXYZ',Vector=nd(t,'NewGeometry').outputs['Normal']).outputs[2]
col=mix(t,nd(t,'Math',operation='MULTIPLY',_0=ramp(t,n1,.46,.68,0.,.85),_1=ramp(t,up,-.2,.75,.25,1.)).outputs[0],col,(.46,.27,.17,1),'MULTIPLY')
col=mix(t,ramp(t,n1,.42,.26,0.,.35),col,(1.,.72,.36,1),'SOFT_LIGHT');col=mix(t,nd(t,'Math',operation='MULTIPLY',_0=at,_1=.72,use_clamp=True).outputs[0],col,(.085,.030,.010,1));t.links.new(col,p['Base Color'])
n2=nd(t,'TexNoise',Vector=oc,Scale=900.,Detail=5.).outputs[0];vo=nd(t,'TexVoronoi',feature='DISTANCE_TO_EDGE',Vector=nd(t,'VectorMath',operation='ADD',_0=nd(t,'Mapping',Vector=oc,Scale=(1,1.8,1.8)).outputs[0],_1=nd(t,'VectorMath',operation='SCALE',_0=nd(t,'TexNoise',Vector=oc,Scale=170.,Detail=4.).outputs[1],Scale=.006).outputs[0]).outputs[0],Scale=150.).outputs[0]
hh=nd(t,'Math',operation='ADD',_0=nd(t,'Math',operation='MULTIPLY',_0=n2,_1=.35).outputs[0],_1=ramp(t,vo,0.,.07)).outputs[0];nn=nd(t,'NormalMap',Color=nd(t,'TexImage',image=nm).outputs[0],Strength=1.1).outputs[0];t.links.new(nd(t,'Bump',Strength=.38,Distance=.00035,Height=hh,Normal=nn).outputs[0],p['Normal'])
t.links.new(nd(t,'Math',operation='ADD',_0=nd(t,'Math',operation='MULTIPLY',_0=nd(t,'TexImage',image=rg).outputs[0],_1=.75).outputs[0],_1=ramp(t,n2,.35,.65,-.08,.10)).outputs[0],p['Roughness']);p['Coat Weight'].default_value=.22;p['Coat Roughness'].default_value=.22
mk,t,p=newmat('croissant_芯');oc=nd(t,'TexCoord').outputs['Object'];at=nd(t,'Attribute',attribute_name='burn').outputs['Fac'];n1=nd(t,'TexNoise',Vector=oc,Scale=330.,Detail=6.).outputs[0]
base=mix(t,ramp(t,n1,.35,.68),(.93,.68,.40,1),(.80,.47,.20,1));t.links.new(mix(t,ramp(t,at,.12,.95),base,(.30,.115,.032,1)),p['Base Color']);p['Roughness'].default_value=.58;p['Subsurface Weight'].default_value=.45;p['Subsurface Radius'].default_value=(.0024,.0011,.0004);p['Subsurface Scale'].default_value=1.
t.links.new(nd(t,'Bump',Strength=.45,Distance=.0003,Height=nd(t,'TexNoise',Vector=oc,Scale=1500.,Detail=4.).outputs[0]).outputs[0],p['Normal'])
me.materials.append(mc);me.materials.append(mk);mi.materials.append(mk)
def put(n,d):
    o=D.objects.new(n,d);C.objects.link(o);o.parent=root;return o
put('croissant_皮',me);o=put('croissant_芯',mi);g=o.vertex_groups.new(name='厚')
for i,w in enumerate(tk): g.add([i],max(.05,min(1,w)),'REPLACE')
q=o.modifiers.new('厚','SOLIDIFY');q.thickness=.00062;q.offset=0;q.vertex_group='厚';q.thickness_vertex_group=.15

whole.faces.ensure_lookup_table();wb=BT.FromBMesh(whole);wu=whole.loops.layers.uv.active
def flake(ctr,n,size,lift,ang,sd,free=False):
    tx=V((1,0,0)).cross(n);tx=(tx.normalized() if tx.length>.1 else V((0,1,0)));ty=n.cross(tx);tx,ty=tx*math.cos(ang)+ty*math.sin(ang),ty*math.cos(ang)-tx*math.sin(ang);nr,na=6,34;P=[];U=[];B=[]
    for i in range(nr+1):
        for k in range(na if i else 1):
            a=2*pi*k/na;rr=size*i/nr*(1+.75*MN.noise(V((math.cos(a)*1.2+sd,math.sin(a)*1.2,1)))+.28*MN.noise(V((math.cos(a)*3.1+sd,math.sin(a)*3.1,3)))+.12*MN.noise(V((math.cos(a)*8+sd,math.sin(a)*8,5))));u=rr*math.cos(a);w=rr*math.sin(a)*.62;h=wb.ray_cast(ctr+tx*u+ty*w+n*.004,-n,.012)
            if not h[0]: return None
            f=whole.faces[h[2]];L=f.loops;q_=bct(h[0],*[l.vert.co for l in L],*[V((*l[wu].uv,0)) for l in L]);k_=max(0,u/size+.55)/1.55
            P.append((ctr+tx*u+ty*w+n*((h[0]-ctr).dot(n)+.00012+lift*k_**2.2*(1+.5*MN.noise(V((w*300,sd,0)))))) if not free else V((u,w,(h[0]-ctr).dot(n)*1.2+lift*(u/size)**2*(.6+.7*MN.noise(V((w*260,sd,u*200)))))));U.append(q_.xy);B.append(.75*(i/nr)**4*(.4+.9*abs(MN.noise(V((a*2,sd,0))))))
    if max((x-U[0]).length for x in U)>.09: return None
    F=[(0,1+k,1+(k+1)%na) for k in range(na)]+[(1+(i-1)*na+k,1+i*na+k,1+i*na+(k+1)%na,1+(i-1)*na+(k+1)%na) for i in range(1,nr) for k in range(na)];return P,U,B,F
def tomesh(n,L):
    P=[];U=[];B=[];F=[]
    for p_,u,b_,f in L: k=len(P);P+=p_;U+=u;B+=b_;F+=[tuple(k+i for i in q_) for q_ in f]
    m_=D.meshes.new(n);m_.from_pydata([tuple(x) for x in P],[],F);ul=m_.uv_layers.new(name=me.uv_layers[0].name);ul.data.foreach_set('uv',[c for f in F for i in f for c in U[i]]);m_.attributes.new('burn','FLOAT','POINT').data.foreach_set('value',B);m_.polygons.foreach_set('use_smooth',[True]*len(F));m_.materials.append(mc);return m_
FA=[f for f in whole.faces];wt=[f.calc_area() for f in FA];L=[]
for _ in range(4000):
    f=R.choices(FA,wt)[0];c=f.calc_center_median();near=c.x<XC+.016
    if c.x<bite(c.y,c.z)+.0022 or f.normal.z<-.2 or (not near and R.random()<.93): continue
    k=flake(c,f.normal.copy(),R.uniform(.0016,.0045),R.choice((.0003,.0006,.0010,.0018 if near else .0009)),R.choice((pi/2,-pi/2,pi,0))+R.gauss(0,.5),R.uniform(0,99))
    if k: L.append(k)
    if len(L)>=62: break
o=put('croissant_翘片',tomesh('croissant_翘片',L));q=o.modifiers.new('厚','SOLIDIFY');q.thickness=.00016;q.offset=1
n=0
for _ in range(900):
    f=R.choices(FA,wt)[0];k=flake(f.calc_center_median(),f.normal.copy(),(R.uniform(.0030,.0055) if n<5 else R.uniform(.0009,.0024)),R.uniform(-.0012,.0016),R.uniform(0,6),R.uniform(0,99),True)
    if not k: continue
    lo=min(p_.z for p_ in k[0]);k=([p_-V((0,0,lo)) for p_ in k[0]],)+k[1:];o=put('croissant_渣%02d'%n,tomesh('croissant_渣%02d'%n,[k]));q=o.modifiers.new('厚','SOLIDIFY');q.thickness=.00018;q.offset=1
    a=R.gauss(pi,.75);d=abs(R.gauss(0,.017))+.004;o.location=(XC-.002+d*math.cos(a),yc+.0+d*1.7*math.sin(a),0);o.rotation_euler=(R.gauss(0,.12),R.gauss(0,.12),R.uniform(0,6));n+=1
    if n==40: break
P=[v.co for v in me.vertices];print('## 尺寸',[round(max(p[i] for p in P)-min(p[i] for p in P),4) for i in range(3)],'x',min(p.x for p in P),max(p.x for p in P),'断口中心',(XC,yc,zc),'面',len(me.polygons),len(mi.polygons),'翘片',len(L),'渣',n)
D.libraries.write(OUT,{C},fake_user=True,compress=True);print('## 存',OUT)
