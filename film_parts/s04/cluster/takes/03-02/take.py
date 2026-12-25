
import bpy,bmesh,os,sys,math,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.join(HERE,'..','..','lib'))
import s03,look
TEX=os.path.join(s03.ROOT,'tex','snow')
D=bpy.data;N=435;S=s03.scene(N);FPS=30.
S.view_settings.look='AgX - Medium High Contrast';S.view_settings.exposure=-.35
S.cycles.max_bounces=8;S.cycles.transparent_max_bounces=16;S.cycles.volume_bounces=0
COL=D.collections.new('T0302');S.collection.children.link(COL)
rng=np.random.default_rng(302)
def link(o):COL.objects.link(o);return o
def sm(a,b,x):
    t=np.clip((np.asarray(x,float)-a)/(b-a),0,1);return t*t*(3-2*t)
_L=np.random.default_rng(9).random((256,256))
def noise2(x,y,sc,octv=3,ro=.5,seed=0):
    """render script"""
    out=0.;amp=1.;tot=0.
    for k in range(octv):
        X=x/sc*2**k+37.7*k+seed*11.3;Y=y/sc*2**k+91.1*k+seed*5.9;i=np.floor(X).astype(int);j=np.floor(Y).astype(int);u=X-i;v=Y-j;u=u*u*(3-2*u);v=v*v*(3-2*v)
        a=_L[i&255,j&255];b=_L[(i+1)&255,j&255];c=_L[i&255,(j+1)&255];d=_L[(i+1)&255,(j+1)&255]
        out=out+amp*((a*(1-u)+b*u)*(1-v)+(c*(1-u)+d*u)*v);tot+=amp;amp*=ro
    return (out/tot-.5)*2
def mesh(name,V,F,mat=None,smooth=True):
    """render script"""
    me=D.meshes.new(name);me.vertices.add(len(V));me.vertices.foreach_set('co',np.asarray(V,'f').ravel());k=F.shape[1]
    me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.astype('i').ravel());me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,F.size,k,dtype='i'))
    me.update(calc_edges=True);me.polygons.foreach_set('use_smooth',np.full(len(F),smooth))
    if mat:me.materials.append(mat)
    return link(D.objects.new(name,me))
def lin(idb):s03.interp(idb,'LINEAR')
def show_from(o,f0):
    for f,h in((0,True),(f0,False)):o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
    for c in s03.curves(o):
        if c.data_path=='hide_render':
            for k in c.keyframe_points:k.interpolation='CONSTANT'

DO=300;CL=339;GO=345;CUT=238;ACC=2.55;YE=3.64
def car(f):
    t=max(0,(f-GO)/FPS);d=.5*ACC*t*t;return d,.0125*d*d,.025*d

CAR=dict(root='HEARSE_ROOT',body='HEARSE_BODY',driver='DOOR_FL',wheels=('WHEEL_FL','WHEEL_FR','WHEEL_RL','WHEEL_RR'),radius=.3815,
    wx=.81,wf=-1.46,wr=2.24,hood=('HOOD','FENDER_L','FENDER_R','COWL'),nose=('HF_',),plate=('HF_plate_white','HF_plate_ink'))
def car_rig(C):
    """render script"""
    R=math.radians;H=link(D.objects.new('T_DRIVE',None));o=D.objects[C['root']];o.parent=H;o.matrix_parent_inverse.identity()
    for f in range(GO-1,N+3):
        d,x,a=car(f);H.location=(x,-d,0);H.rotation_euler=(0,0,math.atan(a));H.keyframe_insert('location',frame=f);H.keyframe_insert('rotation_euler',frame=f)
    lin(H)
    for n in C['wheels']:
        w=D.objects[n];w.rotation_mode='XYZ';r0=w.rotation_euler.x
        for f in range(GO-1,N+3):w.rotation_euler.x=r0-car(f)[0]/C['radius'];w.keyframe_insert('rotation_euler',index=0,frame=f)
        lin(w)
    SP=D.objects[C['body']];SP.rotation_mode='XYZ';z=SP.location.z
    s03.key(SP,'location',[(f,z+v) for f,v in((1,0),(DO+13,0),(DO+21,-.036),(DO+27,-.014),(DO+33,-.026),(CL,-.021),(GO,-.020),(GO+14,-.012),(N,-.018))],index=2)
    s03.key(SP,'rotation_euler',[(1,0),(DO+13,0),(DO+21,R(-1.5)),(DO+28,R(-.45)),(DO+34,R(-.95)),(CL+2,R(-.7)),(N,R(-.5))],index=1)
    s03.key(SP,'rotation_euler',[(1,0),(GO-1,0),(GO+12,R(.9)),(GO+40,R(.5)),(N,R(.45))],index=0)
    q=D.objects[C['driver']];q.rotation_mode='XYZ';s03.key(q,'rotation_euler',[(f,R(a)) for f,a in((1,0),(DO,0),(DO+3,-7),(DO+18,-61),(DO+22,-59),(DO+27,-59),(CL-2,-9),(CL,0))],index=2)
    for k,kv in dict(drl=[(1,.5)],tail=[(1,.25),(CL,.25),(CL+1,1),(N,1)],brake=[(1,0),(CL,0),(CL+1,1),(GO+3,1),(GO+5,0)],head=[(1,0),(CL+1,0),(CL+3,1)],plate=[(1,0),(CL+1,0),(CL+3,1)],
                     salt=[(1,.8)],wet=[(1,.35)],dust=[(1,.12)],wear=[(1,.15)],frost=[(1,.55)]).items():
        for f,v in kv:o[k]=float(v);o.keyframe_insert(f'["{k}"]',frame=f)
    lin(o);return H,SP
H,SPRUNG=car_rig(CAR)
S.frame_set(1)

X0,X1,Y0,Y1=-1.3,6.3,-15.6,10.0
bv=BVHTree.FromObject(D.objects['road'],bpy.context.evaluated_depsgraph_get())
gx=np.arange(X0-.1,X1+.15,.05);gy=np.arange(Y0-.1,Y1+.15,.05);RZ=np.empty((len(gx),len(gy)))
for i,x in enumerate(gx):
    for j,y in enumerate(gy):
        h=bv.ray_cast(Vector((x,y,1)),Vector((0,0,-1)));RZ[i,j]=h[0].z if h[0] else -.02
def rz(x,y):
    u=np.clip((x-gx[0])/.05,0,len(gx)-1.001);v=np.clip((y-gy[0])/.05,0,len(gy)-1.001);i=u.astype(int);j=v.astype(int);u=u-i;v=v-j
    return (RZ[i,j]*(1-u)+RZ[i+1,j]*u)*(1-v)+(RZ[i,j+1]*(1-u)+RZ[i+1,j+1]*u)*v
def tex(name):
    im=D.images.load(os.path.join(TEX,name+'.jpg'));w,h=im.size;a=np.empty(w*h*4,'f');im.pixels.foreach_get(a);a=a.reshape(h,w,4)[:,:,0].astype(float);D.images.remove(im)
    lo,hi=np.percentile(a,[2,98]);return np.clip((a-lo)/(hi-lo),0,1.15)
D3,D2=tex('snow_03_disp'),tex('snow_02_disp')
def samp(A,x,y,size):
    h,w=A.shape;u=(x/size%1)*w;v=(y/size%1)*h;i=np.floor(u).astype(int);j=np.floor(v).astype(int);a=u-i;b=v-j;i0,i1,j0,j1=i%w,(i+1)%w,j%h,(j+1)%h
    return (A[j0,i0]*(1-a)+A[j0,i1]*a)*(1-b)+(A[j1,i0]*(1-a)+A[j1,i1]*a)*b
RUT=((2.45,.05,1.7,.9),(4.05,.05,1.7,.9),(3.02,.16,4.1,.55),(4.72,.16,4.1,.55),(1.98,.22,2.9,.35),(1.30,.10,2.2,.70))
def ruts(x,y,l3):
    dep=0.;rid=0.
    for c,a,ph,k in RUT:
        v=np.abs(x-c-a*np.sin(y*.21+ph)-.04*noise2(x*0,y,1.1,2,.5,31));g=k*((1-sm(-4.5,-3.7,y)) if c==1.30 else 1)*np.clip(.75+.55*noise2(x*.3,y,1.7,2,.5,int(c*10)),0,1.2)
        dep=dep+g*(1-sm(.085,.15,v));rid=rid+g*np.exp(-((v-.215)/.062)**2)
    return np.clip(dep,0,1.2),np.clip(rid,0,1.3)
def base(x,y,dirt=False):
    """render script"""
    x,y=np.asarray(x,float),np.asarray(y,float);l3=samp(D3,x+.31*y*.02,y,1.75);l2=samp(D2,y+.7,x,2.6)
    path=np.exp(-((x-.28)/.42)**2)*sm(-15,-11,y)*(1-sm(-3,-2.2,y))+np.exp(-((x-1.5)/.36)**2)*sm(-3.4,-2.6,y)*(1-sm(.6,1.2,y));path=np.clip(path,0,1)
    big=noise2(x,y,1.3,3,.55);l2b=samp(D2,x*1.3+.4,y*1.3+.9,1.9);d=.0290+.0080*big+.0075*(l2-.5)+.0040*(l2b-.5)+.0085*path+.0007*noise2(x,y,.022,2,.6,5)
    wild=np.clip(sm(.35,.75,noise2(x,y,.8,2,.5,41))*(1-path),0,1);d=d+.014*wild*(l3-.35)
    d=d-(1-.93*path)*.050*sm(.02,.42,noise2(x,y,.74,4,.58,33)+.12*noise2(x,y,.06,3,.6,34))
    dep,rid=ruts(x,y,l3);d=d*(1-np.clip(dep,0,1))-.004*np.clip(dep,0,1)+.004*dep*(l3>.72)+rid*(.010+.034*np.maximum(l3-.22,0))
    berm=np.exp(-((x+1.27)/.16)**2);d=d+berm*(.012+.05*l3)
    q=np.maximum(np.abs(x)-1.0,np.abs(y-.65)-3.05)+.028*noise2(x,y,.30,3,.6,4)
    k=sm(-.02,.10,q);rm=np.exp(-((q-.11)/.06)**2);d=(d+.004*rm*(.4+l3))*k-.006*(1-k)
    e=np.minimum(np.minimum(x-X0+.5,X1-x),np.minimum(y-Y0,Y1-y))+.25*noise2(x,y,.5,3,.6,6);d=d-.02*(1-sm(.0,.75,e));d=np.where(d>0,d*d/(d+.0035),d);d=np.maximum(d,-.007)
    if not dirt:return d
    g=np.clip(.62*rid*(.5+.8*(1-l3))+.7*berm+.30*sm(-.1,.5,noise2(x,y,.45,3,.6,35))+.55*dep,0,1);return d,g

STEP=[];y=-11.78;f=-83.;k=0
while y<-3.35:
    side=-1 if k%2 else 1;cx=.48-.030*k+.05*math.sin(k*1.1);STEP.append([f,cx+side*.085,y,side*-7+2*rng.normal(),side]);y+=.715+.03*rng.normal();f+=18.2+rng.normal()*.8;k+=1
cx=.48-.030*k;side=-1 if k%2 else 1
STEP+=[[f,cx+side*.10,-2.98,side*-6,side],[f+17,cx-side*.10,-2.955,side*8,-side]]

STEP+=[list(q) for q in((206,.62,-3.12,-62,-1),(222,1.13,-3.02,-48,1),(238,1.42,-2.42,-6,-1),(252,1.66,-1.78,2,1),(265,1.44,-1.10,6,-1),(277,1.64,-.42,4,1),(288,1.50,.22,38,-1),(296,1.62,.50,70,1))]
STEP=[s for s in STEP if s[0]>-40]
print('脚印',[(round(s[0]),round(float(s[1]),2),round(float(s[2]),2)) for s in STEP])
import footprints as FPR;from types import SimpleNamespace
def foot(x,y,s,h,k):
    """render script"""
    a=math.radians(s[3]);dx,dy=x-s[1],y-s[2];u=-dx*math.sin(a)+dy*math.cos(a);g=np.random.default_rng(300+k)
    F=SimpleNamespace(X=x,Y=y,nx=x+3.1*k,ny=y,T=np.array(h,'f8'),P=np.zeros(h.shape),W=np.zeros(h.shape),slush=.75,snow=.02)
    FPR._stamp(F,s[1],s[2],math.pi/2+a,s[4],'sneaker',.31,.044,g.uniform(.62,1.),g.uniform(.0,.05),g.uniform(.45,.9),...)
    e=1-sm(-.045,.02,u);return h+(F.T-h)*e,F.T,F.P

fs=np.arange(GO,N+4,.5);TR=[]
for wx,wy in((s*CAR['wx'],y) for y in(CAR['wf'],CAR['wr']) for s in(1,-1)):
    P=[]
    for f in fs:
        d,x,a=car(f);a=math.atan(a);P.append((x+wx*math.cos(a)-wy*math.sin(a),-d+wx*math.sin(a)+wy*math.cos(a),f))
    P=np.array(P);TR.append((P[::-1,1],P[::-1,0],P[::-1,2]))
def tyre(x,y,tr,h):
    v=x-np.interp(y,tr[0],tr[1]);e=np.abs(v)-.118+.004*noise2(x,y,.05,2,.6,21);m=1-sm(-.006,.008,e);on=sm(tr[0][0]-.05,tr[0][0]+.02,y)*(1-sm(tr[0][-1]-.02,tr[0][-1]+.05,y))
    rib=(np.abs(np.abs(v)-.040)<.006)|(np.abs(np.abs(v)-.078)<.005)|(np.abs(v)<.005);sipe=(((y+np.abs(v)*.6)/.032)%1)<.24
    fl=-.0048+.0075*rib+.0065*(sipe&(np.abs(v)>.045))+.002*noise2(x,y,.03,2,.6,22);rim=.0075*np.exp(-((e-.013)/.012)**2)*(1+.6*noise2(x,y,.05,2,.6,23))*sm(0,.006,h)
    return h+on*((np.minimum(fl,h)-h)*m+rim)
T=.4;nx,ny=int(round((X1-X0)/T)),int(round((Y1-Y0)/T));EV={}
for i in range(nx):
    for j in range(ny):
        x,y=X0+(i+.5)*T,Y0+(j+.5)*T;L=[(s[0],'f',s) for s in STEP if abs(x-s[1])<T/2+.20 and abs(y-s[2])<T/2+.22]
        for tr in TR:
            if tr[0][0]-T<y<tr[0][-1]+T/2 and abs(x-np.interp(y,tr[0],tr[1]))<T/2+.19 and (base(x+np.array([-.2,0,.2,.2,-.2]),y+np.array([-.2,0,.2,-.2,.2]))>-.002).any():L.append((float(np.interp(y,tr[0],tr[2])),'t',tr))
        if L:EV[(i,j)]=sorted(L,key=lambda e:e[0])
def grid(n,m):
    a=np.arange(n*m).reshape(n,m);return np.stack([a[:-1,:-1],a[1:,:-1],a[1:,1:],a[:-1,1:]],-1).reshape(-1,4)
SNOW=D.materials.new('T_snow');SNOW.use_nodes=True;nt=SNOW.node_tree;b=nt.nodes['Principled BSDF'];L=nt.links.new
def nn(k,**v):
    n=nt.nodes.new(k)
    for a,b_ in v.items():
        if a in n.inputs:n.inputs[a].default_value=b_
        else:setattr(n,a,b_)
    return n
ge=nn('ShaderNodeNewGeometry');sx=nn('ShaderNodeSeparateXYZ');L(ge.outputs['Position'],sx.inputs[0])
def uvs(size,swap=False):
    c=nn('ShaderNodeCombineXYZ')
    for i,k in enumerate(('Y','X') if swap else ('X','Y')):
        m=nn('ShaderNodeMath',operation='DIVIDE');L(sx.outputs[k],m.inputs[0]);m.inputs[1].default_value=size;L(m.outputs[0],c.inputs[i])
    return c.outputs[0]
def nor(name,uv,st):
    im=D.images.load(os.path.join(TEX,name+'.jpg'));im.colorspace_settings.name='Non-Color';i=nn('ShaderNodeTexImage');i.image=im;L(uv,i.inputs[0]);m=nn('ShaderNodeNormalMap',space='WORLD');m.inputs['Strength'].default_value=st;L(i.outputs[0],m.inputs['Color']);return m.outputs[0]
def attr(k):n=nn('ShaderNodeAttribute');n.attribute_name=k;return n.outputs['Fac']
def ramp(x,a,b_,c,d):
    m=nn('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP')
    for i,v in enumerate((a,b_,c,d)):m.inputs[i+1].default_value=v
    L(x,m.inputs[0]);return m.outputs[0]
def mixc(f,a,c):
    m=nn('ShaderNodeMix',data_type='RGBA');L(f,m.inputs[0])
    if isinstance(a,tuple):m.inputs[6].default_value=a
    else:L(a,m.inputs[6])
    m.inputs[7].default_value=c;return m.outputs[2]

def disp(name,uv,sc):
    im=D.images.load(os.path.join(TEX,name+'.jpg'));im.colorspace_settings.name='Non-Color';i=nn('ShaderNodeTexImage');i.image=im;L(uv,i.inputs[0]);return i.outputs[0]
h1=disp('snow_03_disp',uvs(.43),1);n1=nn('ShaderNodeTexNoise',Scale=300.,Detail=5.,Roughness=.72);L(ge.outputs['Position'],n1.inputs['Vector']);n2=nn('ShaderNodeTexVoronoi',Scale=560.);L(ge.outputs['Position'],n2.inputs['Vector'])
b1=nn('ShaderNodeBump',Strength=.0,Distance=.001);L(h1,b1.inputs['Height']);n0=nn('ShaderNodeTexNoise',Scale=85.,Detail=5.,Roughness=.68);L(ge.outputs['Position'],n0.inputs['Vector']);b0=nn('ShaderNodeBump',Strength=.6,Distance=.0075);L(n0.outputs[0],b0.inputs['Height']);L(b0.outputs[0],b1.inputs['Normal']);b2=nn('ShaderNodeBump',Strength=.85,Distance=.0026);L(n1.outputs[0],b2.inputs['Height']);L(b1.outputs[0],b2.inputs['Normal']);b3=nn('ShaderNodeBump',Strength=.45,Distance=.0011);L(n2.outputs['Distance'],b3.inputs['Height']);L(b2.outputs[0],b3.inputs['Normal']);L(b3.outputs[0],b.inputs['Normal'])
nw=nn('ShaderNodeTexNoise',Scale=6.5,Detail=5.,Roughness=.62);L(ge.outputs['Position'],nw.inputs['Vector']);wa=nn('ShaderNodeMath',operation='MULTIPLY_ADD');L(nw.outputs[0],wa.inputs[0]);wa.inputs[1].default_value=.016;wa.inputs[2].default_value=-.008;tw=nn('ShaderNodeMath',operation='ADD');L(attr('th'),tw.inputs[0]);L(wa.outputs[0],tw.inputs[1])
thin=ramp(tw.outputs[0],.0030,.0098,1.,0.);dirt=attr('dirt');ns=nn('ShaderNodeTexNoise',Scale=34.,Detail=5.,Roughness=.7);L(ge.outputs['Position'],ns.inputs['Vector'])
dm=nn('ShaderNodeMath',operation='MULTIPLY',use_clamp=True);L(dirt,dm.inputs[0]);L(ramp(ns.outputs[0],.34,.62,.25,1.),dm.inputs[1])
c=mixc(dm.outputs[0],(.50,.58,.72,1),(.085,.075,.066,1));c=mixc(ramp(nw.outputs[0],.35,.70,0.,.55),c,(.27,.30,.35,1));c=mixc(thin,c,(.125,.135,.150,1));tv=nn('ShaderNodeValue')
for f in(1,N+2):tv.outputs[0].default_value=f;tv.outputs[0].keyframe_insert('default_value',frame=f)
lin(nt);gt=nn('ShaderNodeMath',operation='GREATER_THAN');L(tv.outputs[0],gt.inputs[0]);L(attr('pf'),gt.inputs[1]);pk=nn('ShaderNodeMath',operation='MULTIPLY');L(attr('pm'),pk.inputs[0]);L(gt.outputs[0],pk.inputs[1])
pd=nn('ShaderNodeMath',operation='MULTIPLY');L(pk.outputs[0],pd.inputs[0]);pd.inputs[1].default_value=.62;c=mixc(pd.outputs[0],c,(.13,.145,.17,1));L(c,b.inputs['Base Color'])
sp=nn('ShaderNodeSeparateColor');L(n2.outputs['Color'],sp.inputs[0]);ro=nn('ShaderNodeMix');L(thin,ro.inputs[0]);L(ramp(sp.outputs[0],.90,.97,.62,.13),ro.inputs[2]);ro.inputs[3].default_value=.20;rp=nn('ShaderNodeMix');L(pk.outputs[0],rp.inputs[0]);L(ro.outputs[0],rp.inputs[2]);rp.inputs[3].default_value=.24;L(rp.outputs[0],b.inputs['Roughness'])
b.inputs['Subsurface Weight'].default_value=.30;b.inputs['Subsurface Radius'].default_value=(.006,.007,.009);b.inputs['Subsurface Scale'].default_value=1.

vm=nn('ShaderNodeVectorMath',operation='SUBTRACT');L(n2.outputs['Color'],vm.inputs[0]);vm.inputs[1].default_value=(.5,.5,.5);vs=nn('ShaderNodeVectorMath',operation='SCALE');L(vm.outputs[0],vs.inputs[0]);vs.inputs['Scale'].default_value=1.5
va=nn('ShaderNodeVectorMath',operation='ADD');L(vs.outputs[0],va.inputs[0]);L(ge.outputs['Normal'],va.inputs[1]);vn=nn('ShaderNodeVectorMath',operation='NORMALIZE');L(va.outputs[0],vn.inputs[0])
gl=nn('ShaderNodeBsdfAnisotropic');gl.inputs['Color'].default_value=(1,1,1,1);gl.inputs['Roughness'].default_value=.17;L(vn.outputs[0],gl.inputs['Normal'])
sm_=nn('ShaderNodeMath',operation='MULTIPLY');L(ramp(sp.outputs[1],.84,.875,0.,.8),sm_.inputs[0]);L(ramp(attr('th'),.002,.008,0.,1.),sm_.inputs[1]);mxs=nn('ShaderNodeMixShader');L(sm_.outputs[0],mxs.inputs[0]);L(b.outputs[0],mxs.inputs[1]);L(gl.outputs[0],mxs.inputs[2]);tpb=nn('ShaderNodeBsdfTransparent');mxt=nn('ShaderNodeMixShader');L(ramp(tw.outputs[0],-.002,.0068,.22,1.),mxt.inputs[0]);L(tpb.outputs[0],mxt.inputs[1]);L(mxs.outputs[0],mxt.inputs[2]);L(mxt.outputs[0],nt.nodes['Material Output'].inputs[0])
def tag(o,h,g,nm=('th','dirt')):
    for k,v in zip(nm,(h,g)):o.data.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',np.asarray(v,'f').ravel())
q=.4/30;n=int(round(T/q));ax=np.linspace(X0,X1,nx*n+1);ay=np.linspace(Y0,Y1,ny*n+1);GX,GY=np.meshgrid(ax,ay,indexing='ij');bz,bd=base(GX,GY,True);Fq=grid(len(ax),len(ay))
used=np.zeros((nx,ny),bool)
for i,j in EV:used[i,j]=True
ci=np.repeat(np.arange(nx*n)//n,ny*n);cj=np.tile(np.arange(ny*n)//n,nx*n);Fq=Fq[~used[ci,cj]&(bz.reshape(-1)[Fq].max(1)>-.0035)]
o=mesh('T_snowfield',np.stack([GX,GY,rz(GX,GY)+bz],-1).reshape(-1,3),Fq,SNOW);o.cycles.use_motion_blur=False;tag(o,bz,bd)
nv=0
for (i,j),ev in EV.items():
    r=.0033 if any(e[1]=='f' for e in ev) else .010;m=int(round(T/r))+1
    GX,GY=np.meshgrid(np.linspace(X0+i*T,X0+(i+1)*T,m),np.linspace(Y0+j*T,Y0+(j+1)*T,m),indexing='ij');h,g0=base(GX,GY,True);P0=np.stack([GX,GY,rz(GX,GY)+h],-1).reshape(-1,3).astype('f');nv+=m*m
    o=mesh(f'T_tile_{i}_{j}',P0,grid(m,m),SNOW);o.cycles.use_motion_blur=False;tag(o,h,g0);o.shape_key_add(name='Basis');keys=[];pm=np.zeros(h.shape);pf=np.zeros(h.shape)
    for e in ev:
        if e[1]=='f':
            h1,h2,pp=foot(GX,GY,e[2],h,STEP.index(e[2]));w_=pp>pm;pm=np.where(w_,pp,pm);pf=np.where(w_,e[0]+3.,pf);keys+=[(e[0],3,h1-h),(e[0]+3,4,h2-h1)];h=h2
        else:
            h1=tyre(GX,GY,e[2],h);keys.append((e[0]-1.5,3,h1-h));h=h1
    for k,(f0,dur,dz) in enumerate(keys):
        if np.abs(dz).max()<2e-4:continue
        K=o.shape_key_add(name=f'k{k}');P=P0.copy();P[:,2]+=dz.reshape(-1);K.data.foreach_set('co',P.ravel())
        for f,v in((f0-.01,0.),(f0+dur,1.)):K.value=v;K.keyframe_insert('value',frame=f)
    lin(o.data.shape_keys);tag(o,pm,pf,('pm','pf'))
print('雪块',len(EV),nv)

OV=np.array([(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)],'f');OF=np.array([(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)])
def specks(P,R,squash=1.):
    """render script"""
    n=len(P);Q=np.linalg.qr(np.random.default_rng(n).normal(size=(n,3,3)))[0];v=(OV[None]*np.asarray(R).reshape(n,1,1)*np.array([1,1,squash]))@Q+np.asarray(P)[:,None];return v.reshape(-1,3),(OF[None]+6*np.arange(n)[:,None,None]).reshape(-1,3)
FL=D.materials.new('T_flake');FL.use_nodes=True;b=FL.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(.93,.95,1,1);b.inputs['Roughness'].default_value=.5;b.inputs['Emission Color'].default_value=(.8,.88,1,1);b.inputs['Emission Strength'].default_value=.0
nt=FL.node_tree;tl=nt.nodes.new('ShaderNodeBsdfTranslucent');tl.inputs[0].default_value=(.95,.97,1,1);mx=nt.nodes.new('ShaderNodeMixShader');mx.inputs[0].default_value=.55;nt.links.new(b.outputs[0],mx.inputs[1]);nt.links.new(tl.outputs[0],mx.inputs[2]);nt.links.new(mx.outputs[0],nt.nodes['Material Output'].inputs[0])
for k,s in enumerate(STEP):
    n=70;a=rng.uniform(0,2*math.pi,n);h=math.radians(-s[3]);fx,fy=math.sin(h),math.cos(h);P=np.zeros((n,3));P[:,0]=s[1]+np.cos(a)*.055;P[:,1]=s[2]+np.sin(a)*.16;P[:,2]=rz(P[:,0],P[:,1])+.010
    vel=np.stack([np.cos(a)*.30*rng.random(n)+fx*.35*rng.random(n),np.sin(a)*.25*rng.random(n)+fy*.45*rng.random(n),rng.uniform(.25,1.05,n)],1)
    V,F=specks(P,rng.uniform(.0010,.0036,n));o=mesh(f'T_kick{k}',V,F,FL);o.shape_key_add(name='B')
    A=o.shape_key_add(name='v');A.slider_max=10;A.data.foreach_set('co',(V+np.repeat(vel,6,0)).astype('f').ravel());B=o.shape_key_add(name='g');B.slider_max=10;B.data.foreach_set('co',(V-np.array([0,0,1.])).astype('f').ravel());f0=round(s[0])+2
    for f in range(f0,f0+9):
        t=(f-f0)/FPS;A.value=t;B.value=4.9*t*t;A.keyframe_insert('value',frame=f);B.keyframe_insert('value',frame=f)
    lin(o.data.shape_keys);s03.tin(o,f0,f0+8)

bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1);bm.verts.index_update();CV=np.array([v.co[:] for v in bm.verts]);CF=np.array([[v.index for v in f.verts] for f in bm.faces]);bm.free()
CR=D.materials.new('T_crumb');CR.use_nodes=True;nt=CR.node_tree;b=nt.nodes['Principled BSDF'];b.inputs['Roughness'].default_value=.45;b.inputs['Subsurface Weight'].default_value=.4;b.inputs['Subsurface Radius'].default_value=(.004,.004,.005);gg=nt.nodes.new('ShaderNodeNewGeometry');rr=nt.nodes.new('ShaderNodeValToRGB');rr.color_ramp.elements[0].color=(.16,.145,.13,1);rr.color_ramp.elements[1].color=(.78,.82,.87,1);rr.color_ramp.elements[1].position=.45;nt.links.new(gg.outputs['Random Per Island'],rr.inputs[0]);nt.links.new(rr.outputs[0],b.inputs['Base Color'])
def lumps(x,y,z,R,seed):
    g=np.random.default_rng(seed);n=len(x);Q=np.linalg.qr(g.normal(size=(n,3,3)))[0];v=(CV[None]*(1+.42*g.uniform(-1,1,(n,len(CV),1)))*np.asarray(R).reshape(n,1,1)*g.uniform(.55,1.25,(n,1,3)))@Q+np.stack([x,y,z],-1)[:,None];return v.reshape(-1,3),(CF[None]+len(CV)*np.arange(n)[:,None,None]).reshape(-1,3)
for k,s in enumerate(STEP):
    n=430;a=rng.uniform(0,2*math.pi,n);a=a+.55*np.sin(a*2+k*1.9)+.4*np.sin(a*3+k);h=math.radians(s[3]);o_=1.05+.55*rng.random(n)**2.2;u=np.sin(a)*.155*o_+.012;v=np.cos(a)*.050*(o_+.12);x=s[1]+v*math.cos(h)-u*math.sin(h);y=s[2]+v*math.sin(h)+u*math.cos(h);R=.0010+.0070*rng.random(n)**3.4;hh=base(x,y)
    V,F=lumps(x,y,rz(x,y)+np.maximum(hh,0)+R*.35+.002,R,900+k);o=mesh(f'T_crumb{k}',V,F,CR,False);show_from(o,int(round(s[0]))+6)
n=42000;x=rng.uniform(X0,X1-.4,n);y=rng.uniform(Y0+.5,Y1-.5,n);hh,gd=base(x,y,True);_,rd=ruts(x,y,0);k=(rng.random(n)<.10+1.1*rd+.38*(np.abs(x-.4)<1.7)*(y<-2.2)*np.clip(noise2(x,y,.35,2,.5,61)+.45,0,1))&(np.maximum(np.abs(x)-1.0,np.abs(y-.65)-3.05)>.05);x,y,hh=x[k],y[k],hh[k];R=.0014+.0085*rng.random(len(x))**4
V,F=lumps(x,y,rz(x,y)+np.maximum(hh,0)+R*.3,R,77);mesh('T_ice',V,F,CR,False).cycles.use_motion_blur=False;print('冰碴',len(x))

def block(name,n,lo,hi,sp,wind,r0,r1,seed):
    g=np.random.default_rng(seed);dur=N/FPS+.4;lo=np.array(lo,float);hi=np.array(hi,float);w=np.append(np.array(wind)*dur,0);a=np.minimum(lo,lo-w);c=np.maximum(hi,hi-w);c[2]=hi[2]+sp*dur
    V,F=specks(a+g.random((n,3))*(c-a),g.uniform(r0,r1,n),.45);o=mesh(name,V,F,FL);ph=seed*1.7
    for f in range(0,N+3,2):
        t=(f-1)/FPS;o.location=(wind[0]*t+.10*math.sin(t*1.1+ph)+.03*math.sin(t*3.1+ph),wind[1]*t+.08*math.cos(t*.9+ph),-sp*t+.05*math.sin(t*1.7+ph));o.keyframe_insert('location',frame=f)
    lin(o)
for k in range(4):block(f'T_near{k}',12000,(-1.5,-15,0),(6.5,10,3.0),.72+.17*k,(-.10+.09*k,.16+.07*k),.0010,.0024,40+k)
for k in range(4):block(f'T_far{k}',15000,(-9,-34,0),(16,32,7),.85+.2*k,(-.12+.1*k,.15+.09*k),.0022,.0042,60+k)

n=1500;P=np.zeros((n,3));P[:,0]=rng.uniform(-1.05,1.05,n);P[:,1]=rng.uniform(-2.45,3.75,n);P[:,2]=rz(P[:,0],P[:,1])+.0012;G=30
for g in range(G):
    q=P[g::G];V,F=specks(q,rng.uniform(.0016,.0042,len(q)),.5);show_from(mesh(f'T_land{g}',V,F,FL),int(GO+22+58*(g/G)**.8))

BODY=D.objects[CAR['body']];bpy.context.view_layer.update();BM=BODY.matrix_world.copy();MI=BM.inverted()
def shell(names):
    """render script"""
    dg=bpy.context.evaluated_depsgraph_get();V=[];F=[]
    for o in BODY.children_recursive:
        if o.type=='MESH' and any(o.name.startswith(n) for n in names) and 'glass' not in o.name:
            e=o.evaluated_get(dg);me=e.to_mesh();k=len(V);W=o.matrix_world;V+=[W@v.co for v in me.vertices];F+=[[k+i for i in p.vertices] for p in me.polygons];e.to_mesh_clear()
    return BVHTree.FromPolygons(V,F)
bb=shell(CAR['hood']);bn=shell(CAR['nose']+CAR['hood'])
def hood(x,y):
    h=bb.ray_cast(Vector((x,y,2.2)),Vector((0,0,-1)))
    if h[0] is None:return None
    n=h[1] if h[1].z>0 else -h[1]
    return (h[0],n) if n.z>.55 and h[0].z>.8 else None
def onbody(o):o.parent=BODY;o.matrix_parent_inverse=MI
WAT=D.materials.new('T_drop');WAT.use_nodes=True;b=WAT.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(1,1,1,1);b.inputs['Roughness'].default_value=.02;b.inputs['IOR'].default_value=1.33;b.inputs['Transmission Weight'].default_value=1
bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1);bm.verts.index_update();IV=np.array([v.co[:] for v in bm.verts]);IF=np.array([[v.index for v in f.verts] for f in bm.faces]);bm.free()
Vs=[];Fs=[];k=0
while k<1900:
    x,y=rng.uniform(-.86,.86),rng.uniform(-2.25,-1.0);h=hood(x,y)
    if not h or rng.random()<.35*(1+noise2(np.array([x]),np.array([y]),.12,2)[0]):continue
    r=.0011+.0036*rng.random()**3.2;R=np.array(h[1].to_track_quat('Z','Y').to_matrix());Vs.append((IV*np.array([r*rng.uniform(.85,1.3),r,r*.55]))@R.T+np.array(h[0]));Fs.append(IF+k*len(IV));k+=1
onbody(mesh('T_drops',np.concatenate(Vs),np.concatenate(Fs),WAT))
for k in range(90):
    h=None
    while not h:h=hood(rng.uniform(-.55,.85),rng.uniform(-2.15,-1.05))
    f0=int(rng.integers(120,300));du=int(rng.uniform(10,24));r=rng.uniform(.0022,.0042);V,F=specks(np.array([[0,0,r*.4]]*5)+rng.normal(size=(5,3))*r*.55,np.full(5,r*.8),.35)
    a=mesh(f'T_melt{k}',V,F,FL);c=mesh(f'T_bead{k}',IV*np.array([1,1,.5])*r*.85,IF,WAT)
    for o in(a,c):onbody(o);o.location=h[0];o.rotation_mode='QUATERNION';o.rotation_quaternion=h[1].to_track_quat('Z','Y')
    s03.key(a,'scale',[(f0,(1,1,1)),(f0+4,(1,1,.9)),(f0+du,(.02,.02,.02))]);s03.key(c,'scale',[(f0+3,(.02,.02,.02)),(f0+du,(1,1,1))]);show_from(c,f0+4)
    for f,v in((0,True),(f0,False),(f0+du,True)):a.hide_render=v;a.keyframe_insert('hide_render',frame=f)
    for q in s03.curves(a):
        if q.data_path=='hide_render':
            for z in q.keyframe_points:z.interpolation='CONSTANT'

for n_ in CAR['plate']:
    m=D.materials[n_];nt=m.node_tree;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');tc=nt.nodes.new('ShaderNodeNewGeometry');no=nt.nodes.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=21.;no.inputs['Detail'].default_value=7.;no.inputs['Roughness'].default_value=.72;nt.links.new(tc.outputs['Position'],no.inputs['Vector'])
    mr=nt.nodes.new('ShaderNodeMapRange')
    for i,v in enumerate((.38,.72,.25,.95)):mr.inputs[i+1].default_value=v
    sz=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(tc.outputs['Position'],sz.inputs[0]);ma=nt.nodes.new('ShaderNodeMath');ma.operation='MULTIPLY_ADD';nt.links.new(sz.outputs[2],ma.inputs[0]);ma.inputs[1].default_value=-6.;ma.inputs[2].default_value=2.36;ad=nt.nodes.new('ShaderNodeMath');nt.links.new(ma.outputs[0],ad.inputs[0]);nt.links.new(no.outputs[0],ad.inputs[1]);nt.links.new(ad.outputs[0],mr.inputs[0]);mi=nt.nodes.new('ShaderNodeMix');mi.data_type='RGBA';nt.links.new(mr.outputs[0],mi.inputs[0]);mi.inputs[7].default_value=(.10,.092,.085,1);k=b.inputs['Base Color']
    if k.is_linked:nt.links.new(k.links[0].from_socket,mi.inputs[6])
    else:mi.inputs[6].default_value=k.default_value
    nt.links.new(mi.outputs[2],k)
NS=CR.copy();NS.name='T_nosesnow';b=NS.node_tree.nodes['Principled BSDF'];NS.node_tree.links.remove(b.inputs['Base Color'].links[0]);b.inputs['Base Color'].default_value=(.36,.355,.35,1)
X=[];Rn=[];g=np.random.default_rng(5)
for k in range(16000):
    x,z=(g.uniform(-.17,.17),g.uniform(.30,.49)) if k<9000 else (g.uniform(-.92,.92),g.uniform(.24,.74));h=bn.ray_cast(Vector((x,-3.2,z)),Vector((0,1,0)))
    if h[0] is None:continue
    plate=abs(x)<.17 and .30<z<.49;up=abs(h[1].z);w=(.95 if (z-.335-.035*noise2(np.array([x]),np.array([z*0]),.06,3)[0]-.10*max(0,-x))<0 else 0.) if plate else max(0,up-.25)*1.1*(noise2(np.array([x]),np.array([z]),.18,3)[0]>-.1)
    if g.random()<w:X.append(h[0]-Vector((0,.0003,0)));Rn.append(.0006+.0019*g.random()**2 if plate else .0012+.0042*g.random()**2.4)
if X:
    X=np.array([v[:] for v in X]);V,F=lumps(X[:,0],X[:,1],X[:,2],np.array(Rn),55);onbody(mesh('T_nosesnow',V,F,NS,False));print('车头挂雪',len(X))

class E:
    """render script"""
    def __init__(s,nt,so):s.nt=nt;s.so=so
    def op(s,k,*a):
        n=s.nt.nodes.new('ShaderNodeMath');n.operation=k
        for i,v in enumerate((s,)+a):
            if isinstance(v,E):s.nt.links.new(v.so,n.inputs[i])
            else:n.inputs[i].default_value=v
        return E(s.nt,n.outputs[0])
    __add__=lambda s,o:s.op('ADD',o)
    __sub__=lambda s,o:s.op('SUBTRACT',o)
    __mul__=lambda s,o:s.op('MULTIPLY',o)
    __truediv__=lambda s,o:s.op('DIVIDE',o)
    def rsub(s,v):return s*-1.+v
    def pw(s,e):return s.op('POWER',e)
    def mx(s,o):return s.op('MAXIMUM',o)
    def mn(s,o):return s.op('MINIMUM',o)
def vol(name,build,lo,hi,emit):
    m=D.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();out=nt.nodes.new('ShaderNodeOutputMaterial');pv=nt.nodes.new('ShaderNodeVolumePrincipled');nt.links.new(pv.outputs[0],out.inputs['Volume']);pv.inputs['Color'].default_value=(.96,.96,.97,1);pv.inputs['Anisotropy'].default_value=.35
    g=nt.nodes.new('ShaderNodeNewGeometry');sx=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(g.outputs['Position'],sx.inputs[0]);P=[E(nt,sx.outputs[i]) for i in range(3)]
    def val(keys):
        n=nt.nodes.new('ShaderNodeValue')
        for f,v in keys:n.outputs[0].default_value=v;n.outputs[0].keyframe_insert('default_value',frame=f)
        return E(nt,n.outputs[0])
    def nz(x,y,z,sc,det=3,ro=.55,dis=0.):
        c=nt.nodes.new('ShaderNodeCombineXYZ')
        for i,q in enumerate((x,y,z)):nt.links.new(q.so,c.inputs[i])
        n=nt.nodes.new('ShaderNodeTexNoise')
        for k,v in(('Scale',sc),('Detail',det),('Roughness',ro),('Distortion',dis)):n.inputs[k].default_value=v
        nt.links.new(c.outputs[0],n.inputs['Vector']);return E(nt,n.outputs[0])
    d=build(nt,P,val,nz);nt.links.new(d.so,pv.inputs['Density']);nt.links.new((d*emit).so,pv.inputs['Emission Strength']);pv.inputs['Emission Color'].default_value=(.88,.93,1,1);lin(nt)
    V=np.array([(x,y,z) for x in(0,1) for y in(0,1) for z in(0,1)],'f');F=np.array([(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]);o=mesh(name,V,F,m,False);o.location=lo;o.scale=[b-a for a,b in zip(lo,hi)];o.cycles.use_motion_blur=False;return o
def exh(nt,P,val,nz):
    x,y,z=P;T=val([(1,0.),(N+2,(N+1)/FPS)]);tg=val([(1,0.),(GO,0.),(N+2,(N+2-GO)/FPS)]);s=y-YE
    back=s.rsub(0.).mx(0.);age1=tg-(back*(2/ACC)).pw(.5);age2=(s/.62).mx(tg);on=s.op('GREATER_THAN',0.);a=on*age2+on.rsub(1.)*age1;al=a.mx(0.)
    wx=(nz(x,y-T*.42,z-T*.25,1.7,2)-.5)*(al*.55+.06);wz=(nz(x+7.,y-T*.42,z-T*.25,1.7,2)-.5)*(al*.55+.06)
    dx=x-(back*back*.0125+al*.42+.58)+wx;dz=z-(al*.24+al*al*.045+.33)+wz;r=al*.30+.055;r2=r*r;dg=z-(al*.05+.14)+wz*.5;rg=al*.34+.07;gx_=x-(al*.22+.50)+wx
    dy=dx+1.16;core=((dx*dx+dz*dz)/r2*-1.25).op('EXPONENT')+((dy*dy+dz*dz)/r2*-1.25).op('EXPONENT')*.8;n=((nz(x,y-T*.55,z-T*.34,4.6,5,.62)-.42)*4.2).mx(0.).mn(1.)
    em=((back*(2*ACC)).pw(.5)*.42+1.).pw(-1.)*1.35
    fade=(al*-.45).op('EXPONENT')*a.op('GREATER_THAN',0.)*((al.rsub(5.))/1.5).mx(0.).mn(1.)
    low=((gx_*gx_/(rg*rg)+dg*dg*26.)*-1.1).op('EXPONENT')*.45
    beat=(T*13.-al*7.).op('SINE')*.18+.86
    return (core+low)*n*beat*fade*em*(r2+.012).pw(-1.)*.55
o=vol('T_exhaust',exh,(-1.4,3.5,.0),(3.9,7.6,3.4),.05)
for f,lo,hi in((1,(-1.4,3.3,0),(3.9,7.6,3.4)),(GO-1,(-1.4,3.3,0),(3.9,7.6,3.4)),(GO+1,(-1.4,2.8,0),(3.9,7.6,3.4)),(GO+40,(-1.4,-2.0,0),(3.9,7.6,3.4)),(N+2,(-1.4,-8.,0),(4.2,7.6,3.4))):
    o.location=lo;o.scale=[b-a for a,b in zip(lo,hi)];o.keyframe_insert('location',frame=f);o.keyframe_insert('scale',frame=f)
lin(o)

def light(name,kind,loc,e,col,parent=None,rot=(0,0,0),**k):
    l=D.lights.new(name,kind);l.energy=e;l.color=col
    for a,v in k.items():setattr(l,a,v)
    o=link(D.objects.new(name,l));o.location=loc;o.rotation_euler=rot
    if parent:o.parent=parent
    return o
def ekey(l,kv):
    for f,v in kv:l.energy=v;l.keyframe_insert('energy',frame=f)
    lin(l)
R=math.radians

if 'carlights_' in D.objects:
    for o in(D.objects['carlights_'],*D.objects['carlights_'].children_recursive):o.hide_render=True
for o in list(D.objects):
    if o.type=='LIGHT' and o.name=='sl0':o.hide_render=True
look.lowkey(key=('HF_','HR_','xb'),fill=.045)
for n in D.worlds['W'].node_tree.nodes:
    if n.type=='BACKGROUND':n.inputs['Strength'].default_value*=.10
KL=Vector((5.0,6.6,5.2));light('T_key','SPOT',KL,17000,(1,.55,.24),None,rot=(Vector((.4,-4.6,0))-KL).to_track_quat('-Z','Y').to_euler(),spot_size=R(92),spot_blend=.75,shadow_soft_size=.09)
ekey(light('T_dome','POINT',(.30,.10,1.28),0,(1,.68,.34),H,shadow_soft_size=.08).data,[(1,0),(DO+1,0),(DO+4,120),(CL,120),(GO-2,95),(GO+14,0)])
ekey(light('T_sill','SPOT',(.66,-.22,1.22),0,(1,.66,.31),H,rot=(0,R(-46),0),spot_size=R(128),spot_blend=.7,shadow_soft_size=.05).data,[(1,0),(DO,0),(DO+5,260),(DO+18,800),(DO+27,780),(CL-4,160),(CL,0)])

o=light('T_sky','AREA',(2.,-1.,10.),70,(.32,.54,1.),shape='RECTANGLE',size=16,size_y=34);o.visible_glossy=False;o.visible_camera=False;o.visible_volume_scatter=False
def emis(name,kv,ab=False):
    m=D.materials.get(name)
    if not m:print('没有材质',name);return
    s=m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'];b0=1. if ab else s.default_value
    for f,v in kv:s.default_value=b0*v;s.keyframe_insert('default_value',frame=f)
    lin(m.node_tree)

m=D.materials.new('T_slit');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();e=nt.nodes.new('ShaderNodeEmission');e.inputs[0].default_value=(1,.80,.55,1);e.inputs[1].default_value=9.;nt.links.new(e.outputs[0],nt.nodes.new('ShaderNodeOutputMaterial').inputs[0])
o=mesh('T_slit',np.array([(-2.4,-6.2,1.02),(1.5,-6.2,1.02),(1.5,-6.2,1.075),(-2.4,-6.2,1.075)]),np.array([(0,1,2,3)]),m,False)
for q in('visible_camera','visible_diffuse','visible_shadow','visible_volume_scatter','visible_transmission'):setattr(o,q,False)
s03.tin(o,90,CUT-1)

g=np.random.default_rng(21);SG=[]
def limb(p,d,r,k):
    for _ in range(4):
        q=p+d*g.uniform(.10,.20)*(1+.25*k);SG.append((p,q,r));p=q;d=d+g.normal(size=2)*.22;d=d/np.linalg.norm(d);r*=.86
        if k and g.random()<.75:a=g.choice((-1,1))*g.uniform(.45,1.);limb(p,np.array([d[0]*math.cos(a)-d[1]*math.sin(a),d[0]*math.sin(a)+d[1]*math.cos(a)]),r*.66,k-1)
for a,b,r in((-1.6,-7.6,.17),(3.2,-9.4,.15),(-1.4,-11.6,.16),(2.6,-13.0,.15)):limb(np.array([a,b]),np.array([1. if a<0 else -1.,g.uniform(-.5,.5)]),r,3)
V=[];F=[]
for p,q,r in SG:
    if max(p[1],q[1])>-6.7:continue
    d=(q-p)/np.linalg.norm(q-p);n=np.array([-d[1],d[0]])*r*.5;k=len(V)
    for c in(p-n,q-n,q+n,p+n):V.append(np.array(KL)+(np.array([c[0],c[1],0.])-np.array(KL))*.66)
    F.append((k,k+1,k+2,k+3))
o=mesh('T_tree',np.array(V),np.array(F),D.materials['H_plastic'],False)
for q in('visible_camera','visible_glossy','visible_diffuse','visible_transmission','visible_volume_scatter'):setattr(o,q,False)
print('树影',len(F))

for c in range(4):
    V=[];F=[];q=0
    for row,(x,z,y0,y1) in enumerate(((8.6,3.3,-26,14),(9.4,4.6,-30,14),(7.4,2.5,-24,2))):
        for k in range(int((y1-y0)/.34)):
            if (k+row)%4!=c:continue
            y=y0+k*.34;sag=.45*math.sin(math.pi*((y-y0)/4.2%1));V.append(CV*.045+np.array([x+.10*math.sin(k*2.3),y,z-sag+.05*math.sin(k*5.1)]));F.append(CF+q*len(CV));q+=1
    for k in range(46):
        if k%4!=c:continue
        x=-5.+k*.30;V.append(CV*.05+np.array([x,-10.6+.9*math.sin(x*.5),2.75-.35*math.sin(math.pi*((x+5)/3.4%1))]));F.append(CF+q*len(CV));q+=1
    o=mesh(f'T_refl{c}',np.concatenate(V),np.concatenate(F),D.materials[f'xl{c}']);o.visible_camera=False;o.visible_diffuse=False;o.visible_shadow=False;o.visible_volume_scatter=False

PH={}
for c in range(4):
    PH[c]=[(f+d,1.15 if ((f//15)+c)%4 else .22) for f in range(1,N+20,15) for d in(0,11)];emis(f'xl{c}',PH[c])
cols=[(1,.05,.03),(.08,1,.12),(.08,.2,1),(1,.55,.1)];done=set()
for o in list(D.objects):
    if o.type=='LIGHT' and o.name.startswith('xb') and o.data.name not in done:
        done.add(o.data.name);c=min(range(4),key=lambda i:sum((a-b)**2 for a,b in zip(cols[i],o.data.color)));e0=o.data.energy;ekey(o.data,[(f,e0*v) for f,v in PH[c]])

c=D.objects['carlights'];y0=c.location.y;s03.key(c,'location',[(1,y0-14),(N,y0+13.4)],index=1,kind='LINEAR')
for k,(xx,ya,yb) in enumerate(((3.0,96,54),(3.2,150,94),(6.6,60,108))):
    e=link(D.objects.new(f'T_far{k}car',None))
    for sx in(-.66,.66):mesh(f'T_fl{k}{sx}',IV*np.array([.10,.04,.07])+np.array([sx,0,.72]),IF,D.materials['hl' if k<2 else 'tl']).parent=e
    if k<2:light(f'T_fls{k}','SPOT',(0,-.1,.7),900,(1,.93,.8),e,rot=(R(84),0,math.pi),spot_size=R(50),spot_blend=.8,shadow_soft_size=.3)
    e.location.x=xx;s03.key(e,'location',[(1,ya),(N,yb)],index=1,kind='LINEAR')

pos=[(1,(0.831, -11.62, 0.354)),(24,(0.799, -10.83, 0.344)),(54,(0.76, -9.85, 0.33)),(99,(0.72, -9.0, 0.3)),(134,(0.7, -8.5, 0.28)),(168,(0.7, -8.05, 0.31)),(237,(0.74, -7.45, 0.34)),(238,(2.75,4.3,1.0)),(256,(2.66,4.62,.88)),(276,(2.42,5.25,.6)),(296,(2.203, 5.792, 0.404)),(320,(1.963, 6.187, 0.357)),(345,(1.95, 6.5, 0.42)),(362,(2.08, 7.25, 0.95)),(381,(2.08, 8.7, 1.92)),(400,(1.95, 9.55, 2.5)),(435,(1.78, 9.75, 2.25))]
look_=[(1,(0.311, -9.044, 0.028)),(24,(0.264, -8.185, 0.037)),(54,(0.23, -6.95, 0.07)),(99,(0.17, -4.8, 0.19)),(134,(0.12, -3.0, 0.5)),(168,(0.06, -2.45, 0.74)),(237,(0.05, -2.42, 0.74)),(238,(.72,.85,.95)),(256,(.84,.5,.84)),(276,(.78,.15,.6)),(296,(0.594, -0.06, 0.425)),(320,(1.229, -0.21, 0.42)),(345,(0.98, -0.43, 0.38)),(362,(0.52, -0.09, 0.28)),(381,(0.4, 0.3, 0.12)),(400,(0.15, 0.6, 0.0)),(435,(0.06, 0.75, 0))]
lens=[(1,58.914),(24,59.401),(54,62.303),(99,70.373),(134,74.953),(168,75.703),(237,77),(238,45),(256,48),(276,62),(296,78.561),(320,85.398),(345,85.748),(362,72.132),(381,55.0),(400,51.642),(435,52)]
fst=[(1,2.529),(24,2.528),(54,2.541),(99,2.633),(134,2.8),(168,3.969),(237,4.0),(238,4.),(256,4.),(276,3.),(296,2.192),(320,2.027),(345,2.164),(362,2.903),(381,4.0),(400,4.543),(435,5.0)]
FP=[(s[0],(s[1],s[2],0)) for s in STEP[:-8] if s[0]>-15]+[(158,(.1,-3.0,.1)),(174,(.05,-2.42,.72)),(CUT-1,(.05,-2.42,.72)),(CUT,(.92,1.9,1.25)),(254,(.95,1.5,1.1)),(274,(1.4,-.6,.1)),(296,(1.3,-.2,.4)),(GO,(1.2,.0,.4)),(367,(.5,2.0,0)),(N,(.2,1.9,0))]
class Seg(list):pass
_sp=s03.spline
s03.spline=lambda k,f:_sp([q for q in k if (q[0]<CUT)==(f<CUT)],f) if isinstance(k,Seg) else _sp(k,f)
pos,look_,lens,fst,FP=map(Seg,(pos,look_,lens,fst,FP))
foc=Seg((f,(s03.spline(pos,f)-s03.spline(FP,f)).length) for f in [*range(1,CUT-1,8),CUT-1,*range(CUT,N,8),N])
cam=s03.camera('CAM_0302',N,pos,look_,lens,foc,fstop=fst,hand=1.2,seed=32)
s03.spline=_sp
for id_,pa in((cam,'location'),(cam,'rotation_quaternion'),(cam.data,'lens'),(cam.data.dof,'focus_distance'),(cam.data.dof,'aperture_fstop')):
    for a,b in((CUT-1,CUT-.51),(CUT,CUT-.49)):S.frame_set(a);id_.keyframe_insert(pa,frame=b)
s03.interp(cam);s03.interp(cam.data)

l=light('T_glint','AREA',(-1.6,-6.2,1.25),0,(1,.94,.84),shape='RECTANGLE',size=.5,size_y=.16);s03.key(l,'location',[(158,(3.6,-7.4,.95)),(228,(-2.6,-5.6,1.15))],kind='LINEAR')
for q in range(150,240):l.rotation_euler=(Vector((0,-2.4,.8))-s03.spline([(158,(3.6,-7.4,.95)),(228,(-2.6,-5.6,1.15))],q)).to_track_quat('-Z','Y').to_euler();l.keyframe_insert('rotation_euler',frame=q)
ekey(l.data,[(1,0),(164,0),(182,28),(204,28),(224,0)])

import steam_fx as SF
SF.veil(cam,'out',1,ev=bpy.context.scene.view_settings.exposure)
look.haze(.0007,box=((-9,-36,0),(16,34,9)))
import text3d as TX
TX.narr('他以为那是一辆凯雷德。',165,255)
TX.finish(cam)
