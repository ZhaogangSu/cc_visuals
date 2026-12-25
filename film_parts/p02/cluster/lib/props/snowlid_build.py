"""render script"""
import bpy,bmesh,sys,os,math,random,tempfile
import numpy as np
from mathutils import Vector,Matrix
A=sys.argv[sys.argv.index('--')+1:];CASKET,ROSES,OUT=A[:3]
HERE=os.path.dirname(os.path.abspath(__file__));SETS=os.path.join(HERE,'..','..','sets')
SCAN='/opt/work/w15/dl/'
D=bpy.data;TMP=tempfile.mkdtemp();Z0=.6065;CUT=-.30
for o in list(D.objects):D.objects.remove(o)
S=bpy.context.scene;S.render.fps=30
def coll(n,p):c=D.collections.new(n);p.children.link(c);return c
C=coll('prop_snowlid',S.collection);CL=coll('prop_snowlid_灯',C);CF=coll('prop_snowlid_飘雪',C)
SRC=D.collections.new('snowlid_种子件')
ROOT=D.objects.new('SNOWLID_ROOT',None);C.objects.link(ROOT);ROOT.empty_display_size=.05
def put(o,c=C,p=ROOT):c.objects.link(o);o.parent=p;return o
RNG=np.random.default_rng(1255)

def h2(i,j,s):
    n=(i.astype(np.int64)*374761393+j.astype(np.int64)*668265263+s*1274126177)&0xffffffff;n=((n^(n>>13))*1274126177)&0xffffffff;n=n^(n>>16);return (n&0xffffff)/0xffffff
def vn(x,y,f,s):
    x=x*f+s*17.31;y=y*f-s*9.17;i=np.floor(x);j=np.floor(y);u=x-i;v=y-j;u=u*u*u*(u*(6*u-15)+10);v=v*v*v*(v*(6*v-15)+10)
    return (h2(i,j,s)*(1-u)+h2(i+1,j,s)*u)*(1-v)+(h2(i,j+1,s)*(1-u)+h2(i+1,j+1,s)*u)*v
def fb(x,y,f,s,o=4,g=.5):
    r=0;a=1;t=0
    for k in range(o):r=r+a*vn(x*math.cos(k)+y*math.sin(k),y*math.cos(k)-x*math.sin(k),f,s+k*7);t+=a;a*=g;f*=2.03
    return r/t
def ss(a,b,x):t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def lid(x,y):
    return -.1235*(1-(1-np.clip(np.abs(x)/.3265,0,1)**2.5)*(1-np.clip(np.abs(y)/1.0265,0,1)**8))
_im=D.images.load(SCAN+'snow_02_displacement.jpg');_im.colorspace_settings.name='Non-Color';_w,_h=_im.size;SD=np.array(_im.pixels[:],dtype=np.float32).reshape(_h,_w,-1)[...,0];D.images.remove(_im)
SD=SD-SD.mean()
def scan(x,y,tile):
    u=(x/tile%1)*_w;v=(y/tile%1)*_h;i=u.astype(int)%_w;j=v.astype(int)%_h;a=u-np.floor(u);b=v-np.floor(v);I=(i+1)%_w;J=(j+1)%_h
    return (SD[j,i]*(1-a)+SD[j,I]*a)*(1-b)+(SD[J,i]*(1-a)+SD[J,I]*a)*b
STROKE=[((-.080,-.205),(.105,-.222),.034),((-.062,-.140),(.140,-.168),.040),((-.045,-.078),(.135,-.098),.038),((.005,-.028),(.095,-.045),.026)]
def wiped(x,y):
    d=np.full(np.shape(x),9.)
    for (ax,ay),(bx,by),r in STROKE:
        vx,vy=bx-ax,by-ay;t=np.clip(((x-ax)*vx+(y-ay)*vy)/(vx*vx+vy*vy),0,1);d=np.minimum(d,np.hypot(x-ax-t*vx,y-ay-t*vy)-r*(1-.22*t))
    return d+.016*(fb(x,y,38,3)-.5)+.007*(fb(x,y,170,4)-.5)
FING=[((-.135,-.176),(-.075,-.196),.0052),((-.166,-.146),(-.066,-.170),.0068),((-.158,-.121),(-.060,-.150),.0064),((-.122,-.103),(-.055,-.124),.0047)]
def snow(x,y):
    s=.0088+.0075*(fb(x,y,8,11)-.5)+.0050*(fb(x,y,33,12)-.5)+.020*scan(x+.13,y+.4,.75)+.0016*(fb(x,y,120,13)-.5)
    e=np.abs(x)+.030*(fb(x,y,14,14)-.5);s=s*(1-ss(.262,.318,e))-.006*ss(.55,.68,fb(x,y,21,15))*ss(.17,.27,np.abs(x))
    s=s*(1-ss(.985,1.02,np.abs(y)+.03*(fb(x,y,14,16)-.5)))
    d=wiped(x,y);n=fb(x,y,75,17);s=s*ss(-.001,.0085,d)+.0052*np.exp(-((d-.0105)/.0062)**2)*ss(.30,.72,n)*(1-.5*ss(-.27,-.29,y))
    for (ax,ay),(bx,by),r in FING:
        vx,vy=bx-ax,by-ay;t=np.clip(((x-ax)*vx+(y-ay)*vy)/(vx*vx+vy*vy),0,1);b_=.010*np.sin(t*2.6+ay*90)*t*(1-t)*2;q=np.hypot(x-ax-t*vx+.006*(fb(x,y,60,91)-.5),y-ay-t*vy-b_+.007*(fb(x,y,85,92)-.5))/(r*(.62+.55*t)*(.72+.56*fb(x,y,48,93)));e_=(.35+.65*ss(0,.55,t))*(.65+.7*ss(.3,.6,fb(x,y,110,94)));s=s*(1-np.clip(e_,0,.97)*np.exp(-q**4))+.0021*np.exp(-((q-1.4)/.33)**2)*ss(.38,.68,fb(x,y,95,95))*ss(.0,.012,d)
    s=s-.0046*ss(.34,.66,fb(x,y*.2,16,96))*np.exp(-((y-.030-.0024*(fb(x,y,55,97)-.5))/(.0022+.004*fb(x,y,40,98)))**2)
    k=ss(0,.0025,s);s=s+k*(.0009*(fb(x,y,520,18,3)-.5)+.0005*(vn(x,y,1100,19)-.5))
    return s-.00035
def grey(x,y,s):
    d=wiped(x,y);g=.90*(1-ss(.0004,.0032,s))+.60*(1-ss(.002,.009,d))+.12*(1-ss(.008,.024,d))+.22*ss(.62,.76,fb(x,y,26,23));return np.clip(g*(.55+.9*fb(x,y,90,24)),0,1)
def ice(x,y):
    d=wiped(x,y);f=(fb(x,y,30,31,4)-.50)*1.5+.34*np.exp(-((d+.002)/.011)**2)-.10-.25*ss(.004,.02,d)
    for k,(x0,y0,w) in enumerate(((.128,-.105,.0050),(.142,-.172,.0036),(.112,-.045,.0042),(-.105,-.200,.0036))):
        sg=1 if x0>0 else -1;L_=.10+.03*k;t=(x-x0)*sg/L_;c=y0+.012*(fb(x*0+k,x,22,40+k)-.5)+.004*np.sin(x*90+k);w_=w*(.75+.5*fb(x,x*0+k,60,50+k))*(1+.9*np.exp(-((t-1)/.07)**2));f=np.maximum(f,np.where((t>-.15)&(t<1.12),((1-((y-c)/w_)**2)*.55-1.2*ss(1.03,1.12,t)-1.2*ss(.05,-.15,t)),-1))
    return .00085*np.tanh(f*5)*(.7+.6*fb(x,y,55,33))+.00010*(fb(x,y,240,34)-.5)
def rim(x,y):
    d=wiped(x,y);w=.0035+.0125*ss(.36,.68,fb(x,y,42,35,3))+.0022*(fb(x,y,190,36,2)-.5);u=d+w;return np.where(d>.007,-.001,np.where(u>0,.00095*np.sqrt(np.clip(1-(1-np.clip(u/.0042,0,1))**2,0,1)),np.maximum(u*.5,-.001)))

def mk(n):
    m=D.materials.new(n);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();return m,nt.nodes,nt.links
def P_(N,**k):
    b=N.new('ShaderNodeBsdfPrincipled')
    for a,v in k.items():b.inputs[a.replace('_',' ')].default_value=v
    return b
def noise(N,L,sc,det=3,v=None,rough=.55):
    n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;n.inputs['Roughness'].default_value=rough
    if v is None:v=N.new('ShaderNodeTexCoord').outputs['Object']
    L.new(v,n.inputs[0]);return n.outputs[0]
def rng(N,L,x,a,b,c,d):
    r=N.new('ShaderNodeMapRange');L.new(x,r.inputs[0])
    for i,v in enumerate((a,b,c,d)):r.inputs[i+1].default_value=v
    return r.outputs[0]
def mixc(N,L,f,a,b):
    m=N.new('ShaderNodeMix');m.data_type='RGBA'
    for s,k in((f,0),(a,6),(b,7)):
        if hasattr(s,'links'):L.new(s,m.inputs[k])
        else:m.inputs[k].default_value=s
    return m.outputs[2]
def attr(N,n):a=N.new('ShaderNodeAttribute');a.attribute_name=n;return a.outputs['Fac']
WHITE,GREY=(.89,.94,1.,1),(.47,.51,.56,1)
def m_snow():
    m,N,L=mk('snowlid_雪');o=N.new('ShaderNodeOutputMaterial');b=P_(N,Subsurface_Weight=1.,Subsurface_Scale=.0032,Roughness=.62,Specular_IOR_Level=.35,IOR=1.31);b.inputs['Subsurface Radius'].default_value=(1.,.92,.80)
    g=attr(N,'grey');L.new(mixc(N,L,g,WHITE,GREY),b.inputs['Base Color']);q=N.new('ShaderNodeMath');q.operation='MULTIPLY';L.new(rng(N,L,g,.25,1,.66,.16),q.inputs[0]);L.new(rng(N,L,noise(N,L,2100,1),.62,.67,1.,.2),q.inputs[1]);L.new(q.outputs[0],b.inputs['Roughness'])
    bp=N.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.55;bp.inputs['Distance'].default_value=.0004;L.new(noise(N,L,2600,3),bp.inputs['Height']);L.new(bp.outputs[0],b.inputs['Normal']);L.new(b.outputs[0],o.inputs[0]);return m
def shadowless(N,L,sh,o,k):
    lp=N.new('ShaderNodeLightPath');t=N.new('ShaderNodeBsdfTransparent');q=N.new('ShaderNodeMath');q.operation='MULTIPLY';L.new(lp.outputs['Is Shadow Ray'],q.inputs[0]);q.inputs[1].default_value=k;x=N.new('ShaderNodeMixShader');L.new(q.outputs[0],x.inputs[0]);L.new(sh,x.inputs[1]);L.new(t.outputs[0],x.inputs[2]);L.new(x.outputs[0],o.inputs[0])
def m_grain():
    m,N,L=mk('snowlid_雪粒');o=N.new('ShaderNodeOutputMaterial');oi=N.new('ShaderNodeObjectInfo');b=P_(N,Roughness=.34,IOR=1.31,Transmission_Weight=.42);L.new(mixc(N,L,_inst(N,'grey'),(.92,.96,1.,1),(.60,.64,.69,1)),b.inputs['Base Color']);shadowless(N,L,b.outputs[0],o,.45);return m
def _inst(N,n):a=N.new('ShaderNodeAttribute');a.attribute_type='INSTANCER';a.attribute_name=n;return a.outputs['Fac']
def m_ice(n,white,rough,k=.85):
    m,N,L=mk(n);o=N.new('ShaderNodeOutputMaterial');g=P_(N,Base_Color=(.93,.965,.98,1),Roughness=rough,IOR=1.31,Transmission_Weight=1.);w=P_(N,Base_Color=(.80,.84,.88,1),Roughness=.6);x=N.new('ShaderNodeMixShader')
    L.new(rng(N,L,noise(N,L,420,4),.50,.72,white*.15,white),x.inputs[0]);bp=N.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.25;bp.inputs['Distance'].default_value=.0003;L.new(noise(N,L,260,3),bp.inputs['Height']);L.new(bp.outputs[0],g.inputs['Normal']);L.new(g.outputs[0],x.inputs[1]);L.new(w.outputs[0],x.inputs[2]);shadowless(N,L,x.outputs[0],o,k);return m
def m_flake():
    m,N,L=mk('snowlid_雪花');o=N.new('ShaderNodeOutputMaterial');a=N.new('ShaderNodeBsdfDiffuse');t=N.new('ShaderNodeBsdfTranslucent');g=N.new('ShaderNodeBsdfGlossy');g.inputs['Roughness'].default_value=.18
    for q in(a,t):q.inputs[0].default_value=(.9,.93,.97,1)
    x=N.new('ShaderNodeMixShader');x.inputs[0].default_value=.55;L.new(a.outputs[0],x.inputs[1]);L.new(t.outputs[0],x.inputs[2]);y=N.new('ShaderNodeMixShader');y.inputs[0].default_value=.30;L.new(x.outputs[0],y.inputs[1]);L.new(g.outputs[0],y.inputs[2]);shadowless(N,L,y.outputs[0],o,.4);return m
def m_soot():
    m,N,L=mk('snowlid_雪上煤屑');o=N.new('ShaderNodeOutputMaterial');b=P_(N,Base_Color=(.018,.016,.014,1),Roughness=.8);L.new(b.outputs[0],o.inputs[0]);return m
def m_wet():
    m,N,L=mk('snowlid_化水边');o=N.new('ShaderNodeOutputMaterial');b=P_(N,Base_Color=(.97,.985,.99,1),Roughness=.025,IOR=1.33,Transmission_Weight=1.);bp=N.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.10;bp.inputs['Distance'].default_value=.0003;L.new(noise(N,L,140,2),bp.inputs['Height']);L.new(bp.outputs[0],b.inputs['Normal']);shadowless(N,L,b.outputs[0],o,.92);return m
WET=m_wet()
def m_petal():
    m,N,L=mk('snowlid_白瓣');o=N.new('ShaderNodeOutputMaterial');tc=N.new('ShaderNodeAttribute');tc.attribute_name='pd';sp=N.new('ShaderNodeSeparateXYZ');L.new(tc.outputs['Vector'],sp.inputs[0]);c=mixc(N,L,rng(N,L,sp.outputs[1],0,.16,.55,0),(.93,.935,.92,1),(.80,.84,.62,1));b=P_(N,Roughness=.42,Specular_IOR_Level=.35);L.new(c,b.inputs['Base Color']);t=N.new('ShaderNodeBsdfTranslucent');L.new(c,t.inputs[0])
    mp=N.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(46,3.5,1);L.new(tc.outputs['Vector'],mp.inputs[0]);bp=N.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.35;bp.inputs['Distance'].default_value=.0003;L.new(noise(N,L,1.,3,mp.outputs[0]),bp.inputs['Height']);L.new(bp.outputs[0],b.inputs['Normal']);L.new(bp.outputs[0],t.inputs['Normal']);x=N.new('ShaderNodeMixShader');x.inputs[0].default_value=.46;L.new(b.outputs[0],x.inputs[1]);L.new(t.outputs[0],x.inputs[2]);L.new(x.outputs[0],o.inputs[0]);return m
PETAL=m_petal();SNOW,GRAIN,FILM,SHARD,FLAKE,SOOT=m_snow(),m_grain(),m_ice('snowlid_水渍冰',.55,.07),m_ice('snowlid_冰碴',.75,.12,.7),m_flake(),m_soot()

with D.libraries.load(CASKET) as (a,b):b.objects=['LID_HEAD_SHELL','LID_FOOT_SHELL']
HS,FS=b.objects
for o in(HS,FS):o.parent=None;o.matrix_parent_inverse=Matrix();o.rotation_euler=(0,0,0);o.scale=(1,1,1);o.location=(-.351,0,.437-Z0)
BZ=HS.data.materials[0];BZ.name='snowlid_青铜'
def half(o,name,keep):
    n=o.copy();n.data=o.data.copy();n.name=n.data.name=name;b=bmesh.new();b.from_mesh(n.data)
    bmesh.ops.bisect_plane(b,geom=b.verts[:]+b.edges[:]+b.faces[:],dist=1e-6,plane_co=(0,CUT,0),plane_no=(0,1,0),clear_inner=keep=='back',clear_outer=keep=='front');b.to_mesh(n.data);b.free();return put(n)
half(HS,'SL_LID_BACK','back');half(HS,'SL_FRONT_LID','front');D.objects.remove(HS);FS.name=FS.data.name='SL_LID_FOOT';put(FS)

BX=(-.24,.26,-.46,.04);W_=1280
gx,gy=np.meshgrid(np.linspace(BX[0],BX[1],W_),np.linspace(BX[2],BX[3],W_));_d=wiped(gx,gy);_i=ice(gx,gy)
rime=ss(.47,.70,fb(gx,gy,60,61,5,.62))*(.25+.75*np.exp(-np.clip(-_d,0,1)/.010))*ss(.30,.55,fb(gx,gy,900,62,2))
f=(fb(gx,gy,24,63,3)-.5)*30;ring=np.exp(-((f-np.round(f))/.045)**2)*ss(.45,.65,fb(gx,gy,17,64))+.8*np.exp(-(_i/.00006)**2)
a_=-.12;sx,sy=gx*math.cos(a_)-gy*math.sin(a_),gx*math.sin(a_)+gy*math.cos(a_)
smear=ss(.46,.70,fb(sx*.045,sy,310,65,3))*ss(.35,.62,fb(gx,gy,20,66))
px=np.ones((W_,W_,4),np.float32);px[...,0]=np.clip(rime,0,1);px[...,1]=np.clip(ring,0,1);px[...,2]=np.clip(smear,0,1)
im=D.images.new('snowlid_mask',W_,W_,alpha=False);im.colorspace_settings.name='Non-Color';im.pixels.foreach_set(px.ravel());im.filepath_raw=TMP+'/m.jpg';im.file_format='JPEG';im.save(quality=88);D.images.remove(im);im=D.images.load(TMP+'/m.jpg');im.name='snowlid_mask';im.colorspace_settings.name='Non-Color';im.pack()
nt=BZ.node_tree;N,L=nt.nodes,nt.links;out=next(n for n in N if n.type=='OUTPUT_MATERIAL');old=out.inputs[0].links[0].from_socket
tc=N.new('ShaderNodeTexCoord');mp=N.new('ShaderNodeMapping');mp.vector_type='POINT';sc=1/(BX[1]-BX[0]);mp.inputs['Scale'].default_value=(sc,sc,1);mp.inputs['Location'].default_value=((-.351-BX[0])*sc,-BX[2]*sc,0);L.new(tc.outputs['Object'],mp.inputs[0]);ti=N.new('ShaderNodeTexImage');ti.image=im;ti.extension='CLIP';L.new(mp.outputs[0],ti.inputs[0]);sp=N.new('ShaderNodeSeparateColor');L.new(ti.outputs[0],sp.inputs[0])
bs=next(n for n in N if n.type=='BSDF_PRINCIPLED' and n.inputs['Base Color'].is_linked);cs=bs.inputs['Base Color'].links[0].from_socket;ml=N.new('ShaderNodeMix');ml.data_type='RGBA';ml.blend_type='MULTIPLY';ml.inputs[0].default_value=1;L.new(cs,ml.inputs[6]);ml.inputs[7].default_value=(.40,.47,.36,1);L.new(ml.outputs[2],bs.inputs['Base Color'])
fr=P_(N,Base_Color=(.70,.74,.78,1),Roughness=.55);f1=rng(N,L,sp.outputs[0],0,1,0,.42);f2=rng(N,L,sp.outputs[1],0,1,0,.16);f3=rng(N,L,sp.outputs[2],0,1,0,.06);q=f1
for z in(f2,f3):mm=N.new('ShaderNodeMath');mm.operation='ADD';mm.use_clamp=True;L.new(q,mm.inputs[0]);L.new(z,mm.inputs[1]);q=mm.outputs[0]
x=N.new('ShaderNodeMixShader');L.new(q,x.inputs[0]);L.new(old,x.inputs[1]);L.new(fr.outputs[0],x.inputs[2]);L.new(x.outputs[0],out.inputs[0])

def field(name,x0,x1,y0,y1,h,fn,mat,lo,hole=None,g=False,sink=0,c=C):
    nx,ny=round((x1-x0)/h)+1,round((y1-y0)/h)+1;X,Y=np.meshgrid(np.linspace(x0,x1,nx),np.linspace(y0,y1,ny));T=fn(X,Y);keep=T>lo;k=keep[:-1,:-1]|keep[1:,:-1]|keep[:-1,1:]|keep[1:,1:]
    if hole:a,b,e,d=hole;cx,cy=(X[:-1,:-1]+X[1:,1:])/2,(Y[:-1,:-1]+Y[1:,1:])/2;k&=~((cx>a)&(cx<b)&(cy>e)&(cy<d))
    j,i=np.nonzero(k);v=j*nx+i;F=np.stack([v,v+1,v+nx+1,v+nx],1);u,inv=np.unique(F,return_inverse=True);F=inv.reshape(F.shape).astype(np.int32);Z=lid(X,Y)+np.maximum(T,-.0012)-sink;V=np.stack([X,Y,Z],-1).reshape(-1,3)[u].astype(np.float32)
    me=D.meshes.new(name);me.vertices.add(len(V));me.vertices.foreach_set('co',V.ravel());me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.ravel());me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,F.size,4,dtype=np.int32));me.polygons.foreach_set('use_smooth',np.ones(len(F),bool));me.update(calc_edges=True)
    if g:q=me.attributes.new('grey','FLOAT','POINT');q.data.foreach_set('value',grey(X,Y,T).ravel()[u].astype(np.float32))
    me.materials.append(mat);o=put(D.objects.new(name,me),c);print(name,len(V),'点');return o
NX0,NX1,NY1=-.20,.24,.10;NF=-.44
field('SL_SNOW_BACK',NX0,NX1,CUT,NY1,.0009,snow,SNOW,-.0002,g=True)
field('SL_FRONT_SNOW',NX0,NX1,NF,CUT,.0011,snow,SNOW,-.0002,g=True)
field('SL_SNOW_FAR',-.34,.34,CUT,1.04,.004,snow,SNOW,-.0004,hole=(NX0,NX1,CUT-1,NY1-.004),g=True,sink=.0002)
field('SL_FRONT_SNOW_FAR',-.34,.34,-1.04,CUT,.004,snow,SNOW,-.0004,hole=(NX0,NX1,NF+.004,CUT+1),g=True,sink=.0002)
field('SL_ICE_FILM',-.20,.25,CUT+.001,.028,.0009,lambda x,y:np.where((snow(x,y)>.0012)|(rim(x,y)>.0002),-.001,ice(x,y)),FILM,-.00015)
field('SL_WET_RIM',-.16,.20,CUT+.001,.030,.0007,rim,WET,-.00025)

xs=np.arange(-.33,.33,.0007);sv=np.maximum(snow(xs,xs*0+CUT),0);K=9;V=[];F=[];gg=[]
for i,(x_,s_) in enumerate(zip(xs,sv)):
    z=float(lid(np.array(x_),np.array(CUT)))
    for k in range(K):u=k/(K-1);V.append((x_,CUT-.0007*(vn(np.array(x_),np.array(u*s_),900,71)-.5)*(0<k<K-1),z+s_*u-.0002*(k==0)));gg.append(min(1,.75*(1-u)**2+.25*float(fb(np.array(x_),np.array(u*s_),300,72,2))))
    if i and (s_>0 or sv[i-1]>0):F+=[((i-1)*K+k,i*K+k,i*K+k+1,(i-1)*K+k+1) for k in range(K-1)]
me=D.meshes.new('SL_SNOW_FACE');me.from_pydata(V,[],F);me.shade_smooth();q=me.attributes.new('grey','FLOAT','POINT');q.data.foreach_set('value',np.array(gg,np.float32));me.materials.append(SNOW);put(D.objects.new('SL_SNOW_FACE',me))

def src(n,V,F,m,c):me=D.meshes.new(n);me.from_pydata([tuple(map(float,v)) for v in V],[],F);me.materials.append(m);o=D.objects.new(n,me);c.objects.link(o);return o
def ico(sub,r=1.):
    b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=sub,radius=r);b.verts.ensure_lookup_table();V=np.array([v.co[:] for v in b.verts]);F=[tuple(v.index for v in f.verts) for f in b.faces];b.free();return V,F
R=random.Random(55);GR=D.collections.new('snowlid_粒');SH=D.collections.new('snowlid_碴');CR=D.collections.new('snowlid_晶');CLU=D.collections.new('snowlid_团');SO=D.collections.new('snowlid_屑');AG=D.collections.new('snowlid_絮')
for c in(GR,SH,CR,CLU,SO,AG):SRC.children.link(c)
def lump(V,a,s):
    q=np.random.default_rng(s);o=np.zeros(len(V))
    for _ in range(9):w=q.normal(size=3)*1.9;o+=np.sin(V@w+q.uniform(0,6.3))
    return V*(1+a*o/9*2.2)[:,None]*q.uniform(.72,1.25,3)
Vi,Fi=ico(2)
for k in range(8):
    if k<6:V=lump(Vi,.30,k);o=src(f'粒{k}',V,Fi,GRAIN,GR);o.data.shade_smooth()
    else:
        V=np.concatenate([lump(Vi,.25,40+k*5+i)*.66+np.array([R.uniform(-.8,.8) for _ in range(3)]) for i in range(3)]);o=src(f'粒{k}',V,[tuple(a+i*len(Vi) for a in f) for i in range(3) for f in Fi],GRAIN,GR);o.data.shade_smooth()
for k in range(7):
    q=np.random.default_rng(100+k);b=bmesh.new()
    for p in q.normal(size=(13,3))*np.array([1.,q.uniform(.45,.8),q.uniform(.22,.5)]):b.verts.new(p/max(1.,np.linalg.norm(p)))
    bmesh.ops.convex_hull(b,input=b.verts[:]);[b.verts.remove(v) for v in b.verts[:] if not v.link_faces];bmesh.ops.bevel(b,geom=b.edges[:],offset=.05,segments=1,affect='EDGES');me=D.meshes.new(f'碴{k}');b.to_mesh(me);b.free();me.materials.append(SHARD);SH.objects.link(D.objects.new(f'碴{k}',me))
def dendrite(s,br=5,t=.022):
    q=random.Random(s);V=[];F=[]
    def bar(a,b,w0,w1):
        d=(b-a);n=Vector((-d.y,d.x,0)).normalized();i=len(V)
        for p,w in((a,w0),(b,w1)):
            for sg in(1,-1):
                for z in(t,-t):V.append(p+n*w*sg+Vector((0,0,z)))
        F.extend([(i,i+4,i+6,i+2),(i+1,i+3,i+7,i+5),(i,i+1,i+5,i+4),(i+2,i+6,i+7,i+3),(i+4,i+5,i+7,i+6)])
    L=[(.18+.76*(j+q.uniform(0,.6))/br,q.uniform(.16,.46)) for j in range(br)]
    for a in range(6):
        an=a*math.pi/3;u=Vector((math.cos(an),math.sin(an),0));e=q.uniform(.80,1.);bar(Vector((0,0,0)),u*e,.055,.022)
        for r,l in L:
            if q.random()<.13 or r>e:continue
            for sg in(1,-1):v=Vector((math.cos(an+sg*math.pi/3),math.sin(an+sg*math.pi/3),0));bar(u*r,u*r+v*l*(1.15-r)*1.2,.036,.014)
    return V,F
for k in range(5):V,F=dendrite(300+k,4+k%3);src(f'晶{k}',V,F,FLAKE,CR)
for k in range(5):
    V,F=[],[];q=random.Random(400+k)
    for j in range(q.randint(5,9)):
        v,f=dendrite(420+k*10+j,3,.03);M=Matrix.Translation((q.gauss(0,.42),q.gauss(0,.42),q.gauss(0,.34)))@Matrix.Rotation(q.uniform(0,6),4,Vector((q.gauss(0,1),q.gauss(0,1),q.gauss(0,1))))@Matrix.Scale(q.uniform(.35,.72),4);i=len(V);V+=[M@x for x in v];F+=[tuple(a+i for a in g) for g in f]
    src(f'絮{k}',V,F,FLAKE,AG)
V1,F1=ico(1)
for k in range(5):
    q=np.random.default_rng(500+k);V=[];F=[];sh=np.array([1,q.uniform(.65,.95),q.uniform(.5,.75)])
    for j in range(360):
        p=q.normal(size=3);p=p/np.linalg.norm(p)*q.uniform(.55,1.)**.5*(.72+.34*math.sin(p[0]*3+k)*math.cos(p[1]*4))*sh;i=len(V);V+=list(lump(V1,.3,int(q.integers(1e6)))*q.uniform(.07,.15)+p);F+=[tuple(a+i for a in f) for f in F1]
    src(f'团{k}',V,F,GRAIN,CLU).data.shade_smooth()
for k in range(3):V=lump(V1,.45,600+k);src(f'屑{k}',V,F1,SOOT,SO)

def scatter_group(n,col,tilt,seed):
    g=D.node_groups.new(n,'GeometryNodeTree');g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');N,L=g.nodes,g.links;i=N.new('NodeGroupInput');o=N.new('NodeGroupOutput');I=N.new('GeometryNodeInstanceOnPoints');c=N.new('GeometryNodeCollectionInfo');c.inputs['Collection'].default_value=col;c.inputs['Separate Children'].default_value=True;c.inputs['Reset Children'].default_value=True
    L.new(i.outputs[0],I.inputs['Points']);L.new(c.outputs[0],I.inputs['Instance']);I.inputs['Pick Instance'].default_value=True
    r=N.new('FunctionNodeRandomValue');r.data_type='INT';[setattr(s,'default_value',v) for s,v in zip([s for s in r.inputs if s.type=='INT' and s.name in('Min','Max')],(0,len(col.objects)-1))];r.inputs['Seed'].default_value=seed;L.new(next(s for s in r.outputs if s.type=='INT'),I.inputs['Instance Index'])
    v=N.new('FunctionNodeRandomValue');v.data_type='FLOAT_VECTOR';a=[s for s in v.inputs if s.type=='VECTOR'];a[0].default_value=(-tilt,-tilt,0);a[1].default_value=(tilt,tilt,6.2832);v.inputs['Seed'].default_value=seed+1;L.new(next(s for s in v.outputs if s.type=='VECTOR'),I.inputs['Rotation'])
    s=N.new('GeometryNodeInputNamedAttribute');s.data_type='FLOAT';s.inputs['Name'].default_value='sz';L.new(s.outputs[0],I.inputs['Scale']);L.new(I.outputs[0],o.inputs[0]);return g
PX,PY,PR=.018,-.125,math.radians(-13)
def under(x,y,m=0.):
    a=(x-PX)*math.cos(PR)+(y-PY)*math.sin(PR);b=-(x-PX)*math.sin(PR)+(y-PY)*math.cos(PR);return (np.abs(a)<.0385+m)&(np.abs(b)<.082+m)
_x,_y=np.meshgrid(np.linspace(-.08,.12,400),np.linspace(-.22,-.03,400));_z=(lid(_x,_y)+np.maximum(np.maximum(ice(_x,_y),snow(_x,_y)),0))[under(_x,_y)];PZ=float(np.sort(_z)[-60]);print('手机底 z(毫米)',round(PZ*1000,2))
def scatter(name,Pn,sz,col,tilt,seed,gr=None):
    Pn=np.asarray(Pn);sz=np.asarray(sz);q=~(under(Pn[:,0],Pn[:,1],.0003)&(Pn[:,2]+sz>PZ));Pn,sz=Pn[q],sz[q];gr=None if gr is None else np.asarray(gr)[q]
    sz=np.round(sz/2e-5)*2e-5;Pn=np.round(Pn/3e-5)*3e-5;gr=None if gr is None else np.round(gr*12)/12
    me=D.meshes.new(name);me.vertices.add(len(Pn));me.vertices.foreach_set('co',np.asarray(Pn,np.float32).ravel());a=me.attributes.new('sz','FLOAT','POINT');a.data.foreach_set('value',np.asarray(sz,np.float32))
    if gr is not None:a=me.attributes.new('grey','FLOAT','POINT');a.data.foreach_set('value',np.asarray(gr,np.float32))
    o=put(D.objects.new(name,me));m=o.modifiers.new('撒','NODES');k='snowlid_撒_'+col.name[8:]+str(tilt);m.node_group=D.node_groups.get(k) or scatter_group(k,col,tilt,seed);print(name,len(Pn));return o
def cand(n,x0,x1,y0,y1):return RNG.uniform(x0,x1,n),RNG.uniform(y0,y1,n)
def on(x,y):s=snow(x,y);return s,lid(x,y)+np.maximum(s,0)
def grains(name,n,box,mean,front=False):
    x,y=cand(n,*box);s,z=on(x,y);d=wiped(x,y);st=ss(.58,.74,fb(x*.12-y*.02,y,260,81,2))
    p=np.where(s>0,1.,np.maximum(.85*np.exp(np.minimum(d,0)/.0035),.30*st)*(np.abs(x)<.30));k=RNG.random(n)<p;x,y,s,z=x[k],y[k],s[k],z[k];r=np.where(s>0,mean,mean*.72)*np.exp(RNG.normal(0,.42,len(x)));r=np.minimum(r,mean*3);z=z+np.where(s>0,RNG.uniform(-.55,.55,len(x)),.45)*r
    return scatter(name,np.stack([x,y,z],1),r,GR,3.1416,7,np.clip(grey(x,y,s)*np.where(s>0,1,.25)+RNG.normal(0,.08,len(x)),0,1))
grains('SL_GRAINS',330000,(NX0,NX1,CUT+.0004,NY1),.00030);grains('SL_FRONT_GRAINS',95000,(NX0,NX1,NF,CUT-.0004),.00036)
grains('SL_GRAINS_FAR',60000,(-.32,.32,NY1,.62),.00075);grains('SL_FRONT_GRAINS_FAR',26000,(-.32,.32,-.80,NF),.00075)
n=30000;x=RNG.uniform(-.32,.32,n);s=snow(x,x*0+CUT);k=s>.0003;x,s=x[k],s[k];u=RNG.random(len(x));r=.00027*np.exp(RNG.normal(0,.4,len(x)));scatter('SL_FACE_GRAINS',np.stack([x,CUT+RNG.uniform(-.0001,.0005,len(x)),lid(x,x*0+CUT)+s*u],1),r,GR,3.1416,7,np.clip(.8*(1-u)**2+RNG.normal(.05,.1,len(x)),0,1))
x,y=cand(9000,NX0,NX1,CUT+.002,NY1);s,z=on(x,y);k=(s>.0004)|(RNG.random(len(x))<.10);x,y,z=x[k],y[k],z[k];scatter('SL_CRYSTALS',np.stack([x,y,z+.0004],1),RNG.uniform(.0005,.0013,len(x)),CR,.75,11)
x,y=cand(16000,-.19,.23,CUT+.003,.06);d=wiped(x,y);s,z=on(x,y);k=RNG.random(len(x))<np.where(d>0,.30*np.exp(-d/.010),.24*np.exp(d/.009)+.012);x,y,z=x[k],y[k],z[k];r=np.minimum(.00105*np.exp(RNG.normal(0,.55,len(x))),.0042);scatter('SL_ICE_BITS',np.stack([x,y,z+r*.22],1),r,SH,.5,13)
x,y=cand(5000,-.19,.23,CUT+.006,.08);d=wiped(x,y);s,z=on(x,y);k=RNG.random(len(x))<np.where(d>-.004,.34*np.exp(-np.abs(d-.003)/.007),.006);x,y,z=x[k],y[k],z[k];r=np.minimum(.0021*np.exp(RNG.normal(0,.45,len(x))),.0055);scatter('SL_CLUMPS',np.stack([x,y,z+r*.30],1),r,CLU,.6,17,np.clip(RNG.normal(.25,.15,len(x)),0,1))
x,y=cand(420,-.30,.30,CUT+.002,.30);s,z=on(x,y);k=s>.001;scatter('SL_SOOT',np.stack([x[k],y[k],z[k]+.0002],1),.00011*np.exp(RNG.normal(0,.4,k.sum())),SO,3.1416,19)

V,F=ico(3);V=V[:,:]*np.array([1,1,.62]);BD=D.collections.new('snowlid_珠');SRC.children.link(BD)
for k in range(4):src(f'珠{k}',lump(V,.09,700+k),F,FILM,BD).data.shade_smooth()
x,y=cand(5200,-.20,.31,CUT+.004,.025);s=snow(x,y);d=wiped(x,y);k=(s<=0)&(ice(x,y)<0)&(rim(x,y)<0)&(RNG.random(len(x))<.30+.5*(np.abs(x)>.2));x,y=x[k],y[k];r=np.minimum(.00055*np.exp(RNG.normal(0,.62,len(x))),.0028);scatter('SL_DROPS',np.stack([x,y,lid(x,y)+r*.05],1),r,BD,.05,23)

pp=D.objects.new('PHONE_POS',None);put(pp);pp.location=(PX,PY,PZ);pp.rotation_euler.z=math.radians(-13);pp.empty_display_size=.04
with D.libraries.load(ROSES) as (a,b):b.objects=['PETAL_01','PETAL_05','PETAL_07','PETAL_11','PETAL_13','PETAL_02']
for i,(o,(x,y,rz,tx,ty,sk)) in enumerate(zip(b.objects,((-.088,-.168,2.2,.05,.10,.0006),(-.132,-.075,.6,-.12,.06,.0022),(.122,-.055,4.0,.02,-.08,.0004),(-.045,.012,1.1,.10,.0,.0018),(.168,-.232,5.2,.06,-.26,.0015),(-.150,-.262,3.3,.0,.12,.0018)))):
    o.name=f'SL_PETAL_{i}';put(o);o.data.materials[0]=PETAL;o.rotation_euler=(tx,ty,rz);o.scale=(1,1,1);o.location=(0,0,0);M=o.rotation_euler.to_matrix();Q=np.array([M@v.co for v in o.data.vertices]);zz=np.maximum(snow(Q[:,0]+x,Q[:,1]+y),0)+lid(Q[:,0]+x,Q[:,1]+y);dz=np.sort(zz-Q[:,2])[-int(len(Q)*.06)];o.location=(x,y,float(dz)-sk*.5)
with D.libraries.load(os.path.join(SETS,'coffin_p02.blend')) as (a,b):b.objects=['CF_ROSARY']
o=b.objects[0]
if o:
    o.name=o.data.name='SL_ROSARY';put(o);o.matrix_parent_inverse=Matrix();o.location=(0,0,0);me=o.data;V=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',V);V=V.reshape(-1,3);V[:,2]-=Z0;V[:,0]+=.006;p=list(range(len(V)))
    def fd(a):
        while p[a]!=a:p[a]=p[p[a]];a=p[a]
        return a
    for e in me.edges:a,b_=fd(e.vertices[0]),fd(e.vertices[1]);p[a]=b_
    g=np.array([fd(i) for i in range(len(V))])
    for k in np.unique(g):q=g==k;c=V[q].mean(0);i=np.argmin(V[q][:,2]);w=V[q][i];V[q,2]+=float(lid(w[0],w[1])+max(0,snow(w[0],w[1])*.45))-w[2]-.0001
    me.vertices.foreach_set('co',V.ravel());me.update();print('念珠',len(np.unique(g)),'件')
    for m in me.materials:m.name='snowlid_'+m.name

def fall_group():
    g=D.node_groups.new('snowlid_飘雪','GeometryNodeTree');I_=g.interface;I_.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');I_.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    for n,t,v in(('大小','NodeSocketFloat',1.),('留下几成','NodeSocketFloat',1.),('风','NodeSocketVector',(-.22,-.10,0)),('时间偏移','NodeSocketFloat',0.),('镜头前空出','NodeSocketFloat',.14)):s=I_.new_socket(n,in_out='INPUT',socket_type=t);s.default_value=v
    N,L=g.nodes,g.links;gi=N.new('NodeGroupInput');go=N.new('NodeGroupOutput')
    def M(op,a,b=None,c=None):
        n=N.new('ShaderNodeMath');n.operation=op
        for i,v in enumerate((a,b,c)):
            if v is not None:(L.new(v,n.inputs[i]) if hasattr(v,'links') else setattr(n.inputs[i],'default_value',v))
        return n.outputs[0]
    def VM(op,a,b=None,sc=None):
        n=N.new('ShaderNodeVectorMath');n.operation=op;L.new(a,n.inputs[0])
        if b is not None:(L.new(b,n.inputs[1]) if hasattr(b,'links') else setattr(n.inputs[1],'default_value',b))
        if sc is not None:L.new(sc,n.inputs['Scale'])
        return n.outputs['Value' if op in('LENGTH','DISTANCE') else 'Vector']
    def at(n,t='FLOAT'):a=N.new('GeometryNodeInputNamedAttribute');a.data_type=t;a.inputs['Name'].default_value=n;return next(s for s in a.outputs if s.enabled)
    tm=M('ADD',N.new('GeometryNodeInputSceneTime').outputs['Seconds'],gi.outputs['时间偏移']);H=2.4;v=at('v');ph=at('ph')
    left=M('SUBTRACT',H,M('FLOORED_MODULO',M('ADD',M('MULTIPLY',tm,v),ph),H))
    sec=M('DIVIDE',left,v);w=VM('SCALE',gi.outputs['风'],sc=M('MULTIPLY',sec,-1.));sw=M('MULTIPLY',at('am'),1.);a=M('ADD',M('MULTIPLY',tm,at('fr')),M('MULTIPLY',ph,9.))
    cx=N.new('ShaderNodeCombineXYZ');L.new(M('MULTIPLY',M('SINE',a),sw),cx.inputs[0]);L.new(M('MULTIPLY',M('COSINE',M('MULTIPLY',a,.83)),sw),cx.inputs[1]);L.new(left,cx.inputs[2]);off=VM('ADD',w,cx.outputs[0]);sp=N.new('GeometryNodeSetPosition');L.new(gi.outputs['Geometry'],sp.inputs[0]);L.new(off,sp.inputs['Offset'])
    pos=N.new('GeometryNodeInputPosition').outputs[0];cam=N.new('GeometryNodeInputActiveCamera');oi=N.new('GeometryNodeObjectInfo');oi.transform_space='RELATIVE';L.new(cam.outputs[0],oi.inputs['Object']);far=M('GREATER_THAN',VM('DISTANCE',pos,oi.outputs['Location']),gi.outputs['镜头前空出'])

    z_=N.new('GeometryNodeSwitch') if False else None
    k=M('MULTIPLY',M('MINIMUM',1.,M('DIVIDE',left,.05)),M('MINIMUM',1.,M('DIVIDE',M('SUBTRACT',H,left),.05)));keep=M('LESS_THAN',at('rk'),gi.outputs['留下几成'])
    cap=N.new('GeometryNodeStoreNamedAttribute');cap.inputs['Name'].default_value='k';L.new(gi.outputs['Geometry'],cap.inputs['Geometry']);L.new(M('MULTIPLY',k,keep),next(s for s in cap.inputs if s.name=='Value' and s.enabled));L.new(cap.outputs[0],sp.inputs[0])
    c=N.new('GeometryNodeCollectionInfo');c.inputs['Collection'].default_value=AG;c.inputs['Separate Children'].default_value=True;c.inputs['Reset Children'].default_value=True;I=N.new('GeometryNodeInstanceOnPoints');L.new(sp.outputs[0],I.inputs['Points']);L.new(c.outputs[0],I.inputs['Instance']);I.inputs['Pick Instance'].default_value=True
    r=N.new('FunctionNodeRandomValue');r.data_type='INT';[setattr(s,'default_value',v_) for s,v_ in zip([s for s in r.inputs if s.type=='INT' and s.name in('Min','Max')],(0,4))];L.new(next(s for s in r.outputs if s.type=='INT'),I.inputs['Instance Index'])
    rr=N.new('ShaderNodeCombineXYZ')
    for i,f_ in enumerate((1.,.7,.45)):L.new(M('ADD',M('MULTIPLY',ph,7.+i*5),M('MULTIPLY',a,f_)),rr.inputs[i])
    L.new(rr.outputs[0],I.inputs['Rotation']);L.new(M('MULTIPLY',M('MULTIPLY',at('sz'),gi.outputs['大小']),M('MULTIPLY',at('k'),far)),I.inputs['Scale']);L.new(I.outputs[0],go.inputs[0]);return g
n=3000;x,y=cand(n,-1.3,1.2,-1.3,1.9);z=np.where((np.abs(x)<.33)&(np.abs(y)<1.03),lid(x,y)+.008,-.58);me=D.meshes.new('SL_FALL');me.vertices.add(n);me.vertices.foreach_set('co',np.stack([x,y,z],1).astype(np.float32).ravel())
for k,v in dict(v=RNG.uniform(.65,1.15,n),ph=RNG.uniform(0,2.4,n),am=RNG.uniform(.006,.035,n),fr=RNG.uniform(1.,3.2,n),rk=RNG.random(n),sz=np.minimum(.0017*np.exp(RNG.normal(0,.38,n)),.0042)).items():a=me.attributes.new(k,'FLOAT','POINT');a.data.foreach_set('value',v.astype(np.float32))
o=put(D.objects.new('SL_FALL',me),CF);m=o.modifiers.new('飘雪','NODES');m.node_group=fall_group()

def area(n,loc,e,col,size,to=(0,-.1,0)):l=D.lights.new(n,'AREA');l.energy=e;l.color=col;l.size=size;l.shape='DISK';o=put(D.objects.new(n,l),CL);o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();return o
area('SL_街灯',(1.5,1.25,.85),26,(1.,.66,.36),.16);area('SL_天光',(-1.0,-.8,2.4),15,(.50,.70,1.),2.2)
S.world=D.worlds.new('snowlid_夜');S.world.use_nodes=True;S.world.node_tree.nodes['Background'].inputs[0].default_value=(0,0,0,1)
for i in D.images:
    if i.name.startswith('ROSE_petal') and i.size[0]>2048:i.scale(2048,2048);i.filepath_raw=TMP+'/petal.jpg';i.file_format='JPEG';i.save(quality=90);i.unpack(method='REMOVE') if i.packed_file else None;i.filepath=TMP+'/petal.jpg';i.reload();i.pack()
D.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True);bpy.ops.file.pack_all()
print('贴图',[(i.name,i.size[:],i.packed_file and i.packed_file.size) for i in D.images]);bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT),compress=True);print('存好',OUT,round(os.path.getsize(OUT)/1e6,1),'MB')
