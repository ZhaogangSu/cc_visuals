"""render script"""
import sys,os,json
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE)
from relic_util import *
TMP=os.environ.get('CARD_TMP','/tmp/claude-0/s/751512884771/scratchpad/props/holy_card');NPZ=TMP+'/c.npz'

HOLE=(0.,-1.9);W2,H2=31.,50.;CY=4.8-1.9-50.+.0;PW,PH=27.5,43.6;PY=CY-3.0
FP,BP,SP=30,20,24
def rr(P,c,h,r): x=np.abs(P[...,0]-c[0])-h[0]+r;y=np.abs(P[...,1]-c[1])-h[1]+r;return np.minimum(np.maximum(x,y),0)+np.hypot(np.maximum(x,0),np.maximum(y,0))-r
film_sdf=lambda P:np.maximum(rr(P,(0,CY),(W2,H2),3.2),-(np.hypot(P[...,0]-HOLE[0],P[...,1]-HOLE[1])-2.05))
def paper_sdf(P): return rr(P@np.array([[1,.010],[-.010,1]]),(0.35,PY),(PW,PH),1.6)

c45=np.sqrt(.5);DE=lambda x,y:(-(x+W2)*.80+(y-(CY+H2))*.60)+10.5
CR=lambda x,y:(y-(CY-9)-.10*x-.8*np.sin(x*.16))
def height(x,y):
    s=DE(x,y);soft=lambda q,w:.5*(q+np.sqrt(q*q+w*w))
    z=-.0021*x*x+.00022*(y-CY)**2+.00055*x*(y-CY);z=z-.56*soft(s,.7);z=z+.085*np.abs(CR(x,y))*np.exp(-np.abs(CR(x,y))/26)
    q=np.stack([x*.045,y*.045,0*x],-1);return z+1.1*(vnoise(q+3)-.5)+.10*(vnoise(q*7+9)-.5)
def front(x,y): return (x-W2)*.62-(y-(CY-H2))*.78
def lift(x,y):
    s=np.maximum(front(x,y)+13.5+1.6*np.sin(y*.45)+1.2*np.sin(x*.7),0);e=np.maximum(x-(W2-3.1),0)*ss(-60,-72,y)*0;w=np.maximum(x-(W2-2.7-.7*np.sin(y*.21)),0)*ss(-8,-20,y)*ss(-98,-80,y)*(.55+.45*np.sin(y*.33+1))
    return .024*s**2+.0*e+.16*np.maximum(w,0)
def place(x,y,off):
    e=.05;h=height(x,y);n=unit(np.stack([-(height(x+e,y)-height(x-e,y))/(2*e),-(height(x,y+e)-height(x,y-e))/(2*e),np.ones_like(x)],-1));return np.stack([x,y,h],-1)+n*np.asarray(off)[...,None]
def film_off(P,side):
    d=paper_sdf(P);o=.105+.150*ss(1.25,-.15,d);g=lift(P[:,0],P[:,1]);return o+g if side>0 else -(o+.16*g)
def sheet(sdf,cell,off,uv,box_,flip,rim=None):
    P,F,E,d=lattice(sdf,box_,cell);V=place(P[:,0],P[:,1],off(P));U0=uv(P);n=len(P);FF=[];U=[]
    for f in F: g=f[::-1] if flip else f;FF.append(g);U+=[tuple(U0[i]) for i in g]
    if rim:
        V=np.concatenate([V,place(P[:,0],P[:,1],rim(P))])
        for a,b in E: q=(b,a,a+n,b+n);q=q[::-1] if flip else q;FF.append(q);U+=[tuple(U0[i%n]) for i in q]
        used=np.unique(np.concatenate([np.array(f) for f in FF]));mp=-np.ones(len(V),int);mp[used]=np.arange(len(used));V=V[used];FF=[tuple(int(mp[i]) for i in f) for f in FF]
    return V,FF,U,0
FB=(-W2,CY-H2,2*W2,2*H2);uvF=lambda P:np.c_[(P[:,0]-FB[0])/FB[2],(P[:,1]-FB[1])/FB[3]];uvB=lambda P:np.c_[1-(P[:,0]-FB[0])/FB[2],(P[:,1]-FB[1])/FB[3]]

def spline(p,n=26):
    p=np.array(p,float);k=len(p);t=np.linspace(0,1,n,endpoint=False)[:,None];o=[]
    for i in range(k):
        a,b,c,d=p[i-1],p[i],p[(i+1)%k],p[(i+2)%k];o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.concatenate(o)
def art():
    """render script"""
    from PIL import Image,ImageDraw,ImageFont
    from scipy.ndimage import gaussian_filter as G,map_coordinates
    K=FP*2;w,h=int(2*PW*K),int(2*PH*K);ox,oy=PW,30.
    def new(): im=Image.new('L',(w,h),0);return im,ImageDraw.Draw(im)
    pt=lambda q:[((x+ox)*K,(oy-y)*K) for x,y in q];arr=lambda im:np.asarray(im.resize((w//2,h//2),Image.BOX),np.float32)/255
    def poly(q,sm=True): im,d=new();d.polygon(pt(spline(q) if sm else q),fill=255);return arr(im)
    def strokes(L):
        """render script"""
        im,d=new()
        for q,wd in L:
            q=np.array(q,float)
            if len(q)>2: t=np.linspace(0,len(q)-1,60);q=np.stack([np.interp(t,range(len(q)),q[:,i]) for i in(0,1)],1);q=np.stack([np.convolve(np.pad(q[:,i],6,'edge'),np.ones(13)/13,'valid') for i in(0,1)],1)
            else: q=np.linspace(q[0],q[1],24)
            tg=unit(np.gradient(q,axis=0));nn=np.stack([-tg[:,1],tg[:,0]],1);a=np.sin(np.linspace(.04,np.pi-.04,len(q)))[:,None]**.6*wd/2;d.polygon(pt(np.concatenate([q+nn*a,(q-nn*a)[::-1]])),fill=255)
        return arr(im)
    H,W=h//2,w//2;yy,xx=np.mgrid[0:H,0:W].astype(np.float32);X=(xx+.5)/FP-ox;Y=oy-(yy+.5)/FP;P=np.stack([X,Y],-1);rng=np.random.default_rng(4)
    ink=np.zeros((4,H,W),np.float32)
    def put(i,m,v=1.): ink[i]=np.maximum(ink[i],m*v) if v>=0 else ink[i]*(1-m*-v)
    def clear(m,keep=0.):
        for i in range(4): ink[i]*=(1-m*(1-keep))

    nx,ny0,ny1=21.8,-42.0,1.
    ni=lambda g:np.where(Y>ny1,np.hypot(X,(Y-ny1)*.92)-(nx-g),np.maximum(np.abs(X)-(nx-g),ny0+g-Y));a=1/FP;fill=lambda d:np.clip(.5-d/a,0,1);line=lambda d,wd:fill(np.abs(d)-wd/2);N=fill(ni(0))
    R=np.hypot(X,Y);A=np.arctan2(Y,X);sky=N*(ss(7,34,R)*.62+.10*ss(-10,-40,Y));put(0,sky);put(3,N*ss(20,3,R)*.55)
    ray=np.zeros_like(X)
    for k in range(72):
        q=k*np.pi/36+np.pi/72;l=(27,15.5,20.5,15.5)[k%4];d=np.abs(np.sin(A-q))*R;ray=np.maximum(ray,fill(d-(.23 if k%4==0 else .13)*np.clip((l-R)/8,0,1)*(1 if 1 else 0))*(np.cos(A-q)>0)*(R<l)*(R>9.4))
    put(0,ray*N,-1.);put(3,ray*N,.95)
    stars=np.zeros_like(X)
    for k in range(12):
        q=np.radians(-60+k*300/11.);c=(8.0*np.cos(q),8.0*np.sin(q)+.0);r=np.hypot(X-c[0],Y-c[1]);t=np.arctan2(Y-c[1],X-c[0]);w_=np.abs(np.mod((t-np.pi/2)*5/(2*np.pi)+.5,1)-.5)*2;stars=np.maximum(stars,fill((r-(.92-.56*w_**.75))*.8))
    disc=fill(R-6.4);put(3,disc,.9);put(0,disc,-1.);put(3,line(R-6.7,.28)+line(R-9.0,.16),1.);put(2,line(R-6.95,.09),.8);put(3,stars,1.);put(0,stars,-1.);put(2,line(np.hypot(X,Y)-9.2,.06),.5)
    for k in range(48): q=k*np.pi/24;put(2,fill(np.abs(np.sin(A-q))*R-.045)*(np.cos(A-q)>0)*(R<6.2)*(R>4.6),.55)

    cl=[]
    for x,y,r in [(-18,-39,4.4),(-12.5,-37.4,4.0),(-7,-38.8,3.6),(-1.5,-39.4,3.6),(4,-39,3.6),(9.5,-37.6,4.2),(15,-38.6,4.0),(20,-39.6,4.),(-21,-41,4),(-15,-41,4),(-3,-42,4),(8,-42,4),(15,-42,4.)]:
        r0=np.hypot(X-x,Y-y);m=fill(r0-r)*N;clear(m);put(0,m*(.10+.34*ss(r*.2,r,r0)*ss(.2,-1,(Y-y)/r)));put(2,line(r0-r,.13)*N*(Y>y-r*.5),.75)
        for g in(.78,.60): put(0,line(r0-r*g,.10)*N*ss(-.4,.5,(Y-y)/r+(X-x)/r*.5),.6)
    cm=np.maximum(np.hypot(X,Y+30.5)-10.2,-(np.hypot(X,Y+27.0)-10.6));m=fill(cm);clear(m);put(3,m,1.);put(2,line(cm,.12)*(cm>-.2),.8)

    man=[(-.2,5.0),(2.5,4.4),(4.3,1.9),(4.6,-1.4),(5.6,-4.2),(8.6,-7.0),(10.4,-12),(11.0,-18),(11.7,-25),(13.2,-32.6),(9.0,-34.6),(4.,-33.8),(-1,-35.0),(-6,-34.0),(-11.3,-35.2),(-13.4,-32.2),(-11.8,-25),(-11.0,-18),(-10.2,-12),(-8.7,-7.2),(-5.4,-4.4),(-4.5,-1.4),(-4.3,1.7),(-2.7,4.3)]
    M=poly(man);clear(M);put(0,M,.93);Sh=G(M,1.6*FP);put(2,M*np.clip(.55-.75*ss(.45,.95,Sh)+.0,0,1)*.6)
    robe=[(-1.6,-6.6),(1.8,-6.6),(3.3,-10),(4.2,-16),(5.2,-24),(6.0,-33.6),(2,-34.4),(-2.5,-34.6),(-5.6,-33.8),(-5.0,-24),(-4.0,-16),(-3.2,-10)];Rb=poly(robe);clear(Rb);put(1,Rb,.20);put(1,Rb*G(1-Rb,.9*FP)*1.6,.62)
    fd=[]
    for x0,x1,y0,y1,wd in [(-2.6,-4.2,-13,-33,.34),(-1.4,-2.2,-12,-34,.26),(-.1,-.4,-14,-34,.36),(1.2,1.7,-12,-33.6,.24),(2.4,3.9,-13,-33.4,.34),(.6,.7,-20,-34,.18),(-3.4,-5.0,-20,-33,.18),(3.2,4.9,-20,-33,.18)]: fd.append(([(x0,y0),((x0+x1)/2-.5,(y0+y1)/2),(x1,y1)],wd))
    put(1,strokes(fd)*Rb,.85)
    fm=[]
    for s in(-1,1):
        for k,(xa,ya,xb,yb,b) in enumerate([(5.4,-6.2,11.9,-32.5,1.6),(4.6,-7.4,10.4,-33.6,1.5),(4.2,-9.5,8.8,-33.5,1.2),(4.9,-15,7.4,-33.4,.8),(7.6,-8.0,12.3,-29,1.4),(8.9,-10.5,12.0,-26,.9),(3.4,2.0,4.2,-3.2,.5),(2.7,3.0,3.5,-1.0,.6)]): fm.append(([(s*xa,ya),(s*((xa+xb)/2+b),(ya+yb)/2),(s*xb,yb)],.42 if k%2 else .26))
    fm+=[([(-1.8,4.1),(-3.4,1.6),(-3.7,-2.4)],.25),([(1.6,4.2),(3.3,1.8),(3.6,-2.2)],.25)];S_=strokes(fm)*M*(1-Rb);put(2,S_,.92);hl=strokes([([(a[0]*1.03+.42*np.sign(a[0]),a[1]) for a in q],wd*.6) for q,wd in fm])*M*(1-Rb);put(0,hl,-.50)

    for s in(-1,1):
        sl=poly([(s*7.4,-8.0),(s*3.0,-7.6),(s*.7,-7.9),(s*.5,-10.4),(s*2.6,-12.8),(s*5.6,-14.6),(s*7.8,-12.0)]);clear(sl);put(0,sl,.93);so=np.abs(np.gradient(G(sl,.9))[0])+np.abs(np.gradient(G(sl,.9))[1]);put(2,np.clip(so*2.2,0,1),.8);put(2,sl*G(1-sl,.7*FP)*1.4,.45);put(2,strokes([([(s*7.2,-9.0),(s*4.2,-9.8),(s*1.0,-9.3)],.22),([(s*7.2,-10.6),(s*4.4,-11.6),(s*1.6,-10.9)],.24),([(s*6.6,-12.4),(s*4.6,-13.2),(s*2.6,-12.2)],.22)])*sl,.8);put(2,strokes([([(s*.6,-7.9),(s*.45,-9.2),(s*.6,-10.5)],.22)]),.9)
    hd=poly([(0,-3.9),(.75,-5.6),(1.05,-8.2),(.9,-9.9),(0,-10.4),(-.9,-9.9),(-1.05,-8.2),(-.75,-5.6)]);clear(hd);put(1,hd,.17);put(3,hd,.20);put(2,strokes([([(0,-4.1),(0,-10.2)],.13)]),.7)

    uv=poly([(0,4.05),(2.0,3.5),(3.05,1.4),(3.15,-1.4),(3.5,-4.4),(2.7,-6.6),(1.1,-7.7),(0,-7.9),(-1.1,-7.7),(-2.7,-6.6),(-3.5,-4.4),(-3.15,-1.4),(-3.05,1.4),(-2.0,3.5)]);clear(uv);put(0,uv*G(1-uv,.7*FP)*1.5,.42);put(2,strokes([([(s_*2.6,1.6),(s_*2.75,-1.2),(s_*1.7,-6.6)],.17) for s_ in(-1,1)]+[([(s_*3.0,-1.6),(s_*2.95,-4.2),(s_*2.1,-6.7)],.13) for s_ in(-1,1)]+[([(s_*1.9,-3.4),(s_*1.3,-5.2),(s_*.4,-7.2)],.14) for s_ in(-1,1)])*uv,.62)
    th=np.radians(-8);yy_=Y-.15;fx,fy=X*np.cos(th)-yy_*np.sin(th),X*np.sin(th)+yy_*np.cos(th);nk=poly([(-1.15,-1.8),(1.05,-1.8),(1.0,-3.3),(1.35,-4.3),(.6,-5.6),(-.1,-6.3),(-.8,-5.6),(-1.5,-4.3),(-1.12,-3.3)]);clear(nk);put(1,nk,.38);put(3,nk,.34);put(2,nk,.22)
    fo=np.hypot(fx/(1.98*(1+.055*np.clip(fy,-3,2))),(fy)/2.85)*2.3-2.3;sh=fill(fo-.20);clear(sh);put(2,sh,.50);put(1,sh,.35);F_=fill(fo+.0);clear(F_);put(1,F_,.17);put(3,F_,.24);put(1,F_*ss(-1.0,.0,fo),.30);put(2,F_*ss(.3,2.1,fx-.25*fy),.20)
    hr=F_*np.clip((fy-(2.05-.40*fx**2-.16*np.abs(fx)))*FP*.7+.5,0,1);clear(hr);put(2,hr,.72);put(1,hr,.62);put(3,hr,.5);put(3,strokes([([(.28,2.75),(.95*s_+.2,2.1),(1.75*s_,.9)],.10) for s_ in(-1,1)])*hr,1.)

    e=np.abs(G(M,.10*FP)-.5);from_edge=G(M,.42*FP);hem=((from_edge>.60)&(from_edge<.88)&(M>.99)&(Y<4.8)).astype(np.float32);hem=G(hem,.6);clear(hem*.96);put(3,hem,1.);re=((G(Rb,.42*FP)<.42)&(G(Rb,.42*FP)>.10)&(M>.9)&(Y<-14.2)).astype(np.float32);re=G(re,.6);clear(re*.95);put(3,re,1.);put(2,line(G(M,.6)*0+np.where(M>.5,1,-1)*9,.1)*0)
    ol=np.abs(np.gradient(G(M,.8))[0])+np.abs(np.gradient(G(M,.8))[1]);put(2,np.clip(ol*2.4,0,1),.85)

    def rose(x,y,r):
        m=fill(np.hypot(X-x,Y-y)-r*(1+.06*np.cos(5*np.arctan2(Y-y,X-x))));clear(m);put(1,m,.86);rad=np.hypot(X-x,Y-y);t=np.arctan2(Y-y,X-x);sp=np.abs(np.mod(rad/r*2.7+t/(2*np.pi)+.12*np.sin(3*t),1)-.5);put(2,m*fill((.13-sp)*-1.*r*.35-.0)*0+m*np.clip((sp-.36)*9,0,1),.62);put(1,m*ss(.25,.05,sp),-.55)
    def leaf(x,y,q,l):
        d=np.array([np.cos(q),np.sin(q)]);n=np.array([-d[1],d[0]]);p=np.array([x,y]);m=poly([p,p+d*l*.35+n*l*.24,p+d*l*.8+n*l*.12,p+d*l,p+d*l*.8-n*l*.12,p+d*l*.35-n*l*.24]);clear(m);put(0,m,.55);put(3,m,.85);put(2,strokes([([p,p+d*l*.95],.12)]),.8);put(2,m*.18)
    for s in(-1,1):
        for x,y,q,l in((17.6,-33.4,.4,4.6),(17.2,-31.,1.2,4.6),(14.4,-34.6,-2.9,3.6),(19.4,-28.0,1.7,4.2),(18.6,-25.8,2.4,3.6)): leaf(s*x,y,q if s>0 else np.pi-q,l)
        for x,y,r in((17.6,-34.6,2.5),(18.4,-29.8,2.0),(14.4,-36.6,1.8),(19.6,-25.4,1.35)): rose(s*x,y,r)

    out=1-N;ink*=N;put(3,line(ni(-.75),.95),1.);put(2,line(ni(-.22),.13)+line(ni(-1.30),.13),.9);put(1,line(ni(-1.75),.18),.8)
    e=np.maximum(np.abs(X)-(PW-2.6),np.abs(Y-(oy-PH))-(PH-2.6));put(3,line(e+.35,.55),1.);put(2,line(e-.03,.12),.85);put(2,line(e+1.05,.10),.7)
    for s in(-1,1):
        L=[]
        for c,r,t0,t1 in(((21.4,23.2),2.5,0.3,6.6),((16.6,24.6),1.6,2.6,8.2),((22.3,18.0),1.5,-2.4,3.2)): t=np.linspace(t0,t1,30);rr_=r*np.linspace(1,.22,30);L.append((np.stack([s*(c[0]+rr_*np.cos(t)),c[1]+rr_*np.sin(t)],1),.55))
        L+=[([(s*13.0,25.6),(s*17,26.2),(s*21,25.8)],.4),([(s*23.9,14.5),(s*24.0,19),(s*23.7,23)],.4)];m=strokes(L);put(3,m,1.);put(0,m,.12)
        for x,y,r in((19.2,20.6,.42),(23.2,20.9,.34),(14.2,23.9,.36)): put(1,fill(np.hypot(X-s*x,Y-y)-r),.85)
    im,d=new();d.text(((ox)*K,(oy+48.6)*K),'Ruega por nosotros',255,ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf',int(4.5*K)),anchor='mm');put(2,arr(im),.95)
    for s in(-1,1): put(3,strokes([([(s*19.0,-48.7),(s*21.2,-48.2),(s*23.2,-48.7)],.35)]),1.);put(1,fill(np.hypot(X-s*18.4,Y+48.6)-.32),.9)

    q=np.stack([xx/FP,yy/FP,0*xx],-1);reg=[(.09,-.05),(-.07,.06),(0,0),(.05,.10)];T=np.zeros_like(ink)
    for i in range(4):
        c=map_coordinates(ink[i],[yy+reg[i][1]*FP,xx+reg[i][0]*FP],order=1);an=np.radians((15,75,45,0)[i]);p=2*np.pi/.155;u_,v_=xx/FP*np.cos(an)+yy/FP*np.sin(an),-xx/FP*np.sin(an)+yy/FP*np.cos(an);sc=.5+.25*(np.cos(u_*p)+np.cos(v_*p))
        dot=np.clip((c-sc*.96)*4.5+.5,0,1);tint=ss(.02,.10,c)*ss(.97,.80,c);T[i]=(c*(1-tint*.42)+dot*tint*.42)*(1-.10*fbm(q*2.3+i*9,3)-.30*ss(.66,.80,fbm(q*6+i*5,2))*(c>.6))
    pap=np.array([.80,.725,.56])*(1+.05*(fbm(q*(9,2.5,1),3)-.5))[...,None];C=pap.copy()
    for i,cc in enumerate(([.055,.135,.36],[.62,.075,.065],[.050,.036,.030],[.50,.315,.085])): C*=(1-T[i][...,None]*(1-np.array(cc)))
    return C,T[3]
def back_art():
    from PIL import Image,ImageDraw,ImageFont
    K=BP*2;w,h=int(2*PW*K),int(2*PH*K);im=Image.new('L',(w,h),0);d=ImageDraw.Draw(im);f=lambda s,i=0:ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSerif-%s.ttf'%('Italic' if i else 'Regular'),int(s*K));c=w/2;y=15*K;d.text((c,y),'AVE MARÍA',255,f(4.4),anchor='mm');y+=8.*K
    for t in ('Dios te salve, María,','llena eres de gracia,','el Señor es contigo.','Bendita tú eres','entre todas las mujeres,','y bendito es el fruto','de tu vientre, Jesús.','','Santa María, Madre de Dios,','ruega por nosotros,','pecadores, ahora','y en la hora','de nuestra muerte. Amén.'): d.text((c,y),t,255,f(3.35,1),anchor='mm');y+=(4.7 if t else 2.6)*K
    d.line((c-7*K,y+2*K,c+7*K,y+2*K),fill=255,width=int(.18*K));d.line((c,y+5*K,c,y+11*K),fill=255,width=int(.5*K));d.line((c-2*K,y+7*K,c+2*K,y+7*K),fill=255,width=int(.5*K));m=3.4*K
    for g,wd in((0,.35),(.9,.12)): d.rectangle((m+g*K,m+g*K,w-m-g*K,h-m-g*K),outline=255,width=int(wd*K))
    T=np.asarray(im.resize((w//2,h//2),Image.BOX),np.float32)/255;yy,xx=np.mgrid[0:h//2,0:w//2].astype(np.float32)/BP;q=np.stack([xx,yy,0*xx+7],-1);C=np.array([.77,.69,.53])*(1+.06*(fbm(q*(8,3,1),3)-.5))[...,None];return C*(1-(T*(.88-.3*fbm(q*3,3)))[...,None]*(1-np.array([.06,.06,.12])))
def age(C,ppm,mirror):
    """render script"""
    from scipy.ndimage import map_coordinates
    w,h=int(2*W2*ppm),int(2*H2*ppm);xx,yy=np.meshgrid((np.arange(w)+.5)/ppm-W2,CY+H2-(np.arange(h)+.5)/ppm);x=-xx if mirror else xx;P=np.stack([x,yy],-1).astype(np.float32);d=paper_sdf(P);Q=P@np.array([[1,.010],[-.010,1]]);u=(Q[...,0]-.35+PW)*ppm-.5;v=(PY+PH-Q[...,1])*ppm-.5
    if mirror: u=2*PW*ppm-1-u
    out=np.stack([map_coordinates(C[...,i],[v,u],order=1,mode='nearest') for i in range(3)],-1);q=np.stack([x,yy,0*x+(50 if mirror else 0)],-1)
    sun=ss(-20,34,x+.35*(yy-CY))*.5;g=out.mean(-1,keepdims=True);out=out*(1-.26*sun[...,None])+.26*sun[...,None]*(g*.75+.17)*np.array([1.05,1.,.86]);out*=np.array([1.0,.965,.85])
    n=fbm(q*.16+4,4);dp=front(x,yy)+15+5*(n-.5);wet=ss(-1.5,2.5,dp);ring=np.exp(-((dp-.2)/.55)**2);out*=1-wet[...,None]*np.array([.16,.27,.46]);out*=1-ring[...,None]*np.array([.30,.40,.50])
    ed=ss(-2.4,.1,d+.8*(fbm(q*1.1,3)-.5));out*=1-ed[...,None]*np.array([.12,.19,.32]);fox=ss(.70,.84,fbm(q*.9+31,3))*ss(.42,.66,fbm(q*.07+3,2))*.8;out*=1-fox[...,None]*np.array([.15,.3,.5])
    for s,wd in((DE(x,yy),.16),(CR(x,yy),.10)):
        j=s+.30*(fbm(q*2.6,3)-.5);ww=wd*(.35+1.5*fbm(q*1.3+3,3)**1.5*1.6);k=np.clip(np.exp(-(j/ww)**2)*(.45+.9*fbm(q*.8+1,2))+.45*np.exp(-(j/(wd*4))**2)*ss(.55,.68,fbm(q*5,3)),0,1);out=out*(1-k[...,None]*.85)+k[...,None]*.85*np.array([.74,.68,.55])
    return out
def film_maps():
    """render script"""
    from PIL import Image
    from scipy.ndimage import gaussian_filter as G
    r=np.random.default_rng(6);w,h=int(2*W2*SP),int(2*H2*SP);res=[]
    for side in(0,1):
        xx,yy=np.meshgrid((np.arange(w)+.5)/SP-W2,CY+H2-(np.arange(h)+.5)/SP);x=xx if side==0 else -xx;P=np.stack([x,yy],-1).astype(np.float32);q=np.stack([x,yy,0*x+side*70],-1);sc=np.zeros((h,w),np.float32);wide=np.zeros_like(sc)
        def scratch(cx,cy,a,l,b,wd,s,T):
            R_=l*1.05+1;i0,i1=int(max(0,(cx-R_+W2)*SP)),int(min(w,(cx+R_+W2)*SP));j0,j1=int(max(0,(CY+H2-cy-R_)*SP)),int(min(h,(CY+H2-cy+R_)*SP))
            if i1<=i0 or j1<=j0:return
            dx,dy=xx[j0:j1,i0:i1]-cx,yy[j0:j1,i0:i1]-cy;al=dx*np.cos(a)+dy*np.sin(a);pe=-dx*np.sin(a)+dy*np.cos(a)+b*al*al;T[j0:j1,i0:i1]=np.maximum(T[j0:j1,i0:i1],np.exp(-(pe/wd)**2)*ss(l,l*.55,np.abs(al))*s)
        for _ in range(420): scratch(r.uniform(-31,31),r.uniform(CY-50,CY+50),r.normal(.5,.7),r.gamma(1.6,2.6),r.uniform(-.012,.012),r.uniform(.022,.040),r.uniform(.12,.65)**1.3,sc)
        for _ in range(26): scratch(r.uniform(-28,28),r.uniform(CY-48,CY+46),r.uniform(0,3.1),r.uniform(6,26),r.uniform(-.006,.006),r.uniform(.035,.07),r.uniform(.5,1.),wide)
        for _ in range(9):
            cx,cy,a=r.uniform(-24,24),r.uniform(CY-44,CY+44),r.uniform(0,3.1)
            for k in range(14): scratch(cx+r.normal(0,1.8),cy+r.normal(0,1.8),a+r.normal(0,.06),r.uniform(1.5,6),0,.026,r.uniform(.2,.6),sc)

        fp=np.zeros_like(sc)
        for cx,cy,a,s in((14,CY-22,.5,1.),(-15,CY-33,-.4,.8),(20,CY+22,.3,.7),(-6,CY+12,-1.,.45)):
            dx,dy=xx-cx,yy-cy;u,v=dx*np.cos(a)+dy*np.sin(a),-dx*np.sin(a)+dy*np.cos(a);m=ss(1.,.55,np.hypot(u/7.2,v/9.6)+.35*(fbm(q*.5+cx,3)-.5));ph=np.hypot(u*1.0,(v+3.5)*.72+.05*u*u)+1.0*(fbm(q*.22+cx,2)-.5);fp=np.maximum(fp,m*s*(.35+.65*ss(.35,.65,.5+.5*np.sin(ph*2*np.pi/.52)))*(.35+.8*fbm(q*1.2,3)))
        s1,s2=DE(x,yy),CR(x,yy);jit=.35*(fbm(q*2.1+8,3)-.5);st=.85*np.exp(-((s1+jit)/.34)**2)+.38*np.exp(-((s1+jit)/1.2)**2)*fbm(q*3,3)+.42*np.exp(-((s2+jit)/.22)**2)*ss(.35,.6,fbm(q*.6+2,2));d=paper_sdf(P)
        op=front(x,yy)+13.5+1.6*np.sin(yy*.45)+1.2*np.sin(x*.7);sil=ss(-3.2,-.2,op)*ss(.9,-.1,op)*ss(.45,.62,fbm(q*1.5,4))*.42+.5*np.exp(-((op)/.16)**2)
        grime=ss(.9,.0,np.abs(d-.25))*ss(.42,.72,fbm(q*.8+6,3));edge=ss(-.9,-.05,film_sdf(P));haze=np.clip(.022+.05*ss(.4,.8,fbm(q*.35,3))+.34*sc+.75*wide+st+sil+.18*edge+.10*fp*0,0,.92);ro=.075+.10*fbm(q*.4+5,3)+.30*sc+.30*wide+.45*np.clip(st,0,1)+.25*fp+.25*edge+.2*sil
        ht=-.0045*sc-.013*wide+.012*(vnoise(q*.55)-.5)+.0030*(vnoise(q*1.9+7)-.5)-.022*np.exp(-((s1+jit)/.25)**2)+.004*(fbm(q*(2.5,2.5,1)+3,3)-.5)*np.clip(st,0,1)*6
        n='fb'[side];Image.fromarray((np.stack([ro.clip(.03,1),haze,np.clip(grime*.55+.5*ss(-6,1,op)*ss(.4,.7,fbm(q*.7+1,3))*ss(-.5,.8,d+1.2),0,1)],-1)*255).astype(np.uint8)).save(TMP+f'/film_{n}.jpg',quality=88,subsampling=0);Image.fromarray(nmap(ht,SP)).save(TMP+f'/film_n{n}.jpg',quality=90,subsampling=0)

def rope(path,r=.60,pitch=3.4,ply=3):
    """render script"""
    p=np.asarray(path,float);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))];m=max(8,int(s[-1]/.30));t=np.linspace(0,s[-1],m);p=np.stack([np.interp(t,s,p[:,i]) for i in range(3)],1)
    for _ in range(3): p[1:-1]=(p[:-2]+2*p[1:-1]+p[2:])/4
    T=unit(np.gradient(p,axis=0));n=np.array([.3,1,.2]);A=[]
    for q in T: n=unit(n-q*(n@q));A.append(n)
    A=np.array(A);B=np.cross(T,A);out=[]
    for k in range(ply):
        a=2*np.pi*(t/pitch+k/ply);c=p+(A*np.cos(a)[:,None]+B*np.sin(a)[:,None])*r*.52;V,F,U=tube(c,r*.56*(1+.10*np.sin(t*2.1+k*2)),seg=7);out.append((V,F,U,0))
    return out
def fuzz(path,n,rng,l=1.3):
    p=np.asarray(path,float);o=[]
    for _ in range(n):
        i=rng.integers(1,len(p)-1);d=unit(rng.normal(size=3));a=p[i]+d*.45;b=a+unit(d+unit(rng.normal(size=3))*.9)*rng.uniform(.3,l);c=(a+b)/2+rng.normal(0,.15,3);V,F,U=tube([a,c,b],.016,seg=3,cap=False);o.append((V,F,U,0))
    return o
L_=112.
def knot(c,s=1.25):
    t=np.linspace(.35,2*np.pi+.0,70);return np.stack([s*(np.sin(t)+2*np.sin(2*t))*.62,s*np.sin(3*t)*.75,s*(np.cos(t)-2*np.cos(2*t))*.62],1)+c
def cord_hang(rng):
    t=np.linspace(0,1,60)[:,None];a=np.linspace(-np.pi/2+.35,1.5*np.pi-.35,60);loop=np.stack([5.2*np.cos(a),.5*np.sin(a*2),5.2*np.sin(a)-5.2],1);top=np.array([0,0,-13.2]);R=[]
    def strand(sx,yh): z=-15.+(-L_+15.)*t[:,0];b=np.sin(np.pi*t[:,0])**.8;return np.stack([sx*(1.0*(1-t[:,0])+3.0*b+.5*np.sin(t[:,0]*9+sx)),yh*ss(.80,1.,t[:,0])+.6*np.sin(t[:,0]*7)*b*sx,z],1)
    A,B=strand(-1,-1.0),strand(1,1.0);thr=np.stack([0*np.linspace(0,1,9),np.cos(np.linspace(np.pi,0,9))*1.0,-L_-.15-np.sin(np.linspace(0,np.pi,9))*.45],1);path=np.concatenate([A,thr,B[::-1]]);l2=np.concatenate([[(-.7,0,-14.6)],loop+(0,0,-1.),[(.7,0,-14.6)]])
    k=knot(top);tail=np.array([top+(1.2,-.6,-.8),top+(3.1,-1.4,-3.4),top+(3.4,-1.7,-8.)]);P=rope(path)+rope(l2)+rope(k)+rope(tail);return join(P+fuzz(path,150,rng)+fuzz(k,30,rng)+[f for _ in range(9) for f in fuzz(np.array([tail[-1]]*3)+rng.normal(0,.2,(3,3)),1,rng,2.6)])
TILT=np.radians(13)
def cord_fall(rng):
    """render script"""
    n=126;st=2.;hz=-(CY-H2)*np.cos(TILT);hy=-(CY-H2)*np.sin(TILT);up=np.array([0,np.sin(TILT),np.cos(TILT)]);fr=np.array([0,-np.cos(TILT),np.sin(TILT)]);h0=np.array([0,hy,hz]);pin=[h0+fr*(-1.2)+up*(-2.0),h0+fr*.1+up*-1.9,h0+fr*1.25+up*(0.),h0+fr*1.2+up*2.4,h0+fr*(-.2)+up*4.2,h0+fr*(-1.4)+up*2.4]
    X=np.zeros((n,3));k=len(pin);X[:k]=pin;m=n-k;q=np.linspace(0,1,m+2)[1:-1];b=pin[-1];X[k:]=b+np.stack([24*np.sin(2*np.pi*q)+22*np.sin(np.pi*q),6+20*np.sin(np.pi*q),-60*np.sin(np.pi*q)],1);V=np.zeros_like(X);H=1/1500;ii=np.arange(n);jj=(ii+1)%n
    I,J=np.nonzero(np.triu(np.minimum((jj[:,None]-jj[None])%n,(jj[None]-jj[:,None])%n)>3,1))
    for s in range(3600):
        V[:,2]-=9810*H;V*=1-(3 if s<1800 else 16)*H;X0=X.copy();X=X+V*H
        for _ in range(10):
            for o in(0,1):
                a,b=ii[o::2],jj[o::2];d=X[b]-X[a];l=np.linalg.norm(d,axis=1)+1e-9;c=((l-st)/l*.5)[:,None]*d;X[a]+=c;X[b]-=c
            d=np.roll(X,-3,0)-X;l=np.linalg.norm(d,axis=1)+1e-9;c=(np.minimum(l-5.0,0)/l*.25)[:,None]*d;X+=c;X-=np.roll(c,3,0)
            d=X[I]-X[J];l2=(d*d).sum(1);h=l2<1.25**2
            if h.any(): l=np.sqrt(l2[h])+1e-9;c=((1.25-l)/l*.4)[:,None]*d[h];np.add.at(X,I[h],c);np.add.at(X,J[h],-c)
            u=(X-(0,0,0))@fr;v=X@up;h=(u>-1.1)&(v<101)&(np.abs(X[:,0])<32);h[:k]=False;X[h]-=((u[h]+1.1)[:,None])*fr;g=X[:,2]<.62;X[g,2]=.62;X[g,:2]=X0[g,:2]+(X[g,:2]-X0[g,:2])*.25;X[:k]=pin
        V=(X-X0)/H;V*=np.minimum(1,1500/np.maximum(np.linalg.norm(V,axis=1,keepdims=True),1e-9))
    p=np.concatenate([X,X[:1]]);print('绳',X.min(0).round(1),X.max(0).round(1));return join(rope(p)+fuzz(p,150,rng))
def putty(rng):
    """render script"""
    n,m=72,34;V=[];th=np.linspace(0,np.pi/2,m);a=np.linspace(0,2*np.pi,n,endpoint=False);T,A=np.meshgrid(th,a,indexing='ij');d=np.stack([np.sin(T)*np.cos(A),np.sin(T)*np.sin(A),np.cos(T)],-1);k=1+.34*(fbm(d*1.6+5,3)-.5)+.07*(fbm(d*6,3)-.5)
    for c,s in(((.55,-.5,.62),.30),((-.5,-.6,.6),.26),((.1,.75,.62),.28)): k-=s*np.exp(-(np.linalg.norm(d-unit(np.array(c)),axis=-1)/.38)**2)
    P=d*k[...,None]*(9.5,5.4,6.2);P[...,0]+=2;P[...,1]+=.5;P[-1,:,2]=0;P[:,:,2]=np.maximum(P[:,:,2],0);V=P.reshape(-1,3);F=[];U=[]
    for i in range(m-1):
        for j in range(n): q=(j+1)%n;F.append((i*n+j,(i+1)*n+j,(i+1)*n+q,i*n+q));U+=[(0,0)]*4
    return join([(V,F,U,0)])
def prep():
    from PIL import Image
    os.makedirs(TMP,exist_ok=True);sv=lambda a,n,q:Image.fromarray((srgb(a)*255+.5).astype(np.uint8)).save(TMP+'/'+n,quality=q,subsampling=0)
    want=lambda k:k in sys.argv or not {'art','film','mesh'}&set(sys.argv)
    if want('art'): C,gold=art();sv(age(C,FP,False),'front.jpg',90);g=age(np.repeat(gold[...,None],3,-1),FP,False)[...,0];Image.fromarray((np.clip(g*1.25,0,1)*255).astype(np.uint8)).save(TMP+'/gold.jpg',quality=80);sv(age(back_art(),BP,True),'back.jpg',88)
    if want('film'): film_maps()
    if not want('mesh'): return
    rng=np.random.default_rng(3);fb=(-W2,CY-H2,W2,CY+H2);D={};tw=lambda M:(M[0]@np.array([[1,0,0],[0,0,1.],[0,-1,0]]),*M[1:]);one=lambda s:tw(join([s]))
    D['paper_front']=one(sheet(paper_sdf,.62,lambda P:0*P[:,0]+.13,uvF,fb,False,lambda P:0*P[:,0]-.13));D['paper_back']=one(sheet(paper_sdf,.62,lambda P:0*P[:,0]-.13,uvB,fb,True))
    D['film_front']=one(sheet(film_sdf,.5,lambda P:film_off(P,1),uvF,fb,False,lambda P:film_off(P,1)-.10));D['film_back']=one(sheet(film_sdf,.5,lambda P:film_off(P,-1),uvB,fb,True,lambda P:film_off(P,-1)+.10))
    D['cord']=cord_hang(rng);D['cord_fall']=cord_fall(rng);D['putty']=putty(rng);np.savez(NPZ,**pack(D));print({k:len(v[1]) for k,v in D.items()})

def build():
    import bpy,subprocess
    if not os.path.exists(NPZ): subprocess.run(['python3',os.path.abspath(__file__),'prep'],check=True)
    bpy.ops.wm.read_factory_settings(use_empty=True);Z=np.load(NPZ);U=lambda t:TMP+'/'+t
    p=NT('圣卡_卡纸正');g=p.img(U('gold.jpg'),True).outputs[0];p.l(p.img(U('front.jpg')).outputs[0],p.b.inputs['Base Color']);p.set(Metallic=p.math('MULTIPLY',g,.55),Roughness=p.math('SUBTRACT',.62,p.math('MULTIPLY',g,.26)),IOR=1.45)
    q=NT('圣卡_卡纸反');q.l(q.img(U('back.jpg')).outputs[0],q.b.inputs['Base Color']);q.set(Roughness=.68)
    def film(n,k):
        f=NT(n);uv=None;s=f.n('SeparateColor');f.l(f.img(U(f'film_{k}.jpg'),True).outputs[0],s.inputs[0]);nm=f.normal(U(f'film_n{k}.jpg'),1.)
        f.set(Base_Color=(.97,.97,.95,1),Metallic=1.,Roughness=s.outputs[0],Normal=nm);t=f.n('BsdfTransparent');mc=f.n('Mix',data_type='RGBA');mc.inputs[6].default_value=(.975,.955,.875,1);mc.inputs[7].default_value=(.40,.31,.19,1);f.l(s.outputs[2],mc.inputs[0]);f.l(mc.outputs[2],t.inputs[0])
        h=f.n('BsdfPrincipled');h.inputs['Base Color'].default_value=(.74,.70,.60,1);h.inputs['Roughness'].default_value=.55;fr=f.n('Fresnel');fr.inputs[0].default_value=1.5;f.l(nm,fr.inputs['Normal'])
        a=f.n('MixShader');f.l(s.outputs[1],a.inputs[0]);f.l(t.outputs[0],a.inputs[1]);f.l(h.outputs[0],a.inputs[2]);b=f.n('MixShader');f.l(fr.outputs[0],b.inputs[0]);f.l(a.outputs[0],b.inputs[1]);f.l(f.b.outputs[0],b.inputs[2]);f.l(b.outputs[0],f.out.inputs[0]);return f.m
    c=NT('圣卡_棉绳');o=c.n('TexCoord').outputs['Object'];x=c.n('TexNoise');x.inputs['Scale'].default_value=260;x.inputs['Detail'].default_value=5;c.l(o,x.inputs['Vector']);r=c.n('ValToRGB');r.color_ramp.elements[0].position=.35;r.color_ramp.elements[0].color=(.050,.016,.016,1);r.color_ramp.elements[1].position=.68;r.color_ramp.elements[1].color=(.215,.060,.050,1);c.l(x.outputs[0],r.inputs[0]);w=c.n('TexNoise');w.inputs['Scale'].default_value=5200;c.l(o,w.inputs['Vector']);bp=c.n('Bump');bp.inputs['Strength'].default_value=.5;bp.inputs['Distance'].default_value=.0001;c.l(w.outputs[0],bp.inputs['Height']);c.set(Base_Color=r.outputs[0],Roughness=.88,Sheen_Weight=.35,Sheen_Roughness=.5,Normal=bp.outputs[0])
    y=NT('圣卡_胶泥');o=y.n('TexCoord').outputs['Object'];x=y.n('TexNoise');x.inputs['Scale'].default_value=420;x.inputs['Detail'].default_value=6;y.l(o,x.inputs['Vector']);r=y.n('ValToRGB');r.color_ramp.elements[0].position=.36;r.color_ramp.elements[0].color=(.17,.155,.13,1);r.color_ramp.elements[1].position=.56;r.color_ramp.elements[1].color=(.42,.41,.37,1);y.l(x.outputs[0],r.inputs[0]);bp=y.n('Bump');bp.inputs['Strength'].default_value=.4;bp.inputs['Distance'].default_value=.0004;y.l(x.outputs[0],bp.inputs['Height']);y.set(Base_Color=r.outputs[0],Roughness=.58,Subsurface_Weight=.1,Subsurface_Scale=.002,Normal=bp.outputs[0])
    mt={'paper_front':p.m,'paper_back':q.m,'film_front':film('圣卡_塑封膜正','f'),'film_back':film('圣卡_塑封膜反','b'),'cord':c.m,'cord_fall':c.m,'putty':y.m};ME={k:b_mesh(Z,k,[m],me_name='holy_card_'+k) for k,m in mt.items()}
    def col(n): k=bpy.data.collections.new(n);bpy.context.scene.collection.children.link(k);e=bpy.data.objects.new(n,None);e.empty_display_size=.01;k.objects.link(e);return k,e
    def ob(k,n,me,par): o=bpy.data.objects.new(n,me);k.objects.link(o);o.parent=par;return o
    S=('paper_front','paper_back','film_front','film_back')
    k,R=col('holy_card');ob(k,'holy_card_cord',ME['cord'],R);t=ob(k,'holy_card_turn',None,R);t.empty_display_size=.01;t.location=(0,0,-L_*.001)
    for n in S: ob(k,'holy_card_'+n,ME[n],t)
    k,R=col('holy_card_stand');t=ob(k,'holy_card_stand_tilt',None,R);t.empty_display_size=.01;t.rotation_euler=(-TILT,0,0)
    for n in S: o=ob(k,'holy_card_stand_'+n,ME[n],t);o.location=(0,0,-(CY-H2)*.001+.0004)
    ob(k,'holy_card_stand_cord',ME['cord_fall'],R);ob(k,'holy_card_stand_putty',ME['putty'],R)
    b_save(os.path.join(HERE,'..','holy_card.blend'));l=os.path.join(HERE,'..','holy_card_stand.blend')
    if not os.path.lexists(l): os.symlink('holy_card.blend',l)
if 'prep' in sys.argv: prep()
elif 'lib' in sys.argv: pass
elif __name__=='__main__' or 'bpy' in sys.modules: build()
