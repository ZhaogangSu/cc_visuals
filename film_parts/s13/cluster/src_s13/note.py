"""render script"""
import numpy as np
from PIL import Image,ImageFilter
from scipy.ndimage import gaussian_filter as gf,map_coordinates
W,H=1200,512
def fbm(r,sig,seed=None):
    a=sum(gf(r.normal(0,1,(H,W)),s)*s*k for s,k in sig);return (a-a.mean())/a.std()
def rect(x0,y0,x1,y1,soft=2):
    m=np.zeros((H,W));m[int(y0*H):int(y1*H),int(x0*W):int(x1*W)]=1;return gf(m,soft)
def face(seed,back):
    r=np.random.default_rng(seed);Y,X=np.mgrid[0:H,0:W];x,y=X/W,Y/H;pap=np.array([.70,.69,.58]) if not back else np.array([.68,.69,.56]);ink=np.array([.17,.215,.165]) if not back else np.array([.145,.235,.155])
    fib=fbm(r,((1,.3),(3,.4),(20,1)));img=pap*(1+.030*fib[...,None]);den=np.zeros((H,W))
    d=np.minimum.reduce([X,W-1-X,Y,H-1-Y]).astype(float);lace=.5+.5*np.sin(X*.42+2.2*np.sin(Y*.23))*np.sin(Y*.42+2.2*np.sin(X*.23))
    b=(gf(((d>26)&(d<74)).astype(float),1.2));den+=b*(.50+.42*lace)
    for a in(24,76,84):den+=.7*np.exp(-((d-a)/1.6)**2)

    cx=.46 if not back else .5;e=((x-cx)/(.115 if not back else .24))**2+((y-.5)/(.34 if not back else .25))**2;lines=.5+.5*np.sin(Y*1.05+3*gf(r.normal(0,1,(H,W)),14)*14)
    den+=gf((e<1).astype(float),3)*(.42+.22*lines+.10*fbm(r,((26,1),)));den+=.55*np.exp(-((np.sqrt(e)-1.03)/.022)**2)
    bg=gf(((d>86)).astype(float),3);den+=bg*(.10+.10*(.5+.5*np.sin((X+Y)*.55+2*np.sin(X*.02))))

    for q in([(.13,.24,.25,.46),(.70,.56,.86,.74)] if not back else [(.12,.30,.21,.70),(.79,.30,.88,.70)]):den+=rect(*q,4)*(.34+.25*lace)
    if not back:den+=0

    fold=np.zeros((H,W));
    for c in(.5+r.normal(0,.01),.25+r.normal(0,.02),.76+r.normal(0,.02)):
        w=c+.004*gf(r.normal(0,1,(H,W)),(30,1))[:, :1]*30;fold+=np.exp(-((x-w)*W/2.6)**2)*r.uniform(.5,1)
    fold+=np.exp(-((y-.5-.003*np.sin(x*9))*H/2.4)**2)*.7
    cr=np.abs(fbm(r,((9,1),(22,1.5))));cr=np.exp(-(cr/.035)**2)*np.clip(fbm(r,((60,1),))*.5+.4,0,1);wear=np.clip(fbm(r,((3,.6),(30,1)))*.18+.12,0,1)
    den=np.clip(den*(1-wear)*(1-.55*np.clip(fold,0,1))*(1-.35*cr),0,1);den=gf(den,1.1)
    img=img*(1-den[...,None]*.86)+ink*den[...,None]*.86
    soil=np.clip(fbm(r,((40,1),(120,2)))*.5+.35,0,1)*.24+.25*np.exp(-d/40)+.20*np.clip(fold,0,1)+.18*cr;img=img*(1-soil[...,None])+np.array([.27,.215,.14])*soil[...,None]
    a=np.clip(img,0,1);a=np.where(a<=.0031308,a*12.92,1.055*a**(1/2.4)-.055);return Image.fromarray((a*255).astype('u1'))
if __name__=='__main__':
    o='/root/w/ext/crates/out/';face(3,0).save(o+'note_a.jpg',quality=88);face(8,1).save(o+'note_b.jpg',quality=88)
    q=Image.new('RGB',(1200,1024));q.paste(face(3,0),(0,0));q.paste(face(8,1),(0,512));q.save(o+'note_view.jpg',quality=85)
