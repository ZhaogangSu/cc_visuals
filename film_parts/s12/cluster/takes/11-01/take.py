

import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[os.path.join(H,'..','..','lib'),H];sys.dont_write_bytecode=True; import st139 as S, text3d as T, look, props139 as P
import bpy,math,random,bmesh
from mathutils import Vector,Matrix,Euler,noise
O=bpy.data.objects;C=bpy.data.collections;D=bpy.data;N=360
EV=1.3;cam=S.begin(N,exposure=EV,lens=50);bpy.context.scene.view_settings.look='AgX - Medium High Contrast'
S.state(place=11,hearse=True,toyota='整',foil='whole')
SC=bpy.context.scene
for k in('快餐店','灯_快餐店','外婆家','灯_外婆家','楼道','灯_楼道','2C_撕开','弹壳_14','灯_育空','灯_2C'):S.hide(k)
if '2C室' in C:
    for o in C['2C室'].objects:
        if '铝箔' not in o.name:o.hide_render=True

TOYOTA_BACK=3.4;O['丰田_根'].location.y+=TOYOTA_BACK
for n in('车_轿车A_16','车_轿车A_16_雪'):
    if n in O:O[n].location.y+=1.1
smooth=lambda a,b,x:(lambda t:t*t*(3-2*t))(min(1,max(0,(x-a)/(b-a))))

import hearse01 as HE
HERO,HR=HE.setup(N);AF,AR,WB=HE.AX_F,HE.AX_R,HE.AX_F+HE.AX_R;STOP=178;Y1=.6;V0=5.6/30
def yroot(f):
    """render script"""
    fb=62.;T_=STOP-fb
    if f>=STOP:return Y1
    if f>=fb:
        t=(f-fb)/T_;return Y1+V0*T_*(.5-t+t*t*t-t**4/2) if t<1 else Y1
    return Y1+V0*T_*.5+V0*(fb-f)
LANE=-.95
def xf(y):return LANE+(-3.35-LANE)*smooth(9.6,-.9,y)
def xr(y):return LANE+(-3.35-LANE)*smooth(10.1,2.95,y)
def pose(f):
    y=yroot(f);yf,yr=y-AF,y+AR;a,b=xf(yf),xr(yr);yaw=math.atan2(b-a,-(yr-yf))
    h=math.atan2(-(b-a),WB)
    c=Vector((a+(b-a)*(AF/WB),y));return c,h
gob=O['街面_近'];gi=gob.matrix_world.inverted()
def gz(x,y):
    r=gob.ray_cast(gi@Vector((x,y,3)),Vector((0,0,-1)));return (gob.matrix_world@r[1]).z if r[0] else 0.
HR.rotation_mode='XYZ';W={k:O['WHEEL_'+k] for k in('FL','FR','RL','RR')};WL=HE.WL
trail={k:[] for k in W};roll=0.;sus=[0,0,0];sv=[0,0,0];pv=None
for f in range(-1,N+2):
    c,h=pose(f);y=yroot(f);v=yroot(f-1)-y;a=(yroot(f-1)-y)-(y-yroot(f+1))
    hs={}
    for k,(lx,ly) in WL.items():
        p=Vector((c.x+lx*math.cos(h)-ly*math.sin(h),c.y+lx*math.sin(h)+ly*math.cos(h)));hs[k]=gz(p.x,p.y)
        if f<=STOP+1:trail[k].append((f,p.x,p.y,h))
    m=sum(hs.values())/4;tgt=((m-.08)*.45,((hs['FL']+hs['FR'])-(hs['RL']+hs['RR']))/2/WB*.5+a*1.9,((hs['FL']+hs['RL'])-(hs['FR']+hs['RR']))/2/1.67*.45)
    if pv is None:sus=list(tgt)
    for i in range(3):sv[i]=(sv[i]+(tgt[i]-sus[i])*.11)*.80;sus[i]+=sv[i]
    pv=1
    e=(.0021*math.sin(f*2.17)+.0012*math.sin(f*2.83+1))*(1 if f>STOP else .4)*(1+.35*math.sin(f*.23))
    HR.location=(c.x,c.y,.035+sus[0]+e*.45);HR.rotation_euler=(sus[1]+e*.12,-sus[2]+e*.8,h)
    HR.keyframe_insert('location',frame=f);HR.keyframe_insert('rotation_euler',frame=f)
    roll-=v/HE.RW;fs=math.atan((xf(y-AF+.05)-xf(y-AF-.05))/.1)
    for k,o in W.items():o.rotation_euler.x=roll;o.keyframe_insert('rotation_euler',index=0,frame=f)
    for k in('FL','FR'):q=O['STEER_'+k];q.rotation_euler.z=max(-.55,min(.55,-fs-h));q.keyframe_insert('rotation_euler',index=2,frame=f)
S.linear(HR)
for o in [*W.values(),O['STEER_FL'],O['STEER_FR']]:S.linear(o)

HE.lamps(HERO,HEAD=[(1,1),(203,1),(207,.1),(212,0)],BRAKE=[(1,0),(58,0),(61,1),(186,1),(190,0)])
for sx in(-1,1):
    l=S.light(f'head{sx}','SPOT',(0,0,0),420,(1,.93,.80),.05,angle=60,blend=.75);l.parent=HR;l.location=(sx*.66,-2.50,.78);l.rotation_euler=(math.radians(90-5.5),0,math.radians(180+sx*-3))
    S.key(l.data,'energy',[(1,420),(203,420),(207,40),(212,0)],'LINEAR')

def volume():
    m=D.materials.new('exhaust');m.use_nodes=True;nt=m.node_tree;n=nt.nodes;L=nt.links;n.clear()
    def nd(t,**k):
        x=n.new('ShaderNode'+t)
        for a,b in k.items():setattr(x,a,b)
        return x
    def ma(op,*a):
        x=nd('Math',operation=op)
        for i,v in enumerate(a):
            if isinstance(v,(int,float)):x.inputs[i].default_value=v
            else:L.new(v,x.inputs[i])
        return x.outputs[0]
    tc=nd('TexCoord');sp=nd('SeparateXYZ');L.new(tc.outputs['Object'],sp.inputs[0]);x,y,z=sp.outputs
    clk=nd('Value');lift=nd('Value');clk.outputs[0].default_value=0
    clk.outputs[0].default_value=0;clk.outputs[0].keyframe_insert('default_value',frame=1);clk.outputs[0].default_value=(N-1)/30;clk.outputs[0].keyframe_insert('default_value',frame=N)
    for f,v in((1,.16),(110,.2),(185,.80),(N,.80)):lift.outputs[0].default_value=v;lift.outputs[0].keyframe_insert('default_value',frame=f)
    S.linear(nt);t=clk.outputs[0]
    yy=ma('MAXIMUM',y,0.001);s=ma('ADD',yy,ma('MULTIPLY',ma('MAXIMUM',z,0),.8))
    wob=ma('MULTIPLY',ma('SINE',ma('ADD',ma('MULTIPLY',s,3.1),ma('MULTIPLY',t,-2.6))),ma('MULTIPLY',s,.07))
    cz=ma('MULTIPLY',ma('POWER',yy,1.35),lift.outputs[0]);R=ma('ADD',ma('MULTIPLY',yy,.30),.055)
    dx=ma('SUBTRACT',ma('ADD',x,wob),ma('MULTIPLY',yy,.12));dz=ma('SUBTRACT',z,cz)
    r=ma('DIVIDE',ma('SQRT',ma('ADD',ma('MULTIPLY',dx,dx),ma('MULTIPLY',dz,dz))),R)
    body=ma('MAXIMUM',ma('SUBTRACT',1,ma('MULTIPLY',r,r)),0)
    cb=nd('CombineXYZ');L.new(x,cb.inputs[0]);L.new(ma('SUBTRACT',y,ma('MULTIPLY',t,.95)),cb.inputs[1]);L.new(ma('SUBTRACT',z,ma('MULTIPLY',t,.42)),cb.inputs[2])
    nz=nd('TexNoise',noise_dimensions='4D');L.new(cb.outputs[0],nz.inputs['Vector']);L.new(ma('MULTIPLY',t,.5),nz.inputs['W']);nz.inputs['Scale'].default_value=4.2;nz.inputs['Detail'].default_value=5;nz.inputs['Roughness'].default_value=.62;nz.inputs['Distortion'].default_value=.6
    q=ma('MAXIMUM',ma('SUBTRACT',nz.outputs[0],ma('SUBTRACT',.60,ma('MULTIPLY',body,.30))),0)
    puff=ma('ADD',.75,ma('MULTIPLY',.25,ma('SINE',ma('SUBTRACT',ma('MULTIPLY',yy,9),ma('MULTIPLY',t,11)))))
    fade=ma('DIVIDE',ma('MAXIMUM',ma('SUBTRACT',1,ma('DIVIDE',yy,2.5)),0),ma('ADD',.35,yy))
    d=ma('MULTIPLY',ma('MULTIPLY',ma('MULTIPLY',ma('MULTIPLY',q,body),puff),fade),34)
    v=nd('VolumePrincipled');L.new(d,v.inputs['Density']);v.inputs['Color'].default_value=(.93,.93,.95,1);v.inputs['Anisotropy'].default_value=.35;o=nd('OutputMaterial');L.new(v.outputs[0],o.inputs['Volume']);return m
vm=volume()
def box(name,lo,hi,mat,parent=None,loc=(0,0,0)):
    v=[(x,y,z) for x in(lo[0],hi[0]) for y in(lo[1],hi[1]) for z in(lo[2],hi[2])];o=S.mesh(name,v,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],mat,parent=parent);o.location=loc;return o
for sx in(-1,1):box(f'exhaust{sx}',(-1.0,0,-.28),(1.25,2.5,2.45),vm,HR,(sx*.58,3.61,.33))

def trackmat():
    m=D.materials.new('snow_track');m.use_nodes=True;nt=m.node_tree;n=nt.nodes;L=nt.links;b=n['Principled BSDF']
    at=n.new('ShaderNodeAttribute');at.attribute_name='trk';sp=n.new('ShaderNodeSeparateXYZ');L.new(at.outputs['Vector'],sp.inputs[0]);fr,u,s=sp.outputs
    clk=n.new('ShaderNodeValue')
    for f in(1,N):clk.outputs[0].default_value=f;clk.outputs[0].keyframe_insert('default_value',frame=f)
    S.linear(nt)
    def ma(op,*a):
        x=n.new('ShaderNodeMath');x.operation=op
        for i,v in enumerate(a):
            if isinstance(v,(int,float)):x.inputs[i].default_value=v
            else:L.new(v,x.inputs[i])
        return x.outputs[0]
    geo=n.new('ShaderNodeNewGeometry');nz=n.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=34;nz.inputs['Detail'].default_value=7;L.new(geo.outputs['Position'],nz.inputs['Vector'])
    au=ma('ABSOLUTE',u)
    tread=ma('MULTIPLY',ma('GREATER_THAN',ma('SINE',ma('ADD',ma('MULTIPLY',s,150),ma('MULTIPLY',au,9))),-.1),ma('LESS_THAN',au,.95))
    groove=ma('GREATER_THAN',ma('ABSOLUTE',ma('SINE',ma('MULTIPLY',u,7.5))),.22);tread=ma('MULTIPLY',tread,groove)
    inn=ma('SUBTRACT',1,ma('SMOOTH_MIN',1,ma('MAXIMUM',ma('MULTIPLY',ma('SUBTRACT',au,.86),6),0),.05))
    mx=n.new('ShaderNodeMix');mx.data_type='RGBA';L.new(ma('MULTIPLY',inn,ma('ADD',.55,ma('MULTIPLY',nz.outputs[0],.6))),mx.inputs[0]);mx.inputs[6].default_value=(.60,.62,.66,1);mx.inputs[7].default_value=(.13,.125,.12,1);L.new(mx.outputs[2],b.inputs['Base Color'])
    L.new(ma('SUBTRACT',.8,ma('MULTIPLY',inn,.42)),b.inputs['Roughness'])
    bp=n.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.9;bp.inputs['Distance'].default_value=.012;L.new(ma('ADD',ma('MULTIPLY',tread,.6),nz.outputs[0]),bp.inputs['Height']);L.new(bp.outputs[0],b.inputs['Normal'])
    edge=ma('GREATER_THAN',ma('SUBTRACT',ma('MULTIPLY',nz.outputs[0],1.),ma('MULTIPLY',ma('SUBTRACT',au,1.05),1.1)),.28)
    L.new(ma('MULTIPLY',ma('LESS_THAN',fr,clk.outputs[0]),edge),b.inputs['Alpha']);return m
tm=trackmat();U=[-1.6,-1.32,-1.12,-.96,-.6,-.2,.2,.6,.96,1.12,1.32,1.6];ZL=[.002,.018,.030,.006,.005,.006,.006,.005,.006,.030,.018,.002]
for q,(k,P) in enumerate(trail.items()):
    vs=[];at=[];s=0;pp=None;pts=[]
    for f,x,y,h in P:
        if pp is None or math.hypot(x-pp[1],y-pp[2])>.05:
            if pp:s+=math.hypot(x-pp[1],y-pp[2])
            pp=(f,x,y,h);pts.append((f,x,y,h,s))
    pts=[p for p in pts if p[2]<16]

    E=[]
    for a,b in zip(pts,pts[1:]):
        m=max(1,int((b[4]-a[4])/.05))
        for i in range(m):E.append(tuple(a[j]+(b[j]-a[j])*i/m for j in range(5)))
    for i,(f,x,y,h,s) in enumerate(E):
        a=E[max(0,i-2)];b=E[min(len(E)-1,i+2)];d=Vector((b[1]-a[1],b[2]-a[2])).normalized();r=Vector((-d.y,d.x))
        for u,zl in zip(U,ZL):
            px,py=x+r.x*u*.125,y+r.y*u*.125;j=1+.8*noise.noise((px*9,py*9,q));z=max(gz(px,py),gz(px+.03,py),gz(px-.03,py)) if abs(u)<1 else gz(px,py)
            vs.append((px,py,z+zl*j+(.0015 if k[0]=='R' else 0)));at+=[f+1.5,u,s]
    w=len(U);fc=[(i*w+j,i*w+j+1,(i+1)*w+j+1,(i+1)*w+j) for i in range(len(E)-1) for j in range(w-1)]
    o=S.mesh('track_'+k,vs,fc,tm,True);A=o.data.attributes.new('trk','FLOAT_VECTOR','POINT');A.data.foreach_set('vector',at)

w=O['窗.074'];w.data=w.data.copy();lm=D.materials['窗里亮1'].copy();es=lm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'];on=es.default_value*5
for i,mm in enumerate(w.data.materials):
    if mm.name.startswith('窗里'):w.data.materials[i]=lm
S.key(es,'default_value',[(1,on),(207,on),(209,on*.12),(213,0)],'LINEAR')
sp=S.light('win_spill','AREA',(-8.35,10.2,5.2),40,(1,.72,.38),.9,look=(-6.5,10.2,4.2));sp.visible_camera=False;S.key(sp.data,'energy',[(1,40),(207,40),(209,5),(213,0)],'LINEAR')

pot,br=O.get('planter_pot_clay_梯上'),O.get('dead_quiver_branch_01_梯上')
if pot and br:
    for x,y,r,s in((-7.72,3.02,1.,1.),(-7.78,2.62,2.4,.8),(-7.70,4.72,4.,.9)):
        for o,dz in((pot,0),(br,.15*s)):
            q=o.copy();SC.collection.objects.link(q);q.location=(x,y,4.22+dz);q.rotation_euler=(0,0,r*(1+dz*3));q.scale=(s*.86,)*3
        vs=[(0,0,.045)]+[(R*math.cos(a*math.pi/8),R*math.sin(a*math.pi/8),.045*(1-(R/.11)**2)+.004*math.sin(a*3+R*90)) for R in(.03,.06,.09,.11) for a in range(16)]
        fc=[(0,1+a,1+(a+1)%16) for a in range(16)]+[(1+i*16+a,1+(i+1)*16+a,1+(i+1)*16+(a+1)%16,1+i*16+(a+1)%16) for i in range(3) for a in range(16)]
        w=S.mesh('pot_snow',vs,fc,D.materials['雪'],True);w.location=(x,y,4.22+.19*s);w.scale=(s,)*3

ice=S.mat('ice',(.92,.96,1.),.06,Transmission_Weight=.9,IOR=1.31);rg=random.Random(5);vs=[];fc=[]
for i in range(26):
    y0=rg.uniform(.3,4.9);x0=-7.5+rg.uniform(-.012,.012);l=rg.uniform(.05,.26)*(1.5 if i%7==0 else 1);r0=.006+l*.045;b=len(vs)
    for j in range(7):
        t=j/6
        for a in range(8):vs.append((x0+r0*(1-t)**.8*math.cos(a*math.pi/4)*(1+.2*math.sin(j*2.1+i))+.004*math.sin(j+i),y0+r0*(1-t)**.8*math.sin(a*math.pi/4),4.165-l*t))
    fc+=[(b+j*8+a,b+j*8+(a+1)%8,b+(j+1)*8+(a+1)%8,b+(j+1)*8+a) for j in range(6) for a in range(8)]
S.mesh('icicles',vs,fc,ice,True)

HX,HY,HZ=-8.89,3.98,5.27
foil=O['2C_铝箔_4'];win=O['2C_窗3_Bebo'];win.hide_render=False
win.data=win.data.copy();bm=bmesh.new();bm.from_mesh(win.data);mw=win.matrix_world;gm=[i for i,m in enumerate(win.data.materials) if m.name.startswith('窗玻璃')][0]
gx=None;dl=[]
for fa in bm.faces:
    c=mw@fa.calc_center_median()
    if fa.material_index==gm and c.z<5.25:dl.append(fa);co=[mw@v.co for v in fa.verts];gx=co[0].x;gy=(min(v.y for v in co),max(v.y for v in co));gzz=(min(v.z for v in co),max(v.z for v in co))
bmesh.ops.delete(bm,geom=dl,context='FACES');bm.to_mesh(win.data);bm.free()
def pane(name,x,hole,mat):
    V=[];F=[];n=48
    for t in(0,.25,.5,.75,1):
        for i in range(n):
            a=2*math.pi*i/n;ca,sa=math.cos(a),math.sin(a);k=min(((gy[1] if ca>0 else gy[0])-HY)/ca if abs(ca)>1e-6 else 9e9,((gzz[1] if sa>0 else gzz[0])-HZ)/sa if abs(sa)>1e-6 else 9e9);r=hole if k>hole else k
            q=r+(k-r)*t;V.append((x,HY+ca*q,HZ+sa*q))
    for j in range(4):F+=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for i in range(n)]
    return S.mesh(name,V,F,mat)
def nodes(m):
    nt=m.node_tree;n=nt.nodes;L=nt.links
    def nd(t,**k):
        x=n.new('ShaderNode'+t)
        for a,b in k.items():setattr(x,a,b)
        return x
    def ma(op,*a,clamp=False):
        x=nd('Math',operation=op);x.use_clamp=clamp
        for i,v in enumerate(a):
            if isinstance(v,(int,float)):x.inputs[i].default_value=v
            else:L.new(v,x.inputs[i])
        return x.outputs[0]
    return nt,n,L,nd,ma
def radial(nd,ma,L,cy=HY,cz=HZ):
    g=nd('NewGeometry');s=nd('SeparateXYZ');L.new(g.outputs['Position'],s.inputs[0]);a=ma('SUBTRACT',s.outputs[1],cy);b=ma('SUBTRACT',s.outputs[2],cz);return ma('SQRT',ma('ADD',ma('MULTIPLY',a,a),ma('MULTIPLY',b,b))),g.outputs['Position'],s.outputs
g0=D.materials['窗玻璃'].copy();g0.name='窗玻璃_2C'
for q in g0.node_tree.nodes:
    if q.type=='BSDF_GLOSSY':q.inputs['Color'].default_value=(.30,.30,.30,1)
    if q.type=='BSDF_TRANSPARENT':q.inputs['Color'].default_value=(.90,.92,.90,1)
win.data.materials[gm[0] if isinstance(gm,list) else gm]=g0;gm_=g0.copy();nt,n,L,nd,ma=nodes(gm_);r,pos,sx=radial(nd,ma,L);ou=[q for q in n if q.type=='OUTPUT_MATERIAL'][0];old=ou.inputs[0].links[0].from_socket
tr=nd('BsdfTransparent');mx=nd('MixShader');L.new(ma('SMOOTH_MIN',ma('MULTIPLY',ma('MAXIMUM',ma('SUBTRACT',r,.05),0),5.5),1,.1),mx.inputs[0]);L.new(tr.outputs[0],mx.inputs[1]);L.new(old,mx.inputs[2]);L.new(mx.outputs[0],ou.inputs[0]);pane('pane',gx,.045,gm_)

import foilwin as FW
pane('pane_dirt',gx+.0015,.045,FW.dirt_mat(HY,HZ))
import brickwall;brickwall.build();brickwall.age()
foil.hide_render=True;foil.hide_viewport=True;FW.build(HX,HY,HZ,3.50,4.70,4.40,6.22);FW.sash(win)

pl=S.mat('room_plaster',(.55,.56,.50),.9);dk=S.mat('room_dark',(.03,.032,.03),.7);rx0,ry0,ry1,rz0,rz1=-13.1,-1.6,5.3,3.65,6.33
box('room_box',(rx0,ry0,rz0),(HX-.03,ry1,rz1),pl)
rb=O['room_box'].data;bm=bmesh.new();bm.from_mesh(rb);bmesh.ops.delete(bm,geom=[q for q in bm.faces if q.calc_center_median().x>HX-.1],context='FACES');bm.to_mesh(rb);bm.free()
box('room_table',(-11.5,2.2,4.36),(-10.5,4.4,4.41),dk);box('room_shelf',(-13.05,4.35,3.65),(-12.7,5.25,5.35),dk);box('room_door',(-13.09,2.35,3.65),(-13.0,3.25,5.75),dk)
for k,(x,y) in enumerate(((-11.9,2.9),(-11.9,3.7),(-10.2,3.3))):box(f'room_chair{k}',(x-.03,y-.2,rz0),(x+.03,y+.2,4.62),dk)
rl=S.light('room_lamp','AREA',(-11.6,4.75,6.0),900,(.80,1.,.84),.35);rl.data.shape='RECTANGLE';rl.data.size=.12;rl.data.size_y=1.1;rl.visible_camera=False
S.key(rl.data,'energy',[(1,900),(318,900),(338,150),(352,24),(360,12)],'LINEAR')
tube=S.mat('room_tube',(1,1,1),emit=(.80,1.,.84),strength=30);S.key(tube.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'],'default_value',[(1,300),(318,300),(338,50),(352,9),(360,5)],'LINEAR');box('room_tube',(-11.65,4.2,6.02),(-11.57,5.2,6.06),tube)
leak=S.light('leak','SPOT',(-9.4,HY,HZ),14,(.84,1.,.88),.02,look=(-8,HY-.05,HZ-.12),angle=10);S.key(leak.data,'energy',[(1,14),(325,14),(345,0)],'LINEAR')

m=D.materials.new('halo');m.use_nodes=True;nt,n,L,nd,ma=nodes(m);n.clear();r,pos,sx=radial(nd,ma,L);K=nd('Value').outputs[0]
for f,v in((1,1.),(285,1.),(318,.35),(338,0)):K.default_value=v;K.keyframe_insert('default_value',frame=f)
S.linear(nt);g=ma('ADD',ma('MULTIPLY',ma('POWER',2.718,ma('MULTIPLY',r,-26)),.55),ma('MULTIPLY',ma('POWER',2.718,ma('MULTIPLY',r,-8)),.09));g=ma('MULTIPLY',g,ma('MULTIPLY',ma('SUBTRACT',.36,r),6,clamp=True))
em=nd('Emission');em.inputs[0].default_value=(.82,1.,.86,1);L.new(ma('MULTIPLY',g,K),em.inputs[1]);tr=nd('BsdfTransparent');ad=nd('AddShader');L.new(em.outputs[0],ad.inputs[0]);L.new(tr.outputs[0],ad.inputs[1]);ou=nd('OutputMaterial');L.new(ad.outputs[0],ou.inputs[0])
hq=pane('halo',gx+.003,.0005,m);hq.visible_shadow=False
for f,v in((1,False),(337,True)):hq.hide_render=v;hq.keyframe_insert('hide_render',frame=f)

S.light('snowbounce','AREA',(-6.0,6.7,4.5),22,(1,.56,.24),2.8,look=(-8.8,4.0,5.2)).visible_camera=False
nl=D.collections.new('no_bounce')
for n in('pane','2C_窗3_Bebo','2C_窗2','2C_窗1'):
    if n in O:nl.objects.link(O[n])
O['snowbounce'].light_linking.receiver_collection=nl
for q in nl.collection_objects:q.light_linking.link_state='EXCLUDE'

S.light('rake','SPOT',(-7.80,12.2,7.6),620,(1,.55,.21),.12,look=(-8.6,4.4,5.2),angle=34,blend=.8)

fm=S.mat('flake',(.85,.88,.92),.8);rg=random.Random(9)
for i in range(70):
    r=rg.uniform(.0012,.0028);o=S.mesh(f'fl{i}',[(r*x,r*y,r*z*.6) for x,y,z in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))],[(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)],fm)
    x,y=rg.uniform(-8.5,-7.55),rg.uniform(2.9,5.1);f0=rg.uniform(200,350);sp=rg.uniform(.9,1.5)/30;ph=rg.uniform(0,6)
    o.scale=(0,0,0);o.keyframe_insert('scale',frame=f0-1);o.scale=(1,1,1);o.keyframe_insert('scale',frame=f0);S.linear(o,True)
    for q in range(0,12):f=f0+q*6;o.location=(x+.07*math.sin(ph+q*.7),y+.09*math.sin(ph*2+q*.5)+q*.02,6.35-sp*6*q);o.keyframe_insert('location',frame=f)

import kerbsnow
kerbsnow.build(gob,gz)
def clone(n,loc,rz=0,s=1.):
    o=O[n];q=o.copy();SC.collection.objects.link(q);q.location=loc;q.rotation_euler=(0,0,rz);q.scale=tuple(v*s for v in o.scale);return q
for n,p,rz,k in(('垃圾袋',(-5.62,3.25),.6,1.),('垃圾袋',(-5.20,3.95),2.2,.8)):
    if n not in O:continue
    a=O[n];b=O[n+'_雪'];z=gz(*p)-.02
    A=clone(n,(p[0],p[1],z),a.rotation_euler.z+rz,k);B=clone(n+'_雪',(0,0,0),0,1);B.matrix_world=A.matrix_basis@a.matrix_world.inverted()@b.matrix_world

rg=random.Random(31);cm=[o for o in O if o.name.startswith('clod')][0].data
for i in range(64):
    big=i<3;r_=(.034,.026,.018)[i] if big else .0012+.007*rg.random()**2.4;q=O.new('rail_snow',cm);SC.collection.objects.link(q);q.material_slots[0].link='OBJECT';q.material_slots[0].material=D.materials['雪']
    p=Vector((-7.50+rg.uniform(-.02,.03),2.22+rg.gauss(0,.05 if big else .10),5.150));v=Vector((rg.gauss(.12,.10),rg.gauss(0,.14),rg.uniform(-.1,.25)));w=[rg.uniform(-5,5) for _ in range(3)];f0=250+(0 if big else rg.uniform(0,7));dr=.2 if big else rg.uniform(.5,3.2)
    q.scale=(r_,r_*1.3,r_*.8);e0=[rg.uniform(0,6) for _ in range(3)]
    for k in range(0,46,2):
        t=k/30;d=(1-math.exp(-dr*t))/dr;q.location=(p.x+v.x*d,p.y+v.y*d,p.z+v.z*d-9.81/dr*(t-d));q.rotation_euler=[a+b*t for a,b in zip(e0,w)];q.keyframe_insert('location',frame=f0+k);q.keyframe_insert('rotation_euler',frame=f0+k)
    S.linear(q)
    for f,h in((1,not big),(int(f0),False)):q.hide_render=h;q.keyframe_insert('hide_render',frame=f)

for k in('杂货店','灯_杂货店'):S.hide(k)
for o in O:
    if o.type=='MESH' and o.parent is None and o.name not in('街面_近',) and o.name[:2] in('窗','窗.','防火','街面','飘雪','垃圾','车_','枯树','路灯','街坊','楼_','路口','红绿','停车') and max((o.matrix_world@Vector(c)).y for c in o.bound_box)<-11.5:o.hide_render=True

S.camera_path(cam,[
 dict(f=1,pos=(-5.95,1.15,.66),look=(-3.75,8.0,1.02),lens=50),
 dict(f=50,pos=(-5.90,1.28,.68),look=(-3.55,8.0,1.02)),
 dict(f=90,pos=(-5.86,1.40,.96),look=(-3.40,6.4,1.04),lens=48),
 dict(f=125,pos=(-5.84,1.46,1.31),look=(-3.15,4.9,1.20),lens=45),
 dict(f=158,pos=(-5.90,1.40,1.40),look=(-3.55,5.2,1.25),lens=42),
 dict(f=184,pos=(-6.08,1.12,1.74),look=(-5.10,5.2,1.85),lens=40),
 dict(f=210,pos=(-6.36,.62,2.50),look=(-7.35,4.3,3.55),lens=39),
 dict(f=236,pos=(-6.66,.30,3.72),look=(-8.15,3.1,4.62),lens=39),
 dict(f=262,pos=(-6.92,1.02,4.60),look=(-8.45,3.75,4.98),lens=40),
 dict(f=288,pos=(-7.06,2.40,5.12),look=(-8.82,3.98,5.22),lens=40),
 dict(f=310,pos=(-7.28,3.50,5.300),look=(-8.89,3.99,5.265),lens=40),
 dict(f=326,pos=(-7.80,3.90,5.278),look=(-8.89,3.985,5.268),lens=40),
 dict(f=338,pos=(-8.33,3.975,5.271),look=(-8.90,3.98,5.27)),
 dict(f=348,pos=(-8.64,3.980,5.270),look=(-8.92,3.98,5.27)),
 dict(f=355,pos=(-8.775,3.980,5.270),look=(-8.94,3.98,5.27)),
 dict(f=360,pos=(-8.830,3.980,5.270),look=(-8.95,3.98,5.27)),
 dict(f=364,pos=(-8.850,3.980,5.270),look=(-8.96,3.98,5.27))],hand=.75,seed=11)
S.key(SC.view_settings,'exposure',[(1,EV),(165,EV),(225,EV+.2),(300,EV+.2),(340,EV),(360,EV-.15)])
from bpy_extras.object_utils import world_to_camera_view as wv
RS=[o for o in O if o.name.startswith('rail_snow')];gone=set()
for f in range(251,300):
    SC.frame_set(f)
    for o in RS:
        if o in gone:continue
        q=wv(SC,cam,o.matrix_world.translation)
        if q.y<-.06 or f==299:gone.add(o);o.hide_render=True;o.keyframe_insert('hide_render',frame=f)

for n in SC.world.node_tree.nodes:
    if n.type=='BACKGROUND':n.inputs['Strength'].default_value*=.10
hw=[m.name for m in D.materials if m.name.startswith(('H_','HF_','HR_','HERO','CASKET','S15'))]
look.wear(1.0,skip=(*hw,'tinfoil','peeling','room_','砖_红','halo','exhaust','flake'))
look.haze(.0026,box=((-8.55,-8,-.1),(8.5,60,13)),color=(1,.97,.93),aniso=.6)
O['灯_路灯3'].data=O['灯_路灯3'].data.copy();O['灯_路灯3'].data.energy*=.35
O['灯_大门'].data.energy*=2.5
look.lowkey(key=['灯_路灯0','灯_路灯3','灯_路灯4','灯_路灯5','head','brake','灯_大门','rake','cabin','room','leak','snowbounce','win_spill'],fill=.1)
F=[(1,(-3.45,9.3,1.0)),(60,(-3.45,9.3,1.0)),(96,(-3.3,5.5,1.0)),(118,(-4.2,4.6,1.0)),(170,(-4.2,4.5,1.1)),(205,(-7.6,3.2,4.0)),(236,(-7.8,1.9,4.65)),(268,(-8.2,3.2,4.9)),(292,(-8.88,3.98,5.27)),(360,(-8.88,3.98,5.27))]
look.camera(cam,focus=F,frames=(1,N),depth=.32)
d=cam.data.dof
for f in range(318,N+1):
    SC.frame_set(f);z=max(.02,cam.location.x-HX);u=(f-318)/42;g=smooth(340,360,f);d.focus_distance=math.exp((1-g)*math.log(z)+g*math.log(.095));d.aperture_fstop=5.6*(2.1**u);d.keyframe_insert('focus_distance',frame=f);d.keyframe_insert('aperture_fstop',frame=f)
S.linear(cam.data)
SC.frame_set(1)
T.narr('二楼的2C室，是一间毒品分装作坊。',225,325)
T.finish(cam)
