"""render script"""
import sys,os,json,gzip,math,random,re
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
H_=os.path.dirname(os.path.abspath(__file__));R=os.path.dirname(os.path.dirname(H_));T=H_+'/tablet_tex';OUT=R+'/lib/props09/tex';RAW=T+'/osm.json.gz'
os.makedirs(T,exist_ok=True);os.makedirs(OUT,exist_ok=True)
KX,KY=111320*math.cos(math.radians(40.7745)),111045.
def extract(d):
    W={};C=[];ref=None
    for f in('map1.json','map2.json','bld1.json','bld2.json'):
        if not os.path.exists(d+'/'+f):print('缺',f);continue
        for e in json.load(open(d+'/'+f))['elements']:
            t=e.get('tags',{})
            def P(g):return [(p['lon'],p['lat']) for p in g if p]
            if e['type']=='way':G=[P(e.get('geometry',[]))]
            elif e['type']=='relation':G=[P(m['geometry']) for m in e.get('members',[]) if m.get('role') in('outer','') and m.get('geometry')]
            else:continue
            k=('b' if 'building' in t else 'r' if 'highway' in t else 'c' if t.get('natural')=='coastline' else 'w' if t.get('natural')=='water' else 'p')
            if k=='p' and t.get('leisure')=='garden':continue
            if k in 'wp' and e['type']=='relation':G=stitch(G)
            for i,g in enumerate(G):
                if len(g)>1:W[(k,e['id'],i)]=dict(k=k,n=t.get('name',''),h=t.get('highway',''),o=t.get('oneway',''),t=1 if t.get('tunnel') else 0,g=g)

    a=[q for w in W.values() if w['n']=='Madison Avenue' and w['k']=='r' for q in w['g']];b={q for w in W.values() if w['n']=='East 76th Street' for q in w['g']}
    ref=[q for q in a if q in b][0];print('原点',ref,len(W))
    L=[]
    for w in W.values():w['g']=[(round((x-ref[0])*KX,1),round((y-ref[1])*KY,1)) for x,y in w['g']];L.append(w)
    gzip.open(RAW,'wt').write(json.dumps(dict(src='© OpenStreetMap contributors, ODbL 1.0',ref=ref,w=L),ensure_ascii=False,separators=(',',':')))
def stitch(G):
    G=[list(g) for g in G if g];O=[]
    while G:
        c=G.pop()
        while c[0]!=c[-1]:
            for i,g in enumerate(G):
                if g[0]==c[-1]:c+=g[1:];break
                if g[-1]==c[-1]:c+=g[::-1][1:];break
            else:break
            G.pop(i)
        O.append(c)
    return O
if len(sys.argv)>2 and sys.argv[1]=='extract':extract(sys.argv[2])
Q=json.load(gzip.open(RAW,'rt'))['w']
for w_ in Q:w_['g']=[tuple(p) for p in w_['g']]
ROADS=[w for w in Q if w['k']=='r']

AV={'第五大道':'5th Avenue','麦迪逊大道':'Madison Avenue','公园大道':'Park Avenue','列克星敦大道':'Lexington Avenue'}
suf=lambda n:f"{n}{'th' if 10<=n%100<=20 else {1:'st',2:'nd',3:'rd'}.get(n%10,'th')}"
def nodes(n):return [q for w in ROADS if w['n']==n for q in w['g']]
def index():
    S={k:nodes('East %s Street'%suf(k))+nodes('West %s Street'%suf(k))+([] if k!=110 else nodes('Central Park North')) for k in range(56,113)};X={}
    for zh,en in AV.items():
        A=[q for q in nodes(en) if -2400<q[1]<3400];A_=set(A);D={}
        for k,s in S.items():
            c=[q for q in s if q in A_]
            if c:D[k]=np.mean(c,0)
        P=np.array(A);K=sorted(D);bad=[]
        for k in range(min(K),max(K)+1):
            if k not in D:
                a=max(i for i in K if i<k);b=min(i for i in K if i>k);D[k]=D[a]+(D[b]-D[a])*(k-a)/(b-a);bad.append(k)
        X[zh]={k:[round(float(v),1) for v in D[k]] for k in sorted(D)};print(zh,min(D),max(D),'补',bad)
    return X
X=index();M=X['麦迪逊大道']
d=[math.dist(M[k],M[k+1]) for k in range(60,100)];print('街距 平均%.1f 最小%.1f 最大%.1f'%(np.mean(d),min(d),max(d)));AZ=math.atan2(M[90][0]-M[60][0],M[90][1]-M[60][1]);print('大道方位角',math.degrees(AZ))

CAN=['Hudson Street','Varick Street','6th Avenue','Thompson Street','West Broadway','Wooster Street','Greene Street','Mercer Street','Broadway','Cortlandt Alley','Lafayette Street','Centre Street','Baxter Street','Mulberry Street','Mott Street','Elizabeth Street','Bowery']
CZH=dict(zip(CAN,['哈德逊街','瓦里克街','第六大道','汤普森街','西百老汇','伍斯特街','格林街','默瑟街','百老汇','科特兰巷','拉斐特街','中央街','巴克斯特街','桑树街','莫特街','伊丽莎白街','包厘街']))
cs=set(nodes('Canal Street'));C={}
for n in CAN:
    c=[q for q in nodes(n) if q in cs]
    if c:C[CZH[n]]=[round(float(v),1) for v in np.mean(c,0)]
X['坚尼街']=dict(sorted(C.items(),key=lambda a:a[1][0]));print(X['坚尼街'])

NIGHT=dict(land=(37,42,50),sea=(16,28,42),bld=(44,50,59),r3=(56,63,74),r2=(66,74,86),r1=(94,104,118),case=(27,31,38),hw=(150,118,58),hwc=(40,36,28),tx=(188,196,206),tx2=(142,152,164),park=(29,49,41),pw=(44,64,56),halo=(26,30,37))
HW={'motorway':(19,'hw'),'trunk':(21,'hw'),'motorway_link':(12,'hw'),'trunk_link':(12,'hw'),'primary':(22,'r1'),'secondary':(20,'r1'),'tertiary':(15,'r2'),'primary_link':(11,'r1'),'secondary_link':(10,'r1'),'residential':(11,'r2'),'unclassified':(11,'r2'),'living_street':(9,'r3'),'pedestrian':(5,'r3')}
ft=lambda s,b=0:ImageFont.truetype(R+'/fonts/NotoSansSC-%s.otf'%('Bold' if b else 'Regular'),int(s))
class Map:
    """render script"""
    def __init__(s,cen,w,h,ppm,warp=None,C=NIGHT):
        s.cen,s.w,s.h,s.ppm,s.C=cen,w,h,ppm,C;s.warp=warp or (lambda p:p);s.k=2*ppm;s.S=(round(w*s.k),round(h*s.k));s.a=np.zeros((s.S[1],s.S[0],3),np.uint8);s.a[:]=C['land']
    def px(s,G):
        p=s.warp(np.asarray(G,float));return np.stack([(p[:,0]-s.cen[0]+s.w/2)*s.k,(s.cen[1]+s.h/2-p[:,1])*s.k],1)
    def see(s,p,m=60):return p[:,0].max()>-m and p[:,0].min()<s.S[0]+m and p[:,1].max()>-m and p[:,1].min()<s.S[1]+m
    def poly(s,G,c,edge=None):
        p=s.px(G)
        if s.see(p):
            q=np.round(p*16).astype(np.int64).clip(-2**27,2**27).astype(np.int32);cv2.fillPoly(s.a,[q],s.C[c] if isinstance(c,str) else c,cv2.LINE_AA,4)
            if edge:cv2.polylines(s.a,[q],True,edge,2,cv2.LINE_AA,4)
    def line(s,G,w,c,closed=False):
        p=s.px(G)
        if s.see(p,200):cv2.polylines(s.a,[np.round(p*16).astype(np.int64).clip(-2**27,2**27).astype(np.int32)],closed,s.C[c] if isinstance(c,str) else c,max(1,round(w*s.k)),cv2.LINE_AA,4)
    def base(s,sea=(),water_side=None,bld=True,wk=1.):
        for w in Q:
            if w['k']=='p':
                big=w['n']=='Central Park'
                s.poly(w['g'],'park')
        for w in Q:
            if w['k']=='w':s.poly(w['g'],'sea')
        if sea:s.coast(sea)
        if bld:
            r=random.Random(7)
            for w in Q:
                if w['k']=='b':
                    j=r.randint(-3,4);c=tuple(v+j for v in s.C['bld']);s.poly(w['g'],c,tuple(v+7 for v in c))
        rk=lambda w:{'pedestrian':0,'living_street':1,'residential':2,'unclassified':2,'tertiary':3}.get(w['h'],5 if 'link' in w['h'] else 9 if w['h'] in('motorway','trunk') else 7 if w['h']=='primary' else 6)
        L=[w for w in sorted(ROADS,key=rk) if w['h'] in HW and not(w['h']=='pedestrian' and w['g'][0]==w['g'][-1])]
        for w in L:
            if w['t']:continue
            s.line(w['g'],HW[w['h']][0]*wk+3.4*wk,'hwc' if HW[w['h']][1]=='hw' else 'case')
        for w in L:
            if w['t']:s.dash(w['g'],HW[w['h']][0]*wk*.8,(74,64,44) if HW[w['h']][1]=='hw' else (52,58,68));continue
            s.line(w['g'],HW[w['h']][0]*wk,HW[w['h']][1])
    def dash(s,G,w,c,on=20,off=9):
        P=np.asarray(G,float);L=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];at=lambda t:(np.interp(t,L,P[:,0]),np.interp(t,L,P[:,1]))
        t=0
        while t<L[-1]:s.slab(at(t),at(min(t+on,L[-1])),w,c);t+=on+off
    def slab(s,a,b,w,c):
        a,b=np.array(a),np.array(b);l=np.hypot(*(b-a))
        if l>.5:n=np.array([a[1]-b[1],b[0]-a[0]])/l*w/2;s.poly([a+n,b+n,b-n,a-n],c)
    def coast(s,seeds):
        """render script"""
        m=np.zeros((s.S[1]//2+2,s.S[0]//2+2),np.uint8);im=np.zeros((s.S[1]//2,s.S[0]//2),np.uint8)
        for w in Q:
            if w['k']=='c':
                p=s.px(w['g'])/2;cv2.polylines(im,[np.round(p).astype(np.int32)],False,255,2)
        w_=np.zeros_like(im)
        for q in seeds:
            x,y=(s.px([q])[0]/2).astype(int)
            if 0<=x<im.shape[1] and 0<=y<im.shape[0] and im[y,x]==0:cv2.floodFill(im,m,(int(x),int(y)),128);w_[im==128]=255
        w_=cv2.dilate(w_,np.ones((3,3),np.uint8));w_=cv2.resize(w_,s.S,interpolation=cv2.INTER_LINEAR);print('水面占',round(float((w_>127).mean()),3));f=(w_/255.)[...,None];s.a[:]=(s.a*(1-f)+np.array(s.C['sea'])*f).astype(np.uint8)
    def arrows(s,name,w,step=80,rev=False):
        """render script"""
        for r_ in ROADS:
            if r_['n']!=name or not r_['o']:continue
            G=np.asarray(r_['g'],float)
            for a,b in zip(G,G[1:]):
                l=math.dist(a,b)
                if l<step*.6:continue
                m=(a+b)/2;u=(b-a)/l;n=np.array([-u[1],u[0]])
                s.line([m-u*w,m+u*w],1.1,(128,138,150));s.poly([m+u*w*1.7,m+u*w*.7+n*w*.55,m+u*w*.7-n*w*.55],(128,138,150))
    def finish(s):s.im=Image.fromarray(s.a).resize((round(s.w*s.ppm),round(s.h*s.ppm)),Image.LANCZOS);s.k=s.ppm;s.S=s.im.size;s.L=Image.new('RGBA',s.S,(0,0,0,0));return s
    def text(s,p,t,size,c='tx',ang=0,b=0,halo='halo',sp=0,off=(0,0),plate=None):
        """render script"""
        z=size*s.ppm;f=ft(z*2,b);wd=sum(f.getlength(ch)+sp*z*2 for ch in t)-sp*z*2;im=Image.new('RGBA',(int(wd+z*2.4),int(z*3.4)),(0,0,0,0));g=ImageDraw.Draw(im);x=z*1.2
        col=s.C[c] if isinstance(c,str) else c;hc=s.C[halo] if isinstance(halo,str) else halo
        if plate:g.rounded_rectangle((z*.5,z*.45,im.width-z*.5,im.height-z*.45),z*.6,fill=plate)
        for ps in(0,1):
            x=z*1.2
            for ch in t:
                if ps==0 and hc:g.text((x,im.height/2),ch,font=f,fill=(*hc,255),anchor='lm',stroke_width=max(2,int(z*.2)),stroke_fill=(*hc,235))
                if ps:g.text((x,im.height/2),ch,font=f,fill=(*col,255),anchor='lm')
                x+=f.getlength(ch)+sp*z*2
        im=im.rotate(ang,expand=True,resample=Image.BICUBIC);im=im.resize((max(1,im.width//2),max(1,im.height//2)),Image.LANCZOS);q=s.px([p])[0];s.L.alpha_composite(im,(0,0)) if False else s.paste(im,q[0]-im.width/2+off[0]*s.ppm,q[1]-im.height/2-off[1]*s.ppm)
    def paste(s,im,x,y):
        x,y=round(x),round(y);x0,y0=max(0,-x),max(0,-y)
        if x>=s.S[0] or y>=s.S[1] or x+im.width<=0 or y+im.height<=0:return
        s.L.alpha_composite(im.crop((x0,y0,min(im.width,s.S[0]-x),min(im.height,s.S[1]-y))),(max(0,x),max(0,y)))
    def save(s,name,split=False):
        if split:s.im.save(f'{OUT}/{name}.png',optimize=True);s.L.save(f'{OUT}/{name}_字.png',optimize=True)
        else:Image.alpha_composite(s.im.convert('RGBA'),s.L).convert('RGB').save(f'{OUT}/{name}.png',optimize=True)
        META[name]=dict(cen=list(map(float,s.cen)),w=s.w,h=s.h,px=s.S);print(name,s.S)
META={}
def av(a,k):
    D=X[a];K=sorted(D);k=min(max(k,K[0]),K[-1]);i=min(int(math.floor(k)),K[-1]-1);u=k-i;p,q=np.array(D[i]),np.array(D[i+1]);return p+(q-p)*u
A1=90-math.degrees(AZ);A2=-math.degrees(AZ)
def uptown(name,k0,k1,w,h,ppm,big):
    c=av('麦迪逊大道',(k0+k1)/2);m=Map(c,w,h,ppm);m.base(sea=[(2300,-900),(1900,-1500),(2600,300)])
    f=big
    if big<1.3:m.arrows('Madison Avenue',5);m.arrows('5th Avenue',5)
    m.finish()

    for k in (69.5,86.,99.):
        p=av('第五大道',k);u=np.array([-math.cos(AZ),math.sin(AZ)]);m.text(p+u*(215 if big<1.3 else 420),'中央公园',21*f if big<1.3 else 30*f,(104,142,118),0,0,'park',.12)
    st=2.5 if big<1.3 else 8
    for a,s_,b,c_ in(('麦迪逊大道',14,1,(214,220,228)),('第五大道',11,0,'tx'),('公园大道',11,0,'tx'),('列克星敦大道',10,0,'tx2')):
        k=60.5 if big<1.3 else 62.5
        while k<108:
            if not(big<1.3 and a=='麦迪逊大道' and 75.1<k<76.4):m.text(av(a,k),a,s_*f,c_,A1,b,sp=.06)
            k+=st+(0 if a=='麦迪逊大道' else .5)
    for k in range(60,111):
        major=k in(66,72,79,86,96,106,110)
        if big>=1.3 and not major:continue
        for a,b in(('第五大道','麦迪逊大道'),('麦迪逊大道','公园大道'),('公园大道','列克星敦大道')):
            if big>=1.3 and a!='麦迪逊大道':continue
            p=(av(a,k)+av(b,k))/2;m.text(p,f'东{k}街',(11.5 if major else 8.2)*f,(206,212,220) if major else 'tx2',A2,int(major))

    p=av('麦迪逊大道',76)+np.array([math.cos(AZ),-math.sin(AZ)])*34+np.array([math.sin(AZ),math.cos(AZ)])*30
    z=int(17*f*m.ppm*2);ic=Image.new('RGBA',(z,z),(0,0,0,0));g=ImageDraw.Draw(ic);u=z/100;g.ellipse((3*u,3*u,97*u,97*u),fill=(150,84,112),outline=(214,190,200),width=max(1,int(5*u)));g.rectangle((25*u,34*u,31*u,70*u),fill='white');g.rectangle((25*u,56*u,76*u,63*u),fill='white');g.rectangle((70*u,52*u,76*u,70*u),fill='white');g.rounded_rectangle((46*u,44*u,76*u,58*u),6*u,fill='white');g.ellipse((33*u,43*u,45*u,55*u),fill='white')
    ic=ic.resize((z//2,z//2),Image.LANCZOS);q=m.px([p])[0];m.paste(ic,q[0]-z/4,q[1]-z/4);m.text(p,'卡莱尔酒店',9.5*f,(214,164,186),0,1,off=(39*f,0))
    m.save(name)
def downtown():
    c=np.mean([X['坚尼街']['瓦里克街'],X['坚尼街']['百老汇']],0);m=Map((c[0]-60,c[1]+10),1900,1425,2.5);m.base(sea=[(c[0]-1000,c[1]+100),(c[0]-930,c[1]+400)]);m.finish()
    n=list(X['坚尼街']);P=X['坚尼街'];a=np.array(P['瓦里克街']);b=np.array(P['百老汇']);an=math.degrees(math.atan2(*(b-a)[::-1]));m.text((a+b)/2,'坚尼街',19,(222,226,232),an,1,sp=.25);e=np.array(P['包厘街']);d=np.array(P['拉斐特街']);m.text((e+d)/2,'坚尼街',17,(222,226,232),math.degrees(math.atan2(*(e-d)[::-1])),1,sp=.2)
    def along(en,zh,sz,off,col='tx2',b=0):
        q=[w['g'] for w in ROADS if w['n']==en and not w['t']];q=[(np.array(g[i]),np.array(g[i+1])) for g in q for i in range(len(g)-1)];t=np.array(c)+np.array(off)
        if not q:print('没有',en);return
        s_=min(q,key=lambda s:np.hypot(*((s[0]+s[1])/2-t)));d_=s_[1]-s_[0];an=math.degrees(math.atan2(d_[1],d_[0]));an=an-180 if an>90 else an+180 if an<-90 else an;m.text((s_[0]+s_[1])/2,zh,sz,col,an,b,sp=.08)
    for en,zh,sz,off,col,b in(('Broadway','百老汇',15,(230,330),'tx',1),('Broadway','百老汇',15,(60,-330),'tx',1),('6th Avenue','第六大道',14,(-120,330),'tx',0),('Varick Street','瓦里克街',13,(-250,260),'tx',0),('Hudson Street','哈德逊街',12,(-430,330),'tx2',0),('West Broadway','西百老汇',12,(-60,-250),'tx2',0),('Lafayette Street','拉斐特街',12,(330,120),'tx2',0),('Bowery','包厘街',14,(690,120),'tx',0),('Spring Street','春街',12,(60,330),'tx2',0),('West Houston Street','休斯敦街',14,(0,640),'tx',0),('West Street','西街',13,(-600,-200),'tx',0),('Church Street','教堂街',11,(-80,-420),'tx2',0),('Greenwich Street','格林威治街',11,(-430,-260),'tx2',0),('Broome Street','布鲁姆街',11,(200,200),'tx2',0),('Grand Street','格兰街',11,(380,90),'tx2',0),('Centre Street','中央街',11,(330,-300),'tx2',0),('Chambers Street','钱伯斯街',12,(-100,-640),'tx2',0)):along(en,zh,sz,off,col,b)
    t=[np.array(q) for w in ROADS if w['n']=='Holland Tunnel' for q in w['g']];t=[q for q in t if c[0]-900<q[0]<c[0]-420];q=np.mean(t,0) if t else np.array(c)-np.array((650,0));m.text(q,'荷兰隧道',18,(214,184,122),-7,1,off=(-150,34));m.text((c[0]-900,c[1]+20),'哈德逊河',21,(70,98,124),75,0,'sea',.2);m.text((c[0]+20,c[1]-480),'翠贝卡',21,(112,122,134),0,0,sp=.3);m.text((c[0]+20,c[1]+440),'苏豪',23,(112,122,134),0,0,sp=.4);m.text((c[0]+560,c[1]-150),'唐人街',21,(112,122,134),0,0,sp=.3)
    m.save('tablet_下城')
def scene():
    """render script"""
    K=sorted(k for k in M if 60<=k<=92);P=np.array([M[k] for k in K]);u=np.array([math.sin(AZ),math.cos(AZ)]);n=np.array([math.cos(AZ),-math.sin(AZ)]);S=P@u;N=P@n;Y=(np.array(K)-76)*80.3
    def warp(p):
        s_=p@u;return np.stack([p@n-np.interp(s_,S,N),np.interp(s_,S,Y)+np.where(s_<S[0],s_-S[0],np.where(s_>S[-1],s_-S[-1],0))],1)
    m=Map((0,0),840,1260,4,warp);m.base(wk=.8);m.finish()
    for k in range(66,86):
        for x in(-68,66,190):m.text(m_inv(warp,u,n,S,N,Y,x,(k-76)*80.3),f'东{k}街',7.5,'tx',0,int(k in(72,76)))
        m.text(m_inv(warp,u,n,S,N,Y,-130,(k-75.5)*80.3),'第五大道',7,'tx',90);m.text(m_inv(warp,u,n,S,N,Y,0,(k-75.5)*80.3),'麦迪逊大道',8,(214,220,228),90,1) if k!=75 else 0
    m.save('tablet_倒影',split=True);Image.fromarray(np.asarray(m.L)[:,::-1]).save(OUT+'/tablet_倒影_字反.png',optimize=True) if False else None
    print('检查：路口映射误差', max(abs(float(v)) for k in range(66,86) for v in(warp(np.array([M[k]]))[0]-np.array([0,(k-76)*80.3]))),'第五大道 x',round(float(warp(np.array([X['第五大道'][76]]))[0][0]),1),'公园大道 x',round(float(warp(np.array([X['公园大道'][76]]))[0][0]),1))
def m_inv(warp,u,n,S,N,Y,x,y):
    s_=np.interp(y,Y,S);return u*s_+n*(x+np.interp(s_,S,N))

def rr(g,b,r,**k):g.rounded_rectangle(b,r,**k)
BLUE,WARM,GREY=(58,132,246),(246,150,44),(128,134,142)
def ui():
    Z=2

    T_=['0:24','0:25','0:26','0:27','0:28','0:29','0:30','0:31','0:32','0:33','0:34','23:05'];im=Image.new('RGBA',(2400*Z,84*Z*len(T_)),(255,255,255,0));g=ImageDraw.Draw(im)
    for i,t in enumerate(T_):
        y=(84*i+46)*Z;b=64 if t=='23:05' else 48;w=(236,239,243,255);g.text((78*Z,y),t,font=ft(44*Z,1),fill=w,anchor='lm');g.text((2400*Z-196*Z,y),f'{b}%',font=ft(38*Z),fill=w,anchor='rm');x=(2400-178)*Z
        rr(g,(x,y-17*Z,x+78*Z,y+17*Z),11*Z,outline=(220,224,230,170),width=4*Z);rr(g,(x+81*Z,y-6*Z,x+86*Z,y+6*Z),2*Z,fill=(220,224,230,170));rr(g,(x+7*Z,y-10*Z,x+(7+int(64*b/100))*Z,y+10*Z),5*Z,fill=w)
        x=(2400-345)*Z
        for q,r in enumerate((30,20,10)):g.arc((x-r*Z,y+14*Z-r*Z,x+r*Z,y+14*Z+r*Z),225,315,fill=w,width=6*Z)
    im.resize((2400,84*len(T_)),Image.LANCZOS).save(OUT+'/tablet_状态栏.png');META['状态栏']=T_

    rows=[]
    for k in range(66,90):rows.append((f'东{k}街',[(BLUE,'他的手机',f'麦迪逊大道，东{k}街 · 现在')]))
    for a,b in(('坚尼街','坚尼街 · 现在'),('停','坚尼街 · 已停下'),('断','坚尼街 · 没有信号')):rows.append((a,[(BLUE,'他的手机','麦迪逊大道 · 现在'),(GREY if a=='断' else WARM,'他',b)]))
    CW,CH=1000,440;im=Image.new('RGBA',(CW*Z,CH*Z*len(rows)),(20,24,30,0));g=ImageDraw.Draw(im)
    for i,(_,L) in enumerate(rows):
        y0=CH*(i+1)-20;h=196*len(L)+8;b=[8*Z,(y0-h)*Z,(CW-8)*Z,y0*Z];rr(g,b,46*Z,fill=(25,29,36,240),outline=(62,69,80,255),width=3)
        for j,(c,a,s_) in enumerate(L):
            y=(y0-h+102+196*j)*Z;x=104*Z
            if j:g.line((60*Z,y-98*Z,(CW-60)*Z,y-98*Z),fill=(58,64,74,255),width=3)
            r=50*Z;g.ellipse((x-r,y-r,x+r,y+r),fill=(236,239,243,255));r=40*Z;g.ellipse((x-r,y-r,x+r,y+r),fill=(*c,255))
            if a=='他':g.ellipse((x-13*Z,y-24*Z,x+13*Z,y+2*Z),fill='white');g.pieslice((x-25*Z,y+5*Z,x+25*Z,y+50*Z),180,360,fill='white')
            else:rr(g,(x-14*Z,y-25*Z,x+14*Z,y+25*Z),6*Z,fill='white');rr(g,(x-10*Z,y-19*Z,x+10*Z,y+14*Z),2*Z,fill=(*c,255))
            g.text((186*Z,y-30*Z),a,font=ft(56*Z,1),fill=(238,240,244,255),anchor='lm');g.text((186*Z,y+36*Z),s_,font=ft(40*Z),fill=(158,167,178,255),anchor='lm')
    im.resize((CW,CH*len(rows)),Image.LANCZOS).save(OUT+'/tablet_卡片.png',optimize=True);META['卡片']=[r[0] for r in rows]

    im=Image.new('RGBA',(2400*Z,1800*Z),(20,24,30,0));g=ImageDraw.Draw(im);x=2262
    rr(g,((x-62)*Z,150*Z,(x+62)*Z,410*Z),34*Z,fill=(25,29,36,240),outline=(62,69,80,255),width=3);g.line(((x-62)*Z,280*Z,(x+62)*Z,280*Z),fill=(58,64,74,255),width=3);w=(206,212,220,255)
    for k in(0,1,2):g.polygon([((x+a)*Z,(215+b+k*13)*Z) for a,b in((-32,-12),(0,-27),(32,-12),(0,3))],fill=(25,29,36,255),outline=w,width=4*Z) if k<2 else 0
    g.polygon([((x+a)*Z,(345+b)*Z) for a,b in((26,-28),(-28,-4),(-4,4),(4,28))],fill=(92,156,250,255))
    g.ellipse(((x-52)*Z,440*Z,(x+52)*Z,544*Z),fill=(25,29,36,240),outline=(62,69,80,255),width=3);g.polygon([((x+a)*Z,(492+b)*Z) for a,b in((-11,0),(0,-34),(11,0))],fill=(226,84,70,255));g.polygon([((x+a)*Z,(492+b)*Z) for a,b in((-11,0),(0,34),(11,0))],fill=(150,158,168,255))
    g.text(((2400-60)*Z,1748*Z),'地图数据 © OpenStreetMap 贡献者',font=ft(24*Z),fill=(136,146,158,255),anchor='rm');rr(g,((1200-190)*Z,1776*Z,(1200+190)*Z,1784*Z),4*Z,fill=(200,205,212,190))
    im.resize((2400,1800),Image.LANCZOS).save(OUT+'/tablet_按钮.png',optimize=True)

    for nm,c in(('蓝',BLUE),('暖',WARM),('灰',GREY)):
        n=512;yy,xx=np.mgrid[0:n,0:n];x=(xx-n/2+.5)/(n/2);y=(n/2-.5-yy)/(n/2);r=np.hypot(x,y);aa=lambda e:np.clip((e-r)*n/2+.5,0,1);A=np.zeros((n,n));Cc=np.zeros((n,n,3))
        def over(col,a):
            nonlocal A,Cc;o=a+A*(1-a);Cc=np.where(o[...,None]>0,(np.array(col,float)*a[...,None]+Cc*(A*(1-a))[...,None])/np.maximum(o,1e-6)[...,None],Cc);A=o
        th=np.abs(np.arctan2(x,y));over(c,np.clip((.46-th)/.16,0,1)*np.clip(1-(r-.3)/.62,0,1)**1.5*.7*(nm!='灰'));over((8,10,14),np.clip(1-(np.hypot(x,y+.03)-.38)/.13,0,1)*.5);over((244,246,250),aa(.42));over(c,aa(.325))
        Image.fromarray(np.dstack([Cc,A*255]).clip(0,255).astype(np.uint8)).save(f'{OUT}/tablet_点{nm}.png')

def smudge():
    n,m=3072,2304;rng=np.random.default_rng(95);ran=random.Random(95);O=np.zeros((m,n),np.float32);D=np.zeros((m,n),np.float32);px=n/.2408
    def noise(s,seed):
        r=np.random.default_rng(seed).random((max(2,int(m/s)),max(2,int(n/s)))).astype(np.float32);return cv2.resize(r,(n,m),interpolation=cv2.INTER_CUBIC)
    cl=noise(220,1)*.6+noise(70,2)*.4;O+=np.clip(cl-.42,0,1)*.45
    g=noise(9,3);w=np.zeros_like(O)
    for i in range(26):
        x0,y0,r,a=ran.uniform(-.2,1.2)*n,ran.uniform(-1,2)*m,ran.uniform(.5,2.)*n,ran.uniform(.02,.08);cv2.circle(w,(int(x0),int(y0)),int(r),a,ran.choice((3,7,16,40)),cv2.LINE_AA)
    O+=cv2.GaussianBlur(w,(0,0),2.2)*g*1.6
    def finger(cx,cy,ang,s,a,blur=.6,drag=0):
        w_,h_=int(.0072*px*s),int(.0098*px*s);R_=int(h_*1.5);yy,xx=np.mgrid[-R_:R_,-R_:R_].astype(np.float32);ca,sa=math.cos(ang),math.sin(ang);u=(xx*ca+yy*sa)/w_;v=(-xx*sa+yy*ca)/h_
        e=np.clip((1-(np.abs(u)**2.3+np.abs(v)**2.3))*3.2,0,1)
        k=noise(18,ran.randint(0,9999))[:2*R_,:2*R_];q=np.hypot(u*w_*.95,(v*h_*.75+.28*h_));wob=(noise(60,ran.randint(0,9999))[:2*R_,:2*R_]-.5)*5.5
        rd=.5+.5*np.sin(q/(.00046*px)*2*math.pi+wob);p=e*(.35+.65*np.clip(rd*1.5-.25,0,1))*np.clip(k*1.5-.05,.15,1)*a;p=cv2.GaussianBlur(p,(0,0),blur)
        if drag:
            kz=np.zeros((drag*2+1,drag*2+1),np.float32);cv2.line(kz,(drag,drag),(int(drag+drag*math.sin(ang)),int(drag-drag*math.cos(ang))),1,2);p=cv2.GaussianBlur(cv2.filter2D(p,-1,kz/kz.sum()),(0,0),2.5)*.75
        x,y=int(cx-R_),int(cy-R_);x0,y0,x1,y1=max(0,x),max(0,y),min(n,x+2*R_),min(m,y+2*R_)
        if x1>x0 and y1>y0:O[y0:y1,x0:x1]=np.maximum(O[y0:y1,x0:x1],p[y0-y:y1-y,x0-x:x1-x])
    for i in range(34):
        if i<9:x,y=ran.choice((.018,.975))+ran.uniform(-.015,.015),ran.uniform(.35,.8);a_=ran.uniform(-.5,.5)+(1.1 if x<.5 else -1.1)
        else:x,y=ran.gauss(.56,.19),ran.gauss(.55,.2);a_=ran.gauss(-.45,.3)
        finger(x*n,y*m,a_,ran.uniform(.75,1.15),ran.uniform(.35,1.),ran.uniform(.5,1.3),0 if i%4 else ran.randint(30,160))
    for i in range(7):
        x,y=ran.gauss(.5,.15)*n,ran.gauss(.5,.15)*m;a_=ran.uniform(-.9,.9);L=ran.uniform(.08,.24)*n;q=np.zeros_like(O);P=np.array([(x+L*t*math.sin(a_+.5*t),y-L*t*math.cos(a_+.5*t)) for t in np.linspace(0,1,24)],np.int32);cv2.polylines(q,[P],False,1.,int(.0085*px),cv2.LINE_AA);q=cv2.GaussianBlur(q,(0,0),9)*(.25+.75*noise(26,i+50))*ran.uniform(.25,.5);O=np.maximum(O,q)
    for i in range(1500):
        x,y=ran.random()*n,ran.random()*m;cv2.circle(D,(int(x*8),int(y*8)),min(22,int(ran.paretovariate(2.4)*7)),ran.uniform(.3,1),-1,cv2.LINE_AA,3)
    for i in range(26):
        x,y,a_=ran.random()*n,ran.random()*m,ran.random()*7;P=[(x+t*math.cos(a_+t*.03),y+t*math.sin(a_+t*.03)) for t in range(0,ran.randint(12,46),3)];cv2.polylines(D,[np.array(P,np.int32)],False,ran.uniform(.3,.7),1,cv2.LINE_AA)
    lo=cv2.GaussianBlur(O,(0,0),60);O=np.clip((O-.45*np.clip(lo-.10,0,1))*.85,0,1)
    Image.fromarray(np.dstack([O,D,np.zeros_like(O)]).__mul__(255).clip(0,255).astype(np.uint8)).save(T+'/smudge.png',optimize=True);print('手印 油膜平均',O.mean())

def default(k=74.3,view=760,name='screen_default.png',clock='0:26'):
    q=META['tablet_上城近'];im=Image.open(OUT+'/tablet_上城近.png').convert('RGBA');s=q['px'][0]/q['w'];p=av('麦迪逊大道',k);c=av('麦迪逊大道',k+.55)+np.array((30,0));w,h=view*s,view*.75*s;x=(c[0]-q['cen'][0]+q['w']/2)*s;y=(q['cen'][1]+q['h']/2-c[1])*s;U=im.crop((int(x-w/2),int(y-h/2),int(x+w/2),int(y+h/2))).resize((2400,1800),Image.LANCZOS);z=2400/view
    a=av('麦迪逊大道',k-9);P=[((v[0]-c[0])*z+1200,900-(v[1]-c[1])*z) for v in(a,p)];L=Image.new('RGBA',U.size,(0,0,0,0));ImageDraw.Draw(L).line(P,fill=(*BLUE,150),width=26);U.alpha_composite(L)
    d=Image.open(OUT+'/tablet_点蓝.png').rotate(-math.degrees(AZ),resample=Image.BICUBIC).resize((330,330),Image.LANCZOS);U.alpha_composite(d,(int(P[1][0]-165),int(P[1][1]-165)))
    U.alpha_composite(Image.open(OUT+'/tablet_按钮.png'));B=Image.open(OUT+'/tablet_状态栏.png');i=META['状态栏'].index(clock);U.alpha_composite(B.crop((0,84*i,2400,84*i+84)));K=Image.open(OUT+'/tablet_卡片.png');i=META['卡片'].index(f'东{int(k)}街');U.alpha_composite(K.crop((0,440*i,1000,440*i+440)),(48,1800-440-34));U.convert('RGB').save(T+'/'+name,optimize=True)
if __name__=='__main__':
    only=[a for a in sys.argv[1:] if a in('ui','smudge','map','def')] or ['map','ui','smudge','def'];mp=OUT+'/tablet_地图.json'
    if os.path.exists(mp):META.update(json.load(open(mp))['tex'])
    if 'map' in only:uptown('tablet_上城近',66,83,1500,1700,3.0,1.);uptown('tablet_上城远',60,110,3600,4700,.95,2.6);downtown();scene()
    if 'ui' in only:ui()
    if 'smudge' in only:smudge()
    if 'def' in only:default()
    json.dump(dict(说明='坐标：米，原点 麦迪逊×东76街，X东 Y真北。数据 © OpenStreetMap 贡献者 ODbL 1.0',az=AZ,street=X,tex=META),open(mp,'w'),ensure_ascii=False,indent=0)
