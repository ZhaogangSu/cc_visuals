"""render script"""
import sys,json,random
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import numpy as np
D=sys.argv[1];F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf',19)
def row(t,w,h):
    c=Image.new('L',(12*len(t),24),0);d=ImageDraw.Draw(c)
    for i,ch in enumerate(t): d.text((12*i+6,19),ch,font=F,fill=255,anchor='ms')
    return c.point(lambda v:255 if v>105 else 0).resize((12*len(t)*w,24*h),0)
def sheet(rows,name,width=640,lead=80,top=300,seed=1):
    """render script"""
    r=random.Random(seed);H=lead+top;hs=[]
    for q in rows: h=int(q*8) if isinstance(q,(int,float)) else 20 if q=='-' else q[2]*24+10; hs.append(h);H+=h
    im=Image.new('L',(width,H),0);y=top;info=[]
    for q,h in zip(rows,hs):
        if q=='-':
            d=ImageDraw.Draw(im)
            for x in range(32,width-32,24): d.rectangle((x,y+8,x+13,y+11),fill=255)
        elif not isinstance(q,(int,float)):
            c=row(q[0],q[1],q[2]);im.paste(c,((width-c.width)//2 if len(q)<4 or q[3]!='L' else 32,y+5))
        info.append((None if isinstance(q,(int,float)) else q if q=='-' else q[0],(H-y-h)/8000,(H-y)/8000));y+=h
    a=np.asarray(im.resize((width*2,H*2),0).filter(ImageFilter.GaussianBlur(.9)),dtype=np.float32)/255
    g=np.random.default_rng(seed);col=np.ones(width*2);
    for _ in range(3): x=g.integers(80,width*2-80);col[x:x+2]*=.55
    band=1-.10*np.repeat(g.random(H*2//6+1),6)[:H*2]
    ink=a*col[None,:]*band[:,None]*(.94+.06*g.random(a.shape))
    base=np.array([.93,.925,.90])[None,None,:]*(1-.03*g.random((H*2,1,1)))
    dark=np.array([.030,.028,.036])[None,None,:]
    rgb=base*(1-ink[...,None])+dark*ink[...,None]
    al=np.ones((H*2,width*2));per=24
    for x in range(width*2):
        k=int(18*abs(((x/per)%1)*2-1))+g.integers(0,2);al[H*2-1-k:,x]=0
    Image.fromarray((np.dstack([rgb,al])*255).astype('uint8')).save(f'{D}/{name}.png',optimize=True)
    return dict(len=H/8000,rows=info)
J={}
J['ticket']=sheet([('4 PAIRS',6,6),('CHOPSTICKS',4,6),20,
 '-',9,('4 CHOCOLATE',4,4),('LAVA CAKE',4,4),9,'-',9,
 ('1 ROAST CHICKEN',3,4),('WHOLE',7,6),9,'-',9,
 ('1 MASHED',4,3),('POTATOES',4,3),9,'-',9,('1 CREAMED',4,3),('SPINACH',4,3),9,'-',9,
 ('1 NY STRIP',4,4),('12 OZ',7,6),('MEDIUM RARE',4,3),9,'-',9,
 ('2 FRIED EGGS',4,3),('WELL DONE',4,3),9,'-',9,
 ('1 CHICKEN',4,4),('NOODLE SOUP',4,4),('LARGE POT',4,4),('EXTRA GINGER',4,4),9,'-',9,
 ('IN-ROOM DINING',3,4),('SUITE 28',6,6),('12/31  1:21 PM',3,3)],'ticket',lead=110)
for i,rs in enumerate([[('TABLE 6',4,4),'-',('2 COFFEE',3,3),('1 OATMEAL',3,3),4,('1 RYE TOAST',3,3),'-',('11:52 AM',2,2)],
 [('BAR 3',4,4),'-',('1 CLUB SANDWICH',3,3),('NO MAYO',3,3),'-',('12:40 PM',2,2)],
 [('TABLE 11',4,4),'-',('2 SOUP',3,3),('1 GREEN SALAD',3,3),('1 FRIES',3,3),4,('1 CHEESECAKE',3,3),'-',('12:58 PM',2,2)]]): J[f'old{i}']=sheet(rs,f'old{i}',lead=70,top=140,seed=5+i)
json.dump(J,open(D+'/art.json','w'));print({k:v['len'] for k,v in J.items()})
