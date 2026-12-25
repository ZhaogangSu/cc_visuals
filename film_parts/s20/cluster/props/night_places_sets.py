
SOD=(1,.35,.055); WARM=(1,.56,.22); TUNG=(1,.46,.15); LED=(.92,.96,1.); COOL=(.74,.92,1.); MERC=(.70,.93,1.); RED=(1,.035,.015); GRN=(.04,1,.16); BLU=(.05,.14,1); GOLD=(1,.52,.07); PINK=(1,.10,.33); VIO=(.5,.07,1); WW=(1,.62,.30)
SNOW=(.72,.75,.80); ASPH=(.035,.036,.040); SLUSH=(.20,.21,.23); BRICK=[(.20,.095,.065),(.25,.13,.09),(.17,.10,.08),(.36,.27,.19),(.42,.37,.30),(.15,.13,.12)]; STONE=(.42,.39,.34); STEEL=(.05,.05,.055); CONC=(.33,.32,.31)
lum=lambda c:.25*c[0]+.65*c[1]+.1*c[2]
def streetlamp(P,x,y,rot=0,h=9.,col=SOD,I=1500,ton=0.,arm=2.2,halo=1.,refl=None,kind=1,pole=True):
    a=math.radians(rot); dx,dy=-math.sin(a),math.cos(a); e=(x+dx*arm,y+dy*arm,h)
    if pole: P.tube([(x,y,0),(x,y,h-.6),(x+dx*arm*.4,y+dy*arm*.4,h-.1),e],[.10,.07,.05,.05],STEEL)
    P.box(e[0]-.2,e[0]+.2,e[1]-.2,e[1]+.2,h+.02,h+.16,STEEL,cell=9,shadow=False)
    P.lamp((e[0],e[1],h-.08),col,I,.17,kind,ton,halo,refl)
CARC=[(.02,.02,.022),(.30,.31,.32),(.55,.55,.55),(.10,.02,.02),(.03,.05,.12),(.08,.08,.09),(.16,.15,.13)]
def car(P,x,y,rot,col=None,z=0.,geo=None,snow=False,L=4.7,W=1.84,suv=False):
    m0=P.M.copy(); P.M=P.M@Matrix.Translation((x,y,z))@Matrix.Rotation(math.radians(rot),4,'Z'); c=col or P.R.choice(CARC); k=dict(cell=9,prm=(.3,0,.1),geo=geo); w=W/2; l=L/2; hb=.98 if suv else .88; ht=1.78 if suv else 1.42; top=SNOW if snow else c; gl=(.012,.013,.016)

    P.quad((-w,-l,.32),(w,-l,.32),(w*.97,-l+.08,hb),(-w*.97,-l+.08,hb),c,**k); P.quad((w,l,.30),(-w,l,.30),(-w*.94,l-.12,hb-.16),(w*.94,l-.12,hb-.16),c,**k)
    for s in(1,-1):
        a,b=(-l,l) if s>0 else (l,-l); za,zb=(hb,hb-.16) if s>0 else (hb-.16,hb); P.quad((s*w,a,.30),(s*w,b,.30),(s*w*.95,b-s*.1,zb),(s*w*.95,a+s*.08,za),c,**k)
        for yy in(-l*.62,l*.62): P.box(s*w-.12,s*w+.02,yy-.33,yy+.33,0,.62,(.01,.01,.01),cell=9,geo=geo,shadow=False)
    ya,yb,yc,yd=(-l+.15,-l+.45,l*.10,l*.42) if suv else (-l+.55,-l+1.30,l*.16,l*.46); zt=ht+(.1 if snow else 0); wt=w*.76; ws=w*.94
    P.quad((-ws,yd,hb-.08),(ws,yd,hb-.08),(ws,l-.12,hb-.15),(-ws,l-.12,hb-.15),top,**k); P.quad((-ws,-l+.08,hb),(ws,-l+.08,hb),(ws,ya,hb),(-ws,ya,hb),top,**k)
    P.quad((ws,yd,hb-.08),(-ws,yd,hb-.08),(-wt,yc,ht),(wt,yc,ht),SNOW if snow else gl,**k); P.quad((-ws,ya,hb),(ws,ya,hb),(wt,yb,ht),(-wt,yb,ht),gl,**k); P.quad((-wt,yb,zt),(wt,yb,zt),(wt,yc,zt),(-wt,yc,zt),top,**k)
    for s in(1,-1): q=[(s*ws,ya,hb),(s*ws,yd,hb-.08),(s*wt,yc,ht),(s*wt,yb,ht)]; P.quad(*(q if s>0 else [q[1],q[0],q[3],q[2]]),gl,**k)
    P.M=m0
def lane(P,p0,deg,speed,L,n,z=0.,body=True,head=900.,tail=26.,halo=.8,pool=9.,refl=0.,tilt=None,jam=False,taxi=.12,ton=(0,.6),wet=None,hearse=False):
    """render script"""
    a=math.radians(deg); d=(-math.sin(a),math.cos(a),0); e=(d[1],-d[0]); v=tuple(x*speed for x in d) if speed else None; ph=0.
    for i in range(n):
        ph=(i+P.R.uniform(-.28,.28)*(0.5 if jam else 1))*L/n; t=P.R.uniform(*ton); suv=P.R.random()<.4; tx=P.R.random()<taxi; W=1.9; ln=4.8; off=(0,0) if v else (d[0]*ph,d[1]*ph); vv=v or None; hd=d if tilt is None else tuple(V(d)*.8+V(tilt)); bk=tuple(-V(d)) if tilt is None else tuple(V(d)*-.8+V(tilt)); sd=P.R.random()
        if body:
            geo=None
            if v: geo=P.car; P.mv=dict(vel=np.array(P.M.to_3x3()@V(v),np.float32),trk=np.array((L,ph%L,0),np.float32))
            car(P,p0[0]+off[0],p0[1]+off[1],deg,(.62,.36,.02) if tx else None,z,geo,suv=suv)
        hc=P.R.choice(((1,.80,.52),(1,.90,.74),(.88,.95,1.)))
        for s in(-.68,.68):
            for f,c,I,r,dn,pl in((2.38,hc,head*P.R.uniform(.7,1.2),.085,hd,pool if s<0 else 0),(-2.4,RED,tail*P.R.uniform(.7,1.4),.10,bk,0)):
                P.lamp((p0[0]+off[0]+d[0]*f+e[0]*s,p0[1]+off[1]+d[1]*f+e[1]*s,z+(.72 if f>0 else .84)),c,I,r,0,t,halo if f>0 else 0,(refl,z+.02,12.) if refl else (0,z,1),dn,vv,L,ph%L,pl,0,sd,bake=False)
        if tx and body: P.lamp((p0[0]+off[0],p0[1]+off[1],z+1.62),(1,.72,.36),9,.12,0,t,0,None,None,vv,L,ph%L,bake=False)
def tree(P,x,y,h,seed,base=(.05,.04,.035),r=None,levels=4,snow=False,spread=1.):
    R=random.Random(seed); segs=[]; r=r or h*.022
    def grow(p,d,l,r,k):
        n=3 if k==0 else 2; q=p
        for i in range(n):
            d=(d+V((R.uniform(-1,1),R.uniform(-1,1),R.uniform(-.2,.5)))*.17*spread).normalized(); q2=q+d*l/n; segs.append((q.copy(),q2.copy(),r*(1-.3*i/n),r*(1-.3*(i+1)/n),k)); q=q2
            if k<levels and i>0 or (k==0 and i==1):
                for _ in range(2 if k<2 else 1):
                    a=R.uniform(0,6.28); s=V((math.cos(a),math.sin(a),R.uniform(.3,.9))); grow(q,(d*.7+s*.75*spread).normalized(),l*R.uniform(.55,.75),r*.52,k+1)
        if k<levels: grow(q,(d+V((R.uniform(-1,1),R.uniform(-1,1),.1))*.4).normalized(),l*.62,r*.55,k+1)
    grow(V((x,y,0)),V((0,0,1)),h*.40,r,0)
    for a,b,ra,rb,k in segs: P.tube([a,b],[ra,rb],base,3 if k>0 else 5,shadow=k<3)
    return segs
def person(P,x,y,z=0,h=1.7,c=(.03,.03,.04)):
    k=P.R; c=k.choice((c,c,(.05,.02,.02),(.02,.03,.06),(.09,.08,.07))); s=k.uniform(-.06,.06); a=k.uniform(-.12,.12)
    for e in(-.09,.09): P.tube([(x+e+a*e*5,y+e,z),(x+e*.8+s,y,z+h*.48)],[.055,.085],(.015,.015,.02),4)
    P.tube([(x+s,y,z+h*.36),(x+s,y,z+h*.62),(x+s*1.3,y+.03,z+h*.80),(x+s*1.4,y+.03,z+h*.85)],[.20,.19,.23,.09],c,6); P.tube([(x+s*1.5,y+.05,z+h*.85),(x+s*1.5,y+.05,z+h*.90),(x+s*1.5,y+.05,z+h*.97),(x+s*1.5,y+.05,z+h)],[.05,.095,.10,.05],(.05,.04,.04),6)
    for e in(-1,1): P.tube([(x+s+e*.21,y,z+h*.79),(x+s+e*.27,y+.04,z+h*.60),(x+s+e*.17,y+.16,z+h*.52)],[.07,.06,.045],c,4)
def bumps(amp,sc,zmin=None,seed=0.):
    def f(p):
        for i in range(len(p)): p[i,2]+=amp*(noise.noise(V((p[i,0]*sc+seed,p[i,1]*sc,seed)))+.4*noise.noise(V((p[i,0]*sc*3.1,p[i,1]*sc*3.1,seed))))
        return p
    return f
def shelf(P,o,r,w,h,col,cd,nx,nz,ton=0,seed=0,kind=2,spread=.35,floor=.18,tints=None):
    """render script"""
    R=random.Random(seed); o=V(o); r=V(r); s=R.random(); nn=r.cross(Z1); nn=-nn if (nn.dot(V((0,1,0)))<0) else nn; vs=[];fs=[];cs=[]
    def put(u0,u1,v0,v1,c,d):
        n=len(vs); vs.extend([o+r*(w*u0)+Z1*(h*v0)+nn*d,o+r*(w*u1)+Z1*(h*v0)+nn*d,o+r*(w*u1)+Z1*(h*v1)+nn*d,o+r*(w*u0)+Z1*(h*v1)+nn*d]); fs.append((n,n+1,n+2,n+3)); cs.extend([tuple(c)]*4)
    c0=V(col); rows=max(2,nz//2); m=max(2,int(w/1.1)); wob=[R.uniform(.55,1.25) for _ in range(m+1)]
    for i in range(m):
        for j in range(4): put(i/m,(i+1)/m,j/4*.92,(j+1)/4*.92,c0*(floor+(1-floor)*(.35+.2*j))*wob[i],0)
    for i in range(m): put((i+.08)/m,(i+.92)/m,.93,.985,c0*(2.4 if R.random()<.85 else .7),.004)
    top=.62+.2*R.random()
    for j in range(rows):
        v0=top*j/rows; dv=top/rows; put(0,1,v0,v0+dv*.12,c0*.12,.006); u=0.
        while u<1:
            du=R.uniform(.35,1.7)/nx; run=R.randint(1,5); hh=R.uniform(.45,.92); c=c0.copy()
            if tints and R.random()<.55: c=c.lerp(V(R.choice(tints)),R.uniform(.35,.85))
            c*=math.exp(spread*R.gauss(0,1))*(.35+.5*(j+1)/rows)
            if R.random()<.22: u+=du*run; continue
            for k in range(run):
                if u+du<1: put(u+du*.06,u+du*.94,v0+dv*.12,v0+dv*(.12+.85*hh*R.uniform(.9,1.05)),c*R.uniform(.8,1.2),.01)
                u+=du
    P.shine(vs,fs,cs,cd,kind=kind,ton=ton,seed=s)
def person_dark(P,x,y,z,h,w=.23): P.quad((x+w,y,z),(x-w,y,z),(x-w*.8,y,z+h*.84),(x+w*.8,y,z+h*.84),(.02,.018,.02),cell=9); P.quad((x+.11,y,z+h*.85),(x-.11,y,z+h*.85),(x-.09,y,z+h),(x+.09,y,z+h),(.03,.02,.02),cell=9)

def place_dyker():
    P=Place('place_dyker',cell=2.2,vox=2.8,thr=.38,seed=11,amb=.10); R=P.R; C9=[RED,GRN,BLU,GOLD,(1,.22,.03),VIO]
    PAL=[(C9,9),([WW],2),([RED,GRN],4),([COOL],1),([BLU],3),([BLU,COOL],1),([RED],2),([RED,COOL],1),([PINK,VIO,BLU],2),([GOLD],2),([GRN],2),([VIO],1)]; PAL=[p for p,n in PAL for _ in range(n)]
    def string(pts,sp,pal,I,ton,kind=0,r=.022,jit=.03,block=1):
        pts=[V(p) for p in pts]; i=0; T=sum((b-a).length for a,b in zip(pts,pts[1:])); done=0
        for a,b in zip(pts,pts[1:]):
            L=(b-a).length; n=max(1,int(L/sp))
            for k in range(n):
                p=a.lerp(b,(k+.5)/n)+V((R.gauss(0,jit),R.gauss(0,jit),R.gauss(0,jit))); P.lamp(p,pal[(i//block)%len(pal)],3.2*I*R.uniform(.7,1.3)*min(2.2,.45/max(.2,lum(pal[(i//block)%len(pal)]))),r,kind,ton+.10*(done+(k/n)*L)/max(T,.1),6. if i%45==22 else 0,sp=sp); i+=1
            done+=L
    def ball(c,rad,n,pal,I,ton,kind=0):
        for _ in range(n): a=R.uniform(0,6.283); z=R.uniform(-.3,1); q=math.sqrt(max(0,1-z*z)); P.lamp((c[0]+rad[0]*q*math.cos(a),c[1]+rad[1]*q*math.sin(a),c[2]+rad[2]*z),R.choice(pal),2.2*I*R.uniform(.7,1.3),.02,kind,ton+R.uniform(0,.05),0,sp=.25)
    def inflatable(x,y,s,parts,ton):
        for (dx,dz,r,rz,c,cd) in parts:
            vs=[];fs=[];n=10;m=6
            for j in range(m+1):
                a=math.pi*j/m
                for i in range(n): b=2*math.pi*i/n; vs.append(V((x+(dx+r*math.sin(a)*math.cos(b))*s,y+r*math.sin(a)*math.sin(b)*s,(dz-rz*math.cos(a))*s)))
            for j in range(m):
                for i in range(n): fs.append((j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i))
            cs=[tuple(V(c)*(.55+.6*math.exp(-((v.z/s-.5)/.7)**2))) for v in vs]; P.shine(vs,fs,cs,cd,ton=ton)
        P.fill((x,y+.8,s*.8),parts[0][4],55*s,ton)
    SNOWMAN=[(0,.55,.55,.55,(.9,.95,1),75),(0,1.35,.38,.38,(.9,.95,1),75),(0,1.80,.24,.10,(.02,.02,.02),20),(0,1.10,.36,.09,RED,45)]; SANTA=[(0,.6,.55,.62,RED,60),(0,1.35,.27,.3,(1,.6,.42),70),(0,1.18,.28,.2,(1,1,1),80),(.05,1.72,.2,.26,RED,60)]
    SOLD=[(0,.35,.2,.4,(.03,.05,.25),30),(0,1.05,.24,.42,RED,60),(0,1.62,.15,.17,(1,.6,.4),70),(0,2.0,.17,.3,(.05,.05,.06),20)]
    def house(x,y,rot,w,level,ton,row=0):
        P.at(x,y,0,rot); d=R.uniform(11,13); h=R.choice((5.9,6.4,6.6)); base=R.choice(BRICK[:5]); fl=h/2; hw=w/2; lit=.35 if level else .2
        P.building(-hw,hw,-d,0,h,base,lit,cw=w/3,ch=fl,par=0,sides='nsew'); hip=R.random()<.5; rh=R.uniform(2.,2.8); o=.45; rf=SNOW; A=[(-hw-o,o,h),(hw+o,o,h),(hw+o,-d-o,h),(-hw-o,-d-o,h)]
        if hip: r0,r1=(-hw+w*.38,-d/2,h+rh),(hw-w*.38,-d/2,h+rh); P.quad(A[1],A[0],r0,r1,rf); P.quad(A[3],A[2],r1,r0,rf); P.quad(A[2],A[1],r1,r1,rf); P.quad(A[0],A[3],r0,r0,rf)
        else: r0,r1=(0,o,h+rh),(0,-d-o,h+rh); P.quad(A[2],A[1],r0,r1,rf); P.quad(A[0],A[3],r1,r0,rf); P.quad((hw,0,h),(-hw,0,h),(0,0,h+rh),(0,0,h+rh),base); P.quad((-hw,-d,h),(hw,-d,h),(0,-d,h+rh),(0,-d,h+rh),base)

        P.box(-1.4,1.4,0,2.0,0,1.0,CONC,SNOW,cell=2); P.pane((.55,.06,1.0),(-.55,.06,1.0),(-.55,.06,3.0),(.55,.06,3.0),WARM,18,ton=.1+.5*R.random())
        if R.random()<.6: P.box(-1.7,1.7,0,1.9,3.5,3.7,(.5,.5,.5),SNOW,cell=2); [P.tube([(s*1.55,1.75,1),(s*1.55,1.75,3.5)],.09,(.6,.6,.6)) for s in(-1,1)]
        if level==0:
            if R.random()<.5: string([(-hw-o,o,h),(hw+o,o,h)],.45,[WW],.7,ton)
            return
        pal=R.choice(PAL); pal2=R.choice(PAL); kd=lambda:R.choice((0,0,0,4,5)); I=.95

        string([A[3],A[0],A[1],A[2]],.30,pal,I,ton)
        if hip: string([A[0],r0,r1,A[1]],.32,pal,I,ton+.1)
        else: string([A[0],r0,A[1]],.28,pal,I*1.2,ton+.08); string([r0,r1],.35,pal,I,ton+.12)
        if level>1:
            n=int(w/.34)
            for k in range(n):
                xx=-hw+w*(k+.5)/n
                for j in range(R.choice((1,2,3,4))): P.lamp((xx,o+.02,h-.16-.17*j),(COOL if len(pal)>2 else pal[k%len(pal)]),.8,.018,4 if R.random()<.2 else 0,ton+.12+.1*k/n,0,sp=.25)

        for cx in range(3):
            for cy in range(2):
                X=-hw+w*(cx+.5)/3; Z=fl*(cy+.54); a,b=.23*w/3,.30*fl
                if cy==0 and cx==1: string([(-.75,.1,1),(-.75,.1,3.15),(.75,.1,3.15),(.75,.1,1)],.16,pal2,.5,ton+.2)
                elif R.random()<.4+.25*level: string([(X-a,.08,Z-b),(X+a,.08,Z-b),(X+a,.08,Z+b),(X-a,.08,Z+b),(X-a,.08,Z-b)],.17,pal2,.45,ton+.15+.05*cx)
        if level>1: string([(-hw,.1,fl),(hw,.1,fl)],.24,pal,.8,ton+.1); [string([(s*hw,.08,.3),(s*hw,.08,h)],.24,pal2,.8,ton+.12) for s in(-1,1)]

        for k in range(R.randint(2,3+level)): c=(R.choice((-1,1))*R.uniform(1.9,hw),R.uniform(.6,4.5),.45); s=R.uniform(.5,.95); ball(c,(s,s*.85,s*1.1),int(60+45*level),R.choice(PAL),.24,ton+.2)
        string([(-hw-.6,6.,.75),(-1.2,6.,.75)],.22,pal,.5,ton+.05); string([(1.2,6.,.75),(hw+.6,6.,.75)],.22,pal,.5,ton+.08)
        for k in range(2+level): string([(-1.1,2.4+k*.95,.0),(-1.05,2.4+k*.95,1.7),(-.6,2.4+k*.95,2.35),(0,2.4+k*.95,2.55),(.6,2.4+k*.95,2.35),(1.05,2.4+k*.95,1.7),(1.1,2.4+k*.95,0)],.2,[R.choice(pal)],.5,ton+.25+.03*k) if level>1 else None
        if R.random()<.35+.2*level:
            s=R.choice((-1,1)); th=R.uniform(4.5,9); sg=tree(P,s*(hw-.6),4.3,th,R.random(),levels=3); q=R.choice(PAL)
            for a,b,ra,rb,k in sg:
                L=(b-a).length; n=int(L/(.085 if k<2 else .15))
                for j in range(n): an=j*.9; e=(ra+.03); P.lamp(a.lerp(b,(j+.5)/n)+V((math.cos(an)*e,math.sin(an)*e,0)),R.choice(q),.6,.018,0,ton+.1+.25*min(1,a.z/th),0,sp=.2)
        elif R.random()<.6:
            X=R.choice((-1,1))*(hw-1.3); H=R.uniform(3.5,6.5); q=R.choice(PAL)
            for k in range(12): an=2*math.pi*k/12; string([(X+1.2*math.cos(an),3.6+1.2*math.sin(an),.2),(X,3.6,H)],.2,[q[k%len(q)]],.42,ton+.2)
            P.lamp((X,3.6,H+.15),(1,.9,.6),30,.16,4,ton+.35,.5)
        for k in range(R.randint(0,1+level)): inflatable(R.choice((-1,1))*R.uniform(1.7,hw-.4),R.uniform(1.4,5.6),R.uniform(.8,1.1+.25*level),R.choice((SNOWMAN,SANTA,SOLD)),ton+.3+.05*k)
        if level>2:
            for s in(-1,1): inflatable(s*2.1,2.6,1.35,SOLD,ton+.3)
            sx=R.uniform(-1,1); string([(sx+1.0*math.sin(k*4*math.pi/5)*1.,.6,h+rh+1.3+1.0*math.cos(k*4*math.pi/5)) for k in range(6)],.12,[GOLD],.8,ton+.4)
            for k in range(5): X=-hw+1+k*1.5; Z=h+.5+(.16*k); string([(X,.2,Z),(X+.15,.2,Z+.55),(X+.8,.2,Z+.55),(X+.95,.2,Z+1.0),(X+.8,.2,Z+.55),(X+.75,.2,Z)],.13,[WW] if k<4 else [RED],.55,ton+.42+.02*k,0)
        if R.random()<.35*level: P.fill((R.uniform(-2,2),4.5,.5),R.choice((RED,GRN,BLU,WW,WW,PINK)),420,ton+.1)
    P.ground(-78,78,-125,132,0,SNOW,cell=2.4,prm=(.9,0,.18)); P.ground(-5,5,-125,132,.05,ASPH,cell=1.8,prm=(.6,.9,.5)); P.ground(-78,78,112,122,.06,ASPH,cell=2.,prm=(.6,.9,.5))
    for s in(-1,1): P.ground(s*66-4.5,s*66+4.5,-125,112,.05,ASPH,cell=3,prm=(.6,.6,.5)); P.ground(s*7.2-1,s*7.2+1,-125,110,.08,(.3,.3,.31),cell=2)
    tn=lambda y:.62*(118-y)/240
    for s in(-1,1):
        for k in range(17):
            y=86-k*11.8; lv=R.choices((0,1,2,3),(.05,.25,.42,.28))[0]; house(s*15,y,-90*s*-1 if s<0 else 90,R.uniform(8.6,9.8),lv,tn(y)) if s<0 else house(15,y,90,R.uniform(8.6,9.8),lv,tn(y))
            house(s*51,y+R.uniform(-1,1),90 if s<0 else -90,R.uniform(8.6,9.8),R.choices((0,1,2),(.5,.38,.12))[0],tn(y)+.1)
    for k,x in enumerate((-60,-47,-34,-21,21,34,47,60)): house(x,106,0,10.5,(1,2,2,3,3,2,3,1)[k],.02+.03*k)
    P.at()
    for k in range(8):
        for s in(-1,1): streetlamp(P,s*6.3,100-k*30-(15 if s>0 else 0),90*s,8.,SOD,700,.05*k,1.6,.6)
    for k in range(6): streetlamp(P,-65+26*k,124,180,8.5,SOD,900,.03*k,2.,.7)
    lane(P,(-1.7,-122),0,.9,228,24,.06,head=500,halo=.5,pool=6,jam=True); lane(P,(3.6,-122),0,0,228,30,.06,head=0,tail=0,halo=0,pool=0); lane(P,(76,115),90,6,152,7,.07,head=700,pool=8); lane(P,(-76,119),-90,7,152,6,.07,head=700,pool=8)
    for k in range(260): s=R.choice((-1,1)); person(P,s*R.uniform(5.6,8.4),R.uniform(-110,110),.1,R.uniform(1.2,1.85))
    P.carlight=(.10,.08,.06); P.finish(); return P

def place_bridge():
    P=Place('place_bridge',cell=14.,thr=.25,amb=.05,seed=22); R=P.R; T=649.; SD=370.; H=211.; ZD=70.; GREY=(.34,.40,.42); WZ=(1.,0.2,1500.)
    def cab(x):
        a=abs(x)
        if a<=T: return ZD+12+(H-6-ZD-12)*(a/T)**2
        t=(a-T)/SD; return (H-6)*(1-t)+(ZD+3)*t-34*t*(1-t)*4*.5
    P.water.append([(-2300,-1300,0),(2300,-1300,0),(2300,1900,0),(-2300,1900,0)])
    for y in(-16,16):
        xs=np.linspace(-T-SD,T+SD,109); P.tube([(x,y,cab(x)) for x in xs],.55,GREY,5)
        for x in np.arange(-T-SD+15,T+SD-10,15.1):
            if cab(x)-ZD-7>2: P.tube([(x,y,ZD+7),(x,y,cab(x))],.10,GREY,3)
        n=int(2*(T+SD)/14.2)
        for k in range(n+1):
            x=-T-SD+2*(T+SD)*k/n; P.lamp((x,y,cab(x)+1.6),MERC,620,.28,2 if R.random()<.10 else 0,.72*k/n+R.uniform(0,.012),.9,WZ)

    for sx in(-1,1):
        X=sx*T
        for sy in(-1,1):
            for z0,z1 in((3,62),(84,186),(186,H-4)):
                w0,w1=[5.6-1.7*z/H for z in(z0,z1)]; d0,d1=[7.2-2.2*z/H for z in(z0,z1)]; Y=lambda z:sy*(17.5+3.2*(1-z/H)); q=[(X+a*w0,Y(z0)+b*d0/1.45,z0) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]+[(X+a*w1,Y(z1)+b*d1/1.45,z1) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]
                for f in((0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)): P.quad(*[q[i] for i in f],GREY,cell=7)
            P.box(X-5,X+5,sy*17.7-5,sy*17.7+5,62,84,GREY,cell=8)
        P.box(X-4,X+4,-14,14,192,H-6,GREY,cell=7); P.box(X-4.2,X+4.2,-14,14,56,64,GREY,cell=7)
        for k in range(8): a0,a1=math.pi*k/8,math.pi*(k+1)/8; P.quad((X+4,-13*math.cos(a0),180+12*math.sin(a0)),(X+4,-13*math.cos(a1),180+12*math.sin(a1)),(X+4,-13*math.cos(a1),193),(X+4,-13*math.cos(a0),193),GREY,cell=9)
        P.box(X-24,X+24,-34,34,0,3.5,CONC,cell=8)
        for sy in(-1,1):
            for z,I in((6,26000),(88,30000)):
                for a in(-1,1): P.fill((X+a*19,sy*17+sy*16,z),(.62,.86,1),I,.35+.1*(sx+1))
            P.lamp((X,sy*17.5,H+2.5),RED,2600,.45,3,.1,1.3,(1.,.2,1500)); P.lamp((X,sy*17.5+sy*6,132),RED,900,.3,0,.12,.8)
            P.lamp((X-12*sx,sy*33,5),(.05,1,.25),300,.25,0,.2,.6,WZ)

    xe=T+SD+420
    for z in(ZD,ZD+7): P.box(-xe,xe,-15,15,z-1.,z,(.12,.12,.13),(.06,.06,.065),cell=16)
    for y in(-15.2,15.2):
        P.tube([(x,y,ZD+7.6) for x in np.linspace(-xe,xe,80)],.45,GREY,4); P.tube([(x,y,ZD-.6) for x in np.linspace(-xe,xe,80)],.45,GREY,4)
        for k,x in enumerate(np.arange(-xe,xe-15,15.1)): P.tube([(x,y,ZD-.6),(x+15.1*(k%2),y,ZD+7.6),(x+15.1,y,ZD-.6)] if k%2 else [(x,y,ZD-.6),(x+7.5,y,ZD+7.6),(x+15.1,y,ZD-.6)],.26,GREY,3)
    for k,x in enumerate(np.arange(-xe+20,xe-20,46)):
        for y in(-14,14): P.lamp((x+(23 if y>0 else 0),y*.86,ZD+16.5),SOD,1500,.2,1,.72*(x+xe)/(2*xe)+R.uniform(0,.1),.55,(.8,.2,900)); P.tube([(x+(23 if y>0 else 0),y,ZD+7),(x+(23 if y>0 else 0),y,ZD+16.5)],.12,STEEL,3)
        P.lamp((x+11,0,ZD+5.6),(1,.50,.16),700,.3,1,.72*(x+xe)/(2*xe),0)
    for z,ys in((ZD+7,(3.5,7.2,11)),(ZD,(3.5,7.2,11))):
        for y in ys: lane(P,(-xe,-y),-90,R.uniform(20,25),2*xe,34,z,head=1100,tail=60,halo=.7,pool=0,tilt=(0,.55,.12),taxi=.05,body=False,refl=0); lane(P,(xe,y),90,R.uniform(20,25),2*xe,34,z,head=1100,tail=60,halo=.7,pool=0,tilt=(0,.55,.12),taxi=.05,body=False)

    for s in(-1,1):
        P.quad((s*1030,-900,.4),(s*2300,-900,.4),(s*2300,520,.4),(s*1060,520,.4),(.05,.055,.05),cell=60) if s>0 else P.quad((s*2300,-900,.4),(s*1030,-900,.4),(s*1060,520,.4),(s*2300,520,.4),(.05,.055,.05),cell=60)
        P.box(s*1019-22,s*1019+22,-22,22,0,ZD+3,CONC,cell=12)
        for k in range(8): X=s*(1080+k*44); P.box(X-3,X+3,-13,13,0,ZD-1,CONC,cell=12)
        for k in range(85): X=s*(1060+R.random()**1.2*1150); Y=R.uniform(-800,500); h=R.uniform(7,12); P.building(X-9,X+9,Y-7,Y+7,h,R.choice(BRICK),.25,cell=20,par=0); P.lamp((X+13,Y+R.uniform(-10,10),8.5),R.choice((SOD,SOD,SOD,LED)),900,.2,1,R.uniform(.1,.95),.5)
        for k in range(26): t=k/25; P.lamp((s*(1052+30*t),-880+1390*t,7.5),SOD,1000,.2,1,.2+.6*t,.5,(1.,.2,500))

    for X,Y,L,h in((-330,620,120,7),(420,330,30,4)): P.box(X-L/2,X+L/2,Y-L*.08,Y+L*.08,.2,h,(.10,.03,.02),cell=9); P.box(X+L*.32,X+L*.45,Y-L*.06,Y+L*.06,h,h+L*.11,(.6,.6,.6),cell=5); P.lamp((X+L*.38,Y,h+L*.16),LED,900,.2,0,.5,.7,(1.,.2,400)); P.lamp((X-L*.46,Y,h+L*.08),LED,700,.2,0,.52,.7,(1.,.2,400)); [P.lamp((X-L*.3+k*L*.14,Y+L*.07,h+1.5),WW,140,.15,0,.5,0,(1.,.2,300)) for k in range(5)]
    P.finish(); return P

def place_junkyard():
    P=Place('place_junkyard',cell=2.4,thr=.25,seed=33,amb=.05); R=P.R; RUST=[(.22,.09,.05),(.05,.10,.20),(.28,.28,.27),(.30,.05,.03),(.10,.17,.10),(.40,.38,.33),(.04,.04,.05),(.34,.22,.05)]; CNT=[(.34,.07,.03),(.04,.11,.24),(.35,.16,.03),(.05,.16,.10),(.36,.36,.35),(.22,.05,.05)]
    P.ground(-135,135,-110,95,0,(.30,.30,.31),cell=1.9,prm=(.85,.95,.95),bend=bumps(.10,.12)); P.ground(-135,135,70,80,.14,ASPH,cell=2.5,prm=(.6,1,.5))
    def crush(x,y,rot,n,s=0.):
        z=0.
        for k in range(n):
            h=R.uniform(.38,.62) if R.random()<.8 else R.uniform(.9,1.15); m=P.M.copy(); P.M=P.M@Matrix.Translation((x+R.uniform(-.25,.25),y+R.uniform(-.2,.2),z))@Matrix.Rotation(math.radians(rot+R.gauss(0,4)),4,'Z'); l,w=R.uniform(2.1,2.45),R.uniform(.8,.95); c=R.choice(RUST); d=h*.28
            P.box(-l,l,-w,w,.04,h-d,c,cell=5); q=[(-l*.55,-w*.8,h),(l*.35,-w*.8,h-.03),(l*.35,w*.8,h),(-l*.55,w*.8,h-.03)]; P.quad(*q,SNOW if k==n-1 else c,cell=5); b=[(-l*.9,-w,h-d),(l*.75,-w,h-d),(l*.75,w,h-d),(-l*.9,w,h-d)]
            for i in range(4): P.quad(b[i],b[(i+1)%4],q[(i+1)%4],q[i],(.015,.015,.017) if h>.8 else c,cell=5)
            P.M=m; z+=h
    for row,(y,a) in enumerate(((36,0),(14,0),(-9,0),(-32,0),(-52,0))):
        for k in range(26):
            x=-88+k*5.3+R.uniform(-.4,.4)
            if abs(x-8)<7 or abs(x+52)<4 or R.random()<.07: continue
            crush(x,y+R.uniform(-.6,.6),R.gauss(0,3),R.randint(3,7)); crush(x,y-2.4+R.uniform(-.3,.3),R.gauss(0,3),R.randint(3,8))
    def cont(x,y,z,rot,c,n=0):
        m=P.M.copy(); P.M=P.M@Matrix.Translation((x,y,z))@Matrix.Rotation(math.radians(rot),4,'Z'); P.box(-6.1,6.1,-1.22,1.22,.05,2.59,c,SNOW,cell=2.);
        for k in range(20): X=-5.9+k*.62; P.box(X-.09,X+.09,-1.28,1.28,.15,2.45,[v*.75 for v in c],cell=9,shadow=False)
        P.M=m
    for k in range(6):
        for j in range(4):
            n=R.randint(2,4)
            for z in range(n): cont(58+ (k%3)*13.2,-70+j*3.+(k//3)*42,z*2.6,0,R.choice(CNT))
    for z in range(3): cont(-100,-60,z*2.6,90,R.choice(CNT)); cont(-96.5,-60,z*2.6,90,R.choice(CNT)); cont(-100,-47,z*2.6,90,R.choice(CNT))

    for a,b in(((-108,58),(-14,58)),((2,58),(108,58)),((108,58),(108,-90)),((-108,-90),(-108,58))):
        a,b=V((*a,0)),V((*b,0)); n=int((b-a).length/2.4)
        for k in range(n):
            p,q=a.lerp(b,k/n),a.lerp(b,(k+1)/n); c=R.choice(((.22,.23,.24),(.24,.24,.25),(.20,.13,.09))); P.quad(q,p,p+Z1*3,q+Z1*3,c,cell=9) ; P.quad(p-Y1*.05,q-Y1*.05,q-Y1*.05+Z1*3,p-Y1*.05+Z1*3,c,cell=9,shadow=False)
        P.tube([a+Z1*3.3,b+Z1*3.3],.08,(.3,.3,.3),3)

    for i,(x,y,h,t) in enumerate(((-58,2,24,.05),(10,-22,26,.38),(66,24,24,.62))):
        P.tube([(x,y,0),(x,y,h)],[.28,.14],(.0012,.0012,.0013),6)
        for k in range(4): a=k*math.pi/2+.5; P.lamp((x+1.0*math.cos(a),y+1.0*math.sin(a),h-.1),SOD,44000,.34,1,t+.05*k,1.9)
        P.box(x-1.2,x+1.2,y-1.2,y+1.2,h+.3,h+.5,STEEL,cell=9,shadow=False)
    P.box(-46,-34,42,48,.4,3.4,(.45,.45,.42),SNOW,cell=2);
    for X in(-44,-40.6,-37): P.pane((X+1.1,48.06,1.3),(X-.5,48.06,1.3),(X-.5,48.06,2.6),(X+1.1,48.06,2.6),(1,.74,.42) if X>-44 else (.75,.93,1),130,ton=.3,kind=2)
    P.fill((-40,50,2),(1,.74,.42),120,.3); P.tube([(-32,49,0),(-32,49,10)],.1,STEEL); P.lamp((-32,49.4,10),(.66,.86,1),9000,.26,2,.55,1.1)
    for k in range(9): car(P,-24+k*2.9+(16 if k>4 else 0),44,R.gauss(180,3),z=.05,snow=R.random()<.6,suv=True)

    x,y=30,-2; P.box(x-1.8,x+1.8,y-2.6,y+2.6,.3,3.2,(.5,.28,.02),SNOW,cell=2); P.tube([(x,y,3),(x-13,y+2,17)],[.45,.25],(.5,.28,.02),4,True); P.tube([(x-13,y+2,17),(x-21,y+3,10)],[.28,.2],(.5,.28,.02),4,True); P.tube([(x-21,y+3,10),(x-21,y+3,7)],.07,STEEL,3); P.box(x-22.4,x-19.6,y+2,y+4,5.6,7,(.05,.05,.05),cell=9); P.lamp((x-13,y+2,17.6),RED,420,.16,3,.7,.9); P.lamp((x-1,y+2.7,2.9),LED,1500,.14,0,.6,.6)

    for x0,t in((-84,.7),):
        y=-104; C=(.10,.18,.32)
        for a in(-13,13):
            for b in(-8,8): P.tube([(x0+a,y+b,0),(x0+a*.92,y+b*.8,38)],.62,C,4)
            P.tube([(x0+a,y-8,13),(x0+a,y+8,13)],.5,C,4); P.tube([(x0+a,y-8,37),(x0+a,y+8,37)],.5,C,4)
        for b in(-8,8): P.tube([(x0-13,y+b,13),(x0+13,y+b,13)],.55,C,4); P.tube([(x0-13,y+b*.8,37),(x0+13,y+b*.8,37)],.6,C,4); P.tube([(x0-13,y+b,13),(x0+13,y+b*.8,37)],.3,C,4)
        for b in(-2.6,2.6):
            P.tube([(x0-30,y+b,39),(x0+62,y+b,39)],.65,C,4); P.tube([(x0-30,y+b,41.4),(x0+62,y+b,41.4)],.3,C,3)
            for k in range(23): P.tube([(x0-30+k*4,y+b,39 if k%2 else 41.4),(x0-26+k*4,y+b,41.4 if k%2 else 39)],.14,C,3)
            P.tube([(x0+62,y+b,41),(x0+12,y+b*.3,62),(x0-30,y+b,41)],.2,C,3); P.tube([(x0+34,y+b,41),(x0+12,y+b*.3,62)],.2,C,3)
        for s in(-1,1): P.tube([(x0+12+s*2.,y+s*5.5,38),(x0+12,y,62.5)],.55,C,4)
        P.box(x0-24,x0-10,y-3.5,y+3.5,41.5,46.5,(.30,.32,.34),SNOW,cell=3); P.box(x0+30,x0+33,y-1.5,y+1.5,35.4,38,(.4,.4,.4),cell=2); P.lamp((x0+31.5,y+1.8,36.2),LED,500,.2,0,t+.15,.6)
        P.tube([(x0+31,y,38),(x0+31,y,17)],.05,STEEL,3); P.box(x0+25,x0+37,y-1.2,y+1.2,14.2,16.8,(.34,.07,.03),cell=2)
        for k in range(8): P.lamp((x0-22+k*11.5,y+3.2,38.),LED if k%3 else SOD,1100,.2,0 if k%3 else 1,t+.02*k,.6)
        P.lamp((x0+12,y,63.4),RED,900,.3,3,t,1.); P.lamp((x0+62,y,42.4),RED,600,.25,3,t,.8)
        for a in(-13,13): P.lamp((x0+a,y+8.8,13.8),LED,1000,.22,0,t+.1,.7); P.fill((x0+a*.5,y+16,4),(.8,.9,1),1100,t+.1)
    for k in range(6): streetlamp(P,-120+k*48,82,180,10,SOD,1600,.02+.12*k,2.6,.8)
    lane(P,(134,73),90,9,268,3,.15,pool=10); lane(P,(-134,77),-90,10,268,3,.15,pool=10)
    P.steam((-37,45,4),9,2.6,7,(.7,.1,1.0),(.10,.055,.03),.2); P.finish(); return P

CNW=['海鲜酒家','金店','珠宝','茶庄','大饭店','面家','药行','烧腊','银楼','餐厅','旅行社','点心','酒楼','参茸','书局','粥粉面','理发','鱼蛋','糕饼','超级市场']; CNH=['新发金店','南北行参茸海味','金龙大酒楼','福州鱼丸','长乐海鲜','平安旅行社','合兴茶庄','东风糕饼','美丽发廊','永丰果菜','兴隆超级市场','万寿药房','华美珠宝','鸿运烧腊']
def blade(P,x,y,side,z,h,w,style,t,word=None,fine=False):
    """render script"""
    R=P.R; x0=x+side*.35; x1=x0+side*w; a,b=min(x0,x1),max(x0,x1); word=word or R.choice(CNW); n=len(word); s=min(h/(n*1.08),w*.86); xm=(a+b)/2; kd=2
    bg,fg=[((.55,.015,.01),(1,.66,.16)),((.9,.42,.05),(.5,.01,.005)),((.02,.015,.015),RED),((.02,.02,.02),GOLD),((.02,.02,.02),GRN),((.9,.92,.85),(.6,.01,.01)),((.015,.02,.03),(.1,.6,1)),((.02,.01,.02),PINK)][style]
    cdb=(70,120,4,4,4,240,4,4)[style]; cdf=(520,40,620,620,420,30,420,520)[style]
    P.box(a,b,y-.18,y+.18,z,z+h,(.04,.02,.02),cell=9)
    for f in(1,-1):
        Y=y+f*.2; q=[(b,Y,z),(a,Y,z),(a,Y,z+h),(b,Y,z+h)]; P.pane(*(q if f>0 else q[::-1]),bg,cdb,ton=t,kind=kd,seed=.3)
        if f>0 or fine:
            for i,ch in enumerate(word): P.text(ch,(xm,Y+f*.03,z+h-h*(i+.5)/n),(-f,0,0),(0,0,1),s,fg,cdf,ton=t,kind=kd,seed=.31)
        if style in(0,2,3,4,6,7) :
            c=fg if style else GOLD; e=.07; YY=Y+f*.04
            for u0,u1,v0,v1 in((a,b,z,z+e),(a,b,z+h-e,z+h),(a,a+e,z,z+h),(b-e,b,z,z+h)): q=[(u1,YY,v0),(u0,YY,v0),(u0,YY,v1),(u1,YY,v1)]; P.pane(*(q if f>0 else q[::-1]),c,900,ton=t+.02,kind=kd)
        c=bg if style in(0,1,5) else fg; P.fill((xm,y+f*1.2,z+h/2),c,(cdb if style in(0,1,5) else 60)*w*h*.55,t)
        P.lamp((xm,Y+f*.1,z+h*.5),c,70*w*h*.5,.05,kd,t,0,(1.,.07,45.),(0,f,0),bake=False) if f>0 else None
def shopfront(P,w,z1,t,kind,name,seed):
    """render script"""
    R=random.Random(seed); m=.35
    if kind=='grocery': shelf(P,(w-m,.05,.15),(-1,0,0),w-2*m,2.75,(.72,1.,.80),125,max(6,int(w/.38)),9,t,seed,tints=[GRN,GOLD,(1,.25,.05),(1,.8,.3)]); c=(.80,1.,.86); I=420
    elif kind=='gold': shelf(P,(w-m,.05,.35),(-1,0,0),w-2*m,2.5,(1,.55,.13),260,max(6,int(w/.3)),8,t,seed,spread=.6,tints=[(1,.45,.05),RED]); c=(1,.6,.2); I=520
    elif kind=='shut': P.quad((w-m,.04,0),(m,.04,0),(m,.04,2.9),(w-m,.04,2.9),(.22,.22,.23)); c=WW; I=0
    else: shelf(P,(w-m,.05,.35),(-1,0,0),w-2*m,2.5,(1,.60,.26) if R.random()<.75 else (.85,.96,1),90,max(5,int(w/.45)),7,t,seed,tints=[RED,GOLD,(.4,.5,.6)]); c=(1,.72,.42); I=230
    if I: P.fill((w/2,1.3,1.9),c,I*w/6,t); P.lamp((w/2,.7,2.2),c,I*.35,.05,2,t,0,(1.,.07,40.),bake=False)
    z=3.0; h=min(1.15,z1-3.05); st=R.random(); bg,fg,cb,cf=[((.55,.012,.008),(1,.7,.2),60,430),((1,.5,.06),(.5,.01,.0),110,20),((.9,.95,.9),(.6,.01,.01),210,25),((.02,.16,.05),(1,.8,.3),40,380),((.02,.02,.02),RED,3,560)][0 if st<.42 else 1 if st<.6 else 2 if st<.74 else 3 if st<.86 else 4]
    if kind!='shut' or R.random()<.3:
        P.box(.1,w-.1,0,.3,z,z+h,(.05,.02,.02),SNOW,cell=9); P.pane((w-.15,.33,z+.05),(.15,.33,z+.05),(.15,.33,z+h-.05),(w-.15,.33,z+h-.05),bg,cb,kind=2,ton=t+.03); P.text(name,(w/2,.37,z+h/2),(-1,0,0),(0,0,1),h*.78,fg,cf,width=w*.86,kind=2,ton=t+.05); P.fill((w/2,1.6,z+h/2),bg if cb>30 else fg,cb*w*h*.4+90,t+.03)
def fire_escape(P,x,w,z0,floors,ch=3.1,c=(.03,.03,.03)):
    for k in range(floors):
        z=z0+k*ch; P.box(x,x+w,.05,1.1,z,z+.06,c,cell=9,shadow=False)
        for zz in(.5,1.): P.tube([(x,.05,z+zz),(x,1.1,z+zz),(x+w,1.1,z+zz),(x+w,.05,z+zz)],.022,c,3)
        for i in range(int(w/.3)+1): P.tube([(x+i*.3,1.1,z),(x+i*.3,1.1,z+1.)],.012,c,3)
        if k: a,b=(x+.3,x+w-.5) if k%2 else (x+w-.5,x+.3); [P.tube([(a,yy,z-ch+.06),(b,yy,z)],.03,c,3) for yy in(.45,.95)]
def chinatown_row(P,xs,y0,y1,hh,kinds,tf,sodium=False,fe=.5,names=CNH,lit=.2,cw=2.2):
    R=P.R
    for s in(-1,1):
        y=y0
        while y<y1-4:
            w=min(R.uniform(6,10.5),y1-y); w=y1-y if y1-y-w<5 else w; fl=R.randint(*hh); h=4.2+fl*3.3+.4; b=R.choice(BRICK); P.at(s*xs,y if s>0 else y+w,0,90 if s>0 else -90); t=tf(y+w/2)
            P.building(0,w,-15,0,h,b,lit*R.uniform(.5,1.4),shop=4.2,cw=cw,ch=3.3,cell=1.6,par=.8); P.box(0,w,0,.45,h+.4,h+.95,[v*1.1 for v in b],SNOW,cell=3); k=R.choice(kinds)
            nsh=2 if w>8.4 else 1
            for j in range(nsh): m=P.M.copy(); P.M=P.M@Matrix.Translation((j*w/nsh,0,0)); shopfront(P,w/nsh,4.2,t+.03*j,R.choice(kinds),R.choice(names),R.random()); P.M=m
            if R.random()<fe: fire_escape(P,w*.25,w*.45,4.6,fl)
            if fl>=5 and R.random()<.6: X,Yy=w*R.uniform(.3,.7),-R.uniform(3,10); P.tube([(X,Yy,h),(X,Yy,h+2.2)],1.2,(.09,.06,.04),8); P.tube([(X,Yy,h+2.2),(X,Yy,h+3.1)],[1.3,.05],SNOW,8)
            P.at(); y+=w

def place_canal():
    P=Place('place_canal',cell=2.,thr=.55,vox=1.6,seed=44,amb=.10); P.edge=156.; R=P.R; X=13.; Y0,Y1=-135,135; tf=lambda y:.03+.62*(Y1-y)/(Y1-Y0)
    P.ground(-32,32,Y0-45,Y1+22,0,(.16,.16,.17),cell=2.); P.ground(-8.6,8.6,Y0-45,Y1+22,.06,ASPH,cell=1.3,prm=(.55,1.6,.4))
    for s in(-1,1): P.ground(s*9.1-.6,s*9.1+.6,Y0,Y1,.2,SLUSH,cell=1.6,prm=(.9,0,.9))
    for a,b in((Y0,-62),(-50,8),(20,76),(88,Y1)): chinatown_row(P,X,a,b,(3,6),['gold','gold','food','grocery','food','food','shut'],tf)
    ST=[0]*6+[1]*5+[2]*5+[3]*6+[4]*2+[5]+[6]+[7]
    for s in(-1,1):
        y=Y1-2
        while y>Y0+4:
            if not any(a<y<b for a,b in((-62,-50),(8,20),(76,88))):
                h=R.uniform(3.2,8.5); w=R.uniform(1.0,2.0); blade(P,s*X,y,-s,R.uniform(4.6,8.5),h,w,R.choice(ST),tf(y)+R.uniform(0,.12))
                if R.random()<.3: blade(P,s*X,y-.8,-s,R.uniform(12,15),R.uniform(2.5,4),1.5,R.choice(ST),tf(y)+R.uniform(0,.15))
            y-=R.uniform(3.6,8.)

    for x,z,t,c,sz in((-20,27,'金龙大酒楼',RED,3.4),(20.5,24,'珠宝城',GOLD,3.6)):
        P.text(t,(x,Y1-3,z+2),(-1,0,0),(0,0,1),sz,c,700,width=12.5,kind=2,ton=.1); P.fill((x,Y1,z+2),c,900,.1); [P.tube([(x+a,Y1-3.2,z-8),(x+a,Y1-3.2,z+4)],.08,STEEL,3) for a in(-5,0,5)]
    for y in(-56,14,82):
        for s in(-1,1): P.tube([(s*9.4,y+5,0),(s*9.4,y+5,6),(s*4.5,y+5,6.2)],.08,STEEL); P.box(s*4.5-.2,s*4.5+.2,y+4.9,y+5.1,5.3,6.4,(.02,.02,.02),cell=9); P.lamp((s*4.5,y+5.2,6.1),RED,130,.12,0,tf(y),.6,(1.,.07,30.),(0,1,0)); P.lamp((s*4.5,y+4.8,5.5),GRN,120,.12,0,tf(y),0,None,(0,-1,0)); P.lamp((s*9.4,y+5.2,2.7),(1,.3,.05),25,.12,0,tf(y),0)
    for k in range(9):
        for s in(-1,1): streetlamp(P,s*9.2,Y1-6-k*31-(15 if s>0 else 0),90*s,9,LED if k%3 else SOD,1300,tf(Y1-k*31),2.4,.5,(.8,.07,40.),0 if k%3 else 1)
    for k in range(5):
        y=110-k*46
        for j in range(26): u=j/25; P.lamp((-X+2*X*u,y,9.5-2.2*math.sin(math.pi*u)),RED if j%2 else GOLD,9,.10,5,tf(y)+.1*u,0,sp=1.)
    for x,d,v in((-6.6,180,2.2),(-3.4,180,3.4),(3.4,0,3.),(6.6,0,2.)): lane(P,(x,Y0-20 if d==0 else Y1+6),d,v,Y1-Y0+26,22,.07,head=900,tail=45,halo=.7,pool=7,refl=.45,jam=True)
    for k in range(330): s=R.choice((-1,1)); person(P,s*R.uniform(9.9,12.6),R.uniform(Y0,Y1),.05,R.uniform(1.5,1.85))

    y=Y0-38; c=(.62,.60,.55); P.M=Matrix.Translation((0,y,0))@Matrix.Diagonal((.72,1,.68,1))@Matrix.Translation((0,-y,0)); P.box(-15,-6,y-6,y,0,17,c,cell=1.6); P.box(6,15,y-6,y,0,17,c,cell=1.6); P.box(-15,15,y-6,y,17,23,c,SNOW,cell=1.6); P.box(-16,16,y-6.5,y+.6,20,21,c,SNOW,cell=1.6)
    for k in range(8): a0,a1=math.pi*k/8,math.pi*(k+1)/8; P.quad((6*math.cos(a0),y,11+6*math.sin(a0)),(6*math.cos(a1),y,11+6*math.sin(a1)),(6*math.cos(a1),y,17.05),(6*math.cos(a0),y,17.05),c,cell=2)
    for s in(-1,1):
        for k in range(5): P.tube([(s*(20+k*4.),y-4+k*1.2,0),(s*(20+k*4.),y-4+k*1.2,13)],.75,c,8,True)
        P.box(min(s*17,s*39),max(s*17,s*39),y-4,y+2,13,16,c,SNOW,cell=2); P.fill((s*11,y+9,1.),(1,.80,.52),1700,.72); P.fill((s*28,y+9,1.),(1,.80,.52),1100,.75)
    P.at()

    x,y=0.,92.; P.tube([(x,y,0),(x,y,3)],.32,(.8,.8,.8),10)
    for z in(.5,1.4,2.3): P.tube([(x,y,z),(x,y,z+.45)],.335,(.8,.18,.02),10)
    P.steam((x,y,3),16,3.4,6,(.5,-.3,1.5),(.30,.13,.09),.1); P.steam((-4,-10,.2),8,2.6,6,(.4,.2,.9),(.25,.10,.06),.6); P.carlight=(.12,.06,.04); P.finish(); return P

def place_eighth():
    P=Place('place_eighth',cell=2.,thr=.5,vox=1.6,seed=55,amb=.10); P.edge=151.; R=P.R; X=12.5; Y0,Y1=-130,130; tf=lambda y:.03+.6*(Y1-y)/(Y1-Y0)
    P.ground(-32,32,Y0-10,Y1+22,0,(.42,.43,.46),cell=2.,prm=(.9,0,.7)); P.ground(-7.4,7.4,Y0-10,Y1+22,.06,(.06,.06,.065),cell=1.4,prm=(.6,1.2,.8))
    for s in(-1,1): P.ground(s*8.-.6,s*8.+.6,Y0,Y1,.22,(.5,.52,.55),cell=1.6,prm=(.9,0,.8))
    for a,b in((Y0,-72),(-58,-4),(10,62),(76,Y1)): chinatown_row(P,X,a,b,(1,2),['grocery','grocery','grocery','food','food','shut'],tf,fe=.25,lit=.22,cw=2.4)

    for s in(-1,1):
        y=Y1-5
        while y>Y0+5:
            if not any(a-3<y<b+3 for a,b in((-72,-58),(-4,10),(62,76))):
                w=R.uniform(4,6.5); P.at(s*X,y,0,90 if s>0 else -90); c=R.choice(((.05,.25,.10),(.35,.03,.02),(.05,.12,.30),(.45,.35,.05))); P.quad((w/2,1.9,2.75),(-w/2,1.9,2.75),(-w/2,.05,3.2),(w/2,.05,3.2),c)
                for j in range(int(w/.62)): xx=-w/2+.3+j*.62; P.quad((xx+.28,1.7,.55),(xx-.28,1.7,.55),(xx-.28,.8,1.0),(xx+.28,.8,1.0),R.choice(((.8,.30,.02),(.7,.05,.02),(.25,.5,.05),(.8,.65,.1),(.5,.6,.3))),cell=9)
                for j in range(3): P.lamp((-w/3+j*w/3,1.2,2.7),(.85,1.,.9),110,.09,2,tf(y)+.02*j,0,(1.,.07,30.))
            y-=R.uniform(7,13)
    P.at()
    for k in range(9): y=Y1-10-k*29; h=R.uniform(2.5,4); s=R.choice((-1,1)); blade(P,s*X,y,-s,4.8,h,1.1,R.choice((0,0,1,2,5,4)),tf(y)+.05)

    n=10; m=6; k=0; y=Y1-3
    while y>Y0:
        cnt=13; t=tf(y); sag=R.uniform(1.0,1.6)
        cur=lambda u:V((-X+.2+(2*X-.4)*u,y,8.4-sag*4*u*(1-u))); P.tube([cur(j/16) for j in range(17)],.02,(.02,.02,.02),3)
        for j in range(cnt):
            u=(j+.75)/(cnt+.5); c=cur(u)-Z1*.42; rr=.27*R.uniform(.92,1.08); vs=[];fs=[];cs=[]
            for a in range(m+1):
                th=math.pi*(.06+.88*a/m)
                for b in range(n): ph=2*math.pi*b/n; vs.append(c+V((rr*math.sin(th)*math.cos(ph),rr*math.sin(th)*math.sin(ph),-rr*.82*math.cos(th)))); q=.45+.75*math.sin(th)**2; cs.append((1.*q,.016*q*q,.008*q))
            for a in range(m):
                for b in range(n): fs.append((a*n+b,a*n+(b+1)%n,(a+1)*n+(b+1)%n,(a+1)*n+b))
            tt=t+.13*u+R.uniform(0,.02); P.shine(vs,fs,cs,330,ton=tt)
            for z0,z1,rad in((-.27,-.21,.12),(.21,.27,.12)): P.shine([c+V((rad*sx,rad*sy,z)) for z in(z0,z1) for sx,sy in((-1,-1),(1,-1),(1,1),(-1,1))],[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],GOLD,60,ton=tt)
            P.lamp(c+V((0,0,0)),(1,.03,.012),40,.16,0,tt,0,(1.,.07,45.))
        y-=6.6; k+=1
    for k in range(9):
        for s in(-1,1): streetlamp(P,s*8.2,Y1-8-k*30-(15 if s>0 else 0),90*s,9,SOD,1100,tf(Y1-k*30),2.,.6,(.8,.07,40.))
    for y in(-65,3,69):
        for s in(-1,1): P.lamp((s*4.5,y+5.2,6.1),GRN,130,.12,0,tf(y),.5,(1.,.07,30.),(0,1,0)); P.tube([(s*8.2,y+5,0),(s*8.2,y+5,6),(s*4.5,y+5,6.2)],.08,STEEL)
    for x,d,v in((-2.,180,4.),(2.,0,4.5)): lane(P,(x,Y0-8 if d==0 else Y1+6),d,v,Y1-Y0+14,13,.07,head=900,tail=40,halo=.7,pool=8,refl=.45)
    for s in(-1,1):
        for k in range(38): y=Y0+3+k*6.7; car(P,s*6.1,y,0 if s>0 else 180,z=.07,snow=R.random()<.6,suv=R.random()<.4) if not any(a<y<b for a,b in((-72,-58),(-4,10),(62,76))) else None
    for k in range(190): s=R.choice((-1,1)); person(P,s*R.uniform(8.9,10.9),R.uniform(Y0,Y1),.05,R.uniform(1.45,1.8))
    P.steam((X-1.5,40,3.2),10,2.2,5,(-.3,.2,1.1),(.24,.26,.22),.3); P.carlight=(.10,.05,.035); P.finish(); return P

def place_e139():
    P=Place('place_e139',cell=2.3,thr=.25,seed=66,amb=.06); R=P.R; B=(.24,.095,.06); FH=2.75
    P.ground(-110,110,-95,85,0,SNOW,cell=2.5,prm=(.9,0,.22),bend=bumps(.12,.07)); P.ground(-110,110,52,63,.25,(.09,.09,.10),cell=1.6,prm=(.6,1.,.9))
    for a in((-3,3,14,52),(-60,60,34,37),(-42,-39,-60,36),(39,42,-60,36)): P.ground(*a,.2,(.26,.26,.27),cell=2.)
    def tower(x,y,fl,lit,hero=False,rot=0):
        P.at(x,y,0,rot); h=fl*FH+1
        for a,b,c,d in((-19,19,-6.5,6.5),(-6.5,6.5,6.5,19),(-6.5,6.5,-19,-6.5)): P.building(a,b,c,d,h,B,lit,cw=2.6,ch=FH,z0=.0,cell=2.4,par=1.1,sides='nesw')
        for z in(h+.8,): [P.box(*q,z,z+.35,CONC,SNOW,cell=4) for q in((-19.1,19.1,6.2,6.7),(-6.7,6.7,18.8,19.2))]
        P.box(-4,4,-5,3,h,h+5.5,[v*.8 for v in B],SNOW,cell=2.5); P.tube([(0,-1,h+5.5),(0,-1,h+12)],.06,STEEL); P.lamp((0,-1,h+12.1),RED,500,.16,3,.05,.9)
        for k in range(90 if hero else 20):
            c=R.randrange(5) if R.random()<.45 else -1; f=R.randrange(fl);
            if c>=0: X,Y=-6.5+2.6*(c+.5),19
            else: X,Y=R.choice((-1,1))*(6.5+2.5*(R.randrange(5)+.5)),6.5
            Z=f*h/round(h/FH)+.27*FH; P.box(X-.33,X+.33,Y,Y+.38,Z+.05,Z+.45,(.5,.5,.48),SNOW,cell=9)

        P.box(-2.2,2.2,19,21.2,3.,3.25,CONC,SNOW,cell=1.5); P.pane((1.2,19.06,.2),(-1.2,19.06,.2),(-1.2,19.06,2.5),(1.2,19.06,2.5),(.78,1,.80),70,kind=2,ton=.35); P.lamp((0,20,2.9),(.80,1,.84),320,.12,2,.35,.4); return h
    h=tower(0,-14,16,.014,True)

    n=round(h/FH); ch=h/n; f=9; X=-6.5+2.6*1.5; Z=(f+.54)*ch; w,b=.56,.27*ch+.03; Y=19.05; P.box(X-w-.08,X+w+.08,19,19.03,Z-b-.08,Z+b+.08,(.34,.32,.29),cell=9)
    vs=[];fs=[];cs=[];nx,nz=14,18
    for i in range(nx):
        for j in range(nz):
            u,v=(i+.5)/nx,(j+.5)/nz; q=1.15*math.exp(-((u-.42)/.34)**2-((v-.86)/.55)**2)+.34; c=V((1,.50,.17)).lerp(V((1,.66,.34)),max(0,min(1,v*1.2-.2)))
            if u<.16+.05*v or u>.86-.04*v: q*=.52+.12*math.sin(i*2.4); c=V((1,.40,.13))
            if .47<v<.51: q*=.12
            if v<.20 and .28<u<.42: q*=.15
            if (u-.62)**2/.010+(v-.33)**2/.012<1 or(v<.25 and .5<u<.75): q*=.13
            m=len(vs); vs+=[V((X-w+2*w*(i+a)/nx,Y,Z-b+2*b*(j+c_)/nz)) for a,c_ in((0,0),(0,1),(1,1),(1,0))]; fs.append((m,m+1,m+2,m+3)); cs+=[tuple(c*q)]*4
    P.shine(vs,fs,cs,560,kind=0,ton=.80); P.fill((X,Y+.9,Z),TUNG,60,.80); P.lamp((X,Y+.12,Z+.2),(1,.46,.13),330,.30,0,.80,.8,None,(0,1,0),bake=False)
    tower(-66,-46,14,.02); tower(64,-52,16,.02); P.at()
    for k in range(7): streetlamp(P,-93+k*31,50,0,9,SOD,1250,.02+.08*k,2.4,.8)
    for x,y in((-6,20),(6,34),(-28,39),(28,39),(-44,8),(44,8),(-44,-30),(44,-30),(-72,40),(74,40)): P.tube([(x,y,0),(x,y,4.4)],.06,STEEL); P.lamp((x,y,4.5),(1,.62,.30),420,.18,1,R.uniform(.2,.6),.6)
    for k in range(17): x,y=R.uniform(-100,100),R.uniform(16,48); tree(P,x,y,R.uniform(8,13),k,levels=4) if abs(x)>12 else None
    for x0,x1 in((-104,-4),(4,104)): [P.tube([(x0,49,z),(x1,49,z)],.03,STEEL,3) for z in(.3,.95)]; [P.tube([(x,49,0),(x,49,1.)],.03,STEEL,3) for x in np.arange(x0,x1,1.6)]
    for k in range(29): car(P,-97+k*6.8,54.,90,z=.27,snow=True,suv=R.random()<.4) if k not in(6,15,16) else None
    lane(P,(-108,59.5),-90,7,216,2,.27,pool=9)
    P.finish(); return P

def place_fishmarket():
    P=Place('place_fishmarket',cell=2.6,thr=.8,vox=0,seed=77,amb=.08); R=P.R; CW=(.60,.86,1.); W=(.30,.1,420.); WALL=(.62,.64,.66)
    P.ground(-240,240,-60,80,0,(.20,.205,.215),cell=3.,prm=(.75,1.3,.9)); P.quad((240,80,-2.4),(-240,80,-2.4),(-240,80,0),(240,80,0),CONC,cell=5); P.water.append([(-900,80,-2.),(900,80,-2.),(900,760,-2.),(-900,760,-2.)])
    P.box(-200,200,-34,26,5.4,11.5,WALL,SNOW,cell=3.); P.box(-200,200,-34,26,0,1.25,CONC,cell=3.); P.quad((200,-34,1.25),(200,26,1.25),(200,26,5.4),(200,-34,5.4),WALL); P.quad((-200,26,1.25),(-200,-34,1.25),(-200,-34,5.4),(-200,26,5.4),WALL); P.quad((-200,-34,1.25),(200,-34,1.25),(200,-34,5.4),(-200,-34,5.4),WALL)
    n=74; dw=400/n; tk=[]
    for k in range(n):
        x=-200+dw*(k+.5); t=.04+.55*k/n+R.uniform(0,.04); P.box(x+dw/2-.55,x+dw/2+.55,25.6,26.02,1.25,5.4,WALL,cell=2.2)
        op=R.random()
        if op<.84: shelf(P,(x+dw/2-.55,25.7,1.25),(-1,0,0),dw-1.1,4.1,CW,105,8,8,t,R.random(),spread=.42,floor=.40,tints=[(.5,.75,1),(1,.7,.4),(.9,.3,.1)]); P.fill((x,27.6,3.6),CW,700,t); P.lamp((x,26.6,3.4),CW,420,.1,2,t,0,W,bake=False)
        else: P.quad((x+dw/2-.55,25.8,1.25),(x-dw/2+.55,25.8,1.25),(x-dw/2+.55,25.8,5.4),(x+dw/2-.55,25.8,5.4),(.5,.52,.54))
        if op<.84 and R.random()<.5: person_dark(P,x+R.uniform(-1.4,1.4),26.05,1.25,1.75)
        if R.random()<.40: tk.append((x,t))
        if k%2==0: P.lamp((x+dw/2,29.6,6.35),(.70,.90,1),1500,.2,0,t+.05,.7,W)
        if k%6==3: P.lamp((x,26.4,10.6),(1,.72,.40),900,.2,1,t+.1,.5,W)
    P.box(-200,200,26,30,6.4,6.75,(.45,.47,.5),SNOW,cell=2.6)
    P.pane((199,26.08,8.4),(-199,26.08,8.4),(-199,26.08,9.5),(199,26.08,9.5),CW,26,kind=2,ton=.3)
    P.text('FISH MARKET',(-60,26.3,13.6),(-1,0,0),(0,0,1),4.6,(.10,.55,1),620,kind=2,ton=.66); [P.tube([(-80+k*5,26.,11.5),(-80+k*5,26.,15.6)],.07,STEEL,3) for k in range(9)]; P.fill((-60,29,13.5),(.1,.55,1),900,.66)
    for x,t in tk:
        L=R.choice((12.2,14.6,7.)); c=R.choice(((.62,.63,.64),(.62,.63,.64),(.5,.5,.52),(.1,.2,.4),(.12,.3,.16))); y0=26.5; P.box(x-1.27,x+1.27,y0,y0+L,1.15,4.05,c,SNOW,cell=2.4); P.box(x-1.1,x+1.1,y0+1,y0+L-1,.5,1.1,(.02,.02,.02),cell=9)
        if L>8: P.box(x-1.2,x+1.2,y0+L+.7,y0+L+3.2,.6,3.7,R.choice(CARC),SNOW,cell=2.4); P.box(x-1.1,x+1.1,y0+L+3.2,y0+L+5.,.6,1.9,R.choice(CARC),SNOW,cell=2.4); P.box(x-1.,x+1.,y0+L,y0+L+.6,2.2,3.9,(.6,.6,.6),cell=9)
        for s in(-1,0,1): P.lamp((x+s*1.1,y0+L+(3.25 if L>8 else .05),3.8),(1,.30,.02),7,.05,0,t+.2,0,(1.,-1.9,200.))
        if R.random()<.35:
            for s in(-1,1): P.lamp((x+s*.85,y0+L+5.1,1.05),(1,.9,.74),1500,.1,0,t+.25,.9,(1.,-1.9,300.),(0,1,0),pool=9)
        if R.random()<.3: P.steam((x,y0+L+(2 if L>8 else 0),4),6,2.,5,(.8,.3,.9),(.22,.27,.30),.2)
    for k in range(13): streetlamp(P,-192+k*32,76,180,13,SOD if k%4 else LED,3600,.05+.05*k,2.6,1.1,(.55,-1.9,420.))
    for k in range(12): P.steam((-185+k*33+R.uniform(-8,8),R.uniform(-25,15),12),7,4.2,8,(1.1,.4,1.3),(.10,.125,.14),.5); P.box(-187+k*33,-183+k*33,-6,-2,11.5,13.6,(.4,.4,.42),SNOW,cell=2)
    for k in range(34): person(P,R.uniform(-190,190),R.uniform(31,60),0)
    lane(P,(235,64),90,5,470,6,.03,head=1400,pool=10,refl=0); lane(P,(-235,69),-90,6,470,5,.03,head=1400,pool=10)
    for k in range(120): x=-238+k*4; P.box(x-.15,x+.15,79.4,79.8,0,1.,CONC,SNOW,cell=9)
    for x,L in((-120,22),(35,18),(150,26)):
        P.quad((x+L/2,86.5,-1.9),(x-L/2,86.5,-1.9),(x-L/2-1,87,.2),(x+L/2+1.5,87,.6),(.05,.10,.20),cell=4); P.quad((x-L/2-1,81,.2),(x+L/2+1.5,81,.6),(x+L/2+1.5,87,.6),(x-L/2-1,87,.2),(.3,.3,.3),cell=4); P.box(x-L*.3,x-L*.05,82,86,.3,3.4,(.6,.6,.6),SNOW,cell=3); P.tube([(x+1,84,.3),(x+1,84,9)],.09,STEEL); P.lamp((x+1,84,8.6),LED,700,.14,0,.5,.8,(1.,-1.9,300.)); P.pane((x-L*.07,86.05,1.9),(x-L*.28,86.05,1.9),(x-L*.28,86.05,2.8),(x-L*.07,86.05,2.8),WARM,90,ton=.55)
    P.finish(); return P

def place_church():
    P=Place('place_church',cell=1.1,thr=.35,vox=0,seed=88,amb=.09); R=P.R; ST=STONE; TR=(.52,.49,.43)
    P.ground(-55,55,-65,45,0,SNOW,cell=1.7,prm=(.9,0,.2),bend=bumps(.10,.10)); P.ground(-55,55,22,31,.22,(.10,.10,.11),cell=1.4,prm=(.6,1.,.8)); P.ground(-4,4,6,22,.2,(.28,.28,.29),cell=1.4)
    for k in range(6): P.box(-6+k*.35,6-k*.35,0,5.2-k*.8,.17*k,.17*(k+1),CONC,SNOW if k in(0,5) else (.45,.46,.48),cell=1.5)

    P.quad((9,-44,0),(9,-.5,0),(9,-.5,13),(9,-44,13),ST); P.quad((-9,-.5,0),(-9,-44,0),(-9,-44,13),(-9,-.5,13),ST); P.quad((-9,-44,0),(9,-44,0),(9,-44,13),(-9,-44,13),ST)
    P.quad((9.7,-44.5,12.6),(9.7,-.6,12.6),(0,-.6,23.2),(0,-44.5,23.2),SNOW); P.quad((-9.7,-.6,12.6),(-9.7,-44.5,12.6),(0,-44.5,23.2),(0,-.6,23.2),SNOW)
    nx,nz=26,34
    for i in range(nx):
        for j in range(nz):
            x0,x1=-10+20*i/nx,-10+20*(i+1)/nx; z0,z1=24.6*j/nz,24.6*(j+1)/nz; top=lambda x:24.8-abs(x)*1.12
            if z0>=min(top(x0),top(x1)): continue
            xm,zm=(x0+x1)/2,(z0+z1)/2
            if math.hypot(xm,zm-14.4)<3.0: continue
            P.quad((x1,0,z0),(x0,0,z0),(x0,0,min(z1,top(x0))),(x1,0,min(z1,top(x1))),ST,cell=2)
    for s in(-1,1): P.tube([(s*10.3,.1,13.2),(0,.1,25)],.28,TR,4,True); P.box(s*9.9-.6,s*9.9+.6,-.6,1.,0,14.5,TR,SNOW,cell=1.2)
    P.tube([(0,0,25),(0,0,27.4)],.09,TR); P.tube([(-.6,0,26.6),(.6,0,26.6)],.09,TR)

    c0=V((0,-.12,14.4)); P.quad((3.3,-.35,11.1),(-3.3,-.35,11.1),(-3.3,-.35,17.7),(3.3,-.35,17.7),(.02,.02,.02),cell=9)
    GL=[(.95,.05,.03),(.06,.16,1.),(1,.45,.05),(.55,.05,.75),(.05,.55,.35),(1,.70,.25),(.04,.30,1.)]
    def seg(r0,r1,a0,a1,col,cd,g=.055):
        n=4; vs=[];fs=[]
        for k in range(n+1): a=a0+(a1-a0)*k/n; vs+=[c0+V((r*math.cos(a),0,r*math.sin(a))) for r in(r0+g,r1-g)]
        for k in range(n): fs.append((2*k,2*k+1,2*k+3,2*k+2))
        cs=[tuple(V(col)*R.uniform(.7,1.25)) for _ in vs]; P.shine(vs,fs,cs,cd,ton=.55+.05*r0/3)
    seg(0,.62,0,6.283,(1,.72,.30),340,.0)
    for ring,(r0,r1,n,cols) in enumerate(((.62,1.15,12,(2,0)),(1.15,2.2,12,(1,3,6)),(2.2,2.62,24,(0,5,4)),(2.62,3.02,24,(6,1,2)))):
        for k in range(n): a=2*math.pi*k/n+.13*(ring%2); d=2*math.pi/n; e=.05/((r0+r1)/2); seg(r0,r1,a+e,a+d-e,GL[cols[k%len(cols)]],(260,240,300,240)[ring])
    for r,t in((3.15,.16),(.62,.05),(1.15,.04),(2.2,.05),(2.62,.04)): P.tube([c0+V((r*math.cos(2*math.pi*k/40),.14,r*math.sin(2*math.pi*k/40))) for k in range(41)],t,TR,4)
    P.fill((0,1.6,14.4),(.75,.35,.55),260,.55)

    for x,w,h in((0,1.5,4.6),(-5.4,.95,3.4),(5.4,.95,3.4)):
        P.pane((x+w,.1,1.02),(x-w,.1,1.02),(x-w,.1,h),(x+w,.1,h),(1,.50,.18),70 if x else 150,ton=.35); P.quad((x+w,.1,h),(x-w,.1,h),(x,.1,h+w*1.5),(x,.1,h+w*1.5),(.05,.03,.02)); [P.quad((x+a+.07,.16,1.),(x+a-.07,.16,1.),(x+a-.07,.16,h),(x+a+.07,.16,h),(.05,.03,.02),cell=9) for a in((-w*.5,0,w*.5) if not x else (0,))]
        P.tube([(x-w-.2,.15,1.),(x-w-.2,.15,h),(x,.15,h+w*1.7),(x+w+.2,.15,h),(x+w+.2,.15,1.)],.2,TR,4,True)
    P.fill((0,2.2,3),(1,.5,.18),260,.35)
    for s in(-1,1): P.lamp((s*2.6,.8,4.4),WARM,260,.14,0,.3,.6); [P.box(min(s*9,s*10.4),max(s*9,s*10.4),y-.5,y+.5,0,9.5,TR,SNOW,cell=1.6) for y in range(-42,-3,6)]
    for s in(-1,1):
        for k in range(6):
            y=-39+k*6; x=s*9.06;
            for j in range(9): z=3.2+j*.8; P.pane(*[(x,y+a*s*.62,z+b) for a,b in((-1,0),(1,0),(1,.72),(-1,.72))],V(R.choice(GL)).lerp(V((1,.6,.25)),.45),52,ton=.5+.03*k)
            P.fill((s*10.2,y,6),(1,.5,.3),40,.5)

    X0,X1,Y0,Y1=10.6,18.4,-9.,-1.2; xm,ym=(X0+X1)/2,(Y0+Y1)/2; P.box(X0,X1,Y0,Y1,0,27,ST,cell=1.1)
    for a in(X0,X1):
        for b in(Y0,Y1): P.box(a-.55,a+.55,b-.55,b+.55,0,38,TR,SNOW,cell=1.2)
    for z in(11,19,27,36.4): P.box(X0-.45,X1+.45,Y0-.45,Y1+.45,z-.25,z+.25,TR,SNOW,cell=1.2)
    P.box(X0+1.2,X1-1.2,Y0+1.2,Y1-1.2,27,36.4,(.30,.26,.2),cell=1.)
    for k in range(4):
        P.at(xm,ym,0,90*k); h=3.9
        for x in(-2.45,0,2.45): P.box(x-.55,x+.55,h-.7,h,27,36.4,ST,cell=1.)
        P.box(-3.9,3.9,h-.7,h,34.6,36.4,ST,cell=1.); P.fill((0,h-1.1,28.),(1,.55,.20),420,.62); P.lamp((1.2,h-1.3,28.2),(1,.60,.26),420,.2,0,.62,.6); P.lamp((-1.2,h-1.3,28.2),(1,.60,.26),420,.2,0,.64,.6)
        P.pane((.75,h+.02,21.),(-.75,h+.02,21.),(-.75,h+.02,24.6),(.75,h+.02,24.6),(1,.45,.14),14,ton=.5); [P.tube([(x,h,36.5),(x,h,39.2)],[.32,.03],TR,4) for x in(-3.9,3.9)]
    P.at(); n=8; rr=3.75
    for k in range(n):
        a0,a1=math.pi/8+k*math.pi/4,math.pi/8+(k+1)*math.pi/4; lv=[0,.18,.36,.54,.72,.88,1]
        for t0,t1 in zip(lv,lv[1:]): p=lambda a,t:(xm+rr*1.05*(1-t)*math.cos(a),ym+rr*1.05*(1-t)*math.sin(a),36.6+25.4*t); P.quad(p(a0,t0),p(a1,t0),p(a1,t1),p(a0,t1),(.40,.42,.42),cell=1.3)
        P.tube([(xm+rr*1.07*math.cos(a0),ym+rr*1.07*math.sin(a0),36.6),(xm,ym,62)],[.12,.04],TR,3)
    P.tube([(xm,ym,62),(xm,ym,65.4)],.08,(.6,.45,.12)); P.tube([(xm-.75,ym,64.3),(xm+.75,ym,64.3)],.08,(.6,.45,.12))
    for x,y,I,t in((xm-5.5,ym+10.5,6500,.62),(xm+5.5,ym+7,2600,.65),(xm+8,ym-5,2600,.68)): P.lamp((x,y,.5),(1,.60,.26),I,.12,1,t,0,None,(0,-.7,.7)); P.box(x-.25,x+.25,y+.1,y+.5,0,.8,(.03,.03,.03),cell=9)
    for k in range(4): a=k*math.pi/2+math.pi/4; P.fill((xm+6.2*math.cos(a),ym+6.2*math.sin(a),36.8),(1,.62,.28),1100,.7)
    for k in range(4): streetlamp(P,-48+k*32,20.5,0,9,SOD,1250,.03+.07*k,2.4,.8)
    for k in range(9): car(P,-50+k*6.2+(24 if k>4 else 0),23.6,90,z=.24,snow=k%3>0,suv=k%2>0)
    for x,y,h in((-18,4,11),(-27,-6,13),(27,6,12),(35,-8,10),(-22,-28,14),(28,-30,13)): tree(P,x,y,h,int(x)+99,levels=4)
    for x0,x1 in((-52,-7),(7,52)): [P.tube([(x0,18,z),(x1,18,z)],.03,STEEL,3) for z in(.3,1.2)]; [P.tube([(x,18,0),(x,18,1.35)],.018,STEEL,3) for x in np.arange(x0,x1,.5)]
    for s,x in((-1,-40),(1,38)): P.building(x-8,x+8,-20,-6,9,R.choice(BRICK),.25,cell=2.,cw=2.6,ch=3)
    P.finish(); return P

def place_cemetery():
    P=Place('place_cemetery',cell=1.25,thr=.05,vox=0,seed=99,amb=.035); P.sky=(1.7,1.75,2.3); R=P.R
    hz=lambda x,y:4.6*math.exp(-((x-55)/70)**2-((y+75)/50)**2)+2.6*math.exp(-((x+80)/50)**2-((y+35)/45)**2)+.8*noise.noise(V((x*.02,y*.02,3)))
    def hill(p):
        for i in range(len(p)): p[i,2]+=hz(p[i,0],p[i,1])+.07*noise.noise(V((p[i,0]*.5,p[i,1]*.5,1)))
        return p
    P.ground(-150,150,-130,70,0,(.76,.79,.84),cell=1.3,prm=(.95,0,.14),bend=hill)
    LX,LY=14.,2.; G_=[(.30,.30,.31),(.42,.41,.40),(.18,.17,.18),(.24,.17,.15),(.50,.49,.47)]
    for row in range(21):
        y=44-row*8.2
        for k in range(48):
            x=-141+k*6.+R.gauss(0,1.1)+1.6*math.sin(row*1.7)
            if abs(x-LX)<2.6 or abs(y-LY)<2. and abs(x-LX)<4 or R.random()<.16 or abs(x+34)<2.6: continue
            z=hz(x,y)-.05; c=R.choice(G_); q=R.random(); P.at(x,y+R.gauss(0,.9),z,R.gauss(0,7)); w=R.uniform(.38,.62); h=R.uniform(.75,1.35)
            if q<.70: P.box(-w-.15,w+.15,-.28,.28,0,.24,c,SNOW,cell=9); P.box(-w,w,-.13,.13,.2,h,c,SNOW,cell=9); P.box(-w,w,-.15,.15,h,h+.09,SNOW,cell=9)
            elif q<.82: P.box(-.45,.45,-.3,.3,0,.5,c,SNOW,cell=9); P.box(-.12,.12,-.1,.1,.5,2.1,c,SNOW,cell=9); P.box(-.5,.5,-.1,.1,1.45,1.68,c,SNOW,cell=9)
            elif q<.92: P.box(-.6,.6,-.6,.6,0,.8,c,SNOW,cell=9); hh=R.uniform(2.6,5.2); p=[(a*.36,b*.36,.8) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]+[(a*.2,b*.2,hh) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]; [P.quad(*[p[i] for i in f],c,cell=9) for f in((0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7))]
            else: P.box(-1.1,1.1,-.18,.18,0,1.0,c,SNOW,cell=9)
    for x,y in((-34,-26),(62,-58),(96,-20)):
        z=hz(x,y)-.2; P.at(x,y,z); c=(.45,.44,.41); P.box(-2,2,-2.6,2.2,0,3.4,c,cell=1.5); P.quad((2.3,2.4,3.3),(-2.3,2.4,3.3),(0,2.4,4.7),(0,2.4,4.7),c); P.quad((2.3,-2.8,3.3),(2.3,2.5,3.3),(0,2.5,4.8),(0,-2.8,4.8),SNOW); P.quad((-2.3,2.5,3.3),(-2.3,-2.8,3.3),(0,-2.8,4.8),(0,2.5,4.8),SNOW); P.quad((.6,2.24,.2),(-.6,2.24,.2),(-.6,2.24,2.4),(.6,2.24,2.4),(.03,.05,.04),cell=9); [P.tube([(s*1.4,2.5,0),(s*1.4,2.5,3.3)],.17,c,6,True) for s in(-1,1)]
    P.at(); z=hz(LX,LY); P.tube([(LX,LY,z),(LX,LY,z+4.3)],.05,STEEL,5); P.box(LX-.2,LX+.2,LY-.2,LY+.2,z+4.82,z+4.92,STEEL,SNOW,cell=9,shadow=False)
    for a,b in((-1,-1),(1,-1),(1,1),(-1,1)): P.tube([(LX+a*.17,LY+b*.17,z+4.3),(LX+a*.17,LY+b*.17,z+4.82)],.018,STEEL,3)
    P.lamp((LX,LY,z+4.56),(1,.45,.12),5200,.14,0,.35,1.1)

    P.at(LX+2.2,LY+5.,hz(LX+2,LY+5)); P.box(-.6,.6,-1.2,1.2,0,.14,(.10,.07,.05),cell=.8); P.at()
    for k in range(70): t=k/70; x=LX-1.4+2.*math.sin(t*5)+(-1)**k*.14; y=LY+4+t*58; z=hz(x,y); P.quad((x-.09,y-.17,z+.09),(x+.09,y-.17,z+.09),(x+.09,y+.17,z+.09),(x-.09,y+.17,z+.09),(.32,.34,.38),cell=9,shadow=False)
    for k,(x,y,h) in enumerate(((22,-9,15),(-3,-16,17),(38,7,13),(-28,12,16),(70,-30,18),(-62,-20,17),(-95,20,14),(108,10,16),(48,-80,17),(-20,-70,16),(90,-85,15),(-110,-70,18),(-70,40,13),(120,45,14))): P.at(x,y,hz(x,y)-.1); tree(P,0,0,h,400+k,levels=5 if k<6 else 4,spread=1.15); P.at()
    for x0,x1 in((-149,-6),(6,149)):
        for zz in(.35,1.9): P.tube([(x,60,hz(x,60)+zz) for x in np.linspace(x0,x1,18)],.03,STEEL,3)
        for x in np.arange(x0,x1,.42): P.tube([(x,60,hz(x,60)),(x,60,hz(x,60)+2.15)],.016,STEEL,3)
    for s in(-1,1): P.box(s*5.2-.55,s*5.2+.55,59.4,60.6,-.5,3.4,(.40,.37,.33),SNOW,cell=1.)
    P.finish(); return P

def place_salon():
    P=Place('place_salon',cell=.7,thr=.6,vox=0,seed=110,amb=.09,px=.6); R=P.R
    def street(p):
        for i in range(len(p)):
            x,y=p[i,0],p[i,1]; r=sum(math.exp(-((y-c)/.42)**2) for c in(5.9,7.6,11.2,12.9)); p[i,2]+=.07*(1-r)*max(0,noise.noise(V((x*.8,y*1.6,0)))+.45)+.015*noise.noise(V((x*3,y*3,2)))
        return p
    P.ground(-62,62,3.6,16.4,.0,(.085,.088,.095),cell=.6,prm=(.7,1.5,1.0),bend=street)
    for c in(5.9,7.6,11.2,12.9): P.ground(-62,62,c-.2,c+.2,.045,(.045,.045,.05),cell=.8,prm=(.4,1.8,.6))
    def bank(z,a,seed):
        def f(p):
            for i in range(len(p)): p[i,2]+=a*max(0,.6+1.1*noise.noise(V((p[i,0]*.55,p[i,1]*.9,seed)))+.4*noise.noise(V((p[i,0]*2.1,p[i,1]*2.1,seed))))
            return p
        return f
    P.ground(-62,62,.0,3.6,.14,(.34,.35,.37),cell=.55,prm=(.7,1.4,.9)); P.ground(-62,62,16.4,20,.14,(.5,.52,.55),cell=.8,prm=(.8,.6,.7)); P.ground(-62,62,20,46,.1,SNOW,cell=1.5,bend=bank(0,.25,4.))
    for y0,y1,sd in((2.75,4.6,1.),(15.4,17.6,2.)):
        def f(p,sd=sd,y0=y0,y1=y1):
            for i in range(len(p)): x,y=p[i,0],p[i,1]; u=(y-y0)/(y1-y0); p[i,2]+=.62*max(0,math.sin(math.pi*u))*max(0,.55+1.1*noise.noise(V((x*.45,y*.8,sd)))+.45*noise.noise(V((x*2.3,y*2.3,sd))))-.03
            return p
        P.ground(-62,62,y0,y1,.12,(.52,.54,.58),cell=.35,prm=(.8,.4,1.0),bend=f)

    ROW=[(-61,-47,3,2,'shut','','',''),(-47,-33,4,1,'food','PIZZA',(.8,.05,.02),(1,.85,.6)),(-33,-20.5,3,3,'shut','','',''),(-20.5,-13.2,3,0,'food','LAUNDROMAT',(.03,.16,.5),(.8,.95,1)),(-13.2,-8.05,3,4,'shut','BARBER',(.5,.5,.5),(.5,.02,.02)),(-8.05,-2.65,3,1,'shoe','SNEAKERS',(.85,.87,.9),(.02,.02,.03)),(-2.65,2.65,3,0,'nails','','',''),(2.65,8.85,3,2,'bodega','DELI GROCERY',(.95,.55,.03),(.5,.01,.01)),(8.85,14.6,3,3,'shut','','',''),(14.6,27,4,0,'food','CHICKEN & RICE',(.6,.02,.01),(1,.8,.4)),(27,40,3,5,'shut','','',''),(40,61,4,1,'food','PHARMACY',(.02,.35,.12),(.9,1,.9))]
    CNR={}
    for x0,x1,fl,b,kind,nm,bg,fg in ROW:
        w=x1-x0; h=3.95+fl*3.1+.35; b=BRICK[b]; det=abs((x0+x1)/2)<24; P.at(x0,0); P.building(0,w,-16,0,h,b,.24 if det else .18,shop=3.95,cw=1.99 if det else 2.4,ch=3.1,cell=.9 if det else 2.,par=.9)
        P.box(-.02,w+.02,0,.55,h+.35,h+.85,[v*.9 for v in b],SNOW,cell=2)
        if det: [P.box(.2+j*.55,.38+j*.55,0,.42,h+.05,h+.35,b,cell=9,shadow=False) for j in range(int(w/.55))]
        if kind=='shut':
            P.quad((w-.3,.03,.15),(.3,.03,.15),(.3,.03,2.8),(w-.3,.03,2.8),(.20,.20,.21)); [P.box(.3,w-.3,.03,.07,.3+j*.2,.36+j*.2,(.13,.13,.14),cell=9,shadow=False) for j in range(12)] if det else None
        elif kind=='shoe': shelf(P,(w-.5,.02,.55),(-1,0,0),w-1.6,2.15,(.9,.95,1),34,22,9,.45,5,spread=.5,tints=[(1,.2,.1),(.2,.4,1),(1,1,1),(.1,.1,.1)]); P.fill((w/2,1.,1.6),(.9,.95,1),90,.45)
        elif kind=='bodega':
            shelf(P,(w-.4,.02,.5),(-1,0,0),w-1.9,2.1,(1,.80,.46),85,26,10,.30,6,spread=.55,tints=[(1,.2,.05),(.2,.8,.3),(1,.7,.1),(.2,.4,1)]); shelf(P,(1.3,.02,.18),(-1,0,0),.95,2.3,(1,.80,.46),80,3,6,.30,7); P.fill((w/2,1.,1.7),(1,.84,.5),330,.30)
            P.quad((w-.1,1.5,2.75),(.1,1.5,2.75),(.1,.05,3.35),(w-.1,.05,3.35),(.62,.40,.03),cell=.7); P.quad((w-.1,1.5,2.5),(.1,1.5,2.5),(.1,1.5,2.75),(w-.1,1.5,2.75),(.5,.05,.02),cell=.7)
            for j,c in enumerate((RED,GRN,(.1,.4,1))): P.text(('OPEN','ATM','24 HRS')[j],(w-1.2-j*1.35,.06,2.25),(-1,0,0),(0,0,1),.34,c,420,tube=.012,kind=2,ton=.33+.04*j)
        elif kind=='food': shelf(P,(w-.6,.02,.6),(-1,0,0),w-2.2,2.1,(1,.80,.50) if nm!='LAUNDROMAT' else (.8,.97,1),55,int(w/.3),8,.2+R.uniform(0,.4),R.random(),tints=[RED,GOLD]); P.fill((w/2,1.1,1.6),(1,.8,.5) if nm!='LAUNDROMAT' else (.8,.97,1),260,.35)
        if nm: t=.2+R.uniform(0,.35); P.box(.05,w-.05,0,.42,2.98,3.85,(.05,.05,.05),SNOW,cell=9); cb=9 if kind!='shut' else 1.2; P.pane((w-.1,.44,3.03),(.1,.44,3.03),(.1,.44,3.8),(w-.1,.44,3.8),bg,cb,kind=2,ton=t); P.text(nm,(w/2,.46,3.42),(-1,0,0),(0,0,1),.62,fg,cb*2.4,width=w*.8,kind=2,ton=t); P.fill((w/2,1.3,3.4),bg,cb*w*.5,t)
        if det and x0 in(-20.5,2.65,14.6): fire_escape(P,w*.22,3.4,4.35,fl)
        if det:
            for j in range(R.randint(1,3)): c=R.randrange(max(1,int(w/1.99))); z=3.95+3.1*R.randrange(fl)+.85; cx=w/round(w/1.99)*(c+.5); P.box(cx-.3,cx+.3,0,.40,z,z+.38,(.5,.5,.48),SNOW,cell=9)
        P.at()

    t=.72; Wx0,Wx1,Wz0,Wz1=-1.25,2.45,.55,2.72; D0,D1=-2.35,-1.42; P.box(-2.65,2.65,0,.10,0,.5,(.25,.06,.10),cell=.8); PK=(1,.60,.55)
    vs=[];fs=[];cs=[];nx,nz=74,44; RR=random.Random(3); bott=[[RR.choice((RED,PINK,(1,.35,.3),(.2,.5,1),(.7,.1,.6),(1,.8,.6),(.1,.7,.6),(1,.5,.1))) for _ in range(nx)] for _ in range(6)]
    for i in range(nx):
        for j in range(nz):
            u,v=(i+.5)/nx,(j+.5)/nz; c=V((1,.60,.40)); q=.62+.35*math.exp(-((v-.9)/.3)**2)
            c=c.lerp(V((1,.36,.42)),.55*math.exp(-((u-.75)/.25)**2))
            if .93<v: q=2.6 if int(u*9)%3!=2 else .9; c=V((1,.86,.70))
            if .52<u<.93 and .42<v<.86:
                k=int((v-.42)/.0735); s=((v-.42)/.0735)%1
                if s<.16: q=.25
                elif s<.62 and i%2: c=V(bott[k%6][i]); q=.95
                else: q*=.85
            if .06<u<.36 and .46<v<.80: c=V((.75,.85,1)); q=1.05 if (abs(u-.21)<.13 and abs(v-.63)<.14) else .35
            for hx,hy,sz in((.27,.30,1.),(.45,.33,1.),(.70,.27,.95),(.86,.31,.95)):
                if ((u-hx)/.028)**2+((v-hy-.13)/.055)**2<1 or(abs(u-hx)<.052*sz and v<hy+.05): q*=.10; c=V((.8,.25,.25))
            if v<.17 and (.2<u<.52 or .64<u<.92): q=.75; c=V((1,.75,.66))
            for lx in(.36,.79):
                if ((u-lx)/.022)**2+((v-.25)/.025)**2<1: q=4.; c=V((1,.92,.82))
            x0,x1=Wx1-(Wx1-Wx0)*i/nx,Wx1-(Wx1-Wx0)*(i+1)/nx; z0,z1=Wz0+(Wz1-Wz0)*j/nz,Wz0+(Wz1-Wz0)*(j+1)/nz; m=len(vs); vs+=[V((x0,.02,z0)),V((x1,.02,z0)),V((x1,.02,z1)),V((x0,.02,z1))]; fs.append((m,m+1,m+2,m+3)); cs+=[tuple(c*q)]*4
    P.shine(vs,fs,cs,150,kind=0,ton=t+.12); shelf(P,(D1,.02,.25),(-1,0,0),D1-D0,2.4,(1,.62,.42),130,7,14,t+.12,9,kind=0,spread=.15)
    for a,b,c,d in((Wx0-.08,Wx0,.5,2.8),(Wx1,Wx1+.08,.5,2.8),(Wx0,Wx1,2.72,2.8),(Wx0,Wx1,.5,.57),(.95,1.0,.55,2.72),(D0-.07,D0,0,2.8),(D1,D1+.07,0,2.8),(D0,D1,2.65,2.75),(D0,D1,.1,.32),(D0,D1,1.02,1.08)): P.box(a,b,.02,.09,c,d,(.30,.30,.31),cell=1.,shadow=False)
    for j in range(5): x=2.25-j*.30; P.pane((x,.06,1.75),(x-.24,.06,1.75),(x-.24,.06,2.12),(x,.06,2.12),(1,.18,.36),75,ton=t+.12)
    P.box(-2.62,2.62,0,.42,2.95,3.88,(.10,.02,.05),SNOW,cell=9); P.pane((2.57,.44,3.0),(-2.57,.44,3.0),(-2.57,.44,3.83),(2.57,.44,3.83),(1,.07,.22),95,kind=2,ton=t,seed=.77); P.text('NAILS',(0,.50,3.42),(-1,0,0),(0,0,1),.80,(1,.62,.72),1500,tube=.026,kind=2,ton=t+.03,seed=.77); P.text('NAILS',(0,.46,3.42),(-1,0,0),(0,0,1),.80,(1,.20,.38),260,kind=2,ton=t+.03,seed=.77)
    P.pane((2.6,.47,2.95),(-2.6,.47,2.95),(-2.6,.47,2.99),(2.6,.47,2.99),(1,.10,.32),1400,kind=2,ton=t+.02,seed=.77); P.pane((2.6,.47,3.84),(-2.6,.47,3.84),(-2.6,.47,3.88),(2.6,.47,3.88),(1,.10,.32),1400,kind=2,ton=t+.02,seed=.77)
    for x in(-1.7,0,1.7): P.fill((x,1.1,3.35),(1,.09,.28),210,t+.02)
    for x in(-1.9,-.4,1.1,2.1): P.fill((x,.7,1.55),(1,.58,.36),75,t+.12)
    P.lamp((0,.8,3.4),(1,.12,.32),260,.05,2,t+.02,0,None,bake=False,seed=.77); P.tube([(-2.6,.47,2.97),(2.6,.47,2.97)],.01,(.1,.1,.1),3)
    for j in range(46):
        T_=j/45*9.6; q=(Wx1+.02,.12,.6+T_) if T_<2.15 else (Wx1-(T_-2.15),.12,2.78) if T_<6.95 else (D0,.12,2.78-(T_-6.95)); P.lamp(q,(RED,GRN,GOLD,BLU,PINK)[j%5],1.6,.018,4,t+.16+.08*j/45,0,sp=.08)

    for x,t_ in((-36,.05),(-12,.12),(13.5,.2),(38,.26)): streetlamp(P,x,3.1,0,9.2,SOD,1150,t_,2.6,1.1)
    for k,x in enumerate((-56,-49,-42,-29.5,-23.5,-17.4,-11.2,5.6,17.8,24.1,30.4,44,50.5)): car(P,x,4.1+R.uniform(-.1,.1),90,z=.06,snow=k%4!=1,suv=k%3==0)
    for k,x in enumerate((-52,-40,-33,20,26.4,41,52)): car(P,x,15.6,-90,z=.06,snow=True,suv=k%2==0)

    P.at(9.6,2.2,.15); P.box(-.9,.9,-.45,.45,.45,1.15,(.45,.46,.48),cell=.6); P.quad((1.1,.8,2.15),(-1.1,.8,2.15),(-1.1,-.6,2.35),(1.1,-.6,2.35),(.5,.05,.03),cell=.6); [P.tube([(a,b,.4),(a,b,2.2)],.02,STEEL,3) for a in(-.85,.85) for b in(-.42,.42)]; P.lamp((0,.1,1.95),(1,.72,.38),95,.05,0,.4,.6); P.steam((.3,0,1.2),10,.9,3.2,(.25,.12,.7),(.20,.10,.05),.15); person(P,-.4,-.85,0); P.at()
    P.steam((-4.5,8.8,.05),9,1.8,5,(.35,.1,.7),(.10,.045,.035),.25)
    person(P,3.3,2.1,.15,1.78,(.02,.02,.025)); person(P,-8.7,1.8,.15,1.7); person(P,-9.4,2.1,.15,1.62,(.10,.03,.03)); person(P,22,1.7,.15)
    P.tube([(4.3,3.0,.1),(4.3,3.0,.85)],.13,(.35,.05,.02),7); P.box(-3.9,-3.5,2.8,3.1,.14,1.2,(.05,.08,.15),SNOW,cell=9)
    for x in(-22,29): P.tube([(x,3.,0),(x,3.,10.5)],.13,(.08,.06,.045),5)
    for dz in(9.3,9.9,10.3): P.tube([(-62,3,dz)]+[(x,3,dz-.35*math.sin(math.pi*((x+22)/51%1))) for x in np.linspace(-61,61,50)],.018,(.015,.015,.015),3)
    for x in np.arange(-60,61,3.): P.tube([(x,20,0),(x,20,2.1)],.03,STEEL,3)
    for z in(.15,1.1,2.1): P.tube([(-60,20,z),(60,20,z)],.02,STEEL,3)
    for x,y in((-30,27),(34,29)): tree(P,x,y,9,int(x)+70,levels=4)
    for x in(-61.6,61.6):
        for s in(-1,1): P.lamp((x,3.2 if s<0 else 16.6,5.6),(GRN,RED)[x>0],110,.1,0,.1,.6,None,(0,1,0))
    lane(P,(60,6.8),90,6.,120,1,.05,head=900,pool=8,halo=.8); P.steam((-15,-6,13.8),8,1.6,5,(.6,.1,1.),(.05,.028,.018),.2); P.steam((24,-5,17),8,1.6,5,(.6,.1,1.),(.05,.028,.018),.2)
    P.finish(); return P

def hearse_light():
    P=Place('hearse_light',cell=1.,seed=5,px=.95); P.ctrl.empty_display_size=4; c=P.ctrl; L=6.6; w=.98; BLK=(.012,.012,.014); k=dict(cell=9,prm=(.18,0,0))
    car(P,0,.0,0,BLK,.0,L=L,W=2.*w,suv=False); P.quad((-.9,-3.2,.9),(.9,-3.2,.9),(.74,-2.9,1.72),(-.74,-2.9,1.72),BLK,**k); P.quad((-.74,-2.9,1.72),(.74,-2.9,1.72),(.72,.4,1.68),(-.72,.4,1.68),BLK,**k); P.quad((.9,-3.2,.9),(.92,.9,.88),(.72,.4,1.68),(.74,-2.9,1.72),BLK,**k); P.quad((-.92,.9,.88),(-.9,-3.2,.9),(-.74,-2.9,1.72),(-.72,.4,1.68),BLK,**k); P.quad((.92,.9,.88),(-.92,.9,.88),(-.72,.4,1.68),(.72,.4,1.68),BLK,**k)
    for s in(-1,1):
        P.lamp((s*.74,3.36,.72),(1,.66,.34),2600,.09,0,0.,1.6,(0,.05,1),(0,1,0),pool=13 if s<0 else 0,bake=False); P.lamp((s*.74,3.34,.70),(1,.62,.28),420,.08,0,0.,0,None,None,bake=False)
        P.lamp((s*.78,-3.36,.86),(1,.03,.012),160,.10,0,.05,1.2,None,(0,-1,0),bake=False); P.lamp((s*.78,-3.30,.86),(1,.03,.012),40,.08,0,.05,0,None,None,bake=False)
    P.finish(); c['along']=0.; c.id_properties_ui('along').update(min=0.,max=1.,description='0..1 place on the curve hearse_path')
    cu=D.curves.new('hearse_path','CURVE'); cu.dimensions='3D'; sp=cu.splines.new('BEZIER'); pts=[(0,0,0),(60,90,0),(30,220,0),(-60,330,0)]; sp.bezier_points.add(3)
    for b,p in zip(sp.bezier_points,pts): b.co=p; b.handle_left_type=b.handle_right_type='AUTO'
    cu.use_path=True; cu.path_duration=100; o=D.objects.new('hearse_path',cu); P.col.objects.link(o); q=c.constraints.new('FOLLOW_PATH'); q.name='follow'; q.target=o; q.use_curve_follow=True; q.use_fixed_location=True; q.forward_axis='FORWARD_Y'; q.up_axis='UP_Z'; d=q.driver_add('offset_factor').driver; d.type='SCRIPTED'; v=d.variables.new(); v.name='v'; v.targets[0].id=c; v.targets[0].data_path='["along"]'; d.expression='v'; P.path=o; return P

VIEW=[('place_dyker',8500,350,150,(0,60,6)),('place_bridge',10500,420,2350,(0,0,95)),('place_junkyard',7500,400,250,(0,0,18)),('place_canal',6500,460,92,(0,60,12)),('place_eighth',9500,460,92,(0,60,8)),('place_e139',1250,470,130,(0,0,24)),('place_fishmarket',2800,490,450,(0,40,8)),('place_church',6160,530,132,(4,0,30)),('place_cemetery',7900,570,170,(10,-5,4)),('place_salon',3200,585,58,(0,4,6)),('hearse_light',2000,250,60,(20,20,0)),('place_salon',190,34,40,(0,2,5))]
F=globals(); made={}
for n in dict.fromkeys(v[0] for v in VIEW):
    if ONLY and n not in ONLY: continue
    P=F[n](); i=len(made); P.ctrl.location=(i*7000.,0,0); made[n]=P
    if hasattr(P,'path'): P.path.location=(i*7000.,0,0); P.ctrl.location=(0,0,0); P.ctrl['along']=.12
cd=D.cameras.new('test_camera'); cam=D.objects.new('test_camera',cd); S.collection.objects.link(cam); S.camera=cam; cd.clip_start=1.; cd.clip_end=60000; cd.sensor_width=36
acts=[]
for f,(n,d,h,w,aim) in enumerate(VIEW,1):
    if n not in made: continue
    o=V((list(made).index(n)*7000.,0,0)); t=o+V(aim); p=o+V((aim[0]+d*(.10 if n!='place_salon' or d>1000 else .28),aim[1]+d,h)); cam.location=p; cam.rotation_mode='QUATERNION'; cam.rotation_quaternion=(t-p).to_track_quat('-Z','Y'); cd.lens=36*(t-p).length/w
    for k in('location','rotation_quaternion'): cam.keyframe_insert(k,frame=f)
    cd.keyframe_insert('lens',frame=f)
for a in D.actions:
    for l in a.layers:
        for st in l.strips:
            for cb in st.channelbags:
                for fc in cb.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation='CONSTANT'
wd=D.worlds.new('test_night'); wd.use_nodes=True; S.world=wd; b=[n for n in wd.node_tree.nodes if n.type=='BACKGROUND'][0]; b.inputs[0].default_value=(.0011,.0012,.0022,1); b.inputs[1].default_value=1.
S.render.engine='CYCLES'; S.cycles.samples=64; S.cycles.use_denoising=True; S.cycles.transparent_max_bounces=48; S.cycles.max_bounces=3; S.cycles.diffuse_bounces=1; S.view_settings.view_transform='AgX'; S.view_settings.exposure=1.45; S.render.fps=30; S.frame_start=1; S.frame_end=len(VIEW); S.render.resolution_x=1920; S.render.resolution_y=1080; S.render.use_motion_blur=False
S.frame_set(min(i+1 for i,v in enumerate(VIEW) if v[0] in made))
D.scenes.remove(TS)
bpy.ops.file.pack_all() if D.fonts else None
bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True); print('saved',OUT,round(os.path.getsize(OUT)/1e6,1),'MB')
