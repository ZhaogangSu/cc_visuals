"""render script"""
from PIL import Image,ImageDraw,ImageFilter; import numpy as np,sys
W,H=600,1060; im=Image.new('L',(W,H),0); d=ImageDraw.Draw(im)
for x in(165,435): d.polygon([(x,120),(x-105,330),(x-42,330),(x-42,760),(x+42,760),(x+42,330),(x+105,330)],fill=255); d.rectangle((x-42,520,x+42,545),fill=0)
d.rectangle((60,850,540,905),fill=255); d.rectangle((290,850,310,905),fill=0)
r=np.random.RandomState(4); up=lambda n:np.asarray(Image.fromarray((r.rand(n*2,n)*255).astype('u1')).resize((W,H),Image.BICUBIC),float)/255
a=np.asarray(im.filter(ImageFilter.GaussianBlur(3)),float)/255; h=np.asarray(im.filter(ImageFilter.GaussianBlur(26)),float)/255
wear=np.clip((.6*up(6)+.4*up(30)-.30)*4,0,1); spray=(r.rand(H,W)<h*.10)*h
o=np.clip(a*wear*.9+h*.13+spray*.5,0,1); o*=np.minimum(1,np.minimum.outer(np.minimum(np.arange(H),np.arange(H)[::-1]),np.full(W,99))/20); o[:, :12]=0; o[:,-12:]=0
Image.fromarray((o*255).astype('u1')).filter(ImageFilter.GaussianBlur(.8)).save(sys.argv[1])
