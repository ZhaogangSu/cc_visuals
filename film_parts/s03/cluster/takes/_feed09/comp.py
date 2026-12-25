
import glob,os,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
R='/home/user/vrcg/cluster'; f=lambda s,b=1:ImageFont.truetype(f'{R}/fonts/NotoSansSC-{"Bold" if b else "Regular"}.otf',s); W,H=1280,780
src=sorted(glob.glob('/tmp/q/out/_feed09/000*.jpg')); print(len(src))
for i,p in enumerate(src):
    a=np.asarray(Image.open(p).convert('RGB').resize((640,360),Image.LANCZOS)).astype(float); g=a.mean(2,keepdims=True); am=np.clip((a[...,:1]-a[...,2:]-70)/90,0,1); a=(g*.8+a*.2)*(1-am)+a*am
    a=np.clip(a*1.12+6+np.random.default_rng(i).normal(0,8,a.shape[:2]+(1,)),0,255); a[::2]*=.94
    q='/tmp/q/_r.jpg'; q=os.path.join('/tmp/claude-0/s/411154111414/scratchpad','r.jpg'); Image.fromarray(a.astype('uint8')).save(q,quality=38)
    im=Image.new('RGB',(W,H),(9,10,12)); im.paste(Image.open(q).resize((1280,720),Image.BICUBIC),(0,0)); d=ImageDraw.Draw(im); s=17.0+i*.1
    def T(x,y,t,z,c=(236,238,236)): d.text((x+2,y+2),t,font=f(z),fill=(0,0,0)); d.text((x,y),t,font=f(z),fill=c)
    T(28,18,'CAM 2  CORNER',34); T(28,662,f'12-30-2026  22:31:{s:04.1f}',34); T(1010,18,'PLAYBACK',34,(255,196,60)); d.polygon([(970,24),(970,54),(996,39)],fill=(255,196,60))
    d.rectangle((24,744,1256,752),fill=(70,74,78)); x=24+1232*(.32+.30*i/28); d.rectangle((24,744,x,752),fill=(215,218,220)); d.ellipse((x-10,738,x+10,758),fill=(240,240,240))
    im.save(f'{R}/takes/02-09/replay_{i+1:04d}.jpg',quality=82)
