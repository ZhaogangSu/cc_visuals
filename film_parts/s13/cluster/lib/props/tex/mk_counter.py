"""render script"""
import os,math
HE=os.path.dirname(os.path.abspath(__file__))+'/'; FT=HE+'../../../fonts/'
AR='/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'; HS=FT+'NotoSansSC-Bold.otf'; HW=FT+'ZhiMangXing-Regular.ttf'
PW,PH=236,74; WINS=[(-62,8,62,26),(20,8,44,20)]; BT=[(66,20,'启 动'),(94,20,'清 零'),(66,-2,'预 置'),(94,-2,'累 加'),(66,-24,'荧 光'),(94,-24,'磁 性')]
if __name__=='__main__':
    import numpy as np
    from PIL import Image,ImageDraw,ImageFont,ImageFilter
    r=np.random.default_rng(8)
    def noise(w,h,cell,seed,oct=5):
        q=np.random.default_rng(seed); a=0;t=0;k=1
        for i in range(oct):
            c=max(2,cell/2**i); g=q.random((int(h/c)+3,int(w/c)+3)); b=np.asarray(Image.fromarray((g*255).astype('uint8')).resize((int(g.shape[1]*c)+1,int(g.shape[0]*c)+1),Image.BICUBIC),float)[:h,:w]/255; a=a+b*k; t+=k; k*=.6
        return a/t
    K=16; W,H=PW*K,PH*K; X=lambda x:(x+PW/2)*K; Y=lambda y:(PH/2-y)*K; im=Image.new('RGB',(W,H),(52,66,82)); d=ImageDraw.Draw(im); F=lambda p,m: ImageFont.truetype(p,int(m*K))
    d.rectangle((0,0,W,H*.5),fill=(56,71,88)); d.rectangle((0,Y(-30),X(48),Y(-31)),fill=(170,60,40))
    for x,y,w,h in WINS: d.rounded_rectangle((X(x-w/2-2),Y(y+h/2+2),X(x+w/2+2),Y(y-h/2-2)),26,fill=(176,176,168)); d.rounded_rectangle((X(x-w/2),Y(y+h/2),X(x+w/2),Y(y-h/2)),18,fill=(20,7,8))
    T=lambda t,x,y,m,p=HS,c=(214,212,200),a='mm': d.text((X(x),Y(y)),t,font=F(p,m),fill=c,anchor=a)
    T('计 数',-62,27,4); T('预 置',20,24,4); T('顺钞',-104,-20,8.5); T('SHUNCHAO',-73,-21,4.6,AR); T('SC-118A 智能点钞机',-24,-21,4.2); T('BANKNOTE COUNTER',-24,-27,2.4,AR)
    for x,y,t in BT:
        c=(150,44,34) if t[0]=='启' else (186,186,176); d.rounded_rectangle((X(x-11.5),Y(y+7),X(x+11.5),Y(y-7)),40,fill=c,outline=(30,34,40),width=6); T(t,x,y,4.4,HS,(236,232,220) if t[0]=='启' else (32,34,40))
    A=np.asarray(im.filter(ImageFilter.GaussianBlur(.8)),float); yy,xx=np.mgrid[0:H,0:W]; n=noise(W,H,60,2); nb=noise(W,H,500,3)
    A=A*(1+(nb-.5)*.22)[...,None]
    for x,y,s in((66,20,1.),(94,20,.75),(66,-2,.35),(94,-2,.2)):
        q=np.exp(-(((xx-X(x+1))/(8*K))**2+((yy-Y(y-1))/(5*K))**2)*1.2)*s; m=np.clip((q-(1-n)*.62)*9,0,1)[...,None]; A=A*(1-m)+np.array([150,142,126])*m; h=np.exp(-(((xx-X(x))/(14*K))**2+((yy-Y(y))/(10*K))**2))*s*np.clip(n*1.7-.4,0,1); A*=(1-h*.35)[...,None]
    e=np.clip(1-np.minimum.reduce([xx,W-xx,yy,H-yy])/K/3.2,0,1)*np.clip(n*2-.7,0,1); A=A*(1-e[...,None])+np.array([132,126,112])*e[...,None]
    Image.fromarray(np.clip(A,0,255).astype('uint8')).save(HE+'counter_panel.jpg',quality=84)

    K=20; w,h=62*K,22*K; O=Image.new('RGB',(w,h*4))
    for i,t in enumerate(('1号','2号','3号 卡了拍两下','4号 少一张')):
        A=np.full((h,w,3),(196,186,160),float); big=ImageFont.truetype(HW,int(17*K)); sm=ImageFont.truetype(HW,int(7.0*K)); a,_,b=t.partition(' '); ink=(26,28,52)
        l=Image.new('L',(w,h),0); dl=ImageDraw.Draw(l); dl.text((w*.03 if b else w*.27,h*.5),a,font=big,fill=255,anchor='lm',stroke_width=3)
        if b: dl.text((w*.42,h*.56),b,font=sm,fill=235,anchor='lm',stroke_width=1)
        l=l.rotate(r.uniform(-2.5,2.5)); m=np.asarray(l.filter(ImageFilter.GaussianBlur(2.2)),float)/255; yy,xx=np.mgrid[0:h,0:w]; we=(np.sin(xx*math.tau/7)*.5+np.sin(yy*math.tau/7)*.5); A*=(1+we*.045)[...,None]; m=np.clip(m*(1.05+we*.12)*(1-.35*np.clip(noise(w,h,60,20+i)*2-1,0,1)),0,1)[...,None]; A=A*(1-m*.93)+np.array(ink)*m*.93
        nn=noise(w,h,90,30+i); g=np.clip(1-np.minimum.reduce([xx,w-xx,yy,h-yy])/K/3.5,0,1)*nn+np.clip(nn-.55,0,1)*1.1; A=A*(1-np.clip(g,0,.8)[...,None]*np.array([.62,.68,.76])); O.paste(Image.fromarray(np.clip(A,0,255).astype('uint8')),(0,h*i))
    O.save(HE+'counter_tape.jpg',quality=86)
    q=Image.new('RGB',(1200,800),(178,176,168)); d=ImageDraw.Draw(q); y=50; d.rectangle((14,14,1186,786),outline=(40,40,44),width=5)
    for t,m in(('顺钞牌 SC-118A 点钞机',74),('电压 220V~ 50Hz   功率 80W',50),('速度 ≥900 张/分',50),('出厂编号 0409-2217',50),('出厂日期 2009.04',50),('合格',50)): d.text((56,y),t,font=ImageFont.truetype(HS,m),fill=(34,34,40)); y+=int(m*1.75)
    A=np.asarray(q,float); n=np.clip(noise(1200,800,120,9)*2-1.0,0,1)[...,None]; Image.fromarray((A*(1-n*.6)+np.array([90,84,72])*n*.5).astype('uint8')).save(HE+'counter_side.jpg',quality=84)
    for f in sorted(os.listdir(HE)):
        if f.startswith('counter_'): print(f,os.path.getsize(HE+f)//1024,'KB')
