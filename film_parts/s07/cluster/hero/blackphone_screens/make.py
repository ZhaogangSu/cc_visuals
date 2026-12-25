"""render script"""
from PIL import Image,ImageDraw,ImageFont
import os
H=os.path.dirname(os.path.abspath(__file__));F='/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
f=lambda s,i=2:ImageFont.truetype(F,s,index=i)
def base(bars=3,batt=2):
    im=Image.new('1',(144,100));d=ImageDraw.Draw(im);d.fontmode='1'
    for i in range(4):
        x=5+i*4;h=3+i*2;d.rectangle((x,12-h,x+2,11),fill=1 if i<bars else 0,outline=1 if i<bars else 0)
        if i>=bars:d.line((x,11,x+2,11),fill=1)
    d.rectangle((122,4,137,11),outline=1);d.rectangle((138,6,139,9),fill=1)
    for i in range(batt):d.rectangle((124+i*5,6,127+i*5,9),fill=1)
    return im,d
def mid(d,y,t,s,i=2):w=d.textlength(t,font=f(s,i));d.text((round((144-w)/2),y),t,font=f(s,i),fill=1)
def idle(t,day):
    im,d=base();mid(d,24,t,38,0);mid(d,70,day,13);d.line((6,16,137,16),fill=1);return im
def call(top,sub,foot):
    im,d=base();d.line((6,16,137,16),fill=1);mid(d,26,top,16);mid(d,50,sub,16);d.line((6,82,137,82),fill=1);mid(d,84,foot,13);return im
for n,im in {**{'idle_'+t.replace(':',''):idle(t,day) for t,day in(('23:10','DEC 30  WED'),('0:33','DEC 31  THU'),('1:55','DEC 31  THU'),('1:56','DEC 31  THU'),('3:00','DEC 31  THU'),('3:29','DEC 31  THU'),('3:30','DEC 31  THU'))},
 'contacts':call('PHONE BOOK','1 ENTRY','CALL'),'calling':call('CALLING...','1 ENTRY','END'),'connected':call('CONNECTED','00:07','END'),'nosignal':call('CALL FAILED','','OK')}.items():im.convert('L').save(f'{H}/{n}.png')
