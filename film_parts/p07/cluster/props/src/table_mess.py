"""render script"""
import bpy,os
HERE=os.path.dirname(os.path.abspath(__file__));C=bpy.data.collections.new('table_mess');bpy.context.scene.collection.children.link(C);exec(compile(open(HERE+'/_kit22.py',encoding='utf-8').read(),'_kit22.py','exec'))
R=random.Random(2212);TB=D.objects['TABLE'];T_=[TB,*TB.children_recursive]
for o in T_:
    for c in list(o.users_collection): c.objects.unlink(o)
    C.objects.link(o)
for o in list(D.objects):
    if o not in T_: D.objects.remove(o)
TB.name='table_mess';TB.location=(0,0,0);TB.rotation_euler=(0,0,0);TB.animation_data_clear();up()
for n in('IPAD_SCREEN',):
    o=D.objects.get(n)
    if o: D.objects.remove(o)
def lump(vs,fs,c,s,seed,flat=.6,n=1):
    b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=max(1,n),radius=1);e=Euler((R.uniform(0,6),R.uniform(0,6),R.uniform(0,6))).to_matrix();i0=len(vs)
    for v in b.verts: q=v.co*(1+.45*N3.noise(v.co*1.7+V((seed*3.1,seed*.7,0))));vs.append(V(c)+e@V((q.x,q.y,q.z*flat))*s)
    fs+=[tuple(i0+v.index for v in f.verts) for f in b.faces];b.free()
def crumbmat():
    m=D.materials.get('d22_面包渣')
    if not m: m=M('d22_面包渣',(.62,.38,.16),.85);q=NT(m);q.put('Base Color',q.mix(q.map(q.noise(q.geo('Position'),180,1),.4,.62),(.74,.52,.27),(.34,.15,.05)))
    return m

cl_=D.objects['亚麻桌布']
def linen():
    dg=bpy.context.evaluated_depsgraph_get()
    for q in list(cl_.modifiers):
        if q.type=='SOLIDIFY': q.show_viewport=False
    for q in cl_.modifiers:
        if q.type=='SUBSURF': q.levels=q.render_levels=2
    up();dg=bpy.context.evaluated_depsgraph_get();me=D.meshes.new_from_object(cl_.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg);cl_.modifiers.clear();cl_.data=me;mw=cl_.matrix_world;foot=[]
    for o in TB.children_recursive:
        if o.type=='MESH' and o!=cl_ and not o.name.startswith(('茶几','d22_','pr_dew','pr_runs')):
            P=[o.matrix_world@V(c) for c in o.bound_box];z0=min(p.z for p in P)
            if z0<.475: foot.append((sum(p.x for p in P)/8,sum(p.y for p in P)/8,max(max(p.x for p in P)-min(p.x for p in P),max(p.y for p in P)-min(p.y for p in P))/2*.93))
    n=len(me.vertices);no=[v.normal.copy() for v in me.vertices]
    for i,v in enumerate(me.vertices):
        p=mw@v.co;q=V((p.x,p.y,p.z*.8));w=N3.noise_vector(q*3.1)*.07;a=1-abs(N3.noise((q+w)*7.5+V((3,1,0))))*2.6;b=1-abs(N3.noise((q+w*1.4)*17+V((7,2,0))))*2.4;h=.0042*max(0,a)**5*max(0,.5+N3.noise(q*3+V((9,0,0)))*1.6)+.0016*max(0,b)**4*max(0,.35+N3.noise(q*6+V((0,9,0)))*1.6)+.0012*N3.noise(q*11);k=1.
        if p.z>.44:
            for x,y,r in foot:
                d=math.hypot(p.x-x,p.y-y)-r
                if d<.030: k=min(k,max(0.,d/.030))
            h=max(-.0004,h)
        v.co+=mw.inverted().to_3x3()@((mw.to_3x3()@no[i]).normalized()*h*k)*(1 if (mw.to_3x3()@no[i]).z>-.2 else -1)
    me.shade_smooth();m=cl_.data.materials[0];t=NT(m);l2=tex('rough_linen','diff',False)
    for q in m.node_tree.nodes:
        if q.type=='TEX_IMAGE' and q.projection=='BOX' and q.image and 'diff' in q.image.name: q.image=l2
    g=lum(t,boxt(t,l2,.35));t.bump(g,.0009,.8)

    x=t.crd();t.put('Base Color',t.mix(t.map(t.noise(t.scale(x,(1,46,1)),16,2),.70,.73,0,.5),t.get('Base Color'),(.58,.53,.44)))
linen();up()

def cups():
    for m in D.materials:
        if m.name.startswith('pr_cupin_'):
            t=NT(m);p=t.crd();oi=t.n('ShaderNodeObjectInfo').outputs['Random'];s=t.xyz(p);an=t.m('MULTIPLY',oi,6.283);u=t.m('ADD',t.m('MULTIPLY',s[0],t.m('COSINE',an)),t.m('MULTIPLY',s[1],t.m('SINE',an)));n=t.m('MULTIPLY',t.m('SUBTRACT',t.noise(p,48,5,.6),.5),.012);h=t.m('ADD',t.m('ADD',s[2],t.m('MULTIPLY',u,.30)),n);dirt=t.noise(p,150,5,.7)
            film=t.m('MULTIPLY',t.map(h,.030,.045,1,0),t.map(dirt,.3,.7,.10,.34));edge=t.m('MULTIPLY',t.map(t.m('ABSOLUTE',t.m('SUBTRACT',h,.0415)),.0002,.0016,1,0),t.map(t.noise(p,38,3),.38,.62,.1,.8));ed2=t.m('MULTIPLY',t.map(t.m('ABSOLUTE',t.m('SUBTRACT',h,.026)),.0002,.0011,1,0),t.map(t.noise(p,29,3),.42,.6,0,.6));bot=t.m('MULTIPLY',t.map(t.m('ADD',s[2],n),.0085,.017,1,0),.9)
            f=t.m('MAXIMUM',t.m('MAXIMUM',film,edge),t.m('MAXIMUM',ed2,bot));t.put('Base Color',t.mix(f,(.83,.82,.785),(.115,.045,.014)));t.put('Roughness',t.m('ADD',.09,t.m('MULTIPLY',f,.35)))
    t=NT(D.materials['pr_porcelain0']);p=t.crd();c=t.get('Base Color');c=t.mix(t.map(t.noise(p,60,5,.7),.55,.80,0,.35),c,(.62,.55,.45));t.put('Base Color',c);t.bump(t.noise(p,42,2),.0006,.25)

    for i,o in enumerate(o for o in D.objects if o.type=='EMPTY' and o.name.startswith('pr_cup.')): o.rotation_euler[2]+=random.Random(i+5).uniform(-.9,.9)
cups()

def toast():
    for o in D.objects:
        if o.type=='MESH' and o.name.startswith('pr_wedge'):
            me=o.data;P=np.array([v.co for v in me.vertices]);zt=P[:,2].max();zb=P[:,2].min();c=(P.max(0)+P.min(0))/2;rm=np.hypot(P[:,0]-c[0],P[:,1]-c[1]).max()
            for v in me.vertices:
                r=math.hypot(v.co.x-c[0],v.co.y-c[1])/rm;k=max(0,(v.co.z-zb)/(zt-zb)-.70)/.30;v.co.z+=k**1.2*(.0125*max(0,r-.42)**1.7*(1+.6*N3.noise(v.co*24))-.0025*(1-r))
toast();up()

STACK=[bvh(cl_)]+[bvh(o) for o in TB.children_recursive if o.type=='MESH' and o!=cl_ and not o.name.startswith(('茶几','d22_','pr_dew','pr_runs','pr_drip','pr_crumb'))]
def z(x,y): return max([h[0].z for b in STACK if (h:=b.ray_cast(V((x,y,1.2)),V((0,0,-1))))[0]] or [.455])
def zc(x,y): h=STACK[0].ray_cast(V((x,y,1.2)),V((0,0,-1)));return h[0].z if h[0] else .455
REP=[]
def put(me,n,x,y,rz=0,rx=0,ry=0,s=1.,dz=0,par=None):
    o=link(D.objects.new(n,me),TB);E=Euler((rx,ry,rz)).to_matrix().to_4x4()@Matrix.Scale(s,4);co=[E@v.co for v in me.vertices];zm=min(c.z for c in co);best=-9
    for c in co[::max(1,len(co)//700)]:
        if c.z<zm+.018: best=max(best,z(x+c.x,y+c.y)-c.z)
    o.matrix_basis=Matrix.Translation((x,y,best+.0002))@E;up();STACK.append(bvh(o));REP.append((n,round((best+zm-zc(x,y))*1000)));return o
def cut(me,co,no,cap=None,rough=.0):
    b=bmesh.new();b.from_mesh(me);r=bmesh.ops.bisect_plane(b,geom=b.verts[:]+b.edges[:]+b.faces[:],plane_co=co,plane_no=no,clear_outer=True);e=[q for q in r['geom_cut'] if isinstance(q,bmesh.types.BMEdge)];f=bmesh.ops.holes_fill(b,edges=e,sides=0)['faces'];q=me.copy();q.materials.append(cap);k=len(q.materials)-1
    for x in f: x.material_index=k
    t=bmesh.ops.triangulate(b,faces=f)['faces']
    if rough:
        es=list({x for g in t for x in g.edges if all(l in t for l in x.link_faces)});bmesh.ops.subdivide_edges(b,edges=list({x for g in t for x in g.edges}),cuts=5,use_grid_fill=True);nn=V(no).normalized()
        for v in b.verts:
            if v.link_faces and all(l.material_index==k for l in v.link_faces): v.co+=nn*(N3.noise(v.co*260)*rough+N3.noise(v.co*90)*rough*1.3-rough*.6)
    b.to_mesh(q);b.free();return center(q)

cr=M('d22_可颂芯',(.80,.62,.36),.8,Subsurface_Weight=.25,Subsurface_Radius=(.006,.004,.002));t=NT(cr);p=t.crd();t.put('Base Color',t.mix(t.map(t.edge(p,210),.0,.35),(.50,.30,.11),(.86,.70,.44)));t.bump(t.edge(p,210),.0022,1.);t.bump(t.noise(p,500,4),.0008,.8);tea=ph('tea_set_01');put(center(tea['tea_set_01_saucer_circular_03']),'ph_碟',-.385,-.272,.4);c0=ph('croissant')['croissant'];a=cut(c0,(.012,0,0),(1,.25,.1),cr,.004);o=put(a,'ph_可颂',-.393,-.268,.7,s=.80);b=cut(c0,(.050,0,0),(-1,.3,0),cr,.004);put(b,'ph_可颂头',-.338,-.318,2.3,.35,.2,s=.80)
fl=c0.materials[0];vs=[];fs=[];crm=crumbmat()
for k in range(120):
    x,y=-.375+R.gauss(0,.055),-.275+R.gauss(0,.045)
    if x<-.62 or y<-.355: continue
    s=R.uniform(.0008,.0042)*(R.random()**.7);h=z(x,y)+(.007 if math.hypot(x+.385,y+.272)<.045 else .013 if math.hypot(x+.385,y+.272)<.075 else .0006);n=6;i0=len(vs);an=R.uniform(0,6);tz=R.uniform(-.5,.5)
    for i in range(n): q=2*PI*i/n+an;r=s*R.uniform(.6,1.2);vs.append((x+r*math.cos(q),y+r*math.sin(q)*.6,h+.0006+r*tz*math.cos(q)))
    vs.append((x,y,h+.0009+s*.25));fs+=[(i0+i,i0+(i+1)%n,i0+n) for i in range(n)]
mesh('d22_酥皮屑',vs,fs,crm,False,TB)

put(center(tea['tea_set_01_teapot_01']),'ph_茶壶',.560,.265,2.5);tl=tea['tea_set_01_teapot_01_lid'];o=link(D.objects.new('ph_茶壶盖',center(tl)),TB);tp_=max((D.objects['ph_茶壶'].matrix_basis@v.co).z for v in D.objects['ph_茶壶'].data.vertices);o.location=(.560,.265,tp_-.0085);o.rotation_euler=(0,.03,.9)
put(center(tea['tea_set_01_sugar_cup_01']),'ph_糖罐',-.505,-.140,.5);put(center(tea['tea_set_01_sugar_cup_01_lid']),'ph_糖罐盖',-.592,-.212,1.1,.30,0);put(center(tea['tea_set_01_cup_small_01']),'ph_倒了的茶杯',-.238,.022,.6,math.radians(94),.0)
le=ph('lemon')['lemon'];put(center(le),'ph_柠檬',-.072,.268,.8);lc=M('d22_柠檬肉',(.86,.74,.26),.22,Subsurface_Weight=.5,Subsurface_Radius=(.006,.005,.002));t=NT(lc);p=t.crd();t.bump(t.edge(p,190),.0009,.8)
b=cut(le,(0,.003,0),(0,1,0),lc,.0);put(b,'ph_柠檬半',-.045,-.082,1.9,math.radians(68),0)
g=ph('round_spectacles')['round_spectacles'];put(center(g),'ph_眼镜',-.555,-.272,-.22,s=.86)
st=ph('stationery_supplies');wd=M('d22_断木',(.70,.50,.30),.85);put(center(st['stationery_supplies_pencil_old']),'ph_铅笔短',.045,-.338,.35);us=st['stationery_supplies_pencil_used'];put(cut(us,(-.004,0,0),(1,.15,.2),wd,.0016),'ph_断铅笔a',.120,-.347,-.25);put(cut(us,(-.004,0,0),(-1,-.15,-.2),wd,.0016),'ph_断铅笔b',.182,-.336,.7);put(center(st['stationery_supplies_eraser']),'ph_橡皮',.232,-.350,-.5);put(center(st['stationery_supplies_pen_blue']),'ph_圆珠笔',-.255,-.352,.10)
nt=ph('office_notepads');put(center(nt['office_notepads_sticky_stack']),'ph_便签',.358,-.338,.28,s=.72);sh=nt['office_notepads_sticky_sheet'];sh=center(sh)
if len(sh.vertices)<60:
    b=bmesh.new();b.from_mesh(sh);bmesh.ops.subdivide_edges(b,edges=b.edges[:],cuts=9,use_grid_fill=True);b.to_mesh(sh);b.free()
for v in sh.vertices: v.co.z+=7*max(0,v.co.y+.012)**2+.0015*N3.noise(v.co*40)
put(sh,'ph_便签纸',.452,-.030,-.5,s=.72)

pm=M('d22_糖包',(.84,.83,.79),.75);t=NT(pm);u=t.xyz(t.crd('UV'));c=t.mix(t.map(t.m('ABSOLUTE',t.m('SUBTRACT',u[1],.5)),.24,.25,1,0),(.84,.83,.79),(.30,.13,.09));c=t.mix(t.map(t.m('ABSOLUTE',t.m('SUBTRACT',u[1],.5)),.035,.03),c,(.84,.80,.70));t.put('Base Color',c);t.bump(t.edge(t.crd('UV'),9),-.0008,.6);t.bump(t.noise(t.crd(),600,3),.0002,.6)
def packet(x,y,a,torn,seed,dz=0):
    nu,nv=26,34;W,H=.041,.062;vs=[];uv=[];fs=[]
    for sd in(0,1):
        for j in range(nv+1):
            for i in range(nu+1):
                p,q=(i/nu-.5)*2,(j/nv-.5)*2;ed=max(0,1-p**6)*max(0,1-(abs(q)/.88)**8) if abs(q)<.88 else 0;pf=(.0011 if torn else .0030)*ed*(1+.5*N3.noise(V((p*2,q*2,seed))));cr_=.0012*N3.noise(V((p*3+q,q*4,seed*2.1)))+.0005*N3.noise(V((p*9,q*9,seed)));yy=q*H/2
                if torn and q>.62: yy=min(yy,H/2*(.70+.16*N3.noise(V((p*2.5,seed,1)))+.05*N3.noise(V((p*11,seed,2)))+.05*sd));pf+=.0026*(1-p*p)*(q-.62)/.38
                vs.append((p*W/2,yy,.0022+cr_+(pf if sd==0 else -.25*pf)+(.0025*max(0,abs(p)-.6)**2*8 if torn else 0)));uv.append((i/nu,j/nv))
        fs+=[(f if sd==0 else f[::-1]) for f in srf(nv+1,nu+1,sd*(nu+1)*(nv+1))]
    me=D.meshes.new('糖包');me.from_pydata(vs,[],[f[::-1] for f in fs]);me.materials.append(pm);ul=me.uv_layers.new()
    for l in me.loops: ul.data[l.index].uv=uv[l.vertex_index]
    me.shade_smooth();return put(me,'d22_糖包',x,y,a,dz=dz)
for k,(x,y,a,tn) in enumerate(((-.440,-.052,.3,1),(-.408,-.085,1.5,1),(-.345,-.165,-.5,0),(-.605,-.095,1.2,0),(-.310,-.120,2.2,1),(.410,-.038,.9,1),(.035,.340,-.4,0),(.470,.030,2.0,1))): packet(x,y,a,tn,k*3.7+1)
sg=M('d22_糖',(.92,.92,.90),.25,Subsurface_Weight=.3);vs=[];fs=[]
for k in range(700):
    c=((-.425,-.072),(-.310,-.12),(.415,-.045))[k%3];x,y=c[0]+R.gauss(0,.016)*(1+(k%7==0)),c[1]+R.gauss(0,.013);s=R.uniform(.0002,.00042);h=z(x,y)+s;e=Euler((R.random()*3,R.random()*3,0)).to_matrix();i0=len(vs);vs+=[V((x,y,h))+e@V((a*s,b*s,d*s)) for a in(-1,1) for b in(-1,1) for d in(-1,1)];fs+=[tuple(i0+q for q in f) for f in((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3))]
mesh('d22_撒的糖',vs,fs,sg,False,TB)

ht=[M('d22_发圈黑',(.018,.017,.018),.8),M('d22_发圈红',(.30,.03,.035),.75)]
for m_ in ht: t=NT(m_);w=t.n('ShaderNodeTexWave',bands_direction='DIAGONAL');t.set(w,0,t.crd());w.inputs['Scale'].default_value=260;t.bump(w.outputs[1],.0005,.8)
for k,(x,y,m_) in enumerate(((-.300,-.075,0),(.140,-.052,1))):
    vs=[];fs=[];n=120;P=[]
    for i in range(n+1): a=2*PI*i/n;r=.0215*(1+.16*math.cos(2*a+k)+.08*math.sin(3*a));P.append((x+r*math.cos(a),y+r*math.sin(a)*.85,z(x+r*math.cos(a),y+r*math.sin(a)*.85)+.0020+.0016*max(0,math.sin(a*2+k))))
    tube(vs,fs,P,[.0019+.0002*math.sin(i*.9) for i in range(n+1)],9);mesh('d22_发圈',vs,fs,ht[m_],True,TB)
ck=M('d22_软木',(.55,.36,.19),.85);t=NT(ck);p=t.crd();t.put('Base Color',t.mix(t.map(t.noise(p,190,4,.7),.40,.62),(.24,.12,.05),(.62,.43,.24)));t.bump(t.noise(p,260,4),.0007,.8);vs=[];fs=[];tube(vs,fs,[(-.023,0,0),(-.021,0,0),(-.004,0,0),(.004,0,0),(.007,0,0),(.017,0,0),(.0215,0,0),(.023,0,0)],[.0145,.0158,.0128,.0112,.0140,.0162,.0140,.006],28);me=D.meshes.new('软木塞');me.from_pydata([tuple(v) for v in vs],[],fs);me.materials.append(ck);me.shade_smooth();put(me,'d22_软木塞',.085,-.055,.6)
af=M('d22_金箔',(.72,.52,.20),.28,1.);t=NT(af);t.bump(t.edge(t.crd(),240),-.0009,.9);n=34;vs=[V(((i/n-.5)*.052,(j/n-.5)*.040,.006*abs(N3.noise(V((i*.16,j*.16,2))))+.0035*N3.noise(V((i*.4,j*.4,5)))+.010*max(0,abs(i/n-.5)*2-.55)**1.5)) for i in range(n+1) for j in range(n+1)];me=D.meshes.new('铝箔');me.from_pydata([tuple(v) for v in vs],[],srf(n+1,n+1));me.materials.append(af);me.shade_smooth();put(me,'d22_瓶口箔',-.395,.345,.8)
tk=M('d22_牙签',(.74,.58,.36),.7);vs=[];fs=[]
for x,y,a in((.350,-.020,.4),(.325,-.040,-.7),(.02,-.095,1.3)): d=V((math.cos(a),math.sin(a),0))*.034;c=V((x,y,z(x,y)+.0016));tube(vs,fs,[c-d,c-d*.85,c,c+d*.85,c+d],[.0003,.0010,.0011,.0010,.0003],8)
mesh('d22_牙签',vs,fs,tk,True,TB);tm=D.materials['d22_纸巾']
for k,(x,y,r) in enumerate(((-.405,-.170,.019),(.505,.165,.021))): o=crumple(91+k*5,tm,(0,0,0),r,(.16,.17),True,'d22_桌上纸团');me=o.data;D.objects.remove(o);o=put(me,'d22_桌上纸团',x,y,k*1.3);s=o.modifiers.new('s','SOLIDIFY');s.thickness=.00024

print('## 落点离布毫米',REP)

t=NT(D.materials['pr_silver']);p=t.crd();c=t.get('Base Color');f=t.map(t.noise(p,13,5,.6),.42,.70);t.put('Base Color',t.mix(t.m('MULTIPLY',f,.55),c,(.55,.43,.27)));t.put('Roughness',t.m('ADD',t.get('Roughness'),t.m('MULTIPLY',t.map(t.noise(p,70,5,.7),.42,.66),.20),None,True))
for i in D.images:
    if i.size[0]>2048: i.scale(2048,int(2048*i.size[1]/i.size[0]))
up();print('## 桌上件数',len([o for o in TB.children if o.name not in('茶几',)])+13)
finish('table_mess',os.path.join(HERE,'../table_mess.blend'))
