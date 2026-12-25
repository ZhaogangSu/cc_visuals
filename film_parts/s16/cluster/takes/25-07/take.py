"""render script"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))));import s25lib as Z
import bpy,bmesh,math,random
from mathutils import Vector,Matrix,Euler
T=Z.T;s=Z.begin('25-07');N=s.frame_end;R=random.Random(2507);F=lambda t:1+t*30
C=s.collection.objects;D=bpy.data
FW0=108
TX,TY,TZ=-2.62,-1.46,.75
EXP=2.25

for n in('书','兰花','围巾','杂志','购物袋','行李箱','门厅','门厅地面','贵妃榻','羊绒毯','水晶吊灯','长沙发','沙发靠枕','茶几','地毯','画','墙钟'):
    if D.collections.get(n):Z.hide(n)
for ng in{o.modifiers[0].node_group for o in D.collections['窗外烟花'].all_objects if o.modifiers}:
    st=next(n for n in ng.nodes if n.bl_idname=='GeometryNodeInputSceneTime')
    for l in[l for l in ng.links if l.from_node==st]:
        a=ng.nodes.new('ShaderNodeMath');a.operation='ADD';a.inputs[1].default_value=FW0 if l.from_socket.name=='Frame' else FW0/30
        fs,ts=l.from_socket,l.to_socket;ng.links.remove(l);ng.links.new(fs,a.inputs[0]);ng.links.new(a.outputs[0],ts)
def curves(idb):
    class W:animation_data=idb.animation_data
    return T._fc(W)
for idb in(D.objects['ext_fw_flash'].data,s.world.node_tree):
    for fc in curves(idb):
        for k in fc.keyframe_points:k.co.x-=FW0;k.handle_left.x-=FW0;k.handle_right.x-=FW0
for o in list(s.objects):
    if o.type=='LIGHT'and o.name!='ext_fw_flash':
        if o.name.startswith('灯_吊灯'):o.data.energy*=.12
        elif o.name.startswith('灯_台灯.001'):o.data.energy*=.10
        elif o.name.startswith('灯_窗引导'):o.data.energy*=.15
        else:o.data.energy*=.12
        for t,k in((0,1),(12.6,1),(15.2,.04)):e0=o.data.get('e0',o.data.energy);o.data['e0']=e0;o.data.energy=e0*k;o.data.keyframe_insert('energy',frame=F(t))
for n in('灯_窗引导','灯_窗引导.001','ext_fw_flash'):
    o=D.objects[n];o.visible_camera=o.visible_transmission=o.visible_glossy=False
for n in('Background','Background.001'):
    q=s.world.node_tree.nodes[n].inputs['Strength'];q.default_value*=.22 if n=='Background' else .4
for e in[x for x in D.materials['ext_fw_smoke'].node_tree.nodes if x.type in('EMISSION','PRINCIPLED_VOLUME','VOLUME_SCATTER')]:
    print('SMOKE',e.type,[l.to_socket.name for l in D.materials['ext_fw_smoke'].node_tree.links if l.to_node==e])
_n=D.materials['ext_fw_star'].node_tree
for e in[x for x in _n.nodes if x.type=='EMISSION']:
    q=e.inputs['Strength'];m=_n.nodes.new('ShaderNodeMath');m.operation='MULTIPLY';m.inputs[1].default_value=3.0;m.inputs[0].default_value=q.default_value
    if q.links:_n.links.new(q.links[0].from_socket,m.inputs[0])
    _n.links.new(m.outputs[0],q)

def mat(n,col,rough=.4,metal=0,emit=0,**k):
    m=D.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
    if emit:b.inputs['Emission Color'].default_value=(*col,1);b.inputs['Emission Strength'].default_value=emit
    for a,v in k.items():b.inputs[a].default_value=v
    return m
def obj(n,me,m=None,parent=None,loc=(0,0,0)):
    o=D.objects.new(n,me);C.link(o);o.parent=parent;o.location=loc
    if m:me.materials.append(m)
    return o
def lathe(n,prof,m,seg=96,parent=None,loc=(0,0,0)):
    V=[];Fc=[];rows=[]
    for r,z in prof:
        if r<1e-6:rows.append([len(V)]);V.append((0,0,z))
        else:rows.append(list(range(len(V),len(V)+seg)));V+=[(r*math.cos(2*math.pi*i/seg),r*math.sin(2*math.pi*i/seg),z)for i in range(seg)]
    for a,b in zip(rows,rows[1:]):
        for i in range(seg):
            j=(i+1)%seg
            if len(a)==1 and len(b)==1:continue
            Fc.append((a[0],b[j],b[i])if len(a)==1 else(a[i],a[j],b[0])if len(b)==1 else(a[i],a[j],b[j],b[i]))
    me=D.meshes.new(n);me.from_pydata(V,[],Fc);me.update();bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
    me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));return obj(n,me,m,parent,loc)
def key(o,path,fr,v=None):
    if v is not None:setattr(o,path,v)
    o.keyframe_insert(path,frame=fr)
def lin(o):
    for fc in curves(o):
        for k in fc.keyframe_points:k.interpolation='LINEAR'
cl=lambda x,a=0,b=1:max(a,min(b,x))
sm=lambda u:(lambda u:u*u*(3-2*u))(cl(u))
damp=lambda t,t0,a,fq,dc:0 if t<t0 else a*math.exp(-(t-t0)*dc)*math.sin(2*math.pi*fq*(t-t0))
def ease(k,u):
    if k=='io':return sm(u)
    if k=='in':return u*u*u
    if k=='out':return 1-(1-u)**3
    if k=='back':c=1.9;return 1+(c+1)*(u-1)**3+c*(u-1)**2
    return u
def track(K,t):
    if t<=K[0][0]:return Vector(K[0][1])
    for a,b in zip(K,K[1:]):
        if t<b[0]:
            u=ease(b[2]if len(b)>2 else'io',(t-a[0])/(b[0]-a[0]));A,B=a[1],b[1];return Vector([x+(y-x)*u for x,y in zip(A,B)])
    return Vector(K[-1][1])

marble=D.materials.get('rm_白大理石')or mat('MB',(.8,.78,.75),.2);brass=D.materials['rm_旧黄铜']
RT=.47;lathe('tb_top',[(0,-.022),(RT-.006,-.022),(RT,-.018),(RT,-.004),(RT-.002,-.001),(RT-.005,0),(0,0)],marble,128,loc=(TX,TY,TZ))
lathe('tb_ring',[(RT,-.026),(RT+.005,-.025),(RT+.007,-.014),(RT+.005,-.003),(RT+.0005,-.002)],brass,128,loc=(TX,TY,TZ))
lathe('tb_leg',[(0,0),(.21,0),(.215,.008),(.2,.018),(.06,.035),(.026,.07),(.022,.3),(.03,.33),(.022,.36),(.02,.66),(.05,.70),(.14,.726),(0,.727)],brass,64,loc=(TX,TY,0))

BOOM=[44,53,71,83,111,135,182,215,223,232,268,276,285,303,311,326,345,363,381,395,401,411,430,437]
S1,C1=223,241;S2,C2=276,294;S3,C3=311,328;S4,C4=363,386
glass=[D.objects[n]for n in('pr_flute.002','pr_flute','pr_flute.004','pr_flute.006')]
XYg,HEg,MGg,VCg=range(4)
fat=lambda z:1+.27*sm((z-.074)/.03)-.05*(1-sm(z/.012))
for me in{c.data for e in glass for c in e.children if c.name.startswith('pr_flute')}:
    for v in me.vertices:k=fat(v.co.z);v.co.x*=k;v.co.y*=k
    me.update()
fm=glass[0].children[0].data if glass[0].children[0].name.startswith('pr_flute')else next(c for c in glass[0].children if c.name.startswith('pr_flute')).data
P=[((v.co.x**2+v.co.y**2)**.5,v.co.z)for v in fm.vertices if abs(v.co.y)<1e-5 and v.co.x>-1e-6]
i0=max(range(len(P)),key=lambda i:P[i][1]);inner=sorted([p for p in P[len(P)//2-14:]if .08<p[1]<.2235],key=lambda p:p[1])
_top=[p for p in P if p[1]>.21];cut=P.index(max(P[:P.index(_top[-1])],key=lambda p:p[1]))
_hi=[i for i,p in enumerate(P)if p[1]>.2246];cut=_hi[len(_hi)//2];outer=sorted([p for p in P[:cut]if p[1]>.07],key=lambda p:p[1]);inner=sorted([p for p in P[cut+1:]if .08<p[1]<.2243],key=lambda p:p[1])
RB=max(p[0]for p in outer);DD=2*RB+.0004;RF=max(p[0]for p in P if p[1]<.01)
def ip_(tab,z):
    for a,b in zip(tab,tab[1:]):
        if a[1]<=z<=b[1]:return a[0]+(b[0]-a[0])*(z-a[1])/max(1e-9,b[1]-a[1])
    return tab[0][0]if z<tab[0][1]else tab[-1][0]
rin=lambda z:ip_(inner,z)
rout=lambda z:ip_(outer,z)
print('RB',RB,'RF',RF,len(inner),len(outer),rin(.16),rout(.16))
step=lambda f,f0,n=5:sm((f-f0)/n)
def slide(u,q=.82):u=cl(u);u=u*u*(1.5-.5*u)*.35+u*.65 if u<1 else 1;return(1-(1-q*u)**2)/(1-(1-q)**2)
def thump(f,amp,fq,dc,since=-99,until=999):return sum(damp((f-b)/30,0,amp*(.7+.3*math.sin(b*7.3)),fq,dc)for b in BOOM if since<=b<=until and b<=f)
D0=.188
GY=lambda f:.0075*step(f,C1)-.0060*step(f,C2)-.0022*step(f,C3)
GX=lambda f:-.0050*step(f,C4)
def pos(i,f):
    gx,gy=GX(f),GY(f)
    if i==HEg:return Vector((gx,gy))
    if i==XYg:
        a=Vector((.010,-D0+.004*step(f,111,8)+.006*step(f,135,9)+.010*step(f,182,12)-.0035*step(f,S1-9,8)));b=Vector((-.012,-math.sqrt(DD**2-.012**2)))
        return a.lerp(b,slide((f-S1)/(C1-S1)))if f<C1 else Vector((gx+b.x,gy+b.y))-Vector((0,GY(C1)))*0
    if i==MGg:
        a=Vector((-.004,D0+.012-.005*step(f,135,9)-.006*step(f,182,10)-.005*step(f,232,10)+.0035*step(f,S2-8,7)));b=Vector((-.012,math.sqrt(DD**2-.012**2)+GY(S2)))
        return a.lerp(b,slide((f-S2)/(C2-S2)))if f<C2 else Vector((gx+b.x,gy-GY(C2)+b.y))
    m=pos(MGg,f);a0=math.radians(52);rr=DD
    hit=pos(MGg,C3)+Vector((math.cos(a0),math.sin(a0)))*rr
    a=Vector((.078,.262-.004*step(f,182,10)-.006*step(f,232,10)+.0030*step(f,S3-8,7)))
    if f<C3:return a.lerp(hit,slide((f-S3)/(C3-S3)))
    he=Vector((GX(C4)*0,GY(f)));nv=Vector((math.cos(math.radians(27)),math.sin(math.radians(27))));end=he+nv*DD
    q0=m-Vector((gx,0));r1=(end-q0);a1=math.atan2(r1.y,r1.x);u=slide((f-S4)/(C4-S4),.72);back=.0028*step(f,C3,7)*(1-step(f,S4-10,9))+.0025*step(f,S4-10,8)*(1-step(f,S4,3))
    a_=a0+(a1-a0)*u;rad=(DD+.0012*math.sin(cl(u)*math.pi)+(r1.length-DD)*u)+back
    return q0+Vector((math.cos(a_),math.sin(a_)))*rad+Vector((gx,0))
POS=[[pos(i,f)for f in range(0,N+2)]for i in range(4)]

NV=Vector((math.cos(math.radians(27)),math.sin(math.radians(27))))
def tilt(i,f):
    t=f/30;ty=0;tx=0;sw=lambda c,A,fq=2.3,dc=3.6:damp((f-c)/30,0,A,fq,dc)
    if i in(XYg,HEg)or(i==MGg and f>=C2)or(i==VCg and C3<=f<S4-4):ty+=0
    j={XYg:C1,HEg:0,MGg:C2,VCg:C4}[i]
    for c0,A in((C1,4.6),(C2,-4.9),(C3,-2.0)):
        if c0>=j or(c0==C1 and i in(XYg,HEg)):ty+=sw(c0,A)
    if i==VCg and C3<=f<C4:ty+=sw(C3,-2.0)
    k=sw(C4,-8.0,1.35,2.7)
    if i in(HEg,VCg):tx+=k*NV.x;ty+=k*NV.y
    if i==XYg:ty+=k*NV.y
    if i==MGg and k>0:ty+=k*NV.y
    st,c1={XYg:(S1,C1),HEg:(9999,9999),MGg:(S2,C2),VCg:(S3,C3)}[i];di={XYg:(-.1,1),MGg:(0,-1),VCg:(-.35,-.9),HEg:(0,0)}[i]
    lean=(-1.5*step(f,st-10,9)*(1-step(f,st,3))-2.2*step(f,st,4)*(1-step(f,st+3,c1-st-3)))if f<c1 else 0
    if i==VCg and f>=C3:lean=0;w=1.8*step(f,S4-12,8)*(1-step(f,S4,3))-1.9*step(f,S4,4)*(1-step(f,S4+4,14));tx+=-w*.2;ty+=w
    tx+=lean*di[0];ty+=lean*di[1]
    q=thump(f,.34 if f<C1 else .16,8.6+i*.5,7,until=999)+damp(t+.1,0,.8*[1,-1,1,-1][i],5.1,1.0)
    free=f<j-1 or i==HEg and f<C1-1
    return Vector((tx+(q*.7 if free else q*.15),ty+(q if free else 0)))
TLT=[[tilt(i,f)for f in range(0,N+2)]for i in range(4)]

hero=HEg;LV=[.1965,.1980,.1950,.1972]
wineM=D.materials['pr_champagne'];wines=[]
bubM=D.materials.new('BUB');bubM.use_nodes=True;nt=bubM.node_tree;nt.nodes.clear();_o=nt.nodes.new('ShaderNodeOutputMaterial');mx=nt.nodes.new('ShaderNodeMixShader');lw=nt.nodes.new('ShaderNodeLayerWeight');lw.inputs[0].default_value=.55
tr=nt.nodes.new('ShaderNodeBsdfTransparent');ad=nt.nodes.new('ShaderNodeAddShader');gl=nt.nodes.new('ShaderNodeBsdfGlossy');gl.inputs['Roughness'].default_value=.05;em=nt.nodes.new('ShaderNodeEmission');em.inputs[0].default_value=(1,.82,.5,1);em.inputs[1].default_value=.12
for a,b in((lw.outputs['Facing'],mx.inputs[0]),(tr.outputs[0],mx.inputs[1]),(gl.outputs[0],ad.inputs[0]),(em.outputs[0],ad.inputs[1]),(ad.outputs[0],mx.inputs[2]),(mx.outputs[0],_o.inputs[0])):nt.links.new(a,b)
bme=D.meshes.new('bubunit');bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1);bm.to_mesh(bme);bm.free();bme.materials.append(bubM);bme.polygons.foreach_set('use_smooth',[True]*len(bme.polygons));bunit=obj('bubunit',bme);bunit.hide_render=True;bunit.hide_viewport=True
ng=D.node_groups.new('BUBBLES','GeometryNodeTree');ng.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
nn=ng.nodes.new;L=ng.links.new;gi=nn('NodeGroupInput');go=nn('NodeGroupOutput');tm=nn('GeometryNodeInputSceneTime')
def at(n):x=nn('GeometryNodeInputNamedAttribute');x.data_type='FLOAT';x.inputs['Name'].default_value=n;return x.outputs[0]
def ma(op,a,b=None):
    x=nn('ShaderNodeMath');x.operation=op
    for i,v in enumerate((a,b)):
        if v is None:continue
        if isinstance(v,(int,float)):x.inputs[i].default_value=v
        else:L(v,x.inputs[i])
    return x.outputs[0]
u=ma('FRACT',ma('ADD',at('ph'),ma('MULTIPLY',tm.outputs['Seconds'],at('sp'))))
cz=nn('ShaderNodeCombineXYZ');wob=ma('MULTIPLY',ma('SINE',ma('ADD',ma('MULTIPLY',u,17),ma('MULTIPLY',at('ph'),40))),.00035);L(wob,cz.inputs[0]);L(ma('MULTIPLY',u,at('hh')),cz.inputs[2])
sp=nn('GeometryNodeSetPosition');L(gi.outputs[0],sp.inputs['Geometry']);L(cz.outputs[0],sp.inputs['Offset'])
sc=ma('MULTIPLY',ma('MULTIPLY',at('rr'),ma('ADD',ma('MULTIPLY',u,.65),.35)),ma('MINIMUM',ma('MINIMUM',ma('MULTIPLY',u,14),ma('MULTIPLY',ma('SUBTRACT',1,u),22)),1))
ip=nn('GeometryNodeInstanceOnPoints');oi=nn('GeometryNodeObjectInfo');oi.inputs[0].default_value=bunit;L(sp.outputs[0],ip.inputs['Points']);L(oi.outputs['Geometry'],ip.inputs['Instance']);L(sc,ip.inputs['Scale']);L(ip.outputs[0],go.inputs[0])

for gi_,e in enumerate(glass):
    for c in e.children:
        if not c.name.startswith('pr_flute'):c.hide_render=c.hide_viewport=True
    lv=LV[gi_];e.rotation_mode='XYZ'
    zs=[.0826+(lv-.0826)*i/70 for i in range(71)]
    prof=[(0,.0823)]+[(rin(z)+.00012,z)for z in zs]+[(rin(lv)-.0006,lv-.0006),(rin(lv)-.0022,lv-.0010)]+[(rin(lv)*k,lv-.0011)for k in(.75,.5,.25,0)]
    w=lathe('wine%d'%gi_,prof,wineM,96,e);w.shape_key_add(name='B')
    for ax in(0,1):
        k=w.shape_key_add(name='XY'[ax]);k.slider_min=-2;k.slider_max=2
        for i,v in enumerate(w.data.vertices):
            if v.co.z>lv-.014:k.data[i].co.z=v.co.z+v.co[ax]*math.tan(math.radians(8))*cl((v.co.z-lv+.014)/.012)
    wines.append(w)
    V=[];A={'ph':[],'sp':[],'hh':[],'rr':[]}
    for tnr in range(15 if gi_==hero else 9):
        z0=R.choice((R.uniform(.084,.10),R.uniform(.09,.15)));r=rin(z0)*R.uniform(.45,.93);a=R.uniform(0,6.283);n=R.randint(9,17);rr=R.uniform(.00030,.00058);spd=R.uniform(.045,.07)/(lv-z0);p0=R.random()
        for i in range(n):V.append((r*math.cos(a),r*math.sin(a),z0));A['ph'].append((p0+(i+R.uniform(-.12,.12))/n)%1);A['sp'].append(spd);A['hh'].append(lv-.0030-z0);A['rr'].append(rr*R.uniform(.85,1.1))
    me=D.meshes.new('trains');me.from_pydata(V,[],[])
    for k,v in A.items():me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',v)
    b=obj('trains%d'%gi_,me,None,e);b.modifiers.new('b','NODES').node_group=ng

red=D.materials.new('LIP');red.use_nodes=True;nt=red.node_tree;b=nt.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(.72,.004,.012,1);b.inputs['Roughness'].default_value=.38
b.inputs['Emission Color'].default_value=(.8,.005,.015,1);b.inputs['Emission Strength'].default_value=.10
uv=nt.nodes.new('ShaderNodeUVMap');uv.uv_map='UV';mp=nt.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(26,2.2,1);nz=nt.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=1;nz.inputs['Detail'].default_value=3
rp=nt.nodes.new('ShaderNodeMapRange');rp.inputs[1].default_value=.36;rp.inputs[2].default_value=.52;rp.inputs[3].default_value=.12;rp.inputs[4].default_value=1
nt.links.new(uv.outputs[0],mp.inputs[0]);nt.links.new(mp.outputs[0],nz.inputs['Vector']);nt.links.new(nz.outputs[0],rp.inputs[0]);nt.links.new(rp.outputs[0],b.inputs['Alpha'])
LA,LZ=math.radians(-14),.2110;V=[];Fc=[];UV=[]
def lip(top):
    n,mn=28,8;i0_=len(V)
    for i in range(n+1):
        q=-1+2*i/n;e_=max(0,1-q*q)
        if top:lo,hi=.05+.03*e_,.05+.62*e_**.75*(1-.34*math.exp(-(q/.20)**2))
        else:lo,hi=-.04-.70*e_**.62,-.04-.03*e_
        for j in range(mn+1):
            y=lo+(hi-lo)*j/mn;z=LZ+y*.0098;th=LA+q*.0130/rout(z);r=rout(min(z,.2235))+.00016;V.append((r*math.cos(th),r*math.sin(th),z));UV.append((q,y))
    for i in range(n):
        for j in range(mn):a=i0_+i*(mn+1)+j;Fc.append((a,a+mn+1,a+mn+2,a+1))
lip(True);lip(False)
me=D.meshes.new('lip');me.from_pydata(V,[],Fc);ul=me.uv_layers.new(name='UV')
for l in me.loops:ul.data[l.index].uv=UV[l.vertex_index]
me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));obj('lip',me,red,glass[XYg])

foot=sorted([(p[0],p[1])for p in P[:cut]if .0014<p[1]<.03 and p[0]>.004],key=lambda p:p[0])
def zf(r):
    for a,b_ in zip(foot,foot[1:]):
        if a[0]<=r<=b_[0]:return a[1]+(b_[1]-a[1])*(r-a[0])/max(1e-9,b_[0]-a[0])
    return foot[-1][1]

seqM=mat('SEQ',(.93,.94,.97),.09,1);bm=bmesh.new();seg=28
ro=[[bm.verts.new((r*math.cos(6.2832*i/seg),r*math.sin(6.2832*i/seg),z))for i in range(seg)]for r,z in((.0006,.00005),(.0014,.00018),(.0026,.00040),(.0031,.00075))]
for a,b_ in zip(ro,ro[1:]):
    for i in range(seg):j=(i+1)%seg;bm.faces.new((a[i],b_[i],b_[j],a[j]))
sme=D.meshes.new('sequin');bm.to_mesh(sme);bm.free();sme.materials.append(seqM);sme.polygons.foreach_set('use_smooth',[True]*len(sme.polygons))
def seq(parent,loc,rot):o=D.objects.new('sequin',sme);C.link(o);o.parent=parent;o.location=loc;o.rotation_mode='XYZ';o.rotation_euler=rot;m_=o.modifiers.new('t','SOLIDIFY');m_.thickness=.00012;return o
for a,r in((22,.0225),(58,.0185),(-34,.0215),(95,.024)):a=math.radians(a);seq(glass[MGg],(r*math.cos(a),r*math.sin(a),zf(r)+.0006),(-.10*math.sin(a)+R.uniform(-.1,.1),.10*math.cos(a)+R.uniform(-.1,.1),R.random()*6))
for a,z in((38,.108),(12,.126)):
    a=math.radians(a);r=rout(z)+.0005;sl=(rout(z+.004)-rout(z-.004))/.008;n=Vector((math.cos(a),math.sin(a),-sl)).normalized();o=seq(glass[MGg],tuple(Vector((r*math.cos(a),r*math.sin(a),z))),(0,0,0));o.rotation_mode='QUATERNION';o.rotation_quaternion=n.to_track_quat('Z','Y')
for x,y in((.085,.205),(.060,.176),(.112,.150),(.098,.236),(.052,.222)):seq(None,(TX+x,TY+y,TZ+.0012),(R.uniform(-.12,.12),R.uniform(-.12,.12),R.random()*6))

gold=mat('CHAIN',(.90,.88,.84),.16,1);dia=mat('DIAMOND',(1,1,1),0,**{'Transmission Weight':1,'IOR':2.2})
path=[]
for i in range(900):
    u=i/899;a=math.radians(200)+u*math.radians(1010);r=.0098+.0150*u**.8+.0014*math.sin(a*1.7+1);path.append(Vector((r*math.cos(a),r*math.sin(a),zf(r)+.0011+.0011*max(0,math.sin(a*2.3))**6)))
e_=path[-1];dr=Vector((e_.x,e_.y,0)).normalized();tg=Vector((-dr.y,dr.x,0))
for i in range(1,200):
    u=i/199;q=dr*(e_.xy.length+.026*sm(u*1.0))+tg*(.030*u+.004*math.sin(u*5));r=q.length;path.append(Vector((q.x,q.y,(zf(r)+.0011)if r<RF-.001 else max(.0008,.0030-.0022*sm((r-RF+.001)/.004)))))
Ls=[0]
for a,b_ in zip(path,path[1:]):Ls.append(Ls[-1]+(b_-a).length)
def on(d):
    k=next((i for i,x in enumerate(Ls)if x>=d),len(Ls)-1);return path[k],(path[min(k+2,len(path)-1)]-path[max(0,k-2)]).normalized()
bm=bmesh.new();bd=bmesh.new();d_=0;i=0
while d_<Ls[-1]:
    p_,tn=on(d_);q=tn.to_track_quat('X','Z').to_matrix().to_4x4()
    if i%6==3:
        bmesh.ops.create_icosphere(bd,subdivisions=1,radius=.00125,matrix=Matrix.Translation(p_+Vector((0,0,.0006))));bmesh.ops.create_cone(bm,segments=10,radius1=.0009,radius2=.0014,depth=.0010,matrix=Matrix.Translation(p_-Vector((0,0,.0001))))
    else:bmesh.ops.create_uvsphere(bm,u_segments=8,v_segments=6,radius=.00062,matrix=Matrix.Translation(p_)@q@Matrix.Diagonal((1.35,.75,.75,1)))
    d_+=.00155;i+=1
p_,_=on(Ls[-1]);bmesh.ops.create_icosphere(bd,subdivisions=1,radius=.0027,matrix=Matrix.Translation(p_+Vector((0,0,.0021))));bmesh.ops.create_cone(bm,segments=16,radius1=.0015,radius2=.0029,depth=.0018,matrix=Matrix.Translation(p_+Vector((0,0,.0009))))
for n,b_,m in(('chain',bm,gold),('stones',bd,dia)):me=D.meshes.new(n);b_.to_mesh(me);b_.free();obj(n,me,m,glass[VCg])

bk=D.objects['pr_ice_bucket'];BX,BY=TX-.33,TY+.385;bk.location=(BX,BY,TZ+.0004);bot=D.objects['pr_champagne']
for n in('pr_stopper','pr_wine'):D.objects[n].hide_render=True
hd=Vector((.80,-.60,0)).normalized();tilt=math.radians(6.4);d=(hd*math.cos(tilt)-Vector((0,0,math.sin(tilt)))).normalized()
far=-.113*hd+Vector((0,0,.206+.0455));bot.rotation_mode='QUATERNION';bot.rotation_quaternion=d.to_track_quat('Z','Y');bot.location=far-d*.012
mouth=bk.location+Vector(bot.location)+d*.312;lip=mouth-Vector((0,0,.0135))
dropM=mat('DROP',(1,.86,.5),0,**{'Transmission Weight':1,'IOR':1.34})
me=D.meshes.new('drop');bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=24,v_segments=16,radius=.0036)
for v in bm.verts:
    if v.co.z>0:q=v.co.z/.0036;v.co.z*=1+.9*q;v.co.x*=1-.45*q*q;v.co.y*=1-.45*q*q
bm.to_mesh(me);bm.free();me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));drop=obj('drop',me,dropM)
fall=lip.z-TZ-.003;nf=math.sqrt(2*fall/9.8)*30
DR=[132,205,340,428]
for fr in range(1,N+1):
    a=next((q for q in DR if fr<=q+nf),None);sc_=0;z=lip.z
    if a:
        p0=([20]+[q+nf+3 for q in DR])[DR.index(a)]
        if fr<=a:sc_=.25+.75*sm((fr-p0)/max(1,a-p0));z=lip.z-.0025*sc_-.0015*sm((fr-a+10)/10)
        else:sc_=1;z=lip.z-.004-.5*9.8*((fr-a)/30)**2
    drop.location=(lip.x,lip.y,z);drop.scale=(sc_,)*3;drop.keyframe_insert('location',frame=fr);drop.keyframe_insert('scale',frame=fr)
lin(drop)
dropW=dropM
pud=lathe('puddle',[(0,.0011),(.006,.0010),(.0095,.0006),(.0105,0)],dropM,48,loc=(lip.x,lip.y,TZ+.0001))
for i in range(5):
    a=R.uniform(0,6.28);q=R.uniform(.014,.024);lathe('spl%d'%i,[(0,.0008),(.0012,.0006),(.0018,0)],dropM,20,loc=(lip.x+q*math.cos(a),lip.y+q*math.sin(a),TZ+.0001))

wat=D.materials.new('WATER');wat.use_nodes=True;nt=wat.node_tree;nt.nodes.clear();_o=nt.nodes.new('ShaderNodeOutputMaterial');mx=nt.nodes.new('ShaderNodeMixShader');fr_=nt.nodes.new('ShaderNodeFresnel');fr_.inputs['IOR'].default_value=1.36
_t=nt.nodes.new('ShaderNodeBsdfTransparent');_t.inputs[0].default_value=(.80,.76,.68,1);_g=nt.nodes.new('ShaderNodeBsdfGlossy');_g.inputs['Roughness'].default_value=.02
for a,b in((fr_.outputs[0],mx.inputs[0]),(_t.outputs[0],mx.inputs[1]),(_g.outputs[0],mx.inputs[2]),(mx.outputs[0],_o.inputs[0])):nt.links.new(a,b)
geo=nt.nodes.new('ShaderNodeNewGeometry');bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=1;bp.inputs['Distance'].default_value=1
sm_=None
for (cx,cy)in((0,0),(0,-.10),(0,.12)):
    vd=nt.nodes.new('ShaderNodeVectorMath');vd.operation='DISTANCE';vd.inputs[1].default_value=(TX+cx,TY+cy,TZ);nt.links.new(geo.outputs['Position'],vd.inputs[0])
    k_=nt.nodes.new('ShaderNodeMath');k_.operation='MULTIPLY_ADD';k_.inputs[1].default_value=700;nt.links.new(vd.outputs['Value'],k_.inputs[0])
    for f,v in((1,0),(N,-N*1.35)):k_.inputs[2].default_value=v;k_.inputs[2].keyframe_insert('default_value',frame=f)
    lin(nt);sn=nt.nodes.new('ShaderNodeMath');sn.operation='SINE';nt.links.new(k_.outputs[0],sn.inputs[0])
    if sm_:ad=nt.nodes.new('ShaderNodeMath');nt.links.new(sm_.outputs[0],ad.inputs[0]);nt.links.new(sn.outputs[0],ad.inputs[1]);sm_=ad
    else:sm_=sn
am=nt.nodes.new('ShaderNodeMath');am.operation='MULTIPLY';nt.links.new(sm_.outputs[0],am.inputs[0]);nt.links.new(am.outputs[0],bp.inputs['Height']);[nt.links.new(bp.outputs[0],q.inputs['Normal'])for q in(fr_,_g)]
for f in range(1,N+1,2):
    am.inputs[1].default_value=2e-6+3.4e-5*min(1.6,sum(math.exp(-(f-b)/11)for b in BOOM+[C1,C2,C3,C4]if b<=f));am.inputs[1].keyframe_insert('default_value',frame=f)
def puddle(n,cx,cy,rx,ry,seed,h=.0008):
    r_=random.Random(seed);ph=[(r_.uniform(0,6.28),r_.uniform(.03,.17)/k**.7)for k in range(1,8)];seg=140;V=[(cx,cy,h)];Fc=[]
    ringsr=[(.5,1),(.86,.97),(.94,.85),(.985,.5),(1,0)]
    for q,hh in ringsr:
        for i in range(seg):
            a=6.2832*i/seg;w=1+sum(m*math.sin((k+1)*a+p_)for k,(p_,m)in enumerate(ph));ed=min(rx,ry);qq=1-(1-q)*(.02/ed if ed>.02 else 1)if q>.5 else q;V.append((cx+rx*w*qq*math.cos(a),cy+ry*w*qq*math.sin(a),h*hh))
    for i in range(seg):Fc.append((0,1+i,1+(i+1)%seg))
    for k in range(len(ringsr)-1):
        for i in range(seg):j=(i+1)%seg;Fc.append((1+k*seg+i,1+(k+1)*seg+i,1+(k+1)*seg+j,1+k*seg+j))
    me=D.meshes.new(n);me.from_pydata(V,[],Fc);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));return obj(n,me,wat,None,(TX,TY,TZ+.0001))
puddle('wet0',.035,-.055,.085,.150,3);puddle('wet1',.045,.155,.075,.125,11);puddle('wet2',.175,-.02,.030,.055,5,.0007);puddle('wet3',-.13,-.17,.05,.09,8);puddle('wet4',.15,-.20,.022,.034,6,.0007);puddle('wet5',.20,.12,.016,.028,9,.0007)
bm=bmesh.new();blk=[(.035,-.055,.105,.175),(.045,.155,.095,.150)]
for i in range(150):
    x,y=R.uniform(-.2,.33),R.uniform(-.36,.36);q=.0011+.0034*R.random()**2.6
    if any(((x-a)/c_)**2+((y-b_)/d_)**2<1 for a,b_,c_,d_ in blk)or math.hypot(x,y)>.42:continue
    bmesh.ops.create_uvsphere(bm,u_segments=20,v_segments=10,radius=q,matrix=Matrix.Translation((x,y,-q*.35))@Matrix.Diagonal((R.uniform(.9,1.25),1,.75,1)))
me=D.meshes.new('beads');bm.to_mesh(me);bm.free();me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));obj('beads',me,wat,None,(TX,TY,TZ+.0001))

for i,(e,w)in enumerate(zip(glass,wines)):
    th=[0,0];om=[0,0];W0=2*math.pi*2.45;yaw={XYg:9,HEg:0,MGg:-8,VCg:10}[i];st,ct={XYg:(S1,C1),HEg:(900,901),MGg:(S2,C2),VCg:(S4,C4)}[i]
    for f in range(1,N+1):
        p0,p1,p2=POS[i][f-1],POS[i][f],POS[i][f+1];tt=TLT[i][f];an=math.radians(tt.length);lift=RF*math.sin(an)
        ax=Vector((-tt.y,tt.x,0));q=Matrix.Rotation(an,3,ax.normalized())if tt.length>1e-6 else Matrix.Identity(3)
        dsh=(tt.normalized()*RF*(1-math.cos(an)))if tt.length>1e-6 else Vector((0,0))
        e.location=(TX+p1.x+dsh.x,TY+p1.y+dsh.y,TZ+.0002+lift);y_=math.radians(yaw*(step(f,st,ct-st)-1)*(1 if i!=HEg else 0));e.rotation_euler=(q@Matrix.Rotation(y_,3,'Z')).to_euler()
        e.keyframe_insert('location',frame=f);e.keyframe_insert('rotation_euler',frame=f)
        acc=(p2-2*p1+p0)*900
        tprev,tnext=TLT[i][f-1],TLT[i][f+1];tac=(tnext-2*tt+tprev)*900*math.pi/180*.17
        for k in(0,1):
            a=max(-9,min(9,acc[k]+tac[k]*.6));kick=.35*sum(math.sin(b+k)for b in BOOM if b==f)
            for _ in range(4):om[k]+=(-W0*W0*(th[k]+a/9.8*.55)-2*.075*W0*om[k])/120+kick/4;th[k]+=om[k]/120
            th[k]=max(-.21,min(.21,th[k]))
        for n_,v in(('X',th[0]+math.radians(tt.x)),('Y',th[1]+math.radians(tt.y))):kb=w.data.shape_keys.key_blocks[n_];kb.value=cl(v/math.radians(8),-1.7,1.7);kb.keyframe_insert('value',frame=f)
    lin(e);lin(w.data.shape_keys)
for a in range(4):
    for b in range(a):
        m=min(((POS[a][f]-POS[b][f]+(TLT[a][f]-TLT[b][f])*math.pi/180*.155).length,f)for f in range(1,N+1));print('GAP',b,a,'%.1f mm @%d'%((m[0]-2*RB)*1000,m[1]))

def area(n,loc,look,w,h,col,e,**k):
    o=D.objects.new(n,D.lights.new(n,'AREA'));C.link(o);l=o.data;l.shape='RECTANGLE';l.size=w;l.size_y=h;l.color=col;l.energy=e;o.location=loc;o.rotation_mode='QUATERNION';o.rotation_quaternion=(Vector(loc)-Vector(look)).to_track_quat('Z','Y');o.visible_camera=False
    for a,v in k.items():setattr(o,a,v)
    return o
ctr=Vector((TX,TY,TZ+.13))
key_=area('KEY_warm',(TX-.75,TY-1.05,TZ+.62),ctr,.16,.42,(1,.60,.26),4.2)
for t,v in((0,4.2),(12.9,4.2),(15.3,.8),(16,.45)):key_.data.energy=v;key_.data.keyframe_insert('energy',frame=F(t))
for sg,e_,co in((-1,.34,(1,.66,.25)),(1,.24,(1,.74,.36))):
    o=area('WINE%d'%sg,(TX-.95,TY+sg*.52+.10,TZ+.22),ctr,.17,.55,co,e_);o.visible_glossy=False
    for t,v in((0,e_),(13.6,e_),(16,e_*.45)):o.data.energy=v;o.data.keyframe_insert('energy',frame=F(t))
fcol=[(1,.66,.26),(.35,1,.50),(.62,.34,1)];FX=[area('FW_%d'%i,(TX-1.35,TY+[-.45,.55,.15][i],TZ+[.75,.62,1.0][i]),ctr,.30,.30,fcol[i],0)for i in range(3)]
for i,o in enumerate(FX):
    bs=[b for k,b in enumerate(BOOM)if k%3==i or b in(S1,S2,S3,S4,437)and i==[S1,S2,S3,S4,437].index(b)%3]
    for f in range(1,N+1,2):o.data.energy=9*sum(math.exp(-(f-b)/9)*sm((f-b+1)/3)for b in bs if b<=f)*(1-.55*sm((f-437)/30));o.data.keyframe_insert('energy',frame=f)

def camk(f):
    t=(f-1)/30;m=sm((t-.9)/3.3)
    dist=math.exp(math.log(.115)+(math.log(1.14)-math.log(.115))*(.07*sm(t/1.1)+.93*m))*(1-.20*sm((t-4.6)/9.2))
    az=math.radians(-3-13*sm((t-.6)/4.6)+7*sm((t-5)/11));el=math.radians(1.5+5.8*sm((t-1.0)/3.4)+1.6*sm((t-9)/6))
    c_=Vector((TX,TY+.012*sm((t-3)/3)+.006*sm((t-9)/4),TZ+.158));b=Vector((c_.x+.01,c_.y,TZ+.090+.004*sm((t-6)/7)));look=c_.lerp(b,m)
    return f,tuple(look+Vector((math.cos(el)*math.cos(az),math.cos(el)*math.sin(az),math.sin(el)))*dist),tuple(look),62
cam=Z.camera([camk(f)for f in range(1,N+1,3)]+[camk(N)],fstop=9,shake=.6,seed=7,name='CAM2507')
for t,v in((0,14),(1.4,11),(3.6,7.5),(N/30,6.5)):cam.data.dof.aperture_fstop=v;cam.data.dof.keyframe_insert('aperture_fstop',frame=F(t))
for t,v in((0,EXP),(13.8,EXP),(16,EXP-.9)):s.view_settings.exposure=v;s.keyframe_insert('view_settings.exposure',frame=F(t))
s.frame_set(1);Z.say('25-46_xy');Z.say('25-46_him')
Z.finish(cam)
