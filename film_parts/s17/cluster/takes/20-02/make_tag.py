"""render script"""
import sys,random,os
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
import numpy as np
F=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../fonts/'); W,H=2100,1432; r=np.random.default_rng(20)
def nz(s,a): return np.asarray(Image.fromarray((r.random((H//s+2,W//s+2))*255).astype('uint8')).resize((W,H),Image.BICUBIC),float)/255*a
n=nz(300,.16)+nz(60,.07)+nz(9,.05)+nz(2,.05); fib=np.asarray(Image.fromarray((r.random((H//3+1,W//40+1))*255).astype('uint8')).resize((W,H),Image.BICUBIC),float)/255*.06
base=np.stack([(c*(.80+n+fib)) for c in(214,178,126)],-1).clip(0,255).astype('uint8'); im=Image.fromarray(base)
ink=Image.new('L',(W,H),0); d=ImageDraw.Draw(ink); red=Image.new('L',(W,H),0); e=ImageDraw.Draw(red)
f=lambda n,s:ImageFont.truetype(F+n,s)
B=f('NotoSerifSC-Bold.otf',330); d.text((560,330),'福州',font=B,fill=255,anchor='mm',stroke_width=4); d.text((1540,330),'纽约',font=B,fill=255,anchor='mm',stroke_width=4)
d.line((930,340,1090,340),fill=255,width=30); d.polygon([(1070,280),(1070,400),(1170,340)],fill=255)
d.line((110,560,W-110,560),fill=235,width=9); g=f('NotoSansSC-Bold.otf',127); g=f('NotoSansSC-Bold.otf',184)
for t,y in(('长乐寿品店',686),('布鲁克林第八大道',900)): d.text((W/2,y),t,font=g,fill=255,anchor='mm')
d.line((110,1022,W-110,1022),fill=235,width=9)
e.text((W/2,1178),'$12,000',font=f('NotoSerifSC-Bold.otf',270),fill=255,anchor='mm',stroke_width=5)
d.rectangle((60,60,W-60,H-60),outline=220,width=10)
wear=Image.fromarray(((nz(4,1)*.5+nz(14,1)*.5)*255).astype('uint8')).point(lambda v:0 if v<44 else min(255,(v-44)*12))
for l,c in((ink,(26,20,17)),(red,(150,16,12))): im.paste(Image.new('RGB',(W,H),c),(0,0),ImageChops.multiply(l.filter(ImageFilter.GaussianBlur(1.6)),wear).point(lambda v:int(v*.94)))
im.save(sys.argv[1],quality=88)
