import sys;from PIL import Image,ImageDraw;import glob,os
o,*P=sys.argv[1:];n=12;q=Image.new('RGB',(n*150,-(-len(P)//n)*166));d=ImageDraw.Draw(q)
for i,p in enumerate(P):
    try:m=Image.open(p).convert('RGBA').resize((148,148))
    except Exception:continue
    b=Image.new('RGBA',m.size,(90,90,90,255));b.alpha_composite(m);x,y=i%n*150,i//n*166;q.paste(b.convert('RGB'),(x,y));d.text((x+2,y+150),os.path.basename(p)[:-4][:25],fill='white')
q.save(o)
