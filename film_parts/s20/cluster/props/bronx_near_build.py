
FH=3.1; GF=4.05
MODS={}
def frame(o,T):
    N=V(T).cross(Z1); return Matrix((( -T[0],N.x,0,o[0]),(-T[1],N.y,0,o[1]),(0,0,1,o[2]),(0,0,0,1)))

WW_,WH=.96,1.68
def window_mod(kind):
    m=Msh(); w,h=WW_/2,WH; d=.17
    for a,b,c,e in(((-w,0,0),(-w,-d,0),(-w,-d,h),(-w,0,h)),((w,-d,0),(w,0,0),(w,0,h),(w,-d,h)),((-w,-d,h),(w,-d,h),(w,0,h),(-w,0,h)),((-w,0,0),(w,0,0),(w,-d,0),(-w,-d,0))): m.q(a,b,c,e,'plaster')
    fr='white' if kind!='rear' else 'galv'; t=.05; y0,y1=-d,-d+.07
    for x0,x1,z0,z1 in((-w,-w+t,0,h),(w-t,w,0,h),(-w,w,0,t),(-w,w,h-t,h)): m.box(x0,x1,y0,y1,z0,z1,fr,bottom=False)
    zm=h*.5; m.box(-w+t,w-t,y0,y0+.05,zm-.03,zm+.03,fr); m.box(-w+t,-w+t+.035,y0,y0+.035,t,h-t,fr,bottom=False); m.box(w-t-.035,w-t,y0,y0+.035,t,h-t,fr,bottom=False)
    m.box(-w-.10,w+.10,-.02,.085,-.12,0,'stone'); m.snowline((-w-.02,.02,0),(w+.02,.02,0),.12,.055 if kind!='bars' else .03,seed=len(kind)*3.1,step=.12,n=4)
    if kind=='rear': m.box(-w-.12,w+.12,-.005,.02,h,h+.16,'stone')
    elif kind=='arch':
        for k in range(7): a0,a1=math.pi*(.18+.64*k/7),math.pi*(.18+.64*(k+1)/7); f=lambda a,r:(-math.cos(a)*r,0,h-.32+math.sin(a)*r); p=[f(a0,.62),f(a1,.62),f(a1,.84+.05*(k==3)),f(a0,.84+.05*(k==3))]; q=[(x,.07+.03*(k==3),z) for x,_,z in p]; m.q(q[1],q[0],q[3],q[2],'stone'); m.q(p[3],p[2],q[2],q[3],'stone'); m.q(p[0],p[1],q[1],q[0],'stone')
    else: m.box(-w-.16,w+.16,-.005,.055,h,h+.22,'stone','snow'); m.box(-w-.20,w+.20,-.005,.095,h+.20,h+.27,'stone','snow')
    if kind=='bars':
        for k in range(8): x=-w+.06+k*(2*w-.12)/7; m.tube([(x,.03,.02),(x,.10,.25),(x,.10,h*.72)],.008,'iron',4)
        for z in(.25,h*.72): m.tube([(-w,.0,z),(-w,.10,z),(w,.10,z),(w,0,z)],.009,'iron',4)
    return m
for k in('plain','arch','rear','bars'): MODS['win_'+k]=window_mod(k)
def ac_mod():
    m=Msh(); m.box(-.30,.30,-.15,.36,.05,.43,'white');
    for k in range(9): m.box(-.27,.27,.36,.366,.08+k*.036,.095+k*.036,'dark')
    m.box(-.46,-.30,-.14,-.12,.05,.85,'plaster'); m.box(.30,.46,-.14,-.12,.05,.85,'plaster'); m.snowline((-.29,.1,.43),(.29,.1,.43),.42,.08,step=.1); m.tube([(.2,.3,.05),(.21,.31,-.9)],.004,'dark',3); return m
MODS['ac']=ac_mod()

def escape_mod(top=False,low=False):
    m=Msh(); w,dp=1.62,1.02; z=.62
    for y in(.06,dp): m.box(-w,w,y-.02,y+.02,z-.09,z,'iron')
    for x in(-w,0,w): m.box(x-.02,x+.02,.03,dp,z-.10,z-.02,'iron'); m.tube([(x,.02,z-.95),(x,dp-.05,z-.08)],.017,'iron',4)
    for k in range(27):
        x=-w+.03+k*(2*w-.06)/26
        if low or not(.35<x<1.05): m.box(x-.021,x+.021,.05,dp,z,z+.008,'iron',bottom=True)
        else: m.box(x-.021,x+.021,.05,.34,z,z+.008,'iron')
    for zz in(.48,.92): m.tube([(-w,.0,z+zz),(-w,dp,z+zz),(w,dp,z+zz),(w,0,z+zz)],.017 if zz>.5 else .012,'iron',4)
    for k in range(25): x=-w+k*2*w/24; m.tube([(x,dp,z),(x,dp,z+.92)],.0075,'iron',3)
    for s in(-w,w):
        for k in range(1,7): m.tube([(s,k*dp/7,z),(s,k*dp/7,z+.92)],.0075,'iron',3)
    for a in range(5): m.snowline((-w+.1+a*.5,dp,z+.93),(-w+.45+a*.5+.1*(a%2),dp,z+.93),.05,.035,seed=a*7.7,step=.09,n=4)
    m.snowline((-w+.1,.3,z+.01),(.2,.35,z+.01),.45,.07,seed=2.); m.snowline((1.15,.5,z+.01),(1.55,.5,z+.01),.7,.08,seed=5.)
    if not top:
        x0,x1,z1=-1.05,.95,z+FH;
        for y in(.42,.90): m.box(-.0,1,-.012,.012,-.07,.07,'iron',M4=Matrix.Translation((x0,y,z+.03))@Matrix.Rotation(-math.atan2(FH,x1-x0),4,'Y')@Matrix.Scale(math.hypot(FH,x1-x0),4,(1,0,0))); m.tube([(x0,y,z+.85),(x1,y,z1+.85)],.012,'iron',4)
        for k in range(1,13): t=k/13; X=x0+(x1-x0)*t; Zz=z+FH*t; m.box(X-.09,X+.09,.42,.90,Zz-.012,Zz+.012,'iron','snow' if k%3==0 else 'iron')
    if low:
        for y in(.62,.92): m.tube([(-1.3,y,z-1.9),(-1.3,y,z+1.)],.014,'iron',4)
        for k in range(10): m.tube([(-1.3,.62,z-1.8+k*.29),(-1.3,.92,z-1.8+k*.29)],.010,'iron',4)
    return m
MODS['esc']=escape_mod(); MODS['esc_top']=escape_mod(True); MODS['esc_low']=escape_mod(False,True)
def cornice_mod(style):
    m=Msh(); L=.40; c='cornice' if style==0 else 'cornice2'; pr=[(0,0),(.06,0),(.06,.10),(.10,.13),(.10,.42),(.16,.46),(.22,.52),(.42,.56),(.46,.62),(.46,.70),(.52,.78),(.54,.86),(.54,.90),(0,.96)]
    for (y0,z0),(y1,z1) in zip(pr,pr[1:]): m.q((L,y0,z0),(-L,y0,z0),(-L,y1,z1),(L,y1,z1),c)
    m.box(-.075,.075,.08,.36,.14,.55,c); m.box(-.09,.09,.08,.42,.47,.56,c); m.tube([(-.075,.36,.20),(.075,.36,.20)],.055,c,8)
    if style==0:
        for k in(-.3,-.2,.2,.3): m.box(k-.028,k+.028,.09,.17,.44,.51,c)
        m.box(.13,.35,.095,.115,.18,.36,c); m.box(-.35,-.13,.095,.115,.18,.36,c)
    else:
        for k in(-.24,.24): m.tube([(k,.09,.27),(k,.125,.27)],.09,c,10)
    return m
MODS['corn0']=cornice_mod(0); MODS['corn1']=cornice_mod(1)
def lamp_mod():
    m=Msh(); m.tube([(0,0,0),(0,0,.5),(0,0,.52),(0,0,8.6)],[.17,.15,.10,.065],'galv',8); m.tube([(0,0,8.0),(0,.5,8.65),(0,1.4,9.0),(0,2.3,9.08)],[.035,.034,.03,.028],'galv',6); m.tube([(0,0,7.3),(0,.9,8.75)],.012,'galv',4)
    m.box(-.15,.15,2.2,2.95,9.03,9.17,'galv','snow'); m.box(-.12,.12,2.35,2.85,8.985,9.03,'dark'); m.box(-.12,.12,-.19,-.10,1.1,1.5,'galv'); m.snowline((0,2.25,9.17),(0,2.9,9.17),.26,.05,step=.12); m.snowline((0,.7,8.76),(0,2.1,9.08),.05,.03,step=.14,n=4); return m
MODS['lamp']=lamp_mod()
def tank_mod(hero=False):
    m=Msh(); r=1.75; z0,z1=3.6,7.0; n=44 if hero else 28; RR=random.Random(4)
    for sx in(-1,1):
        for sy in(-1,1):
            x,y=sx*1.18,sy*1.18
            m.box(x-.09,x+.09,y-.09,y-.075,0,z0-.45,'rusty'); m.box(x-.09,x+.09,y+.075,y+.09,0,z0-.45,'rusty'); m.box(x-.008,x+.008,y-.08,y+.08,0,z0-.45,'rusty'); m.box(x-.22,x+.22,y-.22,y+.22,0,.03,'rusty')
    for s in(-1,1):
        for (a,b) in((((-1.18,s*1.18),(1.18,s*1.18))),(((s*1.18,-1.18),(s*1.18,1.18)))): m.tube([(*a,.25),(*b,z0-.7)],.018,'rusty',5); m.tube([(*b,.25),(*a,z0-.7)],.018,'rusty',5); m.box(min(a[0],b[0])-.05,max(a[0],b[0])+.05,min(a[1],b[1])-.05,max(a[1],b[1])+.05,1.55,1.66,'rusty')
        m.box(-1.55,1.55,s*1.18-.08,s*1.18+.08,z0-.45,z0-.22,'rusty')
    for k in range(9): y=-1.5+k*.375; m.box(-1.72,1.72,y-.06,y+.06,z0-.22,z0-.03,'wood')
    m.tube([(0,0,z0-.03),(0,0,z0+.02)],r-.02,'wood',24)
    for k in range(n):
        a0,a1=2*math.pi*k/n+.006,2*math.pi*(k+1)/n-.006; o=RR.uniform(-.012,.012); u=RR.random()*9; f=lambda a,z:((r+o)*math.cos(a),(r+o)*math.sin(a),z); lo=z0-.06+RR.uniform(-.015,.015); hi=z1+RR.uniform(-.02,.02); w=.25; m.q(f(a0,lo),f(a1,lo),f(a1,hi),f(a0,hi),'wood',[(lo+u,u),(lo+u,u+w),(hi+u,u+w),(hi+u,u)])
    for a in range(24): c0,c1=2*math.pi*a/24,2*math.pi*(a+1)/24; m.q((1.72*math.cos(c0),1.72*math.sin(c0),z0-.05),(1.72*math.cos(c1),1.72*math.sin(c1),z0-.05),(1.72*math.cos(c1),1.72*math.sin(c1),z1),(1.72*math.cos(c0),1.72*math.sin(c0),z1),'dark')
    for j in range(11): z=z0+.12+3.1*(j/10)**1.25; m.tube([((r+.022)*math.cos(2*math.pi*k/36),(r+.022)*math.sin(2*math.pi*k/36),z) for k in range(37)],.012,'rusty',4 if not hero else 6,False); a=j*.9; m.box(-.05,.05,-.03,.03,-.03,.03,'rusty',M4=Matrix.Translation(((r+.04)*math.cos(a),(r+.04)*math.sin(a),z))@Matrix.Rotation(a+1.57,4,'Z'))
    nn=16; e=r+.24; ap=z1+1.12
    for k in range(nn): a0,a1=2*math.pi*k/nn,2*math.pi*(k+1)/nn; p=lambda a,q,z:(q*math.cos(a),q*math.sin(a),z); m.q(p(a0,e,z1-.03),p(a1,e,z1-.03),p(a1,.12,ap),p(a0,.12,ap),'roof'); m.q(p(a1,e,z1-.09),p(a0,e,z1-.09),p(a0,0,z1+.02),p(a1,0,z1+.02),'wood'); m.q(p(a0,e,z1-.09),p(a1,e,z1-.09),p(a1,e,z1-.03),p(a0,e,z1-.03),'wood')
    rows=5; sn=48
    def sp(i,j): a=2*math.pi*(i%sn)/sn; t=j/rows; rr=.02+(e+.02)*t; cut=max(0,nz(math.cos(a)*1.6,math.sin(a)*1.6,7.)+.05)*1.5; rr*=1-.35*cut*(t>.75); z=ap+.03-(ap-z1+.03)*t*rr/max(.02+(e+.02)*t,.01); th=.13*(1-.55*t**6)*(1+.6*nz(math.cos(a)*rr*2,math.sin(a)*rr*2,3.)) if j<rows else -.01; return (rr*math.cos(a),rr*math.sin(a),z+th)
    for i in range(sn):
        for j in range(rows): m.q(sp(i,j),sp(i,j+1),sp(i+1,j+1),sp(i+1,j),'snow',None,True)
    m.tube([(0,0,0),(0,0,z0)],.16,'galv',10); m.tube([(.5,.3,0),(.5,.3,z0)],.05,'rusty',6)
    for s in(-.2,.2): m.tube([(s,-r-.14,.0),(s,-r-.14,z1+.1),(s,-r+.2,z1+.42)],.016,'rusty',5)
    for k in range(24): m.tube([(-.2,-r-.14,.3+k*.29),(.2,-r-.14,.3+k*.29)],.010,'rusty',4)
    return m
MODS['tank']=tank_mod()
def tree_mod(seed,h,levels=5):
    m=Msh(); rec=[]
    class Fake: pass
    f=Fake(); f.tube=lambda pts,r,base,n=3,shadow=False:rec.append((pts,r,n)); return m,f,seed,h
def branches(h,seed,levels,twig=.0045):
    RR=random.Random(seed); out=[]
    def grow(p,d,l,r,k):
        pts=[p.copy()]; rs=[r]; n=4 if k<3 else 3
        for i in range(n):
            d=(d+V((RR.uniform(-1,1),RR.uniform(-1,1),RR.uniform(-.35,.55)))*(.13+.05*k)).normalized(); p=p+d*l/n; pts.append(p.copy()); rs.append(max(twig,r*(1-.38*(i+1)/n)))
            if k<levels and (i>0 or k>0):
                for _ in range(1 if k else 2):
                    a=RR.uniform(0,6.28); s=V((math.cos(a),math.sin(a),RR.uniform(-.1,.7))); grow(p,(d*.62+s*.78).normalized(),l*RR.uniform(.5,.78),max(twig,rs[-1]*RR.uniform(.45,.62)),k+1)
        out.append((pts,rs,k))
        if k<levels: grow(p,(d+V((RR.uniform(-1,1),RR.uniform(-1,1),.1))*.35).normalized(),l*.66,rs[-1]*.85,k+1)
    grow(V((0,0,0)),V((0,0,1)),h*.36,h*.019,0); return out
for s in range(3):
    m=Msh()
    for pts,rs,k in branches(9.5+s,60+s,3): m.tube(pts,rs,'bark',6 if k==0 else 4 if k<2 else 3,False)
    MODS['tree%d'%s]=m
def small(name,f): m=Msh(); f(m); MODS[name]=m
def _vent(m): m.tube([(0,0,0),(0,0,.75)],.055,'galv',8); m.tube([(0,0,.70),(0,0,.78),(0,0,.92)],[.12,.12,.02],'galv',8); m.snowline((-.09,0,.86),(.09,0,.86),.12,.05,step=.06,n=4)
def _fan(m): m.tube([(0,0,0),(0,0,.35),(0,0,.36),(0,0,.62),(0,0,.80)],[.28,.28,.42,.42,.10],'galv',14); m.snowline((-.3,0,.70),(.3,0,.70),.5,.10,step=.1)
def _dish(m):
    m.tube([(0,0,0),(0,0,.55),(0,.10,.72)],.022,'galv',6); n=14
    for i in range(3):
        for k in range(n): r0,r1=[.36*x/3 for x in(i,i+1)]; a0,a1=2*math.pi*k/n,2*math.pi*(k+1)/n; f=lambda a,r:(r*math.cos(a),.16+.35*r*r*-1+.55*r*math.sin(a)*.6,.78+r*math.sin(a)*.85); m.q(f(a0,r0),f(a0,r1),f(a1,r1),f(a1,r0),'white',None,True)
    m.tube([(0,.10,.55),(0,.52,.66)],.012,'galv',4); m.box(-.04,.04,.48,.58,.62,.72,'white')
def _ant(m):
    m.tube([(0,0,0),(0,0,3.6)],.02,'galv',5); m.tube([(-.75,0,3.3),(.95,0,3.42)],.012,'galv',4)
    for k in range(11): x=-.7+k*.16; l=.62-.035*k; m.tube([(x,-l,3.31+.007*k*1.5),(x,l,3.31+.007*k*1.5)],.005,'galv',3)
    for k in range(5): m.tube([(-.1+.05*k,-.42+.02*k,2.55+k*.1),(-.1+.05*k,.42-.02*k,2.55+k*.1)],.005,'galv',3)
    for a in range(3): m.tube([(0,0,2.4),(1.5*math.cos(a*2.1),1.5*math.sin(a*2.1),0)],.003,'rubber',3)
def _unit(m): m.box(-.55,.55,-.42,.42,.12,.95,'galv','snow'); [m.box(-.45+k*.075,-.40+k*.075,.42,.43,.2,.85,'dark') for k in range(12)]; m.tube([(0,0,.95),(0,0,.99)],.34,'dark',14); m.box(-.5,-.4,-.42,.42,0,.12,'wood'); m.box(.4,.5,-.42,.42,0,.12,'wood'); m.snowline((-.5,-.1,.96),(.1,-.2,.96),.6,.1)
def _chim(m):
    m.box(-.45,.45,-.32,.32,0,1.75,'brick0'); m.box(-.52,.52,-.39,.39,1.75,1.88,'stone'); [m.tube([(x,0,1.88),(x,0,2.3)],[.13,.11],'rusty',9) for x in(-.2,.2)]; m.snowline((-.5,-.25,1.88),(.5,-.25,1.88),.24,.08); m.snowline((-.5,.27,1.88),(.45,.27,1.88),.2,.07)
def _bag(m):
    for k,(x,y,s) in enumerate(((0,0,.42),(.55,.1,.36),(.25,-.3,.38),(.3,.05,.34),(-.45,.08,.33))):
        n=9
        f=lambda i,j:(x+s*math.sin(math.pi*i/6)*math.cos(2*math.pi*j/n)*(1+.18*nz(i,j%n,k)),y+s*math.sin(math.pi*i/6)*math.sin(2*math.pi*j/n)*(1+.18*nz(i,j%n,k+5)),(.62 if k==3 else .3)+s*.8*-math.cos(math.pi*i/6))
        for i in range(6):
            for j in range(n): m.q(f(i,j),f(i,j+1),f(i+1,j+1),f(i+1,j),'rubber',None,True)
        m.snowline((x-s*.5,y,(.62 if k==3 else .3)+s*.66),(x+s*.5,y,(.62 if k==3 else .3)+s*.66),s*.9,.10,seed=k*3.,step=.1)
def _skyl(m):
    m.box(-1.25,1.25,-.75,.75,0,.32,'rusty');
    for s in(-1,1):
        for k in range(6): x=-1.2+k*.48; m.tube([(x,s*.72,.33),(x,0,.92)],.016,'rusty',4)
        m.tube([(-1.22,s*.72,.33),(1.22,s*.72,.33)],.02,'rusty',4)
    m.tube([(-1.22,0,.93),(1.22,0,.93)],.028,'rusty',5); m.snowline((-1.1,.1,.90),(.7,.1,.90),.3,.10)
for n_,f_ in(('vent',_vent),('fan',_fan),('dish',_dish),('antenna',_ant),('unit',_unit),('chimney',_chim),('bags',_bag),('skylight',_skyl)): small(n_,f_)

BD=[]; TON=lambda:R.uniform(0,.62)
def pane(m,o,T,w,h,seed,kind,ton,room,zf,zc,off=0.):
    """render script"""
    o=V(o); T=V(T); a,b,c,d=o-T*w/2-Z1*h/2,o+T*w/2-Z1*h/2,o+T*w/2+Z1*h/2,o-T*w/2+Z1*h/2; m.q(a,b,c,d,'window',None,False,pu=[(off-w/2,-h/2,0),(off+w/2,-h/2,0),(off+w/2,h/2,0),(off-w/2,h/2,0)],pd=[(seed,kind,ton)]*4,pr=[room]*4,pz=[(zf,zc,w/2)]*4,pt=[tuple(T)]*4)
def wall(m,o,T,L,z0,z1,mat,holes=()):
    """render script"""
    o=V((o[0],o[1],0)); T=V(T); p=lambda x,z:o+T*x+Z1*z; u0=R.random()*3; xs=sorted({0,L}|{round(h[i],3) for h in holes for i in(0,1)}); zs=sorted({z0,z1}|{round(h[i],3) for h in holes for i in(2,3)}); H={(round(h[0],3),round(h[2],3)) for h in holes}
    for a,b in zip(zs,zs[1:]):
        run=None
        for c,d in zip(xs,xs[1:]):
            if (c,a) in H and any(abs(h[0]-c)<.002 and h[2]<=a+.001 and h[3]>=b-.001 for h in holes):
                if run is not None: m.q(p(run,a),p(c,a),p(c,b),p(run,b),mat,[(run+u0,a),(c+u0,a),(c+u0,b),(run+u0,b)]); run=None
            elif run is None: run=c
        if run is not None: m.q(p(run,a),p(L,a),p(L,b),p(run,b),mat,[(run+u0,a),(L+u0,a),(L+u0,b),(run+u0,b)])
SIGN=['BAKERY','FURNITURE','CELL PHONES','TAX','DISCOUNT','HAIR','PAWN','LIQUOR','TRAVEL','DENTAL','FISH','MATTRESS','SHOES','VITAMINS']
def shop(m,o,T,w,kind,ton,name=None,bg=None,fg=None,bright=1.):
    o=V((o[0],o[1],0)); T=V(T); N=T.cross(Z1); p=lambda x,y,z:o+T*x+N*y+Z1*z; F=Matrix(((T.x,N.x,0,o.x),(T.y,N.y,0,o.y),(0,0,1,0),(0,0,0,1))); bx=lambda x0,x1,y0,y1,z0,z1,mat,top=None:m.box(x0,x1,y0,y1,z0,z1,mat,top,M4=F) ; g0=.14

    bx(0,.28,-.35,.05,g0,GF-.15,'stone'); bx(w-.28,w,-.35,.05,g0,GF-.15,'stone')
    real=name in('DELI GROCERY','LAUNDROMAT')
    if kind=='shut' or kind=='gate':
        m.q(p(.28,-.10,g0),p(w-.28,-.10,g0),p(w-.28,-.10,2.75),p(.28,-.10,2.75),'shutter',[(0,0),(w,0),(w,2.6),(0,2.6)]); bx(.28,w-.28,-.28,.10,2.72,3.0,'galv','snow')
        for k in range(R.choice((0,1,2,3))):
            x,z=R.uniform(.7,w-1.4),R.uniform(.9,1.9); c=R.choice(('iron','white','green','cornice2')); pts=[p(x+j*.11+.10*math.sin(j*2.1+k),-.092,z+.22*math.sin(j*1.7+k*2)+.02*j) for j in range(11)]; m.tube(pts,.016,c,3,False)
    else:
        dw=1.0; dx=.28 if R.random()<.5 else w-.28-dw; x0,x1=(dx+dw,w-.28) if dx<1 else (.28,dx); sd=R.random(); rm=(-w/2,w/2,6.5); cz=1.72
        n=max(1,round((x1-x0)/1.6));
        for k in range(n):
            a,b=x0+(x1-x0)*k/n,x0+(x1-x0)*(k+1)/n
            if real: m.q(p(a+.03,-.16,.55),p(b-.03,-.16,.55),p(b-.03,-.16,2.76),p(a+.03,-.16,2.76),'glass'); [m.q(p(x_,-.17,z_),p(x_+w_,-.17,z_),p(x_+w_,-.17,z_+h_),p(x_,-.17,z_+h_),R.choice(('paper','paper','wallpaint'))) for x_,z_,w_,h_ in [(R.uniform(a+.08,b-.5),R.uniform(.62,1.9),R.uniform(.22,.40),R.uniform(.3,.5)) for _ in range(3)]]; bx(b-.03,b+.03,-.2,-.09,.55,2.8,'galv'); continue
            pane(m,p((a+b)/2,-.16,1.66),T,b-a-.06,2.2,sd,1,ton,rm,-1.52,1.24,off=(a+b)/2-w/2); bx(b-.03,b+.03,-.2,-.09,.55,2.8,'galv')
        bx(x0,x1,-.25,-.06,g0,.55,'dark')
        if real: m.q(p(dx+.06,-.55,.2),p(dx+dw-.06,-.55,.2),p(dx+dw-.06,-.55,2.3),p(dx+.06,-.55,2.3),'glass'); room(m,F,p,T,w,'deli' if name.startswith('DELI') else 'wash',ton)
        else: pane(m,p(dx+dw/2,-.55,1.25),T,dw-.12,2.1,sd,1,ton,rm,-1.11,1.65,off=dx+dw/2-w/2)
        bx(dx,dx+.06,-.6,-.1,g0,2.8,'galv'); bx(dx+dw-.06,dx+dw,-.6,-.1,g0,2.8,'galv'); bx(dx,dx+dw,-.6,-.1,2.32,2.8,'dark'); bx(.28,w-.28,-.28,.10,2.76,3.0,'galv','snow')
        light(P,'shop_light','AREA',p((x0+x1)/2,.03,1.9),(60 if real else 110)*(x1-x0)*bright,R.choice(((1,.66,.36),(1,.74,.46),(1,.80,.56))),ton,2,p((x0+x1)/2,3.,.0),x1-x0,1.4)
    if name:
        bg=bg or R.choice(((.5,.03,.02),(.02,.07,.28),(.03,.20,.08),(.55,.42,.05),(.45,.45,.43),(.05,.05,.05))); fg=fg or ((1,.92,.75) if max(bg)<.56 and bg[1]<.35 else (.05,.03,.02)); bx(.06,w-.06,-.02,.24,3.02,3.78,'dark'); m.snowline(p(.1,.10,3.78),p(w-.1,.10,3.78),.30,.12,seed=w)
        lit=R.random()<.6 and kind!='shut'; k=(6 if lit else .7)*bright; P.pane(p(.1,.25,3.05),p(w-.1,.25,3.05),p(w-.1,.25,3.75),p(.1,.25,3.75),bg,k*1.3,kind=2,ton=ton); P.text(name,p(w/2,.265,3.40),T,Z1,.50,fg,k*3.,width=w*.8,kind=2,ton=ton)
        if R.random()<.4:
            c=R.choice(('green','cornice2','iron','yellow')); m.q(p(.1,1.15,2.55),p(w-.1,1.15,2.55),p(w-.1,.03,3.05),p(.1,.03,3.05),c); m.q(p(.1,1.15,2.33),p(w-.1,1.15,2.33),p(w-.1,1.15,2.55),p(.1,1.15,2.55),c); m.snowline(p(.3,.65,2.77),p(w-.4,.75,2.73),.7,.12,seed=w*3)
def room(m,F,p,T,w,kind,ton):
    """render script"""
    D_=6.; f0=.14; bx=lambda x0,x1,y0,y1,z0,z1,mat,top=None:m.box(x0,x1,y0,y1,z0,z1,mat,top,M4=F); n=len(m.f)
    bx(.05,w-.05,-D_,-.2,f0-.05,f0,'tile'); bx(.05,w-.05,-D_,-.2,2.95,3.0,'wallpaint'); bx(.05,.10,-D_,-.2,f0,2.95,'wallpaint'); bx(w-.10,w-.05,-D_,-.2,f0,2.95,'wallpaint'); bx(.05,w-.05,-D_-.05,-D_,f0,2.95,'wallpaint')
    def item(x0,x1,y0,y1,z0,z1,k): a=len(m.uv); bx(x0,x1,y0,y1,z0,z1,'goods'); m.uv[a:]=[(k*.37%7,k*.11%5)]*(len(m.uv)-a)
    def shelf_x(x0,x1,y,d,s_,lev=5,h=.40):
        ys=sorted((y,y+s_*d)); bx(x0,x1,min(y,y-s_*.03),max(y,y-s_*.03),f0,f0+lev*h+.1,'wallpaint')
        for l in range(lev):
            z=f0+.12+l*h; bx(x0,x1,ys[0],ys[1],z-.025,z,'enamel'); e=y+s_*d; bx(x0,x1,min(e,e+s_*.012),max(e,e+s_*.012),z-.04,z+.012,'paper'); x=x0+.03
            while x<x1-.08:
                k=R.randrange(1,900); ww=R.uniform(.07,.19); hh=R.uniform(.16,h-.07)
                for _ in range(R.randrange(2,6)):
                    if x+ww>x1-.02: break
                    if R.random()<.93: b_=R.uniform(.02,.08); item(x,x+ww*.94,*sorted((y+s_*.05,y+s_*(d-b_))),z,z+hh*R.uniform(.97,1.),k)
                    x+=ww
                x+=R.uniform(0,.04) if ww<1 else 0
    def shelf_y(x,y0,y1,d,s_,lev=5,h=.40):
        for l in range(lev):
            z=f0+.12+l*h; bx(*sorted((x,x+s_*d)),y0,y1,z-.025,z,'enamel'); e=x+s_*d; bx(*sorted((e,e+s_*.012)),y0,y1,z-.04,z+.012,'paper'); y=y0+.03
            while y<y1-.08:
                k=R.randrange(1,900); ww=R.uniform(.07,.19); hh=R.uniform(.16,h-.07)
                for _ in range(R.randrange(2,6)):
                    if y+ww>y1-.02: break
                    if R.random()<.93: item(*sorted((x+s_*.05,x+s_*(d-R.uniform(.02,.08)))),y,y+ww*.94,z,z+hh,k)
                    y+=ww
    if kind=='deli':
        shelf_y(.12,-5.8,-.9,.38,1); shelf_x(.6,w-1.7,-D_+.03,.40,1,6)
        for gx_ in(w*.42,): shelf_y(gx_,-4.6,-1.5,.34,1,4,.36); shelf_y(gx_-.03,-4.6,-1.5,.34,-1,4,.36)

        c0,c1,cy=w-1.55,w-.15,-D_+.75; bx(c0,c1,-D_,cy-.62,f0,2.35,'enamel'); bx(c0,c0+.06,cy-.62,cy,f0,2.35,'enamel'); bx(c1-.06,c1,cy-.62,cy,f0,2.35,'enamel'); bx(c0,c1,cy-.62,cy,2.1,2.35,'enamel'); bx(c0,c1,cy-.62,cy,f0,f0+.22,'dark'); bx((c0+c1)/2-.03,(c0+c1)/2+.03,cy-.02,cy+.02,f0+.2,2.1,'galv')
        for l in range(5):
            z=f0+.27+l*.36; bx(c0+.06,c1-.06,cy-.55,cy-.06,z-.015,z,'galv')
            for i in range(17): k=17*(i//4)+l*71; xx=c0+.10+i*.075; h_=R.uniform(.24,.27) if l%2 else .20; a0=len(m.uv); m.tube([p(xx+.03,cy-.12,z),p(xx+.03,cy-.12,z+h_*.7),p(xx+.03,cy-.12,z+h_)],[.031,.031,.013],'goods',6); m.uv[a0:]=[(k*.37%7,k*.11%5)]*(len(m.uv)-a0)
        P.pane(p(c0+.07,cy-.6,f0+.25),p(c1-.07,cy-.6,f0+.25),p(c1-.07,cy-.6,2.08),p(c0+.07,cy-.6,2.08),(.66,.86,1),34,kind=2,ton=ton); light(P,'cooler','AREA',p((c0+c1)/2,cy+.05,1.5),26,(.70,.88,1.),ton,2,p((c0+c1)/2,0,1.),1.2,1.6)
        bx(w-1.2,w-.7,-3.6,-1.3,f0,f0+1.02,'wallpaint'); bx(w-1.25,w-.62,-3.65,-1.25,f0+1.02,f0+1.07,'enamel'); [item(w-1.1,w-.85,-3.3+i*.42,-3.05+i*.42,f0+1.07,f0+1.07+R.uniform(.12,.34),i*7+3) for i in range(5)]; col,I_=(1,.70,.40),105
    else:
        def washer(x,y,z,s_,along):
            fr=lambda u,o_,v:p(x+u,y+o_,z+v) if along else p(x+s_*o_,y+u,z+v); a,b=V(fr(-.33,0,0)),V(fr(.33,-.62,0)); q_=[(u,o_) for u,o_ in((-.33,-.62),(.33,0))]
            if along: bx(x-.33,x+.33,y-.62,y,z,z+.90,'enamel')
            else: bx(*sorted((x,x-s_*.62)),y-.33,y+.33,z,z+.90,'enamel')
            ring=lambda r,o_:[fr(r*math.cos(t*math.tau/20),o_,.42+r*math.sin(t*math.tau/20)) for t in range(21)]; m.tube(ring(.215,.012),.026,'galv',6,False); c_=ring(.20,.02); [m.q(c_[i],c_[i+1],fr(0,.045,.42),fr(0,.045,.42),'dark',None,True) for i in range(20)]
            for u0,u1,v0,v1,mt in((-.30,.30,.74,.86,'dark'),(-.26,-.10,.77,.83,'paper')): m.q(fr(u0,.006 if mt=='dark' else .010,v0),fr(u1,.006 if mt=='dark' else .010,v0),fr(u1,.006 if mt=='dark' else .010,v1),fr(u0,.006 if mt=='dark' else .010,v1),mt)
        for i in range(int((w-.5)/.69)): [washer(.6+i*.69,-D_+.66,f0+.10+l*.93,1,True) for l in(0,1)]
        for i in range(6): washer(.75,-4.6+i*.69,f0+.10,1,False); [washer(w-.75,-4.6+i*.69,f0+.10+l*.93,-1,False) for l in(0,1)]
        bx(w*.38,w*.62,-4.2,-1.9,f0+.82,f0+.87,'enamel'); [bx(w*.38+a,w*.38+a+.05,b,b+.05,f0,f0+.82,'galv') for a in(.05,w*.24-.1) for b in(-4.1,-2.0)]; item(w*.42,w*.52,-3.4,-2.9,f0+.87,f0+1.08,5); item(w*.5,w*.6,-2.6,-2.2,f0+.87,f0+1.02,9); col,I_=(.93,1.,.90),120
    for i in(0,1):
        for x in(w*.3,w*.7): y=-1.7-i*2.6; bx(x-.07,x+.07,y-.62,y+.62,2.90,2.95,'enamel'); P.pane(p(x-.02,y-.6,2.885),p(x+.02,y-.6,2.885),p(x+.02,y+.6,2.885),p(x-.02,y+.6,2.885),col,900,kind=2,ton=ton)
        light(P,'room_tube','AREA',p(w/2,-1.7-i*2.6,2.86),I_,col,ton,2,p(w/2,-1.7-i*2.6,0),w*.55,1.2)
def house(x0,x1,yf,s,dep,fl,bi,shops=None,lit=.2,esc=True,corn=0,rear_esc=False,sides=(True,True),roofbits=True,wins='plain',salon=False,shaft=0.):
    """render script"""
    m=BM; w=x1-x0; yb=yf-s*dep; T=(-s,0,0); lf=x1 if s>0 else x0; b=f'brick{bi}'; H=GF+fl*FH if shops is not None else 1.1+fl*FH; g=GF if shops is not None else 1.1; par=.95; Zt=H+.45+par; n=max(2,round((w-.7)/2.0)); ph=w/n
    holes=[(ph*(k+.5)-WW_/2,ph*(k+.5)+WW_/2,g+f*FH+.72,g+f*FH+.72+WH) for f in range(fl) for k in range(n)]; wall(m,(lf,yf),T,w,g-.0,Zt-.35,b,holes)
    if shops is None: wall(m,(lf,yf),T,w,0,g,'stone')
    elif not salon: m.q((lf,yf-s*.35,GF-.16),(lf-s*w,yf-s*.35,GF-.16),(lf-s*w,yf,GF-.16),(lf,yf,GF-.16),'stone')
    F=frame((lf,yf,0),T); rz=0. if s>0 else math.pi; X=lambda u:lf-s*u
    if shops is not None: m.box(x0,x1,min(yf-s*.02,yf+s*.10),max(yf-s*.02,yf+s*.10),GF-.17,GF+.02,'stone','snow')
    ec=None
    if esc and n>=4: ec=[1.0] if n<6 else [1.0,n-3.]
    elif esc and n>=2: ec=[(n-2)/2]
    def lights(seed): v=R.random(); return R.uniform(0,.62) if v<lit else 1.5
    for k in range(n):
        for f in range(fl):
            u=ph*(k+.5); z=g+f*FH+.72; wk=wins if wins!='mix' else 'plain';
            if f==0 and shops is None and R.random()<.7: wk='bars'
            put('win_'+wk,X(u),yf,z,rz); sd=R.random(); t=lights(sd); rm=(-1.3-.5*R.random(),1.3+.5*R.random(),3.4); pane(m,(X(u),yf-s*.158,z+WH/2),T,WW_-.1,WH-.1,sd,0,t,rm,-1.56,1.22,)
            if R.random()<.16 and not(ec and any(e-.6<k<e+1.6 for e in ec)): put('ac',X(u),yf,z,rz)
    if ec:
        for e in ec:
            u=ph*(e+1.);
            for f in range(fl): put('esc_top' if f==fl-1 else 'esc_low' if f==0 else 'esc',X(u),yf,g+f*FH,rz,(min(1.12,ph*2/2/1.0*.52+.0) if ph<1.9 else 1.,1,1))
            for q_ in(-.17,.17): m.tube([(X(u+1.2+q_),yf+s*.35,g+(fl-1)*FH+.7),(X(u+1.2+q_),yf+s*.35,Zt+.3),(X(u+1.2+q_),yf-s*.4,Zt+.3)],.014,'iron',4,False)
            for q_ in range(int((Zt-g-(fl-1)*FH-.6)/.3)): zz=g+(fl-1)*FH+.9+q_*.3; m.tube([(X(u+1.03),yf+s*.35,zz),(X(u+1.37),yf+s*.35,zz)],.009,'iron',4,False)

    nc=max(1,round(w/.8));
    for k in range(nc): put(f'corn{corn}',X(w*(k+.5)/nc),yf,Zt-.98,rz,(w/nc/.8,1,1))
    m.snowline((X(.05),yf+s*.22,Zt-.055),(X(w-.05),yf+s*.22,Zt-.055),.62,.16,seed=x0)

    nr=max(2,round(w/2.6)); pr=w/nr; hl=[(pr*(k+.5)-WW_/2,pr*(k+.5)+WW_/2,g+f*FH+.72,g+f*FH+.72+WH) for f in range(fl) for k in range(nr)]; br='brick2' if bi in(2,3) else 'brick4' if R.random()<.5 else 'brick1'; T2=(s,0,0); lf2=x0 if s>0 else x1; wall(m,(lf2,yb),T2,w,0,Zt-.25,br,hl)
    for k in range(nr):
        for f in range(fl):
            u=pr*(k+.5); z=g+f*FH+.72; xx=lf2+s*u; put('win_rear',xx,yb,z,math.pi-rz); sd=R.random(); pane(m,(xx,yb+s*.158,z+WH/2),T2,WW_-.1,WH-.1,sd,0,lights(sd),(-1.5,1.4,3.2),-1.56,1.22)
            if R.random()<.12: put('ac',xx,yb,z,math.pi-rz)
    if rear_esc:
        for f in range(fl): put('esc_top' if f==fl-1 else 'esc_low' if f==0 else 'esc',(x0+x1)/2,yb,g+f*FH,math.pi-rz)
    y0,y1=min(yf,yb),max(yf,yb); sb='brick1' if br!='brick1' else 'brick4'
    for sx,xx,TT,o in((0,x0,(0,-1,0),(x0,y1)),(1,x1,(0,1,0),(x1,y0))):
        if not sides[sx]: continue
        hs=[(dep*q_-WW_/2,dep*q_+WW_/2,g+f*FH+.72,g+f*FH+.72+WH) for f in range(fl) for q_ in(.42,.66)] if fl>1 else []; wall(m,o,TT,dep,0,Zt-.25,sb,hs)
        for h_ in hs: u=(h_[0]+h_[1])/2; pp=V((o[0],o[1],0))+V(TT)*u; NN=V(TT).cross(Z1); put('win_rear',pp.x,pp.y,h_[2],math.atan2(-NN.x,NN.y)); sd=R.random(); q_=pp-NN*.158; pane(m,(q_.x,q_.y,h_[2]+WH/2),TT,WW_-.1,WH-.1,sd,0 if R.random()<.8 else 2,lights(sd),(-1.5,1.4,3.),-1.56,1.22)

    zr=H+.45; t=.26
    for a,c,q0,q1 in(((x0,y0),(x1,y0),(0,t),(0,0)),((x0,y1),(x1,y1),(0,-t),(0,0)),((x0,y0),(x0,y1),(t,0),(0,0)),((x1,y0),(x1,y1),(-t,0),(0,0))):
        fr=(abs(a[1]-yf)<.01 and a[1]==c[1]); zz=Zt-.10 if fr else Zt-.25; xa,xb=min(a[0],c[0],a[0]+q0[0]),max(a[0],c[0],c[0]+q0[0]); ya,yb_=min(a[1],c[1],a[1]+q0[1]),max(a[1],c[1],c[1]+q0[1]); ins=(a[0]+q0[0],a[1]+q0[1]);
        if a[1]==c[1]:
            y_=ins[1]; e=[(x0,y_),(x1,y_)]; e=e[::-1] if q0[1]>0 else e; m.q((*e[0],zr),(*e[1],zr),(*e[1],zz),(*e[0],zz),sb)
        else: x_=ins[0]; e=[(x_,y0),(x_,y1)]; e=e if q0[0]>0 else e[::-1]; m.q((*e[0],zr),(*e[1],zr),(*e[1],zz),(*e[0],zz),sb)
        m.box(xa-.04,xb+.04,ya-.04,yb_+.04,zz,zz+.09,'stone' if not fr else 'galv')
        mx,my=q0[0]/2,q0[1]/2; m.snowline((a[0]+mx,a[1]+my,zz+.085),(c[0]+mx,c[1]+my,zz+.085),.34,.17,seed=a[0]*1.3+a[1])
    m.q((x0,y0,zr),(x1,y0,zr),(x1,y1,zr),(x0,y1,zr),'roof',None,False,sl=[R.uniform(.35,.85)]*4)
    for a,c in(((x0+t,y0+t),(x1-t,y0+t)),((x0+t,y1-t),(x1-t,y1-t)),((x0+t,y0+t),(x0+t,y1-t)),((x1-t,y0+t),(x1-t,y1-t))):
        if R.random()<.7: m.snowline((*a,zr-.02),(*c,zr-.02),1.1,.26,seed=c[0],step=.4)
    if shops is not None and not salon:
        u=0
        for sh,kd,nm,*cc in shops: ww=w*sh; shop(m,(X(u),yf),T,ww,kd,TON() if kd!='shut' else 1.5,nm,*cc); u+=ww
    elif shops is None:
        u=ph*(n//2+.5); ax,bx_=sorted((X(u-.75),X(u+.75))); [m.box(ax,bx_,min(yf,yf+s*(.6+.3*(4-k))),max(yf,yf+s*(.6+.3*(4-k))),.14+.24*k,.14+.24*(k+1),'stone','snow' if k in(1,3) else 'walk') for k in range(4)]; pane(m,(X(u),yf+s*.03,2.0),T,1.1,2.0,.5,2,TON(),(-.9,.9,5.),-1.,1.2); light(P,'door_lamp','POINT',(X(u)+.8,yf+s*.35,3.2),75,(1,.62,.30),TON(),0,size=.08)
        for q_ in(ax,bx_): m.tube([(q_,yf+s*.1,2.0),(q_,yf+s*1.0,2.0),(q_,yf+s*1.8,1.1),(q_,yf+s*1.8,.14)],.02,'iron',5)
    BD.append((x0,x1,y0,y1,zr,Zt));
    if not roofbits: return

    cx,cy=(x0+x1)/2,(y0+y1)/2; bx0=cx+R.uniform(-.25,.1)*w; bw,bd=R.uniform(2.3,3.2),R.uniform(3.4,4.6); by=cy+R.uniform(-.15,.15)*dep; m.box(bx0,bx0+bw,by-bd/2,by+bd/2,zr,zr+2.6,sb); m.box(bx0-.12,bx0+bw+.12,by-bd/2-.12,by+bd/2+.12,zr+2.6,zr+2.72,'galv');
    for k in range(3): yy=by-bd/2+bd*(k+.5)/3; m.snowline((bx0,yy,zr+2.71),(bx0+bw,yy,zr+2.71),bd/3+.15,.17,seed=yy)
    ds=by+s*(bd/2+.02); a_,b_=(bx0+.5,bx0+1.4); m.box(a_,b_,min(ds,ds+s*.05),max(ds,ds+s*.05),zr+.12,zr+2.15,'rusty')
    if R.random()<.35: light(P,'roof_lamp','POINT',(bx0+.95,ds+s*.22,zr+2.35),55,(1,.55,.22) if R.random()<.7 else LEDC,TON(),1,size=.05); P.lamp((bx0+.95,ds+s*.12,zr+2.32),(1,.55,.22),55,.05,1,TON(),.0,bake=False)
    spots=[(x0+w*R.uniform(.1,.9),y0+dep*R.uniform(.08,.92)) for _ in range(40)]; spots=[p for p in spots if not(bx0-1.3<p[0]<bx0+bw+1.3 and by-bd/2-1.6<p[1]<by+bd/2+1.6)]; used=[]
    def spot(d):
        for p in spots:
            if all(math.hypot(p[0]-u[0],p[1]-u[1])>d+u[2] for u in used) and x0+d<p[0]<x1-d and y0+d<p[1]<y1-d: used.append((*p,d)); return p
    if R.random()<(.45 if fl>=4 and w>8 else .05):
        p=spot(2.)
        if p: put('tank',*p,zr,R.random()*6,R.uniform(.9,1.1))
    for md,d,pr_ in(('chimney',.7,.9),('chimney',.7,.4),('fan',.6,.5),('vent',.3,1),('vent',.3,1),('vent',.3,.7),('dish',.5,.7),('dish',.5,.5),('antenna',.8,.55),('unit',.9,.45),('skylight',1.4,.45)):
        if R.random()<pr_:
            p=spot(d)
            if p:
                put(md,*p,zr,R.random()*6.28 if md!='chimney' else 0,R.uniform(.9,1.1))
                if md=='skylight' and R.random()<.8:
                    t_=TON(); c=R.choice(((1,.60,.28),(.72,.95,1.),(1,.75,.45)));
                    a=INST['skylight'][-1][3]; k_=INST['skylight'][-1][4]; M4=Matrix.Translation((*p,zr))@Matrix.Rotation(a,4,'Z')@Matrix.Scale(k_,4)
                    for s2 in(-1,1): q4=[M4@V(v) for v in((-1.2*s2,s2*.72,.33),(1.2*s2,s2*.72,.33),(1.2*s2,0,.91),(-1.2*s2,0,.91))]; [P.pane(*[q4[0].lerp(q4[1],(j+u_)/5).lerp(q4[3].lerp(q4[2],(j+u_)/5),v_) for u_,v_ in((.03,0),(.97,0),(.97,1),(.03,1))][::1],c,28*R.uniform(.5,1.2),ton=t_,kind=2) for j in range(5)]
                    light(P,'skylight_glow','POINT',(p[0],p[1],zr+1.25),45,c,t_,2,size=.5)
BM=Msh(); SM=Msh()

SHN=lambda:R.choice(SIGN)
house(-8.05,2.65,0,1,17,3,0,[(.5,'x','')],lit=.22,salon=True,corn=0)
shop(BM,(-2.65,0),(-1,0,0),5.40,'shoe',.46,'SNEAKERS',(.42,.43,.45),(.03,.03,.04),.55)
house(2.65,14.6,0,1,17,3,2,[(.52,'deli','DELI GROCERY',(.60,.36,.03),(.45,.02,.01)),(.48,'shut','')],lit=.24,corn=1,wins='arch')
house(14.6,27,0,1,18,4,1,[(.5,'food','CHICKEN & RICE',(.5,.03,.02),(1,.85,.55)),(.5,'shut','BARBER')],lit=.2,corn=0)
house(27,35.6,0,1,18,5,0,[(1.,'food','PHARMACY',(.03,.22,.09),(.95,1,.95))],lit=.25,corn=1,wins='arch')
house(-19.4,-8.05,0,1,17,4,3,[(.5,'shut','TAX'),(.5,'food','LAUNDROMAT',(.03,.13,.40),(.85,.95,1))],lit=.2,corn=1)
house(-30,-19.4,0,1,17,3,1,[(.5,'gate',None),(.5,'shut','FURNITURE')],lit=.15)
house(-40,-30,0,1,17,5,0,[(1.,'food','PIZZA',(.5,.03,.02),(1,.9,.7))],lit=.25,corn=0,wins='arch')
house(-51,-40,0,1,18,4,2,[(.5,'shut','PAWN'),(.5,'food','CELL PHONES')],lit=.2,corn=1)
def row(xa,xb,yf,s,dep,fls,litr=(.1,.28),shopy=.0,ends=(True,True)):
    x=xa; L=[]
    while x<xb-4:
        w=min(R.uniform(7.6,12.4),xb-x); w=xb-x if xb-x-w<6 else w
        sh=[(1/k_,R.choice(('food','shut','shut','deli')),R.choice(SIGN)) for k_ in((2,) if w>9.5 else (1,)) for _ in range(k_)] if R.random()<shopy else None; fl=R.choice(fls); L.append((x,w,fl,sh,(GF if sh is not None else 1.1)+fl*FH)); x+=w
    for k,(x,w,fl,sh,h) in enumerate(L):
        hl=L[k-1][4] if k else (0 if ends[0] else 99); hr=L[k+1][4] if k<len(L)-1 else (0 if ends[1] else 99)
        house(x,x+w,yf,s,dep-(0 if k%3 else R.uniform(0,2)),fl,R.randrange(5),sh,lit=R.uniform(*litr),corn=R.randrange(2),esc=R.random()<.8,rear_esc=R.random()<.45,wins=R.choice(('plain','plain','arch')),sides=(hl<h+1.5,hr<h+1.5))
row(35.6,112,0,1,17,(3,4,4),shopy=.7); row(-112,-51,0,1,17,(3,4,4),shopy=.7)
row(-112,112,-46,-1,16,(3,4,5)); row(-112,112,-60,1,16,(3,4,5))
print('houses',len(BD),'faces',len(BM.f),'windows',sum(len(v) for k,v in INST.items() if k.startswith('win')),round(time.time()-T0,1),'s',flush=True)

def grid(x0,x1,y0,y1,step,zf,mat,sl=None,along=False):
    nx,ny=max(1,round((x1-x0)/step)),max(1,round((y1-y0)/step)); P_=[[V((x0+(x1-x0)*i/nx,y0+(y1-y0)*j/ny,0)) for i in range(nx+1)] for j in range(ny+1)]; Sl=[[0]*(nx+1) for _ in range(ny+1)]
    for j in range(ny+1):
        for i in range(nx+1): p=P_[j][i]; p.z=zf(p.x,p.y); Sl[j][i]=sl(p.x,p.y) if sl else 0
    for j in range(ny):
        for i in range(nx): SM.q(P_[j][i],P_[j][i+1],P_[j+1][i+1],P_[j+1][i],mat,[(p_.y,p_.x) for p_ in(P_[j][i],P_[j][i+1],P_[j+1][i+1],P_[j+1][i])] if along else None,True,**(dict(sl=[Sl[j][i],Sl[j][i+1],Sl[j+1][i+1],Sl[j+1][i]]) if sl else {}))

WALK=3.6
def cross(ax,t): return any(a!=ax and lo-.0<t<hi for a,lo,hi,_,_ in ST)
def roadz(ax,c,hw): return lambda x,y:(lambda v,u:.10*(1-(v/hw)**2)-.02+.012*nz(u*.6,v*1.5)-.028*sum(math.exp(-((v-k)/.35)**2) for k in(-hw*.62,-hw*.30,hw*.30,hw*.62))+(.0 if ax=='x' else -.004))((y if ax=='x' else x)-c,x if ax=='x' else y)
def slush(ax,c,hw): return lambda x,y:(lambda v,u:max(0,min(1,.33+.62*max(0,(abs(v)-hw*.74)/(hw*.26))-.30*sum(math.exp(-((v-k)/.42)**2) for k in(-hw*.62,-hw*.30,hw*.30,hw*.62))+.17*math.exp(-(v/.5)**2)+.30*nz(u*.09,v*.22,c)-.20*(cross(ax,u)))))((y if ax=='x' else x)-c,x if ax=='x' else y)
RZ={}
def streets():
    RZ.clear()
    for ax,lo,hi,a,b in ST:
        if b-a<2: continue
        c=(lo+hi)/2; hw=(hi-lo)/2-WALK; z=roadz(ax,c,hw); RZ[(ax,lo)]=z; sl=slush(ax,c,hw); st=.42 if lo==0 else .8
        if ax=='x': grid(a,b,lo+WALK,hi-WALK,st,z,'road',sl)
        else: grid(lo+WALK,hi-WALK,a,b,st,z,'road',sl,True)
        for side,s in((lo,1),(hi,-1)):
            cuts=[a]+[q for A,l2,h2,a2,b2 in ST if A!=ax and a2-1<=side<=b2+1 for q in(max(a,l2+WALK),min(b,h2-WALK))]+[b]; cuts=sorted(cuts)
            for k in range(0,len(cuts),2):
                u0,u1=cuts[k],cuts[k+1];
                if u1-u0<1: continue
                f=lambda x,y,ax=ax,side=side,s=s:(lambda v,u:max(0,min(1,.33+.42*max(0,(v-2.3)/1.2)+.25*max(0,(.5-v)/.5)+.42*nz(u*.25,v*.5,side))))(((y if ax=='x' else x)-side)*s,x if ax=='x' else y); y0,y1=sorted((side,side+s*WALK)); st2=.4 if lo==0 else .9
                if ax=='x': grid(u0,u1,y0,y1,st2,lambda x,y:.14,'walk',f); SM.box(u0,u1,min(side+s*(WALK-.0),side+s*(WALK+.15)),max(side+s*WALK,side+s*(WALK+.15)),-.05,.142,'stone')
                else: grid(y0,y1,u0,u1,st2,lambda x,y:.137,'walk',f); SM.box(min(side+s*WALK,side+s*(WALK+.15)),max(side+s*WALK,side+s*(WALK+.15)),u0,u1,-.05,.142,'stone')

                hr=lo==0; du=.16 if hr else .4; n=int((u1-u0)/du); rows=[]; nn=12 if hr else 7
                for i in range(n+1):
                    u=u0+(u1-u0)*i/n; e=min(1,min(u-u0-2.4-WALK*(u0>a+1),u1-2.4-WALK*(u1<b-1)-u)/1.5); gap=max(0,min(1,(nz(u*.11,side*.7,3.)+.42)*4)); h=max(0,e)*gap*(.34+.42*max(0,.5+nz(u*.35,side,1.))+.10*nz(u*1.7,side,8.)); wd=.65+.35*h; vc=WALK-.25+.25*nz(u*.3,side,5.); rows.append([])
                    for j in range(nn+1): t=j/nn*2-1; v=vc+t*wd; zz=(.14 if v<WALK+.1 else .03)-.03+h*(1-abs(t)**2.2)*(1+.5*nz(u*2.2,v*2.2,side)+.28*nz(u*5.5,v*5.5,side)); xy=(u,side+s*v) if ax=='x' else (side+s*v,u); rows[-1].append((*xy,zz if 0<j<nn else -.06))
                for r0,r1 in zip(rows,rows[1:]):
                    if max(p[2] for p in r0+r1)<.18: continue
                    for j in range(nn): q4=(r0[j],r1[j],r1[j+1],r0[j+1]); SM.q(*(q4 if (ax=='x')==(s>0) else q4[::-1]),'bank',None,True)
    for ax,lo,hi,a,b in ST:
        if b-a<2: continue
        z=RZ[(ax,lo)]; c=(lo+hi)/2; hw=(hi-lo)/2-WALK
        def mark(u0,u1,v0,v1):
            n=max(1,int((u1-u0)/.8)); k2=max(1,int((v1-v0)/.8))
            for i in range(n):
                for j in range(k2): p=[(u0+(u1-u0)*(i+a)/n,v0+(v1-v0)*(j+b_)/k2) for a,b_ in((0,0),(1,0),(1,1),(0,1))]; p=[(u,v) if ax=='x' else (v,u) for u,v in p]; q4=[(x,y,z(x,y)+.012) for x,y in p]; SM.q(*(q4 if ax=='x' else q4[::-1]),'paint')
        u=a
        while u<b:
            if not cross(ax,u) and not cross(ax,u+2): [mark(u,u+2,c+o-.06,c+o+.06) for o in(-.16,.16)]
            u+=2
        for A,l2,h2,_,_ in ST:
            if A==ax: continue
            for e,sg in((l2,-1),(h2,1)):
                for k in range(int(2*hw/1.1)): v=c-hw+.5+k*1.1; e0,e1=sorted((e+sg*.4,e+sg*3.2)); mark(e0,e1,v,v+.5)
def yards(L):
    for x0,x1,y0,y1 in L:
        grid(x0,x1,y0,y1,.8,lambda x,y:.10+.16*nz(x*.35,y*.35)+.05*nz(x*1.6,y*1.6),'yard')
        for k in range(int((x1-x0)/9)):
            x=x0+4+k*9+R.uniform(-2,2); n=int((y1-y0-1)/.16)
            for j in range(n):
                if R.random()<.96: SM.box(x-.012,x+.012,y0+.5+j*.16,y0+.645+j*.16,0,1.65+.06*nz(j,k),'wood')
            SM.snowline((x,y0+.5,1.68),(x,y1-.5,1.68),.05,.05,seed=k,n=4)
            if R.random()<.55: put('tree%d'%R.randrange(3),x+R.uniform(1.5,6),R.uniform(y0+4,y1-4),.05,R.random()*6,R.uniform(.7,1.2))
def lamps(gap=26,I0=4200,led=.16,busy=()):
    for ax,lo,hi,a,b in ST:
        if b-a<2: continue
        wide=(hi-lo)>18; u=a+gap*.45; k=0
        while u<b:
            for hi_ in((0,1) if wide else (k%2,)):
                x=u+(gap/2 if hi_ and wide else 0);
                if x>b-1 or cross(ax,x) or cross(ax,x+1.5) or any(abs(x-q)<5 and hi_==0 and lo==0 for q in busy): continue
                s=-1 if hi_ else 1; side=(hi if hi_ else lo)+s*2.95; rz=(math.pi if hi_ else 0) if ax=='x' else (math.pi/2 if hi_ else -math.pi/2); px,py=(x,side) if ax=='x' else (side,x); lx,ly=(x,side+s*2.6) if ax=='x' else (side+s*2.6,x); put('lamp',px,py,.14,rz)
                if R.random()<.10: continue
                cold=R.random()<led; c=LEDC if cold else SOD; t=R.uniform(.03,.6); I=I0*R.uniform(.75,1.2)*(1 if wide else .8); light(P,'street_lamp','POINT',(lx,ly,8.62),I,c,t,0 if cold else 1,size=.14); P.lamp((lx,ly,9.0),c,I,.13,0 if cold else 1,t,.9,bake=False)
            u+=gap; k+=1
def wire(a,b,sag,r=.011): a,b=V(a),V(b); SM.tube([a.lerp(b,k/14)-Z1*(sag*4*(k/14)*(1-k/14)) for k in range(15)],r,'rubber',4,False)
def polewires(xs,yy):
    for x in xs: SM.tube([(x,yy,0),(x+.05,yy,10.2)],[.16,.11],'wood',8); SM.box(x-.06,x+.06,yy-1.1,yy+1.1,9.3,9.42,'wood','snow'); SM.tube([(x+.3,yy,7.6),(x+.3,yy,8.5)],.22,'galv',10)
    for a,b in zip(xs,xs[1:]):
        for o,z in((-1.,9.5),(-.35,9.5),(.35,9.5),(1.,9.5),(.1,7.4),(.18,7.1)): wire((a,yy+o,z),(b,yy+o,z),.7+.3*(z<8))
    for x in xs:
        for k in range(4): wire((x,yy,7.4),(x+R.uniform(-9,9),yy+(8 if R.random()<.5 else -7),R.uniform(7,11)),.4,.007)

def signal(x,y,dx,dy,go):
    m=SM; m.tube([(x,y,.1),(x,y,5.9)],[.11,.08],'galv',8); L=5.2; m.tube([(x,y,5.5),(x+dx*L,y+dy*L,6.1)],[.06,.04],'galv',6); hx,hy=x+dx*L*.92,y+dy*L*.92; t=R.uniform(.1,.3)
    for px,py in((hx,hy),(x+dx*.0,y+dy*.0)):
        z0=4.75 if px==hx else 2.75; m.box(px-.17,px+.17,py-.17,py+.17,z0,z0+1.05,'yellow','snow')
        for fx,fy,g_ in((1,0,go),(-1,0,go),(0,1,not go),(0,-1,not go)):
            for j,c in enumerate((GRN,(1,.5,.05),RED)):
                on=(j==0 and g_) or(j==2 and not g_); q=V((px+fx*.175,py+fy*.175,z0+.19+j*.33)); T_=V((-fy,fx,0)); vs=[q+T_*(.10*math.cos(a*math.pi/5))+Z1*(.10*math.sin(a*math.pi/5)) for a in range(10)]; P.shine(vs,[tuple(range(10))],c,260 if on else .4,ton=t); m.tube([q+Z1*.12-T_*.10,q+Z1*.14+V((fx,fy,0))*.16,q+Z1*.12+T_*.10],.012,'dark',4,False)
                if on: P.lamp(q+V((fx,fy,0))*.03,c,60,.07,0,t,.7,None,(fx,fy,0),bake=False)
    light(P,'signal_glow','POINT',(hx,hy,4.6),70,GRN if go else RED,t,0,size=.1)

SET=ROOT+'/cluster/sets/nail_salon.blend'
with D.libraries.load(SET) as (a,b):
    b.collections=[c for c in a.collections if c in('停的车','美甲店室内壳','美甲店门','美甲店门面','灯具','前台','墙上','椅子','美甲桌','甲油架','足疗椅','圣诞彩灯')]
LC={c.name:c for c in b.collections}
def shrink(limit=512):
    for i in D.images:
        if i.name.rsplit('_',1)[-1] in('Diffuse','Rough') or i.name.endswith('nor_gl') and '_' in i.name and i.name.split('_nor_gl')[0] in [k[0] for k in IMG]: continue
        if i.size[0]>limit: k=limit/max(i.size); i.scale(max(1,int(i.size[0]*k)),max(1,int(i.size[1]*k))); i.pack()
shrink()
def airwrap(mt,pl=None,ton=.8,kind=0):
    """render script"""
    q=NT(mt.node_tree)
    if pl:
        f=q.grp(fire_group(pl.name),float(ton),float(kind),.5)[0]
        for n in list(q.N):
            for s_ in n.inputs:
                if (n.type=='BSDF_PRINCIPLED' and s_.name=='Emission Strength') or (n.type=='EMISSION' and s_.name=='Strength'):
                    v=s_.links[0].from_socket if s_.is_linked else s_.default_value
                    if not s_.is_linked and v==0: continue
                    q.put(s_,q.m('MULTIPLY',f,v))
    for n in [n for n in q.N if n.type=='OUTPUT_MATERIAL']:
        if n.inputs[0].is_linked: q.L.new(q.grp(AIR,n.inputs[0].links[0].from_socket)[0],n.inputs[0])
        for l in list(n.inputs['Displacement'].links): q.L.remove(l)
cars={}
for o in LC['停的车'].objects:
    if o.data.name not in cars: cars[o.data.name]=o.data
CARS=[]
for k,me in enumerate(cars.values()):
    me=me.copy(); v=np.zeros(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); c=(v.min(0)+v.max(0))/2; v[:,:2]-=c[:2]; v[:,2]-=v[:,2].min(); me.vertices.foreach_set('co',v.ravel()); me.update(); o=D.objects.new('car%d'%k,me); P.col.objects.link(o); CARS.append(o); print('car',k,v.min(0),v.max(0))

    import bmesh; bm=bmesh.new(); bm.from_mesh(me); bm.normal_update(); bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.normal.z<.62 or f.calc_center_median().z<v[:,2].max()*.52],context='FACES'); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.012); bm.normal_update()
    if bm.faces:
        edge={x for e in bm.edges if e.is_boundary for x in e.verts}
        for x in bm.verts: h=(.09+.05*nz(x.co.x*1.4,x.co.y*1.4,k)+.03*nz(x.co.x*5,x.co.y*5,k)); x.co.z+=(-.01 if x in edge else h);
    capm=D.meshes.new('car%d_snow'%k); bm.to_mesh(capm); bm.free(); capm.materials.clear(); capm.materials.append(M['snow']); capm.polygons.foreach_set('material_index',[0]*len(capm.polygons)); capm.polygons.foreach_set('use_smooth',[True]*len(capm.polygons)); [capm.uv_layers.remove(l) for l in list(capm.uv_layers)]; capm.uv_layers.new(name='UV'); co=D.objects.new(capm.name,capm); P.col.objects.link(co); CARS.append(co)
for m_ in {m for o in CARS[::2] for m in o.data.materials if m}: airwrap(m_)
nc=len(CARS)//2
def park(x,y,rz):
    k=R.randrange(nc); put('car%d'%k,x,y,.02,rz,1.);
    if R.random()<.85: put('car%d_snow'%k,x,y,.02,rz,(1,1,R.choice((1.,1.,1.02))))
def parked(share=.8):
    for ax,lo,hi,a,b in ST:
        if b-a<2: continue
        for side,s in((lo,1),(hi,-1)):
            u=a+4
            while u<b-4:
                if not any(A!=ax and l2-4.5<u<h2+4.5 and a2-1<=side<=b2+1 for A,l2,h2,a2,b2 in ST) and R.random()<share and not(SALON and lo==0 and s>0 and -4<u<4.5):
                    v=side+s*(WALK+1.35+R.uniform(-.08,.12)); rz=(0 if R.random()<.5 else math.pi)+R.gauss(0,.02); park(*((u,v) if ax=='x' else (v,u)),rz+(0 if ax=='x' else math.pi/2))
                u+=R.uniform(5.7,6.9)
print('scene parts',round(time.time()-T0,1),'s lights',LCOUNT[0],flush=True)
SA.capk=2.4

fm=Matrix.Translation((0,0,.14))@Matrix.Rotation(math.pi,4,'Z'); J=[]; mats_=set()
for n in('美甲店室内壳','美甲店门','美甲店门面','灯具','前台','墙上','椅子','美甲桌','甲油架','足疗椅','圣诞彩灯'):
    for o in LC[n].objects:
        if o.type not in('MESH','CURVE') or o.name.startswith('招牌') or o.name.startswith(('灯','招牌')) and n=='灯具' and not o.name.startswith('灯盘'): continue
        J.append(o)
        n_=len(o.data.polygons) if o.type=='MESH' else 0
        if n_>1800: x=o.modifiers.new('fewer','DECIMATE'); x.ratio=max(.02,1500/n_)
vl=bpy.context.view_layer; tmp=D.collections.new('tmp'); S.collection.children.link(tmp)
for o in J: tmp.objects.link(o) if o.name not in tmp.objects else None
vl.update(); dg=bpy.context.evaluated_depsgraph_get(); BY={}
for o in J:
    me=D.meshes.new_from_object(o.evaluated_get(dg));
    if not me.polygons: continue
    me.transform(fm@o.matrix_world); key='front' if o.name in LC['美甲店门面'].objects or o.name in LC['美甲店门'].objects else 'room'; no=D.objects.new('salon_'+key,me); BY.setdefault(key,[]).append(no); tmp.objects.link(no)
for key,L in BY.items():
    for x in bpy.context.selected_objects: x.select_set(False)
    for o in L:
        for a in list(o.data.attributes):
            if a.name not in('UVMap','UV','uv') and not a.is_internal and not a.is_required and a.data_type not in('FLOAT2',):
                try: o.data.attributes.remove(a)
                except Exception: pass
        (setattr(o.data.uv_layers[0],'name','UVMap') if len(o.data.uv_layers) else None)
        o.select_set(True)
    vl.objects.active=L[0]; bpy.ops.object.join(); o=vl.objects.active; o.name='salon_'+key; SA.col.objects.link(o); tmp.objects.unlink(o); o.parent=SA.ctrl; mats_|={m for m in o.data.materials if m}; print('salon',key,len(o.data.polygons))
S.collection.children.unlink(tmp); D.collections.remove(tmp)
for m_ in mats_: airwrap(m_,SA,.72)
for x in(-1.45,1.45):
    for y in(-1.8,-4.3,-6.7): light(SA,'salon_ceiling','AREA',(x,y,2.92),420,(1,.80,.60),.70,2,(x,y,0),.9,.55)
light(SA,'salon_window_spill','AREA',(.6,.25,1.8),2600,(1,.70,.50),.72,2,(.6,4.,0),3.7,1.9); light(SA,'salon_pink','AREA',(0,.80,3.55),7500,PINK,.45,2,(0,3.4,.0),5.,.7,seed=.77);
SM.box(-2.66,2.66,.03,.28,2.96,4.12,'dark'); SM.box(-2.66,-2.62,-.3,.06,.14,4.0,'stone'); SM.box(2.62,2.68,-.3,.06,.14,4.0,'stone');

RS=dict(kind=2,seed=.77); BZ0,BZ1,BY=2.96,4.12,.66; SM.box(-2.66,2.66,.28,BY-.02,BZ0-.03,BZ1+.03,'dark'); SM.box(-2.70,2.70,.26,BY,BZ1+.03,BZ1+.07,'galv','snow'); SM.snowline((-2.6,.46,BZ1+.06),(2.6,.46,BZ1+.06),.36,.13,seed=8.,step=.08)
for k in range(8): x0,x1=2.62-k*5.24/8,2.62-(k+1)*5.24/8; SA.pane((x0,BY,BZ0),(x1,BY,BZ0),(x1,BY,BZ1),(x0,BY,BZ1),(1,.20,.335),88*(1.12-.05*abs(k-3.5)),ton=.46,**RS)
for k,ch in enumerate('ROSADO'): SA.text(ch,(2.02-k*.808,BY+.03,3.66),(-1,0,0),(0,0,1),.80,(.42,.012,.075),26,fnt='NotoSerifSC-Bold.otf',ton=.48,**RS)
for k,ch in enumerate('NAILS'): SA.text(ch,(.62-k*.31,BY+.03,3.12),(-1,0,0),(0,0,1),.27,(.42,.012,.075),26,fnt='NotoSansSC-Regular.otf',ton=.48,**RS)
for s_ in(-1,1): SA.pane((s_*1.0+.72*(s_>0),BY+.03,3.10),(s_*1.0-.72*(s_<0),BY+.03,3.10),(s_*1.0-.72*(s_<0),BY+.03,3.13),(s_*1.0+.72*(s_>0),BY+.03,3.13),(.42,.012,.075),26,ton=.48,**RS)
def petal(k,n,rad):
    a=math.pi/2+k*math.tau/5; o_=[]
    for i in range(n+1): t=i/n*math.pi; r=rad*math.sin(t)**.62*(1-.10*math.exp(-((t-math.pi/2)/.13)**2)) if 0<i<n else 0; w=(t-math.pi/2)*.40; o_.append((-r*math.cos(a+w),r*math.sin(a+w)))
    return o_
FC=V((0,.60,5.22)); FR_=.98
for k in range(5):
    pt=petal(k,40,FR_); c_=petal(k,40,FR_*.52)[20]; vs=[FC+V((c_[0],0,c_[1]))]+[FC+V((x,0,z)) for x,z in pt]; SA.shine(vs,[(0,i+1,i+2) for i in range(40)],(1,.13,.27),105,ton=.50,**RS)
    SA.shine(*(lambda T_:(T_.v,T_.f))((lambda m_:(m_.tube([FC+V((x*.985,.05,z*.985)) for x,z in pt],.021,'dark',6,False),m_)[1])(Msh())),(1,.42,.55),700,ton=.50,**RS)
SM.tube([FC+V((0,-.03,0)),FC+V((0,.03,0))],.17,'dark',20); [SM.tube([(x,.45,BZ1),(x,.52,5.5)],.02,'iron',5) for x in(-.35,.35)]; [SM.tube([(x,.52,5.45),(x,0,5.45)],.016,'iron',5) for x in(-.35,.35)]
SM.tube([FC+V((x,-.05,z)) for x,z in[(FR_*.62*math.cos(a*math.tau/24),FR_*.62*math.sin(a*math.tau/24)) for a in range(25)]],.016,'iron',5,False)
light(SA,'salon_flower','POINT',(0,1.15,5.2),2600,PINK,.50,2,size=.5,seed=.77)

def scatter():
    for ax,lo,hi,a,b in ST:
        if b-a<2 : continue
        for side,s in((lo,1),(hi,-1)):
            for k in range(int((b-a)/14)):
                u=a+7+k*14+R.uniform(-5,5); v=side+s*R.uniform(2.7,3.2)
                if cross(ax,u) or (SALON and lo==0 and abs(u)<8): continue
                x,y=(u,v) if ax=='x' else (v,u); r=R.random()
                if r<.3: put('bags',x,y,.12,R.random()*6,R.uniform(.7,1.15))
                elif r<.6: put('tree%d'%R.randrange(3),x,y,.1,R.random()*6,R.uniform(.55,.8))
def finish_part(p):
    BM.make(p.name+'_houses',p.col,p.ctrl); SM.make(p.name+'_streets',p.col,p.ctrl); USED.update(INST); PARTS.append((p,INST)); p.finish()
USED={}; PARTS=[]
SALON=True; ST=[('x',0,20,-112,112),('x',-60,-46,-112,112),('y',-15,15,20,20.5)]; streets(); grid(-15+WALK,15-WALK,20-WALK,20.02,.42,lambda x,y:.10*(1-(x/11.4)**2)*max(0,(y-16.4)/3.6)-.02,'road',slush('y',0,11.4),True); yards([(-112,112,-31.5,-16)]); lamps(busy=(2,9)); parked(); scatter(); polewires((-95,-60,-25,14,50,88),-24)
for x,y in((4.6,2.1),(-12.,1.9),(-12.8,2.2)): person(P,x,y,.14,R.uniform(1.6,1.82))
signal(-17.5,17.2,1,0,False); signal(17.5,3.1,0,1,False)
P.steam((21.,9.4,.1),12,1.7,5,(.45,.12,.75),(.10,.045,.018),.2); finish_part(P); MAIN=P; SALON=False; CELLS=[]; CL=86.
for ci in(0,1,2):
    P=sub('bronx_block_%s'%'abc'[ci],MAIN,70+ci); CELLS.append(P); BM=Msh(); SM=Msh(); INST={}; BD.clear(); R.seed(500+ci)
    ST=[('x',0,30,0,CL),('y',72,86,-78,108),('x',-62,-48,0,CL),('x',78,92,0,CL)]
    row(0,72,0,1,17,(2,3,3,4,4),shopy=.85); row(0,72,30,-1,17,(2,3,3,4,4),shopy=.85); row(0,72,-48,-1,16,(3,4,4)); row(0,72,-62,1,16,(3,4,5)); row(0,72,78,1,16,(3,4,4)); row(0,72,92,-1,16,(3,4,5))
    print('cell',ci,len(BD),'houses',len(BM.f),'faces',round(time.time()-T0,1),'s',flush=True)
    streets(); yards([(0,72,-32.2,-15),(0,72,45,62.2)]); lamps(gap=30); parked(); scatter(); polewires((4,36,68),-24); polewires((8,40,70),54)
    for k,z in enumerate((8.5,9.6)): wire((12+k*30,0,z),(16+k*30,30,z+.6),1.1)
    for x,y,dx,dy in((70.5,3.1,0,1),(87.-1.5,26.9,0,-1)): signal(x,y,dx,dy,True)
    for x in(R.uniform(5,60),R.uniform(5,60)): person(P,x,R.choice((1.8,28.)),.14,R.uniform(1.6,1.8))
    b=BD[2]; P.steam((b[0]+2.5,b[2]+5,b[4]+2.2),9,1.3,5,(.7,.15,.9),(.016,.013,.014),.12); finish_part(P)

OB={}; LIB=D.collections.new('bronx_modules'); MAIN.col.children.link(LIB)
for k,m in MODS.items():
    if k in USED: OB[k]=m.make('m_'+k,LIB,None,weld=k.startswith('tree')); OB[k].hide_render=True; OB[k].hide_viewport=False
for o in CARS: OB[o.name]=o; o.hide_render=True; MAIN.col.objects.unlink(o); LIB.objects.link(o)
MAINP,P=P,MAIN
for p,I_ in PARTS: INST={k:v for k,v in I_.items() if k in OB}; make_instances(OB,p.col,p.ctrl)
SA.finish()
def place_cell(p,idx,first):
    y=20+CL*idx
    if first: e=p.ctrl; todo=[]
    else:
        e=D.objects.new('%s_%d'%(p.ctrl.name,idx),None); col=D.collections.new(e.name); MAIN.col.children.link(col); col.objects.link(e); e.parent=MAIN.ctrl
        for o in p.col.objects:
            if o is p.ctrl: continue
            c=o.copy(); col.objects.link(c); c.parent=e
    e.rotation_euler.z=math.pi/2; e.location=(15,y,0)
for k in range(9): place_cell(CELLS[k%3],k,k<3)
for o in OB.values(): o.location=(0,0,-400)
exec(compile(open(HERE+'/bronx_near_roof.py',encoding='utf-8').read(),'bronx_near_roof.py','exec'))
