import random,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont,ImageFilter
r=random.Random(3);W,H=2400,4640;F='/home/user/vrcg/cluster/fonts/';im=Image.new('L',(W,H),232);d=ImageDraw.Draw(im)
f=lambda n,s:ImageFont.truetype(n,s)
LL='/usr/share/fonts/truetype/liberation/';B=LL+'LiberationSerif-Bold.ttf';R=LL+'LiberationSerif-Regular.ttf'
S=['the','ment','ing','ter','an','or','sta','ri','ven','lo','cou','per','tion','al','ed','ha','win','sno','de','ka','ro','mi','est','un','bor','ly','fi','sco','re','ta','en','ow','ci','gra','pol','ster','ne','ho','wa','sid','ble']
def word(): return ''.join(r.choice(S) for _ in range(r.choice((1,1,1,2,2,2,3))))
def para(x,y,w,y1,s,font=R,ink=38):
    ft=f(font,s);lh=int(s*1.13)
    while y+lh<y1:
        n=r.randint(4,11);first=True
        for k in range(n):
            if y+lh>=y1: return
            ws=[];ind=int(s*1.1) if k==0 else 0;tw=0;sp=ft.getlength(' ')
            while True:
                q=word();q=q.capitalize() if first or r.random()<.06 else q;first=False
                if r.random()<.09:q+=r.choice((',','.',','))
                l=ft.getlength(q)
                if tw+l+sp*.8*len(ws)>w-ind: break
                ws.append((q,l));tw+=l
            last=k==n-1;ws=ws[:max(2,int(len(ws)*r.uniform(.3,.95)))] if last else ws
            g=sp if last else (w-ind-sum(l for _,l in ws))/max(1,len(ws)-1);X=x+ind
            for q,l in ws: d.text((X,y),q,font=ft,fill=ink);X+=l+g
            y+=lh
name='The East River Courier';ft=f(B,206);l=ft.getlength(name);d.text(((W-l)/2,40),name,font=ft,fill=22)
d.line((90,342,W-90,342),fill=40,width=5);d.line((90,408,W-90,408),fill=40,width=3)
t=f(R,40);d.text((100,347),'VOL. CXII  No. 38,914',font=t,fill=40);d.text((W/2-300,347),'NEW YORK, WEDNESDAY, DECEMBER 31',font=t,fill=40);d.text((W-380,347),'LATE EDITION',font=t,fill=40)
cw=(W-180-5*36)/6
X=lambda c:90+c*(cw+36)
h=f(B,150);d.text((X(0),440),'Snow Buries the Park,',font=h,fill=24);d.text((X(0),606),'City Digs Out by Night',font=h,fill=24)

a=cv2.imread('ph/snowy_park_01/snowy_park_01.hdr',-1);g=a[int(a.shape[0]*.30):int(a.shape[0]*.62),int(a.shape[1]*.32):int(a.shape[1]*.68)].mean(2);g=np.clip(g/np.percentile(g,93),0,1)**.55
pw=int(4*cw+3*36);ph=int(pw*g.shape[0]/g.shape[1]);g=cv2.resize(g,(pw,ph),interpolation=cv2.INTER_CUBIC);g=np.clip((g-.12)*1.15,0,1);yy,xx=np.mgrid[:ph,:pw];u=(xx+yy)*.7071;v=(xx-yy)*.7071;p=7.2
ht=(np.cos(2*np.pi*u/p)+np.cos(2*np.pi*v/p))/4+.5;k=1/(1+np.exp(-(g-ht)*9));im.paste(Image.fromarray((40+190*k).astype('uint8')),(int(X(0)),830))
py=830+ph;para(X(0),py+12,pw,py+62,30);
for c in range(6):
    y0=py+110 if c<4 else 640
    if c>=4:
        d.text((X(c),440+0),['Trains Run','Hotels Full'][c-4],font=f(B,70),fill=28);d.text((X(c),515),['Late Again','for the Eve'][c-4],font=f(B,70),fill=28)
    y=y0
    while y<H-160:
        y1=min(H-140,y+r.randint(700,1700));para(X(c),y,cw,y1,34);y=y1+16
        if y<H-400:
            d.line((X(c)+cw*.3,y,X(c)+cw*.7,y),fill=60,width=3);y+=16
            for q in range(2): d.text((X(c),y),(word()+' '+word()).title()[:14],font=f(B,54),fill=30);y+=60
            y+=12
    if c<5: d.line((X(c)+cw+18,y0,X(c)+cw+18,H-140),fill=120,width=2)
a=np.asarray(im.filter(ImageFilter.GaussianBlur(.9))).astype(np.float32)
rs=np.random.RandomState(2);n=rs.normal(0,1,(H,W)).astype('f');fib=cv2.GaussianBlur(n,(0,0),1.2)*9+cv2.GaussianBlur(n,(0,0),7)*22;back=cv2.GaussianBlur(np.fliplr(a),(0,0),5);a=a+fib*.7-(232-back)*.07
a=np.clip(a,0,255)/255;o=np.stack([a*1.0,a*.972,a*.905],-1);Image.fromarray((np.clip(o,0,1)*255).astype('uint8')).save('ph/news.jpg',quality=84)
Image.fromarray((np.clip(o,0,1)*255).astype('uint8')).resize((600,1160)).save('news_s.jpg')
