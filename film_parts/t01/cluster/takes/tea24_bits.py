"""render script"""
import bpy,math,random
from mathutils import Vector as V, Matrix, noise
pi=math.pi; Z0=.7352
def smooth(o): [setattr(p,'use_smooth',True) for p in o.data.polygons]; return o
def mesh(T,n,vs,fs,m,par=None,sm=True):
    me=bpy.data.meshes.new(n); me.from_pydata(vs,[],fs)
    for x in(m if isinstance(m,list) else [m]): me.materials.append(x)
    o=T.link(bpy.data.objects.new(n,me),par); return smooth(o) if sm else o
def tube(T,n,P,r,m,par=None,cyc=False,res=6):
    c=bpy.data.curves.new(n,'CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=res; c.resolution_u=10; c.use_fill_caps=True; s=c.splines.new('NURBS'); s.points.add(len(P)-1); s.order_u=4; s.use_endpoint_u=not cyc; s.use_cyclic_u=cyc
    for p,q in zip(s.points,P): p.co=(*q,1)
    c.materials.append(m); return T.link(bpy.data.objects.new(n,c),par)
def rbox(T,n,sz,m,loc=(0,0,0),par=None,bev=.0015,seg=3):
    x,y,z=[a/2 for a in sz]; o=mesh(T,n,[(a*x,b*y,c*z) for a in(-1,1) for b in(-1,1) for c in(-1,1)],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m,par,False); o.location=loc; b=o.modifiers.new('B','BEVEL'); b.width=bev; b.segments=seg; b.harden_normals=False; smooth(o); return o
def simple(T,n,a,b,rough,sc=60,metal=0,bump=.1,dist=.0004,coat=0,st=None):
    g=T.G(n); g.L.new(g.mix(g.ramp(g.noise(sc,6,.65,.6,None,st),.42,.68),a,b),g.p['Base Color']); g.L.new(g.ma('ADD',rough,g.ma('MULTIPLY',g.ma('SUBTRACT',g.noise(sc*.6,5,.65,1),.5),.35),clamp=True),g.p['Roughness']); g.p['Metallic'].default_value=metal; g.p['Coat Weight'].default_value=coat; g.L.new(g.bump(g.noise(sc*6,3,.6),bump,dist),g.p['Normal']); return g.m
def papermat(T,n,im):
    g=T.G(n); t=g.tex(T.img(im),g.tc.outputs['UV'],'EXTEND'); g.L.new(t,g.p['Base Color']); g.p['Roughness'].default_value=.72; g.L.new(g.bump(g.noise(90,5,.7),.25,.0005),g.p['Normal'])
    b=T.bsdf(g.m); tl=g.n('BsdfTranslucent'); g.L.new(t,tl.inputs[0]); mx=g.n('MixShader'); mx.inputs[0].default_value=.22; g.L.new(b.outputs[0],mx.inputs[1]); g.L.new(tl.outputs[0],mx.inputs[2]); g.L.new(mx.outputs[0],g.out.inputs[0]); return g.m
def sheet(T,n,w,l,m,loc,rz,seed,curl=.012,crumple=.0025,fold=0,ends=(1,1)):
    """render script"""
    nx,ny=16,52; vs=[];
    for j in range(ny+1):
        for i in range(nx+1):
            u,v=i/nx-.5,j/ny-.5; q=V((u*w*26+seed*3,v*l*26,seed)); z=crumple*(1+noise.noise(q)*.9+.45*abs(noise.noise(q*2.7)))+crumple*.5
            for s_,e_ in zip((-1,1),ends): z+=curl*e_*max(0,(v*s_*2-.45)/.55)**2.1*(1+.5*u*s_)
            z+=fold*max(0,1-abs(abs(v)-.17)/.09)**1.6; vs.append((u*w,v*l*(1-.03*max(0,abs(v)*2-.5)),z))
    o=mesh(T,n,vs,[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)],m); uv=o.data.uv_layers.new()
    for p in o.data.polygons:
        for li in p.loop_indices: k=o.data.loops[li].vertex_index; uv.data[li].uv=((k%(nx+1))/nx,(k//(nx+1))/ny)
    o.location=loc; o.rotation_euler.z=rz; return o
def calculator(T,loc,rz):
    """render script"""
    r=T.link(bpy.data.objects.new('计算器',None)); body=simple(T,'计算器壳',(.075,.078,.075),(.045,.044,.040),.48,45,bump=.25,dist=.0002); g=T.G('计算器键'); t=g.tex(T.img('calc.jpg'),g.tc.outputs['UV'],'EXTEND'); g.L.new(t,g.p['Base Color']); g.L.new(g.ma('ADD',.30,g.ma('MULTIPLY',g.noise(40,4),.25)),g.p['Roughness']); key=g.m
    w,l=.104,.148; P=[(-l/2,0),(-l/2,.0105),(-l/2+.004,.0135),(.030,.0185),(.040,.0205),(l/2-.004,.0290),(l/2,.0265),(l/2,0)]; n=len(P); vs=[(s*w/2,y,z) for s in(-1,1) for y,z in P]; o=mesh(T,'计算器身',vs,[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,n+i,n+(i+1)%n,(i+1)%n) for i in range(n)],body,r,False); b=o.modifiers.new('B','BEVEL'); b.width=.0022; b.segments=4; smooth(o)
    zt=lambda y:.0135+(y+l/2-.004)*(.0185-.0135)/(.030+l/2-.004); sl=math.atan(.0050/(.030+l/2-.004))
    def quad(k,x,y,z,a,b_,h,tilt):
        N=9; vs=[];fs=[]; sup=lambda t,e:(math.copysign(abs(math.cos(t))**e,math.cos(t)),math.copysign(abs(math.sin(t))**e,math.sin(t))); S=36
        for q,(sc,hh) in enumerate(((1,0),(.97,h*.75),(.93,h*.95),(.87,h),(.45,h-.0003),(.0,h-.00045))):
            for i in range(S): c,s=sup(2*pi*i/S,.42); vs.append((c*a/2*sc,s*b_/2*sc,hh))
        for q in range(5):
            for i in range(S): fs.append((q*S+i,q*S+(i+1)%S,(q+1)*S+(i+1)%S,(q+1)*S+i))
        o=mesh(T,'键',vs,fs,key,r); uv=o.data.uv_layers.new(); c0,r0=k%5,k//5
        for p in o.data.polygons:
            for li in p.loop_indices: v=o.data.vertices[o.data.loops[li].vertex_index].co; uv.data[li].uv=((c0+.5+v.x/a*.9)/5,1-((r0+.5-v.y/b_*.9)*160)/1160)
        o.location=(x,y,z); o.rotation_euler.x=tilt; return o
    for k in range(30):
        if k in(26,27,28,29): continue
        c,q=k%5,k//5; y=.022-q*.0162; quad(k,-.0385+c*.01925,y,zt(y)-.0004,.0152,.0122,.0042+.0003*math.sin(k*7),sl)
    th=math.atan2(.0085,l/2-.004-.040); lcd=T.G('计算器屏'); t=lcd.tex(T.img('calc.jpg'),lcd.tc.outputs['UV'],'EXTEND'); lcd.L.new(t,lcd.p['Base Color']); lcd.p['Roughness'].default_value=.12; lcd.p['Coat Weight'].default_value=1; a,b_=.084,.0195
    o=mesh(T,'屏',[(-a/2,-b_/2,0),(a/2,-b_/2,0),(a/2,b_/2,0),(-a/2,b_/2,0)],[(0,1,2,3)],lcd.m,r,False); uv=o.data.uv_layers.new(); [setattr(uv.data[i],'uv',q) for i,q in enumerate(((0,.012),(1,.012),(1,.165),(0,.165)))]; o.location=(0,.0555,.0252); o.rotation_euler.x=th
    fr=simple(T,'计算器屏框',(.02,.02,.02),(.035,.032,.03),.25,30)
    for sx,sy,x,y in((a+.006,.0022,0,-b_/2-.001),(a+.006,.0022,0,b_/2+.001),(.0025,b_+.004,-a/2-.0015,0),(.0025,b_+.004,a/2+.0015,0)): q=rbox(T,'屏框',(sx,sy,.0022),fr,par=r,bev=.0005,seg=2); q.matrix_basis=Matrix.Translation((0,.0555,.0252))@Matrix.Rotation(th,4,'X')@Matrix.Translation((x,y,.0002))
    r.location=loc; r.rotation_euler.z=rz; return r
def glasses(T,loc,rz):
    """render script"""
    r=T.link(bpy.data.objects.new('老花镜',None)); mt=simple(T,'镜框金属',(.52,.40,.24),(.30,.22,.13),.24,140,1); pl=simple(T,'镜腿套',(.055,.022,.012),(.03,.012,.008),.3,40,coat=.4)
    g=T.G('镜片玻璃'); g.N.remove(T.bsdf(g.m)); tr=g.n('BsdfTransparent'); tr.inputs[0].default_value=(.93,.95,.93,1); gl=g.n('BsdfGlossy'); g.L.new(g.ma('MULTIPLY',g.ramp(g.noise(55,5,.6,1.5),.48,.72),.28),gl.inputs['Roughness']); f=g.n('Fresnel'); f.inputs[0].default_value=1.5; mx=g.n('MixShader'); g.L.new(g.ma('ADD',f.outputs[0],g.ma('MULTIPLY',g.ramp(g.noise(55,5,.6,1.5),.5,.75),.05)),mx.inputs[0]); g.L.new(tr.outputs[0],mx.inputs[1]); g.L.new(gl.outputs[0],mx.inputs[2]); g.L.new(mx.outputs[0],g.out.inputs[0])
    H,W=.0165,.0255; e=.72; shape=lambda t:(math.copysign(abs(math.cos(t))**e,math.cos(t))*W*(1+.05*math.sin(t)),math.copysign(abs(math.sin(t))**e,math.sin(t))*H)
    for s in(-1,1):
        cx=s*.0335; tube(T,'镜圈',[(cx+shape(2*pi*i/28)[0]*1.03,0,H+.0018+shape(2*pi*i/28)[1]*1.03) for i in range(28)],.00085,mt,r,True)
        vs=[(cx,-.0016,H+.0018)];
        for q in(.4,.75,1.): vs+=[(cx+shape(2*pi*i/40)[0]*q,-.0016*(1-q*q),H+.0018+shape(2*pi*i/40)[1]*q) for i in range(40)]
        mesh(T,'镜片',vs,[(0,1+i,1+(i+1)%40) for i in range(40)]+[(1+q*40+i,1+(q+1)*40+i,1+(q+1)*40+(i+1)%40,1+q*40+(i+1)%40) for q in range(2) for i in range(40)],g.m,r)
        x=s*.0605; k=.006 if s>0 else -.003; tube(T,'桩头',[(cx+s*.0262,0,.0255),(x,.0005,.0262),(x+s*.0012,.004,.0262)],.0011,mt,r); tube(T,'镜腿',[(x+s*.001,.003,.0262),(x+s*.001,.03,.0245),(x+s*(.002+k),.07,.0190),(x+s*(.001+k),.095,.0150)],.00095,mt,r); tube(T,'腿套',[(x+s*(.0013+k),.088,.0162),(x+s*(.001+k),.105,.0130),(x+s*k,.122,.0070),(x+s*k,.136,.0018)],.0019,pl,r)
        tube(T,'托叶杆',[(s*.0085,.0005,.0215),(s*.0075,.005,.0220),(s*.0082,.0065,.0185)],.0005,mt,r); q=mesh(T,'鼻托',*[[(.0021*math.cos(2*pi*i/16),z_,.0055*math.sin(2*pi*i/16)) for z_ in(-.0006,.0006) for i in range(16)],[(i,(i+1)%16,16+(i+1)%16,16+i) for i in range(16)]+[tuple(range(15,-1,-1)),tuple(range(16,32))]],g.m,r); q.location=(s*.0082,.007,.0165); q.rotation_euler=(0,s*.35,s*.5)
    tube(T,'鼻梁',[(-.0085,0,.0225),(-.0045,-.0012,.0258),(.0045,-.0012,.0258),(.0085,0,.0225)],.0010,mt,r); r.location=loc; r.rotation_euler.z=rz; return r
def cable(T,P,seed=3):
    """render script"""
    R=random.Random(seed); m=simple(T,'充电线皮',(.60,.57,.50),(.36,.32,.26),.45,70); a=[V(p) for p in P]; pts=[]
    for i in range(len(a)-1):
        for k in range(5): u=k/5; p=a[i].lerp(a[i+1],u); pts.append((p.x+R.uniform(-.004,.004),p.y+R.uniform(-.004,.004),p.z+.0018+.004*max(0,noise.noise(V((i+u,seed,2))))))
    pts.append((*a[-1][:2],a[-1].z+.002)); tube(T,'充电线',pts,.0017,m); d=(a[-1]-a[-2]).normalized(); rz=math.atan2(d.y,d.x); r=T.link(bpy.data.objects.new('接头',None)); r.location=(a[-1].x,a[-1].y,Z0+.0035); r.rotation_euler.z=rz
    rbox(T,'接头壳',(.021,.0098,.0056),m,(.010,0,0),r,.0018); rbox(T,'接头铁',(.0068,.0082,.0024),simple(T,'接头镀镍',(.55,.55,.53),(.33,.31,.28),.28,200,1),(.0235,0,0),r,.0007); tube(T,'护套',[(-.012,0,-.0008),(-.006,0,-.0003),(.001,0,0)],.0027,m,r); tube(T,'胶布',[(-.022,.0002,-.0012),(-.017,0,-.0011),(-.011,0,-.0008)],.0031,simple(T,'绝缘胶布',(.02,.02,.022),(.05,.045,.04),.4,90),r); return r
def pen(T,loc,rz):
    r=T.link(bpy.data.objects.new('圆珠笔桌上',None)); g=T.G('笔杆蓝透'); g.p['Base Color'].default_value=(.03,.07,.32,1); g.p['Roughness'].default_value=.18; g.p['Coat Weight'].default_value=.6; w=simple(T,'笔白',(.62,.60,.55),(.45,.42,.36),.4,60)
    def rod(P,m,seg=20):
        vs=[(x,rr*math.cos(2*pi*i/seg),rr*math.sin(2*pi*i/seg)) for x,rr in P for i in range(seg)]; mesh(T,'笔段',vs,[(k*seg+i,(k+1)*seg+i,(k+1)*seg+(i+1)%seg,k*seg+(i+1)%seg) for k in range(len(P)-1) for i in range(seg)],m,r)
    rod([(-.066,.0001),(-.066,.0030),(-.0655,.0035),(-.040,.0038),(.045,.0038),(.0455,.0036)],g.m,6); rod([(.0455,.0036),(.058,.0024),(.0645,.0011)],w); rod([(.0645,.0008),(.0675,.0005),(.0680,.0001)],simple(T,'笔尖铜',(.6,.42,.2),(.4,.28,.13),.25,200,1)); rod([(-.0675,.0001),(-.0675,.0040),(-.067,.0044),(-.020,.0046),(-.0195,.0040)],g.m); rbox(T,'笔夹',(.036,.0024,.0011),g.m,(-.046,0,.0066),r,.0004); r.location=loc; r.rotation_euler=(.2,0,rz); return r
def bits(T):
    R=random.Random(716); D={}; B=T.B
    r1,r2,lg,nt=papermat(T,'纸条收据1','receipt1.jpg'),papermat(T,'纸条收据2','receipt2.jpg'),papermat(T,'纸条账页','ledger.jpg'),papermat(T,'纸条便条','note.jpg')
    D['收据1']=sheet(T,'收据1',.057,.167,r1,(.277,10.258,Z0),2.35,1,.020,.0016,.004,(1,.35)); D['收据2']=sheet(T,'收据2',.057,.145,r2,(-.045,10.02,Z0),-.75,2,.014,.0020,.003); D['收据3']=sheet(T,'收据3',.057,.167,r1,(-.24,10.38,Z0),.4,3,.009,.003,.006); D['收据4']=sheet(T,'收据4',.057,.145,r2,(.66,10.28,Z0),1.9,4,.02,.002,.0)
    D['账页']=sheet(T,'账页',.148,.202,lg,(.115,9.985,Z0),.20+pi,5,.002,.0008,.002,(.4,1)); D['账页2']=sheet(T,'账页2',.148,.202,lg,(-.46,10.42,Z0),-.5,6,.004,.0012)
    D['便条']=sheet(T,'便条',.076,.076,nt,(.215,10.115,Z0+.0018),3.5,7,.003,.0006,0,(0,1)); D['便条2']=sheet(T,'便条2',.076,.076,nt,(.60,10.55,Z0),2.8,8,.009,.0008,0,(1,0))
    D['计算器']=calculator(T,(.365,10.085,Z0+.0008),pi-.42); D['老花镜']=glasses(T,(-.150,10.085,Z0+.0008),.38); D['笔']=pen(T,(.165,10.060,Z0+.0075),.65)
    D['充电线']=cable(T,[(-.88,10.60,Z0),(-.62,10.585,Z0),(-.40,10.63,Z0),(-.20,10.575,Z0),(-.115,10.44,Z0),(-.165,10.31,Z0),(-.105,10.20,Z0),(-.02,10.215,Z0)])

    po=bpy.data.materials['茶瓷_托']; d=T.link(bpy.data.objects.new('瓜子碟',None)); d.location=(.512,10.262,.7706); T.lathe('碟',[(.0005,.0030),(.020,.0028),(.0215,.0003),(.0235,.0003),(.0250,.0030),(.040,.0080),(.0505,.0150),(.0515,.0162),(.0503,.0165),(.0390,.0105),(.024,.0052),(.0005,.0050)],po,d,120,seed=11)
    SD=[m for m in bpy.data.meshes if m.name.startswith('TT_壳') or m.name.startswith('瓜子壳')]
    for i in range(130):
        a,q=R.uniform(0,2*pi),R.random()**.6*.038; o=T.link(bpy.data.objects.new('碟里瓜子',R.choice(SD)),d); o.location=(q*math.cos(a),q*math.sin(a),.0072+.20*q*q*6+max(0,.016*(1-(q/.036)**2))*R.random()); o.rotation_euler=(R.uniform(-.7,.7),R.uniform(-.6,.6),a+R.uniform(0,6))
    D['瓜子碟']=d

    g=T.G('茶巾布'); wv=g.n('TexWave'); wv.inputs['Scale'].default_value=310; g.L.new(g.tc.outputs['Object'],wv.inputs['Vector']); w2=g.n('TexWave'); w2.bands_direction='Y'; w2.inputs['Scale'].default_value=310; g.L.new(g.tc.outputs['Object'],w2.inputs['Vector']); st=g.ramp(g.noise(17,5,.6,1),.46,.60); g.L.new(g.mix(st,(.33,.27,.20),(.105,.050,.022)),g.p['Base Color']); g.p['Roughness'].default_value=.9; g.p['Sheen Weight'].default_value=.4; g.L.new(g.bump(g.ma('ADD',wv.outputs[1],w2.outputs[1]),.5,.0004),g.p['Normal'])
    c=T.link(bpy.data.objects.new('茶巾',None)); c.location=(-.235,10.20,Z0)
    for k,(w,l,z,a) in enumerate(((.13,.09,0,0),(.125,.088,.0032,.03),(.12,.080,.0066,-.05),(.078,.077,.0100,.08))):
        n=36; vs=[];
        for j in range(n+1):
            for i in range(n+1): u,v=i/n-.5,j/n-.5; e_=max(abs(u),abs(v))*2; h=.0034*(1-max(0,(e_-.86)/.14)**2)+.0034*noise.noise(V((u*4+k*5,v*4,1)))+.0022*noise.noise(V((u*11,v*9+k*3,4))); vs.append((u*w+.004*noise.noise(V((v*5,k,2))),v*l+.004*noise.noise(V((u*5,k,7))),max(0,z+h if e_<.985 else z*.98)))
        o=mesh(T,'茶巾层',vs,[(j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i) for j in range(n) for i in range(n)],g.m,c); o.rotation_euler.z=a
    c.rotation_euler.z=.5; D['茶巾']=c

    fl=simple(T,'烟头滤嘴',(.62,.34,.13),(.44,.22,.08),.7,260,st=(1,1,1)); pw=simple(T,'烟头纸',(.66,.63,.56),(.42,.33,.22),.8,120); ab=simple(T,'烟头灰',(.24,.23,.22),(.05,.045,.04),.95,420,bump=.6,dist=.001)
    def rod(name,P,m,par,seg=20,sd=0): vs=[(x+(.0004*noise.noise(V((i,x*900,sd)))),rr*math.cos(2*pi*i/seg)*(1+.12*noise.noise(V((x*300,i*.6,sd)))),rr*math.sin(2*pi*i/seg)*.86) for x,rr in P for i in range(seg)]; return mesh(T,name,vs,[(k*seg+i,(k+1)*seg+i,(k+1)*seg+(i+1)%seg,k*seg+(i+1)%seg) for k in range(len(P)-1) for i in range(seg)]+[tuple(range(seg)),tuple(range(len(P)*seg-1,(len(P)-1)*seg-1,-1))],m,par)
    def butt(x,y,rz,sd): r=T.link(bpy.data.objects.new('烟头桌上',None)); rod('滤嘴',[(0,.0036),(.001,.0039),(.012,.0039),(.0195,.0038)],fl,r,sd=sd); L_=.006+.006*R.random(); rod('烟纸',[(.0193,.0039),(.0193+L_*.5,.0037),(.0195+L_,.0033)],pw,r,sd=sd); rod('烟灰',[(.0194+L_,.0032),(.021+L_,.0028),(.0225+L_,.0014)],ab,r,sd=sd); r.location=(x,y,Z0+.0037); r.rotation_euler=(R.uniform(0,6),R.uniform(-.05,.02),rz); return r
    for i,(x,y,a) in enumerate(((.272,10.150,2.2),(-.115,10.115,.6),(-.44,10.12,4.),(.565,10.18,1.))): butt(x,y,a,i)
    wd=simple(T,'火柴木',(.55,.40,.22),(.42,.29,.15),.8,80,st=(1,8,8)); bk=simple(T,'火柴焦',(.012,.011,.010),(.04,.035,.03),.9,300,bump=.5)
    for i,(x,y,a) in enumerate(((.075,10.185,.3),(.255,10.215,1.7),(-.09,10.29,2.4),(.43,10.17,.9),(.09,10.10,2.9))): r=T.link(bpy.data.objects.new('火柴',None)); rbox(T,'火柴杆',(.034,.0019,.0019),wd,par=r,bev=.0003,seg=1); q=rod('火柴头',[(.016,.0011),(.019,.0013),(.023,.0010),(.026,.0014),(.0275,.0004)],bk,r,8,i); q.rotation_euler.y=-.12; r.location=(x,y,Z0+.0012); r.rotation_euler.z=a

    cd=simple(T,'火柴盒红纸',(.40,.045,.030),(.27,.030,.022),.62,140); cw=simple(T,'火柴盒白纸',(.66,.59,.44),(.50,.42,.28),.75,110); ck=simple(T,'火柴盒灰板',(.44,.37,.28),(.33,.27,.20),.9,160); cs=simple(T,'火柴盒擦皮',(.075,.032,.022),(.04,.02,.016),.9,520,bump=.5); mh=simple(T,'火柴红头',(.36,.035,.022),(.24,.02,.016),.7,400,bump=.4)
    mb=T.link(bpy.data.objects.new('火柴盒',None)); mb.location=(-.010,10.392,Z0+.0001); mb.rotation_euler.z=2.25; w_,l_,h_=.036,.054,.0145
    rbox(T,'盒面',(l_,w_,.0006),cd,(0,0,h_-.0003),mb,.0002,2); rbox(T,'盒底',(l_,w_,.0006),cd,(0,0,.0003),mb,.0002,2); rbox(T,'盒签',(l_-.010,w_-.009,.00016),cw,(0,0,h_+.00006),mb,.00005,1)
    for sgn in(-1,1): rbox(T,'擦火柴的边',(l_,.0007,h_-.0008),cs,(0,sgn*(w_/2-.00035),h_/2),mb,.0002,2)
    dz=mesh(T,'盒签圆',[(.0085*math.cos(2*pi*i/40),.0085*math.sin(2*pi*i/40),h_+.0002) for i in range(40)],[tuple(range(40))],cd,mb)
    X0=.021; rbox(T,'抽屉底',(l_-.001,w_-.0022,.0006),ck,(X0,0,.0011),mb,.0002,2)
    for sgn in(-1,1): rbox(T,'抽屉帮',(l_-.001,.0006,.0112),ck,(X0,sgn*(w_/2-.0014),.0068),mb,.0002,2); rbox(T,'抽屉头',(.0006,w_-.0022,.0112),ck,(X0+sgn*(l_/2-.0008),0,.0068),mb,.0002,2)
    for i in range(26): r=T.link(bpy.data.objects.new('盒里火柴',None),mb); rbox(T,'杆',(.043,.0019,.0019),wd,par=r,bev=.0003,seg=1); rod('头',[(.0190,.0010),(.0205,.0016),(.0225,.0018),(.0242,.0013),(.0248,.0003)],mh,r,10,i); r.location=(X0-.0008+R.uniform(-.0012,.0005),-.0135+(i%13)*.00225,.0026+.0021*(i//13)+R.uniform(0,.0004)); r.rotation_euler.z=R.uniform(-.03,.03)
    cp=simple(T,'瓶盖漆',(.32,.035,.025),(.17,.10,.06),.34,120,.3); vs=[];n=84
    for q,(rr,z) in enumerate(((0,.0058),(.0125,.0060),(.0140,.0050),(.0148,.0025),(.0160,.0003),(.0156,.0003),(.0140,.0028),(.0125,.0052),(0,.0050))): vs+=[(rr*(1+(.045*math.cos(21*2*pi*i/n) if 3<=q<=5 else 0))*math.cos(2*pi*i/n),rr*(1+(.045*math.cos(21*2*pi*i/n) if 3<=q<=5 else 0))*math.sin(2*pi*i/n),z) for i in range(n)]
    for x,y,f in((.245,10.045,1),(-.30,10.52,0)): o=mesh(T,'瓶盖',vs,[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(8) for i in range(n)],cp); o.location=(x,y,Z0+(.0061 if f else 0)); o.rotation_euler=(pi if f else 0,.03,1)
    tm=simple(T,'纸巾团纸',(.66,.64,.59),(.52,.45,.34),.95,40)
    for x,y,s in((-.165,9.965,.024),(.70,10.56,.020)):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5,radius=1); o=bpy.context.object; o.name='纸巾团'; o.data.materials.append(tm)
        for v in o.data.vertices: p=v.co.copy(); k=1+.42*noise.noise(p*1.3+V((x*9,0,0)))-.55*abs(noise.noise(p*2.6))-.28*abs(noise.noise(p*6)); v.co=p*k*s; v.co.z=max(v.co.z*.8,-.6*s)
        smooth(o); o.location=(x,y,Z0+.6*s)
    ks=simple(T,'钥匙铜',(.50,.36,.17),(.27,.18,.08),.32,180,1); nk=simple(T,'钥匙圈',(.5,.5,.48),(.25,.23,.21),.28,200,1); k=T.link(bpy.data.objects.new('钥匙串',None)); tube(T,'圈',[(.0135*math.cos(2*pi*i/16),.0135*math.sin(2*pi*i/16),.0014) for i in range(16)],.0009,nk,k,True)
    for j,a in enumerate((.3,1.0,1.55,-.5)):
        out=[(-.004,-.011),(.010,-.012),(.018,-.0075),(.021,-.0042),(.050,-.0042),(.053,-.001),(.050,.0016),(.0475,.0034),(.0455,.0018),(.042,.0040),(.039,.0024),(.036,.0040),(.032,.0020),(.029,.0036),(.026,.0042),(.021,.0042),(.018,.0075),(.010,.012),(-.004,.011),(-.007,.005),(-.007,-.005)]; n=len(out); o=mesh(T,'钥匙',[(x,y,z) for z in(0,.0019) for x,y in out],[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],ks if j%2 else nk,k,False); b=o.modifiers.new('B','BEVEL'); b.width=.00035; b.segments=2; o.rotation_euler.z=a; o.location=(.016*math.cos(a),.016*math.sin(a),.0004+j*.0021)
    k.location=(.485,9.86,Z0); k.rotation_euler.z=2; D['钥匙']=k; return D
