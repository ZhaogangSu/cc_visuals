"""render script"""
import numpy as np,os,random
from PIL import Image,ImageDraw,ImageFont,ImageFilter
H=os.path.dirname(os.path.abspath(__file__)); FD=os.path.join(H,'..','..','fonts'); R=random.Random(7); N=np.random.RandomState(7)
f=lambda n,s:ImageFont.truetype(os.path.join(FD,n),int(s))
def nz(w,h,c,o=4):
    a=np.zeros((h,w),np.float32);k=1;t=0
    for i in range(o):
        q=max(2,c/2**i);g=N.rand(int(h/q)+2,int(w/q)+2).astype(np.float32);a+=k*np.asarray(Image.fromarray(g).resize((w,h),Image.BICUBIC));t+=k;k*=.55
    return a/t

W,Hh=2140,640; m=Image.new('L',(W,Hh),0); d=ImageDraw.Draw(m); S='NotoSansSC-Regular.otf'; B='NotoSansSC-Bold.otf'
d.text((90,52),'张 数',font=f(S,34),fill=255,anchor='lm'); d.text((1010,52),'预 置',font=f(S,34),fill=255,anchor='lm'); d.text((90,592),'智能点钞机',font=f(B,44),fill=255,anchor='lm'); d.text((420,594),'额定电压 110V  60Hz',font=f(S,26),fill=170,anchor='lm')
d.rounded_rectangle((60,90,1360,540),30,outline=150,width=4); d.text((2010,150),'运行',font=f(S,26),fill=230,anchor='mm')
for i,(x,y,t) in enumerate(((1500,120,'预置'),(1660,120,'累加'),(1820,120,'鉴伪'),(1500,290,'清零'),(1660,290,'连续'),(1820,290,'清分'))): d.text((x,y+76),t,font=f(S,30),fill=235,anchor='mm')
d.text((1780,592),'启动 / 停止',font=f(S,30),fill=235,anchor='mm')
a=np.asarray(m,np.float32); w=np.clip((nz(W,Hh,90)-.36)*5,.25,1)*np.clip((nz(W,Hh,7,2)-.2)*4,.35,1); Image.fromarray((a*w).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.8)).save(H+'/counter_labels.jpg',quality=88)

A=Image.new('RGB',(1024,1024),(200,190,160))
def paper(w,h,c): n=nz(w,h,120)[...,None]*.22+nz(w,h,6,2)[...,None]*.06+.80; return Image.fromarray(np.clip(np.array(c,np.float32)*n,0,255).astype(np.uint8))
def smudge(i,k=.35):
    a=np.asarray(i,np.float32);w,h=i.size;s=np.clip((nz(w,h,70)-.55)*4,0,1)[...,None]*k;return Image.fromarray((a*(1-s)+np.array((70,52,34))*s).astype(np.uint8))
i=paper(512,256,(236,228,205));d=ImageDraw.Draw(i);d.rectangle((14,14,498,242),outline=(40,70,130),width=5);d.text((250,132),'3号机',font=f('LiuJianMaoCao-Regular.ttf',170),fill=(28,30,52),anchor='mm');A.paste(smudge(i.filter(ImageFilter.GaussianBlur(1))),(0,0))
i=paper(512,256,(226,176,40));d=ImageDraw.Draw(i);d.polygon([(70,40),(20,130),(120,130)],outline=(20,18,14),width=9);d.text((70,104),'!',font=f(B,64),fill=(20,18,14),anchor='mm');d.text((140,58),'注 意',font=f(B,58),fill=(20,18,14),anchor='lm');d.text((140,122),'转动时请勿伸手',font=f(S,42),fill=(20,18,14),anchor='lm');d.text((26,196),'清洁前先拔掉电源插头',font=f(S,42),fill=(20,18,14),anchor='lm');A.paste(smudge(i.filter(ImageFilter.GaussianBlur(1)),.5),(512,0))
i=paper(512,512,(238,234,222));d=ImageDraw.Draw(i)
for k,t in enumerate(('先掸灰','旧票慢一点','卡住先关机')): d.text((40+R.randint(-8,8),110+k*140),t,font=f('LiuJianMaoCao-Regular.ttf',118),fill=(30,36,80),anchor='lm')
A.paste(smudge(i.filter(ImageFilter.GaussianBlur(1))),(0,512))
i=paper(512,512,(214,210,198));d=ImageDraw.Draw(i);d.text((30,50),'合 格 证',font=f(B,52),fill=(40,40,44),anchor='lm')
for k,t in enumerate(('品名  点钞机','检验员  07','出厂日期  2009.03')): d.text((30,150+k*80),t,font=f(S,40),fill=(60,60,64),anchor='lm')
for k in range(60): d.rectangle((30+k*7,400,30+k*7+R.choice((2,3,5)),480),fill=(40,40,44))
A.paste(smudge(i.filter(ImageFilter.GaussianBlur(1)),.5),(512,512)); A.save(H+'/counter_stickers.jpg',quality=88)
