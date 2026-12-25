"""render script"""
import sys,os,math,random
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));NAME='flashlight';SEED=139
UL,V0,VL=.182,-.14,.28
def textures(D):
    from PIL import Image,ImageDraw,ImageFont,ImageFilter
    r=random.Random(SEED);n=np.random.default_rng(SEED);S=4096
    px=lambda a,y:(a%1*S,(1-(y-V0)/VL)*S)
    A=Image.new('L',(S,S),0);d=ImageDraw.Draw(A)
    def scratch(a,y,L,th,val,w,bend):
        P=[];x0,y0=px(a,y);t=th
        for k in range(14):
            P.append((x0,y0));x0+=L/13*math.cos(t)/UL*S;y0+=L/13*math.sin(t)/VL*S;t+=bend/13
        for o in(-S,0,S):
            for k in range(13):
                f=math.sin(math.pi*(k+.6)/13.4)
                d.line([(P[k][0]+o,P[k][1]),(P[k+1][0]+o,P[k+1][1])],fill=int(val*f),width=w)
    for i in range(1500):
        z=r.random();y=r.uniform(-.134,-.084) if z<.52 else r.uniform(-.06,.02) if z<.8 else r.uniform(.105,.135)
        th=r.choice((r.gauss(0,.18),r.gauss(math.pi/2,.25),r.uniform(0,6.28),r.gauss(.6,.1)));scratch(r.random(),y,abs(r.gauss(0,.006))+.0008,th,r.choice((45,60,80,110,150,235)),1 if r.random()<.9 else 2,r.gauss(0,.25))
    for k in range(26):
        a,y,th=r.random(),r.choice((r.uniform(-.133,-.115),r.uniform(-.05,.015),r.uniform(.11,.134))),r.gauss(.1,.5)
        for j in range(r.randint(5,16)):scratch(a+r.gauss(0,.012),y+r.gauss(0,.0012),abs(r.gauss(.004,.003)),th+r.gauss(0,.05),r.randint(60,255),1,r.gauss(0,.08))
    for k in range(260):
        a,y=r.random(),r.choice((r.uniform(-.134,-.128),r.uniform(-.134,-.084),r.uniform(.128,.135),r.uniform(-.05,.02)));x,q=px(a,y);s=abs(r.gauss(0,3.2))+1.2
        d.polygon([(x+s*1.6*r.uniform(.5,1.2)*math.cos(t),q+s*r.uniform(.5,1.2)*math.sin(t)) for t in np.linspace(0,5.6,8)],fill=r.choice((130,200,255)))
    def noise(cx,cy):return np.asarray(Image.fromarray((n.random((cy,cx))*255).astype('u1')).resize((S,S),Image.BICUBIC),'f4')/255
    G=(noise(7,9)*.5+noise(31,37)*.3+noise(120,90)*.2)*.45
    yy,xx=np.mgrid[0:S,0:S]
    for a,y,ro in((.18,-.034,.3),(.33,-.030,-.2),(.42,-.004,.5),(.80,-.040,.1),(.15,-.098,.9),(.62,-.104,-.5),(.93,-.099,.2),(.52,.006,.0)):
        cx,cy=px(a,y);w,h=int(.016/UL*S),int(.016/VL*S);x0,y0=int(cx)-w,int(cy)-h;sl=np.s_[max(0,y0):y0+2*h,max(0,x0):min(S,x0+2*w)]
        X=(xx[sl]-cx)*UL/S*1e3;Y=(yy[sl]-cy)*VL/S*1e3;c,s=math.cos(ro),math.sin(ro);X,Y=X*c-Y*s,X*s+Y*c
        rad=np.sqrt((X*1.25)**2+(Y+2.5)**2)+.55*np.sin(X*.55+a*9)+.3*np.sin(Y*.8+X*.3);ridge=.5+.5*np.sin(rad*2*math.pi/.47)
        env=np.clip(1.25-np.sqrt((X/6.8)**2+(Y/9)**2),0,.35)/.35;env*=.35+.65*G[sl]/max(.01,G[sl].max());G[sl]=np.maximum(G[sl],env*(.30+.70*ridge))
    B=Image.new('L',(S,S),0);d=ImageDraw.Draw(B)
    for k in range(420):
        x,q=px(r.random(),r.uniform(-.133,.134));s=abs(r.gauss(0,.0011))+.0002;a,b=s/UL*S,s/VL*S;d.ellipse((x-a,q-b,x+a,q+b),outline=r.randint(60,190),width=r.randint(1,4),fill=r.randint(5,45))
    B=np.asarray(B.filter(ImageFilter.GaussianBlur(1.2)),'f4')/255*np.clip(noise(50,70)*1.8-.3,0,1)
    B=np.clip(B+np.clip(noise(300,460)-.70,0,1)*.7*np.clip(noise(9,9)*2-.6,0,1),0,1)
    Image.fromarray(np.dstack([np.asarray(A),(np.clip(G,0,1)*255).astype('u1'),(B*255).astype('u1')])).save(D+'/torch_marks.jpg',quality=88,subsampling=0)

    T=Image.new('L',(2048,512),0);d=ImageDraw.Draw(T);f=lambda s,b='Bold':ImageFont.truetype(f'/usr/share/fonts/truetype/liberation/LiberationSans-{b}.ttf',s)
    d.text((60,60),'KESTREL HILL',font=f(190),fill=235);d.text((64,300),'KH-3 LED   6061-T6   IPX6   No. 0418273',font=f(82,'Regular'),fill=225)
    m=np.asarray(T,'f4')*np.clip(np.asarray(Image.fromarray((n.random((60,240))*255).astype('u1')).resize((2048,512),Image.BICUBIC),'f4')/255*1.7+.12,0,1)
    Image.fromarray(m.astype('u1')).save(D+'/torch_etch.png')
if len(sys.argv)>2 and sys.argv[1]=='tex':textures(sys.argv[2]);sys.exit()

import bpy,bmesh,subprocess,tempfile
from mathutils import Vector,noise
TMP=tempfile.mkdtemp();subprocess.run(['python3',os.path.abspath(__file__),'tex',TMP],check=True)
bpy.ops.wm.read_factory_settings(use_empty=True);D=bpy.data;SC=bpy.context.scene;SC.unit_settings.system='METRIC'
COL=D.collections.new(NAME);SC.collection.children.link(COL);ROOT=D.objects.new(NAME,None);ROOT.empty_display_size=.05;COL.objects.link(ROOT)
R=random.Random(SEED)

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
def img(t,f,uv,cs='Non-Color',ext='REPEAT'):
    i=D.images.get(f) or D.images.load(TMP+'/'+f);i.colorspace_settings.name=cs
    if not i.packed_file:i.pack();i.filepath='//'+f
    return nn(t,'ShaderNodeTexImage',{0:uv},image=i,extension=ext)
def m_anod():
    m,t=mat('torch_anodised');P=nn(t,'ShaderNodeTexCoord').outputs['Object'];uv=nn(t,'ShaderNodeUVMap',uv_map='UV').outputs[0]
    mk=nn(t,'ShaderNodeSeparateColor',{0:img(t,'torch_marks.jpg',uv).outputs[0]}).outputs;w=att(t,'wear');g=att(t,'groove')
    n1=ns(t,P,240,5,.65);n2=ns(t,P,38,4);n3=ns(t,P,1500,2)
    edge=ramp(t,M(t,'ADD',w,M(t,'ADD',M(t,'MULTIPLY',M(t,'SUBTRACT',n1,.5),1.1),M(t,'MULTIPLY',M(t,'SUBTRACT',n2,.5),.9))),.52,.72)
    ce=nn(t,'ShaderNodeUVMap',uv_map='ETCH').outputs[0];etch=img(t,'torch_etch.png',ce,ext='CLIP').outputs[0]
    bare=M(t,'MAXIMUM',edge,M(t,'MULTIPLY',ramp(t,mk[0],.30,.85),.9))
    grime=M(t,'MULTIPLY',ramp(t,g,.35,1.),ramp(t,n2,.36,.62,.15,.95));film=mk[1];salt=mk[2]

    y=nn(t,'ShaderNodeSeparateXYZ',{0:P}).outputs[1];ring=nn(t,'ShaderNodeTexNoise',{'W':M(t,'MULTIPLY',y,5200.),'Detail':2.},noise_dimensions='1D').outputs[0]
    H=M(t,'ADD',M(t,'MULTIPLY',ring,.35),M(t,'ADD',M(t,'MULTIPLY',n3,.25),M(t,'MULTIPLY',mk[0],-1.2)));b=nn(t,'ShaderNodeBump',{'Height':H,'Strength':.35,'Distance':.00005}).outputs[0]
    tone=mixc(t,n2,(.010,.0098,.0115,1),(.021,.0195,.021,1));c=mixc(t,M(t,'MULTIPLY',ramp(t,M(t,'ADD',w,M(t,'MULTIPLY',n1,.5)),.35,.75),.7),tone,(.050,.043,.045,1))
    c=mixc(t,M(t,'MULTIPLY',mk[0],.5),c,(.09,.088,.09,1));c=mixc(t,M(t,'MULTIPLY',grime,.8),c,(.060,.048,.036,1));c=mixc(t,M(t,'MULTIPLY',salt,.45),c,(.30,.29,.27,1));c=mixc(t,etch,c,(.42,.42,.43,1))
    ro=M(t,'ADD',M(t,'ADD',.25,M(t,'MULTIPLY',film,.26)),M(t,'ADD',M(t,'MULTIPLY',grime,.45),M(t,'ADD',M(t,'MULTIPLY',salt,.4),M(t,'MULTIPLY',etch,.3))),cl=True)
    A=nn(t,'ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':ro,'IOR':1.62,'Normal':b})
    al=mixc(t,n1,(.80,.80,.79,1),(.58,.57,.555,1));al=mixc(t,M(t,'MULTIPLY',grime,.7),al,(.10,.085,.07,1))
    E=nn(t,'ShaderNodeBsdfPrincipled',{'Base Color':al,'Metallic':1.,'Roughness':M(t,'ADD',.24,M(t,'MULTIPLY',n1,.26)),'Normal':b})
    out(t,nn(t,'ShaderNodeMixShader',{0:bare,1:A.outputs[0],2:E.outputs[0]}).outputs[0]);return m
def m_rubber(name,base=.018,rough=.62):
    m,t=mat(name);P=nn(t,'ShaderNodeTexCoord').outputs['Object'];a=ns(t,P,300,4);d=ns(t,P,60,4);g=att(t,'groove');w=att(t,'wear')
    c=mixc(t,ramp(t,d,.35,.7),(base,base,base*1.05,1),(base*1.9,base*1.8,base*1.7,1));c=mixc(t,M(t,'MULTIPLY',ramp(t,g,.2,1.),.65),c,(.085,.072,.058,1))
    ro=M(t,'SUBTRACT',M(t,'ADD',rough-.08,M(t,'MULTIPLY',a,.2)),M(t,'MULTIPLY',w,.28))
    out(t,nn(t,'ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':ro,'Normal':nn(t,'ShaderNodeBump',{'Height':ns(t,P,2600,2),'Strength':.25,'Distance':.00006}).outputs[0]}).outputs[0]);return m
def m_glass():
    """render script"""
    m,t=mat('torch_glass');P=nn(t,'ShaderNodeTexCoord').outputs['Object'];lw=nn(t,'ShaderNodeFresnel',{0:1.42}).outputs[0]
    sm=ns(t,nn(t,'ShaderNodeMapping',{0:P,'Scale':(1,1,3.2),'Rotation':(0,.7,0)}).outputs[0],55,5);du=ramp(t,ns(t,P,900,2),.66,.74)
    gl=nn(t,'ShaderNodeBsdfAnisotropic',{0:(.86,.84,1,1),'Roughness':M(t,'MULTIPLY',ramp(t,sm,.5,.8),.22)});tr=nn(t,'ShaderNodeBsdfTransparent',{0:(.965,.975,.965,1)})
    a=nn(t,'ShaderNodeMixShader',{0:M(t,'MULTIPLY',lw,1.5,cl=True),1:tr.outputs[0],2:gl.outputs[0]});df=nn(t,'ShaderNodeBsdfTranslucent',{0:(.7,.7,.7,1)});dd=nn(t,'ShaderNodeBsdfDiffuse',{0:(.5,.5,.5,1)});q=nn(t,'ShaderNodeMixShader',{0:.5,1:df.outputs[0],2:dd.outputs[0]})
    out(t,nn(t,'ShaderNodeMixShader',{0:M(t,'ADD',M(t,'MULTIPLY',ramp(t,sm,.48,.8),.035),M(t,'MULTIPLY',du,.05)),1:a.outputs[0],2:q.outputs[0]}).outputs[0]);return m
def m_water():
    m,t=mat('torch_water');b=nn(t,'ShaderNodeBsdfPrincipled',{'Base Color':(1,1,1,1),'Roughness':0.,'IOR':1.333,'Transmission Weight':1.});lp=nn(t,'ShaderNodeLightPath').outputs['Is Shadow Ray']
    out(t,nn(t,'ShaderNodeMixShader',{0:lp,1:b.outputs[0],2:nn(t,'ShaderNodeBsdfTransparent',{0:(.95,.96,.97,1)}).outputs[0]}).outputs[0]);return m
def m_snow():
    m,t=mat('torch_snow');P=nn(t,'ShaderNodeTexCoord').outputs['Object'];a=ns(t,P,1500,4,.7);h=ns(t,P,260,3)
    out(t,nn(t,'ShaderNodeBsdfPrincipled',{'Base Color':mixc(t,h,(.80,.83,.87,1),(.93,.94,.95,1)),'Roughness':ramp(t,a,.35,.6,.22,.7),'IOR':1.31,'Subsurface Weight':.9,'Subsurface Radius':(1.,.95,.9),'Subsurface Scale':.0022,'Normal':nn(t,'ShaderNodeBump',{'Height':a,'Strength':.7,'Distance':.0003}).outputs[0]}).outputs[0]);return m
def m_lens():
    """render script"""
    m,t=mat('torch_lens');g=att(t,'gain');P=nn(t,'ShaderNodeTexCoord').outputs['Object'];die=ramp(t,g,20,40)
    e=nn(t,'ShaderNodeEmission',{0:nn(t,'ShaderNodeVectorMath',{0:(1,.93,.80),'Scale':g},operation='SCALE').outputs[0],1:9.});e.name='EMIT'
    bp=nn(t,'ShaderNodeBump',{'Height':ns(t,P,650,2),'Strength':.16,'Distance':.00012}).outputs[0]
    mi=nn(t,'ShaderNodeBsdfPrincipled',{'Base Color':mixc(t,die,(.90,.905,.90,1),(.75,.58,.10,1)),'Metallic':M(t,'SUBTRACT',1.,die),'Roughness':M(t,'ADD',.045,M(t,'MULTIPLY',die,.4)),'Normal':bp})
    body=nn(t,'ShaderNodeAddShader',{0:e.outputs[0],1:mi.outputs[0]}).outputs[0]
    L=nn(t,'ShaderNodeLightPath').outputs;bf=nn(t,'ShaderNodeNewGeometry').outputs['Backfacing'];see=M(t,'MULTIPLY',M(t,'MAXIMUM',L['Is Diffuse Ray'],L['Is Volume Scatter Ray']),M(t,'SUBTRACT',1.,bf))
    pane=nn(t,'ShaderNodeMixShader',{0:see,1:nn(t,'ShaderNodeBsdfTransparent').outputs[0],2:e.outputs[0]}).outputs[0]
    out(t,nn(t,'ShaderNodeMixShader',{0:att(t,'pane'),1:body,2:pane}).outputs[0]);m.cycles.emission_sampling='NONE';return m
ANOD,RUB,GASK,GLASS,WATER,SNOW,LENS=m_anod(),m_rubber('torch_rubber'),m_rubber('torch_gasket',.010,.5),m_glass(),m_water(),m_snow(),m_lens()

def obj(name,V,F,m,attrs={},uv=None,smooth=True,uv2=None):
    me=D.meshes.new(name);me.from_pydata((np.round(np.asarray(V,'f8')*2**20)/2**20).tolist(),[],F);me.materials.append(m);me.polygons.foreach_set('use_smooth',[smooth]*len(me.polygons))
    for k,v in{'wear':0.,'groove':0.,**attrs}.items():
        a=me.attributes.new(k,'FLOAT','POINT');a.data.foreach_set('value',np.round(np.broadcast_to(np.asarray(v,'f4'),len(V))*128)/128)
    for nm,u in(('UV',uv),('ETCH',uv2)):
        if u is None:continue
        l=me.uv_layers.new(name=nm);l.data.foreach_set('uv',np.round(np.asarray(u,'f4').ravel()*2**15)/2**15)
    o=D.objects.new(name,me);COL.objects.link(o);o.parent=ROOT;return o
def fillet(pts):
    """render script"""
    P=[np.array(p[:2],float) for p in pts];o=[(*P[0],pts[0][3])]
    for i in range(1,len(P)-1):
        a,b,c=P[i-1],P[i],P[i+1];u=(a-b);v=(c-b);la,lb=np.hypot(*u),np.hypot(*v);u/=la;v/=lb;q=pts[i][2];w=pts[i][3];ang=math.acos(np.clip(u@v,-1,1));t=min(q/max(math.tan(ang/2),1e-6),la*.45,lb*.45);s=b+u*t;e=b+v*t
        for lead,p in((u,s),):o.append((*(p+lead*min(.0002,la*.05)),w*.25))
        k=6
        for j in range(k+1):x=j/k;o.append((*((1-x)**2*s+2*x*(1-x)*b+x*x*e),w*(.55+.45*math.sin(math.pi*x))))
        o.append((*(e+v*min(.0002,lb*.05)),w*.25))
    o.append((*P[-1],pts[-1][3]));r=[o[0]]
    for p in o[1:]:
        n=int(math.hypot(p[0]-r[-1][0],p[1]-r[-1][1])/.0022);q=r[-1]
        for j in range(1,n+1):
            f=j/(n+1);r.append((q[0]+(p[0]-q[0])*f,q[1]+(p[1]-q[1])*f,min(q[2],p[2])*.3))
        r.append(p)
    return r
def hand(a,y):return .5+.5*noise.noise((math.cos(a)*1.3,math.sin(a)*1.3,y*26+4))
DENT=[(.9,-.1335,.0011,.0022),(1.25,-.1325,.0006,.0014),(3.9,-.1335,.0009,.0018),(5.35,-.133,.0005,.0012),(2.2,.1342,.0007,.0018),(4.6,.134,.0009,.0016)]
def lathe(name,prof,m,knurl=None,flute=None,flip=False,N=180):
    """render script"""
    TH=np.arange(N)*2*math.pi/N;rows=[(y,r,w,-1) for y,r,w in prof]
    if knurl:
        y0,y1,dp=knurl;st=1.3*2*math.pi*.0192/N;k=int(round((y1-y0)/st));rk=np.interp((y0+y1)/2,[p[0] for p in sorted(prof)],[p[1] for p in sorted(prof)])
        asc=prof[-1][0]>prof[0][0];mid=[(y0+(y1-y0)*j/k,rk,0.,j) for j in range(k+1)];mid=mid if asc else mid[::-1]
        rows=[q for q in rows if (q[0]<y0-1e-5 if asc else q[0]>y1+1e-5)]+mid+[q for q in rows if (q[0]>y1+1e-5 if asc else q[0]<y0-1e-5)]
    V=[];W=[];G=[]
    for y,r,w,j in rows:
        for i in range(N):
            a=TH[i];q=r;ww=w*(.55+.75*hand(a,y));gg=0.
            if j>=0:
                tu=abs(((i+j)/6+.5)%1-.5)*2;tv=abs(((i-j)/6+.5)%1-.5)*2;h=min(tu,tv);hd=hand(a,y);top=.80-.16*hd;h=min(h,top)/top;fade=min(1,j/2,(rows[0][3] if 0 else k-j)/2)
                q=r-dp*(1-h)*fade;gg=(1-h)**.7*fade;ww=(h**4)*(.10+.62*hd)
            if flute and flute[0]<y<flute[1]:
                e=min(y-flute[0],flute[1]-y)/.004;e=min(1,e);e=math.sqrt(max(0,1-(1-e)**2));c=.5+.5*math.cos(a*flute[3]);s=max(0,c-.30)/.70;q-=flute[2]*e*s**1.0;ww=max(ww,.62*math.exp(-((c-.30)/.10)**2)*e)
            for da,dy,dd,ds in DENT:
                x=((a-da+math.pi)%(2*math.pi)-math.pi)*r;f=math.exp(-(x*x*.35+(y-dy)**2)/ds**2);q-=dd*f*(1 if r>.015 else 0);ww=max(ww,1.05*f if r>.015 else 0)
            V.append((q*math.cos(a),y,q*math.sin(a)));W.append(ww);G.append(gg)

    Y=np.array([q[0] for q in rows]);Rr=np.array([q[1] for q in rows]);G=np.array(G).reshape(len(rows),N)
    for j in range(len(rows)):
        nb=(abs(Y-Y[j])<.0016);G[j]=np.maximum(G[j],np.clip((Rr[nb].max()-Rr[j])/.0009,0,1)*(rows[j][3]<0)*.9)
    F=[];U=[];E=[]
    for j in range(len(rows)-1):
        for i in range(N):
            i2=(i+1)%N;f=[(j,i,i),(j,i2,i+1),(j+1,i2,i+1),(j+1,i,i)]
            if flip:f=f[::-1]
            F.append(tuple(q[0]*N+q[1] for q in f))
            for jj,_,ii in f:
                U.append((ii/N,(Y[jj]-V0)/VL))
                s=((ii/N-.045+.5)%1-.5)*2*math.pi*.0180;E.append((( .0125-Y[jj])/.040, s/.010))
    o=obj(name,V,F,m,{'wear':W,'groove':G.ravel()},U,uv2=E if knurl else None);return o
S_=lambda *p:fillet(p)

lathe('尾盖',S_((.1322,.0,0,0),(.1322,.0095,.0004,.1),(.1336,.0105,.0005,.4),(.1336,.0140,.0005,.3),(.1350,.0148,.0006,.75),(.1350,.0168,.0009,.9),(.1328,.0190,.0008,.85),(.1250,.0190,.0003,.6),(.1244,.0181,.0002,.0),(.1226,.0181,.0002,.0),(.1220,.0190,.0003,.6),(.1186,.0190,.0003,.6),(.1180,.0181,.0002,.0),(.1162,.0181,.0002,.0),(.1156,.0190,.0003,.6),(.1078,.0190,.0004,.75),(.1072,.0180,.0001,.0),(.1072,.0160,0,0)),ANOD,flip=True)
lathe('尾盖胶圈',S_((.1076,.0165,0,0),(.1076,.0181,.0004,0),(.1060,.0181,.0004,0),(.1060,.0165,0,0)),GASK,flip=True,N=96)

lathe('筒身',S_((.1065,.0160,0,0),(.1065,.0180,.0001,0),(.1060,.0191,.0004,.8),(.1030,.0191,.0003,.5),(.1024,.0186,.0002,.1),(.1016,.0186,.0002,.1),(.1010,.0192,.0002,.4),(.0250,.0192,.0002,.4),(.0244,.0184,.0002,.1),(.0232,.0184,.0002,.1),(.0222,.0191,.0004,.7),(.0190,.0191,.0004,.6),(.0168,.0179,.0010,.1),(-.0500,.0179,.0030,.05),(-.0720,.0236,.0040,.1),(-.0800,.0290,.0018,.85),(-.1118,.0290,.0005,.8),(-.1128,.0280,.0001,0),(-.1128,.0250,0,0)),ANOD,knurl=(.0252,.1008,.00042),flute=(-.1075,-.0835,.0016,14),flip=True,N=360)

lathe('灯头圈',S_((-.1130,.0250,0,0),(-.1130,.0280,.0001,0),(-.1140,.0291,.0005,.8),(-.1200,.0291,.0003,.35),(-.1205,.0286,.0002,0),(-.1215,.0286,.0002,0),(-.1220,.0291,.0003,.35),(-.1310,.0291,.0014,.95),(-.1342,.0274,.0010,1.05),(-.1342,.0262,.0005,.95),(-.1325,.0252,.0004,.4),(-.1290,.0252,.0002,0),(-.1290,.0240,0,0)),ANOD,flip=True)
lathe('镜片胶圈',S_((-.1290,.0256,0,0),(-.1303,.0256,.0002,0),(-.1303,.0243,.0004,0),(-.1284,.0240,0,0)),GASK,flip=True,N=96)
def disc(name,y,r,m,at={}):
    V=[(0,y,0)];F=[];K=12;n=96
    for k in range(1,K+1):V+=[(r*k/K*math.cos(6.2831853*i/n),y,r*k/K*math.sin(6.2831853*i/n)) for i in range(n)]
    F=[(0,1+i,1+(i+1)%n) for i in range(n)]+[(1+(k-1)*n+i,1+k*n+i,1+k*n+(i+1)%n,1+(k-1)*n+(i+1)%n) for k in range(1,K) for i in range(n)]
    return obj(name,V,F,m,at)
GY=-.1298;disc('镜片玻璃',GY,.0250,GLASS)

def spin(name,prof,m,cy,n=96):
    V=[(r*math.cos(6.2831853*i/n),cy+r*math.sin(6.2831853*i/n),z) for z,r,w in prof for i in range(n)];W=[w*(.6+.6*hand(6.283*i/n,z*9)) for z,r,w in prof for i in range(n)]
    F=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(prof)-1) for i in range(n)];Z=[p[0] for p in prof];G=[max(0,min(1,(max(q[0] for q in prof if abs(q[1]-r)<.0009)-z)/.0007)) for z,r,w in prof for i in range(n)]
    U=[(.25+V[k][0]/UL,(V[k][1]-V0)/VL) for f in F for k in f];return obj(name,V,F,m,{'wear':W,'groove':G},U)
BY=-.022
spin('按钮座',S_((.0120,.0092,0,0),(.0184,.0090,.0006,.9),(.0184,.0074,.0005,.8),(.0160,.0071,0,0)),ANOD,BY)
spin('按钮',S_((.0160,.0070,0,0),(.0181,.0069,.0007,.1),(.0190,.0052,.0006,.6),(.01885,.0045,.0002,.0),(.01885,.0041,.0002,.0),(.0194,.0036,.0003,.7),(.0192,.0029,.0002,.0),(.0192,.0025,.0002,.0),(.0197,.0020,.0003,.9),(.0198,.00001,0,.9)),RUB,BY)

f=.0042;y0=-.0935;V=[];F=[];GA=[];PA=[];n=128;rs=[.0036+(.0243-.0036)*(k/44)**.85 for k in range(45)]
for r in rs:
    y=y0-r*r/(4*f);d2=r*r+(y-(y0-f))**2
    for i in range(n):a=6.2831853*i/n;V.append((r*math.cos(a),y,r*math.sin(a)));GA.append(min(1.2,.05*(.006**2)/d2*6+.012));PA.append(0)
F+=[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(44) for i in range(n)]
def add(v,fc,g,p):
    b=len(V);V.extend(v);F.extend(tuple(b+i for i in q) for q in fc);GA.extend([g]*len(v));PA.extend([p]*len(v))
h=.00175;yl=y0-f;ct=[(-h,yl,-h),(h,yl,-h),(h,yl,h),(-h,yl,h)];add(ct,[(0,1,2,3)],80.,0)
add([(.0244*math.cos(6.2831853*i/n),GY+.0006,.0244*math.sin(6.2831853*i/n)) for i in range(n)],[tuple(range(n))],1.,1)
lens=obj('反光杯和灯珠',V,F,LENS,{'gain':GA,'pane':PA})
bm=bmesh.new();bm.from_mesh(lens.data)
for q in bm.faces:
    c=q.calc_center_median();n_=q.normal
    want=Vector((-c.x,0,-c.z)) if len(q.verts)==4 and Vector((c.x,0,c.z)).length>.0025 else Vector((0,-1,0))
    if n_.dot(want)<0:q.normal_flip()
bm.to_mesh(lens.data);bm.free();lens.visible_shadow=False
m_led,t=mat('torch_led_base');out(t,nn(t,'ShaderNodeBsdfPrincipled',{'Base Color':(.72,.71,.66,1),'Roughness':.4}).outputs[0])
V=[(.0052*math.cos(6.2831853*i/48),yl+.0008,.0052*math.sin(6.2831853*i/48)) for i in range(48)]+[(.0052*math.cos(6.2831853*i/48),y0+.002,.0052*math.sin(6.2831853*i/48)) for i in range(48)]
s=[.62 if k<48 else 1 for k in range(96)];V=[(v[0]*q,v[1],v[2]*q) for v,q in zip(V,s)];obj('灯珠座',V,[tuple(range(48))]+[(i,(i+1)%48,48+(i+1)%48,48+i) for i in range(48)],m_led)

def cap(V,F,c,nr,r,ca=1.0,squash=1.,el=None):
    """render script"""
    nr=Vector(nr).normalized();t=nr.cross(Vector((0,0,1)) if abs(nr.z)<.9 else Vector((1,0,0))).normalized();b=nr.cross(t);el=el or 1.;K,n=(6,18) if r>.0007 else (4,12) if r>.0004 else (3,8);S=r/math.sin(ca);b0=len(V);ph=R.uniform(0,9)
    for k in range(K+1):
        q=ca*(1-k/K);h=S*(math.cos(q)-math.cos(ca));rr=S*math.sin(q)
        if k==K:V.append(tuple(Vector(c)+nr*h*squash));break
        for i in range(n):
            a=6.2831853*i/n;j=1+(.09*math.sin(2*a+ph)+.06*math.sin(3*a+2*ph))*(1-k/K);s=math.sin(a)*el;s*=(1.25 if (b.z<0)==(s>0) and el>1 else 1);V.append(tuple(Vector(c)+nr*h*squash+t*rr*j*math.cos(a)+b*rr*j*s))
    for k in range(K-1):F+=[(b0+k*n+i,b0+k*n+(i+1)%n,b0+(k+1)*n+(i+1)%n,b0+(k+1)*n+i) for i in range(n)]
    F+=[(b0+(K-1)*n+i,b0+(K-1)*n+(i+1)%n,b0+K*n) for i in range(n)];F.append(tuple(b0+i for i in reversed(range(n))))
def scatter(n,pos,sizes,gap=1.06):
    done=[]
    for r in sorted((sizes() for _ in range(n)),reverse=True):
        for _ in range(12):
            p,q=pos()
            if p and all((Vector(p)-c).length>(r+s)*gap for c,s in done):done.append((Vector(p),r));yield p,q,r;break
V=[];F=[]
def onpane():
    a=R.uniform(0,6.283);r=.0238*math.sqrt(R.random());return (r*math.cos(a),GY-.00003,r*math.sin(a)),(0,-1,0)
for p,q,r in scatter(330,onpane,lambda:min(.0021,.00022+abs(R.gauss(0,.00045))+(R.random()<.09)*R.uniform(.0004,.0013))):cap(V,F,p,q,r,1.05 if r<.001 else .85,1.,1. if r<.0011 else 1.25)
obj('镜片水珠',V,F,WATER)
prof=lambda y:np.interp(y,[-.134,-.131,-.114,-.080,-.072,-.05,.0168,.022,.106,.134],[.0274,.0291,.0291,.029,.0236,.0179,.0179,.0192,.0192,.0185])
V=[];F=[]
def onbody():
    y=R.choice((R.uniform(-.130,-.112),R.uniform(-.082,-.050),R.uniform(-.05,.015),R.uniform(-.05,.015)));a=R.gauss(1.57,1.0);r=float(prof(y));e=1e-4;s=float((prof(y+e)-prof(y-e))/(2*e))
    if abs(y-BY)<.012 and math.sin(a)>.75:return None,None
    if -.1222<y<-.1198:return None,None
    n=Vector((math.cos(a),-s,math.sin(a)));return (r*math.cos(a)*.9985,y,r*math.sin(a)*.9985),n
for p,q,r in scatter(300,onbody,lambda:min(.0019,.00025+abs(R.gauss(0,.0006)))):cap(V,F,p,q,r,1.25)
obj('机身水珠',V,F,WATER)
print('T snow',flush=True)

bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1);IV=np.array([v.co[:] for v in bm.verts]);IF=np.array([[v.index for v in f.verts] for f in bm.faces]);bm.free();CV=[];RN=np.random.default_rng(SEED)
def crumb(p,r):CV.append(IV*RN.uniform((.7,.7,.6),(1.4,1.4,1.1))*r*RN.uniform(.8,1.2,(len(IV),1))+np.array(p))
def pile(fn,n,rmin,rmax):
    for _ in range(n):
        p=fn()
        if p:crumb(p,R.uniform(rmin,rmax))
def lip():
    a=-1.571+R.gauss(.18,.52);h=R.random()**1.6*.0050*max(0,1-((a+1.42)/1.15)**2)*(.65+.6*noise.noise((a*5,2,1)));r=.0250-h;return (r*math.cos(a),GY-.0004-R.random()*.0036*(1-h/.0062),r*math.sin(a)) if h>0 else None
def crown(y0,y1,a0,w,H,sd):
    def fn():
        y=R.uniform(y0,y1);a=R.gauss(a0,w);u=(y-y0)/(y1-y0);k=noise.noise((a*2.3+sd,y*95,sd));m=max(0,.45+1.3*k)*max(0,1-((a-a0)/(2.1*w))**2)*min(1,4*u,4*(1-u))
        if m<=.05:return None
        r=float(prof(y))+H*m*R.random()-.0002;return (r*math.cos(a),y,r*math.sin(a))
    return fn
pile(lip,2300,.00025,.0007);pile(crown(-.1335,-.112,1.75,.42,.0042,3.),2600,.0003,.0008);pile(crown(-.108,-.083,1.35,.40,.0030,7.),1500,.0003,.0008);pile(crown(-.080,-.052,1.7,.38,.0032,11.),1000,.0003,.0007);pile(crown(.023,.060,1.45,.30,.0022,5.),1100,.0003,.0007);pile(crown(.112,.134,1.8,.35,.0024,8.),600,.0003,.0007)
for _ in range(26):
    p,_n=onpane();s=R.uniform(.0003,.0009)
    for k in range(R.randint(2,7)):crumb((p[0]+R.gauss(0,s),p[1]-R.random()*s*.8,p[2]+R.gauss(0,s)),R.uniform(.0002,.0005))
me=D.meshes.new('雪');me.from_pydata(np.concatenate(CV).tolist(),[],(IF[None]+np.arange(len(CV))[:,None,None]*len(IV)).reshape(-1,3).tolist());tmp=D.objects.new('雪',me);SC.collection.objects.link(tmp)
md=tmp.modifiers.new('r','REMESH');md.mode='VOXEL';md.voxel_size=.00032;md.use_smooth_shade=True;sm=tmp.modifiers.new('s','SMOOTH');sm.factor=.4;sm.iterations=2;de=tmp.modifiers.new('d','DECIMATE');de.ratio=.32
e=tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();V=[tuple(v.co) for v in e.vertices];F=[tuple(p.vertices) for p in e.polygons];D.objects.remove(tmp);obj('雪',V,F,SNOW)

for o in ROOT.children:print('PART',o.name,len(o.data.polygons))
P=[o.matrix_world@Vector(c) for o in ROOT.children for c in o.bound_box];print('SIZE',[round(max(p[i] for p in P)-min(p[i] for p in P),4) for i in range(3)],'faces',sum(len(o.data.polygons) for o in ROOT.children))
for i in D.images:i.pack() if not i.packed_file else None
D.orphans_purge(do_recursive=True);O_=os.path.join(HERE,'..',NAME+'.blend');bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(O_),compress=True);print('MB',os.path.getsize(O_)/1e6)
import shutil;shutil.rmtree(TMP)
