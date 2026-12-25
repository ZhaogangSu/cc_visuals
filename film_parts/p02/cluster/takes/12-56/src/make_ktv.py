
import bpy,bmesh,math,random,sys,os,numpy as np
from mathutils import Vector,Matrix
W_=os.path.dirname(os.path.abspath(__file__));RT=os.path.normpath(os.path.join(W_,'..','..','..'));D=bpy.data;T=W_+'/tex';OUT=RT+'/sets/ktv_p02.blend';FN=RT+'/fonts/NotoSansSC-Bold.otf';bpy.context.preferences.filepaths.save_version=0
for b in list(D.objects): D.objects.remove(b)
R=random.Random(12);COL=None
def col(n):
    global COL;COL=D.collections.new(n);bpy.context.scene.collection.children.link(COL)
IMG={}
def img(n,nc=False):
    if n not in IMG:
        i=D.images.load(f'{T}/{n}.png');i.name='ktv_'+n;i.pack();IMG[n]=i
        if nc:i.colorspace_settings.name='Non-Color'
    return IMG[n]
def mat(n,c=(.5,.5,.5),r=.5,m=0,em=0,ec=None,coat=0,tr=0,ior=1.5,bump=None,image=None,sheen=0,sss=0,rvar=0,cr=.1):
    x=D.materials.new('ktv_'+n);x.use_nodes=True;nt=x.node_tree;p=nt.nodes['Principled BSDF'];I=p.inputs;N=nt.nodes.new;L=nt.links.new
    I['Base Color'].default_value=(*c,1);I['Roughness'].default_value=r;I['Metallic'].default_value=m;I['IOR'].default_value=ior;I['Coat Weight'].default_value=coat;I['Coat Roughness'].default_value=cr;I['Transmission Weight'].default_value=tr;I['Sheen Weight'].default_value=sheen
    if sss:I['Subsurface Weight'].default_value=sss;I['Subsurface Scale'].default_value=.01
    if em:I['Emission Color'].default_value=(*(ec or c),1);I['Emission Strength'].default_value=em
    if image:
        t=N('ShaderNodeTexImage');t.image=image;L(t.outputs[0],I['Base Color'])
    if bump or rvar:
        tc=N('ShaderNodeTexCoord')
        if rvar:
            q=N('ShaderNodeTexNoise');q.inputs['Scale'].default_value=9;q.inputs['Detail'].default_value=6;L(tc.outputs['Object'],q.inputs[0]);mr=N('ShaderNodeMapRange');mr.inputs[3].default_value=max(.02,r-rvar);mr.inputs[4].default_value=r+rvar;mr.inputs[1].default_value=.35;mr.inputs[2].default_value=.65;L(q.outputs[0],mr.inputs[0]);L(mr.outputs[0],I['Roughness'])
        if bump:
            kind,sc,st,di=bump
            q=N('ShaderNodeTexVoronoi' if kind=='v' else 'ShaderNodeTexNoise');q.inputs['Scale'].default_value=sc
            if kind=='n':q.inputs['Detail'].default_value=5
            else:q.feature='DISTANCE_TO_EDGE'
            L(tc.outputs['Object'],q.inputs[0]);b=N('ShaderNodeBump');b.inputs['Strength'].default_value=st;b.inputs['Distance'].default_value=di;L(q.outputs[0],b.inputs['Height']);L(b.outputs[0],I['Normal'])
    return x
def pbr(m,t,sc,dif=None,tint=(1,1,1),ns=1.,rlo=0.,rhi=1.):
    """render script"""
    nt=m.node_tree;N=nt.nodes.new;L=nt.links.new;p=nt.nodes['Principled BSDF'];tc=N('ShaderNodeTexCoord');mp=N('ShaderNodeMapping');mp.inputs['Scale'].default_value=(sc,)*3;L(tc.outputs['Object'],mp.inputs[0])
    def T_(k,nc=True):
        q=N('ShaderNodeTexImage');nm=f'{t}_{k}';i=D.images.get(nm)
        if not i:i=D.images.load(f'{W_}/ph/tx/{t}_{k}.jpg');i.name=nm;i.pack()
        if nc:i.colorspace_settings.name='Non-Color'
        q.image=i;q.projection='BOX';q.projection_blend=.25;L(mp.outputs[0],q.inputs[0]);return q.outputs[0]
    nm_=N('ShaderNodeNormalMap');nm_.inputs['Strength'].default_value=ns;L(T_('nor_gl'),nm_.inputs['Color'])
    for l in list(p.inputs['Normal'].links):nt.links.remove(l)
    L(nm_.outputs[0],p.inputs['Normal']);mr=N('ShaderNodeMapRange');mr.inputs[3].default_value=rlo;mr.inputs[4].default_value=rhi;L(T_('rough'),mr.inputs[0])
    for l in list(p.inputs['Roughness'].links):nt.links.remove(l)
    L(mr.outputs[0],p.inputs['Roughness'])
    if dif:
        bw=N('ShaderNodeRGBToBW');L(T_('diffuse',False),bw.inputs[0]);g=N('ShaderNodeMapRange');g.clamp=False;g.inputs[1].default_value=0;g.inputs[2].default_value=dif;L(bw.outputs[0],g.inputs[0]);x=N('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=1
        if p.inputs['Base Color'].is_linked:L(p.inputs['Base Color'].links[0].from_socket,x.inputs[6])
        else:x.inputs[6].default_value=p.inputs['Base Color'].default_value
        L(g.outputs[0],x.inputs[7]);L(x.outputs[2],p.inputs['Base Color'])
def obj(n,me,m=None,loc=(0,0,0),rot=(0,0,0),par=None,smooth=False):
    o=D.objects.new('ktv_'+n,me);COL.objects.link(o);o.location=loc;o.rotation_euler=rot;o.parent=par
    for k in (m if isinstance(m,(list,tuple)) else [m] if m else []): me.materials.append(k)
    if smooth: me.shade_smooth()
    return o
def box(n,s,m,loc=(0,0,0),rot=(0,0,0),bev=.004,seg=3,par=None):
    b=bmesh.new();bmesh.ops.create_cube(b,size=1);bmesh.ops.scale(b,verts=b.verts,vec=s)
    if bev:bmesh.ops.bevel(b,geom=b.edges[:],offset=bev,segments=seg,affect='EDGES',profile=.5)
    me=D.meshes.new(n);b.to_mesh(me);b.free();o=obj(n,me,m,loc,rot,par)
    if bev: me.shade_smooth();me.set_sharp_from_angle(angle=math.radians(50))
    return o
def slab(n,w,h,t,rc,re,m,loc=(0,0,0),par=None,z0=0.,seg=10,dome=0.):
    """render script"""
    ring=[]
    for cx,cy,a0 in((w/2-rc,h/2-rc,0),(-w/2+rc,h/2-rc,90),(-w/2+rc,-h/2+rc,180),(w/2-rc,-h/2+rc,270)):
        for i in range(seg+1):
            a=math.radians(a0+90*i/seg);ring.append((cx,cy,math.cos(a),math.sin(a)))
    k=len(ring);L_=[];st=5
    for i in range(st+1):a=math.pi/2*i/st;L_.append((rc-re+re*math.sin(a),z0+re-re*math.cos(a)))
    for i in range(st+1):a=math.pi/2*i/st;L_.append((rc-re+re*math.cos(a),z0+t-re+re*math.sin(a)))
    V=[(cx+c*q,cy+s_*q,z) for q,z in L_ for cx,cy,c,s_ in ring];F=[(j*k+i,j*k+(i+1)%k,(j+1)*k+(i+1)%k,(j+1)*k+i) for j in range(len(L_)-1) for i in range(k)]
    F.append(tuple(range(k-1,-1,-1)));F.append(tuple((len(L_)-1)*k+i for i in range(k)));me=D.meshes.new(n);me.from_pydata(V,[],F);u=me.uv_layers.new()
    for l in me.loops:v=me.vertices[l.vertex_index].co;u.data[l.index].uv=(v.x/w+.5,v.y/h+.5)
    o=obj(n,me,m,loc,(0,0,0),par);me.shade_smooth();me.set_sharp_from_angle(angle=math.radians(40));return o
def lathe(n,prof,m,loc=(0,0,0),rot=(0,0,0),seg=40,par=None,ang=2*math.pi,a0=0,uv=False,sharp=40):
    V=[];F=[];k=len(prof);full=abs(ang-2*math.pi)<1e-6;c=seg if full else seg+1
    for i in range(c):
        a=a0+ang*i/seg
        for r,z in prof:V.append((r*math.cos(a),r*math.sin(a),z))
    for i in range(seg):
        for j in range(k-1):
            i2=(i+1)%c;F.append((i*k+j,i2*k+j,i2*k+j+1,i*k+j+1))
    me=D.meshes.new(n);me.from_pydata(V,[],F)
    if uv:
        u=me.uv_layers.new();z0=prof[0][1];z1=prof[-1][1]
        for p in me.polygons:
            i=p.index//(k-1);j=p.index%(k-1)
            for li,(ii,jj) in zip(p.loop_indices,((i,j),(i+1,j),(i+1,j+1),(i,j+1))):u.data[li].uv=(ii/seg,(prof[jj][1]-z0)/(z1-z0))
    o=obj(n,me,m,loc,rot,par,True);me.set_sharp_from_angle(angle=math.radians(sharp))
    if not uv:
        b=bmesh.new();b.from_mesh(me);bmesh.ops.remove_doubles(b,verts=b.verts,dist=1e-6);bmesh.ops.recalc_face_normals(b,faces=b.faces);b.to_mesh(me);b.free()
    return o
def grid(n,w,h,nx,ny,fz,m,loc,rot=(0,0,0),par=None,uv=True):
    x=np.linspace(-w/2,w/2,nx);y=np.linspace(-h/2,h/2,ny);X,Y=np.meshgrid(x,y);Z=fz(X,Y)
    V=np.stack([X,Y,Z],-1).reshape(-1,3);i=np.arange((ny-1)*nx).reshape(ny-1,nx)[:,:-1].ravel();F=np.stack([i,i+1,i+nx+1,i+nx],1)
    me=D.meshes.new(n);me.from_pydata(V.tolist(),[],F.tolist())
    u=me.uv_layers.new();lv=np.zeros(len(me.loops),int);me.loops.foreach_get('vertex_index',lv);UV=np.stack([(X/w+.5).ravel(),(Y/h+.5).ravel()],1)[lv];u.data.foreach_set('uv',UV.astype('f').ravel())
    return obj(n,me,m,loc,rot,par,True)
def tube(n,pts,r,m,par=None,cyc=False,res=6,bez=True):
    c=D.curves.new(n,'CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=3;c.resolution_u=res;s=c.splines.new('BEZIER' if bez else 'POLY')
    if bez:
        s.bezier_points.add(len(pts)-1)
        for p,q in zip(s.bezier_points,pts):p.co=q;p.handle_left_type=p.handle_right_type='AUTO'
    else:
        s.points.add(len(pts)-1)
        for p,q in zip(s.points,pts):p.co=(*q,1)
    s.use_cyclic_u=cyc;c.materials.append(m);o=D.objects.new('ktv_'+n,c);COL.objects.link(o);o.parent=par;return o
def text(n,s,size,m,loc,rot,par=None,ext=.0012,bev=.0003,align='LEFT',fn=FN):
    c=D.curves.new(n,'FONT');c.font=D.fonts.load(fn,check_existing=True);c.body=s;c.size=size;c.extrude=ext;c.bevel_depth=bev;c.align_x=align;c.resolution_u=4
    o=D.objects.new(n,c);bpy.context.scene.collection.objects.link(o);bpy.context.view_layer.update();me=D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));D.objects.remove(o);me.materials.clear();return obj(n,me,m,loc,rot,par)
def light(n,kind,e,c,loc,rot=(0,0,0),size=.3,sy=None):
    l=D.lights.new('ktv_'+n,kind);l.energy=e;l.color=c;o=D.objects.new('ktv_'+n,l);COL.objects.link(o);o.location=loc;o.rotation_euler=rot
    if kind=='AREA':l.size=size;l.shape='RECTANGLE' if sy else 'SQUARE';l.size_y=sy or size
    else:l.shadow_soft_size=size
    return o
DX,DY=-.35,1.27;FL=-.47;CE=2.12;X0,X1=-2.75,2.75;YB,YT=1.92,-2.75

col('KTV')
wall=mat('软包',(.24,.10,.034),.55,sheen=.5,bump=('n',160,.25,.002));pbr(wall,'velour_velvet',1.4,.10,ns=1.2,rlo=.45,rhi=1.);gold=mat('金边',(.85,.55,.2),.25,1,rvar=.08);dark=mat('深木',(.055,.018,.01),.3,coat=.6,rvar=.1);ceil=mat('顶',(.05,.02,.028),.35)
def tuft(s=.30,d=.028): return lambda X,Y:d*np.sqrt(np.abs(np.sin(math.pi*(X+Y)/s)*np.sin(math.pi*(X-Y)/s)))
hz=1.75;zc=FL+.55+hz/2
for n,w,loc,rot in(('后墙',5.5,(0,YB,zc),(math.pi/2,0,0)),('前墙',5.5,(0,YT,zc),(math.pi/2,0,math.pi)),('左墙',YB-YT,(X0,(YB+YT)/2,zc),(math.pi/2,0,math.pi/2)),('右墙',YB-YT,(X1,(YB+YT)/2,zc),(math.pi/2,0,-math.pi/2))):
    grid(n,w,hz,int(w/.022),int(hz/.022),tuft(),wall,loc,rot)
    q=Matrix.Rotation(rot[2],3,'Z')
    for z,h,mm in((FL+.275,.55,dark),(FL+.56,.03,gold),(FL+.55+hz+.13,.29,dark),(FL+.55+hz,.03,gold)): box(n+'腰线',(w,.05,h),mm,Vector((loc[0],loc[1],z))+q@Vector((0,.01,0)),(0,0,rot[2]),.003,1)
b=bmesh.new()
for sx,sy,off in((0,0,0),):
    pass
bv=bmesh.new();s=.30
for i in range(-9,10):
    for j in range(0,7):
        x=i*s/2;y=-hz/2+j*s*1.0+(s/2 if i%2 else 0)
        for (yy,sg) in((YB-.004,-1),(YT+.004,1)):
            if abs(y)<hz/2-.03:bmesh.ops.create_icosphere(bv,subdivisions=1,radius=.012,matrix=Matrix.Translation((x,yy,zc+y)))
me=D.meshes.new('扣');bv.to_mesh(me);bv.free();obj('扣',me,gold,smooth=True)
cp=mat('地毯',r=.95,image=img('carpet'),sheen=.3,bump=('n',500,.5,.004));pbr(cp,'dirty_carpet',1.2,.09,ns=1.3);g=grid('地毯',5.5,YB-YT,2,2,lambda X,Y:X*0,cp,(0,(YB+YT)/2,FL))
for l in g.data.uv_layers[0].data:l.uv=(l.uv[0]*4,l.uv[1]*3.4)
box('天花',(5.5,YB-YT,.05),ceil,(0,(YB+YT)/2,CE+.02),bev=0)
mir=mat('茶镜',(.55,.36,.22),.06,1)
for i in range(5):box('顶镜',(.5,.5,.012),mir,(-1.7+.85*i,.95,CE-.012),(0,0,math.pi/4),.004,1);box('顶镜',(.5,.5,.012),mir,(-1.7+.85*i,-1.7,CE-.012),(0,0,math.pi/4),.004,1)
star=mat('星灯',(1,.8,.5),em=5,ec=(1,.72,.38));b=bmesh.new()
for i in range(130):
    p=(R.uniform(-2.6,2.6),R.uniform(YT+.1,YB-.1),CE-.012);bmesh.ops.create_icosphere(b,subdivisions=1,radius=R.choice((.004,.005,.008)),matrix=Matrix.Translation(p))
me=D.meshes.new('星');b.to_mesh(me);b.free();obj('星灯',me,star)
npk=mat('霓虹粉',(1,.1,.4),em=2.6,ec=(1,.08,.36));nbl=mat('霓虹蓝',(.1,.3,1),em=1.8,ec=(.08,.28,1))
for r,z,mm in((.10,CE-.09,npk),(.20,CE-.05,nbl)):
    a,b_,c,d=X0+r,X1-r,YT+r,YB-r;tube('霓虹',[(a,c,z),(b_,c,z),(b_,d,z),(a,d,z)],.0075,mm,cyc=True,bez=False)

ballm=mat('镜球',(.90,.86,.80),.09,1);grout=mat('镜缝',(.02,.018,.016),.6);gl1=mat('镜片亮',(1,.7,.35),.2,em=5,ec=(1,.66,.28));gl2=mat('镜片粉',(1,.3,.5),.2,em=2.2,ec=(1,.22,.42))
BX,BY,BZ=-.30,.95,1.40;me=D.meshes.new('镜球');b=bmesh.new();BR=.165;rows=20
bmesh.ops.create_uvsphere(b,u_segments=40,v_segments=24,radius=BR*.975)
for i in range(rows):
    th=math.pi*(i+.5)/rows;m_=max(4,round(2*rows*math.sin(th)))
    for j in range(m_):
        n_=Vector((math.sin(th)*math.cos(2*math.pi*j/m_),math.sin(th)*math.sin(2*math.pi*j/m_),math.cos(th)));q=(n_+Vector([R.uniform(-.05,.05) for _ in range(3)])).to_track_quat('Z','Y');h_=BR*math.pi/rows/2*.90
        e1=n_.cross(Vector((0,0,1))).normalized();e2=n_.cross(e1);t1=(q@Vector((0,0,1)));c_=n_*BR
        vs=[]
        for u_,v_ in((-1,-1),(1,-1),(1,1),(-1,1)):
            d_=e1*u_*h_+e2*v_*h_;vs.append(b.verts.new(c_+d_-n_*d_.dot(t1)))
        f=b.faces.new(vs);x_=R.random();f.material_index=2 if x_<.07 else 3 if x_<.10 else 1
for f in b.faces:f.smooth=False
b.to_mesh(me);b.free();bl=obj('镜球',me,[grout,ballm,gl1,gl2],(BX,BY,BZ));bl.visible_shadow=False
lathe('球杆',[(.006,0),(.006,CE-BZ-.15)],gold,(BX,BY,BZ+.15),seg=10);lathe('球座',[(0,.0),(.06,0),(.06,.05),(0,.05)],gold,(BX,BY,CE-.05),seg=24)
l=light('光斑','POINT',430,(1,.70,.30),(BX,BY,BZ),size=.006);lt=l.data;lt.use_nodes=True;nt=lt.node_tree;em=next(n for n in nt.nodes if n.type=='EMISSION');N=nt.nodes.new;L=nt.links.new
tc=N('ShaderNodeTexCoord');ro=N('ShaderNodeVectorRotate');ro.name='转';ro.rotation_type='Z_AXIS';v=N('ShaderNodeTexVoronoi');v.inputs['Scale'].default_value=4.7;v.inputs['Randomness'].default_value=.5;L(tc.outputs['Normal'],ro.inputs['Vector']);vs_=N('ShaderNodeVectorMath');vs_.operation='MULTIPLY';vs_.inputs[1].default_value=(1.25,1.25,.50);L(ro.outputs[0],vs_.inputs[0]);L(vs_.outputs[0],v.inputs['Vector'])
mr=N('ShaderNodeMapRange');mr.interpolation_type='SMOOTHSTEP';mr.inputs[1].default_value=.150;mr.inputs[2].default_value=.035;mr.inputs[3].default_value=.012;mr.inputs[4].default_value=1;L(v.outputs['Distance'],mr.inputs[0]);L(mr.outputs[0],em.inputs['Strength'])
hs=N('ShaderNodeValToRGB');hs.color_ramp.elements[0].color=(1,.62,.22,1);hs.color_ramp.elements[1].color=(1,.85,.5,1);e=hs.color_ramp.elements.new(.8);e.color=(1,.30,.30,1);sp=N('ShaderNodeSeparateColor');L(v.outputs['Color'],sp.inputs[0]);L(sp.outputs[0],hs.inputs[0]);L(hs.outputs[0],em.inputs['Color'])
light('暖顶灯','AREA',2.0,(1,.62,.32),(-.2,.3,2.05),size=1.6);light('沙发侧灯','SPOT',16,(1,.62,.32),(-1.9,1.40,.95),size=.03)
light('桌面灯','SPOT',6,(1,.74,.45),(-.9,-.9,2.0),size=.05);o=D.objects['ktv_桌面灯'];o.rotation_euler=(Vector((-.1,0,0))-o.location).to_track_quat('-Z','Y').to_euler();o.data.spot_size=math.radians(62);o.data.spot_blend=.9
o=D.objects['ktv_沙发侧灯'];o.rotation_euler=(Vector((DX,1.25,0))-o.location).to_track_quat('-Z','Y').to_euler();o.data.spot_size=math.radians(50);o.data.spot_blend=.8

lea=mat('人造革',(.085,.014,.011),.44,coat=.06,bump=('v',210,.22,.0012),rvar=.13);pip=mat('滚边',(.12,.01,.01),.4)
nt=lea.node_tree;N=nt.nodes.new;L=nt.links.new;pb=nt.nodes['Principled BSDF'];tc=N('ShaderNodeTexCoord');wn=N('ShaderNodeTexNoise');wn.inputs['Scale'].default_value=14;wn.inputs['Detail'].default_value=3;L(tc.outputs['Object'],wn.inputs[0]);ad=N('ShaderNodeMix');ad.data_type='RGBA';ad.blend_type='LINEAR_LIGHT';ad.inputs[0].default_value=.03;L(tc.outputs['Object'],ad.inputs[6]);L(wn.outputs['Color'],ad.inputs[7])
vo=N('ShaderNodeTexVoronoi');vo.feature='DISTANCE_TO_EDGE';vo.inputs['Scale'].default_value=95;L(ad.outputs[2],vo.inputs['Vector']);mk=N('ShaderNodeTexNoise');mk.inputs['Scale'].default_value=3.6;mk.inputs['Detail'].default_value=5;L(tc.outputs['Object'],mk.inputs[0]);m1=N('ShaderNodeMapRange');m1.inputs[1].default_value=.54;m1.inputs[2].default_value=.74;m1.inputs[3].default_value=0;m1.inputs[4].default_value=.075;L(mk.outputs[0],m1.inputs[0]);lt_=N('ShaderNodeMath');lt_.operation='LESS_THAN';L(vo.outputs[0],lt_.inputs[0]);L(m1.outputs[0],lt_.inputs[1])
gr_=N('ShaderNodeMix');gr_.data_type='RGBA';gr_.inputs[6].default_value=(.10,.015,.012,1);gr_.inputs[7].default_value=(.050,.012,.010,1);L(mk.outputs[0],gr_.inputs[0]);cm=N('ShaderNodeMix');cm.data_type='RGBA';cm.inputs[7].default_value=(.17,.085,.055,1);L(lt_.outputs[0],cm.inputs[0]);L(gr_.outputs[2],cm.inputs[6]);L(cm.outputs[2],pb.inputs['Base Color'])
pbr(lea,'leather_red_02',2.6,None,ns=.9,rlo=.16,rhi=.95)
DX,DY=-.35,1.27
def seat(cx,cy):
    def f(X,Y):
        w,h=X.max(),Y.max();e=np.minimum(w-np.abs(X),h-np.abs(Y));z=.055*(1-np.exp(-e/.05));z+=.004*np.sin(X*9+cx*3)*np.cos(Y*7)
        x=X+cx-DX;y=Y+cy-DY;r=np.hypot(x/1.12,y);a=np.arctan2(y,x)
        g=np.exp(-((x-.058)/.082)**2-((y+.01)/.115)**2)+np.exp(-((x+.058)/.082)**2-((y+.01)/.115)**2);z-=.104*1.15*np.tanh(g/1.15)
        z+=.015*np.exp(-((r-.245)/.055)**2)*(.7+.3*np.sin(a*2+1))
        w1=np.sin(a*11+2.2*np.sin(a*2+.6)+1.3*np.sin(a*5+2));w2=np.clip(np.sin(a*3+.8)+.5*np.sin(a*7),0,1.3);z-=.0115*np.maximum(w1,0)**3*w2*np.exp(-((r-.225)/.085)**2);w3=np.sin(a*19+3*np.sin(a*3+1)+9*r);z-=.0042*np.maximum(w3,0)**4*np.clip(np.sin(a*5+2.1)+.6,0,1.2)*np.exp(-((r-.20)/.060)**2)
        z+=.0018*np.sin(x*70+6*np.sin(y*14))*np.exp(-(r/.16)**2)
        return z
    return f
SW=1.12;ZS=-.08
for i in(-1,0,1):
    cx=i*SW-.35+.02;cy=1.245;grid(f'坐垫{i}',SW-.012,.66,460 if i==0 else 230,272 if i==0 else 136,seat(cx,cy),lea,(cx,cy,ZS))
    box('坐垫身',(SW-.012,.66,.13),lea,(cx,cy,ZS-.066),bev=.006)
    tube('滚边',[(cx-SW/2+.012,cy-.326,ZS+.004),(cx+SW/2-.012,cy-.326,ZS+.004)],.006,pip,bez=False)
    def back(X,Y):
        w,h=X.max(),Y.max();e=np.minimum(w-np.abs(X),h-np.abs(Y));z=.10*(1-np.exp(-e/.06));
        for bx in(-.33,0,.33):
            for by in(-.1,.14):
                r=np.hypot(X-bx,Y-by);z-=.05*np.exp(-(r/.035)**1.2);z-=.012*np.exp(-r/.12)*np.abs(np.cos(3*np.arctan2(Y-by,X-bx)))
        return z
    grid(f'靠背{i}',SW-.012,.58,150,80,back,lea,(cx,1.66,ZS+.28),(math.radians(102)-math.pi/60,0,0)).rotation_euler=(math.radians(80),0,0)
    box('靠背身',(SW-.012,.16,.62),lea,(cx,1.76,ZS+.22),(math.radians(-10),0,0),.03)
box('沙发底',(3*SW,.7,.24),dark,(-.33,1.27,FL+.13),bev=.01)
for s in(-1,1):box('扶手',(.2,.8,.56),lea,(-.33+s*(1.5*SW+.1),1.28,FL+.30),bev=.05,seg=5)
cal=mat('挂历',r=.45,image=img('cal'),coat=.15);grid('挂历',.50,.732,30,40,lambda X,Y:.010*np.exp(-(Y+.366)/.10)*(1+np.sin(X*7))+.003,cal,(-1.02,YB-.045,.83),(math.pi/2,0,0));box('挂历夹',(.50,.012,.022),gold,(-1.02,YB-.048,.83+.366),bev=.002,seg=1)
light('挂历灯','SPOT',7,(1,.84,.62),(-1.0,.95,1.95),size=.04);o=D.objects['ktv_挂历灯'];o.rotation_euler=(Vector((-1.02,YB,.92))-o.location).to_track_quat('-Z','Y').to_euler();o.data.spot_size=math.radians(42);o.data.spot_blend=.7

box('电视柜',(1.25,.55,1.08),dark,(0,YT+.42,FL+.54),bev=.008);TY=YT+.70;TZ=.98
for k in range(3):box('柜格',(1.1,.02,.02),gold,(0,TY,FL+.22+k*.32),bev=.002,seg=1)
blk=mat('机黑',(.022,.022,.025),.38,rvar=.08,bump=('n',900,.12,.0005));gry=mat('机灰',(.16,.16,.17),.42);scr=mat('屏',(.01,.01,.01),.08)
nt=scr.node_tree;p=nt.nodes['Principled BSDF'];ti=nt.nodes.new('ShaderNodeTexImage');ti.image=img('tv');ti.name='风景';uv=nt.nodes.new('ShaderNodeTexCoord');mp=nt.nodes.new('ShaderNodeMapping');mp.name='摇';mp.inputs['Scale'].default_value=(.86,.86,1);mp.inputs['Location'].default_value=(.02,.07,0);nt.links.new(uv.outputs['UV'],mp.inputs[0]);nt.links.new(mp.outputs[0],ti.inputs[0])
wv=nt.nodes.new('ShaderNodeTexWave');wv.bands_direction='Y';wv.inputs['Scale'].default_value=62;nt.links.new(uv.outputs['UV'],wv.inputs[0]);mr=nt.nodes.new('ShaderNodeMapRange');mr.inputs[3].default_value=.72;mr.inputs[4].default_value=1.1;nt.links.new(wv.outputs[1],mr.inputs[0]);mm=nt.nodes.new('ShaderNodeMath');mm.operation='MULTIPLY';br=nt.nodes.new('ShaderNodeValue');br.name='亮';br.outputs[0].default_value=.6;nt.links.new(mr.outputs[0],mm.inputs[0]);nt.links.new(br.outputs[0],mm.inputs[1]);nt.links.new(mm.outputs[0],p.inputs['Emission Strength'])
mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.name='白闪';mx.inputs[0].default_value=0;mx.inputs[7].default_value=(1,1,1,1);nt.links.new(ti.outputs[0],mx.inputs[6]);nt.links.new(mx.outputs[2],p.inputs['Emission Color'])
sw,sh=.60,.45;w2,h2=.80,.62
TS_=1.6;bpy.ops.import_scene.gltf(filepath=W_+'/ph/tv/tv.gltf');tvo=[o for o in bpy.context.selected_objects if o.type=='MESH'][0]
for c_ in list(tvo.users_collection):c_.objects.unlink(tvo)
bpy.context.scene.collection.objects.link(tvo);bpy.context.view_layer.update();dg_=bpy.context.evaluated_depsgraph_get();ev=tvo.evaluated_get(dg_)
nx,ny=48,36;V=[];U=[]
for j_ in range(ny):
    for i_ in range(nx):
        u_,v_=i_/(nx-1),j_/(ny-1);x_=-.1605+.321*u_;z_=.1545+.226*v_;ok,l_,*_r=ev.ray_cast(Vector((x_,-1,z_)),Vector((0,1,0)));V.append((x_,(l_.y if ok else -.1)-.0010,z_));U.append((u_,v_))
F=[(j_*nx+i_,j_*nx+i_+1,(j_+1)*nx+i_+1,(j_+1)*nx+i_) for j_ in range(ny-1) for i_ in range(nx-1)]
me=D.meshes.new('电视屏');me.from_pydata(V,[],F);uv_=me.uv_layers.new()
for l_ in me.loops:uv_.data[l_.index].uv=U[l_.vertex_index]
BZ_=FL+1.08;scr_o=obj('电视屏',me,scr,(0,TY-.18,BZ_),(0,0,math.pi),smooth=True);scr_o.scale=(TS_,)*3
bpy.context.scene.collection.objects.unlink(tvo);COL.objects.link(tvo);tvo.name='ktv_电视机';tvo.location=(0,TY-.18,BZ_);tvo.rotation_mode='XYZ';tvo.rotation_euler=(0,0,math.pi);tvo.scale=(TS_,)*3
for i_ in D.images:
    if i_.source=='FILE' and not i_.packed_file:i_.pack()
gry=mat('机灰',(.16,.16,.17),.42)if not D.materials.get('ktv_机灰') else D.materials['ktv_机灰'];TZ=BZ_+.43
dot=mat('圆点',(1,.95,.7),em=5,ec=(1,.93,.62));doff=mat('圆点暗',(.4,.6,1),em=2.2,ec=(.35,.6,1))
for k in range(4):
    lathe(f'点{k}',[(0,.0),(.0115,0),(.0115,.0015),(0,.0015)],dot,(.10-.044*k,TY+.0245,TZ-.125),(-math.pi/2,0,0),seg=24)
grn=mat('绿字',(.1,1,.5),em=6,ec=(.1,1,.45))
for k in range(2):
    z=FL+.30+k*.32;box('功放',(.44,.32,.13),blk,(-.22,TY-.12,z),bev=.006);text('绿数',('18:88','08')[k],.045,grn,(-.10,TY+.043,z-.012),(math.pi/2,0,math.pi),ext=.0003,bev=0)
    for q in range(4):lathe('旋钮',[(0,0),(.017,0),(.015,.018),(0,.018)],gry,(-.24-.05*q,TY+.04,z),(-math.pi/2,0,0),seg=24)
cone=mat('纸盆',(.03,.03,.03),.7)
for s in(-1,1):
    box('音箱',(.42,.38,.98),blk,(s*1.12,YT+.36,FL+.49),(0,0,s*.18),.012)
    q=Matrix.Rotation(s*.18,3,'Z')
    for z,r in((FL+.28,.155),(FL+.66,.09)):
        c=Vector((s*1.12,YT+.36,z))+q@Vector((0,.192,0));lathe('喇叭',[(r+.015,0),(r+.012,.008),(r,.008),(r*.9,-.002),(r*.35,-.05),(r*.33,-.035),(0,-.02)],[cone],c,(-math.pi/2,0,s*.18),seg=48);lathe('喇叭圈',[(r+.02,0),(r+.018,.011),(r+.004,.011),(r,.002)],gry,c,(-math.pi/2,0,s*.18),seg=48)
light('电视光','AREA',85,(.86,.76,.84),(0,TY+.08,TZ),(math.pi/2,0,0),.24,.4).visible_camera=False;D.objects['ktv_电视光'].visible_volume_scatter=False;D.objects['ktv_电视光'].data.specular_factor=.45

chrome=mat('镀铬',(.8,.8,.82),.24,1,rvar=.06);mesh=mat('网头',(.62,.60,.56),.30,1);MX,MY=.20,-.62
cone_dk=mat('网里海绵',(.012,.012,.013),.95)
def mic(par=None,loc=(0,0,0),rot=(0,0,0)):
    e=D.objects.new('ktv_话筒',None);COL.objects.link(e);e.location=loc;e.rotation_euler=rot;e.parent=par
    lathe('话筒身',[(0,0),(.011,0),(.0125,.01),(.0135,.06),(.0185,.145),(.021,.155),(.0225,.165)],blk,par=e);lathe('话筒圈',[(.0225,.163),(.0262,.166),(.0268,.172),(.0262,.178),(.0245,.18)],chrome,par=e)
    lathe('网头',[(.0245,.178)]+[(.0262*math.cos(a),.196+.0262*math.sin(a)) for a in np.linspace(-.45,math.pi/2,14)],cone_dk,par=e)
    b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=5,radius=.0272);bmesh.ops.delete(b,geom=[v for v in b.verts if v.co.z<-.016],context='VERTS');me=D.meshes.new('立麦网');b.to_mesh(me);b.free();o=obj('钢网',me,mesh,(0,0,.196),par=e);w_=o.modifiers.new('w','WIREFRAME');w_.thickness=.00055;w_.use_even_offset=False
    box('开关',(.008,.004,.016),gry,(0,-.0165,.10),par=e,bev=.001);return e
lathe('架座',[(0,0),(.135,0),(.135,.012),(.11,.024),(.02,.03),(.012,.05),(0,.05)],blk,(MX,MY,FL));lathe('架杆',[(.0105,0),(.0105,.75),(.0135,.751),(.0135,.80),(.0075,.80),(.0075,1.17)],chrome,(MX,MY,FL+.03),seg=20)
mc=mic(loc=(MX,MY-.02,FL+1.17),rot=(math.radians(-38),0,math.radians(-12)));mc.name='ktv_立麦'
d=mc.matrix_basis@Vector((0,0,0));tube('话筒线',[d,d+Vector((0,-.05,-.05)),(MX+.03,MY-.07,.62),(MX-.02,MY-.03,.25),(MX+.03,MY+.03,-.1),(MX+.02,MY+.04,FL+.02),(MX+.3,MY-.1,FL+.006),(MX+.1,MY-.45,FL+.006),(-.1,YT+.6,FL+.006)],.0032,blk,res=10)

glass=mat('绿玻璃',(.10,.42,.13),.02,tr=1,ior=1.45);clr=mat('杯玻璃',(.96,.98,.97),.01,tr=1,ior=1.45);beer=mat('啤酒',(1,.62,.12),.02,tr=.9,ior=1.33);foam=mat('泡沫',(.95,.90,.78),.7,sss=.3);lab=mat('酒标',r=.42,image=img('beer'));red=mat('颈标',(.55,.03,.03),.3,.4)
def bottle(x,y,a,dz=0):
    e=D.objects.new('ktv_瓶',None);COL.objects.link(e);e.location=(x,y,.0012);e.rotation_euler.z=a
    lathe('瓶身',[(0,.004),(.030,0),(.0365,.006),(.0372,.02),(.0372,.17),(.034,.192),(.022,.218),(.0155,.24),(.0135,.275),(.0152,.279),(.0152,.289),(.012,.291),(.0105,.289),(.0105,.24),(.019,.215),(.031,.19),(.034,.168),(.034,.012),(0,.010)],glass,par=e,seg=48)
    lathe('酒标',[(.0376,.055),(.0376,.125)],lab,par=e,ang=math.radians(172),a0=math.radians(-86),uv=True,seg=40);lathe('颈标',[(.0163,.236),(.0142,.270)],red,par=e,seg=32)
    if dz: lathe('瓶中酒',[(0,.012),(.0335,.014),(.0335,min(dz,.165)),(0,min(dz,.165))],beer,par=e,seg=36)
    return e

for x,y,a,dz in((.02,.10,-1.9,.15),(.16,.22,-1.6,0),(.24,.02,-1.3,.09),(.40,.16,-1.8,.165),(.34,-.16,1.4,0),(-.12,-.16,-2.1,.12),(.62,-.05,-1.2,0)):bottle(x,y,a,dz)
def cup(x,y,fill):
    lathe('杯',[(0,0),(.026,0),(.027,.004),(.033,.095),(.0316,.0955),(.0255,.010),(0,.010)],clr,(x,y,.0012),seg=40)
    if fill: lathe('杯中酒',[(0,.0105),(.0253,.0105),(.0253+.006*fill,.0105+.082*fill),(0,.0105+.082*fill)],beer,(x,y,.0012),seg=36);lathe('沫',[(0,.0105+.082*fill),(.0254+.006*fill,.0105+.082*fill),(.0254+.006*fill+.0006,.018+.082*fill),(.02,.022+.082*fill),(0,.021+.082*fill)],foam,(x,y,.0012),seg=30)
for c in((-.05,.24,.7),(.28,.33,.85),(.52,.30,.35),(.10,-.30,.6),(-.30,-.10,0),(.80,.18,.5)):cup(*c)
wm=mat('西瓜',(.8,.05,.04),.22,coat=.5);nt=wm.node_tree;N=nt.nodes.new;L=nt.links.new;p=nt.nodes['Principled BSDF'];tc=N('ShaderNodeTexCoord');mp=N('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1,0,1);ln=N('ShaderNodeVectorMath');ln.operation='LENGTH';L(tc.outputs['Object'],mp.inputs[0]);L(mp.outputs[0],ln.inputs[0]);cr=N('ShaderNodeValToRGB');E=cr.color_ramp.elements;E[0].color=(.86,.05,.035,1);E[0].position=.55;E[1].color=(.02,.12,.02,1);E[1].position=.985
for q,c in((.80,(.80,.10,.07,1)),(.88,(.85,.62,.42,1)),(.935,(.62,.80,.42,1)),(.965,(.10,.32,.06,1))):e=E.new(q);e.color=c
mu=N('ShaderNodeMath');mu.operation='DIVIDE';mu.inputs[1].default_value=.125;L(ln.outputs['Value'],mu.inputs[0]);L(mu.outputs[0],cr.inputs[0]);vo=N('ShaderNodeTexVoronoi');vo.inputs['Scale'].default_value=42;L(tc.outputs['Object'],vo.inputs[0]);a=N('ShaderNodeMath');a.operation='LESS_THAN';a.inputs[1].default_value=.17;L(vo.outputs[0],a.inputs[0]);b1=N('ShaderNodeMath');b1.operation='LESS_THAN';b1.inputs[1].default_value=.78;L(mu.outputs[0],b1.inputs[0]);b2=N('ShaderNodeMath');b2.operation='GREATER_THAN';b2.inputs[1].default_value=.42;L(mu.outputs[0],b2.inputs[0])
m1=N('ShaderNodeMath');m1.operation='MULTIPLY';L(a.outputs[0],m1.inputs[0]);L(b1.outputs[0],m1.inputs[1]);m2=N('ShaderNodeMath');m2.operation='MULTIPLY';L(m1.outputs[0],m2.inputs[0]);L(b2.outputs[0],m2.inputs[1]);mx=N('ShaderNodeMix');mx.data_type='RGBA';mx.inputs[7].default_value=(.012,.006,.004,1);L(m2.outputs[0],mx.inputs[0]);L(cr.outputs[0],mx.inputs[6]);L(mx.outputs[2],p.inputs['Base Color']);p.inputs['Subsurface Weight'].default_value=.15;p.inputs['Subsurface Scale'].default_value=.006
def bitten(loc,rot):
    hw=math.radians(33);r=.125;th=.0125;P=[(r*math.sin(-hw+2*hw*i/14),-r*math.cos(-hw+2*hw*i/14)) for i in range(15)]
    n=30;Q=[]
    for i in range(n+1):
        a=hw-2*hw*i/n;q=.074-.014*abs(math.sin(math.pi*3*i/n))**.7+.004*math.sin(i*2.3);Q.append((q*math.sin(a),-q*math.cos(a)))
    P+=Q;k=len(P);V=[(x,s*th,z) for s in(-1,1) for x,z in P];F=[(i,(i+1)%k,k+(i+1)%k,k+i) for i in range(k)]

    b=bmesh.new();vs=[b.verts.new(v) for v in V]
    for f in F:b.faces.new([vs[i] for i in f])
    for s in(0,k):
        f=b.faces.new([vs[s+i] for i in range(k)]);bmesh.ops.triangulate(b,faces=[f])
    bmesh.ops.recalc_face_normals(b,faces=b.faces);me=D.meshes.new('咬瓜');b.to_mesh(me);b.free();return obj('咬过的西瓜',me,wm,loc,rot)
def slice_(loc,rot):
    n=14;hw=math.radians(33);V=[];r=.125;th=.0125
    for s in(-1,1):
        V.append((0,s*th*.8,-.004))
        for i in range(n+1):a=-hw+2*hw*i/n;V.append((r*math.sin(a),s*th,-r*math.cos(a)))
    k=n+2;F=[[0]+list(range(1,n+2)),[k]+list(range(k+n+1,k,-1))]+[(i,k+i,k+i+1,i+1) for i in range(1,n+1)]+[(0,k,k+1,1),(n+1,k+n+1,k,0)]
    me=D.meshes.new('瓜');me.from_pydata(V,[],F);o=obj('西瓜',me,wm,loc,rot);b=o.modifiers.new('b','BEVEL');b.width=.0022;b.segments=2;return o
for x,y,a,dz in((.44,TY-.10,1.2,.10),(.535,TY-.06,1.7,0)):bottle(x,y,a,dz).location.z=FL+1.081
light('墙灯','SPOT',9,(1,.60,.30),(1.45,YT+.42,1.95),size=.05);o=D.objects['ktv_墙灯'];o.rotation_euler=(Vector((.25,YT,.55))-o.location).to_track_quat('-Z','Y').to_euler();o.data.spot_size=math.radians(58);o.data.spot_blend=1.
steel=mat('不锈钢盘',(.75,.75,.76),.22,1,rvar=.08);PX,PY=-.22,.10;lathe('盘',[(0,.004),(.135,.004),(.165,.020),(.168,.019),(.137,.0015),(0,.0015)],steel,(PX,PY,0),seg=72)
for i in range(6):slice_((PX-.10+i*.040,PY+.035,.105+.006*math.sin(i)),(math.radians(-22+R.uniform(-3,3)),0,math.pi/2+R.uniform(-.14,.14)-.12))
slice_((PX+.09,PY+.15,.030),(math.radians(-88),0,.5));slice_((.40,.36,.0165),(math.radians(-90),0,2.5))
SZ=ZS+.058;bitten((DX+.30,DY-.02,SZ+.021),(math.radians(-88),0,.7));nap=mat('纸巾',(.80,.76,.70),.95,bump=('n',240,.3,.001));cxs=.02-.35;fs=None
def napz(X,Y):
    ca,sa=math.cos(.4),math.sin(.4);WX=X*ca-Y*sa+DX+.30;WY=X*sa+Y*ca+DY-.06
    ref=np.meshgrid(np.linspace(-(SW-.012)/2,(SW-.012)/2,230),np.linspace(-.33,.33,136));Z=seat(cxs,1.245)(*ref)
    ix=np.clip(((WX-cxs)/(SW-.012)+.5)*229,0,229).astype(int);iy=np.clip(((WY-1.245)/.66+.5)*135,0,135).astype(int);z=Z[iy,ix]
    return z+.0025+.0016*(1+np.sin(X*46+Y*20))+.0022*np.maximum(0,1-np.abs(X)/.004)+.0022*np.maximum(0,1-np.abs(Y)/.004)+.010*np.clip((X+Y-.10)/.05,0,1)**2
grid('餐巾',.15,.15,60,60,napz,nap,(DX+.30,DY-.06,ZS),(0,0,.4))

def seatz(x,y):
    q=np.meshgrid(np.linspace(-(SW-.012)/2,(SW-.012)/2,230),np.linspace(-.33,.33,136));Z=seat(cxs,1.245)(*q);return ZS+Z[int(np.clip(((y-1.245)/.66+.5)*135,0,135)),int(np.clip(((x-cxs)/(SW-.012)+.5)*229,0,229))]
MA=math.radians(130);ax=(math.cos(MA),math.sin(MA));E0=(DX+.24,DY-.265)
req=[(s_,seatz(E0[0]+s_*ax[0],E0[1]+s_*ax[1])+(.0268 if s_>.17 else .0125+.045*max(0,s_-.02)*.5)) for s_ in np.linspace(0,.222,40)]
best=min(((za+zb)/2,za,zb) for za in np.linspace(ZS-.05,ZS+.12,86) for zb in np.linspace(ZS-.05,ZS+.12,86) if all(za+(zb-za)*s_/.222>=h_-.0012 for s_,h_ in req) and abs(zb-za)<.07)
_,za,zb=best;print('>>滚麦 两头高',round(za,4),round(zb,4),'坑底',round(seatz(DX,DY),4))
g0=D.objects.new('滚麦架',None);COL.objects.link(g0);g0.location=(E0[0],E0[1],za);g0.rotation_euler=(0,-math.asin((zb-za)/.222),MA)
g1=D.objects.new('滚麦',None);COL.objects.link(g1);g1.parent=g0;mic(par=g1,rot=(0,math.pi/2,0))
for o in g1.children_recursive:o.name=o.name.split('.')[0].replace('ktv_','ktv_滚')
cz=lambda x,y:seatz(x,y)+.0034
P_=[(E0[0]+.025,E0[1]-.028),(E0[0]+.075,E0[1]-.030),(E0[0]+.105,E0[1]-.010),(E0[0]+.135,E0[1]-.030),(E0[0]+.150,E0[1]-.075)]
tube('滚麦线',[(E0[0]+.004*ax[0],E0[1],za)]+[(x,y,cz(x,y)) for x,y in P_]+[(E0[0]+.16,.905,ZS-.03),(E0[0]+.17,.895,FL+.12),(E0[0]+.10,.80,FL+.006),(E0[0]-.2,.6,FL+.006)],.0030,blk,res=12)
soda=mat('汽水',(1,.30,.02),.03,tr=.55,ior=1.33,em=.04,ec=(1,.30,.02));SX,SY=DX-.29,DY+.03;tl_=(math.radians(3),math.radians(-5),.4)
lathe('汽水瓶',[(0,.004),(.022,0),(.0275,.004),(.029,.015),(.0265,.045),(.0265,.075),(.029,.098),(.027,.125),(.017,.158),(.0125,.180),(.0125,.196),(.0145,.198),(.0145,.206),(.011,.207),(.0098,.204),(.0098,.180),(.0145,.156),(.0245,.124),(.0265,.098),(.024,.075),(.024,.045),(.0262,.015),(0,.010)],clr,(SX,SY,SZ-.002),tl_,seg=48)
lathe('汽水',[(0,.0105),(.0258,.0155),(.0237,.045),(.0237,.072),(0,.072)],soda,(SX,SY,SZ-.002),tl_,seg=40)
q_=Matrix.Rotation(.4,3,'Z')@Matrix.Rotation(tl_[1],3,'Y')@Matrix.Rotation(tl_[0],3,'X');tube('汽水管',[Vector((SX,SY,SZ))+q_@Vector((-.012,0,.012)),Vector((SX,SY,SZ))+q_@Vector((.006,.002,.2)),Vector((SX,SY,SZ))+q_@Vector((.016,.004,.245))],.0024,mat('汽水吸管',(.86,.85,.78),.35),res=6)
RB=random.Random(77);b=bmesh.new()
for i in range(26):
    a=RB.uniform(0,6.283);z=RB.uniform(.012,.05);r_=.0222
    for k in range(RB.randint(1,5)):
        z+=RB.uniform(.002,.006)
        if z<.0705:bmesh.ops.create_icosphere(b,subdivisions=1,radius=RB.uniform(.0003,.0008),matrix=Matrix.Translation((r_*math.cos(a),r_*math.sin(a),z)))
me=D.meshes.new('汽水泡');b.to_mesh(me);b.free();obj('汽水泡',me,mat('汽水泡',(1,1,1),0,tr=1,ior=.75),(SX,SY,SZ-.002),tl_,smooth=True)
bk=mat('歌本',(.02,.05,.20),.25,coat=.6);pg=mat('纸页',(.8,.77,.68),.8);e=box('歌本页',(.20,.27,.020),pg,(.86,-.20,.0125),(0,0,.25),.001,1);box('歌本皮',(.21,.28,.003),bk,(.86,-.20,.0245),(0,0,.25),.001,1);text('歌本字','点歌本',.052,gold,(-.935,-.20,.0262),(0,0,.25+math.pi)).location=(.93,-.17,.0262)
lathe('烟灰缸',[(0,0),(.055,0),(.06,.004),(.062,.032),(.055,.034),(.047,.012),(0,.010)],clr,(.66,.24,.0012),seg=8,sharp=20)

capm=mat('瓶盖',(.62,.50,.16),.28,.9,rvar=.1);capi=mat('盖里',(.70,.70,.66),.5)
def cap(x,y,flip,a):
    k=21;V=[];F=[];n=k*4;prof=((0,.0062,0),(.0125,.0062,0),(.0142,.0048,0),(.0158,.0,.0009))
    for r_,z_,am in prof:
        for i in range(n):q=2*math.pi*i/n;rr=r_+am*math.cos(k*q);V.append((rr*math.cos(q),rr*math.sin(q),z_))
    for j in range(3):F+=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for i in range(n)]
    me=D.meshes.new('瓶盖');me.from_pydata(V,[],F);o=obj('瓶盖',me,capm,(x,y,.0066 if flip else .0004),(math.pi+R.uniform(-.1,.1) if flip else 0,0,a),smooth=True);q=o.modifiers.new('s','SOLIDIFY');q.thickness=.0003
for x,y,f_,a in((-.44,.30,1,.3),(-.36,.36,0,1.),(.08,.36,1,2.),(-.08,.30,0,.5),(.30,-.02,1,1.4),(.55,.10,0,2.2),(-.42,-.02,0,.9)):cap(x,y,f_,a)
bw=mat('酒印',(.9,.7,.4),.03,tr=1,ior=1.34)
for x,y,r_,g in((-.02,.33,.037,5.2),(.20,.34,.037,6.0),(-.44,.16,.027,4.6),(.46,.02,.037,5.6)):lathe('酒印',[(r_-.0016,.0001),(r_-.0009,.0006),(r_+.0006,.0008),(r_+.0016,.0001)],bw,(x,y,.0002),seg=90,ang=g,a0=x*20)
slip=mat('点歌条',(.78,.70,.50),.85,bump=('n',300,.2,.001))
for x,y,a in((-.62,.28,.3),(-.60,.33,-.5),(.14,.40,1.1)):grid('点歌条',.052,.090,12,20,lambda X,Y:.0012+.006*np.clip((np.abs(Y)-.02)/.025,0,1)**2,slip,(x,y,0),(0,0,a))
tis=mat('纸团',(.82,.80,.76),.95)
for x,y,q in((.02,.42,.021),(-.34,.24,.017),(.60,.36,.024)):
    b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=4,radius=q)
    from mathutils import noise as mn
    for v in b.verts:
        d_=v.co.normalized();h_=abs(mn.noise(d_*2.1+Vector((x*9,y*9,0))))*.9+abs(mn.noise(d_*5.3+Vector((3,x*7,1))))*.45;v.co=d_*q*(1.12-h_);v.co.z=max(v.co.z,-q*.55)
    me=D.meshes.new('纸团');b.to_mesh(me);b.free();obj('纸团',me,tis,(x,y,q*.55),(0,0,x*8))
dw=mat('瓶上水珠',(1,1,1),.01,tr=1,ior=1.33);b=bmesh.new()
for x,y in((.02,.10),(.16,.22),(.24,.02),(-.12,-.16)):
    for i in range(110):
        a=R.uniform(0,6.283);z=R.uniform(.012,.172);q=R.choice((.0005,.0007,.0011));bmesh.ops.create_icosphere(b,subdivisions=1,radius=q,matrix=Matrix.Translation((x+.0374*math.cos(a),y+.0374*math.sin(a),z)))
me=D.meshes.new('瓶上水珠');b.to_mesh(me);b.free();obj('瓶上水珠',me,dw,smooth=True)
sd=mat('瓜子',(.03,.024,.02),.5);b=bmesh.new()
for i in range(70):
    r=.055*math.sqrt(R.random());a=R.uniform(0,6.28);k=R.random()<.3;bmesh.ops.create_icosphere(b,subdivisions=1,radius=1,matrix=Matrix.Translation(((.22+r*math.cos(a)*(2.6 if k else 1)),(.26+r*math.sin(a)*(1.5 if k else 1)) if 0 else (.38+r*math.sin(a)*.4),.003 if k else .004+.012*(1-r/.055)*R.random()))@Matrix.Rotation(R.uniform(0,6),4,'Z')@Matrix.Diagonal((.007,.0032,.0016,1)))
me=D.meshes.new('瓜子');b.to_mesh(me);b.free();obj('瓜子',me,sd,smooth=True)

col('手机桌')
wave=img('wave',True)
def screen(n,asp,px,py,white0=0.,mono=None,lcd=None,cy=.52,ws=1.):
    base,fg=mono or ((.0025,.0035,.006),(1.,.72,.34))
    """波形屏：同一张 wave.png，老手机按像素格取样。值节点：时（0-1 行）、亮、白闪"""
    x=D.materials.new('ph_'+n);x.use_nodes=True;nt=x.node_tree;p=nt.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(.01,.011,.013,1);p.inputs['Roughness'].default_value=.06;p.inputs['Specular IOR Level'].default_value=.45;N=nt.nodes.new;L=nt.links.new
    def M(op,a,b=0.,c=0.):
        q=N('ShaderNodeMath');q.operation=op
        for i,v in enumerate((a,b,c)):
            if hasattr(v,'links'):L(v,q.inputs[i])
            else:q.inputs[i].default_value=v
        return q.outputs[0]
    tc_=N('ShaderNodeTexCoord');n1_=N('ShaderNodeTexNoise');n1_.inputs['Scale'].default_value=38;n1_.inputs['Detail'].default_value=3;n1_.inputs['Distortion'].default_value=1.8;L(tc_.outputs['Object'],n1_.inputs[0]);n2_=N('ShaderNodeTexWave');n2_.wave_type='RINGS';n2_.inputs['Scale'].default_value=420;n2_.inputs['Distortion'].default_value=9;n2_.inputs['Detail Scale'].default_value=.6;L(tc_.outputs['Object'],n2_.inputs[0]);r1_=N('ShaderNodeMapRange');r1_.inputs[1].default_value=.52;r1_.inputs[2].default_value=.66;L(n1_.outputs[0],r1_.inputs[0]);r2_=M('MULTIPLY',r1_.outputs[0],M('ADD',M('MULTIPLY',n2_.outputs[1],.18),.16));L(M('ADD',r2_,.045),p.inputs['Roughness'])
    uv=N('ShaderNodeTexCoord');s=N('ShaderNodeSeparateXYZ');L(uv.outputs['UV'],s.inputs[0]);U,V=s.outputs[0],s.outputs[1]
    U0_,V0_=U,V
    if px:U=M('DIVIDE',M('ADD',M('FLOOR',M('MULTIPLY',U,float(px))),.5),float(px));V=M('DIVIDE',M('ADD',M('FLOOR',M('MULTIPLY',V,float(py))),.5),float(py))
    u=M('DIVIDE',M('SUBTRACT',U,.08),.84);b=M('MULTIPLY',u,24.);i=M('FLOOR',b);fr=M('FRACT',b)
    tv=N('ShaderNodeValue');tv.name='时';tv.outputs[0].default_value=.5;cb=N('ShaderNodeCombineXYZ');L(M('DIVIDE',M('ADD',i,.5),24.),cb.inputs[0]);L(tv.outputs[0],cb.inputs[1]);im=N('ShaderNodeTexImage');im.image=wave;im.extension='EXTEND';L(cb.outputs[0],im.inputs[0])
    amp=N('ShaderNodeValue');amp.name='幅';amp.outputs[0].default_value=1
    h=M('MULTIPLY',M('MULTIPLY',im.outputs[0],.40*asp*ws),amp.outputs[0]);dy=M('ABSOLUTE',M('SUBTRACT',V,cy));on=M('MULTIPLY',M('LESS_THAN',dy,M('MAXIMUM',h,.006)),M('MULTIPLY',M('LESS_THAN',M('ABSOLUTE',M('SUBTRACT',fr,.5)),.31),M('MULTIPLY',M('GREATER_THAN',u,0.),M('LESS_THAN',u,1.))))
    if lcd:
        li=N('ShaderNodeTexImage');li.image=img(lcd,True);li.interpolation='Closest';L(uv.outputs['UV'],li.inputs[0]);on=M('MAXIMUM',on,li.outputs[0])
    mx=N('ShaderNodeMix');mx.data_type='RGBA';mx.inputs[6].default_value=(*base,1);mx.inputs[7].default_value=(*fg,1);L(on,mx.inputs[0])
    if mono:
        gp=M('MULTIPLY',M('GREATER_THAN',M('FRACT',M('MULTIPLY',U0_,float(px))),.16),M('GREATER_THAN',M('FRACT',M('MULTIPLY',V0_,float(py))),.16));L(M('MULTIPLY',on,M('ADD',M('MULTIPLY',gp,.72),.28)),mx.inputs[0])
    w=N('ShaderNodeMix');w.data_type='RGBA';w.name='白闪';w.inputs[0].default_value=white0;w.inputs[7].default_value=(1,1,1,1);L(mx.outputs[2],w.inputs[6]);L(w.outputs[2],p.inputs['Emission Color']);br=N('ShaderNodeValue');br.name='亮';br.outputs[0].default_value=2.;L(br.outputs[0],p.inputs['Emission Strength']);return x
def E_(n,x,y,rz):
    e=D.objects.new('手机_'+n,None);COL.objects.link(e);e.location=(x,y,0);e.rotation_euler.z=rz;return e
silv=mat('银漆',(.50,.51,.54),.3,.7,rvar=.1);pblk=mat('亮黑',(.012,.012,.014),.12,coat=.8,rvar=.06);pwh=mat('白塑',(.82,.82,.80),.25,coat=.5,rvar=.08);keym=mat('按键',(.10,.105,.12),.35);kl=mat('键字',(.8,.9,1),em=2.2,ec=(.6,.8,1));grd=mat('绿键',(.05,.5,.1),.3,em=.22,ec=(.05,.8,.15));rdk=mat('红键',(.6,.03,.02),.3,em=.22,ec=(1,.05,.03));bord=mat('边框黑',(.004,.004,.005),.12);blu=mat('深蓝壳',(.02,.05,.13),.25,.4,coat=.7)
def scrn(par,w,h,z,m,y=0,rc=.0008):
    return slab('屏',w,h,.0004,rc,.0002,m,(0,y,z-.0003),par)
def keys(par,w,h,z,y0,rows=5,cols=3,m=keym,lbl=True):
    L_='123456789*0#'
    for r in range(rows):
        for c in range(cols):
            x=(c-(cols-1)/2)*w/cols;y=y0-r*h/rows;mm=m
            if r==0:mm={0:grd,cols-1:rdk}.get(c,silv)
            elif (r,c) in((2,1),(1,1),(3,0)):mm=keyw
            slab('键',w/cols*.88,h/rows*.76,.0024,min(w/cols,h/rows)*.26,.0007,mm,(x,y,z-.0012),par,seg=5)
            if lbl and 1<=r<=4 and (r,c)!=(2,1):
                i=(r-1)*3+c
                if i<12:text('键字',L_[i],h/rows*.55,kl,(x,y-h/rows*.18,z+.0011),(0,0,0),par,.0001,0,'CENTER')
def worn(m,under,edge=.60,sc=26):
    """render script"""
    nt=m.node_tree;N=nt.nodes.new;L=nt.links.new;p=nt.nodes['Principled BSDF'];tc=N('ShaderNodeTexCoord');n=N('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=8;n.inputs['Roughness'].default_value=.7;L(tc.outputs['Object'],n.inputs[0]);g=N('ShaderNodeMath');g.operation='GREATER_THAN';g.inputs[1].default_value=edge;L(n.outputs[0],g.inputs[0]);acc=g.outputs[0]
    for k,(rz,sx) in enumerate(((.5,420),(-.7,360),(1.9,500))):
        mp=N('ShaderNodeMapping');mp.inputs['Rotation'].default_value=(0,0,rz);mp.inputs['Scale'].default_value=(sx,9,9);mp.inputs['Location'].default_value=(k*3.1,k,0);q=N('ShaderNodeTexNoise');q.inputs['Scale'].default_value=1;q.inputs['Detail'].default_value=1;L(tc.outputs['Object'],mp.inputs[0]);L(mp.outputs[0],q.inputs[0]);t=N('ShaderNodeMath');t.operation='GREATER_THAN';t.inputs[1].default_value=.735;L(q.outputs[0],t.inputs[0]);a=N('ShaderNodeMath');a.operation='MAXIMUM';L(acc,a.inputs[0]);L(t.outputs[0],a.inputs[1]);acc=a.outputs[0]
    x=N('ShaderNodeMix');x.data_type='RGBA';x.inputs[6].default_value=p.inputs['Base Color'].default_value;x.inputs[7].default_value=(*under,1);L(acc,x.inputs[0]);L(x.outputs[2],p.inputs['Base Color'])
worn(silv,(.13,.12,.12),.64);worn(pblk,(.30,.29,.28),.66);worn(pwh,(.42,.38,.30),.67);worn(blu,(.30,.32,.36),.66);keyw=mat('磨亮的键',(.34,.33,.31),.22,.3)
PX_=[-.62,-.46,-.30,-.135,.04,.225]
seam=mat('缝',(.006,.006,.006),.7);chrm=mat('手机镀铬',(.62,.62,.64),.20,1,rvar=.08);lens=mat('镜片',(.004,.005,.012),.03,coat=1);port=mat('孔',(.002,.002,.002),.9);wrn=worn
def cable(n,pts,r_,m):return tube(n,pts,r_,m,res=14)

e=E_('1',PX_[0],0,.10);slab('翻盖下',.0475,.092,.0105,.009,.0030,silv,(0,-.046,0),e);slab('翻盖下边',.0480,.0925,.0022,.0092,.0008,chrm,(0,-.046,.0046),e);slab('键盘底',.0405,.0610,.0010,.004,.0003,pblk,(0,-.0545,.0100),e);keys(e,.039,.056,.0118,-.0315)
lathe('方向圈',[(.0052,.0),(.0106,0),(.0108,.0006),(.0100,.0013),(.0060,.0013),(.0052,.0006)],chrm,(0,-.0130,.0106),seg=40,par=e);lathe('方向心',[(0,.0010),(.0044,.0010),(.0048,.0004),(.0048,0)],pblk,(0,-.0130,.0106),seg=32,par=e)
for sx in(-1,1):slab('软键',.0105,.0045,.0016,.0018,.0005,silv,(sx*.0158,-.0095,.0104),e,seg=5)
lathe('麦孔',[(0,.0001),(.0006,.0001),(.0006,0)],port,(.012,-.0885,.0105),seg=12,par=e)
h=D.objects.new('手机_1盖',None);COL.objects.link(h);h.parent=e;h.location=(0,.0035,.0095);h.rotation_euler.x=math.radians(38)
slab('翻盖上',.0475,.088,.0075,.009,.0026,silv,(0,.0465,0),h,z0=-.0037);slab('翻盖上边',.0480,.0885,.0016,.0092,.0006,chrm,(0,.0465,-.0008),h);slab('翻盖内面',.0425,.0800,.0006,.006,.0003,pblk,(0,.0470,.0036),h)
sc=[screen('屏1',.80,64,80,1.,((.10,.21,.36),(.004,.008,.020)),'lcd1',.125,.30)];scrn(h,.034,.0425,.0044,sc[0],.049)
for k in range(5):slab('听筒缝',.0016,.0011,.0004,.0005,.0001,port,(-.0052+k*.0026,.0795,.0040),h,seg=3)
for q_ in((-.0165,.0095),(.0165,.0095),(-.0165,.0850),(.0165,.0850)):lathe('胶钉',[(0,.0007),(.0012,.0006),(.0016,0)],seam,(q_[0],q_[1],.0040),seg=16,par=h)
lathe('转轴',[(0,-.0140),(.0050,-.0140),(.0056,-.0132),(.0056,.0132),(.0050,.0140),(0,.0140)],silv,(0,.0035,.0085),(0,math.pi/2,0),seg=32,par=e)
for sx in(-1,1):lathe('转轴耳',[(0,-.0040),(.0046,-.0040),(.0054,-.0030),(.0054,.0030),(.0046,.0040),(0,.0040)],chrm,(sx*.0190,.0035,.0085),(0,math.pi/2,0),seg=32,par=e)

e=E_('2',PX_[1],.012,-.09);slab('直板身',.0455,.107,.0140,.0095,.0048,pblk,(0,0,0),e);slab('直板腰',.0460,.1075,.0026,.0097,.0010,chrm,(0,0,.0062),e);slab('直板面',.0405,.0420,.0006,.004,.0003,bord,(0,.0290,.0137),e);sc.append(screen('屏2',1.16,72,62,0.,((.15,.24,.040),(.008,.015,.003)),'lcd2',.19,.33));scrn(e,.0345,.0297,.0145,sc[-1],.0265);keys(e,.0395,.0470,.0143,-.0065)
slab('直板听筒',.0090,.0013,.0004,.0006,.0001,port,(0,.0470,.0141),e,seg=4)

e=E_('3',PX_[2],-.005,.07);slab('触屏身',.0580,.1130,.0120,.0125,.0050,blu,(0,0,0),e);slab('触屏圈',.0545,.1095,.0012,.0110,.0005,chrm,(0,0,.0112),e);slab('触屏面',.0532,.1082,.0009,.0104,.0004,bord,(0,0,.0118),e);sc.append(screen('屏3',.66,143,217));scrn(e,.0452,.0678,.0130,sc[-1],.0070)
slab('触屏键',.0125,.0062,.0013,.0024,.0005,chrm,(0,-.0425,.0122),e);slab('触屏听筒',.0100,.0014,.0004,.0006,.0001,port,(0,.0475,.01255),e,seg=4)

e=E_('4',PX_[3],.008,-.06);slab('白机身',.0672,.1385,.0080,.0100,.0034,pwh,(0,0,0),e);slab('白机框',.0668,.1380,.0008,.0098,.0003,chrm,(0,0,.0068),e);slab('白机面',.0655,.1366,.0007,.0094,.0003,pwh,(0,0,.0075),e);sc.append(screen('屏4',.57,0,0));scrn(e,.0586,.1040,.0084,sc[-1])
slab('白听筒',.0110,.0016,.0004,.0007,.0001,port,(0,.0605,.0081),e,seg=4);lathe('白前摄',[(0,.0002),(.0014,.0002),(.0016,0)],lens,(-.0105,.0605,.0081),seg=20,par=e);slab('白长键圈',.0170,.0062,.0005,.0030,.0002,chrm,(0,-.0605,.0080),e);slab('白长键',.0160,.0052,.0006,.0025,.0002,pwh,(0,-.0605,.0081),e)
slab('音量',.0012,.0100,.0022,.0005,.0004,pwh,(-.0337,.032,.0028),e,seg=3)

e=E_('5',PX_[4],-.004,.05);slab('五机身',.0712,.1490,.0078,.0110,.0034,silv,(0,0,0),e);slab('五机面',.0700,.1478,.0006,.0104,.0003,bord,(0,0,.0074),e);sc.append(screen('屏5',.51,0,0));scrn(e,.0655,.1290,.0083,sc[-1],rc=.0020);slab('五听筒',.0100,.0014,.0004,.0006,.0001,port,(0,.0690,.0079),e,seg=4)
film=mat('贴膜',(1,1,1),.12,tr=1,ior=1.12);bub=mat('气泡',(.75,.8,.85),.12);b=bmesh.new()
for i in range(16):
    u_=R.choice((-1,1));bmesh.ops.create_icosphere(b,subdivisions=2,radius=1,matrix=Matrix.Translation((u_*R.uniform(.022,.032),R.uniform(-.062,.060),.0085))@Matrix.Diagonal((R.uniform(.0006,.0019),R.uniform(.0006,.0026),.00016,1)))
me=D.meshes.new('气泡');b.to_mesh(me);b.free();obj('气泡',me,bub,par=e,smooth=True)

e=E_('6',PX_[5],.0,-.07);slab('红米机身',.0759,.1650,.0082,.0112,.0036,blu,(0,0,0),e);slab('红米中框',.0762,.1653,.0026,.0114,.0010,chrm,(0,0,.0028),e);slab('红米玻璃',.0742,.1633,.0007,.0104,.0003,bord,(0,0,.0077),e);sc.append(screen('屏6',.453,0,0));scrn(e,.0706,.1572,.0087,sc[-1],.0008,.0080);lathe('红米前摄',[(0,.0001),(.0019,.0001),(.0021,0)],lens,(0,.0735,.0089),seg=24,par=e)
slab('电源键',.0010,.0110,.0022,.0004,.0004,chrm,(.0382,.018,.0030),e,seg=3);slab('音量键',.0010,.0220,.0022,.0004,.0004,chrm,(.0382,.042,.0030),e,seg=3)
rcv=mat('接听',(.02,.4,.12),.3,em=1.1,ec=(.03,.75,.20));rej=mat('挂断',(.5,.03,.02),.3,em=1.1,ec=(.95,.05,.03))
cr_=mat('裂纹',(.80,.85,.90),.3);c0=Vector((.0335,-.0700,.0091))
for a in(100,128,160,185,142):
    p=c0.copy();pts=[p.copy()]
    for k in range(7):
        a+=R.uniform(-18,18);p=p+Vector((math.cos(math.radians(a)),math.sin(math.radians(a)),0))*R.uniform(.004,.011)
        if abs(p.x)<.0345 and abs(p.y)<.077:pts.append(p.copy())
    tube('裂纹',pts,.00005,cr_,par=e,bez=False)

cbl=mat('旧充电线',(.62,.58,.47),.45);cable('充电线',[(.232,-.083,.0045),(.240,-.110,.0035),(.215,-.150,.0022),(.130,-.165,.0022),(.075,-.130,.0022),(.105,-.095,.0022),(.150,-.120,.0040),(.130,-.170,.0040),(.060,-.215,.0022),(-.10,-.26,.0022),(-.25,-.40,.0022)],.0017,cbl);slab('插头',.0110,.0190,.0050,.0022,.0012,cbl,(.2305,-.0900,.0018),None).rotation_euler.z=-.07
b=bmesh.new()
for i in range(90):
    x,y=(R.gauss(.33,.05),R.gauss(-.02,.05)) if i<55 else (R.uniform(-.7,.5),R.uniform(-.2,.25));q=R.uniform(.0003,.0009);bmesh.ops.create_icosphere(b,subdivisions=1,radius=1,matrix=Matrix.Translation((x,y,q*.4))@Matrix.Rotation(R.uniform(0,6),4,'Z')@Matrix.Diagonal((q*R.uniform(.7,1.6),q,q*.6,1)))
me=D.meshes.new('饼屑');b.to_mesh(me);b.free();obj('饼屑',me,mat('饼屑',(.55,.36,.17),.8),smooth=True)
wat=mat('水印',(1,1,1),.02,tr=1,ior=1.33);lathe('杯印圈',[(.0262,.0001),(.0268,.0007),(.0283,.0009),(.0296,.0006),(.0302,.0001)],wat,(.372,.012,0),seg=90,ang=math.radians(285),a0=.7)

CX,CY=.40,.055
for k_,(px_,yy,zz,sz) in {3:(PX_[2],.030,.01315,.0075),4:(PX_[3],.031,.00855,.0085),5:(PX_[4],.040,.00845,.0092),6:(0,.043,.0098,.0100)}.items():
    q_=text(f'来电{k_}','来电',sz,mat(f'来电字{k_}',(1,.95,.85),em=1.5,ec=(1,.90,.74)),(0,yy,zz),(0,0,0),D.objects[f'手机_{k_}'],0,0,'CENTER',fn=FN.replace('Bold','Regular'))
pp=mat('PP杯',(.96,.97,.97),.16,tr=.75,ior=1.12,sss=0);milk=mat('豆浆液',(.93,.87,.73),.35,sss=.4);cupm=mat('杯印',r=.32,image=img('cup'));flm=mat('封口膜',r=.18,image=img('film'),coat=.7,bump=('n',55,.35,.002));straw=mat('吸管',(.85,.07,.05),.28,coat=.4)
prof=[(.0275,0),(.029,.002),(.044,.112),(.0455,.1125),(.0455,.1145)]
e=D.objects.new('豆浆',None);COL.objects.link(e);e.location=(CX,CY,.0006);e.rotation_euler.z=math.radians(-90-90+8-17);
o=lathe('杯印身',prof[:3],cupm,par=e,seg=64,uv=True);lathe('杯口',[(.044,.112),(.0462,.1125),(.0462,.115),(.0440,.115)],pwh,par=e,seg=64);lathe('杯底',[(0,.001),(.0275,.001)],pwh,par=e)
f=grid('膜',.0935,.0935,90,90,lambda X,Y:-.0010*np.clip(1-(np.hypot(X,Y)/.045)**2,0,1)+.0003*np.sin(X*300+np.sin(Y*200))+.0002*np.sin(Y*420+X*90),flm,(0,0,.1156),par=e);b=bmesh.new();b.from_mesh(f.data);bmesh.ops.delete(b,geom=[q for q in b.faces if q.calc_center_median().xy.length>.0463],context='FACES')
ph_=math.radians(-60);ux=Vector((math.cos(ph_),math.sin(ph_),0))
for v in b.verts:
    s_=v.co.dot(ux)-.004
    if s_>0:
        rr=.0125+.03*s_;an=s_/rr;v.co=v.co-ux*s_+ux*rr*math.sin(an)*.55+Vector((0,0,rr*(1-math.cos(an))))
b.to_mesh(f.data);b.free();lathe('豆浆面',[(0,.1008),(.030,.1006),(.0420,.1012)],milk,par=e,seg=64);lathe('杯内壁',[(.0425,.100),(.0440,.114)],pwh,par=e,seg=64)
tl=math.radians(9);tube('吸管',[(.012,.004,.06),(.012+.17*math.sin(tl)*.6,.004,.06+.125),],.0032,straw,par=e,bez=False);dr=mat('水珠',(1,1,1),.01,tr=1,ior=1.33);b=bmesh.new()
for i in range(150):
    a=R.uniform(0,6.283);z=R.uniform(.075,.111);r=.0290+(z-.002)/.11*.015;bmesh.ops.create_icosphere(b,subdivisions=1,radius=R.uniform(.0003,.0010),matrix=Matrix.Translation((r*math.cos(a),r*math.sin(a),z)))
me=D.meshes.new('水珠');b.to_mesh(me);b.free();obj('水珠',me,dr,par=e,smooth=True)
for o in D.objects:
    if False and any(m and m.name in('ktv_镜球',) for m in o.data.materials):o.data.shade_flat()
bpy.context.scene.collection.children
for f in list(D.fonts):D.fonts.remove(f)
for o in D.objects:
    for k_,v_ in(('坐痕座',(-.35,1.27)),):pass
n=sum(len(o.data.polygons) for o in D.objects if o.type=='MESH');print('>>面',n,'物体',len(D.objects))
bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True)
