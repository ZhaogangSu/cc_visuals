from PIL import Image,ImageDraw,ImageFont
import sys,os
O=os.path.join(os.path.dirname(os.path.abspath(__file__)),'tex');import os;F=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','fonts')+'/';w,h=560,820
I=Image.new('RGB',(w,h),(240,232,214));D=ImageDraw.Draw(I);tv=Image.open(O+'/tv.png').convert('RGB').resize((w-40,360));I.paste(tv,(20,20))
f=ImageFont.truetype(F+'NotoSerifSC-Bold.otf',190);b=D.textbbox((0,0),'1999',font=f);D.text(((w-b[2]+b[0])/2-b[0],392-b[1]),'1999',font=f,fill=(190,24,22))
g=ImageFont.truetype(F+'NotoSerifSC-Bold.otf',40);D.text((30,560),'己卯年',font=g,fill=(60,40,30));D.text((w-150,560),'8 月',font=g,fill=(190,24,22))
s=ImageFont.truetype(F+'NotoSansSC-Bold.otf',24)
for i,c in enumerate('日一二三四五六'):D.text((36+i*72,622),c,font=s,fill=(190,24,22) if i in(0,6) else (50,40,36))
for d in range(1,32):
    i=(d-1)%7;r=(d-1)//7;D.text((36+i*72,654+r*31),str(d),font=s,fill=(190,24,22) if i in(0,6) else (50,40,36))
I.save(O+'/cal.png')
