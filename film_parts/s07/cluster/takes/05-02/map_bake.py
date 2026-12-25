"""render script"""
import json,math,os,sys
from PIL import Image,ImageDraw,ImageFont,ImageFilter
H=os.path.dirname(os.path.abspath(__file__));F=os.path.join(H,'..','..','fonts','NotoSansSC-%s.otf')
W,HH=2400,1800;Z=2;DOT=(-74.1799,40.6279);VIEW=4300.
KX,KY=111320*math.cos(math.radians(40.63)),111045.
E=json.load(open(sys.argv[1]))['elements']
C0=DOT;K=W*Z/VIEW
px=lambda p:((p[0]-C0[0])*KX*K+W*Z/2,HH*Z/2-(p[1]-C0[1])*KY*K)
G=lambda g:[(p['lon'],p['lat']) for p in g if p]
def stitch(L):
    L=[list(g) for g in L if len(g)>1];O=[]
    while L:
        c=L.pop()
        while c[0]!=c[-1]:
            for i,g in enumerate(L):
                if g[0]==c[-1]:c+=g[1:];break
                if g[-1]==c[-1]:c+=g[::-1][1:];break
            else:break
            L.pop(i)
        O.append(c)
    return O
LAND,SEA,PARK,WET=(37,42,50),(15,29,46),(29,48,41),(30,44,45)
im=Image.new('RGB',(W*Z,HH*Z),LAND);d=ImageDraw.Draw(im)
R=[];coast=[];rail=[]
for e in E:
    t=e.get('tags',{})
    if t.get('highway'):R.append((t['highway'],t.get('name',''),G(e['geometry']),'link' in t['highway'],t.get('bridge')));continue
    if t.get('natural')=='coastline':coast.append(G(e['geometry']));continue
    if t.get('railway'):rail.append(G(e['geometry']));continue
    g=stitch([G(e['geometry'])] if e['type']=='way' else [G(m['geometry']) for m in e.get('members',[]) if m.get('role') in('outer','') and m.get('geometry')])
    e['_']=(0 if t.get('natural')=='wetland' else 1 if (t.get('leisure') or t.get('landuse')) else 2,g)

small=Image.new('L',(W,HH),0);ds=ImageDraw.Draw(small)
for g in coast:ds.line([(x/Z,y/Z) for x,y in map(px,g)],fill=255,width=3)
def side(k):
    for g in coast:
        for a,b in zip(g[:-1],g[1:]):
            (x,y),(u,v)=px(a),px(b);l=math.hypot(u-x,v-y)
            if l>12:yield ((x+u)/2-k*(v-y)/l*10)/Z,((y+v)/2+k*(u-x)/l*10)/Z
vote={};nr=[0];reg=small.copy().convert('I')
for k in(1,-1):
    for x,y in side(k):
        x,y=int(x),int(y)
        if 0<=x<W and 0<=y<HH and reg.getpixel((x,y))!=255:
            i=reg.getpixel((x,y))
            if i==0:nr[0]+=1;i=1000+nr[0];ImageDraw.floodfill(reg,(x,y),i)
            vote[i]=vote.get(i,0)+k
print('分块',vote)
import numpy as np
A=np.asarray(reg);small=Image.fromarray(np.where(np.isin(A,[i for i,v in vote.items() if v>0])|(A==255),200,0).astype(np.uint8))
sea=small.point(lambda v:255 if v>=128 else 0).filter(ImageFilter.GaussianBlur(1.2)).resize((W*Z,HH*Z),Image.BICUBIC)
print('水面占',round(sum(i*n for i,n in enumerate(sea.resize((240,180)).histogram()))/255/43200,3))
for k,g in sorted((e['_'] for e in E if '_' in e),key=lambda a:a[0]):
    if k<2:
        for q in g:
            if len(q)>2:d.polygon([px(p) for p in q],fill=(WET,PARK)[k])
im.paste(SEA,(0,0),sea)
for k,g in (e['_'] for e in E if '_' in e):
    if k==2:
        for q in g:
            if len(q)>2:d.polygon([px(p) for p in q],fill=SEA)
def line(g,w,c):
    q=[px(p) for p in g];d.line(q,fill=c,width=max(1,round(w*Z)),joint='curve');r=w*Z/2
    if w>4:
        for x,y in(q[0],q[-1]):d.ellipse((x-r,y-r,x+r,y+r),fill=c)
for g in rail:line(g,2,(58,62,70))
ST={'motorway':(9,13,(168,128,58),(44,38,28)),'trunk':(8,12,(150,116,58),(44,38,28)),'motorway_link':(5,8,(140,108,56),(40,36,30)),'trunk_link':(5,8,(140,108,56),(40,36,30)),'primary':(8,11,(98,108,122),(27,31,38)),'secondary':(7,10,(86,96,109),(27,31,38)),'tertiary':(5,8,(72,81,93),(27,31,38))}
o=['residential','unclassified','living_street','tertiary','primary_link','secondary_link','secondary','primary','trunk_link','motorway_link','trunk','motorway'];R.sort(key=lambda r:o.index(r[0]) if r[0] in o else 0)
for i in(1,0):
    for h,n,g,l,b in R:
        s=ST.get(h,(3.4,5.4,(62,70,81),(30,35,42)));line(g,s[i],s[2+(i==1)])
ft=lambda s,b=0:ImageFont.truetype(F%('Bold' if b else 'Regular'),int(s*Z))
def text(p,s,z,c,a=0,b=0,halo=(24,29,36),geo=True):
    x,y=px(p) if geo else (p[0]*Z,p[1]*Z);f=ft(z,b);t=Image.new('RGBA',(int(f.getlength(s)+z*Z*1.6),int(z*Z*2.2)),(0,0,0,0));ImageDraw.Draw(t).text((t.width/2,t.height/2),s,font=f,fill=(*c,255),anchor='mm',stroke_width=int(z*Z*.12),stroke_fill=(*halo,230));t=t.rotate(a,expand=True,resample=Image.BICUBIC);im.paste(t,(int(x-t.width/2),int(y-t.height/2)),t)

br=[g for h,n,g,l,b in R if 'Goethals' in n and b];br=max(br,key=lambda g:math.dist(px(g[0]),px(g[-1])));a,b=sorted((px(br[0]),px(br[-1])));an=-math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]));m=((br[0][0]+br[-1][0])/2,(br[0][1]+br[-1][1])/2);print('桥',br[0],br[-1],an)
nx,ny=math.sin(math.radians(an)),math.cos(math.radians(an))
text((m[0]-0*nx/KX,m[1]-95/KY),'戈索尔斯大桥',46,(236,206,140),an,1)
text((-74.1695,40.6318),'史坦顿岛',74,(186,194,204),0,1);text((-74.2050,40.6480),'新泽西州',60,(150,160,172),0,1)
text((-74.2010,40.6255),'阿瑟水道',38,(86,122,158),68,0,(15,29,46))

I=[g for h,n,g,l,b in R if h=='motorway' and 'Staten Island Expressway' in n and g[-1][0]<g[0][0]];q=[px(p) for p in sorted({p for g in I for p in g},key=lambda p:p[0]) if p[0]>=DOT[0]];s=q[0]
c=[s]
for p in q:
    if math.dist(p,c[-1])>60*K:c.append(p)
ImageDraw.Draw(im,'RGBA').line(c,fill=(58,132,246,200),width=11*Z,joint='curve')
import math as M
def disc(r,c):x,y=s;ImageDraw.Draw(im,'RGBA').ellipse((x-r*Z,y-r*Z,x+r*Z,y+r*Z),fill=c)
g=Image.new('L',im.size,0);ImageDraw.Draw(g).ellipse((s[0]-190*Z,s[1]-190*Z,s[0]+190*Z,s[1]+190*Z),fill=70);im.paste((58,132,246),(0,0),g.filter(ImageFilter.GaussianBlur(6*Z)))
disc(84,(8,12,18,120));disc(77,(244,246,250,255));disc(60,(48,126,250,255));print('蓝点在图上',round(s[0]/W/Z,4),round(s[1]/HH/Z,4))

top=Image.new('L',(1,HH*Z),0);[top.putpixel((0,y),int(235*max(0,1-y/(150*Z))**.7)) for y in range(150*Z)];im.paste((18,22,28),(0,0),top.resize(im.size))
d=ImageDraw.Draw(im);w=(236,239,243);u=lambda *a:[v*Z for v in a]
d.text(u(78,46),'23:41',font=ft(44,1),fill=w,anchor='lm');d.text(u(2204,46),'48%',font=ft(38),fill=w,anchor='rm');d.rounded_rectangle(u(2222,29,2300,63),11*Z,outline=(190,195,202),width=4*Z);d.rounded_rectangle(u(2229,36,2260,56),5*Z,fill=w)
d.rounded_rectangle(u(60,1560,980,1744),44*Z,fill=(25,29,36),outline=(62,69,80),width=3);d.ellipse(u(100,1602,200,1702),fill=(236,239,243));d.ellipse(u(110,1612,190,1692),fill=(48,126,250));d.rounded_rectangle(u(137,1628,163,1676),6*Z,fill=(255,255,255))
d.text(u(236,1622),'他的手机',font=ft(54,1),fill=(238,240,244),anchor='lm');d.text(u(236,1688),'史坦顿岛 · 现在 · 正在移动',font=ft(38),fill=(158,167,178),anchor='lm')
d.text(u(2340,1748),'地图数据 © OpenStreetMap 贡献者',font=ft(26),fill=(136,146,158),anchor='rm')
im.resize((W,HH),Image.LANCZOS).save(os.path.join(H,'map.jpg'),quality=92)
