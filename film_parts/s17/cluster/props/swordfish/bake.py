"""render script"""
import sys,os,types,math
sys.modules.setdefault('bpy',types.ModuleType('bpy')); H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.dirname(H))
import numpy as np
from scipy.ndimage import map_coordinates,gaussian_filter as gf
from PIL import Image,ImageDraw,ImageFont
import swordfish as S
ss=S.ss; q=int(sys.argv[1]) if len(sys.argv)>1 and sys.argv[1].isdigit() else 1; LAT=[np.random.RandomState(k).rand(256,256).astype('f4') for k in range(6)]
def vn(x,y,k=0): return map_coordinates(LAT[k%6],[np.mod(x+k*17.3,256),np.mod(y+k*31.7,256)],order=1 if 0 else 3,mode='grid-wrap',prefilter=False)
def fb(x,y,f,o=4,k=0,g=.55):
    s=0;a=1;t=0
    for i in range(o): s=s+a*vn(x*f*2**i,y*f*2**i,k+i); t+=a; a*=g
    return np.clip((s/t-.5)*2.1+.5,0,1)
L=lambda c:np.array(c,'f4')
def mx(a,b,t): return a+(b-a)*t[...,None]
def srgb(c): c=np.clip(c,0,1); return np.where(c<.0031308,c*12.92,1.055*c**(1/2.4)-.055)
def save(a,f,ql=88): p=os.path.join(H,f); Image.fromarray((np.clip(a,0,1)*255+.5).astype('u1')).save(p+'.tmp','JPEG',quality=ql,subsampling=0); os.replace(p+'.tmp',p)
R=np.random.RandomState(4)

SC=[(R.uniform(-1,.9),R.uniform(-.12,.42),0,0,R.uniform(.25,.9),R.uniform(.25,.9)) for _ in range(150)]; SC=[(a,b,a+R.normal()*.07,b+R.normal()*.02,w,k) for a,b,_,_,w,k in SC]
for x0,s0,n in((-.16,.055,5),(.22,.19,4),(-.38,.16,6),(.02,.10,4)):
    an=R.uniform(-.5,.5); SC+=[(x0+i*.004,s0+i*.007,x0+i*.004+.12*math.cos(an)*R.uniform(.7,1.1),s0+i*.007+.12*math.sin(an),R.uniform(.6,1.5),1.) for i in range(n)]
SC+=[(.0+R.normal()*.12,R.normal()*.05,R.normal()*.12,R.normal()*.05,.3,.5) for _ in range(30)]
def lines(xm,sm,wpx,hpx,fx,fs):
    im=Image.new('L',(wpx,hpx),0); d=ImageDraw.Draw(im); r=np.random.RandomState(1)
    for a,b,c,e,w,k in SC:
        n=14; t=np.linspace(0,1,n); px=fx(a+(c-a)*t); py=fs(b+(e-b)*t+np.sin(t*3)*.003*r.normal()); wd=w*.001*fx.k
        for i in range(n-1):
            if abs(py[i+1]-py[i])>hpx/2: continue
            ww=max(1,int(round(wd*math.sin((i+.7)/n*math.pi)))); d.line([(px[i],py[i]),(px[i+1],py[i+1])],fill=int(255*k*min(1,wd)*r.uniform(.5,1)),width=ww)
    return np.asarray(im,'f4')/255
def skin(x,th,ln):
    thw=np.mod(th+np.pi,2*np.pi)-np.pi; w=S.col(3,x).astype('f4'); bot=S.col(2,x); a,b=S.surf0(x,th); D=(-np.cos(thw)).astype('f4'); r=np.maximum((np.abs(bot)+w)*.5,.004); ths=np.mod(th+np.pi/2,2*np.pi)-np.pi/2; s=ths*r
    s=s.astype('f4'); x=x.astype('f4'); str_=fb(x*.22,s,34,4,1); blot=fb(x,s,9,5,2); fine=fb(x*.3,s,170,3,3); pit=fb(x,s,420,2,4); head=ss(.60,.68,x)*(1-ss(.93,1.05,x))
    e=D+.16*(blot-.5)+.30*(str_-.5)-.10*head; dk=ss(-.82,-.50,e); dk2=ss(-.66,-.36,e)
    c=mx(L((.50,.50,.51)),L((.135,.122,.115)),dk); c=mx(c,mx(L((.013,.021,.036)),L((.055,.038,.022)),ss(.35,.75,fb(x*.4,s,8,4,4))*.75),dk2); br=ss(.45,.75,fb(x*.5,s,17,4,5)); c=mx(c,c*L((1.16,1.0,.86)),br*.6)
    sil=(1-dk2)*(.55+.45*str_)*(1-.4*br)
    c=c*(.84+.32*fine)[...,None]; mott=ss(.55,.72,fb(x,s,48,4,3)); c=mx(c,c*.62,mott*.14*(1-dk*.5)); spk=ss(.70,.82,pit); c=mx(c,c*.55,spk*.10)

    pk=ss(.60,.80,fb(x,s,13,4,0))*(1-dk2); c=mx(c,c*L((1.10,.78,.76)),pk*.22)
    rub=ss(.60,.86,fb(x*.4,s,21,5,4))*ss(.45,.70,fb(x*.12,s,150,4,2)); c=mx(c,L((.24,.23,.225)),rub*.30)

    ck=head*np.exp(-((np.abs(thw)-.95)/.55)**2)*ss(.35,.6,fb(x*.8+s*.6,s-x*.3,60,4,1)); c=mx(c,L((.50,.43,.42)),ck*.62)

    sw=ss(.98,1.12,x); c=mx(c,mx(L((.030,.026,.024)),L((.13,.105,.080)),fb(x*.15,s,150,4,2)),sw*.92)
    h=.5+.05*(fine-.5)*2+.07*(fb(x*.12,s,60,3,3)-.5)*2; ro=.52+.25*(blot-.5)+.22*rub-.10*sil
    c=mx(c,L((.40,.37,.36)),ln*.75); h=h-.30*ln; ro=ro+.15*ln

    for x0,t0,rr in((-.255,.98,.024),(-.68,1.35,.019),(.345,2.0,.026),(-.02,1.42,.021)):
        d=np.hypot(x-x0,(thw-t0)*.145*1.25)/rr; d=d+.12*(fb(x,s,70,3,1)-.5); i=1-ss(.80,.95,d); c=mx(c,mx(L((.30,.27,.265)),L((.16,.13,.13)),fb(x,s,160,3,2)),i*.85); c=mx(c,c*.35,np.exp(-((d-.97)/.10)**2)); h=h-.32*i*(1-.5*np.clip(d,0,1)**2)+.10*np.exp(-((d-1.12)/.12)**2)

    net=ss(.55,.8,fb(x,s,6,3,5)); g=np.maximum(np.exp(-((np.mod((x+s*1.1)/.052,1)-.5)/.022)**2),np.exp(-((np.mod((x-s*1.1)/.052,1)-.5)/.022)**2))*net*(1-head); h=h-.05*g; c=mx(c,c*.72,g*.3)

    for x0,sl in((-.905,.018),(-.919,-.010)):
        u=(x-x0-sl*np.cos(th+.6))/.0062; tw=.5+.5*np.sin((s*1.0+x*1.2)*900); m=np.exp(-u*u*.8); c=mx(c,L((.33,.235,.215))*(.55+.6*tw)[...,None],m*.75); h=h+.16*m*(tw-.5); c=mx(c,c*.6,np.exp(-((np.abs(u)-1.6)/.5)**2)*.6)

    db=np.abs(b-S.bc(x))*1; ven=(np.abs(thw)<1)*S.cutwin(x); c=mx(c,c*L((1.05,.74,.71)),np.exp(-db/.012)*ven*.55*fb(x,s,40,3,2));

    rg=np.exp(-(b/.0075)**2)*(np.abs(thw)<1)*S.ridgew(x); c=mx(c,c*1.28+.015,rg*.75); ro=ro-.12*rg; sil=np.clip(sil+.15*rg,0,1); ed=np.exp(-((np.abs(b)-.019)/.006)**2)*(np.abs(thw)<1)*S.ridgew(x); c=mx(c,c*.70,ed*.7)

    return c,np.stack([np.clip(h,0,1),np.clip(ro,.08,1),np.clip(sil,0,1)],-1)
class FX:
    def __init__(s,k,f): s.k=k; s.f=f
    def __call__(s,v): return s.f(v)
def run(nm,wx,hx,X,TH,fx,fs):
    c=[];d=[];ln=lines(0,0,wx,hx,fx,fs)
    if nm=='hero': ln=np.maximum(ln,0)
    n=8
    for i in range(n):
        s=slice(i*hx//n,(i+1)*hx//n); a,b=skin(X,TH[s,None]*np.ones((1,wx)) if TH.ndim==1 else TH[s],ln[s]) if X.ndim==1 and 0 else skin(np.broadcast_to(X[None],(s.stop-s.start,wx)),TH[s] if TH.ndim==2 else np.broadcast_to(TH[s,None],(s.stop-s.start,wx)),ln[s]); c.append(a);d.append(b)
    save(srgb(np.concatenate(c)),nm+'_col.jpg'); save(np.concatenate(d),nm+'_dat.jpg',90); print(nm,flush=True)
if __name__=='__main__':
    if 'cut' in sys.argv: run=lambda *a:None
    wx,hx=4096//q,2048//q; X=(np.arange(wx)+.5)/wx*3.05-1.15; TH=(1-(np.arange(hx)+.5)/hx)*2*np.pi
    run('body',wx,hx,X,TH,FX(wx/3.05,lambda x:(x+1.15)/3.05*wx),lambda s:(1-np.mod(s/.165/(2*np.pi),1))*hx)
    wx,hx=4096//q,1640//q; X=(np.arange(wx)+.5)/wx*.85-.30; b=(.5-(np.arange(hx)+.5)/hx)*.34; w=S.col(3,X); TH=np.arcsin(np.clip(b[:,None]/w[None],-.97,.97))
    run('hero',wx,hx,X,TH,FX(wx/.85,lambda x:(x+.30)/.85*wx),lambda s:(.5-s/.34)*hx)

    wx,hx=4096//q,512//q; x=(np.arange(wx)+.5)/wx*1.12-.56; out=[]
    for k in(0,1):
        X=np.broadcast_to(x[None],(hx//2,wx)).astype('f4'); d=np.broadcast_to(((np.arange(hx//2)+.5)/(hx//2)*.037)[:,None],X.shape).astype('f4'); d=d+.0009*(fb(X,d,45,3,k)-.5)
        fib=fb(X*1.,d*3.5+X*.6,190,4,1+k); m=fb(X,d*2,30,4,2+k); c=mx(L((.66,.42,.37)),L((.74,.54,.49)),m); c=mx(c,L((.80,.66,.60)),ss(.62,.8,fib)*.6); c=mx(c,L((.42,.16,.13)),ss(.66,.82,fb(X,d*2,75,3,4+k))*.45)
        fw=.0032+.0022*(fb(X,X*0,9,3,1+k)-.35); c=mx(c,L((.83,.79,.72)),1-ss(0,.0007,d-fw)); c=mx(c,L((.10,.095,.10)),1-ss(.0006,.0010,d)); c=mx(c,L((.10,.018,.016)),np.exp(-((d-.0165-.002*(m-.5))/.0032)**2)*.9); c=mx(c,L((.055,.030,.030)),ss(.024,.028,d)); out.append(c)
    save(srgb(np.concatenate([out[1][::-1],out[0][::-1]])),'cut_col.jpg')

    W,Hh=1792//q,928//q; g=np.meshgrid(np.arange(W)/W*.112,np.arange(Hh)/Hh*.058); n=fb(g[0],g[1],60,5,1); fi=fb(g[0]*3,g[1],500,3,2); c=mx(L((.74,.66,.50)),L((.82,.755,.61)),n)*(.90+.18*fi)[...,None]
    wet=ss(.50,.60,fb(g[0],g[1],22,4,3)+.45*ss(.62,1,1-g[0]/.112)*0+.30*ss(.55,1,g[1]/.058)); c=mx(c,c*L((.72,.64,.55)),wet*.75); rim=np.exp(-((wet-.5)/.25)**2); c=mx(c,c*.86,rim*.6)
    ink=Image.new('L',(W,Hh),0); red=Image.new('L',(W,Hh),0); dr=ImageDraw.Draw(ink); dd=ImageDraw.Draw(red); F=os.path.join(H,'..','..','fonts'); ft=lambda f,s:ImageFont.truetype(os.path.join(F,f),int(s*W/1792)); u=W/1792; r=np.random.RandomState(2)
    for y in(255,520,785): dr.line([(90*u,y*u),(1560*u,(y+2)*u)],fill=95,width=max(1,int(3*u)))
    dr.text((95*u,60*u),'FISH',font=ft('NotoSansSC-Bold.otf',58),fill=205); dr.text((95*u,325*u),'WT.',font=ft('NotoSansSC-Bold.otf',58),fill=205); dr.text((95*u,590*u),'$ / LB',font=ft('NotoSansSC-Bold.otf',58),fill=205)
    hw=lambda s:ft('LXGWWenKaiTC-Regular.ttf',s)
    def hand(D_,txt,x,y,s,k=1):
        for ch in txt:
            im=Image.new('L',(int(s*1.6*u)+4,int(s*1.8*u)+4),0); ImageDraw.Draw(im).text((s*.3*u,s*.15*u),ch,font=hw(s),fill=235,stroke_width=max(1,int(k*4*u))); im=im.rotate(r.uniform(-7,7),resample=3); D_.paste(255,(int((x-s*.3)*u),int((y+r.uniform(-9,9)-s*.15)*u)),im); x+=hw(s).getlength(ch)/u*r.uniform(.93,1.02)
    hand(ink,'SWORD',430,42,205); hand(ink,'212',400,300,215); hand(red,'219 lb',880,290,235,1.3); hand(ink,'6.75',480,570,205)
    for k in range(3): dr.line([(385*u,(430+k*22)*u),(610*u,(400-k*9)*u),(800*u,(425+k*13)*u)],fill=230,width=int(11*u))
    sm=lambda im,b:gf(np.asarray(im,'f4')/255,b*u); I=np.maximum(sm(ink,1.2)*(.75+.35*fi),wet*sm(ink,14)*.55); J=np.maximum(sm(red,1.4)*(.75+.35*fi),wet*sm(red,16)*.6); c=mx(c,L((.030,.036,.085)),np.clip(I,0,1)*.93); c=mx(c,L((.42,.030,.025)),np.clip(J,0,1)*.9)
    hol=np.hypot(g[0]-.112*.945,g[1]-.029); c=mx(c,L((.40,.21,.10)),np.exp(-((hol-.0042)/.0016)**2)*.6); c=mx(c,L((.012,.01,.01)),1-ss(.0022,.0025,hol))
    save(srgb(c),'tag_col.jpg',90); save(np.stack([gf(wet,3)*.5+.25*n,wet,n],-1),'tag_dat.jpg',85)
