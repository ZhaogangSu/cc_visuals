"""render script"""
import sys,os,math,numpy as np,cv2
P0=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','props');sys.path.insert(0,os.path.join(P0,'src_papers'))
from hand import Pen,T
OUT=sys.argv[1];a=cv2.imread(os.path.join(P0,'rosado','card_front.png'))[...,::-1].astype('f4')/255;H,W=a.shape[:2];K=W/88.9;MW,MH=88.9,50.8
def nz(cell,seed,o=3):
    r=np.random.default_rng(seed);k=1.;s=np.zeros((H,W),'f4');t=0
    for i in range(o):
        c=max(1.2,cell*K/2**i);s+=k*cv2.resize(r.random((int(H/c)+3,int(W/c)+3)).astype('f4'),(W,H),interpolation=cv2.INTER_CUBIC);t+=k;k*=.55
    s/=t;return np.clip((s-s.mean())/(s.std()*4)+.5,0,1)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
X,Y=np.meshgrid(np.arange(W,dtype='f4')/K,np.arange(H,dtype='f4')/K);C=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4).astype('f4')
pr=ss(.30,.10,C[...,1]);paper=np.array([.76,.33,.41],'f4');C=C*(1-pr[...,None])+pr[...,None]*C;C*=(1+.07*(nz(30,1)-.5)+.05*(nz(.25,2,2)-.5))[...,None]
wear=ss(.62,.76,nz(9,6,4)*.6+nz(.6,7)*.4)*pr*.55;C=C*(1-wear[...,None])+wear[...,None]*paper
h=(nz(.3,3,2)-.5)*.12;ro=np.full((H,W),.50,'f4')-.10*pr

P=Pen(W,H,K,int(os.environ.get('SEED','41')));P.text((56.0,39.4),'Yadira',h=7.5,cur=False,slant=.10,w=.56,kind='ball',press=1.4,dry=.06,jit=1.0,rise=.03,sp=.7)
m=np.clip(P.M*1.15,0,1.35);g=np.minimum(P.E,1);sp=cv2.GaussianBlur(m,(0,0),.18*K)*ss(.58,.80,nz(3,8))*.6;m2=np.clip(m+sp+.05*cv2.GaussianBlur(m,(0,0),.25*K),0,1.5);C*=T(m2,(.030,.045,.26));h-=.8*cv2.GaussianBlur(g,(0,0),.12*K)+.45*cv2.GaussianBlur(g,(0,0),.4*K);ro-=.2*np.minimum(m,1)

for A,B,c,s in((1,.05,45.6,1.),(.75,.66,85.,.8),(.10,1,31.8,.35)):
    q=(A*X+B*Y-c-1.0*(nz(14,int(c)+9)-.5))/math.hypot(A,B);l=np.exp(-(q/.16)**2)*ss(.34,.62,nz(1.2,int(c)+10))*s*(1-.7*np.minimum(m,1));C=C*(1-.7*l[...,None])+np.array([.80,.68,.66],'f4')*.7*l[...,None];h+=.5*np.exp(-(q/.8)**2)*s-.8*l;C*=1-(np.exp(-(q/2.6)**2)*s*.12)[...,None]
e=np.minimum(np.minimum(X,MW-X),np.minimum(Y,MH-Y));co=np.hypot(np.minimum(X,MW-X),np.minimum(Y,MH-Y));w=np.clip(ss(1.0,.0,e+.9*(nz(1.1,20)-.5))*.9+ss(6.,1.,co+3.5*(nz(1.6,21)-.5)),0,1);C=C*(1-.65*w[...,None])+np.array([.78,.66,.62],'f4')*.65*w[...,None];ro+=.25*w;h+=.35*w*(nz(.35,22)-.5)
gr=ss(.54,.82,nz(17,23,4))*.24+np.exp(-e/2.2)*.15;C*=1-gr[...,None]*np.array([.42,.55,.62],'f4');ro-=.14*ss(.55,.8,nz(12,24))
def finger(cx,cy,ang,seed,st):
    global C,ro
    x,y=X-cx,Y-cy;u=x*math.cos(ang)+y*math.sin(ang);v=-x*math.sin(ang)+y*math.cos(ang);r=np.hypot(u/6.6,v/9.2);wv=nz(5,seed);d=np.hypot(u+1.5*(wv-.5),(v-2.5)*.75+2.*(nz(8,seed+1)-.5));rid=ss(-.25,.5,np.sin(d*2*math.pi/.47));k=ss(1.02,.7,r+.35*(wv-.5))*(.30+.70*rid)*ss(.22,.62,nz(2.4,seed+2))*st
    C*=1-k[...,None]*(1-np.array([.12,.085,.055],'f4'));ro-=.10*k
finger(12.5,40.5,.45,60,.45);finger(80.5,9.5,-.5,70,.28)
os.makedirs(OUT,exist_ok=True);s=np.clip(C,0,1);s=np.where(s<=.0031308,s*12.92,1.055*s**(1/2.4)-.055);cv2.imwrite(f'{OUT}/card.jpg',(s[...,::-1]*255).astype('u1'),[1,90]);D=np.stack([np.clip(.5+h*.28,0,1),np.clip(ro,.2,1),np.zeros_like(h)],-1);cv2.imwrite(f'{OUT}/card_d.jpg',(D[...,::-1]*255).astype('u1'),[1,90]);print('名片',s.shape,os.path.getsize(f'{OUT}/card.jpg')//1000)
