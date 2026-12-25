"""render script"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))));import s25lib as Z
sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)),os.path.join(Z.CL,'props_src')]
import bpy,math,json,numpy as np,city,look,importlib.util as IU
import fireworks_s16 as FW,window as WN,parknight_s16 as PN,champagne as CH
from city import V,xyz,_gn,_na,_comb,_time,_pts,newmat,noise,attr,mix,scale,_a
from mathutils import Vector,Euler
s=Z.begin('25-06');D=bpy.data;O=D.objects;rg=np.random.default_rng(2506);N_=s.frame_end;smooth=lambda x:max(0,min(1,x))**2*(3-2*max(0,min(1,x)))
def col(n):
    c=D.collections.new(n);s.collection.children.link(c);return c
CX,CO,CS=col('25-06 park'),col('25-06 hotel'),col('25-06 snow')
def key(b,path,frs,interp='LINEAR',idx=-1):
    """render script"""
    for f,v in frs:
        p,a=(path.rsplit('.',1) if '.' in path else (None,path));t=b.path_resolve(p) if p else b
        if idx>=0:getattr(t,a)[idx]=v
        else:setattr(t,a,v)
        b.keyframe_insert(path,index=idx,frame=f)
    fp=(b.path_from_id()+'.' if b.id_data!=b else '')+path
    for c in Z.T._fc(b.id_data):
        if c.data_path==fp:
            for k in c.keyframe_points:k.interpolation=interp

Z.hide('窗外烟花','灯_窗引导','外墙石','机位','贵妃榻','榻靠枕','靠枕2','兰花','购物袋','行李箱','杂志','围巾','地毯','茶几','小物_25','灯_画灯','灯_壁灯','灯_门厅')

for o in O:
    if o.name.startswith(('沙发靠背','靠垫0','靠垫1','靠垫2')):o.hide_render=o.hide_viewport=True
sp5=IU.spec_from_file_location('t2505',os.path.join(Z.HERE,'25-05','take.py'));m5=IU.module_from_spec(sp5);sp5.loader.exec_module(m5);left=m5.leftover()
def rounder(o,cuts=4):
    import bmesh
    bm=bmesh.new();bm.from_mesh(o.data);rr=lambda v:math.hypot(v.co.x,v.co.y);E=[e for e in bm.edges if rr(e.verts[0])>.02 and abs(rr(e.verts[0])-rr(e.verts[1]))<1e-4 and abs(e.verts[0].co.z-e.verts[1].co.z)<1e-4]
    if E:
        old=set(bm.verts);R0=sorted({round(rr(v),5) for v in old});bmesh.ops.subdivide_edges(bm,edges=E,cuts=cuts,use_grid_fill=False)
        for v in bm.verts:
            if v not in old and rr(v)>.02:q=rr(v);t=min((r for r in R0 if r>=q-1e-5),default=q);v.co.x*=t/q;v.co.y*=t/q
        bm.to_mesh(o.data)
    print('rounder',o.name,len(E),len(o.data.vertices));bm.free()
rounder(O['边几面'])
def light(n,kind,loc,look_,e,size=.1,sy=None,color=(1,.72,.43),keys=None):
    d=D.lights.new(n,kind);d.color=color;d.energy=e;o=O.new(n,d);CO.objects.link(o);o.location=loc;o.rotation_euler=(Vector(look_)-Vector(loc)).to_track_quat('-Z','Y').to_euler();o.visible_camera=False
    if kind=='AREA':d.shape='RECTANGLE';d.size=size;d.size_y=sy or size
    elif kind=='SPOT':d.spot_size=size;d.shadow_soft_size=.05
    if keys:key(d,'energy',[(f,e*k) for f,k in keys])
    return o

OUT=[(1,1),(70,1),(110,.4)]
light('t06_冷光','AREA',(-4.30,-1.35,2.45),(-2.35,-2.95,.60),4.,.9,1.1,(.40,.58,1.),[(1,1),(40,.8),(80,0)]);light('t06_两样东西','SPOT',(-2.02,-3.05,1.10),(-2.165,-2.942,.61),6.3,math.radians(26),None,(1,.72,.43),OUT);light('t06_侧后','SPOT',(-2.86,-3.36,1.0),(-2.08,-2.98,.61),16.,math.radians(38),None,(1,.60,.26),OUT).data.specular_factor=.12
light('t06_第一丝颜色','AREA',(-5.6,-1.4,2.6),(-2.4,-2.6,.6),9.,1.6,1.2,(1,.60,.24),[(1,1),(6,.55),(12,.25),(14,2.6),(20,2.),(34,.5),(40,1.4),(52,.4),(62,1.),(76,0)])
ex=D.collections.new('t06_墙退到黑里')
for o in D.collections['房间_外壳'].all_objects:
    if o.type=='MESH' and '地板' not in o.name:ex.objects.link(o)
lp=O['灯_台灯'];lp.data.specular_factor=0;lp.light_linking.receiver_collection=ex
for q in ex.collection_objects:q.light_linking.link_state='EXCLUDE'
key(lp.data,'energy',[(1,6.2),(110,6.2),(150,16.),(390,16.)])

hr,mi=O['时针'],O['分针']
def tick(o,frs):
    for f,a in frs:o.rotation_euler[1]=a;o.keyframe_insert('rotation_euler',index=1,frame=f)
tw=2*math.pi;tick(mi,[(1,tw-.105),(5,tw-.105),(7,tw-.045),(9,tw-.055),(11,tw-.055),(13,tw+.012),(15,tw-.004),(17,tw)]);tick(hr,[(1,tw-.009),(13,tw)])
O['墙钟'].scale=(1.7,)*3;key(O['墙钟'],'scale',[(1,(1.7,)*3),(149,(1.7,)*3),(150,(1.,)*3)],'CONSTANT');light('clock','SPOT',(2.9,1.1,2.35),(4.5,1.38,1.98),70,math.radians(24),None,(1,.80,.55),[(1,1),(30,1),(60,0)])

for o in list(D.collections['窗'].all_objects):
    if o:o.hide_render=o.hide_viewport=True
w=WN.place(north=True,hide_old=False);WN.slide(-300);hg=w['hingeL'];bpy.context.view_layer.update()
hg=next(o for o in O if o.name.startswith('WINDOW_hingeL') and o.matrix_world.translation.y<0)
def swing(f):
    a=(f-29)/30
    return (.012*abs(math.sin((f-13)*1.1))*math.exp(-(f-13)/6) if 13<=f<29 else 0) if a<=0 else min(1.78,1.75*(1-math.exp(-a*4.4)*(math.cos(a*3.8)+.8*math.sin(a*3.8)))+.03*math.sin(a*1.7)*min(1,a))
for f in range(1,N_+1):hg.rotation_mode='XYZ';hg.rotation_euler[2]=swing(f);hg.keyframe_insert('rotation_euler',index=2,frame=f)
for o in O:
    if o.name.startswith('WINDOW_sillsnow') and (o.matrix_world@Vector(o.bound_box[0])).y<.5:key(o.data.shape_keys.key_blocks['swept'],'value',[(1,0.),(30,0.),(42,1.)])
    if o.name.startswith('WINDOW_stay'):o.hide_render=True

for i,nme in enumerate(('窗帘_南窗_南幅','窗帘_南窗_北幅','窗帘_北窗_南幅','窗帘_北窗_北幅')):
    o=O[nme];me=o.data;n=len(me.vertices);v=np.empty(n*3,'f');me.vertices.foreach_get('co',v);v=v.reshape(-1,3);mw=np.array(o.matrix_world);W=v@mw[:3,:3].T+mw[:3,3];iv=np.linalg.inv(mw[:3,:3]).T;k=np.clip((2.8-W[:,2])/2.8,0,1)**1.4;o.shape_key_add(name='Basis')
    if i<2:
        for j,(ax,ay,fz,ph) in enumerate(((.62,.0,1.6,0),(.22,.10,4.2,1.7),(-.05,.16,6.3,.6))):
            sk=o.shape_key_add(name=f'w{j}');dl=np.zeros((n,3));dl[:,0]=k*ax*(.75+.35*np.sin(W[:,2]*fz+W[:,1]*7+ph));dl[:,1]=k*ay*np.sin(W[:,2]*fz+ph+i*2);sk.data.foreach_set('co',(v+dl@iv).astype('f').ravel())
            for f in range(1,N_+1,2):
                a=max(0,(f-38)/30);g_=min(1,a*2.2)*(1.15 if a<1.6 else .75);sk.value=float(np.clip(g_*[.55+.30*math.sin(a*3.1+i)+.12*math.sin(a*7.3),.5+.5*math.sin(a*6.1+i*1.3),.5+.5*math.sin(a*8.7+i)][j],0,1));sk.keyframe_insert('value',frame=f)
    else:
        sk=o.shape_key_add(name='drawn');dl=np.zeros((n,3));y0=.45 if i==2 else 2.86;dl[:,1]=(W[:,1]-y0)*1.95;sk.data.foreach_set('co',(v+dl@iv).astype('f').ravel());key(sk,'value',[(1,0.),(179,0.),(180,1.)],'CONSTANT')

BR,LS,SN,GL,FM,CU=0,1,2,3,4,5;HX=-4.76;FH=3.4;MD=[[],[]]
def mound(x0,x1,y0,y1,z,h):
    nx,ny=7,max(8,int((y1-y0)/.05));X,Y=np.meshgrid(np.linspace(0,1,nx),np.linspace(0,1,ny));ph=rg.uniform(0,9,4);px=np.clip(np.minimum(X*3.2,(1-X)*5+.45),0,1)**.5*np.clip(np.minimum(Y,1-Y)*(y1-y0)/.07+.02,0,1)**.5
    q=Y*(y1-y0);Z=z+h*px*(.75+.22*np.sin(q*5+ph[0])+.14*np.sin(q*13+ph[1]+X*2)+.08*np.sin(q*31+ph[2]+X*5));XX=x0+X*(x1-x0)-.02*np.sin(q*9+ph[3])*(1-X);b=sum(len(v) for v in MD[0]);MD[0].append(np.stack([XX,y0+q,Z],-1).reshape(-1,3));k=(np.arange(ny-1)[:,None]*nx+np.arange(nx-1)[None]).ravel()+b;MD[1].append(np.stack([k,k+1,k+nx+1,k+nx],1))
COLS=[(1.65,'L'),(5.05,'S'),(7.55,'M'),(10.35,'M'),(12.85,'S'),(15.15,'M')];WS=dict(L=(1.8,.06,2.66),S=(.95,.95,2.68),M=(1.45,.72,2.68));WID=17.2
def hotel():
    A=city.Acc();one=lambda *p:[list(p)];br=lambda:(*(np.array([.36,.265,.175])*rg.uniform(.93,1.07)),0.);ls=(.50,.455,.38,.6)
    def wall(y0,y1,z0,z1,x=HX,c=None,m=BR):A.q(one((x,y1,z0),(x,y0,z0),(x,y0,z1),(x,y1,z1)),c or (.36,.265,.175,0),m)
    def bx(x0,x1,y0,y1,z0,z1,c=ls,m=LS,taper=0):A.box(x0,x1,y0,y1,z0,z1,c,m=m,taper=taper)
    def cap(x0,x1,y0,y1,z,h):
        bx(x0,x1,y0,y1,z,z+h*.62,(.8,.82,.86,1),SN);bx(x0+.02,x1-.02,y0+.03,y1-.03,z+h*.62,z+h,(.8,.82,.86,1),SN,taper=min(.045,h*.4))
    def window(y,kind,z,f,edge):
        w,a,b=WS[kind];y0,y1=y-w/2,y+w/2;real=f==0 and abs(y)<2;r=.17
        wall(edge[0],y0,z,z+FH);wall(y1,edge[1],z,z+FH);wall(y0,y1,z,z+a);wall(y0,y1,z+b,z+FH)
        za,zb=z+a,z+b;x=HX
        if not real:
            x1=x+r;c=(.42,.38,.31,.6);A.q([[(x,y0,za),(x1,y0,za),(x1,y0,zb),(x,y0,zb)],[(x1,y1,za),(x,y1,za),(x,y1,zb),(x1,y1,zb)],[(x,y0,zb),(x1,y0,zb),(x1,y1,zb),(x,y1,zb)],[(x1,y0,za),(x,y0,za),(x,y1,za),(x1,y1,za)]],c,LS)
            q=rg.random(2);lit=rg.random()<.06;T=np.array([(1,.60,.28),(1,.70,.42),(.95,.85,.66),(.55,.7,1)][int(rg.choice(4,p=[.42,.3,.2,.08]))])*rg.uniform(.05,.16)*lit;cl,cr=(rg.uniform(.08,.45,2) if q[0]<.7 else (0,0));shd=rg.choice([.0,.15,.3,.5,.75]);tilt=rg.normal(0,.004,4)
            A.q([[(x1+tilt[0],y1,za),(x1+tilt[1],y0,za),(x1+tilt[2],y0,zb),(x1+tilt[3],y1,zb)]],(0,0,0,0),GL,w1=(*T,1),w2=(cl,cr,shd,rg.random()),w3=(w,b-a,0,.9))
            fr=(.30,.29,.27,1);t_=.05;xa,xb=x1-.05,x1+.01
            for p in((y0,y0+t_,za,zb),(y1-t_,y1,za,zb),(y0+t_,y1-t_,za,za+t_),(y0+t_,y1-t_,zb-t_,zb),(y0+t_,y1-t_,za+(b-a)*(.76 if kind=='L' else .5),za+(b-a)*(.76 if kind=='L' else .5)+.05))+(((y-.03,y+.03,za,zb),) if kind!='S' else ()):bx(xa,xb,*p,fr,FM)
            sy=(y0-.07,y1+.07);bx(x-.11,x+.05,*sy,za-.13,za,ls);mound(x-.105,x+r-.03,y0+.01,y1-.01,za,rg.uniform(.05,.13))
            if kind=='M' and rg.random()<.3:bx(x-.30,x+.12,y-.33,y+.33,za,za+.41,(.40,.39,.35,1),FM,.012);[bx(x-.312,x-.30,y-.28,y+.28,za+.06+q*.035,za+.078+q*.035,(.10,.10,.10,1),FM) for q in range(8)];mound(x-.29,x+.1,y-.32,y+.32,za+.41,.09)
        if kind!='S':bx(x-.05,x+.02,y0-.16,y1+.16,zb,zb+.24,ls);bx(x-.09,x+.02,y-.13,y+.13,zb-.0,zb+.32,ls)
        if kind=='L':
            bx(x-.03,x+.02,y0,y1,zb+.26,z+FH-.06 if a<.3 else z+FH,ls)
            for q in np.linspace(y0+.2,y1-.2,7):bx(x-.07,x-.02,q-.045,q+.045,zb+.30,z+FH-.12,ls)
    def front(f0,f1,ymax):
        cs=sorted([(s_*y,k) for y,k in COLS for s_ in(-1,1) if y+WS[k][0]/2<ymax]);ys=[c[0] for c in cs];ed=[-ymax]+[(p+q)/2 for p,q in zip(ys,ys[1:])]+[ymax]
        for f in range(f0,f1):
            for i,(y,k) in enumerate(cs):window(y,k,f*FH,f,(ed[i],ed[i+1]))
        z0,z1=f0*FH,f1*FH
        for y in(-16.8,-11.55,-3.36,3.36,11.55,16.8):bx(HX-.21,HX+.02,y-.42,y+.42,z0,z1+.5,(.36,.265,.175,0),BR);bx(HX-.30,HX+.02,y-.5,y+.5,z1+.5,z1+1.25,ls);cap(HX-.30,HX+.02,y-.5,y+.5,z1+1.25,.14)
    front(-4,5,WID)
    for f in(-1,):
        w=WID if f<=4 else 9.0;z=f*FH-.42
        for a,b in((-w,-w+.03),(-w+.87,-11.18),(-11.18+0,-3.77),(-2.93,2.93),(3.77,w-.87)):
            if b>a:bx(HX-.13,HX+.02,a,b,z,z+.30,ls);cap(HX-.12,HX+.0,a,b,z+.30,.05)

    for y0,y1 in((-WID-.1,-4.66),(1.56,WID+.1)):
        for d_,z0,z1 in((.10,2.66,2.78),(.22,2.78,2.90),(.40,2.90,2.99),(.52,2.99,3.13),(.46,3.13,3.20)):bx(HX-d_,HX+.02,y0,y1,z0,z1,ls)
        mound(HX-.50,HX+.01,y0+.02,y1-.02,3.19,.26)
    return A
def wn(t,x,y,k=0.):
    n=t.nodes.new('ShaderNodeTexWhiteNoise');n.noise_dimensions='3D';t.links.new(_comb(t,x,y,k),n.inputs['Vector']);return V(t,n.outputs['Value'])
BW,BH=.21,.07
def mat_wall(name,brick):
    """render script"""
    m,t,o=newmat(name);g=t.nodes.new('ShaderNodeNewGeometry');px,py,pz=xyz(t,g.outputs['Position']);nx,ny,nz=xyz(t,g.outputs['Normal']);c=attr(t,'col')[0]
    big=noise(t,.22,detail=4);streak=noise(t,1.,stretch=(3.1,3.1,.10),detail=5);thin=noise(t,1.,stretch=(14.,14.,.22),detail=3);fine=noise(t,26.,detail=4)
    below=((pz*-1+.60)*(1/FH)).frac()*FH;wash=(below*-1.1)._m('EXPONENT')
    soot=((streak*.6+thin*.4).step(.44,.66)*(wash*.75+.25)).sat();v=(big*.55+fine*.22+.60)*(1-soot*.55)
    b=None
    if brick:
        wob=noise(t,1.7,detail=2)-.5;wz=noise(t,2.3,detail=2)-.5
        z=(pz+wob*.007)*(1/BH);row=z._m('FLOOR');side=ny.abs()>.5
        u=((1-side)*py+side*(px-(HX-.21)+BW/2)+wz*.006+(wn(t,row,3.)-.5)*.006)*(1/BW)+(row*.5).frac()
        header=(row*(1/6)).frac()<.1;u=u*(header+1);cell=u._m('FLOOR');fu,fz=u.frac(),z.frac()
        r1,r2,r3=wn(t,cell,row),wn(t,cell,row,7.),wn(t,cell,row,13.)
        w=.0042+.0035*noise(t,3.1,detail=3);du=fu.min(1-fu)*BW/(header+1);dz=fz.min(1-fz)*BH;ed=du.min(dz)+(fine-.5)*.003
        face=((ed-w*.5)*400).sat()
        hue=mix(t,r1,(.72,.60,.50),(1.32,1.16,.98));hue=mix(t,(r2<.10)*1.,hue,(.42,.34,.31));hue=mix(t,(r2>.93)*1.,hue,(1.45,1.36,1.20));hue=mix(t,(r3>.90)*.8,hue,(1.10,.72,.52))
        mm=t.nodes.new('ShaderNodeMix');mm.data_type='RGBA';mm.blend_type='MULTIPLY';mm.inputs[0].default_value=1;t.links.new(c.k,mm.inputs[6]);t.links.new(hue.k,mm.inputs[7]);cb=V(t,mm.outputs[2])
        jt=noise(t,2.1,detail=5);joint=mix(t,jt.step(.40,.62),(.085,.075,.065),(.27,.24,.20))
        c=mix(t,face,joint,cb);c=mix(t,noise(t,.9,detail=6).step(.63,.80)*.35,c,(.50,.47,.42))
    c=mix(t,((nz>.5)*noise(t,1.3).step(.42,.55)),scale(t,c,v),(.8,.82,.86));q=city.princ(t,o,Base_Color=c,Roughness=.88)
    bp=t.nodes.new('ShaderNodeBump');bp.inputs['Distance'].default_value=.006 if brick else .003;h=(face*(r3*.35+.65)+fine*.30) if brick else fine;t.links.new(h.k,bp.inputs['Height']);t.links.new(bp.outputs[0],q.inputs['Normal']);return m
def mat_snow():
    m,t,o=newmat('h_snow');b=city.princ(t,o,Base_Color=(.80,.82,.86,1),Roughness=.6);bp=t.nodes.new('ShaderNodeBump');bp.inputs['Distance'].default_value=.04;t.links.new(noise(t,5.,detail=4).k,bp.inputs['Height']);t.links.new(bp.outputs[0],b.inputs['Normal']);return m
def mat_flat(n,r=.5,me=0.):
    m,t,o=newmat(n);city.princ(t,o,Base_Color=attr(t,'col')[0],Roughness=r,Metallic=me);return m
HA=hotel()
gm=city.mat_glass('nye');gm.name='h_glass';p=next(n for n in gm.node_tree.nodes if n.type=='BSDF_PRINCIPLED');p.inputs['Roughness'].default_value=.015;p.inputs['IOR'].default_value=2.0
bp=gm.node_tree.nodes.new('ShaderNodeBump');bp.inputs['Distance'].default_value=.006;gm.node_tree.links.new(noise(gm.node_tree,1.1,detail=1).k,bp.inputs['Height']);gm.node_tree.links.new(bp.outputs[0],p.inputs['Normal'])
HA.make('hotel25',[mat_wall('h_brick',1),mat_wall('h_stone',0),mat_snow(),gm,mat_flat('h_frame',.4),mat_flat('h_roof',.6)],CO)
me=D.meshes.new('ledge snow');me.from_pydata(np.concatenate(MD[0]).tolist(),[],np.concatenate(MD[1]).tolist());me.shade_smooth();me.materials.append(D.materials['h_snow']);CO.objects.link(O.new('ledge snow',me))

PN.attach();PN.animate(1,N_)
pk=O['ext_雪夜_公园'];inv=pk.matrix_world.inverted()
def cat(P,n=60):
    P=np.array(P,float);t=np.linspace(0,len(P)-1,n*(len(P)-1)+1);i=np.minimum(t.astype(int),len(P)-2);f=(t-i)[:,None];q=lambda k:P[np.clip(k,0,len(P)-1)];a,b,c,d=q(i-1),q(i),q(i+1),q(i+2);return .5*(2*b+(c-a)*f+(2*a-5*b+4*c-d)*f**2+(3*b-a-3*c+d)*f**3)
Wy=[cat([(-345,-420),(-352,-240),(-368,-100),(-352,60),(-392,220),(-385,350),(-350,700)]),cat([(-345,-420),(-430,-352),(-520,-325),(-640,-306),(-760,-320),(-860,-335),(-935,-395)]),cat([(-965,-250),(-962,0),(-935,180),(-945,420),(-905,700)]),cat([(-212,200),(-330,212),(-480,232),(-640,246),(-800,236),(-960,215)])]
nr=4000;S0=[np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]) for q in Wy];Ls=np.array([q[-1] for q in S0]);wi=rg.choice(len(Wy),nr,p=Ls/Ls.sum());so=rg.random(nr)*Ls[wi];C=np.zeros((nr,3));VV=np.zeros((nr,3))
for i in range(nr):
    P_,S_=Wy[wi[i]],S0[wi[i]];a=np.array([np.interp(so[i],S_,P_[:,j]) for j in(0,1)]);b=np.array([np.interp(so[i]+15,S_,P_[:,j]) for j in(0,1)]);d=b-a;d/=np.linalg.norm(d)+1e-6;lt=float(np.clip(rg.normal(0,1.9),-4,4));p=a+np.array([-d[1],d[0]])*lt
    h=pk.ray_cast(inv@Vector((p[0],p[1],0)),inv.to_3x3()@Vector((0,0,-1)));z=(pk.matrix_world@h[1]).z if h[0] else -94.
    C[i]=(p[0],p[1],z+1.6+rg.uniform(0,.3));VV[i,:2]=d*rg.uniform(2.2,3.9)
def exp_(x):return x._m('EXPONENT')
def path_nodes(g,lag=None,wind=(-.5,-1.6,0)):
    A=_time(g,1)-_na(g,'t0');a=(A-(lag if lag is not None else 0)).max(0);k=_na(g,'k');q=(1-exp_(a*k*-1))/k;c,v=_na(g,'c',1),_na(g,'v',1);vt=_na(g,'vt')
    return A,a,[c[i]+v[i]*q+a*wind[i]*.35 for i in(0,1)]+[c[2]+v[2]*q-(a-q)*vt]
def cloud(name,c,v,t0,k,vt,rad,mat,coll,wind=(0,0,0),vis=None,**at):
    o=_pts(name,np.zeros((len(c),3)),coll,c=c,v=v,t0=np.broadcast_to(t0,(len(c),)),k=np.broadcast_to(k,(len(c),)),vt=np.broadcast_to(vt,(len(c),)),rad=rad,**at);g,gi,go=_gn(o,name);A,a,P=path_nodes(g,None,wind)
    sp=g.nodes.new('GeometryNodeSetPosition');g.links.new(gi,sp.inputs['Geometry']);g.links.new(_comb(g,*P),sp.inputs['Position']);mp=g.nodes.new('GeometryNodeMeshToPoints');g.links.new(sp.outputs[0],mp.inputs[0]);r=_na(g,'rad');r=r*(A>0) if vis else r;g.links.new(r.k,mp.inputs['Radius']);sm=g.nodes.new('GeometryNodeSetMaterial');sm.inputs['Material'].default_value=mat;g.links.new(mp.outputs[0],sm.inputs[0]);g.links.new(sm.outputs[0],go);return o
m,t,o=newmat('runner');m.cycles.emission_sampling='NONE';e=t.nodes.new('ShaderNodeEmission');t.links.new(_a(t,'co','Vector'),e.inputs[0]);e.inputs[1].default_value=2.6;t.links.new(e.outputs[0],o.inputs[0])
co=np.array([(1,.84,.60),(.85,.93,1),(1,.95,.85),(1,.30,.10)])[rg.choice(4,nr,p=[.55,.2,.17,.08])]*rg.uniform(.3,1.4,(nr,1))
ro=cloud('runners25',C,VV,.45,.002,0.,rg.uniform(.10,.19,nr),m,CX,co=co);ro.visible_diffuse=False

A=FW.at
SHOW=[(A(163,935,140),13,'chrys','gold',10,1),(A(172,930,62),40,'peony','red>silver',8,2),(A(153,980,112),62,'pistil','purple',8,3),(A(166,965,76),80,'crackle','gold',8,4),
 (A(158,940,150),98,'chrys','gold>green',10,8),(A(176,920,96),120,'peony','green>white',8,6),(A(148,1010,70),138,'pistil','purple',8,7),(A(173,985,50),156,'palm','gold',6,9),
 (A(163,350,112),182,'willow','gold',12,12,{'gain':1.2,'lod':2.6,'px':2.1e-4}),(A(146,1040,60),196,'peony','purple>silver',6,10),(A(181,1010,52),214,'pistil','green',6,11),(A(150,1000,96),236,'chrys','gold',8,5),
 (A(138,1010,126),262,'peony','red>gold',10,13),(A(118,1080,190),284,'chrys','gold',12,14,{'gain':5.}),(A(104,1000,120),306,'crackle','gold',8,15,{'gain':7.}),(A(107,1150,148),326,'pistil','purple',10,16,{'gain':8.}),
 (A(150,960,136),343,'peony','green>white',10,17,{'gain':7.}),(A(166,930,170),354,'chrys','gold',12,18,{'gain':7.}),(A(158,940,196),372,'willow','gold',12,19,{'gain':8.})]
FW.show([(*r[:6],{'smoke':1. if r[1]==182 else 'card',**(r[6] if len(r)>6 else {})}) for r in SHOW])
air=D.node_groups['ext_雪夜_AIR'].nodes['col'].inputs[0]
for f in[1,*range(5,N_+1,4),N_]:
    e=FW.light_at((-620,170,60),f);air.default_value=(*(np.array([.0030,.0039,.0058])*(1-.35*smooth(f/120))+np.minimum(e,.6)*.012),1);air.keyframe_insert('default_value',frame=f)

m,t,o=newmat('powder');a1=t.nodes.new('ShaderNodeBsdfDiffuse');a2=t.nodes.new('ShaderNodeBsdfTranslucent');a1.inputs[0].default_value=a2.inputs[0].default_value=(.92,.94,.98,1);x=t.nodes.new('ShaderNodeMixShader');t.links.new(a1.outputs[0],x.inputs[1]);t.links.new(a2.outputs[0],x.inputs[2]);t.links.new(x.outputs[0],o.inputs[0]);mp_=m
n=7000;c=np.stack([rg.uniform(-4.81,-4.66,n),rg.uniform(-2.5,-.8,n),rg.uniform(.08,.14,n)],1);sp0=rg.gamma(2.,1.3,n);v=np.stack([-sp0*rg.uniform(.6,1.3,n),rg.normal(0,.9,n),np.abs(rg.normal(.9,1.1,n))+.35*sp0*rg.random(n)],1)
cloud('powder25',c,v,np.where(rg.random(n)<.35,rg.uniform(42,60,n),rg.uniform(74,97,n))/30,1.6,rg.uniform(.5,1.1,n),rg.gamma(2.2,.0009,n)+.0008,mp_,CS,(-1,-1.2,0),True)
n=9000;c=np.stack([-rg.uniform(5.3,42,n),rg.uniform(-24,26,n),rg.uniform(-9,22,n)],1);v=np.stack([rg.normal(-.2,.3,n),rg.normal(-1.1,.4,n),-rg.uniform(.7,1.5,n)],1)
cloud('flakes25',c,v,0.,.002,0.,rg.uniform(.003,.0075,n),mp_,CS)

key(O['灯_台灯.001'].data,'energy',[(1,.0),(110,.0),(170,70.),(390,70.)]);key(O['灯_台灯.002'].data,'energy',[(1,0.),(110,0.),(170,45.),(390,45.)])
for n in('灯_台灯.003','灯_台灯.004'):key(O[n].data,'energy',[(1,0.),(110,0.),(170,14.),(390,14.)])
done=set()
for o in D.collections['灯_吊灯'].objects:
    if o.data not in done:done.add(o.data);key(o.data,'energy',[(1,0.),(110,0.),(170,4.),(390,4.)])
light('t06_屋里暖墙','AREA',(-3.3,.9,2.55),(-2.6,3.4,1.2),38.,1.2,.5,(1,.62,.30),[(1,0),(110,0),(170,1),(390,1)])
TB=Vector((-2.62,-1.46,0))
O['台灯.001'].location.x+=.55
mt,t,o=newmat('t06_桌');vein=noise(t,7.,detail=8);city.princ(t,o,Base_Color=mix(t,vein.step(.46,.62),(.55,.52,.47),(.30,.27,.24)),Roughness=.22)
def lathe(prof,mat,n=72):
    a=np.linspace(0,2*math.pi,n+1)[:-1];P=[(r*math.cos(q),r*math.sin(q),z) for r,z in prof for q in a];F=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(prof)-1) for j in range(n)];me=D.meshes.new('t06');me.from_pydata(P,[],F);me.shade_smooth();me.materials.append(mat);o=O.new('t06_桌',me);CO.objects.link(o);o.location=TB;return o
tab=[lathe([(.001,.75),(.262,.75),(.268,.747),(.270,.742),(.270,.728),(.262,.722),(.001,.722)],mt),lathe([(.001,.72),(.10,.718),(.05,.68),(.022,.60),(.03,.42),(.022,.25),(.04,.12),(.15,.05),(.17,.02),(.17,0)],D.materials['rm_旧黄铜'])]
for i,(x,y) in enumerate(((-.095,-.075),(.055,-.115),(-.02,.02),(.115,.045))):
    r_=CH.flute(s,seed=11+i);r_.location=TB+Vector((x,y,.75));tab+=[r_,*r_.children_recursive]
for o in tab:
    if o.type!='EMPTY' and not o.hide_render:key(o,'hide_render',[(1,True),(149,True),(150,False)],'CONSTANT')

K=[(1,(-1.4396,-3.0646,.8715),(-2.14,-2.85,.735),54),(9,(-1.450,-3.040,.895),(-2.42,-2.735,.85),52),(18,(-1.50,-2.97,.97),(-3.45,-2.36,1.08),47),(30,(-1.67,-2.84,1.09),(-4.2,-2.10,1.24),42),(43,(-2.05,-2.63,1.19),(-5.0,-2.03,1.35),36),(56,(-2.62,-2.38,1.25),(-6.0,-1.95,1.44),32),
 (69,(-3.32,-2.17,1.28),(-7.0,-1.80,1.50),30),(79,(-3.98,-2.09,1.28),(-8.0,-1.65,1.55),29)]
for f,p_,az,el,le in((88,(-4.72,-2.075,1.28),173.5,4.,28),(97,(-5.75,-2.12,1.33),172.5,4.6,28),(110,(-8.2,-2.55,1.58),170.5,5.2,28),(127,(-11.8,-3.5,2.05),168,5.6,28.5),(148,(-14.7,-4.55,2.5),165.5,5.8,29),(170,(-16.2,-5.05,2.75),164,6.4,29.5),(188,(-16.7,-5.4,2.85),163,9.0,30),(206,(-16.9,-5.6,2.92),162.5,10.4,30),(232,(-17.0,-5.75,2.95),161.5,9.4,30.5),
 (254,(-17.0,-5.85,2.95),159,7.4,32),(272,(-16.95,-5.9,2.90),148,3.2,34),(291,(-16.85,-5.9,2.82),121,-1.6,36),(309,(-16.7,-5.8,2.72),84,-4.2,40),(325,(-16.45,-5.6,2.60),50,-5.,46),(340,(-16.1,-5.35,2.48),26,-5.1,52),(354,(-15.65,-5.05,2.35),18.3,-4.9,55),(390,(-14.3,-4.3,2.05),15.6,-4.3,60)):
    a_,e_=math.radians(az),math.radians(el);K.append((f,p_,tuple(Vector(p_)+8*Vector((math.cos(a_)*math.cos(e_),math.sin(a_)*math.cos(e_),math.sin(e_)))),le))
FO=[(1,1.025),(8,1.3),(15,12.5),(30,13),(46,60),(86,300),(300,300),(326,40),(342,14.0),(354,13.6),(390,12.1)]
cam=Z.camera(K,fstop=2.8,focus=FO,shake=.85,seed=6,name='CAM2506');cam.data.clip_end=12000;key(cam.data,'dof.aperture_fstop',[(1,17.),(12,8.),(30,3.5),(90,2.8),(320,2.8),(342,4.),(390,4.)])
for c_ in Z.T._fc(cam.data):
    for k in c_.keyframe_points:k.interpolation='LINEAR'
s.view_settings.exposure=2.25;key(s,'view_settings.exposure',[(1,2.25),(80,2.25),(130,2.5),(390,2.5)])
look.wear(.6,skip=('t05','t06','LOOK','rm_墙','rm_天花','青白瓷','ext','烟','w28','blackphone','CH_','fw16','h_','runner','powder'))

for im in [i for i in D.images if i.name.startswith('ext_nye')]:D.images.remove(im)
for im in [i for i in D.images if i.name[-4:-3]=='.' and i.name[-3:].isdigit()]:
    q=D.images.get(im.name[:-4])
    if q and tuple(q.size)==tuple(im.size) and q.colorspace_settings.name==im.colorspace_settings.name:im.user_remap(q);D.images.remove(im)
Z.finish(cam)
