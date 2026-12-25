"""render script"""
import sys,os,math,random
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));NAME='pepper_can';SEED=1407
RC=.0110;HT=.068
def textures(D):
    from PIL import Image,ImageDraw,ImageFont,ImageFilter
    S=4096;r=random.Random(SEED);n=np.random.default_rng(SEED);mmx=S/(2*math.pi*RC*1e3);mmy=S/(HT*1e3)
    F=lambda s,b='Bold':ImageFont.truetype(f'/usr/share/fonts/truetype/liberation/LiberationSans-{b}.ttf',int(s))
    def noise(cx,cy):
        a=(n.random((cy,cx))*255).astype('u1');a=np.concatenate([a,a[:,:3]],1);w=int(S*(cx+3)/cx);return np.asarray(Image.fromarray(a).resize((w,S),Image.BICUBIC),'f4')[:, :S]/255
    def fbm(c,o=5):
        t=0;w=1;s=0
        for k in range(o):t=t+noise(c*2**k,c*2**k)*w;s+=w;w*=.58
        return t/s

    q=40;W,H=int(2*math.pi*RC*1e3*q),int(HT*1e3*q);A=Image.new('RGB',(W,H),(196,42,10));d=ImageDraw.Draw(A);Y=lambda z:H-z*q;X=lambda x:W/2+x*q
    OR,BK,WH,YE=(196,42,10),(17,15,15),(226,220,205),(236,150,22)
    d.rectangle((0,Y(9.5),W,Y(3.2)),fill=BK);d.rectangle((0,Y(10.3),W,Y(9.9)),fill=YE);d.rectangle((0,Y(62),W,Y(58.6)),fill=BK)
    def rot(txt,f,fill,cx,cz,tr=0):
        w=int(sum(f.getlength(c)+tr for c in txt))+40;h=int(f.size*1.35);t=Image.new('L',(w,h),0);dd=ImageDraw.Draw(t);x=20
        for c in txt:dd.text((x,0),c,font=f,fill=255);x+=f.getlength(c)+tr
        b=t.getbbox();t=t.crop(b).rotate(90,expand=True);A.paste(Image.new('RGB',t.size,fill),(int(X(cx)-t.size[0]/2),int(Y(cz)-t.size[1]/2)),t)

    tip=[(-8.2,13),(-8.6,24),(-7.2,33),(-8.3,43),(-5.0,37.5),(-4.6,47),(-1.6,57.2),(-.6,47.5),(1.8,42.5),(3.6,51.5),(5.4,43),(5.0,37),(7.6,43.5),(8.4,31),(8.0,21),(8.2,13)];P=[]
    for i in range(len(tip)-1):
        (x0,z0),(x1,z1)=tip[i],tip[i+1];k=.16 if i%2 else -.13
        for t in np.linspace(0,1,24):P.append((x0+(x1-x0)*t-(z1-z0)*k*math.sin(math.pi*t),z0+(z1-z0)*t+(x1-x0)*k*math.sin(math.pi*t)))
    d.polygon([(X(x),Y(z)) for x,z in P],fill=(150,24,8))
    rot('BRASA',F(9.6*q),WH,-1.6,35,tr=.35*q);rot('DEFENSE SPRAY',F(2.75*q),YE,4.6,35.4,tr=.33*q);rot('OC PEPPER FORMULA  ·  STREAM',F(1.35*q,'Regular'),WH,7.3,35,tr=.05*q)
    for k,(t,s) in enumerate((('NET WT 0.54 OZ (15 g)',1.25),('RANGE 6-10 FT',1.25))):
        f=F(s*q);d.text((X(0)-f.getlength(t)/2,Y(8.3-2.3*k)),t,font=f,fill=WH)

    bx=lambda x:((W+x*q)%W);x0=X(11.6);d.rounded_rectangle((x0,Y(56.5),x0+17.2*q,Y(13)),radius=.8*q,fill=WH)
    f=F(1.55*q);d.rectangle((x0,Y(56.5),x0+17.2*q,Y(53.2)),fill=BK);d.text((x0+.8*q,Y(55.9)),'WARNING: STRONG IRRITANT',font=F(1.12*q),fill=YE);g=F(.86*q,'Regular');z=52.4
    for l in ('DIRECTIONS  Flip up safety cap. Aim at','face, press top and sweep side to side.','Hold at least 3 ft away. Do not spray','into the wind.','','FIRST AID  Move to fresh air. Do not rub.','Flush eyes with cool water 15 minutes.','Remove contact lenses. If irritation','continues, get medical attention.','','CONTENTS UNDER PRESSURE. Do not','puncture or burn. Do not store above','120 F or leave in a closed vehicle.','KEEP OUT OF REACH OF CHILDREN.','Must be 18 or older to carry.','','ACTIVE: Oleoresin capsicum ... 10%','OTHER INGREDIENTS ........... 90%'):
        d.text((x0+.8*q,Y(z)),l,font=F(.84*q) if l.isupper() else g,fill=(28,24,22));z-=1.42
    bz=26.0;x=x0+1.2*q
    d.rectangle((x0+.8*q,Y(bz-.4),x0+16.4*q,Y(15.4)),fill=(236,233,224));rr=random.Random(3)
    while x<x0+15.6*q:
        w=rr.choice((.16,.16,.32,.48))*q;d.rectangle((x,Y(bz-1.),x+w,Y(17.4)),fill=BK);x+=w+rr.choice((.16,.2,.36))*q
    d.text((x0+2.4*q,Y(17.1)),'0  00417  13900  4',font=F(1.25*q,'Regular'),fill=BK)
    x1=X(-27.2);rot('BRASA',F(5.2*q),WH,-23.4,36,tr=.2*q);rot('FOR SELF-DEFENSE USE ONLY',F(1.5*q),YE,-19.2,36,tr=.1*q);rot('Dist. by Brasa Products, Bronx NY   LOT 7C 0312   EXP 08',F(1.05*q,'Regular'),WH,-16.7,36)
    A=np.asarray(A.resize((S,S),Image.LANCZOS),'f4')/255

    A[...,2]=np.roll(A[...,2],3,1);A*=(.95+.10*noise(900,900))[...,None]
    yy=(np.arange(S)[::-1]/S*HT*1e3)[:,None]*np.ones((1,S),'f4');xx=(np.arange(S)/S)[None]*np.ones((S,1),'f4')
    fade=np.clip(.5+.5*np.cos((xx-.70)*2*math.pi),0,1)**2*.30*(.6+.8*fbm(5,3));lum=A.mean(2,keepdims=True);A=A*(1-fade[...,None])+(lum*.55+A*.35+np.array((.22,.13,.09)))*fade[...,None]

    f1=fbm(26,6);f2=fbm(6,3)
    edge=np.exp(-np.clip(yy-.2,0,99)/1.25)*.62+np.exp(-np.clip(61.6-yy,0,99)/1.3)*.50*(yy<70)+np.where(yy>61.6,.30,0);belly=.13*np.clip(f2*3-1.35,0,1)+.17*np.exp(-(((xx-.33)/.05)**2+((yy-21)/6)**2))+.14*np.exp(-(((xx-.61)/.03)**2+((yy-50)/4)**2))
    v=f1+edge*(.45+.9*f2)+belly;chip=np.clip((v-.775)/.012,0,1);halo=np.clip((v-.752)/.012,0,1)-chip

    M_=Image.new('L',(S,S),0);Q=Image.new('L',(S,S),0)
    for im,cnt,lo,hi in((M_,170,120,255),(Q,1500,40,150)):
        d=ImageDraw.Draw(im)
        for _ in range(cnt):
            x,y=r.uniform(0,S),r.uniform(0,S);th=r.choice((r.gauss(0,.3),r.gauss(1.2,.35),r.uniform(0,3.1)));L=abs(r.gauss(0,3.2))*mmx+20;b=r.gauss(0,.35);val=r.randint(lo,hi);w=r.choice((1,1,1,2)) if im is Q else r.choice((1,2,2,3));K=12
            for k in range(K):
                nx,ny=x+L/K*math.cos(th),y+L/K*math.sin(th);
                for o in(-S,0,S):d.line((x+o,y,nx+o,ny),fill=int(val*math.sin(math.pi*(k+.7)/(K+.4))),width=w)
                x,y=nx,ny;th+=b/K
    scr=np.asarray(M_,'f4')/255;fine=np.asarray(Q,'f4')/255
    bare=np.maximum(chip,np.clip((scr-.35)/.3,0,1)*(noise(700,700)>.32))
    A=A*(1-halo[...,None]*.75)+np.array((.62,.52,.44))*halo[...,None]*.75;A=A*(1-(fine*.35)[...,None])+.62*(fine*.35)[...,None]

    gr=np.clip(fbm(9,5)*2.4-1.0,0,1)*.45+np.exp(-np.clip(yy,0,99)/2.2)*.5+np.where(yy>60.5,.35,0)*fbm(40,3);A=A*(1-.42*gr[...,None])+np.array((.10,.065,.04))*.42*gr[...,None]

    G=fbm(4,4)*.35
    for u,z,ro in((.44,46,.2),(.58,30,-.3),(.30,40,.5),(.72,48,-.1),(.08,34,.3),(.5,17,.0)):
        X_=(xx-u)*2*math.pi*RC*1e3;Z_=yy-z;c,s=math.cos(ro),math.sin(ro);a,b=X_*c-Z_*s,X_*s+Z_*c;ra=np.sqrt((a*1.25)**2+(b+2.5)**2)+.5*np.sin(a*.6+u*9)+.3*np.sin(b*.8);env=np.clip(1.25-np.sqrt((a/6.5)**2+(b/8.6)**2),0,.3)/.3
        G=np.maximum(G,env*np.clip(f1*2.6-.85,.0,.62)*(.3+.7*(.5+.5*np.sin(ra*2*math.pi/.46))))
    Image.fromarray((np.clip(A,0,1)*255).astype('u1')).save(D+'/can_colour.jpg',quality=90,subsampling=0)
    Image.fromarray((np.clip(np.dstack([bare,np.clip(G,0,1),np.clip(gr+fine*.3,0,1)]),0,1)*255).astype('u1')).save(D+'/can_masks.jpg',quality=88,subsampling=0)
if len(sys.argv)>2 and sys.argv[1]=='tex':textures(sys.argv[2]);sys.exit()

import bpy,subprocess,tempfile,shutil
from mathutils import Vector,noise
TMP=tempfile.mkdtemp();subprocess.run(['python3',os.path.abspath(__file__),'tex',TMP],check=True)
bpy.ops.wm.read_factory_settings(use_empty=True);D=bpy.data;SC=bpy.context.scene
COL=D.collections.new(NAME);SC.collection.children.link(COL);ROOT=D.objects.new(NAME,None);ROOT.empty_display_size=.03;COL.objects.link(ROOT)
def mat(name):
    m=D.materials.new(name);m.use_nodes=True;t=m.node_tree;t.nodes.clear();n=t.nodes.new('NodeFrame');n.name='LOOK';n.label='worn already: look.wear leaves it alone';return m,t
def nn(t,k,ins=None,**kw):
    n=t.nodes.new(k)
    for a,b in kw.items():setattr(n,a,b)
    for a,b in(ins or {}).items():
        if isinstance(b,bpy.types.NodeSocket):t.links.new(b,n.inputs[a])
        else:n.inputs[a].default_value=b
    return n
def M(t,op,a,b=0.,c=0.,cl=False):return nn(t,'ShaderNodeMath',{0:a,1:b,2:c},operation=op,use_clamp=cl).outputs[0]
def ramp(t,x,a,b,lo=0.,hi=1.):return nn(t,'ShaderNodeMapRange',{0:x,1:a,2:b,3:lo,4:hi},interpolation_type='SMOOTHSTEP').outputs[0]
def mixc(t,f,a,b):return nn(t,'ShaderNodeMix',{0:f,6:a,7:b},data_type='RGBA').outputs[2]
def ns(t,v,s,d=4.,r=.6):return nn(t,'ShaderNodeTexNoise',{'Vector':v,'Scale':s,'Detail':d,'Roughness':r}).outputs[0]
def att(t,n):return nn(t,'ShaderNodeAttribute',attribute_name=n).outputs['Fac']
def out(t,s):nn(t,'ShaderNodeOutputMaterial',{0:s})
def img(t,f,uv,cs):
    i=D.images.load(TMP+'/'+f);i.colorspace_settings.name=cs;i.pack();i.filepath='//'+f;return nn(t,'ShaderNodeTexImage',{0:uv},image=i)
def m_can():
    m,t=mat('pepper_can_paint');P=nn(t,'ShaderNodeTexCoord').outputs['Object'];uv=nn(t,'ShaderNodeUVMap',uv_map='UV').outputs[0];c=img(t,'can_colour.jpg',uv,'sRGB').outputs[0];k=nn(t,'ShaderNodeSeparateColor',{0:img(t,'can_masks.jpg',uv,'Non-Color').outputs[0]}).outputs
    fo=att(t,'foil');bare=M(t,'MAXIMUM',k[0],fo);n1=ns(t,P,420,5);peel=ns(t,P,900,2,.4)
    b=nn(t,'ShaderNodeBump',{'Height':M(t,'ADD',M(t,'MULTIPLY',k[0],-1.),M(t,'MULTIPLY',peel,.10)),'Strength':.8,'Distance':.00006}).outputs[0]
    ro=M(t,'ADD',M(t,'ADD',.20,M(t,'MULTIPLY',k[1],.30)),M(t,'MULTIPLY',k[2],.34),cl=True)
    A=nn(t,'ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':ro,'IOR':1.5,'Normal':b})
    al=mixc(t,n1,(.79,.785,.77,1),(.52,.50,.47,1));al=mixc(t,M(t,'MULTIPLY',k[2],.55),al,(.13,.10,.075,1))
    E=nn(t,'ShaderNodeBsdfPrincipled',{'Base Color':al,'Metallic':1.,'Roughness':M(t,'ADD',.24,M(t,'MULTIPLY',n1,.3)),'Normal':b});out(t,nn(t,'ShaderNodeMixShader',{0:bare,1:A.outputs[0],2:E.outputs[0]}).outputs[0]);return m
def m_plastic(name,col,rough,sss=0.):
    m,t=mat(name);P=nn(t,'ShaderNodeTexCoord').outputs['Object'];w=att(t,'wear');g=att(t,'groove');n1=ns(t,P,260,5);n2=ns(t,P,70,4);e=ns(t,P,2600,2)
    sc=ramp(t,ns(t,nn(t,'ShaderNodeMapping',{0:P,'Scale':(1.,.05,1.),'Rotation':(.4,.3,.7)}).outputs[0],2600,2),.66,.72);sc2=ramp(t,ns(t,nn(t,'ShaderNodeMapping',{0:P,'Scale':(.04,1.,1.),'Rotation':(.2,.9,.1)}).outputs[0],2300,2),.67,.73);sc=M(t,'MULTIPLY',M(t,'MAXIMUM',sc,sc2),ramp(t,n2,.45,.65))
    hi=tuple(min(1,x*1.7+.035) for x in col);lo=(.075,.06,.045)
    c=mixc(t,M(t,'MULTIPLY',ramp(t,M(t,'ADD',w,M(t,'MULTIPLY',M(t,'SUBTRACT',n1,.5),.9)),.35,.8),.8),(*col,1),(*hi,1));c=mixc(t,M(t,'MULTIPLY',sc,.5),c,(*hi,1));c=mixc(t,M(t,'MULTIPLY',ramp(t,M(t,'MULTIPLY',g,ramp(t,n2,.3,.6,.4,1.2)),.25,.9),.75),c,(*lo,1))
    ro=M(t,'ADD',M(t,'SUBTRACT',M(t,'ADD',rough-.08,M(t,'MULTIPLY',n2,.2)),M(t,'MULTIPLY',w,.16)),M(t,'MULTIPLY',g,.25),cl=True)
    b=nn(t,'ShaderNodeBump',{'Height':M(t,'ADD',M(t,'MULTIPLY',e,.7),M(t,'MULTIPLY',sc,-.6)),'Strength':.35,'Distance':.00006}).outputs[0]
    out(t,nn(t,'ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':ro,'IOR':1.49,'Normal':b,'Subsurface Weight':sss,'Subsurface Scale':.001}).outputs[0]);return m
def m_steel():
    m,t=mat('pepper_ring_steel');P=nn(t,'ShaderNodeTexCoord').outputs['Object'];a=ns(t,P,330,5);b=ns(t,P,120,4);r=ramp(t,b,.56,.70)
    out(t,nn(t,'ShaderNodeBsdfPrincipled',{'Base Color':mixc(t,M(t,'MULTIPLY',r,.7),mixc(t,a,(.62,.60,.57,1),(.40,.38,.35,1)),(.13,.055,.022,1)),'Metallic':M(t,'SUBTRACT',1.,M(t,'MULTIPLY',r,.55)),'Roughness':M(t,'ADD',M(t,'ADD',.16,M(t,'MULTIPLY',a,.2)),M(t,'MULTIPLY',r,.35)),'Normal':nn(t,'ShaderNodeBump',{'Height':a,'Strength':.2,'Distance':.0001}).outputs[0]}).outputs[0]);return m
def obj(name,V,F,m,at={},uv=None,org=(0,0,0)):
    V=np.asarray(V,'f8')-np.array(org);me=D.meshes.new(name);me.from_pydata(V.tolist(),[],[tuple(map(int,f)) for f in F]);me.materials.append(m);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    for k,v in at.items():a=me.attributes.new(k,'FLOAT','POINT');a.data.foreach_set('value',np.broadcast_to(np.asarray(v,'f4'),len(V)).copy())
    if uv is not None:me.uv_layers.new(name='UV').data.foreach_set('uv',np.asarray(uv,'f4').ravel())
    o=D.objects.new(name,me);COL.objects.link(o);o.parent=ROOT;o.location=org;return o

def arc(c,r,a0,a1,n):return [(c[0]+r*math.cos(math.radians(a0+(a1-a0)*i/n)),c[1]+r*math.sin(math.radians(a0+(a1-a0)*i/n))) for i in range(n+1)]
prof=[(.00001,.0030),(.003,.0028),(.0055,.0021),(.0072,.0011),(.0080,.0004)]+arc((.0090,.0012),.0012,-120,-90,3)+arc((.0092,.0018),.0018,-88,0,12)+[(RC,.0018+(.0605-.0018)*k/58) for k in range(1,59)]+arc((.0077,.0605),.0033,2,80,12)+[(.0079,.0642),(.0076,.0660)]
N=288;V=[];FO=[];UV=[];F=[]
for r,z in prof:
    for i in range(N):
        a=2*math.pi*i/N;q=r
        for da,dz,dd,sa,sz in((1.05,.021,.00045,.0045,.0060),(2.4,.0495,.00035,.0040,.0035),(4.1,.012,.00030,.0055,.0030),(5.6,.036,.00018,.008,.010)):
            x=((a-da+math.pi)%(2*math.pi)-math.pi)*RC;q-=dd*math.exp(-(x/sa)**2-((z-dz)/sz)**2)*(r>.009)
        V.append((q*math.cos(a),q*math.sin(a),z));FO.append(1. if r<.0083 and z<.004 else 0.)
for j in range(len(prof)-1):
    for i in range(N):
        i2=(i+1)%N;F.append((j*N+i,j*N+i2,(j+1)*N+i2,(j+1)*N+i))
        for jj,ii in((j,i),(j,i+1),(j+1,i+1),(j+1,i)):UV.append((ii/N+.75,prof[jj][1]/HT))
obj('铝罐',V,F,m_can(),{'foil':FO},UV)

def smin(a,b,k):h=np.clip(.5+.5*(b-a)/k,0,1);return b*(1-h)+a*h-k*h*(1-h)
smax=lambda a,b,k:-smin(-a,-b,k)
def cyl(p,ax,c,r,h0,h1,rd=.4):
    o=[i for i in range(3) if i!=ax];d=np.hypot(p[o[0]]-c[0],p[o[1]]-c[1])-r+rd;e=np.abs(p[ax]-(h0+h1)/2)-(h1-h0)/2+rd;return np.minimum(np.maximum(d,e),0)+np.hypot(np.maximum(d,0),np.maximum(e,0))-rd
def box(p,c,h,rd):
    q=[np.abs(p[i]-c[i])-h[i]+rd for i in range(3)];return np.sqrt(sum(np.maximum(x,0)**2 for x in q))+np.minimum(np.maximum(np.maximum(q[0],q[1]),q[2]),0)-rd
def nets(fn,lo,hi,s):
    ax=[np.arange(lo[i],hi[i]+s,s) for i in range(3)];g=np.meshgrid(*ax,indexing='ij');d=fn(g);I=d<0;sh=[k-1 for k in d.shape];acc=np.zeros((*sh,3));cnt=np.zeros(sh)
    cs=lambda A,o:A[tuple(slice(o[i],o[i]+sh[i]) for i in range(3))]
    for i in range(3):
        for u in(0,1):
            for w in(0,1):
                a=[0,0,0];o=[j for j in range(3) if j!=i];a[o[0]]=u;a[o[1]]=w;b=list(a);b[i]=1;da,db=cs(d,a),cs(d,b);x=(da<0)!=(db<0);t=np.where(x,da/np.where(x,da-db,1),0);cnt+=x
                for j in range(3):acc[...,j]+=x*(a[j]+(t if j==i else 0))
    on=cnt>0;ix=-np.ones(sh,int);ix[on]=np.arange(on.sum());V=(acc[on]/cnt[on][:,None]+np.argwhere(on))*s+np.array(lo);F=[]
    for i in range(3):
        o=[(i+1)%3,(i+2)%3];sl=[slice(None)]*3;sl[i]=slice(0,-1);sl2=list(sl);sl2[i]=slice(1,None);x=np.argwhere(I[tuple(sl)]!=I[tuple(sl2)]);x=x[(x[:,o[0]]>0)&(x[:,o[1]]>0)&(x[:,o[0]]<sh[o[0]])&(x[:,o[1]]<sh[o[1]])]
        e0=np.zeros(3,int);e1=np.zeros(3,int);e0[o[0]]=1;e1[o[1]]=1;q=np.stack([ix[tuple((x-e).T)] for e in(e0+e1,e1,np.zeros(3,int),e0)],1);ins=I[tuple(x.T)];q[~ins]=q[~ins][:,::-1];F.append(q)
    F=np.concatenate(F)
    f=lambda P:fn([P[:,0],P[:,1],P[:,2]])
    def grad(P,h=.05):return np.stack([f(P+h*np.eye(3)[i])-f(P-h*np.eye(3)[i]) for i in range(3)],1)/(2*h)
    for _ in range(4):G=grad(V);V=V-np.clip(f(V),-s,s)[:,None]*G/np.maximum((G**2).sum(1),.2)[:,None]
    G=grad(V);G/=np.linalg.norm(G,axis=1)[:,None]+1e-9;we=np.clip((.7+f(V-.7*G))/.42,0,1);gr=np.clip((.9-f(V+.9*G))/.6,0,1);return V,F,we,gr
def part(name,fn,lo,hi,s,m,org=(0,0,0)):
    V,F,w,g=nets(fn,lo,hi,s);return obj(name,V*1e-3,F,m,{'wear':w,'groove':g},None,org)

def housing(p):
    x,y,z=p;d=cyl(p,2,(0,0),11.25,62.2,80.2,.7);th=np.arctan2(y,x);side=np.clip((np.abs(np.cos(th))-.55)/.2,0,1)
    rib=np.where((z>66.5)&(z<77.5),.28*np.clip(np.cos(z*2*math.pi/1.5)*1.6,-1,1)*side,0);d=d+np.where(np.abs(d)<1.2,.28*side*((z>66)&(z<78))-rib,0)*.8
    d=smax(d,-cyl(p,2,(0,0),9.9,55,64.6,.2),.3)
    d=smin(d,smax(box(p,(0,12.4,74.5),(2.6,4.4,4.6),1.6),-cyl(p,0,(14.0,74.5),2.15,-9,9,.1),.5),1.0)
    d=smax(d,-cyl(p,1,(0,74.5),2.7,-14,-9.4,.3),.35);d=smax(d,-(np.abs(z-65.4)-.16+np.maximum(0,10.9-np.hypot(x,y))),.12)
    d=smax(d,-box(p,(0,-1,82),(6.6,8.2,5.5),1.4),.4);d=smax(d,-cyl(p,0,(9.3,81.3),1.75,-6.2,6.2,.2),.3);return smax(d,-(np.hypot(np.abs(x)-10.75,(y)*.9)-.22),.1)
def lid(p):
    x,y,z=p;d=cyl(p,2,(0,0),11.3,80.45,90.,3.0);d=smax(d,80.45-z,.35);d=smin(d,box(p,(0,-11.3,82.1),(4.4,1.9,1.45),1.0),1.1)
    d=smax(d,-cyl(p,2,(0,0),9.9,70,88.4,2.0),.25);k=cyl(p,0,(9.3,81.3),1.35,-5.8,5.8,.3);d=smin(d,k,.5)
    for i in range(5):d=smax(d,-(np.hypot(y+7.2-i*1.5,(z-90.1))-.36+np.maximum(0,np.abs(x)-4.6)),.25)
    return smax(d,-(np.hypot(np.abs(x)-0,(z-80.3))-.0),.05)
def button(p):
    x,y,z=p;d=box(p,(0,-1,80.8),(5.9,7.4,4.2),1.7);d=smax(d,z-(84.2+.10*(y+1)),.6)
    for i in range(6):d=smax(d,-(np.hypot(y+5.6-i*1.7,z-(84.35+.10*(y+1)))-.42+np.maximum(0,np.abs(x)-4.)),.25)
    return d
def nozzle(p):
    d=cyl(p,1,(0,74.5),2.45,-10.7,-7.,.35);d=smax(d,-cyl(p,1,(0,74.5),1.35,-12,-9.9,.2),.3);return smax(d,-cyl(p,1,(0,74.5),.32,-12,-8,.05),.12)
BLK=m_plastic('pepper_plastic_black',(.017,.0165,.0175),.44);RED=m_plastic('pepper_plastic_red',(.50,.055,.014),.40,.15);WHT=m_plastic('pepper_nozzle',(.62,.60,.54),.42,.2)
part('喷头座',housing,(-13,-13,61),(13,18.5,82),.24,BLK);part('翻盖',lid,(-13,-15,79),(13,13,91.5),.24,BLK,(0,.0093,.0813));part('按钮',button,(-7,-9.5,76),(7,7.5,86.5),.24,RED);part('喷嘴',nozzle,(-3.2,-11.5,71.2),(3.2,-6.2,77.8),.12,WHT)

V=[];F=[];K=400;n=14;Rr=.0112;hw,hh=.00095,.00052;c=Vector((0,.0140+.0012,.0745-Rr+.0009));ti=.10;ex=Vector((1,0,0));ed=Vector((0,-math.sin(ti)*-1,-math.cos(ti))).normalized();en=ex.cross(ed).normalized();rot=.8
for k in range(K+1):
    t=k/K;a=rot+4*math.pi*t;ofs=(-hh*1.04 if t<.5 else hh*1.04);b=(t-.5)*2*math.pi*2;ofs=hh*1.04*math.tanh((t-.5)*22);rd=ex*math.cos(a)+ed*math.sin(a);e=min(1,min(t,1-t)*70+.35);p=c+rd*Rr+en*ofs
    for i in range(n):
        q=6.2831853*i/n;co,si=math.cos(q),math.sin(q);sq=lambda v:math.copysign(abs(v)**.7,v);V.append(tuple(p+rd*(hw*sq(co)*e)+en*(hh*sq(si)*e)))
for k in range(K):F+=[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for i in range(n)]
F+=[tuple(reversed(range(n))),tuple(K*n+i for i in range(n))];obj('钥匙环',V,F,m_steel())
for o in ROOT.children:print('PART',o.name,len(o.data.polygons))
bpy.context.view_layer.update();P=[o.matrix_world@Vector(c) for o in ROOT.children for c in o.bound_box];print('SIZE',[(round(min(p[i] for p in P),4),round(max(p[i] for p in P),4)) for i in range(3)],'faces',sum(len(o.data.polygons) for o in ROOT.children))
import bmesh
for o in ROOT.children:
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(o.data);bm.free()
D.orphans_purge(do_recursive=True);O_=os.path.abspath(os.path.join(HERE,'..',NAME+'.blend'));bpy.ops.wm.save_as_mainfile(filepath=O_,compress=True);print('MB',os.path.getsize(O_)/1e6);shutil.rmtree(TMP)
