"""render script"""
import os,sys,math
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.abspath(HERE+'/../../..')
W_=os.environ.get('KEYWORK','/tmp/claude-0/s/585939827411/scratchpad/c/key/'); PAPER=os.environ.get('PAPER006','/tmp/claude-0/s/585939827411/scratchpad/c/20-05/dl/Paper006/Paper006_2K-JPG_')
OUT=ROOT+'/cluster/sets/key_slip_s20.blend'
try: import bpy
except ImportError: bpy=None

def rot(ax,a):
    c,s=math.cos(a),math.sin(a); return np.array({'x':[[1,0,0],[0,c,-s],[0,s,c]],'y':[[c,0,s],[0,1,0],[-s,0,c]],'z':[[c,-s,0],[s,c,0],[0,0,1]]}[ax],float)
KROLL=rot('x',math.radians(6.75))@rot('y',math.radians(2.75)); KZ=3.59
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
def smax(a,b,k): return -smin(-a,-b,k)
def rbox(q,h,r):
    d=[np.abs(a)-(b-r) for a,b in zip(q,h)]; o=np.sqrt(sum(np.maximum(a,0)**2 for a in d)); m=d[0]
    for a in d[1:]: m=np.maximum(m,a)
    return o+np.minimum(m,0)-r
def lump(x,y,z,s,seed):
    v=0
    for i in range(5):
        r=np.random.default_rng(seed*31+i); k=r.normal(size=3); k*=s*(.6+.25*i)/np.linalg.norm(k); v=v+np.sin(k[0]*x+k[1]*y+k[2]*z+r.uniform(0,6.28))
    return v/3.2
def ksdf(P,fine=True):
    x,y,z=[np.asarray(P[...,i],float) for i in range(3)]

    bx=x+20.6; by=y-.12; a,b=8.25+.12*np.tanh(by/2.5),10.1; k=np.sqrt((bx/a)**2+(by/b)**2)+1e-9; g=np.sqrt((bx/a**2)**2+(by/b**2)**2)+1e-9; d2=(k-1)*k/g
    far=np.clip((-bx-4.5)/4,0,1)*np.exp(-(by/3.6)**2); wd=1.80-.36*far; th=1.45-.26*far-.10*np.clip(np.abs(by)/10,0,1)
    d2=d2-.18*far; bow=rbox((d2,z),(wd,th),1.05)
    rad=np.sqrt(y*y+z*z)
    sh=rbox((x-9,rad),(20.2,2.52-.011*np.clip(x,-10,30)),.6)
    c1=rbox((x+9.0,rad),(1.25,4.0),.75); c2=rbox((x+6.35,rad),(.62,3.35),.55); c3=rbox((x+11.0,rad),(1.0,2.95),.7)
    tip=rbox((x-29.2,rad),(1.0,1.55),.55)
    d=smin(sh,tip,.35); d=smin(d,c2,.35); d=smin(d,c1,.4); d=smin(d,c3,.6); d=smin(bow,d,1.25)

    bt=1.32+.045*(y+2); bit=rbox((x-21.6,y+6.6,z),(4.9,6.1,np.maximum(bt,.8)),.28)
    def cut(cx,cy,hx,hy,r=.18): return rbox((x-cx,y-cy),(hx,hy),r)
    for c in(cut(19.35,-12.6,.72,3.1),cut(22.9,-12.7,.62,4.3),cut(26.6,-8.2,1.15,.75),cut(16.6,-5.3,1.0,.68)): bit=smax(bit,-c,.14)
    bit=smax(bit,-(np.sqrt((y+5.3)**2+(np.abs(z)-1.45)**2)-.42),.12)
    d=smin(d,bit,.42)
    if fine:
        d=d+.045*lump(x,y,z,.55,3)+.018*lump(x,y,z,1.9,5)
        d=d-.07*np.exp(-(z/.16)**2)*np.clip((-x-10)/2,0,1)*(1-far)*(.5+.5*lump(x,y,z,.7,9))
        r=np.random.default_rng(11)
        for i in range(34):
            t=r.uniform(0,6.28); s=r.choice(3); c=(-20.6+10.1*math.cos(t),12*math.sin(t),r.choice((-1.4,1.4))) if s==0 else (r.uniform(17,26.5),-r.uniform(9,12.8),r.choice((-1,1))) if s==1 else (r.uniform(-9,28),2.6*math.cos(t),2.6*math.sin(t))
            v=r.normal(size=3); v/=np.linalg.norm(v); X,Y,Z=x-c[0],y-c[1],z-c[2]; u=X*v[0]+Y*v[1]+Z*v[2]; rr=np.sqrt(np.maximum(X*X+Y*Y+Z*Z-u*u*.93,0)); d=np.maximum(d,-(rr-r.uniform(.10,.24)))
    return d
def kworld(P,fine=False): return ksdf((np.asarray(P)-[0,0,KZ])@KROLL,fine)

def prep():
    from PIL import Image,ImageDraw,ImageFont
    from scipy import ndimage as nd
    from scipy.spatial import Delaunay,cKDTree
    from scipy.interpolate import RectBivariateSpline,splprep,splev
    from scipy.optimize import minimize
    from matplotlib.path import Path
    Fd=ROOT+'/cluster/fonts/'; only=sys.argv[1:] or ['slip','fold','tag','ropes']
    G=lambda a,s:nd.gaussian_filter(a,s,mode='nearest'); ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
    def noise(shape,cell,seed,oct=1,aniso=(1,1)):
        r=np.random.default_rng(seed); out=0; amp=1; tot=0
        for o in range(oct):
            c=max(1.,cell/2**o); s=(int(shape[0]/(c*aniso[0]))+3,int(shape[1]/(c*aniso[1]))+3); im=Image.fromarray(r.random(s).astype('float32')).resize((shape[1],shape[0]),Image.BICUBIC); out=out+amp*np.asarray(im); tot+=amp; amp*=.55
        return (out/tot).astype('float32')
    def nn(*a,**k): v=noise(*a,**k); v=v-v.mean(); return v/(v.std()+1e-9)
    def fibres(shape,n,seed,L=(30,140),w=1):
        r=np.random.default_rng(seed); im=Image.new('L',(shape[1],shape[0]),0); d=ImageDraw.Draw(im)
        for i in range(n):
            x,y=r.uniform(0,shape[1]),r.uniform(0,shape[0]); a=r.uniform(0,6.28); c=r.normal()*.10; k=int(r.uniform(*L)/7); p=[(x,y)]
            for j in range(k): x+=7*math.cos(a); y+=7*math.sin(a); a+=c+r.normal()*.12; p.append((x,y))
            if len(p)>1: d.line(p,fill=int(r.uniform(60,255)),width=w)
        return np.asarray(im,'float32')/255
    def thin(m):
        m=np.pad(m.astype('uint8'),1)
        while 1:
            ch=0
            for st in(0,1):
                p=[np.roll(m,s,(0,1)) for s in((1,0),(1,-1),(0,-1),(-1,-1),(-1,0),(-1,1),(0,1),(1,1))]; B=sum(p); A=sum(((p[i]==0)&(p[(i+1)%8]==1)).astype('uint8') for i in range(8))
                c=(p[0]*p[2]*p[4]==0)&(p[2]*p[4]*p[6]==0) if st==0 else (p[0]*p[2]*p[6]==0)&(p[0]*p[4]*p[6]==0); k=(m==1)&(B>=2)&(B<=6)&(A==1)&c; ch+=k.sum(); m[k]=0
            if not ch: return m[1:-1,1:-1]
    class Pen:
        """render script"""
        def __init__(s,shape,k,seed): s.a=np.zeros(shape,'float32'); s.k=k; s.r=np.random.default_rng(seed); s.press=np.zeros(shape,'float32')
        def put(s,m,cx,cy,pres=None):
            h,w=m.shape; x0,y0=int(cx*s.k-w/2),int(cy*s.k-h/2); X0,Y0=max(0,x0),max(0,y0); X1,Y1=min(s.a.shape[1],x0+w),min(s.a.shape[0],y0+h)
            if X1<=X0 or Y1<=Y0: return
            c=(slice(Y0-y0,Y1-y0),slice(X0-x0,X1-x0)); t=(slice(Y0,Y1),slice(X0,X1)); s.a[t]=np.maximum(s.a[t],m[c]) if pres is None else 1-(1-s.a[t])*(1-m[c]*.96); s.press[t]=np.maximum(s.press[t],(m if pres is None else pres)[c])
        def mask(s,ch,font,mm,jit=1.):
            E=int(mm*s.k*2); f=ImageFont.truetype(Fd+font,E); im=Image.new('L',(int(E*1.7),int(E*1.7)),0); ImageDraw.Draw(im).text((E*.85,E*.85),ch,font=f,fill=255,anchor='mm'); a=np.asarray(im,'float32')/255; n=a.shape[0]
            yy,xx=np.mgrid[:n,:n].astype('float32'); q=s.r; c=n/2; th=math.radians(q.normal()*2.0*jit); sx,sy=1+q.normal()*.045*jit,1+q.normal()*.045*jit; sk=q.normal()*.045*jit; X,Y=(xx-c)/sx,(yy-c)/sy; X,Y=X*math.cos(th)+Y*math.sin(th)+sk*Y,Y*math.cos(th)-X*math.sin(th)
            sd=int(q.integers(1e6)); X=X+c+(noise((n,n),E*.42,sd)-.5)*E*.085*jit; Y=Y+c+(noise((n,n),E*.42,sd+1)-.5)*E*.085*jit
            return nd.map_coordinates(a,[Y,X],order=1),E
        def pen(s,ch,cx,cy,mm,w=.42,font='ZhiMangXing-Regular.ttf',jit=1.,skip=.0):
            m,E=s.mask(ch,font,mm,jit); m=m>.5; dt=nd.distance_transform_edt(m); sk=thin(m)>0; R=dt[sk].max() if sk.any() else 1; d,ix=nd.distance_transform_edt(~sk,return_indices=True); pr=G(np.where(sk,dt,0),3)/np.maximum(G(sk.astype('float32'),3),1e-3); pr=pr/R; p=pr[ix[0],ix[1]]
            wpx=w*s.k*2/2*(.52+.62*np.clip(p,0,1)); tr=noise(m.shape,30,int(s.r.integers(1e6)),3); cov=np.clip(wpx*(.92+.2*tr)-d+.7,0,1); den=(.62+.38*ss(.1,.75,p))*(.86+.28*tr)
            ctr=np.exp(-(d/(wpx*.35+.1))**2)*ss(.52,.62,noise(m.shape,60,int(s.r.integers(1e6)),2)); cov=cov*np.clip(den*(1-.35*ctr),0,1); cov=cov*(1-skip*ss(.55,.7,tr))
            s.put(nd.zoom(cov.astype('float32'),.5,order=1),cx,cy,nd.zoom((np.clip(wpx-d+1,0,1)*p).astype('float32'),.5,order=1))
        def brush(s,ch,cx,cy,mm,font='MaShanZheng-Regular.ttf',jit=1.,bold=0.):
            m,E=s.mask(ch,font,mm,jit); r=s.r; fr=noise(m.shape,5,int(r.integers(1e6)),2)-.5; lo=noise(m.shape,E*.3,int(r.integers(1e6)),2); e=G(m,1.6)+fr*.36; cov=ss(.44-bold,.60-bold,e)
            dt=nd.distance_transform_edt(m>.5); edge=np.exp(-dt/3.2); th=G(dt,E*.02)/(E*.035); dry=ss(.50,.66,noise(m.shape,6.5,int(r.integers(1e6)),2)+.10*(lo-.5))*ss(.54,.74,lo)
            den=np.clip(.88+.08*np.clip(th,0,1.6)+.10*edge+.24*(lo-.5),0,1)*(1-.36*dry); s.put(nd.zoom((cov*den).astype('float32'),.5,order=1),cx,cy,nd.zoom(cov.astype('float32'),.5,order=1))
        def curve(s,P,w):
            """render script"""
            k=s.k; x0=min(p[0] for p in P)-3; y0=min(p[1] for p in P)-3; x1=max(p[0] for p in P)+3; y1=max(p[1] for p in P)+3; n=(int((y1-y0)*k),int((x1-x0)*k)); tck,_=splprep(np.array(P,float).T,k=min(3,len(P)-1),s=0); t=np.linspace(0,1,260); x,y=splev(t,tck); wd=np.interp(t,np.linspace(0,1,len(w)),w); a=np.zeros(n,'float32'); yy,xx=np.mgrid[:n[0],:n[1]]
            for X,Y,q in zip(x,y,wd): a=np.maximum(a,np.clip(q*k/2-np.hypot(xx-(X-x0)*k,yy-(Y-y0)*k)+.5,0,1))
            fr=noise(n,3,5,2)-.5; c=ss(.4,.62,G(a,1.)+fr*.4)*(.80+.25*noise(n,30,6)); s.put(c.astype('float32'),(x0+x1)/2,(y0+y1)/2)
    def text(shape,k,items,font):
        """render script"""
        im=Image.new('L',(shape[1],shape[0]),0); d=ImageDraw.Draw(im)
        for t,x,y,mm,sp in items:
            f=ImageFont.truetype(Fd+font,int(mm*k)); n=len(t)
            for i,c in enumerate(t): d.text(((x+(i-(n-1)/2)*sp)*k,y*k),c,font=f,fill=255,anchor='mm')
        return np.asarray(im,'float32')/255
    lin=lambda c:np.asarray(c,'float32')
    def ink(img,a,col): a=np.clip(a,0,1)[...,None]; return img*(1-a+a*lin(col))
    def save(name,rgb,q=90,w=None):
        im=Image.fromarray((np.clip(rgb,0,1)*255+np.random.default_rng(1).random(rgb.shape)*.99).clip(0,255).astype('uint8'))
        if w: im=im.resize((w,round(im.size[1]*w/im.size[0])),Image.LANCZOS)
        im.save(W_+name,quality=q,subsampling=0)
    def sheet(name,outline,holes,step,hf,th,wmm,hmm):
        """render script"""
        def ring(p):
            q=np.vstack([p,p[:1]]); s=np.r_[0,np.cumsum(np.hypot(*np.diff(q,axis=0).T))]; n=max(8,int(s[-1]/(step*.55))); t=np.linspace(0,s[-1],n,endpoint=False); return np.stack([np.interp(t,s,q[:,i]) for i in(0,1)],1)
        O=ring(outline); H=[ring(h) for h in holes]; x=np.arange(-wmm/2,wmm/2+step,step); y=np.arange(-hmm/2,hmm/2+step,step); g=np.stack(np.meshgrid(x,y),-1).reshape(-1,2); B=np.vstack([O]+H)
        def inside(q):
            k=Path(O).contains_points(q)
            for h in H: k&=~Path(h).contains_points(q)
            return k
        g=g[inside(g)]; g=g[cKDTree(B).query(g)[0]>step*.45]; P=np.vstack([B,g]); T=Delaunay(P).simplices; T=T[inside(P[T].mean(1))]
        a=P[T]; ar=(a[:,1,0]-a[:,0,0])*(a[:,2,1]-a[:,0,1])-(a[:,1,1]-a[:,0,1])*(a[:,2,0]-a[:,0,0]); T[ar<0]=T[ar<0][:,::-1]; T=T[np.abs(ar)>1e-7]
        X,Y,Z=hf(P[:,0],P[:,1]); V=np.stack([X,Y,Z],1); n=np.zeros_like(V); fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); [np.add.at(n,T[:,i],fn) for i in range(3)]; n/=np.linalg.norm(n,axis=1)[:,None]+1e-12
        N=len(P); VV=np.vstack([V+n*th/2,V-n*th/2]); side=[]; o=0
        for r_ in [O]+H:
            m=len(r_); i=np.arange(m); j=(i+1)%m; A=((r_[:,0]*np.roll(r_[:,1],-1)-np.roll(r_[:,0],-1)*r_[:,1]).sum()); cc=(A>0)==(o==0); a,b=(o+i,o+j) if cc else (o+j,o+i); side+= [np.stack([a+N,b+N,b],1),np.stack([a+N,b,a],1)]; o+=m
        F=np.vstack([T,T[:,::-1]+N]+side); mi=np.r_[np.zeros(len(T),int),np.ones(len(T),int),np.full(sum(map(len,side)),2)]; uv=np.stack([P[:,0]/wmm+.5,P[:,1]/hmm+.5],1); VV[:,2]-=VV[:,2].min()
        np.savez(W_+name+'.npz',v=VV,f=F,uv=np.vstack([uv,uv]),mi=mi); print(name,len(F),'tris',VV.min(0).round(2),VV.max(0).round(2))
    tide=lambda w,s=.10:np.where(w<0,np.exp(np.minimum(w,0)/s/3.4),np.exp(-np.maximum(w,0)/s*2.6))

    if 'slip' in only:
        WW,HH=140.,90.; K=3072/WW; sh=(int(HH*K),3072); yy,xx=np.mgrid[:sh[0],:sh[1]].astype('float32'); X,Y=xx/K,yy/K; r=np.random.default_rng(20)
        VX=69.4+.35*(noise(sh,900,1)-.5); HY=45.7+.35*(noise(sh,900,2)-.5); dv=X-VX; dh=Y-HY

        cloud=nn(sh,520,3,5); form=nn(sh,34,4,3); fib=G(fibres(sh,9000,5,(30,150)),.7); fibd=G(fibres(sh,420,6,(12,60)),.6); ed=np.minimum(np.minimum(X,WW-X),np.minimum(Y,HH-Y)); toast=np.exp(-ed/(5.5+2.2*cloud.clip(-1.5,2)))
        c=np.ones((*sh,3),'float32')*lin((.845,.765,.585)); c*=(1+.020*cloud+.012*form+.030*(fib-.12))[...,None]; c*=1-toast[...,None]*lin((.10,.17,.30)); c*=1-fibd[...,None]*lin((.22,.26,.30))
        quad=np.where((dv<0)&(dh<0),1.,np.where((dv>0)&(dh<0),.0,np.where(dv<0,.35,.15))); c*=1-G(quad.astype('float32'),14)[...,None]*lin((.035,.055,.09))

        w1=(np.hypot((X-WW-4)*.9,(Y-HH-6)*1.05)-46)/9+.55*nn(sh,330,7,4)+.10*nn(sh,40,71,3); w2=(np.hypot((X+9)*1.25,(Y-24))-24)/6+.5*nn(sh,240,8,4)+.10*nn(sh,36,81,3); w3=w1+1.75+.3*nn(sh,200,9,3)
        wet=ss(.05,-.25,w1); wet2=ss(.05,-.2,w2); c*=1-(wet*.55+wet2*.35)[...,None]*lin((.050,.085,.150))
        for w,a in((w1,.85),(w2,.55),(w3,.40)): c*=1-(np.clip(tide(w)*a*(.55+.45*noise(sh,160,int(a*100),3)*1.3),0,1))[...,None]*lin((.24,.36,.52))

        red=text(sh,K,[('长乐寿品店',49,14.2,11.0,12.6),('寄存单',109,14.6,8.4,10.6)],'NotoSerifSC-Bold.otf'); red=np.maximum(red,text(sh,K,[('布鲁克林第八大道',49,23.6,3.7,5.1)],'NotoSerifSC-Regular.otf'))
        im=Image.new('L',(sh[1],sh[0]),0); d=ImageDraw.Draw(im); R=lambda a,b,e,f,w:d.rectangle([a*K,b*K,e*K,f*K],outline=255,width=round(w*K)); R(5,5,135,85.2,.55); R(6.2,6.2,133.8,84,.16); red=np.maximum(red,np.asarray(im,'float32')/255)
        im=Image.new('L',(sh[1],sh[0]),0); d=ImageDraw.Draw(im); l=lambda a,b,e,f,w=.2:d.line([a*K,b*K,e*K,f*K],fill=255,width=round(w*K))
        l(11,28.5,129,28.5,.32)
        for y in(43.2,57.4,71.6): l(30,y,97,y)
        blue=np.asarray(im,'float32')/255; blue=np.maximum(blue,text(sh,K,[('寄存人',19.6,39.6,4.5,5.6),('物',14.4,53.8,4.5,1),('品',25.2,53.8,4.5,1),('日',14.4,68.,4.5,1),('期',25.2,68.,4.5,1),('年',50.5,68.,4.2,1),('月',70.5,68.,4.2,1),('日',91.,68.,4.2,1)],'NotoSerifSC-Regular.otf'))
        def press(a,seed):
            e=np.clip(G(a,1.0)-G(a,3.6)*.62,0,1)*1.25; g=noise(sh,3.2,seed,2); b=noise(sh,260,seed+1,3); s=ss(.34,.62,G(a,1.1)+(g-.5)*.34); return s*np.clip(.70+.55*e+.40*(b-.5)-.55*ss(.60,.74,g)*ss(.35,.65,b),0,1)
        red=press(np.roll(red,(3,-5),(0,1)),30); blue=press(blue,33)

        P=Pen(sh,K,77)
        def ln(t,x,y,mm,sp,alt={}):
            for i,ch in enumerate(t): P.pen(ch,x+i*sp+r.normal()*.35,y+r.normal()*.45-i*.12,mm*(1+r.normal()*.04)*{'旺':1.12,'板':1.12,'一':1.1,'口':.80}.get(ch,1),.43,alt.get(ch,'ZhiMangXing-Regular.ttf'))
        MS='MaShanZheng-Regular.ttf'; ln('翁德旺',39,37.4,9.0,10.4,{'翁':MS,'德':MS}); ln('寿板一口',38.5,51.8,9.3,10.8,{'寿':MS,'口':'LXGWWenKaiTC-Regular.ttf'}); ln('19',33.4,67.2,6.8,3.6); ln('86',41.6,67.2,6.6,3.7); ln('11',59.5,67.,6.6,3.4); ln('23',79.4,67.,6.6,3.6)
        hw=P.a; prs=P.press
        g1=noise(sh,2.3,50,2); g2=noise(sh,9,51,3); car=np.clip(G(hw,1.7)*1.15,0,1); car=ss(.20,.74,car+(g1-.5)*.46+(g2-.5)*.38)*np.clip(.50+.55*hw+.5*(noise(sh,110,57,3)-.5),0,1); halo=G(hw,9)*.16*(.5+noise(sh,60,52,2))

        dz=np.exp(-(((X-51)/17)**2+((Y-67.3)/6.2)**2)**1.6)*np.clip(.75+.25*nn(sh,120,54,3),0,1); dz=np.clip(dz*1.15+.8*np.exp(-(((X-44.5)/6.5)**2+((Y-66.5)/5)**2)**1.6),0,.97); dz2=np.exp(-(((X-81)/6.0)**2+((Y-66)/5)**2)**1.6)*.72; sm=G(np.roll(hw,(12,16),(0,1)),(20,34))*1.15
        def wash(a,s): return a*(1-dz)*(1-dz2)*(1-.55*wet)+(sm if s else G(a,14)*.7)*np.clip(dz+dz2,0,1)*(.6+.8*noise(sh,90,55,3))+G(a,7)*.45*wet
        car=wash(car,1); blue=wash(blue,0); red=red*(1-.35*wet)+G(red,6)*.30*wet

        cs=int(29*K*1.2); ch=Image.new('L',(cs,cs),0); d=ImageDraw.Draw(ch); c0=cs/2; k2=K*1.2
        for rr,w in((13.6,.75),(12.3,.22),(6.2,.22)): d.ellipse([c0-rr*k2,c0-rr*k2,c0+rr*k2,c0+rr*k2],outline=255,width=round(w*k2))
        d.text((c0,c0),'寿',font=ImageFont.truetype(Fd+'NotoSerifSC-Bold.otf',int(8.8*k2)),fill=255,anchor='mm')
        def arc(t,a0,a1,mm,rad,inv):
            for i,q in enumerate(t):
                a=math.radians(a0+(a1-a0)*i/(len(t)-1)); gl=Image.new('L',(int(mm*k2*1.6),)*2,0); ImageDraw.Draw(gl).text((gl.size[0]/2,)*2,q,font=ImageFont.truetype(Fd+'NotoSerifSC-Bold.otf',int(mm*k2)),fill=255,anchor='mm'); gl=gl.rotate(-math.degrees(a)+(180 if inv else 0),Image.BICUBIC); ch.paste(255,(int(c0+rad*k2*math.sin(a)-gl.size[0]/2),int(c0-rad*k2*math.cos(a)-gl.size[0]/2)),gl)
        arc('长乐寿品店',-72,72,4.6,9.2,False); arc('布鲁克林第八大道',248,112,3.15,9.25,True)
        ch=np.asarray(ch.rotate(-13,Image.BICUBIC).resize((int(29*K),)*2,Image.LANCZOS),'float32')/255; S=np.zeros(sh,'float32'); y0,x0=int(47.5*K),int(98.5*K); S[y0:y0+ch.shape[0],x0:x0+ch.shape[1]]=ch
        yy2=(Y-62)/14; xx2=(X-113)/14; un=np.clip(.72-.27*xx2+.26*yy2+.84*(noise(sh,200,60,3)-.5),0,1.1); g=noise(sh,3.4,61,2); g3=noise(sh,14,62,2); st=ss(.30,.58,G(S,1.7)*(.55+.62*un)+(g-.5)*.34+(g3-.5)*.20)*np.clip(.42+.55*un+.55*(G(S,1.5)-G(S,5)),0,1); st=st+G(S,4)*.10*un; st=st*(1-.38*wet)+G(st,8)*.42*wet
        crease=lambda d_,w,s:np.exp(-np.abs(d_/w)**1.5)*(.55+1.8*noise(sh,26,s,3)*noise(sh,120,s+1,2))
        cr=np.clip(np.maximum(crease(dv,.30,63),crease(dh,.28,65)),0,1.2); cr=np.clip(cr+np.exp(-np.hypot(dv,dh)/1.5)*.6,0,1.25); lose=np.clip(cr*1.05,0,.93)
        c=ink(c,red*(1-lose)*.90,(.70,.115,.10)); c=ink(c,blue*(1-lose)*.88,(.17,.24,.52)); c=ink(c,np.clip(car+halo*.6,0,1)*(1-lose*.75)*.90,(.17,.17,.42)); c=ink(c,st*(1-lose)*.86,(.80,.13,.10))
        c=ink(c,noise(sh,70,56,4)*G(hw,60)*.32,(.62,.64,.80))

        bd=np.exp(-np.abs(dv)/1.5)+np.exp(-np.abs(dh)/1.4); c*=1-(np.clip(bd,0,1.3)*(.35+.65*noise(sh,60,67,4)))[...,None]*lin((.17,.22,.27)); lf=np.clip(cr*(.45+1.5*G(fibres(sh,14000,68,(8,34)),.6)),0,1)*.62; c=c*(1-lf[...,None])+lf[...,None]*lin((.90,.845,.71))

        pc=[(26.,-1.),(26.,17.),(27.2,20.6),(30.0,20.6),(31.2,17.),(31.2,3.4),(30.4,1.2),(28.4,1.2),(27.6,3.4),(27.6,14.5)]; im=Image.new('L',(sh[1],sh[0]),0); d=ImageDraw.Draw(im); tck,_=splprep(np.array([(p[0]+.06*p[1],p[1]) for p in pc]).T,s=.15,k=2); q=np.array(splev(np.linspace(0,1,300),tck)).T*K; d.line([tuple(p) for p in q],fill=255,width=round(.85*K)); m=np.asarray(im,'float32')/255
        g=noise(sh,13,70,3); g4=noise(sh,90,72,3); core=ss(.36,.66,G(m,3.)+(g-.5)*.5)*ss(.36,.62,g4+.04); edge=np.clip(G(m,3)-G(m,8),0,1)*2.2; c=ink(c,np.clip(core*(.45+.55*g+.35*edge),0,1)*.60,(.46,.23,.10)); c=ink(c,np.clip(G(m,11)*(.35+.9*g4),0,1)*.62,(.74,.45,.20)); c=ink(c,np.clip(G(m,34)*.8,0,1)*.35,(.82,.60,.34))

        fx=np.zeros(sh,'float32')
        for i in range(26):
            x,y=r.uniform(0,WW),r.uniform(0,HH); s=r.choice((.12,.2,.35,.6),p=(.45,.3,.2,.05)); x0,x1=int(max(0,(x-4)*K)),int(min(sh[1],(x+4)*K)); y0,y1=int(max(0,(y-4)*K)),int(min(sh[0],(y+4)*K)); t=(slice(y0,y1),slice(x0,x1)); q=np.hypot(X[t]-x,Y[t]-y)/s+(g[t]-.5)*1.4; fx[t]+=np.exp(-q**2)*.5*r.uniform(.4,1)+np.exp(-(q/2.6)**2)*.14
        c=ink(c,np.clip(fx,0,1),(.56,.36,.17)); th=ss(.2,1.8,nn(sh,420,73,4))*(np.exp(-((X-128)/16)**2-((Y-12)/14)**2)+np.exp(-((X-8)/10)**2-((Y-74)/16)**2)); c*=1-(.20*th)[...,None]*lin((.8,.95,1.1))
        save('slip_col.jpg',c,88)
        inkm=np.clip(np.maximum(np.maximum(red,blue),st),0,1); wr=0
        for i in range(16):
            a=r.uniform(0,3.14); x,y=r.uniform(0,WW),r.uniform(0,HH); u=(X-x)*math.cos(a)+(Y-y)*math.sin(a)+1.6*(noise(sh,500,200+i,2)-.5); v=-(X-x)*math.sin(a)+(Y-y)*math.cos(a); wr=wr+r.choice((-1,1))*r.uniform(.25,.8)*np.exp(-np.abs(u)/.32)*np.exp(-(v/r.uniform(7,22))**2)
        cock=nn(sh,150,91,2)*(.35*wet+.25*wet2+.05); h=.50+.030*form+.16*(fib-.12)+.02*nn(sh,3,90)+.11*wr+.26*(cr-.4*np.exp(-np.abs(dv)/.9)-.4*np.exp(-np.abs(dh)/.9))*(.6+.8*noise(sh,8,92,2))-.13*G(prs,2.2)+.055*cock+.06*fibd-.05*core
        rough=np.clip(.80+.03*form-.10*inkm-.12*th-.05*wet+.1*cr,0,1); tr=np.clip(.48+.30*wet+.18*wet2+.30*cr-.06*form-.35*core-.18*np.maximum(inkm,hw),0,1); save('slip_map.jpg',np.stack([h,rough,tr],-1),87,2048)
        b=np.ones((*sh,3),'float32')*lin((.80,.715,.535)); b*=(1+.028*cloud+.015*form)[...,None]; b*=1-toast[...,None]*lin((.12,.2,.33)); b*=1-(tide(w1)*.6+tide(w2)*.4)[...,None]*lin((.22,.34,.5)); b=ink(b,G(np.maximum(st*.5,car*.30),6)*.5,(.75,.5,.45)); b=ink(b,np.clip(core*.5+G(m,11)*.35,0,1),(.6,.36,.16)); b=b*(1-lf[...,None]*.7)+lf[...,None]*.7*lin((.88,.82,.68)); save('slip_back.jpg',b,86,1536)
    if 'fold' in only:

        WW,HH=140.,90.; hg=2.; nx,ny=71,46; gx,gy=np.meshgrid(np.arange(nx)*hg-WW/2,np.arange(ny)*hg-HH/2); p0=np.stack([gx,gy,np.zeros_like(gx)],-1); iv=35; ih=22
        cx=np.zeros((ny,nx)); cy=np.zeros((ny,nx)); cx[:,iv]=.40*hg; cy[ih,:iv]=.36*hg; cy[ih,iv+1:]=-.30*hg
        def bump(x,y,sx,sy): return np.exp(-((gx-x)/sx)**2-((gy-y)/sy)**2)
        k=hg*hg; cx+=k*(bump(70,45,22,20)/42+bump(-70,-45,14,16)/30-bump(35,-20,20,20)/160+bump(-30,20,24,18)/220); cy+=k*(bump(70,45,22,18)/55+bump(-70,-45,16,14)/45+bump(70,-45,20,14)/70+bump(-40,45,30,10)/80)
        cx+=k*.007*(noise((ny,nx),9,95,2)-.5); cy+=k*.007*(noise((ny,nx),9,96,2)-.5); kbx=np.full((ny,nx),.010); kby=np.full((ny,nx),.010); kbx[:,iv]=.005; kby[ih]=.005; ks,gr,kf=2.,2.4e-6,.02
        def E(q):
            p=q.reshape(ny,nx,3); g=np.zeros_like(p); e=0
            for (a,b,L) in((np.s_[:,1:],np.s_[:,:-1],hg),(np.s_[1:,:],np.s_[:-1,:],hg),(np.s_[1:,1:],np.s_[:-1,:-1],hg*2**.5),(np.s_[1:,:-1],np.s_[:-1,1:],hg*2**.5)):
                d=p[a]-p[b]; s=(d**2).sum(-1)-L*L; w=ks/(4*L*L)*(1 if L==hg else .4); e+=w*(s*s).sum(); f=(4*w*s)[...,None]*d; g[a]+=f; g[b]-=f
            d=p[:,2:]-2*p[:,1:-1]+p[:,:-2]; d[...,2]-=cx[:,1:-1]; w=kbx[:,1:-1]; e+=.5*(w*(d**2).sum(-1)).sum(); f=w[...,None]*d; g[:,2:]+=f; g[:,:-2]+=f; g[:,1:-1]-=2*f
            d=p[2:]-2*p[1:-1]+p[:-2]; d[...,2]-=cy[1:-1]; w=kby[1:-1]; e+=.5*(w*(d**2).sum(-1)).sum(); f=w[...,None]*d; g[2:]+=f; g[:-2]+=f; g[1:-1]-=2*f
            z=p[...,2]; m=np.minimum(z,0); e+=gr*z.sum()+.5*kf*(m*m).sum(); g[...,2]+=gr+kf*m; return e*1e3,(g*1e3).ravel()
        q=p0.copy(); q[...,2]=.02*np.abs(gx)+.3*noise((ny,nx),8,97)+.1; R_=minimize(E,q.ravel(),jac=True,method='L-BFGS-B',options=dict(maxiter=9000,maxfun=12000,maxcor=30,ftol=1e-13,gtol=1e-9)); p=R_.x.reshape(ny,nx,3); print('fold',R_.nit,R_.fun,p.reshape(-1,3).min(0).round(2),p.reshape(-1,3).max(0).round(2))
        sp=[RectBivariateSpline(gy[:,0],gx[0],p[...,i],kx=3,ky=3) for i in range(3)]; hf=lambda x,y:[s.ev(y,x) for s in sp]
        def side(a,b,n,amp,seed,cell):
            t=np.linspace(0,1,n,endpoint=False); q=np.array(a)[None]*(1-t[:,None])+np.array(b)[None]*t[:,None]; nr=np.array([a[1]-b[1],b[0]-a[0]],float); nr/=np.linalg.norm(nr); w=(noise((3,n),cell,seed,4)[1]-.5)*2*amp; return q+nr*w[:,None]
        a,b=WW/2-.4,HH/2-.4; o=np.vstack([side((-a,-b),(a+.2,-b),330,.10,1,60),side((a+.2,-b),(a,b),220,.10,2,60),side((a,b),(-a,b-.2),900,.75,3,34),side((-a,b-.2),(-a,-b),220,.12,4,60)])
        for (cx_,cy_,dx,dy,L,w) in((-.6,-b,0,1,4.2,.35),(-.6,b,0,-1,3.0,.3),(a,-.7,-1,0,3.4,.35),(-a,-.7,1,0,2.4,.25),(31,b,.15,-1,5.,.5)):
            tx,ty=-dy,dx; s=(o[:,0]-cx_)*tx+(o[:,1]-cy_)*ty; near=(np.abs((o[:,0]-cx_)*dx+(o[:,1]-cy_)*dy)<1.2)&(np.abs(s)<w)
            if near.sum()==0: near[np.argmin(np.hypot(o[:,0]-cx_,o[:,1]-cy_))]=1
            i=np.where(near)[0]; m0=o[i[0]-1]; e_=o[(i[-1]+1)%len(o)]; tipp=np.array([cx_+dx*L+.25*tx,cy_+dy*L+.25*ty]); mid=lambda q:(q*.45+tipp*.55)+np.array([tx,ty])*.12*np.sign((q[0]-cx_)*tx+(q[1]-cy_)*ty); o=np.vstack([o[:i[0]],mid(m0),tipp,mid(e_),o[i[-1]+1:]])
        t=np.linspace(0,6.28,26,endpoint=False); hole=np.stack([-.6+(.55+.25*np.sin(3*t+1))*np.cos(t),-.7+(.8+.35*np.sin(2*t)+.2*np.sin(5*t))*np.sin(t)],1)
        sheet('slip',o,[hole],1.2,hf,.10,WW,HH)

    if 'tag' in only:
        WW,HH=120.,60.; K=3072/WW; sh=(1536,3072); yy,xx=np.mgrid[:sh[0],:sh[1]].astype('float32'); X,Y=xx/K,yy/K; r=np.random.default_rng(8)
        col=np.asarray(Image.open(PAPER+'Color.jpg').convert('RGB').resize((2560,2560),Image.LANCZOS),'float32')/255; col=np.concatenate([col,col[:,::-1]],1)[300:300+sh[0],:sh[1]]; hgt=np.asarray(Image.open(PAPER+'Displacement.jpg').convert('L').resize((2560,2560),Image.LANCZOS),'float32')/255; hgt=np.concatenate([hgt,hgt[:,::-1]],1)[300:300+sh[0],:sh[1]]; hgt=(hgt-G(hgt,40)); hgt/=hgt.std()
        gr=(col/np.stack([G(col[...,i],60) for i in range(3)],-1)); cloud=nn(sh,560,3,5); form=nn(sh,40,4,3); ed=np.minimum(np.minimum(X,WW-X),np.minimum(Y,HH-Y))
        c=lin((.830,.695,.470))*gr**.85; c=c*(1+.022*cloud+.012*form)[...,None]; c*=1-(np.exp(-ed/2.6)*(.6+.35*cloud.clip(-1,2)))[...,None]*lin((.09,.13,.18))
        w1=(np.hypot((X-88)*.62,(Y+14))-25)/8+.6*nn(sh,300,7,4)+.1*nn(sh,36,71,3); w2=(np.hypot(X-20,(Y-64)*1.2)-17)/6+.55*nn(sh,260,9,4); wet=ss(.05,-.25,w1); wet2=ss(.05,-.25,w2)
        c*=1-(wet*.5+wet2*.7)[...,None]*lin((.05,.08,.12))
        for w,a in((w1,.6),(w2,.75)): c*=1-np.clip(tide(w)*a*(.5+.7*noise(sh,150,int(a*100),3)),0,1)[...,None]*lin((.24,.32,.42))

        T=text(sh,K,[('长乐寿品店',42.0,34.4,5.4,6.05),('布鲁克林第八大道',88.0,34.4,5.4,6.05)],'NotoSerifSC-Bold.otf'); im=Image.fromarray((T*255).astype('uint8')).rotate(1.0,Image.BICUBIC,center=(68*K,34*K)); T=np.asarray(im,'float32')/255
        un=np.clip(.80-.0050*(X-30)+1.1*(noise(sh,260,60,3)-.5),.25,1.1); g=noise(sh,3.6,61,2); g3=noise(sh,16,62,2); st=ss(.26,.55,G(T,1.7)*(.60+.55*un)+(g-.5)*.32+(g3-.5)*.18+hgt*.018)*np.clip(.58+.42*un+.45*(G(T,1.5)-G(T,5)),0,1)+G(T,5)*.08

        P=Pen(sh,K,5); M='MaShanZheng-Regular.ttf'; Z='ZhiMangXing-Regular.ttf'
        for t,x,y,mm,f in(('福',33.,16.6,18.6,M),('州',50.2,17.6,18.0,M),('纽',85.0,17.2,18.4,M),('约',102.4,17.8,18.2,M)): P.brush(t,x,y,mm,f,1.0,.02)
        P.curve([(59.6,18.7),(63,17.8),(68,17.5),(72.4,17.9)],[1.7,1.15,1.1,1.5]); P.curve([(69.0,14.5),(71.3,16.5),(73.3,18.1)],[1.1,1.35,1.5]); P.curve([(73.2,17.9),(71.0,19.9),(68.5,21.7)],[1.5,1.2,.55])
        for i,t in enumerate('寿板一口'): P.brush(t,29.6+i*11.0+r.normal()*.3,47.6+r.normal()*.4,11.8,M,1.1,.01)
        x=73.4
        for t,w in zip('US$12,000',(5.3,4.6,4.8,3.2,4.7,2.4,5.0,5.0,5.0)): P.brush(t,x,47.4+r.normal()*.25,13.0,Z,.75,.0); x+=w
        hw=P.a; hw=np.clip(hw*(1-.05*np.clip(hgt,-1,3)*ss(.9,.6,hw)),0,1); fe=ss(.12,.5,G(P.press,4)+(noise(sh,7,80,2)-.5)*.35)*.22

        hx,hy=12.,30.2; rh=np.hypot(X-hx,Y-hy); pat=ss(8.35,8.25,rh+.06*nn(sh,30,81,2)); pc=lin((.560,.300,.175))*(1+.035*nn(sh,30,82,3)+.02*hgt)[...,None]*(1-.35*np.exp(-((rh-3.2)/.9)**2)[...,None])*(1-.16*ss(.0,2.,nn(sh,90,83,3)))[...,None]
        pc=pc*(1+.30*np.exp(-((rh-8.0)/.35)**2)*noise(sh,30,84,2))[...,None]; c=c*(1-pat[...,None])+pc*pat[...,None]; c*=1-(np.exp(-np.clip(rh-8.3,0,9)/.55)*(1-pat)*.45)[...,None]
        c=ink(c,st*(1-.45*wet)*.86,(.70,.10,.085)); c=ink(c,fe*(1-pat),(.55,.50,.46)); c=ink(c,hw*.975,(.075,.066,.068))

        dirt=ss(.1,2.,nn(sh,330,85,5))*(.35+np.exp(-ed/9)); c*=1-(dirt*.17*(.6+.8*noise(sh,12,86,2)))[...,None]*lin((.75,.88,1.)); scf=0
        for i in range(46):
            a=r.normal()*.5+.3; x,y=r.uniform(0,WW),r.uniform(0,HH); u=(X-x)*math.cos(a)+(Y-y)*math.sin(a); v=-(X-x)*math.sin(a)+(Y-y)*math.cos(a)+.006*u*u*r.normal(); scf=scf+r.uniform(.3,1)*np.exp(-(v/r.uniform(.03,.10))**2)*np.exp(-(u/r.uniform(1,7))**4)
        scf=np.clip(scf,0,1)*ss(.40,.62,noise(sh,8,87,2)); crs=(X-WW)*.75-Y*.95+16+.5*(noise(sh,300,88)-.5); crk=np.exp(-(crs/.22)**2)*(.4+.9*noise(sh,20,89,3)); eg=ss(.75,.0,ed+.7*(noise(sh,18,90,3)-.5))
        lf=np.clip(.55*scf+.8*crk+.55*eg,0,.85); c=c*(1-lf[...,None]*.62)+lf[...,None]*.62*lin((.86,.745,.55)); c*=1-(np.exp(-np.abs(crs)/.9)*.16)[...,None]
        save('tag_col.jpg',c,87); h=.42+.035*hgt+.02*form-.10*crk+.10*lf*noise(sh,5,91,2)-.03*np.clip(hw,0,1)+.30*pat*ss(8.35,8.05,rh)-.05*scf+.02*nn(sh,120,92,2)*wet2
        rough=np.clip(.78+.02*form-.22*ss(.75,1.,hw)-.10*dirt+.08*lf-.06*pat,0,1); save('tag_map.jpg',np.stack([h,rough,np.clip(hw,0,1)],-1),86,2560)
        b=lin((.765,.60,.385))*gr[:,::-1]**.85*(1+.03*cloud+.015*form)[...,None]; b*=1-(dirt[::-1]*.4)[...,None]; b=b*(1-pat[...,None])+pc*pat[...,None]; b*=1-(tide(w1)*.5+tide(w2)*.7)[...,None]*lin((.22,.3,.4)); save('tag_back.jpg',b,86,1536)
        def hf(x,y):
            z=1.9*((x-6)/60)**2+.55*np.sin(x*.045+y*.03+.6)*(1-np.abs(y)/70)+.25*np.sin(x*.11+1)+.2*np.sin(y*.09+x*.02); s=(x-60)*.75+(y-30)*.95+16; return x,y,z+.17*np.log1p(np.exp(np.clip(s,-60,60)/.6))
        a,b=60.,30.; q=[(-a+10,-b),(a-1.2,-b),(a-.35,-b+.35),(a,-b+1.2),(a,b-1.0),(a-.9,b-.15),(a-1.6,b),(-a+10,b),(-a,b-10),(-a,-b+10)]; o=[]
        for i,(p,s) in enumerate(zip(q,q[1:]+q[:1])): n=max(2,int(math.dist(p,s)/.5)); o+=[(p[0]+(s[0]-p[0])*t/n,p[1]+(s[1]-p[1])*t/n) for t in range(n)]
        o=np.array(o); o+=.05*np.stack([nd.gaussian_filter1d(r.normal(size=len(o)),1.5,mode='wrap'),nd.gaussian_filter1d(r.normal(size=len(o)),1.5,mode='wrap')],1); o=nd.gaussian_filter1d(o,.7,axis=0,mode='wrap'); t=np.linspace(0,6.28319,44,endpoint=False); H=np.stack([hx-60+3.05*np.cos(t),30-hy+3.0*np.sin(t)],1); sheet('tag',o,[H],1.5,hf,.38,WW,HH)
        t=np.linspace(0,6.28319,72,endpoint=False); O=np.stack([hx-60+8.3*np.cos(t)+.05*np.sin(7*t),30-hy+8.3*np.sin(t)],1)
        for nm in('tagp1','tagp2'): sheet(nm,O,[H],1.0,hf,.24,WW,HH)

    if 'ropes' in only:
        def knot(scale,sep):
            """render script"""
            t=np.linspace(-2.32,2.32,90); C=np.stack([-(t**5-10*t)*.27,(t**3-3*t)*1.0,(t**4-4*t*t)*.62],1)*scale; T=np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]
            n=np.cross(T,[0,.35,1.]); n/=np.linalg.norm(n,axis=1)[:,None]; o=n*sep/2; C=C-C[0]; return C+o,C-o
        def resample(p,ds):
            s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; n=int(s[-1]/ds); t=np.linspace(0,s[-1],n+1); return np.stack([np.interp(t,s,p[:,i]) for i in range(3)],1)
        def relax(p,rad,ds,sdf,floor,steps,pull,bend,seed,g=.012,label=''):
            r=np.random.default_rng(seed); n=len(p); v=np.zeros_like(p); ia=np.triu_indices(n,4); fz=nd.gaussian_filter1d(.12*r.normal(size=(n,3)),3,axis=0)*ds*1.1
            for st in range(steps):
                if st%6==0: nb=np.where(np.linalg.norm(p[ia[1]]-p[ia[0]],axis=1)<2*rad+2.8)[0]; iu=(ia[0][nb],ia[1][nb])
                f=st/steps; a=np.zeros_like(p); w=pull(f) if pull else None
                if w is not None: a[:8]+=w[0]; a[-8:]+=w[1]
                if floor: a[:,2]-=g
                v=(v+a)*.90; m=np.linalg.norm(v,axis=1); v*=np.minimum(1,.22/(m+1e-9))[:,None]; q=p+v
                for it in range(9):
                    b=.5*(q[2:]+q[:-2])+fz[1:-1]-q[1:-1]; q[1:-1]+=bend*b; q[:-2]-=bend*.5*b; q[2:]-=bend*.5*b
                    for k in(0,1,0,1):
                        d=q[k+1::2]-q[k:-1:2]; l=np.linalg.norm(d,axis=1); c=(.5*(l-ds)/(l+1e-9))[:,None]*d; q[k:-1:2]+=c; q[k+1::2]-=c
                    if it%2==0:
                        d=q[iu[1]]-q[iu[0]]; l=np.sqrt((d*d).sum(1)); h=l<2*rad
                        if h.any():
                            i,j=iu[0][h],iu[1][h]; c=(.5*(2*rad-l[h])/(l[h]+1e-9))[:,None]*d[h]*.6; dl=np.zeros_like(q); ct=np.zeros(n); np.add.at(dl,j,c); np.add.at(dl,i,-c); np.add.at(ct,i,1); np.add.at(ct,j,1); q+=dl/np.maximum(ct,1)[:,None]*1.5
                    if sdf is not None:
                        s=sdf(q); h=s<rad
                        if h.any():
                            e=.05; u=q[h]; gd=np.stack([sdf(u+e*np.eye(3)[k])-sdf(u-e*np.eye(3)[k]) for k in range(3)],1); gd/=np.linalg.norm(gd,axis=1)[:,None]+1e-9; q[h]+=gd*(rad-s[h])[:,None]*.8
                    if floor:
                        h=q[:,2]<rad; q[h,2]=rad
                v=q-p
                if floor: h=q[:,2]<rad*1.05; v[h,:2]*=.72
                p=q
            d=np.linalg.norm(p[ia[1]]-p[ia[0]],axis=1); print(label,'nodes',n,'closest',(d.min()/(2*rad)).round(3),'stretch',(np.linalg.norm(np.diff(p,axis=0),axis=1).max()/ds).round(3),'move',np.abs(v).max().round(4),'sdf',None if sdf is None else (sdf(p)-rad).min().round(3),p.min(0).round(1),p.max(0).round(1),flush=True); return p
        def trim(p,ds,a,b):
            """render script"""
            q=nd.gaussian_filter1d(p,2,axis=0); T=np.diff(q,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; k=np.where(np.r_[np.zeros(4),np.linalg.norm(T[4:]-T[:-4],axis=1)]/(4*ds)>1/5.5)[0]; i=max(0,k[0]-int(a/ds)); j=min(len(p),k[-1]+int(b/ds)); print('knot nodes',k[0],k[-1],'keep',i,j,flush=True); return p[i:j]
        def yarn(name,p,rad,pitch,plies,seed,fuzz,fr,fl,seg=8,frag=.34,fray=(3,7)):
            """render script"""
            r=np.random.default_rng(seed); tck,_=splprep(p.T,s=len(p)*.0006,k=3); L=np.linalg.norm(np.diff(p,axis=0),axis=1).sum(); n=int(L/frag); t=np.linspace(0,1,n); C=np.array(splev(t,tck)).T; T=np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]
            N=np.zeros_like(T); u=np.cross(T[0],[.3,.2,1.]); N[0]=u/np.linalg.norm(u)
            for i in range(1,n): u=N[i-1]-T[i]*(N[i-1]@T[i]); N[i]=u/np.linalg.norm(u)
            B=np.cross(T,N); V=[];F=[];UV=[];CO=[]; nv=0; pr=rad*(.54 if plies==3 else .56); off=rad*(.53 if plies==3 else .47); PC=[]; FL=name!='tag_hang'
            wob=lambda k,sc,a:1+a*nd.gaussian_filter1d(np.random.default_rng(seed+k).normal(size=n),sc)*math.sqrt(sc*3.5)
            pw=np.cumsum(nd.gaussian_filter1d(r.normal(size=n),30))*.012
            for k in range(plies):
                ph=6.28318*(s/pitch+pw)+6.28318*k/plies; end=np.minimum(s,s[-1]-s); splay=1+1.6*np.exp(-end/(rad*2.2))*r.uniform(.4,1.2); of=off*wob(k*3,14,.10)*splay; c=C+of[:,None]*(np.cos(ph)[:,None]*N+np.sin(ph)[:,None]*B); PC.append(c)
                Tc=np.gradient(c,axis=0); Tc/=np.linalg.norm(Tc,axis=1)[:,None]; o=np.cos(ph)[:,None]*N+np.sin(ph)[:,None]*B; o-=Tc*(o*Tc).sum(1)[:,None]; o/=np.linalg.norm(o,axis=1)[:,None]; bb=np.cross(Tc,o); w=pr*wob(k*3+1,5,.09)*wob(k*3+2,40,.06)*np.clip(.25+end/(rad*1.3),0,1)
                an=np.arange(seg)*6.28318/seg; q=c[:,None]+w[:,None,None]*(np.cos(an)[None,:,None]*o[:,None]*.93+np.sin(an)[None,:,None]*bb[:,None]*1.07);
                if FL: q[...,2]=np.maximum(q[...,2],.01)
                V.append(q.reshape(-1,3)); i=np.arange(n-1)[:,None]*seg+nv; j=np.arange(seg)[None]; j2=(j+1)%seg; F.append(np.stack([i+j,i+j2,i+seg+j2,i+seg+j],-1).reshape(-1,4)); nv+=n*seg
                UV.append(np.stack([np.repeat(s,seg)/rad,np.tile(an/6.28318,n)],1)); out=np.tile(.5+.5*np.cos(an),n); lo=np.repeat(wob(k*3+90,60,.5)-1,seg); CO.append(np.stack([out,np.clip(.5+lo,0,1),np.repeat(np.exp(-end/4),seg)],1))
            np.savez(W_+name+'.npz',v=np.vstack(V),f=np.vstack(F),uv=np.vstack(UV),col=np.vstack(CO)); V=[];F=[];CO=[];nv=0
            def hair(P0,D,l,w,curl,ns=3):
                nonlocal nv
                q=[P0]; d=D/np.linalg.norm(D); D=d; ax=r.normal(size=3)*curl
                for i in range(ns):
                    d=d+np.cross(ax,d)+r.normal(size=3)*curl*.35; d/=np.linalg.norm(d); x=q[-1]+d*l/ns
                    if FL: x[2]=max(x[2],w)
                    q.append(x)
                q=np.array(q); e=np.cross(D,[.37,.61,.70]); e/=np.linalg.norm(e); b=np.cross(D,e); ww=w*np.linspace(1,.45,ns+1); R3=np.stack([q+ww[:,None]*(math.cos(a)*e+math.sin(a)*b) for a in(0,2.094,4.189)],1); V.append(R3.reshape(-1,3)); i=np.arange(ns)[:,None]*3+nv; j=np.arange(3)[None]; j2=(j+1)%3; F.append(np.stack([i+j,i+j2,i+3+j2,i+3+j],-1).reshape(-1,4)); nv+=3*(ns+1); g=r.uniform(0,1); CO.append(np.tile([[1,g,0]],(3*(ns+1),1)))
            for i in range(fuzz):
                k=r.integers(plies); m=r.integers(5,n-6); c=PC[k]; td=c[m+3]-c[m-3]; td/=np.linalg.norm(td); u=r.normal(size=3); u-=td*(u@td); u/=np.linalg.norm(u); o=c[m]-C[m]; o/=np.linalg.norm(o)
                if u@o<-.2: u=-u
                hair(c[m]+u*pr*.85,td*r.choice((-1,1))*r.uniform(.3,1.2)+u*r.uniform(.25,1.),r.gamma(2.,fl/2),fr*r.uniform(.7,1.3),.34)
            for e in(0,n-1):
                td=(C[0]-C[6]) if e==0 else (C[-1]-C[-7]); td/=np.linalg.norm(td)
                for i in range(80): k=r.integers(plies); u=r.normal(size=3); hair(PC[k][e+(5 if e==0 else -5)]+u*pr*.32,td+.34*r.normal(size=3),r.uniform(*fray),fr*1.35,.13,4)
            np.savez(W_+name+'_fuzz.npz',v=np.vstack(V),f=np.vstack(F),col=np.vstack(CO)); print(name,'strand quads',(n-1)*seg*plies,'hair quads',sum(map(len,F)),'length mm',round(L,1),flush=True)
        def path(A,B,ringpts,tailL,at,drift):
            """render script"""
            A,B=A+at,B+at; tl=lambda S,L,d:S[-1]+np.outer(np.linspace(0,1,20)[1:],np.array([-L,d,0.])); R=np.vstack([A[:1],ringpts,B[:1]]); tck,_=splprep(R.T,s=0,k=3); R=np.array(splev(np.linspace(0,1,160),tck)).T; return np.vstack([tl(A,tailL[0],drift[0])[::-1],A[::-1],R[1:-1],B,tl(B,tailL[1],drift[1])])

        rd=.86; ds=.80; A,B=knot(2.35,2.1*rd); A,B=(B,A) if A[0,2]<B[0,2] else (A,B); at=np.array([-52,3.,16.]); ring=np.array([(-42,2.5,15),(-31,1.5,11),(-24.6,.8,7.6),(-24.0,.4,3.4),(-25.0,.2,-1.2),(-31,1.,-2.2),(-41,2.,4.)])
        p=resample(path(A,B,ring,(33,27),at,(16,-20)),ds); f0=lambda f:(np.array([-.07,.016,0]),np.array([-.07,-.016,0])) if f<.80 else (np.array([.012,.020,0]),np.array([.022,-.018,0])) if f<.90 else None
        p=relax(p,rd,ds,kworld,False,1500,f0,.10,3,label='tighten'); p=trim(p,ds,24,31); p=relax(p,rd,ds,kworld,True,1500,lambda f:(np.array([.030,.020,0]),np.array([.042,-.014,0])) if f<.35 else None,.085,3,label='drop'); np.save(W_+'string_c.npy',p); yarn('string',p,rd,4.3,3,21,1500,.0125,1.15)

        rd=.80; ds=.75; hx=-48.; tz=2.4
        def tsdf(P):
            x,y,z=P[:,0],P[:,1],P[:,2]-tz; rr=np.hypot(x-hx,y+.2)-3.0; return np.maximum(np.maximum(np.abs(z)-.45,-60-x),-rr)
        A,B=knot(2.3,2.1*rd); A,B=(B,A) if A[0,2]<B[0,2] else (A,B); at=np.array([-76,1.,14.]); ring=np.array([(-66,1,13.),(-54,.5,9.5),(-48.4,-.1,6.2),(-48.,-.2,2.4),(-48.6,-.2,-1.2),(-56,.2,-2.2),(-66,.6,3.)]); p0=resample(path(A,B,ring,(44,36),at,(10,-14)),ds)
        tight=lambda f:(np.array([-.05,.012,0]),np.array([-.05,-.012,0])) if f<.80 else (np.array([.01,.02,0]),np.array([.015,-.02,0])) if f<.9 else None
        p=relax(p0.copy(),rd,ds,tsdf,False,1500,tight,.13,5,label='tag tighten'); p=trim(p,ds,40,52); q=relax(p.copy(),rd,ds,tsdf,True,1500,lambda f:(np.array([.026,.016,0]),np.array([.034,-.022,0])) if f<.35 else None,.12,5,label='tag drop'); yarn('tag_lie',q,rd,5.2,2,31,1500,.017,2.0,9,.36,(3,9))
        q=relax(p.copy(),rd,ds,tsdf,False,900,lambda f:(np.array([-.05,.008,0]),np.array([-.05,-.008,0])),.10,5,label='tag hang'); yarn('tag_hang',q,rd,5.2,2,31,700,.017,2.0,9,.36,(3,9))

def build():
    from mathutils import Vector
    from mathutils.kdtree import KDTree
    import openvdb as vdb
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; col=bpy.data.collections.new('KEYSLIP'); sc.collection.children.link(col)
    class Nt:
        def __init__(s,name): s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.t.nodes.clear(); s.p=s.n('BsdfPrincipled'); s.o=s.n('OutputMaterial'); s.t.links.new(s.p.outputs[0],s.o.inputs[0])
        def n(s,k,**a):
            x=s.t.nodes.new('ShaderNode'+k); [setattr(x,i,v) for i,v in a.items()]; return x
        def set(s,sock,v): s.t.links.new(v,sock) if hasattr(v,'links') else setattr(sock,'default_value',v)
        def P(s,**a): [s.set(s.p.inputs[k.replace('_',' ')],v) for k,v in a.items()]
        def math(s,op,a,b=0,c=None,clamp=False):
            x=s.n('Math',operation=op,use_clamp=clamp); s.set(x.inputs[0],a); s.set(x.inputs[1],b); c is None or s.set(x.inputs[2],c); return x.outputs[0]
        def rng(s,x,a,b,c=0.,d=1.): q=s.n('MapRange',interpolation_type='SMOOTHSTEP'); [s.set(q.inputs[i],v) for i,v in enumerate((x,a,b,c,d))]; return q.outputs[0]
        def mix(s,f,a,b,mode='MIX'): q=s.n('Mix',data_type='RGBA',blend_type=mode); s.set(q.inputs[0],f); s.set(q.inputs[6],a); s.set(q.inputs[7],b); return q.outputs[2]
        def noise(s,v,sc_,det=5,ro=.6,dist=0,st=None,rt=(0,0,0)):
            if st: mp=s.n('Mapping'); mp.inputs['Scale'].default_value=st; mp.inputs['Rotation'].default_value=rt; s.set(mp.inputs[0],v); v=mp.outputs[0]
            q=s.n('TexNoise'); s.set(q.inputs['Vector'],v); [s.set(q.inputs[k],w) for k,w in(('Scale',sc_),('Detail',det),('Roughness',ro),('Distortion',dist))]; return q.outputs[0]
        def bump(s,h,dist,strength=1.): q=s.n('Bump'); s.set(q.inputs['Height'],h); q.inputs['Distance'].default_value=dist; s.set(q.inputs['Strength'],strength); return q.outputs[0]
        def img(s,f,data=False):
            i=bpy.data.images.get(f) or bpy.data.images.load(W_+f); i.colorspace_settings.name='Non-Color' if data else 'sRGB'; i.packed_file or i.pack(); q=s.n('TexImage',image=i,extension='EXTEND',interpolation='Cubic'); return q.outputs[0]
        def sep(s,c): q=s.n('SeparateColor'); s.set(q.inputs[0],c); return q.outputs
        def attr(s,a): return s.n('Attribute',attribute_name=a).outputs[0]
    def mesh(name,v,f,mats,parent,uv=None,colr=None,mi=None):
        me=bpy.data.meshes.new(name); v=np.asarray(v,'float32')*.001; f=np.asarray(f,'int32'); k=f.shape[1]; me.vertices.add(len(v)); me.vertices.foreach_set('co',v.ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index',f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,f.size,k,dtype='int32')); me.update(calc_edges=True)
        for m in mats: me.materials.append(m)
        if mi is not None: me.polygons.foreach_set('material_index',np.asarray(mi,'int32'))
        me.shade_smooth()
        if uv is not None: u=me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv',np.asarray(uv,'float32')[f.ravel()].ravel())
        if colr is not None: a=me.attributes.new('col','BYTE_COLOR','POINT'); a.data.foreach_set('color',np.c_[colr,np.ones(len(colr))].astype('float32').ravel())
        if me.validate(): print('fixed',name)
        o=bpy.data.objects.new(name,me); col.objects.link(o); o.parent=parent; return o
    def empty(n,loc): e=bpy.data.objects.new(n,None); e.empty_display_size=.02; e.location=loc; col.objects.link(e); return e
    KEY,SLIP,TAG=empty('KEY',(.045,-.095,0)),empty('SLIP',(0,0,0)),empty('TAG',(.03,.10,0))

    vx=.21; lo=np.array([-32.,-14.5,-5.]); n=(np.array([63.5,27.5,10.])/vx).astype(int); g=np.stack(np.meshgrid(*[lo[i]+vx*np.arange(n[i]) for i in range(3)],indexing='ij'),-1); D=np.concatenate([ksdf(g[i:i+24]) for i in range(0,n[0],24)]); D=np.clip(D,-.8,.8).astype('float32')
    gd=vdb.FloatGrid(.8); gd.copyFromArray(D); pts,tri,quad=gd.convertToPolygons(isovalue=0.,adaptivity=.0); v=lo+vx*pts.astype(float)
    grad=lambda q,h=.03,fn=True:np.stack([ksdf(q+h*np.eye(3)[k],fn)-ksdf(q-h*np.eye(3)[k],fn) for k in range(3)],1)/(2*h)
    for i in range(3): G=grad(v); v-=G*(ksdf(v)/np.maximum((G*G).sum(1),.3)).clip(-.08,.08)[:,None]*.8
    G=grad(v,.12,False); G/=np.linalg.norm(G,axis=1)[:,None]+1e-9; cav=np.zeros(len(v)); edg=np.zeros(len(v))
    for h,w in((.45,.3),(1.1,.4),(2.4,.3)): cav+=w*np.clip(1-ksdf(v+G*h,False)/h,0,1)
    for h,w in((.35,.5),(.7,.5)): edg+=w*np.clip((ksdf(v-G*h,False)+h)/h,0,1)
    print('cav',np.percentile(cav,(5,50,80,95)).round(2),'edge',np.percentile(edg,(5,50,80,95)).round(2))
    x,y,z=v.T; hold=np.clip((-x-10)/4,0,1); wear=np.clip(.62*hold+.75*np.exp(-((x+30)/2.2)**2)+.45*np.exp(-((x-21.6)/5)**2)*np.clip((-y-8)/4,0,1)+.12,0,1)
    f=quad.astype(int); f=np.concatenate([f,np.c_[tri,tri[:,2]]]) if len(tri) else f; fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    if (fn*G[f[:,0]]).sum()<0: f=f[:,::-1]
    v2=v@KROLL.T+[0,0,KZ]; low=v2[:,2].min(); print('key lowest',round(low,2),'support z tip/collar/bit/bow',[round(v2[s][:,2].min()-low,2) for s in(x>28,(x<-8)&(x>-10),y<-11,x<-28)]); v2[:,2]-=low
    m=Nt('KEY_旧黄铜'); O=m.n('TexCoord').outputs['Object']; s=m.sep(m.attr('col')); ca,ed,we=s[0],s[1],s[2]
    big=m.noise(O,130,6,.62,.4); mid=m.noise(O,520,6,.65,.3); fine=m.noise(O,2600,4,.6); spk=m.noise(O,1500,3,.5); hair1=m.noise(O,420,3,.6,0,(1,26,26),(0,0,.12)); hair2=m.noise(O,380,3,.6,0,(24,1,24),(.2,0,-.5)); hair3=m.noise(O,300,2,.6,.0,(1,30,30),(.3,.2,.9))
    M=m.math; polish=M('ADD',M('ADD',M('MULTIPLY',we,.60),M('MULTIPLY',m.rng(ed,.10,.50),.62)),M('MULTIPLY',M('SUBTRACT',big,.5),1.5)); polish=M('SUBTRACT',polish,M('MULTIPLY',m.rng(ca,.05,.42),1.35)); polish=M('ADD',polish,M('MULTIPLY',M('SUBTRACT',mid,.5),.7)); polish=m.rng(polish,.22,.92)
    grime=M('ADD',m.rng(ca,.10,.50),M('MULTIPLY',M('SUBTRACT',mid,.5),1.0)); grime=m.rng(grime,.18,.78); pits=M('MULTIPLY',m.rng(spk,.63,.71),M('SUBTRACT',1.,M('MULTIPLY',polish,.75)))
    tar=m.mix(m.rng(big,.35,.68),(.150,.082,.030,1),(.300,.178,.064,1)); tar=m.mix(M('MULTIPLY',m.rng(mid,.45,.7),.45),tar,(.20,.085,.045,1)); c=m.mix(polish,tar,(.640,.425,.170,1)); c=m.mix(M('MULTIPLY',pits,.75),c,(.045,.030,.018,1)); c=m.mix(M('MULTIPLY',grime,.94),c,(.024,.018,.012,1)); vg=M('MULTIPLY',M('MULTIPLY',grime,m.rng(m.noise(O,340,4,.6),.56,.68)),.55); c=m.mix(vg,c,(.075,.13,.095,1))
    ro=m.rng(polish,0,1,.52,.27); ro=M('ADD',ro,M('MULTIPLY',M('SUBTRACT',mid,.5),.30)); ro=M('ADD',ro,M('MULTIPLY',m.rng(hair1,.55,.7),.10)); ro=M('ADD',ro,M('MULTIPLY',grime,.40),None,True); H=M('ADD',M('MULTIPLY',hair1,.50),M('MULTIPLY',hair2,.38)); H=M('ADD',H,M('MULTIPLY',m.rng(hair3,.60,.66),-.35)); H=M('ADD',H,M('MULTIPLY',fine,.28)); H=M('ADD',H,M('MULTIPLY',pits,-.6)); H=M('ADD',H,M('MULTIPLY',grime,M('MULTIPLY',fine,1.3)))
    m.P(Base_Color=c,Metallic=M('SUBTRACT',1.,M('MULTIPLY',grime,.80)),Roughness=ro,Normal=m.bump(H,.000028,1.)); mesh('KEY_BRASS',v2,f,[m.m],KEY,colr=np.stack([cav,edg,wear],1))

    def yarnmat(name,lightc,midc,darkc,turns,rough,dirt):
        m=Nt(name); M=m.math; O=m.n('TexCoord').outputs['Object']; s=m.sep(m.attr('col')); uv=m.n('SeparateXYZ'); m.set(uv.inputs[0],m.n('TexCoord').outputs['UV']); big=m.noise(O,90,4,.6)
        a=M('MULTIPLY_ADD',uv.outputs[0],.42,M('MULTIPLY',uv.outputs[1],float(turns))); tw=m.n('CombineXYZ'); m.set(tw.inputs[0],a); m.set(tw.inputs[1],M('MULTIPLY',uv.outputs[0],.05)); st=m.noise(tw.outputs[0],7,4,.7); w=M('SINE',M('MULTIPLY',a,6.28318)); hh=M('ADD',M('MULTIPLY',w,.30),st)
        c=m.mix(m.rng(s[0],.05,.75),darkc,midc); c=m.mix(M('MULTIPLY',m.rng(M('ADD',M('MULTIPLY',s[1],.5),M('MULTIPLY',st,.6)),.35,.85),m.rng(s[0],.3,1.)),c,lightc); c=m.mix(M('MULTIPLY',m.rng(big,.47,.70),dirt),c,(.045,.028,.020,1)); m.P(Base_Color=c,Roughness=rough,Specular_IOR_Level=.22,Sheen_Weight=.25,Sheen_Roughness=.45,Sheen_Tint=lightc,Normal=m.bump(hh,.00007,.9)); return m.m
    rs=yarnmat('KEY_红棉绳',(.42,.060,.040,1),(.25,.016,.014,1),(.050,.004,.005,1),2,.88,.55); hs=yarnmat('KEY_麻绳',(.50,.375,.215,1),(.33,.225,.115,1),(.075,.045,.022,1),3,.82,.35)
    def fuzzmat(name,a,b):
        m=Nt(name); s=m.sep(m.attr('col')); tr=m.n('BsdfTranslucent'); c=m.mix(s[1],a,b); m.P(Base_Color=c,Roughness=.7,Specular_IOR_Level=.3); m.set(tr.inputs[0],c); x=m.n('MixShader'); x.inputs[0].default_value=.45; m.t.links.new(m.p.outputs[0],x.inputs[1]); m.t.links.new(tr.outputs[0],x.inputs[2]); m.t.links.new(x.outputs[0],m.o.inputs[0]); return m.m
    rf=fuzzmat('KEY_红绒',(.26,.020,.016,1),(.55,.12,.085,1)); hf_=fuzzmat('KEY_麻绒',(.36,.25,.13,1),(.66,.53,.34,1))
    for a,o1,o2,ma,mf,pa in(('string','KEY_STRING','KEY_FUZZ',rs,rf,KEY),('tag_lie','TAG_TWINE','TAG_TWINE_FUZZ',hs,hf_,TAG),('tag_hang','TAG_HANG','TAG_HANG_FUZZ',hs,hf_,TAG)):
        d=np.load(W_+a+'.npz'); q=np.load(W_+a+'_fuzz.npz'); A=mesh(o1,d['v'],d['f'],[ma],pa,d['uv'],d['col']); B=mesh(o2,q['v'],q['f'],[mf],pa,None,q['col'])
        if a=='tag_hang': A.hide_render=B.hide_render=A.hide_viewport=B.hide_viewport=True

    def paper(name,colf,mapf,trans,dist,spec,transmap=False,back=False):
        m=Nt(name); M=m.math; c=m.img(colf); s=m.sep(m.img(mapf,True)); fine=m.noise(m.n('TexCoord').outputs['Object'],5200,3,.6); nrm=m.bump(M('ADD',s[0],M('MULTIPLY',fine,.05)),dist*(-1 if back else 1),1.); m.P(Base_Color=c,Roughness=s[1],Specular_IOR_Level=spec,Normal=nrm)
        if trans:
            t=m.n('BsdfTranslucent'); m.set(t.inputs[0],m.mix(1.,c,(1,.90,.70,1),'MULTIPLY')); m.set(t.inputs['Normal'],nrm); x=m.n('MixShader'); m.set(x.inputs[0],M('MULTIPLY',s[2],trans) if transmap else trans); m.t.links.new(m.p.outputs[0],x.inputs[1]); m.t.links.new(t.outputs[0],x.inputs[2]); m.t.links.new(x.outputs[0],m.o.inputs[0])
        return m.m
    pe=Nt('KEY_纸边'); pe.P(Base_Color=(.60,.50,.33,1),Roughness=.9,Specular_IOR_Level=.2); te=Nt('KEY_牌边'); te.P(Base_Color=(.50,.35,.19,1),Roughness=.9,Specular_IOR_Level=.2)
    d=np.load(W_+'slip.npz'); so=mesh('SLIP_PAPER',d['v'],d['f'],[paper('KEY_寄存单','slip_col.jpg','slip_map.jpg',.72,.00026,.26,True),paper('KEY_寄存单背','slip_back.jpg','slip_map.jpg',.72,.00022,.24,True,True),pe.m],SLIP,d['uv'],None,d['mi'])
    d=np.load(W_+'tag.npz'); tf,tb=paper('KEY_吊牌','tag_col.jpg','tag_map.jpg',0,.00030,.30),paper('KEY_吊牌背','tag_back.jpg','tag_map.jpg',0,.00020,.28,False,True); to=mesh('TAG_CARD',d['v'],d['f'],[tf,tb,te.m],TAG,d['uv'],None,d['mi'])

    tv=d['v']; N=len(tv)//2; kd=KDTree(N); [kd.insert((tv[i][0],tv[i][1],0),i) for i in range(N)]; kd.balance(); sheets=[so,to]
    for nm,sg in(('tagp1',1),('tagp2',-1)):
        w=np.load(W_+nm+'.npz'); vv=w['v'].copy(); M_=len(vv)//2
        for i in range(M_):
            q=kd.find_n((vv[i][0],vv[i][1],0),4); ww=[1/(r_[2]+.02) for r_ in q]; k=0 if sg>0 else N; zz=sum(a*tv[r_[1]+k][2] for a,r_ in zip(ww,q))/sum(ww); r=math.hypot(vv[i][0]+48,vv[i][1]+.2); t=.20*min(1,max(.15,(8.32-r)/.35))
            vv[i][2]=zz+(t if sg>0 else .02); vv[i+M_][2]=zz+(-.02 if sg>0 else -t)
        sheets.append(mesh('TAG_EYELET' if sg>0 else 'TAG_EYELET_BACK',vv,w['f'],[tf,tb,te.m],TAG,w['uv'],None,w['mi']))
    for ob in sheets:
        me=ob.data; mm=np.zeros(len(me.polygons),'int32'); me.polygons.foreach_get('material_index',mm); a=me.attributes.get('sharp_edge') or me.attributes.new('sharp_edge','BOOLEAN','EDGE'); lp=np.zeros(len(me.loops),'int32'); me.loops.foreach_get('edge_index',lp); lp=lp.reshape(-1,3); e2=np.zeros(len(me.edges),bool); top=e2.copy(); e2[lp[mm==2].ravel()]=1; top[lp[mm<2].ravel()]=1; a.data.foreach_set('value',e2&top)
    bpy.data.orphans_purge(do_recursive=True); bpy.context.view_layer.update()
    for e in(KEY,SLIP,TAG):
        for o in e.children: c=np.array([Vector(b) for b in o.bound_box]); print(o.name,len(o.data.polygons),'min',(c.min(0)*1000).round(2),'max',(c.max(0)*1000).round(2))
    print('tris',sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in col.all_objects if o.type=='MESH')); bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True); print('MB',os.path.getsize(OUT)/1e6)
if __name__=='__main__': build() if bpy else prep()
