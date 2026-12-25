
from PIL import Image,ImageDraw,ImageFont
import os
H=os.path.dirname(os.path.abspath(__file__));F=os.path.join(H,'..','..','..','fonts','NotoSansSC-Regular.otf')
B={'0':(14,17,19,21,25,17,14),'1':(4,12,4,4,4,4,14),'2':(14,17,1,2,4,8,31),'4':(2,6,10,18,31,2,2),'5':(31,16,30,1,1,17,14),'-':(0,0,0,31,0,0,0)}
def num(I,s,x,y):
    for c in s:
        for j,r in enumerate(B[c]):
            for i in range(5):
                if r>>(4-i)&1:I.putpixel((x+i,y+j),255)
        x+=6
def zi(I,s,size,y,th=105):
    f=ImageFont.truetype(F,size);L=Image.new('L',I.size,0);D=ImageDraw.Draw(L);b=D.textbbox((0,0),s,font=f);D.text(((I.width-b[2]+b[0])//2-b[0],y-b[1]),s,font=f,fill=255);I.paste(255,(0,0),L.point(lambda v:255 if v>th else 0))
def top(I):
    D=ImageDraw.Draw(I);w=I.width
    for k in range(4):D.rectangle((2+3*k,6-k-1,3+3*k,6),fill=255)
    D.rectangle((w-14,2,w-4,6),outline=255);D.rectangle((w-12,4,w-8,4),fill=255);D.point((w-3,4),fill=255);D.line((0,8,w,8),fill=255)
a=Image.new('L',(64,80),0);top(a);zi(a,'来电',16,12);zi(a,'妈',29,31);a.save(H+'/tex/lcd1.png')
b=Image.new('L',(72,62),0);top(b);zi(b,'来电',16,12);num(b,'555-0142',12,31);b.save(H+'/tex/lcd2.png')
