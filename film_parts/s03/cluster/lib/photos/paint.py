"""render script"""
import numpy as np, cv2, os, sys, json
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt
HERE=os.path.dirname(os.path.abspath(__file__)); FO=os.path.join(HERE,'../../fonts'); K=2; WW,HH=2048,1436; PW,PH=WW*K,HH*K

GL={'0':(.62,[[(.42,.04),(.12,.22),(.04,.60),(.20,.97),(.46,.88),(.58,.46),(.44,.06),(.28,.05)]]),
 '1':(.34,[[(.06,.24),(.24,.02),(.22,.50),(.18,1.0)]]),'1b':(.24,[[(.16,.0),(.13,.5),(.10,1.0)]]),
 '2':(.62,[[(.08,.24),(.24,.03),(.46,.12),(.44,.40),(.20,.78),(.03,.97),(.22,.92),(.40,.98),(.62,.92)]]),
 '3':(.56,[[(.08,.12),(.28,.01),(.46,.16),(.36,.38),(.18,.46),(.40,.52),(.50,.74),(.32,.98),(.04,.90)]]),
 '4':(.60,[[(.18,.04),(.10,.32),(.04,.56),(.30,.58),(.58,.54)],[(.42,.20),(.40,.60),(.36,1.04)]]),
 '5':(.54,[[(.14,.06),(.10,.42),(.30,.38),(.46,.62),(.34,.95),(.05,.92)],[(.14,.06),(.32,.05),(.50,.03)]]),'A':(.58,[[(.04,1.0),(.16,.50),(.30,.02),(.42,.50),(.54,1.0)],[(.12,.62),(.30,.60),(.48,.60)]]),
 '6':(.54,[[(.42,.0),(.18,.30),(.04,.70),(.18,.98),(.42,.90),(.46,.66),(.28,.54),(.08,.72)]]),
 '7':(.56,[[(.04,.08),(.26,.07),(.52,.03),(.36,.42),(.22,1.02)]]),'7b':(.56,[[(.04,.08),(.26,.07),(.52,.03),(.36,.42),(.22,1.02)],[(.18,.52),(.34,.49),(.48,.50)]]),
 '8':(.54,[[(.46,.14),(.26,.02),(.10,.18),(.24,.42),(.44,.64),(.40,.92),(.16,.96),(.06,.74),(.26,.48),(.46,.24),(.44,.08)]]),
 '9':(.52,[[(.44,.16),(.24,.03),(.06,.24),(.16,.48),(.36,.40),(.46,.12),(.42,.50),(.34,1.03)]]),
 '-':(.52,[[(.08,.56),(.26,.54),(.44,.55)]]),'/':(.44,[[(.42,-.04),(.24,.50),(.02,1.10)]]),' ':(.34,[]),"'":(.18,[[(.12,-.02),(.09,.08),(.06,.18)]]),
 'F':(.58,[[(.18,.04),(.14,.50),(.08,1.0)],[(.10,.06),(.36,.03),(.60,.02)],[(.12,.48),(.28,.46),(.44,.46)]]),
 'e':(.40,[[(.06,.76),(.24,.74),(.32,.60),(.18,.52),(.05,.74),(.14,.97),(.38,.88)]]),
 'b':(.42,[[(.14,.02),(.10,.50),(.06,.96),(.12,.68),(.28,.58),(.36,.78),(.22,.98),(.06,.92)]]),
 'J':(.56,[[(.16,.05),(.36,.02),(.56,.03)],[(.40,.04),(.38,.55),(.28,.96),(.10,.96),(.03,.78)]]),
 'u':(.44,[[(.06,.56),(.04,.84),(.14,.98),(.28,.86),(.34,.56),(.32,.82),(.42,.97)]]),
 'l':(.24,[[(.02,.90),(.18,.40),(.18,.04),(.08,.14),(.07,.70),(.14,.97),(.24,.92)]]),
 'y':(.42,[[(.06,.56),(.08,.80),(.20,.88),(.34,.56),(.28,1.0),(.16,1.36),(.03,1.26),(.16,1.04),(.42,.90)]])}

NUM=[(.13,.80,72,-.04,1),(.86,.12,62,.05,0),(.12,.72,80,.03,1),(.10,.88,60,-.02,0),(.84,.84,84,-.07,1),(.13,.42,66,.0,0),(.12,.86,74,.06,1),(.88,.36,70,-1.52,0),(.14,.83,90,-.05,1)]
MARK=[('ARDENCOLOR  PAPER',1.35,520,-.42,.17),('HALVORSEN',.95,430,.0,.13),('ARDENCOLOR  PAPER',1.35,520,-.42,.15),('ARDENCOLOR  PAPER',1.35,520,-2.72,.12),('HALVORSEN',.95,430,.0,.17),('TRUETONE  PROFESSIONAL',1.7,760,.62,.17),('ARDENCOLOR  PAPER',1.35,520,-.42,.15),('HALVORSEN',.95,430,3.14,.12),('TRUETONE  PROFESSIONAL',1.7,760,-.62,.14)]
BLUE,BLACK,DUSK=(24,34,92),(26,26,32),(34,40,66)

HAND=[[("9-12-91",185,.42,.27,-.05,1.05,.22,.018,1,.16,'ball',11,BLUE,0)],
 [("1/16/92",150,.55,.27,.045,.85,.02,.010,1,.24,'ball',9,BLACK,0)],
 [("Feb 9 '92",175,.42,.27,-.02,1.05,.10,.012,1,.17,'felt',16,BLACK,0)],
 [("4-26-92",150,.27,.20,-.06,1.0,.30,.022,1,.13,'ball',10,BLUE,1),("4-27-92",185,.62,.32,-.09,1.0,.30,.022,1,.13,'ball',10,BLUE,0)],
 [("6/11/92",165,.46,.29,-.10,.95,.14,.034,1,.22,'lead',12,(58,57,60),0)],
 [("July 30 '92",165,.43,.29,.03,.95,.34,.014,1,.12,'ball',9,BLACK,0)],
 [("11-3-92",150,.36,.25,.02,1.15,-.06,.030,0,.22,'felt',26,DUSK,0)],
 [("1-18-93",135,.31,.19,-.03,.90,.06,.040,1,.20,'ball',9,BLUE,1),("1-19-93",160,.47,.345,-.05,.90,.06,.040,1,.20,'ball',9,BLUE,0)],
 [("8-8-93",215,.44,.29,-.04,1.10,.24,.020,1,.16,'ball',12,BLUE,0)]]

STAMP=[[(.57,.64,-.13,.86,168,.3,.45)],[(.46,.67,.22,.62,168,2.6,.55)],[(.63,.62,-.33,.95,160,-1.2,.35)],[(.50,.71,.07,.86,168,1.4,.4),(.535,.665,-.045,.50,168,3.0,.5)],[(.41,.65,-.08,1.0,168,.8,.12)],[(.84,.71,-.17,.92,172,2.9,.35)],[(.56,.70,.27,.80,162,1.57,.85)],[(.60,.70,.015,.42,168,-.6,.4)],[(.55,.67,-.07,1.0,172,.2,.30)]]
NEG=['3 / 11A','1 / 6','2 / 23A','5 / 17','1 / 30','4 / 8A','2 / 14','6 / 2A','1 / 19']
yy,xx=np.mgrid[0:PH,0:PW].astype(np.float32); xx/=K; yy/=K
G=lambda a,s: gaussian_filter(a,s*K)
def smooth(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def main(i):
    R=np.random.default_rng(900+i); info={}
    def fbm(cell,oct=5,p=.55):
        cell*=K; out=np.zeros((PH,PW),np.float32); amp=1; tot=0
        for _ in range(oct):
            g=R.random((int(PH/cell)+4,int(PW/cell)+4),dtype=np.float32); out+=amp*cv2.resize(g,(PW,PH),interpolation=cv2.INTER_CUBIC); tot+=amp; amp*=p; cell=max(1.5,cell/2)
        out/=tot; return (out-out.mean())/out.std()
    big,med,fin,tooth=fbm(500),fbm(110),fbm(9,4,.7),fbm(2.6,2,.8); col=np.empty((PH,PW,3),np.float32); hgt=np.zeros((PH,PW),np.float32); rough=np.full((PH,PW),.70,np.float32)
    col[:]=np.array([[222,213,190],[216,204,176],[226,220,202]][[0,1,2,1,0,2,2,1,0][i]],np.float32)*np.array([[1,1,1],[1,1,1],[1,1,1],[1,.995,.97],[.99,.985,.95],[1,1.005,1.03],[.985,.985,1.0],[1.0,.98,.95],[1.01,1.01,1.0]][i],np.float32)+R.uniform(-7,5)
    def mul(m,c): col[:]=col*(1-m[...,None]*(1-np.array(c,np.float32)/255))
    def over(m,c): col[:]=col+(np.array(c,np.float32)-col)*m[...,None]
    def noise_warp(n,a): return cv2.resize(R.standard_normal(n,dtype=np.float32),(PW,PH),interpolation=cv2.INTER_CUBIC)*a

    g=xx*np.cos(i*2.1)/WW+yy*np.sin(i*2.1)/HH; mul(smooth(-.9,1.1,g+big*.22)*.38,(222,190,140)); mul(smooth(-.8,2.6,big)*.07,(205,172,125)); mul(smooth(.4,2.8,med)*.04,(200,170,130)); col+=(fin*1.5+tooth*1.7)[...,None]; hgt+=fin*.05+tooth*.06

    q,k_,rw,a,dn=MARK[i]; q+='          '; X,Y=xx*np.cos(a)+yy*np.sin(a),-xx*np.sin(a)+yy*np.cos(a); f=ImageFont.truetype(f'{FO}/NotoSansSC-Bold.otf',64); w=int(f.getlength(q)); im=Image.new('L',(w,rw),0); d=ImageDraw.Draw(im); d.text((0,20),q,font=f,fill=255); d.text((-w//2,rw//2+20),q,font=f,fill=255); d.text((w//2,rw//2+20),q,font=f,fill=255)
    m=map_coordinates(np.asarray(im,np.float32)/255,[(Y*k_)%rw,(X*k_)%w],order=1,mode='wrap'); over(m*dn*smooth(-2.4,.3,med+tooth*.4),(118,126,142))

    ins=smooth(-3,5,np.minimum(np.minimum(xx-78,WW-78-xx),np.minimum(yy-74,HH-74-yy))); ph_=smooth(-1.2,1.2,big*.8+(yy-HH*.45)/HH*2.4+fbm(420,2)*.35); mul(ins*(.06+.08*ph_),(120,112,104))
    fb=np.zeros((PH,PW),np.uint8); fd=fb.copy()
    for k in range(13000):
        x,y=R.random()*PW,R.random()*PH; a=R.random()*6.28; L=R.uniform(3,10)*K; pts=[]
        for _ in range(int(R.integers(4,9))): pts.append((x,y)); a+=R.normal(0,.35); x+=np.cos(a)*L; y+=np.sin(a)*L
        cv2.polylines(fb if k%3 else fd,[np.int32(np.array(pts)*8)],False,int(R.integers(50,210)),1+(k%7==0),cv2.LINE_AA,3)
    fb=G(fb/255.,.35).astype(np.float32); fd=G(fd/255.,.4).astype(np.float32); col+=fb[...,None]*11-fd[...,None]*17; hgt+=fb*.30-fd*.10

    e=np.minimum(np.minimum(xx,WW-xx),np.minimum(yy,HH-yy)); cr=np.hypot(np.minimum(xx,WW-xx),np.minimum(yy,HH-yy))
    mul(smooth(210,0,e+big*30)*.24,(208,172,124)); mul(smooth(22,0,e+med*6)*.20,(176,140,100)); mul(smooth(4,0,e+fin*1.8)*.35,(130,106,82)); over(smooth(3.5,0,e+fin*2.4+tooth)*smooth(-.4,1.1,med)*.85,(234,227,210)); w=smooth(34,8,cr+fin*5+med*5); over(w*.55,(226,217,198)); hgt+=w*tooth*.25

    if i in(0,3,4,7,8):
        cx,cy,rr=R.uniform(0,WW),R.choice([-120,HH+120]),R.uniform(520,900); d=np.hypot(xx-cx,yy-cy)+med*7+fbm(260,2)*24-rr; mul(smooth(40,-300,d)*.14,(205,170,120)); mul((np.exp(-((d-2)/7)**2)*.30+np.exp(-((d+20)/34)**2)*.22)*smooth(-1.8,1.2,med)*.75,(170,130,86)); hgt+=np.exp(-(d/12)**2)*.12
    for _ in range(int(R.integers(10,38))):
        x,y=R.random()*WW,R.random()*HH; r=abs(R.normal(0,3.6))+1.2; s=np.s_[max(0,int((y-6*r)*K)):int((y+6*r)*K)+1,max(0,int((x-6*r)*K)):int((x+6*r)*K)+1]; d=np.hypot(xx[s]-x,yy[s]-y)+fin[s]*r*.25; col[s]*=1-((smooth(r*1.6,r*.3,d)*.5+smooth(5*r,0,d)*.16)*R.uniform(.3,1))[...,None]*np.array([.35,.55,.75],np.float32)
    def text(s,fn,px,cx,cy,rot,sx=1.,warp=2.5,sp=0,cells=(9,13)):
        q=3; f=ImageFont.truetype(os.path.join(FO,fn),int(px*q)); w=int(sum(f.getlength(c)+sp*q for c in s))+80; im=Image.new('L',(w,int(px*q*1.8)),0); d=ImageDraw.Draw(im); x=40
        for c in s: d.text((x,int(px*.3)+(R.normal(0,px*.05) if warp>3 else 0)),c,font=f,fill=255); x+=f.getlength(c)+sp*q
        a=np.asarray(im,np.float32)/255; ys,xs=np.nonzero(a>.3); a=a[max(0,ys.min()-20):ys.max()+21,max(0,xs.min()-20):xs.max()+21]; h,w=a.shape; k=px/(h-40)
        X,Y=xx-cx+noise_warp(cells,warp),yy-cy+noise_warp(cells,warp); ca,sa=np.cos(rot),np.sin(rot); A,B=X*ca+Y*sa,-X*sa+Y*ca
        return map_coordinates(a,[B/k+h/2,A/(k*sx)+w/2],order=1,cval=0),w*k*sx,A,B
    def write(s_,px,cx,cy,rot,wid,sl,jit,rnd,gap,lw,bad):
        """render script"""
        S_=[]; x=0.
        for c in s_:
            c={'1':'1b','7':'7b'}.get(c,c) if (i in(1,4,7) and c in'17') else c; w,st=GL[c]; h=1+R.normal(0,.05); dy=R.normal(0,.030); hf=.93 if c in '-' else 1
            for q in st: P=np.array(q,float)*[wid,h*hf]+[x,dy]+R.normal(0,jit,(len(q),2)); S_.append(P)
            x+=(w+gap)*wid*(1+R.normal(0,.06))
        x-=gap*wid; n0=len(S_)
        if bad:
            a0,a1=-.10,x+.12; S_.append(np.array([(a0,.62),(x*.3,.50),(x*.7,.52),(a1,.40),(x*.6,.60),(a0+.12,.70),(x*.5,.58),(a1-.06,.55)])+R.normal(0,.025,(8,2)))
        ink=np.zeros((PH,PW),np.uint8); ca,sa=np.cos(rot),np.sin(rot); cen=np.zeros((PH,PW),np.uint8)
        for k_,P in enumerate(S_):
            if rnd or k_>=n0:
                Q=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]]); T=np.linspace(0,1,22)[:,None]; C=np.vstack([.5*((2*Q[j])+(Q[j+1]-Q[j-1])*T+(2*Q[j-1]-5*Q[j]+4*Q[j+1]-Q[j+2])*T**2+(3*Q[j]-Q[j-1]-3*Q[j+1]+Q[j+2])*T**3) for j in range(1,len(Q)-2)])
            else: T=np.linspace(0,1,14)[:,None]; C=np.vstack([P[j]*(1-T)+P[j+1]*T for j in range(len(P)-1)])
            C=C+np.cumsum(R.normal(0,jit*.05,C.shape),0)*.5; X=(C[:,0]-x/2+sl*(.5-C[:,1]))*px; Y=(C[:,1]-.5)*px; U,Vv=(cx+X*ca-Y*sa)*K,(cy+X*sa+Y*ca)*K; m_=len(U); pr_=.90+.16*np.sin(np.linspace(0,3.1,m_)+R.uniform(-.4,.4))
            for j in range(m_-1):
                t_=max(1,int(round(lw*K*pr_[j]*(.80 if j>m_-4 else 1)))); a_,b_=(int(U[j]*8),int(Vv[j]*8)),(int(U[j+1]*8),int(Vv[j+1]*8)); cv2.line(ink,a_,b_,255,t_,cv2.LINE_AA,3); cv2.line(cen,a_,b_,255,max(1,int(t_*.34)),cv2.LINE_AA,3)
        return ink.astype(np.float32)/255,cen.astype(np.float32)/255

    m,_,A,B=text('<No. %d>  0%d2 7  N N N-1  +0%d'%(R.integers(3,36),R.integers(1,9),R.integers(1,7)),'NotoSansSC-Regular.otf',27,WW*R.uniform(.45,.6),HH*R.uniform(.88,.92),0,1.15,.4); dot=smooth(-.5,.5,np.cos(A*2.0)+np.cos(B*2.0)+.7); over(m*dot*.55*smooth(-2.2,.3,med),(116,116,124))

    for _ in range([1,0,1,1,0,1,1,1,0][i]):
        cx,cy=R.choice([R.uniform(60,330),R.uniform(WW-330,WW-60)]),R.choice([R.uniform(40,200),R.uniform(HH-200,HH-40)]); a=R.uniform(-1.2,1.2); w,h=R.uniform(230,330),150; X=(xx-cx)*np.cos(a)+(yy-cy)*np.sin(a); Y=-(xx-cx)*np.sin(a)+(yy-cy)*np.cos(a)
        zig=5*np.abs(((Y/9)%2)-1); d=np.maximum(abs(X)-w+zig+tooth*.6,abs(Y)-h/2+tooth*.5); ins=smooth(1.5,-1.5,d); mul(ins*(.26+.06*med.clip(-2,2)+.05*fin.clip(-2,2)),(196,140,66)); mul(np.exp(-((d+4)/4.5)**2)*.35,(150,98,44)); rough-=ins*.24*smooth(-.6,.6,med); hgt+=ins*.10
        p=ins*smooth(1.35,1.8,fbm(48,4,.6)+.4*med); over(p*.45,(228,218,196)); hgt-=p*(.5+.2*tooth)
        gl=ins*smooth(1.5,2.1,fbm(16,3,.6)); mul(gl*.35,(176,118,52)); hgt+=gl*.5; rough-=gl*.25

    if i in(1,5,8):
        for c in range(int(R.integers(1,3))):
            cx,cy=R.choice([150,WW-150])+R.normal(0,60),R.choice([130,HH-130])+R.normal(0,50); d=np.hypot((xx-cx)*R.uniform(.6,1.2),yy-cy)-R.uniform(45,85)+med*26+fbm(26,5,.75)*19; b=smooth(2,-2,d); thin=smooth(-2,-26,d+fin*9); mul(smooth(46,-10,d)*.30,(176,136,84)); over(b*(.62+.36*thin),(52,47,44)); col+=(b*(fb*46+tooth*3))[...,None]; hgt+=b*(.7+.5*thin+.25*fin); rough+=b*.25

    if i in(0,2,4,7,8):
        x0=WW*R.uniform(.72,.86); s=np.zeros((PH,PW),np.uint8); P=[(0,-20),(0,330),(14,365),(48,365),(62,330),(62,-20)]; P2=[(16,-20),(16,250),(26,275),(40,275),(48,250),(48,60)]
        for q in(P,P2): cv2.polylines(s,[np.int32([((x0+a)*K,b*K) for a,b in q])],False,255,8*K,cv2.LINE_AA)
        s=s/255.; q=G(s,2)*smooth(-1.4,.9,med+.6*fin); mul(np.clip(q*.85,0,.75),(146,82,40)); mul(np.clip(G(s,14)*1.1,0,.4),(196,140,86)); hgt-=G(s,3)*.6; info['clip_x']=float((x0+31)/WW)
    for s_,px,u,v,a,wid,sl,jit,rnd,gap,kind,lw,colr,bad in HAND[i]:
        m,cen=write(s_,px,WW*u,HH*v,a,wid,sl,jit,rnd,gap,lw,bad); m=np.clip(G(m,.7)+(fin*.03+tooth*.04)*(m>.02),0,1); m=smooth(.35,.65,m)
        if kind=='ball':
            skip=.15+.85*smooth(-2.5,-1.7,fbm(14,3)+fin*.4+tooth*.25); al=m*skip*np.clip(.90+.08*med,.6,1)*(1-.42*G(cen,1.0)*smooth(-.6,.8,fbm(50,3))); over(np.clip(al*.97,0,.96),colr); ys,xs=np.nonzero(cen>.5)
            for _ in range(8):
                j=int(R.integers(len(ys))); d=np.hypot(xx-xs[j]/K-R.normal(0,lw*.3),yy-ys[j]/K)-R.uniform(.5,.9)*lw*.42+tooth*.5; over(smooth(.8,-.8,d)*.85,tuple(c*.6 for c in colr))
            sm=np.roll(m,(3*K,18*K),(0,1)); over(np.clip(G(sm,6)-m,0,1)*.10*smooth(0,1.2,med),(70,76,118)); hgt-=G(m,2.0)*1.1; rough-=m*.18
        elif kind=='felt':
            m=smooth(.35,.62,G(m,1.6)+tooth*.03+fb*.10); over(np.clip(m*(.82+.06*med+.05*fin+.10*G(cen,3)),0,.95),colr); over(np.clip(G(m,4)-m,0,1)*.25,(96,92,120)); hgt-=m*.05
        else:
            g_=np.clip(m*(.55+.45*smooth(-1.0,.6,tooth*1.1+fb*2+fin*.4))*np.clip(.90+.10*med,.5,1),0,.93); over(g_,colr); over(np.clip(G(np.roll(m,(2*K,16*K),(0,1)),10)*1.6,0,1)*.16*smooth(-1,1,med),(112,110,110)); rough-=g_*.32; hgt-=G(m,2)*.7

    u,v,px,a,rg=NUM[i]; m,_=write(NEG[i],px,WW*u,HH*v,a,.9,.12,.022,1,.16,6.5,0); m=smooth(.35,.7,G(m,.9)+tooth*.04); ca,sa=np.cos(a),np.sin(a); A,B=(xx-WW*u)*ca+(yy-HH*v)*sa,-(xx-WW*u)*sa+(yy-HH*v)*ca; w=len(NEG[i])*px*.56; rx,ry=w/2+R.uniform(24,46),px*R.uniform(.82,1.0); th=np.arctan2(B/ry,A/rx); el=np.hypot(A/rx,B/ry)*(1+.05*np.sin(th*2+i)+.025*np.sin(th*3+1))+.012*((th+i)%6.283); ring=rg*smooth(3.6,2.2,abs(el-1.03)*min(rx,ry)*1.05+tooth*.3)
    gr=np.clip(np.maximum(m,ring*.9)*(.35+.65*smooth(-.8,1.0,tooth+fb*3))*np.clip(.78+.14*med,.4,1),0,.86); over(gr,(66,65,67)); rough-=gr*.28; hgt-=G(m,2)*.35; over(np.clip(G(m,14),0,1)*.10*smooth(-.5,1,big),(120,118,116))

    for cu,cv_,rot,dens,px,fd_,fa_ in STAMP[i]:
        cx,cy=WW*cu,HH*cv_; m,w,X,Y=text('DECEASED','NotoSansSC-Bold.otf',px,cx,cy,rot,.94,1.5,9)
        hw,hh=w/2+34,px*.81; d=np.maximum(abs(X)-hw,abs(Y)-hh); m=np.maximum(m,smooth(2.4,-2.4,d+.7*fin)*smooth(-15,-10.5,d)); wet=smooth(.9,1.0,dens); m=smooth(.34-.10*wet,.60-.12*wet,G(m,1.4+1.2*wet)+fin*.045+tooth*.02)
        rim=np.clip(m-G(m,3.2),0,1)*1.7; dry=.18+.82*smooth(-2.3+(1-dens)*2.2,-.3+(1-dens)*1.7,fbm(9,4,.85)*.8+.8*fbm(120,3)+.35*big+.45*tooth); edge=X/hw*np.cos(fd_)+Y/hh*np.sin(fd_); pr=np.clip(dens-fa_*.62*(edge+.35)+.12*fbm(300,3),.04,1); cut=np.ones_like(m)
        for _ in range(int(R.integers(2,8))):
            t=R.uniform(-1.3,1.3); q=(X-R.uniform(-.9,.9)*hw)*np.cos(t)+(Y-R.uniform(-.7,.7)*hh)*np.sin(t)+med*7+fin*1.2; o=-X*np.sin(t)+Y*np.cos(t); cut*=1-smooth(3.0,1.0,abs(q))*smooth(R.uniform(60,170),20,abs(o-R.uniform(-80,80)))
        al=np.clip((m*dry*.84+rim*.42)*pr*cut+m*.05*dens,0,.94); gh=np.roll(m,(int(R.integers(-9,10))*K,int(R.integers(-14,15))*K),(0,1))*.08*smooth(0,1,med)*(1-m); over(gh,(176,98,86)); red=np.array([[.80,.19,.15],[.66,.17,.20],[.84,.24,.17],[.74,.15,.14],[.78,.13,.12]][i%5],np.float32); col[:]=col*(1-al[...,None])+(col*red+np.array([12,3,2],np.float32))*al[...,None]; rough-=al*.10
    for _ in range(14):
        x,y=cx+R.normal(0,hw*.8),cy+R.normal(0,hh*1.3); d=np.hypot(xx-x,yy-y)-abs(R.normal(0,2.2)); mul(smooth(1,-1,d)*.6,(210,60,48))

    for k in range(int(R.integers(2,4))):
        if k==0:
            c=int(R.choice([0,1])); vx,hy=R.uniform(.10,.17)*WW,R.uniform(.16,.30)*HH; lo=int(i%2); p=np.array([WW-vx if c else vx,HH if lo else 0.]); q=np.array([WW*c*1.,HH-hy if lo else hy]); info['ear']=[c,lo,float(vx/WW),float(hy/HH),float(R.uniform(14,46))]
        else: p=np.array([WW*R.uniform(.1,.9),HH*R.choice([0,1])]); q=p+np.array([R.normal(0,420),R.uniform(260,780)*(1 if p[1]==0 else -1)])
        L=np.hypot(*(q-p)); t=(q-p)/L; along=(xx-p[0])*t[0]+(yy-p[1])*t[1]; d=(xx-p[0])*-t[1]+(yy-p[1])*t[0]+med*2.2+fin*.7; fa=1 if k==0 else smooth(L,L*.55,along)*smooth(-20,20,along)*.85
        core=np.exp(-(d/2.0)**2)*smooth(-1.3,.3,fin*.8+.6*med+.4*tooth)*fa; over(core*.85,(236,229,212)); fl=np.exp(-((d+4)/6)**2)*smooth(.6,1.6,fbm(7,3,.8))*fa; over(fl*.6,(230,222,203)); mul(np.exp(-((d-6)/6)**2)*.26*fa,(120,92,62)); hgt+=(np.exp(-(d/11)**2)*1.5-core*1.1)*fa

    for _ in range(int(R.integers(2,4))):
        cx,cy=R.uniform(.12,.88)*WW,R.uniform(.12,.88)*HH; a=R.uniform(-1,1); X=(xx-cx)*np.cos(a)+(yy-cy)*np.sin(a); Y=-(xx-cx)*np.sin(a)+(yy-cy)*np.cos(a); mask=smooth(1.05,.6,np.hypot(X/118,Y/165)+med*.10)*smooth(-1.5,.5,fbm(40,3)); ph=np.hypot(X*1.15,(Y+45)*.72)+13*np.sin(X/58+Y/95)+med*5; f=mask*(.25+.75*smooth(-.2,.6,np.sin(ph*2*np.pi/7.6)+tooth*.25)); mul(f*.13,(140,112,84)); rough-=f*.30
    for _ in range(34):
        p=R.random(2)*[PW,PH]; a=R.normal(.3,.5); q=p+np.array([np.cos(a),np.sin(a)])*R.uniform(60,600)*K; s=np.zeros((PH,PW),np.uint8); cv2.line(s,tuple(int(v) for v in p),tuple(int(v) for v in q),255,1,cv2.LINE_AA); s=s/255.*smooth(-.5,.5,fin); over(s*R.uniform(.1,.4),(232,222,198)); hgt-=s*.3
    col*=.975+.004*med[...,None]
    Image.fromarray(np.uint8(np.clip(col,0,255))).save(f'{HERE}/back_{i+1}.jpg',quality=90,subsampling=0); Image.fromarray(np.uint8(np.clip(128+hgt*36,0,255))).save(f'{HERE}/h_{i+1}.jpg',quality=88); Image.fromarray(np.uint8(np.clip(rough,0,1)*255)).resize((2048,1436),Image.LANCZOS).save(f'{HERE}/r_{i+1}.jpg',quality=85); json.dump(info,open(f'{HERE}/meta_{i+1}.json','w'))
if __name__=='__main__':
    import subprocess
    if len(sys.argv)==2: main(int(sys.argv[1])-1)
    else:
        for i in (sys.argv[1:] or range(1,10)): subprocess.run([sys.executable,__file__,str(i)],check=True)
