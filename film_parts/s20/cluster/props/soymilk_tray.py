"""render script"""
import sys,os,math
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); FONTS=os.path.join(HERE,'..','fonts')
SEAM=math.radians(-28)
SW,SH,TOP=85.,125.,15.

def paint(out):
    from PIL import Image,ImageDraw,ImageFont,ImageFilter
    from scipy.ndimage import gaussian_filter as gf, zoom
    R=np.random.default_rng(26)
    F=lambda n,s:ImageFont.truetype(os.path.join(FONTS,n),int(s))
    def fbm(h,w,base,oct=5,p=.55,seed=0):
        r=np.random.default_rng(seed); s=np.zeros((h,w),'f4'); a=1
        for i in range(oct):
            n=base*2**i; gh,gw=max(2,int(h/w*n))+3,n+3
            s+=a*zoom(r.normal(size=(gh,gw)).astype('f4'),(h/(gh-3)+.01,w/(gw-3)+.01),order=3)[:h,:w]; a*=p
        return (s-s.min())/(s.max()-s.min())
    def save(a,n,q=90): Image.fromarray((np.clip(a,0,1)*255).astype('uint8')).save(os.path.join(out,n),quality=q,subsampling=0)
    def centred(d,xy,t,f,fill,sp=0):
        ws=[d.textlength(c,font=f)+sp for c in t]; x=xy[0]-(sum(ws)-sp)/2
        for c,w in zip(t,ws): d.text((x,xy[1]),c,font=f,fill=fill,anchor='lm'); x+=w

    W,H=4096,1760; k=W/214.; z=lambda mm:H-mm*k
    yy,xx=np.mgrid[0:H,0:W].astype('f4'); mmx=xx/k; mmz=(H-yy)/k
    paper=np.ones((H,W,3),'f4')*np.array([.945,.94,.925])
    T=2*np.pi*mmx/214
    hal=(np.sin((mmx*.94+mmz*.34)*2*np.pi*3.1)*np.sin((-mmx*.34+mmz*.94)*2*np.pi*3.1)+1)/2
    def ink(img,mask,col): return img*(1-mask[...,None]*(1-np.array(col)))
    e=lambda v:np.clip(v*k/1.6+.5,0,1)
    y1=21+5.0*np.sin(T*1+.6)+2.2*np.sin(T*3+2); y2=28+6.5*np.sin(T*1+1.5)+2*np.sin(T*2+.5); y3=34+5.5*np.sin(T*1+2.3)+2.4*np.sin(T*3)
    sh=(-.10,.07)
    m1=e(np.minimum(mmz-(y1-6-3*np.sin(T+1)),y1-mmz)); m2=e(np.minimum(mmz-y1-.55,y2-mmz)); ton=np.clip((y2-mmz)/(y2-y1+.01),0,1)
    m2=m2*np.clip((ton*1.15-hal)*4+.5,0,1)
    m3=e(.32-abs(mmz-y3))
    c=paper.copy(); c=ink(c,np.roll(m2,(2,-3),(0,1)),(.35,.62,.80)); c=ink(c,m1,(.075,.20,.40)); c=ink(c,np.roll(m3,(-1,2),(0,1)),(.80,.22,.13))
    lay=Image.new('L',(W,H),0); d=ImageDraw.Draw(lay)
    fx=(-90-math.degrees(SEAM))%360/360*W-13*k
    for cx in (fx-W*.02,(fx+W*.5)%W):
        t='小心烫口'; centred(d,(cx+20.5*k,z(58)),t,F('NotoSansSC-Bold.otf',5.4*k),255,1.1*k); centred(d,(cx+20.5*k,z(52.6)),'CAUTION · HOT',F('NotoSansSC-Regular.otf',2.9*k),255,.5*k)
        for j in range(3):
            q=[(cx+(-3.0+j*2.7+.85*math.sin(a*2*math.pi))*k,z(51.5+9*a)) for a in np.linspace(0,1,60)]
            for a,(px,py) in enumerate(q): r=(.20+.34*math.sin(math.pi*a/59))*k; d.ellipse((px-r,py-r,px+r,py+r),fill=255)
        centred(d,(cx+4*k,z(6.2)),'240 mL  ·  PAPER / PE  ·  C 0417',F('NotoSansSC-Regular.otf',1.75*k),255,.12*k)
    tx=np.asarray(lay,'f4')/255; c=ink(c,tx,(.075,.20,.40))
    inkm=np.clip(m1+m2+tx,0,1); sp=fbm(H,W,700,2,.6,4); c=c*(1-inkm[...,None])+ (c+ (np.clip((sp-.70)*9,0,1)[...,None])*.35)*inkm[...,None]
    c*=1-.035*fbm(H,W,9,6,.6,5)[...,None]; c*=1-.02*(fbm(H,W,900,2,.7,6)[...,None])
    tide=fbm(H,W,14,5,.55,7)*4; damp=np.clip((2.2+tide-mmz)*1.1,0,1); edge=np.exp(-((mmz-2.2-tide)/.35)**2)
    c*=1-damp[...,None]*np.array([.10,.13,.19])-edge[...,None]*np.array([.05,.08,.14])
    save(c,'cup_print.jpg',91)

    k=32; W,H=int(SW*k),int(SH*k); yy,xx=np.mgrid[0:H,0:W].astype('f4'); mx,my=xx/k,yy/k
    top=np.array([.93,.79,.47]); bot=np.array([.97,.92,.78]); g=np.clip(my/80,0,1)[...,None]; c=(top*(1-g)+bot*g).astype('f4')
    ray=.5+.5*np.sin(np.arctan2(my-92,mx-42)*36); rr=np.hypot(mx-42,my-92); c*=1+(.045*np.clip((ray-.5)*6+.5,0,1)*np.exp(-((rr-46)/32)**2))[...,None]

    zb=np.full((H,W),-1e3,'f4'); N=np.zeros((H,W,3),'f4'); alb=np.zeros((H,W,3),'f4')
    beans=[]
    for i in range(330):
        x=R.uniform(-3,88); d0=abs(x-42)/45; y=R.uniform(92+3*math.sin(x*.21)+(1-d0)*7,121); beans.append((x,y,R.uniform(0,3)+(y-90)*.06))
    for (x,y,h) in beans:
        a,b=R.uniform(3.6,4.4),R.uniform(3.0,3.5); th=R.uniform(0,6.28); s=5; x0,x1,y0,y1_=[int(v) for v in(max(0,(x-s)*k),min(W,(x+s)*k),max(0,(y-s)*k),min(H,(y+s)*k))]
        if x1<=x0 or y1_<=y0: continue
        X=mx[y0:y1_,x0:x1]-x; Y=my[y0:y1_,x0:x1]-y; u=X*math.cos(th)+Y*math.sin(th); v=-X*math.sin(th)+Y*math.cos(th); q=1-(u/a)**2-(v/b)**2; m=q>0; zz=np.sqrt(np.clip(q,0,1)); Z=h+b*zz
        m&=Z>zb[y0:y1_,x0:x1]; nu,nv=u/a,v/b*a/b; n=np.stack([nu*math.cos(th)-nv*math.sin(th),nu*math.sin(th)+nv*math.cos(th),zz],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-6
        zb[y0:y1_,x0:x1][m]=Z[m]; N[y0:y1_,x0:x1][m]=n[m]; col=np.array([.86,.66,.33])*R.uniform(.86,1.1)+R.normal(0,.015,3); al=np.ones(X.shape+(3,))*col
        hu=R.uniform(-.4,.4)*a; hil=np.exp(-(((u-hu)/.95)**2+((v-b*.45)/.26)**2)**2)[...,None]; al=al*(1-hil*.55)+hil*.55*np.array([.45,.28,.13]); alb[y0:y1_,x0:x1][m]=al[m]
    hit=zb>-900; zf=np.where(hit,zb,-3); occ=np.clip((gf(zf,.9*k)-zf)*.34,0,.8); L=np.array([-.45,-.62,.64]); lam=np.clip(N@L,0,1); hv=np.clip(N@(np.array([-.23,-.32,.92])/1.0),0,1)**60
    b=alb*(.34+.80*lam[...,None])*(1-occ[...,None])+hv[...,None]*.38; sh=gf(hit.astype('f4'),1.4*k); c*=1-.35*np.clip(np.roll(sh,(int(.5*k),int(.5*k)),(0,1)),0,1)[...,None]*(1-hit[...,None]); c=np.where(hit[...,None],b,c)

    cx,cy=42.5,82; e1=((mx-cx)/22.5)**2+((my-cy)/8.2)**2; e2=((mx-cx)/21.2)**2+((my-cy-.2)/7.2)**2; aa=lambda v:np.clip(v*60+.5,0,1)[...,None]
    body=aa(1-(np.abs(mx-cx)/(22.5-np.clip(my-cy,0,19)**2*.040))**2)*((my>cy)&(my<cy+17.5))[...,None]; sidel=np.clip(.62+.38*np.cos((mx-cx+9)/15),.3,1)[...,None]
    c=c*(1-body)+body*np.array([.93,.94,.95])*sidel; ln=aa(.03*(1-((my-cy-3.0-8.2*np.sqrt(np.clip(1-((mx-cx)/22.5)**2,0,1)))/.45)**2))*body; c=c*(1-ln*.75)+ln*.75*np.array([.16,.32,.50])
    r=aa(1-e1); c=c*(1-r)+r*np.array([.97,.97,.965]); mlk=aa(1-e2); lg=(.93+.06*np.clip(-(mx-cx)/22+(cy-my)/8,-1,1))[...,None]; c=c*(1-mlk)+mlk*np.array([1.,.965,.86])*lg
    img=Image.fromarray((np.clip(c,0,1)*255).astype('uint8')); K=Image.new('L',(W,H),0); d=ImageDraw.Draw(K); RED=Image.new('L',(W,H),0); dr=ImageDraw.Draw(RED); GR=Image.new('L',(W,H),0); dg=ImageDraw.Draw(GR); WH=Image.new('L',(W,H),0); dw=ImageDraw.Draw(WH)
    B,Rg='NotoSansSC-Bold.otf','NotoSansSC-Regular.otf'
    centred(d,(42.5*k,33.5*k),'永和豆浆',F('NotoSerifSC-Bold.otf',16.8*k),255,.7*k)
    dg.rounded_rectangle((21*k,46.4*k,64*k,53.2*k),3.4*k,fill=255); centred(dw,(42.5*k,49.7*k),'原味豆浆粉',F(B,4.5*k),255,1.3*k)
    centred(d,(42.5*k,57.4*k),'SOYBEAN MILK POWDER',F(Rg,2.7*k),255,.42*k); centred(d,(42.5*k,63.2*k),'热水一冲 · 早餐就好',F('LXGWWenKaiTC-Regular.ttf',3.9*k),255,.5*k)
    centred(dr,(42.5*k,20.6*k),'非转基因黄豆',F(B,2.7*k),255,.6*k); dr.line((14*k,20.6*k,30*k,20.6*k),fill=255,width=int(.22*k)); dr.line((55*k,20.6*k,71*k,20.6*k),fill=255,width=int(.22*k))
    d.text((79*k,71*k),'净含量：30克',font=F(Rg,2.5*k),fill=255,anchor='rm'); d.text((6*k,71*k),'图片仅供参考',font=F(Rg,1.7*k),fill=255,anchor='lm')
    def comp(img,m,col,s): return Image.composite(Image.new('RGB',img.size,col),img,Image.fromarray(np.roll(np.asarray(m),s,(0,1))))
    img=comp(img,GR,(62,104,52),(4,-5)); img=comp(img,WH,(250,247,236),(0,0)); img=comp(img,RED,(176,46,30),(-3,4)); img=comp(img,K,(58,32,18),(0,0))
    c=np.asarray(img,'f4')/255; c*=(1-.022*((np.sin(mx*2*np.pi*6.9+my*2.2)*np.sin(my*2*np.pi*6.9-mx*2.2))[...,None]))
    c*=1-.03*fbm(H,W,7,5,.6,9)[...,None]

    rub=fbm(H,W,20,4,.6,11); cr=np.exp(-((rub-.5)/.0045)**2)*np.clip((fbm(H,W,6,3,.5,12)-.52)*6,0,1)*np.clip((fbm(H,W,900,1,.5,13)-.35)*4,0,1); c=c*(1-.75*cr[...,None])+.75*cr[...,None]*np.array([.93,.93,.92])
    save(c,'sachet_front.jpg',88)

    n=2400; k=n/120; yy,xx=np.mgrid[0:n,0:n].astype('f4'); X,Y=xx/k,(n-yy)/k; E=np.zeros((n,n),'f4')
    def dot(px,py,r): return np.clip(1-((px)**2+(py)**2)/r**2,0,1)
    lat=dot((X+.7)%1.4-.7,(Y+.7)%1.4-.7,.42)
    dist=np.minimum(np.minimum(X,120-X),np.minimum(Y,120-Y))
    E+=lat*((dist>4.2)&(dist<9.8)); E+=.9*np.clip(1-abs(dist-12.6)/.35,0,1)*(np.sin((X+Y)*2*np.pi/1.7)>-.2)
    E+=.8*np.clip(1-abs(dist-2.6)/.3,0,1)*(np.sin((X-Y)*2*np.pi/1.7)>-.2)
    wn=fbm(n,n,7,6,.55,21); wf=fbm(n,n,90,3,.6,22)
    def blob(cx,cy,rx,ry,a,amp): u=(X-cx)*math.cos(a)+(Y-cy)*math.sin(a); v=-(X-cx)*math.sin(a)+(Y-cy)*math.cos(a); return 1-np.hypot(u/rx,v/ry)+amp*(wn-.5)+.10*(wf-.5)
    s1=blob(83,72,17,12,.5,1.0); s2=blob(58,90,5.5,5,0,.7); s3=blob(101,86,3.2,3,0,.6); s=np.maximum(np.maximum(s1,s2),s3); st=np.clip(s*9,0,1); ed=np.exp(-((s-.045)/.05)**2)
    save(np.stack([gf(E,.8),st,ed],-1),'napkin_masks.jpg',90)
    print('painted',os.listdir(out))

if '--paint' in sys.argv: paint(sys.argv[sys.argv.index('--paint')+1]); sys.exit()

import bpy,subprocess,tempfile
from mathutils import noise as mn, Vector, Matrix
from mathutils.bvhtree import BVHTree
NAME='soymilk_tray'; R=np.random.default_rng(1619)
bpy.ops.wm.read_factory_settings(use_empty=True); D=bpy.data; sc=bpy.context.scene; sc.frame_start,sc.frame_end=1,540; sc.render.fps=30
col=D.collections.new(NAME); sc.collection.children.link(col); stage=D.collections.new('_test_stage'); sc.collection.children.link(stage)
tex=os.environ.get('SOY_TEX') or tempfile.mkdtemp()
if not os.path.exists(tex+'/napkin_masks.jpg'): os.makedirs(tex,exist_ok=True); subprocess.run(['python3',os.path.abspath(__file__),'--paint',tex],check=True)
IMG={}
def img(n,data=False):
    if n not in IMG: i=D.images.load(f'{tex}/{n}'); i.pack(); i.filepath=''; i.name='soy_'+n.split('.')[0]; IMG[n]=i; i.colorspace_settings.name='Non-Color' if data else 'sRGB'
    return IMG[n]
def smooth(a,b,x): t=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return t*t*(3-2*t)
def wob(a,seed,n=5,amp=1.):
    r=np.random.default_rng(seed); return amp*sum(r.normal()/(i+1)*np.cos((i+1)*a+r.uniform(0,6.28)) for i in range(n))
def pn(x,y,z=0.): x,y=np.broadcast_arrays(np.asarray(x,float),np.asarray(y,float)); return np.array([mn.noise((a,b,z)) for a,b in zip(x.ravel(),y.ravel())]).reshape(x.shape)

import time; T0=time.time()
def lap_t(n): print('T',n,round(time.time()-T0),flush=True)

def empty(n,loc=(0,0,0),rot=0,parent=None,size=.03):
    o=D.objects.new(n,None); col.objects.link(o); o.empty_display_size=size; o.location=loc; o.rotation_euler=(0,0,rot); o.parent=parent; return o
ctrl=empty('soymilk_tray_ctrl',size=.06); ctrl.empty_display_type='CIRCLE'
P0=dict(time=(0.,0,1e5,'seconds; keyed linearly, drives all motion'),steam=(1.,0,4,'steam density'),steam_light=(1.,0,8,'steam brightness'),steam_drift=(0.,-1,1,'steam leans to screen right (+) or left (-)'),tremble=(1.,0,6,'engine tremble of the liquid; 1 = 0.1 mm'),slosh_x=(0.,-12,12,'liquid tilt about X, degrees'),slosh_y=(0.,-12,12,'liquid tilt about Y, degrees'),swirl=(4.,-60,60,'slow swirl, degrees per second'))
for k_,(v,a,b,d) in P0.items(): ctrl[k_]=v; ctrl.id_properties_ui(k_).update(min=a,max=b,soft_min=a,soft_max=b,description=d)
for f,v in((1,0.),(541,18.)): ctrl['time']=v; ctrl.keyframe_insert('["time"]',frame=f)
for fc in ctrl.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
    fc.extrapolation='LINEAR'
    for q in fc.keyframe_points: q.interpolation='LINEAR'
def drive(sock,expr):
    fc=sock.driver_add('default_value'); dr=fc.driver; dr.type='SCRIPTED'
    for k_ in P0:
        if k_ in expr.replace('steam_light','SL').replace('steam_drift','SD') or (k_ in('steam_light','steam_drift') and k_ in expr):
            v=dr.variables.new(); v.name=k_; v.targets[0].id=ctrl; v.targets[0].data_path=f'["{k_}"]'
    dr.expression=expr

class NT:
    def __init__(s,nt): s.t=nt; s.N=nt.nodes; s.L=nt.links
    def put(s,n,i,v):
        if v is None: return
        k=n.inputs[i]
        if hasattr(v,'is_output'): s.L.new(v,k)
        elif hasattr(v,'outputs'): s.L.new(v.outputs[0],k)
        else: k.default_value=v if not(k.type=='RGBA' and len(v)==3) else (*v,1)
    def n(s,t,_o=None,_i=(),**kw):
        n=s.N.new(t)
        for a,v in kw.items(): setattr(n,a,v)
        for i,v in(_i.items() if isinstance(_i,dict) else enumerate(_i)): s.put(n,i,v)
        return n if _o is None else n.outputs[_o]
    def m(s,op,a,b=None,c=None,clamp=False): return s.n('ShaderNodeMath',0,(a,b,c),operation=op,use_clamp=clamp)
    def add(s,a,b): return s.m('ADD',a,b)
    def mul(s,a,b): return s.m('MULTIPLY',a,b)
    def sub(s,a,b): return s.m('SUBTRACT',a,b)
    def mr(s,x,a,b,c=0.,d=1.,it='SMOOTHSTEP'): return s.n('ShaderNodeMapRange',0,(x,a,b,c,d),interpolation_type=it)
    def vm(s,op,a,b=None): return s.n('ShaderNodeVectorMath',0,(a,b),operation=op)
    def xyz(s,x,y,z): return s.n('ShaderNodeCombineXYZ',0,(x,y,z))
    def sep(s,v): return s.n('ShaderNodeSeparateXYZ',None,(v,)).outputs
    def noise(s,v,scale=1.,det=2.,rough=.5,dist=0.,w=None,out=0): return s.n('ShaderNodeTexNoise',out,{'Vector':v,'W':w,'Scale':scale,'Detail':det,'Roughness':rough,'Distortion':dist},noise_dimensions='4D' if w is not None else '3D')
    def sn(s,v,**k): return s.mul(s.sub(s.noise(v,**k),.5),2.3)
    def mix(s,f,a,b): n=s.n('ShaderNodeMix',data_type='RGBA'); s.put(n,0,f); s.put(n,6,a); s.put(n,7,b); return n.outputs[2]
    def bump(s,h,dist,st=1.,nrm=None): return s.n('ShaderNodeBump',0,{'Strength':st,'Distance':dist,'Height':h,'Normal':nrm})
    def attr(s,n,o='Vector'): return s.n('ShaderNodeAttribute',o,attribute_name=n)
    def val(s,expr): n=s.n('ShaderNodeValue'); drive(n.outputs[0],expr); return n.outputs[0]
def mat(n):
    m=D.materials.new('soy_'+n+'_LOOK'); m.use_nodes=True; m.node_tree.nodes.clear(); t=NT(m.node_tree); return m,t
def prin(t,**kw):
    b=t.n('ShaderNodeBsdfPrincipled')
    for k_,v in kw.items(): t.put(b,k_.replace('_',' '),v)
    return b
def out(t,s): t.n('ShaderNodeOutputMaterial',None,(s,))
def mesh(n,V,F,mats,parent=None,uv=None,smoothed=True,attrs=None,mi=None,c=None):
    me=D.meshes.new(n); V=np.asarray(V,'f4')*.001; F=np.asarray(F); me.vertices.add(len(V)); me.vertices.foreach_set('co',V.ravel()); k_=F.shape[1]
    me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.ravel().astype('i4')); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,F.size,k_).astype('i4'))
    if uv is not None: l=me.uv_layers.new(name='UVMap'); u=np.asarray(uv,'f4'); l.data.foreach_set('uv',(u[F.ravel()] if len(u)==len(V) else u).ravel())
    if mi is not None: me.polygons.foreach_set('material_index',np.asarray(mi).astype('i4'))
    me.update(calc_edges=True); me.validate()
    for k_,a in(attrs or {}).items():
        a=np.asarray(a,'f4'); t='FLOAT' if a.ndim==1 else 'FLOAT_VECTOR'; q=me.attributes.new(k_,t,'POINT'); q.data.foreach_set('value' if a.ndim==1 else 'vector',a.ravel())
    if smoothed: me.shade_smooth()
    o=D.objects.new(n,me); (c or col).objects.link(o); o.parent=parent
    for m in mats: me.materials.append(m)
    return o
def grid(nu,nv,wrap=False,off=0):
    i,j=np.meshgrid(np.arange(nu if wrap else nu-1),np.arange(nv-1)); i2=(i+1)%nu; return np.stack([j*nu+i,j*nu+i2,(j+1)*nu+i2,(j+1)*nu+i],-1).reshape(-1,4)+off

cup=empty('soy_cup_root',(.012,.032,0),0,ctrl)
CH,RB,RT,TH,LIQ=92.,28.,38.4,.36,79.5
def bend(a,z):
    up=smooth(8,80,z); q=-.55*np.cos(2*(a-.5))*up*(z/92)
    for(a0,z0,sa,sz,dp) in((math.radians(200),62,.30,13,.75),(math.radians(-8),58,.26,11,.60),(math.radians(-62),71,.10,5,-.10)):
        da=np.angle(np.exp(1j*(a-a0))); q=q-dp*np.exp(-(da/sa)**2-((z-z0)/sz)**2)
    return q+wob(a,5,6,.035)*up+.03*np.sin(z*.23+3*a)
def lap(a,side):
    d_=np.angle(np.exp(1j*(a-SEAM)))*34
    if side>0: return TH*np.where(d_>0,0,smooth(-13,-6.5,d_))*np.where(d_>-.05,np.clip(-d_/.05,0,1),1)
    return TH*np.where(d_<-7,0,1-smooth(-.5,6,d_))*np.clip((d_+7)/.05,0,1)
def wall(a,z,side): z=np.asarray(z,float); return RB+(RT-RB)*z/CH+bend(a,z)+(lap(a,1)*(1-.45*smooth(86,92,z)) if side>0 else -TH-lap(a,-1))
an=np.unique(np.concatenate([np.linspace(0,2*np.pi,400,endpoint=False)]+[(s0+np.concatenate([np.linspace(-.004,.004,9),np.linspace(-.25,.25,40)]))%(2*np.pi) for s0 in(SEAM,SEAM-7/34)])); na=len(an)
prof=[]
rows=[]; vz=[]; mid=[]
rr=1.4; zc=CH-rr
def wallrim(a,z):
    q=wall(a,z,1); lo=zc-rr*.75; up_=q+rr-.42+np.sqrt(np.clip(rr*rr-(z-zc)**2,0,None)); w_=float(smooth(lo-2.6,lo,z)); return q+(up_-q)*w_
def ring(r,z,m,v): rows.append(np.stack([r*np.cos(an),r*np.sin(an),np.broadcast_to(z,an.shape)],-1)); mid.append(m); vz.append(v)
gap=.08+.05*wob(an,8,4)
ring(wall(an,7,-1)-.30,7.0+0*an,1,0);
for z_ in(6.,4.,2.,.8): ring(wall(an,z_,1)-.95,z_+0*an,1,0)
ring(wall(an,.3,1)-.75,np.clip(gap,0,.3)*.5+.06,1,0); ring(wall(an,.1,1)-.35,np.clip(gap,0,.3)*.5+0*an,1,0);
for z_ in np.concatenate([[.18,.5],np.linspace(1,7,16),np.linspace(8,zc-1.2,74)]): ring(wall(an,z_,1)-(.18 if z_<.3 else 0),z_+np.clip(gap,0,.3)*max(0,1-z_/3)*.5,0,z_)
kink=.28*np.exp(-(np.angle(np.exp(1j*(an-math.radians(-118))))/.045)**2)
rl=rr*(1+.05*wob(an,9,7)+.0*an)+.16*(lap(an,1)/TH)-kink
for i,f in enumerate(np.linspace(-150,205,30)):
    f=math.radians(f); rc=wall(an,zc,1)+rr-.42; ring(rc+rl*np.cos(f),zc+rl*np.sin(f)+.05*wob(an,10,4),2,CH)
rows_in=np.concatenate([np.linspace(zc-1.0,LIQ-6,18),np.linspace(LIQ-10,9,14)])
for z_ in rows_in: ring(wall(an,z_,-1),z_+0*an,3,z_)
ring(wall(an,8,-1)*.985,8+0*an,3,0)
nr=len(rows); V=np.concatenate(rows); F=grid(na,nr,True)
u=((an-SEAM)%(2*np.pi))/(2*np.pi); UV=np.stack([np.tile(u,nr),np.repeat(np.array(vz)/CH,na)],-1)
order=np.argsort(u)
Fu=UV[F.ravel()].reshape(-1,4,2).copy(); wrap_=(Fu[...,0].max(1)-Fu[...,0].min(1))>.5; Fu[wrap_,:,0]=np.where(Fu[wrap_,:,0]<.5,Fu[wrap_,:,0]+1,Fu[wrap_,:,0])
mi=np.repeat(np.array(mid)[:-1],na)

def cup_mats():
    ms=[]
    for k_ in('cup_print','cup_foot','cup_rim','cup_inside'):
        m,t=mat(k_); tc=t.n('ShaderNodeTexCoord'); o=tc.outputs['Object']; mm=t.vm('SCALE',o); mm.node.inputs['Scale'].default_value=1000
        fib=t.noise(t.vm('MULTIPLY',mm,(1,1,.35)),scale=3.2,det=4,rough=.65); lum=t.noise(mm,scale=.16,det=4,rough=.6); smear=t.noise(t.vm('MULTIPLY',mm,(1,1,.4)),scale=.11,det=5,rough=.62,dist=1.2)
        if k_=='cup_print': base=t.n('ShaderNodeTexImage',0,(t.n('ShaderNodeUVMap',uv_map='UVMap').outputs[0],),image=img('cup_print.jpg'),extension='REPEAT')
        elif k_=='cup_inside':
            z=t.sep(mm)[2]; lvl=t.add(LIQ+1.0,t.mul(t.sn(t.vm('MULTIPLY',mm,(1,1,0)),scale=.13,det=5,rough=.6),2.6)); film=t.mr(z,t.sub(lvl,.0),t.add(lvl,.5),1,0); edge=t.mr(t.m('ABSOLUTE',t.sub(z,lvl)),0.,.45,1,0)
            base=t.mix(t.mul(film,.75),(.86,.855,.83,1),(.86,.77,.58,1)); base=t.mix(t.mul(edge,.55),base,(.72,.58,.36,1))
        else: base=t.mix(lum,(.90,.89,.865,1),(.84,.82,.785,1))
        hand=t.mr(smear,.56,.74); base=t.mix(t.mul(hand,.10),base,(.42,.34,.24,1))
        ro=t.add({'cup_print':.40,'cup_inside':.20}.get(k_,.55),t.mul(t.sub(smear,.5),.42))
        h=t.add(t.mul(fib,.010),t.mul(lum,.05))
        if k_=='cup_print': uv=t.sep(t.n('ShaderNodeUVMap',uv_map='UVMap').outputs[0]); h=t.add(h,t.mul(t.mul(t.m('SINE',t.mul(uv[0],2*math.pi*150)),t.mr(uv[1],.072,.062)),.045))
        ln=t.bump(h,.001,.55)
        b=prin(t,Base_Color=base,Roughness=ro,IOR=1.46,Specular_IOR_Level=.42 if k_=='cup_print' else .5,Normal=ln,Subsurface_Weight=.35,Subsurface_Radius=(1,.8,.6),Subsurface_Scale=.0006)

        tr=t.n('ShaderNodeBsdfTranslucent',0,(t.mix(.5,base,(1,.86,.66,1)),)); s=t.n('ShaderNodeMixShader',0,(.16 if k_!='cup_foot' else .02,b.outputs[0],tr)); out(t,s); ms.append(m)
    return ms
cupo=mesh('soy_cup_body',V,F,cup_mats(),cup,uv=Fu.reshape(-1,2),mi=mi)
base_r=wall(an,7.0,-1)-.02; nb=14; Vb=np.concatenate([np.stack([base_r*f*np.cos(an),base_r*f*np.sin(an),7.6+.5*(1-f*f)+0*an],-1) for f in np.linspace(1,.0,nb)]); mesh('soy_cup_base',Vb,grid(na,nb,True),[D.materials['soy_cup_foot_LOOK']],cup)

lap_t('LIQUID')

def ride_group():
    g=D.node_groups.new('soy_liquid_motion','GeometryNodeTree')
    for io in('INPUT','OUTPUT'): g.interface.new_socket('Geometry',in_out=io,socket_type='NodeSocketGeometry')
    t=NT(g); gi=t.n('NodeGroupInput'); go=t.n('NodeGroupOutput'); T=t.val('time'); sw=t.val('radians(swirl)*time')
    A=t.n('GeometryNodeInputNamedAttribute',0,('anchor',),data_type='FLOAT_VECTOR'); S=t.n('GeometryNodeInputNamedAttribute',0,('spin',),data_type='FLOAT'); pos=t.n('GeometryNodeInputPosition',0)
    ang=t.mul(sw,S); rot=lambda v,a:t.n('ShaderNodeVectorRotate',0,{'Vector':v,'Angle':a},rotation_type='Z_AXIS'); A2=rot(A,ang); P2=rot(pos,ang); x,y,_=t.sep(A2); r=t.m('SQRT',t.add(t.mul(x,x),t.mul(y,y)))
    def wave(lam,hz,ph): kr=t.mul(r,2*math.pi/lam); return t.m('DIVIDE',t.mul(t.m('COSINE',kr),t.m('SINE',t.add(t.mul(T,2*math.pi*hz),ph))),t.m('SQRT',t.add(1.,t.mul(kr,.6))))
    gust=t.mr(t.noise((0.,0.,0.),scale=1.,det=2.,w=t.mul(T,.55)),.30,.70,.35,1.25)
    n4=t.sn(A2,scale=.135,det=2.,w=t.mul(T,2.6)); n5=t.sn(A2,scale=.30,det=1.,w=t.add(t.mul(T,4.1),30.))
    h=t.add(t.add(t.mul(wave(9.5,4.35,0.),.085),t.mul(wave(5.6,7.3,1.),.040)),t.add(t.mul(n4,.075),t.mul(n5,.022)))
    h=t.mul(t.mul(h,gust),t.mul(t.val('tremble'),.001))
    tilt=t.add(t.mul(y,t.val('tan(radians(slosh_x))*.001')),t.mul(x,t.val('-tan(radians(slosh_y))*.001'))); h=t.add(h,tilt)
    sp=t.n('GeometryNodeSetPosition',None,{'Geometry':gi.outputs[0],'Position':P2,'Offset':t.xyz(0.,0.,h)})
    st=t.n('GeometryNodeStoreNamedAttribute',None,data_type='FLOAT_VECTOR',domain='POINT'); t.put(st,'Geometry',sp.outputs[0]); t.put(st,'Name','swirlco'); t.put(st,'Value',rot(A,t.mul(sw,-1.)))
    t.L.new(st.outputs[0],go.inputs[0]); return g
RIDE=ride_group()
def ride(o): m=o.modifiers.new('liquid_motion','NODES'); m.node_group=RIDE; return o
nl,ns=120,384; al=np.linspace(0,2*np.pi,ns,endpoint=False); Rw=wall(al,LIQ,-1); s_=np.linspace(0,1,nl)**.8; Vl=[];
for q in s_: r=np.maximum(q*(Rw+.06),.002); Vl.append(np.stack([r*np.cos(al),r*np.sin(al),LIQ+1.35*np.exp(-(Rw-r)/1.25)],-1))
Vl=np.concatenate(Vl); rad=np.hypot(Vl[:,0],Vl[:,1]); ed_=np.repeat(s_,ns)
m,t=mat('milk'); sc_=t.attr('swirlco'); W_=t.val('time'); r=t.vm('LENGTH',sc_).node.outputs['Value']
twist=t.n('ShaderNodeVectorRotate',0,{'Vector':sc_,'Angle':t.m('MULTIPLY',t.m('LOGARITHM',t.add(r,4.),2.718),2.1)},rotation_type='Z_AXIS')
marb=t.noise(t.n('ShaderNodeVectorMath',0,(t.vm('MULTIPLY',twist,(1.,1.,0.)),t.xyz(0.,0.,t.mul(W_,.05))),operation='ADD'),scale=.075,det=5.,rough=.55,dist=.9)
skn=t.noise(sc_,scale=.035,det=4.,rough=.5,dist=.4); skin=t.mr(t.add(skn,t.mr(r,20.,37.,0.,.10)),.535,.56); lip=t.mr(t.m('ABSOLUTE',t.sub(t.add(skn,t.mr(r,20.,37.,0.,.10)),.548)),0.,.012,1.,0.)
wr=t.noise(t.vm('MULTIPLY',twist,(1.,.28,1.)),scale=.42,det=3.,rough=.55,dist=1.4); wrk=t.m('POWER',t.m('SUBTRACT',1.,t.m('ABSOLUTE',t.mul(t.sub(wr,.5),5.)),clamp=True),2.)
rn=t.sn(sc_,scale=.09,det=3.); wd=t.attr('walld','Fac'); mf=t.mr(t.add(wd,t.mul(rn,2.2)),2.9,1.7); raft=t.mr(t.sub(t.noise(twist,scale=.055,det=5.,rough=.62,dist=.5),t.mr(r,4.,22.,.05,0.)),.60,.66); foam=t.m('MAXIMUM',mf,t.mul(raft,.9))
cell=t.n('ShaderNodeTexVoronoi',0,{'Vector':sc_,'Scale':2.6,'Randomness':1.},feature='F1'); cell2=t.n('ShaderNodeTexVoronoi',0,{'Vector':sc_,'Scale':5.4,'Randomness':1.},feature='F1')
base=t.mix(t.mr(marb,.40,.62),(.845,.765,.585,1),(.90,.84,.69,1)); base=t.mix(t.mul(skin,.45),base,(.88,.77,.53,1)); base=t.mix(t.mul(foam,.62),base,(.93,.885,.77,1)); base=t.mix(t.mul(t.mul(foam,t.mr(cell,.12,.0)),.35),base,(.62,.50,.32,1))
sed=t.mr(t.noise(sc_,scale=1.9,det=2.),.71,.78); base=t.mix(t.mul(sed,.35),base,(.66,.50,.27,1))
h=t.add(t.add(t.mul(t.mul(wrk,skin),.10),t.mul(lip,.05)),t.mul(foam,t.add(t.mul(t.mr(cell,0.,.30,1.,0.),.13),t.mul(t.mr(cell2,0.,.16,1.,0.),.06)))); h=t.add(h,t.mul(t.noise(t.attr('anchor'),scale=.42,det=1.,w=t.mul(W_,3.)),t.val('.012*tremble')))
ro=t.add(t.add(.085,t.mul(skin,.16)),t.add(t.mul(foam,.22),t.mul(t.sub(marb,.5),.06)))
b=prin(t,Base_Color=base,Roughness=ro,IOR=1.35,Subsurface_Weight=1.,Subsurface_Radius=(1.,.72,.42),Subsurface_Scale=.0038,Normal=t.bump(h,.001,1.)); out(t,b); MILK=m
wd_=np.repeat(1-s_,ns)*np.tile(Rw,nl)
liq=ride(mesh('soy_liquid',Vl,grid(ns,nl,True),[MILK],cup,attrs=dict(anchor=Vl*[1,1,0],spin=np.zeros(len(Vl)),walld=wd_)))

def cap(nu=10,nv=5):
    V=[(0,0,1)];
    for j in range(1,nv+1): f=j/nv*math.radians(97); V+=[(math.sin(f)*math.cos(i/nu*6.2832),math.sin(f)*math.sin(i/nu*6.2832),math.cos(f)) for i in range(nu)]
    F=[(0,1+i,1+(i+1)%nu,1+(i+1)%nu) for i in range(nu)]+[(1+(j-1)*nu+i,1+j*nu+i,1+j*nu+(i+1)%nu,1+(j-1)*nu+(i+1)%nu) for j in range(1,nv) for i in range(nu)]
    return np.array(V),[f if len(set(f))==4 else f[:3] for f in F]
def tri(F): return np.array([x for f in F for x in((f[0],f[1],f[2]),)+(((f[0],f[2],f[3]),) if len(f)==4 else ())])
pts=[]; cellh={}
def tryput(x,y,r,over=.86):
    c_=(int(x//2.6),int(y//2.6))
    for i in(-1,0,1):
        for j in(-1,0,1):
            for(a,b_,q) in cellh.get((c_[0]+i,c_[1]+j),()):
                if (a-x)**2+(b_-y)**2<((r+q)*over)**2: return False
    cellh.setdefault(c_,[]).append((x,y,r)); pts.append((x,y,r)); return True
dens=lambda a:.30+.70*smooth(-.35,.7,float(wob(np.array(a),31,5)))
for i in range(9000):
    a=R.uniform(0,6.2832);
    if R.random()>dens(a)**1.6: continue
    r=float(np.clip(R.lognormal(-1.25,.55),.10,1.25))*(1 if i<2600 else .55); R_=float(np.interp(a,al,Rw,period=6.2832)); w=abs(R.normal(0,1.1+2.0*dens(a)**3)); tryput((R_-r*.8-w)*math.cos(a),(R_-r*.8-w)*math.sin(a),r)
nring=len(pts)
for(cx,cy,n_,sp_,ro_) in((-9,7,420,6.,.25),(13,-12,260,4.2,.23),(4,17,130,3.,.2),(-20,-9,90,2.6,.28)):
    for i in range(n_*3):
        q=abs(R.normal(0,1)); a=R.uniform(0,6.28); x=cx+sp_*q*math.cos(a)*1.5; y=cy+sp_*q*math.sin(a)*.62; th=.030*math.hypot(x,y); x,y=x*math.cos(th)-y*math.sin(th),x*math.sin(th)+y*math.cos(th)
        if math.hypot(x,y)<33: tryput(x,y,float(np.clip(R.lognormal(math.log(ro_),.5),.08,.95)))
CV,CF=cap(); CF=tri(CF); pts=np.array(pts); B=[];FF=[];AN=[];SP=[]
for i,(x,y,r) in enumerate(pts):
    d_=float(np.interp(math.atan2(y,x),al,Rw,period=6.2832))-math.hypot(x,y); z0=LIQ+1.35*math.exp(-max(d_,0)/1.25)-r*.18; B.append(CV*r*[1,1,.92]+[x,y,z0]); FF.append(CF+i*len(CV)); AN.append(np.tile([x,y,0],(len(CV),1))); SP.append(np.full(len(CV),.12 if i<nring else 1.))
m,t=mat('bubble'); lw=t.n('ShaderNodeLayerWeight',None,(.32,)); film=t.n('ShaderNodeBsdfAnisotropic',0,((1,.985,.95,1),.03)); milkf=t.n('ShaderNodeBsdfDiffuse',0,((.93,.88,.76,1),))
g_=t.n('ShaderNodeMixShader',0,(.42,film,milkf)); g2=t.n('ShaderNodeMixShader',0,(t.add(.05,t.mul(t.m('POWER',lw.outputs['Facing'],2.2),.75)),t.n('ShaderNodeBsdfTransparent',0),g_)); out(t,g2)
bub=ride(mesh('soy_foam_bubbles',np.concatenate(B),np.concatenate(FF),[m],cup,attrs=dict(anchor=np.concatenate(AN),spin=np.concatenate(SP)))); print('bubbles',len(pts),'ring',nring)

def lump(r,seed,sub=3,rough=.35,flat=1.,freq=1.):
    import bmesh; bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1); V=np.array([v.co[:] for v in bm.verts]); F=np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free()
    d_=np.array([1+rough*mn.noise(Vector(v)*1.3*freq+Vector((seed*7.1,0,0)))+rough*.5*mn.noise(Vector(v)*3.1*freq+Vector((0,seed*3.3,0)))+rough*.25*mn.noise(Vector(v)*7*freq+Vector((0,0,seed*5.3))) for v in V]); return V*d_[:,None]*r*[1,1,flat],F
B=[];FF=[];AN=[];n0=0
for i,(x,y,r) in enumerate(((-6,-13,1.9),(-3.6,-14.6,1.1),(17,3,1.5),(9,13,2.2),(-19,5,1.3),(-13,-22,.9),(21,-15,1.0),(1,-3,.7),(12,15.5,.8),(-24,-3,.6))):
    v,f=lump(r,i+3,4,.75,.62); B.append(v+[x,y,LIQ-r*.10]); FF.append(f+n0); n0+=len(v); AN.append(np.tile([x,y,0],(len(v),1)))
m,t=mat('lump'); mm=t.vm('SCALE',t.n('ShaderNodeTexCoord').outputs['Object']); mm.node.inputs['Scale'].default_value=1000; n_=t.noise(mm,scale=2.2,det=4.)
out(t,prin(t,Base_Color=t.mix(n_,(.80,.64,.36,1),(.90,.80,.56,1)),Roughness=t.add(.10,t.mul(n_,.32)),Subsurface_Weight=1.,Subsurface_Radius=(1,.7,.35),Subsurface_Scale=.0014,Normal=t.bump(n_,.0003,.8)))
ride(mesh('soy_undissolved_lumps',np.concatenate(B),np.concatenate(FF),[m],cup,attrs=dict(anchor=np.concatenate(AN),spin=np.ones(n0))))

def runs(name,L):
    B=[];FF=[];n0=0
    for(a0,ztop,zbot,w0,h0,sd) in L:
        ns_,nw=90,13; zz=np.linspace(ztop,zbot,ns_); s1=(ztop-zz)/(ztop-zbot); ww=w0*(.50+.10*np.array([mn.noise((z*.25,sd,0)) for z in zz]))*(1+.9*np.exp(-((s1-.955)/.05)**2))*np.sqrt(np.clip((1-s1)/.045,0,1)).clip(0,1)*np.sqrt(np.clip(s1/.03,0,1)); hh=h0*(.45+.75*np.exp(-((s1-.955)/.06)**2)); path=a0+np.array([.020*mn.noise((z*.09,sd*3,1)) for z in zz])
        for i in range(ns_):
            c_=np.linspace(-1,1,nw); a=path[i]+c_*ww[i]/36; r_=wallrim(a,zz[i])+hh[i]*np.sqrt(1-c_**2)*min(1,ww[i]/.3)-.03; B.append(np.stack([r_*np.cos(a),r_*np.sin(a),np.full(nw,zz[i])],-1))
        FF.append(grid(nw,ns_)[:,::-1]+n0); n0+=ns_*nw
    return mesh(name,np.concatenate(B),np.concatenate(FF),[THIN],cup)
m,t=mat('milk_wet'); THIN=m; mm=t.vm('SCALE',t.n('ShaderNodeTexCoord').outputs['Object']); mm.node.inputs['Scale'].default_value=1000; b=prin(t,Base_Color=t.mix(t.noise(mm,scale=.4),(.87,.79,.61,1),(.91,.85,.70,1)),Roughness=.07,IOR=1.35,Subsurface_Weight=1.,Subsurface_Radius=(1,.72,.42),Subsurface_Scale=.0014); out(t,b)
runs('soy_cup_runs',((math.radians(-103),90.2,52,2.6,.55,1),(math.radians(-96.5),90.0,78,1.8,.42,2),(math.radians(-31),89.8,69,2.1,.45,3)))

lap_t('NAPKIN')

nap=empty('soy_napkin_root',(-.096,-.002,0),math.radians(11),ctrl); Lh=120.
def puff(x,y):
    a=pn(x/31,y/31,3.3)+.5*pn(x/13,y/13,8.); q=1.25+.9*a+1.2*np.exp(-((x)**2)/60)+.8*np.exp(-(y**2)/60); return np.clip(q,.55,3.2)
def lift(x,y): c_=smooth(60,175,(x+y)-60*0); d_=np.hypot(120-x,120-y); return 7.5*np.exp(-(d_/26)**2)+.30*(1+pn(x/22,y/22,5.))
nu=nv=250; uu=np.linspace(0,240,nu); vv=np.linspace(0,240,nv); U,Vv=np.meshgrid(uu,vv); d1=.42; d2=1.25
def fold(s,off,d):
    rad_=np.maximum(d/2-off,.05); arc=math.pi*d/2; L0=Lh-arc/2; f=np.clip((s-L0)/arc,0,1)*math.pi; x=np.where(s<L0,s,np.where(s>L0+arc,2*L0+arc-s+0*s,L0+rad_*np.sin(f))); h=d/2-(rad_)*np.cos(f); return x,h
X_,Z1=fold(U,0*U,d1); X_=X_+.35*pn(U/60,Vv/60,1.); Y_,Z2=fold(Vv,Z1,d2); edge_w=.5*pn(U/9,Vv/9,2.)
X_=120-X_; Y_=120-Y_
Y_=Y_+np.where(U>120,.9,0)*(1-Y_/120); X_=X_+np.where(Vv>120,1.4,0)*(X_/120)+.4*(X_/120)*edge_w; pz=puff(X_,Y_); Zt=.05+Z2*pz+lift(X_,Y_)*(.35+.65*Z2/d2)
NX=lambda x,y:np.stack([x-60,y-60],-1)
m,t=mat('napkin'); uvn=t.n('ShaderNodeUVMap',uv_map='UVMap').outputs[0]; im=t.n('ShaderNodeTexImage',0,(uvn,),image=img('napkin_masks.jpg',True)); ch_=t.n('ShaderNodeSeparateColor',None,(im,)).outputs; o_=t.n('ShaderNodeTexCoord').outputs['Object']; mm=t.vm('SCALE',o_); mm.node.inputs['Scale'].default_value=1000
crepe=t.noise(t.vm('MULTIPLY',mm,(3.4,.45,1.)),scale=1.,det=4.,rough=.6,dist=.5); fibr=t.noise(mm,scale=4.,det=4.,rough=.7,dist=1.); ply=t.attr('ply','Fac'); st_=t.mul(ch_[1],ply); ed=t.mul(ch_[2],ply)
base=t.mix(t.noise(mm,scale=.06,det=4.),(.90,.89,.87,1),(.85,.84,.81,1)); base=t.mix(t.mul(fibr,.18),base,(.70,.68,.64,1)); base=t.mix(t.mul(st_,.80),base,(.70,.59,.40,1)); base=t.mix(t.mul(ed,.55),base,(.55,.41,.22,1))
h=t.add(t.mul(ch_[0],-.16),t.add(t.mul(crepe,.075),t.mul(fibr,.035))); h=t.mul(h,t.mr(st_,0.,1.,1.,.55)); b=prin(t,Base_Color=base,Roughness=t.mr(st_,0.,1.,.95,.38),Specular_IOR_Level=t.mr(st_,0.,1.,.12,.5),Sheen_Weight=.15,Normal=t.bump(h,.001,1.))
tl=t.n('ShaderNodeBsdfTranslucent',0,(base,)); out(t,t.n('ShaderNodeMixShader',0,(.22,b.outputs[0],tl)))
plyv=np.clip(1-(1-Z2/d2)*1.3,0,1).ravel(); UVn=np.stack([X_/120,Y_/120],-1).reshape(-1,2)
napo=mesh('soy_napkin',np.concatenate([NX(X_,Y_),Zt[...,None]],-1).reshape(-1,3),grid(nu,nv),[m],nap,uv=UVn,attrs=dict(ply=plyv))
def bvh(o,mw=None): M=mw or Matrix(); me=o.data; return BVHTree.FromPolygons([M@v.co for v in me.vertices],[p.vertices[:] for p in me.polygons])
def topz(T_,x,y): h_=T_.ray_cast(Vector((x*.001,y*.001,.2)),Vector((0,0,-1))); return (h_[0].z*1000 if h_[0] else None)
NB=bvh(napo)

lap_t('STIRRER')

def stirrer():
    L=118.; xs=np.concatenate([np.linspace(0,30,60),np.linspace(30.5,L-1.2,120),np.linspace(L-1,L,8)]); n=len(xs); nc=28
    w=2.45+1.75*np.exp(-((xs-11)/8.5)**4)+.25*smooth(95,118,xs); w=w*np.sqrt(np.clip(xs/3.2,0,1)*(2-np.clip(xs/3.2,0,1))).clip(.03,1)*np.sqrt(np.clip((L-xs)/1.8,0,1)*(2-np.clip((L-xs)/1.8,0,1))).clip(.03,1)
    V=[]
    for x,q in zip(xs,w):
        rib=.45*smooth(20,26,x)*(1-smooth(106,112,x));
        for i in range(nc):
            f=2*math.pi*i/nc; cx,sx=math.cos(f),math.sin(f); y=q*np.sign(cx)*abs(cx)**.35; e_=abs(y)/q; zt=.62*np.sign(sx)*abs(sx)**.35
            groove=rib*(1-smooth(.45,.68,e_))*np.sign(sx)*(1 if abs(sx)>.2 else 0); hole=0
            V.append((x-L/2,y+.9*math.sin(x/L*math.pi)*.8,zt-groove+ .45*np.exp(-((x-L)/.8)**2)*0))
    V=np.array(V); F=np.stack([np.stack([np.arange(nc)+j*nc,(np.arange(nc)+1)%nc+j*nc,(np.arange(nc)+1)%nc+(j+1)*nc,np.arange(nc)+(j+1)*nc],-1) for j in range(n-1)]).reshape(-1,4); return V,F[:,::-1]
Vs,Fs=stirrer(); m,t=mat('stirrer_plastic'); mm=t.vm('SCALE',t.n('ShaderNodeTexCoord').outputs['Object']); mm.node.inputs['Scale'].default_value=1000; x,y,z=t.sep(mm)
scr=t.noise(t.vm('MULTIPLY',mm,(.12,5.,5.)),scale=1.,det=3.); b=prin(t,Base_Color=(.93,.96,.97),Roughness=t.add(.05,t.mul(t.mr(scr,.55,.75),.22)),IOR=1.55,Transmission_Weight=1.,Normal=t.bump(t.add(t.mul(scr,.02),t.mul(t.noise(mm,scale=.35,det=2.),.05)),.001,.6))
wetm=t.mr(t.add(x,t.mul(t.sn(mm,scale=.30,det=4.),7.)),-30.,-36.); mfilm=t.n('ShaderNodeBsdfPrincipled'); [t.put(mfilm,k_,v) for k_,v in {'Base Color':(.89,.82,.65),'Roughness':.10,'IOR':1.35}.items()]
s=t.n('ShaderNodeMixShader',0,(t.mul(wetm,t.mr(t.noise(mm,scale=.55,det=4.),.35,.62,.12,.72)),b.outputs[0],mfilm.outputs[0])); lp=t.n('ShaderNodeLightPath'); s=t.n('ShaderNodeMixShader',0,(t.mul(lp.outputs['Is Shadow Ray'],.80),s,t.n('ShaderNodeBsdfTransparent',0,((.93,.95,.96,1),)))); out(t,s)
stir=empty('soy_stirrer_root',(.012,-.004,0),math.radians(128),nap);
def napz_at(x,y,obj=stir):
    c_,s1=math.cos(obj.rotation_euler.z),math.sin(obj.rotation_euler.z); return topz(NB,x*c_-y*s1+obj.location.x*1000,x*s1+y*c_+obj.location.y*1000)
hs=[(x_,napz_at(x_,y_)) for x_ in np.linspace(-58,58,60) for y_ in(-2.5,0,2.5)]; hs=[(a,b_) for a,b_ in hs if b_ is not None]
best=min(((max(h_-sl*a for a,h_ in hs),sl) for sl in np.linspace(-.05,.05,41)),key=lambda q:q[0]+abs(q[1])*2); stir.location.z=(best[0]+.45)*.001; stir.rotation_euler.y=-math.atan(best[1]); print('stirrer z',best)
mesh('soy_stirrer',Vs,Fs,[m],stir)
B=[];FF=[];n0=0
for i,(x_,y_,r,sx,h_) in enumerate(((-52.,.3,2.0,1.5,.8),(-45.5,-1.2,1.2,1.2,.9),(-40,1.1,1.5,1.3,.75),(-33.,-.2,.9,1.1,.9),(-26,.9,.65,1.,.9),(-12,-.8,.5,1.,.9),(21,.6,.42,1.,.9))):
    v,f=lump(r,i+40,3,.16,h_*.62); v[:,0]*=sx; v[:,2]=np.maximum(v[:,2],-.12*r); B.append(v+[x_,y_+.72*math.sin((x_+59)/118*math.pi),.60-(.45 if -26>x_>-39 or -20<x_<45 else 0)+.05]); FF.append(f+n0); n0+=len(v)
mesh('soy_stirrer_drops',np.concatenate(B),np.concatenate(FF),[THIN],stir)

lap_t('SACHET')

sac=empty('soy_sachet_root',(.108,-.012,0),math.radians(33),ctrl)
def sim():
    sx,sy=57,76; Ht=SH-TOP; xs=np.linspace(-SW/2,SW/2,sx); ys=np.linspace(0,Ht,sy); seal=6.5; tear=lambda x,k_: 1.1*np.array([mn.noise((q/7,k_,0))+.6*mn.noise((q/2.6,k_,4)) for q in x])+2.2*smooth(10,40,x)-(1.2 if k_>5 else 0)
    X,Y=np.meshgrid(xs,ys); flat=(np.abs(X)>SW/2-seal)|(Y<seal+1.5); V=[];uv=[];idx={}
    I=[np.zeros((sy,sx),int),np.zeros((sy,sx),int)]
    for k_ in(0,1):
        for j in range(sy):
            for i in range(sx):
                if k_ and flat[j,i]: I[1][j,i]=I[0][j,i]; continue
                bulge=(.6 if k_==0 else -.0)*(0 if flat[j,i] else 1); I[k_][j,i]=len(V); y=Y[j,i]+(tear([X[j,i]],3. if k_==0 else 9.)[0]*(Y[j,i]/Ht)**14); V.append((X[j,i],y-Ht/2,1.2+bulge)); uv.append((X[j,i]/SW+.5,y/SH))
    F=[];mi=[];Q=lambda I,j,i:(I[j,i],I[j,i+1],I[j+1,i+1],I[j+1,i])
    for j in range(sy-1):
        for i in range(sx-1):
            a=Q(I[0],j,i); F.append(a); mi.append(0); b_=Q(I[1],j,i)
            if b_!=a: F.append(b_[::-1]); mi.append(1)
    me=D.meshes.new('sim'); me.from_pydata((np.array(V)*.01).tolist(),[],[tuple(map(int,f)) for f in F]); o=D.objects.new('sim',me); sc.collection.objects.link(o)
    g=D.meshes.new('gr'); g.from_pydata([(-3,-3,0),(3,-3,0),(3,3,0),(-3,3,0)],[],[(0,1,2,3)]); go=D.objects.new('gr',g); sc.collection.objects.link(go); cm=go.modifiers.new('c','COLLISION'); go.collision.thickness_outer=.004; go.collision.cloth_friction=8
    pv=[((i-15)*.05,(j-15)*.055,(17.+4.*smooth(-40,45,(j-15)*5.5)+7.*mn.noise(((i-15)*.17,(j-15)*.15,2.2))-6.*(abs(i-15)/9.)**2)*.01) for j in range(31) for i in range(31)]
    g2=D.meshes.new('palm'); g2.from_pydata(pv,[],[(j*31+i,(j+1)*31+i,(j+1)*31+i+1,j*31+i+1) for j in range(30) for i in range(30)]); po=D.objects.new('palm',g2); sc.collection.objects.link(po); po.modifiers.new('c','COLLISION'); po.collision.thickness_outer=.004; po.collision.cloth_friction=5
    for f,z_ in((1,.55),(22,.42),(44,0.),(60,0.)): po.location.z=z_; po.keyframe_insert('location',frame=f)
    c=o.modifiers.new('cl','CLOTH'); s=c.settings; s.quality=6; s.mass=.003; s.tension_stiffness=s.compression_stiffness=60; s.shear_stiffness=40; s.bending_stiffness=.8; s.bending_model='ANGULAR'; s.air_damping=2.; s.use_pressure=True; c.collision_settings.use_collision=True; c.collision_settings.distance_min=.004; c.collision_settings.use_self_collision=True; c.collision_settings.self_distance_min=.004; c.collision_settings.collision_quality=2
    for f,p in((1,.0),(14,2.),(26,2.),(44,.6),(60,.35)): s.uniform_pressure_force=p; s.keyframe_insert('uniform_pressure_force',frame=f)
    for f,v in((1,0.),(20,-.012),(46,-.018)): s.shrink_min=v if False else 0
    c.point_cache.frame_end=60
    for f in range(1,61): sc.frame_set(f); f%10 or lap_t(f'cloth {f}')
    dg=bpy.context.evaluated_depsgraph_get(); em=o.evaluated_get(dg).to_mesh(); W=np.array([v.co[:] for v in em.vertices])*100; sc.frame_set(1); D.objects.remove(o); D.objects.remove(go); D.objects.remove(po); W[:,2]-=W[:,2].min()
    return W,np.array(F),np.array(mi),np.array(uv),I
SIMF=tex+'/sachet_sim.npz'
if os.path.exists(SIMF): z_=np.load(SIMF); Vk,Fk,mk,uk,Ik=z_['V'],z_['F'],z_['m'],z_['u'],list(z_['I'])
else: Vk,Fk,mk,uk,Ik=sim(); np.savez(SIMF,V=Vk,F=Fk,m=mk,u=uk,I=np.array(Ik))
lap_t('sim'); Vk[:,2]+=.10; print('sachet size',np.ptp(Vk,0),'mouth',[round(float(Vk[Ik[0][-1,i],2]-Vk[Ik[1][-1,i],2]),1) for i in range(5,57,7)])
def foil_mats():
    ms=[]
    for k_ in('sachet_print','sachet_foil'):
        m,t=mat(k_); uv=t.n('ShaderNodeUVMap',uv_map='UVMap').outputs[0]; mmv=t.vm('MULTIPLY',uv,(SW,SH,1.)); x,y,_=t.sep(mmv)
        w=t.n('ShaderNodeVectorMath',0,(mmv,t.vm('SCALE',t.noise(mmv,scale=.09,det=3.,out=1))),operation='ADD'); w.node.inputs[1].links[0].from_node.inputs['Scale'].default_value=9.
        c1=t.n('ShaderNodeTexVoronoi',0,{'Vector':w,'Scale':.085,'Randomness':1.},feature='DISTANCE_TO_EDGE'); c2=t.n('ShaderNodeTexVoronoi',0,{'Vector':w,'Scale':.26,'Randomness':1.},feature='DISTANCE_TO_EDGE'); f1=t.n('ShaderNodeTexVoronoi',1,{'Vector':w,'Scale':.085},feature='F1')
        cre=t.add(t.mul(t.mr(c1,0.,.10,1.,0.),.55),t.mul(t.mr(c2,0.,.12,1.,0.),.22)); soft=t.noise(mmv,scale=.13,det=4.,rough=.55)
        dx=t.sub(SW/2,t.m('ABSOLUTE',t.sub(x,SW/2))); sl=t.m('MAXIMUM',t.mr(dx,6.6,6.2),t.mr(y,8.2,7.8)); rib=t.mul(t.m('SINE',t.mul(y,2*math.pi/1.05)),t.mr(y,8.2,7.8)); rib=t.add(rib,t.mul(t.mul(t.m('SINE',t.mul(x,2*math.pi/1.05)),t.mr(dx,6.6,6.2)),t.mr(y,7.8,8.2)))
        h=t.add(t.add(cre,t.mul(soft,1.5)),t.mul(rib,.13)); nrm=t.bump(h,.001,.75); sm=t.noise(mmv,scale=.07,det=5.,rough=.65,dist=1.); dust=t.mr(t.add(t.noise(mmv,scale=1.6,det=5.,rough=.75),t.mr(y,70.,118.,-.16,.10)),.55,.80)
        if k_=='sachet_print':
            im=t.n('ShaderNodeTexImage',0,(uv,),image=img('sachet_front.jpg')); base=t.mix(t.mul(t.mr(c1,.012,.0),.35),im,(.93,.92,.90,1)); base=t.mix(t.mul(dust,.42),base,(.90,.83,.65,1)); b=prin(t,Base_Color=base,Roughness=t.add(t.add(.23,t.mul(t.sub(sm,.5),.35)),t.mul(dust,.4)),Metallic=.0,Specular_IOR_Level=.55,Coat_Weight=.5,Coat_Roughness=.12,Normal=nrm)
        else:
            base=t.mix(t.mul(dust,.75),(.80,.80,.79,1),(.90,.83,.65,1)); b=prin(t,Base_Color=base,Metallic=t.mr(dust,0.,1.,1.,.0),Roughness=t.add(.24,t.mul(dust,.5)),Normal=nrm)
        out(t,b); ms.append(m)
    return ms
FM=foil_mats(); sacho=mesh('soy_sachet',Vk,Fk,[FM[0],FM[1]],sac,uv=uk,mi=None); sm_=sacho.modifiers.new('film','SOLIDIFY'); sm_.thickness=.00009; sm_.offset=-1; sm_.material_offset=1; sm_.material_offset_rim=1
ss_=sacho.modifiers.new('sub','SUBSURF'); ss_.levels=1; ss_.render_levels=1; sacho.modifiers.move(1,0)

n1,n2=90,12; q=np.linspace(-SW/2,SW/2,n1); yb=1.1*np.array([mn.noise((a/7,3.,0))+.6*mn.noise((a/2.6,3.,4)) for a in q])+2.2*smooth(10,40,q)
Vt=[];ut=[]
for j in range(n2):
    f=j/(n2-1); yl=yb*(1-f)+(TOP)*f; a=(q+SW/2)/SW; Vt.append(np.stack([q*.93,yl+4*np.sin(a*2.4),.35+6.5*(np.abs(2*a-1)**2.6)*(a>.5)+1.6*(np.abs(2*a-1)**2)*(a<=.5)+1.1*np.sin(a*7)**2*f],-1)); ut.append(np.stack([q/SW+.5,(SH-TOP+yl)/SH],-1))
strip=mesh('soy_sachet_torn_strip',np.concatenate(Vt),grid(n1,n2),[FM[0],FM[1]],empty('soy_torn_strip_root',(.108,.083,0),math.radians(-19),ctrl),uv=np.concatenate(ut)); s_m=strip.modifiers.new('film','SOLIDIFY'); s_m.thickness=.00016; s_m.offset=1; s_m.material_offset=1

lap_t('POWDER')

SB=BVHTree.FromPolygons([Vector(v)*.001 for v in Vk],[tuple(map(int,f)) for f in Fk]); ym=(SH-TOP)/2
gx=np.linspace(-46,46,300); gy=np.linspace(ym-34,ym+44,256); GX,GY=np.meshgrid(gx,gy); yo=GY-ym
fan=9.6-.50*np.hypot(GX*.86+2,(yo-3)*(np.where(yo>3,.62,.34))) ; nz=pn(GX/9,GY/9,1.)*2.4+pn(GX/3.6,GY/3.6,2.)*1.1+pn(GX/1.3,GY/1.3,3.)*.42; HZ=fan+nz*np.clip(.5+fan/8,.3,1); arm=5.5-.55*np.hypot((GX-15)*.6,(yo-17)*1.15); HZ=np.maximum(HZ,arm+nz)
HZ=np.where(HZ>0,HZ,HZ*.6)
lim=np.full(GX.shape,1e3); floor_=np.zeros(GX.shape)
for j in range(GX.shape[0]):
    for i in range(GX.shape[1]):
        if yo[j,i]>4: continue
        o_=Vector((GX[j,i]*.001,GY[j,i]*.001,.1)); h_=SB.ray_cast(o_,Vector((0,0,-1)))
        if h_[0]:
            h2=SB.ray_cast(h_[0]-Vector((0,0,2e-5)),Vector((0,0,-1)))
            if h2[0]: lim[j,i]=h_[0].z*1000-.55; floor_[j,i]=h2[0].z*1000+.1
            else: floor_[j,i]=h_[0].z*1000+.05; lim[j,i]=1e3 if yo[j,i]>-4 else floor_[j,i]-.4
HZ=np.minimum(HZ,lim); keep=HZ>np.maximum(floor_-.3,-.25); fq=grid(300,256); kf=keep.ravel()[fq].any(1)&(np.abs(np.ptp(HZ.ravel()[fq],axis=1))<6); fq=fq[kf]
m,t=mat('powder'); mm=t.vm('SCALE',t.n('ShaderNodeTexCoord').outputs['Object']); mm.node.inputs['Scale'].default_value=1000; gr=t.n('ShaderNodeTexVoronoi',None,{'Vector':mm,'Scale':3.1},feature='F1'); g2=t.noise(mm,scale=6.,det=3.,rough=.7); big=t.noise(mm,scale=.25,det=4.)
base=t.mix(big,(.86,.77,.56,1),(.92,.86,.69,1)); base=t.mix(t.mul(t.n('ShaderNodeSeparateColor',0,(gr.outputs['Color'],)),.22),base,(.97,.93,.80,1)); base=t.mix(t.mul(t.mr(gr.outputs[0],.25,.7),.30),base,(.60,.47,.27,1))
out(t,prin(t,Base_Color=base,Roughness=.78,Specular_IOR_Level=.35,Subsurface_Weight=.5,Subsurface_Radius=(1,.75,.45),Subsurface_Scale=.0006,Normal=t.bump(t.add(t.mul(t.mr(gr.outputs[0],0.,.6,1.,0.),.24),t.mul(g2,.07)),.001,1.))); PW=m
used=np.unique(fq); re_=np.full(GX.size,-1); re_[used]=np.arange(len(used)); mesh('soy_powder_spill',np.stack([GX,GY,HZ],-1).reshape(-1,3)[used],re_[fq],[PW],sac)

Vg=[];Fg=[];n0=0; forms=[lump(1.,i+70,1,.9,.8) for i in range(9)]; cos_,sin_=math.cos(sac.rotation_euler.z),math.sin(sac.rotation_euler.z)
def hz(x,y):
    i=int(round((x-gx[0])/(gx[1]-gx[0]))); j=int(round((y-gy[0])/(gy[1]-gy[0]))); return max(0.,HZ[j,i]) if 0<=i<300 and 0<=j<256 and HZ[j,i]>0 else 0.
def blocked(x,y):
    X=x*cos_-y*sin_+sac.location.x*1000; Y=x*sin_+y*cos_+sac.location.y*1000; return math.hypot(X-cup.location.x*1000,Y-cup.location.y*1000)<30.5 or abs(X)>185 or abs(Y)>115
cnt=0
while cnt<9500:
    on=cnt<4200
    if on: x,y=R.uniform(-34,38),ym+R.uniform(-3,34); h_=hz(x,y)
    else:
        q=R.exponential(15); a=R.normal(math.pi/2,.95); x=3+q*math.cos(a)*1.3; y=ym+8+(q+6)*math.sin(a); h_=hz(x,y)
    if on and h_<=0:
        if R.random()>.02: continue
    if y<ym+1 and not on: continue
    if blocked(x,y): continue
    r=float(np.clip(R.lognormal(math.log(.13),.5),.05,.55)); v,f=forms[R.integers(9)]; a=R.uniform(0,6.28); c_,s1=math.cos(a),math.sin(a); v=v@np.array([[c_,s1,0],[-s1,c_,0],[0,0,1]])
    Vg.append(v*r+[x,y,h_+r*.45]); Fg.append(f+n0); n0+=len(v); cnt+=1
for i in range(46):
    q=R.exponential(13); a=R.normal(math.pi/2,.8); x,y=6+q*math.cos(a)*1.4,ym+9+q*math.sin(a)
    if blocked(x,y): continue
    r=float(np.clip(R.lognormal(math.log(.75),.45),.4,2.1)); v,f=lump(r,i+100,3,.75,.8,1.2); Vg.append(v+[x,y,hz(x,y)+r*.42]); Fg.append(f+n0); n0+=len(v)
mesh('soy_powder_grains',np.concatenate(Vg),np.concatenate(Fg),[PW],sac)

lap_t('WET MARKS')

m,t=mat('damp'); mm=t.vm('SCALE',t.n('ShaderNodeTexCoord').outputs['Object']); mm.node.inputs['Scale'].default_value=1000; cov=t.attr('cover','Fac'); b=prin(t,Base_Color=(.90,.84,.70),Roughness=.04,IOR=1.34,Transmission_Weight=.0); gl=t.n('ShaderNodeBsdfAnisotropic',0,((1,1,1,1),.05)); fr=t.n('ShaderNodeFresnel',0,(1.34,))
milky=t.n('ShaderNodeMixShader',0,(fr,t.n('ShaderNodeBsdfDiffuse',0,((.88,.80,.63,1),)),gl)); film=t.n('ShaderNodeMixShader',0,(t.m('MULTIPLY',fr,1.0),t.n('ShaderNodeBsdfTransparent',0,((.93,.915,.87,1),)),gl)); mk_=t.mul(cov,t.mr(t.noise(mm,scale=.22,det=4.),.30,.70,.10,.62)); out(t,t.n('ShaderNodeMixShader',0,(mk_,film,milky)))
def damp(name,cx,cy,r0,sd,wid,h0,gaps):
    a=np.linspace(0,2*np.pi,420,endpoint=False); w=wid*(.75+.5*wob(a,sd,9))*np.clip(smooth(gaps,gaps+.35,wob(a,sd+1,4)+.55),0,1); w=np.clip(w,.02,None); rc=r0+.35*wob(a,sd+2,8); B=[];cv=[]
    for c_ in np.linspace(-1,1,11): r=rc+c_*w; B.append(np.stack([cx+r*np.cos(a),cy+r*np.sin(a),.012+h0*np.sqrt(1-c_*c_)*np.clip(w/wid,0,1.3)],-1)); cv.append(np.clip(w/wid,0,1)*(.45+.55*abs(c_)**2))
    return mesh(name,np.concatenate(B),grid(420,11,True)[:,::-1],[m],cup,attrs=dict(cover=np.concatenate(cv)))
damp('soy_damp_ring',0,0,28.6,51,1.5,.34,.05); damp('soy_damp_ring_old',13,-15,28.2,61,.9,.05,.25)
B=[];FF=[];n0=0
for i,(x,y,r) in enumerate(((-9,-44,2.3),(-13.4,-41,1.0),(2,-51,1.4),(24,-39,.8),(-4,-38,.6),(31,-31,1.7),(29.5,-35.5,.5))):
    v,f=lump(r,i+60,4,.12,.42); v=v[:]; v[:,2]=np.maximum(v[:,2],-.02); B.append(v+[x,y,.02]); FF.append(f+n0); n0+=len(v)
mesh('soy_tray_drops',np.concatenate(B),np.concatenate(FF),[THIN],cup)

lap_t('STEAM')

def steam_mat():
    m,t=mat('steam'); a=t.attr('st'); x,k_,z=t.sep(a); T=t.val('time'); h=t.m('MAXIMUM',z,0.); K=t.mul(k_,13.7)
    drift=t.mul(t.val('steam_drift'),t.mul(t.mul(h,h),.0045)); x=t.sub(x,drift)
    cn=lambda X,Z,W,fx,fz,o:t.vm('SUBTRACT',t.noise(t.xyz(t.add(t.mul(X,fx),t.add(K,o)),t.mul(Z,fz),W),det=0.,out=1),(.5,.5,.5))
    zt=t.sub(z,t.mul(T,80.))
    def warp(X,Z,amp,fx,fz,w,o,ky=1.):
        d=t.sep(cn(X,Z,t.mul(T,w),fx,fz,o)); return t.add(X,t.mul(t.mul(amp,2.3),d[0])),t.add(Z,t.mul(t.mul(amp,2.3*ky),d[1]))
    X,Z=warp(x,zt,t.mr(h,0.,150.,0.,34.),1/70,1/75,.22,0.,.9); X,Z=warp(X,Z,t.mr(h,8.,120.,0.,17.),1/27,1/30,.4,9.,1.2); X,Z=warp(X,Z,t.mr(h,25.,140.,0.,5.),1/10,1/12,.6,5.)
    sn=lambda X,Z,fx,fz,w,o:t.mul(t.sub(t.noise(t.xyz(t.add(t.mul(X,fx),t.add(K,o)),t.mul(Z,fz),t.mul(T,w)),det=0.),.5),2.3)
    wd=t.add(t.sub(24.,t.mr(h,0.,50.,0.,10.)),t.mul(h,.12)); q=t.m('DIVIDE',X,wd); env=t.mul(t.m('EXPONENT',t.mul(t.mul(q,q),-1.5)),t.m('SUBTRACT',1.3,t.m('ABSOLUTE',t.mul(q,.72)),clamp=True))
    s=sn(X,Z,1/15,1/60,.25,20.); s2=sn(X,Z,1/6.5,1/34,.3,3.); up=t.mr(h,5.,60.); q=t.add(s,t.mul(t.mul(up,.35),s2)); ridge=t.m('POWER',t.m('SUBTRACT',1.,t.m('ABSOLUTE',t.mul(t.sub(q,.05),3.4)),clamp=True),2.5); body=t.mr(q,-.12,.5); g=t.mr(sn(X,Z,1/45,1/55,.15,31.),-.35,.45)
    d=t.mul(env,t.add(t.add(t.mul(body,.5),t.mul(t.mul(up,.6),ridge)),.06)); d=t.mul(d,t.add(.10,t.mul(g,1.1)))
    d=t.mul(d,t.mul(t.mr(z,-9.,38.,.0,1.),t.mul(t.m('EXPONENT',t.mul(h,-1/85)),t.mr(z,135.,212.,1.,0.)))); d=t.mul(d,t.val('steam*.62'))
    al=t.sub(1.,t.m('EXPONENT',t.mul(d,-1.))); inc=t.n('ShaderNodeNewGeometry').outputs['Incoming']; L=t.val('steam_light'); C=t.n('ShaderNodeCombineColor',0,(t.mul(L,1.9),t.mul(L,1.93),t.mul(L,2.0)))
    tr=t.n('ShaderNodeBsdfTranslucent',0,(C,inc)); df=t.n('ShaderNodeBsdfDiffuse',0,(C,0.,inc)); s=t.n('ShaderNodeMixShader',0,(.22,tr,df)); out(t,t.n('ShaderNodeMixShader',0,(al,t.n('ShaderNodeBsdfTransparent',0),s))); return m
V=[];F=[];A=[]
for i,(dep,off) in enumerate(((11.,3.),(0.,-4.),(-10.,2.))):
    for(x,z) in((-88,-10),(88,-10),(88,214),(-88,214)): V.append((x,dep,LIQ+z)); A.append((x+off,i+1.,z))
    F.append([4*i+j for j in range(4)])
stm=mesh('soy_steam',V,F,[steam_mat()],cup,attrs=dict(st=A),smoothed=False)
g=D.node_groups.new('soy_steam_face_camera','GeometryNodeTree'); [g.interface.new_socket('Geometry',in_out=io,socket_type='NodeSocketGeometry') for io in('INPUT','OUTPUT')]
t=NT(g); gi=t.n('NodeGroupInput'); go=t.n('NodeGroupOutput'); oi=t.n('GeometryNodeObjectInfo',None,transform_space='RELATIVE'); t.L.new(t.n('GeometryNodeInputActiveCamera',0),oi.inputs['Object']); cx,cy,_=t.sep(oi.outputs['Location']); ang=t.m('ARCTAN2',cx,t.mul(cy,-1.)); rt=t.n('ShaderNodeVectorRotate',0,{'Vector':t.n('GeometryNodeInputPosition',0),'Angle':ang},rotation_type='Z_AXIS'); sp=t.n('GeometryNodeSetPosition',0,{'Geometry':gi.outputs[0],'Position':rt}); t.L.new(sp,go.inputs[0])
stm.modifiers.new('face_camera','NODES').node_group=g
stm.visible_shadow=False; stm.visible_diffuse=False; stm.visible_glossy=False; stm.visible_volume_scatter=False

chk=mesh('cup_shadow_check',[(-200,-125,0),(200,-125,0),(200,125,0),(-200,125,0)],[(0,1,2,3)],[],ctrl,smoothed=False); chk.display_type='WIRE'; chk.hide_render=True; chk['note']='40 x 25 cm tray table outline, never renders; everything of the group lies inside it'
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); lo,hi=np.full(3,9.),np.full(3,-9.); tot=0
for o in col.objects:
    if o.type!='MESH': continue
    e_=o.evaluated_get(dg); me=e_.to_mesh(); co=np.zeros(len(me.vertices)*3,'f4'); me.vertices.foreach_get('co',co); M=np.array(o.matrix_world); w=co.reshape(-1,3)@M[:3,:3].T+M[:3,3]; tot+=len(w); print(f'SIZE {o.name:26s} verts {len(w):7d} mm lo {np.round(w.min(0)*1000,1)} hi {np.round(w.max(0)*1000,1)}'); assert np.isfinite(w).all()
    if o.name not in('soy_steam','cup_shadow_check'): lo=np.minimum(lo,w.min(0)); hi=np.maximum(hi,w.max(0))
print('GROUP mm',np.round(lo*1000,1),np.round(hi*1000,1),'verts',tot); ok=lo[0]>-.2 and hi[0]<.2 and lo[1]>-.125 and hi[1]<.125; print('CHECK fits 400x250:',ok); assert ok
zz=np.linspace(7.6,LIQ,60); print('CHECK liquid ml',round(float(np.trapezoid([np.mean(wall(al,z_,-1)**2)*math.pi for z_ in zz],zz))/1000,1),'brim ml',round(float(np.trapezoid([np.mean(wall(al,z_,-1)**2)*math.pi for z_ in np.linspace(7.6,91,60)],np.linspace(7.6,91,60)))/1000,1))

m,t=mat('test_tray'); mm=t.vm('SCALE',t.n('ShaderNodeTexCoord').outputs['Object']); mm.node.inputs['Scale'].default_value=1000; v=t.noise(mm,scale=1.6,det=3.); sc2=t.noise(t.vm('MULTIPLY',mm,(.02,1.5,1.)),scale=1.,det=3.); sm=t.noise(mm,scale=.03,det=5.,dist=1.)
out(t,prin(t,Base_Color=t.mix(sm,(.30,.30,.29,1),(.38,.375,.36,1)),Roughness=t.add(.30,t.mul(sm,.25)),Normal=t.bump(t.add(t.mul(v,.05),t.mul(t.mr(sc2,.66,.74),-.02)),.001,.8)))
mesh('test_tray',[(-900,-500,0),(900,-500,0),(900,420,0),(-900,420,0)],[(0,1,2,3)],[m],None,smoothed=False,c=stage)
def light(n,loc,tgt,e,size,colr,sy=None): l=D.lights.new(n,'AREA'); l.energy=e; l.size=size; l.color=colr; l.shape='RECTANGLE'; l.size_y=sy or size; o=D.objects.new(n,l); stage.objects.link(o); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
light('key_back',(-.55,.70,.50),(.01,.02,.06),4.2,.14,(1,.74,.46)); light('rim_cold',(.60,.62,.30),(.02,.02,.08),.55,.10,(.62,.80,1),.40); light('fill',(.6,-.9,.7),(0,0,.05),.05,.9,(.70,.82,1))
m,t=mat('test_window'); e=t.n('ShaderNodeEmission',0,((.45,.62,.85,1),.16)); out(t,e); a=np.linspace(0,2*np.pi,48,endpoint=False); wx=np.sign(np.cos(a))*np.abs(np.cos(a))**.6*115; wz=np.sign(np.sin(a))*np.abs(np.sin(a))**.6*165
for cx in(330,-300): mesh('test_window',[(cx,1500,330)]+[(cx+p_,1500,330+q_) for p_,q_ in zip(wx,wz)],[(0,1+i,1+(i+1)%48) for i in range(48)],[m],None,smoothed=False,c=stage)
w=D.worlds.new('dark'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.0012,.0016,.0022,1)
ca=D.cameras.new('test_cam'); co=D.objects.new('test_cam',ca); stage.objects.link(co); sc.camera=co; ca.lens=85; ca.clip_start=.01
def aim(loc,tgt,lens=85,f=11): co.location=loc; co.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); ca.lens=lens; ca.dof.use_dof=True; ca.dof.focus_distance=(Vector(tgt)-Vector(loc)).length-.03; ca.dof.aperture_fstop=f
aim((.05,-.66,.265),(.012,.0,.080),85,8)
sc.render.engine='CYCLES'; sc.cycles.samples=64; sc.cycles.use_denoising=True; sc.cycles.max_bounces=8; sc.cycles.transparent_max_bounces=24; sc.render.resolution_x,sc.render.resolution_y=1920,1080; sc.view_settings.view_transform='AgX'; sc.view_settings.exposure=2.25; sc.view_settings.look='AgX - Medium High Contrast'
sc.frame_set(1); D.orphans_purge(do_recursive=True)
dst=os.path.join(HERE,NAME+'.blend'); bpy.ops.wm.save_as_mainfile(filepath=dst,compress=True); print('SAVED',dst,round(os.path.getsize(dst)/1e6,1),'MB')
