"""render script"""
import sys,os,math,random
HERE=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.dirname(HERE),os.path.join(HERE,'..','..','lib')]
import bpy,bmesh
from mathutils import Vector,Matrix,Euler,Quaternion,noise
import s15kit as K,text3d as T
N=530;S=K.start(N);D=bpy.data;V=Vector;rad=math.radians;ease=K.ease;O=D.objects
def clamp(x,a=0.,b=1.):return max(a,min(b,x))
def lerp(a,b,t):return a+(b-a)*t
def link(o):S.collection.objects.link(o);return o
def empty(n,loc=(0,0,0),parent=None):o=link(O.new(n,None));o.location=loc;o.parent=parent;return o
def keys(o,frames,fn,scale=False):
    """render script"""
    o.rotation_mode='XYZ'
    for f in frames:
        r=fn(f);o.location=r[0];o.rotation_euler=r[1];o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
        if scale:o.scale=(r[2],)*3 if not hasattr(r[2],'__len__') else r[2];o.keyframe_insert('scale',frame=f)
    K.linear(o)
def val(block,prop,frames,fn):
    for f in frames:setattr(block,prop,fn(f));block.keyframe_insert(prop,frame=f)
for c in('门厅','门厅地面','行李箱','购物袋','围巾','兰花'):
    for o in [q for q in D.collections[c].all_objects if q]:o.hide_render=True
for o in O['pr_mini_phone'].children_recursive:o.hide_render=True
AMEN=155;GO=148;JOY=184;RUG=.0195

P=V((-1.15,-1.0,RUG));UP=V((-.15,-.9887,0));RT=V((UP.y,-UP.x,0));YAW=math.atan2(UP.y,UP.x)-math.pi/2
W=lambda x,y,z=0:P+RT*x+UP*y+V((0,0,z))
def emi(name,col,s,img=None):
    m=D.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();o=nt.nodes.new('ShaderNodeOutputMaterial');e=nt.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(*col,1);e.inputs[1].default_value=s
    b=nt.nodes.new('ShaderNodeBsdfGlossy');b.inputs[0].default_value=(.07,.07,.072,1);sm=nt.nodes.new('ShaderNodeTexImage');sm.image=D.images['smudge.png'];sm.projection='BOX';so=nt.nodes.new('ShaderNodeTexCoord');sv=nt.nodes.new('ShaderNodeVectorMath');sv.operation='SCALE';sv.inputs['Scale'].default_value=4.2;nt.links.new(so.outputs['Object'],sv.inputs[0]);nt.links.new(sv.outputs[0],sm.inputs[0]);sr=nt.nodes.new('ShaderNodeMapRange');sr.inputs[3].default_value=.035;sr.inputs[4].default_value=.60;nt.links.new(sm.outputs[0],sr.inputs[0]);nt.links.new(sr.outputs[0],b.inputs[1]);a=nt.nodes.new('ShaderNodeAddShader')
    if img:t=nt.nodes.new('ShaderNodeTexImage');t.image=img;t.extension='EXTEND';nt.links.new(t.outputs[0],e.inputs[0])
    nt.links.new(e.outputs[0],a.inputs[0]);nt.links.new(b.outputs[0],a.inputs[1]);nt.links.new(a.outputs[0],o.inputs[0]);return m
def quad(name,x0,y0,x1,y1,z,m,parent,uv=None):
    me=D.meshes.new(name);me.from_pydata([(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],[],[(0,1,2,3)]);u=me.uv_layers.new(name='UV');uv=uv or((0,0),(1,0),(1,1),(0,1))
    for i in range(4):u.data[i].uv=uv[i]
    me.materials.append(m);o=link(O.new(name,me));o.parent=parent;return o
def label(txt,h,loc,m,parent,font='NotoSansSC-Regular.otf',align='CENTER'):
    c=D.curves.new('ui','FONT');c.body=txt;c.font=T.font(font);c.size=h;c.align_x=align;c.align_y='CENTER';c.materials.append(m);o=link(O.new('ui',c));o.location=loc;o.parent=parent;o.visible_shadow=False;return o
def strip(name,pts,w,z,m,parent,closed=False):
    c=D.curves.new(name,'CURVE');c.dimensions='3D';c.bevel_depth=w/2;c.bevel_resolution=0;s=c.splines.new('POLY');s.points.add(len(pts)-1)
    for q,p in zip(s.points,pts):q.co=(p[0],p[1],p[2] if len(p)>2 else 0,1)
    s.use_cyclic_u=closed;c.materials.append(m);o=link(O.new(name,c));o.location=(0,0,z);o.scale=(1,1,.05) if z else(1,1,1);o.parent=parent;return o

ph=O['pr_iphone'];ph.rotation_mode='XYZ';dv=O['pr_device.001'];bb=[V(c) for c in dv.bound_box];X0,X1=min(v.x for v in bb),max(v.x for v in bb);Y0,Y1=min(v.y for v in bb),max(v.y for v in bb);Z1=max(v.z for v in bb)
dev=O['pr_dev.001'];dev.scale=(1,1,.82);b=.0014;x0,x1,y0,y1=X0+b,X1-b,Y0+b,Y1-b;zs=Z1+.0003;SW,SH=x1-x0,y1-y0
IMG=D.images['phone_call.jpg'];MS=emi('scr_call',(1,1,1),.20,IMG);quad('scr_call',x0,y0,x1,y1,zs,MS,dev)
def cover(v0,v1,u0=.06,u1=.94):quad('scr_cover',x0+u0*SW,y0+v0*SH,x0+u1*SW,y0+v1*SH,zs+.0002,MS,dev,((.03,v0),(.03,v0),(.03,v1),(.03,v1)))
cover(.76,.90);cover(.955,.99,.06,.30)
MW=emi('ui_white',(1,1,1),.34);MG=emi('ui_grey',(.72,.72,.78),.24);cx=(x0+x1)/2
label('Wilson',.0098,(cx,y0+.853*SH,zs+.0004),MW,dev);label('2:14',.0036,(x0+.17*SW,y0+.972*SH,zs+.0004),MW,dev)
for s in range(0,22):
    o=label(f'41:{17+s:02d}',.0056,(cx,y0+.794*SH,zs+.0004),MG,dev);K.show([o],None if s==0 else 1+30*s,1+30*(s+1) if s<21 else None)

rw=random.Random(4);bars=[]
for i in range(23):
    q=quad('wave',-.00055,-.5,.00055,.5,0,MG,dev);q.location=(cx+(i-11)*.0021,y0+.60*SH,zs+.0004);bars.append(q)
    for f in range(0,330,2):
        a=.0011+.0012*rw.random()**2
        if AMEN<=f<=AMEN+26:a=.003+.016*rw.random()*math.exp(-abs(i-11)/8)*math.sin(math.pi*(f-AMEN)/27)
        if f>=JOY:a=.0015+.007*rw.random()
        q.scale=(1,a,1);q.keyframe_insert('scale',frame=f)
    K.linear(q)

for o in O['pr_ipad'].children_recursive:o.hide_render=True
HERO=os.path.normpath(os.path.join(HERE,'..','..','hero','cupphone.blend'))
with D.libraries.load(HERO,link=False) as (a_,b_):b_.collections=['HERO_tablet']
S.collection.children.link(b_.collections[0]);bpy.context.view_layer.update()
ip=O['tablet_root'];ip.rotation_mode='XYZ';ip['tilt']=0.;dp=O['tablet_screen'];dp['screen_power']=0.;a0,a1,b0,b1=-.1117,.1117,-.0838,.0838;zp=.0003
CX,CY=(a0+a1)/2,(b0+b1)/2
def mapmat(name,col,s):
    """render script"""
    m=emi('图_'+name,col,s);nt=m.node_tree;L=nt.links;out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL');sh=out.inputs[0].links[0].from_socket
    tc=nt.nodes.new('ShaderNodeTexCoord');tc.object=dp;sp=nt.nodes.new('ShaderNodeSeparateXYZ');L.new(tc.outputs['Object'],sp.inputs[0]);prev=None
    for k,c,h in((0,CX,(a1-a0)/2),(1,CY,(b1-b0)/2)):
        q=nt.nodes.new('ShaderNodeMath');q.operation='COMPARE';L.new(sp.outputs[k],q.inputs[0]);q.inputs[1].default_value=c;q.inputs[2].default_value=h
        if prev:mu=nt.nodes.new('ShaderNodeMath');mu.operation='MULTIPLY';L.new(prev,mu.inputs[0]);L.new(q.outputs[0],mu.inputs[1]);prev=mu.outputs[0]
        else:prev=q.outputs[0]
    mx=nt.nodes.new('ShaderNodeMixShader');tr=nt.nodes.new('ShaderNodeBsdfTransparent');L.new(prev,mx.inputs[0]);L.new(tr.outputs[0],mx.inputs[1]);L.new(sh,mx.inputs[2]);L.new(mx.outputs[0],out.inputs[0]);return m
MM={k:mapmat(k,c,e) for k,(c,e) in dict(底=((.010,.016,.030),.6),街=((.045,.062,.095),.6),楼=((.020,.030,.055),.6),水=((.002,.030,.085),.7),车=((.62,.66,.72),.50),车头=((.20,.23,.28),.42),停=((.17,.20,.26),.55),市场=((.60,.34,.09),.42),路线=((.01,.10,.62),.40),字=((.62,.68,.78),.42),白=((1,1,1),.8),点=((.012,.24,1.0),2.6)).items()}
def polys(par,name,m,ps,z):
    vs=[];fs=[]
    for p in ps:fs.append(tuple(range(len(vs),len(vs)+len(p))));vs+=[(x,y,0) for x,y in p]
    me=D.meshes.new('图_'+name);me.from_pydata(vs,[],fs);me.materials.append(MM[m]);o=link(O.new('图_'+name,me));o.parent=par;o.location.z=z;o.visible_shadow=False;return o
rc=lambda x0,x1,y0,y1:[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
def road(pts,w):
    q=[V(p) for p in pts];out=[]
    for a,b_ in zip(q,q[1:]):n_=(b_-a).normalized().orthogonal()*w/2;out.append([tuple(a+n_),tuple(a-n_),tuple(b_-n_),tuple(b_+n_)])
    for p in q:out.append([(p.x+w/2*math.cos(i*math.tau/14),p.y+w/2*math.sin(i*math.tau/14)) for i in range(14)])
    return out
RTE=[(0,-320),(0,34),(8,52),(26,66),(60,74),(128,82),(168,96),(196,120)]
def city(name,s,ox,oy,wide):
    """render script"""
    e=empty(name,(CX-ox*s,CY-oy*s,zp),dp);e.scale=(s,s,1);rr=random.Random(11);h=.00012
    polys(e,'底','底',[rc(-900,900,-900,900)],0);polys(e,'水','水',[[(-900,232),(-60,226),(40,212),(150,220),(262,190),(300,60),(330,-60),(900,-90),(900,900),(-900,900)]],h)
    st=[rc(-9,9,-600,44)]+road([(0,38),(26,66),(60,74),(128,82),(230,92),(270,96)],15)+[rc(-600,-9,-92,-80),rc(9,300,-92,-80),rc(-600,-9,-210,-198),rc(9,300,-210,-198),rc(-130,-118,-600,120),rc(118,130,-600,78),rc(-118,-4,40,52)]
    polys(e,'街','街',st,2*h);b=[]
    for bx0,bx1,by0,by1 in((-114,-16,-76,34),(16,114,-76,52),(-114,-16,-194,-96),(16,114,-194,-96),(134,290,-194,-96),(134,280,-76,60),(-300,-134,-76,110),(-300,-134,-194,-96),(-114,20,62,190)):
        x=bx0
        while x<bx1-14:
            w=min(rr.uniform(26,52),bx1-x)
            y=by0
            while y<by1-12:d=min(rr.uniform(24,50),by1-y);b.append(rc(x+2,x+w-2,y+2,y+d-2));y+=d
            x+=w
    polys(e,'楼','楼',b,3*h);pk=[];hd=[]
    for y in range(-280,-12,16):
        for sx in(-1,1):
            if rr.random()<.9:q=rr.uniform(-.8,.8);pk.append(rc(sx*7.4-1.25,sx*7.4+1.25,y+q-6,y+q+5.6));hd.append(rc(sx*7.4-1.15,sx*7.4+1.15,y+q+6,y+q+8.3))
    polys(e,'停的车','停',pk+hd,4*h)
    for sx in(-1,1):
        polys(e,'大货车','车',[rc(sx*2.3-1.3,sx*2.3+1.3,-6,6)],5*h);polys(e,'车头','车头',[rc(sx*2.3-1.2,sx*2.3+1.2,6.5,8.9)],5*h)
        polys(e,'制冷机','车头',[rc(sx*2.3-.9,sx*2.3+.9,5.0,5.8)],6*h);polys(e,'车顶缝','停',[rc(sx*2.3-1.25,sx*2.3+1.25,y,y+.12) for y in(-3.5,-1,1.5,3.8)],6*h)
    polys(e,'市场','市场',[rc(136,262,112,142),rc(136,262,148,178)],4*h);polys(e,'路线','路线',road(RTE,7.5 if wide else 1.15),4.6*h)
    def lab(t,x,y,hh,rot=0,m='字',al='CENTER'):o=label(t,hh,(x,y,7*h),MM[m],e,'NotoSansSC-Bold.otf',al);o.rotation_euler.z=rad(rot)
    if wide:lab('鱼市场',199,157,23,0,'白');lab('Fish Market',199,132,12.5,0,'白');lab('Hunts Point',-55,-12,15);lab('Food Center Dr',72,57,8.5,7);lab('East River',40,246,13)
    else:lab('Hunts Point',-19.5,14,2.4);lab('Food Center Dr',-19,-14,1.7,0)
    return e
S1,S2=.0045,.00066;WIDE=310
near=city('地图_近',S1,0,5,False);far=city('地图_远',S2,112,62,True)
K.show(near.children_recursive,None,WIDE);K.show(far.children_recursive,WIDE)
LEN=[0]
for p,q in zip(RTE,RTE[1:]):LEN.append(LEN[-1]+(V(q)-V(p)).length)
def along(d):
    d=max(0,min(LEN[-1],d))
    i=next(i for i in range(len(RTE)-1) if LEN[i+1]>=d);t=(d-LEN[i])/(LEN[i+1]-LEN[i]);return V(RTE[i]).lerp(V(RTE[i+1]),t)
def dotpos(f):
    """render script"""
    if f<WIDE:d=320+(-30*(1-clamp(f/34))**2 if f<34 else 0)+ (23.5*(clamp((f-GO)/34)**1.6*(1.6-.6*clamp((f-GO)/34)) if f>GO else 0));p=along(d);return V((CX+p.x*S1,CY+(p.y-5)*S1,0))
    p=along(320+58+ease((f-415)/115)*.35*105+clamp((f-415)/115)*.65*105);return V((CX+(p.x-112)*S2,CY+(p.y-62)*S2,0))
dot=empty('蓝点',(0,0,0),dp)
for f in range(0,N+2):dot.location=dotpos(f)+V((0,0,zp+.0011));dot.keyframe_insert('location',frame=f)
K.linear(dot)
def disc(r_,z,m,n=32):
    me=D.meshes.new('disc');me.from_pydata([(r_*math.cos(2*math.pi*i/n),r_*math.sin(2*math.pi*i/n),0) for i in range(n)],[],[tuple(range(n))]);me.materials.append(m);o=link(O.new('disc',me));o.location=(0,0,z);o.parent=dot;o.visible_shadow=False;return o
disc(.0060,.0001,MM['白']);disc(.0045,.0002,MM['点'])
MP=D.materials.new('map_pulse');MP.use_nodes=True;nt=MP.node_tree;nt.nodes.clear();o_=nt.nodes.new('ShaderNodeOutputMaterial');mx=nt.nodes.new('ShaderNodeMixShader');em=nt.nodes.new('ShaderNodeEmission');em.inputs[0].default_value=(.02,.25,1,1);em.inputs[1].default_value=.7;tr=nt.nodes.new('ShaderNodeBsdfTransparent');oi=nt.nodes.new('ShaderNodeObjectInfo')
for a_,b_ in((oi.outputs['Alpha'],mx.inputs[0]),(tr.outputs[0],mx.inputs[1]),(em.outputs[0],mx.inputs[2]),(mx.outputs[0],o_.inputs[0])):nt.links.new(a_,b_)
pu=disc(.0070,0,MP)
for k in range(0,16):
    f=1+42*k
    for df,sc,al in((0,.8,.55),(41,3.0,0)):pu.scale=(sc,)*3;pu.color=(1,1,1,al);pu.keyframe_insert('scale',frame=f+df);pu.keyframe_insert('color',frame=f+df)
K.linear(pu)

def paper(name,mat,w=.187,h=.272,n=8,curl=1.,seed=0,crump=0):
    r=random.Random(seed);bm=bmesh.new();uvl=bm.loops.layers.uv.new('UV');G=[[bm.verts.new(((i/n-.5)*w,(j/(n+2)-.5)*h,0)) for i in range(n+1)] for j in range(n+3)]
    for j in range(n+2):
        for i in range(n):
            fc=bm.faces.new((G[j][i],G[j][i+1],G[j+1][i+1],G[j+1][i]));fc.smooth=True
            for l,(u,v) in zip(fc.loops,((i,j),(i+1,j),(i+1,j+1),(i,j+1))):l[uvl].uv=(u/n,v/(n+2))
    me=D.meshes.new(name);bm.to_mesh(me);bm.free();me.materials.append(mat);o=link(O.new(name,me));o.shape_key_add(name='Basis');a=r.uniform(.3,1.2)*r.choice((-1,1));ph1=r.uniform(0,6)
    def crease(x,y):
        if not crump:return 0
        q=V((x*13+seed*7,y*13,seed));return crump*(.0075*(1-abs(noise.noise(q))*2.6)+.0035*(1-abs(noise.noise(q*2.3))*2.6)+.004)
    rest=lambda x,y:crease(x,y)+.006*curl*((x/w*2)**2*(.5+.5*math.sin(ph1))+(max(0,abs(y/h*2)-.55)/.45)**2*.9)
    for nm,fn in(('rest',rest),('curl',lambda x,y:.055*(((x*math.cos(a)+y*math.sin(a))/(h*.5))**2)),('wave',lambda x,y:.022*math.sin((y*math.cos(a)-x*math.sin(a))/h*7+ph1))):
        kb=o.shape_key_add(name=nm)
        for i,v in enumerate(o.data.vertices):kb.data[i].co=v.co+V((0,0,fn(v.co.x,v.co.y)))
        kb.value=0;kb.slider_min=-1.5
    o.data.shape_keys.key_blocks['rest'].value=1;return o,rest
INK=K.mat('ink',(.012,.016,.07),.35)
def letter(seed):
    o,rest=paper('letter',D.materials['pr_paper_blank'],.185,.268,n=46,seed=seed,curl=.8,crump=(.75,1.25)[seed-1]);zf=lambda x,y:rest(x,y)+.0007
    def ink(pts,w=.0011):
        q=[]
        for a,b_ in zip(pts,pts[1:]):
            n=max(2,int((V(b_)-V(a)).length/.006))
            q+=[(lerp(a[0],b_[0],i/n),lerp(a[1],b_[1],i/n)) for i in range(n)]
        q.append(pts[-1]);r=random.Random(seed*7+len(pts));q=[(x+r.uniform(-.0004,.0004),y+r.uniform(-.0004,.0004)) for x,y in q];strip('ink',[(x,y,zf(x,y)) for x,y in q],w,0,INK,o)
    if seed==1:
        ink([(-.07,.045),(.012,.034),(.020,.026),(.026,-.060),(.034,-.068),(.066,-.071)],.0017);ink([(.058,-.064),(.067,-.071),(.057,-.079)],.0016)
        for y in(.062,.018):ink([(-.075,y),(.070,y-.014)],.0006)
        for x in(-.045,-.012,.048):ink([(x,.075),(x+.010,-.02)],.0006)
        ink([(-.004,-.030),(.060,-.036)],.0006);ink([(-.012,-.075),(.072,-.083)],.0006)
        for i,(t,x,y,h) in enumerate((('300 m',-.052,.052,.011),('75 in = 1.90 m',.035,.066,.0105),('Hunts Pt',-.026,-.052,.011),('81 in = 2.06 m',-.022,-.100,.0105))):
            l=label(t,h,(x,y,zf(x,y)+.0006),INK,o,'LiuJianMaoCao-Regular.ttf' if ord(t[0])>999 else 'LXGWWenKaiTC-Regular.ttf');l.rotation_euler.z=rad((4,-6,5,-3)[i])
    else:
        ink([(-.06,.05),(-.02,.052),(-.018,.01),(.03,.005),(.05,-.03)],.0013)
        for i in range(3):ink([(-.06,-.05-.016*i),(.02+.012*i,-.048-.016*i)],.0009)
    return o
L1,L2=letter(1),letter(2)
HIT=[184,197,211,224,238,251,265,278,292,306,321];AMP=[1,.9,1,1,1,1,.95,.85,.7,.45,.2]
fl=[O['pr_flute'],O['pr_flute.002'],O['pr_flute.004']];FP=[W(.045,.235),W(.50,.34),W(-.30,.36)]
for o,p in zip(fl,FP):o.rotation_mode='XYZ';o.location=p+V((0,0,.002))

for o in list(fl[0].children_recursive)+list(fl[1].children_recursive)+list(fl[2].children_recursive):
    if o.type!='MESH' or not o.name.startswith(('pr_wine','pr_foam')):continue
    o.data=o.data.copy();zz=[v.co.z for v in o.data.vertices];zt=max(zz);o.shape_key_add(name='Basis')
    foam=o.name.startswith('pr_foam');ks=[]
    for ax in(0,1):
        k=o.shape_key_add(name='sl%d'%ax);k.slider_min=-1
        for i,v in enumerate(o.data.vertices):
            if foam or v.co.z>zt-.004:k.data[i].co=v.co+V((0,0,v.co[ax]*.34))
        ks.append(k)
    pr=o.parent
    while pr not in fl:pr=pr.parent
    q=fl.index(pr)*1.7
    for f in list(range(0,AMEN,12))+list(range(AMEN,N+2,2)):
        A=.012+(.16*math.exp(-(f-AMEN)/16) if f>=AMEN else 0)+sum(.55*a*math.exp(-(f-h)/9) for h,a in zip(HIT,AMP) if f>=h)
        for k,g in zip(ks,(0,1.5)):k.value=clamp(A*math.sin(f*.62+q+g),-1,1);k.keyframe_insert('value',frame=f)

rug=O['羊毛地毯'];JO=[0,2,5]
rug.shape_key_add(name='Basis');bv=[v.co.copy() for v in rug.data.vertices];M=rug.matrix_world
def rk(n,fn):
    k=rug.shape_key_add(name=n);k.slider_min=-1;co=[]
    for v in bv:
        w_=M@v;co+=[v.x,v.y,max(-.001,v.z+fn(w_)) if v.z>.008 else v.z]
    k.data.foreach_set('co',co);return k
FOLD=[(W(-.55,.55),W(.10,.66),.020),(W(-.30,.80),W(.30,.90),.026),(W(.62,.05),W(.55,.55),.020),(W(-.56,-.05),W(-.50,.34),.016)]
def fold(w_):
    z=0
    for a,b_,h in FOLD:
        d=(b_-a).to_2d();q=w_.to_2d()-a.to_2d();L=d.length;t=q.dot(d)/L/L
        if -.1<t<1.1:s=(q.x*d.y-q.y*d.x)/L+.030*math.sin(t*4.2);z+=h*math.exp(-(s/.026)**2)*math.sin(math.pi*clamp((t+.1)/1.2))
    return z
rk('fold',fold).value=1
def pulse(f,off=0):
    """render script"""
    v=0
    for h,a in zip(HIT,AMP):
        t=f-h-off
        if 0<=t<11:v+=a*(1-t/1.0*.0 if t<1 else math.exp(-t/2.6)*math.cos(t*.75))
        elif -2<=t<0:v+=a*(t+2)/2*.4
    return v
JP=[V((-1.72,-1.55)),V((-.72,-1.62)),V((-1.62,-.42))]
GN=D.node_groups.new('地毯_跳','GeometryNodeTree');GN.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');GN.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
gi,go=GN.nodes.new('NodeGroupInput'),GN.nodes.new('NodeGroupOutput');sp=GN.nodes.new('GeometryNodeSetPosition');ps=GN.nodes.new('GeometryNodeInputPosition');GN.links.new(gi.outputs[0],sp.inputs['Geometry']);GN.links.new(sp.outputs[0],go.inputs[0])
def gm(op,a,b=None):
    n=GN.nodes.new('ShaderNodeMath');n.operation=op
    for i,v in enumerate((a,b)):
        if v is None:continue
        if isinstance(v,(int,float)):n.inputs[i].default_value=v
        else:GN.links.new(v,n.inputs[i])
    return n.outputs[0]
def gauss(d,c,w):q=gm('DIVIDE',gm('SUBTRACT',d,c),w);return gm('EXPONENT',gm('MULTIPLY',gm('MULTIPLY',q,q),-1.0))
tot=None
for c,o_ in zip(JP,JO):
    dn=GN.nodes.new('ShaderNodeVectorMath');dn.operation='DISTANCE';GN.links.new(ps.outputs[0],dn.inputs[0]);dn.inputs[1].default_value=(c.x,c.y,RUG);d=dn.outputs['Value'];vn=GN.nodes.new('ShaderNodeValue');sk=vn.outputs[0]
    for f in range(176,342):sk.default_value=clamp(pulse(f,o_),-1,1);sk.keyframe_insert('default_value',frame=f)
    e=gm('MULTIPLY',sk,gm('ADD',gm('MULTIPLY',gauss(d,0,.14),-.011),gm('ADD',gm('MULTIPLY',gauss(d,.33,.10),.017),gm('MULTIPLY',gauss(d,.62,.15),.006))));tot=e if tot is None else gm('ADD',tot,e)
K.linear(GN);cb=GN.nodes.new('ShaderNodeCombineXYZ');GN.links.new(tot,cb.inputs[2]);GN.links.new(cb.outputs[0],sp.inputs['Offset'])
def shaken(o):m=o.modifiers.new('跳','NODES');m.node_group=GN;return m
for m in list(rug.modifiers):rug.modifiers.remove(m)
shaken(rug)
nt=D.materials['rm_羊毛地毯'].node_tree
for n in nt.nodes:
    if n.type=='MAPPING':n.inputs['Scale'].default_value=[v*5 for v in n.inputs['Scale'].default_value]

wool=K.mat('羊毛',(.50,.41,.29),.92,**{'Sheen Weight':.45,'Subsurface Weight':.0});nt=wool.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');hi=nt.nodes.new('ShaderNodeHairInfo');rp=nt.nodes.new('ShaderNodeValToRGB');rp.color_ramp.elements[0].color=(.30,.225,.145,1);rp.color_ramp.elements[1].color=(.66,.56,.41,1);nt.links.new(hi.outputs['Random'],rp.inputs[0]);nt.links.new(rp.outputs[0],bs.inputs['Base Color'])
KNEE=[(W(-.12,-.30),.075),(W(.10,-.33),.075),(W(.60,-.02),.08),(W(.63,.20),.07),(W(-.50,.10),.08),(W(-.47,-.12),.075),(W(.16,.62),.09),(W(-.10,.58),.08)]
def lc(p):d=p-P;return d.dot(RT),d.dot(UP)
def wools(n,rad_,w0,w1,ln):
    rr=random.Random(n);Q=[];Rd=[];k=0
    while k<n:
        x,y=rr.uniform(-rad_[0],rad_[0]),rr.uniform(rad_[1],rad_[2]);p=W(x,y)
        if rad_[0]>.7 and abs(x)<.68 and -.56<y<.62:continue
        if not(-2.44<p.x<2.94 and -2.79<p.y<.90):continue
        k+=1;nx=noise.noise((x*14,y*14,1));ny=noise.noise((x*14,y*14,9));cl=noise.noise((x*60,y*60,4));L=ln*(1+.22*nx+.22*cl+rr.uniform(-.12,.12));ax=.0020+nx*.0012+rr.gauss(0,.0007);ay=-.0012+ny*.0012+rr.gauss(0,.0007)
        for c,rk_ in KNEE:
            d=p-c;q=d.length/rk_
            if q<1.25:L*=lerp(.42,1,clamp((q-.6)/.65));ax+=.006*(1.25-q);ay+=.004*(1.25-q)
        for cx_,cy_,ww,hh,an in((0,0,.036,.076,0),(.265,.055,.169,.131,-.10),(-.215,.13,.085,.125,.24),(-.31,.03,.085,.125,-.35)):
            u,v=x-cx_,y-cy_;u,v=u*math.cos(an)+v*math.sin(an),-u*math.sin(an)+v*math.cos(an)
            if abs(u)<ww and abs(v)<hh:L*=.55 if ww!=.085 else .75;break
        z0=RUG-.0055+fold(p);c1,c2_=rr.uniform(-.0005,.0005),rr.uniform(-.0005,.0005)
        for t in(0,.4,.75,1):Q+=[p.x+ax*t*t+c1*math.sin(t*5),p.y+ay*t*t+c2_*math.sin(t*4.4),z0+L*t]
        w_=rr.uniform(w0,w1);Rd+=[w_,w_*.95,w_*.8,w_*.45]
    h=D.hair_curves.new('羊毛');h.add_curves([4]*n);h.position_data.foreach_set('vector',Q)
    if 'radius' not in h.attributes:h.attributes.new('radius','FLOAT','POINT')
    h.attributes['radius'].data.foreach_set('value',Rd);h.materials.append(wool);o=link(O.new('羊毛',h));shaken(o);return o
wools(135000,(.70,-.58,.64),.00036,.00060,.0067);wools(30000,(1.0,-.60,1.05),.0008,.0014,.0070)

def air(h):return 2*math.sqrt(2*max(h,1e-5)/9.8)*30
def hop(f,k,seed):
    """render script"""
    z=0;a=0;r=random.Random(seed)
    for h,A in zip(HIT,AMP):
        hh=k*A*(.4+.8*r.random());d=air(hh);t=(f-h-1)/d;g=r.uniform(-1,1)
        if 0<t<1:z=max(z,hh*4*t*(1-t))
        a+=g*A*clamp(t)
    return z,a

Fr=[0]+list(range(JOY-4,340))
def sit(p,r0,k,seed,yaw=.05,drift=(0,0)):
    def fn(f):
        z,a=hop(f,k,seed);q=clamp((f-JOY)/130);tilt=.9*z*math.cos(seed);return V(p)+V((drift[0]*q,drift[1]*q,z)),(r0[0]+tilt,r0[1]+tilt*.6,r0[2]+a*yaw)
    return fn
keys(ph,Fr,sit(P+V((0,0,.001)),(0,0,YAW),.010,1,.03));IY=YAW-.10;IP=W(.265,.055,.001)
keys(ip,Fr,sit(IP,(0,0,IY),.012,2,.012))
keys(L1,Fr,sit(W(-.215,.13,.004),(0,0,YAW+.24),.022,71,.10,(.05,.03)));keys(L2,Fr,sit(W(-.31,.03,.009),(0,0,YAW-.35),.030,72,.16,(.12,.08)))
for o,sd in((L1,3),(L2,5)):
    kb=o.data.shape_keys.key_blocks
    for f in range(JOY-2,340,2):v=.25*sum(a*math.exp(-(f-h)/5)*math.sin((f-h)*.8) for h,a in zip(HIT,AMP) if f>=h);kb['wave'].value=v;kb['wave'].keyframe_insert('value',frame=f)
def tip(p,d,f0,seed):
    """render script"""
    d=V((d.x,d.y,0)).normalized();ax=V((-d.y,d.x,0))
    def fn(f):
        z,a=hop(f,.010,seed);w_=rad(5)*sum(b_*math.exp(-(f-h)/7)*math.sin((f-h)*.75) for h,b_ in zip(HIT,AMP) if h<=f<f0+2);t=clamp((f-f0)/13);t=t**2.0;bn=.05*math.exp(-(f-f0-13)/5)*abs(math.sin((f-f0-13)*.5)) if f>f0+13 else 0
        q=Quaternion(ax,w_*(1-t)+rad(91)*t-bn);roll=.35*ease((f-f0-13)/34)+.06*math.sin((f-f0)*.12)*clamp((f-f0-15)/10)*math.exp(-max(0,f-f0-15)/40);n_=V((-d.y,d.x,0));aq=rad(91)*t;p1=p+d*.030*(1-math.cos(aq))+n_*roll*.10+V((0,0,.030*math.sin(aq)+(z*.4 if f<f0 else z*.25)))
        return p1,(Quaternion((0,0,1),-roll*.25)@q).to_euler()
    return fn
SPD=(RT*.80+UP*.42);TP=[JOY+15,None,JOY+56];FD_=[SPD,None,(-RT*.4+UP)]
for i,(o,p) in enumerate(zip(fl,FP)):
    p=p+V((0,0,.002));FG=[0]+list(range(JOY-4,390))
    if TP[i]:
        keys(o,FG,tip(p,FD_[i],TP[i],30+i))
        for c in o.children_recursive:
            if c.name.startswith(('pr_wine','pr_foam','pr_bub')):K.show([c],None,TP[i]+11)
    else:
        def fn(f,p=p,i=i):
            w_=rad(4.5)*sum(b_*math.exp(-(f-h)/8)*math.sin((f-h)*.75) for h,b_ in zip(HIT,AMP) if h<=f);return p+V((0,0,hop(f,.008,30+i)[0])),(w_,w_*.6,0)
        keys(o,FG,fn)

SPILL=[(FP[0]+SPD.normalized()*.27,TP[0]+9,.215),(FP[2]+(-RT*.4+UP).normalized()*.26,TP[2]+9,.15)]
def soak(m):
    nt=m.node_tree;L=nt.links;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');geo=nt.nodes.new('ShaderNodeNewGeometry');nz=nt.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=11;nz.inputs['Detail'].default_value=5;L.new(geo.outputs['Position'],nz.inputs['Vector']);tot=None
    def math_(op,a,b_,c=None):
        n=nt.nodes.new('ShaderNodeMath');n.operation=op
        for k,v in enumerate((a,b_,c)):
            if v is None:continue
            if isinstance(v,(int,float)):n.inputs[k].default_value=v
            else:L.new(v,n.inputs[k])
        return n
    for c,f0,R_ in SPILL:
        d=nt.nodes.new('ShaderNodeVectorMath');d.operation='DISTANCE';L.new(geo.outputs['Position'],d.inputs[0]);d.inputs[1].default_value=(c.x,c.y,RUG)
        rv=nt.nodes.new('ShaderNodeValue');sk=rv.outputs[0]
        for f in [0,f0]+list(range(f0+4,N+2,8)):t=max(0,f-f0);sk.default_value=-.2 if t==0 else R_*(1-math.exp(-t/26))*.82+R_*.24*clamp(t/330);sk.keyframe_insert('default_value',frame=f)
        a=math_('MULTIPLY_ADD',nz.outputs[0],.20,-.10);e=math_('ADD',d.outputs['Value'],a.outputs[0]);g=math_('SUBTRACT',sk,e.outputs[0]);h=math_('MULTIPLY',g.outputs[0],38);h.use_clamp=True;tot=h if tot is None else math_('MAXIMUM',tot.outputs[0],h.outputs[0])
    K.linear(nt)
    ip_=bs.inputs['Base Color'];mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';fa=math_('MULTIPLY',tot.outputs[0],.9);L.new(fa.outputs[0],mx.inputs[0]);A,B=[q for q in mx.inputs if q.type=='RGBA'][:2]
    if ip_.is_linked:L.new(ip_.links[0].from_socket,A)
    else:A.default_value=ip_.default_value
    B.default_value=(.34,.22,.09,1);L.new([q for q in mx.outputs if q.type=='RGBA'][0],ip_)
    ro=bs.inputs['Roughness'];mr=nt.nodes.new('ShaderNodeMix');mf=[q for q in mr.inputs if q.type=='VALUE'];L.new(tot.outputs[0],mf[0]);
    if ro.is_linked:L.new(ro.links[0].from_socket,mf[1])
    else:mf[1].default_value=ro.default_value
    mf[2].default_value=.22;L.new([q for q in mr.outputs if q.type=='VALUE'][0],ro)
    ct=bs.inputs['Coat Weight'];hf=math_('MULTIPLY',tot.outputs[0],.8);L.new(hf.outputs[0],ct);bs.inputs['Coat Roughness'].default_value=.12
for n in('rm_羊毛地毯','rm_绒毛','羊毛'):soak(D.materials[n])
bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1)
for fc in bm.faces:fc.smooth=True
SPH=D.meshes.new('foamball');bm.to_mesh(SPH);bm.free();SPH.materials.append(D.materials['pr_foam'])
rf=random.Random(9)
for i in range(130):
    c,f0,R_=SPILL[0 if i<95 else 1];a=rf.uniform(0,6.28);q=math.sqrt(rf.random())*R_*.72;o=link(O.new('foam',SPH));o.location=(c.x+math.cos(a)*q,c.y+math.sin(a)*q,RUG+.002);b0=f0+q/R_*26+rf.uniform(0,10);die=b0+rf.expovariate(1/70)+18;sz=rf.uniform(.0018,.0052)
    for f,k in((b0-1,0),(b0+4,1),(die,.8),(die+2,0)):o.scale=(sz*k,sz*k,sz*k*.6);o.keyframe_insert('scale',frame=f)
    K.linear(o)

rp_=random.Random(31)
for d_,f0_,p_ in ((FD_[0],TP[0],FP[0]),(FD_[2],TP[2],FP[2])):
    d_=V((d_.x,d_.y,0)).normalized();sd_=V((-d_.y,d_.x,0))
    for i in range(80):
        u=rp_.random();f1=f0_+6+u*7;an=rad(91)*clamp((f1-f0_)/13)**2;h_=.205;st=p_+d_*(math.sin(an)*h_+.02)+V((0,0,math.cos(an)*h_+.02))+sd_*rp_.gauss(0,.010);v_=d_*rp_.uniform(.25,1.15)+sd_*rp_.gauss(0,.14)+V((0,0,rp_.uniform(-.2,.35)));sz=rp_.uniform(.0010,.0034)*(1.6 if rp_.random()<.18 else 1)
        o=link(O.new('酒滴',SPH));o.material_slots[0].link='OBJECT';o.material_slots[0].material=D.materials['pr_champagne'];o.visible_shadow=False
        def fn(f,st=st,v_=v_,sz=sz,f1=f1):
            t=max(0,(f-f1)/30);q=st+v_*t+V((0,0,-4.9*t*t));on=f>=f1 and q.z>RUG;return(q if q.z>RUG else V((q.x,q.y,RUG-.01))),v_.to_track_quat('Z','Y').to_euler(),((sz,sz,sz*2.2) if on else (0,0,0))
        keys(o,range(int(f1)-1,int(f1)+14),fn,True)

c2=O['靠枕2'];c3=O['靠枕3']
def thrown(p0,r0,throws):
    """render script"""
    def fn(f):
        p,r_=V(p0),list(r0)
        for f0,h,p1,r1,sp in throws:
            d=air(h);t=(f-f0)/d
            if t<=0:break
            t=min(1,t);q=p.lerp(V(p1),t);q.z+=4*h*t*(1-t);e=[a+(b_+c*2*math.pi-a)*t for a,b_,c in zip(r_,r1,sp)]
            if t<1:return q,e
            p,r_=V(p1),list(r1);u=f-f0-d;p.z-=0
            if u<8:sq=.010*math.exp(-u/2.5)*math.cos(u*1.1);return p-V((0,0,sq)),r_
        z,a=hop(f,.012,int(p0[0]*100)) if f>JOY else(0,0);return p+V((0,0,z)),(r_[0],r_[1],r_[2])
    return fn
c2.parent=c3.parent=None
keys(c2,Fr,thrown((-1.80,-2.02,.100),(rad(8),rad(-10),.7),[(199,.55,(-1.58,-1.86,.097),(rad(-5),rad(5),1.5),(1,0,0)),(239,.80,(-1.46,-1.98,.097),(rad(6),rad(4),2.4),(-1,0,0)),(293,.22,(-1.62,-2.05,.097),(rad(-4),rad(-6),2.7),(0,0,0))]))
keys(c3,Fr,thrown((-.74,-1.95,.088),(rad(-7),rad(6),2.2),[(213,.42,(-.92,-1.98,.088),(rad(5),rad(-6),3.0),(0,1,0)),(266,.60,(-.80,-1.80,.088),(rad(-5),rad(5),4.0),(1,0,0))]))
sl=[O['拖鞋'],O['拖鞋.001']];SPOT=[(-.74,-2.06,.3),(-.60,-1.98,.6),(-1.88,-1.62,1.2),(-1.96,-1.36,-.5),(-.66,-1.45,-1.0),(-.58,-1.66,.4)]
def dup(o):
    n=link(O.new(o.name+'_d',None))
    for c in o.children:m=link(O.new(c.name+'_d',c.data));m.parent=n;m.matrix_local=c.matrix_local.copy()
    return n
sl+=[dup(sl[i%2]) for i in range(4)]
for i,(o,(x,y,a)) in enumerate(zip(sl,SPOT)):
    side=rad(78) if i==3 else 0;p=V((x,y,RUG+.004+(.045 if side else 0)));keys(o,Fr,sit(p,(0,side,a),.045 if i%2 else .065,50+i,.22,(rnd_x:=.10*math.cos(i*2.1),.10*math.sin(i*2.1))))

def slip(p0,r0,edge,land,yaw,f0,slide,seed):
    r=random.Random(seed);p0,edge,land=V(p0),V(edge),V(land);z0=edge.z;down=max(20,(z0-land.z)/r.uniform(.62,.80)*30);ang=r.uniform(-.6,.6)+math.pi/2;d=V((math.cos(ang),math.sin(ang),0));n=r.choice((1.5,2,2.5));sw=r.uniform(.12,.22);dy=(edge-p0)
    def fn(f):
        j=.0
        for h,A in zip(HIT,AMP):
            if h<=f and h<f0:j+=.006*A*clamp((f-h)/3)
        if f<=f0:return p0+dy.normalized()*j,r0
        a=(f-f0)/slide;ps=p0+dy.normalized()*j
        if a<1:q=ps.lerp(edge,a*a);tp=ease((a-.45)/.55);return q-V((0,0,.03*tp)),(r0[0]+.55*tp*(1 if dy.y<0 else -1),r0[1],r0[2])
        b_=clamp((f-f0-slide)/down);env=min(1,b_*4)*(1-b_**4);ph_=b_*n*2*math.pi;q=edge.lerp(land,b_*.6+.4*b_*b_);q.z=lerp(z0-.03,land.z,.22*b_*b_+.78*b_)+.035*env*abs(math.sin(ph_));q+=d*sw*env*math.sin(ph_);tl=.5*env*math.cos(ph_);z,_=hop(f,.004,seed) if b_>=1 else(0,0)
        s0=.55*(1 if dy.y<0 else -1)*(1-b_)**2;return q+V((0,0,z)),(r0[0]+s0+tl*-d.y,r0[1]+tl*d.x,lerp(r0[2],yaw,ease(b_)))
    return fn,f0+slide+int(down)
def flap(o,f0,f1,seed):
    kb=o.data.shape_keys.key_blocks;r=random.Random(seed);w1,w2,q=r.uniform(.30,.45),r.uniform(.22,.36),r.uniform(0,6)
    for f in range(f0,f1+13,2):
        e=clamp((f-f0)/8)*clamp((f1+12-f)/14)
        for n,v in(('rest',1-e),('curl',e*(.42*math.sin(f*w2+q)+.18)),('wave',e*.7*math.sin(f*w1+q))):kb[n].value=v;kb[n].keyframe_insert('value',frame=f)
rnd=random.Random(1507);PG=[D.materials['pn_page1'],D.materials['pn_page2']];ARM=.668
for i in range(16):
    o,_=paper('page',PG[i%2],.228,.300,n=12,seed=200+i,crump=.35);x0=-1.005+.03*rnd.uniform(-1,1);z0=ARM+.0022*(16-i);y0_=-2.36+rnd.uniform(-.02,.02);f0=[191,206,220,233,247,260,274,288,301,317][i] if i<10 else 9999
    ld=(rnd.uniform(-1.42,-.72),rnd.uniform(-2.02,-1.62),RUG+.004+.0012*i);fn,e=slip((x0,y0_,z0),(rad(2),0,rad(rnd.uniform(-12,12))),(x0+rnd.uniform(-.12,.05),-2.07,z0),ld,rnd.uniform(0,6.28),f0,13,300+i)
    keys(o,[0]+list(range(JOY-2,430)),fn)
    if f0<900:flap(o,f0,e,300+i)

def put(n,x,y,yaw,k,sd,z=.003,tilt=0):
    o=O.get(n)
    if not o:return
    keys(o,Fr,sit(W(x,y,z),(tilt,0,YAW+yaw),k,sd,.15,(.01,.0)))
b=[O['pr_ball'],O['pr_ball.001']]
for i,(o,(x,y)) in enumerate(zip(b,((-.13,.50),(.36,.60)))):
    c=sum((V(q) for q in o.bound_box),V())/8;e=empty('纸团',(0,0,0));o.parent=e;o.matrix_parent_inverse=Matrix();o.location=-c;o.rotation_euler=(0,0,0);r_=max(o.dimensions)/2;keys(e,Fr,sit(W(x,y,.031),(i,1.1*i,.4+i*2),.05,80+i,.9,(.03*(1-2*i),-.03)))
put('pr_pen',-.09,.17,.9,.018,83,.007);put('pr_cork',.14,.43,.4,.06,84,.002);put('pr_latiao',-.52,.42,.5,.012,85,.002);put('pr_mask_pack.001',.62,.72,-.5,.012,86,.002);[setattr(q,'hide_render',True) for q in O['pr_napkin'].children_recursive]
cab=[W(.430,.045,.008),W(.47,-.02,.003),W(.58,.10,.003),W(.60,.28,.003),W(.44,.52,.003),W(.52,.80,.003),W(.30,1.02,.003),W(.34,1.35,.003)];cu=D.curves.new('线','CURVE');cu.dimensions='3D';cu.bevel_depth=.0016;sp=cu.splines.new('NURBS');sp.points.add(len(cab)-1);sp.use_endpoint_u=True;sp.order_u=4
for q,p in zip(sp.points,cab):q.co=(*p,1)
cu.materials.append(K.mat('线_白',(.62,.60,.56),.55));link(O.new('充电线',cu))

def dew(fl_,seed):
    g=max((c for c in fl_.children_recursive if c.type=='MESH' and c.name.startswith('pr_flute')),key=lambda c:len(c.data.vertices));r=random.Random(seed);vs=[v for v in g.data.vertices if v.co.z>.085 and v.normal.to_2d().dot(v.co.to_2d())>0];bm=bmesh.new()
    for v in r.sample(list(vs),min(420,len(vs))):
        if noise.noise(v.co*38+V((seed,0,0)))<-.08:continue
        q=min(.0016,.00035+r.expovariate(1/.00035));M_=Matrix.Translation(v.co)@v.normal.to_track_quat('Z','Y').to_matrix().to_4x4()@Matrix.Diagonal((q,q*r.uniform(1,1.5),q*.55,1));bmesh.ops.create_icosphere(bm,subdivisions=2 if q>.0007 else 1,radius=1,matrix=M_)
    for f_ in bm.faces:f_.smooth=True
    me=D.meshes.new('水珠');bm.to_mesh(me);bm.free();me.materials.append(D.materials['pr_dew']);o=link(O.new('水珠',me));o.parent=g;return o
for i,o in enumerate(fl):dew(o,i+1)
gm_=D.materials['pr_glass'];nt=gm_.node_tree
for n in list(nt.nodes):
    if 'Roughness' in getattr(n,'inputs',{}) and n.type.startswith('BSDF') and not n.inputs['Roughness'].is_linked:
        t=nt.nodes.new('ShaderNodeTexImage');t.image=D.images['smudge.png'];t.projection='BOX';c=nt.nodes.new('ShaderNodeTexCoord');q=nt.nodes.new('ShaderNodeVectorMath');q.operation='SCALE';q.inputs['Scale'].default_value=6;mr=nt.nodes.new('ShaderNodeMapRange');mr.inputs[1].default_value=.25;mr.inputs[3].default_value=0;mr.inputs[4].default_value=.16;nt.links.new(c.outputs['Object'],q.inputs[0]);nt.links.new(q.outputs[0],t.inputs[0]);nt.links.new(t.outputs[0],mr.inputs[0]);nt.links.new(mr.outputs[0],n.inputs['Roughness'])

bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1);MO=D.meshes.new('灰');bm.to_mesh(MO);bm.free();MO.materials.append(K.mat('灰',(.75,.68,.58),.9))
rm=random.Random(12)
for i in range(240):
    o=link(O.new('灰',MO));o.visible_shadow=False;x,y,z=rm.uniform(-2.1,-.5),rm.uniform(-2.4,-.9),rm.uniform(.05,1.3);sz=rm.uniform(.00022,.0006);q=rm.uniform(0,6);late=i>90;o.scale=(sz,)*3;hh=rm.uniform(.1,.9);sd=JOY+rm.uniform(0,110)
    for f in range(0,N+9,8):
        t=f/30;zz=z+.05*math.sin(t*.23+q)-.006*t
        if late:u=max(0,f-sd)/30;zz=.012+hh*(1-math.exp(-u*1.1))-.035*u
        o.location=(x+.05*math.sin(t*.31+q)+.02*math.sin(t*1.1+q*2),y+.05*math.cos(t*.27+q),max(.01,zz));o.keyframe_insert('location',frame=f)
    K.linear(o)

for c in('水晶吊灯','钢琴','贵妃榻','行李箱','墙钟'):
    for o in [q for q in D.collections[c].all_objects if q]:o.hide_render=True
o=O['台灯'];b0_=o.rotation_euler.copy();o.rotation_mode='XYZ'
for f in range(JOY-1,350):e=rad(.45)*sum(a*math.exp(-(f-h)/7)*math.sin((f-h)*.9) for h,a in zip(HIT,AMP) if f>=h);o.rotation_euler=(b0_.x+e,b0_.y+e*.6,b0_.z);o.keyframe_insert('rotation_euler',frame=f)

for n in('灯座瓷','边几面'):m=O[n].modifiers.new('细','SUBSURF');m.levels=m.render_levels=2

btn=P+UP*(y0+.189*SH)+V((0,0,.006));IC=IP
PHN=V((-1.355,-2.63,.685))
POS=[(-6,btn+V((0,0,.056))-UP*.024),(8,btn+V((0,0,.066))-UP*.030),(30,W(.010,-.22,.200)),(46,W(.060,-.44,.225)),(70,W(.150,-.52,.200)),(96,W(.235,-.50,.270)),(120,W(.262,-.45,.315)),(150,W(.232,-.43,.325)),(176,W(.180,-.47,.270)),
     (206,W(.115,-.50,.125)),(240,W(.165,-.52,.105)),(276,W(.170,-.55,.200)),(308,W(.130,-.52,.60)),(338,V((-1.20,-.52,1.12))),(356,V((-1.215,-.56,1.27))),(416,V((-1.245,-.80,1.26))),(444,IC+V((.075,.45,.85))),(472,IC+V((.035,.46,.50))),(531,IC+V((.010,.385,.415)))]
TGT=[(-6,btn),(8,btn+UP*.002),(30,W(.002,-.004,.006)),(46,W(.030,.040,.02)),(70,W(.105,.125,.075)),(96,W(.215,.066,.012)),(120,W(.238,.052,.004)),(150,W(.240,.056,.004)),(176,W(.200,.110,.015)),
     (206,W(.130,.260,.055)),(240,W(.170,.330,.050)),(276,W(.090,.620,.110)),(308,W(.060,1.00,.33)),(338,V((-1.30,-2.45,.66))),(356,PHN+V((-.01,0,.0))),(416,PHN),(444,V((-1.40,-1.55,.12))),(472,IC+V((0,.010,0))),(531,IC+V((0,-.002,0)))]
fdist=lambda f:max(.04,(K.smooth(TGT,f)-K.smooth(POS,f)).length)
def shk(f):
    j=sum(.0026*a*math.exp(-(f-h)/7)*(1-math.exp(-(f-h)/2.2)) for h,a in zip(HIT,AMP) if f>=h);b_=.0021*min(1.6,fdist(f))*(1 if f<178 or f>340 else 1.5);return b_+j
MM_=[(0,50),(46,55),(96,58),(176,58),(206,55),(308,55),(338,72),(356,84),(416,88),(444,62),(472,55),(531,57)]
cam=K.camera(N,lambda f:K.smooth(POS,f),lambda f:K.smooth(TGT,f),mm=lambda f:K.smooth(MM_,f),shake=shk,shake_hz=.62,seed=7,clip=(.004,400))

T.speak('小雨','Wilson，你还在吗？',en='Wilson, are you there?',start=46,dur=70,face=cam,loc=P)
T.speak('外婆','阿门！',en='¡Amén!',start=AMEN,dur=42,face=cam,loc=P)
T.narr('楼下27层的客人打电话来投诉。',284,373)
T.narr('接线员说马上处理，然后什么也没有做。',378,487)

tp=O['pr_top'];O['pr_card'].hide_render=True
ON=286;OUT=424
def blinking(name,col,off,on):
    m=emi(name,col,0);e=next(n for n in m.node_tree.nodes if n.type=='EMISSION')
    for f in range(0,N+2):
        e.inputs[1].default_value=lit(f)*on+off;e.inputs[1].keyframe_insert('default_value',frame=f)
    return m
def lit(f):
    if f<ON or f>OUT+3:return 0
    if f>=OUT:return (.55,.22,.07,.02)[f-OUT]
    t=(f-ON)%26;return clamp(t/2) if t<15 else clamp((17-t)/2)
back=quad('lcd',-.0045,.1215,.0845,.1585,.0024,blinking('lcd_back',(1,.52,.16),.010,.30),tp);dk=K.mat('lcd_ink',(.012,.008,.004),.6)
label('27层',.0225,(.040,.1392,.0029),dk,tp,'NotoSansSC-Bold.otf')
lamp=link(O.new('msg_lamp',SPH.copy()));lamp.data.materials.clear();lamp.data.materials.append(blinking('lamp_red',(1,.035,.012),.035,2.6));lamp.scale=(.0085,.0085,.0060);lamp.location=(.066,.1815,.002);lamp.parent=tp
ll=K.light('lamp_L','POINT',(.066,.186,.030),0,(1,.05,.02),.008,parent=tp)
for f in range(0,N+2):ll.data.energy=.55*lit(f);ll.data.keyframe_insert('energy',frame=f)
K.linear(ll.data)
hs=O['pr_handset'];h0=hs.location.copy();hr=hs.rotation_euler.copy();rh=random.Random(8)
for f in range(ON-4,OUT+6):
    a=lit(f);hs.location=h0+V((rh.uniform(-1,1)*.0006,rh.uniform(-1,1)*.0004,abs(rh.uniform(0,1))*.0011))*a;hs.rotation_euler=(hr.x,hr.y,hr.z+rh.uniform(-1,1)*.006*a);hs.keyframe_insert('location',frame=f);hs.keyframe_insert('rotation_euler',frame=f)

import s15_look as LOOK,look
LOOK.apply('suite',cam,halos=.5)
key=O['灯_台灯'].data
for o in O:
    if o.type=='LIGHT' and o.data is not key and o.name!='lamp_L':
        o.data.energy*=.45 if o.name.startswith('灯_窗引导') else .10
key.energy*=1.15
look.wear(.6,bevel=0,skip=('图_','scr','ui_','map','lcd','lamp_','羊毛','绒毛','ink','灰','线_','paper','page','亚麻','白','tablet','pr_dew','foam','champagne'))

for i,p in enumerate(FP):
    l=K.light('酒光%d'%i,'AREA',p+UP*.30+V((0,0,.15)),(.30,.16,.16)[i],(1,.62,.28),(.10,.24));l.rotation_euler=(-UP).to_track_quat('-Z','Z').to_euler();l.visible_glossy=False
l=K.light('雪光','AREA',(-3.6,-.9,1.5),1.4,(.42,.62,1),(.8,1.6));l.rotation_euler=(P-l.location).to_track_quat('-Z','Z').to_euler();l.visible_glossy=False

FOC=[(0,btn),(26,W(0,0,.006)),(46,W(.02,.03,.01)),(58,FP[0]+V((0,0,.10))),(76,FP[0]+V((0,0,.10))),(98,W(.262,.06,.012)),(172,W(.262,.06,.012)),(198,FP[0]+V((0,0,.09))),(255,W(.18,.33,.03)),(295,W(.0,1.0,.12)),(340,PHN),(426,PHN),(466,IC),(N,IC)]
look.camera(cam,focus=FOC,depth=.2,frames=(1,N))
for fc in K.curves(cam.data):
    if fc.data_path.endswith('aperture_fstop'):
        for k in list(fc.keyframe_points)[::-1]:fc.keyframe_points.remove(k)
for f,v in((1,16),(26,6.3),(46,4.5),(76,3.5),(98,7),(172,7),(198,3.5),(255,4),(295,2.8),(340,3.2),(426,3.2),(466,7),(N,7)):K.key(cam.data.dof,'aperture_fstop',f,v) if 0 else (setattr(cam.data.dof,'aperture_fstop',v),cam.data.dof.keyframe_insert('aperture_fstop',frame=f))
C_=S.cycles;C_.max_bounces=8;C_.diffuse_bounces=2;C_.glossy_bounces=3;C_.transmission_bounces=8;C_.transparent_max_bounces=24;C_.volume_bounces=0;C_.caustics_reflective=C_.caustics_refractive=False
for g in D.node_groups:
    for n in g.nodes:
        if n.bl_idname=='ShaderNodeAmbientOcclusion':n.samples=1;n.only_local=True
for o in O:
    if o.type=='LIGHT' and o.name.startswith(('灯_壁灯','灯_画灯','灯_吊灯','灯_门厅','灯_台灯.002','灯_台灯.003','灯_台灯.004','灯_台灯.005','灯_窗引导.001')):o.hide_render=True
    if o.name.startswith('halo') and o.parent and o.parent.hide_render:o.hide_render=True
    if o.type in('MESH','CURVE') and o.parent is None or o.type=='MESH':
        c_=o.matrix_world@(sum((V(q) for q in o.bound_box),V())/8)
        if c_.y>1.2 and max(o.dimensions)<2.5 and not o.hide_render:o.hide_render=True
S.frame_set(1)
T.finish(cam)
