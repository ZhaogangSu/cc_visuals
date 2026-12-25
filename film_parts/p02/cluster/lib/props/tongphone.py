"""render script"""
import bpy,math,random,json
from mathutils import Vector,Matrix
from props import redmi as R
from props.redmi import mm,TX,_N,_c,_kid,_curves,_loft,_prism,_ol,_cut,_part,_disc,_mesh,_empty,_plain,_ink,_S,_T,point,lux,buzz
D=bpy.data; W_,H_=1080,2400; U=json.load(open(TX+'tong_ui.json'))
SPEC={'tong':dict(w=73.9,h=159.3,t=7.8,r=9.5,sw=68.2,sh=151.5,sy=.5,sr=7.2,base=1.2,cols=W_,nits=160)}
STATE={'list':0,'dial':1,'talk':2,'dialnum':3,'talknum':4}
_l=lambda *a:_c(*[(v/255/12.92 if v<=10 else ((v/255+.055)/1.055)**2.4) for v in a])
COL={'玫红':((.46,.070,.135),(.60,.17,.23)),'淡粉':((.72,.43,.42),(.78,.55,.52)),'奶白':((.74,.68,.57),(.80,.76,.68))}

class _G(_N):
    """render script"""
    def __init__(s,name,ins):
        s.g=s.t=D.node_groups.new(name,'ShaderNodeTree'); [s.g.interface.new_socket(k,in_out='INPUT',socket_type='NodeSocketFloat') for k in ins]
        s.g.interface.new_socket('色',in_out='OUTPUT',socket_type='NodeSocketColor'); s.i=s.t.nodes.new('NodeGroupInput').outputs; s.o=s.t.nodes.new('NodeGroupOutput')
def _sel(N,k,a,b): return N.M('MULTIPLY_ADD',N.M('SUBTRACT',b,a),k,a)
def _tap(N,f,x,y,w,h,data=False):
    t=N.img(f,data); N.t.links.new(N.n('CombineXYZ',{0:N.M('DIVIDE',x,w),1:N.M('SUBTRACT',1,N.M('DIVIDE',y,h))}).outputs[0],t.node.inputs[0]); return t
def _pixels():
    """render script"""
    g=D.node_groups.get('屏机_佟瑶画面')
    if g: return g
    N=_G('屏机_佟瑶画面',('X','Y','态','滚','秒','点')); x,y,st,ro,se,dt=N.i[:6]; M=N.M; HE,RO,BO=U['HEAD'],U['ROW'],U['BOT']; lt=lambda a,b:M('LESS_THAN',a,b); ge=lambda a,b:M('SUBTRACT',1,lt(a,b))

    yl=M('ADD',M('SUBTRACT',y,HE),M('ROUND',M('MULTIPLY',ro,RO))); r=M('FLOOR',M('DIVIDE',yl,RO)); ry=M('SUBTRACT',yl,M('MULTIPLY',r,RO)); top,bot=lt(y,HE),ge(y,H_-BO); body=M('MULTIPLY',M('SUBTRACT',1,top),M('SUBTRACT',1,bot))
    yy=_sel(N,bot,_sel(N,top,M('ADD',ry,340),y),M('ADD',y,600-(H_-BO))); a=_tap(N,'tong_列表.jpg',x,yy,1080,1200)
    b=_tap(N,'tong_时间.jpg',M('ADD',M('SUBTRACT',x,540),M('MULTIPLY',M('MODULO',M('MAXIMUM',r,0),3),540)),M('ADD',M('MULTIPLY',M('FLOOR',M('DIVIDE',r,3)),RO),ry),1620,1980)
    c=N.mix(M('MULTIPLY',body,ge(x,540)),a,b); c=N.mix(M('MULTIPLY',body,M('MAXIMUM',lt(r,-.5),M('GREATER_THAN',r,U['NR']-.5))),c,_c(0,0,0))

    p=N.mix(ge(y,1200),N.mix(M('GREATER_THAN',st,2.5),_tap(N,'tong_通话上.jpg',x,y,1080,1200),_tap(N,'tong_号码上.jpg',x,y,1080,1200)),_tap(N,'tong_通话下.jpg',x,M('SUBTRACT',y,1200),1080,1200)); talk=M('MAXIMUM',M('COMPARE',st,2,.1),M('COMPARE',st,4,.1)); SY,TY,CW,CH=U['SY'],U['TY'],U['CW'],U['CH']; x0=540-CW*5/2
    k=M('FLOOR',M('DIVIDE',M('SUBTRACT',x,x0),CW)); s=M('FLOOR',M('ADD',se,.0005)); dg=[M('MODULO',M('FLOOR',M('DIVIDE',s,600)),10),M('MODULO',M('FLOOR',M('DIVIDE',s,60)),10),10,M('FLOOR',M('DIVIDE',M('MODULO',s,60),10)),M('MODULO',s,10)]
    ch=0
    for i,v in enumerate(dg): ch=M('ADD',ch,M('MULTIPLY',v,M('COMPARE',k,i,.1)))
    tm=M('MULTIPLY',M('MULTIPLY',ge(y,TY),lt(y,TY+CH)),M('MULTIPLY',ge(x,x0),lt(x,x0+5*CW))); l1=M('MULTIPLY',ge(y,150),lt(y,290)); l0=M('MULTIPLY',ge(y,SY),lt(y,SY+140))
    sx=_sel(N,M('MULTIPLY',talk,tm),x,M('ADD',M('MULTIPLY',ch,CW),M('SUBTRACT',M('SUBTRACT',x,x0),M('MULTIPLY',k,CW)))); sy=_sel(N,talk,M('SUBTRACT',y,SY),_sel(N,tm,M('SUBTRACT',y,10),M('ADD',M('SUBTRACT',y,TY),280)))
    on=_sel(N,talk,M('MULTIPLY',l0,lt(x,M('ADD',681,M('MULTIPLY',dt,26)))),M('MAXIMUM',l1,tm)); w=N.n('SeparateColor',{0:_tap(N,'tong_字.png',sx,sy,1080,512,True)}).outputs[0]
    p=N.mix(M('MULTIPLY',on,w),p,N.mix(M('MULTIPLY',talk,tm),_l(190,190,198),_c(1,1,1))); N.t.links.new(N.mix(M('GREATER_THAN',st,.5),c,p),N.o.inputs[0]); return N.g
def _screen(S,rad,lens,width):
    """render script"""
    N=_N('发光_tong'); M=N.M; val=lambda n:N.n('Value',name=n,label=n).outputs[0]; bl,V=val('亮'),[val(n) for n in('态','滚','秒','点')]; g=_pixels(); uv=N.n('SeparateXYZ',{0:N.n('UVMap').outputs[0]}).outputs; px=M('MULTIPLY',uv[0],W_); py=M('MULTIPLY',M('SUBTRACT',1,uv[1]),H_)
    pit=S['sw']*mm/W_; foot=36/lens/width; near,far=pit/3/foot,pit/1.8/foot; ga=N.R(N.n('CameraData').outputs['View Distance'],near,far,1,0)
    def tap(x,y):
        q=N.n('Group'); q.node_tree=g
        for i,v in enumerate((_sel(N,ga,px,x),_sel(N,ga,py,y),*V)): N.set(q.inputs[i],v)
        return N.n('SeparateColor',{0:q.outputs[0]}).outputs
    ab=lambda v:M('ABSOLUTE',v); par=lambda a,b:ab(M('MODULO',M('ADD',a,b),2))
    i,j=M('FLOOR',px),M('FLOOR',py); gx,gy=M('ADD',i,.5),M('ADD',j,.5); dx,dy=M('SUBTRACT',px,gx),M('SUBTRACT',py,gy); s=M('MULTIPLY_ADD',par(i,j),2,-1); d2=M('MULTIPLY',dy,s); e=M('SQRT',M('ADD',M('POWER',ab(M('DIVIDE',M('ADD',dx,d2),1.414*.19)),2),M('POWER',ab(M('DIVIDE',M('SUBTRACT',dx,d2),1.414*.27)),2)))
    a,b=M('ROUND',px),M('ROUND',py); dm=M('ADD',ab(M('SUBTRACT',px,a)),ab(M('SUBTRACT',py,b))); blue=par(a,b)
    G=M('MULTIPLY',N.R(e,1.14,.86),1/(math.pi*.19*.27)); rr=M('MULTIPLY',M('MULTIPLY',N.R(dm,.36,.30),M('SUBTRACT',1,blue)),1/.109); bb=M('MULTIPLY',M('MULTIPLY',N.R(dm,.43,.37),blue),1/.160)
    A,B=tap(gx,gy),tap(a,b); full=lambda c,m:M('MULTIPLY',c,_sel(N,ga,1,m)); col=N.n('CombineColor',{0:full(B[0],rr),1:full(A[1],G),2:full(B[2],bb)}).outputs[0]
    f=N.n('LayerWeight',{0:.5}).outputs['Facing']; lp=N.n('LightPath'); st=M('MULTIPLY',M('MULTIPLY',bl,rad),N.R(f,.3,1,1,.55)); st=M('MULTIPLY',st,M('SUBTRACT',1,M('MAXIMUM',lp.outputs['Is Diffuse Ray'],lp.outputs['Is Volume Scatter Ray'])))
    m=N.done(N.pbr(Base_Color=_c(.004,.0042,.005),Roughness=.22,Emission_Color=col,Emission_Strength=st,**{'Specular_IOR_Level':.12}).outputs[0]); m.cycles.emission_sampling='NONE'; m['格']=(near,far); return m
def _glass():
    """render script"""
    N=_N('盖板玻璃'); uv=N.n('SeparateXYZ',{0:N.n('UVMap').outputs[0]}).outputs; x,y=uv[0],N.M('SUBTRACT',1,uv[1]); k=N.M('GREATER_THAN',y,.5)
    t=N.n('SeparateColor',{0:N.mix(k,_tap(N,'tong_油上.jpg',x,N.M('MULTIPLY',y,2),1,1,True),_tap(N,'tong_油下.jpg',x,N.M('SUBTRACT',N.M('MULTIPLY',y,2),1),1,1,True))}).outputs; g,d=t[0],t[2]
    fr=N.n('Fresnel',{'IOR':1.5}).outputs[0]; re=N.n('BsdfRefraction',{0:_c(1,1,1),'Roughness':0,'IOR':1.5}).outputs[0]; sh=N.n('BsdfGlossy',{0:_c(1,1,1),'Roughness':N.M('MULTIPLY_ADD',g,.12,.018)}).outputs[0]; so=N.n('BsdfGlossy',{0:_c(.95,.97,1),'Roughness':.24}).outputs[0]
    b=N.ms(fr,re,N.ms(N.M('MULTIPLY',N.M('POWER',g,1.4),.28,clamp=True),sh,so)); b=N.ms(N.M('MULTIPLY',g,.005),b,N.n('BsdfDiffuse',{0:_c(.62,.60,.55)}).outputs[0]); return N.done(N.ms(N.M('MULTIPLY',N.M('POWER',d,1.3),.15,clamp=True),b,N.n('BsdfDiffuse',{0:_c(.40,.38,.35)}).outputs[0]))
def _silicone(S,kind):
    """render script"""
    a,wh=COL[kind]; w,h=S['w']+3,S['h']+3; N=_N('硅胶壳_'+kind); M=N.M; o=N.n('SeparateXYZ',{0:N.n('TexCoord').outputs['Object']}).outputs; ax,ay=M('ABSOLUTE',o[0]),M('ABSOLUTE',o[1])
    big,mid,fine=N.noise(45,5,.6),N.noise(330,5,.68),N.noise(5200,2,.5); ed=M('MAXIMUM',N.R(ax,w*.44*mm,w*.497*mm),N.R(ay,h*.465*mm,h*.4985*mm)); cor=M('MULTIPLY',N.R(ax,w*.34*mm,w*.49*mm),N.R(ay,h*.425*mm,h*.495*mm)); up=N.R(o[2],7.6*mm,9.7*mm)
    wear=N.R(M('MULTIPLY_ADD',cor,.36,M('MULTIPLY_ADD',M('MULTIPLY',ed,up),.10,mid)),.55,.78); dirt=M('MULTIPLY',N.R(M('MULTIPLY_ADD',big,.55,M('MULTIPLY',mid,.5)),.48,.68),M('MULTIPLY_ADD',ed,.45,.18))
    c=N.mix(big,_c(*[v*.86 for v in a]),_c(*[v*1.1 for v in a])); c=N.mix(M('MULTIPLY',wear,.72),c,_c(*wh)); c=N.mix(dirt,c,_c(.075,.066,.060)); lint=N.R(N.noise(2300,2,.5,None,(1,.12,.6)),.70,.78); c=N.mix(M('MULTIPLY',lint,.35),c,_c(.52,.49,.46))
    r=M('ADD',M('MULTIPLY_ADD',big,-.16,.62),M('MULTIPLY',wear,.10)); r=M('SUBTRACT',r,M('MULTIPLY',ed,M('MULTIPLY',big,.22))); sc=N.noise(800,2,.5,None,(1,.04,.3)); bp=N.n('Bump',{'Strength':.35,'Distance':.00006,'Height':M('ADD',fine,M('ADD',M('MULTIPLY',mid,1.2),M('MULTIPLY',N.R(sc,.62,.7),-.6)))}).outputs[0]
    return N.done(N.pbr(Base_Color=c,Roughness=r,Normal=bp,**{'Subsurface_Weight':.18,'Subsurface_Radius':(1.,.35,.3),'Subsurface_Scale':.0009,'IOR':1.41,'Sheen_Weight':.12,'Sheen_Roughness':.5}).outputs[0])
def _frame():
    N=_N('边框_tong'); n=N.noise(300,4); return N.done(N.pbr(Base_Color=_c(.46,.44,.48),Roughness=N.M('MULTIPLY_ADD',n,.2,.24),Metallic=.85).outputs[0])
def _decal():
    N=_N('贴纸'); i=N.img('tong_贴纸.png'); return N.done(N.ms(i.node.outputs['Alpha'],N.n('BsdfTransparent').outputs[0],N.pbr(Base_Color=i,Roughness=.42).outputs[0]))

def _tube(V,F_,P,rad,q=6,close=True):
    """render script"""
    P=[Vector(p) for p in P]; b=len(V); n=None
    for i,p in enumerate(P):
        t=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized(); n=(n or t.orthogonal()); n=(n-t*n.dot(t)).normalized(); m=t.cross(n); r=rad if not hasattr(rad,'__len__') else rad[i]; V+=[tuple((p+(n*math.cos(6.2832*j/q)+m*math.sin(6.2832*j/q))*r)*mm) for j in range(q)]
    for i in range(len(P)-1): F_+=[(b+i*q+j,b+i*q+(j+1)%q,b+(i+1)*q+(j+1)%q,b+(i+1)*q+j) for j in range(q)]
    if close: F_+=[tuple(range(b,b+q))[::-1],tuple(range(b+(len(P)-1)*q,b+len(P)*q))]
def _spline(K,n=14):
    K=[Vector(k) for k in K]; o=[]
    for i in range(len(K)-1):
        a,b,c,d=K[max(0,i-1)],K[i],K[i+1],K[min(len(K)-1,i+2)]
        for j in range(n): u=j/n; o.append(b+.5*u*(c-a+u*(2*a-5*b+4*c-d+u*(3*(b-c)+d-a))))
    return o+[K[-1]]
def _twist(V,F_,P,r=.42,off=.40,lay=3.1,q=8,strands=3,ph=0):
    """render script"""
    P=[Vector(p) for p in P]; s=0; n=None; C=[]
    for i,p in enumerate(P):
        t=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized(); n=n or t.orthogonal(); n=(n-t*n.dot(t)).normalized(); s+=(p-P[i-1]).length if i else 0; C.append((p,n.copy(),t.cross(n),s))
    for k in range(strands): _tube(V,F_,[p+(a*math.cos(x)+b*math.sin(x))*off for p,a,b,s in C for x in[ph+6.2832*(k/strands+s/lay)]],r,q)
def _cord(S,B,zc):
    """render script"""
    N=_N('红绳'); f=N.noise(3000,3,.6); o=N.n('TexCoord').outputs['Object']; m=N.done(N.pbr(Base_Color=N.mix(N.noise(240,4),_c(.30,.012,.012),_c(.46,.040,.030)),Roughness=.85,Normal=N.n('Bump',{'Strength':.5,'Distance':.0001,'Height':f}).outputs[0],**{'Sheen_Weight':.5,'Sheen_Roughness':.4}).outputs[0])
    y0=-S['h']/2; V=[];F_=[]; x=-S['w']/2+13; R_=random.Random(8); kn=Vector((x-1.5,y0-11,1.7))
    for sx,ph in((-2.1,0),(2.1,2)): _twist(V,F_,_spline([(x+sx*.8,y0+1.6,zc),(x+sx,y0-1.9,zc-.1),(x+sx*.8,y0-5,zc-2.0),(kn.x+sx*.3,kn.y+2.2,1.9),tuple(kn)]),ph=ph)
    def knot(c,s,a):
        P=[]
        for i in range(61): u=6.2832*i/60; P.append((c[0]+s*(math.sin(u)+1.5*math.sin(2*u))*.62*math.cos(a)-s*(math.cos(u)-1.5*math.cos(2*u))*.5*math.sin(a),c[1]+s*(math.sin(u)+1.5*math.sin(2*u))*.62*math.sin(a)+s*(math.cos(u)-1.5*math.cos(2*u))*.5*math.cos(a),c[2]-s*math.sin(3*u)*.55))
        _twist(V,F_,P,ph=1)
    knot((kn.x,kn.y,1.95),1.15,.4); E=Vector((x-27,y0-23,.95)); _twist(V,F_,_spline([(kn.x,kn.y,1.6),(kn.x-1.5,kn.y-5,.95),(x-7,y0-22.5,.95),(x-16,y0-26,.95),(x-23,y0-24.5,.95),tuple(E)])); knot((E.x,E.y,1.7),1.0,2.0)
    for i in range(46):
        a=math.radians(R_.gauss(150,24)); l=R_.uniform(5,9.5); z=R_.uniform(.15,1.6); p=[(E.x+math.cos(a)*l*u+R_.gauss(0,.12),E.y+math.sin(a)*l*u+l*u*u*R_.uniform(-.12,.18),.08+z*(1-u)**1.3) for u in(0,.2,.4,.6,.8,1)]; _tube(V,F_,p,R_.uniform(.05,.09),4)
    for i in range(90): p=Vector(V[R_.randrange(len(V)-1200)])/mm; d=Vector((R_.gauss(0,1),R_.gauss(0,1),R_.gauss(.4,.7))).normalized(); l=R_.uniform(.3,.9); q=p+d*l; q.z=max(q.z,.05); _tube(V,F_,[tuple(p),tuple((p+q)/2+Vector((R_.gauss(0,.08),)*3)),tuple(q)],.014,3)
    V=[(x,y,max(z,.03*mm)) for x,y,z in V]; return _mesh('红绳',V,F_,m,B,sharp=1.2)
def _dust(S,B,z1):
    """render script"""
    R_=random.Random(33); V=[];F_=[]; hw,hh=S['w']/2-1.6,S['h']/2-1.6; m=_plain('浮灰',(.42,.40,.37),.9)
    for i in range(420):
        x,y=R_.uniform(-hw,hw),R_.uniform(-hh,hh)
        if i%3==0:
            if R_.random()<.6: x=math.copysign(hw-abs(R_.gauss(0,.9)),x)
            else: y=math.copysign(hh-abs(R_.gauss(0,.9)),y)
        s=min(.085,.012+R_.expovariate(1/.016)); b=len(V); V+=[((x+s*dx*R_.uniform(.6,1.3))*mm,(y+s*dy*R_.uniform(.6,1.3))*mm,(z1+max(0,s*(dz+.55)))*mm) for dx,dy,dz in((1,0,0),(0,1,0),(-1,0,0),(0,-1,0),(0,0,.8),(0,0,-.55))]; F_+=[(b+a,b+c,b+d) for a,c,d in((0,1,4),(1,2,4),(2,3,4),(3,0,4),(1,0,5),(2,1,5),(3,2,5),(0,3,5))]
    for i in range(30):
        x,y=(R_.uniform(-hw,hw),R_.uniform(-hh,hh)) if i%2 else (math.copysign(hw-.4,R_.random()-.5),R_.uniform(-hh,hh)); a=R_.uniform(0,6.28); st=R_.uniform(.1,.32); lift=R_.uniform(.02,.28); n=9; P=[]; bend=R_.gauss(0,.22)
        for j in range(n): P.append((x,y,z1+.012+lift*math.sin(math.pi*j/(n-1))**2)); a+=bend+R_.gauss(0,.12); x=max(-hw,min(hw,x+math.cos(a)*st)); y=max(-hh,min(hh,y+math.sin(a)*st))
        _tube(V,F_,P,R_.uniform(.006,.012),4)
    o=_mesh('灰',V,F_,m,B,sharp=.6); return o

def build(loc=(0,0,0),rz=0,kind='tong',state=None,nits=None,K=125,lens=50,width=1920,crack=True,case='玫红',cord=True,lint=True,**k):
    """render script"""
    if kind not in SPEC: raise ValueError(f'tongphone.build：只有 {list(SPEC)}，红米和翁老板那部在 redmi.py')
    if case not in COL: raise ValueError(f'tongphone.build：case 只有 {list(COL)}')
    if k: raise TypeError(f'tongphone.build：不认识的参数 {list(k)}')
    S=dict(SPEC[kind]); w,h,t,r,b0=S['w'],S['h'],S['t'],S['r'],S['base']; z1=b0+t; nits=nits or S['nits']; rad=nits/K; e=_empty('手机_'+kind,None,loc); e.rotation_euler=(0,0,rz); B=_empty('身',e)
    fm=_frame(); ink=_ink(); hole=_plain('孔里',(.004,.004,.004),.9); metal=_plain('金属件',(.42,.41,.39),.34,Metallic=1.); zc=b0+t*.46; circ=lambda q,x=0,y=0,n=20:[(x+q*math.cos(6.2832*i/n),y+q*math.sin(6.2832*i/n)) for i in range(n)]
    EY,EW,EH=h/2-1.75,11.5,.95; slot=_ol(EW,EH,EH/2-.01,0,EY,10)
    fr=_loft('机身',w,h,r,[(2.2,b0),(1.0,b0+.25),(.35,b0+.9),(0,b0+2.),(0,z1-2.),(.16,z1-1.2),(.45,z1-.72),(.70,z1-.60),(.78,z1-.80),(.80,z1-1.3)],fm,B,n_=16)
    _cut(fr,[_prism(_ol(9.0,3.25,1.6,0,0,8),_S(-h/2,zc),-7,3)]+[_prism(circ(.55,x),_S(-h/2,zc),-3,3) for x in[13+2.1*i for i in range(6)]]+[_prism(circ(.5,-10),_S(-h/2,zc),-3,3),_prism(slot,Matrix.Identity(4),z1-3.2,z1+1)])
    _part('接口舌',6.7,.7,4.4,_plain('接口黑胶',(.012,.012,.013),.5),_S(-h/2+5.2,zc),.3,B)
    for s in(1,-1): _part('接口触点',5.6,.06,3.4,metal,_S(-h/2+4.6,zc+s*.38),.02,B)
    side=lambda y,sx:Matrix.Translation((sx*w/2*mm,y*mm,zc*mm))@Matrix.Rotation(sx*math.pi/2,4,'Y')@Matrix.Rotation(math.pi/2,4,'Z')

    zp=z1-.52; pn=_loft('面板',w-1.9,h-1.9,r-.95,[(0,z1-1.3),(0,zp)],ink,B,n_=16); gw,gh=w-1.6,h-1.6
    gl=_loft('玻璃',gw,gh,r-.8,[(.06,z1-.60),(0,z1-.52),(0,z1-.36),(.06,z1-.25),(.20,z1-.145),(.45,z1-.06),(.85,z1-.014),(1.4,z1)],_glass(),B,n_=16,sharp=1.2,uv=(gw*mm,gh*mm,0)); _cut(pn,[_prism(slot,Matrix.Identity(4),z1-3.,z1+1)])
    _ear(slot,EW,EH,EY,z1,B,metal,hole); _empty('听筒口',B,(0,EY*mm,z1*mm)); _slot(gl,slot,z1,(gw,gh))
    sy=S['sy']; P=_ol(S['sw'],S['sh'],S['sr'],0,sy); sm=_screen(S,rad,lens,width); zs=zp+.010; sc=_mesh('屏',[(x*mm,y*mm,zs*mm) for x,y in P],[tuple(range(len(P)))],sm,B,uv=(S['sw']*mm,S['sh']*mm,sy*mm)); cy=sy+S['sh']/2-4.5; _disc('前摄黑圈',1.95,cy,zs+.008,ink,B); _disc('前摄镜片',.95,cy,zs+.014,_plain('镜片',(.004,.006,.014),.12),B)

    ix,iy,iw,ih=-w/2+15.5,h/2-19.5,21,27; ln=_plain('镜片',(.004,.006,.014),.12); _loft('摄像头台',iw,ih,6,[(.4,b0-.62),(.1,b0-.52),(0,b0-.3),(0,b0+.3)],fm,B,ix,iy)
    for dx,dy,q in((-3.6,6.4,4.3),(-3.6,-5.4,4.3)):
        for n,q_,z_,m_ in(('镜头圈',q,b0-.66,metal),('镜头玻璃',q-.6,b0-.67,ln)): _disc(n,q_,iy+dy,z_,m_,B,ix+dx,True)
    _disc('闪光灯',1.5,iy+7,b0-.66,_plain('闪光灯',(.75,.70,.42),.3),B,ix+6,True)

    sm_=_silicone(S,case); o=_loft('软壳',w,h,r,[(2.4,.06),(1.2,.12),(.3,.42),(-.55,1.2),(-1.2,2.4),(-1.47,4.4),(-1.47,7.4),(-1.40,8.8),(-1.22,9.42),(-.92,9.76),(-.52,9.90),(-.10,9.86),(.24,9.66),(.42,9.36),(.44,9.06),(.40,8.72),(.05,8.35),(-.04,7.6),(-.04,4.),(.02,2.95),(.36,1.95),(1.0,1.4),(2.2,1.17)],sm_,B,n_=16,bulge=.45)
    hx=-w/2+13; _cut(o,[_prism(_ol(12.4,6.4,2.8,0,0,8),_S(-h/2,zc),-2.5,4),_prism(_ol(14.5,2.6,1.2,18.2,0,8),_S(-h/2,zc),-2.5,4),_prism(circ(.9,-10),_S(-h/2,zc),-2.5,4),_prism(circ(1.05,hx-2.1),_S(-h/2,zc),-.9,4),_prism(circ(1.05,hx+2.1),_S(-h/2,zc),-.9,4),_prism(_ol(iw+1.4,ih+1.4,6.6,ix,iy,8),Matrix.Identity(4),-1,1.6)])
    for v in o.data.vertices:
        x,y,z=v.co/mm; q=max(0,(z-6)/3.9)
        if x>w/2-2: v.co.x+=.55*mm*q*math.exp(-((y-24)/22)**2)
        if x<-w/2+9 and y<-h/2+9: v.co.z+=.35*mm*q; v.co.x-=.25*mm*q
        v.co.z+=q*mm*.07*(math.sin(y*.13+.6)+math.sin(x*.21+y*.04))
    o.data.update()
    for y,l in((20,10),(41,20)): _part('壳上按键',l,3.4,.55,sm_,side(y,1)@Matrix.Translation((0,0,1.42*mm)),1.5,B)
    a=12.; q=_mesh('贴纸',[((5+sx*a)*mm,(-22+sy_*a)*mm,.035*mm) for sx,sy_ in((-1,-1),(-1,1),(1,1),(1,-1))],[(0,1,2,3)],_decal(),B); l=q.data.uv_layers.new(name='UV')
    for i,c in enumerate(((1,0),(1,1),(0,1),(0,0))): l.data[i].uv=c
    if lint: _dust(S,B,z1)
    if cord: _cord(S,B,zc)
    l=D.lights.new('屏光','AREA'); l.shape='RECTANGLE'; l.size=S['sw']*mm; l.size_y=S['sh']*mm; l.spread=math.radians(165); o=D.objects.new('屏光',l); bpy.context.scene.collection.objects.link(o); o.parent=B; o.location=(0,sy*mm,(z1+.03)*mm); o.rotation_euler=(math.pi,0,0); o.visible_camera=False; o.visible_glossy=False; o.visible_transmission=False
    e['kind']=kind; e['nits']=nits; e['K']=K; e['屏材质']=sm.name; e['屏']=(S['sw'],S['sh'],sy,zs); e['半']=(w/2+1.47,h/2+1.47); e['厚']=9.9; e['玻璃面']=z1*mm; _set(e,state or 'off'); bpy.context.view_layer.update(); return e
def _ear(slot,W,H,cy,z1,B,metal,dark):
    """render script"""
    n=len(slot); g=lambda s:[(x+math.copysign(s,x),y+math.copysign(s,y-cy)) for x,y in slot]; Q=[(g(.05),z1-.004),(g(.015),z1-.03),(g(0),z1-.07),(g(0),z1-.60),(g(.02),z1-.75)]; V=[(x*mm,y*mm,z*mm) for P,z in Q for x,y in P]
    _mesh('听筒缝',V,[(j*n+i,(j+1)*n+i,(j+1)*n+(i+1)%n,j*n+(i+1)%n) for j in range(len(Q)-1) for i in range(n)],_plain('缝壁',(.012,.013,.014),.3),B)
    pit,rad,q=.40,.15,24; z=z1-.62; V=[];F_=[]
    for iy in range(-2,3):
        for ix in range(-16,17):
            X,Y=(ix+.5*(iy%2))*pit,cy+iy*pit*math.sqrt(3)/2
            if abs(X)>W/2+.3 or abs(Y-cy)>H/2+.3: continue
            b=len(V); A=[6.2832*(j+.5)/q for j in range(q)]
            for a in A: s=pit/2/math.cos((a+math.pi/6)%(math.pi/3)-math.pi/6); V.append(((X+s*math.cos(a))*mm,(Y+s*math.sin(a))*mm,z*mm))
            for r_,z_ in((rad+.022,z),(rad+.006,z-.010),(rad,z-.028),(rad-.004,z-.10),(rad+.012,z-.16)): V+=[((X+r_*math.cos(a))*mm,(Y+r_*math.sin(a))*mm,z_*mm) for a in A]
            F_+=[(b+t*q+j,b+t*q+(j+1)%q,b+(t+1)*q+(j+1)%q,b+(t+1)*q+j) for t in range(5) for j in range(q)]
    _mesh('听筒网',V,F_,metal,B,sharp=.9); a,b=W/2+.2,H/2+.2; _mesh('听筒底',[(x*mm,(cy+y)*mm,(z-1.4)*mm) for x,y in((-a,-b),(a,-b),(a,b),(-a,b))],[(0,1,2,3)],dark,B)
    R_=random.Random(5); V=[];F_=[]
    for i in range(34):
        x=R_.uniform(-W/2+.2,W/2-.2)
        if abs(x)<.75: continue
        y=cy+R_.choice((-1,1))*H/2*R_.uniform(.45,.95); a=R_.uniform(0,6.28); P=[]
        for j in range(6): P.append((x,max(cy-H/2+.02,min(cy+H/2-.02,y)),z+.012+.05*R_.random())); a+=R_.gauss(0,.7); x+=math.cos(a)*.07; y+=math.sin(a)*.07
        _tube(V,F_,P,R_.uniform(.006,.022),4)
    _mesh('听筒灰',V,F_,_plain('浮灰',(.42,.40,.37),.9),B)
def _slot(gl,slot,z1,g):
    _cut(gl,[_prism(slot,Matrix.Identity(4),z1-1.5,z1+1)],sharp=1.2,uv=(g[0]*mm,g[1]*mm,0)); import bmesh
    bm=bmesh.new(); bm.from_mesh(gl.data); bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.normal.z<-.9],context='FACES'); bm.to_mesh(gl.data); bm.free()
def place(old,kind='tong',**k):
    """render script"""
    bpy.context.view_layer.update(); e=build(kind=kind,**k); M=old.matrix_world.normalized()
    if old.type=='MESH' and old.dimensions.z<.03: e.matrix_world=M
    else: e.matrix_world=M@Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))@Matrix.Translation((0,0,-e['厚']/2*mm))
    for o in [old,*old.children_recursive]: o.hide_render=o.hide_viewport=True
    for o in bpy.context.scene.objects:
        if o.type=='LIGHT' and o.name.split('.')[0]==old.name+'光': o.hide_render=True
    bpy.context.view_layer.update(); return e

def _watt(e,i):
    w,h,_,_=e['屏']; c=Vector(U['avg'][list(STATE)[i]]); m=max(c); return math.pi*w*h*mm*mm*e['nits']/e['K']*m,c/m
def _val(e,n): return D.materials[e['屏材质']].node_tree.nodes[n].outputs[0]
def _set(e,st,x=0):
    i=STATE.get(st,0); on=0. if st=='off' else .22 if st=='dim' else 1.; _val(e,'亮').default_value=on; _val(e,'态').default_value=i; _val(e,'滚').default_value=x if st=='list' else 0; _val(e,'秒').default_value=x if st[:4]=='talk' else 0; _val(e,'点').default_value=3; l=_kid(e,'屏光').data; p,c=_watt(e,i); l.energy=p*on; l.color=c
def show(e,keys,end=None):
    """render script"""
    keys=sorted((tuple(k) for k in keys),key=lambda k:k[0]); fps=bpy.context.scene.render.fps; end=end or bpy.context.scene.frame_end; nt=D.materials[e['屏材质']].node_tree; l=_kid(e,'屏光').data
    for k in keys:
        if k[1] not in STATE and k[1] not in('off','dim'): raise ValueError(f'tongphone.show：没有状态 {k[1]!r}，有 off dim {" ".join(STATE)}')
    nt.animation_data_clear(); l.animation_data_clear()
    def key(n,f,v): s=_val(e,n); s.default_value=v; s.keyframe_insert('default_value',frame=f)
    def lit(f,a,i): key('亮',f,a); p,c=_watt(e,i); l.energy=p*a; l.color=c; l.keyframe_insert('energy',frame=f); l.keyframe_insert('color',frame=f)
    lev,i,ro=0.,0,0.
    for j,k in enumerate(keys):
        f,st=k[:2]; x=k[2] if len(k)>2 else None; t={'off':0.,'dim':.22}.get(st,1.); ni=STATE.get(st,i); b=keys[j+1][0] if j+1<len(keys) else end+1
        if not j and st in('off','dim'): ni=next((STATE[q[1]] for q in keys if q[1] in STATE),0)
        if j: lit(f-1,lev,i)
        key('态',f,ni)
        if not j or t==lev: lit(f,t,ni)
        elif t>lev: lit(f,lev+(t-lev)*.55,ni); lit(f+1,t,ni)
        else: lit(f,lev+(t-lev)*.6,ni); lit(f+1,t,ni)
        if st=='list':
            ro=ro if x is None else float(x); key('滚',f,ro)
            if j+1<len(keys) and keys[j+1][1]!='list': key('滚',b,ro)
        if st[:4]=='talk': key('秒',f,float(x or 0)); key('秒',b,float(x or 0)+(b-f)/fps)
        if st[:4]=='dial':
            for q,g in enumerate(range(f,b,9)): key('点',g,(q+1)%4)
        lev,i=t,ni
    for idb in(nt,l):
        for c in _curves(idb):
            n='滚' if '"滚"' in c.data_path else 'C' if '"态"' in c.data_path or '"点"' in c.data_path else 'L'
            for p in c.keyframe_points: p.interpolation={'滚':'BEZIER','C':'CONSTANT','L':'LINEAR'}[n]; p.handle_left_type=p.handle_right_type='AUTO_CLAMPED'
    return e
