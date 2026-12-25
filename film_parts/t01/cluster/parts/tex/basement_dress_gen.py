"""render script"""
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import numpy as np,os,random
H=os.path.dirname(os.path.abspath(__file__)); FT=os.path.join(H,'..','..','fonts'); R=random.Random(5)
def paper(w,h,c,seed):
    r=np.random.RandomState(seed); a=np.ones((h,w,3))*np.array(c)
    for s,k in((4,3),(24,5),(120,12),(300,16)):
        n=np.asarray(Image.fromarray((r.rand(max(2,h//s+2),max(2,w//s+2))*255).astype('uint8')).resize((w,h),Image.BICUBIC),float)/255-.5; a+=n[...,None]*k*np.array([1,1.05,1.35])
    y,x=np.mgrid[0:h,0:w]; d=np.minimum(np.minimum(x,w-x)/w,np.minimum(y,h-y)/h); a-=(np.clip(.05-d,0,1)/.05)[...,None]*np.array([26,32,44]); return a
def stain(a,cx,cy,rad,seed,k=.16):
    h,w=a.shape[:2]; y,x=np.mgrid[0:h,0:w]; t=np.arctan2(y-cy,x-cx); q=rad*(1+.10*np.sin(t*3+seed)+.05*np.sin(t*7+seed*2)); d=np.hypot(x-cx,y-cy)/q; m=np.clip(1-d,0,.12)/.12*.35+np.exp(-((d-1)/.025)**2); return a*(1-k*np.clip(m,0,1)[...,None]*np.array([.55,.8,1.25]))
def ink(a,draw,col,blur=.7,op=.9):
    h,w=a.shape[:2]; m=Image.new('L',(w,h),0); draw(ImageDraw.Draw(m)); m=np.asarray(m.filter(ImageFilter.GaussianBlur(blur)),float)/255*op; r=np.random.RandomState(9).rand(h,w)*.22+.80; return a*(1-(m*r)[...,None])+np.array(col)*(m*r)[...,None]
F=lambda n,s: ImageFont.truetype(os.path.join(FT,n),s)
def lines(d,L,x,y,f,dy):
    for i,(a,b) in enumerate(L):
        yy=y+i*dy+R.randint(-6,6); d.text((x+R.randint(-8,8),yy),a,fill=255,font=f); d.text((x+500+R.randint(-14,14),yy+R.randint(-5,5)),b,fill=255,font=f)
w,h=900,1240; a=paper(w,h,(214,203,172),1); a=stain(a,650,980,150,2); a=stain(a,210,300,90,5,.10)
f=F('ZhiMangXing-Regular.ttf',88); a=ink(a,lambda d:d.text((250,60),'今日菜价',fill=255,font=F('ZhiMangXing-Regular.ttf',128)),(150,28,22))
a=ink(a,lambda d:lines(d,[('大白菜','18 一箱'),('娃娃菜','24 一箱'),('小葱','11 一把'),('生姜','32 一袋'),('青萝卜','15 一箱'),('冬瓜','9 一只'),('豆芽','7 一袋')],80,250,f,112),(28,30,46))
def strike(d): d.line([(570,430),(690,412),(800,424)],fill=255,width=7); d.text((720,340),'22',fill=255,font=F('ZhiMangXing-Regular.ttf',80)); d.text((90,1070),'欠账不收 月底清',fill=255,font=F('ZhiMangXing-Regular.ttf',92))
a=ink(a,strike,(150,28,22)); a[:,[448,449,450]]*=.90; a[[618,619,620],:]*=.91
Image.fromarray(np.clip(a,0,255).astype('uint8')).save(H+'/basement_dress_price.jpg',quality=88)
w,h=600,840; a=paper(w,h,(222,214,190),3); a=ink(a,lambda d:d.rectangle((0,0,w,120),fill=255),(150,24,20),1.2,.94); a=ink(a,lambda d:(d.text((170,190),'30',fill=255,font=F('NotoSerifSC-Bold.otf',260)),d.text((185,600),'星期六',fill=255,font=F('NotoSerifSC-Bold.otf',76)),d.text((90,720),'宜 收账  忌 出行',fill=255,font=F('NotoSerifSC-Regular.otf',52))),(20,66,42)); a=stain(a,420,620,110,7,.12)
Image.fromarray(np.clip(a,0,255).astype('uint8')).save(H+'/basement_dress_cal.jpg',quality=88)
