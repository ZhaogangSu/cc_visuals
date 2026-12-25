"""render script"""
rd=random.Random(1907);TEX=os.path.join(HERE,'tex')
DASH=D.objects['仪表台'];DI=DASH.matrix_world.inverted();DR=DI.to_3x3()
def top(x,y,d=.16):
    h,L_,n,_=DASH.ray_cast(DI@Vector((x,y,.6)),DR@Vector((0,0,-1)));return (DASH.matrix_world@L_).z if h else d
PM={}
def paper_mat(f):
    if f not in PM:
        q=Mat('纸_'+f);t=q.n('TexImage');t.image=D.images.load(os.path.join(TEX,f));b=q.n('BsdfPrincipled');q.set(b,Base_Color=t.outputs[0],Roughness=.72);tl=q.n('BsdfTranslucent');q.set(tl,Color=t.outputs[0]);x=q.n('MixShader');q.set(x,_0=.18,_1=b.outputs[0],_2=tl.outputs[0]);PM[f]=q.end(x.outputs[0])
    return PM[f]
def sheet(f,x,y,w,h,ang,lay,curl=.2,ax=0,crease=0,crump=.0):
    """render script"""
    ca,sa=math.cos(ang),math.sin(ang);sd=rd.uniform(0,99)
    def fn(u,v):
        a,b=(u-.5)*w,(v-.5)*h;X,Y=x+a*ca-b*sa,y+a*sa+b*ca;s=(v if ax==0 else u);e=max(0,abs(s-.35)-.18);z=curl*e*e*h*2.2+abs(s-.5)*crease*h
        z+=crump*(noise.noise((a*55,b*55,sd))*.012+noise.noise((a*130,b*130,sd))*.005)+.0015*noise.noise((a*20,b*20,sd))+.001
        return (X,Y,top(X,Y)+lay+max(0,z))
    return put('纸片',grid('纸片',22,26,fn),[paper_mat(f)])

P90=-math.pi/2
for a in(('ticket.jpg',.93,-18.55,.105,.20,P90+.25,.0004,.10,0,0,.25),('log.jpg',.90,-18.86,.150,.205,P90-.18,.0010,.15,0,0,.2),('ticket.jpg',1.02,-18.72,.105,.20,P90-.6,.0022,.3,0,.03,.3),('r2.jpg',.82,-18.47,.058,.105,P90+.7,.0026,.9,0,0,.3),('r1.jpg',.775,-18.735,.058,.150,P90-.35,.0030,.75,0,0,.25),
 ('r3.jpg',.90,-18.40,.060,.100,P90+.1,.0020,.5,0,0,.2),('r1.jpg',1.0,-18.47,.058,.145,1.9,.0040,1.1,0,0,.5),('ticket.jpg',.92,-19.12,.105,.20,P90+.5,.0012,.35,0,.04,.3),('r2.jpg',.80,-19.02,.058,.105,.4,.0030,1.,0,0,.6),('r1.jpg',.87,-18.24,.058,.150,P90-.9,.0010,.8,0,0,.4),('r3.jpg',.95,-18.12,.06,.1,.9,.0010,.4,0,0,.3),
 ('sugar.jpg',.745,-18.655,.040,.030,-1.1,.0040,.2,0,0,.4),('sugar.jpg',.89,-18.665,.040,.030,.7,.0050,.2,1,0,.4),('sugar.jpg',.86,-18.52,.040,.030,-2.0,.0060,.3,1,0,.8),('candy.jpg',.755,-18.565,.050,.032,.5,.0040,.5,1,.05,1.5),('candy.jpg',.84,-18.80,.050,.032,2.2,.0045,.7,0,.05,1.8),('candy.jpg',.905,-18.60,.050,.032,-.6,.0060,.4,1,.1,1.6),('candy.jpg',.80,-18.92,.050,.032,1.2,.0040,.5,0,.05,1.8),('candy.jpg',.79,-18.36,.050,.032,-.9,.0030,.5,0,.05,1.8)):sheet(*a)
def crumple(f,x,y,r,s):
    sd=rd.uniform(0,99)
    def fn(u,v):
        d=Vector((math.cos(u*6.2832)*math.sin(v*math.pi),math.sin(u*6.2832)*math.sin(v*math.pi),-math.cos(v*math.pi)));c=noise.cell(d*2.6+Vector((sd,0,0)));k=.72+.35*abs(noise.noise(d*2.3+Vector((sd,0,0))))*2-.30*abs(noise.noise(d*5.5+Vector((0,sd,0))))+.05*c;return d*r*k
    o=put('纸团',grid('纸团',44,26,fn,True),[paper_mat(f)],(x,y,top(x,y)+r*.62),smooth=False);o.scale=(1,1.25,.8);o.rotation_euler=(rd.uniform(0,6),rd.uniform(0,6),rd.uniform(0,6));return o
for a in(('r1.jpg',.96,-18.64,.023,1),('r2.jpg',.745,-18.80,.017,2),('sugar.jpg',.88,-18.73,.014,3),('r3.jpg',.98,-18.93,.026,4),('candy.jpg',.77,-18.43,.012,5),('r1.jpg',.88,-18.05,.022,6)):crumple(*a)

def lathe(name,prof,mat,loc,rot=(0,0,0),n=48,knurl=None):
    k=len(prof)
    def fn(u,v):
        i=round(v*(k-1));r_,z=prof[i];a=u*6.28318
        if knurl and i in knurl:r_*=1+.02*math.sin(a*32)
        return (math.cos(a)*r_,math.sin(a)*r_,z)
    o=put(name,grid(name,n,k,fn,True),[mat],loc);o.rotation_euler=rot;return o
def flat(name,col,ro=.5,me_=0):
    q=Mat(name);b=q.n('BsdfPrincipled');q.set(b,Base_Color=(*col,1),Roughness=ro,Metallic=me_);return q.end(b.outputs[0])
cb,cg,cw,cs,ba,wd=flat('胶卷筒黑',(.012,.012,.013),.42),flat('胶卷盖灰',(.33,.34,.33),.5),flat('胶卷筒白',(.62,.62,.58),.45),flat('硬币',(.45,.43,.40),.34,1),flat('电池',(.05,.05,.055),.3),flat('木棒',(.52,.36,.19),.7)
can=((0,0),(.0148,0),(.0155,.0008),(.0155,.046),(.0155,.0461));cap=((.0150,.0445),(.0172,.0447),(.0175,.0455),(.0175,.0515),(.0168,.0522),(.0135,.0522),(.0130,.0505),(0,.0505))
for x,y,lie,az,m1,m2 in((.955,-18.50,0,0,cb,cg),(.925,-18.475,0,1,cb,cb),(.90,-18.77,1,.5,cw,cg),(1.0,-18.80,0,0,cb,cg),(.86,-18.98,1,2.2,cb,cg),(.93,-18.20,1,-.7,cb,cg),(.72+.1,-19.10,0,0,cw,cb)):
    z=top(x,y)+(.0175 if lie else .001)+.003;r_=(math.pi/2,0,az) if lie else (rd.uniform(-.03,.03),0,az);lathe('胶卷筒',can,m1,(x,y,z),r_);lathe('胶卷盖',cap,m2,(x,y,z),r_,knurl=(2,3))
for i in range(9):
    x,y=rd.uniform(.73,.80),rd.choice((-18.50,-18.68,-18.84,-18.33))+rd.uniform(-.03,.03);R_=rd.choice((.0121,.0106,.0089));lathe('硬币',((0,0),(R_*.97,0),(R_,.0004),(R_,.0014),(R_*.97,.0018),(R_*.90,.0014),(0,.0015)),cs,(x,y,top(x,y)+.002+.001*i),(rd.uniform(-.06,.06),rd.uniform(-.06,.06),0))
def stick(name,a,b,r,mat,n=14):
    a,b=Vector(a),Vector(b);a.z=top(a.x,a.y)+r+.004+a.z;b.z=top(b.x,b.y)+r+.004+b.z;q_=(b-a).to_track_quat('Z','Y')
    return put(name,grid(name,n,4,lambda u,v:a+(b-a)*(0,.004,.996,1)[round(v*3)]+q_@Vector((math.cos(u*6.2832)*r*(.6,1,1,.6)[round(v*3)],math.sin(u*6.2832)*r*(.6,1,1,.6)[round(v*3)],0)),True),[mat])
stick('圆珠笔',(.79,-18.80,.0),(.90,-18.70,.004),.0042,flat('笔蓝',(.02,.05,.22),.25));stick('记号笔',(.745,-18.50,0),(.84,-18.41,.006),.0085,cb);stick('铅笔',(.98,-18.60,.004),(.86,-18.46,.012),.0036,flat('铅笔黄',(.60,.33,.03),.4))
for a,b in(((.76,-18.63,0),(.80,-18.50,.004)),((.88,-18.82,.003),(.80,-18.90,0)),((.755,-18.70,.002),(.79,-18.80,.004))):stick('搅拌棒',a,b,.0022,wd,8)
for x,y,a in((.835,-18.565,.4),(.845,-18.55,1.0),(.775,-18.87,2.)):lathe('电池',((0,0),(.0065,0),(.0070,.0006),(.0070,.047),(.0062,.048),(.0027,.048),(.0027,.0495),(0,.0495)),ba,(x,y,top(x,y)+.0105),(math.pi/2,0,a),24)

V=[];F=[]
for i in range(1500):
    x=rd.uniform(.70,1.08);y=rd.gauss(-18.62,.27);s=rd.uniform(.0003,.0010)*(2.2 if rd.random()<.06 else 1);c=Vector((x,y,top(x,y,-9)+s*.5+.0002));n=len(V)
    if c.z<-1:continue
    V+=[c+Vector([rd.uniform(-1,1)*s for _ in range(3)]) for _ in range(4)];F+=[(n,n+1,n+2),(n,n+2,n+3),(n,n+3,n+1),(n+1,n+3,n+2)]
me=D.meshes.new('碎屑');me.from_pydata(V,[],F);put('碎屑',me,[flat('碎屑',(.42,.30,.17),.9)],smooth=False)

q=Mat('干咖啡渍');tc=q.n('TexCoord');d=q.n('VectorMath',operation='DISTANCE');q.set(d,_0=tc.outputs['UV'],_1=(.5,.5,0));nz=q.noise(tc.outputs['Object'],45,5);dv=q.math('ADD',d.outputs['Value'],q.math('MULTIPLY',q.math('SUBTRACT',nz,.5),.05))
al=q.math('ADD',q.math('MULTIPLY',q.ramp(q.math('ABSOLUTE',q.math('SUBTRACT',dv,.40)),.0,.03,1,0),q.ramp(nz,.35,.6)),q.math('MULTIPLY',q.ramp(dv,.36,.42,1,0),.22),clamp=True)
b=q.n('BsdfPrincipled');q.set(b,Base_Color=(.16,.085,.035,1),Roughness=.22);tp=q.n('BsdfTransparent');mx=q.n('MixShader');q.set(mx,_0=al,_1=tp.outputs[0],_2=b.outputs[0]);q.end(mx.outputs[0])
for x,y,R_ in((.775,-18.60,.047),(.86,-18.70,.046),(.74,-18.52,.044),(.96,-18.85,.046),(.80,-18.30,.045),(.83,-18.62,.05)):put('咖啡渍',grid('咖啡渍',16,16,lambda u,v:(x+(u-.5)*2*R_,y+(v-.5)*2*R_,top(x+(u-.5)*2*R_,y+(v-.5)*2*R_)+.0009)),[q.m])

for x,y,s,a in((.99,-18.55,1.0,.4),(.745,-18.90,.8,2.),(.97,-19.03,1.1,4.)):
    o=D.objects['揉皱餐巾'].copy();S.collection.objects.link(o);o.parent=None;bb=[o.matrix_basis@Vector(c) for c in o.bound_box];o.matrix_world=Matrix.Translation((x,y,top(x,y)+.002))@Matrix.Rotation(a,4,'Z')@Matrix.Scale(s*.10/max(max(o.data.vertices,key=lambda v:v.co.length).co.length*2,1e-4),4)

def cable(P,r,mat):
    c=D.curves.new('充电线','CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=3;sp_=c.splines.new('NURBS');sp_.points.add(len(P)-1)
    for p_,q_ in zip(sp_.points,P):p_.co=(*q_,1)
    sp_.use_endpoint_u=True;sp_.order_u=4;c.materials.append(mat);o=D.objects.new('充电线',c);S.collection.objects.link(o);return o
def tz(x,y,h=.004):return (x,y,top(x,y)+h)
cable([tz(.83,-18.50,.012),tz(.88,-18.46),tz(.93,-18.52,.012),tz(.92,-18.62,.014),tz(.84,-18.665,.010),tz(.77,-18.66,.012),tz(.735,-18.58,.006),(.69,-18.545,.13),(.655,-18.535,.04),(.645,-18.55,-.06),(.62,-18.57,-.20)],.0017,flat('白线',(.50,.49,.45),.45))
cable([tz(1.0,-18.35),tz(.92,-18.33),tz(.86,-18.38,.01),tz(.88,-18.44,.012),tz(.80,-18.43,.008),(.715,-18.475,.15),(.652,-18.48,.09),(.648,-18.475,-.05),(.60,-18.50,-.25)],.0021,cb)
