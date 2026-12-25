
from PIL import Image,ImageDraw,ImageFont
F='/home/user/vrcg/cluster/fonts/';W,H=880,1800
im=Image.new('RGB',(W,H));d=ImageDraw.Draw(im)
for y in range(H):
    k=y/H;d.line([(0,y),(W,y)],fill=(int(16+20*k),int(58+40*(1-k)),int(74+46*(1-k))))
def t(s,y,h,f='NotoSansSC-Regular.otf',c=(255,255,255)):
    d.text((W/2,y),s,font=ImageFont.truetype(F+f,h),fill=c,anchor='mm')
d.text((60,52),'1:56',font=ImageFont.truetype(F+'NotoSansSC-Bold.otf',44),fill=(255,255,255),anchor='lm')
for i in range(4):d.rounded_rectangle((690+i*18,64-10-i*7,702+i*18,66),3,fill=(255,255,255) if i<2 else (110,140,150))
d.rounded_rectangle((780,38,836,66),8,outline=(255,255,255),width=3);d.rectangle((785,43,803,61),fill=(255,255,255))
t('正在拨号',250,84,c=(190,226,232));t('卡莱尔酒店',420,158,'NotoSansSC-Bold.otf');t('总机',610,150,'NotoSansSC-Bold.otf')
t('曼哈顿　东76街',760,56,c=(170,206,214)) if False else None
for i,s in enumerate(('静音','键盘','免提')):
    x=170+i*270;d.ellipse((x-88,1010-88,x+88,1010+88),fill=(52,104,120));t2=ImageFont.truetype(F+'NotoSansSC-Regular.otf',46);d.text((x,1010),s,font=t2,fill=(235,245,248),anchor='mm')
d.ellipse((W/2-125,1430-125,W/2+125,1430+125),fill=(226,44,40))
d.arc((W/2-68,1412-20,W/2+68,1412+88),200,340,fill=(255,255,255),width=30)
im.save('dial.png')
