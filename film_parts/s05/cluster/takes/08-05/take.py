"""render script"""
import sys,os;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'));import sc08 as K
import bpy,math,random
import numpy as np
sys.path.insert(0,K.CL+'/lib');import look
from mathutils import Vector,Matrix,Euler,Quaternion,noise
S,O=K.S,K.O;F=480;K.setup(F);K.S.render.motion_blur_position='START';R0=random.Random(805)
sm=lambda a,b,x:(lambda u:u*u*(3-2*u))(min(1,max(0,(x-a)/(b-a))))
MAT=bpy.data.materials

GZ=.235
YS=35.0;V=8.0;T1=7.0;T2=11.0;X0,X1=.6,6.33;YA,YB=YS-32,YS-1.4
STOP=V*T1+V*(T2-T1)/2;YB0=YS-STOP
def yc(t):
    if t<=T1:return YB0+V*t
    u=min(t,T2)-T1;return YB0+V*T1+V*u-V*u*u/(2*(T2-T1))
def xp(y):return X0+(X1-X0)*sm(YA,YB,y)+.1*math.sin(.045*y)
def pose(t):
    y=yc(t);a=Vector((xp(y+1.36),y+1.36));b=Vector((xp(y-2.84),y-2.84));d=(a-b).normalized();c=a-d*1.36
    return c.x,c.y,math.pi-math.atan2(d.x,d.y)
if 'HEARSE' not in O:
    with bpy.data.libraries.load(K.CL+'/sets/sc08_hearse.blend',link=False) as(_f,_t):_t.collections=[c for c in _f.collections if c in('HEARSE','ROSES_TILTED') or c.startswith('HERO_')]
    for c in _t.collections:
        if c.name not in S.collection.children:S.collection.children.link(c)
    bpy.context.view_layer.update()
H=K.hearse((pose(0)[0],pose(0)[1],GZ),math.pi)
K.state(curtain='留缝',phone='来电',roses='TILTED');K.lamps(屏幕仪表=.35)
for f in range(1,F+1):
    t=(f-1)/30;x,y,rz=pose(t);v=max(0,(yc(t+.02)-yc(t-.02))/.04)
    acc=0 if t<T1 or t>T2 else 1
    n=lambda k,s:noise.noise(Vector((t*s,k*9.1,3.3)))
    dip=sm(T1,T1+.5,t)*(1-sm(T2-.1,T2+.12,t));reb=0 if t<T2 else math.exp(-(t-T2)*3.2)*math.sin((t-T2)*9)
    rl=K.spline([(0,0),(9.7,0),(9.95,1.25),(10.25,-.35),(10.5,.75),(10.8,-1.15),(11.15,-.55),(11.5,-.85),(12,-.75),(16,-.75)],t) if t>9.7 else 0
    sk=.028*sm(10.2,11.0,t)
    H.location=(x,y,GZ-sk+.006*n(1,3)*v/V);H.rotation_euler=(math.radians(.75*dip-.45*reb+.12*n(2,2.4)*v/V),math.radians(rl+.25*n(3,1.7)*v/V),rz)
    H.keyframe_insert('location',frame=f);H.keyframe_insert('rotation_euler',frame=f)
K.fix(H)
def steer(t):
    y=yc(t)+1.36;h=1.;return math.atan(4.2*(xp(y+h)-2*xp(y)+xp(y-h))/h**2)*(1-sm(T2-.3,T2,t)*.6)
for n in('FL','FR','RL','RR'):
    w=O['WHEEL_'+n];c=sum((Vector(q) for q in w.bound_box),Vector())/8
    if c.length>.05:
        w.data=w.data.copy();w.data.transform(Matrix.Translation(-c));w.location=w.matrix_basis@c
    w.rotation_mode='XYZ';b=w.rotation_euler.copy()
    for f in range(1,F+1,1):w.rotation_euler=(b.x+(yc((f-1)/30)-YB0)/.375,b.y,b.z);w.keyframe_insert('rotation_euler',frame=f,index=0)
    if n[0]=='F':
        for f in range(1,F+1,2):w.rotation_euler.z=b.z-steer((f-1)/30);w.keyframe_insert('rotation_euler',frame=f,index=2)
    K.fix(w)
sw=O['方向盘_转'];b=sw.rotation_euler.copy()
sw.rotation_mode='XYZ'
for f in range(1,F+1,2):sw.rotation_euler=(b.x,b.y,b.z+steer((f-1)/30)*5);sw.keyframe_insert('rotation_euler',frame=f)

BL=[(4+2*k,5.2+2*k) for k in range(7)]
def flash(set_,on,off,k=lambda i:1):
    set_(1,off)
    for i,(a,b) in enumerate(BL):
        fa,fb=1+round(a*30),1+round(b*30)
        if fa>F:break
        set_(fa-1,off);set_(fa+1,on*k(i));set_(fb,on*k(i)*.92);set_(fb+4,off)
def lampkey(o):
    def g(f,v):o.data.energy=v;o.data.keyframe_insert('energy',frame=f)
    return g
BLUE=(.50,.74,1)
roof=K.light('闪_车顶',  'POINT',(0,-.05,1.40),1,BLUE,.16,parent=H);roof2=K.light('闪_后厢','POINT',(0,1.5,1.70),1,BLUE,.10,parent=H)
ph=K.light('闪_手机','AREA',(-.075,.06,.74),1,BLUE,.09,look=(-.2,1.2,1.25),parent=H)
for l in(roof,roof2,ph):l.visible_camera=False;l.visible_glossy=False
flash(lampkey(roof),120,.0,lambda i:[1,1,1,.16,.10,.045,.03][i]);flash(lampkey(roof2),60,.0,lambda i:[1,1,1,.3,.10,.02,.02][i]);flash(lampkey(ph),5,.03,lambda i:[1,1,1,1,2.2,.8,.6][i])
slit=K.light('闪_帘缝','AREA',(-.02,.67,1.33),1,BLUE,.13,look=(0,1.9,1.47),parent=H);slit.visible_camera=False;slit.visible_glossy=False;flash(lampkey(slit),4.5,.0);K.fix(slit.data)
for l in(roof,roof2,ph):K.fix(l.data)
for n,a,b,e,z in(('左',(.92,-.15,1.42),(3.2,-.1,0),46,.9),('右',(-.92,-.15,1.42),(-3.2,-.1,0),46,.9),('左后',(.90,1.7,1.45),(3.2,1.8,0),26,1.2),('右后',(-.90,1.7,1.45),(-3.2,1.8,0),26,1.2),('前',(0,-1.35,1.32),(0,-5,.2),30,1.0)):
    l=K.light('闪_漏'+n,'AREA',a,1,BLUE,z,look=b,parent=H);l.data.shape='RECTANGLE';l.data.size_y=.3;l.data.spread=2.3;l.visible_camera=False;l.visible_glossy=False
    flash(lampkey(l),e,0,lambda i:[1,1,1,.8,.7,.6,.6][i]);K.fix(l.data)

if 'ROSES_TILTED_ROOT' in O:O['ROSES_TILTED_ROOT'].location.y-=.09
SCR=O['iPhone_屏_来电']
def scr(f,v):SCR['screen_power']=v;SCR.keyframe_insert('["screen_power"]',frame=f)
flash(scr,.55,.13,lambda i:[1.4,1.4,1.4,1.4,1.4,1,1][i])
K.fix(SCR)
for n_,dx_ in(('帘_留缝_左',.03),('帘_留缝_左_环',.03),('帘_留缝_右',-.03),('帘_留缝_右_环',-.03)):
    if n_ in O:o=O[n_];o.location.x+=dx_/max(1e-6,o.matrix_world.to_scale().x)

p=O['iPhone'];M0=p.matrix_basis.copy();PHM=H.matrix_world.inverted()@p.matrix_world;base=PHM.to_translation();SC=PHM@Vector((0,.105,.003))
ang=[38,31,25,20,14,6,0,0]
for f in range(1,F+1):
    t=(f-1)/30;i=sum(1 for a,b in BL if t>=b);on=any(a<=t<b for a,b in BL);A=ang[i]
    if on:A+=(ang[i+1]-ang[i])*sm(BL[i][0],BL[i][1],t)
    j=[R0.uniform(-1,1) for _ in range(4)] if on else [0]*4
    M=Matrix.Translation(base+Vector((j[0]*.0007,j[1]*.0007,abs(j[2])*.0005)))@Matrix.Rotation(math.radians(A+j[3]*.35),4,'Z')@Matrix.Translation(-base)@M0
    p.location=M.to_translation();p.rotation_quaternion=M.to_quaternion();p.keyframe_insert('location',frame=f);p.keyframe_insert('rotation_quaternion',frame=f)
K.fix(p)

for sx in(-1,1):
    l=K.light('大灯','SPOT',(.72*sx,-2.42,.72),420,(1,.93,.80),.05,look=(.72*sx,-14,-.2),parent=H);l.data.spot_size=1.1;l.data.spot_blend=.8;l.visible_camera=False
    K.light('尾灯','POINT',(.62*sx,3.78,1.2),5,(1,.03,.01),.12,parent=H).visible_camera=False
br=K.light('刹车灯','AREA',(0,3.86,1.35),0,(1,.03,.01),.9,look=(0,8,.2),parent=H);br.visible_camera=False
K.kf(br.data,'energy',[(1,0),(1+int(T1*30),0),(4+int(T1*30),32),(F,32)])
tl=MAT['H_tail'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'] if 'Principled BSDF' in MAT['H_tail'].node_tree.nodes else next(n for n in MAT['H_tail'].node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Emission Strength']
for f,v in((1,2.2),(1+int(T1*30),2.2),(4+int(T1*30),9),(F,9)):tl.default_value=v;tl.keyframe_insert('default_value',frame=f)
K.fix(MAT['H_tail'].node_tree)
am=MAT['H_amber'].copy();am.name='H_amber_右';b=O['BODY'].data;b.materials.append(am);ia=next(i for i,m in enumerate(b.materials) if m.name=='H_amber');ir=len(b.materials)-1
for q in b.polygons:
    if q.material_index==ia and q.center.x<0:q.material_index=ir
ae=next(n for n in am.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs;ae['Emission Color'].default_value=(1,.28,.01,1);ae=ae['Emission Strength']
bs=K.light('转向灯映进车里','AREA',(-.74,-.55,1.22),0,(1,.30,.03),.22,look=(.25,.35,1.15),parent=H);bs.visible_glossy=False
bl=[K.light('转向灯前','POINT',(-1.02,-1.95,.72),0,(1,.30,.02),.06,parent=H),K.light('转向灯后','POINT',(-.80,3.86,1.2),0,(1,.30,.02),.06,parent=H)]
f=1+int(5.2*30);ae.keyframe_insert('default_value',frame=1)
for l in bl:l.data.keyframe_insert('energy',frame=1);l.visible_camera=False
while f<F:
    for g,v in((f-1,0),(f+1,1),(f+11,1),(f+14,0)):
        ae.default_value=22*v;ae.keyframe_insert('default_value',frame=g)
        for l in bl:l.data.energy=13*v;l.data.keyframe_insert('energy',frame=g)
        bs.data.energy=.35*v*(g>330);bs.data.keyframe_insert('energy',frame=g)
    f+=22
K.fix(am.node_tree);[K.fix(l.data) for l in bl+[bs]]
tn=next(n for n in MAT['H_tint'].node_tree.nodes if n.type=='BSDF_TRANSPARENT');tn.inputs['Color'].default_value=(.42,.45,.46,1)
def snowcap(mn,amt):
    m=MAT[mn];n=m.node_tree.nodes;L=m.node_tree.links;o=next(x for x in n if x.type=='OUTPUT_MATERIAL');s=o.inputs[0].links[0].from_socket
    d=n.new('ShaderNodeBsdfDiffuse');d.inputs[0].default_value=(.78,.82,.88,1);g=n.new('ShaderNodeNewGeometry');sp=n.new('ShaderNodeSeparateXYZ');L.new(g.outputs['Normal'],sp.inputs[0])
    tc=n.new('ShaderNodeTexCoord');nz=n.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=2.6;nz.inputs['Detail'].default_value=9;nz.inputs['Roughness'].default_value=.68;L.new(tc.outputs['Object'],nz.inputs['Vector'])
    a=n.new('ShaderNodeMath');a.operation='MULTIPLY_ADD';L.new(sp.outputs[2],a.inputs[0]);a.inputs[1].default_value=1.0;L.new(nz.outputs[0],a.inputs[2]);r=n.new('ShaderNodeMapRange');L.new(a.outputs[0],r.inputs[0]);r.inputs[1].default_value=1.36;r.inputs[2].default_value=1.56;r.inputs[4].default_value=amt
    x=n.new('ShaderNodeMixShader');L.new(r.outputs[0],x.inputs[0]);L.new(s,x.inputs[1]);L.new(d.outputs[0],x.inputs[2]);L.new(x.outputs[0],o.inputs[0])
for m in('H_paint','H_landau'):snowcap(m,.85)

nt=MAT['街上的雪'].node_tree;N=nt.nodes;L=nt.links
for v in('TRACK_X','TRACK_Y'):nt.driver_remove(f'nodes["{v}"].outputs[0].default_value')
ty=N['TRACK_Y'].outputs[0]
for f in range(1,F+1):ty.default_value=yc((f-1)/30)-2.84;ty.keyframe_insert('default_value',frame=f)
K.fix(nt)
sx=next(l.from_node for l in L if l.to_node.name=='Math.021' and l.from_node.type=='SEPXYZ')
mr=N.new('ShaderNodeMapRange');mr.interpolation_type='SMOOTHSTEP';L.new(sx.outputs[1],mr.inputs[0])
for i,v in((1,YA),(2,YB),(3,X0),(4,X1)):mr.inputs[i].default_value=v
for l in [l for l in L if l.from_node.name=='TRACK_X']:
    s=l.to_socket;L.remove(l);L.new(mr.outputs[0],s)
S['signal']=0
G0={74:-9,75:-9,76:1.1,77:1.9,78:2.7,79:3.4,80:4.1,81:4.7,82:5.2,83:5.7,84:6.2}
def step(o,path,f,a,b,index=-1):
    o.driver_remove(path);
    if f<=1:setattr(o,path,b);return
    for g,v in((1,a),(f,b)):setattr(o,path,v);o.keyframe_insert(path,frame=g)
    K.fix(o,'CONSTANT',path)
def glow(name,f,a,b):
    m=MAT[name].copy();e=m.node_tree.nodes['Emission'].inputs[1];m.node_tree.driver_remove('nodes["Emission"].inputs[1].default_value')
    if f<=1:e.default_value=b;return m
    for g,v in((1,a),(f,b)):e.default_value=v;e.keyframe_insert('default_value',frame=g)
    K.fix(m.node_tree,'CONSTANT');return m
for st in range(69,87):
    for sd in('西北','东南'):
        n=f'信号灯_{st}_{sd}';o=O.get(n)
        if not o:continue
        go=1+round(G0.get(st,-9)*30);own=sd=='西北'
        if not own and go>1:go-=12
        for o2 in [q for q in O if q.name.startswith(n+'_')]:
            c='R' if ('_R' in o2.name[len(n):] or '亮R' in o2.name) else 'G';a,b=((1,0) if c=='R' else (0,1)) if own else ((0,1) if c=='R' else (1,0))
            if o2.type=='LIGHT':k=700 if c=='R' else 420;step(o2.data,'energy',go,a*k,b*k)
            else:
                big='3.0' in o2.name;B=((2.86,.154,.077) if big else (260,14,7)) if c=='R' else ((.10,2.0,.75) if big else (10,150,56))
                step(o2,'color',go,[a*q for q in B]+[1],[b*q for q in B]+[1])
        me=o.data=o.data.copy()
        for i,m in enumerate(me.materials):
            if m.name in('信号_MR','信号_MG','信号_XG','信号_XR'):
                c=m.name[-1];a,b=((1,0) if c=='R' else (0,1)) if own else ((0,1) if c=='R' else (1,0));me.materials[i]=glow(m.name,go,.02+45*a,.02+45*b)

B=next(n for n in N if n.type=='BSDF_PRINCIPLED');BM=next(n for n in N if n.type=='BUMP')
def M_(op,a,b=None,c=None):
    n=N.new('ShaderNodeMath');n.operation=op
    for i,v in enumerate((a,b,c)):
        if v is None:continue
        if hasattr(v,'node'):L.new(v,n.inputs[i])
        else:n.inputs[i].default_value=v
    return n.outputs[0]
def MR(v,a,b,c=0,d=1):
    n=N.new('ShaderNodeMapRange');L.new(v,n.inputs[0])
    for i,x in enumerate((a,b,c,d)):n.inputs[i+1].default_value=x
    return n.outputs[0]
def NZ(sc,det=6,rough=.65):
    n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;n.inputs['Roughness'].default_value=rough;L.new(sx.inputs[0].links[0].from_socket,n.inputs['Vector']);return n.outputs[0]
X,Y=sx.outputs[0],sx.outputs[1];n1,n2,n3=NZ(3.1),NZ(.35,3),NZ(38,3,.7);old=None
for cx_,am_,ph0,wd in((-2.7,.22,0,.20),(-2.35,.30,1.7,.16),(3.0,.25,3.1,.20),(3.3,.35,4.4,.15),(.2,.45,2.2,.14)):
    d=M_('ABSOLUTE',M_('SUBTRACT',M_('ABSOLUTE',M_('SUBTRACT',M_('SUBTRACT',X,cx_),M_('MULTIPLY',M_('SINE',M_('ADD',M_('MULTIPLY',Y,.043),ph0)),am_))),.80))
    g_=MR(M_('ADD',d,M_('MULTIPLY_ADD',n1,.34,-.17)),wd*.55,wd,1,0);old=g_ if old is None else M_('MAXIMUM',old,g_)
rd=MR(M_('ABSOLUTE',X),6.0,7.2,1,0);old=M_('MULTIPLY',M_('MULTIPLY',old,rd),MR(n2,.32,.62,.25,.85))
grit=M_('MULTIPLY',MR(n3,.60,.70),MR(M_('ADD',n1,M_('MULTIPLY',old,.25)),.45,.72,0,.75));edge=M_('MULTIPLY',MR(M_('ABSOLUTE',M_('SUBTRACT',M_('ABSOLUTE',X),7.5)),.25,.95,1,0),MR(n1,.40,.62,.15,.8))
src=B.inputs['Base Color'].links[0].from_socket
for fac,col in((M_('MULTIPLY',old,.9),(.20,.19,.185,1)),(edge,(.36,.33,.30,1)),(grit,(.13,.115,.10,1))):
    x=N.new('ShaderNodeMix');x.data_type='RGBA';i=[q for q in x.inputs if q.enabled];L.new(fac,i[0]);L.new(src,i[1]);i[2].default_value=col;src=next(q for q in x.outputs if q.enabled)
x=N.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';i=[q for q in x.inputs if q.enabled];i[0].default_value=1;L.new(src,i[1]);gy=N.new('ShaderNodeCombineColor');g1=MR(n2,.3,.7,.40,.68);L.new(g1,gy.inputs[0]);L.new(g1,gy.inputs[1]);L.new(g1,gy.inputs[2]);L.new(gy.outputs[0],i[2]);src=next(q for q in x.outputs if q.enabled)
L.new(src,B.inputs['Base Color']);hs=BM.inputs['Height'].links[0].from_socket
L.new(M_('ADD',hs,M_('ADD',M_('MULTIPLY',old,-.055),M_('ADD',M_('MULTIPLY',n3,.012),M_('MULTIPLY',n1,.05)))),BM.inputs['Height'])

import zlib
def rk(n,salt=''):return (zlib.crc32((n+salt).encode())%10007)/10007
for o in O:
    if o.type=='LIGHT' and o.name.startswith('路灯光'):
        y=o.matrix_world.translation.y;x=o.matrix_world.translation.x;k=[.95,.75,.55,.12][int(rk(o.name)*4)];o.data=o.data.copy();o.data.energy*=k;o.data.color=(1,.47,.14)
        id_=o.name.split('_')[1]
        for a,q in(('光晕_',.35),('灯头亮_',.8),('灯头晕_',.45)):
            h=O.get(a+id_)
            if h:h.color=[c*q*max(.15,k) for c in h.color[:3]]+[1]
    if o.type=='LIGHT' and o.name.startswith(('门灯','棚下灯')):o.data=o.data.copy();o.data.energy*=.25 if rk(o.name)<.6 else .9
wn=MAT['窗户'].node_tree;wl=wn.nodes['Math.018'];wa=wn.nodes['Attribute.003'].outputs['Factor'];q=wn.nodes.new('ShaderNodeMath');q.operation='MULTIPLY';q.inputs[1].default_value=7.13;wn.links.new(wa,q.inputs[0]);q2=wn.nodes.new('ShaderNodeMath');q2.operation='FRACT';wn.links.new(q.outputs[0],q2.inputs[0]);q3=wn.nodes.new('ShaderNodeMapRange');wn.links.new(q2.outputs[0],q3.inputs[0])
for i,v in((1,.72),(2,.74),(3,.02),(4,.75)):q3.inputs[i].default_value=v
wn.links.new(q3.outputs[0],wl.inputs[1])
for i,k in((0,.0),(1,.16),(2,0.),(3,.05),(4,0.),(5,0.),(6,.03)):MAT[f'橱窗灯_{i}'].node_tree.nodes['Emission'].inputs[1].default_value*=k
for m in('雪','屋顶的雪'):
    n=MAT[m].node_tree;b=next(q for q in n.nodes if q.type=='BSDF_PRINCIPLED').inputs['Base Color']
    if b.is_linked:
        x=n.nodes.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';i=[q for q in x.inputs if q.enabled];i[0].default_value=1;n.links.new(b.links[0].from_socket,i[1]);i[2].default_value=(.45,.46,.5,1);n.links.new(next(q for q in x.outputs if q.enabled),b)
    else:b.default_value=(.50,.52,.56,1)

sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import road as RD
FR=list(range(0,361,3));RD.hide_old('madison')
TR=[RD.wheel_track([pose(i/30) for i in FR],x,y,w=.245,frames=[i+1 for i in FR]) for x,y in((-.83,-1.36),(.83,-1.36),(-.83,2.84),(.83,2.84))]
GR=RD.lay(x=(-8.3,8.3),y=(-46,60),datum=GZ-.01,tracks=TR,lanes=(-2.7,3.0),kerbs=((-8.3,-1),(8.3,1)),fine=[(-1,-24,3),(7.4,36,2.2)],bury='街面_麦迪逊近',fresh=.32)

K.vis(O.get('雪花_窗前'),False)
for a,b in((0,3),(2,1),(4,6),(5,1)):
    for n in O[f'橱窗_{a}'].modifiers[0].node_group.nodes:
        if n.bl_idname=='GeometryNodeObjectInfo':n.inputs[0].default_value=next(q for q in O if q.name.startswith(f'橱窗_{b}_'))
w=S.world.node_tree.nodes['Background'].inputs;w[0].default_value=(.10,.13,.19,1);w[1].default_value=.022
CV=[];CFc=[]
def lump(c,r,fl):
    b=len(CV);k=6;CV.append(c+Vector((0,0,r*fl)));a0=R0.random()*6
    for j in range(2):
        for i in range(k):a=a0+i*math.tau/k;q=r*[.7,1.05][j]*R0.uniform(.75,1.2);CV.append(c+Vector((q*math.cos(a),q*math.sin(a),r*[.6*fl,-.35][j]*R0.uniform(.8,1.2))))
    for i in range(k):CFc.append((b,b+1+i,b+1+(i+1)%k));CFc.append((b+1+i,b+1+k+i,b+1+k+(i+1)%k,b+1+(i+1)%k))

sg=MAT.new('店名');sg.use_nodes=True;b=sg.node_tree.nodes['Principled BSDF'].inputs;b['Base Color'].default_value=(.7,.5,.25,1);b['Metallic'].default_value=1;b['Roughness'].default_value=.3;b['Emission Color'].default_value=(1,.72,.42,1);b['Emission Strength'].default_value=.5
for tx,x,y in(('HALVORSEN PIKE',12.05,20.7),('Orsolei',12.05,28.44),('DUVERNAY & SONS',12.05,36.2),('MIRABEL ROWE',12.05,43.9),('Castelune',12.05,51.6),('TOVEY',12.05,13.0),('Aldermoor',-12.05,29.3),('VERLAINE COTT',-12.05,42.6),('Pellegrane',-12.05,17.6),('OSTERBY',-12.05,56.1),('Quillon',12.05,-14),('HARTSOE',-12.05,-14),('LINDQUIST ROY',-12.05,-28)):
    c=bpy.data.curves.new('店名','FONT');c.body=tx;c.font=K.T.font('NotoSerifSC-Regular.otf');c.size=.42;c.extrude=.015;c.align_x='CENTER';c.space_character=1.15;c.materials.append(sg);o=O.new('店名_'+tx,c);S.collection.objects.link(o);o.location=(x,y,3.86);o.rotation_euler=(math.pi/2,0,-math.pi/2 if x>0 else math.pi/2)
for o in list(O):
    if o.name.startswith('停车_') and '原件' not in o.name and o.users_collection and o.users_collection[0].name=='停着的车':
        c=o.matrix_world@(sum((Vector(q) for q in o.bound_box),Vector())/8)
        if abs(c.x)>70 or c.y<-120 or (c.x>5 and YS-34<c.y<YS+14 and c.x<9):K.vis(o,False)

def W(l,t):x,y,_=pose(t);return Vector((x-l.x,y-l.y,GZ+l.z))
sp_=K.spline;V_=Vector;scrn=SC.copy()
def seg(t):
    """render script"""
    if t<CUT[0]:
        p=sp_([(0,(-1.7,-88,36)),(1.6,(-1.6,-73,29)),(3.6,(-1.3,-43,14.5))],t);x,y,_=pose(t);l=V_((x*.3,y+sp_([(0,20),(3.6,3)],t),1));return p,l,sp_([(0,30),(3.6,40)],t),(l-p).length,1
    if t<CUT[1]:
        u=t-CUT[0];p=V_((-1.15+.16*u,-31+4.3*u-.12*u*u,.80+.02*u));x,y,_=pose(t);l=V_((x*.86+.12,y+3.84,1.25+.012*max(0,y-p.y)));q=V_((x,y-3.8,1.2));return p,l,sp_([(CUT[0],72),(6.5,88),(CUT[1],100)],t),(q-p).length,.30
    if t<CUT[2]:
        x,y,_=pose(t);u=t-CUT[1];p=V_((9.15-.16*u,40.1-.50*u,.98-.06*u));wh=V_((x+.86,y+1.36,.60));l=wh.lerp(V_((7.19,YS+1.36,.62)),.30)+V_((0,.10,.07));return p,l,sp_([(CUT[1],70),(CUT[2],80)],t),(wh-p).length*.985,.16
    p=W(sp_(P,t),t);l=W(sp_(Q,t),t);d=sp_(FO,t) if t<13.6 else (p-W(scrn,t)).length;return p,l,sp_(LN,t),max(.12,d),sp_([(10.7,.3),(12.2,.45),(13.2,.4),(13.9,.22),(16,.2)],t)
CUT=(3.6,9.2,10.7)
P=[(10.7,(-1.95,-.55,1.30)),(11.1,(-1.38,-.32,1.38)),(11.5,(-.80,-.14,1.41)),(11.9,(-.36,.00,1.46)),(12.35,(-.06,.14,1.485)),(13.15,(.00,.335,1.475)),(13.6,SC+V_((.02,.340,.600))),(13.95,SC+V_((-.005,.365,.410))),(14.6,SC+V_((-.012,.345,.362))),(16,SC+V_((-.002,.285,.292)))]
Q=[(10.7,(-.2,-.25,1.28)),(11.1,(.2,.0,1.32)),(11.5,(.6,.15,1.36)),(11.8,(.55,1.0,1.42)),(12.15,(.02,1.7,1.43)),(13.12,(.0,1.6,1.42)),(13.36,(-1.2,.7,1.33)),(13.58,(-.9,-.6,.95)),(13.80,SC+V_((-.03,-.02,-.01))),(14.0,SC+V_((-.012,.0,-.020))),(16,SC+V_((-.006,.0,-.014)))]
LN=[(10.7,40),(11.5,35),(12.3,40),(13.15,50),(13.6,50),(14.0,64),(16,74)]
FO=[(10.7,1.3),(11.1,.95),(11.5,1.2),(12.2,1.72),(13.15,1.50),(13.6,.75)]
T=[i/30 for i in range(F)];SG=[seg(t) for t in T]
CAM=K.camera(F,[(t,q[0]) for t,q in zip(T,SG)],[(t,q[1]) for t,q in zip(T,SG)],[(t,q[2]) for t,q in zip(T,SG)],[(t,q[3]) for t,q in zip(T,SG)],
    fstop=[(t,max(1.4,min(16,q[4]*q[2]**2/(.05*q[3]*1000)))) for t,q in zip(T,SG)],shake=.0032,rot=.10,near=.015)
CAM.data.dof.aperture_ratio=1.33
for idb in(CAM,CAM.data):
    for c in K.curves(idb):
        for k in c.keyframe_points:
            if any(round(k.co.x)==round(q*30) for q in CUT):k.interpolation='CONSTANT'

for f,v in((1,.75),(108,.75),(109,1.0),(276,1.0),(277,1.0),(330,1.0),(364,1.25),(F,1.25)):S.view_settings.exposure=v;S.view_settings.keyframe_insert('exposure',frame=f)

g=O['前门玻璃_右'];gm=g.matrix_world.copy();H0=O['HEARSE'].matrix_world.inverted()
bpy.context.view_layer.update();tris=[(g.data.vertices,q) for q in g.data.polygons];V3=[];FC=[]
ar=[q.area for q in g.data.polygons]
def ball(c,n,r):
    u=n.orthogonal().normalized();w=n.cross(u);b0=len(V3);V3.append(c+n*r*.75)
    for k in range(2):
        for i in range(7):
            a=i*math.tau/7+k*.4;e=[.68,1.0][k];V3.append(c+(u*math.cos(a)+w*math.sin(a))*r*e*R0.uniform(.9,1.1)+n*r*[.5,-.05][k])
    for i in range(7):FC.append((b0,b0+1+i,b0+1+(i+1)%7));FC.append((b0+1+i,b0+8+i,b0+8+(i+1)%7,b0+1+(i+1)%7))
for q in R0.choices(list(g.data.polygons),ar,k=1100):
    vs=[g.data.vertices[i].co for i in q.vertices];w=[R0.random() for _ in vs];s=sum(w);c=sum((v*k/s for v,k in zip(vs,w)),Vector());n=q.normal.normalized();n=n if n.x<0 else -n
    ball(c+n*.0025,n,R0.uniform(.0005,.0022)*(1.5 if R0.random()<.12 else 1))
me=bpy.data.meshes.new('窗上雪珠');me.from_pydata(V3,[],FC);me.shade_smooth();dr=O.new('窗上雪珠',me);S.collection.objects.link(dr);dr.parent=g;m=MAT.new('雪珠');m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'].inputs;b['Base Color'].default_value=(.86,.90,.95,1);b['Roughness'].default_value=.22;b['Transmission Weight'].default_value=.55;b['IOR'].default_value=1.31;me.materials.append(m)
bpy.context.view_layer.update()
hit=None
for f in range(325,372):
    S.frame_set(f);c=CAM.matrix_world.translation;i=g.matrix_world.inverted()@c;ok,pt,no,_=g.closest_point_on_mesh(i);d=(pt-i).length
    if hit is None or d<hit[1]:hit=(f,d)
fh=hit[0];print('NOTE 穿窗帧',hit)
for o in[q for q in(g,dr,O['前门玻璃上沿_右'],O.get('DOOR_GLASS_R')) if q]:
    for f,v in((1,False),(fh-3,True),(fh+9,False)):o.hide_render=v;o.keyframe_insert('hide_render',frame=f)
    K.fix(o,'CONSTANT')

RD.snow(CAM,(1,F),density=1.25,wind=(.5,-.3),seed=805,avoid=[(H,(-1.0,-2.6,.2),(1.0,3.8,1.95))])

for nm,a,b,e,col,sz in(('橱窗进来','A' and (-.70,-.10,1.42),(.3,.25,.9),.5,(1,.80,.58),.5),('后厢底光',(.30,2.3,1.74),(-.1,1.3,1.4),.6,(1,.62,.34),.5)):
    l=K.light(nm,'AREA',a,0,col,sz,look=b,parent=H);l.visible_camera=False;l.visible_glossy=False;K.kf(l.data,'energy',[(1,0),(fh-14,0),(fh,e),(F,e)])

for nm,t0,t1,e,col in(('扫过_1',11.7,13.1,30,(1,.86,.66)),('扫过_2',14.7,15.9,16,(1,.80,.56))):
    l=K.light(nm,'SPOT',(2.6,2.2,1.75),0,col,.05,look=(-.1,.2,.8),parent=H);l.data.spot_size=.9;l.data.spot_blend=.35;l.visible_camera=False;l.visible_glossy=True
    for f in range(round(t0*30),round(t1*30)+1,2):
        u=(f/30-t0)/(t1-t0);l.location=(2.6,2.4-4.2*u,1.75);l.keyframe_insert('location',frame=f)
        l.data.energy=e*math.sin(math.pi*u)**.7*(.35+.65*(math.sin(u*17)>-.2)) if 0<u<1 else 0;l.data.keyframe_insert('energy',frame=f)
    l.data.energy=0;l.data.keyframe_insert('energy',frame=1)
    K.fix(l);K.fix(l.data)

rim=K.light('路边冷光','AREA',(10.4,41.2,3.4),0,(.62,.78,1),.7,look=(7.1,36.3,.5));rim.visible_camera=False;K.kf(rim.data,'energy',[(1,0),(276,0),(277,70),(321,70),(322,0),(F,0)]);K.fix(rim.data,'CONSTANT')
if 'ice_chunks_ROAD' in O:
    o=O['ice_chunks_ROAD']
    for f,v in((1,False),(277,True),(322,False)):o.hide_render=v;o.keyframe_insert('hide_render',frame=f)
    K.fix(o,'CONSTANT')

fr_=O['前门玻璃_右'].copy();fr_.data=fr_.data.copy();fr_.name='窗上冰花';S.collection.objects.link(fr_)
for v in fr_.data.vertices:v.co+=v.normal*(.0015 if v.normal.x<0 else -.0015)
m=MAT.new('冰花');m.use_nodes=True;n=m.node_tree.nodes;L=m.node_tree.links;n.clear();o=n.new('ShaderNodeOutputMaterial');x=n.new('ShaderNodeMixShader');t=n.new('ShaderNodeBsdfTransparent');d=n.new('ShaderNodeBsdfDiffuse');d.inputs[0].default_value=(.62,.68,.75,1);tl2=n.new('ShaderNodeBsdfTranslucent');tl2.inputs[0].default_value=(.62,.68,.75,1);dm=n.new('ShaderNodeMixShader');tc=n.new('ShaderNodeTexCoord');sp=n.new('ShaderNodeSeparateXYZ');L.new(tc.outputs['Generated'],sp.inputs[0])
def q_(op,a,b=None):
    k=n.new('ShaderNodeMath');k.operation=op
    for i,v in enumerate((a,b)):
        if v is None:continue
        if hasattr(v,'node'):L.new(v,k.inputs[i])
        else:k.inputs[i].default_value=v
    return k.outputs[0]
ez=q_('ABSOLUTE',q_('SUBTRACT',sp.outputs[2],.55));ey=q_('ABSOLUTE',q_('SUBTRACT',sp.outputs[1],.5));e=q_('MAXIMUM',q_('MULTIPLY',ez,1.9),q_('MULTIPLY',ey,1.9))
nz=n.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=11;nz.inputs['Detail'].default_value=10;nz.inputs['Roughness'].default_value=.74;nz.inputs['Distortion'].default_value=1.6;L.new(tc.outputs['Object'],nz.inputs['Vector']);k=n.new('ShaderNodeMapRange');L.new(q_('ADD',e,q_('MULTIPLY',q_('SUBTRACT',nz.outputs[0],.5),1.5)),k.inputs[0]);k.inputs[1].default_value=.66;k.inputs[2].default_value=1.15;k.inputs[4].default_value=.8
L.new(d.outputs[0],dm.inputs[1]);L.new(tl2.outputs[0],dm.inputs[2]);L.new(k.outputs[0],x.inputs[0]);L.new(t.outputs[0],x.inputs[1]);L.new(dm.outputs[0],x.inputs[2]);L.new(x.outputs[0],o.inputs[0]);fr_.data.materials.clear();fr_.data.materials.append(m)
for q in fr_.data.polygons:q.material_index=0
if fr_.animation_data:fr_.animation_data_clear()
for f,v in((1,False),(fh-3,True)):fr_.hide_render=v;fr_.keyframe_insert('hide_render',frame=f)
K.fix(fr_,'CONSTANT')

def put(src,at,rz,sc=1,rx=0):
    for q in [q for q in list(O) if q.name.startswith('扫描_'+src)]:
        o=O.new('摆_'+q.name,q.data);S.collection.objects.link(o);o.location=at;o.rotation_euler=(rx,0,rz);o.scale=(sc,)*3
for x_,y_,a_,c_ in((9.5,33.2,.3,1.1),(9.95,33.6,2.1,1.25),(9.3,34.1,4,.9),(-7.2,-15,1,1.1)):put('trashbag',(x_,y_,.36),a_,c_)
put('covered_car',(-7.0,-10.5,.2),.03);put('covered_car',(7.05,12,.2),3.1)
put('water_manhole',(-2.55,12.0,.27),.4,1.15)

bm_=bpy.data.meshes.new('井汽');a,b=(-4.4,9.5,.25),(.6,16,7);VB=[(x,y,z) for x in(a[0],b[0]) for y in(a[1],b[1]) for z in(a[2],b[2])];bm_.from_pydata(VB,[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]);so=O.new('井汽',bm_);S.collection.objects.link(so)
m=MAT.new('井汽_雪');m.use_nodes=True;n=m.node_tree.nodes;L=m.node_tree.links;n.clear();o=n.new('ShaderNodeOutputMaterial');v=n.new('ShaderNodeVolumePrincipled');v.inputs['Anisotropy'].default_value=.5;v.inputs['Color'].default_value=(.95,.95,.97,1);g=n.new('ShaderNodeNewGeometry');sp=n.new('ShaderNodeSeparateXYZ');L.new(g.outputs['Position'],sp.inputs[0])
h=q_('SUBTRACT',sp.outputs[2],.25);cx=q_('SUBTRACT',sp.outputs[0],q_('ADD',-2.55,q_('MULTIPLY',h,.20)));cy=q_('SUBTRACT',sp.outputs[1],q_('ADD',12,q_('MULTIPLY',h,.12)));rr=q_('SQRT',q_('ADD',q_('MULTIPLY',cx,cx),q_('MULTIPLY',cy,cy)));rn=q_('DIVIDE',rr,q_('ADD',.28,q_('MULTIPLY',h,.24)))
mp=n.new('ShaderNodeMapping');L.new(g.outputs['Position'],mp.inputs[0]);nz=n.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=1.1;nz.inputs['Detail'].default_value=5;nz.inputs['Distortion'].default_value=.8;L.new(mp.outputs[0],nz.inputs['Vector'])
for f in(1,F):mp.inputs['Location'].default_value=(-.25*f/30,-.15*f/30,-1.25*f/30);mp.inputs['Location'].keyframe_insert('default_value',frame=f)
K.fix(m.node_tree);k=n.new('ShaderNodeMapRange');L.new(q_('SUBTRACT',nz.outputs[0],q_('MULTIPLY',rn,.30)),k.inputs[0]);k.inputs[1].default_value=.22;k.inputs[2].default_value=.5;k.inputs[4].default_value=1
k2=n.new('ShaderNodeMapRange');L.new(h,k2.inputs[0]);k2.inputs[1].default_value=6.5;k2.inputs[2].default_value=.5;k2.inputs[3].default_value=0;k2.inputs[4].default_value=.55;L.new(q_('MULTIPLY',k.outputs[0],k2.outputs[0]),v.inputs['Density']);L.new(v.outputs[0],o.inputs['Volume']);bm_.materials.append(m)

def bulbs(nm,pts,col,e,r_=.011):
    v=[];f=[]
    for q in pts:
        b=len(v);v+=[q+Vector(d)*r_ for d in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))];f+=[(b+a,b+c,b+d) for a,c,d in((0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5))]
    me=bpy.data.meshes.new(nm);me.from_pydata(v,[],f);m=MAT.new(nm+'_雪');m.use_nodes=True;n=m.node_tree.nodes;k=n.new('ShaderNodeEmission');k.inputs[0].default_value=(*col,1);k.inputs[1].default_value=e;m.node_tree.links.new(k.outputs[0],next(o for o in n if o.type=='OUTPUT_MATERIAL').inputs[0]);m.cycles.emission_sampling='NONE';me.materials.append(m);S.collection.objects.link(O.new(nm,me))
tw=[]
for i,(tx,ty) in enumerate(((9.1,-19.5),(-9.1,-20.2),(-9.1,-33.7),(-9.1,18.2),(-9.1,34.2),(-9.1,49.8),(-9.1,60.6),(9.1,52.),(9.1,66.),(9.1,97.),(-9.1,98.),(9.1,118.),(-9.1,122.))):
    if i%4==2:continue
    n_=150
    for k in range(n_):
        z=.45+2.9*k/n_;a=k*.62+i;q=.115-.012*z+R0.uniform(-.004,.006);tw.append(Vector((tx+q*math.cos(a)+.03*z*math.sin(i),ty+q*math.sin(a),z)))
bulbs('树灯串',tw,(1,.62,.25),26)
tw=[]
for i,(wx,wy) in enumerate(((12.05,20.7),(12.05,36.2),(12.05,-26.7),(12.05,59.4),(-12.05,29.3),(-12.05,-28.2),(-12.05,56.1),(12.05,92))):
    for j in range(5):
        for k in range(26):u=k/25;tw.append(Vector((wx,wy-2.4+4.8*u,3.15-.09*j-(.35+.12*j)*4*u*(1-u)+R0.uniform(-.02,.02))))
bulbs('橱窗灯串',tw,(1,.70,.36),20,.008)

CV.clear();CFc.clear()
lump(Vector(),1,.8);sm0=bpy.data.meshes.new('崩雪');sm0.from_pydata(CV,[],CFc);sm0.shade_smooth();sm0.materials.append(MAT['雪'])
for i in range(110):
    rear=i>=70;t0=R0.uniform(9.75,10.45) if not rear else R0.uniform(10.2,10.75);x,y,_=pose(t0);y+=-2.84 if rear else 1.36+.25;p0=Vector((x+.83+R0.uniform(-.12,.22),y+R0.uniform(-.1,.15),.28));v0=Vector((R0.uniform(-.3,1.3),R0.uniform(-.2,1.5),R0.uniform(.7,2.1)));o=O.new('崩雪',sm0);S.collection.objects.link(o);r_=abs(R0.gauss(0,.014))+.005;o.scale=(r_,)*3
    f0=round(t0*30)+1;o.hide_render=True;o.keyframe_insert('hide_render',frame=1);o.hide_render=False;o.keyframe_insert('hide_render',frame=f0);K.fix(o,'CONSTANT')
    for k in range(0,22,1):
        t=k/30;q=p0+v0*t+Vector((0,0,-4.9*t*t));gz=GR.z(q.x,q.y)+.01
        if q.z<gz:q.z=gz
        o.location=q;o.keyframe_insert('location',frame=f0+k)
        if q.z<=gz:break
    K.fix(o,'LINEAR','location')

for o in O:
    if (o.name.startswith('扶手') or o.name=='车钥匙') and o.parent and o.name.split('.')[0] in('扶手箱_软包','扶手缝线','车钥匙'):o.location=o.matrix_basis.translation+Vector((0,.075,0))
bpy.context.view_layer.update();HI=H.matrix_world.inverted()
for i,(src,x,y,a) in enumerate((('硬币25分',.012,.022,.3),('硬币1分',.032,.044,1.9),('硬币10分',.006,.055,2.7),('硬币25分b',-.093,.012,.8),('硬币1分',-.091,.045,.2))):
    o=O[src].copy();o.data=O[src].data.copy();S.collection.objects.link(o);M=O[src].matrix_world;c=sum((Vector(q) for q in o.bound_box),Vector())/8
    d=sorted(range(3),key=lambda k:o.dimensions[k])[0];R=Matrix.Identity(4)
    if d==0:R=Matrix.Rotation(math.pi/2,4,'Y')
    if d==1:R=Matrix.Rotation(math.pi/2,4,'X')
    sc_=M.to_scale().x;o.data.transform(R@Matrix.Translation(-c));o.parent=H;o.matrix_parent_inverse=Matrix();o.rotation_mode='XYZ';o.scale=(sc_,)*3;th=min(o.dimensions);px,py,pa=x,y,a
    for f in range(1,F+1):
        t=(f-1)/30;on=any(q<=t<w_ for q,w_ in BL);jx,jy,jz=[R0.uniform(-1,1) if on else 0 for _ in range(3)]
        if on:pa+=.022*(1 if i%2 else -1);px+=.00004*math.sin(i*2.1);py+=.00005*math.cos(i*1.7)
        o.location=(px+jx*.0004,py+jy*.0004,.6625+abs(jz)*.0007);o.rotation_euler=(jx*.03,jy*.03,pa+jz*.02);o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
    K.fix(o)
pm=MAT.new('落花瓣');pm.use_nodes=True;b=pm.node_tree.nodes['Principled BSDF'].inputs;b['Base Color'].default_value=(.86,.82,.72,1);b['Roughness'].default_value=.55;b['Subsurface Weight'].default_value=.25;b['Subsurface Scale'].default_value=.004
def petal(at,rz,s_,tilt):
    vs=[];fs=[];n=13
    for a in range(n):
        for c in range(n):
            u,v=a/(n-1)*2-1,c/(n-1);w=math.sqrt(max(0,1-abs(2*v-1.05)**2.4))*(.55+.45*v);x=u*w*.5;vs.append((x*s_,(v-.5)*s_,s_*(.42*x*x+.22*(v-.5)**2+.03*math.sin(9*v+4*u))))
            if a and c:i=a*n+c;fs.append((i-n-1,i-1,i,i-n))
    me=bpy.data.meshes.new('落花瓣');me.from_pydata(vs,[],fs);me.shade_smooth();me.materials.append(pm);o=O.new('落花瓣',me);S.collection.objects.link(o);o.parent=H;o.rotation_euler=(tilt,.1,rz);o.modifiers.new('厚','SOLIDIFY').thickness=.0006;o.location=at;return o
dg=bpy.context.evaluated_depsgraph_get()
def top(x,y,z):
    a=H.matrix_world@Vector((x,y,z));ok,h,*_=S.ray_cast(dg,a,Vector((0,0,-1)));return (HI@h).z if ok else z-.1
for x,y,z,rz,s_,tl_ in((-.028,.165,.80,.6,.040,.12),(.062,.215,.80,2.3,.036,-.1),(-.40,-.10,.85,1.1,.045,.1),(-.33,-.22,.85,3.6,.040,-.15),(.055,.055,.72,4.4,.030,.2)):petal((x,y,top(x,y,z)+.004),rz,s_,tl_)
for ob in O:
    if ob.name.startswith('扫描_'):ob.hide_render=ob.hide_viewport=True
hz=look.haze(.0032,box=((-13.5,-95,.2),(13.5,330,60)),color=(.95,.95,1),aniso=.62)
look.wear(1.0,skip=('墙','线脚','窗框','窗户','镀锌','黑铁','橱窗','衣_','脏雪','冰','LOOK'))
S.frame_set(1)
K.T.finish(K.S.camera)
