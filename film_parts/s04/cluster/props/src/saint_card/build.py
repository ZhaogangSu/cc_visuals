"""render script"""
import bpy,sys,math,numpy as np
from mathutils import Vector
from mathutils.noise import noise
TX,OUT=sys.argv[sys.argv.index('--')+1:][:2];D=bpy.data
for o in list(D.objects):D.objects.remove(o)
for c in list(D.collections):D.collections.remove(c)
C=D.collections.new('saint_card');bpy.context.scene.collection.children.link(C)
CW,CH,CR,YC=63.5,101.6,3.4,-60.;HOLE=(0.,-5.6,2.1);N1=188;PIT=CW/N1;CORD=.115
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def warp(x,y,film=0):
    u=x/31.75;v=(y-YC)/50.8;z=1.5*v*v-.7*u*u+.8*u*v+.25*np.sin(3.1*v+1.7*u)
    z=z+(1.0+3.0*film)*sm(1.15,2.25,u-v)+(.3+1.5*film)*sm(1.55,2.3,-u-v)
    return z
Z0=float(warp(np.float64(0),np.float64(HOLE[1])));W=lambda x,y,f=0:warp(x,y,f)-Z0
def wn(x,y):
    e=.05;zx=(W(x+e,y)-W(x-e,y))/(2*e);zy=(W(x,y+e)-W(x,y-e))/(2*e);n=np.stack([-zx,-zy,np.ones_like(zx)],-1);n/=np.linalg.norm(n,axis=-1,keepdims=True)
    t=np.stack([np.ones_like(zx),0*zx,zx],-1);t/=np.linalg.norm(t,axis=-1,keepdims=True);return n,t
TOB=lambda P:np.stack([-P[...,0],P[...,2],P[...,1]],-1)
def empty(n,loc,par=None):
    o=D.objects.new(n,None);o.empty_display_size=.01;C.objects.link(o);o.location=loc;o.parent=par;o.rotation_mode='XYZ';return o
SW=empty('圣卡_摆',(0,0,0));TW=empty('圣卡_转',(0,0,-CORD),SW)
def obj(n,P,Fc,mats,par,uv=None,mi=None,at={},conv=True):
    me=D.meshes.new(n);P=np.asarray(P,float);me.from_pydata((TOB(P)*.001 if conv else P*.001).tolist(),[],[tuple(map(int,f)) for f in Fc])
    for m in mats:me.materials.append(m)
    if uv is not None:
        L=me.uv_layers.new(name='UVMap');vi=np.empty(len(me.loops),int);me.loops.foreach_get('vertex_index',vi);L.data.foreach_set('uv',np.asarray(uv,'f4')[vi].ravel())
    if mi is not None:me.polygons.foreach_set('material_index',np.asarray(mi,'i4'))
    for k,v in at.items():
        v=np.asarray(v,'f4');a=me.attributes.new(k,'FLOAT_VECTOR' if v.ndim==2 else 'FLOAT','POINT');a.data.foreach_set('vector' if v.ndim==2 else 'value',v.ravel())
    me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.update();o=D.objects.new(n,me);C.objects.link(o);o.parent=par;return o

def mat(n):
    m=D.materials.new(n);m.use_nodes=True;t=m.node_tree;t.nodes.clear();return m,t
class G:
    def __init__(s,t):s.t=t
    def n(s,k,**kw):
        q=s.t.nodes.new('ShaderNode'+k)
        for a,v in kw.items():setattr(q,a,v)
        return q
    def l(s,a,b):s.t.links.new(a,b)
    def put(s,v,i):
        if hasattr(v,'is_output'):s.l(v,i)
        else:i.default_value=v
    def m(s,op,*a,clamp=False):
        q=s.n('Math',operation=op,use_clamp=clamp)
        for i,v in enumerate(a):s.put(v,q.inputs[i])
        return q.outputs[0]
    def v(s,op,*a):
        q=s.n('VectorMath',operation=op)
        for i,v in enumerate(a):s.put(v,q.inputs['Scale' if op=='SCALE' and i==1 else i])
        return q.outputs['Value' if op in('DOT_PRODUCT','LENGTH') else 'Vector']
    def mix(s,f,a,b):
        q=s.n('Mix',data_type='RGBA');s.put(f,q.inputs[0]);s.put(a,q.inputs[6]);s.put(b,q.inputs[7]);return q.outputs[2]
    def ramp(s,x,a,b,c=0.,d=1.):
        q=s.n('MapRange',interpolation_type='SMOOTHSTEP')
        for i,v in enumerate((x,a,b,c,d)):s.put(v,q.inputs[i])
        return q.outputs[0]
IM={k:D.images.load(f'{TX}/圣卡_{k}.jpg') for k in('圣母','老人','脏')}
for i in IM.values():i.pack()
IM['脏'].colorspace_settings.name='Non-Color'
def tex(g,k,uv):
    q=g.n('TexImage',image=IM[k],extension='EXTEND');g.l(uv,q.inputs[0]);return q.outputs[0]
def dirt(g,uv):
    q=g.n('SeparateColor');g.l(tex(g,'脏',uv),q.inputs[0]);k=g.n('Value',label='脏');k.name='脏';k.outputs[0].default_value=1.
    return [g.m('MULTIPLY',o,k.outputs[0],clamp=True) for o in q.outputs[:3]]
def grime(g,col,sc,oil,du):
    """render script"""
    c=g.mix(g.m('MULTIPLY',sc,.16),col,(.26,.21,.14,1));c=g.mix(g.m('MULTIPLY',oil,.10),c,(.16,.13,.08,1));return g.mix(g.m('MULTIPLY',du,.30),c,(.17,.14,.095,1))
def gloss(g,p,sc,oil,du):
    r=g.m('ADD',g.m('ADD',.11,g.m('MULTIPLY',oil,.34)),g.m('ADD',g.m('MULTIPLY',sc,.30),g.m('MULTIPLY',du,.35)));r=g.m('MINIMUM',r,.75);g.l(r,p.inputs['Coat Roughness']);p.inputs['Coat Weight'].default_value=.85;p.inputs['Coat IOR'].default_value=1.5
    p.inputs['Roughness'].default_value=.55;p.inputs['Specular IOR Level'].default_value=.18

mL,t=mat('圣卡_光栅_LOOK');g=G(t);out=g.n('OutputMaterial');p=g.n('BsdfPrincipled');g.l(p.outputs[0],out.inputs[0])
def att(n):q=g.n('Attribute',attribute_name=n);return q
def world(n):
    q=g.n('VectorTransform',vector_type='VECTOR',convert_from='OBJECT',convert_to='WORLD');g.l(att(n).outputs['Vector'],q.inputs[0]);return g.v('NORMALIZE',q.outputs[0])
fN,fT=world('fN'),world('fT');I=g.n('NewGeometry').outputs['Incoming'];c=g.v('DOT_PRODUCT',I,fN);s=g.v('DOT_PRODUCT',I,fT)
uv=g.n('UVMap',uv_map='UVMap').outputs[0];sx=g.n('SeparateXYZ');g.l(uv,sx.inputs[0]);k=g.m('MULTIPLY',sx.outputs[0],float(N1));col=g.m('FLOOR',k);inl=g.m('SUBTRACT',g.m('SUBTRACT',k,col),.5)
F=g.n('Value',label='透镜焦距/节距');F.name='焦距';F.outputs[0].default_value=.94
PH=g.n('Value',label='圣母正中的视角 tan');PH.name='相位';PH.outputs[0].default_value=-math.tan(math.radians(13.2))
wnz=g.n('TexWhiteNoise',noise_dimensions='1D');g.l(col,wnz.inputs['W'])
big=g.n('TexNoise');g.l(uv,big.inputs[0]);big.inputs['Scale'].default_value=2.2
ph=g.m('MULTIPLY',g.m('SUBTRACT',g.m('DIVIDE',s,g.m('MAXIMUM',c,.12)),PH.outputs[0]),F.outputs[0])
ph=g.m('ADD',ph,g.m('ADD',g.m('MULTIPLY',inl,.075),g.m('ADD',g.m('MULTIPLY',g.m('SUBTRACT',wnz.outputs[0],.5),.045),g.m('MULTIPLY',g.m('SUBTRACT',big.outputs[0],.5),.07))))
cc=g.n('CombineXYZ')
for i,d in enumerate((-.012,0.,.014)):
    w=g.m('ABSOLUTE',g.m('SUBTRACT',g.m('FRACT',g.m('ADD',ph,.5+d)),.5));w=g.ramp(w,.205,.295,.055,.955);w=g.m('ADD',g.m('MULTIPLY',w,g.ramp(c,.10,.34)),g.m('MULTIPLY',.5,g.m('SUBTRACT',1.,g.ramp(c,.10,.34))));g.l(w,cc.inputs[i])
qx=g.m('DIVIDE',g.m('ADD',col,g.m('ADD',.5,g.m('MULTIPLY',inl,.45))),float(N1));cu=g.n('CombineXYZ');g.l(qx,cu.inputs[0]);g.l(sx.outputs[1],cu.inputs[1])
a,b=tex(g,'圣母',cu.outputs[0]),tex(g,'老人',cu.outputs[0]);img=g.v('ADD',g.v('MULTIPLY',a,g.v('SUBTRACT',(1,1,1),cc.outputs[0])),g.v('MULTIPLY',b,cc.outputs[0]))
gr=g.ramp(g.m('ABSOLUTE',inl),.36,.5,1.,.62);img=g.v('SCALE',img,gr)
sc,oil,du=dirt(g,uv);g.l(grime(g,img,sc,oil,du),p.inputs['Base Color']);gloss(g,p,sc,oil,du);g.l(fN,p.inputs['Normal'])

mB,t=mat('圣卡_背_LOOK');g=G(t);out=g.n('OutputMaterial');p=g.n('BsdfPrincipled');g.l(p.outputs[0],out.inputs[0]);uv=g.n('UVMap',uv_map='UVMap').outputs[0]
sc,oil,du=dirt(g,uv);g.l(grime(g,tex(g,'老人',uv),sc,oil,du),p.inputs['Base Color']);gloss(g,p,sc,oil,du)
nz=g.n('TexNoise');g.l(uv,nz.inputs[0]);nz.inputs['Scale'].default_value=7;nz.inputs['Detail'].default_value=3;bp=g.n('Bump');bp.inputs['Strength'].default_value=.25;bp.inputs['Distance'].default_value=.0006;g.l(nz.outputs[0],bp.inputs['Height']);g.l(bp.outputs[0],p.inputs['Coat Normal'])
mE,t=mat('圣卡_纸边_LOOK');g=G(t);out=g.n('OutputMaterial');p=g.n('BsdfPrincipled');g.l(p.outputs[0],out.inputs[0]);p.inputs['Base Color'].default_value=(.23,.155,.075,1);p.inputs['Roughness'].default_value=.9

mF,t=mat('圣卡_塑封_LOOK');g=G(t);out=g.n('OutputMaterial');uv=g.n('UVMap',uv_map='UVMap').outputs[0];sc,oil,du=dirt(g,uv)
mm=att('mm').outputs['Vector'];sx=g.n('SeparateXYZ');g.l(mm,sx.inputs[0]);milk=att('milk').outputs['Fac']
nz=g.n('TexNoise');g.l(mm,nz.inputs[0]);nz.inputs['Scale'].default_value=.33;nz.inputs['Detail'].default_value=5;n0=nz.outputs[0]
tr=g.n('BsdfTransparent');g.l(g.mix(g.ramp(n0,.3,.7),(.86,.73,.42,1),(.70,.52,.24,1)),tr.inputs[0])
df=g.n('BsdfDiffuse');g.l(g.mix(du,g.mix(n0,(.20,.145,.065,1),(.30,.225,.115,1)),(.13,.10,.06,1)),df.inputs[0]);tl=g.n('BsdfTranslucent');tl.inputs[0].default_value=(.40,.27,.10,1);dm=g.n('MixShader');dm.inputs[0].default_value=.4;g.l(df.outputs[0],dm.inputs[1]);g.l(tl.outputs[0],dm.inputs[2])
f=g.m('ADD',g.m('MULTIPLY',milk,g.ramp(n0,.32,.66,.25,1.)),g.m('ADD',g.m('MULTIPLY',du,.55),g.m('ADD',.13,g.m('MULTIPLY',sc,.35))),clamp=True);m1=g.n('MixShader');g.l(f,m1.inputs[0]);g.l(tr.outputs[0],m1.inputs[1]);g.l(dm.outputs[0],m1.inputs[2])
gl=g.n('BsdfAnisotropic');gl.inputs[0].default_value=(1,.97,.9,1);g.l(g.m('ADD',.09,g.m('ADD',g.m('MULTIPLY',oil,.3),g.m('MULTIPLY',sc,.3))),gl.inputs['Roughness']);bp=g.n('Bump');bp.inputs['Strength'].default_value=.35;bp.inputs['Distance'].default_value=.0004;g.l(n0,bp.inputs['Height']);g.l(bp.outputs[0],gl.inputs['Normal'])
fr=g.n('Fresnel');fr.inputs[0].default_value=1.5;g.l(bp.outputs[0],fr.inputs['Normal']);m2=g.n('MixShader');g.l(fr.outputs[0],m2.inputs[0]);g.l(m1.outputs[0],m2.inputs[1]);g.l(gl.outputs[0],m2.inputs[2])
hx,hy,hr=HOLE;dx=g.m('SUBTRACT',sx.outputs[0],hx);dy=g.m('SUBTRACT',sx.outputs[1],hy);dd=g.m('SQRT',g.m('ADD',g.m('MULTIPLY',dx,dx),g.m('MULTIPLY',g.m('MULTIPLY',dy,dy),.86)));hole=g.m('LESS_THAN',dd,hr)

slit=g.m('MULTIPLY',g.m('LESS_THAN',g.m('ABSOLUTE',g.m('ADD',dx,g.m('MULTIPLY',dy,.12))),g.m('MULTIPLY',g.m('SUBTRACT',3.5,dy),.22)),g.m('GREATER_THAN',dy,0.));hole=g.m('MAXIMUM',hole,slit)
t0=g.n('BsdfTransparent');m3=g.n('MixShader');g.l(hole,m3.inputs[0]);g.l(m2.outputs[0],m3.inputs[1]);g.l(t0.outputs[0],m3.inputs[2]);g.l(m3.outputs[0],out.inputs[0])

mC,t=mat('圣卡_细绳_LOOK');g=G(t);out=g.n('OutputMaterial');p=g.n('BsdfPrincipled');g.l(p.outputs[0],out.inputs[0]);fa=att('fade').outputs['Fac'];de=att('deep').outputs['Fac']
g.l(g.mix(de,g.mix(fa,(.105,.022,.020,1),(.27,.150,.105,1)),(.018,.009,.007,1)),p.inputs['Base Color']);p.inputs['Roughness'].default_value=.88;p.inputs['Specular IOR Level'].default_value=.25;p.inputs['Sheen Weight'].default_value=.18;p.inputs['Sheen Tint'].default_value=(.6,.4,.3,1)

def halfh(x,inset=0):
    a=np.clip(np.abs(x)-(CW/2-CR),0,CR);return CH/2-CR+np.sqrt(np.maximum(CR*CR-a*a,0))
def sheet(xs,rows):
    v=np.linspace(-1,1,rows);X=np.repeat(xs[:,None],rows,1);Y=halfh(xs)[:,None]*v[None];return X,Y+YC
def quads(a,b,flip=False,skip=None):
    i,j=np.meshgrid(np.arange(a-1),np.arange(b-1),indexing='ij');k=(i*b+j).ravel()
    if skip is not None:k=k[~skip(i.ravel())]
    q=np.stack([k,k+b,k+b+1,k+1],-1);return q[:,::-1] if flip else q
S0=7;R=.235;of=np.linspace(-.5,.5,S0)*PIT;xs=((np.arange(N1)+.5)*PIT-CW/2)[:,None]+of[None];lh=np.sqrt(R*R-of**2)-math.sqrt(R*R-PIT**2/4)
xs=xs.ravel();X,Y=sheet(xs,27);TH=.46;Z=W(X,Y)+TH+np.tile(lh,N1)[:,None];n,tt=wn(X,Y);uv=np.stack([X/CW+.5,(Y-YC)/CH+.5],-1).reshape(-1,2)
obj('圣卡_光栅面',np.stack([X,Y,Z],-1).reshape(-1,3),quads(N1*S0,27,skip=lambda i:i%S0==S0-1),[mL],TW,uv,at={'fN':TOB(n).reshape(-1,3),'fT':TOB(tt).reshape(-1,3)})
u=np.linspace(-1,1,61);xb=CW/2*np.sign(u)*(1-(1-np.abs(u))**1.35);X,Y=sheet(xb,41);uv=np.stack([.5-X/CW,(Y-YC)/CH+.5],-1).reshape(-1,2)
obj('圣卡_背面',np.stack([X,Y,W(X,Y)],-1).reshape(-1,3),quads(61,41,True),[mB],TW,uv)
def rr(w,h,r,cy,nc=12,ns=22,nl=30):
    """render script"""
    P=[]
    for sx_,sy,a0,m,(ex,ey) in((1,1,0,ns,(-1,0)),(-1,1,90,nl,(0,-1)),(-1,-1,180,ns,(1,0)),(1,-1,270,nl,(0,1))):
        for i in range(nc+1):a=math.radians(a0+90*i/nc);P.append((sx_*(w/2-r)+r*math.cos(a),sy*(h/2-r)+r*math.sin(a)+cy))
        L=(w if ex else h)-2*r;q=P[-1];P+=[(q[0]+ex*L*i/m,q[1]+ey*L*i/m) for i in range(1,m)]
    return np.array(P)
def ringq(nr,n):return np.array([(i*n+j,(i+1)*n+j,(i+1)*n+(j+1)%n,i*n+(j+1)%n) for i in range(nr-1) for j in range(n)])
E=rr(CW,CH,CR,YC);n=len(E);P=np.concatenate([np.c_[E,W(E[:,0],E[:,1])+z] for z in(-.005,.15,.32,TH+.01)]);obj('圣卡_纸边',P,ringq(4,n)[:,::-1],[mE],TW)

TOP,BOT=-1.6,YC-CH/2-4.6;FC=(TOP+BOT)/2;FH=TOP-BOT;FW=72.2
rings=[];milk=[]
def ring(w,h,r,cy,z,f,mk,wave=0.):
    q=rr(w,h,r,cy);zz=W(q[:,0],q[:,1],f)+z
    if wave:zz+=wave*np.array([noise((x*.085,y*.085,3.7))*1.5+.35*noise((x*.3,y*.3,9.1)) for x,y in q])*sm(-9,-22,q[:,1])
    rings.append(np.c_[q,zz]);milk.append(np.full(len(q),mk))
iw,ih=CW-4.4,CH-4.4
ring(CW-1.2,CH-1.2,CR-.4,YC,-.03,0,.05);ring(CW+.2,CH+.2,CR+.1,YC,-.06,.0,.35);ring(CW+1.6,CH+1.6,CR+.6,YC,.05,.25,.75)
ring(FW-2.6,FH-2.6,4.2,FC,.0,.7,.12,.5);ring(FW-.3,FH-.3,5.2,FC,-.02,1,.25,.9);ring(FW,FH,5.3,FC,.10,1,.6,.9);ring(FW-.06,FH-.06,5.3,FC,.20,1,.6,.9);ring(FW-.4,FH-.4,5.2,FC,.28,1,.25,.9)
ring(FW-2.6,FH-2.6,4.2,FC,.30,.7,.12,.5);ring(CW+2.0,CH+2.0,CR+.8,YC,.32,.25,.75);ring(CW+.5,CH+.5,CR+.2,YC,.72,.1,.5);ring(CW-.6,CH-.6,CR-.2,YC,.80,.05,.2)
ring(iw+1.2,ih+1.2,3.2,YC,.72,.1,.10);ring(iw+.1,ih+.1,3.,YC,.80,.22,.35);ring(iw,ih,3.,YC,.74,.22,.8);ring(iw+.1,ih+.1,3.,YC,.68,.22,.6)
P=np.concatenate(rings);uv=np.stack([P[:,0]/76+.5,(P[:,1]-FC)/122+.5],-1);mk=np.concatenate(milk);dh=np.hypot(P[:,0]-HOLE[0],P[:,1]-HOLE[1]);mk=np.clip(mk+.0*dh,0,1)
o=obj('圣卡_塑封',P,ringq(len(rings),n)[:,::-1],[mF],TW,uv,at={'mm':P,'milk':mk})

a=np.linspace(0,2*math.pi,41)[:-1];ks=[];B=np.linspace(0,2*math.pi,9)[:-1]
for q in a:
    if .32*math.pi<q<.68*math.pi:rr_=0
    r0=HOLE[2]*(1.02+.03*math.sin(3*q))
    for b_ in B:ks.append((HOLE[0]+(r0+.13+.16*math.cos(b_))*math.cos(q),HOLE[1]+(r0+.13+.16*math.cos(b_))*math.sin(q)/.93,.15+.30*math.sin(b_)))
P=np.array(ks);P[:,2]+=W(P[:,0],P[:,1]);Fq=[(i*8+j,(i+1)%40*8+j,(i+1)%40*8+(j+1)%8,i*8+(j+1)%8) for i in range(40) if not 7<=i<=12 for j in range(8)]
obj('圣卡_孔口',P,np.array(Fq)[:,::-1],[mF],TW,np.stack([P[:,0]/76+.5,(P[:,1]-FC)/122+.5],-1),at={'mm':np.tile([99.,99.,0],(len(P),1)),'milk':np.full(len(P),.75)})

rng=np.random.default_rng(7)
def cr(K,step=.32):
    K=np.array(K,float);K=np.vstack([2*K[0]-K[1],K,2*K[-1]-K[-2]]);Q=[]
    for i in range(1,len(K)-2):
        for t in np.linspace(0,1,24,endpoint=False):Q.append(.5*((2*K[i])+(-K[i-1]+K[i+1])*t+(2*K[i-1]-5*K[i]+4*K[i+1]-K[i+2])*t*t+(-K[i-1]+3*K[i]-3*K[i+1]+K[i+2])*t**3))
    Q.append(K[-2]);Q=np.array(Q);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))];m=max(4,int(d[-1]/step));s=np.linspace(0,d[-1],m);return np.stack([np.interp(s,d,Q[:,i]) for i in range(3)],-1),s
def cord(n,paths,par,fuzz=260,conv=False,fray=()):
    V=[];Fc=[];fd=[];dp=[]
    for pi,K in enumerate(paths):
        Q,s=cr(K);T=np.gradient(Q,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True);u=np.cross(T[0],(.3,.9,.2));u/=np.linalg.norm(u);U=[]
        for t in T:u=u-t*u.dot(t);u=u/np.linalg.norm(u);U.append(u)
        U=np.array(U);Vv=np.cross(T,U)
        for k in range(3):
            th=2*math.pi*(s/3.4+k/3)+.35*np.sin(s*.7+pi);open_=np.zeros(len(s))
            if pi in fray:open_=np.clip((s-(s[-1]-2.6))/2.6,0,1)**1.3
            ro=.315*(1+3.2*open_);ce=Q+ro[:,None]*(np.cos(th)[:,None]*U+np.sin(th)[:,None]*Vv);rad=.325*(1-.55*open_);b0=len(V)
            for i in range(len(s)):
                for j in range(6):
                    a=2*math.pi*j/6;d=math.cos(a)*U[i]+math.sin(a)*Vv[i];V.append(ce[i]+rad[i]*d);x=d.dot(math.cos(th[i])*U[i]+math.sin(th[i])*Vv[i]);dp.append(np.clip(.42-.62*x,0,.9))
                    fd.append(np.clip(.52+.9*noise((ce[i][0]*.09,ce[i][1]*.09,ce[i][2]*.05+pi*3)) +.25*x,0,1))
            for i in range(len(s)-1):
                for j in range(6):Fc.append((b0+i*6+j,b0+i*6+(j+1)%6,b0+(i+1)*6+(j+1)%6,b0+(i+1)*6+j))
        for _ in range(int(fuzz*s[-1]/100)):
            i=rng.integers(1,len(s)-1);a=rng.uniform(0,6.283);d=math.cos(a)*U[i]+math.sin(a)*Vv[i];l=rng.uniform(.5,1.9);bd=T[i]*rng.uniform(-.8,.8)+rng.normal(0,.35,3);A=Q[i]+d*.55;w=T[i]*.022
            m1=A+d*l*.55+bd*l*.3;e=A+d*l*.8+bd*l;b0=len(V);V+=[A-w,A+w,m1+w*.7,m1-w*.7,e];Fc+=[(b0,b0+1,b0+2,b0+3),(b0+3,b0+2,b0+4)];fd+=[.85]*5;dp+=[.1]*5
    return obj(n,V,Fc,[mC],par,at={'fade':fd,'deep':dp},conv=conv)
def knot(c,R_=1.35,r_=.72,rot=0.,sq=1.,n=26,span=.93):
    """render script"""
    P=[]
    for i in range(n):
        t=2*math.pi*(i/(n-1)*span+.02);x=(R_+r_*math.cos(3*t))*math.cos(2*t);y=r_*1.05*math.sin(3*t);z=(R_+r_*math.cos(3*t))*math.sin(2*t)*sq;P.append((c[0]+x*math.cos(rot)-y*math.sin(rot),c[1]+x*math.sin(rot)+y*math.cos(rot),c[2]+z))
    return P

top=[(5.6,.3,-11.)]+[(7.74*math.cos(a),.25*math.cos(a),8.68*math.sin(a)) for a in np.radians(np.linspace(-16,196,15))]+[(-5.6,-.3,-11.)]
kz=-24.;kb=-CORD*1000+1.6
def leg(sgn):
    L=[]
    for z in np.arange(kz-2.2,kb+1.6,-2.6):
        a=2*math.pi*(z/17.)+(0 if sgn>0 else math.pi);r=.62+.25*noise((z*.11,5,1));dx=.45*noise((z*.05,2,2))*math.sin(math.pi*(z-kz)/(kb-kz));L.append((r*math.cos(a)+dx,r*math.sin(a),z))
    return L
A=leg(1);Bk=leg(-1);cord('圣卡_绳',[[(0,0,kb+.4)]+A[::-1]+[(.7,.2,kz+.8)]+top+[(-.7,-.2,kz+.8)]+Bk+[(0,0,kb+.4)],
    knot((0,0,kz),1.25,.75,.5,.95)+[(2.2,1.2,kz-2.2),(3.0,1.6,kz-5.2),(3.3,1.3,kz-8.)],knot((0,0,kz-.7),1.2,.7,2.2,.9),
    knot((0,0,kb),1.5,.8,1.1,1.)+[(-1.9,.9,kb-1.2),(-3.1,1.5,kb-3.8),(-3.4,1.9,kb-7.0)],knot((0,0,kb-.3),1.35,.75,2.7,.9)+[(1.8,.8,kb+.6),(2.9,1.2,kb-.6),(3.5,1.5,kb-3.4)]],SW,fray=(1,3,4))

lp=[(.25*math.sin(a),-2.75-3.1*math.cos(a),1.9*math.sin(a)+.15) for a in np.linspace(math.pi*1.02,math.pi*2.98,17)]
cord('圣卡_孔绳',[lp],TW,conv=True)
for o in C.objects:
    if o.type=='MESH':print('件',o.name,len(o.data.polygons),[round(v*1000,1) for v in o.dimensions])
bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True)
