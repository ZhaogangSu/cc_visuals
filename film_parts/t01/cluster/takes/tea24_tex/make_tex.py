
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import numpy as np,random,os
H=os.path.dirname(os.path.abspath(__file__)); F=os.path.join(H,'..','..','fonts'); f=lambda n,s:ImageFont.truetype(os.path.join(F,n),s)
def fbm(w,h,s,seed,oct=5):
    r=np.random.default_rng(seed); a=np.zeros((h,w))
    for o in range(oct):
        k=max(2,int(w/s*2**o)); g=r.random((max(2,int(h/s*2**o)),k)); a+=np.asarray(Image.fromarray((g*255).astype('uint8')).resize((w,h),3),float)/255/2**o
    a-=a.min(); return a/a.max()
def paper(w,h,col,seed,stain=.5,folds=()):
    a=np.ones((h,w,3))*np.array(col); a*=(.93+.09*fbm(w,h,300,seed))[...,None]; a*=(.97+.05*np.random.default_rng(seed).random((h,w)))[...,None]
    s=np.clip((fbm(w,h,260,seed+1)-.62)*5,0,1)*stain; ring=np.exp(-((fbm(w,h,260,seed+1)-.62)/.012)**2)*stain*.6
    a=a*(1-(s*.35+ring*.4)[...,None])+np.array((120,72,26))*(s*.35+ring*.4)[...,None]
    for y in folds: d=np.abs(np.arange(h)-y)[:,None]; a*=1-.22*np.exp(-(d/2.2)**2)[...,None]; a*=1+.05*np.exp(-((d-6)/4.)**2)[...,None]
    return a
def ink(a,L,col,fade,seed):
    k=(255-np.asarray(L,float))/255; h,w=k.shape; k*=1-fade*np.clip(fbm(w,h,200,seed)*1.6-.3,0,1); k*=.82+.36*np.random.default_rng(seed).random((h,w)); k=np.clip(k,0,1)[...,None]; return a*(1-k)+np.array(col)*k
def save(a,n): Image.fromarray(np.clip(a,0,255).astype('uint8')).save(os.path.join(H,n),quality=90)
def receipt(n,seed,shop,rows,h=1500):
    w=512; L=Image.new('L',(w,h),255); d=ImageDraw.Draw(L); y=54; R=random.Random(seed)
    d.text((w/2,y),shop,0,f('NotoSansSC-Bold.otf',44),anchor='mt'); y+=64; d.text((w/2,y),'批发 零售  送货上门',0,f('NotoSansSC-Regular.otf',22),anchor='mt'); y+=36; d.text((w/2,y),f'单号 {R.randrange(10000,99999)}   台 {R.randrange(1,9)}',0,f('NotoSansSC-Regular.otf',22),anchor='mt'); y+=44
    d.text((24,y),'-'*48,0,f('NotoSansSC-Regular.otf',22)); y+=34; tot=0
    for it,q,p in rows: d.text((24,y),it,0,f('NotoSansSC-Regular.otf',27)); d.text((300,y),f'x{q}',0,f('NotoSansSC-Regular.otf',27)); d.text((w-24,y),f'{q*p:.2f}',0,f('NotoSansSC-Regular.otf',27),anchor='ra'); tot+=q*p; y+=42
    d.text((24,y),'-'*48,0,f('NotoSansSC-Regular.otf',22)); y+=40; d.text((24,y),'合计',0,f('NotoSansSC-Bold.otf',44)); d.text((w-24,y),f'{tot:.2f}',0,f('NotoSansSC-Bold.otf',44),anchor='ra'); y+=76; d.text((24,y),'现金',0,f('NotoSansSC-Regular.otf',27)); d.text((w-24,y),f'{tot:.2f}',0,f('NotoSansSC-Regular.otf',27),anchor='ra'); y+=70
    d.text((w/2,y),'谢谢惠顾',0,f('NotoSansSC-Regular.otf',28),anchor='mt')
    for q in range(7): x=R.randrange(w); d.line((x,0,x,h),fill=255,width=1)
    a=ink(paper(w,h,(232,228,214),seed,.6,(int(h*.33),int(h*.66))),L,(62,56,78),.65,seed)
    P=Image.new('L',(w,h),255); d=ImageDraw.Draw(P); d.text((170,h-330),R.choice(['已付','欠','收']),0,f('LiuJianMaoCao-Regular.ttf',150)); a=ink(a,P,(30,45,140),.1,seed+4); save(a,n)
receipt('receipt1.jpg',3,'福旺蔬果批发',[('大白菜',40,18.5),('萝卜',12,14),('生姜',6,32),('小葱',20,6.5),('土豆',15,17),('蒜头',8,28)])
receipt('receipt2.jpg',8,'顺记杂货',[('纸箱',60,1.2),('橡皮筋',10,3),('胶带',24,2.5),('垃圾袋',12,8),('灯管',4,6.5)],1300)
def ledger():
    w,h=1024,1400; a=paper(w,h,(214,200,164),21,.9,(int(h*.5),)); L=Image.new('L',(w,h),255); d=ImageDraw.Draw(L)
    for y in range(130,h,58): d.line((0,y,w,y),fill=120,width=2)
    a=ink(a,L,(96,130,160),.3,5); L=Image.new('L',(w,h),255); d=ImageDraw.Draw(L)
    for x in(150,560,800): d.line((x,0,x,h),fill=110,width=3)
    a=ink(a,L,(180,70,60),.3,6); L=Image.new('L',(w,h),255); d=ImageDraw.Draw(L); R=random.Random(9)
    for i,y in enumerate(range(134,h-60,58)):
        if R.random()<.08: continue
        o=lambda:R.uniform(-5,5); d.text((24+o(),y+o()),f'{3+i//4}/{1+i*3%28}',0,f('ZhiMangXing-Regular.ttf',50)); d.text((176+o(),y+o()),R.choice(['货款 阿强','房租','菜车','油钱','人工 三个','还 老陈','电费','皇后大道']),0,f('ZhiMangXing-Regular.ttf',52)); d.text((590+o(),y+o()),str(R.randrange(3,98)*R.choice([100,500,1000])),0,f('ZhiMangXing-Regular.ttf',52))
        if R.random()<.35: d.text((830+o(),y+o()),'√',0,f('NotoSansSC-Regular.otf',44))
        if R.random()<.15: d.line((170,y+30,760,y+26+o()),fill=0,width=5)
    save(ink(a,L,(24,30,86),.35,7),'ledger.jpg')
ledger()
def note():
    w=h=512; a=paper(w,h,(226,196,84),31,.35); L=Image.new('L',(w,h),255); d=ImageDraw.Draw(L); d.text((40,60),'门锁好',0,f('LiuJianMaoCao-Regular.ttf',150)); d.text((60,250),'4点 点清',0,f('LiuJianMaoCao-Regular.ttf',110)); d.line((60,390,420,372),fill=0,width=7); save(ink(a,L,(25,25,30),.15,3),'note.jpg')
note()
def calc():
    K=['MC','MR','M-','M+','÷','%','7','8','9','×','±','4','5','6','-','√','1','2','3','+','C','0','00','.','=','AC','','','','']; s=160; im=Image.new('RGB',(5*s,6*s+200)); d=ImageDraw.Draw(im); R=random.Random(4)
    for i,k in enumerate(K):
        x,y=i%5*s,i//5*s; num=k in list('0123456789')+['00','.']; col=(196,190,172) if num else ((170,62,44) if k in('C','AC') else (92,94,92)); d.rectangle((x,y,x+s,y+s),fill=col)
        d.text((x+s/2,y+s/2),k,(34,34,34) if num else (222,218,204),f('NotoSansSC-Bold.otf',118 if len(k)==1 else 74),anchor='mm',stroke_width=2,stroke_fill=(34,34,34) if num else (222,218,204))
    a=np.asarray(im,float).copy(); g=fbm(800,1160,70,2); a[:960]=a[:960]*(1-.42*np.clip(g*1.8-.8,0,1))[:960,:,None]+np.array((70,50,30))*(.28*np.clip(g*1.8-.8,0,1))[:960,:,None]
    a[960:]=np.array((112,120,96)); im=Image.fromarray(a.astype('uint8')); d=ImageDraw.Draw(im)
    seg={'0':'abcdef','1':'bc','2':'abged','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgedc','7':'abc','8':'abcdefg','9':'abcdfg'}; pt=dict(a=(0,0,1,0),b=(1,0,1,1),c=(1,1,1,2),d=(0,2,1,2),e=(0,1,0,2),f=(0,0,0,1),g=(0,1,1,1))
    for i,ch in enumerate('2300000'):
        x=250+i*74
        for q in seg[ch]: p=pt[q]; c=[(x+46*p[0]+10*(1-p[1]/2),990+66*p[1]),(x+46*p[2]+10*(1-p[3]/2),990+66*p[3])]; d.line([c[0],c[1]],fill=(26,30,24),width=11)
    im.save(os.path.join(H,'calc.jpg'),quality=90)
calc()
