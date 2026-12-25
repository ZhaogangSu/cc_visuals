"""render script"""
import bpy,os,sys,math,random
from mathutils import Vector,Matrix
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[p for p in(HERE,HERE+'/tex',os.path.dirname(HERE)) if p not in sys.path]
import pk13 as K
from mk_counter import PW,PH,WINS,BT
D=bpy.data; mm=.001
def fil(P,r,n=4):
    """render script"""
    O=[]; k=len(P)
    for i,p in enumerate(P):
        p=Vector(p); a=Vector(P[i-1])-p; b=Vector(P[(i+1)%k])-p; q=r[i] if isinstance(r,(list,tuple)) else r; an=a.angle(b); t=min(q/math.tan(an/2),a.length*.45,b.length*.45); a=p+a.normalized()*t; b=p+b.normalized()*t
        for j in range(n+1): u=j/n; O.append(tuple(a*(1-u)**2+p*2*u*(1-u)+b*u*u))
    return O
def off(P,d):
    """render script"""
    O=[]; k=len(P)
    for i in range(k):
        a,b,c=Vector(P[i-1]),Vector(P[i]),Vector(P[(i+1)%k]); u=(b-a).normalized() if (b-a).length>1e-6 else (c-b).normalized(); v=(c-b).normalized() if (c-b).length>1e-6 else u; m=(Vector((-u.y,u.x))+Vector((-v.y,v.x))); m=m.normalized() if m.length>1e-6 else Vector((-u.y,u.x)); s=d/max(.5,m.dot(Vector((-u.y,u.x)))); O.append(tuple(b+m*s))
    return O
def area(P): return sum(P[i-1][0]*P[i][1]-P[i][0]*P[i-1][1] for i in range(len(P)))/2
def slab(b,P,x0,x1,m=0,rd=2.0,seg=3):
    """render script"""
    if area(P)<0: P=P[::-1]
    R=[(x0+rd*(1-math.sin(s/seg*math.pi/2)),rd*(1-math.cos(s/seg*math.pi/2))) for s in range(seg+1)][::-1]; R=[(x0+rd*(1-math.cos(s/seg*math.pi/2)),rd*(1-math.sin(s/seg*math.pi/2))) for s in range(seg+1)]
    q=[[(x,y,z) for y,z in off(P,i)] for x,i in R]+[[(x1-(x-x0),y,z) for y,z in off(P,i)] for x,i in R[::-1]]
    k=len(P); V=[v for r in q for v in r]; F=[(j*k+i,j*k+(i+1)%k,(j+1)*k+(i+1)%k,(j+1)*k+i) for j in range(len(q)-1) for i in range(k)]; F+=[tuple(range(k))[::-1],tuple(range((len(q)-1)*k,len(q)*k))]; b.add(V,F,m); return b
def _mats():
    m=K.once; grey=(.36,.355,.32)
    return dict(body=m('钞_机身',lambda:K.worn('钞_机身',grey,.45,grain=(1500,.22),edge=(.55,(.60,.57,.48)),dirt=.85,finger=-.2,dust=.75,scratch=.4,gsize=.15,var=.2,edger=1.0,ao=9)),
     side=m('钞_侧板',lambda:K.worn('钞_侧板',(.085,.105,.13),.42,grain=(1500,.22),edge=(.6,(.30,.31,.31)),dirt=.7,finger=-.18,dust=.7,scratch=.45,gsize=.14,var=.22,edger=1.0,ao=8,seed=1)),
     dark=m('钞_里面',lambda:K.worn('钞_里面',(.03,.03,.031),.6,grain=(1500,.15),edge=(.2,(.15,.15,.14)),dirt=.2,dust=1.0,var=.3)), panel=m('钞_面板',lambda:K.worn('钞_面板',(.05,.06,.08),.36,'counter_panel.jpg',None,facing=False,grain=(1200,.06),edge=(.15,(.5,.5,.46)),dirt=.3,finger=.16,dust=.35,scratch=.4,gsize=.12)),
     rub=m('钞_橡皮轮',lambda:K.worn('钞_橡皮轮',(.16,.085,.045),.72,grain=(700,.35),edge=(.3,(.30,.20,.13)),dirt=.55,dust=.8,var=.35)), imp=m('钞_叶轮',lambda:K.worn('钞_叶轮',(.30,.045,.02),.45,grain=(800,.08),edge=(.4,(.45,.16,.10)),dirt=.5,dust=1.0,sss=.1)),
     met=m('钞_轴',lambda:K.worn('钞_轴',(.50,.49,.47),.26,metal=1,grain=(500,.05),dirt=.6,dirtc=(.07,.04,.02),dust=.35,var=.25)), scr=m('钞_螺丝',lambda:K.worn('钞_螺丝',(.30,.29,.27),.38,metal=1,dirt=.8,dirtc=(.06,.03,.015),dust=.3)),
     smoke=m('钞_烟色板',lambda:K.clear('钞_烟色板',(.42,.36,.30),.06,.45,.3,.3,.13,seed=3)), glass=m('钞_窗',lambda:K.clear('钞_窗',(.62,.30,.27),.05,.22,.3,.3,.12,seed=5)),
     tape=m('钞_胶布',lambda:K.worn('钞_胶布',(.5,.45,.34),.88,'counter_tape.jpg',None,facing=False,grain=(1700,.6),edge=(0,(0,0,0)),dirt=.35,finger=0,dust=.15,scratch=0,sss=.05)), plate=m('钞_铭牌',lambda:K.worn('钞_铭牌',(.4,.4,.38),.3,'counter_side.jpg',None,facing=False,metal=.55,grain=(900,.05),dirt=.4,dust=.3,scratch=.5)),
     cord=m('钞_线',lambda:K.worn('钞_线',(.02,.02,.021),.55,dirt=.2,dust=.8)), powder=m('钞_纸粉',_powder), seg0=m('钞_灭的段',lambda:K.flat('钞_灭的段',(.040,.030,.030),.4)))
def _powder():
    """render script"""
    s=K.N('钞_纸粉'); n=s.noise(420,5,.7,.6); b=s.noise(60,4); s.l(s.mix(s.R(b,.3,.7),(.40,.36,.30),(.26,.225,.18)),s.b.inputs['Base Color']); s.b.inputs['Roughness'].default_value=1; s.b.inputs['Specular IOR Level'].default_value=.1; s.b.inputs['Sheen Weight'].default_value=.35; h=s.n('Bump'); h.inputs['Distance'].default_value=.0008; s.l(n,h.inputs['Height']); s.l(h.outputs[0],s.b.inputs['Normal'])
    a=s.n('Attribute',attribute_name='厚'); s.l(s.R(s.M('ADD',a.outputs['Fac'],s.M('MULTIPLY',s.M('SUBTRACT',n,.5),.9)),.18,.42),s.b.inputs['Alpha']); return s.m
def _led(on):
    n=f'钞_亮的段{on:.2f}'; m=D.materials.get('LOOK'+n)
    if m: return m
    m=K.flat(n,(.30,.02,.012),.35); b=m.node_tree.nodes['Principled BSDF'].inputs; b['Emission Color'].default_value=(1,.05,.018,1); b['Emission Strength'].default_value=on*5; return m
SEG={'0':'abcdef','1':'bc','2':'abged','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgedc','7':'abc','8':'abcdefg','9':'abcfgd','E':'afged','-':'g',' ':''}
def _dig(txt,n,p,h2,m,par,name,z):
    """render script"""
    b=K.B(); w=h2*1.05; t=h2*.23; s=txt.rjust(n)[-n:]
    for i,ch in enumerate(s):
        x0=(i-(n-1)/2)*p-w/2
        for g in SEG.get(ch,''):
            c,l,hz={'a':((w/2,2*h2),w,1),'g':((w/2,h2),w,1),'d':((w/2,0),w,1),'f':((0,1.5*h2),h2,0),'e':((0,.5*h2),h2,0),'b':((w,1.5*h2),h2,0),'c':((w,.5*h2),h2,0)}[g]; a=l/2-.25; k=t/2; Q=[(-a,0),(-a+k,-k),(a-k,-k),(a,0),(a-k,k),(-a+k,k)]; Q=[(u,v) if hz else (-v,u) for u,v in Q]; b.add([(x0+c[0]+u+.13*(c[1]+v-h2),c[1]+v-h2,z) for u,v in Q],[tuple(range(6))],0,False)
    if not b.V: b.add([(0,0,-.2),(.01,0,-.2),(0,.01,-.2)],[(0,1,2)])
    return b.obj(name,m,par,wn=False,weld=0,ang=3)
def build(loc=(0,0,0),rz=0,num=1,number='100',preset='100',on=.6,seed=0,notes=True,parent=None):
    m=_mats(); r=random.Random(seed*7+3); e=K.empty('点钞机_近景',parent,loc,rz); My=Matrix.Rotation(math.pi/2,4,'Y')

    SP=fil([(-122,7),(-34,5),(118,5),(125,14),(125,196),(112,226),(96,228),(26,196),(-4,214),(-28,220),(-42,212),(-80,140),(-66,112),(-60,52),(-100,42),(-122,34)],[8,2,4,8,16,8,8,20,14,10,10,10,14,16,10,10])
    if area(SP)<0: SP=SP[::-1]
    SC=((-104,22),(108,24),(104,196),(-30,188))
    for s,nm in((-1,'侧板_左'),(1,'侧板_右')):
        W=lambda x,y,z:(s*x,y,z); b=K.B(); vent=[fil([(58+k*7,60),(61+k*7,60),(61+k*7,118),(58+k*7,118)],1.4,3) for k in range(7)]; sc=[K.circ(4.2,16,y,z) for y,z in SC]
        b.loft([[W(140-i,y,z) for y,z in off(SP,d)] for i,d in((13,0),(2.6,0),(1.2,.35),(.35,1.2),(0,2.6))],0,(1,0),flip=s<0)
        q=K.B(); q.plate(off(SP,2.6),vent+sc,flip=s<0); b.add([W(140,v[0],v[1]) for v in q.V],q.F,0)
        for h,dp in[(v,6) for v in vent]+[(c_,3.2) for c_ in sc]: b.loft([[W(140,y,z) for y,z in h],[W(140-dp,y,z) for y,z in h]],1,(0,1),flip=s>0)
        b.obj(nm,[m['side'],m['dark']],e,ang=.7); b=K.B()
        for y,z in SC:
            M=Matrix.Translation((s*136.6,y,z))@Matrix.Rotation(s*math.pi/2,4,'Y'); b.lathe([(3.7,-1),(3.7,1.1),(3.1,1.9),(1.6,2.3),(0,2.4)],20,M=M,caps=(1,0)); a_=r.uniform(0,3)
            for t in(0,math.pi/2): b.box((-2.2,-.35,1.7),(2.2,.35,2.45),1,.05,M@Matrix.Rotation(a_+t,4,'Z'))
        b.obj('螺丝',[m['scr'],m['dark']],e)

    b=K.B(); HD=fil([(-60,118),(-76,132),(-34,211),(-20,216),(-6,209),(0,186),(-9,158),(-14,118)],[3,6,7,8,6,10,6,2]); slab(b,HD,-126.4,126.4,0,.6)
    slab(b,fil([(-120,8),(-120,29),(-112,33.5),(-30,27),(-20,34),(-14,120),(-8,120),(-8,8)],[5,4,4,10,14,2,2,2]),-126.4,126.4,0,.6)
    slab(b,fil([(-8,8),(-8,132),(4,140),(28,150),(122,150),(122,8)],2),-126.4,126.4,1,.6)
    TR=fil([(28,120),(16,158),(24,171),(40,180),(98,205),(122,196),(122,120)],[2,3,8,16,12,10,2])
    for a,c in((-126.4,-54),(-28,28),(54,126.4)): slab(b,TR,a,c,0,.8)
    for a,c in((-54,-28),(28,54)): slab(b,fil([(50,120),(50,184.3),(98,205),(122,196),(122,120)],[2,3,12,10,2]),a-.2,c+.2,0,.4)
    b.box((-126,-14,150),(126,40,158),1,.5)
    b.obj('机身',[m['body'],m['dark']],e,ang=.7); b=K.B()
    for x in(-108,108):
        for y in(-104,104): b.lathe([(8,0),(9,.6),(9,8)],24,(x,y,0),caps=(1,1))
    b.obj('脚垫',m['cord'],e)

    ax=K.empty('滚轮轴',e,(0,31*mm,163*mm)); b=K.B(); b.lathe([(4,-120),(4,120)],20,M=My,m=1)
    for x0 in(-41,41):
        n=96; R=[]
        for px,q in((-8.6,17.2),(-8,18.3),(-3.2,18.5),(-2.8,17.6),(2.8,17.6),(3.2,18.5),(8,18.3),(8.6,17.2)):
            t=[q+(.75*((i%4)<2) if i<n*.42 else -.25) for i in range(n)]; R.append([(x0+px,t[i]*math.cos(K.TAU*i/n),t[i]*math.sin(K.TAU*i/n)) for i in range(n)])
        b.loft(R,0,(1,1)); b.lathe([(9,-9.4),(9,9.4)],24,m=2,M=Matrix.Translation((x0,0,0))@My)
    b.obj('搓钞轮',[m['rub'],m['met'],m['dark']],ax,ang=.6); b=K.B()
    for x in(-41,41,-12,12): b.lathe([(7,-5),(7.6,-4.4),(7.6,4.4),(7,5)],28,M=Matrix.Translation((x,5.5,171))@My)
    b.obj('压钞轮',m['cord'],e); b=K.B(); b.lathe([(2.4,-124),(2.4,124)],14,M=Matrix.Translation((0,5.5,171))@My)
    for x in(-90,-66,66,90): b.pipe([(x,-3,196),(x,2,184),(x,9,172),(x,12,164)],1.1,8)
    b.obj('压钞轴',m['met'],e)

    ax2=K.empty('叶轮轴',e,(0,-32*mm,66*mm)); b=K.B(); b.lathe([(3.5,-122),(3.5,122)],18,M=My,m=1)
    for x0 in(-46,46):
        b.lathe([(11,-6),(11.5,-5.5),(11.5,5.5),(11,6)],32,M=Matrix.Translation((x0,0,0))@My)
        for k in range(9):
            a0=K.TAU*k/9+.1*(x0>0); C=[]
            for j in range(9): u=j/8; q=10.5+25.5*u; a=a0+1.05*u**1.25+.03*r.uniform(-1,1)*u; C.append((q*math.cos(a),q*math.sin(a)))
            V=[];F=[]; n=len(C)
            for j,(y,z) in enumerate(C):
                q=C[min(j+1,n-1)]; p=C[max(j-1,0)]; d=Vector((q[0]-p[0],q[1]-p[1])).normalized(); t=.9-.45*j/8; wd=5.2-.5*(j==8)
                V+=[(x0+sx*wd,y-d.y*t*st,z+d.x*t*st) for sx,st in((-1,-1),(1,-1),(1,1),(-1,1))]
            for j in range(n-1): F+=[(4*j+i,4*j+(i+1)%4,4*j+4+(i+1)%4,4*j+4+i) for i in range(4)]
            F+=[(4*n-4,4*n-3,4*n-2,4*n-1),(3,2,1,0)]; b.add(V,F)
    b.obj('叶轮',[m['imp'],m['met']],ax2,ang=.6); ax.rotation_euler.x=r.uniform(0,6); ax2.rotation_euler.x=r.uniform(0,6)

    for s,nm in((-1,'挡板_左'),(1,'挡板_右')):
        o=K.empty(nm,e,(s*81*mm,0,0)); b=K.B(); slab(b,fil([(14,170),(22,173.2),(40,183),(96,207),(90,232),(70,240),(26,216),(10,192)],[3,3,10,6,12,14,14,8]),-1.4,1.4,0,.4); b.obj('挡板片',m['smoke'],o,ang=.6)
        b=K.B(); T=Matrix.Translation((s*7,66,192.6))@Matrix.Rotation(.41,4,'X'); b.box((-6,-14,-1.2),(6,14,2.2),0,.6,T); [b.box((-5,-10+j*4,2),(5,-8.6+j*4,3),0,.3,T) for j in range(6)]; b.obj('挡板座',m['cord'],o)

    A,Bp=Vector((-76,132)),Vector((-34,211)); u=(Bp-A).normalized(); nn=Vector((-u.y,u.x)); c=(A+Bp)/2+nn*.5; p=K.empty('面板架',e,(0,c.x*mm,c.y*mm)); p.rotation_euler=(math.atan2(u.y,u.x),0,0)
    b=K.B(); q=K.rr(PW,PH,4,0,0,5); b.loft([[(x,y,-.45) for x,y in q],[(x,y,-.06) for x,y in q],[(x,y,0) for x,y in K.rr(PW-.2,PH-.2,3.9,0,0,5)]],0,(0,1)); b.obj('面板',m['panel'],p,uv=(PW,PH,0,0)); b=K.B()
    for x,y,t in BT: b.loft([[(px,py,z) for px,py in K.rr(23-2*i,14-2*i,2.4,x,y,5)] for i,z in((0,0),(.5,.30),(1.4,.42))],0,(0,1))
    b.obj('按键',m['panel'],p,uv=(PW,PH,0,0)); e['on']=on
    for k,((x,y,w,h),t) in enumerate(zip(WINS,(number,preset))):
        c=K.empty(f'数码管_{k}',p,(x*mm,y*mm,0)); pt,hh=(17.5,8.2) if k==0 else (12.5,5.8); _dig('888',3,pt,hh,m['seg0'],c,'灭段',.10); o=_dig(t,3,pt,hh,_led(on) if on>0 else m['seg0'],c,'亮段_0',.16); o['数']=t
        b=K.B(); b.loft([[(px,py,z) for px,py in K.rr(w-2*i,h-2*i,1.2,0,0,4)] for i,z in((0,.02),(0,.9),(.3,1.2))],0,(0,1)); b.obj('窗罩',m['glass'],c)

    b=K.B(); nx,ny=30,8; V=[];U=[]; tw=62 if num>2 else 40; th=22; rot=r.uniform(-.09,.09)
    for j in range(ny+1):
        for i in range(nx+1):
            u,v=i/nx-.5,j/ny-.5; x=u*tw+(.35*math.sin(j*2.1+seed) if i in(0,nx) else 0); y=v*th; z=.42+.10*math.sin(u*21+v*5)*math.cos(v*9)+(56*max(0,u-.40)**1.5*(1+v)); V.append((x*math.cos(rot)-y*math.sin(rot),x*math.sin(rot)+y*math.cos(rot),z)); U.append((u*tw/62+(.5 if num>2 else .49),1-(num-1+.5-v)/4))
    b.V=V; b.F=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]; b.M=[0]*len(b.F); b.S=[True]*len(b.F); o=b.obj('胶布',m['tape'],p,ang=3,wn=False,weld=0,loc=(-84,-20,.1)); l=o.data.uv_layers.new(name='UV')
    for k in o.data.loops: l.data[k.index].uv=U[k.vertex_index]
    o.modifiers.new('厚','SOLIDIFY').thickness=.00028

    b=K.B(); b.box((-.3,-24,-16),(.3,24,16),0,.1); b.obj('铭牌',m['plate'],e,loc=(140.2,20,150),uv=lambda x,y,z:(y/48+.5,z/32+.5))
    b=K.B(); b.box((60,122,30),(96,127,62),0,.8); b.lathe([(6,0),(5.4,14),(3.6,20),(3.4,30)],20,M=Matrix.Translation((78,126,44))@Matrix.Rotation(-math.pi/2,4,'X')); P=[]
    for i in range(40): t=i/39; P.append((78+34*math.sin(t*3.4)+60*t,150+48*t+18*math.sin(t*5),max(3.4,3.4+40.6*max(0,1-t*2.1)**2)))
    b.pipe(P,3.3,10); b.obj('电源线',m['cord'],e); _dust(e,m,r)
    if notes:
        import dress13 as Q; p_=Q.R+'/takes/13-06/bill.jpg'; mt=Q.papermat('旧票子',p_ if os.path.exists(p_) else None)
        for i in range(4): o=Q.paper('剩的旧票',.156,.066,(r.gauss(0,.002),-.076+r.gauss(0,.002),.0318+.0011*i),r.gauss(0,.03),mt,seed*31+i,.004*r.uniform(.5,1.6),16,8,r.uniform(0,.0008),True); o.rotation_euler.x=-.075; o.parent=e
    return e
def _dust(e,m,r):
    """render script"""
    def patch(nm,x0,x1,y0,y1,z,th,sd):
        nx,ny=int((x1-x0)/2.2),int((y1-y0)/2.2); q=random.Random(sd); ph=[(q.uniform(.03,.09),q.uniform(.05,.16),q.uniform(0,6)) for _ in range(6)]; V=[];A=[]
        for j in range(ny+1):
            for i in range(nx+1):
                x=x0+(x1-x0)*i/nx; y=y0+(y1-y0)*j/ny; ed=min(i,nx-i,j,ny-j)/4.; t=.5+sum(math.sin(x*a+y*b_+c) for a,b_,c in ph)/6+.5*(j/ny)**2; t=max(0,min(1,t*min(1,ed))); A.append(t); V.append((x,y,z(x,y)+.12+th*t*t+.15*q.random()*t))
        b=K.B(); b.V=V; b.F=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]; b.M=[0]*len(b.F); b.S=[True]*len(b.F); o=b.obj(nm,m['powder'],e,ang=3,wn=False,weld=0); at=o.data.attributes.new('厚','FLOAT','POINT'); at.data.foreach_set('value',A)
    fl=lambda x,y:33.5-(y+112)*6.5/82
    patch('纸粉',-120,120,-108,-34,fl,1.6,3); patch('纸粉_口',-52,52,52,96,lambda x,y:184.8+(y-50)*20.7/48,.8,5)
    b=K.B()
    for k in range(760):
        s=r.uniform(.25,1.0)*(2.2 if r.random()<.05 else 1); a=r.random()*6
        if k<520: x=r.gauss(0,46); y=-108+74*r.random()**.6; z=fl(x,y)+r.uniform(.1,1.0)
        else: x=r.uniform(-60,60); y=r.uniform(52,96); z=184.9+(y-50)*20.7/48
        if abs(x)>124: continue
        b.add([(x+s*math.cos(a+t)*q,y+s*math.sin(a+t)*q*.7,z+r.uniform(0,.35)*s) for t,q in((0,1),(1.7,.8),(3.2,1.1),(4.7,.6))],[(0,1,2,3)],0,False)
    b.obj('纸屑',K.once('钞_纸屑',lambda:K.flat('钞_纸屑',(.42,.38,.31),.95)),e,wn=False,weld=0,ang=3)
def kid(e,n): return next(o for o in e.children_recursive if o.name.split('.')[0]==n)
def show(e,seq,k=0):
    c=kid(e,f'数码管_{k}'); on=e.get('on',.6) or .6; [D.objects.remove(o) for o in list(c.children) if o.name.startswith('亮段')]; T=[]; [T.append(t) for _,t in seq if t not in T]; pt,hh=(17.5,8.2) if k==0 else (12.5,5.8)
    for i,t in enumerate(T):
        if t: K.onkeys(_dig(t,3,pt,hh,_led(on),c,f'亮段_{i}',.16),[(0,seq[0][1]==t)]+[(f,s==t) for f,s in seq])
def spin(e,f0,f1,rps=9,fps=30):
    for n,s in(('滚轮轴',1),('叶轮轴',-.45)):
        o=kid(e,n); a=o.rotation_euler.x; fr=[];v=[]
        for f in range(f0,f1+25): w=min(1,(f-f0)/8)*(1 if f<=f1 else max(0,1-(f-f1)/22)**1.5); a+=w*s*rps*K.TAU/fps; fr.append(f); v.append((a,0,0))
        K.keys(o,'rotation_euler',fr,v)
def dress(names=('点钞机1','点钞机2','点钞机3','点钞机4'),on=.6):
    """render script"""
    out=[]
    for i,n in enumerate(names):
        o=D.objects.get(n)
        if not o: continue
        M=o.matrix_world; e=build(M.translation,M.to_euler().z,num=i+1,number=('100','37','64','')[i%4],preset='100' if i!=3 else '',on=on if i!=3 else 0,seed=i,notes=False); o.hide_render=True; o.hide_viewport=True; out.append(e)

        bpy.context.view_layer.update()
        for c in list(o.children):
            if not c.name.startswith('钱捆') or c.animation_data: continue
            q=e.matrix_world.inverted()@c.matrix_world; z=q.to_euler().z; up=q.translation.z>.15; h=min((q.to_quaternion().to_matrix().to_4x4()@Vector(v)).z for v in c.bound_box)
            T=Matrix.Translation((0,.074,.1948))@Matrix.Rotation(.407,4,'X') if up else Matrix.Translation((.004*(-1)**i,-.097,.0327))@Matrix.Rotation(-.079,4,'X')
            c.parent=None; c.matrix_world=e.matrix_world@T@Matrix.Rotation(z,4,'Z')@Matrix.Translation((0,0,-min(v[2] for v in c.bound_box)))
            if up:
                for n_,x in(('挡板_左',-93),('挡板_右',93)): kid(e,n_).location.x=x*mm
    return out
