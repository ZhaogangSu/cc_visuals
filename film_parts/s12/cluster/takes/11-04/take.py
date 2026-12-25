import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(H,'..','..','lib')); import st139 as S, text3d as T, look

import bpy,math,random
import numpy as np
from mathutils import Vector,Matrix,noise
N=240
cam=S.begin(N,exposure=1.4,lens=54);bpy.context.scene.view_settings.look='AgX - Medium High Contrast'; S.state(place=11)
O=bpy.data.objects;C=bpy.data.collections;SC=bpy.context.scene
for k in('快餐店','灯_快餐店','2C室','2C_整的','2C_撕开','外婆家','灯_外婆家','灯_2C','楼道','灯_楼道','飘雪_北','飘雪_近'):
    if k in C or k in O:S.hide(k)
import hero11
CAR=hero11.hearse()
for k,v in dict(tail=.6,brake=.8,salt=.6,wet=.7,frost=.5).items():CAR[k]=v;CAR.keyframe_insert(f'["{k}"]',frame=1)
CARS=set(C['HERO_hearse'].all_objects)
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))

def grid(name):
    me=O[name].data;n=len(me.vertices);v=np.empty(n*3,'f');me.vertices.foreach_get('co',v);v=v.reshape(-1,3);nx=len(np.unique(v[:,0]));ny=n//nx;assert nx*ny==n
    return v[:,0].reshape(nx,ny)[:,0],v[:,1].reshape(nx,ny)[0],v[:,2].reshape(nx,ny)
def shovel():
    """render script"""
    me=O['街面_近'].data;n=len(me.vertices);v=np.empty(n*3,'f');me.vertices.foreach_get('co',v);v=v.reshape(-1,3);x,y,z=v.T
    k=sm(-6.4,-5.8,x)*(1-sm(-4.60,-4.48,x))*sm(-4.6,-3.8,y)*(1-sm(2.2,3.2,y));k2=sm(-6.4,-5.8,x)*sm(-15.,-13.,y)*(1-sm(-4.6,-3.8,y));v[:,2]=np.where(z>.175,.175+(z-.175)*np.minimum(1-.84*k,1-.68*k2),z);me.vertices.foreach_set('co',v.ravel());me.update()
shovel();G1,G2=grid('街面_近'),grid('街面_南')
def bil(g,X,Y):
    xs,ys,z=g;i=np.clip(np.interp(X,xs,np.arange(len(xs))),0,len(xs)-1.001);j=np.clip(np.interp(Y,ys,np.arange(len(ys))),0,len(ys)-1.001);a=i.astype(int);b=j.astype(int);u=i-a;v=j-b
    return (z[a,b]*(1-u)+z[a+1,b]*u)*(1-v)+(z[a,b+1]*(1-u)+z[a+1,b+1]*u)*v
def spl(g,X,Y):
    """render script"""
    xs,ys,z=g;i=np.interp(X,xs,np.arange(len(xs)));j=np.interp(Y,ys,np.arange(len(ys)));a=np.floor(i).astype(int);b=np.floor(j).astype(int);u=i-a;v=j-b
    W=lambda t:((1-t)**3/6,(3*t**3-6*t*t+4)/6,(-3*t**3+3*t*t+3*t+1)/6,t**3/6);wu,wv=W(u),W(v);r=0
    for p in range(4):
        for q in range(4):r=r+wu[p]*wv[q]*z[np.clip(a+p-1,0,len(xs)-1),np.clip(b+q-1,0,len(ys)-1)]
    return r
def soft(X,Y):return np.where(Y>-15.98,spl(G1,X,Y),spl(G2,X,Y))
def samp(X,Y):return np.where(Y>-15.98,bil(G1,X,Y),bil(G2,X,Y))
_T=np.random.RandomState(11).rand(128,128)
def vn(x,y):
    i=np.floor(x).astype(int);j=np.floor(y).astype(int);u=x-i;v=y-j;u=u*u*(3-2*u);v=v*v*(3-2*v);q=lambda a,b:_T[a%128,b%128]
    return (q(i,j)*(1-u)+q(i+1,j)*u)*(1-v)+(q(i,j+1)*(1-u)+q(i+1,j+1)*u)*v
def fbm(x,y,f,o=4):
    z=0;a=1;t=0
    for k in range(o):z=z+a*vn(x*f+k*17.3,y*f+k*9.1);t+=a;a*=.5;f*=2.03
    return z/t
def scan(fn):
    im=bpy.data.images.load(os.path.join(H,fn));w,h=im.size;p=np.empty(w*h*4,'f');im.pixels.foreach_get(p);bpy.data.images.remove(im);p=p.reshape(h,w,4)[...,0];return (p-p.mean())/(p.std()+1e-6)
CL=scan('snow_clump_disp.png')
def tex(I,X,Y,size,rot=0.):
    """render script"""
    c,s=math.cos(rot),math.sin(rot);u=(X*c-Y*s)/size*I.shape[1];v=(X*s+Y*c)/size*I.shape[0];i=np.floor(u).astype(int);j=np.floor(v).astype(int);a=u-i;b=v-j;q=lambda p,r:I[r%I.shape[0],p%I.shape[1]]
    return np.clip((q(i,j)*(1-a)+q(i+1,j)*a)*(1-b)+(q(i,j+1)*(1-a)+q(i+1,j+1)*a)*b,-2.5,2.5)
def mask(X,Y):
    e=.10*(fbm(X,Y,2.3)-.5)+.05*(fbm(X,Y,11.)-.5)
    return sm(-7.75,-7.35,X+e)*(1-sm(-4.62,-4.42,X+e))*sm(-19.6,-18.,Y)*(1-sm(3.0,3.8,Y))

OLD=[(-6.92,-3.30,1.62),(-6.66,-3.86,1.50),(-6.90,-4.55,1.66),(-6.02,-2.62,-1.42),(-6.26,-3.30,-1.66),(-6.02,-1.92,-1.50),(-6.30,.55,-1.6),(-6.55,-.10,-1.45),(-5.05,-1.55,-1.7),(-4.93,-2.30,-1.5),(-6.95,-.85,1.5),(-6.72,1.05,1.55),(-5.15,-3.2,-1.4),(-6.15,-4.6,-1.6)]
def sole0(u,v):
    L=.135;t=(u+L)/(2*L);hw=np.interp(t,[0,.12,.36,.62,.86,1.],[.020,.040,.036,.049,.044,.012]);return np.maximum(np.abs(v)-hw,np.abs(u)-L)
LANE=[(-6.95,-2.05),(-6.52,-1.38),(-5.92,-.44),(-5.35,.45),(-5.30,-.40),(-5.44,-1.62),(-5.94,-3.56),(-6.62,-5.84),(-6.95,-9.7),(-6.9,-14.)]
def lane(X,Y):
    """render script"""
    d=np.full(X.shape,9.)
    for (a,b),(c,e) in zip(LANE,LANE[1:]):t=np.clip(((X-a)*(c-a)+(Y-b)*(e-b))/((c-a)**2+(e-b)**2),0,1);d=np.minimum(d,np.hypot(X-a-t*(c-a),Y-b-t*(e-b)))
    return d
def height(X,Y):
    z=samp(X,Y);e=.06;zb=(soft(X-e,Y-e)+soft(X+e,Y-e)+soft(X-e,Y+e)+soft(X+e,Y+e)+2*soft(X,Y))/6;m=mask(X,Y);z=z*(1-m)+zb*m
    fresh=1-sm(.62,1.05,lane(X,Y)+.16*(fbm(X,Y,3.1)-.5));crust=sm(.52,.68,fbm(X+7,Y-3,1.15,4))*(1-fresh)
    f=.050+.034*(fbm(X,Y,1.3)-.5)+.004*(fbm(X,Y,5.)-.5)+.0022*(fbm(X+3,Y,11.,2)-.5)*(1-crust)
    f=f+crust*(.0062*tex(CL,X,Y,.95,.3)+.0020*tex(CL,X,Y,.37,1.1)-.004)+(1-crust)*(.0011*(fbm(X,Y,34.,2)-.5))
    kb=sm(-5.0,-4.72,X);f=f+kb*(.007*tex(CL,X,Y,.80,2.)+.022*(fbm(X,Y,8.)-.4))
    bk=sm(-5.75,-5.25,X)*(1-sm(-4.3,-3.7,Y));f=f+bk*(.030*tex(CL,X,Y,1.30,.9)+.018*tex(CL,X,Y,.62,2.3)+.09*np.abs(fbm(X,Y,3.4)-.5)-.03)
    for k,(ox,oy,h) in enumerate(OLD):
        d=((X-ox)**2+(Y-oy)**2)<.09
        if not d.any():continue
        c,s=math.cos(h),math.sin(h);u=(X-ox)*c+(Y-oy)*s;v=-(X-ox)*s+(Y-oy)*c;q=sole0(u,v)+.010*(fbm(X,Y,26.)-.5);fr_=1-fresh;f=f-fr_*d*(1-sm(-.030,.012,q))*(.034+.008*math.sin(k*3.1))+fr_*d*np.exp(-((q-.020)/.016)**2)*(.006+.010*np.clip(fbm(X,Y,38.,3)-.42,0,1)*2)
    return z+m*f-.03*(1-m),m
def surf(name,X,Y,Z,Q,mat,keys=(),keep=None):
    nx,ny=X.shape;v=np.stack([X,Y,Z],-1).reshape(-1,3).astype('f');i=np.arange(nx*ny).reshape(nx,ny);q=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4)
    if keep is not None:
        q=q[(keep[:-1,:-1]&keep[1:,1:]&keep[1:,:-1]&keep[:-1,1:]).reshape(-1)];used=np.zeros(len(v),bool);used[q.ravel()]=True;mp=np.cumsum(used)-1;v=v[used];Q=Q.reshape(-1,4)[used];q=mp[q]
    me=bpy.data.meshes.new(name);me.vertices.add(len(v));me.vertices.foreach_set('co',v.ravel());me.loops.add(q.size);me.loops.foreach_set('vertex_index',q.ravel().astype('i'));me.polygons.add(len(q));me.polygons.foreach_set('loop_start',np.arange(0,q.size,4,dtype='i'));me.update(calc_edges=True);me.polygons.foreach_set('use_smooth',np.ones(len(q),bool))
    me.color_attributes.new('雪况','FLOAT_COLOR','POINT').data.foreach_set('color',Q.reshape(-1).astype('f'));me.materials.append(mat);o=O.new(name,me);SC.collection.objects.link(o)
    if keys:
        o.shape_key_add(name='b',from_mix=False)
        for n,z in keys:o.shape_key_add(name=n,from_mix=False).data.foreach_set('co',np.stack([X,Y,z],-1).reshape(-1).astype('f'))
    return o
def quality(X,Y,comp=None):
    """render script"""
    g=.05+.30*sm(.55,.75,fbm(X-4,Y+9,2.1))+.55*sm(-5.0,-4.66,X)*fbm(X,Y,6.);r=np.zeros_like(X) if comp is None else comp;return np.stack([r,np.clip(g,0,1),r*0,r*0+1],-1)

def snowmat():
    m=bpy.data.materials.new('雪_近景');m.use_nodes=True;t=m.node_tree;n=t.nodes;L=t.links.new;P=n['Principled BSDF'];new=n.new
    geo=new('ShaderNodeNewGeometry');at=new('ShaderNodeAttribute');at.attribute_name='雪况';oi=new('ShaderNodeObjectInfo');sp=new('ShaderNodeSeparateColor');L(at.outputs['Color'],sp.inputs[0]);so=new('ShaderNodeSeparateColor');L(oi.outputs['Color'],so.inputs[0])
    def ma(op,a,b=None,c=None):
        q=new('ShaderNodeMath');q.operation=op
        for i,x in enumerate((a,b,c)):
            if x is None:continue
            if isinstance(x,(int,float)):q.inputs[i].default_value=x
            else:L(x,q.inputs[i])
        return q.outputs[0]
    def nz(s,d,r=.6):q=new('ShaderNodeTexNoise');q.inputs['Scale'].default_value=s;q.inputs['Detail'].default_value=d;q.inputs['Roughness'].default_value=r;L(geo.outputs['Position'],q.inputs['Vector']);return q.outputs[0]
    def rng(x,a,b,c,d):q=new('ShaderNodeMapRange');L(x,q.inputs[0]);[setattr(q.inputs[i+1],'default_value',v) for i,v in enumerate((a,b,c,d))];return q.outputs[0]
    def mix(f,a,b):
        q=new('ShaderNodeMix');q.data_type='RGBA'
        for i,x in((0,f),(6,a),(7,b)):
            if isinstance(x,tuple):q.inputs[i].default_value=(*x,1)
            elif isinstance(x,float):q.inputs[i].default_value=x
            else:L(x,q.inputs[i])
        return q.outputs[2]
    comp=ma('MULTIPLY',sp.outputs[0],so.outputs[0]);dirt=ma('MULTIPLY',sp.outputs[1],rng(nz(34,8,.72),.42,.70,0.,1.))
    col=mix(rng(nz(16,5),.35,.65,0.,1.),(.74,.78,.84),(.64,.68,.74));col=mix(ma('MULTIPLY',comp,.85),col,(.24,.30,.38));col=mix(ma('MULTIPLY',dirt,.62),col,(.115,.095,.075));sp2=rng(nz(420,2,.5),.735,.77,0.,1.);col=mix(ma('MULTIPLY',sp2,ma('ADD',ma('MULTIPLY',sp.outputs[1],.9),.10)),col,(.05,.04,.03));L(col,P.inputs['Base Color'])
    L(ma('SUBTRACT',.72,ma('MULTIPLY',comp,.34)),P.inputs['Roughness']);L(ma('SUBTRACT',.55,ma('MULTIPLY',comp,.20)),P.inputs['Subsurface Weight']);P.inputs['Subsurface Radius'].default_value=(1.,.86,.72);P.inputs['Subsurface Scale'].default_value=.009;P.inputs['IOR'].default_value=1.31
    b1=new('ShaderNodeBump');b1.inputs['Distance'].default_value=.0022;b1.inputs['Strength'].default_value=.45;L(nz(95,7,.68),b1.inputs['Height']);b2=new('ShaderNodeBump');b2.inputs['Distance'].default_value=.0011;L(ma('SUBTRACT',.95,ma('MULTIPLY',comp,.45)),b2.inputs['Strength']);L(nz(620,4,.65),b2.inputs['Height']);L(b1.outputs[0],b2.inputs['Normal']);L(b2.outputs[0],P.inputs['Normal'])
    v=new('ShaderNodeTexVoronoi');v.inputs['Scale'].default_value=760;L(geo.outputs['Position'],v.inputs['Vector']);w=new('ShaderNodeVectorMath');w.operation='SUBTRACT';L(v.outputs['Color'],w.inputs[0]);w.inputs[1].default_value=(.5,.5,.5);w2=new('ShaderNodeVectorMath');w2.operation='MULTIPLY_ADD';L(w.outputs[0],w2.inputs[0]);w2.inputs[1].default_value=(1.5,1.5,1.5);L(geo.outputs['Normal'],w2.inputs[2]);w3=new('ShaderNodeVectorMath');w3.operation='NORMALIZE';L(w2.outputs[0],w3.inputs[0]);L(w3.outputs[0],P.inputs['Coat Normal'])
    s3=new('ShaderNodeSeparateColor');L(v.outputs['Color'],s3.inputs[0]);L(ma('MULTIPLY',ma('GREATER_THAN',s3.outputs[2],.86),.9),P.inputs['Coat Weight']);P.inputs['Coat Roughness'].default_value=.10;return m
SM=snowmat()

ST=[]
def foot(f,x,y,h,side,run=0.,off=.070,toe=.12):
    """render script"""
    ST.append(dict(f=round(f),x=x-math.sin(h)*off*side*(1-.65*run),y=y+math.cos(h)*off*side*(1-.65*run),h=h+side*toe*(1-.8*run),s=side,r=run))
for i,(f,x,y,h) in enumerate(((5,-6.86,-1.88,56),(19,-6.52,-1.38,56),(33,-6.20,-.90,55),(48,-5.92,-.44,56),(65,-5.66,-.06,50))):foot(f,x,y,math.radians(h),(-1)**i)
SX,SY=-5.24,.50
foot(81,SX,SY,math.radians(6),-1,toe=.04,off=.072);foot(94,SX-.012,SY+.004,math.radians(3),1,toe=.05,off=.080)
R_=[(122,-5.29,-.12,.35),(134,-5.33,-.80,.6),(145,-5.44,-1.62,.8),(155,-5.64,-2.54,1),(164.5,-5.94,-3.56,1),(174,-6.30,-4.66,1),(183,-6.62,-5.84,1),(192,-6.82,-7.08,1),(200.6,-6.92,-8.38,1),(209,-6.95,-9.72,1),(217.5,-6.95,-11.08,1),(226,-6.93,-12.46,1),(234,-6.90,-13.86,1)]
for i,(f,x,y,r) in enumerate(R_):
    px,py=(R_[i-1][1:3] if i else (SX,SY));foot(f,x,y,math.atan2(y-py,x-px) if i else -1.62,(-1)**i,r)
SK=9
LH,WH=.205,.130;EX=[.11 if k==SK else 0. for k in range(len(ST))]
def loc(X,Y,s):c,q=math.cos(s['h']),math.sin(s['h']);dx=X-s['x'];dy=Y-s['y'];return dx*c+dy*q,-dx*q+dy*c
def sole(u,v,side):
    """render script"""
    v=-v*side;L=.120;t=(u+L)/(2*L);hw=np.interp(t,[0,.03,.09,.18,.30,.42,.54,.66,.76,.86,.94,1.],[.010,.0215,.0295,.0325,.0300,.0268,.0305,.0375,.0405,.0370,.0250,.005]);mid=np.interp(t,[0,.3,.55,.8,1],[0,.001,-.002,-.005,-.012])
    d=np.maximum((np.abs(v-mid)-hw)*.94,np.abs(u)-L);a=np.abs(v-mid)
    front=t>.46;ch=np.where(front,(u-.70*a)/.0205,(u+.45*a)/.0175)%1;bar=sm(.0,.14,ch)*(1-sm(.56,.72,ch));gr=sm(.0014,.0030,a);inner=bar*gr*(d<-.0095)
    rim=((d>-.0085)&(((u/.0115+.5*(v>mid))%1)<.62)).astype(float)*sm(-.0085,-.0070,d);lug=np.maximum(inner,rim);arch=np.exp(-((t-.405)/.050)**4);return d,lug*(1-arch),arch,t

def field(x0,x1,y0,y1,h):
    X,Y=np.meshgrid(np.arange(x0,x1,h),np.arange(y0,y1,h),indexing='ij');Z,M=height(X,Y);return X,Y,Z,M
def holes(X,Y):
    k=np.ones(X.shape,bool);g=.008+1.42*(X[1,0]-X[0,0])
    for i,s in enumerate(ST):u,v=loc(X,Y,s);k&=~((u<LH-g)&(u>-LH+g-EX[i])&(np.abs(v)<WH-g))
    return k
X,Y,Z,M=field(-7.45,-4.52,-4.40,1.60,.0055);FN=(X[:,0],Y[0],Z);near=surf('雪_近',X,Y,Z,quality(X,Y),SM,keep=(M>.004)&holes(X,Y))
X,Y,Z,M=field(-7.9,-4.4,-19.8,-4.36,.020);FF=(X[:,0],Y[0],Z);surf('雪_远',X,Y,Z,quality(X,Y),SM,keep=(M>.004)&holes(X,Y))
X,Y,Z,M=field(-7.9,-4.4,1.56,3.9,.020);surf('雪_后',X,Y,Z,quality(X,Y),SM,keep=M>.004)
X,Y,Z,M=field(-7.95,-7.40,-4.40,1.60,.016);surf('雪_边',X,Y,Z,quality(X,Y),SM,keep=M>.004)

def ico():
    import bmesh;b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=2,radius=1.);V=np.array([v.co for v in b.verts]);F=np.array([[v.index for v in f.verts] for f in b.faces]);b.free();return V,F
IV,IF=ico()
def lumps(rs,n):
    """render script"""
    L=[]
    for _ in range(n):
        q=rs.normal(size=(7,3));q/=np.linalg.norm(q,axis=1)[:,None];d=1+.0*IV[:,0]
        for a in q:d=np.minimum(d,rs.uniform(.55,.95)/np.maximum(IV@a,.05))
        L.append(IV*d[:,None]*rs.uniform(.65,1.25,3))
    return np.array(L)
def merged(name,P,mat,keys=()):
    n,k,_=P.shape;F=(IF[None]+np.arange(n)[:,None,None]*k).reshape(-1,3);o=S.mesh(name,P.reshape(-1,3).tolist(),F.tolist(),mat,True)
    if keys:
        o.shape_key_add(name='b')
        for nm,q in keys:o.shape_key_add(name=nm).data.foreach_set('co',q.reshape(-1).astype('f'))
    return o
def fc_linear(*ids):
    for i in ids:S.linear(i)
for k,s in enumerate(ST):
    run=s['r'];d_cam=1.5 if s['y']>-1.8 else 2.6 if s['y']>-3.8 else 6;h=.0019 if d_cam<2 else .0032 if d_cam<5 else .0060;ext=EX[k];r=random.Random(100+k);rs=np.random.RandomState(300+k)
    U,V=np.meshgrid(np.arange(-LH-ext,LH+h/2,h),np.arange(-WH,WH+h/2,h),indexing='ij');c,q=math.cos(s['h']),math.sin(s['h']);X=s['x']+U*c-V*q;Y=s['y']+U*q+V*c;Z,M=height(X,Y)
    e=np.maximum(np.abs(U+ext/2)/(LH+ext/2),np.abs(V)/WH);rim=sm(.90,1.,e)
    de=np.minimum(LH+ext/2-np.abs(U+ext/2),WH-np.abs(V));g=.008+1.42*(.0055 if s['y']>-4.4 else .020);b=1-sm(g,g+.025,de);base=Z*(1-b)+bil(FN if s['y']>-4.4 else FF,X,Y)*b+.00005-.0004*(1-sm(0,.008,de))
    d,lug,arch,t=sole(U,V,s['s']);d0=d.copy();dig=run*np.exp(-((U-.080)/.045)**2)
    if k in(5,6):
        a=.17*s['s'];d2,l2,_,_=sole((U+.05)*math.cos(a)+V*math.sin(a)-.05,-(U+.05)*math.sin(a)+V*math.cos(a),s['s']);d=np.minimum(d,d2);lug=np.minimum(lug*.8,l2+.35)
    if ext:
        uu=np.clip(U,-LH-ext+.085,-.02);tr=np.sqrt((U-uu)**2+(V+.010*np.sin(U*11))**2)-.036;d=np.minimum(d,tr+.003);lug=lug*(d0<-.002)
    cl=tex(CL,X,Y,.30,k*.7);cf=fbm(X,Y,75.,3);wob=.0036*cl*.5+.0050*(cf-.5);dn=d+wob*sm(-.010,.002,d);dn0=d0+wob*sm(-.010,.002,d0)
    dep=(.0180+.002*r.random()+.013*run)*(1-.62*arch)*(1+.14*(t<.33))*M;w1=lambda q_:1-sm(-.0045,.0040+.0025*np.clip(cl,-1,1),q_)
    wall,wall0=w1(dn),w1(dn0);flat=(Z*M).sum()/max(M.sum(),1e-6)
    pl=np.maximum(dn,0);lip=np.exp(-((pl-.007)/.0075)**2)*(1-wall)*np.clip(.0034+.0016*cl+.007*(cf-.42),0,.0075)
    slump=.007*np.clip(cl,0,2)*np.exp(-((dn+.006)/.005)**2)*(cf>.5)
    toe=np.exp(-((U-.135)/.022)**2-(V/.040)**2)*(1-wall)*(.003+.004*run)*(1+.3*cl)
    kick=np.exp(-((U+.140)/.034)**2-(V/.042)**2)*(1-wall)*(.002+.012*run)*np.clip(.8+.3*cl,0,1.6)
    if ext:kick=np.exp(-((U-.150)/.030)**2-(V/.050)**2)*(1-wall)*.016*np.clip(.8+.3*cl,0,1.6)
    tread=-dep+lug*.0088*(1-.25*run)+.0011*cl+.0022*(cf-.5)-dig*.022*M;fl=Z*.30+flat*.70+tread
    zp=base*(1-wall)+(fl+slump)*wall+(lip+toe+kick)*(1-rim)
    zh=base*(1-wall0*(1-sm(-.055,-.01,U)))+(fl+.006)*wall0*(1-sm(-.055,-.01,U));za=base*(1-wall0)+(fl+.003)*wall0+lip*.5*(d0>-.004)*(1-rim);zs=base*(1-wall)+(fl+.002)*wall+lip*(1-rim)
    comp=np.clip(wall*(.12+.88*(1-lug)),0,1);o=surf(f'脚印{k:02d}',X,Y,base,quality(X,Y,comp),SM,(('跟',zh),('掌',za),('碾',zs),('印',zp)));K=o.data.shape_keys.key_blocks
    f0=s['f'];st=k in(5,6);roll=3 if run<.5 else 1;lift={5:116,6:112}.get(k,f0+(11 if run<.3 else 6 if run<1 else 5))
    if st:TT={'跟':((f0-2,0),(f0,1),(f0+roll+1,0)),'掌':((f0,0),(f0+roll+1,1),(100+k-5,1),(108+k-5,0)),'碾':((100+k-5,0),(108+k-5,1),(lift-1,1),(lift+2,0)),'印':((lift-1,0),(lift+2,1))}
    else:TT={'跟':((f0-2,0),(f0,1),(f0+roll,0)),'掌':((f0,0),(f0+roll,1),(lift-1,1),(lift+2,0)),'碾':((f0-2,0),),'印':((lift-1,0),(lift+2,1))}
    for n,KS in TT.items():
        for ff,v in KS:K[n].value=v;K[n].keyframe_insert('value',frame=ff)
    for ff,v in((f0-2,0),(f0+roll,.75),(lift+2,1)):o.color=(v,1,1,1);o.keyframe_insert('color',frame=ff)
    fc_linear(o.data.shape_keys,o)

    n=(70 if run<.5 else 170) if d_cam<5 else 70;R=np.where(rs.rand(n)<.80,rs.uniform(.0010,.0032,n),rs.uniform(.0032,.0085,n));u0=rs.uniform(.04,.12,n);v0=rs.uniform(-.036,.036,n);g=np.abs(rs.normal(size=n))
    edge=rs.rand(n)<(.55 if run<.5 else .25);an=rs.uniform(0,6.283,n)
    if run<.5:du=.03+.075*g;dv=rs.normal(size=n)*.030
    else:du=-(.14+.30*g);dv=rs.normal(size=n)*.080
    u0=np.where(edge,.118*np.cos(an),u0);v0=np.where(edge,.036*np.sin(an),v0);du=np.where(edge,.014*np.cos(an)*(1+g),du);dv=np.where(edge,.012*np.sin(an)*(1+g),dv)
    def wp(u,v):return s['x']+u*c-v*q,s['y']+u*q+v*c
    x0,y0=wp(u0,v0);x1,y1=wp(u0+du,v0+dv);z0=height(x0,y0)[0];z1=height(x1,y1)[0];ui,vi=u0+du,v0+dv;din=sole(ui,vi,s['s'])[0];z1=np.where(din<0,z1-dep.max()*.85,z1);hi=np.where(edge,.006,(.020+.05*rs.rand(n))*(1+2.2*run));SH=lumps(rs,n)*R[:,None,None]
    A=lambda x,y,z:SH+np.stack([x,y,z],-1)[:,None,:]
    o=merged(f'碎雪{k:02d}',A(x0,y0,z0-.05),SM,(('飞',A(x0+(x1-x0)*.5,y0+(y1-y0)*.5,(z0+z1)/2+hi)),('落',A(x1,y1,z1+R*.45))));K=o.data.shape_keys.key_blocks;t0=lift-3;t1=t0+4+int(3*run);t2=t1+4+int(3*run)
    for nm,KS in(('飞',((t0,0),(t1,1),(t2,0))),('落',((t1,0),(t2,1)))):
        for ff,v in KS:K[nm].value=v;K[nm].keyframe_insert('value',frame=ff)
    for ff,v in((t0-1,True),(t0,False)):o.hide_render=v;o.keyframe_insert('hide_render',frame=ff)

rs=np.random.RandomState(77);ref=lambda n,x0,x1,y0,y1:(rs.uniform(x0,x1,n),rs.uniform(y0,y1,n))
def clear(x,y):
    k=np.ones(len(x),bool)
    for i,s in enumerate(ST):u,v=loc(x,y,s);k&=~((np.abs(u)<LH+EX[i])&(np.abs(v)<WH-.02))
    return k
def strew(name,n,box,r0,r1,mat,sink=.35,pw=2.5,clump=None):
    x,y=ref(n,*box);k=clear(x,y)&(lane(x,y)>1.0-.25*rs.rand(len(x)))
    if clump is not None:k&=rs.rand(n)<sm(clump,clump+.16,fbm(x*1.,y*1.,1.7))
    x,y=x[k],y[k];R=r0+(r1-r0)*rs.rand(len(x))**pw;z=height(x,y)[0]+R*(1-2*sink)*.6;return merged(name,lumps(rs,len(x))*R[:,None,None]+np.stack([x,y,z],-1)[:,None,:],mat)
strew('碎块',420,(-7.2,-4.75,-4.2,1.4),.002,.011,SM,clump=.44);strew('推雪块',900,(-5.8,-4.45,-9.5,-3.7),.012,.085,SM,sink=.35,pw=2.2);strew('冻块',60,(-5.15,-4.62,-3.8,1.4),.010,.038,SM,sink=.4,pw=1.6)
grit=S.mat('沙砾',(.030,.026,.022),.7);salt=S.mat('融雪盐',(.80,.80,.78),.22,0,IOR=1.5,Subsurface_Weight=.0)
strew('沙砾',600,(-7.2,-4.70,-4.2,1.4),.0006,.0030,grit,sink=.2,clump=.40);strew('融雪盐粒',420,(-6.9,-4.75,-3.6,1.4),.0010,.0028,salt,sink=.15,clump=.46)
def tubes(name,L,mat):
    V=[];F=[]
    for P,Rr in L:
        nn=9;b0=len(V)
        for i,p in enumerate(P):
            t_=(Vector(P[min(i+1,len(P)-1)])-Vector(P[max(i-1,0)])).normalized();a=t_.orthogonal().normalized();b=t_.cross(a);rr=Rr[i]
            for j in range(nn):q=2*math.pi*j/nn;w=rr*(1+.16*noise.noise((p[0]*90+j,p[1]*90,i*.6)));V.append(tuple(Vector(p)+a*w*math.cos(q)+b*w*math.sin(q)))
        for i in range(len(P)-1):
            for j in range(nn):F.append((b0+i*nn+j,b0+i*nn+(j+1)%nn,b0+(i+1)*nn+(j+1)%nn,b0+(i+1)*nn+j))
        F.append(tuple(b0+j for j in reversed(range(nn))));F.append(tuple(b0+(len(P)-1)*nn+j for j in range(nn)))
    return S.mesh(name,V,F,mat,True)
def hz(x,y):return float(height(np.array([x]),np.array([y]))[0][0])
bark=S.mat('枯枝皮',(.055,.036,.022),.82);r=random.Random(12);TW=[]
def grow(x,y,z,a,l,rad,dp):
    P=[];Rr=[];n=9
    for i in range(n):
        P.append((x,y,z));Rr.append(rad*(1-.55*i/(n-1)));a+=r.gauss(0,.13);x+=l/n*math.cos(a);y+=l/n*math.sin(a);z+=r.gauss(.0012,.0016)
        if dp and i in(3,5,7):grow(x,y,z,a+r.choice((-1,1))*r.uniform(.5,.9),l*r.uniform(.28,.5),rad*.5,dp-1)
    TW.append((P,Rr))

def butt(x,y,a):
    """render script"""
    e=O.new('烟头',None);SC.collection.objects.link(e);e.location=(x,y,hz(x,y)+.0032);e.rotation_euler=(0,.10,a)
    def cyl(nm,x0,x1,m,cr=0.):
        V=[];F=[];nu=40;nv=14
        for i in range(nv):
            t_=i/(nv-1)
            for j in range(nu):q=2*math.pi*j/nu;w=.0039*(1+cr*noise.noise((t_*9,math.cos(q)*2.4,math.sin(q)*2.4+x0*99)));V.append((x0+(x1-x0)*t_,w*math.cos(q),w*.80*math.sin(q)))
        for i in range(nv-1):
            for j in range(nu):F.append((i*nu+j,i*nu+(j+1)%nu,(i+1)*nu+(j+1)%nu,(i+1)*nu+j))
        F.append(tuple(reversed(range(nu))));F.append(tuple((nv-1)*nu+j for j in range(nu)));return S.mesh(nm,V,F,m,True,e)
    cyl('滤嘴',-.012,.010,S.mat('滤嘴纸',(.52,.27,.10),.75),.05);cyl('烟纸',.010,.017,S.mat('烟纸',(.72,.70,.66),.85),.10);cyl('烟灰',.017,.0205,S.mat('烟灰',(.018,.017,.016),.95),.38)

def glassine():
    m=bpy.data.materials.new('蜡纸');m.use_nodes=True;t=m.node_tree;P=t.nodes['Principled BSDF'];P.inputs['Base Color'].default_value=(.80,.77,.70,1);P.inputs['Roughness'].default_value=.30
    tr=t.nodes.new('ShaderNodeBsdfTranslucent');tr.inputs[0].default_value=(.86,.80,.68,1);mx=t.nodes.new('ShaderNodeMixShader');mx.inputs[0].default_value=.50;out=t.nodes['Material Output'];t.links.new(P.outputs[0],mx.inputs[1]);t.links.new(tr.outputs[0],mx.inputs[2]);t.links.new(mx.outputs[0],out.inputs[0])
    nx,ny=44,64;W,L=.030,.052;V=[];F=[]
    def pt(i,j,lay):
        u=i/(nx-1)*2-1;v=j/(ny-1);x=u*W/2;y=(v-.0)*L;z=.0022*math.sin(v*3.1+.4)+.0016*u*u;cr=noise.noise((u*2.1,v*3.7,2.))*.0022+abs(noise.noise((u*4.5,v*7,5.)))*.0014;z+=cr+.0035*max(0,abs(v-.52)<.02)*0-.012*max(0,v-.52)*1.4;pf=(1-u**4)*(1-abs(2*v-1)**4)*.0011;return(x,y,z+(pf if lay else -pf))
    for lay in(0,1):
        b=len(V)
        for i in range(nx):
            for j in range(ny):V.append(pt(i,j,lay))
        for i in range(nx-1):
            for j in range(ny-1):q=(b+i*ny+j,b+(i+1)*ny+j,b+(i+1)*ny+j+1,b+i*ny+j+1);F.append(q if lay else q[::-1])
    b=len(V)
    for i in range(nx):
        for j in range(10):x,y,z=pt(i,ny-1,1);V.append((x*.995,y+.0008-j*.0011,z+.0009+.0004*math.sin(j*.35)+.0003*noise.noise((i*.3,j*.4,8))))
    for i in range(nx-1):
        for j in range(9):F.append((b+i*10+j,b+(i+1)*10+j,b+(i+1)*10+j+1,b+i*10+j+1))
    return S.mesh('蜡纸袋',V,F,m,True)
pk=glassine();PX,PY=SX-.155,SY+.250;pz=hz(PX,PY)
fall=[(100,(.13,-.10,.62),(1.2,.3,.2)),(105,(.09,-.06,.47),(.3,.7,.9)),(110,(.10,-.03,.32),(-.6,-.3,1.5)),(115,(.03,-.02,.185),(.7,-.7,2.0)),(120,(.02,.0,.062),(1.25,.2,2.5)),(123,(0,0,-.013),(.98,.16,2.62)),(125,(0,0,-.012),(.90,.17,2.62)),(128,(0,0,-.013),(.94,.165,2.62)),(200,(0,0,-.0135),(.93,.165,2.62)),(240,(0,0,-.0135),(.925,.168,2.62))]
for f,p,e in fall:pk.location=(PX+p[0],PY+p[1],pz+p[2]);pk.rotation_euler=e;pk.keyframe_insert('location',frame=f);pk.keyframe_insert('rotation_euler',frame=f)
for fc in S.curves(pk):
    for q in fc.keyframe_points:q.handle_left_type=q.handle_right_type='AUTO_CLAMPED'
for f,v in((1,True),(100,False)):pk.hide_render=v;pk.keyframe_insert('hide_render',frame=f)

def flakes(name,n,box,r0,r1,seed,fall,drift):
    r=np.random.RandomState(seed);T_=N/30;Hh=fall*T_+1.4;x=r.uniform(box[0],box[1],n)-drift[0]*T_*.5;y=r.uniform(box[2],box[3],n)-drift[1]*T_*.5;z=r.uniform(.0,Hh,n);V=[];F=[]
    for i in range(n):
        R=r0+(r1-r0)*r.rand()**2;a=Vector(r.normal(size=3)).normalized();u=a.orthogonal().normalized();w=a.cross(u);b=len(V);V.append((x[i],y[i],z[i]))
        for j in range(8):q=j*.7854;rr=R*r.uniform(.55,1.15);V.append(tuple(Vector((x[i],y[i],z[i]))+u*rr*math.cos(q)+w*rr*math.sin(q)+a*R*r.uniform(-.25,.25)))
        F+=[(b,b+1+j,b+1+(j+1)%8) for j in range(8)]
    o=S.mesh(name,V,F,SMF);o.location=(0,0,.05)
    for f in(1,N+1):o.location=(drift[0]*(f-1)/30,drift[1]*(f-1)/30,.05-fall*(f-1)/30);o.keyframe_insert('location',frame=f)
    S.linear(o);o.visible_shadow=False;return o
SMF=S.mat('飘着的雪片',(.85,.86,.88),.5,Subsurface_Weight=0.)
for i,(fa,dr) in enumerate(((.95,(.10,.16)),(.78,(.18,.10)),(1.15,(.05,.22)))):flakes(f'近飘雪{i}',2600,(-7.6,-4.5,-4.5,2.2),.0009,.0026,40+i,fa,dr)

def volume(name,lo,hi,dens,scale,move):
    c=[(a+b)/2 for a,b in zip(lo,hi)];d=[(b-a)/2 for a,b in zip(lo,hi)];o=S.mesh(name,[(x,y,z) for x in(-1,1) for y in(-1,1) for z in(-1,1)],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]);o.location=c;o.scale=d
    m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree;n=t.nodes;n.clear();L=t.links.new;out=n.new('ShaderNodeOutputMaterial');v=n.new('ShaderNodeVolumePrincipled');v.inputs['Color'].default_value=(.92,.94,1,1);v.inputs['Anisotropy'].default_value=.55;L(v.outputs[0],out.inputs['Volume'])
    tc=n.new('ShaderNodeTexCoord');geo=n.new('ShaderNodeNewGeometry');mp=n.new('ShaderNodeMapping');L(geo.outputs['Position'],mp.inputs[0]);mp.inputs['Scale'].default_value=scale;nz=n.new('ShaderNodeTexNoise');nz.noise_dimensions='4D';nz.inputs['Detail'].default_value=4;nz.inputs['Scale'].default_value=1;nz.inputs['Distortion'].default_value=.9;L(mp.outputs[0],nz.inputs['Vector'])
    for f,k in((1,0),(N,1)):
        mp.inputs['Location'].default_value=[q*k for q in move];mp.inputs['Location'].keyframe_insert('default_value',frame=f);nz.inputs['W'].default_value=k*2.4;nz.inputs['W'].keyframe_insert('default_value',frame=f)
    S.linear(t)
    def ma(op,a,b):
        q=n.new('ShaderNodeMath');q.operation=op
        for i,x in enumerate((a,b)):
            if isinstance(x,(int,float)):q.inputs[i].default_value=x
            else:L(x,q.inputs[i])
        return q.outputs[0]
    mr=n.new('ShaderNodeMapRange');mr.inputs[1].default_value=.46;mr.inputs[2].default_value=.74;L(nz.outputs[0],mr.inputs[0]);s=n.new('ShaderNodeSeparateXYZ');L(tc.outputs['Object'],s.inputs[0]);ed=lambda a:ma('SUBTRACT',1.,ma('POWER',ma('ABSOLUTE',a,0),4.))
    L(ma('MULTIPLY',ma('MULTIPLY',ma('MULTIPLY',ma('MULTIPLY',ed(s.outputs[0]),ed(s.outputs[1])),ma('POWER',ma('MULTIPLY',ma('SUBTRACT',1.,s.outputs[2]),.5),1.6)),mr.outputs[0]),dens),v.inputs['Density']);o.data.materials.append(m);o.visible_shadow=False;return o
volume('尾气',(-5.7,-4.6,.10),(-3.0,.9,.60),1.5,(1.7,1.0,3.2),(.9,2.6,-.5))

key=S.light('主光_钠灯','SPOT',(-4.1,-13.6,3.5),2700,(1,.66,.36),.07,(-5.85,-.75,.2),blend=1.,angle=11.5);key.visible_glossy=True
sky=S.light('主光_天的冷光','AREA',(-9.0,4.5,5.0),20,(.35,.50,1.),4.,(-5.4,-.4,.2));sky.visible_glossy=False
red=S.light('主光_红灯映在黑漆上','AREA',(-7.2,-4.2,.95),4,(1,.03,.015),.5,(-4.3,-.9,.5));red.light_linking.receiver_collection=C['HERO_hearse'];red.visible_camera=False
for o in O:
    if o.name.startswith(('停车牌1','枯树_','电线')):o.visible_shadow=False
for w in SC.world.node_tree.nodes:
    if w.type=='BACKGROUND' and not w.inputs['Strength'].is_linked:w.inputs['Strength'].default_value*=.22

S.camera_path(cam,[dict(f=1,pos=(-7.12,-1.06,.62),look=(-6.90,-1.80,.215),lens=55),
 dict(f=37,pos=(-6.56,-.10,.62),look=(-6.17,-.84,.215)),
 dict(f=69,pos=(-6.06,.74,.61),look=(-5.62,-.02,.215)),
 dict(f=98,pos=(-5.92,1.42,.66),look=(-5.27,.54,.335),lens=46),
 dict(f=120,pos=(-5.91,1.43,.66),look=(-5.26,.51,.345)),
 dict(f=150,pos=(-5.98,1.10,.70),look=(-5.44,-.80,.30),lens=50),
 dict(f=190,pos=(-6.04,.36,.86),look=(-5.56,-1.95,.32)),
 dict(f=240,pos=(-6.06,-.15,.94),look=(-5.74,-2.65,.34),lens=48)],hand=.45,seed=4)

def cull():
    cand=[]
    for o in SC.objects:
        if o.type not in('MESH','CURVE','FONT') or o.hide_render or o.name.startswith(('雪','脚印','碎','冻','近飘','飘雪','尾气','WHEEL','DOOR','BODY','灵车')) or (o in CARS and (o.matrix_world@Vector(o.bound_box[0])).x<-3.7):continue
        P=np.array([o.matrix_world@Vector(c) for c in o.bound_box]);lo,hi=P.min(0),P.max(0);cand.append((o,np.array([[lo[0]+(hi[0]-lo[0])*a,lo[1]+(hi[1]-lo[1])*b,lo[2]+(hi[2]-lo[2])*c] for a in np.linspace(0,1,7) for b in np.linspace(0,1,9) for c in np.linspace(0,1,4)]),lo,hi))
    seen=set()
    for f in range(1,N+1,8):
        SC.frame_set(f);Mi=np.array(cam.matrix_world.inverted());tx=18/cam.data.lens*1.10;ty=tx*9/16*1.15
        for o,P,lo,hi in cand:
            if o in seen:continue
            q=P@Mi[:3,:3].T+Mi[:3,3];z=-q[:,2]
            if ((z>0)&(np.abs(q[:,0])<z*tx+.05)&(np.abs(q[:,1])<z*ty+.05)).any():seen.add(o)
    n=0
    for o,P,lo,hi in cand:
        wall=hi[2]>3. and hi[0]<-8. and hi[1]>-14. and lo[1]<8.
        if o not in seen and not wall:o.hide_render=True;o.hide_viewport=True;n+=1
    for o in SC.objects:
        if o.type=='LIGHT' and not o.name.startswith(('主光_','补光_','灯_遮阳棚','灯_店','灯_红灯','HR_L_tail','HR_L_brake')):o.hide_render=True;o.hide_viewport=True
    print('关掉',n,'件看不见的')
cull()
look.wear(1.0,skip=('HF_','HR_','HW_','H_','雪','蜡纸','盐','烟','枯枝','沙砾'))
look.haze(.0035,box=((-9.5,-34.,.0),(4.,2.4,5.)))
look.lowkey(key=['主光_','灯_遮阳棚','灯_店','HR_L_'],fill=.10)
look.camera(cam,focus=[(1,(-6.86,-1.84,.2)),(14,(-6.84,-1.82,.2)),(24,(-6.52,-1.36,.2)),(37,(-6.2,-.88,.2)),(52,(-5.92,-.42,.2)),(69,(-5.66,-.04,.2)),(85,(SX,SY,.2)),(120,(SX,SY-.05,.2)),(132,(-5.30,-.15,.2)),(146,(-5.36,-.85,.2)),(165,(-5.44,-1.62,.2)),(240,(-5.46,-1.62,.2))],depth=.42,frames=(1,N))
T.narr('去年春天，来接她弟弟的，也是这样一辆车。',60,175)
T.finish(cam)
