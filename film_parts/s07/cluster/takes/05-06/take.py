
import os,sys; H=os.path.dirname(os.path.abspath(__file__)); R=os.path.abspath(os.path.join(H,'..','..')); sys.path.insert(0,os.path.join(R,'lib'))
import s05 as S, text3d as T, bpy, json, math, random
from mathutils import Vector as V, Matrix, Euler
N=S.begin('05-06');S.mood();f=S.f;D=bpy.data;SC=bpy.context.scene;rnd=random.Random(506)
TOP=D.objects['pr_top'].matrix_world.copy();P=lambda x,y,z:TOP@V((x,y,z))
link=SC.collection.objects.link

G=P(.052,.180,0)
K=[(0,(.86,.30,.165),(-1.75,-.72,.30),30,(-.1,-.1,.1)),
   (2.7,(.46,.08,.14),(-1.86,-.84,.36),30,(-1.5,-.7,.35)),
   (4.8,(.08,-.09,.145),(-1.95,-1.12,.40),30,(-1.8,-1.2,.35)),
   (7.3,(-.42,-.31,.17),(-1.86,-1.80,.42),32,(-1.6,-1.9,.3)),
   (9.8,(-.76,-.66,.19),(-1.90,-2.50,.56),34,(-1.85,-2.5,.5)),
   (11.9,(-1.00,-1.06,.29),(-1.84,-2.70,.62),36,(-1.85,-2.6,.6)),
   (14.0,(-1.18,-1.50,.60),(-1.42,-2.62,.80),38,(-1.35,-2.56,.83)),
   (16.4,(-1.27,-1.75,.75),(-1.355,-2.62,.815),39,(-1.35,-2.60,.83)),
   (17.5,(-1.285,-1.84,.80),(-1.36,-2.62,.80),38,(-1.35,-2.60,.80)),
   (18.9,P(.052,-.050,.325),G,56,G),
   (21,P(.052,.005,.275),G,58,G)]
cam=S.camera(K,shake=.55,fstop=4.0,seed=6)
def campos(t):return S._cr([(k[0],V(k[1])) for k in K],t)

def spot(t,u,v,d):
    """render script"""
    SC.frame_set(f(t));w=36*d/cam.data.lens;return cam.matrix_world@V(((u-.5)*w,(v-.5)*w*9/16,-d))

def lightkeys(names,pairs):
    for n in names:
        o=D.objects[n]
        if o.data.users>1:o.data=o.data.copy()
        e=o.data.energy
        for t,v in pairs:o.data.energy=e*v;o.data.keyframe_insert('energy',frame=f(t))
def bulbs(test,pairs,tag):
    """render script"""
    for mn in('rm_烛泡','rm_灯泡','rm_乳白玻璃'):
        m0=D.materials[mn];m=None
        for o in SC.objects:
            if o.type not in('MESH','CURVE') or not test(o):continue
            for s in o.material_slots:
                if s.material==m0:
                    if m is None:
                        m=m0.copy();m.name=mn+tag;b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Emission Strength'];e=b.default_value
                        for t,v in pairs:b.default_value=e*v;b.keyframe_insert('default_value',frame=f(t))
                    s.link='OBJECT';s.material=m
def near(p,r):p=V(p);return lambda o:(o.matrix_world.translation.xy-p.xy).length<r
def off(t,d=.5,to=0.):return[(0,1),(t,1),(t+d*.35,.55),(t+d*.55,.62),(t+d,to)]
A=off(2.1,.6);S.dim('灯_吊灯',A);bulbs(lambda o:o.name.startswith('烛泡'),A,'_a')
B=off(3.75,.6);lightkeys(['灯_台灯.002','灯_台灯.005'],B);bulbs(near((-4.08,-.42),.4),B,'_b');S.dim('灯_门厅',B);bulbs(lambda o:o.name.startswith('门厅吸顶灯') or near((7.2,-1.2),.4)(o),B,'_b2')
C=off(5.95,.6,.03);S.dim('灯_画灯',C)
E=off(8.35,.6);lightkeys(['灯_台灯.001','灯_台灯.003','灯_台灯.004'],E);bulbs(lambda o:any(near(p,.4)(o) for p in((2.19,-2.81),(-.72,3.12),(.93,3.24))),E,'_c')
W=off(S.at(1,'很麻烦')+.08,.75);S.dim('灯_壁灯',W)

L0=D.objects['灯_台灯'];L0.data=L0.data.copy();e=L0.data.energy
lamp=lambda t:S._cr([(0,V((1,0,0))),(8,V((1,0,0))),(12,V((.62,0,0))),(16.6,V((.50,0,0))),(18.1,V((.24,0,0))),(21,V((.21,0,0)))],t).x
for fr in range(1,N+1,3):
    t=(fr-1)/30;fl=1 if t>17.9 else 1+.025*math.sin(t*7.1)*math.sin(t*2.3)+rnd.uniform(-.012,.012)
    L0.data.energy=e*lamp(t)*fl;L0.data.keyframe_insert('energy',frame=fr)
bulbs(near((-1.5,-2.81),.3),[(t,lamp(t)) for t in(0,8,12,16.6,18.1,21)],'_d')
S.dim('灯_窗引导',[(0,1.2),(9,2.2),(21,2.2)])
S.led([(0,1)])

def ember(who):
    """render script"""
    c=T.CAST[who];col=c['color'];m=D.materials.new('FALLEN_'+who);m.use_nodes=True;nt=m.node_tree;n=nt.nodes;l=nt.links
    b=next(x for x in n if x.type=='BSDF_PRINCIPLED');oi=n.new('ShaderNodeObjectInfo');sp=n.new('ShaderNodeSeparateColor');l.new(oi.outputs['Color'],sp.inputs[0])
    r1=n.new('ShaderNodeValToRGB');l.new(sp.outputs[0],r1.inputs[0]);q=r1.color_ramp.elements
    q[0].position=.02;q[0].color=(.5,.05,.01,1);q[1].position=.65;q[1].color=(*col,1);l.new(r1.outputs[0],b.inputs['Emission Color'])
    pw=n.new('ShaderNodeMath');pw.operation='POWER';pw.inputs[1].default_value=1.4;l.new(sp.outputs[0],pw.inputs[0])
    mu=n.new('ShaderNodeMath');mu.operation='MULTIPLY';mu.inputs[1].default_value=max(c['glow'],1.5)*S.GLOW*.42;l.new(pw.outputs[0],mu.inputs[0]);l.new(mu.outputs[0],b.inputs['Emission Strength'])
    r2=n.new('ShaderNodeValToRGB');l.new(sp.outputs[0],r2.inputs[0]);q=r2.color_ramp.elements
    q[0].position=0;q[0].color=(*[.035+.10*x for x in col],1);q[1].position=.8;q[1].color=(*col,1);l.new(r2.outputs[0],b.inputs['Base Color'])
    b.inputs['Roughness'].default_value=.72;return m
MAT={}
def curve(who,ch):
    c=T.CAST[who];fn=T._font_for(ch,c['font']);k=f'FL_{fn}_{ord(ch):x}';cu=D.curves.get(k)
    if not cu:
        cu=D.curves.new(k,'FONT');cu.body=ch;cu.font=T.font(fn);cu.size=1;cu.extrude=max(c['weight'],.08)/2;cu.bevel_depth=.008;cu.bevel_resolution=1;cu.offset=-.008;cu.resolution_u=6;cu.align_x='CENTER'
        cu.materials.append(None)
    return cu
RJ=os.path.join(R,'takes','05-05','residue.json')
def mine():
    """render script"""
    out=[]
    for who,w,a,b,sz in(('玛姬','对不起',(.10,.30),(-.52,.12),.18),('小雨','参加人家的葬礼',(.30,-.42),(-1.18,-.62),.17),('玛姬','真的不好',(-.72,.10),(-1.42,-.22),.18),('小雨','把人家给弄丢了',(-1.02,-.98),(-2.0,-1.42),.17)):
        n=len(w)
        for i,ch in enumerate(w):
            u=i/(n-1);x=a[0]+(b[0]-a[0])*(1-u)+rnd.uniform(-.03,.03);y=a[1]+(b[1]-a[1])*(1-u)+rnd.uniform(-.05,.05)
            tilt=math.radians(rnd.choice((22,38,55,68)));yaw=math.radians(118+rnd.uniform(-22,22));roll=math.radians(rnd.uniform(-24,24))
            m=Matrix.Rotation(yaw,3,'Z')@Matrix.Rotation(tilt,3,'X')@Matrix.Rotation(roll,3,'Z')
            out.append({'who':who,'ch':ch,'loc':[x,y,.03],'rot':list(m.to_euler()),'size':sz})
    return out
def load():
    if not os.path.exists(RJ):return mine()
    d=json.load(open(RJ,encoding='utf-8'));d=d if isinstance(d,list) else d.get('chars') or d.get('items');EN=dict(S.CN);out=[]
    for e in d:
        if e.get('object'):
            o=D.objects.get(e['object'])
            if o:o.matrix_world=Matrix.LocRotScale(V(e['loc']),Euler(e['rot']),o.matrix_world.to_scale())
            continue
        w=EN.get(e.get('who'),e.get('who'))
        if e['ch'].strip() and w in T.CAST:out.append({'who':w,'ch':e['ch'],'loc':e['loc'],'rot':e['rot'],'size':e['size']})
    return out
syl=[S.take['lines'][0]['start']+.3]+[w[1] for l in S.take['lines'][:2] for w in l['words']]
path=[(i/10,campos(i/10)) for i in range(0,130)]
for e in load():
    who,ch,h=e['who'],e['ch'],e['size'];p=V(e['loc']);rot=Euler(e['rot'])
    if who not in MAT:MAT[who]=ember(who)
    mid=p+rot.to_matrix()@V((0,h*.4,0));t0,c0=min(path,key=lambda q:(q[1]-mid).length);gap=(c0.xy-mid.xy).length
    G0=.13+h*.45
    if gap<G0 and mid.z<.4:
        d=(mid.xy-c0.xy);d=d.normalized() if d.length>1e-4 else d.__class__((0,1));p.x+=d.x*(G0-gap);p.y+=d.y*(G0-gap)
    up=rot.to_matrix()@V((0,1,0));face=(c0.xy-mid.xy);away=-(up.x*face.x+up.y*face.y)/max(1e-6,face.length)

    sit=math.radians(46)*max(0,min(1,(away+.25)/.7)) if (rot.to_matrix()@V((0,0,1))).z>.9 and p.z<.08 else 0
    want=max(1.0,min(11.2,t0-rnd.uniform(.5,1.7)));td=min(syl,key=lambda s:abs(s-want))+rnd.uniform(0,.1)
    root=T._empty('FALL',None,p);root.rotation_euler=rot;j=T._empty('FALLJ',root)
    o=D.objects.new('倒字_'+ch,curve(who,ch));link(o);o.parent=j;o.scale=(h,)*3;o.material_slots[0].link='OBJECT';o.material_slots[0].material=MAT[who]

    inv=rot.to_matrix().inverted()
    def J(fr,z,a,up=0.):
        j.location=inv@V((0,0,z));j.rotation_euler=(a*.5+sit*up,a*.25,a);j.keyframe_insert('location',frame=fr);j.keyframe_insert('rotation_euler',frame=fr)
    fr=1+rnd.randint(0,6);J(1,0,0);end=f(td);base=.0
    while fr<end-16:
        k=1-.6*(fr/end);base=.62*k*min(1,fr/12)
        for q in range(rnd.choice((2,3,3,4))):
            if fr>=end-14:break
            s=rnd.choice((-1,1));J(fr,0,0,base);J(fr+2,.012*k*rnd.uniform(.6,1.1),.06*k*s,min(1,base+.38*k*rnd.uniform(.7,1.1)));J(fr+5,0,-.02*k*s,base*.93);fr+=6
        J(fr,0,0,base*.8);fr+=rnd.randint(5,12)
    J(end-3,0,0,base*.8);J(end,.004,.03,base*.95+.05);J(end+9,0,-.01,base*.5);J(end+17,0,0,0);J(end+20,0,0,.035);J(end+25,-.002,0,0)
    for a,r in((1,1),(max(2,end-6),1),(end,1.25),(end+4,.62),(end+9,.34),(end+15,.38),(end+34,0)):o.color=(r,1,1,1);o.keyframe_insert('color',frame=a)

def glow(L,pairs):
    for c in L.chars:
        for t,v in pairs:c['o'].color=(v,1,1,1);c['o'].keyframe_insert('color',frame=f(t))
PH=P(.006,.18,.0)
def he(i,text,loc,size,at,line=1.2,align='LEFT',g=None,n=1.):
    r=S.say(i,text,loc=loc,face=cam,size=size,aim_frame=f(at),align=align,line=line,glow=T.CAST['他']['glow']*S.GLOW*(g or 1))

    yaw=math.atan2(*(campos(at)-r.root.location).xy.yx)+math.pi/2;r.root.rotation_euler=(math.pi/2,0,yaw);iv=r.root.rotation_euler.to_matrix().inverted()
    for c in r.chars:
        p=c['pos'];p.animation_data_clear();c['o'].animation_data_clear();b=V(c['base']);w=r.root.location+r.root.rotation_euler.to_matrix()@b;d=(PH-w);d.z*=.35;a=c['f']
        for q,v in((-3,.26),(3,.07),(9,.009),(15,0)):p.location=b+iv@(d*v);p.keyframe_insert('location',frame=a+q)
        for q,k,al in((-4,0,0),(-2,.3,.6),(3,1.25*n,1),(14,n,1)):c['o'].color=(k,1,1,al);c['o'].keyframe_insert('color',frame=a+q)
    return r
a1=he(0,'去追。',spot(1.0,.40,.70,1.9),.15,1.6)
q=spot(2.6,.45,.42,2.35);a2=he(0,'明天早上',q+V((0,0,.27)),.125,2.6);a3=he(0,'9点30分',q,.215,3.0,g=1.25)
b1=he(0,'教堂里\n要给这位老先生\n做葬礼弥撒',spot(4.2,.27,.74,2.35),.12,5.0)
q=spot(6.5,.33,.44,2.0);c1=he(0,'会来',q+V((0,0,.21)),.105,6.8);c2=he(0,'400个人',q,.175,6.9,g=1.25)
q=spot(8.6,.35,.76,2.25);d1=he(1,'如果到时候\n还找不到他',q,.105,10.2);d2=he(1,'这边有一位司机',q-V((0,0,.27)),.105,10.4)
yw=d2.root.rotation_euler.to_matrix();d3=he(1,'会',q-V((0,0,.44)),.105,10.4);d4=he(1,'很麻烦',q-V((0,0,.44))+yw@V((.125,0,0)),.14,10.4,g=1.2)
def out(L,t,d=.8):
    """render script"""
    for i,c in enumerate(L.chars):
        o=c['o'];p=c['pos'];b=V(c['base']);u=t+i*.03
        for q,k,al in((0,1,1),(.35,.35,.95),(.7,.05,.6),(1,0,0)):o.color=(k,1,1,al);o.keyframe_insert('color',frame=f(u+q*d))
        p.location=b;p.keyframe_insert('location',frame=f(u));p.location=b+V((0,-.035,0));p.keyframe_insert('location',frame=f(u+d))
out(a1,2.25,.6);out(a2,4.15);out(a3,4.45);out(b1,6.75);out(c1,8.15);out(c2,8.2)
for L in(d1,d2,d3,d4):out(L,12.15,.9)

import bmesh
me=D.meshes.new('PEWS');bm=bmesh.new();lay=bm.verts.layers.float.new('t0');ax=V((-1.40,-2.55,0));fw=(V((-.62,-.52,0))-ax).normalized();rt=V((-fw.y,fw.x,0))
for r in range(20):
    for c in range(20):
        x=(c-9.5)*.052+(.055 if c>9 else -.055);p=ax+fw*(.42+r*.075)+rt*x;p.z=.030
        q=bmesh.ops.create_icosphere(bm,subdivisions=1,radius=.0036,matrix=Matrix.Translation(p))
        t0=(19-r)*.030+abs(c-9.5)*.012+rnd.uniform(0,.05)
        for v in q['verts']:v[lay]=t0
bm.to_mesh(me);bm.free();po=D.objects.new('PEWS',me);link(po);po.visible_shadow=False
m=D.materials.new('PEWS');m.use_nodes=True;nt=m.node_tree;n=nt.nodes;l=nt.links;n.clear();at=n.new('ShaderNodeAttribute');at.attribute_name='t0'
tv=n.new('ShaderNodeValue');tv.name='T';s0=S.at(0,'400个人')-.05
for t in(0,21):tv.outputs[0].default_value=t-s0;tv.outputs[0].keyframe_insert('default_value',frame=f(t))
for fc in T._fc(nt):
    for k in fc.keyframe_points:k.interpolation='LINEAR'
def mth(op,a,b=None):
    x=n.new('ShaderNodeMath');x.operation=op
    for i,v in enumerate((a,b)):
        if v is None:continue
        if isinstance(v,(int,float)):x.inputs[i].default_value=v
        else:l.new(v,x.inputs[i])
    return x.outputs[0]
age=mth('SUBTRACT',tv.outputs[0],at.outputs['Fac'])
def ramp(a,b,c,d):
    x=n.new('ShaderNodeMapRange');x.interpolation_type='SMOOTHSTEP';l.new(age,x.inputs[0])
    for i,v in zip((1,2,3,4),(a,b,c,d)):x.inputs[i].default_value=v
    return x.outputs[0]
on=mth('MULTIPLY',ramp(0,.12,0,1),ramp(.9,2.0,1,0))
em=n.new('ShaderNodeEmission');em.inputs[0].default_value=(1,.72,.40,1);l.new(mth('MULTIPLY',on,3.2),em.inputs[1]);tr=n.new('ShaderNodeBsdfTransparent');mx=n.new('ShaderNodeMixShader');ou=n.new('ShaderNodeOutputMaterial')
l.new(mth('MINIMUM',mth('MULTIPLY',on,6),1.0),mx.inputs[0]);l.new(tr.outputs[0],mx.inputs[1]);l.new(em.outputs[0],mx.inputs[2]);l.new(mx.outputs[0],ou.inputs[0]);me.materials.append(m)
po.hide_render=True;po.keyframe_insert('hide_render',frame=1);po.hide_render=False;po.keyframe_insert('hide_render',frame=f(s0)-1);po.hide_render=True;po.keyframe_insert('hide_render',frame=f(s0+3.2))

VG=.62
def vic(text,loc,size,at,fall,align='CENTER',g=1.):
    r=S.say(2,text,loc=loc,rot=(math.radians(88),0,math.radians(184)),size=size,align=align,line=1.25,glow=VG*g,weight=.035)
    for c in r.chars:
        p=c['pos'];p.animation_data_clear();c['o'].animation_data_clear();b=V(c['base']);a=c['f']
        for q,z in((-4,fall),(6,fall*.42),(20,fall*.06),(34,0)):p.location=b+V((0,z,0));p.keyframe_insert('location',frame=a+q)
        for q,k,al in((-4,0,0),(3,1.1,1),(14,1,1)):c['o'].color=(k,1,1,al);c['o'].keyframe_insert('color',frame=a+q)
    return r
v1=vic('那位司机会很麻烦，\n是什么意思？',(-1.36,-2.56,.915),.054,14,.07)
v2=vic('是会被',(-1.155,-2.60,.936),.036,16.6,.06)
v3=vic('开除',(-1.155,-2.60,.845),.072,16.6,.10)
v4=vic('还是',(-1.590,-2.60,.936),.036,16.6,.06)
v5=vic('会死',(-1.590,-2.60,.845),.072,16.6,.10)
for c in v1.chars:
    o=c['o'];p=c['pos'];b=V(c['base'])
    for t,y in((14.95,0),(15.7,.10)):p.location=b+V((0,y,0));p.keyframe_insert('location',frame=f(t))
    for t,k,al in((14.95,1,1),(15.55,.1,0)):o.color=(k,1,1,al);o.keyframe_insert('color',frame=f(t))
for L in(v2,v3):
    for c in L.chars:
        for t,k in((17.40,1),(17.48,.35),(17.56,.5),(17.95,0)):c['o'].color=(k,1,1,1);c['o'].keyframe_insert('color',frame=f(t))
    q=L.root;z=q.location.z
    for t,d in((17.4,0),(18.1,.012),(18.5,.010)):q.location.z=z+d;q.keyframe_insert('location',index=2,frame=f(t))
for L in(v4,v5):
    q=L.root;z=q.location.z
    for t,d in((17.4,0),(18.1,-.012),(18.5,-.010)):q.location.z=z+d;q.keyframe_insert('location',index=2,frame=f(t))

    for c in L.chars:
        for t,k,al in((17.80,1,1),(18.2,.2,0)):c['o'].color=(k,1,1,al);c['o'].keyframe_insert('color',frame=f(t))

sx,sy=.150,.105;me=D.meshes.new('FOG');nx,ny=30,21
vs=[TOP@V((-.030+sx*i/nx,.108+sy*j/ny,.0016-.0018*max(0,(j/ny-.45)))) for j in range(ny+1) for i in range(nx+1)]
me.from_pydata(vs,[],[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]);uv=me.uv_layers.new()
for lo in me.loops:
    k=lo.vertex_index;uv.data[lo.index].uv=((-.030+sx*(k%(nx+1))/nx)*10,(.108+sy*(k//(nx+1))/ny)*10)
fo=D.objects.new('FOG',me);link(fo);fo.visible_shadow=False
m=D.materials.new('FOG');m.use_nodes=True;nt=m.node_tree;n=nt.nodes;l=nt.links;b=next(x for x in n if x.type=='BSDF_PRINCIPLED')
uvn=n.new('ShaderNodeTexCoord');am=n.new('ShaderNodeValue')
def dist(cx,cy,kx,ky):
    a=n.new('ShaderNodeVectorMath');a.operation='SUBTRACT';l.new(uvn.outputs['UV'],a.inputs[0]);a.inputs[1].default_value=(cx,cy,0)
    c=n.new('ShaderNodeVectorMath');c.operation='MULTIPLY';l.new(a.outputs[0],c.inputs[0]);c.inputs[1].default_value=(kx,ky,0)
    c2=n.new('ShaderNodeVectorMath');c2.operation='LENGTH';l.new(c.outputs[0],c2.inputs[0]);return c2.outputs['Value']
nz=n.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=9;nz.inputs['Detail'].default_value=6;l.new(uvn.outputs['UV'],nz.inputs['Vector'])
fine=n.new('ShaderNodeTexNoise');fine.inputs['Scale'].default_value=170;fine.inputs['Detail'].default_value=2;l.new(uvn.outputs['UV'],fine.inputs['Vector'])
d=mth('ADD',dist(.42,1.86,1.35,2.6),mth('MULTIPLY',mth('SUBTRACT',nz.outputs[0],.5),.55))
edge=mth('SUBTRACT',am.outputs[0],d);age=edge;body=ramp(0,.42,0,1)
al=mth('MULTIPLY',body,mth('ADD',.50,mth('MULTIPLY',fine.outputs[0],.45)));l.new(al,b.inputs['Alpha'])
b.inputs['Base Color'].default_value=(.80,.86,.92,1);b.inputs['Roughness'].default_value=.95;b.inputs['Emission Color'].default_value=(.75,.86,1,1);b.inputs['Emission Strength'].default_value=.012
for t,v in((0,-.5),(18.28,-.4),(18.55,.42),(18.95,.92),(19.5,1.02),(20.1,.90),(21,.45)):am.outputs[0].default_value=v;am.outputs[0].keyframe_insert('default_value',frame=f(t))
me.materials.append(m)
z=S.say(3,'会死',loc=(0,0,0),rot=(0,0,0),size=.034,weight=.03,glow=T.CAST['他']['glow']*S.GLOW*1.0,align='LEFT',light=False)
z.root.matrix_world=TOP@Matrix.Translation((.0235,.1735,.0008))
for c in z.chars:
    p=c['pos'];p.animation_data_clear();o=c['o'];o.animation_data_clear();b0=V(c['base']);a=c['f']
    if c['ch']=='。':o.hide_render=True;continue
    for q,v in((-4,1),(14,.12),(30,0)):p.location=b0+V((-.010*v,-.002*v,0));p.keyframe_insert('location',frame=a+q)
    for q,k,x in((-4,0,0),(5,.55,.55),(16,1,1),(40,.85,1)):o.color=(k,1,1,x);o.keyframe_insert('color',frame=a+q)

for c in('墙钟','门厅','门厅地面','行李箱','购物袋','兰花'):S.hide(c) if c in('门厅地面','行李箱','购物袋') else None
SC.frame_set(1)
if os.environ.get('CHK'):
    from bpy_extras.object_utils import world_to_camera_view as wv
    for nm,L,ts in(('去追',a1,(1.4,2.5)),('明天',a2,(2.6,3.4,4.5)),('930',a3,(2.8,3.4,4.5)),('教堂',b1,(4.4,5.2,6.0,7)),('会来',c1,(6.4,7.0,8)),('400',c2,(6.6,7.1,8.2)),('如果',d1,(8.6,9.6,11)),('这边',d2,(10.2,11.2,12.2)),('很麻烦',d4,(11.4,12,12.6)),('那位',v1,(13.6,14.9)),('开除',v3,(16,17.2,17.8)),('会死?',v5,(16.7,17.4,17.9)),('会死',z,(18.7,19.4,20.9))):
        for t in ts:
            SC.frame_set(f(t));q=[]
            for c in L.chars:
                M=c['o'].matrix_world
                for u in((-.5,-.12,0),(.5,.88,0)):q.append(wv(SC,cam,M@V(u)))
            h=[abs(q[i+1].y-q[i].y) for i in range(0,len(q),2)]
            print('##',nm,t,'x %.2f..%.2f y %.2f..%.2f 字高 %.3f..%.3f'%(min(a.x for a in q),max(a.x for a in q),min(a.y for a in q),max(a.y for a in q),min(h),max(h)))
